# Module 2 : FIX, FIXT, SBE, ITCH et OUCH

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir** : FIX est un protocole texte lisible, mais sa difficulté réside dans la session : séquences, heartbeats, resend, déduplication persistante. SBE, ITCH et OUCH sont compacts et rapides mais sensibles au schéma, à l'endianness et aux offsets ; un octet décalé fabrique un prix plausible. ITCH diffuse le market data, OUCH porte les ordres. La sécurité des sessions et les tests d'interopérabilité font partie du contrat de production, pas d'une étape optionnelle.

## 3. La construction mentale

![Session FIX et cycle de vie des messages](assets/diagrams/session-fix.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **2.1 FIX : un protocole texte, mais surtout une session à états**
- **2.2 Heartbeats, timers et reprise après gap**
- **2.3 SBE, ITCH et OUCH : le binaire et ses pièges**
- **2.4 Sécurité des sessions et interopérabilité**
- **Pièges fréquents du protocole**

## 4. Le mécanisme réel

### 2.1 FIX : un protocole texte, mais surtout une session à états

**FIX** (Financial Information eXchange) est un standard de messages texte `tag=valeur`. Un message est encadré par un en-tête et une queue. L'en-tête contient au minimum `8` (BeginString, version du protocole), `9` (BodyLength, longueur du corps en octets), `35` (MsgType, type de message), `49` (SenderCompID) et `56` (TargetCompID) pour l'identité, `34` (MsgSeqNum) pour la séquence et `52` (SendingTime) pour l'horodatage. Le corps porte la sémantique métier : `11` ClOrdID, `55` Symbol, `54` Side, `38` OrderQty, `40` OrdType, `44` Price, `59` TimeInForce, `150` ExecType, `39` OrdStatus. La queue contient `10` CheckSum, toujours en dernier.

Le **séparateur** réel est le caractère SOH (octet `0x01`), noté `|` dans les exemples pédagogiques. Le **BodyLength** couvre le corps depuis le tag `35` jusqu'au délimiteur précédant `10` ; le **CheckSum** est la somme des octets du message modulo 256, sur trois chiffres, et couvre tout jusqu'au délimiteur précédant `10`. Retenez que le checksum est un contrôle d'intégrité, pas une authentification : un attaquant peut le recalculer. Le **dictionnaire de données** (DataDictionary) décrit les types, les champs obligatoires, les valeurs autorisées et les règles de répétition ; il doit être versionné et associé à la version négociée au logon.

Analogie : FIX ressemble à une conversation téléphonique administrative. Le texte est lisible, mais ce qui compte est le **protocole de conversation** : qui parle, à quel tour, quel numéro de message, que faire si un message manque, comment signaler qu'on n'entend plus l'autre. Une session FIX est **duplex** : chaque côté tient un compteur sortant (incrémenté à chaque message émis, y compris les messages d'administration) et un compteur entrant attendu. Un crash avant la persistance du compteur, un reset non coordonné ou un bug de rejeu désynchronisent les deux côtés. La politique de reprise doit être **négociée** : `141=Y` (ResetOnLogon), `789` (NextExpectedMsgSeqNum), plages de reprise. Un `SequenceReset-Reset` (`35=4`, `123=N`) force la séquence et peut masquer une perte de messages applicatifs : à traiter comme une alerte, pas comme un détail.

```text
8=FIX.4.4|9=...|35=D|49=STRAT1|56=VENUE|34=42|52=...|
58=...|11=ORD-00042|55=ACME|54=1|38=100|40=2|44=10125|59=0|
10=123|
```

La **machine à états** d'une session est le cœur du sujet : déconnecté, logon envoyé, actif, récupération, test en attente. En état actif, tout message applicatif doit voir sa séquence validée avant traitement. Un écart déclenche soit un `ResendRequest` (`35=2` avec `7=BeginSeqNo` et `16=EndSeqNo`), soit une reconnexion complète avec reset si l'écart est trop grand ou non supporté. Les messages rejoués portent `43=Y` (**PossDupFlag**, signalant une possible duplication) et `122` (OrigSendingTime, heure d'origine). Le flag signale une possibilité, pas une certitude : la déduplication doit être **applicative et persistante**, à partir des identifiants métier (`ClOrdID`, `ExecID`, `OrderID`). Un `NewOrderSingle` rejoué et non filtré crée un second ordre ; un `ExecutionReport` rejoué double la position.

### 2.2 Heartbeats, timers et reprise après gap

Le **HeartBtInt** (tag `108`) est l'intervalle négocié en secondes. Chaque côté envoie un **Heartbeat** (`35=0`) s'il n'a rien émis pendant l'intervalle et considère la session morte après un multiple de cet intervalle sans réception (souvent 1,5 à 2,5 fois). Un **TestRequest** (`35=1`, `112=TestReqID`) force le pair à répondre immédiatement par un Heartbeat portant le même `112`. Ce couple distingue une session simplement silencieuse d'une session réellement morte. Les **timers** de timeout doivent utiliser une horloge monotone, tandis que l'historique d'audit utilise l'horloge murale ; les valeurs trop agressives créent du bruit et des faux positifs, les valeurs trop laxistes laissent des ordres orphelins.

Le cas d'échec classique est le resend qui inclut des messages d'administration (Logon, Heartbeat) : le standard prévoit de les remplacer par un `SequenceReset-GapFill` (`35=4`, `123=Y`). Si votre implémentation rejoue un Logon ou un Heartbeat comme un message applicatif, elle crée des effets de bord. Autre piège : un `PossDupFlag=Y` arrive alors que le même `ClOrdID` a déjà été traité et acquitté ; la bonne réponse est de renvoyer l'état existant (accusé de l'ordre déjà connu), pas de créer un nouvel ordre ni de rejeter en boucle. Enfin, un heartbeat ne prouve pas que la logique applicative fonctionne : surveillez aussi le **temps depuis le dernier message utile** et la cohérence de séquence, pas seulement la présence d'un battement.

### 2.3 SBE, ITCH et OUCH : le binaire et ses pièges

**SBE** (Simple Binary Encoding) décrit les messages dans un schéma XML : types primitifs, offsets fixes, longueurs, énumérations, blocs répétitifs (`groups`) et champs à longueur variable. Les gains sont réels : pas de parsing texte, messages compacts, accès direct par offset, meilleure localité mémoire. Les risques le sont tout autant. Un champ ajouté dans un schéma mal conçu décale les offsets suivants ; il faut prévoir des blocs versionnés (`sinceVersion`, `blockLength`, `numInGroup`) et des champs d'extension en fin de bloc. L'**endianness** (ordre des octets d'un entier, généralement little-endian en SBE) doit être connue du décodeur. Les **valeurs sentinelles** (`nullValue`, `minValue`, `maxValue`) ne doivent jamais être confondues avec des valeurs métier. Les longueurs variables et les compteurs de groupes doivent être **bornés** avant toute lecture, sous peine de dépassement buffer ou de déni de service. Enfin, le **hash du schéma** doit être vérifié au démarrage ou au handshake : refuser une version inconnue vaut mieux que deviner.

**ITCH** est un flux de market data binaire, généralement diffusé en multicast, organisé par séquence de messages. On y retrouve des familles stables malgré les variations par venue : événements système (ouverture, pause, fermeture), répertoire d'instruments (tick size, lot, localisation), ajout d'ordre, ajout attribué à un participant, exécution d'ordre (`Order Executed`), annulation partielle ou totale (`Order Cancel`, `Order Delete`), trades non liés à un ordre visible, et enchères d'ouverture/clôture. **OUCH** est au contraire un protocole d'order entry binaire point à point : `Enter Order`, `Cancel Order`, `Modify Order`, `Replace Order`, avec des réponses `Accepted`, `Rejected`, `Executed`, `Canceled`, `Pending New`, `Pending Replace`, `Pending Cancel`. Les identifiants `User Order Reference` et `Order Token` portent la corrélation avec l'ordre interne, et la sémantique d'un `Modify` (notamment la perte éventuelle de priorité au carnet) doit être testée venue par venue.

Le point crucial du binaire est qu'un décalage d'un seul octet ne plante pas toujours : il produit un prix ou une quantité **plausible mais faux**. C'est plus dangereux qu'une exception. D'où la règle du **parsing défensif** : vérifier la taille totale du buffer, borner chaque offset et chaque longueur, valider les énumérations et les bornes métier, isoler chaque message dans son unité de traitement, et journaliser l'empreinte brute en cas de rejet. Un parseur doit renvoyer une erreur typée avec le tag ou l'offset fautif, jamais laisser remonter un `IndexError` ou un `KeyError` non maîtrisé.

### 2.4 Sécurité des sessions et interopérabilité

Une session FIX de production doit être **authentifiée** (identifiants de session, secret tournant ou certificat TLS mutuel) et **chiffrée** si le réseau n'est pas physiquement isolé. Les identifiants ne doivent jamais apparaître dans les logs, les messages de rejet ou les métriques. Le **moindre privilège** s'applique aux `CompID` : une session de market data ne doit pas pouvoir envoyer d'ordres, une session de compensation ne doit pas pouvoir annuler des ordres. Côté réseau, ajoutez filtrage par source, limitation de débit par session, contrôle de taille des messages, détection de réutilisation de séquence, révocation de certificats et rotation des secrets. Un flux multicast non authentifié peut être injecté ou empoisonné si l'accès au réseau n'est pas contrôlé : segmentation VLAN/VRF, IGMP snooping, filtres et signatures lorsque la venue les propose.

Un adaptateur ne se valide pas sur un seul message heureux. Construisez une **matrice de tests d'interopérabilité** avec un oracle clair (état attendu, sortie attendue, code de rejet attendu, trace attendue) :

| Famille | Scénarios à couvrir | Ce qu'on cherche à prouver |
| --- | --- | --- |
| Logon | nominal, mauvais secret, CompID inversés, version refusée, ResetOnLogon | La session ne s'ouvre que dans les conditions négociées |
| Séquences | gap simple, gap multiple, doublon `PossDupFlag`, GapFill, Reset | Le rejeu ne perd ni ne duplique aucun ordre |
| Timers | heartbeat manquant, TestRequest sans réponse, TCP coupé, demi-fermeture | La détection de panne et la reconnexion sont bornées |
| Ordres | New, Replace accepté/rejeté, Cancel en course avec un fill, tick invalide | Les états et la position restent cohérents |
| Market data | add/modify/delete, exécution puis suppression, gap, snapshot | Le carnet reconstruit est exact pour chaque séquence |
| SBE / binaire | ancien/nouveau schéma, longueur maximale, groupe vide, sentinelle | Le décodeur refuse proprement l'incompatible |
| Fuzzing | tronqué, longueur énorme, tag inconnu, checksum faux | Aucun crash, aucune valeur plausible fabriquée |

Automatisez ces tests dans la chaîne d'intégration continue (CI, Continuous Integration) et exécutez-les contre un simulateur conforme au dictionnaire ou un banc de test de la venue. Un adaptateur qui n'a jamais rencontré de gap ni de doublon en test ne les gérera pas en production.

### Pièges fréquents du protocole

- **Parser avec `split('|')`** sans contrôler BodyLength, checksum et valeurs autorisées : un champ contenant le séparateur ou un message tronqué passe inaperçu.
- **Traiter un gap** en ignorant les messages hors séquence ou en avançant le compteur local : vous perdez l'ordre ou mélangez deux histoires.
- **Réutiliser un `ClOrdID`** après timeout pour « gagner du temps » : la venue peut le considérer comme un doublon ou un nouvel ordre selon sa politique contractuelle.
- **Confondre `ExecType` (`150`) et `OrdStatus` (`39`)** : l'un décrit l'événement d'exécution, l'autre l'état de l'ordre ; les deux ne se déduisent pas toujours l'un de l'autre.
- **Supposer que le checksum protège l'intégrité contre un attaquant** : il détecte une corruption accidentelle, pas une falsification.
- **Oublier de persister** les compteurs de séquence et les correspondances d'identifiants avant l'envoi : un redémarrage suffit à créer un trou ou un doublon.
- **Croire qu'un schéma SBE récent peut lire un flux ancien** sans gestion de version : le résultat est une valeur fausse, pas une erreur.

## 5. L'application

**Objectifs du chapitre**

- Lire et produire des messages FIX/FIXT en comprenant les sessions, les séquences et les heartbeats.
- Distinguer les protocoles texte et binaires, et choisir un encodage selon la latence et le contrat.
- Reconnaître les messages de market data et d'ordre (ITCH/OUCH, SBE) et leurs champs critiques.
- Réaliser le TP 2 : construire, parser et valider un message FIX synthétique.

**Mise en pratique guidée**

- **2.2 TP 2 : Construire et parser un message FIX** — générer un `NewOrderSingle` synthétique, calculer le checksum, le parser et vérifier les champs critiques.
  - Étapes : Complément : séquenceur de session et gestion des gaps

## 6. La vérification

1. Quels champs composent l'en-tête et la queue FIX ?
2. À quoi servent les heartbeats et les test requests ?
3. Pourquoi les numéros de séquence sont-ils critiques ?
4. Quel est l'intérêt de SBE, et quel risque introduit-il ?
5. Pourquoi faut-il valider un message avant de l'utiliser ?

> **À retenir**
> Un message de trading est un **contrat versionné** : champs obligatoires, séquence, checksum, schéma et validation. Le format binaire réduit le coût mais augmente l'exigence de discipline sur les schémas et les versions.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Lire et produire des messages FIX/FIXT en comprenant les sessions, les séquences et les heartbeats.
> - Distinguer les protocoles texte et binaires, et choisir un encodage selon la latence et le contrat.
> - Reconnaître les messages de market data et d'ordre (ITCH/OUCH, SBE) et leurs champs critiques.
> - Réaliser le TP 2 : construire, parser et valider un message FIX synthétique.

**Durée** : 4 h · **Prérequis** : module 1, réseau, formats de données · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : module 1, savoir lire de l'ASCII et de l'hexadécimal, comprendre TCP (flux ordonné) et une session applicative ; l'endianness et les schémas binaires sont expliqués ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| FIX | Protocole texte standard de messages `tag=valeur` pour sessions d'ordres et d'exécution | Format lisible mais coûteux à parser ; chaque tag a une sémantique précise |
| En-tête / queue FIX | `8` BeginString, `9` BodyLength, `35` MsgType en tête ; `10` CheckSum en fin | Un checksum ou une longueur invalide impose le rejet et l'alerte |
| Session FIX | Connexion logique avec Logon, Heartbeat, TestRequest, ResendRequest, Logout | Une session sans contrôle de séquence peut perdre ou dupliquer des ordres |
| Numéro de séquence | Compteur croissant des messages émis et reçus dans chaque sens | Un gap déclenche resend ou reconnexion ; un reset non maîtrisé crée un trou |
| `PossDupFlag` / `OrigSendingTime` | Marque un message rejoué et donne son heure d'origine | Permet de détecter un rejeu tout en acceptant un vrai retransmis |
| FIXT | Extension de FIX pour des marchés/venues spécifiques | Même logique, mais attributs et règles supplémentaires à versionner |
| SBE | Encodage binaire à schéma versionné : champs à offsets fixes, entiers, blocs répétitifs | Très rapide et compact, mais un décalage de schéma produit des valeurs absurdes |
| ITCH | Flux de market data binaire d'une venue : ajouts, suppressions, exécutions, statuts | Conçu pour le haut débit ; chaque message a un type et une longueur connus |
| OUCH | Protocole binaire d'order entry d'une venue : envoi, amendement, annulation | Latence minimale, mais identifiants et états d'ordre à gérer strictement |
| Endianness | Ordre des octets d'un entier (big/little endian) | Lire un entier dans le mauvais sens donne un prix ou une quantité faux |
| Schéma versionné | Description explicite des champs, types, offsets et longueurs | Sans version, un déploiement peut casser silencieusement le décodage |
| Multicast | Diffusion d'un flux à plusieurs abonnés via un arbre réseau | Adapté au market data ; la perte et la récupération deviennent applicatives |

### Schéma : session FIX et message binaire

```text
session FIX (TCP)                         message SBE / ITCH (binaire)
  Logon 8=... 35=A 34=1 ...                 +--------+--------+---------+
  <---------------- Heartbeat 35=0          | type   | seq    | champs  |
  Heartbeat 35=0 -------------->            +--------+--------+---------+
  <---------------- TestRequest 35=1        | offset fixe selon schéma |
  <---------------- ResendRequest 35=2      +--------+--------+---------+
  <---- rejeu avec PossDupFlag=Y (43=Y)      longueur et endianness connues
  Logout 35=5 <---------------->            (toute ambiguity = rejet/alerte)
```

> **En production / hedge fund** : Les passerelles FIX conservent les numéros de séquence et l'état des ordres dans un stockage durable avant d'envoyer un accusé. Les messages rejoués sont acceptés uniquement selon la politique de session, et les rejets sont tracés avec le tag fautif. Pour SBE/ITCH/OUCH, le schéma est épinglé par version et le décodeur est testé avec des messages tronqués, invalides et de mauvaise endianness avant chaque mise à jour.
>
> **Erreur de débutant** : Parser FIX avec `split('|')` sans vérifier `BodyLength`/checksum, ignorer un gap de séquence, ou réutiliser un schéma SBE plus récent que le flux. En binaire, un décalage d'un octet ne plante pas toujours : il fabrique un prix ou une quantité plausible mais faux.
>
> **À savoir expliquer** : La différence entre FIX (texte, sessions) et SBE/ITCH/OUCH (binaire, schéma), le rôle de `ClOrdID`/`OrderID`, pourquoi un `ResendRequest` et `PossDupFlag` existent, et pourquoi le contrôle de séquence est une protection contre la perte et le rejeu. Expliquez aussi pourquoi ITCH sert le market data et OUCH l'order entry.

**FIX** est un protocole texte standardisé pour les sessions d'ordres et d'exécution. Chaque message est une suite de champs `tag=valeur` séparés par SOH (ou `|` dans les exemples), avec un en-tête (`8` BeginString, `9` BodyLength, `35` MsgType), un corps et une queue (`10` CheckSum). Les tags portent la sémantique : `11` ClOrdID, `55` Symbol, `54` Side, `38` OrderQty, `40` OrdType, `44` Price, `150` ExecType, `39` OrdStatus. Un message mal formé, un checksum faux ou une séquence inattendue doit être rejeté et tracé.

Une **session FIX** gère l'ouverture (`Logon`), les heartbeats (`0`), les test requests (`1`), les resets de séquence (`4`) et la déconnexion (`5`). Les numéros de séquence entrants et sortants doivent être strictement contrôlés ; un gap déclenche une demande de resend ou une reconnexion selon la politique. Les heartbeats détectent une connexion morte, mais un heartbeat trop agressif consomme du réseau et du CPU. Les `PossDupFlag` et `OrigSendingTime` permettent de gérer les rejeux.

**FIXT** ajoute des extensions et des profils pour des marchés spécifiques. **SBE** (*Simple Binary Encoding*) encode les messages en binaire avec un schéma versionné : champs à offset fixe, longueurs, enums et blocs répétitifs. Il réduit la taille et le coût de parsing, mais impose une gestion stricte du schéma, de l'endianness et des versions. Un décalage de schéma peut produire des valeurs absurdes sans erreur explicite.

**ITCH** est un protocole de market data souvent binaire, avec des messages d'ajout, modification, annulation, exécution et statut. **OUCH** est un protocole d'ordre binaire. Les deux utilisent des identifiants et des séquences ; la perte d'un message doit être détectée et corrigée par snapshot ou replay. Les messages de marché sont généralement diffusés en multicast, tandis que les ordres passent par des sessions dédiées.

Le choix d'encodage dépend du contrat et du profil : FIX est lisible, interopérable et riche, mais plus coûteux à parser ; SBE/ITCH/OUCH sont compacts et rapides, mais moins lisibles et plus sensibles au schéma. Beaucoup de plateformes utilisent FIX pour le contrôle et le post-trade, et un binaire pour le chemin critique.

### Anatomie d'un message FIX : en-tête, corps et queue

Un message FIX se lit de gauche à droite, mais sa validité se vérifie par couches. L'**en-tête standard** contient `8` (BeginString, version du protocole, toujours en premier), `9` (BodyLength, longueur en octets du message depuis le tag `35` jusqu'au délimiteur précédant `10`), `35` (MsgType, type de message), `49` (SenderCompID), `56` (TargetCompID), `34` (MsgSeqNum), `52` (SendingTime) et éventuellement `43` (PossDupFlag), `97` (PossResend), `122` (OrigSendingTime). Le **corps** dépend du MsgType : par exemple `11` ClOrdID, `55` Symbol, `54` Side, `38` OrderQty, `40` OrdType, `44` Price, `59` TimeInForce, `60` TransactTime, `21` HandlInst, `15` Currency, `207` SecurityExchange. La **queue** contient `10` CheckSum, sur trois chiffres, toujours en dernier.

| Tag | Nom | Rôle | Piège fréquent |
| --- | --- | --- | --- |
| 8 | BeginString | Version FIX | Mauvais début de message, rejet immédiat |
| 9 | BodyLength | Longueur du corps en octets | Calculé sur des caractères au lieu d'octets |
| 35 | MsgType | Type de message | Valeur inconnue, traitement générique dangereux |
| 49 / 56 | SenderCompID / TargetCompID | Identités de session | Inversion des CompID, boucle de logon |
| 34 | MsgSeqNum | Séquence du message | Reset sauvage, doublons non détectés |
| 52 | SendingTime | Heure d'envoi | Horloge non synchronisée, décalage |
| 10 | CheckSum | Somme modulo 256 | Séparateur ou champ modifié après calcul |
| 11 | ClOrdID | Identifiant client de l'ordre | Non unique, réutilisé après retry |
| 17 | ExecID | Identifiant d'exécution | Non persisté, réconciliation impossible |
| 37 | OrderID | Identifiant venue de l'ordre | Écrasé lors d'un replace mal géré |
| 150 / 39 | ExecType / OrdStatus | Type d'exécution / statut ordre | Confondre les deux lors du parsing |

Le **BodyLength** et le **CheckSum** ont des périmètres différents : `BodyLength` couvre le corps `35` à la fin du corps (hors `8`, `9` et `10`), tandis que le checksum couvre tout le message jusqu'au délimiteur SOH précédant `10`. Un `BodyLength` faux peut faire lire au parseur un message tronqué ou fusionner deux messages dans un flux TCP ; un checksum faux signale une corruption ou un mauvais calcul, mais ne protège pas contre un attaquant qui recalcule le checksum. Le checksum est un contrôle d'intégrité, pas un mécanisme d'authentification.

Le séparateur réel est le caractère SOH (octet 0x01), pas le caractère `|`. Les exemples pédagogiques remplacent SOH par `|` pour la lisibilité ; les implémentations de production doivent gérer exactement l'octet et ne jamais supposer un encodage ASCII pur si le dictionnaire autorise UTF-8 ou des champs binaires (par exemple `RawData` tag 96). Le **dictionnaire de données** (DataDictionary) décrit les types, les valeurs autorisées, les champs obligatoires et l'ordre des champs ; il doit être versionné et associé à la version FIX négociée au logon.

### Machine à états d'une session FIX

| État | Événement attendu | Action | État suivant |
| --- | --- | --- | --- |
| Déconnecté | Ouverture TCP | Démarrer timers, initier Logon | Logon envoyé |
| Logon envoyé | Logon accepté | Vérifier HeartBtInt, séquences, NextExpectedMsgSeqNum | Actif |
| Logon envoyé | Logon rejeté / timeout | Journaliser, backoff | Déconnecté |
| Actif | Message applicatif | Valider séquence, traiter, mettre à jour compteurs | Actif |
| Actif | Gap de séquence entrant | Envoyer ResendRequest ou séquence reset selon politique | Récupération |
| Actif | Heartbeat manquant | Envoyer TestRequest | Test en attente |
| Test en attente | Heartbeat reçu | Réinitialiser timer | Actif |
| Test en attente | Timeout | Déconnecter, alerter | Déconnecté |
| Actif | Logout reçu / envoyé | Attendre confirmation, fermer proprement | Déconnecté |
| Récupération | Messages rejoués reçus | Vérifier PossDupFlag, OrigSendingTime, appliquer ou ignorer | Actif |

Une session FIX est **duplex** : chaque côté maintient deux compteurs, `MsgSeqNum` sortant (incrémenté à chaque message émis, y compris Logon, Heartbeat, ResendRequest, Reject) et `MsgSeqNum` entrant attendu. Une désynchronisation peut venir d'un crash avant persistance du compteur, d'un reset non coordonné ou d'un bug de rejeu. La politique doit être **négociée au Logon** (par exemple `141=Y` ResetOnLogon, `789` NextExpectedMsgSeqNum) et documentée dans le contrat de session.

### Séquences, gaps, ResendRequest et PossDupFlag

Quand un message arrive avec `34` supérieur à la séquence attendue, plusieurs options existent :

1. **ResendRequest classique** : envoyer `35=2` avec `7=BeginSeqNo` et `16=EndSeqNo` (0 pour « jusqu'à la fin »), mettre en file les messages hors séquence, puis rejouer dans l'ordre.
2. **NextExpectedMsgSeqNum** : signaler la séquence attendue au Logon (`789`) et laisser le pair renvoyer uniquement ce qui manque.
3. **Reconnexion complète** : si l'écart est trop grand ou si le pair ne supporte pas le resend, couper la session et refaire un Logon avec reset explicite.
4. **SéquenceReset-GapFill** : le pair peut combler un trou de messages administratifs avec `35=4` et `123=Y` ; ne pas confondre avec un `SequenceReset-Reset` (`123=N`) qui force la séquence et peut masquer une perte de messages applicatifs.

Les messages rejoués portent `43=Y` (PossDupFlag) et `122=OrigSendingTime`. Le récepteur doit éviter de **réappliquer** un message déjà traité : il conserve un cache des identifiants applicatifs (ClOrdID, ExecID, OrderID) ou un journal de séquences traitées. Un doublon de `NewOrderSingle` non filtré crée un double ordre ; un doublon d'`ExecutionReport` double la position. Le `PossDupFlag` indique une possibilité de duplication, pas une certitude : la déduplication doit être applicative et persistante, pas seulement en mémoire.

Cas d'échec fréquent : le pair envoie un `ResendRequest` pour une plage incluant des messages de session (Logon, Heartbeat) qui ne doivent pas être rejoués applicativement. Le standard prévoit qu'ils soient remplacés par un `SequenceReset-GapFill`. Si votre implémentation rejoue un Logon ou un Heartbeat comme un message applicatif, vous créez des effets de bord. Autre piège : un `SequenceReset-Reset` reçu avec une séquence inférieure à l'attendue doit déclencher une alerte de sécurité et non un silence.

### Heartbeats, TestRequest et timers

`HeartBtInt` (tag `108`) est négocié au Logon et exprime l'intervalle en secondes entre messages. En pratique, chaque côté envoie un Heartbeat (`35=0`) s'il n'a pas émis d'autre message pendant l'intervalle, et considère la session morte après un multiple de l'intervalle (souvent 1,5 à 2,5 fois) sans réception. Un `TestRequest` (`35=1`, `112=TestReqID`) force le pair à répondre immédiatement par un Heartbeat contenant le même `112`. Le couple TestRequest/Heartbeat permet de distinguer une session silencieuse d'une session morte.

Les timers doivent être monotones (horloge murale pour l'audit, horloge monotone pour les timeouts). Les valeurs trop agressives (par exemple 1 seconde) génèrent du trafic et des faux positifs pendant les pics ; les valeurs trop laxistes retardent la détection de panne et laissent des ordres orphelins. Un heartbeat ne prouve pas que la logique applicative fonctionne : coupez aussi des contrôles de bout en bout (echo applicatif, statut de séquence, fraîcheur des messages) et surveillez le **temps depuis le dernier message utile**, pas seulement depuis le dernier Heartbeat.

### SBE : schémas versionnés et compatibilité

**SBE** (Simple Binary Encoding) décrit les messages dans un schéma XML : type de message, champs avec offsets, types primitifs, longueurs, constantes, enums, blocs répétitifs (groups) et dimensions variables. Le schéma est compilé en code généré ou interprété par un décodeur. Les gains sont réels : pas de parsing texte, tailles réduites, localité mémoire, possibilité de lecture directe par accès à offset fixe.

Les risques sont tout aussi réels :

- **Version de schéma** : un champ ajouté déplace les offsets suivants si le schéma n'a pas prévu d'espace de réserve. Utilisez des blocs versionnés (`sinceVersion`, `blockLength`, `numInGroup`) et des champs d'extension en fin de bloc.
- **Endianness et alignement** : SBE est généralement little-endian avec des types packed ou alignés ; un mauvais alignement ou un buffer non aligné peut ralentir ou produire des valeurs fausses.
- **Longueurs et bornes** : chaque champ à longueur variable (string, array) doit être borné avant lecture ; un acteur malveillant peut annoncer une longueur supérieure au buffer.
- **Valeurs sentinelles** : les types SBE utilisent souvent des valeurs nulles/sentinelles (`nullValue`, `minValue`, `maxValue`) ; les confondre avec des valeurs métier crée des prix ou quantités aberrants.
- **Groupes répétitifs** : la taille d'un groupe doit être validée contre le nombre d'éléments restants ; les compteurs négatifs ou énormes sont des vecteurs de déni de service.

Un déploiement SBE doit embarquer le **hash du schéma** dans le handshake ou dans les métadonnées, vérifier la compatibilité au démarrage, et refuser un message dont la version n'est pas supportée plutôt que de deviner. Les schémas doivent être stockés dans un registre versionné, avec des tests de compatibilité ascendante/descendante et des jeux d'essai golden.

### ITCH et OUCH : types de messages et sémantique

**ITCH** est un flux de market data binaire, généralement diffusé en multicast, organisé par séquence de messages. Les types varient selon la venue (NASDAQ ITCH, Cboe, etc.), mais on retrouve les familles suivantes :

| Famille | Rôle | Champs typiques | Point d'attention |
| --- | --- | --- | --- |
| System Event | Statut de session (ouverture, pause, fermeture) | Type, code d'événement | À traiter avant les messages de carnet |
| Stock Directory / Reference | Référence instrument, tick size, lot, localisation | Symbole, lot, côté | Versionner, rapprocher du référentiel |
| Add Order | Ajout d'un ordre au carnet | OrderReference, side, qty, prix, symbole | Identifiant unique dans la session |
| Add Order (MPID) | Ajout attribué à un participant | MPID, OrderReference | Ne pas confondre avec l'ordre anonyme |
| Order Executed | Exécution partielle/totale | OrderReference, qty exécutée, ExecID | Réduire la quantité au prix d'origine |
| Order Cancel | Annulation de tout ou partie | OrderReference, qty annulée | Vérifier la quantité restante |
| Order Delete | Suppression du carnet | OrderReference | Peut arriver après exécution totale |
| Trade | Trade non lié à un ordre visible | Prix, qty, symbole | Peut représenter un trade hors carnet |
| Cross Trade / NOII | Enchère d'ouverture/clôture | Prix, volume, side | Horaires et règles spécifiques |

**OUCH** est un protocole d'ordre binaire point à point (ou sur session dédiée), avec des messages tels que `Enter Order`, `Cancel Order`, `Modify Order`, `Replace Order`, et des réponses `Accepted`, `Rejected`, `Executed`, `Canceled`, `Pending New`, `Pending Replace`, `Pending Cancel`. Les identifiants `User Order Reference` / `Order Token` sont porteurs de la corrélation avec l'ordre interne. La sémantique de modification (quantité, prix, priorité perdue) et de cancel/replace diffère de FIX ; il faut la tester venue par venue et ne pas supposer qu'un `Modify` conserve la priorité au carnet.

### Parsing défensif et validation

Un parseur binaire ne doit jamais faire confiance aux longueurs ni aux compteurs. La procédure minimale est : vérifier la taille totale du buffer contre l'en-tête, vérifier que chaque offset et chaque longueur tiennent dans le buffer, valider les enums et les bornes métier, puis seulement construire l'objet applicatif. Refusez les messages tronqués, les longueurs nulles inattendues, les groupes répétitifs incohérents et les champs obligatoires absents. Pour les flux partagés, isolez chaque message dans une unité de traitement et journalisez l'empreinte brute en cas de rejet.

Le **parsing FIX** ajoute ses propres pièges : champs répétés (certains tags autorisés plusieurs fois, d'autres non), ordre des champs non significatif sauf pour l'en-tête, valeurs contenant le séparateur (échappement interdit en FIX classique, donc `RawData` binaire doit être encodé ou délimité selon le dictionnaire), tags personnalisés (`TUX` ou plages réservées) mal documentés. Utilisez un parseur qui retourne une erreur typée avec le tag fautif, pas un `IndexError` ou un `KeyError` non maîtrisé.

### Sécurité des sessions et des flux

Une session FIX de production doit être **authentifiée** par combination d'identifiants de session, mot de passe/secret tournant ou certificat TLS mutuel, et **chiffrée** si le réseau n'est pas physiquement isolé (TLS ou tunnel dédié). Les credentials ne doivent jamais apparaître dans les logs, les messages de rejet ou les métriques. Le **principe du moindre privilège** s'applique aux CompID : une session de market data ne doit pas pouvoir envoyer d'ordres ; une session de compensation ne doit pas pouvoir annuler des ordres.

Les protections réseau incluent : filtrage par adresse source, rate limiting par session, inspection de la taille des messages, détection de réutilisation de séquence, certificats révoqués, rotation des secrets et séparation des environnements (UAT, production, rejeu). Un flux multicast non authentifié peut être injecté ou empoisonné si l'accès au réseau n'est pas contrôlé : utilisez une segmentation VLAN/VRF, de l'IGMP snooping, voire des signatures ou des filtres si la venue les propose. Journalisez les connexions, les échecs de logon et les resets de séquence dans un système d'alerte.

### Tests d'interopérabilité et certification

Un adaptateur FIX/SBE/ITCH/OUCH ne se valide pas sur un seul message heureux. Construisez une **matrice de tests d'interopérabilité** :

- Logon nominal, mauvais mot de passe, CompID inversés, version refusée, HeartBtInt invalide, ResetOnLogon.
- Gap simple, gap multiple, resend pendant le trafic, doublons avec `PossDupFlag`, `SequenceReset-GapFill`, `SequenceReset-Reset`, message hors séquence.
- Heartbeat manquant, TestRequest sans réponse, coupure TCP brutale, demi-fermeture, reconnexion avec séquence non resynchronisée.
- Ordres : New, Replace (prix, quantité, rejet), Cancel, Cancel/Replace en course avec un fill, rejet de prix hors tick, rejet de quantité, rejet de session fermée.
- Market data : add/modify/delete, exécution partielle suivie d'une suppression, gap, snapshot + incréments, redémarrage pendant le snapshot.
- SBE : schéma ancien/nouveau, champ d'extension absent, longueur variable maximale, groupe vide, valeur sentinelle, endianness.
- Fuzzing : messages tronqués, longueurs négatives ou énormes, tags inconnus, valeurs non numériques, checksum faux.

Chaque test doit avoir une **oracle** : état attendu, sortie attendue, code de rejet attendu et trace attendue. Automatisez-les dans la CI et exécutez-les contre un banc de test de la venue ou un simulateur conforme au dictionnaire. Un adaptateur qui n'a jamais vu de gap ni de doublon en test ne les gérera pas en production.

## 2.1 Sécurité et contrôle des messages

Ne faites jamais confiance à un message externe : validez la longueur, les champs obligatoires, les types, les enums, les plages de prix et de quantité, et la cohérence des identifiants. Rejetez les messages trop grands, les tags inconnus critiques, les séquences dupliquées et les timestamps aberrants. Journalisez le message brut (ou une empreinte) et la décision de validation, avec une rétention conforme.

Une session FIX doit être authentifiée et, si le réseau n'est pas dédié, chiffrée. Les credentials ne doivent pas être dans le code ou les logs. Un **kill switch** doit pouvoir annuler les ordres ouverts et bloquer les nouveaux envois, indépendamment du composant défaillant.

### Modèle de menace et contre-mesures

Les menaces sur une passerelle de messages sont à la fois **externes** et **internes**. Côté externe : injection de faux messages sur un flux multicast mal isolé, rejeu de séquences, épuisement de ressources par messages énormes ou groupes répétitifs, exploitation d'un parseur non borné, vol de credentials, attaque par déni de service sur le Logon. Côté interne : bug de sérialisation, configuration erronée d'un CompID, schéma SBE déployé sur un seul côté, journalisation de secrets, absence de contrôle d'accès sur le replay.

Les contre-mesures sont surtout **structurelles** : segmentation réseau, authentification mutuelle, validation bornée avant allocation, quotas par session, séparation des rôles, rotation des secrets, journal immuable et revue des schémas. Un contrôle de sanity sur les prix, quantités et horodatages complète la validation syntaxique : un message syntaxiquement valide mais économiquement absurde (prix à 0, quantité à 10^9, timestamp dans le futur) doit être rejeté ou quarantiné, avec un motif exploitable par le support. Ne stockez pas de données sensibles inutilement : tronquez ou hash ez les identifiants de compte dans les logs lorsque ce n'est pas nécessaire à l'audit, et chiffrez les journaux contenant des données client.

## 2.2 TP 2 : Construire et parser un message FIX

**Objectif** : générer un `NewOrderSingle` synthétique, calculer le checksum, le parser et vérifier les champs critiques.

```python
from __future__ import annotations


fields = [
    "35=D",
    "49=CLIENT",
    "56=VENUE",
    "34=1",
    "52=20261224-10:00:00.000",
    "11=ORD-0001",
    "55=AAPL",
    "54=1",
    "38=100",
    "40=2",
    "44=150.25",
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

**Travail demandé** :

1. Pourquoi le `BodyLength` et le checksum sont-ils calculés sur des portions différentes du message ? Quel risque si l'un est faux ?
2. Ajoutez un champ `59=1` (TimeInForce) et vérifiez que le checksum change. Pourquoi un simple ajout de champ peut-il casser un parser naïf ?
3. Un message arrive avec `34=5` alors que la séquence attendue est `34=4`. Quelles actions et quels logs ?
4. Comparez FIX et SBE pour un flux de 500 000 messages/s : taille, CPU, lisibilité, schéma, diagnostic.
5. Quels champs devez-vous journaliser pour reconstituer un ordre après incident, sans stocker de données sensibles inutiles ?

**Résultat attendu** : `type=D id=ORD-0001 symbole=AAPL`, `side=1 qty=100 prix=150.25`, `checksum` valide, `manquants=[]`, `statut=OK`. La valeur exacte du checksum dépend de l'encodage et du séparateur ; vérifiez toujours avec le message complet.

### Complément : séquenceur de session et gestion des gaps

```python
from __future__ import annotations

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
print("\n".join(events))
print(f"expected={expected} processed={processed} buffer_restant={sorted(buffer)}")
```

**Lecture** : à la réception de `seq=5` alors que `expected=4`, le message est mis en quarantaine et un `ResendRequest(4, 4)` serait émis ; les messages `6` et `7` suivants restent bufférisés sans être appliqués. Le doublon `5` est ignoré. Quand `4` arrive, le tampon est vidé dans l'ordre. En production, le tampon doit être borné (taille et durée) : un trou non comblé doit mener à une reconnexion ou à un snapshot plutôt qu'à une croissance mémoire non bornée.

### Lecture pas à pas du TP 2 et des messages binaires

| Étape / contrôle | Ce qu'il fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Découpage des champs | Sépare les `tag=valeur` et repère l'en-tête et la queue | `type=D`, `id=ORD-0001`, `symbole=AAPL` | Un séparateur ou un champ vide mal géré décale tous les tags |
| Champs obligatoires | Vérifie la présence de `8`, `9`, `35`, `10` et des tags métier | `manquants=[]`, `statut=OK` | Un message sans `BodyLength` ou `CheckSum` ne doit jamais être accepté |
| Longueur et checksum | Recalcule la longueur du corps et la somme de contrôle | Checksum valide pour le message fourni | La valeur exacte dépend du séparateur et de l'encodage : testez le message complet |
| Décodage métier | Convertit `Side=1`, `OrderQty=100`, `Price=150.25` | `side=1 qty=100 prix=150.25` | Un prix en flottant ou des unités différentes (cents vs unités) fausse le contrôle |
| Session et séquence | Vérifie le numéro attendu, détecte gap, doublon ou rejeu | Comportement ResendRequest/PossDup conforme à la politique | Un `PossDupFlag=Y` ne signifie pas « ordre à exécuter deux fois » |
| Schéma SBE/ITCH | Lit les champs à offsets fixes selon la version et l'endianness | Champs cohérents avec le type de message | Un schéma décalé ou un mauvais endianness produit des valeurs plausibles mais fausses |
| Validation finale | Rejette ou accepte le message et trace le motif | `statut=OK` pour le message de test | Ne pas journaliser le message brut en cas de rejet rend le diagnostic impossible |

Pour le TP 2, ajoutez un test avec un checksum faux, un champ manquant et un numéro de séquence inattendu. Pour ITCH/OUCH et SBE, testez aussi un message tronqué et un message d'une version de schéma différente : le décodeur doit échouer explicitement, jamais fabriquer un prix ou une quantité.

### Dépannage

- **Checksum faux** : séparateur, encodage, champs ajoutés ou longueur incorrecte.
- **Session qui boucle** : séquence, heartbeats, logon ou credentials ; inspectez les deux côtés et les logs bruts.
- **Champ illisible** : tag inconnu, valeur vide, mauvais type ou schéma SBE incompatible.

## 2.3 Quiz

1. Quels champs composent l'en-tête et la queue FIX ?
2. À quoi servent les heartbeats et les test requests ?
3. Pourquoi les numéros de séquence sont-ils critiques ?
4. Quel est l'intérêt de SBE, et quel risque introduit-il ?
5. Pourquoi faut-il valider un message avant de l'utiliser ?

> **À retenir**
> Un message de trading est un **contrat versionné** : champs obligatoires, séquence, checksum, schéma et validation. Le format binaire réduit le coût mais augmente l'exigence de discipline sur les schémas et les versions.
<!-- DETAIL:FIN -->
