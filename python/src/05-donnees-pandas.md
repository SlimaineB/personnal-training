# Module 5 : Données avec pandas (et alternatives)

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un pipeline de données fiable n'est pas une suite de `read_csv` et de `groupby` : c'est une chaîne avec un schéma explicite, une validation, une quarantaine des lignes invalides et des contrôles de volumes. pandas reste la bibliothèque tabulaire la plus productive pour quelques millions de lignes ; PyArrow et Parquet fournissent le stockage typé, Polars et DuckDB offrent des alternatives paresseuses ou SQL. Ce chapitre condense le module 5 : types, copies, jointures, temps et architecture de pipeline.

## 2. L'intuition

> **À retenir** : un DataFrame a un schéma, et un dtype `object` cache lenteur et mémoire ; les types nullables et UTC évitent les conversions silencieuses ; copies et vues ne sont pas interchangeables ; `merge(validate=...)` et les contrôles de volumes empêchent les multiplications et disparitions de lignes ; le temps se stocke en UTC ; un pipeline fiable est validé, idempotent, observable et écrit atomiquement en Parquet.

## 3. La construction mentale

![Carte du chapitre : Module 5 : Données avec pandas (et alternatives)](assets/parcours/05-donnees-pandas.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **6.1 DataFrame, dtypes et mémoire**
- **6.2 Sélection, copies, jointures et agrégats**
- **6.3 Temps, fuseaux et journées de 23 ou 25 heures**
- **6.4 Parquet, alternatives et pipeline idempotent**

## 4. Le mécanisme réel

### 6.1 DataFrame, dtypes et mémoire

Un **DataFrame** est un tableau étiqueté : lignes, colonnes nommées, un **dtype** par colonne et un **Index** qui identifie les lignes. Une **Series** est une colonne étiquetée. pandas combine des tableaux NumPy contigus par colonne et un index aligné ; chaque colonne a un type unique, ce qui rend les opérations vectorielles rapides mais impose des conversions dès qu'une valeur ne rentre pas dans le dtype. Le dtype **`object`** stocke des pointeurs vers des objets Python : souple mais lent et imprévisible, il doit être converti dès la lecture.

Un `int64` coûte 8 octets par ligne, donc un million de lignes représente environ 8 Mo ; un `float64` également 8 Mo, un `bool` 1 octet. Une colonne `object` de chaînes stocke des pointeurs de 8 octets plus un en-tête d'environ 50 octets par chaîne distincte ou répétée : 100 000 chaînes répétées peuvent dépasser 5 Mo, tandis qu'une colonne **`category`** qui stocke des codes entiers et un dictionnaire de catégories descend vers 0,1 Mo. Le gain n'est pas que mémoire : les types numériques et catégoriels permettent aussi des comparaisons vectorisées et des statistiques Arrow.

Les **types nullables** (`Int64`, `Float64`, `boolean`, `string` avec `pd.NA`) distinguent une valeur d'une absence. En `int64` classique, un trou force la colonne en `float64` : `1` devient `1.0`, et les très grands entiers peuvent perdre de la précision au-delà de `2^53`. L'extension `Int64` conserve des entiers et une sentinelle `pd.NA`, dont la logique est à trois valeurs (`True`, `False`, inconnu) : une comparaison avec `pd.NA` renvoie `pd.NA`, pas `False`, et un masque ambigu peut lever une erreur dans un `if`. Décidez par colonne si l'absence est une erreur, une valeur à imputer ou une catégorie explicite (`"inconnu"`), puis appliquez `fillna` ou un rejet avant les agrégats.

À la lecture, imposez autant que possible les types : `pd.read_csv(path, dtype={"order_id": "string", "quantity": "Int64"}, parse_dates=["ordered_at"])`. Convertissez les dates en `datetime64[ns, UTC]`, les catégories répétitives en `category`, les montants en centimes entiers ou en `Decimal` selon le besoin. Ne laissez pas l'inférence décider des types financiers ou des dates : un CSV sans en-tête typé est déjà une dette. Pour les gros fichiers, `usecols`, `chunksize` et le format Parquet réduisent mémoire et temps.

### 6.2 Sélection, copies, jointures et agrégats

La sélection utilise `.loc` (étiquettes) et `.iloc` (positions). Une opération filtrée renvoie une **vue** qui partage les données ou une **copie** indépendante selon le cas ; pandas ne garantit pas que modifier une sous-sélection atteigne le DataFrame d'origine. Le `SettingWithCopyWarning` signale une chaîne d'affectation ambiguë, mais son absence ne prouve rien. La règle sûre : ne modifiez jamais une tranche filtrée sans `.copy()` explicite, ou mieux, créez une nouvelle colonne sur le DataFrame complet via `.assign()` ou une affectation avec masque `.loc[df["col"].isna(), "col"] = ...`. Les boucles `iterrows()` reconstruisent une Series par ligne, perdent les dtypes et sont typiquement des dizaines à des centaines de fois plus lentes qu'une opération vectorisée sur un million de lignes.

Une **jointure** (`merge`) rapproche deux tables sur une ou plusieurs clés. Précisez toujours `how` (`left`, `inner`, `outer`) et `validate` (`one_to_one`, `many_to_one`, `one_to_many`, `many_to_many`). Une jointure `many_to_many` non voulue multiplie les lignes et fausse les agrégats ; `validate="many_to_one"` vérifie que la table de droite n'a pas de doublon sur la clé et lève une erreur au lieu de dupliquer les commandes. Vérifiez aussi le nombre de lignes avant et après, et le taux d'appariement : un `inner join` qui perd silencieusement des lignes fait baisser les totaux sans erreur.

L'**alignement d'index** est un autre piège majeur : pandas n'apparie pas les Series par position mais par étiquette d'index. `s1 + s2` associe les valeurs de même étiquette et insère `NaN` quand une étiquette manque d'un côté ; deux Series issues de filtres différents peuvent donc produire des `NaN` sans erreur visible. Avant une soustraction ou une jointure, alignez explicitement avec `reindex`, vérifiez `index.is_unique`, et décidez si une clé absente vaut zéro ou signale une anomalie. Un index dupliqué peut provoquer une erreur ou un produit cartésien ; un `reset_index(drop=True)` après filtrage évite de traîner un vieil index incomplet.

Même vigilance pour `groupby`. Par défaut, les clés manquantes sont supprimées du résultat (`dropna=True`), et avec un dtype `category`, les catégories non observées ne créent pas de ligne sauf réglage explicite (`observed=True` ou `False` selon la version). Une région `NaN` peut disparaître du chiffre d'affaires sans avertissement : sur des lignes de 100, 200, 300 et 400 centimes dont la région de la ligne à 300 est manquante, la somme des groupes par défaut vaut 700 au lieu de 1000. Comparez donc toujours la somme des agrégats à la somme de la table source, et rendez `dropna=False` explicite lorsque l'absence compte.

Pour diagnostiquer un **écart de totaux**, procédez dans un ordre stable : vérifiez d'abord que le périmètre et les filtres sont identiques (bornes de dates, fuseau, statuts, devises), puis le nombre de lignes et l'unicité des clés avant jointure, puis les clés orphelines dans les deux sens. Une jointure externe avec `indicator=True` fait remonter les lignes présentes d'un seul côté ; une réagrégation du détail à la granularité de la référence puis une comparaison par `delta` localisent les écarts. Un `inner join` aurait fait disparaître l'orphelin ; une jointure externe le montre. Sur de gros volumes, faites ce diagnostic en SQL avec DuckDB ou l'entrepôt et ne rapatriez que les écarts.

### 6.3 Temps, fuseaux et journées de 23 ou 25 heures

Stockez les instants en **UTC** (`datetime64[ns, UTC]`) et convertissez vers le fuseau métier uniquement à l'affichage ou au découpage par jour local. Une journée civile en `Europe/Paris` ne dure pas toujours 24 heures : le passage à l'heure d'été supprime une heure (23 h le 29 mars 2026) et le retour à l'heure d'hiver en ajoute une (25 h le 25 octobre 2026). Si vous divisez un total quotidien par 86 400 secondes, vous surestimez ou sous-estimez le débit d'environ 4 % ces jours-là ; pour un SLA ou une facturation horaire, calculez la durée réelle entre les bornes converties en UTC.

Un événement à `23:30 UTC` le 24 décembre appartient au 25 décembre en heure de Paris (UTC+1) : grouper sur la date UTC déplace les ventes de fin de soirée vers le mauvais jour. À l'inverse, pour un agrégat « journée du magasin », fixez explicitement le fuseau métier et documentez le traitement des bornes. Attention aux heures locales ambiguës lors du retour à l'heure d'hiver : `02:30` peut exister deux fois (`fold=0` ou `1`), tandis qu'une heure locale peut être inexistante au printemps. Les conversions coûtent du CPU : utilisez `.dt.tz_convert(...)` sur la colonne entière plutôt qu'une boucle Python ligne par ligne.

### 6.4 Parquet, alternatives et pipeline idempotent

**Parquet** est un format colonnaire typé et compressé, capable de lire seulement les colonnes nécessaires ; les statistiques par bloc permettent le *predicate pushdown* (le moteur évite de lire les blocs qui ne peuvent pas correspondre au filtre). PyArrow fournit les types (`int64`, `string`, `timestamp[ns, tz=UTC]`, `decimal128`) et permet de contrôler le schéma à l'écriture. Préférez Parquet au CSV pour les données intermédiaires et les archives. Pour un stockage partitionné, écrivez dans un fichier temporaire du même répertoire, fermez-le, puis renommez atomiquement (`os.replace`) ou publiez un manifeste pointant la version complète : un lecteur ne doit jamais voir une partition tronquée.

**Polars** propose des expressions paresseuses (`scan_parquet`, `filter`, `group_by`, `collect`) et un moteur multi-thread, sans index ni pièges de copies de pandas. **DuckDB** exécute du SQL analytique embarqué sur des fichiers Parquet ou CSV et s'intègre bien avec pandas via Arrow. Le choix dépend de la taille, de l'écosystème et des compétences : pandas reste très productif pour quelques millions de lignes ; Polars ou DuckDB réduisent mémoire et temps sur des volumes plus importants ou des pipelines paresseux. Ne réécrivez pas un pipeline pandas qui tient largement en mémoire uniquement pour la mode ; mesurez.

Un pipeline fiable suit toujours les mêmes étapes : lire la source brute sans la modifier ; valider chaque ligne avec Pydantic ou un schéma explicite et envoyer les rejets en **quarantaine** avec un motif et un identifiant de lot ; normaliser (devises, dates UTC, unités, noms de colonnes) et dédupliquer selon une clé métier documentée ; transformer en tables analytiques avec jointures validées et règles testées ; écrire en Parquet dans une partition datée via un fichier temporaire et un renommage atomique ; contrôler volumes, schéma, unicité, totaux, fraîcheur et taux de rejet. Un pipeline **idempotent** relancé sur le même lot ne double pas les lignes et ne corrompt pas les agrégats : utilisez des clés uniques, des partitions par date, des remplacements de partition et des contrôles de doublons. Un pipeline silencieux qui perd 30 % des lignes est plus dangereux qu'un pipeline qui échoue ; comptez les lignes lues, valides, rejetées et la durée à chaque étape.

Un **data contract** rend attendus explicites entre producteur et consommateur : colonnes obligatoires, types, unités, nullabilité, valeurs autorisées, clé primaire, propriétaire. Documentez-le (YAML, modèle Pydantic, tableau de bord) et testez-le en CI. Les tests de pipeline couvrent cas nominaux, lignes invalides, doublons, valeurs nulles, fuseaux et changements de schéma (colonne ajoutée, renommée, supprimée) ; un pipeline qui échoue sur une colonne renommée vaut mieux qu'un pipeline qui produit des zéros.

**Pièges** : lire un CSV sans types ni dates ; stocker de l'argent en `float` ; modifier une sous-sélection sans `.copy()` ; faire un `inner join` sans vérifier les lignes perdues ; oublier `dropna=False` dans un `groupby` ; grouper sur la date UTC au lieu de la date métier ; relancer un pipeline qui ajoute les mêmes lignes. Le réflexe : schéma explicite, validation à l'entrée, quarantaine motivée, jointures validées, écriture atomique, contrôles de conservation des totaux.

## 5. L'application

**Objectifs du chapitre**

- Concevoir un pipeline de données avec un schéma explicite, une étape de validation et une quarantaine des lignes invalides.
- Maîtriser les opérations pandas essentielles : types, index, sélection, nettoyage, jointures, agrégations et séries temporelles.
- Éviter les pièges de performance et de sémantique : copies/views, `iterrows`, types objet, valeurs manquantes, jointures silencieuses.
- Écrire et relire des fichiers Parquet avec PyArrow, et situer Polars et DuckDB comme alternatives.
- Réaliser le TP 5 : ETL pandas avec validation Pydantic, agrégation et stockage Parquet.

**Mise en pratique guidée**

- **5.3 TP 5 : ETL pandas, validation Pydantic et Parquet** — lire un CSV de commandes, valider chaque ligne, agréger le chiffre d'affaires en euros, écrire et relire un Parquet.

## 6. La vérification

1. Pourquoi une colonne `object` est-elle problématique dans pandas ?
2. Quelle différence entre une copie et une vue, et comment éviter les modifications involontaires ?
3. Pourquoi une jointure `many_to_many` peut-elle fausser un agrégat ?
4. Quels avantages apporte Parquet par rapport à CSV ?
5. Pourquoi un pipeline doit-il être idempotent, et comment le garantir ?

> **À retenir**
> Un pipeline de données solide repose sur un **schéma explicite**, une **validation aux frontières**, une **quarantaine des rejets**, des **transformations déterministes** et un **stockage typé** comme Parquet. pandas est excellent pour prototyper et traiter des tables moyennes ; Polars et DuckDB sont des alternatives à considérer dès que le volume, la mémoire ou le besoin de SQL le justifient.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Concevoir un pipeline de données avec un schéma explicite, une étape de validation et une quarantaine des lignes invalides.
> - Maîtriser les opérations pandas essentielles : types, index, sélection, nettoyage, jointures, agrégations et séries temporelles.
> - Éviter les pièges de performance et de sémantique : copies/views, `iterrows`, types objet, valeurs manquantes, jointures silencieuses.
> - Écrire et relire des fichiers Parquet avec PyArrow, et situer Polars et DuckDB comme alternatives.
> - Réaliser le TP 5 : ETL pandas avec validation Pydantic, agrégation et stockage Parquet.

**Durée** : 5 h · **Prérequis** : modules 2 à 4, notions de tableaux et de SQL · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 2 à 4 ; savoir manipuler une liste et un dictionnaire, écrire une fonction Python, lire une requête SQL simple (`SELECT`, `WHERE`, `GROUP BY`, `JOIN`) et comprendre qu'une date stockée sans fuseau est ambiguë. Vous devez aussi avoir déjà ouvert un CSV dans un tableur ou avec `csv.DictReader` et suivi un en-tête de colonnes.

Vocabulaire à fixer avant de manipuler pandas :

- **DataFrame / Series / Index** : un DataFrame est un tableau à colonnes nommées et typées ; une Series est une colonne étiquetée ; l'Index identifie les lignes. Un DataFrame combine des tableaux NumPy contigus par colonne et un index aligné.
- **Dtype** : type de stockage d'une colonne (`int64`, `float64`, `string`, `category`, `datetime64[ns, UTC]`, `object`). Il détermine la mémoire, les opérations possibles et le traitement des valeurs manquantes.
- **`object`** : dtype fourre-tout qui stocke des pointeurs vers des objets Python. Souple mais lent et imprévisible ; à convertir en type précis dès la lecture.
- **Type nullable** : type qui distingue une valeur d'une absence (`Int64`, `boolean`, `string` avec `pd.NA`). En `int64` classique, une valeur manquante force la colonne en `float64` et transforme les entiers en flottants.
- **Vue / copie** : une vue partage les données avec le DataFrame parent ; une copie est indépendante. Une opération de sélection peut produire l'un ou l'autre selon le cas ; ne modifiez jamais une sous-sélection sans `.copy()` explicite ou, mieux, créez une nouvelle colonne sur la table complète.
- **Vectorisation** : appliquer une opération à toute une colonne en code natif plutôt qu'avec une boucle Python ligne par ligne (`iterrows`). C'est le principal levier de performance.
- **Jointure** : `merge` rapproche deux tables sur une ou plusieurs clés. Précisez `how` (`left`, `inner`, `outer`) et `validate` (`many_to_one`, `one_to_one`...). Une jointure `many_to_many` non voulue multiplie les lignes.
- **Agrégation / granularité** : `groupby` transforme plusieurs lignes en une ligne par groupe. La granularité est la clé utilisée (`region`, `date`) ; un agrégat qui change de granularité doit expliquer les lignes perdues ou ajoutées.
- **Quarantaine** : table ou fichier qui reçoit les lignes invalides avec un motif (champ, règle, ligne d'origine) au lieu de les supprimer silencieusement.
- **Idempotence** : relancer le même lot sur les mêmes entrées produit le même résultat sans doubler les lignes ni corrompre les agrégats.
- **Parquet / partition** : format colonnaire typé et compressé, capable de lire seulement les colonnes nécessaires. Une partition est un sous-dossier identifié par une valeur (`date=2026-12-01/`) ; une écriture doit passer par un fichier temporaire et un renommage atomique.
- **UTC / fuseau local** : un instant est stocké en UTC ; une journée métier dans un fuseau comme `Europe/Paris` peut durer 23 ou 25 heures lors des changements d'heure.

**Analogie** : un pipeline de données est une **chaîne de montage avec un contrôle qualité à chaque poste**. L'ingestion reçoit des pièces brutes (CSV, JSON, Parquet) ; la validation trie ce qui passe de ce qui part au rebut avec une étiquette ; la transformation assemble des tables ; le stockage emballe en Parquet ; le contrôle final compare les compteurs d'entrée et de sortie. Si le rebut disparaît sans étiquette, les totaux baissent et personne ne sait pourquoi.

```text
source brute (CSV/JSON/API)
        │
        ▼
 ingestion ──▶ lignes brutes (types incertains)
        │
        ▼
 validation Pydantic ──┬─▶ rejets + motif ──▶ quarantaine
        │              │
        ▼              └─▶ compteurs (lus, valides, rejetés)
 normalisation (devises, dates UTC, unités, doublons)
        │
        ▼
 transformation (jointures validées, groupby, agrégats)
        │
        ▼
 écriture atomique Parquet (partition + manifeste)
        │
        ▼
 contrôles : volumes, schéma, unicité, totaux, fraîcheur, seuil de rejet
```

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

**Lecture pas à pas du bloc pandas.** Ce script construit deux petites tables puis en dérive une table enrichie :

1. `orders = pd.DataFrame({...})` : chaque clé du dictionnaire devient une colonne ; les listes sont alignées par position pour créer les lignes. Les types sont inférés (`int64` pour `quantity`, `object` pour les chaînes). Sur de vraies données, ne laissez pas l'inférence décider des types financiers ou des dates.
2. `customers = pd.DataFrame({...})` : la table de référence des clients, avec `customer_id` comme clé candidate. Elle ne contient qu'une ligne par client, ce qui permettra une jointure `many_to_one`.
3. `orders.assign(revenue_cents=..., region=...)` : construit un **nouveau** DataFrame avec les colonnes existantes plus les colonnes calculées. La multiplication `orders["quantity"] * orders["unit_price_cents"]` est vectorisée : les deux Series sont alignées sur leur index et multipliées en bloc, pas ligne par ligne. `region` devient la version majuscule via `.str.upper()`. L'ancien `orders` n'est pas modifié, ce qui évite les vues ambiguës.
4. `orders.groupby("region", as_index=False)` : crée un objet de regroupement ; `as_index=False` garde la région comme colonne au lieu de la mettre en index. `.agg(orders=("order_id", "nunique"), revenue_cents=("revenue_cents", "sum"))` produit une ligne par région avec deux mesures nommées. `sort_values(..., ascending=False)` trie les groupes par chiffre d'affaires décroissant.
5. `orders.merge(customers[...], on="customer_id", how="left", validate="many_to_one")` : chaque commande conserve sa ligne et reçoit le `segment` du client. `how="left"` garantit qu'aucune commande n'est perdue si le client manque ; le segment serait alors `NaN`. `validate="many_to_one"` vérifie que la table de droite n'a pas de doublon sur `customer_id` : sinon `merge` lève une erreur au lieu de multiplier les commandes.
6. `.to_dict("records")` : convertit uniquement les colonnes sélectionnées en liste de dictionnaires. Sur un gros DataFrame, cette conversion matérialise des objets Python ; réservez-la à l'affichage ou à un petit résultat.

**À observer** : remplacez `validate="many_to_one"` par `validate="many_to_many"` et dupliquez une ligne client : le nombre de lignes augmente. Ajoutez une ligne avec `region=None` et faites un `groupby` sans `dropna=False` : sa commande disparaît du total. Ces deux essais sont le meilleur début de débogage d'un écart de chiffre d'affaires.

### 5.1.1 Pourquoi les types et les copies changent la mémoire et les résultats

Un DataFrame pandas est un ensemble de tableaux NumPy alignés sur un index : chaque colonne a un dtype unique et occupe un bloc contigu, ce qui rend les opérations vectorielles rapides mais impose des conversions dès qu'une valeur ne rentre pas dans le dtype. Un `int64` coûte 8 octets par ligne, donc 1 million de lignes ≈ 8 Mo ; un `float64` également 8 Mo ; un `bool` 1 octet. Une colonne `object` ne stocke que des pointeurs (8 octets par ligne) vers des objets Python : chaque chaîne a son propre en-tête d'environ 50 octets, si bien que 100 000 chaînes répétées peuvent dépasser 5 Mo alors qu'une colonne `category` qui stocke des codes entiers et un dictionnaire de catégories descend vers 0,1 Mo. La différence n'est pas qu'une question de mémoire : `category` et les dtypes numériques permettent aussi les comparaisons vectorisées et les statistiques Arrow.

```python
import pandas as pd

texts = pd.Series(["EU"] * 100_000)
category = texts.astype("category")
print(f"object_bytes={texts.memory_usage(deep=True)}")
print(f"category_bytes={category.memory_usage(deep=True)}")
plain = pd.Series([1, None, 3], dtype="float64")
nullable = plain.astype("Int64")
print(f"float_dtype={plain.dtype} valeurs={plain.tolist()}")
print(f"nullable_dtype={nullable.dtype} valeurs={nullable.tolist()}")
```

La gestion des valeurs manquantes découle du dtype. Un entier avec un trou devient `float64` par défaut, donc `1` devient `1.0` et les très grands entiers peuvent perdre de la précision au-delà de 2^53 ; l'extension `Int64` conserve des entiers et une sentinelle `pd.NA`. La sémantique de `NA` est en trois valeurs (`True`, `False`, inconnu) : une comparaison avec `pd.NA` ne renvoie pas `False` mais `pd.NA`, et une condition contenant `NA` peut lever une erreur dans un `if` ou un masque ambigu. Décidez donc par colonne si l'absence est une erreur, une valeur à imputer ou une catégorie explicite, et appliquez `fillna` ou un filtre de rejet avant les agrégats. `groupby` ignore les clés manquantes par défaut (`dropna=True`) : un `NaN` dans la région fait disparaître des lignes du total sans erreur, ce qui est une cause classique d'écart de chiffre d'affaires.

Pour les copies et les vues, retenez le modèle mental suivant : une sélection peut renvoyer une vue partageant le bloc de données ou une copie, selon le type d'indexation et l'opération ; pandas ne garantit pas que vous puissiez modifier une sous-sélection en place. Le `SettingWithCopyWarning` signale une chaîne d'affectation ambiguë, mais son absence ne prouve pas que la modification atteint le DataFrame d'origine. La règle sûre est de ne jamais modifier une tranche filtrée sans `.copy()` explicite, ou mieux de produire une nouvelle colonne sur le DataFrame complet via `.assign()` ou le remplacement d'une colonne avec un masque `.loc[df["colonne"].isna(), "colonne"] = ...`. Les boucles `iterrows()` reconstruisent une `Series` par ligne et perdent le dtype de la colonne ; sur 1 million de lignes, elles sont typiquement des dizaines à des centaines de fois plus lentes qu'une opération vectorisée.

### 5.1.2 Alignement d'index, clés manquantes et agrégats silencieusement amputés

pandas n'opère pas sur des positions pour les `Series` mais sur les **étiquettes d'index** : `s1 + s2` apparie les valeurs portant la même étiquette, pas la même position, et insère `NaN` quand une étiquette manque d'un côté. Deux `Series` issues de filtres différents peuvent donc être désordonnées ou incomplètes sans erreur visible ; le résultat contient des `NaN` qui se propagent dans les sommes suivantes. Avant une soustraction ou une jointure, alignez explicitement avec `reindex`, vérifiez l'unicité de l'index (`index.is_unique`) et décidez si une clé absente doit valoir zéro ou signaler une anomalie. Les index dupliqués sont encore plus traîtres : certaines opérations lèvent une erreur de réindexation, d'autres produisent un produit cartésien de lignes. Un `reset_index(drop=True)` après un filtrage évite de traîner un vieil index incomplet par erreur.

Même logique côté `groupby` : par défaut, les clés manquantes sont supprimées du résultat (`dropna=True`), et avec un dtype `category`, les catégories non observées ne créent pas de ligne sauf `observed=False` (ou `True` selon la version). Une région `NaN` peut ainsi disparaître d'un chiffre d'affaires sans avertissement : le total agrégé baisse alors que les lignes existent. Rendez le comportement explicite dans le code (`dropna=False`, `observed=True`, puis contrôle du nombre de lignes) et comparez toujours la somme des agrégats à la somme de la table source.

```python
import pandas as pd

orders = pd.Series([1000, 2000], index=["o1", "o2"])
payments = pd.Series([2000, 1000, 500], index=["o2", "o1", "o3"])
naive = orders - payments
aligned = orders.reindex(payments.index, fill_value=0) - payments
print(f"index_brut={naive.to_dict()}")
print(f"index_aligne={aligned.to_dict()}")

rows = pd.DataFrame({
    "region": ["EU", "EU", None, "US"],
    "amount_cents": [100, 200, 300, 400],
})
print(f"total_source={int(rows['amount_cents'].sum())}")
print(f"total_groupby_defaut={int(rows.groupby('region')['amount_cents'].sum().sum())}")
print(f"groupby_avec_na={rows.groupby('region', dropna=False)['amount_cents'].sum().to_dict()}")
```

Le deuxième bloc illustre l'écart `1000` contre `700` : 300 centimes ont disparu du `groupby` par défaut. Ce type de perte silencieuse est plus difficile à détecter qu'une exception ; intégrez systématiquement un contrôle de conservation des totaux entre entrée et sortie d'agrégation.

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

### 5.2.1 Diagnostiquer un écart de totaux entre deux tables

Un écart de total n'est presque jamais un bug de `sum` : c'est une différence de périmètre ou de granularité. Procédez dans un ordre stable qui isole les causes plutôt que de comparer les sommes globales. Vérifiez d'abord que le motif de filtre est le même (bornes de dates incluses/exclues, fuseau, statuts, pays), puis le nombre de lignes à chaque étape et l'unicité de la clé avant toute jointure. Une jointure `many_to_one` validée garantit qu'une ligne de gauche n'est pas multipliée, mais une clé en double à droite la fait échouer explicitement, ce qui vaut mieux qu'un doublement silencieux. Ensuite contrôlez les clés orphelines dans les deux sens : une ligne de commande dont la commande n'existe pas, ou une commande sans ligne, doit apparaître comme un écart d'appariement et non disparaître dans un `inner join`. Enfin, regardez les types et les arrondis (centimes vs euros, `float` vs `int`), les devises mélangées et les lignes nulles supprimées par un agrégat.

Le script ci-dessous fait cette réconciliation en réagrégeant d'abord la table de détail à la granularité de la table de référence, puis en comparant les deux avec une jointure externe et un indicateur. La ligne orpheline `o4` remonte avec un écart de -500, exactement là où un `inner join` l'aurait fait disparaître. En production, encapsulez ce contrôle dans une fonction qui retourne un rapport (clés manquantes, doublons, deltas au-delà d'une tolérance) et testez-le avec un jeu contenant volontairement un orphelin et un montant faux.

```python
import pandas as pd

orders = pd.DataFrame({"order_id": ["o1", "o2", "o3"], "revenue_cents": [1000, 2000, 3000]})
lines = pd.DataFrame({
    "order_id": ["o1", "o1", "o2", "o3", "o4"],
    "amount_cents": [400, 600, 2000, 3000, 500],
})
line_totals = lines.groupby("order_id", as_index=False)["amount_cents"].sum()
joined = orders.merge(line_totals, on="order_id", how="outer", indicator=True)
joined["delta_cents"] = joined["revenue_cents"].fillna(0) - joined["amount_cents"].fillna(0)
print(f"lignes={len(joined)} hors_appariement={int((joined['_merge'] != 'both').sum())}")
print(joined.loc[joined["delta_cents"] != 0, ["order_id", "delta_cents"]].to_dict("records"))
```

Sur de gros volumes, ce diagnostic se fait idéalement en SQL (DuckDB ou moteur de l'entrepôt) avec des `GROUP BY` et des `FULL OUTER JOIN`, et seuls les écarts sont rapatriés dans pandas pour l'enquête. Gardez le même ordre de tri ou triez explicitement les résultats avant comparaison : comparer deux agrégats dont l'ordre des clés diffère produit des faux écarts dans un diff naïf.

### 5.2.2 Temps, fuseaux et journées de 23 ou 25 heures

Stockez les instants en UTC (`datetime64[ns, UTC]`) et convertissez vers le fuseau métier uniquement au moment de l'affichage ou du découpage par jour local. Une journée civile en `Europe/Paris` ne dure pas toujours 24 heures : le passage à l'heure d'été supprime une heure (23 h le 29 mars 2026) et le retour à l'heure d'hiver en ajoute une (25 h le 25 octobre 2026). Si vous divisez un total quotidien par 86 400 secondes, vous surestimez ou sous-estimez le débit de 4 % environ ces jours-là ; pour un SLA ou une facturation horaire, calculez la durée réelle entre les bornes converties en UTC. De même, un événement à `23:30 UTC` le 24 décembre appartient au 25 décembre en heure de Paris (UTC+1) : grouper sur la date UTC déplace les ventes de fin de soirée vers le mauvais jour.

Attention aux heures locales ambiguës lors du retour à l'heure d'hiver (02:30 peut exister deux fois, `fold=0` ou `1`) et inexistantes au printemps. Pour les agrégats, le découpage se fait en général sur l'instant UTC puis conversion de la clé de jour ; pour une règle métier « journée du magasin », fixez explicitement le fuseau et documentez le traitement des heures limites. Les opérations de conversion coûtent du CPU : convertissez une colonne entière avec `.dt.tz_convert(...)` plutôt que ligne par ligne dans une boucle Python.

```python
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

paris = ZoneInfo("Europe/Paris")
spring_start = datetime(2026, 3, 29, 0, tzinfo=paris).astimezone(timezone.utc)
spring_end = datetime(2026, 3, 30, 0, tzinfo=paris).astimezone(timezone.utc)
fall_start = datetime(2026, 10, 25, 0, tzinfo=paris).astimezone(timezone.utc)
fall_end = datetime(2026, 10, 26, 0, tzinfo=paris).astimezone(timezone.utc)
instant = datetime(2026, 12, 24, 23, 30, tzinfo=timezone.utc)
local = instant.astimezone(paris)
print(f"printemps_h={(spring_end - spring_start) / timedelta(hours=1):.0f}")
print(f"automne_h={(fall_end - fall_start) / timedelta(hours=1):.0f}")
print(f"date_utc={instant.date()} date_locale={local.date()} heure_locale={local:%H:%M}")
```

> **Erreur de débutant** : modifier une sous-sélection pandas sans `.copy()` (`SettingWithCopyWarning`), faire un `inner join` sans vérifier qu'aucune ligne ne disparaît, stocker de l'argent en `float`, lire un CSV sans types ni dates, ou relancer un pipeline qui ajoute les mêmes lignes une seconde fois. Lisez avec des dtypes explicites, validez `how` et `validate` dans `merge`, travaillez en centimes ou `Decimal`, et rendez chaque écriture idempotente.

> **En production / DevOps** : matérialisez un data contract (types, unités, clés, nullabilité), envoyez les lignes invalides en quarantaine avec leur motif, comptez les volumes avant/après chaque étape et écrivez Parquet dans un fichier temporaire puis `os.replace` pour éviter une partition tronquée. Convertissez les dates en UTC, partitionnez par date métier et vérifiez unicité, totaux et fraîcheur avant de publier une partition.

> **À savoir expliquer** : la différence entre vue et copie dans pandas, pourquoi un type nullable évite de transformer un entier en flottant, pourquoi un `groupby` change la granularité, pourquoi un `inner join` peut faire baisser les totaux sans erreur, et pourquoi une écriture atomique est nécessaire dans un pipeline relancé.

## 5.3 TP 5 : ETL pandas, validation Pydantic et Parquet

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

**Lecture pas à pas du TP et ce qu'il faut observer** :

- **Création du CSV** : `csv.DictWriter` écrit l'en-tête puis chaque dictionnaire. Les dates et montants sont volontairement exportés comme chaînes ; c'est la validation qui les convertira. `line_no` commence à 2 parce que la ligne 1 est l'en-tête : vérifiez cette convention avant de citer des numéros de ligne à un utilisateur.
- **Validation ligne par ligne** : `RawOrder.model_validate(row)` applique le schéma. La ligne `o4` est rejetée sur `quantity` (`0` viole `gt=0`) ; la ligne `o5` est rejetée sur `currency` (`"GBP"` ne satisfait pas `Literal["EUR", "USD"]`). `exc.errors()[0]["loc"][0]` est le premier champ fautif ; le TP actuel perd les autres erreurs de la ligne, ce que le travail demandé invite à corriger en parcourant `errors()`. Le CSV est converti en chaînes par `DictReader`, donc Pydantic en mode laxiste convertit `"2"` en `2` et `"2026-12-01"` en `date` ; en mode strict, il faudra un parseur explicite.
- **DataFrame et dates** : `pd.DataFrame([model.model_dump() for model in valid])` construit la table uniquement à partir des lignes valides. `pd.to_datetime(df["ordered_at"], utc=True)` transforme les dates en `datetime64[ns, UTC]` : l'instant est stocké en UTC, l'affichage local sera une conversion ultérieure.
- **Montants et conversion** : `revenue_cents` est un entier (quantité × prix unitaire en centimes). Le taux est mappé sur `currency`, multiplié, arrondi (`.round()`) puis forcé en `int64`. L'arrondi au centime est ici appliqué **après** la conversion ; une règle métier peut vouloir un entier exact par ligne. Pour le calcul attendu : `2 × 1290 EUR = 2580`, `1 × 9900 USD × 0,92 = 9108`, `3 × 1500 USD × 0,92 = 4140`, total `15828` centimes d'euro, soit `158,28 EUR`. Pourquoi `round()` sur un flottant est ici un choix à surveiller : `9900 * 0.92 = 9108.0`, mais d'autres taux produisent des `.5` ou des erreurs binaires ; pour un système financier, utilisez `Decimal` ou des entiers et documentez l'arrondi.
- **Agrégation** : `groupby("region")` produit une ligne par région présente parmi les lignes valides. `nunique` compte les commandes distinctes ; `sum` additionne les montants. L'ordre est rendu déterministe avec `sort_values("region")`, ce qui permet une comparaison stable dans un test. Ici `EU=11688` (`2580 + 9108`) et `US=4140`.
- **Parquet** : `df.to_parquet(parquet_path, index=False)` écrit les colonnes avec leurs types Arrow ; `index=False` évite d'ajouter l'index de pandas comme colonne. La relecture `pd.read_parquet` vérifie que le fichier est relisible, que le nombre de colonnes correspond et que la taille est non nulle. Un Parquet valide ne prouve pas encore que les totaux sont corrects : c'est le rôle des contrôles de volume et de somme.
- **Quarantaine et seuil** : le travail demandé 1 exige un fichier avec au moins `line_no`, `order_id` et motif ; le travail 5 exige un échec si le taux de rejet dépasse un seuil. Le choix de 10 % est un exemple : en production, fixez-le selon la tolérance métier et le taux historique, testez-le avec un lot normal et un lot volontairement dégradé, et journalisez le nombre de lignes lues/valides/rejetées.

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
<!-- DETAIL:FIN -->
