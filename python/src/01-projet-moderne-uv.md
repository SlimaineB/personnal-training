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
