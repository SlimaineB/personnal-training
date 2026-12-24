# Module 5 — Données avec pandas (et alternatives)

> **Objectifs**
>
> - Concevoir un pipeline de données avec un schéma explicite, une étape de validation et une quarantaine des lignes invalides.
> - Maîtriser les opérations pandas essentielles : types, index, sélection, nettoyage, jointures, agrégations et séries temporelles.
> - Éviter les pièges de performance et de sémantique : copies/views, `iterrows`, types objet, valeurs manquantes, jointures silencieuses.
> - Écrire et relire des fichiers Parquet avec PyArrow, et situer Polars et DuckDB comme alternatives.
> - Réaliser le TP 5 : ETL pandas avec validation Pydantic, agrégation et stockage Parquet.

**Durée** : 5 h · **Prérequis** : modules 2 à 4, notions de tableaux et de SQL · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

Un **DataFrame** est un tableau étiqueté : lignes, colonnes nommées, types par colonne et index. pandas est la bibliothèque historique de manipulation tabulaire en Python ; Polars propose une API paresseuse et multi-thread avec des expressions explicites ; DuckDB offre du SQL analytique embarqué sur des fichiers Parquet/CSV ; PyArrow fournit le format colonnaire et le format Parquet, devenu standard pour stocker des données analytiques. Le choix dépend de la taille, de l'écosystème, des compétences et du besoin de SQL ou de streaming. Pour des tables de quelques millions de lignes, pandas reste très productif ; pour des volumes plus importants ou des pipelines paresseux, Polars ou DuckDB peuvent réduire la mémoire et accélérer les traitements.

Un pipeline de données fiable distingue **ingestion**, **validation**, **transformation**, **stockage** et **contrôle**. L'ingestion lit des sources hétérogènes (CSV, JSON, API, Parquet) sans supposer leur propreté. La validation applique un schéma et des règles métier, sépare les lignes valides des lignes rejetées avec un motif, et échoue explicitement si le taux d'erreur dépasse un seuil. La transformation produit des tables dérivées déterministes ; le stockage écrit dans un format typé et compressé (souvent Parquet) avec une convention de nommage et de partition ; le contrôle vérifie volumes, fraîcheur, unicité, plage de valeurs et cohérence entre tables.

La **qualité des données** n'est pas un contrôle a posteriori : elle se conçoit. Définissez pour chaque colonne son type, son unité (centimes vs euros, UTC vs local), sa nullabilité, ses valeurs autorisées, sa clé primaire et son propriétaire. Un DataFrame sans schéma est une dette : une colonne `amount` peut contenir des euros, des centimes, des chaînes vides ou `NaN` sans que rien ne le signale. Le **data contract** est la version explicite de ces attentes entre le producteur et le consommateur ; il peut être documenté en YAML, validé par Pydantic et testé en CI.

Un pipeline doit être **idempotent** : relancer le traitement d'un même lot ne doit pas doubler les lignes ni corrompre les agrégats. Pour cela, utilisez des clés uniques, des partitions par date, des écritures atomiques (fichier temporaire puis renommage), des suppressions/remplacements de partition et des contrôles de doublons. Notez aussi l'**observabilité** du pipeline : nombre de lignes lues, valides, rejetées, durée, taille des fichiers, fraîcheur de la dernière partition. Un pipeline silencieux qui perd 30 % des lignes est plus dangereux qu'un pipeline qui échoue.

## 5.1 pandas : types, sélection et pièges

Lisez avec des types explicites quand c'est possible : `pd.read_csv(path, dtype={"order_id": "string", "quantity": "Int64"})`, `parse_dates=["ordered_at"]`. Les types nullable (`Int64`, `Float64`, `boolean`, `string`) gèrent les valeurs manquantes sans transformer un entier en flottant. Les colonnes `object` sont un fourre-tout lent et imprévisible : convertissez les dates en `datetime64[ns, UTC]`, les catégories en `category` si elles sont répétitives, les montants en entiers de centimes ou `Decimal` selon le besoin. Pour les montants financiers, évitez les flottants pour les calculs exacts : utilisez des centimes entiers ou `Decimal`.

La sélection utilise `.loc` (étiquettes) et `.iloc` (positions). Une opération filtrée renvoie une **copie** ou une **vue** selon le cas ; modifier une vue produit un `SettingWithCopyWarning` et un comportement surprenant. Utilisez `.copy()` quand vous modifiez un sous-ensemble, ou mieux, créez une nouvelle colonne sur le DataFrame complet avec une expression vectorisée. Les boucles `iterrows()` sont lentes et perdent les types ; préférez les opérations vectorielles, `map`, `assign`, `merge`, `groupby` et, pour les cas complexes, une fonction appliquée sur des tableaux NumPy ou une conversion en Polars/DuckDB.

Les opérations clés :

```python
import pandas as pd

orders = pd.DataFrame({
    "order_id": ["o1", "o2", "o3"],
    "customer_id": ["c1", "c2", "c1"],
    "region": ["eu", "us", "eu"],
    "quantity": [2, 1, 3],
    "unit_price_cents": [1290, 9900, 1500],
})
customers = pd.DataFrame({
    "customer_id": ["c1", "c2"],
    "segment": ["fidele", "nouveau"],
})

orders = orders.assign(
    revenue_cents=orders["quantity"] * orders["unit_price_cents"],
    region=orders["region"].str.upper(),
)
by_region = (
    orders.groupby("region", as_index=False)
    .agg(orders=("order_id", "nunique"), revenue_cents=("revenue_cents", "sum"))
    .sort_values("revenue_cents", ascending=False)
)
enriched = orders.merge(
    customers[["customer_id", "segment"]],
    on="customer_id",
    how="left",
    validate="many_to_one",
)
print(enriched[["order_id", "segment", "revenue_cents"]].to_dict("records"))
```

**Jointures** : précisez `how` (`left`, `inner`, `outer`), `validate` (`one_to_one`, `many_to_one`, etc.) et vérifiez le nombre de lignes avant/après. Une jointure `many_to_many` non intentionnelle multiplie les lignes et fausse les agrégats. **Valeurs manquantes** : `NaN`, `None`, `pd.NA` et `NaT` se comportent différemment selon les types ; décidez si une valeur manquante est une erreur, une valeur à imputer ou une catégorie (`"inconnu"`). **Temps** : stockez en UTC, convertissez à l'affichage, attention aux changements d'heure et aux fuseaux lors des agrégations quotidiennes. **Index** : un index par défaut `RangeIndex` est souvent préférable après lecture ; réservez l'index à des accès par étiquette ou des séries temporelles, et réinitialisez-le avant d'écrire en Parquet.

**Performance** : profilez avant d'optimiser. Les gros gains viennent du choix des types, de la réduction des colonnes lues (`usecols`), du chargement par morceaux (`chunksize`), de la vectorisation, du filtrage précoce et du format Parquet au lieu de CSV. `pd.eval`/`query` peuvent aider sur de grandes expressions, mais restent moins lisibles ; mesurez. Attention à `df.copy()` massif et aux conversions `object -> string` coûteuses. Pour les données qui ne tiennent pas en mémoire, Polars en mode `scan_parquet` + `collect`, DuckDB en SQL ou un moteur distribué (Spark, Dask) sont plus adaptés.

## 5.2 Polars, DuckDB, Parquet et architecture de pipeline

**Polars** utilise des expressions paresseuses (`pl.scan_parquet(...).filter(...).group_by(...).collect()`) et un moteur multi-thread. Il évite les index et les pièges de copies de pandas ; son API est différente mais très lisible pour les transformations analytiques. **DuckDB** exécute du SQL sur des fichiers locaux (`SELECT region, sum(...) FROM 'orders/*.parquet' GROUP BY region`) et s'intègre bien avec pandas via Arrow. **Parquet** stocke les colonnes avec leurs types, compressées, avec des statistiques qui permettent le *predicate pushdown* ; préférez-le au CSV pour les données intermédiaires et les archives. `PyArrow` fournit les types (`int64`, `string`, `timestamp[ns, tz=UTC]`, `decimal128`) et permet de contrôler le schéma à l'écriture.

Un pipeline typique :

1. **Lire** la source brute sans la modifier, en conservant le fichier original (ou sa référence) pour l'audit.
2. **Valider** chaque ligne avec un modèle Pydantic ou un schéma explicite ; séparer les rejets dans une table de quarantaine avec le motif et l'identifiant de lot.
3. **Normaliser** (devises, dates, unités, noms de colonnes) et **dédupliquer** selon une clé métier et un ordre de priorité documenté.
4. **Transformer** en tables analytiques (faits, dimensions, agrégats) avec des jointures validées et des règles métier testées.
5. **Écrire** en Parquet dans une partition (`date=YYYY-MM-DD/`) via un fichier temporaire et un renommage atomique ; mettre à jour un manifeste ou une table de contrôle.
6. **Contrôler** les volumes, la fraîcheur, les schémas et les agrégats ; alerter si le taux de rejet ou la variation dépasse un seuil.

Pour les **contrats de données**, définissez les colonnes obligatoires, les types, les plages, les valeurs autorisées, l'unicité et les règles de qualité. Les tests de pipeline doivent couvrir les cas normaux, les lignes invalides, les doublons, les valeurs nulles, les fuseaux horaires et les changements de schéma (colonne ajoutée, renommée, supprimée). Un pipeline qui échoue sur une colonne renommée est préférable à un pipeline qui produit silencieusement des zéros.

## 5.3 TP 5 — ETL pandas, validation Pydantic et Parquet

**Objectif** : lire un CSV de commandes, valider chaque ligne, agréger le chiffre d'affaires en euros, écrire et relire un Parquet.

```python
from __future__ import annotations

import csv
import tempfile
from datetime import date
from pathlib import Path
from typing import Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class RawOrder(BaseModel):
    model_config = ConfigDict(extra="forbid")

    order_id: str = Field(min_length=1)
    customer_id: str = Field(min_length=1)
    region: Literal["EU", "US", "APAC"]
    category: Literal["books", "electronics", "home"]
    quantity: int = Field(gt=0)
    unit_price_cents: int = Field(ge=0)
    currency: Literal["EUR", "USD"]
    ordered_at: date


rows = [
    {"order_id": "o1", "customer_id": "c1", "region": "EU", "category": "books", "quantity": 2, "unit_price_cents": 1290, "currency": "EUR", "ordered_at": "2026-12-01"},
    {"order_id": "o2", "customer_id": "c2", "region": "EU", "category": "electronics", "quantity": 1, "unit_price_cents": 9900, "currency": "USD", "ordered_at": "2026-12-02"},
    {"order_id": "o3", "customer_id": "c3", "region": "US", "category": "books", "quantity": 3, "unit_price_cents": 1500, "currency": "USD", "ordered_at": "2026-12-02"},
    {"order_id": "o4", "customer_id": "c4", "region": "US", "category": "home", "quantity": 0, "unit_price_cents": 4500, "currency": "USD", "ordered_at": "2026-12-03"},
    {"order_id": "o5", "customer_id": "c5", "region": "APAC", "category": "home", "quantity": 1, "unit_price_cents": 4500, "currency": "GBP", "ordered_at": "2026-12-03"},
]

with tempfile.TemporaryDirectory() as tmp:
    tmp_path = Path(tmp)
    csv_path = tmp_path / "orders.csv"
    parquet_path = tmp_path / "orders.parquet"

    with csv_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    valid: list[RawOrder] = []
    rejected: list[tuple[int, str]] = []
    with csv_path.open(newline="", encoding="utf-8") as handle:
        for line_no, row in enumerate(csv.DictReader(handle), start=2):
            try:
                valid.append(RawOrder.model_validate(row))
            except ValidationError as exc:
                rejected.append((line_no, exc.errors()[0]["loc"][0]))

    df = pd.DataFrame([model.model_dump() for model in valid])
    df["ordered_at"] = pd.to_datetime(df["ordered_at"], utc=True)
    df["revenue_cents"] = df["quantity"] * df["unit_price_cents"]
    rates = {"EUR": 1.0, "USD": 0.92}
    df["revenue_eur_cents"] = (
        df["revenue_cents"] * df["currency"].map(rates)
    ).round().astype("int64")

    by_region = (
        df.groupby("region", as_index=False)
        .agg(orders=("order_id", "nunique"), revenue_eur_cents=("revenue_eur_cents", "sum"))
        .sort_values("region")
    )
    df.to_parquet(parquet_path, index=False, engine="pyarrow")
    reloaded = pd.read_parquet(parquet_path, engine="pyarrow")
    region_summary = ",".join(
        f"{row.region}:{int(row.revenue_eur_cents)}" for row in by_region.itertuples()
    )
    print(f"lignes={len(reloaded)} invalides={len(rejected)} rejets={rejected}")
    print(f"total_eur_cents={int(df['revenue_eur_cents'].sum())}")
    print(f"par_region={region_summary}")
    print(f"parquet_ok={parquet_path.stat().st_size > 0 and len(reloaded.columns) == len(df.columns)}")
```

**Travail demandé** :

1. Pourquoi la ligne `o4` et la ligne `o5` sont-elles rejetées ? Ajoutez un fichier de quarantaine CSV contenant l'identifiant de ligne, l'identifiant de commande et le motif d'erreur.
2. Ajoutez une colonne `ordered_month` et un contrôle d'unicité sur `order_id` ; que se passe-t-il si un doublon arrive ?
3. Remplacez le taux de change fixe par une table de taux chargée depuis un fichier ou un modèle Pydantic ; comment testez-vous les arrondis ?
4. Réécrivez l'agrégation avec Polars ou DuckDB (au choix) et comparez le code, la lisibilité et le résultat.
5. Ajoutez un contrôle de qualité : si le taux de rejet dépasse 10 %, le pipeline doit échouer avec un message explicite. Quel seuil choisiriez-vous en production et pourquoi ?

**Résultat attendu** : `lignes=3 invalides=2 rejets=[(5, 'quantity'), (6, 'currency')]`, `total_eur_cents=15828`, `par_region=EU:11688,US:4140`, `parquet_ok=True`. Les rejets pointent la première erreur de chaque ligne ; pour un rapport complet, parcourez toutes les erreurs de `ValidationError`. Le total correspond à 2 × 12,90 EUR + 99,00 USD × 0,92 + 3 × 15,00 USD × 0,92 = 158,28 EUR.

### Dépannage

- **`SettingWithCopyWarning`** : vous modifiez une vue ; faites `.copy()` ou utilisez `.assign()` sur le DataFrame complet.
- **Les montants sont faux** : vérifiez l'unité (centimes vs euros) et le type (float vs int) ; les flottants binaires ne représentent pas exactement les décimales.
- **Parquet échoue sur une colonne `object` hétérogène** : convertissez les colonnes en types Arrow explicites (`string`, `int64`, `timestamp[ns, tz=UTC]`) avant l'écriture.
- **Un fichier CSV a un BOM ou un séparateur différent** : lisez avec `encoding="utf-8-sig"` et `sep=";"` si nécessaire, et validez les noms de colonnes.

## 5.4 Quiz

1. Pourquoi une colonne `object` est-elle problématique dans pandas ?
2. Quelle différence entre une copie et une vue, et comment éviter les modifications involontaires ?
3. Pourquoi une jointure `many_to_many` peut-elle fausser un agrégat ?
4. Quels avantages apporte Parquet par rapport à CSV ?
5. Pourquoi un pipeline doit-il être idempotent, et comment le garantir ?

> **À retenir**
> Un pipeline de données solide repose sur un **schéma explicite**, une **validation aux frontières**, une **quarantaine des rejets**, des **transformations déterministes** et un **stockage typé** comme Parquet. pandas est excellent pour prototyper et traiter des tables moyennes ; Polars et DuckDB sont des alternatives à considérer dès que le volume, la mémoire ou le besoin de SQL le justifient.
