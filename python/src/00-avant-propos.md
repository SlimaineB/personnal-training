# Avant-propos : mode d'emploi

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce cours s'adresse aux développeurs, data engineers, SRE/DevOps et ingénieurs backend qui veulent passer d'un code « qui marche » à un **projet maintenable, typé, testé, packagé, sécurisé et reproductible**. Il met l'accent sur les bonnes pratiques de développement modernes : projet `uv`, typage statique, dataclasses, validation de frontières avec **Pydantic v2**, manipulation de données avec **pandas** (et alternatives comme Polars ou DuckDB), structure de code, gestion d'erreurs, configuration, tests, qualité, CI/CD, sécurité de la chaîne d'outils et performance. Si vous découvrez Python, commencez par le chapitre **Les bases de Python : premiers pas** placé juste après cet avant-propos : il couvre l'exécution d'un script, les types, les collections, les fonctions, les modules, les erreurs, les fichiers et les classes avec des exercices corrigés. Vous pouvez ensuite enchaîner sur le module 1 sans prérequis de syntaxe implicite. Si vous écrivez déjà du Python, parcourez rapidement ce chapitre pour vérifier les pièges (mutabilité, valeurs par défaut, encodage, exceptions) puis attaquez directement le module 1.

## Parcours du chapitre

- Parcours et travaux pratiques
- Les principes directeurs
- Outils et périmètre
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce cours s'adresse aux développeurs, data engineers, SRE/DevOps et ingénieurs backend qui veulent passer d'un code « qui marche » à un **projet maintenable, typé, testé, packagé, sécurisé et reproductible**. Il met l'accent sur les bonnes pratiques de développement modernes : projet `uv`, typage statique, dataclasses, validation de frontières avec **Pydantic v2**, manipulation de données avec **pandas** (et alternatives comme Polars ou DuckDB), structure de code, gestion d'erreurs, configuration, tests, qualité, CI/CD, sécurité de la chaîne d'outils et performance.

Si vous découvrez Python, commencez par le chapitre **Les bases de Python : premiers pas** placé juste après cet avant-propos : il couvre l'exécution d'un script, les types, les collections, les fonctions, les modules, les erreurs, les fichiers et les classes avec des exercices corrigés. Vous pouvez ensuite enchaîner sur le module 1 sans prérequis de syntaxe implicite. Si vous écrivez déjà du Python, parcourez rapidement ce chapitre pour vérifier les pièges (mutabilité, valeurs par défaut, encodage, exceptions) puis attaquez directement le module 1.

Le fil rouge est un **projet de traitement de commandes** : des fichiers et événements JSON arrivent de plusieurs sources, doivent être validés, transformés, agrégés, stockés au format Parquet et exposés via une CLI. Chaque module ajoute une couche de qualité et explique pourquoi elle existe, quels pièges elle évite et comment la vérifier. Les exemples sont exécutables avec Python 3.10 ou plus récent ; les recommandations visent Python 3.12/3.13 et les versions actuelles de l'écosystème (Pydantic 2.x, pandas 2.x, uv 0.7+). Vérifiez toujours la documentation de votre version.

> **Avertissement**
> Les commandes de ce cours créent des environnements virtuels, téléchargent des dépendances, modifient des fichiers de projet, exécutent des tests et parfois des conteneurs. Travaillez dans un dépôt de formation, lisez un `pyproject.toml` avant de l'exécuter, épinglez vos dépendances avec un fichier de verrouillage et n'installez jamais un paquet sur un interpréteur système de production. Les exemples de sécurité offensifs sont limités aux tests locaux et à des données fictives.

**Durée** : environ 40 heures de contenu structuré, TP inclus, plus 6 à 8 heures pour les préliminaires si vous débutez, plus 2 heures d'examen blanc. **Niveau** : débutant à avancé. **Prérequis** : aucune connaissance préalable de Python si vous suivez le chapitre « Les bases de Python » ; sinon, syntaxe Python, fonctions, classes, modules et exceptions. Dans les deux cas, savoir utiliser la ligne de commande et Git, et avoir des notions de JSON et de SQL, est utile. Aucune expérience préalable de Pydantic, d'uv ou de pandas avancé n'est nécessaire.

## Parcours et travaux pratiques

| Module | Contenu | TP / atelier |
|---|---|---|
| **Préliminaires : Les bases de Python** | Interpréteur, variables et types, chaînes, collections, conditions, boucles, fonctions, modules, import, erreurs, fichiers/JSON, classes, pièges et exercices corrigés | Exercices guidés et corrigés |
| **1 : Projet Python moderne et uv** | Environnements, `pyproject.toml`, `uv init/add/sync/lock/run`, groupes de dépendances, workspaces, scripts, build, outillage | TP 1 : initialiser un projet uv et une CLI minimale |
| **2 : Typage statique et contrats** | Annotations, `Optional`/`Union`, génériques, `Protocol`, `TypedDict`, `Literal`, `Annotated`, `NewType`, mypy/pyright, frontières | TP 2 : contrats typés et protocoles |
| **3 : Dataclasses et modèles de domaine** | `@dataclass`, `frozen`, `slots`, `kw_only`, `field`, `__post_init__`, invariants, immutabilité, comparaison avec Pydantic | TP 3 : domaine commande et lignes de commande |
| **4 : Pydantic v2 aux frontières** | `BaseModel`, `Field`, validateurs, types contraints, unions discriminées, sérialisation, JSON Schema, erreurs, settings | TP 4 : valider des événements JSON et rapporter les erreurs |
| **5 : Données avec pandas (et alternatives)** | Types, index, copies/views, nettoyage, jointures, agrégations, temps, Parquet/Arrow, contrats de données, qualité | TP 5 : ETL pandas + validation Pydantic + Parquet |
| **6 : Structure, config, CLI, erreurs, logs** | Layout `src`, import cycles, injection de dépendances, hiérarchie d'exceptions, `pathlib`, config `pydantic-settings`, CLI, logs structurés | Atelier : CLI configurée et journalisée |
| **7 : Async, I/O et concurrence** | `asyncio`, `async`/`await`, annulation, timeouts, files, backpressure, threads/processus, GIL, retries, clients HTTP | Atelier : téléchargement concurrent avec limites et timeouts |
| **8 : Tests, qualité et CI/CD** | `unittest`/pytest, fixtures, paramétrage, mocks, couverture, ruff, mypy/pyright, pre-commit, CI matrice, lockfile, versioning | TP 6 : suite de tests, configuration qualité et CI |
| **9 : Sécurité, supply chain, performance** | Validation/sanitization, injection, secrets, `pickle`/`yaml`, sous-processus, audit des dépendances, SBOM, profils, benchmarks | Atelier : durcir les dépendances et profiler un pipeline |
| **10 : Projet réel et revue de code** | Architecture d'un pipeline de données, migration legacy, documentation, packaging, déploiement, observabilité, revue et dette | Atelier final : revue complète et plan de mise en production |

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
<!-- DETAIL:FIN -->
