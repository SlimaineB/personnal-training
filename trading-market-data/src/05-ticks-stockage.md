# Module 5 — Stockage et traitement des ticks

> **Objectifs**
>
> - Concevoir un schéma de tick data stable, versionné et rejouable.
> - Choisir un format et un partitionnement adaptés au volume, à la latence et aux requêtes.
> - Comprendre les garanties de Kafka, du batch et du streaming, et les pièges de la réconciliation.
> - Réaliser le TP 5 : écrire des ticks en Parquet, les relire et calculer un VWAP.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 4, pandas/Parquet · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

Un **tick** est un événement de marché horodaté : trade, mise à jour de carnet, statut, référence. Un schéma minimal contient : venue, symbole, type d'événement, timestamp de venue, timestamp de réception, séquence, prix, quantité, side, identifiant d'événement et version de schéma. Les timestamps doivent avoir une timezone explicite (UTC) et une unité documentée (nanosecondes, microsecondes ou millisecondes). Un tick sans séquence ni source est difficile à dédupliquer et à rejouer.

**Parquet** est un format colonnaire compressé, adapté au stockage analytique et au rejeu. Il préserve un schéma, supporte les types nullable et se partitionne par date, venue ou symbole. Le partitionnement améliore les requêtes mais multiplie les petits fichiers ; évitez les partitions trop fines. La compression (zstd, snappy) réduit le coût de stockage mais ajoute du CPU au moment de l'écriture/lecture. Un fichier Parquet doit être **immutable** et versionné ; les mises à jour se font par nouveaux fichiers ou tables transactionnelles.

**Kafka** est un journal distribué adapté au streaming et au replay. Les garanties dépendent de la configuration : `acks`, réplication, idempotence du producteur, transactions, et sémantique de consommation. « Exactly-once » n'est pas magique : il faut un identifiant d'événement, une déduplication et une gestion des offsets. Un consommateur qui commit avant de traiter peut perdre des données ; un consommateur qui traite avant de commit peut dupliquer. Choisissez explicitement at-least-once ou exactly-once et testez les pannes.

## 5.1 Schéma, qualité et rejeu

La **qualité** des données est un contrôle de premier ordre : séquences, doublons, prix nuls, quantités négatives, timestamps dans le futur, gaps, incohérences de symbole. Un pipeline qui stocke tout sans validation stocke aussi les erreurs. Ajoutez des métriques de qualité et un quarantine pour les événements rejetés.

Le **VWAP** (*Volume-Weighted Average Price*) est la moyenne des prix pondérée par les quantités : `Σ(prix × quantité) / Σ(quantité)`. Il sert de référence d'exécution, mais il dépend de la fenêtre, de la source et du type d'événement. Documentez la définition et les filtres.

## 5.2 TP 5 — Écrire, relire et agréger des ticks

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
