# Chapitre 0 — Les bases indispensables des marchés et de l'infrastructure de trading

> [Index](README.md) · [Module 1 →](02-module-1-panorama-trading.md)

## 📖 Leçon du jour

Objectif : acquérir le vocabulaire et les réflexes qui te permettront de lire la suite sans décrocher. Tu vas identifier les acteurs d'un marché, comprendre ce qu'est un carnet d'ordres, pourquoi le market data et les ordres circulent sur deux chemins séparés, comment un ordre vit et meurt, et dans quelles unités on parle de latence. Aucune connaissance financière n'est supposée : tout terme utile est défini ici.

**Durée** : ≈ 3 h en lecture active (lecture, schéma personnel, auto-évaluation). **Prérequis** : Linux et réseau TCP/IP de base. **TP** : aucun TP dédié ; le TP 1 (modèle de flux et budget de latence) t'attend au module 1.

---

## 🏠 L'analogie du prof : la place de marché et le carnet de commandes

Imagine une **halle vivrière** où l'on achète et vend des caisses de pommes. Chaque **venue** est une halle : les grandes halles publiques (bourses), les salles plus discrètes où l'on ne voit pas les étals (dark pools) et les comptoirs d'un grossiste (internalisateurs). Dans chaque halle, un **carnet de commandes** affiche deux colonnes : les acheteurs qui proposent un prix (le **bid**) et les vendeurs qui demandent un prix (l'**ask**). Le meilleur acheteur et le meilleur vendeur forment le **best bid / best ask** ; l'écart entre les deux, le **spread**, rémunère celui qui accepte de traiter immédiatement.

La **liquidité**, c'est le nombre de caisses que tu peux acheter sans faire monter le prix. Chaque **tick** est un événement consigné au registre : une caisse vendue, une commande ajoutée, une annulation, un changement de statut. Le **market maker** est le grossiste qui affiche en permanence un prix d'achat et un prix de vente pour gagner le spread. Le **HFT** est le coursier qui veut arriver le premier au comptoir. L'**asset manager** est le client qui doit acheter cent caisses et découpe sa commande pour ne pas faire bouger le cours. Le **broker** est le mandataire qui exécute pour un tiers, et l'**opérateur de marché** le gestionnaire de la halle, qui fixe les règles et publie les prix.

Deux canaux ne se ressemblent pas. Le **market data** est un haut-parleur : la halle annonce chaque événement à tous ses abonnés en même temps (multicast). Un **ordre**, lui, est une lettre recommandée remise au guichet : il circule sur une session dédiée, authentifiée et numérotée, entre toi et la halle. Chaque soir, tu compares ton cahier avec les confirmations de la halle : c'est la **réconciliation**. Si tu as oublié une caisse ou noté une annulation alors que la vente est passée, ton stock est faux.

> 💡 **Idée clé** : un ordre est un **contrat** ; la donnée de marché est **périssable**. Tout le reste du cours découle de ces deux phrases.

---

## 0.1 Le vocabulaire de base

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Venue | Lieu d'exécution : bourse, dark pool, broker, système interne | Chaque venue a ses règles, horaires, frais, protocoles et sa latence |
| Carnet d'ordres | Listes d'ordres d'achat et de vente triées par prix puis priorité | C'est l'état du marché à partir duquel on calcule le prix exécutable |
| Best bid / ask | Meilleur prix acheteur / meilleur prix vendeur | Un carnet incomplet ou en retard donne un faux prix |
| Spread | Écart entre best ask et best bid | Coût implicite de l'exécution immédiate, indicateur de liquidité |
| Liquidité | Capacité à exécuter une quantité sans trop déplacer le prix | Détermine la taille exécutable et le slippage attendu |
| Tick | Événement de marché horodaté : trade, mise à jour de carnet, statut | Unité de base du market data, du stockage et du rejeu |
| Ordre / exécution | Instruction d'achat ou de vente / confirmation totale ou partielle | Le cycle ordre → accusé → exécution → réconciliation doit être traçable |
| Slippage | Écart entre le prix attendu et le prix exécuté | Mesure le coût réel de la latence et de l'impact de marché |
| TCA / VWAP | Analyse des coûts de transaction / prix moyen pondéré par les volumes | Évalue la qualité d'exécution sans confondre performance et chance |
| Tick-to-trade | Temps entre la réception d'un tick et l'envoi de l'ordre | Chaîne critique qui relie données, décision, risque et order entry |
| Colocation | Serveurs placés près de la venue et de ses switches | Réduit la propagation ; impose coût, baie, énergie et exploitation |
| Conformité | Obligations légales et règles de marché (audit, conservation, reporting) | Une plateforme rapide mais non auditable est inutilisable en production |

Prenons un exemple : un carnet affiche bid 99,98 / ask 100,00, soit un spread de 0,02. Acheter au marché coûte donc immédiatement ces 0,02 par titre, avant même de parler de frais ou d'impact. Et si le carnet te montre 1 000 titres à l'achat mais que 800 ont déjà été exécutés dans un message que tu n'as pas encore traité, ton « prix exécutable » est faux.

---

## 0.2 Les acteurs et leurs contraintes

| Participant | Objectif | Horizon | Sensibilité latence | Contraintes dominantes |
|---|---|---|---|---|
| Market maker | Fournir la liquidité, capturer le spread | Intraday, secondes à minutes | Très forte | Inventaire, marge, obligations de cotation, sélection adverse |
| HFT / prop | Arbitrage, market making, signal court terme | Microsecondes à secondes | Extrême | Coût technique, limites de risque, conformité, accès |
| Hedge fund / asset manager | Alpha, exécution de flux | Minutes à jours | Moyenne | Impact, TCA, meilleure exécution, frais |
| Broker | Exécuter pour le client | Variable | Moyenne | Meilleure exécution, ségrégation, reporting |
| Trésorerie / corporate | Couverture, gestion de risque | Jours à mois | Faible | Contrepartie, comptabilité, conformité |
| Opérateur de marché | Organiser le marché, diffuser les données | Continu | Forte | Stabilité, équité, réglementation, capacité |

Retiens la conséquence : **un système conçu pour un seul profil est rarement extensible aux autres**. Le market maker a besoin de repricing et de latence, l'asset manager de preuves TCA, le broker d'audit trail et de ségrégation, l'opérateur de capacité et d'équité. Avant de choisir une architecture, demande-toi pour qui tu la construis.

---

## 0.3 Deux chemins séparés : market data et order entry

Le **market data** transporte des **snapshots** (photo complète du carnet à un instant donné) et des **incréments** (une mise à jour à appliquer à cette photo). Les messages sont souvent numérotés par séquence : si un numéro manque, tu as un **gap**, et tu dois le détecter puis récupérer par snapshot ou par rejeu. La **fraîcheur** compte autant que la validité : un prix vieux de 500 ms peut être inutilisable même s'il est techniquement correct.

Le **order entry** transporte les ordres, leurs accusés et leurs exécutions. Contrairement au market data, c'est un flux **point à point**, sur des sessions authentifiées et séquencées : chaque message est un engagement, pas une simple observation. Les deux chemins ont donc des **budgets de latence et des modes de panne séparés** : une perte de paquet multicast ne se soigne pas comme un timeout d'accusé d'ordre.

```mermaid
flowchart LR
    V["Venue : moteur d'appariement"] -->|"market data multicast"| MD["Réception et carnet local"]
    MD --> SIG["Signal"]
    SIG --> DEC["Décision et contrôles pré-trade"]
    DEC -->|"session point à point"| OE["Order entry FIX ou OUCH"]
    OE --> V
    V -->|"accusé et exécutions"| EX["Exécution confirmée"]
    EX --> POS["Position et état"]
    POS --> REC["Réconciliation"]
    REC --> STO["Stockage, audit, TCA"]
    style V fill:#eef8f8,stroke:#0e7c86
```

📐 **[Schéma : la chaîne de valeur du trading, du tick à la réconciliation](diagrams/chaine-valeur-trading.svg)**

> ⚠️ **Piège** : trois erreurs classiques de débutant. Confondre latence et débit ; comparer un tick-to-trade avec un round-trip ; utiliser un carnet qui vient de recevoir un gap de séquence. Un prix « valide » mais vieux de plusieurs centaines de millisecondes peut être plus dangereux qu'une absence de prix.

---

## 0.4 Les types d'ordres de base

Un ordre est une instruction d'achat ou de vente. Sa sémantique exacte dépend de la venue, mais quelques familles suffisent pour démarrer.

| Ordre | Sémantique | Piège à connaître |
|---|---|---|
| Market | Exécute au mieux disponible, sans limite de prix | Balayage du carnet, slippage extrême si la liquidité est mince ou en cas de gap ; à interdire ou encadrer en ouverture et en volatilité |
| Limit | Prix maximal à l'achat, minimal à la vente ; peut rester au carnet | Priorité prix puis temps ; un prix hors tick size ou hors bande est rejeté par la venue |
| Stop / stop-limit | Se déclenche sur un prix de référence (dernier trade, bid/ask) puis devient market ou limit | Gap : le seuil peut être traversé sans exécution au niveau espéré ; le stop-limit peut ne jamais s'exécuter en chute libre |
| Iceberg / réserves | Affiche une pointe et recharge à mesure des exécutions | La partie cachée perd souvent la priorité et peut être détectée par les autres participants |
| Pegged | Le prix suit une référence (bid, ask, midpoint) avec un décalage | Repricing en rafale et explosion du débit de messages : prévoir un throttle et une politique de déconnexion |
| Post-only | Refuse de devenir taker ; si le prix croise, rejet ou repricing selon la venue | Rejets massifs en marché rapide |
| IOC / FOK | Exécute ce qui est possible puis annule le reste / exige une exécution totale immédiate | Attention aux exécutions partielles et aux reliquats dans les stratégies |
| GTD / GTT / GTC | Durée de vie explicite | Un GTC peut survivre à la session puis être purgé par la venue : réconcilier chaque jour |

Seuls **market** et **limit** sont vraiment « de base » ; les autres sont des variantes que tu détailleras au module 1. Retiens dès maintenant que chaque type d'ordre déplace le risque : le market prend le risque de prix, le limit le risque de non-exécution, le stop le risque de gap, le post-only le risque de rejet.

---

## 0.5 Le cycle de vie simplifié d'un ordre

Un ordre traverse toujours les mêmes grandes étapes : **décision**, **contrôles pré-trade**, **envoi**, **accusé de réception**, **exécutions partielles**, **amendements** ou **annulation**, **rejet** ou **expiration**, puis **réconciliation**. Si on met des noms sur les états, cela donne : `Draft / Intent → PendingNew → New / Accepted → PartiallyFilled → Filled`, avec des branches `PendingCancel` et `PendingReplace`, des états terminaux `Canceled / Expired / Rejected`, et un état `Suspended / Halted` quand le marché ou l'instrument est suspendu.

Chaque transition doit être **traçable** : identifiant client, identifiant venue, horodatage, état, quantité, prix, motif de rejet. Un ordre sans identifiant stable est impossible à réconcilier après une reconnexion. Trois réflexes à garder en tête dès maintenant :

1. **Idempotence** : si tu es en `PendingNew` sans accusé, tu peux réémettre avec le **même** identifiant client (`ClOrdID`), jamais avec un nouveau numéro.
2. **Course annulation / exécution** : un `CancelRequest` peut arriver après un fill partiel ou total. C'est l'état réel de la venue qui gagne, jamais ton annulation locale optimiste.
3. **Remplacement** : un `Replace` peut être rejeté alors que l'ordre initial reste actif. Ne supprime jamais l'état initial avant l'accusé de remplacement, et persiste la correspondance `ClOrdID` interne ↔ `OrderID` venue **avant** l'envoi.

> 🏦 **En production** : la correspondance entre tes identifiants et ceux de la venue est écrite sur disque avant l'envoi. Si le processus crashe entre l'envoi et l'accusé, tu dois pouvoir relire cette table au redémarrage et interroger la venue, pas repartir de zéro.

---

## 0.6 Unités, latences et réconciliation

Les ingénieurs mesurent le temps en **millisecondes** (ms, 10⁻³ s), **microsecondes** (µs, 10⁻⁶ s) et **nanosecondes** (ns, 10⁻⁹ s). En trading, l'ordre de grandeur utile va de la milliseconde (synchronisation NTP, décision humaine) à la microseconde (chaîne tick-to-trade, propagation en colocation). Une **latence** est un temps de parcours ; un **débit** est un nombre d'événements par seconde. Les deux ne se déduisent pas l'un de l'autre : un flux peut être énorme et lent, ou minuscule et ultra-rapide.

La latence d'un système se décompose en étages : propagation réseau, ingestion, décodage, mise à jour du carnet, décision, contrôles de risque, sérialisation, envoi, attente de l'accusé, exécution. Trois métriques à ne jamais confondre :

- le **tick-to-trade** mesure le temps entre la **réception d'un tick** et l'**envoi de l'ordre** ; il n'inclut ni la latence de l'exchange ni l'exécution ;
- le **round-trip** inclut l'aller-retour vers la venue (réseau aller, appariement, retour de l'accusé) ;
- le **tick-to-fill** ajoute l'exécution.

Exemple de budget de latence tiré du cours : 100 µs de réseau, 20 µs d'ingestion, 10 µs de décodage, 15 µs de carnet, 20 µs de décision, 10 µs de risque, 15 µs de sortie et 10 µs de marge, soit **200 µs**. C'est un contrat entre composants, pas une promesse commerciale : il faut le mesurer au p99, avec une horloge commune.

| Grandeur | Ordre de grandeur | À retenir |
|---|---|---|
| Budget tick-to-trade illustratif | 200 µs | Décomposition par étage, cible au p99 avec marge |
| Propagation en colocation | Quelques µs | Le gain n'existe que si tout le budget est mesuré ; un maillon lent annule les autres |
| Précision NTP | Milliseconde à dizaines de ms | Insuffisant pour comparer des timestamps de venues à la µs |
| Précision PTP (IEEE 1588) | Sous-la-µs en colocation | Grandmaster dédié, switches boundary/transparent ; surveiller offset, skew, fréquence et sauts d'horloge |
| Fraîcheur d'un prix | 500 ms peut être inutilisable | Techniquement valide ne veut pas dire utilisable |

La **colocation** (serveurs près de la venue et de ses switches) réduit la propagation à quelques microsecondes, au prix du coût, de l'espace, du refroidissement et de la sécurité physique. Le **cloud** apporte l'élasticité mais ajoute virtualisation et variabilité ; les architectures **hybrides** sont courantes : recherche et backtest dans le cloud, exécution colocalisée ou en bare metal.

Reste le **principe de réconciliation** : comparer en continu ton état interne (ordres, exécutions, positions) à l'état réel de la venue, notamment après chaque reconnexion et à chaque fin de journée. Les journaux d'audit correspondants doivent être horodatés, attribuables et conservés : la **conformité se prouve**. De même, le **TCA** (analyse des coûts de transaction) et le **VWAP** (prix moyen pondéré par les volumes) servent à mesurer la qualité d'exécution : spread payé, slippage, impact, frais et coût d'opportunité. Tu les approfondiras au module 1.

> 🛠️ **À faire dès maintenant** : dessine de mémoire la chaîne venue → carnet → décision → risque → ordre → exécution → réconciliation, et place sur chaque flèche la métrique correspondante (tick-to-trade, round-trip, tick-to-fill).

---

## 🧠 Vérifie ta compréhension

1. Définis en une phrase venue, carnet d'ordres, spread et liquidité.

<details><summary>Voir la réponse</summary>

La venue est le lieu où un ordre peut être exécuté (bourse, dark pool, broker, système interne). Le carnet d'ordres est la liste des intentions d'achat et de vente triées par prix puis priorité. Le spread est l'écart entre le meilleur prix vendeur et le meilleur prix acheteur. La liquidité est la capacité à exécuter une quantité sans trop déplacer le prix.

</details>

2. Pourquoi le market data et les ordres ne suivent-ils pas le même modèle de transport ?

<details><summary>Voir la réponse</summary>

Le market data est un flux de diffusion : souvent multicast, un émetteur pour de nombreux abonnés, où l'on peut perdre un message et devoir récupérer par snapshot ou rejeu. L'order entry est un flux point à point, sur des sessions authentifiées et séquencées, où chaque message est un engagement. Les deux ont donc des budgets de latence, des modes de panne et des mécanismes de reprise distincts.

</details>

3. Qu'est-ce qu'un gap de séquence, et pourquoi un prix vieux de 500 ms est-il dangereux ?

<details><summary>Voir la réponse</summary>

Un gap de séquence est un numéro manquant dans la suite des messages numérotés d'un flux : tu ne peux plus affirmer que ton carnet est complet. Un prix vieux de 500 ms peut être techniquement valide mais ne plus refléter le marché : l'utiliser pour décider revient à trader sur une photo périmée, ce qui peut être plus dangereux qu'une absence de prix.

</details>

4. Quelle est la différence entre tick-to-trade, round-trip et tick-to-fill ? Que manque-t-il pour mesurer la latence perçue par le trader ?

<details><summary>Voir la réponse</summary>

Le tick-to-trade va de la réception du tick à l'envoi de l'ordre ; le round-trip y ajoute l'aller-retour vers la venue (propagation, appariement, retour de l'accusé) ; le tick-to-fill ajoute l'exécution. Pour la latence perçue par le trader, il manque la décision humaine ou amont, la file d'attente de la passerelle et la confirmation dans l'interface.

</details>

5. Un `CancelRequest` est envoyé, puis un fill total arrive. Quel état retiens-tu, et pourquoi ?

<details><summary>Voir la réponse</summary>

C'est le fill qui gagne : l'état réel de la venue est `Filled`. Ton annulation locale n'était qu'une intention optimiste ; l'écraser ferait croire que la position est plate alors que tu as été exécuté. Il faut accepter l'état de la venue, mettre à jour la position et tracer la course.

</details>

6. NTP suffit-il pour horodater une chaîne tick-to-trade ? Que faut-il à la place, et que doit-on surveiller ?

<details><summary>Voir la réponse</summary>

Non : NTP offre une précision de l'ordre de la milliseconde à la dizaine de millisecondes, insuffisante pour comparer des timestamps de venues à la microseconde. En colocation, on utilise PTP (IEEE 1588) avec un grandmaster dédié et des switches boundary ou transparent, ce qui atteint la submicroseconde. On surveille l'offset, le skew, la fréquence et les sauts d'horloge, et on documente la source et l'incertitude.

</details>

7. Un market maker et un asset manager ont-ils les mêmes contraintes ? Donne deux conséquences pour l'architecture.

<details><summary>Voir la réponse</summary>

Non. Le market maker vise le spread avec un horizon de secondes à minutes et une sensibilité très forte à la latence, sous contraintes d'inventaire, de marge, d'obligations de cotation et de sélection adverse. L'asset manager vise l'alpha ou l'exécution d'un flux sur des minutes à jours, avec une sensibilité moyenne, sous contraintes d'impact, de TCA, de meilleure exécution et de frais. Le premier impose de la latence et du repricing ; le second impose des preuves d'exécution et de l'analyse de coûts.

</details>

---

## ✅ Synthèse

- Un **ordre est un contrat** : identifiant stable, état, horodatage, trace ; la donnée de marché est **périssable** : fraîcheur et séquence font partie de la donnée.
- Le **carnet d'ordres** est l'état du marché ; best bid/ask, spread et liquidité déterminent le prix exécutable et le slippage attendu.
- Les acteurs (market maker, HFT, hedge fund/asset manager, broker, corporate, opérateur) n'ont ni le même horizon ni la même sensibilité à la latence : une architecture se conçoit pour un profil.
- **Market data** (souvent multicast, snapshots + incréments, gaps à récupérer) et **order entry** (sessions point à point authentifiées et séquencées) sont deux chemins séparés, avec des budgets et des pannes distincts.
- Un **gap de séquence** est un incident de données ; un prix vieux de 500 ms peut être inutilisable.
- Types d'ordres de base : **market** (risque de prix), **limit** (risque de non-exécution), puis stop, iceberg, pegged, post-only, IOC/FOK, GTD/GTC avec leurs pièges propres.
- Cycle de vie : `Draft → PendingNew → New → PartiallyFilled → Filled`, avec annulation, remplacement, rejet, expiration ; le **fill gagne toujours** la course contre l'annulation, et un `Replace` rejeté laisse l'ordre initial actif.
- **Tick-to-trade** (réception du tick → envoi de l'ordre), **round-trip** (aller-retour vers la venue) et **tick-to-fill** sont trois métriques différentes ; budget illustratif : 200 µs dont 10 µs de marge.
- **NTP** (ms à dizaines de ms) ne suffit pas pour la µs : **PTP** (IEEE 1588) atteint la submicroseconde en colocation ; surveiller offset, skew, fréquence et sauts.
- La **réconciliation** compare en continu l'état interne à celui de la venue ; la **conformité** exige des journaux horodatés, attribuables, immuables et conservés.

---

> [Index](README.md) · [Module 1 →](02-module-1-panorama-trading.md)
