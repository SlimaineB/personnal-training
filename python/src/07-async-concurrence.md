# Module 7 — Async, I/O et concurrence

> **Objectifs**
>
> - Distinguer concurrence, parallélisme, charge I/O et charge CPU, et choisir le bon modèle d'exécution.
> - Écrire des coroutines `asyncio` correctes : tâches, timeouts, annulation, limites de concurrence et gestion des erreurs.
> - Savoir quand utiliser threads, processus ou exécuteurs, et éviter les appels bloquants dans la boucle d'événements.
> - Concevoir des retries, des timeouts et une backpressure adaptés à un service externe.
> - Réaliser l'atelier : téléchargements concurrents avec limite, timeout, retry et rapport exploitable.

**Durée** : 4 h 30 · **Prérequis** : modules 2, 6, notions de systèmes et de réseaux · **Atelier associé** : téléchargement concurrent avec limites et timeouts.

## 7.0 Comprendre les concepts

La **concurrence** consiste à avoir plusieurs opérations en cours dans la même période ; le **parallélisme** consiste à les exécuter simultanément sur plusieurs cœurs. Pour les charges **I/O-bound** (attente réseau, disque, base), la concurrence asynchrone ou les threads réduisent le temps total passé à attendre. Pour les charges **CPU-bound** (calcul, chiffrement, compression, parsing lourd), les threads Python ne parallélisent pas le code Python à cause du **GIL** (verrou global de l'interpréteur) ; il faut des processus ou des bibliothèques qui libèrent le GIL (NumPy, certaines opérations C). Depuis Python 3.13, un mode sans GIL expérimental existe, mais il ne change pas la règle de conception : mesurez et choisissez selon la charge.

`asyncio` utilise une **boucle d'événements** : une seule thread exécute des coroutines qui rendent la main à chaque `await` sur une opération non bloquante. Une coroutine qui appelle `time.sleep(5)`, `requests.get()` ou un calcul long **bloque toute la boucle** et empêche les autres tâches d'avancer. C'est l'erreur la plus fréquente : mélanger du code bloquant avec `async`. Pour les bibliothèques réseau, utilisez des clients asynchrones (`httpx.AsyncClient`, `aiohttp`) ; pour une opération bloquante ponctuelle, exécutez-la dans un thread (`asyncio.to_thread`) ou un exécuteur.

Le **backpressure** consiste à limiter la quantité de travail en cours pour ne pas saturer la mémoire, les connexions ou le service distant. Un `asyncio.Semaphore` limite la concurrence ; une file bornée (`asyncio.Queue(maxsize=...)`) limite le tampon producteur/consommateur ; un lot (`batch`) limite le nombre d'éléments traités ensemble. Sans limite, `asyncio.gather` sur 100 000 tâches peut ouvrir trop de connexions, déclencher des erreurs de rate limit et consommer beaucoup de mémoire. Les timeouts et l'annulation sont aussi des mécanismes de protection : une opération distante doit avoir une durée maximale, et une annulation doit laisser les ressources dans un état propre (`async with`, `try/finally`).

## 7.1 asyncio : coroutines, tâches et annulation

```python
import asyncio


async def fetch(order_id: str, delay: float) -> str:
    await asyncio.sleep(delay)
    return f"ok:{order_id}"


async def bounded(ids: list[str], limit: int) -> list[str]:
    semaphore = asyncio.Semaphore(limit)

    async def one(order_id: str) -> str:
        async with semaphore:
            try:
                return await asyncio.wait_for(fetch(order_id, 0.01), timeout=0.05)
            except asyncio.TimeoutError:
                return f"timeout:{order_id}"

    return list(await asyncio.gather(*(one(order_id) for order_id in ids)))


print(asyncio.run(bounded(["o1", "o2", "o3"], limit=2)))
```

`async def` définit une coroutine ; elle ne s'exécute que lorsqu'elle est `await`ée ou planifiée comme tâche. `asyncio.create_task(coro)` planifie l'exécution concurrente et retourne un `Task` ; il faut le conserver et l'attendre, sinon une exception peut être perdue et la tâche peut être ramassée par le GC. `asyncio.gather` attend plusieurs awaitables et peut propager la première exception ou retourner les exceptions avec `return_exceptions=True` ; `asyncio.as_completed` permet de traiter les résultats au fur et à mesure.

`asyncio.wait_for(awaitable, timeout)` annule l'opération si elle dépasse le délai et lève `asyncio.TimeoutError` (dans les versions récentes, `TimeoutError` intégré). Depuis Python 3.11, `async with asyncio.timeout(delay):` est plus lisible mais n'est pas disponible en 3.10 ; le cours utilise `wait_for` pour rester compatible. L'**annulation** est coopérative : une tâche annulée reçoit `asyncio.CancelledError` à son prochain `await` ; elle doit nettoyer dans un `finally` et ne doit pas avaler l'annulation. Un `except Exception` n'attrape pas `CancelledError` (qui hérite de `BaseException`), ce qui est volontaire ; ne faites pas `except BaseException: pass`.

Pour lancer du code bloquant sans bloquer la boucle :

```python
import asyncio
import time


def calcul_lent() -> int:
    time.sleep(0.05)
    return 42


async def main() -> None:
    result = await asyncio.to_thread(calcul_lent)
    print(result)


asyncio.run(main())
```

Pour un volume de calcul CPU pur, préférez `concurrent.futures.ProcessPoolExecutor` ou une bibliothèque vectorisée ; `to_thread` reste limité par le GIL. Pour des opérations de disque ou des appels réseau synchrones dans une application async, `to_thread` est souvent un bon compromis. Attention aux limites du pool de threads par défaut et à la taille des données échangées.

### 7.1.1 La boucle d'événements : coroutine, tâche et point de suspension

Une coroutine (`async def`) est un objet inerte tant qu'elle n'est pas attendue ou planifiée : l'appeler ne fait rien, elle ne démarre qu'au premier `await` ou lorsqu'un `Task` la prend en charge. La boucle d'événements maintient une file de tâches prêtes et un sélecteur d'I/O (epoll, kqueue, IOCP selon l'OS) avec des échéances ; quand une coroutine fait `await` sur un `sleep`, une socket ou une file, elle rend la main à la boucle qui exécute une autre tâche prête ou attend le prochain événement. C'est pourquoi la concurrence asynchrone ne réduit pas le temps CPU : elle recouvre les temps d'attente. Une coroutine qui ne contient aucun `await` réel (boucle de calcul, parsing lourd, appel synchrone) s'exécute jusqu'au bout et bloque toutes les autres ; `await asyncio.sleep(0)` force seulement un point de cession, il ne rend pas le calcul non bloquant.

Le script ci-dessous compare trois attentes séquentielles et trois attentes lancées avec `gather` : le temps passe d'environ 60 ms à environ 20 ms, soit un facteur proche de 3, parce que les trois `sleep` se recouvrent. La mesure exacte varie avec la machine et la charge, mais le rapport illustre le mécanisme ; ne mettez pas de seuil absolu dans un test, testez plutôt qu'un ensemble de tâches s'exécute dans un temps borné et que les résultats sont complets.

```python
import asyncio
import time


async def pause(label: str) -> str:
    await asyncio.sleep(0.02)
    return label


async def main() -> None:
    start = time.perf_counter()
    sequential = [await pause("a"), await pause("b"), await pause("c")]
    seq_ms = (time.perf_counter() - start) * 1000
    start = time.perf_counter()
    concurrent = await asyncio.gather(pause("a"), pause("b"), pause("c"))
    par_ms = (time.perf_counter() - start) * 1000
    print(f"resultats_identiques={sequential == concurrent}")
    print(f"sequentiel_plus_lent={seq_ms > par_ms}")
    print(f"ratio={seq_ms / par_ms:.1f}")


asyncio.run(main())
```

`gather` crée des tâches pour tous les awaitables fournis de façon avide : il faut donc le borner avec un sémaphore ou une file quand le nombre d'éléments est grand. Si une tâche lève une exception et que `return_exceptions` vaut `False`, `gather` la propage au premier échec mais les autres tâches continuent de tourner jusqu'à leur propre fin ou annulation ; conservez les références aux tâches et annulez-les explicitement dans un `finally` si vous quittez avant la fin. `asyncio.wait` et `as_completed` servent quand vous voulez traiter les résultats à mesure ou appliquer une condition d'arrêt ; `TaskGroup` (Python 3.11+) simplifie l'annulation structurée, mais le cours reste compatible 3.10 avec `gather` et des `try/finally` explicites. Un `Task` dont la référence est perdue peut être ramassé par le GC en cours d'exécution et son exception n'est alors jamais consommée : gardez les tâches dans une liste ou un ensemble jusqu'à leur `await`.

### 7.1.2 Annulation coopérative, exceptions et nettoyage des ressources

L'annulation asynchrone est **coopérative** : `task.cancel()` ne tue pas la coroutine, elle demande l'injection d'une `asyncio.CancelledError` au prochain point de suspension (`await`). Une coroutine qui ne fait aucun `await` pendant une longue boucle ne sera pas interrompue ; c'est au code de céder régulièrement la main ou de vérifier une condition d'arrêt. Depuis Python 3.8, `CancelledError` hérite de `BaseException` et non de `Exception` : un `except Exception` ne l'attrape pas, ce qui protège l'annulation des gestionnaires d'erreurs trop larges, mais un `except BaseException: pass` la casse. Si vous interceptez `CancelledError` pour libérer une ressource, **relancez-la** après le nettoyage, sinon la tâche semble réussir et `gather`/le superviseur croient l'opération terminée. `asyncio.wait_for(coro, timeout)` annule la coroutine interne et attend qu'elle se termine ; si elle ignore l'annulation, `wait_for` peut attendre plus longtemps que prévu. Pour une opération qui ne doit pas être interrompue (écriture atomique, libération), `asyncio.shield` protège l'awaitable mais laisse l'appelant recevoir l'annulation : encore faut-il suivre la tâche protégée.

`asyncio.gather` avec `return_exceptions=False` propage la première exception sans annuler automatiquement les autres tâches ; avec `return_exceptions=True`, il renvoie les exceptions comme résultats, ce qui est pratique pour un rapport par lot mais exige de les inspecter. Un `gather` sans limite matérialise toutes les tâches à la fois ; préférez un sémaphore pour limiter les connexions et un traitement incrémental via `as_completed` si la mémoire ou la pression sur le service compte.

```python
import asyncio


async def worker(events: list[str]) -> str:
    try:
        await asyncio.sleep(10)
        return "termine"
    except asyncio.CancelledError:
        events.append("annulation_recue")
        raise
    finally:
        events.append("nettoyage")


async def run_cancel() -> None:
    events: list[str] = []
    task = asyncio.create_task(worker(events))
    await asyncio.sleep(0.01)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        events.append("annulation_confirmee")
    print(f"sequence={events}")


async def run_gather() -> None:
    async def fail() -> str:
        await asyncio.sleep(0.01)
        raise ValueError("boom")

    async def slow() -> str:
        await asyncio.sleep(0.03)
        return "lente_ok"

    results = await asyncio.gather(fail(), slow(), return_exceptions=True)
    labels = [type(item).__name__ if isinstance(item, BaseException) else item for item in results]
    print(f"resultats_gather={labels}")


asyncio.run(run_cancel())
asyncio.run(run_gather())
```

La séquence observée est `["annulation_recue", "nettoyage", "annulation_confirmee"]` : le `finally` s'exécute avant que `await task` ne relance l'annulation. Le second cas montre que `slow` va au bout même si `fail` lève : dans un traitement où une erreur doit arrêter le lot, conservez les tâches et annulez-les explicitement dans un `finally`, ou utilisez `TaskGroup` (Python 3.11+) qui annule les sœurs et regroupe les erreurs dans un `ExceptionGroup`.

## 7.2 Threads, processus, timeouts et retries

`concurrent.futures.ThreadPoolExecutor` et `ProcessPoolExecutor` partagent une API simple (`submit`, `map`, `as_completed`). Les threads partagent la mémoire : protégez les structures mutées avec `threading.Lock`, ou mieux, évitez l'état partagé et faites communiquer les threads par files (`queue.Queue`). Les processus ne partagent pas la mémoire : les arguments et résultats sont sérialisés (pickle), ce qui a un coût et interdit les objets non sérialisables (connexions, lambdas). Les fonctions exécutées dans un processus doivent être importables au niveau module, surtout avec la méthode de démarrage `spawn` (macOS/Windows).

Un **timeout** doit exister à chaque frontière réseau et ne doit pas être confondu avec un timeout de connexion : définissez un timeout de connexion, de lecture et global si le client le permet. Un **retry** ne s'applique qu'aux erreurs **transitoires** (timeout, 429, 502/503, coupure réseau) et jamais aux erreurs de validation ou d'authentification. Utilisez un nombre limité de tentatives, un backoff exponentiel avec **jitter** aléatoire pour éviter que tous les clients retentent au même instant, et respectez l'en-tête `Retry-After` quand il existe. Rendez les opérations **idempotentes** ou utilisez une clé d'idempotence, sinon un retry peut créer deux commandes ou deux paiements.

### 7.2.1 Dimensionner les retries : amplification, deadline et budget

Un retry n'est pas gratuit : chaque tentative consomme une connexion, du CPU côté serveur et un slot de concurrence. Modélisons un service qui reçoit un débit `λ = 100` requêtes/s avec un taux d'échec transitoire `p = 0,2` et au plus `N = 3` retries par requête. Le débit total tenté devient `λ × (1 + p + p² + p³) = 100 × (1 + 0,2 + 0,04 + 0,008) = 124,8` requêtes/s, soit +24,8 %. Si `p` monte à 0,5 et `N` à 5, le facteur dépasse 1,9 et un service déjà dégradé reçoit presque le double du trafic ; avec `p` proche de 1, les retries ne font qu'ajouter de la charge tant que la panne dure. D'où les garde-fous : un budget de retries (par exemple 10 % du débit normal), un backoff exponentiel plafonné, du jitter aléatoire pour désynchroniser les clients, et un circuit breaker qui cesse de retenter quand le taux d'échec dépasse un seuil pendant une fenêtre.

Le script suivant calcule cette amplification pour trois et cinq tentatives ; les valeurs sont exactes pour le modèle simplifié et servent à discuter un dimensionnement, pas à prédire un système réel. Le calcul du budget d'erreur et le choix des codes retentables relèvent de la même logique : on retente une coupure réseau ou un `503`, jamais un `400`, un `401` ou une erreur de validation, et on ne retente une opération non idempotente que si une clé d'idempotence est acceptée en aval.

```python
def retry_load(rate: float, error_rate: float, retries: int) -> dict[str, float]:
    extra = sum(rate * (error_rate ** n) for n in range(1, retries + 1))
    attempts = rate + extra
    return {
        "tentatives_par_seconde": round(attempts, 2),
        "surcharge_pct": round((attempts / rate - 1) * 100, 2),
    }


print(retry_load(100, 0.2, 3))
print(retry_load(100, 0.2, 5))
```

Le **deadline** est la notion complémentaire du timeout : au lieu de redonner un délai complet à chaque tentative, propagez l'échéance absolue (ou le temps restant) dans les appels imbriqués. Si une requête HTTP doit répondre en 2 s et qu'une tentative a déjà pris 1,8 s, le retry suivant ne doit pas recevoir 2 s de plus ; sinon la latence de bout en bout dérive et les ressources restent occupées longtemps après que le client a abandonné. En `asyncio`, on calcule `deadline = loop.time() + budget` puis on passe à chaque tentative `timeout=max(0, deadline - loop.time())` ; en pratique, contrôlez aussi le timeout de connexion et de lecture du client. Un timeout trop court déclenche des retries inutiles sur des requêtes lentes mais valides ; mesurez la distribution de latence (p50, p95, p99) avant de fixer une valeur.

Pour un service distant, limitez la concurrence (`Semaphore`), appliquez un débit maximal (rate limiter) et mesurez : latence p50/p95/p99, taux d'erreur, nombre de retries, taille des files. Un retry qui transforme une panne en tempête de requêtes est pire que l'échec rapide. Le **circuit breaker** (ouvrir le circuit après N échecs, attendre, tester à nouveau) et le **bulkhead** (isoler les pools de ressources) sont des patrons utiles pour les systèmes critiques ; pour un petit script, des timeouts, des limites et des retries bornés suffisent souvent.

### 7.2.2 Dimensionner la concurrence et les pools : Little, GIL et files bornées

La **loi de Little** relie le débit, la latence et le nombre d'opérations en vol : `concurrence = débit × latence`. Si un service doit traiter 500 requêtes/s avec une latence moyenne de 200 ms, il faut en moyenne 100 opérations simultanées ; avec une traite p99 à 1 s, le régime de pointe en demande 500. Un sémaphore trop petit plafonne le débit à `limite / latence` (20 req/s pour 100 et 5 s) et fait grossir la file d'attente ; un sémaphore trop grand sature les connexions, les threads du serveur et la mémoire. Fixez la limite à partir de la latence cible et de la capacité aval, ajoutez un timeout global et mesurez la latence **vue par l'utilisateur**, qui inclut l'attente dans la file. Une file bornée (`Queue(maxsize=...)`) transforme une surcharge silencieuse en attente bornée puis en refus rapide ou en backpressure ; sans borne, le producteur remplit la mémoire jusqu'à l'`OutOfMemory`.

Côté threads, le GIL n'est libéré que pendant certains appels bloquants (I/O, `time.sleep`, parties C) et tous les ~5 ms par le commutateur de threads (`sys.getswitchinterval()`). Pour du calcul Python pur, ajouter des threads ajoute surtout du coût de changement de contexte ; un pool par défaut de `ThreadPoolExecutor` vaut `min(32, cpu_count + 4)`, adapté aux I/O, mais pas un nombre magique pour le CPU. Chaque thread consomme une pile (souvent 8 Mo d'espace d'adressage virtuel sur Linux, même si peu est résident) ; 1 000 threads réservent plusieurs gigaoctets d'espace virtuel et compliquent le débogage. Pour du CPU parallèle, utilisez des processus (ou des bibliothèques natives qui libèrent le GIL comme NumPy), en tenant compte du coût de sérialisation des arguments et du démarrage, et limitez le nombre de processus au nombre de cœurs disponibles.

```python
import os
from concurrent.futures import ThreadPoolExecutor


def required_concurrency(rate_per_s: float, latency_s: float) -> float:
    return rate_per_s * latency_s


def pool_capacity(workers: int, service_s: float) -> float:
    return workers / service_s


print(f"moyenne={required_concurrency(500, 0.2):.0f} pointe={required_concurrency(500, 1.0):.0f}")
print(f"capacite_20_workers={pool_capacity(20, 0.5):.0f} req/s")
print(f"cpu={os.cpu_count()} threads_defaut={min(32, (os.cpu_count() or 1) + 4)}")

with ThreadPoolExecutor(max_workers=4) as pool:
    results = list(pool.map(lambda n: n * n, range(8)))
print(f"pool_resultats={results}")
```

Enfin, les processus utilisent `pickle` pour transporter fonctions, arguments et résultats : une closure, une connexion ouverte ou un gros DataFrame ne se sérialisent pas ou coûtent cher. Le processus parent doit aussi protéger le point d'entrée `if __name__ == "__main__":` avec les méthodes de démarrage `spawn` ou `forkserver`, et éviter de mélanger `fork` avec des threads ou une boucle asyncio déjà démarrée. Mesurez le temps de transfert avant de découper un calcul en processus : pour un petit calcul, le coût de sérialisation dépasse le gain.

## 7.3 Atelier — Téléchargements concurrents bornés

**Objectif** : simuler des appels réseau avec `asyncio`, limiter la concurrence, appliquer un timeout, réessayer une erreur transitoire et produire un rapport déterministe.

```python
from __future__ import annotations

import asyncio
from collections import Counter


attempts: Counter[str] = Counter()


async def fetch(order_id: str) -> str:
    attempts[order_id] += 1
    if order_id == "o2" and attempts[order_id] == 1:
        raise ConnectionError("erreur transitoire simulee")
    if order_id == "o3":
        await asyncio.sleep(0.2)
    else:
        await asyncio.sleep(0.005)
    return f"ok:{order_id}"


async def fetch_with_retry(order_id: str, semaphore: asyncio.Semaphore) -> tuple[str | None, str | None]:
    async with semaphore:
        for attempt in range(1, 4):
            try:
                result = await asyncio.wait_for(fetch(order_id), timeout=0.05)
                return result, None
            except asyncio.TimeoutError:
                return None, "timeout"
            except ConnectionError:
                if attempt == 3:
                    return None, "echec"
                await asyncio.sleep(0.001)
    return None, "echec"


async def main() -> None:
    semaphore = asyncio.Semaphore(2)
    results = await asyncio.gather(
        *(fetch_with_retry(order_id, semaphore) for order_id in ["o1", "o2", "o3", "o4"])
    )
    successes = sorted(result for result, error in results if error is None and result)
    failures = sorted(
        f"{order_id}:{error}"
        for order_id, (result, error) in zip(["o1", "o2", "o3", "o4"], results)
        if error is not None
    )
    print(f"ok={successes}")
    print(f"echecs={failures}")
    print(f"tentatives_o2={attempts['o2']}")
    print(f"total_tentatives={sum(attempts.values())}")


asyncio.run(main())
```

**Travail demandé** :

1. Pourquoi `o3` échoue-t-il en timeout sans être retenté ? Dans quel cas un timeout doit-il être retenté ?
2. Ajoutez un backoff exponentiel avec jitter entre les tentatives de `o2`. Comment testez-vous le déterminisme sans rendre le test fragile ?
3. Remplacez le `Semaphore(2)` par une file bornée producteur/consommateur. Quelle est la différence de comportement quand la source est plus rapide que le consommateur ?
4. Mesurez le temps total avec une limite de 1, 2 et 4. Pourquoi le gain n'est-il pas toujours linéaire ?
5. Que se passe-t-il si `fetch` appelle `time.sleep(0.05)` au lieu de `await asyncio.sleep(0.05)` ? Corrigez avec `to_thread`.

**Résultat attendu** : `ok=['ok:o1', 'ok:o2', 'ok:o4']`, `echecs=['o3:timeout']`, `tentatives_o2=2`, `total_tentatives=5`. Le temps total est d'environ 0,05 s (le timeout de `o3`) et non la somme des durées ; `o2` est retenté une fois après son erreur transitoire.

### Dépannage

- **La boucle est bloquée** : un appel synchrone (`time.sleep`, `requests`, lecture lourde) a été fait sans `await` ; utilisez une bibliothèque async ou `to_thread`.
- **`RuntimeError: asyncio.run() cannot be called from a running event loop`** : vous appelez `asyncio.run` dans une coroutine ou un notebook ; utilisez `await` directement dans la coroutine.
- **Une tâche ne s'exécute jamais** : une coroutine créée sans `create_task` ou sans `await` n'est pas planifiée.
- **Le programme ne se termine pas** : une tâche ou un exécuteur n'a pas été attendu/arrêté ; annulez les tâches et fermez les clients dans un `finally`.

## 7.4 Quiz

1. Quelle différence entre concurrence et parallélisme ?
2. Pourquoi `time.sleep` est-il interdit dans une coroutine asyncio ?
3. Quand utiliser threads, processus, et `asyncio` ?
4. Quelles erreurs faut-il retenter, et lesquelles ne faut-il jamais retenter ?
5. À quoi sert la backpressure, et comment l'implémenter avec asyncio ?

> **À retenir**
> Choisissez le modèle d'exécution selon la charge : `asyncio` pour les I/O non bloquantes, threads pour les I/O bloquantes, processus pour le CPU. Bornez toujours la concurrence, mettez des timeouts à chaque frontière, retentez uniquement le transitoire et laissez l'annulation nettoyer les ressources.
