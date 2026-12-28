# À retenir — Python moderne en pratique

Cette fiche condense les réflexes d'un projet Python moderne avant un entretien, une revue ou un incident. Elle ne remplace pas les travaux pratiques : seuls les gestes répétés ancrent la méthode.

## Les notions expliquées simplement

**Projet reproductible avec uv.** `uv` gère projet, environnement et dépendances ; `pyproject.toml` déclare les contraintes, `uv.lock` fige versions et empreintes, `.venv` contient l'environnement isolé. Analogie : la recette et le ticket de livraison. En production, `uv sync --frozen` aligne CI (intégration continue) et poste ; un layout `src/` évite les imports accidentels.

**Typage statique comme contrat.** Une annotation (`x: int`) documente l'intention ; mypy ou pyright la vérifie sans exécuter le code. `Any` désactive le contrôle, `Protocol` décrit un contrat structurel, `NewType` distingue deux identifiants, `Literal` ferme une liste de valeurs. Analogie : étiquette et contrôleur. Un mode strict progressif attrape les erreurs de plomberie avant la revue.

**Dataclasses et Pydantic.** Une dataclass génère constructeur, affichage et comparaison depuis les champs ; `frozen=True` gèle, `slots=True` économise la mémoire, `__post_init__` vérifie les invariants (règles toujours vraies). Pydantic (`BaseModel`) valide et convertit les données externes. Analogie : le guichet de douane et l'objet contrôlé. On valide à l'entrée, puis on fait confiance au domaine.

**Frontières de confiance.** Ce sont les points d'entrée de données non maîtrisées : JSON, HTTP (protocole du Web), CSV (valeurs séparées par des virgules), environnement. Pydantic v2 expose `errors()` (`loc`, `type`, `msg`), refuse les champs inconnus, masque les secrets avec `SecretStr` et valide la configuration au démarrage. Analogie : formulaire refusé au guichet. On pilote sur `type` et `loc`, jamais sur le message texte.

**Données tabulaires et contrat.** Un DataFrame est un tableau à colonnes nommées ; le dtype est le type d'une colonne (`object` est lent, `Int64`/`string` gèrent l'absence, `datetime64[ns, UTC]` fixe le temps universel coordonné). Vue et copie diffèrent, `merge(validate="many_to_one")` vérifie la cardinalité. On vectorise au lieu d'`iterrows`, on met les rejets en quarantaine et on écrit en Parquet (format colonnaire) atomiquement. Analogie : chaîne de montage avec contrôle qualité.

**Architecture, erreurs, configuration.** On sépare domaine (règles pures), application (cas d'usage), adaptateurs (fichier, réseau, base) et points d'entrée (CLI, HTTP), avec injection de dépendances. Exceptions hiérarchisées, `raise ... from exc` (cause conservée) et codes de sortie documentés font partie du contrat. Configuration validée au démarrage ; journaux structurés (champs stables, corrélation), sans secrets. Analogie : le restaurant et sa recette.

**Concurrence et asyncio.** `asyncio` exécute des coroutines sur une boucle d'événements : chaque `await` rend la main, adapté aux charges d'attente (I/O-bound, entrées/sorties). Le GIL (verrou global de l'interpréteur) empêche les threads de paralléliser le calcul Python ; on utilise des processus. Sémaphore, timeout, annulation relayée et retry avec backoff/jitter bornés protègent l'aval. Analogie : serveur seul en salle. Un appel bloquant gèle toute la boucle.

**Tests, qualité et CI.** Pyramide : unitaires (rapides), intégration (plusieurs composants), bout en bout (CLI/API). Fixture prépare et nettoie, paramétrage rejoue plusieurs entrées, un faux simplifie une dépendance. La couverture compte le code exécuté, pas la qualité des assertions ; un test fragile dépend de l'horloge ou du réseau. ruff (lint et formatage), pre-commit et CI forment le filet. Analogie : contrôle technique.

**Sécurité et chaîne d'approvisionnement.** La supply chain couvre dépendances directes/transitives, build et CI. API sûres : SQL (langage de requête) paramétré, sous-processus sans shell, chemins vérifiés sous une racine, JSON/YAML sûr au lieu de `pickle` (pouvant exécuter du code), URL contrôlées contre l'SSRF (requêtes vers le réseau interne). Lockfile garantit la reproductibilité, pas l'innocuité : `pip-audit`, SBOM (inventaire des composants), moindre privilège. Analogie : portes contrôlées.

**Projet réel et exploitation.** Le legacy (code existant) se migre par tests de caractérisation, étrangleur ou canari (fraction du trafic), avec retour arrière testé. On construit l'artefact une fois, on gère les schémas en expand/contract, on suit SLI (indicateur), SLO (objectif) et budget d'erreur. Sans `SIGTERM` géré ni readiness, un déploiement coupe les requêtes. Analogie : remplacer les rails sous les trains ; ADR et dette nommée évitent l'héroïsme.

## L'essentiel en 10 idées

1. **Déclarer, verrouiller, rejouer.** `pyproject.toml` exprime l'intention, `uv.lock` la fige ; sans verrou ni `--frozen`, deux machines divergent. Piège : modifier les contraintes sans relire le diff ou committer `.venv`.

2. **Les types sont une documentation exécutable.** Annoncer entrées et sorties aide l'humain, l'IDE et l'analyse statique, sans coût à l'exécution. Piège : faire taire l'outil avec `Any`, `cast` ou `# type: ignore` au lieu de corriger le contrat.

3. **Valider à la frontière.** JSON, CSV et environnement sont hostiles jusqu'à preuve du contraire ; Pydantic convertit, refuse et rapporte des erreurs structurées. Piège : propager un dictionnaire non validé jusqu'au métier.

4. **Dataclass pour les valeurs, Pydantic pour les messages.** La première est légère et immuable, le second adapté au parsing et à la sérialisation. Piège : croire que `frozen=True` rend immuable une liste contenue.

5. **Un DataFrame a un schéma.** Typer dès la lecture, gérer les valeurs absentes, valider les jointures et écrire atomiquement. Piège : dtype `object`, copies involontaires et `merge` qui double les volumes.

6. **Les erreurs font partie de l'API.** Distinguer erreur attendue et inattendue, conserver la cause et mapper vers un code de sortie. Piège : `except Exception: pass`, qui masque l'incident jusqu'à la panne.

7. **Asyncio recouvre les attentes, pas les calculs.** La boucle avance plusieurs coroutines pendant l'attente réseau, mais un calcul ou appel bloquant fige tout. Piège : `time.sleep` ou client synchrone dans une coroutine.

8. **Borner pour tenir.** Timeouts, sémaphores, files bornées, retries limités et backoff avec jitter protègent mémoire et aval. Piège : retenter sans limite une opération non idempotente et créer des doublons.

9. **Mesurer avant d'optimiser.** Profilage CPU et mémoire, puis audit des dépendances, SBOM et moindre privilège. Piège : accélérer avec une structure inadaptée ou confondre verrouillage et sécurité.

10. **Livrer, observer, revenir.** Artefact unique promu entre environnements, migration progressive, arrêt propre et indicateurs utilisateur. Piège : reconstruire une image par environnement ou couper sans gérer `SIGTERM`.

## Le modèle mental en une page

```text
données brutes (JSON, CSV, API, env)
        │  frontière de confiance
        ▼
Pydantic : valider, normaliser, refuser ──▶ erreurs structurées / quarantaine
        │
        ▼
dataclasses / domaine typé ──▶ transformation (vectorisée) ──▶ contrat de données
        │
        ▼
Parquet atomique ──▶ stockage / API / CLI ──▶ tests, CI, observation
```

Le flux sépare le contrôle à l'entrée de la logique métier. Les erreurs ne disparaissent pas : elles sont structurées et comptées. La CI rejoue le verrou et l'exploitation compare entrées et sorties.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Synchroniser | `uv sync --frozen --all-groups` | verrou, `.venv`, versions | committer `.venv` ou synchroniser sans verrou |
| Ajouter une dépendance | `uv add "pydantic>=2.7,<3"` | diff de `pyproject.toml` et `uv.lock` | dépendance non revue, version flottante |
| Vérifier le verrou | `uv lock --check` | résolution cohérente | modifier les contraintes sans relock |
| Linter et formater | `uv run ruff check .` ; `ruff format --check` | erreurs, diff de style | désactiver une règle sans justification |
| Vérifier les types | `uv run mypy src tests` ou `pyright` | erreurs de contrat | multiplier `cast` et `Any` |
| Tester | `uv run pytest -q --cov=orders` | échecs, branches non couvertes | se fier à 100 % de couverture |
| Auditer | `uvx pip-audit` ; générer un SBOM | avis, versions, provenance | croire le lockfile suffisant |
| Valider une entrée | `model_validate_json` ; lire `errors()` | `loc`, `type`, compteurs | journaliser l'entrée brute ou un secret |
| Exécuter la CLI | `uv run orders ingest data.jsonl` ; `echo $?` | code de sortie, stdout/stderr | secrets en argument visible |
| Profiler | `python -m cProfile -s cumulative ...` ; `py-spy top` | fonction chaude, mémoire, latence | optimiser sans mesure préalable |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Installer avec `pip` dans l'interpréteur système | conflits entre projets | environnement `uv` et lockfile versionnés |
| `except Exception: pass` | erreur masquée, diagnostic impossible | capturer précis, ajouter du contexte, `raise ... from` |
| `pickle.loads` sur des octets externes | exécution de code arbitraire | JSON validé par Pydantic |
| Boucle `iterrows` sur un gros volume | pipeline lent, mémoire incontrôlée | vectoriser ou utiliser Polars/DuckDB |
| Aucun timeout réseau | tâches et connexions saturées | timeout, sémaphore, retry borné |
| Secret dans un log ou une URL | fuite durable dans les journaux | `SecretStr`, source dédiée, rotation |
| Rejeter des lignes sans trace | totaux incohérents, cause perdue | quarantaine avec motif et compteurs |
| Reconstruire l'artefact par environnement | comportement non reproductible | construire une fois, promouvoir le même artefact |

## Ce qu'il faut savoir expliquer à l'oral

**Pourquoi un lockfile ne suffit-il pas à la reproductibilité ?** Il fixe versions et empreintes, mais il faut aussi une version de Python maîtrisée, un index contrôlé et des options de build stables ; il ne prouve pas que le paquet est sûr.

**Quelle différence entre annotation et validation ?** L'annotation décrit l'intention pour les humains et les analyseurs statiques, sans contrôle à l'exécution. Pydantic vérifie réellement les données à la frontière et produit des erreurs structurées.

**Quand utiliser une dataclass plutôt que Pydantic ?** Pour les valeurs internes et règles métier légères, surtout immuables ; Pydantic sert au parsing, à la normalisation, à la sérialisation et aux données non fiables.

**Pourquoi `asyncio` ne parallélise-t-il pas du calcul ?** La boucle exécute les coroutines sur un seul thread et ne reprend la main qu'à un `await` ; un calcul long bloque tout. Le GIL empêche aussi les threads de paralléliser le bytecode Python.

**Comment gérer un retry sans créer de doublons ?** Réserver le retry aux erreurs transitoires, borner les essais, ajouter backoff et jitter, fixer une échéance globale et rendre l'opération idempotente avec une clé unique.

**Que mesure la couverture ?** Elle compte lignes ou branches exécutées, pas la qualité des assertions ni les cas oubliés ; couverture des branches critiques et tests de mutation sont plus instructifs.

**Comment préparer un arrêt propre ?** Sur `SIGTERM`, cesser d'accepter les requêtes, se retirer de la découverte, terminer les opérations dans une échéance, libérer les ressources et sortir.

## Mini-scénario

02 h 10, le pipeline nocturne double les revenus dans le tableau de bord ; la tâche a dépassé son créneau et une alerte de fraîcheur est déclenchée.

1. **Qualifier avec les compteurs.** Lire journaux structurés et compteurs lus/valides/rejetés, comparer entrées et sorties et repérer le lot. On ne relance rien avant d'avoir une photo.
2. **Isoler et préserver.** Désactiver la publication en aval, conserver fichiers bruts, manifeste, configuration et journal en lecture seule ; vérifier qui a déployé quel artefact.
3. **Reproduire hors production.** Rejouer le lot avec le même verrou et constater s'il vient d'une jointure `many_to_many`, d'un retry non idempotent ou d'une écriture non atomique.
4. **Corriger la cause.** Ajouter clé d'idempotence ou validation de cardinalité, écrire dans un temporaire renommé, puis test de non-régression et contrôle de volume.
5. **Déployer progressivement.** Promouvoir le même artefact, traiter un échantillon, comparer entrées, sorties et latence, puis élargir.
6. **Prouver et apprendre.** Vérifier la réconciliation des totaux, durcir l'alerte sur le taux de rejet et consigner l'incident avec une décision d'architecture.

## Si vous ne retenez que cinq choses

- `pyproject.toml` exprime l'intention, `uv.lock` fige la réalité : CI et poste rejouent le même verrou.
- Les types se vérifient avant, les données se valident à la frontière : le domaine travaille ensuite sur des valeurs sûres.
- Un DataFrame sans schéma est une dette : typer, valider les jointures, tracer les rejets et écrire atomiquement.
- Asyncio recouvre les attentes, pas les calculs : timeout, sémaphore, annulation et retries bornés sont obligatoires.
- Sécuriser la chaîne, mesurer avant d'optimiser, livrer par petits pas avec retour arrière.
