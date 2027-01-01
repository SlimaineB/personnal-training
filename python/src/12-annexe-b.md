# Annexe B : Checklists et modèles

<!-- ESSENTIEL:DEBUT -->
## En bref

- [ ] Python cible et version minimale définis dans `pyproject.toml` (`requires-python`) et `.python-version`.
- [ ] Projet initialisé avec `uv init --app` (application non empaquetée) ou `uv init --package`/`--lib` (paquet avec layout `src/`, `[build-system]` et `[project.scripts]` pour une CLI publiable).
- [ ] `.gitignore` exclut `.venv/`, `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `dist/`, `.env`.
- [ ] `uv.lock` versionné ; les dépendances sont ajoutées avec `uv add` et `uv add --dev`, pas à la main.
- [ ] `pyproject.toml` configure ruff, mypy/pyright, pytest et la couverture.
- [ ] Entry point déclaré dans `[project.scripts]` et testé via `uv run <commande>`.
- [ ] README avec installation, commandes, configuration, format d'entrée/sortie et procédure de rollback.
- [ ] Tests minimaux et CI qui exécute `uv sync --locked`, lint, typage et tests.
- [ ] Aucun secret, token ou fichier `.env` réel dans le dépôt.
- [ ] `uv build` produit une wheel testée dans un environnement neuf. [project.scripts]
orders = "orders.cli:main"

## Parcours du chapitre

- B.1 Nouveau projet Python
- B.2 Modèle `pyproject.toml`
- B.3 Modèle de README de projet
- Rôle
- Installation
- Utilisation
- Configuration
- Format d'entrée
- Sortie et codes de sortie
- Exploitation
- Développement
- B.4 Revue de code
- B.5 Sécurité et supply chain
- B.6 Pipeline de données
- B.7 Modèle de contrat de données
- B.8 Modèle d'ADR
- Contexte
- Décision
- Alternatives envisagées
- Conséquences
- B.9 Mise en production et rollback
- B.10 Checklist CI
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## B.1 Nouveau projet Python

- [ ] Python cible et version minimale définis dans `pyproject.toml` (`requires-python`) et `.python-version`.
- [ ] Projet initialisé avec `uv init --app` (application non empaquetée) ou `uv init --package`/`--lib` (paquet avec layout `src/`, `[build-system]` et `[project.scripts]` pour une CLI publiable).
- [ ] `.gitignore` exclut `.venv/`, `__pycache__/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, `dist/`, `.env`.
- [ ] `uv.lock` versionné ; les dépendances sont ajoutées avec `uv add` et `uv add --dev`, pas à la main.
- [ ] `pyproject.toml` configure ruff, mypy/pyright, pytest et la couverture.
- [ ] Entry point déclaré dans `[project.scripts]` et testé via `uv run <commande>`.
- [ ] README avec installation, commandes, configuration, format d'entrée/sortie et procédure de rollback.
- [ ] Tests minimaux et CI qui exécute `uv sync --locked`, lint, typage et tests.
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
  uv sync --locked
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
- [ ] `uv sync --locked` en CI ; actions tierces épinglées par SHA ; permissions CI minimales.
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
- [ ] Installation avec `uv sync --locked --all-groups` ; cache activé sans masquer un lock périmé.
- [ ] `ruff check`, `ruff format --check`, `mypy`/`pyright`, `pytest` avec couverture.
- [ ] Matrice Python alignée sur `requires-python` et les versions supportées.
- [ ] Tests d'intégration séparés ou marqués, avec services éphémères si nécessaire.
- [ ] Build (`uv build`) et installation de la wheel dans un environnement neuf.
- [ ] Publication uniquement sur tag protégé ou environnement approuvé ; SBOM et artefacts conservés.
<!-- DETAIL:FIN -->
