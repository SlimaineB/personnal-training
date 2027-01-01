# Module 5 : Stockage et traitement des ticks

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir** : Un tick est un contrat versionné : identifiant d'événement, unités entières, horodatages explicités et séquence. Parquet est colonnaire et immutable ; le partitionnement accélère mais fragmente, donc compactez et dimensionnez la rétention. Kafka garantit ce que sa configuration et le sink permettent : raisonnez de bout en bout et dédupliquez par identifiant stable. Un VWAP reproductible exige une définition écrite (événements, fenêtre, timestamp, corrections), et un rejeu n'est déterministe que si toutes les entrées et versions sont figées et isolées.

## 3. La construction mentale

![Ticks, Parquet et Kafka](assets/diagrams/ticks-parquet-kafka.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **5.1 Le tick comme contrat de données**
- **5.2 Parquet, partitionnement et coût de stockage**
- **5.3 Kafka, garanties de livraison et déduplication**
- **5.4 Qualité, quarantaine et VWAP reproductible**
- **5.5 Rejeu déterministe, lineage et gouvernance**
- **Pièges fréquents du stockage de ticks**

## 4. Le mécanisme réel

### 5.1 Le tick comme contrat de données

Un **tick** n'est pas une ligne de fichier, c'est un événement de marché daté et attribué. Sa définition minimale comporte la venue, l'instrument, le type d'événement, l'horodatage de la venue, l'horodatage de réception, la séquence, le prix, la quantité, le côté, un identifiant d'événement et la version du schéma. Tant qu'un de ces champs manque, on ne peut ni dédupliquer, ni ordonner, ni rejouer proprement. Le **schéma versionné** est le contrat qui rend ces champs explicites : il fixe les types, les unités, les champs obligatoires et la sémantique de chaque colonne. Un changement de schéma non documenté casse le rejeu des mois plus tard, quand le producteur a évolué et que plus personne ne se souvient de l'unité d'un prix.

Trois colonnes concentrent la plupart des erreurs de conception. D'abord les **horodatages** : il faut distinguer `exchange_ts` (temps événementiel décidé par la venue), `receive_ts` (temps d'arrivée dans notre collecteur) et `process_ts` (temps de traitement applicatif). Mélanger ces temps dans un même agrégat produit des chiffres qui ne décrivent ni le marché ni le système. Ensuite les **prix** : stockez-les en entier dans l'unité minimale (ticks ou centimes) avec le `tick_size` de référence, ou en décimal sérialisé. Un flottant binaire rend les égalités et les sommes inexactes, ce qui est inacceptable pour un moteur de prix ou une réconciliation. Enfin les **quantités** : précisez l'unité (actions, lots, contrats, notionnel) et refusez les valeurs nulles ou négatives selon le type d'événement.

Un schéma réel ajoute des champs de service : `event_id` stable pour la déduplication, `source` pour arbitrer plusieurs alimentations, `instrument_id` indépendant du ticker, `order_id` pour les événements MBO, `trade_id` pour les exécutions, `currency` pour le multi-devises et éventuellement un `payload_hash` pour prouver l'intégrité du message brut. Chaque champ a un propriétaire et une règle de compatibilité. Une évolution additive (nouveau champ optionnel avec valeur par défaut) reste lisible ; un changement de sémantique (par exemple passer du centime au tick) exige une nouvelle version majeure et une migration explicite. Un tick sans `schema_version` est une dette de reproductibilité : on ne saura pas dire avec quelle grammaire il a été écrit.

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

## 5. L'application

**Objectifs du chapitre**

- Concevoir un schéma de tick data stable, versionné et rejouable.
- Choisir un format et un partitionnement adaptés au volume, à la latence et aux requêtes.
- Comprendre les garanties de Kafka, du batch et du streaming, et les pièges de la réconciliation.
- Réaliser le TP 5 : écrire des ticks en Parquet, les relire et calculer un VWAP.

**Mise en pratique guidée**

- **5.2 TP 5 : Écrire, relire et agréger des ticks** — créer un DataFrame de ticks, l'écrire en Parquet partitionné, le relire et calculer un VWAP par symbole.
  - Étapes : Complément : déduplication, quarantaine et VWAP reproductible

## 6. La vérification

1. Quels champs minimaux composer un tick ?
2. Pourquoi Parquet est-il adapté au rejeu ?
3. Quelles garanties Kafka choisir pour un flux d'ordres ?
4. Pourquoi les petits fichiers sont-ils un problème ?
5. Comment documenter un VWAP pour qu'il soit reproductible ?

> **À retenir**
> Un tick est un **événement versionné et horodaté**. Le stockage doit préserver le schéma, la séquence et la source ; le streaming doit choisir explicitement ses garanties. Un agrégat n'est reproductible que si sa définition et ses filtres le sont.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Concevoir un schéma de tick data stable, versionné et rejouable.
> - Choisir un format et un partitionnement adaptés au volume, à la latence et aux requêtes.
> - Comprendre les garanties de Kafka, du batch et du streaming, et les pièges de la réconciliation.
> - Réaliser le TP 5 : écrire des ticks en Parquet, les relire et calculer un VWAP.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 4, pandas/Parquet · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 4, savoir lire un tableau de données (lignes/colonnes) et utiliser Python/pandas de base ; les formats colonnaires et Kafka sont expliqués ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Tick | Événement de marché horodaté avec venue, symbole, type, séquence, prix, quantité | Unité de rejeu, d'audit et de calcul des agrégats |
| Schéma versionné | Définition explicite des colonnes, types et unités | Une évolution non maîtrisée casse le rejeu et l'analyse |
| Timestamp événement / ingestion | Heure de l'événement chez la venue / heure de réception locale | Deux temps différents : ne pas les confondre dans les calculs |
| Parquet | Format colonnaire compressé, organisé en row groups et encodages | Compact et rapide à lire pour l'analytique, mais fichiers immutables |
| Partitionnement | Découpage en répertoires (date, venue, symbole) | Accélère les requêtes mais trop de petites partitions multiplient les fichiers |
| Row group / encodage | Bloc de lignes / compression par dictionnaire, RLE, deltas | Influence le débit de lecture et la taille ; des ticks similaires compressent bien |
| Kafka topic / partition / offset | Flux nommé / sous-flux ordonné / position dans une partition | Base du stockage streaming et du replay ; la clé choisit la partition |
| `acks` / réplication | Niveau de confirmation d'écriture / copies du topic | Détermine la durabilité en cas de panne broker |
| At-least-once / at-most-once / exactly-once | Livraison avec doublon possible / avec perte possible / effet unique | Choisir explicitement, puis dédupliquer avec un identifiant d'événement |
| Déduplication | Suppression des événements déjà traités via une clé stable | Rend un pipeline at-least-once exploitable sans double comptage |
| Replay | Relire les événements dans l'ordre pour reconstruire un état | Exige des données immuables, horodatées et versionnées |
| VWAP | Prix moyen pondéré par les quantités échangées | Agrégat de référence, mais sa fenêtre et son arrondi doivent être définis |
| Rétention / tiering | Durée de conservation et stockage chaud/froid | Arbitre coût, capacité et obligation de rejeu/audit |
| Lignage (lineage) | Traçabilité de la source aux agrégats | Permet de comprendre et corriger un chiffre contesté |

### Schéma : ingestion, stockage et rejeu

```text
venues -> collecteur -> normalisation (schéma, UTC, prix en ticks)
                             |
                             +-> Kafka (clé=venue+symbole+seq, acks, réplication)
                             |        |
                             |        +-> consommateur avec offset + déduplication
                             v
                    Parquet partitionné date=/venue=/symbole=
                             |
                             +-> lecture filtrée -> VWAP / analytics / rejeu exact
                                   (données immuables, version de schéma enregistrée)
```

> **En production / hedge fund** : Le stockage de ticks est un actif de conformité et de recherche : schéma versionné, identifiant d'événement, unités documentées, partitionnement revu pour éviter les petits fichiers, et données source immuables. Un incident de pipeline se diagnostique en comparant les offsets Kafka, les fichiers Parquet et les agrégats ; la quarantaine isole les enregistrements invalides sans arrêter tout le flux.
>
> **Erreur de débutant** : Stocker les prix en flottants, omettre la timezone ou la séquence, configurer Kafka en at-least-once sans déduplication, ou rejouer un fichier modifié sur place. Un VWAP sans définition de fenêtre ni contrôle de doublons n'est pas reproductible.
>
> **À savoir expliquer** : Pourquoi Parquet est colonnaire et immutable, comment Kafka garantit (ou non) l'ordre et la livraison, la différence entre timestamp événement et ingestion, et comment on rend un rejeu déterministe. Expliquez aussi comment on calcule un VWAP et pourquoi le choix de la partition affecte l'ordre.

Un **tick** est un événement de marché horodaté : trade, mise à jour de carnet, statut, référence. Un schéma minimal contient : venue, symbole, type d'événement, timestamp de venue, timestamp de réception, séquence, prix, quantité, side, identifiant d'événement et version de schéma. Les timestamps doivent avoir une timezone explicite (UTC) et une unité documentée (nanosecondes, microsecondes ou millisecondes). Un tick sans séquence ni source est difficile à dédupliquer et à rejouer.

**Parquet** est un format colonnaire compressé, adapté au stockage analytique et au rejeu. Il préserve un schéma, supporte les types nullable et se partitionne par date, venue ou symbole. Le partitionnement améliore les requêtes mais multiplie les petits fichiers ; évitez les partitions trop fines. La compression (zstd, snappy) réduit le coût de stockage mais ajoute du CPU au moment de l'écriture/lecture. Un fichier Parquet doit être **immutable** et versionné ; les mises à jour se font par nouveaux fichiers ou tables transactionnelles.

**Kafka** est un journal distribué adapté au streaming et au replay. Les garanties dépendent de la configuration : `acks`, réplication, idempotence du producteur, transactions, et sémantique de consommation. « Exactly-once » n'est pas magique : il faut un identifiant d'événement, une déduplication et une gestion des offsets. Un consommateur qui commit avant de traiter peut perdre des données ; un consommateur qui traite avant de commit peut dupliquer. Choisissez explicitement at-least-once ou exactly-once et testez les pannes.

### Schéma de tick : spécification, unités et versionnement

Un schéma de tick exploitable en production doit être **explicite**, **typé**, **versionné** et **documenté champ par champ**. Un schéma minimal réel contient au moins :

| Champ | Type | Unité / format | Obligatoire | Rôle |
| --- | --- | --- | --- | --- |
| `schema_version` | entier | `1`, `2`, ... | Oui | Compatibilité de lecture et migration |
| `event_id` | chaîne ou UUID | stable, unique | Oui | Déduplication et idempotence |
| `source` | chaîne | venue/feed/canal | Oui | Origine et arbitrage de sources |
| `venue` | chaîne | MIC ou code interne | Oui | Routage, comparaison, référentiel |
| `instrument_id` | chaîne | identifiant stable | Oui | Jointure indépendante du ticker |
| `symbol` | chaîne | ticker local | Utile | Lisibilité, debug |
| `event_type` | enum | trade, quote, book_add, book_del, status, reference | Oui | Sémantique et filtrage |
| `exchange_ts` | entier 64 bits | ns depuis epoch UTC | Oui si fourni | Temps événementiel |
| `receive_ts` | entier 64 bits | ns depuis epoch UTC | Oui | Temps d'ingestion, latence |
| `process_ts` | entier 64 bits | ns depuis epoch UTC | Recommandé | Temps de traitement |
| `sequence` | entier 64 bits | séquence de canal | Oui | Ordre et détection de gap |
| `price` | entier ou décimal | ticks ou unité mineure, jamais flottant | Selon type | Prix exact |
| `quantity` | entier ou décimal | unité instrument, > 0 | Selon type | Taille |
| `side` | enum | B/S/N | Selon type | Sens |
| `order_id` | chaîne | identifiant venue | Pour MBO | Suivi d'ordre |
| `trade_id` | chaîne | identifiant trade | Pour trades | Déduplication |
| `currency` | chaîne | ISO 4217 | Recommandé | Multi-devises |
| `payload_hash` | chaîne | hash du message brut | Recommandé | Intégrité et audit |

Les **unités** doivent être uniques et documentées : prix en ticks entiers avec un `tick_size` de référence, quantité en unités de l'instrument, timestamps en nanosecondes UTC depuis l'epoch. Ne mélangez jamais millisecondes et nanosecondes dans la même colonne ; ne stockez pas un prix en flottant binaire (`float64`) si vous avez besoin d'égalité ou de sommation exacte : utilisez un entier en ticks ou un `Decimal` sérialisé en chaîne/entier. Pour les volumes agrégés, précisez si la quantité est en actions, en lots ou en notionnel.

Le **versionnement** doit être sémantique : `schema_version` est écrit dans chaque fichier et chaque message. Une évolution de schéma ajoute des champs optionnels avec une valeur par défaut ou nulle, sans changer la signification d'un champ existant ; un changement de sémantique (par exemple passer d'un prix en centimes à des ticks) exige une nouvelle version majeure et une migration explicite. Conservez la spécification dans un registre de schémas, avec un propriétaire et des tests de compatibilité. Un tick sans version est difficile à relire des mois plus tard lorsque le producteur a changé.

### Parquet : structure interne, encodage et pièges

Parquet est un format **colonnaire** organisé en fichiers, eux-mêmes découpés en **row groups** (ensembles de lignes) et **column chunks** (données d'une colonne dans un row group). Chaque column chunk contient des **pages** encodées et compressées, avec des métadonnées (min/max, nombre de valeurs, encodages, tailles). Le fichier se termine par un **footer** contenant le schéma et les métadonnées des row groups. Cette structure explique plusieurs comportements :

- **Projection de colonnes** : ne lire que quelques colonnes réduit fortement l'I/O, car les colonnes non lues ne sont pas décodées.
- **Predicate pushdown** : les statistiques min/max par row group permettent d'ignorer des blocs entiers pour un filtre de date, de symbole ou de prix.
- **Compression et encodage** : dictionary encoding pour les faibles cardinalités (symbole, venue, type), RLE/delta pour les entiers, zstd pour un bon compromis taille/vitesse. L'encodage est choisi par colonne ; testez le ratio réel sur vos données.
- **Immutabilité et évolution** : un Parquet ne se met pas à jour en place ; une correction crée un nouveau fichier ou une nouvelle version de table. Ajouter une colonne nullable reste lisible, changer un type ou renommer casse les lecteurs.

Les statistiques min/max peuvent être peu utiles sur les chaînes à forte cardinalité ; pour les requêtes par instrument, un tri ou un partitionnement est souvent plus efficace qu'un index secondaire. Parquet ne garantit pas l'ordre de lecture : triez explicitement si l'ordre temporel est critique.

### Partitionnement, layout et formats de table

Le **partitionnement** découpe les données sur disque selon des valeurs (date, venue, heure, symbole). Il accélère les requêtes en limitant les fichiers lus (partition pruning) et facilite la rétention (suppression d'une partition). Mais il a un coût : chaque combinaison de valeurs crée un répertoire et des fichiers ; un partitionnement par symbole sur des milliers d'instruments produit des milliers de petits fichiers et ralentit les lectures analytiques globales. Les schémas courants sont :

- **Par date** : simple, adapté à la rétention et aux requêtes par journée. Pour un volume élevé, ajouter éventuellement l'heure ou un hash de partition.
- **Par date + venue** : utile pour comparer les venues et isoler les incidents d'un flux.
- **Par date + symbole** : pratique pour les requêtes par instrument, mais attention au nombre de fichiers et à la compaction ; souvent réservé aux instruments très liquides ou à un stockage spécialisé.
- **Par hash/bucket** : répartit uniformément les gros volumes pour le parallélisme, au prix de requêtes par instrument moins localisées.

Un **format de table** (Delta, Iceberg, Hudi) ajoute métadonnées transactionnelles, snapshots, évolution de schéma et time travel, mais impose aussi compaction et gestion des snapshots. Pour un stockage analytique simple, un layout Hive `date=YYYY-MM-DD/venue=.../*.parquet` avec compaction planifiée suffit ; pour des mises à jour, suppressions réglementaires ou lectures concurrentes, un format de table est préférable.

Définissez la **rétention** par type de donnée et par obligation légale. Le stockage froid réduit le coût mais augmente la restauration : testez le RTO/RPO. Ne supprimez une partition que si les agrégats dérivés et preuves d'audit sont conservés ou reconstructibles.

### Kafka : topics, clés, offsets et garanties

Kafka est un **journal distribué** partitionné et répliqué. Un topic est découpé en **partitions** ; chaque partition est un log ordonné et immuable, identifié par un **offset** croissant. Les producteurs écrivent à la fin, les consommateurs lisent à leur rythme et committent leur offset. Les choix de conception structurants sont :

- **Clé de message** : détermine la partition. `instrument_id` garantit l'ordre par instrument mais peut créer des partitions chaudes ; `event_id` répartit la charge mais impose un réordonnancement côté consommateur.
- **Partitions et réplication** : le nombre de partitions fixe le parallélisme ; `replication.factor ≥ 3`, `min.insync.replicas ≥ 2` et `acks=all` évitent la perte de messages acquittés, contrairement à `acks=1`.
- **Idempotence producteur** : `enable.idempotence=true` supprime les doublons de retry producteur, pas l'exactly-once de bout en bout vers un sink externe.
- **Consommation** : un consumer group répartit les partitions ; committer avant le traitement peut perdre, committer après peut dupliquer. Choisissez explicitement et rendez le traitement idempotent.
- **Rétention et compaction** : `retention.ms`/`bytes` pour les flux ; `cleanup.policy=compact` garde la dernière valeur par clé pour les états. Un topic compacté ne garantit pas l'ordre global.
- **Lag et backpressure** : surveillez le lag par partition, les erreurs de désérialisation et les rebalances ; un lag croissant est un incident.

Le **gabarit de topic** documente nom, clé, schéma, partitions, réplication, rétention, compaction, propriétaire et SLO de fraîcheur.

### Exactly-once, at-least-once et déduplication

Les garanties de livraison se raisonnent **de bout en bout**, pas composant par composant. Un producteur Kafka idempotent + des transactions Kafka + un consommateur qui écrit dans Kafka avec `read_committed` peuvent donner un exactly-once **à l'intérieur de Kafka**. Mais dès que vous écrivez dans un système externe (base, Parquet, API), vous devez rendre cette écriture idempotente ou transactionnelle avec l'offset.

| Garantie | Comportement en cas de panne | Risque | Usage typique |
| --- | --- | --- | --- |
| At-most-once | Commit avant traitement | Perte de messages | Métriques, données tolérantes à la perte |
| At-least-once | Traitement puis commit | Doublons | Flux d'ordres avec déduplication applicative |
| Exactly-once (Kafka) | Transactions + offsets dans la transaction | Complexité, limites de sink | Pipeline Kafka → Kafka |
| Exactly-once effectif | Déduplication par clé stable côté sink | Besoin d'un identifiant unique et d'un stockage d'état | Ticks, exécutions, états de compte |

Pour les ticks, l'approche pragmatique est : producteur idempotent, consommation at-least-once, déduplication par `event_id` à l'écriture (clé primaire ou upsert), puis contrôle des compteurs. Pour les ordres et positions, l'idempotence doit être **forte et persistante** : un fill dupliqué fausse position et PnL.

Les **transactions** Kafka exigent `isolation.level=read_committed`, des offsets commités dans la transaction et un sink idempotent ou transactionnel. Testez le crash entre production, commit et écriture sink : un exactly-once non testé est souvent un at-least-once déguisé.

### Replay et reproductibilité

Le **replay** consiste à rejouer un journal d'événements pour reconstruire un état, tester une stratégie ou corriger un pipeline. Il exige :

1. **Journal brut conservé** : messages originaux avec leur schéma, leur source, leur séquence et leurs timestamps. Un journal qui ne conserve que des agrégats ne permet pas de rejouer les décisions.
2. **Transformations déterministes** : même entrée, code et référentiel ⇒ même sortie. Évitez l'heure courante, les `Set` non ordonnés, l'aléatoire non seedé et les appels réseau non enregistrés.
3. **Versions figées** : schéma, code, référentiel et paramètres ; le lineage doit retrouver ces versions par date.
4. **Isolation** : le replay doit écrire dans un environnement séparé (topic, table, dossier) pour ne pas polluer la production ni les agrégats officiels.
5. **Contrôles de cohérence** : comparer les sorties rejouées aux sorties historiques (checksums, nombre d'événements, agrégats, positions) et expliquer les écarts.

Un **event sourcing** bien mis en œuvre stocke les événements comme source de vérité et reconstruit les vues par projection. C'est puissant pour l'audit et le replay, mais coûteux en stockage et en discipline de schéma. Pour les ticks de marché, le journal brut + des tables dérivées versionnées offre souvent un bon compromis : le brut garantit la reproductibilité, les dérivés accélèrent les requêtes.

## 5.1 Schéma, qualité et rejeu

La **qualité** des données est un contrôle de premier ordre : séquences, doublons, prix nuls, quantités négatives, timestamps dans le futur, gaps, incohérences de symbole. Un pipeline qui stocke tout sans validation stocke aussi les erreurs. Ajoutez des métriques de qualité et un quarantine pour les événements rejetés.

Le **VWAP** (*Volume-Weighted Average Price*) est la moyenne des prix pondérée par les quantités : `Σ(prix × quantité) / Σ(quantité)`. Il sert de référence d'exécution, mais il dépend de la fenêtre, de la source et du type d'événement. Documentez la définition et les filtres.

### Qualité des données : dimensions, règles et quarantaine

La qualité se contrôle sur six dimensions : **complétude** (champs obligatoires présents, aucune journée manquante), **validité** (types, plages, enums), **unicité** (pas de doublon d'`event_id`), **fraîcheur** (âge par rapport à l'événement), **cohérence** (spread non croisé, séquence continue, quantité cohérente) et **exactitude** (correspondance avec une source de référence ou un échantillon). Chaque règle doit avoir un identifiant, une expression exécutable, une sévérité (`warn`, `reject`, `quarantine`) et une action documentée.

Les violations ne sont jamais supprimées silencieusement : routez-les vers une **quarantaine** avec message brut, règle et contexte (topic, partition, offset, timestamp). Surveillez son volume et traitez les causes racines. Pour une anomalie non bloquante, flaguez l'événement plutôt que de l'écarter, afin de ne pas fausser volumes et VWAP sans le documenter.

### VWAP et agrégats : définitions, fenêtres et pièges

Le **VWAP** est `Σ(prix × quantité) / Σ(quantité)` sur un ensemble d'événements et une fenêtre donnés. Il faut préciser : le type d'événements inclus (trades exécutés uniquement, quotes, trades hors carnet, enchères), la fenêtre (session, horaire, rolling, par instrument), les filtres (devise, venue, blocs, corrections), la source et l'unité de prix. Un VWAP calculé sur des **quotes** mesure un prix moyen affiché, pas un prix exécutable ; il ne doit pas être comparé directement à un VWAP de trades.

| Variante | Événements | Usage | Piège |
| --- | --- | --- | --- |
| VWAP session | Trades de la journée | Benchmark de participation | Horaires de session et enchères à définir |
| VWAP fenêtré | Trades sur N minutes | Suivi intraday | Fenêtre glissante et bord de journée |
| VWAP venue | Trades d'une seule venue | Comparaison de qualité | Fragmentation non représentée |
| VWAP consolidé | Trades multi-venues | Référence globale | Doublons inter-venues, latence |
| Midpoint VWAP | Quotes mid | Étude de microstructure | Pas un prix exécutable |
| TWAP | Prix moyen temporel | Exécution régulière | Ignore le volume, biais en marché directionnel |

Choisissez le **timestamp** de rattachement : événementiel (`exchange_ts`) pour refléter le marché, ou réception (`receive_ts`) pour mesurer ce que votre système a vu. Les deux donnent des VWAP différents en cas de latence ou de retard. Documentez le traitement des **trades tardifs** (late reports), des **corrections** et des **annulations** : un trade corrigé après coup doit-il être réintégré, remplacer l'ancien, ou être exclu ? Sans politique explicite, deux calculs du même VWAP divergent.

### Séries temporelles, temps événementiel et agrégats

Les données de marché sont des **séries temporelles irrégulières** : les événements arrivent à des instants arbitraires, parfois en rafale, parfois hors ordre. Les agrégats (barres OHLCV, VWAP par minute, compteurs) doivent distinguer le **temps événementiel** (timestamp de la venue) du **temps de traitement** (timestamp d'ingestion). Un agrégat calculé sur le temps de traitement est reproductible côté système mais pas côté marché ; un agrégat événementiel est plus fidèle mais sensible aux événements tardifs.

Utilisez des **watermarks** ou une tolérance pour décider qu'une fenêtre est complète, et permettez son recalcul si un événement tardif arrive. Pour les jointures entre flux, utilisez une jointure **as-of** sur le timestamp événementiel avec tolérance documentée. Stockez en UTC, convertissez à l'affichage et utilisez un calendrier de marché explicite (sessions, demi-journées, fériés, changements d'heure). Une seule unité de durée (nanosecondes) par colonne.

### Rétention, coûts et tiering

Le coût du stockage dépend du volume brut, de la compression, de la réplication, des index, des snapshots et des lectures. Réduisez-le par la **compression** (zstd), le **partitionnement** (pruning), la **déduplication**, la **compaction** des petits fichiers et le **tiering** : données chaudes sur stockage rapide, données tièdes sur stockage objet, archives froides pour la conformité. Chaque niveau a un coût de restauration et une latence de lecture ; un archive mal indexé peut coûter plus cher en temps d'exploitation qu'en stockage.

Définissez la rétention par type de donnée et par obligation. La suppression doit être **prouvable** (politique, journal, vérification). Évitez la duplication d'un même tick dans plusieurs couches ; le lineage et un catalogue indiquent quoi supprimer sans casser les dépendances.

### Évolution de schéma, lineage et gouvernance

Un **registre de schémas** (par exemple compatible Avro/Protobuf/JSON Schema) impose des règles de compatibilité : **backward** (un nouveau lecteur lit les anciens messages), **forward** (un ancien lecteur lit les nouveaux messages), **full** (les deux). En pratique, ajoutez des champs optionnels avec valeur par défaut, ne supprimez pas un champ sans période de dépréciation, ne changez pas le type d'un champ existant, et versionnez les énumérations de manière additive. Pour Parquet, le schéma est porté par le fichier ; un catalogue de tables et une politique de migration guident les lecteurs.

Le **lineage** relie chaque table à ses sources, transformations et versions de code : d'où vient ce chiffre, quel changement l'a affecté, que rejouer après correction ? Le **catalogue** documente propriétaire, schéma, sensibilité, fréquence, SLO et contacts. Classez, minimisez et tracez l'accès aux données personnelles ; une donnée de marché peut aussi révéler positions ou stratégies et mérite le même contrôle d'accès.

## 5.2 TP 5 : Écrire, relire et agréger des ticks

**Objectif** : créer un DataFrame de ticks, l'écrire en Parquet partitionné, le relire et calculer un VWAP par symbole.

```python
from __future__ import annotations

import tempfile
from pathlib import Path

import pandas as pd


ticks = pd.DataFrame(
    [
        {"date": "2026-12-24", "symbol": "AAPL", "price_cents": 10_010, "qty": 100},
        {"date": "2026-12-24", "symbol": "AAPL", "price_cents": 10_020, "qty": 50},
        {"date": "2026-12-24", "symbol": "AAPL", "price_cents": 10_015, "qty": 200},
        {"date": "2026-12-24", "symbol": "MSFT", "price_cents": 20_000, "qty": 10},
        {"date": "2026-12-24", "symbol": "MSFT", "price_cents": 20_010, "qty": 20},
    ]
)
ticks["notional_cents"] = ticks["price_cents"] * ticks["qty"]
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "ticks"
    ticks.to_parquet(path, partition_cols=["date"], compression="zstd", index=False)
    loaded = pd.read_parquet(path)
    partitions = sorted(p.name for p in path.iterdir())
    print(f"lignes={len(loaded)} partitions={partitions}")
    print(f"colonnes={list(loaded.columns)}")
    agg = loaded.groupby("symbol").agg(
        ticks=("qty", "size"),
        qty=("qty", "sum"),
        notional_cents=("notional_cents", "sum"),
    )
    agg["vwap"] = agg["notional_cents"] / agg["qty"] / 100
    for symbol, row in agg.iterrows():
        print(
            f"{symbol}: ticks={int(row['ticks'])} qty={int(row['qty'])} "
            f"vwap={row['vwap']:.4f}"
        )
```

**Travail demandé** :

1. Pourquoi un tick doit-il avoir un timestamp de venue et un timestamp de réception ? Lequel utilisez-vous pour le VWAP ?
2. Ajoutez un identifiant d'événement et dédupliquez les ticks. Quelles garanties de Kafka devez-vous choisir ?
3. Le partitionnement par symbole crée des milliers de petits fichiers. Quelles alternatives et quels compromis ?
4. Un prix négatif et un timestamp futur apparaissent. Où placez-vous les contrôles : producteur, consommateur, stockage ou requête ?
5. Pourquoi le VWAP calculé sur des ticks de trade diffère-t-il d'un VWAP calculé sur des quotes ?

**Résultat attendu** : `lignes=5 partitions=['date=2026-12-24']`, les colonnes incluent `notional_cents`, puis `AAPL: ticks=3 qty=350 vwap=100.1429` et `MSFT: ticks=2 qty=30 vwap=200.0667`. Les valeurs exactes dépendent de la définition du VWAP et de la fenêtre.

### Complément : déduplication, quarantaine et VWAP reproductible

```python
from __future__ import annotations

import pandas as pd

raw = pd.DataFrame(
    [
        {"event_id": "E1", "symbol": "AAPL", "price_cents": 10_010, "qty": 100, "ts": "2026-12-24T15:00:00Z"},
        {"event_id": "E1", "symbol": "AAPL", "price_cents": 10_010, "qty": 100, "ts": "2026-12-24T15:00:00Z"},
        {"event_id": "E2", "symbol": "AAPL", "price_cents": 10_020, "qty": 50, "ts": "2026-12-24T15:00:01Z"},
        {"event_id": "E3", "symbol": "MSFT", "price_cents": -20_000, "qty": 10, "ts": "2026-12-24T15:00:01Z"},
        {"event_id": "E4", "symbol": "MSFT", "price_cents": 20_000, "qty": 0, "ts": "2026-12-24T15:00:02Z"},
        {"event_id": "E5", "symbol": "AAPL", "price_cents": 10_015, "qty": 200, "ts": "2026-12-25T10:00:00Z"},
        {"event_id": "E6", "symbol": "MSFT", "price_cents": 20_010, "qty": 20, "ts": "2026-12-24T15:00:03Z"},
        {"event_id": "E7", "symbol": "MSFT", "price_cents": 20_000, "qty": 10, "ts": "2026-12-24T15:00:04Z"},
    ]
)
raw["ts"] = pd.to_datetime(raw["ts"], utc=True)
reference = pd.Timestamp("2026-12-24T16:00:00Z")

is_duplicate = raw.duplicated(subset=["event_id"], keep="first")
is_bad_price = raw["price_cents"] <= 0
is_bad_qty = raw["qty"] <= 0
is_future = raw["ts"] > reference
invalid_mask = is_duplicate | is_bad_price | is_bad_qty | is_future

clean = raw[~invalid_mask].copy()
quarantine = raw[invalid_mask].copy()
clean["notional_cents"] = clean["price_cents"] * clean["qty"]
vwap = (
    clean.groupby("symbol")
    .agg(ticks=("event_id", "count"), qty=("qty", "sum"), notional_cents=("notional_cents", "sum"))
    .assign(vwap=lambda df: df["notional_cents"] / df["qty"] / 100)
)
print(f"bruts={len(raw)} valides={len(clean)} quarantaine={len(quarantine)}")
print(f"raisons_quarantaine={ {'doublon': int(is_duplicate.sum()), 'prix': int(is_bad_price.sum()), 'qty': int(is_bad_qty.sum()), 'futur': int(is_future.sum())} }")
for symbol, row in vwap.iterrows():
    print(f"{symbol}: ticks={int(row['ticks'])} qty={int(row['qty'])} vwap={row['vwap']:.4f}")
```

**Lecture** : `E1` est dédoublonné sur `event_id`, `E3` et `E4` sont rejetés pour prix et quantité invalides, `E5` pour timestamp futur. Le calcul sur les seuls événements valides donne un VWAP reproductible ; en production, la quarantaine doit être persistée avec le motif et le message brut, et la règle de timestamp futur doit utiliser une tolérance d'horloge explicite plutôt qu'une égalité stricte.

### Lecture pas à pas du TP 5, du rejeu et du VWAP

| Étape / calcul | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Normalisation | Convertit les prix en cents et calcule `notional_cents = prix_cents × quantité` | Colonne `notional_cents` présente | Faire les calculs en flottant et perdre l'exactitude au centime |
| Partitionnement | Écrit les ticks sous `date=AAAA-MM-JJ` | `lignes=5`, `partitions=['date=2026-12-24']` | Partitionner par tick ou par seconde crée une multitude de petits fichiers |
| Écriture Parquet | Enregistre un fichier immuable avec schéma et types explicites | Cinq lignes relues sans perte | Modifier le fichier sur place ou changer les unités sans versionner |
| Relecture filtrée | Ne lit que les colonnes et partitions utiles | Mêmes ticks que ceux écrits | Oublier que lire tout le fichier peut dominer le temps de calcul |
| Agrégat VWAP | Somme `prix × quantité` divisée par la quantité totale, par symbole | `AAPL: ticks=3 qty=350 vwap=100.1429`, `MSFT: ticks=2 qty=30 vwap=200.0667` | Définir la fenêtre après coup, ignorer les doublons ou arrondir trop tôt |
| Qualité / quarantaine | Rejette les ticks sans séquence, timestamp ou prix valide | Enregistrements invalides isolés, compteur d'anomalies | Supprimer silencieusement une ligne invalide fausse les volumes |
| Rejeu | Relit le fichier avec le même code et la même version de schéma | Résultat identique au premier calcul | Dépendre de l'ordre d'arrivée ou d'une horloge locale |

Dans le complément, testez la déduplication avec un identifiant stable `(venue, symbole, séquence, type)` et vérifiez que le VWAP reste identique après réingestion du même lot. Un agrégat financier doit toujours indiquer sa définition, sa fenêtre, son unité et la version des données utilisées.

### Dépannage

- **Parquet illisible** : version de schéma, type incompatible, fichier corrompu ou partition sans fichier.
- **Doublons** : absence d'identifiant, retry producteur ou consommateur qui ne déduplique pas.
- **VWAP faux** : filtre d'événements incorrect, quantité nulle, prix en unités différentes ou fenêtre mal définie.

## 5.3 Quiz

1. Quels champs minimaux composer un tick ?
2. Pourquoi Parquet est-il adapté au rejeu ?
3. Quelles garanties Kafka choisir pour un flux d'ordres ?
4. Pourquoi les petits fichiers sont-ils un problème ?
5. Comment documenter un VWAP pour qu'il soit reproductible ?

> **À retenir**
> Un tick est un **événement versionné et horodaté**. Le stockage doit préserver le schéma, la séquence et la source ; le streaming doit choisir explicitement ses garanties. Un agrégat n'est reproductible que si sa définition et ses filtres le sont.
<!-- DETAIL:FIN -->
