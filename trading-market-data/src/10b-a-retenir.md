# À retenir — Trading & Market Data Infrastructure

Cette fiche synthétise les contrats, flux et réflexes d'exploitation d'une plateforme de trading et de market data. Elle sert à réviser avant un entretien ou à cadrer un incident, sans remplacer les TP : les exemples sont pédagogiques. Utilisez-la pour retrouver les identifiants, les contrôles et les pièges coûteux.

## Les notions expliquées simplement

### 1. Ordre, identifiants et cycle de vie
Un ordre est un contrat : chaque intention reçoit un `ClOrdID` (Client Order ID, identifiant client stable), la venue attribue un `OrderID` et chaque exécution un `ExecID`, tous persistés avant l'envoi. Son cycle de vie va de l'intention à l'accusé (ACK, acknowledgement), à l'exécution partielle, à l'annulation ou au rejet, comme un bon de commande numéroté dont on garde la trace même si le serveur ne répond pas. Pourquoi ça compte : changer d'identifiant après un timeout crée un doublon ou une position fantôme ; un ordre n'est jamais acquis avant l'accusé.

### 2. Market data : snapshot, incréments et fraîcheur
Un flux de market data combine un snapshot (état complet du carnet à une séquence donnée) et des incréments séquentiels décrivant chaque modification. Si un numéro de séquence saute (gap), le carnet devient incomplet ou croisé (meilleur achat ≥ meilleure vente), comme un album photos complet auquel manque une retouche numérotée. Pourquoi ça compte : un prix valide mais vieux ou incomplet vaut moins qu'une absence de prix ; on gèle la décision, on demande un snapshot et on reprend après le gap.

### 3. FIX : session avant format
FIX (Financial Information eXchange) est un protocole texte à tags, avec en-tête, corps, longueur `BodyLength`, checksum et numéro de séquence `MsgSeqNum`. C'est aussi une session à états : Logon (connexion), Heartbeat (santé), TestRequest, ResendRequest (renvoi des messages manquants) et `PossDupFlag` (doublon possible), comme un recommandé numéroté avec accusé de réception plutôt qu'un SMS. Pourquoi ça compte : parser avec `split('|')` sans contrôles casse la session, et rejouer sans déduplication persistante peut compter une exécution deux fois.

### 4. Protocoles binaires : SBE, ITCH et OUCH
SBE (Simple Binary Encoding), ITCH et OUCH encodent les messages en binaire compact, avec offsets fixes, endianness (ordre des octets) précise et schéma versionné ; ITCH diffuse le market data et OUCH porte les ordres. Un décalage d'un octet ne plante pas : il produit un prix ou une quantité plausibles mais faux, comme lire un formulaire quadrillé avec une case de décalage. Pourquoi ça compte : un schéma mal versionné ou un offset faux fausse les décisions sans erreur visible ; on valide version et champs à la réception.

### 5. Passerelle d'ordres idempotente
Une passerelle d'ordres est idempotente quand renvoyer la même intention ne crée pas un second ordre : `ClOrdID` stable, journal d'intention WAL (Write-Ahead Log, journal d'écriture anticipée) et cache persistant `ClOrdID -> état` le garantissent. Les contrôles pré-trade (avant envoi) sont déterministes et le système échoue fermé (fail-closed : refuse en cas de doute), comme un guichet qui reconnaît votre numéro de dossier au lieu d'en ouvrir un nouveau. Pourquoi ça compte : en timeout, réémettre avec un nouveau `ClOrdID` double l'exposition ; on interroge la venue ou on réconcilie avant toute reprise.

### 6. Risque pré-trade et kill switch
Avant l'envoi, le risque vérifie quantité, notionnel (valeur de l'ordre), prix, débit, instrument, session, position projetée (position actuelle plus ordres ouverts) et prix aberrants, dans un ordre connu, avec rejet journalisé. Le kill switch est un arrêt d'urgence qui bloque les nouveaux ordres et doit être indépendant du composant de trading, comme un disjoncteur général séparé de la machine qu'il protège. Pourquoi ça compte : contrôler la position courante seule laisse passer une limite avant exécution, et un kill switch dans le processus fautif peut tomber avec lui.

### 7. Stockage de ticks rejouable
Un tick est un événement de marché horodaté ; pour le rejouer à l'identique, on stocke un schéma versionné, des unités explicites, des prix entiers en ticks (unités minimales de cotation), un `event_id`, une séquence et deux temps (événement et ingestion). Le format Parquet est immuable une fois écrit, donc on crée une nouvelle version plutôt que de modifier un fichier en place, comme un carnet de bord numéroté. Pourquoi ça compte : des flottants ou une séquence oubliée rendent rejeu et sommation inexacts, donc les backtests et post-mortems faux.

### 8. Segments de latence et horloges
La latence se découpe en segments définis : le tick-to-trade s'arrête à l'envoi de l'ordre, le tick-to-ack ajoute le réseau et la venue, et le round-trip mesure l'aller-retour. On les exprime en percentiles (p99 = délai respecté par 99 % des mesures) sur des horloges d'un même domaine et en charge ouverte, comme chronométrer chaque étape d'un relais plutôt que le seul vainqueur. Pourquoi ça compte : soustraire des horloges différentes, moyenner des percentiles ou mesurer en charge fermée produit un chiffre ininterprétable et un p99 flatteur.

### 9. Incident et réconciliation
Face à un ordre inconnu, on gèle les envois, on interroge la venue et on réconcilie ordres, exécutions et positions avec des preuves horodatées ; on ne réémet jamais à l'aveugle. C'est un commissaire de course qui vérifie les temps officiels avant de valider un classement, au lieu de relancer la course. Pourquoi ça compte : redémarrer et renvoyer les ordres en attente crée des doublons et des positions divergentes, et effacer les logs détruit la preuve nécessaire au post-mortem.

### 10. Exploitation et sécurité
Le déploiement fait partie du produit : configuration versionnée, secrets dans un coffre, mTLS (TLS mutuel, authentification des deux côtés), moindre privilège, canary/shadow (déploiement partiel ou en parallèle), rollback testé et runbook (procédure d'exploitation) réduisent le risque. C'est un avion dont chaque modification est validée sur un pilote réduit avant le vol commercial. Pourquoi ça compte : une modification manuelle en production, un secret exposé ou un flux market data autorisé à envoyer des ordres peuvent contourner toutes les protections applicatives ; un go-live sans rollback prouvé n'est pas un go-live.

## L'essentiel en 10 idées

1. **Un ordre est un contrat et un cycle de vie.** Chaque intention a un `ClOrdID` stable, un état local explicite et des identifiants venue (`OrderID`, `ExecID`) persistés avant l'envoi. Le piège est de croire un ordre « accepté » dès l'envoi ou de changer d'identifiant après un timeout, créant doublon ou position fantôme.

2. **La donnée de marché est périssable.** Un flux combine un snapshot et des incréments séquencés ; un prix valide mais vieux ou incomplet est plus dangereux qu'une absence de prix. Le piège est d'appliquer un incrément après un gap ou de décider sur un carnet croisé ou incomplet.

3. **FIX est une session avant d'être un format.** En-tête, corps, `BodyLength`, checksum, `MsgSeqNum`, Logon, Heartbeat, TestRequest et ResendRequest forment un protocole d'état. Le piège est de parser avec `split('|')` sans contrôles, ou de rejouer sans `PossDupFlag` ni déduplication persistante.

4. **Les protocoles binaires échangent lisibilité contre vitesse et schéma.** SBE, ITCH et OUCH sont compacts mais sensibles à l'endianness, aux offsets et à la version de schéma. Un décalage d'un octet ne plante pas : il produit un prix ou une quantité plausibles mais faux, et ITCH (market data) ne se confond pas avec OUCH (ordres).

5. **Une passerelle d'ordres doit être idempotente.** Journal d'intention ou WAL, cache persistant `ClOrdID -> état`, contrôles pré-trade déterministes et fail-closed protègent contre les retries. Le piège est de renvoyer un ordre en timeout avec un nouveau `ClOrdID` ou de mettre à jour la position avant l'accusé.

6. **Le risque est un chemin appliqué avant l'envoi.** Quantité, notionnel, prix, débit, instrument, session, position projetée et prix aberrants s'exécutent dans un ordre connu, avec rejet journalisé. Le piège est de vérifier « après pour voir », de lire une position non réconciliée ou d'avoir un kill switch dépendant du composant défaillant.

7. **Le stockage de ticks doit être rejouable.** Un schéma versionné, des unités explicites, des prix entiers, un `event_id`, une séquence et deux temps (événement et ingestion) rendent le rejeu déterministe. Le piège est de stocker des flottants, d'oublier timezone ou séquence, ou de modifier un Parquet en place.

8. **La latence est un ensemble de segments définis, pas un chiffre unique.** Tick-to-trade s'arrête à l'envoi de l'ordre ; tick-to-ack ajoute le réseau et la venue ; round-trip mesure l'aller-retour. Le piège est de soustraire des horloges de domaines différents, de moyenner des percentiles ou de mesurer en charge fermée.

9. **Un incident se contient puis se prouve.** Un ordre inconnu ne se réémet jamais à l'aveugle ; on gèle les envois, on interroge la venue et on réconcilie ordres, exécutions et positions avec preuves horodatées. Le piège est de redémarrer et renvoyer les ordres en attente, d'écraser les logs ou de corriger une position sans trace.

10. **Déploiement, sécurité et exploitation font partie du produit.** Configuration versionnée, secrets dans un coffre, mTLS, moindre privilège, canary/shadow, rollback testé et runbook réduisent le risque de changement. Le piège est la modification manuelle en production, un secret exposé, un flux market data autorisé à envoyer des ordres, ou un go-live sans rollback prouvé.

## Le modèle mental en une page

```text
venue --market data (multicast/TCP)--> collecteur -> normalisation -> carnet
                                                        |
                                                  fraîcheur, gaps, séquence
                                                        v
                                                   décision / signal
                                                        v
intention --ClOrdID--> contrôles pré-trade -> WAL/outbox -> passerelle FIX/OUCH
                                                        |
                                                        v
                                                    venue / matching
                                                        |
                        ACK / exécution / rejet <--------+
                                                        v
                            position, PnL, réconciliation, audit, stockage ticks
                                    |
                                    +--> rejeu déterministe, preuves, post-mortem

contrats partagés : identifiants, séquences, unités, domaine d'horloge, version de schéma
```

Le chemin market data et le chemin order entry ont des transports, des budgets de latence et des modes de panne séparés. Ce qui les relie est un contrat de données et d'identifiants explicite : un carnet incomplet doit geler la décision, et un ordre dont l'état est inconnu doit déclencher une réconciliation, pas une réémission.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Session FIX suspecte | `journalctl -u trading-gateway --since '10 minutes ago'`, logs session | séquences `34`, Logon, Logout, heartbeats, rejets | confondre heartbeat et santé métier |
| Valider un message FIX | parseur + contrôle `9`, `10`, dictionnaire | longueur, checksum, tags obligatoires, types | parser avec un simple split sans contrôles |
| Gap de market data | compteurs de séquence par flux, profondeur carnet | saut, doublon, carnet croisé, fraîcheur | continuer à décider sur un carnet incomplet |
| Ordre sans accusé | interroger la venue par `ClOrdID`, logs et WAL | `OrderID`, `ExecID`, statut, position projetée | réémettre avec un nouveau `ClOrdID` |
| Réconcilier en fin de session | comparer ensembles d'ID, quantités, prix, positions | écarts par ordre, pas seulement les totaux | corriger une position sans justification tracée |
| Vérifier le kill switch | test isolé hors production, mesure du délai | blocage des nouveaux ordres, annulations autorisées | kill switch dans le même processus que le trading |
| Contrôler les ticks stockés | `pq.read_schema`, comptages, filtres de séquence | version, unités, doublons, timezone | fichier modifié sur place ou prix flottants |
| Mesurer la latence | histogrammes par étage, logs horodatés | p50/p99/p999, `n`, domaine d'horloge | comparer deux domaines sans conversion |
| Vérifier l'horloge | `chronyc tracking`, `ptp4l -m`, `pmc` | offset, dérive, holdover, source | horloge non bornée sur un SLO serré |
| Auditer la sécurité | identités, certificats, coffre, `ss -lntp`, logs | privilèges, secrets, flux autorisés | même compte pour toutes les stratégies |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Renvoyer un ordre en timeout avec un nouveau `ClOrdID` | double ordre, exposition non maîtrisée | `ClOrdID` stable, journal durable, requête d'état, réconciliation |
| Appliquer des incréments après un gap | carnet faux, décisions sur prix inexistant | geler la décision, demander un snapshot, rejouer `S_snap+1` |
| Position locale optimiste avant accusé | position fausse, risque contourné | machine d'état explicite, état « inconnu » réconcilié |
| Ignorer `PossDupFlag` ou rejouer sans déduplication | exécution comptée deux fois | cache persistant par `ClOrdID`/`ExecID`, test des rejeux |
| Stocker prix en flottants et sans séquence | rejeu et sommation inexacts, doublons | entiers en ticks, `event_id`, `sequence`, schéma versionné |
| Mesurer en charge fermée ou mélanger les horloges | p99 flatteur, latence non interprétable | charge ouverte, émission planifiée, domaine documenté |
| Redémarrer et renvoyer les ordres en attente | duplication et position divergence | passer en lecture seule, réconcilier avant de reprendre |

## Ce qu'il faut savoir expliquer à l'oral

**Pourquoi un `ClOrdID` stable rend-il l'envoi idempotent ?** Parce qu'il identifie l'intention et non la tentative : un retry est reconnu comme le même ordre ou renvoyé vers l'état existant. Cache et journal doivent être persistants, sinon un crash réintroduit le doublon.

**Comment traite-t-on un accusé perdu ?** On considère l'ordre comme étant dans un état inconnu, pas comme échoué. On interroge la venue ou on réconcilie avant toute réémission, sans changer le `ClOrdID`.

**Pourquoi séparer snapshot et incréments ?** Le snapshot donne un état complet à une séquence donnée, les incréments suivent les changements. Il faut bufferiser pendant la récupération, écarter ceux déjà inclus et appliquer strictement la suite sans trou.

**Quelle différence entre FIX, SBE, ITCH et OUCH ?** FIX est un protocole texte de session d'ordres ; SBE est un encodage binaire à schéma versionné ; ITCH diffuse le market data et OUCH porte les ordres. Identifiants et contrats ne sont pas interchangeables.

**Pourquoi la position projetée et non la position courante ?** Parce que les ordres ouverts et le nouvel ordre peuvent déjà créer une exposition. Contrôler la position seule laisse passer une limite dépassée avant l'exécution.

**Qu'est-ce que le coordinated omission et comment l'évite-t-on ?** C'est l'omission des événements qui auraient dû être émis pendant une pause, ce qui supprime les pires latences. On le corrige par charge ouverte, instants d'émission planifiés et histogrammes.

**Pourquoi un ordre inconnu ne doit-il jamais être réémis à l'aveugle ?** Parce que la venue a peut-être déjà accepté ou exécuté l'ordre malgré le timeout. Une réémission créerait un doublon et une position divergente ; il faut d'abord établir la vérité.

## Mini-scénario

Pendant une rafale de volatilité, une passerelle d'ordres ne reçoit pas l'accusé d'un ordre après un timeout, puis la session FIX se reconnecte.

1. **Détecter et contenir** : l'ordre passe en état inconnu, les nouveaux envois de la stratégie sont suspendus et le kill switch est armé si l'exposition n'est pas bornée. Annulations et réconciliation restent autorisées.
2. **Préserver la preuve** : figer journaux, WAL, messages bruts, configuration et horodatage avant toute manipulation. On note le `ClOrdID`, la session et la séquence attendue.
3. **Reconstituer l'état** : authentifier la session, vérifier séquences et messages manquants, puis interroger la venue sur l'ordre par `ClOrdID` et `OrderID`.
4. **Réconcilier** : comparer ordres locaux, ordres de la venue, exécutions et positions ; chaque écart est qualifié avec propriétaire et trace. On ne réémet pas l'ordre inconnu.
5. **Décider** : si l'ordre est accepté ou exécuté, mettre à jour état et position ; s'il est absent, annuler proprement ou laisser expirer selon la politique, avec validation.
6. **Reprendre et prévenir** : rouvrir les envois avec limites réduites et surveillance rapprochée, puis corriger la cause (idempotence, cache persistant) et mettre à jour le runbook.

## Si vous ne retenez que cinq choses

Un ordre est un contrat identifié et idempotent : sans `ClOrdID` stable ni journal durable, un timeout devient un doublon. Le market data exige séquence continue et fraîcheur vérifiée ; un carnet incomplet gèle la décision. Le risque s'applique avant l'envoi, sur la position projetée, avec un kill switch indépendant. La latence n'a de sens qu'entre horloges d'un domaine connu, en charge ouverte. Un incident se règle par contenance, réconciliation et preuves, jamais par réémission.
