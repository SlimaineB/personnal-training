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
