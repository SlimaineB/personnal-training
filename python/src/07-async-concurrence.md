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

## 7.2 Threads, processus, timeouts et retries

`concurrent.futures.ThreadPoolExecutor` et `ProcessPoolExecutor` partagent une API simple (`submit`, `map`, `as_completed`). Les threads partagent la mémoire : protégez les structures mutées avec `threading.Lock`, ou mieux, évitez l'état partagé et faites communiquer les threads par files (`queue.Queue`). Les processus ne partagent pas la mémoire : les arguments et résultats sont sérialisés (pickle), ce qui a un coût et interdit les objets non sérialisables (connexions, lambdas). Les fonctions exécutées dans un processus doivent être importables au niveau module, surtout avec la méthode de démarrage `spawn` (macOS/Windows).

Un **timeout** doit exister à chaque frontière réseau et ne doit pas être confondu avec un timeout de connexion : définissez un timeout de connexion, de lecture et global si le client le permet. Un **retry** ne s'applique qu'aux erreurs **transitoires** (timeout, 429, 502/503, coupure réseau) et jamais aux erreurs de validation ou d'authentification. Utilisez un nombre limité de tentatives, un backoff exponentiel avec **jitter** aléatoire pour éviter que tous les clients retentent au même instant, et respectez l'en-tête `Retry-After` quand il existe. Rendez les opérations **idempotentes** ou utilisez une clé d'idempotence, sinon un retry peut créer deux commandes ou deux paiements.

Pour un service distant, limitez la concurrence (`Semaphore`), appliquez un débit maximal (rate limiter) et mesurez : latence p50/p95/p99, taux d'erreur, nombre de retries, taille des files. Un retry qui transforme une panne en tempête de requêtes est pire que l'échec rapide. Le **circuit breaker** (ouvrir le circuit après N échecs, attendre, tester à nouveau) et le **bulkhead** (isoler les pools de ressources) sont des patrons utiles pour les systèmes critiques ; pour un petit script, des timeouts, des limites et des retries bornés suffisent souvent.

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
