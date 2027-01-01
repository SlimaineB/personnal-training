# Annexe E : Corrigés des TP, ateliers et examen

<!-- ESSENTIEL:DEBUT -->
## En bref

Les corrigés donnent les résultats attendus et les points clés d'analyse.
- Pour les exercices ouverts, plusieurs réponses sont acceptables si elles sont justifiées, cohérentes avec les définitions et mesurables.
- Les scripts des modules 1 à 10 sont exécutables avec Python 3.10 et les dépendances indiquées dans le cours. **Résultats du script** :

## Parcours du chapitre

- E.1 TP 1 : Projet uv et CLI minimale
- E.2 TP 2 : Contrats typés et protocoles
- E.3 TP 3 : Domaine commande et lignes de commande
- E.4 TP 4 : Valider des événements JSON
- E.5 TP 5 : ETL pandas, validation et Parquet
- E.6 TP 6 : Suite de tests, qualité et CI
- E.7 Atelier 6 : CLI configurée, erreurs et journalisation
- E.8 Atelier 7 : Téléchargements concurrents bornés
- E.9 Atelier 9 : Durcir les entrées et profiler
- E.10 Atelier final : Pipeline de bout en bout
- E.11 Examen final : Corrigé
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Les corrigés donnent les résultats attendus et les points clés d'analyse.
- Pour les exercices ouverts, plusieurs réponses sont acceptables si elles sont justifiées, cohérentes avec les définitions et mesurables.
- Les scripts des modules 1 à 10 sont exécutables avec Python 3.10 et les dépendances indiquées dans le cours.


## E.1 TP 1 : Projet uv et CLI minimale

**Résultats du script** :

```text
{"title": "relire le code", "priority": 1, "done": false}
{"title": "ecrire les tests", "priority": 3, "done": false}
```

**Points clés** :

1. `uv init --package --python 3.12 task-cli` crée le paquet `src/task_cli/`, `pyproject.toml`, `.python-version`, un `[build-system]` et un script d'exemple.
    - `uv add --dev ruff pyright pytest` met à jour `pyproject.toml`, `uv.lock` et l'environnement.

2. `[project.scripts] task-cli = "task_cli.cli:main"` expose la commande :
    - `uv run task-cli ...` exécute le paquet installé en mode éditable.
    - `.venv/` ne doit pas être versionné
    - `uv.lock` doit l'être.

3. `Task` est une dataclass gelée et à slots : immuable, sans `__dict__`, sérialisable avec `asdict`.
    - `argparse` valide les choix de priorité et fournit une aide.

4. La démo par défaut permet d'exécuter le bloc sans arguments :
    - Dans un vrai CLI, `main()` lit `sys.argv[1:]` et ne contient pas de valeur par défaut de démonstration.

5. Vérifications : `uv lock --check` retourne 0, `uv run ruff check .` et `uv run pyright` ne signalent rien, et la wheel produite par `uv build` s'installe dans un environnement neuf.


## E.2 TP 2 : Contrats typés et protocoles

**Résultats** :

```text
total=2730
par_statut={'pending': 450, 'paid': 2280, 'cancelled': 0}
erreur_attendue=amount_cents doit être positif
```

**Analyse attendue** :

1. Le total vaut `1290 + 450 + 990 = 2730` centimes.
    - Les montants par statut sont `pending = 450`, `paid = 1290 + 990 = 2280`, `cancelled = 0`.
    - `parse_order` rejette un `amount_cents <= 0` en levant une erreur explicite.

2. `apply_discount(order, percent)` vérifie `0 <= percent <= 100`, calcule le nouveau total avec un arrondi documenté et retourne `replace(order, amount_cents=...)`
    - L'original reste inchangé.

3. `FileRepository` n'hérite pas de `MemoryRepository` : il implémente `save` et `get` avec les bonnes signatures.
    - Le typage structurel de `Protocol` fait qu'il est accepté partout où `Repository[Order]` est attendu.
    - On peut tester la logique avec un faux dépôt en mémoire sans toucher au disque.

4. Retourner un `TypedDict` ou une dataclass `ParseError` oblige l'appelant à traiter explicitement le cas d'erreur :
    - C'est adapté au traitement par lot où l'on veut accumuler les erreurs.
    - Lever une exception est plus direct pour une CLI qui doit échouer vite.
    - Les deux compromis doivent être testés
    - Ne jamais retourner `None` sans documenter.

5. Les trois tests couvrent le cas nominal, le montant négatif et le statut inconnu.
    - Le typeur vérifie la cohérence des annotations et des protocoles
    - Les tests vérifient les invariants à l'exécution, les messages et le comportement de parsing.


## E.3 TP 3 : Domaine commande et lignes de commande

**Résultats** :

```text
total=6000 lignes=3
total_remise=5400 coupon=pct-10
origine_inchangee=True
erreur_attendue=quantite doit etre positive
```

**Analyse attendue** :

1. `with_discount` construit une nouvelle commande avec `replace` :
    - `order` reste inchangée car `frozen=True` interdit toute réaffectation et la méthode ne mute pas la liste.
    - `coupon` change uniquement sur la nouvelle instance.
    - Pour une vraie immutabilité profonde, `lines` est un `tuple`, pas une `list`.

2. `add_line(line)` vérifie qu'aucune ligne ne porte déjà le même `sku`, puis retourne `replace(self, lines=self.lines + (line,))` :
    - Elle lève une erreur métier si le SKU est dupliqué.

3. `quantity_total` est une propriété calculée (`sum(line.quantity for line in self.lines)`) :
    - `summary()` formate les informations utiles sans exposer la structure interne brute.

4. Un objet `Discount(kind: Literal["percent", "fixed"], value: int)` valide ses invariants dans `__post_init__` (`0 <= percent <= 100`, `fixed >= 0`).
    - La remise s'applique au total ou par ligne selon une règle documentée
    - Les arrondis doivent être testés sur des cas limites (0 %, 100 %, montant impair).

5. `Order` ne doit pas devenir un modèle Pydantic par défaut.
    - Pour l'API, créez un modèle de réponse explicite (ou une fonction `to_response`) qui expose les champs publics, arrondit les montants et versionne le schéma
    - Ne sérialisez pas directement les champs internes.


## E.4 TP 4 : Valider des événements JSON

**Résultats** :

```text
commande=cmd-1042 devise=EUR total=3030
erreurs=3 locs=['currency', 'items.0.extra', 'items.0.quantity']
evenements=PaymentEvent,RefundEvent
json_schema_champs=4
```

**Analyse attendue** :

1. `" eur "` est normalisé par le validateur `mode="before"` (`strip().upper()`), avant la validation `Literal`.
    - Sans ce validateur, `" eur "` échouerait car `Literal` est sensible à la casse et aux espaces.

2. Ajoutez `pattern=r"^[A-Z0-9-]+$"` sur `sku` et `coupon: str | None = Field(default=None, max_length=32)`.
    - Le JSON Schema contient la contrainte `pattern`, `maxLength` et le champ optionnel
    - Vérifiez-le avec `model_json_schema()`.

3. Utilisez `event_id: str = Field(alias="eventId")` et `order_id: str = Field(alias="orderId")`, avec `populate_by_name=True` pour accepter aussi les noms Python en entrée.
    - En sortie, `model_dump()` utilise `order_id` par défaut
    - `by_alias=True` produirait `orderId`.
    - Le nom de sortie se choisit explicitement avec `serialization_alias`.

4. `CancelledEvent` possède `kind: Literal["cancelled"]` et `reason: str` obligatoire.
    - Un `kind` inconnu lève une `ValidationError` de type `union_tag_not_found`/`union_tag_invalid` avec un `loc` pointant le champ discriminant et la liste des tags attendus.

5. `parse_orders` parcourt les lignes, ignore les lignes vides, appelle `model_validate_json`, collecte les modèles valides et, pour chaque `ValidationError`, ajoute un rapport `{ligne, erreurs}` sans interrompre le lot.
    - Les erreurs JSON mal formées sont aussi des `ValidationError` (`json_invalid`).


## E.5 TP 5 : ETL pandas, validation et Parquet

**Résultats** :

```text
lignes=3 invalides=2 rejets=[(5, 'quantity'), (6, 'currency')]
total_eur_cents=15828
par_region=EU:11688,US:4140
parquet_ok=True
```

**Analyse attendue** :

1. `o4` est rejetée car `quantity = 0` viole `gt=0` :
    - `o5` est rejetée car `currency = "GBP"` n'appartient pas à `{"EUR", "USD"}`.
    - Les lignes 5 et 6 correspondent au numéro de ligne du CSV en comptant l'en-tête.

2. Calcul : `o1 = 2 × 1290 = 2580` centimes EUR :
    - `o2 = 9900 × 0,92 = 9108`
    - `o3 = 4500 × 0,92 = 4140`
    - Total `= 15828`.
    - Par région : `EU = 2580 + 9108 = 11688`, `US = 4140`.
    - Aucune ligne valide pour `APAC`.

3. Écrivez un CSV de quarantaine avec les colonnes `ligne`, `order_id`, `champ`, `motif`.
    - Pour un rapport complet, parcourez `exc.errors()` au lieu de ne prendre que la première erreur
    - Conservez l'identifiant du lot pour l'audit.

4. `ordered_month` s'obtient avec `df["ordered_at"].dt.strftime("%Y-%m")`.
    - Pour les doublons, deux politiques sont possibles : échouer explicitement (plus sûr pour les paiements) ou dédupliquer après tri selon une règle documentée (par exemple garder l'événement le plus récent).
    - Testez les deux cas.

5. Un taux de rejet de 2/5 = 40 % doit faire échouer le pipeline si le seuil est 10 %.
    - En production, un seuil unique n'a pas de sens : pour des données financières, un rejet inattendu peut être critique
    - Pour une source bruitée, on tolère un seuil et on alerte sur la dérive.
    - Configurez le seuil par source et testez-le.


## E.6 TP 6 : Suite de tests, qualité et CI

**Résultat** :

```text
ok=True tests=6 echecs=0
```

**Analyse attendue** :

1. Regrouper des assertions dans un même test garde le contexte et réduit le coût de mise en place :
    - `subTest` exécute chaque cas séparément, continue après un échec et affiche le cas fautif, ce qui est utile pour les boucles de paramètres.

2. Un total négatif doit lever `InvalidOrderError` :
    - Un grand entier est accepté par Python, mais si la valeur dépasse `int64` elle ne survivra pas à un stockage Parquet sans type adapté.
    - Un pourcentage flottant `10.0` passe la comparaison `0 <= percent <= 100` et produit un résultat flottant avec `//`
    - Il faut refuser les non-entiers (`isinstance(percent, int) and not isinstance(percent, bool)`) ou utiliser `Decimal` avec une règle d'arrondi explicite.

3. `pytest.mark.parametrize` donne des identifiants de cas lisibles, des rapports par ligne et des fixtures injectées :
    - `unittest` fournit des classes, `subTest` et une bibliothèque standard.
    - Le comportement doit rester identique
    - Ne mélangez pas les styles sans raison.

4. Le test d'intégration écrit un JSONL temporaire, appelle `main(["ingest", str(path)])`, capture `stdout`/`stderr` et vérifie le code de sortie et le résumé
    - Ajoutez le cas fichier absent et le cas fichier vide.
    - Utilisez un répertoire temporaire et nettoyez-le automatiquement.

5. Un seuil raisonnable est 80 % de couverture globale avec branches, et un seuil plus élevé (90 % ou plus) sur le domaine et la validation.
    - Pour une équipe de 5 personnes : CI sur chaque PR avec lint, typage et tests rapides
    - Tests d'intégration et build en nightly ou sur `main`
    - Publication sur tag protégé.
    - Gardez hors de pre-commit les tests lents, réseau/base, l'audit de dépendances complet et les tests de packaging.


## E.7 Atelier 6 : CLI configurée, erreurs et journalisation

**Résultat attendu** :

```text
{"rejets": 1, "valides": 2}
exit=0
exit_absent=1
```

Les logs JSON sont sur `stderr` : un `warning` avec `ligne=2` et `erreurs=1`, un `info` avec `valides=2, rejets=1`, puis un `error` avec `code=INPUT_ERROR` pour le fichier absent.

**Analyse attendue** :

1. `stdout` porte le résultat machine redirigeable vers un fichier ou un pipe :
    - `stderr` porte les diagnostics.
    - Mélanger les deux casserait les consommateurs qui parsent `stdout`.

2. Le préfixe `ATELIER_` transforme `ATELIER_BATCH_SIZE` en `batch_size`.
    - Une valeur non entière ou négative fait échouer la validation au démarrage
    - L'application retourne un code d'usage et n'effectue aucun traitement.

3. Un formateur texte peut être choisi par `log_level` ou une variable dédiée :
    - Pour éviter les doublons, videz les handlers ou configurez uniquement le logger racine, et posez `propagate=False` sur le logger applicatif.

4. Une `NotFoundError` distincte permet un code de sortie différent (par exemple 3) et un message ciblé :
    - Documentez les codes dans `--help` et dans le README.

5. Testez `ingest` avec un `Mock` de logger, un fichier temporaire valide, vide, avec rejets, et un chemin absent :
    - Vérifiez le résumé, les appels de log et les exceptions.


## E.8 Atelier 7 : Téléchargements concurrents bornés

**Résultat attendu** :

```text
ok=['ok:o1', 'ok:o2', 'ok:o4']
echecs=['o3:timeout']
tentatives_o2=2
total_tentatives=5
```

**Analyse attendue** :

1. `o3` dépasse le timeout de 50 ms et le code ne retente pas les timeouts :
    - C'est un choix simplificateur.
    - En production, un timeout sur une lecture idempotente peut être retenté avec un budget et un backoff
    - Un timeout sur une écriture non idempotente ne doit être retenté qu'avec une clé d'idempotence.

2. Le backoff exponentiel avec jitter s'implémente avec `delay = min(cap, base * 2**attempt)` puis un aléa borné.
    - Pour tester sans fragilité, injectez une fonction `sleep` factice et un générateur aléatoire seedé, ou testez la formule séparément.

3. Une file bornée découple producteur et consommateur :
    - Quand le producteur va plus vite, il attend ou rejette selon la politique, ce qui évite une croissance mémoire et fournit une backpressure explicite.

4. Le temps total est proche du timeout de `o3`, pas de la somme des durées.
    - Le gain n'est pas linéaire à cause des limites de débit, du nombre de cœurs, des timeouts et du coût de coordination
    - Mesurez avec différentes limites.

5. `time.sleep` bloque la boucle et sérialise tout :
    - Remplacez par `await asyncio.sleep` ou, pour un appel bloquant réel, `await asyncio.to_thread(...)`.


## E.9 Atelier 9 : Durcir les entrées et profiler

**Résultat attendu** :

```text
chemin_ok=True
chemin_refuse_secret.txt=True
chemin_refuse_passwd=True
commande_ok=True
secret_masque=True
total=900000
egal_naif_optimise=True
profile_ok=True
mesure_ms=<variable>
```

**Analyse attendue** :

1. `safe_join` résout la racine et le chemin candidat, puis vérifie que le candidat est la racine ou l'un de ses descendants.
    - `../secret.txt` et `/etc/passwd` sortent de la racine.
    - Si la racine est un lien symbolique, `resolve()` suit le lien
    - Un lien interne pointant vers l'extérieur est également refusé car le candidat résolu sort de la racine.

2. `shell=True` avec une chaîne contenant une entrée utilisateur permet l'injection de métacaractères (`;`, `|`, `$()`).
    - Utilisez une liste d'arguments, `shell=False`, validez les valeurs et n'acceptez pas de commande arbitraire.

3. `yaml.safe_load` refuse les balises personnalisées dangereuses :
    - `pickle.loads` sur une source non fiable doit être refusé avant chargement.
    - Produisez une erreur métier explicite et journalisez la source sans le contenu sensible.

4. Un générateur ou un traitement par lots évite de matérialiser toute la table :
    - Pour 100 millions de lignes, utilisez Polars/DuckDB en flux ou un moteur distribué, avec des fichiers Parquet partitionnés, plutôt qu'un seul DataFrame en mémoire.

5. `cProfile` et `pstats` identifient les fonctions à `tottime`/`cumtime` élevés :
    - Confirmez avec `timeit`/`perf_counter` répété et `tracemalloc`/`memray` pour la mémoire.
    - Une optimisation n'est retenue que si le gain est mesuré et le code reste lisible.


## E.10 Atelier final : Pipeline de bout en bout

**Résultat attendu** :

```text
{"parquet_lignes": 3, "rejets": 1, "rejets_detail": [{"champ": "amount_cents", "ligne": 4}], "total_eur_cents": 15828, "valides": 3}
idempotent=True
```

**Analyse attendue** :

1. Dédoublonnez sur `event_id` après avoir défini une règle de priorité déterministe (par exemple conserver l'événement avec le `ordered_at` le plus récent, puis le plus grand `event_id` en cas d'égalité).
    - En cas de montants divergents, journalisez le conflit ou refusez le lot
    - Ne laissez pas l'ordre du fichier décider silencieusement.

2. Écrivez chaque partition dans un répertoire temporaire, vérifiez volumes et schéma, puis publiez un manifeste ou un marqueur de commit :
    - Les lecteurs ne lisent que les partitions référencées par le manifeste.
    - Un lot partiel n'est jamais visible.

3. Configurez `max_reject_rate` par source :
    - Si le taux dépasse le seuil, levez `PipelineError` avant de publier le lot.
    - Stockez les rejets dans une zone de quarantaine partitionnée (JSONL ou Parquet) avec ligne, charge utile ou hash, motif et identifiant de lot.

4. Le README doit contenir les commandes uv, les variables, le format d'entrée/sortie, les codes de sortie, les métriques et le rollback.
    - Les métriques minimales : taux de rejet, volume de lignes, durée, fraîcheur de la dernière partition, taille et cohérence des agrégats.

5. Risques typiques : absence de dédoublonnage, écriture non atomique, accumulation en mémoire, absence de timeout/retry HTTP, logs sans corrélation, schéma non versionné, dépendance manquante.
    - Améliorations : découper domaine/application/adaptateurs, externaliser la configuration, remplacer les listes par des générateurs, ajouter un manifeste et des contrôles de qualité.
    - Tests manquants : doublon, JSON invalide, fichier vide, échec partiel d'écriture, relecture Parquet et idempotence.


## E.11 Examen final : Corrigé

### Partie 1 : QCM (20 points)

| Question | Réponse | Justification courte |
|---|---|---|
| 1 | B | Le lockfile fige versions et hashes pour la reproductibilité. |
| 2 | C | `--locked` installe le lock et échoue s'il ne correspond plus à `pyproject.toml` ; `--frozen` ne vérifie pas sa fraîcheur. |
| 3 | D | Les annotations sont différées et stockées comme chaînes. |
| 4 | C | `Protocol` définit un contrat structurel sans héritage explicite. |
| 5 | D | `frozen` interdit la réaffectation, pas la mutation d'une liste contenue. |
| 6 | A | `model_validate_json()` parse et valide une chaîne JSON. |
| 7 | C | `mode="before"` reçoit la valeur brute avant validation. |
| 8 | B | `extra="forbid"` refuse les champs inconnus. |
| 9 | A | Le discriminant `Literal` sélectionne la variante et cible les erreurs. |
| 10 | A | Attention aux modifications d'une vue ou d'un sous-ensemble copié. |
| 11 | D | La jointure many-to-many multiplie les lignes et fausse les agrégats. |
| 12 | C | Parquet conserve le schéma, compresse et permet la lecture par colonnes. |
| 13 | D | `SecretStr` masque la valeur dans `repr` et les logs. |
| 14 | A | `stdout` pour les résultats machine, `stderr` pour les diagnostics. |
| 15 | B | `time.sleep` bloque la boucle d'événements. |
| 16 | B | Le sémaphore borne la concurrence et exerce une backpressure. |
| 17 | C | Seules les erreurs transitoires sont retentées, avec une borne. |
| 18 | D | La couverture mesure l'exécution, pas la qualité des assertions. |
| 19 | B | `pickle` peut exécuter du code arbitraire au chargement. |
| 20 | A | Les alertes doivent viser les symptômes qui affectent le SLO. |

### Partie 2 : Exercice 1 (20 points)

1. Commandes : `uv init --package --python 3.12 orders`, `uv add "pydantic>=2.7,<3"`, `uv add --dev pytest ruff mypy`, `uv lock`, `uv run orders --help`, `uv build`.
    - Le script `[project.scripts] orders = "orders.cli:main"` est déclaré dans `pyproject.toml`.
    - (5 pts)

2. `OrderRepository` est un `Protocol` avec `save` et `get`.
    - `register` interroge `get` : s'il existe, retourne `False`
    - Sinon `save` et retourne `True`.
    - On peut injecter un dépôt en mémoire dans les tests, sans base ni fichiers, et tester les deux branches.
    - (5 pts)

3. La dataclass est un conteneur de domaine léger avec invariants simples :
    - Pydantic parse, valide, normalise et sérialise des données externes.
    - (a) dataclass pour `Order`
    - (b) modèle Pydantic pour l'événement JSON, puis conversion explicite en `Order`.
    - (4 pts)

4. `@dataclass(frozen=True, slots=True)` avec `__post_init__` vérifiant `sku`, `quantity > 0`, `unit_price_cents >= 0` et propriété `total_cents`.
    - Piège : `frozen` ne gèle pas une liste interne
    - Utilisez des types immuables ou copiez défensivement.
    - (3 pts)

5. Options : `strict = true`, `disallow_untyped_defs = true`, `warn_unused_ignores = true`, `no_implicit_optional = true`.
    - Erreurs détectées : paramètres/retours non annotés, accès à `None` sans narrowing, incompatibilité de `Protocol` ou de types.
    - (3 pts)


### Partie 2 : Exercice 2 (20 points)

1. `LineItem` avec `alias="unitPriceCents"`, `quantity: int = Field(gt=0)`, `unit_price_cents: int = Field(ge=0, alias="unitPriceCents")` :
    - `OrderCreated` avec `event_id = Field(alias="eventId")`, `order_id = Field(alias="orderId")`, `currency: Literal["EUR", "USD"]`, `items: list[LineItem] = Field(min_length=1)`, `extra="forbid"` et validateur `before` qui normalise la devise.
    - (5 pts)

2. Trois erreurs : `extra` (champ inconnu à la racine), `items[1].quantity` (0 non > 0), `items[1].unit_price_cents` (-5 < 0).
    - `"eur"` est normalisé en `"EUR"` avant la validation `Literal`, donc aucune erreur de devise.
    - (4 pts)

3. `@model_validator(mode="after")` calcule la somme des `total_cents` et lève `ValueError` si elle dépasse 10 000 000.
    - Il doit être `after` car il a besoin des champs validés et typés
    - En `before`, les éléments ne sont pas encore garantis.
    - (4 pts)

4. `PaymentEvent(kind: Literal["payment"], ...)` et `RefundEvent(kind: Literal["refund"], ...)`, puis `Event = Annotated[PaymentEvent | RefundEvent, Field(discriminator="kind")]` et `TypeAdapter(list[Event])` pour la liste.
    - Un `kind` inconnu produit une erreur de tag d'union localisée sur `kind`, avec les tags attendus.
    - (4 pts)

5. Le modèle d'entrée peut contenir des champs internes, des alias ou des données sensibles :
    - Utilisez un modèle de réponse dédié ou `model_dump(exclude=..., by_alias=..., exclude_none=True)`, et ne logguez jamais les secrets.
    - `extra="ignore"` masque les champs inconnus et peut cacher une dérive de contrat ou une faute de frappe
    - Il se justifie pour une compatibilité ascendante versionnée et surveillée, sinon `forbid` est plus sûr.
    - (3 pts)


### Partie 2 : Exercice 3 (20 points)

1. `o4` est rejetée (`quantity = 0`) et `o5` est rejetée (`currency = GBP`).
    - Il reste 3 lignes valides.
    - (4 pts)

2. `o1 = 2 × 1290 = 2580` :
    - `o2 = 9900 × 0,92 = 9108`
    - `o3 = 4500 × 0,92 = 4140`.
    - Total `= 15828` centimes d'euros.
    - Par région : `EU = 2580 + 9108 = 11688`, `US = 4140`.
    - (5 pts)

3. Code : `df["revenue_cents"] = df["quantity"] * df["unit_price_cents"]` :
    - `df["revenue_eur_cents"] = (df["revenue_cents"] * df["currency"].map({"EUR": 1.0, "USD": 0.92})).round().astype("int64")`
    - `groupby("region").agg(...)`
    - Écriture dans `.tmp.parquet` puis `Path.replace`.
    - (5 pts)

4. `validate="many_to_one"` vérifie que la clé de droite est unique et évite les multiplications involontaires.
    - Contrôles : nombre de lignes avant/après, unicité des clés, clés nulles ou non appariées, réconciliation des totaux.
    - (3 pts)

5. Idempotence : écrasement atomique de la partition avec clé unique ou upsert, manifeste de lot, déduplication par clé :
    - En cas de retry, le même lot produit le même résultat.
    - Les rejets vont dans une quarantaine partitionnée avec ligne, motif et identifiant de lot, sans bloquer le reste.
    - (3 pts)


### Partie 2 : Exercice 4 (20 points)

1. Couches : `domain` (dataclasses, invariants), `application` (cas d'usage, orchestration, interfaces), `adapters` (HTTP, JSONL, Parquet, logs), `config`, `cli`.
    - Les dépendances pointent vers le domaine
    - Le domaine n'importe ni Pydantic, ni pandas, ni HTTP.
    - Pydantic est à la frontière, dataclasses dans le domaine, pandas dans la transformation/adaptateur de stockage, HTTP dans un adaptateur.
    - (4 pts)

2. Tests : unitaire invariant de domaine, unitaire validation d'un JSON invalide :
    - Intégration avec JSONL temporaire, faux client HTTP et relecture Parquet
    - Sécurité sur un chemin `../` ou un pickle refusé.
    - Simulez les frontières réseau avec un faux client, pas la logique métier
    - Utilisez des répertoires temporaires, une horloge fixe et pas de `sleep` pour garantir le déterminisme.
    - (5 pts)

3. Quatre risques et contre-mesures : path traversal → `safe_join` et refus des chemins hors racine :
    - Secret exposé → `SecretStr`/variables d'environnement et redaction des logs
    - Injection shell/SQL → listes d'arguments, requêtes paramétrées
    - Désérialisation → JSON/`yaml.safe_load`, jamais `pickle` non fiable
    - SSRF/TLS → liste d'hôtes autorisés, vérification TLS et timeouts
    - Supply chain → lockfile, `pip-audit`, actions épinglées.
    - (4 pts)

4. CI : checkout, installation d'uv, `uv python install`, `uv sync --locked --all-groups`, `ruff check`, `ruff format --check`, `mypy src tests`, `pytest --cov`, `uv build` et test de la wheel dans un venv neuf.
    - Reproductibilité : lockfile figé et matrice de versions
    - Moindre exposition : permissions `contents: read`, actions épinglées par SHA, secrets réservés aux jobs de publication/déploiement, pas de secrets sur les PR de forks.
    - (4 pts)

5. Métriques : taux de rejet, volume traité, durée, fraîcheur, erreurs, latence p95.
    - Leviers : profiler CPU/mémoire/I/O, puis optimiser algorithme, traitement par lots, streaming/Parquet et concurrence bornée
    - Mesurer avant/après.
    - Revue : justesse et cas limites, frontières/types/erreurs, tests, sécurité, exploitabilité.
    - Rollback : arrêter/pauser le job, redéployer la version précédente ou republier le manifeste précédent, vérifier volumes, cohérence et SLO avant reprise.
    - (3 pts)
<!-- DETAIL:FIN -->
