# Module 1 — Fondations et budget de latence

> **Objectifs**
>
> - Décomposer la latence d'un message en étapes mesurables et distinguer latence, débit, jitter et tail latency.
> - Comprendre l'effet des files d'attente, de la charge et des chemins chauds sur le p99/p999.
> - Construire un budget de latence par composant et savoir quelle mesure instrumenter.
> - Réaliser le TP 1 : calculer des percentiles et vérifier un budget de bout en bout.

**Durée** : 4 h · **Prérequis** : Linux, TCP/IP, notions de CPU et de statistiques · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

La **latence** est le temps entre un événement et son effet observable : réception d'un paquet de market data, envoi d'un ordre, accusé de réception. Le **débit** est le nombre d'événements par seconde. Le **jitter** est la variation de latence ; la **tail latency** décrit les percentiles élevés (p99, p999), souvent ceux qui font perdre une opportunité ou déclenchent un comportement anormal. Une moyenne basse peut cacher une queue catastrophique : un système à 100 µs en moyenne et 10 ms au p99 n'est pas un système à 100 µs pour un trader.

Le chemin d'un paquet traverse plusieurs domaines : le **média et le switch** (série, propagation, files de sortie, QoS), la **NIC** (réception, DMA, ring, coalescing), le **PCIe** (transfert vers la mémoire), le **kernel** (IRQ, NAPI, pile réseau, copies, socket, ordonnanceur), puis l'**application** (parsing, logique, sérialisation, envoi). Chaque étape a un coût nominal et une variance. La latence totale est la somme des temps de service **plus les temps d'attente** dans les files. C'est pourquoi un composant rapide mais saturé peut dominer le p99.

La **loi de Little** relie le nombre moyen d'éléments dans un système `L`, le débit `λ` et le temps moyen `W` : `L = λ × W`. Si une file contient 1 000 messages et que le débit est de 100 000 messages/s, le temps moyen d'attente est de 10 ms, même si le service ne prend que quelques microsecondes. La **théorie des files** montre que l'attente explose quand l'utilisation approche 100 % : à 90 % de charge, la queue est déjà plusieurs fois le temps de service. Pour la latence, il faut donc dimensionner avec de la marge et mesurer la **profondeur de file**, pas seulement le CPU.

La **mesure** doit être définie : quel timestamp, quelle horloge, quel point de capture, quel échantillon, quelle fenêtre. Un p99 calculé sur 100 messages n'a pas la même signification que sur 10 millions. Utilisez des histogrammes (HDR, Prometheus, eBPF) et conservez les unités. Séparez les mesures **matérielles** (NIC/PHC), **kernel** (socket, drops), **applicatives** et **externes** (réponse exchange). Comparez toujours une distribution avant/après sur la même charge et la même topologie.

## 1.1 Décomposer le chemin et poser un budget

Un budget de latence est un contrat par composant : par exemple 250 µs de NIC/PCIe, 400 µs de kernel/socket, 300 µs d'application, 120 µs de switch et 250 µs de marge pour un total de 1 320 µs. Le budget doit être **mesuré** et **versionné** ; il sert à arbitrer un achat, un kernel bypass ou une optimisation. Si le p99 dépasse le budget, identifiez le composant qui contribue à la queue avant de changer un réglage.

Sources fréquentes de latence et de jitter :

| Source | Symptôme | Première vérification |
|---|---|---|
| File de sortie switch | p99 corrélé au débit, drops | Compteurs QoS, pause frames, buffer |
| Coalescing NIC | latence ajoutée par paquets | `ethtool -c`, IRQ, ring |
| IRQ sur un mauvais cœur | jitter, CPU saturé | `/proc/interrupts`, affinity, `irqbalance` |
| NUMA distant | accès mémoire lents | `numactl`, `lstopo`, topologie |
| Copies kernel/user | CPU et cache pressure | `perf`, `strace`, `MSG_ZEROCOPY` |
| Buffer trop petit | retransmissions, pertes | `ss -ti`, `ethtool -S`, drops |
| Ordonnanceur | réveils tardifs | `isolcpus`, priorité, `SCHED_FIFO` |
| Horloge non synchronisée | mesures incohérentes | `chronyc tracking`, `pmc` |

## 1.2 Mesurer des percentiles sans se tromper

Un percentile est une **estimation** : selon la méthode (nearest-rank, interpolation linéaire), les valeurs diffèrent légèrement. Pour comparer des systèmes, fixez la méthode et la fenêtre. Pour une SLA, documentez le percentile, la fenêtre et le seuil. Pour un incident, regardez la distribution complète et les événements extrêmes, pas seulement la moyenne. Les histogrammes à buckets fixes sont agrégables ; les moyennes de percentiles ne le sont pas.

Le TP suivant utilise une méthode **nearest-rank** : pour `q` pour cent, on trie les valeurs et on prend l'indice `ceil(q/100 × n) - 1`. C'est simple, reproductible et suffisant pour un budget. En production, préférez un histogramme natif ou un outil qui conserve les buckets et permet d'agréger plusieurs instances.

## 1.3 TP 1 — Budget et percentiles

**Objectif** : calculer p50/p95/p99, comparer au budget et produire un verdict.

```python
from __future__ import annotations

import math


samples_us = [820, 790, 805, 810, 795, 1200, 800, 830, 900, 780, 810, 1000]
budget_us = 1500
budget_parts = {
    "nic_pcie": 250,
    "kernel": 400,
    "application": 300,
    "switch": 120,
    "marge": 430,
}


def percentile(values: list[int], q: float) -> int:
    if not values or not 0 < q <= 100:
        raise ValueError("valeurs ou quantile invalide")
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]


p50 = percentile(samples_us, 50)
p95 = percentile(samples_us, 95)
p99 = percentile(samples_us, 99)
reste = budget_us - p99
marge_pct = round(reste / budget_us * 100, 1)
print(f"n={len(samples_us)} p50={p50} p95={p95} p99={p99} max={max(samples_us)}")
print(f"budget_us={sum(budget_parts.values())} reste_us={reste} marge_pct={marge_pct}")
print(f"verdict={'OK' if p99 <= budget_us else 'DEPASSEMENT'}")
```

**Travail demandé** :

1. Pourquoi le p99 est-il plus utile qu'une moyenne pour un chemin de trading ? Donnez un exemple où la moyenne cache une queue.
2. Ajoutez un p999 et un compteur de dépassements du budget. Que se passe-t-il si l'échantillon est trop petit ?
3. Modifiez le script pour lire un CSV de mesures et calculer les percentiles par symbole ou par gateway. Quels contrôles de qualité ajoutez-vous ?
4. Le budget est respecté au p99 mais pas au p999. Que concluez-vous ? Quelles mesures complémentaires demandez-vous ?
5. Proposez un budget pour un flux de market data et un flux d'ordres. Pourquoi les budgets diffèrent-ils ?

**Résultat attendu** : `n=12 p50=810 p95=1200 p99=1200 max=1200`, `budget_us=1500 reste_us=300 marge_pct=20.0`, `verdict=OK`. Le budget est un outil de décision : il ne remplace pas la distribution complète.

### Dépannage

- **Percentiles instables** : échantillon trop petit ou fenêtre trop courte ; agrégez plusieurs instances et utilisez un histogramme.
- **Mesures incohérentes entre machines** : horloges non synchronisées ou timestamps pris à des endroits différents ; vérifiez PTP/NTP et le point de capture.
- **p99 bon mais plaintes utilisateurs** : regardez p999, le jitter, les drops et les événements de queue, pas seulement le serveur.

## 1.4 Quiz

1. Quelle différence entre latence, débit et jitter ?
2. Pourquoi la latence augmente-t-elle fortement quand l'utilisation approche 100 % ?
3. Que dit la loi de Little sur une file d'attente ?
4. Pourquoi une moyenne de percentiles n'est-elle pas un percentile ?
5. Quels éléments doivent accompagner un budget de latence pour être utile ?

> **À retenir**
> La latence est une **distribution** dominée par les files et les chemins chauds. Décomposez-la par composant, mesurez les queues et les percentiles, et utilisez un budget versionné pour arbitrer les optimisations.
