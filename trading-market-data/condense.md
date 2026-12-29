# Version condensée — Trading & Market Data Infrastructure

Ce parcours essentiel se lit en 2 à 4 heures : chaque chapitre condense un module du cours, en présente les définitions, les mécanismes, les analogies et les pièges, puis renvoie au cours complet pour approfondir. Pour chaque notion, le lien placé près du concept concerné pointe vers la section précise correspondante.

## 1. Panorama du trading et de l'infrastructure

### 1.1 Le vocabulaire qui structure tout le reste

Avant de parler de serveurs, de réseaux ou de protocoles, il faut nommer les objets métier. Une **venue** est le lieu où un ordre peut s'exécuter : bourse électronique, dark pool, internalisateur, système de négociation alternatif ou même un système interne. Un **carnet d'ordres** (limit order book, LOB) est la liste des intentions d'achat et de vente, organisée par prix puis par priorité d'arrivée. Le **best bid** (meilleure offre d'achat) et le **best ask** (meilleure offre de vente) sont les deux extrêmes visibles de ce carnet ; leur différence est le **spread**, coût implicite d'une exécution immédiate. La **liquidité** mesure la capacité à exécuter une quantité sans déplacer fortement le prix, et le **slippage** est l'écart entre le prix espéré et le prix réellement obtenu. Un **tick** est un événement de marché horodaté : un trade, une modification du carnet, un changement de statut de session. Enfin, le **tick-to-trade** est le délai entre la réception d'un tick et l'envoi d'un ordre ; c'est la métrique cardinale pour juger un pipeline de décision.

analogie utile : le carnet est un marché aux poissons où chaque vendeur affiche un prix et une quantité, et où les acheteurs font la queue derrière le meilleur prix. Le prix affiché n'est pas une vérité économique, seulement le point d'intersection local de l'offre et de la demande à cet instant. Dès qu'un ordre arrive, qu'une annulation tombe ou qu'une exécution survient, l'équilibre change. C'est pourquoi une plateforme ne manipule pas une « photo » abstraite du marché, mais un flux d'événements ordonnés qu'elle doit reconstruire exactement.

Le vocabulaire complète ce tableau avec l'**exécution** (confirmation totale ou partielle d'un ordre), la **TCA** (Transaction Cost Analysis, analyse des coûts d'exécution), le **VWAP** (Volume Weighted Average Price, prix moyen pondéré par les volumes), la **colocation** (hébergement des serveurs au plus près des moteurs de la venue) et la **conformité** (ensemble des obligations légales et réglementaires : audit, conservation, reporting). Pour chaque terme, posez-vous la question : quelle décision technique dépend de sa précision ? Un prix stocké en flottant rend les égalités dangereuses ; une séquence absente rend le rejeu impossible ; un horodatage sans fuseau rend toute la télémétrie fausse.

[Approfondir : vocabulaire et microstructure →](cours-complet.html#10-comprendre-les-concepts)

### 1.2 Deux chemins séparés : market data et order entry

Un système de trading n'est pas un tuyau unique. Il relie deux familles de flux aux propriétés opposées. Le **market data** est le plus souvent diffusé en **multicast** (un émetteur envoie un paquet à un groupe d'abonnés) vers de nombreux consommateurs : c'est un flux descendant, tolérant à une architecture de diffusion large, mais où la perte de paquets et la récupération deviennent des problèmes applicatifs. L'**order entry** est au contraire une session point à point, authentifiée et séquencée, entre la passerelle et la venue : c'est un flux montant où chaque message a une conséquence financière. Le market data peut être perdu puis récupéré par snapshot ; un ordre ne se « rattrape » pas par un simple retry aveugle.

Cette asymétrie explique les choix d'architecture. Le chemin market data privilégie la bande passante, la localité et la latence de propagation ; le chemin ordre privilégie la fiabilité, l'identification stable et la traçabilité. Une passerelle qui traite les deux avec le même modèle de session ou le même mécanisme de retry commet une erreur de conception. De même, la colocation a un sens seulement si l'ensemble de la chaîne — propagation, ingestion, décision, risque, sortie — est mesuré : un étage à 5 ms annule le bénéfice d'un maillon à 5 µs.

```text
venue --market data--> réception -> décodage -> carnet -> signal
                                                  |
                                            décision de trading
                                                  v
order entry -> contrôles pré-trade -> session venue -> ordre
                                                  |
         accusé <- venue <- exécutions, rejets, amendements
                                                  v
                    position -> réconciliation -> stockage et audit
```

Chaque flèche de ce schéma correspond à un composant qui a un état, un budget de latence et un mode de panne. Un bon réflexe consiste à dessiner ce schéma pour chaque stratégie, puis à annoter chaque flèche avec son protocole, sa séquence, son horodatage et son propriétaire. Les confusions les plus fréquentes naissent là : comparer un délai de bout en bout mesuré sur le market data à un accusé d'ordre mesuré sur une autre horloge, ou croire qu'un carnet valide il y a une seconde est encore exploitable.

### 1.3 Microstructure, types d'ordres et venues

La **microstructure** étudie la façon dont le mécanisme d'appariement transforme les intentions en prix et en exécutions. Deux notions comptent pour l'ingénieur : la **priorité** (prix d'abord, puis temps d'arrivée, parfois taille ou contrepartie) et la **sélection adverse** (le fournisseur de liquidité risque d'être exécuté précisément quand le prix va bouger contre lui). La **liquidité cachée** — icebergs, ordres pegged, dark pools — montre que le carnet visible n'est qu'une partie de l'offre. La **fragmentation** répartit cette liquidité entre plusieurs venues, et le **routage intelligent** (Smart Order Router, SOR) la choisit selon le prix, la taille, les frais et la latence. Un ordre routé sur plusieurs venues n'est pas atomique : un reliquat peut rester non couvert, c'est le **risque de legging**.

Les types d'ordres forment un catalogue de sémantiques à connaître avant d'écrire un seul contrôle :

| Type | Comportement | Piège principal |
| --- | --- | --- |
| Market | Exécute au mieux disponible, sans limite de prix | Balayage du carnet, slippage extrême en marché mince |
| Limit | Prix maximal à l'achat, minimal à la vente | Rejet si le prix n'est pas un multiple du tick |
| Stop / stop-limit | Déclenché par un prix de référence, puis market ou limit | Le déclenchement peut être sauté par un gap |
| Iceberg / réserve | Affiche une pointe et recharge la partie cachée | La partie cachée perd souvent la priorité |
| Pegged | Suit une référence (bid, ask, mid) avec décalage | Repricing en rafale, explosion du débit de messages |
| Post-only | Refuse de croiser ; reste maker | Rejets en boucle si la stratégie réessaie aussitôt |
| IOC / FOK | Exécute immédiatement le disponible / exige tout | Gestion des reliquats et des échecs partiels |
| GTC / GTD / GTT | Durée de vie explicite | Ordre purgé par la venue, à réconcilier chaque jour |

Les **venues** elles-mêmes ont des profils différents : bourses « lit » à carnet visible, dark pools à carnet caché, internalisateurs, systèmes de type ECN/ATS, plateformes de demande de cotation (RFQ), enchères périodiques. Choisir une venue n'est pas comparer un spread, mais un coût total par exécution : frais maker/taker, connectivité, données, taux de fill, profondeur, conformité et risque de contrepartie. Un ordre post-only qui devient taker, ou un ordre caché exécuté au mauvais moment, peut coûter plus cher que le spread affiché ne le laisse croire.

### 1.4 Cycle de vie d'un ordre, latence et horloges

Le **cycle de vie d'un ordre** est une succession d'états chacun porteur d'une preuve : intention interne, contrôles pré-trade, envoi, attente d'accusé, accepté, partiellement exécuté, exécuté totalement, annulation demandée ou confirmée, remplacé, rejeté, expiré. Deux pièges reviennent sans cesse. D'abord la **course condition** : un ordre d'annulation peut arriver après une exécution partielle ou totale ; la réalité de la venue (le fill) primer sur l'optimisme local (l'annulation). Ensuite la persistance des identifiants : la correspondance entre l'identifiant client (`ClOrdID`) et l'identifiant attribué par la venue (`OrderID`) doit être écrite avant l'envoi, jamais après, sinon un crash rend l'ordre impossible à retrouver.

La **latence** se décompose en étages : propagation réseau, pile noyau et ingestion, décodage, mise à jour du carnet, décision, contrôle de risque, sérialisation, envoi, appariement chez la venue, retour de l'exécution. Chaque étage a une médiane et une **queue** (p99, p99.9) très différentes : un budget qui ne regarde que la moyenne masque les incidents qui coûtent de l'argent. Les **horloges** sont l'autre source d'erreur majeure. NTP (Network Time Protocol) donne une précision de l'ordre de la milliseconde à la dizaine de millisecondes ; PTP (Precision Time Protocol, IEEE 1588) atteint la submicroseconde en colocation avec un grandmaster dédié et des commutateurs compatibles. Soustraire un horodatage de venue d'un horodatage local sans bornage de l'offset mesure surtout l'écart d'horloge. Enfin, l'**âge** d'une donnée compte autant que son exactitude : un prix juste mais vieux de 500 ms peut être plus dangereux qu'une absence de prix.

### 1.5 Capacité, conformité et coût opérationnel

Le **modèle de capacité** répond à une question simple : combien de messages par seconde, combien de symboles, combien de gigaoctets par jour, avec quelle marge pour les rafales ? On le construit en partant du nombre de symboles suivis, du taux de messages par symbole en régime nominal et en pic (ouverture, clôture, annonce macroéconomique), du taux de rafale, puis en dimensionnant chaque étage : réception réseau, décodage, carnet, stockage, réplication, requêtes analytiques. Le **budget de latence** se fait dans l'autre sens : on fixe le p99 cible de bout en bout, puis on le répartit entre étages et on vérifie chaque étage par la mesure. Un budget sans mesure n'est qu'un vœu.

La **conformité** n'est pas un module ajouté à la fin : c'est un produit du système. Les régimes varient selon la juridiction — en Europe, MiFID II / MiFIR encadrent la meilleure exécution, la transparence, la déclaration des transactions, la conservation et la synchronisation des horloges, avec des précisions opérationnelles dans les normes techniques RTS (Regulatory Technical Standards) ; aux États-Unis, la Reg NMS structure la fragmentation et la Rule 15c3-5 impose des contrôles pré-trade pour l'accès direct au marché. Le socle commun est toujours le même : chaque ordre, amendement, annulation, rejet et changement de configuration doit être horodaté, attribuable et conservé dans un journal protégé contre l'altération. Un système rapide mais non auditable est inutilisable en production.

Enfin, le **coût total de possession** (TCO, Total Cost of Ownership) dépasse la facture des serveurs : colocation, fibres, alimentation, refroidissement, licences de données, stockage des ticks, observabilité, environnements de recette, astreinte et audits. La question n'est jamais « quelle est la latence la plus faible ? » mais « quelle latence est nécessaire pour la valeur créée, et à quel coût durable ? ». Une architecture hybride — recherche et backtests dans le cloud, exécution et market data critique en colocation — est souvent le compromis raisonnable, à condition de documenter les domaines de défaillance et de tester la cohérence des sessions lors des bascules.

```bash
# Exemple de vérification minimale d'une synchronisation d'horloge
chronyc tracking        # dérive et offset NTP
timedatectl status      # état de la synchronisation système
```

### Pièges fréquents du panorama

- Confondre **latence** (délai d'un événement) et **débit** (volume par seconde) : un système peut être très rapide sur chaque message et incapable d'absorber une rafale.
- Comparer un **tick-to-trade** local avec un **round-trip** vers la venue : ce ne sont ni les mêmes points de départ, ni les mêmes horloges.
- Utiliser un **carnet** après un gap de séquence parce que « le prix a l'air normal ». Un prix plausible peut être faux.
- Représenter les **prix** en flottants binaires et croire que l'égalité ou la somme seront exactes.
- Oublier qu'une **venue** peut suspendre un instrument, élargir ses bandes de prix ou purger des ordres en fin de séance : le statut de session est une donnée de trading à part entière.
- Dessiner une architecture sans annoter les **budgets de latence**, les modes de panne et les propriétaires : le schéma devient une illustration, pas un document de conception.

> **À retenir** — Un système de trading relie deux flux asymétriques : un market data diffusé et reconstructible, un order entry authentifié et non idempotent par nature. Le vocabulaire (carnet, spread, liquidité, tick, slippage, TCA) fixe les exigences techniques ; la microstructure et les types d'ordres dictent les contrôles ; la latence n'a de sens que décomposée et mesurée sur des horloges cohérentes ; et la conformité fait partie du produit, pas de l'emballage.

[Approfondir : modèle de capacité →](cours-complet.html#11-modele-de-capacite)
[Approfondir : TP 1 et budget de latence →](cours-complet.html#12-tp-1-modele-de-flux-et-budget)

## 2. FIX, FIXT, SBE, ITCH et OUCH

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

[Approfondir : anatomie, états et SBE →](cours-complet.html#20-comprendre-les-concepts)
[Approfondir : sécurité et contrôle des messages →](cours-complet.html#21-securite-et-controle-des-messages)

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

[Approfondir : TP 2, construire et parser un message FIX →](cours-complet.html#22-tp-2-construire-et-parser-un-message-fix)

### Pièges fréquents du protocole

- **Parser avec `split('|')`** sans contrôler BodyLength, checksum et valeurs autorisées : un champ contenant le séparateur ou un message tronqué passe inaperçu.
- **Traiter un gap** en ignorant les messages hors séquence ou en avançant le compteur local : vous perdez l'ordre ou mélangez deux histoires.
- **Réutiliser un `ClOrdID`** après timeout pour « gagner du temps » : la venue peut le considérer comme un doublon ou un nouvel ordre selon sa politique contractuelle.
- **Confondre `ExecType` (`150`) et `OrdStatus` (`39`)** : l'un décrit l'événement d'exécution, l'autre l'état de l'ordre ; les deux ne se déduisent pas toujours l'un de l'autre.
- **Supposer que le checksum protège l'intégrité contre un attaquant** : il détecte une corruption accidentelle, pas une falsification.
- **Oublier de persister** les compteurs de séquence et les correspondances d'identifiants avant l'envoi : un redémarrage suffit à créer un trou ou un doublon.
- **Croire qu'un schéma SBE récent peut lire un flux ancien** sans gestion de version : le résultat est une valeur fausse, pas une erreur.

> **À retenir** — FIX est un protocole texte lisible, mais sa difficulté réside dans la session : séquences, heartbeats, resend, déduplication persistante. SBE, ITCH et OUCH sont compacts et rapides mais sensibles au schéma, à l'endianness et aux offsets ; un octet décalé fabrique un prix plausible. ITCH diffuse le market data, OUCH porte les ordres. La sécurité des sessions et les tests d'interopérabilité font partie du contrat de production, pas d'une étape optionnelle.

## 3. Market data, multicast et carnets d'ordres

### 3.1 Snapshot, incréments et séquence : la mécanique de synchronisation

Le market data n'est pas une suite de cotations indépendantes : c'est un **état complet** (le **snapshot**) accompagné de **changements** (les **incréments**), numérotés par une **séquence** croissante. Le snapshot donne le carnet à un instant et à une séquence de référence `S_snap` ; chaque incrément décrit un ajout, une modification, une suppression ou une exécution. Le **gap de séquence** est un saut dans la numérotation attendue : le carnet est alors incomplet ou incohérent, même si chaque message reçu est syntaxiquement valide. Un **carnet croisé** (best bid supérieur ou égal au best ask) est un autre symptôme d'incohérence : il rend toute décision dangereuse.

La procédure correcte de synchronisation tient en six gestes. D'abord, **s'abonner aux incréments** (ou les mettre en buffer) avant de demander le snapshot, sinon la fenêtre entre l'image et l'abonnement est perdue. Ensuite, recevoir le snapshot avec sa séquence `S_snap`. Puis bufferiser les incréments arrivés pendant le transfert, écarter ceux de séquence inférieure ou égale à `S_snap` (déjà inclus), et appliquer strictement ceux de `S_snap+1` à la suite. Vérifier qu'aucun trou ne sépare le snapshot du premier incrément : sinon le snapshot est périmé ou le flux a un gap, et il faut recommencer. Valider l'état (spread non croisé, quantités positives, niveaux cohérents, checksum si fourni). Enfin, **basculer atomiquement** le carnet reconstruit vers les consommateurs, sans jamais exposer un état intermédiaire.

```text
flux: snapshot(100) -> inc(101) -> inc(102) -> [103 perdu] -> inc(104)
carnet:    valide       valide      valide      GAP détecté
                                                  |
                       geler la décision, marquer INCOMPLET,
                       demander un snapshot ou un replay, reprendre >= 104
```

Le **replay** (rediffusion d'un flux ou d'un historique) sert à la fois à récupérer et à tester. Un snapshot de secours — un snapshot plus ancien complété par le journal local des incréments — est souvent plus rapide et plus fiable qu'un snapshot à chaud en pleine rafale. Conservez donc un journal local numéroté et sachez jusqu'où vous pouvez remonter. Le piège classique est de reconstruire le carnet uniquement à partir d'incréments depuis le démarrage : sans snapshot initial, l'état de départ est faux, et rien ne le signale.

[Approfondir : séquences, gaps et récupération →](cours-complet.html#31-sequences-gaps-et-recuperation)

### 3.2 Canaux, protocoles et types de flux

Un flux de production combine plusieurs **canaux** qui n'ont ni la même cadence, ni la même sémantique, ni le même mode de défaillance. Les confondre conduit à des erreurs subtiles : mélanger des trades confl atés avec des incréments complets fausse un VWAP ; ignorer un flux de statut de session conduit à envoyer un ordre sur un marché en pause.

| Canal | Contenu | Cadence | Rôle critique |
| --- | --- | --- | --- |
| Snapshot | État complet, statuts, références | À la demande / périodique | Amorçage et récupération |
| Incréments L2 | Meilleures limites et niveaux agrégés | Événementiel | Top-of-book et profondeur |
| Incréments MBO | Ordres individuels (ajout, modification, suppression) | Événementiel | File d'attente et simulation d'exécution |
| Trades et exécutions | Prix, quantité, côté agresseur, identifiants | Événementiel | VWAP, TCA, marquage |
| Statuts de session | Ouverture, pause, reprise, clôture | Rare | Autorisation d'envoi, gestion des ordres |
| Données de référence | Tick size, lot, devise, calendrier | Journalière / à chaud | Validation des ordres |
| News et événements | Annonces, suspensions, corporate actions | Ad hoc | Contexte et risque |

Le choix du protocole n'est pas neutre : **FIX** convient aux snapshots et aux flux lents, **SBE** aux flux binaires à schéma, **ITCH** ou des protocoles propriétaires au multicast haut débit, **WebSocket/HTTP** à la distribution externe et aux tableaux de bord. Un flux WebSocket pratique pour un écran n'a pas sa place dans le chemin de décision d'une stratégie sensible à la latence. Les contraintes contractuelles — droits de redistribution, niveau de service, capacité de rejeu, observabilité — pèsent autant que la performance brute. Vérifiez aussi les **licences** : un flux acheté pour l'affichage n'est pas toujours utilisable pour du trading automatisé ou revendu. L'**équité d'accès** et les règles de marché (limites de débit, bandes de prix, disjoncteurs) font partie du contrat au même titre que la spécification technique.

[Approfondir : canaux et protocoles →](cours-complet.html#30-comprendre-les-concepts)

### 3.3 Multicast : adhésion, pertes et observabilité

Le **multicast IP** permet à un émetteur de diffuser un paquet vers un groupe d'abonnés sans dupliquer le trafic à la source. L'adhésion se fait côté hôte par **IGMP** (Internet Group Management Protocol) en IPv4, ou MLD en IPv6, et dans le réseau par **PIM** (Protocol Independent Multicast) qui construit l'arbre de distribution. Les routeurs ne dupliquent les paquets que vers les branches où des récepteurs sont inscrits. C'est efficace pour l'émetteur, mais cela crée des modes de panne spécifiques.

D'abord la **perte** : UDP ne retransmet pas, et un paquet perdu crée un gap de séquence, parfois plusieurs messages dans une rafale. Ensuite le **désordre** : plusieurs chemins ou mécanismes de réplication peuvent livrer les paquets hors ordre ; le récepteur doit bufferiser par séquence. Vient la **duplication** : un paquet peut arriver deux fois, il faut dédupliquer. Le **fan-out** joue aussi : un abonné qui rejoint le groupe tard ne reçoit pas l'historique et doit demander un snapshot. La **fragmentation** IP est dangereuse : un message plus grand que la MTU est découpé et la perte d'un fragment perd tout le datagramme ; préférez des messages bornés et testez la taille maximale. Enfin les **buffers** : un consommateur trop lent fait déborder le buffer noyau ou le ring de la carte réseau, et les paquets disparaissent silencieusement.

Analogie : le multicast ressemble à une diffusion radio. L'émetteur parle une fois, tout le monde entend, mais celui qui branche son poste en retard a manqué le début et celui qui a du bruit perd des mots. La responsabilité de la récupération appartient à l'auditeur, pas à la station. D'où l'importance de l'**observabilité** : compteurs de paquets par flux, gaps par séquence, drops NIC (Network Interface Card, carte réseau) et socket, latence de réception, débit par canal. Un flux multicast sans métriques de perte est ingérable : vous ne découvrirez le problème que le jour où un carnet sera faux.

```bash
# Diagnostiquer l'adhésion et les pertes côté hôte
ip maddr show dev eth0          # groupes multicast rejoints
ip -s link show eth0            # compteurs RX/TX et erreurs
ethtool -S eth0 | grep -i drop  # drops détaillés par la carte
cat /proc/net/igmp              # adhésions IGMP vues par le noyau
```

### 3.4 MBP, MBO, conflation et algorithmes de carnet

Deux niveaux de détail coexistent. Le **MBP** (Market By Price) agrège les ordres par niveau de prix : c'est la **profondeur** L2, compacte et suffisante pour le top-of-book. Le **MBO** (Market By Order) conserve chaque ordre individuellement avec son identifiant, sa quantité, sa priorité et son horodatage ; il permet de reconstituer la file d'attente à un prix, de simuler des exécutions et d'étudier la microstructure, au prix d'un volume et d'une sensibilité aux gaps bien plus élevés. La **conflation** consiste à ne garder que la dernière valeur d'un symbole ou d'un niveau sur une fenêtre, réduisant le débit mais supprimant les états intermédiaires. Elle est acceptable pour un tableau de bord, inacceptable pour un calcul de file d'attente ou de market making. Si la venue conflate, l'information est perdue avant vous ; si vous conflatez localement, vous maîtrisez la politique mais payez le débit d'entrée. Dans tous les cas, la conflation doit être déclarée : fenêtre, clé, timestamp conservé, effet sur les séquences.

Un carnet **L2** se représente par deux tables `prix -> quantité` (bid et ask) avec accès au meilleur niveau, mise à jour, suppression et itération des `k` meilleurs niveaux. En Python, un dictionnaire donne un accès O(1) mais le meilleur niveau exige un tri ou une structure ordonnée ; en C++ ou Rust, une carte ordonnée, un arbre ou un tas indexé donne O(log n) ou O(1) amorti. Un carnet **MBO** ajoute une table `order_id -> (prix, côté, quantité, priorité, timestamp)` et des index par prix. Les événements doivent être validés : un `delete` sur un ordre inconnu, une exécution supérieure à la quantité restante, un `add` avec un identifiant déjà présent sont des signaux d'incohérence à journaliser et à traiter.

| Erreur courante | Conséquence | Remède |
| --- | --- | --- |
| Prix en flottant binaire | Arrondis, égalités fausses | Entiers en ticks ou décimaux exacts |
| Niveau à quantité zéro non supprimé | Meilleur niveau fantôme | Supprimer dès la quantité nulle |
| `modify` traité comme delete + add | Perte de priorité | Appliquer la sémantique de modification |
| Unités mélangées (centimes, ticks, unités) | Prix ou quantité faux | Normaliser à l'ingestion, documenter l'unité |
| Carnet partagé sans isolation | Mutation concurrente | Copie immuable ou structure dédiée par consommateur |

Enfin, la **redondance de sources** (flux A et flux B, ou primaire et secours) ne doit pas être un mélange aveugle. Une politique robuste combine **santé** (fraîcheur, gaps, débit, erreurs de parsing), **cohérence** (comparaison des meilleures limites et des séquences), **hystérésis** (ne pas basculer sur un écart transitoire), **hystérésis de retour** (attendre la stabilité avant de revenir au primaire) et **journalisation** de chaque bascule. Deux sources peuvent différer légitimement (latence, conflation, périmètre, horaire de session) ; comparez ce qui est comparable, ne mélangez jamais les incréments de deux sources dans un même carnet, et préférez un état **dégradé** explicite à un carnet construit sur deux histoires incohérentes.

[Approfondir : TP 3, reconstruire un carnet →](cours-complet.html#32-tp-3-reconstruire-un-carnet)

### Pièges fréquents du market data

- **Décider sur un carnet incomplet** ou croisé parce que « le prix est encore plausible » : c'est le scénario type de perte silencieuse.
- **Appliquer un incrément deux fois** après une bascule de snapshot non atomique, ou exposer un carnet partiellement reconstruit aux consommateurs.
- **Oublier de s'abonner avant de demander le snapshot** et perdre les incréments de la fenêtre de recouvrement.
- **Utiliser une donnée fraîche mais sans âge borné** : un cadencement irrégulier rend un prix exact inutilisable s'il a trop de retard.
- **Basculer entre sources sans hystérésis** : oscillations, carnets mélangés, décisions instables.
- **Ignorer les messages de statut de session** : un carnet correct pendant une pause ou un halt n'autorise pas l'envoi.

> **À retenir** — Un carnet valide est un triplet (snapshot, incréments, séquence) reconstruit de façon atomique. Un seul gap suffit à rendre l'état suspect : on gèle la décision, on récupère, on reprend à la bonne séquence. Le multicast est économique mais non fiable par construction ; la conflation détruit de l'information ; MBO donne le détail au prix du volume. La qualité se mesure (gaps, fraîcheur, drops) et l'arbitrage de sources obéit à une politique explicite, jamais à l'improvisation.

## 4. Order entry, gateways et contrôles de risque

### 4.1 La passerelle idempotente et le cycle de vie de l'ordre

Une **passerelle d'ordres** (order entry gateway) traduit une intention interne en message pour la venue (FIX, OUCH, API propriétaire), gère la session, les séquences, les accusés et les rejets, puis suit l'état de l'ordre. Son exigence première est l'**idempotence** : rejouer la même requête ne doit pas créer un second effet. Pour cela, chaque intention reçoit un **`ClOrdID`** (Client Order ID, identifiant client unique et stable) persisté avant l'envoi, puis corrélé à l'**`OrderID`** attribué par la venue et à l'**`ExecID`** propre à chaque exécution. Un accusé **inconnu** (timeout, coupure réseau) ne signifie pas que l'ordre a échoué : il signifie que l'état est inconnu. On interroge la venue ou on réconcilie, on ne réémet jamais avec un nouvel identifiant.

La machine d'état locale doit être explicite : reçu, rejeté pré-trade, envoi en cours, envoyé, accepté, partiellement exécuté, annulation en cours, remplacement en cours, terminé, inconnu ou orphelin. Chaque transition porte une **preuve** : identifiant, horodatage, payload ou hash, compteur de séquence, motif de rejet. Deux règles d'or : le passage à « envoyé » ne se fait qu'après **persistance** de l'intention dans un journal durable (WAL, Write-Ahead Log, ou outbox), et le passage à « accepté » ne se fait que sur un accusé de la venue, jamais sur une supposition. Un crash entre l'envoi et l'écriture disque est exactement le scénario qui rend un ordre introuvable ; c'est pourquoi on écrit avant d'envoyer, pas après.

```text
intention (ClOrdID=ABC)
  -> contrôles pré-trade (position projetée, notionnel, débit, prix, kill switch)
  -> WAL / outbox : PENDING
  -> envoi à la venue
       succès  -> ACK (OrderID) -> ACCEPTED -> PARTIAL / FILLED / CANCELLED
       timeout -> état INCONNU : ne pas réémettre, interroger, réconcilier
       rejet   -> motif tracé, compteurs et position inchangés
```

Les **identifiants** sont la colonne vertébrale de tout cela. Le `ClOrdID` doit être unique par session ou par jour selon la règle de la venue, généré de façon résistante aux collisions après redémarrage (préfixe d'instance, partie persistée, suffixe aléatoire éventuel), jamais recyclé pour une autre intention. Les identifiants secondaires (`SecondaryClOrdID`, `ClOrdLinkID`) regroupent des ordres pour annuler un ensemble ou gérer une stratégie. Les identifiants internes (stratégie, compte, trader, algorithme, version de décision) rattachent l'ordre à une décision et à une preuve d'audit, sans y mettre de données personnelles inutiles. Les pièges d'idempotence classiques sont un cache en mémoire perdu au redémarrage, une clé fondée sur un compteur qui repart à zéro, un retry qui génère un nouveau `ClOrdID`, ou une exécution partielle rejouée qui double la quantité. L'idempotence se construit à plusieurs niveaux : clé stable, journal durable, cache persistant, déduplication à la réception (`PossDupFlag`, même `ExecID`), et mise à jour de position transactionnelle avec l'enregistrement de l'exécution.

[Approfondir : cycle de vie, idempotence et réconciliation →](cours-complet.html#41-cycle-de-vie-idempotence-et-reconciliation)

### 4.2 Le catalogue des contrôles pré-trade

Les **contrôles pré-trade** sont la dernière barrière avant qu'une intention ne devienne un ordre réel. Ils doivent être **déterministes**, **ordonnés**, **journalisés**, **testés** et **fail-closed** : si la donnée nécessaire est absente, périmée ou incohérente, on rejette ou on met en attente, on n'accepte jamais par défaut. La notion centrale est la **position projetée** : position courante plus ordres ouverts plus nouvel ordre. Contrôler la seule position courante ignore les ordres en vol et laisse passer une exposition réelle. Le **notionnel** (prix multiplié par quantité, converti dans la devise de référence) et l'**exposition** nette ou brute complètent la vue portefeuille.

| Contrôle | Donnée nécessaire | Défaillance typique | Preuve conservée |
| --- | --- | --- | --- |
| Quantité max / lot | Paramètres instrument, limites | Lot non vérifié | Valeur, seuil, décision |
| Notionnel max | Prix, quantité, devise, taux | Devise ou unité erronée | Notionnel calculé, devise |
| Position projetée | Position + ordres ouverts + fills | Fill non appliqué | Position avant/après, formule |
| Exposition nette/brute | Positions, prix, corrélations | Prix périmé, produit oublié | Snapshot de risque versionné |
| Prix aberrant | Référence bid/ask, dernier, VWAP | Référence absente ou périmée | Écart en % ou en ticks |
| Tick / lot | Référentiel instrument | Version de référentiel périmée | Version et valeurs |
| Débit | Compteurs par fenêtre | Horloge, rafale, retry | Compteur, limite, action |
| Session / instrument | Calendrier, statut de session | Halt non reçu | Statut, horodatage |
| Instrument autorisé | Liste blanche versionnée | Liste non mise à jour | Version de la liste |
| Crédit / marge | Buying power, exposition | Valorisation retardée | Solde, exposition, règle |
| Kill switch | État global du dispositif | État non partagé entre nœuds | État, source, horodatage |

La chaîne doit avoir un **ordre documenté** : validation syntaxique, tick et lot, instrument et session, quantité, prix, notionnel, position projetée, débit, crédit, kill switch. Cet ordre influence les motifs de rejet et la charge ; il doit être testé et versionné. Les limites et seuils se déploient comme du code, avec revue, approbation et traçabilité ; toute exception est tracée et expire. Un contrôle qui échoue renvoie un motif clair et laisse l'état inchangé — jamais « on envoie pour voir ».

### 4.3 Throttles, fat finger et bandes de prix

Les **throttles** limitent le débit à plusieurs granularités : global, par session, par compte, par symbole, par type de message. Un **token bucket** (seau à jetons) ou une **fenêtre glissante** lisse les rafales tout en autorisant une capacité de burst. Le throttle s'applique avant l'envoi réseau, avec une file bornée et une politique explicite quand elle est pleine : rejet immédiat, attente avec timeout, ou priorisation. Attention aux interactions : un throttle par processus ne protège pas la venue si plusieurs instances partagent la même session ; un throttle trop serré empêche parfois de réduire une position risquée. Distinguez les messages **critiques** (annulation, kill switch) et **best-effort** (nouveaux ordres) : réservez une voie ou un quota aux annulations. Un throttle invisible est un risque caché ; mesurez rejets et temps d'attente.

Le **fat finger** est une erreur de saisie ou de paramétrage : quantité en trop, prix décalé d'une décimale, mauvaise devise, mauvais instrument, mauvais côté. Les contrôles efficaces se cumulent : écart au **prix de référence** (best bid/ask, dernier trade, VWAP, moyenne), au-delà d'un seuil en ticks ou en pourcentage ; **notionnel** et taille relative à la liquidité ou au volume de la journée ; **cohérence côté-prix** (un achat très au-dessus du marché, une vente très en dessous) ; **double validation** (four-eyes) au-delà d'un seuil ; **kill switch automatique** si le taux de rejets, la volatilité ou les pertes dépassent un seuil. Un contrôle trop laxiste laisse passer une perte massive ; trop strict, il rejette des ordres légitimes. Calibrez par instrument et par régime de marché, testez sur des scénarios historiques et tracez toute dérogation. Les règles de la venue — tick size (pas de cotation), lot size (quantité minimale), **bandes de prix** dynamiques, **post-only** qui rejette s'il croise, IOC/FOK, stop — doivent être vérifiées avant l'envoi : une mauvaise gestion des arrondis ou d'un rejet post-only en boucle transforme une stratégie en générateur de messages.

### 4.4 Crédit, kill switch, sécurité et réconciliation

Le **contrôle de crédit** pré-trade vérifie que l'ordre peut être exécuté sans dépasser les limites du compte : pouvoir d'achat, marge intraday, exposition nette et brute, concentration, limites de perte. Il utilise la position projetée et, pour les dérivés, le notionnel, la marge requise, les sensibilités (delta, gamma, vega) et des scénarios de stress. Les pièges sont la valorisation retardée (un prix périmé sous-estime le risque), les positions non rapprochées, les devises multiples et les limites partagées entre stratégies. Le calcul doit rester cohérent avec le moteur de risque officiel ; conservez un snapshot des entrées (prix, position, limites) pour chaque décision.

Le **kill switch** est un arrêt d'urgence des nouveaux ordres. Il doit être **indépendant** du composant de trading : chemin, processus, autorisation et stockage distincts, testé régulièrement, avec un état visible et partagé entre nœuds. Il laisse passer les annulations, les interrogations de statut et la réconciliation. Un kill switch qui vit dans le même processus que la stratégie peut être désactivé par la même panne ou la même compromission. La **sécurité de la passerelle** suit la même logique : moindre privilège (une stratégie n'envoie que sur ses instruments et comptes), authentification forte des opérateurs, séparation des rôles, revue à quatre yeux pour les limites sensibles, secrets dans un coffre et jamais dans le code ou les logs, messages protégés en intégrité et confidentialité, mode dégradé sûr si le risque devient indisponible (refuser les nouveaux ordres plutôt que continuer sans contrôle).

La **réconciliation** compare en permanence les journaux locaux, les accusés et exécutions de la venue, les positions et soldes, et les enregistrements de compensation. Elle tourne au démarrage, après chaque reconnexion et à cadence régulière. Les écarts sont classés et traités : quantité, prix, statut, frais, horodatage, identifiant ; chacun a un statut (ouvert, expliqué, corrigé, accepté avec justification), un propriétaire, une échéance et une preuve. Une correction de position financière est validée par un humain autorisé et tracée. La **conformité** impose de conserver ordres, amendements, annulations, rejets, contrôles et changements de configuration dans des journaux horodatés, attribuables et protégés contre l'altération.

[Approfondir : TP 4, chaîne de contrôles pré-trade →](cours-complet.html#42-tp-4-chaine-de-controles-pre-trade)

### Pièges fréquents de l'order entry

- **Réémettre un ordre en timeout avec un nouveau `ClOrdID`** : doublon et position fantôme garantis.
- **Mettre à jour la position avant l'accusé** ou traiter un accusé local comme une acceptation de la venue.
- **Vérifier le risque sur la position courante** en oubliant les ordres ouverts et les fills non rapprochés.
- **Laisser un contrôle passer quand sa donnée est absente** : c'est une faille, pas une optimisation.
- **Placer le kill switch dans le processus fautif** ou derrière une seule identité compromise.
- **Corriger un écart de position sans trace** ou effacer les journaux pour « repartir propre ».

> **À retenir** — Un ordre est un contrat identifié : `ClOrdID` stable, persistance avant envoi, état local explicite, timeout égale état inconnu et non échec. Les contrôles pré-trade s'appliquent avant l'envoi, dans un ordre déterministe, sur la position projetée, et refusent en cas de doute. Le kill switch et le risque sont des actifs de sécurité indépendants du chemin de décision ; la réconciliation et les preuves sont permanentes, pas des rattrapages.

## 5. Stockage et traitement des ticks

### 5.1 Le tick comme contrat de données

Un **tick** n'est pas une ligne de fichier, c'est un événement de marché daté et attribué. Sa définition minimale comporte la venue, l'instrument, le type d'événement, l'horodatage de la venue, l'horodatage de réception, la séquence, le prix, la quantité, le côté, un identifiant d'événement et la version du schéma. Tant qu'un de ces champs manque, on ne peut ni dédupliquer, ni ordonner, ni rejouer proprement. Le **schéma versionné** est le contrat qui rend ces champs explicites : il fixe les types, les unités, les champs obligatoires et la sémantique de chaque colonne. Un changement de schéma non documenté casse le rejeu des mois plus tard, quand le producteur a évolué et que plus personne ne se souvient de l'unité d'un prix.

Trois colonnes concentrent la plupart des erreurs de conception. D'abord les **horodatages** : il faut distinguer `exchange_ts` (temps événementiel décidé par la venue), `receive_ts` (temps d'arrivée dans notre collecteur) et `process_ts` (temps de traitement applicatif). Mélanger ces temps dans un même agrégat produit des chiffres qui ne décrivent ni le marché ni le système. Ensuite les **prix** : stockez-les en entier dans l'unité minimale (ticks ou centimes) avec le `tick_size` de référence, ou en décimal sérialisé. Un flottant binaire rend les égalités et les sommes inexactes, ce qui est inacceptable pour un moteur de prix ou une réconciliation. Enfin les **quantités** : précisez l'unité (actions, lots, contrats, notionnel) et refusez les valeurs nulles ou négatives selon le type d'événement.

Un schéma réel ajoute des champs de service : `event_id` stable pour la déduplication, `source` pour arbitrer plusieurs alimentations, `instrument_id` indépendant du ticker, `order_id` pour les événements MBO, `trade_id` pour les exécutions, `currency` pour le multi-devises et éventuellement un `payload_hash` pour prouver l'intégrité du message brut. Chaque champ a un propriétaire et une règle de compatibilité. Une évolution additive (nouveau champ optionnel avec valeur par défaut) reste lisible ; un changement de sémantique (par exemple passer du centime au tick) exige une nouvelle version majeure et une migration explicite. Un tick sans `schema_version` est une dette de reproductibilité : on ne saura pas dire avec quelle grammaire il a été écrit.

[Approfondir : schéma de tick minimal →](cours-complet.html#d6-schema-de-tick-minimal)

### 5.2 Parquet, partitionnement et coût de stockage

**Parquet** est un format colonnaire compressé : un fichier est découpé en **row groups** (blocs de lignes), puis en **column chunks** (données d'une colonne dans un row group), eux-mêmes organisés en **pages** encodées et compressées. Un **footer** en fin de fichier porte le schéma et les métadonnées (min/max, nombre de valeurs, encodages). Cette structure explique trois propriétés utiles en trading : la **projection de colonnes** (ne lire que le prix et la quantité évite de décoder le reste), le **predicate pushdown** (les min/max par row group permettent d'ignorer des blocs entiers sur un filtre de date ou d'instrument) et une bonne compression sur des colonnes à faible cardinalité comme le symbole, la venue ou le type d'événement.

Parquet a aussi des limites qui surprennent. Un fichier est **immutable** : on ne le met pas à jour en place. Corriger un tick impose d'écrire un nouveau fichier ou de passer par une table transactionnelle (Delta, Iceberg, Hudi) qui gère snapshots, mises à jour et évolution de schéma, au prix de la compaction. Parquet ne garantit pas l'ordre de lecture : si l'ordre temporel est critique, triez explicitement à l'écriture ou lors de la lecture. Les statistiques min/max servent peu sur des chaînes à forte cardinalité comme les identifiants ; un tri ou un partitionnement adapté est souvent plus efficace qu'un index secondaire.

Le **partitionnement** découpe les données en répertoires, typiquement `date=AAAA-MM-JJ/venue=.../`. Il accélère les requêtes par élagage de partitions et simplifie la rétention (supprimer une journée revient à supprimer un répertoire). Mais chaque combinaison crée des fichiers : un partitionnement par symbole sur des milliers d'instruments produit des milliers de petits fichiers, ralentit les lectures globales et coûte cher en métadonnées. Les schémas courants sont par date (simple, adapté à la rétention), par date et venue (comparaison et isolement d'incident), par date et symbole (instruments très liquides uniquement) ou par hash (parallélisme, au prix de la localité par instrument). La règle pratique est de viser des fichiers de taille significative (souvent quelques centaines de mégaoctets) et de planifier une **compaction** régulière.

Le coût total mêle volume brut, compression, réplication, index, snapshots et lectures. On le réduit par `zstd`, le partitionnement, la déduplication, la compaction et le **tiering** (données chaudes sur stockage rapide, archives froides pour la conformité). Chaque niveau a un coût de restauration et une latence de lecture. La **rétention** se définit par type de donnée et par obligation légale, et sa suppression doit être prouvable ; ne supprimez une partition que si les agrégats dérivés et les preuves d'audit restent reconstructibles.

### 5.3 Kafka, garanties de livraison et déduplication

**Kafka** est un journal distribué partitionné et répliqué. Un **topic** est découpé en **partitions** ; chaque partition est un journal ordonné et immuable identifié par un **offset** croissant. Les producteurs écrivent à la fin, les consommateurs lisent à leur rythme et committent leur position. La **clé de message** choisit la partition : utiliser `instrument_id` garantit l'ordre par instrument mais peut créer des partitions chaudes ; utiliser `event_id` répartit la charge mais détruit l'ordre par instrument, qu'il faut alors reconstruire côté consommateur.

Les garanties dépendent entièrement de la configuration. Côté durabilité, `replication.factor >= 3`, `min.insync.replicas >= 2` et `acks=all` évitent de perdre un message pourtant acquitté, ce que `acks=1` ne garantit pas. `enable.idempotence=true` supprime les doublons liés aux retries du producteur, mais ne rend pas un sink externe exactly-once. Côté consommation, committer l'offset **avant** de traiter peut perdre des messages en cas de crash ; committer **après** peut en dupliquer. Il faut donc choisir explicitement sa sémantique et rendre le traitement idempotent. Les **transactions** Kafka avec `isolation.level=read_committed` donnent un exactly-once à l'intérieur de Kafka, à condition que les offsets soient commités dans la transaction et que le sink soit transactionnel ou idempotent.

| Garantie | Comportement en cas de panne | Risque | Usage typique |
| --- | --- | --- | --- |
| At-most-once | Commit avant traitement | Perte silencieuse | Métriques, données tolérantes |
| At-least-once | Traitement puis commit | Doublons | Ticks et exécutions avec déduplication |
| Exactly-once Kafka | Transactions + offsets | Complexité, limites de sink | Pipeline Kafka vers Kafka |
| Exactly-once effectif | Déduplication par clé stable | Stockage d'état et identifiant unique | Positions, soldes, ticks critiques |

Pour les ticks, l'approche pragmatique consiste à combiner producteur idempotent, consommation at-least-once et **déduplication** par `event_id` à l'écriture (clé primaire ou upsert), puis à contrôler les compteurs (messages lus, acceptés, rejetés, doublons). Un consommateur qui traite avant de committer mais écrit dans un stockage non idempotent crée des doublons à chaque redémarrage. Pour les ordres et les positions, l'idempotence doit être forte et persistante : un fill dupliqué fausse la position et le PnL. Les topics de type **compacté** (`cleanup.policy=compact`) conservent la dernière valeur par clé et conviennent aux états, pas aux flux d'événements complets.

[Approfondir : TP 5, écrire, relire et agréger des ticks →](cours-complet.html#52-tp-5-ecrire-relire-et-agreger-des-ticks)

### 5.4 Qualité, quarantaine et VWAP reproductible

La **qualité des données** se contrôle sur six dimensions : **complétude** (champs obligatoires présents, journées sans trou), **validité** (types, plages, énumérations), **unicité** (pas deux fois le même `event_id`), **fraîcheur** (âge du dernier événement), **cohérence** (spread non croisé, séquence continue, quantité compatible avec le type) et **exactitude** (concordance avec une source de référence ou un échantillon). Chaque règle reçoit un identifiant, une expression exécutable, une sévérité (`warn`, `reject`, `quarantine`) et une action documentée. Les violations ne sont jamais supprimées en silence : elles partent en **quarantaine** avec le message brut, la règle déclenchée et le contexte (topic, partition, offset, horodatage). Un volume de quarantaine qui dérive est un signal d'incident, pas un détail.

L'**agrégat** le plus courant est le **VWAP** (Volume-Weighted Average Price, prix moyen pondéré par les volumes), défini par `Σ(prix × quantité) / Σ(quantité)`. Sa formule est simple, mais sa définition ne l'est pas : inclut-on les trades exécutés seulement ou aussi les quotes ? Quelle fenêtre (session, horaire, glissante) ? Comment traiter les enchères, les blocs, les corrections et les trades tardifs ? Un VWAP calculé sur des quotes mesure un prix affiché, pas un prix exécutable, et ne doit pas être comparé à un VWAP de trades. Le **TWAP** (Time-Weighted Average Price) moyenne le prix dans le temps et ignore les volumes : il est utile pour un ordre réparti régulièrement, mais biaisé en marché directionnel.

Prenons un exemple chiffré. Trois trades : 100 actions à 100,10 €, 50 actions à 100,20 € et 200 actions à 100,15 €. La somme des quantités vaut 350 et la somme des montants `100×100,10 + 50×100,20 + 200×100,15 = 10010 + 5010 + 20030 = 35050` ; le VWAP vaut `35050 / 350 = 100,142857…`, arrondi à 100,14 € au centime. Un calcul naïf sur les prix seuls donnerait `100,15 €` (moyenne arithmétique), soit un écart de 0,007 € par action qui, sur un million d'actions, représente 7 000 €. D'où la nécessité de documenter la fenêtre, l'unité, l'arrondi (interne en décimal, arrondi seulement à l'affichage) et le traitement des doublons.

Le choix du timestamp de rattachement change aussi le résultat. Un agrégat sur `exchange_ts` reflète le marché mais dépend des événements tardifs ; un agrégat sur `receive_ts` reflète ce que le système a vu et inclut la latence. Utilisez des **watermarks** ou une tolérance pour décider qu'une fenêtre est complète, et autorisez son recalcul si un événement tardif arrive. Pour les jointures entre flux, une jointure **as-of** sur le temps événementiel avec une tolérance explicite évite d'associer un prix à la mauvaise seconde. Stockez en UTC, convertissez à l'affichage et utilisez un calendrier de marché explicite (sessions, demi-journées, fériés, changements d'heure). Une seule unité de durée par colonne, jamais un mélange de millisecondes et de nanosecondes.

### 5.5 Rejeu déterministe, lineage et gouvernance

Le **replay** consiste à relire un journal d'événements pour reconstruire un état, tester une stratégie ou corriger un pipeline. Il exige cinq conditions. D'abord un **journal brut conservé** avec schéma, source, séquence et horodatages : un journal qui ne garde que des agrégats ne permet pas de rejouer les décisions. Ensuite des **transformations déterministes** : mêmes entrées, même code, même référentiel donnent la même sortie ; bannissez l'heure courante, l'aléatoire non seedé, les ensembles non ordonnés et les appels réseau non enregistrés. Puis des **versions figées** (schéma, code, référentiel, paramètres), retrouvables par date grâce au lineage. Ensuite l'**isolation** : le rejeu écrit dans un topic, une table ou un répertoire séparés pour ne pas polluer la production. Enfin des **contrôles de cohérence** : comparer nombre d'événements, checksums, agrégats et positions rejoués aux sorties historiques, et expliquer chaque écart.

Le **registre de schémas** (Avro, Protobuf, JSON Schema) impose des règles de compatibilité : *backward* (un nouveau lecteur lit les anciens messages), *forward* (un ancien lecteur lit les nouveaux), *full* (les deux). En pratique : ajouter des champs optionnels, ne pas supprimer un champ sans période de dépréciation, ne pas changer le type d'un champ existant, versionner les énumérations de façon additive. Le **lineage** relie chaque table à ses sources, transformations et versions de code, ce qui répond à « d'où vient ce chiffre et que faut-il rejouer après correction ? ». Le **catalogue** documente propriétaire, schéma, sensibilité, fréquence, SLO et contacts.

Un ordre de grandeur : 1 million de ticks par jour à 64 octets utiles fait environ 64 Mo bruts, souvent 8 à 15 Mo compressés, mais un flux consolidé multi-venues multiplie facilement par dix. Mesurez le ratio réel de compression et n'oubliez pas que la réplication triple le coût physique. Enfin, un carnet ou un historique d'ordres peut révéler positions et stratégies : il mérite le même contrôle d'accès que les données de trading.

### Pièges fréquents du stockage de ticks

- **Prix stockés en flottant** ou unités mélangées : un VWAP et une réconciliation ne tombent jamais juste.
- **Horodatage sans fuseau ni domaine** ou champs `exchange_ts` et `receive_ts` confondus : agrégats et latences faux.
- **Partitionnement par symbole** sur tout l'univers : des milliers de petits fichiers et des lectures lentes.
- **Kafka en at-least-once sans déduplication** : doublons comptés dans les volumes et le PnL.
- **Rejouer un fichier modifié sur place** ou sans version de code : le rejeu n'est plus une preuve.
- **Supprimer les violations en silence** : volumes et VWAP faussés sans explication.

> **À retenir** — Un tick est un contrat versionné : identifiant d'événement, unités entières, horodatages explicités et séquence. Parquet est colonnaire et immutable ; le partitionnement accélère mais fragmente, donc compactez et dimensionnez la rétention. Kafka garantit ce que sa configuration et le sink permettent : raisonnez de bout en bout et dédupliquez par identifiant stable. Un VWAP reproductible exige une définition écrite (événements, fenêtre, timestamp, corrections), et un rejeu n'est déterministe que si toutes les entrées et versions sont figées et isolées.

[Approfondir : 5.1 Schéma, qualité et rejeu →](cours-complet.html#51-schema-qualite-et-rejeu)

## 6. Temps et latence de bout en bout

### 6.1 Quatre métriques qu'on ne confond pas

La **latence** est une durée entre deux instants nommés. En trading, le vocabulaire courant mélange quatre mesures qui n'ont ni la même définition ni la même utilité. Le **tick-to-trade** est le temps entre la réception d'un tick de marché et l'envoi de l'ordre : il mesure le chemin de décision complet (réception, décodage, mise à jour du carnet, stratégie, contrôles pré-trade, sérialisation, écriture socket). Le **tick-to-ack** court jusqu'à l'accusé de la venue : il ajoute le transport aller-retour, la file d'entrée et le temps de traitement de la plateforme. Le **round-trip** part de l'envoi de l'ordre et s'arrête à l'accusé ou à l'exécution : il caractérise la session d'ordres, pas la décision. Enfin l'**ingestion** mesure le temps entre l'arrivée réseau et la disponibilité de l'événement dans le système, là où se logent le noyau, la copie mémoire, le réveil applicatif et le décodage.

Confondre ces métriques conduit à des promesses fausses. Un tick-to-trade de 50 µs avec un round-trip de 2 ms ne veut pas dire qu'un ordre est exécuté en 50 µs : l'ordre part vite, mais la venue répond dans un autre ordre de grandeur. De même, comparer le tick-to-trade d'une machine au tick-to-ack d'une autre revient à comparer deux grandeurs sans rapport. Fixez donc une convention de mesure écrite : où commence chaque chronomètre, où il s'arrête, quel composant l'émet et dans quel domaine d'horloge vivent les timestamps. Ajoutez des métriques sœurs souvent plus critiques que l'envoi : `cancel-to-ack` et `replace-to-ack`, car une annulation qui traîne expose une position que l'on croyait fermée.

Décomposez la chaîne en points de capture nommés : `t_venue` (horodatage de la venue), `t_nic` (horodatage matériel à la réception, si la carte le permet), `t_rx` (réception applicative), `t_decoded` (message validé et décodé), `t_book` (carnet mis à jour), `t_decision` (signal prêt), `t_risk` (contrôles terminés), `t_sent` (écriture socket) et `t_ack` (accusé). La latence de chaque étage est la différence entre points adjacents ; la latence de bout en bout est la différence entre un point de départ et un point d'arrivée choisis explicitement.

| Segment | Formule | Contenu | Piège fréquent |
| --- | --- | --- | --- |
| Ingestion | `t_rx - t_nic` | démultiplication, copie, réveil | horodatage noyau désactivé |
| Décodage | `t_decoded - t_rx` | parsing, validation, allocation | allocations et GC dans le chemin chaud |
| Carnet | `t_book - t_decoded` | recherche, application, tri | copie complète du carnet ou verrou global |
| Décision | `t_decision - t_book` | calcul du signal, référentiels | rechargement de configuration à chaud |
| Pré-trade | `t_risk - t_decision` | limites, position projetée, débit | appel réseau synchrone, cache froid |
| Sortie | `t_sent - t_risk` | sérialisation, file, socket | batching, Nagle, contrôle de congestion |
| Aller venue | `t_ack - t_sent` | propagation, moteur, file venue | comparer un ack FIX et un ack multicast |
| Exécution | `t_fill - t_ack` | appariement, publication | confondre accusé et exécution |

Un piège mathématique mérite d'être répété : **on ne somme jamais des percentiles**. `p99(A+B)` n'est pas `p99(A) + p99(B)`. Les queues peuvent être corrélées (un pic de charge ralentit plusieurs étages en même temps) ou décorrélées (un tampon en aval absorbe la queue d'un étage). Pour annoncer une latence de bout en bout, mesurez la distribution complète sur le même échantillon, ou conservez des histogrammes par étage et recomposez la distribution à partir d'événements corrélés par identifiant. Présentez toujours `(médiane, p99)` au minimum, avec le nombre d'événements et le régime de charge : une moyenne de 60 µs avec un p99.9 de 3 ms n'a pas la même valeur qu'une moyenne de 90 µs avec un p99.9 de 150 µs.

[Approfondir : latence tick-to-trade et décomposition →](cours-complet.html#62-tp-6-latence-tick-to-trade)

### 6.2 Horloges, domaines et incertitude

Trois horloges coexistent sur une machine. L'horloge **murale** (`CLOCK_REALTIME`, UTC) sert à dater les événements visibles de l'extérieur, mais elle peut sauter lors d'une synchronisation NTP ou d'une seconde intercalaire. L'horloge **monotone** (`CLOCK_MONOTONIC`) ne recule jamais et convient parfaitement aux durées mesurées sur une même machine. L'horloge **matérielle** de la carte réseau (PHC, souvent pilotée par PTP) horodate les paquets à l'arrivée et au départ, avant les files du système d'exploitation.

Un timestamp de venue et un timestamp local appartiennent à deux **domaines d'horloge** distincts. La différence `t_local - t_venue` vaut `latence_vraie + (C_local - C_venue)` : sans borne sur l'offset `C_local - C_venue`, elle n'est pas interprétable. **NTP** (Network Time Protocol) donne typiquement une précision de l'ordre de la milliseconde à quelques dizaines de millisecondes sur un réseau général. **PTP** (Precision Time Protocol, IEEE 1588) atteint la submicroseconde sur un réseau local dédié, avec un **grandmaster**, des messages `Sync`/`Follow_Up` et `Delay_Req`/`Delay_Resp`, et des commutateurs compatibles (transparent ou boundary clock) qui compensent le temps de traversée. Avec PTP, l'offset résiduel typique se situe entre quelques centaines de nanosecondes et quelques microsecondes selon le réseau, les commutateurs et la charge. Si votre SLO est de 100 µs, un offset non borné de 2 ms rend la mesure inutile.

L'incertitude doit être écrite, pas espérée. Si `|offset| <= e` et `|skew| <= s`, la latence vraie appartient à `[mesure - e - s, mesure + e + s]`. La dérive compte : 10 ppm (parties par million) donnent 36 ms par heure ; 100 ppb (parties par milliard) donnent 0,36 ms par heure. En cas de perte du grandmaster, une horloge entre en **holdover** et dérive selon son oscillateur : surveillez offset et fréquence et alertez avant que l'incertitude ne dépasse le budget. Stockez avec chaque timestamp son domaine, sa source et l'offset mesuré, et marquez invalides les échantillons hors seuil plutôt que de les moyenner.

Autrement dit, pour mesurer l'ingestion sans mélanger les domaines, calculez `t_rx - t_nic` localement (même domaine), puis traitez la relation `t_venue -> t_nic` comme un segment séparé tant que vous n'avez pas une borne d'offset. Un timestamp sans domaine est une dette de mesure, comme un prix sans devise.

### 6.3 Charge ouverte, coordinated omission et histogrammes

La façon de générer la charge change la mesure. Un générateur en **charge fermée** attend la fin d'une requête avant d'envoyer la suivante ; si le système ralentit, le générateur ralentit aussi et le nombre d'événements en attente diminue. La latence mesurée exclut alors l'effet d'accumulation et sous-estime la dégradation réelle. Un générateur en **charge ouverte** émet selon un calendrier indépendant des réponses, comme le marché réel qui ne ralentit pas parce que votre application rame. Pour un événement, la latence correcte est `t_completion - t_scheduled`, et non `t_completion - t_actual_start`.

Le **coordinated omission** (omission coordonnée) désigne précisément l'oubli des événements qui auraient dû être émis pendant une pause. Exemple chiffré : un flux planifié toutes les 1 ms subit une pause de 100 ms. Pendant cette pause, 100 événements étaient dus. Un générateur naïf qui mesure seulement ses envois effectifs n'en enregistre qu'un ou aucun, et son p99 reste minuscule alors que le marché a attendu 100 ms. Les remèdes sont mécaniques : horloge de planification, file d'événements dus triés par timestamp, correction explicite par `t_scheduled`, charge ouverte contrôlée et histogrammes qui conservent la queue. Pour un générateur fermé, on peut appliquer une correction théorique : remplacer la latence observée par la latence étendue `latence + (t_start - t_scheduled)`, mais mieux vaut concevoir le générateur en charge ouverte dès le départ.

Les **histogrammes** évitent de résumer une distribution par une moyenne. Utilisez des buckets fixes ou logarithmiques (HdrHistogram, t-digest) qui permettent de fusionner des fenêtres et des hôtes sans moyenner des percentiles, avec un maximum enregistré et un compteur de dépassements. Choisissez la finesse selon le SLO : des buckets de 1 µs sous 1 ms, puis logarithmiques au-delà. Ne tronquez pas la queue par un échantillonnage aléatoire : un réservoir de 1 000 événements perd précisément les rares pauses de 200 ms qui intéressent le trading. Pour de petits volumes, triez exactement ; pour de gros volumes, exportez des histogrammes versionnés et fusionnez-les. Indiquez toujours `n` : un p99 sur 200 événements n'a pas la précision d'un p99 sur 2 millions.

### 6.4 Définir SLI, SLO, budget d'erreur et capacité

Un **SLI** (indicator de niveau de service) est une mesure quantitative définie sur des événements valides : proportion de ticks traités sous `T` à la charge `L`, proportion d'accusés reçus sous `T`, fraîcheur maximale du carnet, taux de gaps non récupérés, taux de rejets techniques. Un **SLO** (objectif de niveau de service) fixe une cible et une fenêtre sur ce SLI. Le **budget d'erreur** est son complément : un SLO de 99 % sur 30 jours autorise environ 7 h 12 min de non-conformité cumulée ; un SLO de 99,9 % autorise environ 43 min. Ce budget transforme la latence en décision d'exploitation : quand il est consommé, on gèle les déploiements à risque, on renforce la capacité ou on réduit le périmètre tradé.

| SLI | Définition | Cible exemple | Fenêtre | Signal d'alerte |
| --- | --- | --- | --- | --- |
| Tick-to-trade | % de ticks décidés et envoyés < 100 µs | 99 % | 30 j | p99 glissant + profondeur de file |
| Tick-to-ack | % d'accusés reçus < 5 ms | 99 % | 30 j | timeouts, RTT venue |
| Fraîcheur | âge du dernier tick < 250 ms en séance | 99,9 % | 1 j | staleness, horloge |
| Intégrité carnet | % de séquences sans gap non résolu | 100 % | session | gap détecté, resync |
| Rejets techniques | % d'ordres rejetés pour raison technique | < 0,01 % | 1 j | pic par code de rejet |
| Incertitude horloge | offset PTP absolu < 1 µs | 99,9 % | 1 j | offset, dérive, holdover |

Préférez des alertes à **burn rate** (vitesse de consommation du budget) multi-fenêtres plutôt qu'un seuil unique sur le p99 : une fenêtre courte qui signale une consommation 14 fois plus rapide que prévu réveille l'astreinte, une fenêtre longue à 2 fois la normale ouvre un ticket. Complétez avec des indicateurs avancés : profondeur de file en événements et en microsecondes, temps d'attente avant décodage, drops NIC, utilisation CPU par cœur, pauses de GC, offset PTP, débit comparé au nominal, nombre de symboles actifs. Un p99 stable avec une file qui croît monotone annonce une dégradation imminente. Liez aussi le SLO de latence à un SLO de **correction** : une latence faible sur un carnet faux n'a aucune valeur. Un carnet incomplet ne doit pas produire de décision, même si le processus est techniquement vivant.

La **loi de Little** relie le nombre moyen d'éléments dans le système `L`, le débit `λ` et le temps de séjour moyen `W` : `L = λ × W`. Si une passerelle traite 20 000 messages/s avec une latence moyenne tolérée de 200 µs, il y a `20 000 × 0,0002 = 4` messages en vol ; une file de 10 000 messages implique 500 ms d'attente, incompatible avec un SLO de 100 µs. Dimensionnez les files par la latence maximale acceptable, pas par la mémoire. Testez la capacité par paliers (25 % à 150 % de la cible) pour trouver le **genou** où la latence décolle, puis choisissez explicitement la politique : backpressure, drop marqué, conflation ou réduction du périmètre. Visez 30 à 50 % de marge au-dessus du pic prévu, rafales, redémarrages et perte d'un nœud compris.

### 6.5 Protocole de test et pièges de benchmark

Un résultat de latence n'a de sens qu'accompagné de son protocole. Séparez le **warm-up** en trois fenêtres : démarrage (ouverture des connexions, chargement des bibliothèques, fautes de page, compilation JIT éventuelle), montée en charge, puis régime stable. Publiez les métriques de démarrage et de montée en charge pour détecter les régressions, mais excluez-les du SLO de régime stable avec une justification écrite. Un système qui met 40 secondes à rattraper un carnet après redémarrage n'est pas prêt à trader à la première milliseconde. Documentez aussi le matériel et le système : version du noyau, gouvernance CPU (frequency scaling, C-states, turbo), affinité IRQ, isolation NUMA, huge pages, présence d'un noyau temps réel ou d'un bypass réseau, et coût de l'outil de mesure lui-même. Une instrumentation qui ajoute 20 µs de journalisation ne mesure pas le système non instrumenté.

Répétez chaque essai au moins cinq fois et donnez la variabilité (étendue ou intervalle de confiance des p99). Comparez les versions à matériel, charge et graine égaux : un gain de 5 µs sur un bruit de ±15 µs n'est pas démontré. Stratifiez par régime, car un p99 mélangeant ouvertures, clôtures et pics ne représente rien. Une file non bornée lors d'un pic de volatilité peut faire passer le p99 de 120 µs à 4 ms et envoyer des ordres sur des prix périmés : la mesure relie une distribution à une perte réelle.

[Approfondir : 6.1 Définir les métriques et les SLO →](cours-complet.html#61-definir-les-metriques-et-les-slo)

### Pièges fréquents de la mesure de latence

- **Soustraire un timestamp de venue d'un timestamp local** sans borne d'offset : on mesure l'écart d'horloge.
- **Ne regarder que la moyenne** : la queue p99 et p99.9 est ce qui coûte de l'argent en trading.
- **Mesurer en charge fermée** ou avec un générateur qui ignore les événements dus : coordinated omission.
- **Sommer des percentiles** par étage pour fabriquer un chiffre de bout en bout.
- **Inclure le démarrage dans le SLO** ou, à l'inverse, le masquer sans le mesurer séparément.
- **Oublier le coût de l'instrumentation** et comparer des essais avec des outils différents.

> **À retenir** — Tick-to-trade, tick-to-ack, round-trip et ingestion mesurent des choses différentes : nommez les points de capture et ne mélangez jamais deux domaines d'horloge sans borne d'offset. Mesurez en charge ouverte, corrigez le coordinated omission, conservez les queues par histogrammes et publiez toujours `n`, la charge et le protocole. Un SLO se rattache à une décision métier via son budget d'erreur ; la loi de Little et les tests par paliers dimensionnent files et marge. Une latence faible sur des données fausses n'a aucune valeur.

[Approfondir : TP 6, calculer les latences et percentiles →](cours-complet.html#62-tp-6-latence-tick-to-trade)

## 7. Déploiement et exploitation

### 7.1 Environnements, parité et promotion

Déployer un système de trading n'est pas redémarrer un service : chaque changement peut envoyer un ordre, perdre une exécution ou geler une stratégie. La première barrière est la séparation des **environnements**. On distingue au minimum le développement (données synthétiques, mocks), l'intégration (rejeu enregistré, simulateur), la recette (flux proche de la production, désynchronisé, sessions de test de la venue) et la production (temps réel, credentials de production). Pour chacun, documentez les données utilisées, les venues et sessions, les identités et secrets, les limites de risque, le niveau de log et la rétention. Une recette qui utilise les identifiants de production annule la séparation ; une intégration branchée sur le multicast de production sans isolation peut déclencher des décisions réelles.

La **parité** entre recette et production ne signifie pas que les valeurs sont identiques : les endpoints, limites, tailles de file et identités diffèrent légitimement. Elle porte sur le **binaire et son image**, les schémas, les versions de bibliothèques, la topologie réseau, les paramètres noyau et la structure de la configuration. Un écart de version de schéma ou de bibliothèque découvert en production est un défaut de promotion. La bonne pratique est de construire une fois et de promouvoir l'**artefact** par digest ou signature sans le reconstruire pour chaque environnement. Le pipeline construit, teste, signe et publie ; le déploiement vérifie la signature et le digest avant d'installer.

Ce continuum se matérialise par une **porte de sortie** entre chaque étape : tests passés, configuration validée, secrets résolus par référence, fenêtre approuvée, plan de rollback prêt. La promotion est une décision, pas une copie de fichiers. En production, la santé du système (sessions, fraîcheur du market data, horloges, limites, kill switch) est vérifiée avant d'ouvrir le trafic ou les ordres. Un déploiement sans critère de sortie n'est pas contrôlé ; un déploiement sans procédure de retour testée n'est pas réversible.

| Environnement | Données | Venue | Secrets | Objectif | Interdit |
| --- | --- | --- | --- | --- | --- |
| Développement | synthétiques | mock/simulateur | coffre dev | itérer, tests unitaires | credentials de production |
| Intégration | rejeu enregistré | simulateur | coffre int | contrats, flux, reprise | accès production non filtré |
| Recette | proche production | session de test | coffre recette | acceptation, charge, rollback | envoi réel non autorisé |
| Production | temps réel | production | coffre prod, rotation | exploiter | debug manuel non tracé |

La **dérive de configuration** se détecte en comparant périodiquement l'état observé (fichiers, variables, limites, version de schéma, secrets référencés) au dépôt et à l'artefact déployé. Toute modification manuelle en production doit être interdite ou passer par une procédure d'urgence tracée qui ramène un changement dans le dépôt sous 24 heures. Un système qui a divergé de sa source de vérité ne peut plus être reproduit ni rollbacké de façon fiable.

[Approfondir : validité d'un plan de déploiement →](cours-complet.html#72-atelier-valider-un-plan-de-deploiement)

### 7.2 Configuration versionnée, secrets et rotation

La **configuration** est un artefact de code : elle vit dans Git, passe par revue, possède une version ou un hash, et est référencée au déploiement. Séparez les couches — valeurs par défaut non sensibles, valeurs par environnement, surcharges explicites et références de secrets — et rendez la précédence déterministe et testée. Refusez les champs inconnus, les types implicites, les valeurs vides et les noms ambigus : une faute de frappe sur un nom de venue ou un symbole doit échouer au démarrage, pas produire un comportement silencieux. Validez aussi les plages (tailles de file, timeouts, débits maximaux) et les cohérences croisées (symboles déclarés, limites par stratégie, devise de compte, secret référencé présent).

Au démarrage, journalisez sans les valeurs sensibles le hash de configuration, la version du code et de l'artefact, l'environnement, les sessions et les limites chargées. Conservez un **snapshot immuable** de la configuration active avec chaque session pour l'audit et le rejeu. Un changement à chaud compare l'ancienne et la nouvelle configuration, rejette les changements de schéma incompatibles et trace qui a modifié quoi, quand et pourquoi. Les **feature flags** (interrupteurs de fonctionnalité) restent typés, peu nombreux, journalisés et supprimés après stabilisation : un flag oublié devient une configuration cachée non testée. Enfin, les limites de risque ne doivent jamais être modifiables par le processus de trading lui-même : utilisez un magasin en lecture seule mis à jour par un contrôleur séparé, avec approbation et journal.

Les **secrets** (clés FIX, certificats, mots de passe, jetons, clés de chiffrement) ne doivent apparaître ni dans Git, ni dans une image, ni dans un fichier en clair, ni dans les logs, ni dans la ligne de commande. Préférez un coffre avec authentification forte, identités de service et secrets dynamiques à durée courte ; le processus récupère une référence au démarrage et le coffre journalise chaque accès. La **rotation** se prépare avec un mécanisme de double secret : l'ancien et le nouveau sont valides pendant une fenêtre de grâce, les connexions existantes vivent avec l'ancien jusqu'à leur renouvellement, les nouvelles utilisent le nouveau. Validez le nouveau secret par un test de connexion avant de révoquer l'ancien, surveillez les erreurs d'authentification pendant la bascule et raccourcissez les caches au-delà de la fenêtre. En urgence, une révocation immédiate doit être possible, suivie d'un redémarrage propre des sessions.

Un secret compromis ne se « rotationne » pas seul : il faut révoquer, rechercher les usages anormaux, vérifier l'intégrité des ordres et des journaux, puis documenter l'incident. Pour les accès humains, exigez MFA (authentification multifacteur), sessions nominatives à durée limitée et journal d'audit. Les accès de secours (*break-glass*) sont rangés dans un coffre à usage exceptionnel, déclenchent une alerte, exigent une justification et expirent automatiquement. Un compte partagé rend l'attribution impossible et constitue un constat d'audit majeur. Séparez aussi les secrets de build et de déploiement des secrets de trading : un pipeline compromis ne doit pas pouvoir ouvrir une session d'ordres.

### 7.3 Ombre, canary, sondes et critères d'ouverture

Un déploiement de trading se juge à la qualité des décisions et à l'absence d'ordres indésirables, pas au simple fait que le processus démarre. Le mode **ombre** (*shadow*) consiste à faire recevoir au nouveau binaire les mêmes ticks, à reconstruire le carnet et à calculer les décisions, sans envoyer aucun ordre ; on compare ensuite décisions, messages sérialisés et timings avec la version de référence. Tout écart doit être expliqué par une différence de configuration ou de version ; un écart inexpliqué bloque la promotion. Attention à l'isolation : un mode ombre qui consomme les mêmes files que la production peut voler des messages ou saturer la file réelle.

Le **canary** expose une fraction bornée du risque : un symbole peu liquide, une stratégie secondaire, une venue de test ou un pourcentage du notionnel avec un plafond dur. Définissez des critères de succès mesurables sur une fenêtre (latence, rejets, erreurs de session, gaps, écarts de réconciliation, nombre d'ordres, position maximale) et des critères d'abandon automatiques (dépassement de seuil, erreur de connexion, divergence de position, boucle de retry, absence de heartbeat). Un canary sans plafond de risque n'est pas un canary. Pour les composants à état (carnet, position, file), le basculement doit drainer les ordres ouverts, transférer ou reconstruire l'état, et empêcher deux instances d'envoyer des ordres pour le même compte. Selon le composant, choisissez le **rolling** (sans état ou reprise idempotente), le **blue/green** (bascule contrôlée) ou l'**expand/contract** (schémas et protocoles).

Distinguez trois sondes. La **liveness** répond à « le processus est-il vivant, faut-il le redémarrer ? ». La **readiness** répond à « peut-il trader maintenant ? » et doit vérifier des conditions métier : session authentifiée, séquences cohérentes, carnet complet et frais, horloge sous seuil, limites chargées, stockage disponible, files sous contrôle, kill switch joignable, réconciliation initiale terminée. La **startup** couvre l'initialisation lente. Un liveness trop agressif redémarre un processus qui rattrape un snapshot ; un readiness trop permissif laisse trader sur un carnet incomplet. Une sonde de santé ne doit jamais envoyer d'ordre réel : utilisez une sonde dédiée ou une session de test.

Les **critères d'ouverture** forment une liste ordonnée avec un responsable : connectivité et authentification, snapshot et rattrapage, vérification de l'horloge et de l'offset, hash de configuration, positions et ordres ouverts, test du kill switch, alertes vertes, stockage et rétention, fenêtre approuvée. Les **critères de fermeture** sont symétriques : plus de nouveaux ordres, annulation ou conservation explicite des ordres ouverts, attente des accusés et exécutions, réconciliation finale, sauvegarde des journaux, arrêt ordonné des consommateurs, contrôle des positions. Un feu vert automatique accélère la routine mais ne remplace pas une revue humaine pour un changement majeur, une nouvelle venue ou une modification de risque.

[Approfondir : checklist avant ouverture →](cours-complet.html#b2-checklist-avant-ouverture)

### 7.4 Changement, observabilité et alertes actionnables

Classez les **changements** : standard (procédure éprouvée, risque faible, pré-autorisée), normal (revue et approbation, fenêtre planifiée), urgent (incident en cours, approbation réduite, post-revue obligatoire). Chaque changement porte un identifiant, un objectif, un périmètre, une analyse de risque, un plan de test, un plan de rollback, une fenêtre, des communications avant/pendant/après et des preuves. Les périodes sensibles — ouverture, clôture, annonces macroéconomiques, pics de volatilité — sont des **fenêtres gelées** : un changement non urgent n'y est pas autorisé. La communication vise les bonnes parties (trading, risque, exploitation, conformité, parfois la venue) sur un canal unique, avec un responsable et un format court : quoi, impact, heure, action attendue. Pendant le changement, publiez l'état (en cours, vérifié, terminé, annulé) et les métriques clés ; après, archivez le compte rendu et mettez à jour runbook et inventaire.

L'**observabilité** combine métriques, logs structurés, traces et événements d'audit. Les métriques couvrent les signaux d'or — latence, trafic, erreurs, saturation — plus les signaux propres au trading : fraîcheur, gaps, séquences, positions, ordres ouverts, rejets, accusés manquants, offset d'horloge, état du kill switch. Les logs sont structurés (clé/valeur ou JSON), horodatés avec leur domaine et corrélés par `ClOrdID`, `OrderID` et identifiant de session. Séparez les logs de debug des **journaux d'audit** : l'audit doit être fiable, protégé en intégrité, conservé selon la politique et ne pas dépendre d'un échantillonnage. Contrôlez la cardinalité : un label par `ClOrdID` ou par prix fait exploser la mémoire du système de métriques ; gardez les identifiants dans les logs et des agrégats dans les métriques.

Chaque **alerte** a un propriétaire, un seuil justifié, une fenêtre, un runbook, un canal et un test périodique. Distinguez les alertes **symptôme** (p99 dégradé, gap non récupéré, position divergente), qui déclenchent l'action, des alertes **cause** (CPU, file, GC, offset PTP), qui orientent le diagnostic. Testez les alertes en injectant des pannes : une alerte jamais déclenchée n'est pas une preuve. Surveillez aussi la supervision elle-même (métriques absentes, collecte en retard), car une panne silencieuse de l'observabilité est un angle mort.

### 7.5 Rollback, reprise et capacité

Le **rollback** se décide sur des critères prédéfinis : hausse des rejets, latence hors SLO, écart de réconciliation, erreur de session, comportement anormal des ordres. Le **roll-forward** (correctif immédiat) peut être préférable si le retour arrière est plus risqué, mais il se décide consciemment. Un rollback réussi suppose : artefact précédent conservé et signé, configuration précédente versionnée, schéma de données compatible ou migration réversible, ordres en vol traités, positions réconciliées, producteurs et consommateurs en versions compatibles. Pour un système à état, un rollback ne doit pas remettre un carnet ancien face à un flux nouveau sans resynchronisation. Testez le rollback à chaque version majeure et périodiquement, dans un scénario réaliste (session ouverte, ordres en vol, gap en cours, position non réconciliée), chronométrez-le et conservez la trace comme preuve d'acceptation.

Définissez les objectifs de reprise par composant : le **RTO** (Recovery Time Objective, durée acceptable avant reprise du service) et le **RPO** (Recovery Point Objective, perte de données acceptable). Un moteur de décision tolère souvent quelques secondes d'arrêt mais pas une position incohérente ; un stockage de ticks tolère une reprise plus longue avec un rejeu idempotent. La **capacité** se planifie sur la croissance des symboles, des débits, de la rétention et des réplicas, mais aussi sur les limites des venues (débit d'ordres, taille de session, nombre de connexions) et du réseau (multicast, bande passante, buffers). Revoyez trimestriellement les courbes de débit, de stockage et de latence, et simulez la perte d'un nœud ou d'un site.

Un plan de capacité doit dire ce qui se dégrade **en premier** quand la limite est atteinte, quelle marge reste disponible et quelle action est prévue : réduire le périmètre, ajouter un nœud, archiver, renégocier une limite venue. Exemple : un débit nominal de 20 000 messages/s, un pic à 35 000 et une capacité mesurée à 40 000 laissent 12,5 % de marge ; la première action est sans doute de réduire les symboles non critiques plutôt que d'ajouter du matériel en pleine séance. Les files, les disques, les offsets Kafka et les limites de la venue sont souvent les vrais goulots.

[Approfondir : 7.1 Changement, vérifications et rollback →](cours-complet.html#71-changement-verifications-et-rollback)

### Pièges fréquents du déploiement

- **Modifier un fichier en production à la main** ou déployer pendant une séance active sans fenêtre ni go/no-go.
- **Mettre des secrets dans Git, l'image ou les variables lisibles**, ou utiliser un compte partagé.
- **Croire qu'un rollback suffit** alors que le schéma de données ou le protocole a changé de façon incompatible.
- **Confondre liveness et readiness** : redémarrer un processus qui rattrape, ou trader sur un carnet incomplet.
- **Canary sans plafond de risque**, ou mode ombre qui vole les messages de la production.
- **Alerte sans propriétaire ni runbook**, métrique à cardinalité explosive, supervision non surveillée.

> **À retenir** — Un déploiement est un changement contrôlé : artefact construit une fois et promu par digest, configuration versionnée et validée, secrets uniquement dans un coffre et rotationnés par double secret. La parité recette-production porte sur les contrats et les versions, pas sur les valeurs. Ombre puis canary borné, sondes business et critères d'ouverture ordonnés avant d'envoyer le premier ordre. Observabilité actionnable, fenêtres gelées et rollback testé avec RTO/RPO et capacité chiffrés : un changement réussi est aussi un runbook et un inventaire à jour.

[Approfondir : 7.0 Comprendre les concepts →](cours-complet.html#70-comprendre-les-concepts)

## 8. Résilience, incident et conformité

### 8.1 Taxonomie des défaillances et réponses bornées

Une plateforme de trading échoue rarement d'une seule façon à la fois. Une session tombe, un flux de market data saute, une position diverge, un ordre reste sans réponse, le composant de risque devient indisponible. La **résilience** consiste à détecter, contenir et récupérer sans créer de risque supplémentaire ; elle n'est pas l'absence de panne, mais l'absence d'aggravation. Un redémarrage automatique qui renvoie des ordres non réconciliés transforme une panne technique en perte financière.

Le vocabulaire de la réponse tient en quelques termes. Un **mode de défaillance** est une façon dont un composant peut échouer ; il doit avoir un détecteur, un seuil, une action automatique et une action humaine. Le **MTTD** (Mean Time To Detect) mesure le délai moyen de détection : un incident non détecté peut envoyer des ordres pendant des minutes. La **contenance** regroupe les actions immédiates qui limitent l'impact (kill switch, isolement d'une session, gel d'une stratégie). Une réponse est dite **bornée** quand elle a une limite de durée, de volume ou de périmètre et qu'elle est réversible ou escaladée : un redémarrage en boucle sur une file saturée ou une resynchronisation qui écrase le carnet sans snapshot valide ne sont pas des réponses bornées.

| Défaillance | Détecteur | Réponse automatique bornée | Décision humaine |
| --- | --- | --- | --- |
| Session venue perdue | heartbeat, erreur TCP/TLS, logout | arrêt des envois, session marquée DOWN, reconnexion avec backoff | vérifier séquence, ordres ouverts, réconcilier |
| Gap de market data | saut de séquence, compteur | carnet marqué incomplet, décisions gelées, demande de snapshot | valider le snapshot, reprendre ou réduire |
| Accusé perdu / timeout | timer par `ClOrdID` | gel du retry, interrogation de la venue | réconcilier, confirmer ou annuler |
| Exécution partielle | cumul des fills | mise à jour position et reliquat | vérifier prix, quantité, risque |
| Position incohérente | comparaison périodique | kill switch nouveaux ordres, alerte SEV1 | investiguer, corriger avec trace |
| Saturation de file | profondeur, latence d'attente | backpressure ou drop marqué | réduire le périmètre, augmenter la capacité |
| Panne d'horloge | offset/dérive PTP | mesures marquées invalides, alerte | requalifier les timestamps, vérifier les décisions |
| Risk indisponible | heartbeat, timeout | blocage des nouveaux ordres | décider reprise ou arrêt selon la politique |
| Stockage indisponible | erreur d'écriture, espace | buffer borné puis arrêt si plein | basculer, purger, rejouer, préserver les preuves |
| Configuration invalide | validation au démarrage | refus de démarrer | corriger la version, revoir, redéployer |

Le **split-brain** est un mode de défaillance spécifique aux architectures actives/actives ou aux bascules automatiques : deux instances se croient leaders et envoient des ordres pour le même compte. On s'en protège par une élection de leader avec quorum, un **jeton de fencing** (un numéro d'époque refusé par la venue ou le composant d'envoi s'il est périmé) et une vérification d'identité de session. Un basculement sans fencing doit être interdit sur le chemin des ordres. De même, un redémarrage automatique doit être conditionné à l'état de réconciliation : si l'état local est inconnu, le redémarrage passe en mode observation (lecture seule) et n'envoie rien jusqu'à validation.

La **dégradation** doit être ordonnée et documentée : quels flux continuent, quels symboles sont gelés, quelles stratégies passent en lecture seule, quelles limites sont réduites. Un mode dégradé qui laisse une stratégie trader sans carnet fiable est plus dangereux que l'arrêt. Définissez les transitions et les critères de retour à la normale, et évitez les bascules répétées (*flapping*) par hystérésis, backoff et verrou manuel après N échecs. Chaque transition produit un événement horodaté et une alerte, même si l'état revient à la normale.

### 8.2 Reconnexion, resynchronisation et ordre inconnu

La **reconnexion** se déroule en phases contrôlées. D'abord **détecter** la perte et geler les nouveaux envois pour la session concernée. Ensuite **authentifier** et rétablir la session en vérifiant les séquences attendues ; en cas de trou, demander un *resend* ou décider d'une resynchronisation complète selon la politique. Puis **réconcilier les ordres** : lister les ordres ouverts et ceux dont l'accusé est inconnu à partir des journaux locaux et des identifiants client, interroger la venue (statut par `ClOrdID`, `OrderID`, exécutions), et ne jamais réémettre un ordre inconnu sous un nouvel identifiant. Enfin **reconstruire le carnet** par snapshot suivi du replay des incréments, vérifier séquence et fraîcheur, et seulement alors réautoriser les décisions.

L'**ordre inconnu** est le cas critique : son état final (accepté, rejeté, exécuté) n'est pas confirmé. Un *timeout* ne signifie pas « ordre non envoyé », il signifie « état inconnu ». La règle est absolue : ne pas réémettre à l'aveugle, mais interroger la venue et attendre la réconciliation. Un ordre renvoyé avec un nouveau `ClOrdID` peut doubler la position. L'**idempotence** repose sur des identifiants stables et un cache persistant : `ClOrdID` généré avant l'envoi et jamais régénéré lors d'un retry, mapping `ClOrdID -> OrderID`, journal d'état par ordre avec ses transitions, et réponse à un doublon comme un accusé de l'ordre existant. Un cache uniquement en mémoire disparaît au redémarrage : persistez-le ou prenez l'identifiant de la venue comme source de vérité.

Un retry doit avoir une politique explicite : nombre maximal, backoff avec *jitter*, fenêtre de validité, et arrêt sur erreur de validation — un rejet métier n'est pas un timeout. Pour les flux de market data, la **resynchronisation** gère la combinaison snapshot + incréments : demander un snapshot avec son numéro de séquence, mettre en tampon les incréments reçus pendant la récupération, appliquer ceux postérieurs au snapshot, détecter les trous et marquer le carnet invalide jusqu'à complétude. Un snapshot ancien appliqué sans tampon perd les mises à jour intermédiaires ; un snapshot récent appliqué sans contrôle de séquence peut créer un état incohérent. Si le snapshot est indisponible, choisissez explicitement entre attendre avec backoff ou arrêter la stratégie : ne continuez jamais sur un carnet marqué incomplet.

[Approfondir : runbook de l'incident « ordre inconnu » →](cours-complet.html#b3-runbook-dincident-ordre-inconnu)

### 8.3 Réconciliation et preuves exploitables

La **réconciliation** compare au moins quatre sources : les journaux locaux d'ordres et de décisions, les accusés et exécutions de la venue, les positions et soldes du compte, et les enregistrements de compensation ou de back-office. Elle tourne au démarrage, après chaque reconnexion et à cadence régulière. Les écarts peuvent porter sur une quantité, un prix, un statut, des frais, un horodatage ou un identifiant ; chacun reçoit un statut (ouvert, expliqué, corrigé, accepté avec justification), un propriétaire, une échéance et une preuve. Une réconciliation automatique peut proposer une correction, mais une correction de position financière est validée par un humain autorisé et tracée. Un contrôle de complétude qui ne compare que les totaux peut masquer deux erreurs qui se compensent : comparez aussi les ensembles d'identifiants et les transitions d'état.

Les **preuves** d'audit doivent être complètes, horodatées avec un domaine d'horloge identifié, intègres et accessibles aux personnes autorisées. « Intègre » implique un stockage en ajout seul ou avec chaînage de hachages, un contrôle d'accès en lecture, une journalisation des accès et une rétention adaptée. Séparez les journaux d'audit des journaux de debug et protégez les clés de signature ou d'horodatage. Un log applicatif reconstruit après incident, ou stocké dans un système où un opérateur peut modifier sans trace, n'est pas une preuve fiable. Pour un audit, préparez un **dossier** structuré par incident ou période : journaux d'ordres et d'exécutions, messages bruts, journaux de session FIX, configurations versionnées avec hash, versions de code, journaux d'accès, alertes, métriques, chronologie, décisions, communications, réconciliations signées.

La **chaîne de conservation** documente qui a accédé aux preuves, quand, pour quel motif, et comment l'intégrité est vérifiée. On utilise un stockage immuable ou **WORM** (*Write Once Read Many*, support non réinscriptible), des sauvegardes chiffrées, des clés d'accès séparées et une procédure de **gel** (*legal hold*) en cas de litige ou d'enquête. Testez périodiquement la restauration des journaux et la lisibilité des archives : une rétention de sept ans sur un format illisible ou sans schéma est inutile. La **conformité** varie selon la juridiction, l'instrument et le statut de l'entité : conservation des ordres et exécutions, meilleure exécution, surveillance des abus de marché, reporting, contrôle des accès, gestion des incidents, continuité. Transformez chaque exigence en contrôle technique testable et documentez durées de rétention, règles de purge et destinataires autorisés. Un changement de rétention ou de schéma de journal se valide avec la conformité avant déploiement.

### 8.4 Commandement d'incident, sévérité et post-mortem

Un incident de trading se pilote avec des rôles explicites, même en petite équipe. Le **commandant d'incident** coordonne, décide et arbitre ; il ne fait pas le diagnostic technique en parallèle. L'**officier technique** (ou les experts par composant) investigue et propose des actions. Le **responsable communication** prépare les messages vers le trading, le risque, la direction, la conformité et éventuellement la venue. Le **scribe** tient une chronologie horodatée des faits, hypothèses, décisions, actions et preuves. En incident prolongé, prévoyez une relève et un journal de passation. L'objectif n'est pas la bureaucratie : c'est d'éviter les décisions contradictoires et les actions non tracées.

Les communications sont courtes, factuelles et datées : état actuel, impact connu ou estimé, actions en cours, prochaine mise à jour, demande éventuelle. Ne présentez jamais une hypothèse non vérifiée comme un fait, et distinguez la communication interne de la communication réglementaire ou client, qui suit ses propres procédures et délais. Conservez les messages dans le dossier d'incident, car ils font partie des preuves. Pour tout incident touchant ordres, positions ou données personnelles, vérifiez auprès de la conformité l'obligation de notification et le délai applicable.

La **sévérité** reflète l'impact réel et potentiel : perte financière, exposition non maîtrisée, ordres non réconciliés, données de marché invalides exploitées, indisponibilité d'une venue, atteinte à la sécurité ou à la conformité. Un score automatique comme celui de l'atelier est une aide, pas un jugement : une même panne peut passer de SEV3 à SEV1 quand on découvre que des stratégies ont tradé sur un carnet faux. Pour chaque niveau, définissez délai de prise en charge, autorité décisionnelle, canal, fréquence de communication, obligation de post-mortem et de notification.

La **chronologie** d'incident inclut au minimum : détection (heure, source, première alerte), qualification (impact, périmètre, sévérité), confinement (kill switch, gel), diagnostic (hypothèses, preuves), correction (changement, validation), réconciliation (ordres, positions, soldes, sign-off), reprise (critères, heure) et clôture (leçons, actions). Notez les temps d'horloge et leur domaine, conservez les timestamps bruts, et attribuez chaque décision à un acteur avec l'information dont il disposait — cela distingue une erreur de jugement d'un défaut de procédure ou de donnée. Le **post-mortem** est sans blâme mais exigeant sur les faits : que s'est-il passé, pourquoi les contrôles n'ont-ils pas détecté ou contenu plus tôt, quel a été l'impact chiffré, quelles hypothèses étaient fausses, quelles actions corrigent la cause et lesquelles améliorent détection ou impact. Chaque action a un propriétaire, une échéance, un critère de vérification et un suivi ; « faire plus attention » n'est pas une action. Ajoutez des tests de non-régression : scénario de chaos, test de reconnexion, alerte injectée, exercice de rollback.

[Approfondir : qualifier un incident et choisir les actions immédiates →](cours-complet.html#82-atelier-qualifier-un-incident)

### 8.5 Exemple chiffré et pièges

Prenons un incident concret. À 09:31:12, la séquence du flux d'un symbole passe de 4 812 à 4 815 : trois messages manquent. Le détecteur marque le carnet incomplet et gèle les décisions pour ce symbole en 40 ms (MTTD local). Un snapshot est demandé ; il arrive à 09:31:12,480 avec la séquence 4 820. Les incréments reçus pendant l'attente (4 815 à 4 820) sont tamponnés puis appliqués après le snapshot. À 09:31:12,512 le carnet est cohérent et frais, la reprise est autorisée. Impact : aucune décision sur 0,5 s pour un symbole, zéro ordre émis sur un état incomplet. Contre-exemple : si le système avait continué à trader pendant 500 ms à 10 ordres/s sur un carnet faux, il aurait pu envoyer 5 ordres sur des prix erronés, chacun ensuite à réconcilier et potentiellement à corriger.

Autre exemple, un **écart de position** : journal local +200 actions, venue +100. On gèle les nouveaux ordres, on compare les ensembles d'identifiants d'exécution, on trouve un doublon local sur un `exec_id` et on le déduplique. La position corrigée est validée par un humain autorisé, l'écart documenté (statut « corrigé », cause, preuve), puis la reprise se fait avec des limites réduites ; sans explication, elle attendrait l'analyse complète.

### Pièges fréquents de la résilience

- **Redémarrer automatiquement et renvoyer les ordres en attente** sans réconciliation : doublons et positions fantômes.
- **Réémettre un ordre inconnu avec un nouveau `ClOrdID`**, ou considérer un timeout comme un échec définitif.
- **Continuer à trader sur un carnet marqué incomplet** ou appliquer un snapshot sans tamponner les incréments.
- **Écraser des journaux pour « repartir propre »**, ou stocker les preuves dans un système modifiable sans trace.
- **Basculer automatiquement sans fencing** : split-brain et double envoi sur le même compte.
- **Déclarer l'incident terminé dès que le prix revient**, sans réconciliation ni sign-off.

> **À retenir** — Chaque défaillance a un détecteur, une réponse automatique bornée et une décision humaine ; le split-brain se prévient par quorum et fencing. Un timeout est un état inconnu : on interroge et on réconcilie, on ne réémet jamais à l'aveugle. La réconciliation compare journaux, venue, positions et compensation, et toute correction financière est validée et tracée. Les preuves se conservent en ajout seul avec chaîne de conservation ; l'incident se pilote avec un commandant, une chronologie, une sévérité réévaluée et un post-mortem avec actions vérifiables.

[Approfondir : 8.1 Réconciliation, preuves et incident →](cours-complet.html#81-reconciliation-preuves-et-incident)

## 9. Sécurité des systèmes de trading

### 9.1 Modèle de menace, actifs et frontières de confiance

Une plateforme de trading est une cible de choix : un ordre non autorisé coûte cher, une fuite de stratégie détruit un avantage, une indisponibilité bloque une position. Un **modèle de menace** utile part des **actifs** et des chemins d'attaque, pas d'une liste de produits. Les actifs prioritaires sont les ordres et leur intention (stratégie, signal, quantité, prix), les positions et soldes, les credentials de session et clés de signature, les limites de risque et le kill switch, le code et les artefacts de build, les données de marché et leur intégrité, les journaux d'audit et les données de référence. Pour chacun, notez la valeur pour l'attaquant, la confidentialité, l'intégrité et la disponibilité attendues, ainsi que son propriétaire.

Les **acteurs** incluent l'attaquant externe opportuniste ou ciblé, l'insider malveillant ou négligent, le fournisseur ou prestataire compromis, la chaîne d'approvisionnement logicielle, le compte de service mal configuré et l'erreur d'exploitation. Les **frontières de confiance** séparent Internet et accès distants, le réseau bureautique, le réseau de production, la zone de market data, la zone d'ordres, la zone d'administration, la zone de build et le coffre de secrets. Chaque traversée de frontière doit être identifiée, authentifiée, autorisée, chiffrée si nécessaire et journalisée. Un pare-feu qui cloisonne un réseau « interne » ne dispense pas de ces contrôles.

| Menace | Exemple concret | Contrôle préventif | Détection |
| --- | --- | --- | --- |
| Usurpation de session | vol de clé FIX, fixation de session | mTLS, clé par session, allowlist IP, rotation | erreurs d'auth, nouvelle IP, double session |
| Injection d'ordre | champ malformé, prix ou quantité aberrants | validation de schéma, contrôles pré-trade, rejet | rejets, ordres hors limites, `ClOrdID` inattendu |
| Rejeu de message | rejeu d'un ordre valide capturé | séquence, nonce, horodatage, idempotence | doublons, séquence incohérente, âge du message |
| Élévation de privilèges | service market data autorisé à trader | identités séparées, ACL réseau, moindre privilège | appel d'API interdit, changement de rôle |
| Compromission de build | dépendance malveillante, artefact modifié | lockfile, signature, provenance, revue | écart de hash, dépendance nouvelle, alerte scanner |
| Abus insider | modification de limite, export de stratégie | MFA, séparation des tâches, double validation | accès hors horaires, export anormal, changement de config |
| Déni de service | saturation de la passerelle, épuisement de file | quotas, backpressure, limitation de débit | latence, drops, épuisement ressource |
| Fuite de secrets | secret dans un log ou une image | masquage, coffre, scan de secrets | alerte scanner, accès coffre anormal |

Un modèle de menace se lit par **scénarios** : « un attaquant obtient un accès en lecture au dépôt ; peut-il modifier un artefact déployé ? », « un fournisseur de market data est compromis ; peut-il envoyer un ordre ? », « un opérateur de supervision peut-il désactiver le risk ? ». Pour chaque scénario, identifiez les contrôles qui cassent la chaîne et ceux qui ne font que ralentir. Un contrôle ni testé ni surveillé n'est pas une garantie.

### 9.2 Sessions, identités, validation des messages et anti-rejeu

Une session de trading doit être **nominative pour le service** : une identité par stratégie, par environnement et si possible par venue, jamais un compte partagé. Authentifiez mutuellement les parties lorsque le protocole le permet (**mTLS**, TLS mutuel où chaque côté présente un certificat), chiffrez le transport si le réseau n'est pas physiquement dédié, et restreignez les sources par adresse ou attestation d'identité. Les clés et certificats ont une durée de vie courte et se renouvellent sans interruption. Côté FIX, vérifiez `SenderCompID`, `TargetCompID`, séquences, `SendingTime` avec une tolérance de dérive, `PossDupFlag` et `OrigSendingTime` ; refusez les messages trop anciens ou trop futurs et journalisez le rejet sans divulguer de secret.

La **validation des messages** s'effectue avant tout effet de bord : schéma, types, bornes, champs obligatoires, taille maximale, cohérence croisée (symbole autorisé pour le compte, quantité multiple du lot, prix multiple du tick, devise, côté), et refus des champs inconnus selon la politique. Un message syntaxiquement valide mais absurde métier — prix à zéro, quantité négative, notionnel énorme, instrument non autorisé — doit être rejeté par le pré-trade, pas par la venue. L'**injection** peut venir d'un champ texte, d'un identifiant, d'une désérialisation ou d'un parseur : pas d'évaluation dynamique, taille de message bornée, et les erreurs de parsing sont traitées comme des événements de sécurité.

Contrôlez le **débit et la répétition** : quota par session et par stratégie, limite de messages par seconde, détection des rafales anormales, protection contre le rejeu par séquence et idempotence. Une session compromise peut envoyer des ordres parfaitement valides : la détection repose alors sur le comportement (volume, instruments, horaires, prix, annulations) et sur la capacité à révoquer vite l'identité. Prévoyez une procédure de **révocation de session** : couper l'identité, invalider les clés, annuler les ordres ouverts via un canal séparé, réconcilier et préserver les preuves.

[Approfondir : checklist de sécurité avant session →](cours-complet.html#b6-checklist-de-securite-avant-session)

### 9.3 Secrets, accès d'urgence, segmentation et kill switch

Un secret ne doit exister qu'à l'endroit où il est utilisé et pour la durée nécessaire. Utilisez un coffre ou un **HSM** (module de sécurité matériel) pour les racines de confiance, des secrets dynamiques à durée courte pour les sessions et les bases, et une enveloppe de chiffrement avec rotation des clés de données. Le processus de trading reçoit une référence ou un jeton éphémère, pas un mot de passe permanent. En mémoire, évitez les copies inutiles, les logs et les dumps : en cas de compromission, considérez que tout secret chargé a pu fuir et rotationnez-le. Les variables d'environnement sont lisibles par le processus et parfois par des diagnostics ; préférez un agent local ou une API de coffre avec attestation.

Les **logs** sont filtrés à la source : liste noire des champs sensibles (mot de passe, clé, jeton, compte), masquage structurel, pas de dump de message brut contenant un secret, contrôle des journaux de debug en production. Scannez dépôts, images et artefacts à la recherche de secrets : un secret trouvé dans l'historique Git reste compromis même après suppression du fichier, il faut le rotationner. Les sauvegardes et exports sont chiffrés et soumis aux mêmes contrôles d'accès que la production.

L'**accès d'urgence** (*break-glass*) est un cas à part : il doit rester possible quand le coffre ou l'authentification normale est indisponible, mais jamais silencieux. Concevez-le avec une identité dédiée, un secret scellé, une double validation ou un code à usage unique, une alerte immédiate, une durée de validité courte et une révocation automatique. L'usage est justifié, revu après coup et limité aux opérations nécessaires (annuler des ordres, activer le kill switch), pas à la modification des limites ni à l'export des données. Testez la procédure et vérifiez que l'alerte arrive vraiment.

La **segmentation** sépare réseau et identités par fonction : zone market data en lecture seule, zone d'ordres, zone de risque, zone d'administration, zone de stockage, zone de build. Un service de market data ne doit posséder ni identité d'envoi d'ordres, ni route vers la passerelle d'ordres, ni permission de modifier les limites. Un service de décision ne doit pas pouvoir modifier sa propre limite ni désactiver le kill switch. Limitez les flux sortants (*egress*) aux destinations nécessaires : une exfiltration ou un appel de commande vers l'extérieur est un signal fort. Appliquez le **moindre privilège** aux humains comme aux services : rôles séparés entre développeur, déployeur, opérateur, risk manager et auditeur, séparation des tâches pour les limites, les contreparties et les corrections de position, revue périodique des droits, suppression des comptes inactifs. Les sessions d'administration passent par un bastion avec MFA et enregistrement, jamais par un accès direct depuis un poste bureautique.

Le **kill switch** et le **risk** sont des actifs de sécurité de premier ordre. Ils doivent être indépendants du chemin de décision (composant ou canal distinct), protégés contre la modification non autorisée et capables de fonctionner en mode dégradé. Un kill switch qui partage processus, base ou identité avec la stratégie peut être désactivé par la même compromission. Prévoyez au moins deux mécanismes : un arrêt logiciel avec authentification forte et double validation, et un arrêt d'infrastructure (coupure réseau, arrêt de session côté venue) documenté. Le kill switch laisse passer les annulations, les interrogations de statut et la réconciliation ; il est testé périodiquement, y compris en conditions dégradées, et son état est visible et journalisé.

### 9.4 Chaîne d'approvisionnement et risque fournisseur

La **chaîne de build** transforme code et dépendances en artefact exécuté ; chaque étape se protège. Dépôts avec revue obligatoire et branches protégées, *lockfiles* et versions épinglées, dépendances internes miroirées et scannées, construction reproductible dans un environnement isolé, artefacts signés et publiés avec provenance (**SBOM**, nomenclature des composants logiciels, et attestations de build), déploiement qui vérifie signature et digest. Un pipeline compromis peut modifier le code sans toucher au dépôt : limitez ses droits, séparez les secrets de build des secrets de production et journalisez les accès aux artefacts. Les mises à jour de dépendances passent par revue et tests, pas par fusion automatique sans contrôle.

Le **risque fournisseur** couvre logiciels, données de marché, venues, hébergeurs et prestataires. Évaluez sécurité et continuité, exigences contractuelles (notification d'incident, audit, localisation des données, réversibilité), dépendances critiques et plans de sortie. Pour une venue ou un fournisseur de market data, vérifiez authentification, intégrité du flux, séparation des flux, procédures en cas de compromission et capacité à fournir des preuves. Un fournisseur compromis peut injecter des données ou des messages : traitez ses entrées comme non fiables et validez-les comme toute autre source.

[Approfondir : 9.0 Comprendre les concepts →](cours-complet.html#90-comprendre-les-concepts)

### 9.5 Détection comportementale, réponse et preuves

La détection d'un abus sur une plateforme de trading ne se limite pas aux signatures : un ordre autorisé peut être malveillant. Construisez des détections sur les comportements et les invariants métier : ordre sur un instrument hors du périmètre de la stratégie, quantité ou notionnel dépassant l'historique, pic d'annulations, envoi depuis une nouvelle adresse ou session, connexion hors horaires, changement de limite hors procédure, accès au coffre sans déploiement associé, export massif de ticks ou de positions, lecture de secrets par un service qui ne les utilise pas, binaire non signé, configuration modifiée sans changement approuvé. Chaque détection précise sa source, son seuil, sa fenêtre, son risque de faux positif et la réponse attendue.

**Corrélez** les journaux de session, d'ordres, d'accès, de configuration, de build et d'infrastructure dans un système central avec horodatage cohérent et identifiants communs (`ClOrdID`, identité de service, session, adresse, hash d'artefact). Une alerte isolée sur un rejet est du bruit ; la même identité qui échoue en authentification, se reconnecte depuis une autre adresse puis envoie un ordre hors limite est une chaîne d'attaque. Utilisez des **tokens canaris** (credentials factices, fichiers leurres, comptes de test) pour détecter accès non autorisés et exfiltrations. Surveillez aussi les contrôles eux-mêmes : kill switch désactivé, journal d'audit arrêté, agent de sécurité absent, horloge non synchronisée sont des alertes de haute gravité. Classez les alertes par gravité et conséquence (accès à une capacité d'envoi, modification du risk ou du kill switch, fuite de secret, altération d'artefact, exfiltration, déni de service), avec pour chaque niveau un délai d'accusé, un canal, un responsable et une escalade. Testez les détections par exercices contrôlés et mesurez faux positifs et temps de détection.

En cas de suspicion de compromission, la priorité est de protéger les actifs et de préserver les preuves, pas de rétablir le service au plus vite. La séquence est : **détecter et qualifier** (identités, ordres, données, gravité) ; **contenir** (révoquer identités et secrets concernés, isoler les hôtes, bloquer les flux, activer le kill switch si des ordres peuvent partir) ; **préserver** (copier journaux, images mémoire si nécessaire, captures réseau, horodatages, configurations, hashes) ; **éradiquer** (corriger, reconstruire à partir d'artefacts propres) ; **récupérer** (réconciliation complète, vérification des positions et ordres, surveillance renforcée) ; **clôturer** (rapport, actions, notification réglementaire si requise). Ne réutilisez pas une machine compromise sans reconstruction vérifiée ; ne rotationnez pas un secret avant d'avoir compris son usage, sauf risque immédiat, car vous perdriez une preuve.

Les **preuves** de sécurité comprennent journaux d'authentification et de session, journaux d'accès au coffre, journaux de configuration et de changement, alertes et acquittements, captures réseau, hashes des artefacts déployés, résultats de scan, SBOM, rapports d'analyse, chronologie et décisions. Préservez l'intégrité par hash ou signature et documentez la chaîne de conservation. Pour les journaux de trading liés à un incident, appliquez un gel de rétention et empêchez toute purge automatique ; vérifiez que les preuves restent lisibles avec leurs schémas et versions d'outils.

[Approfondir : détection, réponse et preuves →](cours-complet.html#91-detection-reponse-et-preuves)

### Pièges fréquents de la sécurité

- **Compte partagé entre stratégies** ou identité de service réutilisée entre environnements : attribution impossible, usurpation facilitée.
- **Clé de session dans une variable d'environnement, un log ou une image** : fuite silencieuse et durable.
- **Croire que le réseau interne est sûr** : segmentation absente, service market data capable d'envoyer des ordres.
- **Kill switch dans le même processus que la stratégie**, ou accès d'urgence non révoqué.
- **Dépendance ou artefact non signé** déployé sans vérification de digest ni SBOM.
- **Rotationner un secret avant d'avoir collecté les preuves**, ou ne jamais tester détections et alertes.

> **À retenir** — Le modèle de menace part des actifs (ordres, positions, secrets, risk, kill switch, artefacts) et des traversées de frontières. Identités séparées par stratégie et environnement, mTLS, validation stricte avant tout effet de bord, anti-rejeu par séquence et idempotence. Secrets dans un coffre avec rotation et accès d'urgence tracé ; moindre privilège et segmentation jusqu'aux services ; kill switch et risk indépendants et testés. Protégez la chaîne de build et les fournisseurs, détectez par le comportement et la corrélation, et en incident : contenir, préserver les preuves avant de restaurer.

[Approfondir : audit d'une configuration de sécurité →](cours-complet.html#92-atelier-auditer-une-configuration)

## 10. Projet réel et runbook

### 10.1 Dossier de conception, contrats et décisions d'architecture

Le projet final relie toutes les briques : ingestion du market data, reconstruction du carnet, décision, contrôles pré-trade, envoi d'ordres, gestion des accusés et exécutions, stockage des ticks, supervision, sécurité et conformité. Le livrable n'est pas seulement du code : c'est un **système exploitable**, avec une architecture, des contrats, des preuves et des procédures. Le **dossier de conception** versionné décrit les venues, symboles, sessions, flux, schémas de messages, séquences, files, budgets de latence, limites de risque, dépendances, modes de défaillance et choix. Il inclut un schéma de topologie, les identités, les secrets (par référence), les environnements et les procédures de déploiement. Un ingénieur qui n'a pas participé au projet doit pouvoir comprendre et exploiter le système à sa lecture.

Les **contrats** sont aussi explicites entre composants internes qu'avec la venue : schémas de messages avec version, unités (prix en ticks ou centimes, quantités entières, timestamps en nanosecondes avec domaine), contraintes (champs obligatoires, bornes, cardinalités), garanties de livraison (au plus une fois, au moins une fois, exactly-once avec idempotence), ordres de séquence, règles de compatibilité et exemples valides et invalides. Un contrat sans test de validation n'est pas un contrat. C'est souvent à l'interface entre le carnet, la décision et le risque que naissent les incohérences.

Les **ADR** (*Architecture Decision Records*, décisions d'architecture) consignent le problème, les options, les critères, la décision, les conséquences et les conditions de révision : choix d'un bus de messages, d'un format binaire, d'un modèle de stockage, d'une topologie active/passive ou active/active, d'un mécanisme d'idempotence, d'une stratégie de partitionnement. Une décision réversible se reprend à faible coût ; une décision irréversible (format de données historique, protocole de session, modèle d'identité) mérite davantage de preuves. La revue d'architecture associe exploitation, sécurité et risque, pas seulement des développeurs.

Les **exigences non fonctionnelles** sont chiffrées : budget de latence par étage, débit soutenu et en rafale, disponibilité attendue, RTO/RPO, rétention, capacité de stockage, nombre de symboles, limites de la venue, coût mensuel cible, niveau de sécurité, observabilité et maintenabilité. « Rapide », « fiable » ou « scalable » ne sont pas des exigences. Reliez chaque exigence à un test d'acceptation et à une preuve ; si une exigence n'est pas mesurable en recette, indiquez la méthode de mesure en production et le risque résiduel assumé.

### 10.2 Critères d'acceptation, traçabilité et preuves

Un **critère d'acceptation** est observable, reproductible et défini avant l'exécution : condition initiale, action, résultat attendu, tolérance, preuve. « Le carnet est correct » n'en est pas un ; « après un snapshot et le rejeu de 10 000 incréments avec 3 gaps injectés, le carnet reconstruit est identique au carnet de référence sur tous les niveaux et la séquence finale est 20 007 » en est un. Les tests couvrent chemins nominaux, erreurs, limites, pannes et transitions : démarrage à froid, warm-up, gap, reconnexion, doublon, timeout, rejet, exécution partielle, saturation, rotation de secret, rollback et rejeu.

La **matrice de traçabilité** relie besoin, exigence, test, résultat, preuve et responsable. Une exigence sans test est un risque non couvert ; un test sans exigence peut être exploratoire mais ne prouve pas l'acceptation. Pour chaque preuve, indiquez emplacement, format, horodatage, version du code et de la configuration, et environnement. Un rapport sans version d'artefact ni jeu de données n'est pas une preuve exploitable.

| Domaine | Preuve attendue | Tolérance exemple | Piège |
| --- | --- | --- | --- |
| Latence | histogrammes avec charge, `n`, fenêtre | p99 <= budget à charge cible | moyenne seule, charge fermée |
| Intégrité carnet | replay + comparaison de référence | 0 écart sur séquences | ignorer les gaps injectés |
| Risk | scénarios limites et rejets | 100 % des limites testées | cas nominal seulement |
| Reconnexion | coupure + ordres en vol | 0 doublon, 0 ordre inconnu non résolu | ne pas tester l'accusé perdu |
| Sécurité | scan, SBOM, signature, audit | 0 constat bloquant | preuve non liée à l'artefact |
| Rollback | exercice chronométré | RTO respecté, réconciliation OK | procédure jamais exécutée |

[Approfondir : modèle de preuve d'acceptation →](cours-complet.html#b8-modele-de-preuve-dacceptation)

### 10.3 Rejeu déterministe et données de référence

Le projet doit démontrer sa **rejouabilité** : à partir des ticks stockés, on doit pouvoir reconstruire un carnet et rejouer une décision dans les mêmes conditions. Un rejeu reproductible fige toutes les entrées : ticks avec timestamps de venue et de réception, carnets initiaux, **données de référence** (symboles, `tick_size`, `lot_size`, calendriers, limites), versions de schéma, code et artefacts, configuration, graine de génération, paramètres de stratégie, fuseau et domaine d'horloge. Rendez explicites ou éliminez les facteurs non déterministes : heure courante, aléatoire non seedé, cache partagé, ordre d'itération d'un dictionnaire ou d'une file concurrente.

Organisez le rejeu en trois niveaux : **rejeu brut** (relire les événements, vérifier décodage et séquences), **rejeu de carnet** (reconstruire les carnets et comparer aux snapshots de référence), **rejeu de décision** (exécuter la stratégie et comparer les ordres émis, contrôles pré-trade inclus). Pour chaque niveau, définissez le critère de comparaison : égalité exacte des champs, tolérance sur les timestamps, ensemble des ordres ou métriques agrégées. Une comparaison qui ignore les timestamps peut manquer un changement de latence ; une égalité exacte des identifiants peut échouer à cause d'un compteur non réinitialisé. Le stockage préserve l'ordre et les versions (Parquet partitionné, colonnes typées, schéma compatible, provenance) ; les données historiques ne sont pas modifiées en place. Pour les données sensibles ou personnelles, appliquez minimisation, chiffrement et rétention, et anonymisez tout rejeu de production en environnement de développement.

### 10.4 Runbook, cutover et décommissionnement

Un **runbook** utile est organisé par **symptôme**, pas seulement par composant : pas de ticks, latence élevée, gap, session down, accusé manquant, position divergente, rejets en masse, kill switch actif, stockage saturé, alerte sécurité. Pour chaque symptôme, donnez signaux observables, questions de qualification, actions immédiates ordonnées, actions interdites, critères d'escalade, propriétaire, commandes paramétrées et preuves à collecter. Les commandes ne contiennent ni identifiants en dur ni secrets : les variables viennent de l'environnement ou d'un outil qui résout les identifiants via le coffre.

Le diagnostic procède par élimination : cohérence temporelle et fraîcheur, connectivité et authentification, séquences et carnet, files et capacité, risque et limites, stockage. Ne redémarrez jamais un composant avant d'avoir conservé journaux et état, et vérifiez si le redémarrage peut réémettre des ordres ou perdre un carnet en cours de rattrapage. Incluez des **arbres de décision** simples : par exemple, si un gap est récupérable par snapshot en moins de `X` ms, resynchroniser et reprendre ; sinon geler la stratégie et escalader. Fixez `X` selon le risque et la volatilité, pas au hasard, et testez le runbook avec une personne qui n'a pas écrit le système : les ambiguïtés et connaissances tacites apparaissent immédiatement. Datez et versionnez-le ; un runbook périmé est dangereux.

Une **migration** (nouvelle passerelle, nouveau format, nouveau stockage, nouvelle venue) se fait par étapes réversibles : préparer les deux chemins, exécuter en parallèle ou en ombre, comparer, basculer un périmètre limité, étendre, puis décommissionner. Le **cutover** prévoit fenêtre, gel des changements, communication, plan de retour arrière et réconciliation post-bascule. Si deux systèmes peuvent envoyer des ordres, un seul doit y être autorisé pour chaque compte à tout instant, avec un fencing vérifiable. La migration de données suit **expand/contract** : ajouter le nouveau schéma sans casser les lecteurs, écrire dans les deux formats pendant une période, migrer par lots avec reprise et contrôle de comptage, basculer la lecture, puis retirer l'ancien format après vérification. Le décommissionnement révoque les identifiants, archive ou supprime les données selon la rétention, et met à jour inventaire, runbooks, alertes et tests : un ancien système oublié avec une connexion active est une porte dérobée.

### 10.5 Coût, exploitabilité et pièges du projet

Le **TCO** (coût total de possession) dépasse la facture de calcul : stockage des ticks et des journaux, réplication, bande passante et multicast, licences, environnements de recette, observabilité, coffre et HSM, audits, astreinte et coût des incidents. Modélisez le coût unitaire (par gigaoctet ingéré, par million de messages, par symbole, par ordre) et vérifiez qu'il reste compatible avec la valeur de la stratégie. Une rétention trop longue sans compression ni archivage coûte plus que la valeur des données ; trop courte, elle empêche rejeu et conformité. La **capacité** se dimensionne avec les pics, les réplicas, les snapshots, les compactions, les rejeux et la marge d'exploitation ; n'oubliez pas les rafales (réindexation, rattrapage après panne, rejeu de plusieurs jours). Pour chaque composant, sachez quel est le premier goulot d'étranglement et quelle action le soulage : horizontal, vertical, archivage ou réduction de périmètre.

L'**exploitabilité** se conçoit dès l'architecture : journaux structurés, métriques, traces, sondes de santé, commandes de diagnostic, sauvegarde et restauration, drainage, moyen de désactiver proprement un composant. Un système sans mode lecture seule ni moyen de geler une stratégie individuellement oblige à des arrêts brutaux. Un **Operational Readiness Review** avant mise en production vérifie : runbook testé, astreinte formée, alertes acquittées, accès contrôlés, sauvegardes restaurées, rollback exercé. Le go/no-go est une décision nommée, horodatée et documentée, fondée sur les preuves et les risques résiduels — pas sur une démonstration.

### Pièges fréquents du projet

- **Livrer seulement du code** : ni dossier de conception, ni contrats versionnés, ni runbook exécutable.
- **Confondre démonstration et preuve** : un « ça marche » verbal sans version d'artefact ni données de test.
- **Rejeu dépendant de l'heure courante, d'un fichier modifié à la main ou d'un ordre non déterministe**.
- **Runbook jamais exécuté** par quelqu'un d'autre que son auteur, ou procédure de rollback non chronométrée.
- **Cutover sans fencing** : deux systèmes autorisés à envoyer sur le même compte.
- **Ancien système encore connecté** après décommissionnement, credentials non révoqués.

> **À retenir** — Un système de trading se livre avec son dossier de conception, ses contrats et ADR, ses exigences chiffrées et ses preuves traçables. Un critère d'acceptation est observable et reproductible ; une preuve est liée à une version de code, de configuration et de données. Le rejeu n'est déterministe que si toutes les entrées — ticks, carnets, référentiels, versions — sont figées. Le runbook se construit par symptôme, se teste par un tiers et se versionne ; cutover, migration et décommissionnement sont réversibles, avec un seul émetteur d'ordres par compte. Le TCO et l'exploitabilité font partie de la conception, pas de l'après-coup.

[Approfondir : valider les preuves finales et rendre un verdict →](cours-complet.html#102-atelier-valider-les-preuves-finales)

[Approfondir : checklist de mise en production →](cours-complet.html#b5-checklist-de-mise-en-production)

## Parcours de révision

Ce parcours relit le condensé en quatre temps, du vocabulaire vers la preuve opérationnelle. Il ne remplace pas les TP ni les ateliers du cours complet, mais il permet de vérifier qu'aucune notion n'est laissée de côté.

1. **Jour 1 — flux et protocoles (chapitres 1 à 4).** Redessinez de mémoire le schéma market data / order entry en annotant chaque flèche (protocole, séquence, horodatage, propriétaire, mode de panne). Révisez FIX, SBE, ITCH et OUCH, séquences et gaps, reconstruction du carnet (snapshot + incréments) et cycle de vie d'un ordre avec `ClOrdID` stable. Terminez par les contrôles pré-trade : lequel refuse plutôt que de laisser passer dans le doute ?
2. **Jour 2 — données et temps (chapitres 5 et 6).** Écrivez un schéma de tick minimal avec unités et version ; expliquez pourquoi Parquet est colonnaire et immutable, comment Kafka garantit la durabilité, pourquoi un rejeu exige des versions figées. Refaites un VWAP à trois trades. Décomposez un tick-to-trade par étage, nommez les domaines d'horloge, expliquez le coordinated omission, un budget d'erreur (99 % sur 30 jours) et la loi de Little.
3. **Jour 3 — exploitation, résilience, sécurité (chapitres 7 à 9).** Récitez la chaîne de promotion (artefact signé, configuration, secrets, ombre, canary, readiness, ouverture) et les conditions d'un rollback testé. Pour cinq pannes (session perdue, gap, timeout, position divergente, risk indisponible), donnez détecteur, réponse bornée et décision humaine. Construisez un modèle de menace et associez chaque menace à un contrôle et à une détection ; rappelez fencing, coffre, moindre privilège et kill switch indépendant.
4. **Jour 4 — projet et preuves (chapitre 10) + oral.** Remplissez la matrice exigence → test → preuve → version sur un scénario de bout en bout. Expliquez comment vous prouvez latence, intégrité du carnet, reconnexion sans doublon, réconciliation et rollback. Terminez par les dix idées ci-dessous sans regarder le texte.

Le réflexe transversal à conserver : pour chaque affirmation technique, demandez « quelle preuve, quelle version, quel mode de panne et quelle conséquence financière ? ». Cette question unique relie les dix modules.

## Si vous ne retenez que dix choses

1. **Deux chemins aux propriétés opposées.** Le market data est un flux descendant, souvent multicast, récupérable par snapshot ; l'order entry est une session point à point, authentifiée et séquencée, où chaque message a une conséquence financière. On ne traite pas leurs pannes avec le même mécanisme.
2. **Un ordre est un contrat identifié.** `ClOrdID` stable généré et persisté avant l'envoi, état local explicite, timeout = état inconnu. On interroge et on réconcilie, on ne réémet jamais à l'aveugle avec un nouvel identifiant.
3. **Le carnet se reconstruit par snapshot puis incréments.** Séquences, tampon pendant la récupération, détection de gaps et marquage « incomplet » : une décision sur un carnet faux est pire qu'une absence de décision.
4. **Le risque et le kill switch sont des actifs de sécurité indépendants.** Contrôles pré-trade déterministes sur la position projetée, refus en cas de doute, kill switch hors du processus de trading, laissant passer annulations et réconciliation.
5. **Les données ont un contrat versionné.** Tick avec `event_id`, unités entières, horodatages événement/réception explicites, schéma versionné, Parquet immutable et partitionné avec mesure, Kafka configuré et dédupliqué de bout en bout.
6. **La reproductibilité est une preuve.** Un VWAP exige une définition écrite (événements, fenêtre, timestamp, corrections) ; un rejeu exige un journal brut, des versions figées, un environnement isolé et des contrôles de cohérence.
7. **La latence se mesure en distribution et sans mélanger les horloges.** Tick-to-trade, tick-to-ack, round-trip et ingestion sont distincts ; charge ouverte, correction du coordinated omission, histogrammes, `n` et protocole publiés. On ne somme pas des percentiles.
8. **SLI, SLO et budget d'erreur transforment la mesure en décision.** Un SLO de 99 % sur 30 jours laisse environ 7 h 12 de marge ; la loi de Little et les tests par paliers dimensionnent files et marge, avec au moins 30 à 50 % de headroom.
9. **Déployer, c'est changer sous contrôle.** Artefact construit une fois et promu par digest, configuration versionnée et validée, secrets dans un coffre avec rotation, ombre puis canary borné, readiness métier, fenêtres gelées et rollback testé avec RTO/RPO.
10. **En incident, contenir puis prouver.** Chaque panne a détecteur, réponse bornée et décision humaine ; le split-brain se prévient par quorum et fencing. Un timeout est inconnu, un écart se réconcilie avec trace, une correction financière se valide par un humain, les preuves se conservent en ajout seul et le post-mortem produit des actions vérifiables.

Relisez ces dix points avant les TP et les ateliers : ils constituent la grille de lecture commune du panorama, des protocoles, du market data, de l'order entry, du stockage, de la latence, du déploiement, de la résilience, de la sécurité et du projet final.
