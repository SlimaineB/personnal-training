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

### 9.1.1 Associer chaque frontière à une API sûre plutôt qu'à un filtre

La défense la plus fiable consiste à ne pas construire soi-même la couche dangereuse. Le tableau ci-dessous associe les menaces les plus fréquentes aux API ou patrons à utiliser et à l'erreur typique à éviter ; il doit être lu comme une grille de revue de code, pas comme une liste exhaustive. Pour chaque entrée externe, demandez quel interpréteur ou quel consommateur va lire la donnée : SQL, shell, parseur YAML, désérialiseur, système de fichiers, moteur de template ou expression régulière. Si la donnée traverse un interpréteur, passez-la comme paramètre ou valeur plutôt que de la concaténer dans le code de cet interpréteur.

| Frontière | Menace typique | API/patron sûr | Erreur à éviter |
|---|---|---|---|
| SQL | Injection par concaténation | Requête paramétrée (`%s`, `?`) | `f"SELECT ... {user}"` |
| Shell | Injection de commande | Liste d'arguments, `shell=False` | `shell=True` avec chaîne |
| YAML | Construction d'objet arbitraire | `yaml.safe_load` | `yaml.load` sans loader sûr |
| Désérialisation | Exécution via `pickle` | JSON + validation Pydantic | `pickle.loads` sur source non fiable |
| Chemin fichier | Traversée, lien symbolique | `resolve()` + vérification de racine | `open(base + user_path)` |
| Expression Python | Exécution arbitraire | `ast.literal_eval`, parseur dédié | `eval`/`exec` |
| XML | Entités externes (XXE) | Parser sans entités | Parser XML par défaut permissif |
| Archive | Zip slip, bombe de décompression | Vérifier chaque membre et les tailles | `extractall` sans limites |

Le script ci-dessous illustre deux réflexes concrets : refuser toute expression qui n'est pas un littéral avec `ast.literal_eval`, et vérifier qu'un chemin résolu reste sous une racine. `ast.literal_eval` accepte les chaînes, nombres, tuples, listes, dicts, booléens et `None`, et rejette les appels, noms et opérateurs arbitraires ; il ne dispense pas de limiter la taille de l'entrée pour éviter une consommation mémoire ou une récursion excessive. Pour les chemins, `resolve()` suit les liens symboliques existants ; la comparaison doit utiliser `root in candidate.parents` ou `candidate.is_relative_to(root)` (Python 3.9+) et non un simple `startswith` sur une chaîne, qui accepterait `/srv/data-other` pour la racine `/srv/data`.

```python
import ast
import tempfile
from pathlib import Path


def parse_config_literal(raw: str) -> object:
    try:
        return ast.literal_eval(raw)
    except (ValueError, SyntaxError) as exc:
        raise ValueError("expression refusee") from exc


sample = "{'mode': 'strict', 'retries': 2}"
print(f"litteral={parse_config_literal(sample)}")
for payload in ("__import__('os').system('id')", "open('/etc/passwd')"):
    try:
        parse_config_literal(payload)
    except ValueError as exc:
        print(f"refuse={exc}")

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp).resolve()
    candidate = (root / ".." / "etc" / "passwd").resolve()
    print(f"hors_racine={candidate != root and root not in candidate.parents}")
```

Deux limites à connaître : la vérification `resolve()` puis ouverture séparée laisse une fenêtre de course (TOCTOU) si un attaquant peut modifier les liens entre les deux ; dans un contexte multi-utilisateur critique, ouvrez avec `os.open` et `O_NOFOLLOW` ou utilisez un répertoire de travail contrôlé. De même, une liste d'arguments protège de l'injection shell mais pas d'une option malveillante si le premier argument est un exécutable choisi par l'utilisateur ou si un argument commence par `-` et est interprété par le programme cible : fixez l'exécutable et utilisez `--` lorsque le programme cible le supporte. Pour les secrets, ne les passez jamais en argument de commande (visibles dans `ps`), préférez un fichier de permissions `600`, une variable d'environnement lue au démarrage ou un descripteur hérité.

### 9.1.2 Ce que `pickle` exécute réellement : démonstration sans charge malveillante

Le format `pickle` n'est pas un format de données passif comme JSON : c'est un langage d'instructions pour la machine virtuelle Python. Il peut référencer des modules et des globales par nom (`GLOBAL`, `STACK_GLOBAL`), reconstruire des objets et appeler des fonctions lors du chargement. Si une classe définit `__reduce__`, elle contrôle la paire `(callable, args)` exécutée par `pickle.loads` ; un attaquant peut donc provoquer un appel arbitraire, souvent via `os.system`, `subprocess` ou un constructeur détourné. Le même risque existe avec `shelve`, `marshal` (non conçu pour la sécurité), certains loaders YAML et les formats binaires qui désérialisent des classes arbitraires. `pickle.loads` n'a pas de mode « sûr » : même filtrer les imports est fragile et ne protège pas des bombes de décompression ou de récursion. Utilisez JSON, MessagePack, Avro/Protobuf avec schéma, ou une signature HMAC **et** un format validé si vous devez transporter des objets internes ; la signature protège l'intégrité, pas un émetteur compromis.

La démonstration ci-dessous utilise un callable inoffensif (`print`) pour montrer que le chargement exécute du code sans qu'aucune méthode de la classe ne soit appelée explicitement. En production, `pickle.loads` sur un octet stream reçu d'un client ou d'un stockage non maîtrisé suffit à donner l'exécution de code dans le processus.

```python
import pickle


class Payload:
    def __reduce__(self) -> tuple[object, tuple[str]]:
        return (print, ("pickle a execute un appel",))


raw = pickle.dumps(Payload())
print(f"taille={len(raw)} octets")
result = pickle.loads(raw)
print(f"resultat={result!r}")
```

Pour les entrées utilisateur, validez le schéma après désérialisation : `json.loads` peut lui-même consommer une mémoire excessive sur une structure très profonde ou un nombre énorme, et le JSON accepte des clés en double ou des types inattendus. Limitez la taille lue, la profondeur, le nombre d'éléments et le type attendu ; Pydantic ou un parseur strict fait ce travail, pas `pickle`.

### 9.1.3 SSRF : valider la résolution, les redirections et le schéma

Une **SSRF** (Server-Side Request Forgery) consiste à faire appeler par le serveur une URL qu'il n'aurait pas dû atteindre : boucle locale (`127.0.0.1`, `::1`), réseau privé (`10/8`, `172.16/12`, `192.168/16`, `fc00::/7`), lien-local (`169.254.0.0/16`, dont l'adresse de métadonnées cloud `169.254.169.254`), ou un service interne non authentifié. Une validation naïve du texte de l'URL (`"solve" in url`, rejet de `localhost`) ne suffit pas : un nom résout vers plusieurs adresses, les redirections HTTP peuvent basculer vers une IP interne, les schémas `file:`, `ftp:`, `gopher:` ou `data:` contournent les attentes, et une requête DNS peut changer entre la vérification et la connexion (rebinding). Défendez en profondeur : liste blanche de schémas et d'hôtes si le cas d'usage le permet, résolution DNS et rejet des adresses non globales, connexion épinglée sur l'adresse validée avec en-tête `Host` et SNI corrects, redirections vérifiées à chaque saut (ou désactivées), blocage des ports inhabituels, proxy sortant avec filtrage et limites de taille/temps de réponse.

```python
import ipaddress

samples = [
    "127.0.0.1",
    "10.0.0.5",
    "169.254.169.254",
    "192.168.1.10",
    "8.8.8.8",
    "::1",
    "fc00::1",
    "2001:4860:4860::8888",
]
for raw in samples:
    address = ipaddress.ip_address(raw)
    verdict = "autorise" if address.is_global else "refuse"
    print(f"{raw:20} global={address.is_global} loopback={address.is_loopback} -> {verdict}")
```

`ipaddress` distingue les plages que les bibliothèques HTTP non standard n'isolent pas ; notez qu'une adresse peut changer de catégorie selon la version de Python et les registres IANA, donc vérifiez aussi derrière un pare-feu réseau. La validation URL côté application ne remplace pas une politique de sortie réseau : un conteneur ou un sous-réseau dédié qui n'a pas accès au réseau privé ni au service de métadonnées bloque la classe entière d'attaques.

## 9.2 Supply chain et CI sécurisée

Le fichier `uv.lock` fixe les versions et les hashes des dépendances ; la CI doit utiliser `uv sync --frozen` pour refuser un environnement non verrouillé. Avant d'ajouter une dépendance, vérifiez son mainteneur, son activité, ses licences, ses dépendances transitives et sa surface d'attaque : une bibliothèque de 2 000 lignes avec 40 dépendances pour parser une date est un mauvais compromis. Utilisez un index de confiance, configurez les sources privées avec authentification et évitez les noms proches de paquets populaires (typosquatting).

Les audits automatisés complètent la revue : `pip-audit` (ou `uv x pip-audit`) compare les dépendances aux bases de vulnérabilités, `safety` est une alternative, et les outils de SBOM (`syft`, `cyclonedx-py`) produisent un inventaire des composants. Un SBOM est utile pour répondre rapidement à une alerte « telle version de bibliothèque est compromise ». Les mises à jour doivent être régulières et testées ; Renovate ou Dependabot peuvent ouvrir des PR, mais la CI et la revue restent la barrière.

En CI, appliquez le **principe du moindre privilège** : `permissions: contents: read` par défaut, secrets uniquement dans les jobs qui en ont besoin, pas de secrets exposés aux pull requests de forks, actions tierces épinglées par SHA plutôt que par tag mutable, et pas d'exécution de scripts téléchargés sans vérification. Séparez les workflows de test, de publication et de déploiement ; la publication doit être déclenchée par un tag ou une protection d'environnement, pas par n'importe quelle branche. Vérifiez les artefacts avant publication (`uv build`, inspection du contenu de la wheel, tests sur la wheel installée dans un environnement neuf).

### 9.2.1 Provenance, scripts d'installation et confiance dans les artefacts

Un lockfile prouve qu'une machine installe les mêmes versions et les mêmes hashes qu'une autre, pas que le paquet est sûr : si l'index ou le compte du mainteneur est compromis, le hash verrouillé correspondra simplement à l'artefact malveillant. La **provenance** ajoute la question « qui a construit quoi, depuis quel commit ? » : attestations de build (SLSA, Sigstore, PEP 740 sur PyPI), signatures détachées, publication depuis une CI épinglée. Vérifiez si votre écosystème fournit des attestations et si votre outil les contrôle, mais considérez-les comme un signal supplémentaire : un mainteneur compromis peut signer lui-même un artefact malveillant.

Les dépendances transitives et les scripts d'installation sont les angles morts : 10 dépendances directes avec 5 dépendances moyennes chacune représentent 50 paquets, souvent mis à jour sans revue détaillée. Les wheels peuvent embarquer du code natif ou des scripts post-installation ; un sdist exécute le backend de build dans l'environnement de build, donc installer depuis les sources n'est pas « plus sûr » par défaut. Préférez un index de confiance, vérifiez les mainteneurs et l'âge des paquets, utilisez des hashes, et limitez les paquets autorisés par une politique (`allowlist` ou registre privé) pour les environnements sensibles. Un SBOM et un inventaire des composants avec licences et versions sont les documents à produire pour répondre à une alerte en quelques minutes plutôt qu'en jours.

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

### 9.3.1 Estimer la complexité et le coût mémoire avant de micro-optimiser

Le levier principal reste la complexité algorithmique. Comparer une cible dans une liste de `n` éléments coûte `O(n)` par recherche ; faire `m` recherches coûte `O(n × m)`. Pour `n = 10 000` et `m = 2 000`, cela représente environ 20 millions de comparaisons, soit quelques dizaines de millisecondes en Python ; avec un `set`, chaque recherche est en moyenne `O(1)` et le coût tombe à quelques dixièmes de milliseconde, au prix d'un tableau de hachage qui consomme davantage de mémoire que la liste et ne préserve pas l'ordre. Le script suivant mesure ce rapport sur un jeu assez petit pour rester rapide ; les valeurs varient selon la machine, mais l'ordre de grandeur est stable. Un benchmark doit être répété, éventuellement avec `timeit`, et comparé à l'aide de la médiane plutôt qu'à partir d'une seule mesure.

```python
import time


def lookup_time(values: list[int], targets: list[int]) -> tuple[float, float]:
    start = time.perf_counter()
    found_list = sum(1 for target in targets if target in values)
    list_ms = (time.perf_counter() - start) * 1000
    value_set = set(values)
    start = time.perf_counter()
    found_set = sum(1 for target in targets if target in value_set)
    set_ms = (time.perf_counter() - start) * 1000
    assert found_list == found_set
    return list_ms, set_ms


values = list(range(10_000))
targets = list(range(0, 10_000, 5))
list_ms, set_ms = lookup_time(values, targets)
print(f"list_ms={list_ms:.1f} set_ms={set_ms:.1f} set_gagne={set_ms < list_ms}")
```

Cette estimation se fait avant d'écrire le code, mais elle ne remplace pas la mesure : les constantes cachées (coût d'une compréhension, allocations, conversions de types, cache CPU) peuvent déplacer le seuil. Pour la mémoire, distinguez les structures de taille fixe, les conteneurs Python qui surallouent, et les données temporaires créées par les copies ou les conversions. Un générateur qui produit les éléments un par un a une empreinte `O(1)` en taille de lot, mais il ne peut être consommé qu'une fois et rend certains diagnostics plus difficiles ; une liste de 10 millions d'entiers Python occupe plusieurs centaines de mégaoctets alors qu'un tableau `array('q')` ou NumPy occupe environ 80 Mo. Utilisez `tracemalloc` avant/après pour attribuer les allocations, et `cProfile`/`pstats` pour distinguer le temps passé dans votre fonction (`tottime`) du temps des appels qu'elle déclenche (`cumtime`).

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
