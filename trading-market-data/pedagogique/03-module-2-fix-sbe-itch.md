# Module 2 — FIX, FIXT, SBE, ITCH et OUCH

> [← Module 1](02-module-1-panorama-trading.md) · [Index](README.md) · [Module 3 →](04-module-3-market-data-carnets.md)

## 📖 Leçon du jour

Tu vas apprendre à lire, produire et défendre des messages de trading : FIX et FIXT côté texte et sessions, SBE, ITCH et OUCH côté binaire. L'objectif : comprendre pourquoi un message valide n'est pas forcément sûr, et comment séquences, schémas et validations protègent une passerelle.

**Durée** : 4 h · **Prérequis** : module 1, réseau, formats de données · **TP associé** : TP 2.

---

## 🏠 L'analogie du prof : la lettre recommandée et la carte perforée

FIX est une **lettre recommandée** : l'enveloppe porte expéditeur et destinataire (`49`/`56`), numéro de page (`34`), longueur (`9`) et cachet (`10`). Si la page 5 arrive avant la 4, tu demandes le renvoi de la 4, tu mets les suivantes de côté et tu ne lis pas deux fois une page marquée « copie » (`43=Y`).

SBE, ITCH et OUCH sont des **cartes perforées binaires** : chaque champ est à une position convenue dans un schéma. Décalé d'un trou, tu ne lis pas « erreur » : tu lis un prix plausible… donc faux. D'où : **contrat versionné, validation bornée, traçabilité des rejets**.

---

## 2.1 FIX et FIXT : anatomie d'un message

FIX est un protocole texte `tag=valeur`. Le séparateur réel est **SOH**, l'octet `0x01`, jamais `|` : les exemples pédagogiques remplacent SOH par `|`, mais la production doit gérer exactement l'octet et ne pas supposer d'ASCII pur si le dictionnaire autorise UTF-8 ou des champs binaires comme `RawData` (tag `96`).

- **En-tête** : `8` BeginString (version, toujours en premier), `9` BodyLength, `35` MsgType, puis `49` SenderCompID, `56` TargetCompID, `34` MsgSeqNum, `52` SendingTime, et éventuellement `43` PossDupFlag, `97` PossResend, `122` OrigSendingTime.
- **Corps** : dépend du MsgType. Ordre : `11` ClOrdID, `55` Symbol, `54` Side, `38` OrderQty, `40` OrdType, `44` Price, `59` TimeInForce, `60` TransactTime, `21` HandlInst, `15` Currency, `207` SecurityExchange. Exécution : `150` ExecType, `39` OrdStatus, `37` OrderID, `17` ExecID.
- **Queue** : `10` CheckSum, trois chiffres, toujours en dernier.

| Tag | Nom | Rôle | Piège fréquent |
|---|---|---|---|
| `8` | BeginString | Version FIX | Mauvais début, rejet immédiat |
| `9` | BodyLength | Longueur du corps en octets | Calculée sur caractères, pas octets |
| `35` | MsgType | Type de message | Valeur inconnue, traitement générique |
| `49` / `56` | SenderCompID / TargetCompID | Identités de session | CompID inversés, boucle de Logon |
| `34` | MsgSeqNum | Séquence du message | Reset sauvage, doublons non détectés |
| `52` | SendingTime | Heure d'envoi | Horloge non synchronisée |
| `10` | CheckSum | Somme modulo 256 | Champ modifié après calcul |
| `11` | ClOrdID | Identifiant client de l'ordre | Non unique après retry |
| `17` | ExecID | Identifiant d'exécution | Non persisté, réconciliation impossible |
| `37` | OrderID | Identifiant venue de l'ordre | Écrasé par un replace mal géré |
| `150` / `39` | ExecType / OrdStatus | Type d'exécution / statut de l'ordre | Confondre les deux au parsing |

**Deux périmètres distincts.** `BodyLength` compte les octets depuis `35` jusqu'au délimiteur avant `10` (d'où le `+1` du `|` final dans le TP). Le checksum additionne tous les octets de `8` jusqu'au SOH précédant `10`, modulo 256, sur trois chiffres. Un `BodyLength` faux tronque un message ou en fusionne deux dans le flux TCP ; un checksum faux signale une corruption ou un mauvais calcul. Mais c'est un **contrôle d'intégrité, pas une authentification** : un attaquant qui modifie un champ le recalcule.

Le **dictionnaire de données** (DataDictionary) décrit types, valeurs autorisées, champs obligatoires et ordre des champs ; il est versionné et associé à la version FIX négociée au Logon. **FIXT** ajoute profils et attributs pour des marchés spécifiques : même logique de session, règles supplémentaires à versionner.

📐 **[Schéma : session FIX et message binaire](diagrams/session-fix.svg)**

---

## 2.2 Machine à états d'une session FIX

Une session FIX est **duplex** : chaque côté tient un compteur `MsgSeqNum` sortant, incrémenté à chaque message émis (Logon, Heartbeat, ResendRequest, Reject compris), et un compteur entrant attendu. La politique de reset est **négociée au Logon** (`141=Y` ResetOnLogon, `789` NextExpectedMsgSeqNum) et documentée dans le contrat de session.

```mermaid
stateDiagram-v2
    [*] --> Deconnecte
    Deconnecte --> LogonEnvoye: Ouverture TCP
    LogonEnvoye --> Actif: Logon accepte
    LogonEnvoye --> Deconnecte: Rejet ou timeout
    Actif --> Actif: Message sequentiel
    Actif --> Recuperation: Gap de sequence
    Recuperation --> Actif: Rejeu valide puis applique
    Actif --> TestAttente: Heartbeat manquant
    TestAttente --> Actif: Heartbeat recu
    TestAttente --> Deconnecte: Timeout
    Actif --> Deconnecte: Logout
```

**Heartbeats et TestRequest.** `HeartBtInt` (`108`) est négocié au Logon en secondes. Chaque côté émet un Heartbeat (`35=0`) s'il n'a rien envoyé pendant l'intervalle et déclare la session morte après un multiple de cet intervalle (souvent 1,5 à 2,5 fois) sans réception. Un `TestRequest` (`35=1`, `112=TestReqID`) force une réponse immédiate par un Heartbeat portant le **même** `112` : le couple distingue session silencieuse et session morte.

> ⚠️ **Piège** : 1 seconde est trop agressif (trafic, faux positifs en pic) ; trop laxiste, tu détectes la panne en retard et laisses des ordres orphelins. Utilise une horloge **monotone** pour les timeouts et surveille le **temps depuis le dernier message utile**, pas seulement le Heartbeat : celui-ci prouve que le lien vit, pas que la logique applicative fonctionne.

---

## 2.3 Séquences, gaps, ResendRequest et PossDupFlag

Quand un message arrive avec `34` supérieur à la séquence attendue, quatre options selon le contrat :

1. **ResendRequest classique** : `35=2` avec `7=BeginSeqNo` et `16=EndSeqNo` (`0` = jusqu'à la fin), messages hors séquence mis en file, puis appliqués dans l'ordre après rejeu.
2. **NextExpectedMsgSeqNum** : annoncer la séquence attendue au Logon (`789`) et laisser le pair renvoyer seulement le manquant.
3. **Reconnexion complète** : si l'écart est trop grand ou le resend non supporté, couper la session et refaire un Logon avec reset explicite.
4. **SequenceReset-GapFill** : le pair comble un trou de messages administratifs avec `35=4` et `123=Y`. Ne le confonds pas avec `SequenceReset-Reset` (`123=N`), qui force la séquence et peut masquer une perte applicative.

Un message rejoué porte `43=Y` (PossDupFlag) et `122=OrigSendingTime`. Le récepteur évite de **réappliquer** un message déjà traité via un cache persistant des identifiants (`ClOrdID`, `ExecID`, `OrderID`) ou un journal des séquences traitées : un doublon de `NewOrderSingle` crée un double ordre, un doublon d'`ExecutionReport` double la position. `PossDupFlag` indique une **possibilité** de duplication : la déduplication est applicative et persistante.

Deux pièges : un `ResendRequest` couvrant des messages de session (Logon, Heartbeat) ne doit pas les rejouer applicativement — le standard les remplace par un `SequenceReset-GapFill` ; et un `SequenceReset-Reset` reçu avec une séquence inférieure à l'attendue déclenche une **alerte de sécurité**, jamais un silence.

---

## 2.4 SBE : schémas versionnés, endianness et blocs

**SBE** (Simple Binary Encoding) décrit les messages dans un schéma XML : type de message, champs avec offsets, types primitifs, longueurs, constantes, enums, blocs répétitifs (groupes) et dimensions variables. Le schéma est compilé en code généré ou interprété par un décodeur. Gains réels : pas de parsing texte, tailles réduites, localité mémoire, lecture directe à offset fixe.

Risques tout aussi réels :

- **Version de schéma** : un champ ajouté décale les offsets suivants sans espace de réserve. Utilise des blocs versionnés (`sinceVersion`, `blockLength`, `numInGroup`) et des champs d'extension en fin de bloc.
- **Endianness et alignement** : SBE est généralement little-endian, avec des types packed ou alignés ; un mauvais alignement ou un buffer non aligné ralentit ou produit des valeurs fausses.
- **Longueurs et bornes** : tout champ à longueur variable (string, array) est borné avant lecture ; un acteur malveillant peut annoncer une longueur supérieure au buffer. Un décodage qui ne plante pas n'est pas correct pour autant.
- **Valeurs sentinelles** : `nullValue`, `minValue`, `maxValue` ; les confondre avec des valeurs métier crée des prix ou quantités aberrants.
- **Groupes répétitifs** : valide la taille du groupe contre le nombre d'éléments restants ; compteurs négatifs ou énormes sont des vecteurs de déni de service.

> 🏦 **En production** : embarque le **hash du schéma** dans le handshake ou les métadonnées, vérifie la compatibilité au démarrage et refuse une version non supportée plutôt que de deviner. Stocke les schémas dans un registre versionné, avec tests de compatibilité ascendante/descendante et jeux d'essai golden.

---

## 2.5 ITCH et OUCH : types de messages et sémantique

**ITCH** est un flux de market data binaire, généralement diffusé en **multicast**, organisé par séquence. Les types varient selon la venue (NASDAQ ITCH, Cboe, etc.), avec les familles suivantes :

| Famille | Rôle | Champs typiques | Point d'attention |
|---|---|---|---|
| System Event | Statut de session (ouverture, pause, fermeture) | Type, code d'événement | À traiter avant le carnet |
| Stock Directory / Reference | Référence instrument, tick size, lot | Symbole, lot, côté | Versionner, rapprocher du référentiel |
| Add Order | Ajout d'un ordre au carnet | OrderReference, side, qty, prix | Identifiant unique par session |
| Add Order (MPID) | Ajout attribué à un participant | MPID, OrderReference | Ne pas confondre avec l'anonyme |
| Order Executed | Exécution partielle ou totale | OrderReference, qty, ExecID | Réduire la quantité au prix d'origine |
| Order Cancel | Annulation totale ou partielle | OrderReference, qty annulée | Vérifier la quantité restante |
| Order Delete | Suppression du carnet | OrderReference | Peut suivre une exécution totale |
| Trade | Trade non lié à un ordre visible | Prix, qty, symbole | Peut venir d'un trade hors carnet |
| Cross Trade / NOII | Enchère d'ouverture/clôture | Prix, volume, side | Horaires et règles spécifiques |

**OUCH** est un protocole d'ordre binaire point à point (ou session dédiée) : `Enter Order`, `Cancel Order`, `Modify Order`, `Replace Order`, et réponses `Accepted`, `Rejected`, `Executed`, `Canceled`, `Pending New`, `Pending Replace`, `Pending Cancel`. `User Order Reference` / `Order Token` portent la corrélation avec l'ordre interne. La sémantique de modification (quantité, prix, **priorité perdue**) diffère de FIX : teste-la venue par venue et ne suppose jamais qu'un `Modify` conserve la priorité.

En résumé : **ITCH sert le market data** (diffusion large, reconstruction de carnet, gaps par séquence), **OUCH l'order entry** (corrélation stricte, états d'ordre). Les deux utilisent identifiants et séquences ; toute perte se corrige par snapshot ou replay.

| Critère | FIX / FIXT | SBE | ITCH / OUCH |
|---|---|---|---|
| Format | Texte `tag=valeur`, SOH | Binaire à schéma versionné | Binaire spécifique à la venue |
| Lisibilité | Élevée | Faible | Faible |
| Coût parsing | Plus élevé | Faible (offset fixe) | Faible |
| Risque principal | Séquence, checksum, champs | Décalage de schéma, endianness | Sémantique venue, perte de messages |
| Usage typique | Contrôle, post-trade, sessions | Chemins critiques | Market data (ITCH), ordres (OUCH) |

---

## 2.6 Parsing défensif et validation

Un parseur binaire ne fait jamais confiance aux longueurs ni aux compteurs : vérifier la taille totale du buffer contre l'en-tête, vérifier que chaque offset et chaque longueur tiennent dans le buffer, valider enums et bornes métier, **puis seulement** construire l'objet applicatif. Refuse messages tronqués, longueurs nulles inattendues, groupes incohérents et champs obligatoires absents ; journalise l'empreinte brute en cas de rejet.

Le parsing FIX ajoute ses pièges : champs répétés (certains tags sont autorisés plusieurs fois, d'autres non), ordre des champs non significatif sauf pour l'en-tête, valeurs contenant le séparateur (échappement interdit en FIX classique, donc `RawData` doit être encodé ou délimité selon le dictionnaire), tags personnalisés (`TUX` ou plages réservées) mal documentés. Utilise un parseur qui retourne une **erreur typée avec le tag fautif**, pas un `IndexError` ou un `KeyError` non maîtrisé.

> ⚠️ **Piège** : parser FIX avec `split('|')` sans vérifier `BodyLength` ni checksum, ignorer un gap de séquence, ou réutiliser un schéma SBE plus récent que le flux. En binaire, un décalage d'un octet ne plante pas toujours : il fabrique un prix plausible mais faux.

---

## 2.7 Sécurité des sessions, menaces et interopérabilité

Une session FIX de production est **authentifiée** (identifiants de session, secret tournant ou certificat **TLS mutuel**) et **chiffrée** si le réseau n'est pas physiquement isolé. Les credentials n'apparaissent jamais dans les logs, rejets ou métriques. Le **moindre privilège** s'applique aux CompID : une session de market data ne peut pas envoyer d'ordres, une session de compensation ne peut pas annuler des ordres. Un **kill switch** annule les ordres ouverts et bloque les nouveaux envois, indépendamment du composant défaillant.

| Menace | Contre-mesure |
|---|---|
| Injection de faux messages sur un multicast mal isolé | Segmentation VLAN/VRF, IGMP snooping, filtres ou signatures si la venue les propose |
| Rejeu de séquences, doublons | Contrôle de séquence, cache persistant, détection de réutilisation, déduplication |
| Messages énormes, groupes répétitifs, parseur non borné | Validation bornée **avant allocation**, inspection de taille, fuzzing |
| Vol ou fuite de credentials | mTLS, rotation des secrets, jamais de secrets dans les logs, certificats révoqués |
| Déni de service sur le Logon | Rate limiting par session, filtrage par adresse source, quotas |
| Bug interne, CompID mal configuré, schéma SBE déployé d'un seul côté | Séparation UAT/production/rejeu, revue des schémas, journal immuable |
| Données sensibles dans les journaux | Tronquer ou hasher les identifiants de compte, chiffrer les logs clients |

Complète la validation syntaxique par un **contrôle de sanity** : un message bien formé mais économiquement absurde (prix à 0, quantité à 10⁹, timestamp dans le futur) est rejeté ou mis en quarantaine avec un motif exploitable. Journalise connexions, échecs de Logon et resets de séquence dans un système d'alerte.

**Interopérabilité et certification.** Construis une matrice de tests, pas un seul message heureux : Logon nominal, mauvais mot de passe, CompID inversés, version refusée, `HeartBtInt` invalide, `ResetOnLogon` ; gaps simples ou multiples, resend pendant le trafic, doublons `PossDupFlag`, `SequenceReset-GapFill` et `-Reset` ; Heartbeat manquant, TestRequest sans réponse, coupure TCP brutale, demi-fermeture, reconnexion non resynchronisée ; New, Replace, Cancel, cancel/replace en course avec un fill, rejets de prix ou de quantité ; market data add/modify/delete, exécution partielle puis suppression, gap, snapshot + incréments, redémarrage pendant le snapshot ; SBE ancien/nouveau schéma, extension absente, longueur variable maximale, groupe vide, sentinelle, endianness ; fuzzing (tronqué, longueurs énormes, tags inconnus, checksum faux). Chaque test a une **oracle** (état, sortie, code de rejet, trace attendus), automatisée en CI sur un banc ou un simulateur conforme au dictionnaire.

---

## 2.8 TP 2 — Construire, parser et valider un message FIX

**Objectif** : générer un `NewOrderSingle` synthétique, calculer le checksum, le parser et vérifier les champs critiques.

```python
from __future__ import annotations

fields = [
    "35=D", "49=CLIENT", "56=VENUE", "34=1",
    "52=20261224-10:00:00.000", "11=ORD-0001",
    "55=AAPL", "54=1", "38=100", "40=2", "44=150.25",
]
body = "|".join(fields)
prefix = f"8=FIX.4.4|9={len(body) + 1}|"
checksum = sum((prefix + body + "|").encode("ascii")) % 256
message = f"{prefix}{body}|10={checksum:03d}"


def parse_fix(raw: str) -> dict[str, str]:
    parsed: dict[str, str] = {}
    for part in raw.split("|"):
        if "=" not in part:
            raise ValueError(f"champ invalide: {part!r}")
        tag, value = part.split("=", 1)
        parsed[tag] = value
    return parsed


parsed = parse_fix(message)
required = {"8", "9", "35", "11", "55", "54", "38", "44", "10"}
missing = required - parsed.keys()
valid_checksum = parsed["10"] == f"{checksum:03d}"
print(f"type={parsed['35']} id={parsed['11']} symbole={parsed['55']}")
print(f"side={parsed['54']} qty={parsed['38']} prix={parsed['44']}")
print(f"checksum={parsed['10']} valide={valid_checksum} manquants={sorted(missing)}")
print(f"statut={'OK' if not missing and valid_checksum else 'REJET'}")
```

**Pas à pas.** 1) Construire le corps : `35=D` (NewOrderSingle), CompID, séquence `34=1`, heure d'envoi, `ClOrdID=ORD-0001`, `Symbol=AAPL`, `Side=1`, `OrderQty=100`, `OrdType=2` (limite), `Price=150.25`. 2) Calculer `9` = longueur du corps **plus le délimiteur final** (`len(body) + 1`). 3) Calculer le checksum sur `prefix + body + "|"` en ASCII, modulo 256, sur trois chiffres. 4) Parser et vérifier tags obligatoires (`8`, `9`, `35`, `11`, `55`, `54`, `38`, `44`, `10`) et checksum.

**Résultat attendu** : `type=D id=ORD-0001 symbole=AAPL`, `side=1 qty=100 prix=150.25`, checksum valide, `manquants=[]`, `statut=OK`. La valeur exacte du checksum dépend de l'encodage et du séparateur : vérifie toujours avec le message complet. Ajoute `59=1` (TimeInForce) : le corps s'allonge, `BodyLength` et checksum changent, et un parser naïf qui suppose un ordre fixe de tags se casse.

**Séquenceur de session et gaps.** Complément sur la suite `[1, 2, 3, 5, 6, 5, 7, 4]` :

```python
expected = 1
processed: list[int] = []
buffer: dict[int, int] = {}
events: list[str] = []


def receive(seq: int) -> None:
    global expected
    if seq < expected or seq in buffer:
        events.append(f"seq={seq} doublon_ignore")
        return
    if seq > expected:
        buffer[seq] = seq
        events.append(f"seq={seq} hors_ordre_gap_attendu={expected}")
        return
    processed.append(seq)
    events.append(f"seq={seq} applique")
    expected += 1
    while expected in buffer:
        buffer.pop(expected)
        processed.append(expected)
        events.append(f"seq={expected} buffer_applique")
        expected += 1


for incoming in [1, 2, 3, 5, 6, 5, 7, 4]:
    receive(incoming)
print(f"expected={expected} processed={processed} buffer_restant={sorted(buffer)}")
```

**Lecture.** `5` arrive alors que `expected=4` : mise en quarantaine, et un `ResendRequest(4, 4)` serait émis. Les `6` et `7` restent bufférisés ; le doublon `5` est ignoré ; quand `4` arrive, le tampon est vidé dans l'ordre. Sortie : `expected=8`, `processed=[1, 2, 3, 4, 5, 6, 7]`, `buffer_restant=[]`. En production, borne le tampon (taille et durée) : un trou non comblé mène à une reconnexion ou un snapshot, pas à une croissance mémoire non bornée.

**Si `34=5` arrive au lieu de `4`** : tu n'appliques pas `5`, tu le tamponnes, tu émets `ResendRequest(4, 4)` (ou `16=0`), tu traces séquence reçue, séquence attendue et session, puis tu surveilles le taux de gaps. Sans réponse dans le timeout, reconnecte et resynchronise explicitement.

**FIX vs SBE à 500 000 messages/s** : SBE réduit taille et CPU (pas de parsing texte, offsets fixes), mais exige schéma épinglé, endianness et tests de versions ; FIX reste lisible et interopérable, mais plus coûteux et fragile au parsing naïf. FIX pour le contrôle et le post-trade, binaire pour le chemin critique.

> 🛠️ **Dépannage** : checksum faux → séparateur, encodage, champs ajoutés ou longueur ; session qui boucle → séquence, heartbeats, Logon ou credentials, inspecte les deux côtés et les logs bruts ; champ illisible → tag inconnu, valeur vide, mauvais type ou schéma SBE incompatible. Teste aussi checksum faux, champ manquant, séquence inattendue, message binaire tronqué et version de schéma différente : le décodeur doit échouer explicitement.

> 🏦 **En production** : les passerelles FIX conservent séquences et état des ordres dans un stockage durable **avant** d'envoyer un accusé ; les rejets sont tracés avec le tag fautif. Pour SBE/ITCH/OUCH, le schéma est épinglé par version et le décodeur testé avec messages tronqués, invalides et mauvaise endianness à chaque mise à jour.

---

## 🧠 Vérifie ta compréhension

1. Quels champs composent l'en-tête et la queue FIX, et quel est le rôle de chacun ?

<details><summary>Voir la réponse</summary>

L'en-tête contient `8` BeginString (toujours en premier), `9` BodyLength, `35` MsgType, `49`/`56` les CompID, `34` MsgSeqNum, `52` SendingTime et éventuellement `43`, `97`, `122`. La queue contient `10` CheckSum, sur trois chiffres, toujours en dernier. Le `BodyLength` délimite le corps depuis `35` ; le checksum couvre tout le message jusqu'au SOH précédant `10`.

</details>

2. Pourquoi `BodyLength` et checksum ont-ils des périmètres différents, et quel risque si l'un est faux ?

<details><summary>Voir la réponse</summary>

`BodyLength` sert à délimiter le corps dans le flux TCP, donc il commence à `35` et s'arrête au délimiteur avant `10`. Le checksum vérifie l'intégrité de tout le message, `8` et `9` inclus, pour détecter une altération de ces champs. Un `BodyLength` faux fait lire un message tronqué ou fusionne deux messages ; un checksum faux signale une corruption, mais ne protège pas d'un attaquant qui le recalcule.

</details>

3. À quoi servent Heartbeats et TestRequest, et pourquoi un Heartbeat ne suffit-il pas à prouver que la session est saine ?

<details><summary>Voir la réponse</summary>

Un Heartbeat (`35=0`) est émis après `HeartBtInt` secondes (`108`) sans autre message et permet de détecter une connexion morte. Un TestRequest (`35=1`, `112`) force le pair à répondre par un Heartbeat portant le même `112`, ce qui distingue une session silencieuse d'une session morte. Un Heartbeat ne prouve pas que la logique applicative fonctionne : ajoute des contrôles de bout en bout et surveille le temps depuis le dernier message utile.

</details>

4. Un message arrive avec `34=7` alors que tu attends `6`. Que fais-tu, et pourquoi `PossDupFlag` ne dispense-t-il pas de dédupliquer ?

<details><summary>Voir la réponse</summary>

Tu n'appliques pas le message : tu le tamponnes et tu émets un `ResendRequest(6, 6)` (ou `16=0` selon la politique), puis tu appliques dans l'ordre quand le trou est comblé. Si le gap persiste ou s'élargit, tu reconnectes avec un reset explicite. `PossDupFlag=Y` signale seulement une possibilité de duplication : la déduplication doit être applicative et persistante (cache de `ClOrdID`, `ExecID`, `OrderID` ou journal de séquences), sinon un ordre peut être passé deux fois.

</details>

5. Quels sont les grands risques de SBE, et comment les maîtriser ?

<details><summary>Voir la réponse</summary>

Les risques sont le décalage de schéma entre versions, l'endianness et l'alignement, les longueurs variables non bornées, les valeurs sentinelles confondues avec des valeurs métier et les compteurs de groupes répétitifs abusifs. On les maîtrise par des blocs versionnés (`sinceVersion`, `blockLength`, `numInGroup`), des champs d'extension en fin de bloc, une validation bornée avant allocation, un hash de schéma dans le handshake et des jeux d'essai golden en CI.

</details>

6. Quelle différence de sémantique entre ITCH et OUCH, et pourquoi un modify OUCH peut-il te surprendre ?

<details><summary>Voir la réponse</summary>

ITCH est un flux de market data binaire orienté diffusion, souvent multicast : System Event, Add/Cancel/Delete/Execute, Trade, identifiés par séquence. OUCH est un protocole d'order entry point à point : `Enter`, `Cancel`, `Modify`, `Replace` et réponses `Accepted`, `Rejected`, `Executed`, etc. Un `Modify` peut perdre la priorité au carnet selon la venue : la sémantique de modification et de cancel/replace diffère et doit être testée venue par venue.

</details>

7. Quelles protections minimales pour une session FIX de production, et comment tester un adaptateur avant certification ?

<details><summary>Voir la réponse</summary>

Authentification par identifiants et secret tournant ou mTLS, chiffrement si le réseau n'est pas isolé, credentials absents des logs, moindre privilège par CompID, filtrage par adresse source, rate limiting, détection de réutilisation de séquence, rotation des secrets et séparation UAT/production/rejeu. On teste avec une matrice d'interopérabilité (Logon, gaps, doublons, resets, heartbeats, ordres, market data, versions SBE, fuzzing) assortie d'oracles, automatisée en CI sur un banc ou un simulateur conforme au dictionnaire.

</details>

---

## ✅ Synthèse

- FIX est un protocole texte `tag=valeur` séparé par SOH (`0x01`), avec en-tête (`8`, `9`, `35`, `49`, `56`, `34`, `52`), corps métier et queue (`10`).
- `BodyLength` couvre le corps depuis `35` ; le checksum additionne tout le message jusqu'au SOH précédant `10`, modulo 256 sur trois chiffres. Ce n'est pas une authentification.
- Une session FIX est duplex : deux compteurs de séquence, Heartbeat (`35=0`, `108`), TestRequest (`35=1`, `112`), Logon, Logout, timeouts sur horloge monotone.
- Un gap se gère par ResendRequest (`35=2`, `7`, `16`), `NextExpectedMsgSeqNum` (`789`), reconnexion ou `SequenceReset-GapFill` (`35=4`, `123=Y`) ; `SequenceReset-Reset` (`123=N`) est dangereux.
- `PossDupFlag` (`43=Y`) et `OrigSendingTime` (`122`) imposent une déduplication applicative persistante.
- SBE est compact et rapide, mais exige schémas versionnés, endianness maîtrisée, bornes strictes et hash de schéma.
- ITCH diffuse le market data (add, execute, cancel, delete, trade, statuts) ; OUCH gère l'order entry (enter, cancel, modify, replace) avec une sémantique de priorité propre à chaque venue.
- La sécurité est structurelle : mTLS, moindre privilège, segmentation réseau, validation bornée avant allocation, sanity checks et journalisation sans secrets.
- Le TP 2 valide un `NewOrderSingle` (`statut=OK`) et un séquenceur qui bufférise `5`, `6`, `7`, ignore le doublon `5` et vide le tampon à l'arrivée de `4` (`expected=8`).

> **À retenir** : un message de trading est un **contrat versionné** — champs obligatoires, séquence, checksum, schéma et validation. Le binaire réduit le coût mais augmente l'exigence de discipline sur les schémas et les versions.

---

[← Module 1](02-module-1-panorama-trading.md) · [Index](README.md) · [Module 3 →](04-module-3-market-data-carnets.md)
