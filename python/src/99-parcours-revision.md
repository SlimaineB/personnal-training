# Parcours de révision : python

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. **Un projet reproductible tient sur trois objets** : `pyproject.toml` pour les contraintes, `uv.lock` pour les versions et hashes, `.venv` pour l'exécution. En CI, utilisez `uv sync --locked` (ou `--frozen` après `uv lock --check`) et testez la wheel dans un environnement neuf.

2. **Les types décrivent, la validation protège** : une annotation ne refuse rien à l'exécution ; `Literal`, `NewType`, `Annotated`, `TypedDict` et `Protocol` clarifient le domaine, mais les données externes se valident avec Pydantic ou un parseur. `Any` se propage, `object` force à vérifier.

3. **Les dataclasses sont pour le domaine** : elles génèrent constructeur, affichage et égalité ; `frozen=True` est une immutabilité de surface, `slots=True` économise la mémoire, `kw_only=True` évite les erreurs d'ordre. Les invariants vivent dans `__post_init__` ou une fabrique, et l'argent se compte en centimes entiers ou en `Decimal`.

4. **Pydantic garde la porte** : `extra="forbid"` refuse les champs inconnus, le mode strict évite les conversions surprises, les validateurs `before`/`after` normalisent et vérifient, les unions discriminées donnent des erreurs précises. Pilotez sur `type` et `loc`, jamais sur `msg` ni sur `input`, et n'exposez pas le modèle d'entrée comme réponse.

5. **Un DataFrame a un schéma** : lisez avec des dtypes explicites, préférez les types nullables, stockez les instants en UTC, validez `how` et `validate` dans `merge`, vérifiez l'unicité des clés et la conservation des totaux, et écrivez Parquet atomiquement.

6. **Structurez et validez tôt** : les dépendances vont vers l'intérieur ; les erreurs forment une hiérarchie avec causes conservées et codes de sortie documentés ; la configuration se charge et se valide au démarrage ; les résultats machine vont sur `stdout`, les logs structurés sur `stderr`, sans secrets.

7. **Async recouvre les attentes, il ne parallélise pas le calcul** : une coroutine ne démarre qu'à l'`await`, l'annulation est coopérative et `CancelledError` doit être relancée. Bornez concurrence, files, deadlines et retries ; réservez les processus au CPU et les threads aux I/O.

8. **Testez le comportement, pas les lignes** : un bon test est déterministe, isolé, lisible et rapide ; préférez les fakes aux mocks, injectez l'horloge, couvrez les cas limites et les erreurs, et corrigez la cause d'un test fragile au lieu de le relancer. La couverture est un indicateur, pas un objectif.

9. **Chaque frontière a une API sûre** : requêtes paramétrées, listes d'arguments sans shell, `yaml.safe_load`, JSON validé au lieu de `pickle`, chemins résolus sous une racine, contrôle DNS et des redirections pour les URL, secrets jamais loggés ni passés en arguments. Un lockfile et un SBOM documentent et tracent, ils ne prouvent pas l'innocuité.

10. **Mesurez, livrez petit, préparez le retour** : profilez avant d'optimiser, privilégiez algorithme, I/O et structures ; migrez par caractérisation et paliers, construisez une fois l'artefact avant de le promouvoir, `readyz` avant le trafic, `SIGTERM` pour un arrêt propre, `expand/contract` pour les schémas, SLI/SLO et budget d'erreur pour arbitrer, runbook et rollback testé pour réagir.

## 4. Le mécanisme réel

Cette section propose un ordre de révision réaliste sur deux semaines, à adapter selon votre point de départ. L'objectif n'est pas de relire tout le cours, mais de réactiver les gestes et les raisonnements essentiels, puis de vérifier par la pratique.

| Jour | Thème | À savoir refaire sans notes | Vérification rapide |
|---|---|---|---|
| J1 | Bases Python | Types, collections, fonctions, erreurs | Écrire un parseur de ligne qui valide un montant en centimes |
| J2 | uv et projet | `init`, `add`, `sync --locked`, `build` | Créer un projet, lancer tests et wheel dans un venv neuf |
| J3 | Typage et dataclasses | Annotation vs validation, `Literal`/`NewType`, `frozen`/`slots` | Modéliser une commande avec invariants et types riches |
| J4 | Pydantic | `Field`, `ConfigDict`, `before`/`after`, `extra="forbid"` | Valider un événement JSON et lister `loc`/`type` des erreurs |
| J5 | pandas et Parquet | dtypes, `merge(validate=...)`, UTC, écriture atomique | Rejouer un petit ETL avec quarantaine et contrôle des totaux |
| J6 | Structure et CLI | Couches, exceptions, settings, logs, codes de sortie | Écrire une CLI qui lit un JSONL et retourne un résumé |
| J7 | Repos ou rattrapage | Relire ses notes et refaire les TP 1 à 5 | Corriger les exercices sans regarder les corrigés |
| J8 | Async | Coroutine, `Task`, annulation, sémaphore, deadline, retry | Écrire un téléchargement borné avec timeout et rapport |
| J9 | Tests et CI | Fixtures, fakes, `autospec`, couverture, matrice | Configurer ruff, typage, tests et workflow reproductible |
| J10 | Sécurité et performance | API sûres, `pickle`, SSRF, `pip-audit`, profilage | Durcir un parseur et profiler une agrégation |
| J11 | Projet réel | Canari, `expand/contract`, `readyz`, `SIGTERM`, SLO | Rédiger un plan de bascule et un runbook d'une page |
| J12 | Revue et synthèse | Checklist de revue, ADR, dix idées clés | Relire un de vos modules avec la grille de revue |

Pour chaque thème, appliquez le cycle **expliquer, refaire, vérifier** : expliquez à voix haute le concept en une minute sans jargon inutile, refaites un exercice minimal sans copier, puis vérifiez avec une commande ou un test. Si vous ne pouvez pas expliquer pourquoi `frozen=True` ne gèle pas une liste, pourquoi un `inner join` peut faire baisser un total, pourquoi `exception["input"]` ne doit pas partir dans une réponse HTTP ou pourquoi un canari de 1 % peut être insuffisant, revenez au chapitre correspondant et à la section complète.

Quelques automatismes à acquérir avant de se considérer prêt : créer un projet `uv` et vérifier son lock ; écrire une dataclass immuable avec invariant ; valider un JSON avec Pydantic sans laisser fuiter l'entrée ; lire un CSV avec des dtypes explicites et faire une jointure validée ; borner des tâches asynchrones avec sémaphore, timeout et retry ; écrire un test déterministe avec fake et `tmp_path` ; configurer une CI qui rejoue les commandes locales ; expliquer pourquoi `pickle.loads` est dangereux et quelle API sûre utiliser à la place ; mesurer avant d'optimiser ; et préparer un déploiement réversible. Ces automatismes recoupent les exercices et ateliers du cours complet.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **Un projet reproductible tient sur trois objets**.
- [ ] Je peux expliquer sans notes : **Les types décrivent, la validation protège**.
- [ ] Je peux expliquer sans notes : **Les dataclasses sont pour le domaine**.
- [ ] Je peux expliquer sans notes : **Pydantic garde la porte**.
- [ ] Je peux expliquer sans notes : **Un DataFrame a un schéma**.
- [ ] Je peux expliquer sans notes : **Structurez et validez tôt**.
- [ ] Je peux expliquer sans notes : **Async recouvre les attentes, il ne parallélise pas le calcul**.
- [ ] Je peux expliquer sans notes : **Testez le comportement, pas les lignes**.
- [ ] Je peux expliquer sans notes : **Chaque frontière a une API sûre**.
- [ ] Je peux expliquer sans notes : **Mesurez, livrez petit, préparez le retour**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
