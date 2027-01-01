# Module 1 — Panorama du trading et de l'infrastructure

> [← Chapitre 0](01-preliminaires.md) · [Index](README.md) · [Module 2 →](03-module-2-fix-sbe-itch.md)

## 📖 Leçon du jour

Objectif : situer les acteurs, les venues et les flux d'un système de trading, décrire le cycle de vie d'un ordre et les données de marché associées, puis construire un modèle de capacité et un budget de latence pour une plateforme. À la fin, tu sais estimer débit, bande passante, stockage et marge de latence, et tu as réalisé le TP 1.

**Durée** : 4 h. **Prérequis** : Linux, réseau, notions de marchés. **TP associé** : TP 1 (modèle de flux et budget).

---

## 🏭 L'analogie du prof : la gare multimodale

Imagine une **gare** avec plusieurs quais : chaque **venue** est un quai avec ses horaires, ses règles, ses tarifs et sa propre distance depuis ton bureau. Sur chaque quai, un **tableau d'affichage** annonce les départs et les arrivées à tous les voyageurs en même temps : c'est le **market data**, un flux multicast où l'on ne voit pas si un panneau a raté une ligne. Un **billet**, en revanche, est nominatif : tu le remets à un guichet précis, qui te délivre un reçu numéroté, et tu peux suivre sa validation : c'est l'**order entry**, une session point à point.

Le **carnet d'ordres** est le registre des billets en attente, triés par prix puis par heure d'arrivée. Le **spread** est la différence entre ce qu'un voyageur exige et ce qu'un autre offre. Le **aiguilleur** (routage intelligent) choisit le quai selon le prix, la place disponible et les frais. Les **contrôleurs** (risk) vérifient ton billet avant que tu ne montes. Le **chef de gare** (opérateur de marché) fait respecter les règles et peut suspendre les départs. Et chaque soir, tu compares ton carnet de billets à celui du guichet : c'est la **réconciliation**. Un **retard** se mesure à chaque étape du trajet, et un train à l'heure à l'aller ne dit rien du temps de retour.

---

## 1.1 Microstructure : carnet, liquidité, sélection adverse

Le **carnet d'ordres limite** (*limit order book*, LOB) est la structure centrale des marchés électroniques en continu. Il agrège les intentions d'achat et de vente par prix, et le moteur d'appariement applique une règle de priorité : le prix, puis le temps, parfois la taille ou la contrepartie. Le **spread** bid-ask rémunère la fourniture de liquidité et l'inventaire du market maker ; la **profondeur** visible à chaque niveau indique la capacité à absorber un flux. Un carnet n'est jamais une photo statique : chaque annulation, exécution ou insertion modifie l'équilibre. Le prix affiché est un consensus local, pas une vérité économique.

La distinction entre **liquidité visible et cachée** est structurante : icebergs, pegged et dark pools exécutent sans afficher toute leur taille. La **sélection adverse** frappe le fournisseur de liquidité exécuté quand le prix bouge contre lui : d'où un spread plus large et des tailles réduites en cas de volatilité ou d'incertitude. Le **flux informé** ne se lit pas dans FIX ; on l'infère par les corrélations entre trades, carnet et mouvements ultérieurs.

La **fragmentation** répartit la liquidité entre bourses, MTF, dark pools et internalisateurs. Le **routage intelligent** (SOR) choisit la venue selon prix, taille, frais, probabilité de fill et latence. Un ordre routé n'est pas atomique : une exécution multi-venues peut laisser une position partiellement couverte (**risque de legging**). Le prix consolidé (NBBO ou équivalent) est une construction, jamais une garantie d'exécution simultanée.

Les **enchères** (ouverture, clôture, suspension) accumulent les ordres puis calculent un prix d'équilibre qui maximise le volume exécutable, avec allocation par priorité et pro rata. Les **halts** et **LULD** imposent bandes de prix et pauses ; le carnet peut être gelé ou rouvert par enchère. Le **statut de session** est donc une donnée de premier ordre : une plateforme qui l'ignore enverra des ordres dans le vide.

---

## 1.2 Venues, modèles d'exécution et données de référence

| Type de venue | Visibilité | Priorité / appariement | Latence typique | Usage principal | Risques spécifiques |
|---|---|---|---|---|---|
| Bourse électronique lit | Carnet visible | Prix-temps | Faible à très faible | Découverte de prix, exécution | Fragmentation, latence, frais |
| Dark pool / MTF dark | Carnet caché | Prix-temps, midpoint | Faible | Réduction d'impact | Liquidité incertaine, contrôle de contrepartie |
| Internaliste / SI | Flux client | Contrepartie maison | Faible | Exécution retail, flux non informé | Conflit d'intérêt, qualité de prix |
| ECN / ATS | Carnet visible ou semi | Variable | Faible | Collecte de liquidité | Réglementation locale, règles d'accès |
| RFQ / plateforme de demande | Cotation sur demande | Négociation | Moyenne | Produits OTC, tailles importantes | Latence de réponse, fuite d'information |
| Enchère périodique | Carnet pré-enchère | Prix d'équilibre, pro rata | Non critique | Ouverture/clôture, marchés peu liquides | Complexité de l'allocation, horaires |
| Marché de détail / dark pool régulé | Flux agrégé | Meilleure exécution | Faible | Exécution client | Meilleure exécution, transparence |

Choisir une venue combine **frais** (maker/taker, rebates, données, connectivité), **latence**, **profondeur**, **taux de fill**, **conformité** et **risque de contrepartie**. Modélise le coût total par exécution, pas seulement le spread affiché : un post-only qui devient taker ou un ordre caché peut coûter plus cher qu'il n'y paraît.

Les **données de référence** décrivent l'instrument : identité (ISIN, CUSIP, SEDOL, FIGI, ticker local, MIC), classe d'actif, devise, place de cotation, tick size, lot size, horaires et calendriers, bandes de prix, frais, corporate actions et mappings entre identifiants. Le **symbologue** est un point de défaillance fréquent : un ticker peut être réutilisé, un ISIN couvrir plusieurs lignes, un MIC désigner une plateforme ou un segment. Il faut une **golden source** et un rapprochement avec les référentiels des venues. Calendriers et **corporate actions** (split, dividende, fusion) doivent être **versionnés** avec une date d'effet pour rendre les calculs historiques reproductibles.

---

## 1.3 Types d'ordres avancés et pièges

| Ordre | Comportement | Piège |
|---|---|---|
| Market | Exécute au mieux disponible, sans limite de prix | Balayage du carnet, slippage extrême si liquidité mince ou gap ; à interdire ou encadrer en ouverture et en volatilité |
| Limit | Prix maximal à l'achat, minimal à la vente ; peut rester au carnet | Priorité prix puis temps ; prix hors tick size ou hors bande rejeté |
| Stop / stop-limit | Se déclenche sur un prix de référence (dernier trade, bid/ask) puis devient market ou limit | Gap : seuil traversé sans exécution au niveau espéré ; le stop-limit peut ne jamais s'exécuter en chute libre |
| Iceberg / réserves | Affiche une pointe et recharge à mesure des exécutions | La partie cachée perd souvent la priorité et peut être détectée ; la taille de la pointe arbitre discrétion et risque d'exécution |
| Pegged | Prix suit une référence (bid, ask, midpoint) avec un décalage | Repricing en rafale et explosion du débit de messages ; prévoir throttle et politique de déconnexion |
| Post-only | Refuse de devenir taker ; si le prix croise, rejet ou repricing selon la venue | Rejets massifs en marché rapide |
| IOC / FOK | Exécute ce qui est possible puis annule le reste / exige une exécution totale immédiate | Gérer les partiels et les reliquats dans les stratégies |
| GTD / GTT / GTC | Durée de vie explicite | Un GTC peut survivre à la session puis être purgé par la venue ; réconcilier après chaque journée |
| Conditionnels et paniers | Dépendent d'un événement ou d'un lot | Sémantique propriétaire : tester venue par venue |

---

## 1.4 Participants et cycle de vie détaillé d'un ordre

| Participant | Objectif | Horizon | Sensibilité latence | Contraintes dominantes |
|---|---|---|---|---|
| Market maker | Fournir la liquidité, capturer le spread | Intraday, secondes à minutes | Très forte | Inventaire, marge, obligations de cotation, sélection adverse |
| HFT / prop | Arbitrage, market making, signal court terme | Microsecondes à secondes | Extrême | Coût technique, risk limits, conformité, accès |
| Hedge fund / asset manager | Alpha, exécution de flux | Minutes à jours | Moyenne | Impact, TCA, meilleure exécution, frais |
| Broker | Exécuter pour le client | Variable | Moyenne | Meilleure exécution, ségrégation, reporting |
| Trésorerie / corporate | Couverture, gestion de risque | Jours à mois | Faible | Contrepartie, comptabilité, conformité |
| Opérateur de marché | Organiser le marché, diffuser les données | Continu | Forte | Stabilité, équité, réglementation, capacité |

Côté ordre, les états à connaître :

| État | Signification | Entrée | Sortie | Contrôle |
|---|---|---|---|---|
| Draft / Intent | Intention interne, pas encore envoyée | Décision, pré-trade | Envoi ou abandon | Identifiant interne stable |
| PendingNew | Envoyé, accusé non reçu | Envoi FIX/OUCH | Ack, Reject, timeout | Retry idempotent avec même `ClOrdID` |
| New / Accepted | Accepté par la venue | ExecutionReport(New) | Fill, Cancel, Replace, Expire | Conserver l'`OrderID` venue |
| PartiallyFilled | Exécution partielle | ExecutionReport(Partial) | Fill total, Cancel, Replace | Cumul exécuté et reste |
| Filled | Quantité totale exécutée | Dernier fill | Aucun | Position et PnL mis à jour |
| PendingCancel | Annulation envoyée | CancelRequest | Canceled, Reject, Fill | Course entre fill et cancel |
| PendingReplace | Amendement envoyé | ReplaceRequest | Replaced, Reject | Vérifier que l'`OrderID` ne change pas |
| Canceled / Expired / Rejected | État terminal | Cancel, Expire, Reject | Aucun | Motif et horodatage obligatoires |
| Suspended / Halted | Marché ou instrument suspendu | Statut de session, halt | Reprise ou expiration | Ne pas envoyer d'ordre tant que suspendu |

```mermaid
stateDiagram-v2
    [*] --> Draft
    Draft --> PendingNew: envoi
    PendingNew --> New: Ack
    PendingNew --> Rejected: Reject ou timeout
    New --> PartiallyFilled: fill partiel
    New --> PendingCancel: CancelRequest
    New --> PendingReplace: ReplaceRequest
    New --> Expired: expiration
    New --> Filled: fill total
    PartiallyFilled --> Filled: dernier fill
    PartiallyFilled --> PendingCancel: CancelRequest
    PartiallyFilled --> PendingReplace: ReplaceRequest
    PendingCancel --> Canceled: CancelAck
    PendingCancel --> Filled: le fill gagne la course
    PendingReplace --> New: Replaced ou Reject
    Filled --> [*]
    Canceled --> [*]
    Rejected --> [*]
    Expired --> [*]
```

📐 **[Schéma : le cycle de vie d'un ordre, de l'intention à la réconciliation](diagrams/cycle-vie-ordre.svg)**

Le piège majeur est la **course condition** : un `CancelRequest` peut arriver après un fill partiel ou total. La plateforme doit accepter l'état réel de la venue (le fill gagne) et ne jamais écraser la position avec une annulation locale optimiste. De même, un `Replace` peut être rejeté alors que l'ordre initial reste actif : ne supprime jamais l'état initial avant l'accusé de remplacement. Les identifiants sont **uniques par jour et par session**, et la correspondance `ClOrdID` interne ↔ `OrderID` venue est **persistée avant l'envoi**, pas après.

---

## 1.5 Chaîne tick-to-trade, latence et horloges

```mermaid
flowchart LR
    subgraph TTT["Tick-to-trade"]
        T["Tick reçu<br/>timestamp NIC"] --> K["Noyau et ingestion"]
        K --> D["Décodage"]
        D --> B["Mise à jour du carnet"]
        B --> DEC["Décision"]
        DEC --> R["Contrôles de risque"]
        R --> S["Sérialisation et envoi NIC"]
    end
    subgraph VEN["Côté venue"]
        P["Propagation"] --> M["Appariement"]
        M --> A["Accusé et exécution"]
    end
    S --> P
    style TTT fill:#eef8f8,stroke:#0e7c86
```

📐 **[Schéma : la chaîne de valeur du trading, du tick à la réconciliation](diagrams/chaine-valeur-trading.svg)**

Le **tick-to-trade** se mesure du timestamp de réception du tick (idéalement matériel) à l'émission de l'ordre. Le **round-trip** ajoute le réseau aller, l'appariement et le retour de l'accusé ; le **tick-to-fill** ajoute l'exécution. Aucune de ces métriques ne mesure la latence perçue par l'utilisateur final, qui inclut la décision humaine ou amont, la file d'attente de la passerelle et la confirmation UI. Définis chaque métrique dans un glossaire versionné et mesure-les sur la même base temporelle.

| Étage | Source de latence | Variabilité | Mesure recommandée |
|---|---|---|---|
| Réseau entrant | Propagation, fibres, switching | Distance, congestion, microbursts | Timestamp NIC, sondes PTP |
| Noyau / ingestion | Syscalls, IRQ, copies mémoire | Charge CPU, affinité, noyau | Compteurs matériels, traces |
| Décodage | Format, branchements, cache | Taille message, schéma, CPU | Histogrammes par type |
| Carnet | Structures, allocations | Profondeur, GC, contention | Profilage, p99 par symbole |
| Décision | Algorithme, données | Complexité, I/O | Temps CPU et wall-clock |
| Risk | Règles, verrous, persistance | Contention, disque | Latence par règle |
| Sortie | Sérialisation, NIC, queue | Backpressure, MTU | Timestamp NIC sortant |

Chaque étage a une médiane et une **queue** (p99, p99.9) très différente ; un budget qui ne regarde que la médiane masque les incidents. Les **horloges** sont une source d'erreur majeure : **NTP** offre une précision de l'ordre de la milliseconde à la dizaine de millisecondes, insuffisant pour comparer des timestamps de venues à la microseconde ; **PTP** (IEEE 1588), avec grandmaster dédié et switches boundary/transparent, atteint la submicroseconde en colocation. Surveille **offset**, **skew**, fréquence et sauts d'horloge, et documente source et incertitude.

---

## 1.6 Régulation, TCA et impact de marché

Les exigences varient par juridiction, mais un socle revient. **MiFID II / MiFIR** en Europe impose la meilleure exécution, la transparence, la déclaration des transactions, la conservation des enregistrements, la synchronisation des horloges (avec des tolérances selon l'activité), des contrôles pré-trade et un kill switch pour les membres de marché, ainsi que des tests algorithmiques documentés. **RTS 6** précise les exigences de contrôle et de gouvernance pour les firmes d'investissement ; **RTS 27/28** encadrent la publication de données de qualité d'exécution. Aux États-Unis, **Reg NMS** structure la fragmentation et la meilleure exécution, et la **Rule 15c3-5** (*market access*) exige des contrôles de risque pré-trade pour l'accès direct. La conformité est un **produit du système** : chaque ordre, amendement, annulation, rejet, contrôle et changement de configuration doit être horodaté, attribuable et conservé selon la durée légale, dans des journaux d'audit immuables ou scellés.

L'analyse **TCA** décompose le coût : spread payé, slippage vs arrivée/VWAP/TWAP/close, impact temporaire et permanent, frais et coût d'opportunité. L'**implementation shortfall** compare le prix de décision au prix moyen exécuté, ordres non exécutés valorisés au prix final. VWAP et TWAP sont des benchmarks de participation, manipulables si la stratégie influence le volume ; l'arrival price est plus fidèle à la décision mais sensible à la volatilité. L'**impact de marché** croît avec la participation au volume et la taille relative à la liquidité. Mesure la **participation**, le **taux de fill**, le **temps de complétion**, le **slippage réalisé** et la **réversion post-trade**. Un TCA honnête compare des distributions et des contre-factuels, et documente source de prix, fenêtre et filtres.

---

## 1.7 Modèle de capacité et budget de latence

Pour dimensionner, estime par venue : nombre de symboles, taux de mises à jour, taille moyenne et p99 des messages, pics, durée de session et rétention.

- **Débit** : `octets/s = messages/s × octets/message`, puis `Mbit/s = octets/s × 8 / 10⁶`.
- **Débit nominal** : `Σ (mises à jour/s par flux)` pour chaque venue, chaque canal (données, exécutions, statuts) et chaque environnement (production, replay, test).
- **Stockage** : `débit × durée de session`, puis on ajoute réplicas (facteur 2 à 3), index, snapshots, métadonnées et compression (zstd pour le compromis, snappy pour la vitesse). Vise **50 à 70 % d'utilisation nominale** pour garder une marge opérationnelle.
- **Facteur de pic** : 3 à 10 est courant (ouvertures, annonces macro, rafales d'annulations, incidents) ; mesure-le sur tes propres histogrammes plutôt que de le recopier. Ne dimensionne pas sur la moyenne.
- **Loi de Little** : `L = λ × W` (éléments dans le système = arrivée × temps de séjour). Le taux d'utilisation `ρ = λ / μ` doit rester nettement inférieur à 1 : à `ρ = 0,9`, les temps d'attente deviennent très sensibles aux rafales. Mesure la profondeur des files par étage.
- **File M/M/1** : l'attente moyenne vaut `ρ / (μ − λ)` et explose quand la marge de service `μ − λ` se réduit : dimensionne les consommateurs et le replay, pas une promesse de latence.

Le **budget de latence** est un contrat entre composants : on part de l'objectif global (par exemple 200 µs tick-to-trade au p99), on alloue des enveloppes par étage, puis on mesure chaque étage avec la même base temporelle. Exemple du cours : 100 µs réseau, 20 µs ingestion, 10 µs décodage, 15 µs carnet, 20 µs décision, 10 µs risk, 15 µs sortie, 10 µs marge, soit **200 µs**. Distingue la médiane, le p99/p99.9 et le jitter, ainsi que le **débit maximal soutenable** (charge où le p99 reste dans le budget). Pièges : horloges non synchronisées, attente en file non déclarée, télémétrie trop coûteuse, mesure à vide, comparaison d'étages différents. Versionne le budget avec sa configuration et teste-le en charge réaliste.

---

## 1.8 TP 1 — Modèle de flux et budget

**Énoncé.** Deux flux de market data :

- **XNAS** : 800 symboles, 90 000 mises à jour/s, 80 octets/message ;
- **XEUR** : 300 symboles, 45 000 mises à jour/s, 64 octets/message ;
- session : 6,5 h, soit `6,5 × 3 600 = 23 400 s` ; budget cible : 200 µs tick-to-trade.

**Travail demandé** : (1) pourquoi dimensionner sur un facteur de pic et lequel choisir ? (2) ajouter deux réplicas et une compression de 3 : combien de Go par jour ? (3) le budget est dépassé de 20 µs : réduire la marge, optimiser un étage ou changer d'architecture ? (4) pourquoi le tick-to-trade n'est pas la latence totale perçue ? (5) quelles données de référence et quels horodatages stocker pour rejouer une décision ?

**Démarche et calculs.**

| Étape | Formule | XNAS | XEUR | Total |
|---|---|---|---|---|
| Débit nominal | mises à jour/s | 90 000 | 45 000 | 135 000 |
| Bande passante | `pps × octets × 8 / 10⁶` | 57,6 Mbit/s | 23,0 Mbit/s | 80,64 Mbit/s |
| Stockage/jour | `octets/s × 23 400 / 10⁹` | 168,48 Go | 67,39 Go | 235,87 Go |
| Mises à jour/symbole | `pps / symboles` | 112,5 | 150,0 | — |

Détail : XNAS `90 000 × 80 = 7,2 MB/s`, soit 57,6 Mbit/s, et `7,2e6 × 23 400 = 168,48e9` octets. XEUR `45 000 × 64 = 2,88 MB/s`, soit 23,04→23,0 Mbit/s, et 67,39 Go. Le budget vaut `100 + 20 + 10 + 15 + 20 + 10 + 15 = 190 µs`, d'où une marge de `200 − 190 = 10 µs` et un verdict **OK**. On calcule en décimal (10⁶, 10⁹) et on sépare les bits (Mbit/s) des octets (Go).

**Stockage avec réplicas et compression.** Au nominal, deux réplicas et une compression de 3 donnent `235,87 × 2 / 3 ≈ 157,25 Go/jour`. Avec le facteur de pic 4 de l'exercice complémentaire du cours : `135 000 × 4 = 540 000` messages/s, `943,49 Go/jour` bruts, puis `943,49 × 2 / 3 = 628,99 Go/jour` stockés. Retiens le **facteur net 2/3**, et non une division par 6.

**Lecture du budget.** Le réseau pèse 100 µs, soit la moitié du budget : c'est le premier levier (colocation, topologie). Le risk ne pèse que 10 µs mais c'est un contrôle qu'on ne supprime pas. Une marge de 10 µs est positive, donc recevable, mais mince. Surtout, le budget de 190 µs est une cible **par étage** : un dépassement de 20 µs ne dit pas où agir tant qu'on n'a pas mesuré chaque étage au p99. Un modèle moyen ne prouve pas le p99 sous rafale de volatilité ; fais varier le taux de mises à jour et la part des snapshots : si stockage ou bande passante doublent, le goulot peut devenir le disque ou la NIC avant la latence.

**Réponses guidées.** (1) Les pics (ouvertures, macro, rafales d'annulations) dépassent largement la moyenne ; un facteur de 3 à 10 est courant, à mesurer sur les histogrammes par minute. (2) Voir ci-dessus : 157,25 Go/jour au nominal, 628,99 Go/jour avec un pic de 4. (3) Optimiser l'étage mesuré le plus coûteux ou changer de topologie (colocation, chemin réseau) ; ne pas rogner sur le risk ni sur la marge jusqu'à zéro (10 µs seulement ici), et ne changer d'architecture que sur une mesure. (4) Il manque la propagation vers la venue, l'appariement, l'accusé/l'exécution, la décision humaine ou amont, la file d'attente de la passerelle et la confirmation UI. (5) Données de référence : identité de l'instrument (ISIN/ticker/MIC), tick size, lot size, calendrier et horaires, mappings versionnés, bandes de prix et frais ; horodatages : timestamp venue, timestamp de réception NIC, décision, envoi de l'ordre, accusé, exécutions, numéros de séquence et version de configuration.

**Dépannage.** Capacité sous-estimée : pics de volatilité, rafales d'ouverture, messages de référence, réplicas et index oubliés. Budget irréaliste : latence mesurée sans horloge commune ou sans attente dans les files. Stockage qui explose : rétention non définie, doublons, snapshots trop fréquents ou absence de compression.

**Critères de réussite.** Sorties exactes (`XNAS: pps=90,000 mbps=57.6 stockage_go_jour=168.48 maj_par_symbole=112.5`, `XEUR: pps=45,000 mbps=23.0 stockage_go_jour=67.39 maj_par_symbole=150.0`, `total_pps=135,000 debit_mbps=80.64`, `budget_us=190 marge_us=10`, `verdict=OK`) ; unités cohérentes ; marge non négative ; facteur de pic justifié ; les cinq questions traitées en distinguant tick-to-trade et latence perçue.

---

## 🧠 Quiz

1. Quels acteurs et flux composent une plateforme de trading ?

<details><summary>Voir la réponse</summary>

Des venues (bourses, dark pools, brokers), des participants (market makers, hedge funds, prop trading), des fournisseurs de market data, des passerelles d'ordres et des systèmes de risque et de conformité. Les flux sont asymétriques : market data souvent multicast vers de nombreux abonnés, ordres sur des sessions point à point authentifiées et séquencées, sans oublier les statuts, les données de référence et les exécutions.

</details>

2. Quelles étapes séparent un tick d'une exécution ?

<details><summary>Voir la réponse</summary>

Propagation réseau, ingestion, décodage, mise à jour du carnet, décision, contrôles de risque, sérialisation, envoi vers la venue, appariement, puis retour de l'accusé et de l'exécution. Le tick-to-trade s'arrête à l'envoi de l'ordre ; le round-trip et le tick-to-fill ajoutent le trajet vers la venue et l'exécution.

</details>

3. Pourquoi un gap de séquence est-il un incident de données ?

<details><summary>Voir la réponse</summary>

Parce qu'un numéro manquant signifie que ton carnet a raté au moins une mise à jour : tu ne peux plus affirmer que le best bid/ask reflète le marché. Il faut détecter le gap, cesser d'utiliser le carnet comme s'il était valide, puis récupérer par snapshot ou par rejeu avant de reprendre les décisions.

</details>

4. Quels facteurs choisir pour dimensionner le stockage ?

<details><summary>Voir la réponse</summary>

Le débit (messages/s × octets/message), le facteur de pic, la durée de session, la rétention (en ligne, archive, cold storage), les réplicas (facteur 2 à 3), les index, snapshots et métadonnées, et le ratio de compression mesuré par flux. Il faut aussi prévoir une marge opérationnelle de 50 à 70 % d'utilisation nominale pour absorber pannes, rejeux et migrations.

</details>

5. Pourquoi le cloud n'est-il pas toujours adapté au chemin d'exécution ?

<details><summary>Voir la réponse</summary>

Le cloud apporte élasticité et présence mondiale, mais la virtualisation, le partage réseau et la variabilité augmentent la latence et surtout sa queue, alors que le tick-to-trade se joue en microsecondes. Les architectures hybrides gardent donc le cloud pour la recherche et le backtest, et la colocation ou le bare metal pour l'exécution et le market data critique.

</details>

6. Un `CancelRequest` part, puis un fill total arrive. Que fais-tu ?

<details><summary>Voir la réponse</summary>

J'accepte l'état réel de la venue : l'ordre est `Filled`. L'annulation n'était qu'une intention ; l'écraser ferait croire à tort que la position est liquidée. Je mets à jour position et PnL, je trace la course et je conserve l'`OrderID` de la venue pour la réconciliation.

</details>

7. Pourquoi NTP ne suffit-il pas à horodater une chaîne tick-to-trade, et que faut-il surveiller avec PTP ?

<details><summary>Voir la réponse</summary>

NTP donne une précision de l'ordre de la milliseconde à la dizaine de millisecondes, insuffisante pour comparer des timestamps de venues à la microseconde. PTP (IEEE 1588), avec grandmaster dédié et switches boundary/transparent, atteint la submicroseconde en colocation. On surveille l'offset, le skew, la fréquence et les sauts d'horloge, et on documente la source et l'incertitude.

</details>

---

## ✅ Synthèse

- Une plateforme de trading est un **système de flux et de contrats** : market data périssable, ordres idempotents, risk avant envoi, traces et réconciliation.
- Le **carnet d'ordres** est dynamique ; spread, profondeur et liquidité visible/cachée déterminent exécution et slippage. La **sélection adverse** élargit le spread et réduit les tailles.
- La **fragmentation** rend le routage non atomique (**risque de legging**) ; le NBBO est une construction. Enchères, halts, LULD et **statut de session** sont des données de premier ordre.
- Chaque venue combine frais, latence, profondeur, taux de fill, conformité et contrepartie ; le coût se juge **par exécution**, avec des **données de référence** versionnées et une golden source.
- Les ordres avancés déplacent le risque : stop et gap, iceberg et perte de priorité, pegged et rafales de repricing, post-only et rejets, IOC/FOK et partiels, GTC et purge de fin de journée.
- Cycle de vie : `Draft → PendingNew → New → PartiallyFilled → Filled`, avec `PendingCancel`, `PendingReplace`, `Rejected`, `Expired`, `Suspended`. Le **fill gagne** la course ; un replace rejeté laisse l'ordre initial actif ; les identifiants sont uniques par jour et session et persistés avant envoi.
- La chaîne **tick-to-trade** se décompose en étages mesurés au p99 ; **NTP** (ms) ne suffit pas, **PTP** (sub-µs en colocation) exige de surveiller offset, skew, fréquence et sauts.
- **MiFID II/MiFIR**, **RTS 6**, **RTS 27/28**, **Reg NMS** et **Rule 15c3-5** imposent une conformité prouvable : horodatage, conservation, contrôles pré-trade, kill switch, journaux scellés.
- **TCA** : spread, slippage vs arrivée/VWAP/TWAP/close, impact, frais, coût d'opportunité ; l'implementation shortfall et l'arrival price complètent les benchmarks VWAP/TWAP, qui sont manipulables.
- **Capacité** : `débit = messages/s × octets`, facteur de pic 3 à 10, réplicas 2 à 3, compression mesurée, marge 50–70 %, `L = λ × W`, `ρ = λ / μ` et attente M/M/1 `ρ / (μ − λ)`.
- **TP 1** : 135 000 messages/s, 80,64 Mbit/s, 235,87 Go/jour au nominal ; 540 000 messages/s et 628,99 Go/jour stockés avec un pic de 4, deux réplicas et une compression de 3 ; budget 190 µs pour 200 µs, marge 10 µs, verdict **OK**.

---

> [← Chapitre 0](01-preliminaires.md) · [Index](README.md) · [Module 2 →](03-module-2-fix-sbe-itch.md)
