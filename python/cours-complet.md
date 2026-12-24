# Avant-propos — mode d'emploi

Ce cours s'adresse aux développeurs, data engineers, SRE/DevOps et ingénieurs backend qui écrivent déjà du Python et veulent passer d'un code « qui marche » à un **projet maintenable, typé, testé, packagé, sécurisé et reproductible**. Il met l'accent sur les bonnes pratiques de développement modernes : projet `uv`, typage statique, dataclasses, validation de frontières avec **Pydantic v2**, manipulation de données avec **pandas** (et alternatives comme Polars ou DuckDB), structure de code, gestion d'erreurs, configuration, tests, qualité, CI/CD, sécurité de la chaîne d'outils et performance.

Le fil rouge est un **projet de traitement de commandes** : des fichiers et événements JSON arrivent de plusieurs sources, doivent être validés, transformés, agrégés, stockés au format Parquet et exposés via une CLI. Chaque module ajoute une couche de qualité et explique pourquoi elle existe, quels pièges elle évite et comment la vérifier. Les exemples sont exécutables avec Python 3.10 ou plus récent ; les recommandations visent Python 3.12/3.13 et les versions actuelles de l'écosystème (Pydantic 2.x, pandas 2.x, uv 0.7+). Vérifiez toujours la documentation de votre version.

> **Avertissement**
> Les commandes de ce cours créent des environnements virtuels, téléchargent des dépendances, modifient des fichiers de projet, exécutent des tests et parfois des conteneurs. Travaillez dans un dépôt de formation, lisez un `pyproject.toml` avant de l'exécuter, épinglez vos dépendances avec un fichier de verrouillage et n'installez jamais un paquet sur un interpréteur système de production. Les exemples de sécurité offensifs sont limités aux tests locaux et à des données fictives.

**Durée** : environ 40 heures de contenu structuré, TP inclus, plus 2 heures d'examen blanc. **Niveau** : intermédiaire à avancé. **Prérequis** : syntaxe Python, fonctions, classes, modules, exceptions, ligne de commande, notions de JSON et de SQL, et un peu de Git. Aucune expérience préalable de Pydantic, d'uv ou de pandas avancé n'est nécessaire.

## Parcours et travaux pratiques

| Module | Contenu | TP / atelier |
|---|---|---|
| **1 — Projet Python moderne et uv** | Environnements, `pyproject.toml`, `uv init/add/sync/lock/run`, groupes de dépendances, workspaces, scripts, build, outillage | TP 1 : initialiser un projet uv et une CLI minimale |
| **2 — Typage statique et contrats** | Annotations, `Optional`/`Union`, génériques, `Protocol`, `TypedDict`, `Literal`, `Annotated`, `NewType`, mypy/pyright, frontières | TP 2 : contrats typés et protocoles |
| **3 — Dataclasses et modèles de domaine** | `@dataclass`, `frozen`, `slots`, `kw_only`, `field`, `__post_init__`, invariants, immutabilité, comparaison avec Pydantic | TP 3 : domaine commande et lignes de commande |
| **4 — Pydantic v2 aux frontières** | `BaseModel`, `Field`, validateurs, types contraints, unions discriminées, sérialisation, JSON Schema, erreurs, settings | TP 4 : valider des événements JSON et rapporter les erreurs |
| **5 — Données avec pandas (et alternatives)** | Types, index, copies/views, nettoyage, jointures, agrégations, temps, Parquet/Arrow, contrats de données, qualité | TP 5 : ETL pandas + validation Pydantic + Parquet |
| **6 — Structure, config, CLI, erreurs, logs** | Layout `src`, import cycles, injection de dépendances, hiérarchie d'exceptions, `pathlib`, config `pydantic-settings`, CLI, logs structurés | Atelier : CLI configurée et journalisée |
| **7 — Async, I/O et concurrence** | `asyncio`, `async`/`await`, annulation, timeouts, files, backpressure, threads/processus, GIL, retries, clients HTTP | Atelier : téléchargement concurrent avec limites et timeouts |
| **8 — Tests, qualité et CI/CD** | `unittest`/pytest, fixtures, paramétrage, mocks, couverture, ruff, mypy/pyright, pre-commit, CI matrice, lockfile, versioning | TP 6 : suite de tests, configuration qualité et CI |
| **9 — Sécurité, supply chain, performance** | Validation/sanitization, injection, secrets, `pickle`/`yaml`, sous-processus, audit des dépendances, SBOM, profils, benchmarks | Atelier : durcir les dépendances et profiler un pipeline |
| **10 — Projet réel et revue de code** | Architecture d'un pipeline de données, migration legacy, documentation, packaging, déploiement, observabilité, revue et dette | Atelier final : revue complète et plan de mise en production |

Les corrigés des TP, ateliers et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie de sources primaires (C) et un aide-mémoire de commandes et de code (D).

## Les principes directeurs

1. **Valider aux frontières, faire confiance à l'intérieur.** Les données externes (JSON, CSV, API, variables d'environnement) passent par un modèle Pydantic ou un parseur strict ; le cœur métier manipule des objets typés et invariants.
2. **Un projet reproductible se déclare, se verrouille et se construit.** `pyproject.toml` décrit les dépendances et les outils ; `uv.lock` fige les versions ; la CI installe depuis le lock et exécute les mêmes commandes que le développeur.
3. **Les types sont une documentation exécutable.** Les annotations servent au lecteur, à l'IDE et à l'analyse statique. Activez un mode strict progressivement, en commençant par les modules critiques et les frontières.
4. **Les dataclasses pour le domaine, Pydantic pour les frontières.** Une dataclass décrit une valeur interne avec des invariants simples et peu de coût ; Pydantic parse, valide, normalise et sérialise des données non fiables.
5. **Les données ont un schéma et un contrat.** Type, unité, plage, clé primaire, gestion des valeurs manquantes, fraîcheur et propriétaire doivent être explicites. Un DataFrame sans schéma est une dette silencieuse.
6. **Les erreurs font partie de l'API.** Distinguez erreurs attendues (validation, saisie, ressource absente) et erreurs inattendues ; ne masquez pas les causes avec `except Exception: pass` ; ajoutez du contexte et préservez la chaîne d'exceptions.
7. **Tester les comportements, pas l'implémentation.** Les tests couvrent les invariants, les cas limites, les erreurs et les scénarios de données réels ; les mocks remplacent les frontières lentes ou non déterministes, pas toute l'architecture.
8. **La sécurité est une propriété du projet.** Pas de secrets dans Git, pas de `eval` sur des entrées, pas de `pickle` non fiable, pas de `shell=True` avec des chaînes construites, dépendances auditées et versions verrouillées.
9. **La performance se mesure.** Profilez avant d'optimiser ; privilégiez les structures et algorithmes adaptés, la vectorisation et les générateurs avant les micro-optimisations illisibles.
10. **Le code se maintient à plusieurs.** Nommage explicite, fonctions courtes, modules cohérents, documentation des décisions, revue bienveillante et outillage automatique qui libère l'attention pour la conception.

## Outils et périmètre

Le cours utilise **uv** pour l'environnement et les dépendances, **ruff** pour le lint et le formatage, **pyright** ou **mypy** pour le typage, **pytest** ou `unittest` pour les tests, **Pydantic v2** et **pydantic-settings** pour la validation et la configuration, **pandas** (avec mention de **Polars** et **DuckDB**) pour les données, **PyArrow/Parquet** pour le stockage colonnaire, et les outils standards de la bibliothèque Python (`dataclasses`, `argparse`, `logging`, `asyncio`, `pathlib`, `json`, `csv`). Les scripts fournis sont volontairement compatibles Python 3.10 pour être exécutables largement ; les recommandations signalent les fonctionnalités plus récentes (Python 3.11/3.12/3.13) et les compromis de compatibilité.

À la fin du cours, vous devez être capable de créer un dépôt Python propre depuis zéro, de choisir entre dataclass et modèle Pydantic, d'écrire des types et des tests utiles, de construire un pipeline de données robuste, de sécuriser et packager le projet, et de conduire une revue de code exigeante mais pragmatique.

# Module 1 — Projet Python moderne et uv

> **Objectifs**
>
> - Créer un projet Python reproductible avec `pyproject.toml`, un environnement virtuel et un fichier de verrouillage.
> - Utiliser `uv` au quotidien : `init`, `add`, `remove`, `sync`, `lock`, `run`, `build`, groupes de dépendances et outils.
> - Structurer un dépôt avec le layout `src/`, des modules clairs et des points d'entrée déclarés.
> - Configurer ruff, mypy/pyright, pre-commit et une CI qui exécute les mêmes commandes que le poste de développement.
> - Réaliser le TP 1 : initialiser un projet uv et une CLI minimale typée.

**Durée** : 4 h · **Prérequis** : Python de base, terminal, Git · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

Un **environnement virtuel** isole les dépendances d'un projet de celles du système et des autres projets. Sans lui, deux applications qui exigent des versions incompatibles de la même bibliothèque finissent par casser l'une ou l'autre, et `pip install` global modifie un interpréteur que d'autres outils utilisent. Un environnement virtuel n'est pas un fichier de dépendances : il contient les paquets installés, tandis que le projet doit déclarer ce qu'il attend dans un fichier versionné.

Le **projet** Python moderne est décrit par `pyproject.toml` : nom, version, version de Python requise, dépendances, points d'entrée, configuration des outils et backend de build. Le **fichier de verrouillage** (`uv.lock` avec uv) enregistre les versions exactes résolues de toutes les dépendances directes et transitives. Cette séparation est essentielle : `pyproject.toml` exprime les contraintes et l'intention, `uv.lock` garantit que deux machines (et la CI) installent exactement les mêmes versions. Un build reproductible combine les deux, un cache ou un index contrôlé, et des versions de Python maîtrisées.

`uv` est un gestionnaire de projets, d'environnements, de dépendances, d'outils et de versions de Python, écrit en Rust. Il remplace confortablement une combinaison `pip` + `venv` + `pip-tools` + `pyenv` + `twine` pour la plupart des flux, tout en restant compatible avec les standards Python (`pyproject.toml`, index PyPI, wheels, sdist, PEP 517/518). Le gain n'est pas seulement la vitesse : c'est un **workflow unique** du poste de développement à la CI, avec un seul fichier de vérité et des commandes déterministes.

## 1.1 Le workflow uv de base

Créer un projet applicatif :

```bash
uv init --app --python 3.12 order-pipeline
cd order-pipeline
uv add pydantic pandas pyarrow
uv add --dev pytest ruff pyright
uv run python -m order_pipeline
uv run pytest
uv lock --check
uv build
```

`uv init --app` crée un projet avec `pyproject.toml`, `README.md`, un module ou un layout `src/`, un `.python-version` et, selon la configuration, un dépôt Git. `uv add` résout et ajoute les dépendances, met à jour `pyproject.toml` et `uv.lock`, puis synchronise l'environnement. `uv add --dev` place les outils de développement dans le groupe `dev` (par défaut avec les versions récentes) ; `uv remove` retire une dépendance et met à jour le lock. `uv sync` recrée l'environnement à partir du lock ; `uv run` exécute une commande dans l'environnement du projet en synchronisant si nécessaire. `uv build` produit une wheel et une archive source dans `dist/`.

Un `pyproject.toml` typique d'application :

```toml
[project]
name = "order-pipeline"
version = "0.1.0"
description = "Pipeline de commandes robuste"
readme = "README.md"
requires-python = ">=3.11"
dependencies = [
  "pydantic>=2.8,<3",
  "pandas>=2.2,<3",
  "pyarrow>=17",
]

[project.scripts]
order-pipeline = "order_pipeline.cli:main"

[dependency-groups]
dev = [
  "pytest>=8",
  "ruff>=0.6",
  "pyright>=1.1",
]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "RUF"]

[tool.pyright]
pythonVersion = "3.11"
typeCheckingMode = "standard"
include = ["src", "tests"]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

Quelques commandes utiles à connaître :

| Commande | Rôle |
|---|---|
| `uv python install 3.12` | Installe un interpréteur Python géré par uv |
| `uv venv` | Crée un environnement virtuel dans `.venv` |
| `uv sync --frozen` | Synchronise sans modifier le lock (mode CI) |
| `uv lock --check` | Vérifie que le lock correspond au `pyproject.toml` |
| `uv run --frozen pytest` | Exécute une commande sans mettre à jour le lock |
| `uv add --group docs mkdocs` | Ajoute une dépendance dans un groupe nommé |
| `uv add --optional s3 boto3` | Ajoute une dépendance optionnelle (extra) |
| `uv tool install ruff` | Installe un outil isolé, hors du projet |
| `uv export --format requirements-txt` | Exporte un `requirements.txt` verrouillé |
| `uv cache clean` | Vide le cache en cas de corruption ou d'espace disque |

Pour les bibliothèques, utilisez `uv init --lib` et le layout `src/`. Pour un script jetable, `uv init --script` et les dépendances inline (PEP 723) permettent un fichier autonome avec un en-tête `# /// script`. Pour un monorepo, les **workspaces** uv déclarent plusieurs paquets dans un même lock : `[tool.uv.workspace] members = ["packages/*"]`, puis `uv sync --all-packages`. Les workspaces réduisent les versions divergentes mais ajoutent de la complexité : ne les adoptez que lorsque plusieurs paquets partagent réellement des dépendances et un cycle de release.

## 1.2 Dépendances, versions et reproductibilité

Déclarez des bornes raisonnables (`pydantic>=2.8,<3`) plutôt que des versions exactes dans `pyproject.toml`, et laissez le lock fixer les versions exactes. Pour une application déployée, le lock est la référence ; pour une bibliothèque publiée, des bornes larges mais testées évitent de bloquer les utilisateurs. Les extras (`[project.optional-dependencies]`) séparent les fonctionnalités optionnelles (par exemple `s3`, `dev`, `docs`), tandis que les groupes de dépendances (`[dependency-groups]`) sont destinés au développement et ne sont pas installés par les utilisateurs de la bibliothèque.

Attention aux pièges classiques : installer un paquet avec `pip` dans le `.venv` géré par uv sans mettre à jour le lock ; modifier `pyproject.toml` à la main puis oublier `uv lock` ; committer `.venv/` ; utiliser `--no-sync` en CI et tester avec des versions différentes ; dépendre d'un index privé sans le déclarer dans `[[tool.uv.index]]` ; ou accepter une dépendance transitives sans licence compatible. Vérifiez les licences et les vulnérabilités dans la CI, et épinglez les versions de Python dans `.python-version` et dans la CI.

Pour la CI, une séquence robuste :

```bash
uv sync --frozen
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
uv build
```

En Docker, copiez d'abord `pyproject.toml` et `uv.lock`, installez uv, exécutez `uv sync --frozen --no-install-project`, copiez le code, puis `uv sync --frozen`. Cette séparation exploite le cache de couches et garantit que les dépendances ne changent pas entre deux builds. Adaptez les options (`--no-group dev`, `--no-editable`, utilisateur non root, image distroless ou slim) à votre base et vérifiez que l'image ne contient ni secrets ni outils de développement inutiles.

## 1.3 Outillage intégré et conventions de dépôt

Un dépôt sain contient au minimum : `pyproject.toml`, `uv.lock`, `.python-version`, `README.md`, un `.gitignore` excluant `.venv/`, `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `dist/` et les secrets locaux ; un dossier `src/<paquet>/` ; un dossier `tests/` ; un fichier de configuration de pré-commit ou des hooks CI. Les noms de paquets sont en `snake_case`, les modules aussi ; les classes en `PascalCase`, les fonctions et variables en `snake_case`, les constantes en `MAJ_CASE`. Évitez les modules fourre-tout (`utils.py`), les imports circulaires et les effets de bord à l'import.

**ruff** remplace flake8, isort, pyupgrade et une partie de pylint : lint rapide et formatage cohérent. **pyright** (ou mypy) vérifie les types ; commencez en mode standard sur `src/`, puis durcissez les modules critiques avec `strict`. **pre-commit** exécute lint, format, vérification de secrets et tests rapides avant chaque commit ; en CI, exécutez les mêmes outils pour ne pas dépendre de la discipline locale. **pytest** reste le standard de test, mais `unittest` de la bibliothèque suffit pour des scripts sans dépendance.

Un point d'entrée déclaré dans `[project.scripts]` permet d'installer une commande (`order-pipeline`) qui appelle une fonction `main()`. La fonction `main()` doit être mince : parser les arguments, charger la configuration, appeler la logique métier, gérer les erreurs et retourner un code de sortie. Le module `cli.py` ne contient pas la logique de calcul ; il l'orchestre. Cette séparation facilite les tests et permet de réutiliser le pipeline depuis une API, un job ou un notebook.

## 1.4 TP 1 — Initialiser un projet uv et une CLI minimale

**Objectif** : créer un projet `task-cli`, ajouter une commande, comprendre le lock et exécuter un premier script typé.

**Étape 1 — commandes** :

```bash
uv init --app --python 3.12 task-cli
cd task-cli
uv add --dev ruff pyright pytest
uv lock --check
uv run python -c "import sys; print(sys.version)"
```

**Étape 2 — configuration** : ajoutez dans `pyproject.toml` un script `task-cli = "task_cli.cli:main"`, activez ruff et pyright, puis créez `src/task_cli/__init__.py` et `src/task_cli/cli.py`.

**Étape 3 — script minimal** : le code suivant crée une tâche immuable, la sérialise en JSON et illustre le parsing d'arguments. Dans un vrai projet, `main()` lit `sys.argv` ; ici, une démo par défaut s'exécute si aucun argument n'est fourni.

```python
from __future__ import annotations

import argparse
import json
from dataclasses import asdict, dataclass
from typing import Sequence


@dataclass(frozen=True, slots=True)
class Task:
    title: str
    priority: int = 2
    done: bool = False


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="task-cli")
    parser.add_argument("title", help="Titre de la tâche")
    parser.add_argument("--priority", type=int, choices=[1, 2, 3], default=2)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    task = Task(title=args.title.strip(), priority=args.priority)
    if not task.title:
        raise SystemExit("Le titre ne peut pas être vide")
    print(json.dumps(asdict(task), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    import sys

    cli_args = sys.argv[1:] or ["relire le code", "--priority", "1"]
    raise SystemExit(main(cli_args))
```

**Étape 4 — vérifications** :

```bash
uv run python src/task_cli/cli.py
uv run python src/task_cli/cli.py "ecrire les tests" --priority 3
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run task-cli "verifier le lock" --priority 2
```

**Résultat attendu** : `{"title": "relire le code", "priority": 1, "done": false}`, puis `{"title": "ecrire les tests", "priority": 3, "done": false}`. Vérifiez que `uv.lock` existe, que `.venv/` n'est pas versionné et que `uv lock --check` retourne 0. Si `uv run task-cli` échoue, vérifiez que `[project.scripts]` pointe vers le bon module et que le paquet est bien installé en mode éditable (`uv sync`).

### Dépannage

- **`No module named task_cli`** : le layout `src/` exige que le projet soit installé ou que `PYTHONPATH=src` soit défini ; `uv sync` et le backend de build s'en chargent.
- **Le lock change à chaque `uv run`** : une dépendance n'est pas déclarée ou une contrainte est trop large ; lancez `uv lock` puis `uv lock --check` en CI.
- **Version de Python différente** : vérifiez `.python-version`, `requires-python` et la version utilisée par la CI ; `uv python pin 3.12` met à jour le fichier.

## 1.5 Quiz

1. Quelle différence entre `pyproject.toml` et `uv.lock` ?
2. Pourquoi `uv sync --frozen` est-il préférable en CI ?
3. À quoi servent les groupes de dépendances par rapport aux extras ?
4. Pourquoi éviter `pip install` dans un projet géré par uv ?
5. Que doit contenir une fonction `main()` de CLI et que ne doit-elle pas contenir ?

> **À retenir**
> Un projet Python moderne est **déclaré** (`pyproject.toml`), **verrouillé** (`uv.lock`), **isolé** (`.venv`) et **outillé** (ruff, typage, tests, CI). `uv` rend ces étapes rapides et cohérentes ; la discipline consiste à ne jamais contourner le lock ni mélanger les environnements.

# Module 2 — Typage statique et contrats

> **Objectifs**
>
> - Utiliser les annotations modernes sans les confondre avec une validation à l'exécution.
> - Choisir entre types intégrés, `Literal`, `NewType`, `Annotated`, génériques, `Protocol` et `TypedDict`.
> - Écrire des contrats lisibles aux frontières et faire progresser un projet vers un typage strict.
> - Configurer mypy ou pyright, interpréter les erreurs et limiter les échappatoires (`Any`, `cast`, `# type: ignore`).
> - Réaliser le TP 2 : modéliser des commandes avec des types et des protocoles, puis vérifier le contrat à l'exécution.

**Durée** : 4 h · **Prérequis** : module 1, classes et fonctions Python · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

Python est **typé dynamiquement** : une variable peut contenir n'importe quel objet et l'erreur de type se manifeste à l'exécution. Les **annotations de type** (`x: int`, `def f(x: str) -> bool`) n'ont aucun effet sur l'exécution par défaut : elles documentent l'intention et alimentent les vérificateurs statiques (mypy, pyright) ainsi que les IDE. Le **typage statique** détecte avant l'exécution des erreurs comme passer une chaîne à une fonction qui attend un entier, oublier de gérer `None`, ou retourner une structure différente de celle annoncée. Il ne remplace pas les tests ni la validation des données externes : un `str` annoté peut être vide, un `int` peut être négatif, et un JSON décodé reste du `Any` tant qu'il n'est pas validé.

Le typage est **graduel** : on peut annoter les modules critiques sans rendre tout le dépôt strict immédiatement. La difficulté vient des frontières : une fonction qui renvoie `Any` (JSON, bibliothèque non typée, variable d'environnement) contamine tout ce qu'elle touche. La bonne pratique est de convertir les données non fiables en types précis le plus tôt possible, puis de faire circuler des types riches à l'intérieur. Pydantic (module 4) fait cette conversion à l'exécution pour les entrées externes ; les annotations statiques décrivent le reste du programme.

Un **contrat** est l'ensemble des promesses d'une fonction ou d'un objet : types acceptés, types retournés, invariants, erreurs possibles et effets de bord. Les annotations couvrent une partie du contrat ; les tests, les validateurs et la documentation couvrent le reste. Le but n'est pas de « plaire au vérificateur » avec des `cast` partout, mais de rendre explicites les hypothèses pour que le compilateur, l'IDE et le relecteur puissent les vérifier.

## 2.1 Annotations essentielles et types riches

Depuis Python 3.9/3.10, on écrit `list[int]`, `dict[str, float]`, `tuple[int, str]` et `X | None` (union) directement. Ajoutez `from __future__ import annotations` pour que les annotations soient évaluées plus tardivement (références circulaires, performances d'import) ; c'est courant dans les projets 3.10+, mais vérifiez la compatibilité avec les bibliothèques qui introspectent les annotations à l'exécution (Pydantic, FastAPI, attrs, etc.).

```python
from __future__ import annotations

from typing import Annotated, Final, Literal, NewType, TypedDict

OrderId = NewType("OrderId", str)
Cents = Annotated[int, "montant en centimes, positif"]
Status = Literal["pending", "paid", "cancelled"]
MAX_ITEMS: Final = 100


class OrderRow(TypedDict):
    id: OrderId
    amount_cents: Cents
    status: Status


def parse_status(raw: str) -> Status:
    if raw in ("pending", "paid", "cancelled"):
        return raw  # type: ignore[return-value] si le vérificateur ne rétrécit pas
    raise ValueError(f"statut inconnu: {raw!r}")
```

- **`Literal`** restreint les valeurs possibles ; très utile pour les statuts, modes, noms de colonnes. Le vérificateur contrôle les affectations, mais `str` ne devient pas `Literal` automatiquement : il faut valider à l'exécution.
- **`NewType`** crée un type distinct au niveau statique (`OrderId` n'est pas n'importe quel `str`) sans coût à l'exécution. Parfait pour éviter d'échanger un identifiant et un nom de client.
- **`Annotated`** attache une métadonnée (unité, contrainte, documentation) ; Pydantic et d'autres outils l'exploitent pour la validation.
- **`TypedDict`** décrit un dictionnaire à clés fixes et types connus, utile pour les lignes JSON/CSV ou les dictionnaires de configuration.
- **`Final`** indique qu'une variable ou un attribut ne doit pas être réassigné ; le vérificateur le contrôle.

Pour les structures de données, distinguez `tuple[int, str]` (hétérogène, longueur fixe), `tuple[int, ...]` (homogène), `list[int]` (mutable) et `Sequence[int]` (interface de lecture). Préférez `Sequence`, `Iterable`, `Mapping` dans les paramètres quand vous ne modifiez pas la collection : l'appelant peut passer une liste, un tuple ou une vue, et le contrat exprime mieux l'intention.

## 2.2 Génériques, protocoles et fonctions surchargées

Un **générique** factorise un code sur des types tout en conservant l'information : `def first(items: Sequence[T]) -> T`. Un **`TypeVar`** déclare le type variable ; avec `from __future__ import annotations`, il peut être utilisé dans les annotations. Un **`Protocol`** définit un type structurel : tout objet qui possède les méthodes/attributs requis est compatible, sans héritage explicite. C'est idéal pour découpler la logique d'une implémentation concrète (lecteur de fichier, client HTTP, dépôt de données) et pour les tests.

```python
from __future__ import annotations

from typing import Generic, Iterable, Protocol, TypeVar

T = TypeVar("T")


class SupportsClose(Protocol):
    def close(self) -> None: ...


class Repository(Protocol[T]):
    def get(self, key: str) -> T | None: ...
    def save(self, key: str, value: T) -> None: ...


class InMemoryRepository(Generic[T]):
    def __init__(self) -> None:
        self._items: dict[str, T] = {}

    def get(self, key: str) -> T | None:
        return self._items.get(key)

    def save(self, key: str, value: T) -> None:
        self._items[key] = value


def load_all(repo: Repository[T], keys: Iterable[str]) -> list[T]:
    result: list[T] = []
    for key in keys:
        value = repo.get(key)
        if value is not None:
            result.append(value)
    return result
```

`@overload` sert quand le type de retour dépend du type d'entrée (par exemple `parse(x: str) -> int` et `parse(x: bytes) -> int` ou un retour `None` selon un littéral booléen). Utilisez-le avec parcimonie : une fonction qui nécessite cinq surcharges est souvent le signe d'une API à repenser. Pour les unions, préférez un **type discriminé** (`{"kind": "card", ...}` avec `Literal`) à des unions ambiguës ; Pydantic et les `match`/`case` Python 3.10+ rendent ce style très lisible.

La **variance** explique pourquoi `list[int]` n'est pas un `list[object]` (une liste mutable peut être modifiée), alors que `Sequence[int]` est compatible avec `Sequence[object]` (lecture seule). En pratique, utilisez des types immuables ou des interfaces de lecture dans les paramètres pour éviter les erreurs subtiles ; ne marquez `TypeVar(..., covariant=True)` que lorsque vous maîtrisez le contrat.

## 2.3 Configurer et faire progresser le typage

Pour pyright, un fichier `pyrightconfig.json` ou la section `[tool.pyright]` définit `include`, `exclude`, `pythonVersion`, `typeCheckingMode` (`off`, `basic`, `standard`, `strict`), `reportMissingTypeStubs`, etc. Pour mypy, `[tool.mypy]` avec `python_version`, `strict = true`, `warn_unused_ignores`, `disallow_untyped_defs`, `plugins` éventuels. Commencez par `src/`, laissez `tests/` moins strict au début, puis augmentez progressivement. En CI, exécutez le vérificateur sur tout le dépôt et faites échouer le build sur les nouvelles erreurs ; pour une migration legacy, utilisez une liste d'exclusions temporaire et un objectif de réduction.

Politique des échappatoires : `Any` est autorisé aux frontières explicites et dans les tests de compatibilité, jamais comme solution de confort. `cast(T, value)` affirme un type au vérificateur sans vérification à l'exécution : à réserver aux endroits où une validation runtime a déjà eu lieu, avec un commentaire. `# type: ignore[...]` doit citer le code d'erreur et une raison ; `warn_unused_ignores` détecte les commentaires devenus inutiles. `TYPE_CHECKING` permet d'importer des types uniquement pour le vérificateur et d'éviter des cycles à l'exécution.

Les tests de typage existent : `pytest --mypy` (plugin), `pyright --verifytypes`, ou des fichiers `typing_extensions.assert_type` / `reveal_type`. Le plus utile reste un petit module de tests qui appelle les fonctions avec des cas valides et invalides et vérifie les erreurs attendues. Le typage statique ne remplace pas les tests d'exécution, mais il réduit fortement la classe d'erreurs « mauvais type » avant même de lancer la suite.

## 2.4 TP 2 — Contrats typés et protocoles

**Objectif** : modéliser une commande, un statut et un dépôt avec des types précis, puis vérifier le comportement à l'exécution.

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, Iterable, Literal, NewType, Protocol, TypeVar

OrderId = NewType("OrderId", str)
Status = Literal["pending", "paid", "cancelled"]
T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class Order:
    id: OrderId
    amount_cents: int
    status: Status

    def __post_init__(self) -> None:
        if self.amount_cents <= 0:
            raise ValueError("amount_cents doit être positif")


class Repository(Protocol[T]):
    def save(self, key: str, value: T) -> None: ...
    def get(self, key: str) -> T | None: ...


class MemoryRepository(Generic[T]):
    def __init__(self) -> None:
        self._data: dict[str, T] = {}

    def save(self, key: str, value: T) -> None:
        self._data[key] = value

    def get(self, key: str) -> T | None:
        return self._data.get(key)


def parse_status(raw: object) -> Status:
    if raw == "pending":
        return "pending"
    if raw == "paid":
        return "paid"
    if raw == "cancelled":
        return "cancelled"
    raise ValueError("status invalide")


def parse_order(raw: dict[str, object]) -> Order:
    raw_id = raw.get("id")
    raw_amount = raw.get("amount_cents")
    if not isinstance(raw_id, str) or not raw_id:
        raise ValueError("id invalide")
    if not isinstance(raw_amount, int) or isinstance(raw_amount, bool):
        raise ValueError("amount_cents invalide")
    return Order(OrderId(raw_id), raw_amount, parse_status(raw.get("status")))


def total_by_status(
    orders: Iterable[Order],
) -> dict[Status, int]:
    totals: dict[Status, int] = {"pending": 0, "paid": 0, "cancelled": 0}
    for order in orders:
        totals[order.status] += order.amount_cents
    return totals


repo: Repository[Order] = MemoryRepository[Order]()
parsed = [
    parse_order({"id": "o-1", "amount_cents": 1290, "status": "paid"}),
    parse_order({"id": "o-2", "amount_cents": 450, "status": "pending"}),
    parse_order({"id": "o-3", "amount_cents": 990, "status": "paid"}),
]
for order in parsed:
    repo.save(order.id, order)

stored = [o for o in (repo.get(o.id) for o in parsed) if o is not None]
print(f"total={sum(o.amount_cents for o in stored)}")
print("par_statut=" + str(total_by_status(stored)))
try:
    parse_order({"id": "o-4", "amount_cents": 0, "status": "paid"})
except ValueError as exc:
    print(f"erreur_attendue={exc}")
```

**Travail demandé** :

1. Lancez `uv run pyright` (ou mypy) : corrigez les erreurs sans utiliser `cast` ni `Any`.
2. Ajoutez une fonction `apply_discount(order: Order, percent: int) -> Order` qui retourne une nouvelle commande immuable et valide `0 <= percent <= 100`.
3. Ajoutez un second dépôt (`FileRepository`) qui respecte le `Protocol` sans hériter de `MemoryRepository` ; vérifiez que `Repository[Order]` l'accepte.
4. Modifiez `parse_order` pour retourner un `TypedDict` ou une dataclass `ParseError` au lieu de lever une exception, puis discutez du compromis pour l'appelant.
5. Écrivez trois cas de test : un cas valide, un montant négatif, un statut inconnu. Que vérifie le typeur, que vérifie le test ?

**Résultat attendu** : `total=2730`, `par_statut={'pending': 450, 'paid': 2280, 'cancelled': 0}`, `erreur_attendue=amount_cents doit être positif`. Le typeur vérifie la cohérence des annotations ; le test vérifie que l'invariant et le parsing refusent bien les données invalides.

### Dépannage

- Si pyright signale que `raw_status` est `object`, c'est normal : le `in` ne rétrécit pas toujours le type ; ajoutez une variable annotée `status: Status` après la validation ou utilisez `typing.cast` **après** le contrôle runtime, avec un commentaire.
- `isinstance(True, int)` vaut `True` en Python : pour un entier métier, excluez explicitement `bool` si nécessaire.
- Un `# type: ignore` sans code masque aussi les futures erreurs ; utilisez `# type: ignore[code]` et activez `warn_unused_ignores`.

## 2.5 Quiz

1. Une annotation `x: int` empêche-t-elle de passer une chaîne à l'exécution ?
2. Quelle différence entre `NewType("OrderId", str)` et `Annotated[str, "id"]` ?
3. Pourquoi préférer `Sequence[T]` à `list[T]` dans un paramètre ?
4. À quoi sert `Protocol` et comment un objet l'implémente-t-il ?
5. Pourquoi `cast` est-il dangereux et quand est-il acceptable ?

> **À retenir**
> Les types sont un **outil de conception** autant qu'un outil de vérification. Des types précis aux frontières, des structures immuables et des protocoles réduisent les erreurs avant l'exécution ; les tests et la validation runtime restent indispensables pour les valeurs, les invariants et les données externes.

# Module 3 — Dataclasses et modèles de domaine

> **Objectifs**
>
> - Écrire des dataclasses lisibles, immuables et économes en mémoire avec `frozen`, `slots` et `kw_only`.
> - Garantir les invariants du domaine dans `__post_init__` et utiliser `replace`, `field` et `default_factory` à bon escient.
> - Éviter les pièges des valeurs par défaut mutables, de l'héritage et de l'ordre des champs.
> - Choisir entre dataclass, `NamedTuple`, `attrs` et Pydantic selon la couche applicative.
> - Réaliser le TP 3 : modéliser des commandes, lignes et remises avec des objets immuables validés.

**Durée** : 4 h · **Prérequis** : modules 1 et 2, classes Python · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

Une **dataclass** est une classe dont le rôle principal est de porter des données : elle génère `__init__`, `__repr__`, `__eq__` (et éventuellement `__lt__`, `__hash__`) à partir des annotations de champs. Elle ne remplace pas une classe métier qui a un comportement riche, mais elle excelle pour les **valeurs**, les **DTO**, les **configurations** et les **modèles de domaine** simples. Le gain est moins de code répétitif, une meilleure lisibilité et une représentation uniforme dans les logs et le débogueur.

Le point crucial est que les dataclasses **ne valident pas** les données par défaut : `OrderLine(quantity=-3, unit_price_cents=0)` se construit sans erreur. Pour un objet interne, on peut garantir les invariants dans `__post_init__` et lever `ValueError` ; pour des données externes (JSON, CSV, formulaire, API), il faut d'abord un parseur ou un modèle Pydantic qui vérifie types et contraintes. Mélanger les deux responsabilités conduit soit à des objets internes qui contiennent des valeurs incohérentes, soit à des objets de domaine lourds chargés de la sérialisation et de la validation de protocole.

L'**immutabilité** (`frozen=True`) est un outil de conception puissant : un objet immuable est plus facile à raisonner, à partager entre threads, à utiliser comme clé de dictionnaire ou d'ensemble (si tous ses champs sont hachables) et à tester. Elle a un coût : chaque modification crée un nouvel objet via `dataclasses.replace`. Pour les valeurs métier (argent, identifiant, intervalle, ligne de commande), ce compromis est souvent excellent. Pour de grands objets mutés en boucle, une structure mutable bien encapsulée peut être plus adaptée.

`slots=True` génère des `__slots__` : les instances n'ont plus de `__dict__`, ce qui réduit la mémoire et accélère légèrement l'accès aux attributs. En contrepartie, on ne peut plus ajouter d'attributs dynamiques et certains mécanismes (pickle, héritage multiple, introspection) demandent de la vigilance. `kw_only=True` force l'utilisation de mots-clés à la construction, ce qui évite les erreurs d'ordre et facilite l'ajout de champs ; c'est particulièrement utile pour les dataclasses d'héritage ou les objets à nombreux paramètres. Ces options sont disponibles à partir de Python 3.10.

## 3.1 Syntaxe, options et pièges

```python
from __future__ import annotations

from dataclasses import dataclass, field, fields, replace


@dataclass(frozen=True, slots=True, kw_only=True)
class RetryPolicy:
    attempts: int = 3
    backoff_seconds: tuple[float, ...] = field(default_factory=lambda: (0.5, 1.0, 2.0))
    jitter: bool = True

    def __post_init__(self) -> None:
        if self.attempts < 1:
            raise ValueError("attempts doit être >= 1")
        if any(delay < 0 for delay in self.backoff_seconds):
            raise ValueError("les délais doivent être positifs")


policy = RetryPolicy(attempts=4)
slower = replace(policy, attempts=5, jitter=False)
print(repr(slower))
print([f.name for f in fields(RetryPolicy)])
```

Les options principales :

| Option | Effet | Quand l'utiliser |
|---|---|---|
| `frozen=True` | Interdit la réaffectation des champs | Valeurs métier, clés, objets partagés |
| `slots=True` | Supprime `__dict__` par instance | Beaucoup d'instances, mémoire maîtrisée |
| `kw_only=True` | Construction uniquement par mots-clés | Héritage, paramètres nombreux, lisibilité |
| `order=True` | Génère les comparaisons d'ordre | Tri simple de valeurs ; attention à la cohérence |
| `eq=False` | Désactive l'égalité générée | Identité d'objet ou égalité personnalisée |
| `unsafe_hash=True` | Génère un hash sans `frozen` | À éviter sauf besoin précis et maîtrisé |

Les **pièges classiques** :

- **Valeur par défaut mutable** : `items: list[str] = []` lève une erreur à la définition ; utilisez `field(default_factory=list)`. Pour un objet immuable, préférez `tuple` plutôt que `list`.
- **Champs mutables dans un objet `frozen`** : `frozen=True` empêche de réassigner l'attribut, pas de modifier une liste contenue. Pour une vraie immutabilité, utilisez des types immuables (`tuple`, `frozenset`, `MappingProxyType` ou une copie défensive).
- **Héritage et ordre des champs** : les champs sans valeur par défaut ne peuvent pas suivre un champ avec valeur par défaut dans la même classe. `kw_only=True` réduit ce problème ; sinon, déclarez les champs requis d'abord ou utilisez `field(default=...)` avec discernement.
- **`__post_init__` et `frozen`** : pour normaliser un champ dans un objet gelé, utilisez `object.__setattr__(self, "name", value)` avec parcimonie, ou préférez un `classmethod` de construction qui calcule les valeurs avant l'instanciation.
- **`asdict` profond** : `dataclasses.asdict` copie récursivement les objets ; sur de gros graphes ou des objets non-dataclass, il peut être coûteux ou surprenant. Écrivez une sérialisation explicite pour les API et les logs.

## 3.2 Invariants, validation et comportement

Une dataclass de domaine doit garantir ce qu'elle affirme. Si `Order` possède des lignes, elle ne doit pas pouvoir exister avec une liste vide ; si `Quantity` est un entier, elle ne doit pas accepter `-1` ; si un intervalle a un début et une fin, le début doit précéder la fin. Ces règles vont dans `__post_init__` ou dans des types dédiés (`Quantity`, `Money`, `DateRange`) qui centralisent la validation et rendent le domaine plus expressif.

```python
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Interval:
    start: int
    end: int

    def __post_init__(self) -> None:
        if self.end < self.start:
            raise ValueError("end doit être >= start")

    @property
    def length(self) -> int:
        return self.end - self.start

    def overlaps(self, other: Interval) -> bool:
        return self.start < other.end and other.start < self.end


a = Interval(1, 5)
b = Interval(4, 8)
print(f"length={a.length} overlaps={a.overlaps(b)}")
```

Les méthodes et propriétés ajoutent du comportement sans transformer l'objet en fourre-tout : `length`, `overlaps`, `total_cents` sont des dérivations naturelles des champs. En revanche, une méthode qui appelle une base de données, écrit un fichier ou fait un appel HTTP ne devrait pas vivre dans une dataclass de domaine : elle appartient à un service ou à un adaptateur. Cette séparation rend les objets testables et indépendants de l'infrastructure.

Pour la sérialisation, distinguez les besoins : un log ou un debug peut utiliser un `dict` explicite ; une API externe doit avoir un schéma stable et versionné ; un stockage interne peut préférer un format binaire ou colonnaire. `asdict` est pratique pour un debug rapide, mais pour une API, écrivez `to_dict()` avec les noms de champs publics et ne sérialisez pas les champs internes. À l'inverse, ne mettez pas de `from_dict` tolérant dans la dataclass si les données viennent de l'extérieur : faites valider par Pydantic, puis convertissez en dataclass de domaine.

`InitVar` permet de passer un paramètre d'initialisation non stocké, utile pour une validation contextuelle (par exemple un `clock` ou une liste de devises autorisées). Utilisez-le rarement : un paramètre qui n'est pas un état de l'objet est souvent le signe qu'il faut une fonction de construction ou un service. Les `ClassVar` ne sont pas des champs d'instance et ne participent pas à `__init__`, `__eq__` ou `asdict`.

## 3.3 Dataclass, NamedTuple, attrs, Pydantic : lequel choisir ?

| Outil | Points forts | Limites | Usage typique |
|---|---|---|---|
| **dataclass** | Standard, lisible, options `frozen/slots/kw_only`, peu de magie | Pas de validation ni parsing intégrés, pas de JSON Schema | Domaine, DTO internes, configuration, résultats |
| **NamedTuple** | Immuable, tuple, compatible avec le déballage et l'indexation | Moins flexible pour les méthodes, champs moins explicites, égalité avec tuple | Petites valeurs retournées, compatibilité tuple |
| **attrs** | Très riche (validators, converters, slots, frozen), mature | Dépendance externe, API plus large | Bibliothèques, projets qui veulent des validateurs légers |
| **Pydantic** | Parsing/validation, coercition contrôlée, JSON Schema, sérialisation, erreurs détaillées | Plus lourd, coercition à connaître, orienté frontières | Entrées API, fichiers, env, événements, configuration |

La règle pratique : **Pydantic à l'extérieur, dataclasses à l'intérieur**. Un événement JSON devient un modèle Pydantic validé, puis est converti en dataclass de domaine (ou en objets métier) pour le traitement. Les résultats internes, les options de calcul et les valeurs métier sont des dataclasses. Si le projet est petit et que les frontières sont peu nombreuses, Pydantic partout peut être pragmatique ; si le domaine est riche et testé intensivement, les dataclasses immuables sont plus légères et plus explicites. Documentez la convention dans le projet pour éviter que chaque module invente la sienne.

## 3.4 TP 3 — Domaine commande et lignes de commande

**Objectif** : modéliser une commande immuable avec lignes, invariants, total et remise, sans dépendance externe.

```python
from __future__ import annotations

from dataclasses import dataclass, replace


@dataclass(frozen=True, slots=True)
class OrderLine:
    sku: str
    quantity: int
    unit_price_cents: int

    def __post_init__(self) -> None:
        if not self.sku:
            raise ValueError("sku requis")
        if self.quantity <= 0:
            raise ValueError("quantite doit etre positive")
        if self.unit_price_cents < 0:
            raise ValueError("prix negatif interdit")

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents


@dataclass(frozen=True, slots=True)
class Order:
    id: str
    lines: tuple[OrderLine, ...]
    coupon: str | None = None

    def __post_init__(self) -> None:
        if not self.id:
            raise ValueError("id requis")
        if not self.lines:
            raise ValueError("une commande doit avoir au moins une ligne")
        skus = [line.sku for line in self.lines]
        if len(skus) != len(set(skus)):
            raise ValueError("sku en double")

    @property
    def total_cents(self) -> int:
        return sum(line.total_cents for line in self.lines)

    def with_discount(self, percent: int) -> Order:
        if not 0 <= percent <= 100:
            raise ValueError("remise hors bornes")
        discounted = tuple(
            replace(
                line,
                unit_price_cents=(line.unit_price_cents * (100 - percent) + 50) // 100,
            )
            for line in self.lines
        )
        return replace(self, lines=discounted, coupon=f"pct-{percent}")


order = Order(
    id="cmd-1042",
    lines=(
        OrderLine("SKU-A", 2, 1290),
        OrderLine("SKU-B", 1, 450),
        OrderLine("SKU-C", 3, 990),
    ),
)
reduced = order.with_discount(10)
print(f"total={order.total_cents} lignes={len(order.lines)}")
print(f"total_remise={reduced.total_cents} coupon={reduced.coupon}")
print(f"origine_inchangee={order.total_cents == 6000 and order.coupon is None}")
try:
    OrderLine("SKU-X", 0, 100)
except ValueError as exc:
    print(f"erreur_attendue={exc}")
```

**Travail demandé** :

1. Expliquez pourquoi `order` reste inchangée après `with_discount` et pourquoi `coupon` change.
2. Ajoutez une méthode `add_line(line: OrderLine) -> Order` qui refuse un SKU déjà présent et retourne une nouvelle commande.
3. Ajoutez une propriété `quantity_total` et une méthode `summary() -> str` lisible.
4. Remplacez le calcul de remise par un objet `Discount` (`kind: Literal["percent", "fixed"]`) sans casser l'immutabilité. Où placez-vous la validation ?
5. Discutez : faut-il convertir `Order` en modèle Pydantic pour l'envoyer à une API ? Proposez une fonction de sérialisation explicite et un schéma de réponse.

**Résultat attendu** : `total=6000 lignes=3`, `total_remise=5400 coupon=pct-10`, `origine_inchangee=True`, `erreur_attendue=quantite doit etre positive`. Le calcul de remise arrondit au centime le plus proche par ligne ; selon la règle métier, une remise peut s'appliquer au total ou par ligne : documentez le choix et testez les arrondis.

### Dépannage

- **`ValueError: mutable default <class 'list'> for field ...`** : remplacez `= []` par `field(default_factory=list)`, ou utilisez un `tuple` immuable.
- **`TypeError: non-default argument follows default argument`** : ordonnez les champs ou activez `kw_only=True`.
- **`FrozenInstanceError`** : vous essayez de réaffecter un champ d'un objet gelé ; créez une copie avec `replace` ou revoyez la conception.

## 3.5 Quiz

1. Pourquoi une dataclass `frozen=True` n'est-elle pas forcément immuable en profondeur ?
2. Quelle différence entre `default=[]` et `default_factory=list` ?
3. Quand utiliser `slots=True` et quels effets secondaires peut-il avoir ?
4. Pourquoi préférer Pydantic à la dataclass pour un JSON entrant ?
5. Que génère `order=True` et quels risques cela pose-t-il ?

> **À retenir**
> La dataclass est l'outil idéal pour un **modèle de domaine léger, lisible et immuable**. Mettez les invariants dans `__post_init__`, les types riches dans des valeurs dédiées, et gardez la validation de données externes à la frontière avec Pydantic. `replace` et `frozen` rendent les transformations explicites et sûres.

# Module 4 — Pydantic v2 aux frontières

> **Objectifs**
>
> - Valider, normaliser et sérialiser des données externes avec Pydantic v2.
> - Utiliser `Field`, `ConfigDict`, `field_validator`, `model_validator`, `Annotated` et les types contraints.
> - Modéliser des unions discriminées, des objets imbriqués et des erreurs de validation exploitables.
> - Configurer les applications avec `pydantic-settings` et protéger les secrets.
> - Réaliser le TP 4 : valider des événements JSON de commande et rapporter précisément les erreurs.

**Durée** : 4 h 30 · **Prérequis** : modules 2 et 3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

Une frontière est un endroit où des données **non fiables** entrent dans le programme : requête HTTP, message de file, ligne CSV, fichier JSON, variable d'environnement, réponse d'un service tiers. Ces données ont des types incertains (`dict[str, Any]` après `json.loads`), des champs manquants, des valeurs hors plage, des noms inattendus et parfois des types incohérents (un nombre envoyé comme chaîne). Pydantic transforme ces données en **modèles typés et validés** : il convertit si la coercition est autorisée, rejette sinon, fournit des erreurs structurées et produit un schéma JSON.

Pydantic v2 est une réécriture profonde : le cœur de validation est en Rust, les performances sont nettement meilleures, et les API ont changé. Les habitudes v1 (`parse_obj`, `.dict()`, `@validator`, `class Config`) ne doivent plus être utilisées dans du code neuf. En v2, on utilise `model_validate`, `model_validate_json`, `model_dump`, `model_dump_json`, `@field_validator`, `@model_validator`, `model_config = ConfigDict(...)`, `TypeAdapter`, `Annotated` et les types `pydantic` dédiés. Vérifiez la documentation de votre version : les détails de coercition et les options de sérialisation évoluent.

Pydantic ne remplace pas les dataclasses ni le typage statique : il **complète** le typage à l'exécution pour les données externes. Un modèle Pydantic est mutable par défaut (sauf `frozen=True`) et orienté parsing/sérialisation ; une dataclass gelée est légère et orientée domaine. Le flux recommandé est : `JSON -> Pydantic (valider/normaliser) -> dataclass/objet domaine (traiter) -> Pydantic (schéma de réponse) ou sérialisation explicite`. Dans les petits projets, on peut garder Pydantic jusqu'au bout, mais documentez la convention.

## 4.1 Modèles, champs et configuration

```python
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Sku = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: Sku
    quantity: int = Field(gt=0, le=100)
    unit_price_cents: int = Field(ge=0)

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents


class Order(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    event_id: str = Field(min_length=1)
    order_id: str = Field(min_length=1)
    currency: Literal["EUR", "USD"]
    items: list[LineItem] = Field(min_length=1)
    status: Literal["created", "paid", "cancelled"] = "created"
    total_cents: int = Field(ge=0)
```

`ConfigDict` remplace la classe `Config` de v1. Options utiles : `extra="forbid"` pour refuser les champs inconnus (souvent souhaitable pour un contrat d'API), `extra="ignore"` pour tolérer des champs supplémentaires (utile pour un flux évolutif), `str_strip_whitespace=True`, `strict=True` pour désactiver la coercition implicite, `frozen=True` pour rendre l'instance immuable, `from_attributes=True` pour construire depuis un objet (ORM, dataclass), `populate_by_name=True` pour accepter noms de champs et alias, `validate_assignment=True` pour valider aussi les mutations.

`Field` porte les contraintes et les métadonnées : `gt`, `ge`, `lt`, `le`, `min_length`, `max_length`, `pattern`, `description`, `examples`, `alias`, `validation_alias`, `serialization_alias`, `exclude=True`. Les contraintes peuvent aussi s'exprimer avec `Annotated` et des types comme `StringConstraints`, `conint`, `condecimal` ou `Field` dans un alias de type ; `Annotated` est souvent plus réutilisable et plus lisible pour un type métier partagé. Pour les types spéciaux, Pydantic fournit `EmailStr`, `AnyUrl`, `IPvAnyAddress`, `SecretStr`, `HttpUrl`, `PaymentCardNumber`, etc. ; certains exigent des dépendances optionnelles (`EmailStr` nécessite `email-validator`), donc vérifiez vos dépendances et vos besoins de réseau.

La **coercition** est le point à connaître : par défaut, Pydantic convertit certaines valeurs (`"12"` vers `12`, `"2026-12-24"` vers `datetime`, `"true"` vers `True` selon le mode). C'est pratique pour les formulaires et les CSV, mais dangereux pour un contrat strict où `1` et `"1"` ont des sens différents. Utilisez `strict=True` sur les modèles critiques ou des validateurs explicites pour refuser les conversions non voulues. En mode JSON, les dates ISO sont acceptées ; en mode Python strict, elles peuvent être refusées. Testez les deux chemins (`model_validate` et `model_validate_json`).

## 4.2 Validateurs, unions discriminées et typage avancé

Les **validateurs de champ** s'exécutent sur un champ ; `mode="before"` reçoit la valeur brute, `mode="after"` la valeur déjà validée. Les **validateurs de modèle** s'exécutent après validation de tous les champs et peuvent vérifier des invariants croisés (`mode="after"`) ou prétraiter l'ensemble (`mode="before"`). Les validateurs doivent être des `classmethod` (sauf cas particuliers) et lever `ValueError` ou `PydanticCustomError` ; Pydantic transforme l'erreur en `ValidationError` avec un emplacement (`loc`) et un message.

```python
from __future__ import annotations

from typing import Annotated, Literal, Union
from pydantic import BaseModel, Field, TypeAdapter, field_validator, model_validator


class Payment(BaseModel):
    kind: Literal["payment"]
    amount_cents: int = Field(gt=0)
    currency: str

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> object:
        return value.upper() if isinstance(value, str) else value

    @field_validator("currency")
    @classmethod
    def known_currency(cls, value: str) -> str:
        if value not in {"EUR", "USD"}:
            raise ValueError("devise non supportee")
        return value


class Refund(BaseModel):
    kind: Literal["refund"]
    payment_id: str
    amount_cents: int = Field(gt=0)
    reason: str | None = None


class OrderEnvelope(BaseModel):
    order_id: str
    events: list[Annotated[Union[Payment, Refund], Field(discriminator="kind")]]

    @model_validator(mode="after")
    def check_refunds(self) -> OrderEnvelope:
        paid = sum(e.amount_cents for e in self.events if isinstance(e, Payment))
        refunded = sum(e.amount_cents for e in self.events if isinstance(e, Refund))
        if refunded > paid:
            raise ValueError("remboursement superieur aux paiements")
        return self


adapter = TypeAdapter(Annotated[Union[Payment, Refund], Field(discriminator="kind")])
event = adapter.validate_python({"kind": "payment", "amount_cents": 1290, "currency": "eur"})
assert isinstance(event, Payment)
print(f"event={type(event).__name__} currency={event.currency} amount={event.amount_cents}")
```

Les **unions discriminées** sont indispensables dès qu'un champ `kind`/`type` existe : elles évitent des messages d'erreur confus et accélèrent la validation. Déclarez le champ discriminant comme `Literal` dans chaque variante. Pour les données hétérogènes sans discriminant naturel, utilisez `TypeAdapter` et testez les cas ambigus ; Pydantic essaie les variantes dans l'ordre et signale les erreurs. `RootModel` sert quand le modèle est une liste ou un scalaire à la racine (`RootModel[list[Item]]`) ; `TypeAdapter` est plus léger pour valider un type sans créer de classe.

Les validateurs ne doivent pas contenir d'appels réseau, d'accès base ou d'effets de bord lents : ils font partie de la validation, doivent être déterministes et rapides. Pour une contrainte qui dépend d'une ressource externe (devise autorisée dans une base, stock disponible), validez la forme dans Pydantic puis faites la vérification métier dans un service, avec une erreur adaptée. Cela garde les modèles testables et réutilisables.

## 4.3 Erreurs, sérialisation, schéma et configuration

`ValidationError` expose `errors()` : une liste de dictionnaires avec `type`, `loc`, `msg`, `input`, `ctx` (selon le cas). Pour une API, convertissez ces erreurs en réponse structurée (code, champ, message) sans exposer de détails internes ou de valeurs sensibles. Ne loguez pas l'entrée complète en cas d'erreur si elle peut contenir des données personnelles ; loggez le type d'erreur, l'emplacement et un identifiant de corrélation. Pour un fichier de données, produisez un rapport par ligne avec les numéros de ligne et poursuivez le traitement si le métier l'exige.

```python
from pydantic import BaseModel, Field, ValidationError


class RefundRequest(BaseModel):
    payment_id: str
    amount_cents: int = Field(gt=0)


try:
    RefundRequest.model_validate({"payment_id": "p-1", "amount_cents": -5, "extra": "x"})
except ValidationError as exc:
    for error in exc.errors():
        print(error["loc"], error["type"], error["msg"])
```

La sérialisation : `model_dump()` renvoie un `dict` Python, `model_dump_json()` une chaîne JSON. Les options `exclude`, `exclude_none`, `exclude_unset`, `by_alias`, `mode="json"` contrôlent le résultat ; `model_dump(mode="json")` convertit les dates, `Decimal` et autres types en valeurs JSON. Pour une API, définissez un modèle de réponse distinct du modèle d'entrée : ne renvoyez pas les champs internes, les secrets ou les champs non demandés. Les alias permettent de mapper un contrat externe (`orderId`) vers un nom Python (`order_id`) sans polluer le domaine ; utilisez `Field(alias="orderId")` et `populate_by_name=True` si vous voulez accepter les deux.

`model_json_schema()` génère un JSON Schema, utile pour documenter une API, générer un client ou valider un contrat dans une autre langue. Vérifiez que les contraintes et descriptions sont présentes, et versionnez le schéma si des consommateurs en dépendent. Pour les champs calculés, `@computed_field` les inclut dans la sérialisation et le schéma ; ils ne sont pas acceptés en entrée : ne les utilisez pas pour recevoir une valeur du client.

Pour la **configuration**, `pydantic-settings` étend Pydantic avec `BaseSettings` et `SettingsConfigDict` : variables d'environnement, fichier `.env`, préfixe, secrets (`SecretStr`), validation au démarrage. Une configuration invalide doit faire échouer le démarrage avec un message clair, pas provoquer une erreur obscure au milieu d'une requête. Ne loggez jamais les valeurs de `SecretStr` directement ; affichez `**********` et contrôlez les traces.

```python
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

    database_url: str
    api_token: SecretStr
    max_batch_size: int = 500
```

## 4.4 TP 4 — Valider des événements JSON

**Objectif** : définir un contrat de commande, normaliser une devise, refuser les champs inconnus, produire des erreurs exploitables et valider une union discriminée.

```python
from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    field_validator,
    model_validator,
)


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str = Field(min_length=1, max_length=32)
    quantity: int = Field(gt=0, le=100)
    unit_price_cents: int = Field(ge=0)


class OrderCreated(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    event_id: str = Field(min_length=1)
    order_id: str = Field(min_length=1)
    currency: Literal["EUR", "USD"]
    items: list[LineItem] = Field(min_length=1)

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @model_validator(mode="after")
    def check_total(self) -> OrderCreated:
        if self.total_cents > 10_000_000:
            raise ValueError("montant de commande trop eleve")
        return self

    @property
    def total_cents(self) -> int:
        return sum(item.quantity * item.unit_price_cents for item in self.items)


class PaymentEvent(BaseModel):
    kind: Literal["payment"]
    order_id: str
    amount_cents: int = Field(gt=0)


class RefundEvent(BaseModel):
    kind: Literal["refund"]
    order_id: str
    amount_cents: int = Field(gt=0)
    reason: str | None = None


Event = Annotated[Union[PaymentEvent, RefundEvent], Field(discriminator="kind")]
adapter = TypeAdapter(Event)

payload = """
{
  "event_id": "evt-1",
  "order_id": "cmd-1042",
  "currency": " eur ",
  "items": [
    {"sku": "SKU-A", "quantity": 2, "unit_price_cents": 1290},
    {"sku": "SKU-B", "quantity": 1, "unit_price_cents": 450}
  ]
}
"""
order = OrderCreated.model_validate_json(payload)
print(f"commande={order.order_id} devise={order.currency} total={order.total_cents}")

bad_payload = """
{
  "event_id": "evt-2",
  "order_id": "cmd-1043",
  "currency": "GBP",
  "items": [{"sku": "SKU-A", "quantity": 0, "unit_price_cents": 100, "extra": true}]
}
"""
try:
    OrderCreated.model_validate_json(bad_payload)
except ValidationError as exc:
    locs = sorted(".".join(str(part) for part in err["loc"]) for err in exc.errors())
    print(f"erreurs={len(locs)} locs={locs}")

payment = adapter.validate_python({"kind": "payment", "order_id": "cmd-1042", "amount_cents": 3030})
refund = adapter.validate_python({"kind": "refund", "order_id": "cmd-1042", "amount_cents": 500})
print(f"evenements={type(payment).__name__},{type(refund).__name__}")
print(f"json_schema_champs={len(OrderCreated.model_json_schema()['properties'])}")
```

**Travail demandé** :

1. Pourquoi `currency: " eur "` devient-il `"EUR"` ? À quel moment le validateur intervient-il par rapport à la validation `Literal` ?
2. Ajoutez une contrainte `pattern` sur `sku` et un champ optionnel `coupon` avec une longueur maximale. Vérifiez le JSON Schema généré.
3. Modifiez `OrderCreated` pour accepter un alias externe `orderId` et produire `order_id` en sortie. Quelles options de `ConfigDict` sont nécessaires ?
4. Ajoutez une variante `CancelledEvent` à l'union discriminée avec un champ `reason` obligatoire. Testez un événement de `kind` inconnu : que contient l'erreur ?
5. Écrivez une fonction `parse_orders(lines: Iterable[str]) -> tuple[list[OrderCreated], list[dict[str, object]]]` qui valide chaque ligne JSON, retourne les modèles valides et un rapport d'erreurs sans s'arrêter à la première ligne invalide.

**Résultat attendu** : `commande=cmd-1042 devise=EUR total=3030`, puis `erreurs=3 locs=...` (les trois erreurs sont la devise `GBP`, la quantité `0` et le champ `extra` interdit), `evenements=PaymentEvent,RefundEvent`, et un nombre de champs du schéma cohérent avec votre modèle. Les emplacements exacts dépendent de l'ordre de validation et de la version de Pydantic ; l'important est de vérifier que chaque erreur pointe le bon champ et que les données valides sont normalisées.

### Dépannage

- **`ValidationError` avec `extra_forbidden`** : un champ inconnu est présent ; soit le contrat doit l'accepter (`extra="ignore"` ou champ explicite), soit le client est fautif.
- **Une date ou un entier est refusé en mode `strict=True`** : Pydantic ne fait plus de coercition ; adaptez le mode de validation (`model_validate_json` vs Python) ou convertissez explicitement.
- **Un validateur `after` ne voit pas les champs modifiés par un autre validateur** : l'ordre d'exécution suit l'ordre de déclaration des champs et des validateurs ; préférez un `model_validator(mode="after")` pour les invariants croisés.
- **`EmailStr` échoue à l'import** : installez `email-validator` ou utilisez une validation `str` avec un validateur explicite.

## 4.5 Quiz

1. Quelles sont les quatre responsabilités d'un modèle Pydantic à la frontière ?
2. Quelle différence entre `field_validator(mode="before")` et `mode="after"` ?
3. Pourquoi une union discriminée est-elle préférable à une union simple ?
4. Pourquoi ne pas mettre un appel HTTP dans un validateur Pydantic ?
5. Quels risques y a-t-il à sérialiser directement le modèle d'entrée dans la réponse d'une API ?

> **À retenir**
> Pydantic v2 est la **porte d'entrée validante** du programme : il transforme des données incertaines en modèles fiables, avec des erreurs localisées et un schéma. Gardez les validateurs purs et rapides, utilisez les unions discriminées, séparez les modèles d'entrée et de sortie, et laissez le domaine aux dataclasses et aux objets métier.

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

# Module 6 — Structure, configuration, CLI, erreurs et logs

> **Objectifs**
>
> - Organiser un projet Python en couches claires, sans cycles d'import et avec un point d'entrée unique.
> - Concevoir une hiérarchie d'exceptions utile, préserver les causes et mapper les erreurs vers des codes de sortie.
> - Charger et valider la configuration avec `pydantic-settings`, sans secret dans le code ni dans les logs.
> - Construire une CLI robuste avec `argparse` (ou `typer`), des logs structurés et une séparation propre des responsabilités.
> - Réaliser l'atelier : une CLI configurée qui ingère un fichier JSONL, journalise et retourne un résumé exploitable.

**Durée** : 4 h · **Prérequis** : modules 1 à 4 · **Atelier associé** : CLI configurée et journalisée.

## 6.0 Comprendre les concepts

Un projet qui grandit devient difficile à modifier moins à cause de la syntaxe Python qu'à cause de ses **dépendances**. Si le module de validation importe la base de données, si la CLI contient la logique métier, si les erreurs sont des chaînes de caractères et si la configuration est lue par `os.environ` à trente endroits, chaque changement devient risqué. La structure, les erreurs, la configuration et les logs sont donc des choix d'architecture, pas de la décoration.

Une architecture simple repose sur des **couches** : `domain` (valeurs et règles métier pures), `application` (cas d'usage, orchestration), `adapters` (fichiers, API, base, sous-processus), `entrypoints` (CLI, serveur HTTP, tâche planifiée). La règle de dépendance est que les couches internes ne connaissent pas les couches externes : le domaine ne doit pas importer `argparse`, `requests` ou `pandas`. Les adaptateurs implémentent des interfaces définies par l'application ; on peut alors remplacer un fichier par une API ou une base en test sans réécrire le métier. Pour un petit script, on peut garder un seul module, mais dès qu'il y a deux sources de données et des tests, cette séparation paie.

La **configuration** est tout ce qui varie entre environnements : chemins, URLs, niveaux de log, limites, secrets, timeouts. Elle ne doit pas être codée en dur et ne doit pas être lue au hasard dans les fonctions. Chargez-la une fois au démarrage dans un objet typé et validé (`pydantic-settings`), puis injectez-le dans les composants. Une configuration invalide doit provoquer un échec immédiat et un message clair, avec le nom de la variable fautive mais pas sa valeur si elle est secrète. Les secrets (`SecretStr`) ne doivent jamais être affichés, sérialisés dans les logs ou inclus dans une réponse d'erreur.

Les **logs** servent à comprendre ce qui s'est passé en production, pas à remplacer un débogueur. Préférez des événements structurés (JSON) avec un niveau, un message stable, un identifiant de corrélation, des champs métier (nombre de lignes, identifiant de lot) et la durée. N'écrivez pas de données personnelles, de tokens ou de contenu de fichier dans les logs. Séparez les flux : les résultats machine sur `stdout`, les diagnostics et erreurs sur `stderr` ; une CLI peut ainsi être pipelineée sans polluer sa sortie. Les niveaux `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` doivent être utilisés avec discernement : une erreur attendue et gérée (ligne invalide rejetée) est un `warning` ou une métrique, pas un `critical`.

## 6.1 Structure d'un projet et gestion des imports

Un projet moderne utilise souvent le **layout `src`** :

```text
orders/
  pyproject.toml
  uv.lock
  src/
    orders/
      __init__.py
      domain/
        models.py
        errors.py
      application/
        ingest.py
      adapters/
        jsonl.py
        parquet.py
      config.py
      logging.py
      cli.py
  tests/
    test_models.py
    test_ingest.py
```

Le layout `src` évite d'importer accidentellement le dossier local au lieu du paquet installé et encourage à tester le paquet tel qu'il sera distribué. Le fichier `__init__.py` reste minimal : il ne doit pas importer tous les sous-modules ni exécuter du code au chargement, sinon un import crée des effets de bord et des cycles. Déclarez l'interface publique dans `__all__` si vous voulez la stabiliser.

Les **cycles d'import** apparaissent quand deux modules s'importent mutuellement. Solutions : déplacer les types partagés dans un module bas, inverser la dépendance avec une interface, ou utiliser `TYPE_CHECKING` pour les imports uniquement destinés aux annotations. `TYPE_CHECKING` ne masque pas un vrai cycle à l'exécution : il ne doit servir qu'aux types.

L'**injection de dépendances** n'a pas besoin d'un framework. Passez les collaborateurs en paramètres : une fonction `ingest(path, repository, logger, settings)` est plus testable qu'une fonction qui instancie `Repository()` en interne. Pour les cas simples, des `Protocol` décrivent les interfaces ; pour les tests, un faux objet en mémoire remplace le fichier ou la base. Évitez les singletons globaux et les objets de configuration mutables partagés ; ils rendent les tests dépendants de l'ordre et compliquent la concurrence.

## 6.2 Erreurs : hiérarchie, contexte et codes de sortie

Définissez une exception de base par application (`OrdersError`) et des sous-classes par catégorie (`ConfigError`, `InputError`, `NotFoundError`, `TransientError`). Les couches basses lèvent des erreurs précises ; les couches hautes les traduisent en message utilisateur ou en code de sortie. Ne masquez jamais une erreur inattendue avec `except Exception: pass` ; si vous devez nettoyer une ressource, utilisez `try/finally` ou un gestionnaire de contexte. Pour préserver la cause, utilisez `raise NewError("contexte") from exc` et n'affichez la trace complète qu'en mode debug ou dans les logs internes.

```python
from __future__ import annotations


class OrdersError(Exception):
    """Erreur de base de l'application."""

    code = "ORDERS_ERROR"


class ConfigError(OrdersError):
    code = "CONFIG_ERROR"


class InputError(OrdersError):
    code = "INPUT_ERROR"


class InvalidOrderError(InputError):
    code = "INVALID_ORDER"

    def __init__(self, line_no: int, reason: str) -> None:
        super().__init__(f"ligne {line_no}: {reason}")
        self.line_no = line_no
        self.reason = reason
```

Une CLI doit mapper les erreurs vers des **codes de sortie** documentés : `0` succès, `1` erreur applicative attendue (fichier invalide, validation), `2` erreur d'usage (arguments invalides, géré par `argparse`), éventuellement `3` erreur temporaire. Le code de sortie fait partie du contrat d'automatisation ; ne changez pas sa signification sans raison. Pour les erreurs de validation par lot, décidez si la CLI continue et retourne un résumé avec code `1`, ou si elle s'arrête à la première erreur ; les deux sont valables, mais doivent être explicites et testés.

Les messages doivent être **actionnables** : indiquez le fichier, la ligne, le champ et la correction attendue, sans exposer de secret ni de contenu sensible. Un message `invalid input` oblige l'utilisateur à ouvrir le code ; `ligne 42: quantity doit être > 0` permet d'agir. Pour les erreurs techniques, ajoutez un identifiant de corrélation que l'on retrouve dans les logs.

## 6.3 Configuration, CLI et logs structurés

`argparse` suffit pour une CLI simple et ne crée aucune dépendance. Pour une CLI riche (sous-commandes, complétion, aide colorée), `typer` ou `click` sont pratiques, mais ajoutez-les consciemment et épinglez-les. Quelle que soit la bibliothèque, gardez la logique dans une fonction ou un service testable et limitez la couche CLI à l'analyse des arguments, l'appel du cas d'usage et le formatage de la sortie.

Les logs standard peuvent être formatés en JSON avec un `logging.Formatter` personnalisé. Utilisez `logger.info("ingestion terminee", extra={"extra_fields": {"lignes": 100, "rejets": 2}})` et un formateur qui fusionne ces champs. Évitez la concaténation de chaînes dans les messages (`f"..."`) : utilisez les arguments de formatage pour que le niveau désactivé ne coûte rien et pour garder des messages stables. En bibliothèque, créez un logger par module (`logging.getLogger(__name__)`) et n'appelez pas `basicConfig()` à l'import ; laissez l'entrypoint configurer le logging.

## 6.4 Atelier — CLI configurée, erreurs et journalisation

**Objectif** : lire un fichier JSONL, valider les commandes, journaliser en JSON, retourner un résumé et un code de sortie.

```python
from __future__ import annotations

import argparse
import json
import logging
import sys
import tempfile
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict


class OrdersError(Exception):
    code = "ORDERS_ERROR"


class ConfigError(OrdersError):
    code = "CONFIG_ERROR"


class InputError(OrdersError):
    code = "INPUT_ERROR"


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ATELIER_", extra="ignore")

    batch_size: int = Field(default=100, gt=0)
    log_level: str = "INFO"
    strict: bool = True


class OrderRecord(BaseModel):
    order_id: str = Field(min_length=1)
    amount_cents: int = Field(gt=0)
    currency: str = Field(min_length=3, max_length=3)


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        extra = getattr(record, "extra_fields", None)
        if isinstance(extra, dict):
            payload.update(extra)
        return json.dumps(payload, ensure_ascii=False, sort_keys=True)


def build_logger(settings: AppSettings) -> logging.Logger:
    logger = logging.getLogger("atelier.orders")
    logger.handlers.clear()
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
    logger.setLevel(settings.log_level.upper())
    logger.propagate = False
    return logger


def ingest(path: Path, logger: logging.Logger) -> dict[str, int]:
    if not path.exists():
        raise InputError(f"fichier introuvable: {path}")
    valid = 0
    rejected = 0
    with path.open(encoding="utf-8") as handle:
        for line_no, raw in enumerate(handle, start=1):
            if not raw.strip():
                continue
            try:
                OrderRecord.model_validate_json(raw)
                valid += 1
            except ValidationError as exc:
                rejected += 1
                logger.warning(
                    "ligne rejetee",
                    extra={"extra_fields": {"ligne": line_no, "erreurs": len(exc.errors())}},
                )
    logger.info(
        "ingestion terminee",
        extra={"extra_fields": {"valides": valid, "rejets": rejected}},
    )
    return {"valides": valid, "rejets": rejected}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="orders")
    sub = parser.add_subparsers(dest="command", required=True)
    ingest_cmd = sub.add_parser("ingest", help="ingerer un fichier JSONL")
    ingest_cmd.add_argument("path", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    try:
        settings = AppSettings()
    except ValidationError as exc:
        print(f"configuration invalide: {exc.error_count()} erreur(s)", file=sys.stderr)
        return 2
    logger = build_logger(settings)
    args = build_parser().parse_args(argv)
    if args.command != "ingest":
        return 2
    try:
        summary = ingest(args.path, logger)
    except OrdersError as exc:
        logger.error("echec", extra={"extra_fields": {"code": exc.code}})
        print(f"erreur: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(summary, sort_keys=True))
    return 0


with tempfile.TemporaryDirectory() as tmp:
    sample = Path(tmp) / "orders.jsonl"
    sample.write_text(
        '{"order_id":"o1","amount_cents":1290,"currency":"EUR"}\n'
        '{"order_id":"o2","amount_cents":-1,"currency":"EUR"}\n'
        '{"order_id":"o3","amount_cents":450,"currency":"USD"}\n',
        encoding="utf-8",
    )
    code = main(["ingest", str(sample)])
    print(f"exit={code}")
    missing_code = main(["ingest", str(Path(tmp) / "absent.jsonl")])
    print(f"exit_absent={missing_code}")
```

**Travail demandé** :

1. Pourquoi le message JSON de succès est-il sur `stdout` tandis que les logs sont sur `stderr` ? Que se passe-t-il si on redirige `stdout` vers un fichier ?
2. Ajoutez une option `--limit` ou une configuration `ATELIER_BATCH_SIZE` et vérifiez que la valeur invalide échoue au démarrage.
3. Remplacez `JsonFormatter` par un format texte lisible en développement, choisi par une variable d'environnement. Comment évitez-vous d'afficher deux fois les lignes de log ?
4. Ajoutez une erreur `NotFoundError` distincte et faites-lui produire un code de sortie différent. Documentez les codes dans l'aide de la CLI.
5. Écrivez un test de `ingest` avec un faux logger et un fichier temporaire ; testez le cas fichier absent, le cas vide et le cas avec lignes invalides.

**Résultat attendu** : sur `stdout`, `{"rejets": 1, "valides": 2}` puis `exit=0` ; sur `stderr`, des lignes JSON `warning` et `info` avec les champs `ligne`, `erreurs`, `valides`, `rejets`. Pour le fichier absent : `erreur: fichier introuvable: ...` et `exit_absent=1`.

### Dépannage

- **Les logs apparaissent en double** : un handler parent propage le message ; mettez `logger.propagate = False` ou configurez uniquement le logger racine.
- **La configuration n'est pas lue** : vérifiez le préfixe `env_prefix`, le nom exact de la variable et que `BaseSettings` est instancié au démarrage, pas à l'import.
- **Un cycle d'import apparaît** : déplacez les types partagés, inversez la dépendance ou importez sous `TYPE_CHECKING` uniquement pour les annotations.
- **Une erreur de clé `extra_fields` inattendue** : `extra` de logging doit être un dictionnaire plat ; ne passez pas un objet Pydantic ou un secret.

## 6.5 Quiz

1. Pourquoi le layout `src` est-il préféré pour un paquet distribué ?
2. Quelle est la règle de dépendance entre domaine, application et adaptateurs ?
3. Pourquoi ne faut-il pas afficher la trace complète d'une erreur à l'utilisateur final ?
4. Quels champs mettre dans un log structuré d'ingestion, et lesquels ne jamais y mettre ?
5. Pourquoi séparer `stdout` et `stderr` dans une CLI ?

> **À retenir**
> Un projet maintenable a des **couches** avec des dépendances orientées vers le domaine, une **configuration validée au démarrage**, des **erreurs typées** avec un code de sortie documenté et des **logs structurés** sans secrets. La CLI reste mince : elle analyse les arguments, appelle un cas d'usage et formate le résultat.

# Module 7 — Async, I/O et concurrence

> **Objectifs**
>
> - Distinguer concurrence, parallélisme, charge I/O et charge CPU, et choisir le bon modèle d'exécution.
> - Écrire des coroutines `asyncio` correctes : tâches, timeouts, annulation, limites de concurrence et gestion des erreurs.
> - Savoir quand utiliser threads, processus ou exécuteurs, et éviter les appels bloquants dans la boucle d'événements.
> - Concevoir des retries, des timeouts et une backpressure adaptés à un service externe.
> - Réaliser l'atelier : téléchargements concurrents avec limite, timeout, retry et rapport exploitable.

**Durée** : 4 h 30 · **Prérequis** : modules 2, 6, notions de systèmes et de réseaux · **Atelier associé** : téléchargement concurrent avec limites et timeouts.

## 7.0 Comprendre les concepts

La **concurrence** consiste à avoir plusieurs opérations en cours dans la même période ; le **parallélisme** consiste à les exécuter simultanément sur plusieurs cœurs. Pour les charges **I/O-bound** (attente réseau, disque, base), la concurrence asynchrone ou les threads réduisent le temps total passé à attendre. Pour les charges **CPU-bound** (calcul, chiffrement, compression, parsing lourd), les threads Python ne parallélisent pas le code Python à cause du **GIL** (verrou global de l'interpréteur) ; il faut des processus ou des bibliothèques qui libèrent le GIL (NumPy, certaines opérations C). Depuis Python 3.13, un mode sans GIL expérimental existe, mais il ne change pas la règle de conception : mesurez et choisissez selon la charge.

`asyncio` utilise une **boucle d'événements** : une seule thread exécute des coroutines qui rendent la main à chaque `await` sur une opération non bloquante. Une coroutine qui appelle `time.sleep(5)`, `requests.get()` ou un calcul long **bloque toute la boucle** et empêche les autres tâches d'avancer. C'est l'erreur la plus fréquente : mélanger du code bloquant avec `async`. Pour les bibliothèques réseau, utilisez des clients asynchrones (`httpx.AsyncClient`, `aiohttp`) ; pour une opération bloquante ponctuelle, exécutez-la dans un thread (`asyncio.to_thread`) ou un exécuteur.

Le **backpressure** consiste à limiter la quantité de travail en cours pour ne pas saturer la mémoire, les connexions ou le service distant. Un `asyncio.Semaphore` limite la concurrence ; une file bornée (`asyncio.Queue(maxsize=...)`) limite le tampon producteur/consommateur ; un lot (`batch`) limite le nombre d'éléments traités ensemble. Sans limite, `asyncio.gather` sur 100 000 tâches peut ouvrir trop de connexions, déclencher des erreurs de rate limit et consommer beaucoup de mémoire. Les timeouts et l'annulation sont aussi des mécanismes de protection : une opération distante doit avoir une durée maximale, et une annulation doit laisser les ressources dans un état propre (`async with`, `try/finally`).

## 7.1 asyncio : coroutines, tâches et annulation

```python
import asyncio


async def fetch(order_id: str, delay: float) -> str:
    await asyncio.sleep(delay)
    return f"ok:{order_id}"


async def bounded(ids: list[str], limit: int) -> list[str]:
    semaphore = asyncio.Semaphore(limit)

    async def one(order_id: str) -> str:
        async with semaphore:
            try:
                return await asyncio.wait_for(fetch(order_id, 0.01), timeout=0.05)
            except asyncio.TimeoutError:
                return f"timeout:{order_id}"

    return list(await asyncio.gather(*(one(order_id) for order_id in ids)))


print(asyncio.run(bounded(["o1", "o2", "o3"], limit=2)))
```

`async def` définit une coroutine ; elle ne s'exécute que lorsqu'elle est `await`ée ou planifiée comme tâche. `asyncio.create_task(coro)` planifie l'exécution concurrente et retourne un `Task` ; il faut le conserver et l'attendre, sinon une exception peut être perdue et la tâche peut être ramassée par le GC. `asyncio.gather` attend plusieurs awaitables et peut propager la première exception ou retourner les exceptions avec `return_exceptions=True` ; `asyncio.as_completed` permet de traiter les résultats au fur et à mesure.

`asyncio.wait_for(awaitable, timeout)` annule l'opération si elle dépasse le délai et lève `asyncio.TimeoutError` (dans les versions récentes, `TimeoutError` intégré). Depuis Python 3.11, `async with asyncio.timeout(delay):` est plus lisible mais n'est pas disponible en 3.10 ; le cours utilise `wait_for` pour rester compatible. L'**annulation** est coopérative : une tâche annulée reçoit `asyncio.CancelledError` à son prochain `await` ; elle doit nettoyer dans un `finally` et ne doit pas avaler l'annulation. Un `except Exception` n'attrape pas `CancelledError` (qui hérite de `BaseException`), ce qui est volontaire ; ne faites pas `except BaseException: pass`.

Pour lancer du code bloquant sans bloquer la boucle :

```python
import asyncio
import time


def calcul_lent() -> int:
    time.sleep(0.05)
    return 42


async def main() -> None:
    result = await asyncio.to_thread(calcul_lent)
    print(result)


asyncio.run(main())
```

Pour un volume de calcul CPU pur, préférez `concurrent.futures.ProcessPoolExecutor` ou une bibliothèque vectorisée ; `to_thread` reste limité par le GIL. Pour des opérations de disque ou des appels réseau synchrones dans une application async, `to_thread` est souvent un bon compromis. Attention aux limites du pool de threads par défaut et à la taille des données échangées.

## 7.2 Threads, processus, timeouts et retries

`concurrent.futures.ThreadPoolExecutor` et `ProcessPoolExecutor` partagent une API simple (`submit`, `map`, `as_completed`). Les threads partagent la mémoire : protégez les structures mutées avec `threading.Lock`, ou mieux, évitez l'état partagé et faites communiquer les threads par files (`queue.Queue`). Les processus ne partagent pas la mémoire : les arguments et résultats sont sérialisés (pickle), ce qui a un coût et interdit les objets non sérialisables (connexions, lambdas). Les fonctions exécutées dans un processus doivent être importables au niveau module, surtout avec la méthode de démarrage `spawn` (macOS/Windows).

Un **timeout** doit exister à chaque frontière réseau et ne doit pas être confondu avec un timeout de connexion : définissez un timeout de connexion, de lecture et global si le client le permet. Un **retry** ne s'applique qu'aux erreurs **transitoires** (timeout, 429, 502/503, coupure réseau) et jamais aux erreurs de validation ou d'authentification. Utilisez un nombre limité de tentatives, un backoff exponentiel avec **jitter** aléatoire pour éviter que tous les clients retentent au même instant, et respectez l'en-tête `Retry-After` quand il existe. Rendez les opérations **idempotentes** ou utilisez une clé d'idempotence, sinon un retry peut créer deux commandes ou deux paiements.

Pour un service distant, limitez la concurrence (`Semaphore`), appliquez un débit maximal (rate limiter) et mesurez : latence p50/p95/p99, taux d'erreur, nombre de retries, taille des files. Un retry qui transforme une panne en tempête de requêtes est pire que l'échec rapide. Le **circuit breaker** (ouvrir le circuit après N échecs, attendre, tester à nouveau) et le **bulkhead** (isoler les pools de ressources) sont des patrons utiles pour les systèmes critiques ; pour un petit script, des timeouts, des limites et des retries bornés suffisent souvent.

## 7.3 Atelier — Téléchargements concurrents bornés

**Objectif** : simuler des appels réseau avec `asyncio`, limiter la concurrence, appliquer un timeout, réessayer une erreur transitoire et produire un rapport déterministe.

```python
from __future__ import annotations

import asyncio
from collections import Counter


attempts: Counter[str] = Counter()


async def fetch(order_id: str) -> str:
    attempts[order_id] += 1
    if order_id == "o2" and attempts[order_id] == 1:
        raise ConnectionError("erreur transitoire simulee")
    if order_id == "o3":
        await asyncio.sleep(0.2)
    else:
        await asyncio.sleep(0.005)
    return f"ok:{order_id}"


async def fetch_with_retry(order_id: str, semaphore: asyncio.Semaphore) -> tuple[str | None, str | None]:
    async with semaphore:
        for attempt in range(1, 4):
            try:
                result = await asyncio.wait_for(fetch(order_id), timeout=0.05)
                return result, None
            except asyncio.TimeoutError:
                return None, "timeout"
            except ConnectionError:
                if attempt == 3:
                    return None, "echec"
                await asyncio.sleep(0.001)
    return None, "echec"


async def main() -> None:
    semaphore = asyncio.Semaphore(2)
    results = await asyncio.gather(
        *(fetch_with_retry(order_id, semaphore) for order_id in ["o1", "o2", "o3", "o4"])
    )
    successes = sorted(result for result, error in results if error is None and result)
    failures = sorted(
        f"{order_id}:{error}"
        for order_id, (result, error) in zip(["o1", "o2", "o3", "o4"], results)
        if error is not None
    )
    print(f"ok={successes}")
    print(f"echecs={failures}")
    print(f"tentatives_o2={attempts['o2']}")
    print(f"total_tentatives={sum(attempts.values())}")


asyncio.run(main())
```

**Travail demandé** :

1. Pourquoi `o3` échoue-t-il en timeout sans être retenté ? Dans quel cas un timeout doit-il être retenté ?
2. Ajoutez un backoff exponentiel avec jitter entre les tentatives de `o2`. Comment testez-vous le déterminisme sans rendre le test fragile ?
3. Remplacez le `Semaphore(2)` par une file bornée producteur/consommateur. Quelle est la différence de comportement quand la source est plus rapide que le consommateur ?
4. Mesurez le temps total avec une limite de 1, 2 et 4. Pourquoi le gain n'est-il pas toujours linéaire ?
5. Que se passe-t-il si `fetch` appelle `time.sleep(0.05)` au lieu de `await asyncio.sleep(0.05)` ? Corrigez avec `to_thread`.

**Résultat attendu** : `ok=['ok:o1', 'ok:o2', 'ok:o4']`, `echecs=['o3:timeout']`, `tentatives_o2=2`, `total_tentatives=5`. Le temps total est d'environ 0,05 s (le timeout de `o3`) et non la somme des durées ; `o2` est retenté une fois après son erreur transitoire.

### Dépannage

- **La boucle est bloquée** : un appel synchrone (`time.sleep`, `requests`, lecture lourde) a été fait sans `await` ; utilisez une bibliothèque async ou `to_thread`.
- **`RuntimeError: asyncio.run() cannot be called from a running event loop`** : vous appelez `asyncio.run` dans une coroutine ou un notebook ; utilisez `await` directement dans la coroutine.
- **Une tâche ne s'exécute jamais** : une coroutine créée sans `create_task` ou sans `await` n'est pas planifiée.
- **Le programme ne se termine pas** : une tâche ou un exécuteur n'a pas été attendu/arrêté ; annulez les tâches et fermez les clients dans un `finally`.

## 7.4 Quiz

1. Quelle différence entre concurrence et parallélisme ?
2. Pourquoi `time.sleep` est-il interdit dans une coroutine asyncio ?
3. Quand utiliser threads, processus, et `asyncio` ?
4. Quelles erreurs faut-il retenter, et lesquelles ne faut-il jamais retenter ?
5. À quoi sert la backpressure, et comment l'implémenter avec asyncio ?

> **À retenir**
> Choisissez le modèle d'exécution selon la charge : `asyncio` pour les I/O non bloquantes, threads pour les I/O bloquantes, processus pour le CPU. Bornez toujours la concurrence, mettez des timeouts à chaque frontière, retentez uniquement le transitoire et laissez l'annulation nettoyer les ressources.

# Module 8 — Tests, qualité et CI/CD

> **Objectifs**
>
> - Écrire des tests utiles qui vérifient des comportements et des cas limites, avec `unittest` ou `pytest`.
> - Utiliser fixtures, paramétrage, mocks, `tmp_path` et `monkeypatch` à bon escient, sans sur-mocker.
> - Configurer ruff, mypy/pyright, la couverture, pre-commit et une CI reproductible avec uv.
> - Comprendre ce que la couverture mesure, ce qu'elle ne mesure pas, et comment lutter contre les tests fragiles.
> - Réaliser le TP 6 : suite de tests, configuration qualité et workflow CI.

**Durée** : 5 h · **Prérequis** : modules 1 à 6 · **TP associé** : TP 6.

## 8.0 Comprendre les concepts

Un **test** est une exécution contrôlée du code qui vérifie une attente. Les tests unitaires ciblent une fonction ou un objet isolé, les tests d'intégration vérifient la collaboration de plusieurs composants (fichier + validation + agrégation, par exemple), les tests de bout en bout traversent la CLI ou l'API complète. La pyramide des tests n'est pas une loi : elle rappelle que trop de tests E2E lents et fragiles coûtent cher, tandis que des tests unitaires bien ciblés donnent un retour rapide. Pour un pipeline de données, les tests d'intégration sur des échantillons réalistes sont souvent les plus précieux.

Un bon test est **déterministe**, **isolé**, **lisible** et **rapide**. Déterministe : pas d'horloge réelle, pas d'aléatoire non seedé, pas de réseau, pas de base partagée. Isolé : il ne dépend pas de l'ordre d'exécution ni des résidus d'un autre test. Lisible : le nom décrit le comportement attendu (`test_rejette_quantite_negative`), la structure suit Arrange-Act-Assert et les assertions sont explicites. Rapide : la suite complète doit pouvoir tourner à chaque modification ; les tests lents vont dans une suite séparée (marqueur `integration` ou `slow`).

Le **mock** remplace une frontière lente ou non déterministe (appel HTTP, base, horloge, système de fichiers) pour contrôler le scénario et vérifier les interactions. Il ne doit pas remplacer la logique métier que l'on veut tester : un test qui mocke tout ne teste que le mock. Préférez les fakes en mémoire (un dépôt qui stocke dans un dictionnaire) aux mocks d'interfaces internes ; utilisez `Mock`/`patch` pour vérifier un effet de bord précis (notification, appel à un client externe) avec `assert_called_once_with`. Pour les fichiers, utilisez un répertoire temporaire (`tmp_path` dans pytest, `TemporaryDirectory` dans `unittest`).

La **couverture** mesure les lignes ou branches exécutées par les tests ; 100 % de couverture ne garantit pas l'absence de bugs, et une couverture faible indique des zones non testées. Utilisez-la comme indicateur, pas comme objectif absolu : un seuil sur les modules critiques et une revue des branches non couvertes sont plus utiles qu'un pourcentage global. Les tests de **mutation** (par exemple avec `mutmut` ou `cosmic-ray`) vérifient si les tests détectent des changements volontaires du code ; ils sont lents mais révèlent les assertions faibles.

L'**outillage** libère l'attention pour la conception : `ruff` pour lint et formatage (très rapide), `mypy` ou `pyright` pour le typage, `pytest` pour les tests, `pre-commit` pour exécuter les contrôles avant commit, `uv` pour verrouiller et installer les dépendances. La **CI** rejoue les mêmes commandes que le développeur dans un environnement propre, sur plusieurs versions de Python si nécessaire. Une CI qui ne peut pas être reproduite localement devient une boîte noire ; documentez les commandes dans le README et dans `pyproject.toml`.

## 8.1 Écrire et organiser les tests

Avec `pytest`, les tests sont des fonctions `test_*`, les assertions sont natives (`assert x == y`), et les **fixtures** fournissent des ressources avec un cycle de vie clair (création, yield, nettoyage). Le **paramétrage** (`@pytest.mark.parametrize`) évite de dupliquer un test pour plusieurs entrées. Les builtins `tmp_path`, `monkeypatch`, `capsys` couvrent les fichiers, variables d'environnement et sorties standard sans dépendance externe.

```pytest
from pathlib import Path
import pytest
from orders.domain import OrderLine, InvalidOrderError


@pytest.mark.parametrize(
    ("quantity", "price", "expected"),
    [(1, 100, 100), (3, 250, 750), (0, 100, None)],
)
def test_total_ligne(quantity: int, price: int, expected: int | None) -> None:
    if expected is None:
        with pytest.raises(InvalidOrderError):
            OrderLine("SKU-A", quantity, price)
    else:
        assert OrderLine("SKU-A", quantity, price).total_cents == expected


def test_ecrit_le_rapport(tmp_path: Path) -> None:
    target = tmp_path / "rapport.json"
    write_report(target, {"valides": 3})
    assert target.read_text(encoding="utf-8").startswith("{")
```

Avec `unittest`, les tests sont des méthodes d'une classe héritant de `TestCase`, les assertions sont des méthodes (`assertEqual`, `assertRaises`, `assertRaisesRegex`), et `subTest` permet de regrouper des cas sans s'arrêter au premier échec. `unittest.mock.patch` remplace un attribut pendant un bloc `with`. `unittest` est dans la bibliothèque standard, ce qui est pratique pour un projet sans dépendance de test ; `pytest` est plus concis et dispose d'un écosystème riche de plugins. Choisissez une convention et évitez de mélanger les deux styles dans un même dépôt, sauf migration planifiée.

Les **cas à tester** pour un domaine ou un pipeline :

1. Cas nominal avec des valeurs représentatives.
2. Cas limites : zéro, négatif, maximum, chaîne vide, liste vide, date à minuit, changement de mois/année, fuseau horaire.
3. Erreurs attendues : bon type d'exception, bon message ou code, pas d'effet de bord partiel.
4. Invariants : un objet valide reste valide après une transformation, une remise ne rend pas un total négatif.
5. Idempotence : relancer le traitement sur le même lot donne le même résultat.
6. Données invalides : ligne rejetée, fichier vide, colonne manquante, doublon, encodage, BOM.
7. Sérialisation : aller-retour JSON/Parquet, schéma stable, champs optionnels.

**Tests fragiles (flaky)** : ils échouent aléatoirement à cause du temps, de l'ordre, du réseau, du fuseau horaire ou de l'état partagé. Injectez une horloge, un générateur aléatoire seedé, un répertoire temporaire et des clients factices. Utilisez des timeouts généreux pour les tests d'intégration et marquez-les pour ne pas les exécuter à chaque sauvegarde. Évitez les `sleep` dans les tests ; attendez un événement ou une condition avec une limite.

## 8.2 Qualité, pré-commit et CI

`pyproject.toml` centralise la configuration des outils. Exemple minimal :

```toml
[tool.ruff]
line-length = 100
target-version = "py310"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "RUF"]
ignore = ["E501"]

[tool.mypy]
python_version = "3.10"
strict = true
warn_unused_ignores = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q --strict-markers"
markers = ["integration: tests lents ou dependants de l'environnement"]

[tool.coverage.run]
branch = true
source = ["orders"]

[tool.coverage.report]
show_missing = true
skip_covered = true
```

`ruff` remplace flake8, isort et black dans de nombreux projets : `ruff check .` pour le lint, `ruff format .` pour le formatage, `ruff check --fix .` pour les corrections sûres. Activez les règles par catégorie (`E`, `F`, `I`, `B`, `UP`, `SIM`, `RUF`) et ajoutez `S` (bandit) pour la sécurité si pertinent. `mypy --strict` ou `pyright` en mode strict détecte les erreurs de types ; commencez par les modules critiques et étendez progressivement, avec des exceptions explicites plutôt qu'un `# type: ignore` global.

Le fichier `.pre-commit-config.yaml` exécute les contrôles rapides avant chaque commit : `ruff`, `ruff-format`, `mypy` sur les fichiers modifiés, détection de secrets, vérification des fins de ligne. Ne mettez pas de tests lents dans pre-commit ; réservez-les à la CI ou à un hook manuel. Les hooks doivent être installés (`pre-commit install`) et la CI doit exécuter les mêmes contrôles pour éviter les contournements locaux.

Un workflow GitHub Actions typique :

```yaml
name: ci
on: [push, pull_request]

jobs:
  quality:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python: ["3.10", "3.12", "3.13"]
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          enable-cache: true
      - run: uv python install ${{ matrix.python }}
      - run: uv sync --frozen --all-groups
      - run: uv run ruff check .
      - run: uv run ruff format --check .
      - run: uv run mypy src tests
      - run: uv run pytest --cov=orders --cov-report=term-missing
```

`uv sync --frozen` installe exactement les versions du lockfile et échoue si le lockfile n'est pas à jour ; c'est ce que l'on veut en CI. En local, `uv lock` met à jour le lockfile après un changement de dépendances, et `uv run` synchronise l'environnement avant d'exécuter la commande. Pour la **publication**, `uv build` produit wheel et sdist, `uv publish` envoie sur PyPI avec un token stocké dans les secrets CI ; ne publiez jamais depuis un poste avec des identifiants en clair.

La **sécurité de la chaîne CI** compte : épinglez les actions par SHA pour les workflows sensibles, limitez les permissions (`permissions: contents: read`), n'exécutez pas de code de PR non fiable avec des secrets, et auditez les dépendances (`pip-audit`, `uv x pip-audit` ou l'outil équivalent). Le module 9 approfondit ces aspects.

## 8.3 TP 6 — Suite de tests, qualité et CI

**Objectif** : écrire une suite `unittest` exécutable sans dépendance externe, couvrir les cas nominaux et limites, utiliser un mock pour une frontière, et fournir la configuration qualité/CI.

```python
from __future__ import annotations

import io
import unittest
from dataclasses import dataclass
from typing import Callable
from unittest.mock import Mock


class InvalidOrderError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class OrderLine:
    sku: str
    quantity: int
    unit_price_cents: int

    def __post_init__(self) -> None:
        if not self.sku:
            raise InvalidOrderError("sku obligatoire")
        if self.quantity <= 0:
            raise InvalidOrderError("quantite doit etre positive")
        if self.unit_price_cents < 0:
            raise InvalidOrderError("prix unitaire negatif")

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents


def apply_discount(total_cents: int, percent: int) -> int:
    if total_cents < 0:
        raise InvalidOrderError("total negatif")
    if not 0 <= percent <= 100:
        raise InvalidOrderError("remise hors bornes")
    return total_cents * (100 - percent) // 100


def finalize_order(order_id: str, total_cents: int, notifier: Callable[[str, int], None]) -> dict[str, object]:
    if total_cents <= 0:
        raise InvalidOrderError("total nul ou negatif")
    notifier(order_id, total_cents)
    return {"order_id": order_id, "total_cents": total_cents}


class TestOrderLine(unittest.TestCase):
    def test_total_nominal(self) -> None:
        line = OrderLine("SKU-A", 3, 250)
        self.assertEqual(line.total_cents, 750)

    def test_quantite_negative_refusee(self) -> None:
        with self.assertRaisesRegex(InvalidOrderError, "quantite"):
            OrderLine("SKU-A", 0, 100)
        with self.assertRaisesRegex(InvalidOrderError, "quantite"):
            OrderLine("SKU-A", -1, 100)

    def test_sku_vide_refuse(self) -> None:
        with self.assertRaisesRegex(InvalidOrderError, "sku"):
            OrderLine("", 1, 100)

    def test_remise_nominale_et_bornes(self) -> None:
        self.assertEqual(apply_discount(6000, 10), 5400)
        self.assertEqual(apply_discount(6000, 0), 6000)
        self.assertEqual(apply_discount(6000, 100), 0)
        for percent in (-1, 101):
            with self.subTest(percent=percent):
                with self.assertRaisesRegex(InvalidOrderError, "remise"):
                    apply_discount(6000, percent)


class TestFinalizeOrder(unittest.TestCase):
    def test_notifie_une_fois(self) -> None:
        notifier = Mock()
        result = finalize_order("cmd-1", 5400, notifier)
        notifier.assert_called_once_with("cmd-1", 5400)
        self.assertEqual(result["total_cents"], 5400)

    def test_ne_notifie_pas_en_erreur(self) -> None:
        notifier = Mock()
        with self.assertRaises(InvalidOrderError):
            finalize_order("cmd-1", 0, notifier)
        notifier.assert_not_called()


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestOrderLine)
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(TestFinalizeOrder))
    buffer = io.StringIO()
    result = unittest.TextTestRunner(stream=buffer, verbosity=0).run(suite)
    print(f"ok={result.wasSuccessful()} tests={result.testsRun} echecs={len(result.failures) + len(result.errors)}")
```

**Travail demandé** :

1. Pourquoi les tests `test_quantite_negative_refusee` et `test_remise_nominale_et_bornes` regroupent-ils plusieurs assertions ? Quel est l'intérêt de `subTest` ?
2. Ajoutez un test pour `apply_discount` avec un total négatif et un test pour un entier très grand. Que se passe-t-il si le pourcentage est un flottant ?
3. Transformez la suite `unittest` en tests `pytest` avec `@pytest.mark.parametrize`. Quels gains de lisibilité et quelles différences de comportement ?
4. Ajoutez un test d'intégration qui écrit un fichier JSONL temporaire, exécute la CLI du module 6 et vérifie le code de sortie et le résumé.
5. Proposez un seuil de couverture et une stratégie de CI pour un projet de 5 personnes. Quels tests devez-vous garder hors de pre-commit ?

**Résultat attendu** : `ok=True tests=6 echecs=0`. Le test du notifier vérifie l'appel exact et l'absence d'appel en cas d'erreur ; les tests de remise couvrent les bornes 0 et 100 et les valeurs invalides.

### Dépannage

- **`unittest` ne trouve pas les tests** : le fichier doit correspondre à `test*.py`, la classe hériter de `TestCase`, et les méthodes commencer par `test`.
- **Un test passe seul mais échoue en suite** : état partagé, variable globale, fichier non nettoyé ou ordre de dépendance ; isolez avec des fixtures et des temporaires.
- **`pytest` ne trouve pas le paquet** : avec un layout `src`, installez le projet en mode éditable (`uv sync`) ou configurez `pythonpath` ; ne bricolez pas `sys.path` dans chaque test.
- **Un test de temps est instable** : remplacez `sleep` et l'horloge réelle par une horloge injectée ou un événement ; marquez les tests réellement lents.

## 8.4 Quiz

1. Quelle différence entre test unitaire, d'intégration et de bout en bout ?
2. Pourquoi un mock ne doit-il pas remplacer la logique métier testée ?
3. Que mesure la couverture de code, et que ne mesure-t-elle pas ?
4. Pourquoi `uv sync --frozen` est-il préférable en CI ?
5. Comment rendre déterministes les tests dépendant du temps, du hasard ou de fichiers ?

> **À retenir**
> Des tests **déterministes et ciblés** protègent les comportements et les cas limites ; ruff, mypy/pyright, pre-commit et la CI automatisent la qualité sans remplacer la revue. La couverture est un indicateur, pas une preuve, et un lockfile figé rend la CI reproductible.

# Module 9 — Sécurité, supply chain et performance

> **Objectifs**
>
> - Appliquer les défenses essentielles contre l'injection, le path traversal, la désérialisation dangereuse et les secrets exposés.
> - Sécuriser la chaîne d'approvisionnement : lockfile, dépendances, index, audit, SBOM et permissions CI.
> - Mesurer la performance avant d'optimiser et choisir le bon levier : algorithme, structures, mémoire, I/O, vectorisation, concurrence.
> - Réaliser l'atelier : durcir les entrées et le lancement de commandes, puis profiler un pipeline.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 8 · **Atelier associé** : durcir les dépendances et profiler un pipeline.

## 9.0 Comprendre les concepts

La **sécurité applicative** commence par une carte des frontières de confiance : ce qui vient de l'utilisateur, du réseau, d'un fichier importé, d'une variable d'environnement ou d'une dépendance n'est pas fiable. Les attaques classiques ciblent ces frontières : injection SQL ou de commande, traversée de répertoire, désérialisation arbitraire (`pickle`), exécution de code (`eval`), SSRF, XXE, redirection ouverte, upload malveillant, déni de service par expression régulière ou boucle non bornée. La défense consiste à **valider à l'entrée**, **encoder à la sortie**, **utiliser des API sûres** et **limiter les privilèges**, pas à filtrer quelques chaînes interdites.

La **chaîne d'approvisionnement** (supply chain) inclut les dépendances directes et transitives, les outils de build, les actions CI et les images de conteneur. Les risques sont multiples : paquet malveillant ou typosquatting, dépendance compromise, version non verrouillée, script post-installation arbitraire, action GitHub non épinglée, secret exposé dans un log de build. Les contre-mesures sont connues : lockfile avec hashes, index de paquets de confiance, revue des nouvelles dépendances, audit régulier (`pip-audit`), SBOM, permissions minimales en CI, épinglage des actions par SHA, séparation des environnements et rotation des secrets.

La **performance** est une exigence comme une autre : elle se mesure, se définit par des objectifs (latence, débit, mémoire) et se vérifie. Optimiser sans mesurer conduit à complexifier le code sans gain. Profilez d'abord pour trouver le goulot : CPU (algorithme, boucles, parsing), mémoire (structures, copies, fuites), I/O (réseau, disque, base — souvent le vrai coût), ou contention (verrous, pool, GIL). Les leviers les plus rentables sont généralement algorithmiques et architecturaux avant les micro-optimisations : index, cache, lot, format colonnaire, requête SQL correcte, réduction des appels réseau, streaming.

## 9.1 Sécurité du code Python

**Injection** : ne construisez jamais une requête SQL, une commande shell ou un template par concaténation de chaînes. Pour SQL, utilisez des requêtes paramétrées (`cursor.execute("SELECT ... WHERE id = %s", (id,))`), jamais `f"SELECT ... {id}"`. Pour les sous-processus, passez une liste d'arguments et laissez `shell=False` (valeur par défaut) : `subprocess.run(["git", "status"], check=True, capture_output=True, text=True)`. Pour les templates, utilisez un moteur à échappement automatique (Jinja2 en mode autoescape) et ne marquez `safe` que des contenus de confiance. Pour les chemins, résolvez le chemin cible et vérifiez qu'il reste sous le répertoire autorisé avant toute lecture/écriture.

**Désérialisation** : `pickle`, `marshal`, `shelve` et certains formats YAML/XML peuvent exécuter du code ou consommer des ressources dangereuses. Ne désérialisez jamais du `pickle` provenant d'une source non fiable ; préférez JSON ou un format binaire explicitement validé (Pydantic, Avro/Protobuf avec schéma). Avec YAML, utilisez `yaml.safe_load` et jamais `yaml.load` sans loader sûr. Avec XML, désactivez les entités externes (XXE). `eval` et `exec` sur des entrées utilisateur sont à proscrire ; si vous devez évaluer une expression, utilisez un parseur dédié (`ast.literal_eval` pour les littéraux, une bibliothèque d'expressions sûre sinon).

**Chemins et fichiers** : une entrée comme `../../etc/passwd` ou un chemin absolu peut sortir de la racine prévue. Normalisez avec `Path.resolve()` et vérifiez l'appartenance à la racine ; refusez les liens symboliques si nécessaire. Pour les archives ZIP/TAR, vérifiez que chaque membre reste dans le répertoire cible (zip slip) et limitez le nombre de fichiers et la taille décompressée. Écrivez les fichiers temporaires avec des permissions restrictives s'ils contiennent des données sensibles.

**Secrets** : ne mettez jamais de mot de passe, token, clé privée ou chaîne de connexion dans le code, les tests, les logs ou les arguments de commande visibles dans `ps`. Utilisez des variables d'environnement ou un gestionnaire de secrets, un type `SecretStr` qui masque la valeur dans `repr`, et des permissions de fichier minimales (`chmod 600`). Un secret commité doit être considéré comme compromis : révoquez-le et faites-le tourner, même après suppression du commit. Ajoutez une détection de secrets en pre-commit et en CI.

**Réseau et privilèges** : vérifiez TLS par défaut, ne désactivez pas `verify=False` en production, validez les URLs avant de faire une requête côté serveur (SSRF : bloquez les adresses privées, métadonnées cloud et schémas inattendus, ou utilisez une liste d'hôtes autorisés). Exécutez les services avec un utilisateur non root, un système de fichiers en lecture seule si possible, des capacités minimales et des limites de ressources (CPU, mémoire, timeouts). Un conteneur n'est pas une sandbox parfaite : la défense en profondeur reste nécessaire.

## 9.2 Supply chain et CI sécurisée

Le fichier `uv.lock` fixe les versions et les hashes des dépendances ; la CI doit utiliser `uv sync --frozen` pour refuser un environnement non verrouillé. Avant d'ajouter une dépendance, vérifiez son mainteneur, son activité, ses licences, ses dépendances transitives et sa surface d'attaque : une bibliothèque de 2 000 lignes avec 40 dépendances pour parser une date est un mauvais compromis. Utilisez un index de confiance, configurez les sources privées avec authentification et évitez les noms proches de paquets populaires (typosquatting).

Les audits automatisés complètent la revue : `pip-audit` (ou `uv x pip-audit`) compare les dépendances aux bases de vulnérabilités, `safety` est une alternative, et les outils de SBOM (`syft`, `cyclonedx-py`) produisent un inventaire des composants. Un SBOM est utile pour répondre rapidement à une alerte « telle version de bibliothèque est compromise ». Les mises à jour doivent être régulières et testées ; Renovate ou Dependabot peuvent ouvrir des PR, mais la CI et la revue restent la barrière.

En CI, appliquez le **principe du moindre privilège** : `permissions: contents: read` par défaut, secrets uniquement dans les jobs qui en ont besoin, pas de secrets exposés aux pull requests de forks, actions tierces épinglées par SHA plutôt que par tag mutable, et pas d'exécution de scripts téléchargés sans vérification. Séparez les workflows de test, de publication et de déploiement ; la publication doit être déclenchée par un tag ou une protection d'environnement, pas par n'importe quelle branche. Vérifiez les artefacts avant publication (`uv build`, inspection du contenu de la wheel, tests sur la wheel installée dans un environnement neuf).

## 9.3 Performance : mesurer avant d'optimiser

Définissez d'abord l'objectif : par exemple « traiter 100 000 lignes en moins de 10 s avec moins de 512 Mo de mémoire », ou « p95 de la CLI sous 2 s ». Mesurez avec `time.perf_counter`, `timeit` pour les micro-benchmarks, `cProfile`/`pstats` pour le CPU, `tracemalloc` ou `memray` pour la mémoire, `py-spy` pour un processus en production. Pour un service, mesurez p50/p95/p99 et le débit, pas seulement la moyenne. Un benchmark doit être reproductible : même machine, même données, échauffement, plusieurs répétitions, médiane ou intervalle, et pas d'autres processus lourds en parallèle.

Les leviers, du plus au moins rentable :

1. **Algorithme et complexité** : remplacer une recherche linéaire répétée par un dictionnaire ou un tri, éviter les boucles imbriquées, utiliser les bonnes bibliothèques.
2. **I/O et réseau** : réduire le nombre d'appels, regrouper, mettre en cache avec une invalidation claire, utiliser la pagination, le streaming et les formats colonnaires.
3. **Structures et mémoire** : générateurs au lieu de listes intermédiaires, `array`/NumPy pour les grands tableaux numériques, `__slots__`/dataclasses pour de nombreuses instances, éviter les copies inutiles.
4. **Vectorisation** : pandas/NumPy/Polars remplacent les boucles Python sur des millions de lignes.
5. **Concurrence et parallélisme** : I/O avec asyncio/threads, CPU avec processus, avec des limites et des mesures.
6. **Micro-optimisations** : locales, compréhensions, fonctions natives, seulement après profil.

Les caches sont puissants mais dangereux : `functools.lru_cache` garde les résultats en mémoire et peut servir des données périmées ; une clé doit inclure toutes les dimensions qui influencent le résultat. Ne mettez pas en cache des données personnelles sans contrôle d'accès et durée de vie. Pour les flux, préférez le streaming (`yield`, `iterparse`, `chunksize`, `scan_parquet`) plutôt que charger tout en mémoire ; pour les calculs répétés, mesurez le coût du cache avant de l'ajouter.

## 9.4 Atelier — Durcir les entrées et profiler un pipeline

**Objectif** : écrire des fonctions de sécurité élémentaires, lancer une commande sans shell, masquer un secret, agréger un jeu de données et profiler l'agrégation.

```python
from __future__ import annotations

import cProfile
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter


def safe_join(base: Path, user_path: str) -> Path:
    root = base.resolve()
    candidate = (root / user_path).resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError("chemin hors de la racine")
    return candidate


class Secret:
    def __init__(self, value: str) -> None:
        self._value = value

    def reveal(self) -> str:
        return self._value

    def __repr__(self) -> str:
        return "Secret(********)"


def aggregate(rows: list[dict[str, object]]) -> dict[str, int]:
    totals: dict[str, int] = {}
    for row in rows:
        region = str(row["region"])
        amount = int(row["amount_cents"])
        totals[region] = totals.get(region, 0) + amount
    return totals


with TemporaryDirectory() as tmp:
    root = Path(tmp)
    allowed = safe_join(root, "data/entree.csv")
    print(f"chemin_ok={allowed.name == 'entree.csv'}")
    for malicious in ("../secret.txt", "/etc/passwd"):
        try:
            safe_join(root, malicious)
        except ValueError:
            print(f"chemin_refuse_{Path(malicious).name}=True")

    result = subprocess.run(
        [sys.executable, "-c", "print('ok')"],
        capture_output=True,
        text=True,
        timeout=2,
        check=False,
    )
    print(f"commande_ok={result.returncode == 0 and result.stdout.strip() == 'ok'}")

    token = Secret("valeur-tres-secrete")
    print(f"secret_masque={'valeur-tres-secrete' not in repr(token)}")

rows: list[dict[str, object]] = [
    {"order_id": f"o{i}", "region": ("EU", "US", "APAC")[i % 3], "amount_cents": (i % 10) * 100}
    for i in range(2000)
]
start = perf_counter()
totals = aggregate(rows)
elapsed_ms = (perf_counter() - start) * 1000
profile = cProfile.Profile()
profile.runcall(aggregate, rows)
profile_ok = len(profile.getstats()) > 0
print(f"total={sum(totals.values())}")
print(f"egal_naif_optimise={sum(sum(r['amount_cents'] for r in rows if r['region'] == region) for region in totals) == sum(totals.values())}")
print(f"mesure_ms={elapsed_ms:.2f}")
print(f"profile_ok={profile_ok}")
```

**Travail demandé** :

1. Pourquoi `safe_join` refuse-t-il à la fois `../secret.txt` et `/etc/passwd` ? Que se passe-t-il si `root` est un lien symbolique ?
2. Remplacez `subprocess.run([...])` par une version avec `shell=True` et une chaîne contenant une entrée utilisateur. Montrez pourquoi c'est dangereux, sans exécuter de commande malveillante.
3. Ajoutez un chargement YAML sécurisé (`yaml.safe_load`) et un chargement `pickle` refusé pour une source non fiable. Quelles erreurs devez-vous produire ?
4. Transformez l'agrégation en générateur ou en traitement par lots pour réduire la mémoire, puis comparez avec `tracemalloc`. Quelle structure de données choisiriez-vous pour 100 millions de lignes ?
5. Utilisez `cProfile` et `pstats` pour identifier la fonction la plus coûteuse de votre pipeline. Proposez une optimisation et vérifiez-la avec un benchmark reproductible.

**Résultat attendu** : `chemin_ok=True`, `chemin_refuse_secret.txt=True`, `chemin_refuse_passwd=True`, `commande_ok=True`, `secret_masque=True`, `total=900000`, `egal_naif_optimise=True`, `profile_ok=True`. La valeur `mesure_ms` varie selon la machine ; elle n'est pas une assertion de test, seulement une mesure.

### Dépannage

- **`PermissionError` en écrivant dans un dossier temporaire** : vérifiez que le chemin résolu reste sous la racine et que l'utilisateur possède les droits.
- **`yaml.safe_load` refuse une balise** : c'est souvent le comportement voulu ; ne passez pas à `yaml.load` sans loader sûr.
- **Le profilage ralentit fortement le code** : `cProfile` ajoute un surcoût ; utilisez-le pour localiser, puis mesurez sans profileur.
- **Le benchmark varie trop** : augmentez le nombre de répétitions, fixez les données et l'environnement, utilisez la médiane et méfiez-vous du cache CPU ou de l'état partagé.

## 9.5 Quiz

1. Pourquoi `pickle` est-il dangereux pour des données non fiables ?
2. Quelles sont les trois contre-mesures principales contre l'injection de commande ?
3. Que garantit un lockfile, et que ne garantit-il pas ?
4. Pourquoi un cache peut-il introduire un bug de sécurité ou de correction ?
5. Quels indicateurs mesurer pour la performance d'un service, au-delà de la moyenne ?

> **À retenir**
> La sécurité repose sur la **validation aux frontières**, des **API sûres** (paramètres SQL, listes d'arguments, `yaml.safe_load`), la **protection des secrets** et une **supply chain verrouillée et auditée**. La performance se traite par la **mesure**, en priorisant algorithmes, I/O et structures avant les micro-optimisations.

# Module 10 — Projet réel, mise en production et revue de code

> **Objectifs**
>
> - Assembler les briques du cours dans un pipeline de bout en bout : validation, domaine, transformation, stockage et contrôles.
> - Migrer un système legacy par étapes, avec des tests de caractérisation, une coexistence contrôlée et un plan de retour arrière.
> - Packager, versionner, déployer et exploiter un projet Python avec observabilité et documentation utiles.
> - Conduire une revue de code exigeante mais constructive, et gérer la dette technique sans bloquer la livraison.
> - Réaliser l'atelier final : revue complète et plan de mise en production.

**Durée** : 5 h · **Prérequis** : modules 1 à 9 · **Atelier final** : revue complète et plan de mise en production.

## 10.0 Comprendre les concepts

Un **projet réel** n'est pas seulement du code qui passe les tests : c'est un ensemble de décisions, de documents, de contrats et d'opérations qui produisent de la valeur pendant des années. Un pipeline de données doit être compréhensible par un nouvel arrivant, reproductible sur un poste et en CI, observable en production, sécurisé par défaut et réversible en cas de problème. La qualité se voit moins dans l'élégance d'un fichier que dans la capacité de l'équipe à modifier le système sans peur.

Le **legacy** n'est pas synonyme de mauvais code : c'est du code qui fonctionne, dont on dépend, et dont les contraintes ne sont pas toutes documentées. Le réécrire intégralement est rarement la meilleure approche, car les comportements implicites (arrondis, fuseaux, cas limites, dépendances cachées) sont difficiles à retrouver. Préférez une **migration progressive** : caractériser le comportement existant par des tests, isoler une frontière, construire la nouvelle implémentation à côté, comparer les résultats, basculer progressivement et conserver un chemin de retour.

La **mise en production** commence avant le déploiement : un artefact construit une fois et promu entre environnements (build once, deploy many), une configuration injectée par l'environnement, des migrations de schéma rétrocompatibles, un healthcheck, des timeouts et une procédure de rollback. Le **runbook** décrit que faire quand le service tombe : diagnostic, commandes, contacts, décision de rollback, vérification de la reprise. L'**observabilité** fournit les signaux : logs structurés corrélés, métriques (débit, erreurs, latence, saturation), traces pour les requêtes distribuées. Les alertes doivent viser les **symptômes visibles pour l'utilisateur** (taux d'erreur, latence p95, fraîcheur des données) plutôt que chaque cause interne.

La **revue de code** est un exercice de conception et de communication. Une bonne revue vérifie la justesse, les frontières, les cas d'erreur, les tests, la sécurité, la performance et l'exploitabilité ; elle propose des améliorations concrètes, distingue les blocages des suggestions et reste respectueuse. Une PR courte (idéalement moins de 400 lignes) est relue plus utilement qu'un pavé de 3 000 lignes. La **dette technique** est un choix économique : elle doit être nommée, priorisée et remboursée quand elle ralentit l'équipe ou augmente le risque, pas utilisée comme reproche permanent.

## 10.1 Migrer un système legacy sans big bang

Les **tests de caractérisation** capturent le comportement actuel, même imparfait, sur des échantillons réalistes : entrées, sorties, fichiers produits, codes de sortie. Ils servent de filet de sécurité avant de refactorer ; on ne cherche pas à écrire le comportement idéal, mais à figer ce qui ne doit pas changer. Pour un pipeline, conservez des jeux de données d'or (golden files) et comparez les sorties de l'ancien et du nouveau système, en documentant les différences acceptées.

Quelques stratégies de migration :

1. **Étrangleur (strangler fig)** : exposez une façade et faites cohabiter l'ancien et le nouveau module ; migrez progressivement les cas d'usage, puis supprimez l'ancien.
2. **Branche par abstraction** : introduisez une interface (`ProcessOrders`) avec deux implémentations, ancienne et nouvelle ; un drapeau de configuration choisit celle qui est active.
3. **Double écriture / double lecture** : écrivez dans l'ancien et le nouveau stockage, comparez les résultats, puis basculez la lecture ; attention à l'idempotence et aux performances.
4. **Parallélisation des lots** : traitez un petit pourcentage de données avec le nouveau pipeline, comparez les métriques et les écarts, augmentez progressivement.

La **migration de données** est souvent le point le plus risqué : sauvegarde vérifiée, script idempotent, répétition sur une copie, contrôle des volumes et des agrégats, période de lecture seule si nécessaire, rollback testé. Ne supprimez l'ancien système qu'après une période d'observation couvrant au moins un cycle métier complet (fin de mois, clôture comptable, pic saisonnier). Documentez le plan de bascule et les critères de succès avant de commencer.

## 10.2 Packaging, déploiement et observabilité

Un paquet Python se construit avec `uv build` : la wheel est l'artefact installable, le sdist la source. Le `pyproject.toml` déclare le nom, la version, les dépendances, l'entrypoint (`[project.scripts]`) et éventuellement les données statiques. Versionnez selon une convention claire (SemVer ou CalVer) et tenez un changelog ; construisez l'artefact en CI et promouvez-le tel quel. Testez la wheel dans un environnement neuf (`uv venv`, `uv pip install dist/*.whl`) : c'est le meilleur moyen de détecter un fichier manquant ou une dépendance implicite.

Le déploiement dépend de la cible : CLI distribuée, job planifié, conteneur, service HTTP, fonction serverless. Les principes restent proches du **12-factor** : configuration par environnement, logs sur la sortie standard, processus sans état, arrêt propre sur `SIGTERM`, timeouts, démarrage échouant vite si la configuration est invalide. Pour un job, évitez les écritures partiellement visibles : écrivez dans un fichier temporaire puis renommez, ou dans une partition dédiée puis publiez un manifeste. Pour un service, exposez `/healthz` (processus vivant) et `/readyz` (dépendances prêtes) et ne mélangez pas les deux.

Les **signaux d'exploitation** à définir : SLI (indicateurs de niveau de service) comme le taux de succès, la latence p95, la fraîcheur des données ; SLO (objectifs) comme « 99 % des lots traités en moins de 15 minutes » ; alertes sur la consommation du budget d'erreur. Loggez un identifiant de corrélation par requête/lot, des compteurs et des durées ; ne loggez pas les données personnelles. Un tableau de bord minimal vaut mieux qu'une forêt de métriques inutilisées. Préparez un runbook avec les cinq premiers diagnostics à faire et la décision de rollback.

## 10.3 Revue de code et gestion de la dette

Une checklist de revue utile :

1. **Justesse** : le code fait-il ce que la description promet ? Les cas limites et les erreurs sont-ils traités ?
2. **Frontières** : les données externes sont-elles validées ? Le domaine est-il indépendant de l'infrastructure ?
3. **Types et lisibilité** : noms explicites, fonctions courtes, pas de type `Any` inutile, pas de magie cachée.
4. **Erreurs** : exceptions adaptées, causes préservées, pas de `except Exception: pass`, messages actionnables.
5. **Tests** : comportement couvert, cas d'échec, déterminisme, pas de mock inutile.
6. **Sécurité** : entrées non fiables, secrets, dépendances, permissions, injection, chemins.
7. **Performance et coût** : complexité, requêtes N+1, mémoire, appels réseau, absence de mesure si optimisation.
8. **Exploitabilité** : logs, métriques, configuration, migration, rollback, documentation.

Une revue efficace pose des questions plutôt que d'imposer un style ; elle sépare les remarques bloquantes (`must`) des suggestions (`nit`). Pour les décisions structurantes, un **ADR** (Architecture Decision Record) court (contexte, décision, alternatives, conséquences) évite de rediscuter les mêmes choix tous les six mois. Pour la dette, tenez un registre avec impact, coût de remboursement et échéance indicative ; intégrez une part de remboursement dans chaque itération plutôt que d'attendre un « sprint dette » hypothétique.

## 10.4 Atelier final — Pipeline de bout en bout et revue

**Objectif** : assembler validation Pydantic, domaine dataclass, agrégation pandas, stockage Parquet, gestion des rejets et test d'idempotence dans un seul script exécutable.

```python
import json
import tempfile
from dataclasses import asdict, dataclass
from datetime import date
from pathlib import Path
from typing import Literal

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field, ValidationError


class PipelineError(Exception):
    pass


RATES_TO_EUR = {"EUR": 1.0, "USD": 0.92}


class OrderEvent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: str = Field(min_length=1)
    order_id: str = Field(min_length=1)
    customer_id: str = Field(min_length=1)
    region: Literal["EU", "US", "APAC"]
    amount_cents: int = Field(gt=0)
    currency: Literal["EUR", "USD"]
    ordered_at: date


@dataclass(frozen=True, slots=True)
class Order:
    order_id: str
    region: str
    amount_eur_cents: int


def to_domain(event: OrderEvent) -> Order:
    amount_eur = round(event.amount_cents * RATES_TO_EUR[event.currency])
    return Order(order_id=event.order_id, region=event.region, amount_eur_cents=amount_eur)


def process(path: Path, parquet_path: Path) -> dict[str, object]:
    valid: list[Order] = []
    rejected: list[dict[str, object]] = []
    with path.open(encoding="utf-8") as handle:
        for line_no, raw in enumerate(handle, start=1):
            if not raw.strip():
                continue
            try:
                event = OrderEvent.model_validate_json(raw)
            except ValidationError as exc:
                first = exc.errors()[0]
                rejected.append({"ligne": line_no, "champ": str(first["loc"][0])})
                continue
            valid.append(to_domain(event))
    if not valid:
        raise PipelineError("aucune ligne valide")
    frame = pd.DataFrame([asdict(order) for order in valid])
    tmp_path = parquet_path.with_suffix(".tmp.parquet")
    frame.to_parquet(tmp_path, index=False, engine="pyarrow")
    tmp_path.replace(parquet_path)
    reloaded = pd.read_parquet(parquet_path, engine="pyarrow")
    if len(reloaded) != len(valid):
        raise PipelineError("controle de volume echoue")
    return {
        "valides": len(valid),
        "rejets": len(rejected),
        "rejets_detail": rejected,
        "total_eur_cents": int(reloaded["amount_eur_cents"].sum()),
        "parquet_lignes": len(reloaded),
    }


lines = [
    {"event_id": "e1", "order_id": "o1", "customer_id": "c1", "region": "EU", "amount_cents": 2580, "currency": "EUR", "ordered_at": "2026-12-01"},
    {"event_id": "e2", "order_id": "o2", "customer_id": "c2", "region": "EU", "amount_cents": 9900, "currency": "USD", "ordered_at": "2026-12-02"},
    {"event_id": "e3", "order_id": "o3", "customer_id": "c3", "region": "US", "amount_cents": 4500, "currency": "USD", "ordered_at": "2026-12-02"},
    {"event_id": "e4", "order_id": "o4", "customer_id": "c4", "region": "US", "amount_cents": -10, "currency": "USD", "ordered_at": "2026-12-03"},
]

with tempfile.TemporaryDirectory() as tmp:
    tmp_path = Path(tmp)
    source = tmp_path / "events.jsonl"
    target = tmp_path / "orders.parquet"
    source.write_text("\n".join(json.dumps(line) for line in lines) + "\n", encoding="utf-8")
    first = process(source, target)
    second = process(source, target)
    print(json.dumps(first, ensure_ascii=False, sort_keys=True))
    print(f"idempotent={first == second}")
```

**Travail demandé** :

1. Ajoutez une étape de dédoublonnage sur `event_id` et testez deux événements identiques. Quel ordre de priorité choisissez-vous si les montants diffèrent ?
2. Remplacez l'écriture directe par une partition `date=YYYY-MM-DD/` et un manifeste ; comment garantissez-vous qu'un lot partiel n'est jamais publié ?
3. Ajoutez un contrôle de qualité : si le taux de rejet dépasse un seuil configurable, le pipeline échoue avec une erreur explicite. Où stockez-vous les lignes rejetées ?
4. Écrivez un `README` de projet : installation avec uv, commande de lancement, variables d'environnement, format d'entrée/sortie, procédure de rollback et trois métriques à surveiller.
5. Préparez une revue de code de ce script selon la checklist 10.3 : listez trois risques, deux améliorations de structure et un test manquant.

**Résultat attendu** : sur `stdout`, `{"parquet_lignes": 3, "rejets": 1, "rejets_detail": [{"champ": "amount_cents", "ligne": 4}], "total_eur_cents": 15828, "valides": 3}` puis `idempotent=True`. Le fichier Parquet contient trois lignes ; le rejet est isolé sans arrêter le lot.

### Dépannage

- **L'écriture Parquet laisse un fichier `.tmp`** : nettoyez dans un `finally` ou utilisez un répertoire temporaire puis un renommage atomique du fichier final.
- **Le contrôle d'idempotence échoue** : un horodatage, un identifiant aléatoire ou un chemin temporaire est inclus dans le résumé ; rendez la sortie déterministe.
- **Une migration échoue à mi-parcours** : rendez chaque lot reprenable, journalisez le curseur de reprise et vérifiez les volumes avant de basculer la lecture.
- **Personne ne sait déployer** : le README ne contient pas les commandes réelles ou les secrets nécessaires ; documentez le runbook et testez-le sur un environnement de staging.

## 10.5 Quiz

1. Pourquoi les tests de caractérisation sont-ils utiles avant une migration legacy ?
2. Quels éléments doivent figurer dans un runbook de production ?
3. Pourquoi les alertes doivent-elles viser les symptômes plutôt que toutes les causes ?
4. Quels critères rendent une revue de code utile et respectueuse ?
5. Comment distinguer une dette technique prioritaire d'une simple préférence de style ?

> **À retenir**
> Un projet réel combine **code clair**, **tests**, **packaging reproductible**, **déploiement réversible**, **observabilité** et **documentation**. Migrez progressivement avec des tests de caractérisation, revoyez les changements en petites unités et traitez la dette comme un investissement priorisé, pas comme une faute.

# Examen final — Python moderne en pratique

**Durée** : 2 heures · **Matériel autorisé** : calculatrice, notes personnelles d'une page, documentation officielle en ligne en cas d'examen ouvert · **Total** : 100 points.

**Consignes** : répondez de manière concise mais justifiée. Pour les calculs, indiquez la formule et l'unité. Pour le code et les configurations, la lisibilité et la justesse priment sur la longueur. Les corrigés se trouvent en **annexe E**.

## Partie 1 — QCM (20 questions, 1 point chacune)

Pour chaque question, une seule réponse est correcte.

1. À quoi sert principalement `uv.lock` ?
   - A. À remplacer `pyproject.toml`
   - B. À figer les versions et les hashes des dépendances pour des installations reproductibles
   - C. À formater le code Python
   - D. À exécuter les tests en parallèle

2. Que fait `uv sync --frozen` en CI ?
   - A. Met à jour toutes les dépendances vers leurs dernières versions
   - B. Ignore le lockfile et installe les versions les plus récentes
   - C. Installe exactement le lockfile et échoue s'il n'est pas à jour
   - D. Supprime l'environnement virtuel avant de l'utiliser

3. Que change `from __future__ import annotations` dans un module ?
   - A. Les annotations sont évaluées immédiatement à la définition des fonctions
   - B. Toutes les variables deviennent typées à l'exécution
   - C. Le module est compilé en C
   - D. Les annotations sont différées et stockées comme chaînes, ce qui facilite les références avant définition

4. Quel énoncé décrit correctement un `Protocol` ?
   - A. Il impose une héritage explicite pour qu'une classe soit compatible
   - B. Il remplace les dataclasses à l'exécution
   - C. Il définit un contrat structurel : toute classe ayant les méthodes et attributs attendus est compatible
   - D. Il ne peut contenir que des attributs, pas de méthodes

5. Que garantit `@dataclass(frozen=True)` quand la dataclass contient un champ `list[str]` ?
   - A. La liste devient elle-même immuable
   - B. La dataclass devient automatiquement sérialisable en JSON
   - C. La liste est copiée à chaque accès
   - D. La réaffectation des attributs est interdite, mais la liste peut encore être mutée

6. En Pydantic v2, quelle méthode valide une chaîne JSON en modèle ?
   - A. `model_validate_json()`
   - B. `model_dump_json()`
   - C. `parse_obj_json()`
   - D. `model_json_schema()`

7. À quel moment s'exécute un `@field_validator("currency", mode="before")` ?
   - A. Après la validation et la coercition du champ
   - B. Uniquement lors de la sérialisation
   - C. Avant la validation du champ, sur la valeur brute reçue
   - D. Après l'instanciation complète du modèle

8. Que fait `ConfigDict(extra="forbid")` sur un modèle Pydantic ?
   - A. Supprime les champs optionnels
   - B. Refuse les champs inconnus avec une erreur de validation
   - C. Convertit tous les champs en chaînes
   - D. Rend le modèle immuable

9. Pourquoi préférer une union discriminée (`Field(discriminator="kind")`) à une union simple ?
   - A. Elle sélectionne la variante via un champ `Literal`, produit des erreurs ciblées et évite les essais ambigus
   - B. Elle supprime le besoin de valider les champs
   - C. Elle est obligatoire pour les modèles imbriqués
   - D. Elle transforme l'union en dataclass

10. Que signifie généralement un `SettingWithCopyWarning` dans pandas ?
    - A. Une opération modifie potentiellement une vue ou un sous-ensemble copié, ce qui peut ne pas affecter le DataFrame d'origine
    - B. Le fichier CSV est trop volumineux
    - C. Une colonne contient des valeurs nulles
    - D. Le DataFrame n'a pas d'index

11. Pourquoi une jointure `many_to_many` non intentionnelle est-elle dangereuse pour un agrégat ?
    - A. Elle supprime les lignes sans clé
    - B. Elle convertit automatiquement les montants en euros
    - C. Elle est interdite par pandas
    - D. Elle multiplie les lignes de la table de gauche par celles de droite et fausse les sommes

12. Quel avantage apporte Parquet par rapport à un CSV pour un pipeline ?
    - A. Il est lisible directement dans un éditeur de texte sans outil
    - B. Il ne peut contenir que des chaînes
    - C. Il stocke les types et le schéma, compresse les colonnes et permet de ne lire que certaines colonnes
    - D. Il est toujours plus petit que n'importe quel autre format

13. Quel type Pydantic aide à éviter qu'un secret apparaisse dans un `repr` ou un log ?
    - A. `StrictStr`
    - B. `AnyUrl`
    - C. `Json`
    - D. `SecretStr`

14. Dans une CLI, quelle séparation est recommandée ?
    - A. Écrire les résultats machine sur `stdout` et les diagnostics/logs sur `stderr`
    - B. Tout écrire sur `stdout` pour simplifier les redirections
    - C. Tout écrire sur `stderr` pour ne rien polluer
    - D. Écrire les logs dans un fichier global unique partagé par tous les utilisateurs

15. Pourquoi `time.sleep(1)` dans une coroutine `async` est-il problématique ?
    - A. Il lève toujours une exception
    - B. Il bloque la boucle d'événements et empêche les autres tâches de progresser
    - C. Il ne fonctionne pas sous Linux
    - D. Il consomme un processus supplémentaire

16. Quel est le rôle d'un `asyncio.Semaphore(10)` autour d'appels réseau ?
    - A. Accélérer le réseau
    - B. Limiter à 10 le nombre d'opérations concurrentes pour protéger les ressources et exercer une backpressure
    - C. Retenter automatiquement les appels échoués
    - D. Chiffrer les requêtes

17. Quelles erreurs faut-il retenter avec un backoff ?
    - A. Toutes les erreurs, sans limite
    - B. Les erreurs de validation et d'authentification
    - C. Les erreurs transitoires comme timeout, 429 ou 503, avec un nombre borné de tentatives
    - D. Uniquement les erreurs `ValueError`

18. Que signifie un taux de couverture de 85 % ?
    - A. 85 % des bugs sont détectés
    - B. 85 % des fonctions sont typées
    - C. Le code est prêt pour la production à 85 %
    - D. 85 % des lignes ou branches ont été exécutées par les tests, ce qui ne prouve pas la correction des assertions

19. Pourquoi `pickle.loads()` est-il dangereux sur des données non fiables ?
    - A. Il est trop lent pour les gros fichiers
    - B. Il peut exécuter du code arbitraire pendant la désérialisation
    - C. Il ne supporte pas les dictionnaires
    - D. Il exige toujours un schéma JSON

20. Quelle alerte est la plus adaptée pour un service en production ?
    - A. Une alerte sur le taux d'échec ou la latence p95 du parcours critique dépassant le SLO
    - B. Une alerte dès que le CPU dépasse 50 % sur un pod
    - C. Une alerte sur chaque ligne de log `INFO`
    - D. Une alerte à chaque commit Git

## Partie 2 — Exercices (4 exercices, 20 points chacun)

### Exercice 1 — Projet uv, typage et domaine (20 points)

Une équipe veut créer une CLI nommée `orders` en Python 3.12, avec Pydantic pour les entrées, `pytest`, `ruff` et `mypy` en dépendances de développement, et une wheel publiable.

1. Donnez les commandes `uv` pour initialiser le projet application, épingler Python 3.12, ajouter Pydantic en dépendance principale, ajouter `pytest`, `ruff` et `mypy` en groupe de développement, verrouiller, exécuter la CLI et construire la distribution. (5 pts)
2. Définissez un `Protocol` `OrderRepository` avec `save(order: Order) -> None` et `get(order_id: str) -> Order | None`. Écrivez une fonction `register(order: Order, repository: OrderRepository) -> bool` qui refuse une commande déjà présente, sans dépendre d'une base concrète. Expliquez pourquoi ce code est testable. (5 pts)
3. Indiquez la différence principale entre une dataclass et un modèle Pydantic, et choisissez le bon outil pour : (a) le modèle interne `Order` du domaine, (b) un événement JSON reçu d'un partenaire. Justifiez en une phrase chacun. (4 pts)
4. Écrivez une dataclass `OrderLine` gelée et à slots avec `sku: str`, `quantity: int`, `unit_price_cents: int`, un invariant `quantity > 0`, `unit_price_cents >= 0`, `sku` non vide, et une propriété `total_cents`. Quel piège évitez-vous avec `frozen=True` ? (3 pts)
5. Citez deux options utiles d'un mode strict de mypy/pyright et deux erreurs fréquentes qu'elles aident à détecter. (3 pts)

### Exercice 2 — Pydantic v2, validation et erreurs (20 points)

On reçoit le JSON suivant :

```json
{
  "eventId": "e1",
  "orderId": "o1",
  "currency": "eur",
  "items": [
    {"sku": "A", "quantity": 2, "unitPriceCents": 1290},
    {"sku": "B", "quantity": 0, "unitPriceCents": -5}
  ],
  "extra": "x"
}
```

1. Définissez `LineItem` et `OrderCreated` en Pydantic v2 avec les alias `eventId`, `orderId`, `unitPriceCents`, `extra="forbid"`, `items` non vide, `quantity > 0`, `unit_price_cents >= 0`, `currency` limitée à `EUR` ou `USD` et normalisée en majuscules avant validation. (5 pts)
2. Le JSON ci-dessus comporte plusieurs erreurs. Listez-les avec leurs chemins (`loc`), indiquez combien d'erreurs `ValidationError` doit contenir et expliquez pourquoi `"eur"` n'en produit pas. (4 pts)
3. Ajoutez un `@model_validator(mode="after")` qui refuse un total supérieur à 10 000 000 de centimes. Pourquoi ce validateur doit-il être `after` plutôt que `before` ? (4 pts)
4. Modélisez une union discriminée `PaymentEvent | RefundEvent` avec un champ `kind` (`"payment"` ou `"refund"`), puis expliquez comment parser une liste d'événements et ce qui se passe pour un `kind` inconnu. (4 pts)
5. Pourquoi ne faut-il pas renvoyer directement le modèle d'entrée dans la réponse d'une API ? Proposez deux précautions de sérialisation et expliquez le risque d'exposer `extra="ignore"` sur un contrat d'API. (3 pts)

### Exercice 3 — Pipeline de données pandas et Parquet (20 points)

Un fichier contient ces commandes :

| order_id | region | category | quantity | unit_price_cents | currency |
|---|---|---:|---:|---:|---|
| o1 | EU | books | 2 | 1290 | EUR |
| o2 | EU | electronics | 1 | 9900 | USD |
| o3 | US | books | 3 | 1500 | USD |
| o4 | US | home | 0 | 4500 | USD |
| o5 | APAC | home | 1 | 4500 | GBP |

Règles de validation : `quantity > 0`, `currency` dans `{EUR, USD}`. Taux de conversion vers l'euro : `EUR = 1`, `USD = 0.92`, arrondi à l'entier de centime.

1. Quelles lignes sont rejetées et pourquoi ? Combien de lignes valides reste-t-il ? (4 pts)
2. Calculez le chiffre d'affaires total en centimes d'euros et par région. Détaillez la formule et les arrondis. (5 pts)
3. Écrivez le code pandas vectorisé pour calculer `revenue_cents`, convertir en `revenue_eur_cents`, agréger par région et écrire le Parquet de façon atomique. (5 pts)
4. Pourquoi utiliser `merge(..., validate="many_to_one")` ? Quels trois contrôles de qualité mettez-vous avant et après une jointure ? (3 pts)
5. Proposez deux mécanismes pour rendre le pipeline idempotent et expliquez où stocker les lignes rejetées. (3 pts)

### Exercice 4 — Architecture, tests, sécurité, CI et revue (20 points)

Une CLI ingère chaque nuit des fichiers JSONL fournis par un partenaire via HTTP, valide les commandes, écrit des Parquet et produit un résumé. Le projet est maintenu par une petite équipe et commence à grossir.

1. Proposez une organisation en couches (modules) et la règle de dépendance à respecter. Précisez où placer Pydantic, les dataclasses de domaine, pandas et l'accès HTTP/fichier. (4 pts)
2. Proposez une stratégie de tests : deux tests unitaires, un test d'intégration et un test de sécurité. Précisez ce qui doit être simulé et pourquoi les tests doivent être déterministes. (5 pts)
3. Identifiez quatre risques de sécurité concrets dans ce contexte et donnez une contre-mesure pour chacun. (4 pts)
4. Rédigez les étapes essentielles d'un workflow CI (installation, qualité, tests, build) et expliquez deux pratiques qui rendent la CI reproductible et moins exposée. (4 pts)
5. Donnez deux métriques d'exploitation à surveiller, deux leviers de performance à mesurer avant d'optimiser, et deux points de la checklist de revue de code. Esquissez enfin un plan de rollback en trois étapes. (3 pts)

# Annexe A — Glossaire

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

# Annexe B — Checklists et modèles

## B.1 Nouveau projet Python

- [ ] Python cible et version minimale définis dans `pyproject.toml` (`requires-python`) et `.python-version`.
- [ ] Projet initialisé avec `uv init --app` ou `uv init --lib`, layout `src` pour une bibliothèque ou une CLI publiable.
- [ ] `.gitignore` exclut `.venv/`, `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `dist/`, `.env`.
- [ ] `uv.lock` versionné ; les dépendances sont ajoutées avec `uv add` et `uv add --dev`, pas à la main.
- [ ] `pyproject.toml` configure ruff, mypy/pyright, pytest et la couverture.
- [ ] Entry point déclaré dans `[project.scripts]` et testé via `uv run <commande>`.
- [ ] README avec installation, commandes, configuration, format d'entrée/sortie et procédure de rollback.
- [ ] Tests minimaux et CI qui exécute `uv sync --frozen`, lint, typage et tests.
- [ ] Aucun secret, token ou fichier `.env` réel dans le dépôt.
- [ ] `uv build` produit une wheel testée dans un environnement neuf.

## B.2 Modèle `pyproject.toml`

```toml
[project]
name = "orders"
version = "0.1.0"
description = "CLI d'ingestion de commandes"
requires-python = ">=3.11"
dependencies = ["pydantic>=2.7,<3", "pandas>=2.2,<3", "pyarrow>=15"]

[project.scripts]
orders = "orders.cli:main"

[dependency-groups]
dev = ["pytest>=8", "pytest-cov>=5", "ruff>=0.6", "mypy>=1.10"]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "RUF", "S"]

[tool.mypy]
python_version = "3.11"
strict = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q --strict-markers"
markers = ["integration: tests lents ou dependants de l'environnement"]

[tool.coverage.run]
branch = true
source = ["orders"]
```

Adaptez les versions à votre environnement et vérifiez les licences et la maintenance des dépendances ajoutées. Le bloc `[dependency-groups]` est compris par uv ; les outils plus anciens peuvent utiliser `[project.optional-dependencies]` ou un extra `dev`.

## B.3 Modèle de README de projet

```text
# orders

## Rôle
Ingère des commandes JSONL, valide les données, écrit des fichiers Parquet et produit un résumé.

## Installation
Prérequis : uv >= 0.7 et Python >= 3.11.
  uv sync --frozen
  uv run orders --help

## Utilisation
  uv run orders ingest data/orders.jsonl --output out/orders.parquet

## Configuration
| Variable | Défaut | Rôle |
|---|---|---|
| ORDERS_LOG_LEVEL | INFO | Niveau de journalisation |
| ORDERS_MAX_REJECT_RATE | 0.1 | Seuil d'échec du lot |
| ORDERS_API_TOKEN | — | Secret, fourni par le gestionnaire de secrets |

## Format d'entrée
Décrire les champs obligatoires, les types, les alias et les règles de validation.

## Sortie et codes de sortie
0 succès ; 1 erreur applicative ; 2 erreur d'usage.

## Exploitation
Métriques surveillées, logs, runbook d'incident, procédure de rollback et contact propriétaire.

## Développement
  uv run ruff check .
  uv run mypy src tests
  uv run pytest
```

## B.4 Revue de code

- [ ] La PR a un objectif unique et une description du comportement attendu.
- [ ] Le diff est lisible ; les fichiers générés ou de configuration sont isolés si nécessaire.
- [ ] Les frontières valident les entrées non fiables ; le domaine ne dépend pas de l'infrastructure.
- [ ] Les erreurs sont typées, contextualisées et ne masquent pas les causes.
- [ ] Les cas nominaux, limites et d'échec sont testés ; les tests sont déterministes.
- [ ] Les types sont suffisamment précis ; les `Any`, `cast` et `# type: ignore` sont justifiés.
- [ ] La sécurité est vérifiée : secrets, injection, chemins, désérialisation, permissions, dépendances.
- [ ] La performance est raisonnable et mesurée si une optimisation est revendiquée.
- [ ] Les logs, métriques, la configuration et le runbook sont mis à jour.
- [ ] Les remarques bloquantes sont distinguées des suggestions ; le ton est respectueux.

## B.5 Sécurité et supply chain

- [ ] Aucun secret dans le code, les tests, les logs, l'historique Git ou les arguments visibles.
- [ ] Entrées validées par un modèle strict ; sorties encodées selon le contexte (SQL, shell, HTML, JSON).
- [ ] Requêtes SQL paramétrées ; sous-processus avec liste d'arguments et `shell=False`.
- [ ] Chemins résolus et vérifiés sous une racine autorisée ; archives contrôlées contre le zip slip.
- [ ] `yaml.safe_load` et `json.loads` ; `pickle` interdit sur les données non fiables ; pas d'`eval`/`exec`.
- [ ] TLS vérifié ; URLs sortantes filtrées contre la SSRF ; timeouts sur tous les clients.
- [ ] Dépendances verrouillées, index de confiance, audit (`pip-audit`) et revue des nouvelles dépendances.
- [ ] `uv sync --frozen` en CI ; actions tierces épinglées par SHA ; permissions CI minimales.
- [ ] SBOM généré et archivé pour les artefacts publiés.
- [ ] Rotation des secrets documentée et testée ; journaux sans données personnelles ni secrets.

## B.6 Pipeline de données

- [ ] Schéma explicite par table : types, unités (centimes, UTC), nullabilité, clés et plages.
- [ ] Validation par ligne avec rejets isolés et motif ; seuil de rejet configurable.
- [ ] Doublons traités par clé métier et règle de priorité documentée.
- [ ] Jointures validées (`validate=`) et volumes comparés avant/après.
- [ ] Écriture atomique (temporaire puis renommage) et partitions idempotentes.
- [ ] Contrôles de qualité : volumes, unicité, fraîcheur, cohérence des agrégats, schéma.
- [ ] Rejets et métriques conservés pour audit ; alerte si le lot est anormal.
- [ ] Test de relance sur le même lot : aucun doublon, résultat identique.
- [ ] Politique de rétention et de sauvegarde des données brutes définie.

## B.7 Modèle de contrat de données

```yaml
dataset: orders
version: "1.0"
owner: equipe-data
freshness: "quotidienne avant 06:00 UTC"
primary_key: [order_id]
columns:
  order_id:
    type: string
    nullable: false
    unique: true
  region:
    type: string
    nullable: false
    allowed: [EU, US, APAC]
  amount_cents:
    type: integer
    nullable: false
    min: 0
  currency:
    type: string
    nullable: false
    allowed: [EUR, USD]
  ordered_at:
    type: timestamp
    nullable: false
    timezone: UTC
quality:
  max_reject_rate: 0.05
  row_count_min: 1000
```

## B.8 Modèle d'ADR

```text
# ADR-0003 — Choisir Pydantic pour les frontières et dataclasses pour le domaine

Statut : accepté
Date : 2026-12-24
Décideurs : équipe orders

## Contexte
Les événements JSON viennent de partenaires et le domaine doit rester testable sans dépendance externe.

## Décision
Les entrées/sorties et la configuration passent par Pydantic v2 ; le domaine utilise des dataclasses gelées.

## Alternatives envisagées
1. Pydantic partout : plus simple, mais le domaine dépend du cadre de validation.
2. Dataclasses partout : léger, mais parsing et messages d'erreur à réécrire.

## Conséquences
Positives : frontières robustes, domaine léger et rapide.
Négatives : conversion explicite entre les deux couches ; former les développeurs à Pydantic v2.
```

## B.9 Mise en production et rollback

- [ ] Artefact construit une fois en CI, versionné et promu entre environnements.
- [ ] Configuration injectée par l'environnement ; démarrage en échec rapide si elle est invalide.
- [ ] Migration de schéma rétrocompatible, testée sur une copie, avec sauvegarde vérifiée.
- [ ] Healthchecks et graceful shutdown ; timeouts et limites de ressources définis.
- [ ] Logs structurés, métriques et alertes sur les symptômes ; runbook à jour et testé.
- [ ] Critères de succès mesurables avant la bascule (volumes, erreurs, latence, fraîcheur).
- [ ] Plan de rollback écrit : déclencheur, commande ou procédure, vérification, responsable.
- [ ] Période d'observation couvrant au moins un cycle métier complet avant suppression de l'ancien système.
- [ ] Communication aux utilisateurs et aux équipes support préparée.

## B.10 Checklist CI

- [ ] Déclenchement sur `push` et `pull_request`, permissions minimales (`contents: read`).
- [ ] Actions tierces épinglées par SHA ; secrets absents des jobs de PR non fiables.
- [ ] Installation avec `uv sync --frozen --all-groups` ; cache activé sans masquer un lock périmé.
- [ ] `ruff check`, `ruff format --check`, `mypy`/`pyright`, `pytest` avec couverture.
- [ ] Matrice Python alignée sur `requires-python` et les versions supportées.
- [ ] Tests d'intégration séparés ou marqués, avec services éphémères si nécessaire.
- [ ] Build (`uv build`) et installation de la wheel dans un environnement neuf.
- [ ] Publication uniquement sur tag protégé ou environnement approuvé ; SBOM et artefacts conservés.

# Annexe C — Bibliographie et sources primaires

Les sources ci-dessous sont les documentations officielles et ouvrages de référence à privilégier. Les versions, les API et les bonnes pratiques évoluent : vérifiez toujours la documentation de la version utilisée par votre projet.

## C.1 Langage Python et typage

- Python, documentation officielle : <https://docs.python.org/3/>
- Python, *The Python Tutorial* : <https://docs.python.org/3/tutorial/>
- PEP 8, *Style Guide for Python Code* : <https://peps.python.org/pep-0008/>
- PEP 257, *Docstring Conventions* : <https://peps.python.org/pep-0257/>
- PEP 484, *Type Hints* : <https://peps.python.org/pep-0484/>
- PEP 544, *Protocols: Structural subtyping* : <https://peps.python.org/pep-0544/>
- PEP 557, *Data Classes* : <https://peps.python.org/pep-0557/>
- PEP 604, *Allow writing union types as X | Y* : <https://peps.python.org/pep-0604/>
- PEP 612, *Parameter Specification Variables* : <https://peps.python.org/pep-0612/>
- Python, *Typing specification* : <https://typing.readthedocs.io/en/latest/spec/>
- Luciano Ramalho, *Fluent Python* (2e édition, O'Reilly)
- Brett Slatkin, *Effective Python* (3e édition, Addison-Wesley)

## C.2 Packaging, uv et reproductibilité

- uv, documentation officielle : <https://docs.astral.sh/uv/>
- uv, *Working on projects* et *Locking* : <https://docs.astral.sh/uv/concepts/projects/>
- Python Packaging Authority, guide utilisateur : <https://packaging.python.org/en/latest/>
- PEP 517, *A build-system independent format for source trees* : <https://peps.python.org/pep-0517/>
- PEP 621, *Storing project metadata in pyproject.toml* : <https://peps.python.org/pep-0621/>
- PEP 723, *Inline script metadata* : <https://peps.python.org/pep-0723/>
- Semantic Versioning : <https://semver.org/>
- Keep a Changelog : <https://keepachangelog.com/>

## C.3 Pydantic et configuration

- Pydantic, documentation v2 : <https://docs.pydantic.dev/latest/>
- Pydantic, *Migration guide* v1 vers v2 : <https://docs.pydantic.dev/latest/migration/>
- Pydantic, *Validators* : <https://docs.pydantic.dev/latest/concepts/validators/>
- Pydantic, *Unions* et *Discriminated unions* : <https://docs.pydantic.dev/latest/concepts/unions/>
- Pydantic, *Serialization* et *JSON Schema* : <https://docs.pydantic.dev/latest/concepts/serialization/>
- pydantic-settings, documentation : <https://docs.pydantic.dev/latest/concepts/pydantic_settings/>
- JSON Schema : <https://json-schema.org/>

## C.4 Données, formats et qualité

- pandas, documentation : <https://pandas.pydata.org/docs/>
- pandas, *User Guide* : <https://pandas.pydata.org/docs/user_guide/index.html>
- Polars, documentation : <https://docs.pola.rs/>
- DuckDB, documentation : <https://duckdb.org/docs/>
- Apache Arrow, documentation Python : <https://arrow.apache.org/docs/python/>
- Apache Parquet, documentation : <https://parquet.apache.org/docs/>
- Great Expectations, documentation qualité des données : <https://docs.greatexpectations.io/>
- Open Data Contract Standard : <https://bitol-io.github.io/open-data-contract-standard/>

## C.5 Tests, qualité et CI/CD

- pytest, documentation : <https://docs.pytest.org/en/stable/>
- Python, `unittest` : <https://docs.python.org/3/library/unittest.html>
- Python, `unittest.mock` : <https://docs.python.org/3/library/unittest.mock.html>
- Ruff, documentation : <https://docs.astral.sh/ruff/>
- mypy, documentation : <https://mypy.readthedocs.io/en/stable/>
- Pyright, documentation : <https://microsoft.github.io/pyright/>
- Coverage.py : <https://coverage.readthedocs.io/>
- Hypothesis, tests basés sur les propriétés : <https://hypothesis.readthedocs.io/>
- pre-commit : <https://pre-commit.com/>
- GitHub Actions, documentation : <https://docs.github.com/en/actions>
- `astral-sh/setup-uv` : <https://github.com/astral-sh/setup-uv>
- Renovate, documentation : <https://docs.renovatebot.com/>

## C.6 Concurrence et réseau

- Python, `asyncio` : <https://docs.python.org/3/library/asyncio.html>
- Python, `concurrent.futures` : <https://docs.python.org/3/library/concurrent.futures.html>
- Python, `threading` : <https://docs.python.org/3/library/threading.html>
- Python, `multiprocessing` : <https://docs.python.org/3/library/multiprocessing.html>
- HTTPX, client HTTP sync/async : <https://www.python-httpx.org/>
- RFC 9110, *HTTP Semantics* : <https://www.rfc-editor.org/rfc/rfc9110>

## C.7 Sécurité et supply chain

- OWASP, *Top 10* : <https://owasp.org/www-project-top-ten/>
- OWASP, *Cheat Sheet Series* : <https://cheatsheetseries.owasp.org/>
- OWASP, *Injection Prevention* : <https://cheatsheetseries.owasp.org/cheatsheets/Injection_Prevention_Cheat_Sheet.html>
- OWASP, *OS Command Injection Defense* : <https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html>
- OWASP, *Deserialization* : <https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html>
- OWASP, *Secrets Management* : <https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html>
- OWASP, *Server Side Request Forgery Prevention* : <https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html>
- Python, *Security considerations* : <https://docs.python.org/3/library/security_warnings.html>
- PyPA, `pip-audit` : <https://pypi.org/project/pip-audit/>
- SLSA, cadre de sécurité de la chaîne d'approvisionnement : <https://slsa.dev/>
- CycloneDX, format SBOM : <https://cyclonedx.org/>
- SPDX, standard SBOM et licences : <https://spdx.dev/>
- ANSSI, guides d'hygiène numérique : <https://www.ssi.gouv.fr/guide/>

## C.8 Performance, architecture et exploitation

- Python, `cProfile` et `pstats` : <https://docs.python.org/3/library/profile.html>
- Python, `timeit` : <https://docs.python.org/3/library/timeit.html>
- Python, `tracemalloc` : <https://docs.python.org/3/library/tracemalloc.html>
- Memray, profileur mémoire : <https://github.com/bloomberg/memray>
- py-spy, profileur d'échantillonnage : <https://github.com/benfred/py-spy>
- The Twelve-Factor App : <https://12factor.net/>
- Google, *Site Reliability Engineering* : <https://sre.google/sre-book/table-of-contents/>
- Google, *The Site Reliability Workbook* : <https://sre.google/workbook/table-of-contents/>
- Michael Nygard, *Release It!* (2e édition, Pragmatic Bookshelf)

# Annexe D — Aide-mémoire commandes, code et configuration

## D.1 uv au quotidien

```bash
# Créer un projet application ou une bibliothèque
uv init --app --python 3.12 orders
uv init --lib --python 3.12 orders-lib

# Gérer les dépendances et le lockfile
uv add "pydantic>=2.7,<3" pandas pyarrow pydantic-settings
uv add --dev pytest pytest-cov ruff mypy pre-commit
uv remove pandas
uv lock
uv lock --check
uv sync
uv sync --frozen --all-groups
uv tree

# Exécuter et construire
uv run orders ingest data/orders.jsonl
uv run pytest -q
uv run ruff check .
uv run ruff format .
uv run mypy src tests
uv build
uv pip install dist/orders-0.1.0-py3-none-any.whl

# Environnement et outils ponctuels
uv venv --python 3.12
uv python install 3.12
uvx ruff check .
uvx pip-audit
```

`uv run` synchronise l'environnement avant d'exécuter ; en CI, préférez `uv sync --frozen` puis `uv run --no-sync` si vous voulez garantir qu'aucune résolution n'a lieu. Ne versionnez jamais `.venv/` ; versionnez `pyproject.toml` et `uv.lock`.

## D.2 Configuration des outils

```toml
[project]
name = "orders"
version = "0.1.0"
requires-python = ">=3.11"
dependencies = ["pydantic>=2.7,<3", "pydantic-settings>=2", "pandas>=2.2,<3", "pyarrow>=15"]

[project.scripts]
orders = "orders.cli:main"

[dependency-groups]
dev = ["pytest>=8", "pytest-cov>=5", "ruff>=0.6", "mypy>=1.10", "pre-commit>=3"]

[tool.ruff]
line-length = 100
target-version = "py311"

[tool.ruff.lint]
select = ["E", "F", "I", "B", "UP", "SIM", "RUF", "S"]

[tool.mypy]
python_version = "3.11"
strict = true
warn_unused_ignores = true
warn_redundant_casts = true

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-q --strict-markers"
markers = ["integration: tests lents ou dependants de l'environnement"]
```

## D.3 Typage, domaine et Pydantic

```python
from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Protocol


@dataclass(frozen=True, slots=True, kw_only=True)
class OrderLine:
    sku: str
    quantity: int = field(default=1)
    unit_price_cents: int = 0

    def __post_init__(self) -> None:
        if not self.sku:
            raise ValueError("sku obligatoire")
        if self.quantity <= 0:
            raise ValueError("quantite doit etre positive")
        if self.unit_price_cents < 0:
            raise ValueError("prix negatif")

    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents

    def with_quantity(self, quantity: int) -> OrderLine:
        return replace(self, quantity=quantity)


class OrderRepository(Protocol):
    def save(self, line: OrderLine) -> None: ...
    def get(self, sku: str) -> OrderLine | None: ...
```

```python
from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    ValidationError,
    computed_field,
    field_validator,
    model_validator,
)


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sku: str = Field(min_length=1)
    quantity: int = Field(gt=0, le=100)
    unit_price_cents: int = Field(ge=0)

    @computed_field
    @property
    def total_cents(self) -> int:
        return self.quantity * self.unit_price_cents


class OrderCreated(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, populate_by_name=True)

    event_id: str = Field(alias="eventId", min_length=1)
    order_id: str = Field(alias="orderId", min_length=1)
    currency: Literal["EUR", "USD"]
    items: list[LineItem] = Field(min_length=1)

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value: object) -> object:
        return value.strip().upper() if isinstance(value, str) else value

    @model_validator(mode="after")
    def check_total(self) -> "OrderCreated":
        total = sum(item.total_cents for item in self.items)
        if total > 10_000_000:
            raise ValueError("montant trop eleve")
        return self


class Payment(BaseModel):
    kind: Literal["payment"]
    amount_cents: int = Field(gt=0)


class Refund(BaseModel):
    kind: Literal["refund"]
    amount_cents: int = Field(gt=0)


Event = Annotated[Union[Payment, Refund], Field(discriminator="kind")]
adapter = TypeAdapter(Event)
```

```python
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

    database_url: str
    api_token: SecretStr
    log_level: str = "INFO"
    max_batch_size: int = 500
```

```python
from pydantic import ValidationError

try:
    model = OrderCreated.model_validate_json(raw_json)
except ValidationError as exc:
    for error in exc.errors():
        print(error["loc"], error["type"], error["msg"])
```

## D.4 pandas et Parquet

```python
from pathlib import Path

import pandas as pd

df = pd.read_csv(
    "orders.csv",
    dtype={"order_id": "string", "quantity": "Int64"},
    parse_dates=["ordered_at"],
    encoding="utf-8",
)
df = df.assign(
    revenue_cents=df["quantity"] * df["unit_price_cents"],
    region=df["region"].str.upper(),
)
summary = (
    df.groupby("region", as_index=False)
    .agg(orders=("order_id", "nunique"), revenue_cents=("revenue_cents", "sum"))
    .sort_values("revenue_cents", ascending=False)
)
enriched = df.merge(
    customers[["customer_id", "segment"]],
    on="customer_id",
    how="left",
    validate="many_to_one",
)
df.to_parquet("out/orders.parquet", index=False, engine="pyarrow", compression="zstd")
reloaded = pd.read_parquet("out/orders.parquet", engine="pyarrow", columns=["order_id", "region"])

# Écriture atomique simple
tmp = "out/orders.tmp.parquet"
df.to_parquet(tmp, index=False, engine="pyarrow")
Path(tmp).replace("out/orders.parquet")
```

Pour les gros volumes : `usecols`, `chunksize`, filtrage précoce, `scan_parquet` avec Polars, SQL avec DuckDB. Vérifiez les types avant écriture (`df.dtypes`) et n'utilisez pas `iterrows()` dans un chemin chaud.

## D.5 asyncio, threads, processus

```python
import asyncio


async def fetch(item_id: str, semaphore: asyncio.Semaphore) -> str:
    async with semaphore:
        try:
            await asyncio.sleep(0.01)
            return f"ok:{item_id}"
        except asyncio.CancelledError:
            raise
        finally:
            pass


async def main() -> list[str]:
    semaphore = asyncio.Semaphore(10)
    tasks = [fetch(str(i), semaphore) for i in range(20)]
    return list(await asyncio.gather(*tasks))


print(len(asyncio.run(main())))
```

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor


def cpu_task(value: int) -> int:
    return value * value


async def run_blocking() -> int:
    return await asyncio.to_thread(cpu_task, 21)


with ThreadPoolExecutor(max_workers=4) as pool:
    thread_results = list(pool.map(cpu_task, range(8)))

with ProcessPoolExecutor(max_workers=2) as pool:
    process_results = list(pool.map(cpu_task, range(8)))

print(len(thread_results), len(process_results), asyncio.run(run_blocking()))
```

Règles : timeouts sur chaque appel, `Semaphore` pour borner la concurrence, backoff avec jitter et nombre borné de retries, pas de `time.sleep`/`requests` dans une coroutine.

## D.6 Tests et mocks

```python
from unittest.mock import Mock, patch


def test_notification() -> None:
    notifier = Mock()
    finalize_order("cmd-1", 5400, notifier)
    notifier.assert_called_once_with("cmd-1", 5400)


def test_horloge(monkeypatch) -> None:
    monkeypatch.setenv("APP_LOG_LEVEL", "DEBUG")
    settings = Settings()
    assert settings.log_level == "DEBUG"


def test_client_externe() -> None:
    with patch("orders.adapters.http.requests.post") as post:
        post.return_value.status_code = 201
        assert send_order({"order_id": "o1"}) == "ok"
        post.assert_called_once()
```

En pytest, utilisez `tmp_path` pour les fichiers, `monkeypatch` pour l'environnement, `capsys` pour stdout/stderr, `@pytest.mark.parametrize` pour les cas limites et `@pytest.mark.integration` pour les tests lents.

## D.7 CI et pre-commit

```yaml
# .github/workflows/ci.yml
name: ci
on: [push, pull_request]
permissions:
  contents: read

jobs:
  quality:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python: ["3.10", "3.12", "3.13"]
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          enable-cache: true
      - run: uv python install ${{ matrix.python }}
      - run: uv sync --frozen --all-groups
      - run: uv run ruff check .
      - run: uv run ruff format --check .
      - run: uv run mypy src tests
      - run: uv run pytest --cov=orders --cov-report=term-missing
```

```yaml
# .pre-commit-config.yaml
repos:
  - repo: https://github.com/astral-sh/ruff-pre-commit
    rev: v0.6.9
    hooks:
      - id: ruff
        args: [--fix]
      - id: ruff-format
  - repo: https://github.com/pre-commit/mirrors-mypy
    rev: v1.11.2
    hooks:
      - id: mypy
        additional_dependencies: [pydantic, pydantic-settings]
```

Épinglez les actions et les hooks par version ou SHA, limitez les permissions et n'exposez jamais de secrets aux PR de forks.

## D.8 Sécurité, audit et profilage

```bash
# Commandes sûres : arguments séparés, pas de shell
python -c "import subprocess, sys; subprocess.run([sys.executable, '-c', 'print(1)'], check=True)"
uv run python -c "import yaml; print(yaml.safe_load('a: 1'))"

# Audit et inventaire des dépendances
uv lock --check
uvx pip-audit
uvx cyclonedx-py environment --output sbom.json

# Profilage CPU et mémoire
uv run python -m cProfile -s cumulative -m orders ingest data/orders.jsonl
uv run python -m timeit -n 1000 -r 5 "sum(range(1000))"
uv run python -X tracemalloc=5 -m orders ingest data/orders.jsonl
uvx py-spy top -- python -m orders ingest data/orders.jsonl
uvx memray run -o orders.bin -m orders ingest data/orders.jsonl
uvx memray flamegraph orders.bin
```

```python
from pathlib import Path


def safe_join(base: Path, user_path: str) -> Path:
    root = base.resolve()
    candidate = (root / user_path).resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError("chemin hors de la racine")
    return candidate
```

```python
import subprocess
import sys

result = subprocess.run(
    [sys.executable, "-c", "print('ok')"],
    capture_output=True,
    text=True,
    timeout=5,
    check=False,
)
print(result.returncode, result.stdout.strip())
```

# Annexe E — Corrigés des TP, ateliers et examen

Les corrigés donnent les résultats attendus et les points clés d'analyse. Pour les exercices ouverts, plusieurs réponses sont acceptables si elles sont justifiées, cohérentes avec les définitions et mesurables. Les scripts des modules 1 à 10 sont exécutables avec Python 3.10 et les dépendances indiquées dans le cours.

## E.1 TP 1 — Projet uv et CLI minimale

**Résultats du script** :

```text
{"title": "relire le code", "priority": 1, "done": false}
{"title": "ecrire les tests", "priority": 3, "done": false}
```

**Points clés** :

1. `uv init --app --python 3.12 task-cli` crée le projet, `pyproject.toml`, `.python-version` et un module d'exemple. `uv add --dev ruff pyright pytest` met à jour `pyproject.toml`, `uv.lock` et l'environnement.
2. `[project.scripts] task-cli = "task_cli.cli:main"` expose la commande ; `uv run task-cli ...` exécute le paquet installé en mode éditable. `.venv/` ne doit pas être versionné ; `uv.lock` doit l'être.
3. `Task` est une dataclass gelée et à slots : immuable, sans `__dict__`, sérialisable avec `asdict`. `argparse` valide les choix de priorité et fournit une aide.
4. La démo par défaut permet d'exécuter le bloc sans arguments ; dans un vrai CLI, `main()` lit `sys.argv[1:]` et ne contient pas de valeur par défaut de démonstration.
5. Vérifications : `uv lock --check` retourne 0, `uv run ruff check .` et `uv run pyright` ne signalent rien, et la wheel produite par `uv build` s'installe dans un environnement neuf.

## E.2 TP 2 — Contrats typés et protocoles

**Résultats** :

```text
total=2730
par_statut={'pending': 450, 'paid': 2280, 'cancelled': 0}
erreur_attendue=amount_cents doit être positif
```

**Analyse attendue** :

1. Le total vaut `1290 + 450 + 990 = 2730` centimes. Les montants par statut sont `pending = 450`, `paid = 1290 + 990 = 2280`, `cancelled = 0`. `parse_order` rejette un `amount_cents <= 0` en levant une erreur explicite.
2. `apply_discount(order, percent)` vérifie `0 <= percent <= 100`, calcule le nouveau total avec un arrondi documenté et retourne `replace(order, amount_cents=...)` ; l'original reste inchangé.
3. `FileRepository` n'hérite pas de `MemoryRepository` : il implémente `save` et `get` avec les bonnes signatures. Le typage structurel de `Protocol` fait qu'il est accepté partout où `Repository[Order]` est attendu. On peut tester la logique avec un faux dépôt en mémoire sans toucher au disque.
4. Retourner un `TypedDict` ou une dataclass `ParseError` oblige l'appelant à traiter explicitement le cas d'erreur ; c'est adapté au traitement par lot où l'on veut accumuler les erreurs. Lever une exception est plus direct pour une CLI qui doit échouer vite. Les deux compromis doivent être testés ; ne jamais retourner `None` sans documenter.
5. Les trois tests couvrent le cas nominal, le montant négatif et le statut inconnu. Le typeur vérifie la cohérence des annotations et des protocoles ; les tests vérifient les invariants à l'exécution, les messages et le comportement de parsing.

## E.3 TP 3 — Domaine commande et lignes de commande

**Résultats** :

```text
total=6000 lignes=3
total_remise=5400 coupon=pct-10
origine_inchangee=True
erreur_attendue=quantite doit etre positive
```

**Analyse attendue** :

1. `with_discount` construit une nouvelle commande avec `replace` ; `order` reste inchangée car `frozen=True` interdit toute réaffectation et la méthode ne mute pas la liste. `coupon` change uniquement sur la nouvelle instance. Pour une vraie immutabilité profonde, `lines` est un `tuple`, pas une `list`.
2. `add_line(line)` vérifie qu'aucune ligne ne porte déjà le même `sku`, puis retourne `replace(self, lines=self.lines + (line,))` ; elle lève une erreur métier si le SKU est dupliqué.
3. `quantity_total` est une propriété calculée (`sum(line.quantity for line in self.lines)`) ; `summary()` formate les informations utiles sans exposer la structure interne brute.
4. Un objet `Discount(kind: Literal["percent", "fixed"], value: int)` valide ses invariants dans `__post_init__` (`0 <= percent <= 100`, `fixed >= 0`). La remise s'applique au total ou par ligne selon une règle documentée ; les arrondis doivent être testés sur des cas limites (0 %, 100 %, montant impair).
5. `Order` ne doit pas devenir un modèle Pydantic par défaut. Pour l'API, créez un modèle de réponse explicite (ou une fonction `to_response`) qui expose les champs publics, arrondit les montants et versionne le schéma ; ne sérialisez pas directement les champs internes.

## E.4 TP 4 — Valider des événements JSON

**Résultats** :

```text
commande=cmd-1042 devise=EUR total=3030
erreurs=3 locs=['currency', 'items.0.extra', 'items.0.quantity']
evenements=PaymentEvent,RefundEvent
json_schema_champs=4
```

**Analyse attendue** :

1. `" eur "` est normalisé par le validateur `mode="before"` (`strip().upper()`), avant la validation `Literal`. Sans ce validateur, `" eur "` échouerait car `Literal` est sensible à la casse et aux espaces.
2. Ajoutez `pattern=r"^[A-Z0-9-]+$"` sur `sku` et `coupon: str | None = Field(default=None, max_length=32)`. Le JSON Schema contient la contrainte `pattern`, `maxLength` et le champ optionnel ; vérifiez-le avec `model_json_schema()`.
3. Utilisez `event_id: str = Field(alias="eventId")` et `order_id: str = Field(alias="orderId")`, avec `populate_by_name=True` pour accepter aussi les noms Python en entrée. En sortie, `model_dump()` utilise `order_id` par défaut ; `by_alias=True` produirait `orderId`. Le nom de sortie se choisit explicitement avec `serialization_alias`.
4. `CancelledEvent` possède `kind: Literal["cancelled"]` et `reason: str` obligatoire. Un `kind` inconnu lève une `ValidationError` de type `union_tag_not_found`/`union_tag_invalid` avec un `loc` pointant le champ discriminant et la liste des tags attendus.
5. `parse_orders` parcourt les lignes, ignore les lignes vides, appelle `model_validate_json`, collecte les modèles valides et, pour chaque `ValidationError`, ajoute un rapport `{ligne, erreurs}` sans interrompre le lot. Les erreurs JSON mal formées sont aussi des `ValidationError` (`json_invalid`).

## E.5 TP 5 — ETL pandas, validation et Parquet

**Résultats** :

```text
lignes=3 invalides=2 rejets=[(5, 'quantity'), (6, 'currency')]
total_eur_cents=15828
par_region=EU:11688,US:4140
parquet_ok=True
```

**Analyse attendue** :

1. `o4` est rejetée car `quantity = 0` viole `gt=0` ; `o5` est rejetée car `currency = "GBP"` n'appartient pas à `{"EUR", "USD"}`. Les lignes 5 et 6 correspondent au numéro de ligne du CSV en comptant l'en-tête.
2. Calcul : `o1 = 2 × 1290 = 2580` centimes EUR ; `o2 = 9900 × 0,92 = 9108` ; `o3 = 4500 × 0,92 = 4140` ; total `= 15828`. Par région : `EU = 2580 + 9108 = 11688`, `US = 4140`. Aucune ligne valide pour `APAC`.
3. Écrivez un CSV de quarantaine avec les colonnes `ligne`, `order_id`, `champ`, `motif`. Pour un rapport complet, parcourez `exc.errors()` au lieu de ne prendre que la première erreur ; conservez l'identifiant du lot pour l'audit.
4. `ordered_month` s'obtient avec `df["ordered_at"].dt.strftime("%Y-%m")`. Pour les doublons, deux politiques sont possibles : échouer explicitement (plus sûr pour les paiements) ou dédupliquer après tri selon une règle documentée (par exemple garder l'événement le plus récent). Testez les deux cas.
5. Un taux de rejet de 2/5 = 40 % doit faire échouer le pipeline si le seuil est 10 %. En production, un seuil unique n'a pas de sens : pour des données financières, un rejet inattendu peut être critique ; pour une source bruitée, on tolère un seuil et on alerte sur la dérive. Configurez le seuil par source et testez-le.

## E.6 TP 6 — Suite de tests, qualité et CI

**Résultat** :

```text
ok=True tests=6 echecs=0
```

**Analyse attendue** :

1. Regrouper des assertions dans un même test garde le contexte et réduit le coût de mise en place ; `subTest` exécute chaque cas séparément, continue après un échec et affiche le cas fautif, ce qui est utile pour les boucles de paramètres.
2. Un total négatif doit lever `InvalidOrderError` ; un grand entier est accepté par Python, mais si la valeur dépasse `int64` elle ne survivra pas à un stockage Parquet sans type adapté. Un pourcentage flottant `10.0` passe la comparaison `0 <= percent <= 100` et produit un résultat flottant avec `//` ; il faut refuser les non-entiers (`isinstance(percent, int) and not isinstance(percent, bool)`) ou utiliser `Decimal` avec une règle d'arrondi explicite.
3. `pytest.mark.parametrize` donne des identifiants de cas lisibles, des rapports par ligne et des fixtures injectées ; `unittest` fournit des classes, `subTest` et une bibliothèque standard. Le comportement doit rester identique ; ne mélangez pas les styles sans raison.
4. Le test d'intégration écrit un JSONL temporaire, appelle `main(["ingest", str(path)])`, capture `stdout`/`stderr` et vérifie le code de sortie et le résumé ; ajoutez le cas fichier absent et le cas fichier vide. Utilisez un répertoire temporaire et nettoyez-le automatiquement.
5. Un seuil raisonnable est 80 % de couverture globale avec branches, et un seuil plus élevé (90 % ou plus) sur le domaine et la validation. Pour une équipe de 5 personnes : CI sur chaque PR avec lint, typage et tests rapides ; tests d'intégration et build en nightly ou sur `main` ; publication sur tag protégé. Gardez hors de pre-commit les tests lents, réseau/base, l'audit de dépendances complet et les tests de packaging.

## E.7 Atelier 6 — CLI configurée, erreurs et journalisation

**Résultat attendu** :

```text
{"rejets": 1, "valides": 2}
exit=0
exit_absent=1
```

Les logs JSON sont sur `stderr` : un `warning` avec `ligne=2` et `erreurs=1`, un `info` avec `valides=2, rejets=1`, puis un `error` avec `code=INPUT_ERROR` pour le fichier absent.

**Analyse attendue** :

1. `stdout` porte le résultat machine redirigeable vers un fichier ou un pipe ; `stderr` porte les diagnostics. Mélanger les deux casserait les consommateurs qui parsent `stdout`.
2. Le préfixe `ATELIER_` transforme `ATELIER_BATCH_SIZE` en `batch_size`. Une valeur non entière ou négative fait échouer la validation au démarrage ; l'application retourne un code d'usage et n'effectue aucun traitement.
3. Un formateur texte peut être choisi par `log_level` ou une variable dédiée ; pour éviter les doublons, videz les handlers ou configurez uniquement le logger racine, et posez `propagate=False` sur le logger applicatif.
4. Une `NotFoundError` distincte permet un code de sortie différent (par exemple 3) et un message ciblé ; documentez les codes dans `--help` et dans le README.
5. Testez `ingest` avec un `Mock` de logger, un fichier temporaire valide, vide, avec rejets, et un chemin absent ; vérifiez le résumé, les appels de log et les exceptions.

## E.8 Atelier 7 — Téléchargements concurrents bornés

**Résultat attendu** :

```text
ok=['ok:o1', 'ok:o2', 'ok:o4']
echecs=['o3:timeout']
tentatives_o2=2
total_tentatives=5
```

**Analyse attendue** :

1. `o3` dépasse le timeout de 50 ms et le code ne retente pas les timeouts ; c'est un choix simplificateur. En production, un timeout sur une lecture idempotente peut être retenté avec un budget et un backoff ; un timeout sur une écriture non idempotente ne doit être retenté qu'avec une clé d'idempotence.
2. Le backoff exponentiel avec jitter s'implémente avec `delay = min(cap, base * 2**attempt)` puis un aléa borné. Pour tester sans fragilité, injectez une fonction `sleep` factice et un générateur aléatoire seedé, ou testez la formule séparément.
3. Une file bornée découple producteur et consommateur ; quand le producteur va plus vite, il attend ou rejette selon la politique, ce qui évite une croissance mémoire et fournit une backpressure explicite.
4. Le temps total est proche du timeout de `o3`, pas de la somme des durées. Le gain n'est pas linéaire à cause des limites de débit, du nombre de cœurs, des timeouts et du coût de coordination ; mesurez avec différentes limites.
5. `time.sleep` bloque la boucle et sérialise tout ; remplacez par `await asyncio.sleep` ou, pour un appel bloquant réel, `await asyncio.to_thread(...)`.

## E.9 Atelier 9 — Durcir les entrées et profiler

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

1. `safe_join` résout la racine et le chemin candidat, puis vérifie que le candidat est la racine ou l'un de ses descendants. `../secret.txt` et `/etc/passwd` sortent de la racine. Si la racine est un lien symbolique, `resolve()` suit le lien ; un lien interne pointant vers l'extérieur est également refusé car le candidat résolu sort de la racine.
2. `shell=True` avec une chaîne contenant une entrée utilisateur permet l'injection de métacaractères (`;`, `|`, `$()`). Utilisez une liste d'arguments, `shell=False`, validez les valeurs et n'acceptez pas de commande arbitraire.
3. `yaml.safe_load` refuse les balises personnalisées dangereuses ; `pickle.loads` sur une source non fiable doit être refusé avant chargement. Produisez une erreur métier explicite et journalisez la source sans le contenu sensible.
4. Un générateur ou un traitement par lots évite de matérialiser toute la table ; pour 100 millions de lignes, utilisez Polars/DuckDB en flux ou un moteur distribué, avec des fichiers Parquet partitionnés, plutôt qu'un seul DataFrame en mémoire.
5. `cProfile` et `pstats` identifient les fonctions à `tottime`/`cumtime` élevés ; confirmez avec `timeit`/`perf_counter` répété et `tracemalloc`/`memray` pour la mémoire. Une optimisation n'est retenue que si le gain est mesuré et le code reste lisible.

## E.10 Atelier final — Pipeline de bout en bout

**Résultat attendu** :

```text
{"parquet_lignes": 3, "rejets": 1, "rejets_detail": [{"champ": "amount_cents", "ligne": 4}], "total_eur_cents": 15828, "valides": 3}
idempotent=True
```

**Analyse attendue** :

1. Dédoublonnez sur `event_id` après avoir défini une règle de priorité déterministe (par exemple conserver l'événement avec le `ordered_at` le plus récent, puis le plus grand `event_id` en cas d'égalité). En cas de montants divergents, journalisez le conflit ou refusez le lot ; ne laissez pas l'ordre du fichier décider silencieusement.
2. Écrivez chaque partition dans un répertoire temporaire, vérifiez volumes et schéma, puis publiez un manifeste ou un marqueur de commit ; les lecteurs ne lisent que les partitions référencées par le manifeste. Un lot partiel n'est jamais visible.
3. Configurez `max_reject_rate` par source ; si le taux dépasse le seuil, levez `PipelineError` avant de publier le lot. Stockez les rejets dans une zone de quarantaine partitionnée (JSONL ou Parquet) avec ligne, charge utile ou hash, motif et identifiant de lot.
4. Le README doit contenir les commandes uv, les variables, le format d'entrée/sortie, les codes de sortie, les métriques et le rollback. Les métriques minimales : taux de rejet, volume de lignes, durée, fraîcheur de la dernière partition, taille et cohérence des agrégats.
5. Risques typiques : absence de dédoublonnage, écriture non atomique, accumulation en mémoire, absence de timeout/retry HTTP, logs sans corrélation, schéma non versionné, dépendance manquante. Améliorations : découper domaine/application/adaptateurs, externaliser la configuration, remplacer les listes par des générateurs, ajouter un manifeste et des contrôles de qualité. Tests manquants : doublon, JSON invalide, fichier vide, échec partiel d'écriture, relecture Parquet et idempotence.

## E.11 Examen final — Corrigé

### Partie 1 — QCM (20 points)

| Question | Réponse | Justification courte |
|---|---|---|
| 1 | B | Le lockfile fige versions et hashes pour la reproductibilité. |
| 2 | C | `--frozen` installe le lock tel quel et échoue s'il est périmé. |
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

### Partie 2 — Exercice 1 (20 points)

1. Commandes : `uv init --app --python 3.12 orders`, `uv add "pydantic>=2.7,<3"`, `uv add --dev pytest ruff mypy`, `uv lock`, `uv run orders --help`, `uv build`. Le script `[project.scripts] orders = "orders.cli:main"` est déclaré dans `pyproject.toml`. (5 pts)
2. `OrderRepository` est un `Protocol` avec `save` et `get`. `register` interroge `get` : s'il existe, retourne `False` ; sinon `save` et retourne `True`. On peut injecter un dépôt en mémoire dans les tests, sans base ni fichiers, et tester les deux branches. (5 pts)
3. La dataclass est un conteneur de domaine léger avec invariants simples ; Pydantic parse, valide, normalise et sérialise des données externes. (a) dataclass pour `Order` ; (b) modèle Pydantic pour l'événement JSON, puis conversion explicite en `Order`. (4 pts)
4. `@dataclass(frozen=True, slots=True)` avec `__post_init__` vérifiant `sku`, `quantity > 0`, `unit_price_cents >= 0` et propriété `total_cents`. Piège : `frozen` ne gèle pas une liste interne ; utilisez des types immuables ou copiez défensivement. (3 pts)
5. Options : `strict = true`, `disallow_untyped_defs = true`, `warn_unused_ignores = true`, `no_implicit_optional = true`. Erreurs détectées : paramètres/retours non annotés, accès à `None` sans narrowing, incompatibilité de `Protocol` ou de types. (3 pts)

### Partie 2 — Exercice 2 (20 points)

1. `LineItem` avec `alias="unitPriceCents"`, `quantity: int = Field(gt=0)`, `unit_price_cents: int = Field(ge=0, alias="unitPriceCents")` ; `OrderCreated` avec `event_id = Field(alias="eventId")`, `order_id = Field(alias="orderId")`, `currency: Literal["EUR", "USD"]`, `items: list[LineItem] = Field(min_length=1)`, `extra="forbid"` et validateur `before` qui normalise la devise. (5 pts)
2. Trois erreurs : `extra` (champ inconnu à la racine), `items[1].quantity` (0 non > 0), `items[1].unit_price_cents` (-5 < 0). `"eur"` est normalisé en `"EUR"` avant la validation `Literal`, donc aucune erreur de devise. (4 pts)
3. `@model_validator(mode="after")` calcule la somme des `total_cents` et lève `ValueError` si elle dépasse 10 000 000. Il doit être `after` car il a besoin des champs validés et typés ; en `before`, les éléments ne sont pas encore garantis. (4 pts)
4. `PaymentEvent(kind: Literal["payment"], ...)` et `RefundEvent(kind: Literal["refund"], ...)`, puis `Event = Annotated[PaymentEvent | RefundEvent, Field(discriminator="kind")]` et `TypeAdapter(list[Event])` pour la liste. Un `kind` inconnu produit une erreur de tag d'union localisée sur `kind`, avec les tags attendus. (4 pts)
5. Le modèle d'entrée peut contenir des champs internes, des alias ou des données sensibles ; utilisez un modèle de réponse dédié ou `model_dump(exclude=..., by_alias=..., exclude_none=True)`, et ne logguez jamais les secrets. `extra="ignore"` masque les champs inconnus et peut cacher une dérive de contrat ou une faute de frappe ; il se justifie pour une compatibilité ascendante versionnée et surveillée, sinon `forbid` est plus sûr. (3 pts)

### Partie 2 — Exercice 3 (20 points)

1. `o4` est rejetée (`quantity = 0`) et `o5` est rejetée (`currency = GBP`). Il reste 3 lignes valides. (4 pts)
2. `o1 = 2 × 1290 = 2580` ; `o2 = 9900 × 0,92 = 9108` ; `o3 = 4500 × 0,92 = 4140`. Total `= 15828` centimes d'euros. Par région : `EU = 2580 + 9108 = 11688`, `US = 4140`. (5 pts)
3. Code : `df["revenue_cents"] = df["quantity"] * df["unit_price_cents"]` ; `df["revenue_eur_cents"] = (df["revenue_cents"] * df["currency"].map({"EUR": 1.0, "USD": 0.92})).round().astype("int64")` ; `groupby("region").agg(...)` ; écriture dans `.tmp.parquet` puis `Path.replace`. (5 pts)
4. `validate="many_to_one"` vérifie que la clé de droite est unique et évite les multiplications involontaires. Contrôles : nombre de lignes avant/après, unicité des clés, clés nulles ou non appariées, réconciliation des totaux. (3 pts)
5. Idempotence : écrasement atomique de la partition avec clé unique ou upsert, manifeste de lot, déduplication par clé ; en cas de retry, le même lot produit le même résultat. Les rejets vont dans une quarantaine partitionnée avec ligne, motif et identifiant de lot, sans bloquer le reste. (3 pts)

### Partie 2 — Exercice 4 (20 points)

1. Couches : `domain` (dataclasses, invariants), `application` (cas d'usage, orchestration, interfaces), `adapters` (HTTP, JSONL, Parquet, logs), `config`, `cli`. Les dépendances pointent vers le domaine ; le domaine n'importe ni Pydantic, ni pandas, ni HTTP. Pydantic est à la frontière, dataclasses dans le domaine, pandas dans la transformation/adaptateur de stockage, HTTP dans un adaptateur. (4 pts)
2. Tests : unitaire invariant de domaine, unitaire validation d'un JSON invalide ; intégration avec JSONL temporaire, faux client HTTP et relecture Parquet ; sécurité sur un chemin `../` ou un pickle refusé. Simulez les frontières réseau avec un faux client, pas la logique métier ; utilisez des répertoires temporaires, une horloge fixe et pas de `sleep` pour garantir le déterminisme. (5 pts)
3. Quatre risques et contre-mesures : path traversal → `safe_join` et refus des chemins hors racine ; secret exposé → `SecretStr`/variables d'environnement et redaction des logs ; injection shell/SQL → listes d'arguments, requêtes paramétrées ; désérialisation → JSON/`yaml.safe_load`, jamais `pickle` non fiable ; SSRF/TLS → liste d'hôtes autorisés, vérification TLS et timeouts ; supply chain → lockfile, `pip-audit`, actions épinglées. (4 pts)
4. CI : checkout, installation d'uv, `uv python install`, `uv sync --frozen --all-groups`, `ruff check`, `ruff format --check`, `mypy src tests`, `pytest --cov`, `uv build` et test de la wheel dans un venv neuf. Reproductibilité : lockfile figé et matrice de versions ; moindre exposition : permissions `contents: read`, actions épinglées par SHA, secrets réservés aux jobs de publication/déploiement, pas de secrets sur les PR de forks. (4 pts)
5. Métriques : taux de rejet, volume traité, durée, fraîcheur, erreurs, latence p95. Leviers : profiler CPU/mémoire/I/O, puis optimiser algorithme, traitement par lots, streaming/Parquet et concurrence bornée ; mesurer avant/après. Revue : justesse et cas limites, frontières/types/erreurs, tests, sécurité, exploitabilité. Rollback : arrêter/pauser le job, redéployer la version précédente ou republier le manifeste précédent, vérifier volumes, cohérence et SLO avant reprise. (3 pts)
