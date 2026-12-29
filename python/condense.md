# Version condensée — Python moderne en pratique

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante.

## L'essentiel en 7 idées

### 1. Un projet reproductible avec uv

`uv` gère l'environnement, les dépendances et les versions de Python, et remplace pip et virtualenv dans un flux unique. `pyproject.toml` déclare l'intention, tandis que `uv.lock` fige les versions exactes pour que la CI (intégration continue) et votre poste installent strictement la même chose. En pratique, on crée un environnement isolé, on rejoue le verrou avec `uv sync --frozen`, et on versionne le lockfile après relecture.

[Approfondir : dépendances et reproductibilité →](cours-complet.html#12-dependances-versions-et-reproductibilite)

### 2. Le typage statique comme contrat

Une annotation (`x: int`) documente l'entrée et la sortie attendues, puis mypy ou pyright vérifient ces contrats sans exécuter le code. Les types riches (`Protocol`, `Literal`, `NewType`) empêchent les confusions entre identifiants ou valeurs. On progresse vers un mode strict, module par module, plutôt que de masquer les erreurs avec `Any`.

[Approfondir : annotations et types riches →](cours-complet.html#21-annotations-essentielles-et-types-riches)

### 3. Dataclasses pour le domaine

Une dataclass génère constructeur, affichage et comparaison à partir des champs. `frozen=True` la rend immuable en surface, `slots=True` réduit la mémoire et `__post_init__` vérifie les invariants, ces règles qui doivent toujours rester vraies. On l'utilise pour les valeurs internes stables, en sachant qu'un champ mutable dans une instance gelée reste modifiable.

[Approfondir : dataclasses, options et pièges →](cours-complet.html#31-syntaxe-options-et-pieges)

### 4. Valider à la frontière avec Pydantic

Pydantic (`BaseModel`) valide et convertit les données non maîtrisées venant de JSON, d'une API HTTP (protocole du Web) ou de l'environnement. Il renvoie des erreurs structurées (`loc`, `type`, `msg`) et permet de refuser les champs inconnus ou masquer les secrets. On pilote sur `type` et `loc`, jamais sur le texte du message, et le domaine manipule ensuite des valeurs déjà sûres.

[Approfondir : modèles et champs Pydantic →](cours-complet.html#41-modeles-champs-et-configuration)

### 5. Un DataFrame a un schéma

Un DataFrame est un tableau à colonnes nommées, et le dtype est le type de chaque colonne. Typer dès la lecture, gérer les valeurs absentes, valider les jointures avec `merge(validate=...)` et vectoriser plutôt que boucler évitent les résultats faux et lents. Un dtype `object` ralentit tout ; `Int64`, `string` et `datetime64[ns, UTC]` gèrent l'absence, le texte et le temps universel coordonné, tandis que les lignes rejetées partent en quarantaine pour une écriture Parquet atomique.

[Approfondir : pandas, types et pièges →](cours-complet.html#51-pandas-types-selection-et-pieges)

### 6. Asyncio recouvre les attentes

`asyncio` exécute des coroutines sur une boucle d'événements : chaque `await` rend la main pendant une attente réseau. C'est adapté aux charges d'entrées/sorties, pas au calcul lourd, car un appel bloquant gèle toute la boucle, et le GIL (verrou global de l'interpréteur) empêche les threads de paralléliser le calcul Python. On borne toujours avec timeout, sémaphore, annulation et retry avec backoff et jitter.

[Approfondir : asyncio, coroutines et annulation →](cours-complet.html#71-asyncio-coroutines-taches-et-annulation)

### 7. Livrer, observer et revenir en arrière

On construit l'artefact une seule fois puis on le promeut entre environnements, avec des migrations de schéma progressives. Un déploiement propre gère `SIGTERM`, cesse d'accepter les requêtes et termine les opérations en cours. Un canari (petite fraction du trafic), des journaux structurés, des indicateurs utilisateur et un retour arrière testé limitent le risque et complètent la livraison.

[Approfondir : packaging, déploiement et observabilité →](cours-complet.html#102-packaging-deploiement-et-observabilite)

## Les 5 pièges à éviter

- Utiliser `except Exception: pass` : l'incident disparaît des journaux jusqu'à la panne.
- Faire taire le typage avec `Any`, `cast` ou `# type: ignore` au lieu de corriger le contrat.
- Propager un dictionnaire non validé depuis une API ou un fichier jusqu'au domaine métier.
- Lancer `time.sleep` ou un client synchrone dans une coroutine `asyncio`.
- Croire que le lockfile prouve l'innocuité d'une dépendance : il faut aussi auditer (`pip-audit`, SBOM) et limiter les privilèges.

## Si vous ne retenez que cinq choses

- `uv.lock` rejoue le même environnement ; le verrou se relit et se versionne.
- Les types se vérifient avant, les données se valident à la frontière.
- Un DataFrame sans schéma ni contrôle de jointure est une dette.
- Asyncio recouvre les attentes : toute attente et tout retry doivent être bornés.
- Mesurer avant d'optimiser, livrer par petits pas et préparer le retour arrière.
