# Module 1 : Projet Python moderne et uv

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un script isolé fonctionne tant que les dépendances et la version de Python sont installées sur votre machine. Dès que deux personnes ou une machine de CI doivent obtenir le même comportement, il faut séparer l'intention, les versions exactes et l'environnement d'exécution. Ce chapitre condense le module 1 : `pyproject.toml`, `uv.lock`, `.venv`, les commandes `uv` quotidiennes et l'outillage qui rend un dépôt lisible.

## 2. L'intuition

> **À retenir** : `pyproject.toml` déclare l'intention, `uv.lock` fige les versions et les hashes, `.venv` exécute ; `uv sync --locked` est la règle en CI (ou `--frozen` après `uv lock --check`) ; un build ne vaut que si la wheel est testée dans un environnement neuf ; l'outillage local et la CI doivent lancer exactement les mêmes commandes.

## 3. La construction mentale

![Carte du chapitre : Module 1 : Projet Python moderne et uv](assets/parcours/01-projet-moderne-uv.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **2.1 Le trio pyproject, lock et environnement**
- **2.2 Résolution, synchronisation et dépannage**
- **2.3 Reproductibilité : wheels, hashes et artefact réel**
- **2.4 Outillage intégré et conventions de dépôt**

## 4. Le mécanisme réel

### 2.1 Le trio pyproject, lock et environnement

Le **projet** Python moderne est décrit par `pyproject.toml` : nom, version, version de Python requise, dépendances, points d'entrée, configuration des outils et backend de construction. Ce fichier exprime des **contraintes** et une intention, par exemple `pydantic>=2.8,<3`. Le **fichier de verrouillage** `uv.lock` enregistre le résultat exact de la **résolution** : versions précises de chaque paquet direct et transitif, provenance, hashes et marqueurs de plateforme. Le dossier `.venv` est l'**environnement virtuel** qui contient effectivement les paquets installés pour ce projet ; il ne décrit pas les dépendances et ne doit jamais être versionné.

On peut résumer ce trio par une analogie de cuisine : `pyproject.toml` est la recette avec les tolérances sur les ingrédients ; `uv.lock` est le bon de livraison figé avec les lots et leurs empreintes ; `.venv` est la cuisine préparée ; `uv run` consiste à cuisiner et servir dans cette cuisine précise. Une **dépendance directe** est un paquet que votre code déclare ou importe (`pydantic`) ; une **transitive** est un paquet dont dépend une dépendance directe (`pydantic-core`, `annotated-types`). Vous ne les écrivez pas dans `pyproject.toml`, mais elles apparaissent dans le lock.

`uv` est un gestionnaire de projets, d'environnements, d'outils et de versions de Python écrit en Rust. Il remplace confortablement une combinaison `pip` + `venv` + `pip-tools` + `pyenv` pour la plupart des flux, tout en restant compatible avec les standards (`pyproject.toml`, index PyPI, wheels, sdist). L'**environnement virtuel** isole un projet des paquets système et des autres projets ; sans lui, deux applications qui exigent des versions incompatibles de la même bibliothèque finissent par casser l'une ou l'autre. Le **layout `src/`** place le paquet dans `src/<nom_paquet>/` pour que les tests importent le paquet installé et non un dossier local homonyme.

Les commandes de création et de vie quotidienne sont peu nombreuses. `uv init --package --python 3.12 order-pipeline` crée `pyproject.toml`, `README.md`, `src/order_pipeline/__init__.py`, `.python-version`, `[project.scripts]`, `[build-system]` et éventuellement un dépôt Git ; `uv init --app` crée une application non empaquetée (`main.py` à la racine, sans `[build-system]`). `uv add pydantic pandas pyarrow` résout, ajoute la dépendance, met à jour `uv.lock` et synchronise `.venv`. `uv add --dev pytest ruff pyright` place les outils dans un groupe de développement. `uv remove` retire une dépendance et met le lock à jour. `uv sync` recrée l'environnement depuis le lock ; `uv run` exécute une commande dans l'environnement du projet en synchronisant si nécessaire ; `uv build` produit une wheel et une archive source dans `dist/`.

### 2.2 Résolution, synchronisation et dépannage

Il faut séparer mentalement deux phases que `uv` enchaîne souvent. La **résolution** part des contraintes de `pyproject.toml`, interroge les métadonnées de l'index, choisit une version pour chaque paquet et écrit le résultat dans `uv.lock`. Si deux contraintes sont incompatibles, par exemple votre projet exige `pydantic>=2.8,<3` et une bibliothèque exige `pydantic<2.7`, la résolution échoue **avant** toute installation avec un graphe expliquant le conflit. La **synchronisation** lit le lock et rend `.venv` conforme : elle installe les wheels, retire les paquets absents du lock et vérifie les hashes.

Le comportement des options compte en CI. `uv sync --locked` échoue si `pyproject.toml` a changé sans que le lock ait été régénéré ; `--frozen` utilise le lock tel quel sans le vérifier ; `uv run` synchronise implicitement par défaut, ce qui peut modifier l'environnement si le lock n'est pas à jour. En CI, préférez `uv sync --locked` pour détecter une dérive au lieu de la corriger silencieusement ; `--frozen` n'est adapté qu'après une vérification explicite du lock (`uv lock --check`). `uv lock --check` ne résout rien : il renvoie un code non nul si le lock ne correspond plus aux contraintes, ce qui en fait un excellent garde-fou avant le build.

| Commande | Rôle | Piège associé |
|---|---|---|
| `uv tree` | Affiche le graphe résolu | Version attendue absente du lock |
| `uv lock --check` | Vérifie la cohérence lock/pyproject | Lock modifié à la main ou oublié |
| `uv sync --frozen` | Synchronise sans changer le lock | Lock périmé mais accepté |
| `uv sync --locked` | Refuse un lock incohérent | À privilégier en CI |
| `uv run pytest` | Exécute dans `.venv` | Synchronisation implicite |
| `uv build` | Produit wheel et sdist | Tester la wheel dans un venv neuf |

Pour diagnostiquer, vérifiez d'abord l'interpréteur réellement utilisé : `uv run python -c "import sys; print(sys.executable, sys.prefix)"`. Si `sys.prefix` ne pointe pas vers le `.venv` du projet, la commande n'a pas été lancée depuis la racine ou avec le bon `pyproject.toml`. Ensuite `uv tree` montre l'origine des versions, `uv lock --check` la cohérence, et `uv sync -v` détaille résolution et synchronisation. Ne supprimez jamais `uv.lock` pour « que ça passe » : vous perdez la reproductibilité et masquez un conflit qu'il faudra résoudre tôt ou tard.

Les **workspaces** uv regroupent plusieurs paquets dans un même lock (`members = ["packages/*"]`, puis `uv sync --all-packages`). Ils réduisent les versions divergentes dans un monorepo, mais ajoutent de la complexité ; adoptez-les seulement quand plusieurs paquets partagent réellement des dépendances et un cycle de livraison. Pour un script jetable, `uv init --script` et les dépendances déclarées en en-tête permettent un fichier autonome sans projet complet.

### 2.3 Reproductibilité : wheels, hashes et artefact réel

Un lock ne fixe pas seulement des numéros de version : il fixe la provenance et l'intégrité des artefacts. Une **wheel** (`*.whl`) est une archive précompilée dont le nom encode l'implémentation Python, la version, l'ABI et la plateforme ; son installation est rapide et ne demande pas de compilateur. Un **sdist** (`*.tar.gz`) contient les sources et exige un backend de build pour produire une wheel. Si aucune wheel compatible n'existe, `uv` télécharge le sdist et tente une compilation locale, ce qui peut échouer dans une image Docker minimale faute de compilateur ou d'en-têtes. C'est une cause classique de « ça marche sur mon poste mais pas en CI ».

Les **hashes** détectent une archive modifiée ou une réponse d'index inattendue ; ils ne prouvent ni l'absence de vulnérabilité ni la qualité du paquet. Pour une application déployée, `uv.lock` est la référence ; pour une bibliothèque publiée, déclarez dans `pyproject.toml` des bornes larges mais testées (`pydantic>=2.8,<3`) afin de ne pas bloquer les utilisateurs, et laissez le lock fixer les versions exactes de votre propre CI. Distinguez les **extras** (`[project.optional-dependencies]`, fonctionnalités optionnelles proposées aux utilisateurs) des **groupes de dépendances** (`[dependency-groups]`, outils de développement non installés chez les consommateurs).

`uv build` crée un environnement de build isolé, installe le backend déclaré (`hatchling`, par exemple) puis produit la wheel et le sdist. La wheel contient les modules, les métadonnées, les dépendances, les hashes et les points d'entrée générés depuis `[project.scripts]`. Un backend qui oublie un dossier de données produit une wheel qui passe les tests depuis le dépôt mais échoue une fois installée. Testez donc toujours l'artefact réel dans un environnement neuf : `uv build`, puis installation de `dist/*.whl` dans un `.venv` temporaire et exécution de la commande ou des tests de fumée. Un build vert ne prouve pas que le paquet livré fonctionne.

En CI et en Docker, une séquence robuste consiste à copier d'abord `pyproject.toml` et `uv.lock`, exécuter `uv sync --locked --no-install-project`, copier le code, puis `uv sync --locked`. Cette séparation exploite le cache de couches Docker et garantit que les dépendances ne changent pas entre deux builds. Pour une image de conteneur, utilisez un utilisateur non root et retirez les outils de développement inutiles. Ne committez jamais de secret dans `pyproject.toml`, les tests ou les caches ; un fichier `.env` local reste hors du dépôt.

### 2.4 Outillage intégré et conventions de dépôt

Un dépôt sain contient au minimum `pyproject.toml`, `uv.lock`, `.python-version`, `README.md`, un `.gitignore` excluant `.venv/`, `__pycache__/`, les caches d'outils et `dist/`, un dossier `src/<paquet>/`, un dossier `tests/` et une configuration de hooks. Les noms suivent des conventions stables : `snake_case` pour modules, fonctions et variables, `PascalCase` pour les classes, `MAJUSCULES` pour les constantes. Évitez les modules fourre-tout comme `utils.py`, les imports circulaires et les effets de bord à l'import.

**ruff** remplace flake8, isort, pyupgrade et une partie de pylint : il fait le lint et le formatage très vite. **pyright** ou **mypy** vérifient les types ; commencez en mode standard sur `src/`, puis durcissez les modules critiques avec `strict`. **pre-commit** exécute lint, formatage, détection de secrets et tests rapides avant chaque commit ; la CI rejoue les mêmes commandes pour ne pas dépendre de la discipline locale. **pytest** reste le standard de test ; `unittest` de la bibliothèque standard suffit pour de petits scripts sans dépendance.

Un **point d'entrée** déclaré dans `[project.scripts]` crée une commande installable qui appelle une fonction `main()`. Gardez `main()` mince : analyser les arguments, charger et valider la configuration, appeler la logique métier, traduire les erreurs en code de sortie. Le module `cli.py` orchestre, il ne contient pas le calcul ; cette séparation permet de tester la logique sans CLI et de la réutiliser depuis un job ou une API.

Comprendre l'**import** aide à diagnostiquer les conflits : Python cherche d'abord le nom dans `sys.modules`, puis parcourt `sys.path` dans l'ordre, exécute le module une fois et l'inscrit dans le cache. Un module aux effets de bord au niveau supérieur ne les exécute qu'une fois par processus, mais rend les tests dépendants de l'ordre. Le layout `src/` protège de la collision entre le dossier courant et le paquet installé. Pour savoir quel fichier est réellement chargé, `python -c "import module; print(module.__file__)"` et l'affichage de `sys.path` répondent immédiatement.

**Pièges** : lancer `pip install` dans un `.venv` géré par uv sans mettre à jour le lock ; modifier `pyproject.toml` à la main puis oublier `uv lock` ; committer `.venv/` ; utiliser `--no-sync` en CI et tester avec d'autres versions ; dépendre d'un index privé sans le déclarer ; accepter une dépendance transitive sans regarder sa licence ou sa provenance. Relisez toujours le diff de `uv.lock` lors d'une mise à jour de dépendances, et faites tourner les tests sur la wheel construite.

## 5. L'application

**Objectifs du chapitre**

- Créer un projet Python reproductible avec `pyproject.toml`, un environnement virtuel et un fichier de verrouillage.
- Utiliser `uv` au quotidien : `init`, `add`, `remove`, `sync`, `lock`, `run`, `build`, groupes de dépendances et outils.
- Structurer un dépôt avec le layout `src/`, des modules clairs et des points d'entrée déclarés.
- Configurer ruff, mypy/pyright, pre-commit et une CI qui exécute les mêmes commandes que le poste de développement.
- Réaliser le TP 1 : initialiser un projet uv et une CLI minimale typée.

**Mise en pratique guidée**

- **1.4 TP 1 : Initialiser un projet uv et une CLI minimale** — créer un projet `task-cli`, ajouter une commande, comprendre le lock et exécuter un premier script typé.

## 6. La vérification

1. Quelle différence entre `pyproject.toml` et `uv.lock` ?
2. Pourquoi `uv sync --locked` est-il préférable en CI ?
3. À quoi servent les groupes de dépendances par rapport aux extras ?
4. Pourquoi éviter `pip install` dans un projet géré par uv ?
5. Que doit contenir une fonction `main()` de CLI et que ne doit-elle pas contenir ?

> **À retenir**
> Un projet Python moderne est **déclaré** (`pyproject.toml`), **verrouillé** (`uv.lock`), **isolé** (`.venv`) et **outillé** (ruff, typage, tests, CI). `uv` rend ces étapes rapides et cohérentes ; la discipline consiste à ne jamais contourner le lock ni mélanger les environnements.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Créer un projet Python reproductible avec `pyproject.toml`, un environnement virtuel et un fichier de verrouillage.
> - Utiliser `uv` au quotidien : `init`, `add`, `remove`, `sync`, `lock`, `run`, `build`, groupes de dépendances et outils.
> - Structurer un dépôt avec le layout `src/`, des modules clairs et des points d'entrée déclarés.
> - Configurer ruff, mypy/pyright, pre-commit et une CI qui exécute les mêmes commandes que le poste de développement.
> - Réaliser le TP 1 : initialiser un projet uv et une CLI minimale typée.

**Durée** : 4 h · **Prérequis** : Python de base, terminal, Git · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : savoir ouvrir un terminal, se déplacer avec `cd`, créer un dossier et lancer une commande ; connaître la notion de variable d'environnement et de fichier caché ; avoir déjà écrit un petit script Python (fonction, `import`, `if __name__ == "__main__"`) et savoir ce qu'est un dépôt Git. Aucune connaissance préalable d'`uv` n'est nécessaire.

Avant de manipuler des commandes, fixez ces mots :

- **Dépendance directe / transitive** : une dépendance directe est un paquet que votre code importe ou déclare (`pydantic`) ; une transitive est un paquet dont dépend une dépendance directe (`pydantic-core`, `annotated-types`). Vous ne les écrivez pas dans `pyproject.toml`, mais elles atterrissent quand même dans l'environnement.
- **Résolution** : phase qui part des contraintes (`pydantic>=2.8,<3`) et choisit une version précise pour chaque paquet direct et transitif. Si deux contraintes sont incompatibles, la résolution échoue **avant** d'installer quoi que ce soit.
- **Lockfile** (`uv.lock`) : résultat figé de la résolution, avec versions exactes, provenance, hashes et marqueurs de plateforme. Il permet à deux machines et à la CI d'installer le même graphe.
- **Wheel / sdist** : une wheel (`*.whl`) est une archive précompilée prête à installer ; un sdist (`*.tar.gz`) contient les sources et exige un backend de build pour produire une wheel. Une wheel n'existe pas pour toutes les plateformes.
- **Environnement virtuel** (`.venv`) : un dossier contenant un interpréteur lié et ses paquets isolés. Il ne décrit pas les dépendances : il les contient après synchronisation.
- **Layout `src/`** : placer le paquet dans `src/<nom_paquet>/` plutôt qu'à la racine. Cela évite que le dossier courant masque le paquet installé et force une installation correcte pour les tests.
- **Point d'entrée** : déclaration `[project.scripts]` qui crée une commande exécutable appelant une fonction Python, par exemple `task-cli = "task_cli.cli:main"`.
- **CI** : serveur qui rejoue dans un environnement neuf l'installation, le lint, le typage, les tests et le build à chaque modification.

**Analogie** : `pyproject.toml` est la recette et la liste des ingrédients avec leurs tolérances ; `uv.lock` est le ticket de livraison figé avec les lots exacts et leurs empreintes ; `.venv` est la cuisine préparée à partir de ce ticket ; `uv run` est le fait de cuisiner et servir dans cette cuisine précise.

```text
pyproject.toml          uv.lock
(contraintes)  ──résolution──▶  (versions + hashes)
      │                              │
      └────────── uv sync ───────────┘
                     │
                     ▼
                  .venv  ──uv run──▶  python / pytest / task-cli
```

Un **environnement virtuel** isole les dépendances d'un projet de celles du système et des autres projets. Sans lui, deux applications qui exigent des versions incompatibles de la même bibliothèque finissent par casser l'une ou l'autre, et `pip install` global modifie un interpréteur que d'autres outils utilisent. Un environnement virtuel n'est pas un fichier de dépendances : il contient les paquets installés, tandis que le projet doit déclarer ce qu'il attend dans un fichier versionné.

Le **projet** Python moderne est décrit par `pyproject.toml` : nom, version, version de Python requise, dépendances, points d'entrée, configuration des outils et backend de build. Le **fichier de verrouillage** (`uv.lock` avec uv) enregistre les versions exactes résolues de toutes les dépendances directes et transitives. Cette séparation est essentielle : `pyproject.toml` exprime les contraintes et l'intention, `uv.lock` garantit que deux machines (et la CI) installent exactement les mêmes versions. Un build reproductible combine les deux, un cache ou un index contrôlé, et des versions de Python maîtrisées.

`uv` est un gestionnaire de projets, d'environnements, de dépendances, d'outils et de versions de Python, écrit en Rust. Il remplace confortablement une combinaison `pip` + `venv` + `pip-tools` + `pyenv` + `twine` pour la plupart des flux, tout en restant compatible avec les standards Python (`pyproject.toml`, index PyPI, wheels, sdist, PEP 517/518). Le gain n'est pas seulement la vitesse : c'est un **workflow unique** du poste de développement à la CI, avec un seul fichier de vérité et des commandes déterministes.

## 1.1 Le workflow uv de base

Créer un projet applicatif :

```bash
uv init --package --python 3.12 order-pipeline
cd order-pipeline
uv add pydantic pandas pyarrow
uv add --dev pytest ruff pyright
uv run order-pipeline
uv run pytest
uv lock --check
uv build
```

`uv init --package` crée un projet empaquetable avec `pyproject.toml`, `README.md`, un layout `src/order_pipeline/`, un `.python-version`, `[project.scripts]` et un `[build-system]` (hatchling) ; `uv init --app` crée seulement une application non empaquetée (`main.py` à la racine, sans `[build-system]`), insuffisante pour `uv build` ou pour une commande `[project.scripts]`. `uv add` résout et ajoute les dépendances, met à jour `pyproject.toml` et `uv.lock`, puis synchronise l'environnement. `uv add --dev` place les outils de développement dans le groupe `dev` (par défaut avec les versions récentes) ; `uv remove` retire une dépendance et met à jour le lock. `uv sync` recrée l'environnement à partir du lock ; `uv run` exécute une commande dans l'environnement du projet en synchronisant si nécessaire. `uv build` produit une wheel et une archive source dans `dist/`.

**Lecture pas à pas des commandes.** Chaque ligne modifie un état précis ; après chacune, sachez quoi vérifier :

1. `uv init --package --python 3.12 order-pipeline` : crée le dossier et les fichiers de base. Attendu : `pyproject.toml`, `README.md`, `src/order_pipeline/__init__.py`, `.python-version`, `[project.scripts]` et `[build-system]`. Piège : le nom du projet avec tirets devient `order_pipeline` (underscores) pour le module Python.
2. `cd order-pipeline` : toutes les commandes suivantes doivent partir de la racine du projet ; sinon `uv` peut créer un autre `.venv` ou ne pas trouver `pyproject.toml`.
3. `uv add pydantic pandas pyarrow` : ajoute les trois dépendances dans `[project].dependencies`, met à jour `uv.lock` et installe dans `.venv`. Attendu : les trois paquets apparaissent dans `uv tree` et `uv.lock` est modifié.
4. `uv add --dev pytest ruff pyright` : même mécanique, mais dans `[dependency-groups].dev`. Le piège est de confondre `--dev` (outils de développement) avec les extras (`[project.optional-dependencies]`) destinés aux utilisateurs.
5. `uv run order-pipeline` : synchronise si nécessaire, puis exécute le point d'entrée `[project.scripts]` avec l'interpréteur du `.venv`. Si vous voyez un `ModuleNotFoundError` ou `command not found`, vérifiez le layout `src/`, le nom déclaré et `uv sync`.
6. `uv run pytest` : lance les tests dans le même environnement. Pour ne rien modifier au lock, ajoutez `--frozen` ; pour détecter un lock désynchronisé, utilisez `--locked`.
7. `uv lock --check` : ne résout rien, vérifie seulement que `uv.lock` correspond à `pyproject.toml`. Code de sortie non nul = vous avez modifié une contrainte sans relancer `uv lock` ; corrigez avec `uv lock`.
8. `uv build` : construit `dist/*.whl` et `dist/*.tar.gz`. Attendu : des fichiers non vides dans `dist/`. Piège : un build vert ne prouve pas que le paquet installé fonctionne ; testez la wheel dans un `.venv` neuf.

**Déboguer** : commencez par `uv run python -c "import sys; print(sys.executable, sys.prefix)"` pour vérifier l'interpréteur, puis `uv tree` pour l'origine des versions, et `uv sync -v` pour voir les étapes de résolution/synchronisation. Ne corrigez jamais un échec de lock en supprimant `uv.lock` sans comprendre le conflit.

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
| `uv sync --frozen` | Synchronise avec le lock tel quel, sans vérifier sa fraîcheur |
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
uv sync --locked
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run pytest
uv build
```

En Docker, copiez d'abord `pyproject.toml` et `uv.lock`, installez uv, exécutez `uv sync --locked --no-install-project`, copiez le code, puis `uv sync --locked`. Cette séparation exploite le cache de couches et garantit que les dépendances ne changent pas entre deux builds. Adaptez les options (`--no-group dev`, `--no-editable`, utilisateur non root, image distroless ou slim) à votre base et vérifiez que l'image ne contient ni secrets ni outils de développement inutiles.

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

> **Erreur de débutant** : lancer `pip install` directement dans le `.venv` au lieu de déclarer la dépendance avec `uv add`, supprimer `uv.lock` dès qu'une résolution échoue, ou committer `.venv/`. Le lockfile est un résultat à relire, pas un fichier à éditer à la main ; un conflit se règle en comprenant les contraintes et en relançant `uv lock`.

> **En production / DevOps** : la CI installe avec `uv sync --locked` (ou `--frozen` si `uv lock --check` a déjà validé le lock), met en cache le répertoire uv avec une clé qui inclut `uv.lock`, puis construit la wheel une seule fois avant de la promouvoir. Les commandes locales et la CI doivent être identiques ; ne mettez aucun secret dans `pyproject.toml`, les tests ou les caches.

> **À savoir expliquer** : ce que décrivent respectivement `pyproject.toml`, `uv.lock` et `.venv`, pourquoi `uv lock --check` échoue après une modification de contrainte, et pourquoi il faut tester la wheel dans un environnement neuf plutôt que de se contenter d'un build vert.

## 1.4 TP 1 : Initialiser un projet uv et une CLI minimale

**Objectif** : créer un projet `task-cli`, ajouter une commande, comprendre le lock et exécuter un premier script typé.

**Étape 1 : commandes** :

```bash
uv init --package --python 3.12 task-cli
cd task-cli
uv add --dev ruff pyright pytest
uv lock --check
uv run python -c "import sys; print(sys.version)"
```

**Étape 2 : configuration** : ajoutez dans `pyproject.toml` un script `task-cli = "task_cli.cli:main"`, activez ruff et pyright, puis créez `src/task_cli/cli.py` (le dossier et `__init__.py` sont déjà créés par `uv init --package`).

**Étape 3 : script minimal** : le code suivant crée une tâche immuable, la sérialise en JSON et illustre le parsing d'arguments. Dans un vrai projet, `main()` lit `sys.argv` ; ici, une démo par défaut s'exécute si aucun argument n'est fourni.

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

**Étape 4 : vérifications** :

```bash
uv run python src/task_cli/cli.py
uv run python src/task_cli/cli.py "ecrire les tests" --priority 3
uv run ruff check .
uv run ruff format --check .
uv run pyright
uv run task-cli "verifier le lock" --priority 2
```

**Ce que chaque étape cherche à démontrer et ce qu'il faut observer** :

- **Étape 1** : montre qu'`uv` gère à la fois le projet, l'environnement et le lock. Observez les fichiers créés (`pyproject.toml`, `src/task_cli/`, `uv.lock` après le premier `add`) et le code de sortie de `uv lock --check`. Si `uv lock --check` échoue juste après `uv init`, lisez le message : il indique généralement qu'il faut lancer `uv lock` une première fois.
- **Étape 2** : relie le nom de commande `task-cli` au module `task_cli.cli` et à la fonction `main`. Observez que le paquet et le nom de commande diffèrent (`underscore` vs tiret) : c'est normal. Testez `uv run task-cli --help` avant de tester le code : si la commande n'existe pas, le problème est dans `[project.scripts]` ou dans le réinstallé (`uv sync`).
- **Étape 3** : lit le code de haut en bas comme trois responsabilités séparées. `Task` décrit la donnée et reste immuable ; `build_parser()` décrit uniquement les arguments et les valeurs acceptées ; `main()` orchestre parsing → construction → validation métier → sérialisation JSON → code de sortie. Le `if __name__ == "__main__"` permet d'exécuter le script directement tout en important `main` depuis un test sans effet de bord. Piège : `title.strip()` n'est fait que dans `main`, donc `Task` pourrait contenir une chaîne vide si on l'instancie autrement ; c'est acceptable pour un exercice, mais en TP 3 l'invariant ira dans `__post_init__`.
- **Étape 4** : observez d'abord la sortie JSON, puis les outils. `uv run ruff check .` cherche des problèmes de style/qualité ; `uv run ruff format --check .` vérifie le formatage sans modifier ; `uv run pyright` vérifie les types ; `uv run task-cli ...` vérifie le point d'entrée installé. Un résultat différent entre `python src/task_cli/cli.py` et `uv run task-cli` signale souvent un problème d'import ou d'installation, pas un bug de logique.

**Résultat attendu** : `{"title": "relire le code", "priority": 1, "done": false}`, puis `{"title": "ecrire les tests", "priority": 3, "done": false}`. Vérifiez que `uv.lock` existe, que `.venv/` n'est pas versionné et que `uv lock --check` retourne 0. Si `uv run task-cli` échoue, vérifiez que `[project.scripts]` pointe vers le bon module et que le paquet est bien installé en mode éditable (`uv sync`).

### Dépannage

- **`No module named task_cli`** : le layout `src/` exige que le projet soit installé ou que `PYTHONPATH=src` soit défini ; `uv sync` et le backend de build s'en chargent.
- **Le lock change à chaque `uv run`** : une dépendance n'est pas déclarée ou une contrainte est trop large ; lancez `uv lock` puis `uv lock --check` en CI.
- **Version de Python différente** : vérifiez `.python-version`, `requires-python` et la version utilisée par la CI ; `uv python pin 3.12` met à jour le fichier.

## 1.5 Quiz

1. Quelle différence entre `pyproject.toml` et `uv.lock` ?
2. Pourquoi `uv sync --locked` est-il préférable en CI ?
3. À quoi servent les groupes de dépendances par rapport aux extras ?
4. Pourquoi éviter `pip install` dans un projet géré par uv ?
5. Que doit contenir une fonction `main()` de CLI et que ne doit-elle pas contenir ?

> **À retenir**
> Un projet Python moderne est **déclaré** (`pyproject.toml`), **verrouillé** (`uv.lock`), **isolé** (`.venv`) et **outillé** (ruff, typage, tests, CI). `uv` rend ces étapes rapides et cohérentes ; la discipline consiste à ne jamais contourner le lock ni mélanger les environnements.
<!-- DETAIL:FIN -->
