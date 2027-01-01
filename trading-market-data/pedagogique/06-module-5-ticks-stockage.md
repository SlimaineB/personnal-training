# Module 5 — Ticks, stockage et rejeu : Parquet, Kafka et VWAP

> [← Module 4](05-module-4-order-entry-risk.md) · [Index](README.md) · [Module 6 →](07-module-6-temps-latence.md)

## 📖 Leçon du jour

Un tick est la **brique élémentaire** du marché. Tu vas apprendre à le définir sans ambiguïté (schéma versionné, unités, horodatages), à le stocker dans **Parquet** de façon immuable et partitionnée, à le transporter avec **Kafka** en choisissant explicitement ses garanties, à le **rejouer** de façon déterministe et à calculer un **VWAP** reproductible.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 4, Python/pandas de base · **TP associé** : TP 5.

---

## 🏠 L'analogie du prof : l'entrepôt de briques horodatées

Imagine un **entrepôt** où chaque événement du marché arrive sous forme de **brique numérotée** portant : d'où elle vient, quand l'événement s'est produit, quand elle est arrivée, son rang dans le flux, son prix en centimes entiers et sa quantité.

- **Parquet**, ce sont des **palettes scellées** étiquetées par date (`date=2026-12-24`) : on ne les ouvre pas pour changer une brique, on crée une nouvelle palette. On ne lit que les colonnes utiles (projection), et les statistiques min/max permettent d'ignorer des palettes entières.
- **Kafka**, c'est le **tapis roulant** qui apporte les briques en continu dans un ordre par sous-ligne (partition). Chaque lecteur note sa position (offset). Si le tapis repasse une brique, c'est à l'entrepôt de reconnaître son numéro (`event_id`) et de ne pas la compter deux fois.
- **La clé de partition**, c'est le choix de la sous-ligne : mettre toutes les briques d'un même symbole sur le même tapis garantit leur ordre, mais peut surcharger ce tapis.
- **Le rejeu**, c'est remettre les palettes dans le même ordre avec la même machine : même entrée, même code, même référentiel ⇒ même résultat. Un VWAP qui change quand on rejoue le même fichier n'est pas un chiffre, c'est une anecdote.

> ⚠️ **Piège** : un tick sans `event_id`, sans séquence ou sans timezone est impossible à dédupliquer, à ordonner et à rejouer. Un prix en flottant rend un VWAP non reproductible.

---

## 5.1 Le schéma de tick : explicite, typé, versionné

Un schéma exploitable en production est **explicite**, **typé**, **versionné** et documenté champ par champ.

| Champ | Type | Unité / format | Rôle |
|---|---|---|---|
| `schema_version` | entier | `1`, `2`, … | Compatibilité de lecture, migration |
| `event_id` | chaîne / UUID | stable, unique | Déduplication, idempotence |
| `source` | chaîne | venue / feed / canal | Origine, arbitrage |
| `venue` | chaîne | MIC ou code interne | Routage, comparaison |
| `instrument_id` | chaîne | identifiant stable | Jointure indépendante du ticker |
| `symbol` | chaîne | ticker local | Lisibilité, debug |
| `event_type` | enum | trade, quote, book_add, book_del, status, reference | Sémantique, filtrage |
| `exchange_ts` | entier 64 bits | ns depuis epoch UTC | Temps événementiel |
| `receive_ts` | entier 64 bits | ns depuis epoch UTC | Temps d'ingestion, latence |
| `process_ts` | entier 64 bits | ns depuis epoch UTC | Temps de traitement |
| `sequence` | entier 64 bits | séquence de canal | Ordre, détection de gap |
| `price` | entier / décimal | ticks ou unité mineure, **jamais flottant** | Prix exact |
| `quantity` | entier / décimal | unité instrument, > 0 | Taille |
| `side` | enum | B / S / N | Sens |
| `order_id` / `trade_id` | chaîne | identifiant venue | Suivi, déduplication |
| `currency` | chaîne | ISO 4217 | Multi-devises |
| `payload_hash` | chaîne | hash du message brut | Intégrité, audit |

**Unités** : prix en ticks entiers avec un `tick_size` de référence, quantité en unités de l'instrument, timestamps en **nanosecondes UTC**. Ne mélange jamais millisecondes et nanosecondes dans la même colonne ; ne stocke pas un prix en `float64` si tu as besoin d'égalité ou de sommation exacte : entier en ticks ou `Decimal` sérialisé. Pour les volumes agrégés, précise si la quantité est en actions, en lots ou en notionnel.

**Versionnement sémantique** : `schema_version` est écrit dans chaque fichier et chaque message. Une évolution **ajoute** des champs optionnels avec valeur par défaut sans changer le sens des champs existants ; un changement de sémantique (prix en centimes → ticks) exige une nouvelle version majeure et une migration explicite. Conserve la spécification dans un **registre de schémas**, avec propriétaire et tests de compatibilité.

> 💡 **Idée clé** : la différence entre `exchange_ts` et `receive_ts` est la base de toute mesure de latence et de tout âge actionnable. Deux temps différents, jamais confondus dans un calcul.

---

## 5.2 Parquet : colonnaire, immutable, compressé

Parquet organise un fichier en **row groups**, eux-mêmes découpés en **column chunks** et **pages** encodées/compressées, avec un **footer** qui contient le schéma et les métadonnées (min/max, nombre de valeurs, encodages, tailles). Cette structure explique les comportements utiles :

- **Projection de colonnes** : ne lire que quelques colonnes réduit fortement l'I/O, car les colonnes non lues ne sont pas décodées.
- **Predicate pushdown** : les statistiques min/max par row group permettent d'ignorer des blocs entiers pour un filtre de date, de symbole ou de prix.
- **Compression et encodage** : *dictionary encoding* pour les faibles cardinalités (symbole, venue, type), RLE/delta pour les entiers, **zstd** pour un bon compromis taille/vitesse. L'encodage est choisi par colonne ; teste le ratio réel sur tes données.
- **Immutabilité et évolution** : un Parquet ne se met pas à jour en place ; une correction crée un **nouveau fichier** ou une nouvelle version de table. Ajouter une colonne nullable reste lisible ; changer un type ou renommer casse les lecteurs.

Les statistiques min/max sont peu utiles sur des chaînes à forte cardinalité ; pour des requêtes par instrument, un tri ou un partitionnement est souvent plus efficace qu'un index secondaire. Parquet **ne garantit pas l'ordre de lecture** : trie explicitement si l'ordre temporel est critique.

---

## 5.3 Partitionnement, formats de table et rétention

```mermaid
flowchart LR
    V["Venues<br/>multicast, FIX, SBE"] --> C["Collecteur<br/>normalisation UTC, prix entiers"]
    C --> K["Kafka<br/>clé = venue + symbole + seq<br/>acks=all, réplication"]
    K --> D["Consommateur<br/>offset + déduplication event_id"]
    D --> P["Parquet partitionné<br/>date=/venue=/symbole="]
    P --> Q["Lecture filtrée<br/>VWAP, TCA, recherche"]
    P --> R["Rejeu déterministe<br/>même code, même schéma"]
    style K fill:#eef8f8,stroke:#0e7c86
    style P fill:#fff7e8,stroke:#9a5b06
```

📐 **[Schéma : des ticks bruts à Parquet, Kafka et au VWAP reproductible](diagrams/ticks-parquet-kafka.svg)**

Le **partitionnement** découpe les données sur disque selon des valeurs (date, venue, heure, symbole). Il accélère les requêtes (pruning) et facilite la rétention (suppression d'une partition), mais chaque combinaison crée des répertoires et des fichiers :

- **Par date** : simple, adapté à la rétention et aux requêtes journalières ; ajouter l'heure ou un hash si le volume est élevé.
- **Par date + venue** : compare les venues, isole les incidents d'un flux.
- **Par date + symbole** : pratique par instrument, mais des milliers de symboles produisent des milliers de **petits fichiers** et ralentissent les lectures globales ; à réserver aux instruments très liquides.
- **Par hash/bucket** : répartit uniformément pour le parallélisme, au prix de requêtes par instrument moins localisées.

Un **format de table** (Delta, Iceberg, Hudi) ajoute métadonnées transactionnelles, snapshots, évolution de schéma et *time travel*, mais impose compaction et gestion des snapshots. Pour un stockage analytique simple, un layout Hive `date=YYYY-MM-DD/venue=.../*.parquet` avec compaction planifiée suffit ; pour des mises à jour, suppressions réglementaires ou lectures concurrentes, un format de table est préférable.

**Rétention** : définis-la par type de donnée et obligation légale. Le stockage froid réduit le coût mais allonge la restauration : teste RTO/RPO. Ne supprime une partition que si les agrégats dérivés et preuves d'audit sont conservés ou reconstructibles.

> 🏦 **En production** : les ticks sont un actif de **conformité** et de recherche. Schéma versionné, `event_id`, unités documentées, partitionnement revu pour éviter les petits fichiers, source brute immuable. Un incident de pipeline se diagnostique en comparant offsets Kafka, fichiers Parquet et agrégats ; la **quarantaine** isole les enregistrements invalides sans arrêter le flux.

---

## 5.4 Kafka : journal, clés, offsets et garanties

Kafka est un **journal distribué** partitionné et répliqué. Un topic est découpé en **partitions**, chacune étant un log ordonné et immuable repéré par un **offset** croissant. Les producteurs écrivent à la fin, les consommateurs lisent à leur rythme et committent leur offset.

Les choix structurants :

- **Clé de message** : détermine la partition. `instrument_id` garantit l'**ordre par instrument** mais peut créer des partitions chaudes ; `event_id` répartit la charge mais impose un réordonnancement côté consommateur.
- **Partitions et réplication** : le nombre de partitions fixe le parallélisme ; `replication.factor ≥ 3`, `min.insync.replicas ≥ 2` et `acks=all` évitent la perte de messages acquittés, contrairement à `acks=1`.
- **Idempotence producteur** : `enable.idempotence=true` supprime les doublons de *retry* producteur, **pas** l'exactly-once de bout en bout vers un sink externe.
- **Consommation** : un consumer group répartit les partitions ; committer avant le traitement peut **perdre**, committer après peut **dupliquer**. Choisis explicitement et rends le traitement idempotent.
- **Rétention et compaction** : `retention.ms` / `retention.bytes` pour les flux ; `cleanup.policy=compact` garde la dernière valeur par clé pour les états. Un topic compacté ne garantit pas l'ordre global.
- **Lag et backpressure** : surveille le lag par partition, les erreurs de désérialisation et les rebalances ; un lag croissant est un incident.

Le **gabarit de topic** documente nom, clé, schéma, partitions, réplication, rétention, compaction, propriétaire et SLO de fraîcheur.

### Exactly-once, at-least-once et déduplication

Les garanties se raisonnent **de bout en bout**, pas composant par composant. Un producteur Kafka idempotent + des transactions Kafka + un consommateur qui écrit dans Kafka avec `read_committed` donnent un exactly-once **à l'intérieur de Kafka**. Dès que tu écris dans un système externe (base, Parquet, API), cette écriture doit être idempotente ou transactionnelle avec l'offset.

| Garantie | Comportement en panne | Risque | Usage typique |
|---|---|---|---|
| **At-most-once** | Commit avant traitement | Perte de messages | Métriques, données tolérantes à la perte |
| **At-least-once** | Traitement puis commit | Doublons | Flux d'ordres avec déduplication applicative |
| **Exactly-once Kafka** | Transactions + offsets dans la transaction | Complexité, limites de sink | Pipeline Kafka → Kafka |
| **Exactly-once effectif** | Déduplication par clé stable côté sink | Identifiant unique + stockage d'état | Ticks, exécutions, états de compte |

Pour les **ticks**, l'approche pragmatique : producteur idempotent, consommation **at-least-once**, déduplication par `event_id` à l'écriture (clé primaire ou upsert), puis contrôle des compteurs. Pour les **ordres et positions**, l'idempotence doit être forte et persistante : un fill dupliqué fausse la position et le PnL.

Les **transactions** Kafka exigent `isolation.level=read_committed`, des offsets commités dans la transaction et un sink idempotent ou transactionnel. Teste le crash entre production, commit et écriture sink : un exactly-once non testé est souvent un at-least-once déguisé.

---

## 5.5 Rejeu, reproductibilité et qualité

### Les cinq conditions du rejeu déterministe

1. **Journal brut conservé** : messages originaux avec schéma, source, séquence et timestamps ; des agrégats seuls ne permettent pas de rejouer les décisions.
2. **Transformations déterministes** : même entrée, code et référentiel ⇒ même sortie. Évite l'heure courante, les `Set` non ordonnés, l'aléatoire non seedé, les appels réseau non enregistrés.
3. **Versions figées** : schéma, code, référentiel et paramètres ; le *lineage* doit retrouver ces versions par date.
4. **Isolation** : le replay écrit dans un environnement séparé (topic, table, dossier) pour ne pas polluer la production ni les agrégats officiels.
5. **Contrôles de cohérence** : comparer les sorties rejouées aux sorties historiques (checksums, nombre d'événements, agrégats, positions) et expliquer les écarts.

Un **event sourcing** bien fait stocke les événements comme source de vérité et reconstruit les vues par projection ; c'est puissant pour l'audit et le replay, coûteux en stockage et en discipline de schéma. Pour les ticks, le journal brut + des tables dérivées versionnées offre un bon compromis.

### Qualité : six dimensions, une quarantaine

| Dimension | Question | Exemple de règle |
|---|---|---|
| **Complétude** | Champs obligatoires présents, aucune journée manquante ? | `event_id`, `venue`, `exchange_ts` non nuls |
| **Validité** | Types, plages, enums respectés ? | `price > 0`, `quantity > 0`, `side ∈ {B,S,N}` |
| **Unicité** | Pas de doublon d'`event_id` ? | Déduplication par `event_id` |
| **Fraîcheur** | Âge par rapport à l'événement ? | `receive_ts - exchange_ts` sous seuil |
| **Cohérence** | Séquences continues, spread non croisé ? | Contrôles du carnet du module 3 |
| **Exactitude** | Correspond à une source de référence ? | Échantillon contre un relevé de la venue |

Chaque règle a un identifiant, une expression exécutable, une sévérité (`warn`, `reject`, `quarantine`) et une action documentée. Les violations ne sont **jamais supprimées silencieusement** : elles partent en **quarantaine** avec le message brut, la règle et le contexte (topic, partition, offset, timestamp). Pour une anomalie non bloquante, on **flague** l'événement plutôt que de l'écarter, pour ne pas fausser volumes et VWAP sans le documenter.

### VWAP et agrégats : définition avant calcul

Le **VWAP** est `Σ(prix × quantité) / Σ(quantité)` sur un ensemble d'événements et une fenêtre donnés. Il faut préciser : les types d'événements inclus (trades exécutés uniquement, quotes, enchères…), la fenêtre (session, horaire, glissante, par instrument), les filtres (devise, venue, blocs, corrections), la source et l'unité de prix. Un VWAP calculé sur des **quotes** mesure un prix moyen affiché, pas un prix exécutable ; ne le compare pas directement à un VWAP de trades.

| Variante | Événements | Usage | Piège |
|---|---|---|---|
| VWAP session | Trades de la journée | Benchmark de participation | Horaires de session et enchères à définir |
| VWAP fenêtré | Trades sur N minutes | Suivi intraday | Fenêtre glissante et bords de journée |
| VWAP venue | Trades d'une seule venue | Comparaison de qualité | Fragmentation non représentée |
| VWAP consolidé | Trades multi-venues | Référence globale | Doublons inter-venues, latence |
| Midpoint VWAP | Quotes mid | Microstructure | Pas un prix exécutable |
| TWAP | Prix moyen temporel | Exécution régulière | Ignore le volume, biais directionnel |

Choisis le **timestamp de rattachement** : événementiel (`exchange_ts`) pour refléter le marché, ou réception (`receive_ts`) pour mesurer ce que ton système a vu. Les deux donnent des VWAP différents en cas de latence. Documente les **trades tardifs** (*late reports*), **corrections** et **annulations** : un trade corrigé remplace-t-il l'ancien, est-il réintégré ou exclu ? Sans politique explicite, deux calculs du même VWAP divergent.

Les données de marché sont des **séries temporelles irrégulières** : événements en rafale ou hors ordre. Les agrégats (OHLCV, VWAP minute) doivent distinguer **temps événementiel** (venue) et **temps de traitement** (ingestion). Utilise des **watermarks** ou une tolérance pour décider qu'une fenêtre est complète, et permets son recalcul si un événement tardif arrive. Stocke en UTC, convertis à l'affichage, avec un calendrier de marché explicite (sessions, demi-journées, fériés, changements d'heure).

---

## 5.6 Gouvernance : schéma, lineage, rétention, coût

- **Registre de schémas** : compatibilité *backward* (nouveau lecteur lit les anciens), *forward* (ancien lecteur lit les nouveaux), *full* (les deux). En pratique : ajouter des champs optionnels avec défaut, ne pas supprimer sans dépréciation, ne pas changer le type d'un champ existant, versionner les enums de façon additive.
- **Lineage** : relie chaque table à ses sources, transformations et versions de code. D'où vient ce chiffre, quel changement l'a affecté, que rejouer après correction ?
- **Catalogue** : propriétaire, schéma, sensibilité, fréquence, SLO, contacts. Classe, minimise et trace l'accès aux données ; une donnée de marché peut révéler positions ou stratégies et mérite le même contrôle d'accès.
- **Coût** : dépend du volume brut, de la compression, de la réplication, des index, des snapshots et des lectures. Réduis-le par compression (zstd), partitionnement (pruning), déduplication, **compaction des petits fichiers** et **tiering** (chaud rapide, tiède objet, froid archive). Un archive mal indexé coûte plus cher en temps d'exploitation qu'en stockage.
- **Suppression prouvable** : politique, journal, vérification. Évite de dupliquer le même tick dans plusieurs couches ; lineage et catalogue indiquent quoi supprimer sans casser les dépendances.

---

## 5.7 TP 5 — Écrire, relire et agréger des ticks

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

**Résultat attendu** :

```text
lignes=5 partitions=['date=2026-12-24']
colonnes=[..., 'notional_cents']
AAPL: ticks=3 qty=350 vwap=100.1429
MSFT: ticks=2 qty=30 vwap=200.0667
```

Les valeurs exactes dépendent de la définition du VWAP et de la fenêtre.

### Travail demandé

1. Pourquoi un tick doit-il avoir un timestamp de **venue** et un timestamp de **réception** ? Lequel utiliser pour le VWAP ?
2. Ajoute un `event_id` et déduplique les ticks. Quelles garanties Kafka choisir ?
3. Le partitionnement par symbole crée des milliers de petits fichiers : alternatives et compromis ?
4. Un prix négatif et un timestamp futur apparaissent : où placer les contrôles (producteur, consommateur, stockage, requête) ?
5. Pourquoi le VWAP calculé sur des ticks de trade diffère-t-il d'un VWAP calculé sur des quotes ?

### Complément — déduplication, quarantaine et VWAP reproductible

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

**Lecture** : `E1` est dédoublonné sur `event_id`, `E3` et `E4` sont rejetés pour prix et quantité invalides, `E5` pour timestamp futur. Le calcul sur les seuls événements valides donne un VWAP reproductible ; en production, la quarantaine est **persistée** avec le motif et le message brut, et la règle « timestamp futur » utilise une **tolérance d'horloge** explicite plutôt qu'une égalité stricte.

| Étape | Ce qu'elle fait | Attendu | Piège |
|---|---|---|---|
| Normalisation | Prix en cents, `notional_cents = prix_cents × quantité` | Colonne `notional_cents` | Calcul en flottant, perte d'exactitude |
| Partitionnement | Écrit sous `date=AAAA-MM-JJ` | `lignes=5`, `partitions=['date=2026-12-24']` | Partitionner par tick ou par seconde |
| Écriture Parquet | Fichier immuable, schéma et types explicites | Cinq lignes relues sans perte | Modifier le fichier sur place |
| Relecture filtrée | Ne lit que colonnes et partitions utiles | Mêmes ticks | Lire tout le fichier sans besoin |
| Agrégat VWAP | `Σ(prix × qté) / Σ(qté)` par symbole | `AAPL: 100.1429`, `MSFT: 200.0667` | Définir la fenêtre après coup, oublier les doublons, arrondir trop tôt |
| Qualité / quarantaine | Rejette prix, quantité, timestamp, doublon | Invalides isolés, compteurs | Supprimer une ligne silencieusement |
| Rejeu | Relit avec même code et même version de schéma | Résultat identique | Dépendre de l'ordre d'arrivée ou de l'heure locale |

**Dépannage** : Parquet illisible → version de schéma, type incompatible, fichier corrompu, partition sans fichier. Doublons → identifiant absent, retry producteur, consommateur sans déduplication. VWAP faux → filtre d'événements incorrect, quantité nulle, unité de prix différente, fenêtre mal définie.

---

## 5.8 Pièges de production

- **Flottants pour les prix** : VWAP et notionnels non reproductibles ; entiers en ticks ou décimaux exacts.
- **Timezone ou unité implicite** : timestamps sans UTC, mélange ms/ns dans une même colonne ; documente et teste.
- **Tick sans identité** : sans `event_id` stable ni séquence, impossible de dédupliquer ou d'ordonner.
- **At-least-once sans déduplication** : retry producteur ou reprise consommateur ⇒ doubles comptages dans les volumes et VWAP.
- **Commit avant traitement** : perte silencieuse ; **commit après traitement non idempotent** : doublon. Choisis et rends le sink idempotent.
- **Exactly-once magique** : Kafka → Kafka avec transactions ≠ exactly-once de bout en bout vers un système externe.
- **Clients Kafka** : une clé trop grosse crée des partitions chaudes ; une clé absente répartit en *round-robin* et casse l'ordre par instrument.
- **Petits fichiers Parquet** : des milliers de micro-partitions écrasent les lectures ; compacte, partitionne par date, utilise des buckets.
- **Muter un Parquet en place** : l'immutabilité est la base du rejeu ; corrige par nouveaux fichiers/versions.
- **Rejeu dans la production** : pollue agrégats officiels et tables ; isole l'environnement de replay.
- **VWAP sans définition** : nature des événements, fenêtre, timestamp de rattachement, corrections et tardifs doivent être écrits noir sur blanc.

---

## 🧠 Vérifie ta compréhension

**1.** Quels champs minimaux composer un tick, et pourquoi `exchange_ts` et `receive_ts` sont-ils distincts ?

<details><summary>Voir la réponse</summary>

Schéma minimal : `schema_version`, `event_id`, `source`, `venue`, `instrument_id`, `symbol`, `event_type`, `exchange_ts`, `receive_ts` (et `process_ts` recommandé), `sequence`, `price` (entier en ticks), `quantity`, `side`, plus `order_id`/`trade_id` selon le type, `currency` et `payload_hash` en option. `exchange_ts` est l'heure de l'événement chez la venue ; `receive_ts` l'heure de réception locale. Les confondre interdit de mesurer la latence de transport, l'âge actionnable et de distinguer un marché lent d'un système lent.

</details>

**2.** Pourquoi Parquet est-il adapté au rejeu ? Quels sont ses pièges ?

<details><summary>Voir la réponse</summary>

Colonnaire et compressé (zstd, dictionary, RLE/delta), il permet la **projection de colonnes** et le **predicate pushdown** sur les métadonnées min/max par row group, et conserve un schéma explicite. Un fichier est **immuable** et versionné : parfait pour un journal de ticks rejouable. Pièges : pas d'ordre de lecture garanti (trier si nécessaire), petits fichiers si le partitionnement est trop fin, évolution de schéma non compatible (renommage, changement de type), métadonnées min/max peu utiles sur les chaînes à forte cardinalité.

</details>

**3.** Quelles garanties Kafka choisir pour un flux d'ordres et pour des ticks ? Explique `acks`, la réplication et l'idempotence.

<details><summary>Voir la réponse</summary>

Pour un flux d'ordres : durabilité maximale, `acks=all`, `replication.factor ≥ 3`, `min.insync.replicas ≥ 2`, idempotence producteur, et surtout une idempotence applicative forte par identifiant persistant côté consommateur/sink. Pour des ticks : producteur idempotent, consommation **at-least-once**, déduplication par `event_id` à l'écriture, contrôle des compteurs. `acks=1` peut perdre un message acquitté si le leader tombe avant réplication ; `enable.idempotence=true` supprime les doublons de retry producteur mais pas les doublons d'un sink externe ; l'exactly-once Kafka exige transactions et `read_committed` et s'arrête aux frontières Kafka.

</details>

**4.** Pourquoi les petits fichiers sont-ils un problème, et quelles alternatives au partitionnement par symbole ?

<details><summary>Voir la réponse</summary>

Chaque fichier ajoute des métadonnées, des appels d'ouverture et du coût de planification ; des milliers de micro-partitions rendent les lectures globales lentes et l'overhead dépasse les données. Alternatives : partitionner par **date** (éventuellement + heure ou hash), garder le symbole comme colonne triée/filtrée avec statistiques, utiliser des **buckets** pour répartir le parallélisme, et **compacter** périodiquement les petits fichiers (formats de table type Iceberg/Delta pour gérer la compaction).

</details>

**5.** Comment documenter un VWAP pour qu'il soit reproductible ?

<details><summary>Voir la réponse</summary>

Il faut écrire : la formule `Σ(prix × quantité) / Σ(quantité)`, le type d'événements inclus (trades exécutés, quotes, enchères…), la fenêtre (session, minute, glissante), les filtres (venue, devise, blocs, corrections/annulations, tardifs), le timestamp de rattachement (`exchange_ts` ou `receive_ts`), l'unité et l'arrondi, la source et la **version de schéma**, ainsi que la politique sur les doublons et les trades corrigés. Un VWAP sur quotes n'est pas comparable à un VWAP sur trades.

</details>

**6.** Que met-on en quarantaine et pourquoi ne pas supprimer silencieusement une ligne invalide ?

<details><summary>Voir la réponse</summary>

On met en quarantaine les enregistrements qui violent une règle : doublon d'`event_id`, prix ≤ 0, quantité ≤ 0, timestamp futur au-delà de la tolérance d'horloge, champs obligatoires manquants, type invalide. On conserve le message brut, la règle et le contexte (topic, partition, offset, timestamp). Supprimer silencieusement fausse volumes, VWAP et compteurs sans trace : impossible d'expliquer un écart, de corriger la cause racine ou de prouver l'intégrité.

</details>

**7.** Un même lot est réingéré dans Kafka : comment garantir que le VWAP ne double pas ?

<details><summary>Voir la réponse</summary>

En rendant l'écriture **idempotente** sur une clé stable : `event_id` unique (ou tuple `venue + symbole + séquence + type`), contrainte de clé primaire ou upsert côté sink/base, et déduplication par `event_id` avant agrégation. On surveille les compteurs d'événements et les doublons ; le test de replay doit donner exactement le même VWAP que le calcul historique.

</details>

---

## ✅ Synthèse

- **Tick** = événement horodaté, versionné, typé : `schema_version`, `event_id`, source, venue, instrument, type, `exchange_ts` / `receive_ts`, séquence, prix **entier**, quantité, side. UTC, nanosecondes, unités documentées.
- **Parquet** = colonnaire, compressé, immuable, avec projection et predicate pushdown ; pièges : ordre non garanti, évolution cassante, petits fichiers.
- **Partitionnement** par date (ou date + venue / hash) ; éviter le partitionnement par symbole sur des milliers d'instruments ; compacter ; définir rétention et tiering.
- **Kafka** = journal partitionné ; la clé fixe la partition (ordre par instrument) ; `acks=all`, réplication ≥ 3, `min.insync.replicas ≥ 2`, idempotence producteur.
- **Garanties de bout en bout** : at-most-once / at-least-once / exactly-once Kafka ; pour les ticks, at-least-once + **déduplication par `event_id`**.
- **Rejeu déterministe** : journal brut, transformations déterministes, versions figées, isolation, contrôles de cohérence.
- **Qualité** : six dimensions, règles identifiées, sévérité, **quarantaine** persistée, jamais de suppression silencieuse.
- **VWAP** : définition écrite avant calcul (événements, fenêtre, timestamp, corrections, unité, arrondi) ; distinct du VWAP sur quotes ; watermarks pour événements tardifs.
- **Gouvernance** : registre de schémas, lineage, catalogue, accès et rétention prouvables.
- **TP 5** : `lignes=5`, `partitions=['date=2026-12-24']`, `AAPL vwap=100.1429`, `MSFT vwap=200.0667` ; complément avec quarantaine des doublons, prix, quantités et timestamp futur.

> **À retenir :** un tick est un **événement versionné et horodaté**. Le stockage doit préserver le schéma, la séquence et la source ; le streaming doit choisir explicitement ses garanties. Un agrégat n'est reproductible que si sa définition et ses filtres le sont.

> [← Module 4](05-module-4-order-entry-risk.md) · [Index](README.md) · [Module 6 →](07-module-6-temps-latence.md)
