# Annexe A : Glossaire

<!-- ESSENTIEL:DEBUT -->
## En bref

- **ADR** (*Architecture Decision Record*) : document court qui consigne une décision d'architecture, son contexte, les alternatives et ses conséquences.
- **CI/CD** : intégration continue (vérifications automatiques à chaque changement) et livraison/déploiement continus (construction et mise à disposition automatisées des artefacts).
- **Dépendance directe / transitive** : paquet déclaré par le projet / paquet requis par une dépendance.
- **Environnement virtuel** : interpréteur et paquets isolés par projet, généralement dans `.venv/`.
- **Entry point** : commande ou fonction exposée par un paquet, par exemple `[project.scripts] orders = "orders.cli:main"`.
- **Groupe de dépendances** : ensemble nommé de dépendances (par exemple `dev`, `test`, `docs`) géré par uv ou par un outil équivalent.
- **Lockfile** : fichier (`uv.lock`) qui fige les versions résolues et les hashes des dépendances pour des installations reproductibles.
- **PEP 517 / PEP 621** : standards de construction de paquets et de métadonnées de projet dans `pyproject.toml`.
- **Pre-commit** : outil qui exécute des contrôles rapides avant chaque commit.
- **`pyproject.toml`** : fichier déclaratif central d'un projet Python : métadonnées, dépendances, configuration des outils.
- **Ruff** : linter et formateur Python rapide, configurable dans `pyproject.toml`.
- **SemVer** : convention de version `MAJEUR.MINEUR.CORRECTIF` ; une rupture incompatible incrémente le majeur.
- **Sdist / wheel** : archive source / archive binaire installable d'un paquet Python.
- **Layout `src`** : organisation où le paquet vit sous `src/<paquet>/`, ce qui évite les imports accidentels depuis le répertoire courant.
- **uv** : gestionnaire de projets, environnements, dépendances et outils Python.
- **Workspace uv** : ensemble de paquets partageant un même lockfile et un même environnement. - **Annotation** : indication de type sur une variable, un paramètre ou un retour ; elle documente et alimente l'analyse statique, sans validation à l'exécution.
- **`Annotated`** : attache des métadonnées (contraintes, validateurs) à un type sans créer de classe.
- **Dataclass** : classe générée par `@dataclass` pour porter des données, avec `__init__`, `__repr__` et `__eq__` générés.
- **`frozen=True`** : interdit la réaffectation des attributs d'une dataclass ; ne rend pas immuables les objets mutables qu'elle contient.
- **Invariant** : propriété qui doit toujours être vraie pour qu'un objet soit valide (par exemple `quantity > 0`).
- **`kw_only=True`** : impose de construire la dataclass avec des arguments nommés.
- **`Literal`** : type restreint à un ensemble de valeurs constantes.
- **`NamedTuple`** : tuple immuable nommé, compatible avec le déballage et l'indexation.
- **`NewType`** : alias nominal léger pour distinguer des types de même représentation (par exemple `OrderId` et `CustomerId`).
- **`Optional[T]` / `T | None`** : valeur de type `T` ou absente (`None`).
- **`Protocol`** : contrat structurel ; une classe est compatible si elle possède les méthodes et attributs requis, sans héritage explicite.
- **`slots=True`** : supprime `__dict__` par instance pour réduire la mémoire et interdire les attributs dynamiques.
- **Typage statique** : vérification des types avant l'exécution par mypy, pyright ou un IDE.
- **`TypedDict`** : dictionnaire dont les clés et types de valeurs sont déclarés.
- **TypeVar** : variable de type rendant une fonction ou une classe générique.
- **`Union` / `A | B`** : valeur de l'un des types indiqués.

## Parcours du chapitre

- A.1 Projet Python et outillage
- A.2 Typage et domaine
- A.3 Validation et Pydantic v2
- A.4 Données, ETL et stockage
- A.5 Concurrence, sécurité et performance
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## A.1 Projet Python et outillage

- **ADR** (*Architecture Decision Record*) : document court qui consigne une décision d'architecture, son contexte, les alternatives et ses conséquences.
- **CI/CD** : intégration continue (vérifications automatiques à chaque changement) et livraison/déploiement continus (construction et mise à disposition automatisées des artefacts).
- **Dépendance directe / transitive** : paquet déclaré par le projet / paquet requis par une dépendance.
- **Environnement virtuel** : interpréteur et paquets isolés par projet, généralement dans `.venv/`.
- **Entry point** : commande ou fonction exposée par un paquet, par exemple `[project.scripts] orders = "orders.cli:main"`.
- **Groupe de dépendances** : ensemble nommé de dépendances (par exemple `dev`, `test`, `docs`) géré par uv ou par un outil équivalent.
- **Lockfile** : fichier (`uv.lock`) qui fige les versions résolues et les hashes des dépendances pour des installations reproductibles.
- **PEP 517 / PEP 621** : standards de construction de paquets et de métadonnées de projet dans `pyproject.toml`.
- **Pre-commit** : outil qui exécute des contrôles rapides avant chaque commit.
- **`pyproject.toml`** : fichier déclaratif central d'un projet Python : métadonnées, dépendances, configuration des outils.
- **Ruff** : linter et formateur Python rapide, configurable dans `pyproject.toml`.
- **SemVer** : convention de version `MAJEUR.MINEUR.CORRECTIF` ; une rupture incompatible incrémente le majeur.
- **Sdist / wheel** : archive source / archive binaire installable d'un paquet Python.
- **Layout `src`** : organisation où le paquet vit sous `src/<paquet>/`, ce qui évite les imports accidentels depuis le répertoire courant.
- **uv** : gestionnaire de projets, environnements, dépendances et outils Python.
- **Workspace uv** : ensemble de paquets partageant un même lockfile et un même environnement.

## A.2 Typage et domaine

- **Annotation** : indication de type sur une variable, un paramètre ou un retour ; elle documente et alimente l'analyse statique, sans validation à l'exécution.
- **`Annotated`** : attache des métadonnées (contraintes, validateurs) à un type sans créer de classe.
- **Dataclass** : classe générée par `@dataclass` pour porter des données, avec `__init__`, `__repr__` et `__eq__` générés.
- **`frozen=True`** : interdit la réaffectation des attributs d'une dataclass ; ne rend pas immuables les objets mutables qu'elle contient.
- **Invariant** : propriété qui doit toujours être vraie pour qu'un objet soit valide (par exemple `quantity > 0`).
- **`kw_only=True`** : impose de construire la dataclass avec des arguments nommés.
- **`Literal`** : type restreint à un ensemble de valeurs constantes.
- **`NamedTuple`** : tuple immuable nommé, compatible avec le déballage et l'indexation.
- **`NewType`** : alias nominal léger pour distinguer des types de même représentation (par exemple `OrderId` et `CustomerId`).
- **`Optional[T]` / `T | None`** : valeur de type `T` ou absente (`None`).
- **`Protocol`** : contrat structurel ; une classe est compatible si elle possède les méthodes et attributs requis, sans héritage explicite.
- **`slots=True`** : supprime `__dict__` par instance pour réduire la mémoire et interdire les attributs dynamiques.
- **Typage statique** : vérification des types avant l'exécution par mypy, pyright ou un IDE.
- **`TypedDict`** : dictionnaire dont les clés et types de valeurs sont déclarés.
- **TypeVar** : variable de type rendant une fonction ou une classe générique.
- **`Union` / `A | B`** : valeur de l'un des types indiqués.

## A.3 Validation et Pydantic v2

- **Alias** : nom externe d'un champ (`orderId`) différent du nom Python (`order_id`).
- **Champ calculé (`computed_field`)** : propriété dérivée incluse dans la sérialisation et le schéma, non acceptée en entrée.
- **Coercition** : conversion implicite d'une valeur (`"12"` en `12`) lors de la validation ; désactivable avec le mode strict.
- **`ConfigDict`** : configuration d'un modèle Pydantic (`extra`, `frozen`, `strict`, `str_strip_whitespace`, etc.).
- **Frontière** : point où des données non fiables entrent dans le système (API, fichier, message, variable d'environnement).
- **JSON Schema** : description formelle d'un schéma JSON, générée par `model_json_schema()`.
- **`model_validate` / `model_validate_json`** : méthodes v2 pour valider un dictionnaire/objet ou une chaîne JSON.
- **`model_dump` / `model_dump_json`** : méthodes v2 de sérialisation en dictionnaire ou en JSON.
- **`RootModel`** : modèle dont la racine est un type simple ou une liste.
- **`SecretStr`** : type qui masque un secret dans `repr` et les logs ; la valeur réelle est obtenue explicitement.
- **`TypeAdapter`** : validation et sérialisation d'un type arbitraire sans créer de classe de modèle.
- **Union discriminée** : union de variantes sélectionnées par un champ `Literal` (`Field(discriminator="kind")`).
- **`ValidationError`** : exception Pydantic contenant une liste d'erreurs structurées (`loc`, `type`, `msg`, `input`).
- **Validateur de champ / de modèle** : méthodes `@field_validator` / `@model_validator` exécutées avant ou après validation.
- **Validation stricte** : refus des conversions implicites et des types inattendus.

## A.4 Données, ETL et stockage

- **Arrow** : format colonnaire en mémoire et ensemble de bibliothèques (PyArrow) utilisé par pandas, Polars et DuckDB.
- **Contrat de données** : spécification explicite des colonnes, types, plages, clés, nullabilité et règles de qualité entre producteur et consommateur.
- **Copie / vue (pandas)** : une copie est indépendante ; une vue partage les données et une modification peut produire un `SettingWithCopyWarning`.
- **DataFrame / Series** : tableau étiqueté à deux dimensions / colonne indexée à une dimension.
- **Dtype** : type d'une colonne ; `object` est un fourre-tout lent, tandis que `Int64`, `string`, `category` et `datetime64[ns, UTC]` sont typés.
- **DuckDB** : moteur SQL analytique embarqué, capable de lire directement des fichiers Parquet et CSV.
- **ELT / ETL** : extraction, transformation avant chargement / extraction, chargement puis transformation dans l'entrepôt.
- **Idempotence** : propriété d'un traitement dont la réexécution sur le même lot produit le même résultat sans doublon.
- **Jointure `many_to_one`** : plusieurs lignes de gauche correspondent à une seule ligne de droite ; `validate=` vérifie cette cardinalité.
- **Parquet** : format de fichier colonnaire typé et compressé, adapté à l'analytique et au stockage longue durée.
- **Partition** : division du stockage par clé (souvent `date=YYYY-MM-DD`), qui permet de filtrer et de remplacer des lots.
- **Polars** : bibliothèque de DataFrames avec expressions paresseuses et exécution multi-thread.
- **Quarantaine** : stockage des lignes rejetées avec leur motif, leur ligne d'origine et l'identifiant du lot.
- **Qualité des données** : ensemble des contrôles sur complétude, unicité, validité, cohérence, fraîcheur et volumes.
- **Predicate pushdown** : capacité d'un moteur à propager les filtres au stockage pour ne lire que les données utiles.

## A.5 Concurrence, sécurité et performance

- **Backpressure** : mécanisme qui ralentit un producteur ou limite la concurrence lorsque le consommateur est saturé.
- **Backoff exponentiel / jitter** : attente croissante entre les retries, avec un aléa pour éviter les tempêtes synchronisées.
- **Boucle d'événements** : ordonnanceur d'`asyncio` qui exécute les coroutines prêtes et reprend après chaque `await`.
- **Concurrence / parallélisme** : plusieurs opérations en cours dans la même période / plusieurs opérations exécutées simultanément sur des cœurs différents.
- **Coroutine** : fonction `async def` qui peut être suspendue à un `await`.
- **GIL** (*Global Interpreter Lock*) : verrou de l'interpréteur CPython qui empêche l'exécution parallèle du bytecode Python dans plusieurs threads.
- **I/O-bound / CPU-bound** : charge dominée par les attentes d'entrée-sortie / par le calcul processeur.
- **Injection** : interprétation malveillante de données dans une requête SQL, une commande shell ou un template.
- **Path traversal** : sortie d'un répertoire autorisé via `../` ou un chemin absolu.
- **Retry** : nouvelle tentative d'une opération après une erreur transitoire, avec limite et backoff.
- **SBOM** : inventaire des composants logiciels et de leurs versions, utilisé pour la gestion des vulnérabilités.
- **Sémaphore** : compteur limitant le nombre d'opérations concurrentes.
- **Supply chain** : ensemble des dépendances, outils de build, actions CI et artefacts qui entrent dans le produit.
- **Timeout** : durée maximale accordée à une opération avant son abandon ou son annulation.
- **Désérialisation dangereuse** : chargement de données (`pickle`, YAML non sûr) pouvant exécuter du code arbitraire.
- **Profilage** : mesure des fonctions consommatrices de CPU (`cProfile`), de mémoire (`tracemalloc`, `memray`) ou de latence.
- **Benchmark** : mesure comparative reproductible d'une performance avant et après optimisation.
- **Cache** : stockage de résultats calculés ; doit définir une clé complète, une durée de vie et une stratégie d'invalidation.
- **Dette technique** : raccourci ou conception sous-optimale qui augmente le coût futur de modification ou le risque, à nommer et prioriser.
<!-- DETAIL:FIN -->
