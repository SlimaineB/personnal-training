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

### 1.1.1 Ce que `uv sync` fait réellement et comment diagnostiquer une résolution

La résolution et la synchronisation sont deux phases distinctes qu'il faut savoir séparer mentalement. La **résolution** part des contraintes de `pyproject.toml`, interroge les métadonnées de l'index, choisit une version pour chaque paquet direct et transitif, puis écrit le résultat dans `uv.lock`. Si deux contraintes sont incompatibles (par exemple `pydantic>=2.8,<3` dans votre projet et une bibliothèque qui exige `pydantic<2.7`), la résolution échoue avant toute installation avec un graphe de dépendances expliquant le conflit. La **synchronisation** lit le lock et rend `.venv` conforme : elle crée ou met à jour `pyvenv.cfg`, relie l'interpréteur de base, installe les wheels dans `site-packages` en réutilisant le cache (souvent par lien physique ou reflink) et retire les paquets qui ne sont plus dans le lock.

Le lock enregistre la source, les hashes des archives et des wheels, et des marqueurs (`sys_platform`, version de Python) qui donnent le même graphe sur Linux, macOS et Windows ; il peut donc contenir plusieurs entrées pour un même paquet. `uv sync --locked` échoue si le lock n'est pas cohérent avec `pyproject.toml`, `--frozen` l'utilise tel quel sans le vérifier et `uv run` synchronise implicitement par défaut. En CI, `--locked` détecte un `pyproject.toml` modifié sans `uv lock` au lieu de le corriger silencieusement ; `--no-sync` est réservé à un environnement déjà synchronisé.

Pour diagnostiquer, affichez l'arbre effectif avec `uv tree`, vérifiez la cohérence avec `uv lock --check`, puis exécutez une commande sans resynchroniser pour confirmer l'environnement courant.

```bash
uv tree
uv lock --check
uv sync --locked --no-dev
uv run --no-sync python -c "import sys, pydantic; print(sys.prefix, pydantic.__version__)"
uv cache dir
```

Sous `uv run`, `sys.prefix` pointe vers le `.venv` du projet et `sys.base_prefix` vers l'interpréteur qui a servi à le créer ; hors environnement virtuel, les deux valeurs sont égales. Ce détail permet de distinguer un vrai problème de dépendance d'un simple lancement avec le mauvais interpréteur, cause fréquente de « ça marche dans mon terminal mais pas dans le job CI ». Le script suivant montre les trois informations à relever avant tout diagnostic : interpréteur, préfixes et chemins `site-packages` effectivement utilisés.

```python
import sys
from pathlib import Path

print(f"executable={Path(sys.executable).name}")
print(f"prefix={Path(sys.prefix).name}")
print(f"base_prefix={Path(sys.base_prefix).name}")
print(f"venv_actif={sys.prefix != sys.base_prefix}")
print(f"site_packages={[p for p in sys.path if 'site-packages' in p or 'dist-packages' in p][:2]}")
```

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

### 1.2.1 Pourquoi les wheels et les hashes rendent le build reproductible

Un lock reproductible ne fixe pas seulement des numéros de version : il fixe aussi la provenance et l'intégrité des artefacts. Une **wheel** (`*.whl`) est une archive précompilée dont le nom encode l'implémentation Python, la version, l'ABI et la plateforme (`cp312-cp312-manylinux_2_17_x86_64`) ; son installation est rapide et ne nécessite pas de compilateur. Un **sdist** (`*.tar.gz`) contient les sources ; s'il n'existe pas de wheel compatible, uv le télécharge puis tente un build local, ce qui exige un compilateur, des en-têtes système et peut échouer ou produire un binaire différent selon la machine. C'est pour cette raison qu'un pipeline qui fonctionne sur un poste avec gcc peut échouer dans une image Docker minimale : le problème n'est pas Python mais l'absence de wheel pour la plateforme cible.

Les hashes détectent une archive modifiée ou une réponse d'index inattendue ; ils ne garantissent ni l'absence de vulnérabilité, ni la qualité du paquet. Déclarez un index de confiance explicite et ne mélangez pas les sources sans règles de priorité claires. En cas de cache suspect, comparez `uv cache dir`, videz le cache concerné et relancez `uv sync --locked` ; ne désactivez pas le lock pour « que ça passe ».

## 1.3 Outillage intégré et conventions de dépôt

Un dépôt sain contient au minimum : `pyproject.toml`, `uv.lock`, `.python-version`, `README.md`, un `.gitignore` excluant `.venv/`, `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `dist/` et les secrets locaux ; un dossier `src/<paquet>/` ; un dossier `tests/` ; un fichier de configuration de pré-commit ou des hooks CI. Les noms de paquets sont en `snake_case`, les modules aussi ; les classes en `PascalCase`, les fonctions et variables en `snake_case`, les constantes en `MAJ_CASE`. Évitez les modules fourre-tout (`utils.py`), les imports circulaires et les effets de bord à l'import.

**ruff** remplace flake8, isort, pyupgrade et une partie de pylint : lint rapide et formatage cohérent. **pyright** (ou mypy) vérifie les types ; commencez en mode standard sur `src/`, puis durcissez les modules critiques avec `strict`. **pre-commit** exécute lint, format, vérification de secrets et tests rapides avant chaque commit ; en CI, exécutez les mêmes outils pour ne pas dépendre de la discipline locale. **pytest** reste le standard de test, mais `unittest` de la bibliothèque suffit pour des scripts sans dépendance.

Un point d'entrée déclaré dans `[project.scripts]` permet d'installer une commande (`order-pipeline`) qui appelle une fonction `main()`. La fonction `main()` doit être mince : parser les arguments, charger la configuration, appeler la logique métier, gérer les erreurs et retourner un code de sortie. Le module `cli.py` ne contient pas la logique de calcul ; il l'orchestre. Cette séparation facilite les tests et permet de réutiliser le pipeline depuis une API, un job ou un notebook.

### 1.3.1 Ce que fait l'interpréteur au moment d'un import

Un `import` n'ouvre pas le fichier à chaque fois : Python cherche d'abord le nom dans `sys.modules`, un cache de modules déjà chargés. S'il n'y est pas, il parcourt `sys.meta_path` (dont le `PathFinder` standard), inspecte `sys.path` dans l'ordre, puis exécute le module une seule fois et l'inscrit dans `sys.modules`. C'est pour cela qu'un module qui lit une variable d'environnement ou ouvre une connexion au niveau supérieur ne le fait qu'une fois par processus, et que modifier un fichier pendant l'exécution ne change pas l'objet déjà importé sans `importlib.reload`. En contrepartie, un import circulaire ou un effet de bord à l'import crée des états partiels difficiles à reproduire en test. Le layout `src/` protège aussi de la collision entre le dossier courant et le paquet installé : sans lui, `python` peut importer un dossier local homonyme au lieu de la distribution. Les fichiers `__pycache__/*.pyc` contiennent du bytecode indexé par version de Python et invalidé selon la date et la taille de la source ; ne les versionnez pas et ne les copiez pas entre environnements.

Le script suivant matérialise le cache `sys.modules` : après modification du fichier sur disque, un nouvel `import` renvoie le même objet, et seul un `reload` relit la source. Il montre aussi l'origine résolue par l'importeur, information précieuse quand un paquet installé masque un module local.

```python
import importlib
import importlib.util
import sys
import tempfile
from pathlib import Path

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    pkg = root / "demo_pkg"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("VERSION = 'v1'\n", encoding="utf-8")
    (pkg / "mod.py").write_text("VALUE = 1\n", encoding="utf-8")
    sys.path.insert(0, str(root))
    try:
        first = importlib.import_module("demo_pkg.mod")
        spec = importlib.util.find_spec("demo_pkg.mod")
        assert spec is not None and spec.origin is not None
        origin = Path(spec.origin).relative_to(root).as_posix()
        (pkg / "mod.py").write_text("VALUE = 2\n", encoding="utf-8")
        cached = importlib.import_module("demo_pkg.mod")
        valeur_cachee = cached.VALUE
        reloaded = importlib.reload(cached)
        print(f"origine={origin} meme_objet={first is cached}")
        print(f"valeur_cachee={valeur_cachee} apres_reload={reloaded.VALUE}")
    finally:
        sys.path.remove(str(root))
        sys.modules.pop("demo_pkg.mod", None)
        sys.modules.pop("demo_pkg", None)
```

En cas de conflit d'import, `python -c "import module; print(module.__file__)"` et `sys.path` disent immédiatement quel fichier est chargé ; un paquet installé en mode éditable pointe vers `src/` via un fichier `.pth` ou un finder PEP 660, donc après ajout d'un nouveau module il faut parfois relancer l'outil ou invalider les caches.

### 1.3.2 Du build backend à la wheel : vérifier l'artefact réel

`uv build` ne compile pas votre code Python en binaire : il crée un environnement de build isolé, installe le backend déclaré dans `[build-system]` (par exemple `hatchling`), puis lui demande de produire une **wheel** et un **sdist**. La wheel est une archive ZIP contenant les modules du paquet, les métadonnées `*.dist-info/METADATA`, les dépendances, le `RECORD` avec les hashes et les points d'entrée générés depuis `[project.scripts]`. Le sdist contient les sources et doit pouvoir être reconstruit dans un environnement propre ; c'est lui qui vérifie que les fichiers non Python (templates, SQL, données) sont bien déclarés dans le paquet. Un backend qui n'inclut pas un dossier de données produit une wheel qui passe les tests depuis le dépôt mais échoue une fois installée : testez toujours `uv build` puis `uv pip install dist/*.whl` dans un `.venv` neuf.

Les métadonnées de version et de compatibilité comptent autant que le code. `requires-python = ">=3.11"` empêche `uv sync` d'installer le projet sur Python 3.10 ; une dépendance qui n'a pas de wheel pour la plateforme cible déclenche un build source, source d'échecs en CI. `version` doit être statique ou dérivée d'un fichier unique avec le plugin de version du backend, jamais recopiée à la main dans plusieurs fichiers. Pour un monorepo, chaque paquet du workspace produit sa propre wheel et ses versions doivent rester cohérentes. Enfin, vérifiez le contenu de l'artefact (`unzip -l dist/*.whl`) avant publication : un fichier `*.pyc`, un `.env` ou un secret embarqué dans le paquet ne se répare pas après publication, il faut révoquer le secret et publier une nouvelle version.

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
