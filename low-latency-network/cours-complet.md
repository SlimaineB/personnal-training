# Avant-propos — mode d'emploi

Ce cours s'adresse aux ingénieurs systèmes, SRE/DevOps, platform engineers et développeurs d'un hedge fund ou d'une société de trading à haute fréquence qui veulent comprendre et maîtriser le **chemin réseau de bout en bout**. Il part du kernel Linux et des cartes réseau, puis descend vers le polling, le kernel bypass, l'horodatage et la conception d'une infrastructure à faible latence. L'objectif n'est pas de collectionner des options `sysctl`, mais de savoir **où naît la latence**, comment la mesurer, quel compromis coûteux est justifié et comment exploiter le système sans perdre l'observabilité ni la sécurité.

Le fil rouge est une plateforme de trading colocalisée : flux de market data multicast, passerelle d'ordres, NIC multi-queues, CPU isolés, horodatage matériel et supervision. Chaque module ajoute une couche : budget de latence, configuration NIC/IRQ, tuning TCP/UDP, kernel bypass, PTP, capture et diagnostic, architecture, sécurité, capacité et runbook. Les exemples sont exécutables avec Python 3.10 ; les commandes `ethtool`, `tc`, `perf`, `tcpdump`, `ptp4l` et `dpdk` sont présentées dans des blocs non exécutés et doivent être testées dans un laboratoire dédié.

> **Avertissement**
> Les manipulations réseau, les changements de pilote, le kernel bypass, le VFIO et les optimisations bas niveau peuvent couper l'accès au serveur ou exposer des paquets à des composants non fiables. Travaillez sur une machine de laboratoire, avec accès console, sauvegarde de configuration et fenêtre de rollback. Ne désactivez jamais les mécanismes de sécurité d'un poste de production sans analyse de risque.

**Durée** : environ 40 heures, TP inclus, plus 2 heures d'examen blanc. **Niveau** : intermédiaire à avancé. **Prérequis** : Linux, TCP/IP, ligne de commande, notions de CPU/caches et de programmation Python.

## Parcours et travaux pratiques

| Module | Contenu | TP / atelier |
|---|---|---|
| **1 — Fondations et budget de latence** | Latence, débit, jitter, queues, tail latency, mesure, décomposition du chemin | TP 1 : budget et percentiles |
| **2 — NIC, PCIe, DMA, queues et IRQ** | Rings, RSS, RPS/RFS/XPS, affinity, NUMA, IOMMU, coalescing, NAPI, busy poll | TP 2 : audit RSS/IRQ |
| **3 — TCP/UDP et tuning socket** | `TCP_NODELAY`, buffers, BDP, `SO_BUSY_POLL`, timestamping, pacing, zerocopy, GRO/GSO | TP 3 : dimensionnement BDP |
| **4 — Kernel bypass et frameworks** | DPDK, AF_XDP, RDMA/RoCE, Onload, io_uring, eBPF/XDP, VFIO, hugepages | TP 4 : capacité poll-mode |
| **5 — Horodatage et PTP** | TSC, PHC, hardware timestamping, PTP/NTP, drift, leap seconds, smearing | TP 5 : offsets et dérive |
| **6 — Capture et diagnostic** | tcpdump, tshark, AF_PACKET, eBPF, perf, ftrace, drops, RTT, histogrammes | Atelier : analyse de traces |
| **7 — Architecture du chemin critique** | Topologie, queues, CPU pinning, NUMA, redondance, multicast, colocation, switch | Atelier : conception |
| **8 — Sécurité et isolation** | IOMMU/VFIO, capabilities, eBPF, segmentation, DDoS, firmware, fail-open/closed | Atelier : menace et durcissement |
| **9 — Capacité et benchmarks** | pps, bande passante, PCIe, mémoire, tail latency, charge reproductible, capacity model | TP 6 : capacité réseau |
| **10 — Projet réel et runbook** | Migration, validation, observabilité, incident, rollback, revue | Atelier final |

Les corrigés des TP, ateliers et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie (C) et un aide-mémoire de commandes et de code (D).

## Les principes directeurs

1. **La latence se mesure de bout en bout.** Une optimisation locale peut déplacer le goulot sans améliorer le p99 ; mesurez au point d'entrée et au point de sortie, avec la même horloge ou une horloge synchronisée.
2. **Le kernel n'est pas l'ennemi : c'est un coût à comprendre.** Copies, interruptions, ordonnancement et verrous ont un prix ; le kernel bypass a lui aussi un prix en complexité, sécurité et observabilité.
3. **Une queue, un cœur, une NUMA.** Le placement des IRQ, des threads et de la mémoire détermine souvent plus que le réglage d'un buffer.
4. **Le débit n'est pas la latence.** Un lien sature en débit peut avoir une latence correcte ; un lien peu chargé peut avoir une queue et un jitter catastrophiques.
5. **Mesurez la queue, pas seulement le service.** Le temps d'attente dans les buffers, les drops et les retransmissions racontent ce que la moyenne cache.
6. **Le kernel bypass est un choix d'architecture.** Il isole des cœurs, complique la supervision et la sécurité, et doit être justifié par un budget de latence.
7. **Le temps est une donnée de sécurité et de conformité.** Une horloge fausse fausse les mesures, les audits et les décisions de trading.
8. **La redondance se teste.** Deux liens, deux NIC et deux chemins ne valent que si le basculement est mesuré et documenté.
9. **La sécurité reste une propriété du système.** Le polling et le VFIO ne doivent pas contourner l'isolation, les permissions ou la traçabilité.
10. **Un runbook vaut mieux qu'un héros.** Documentez les diagnostics, les seuils, le rollback et les contacts avant l'incident.

À la fin du cours, vous devez être capable de décomposer une latence réseau, dimensionner des queues et des buffers, choisir un modèle kernel/bypass, vérifier une synchronisation PTP, concevoir un chemin critique redondé et sécurisé, et préparer un runbook de production.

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

# Module 2 — NIC, PCIe, DMA, queues et interruptions

> **Objectifs**
>
> - Comprendre le trajet d'un paquet de la NIC à l'application et le rôle des rings, DMA et interruptions.
> - Configurer RSS, RPS/RFS/XPS, l'affinité des IRQ et le placement NUMA sans créer de goulot.
> - Diagnostiquer les drops, le coalescing excessif et le jitter lié aux interruptions.
> - Réaliser le TP 2 : auditer la répartition des queues et des IRQ et proposer une correction.

**Durée** : 4 h · **Prérequis** : module 1, Linux, notions de CPU/caches · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

Une carte réseau moderne est un système à part : PHY/MAC, moteur DMA, rings de descripteurs, filtres, moteur RSS, horodatage matériel et files de réception/transmission. Le paquet arrive dans un **ring** (buffer circulaire) ; la NIC écrit les données en mémoire par **DMA** sans passer par le CPU, puis signale un événement. Le kernel récupère les descripteurs, construit les `sk_buff`, traverse la pile réseau et dépose les données dans le socket. Chaque copie, chaque interruption et chaque réveil de thread ajoute de la latence et de la variance.

**RSS** (*Receive Side Scaling*) calcule un hash sur les en-têtes et distribue les flux vers plusieurs queues matérielles. Chaque queue peut être associée à une IRQ et à un cœur. **RPS** fait le même travail en software pour les NIC qui n'ont pas assez de queues ; **RFS** ajoute la localité applicative ; **XPS** choisit le cœur d'émission. Un mauvais mapping envoie tout le trafic sur un cœur, crée des accès NUMA distants ou fait traiter une IRQ sur un cœur occupé par l'application. Le résultat est un p99 dégradé et un CPU à 100 % sur un seul cœur.

Le **coalescing** regroupe plusieurs paquets avant d'interrompre le CPU : il améliore le débit et réduit les interruptions, mais ajoute de la latence. Pour un flux de trading, on le réduit ou on le désactive sur les queues critiques, au prix d'un CPU plus sollicité. Le **busy polling** (`SO_BUSY_POLL`, polling mode driver) fait tourner un thread ou le kernel pour vérifier les descripteurs sans attendre une interruption ; il réduit la latence au prix d'un cœur dédié et d'une consommation énergétique plus élevée. Le **NAPI** alterne interruption et polling pour éviter une tempête d'IRQ ; ses paramètres (`net.core.netdev_budget`, `netdev_budget_usecs`) influencent la queue.

**NUMA** : la NIC est attachée à un nœud PCIe ; la mémoire, les queues et les threads doivent être sur le même nœud pour éviter les accès distants. Vérifiez `lstopo`, `numactl -H`, `cat /sys/class/net/<if>/device/numa_node`. **IOMMU** protège la DMA et permet le VFIO, mais ajoute parfois de la latence ; mesurez avant de le désactiver, et ne le faites jamais sans analyse de sécurité.

## 2.1 Rings, drops et diagnostic

Un ring trop petit provoque des **drops** au niveau NIC ou kernel (`rx_missed_errors`, `rx_no_buffer_count`, `rx_dropped`, `tx_dropped`). Un ring trop grand augmente la latence de queue et la mémoire. Dimensionnez selon le débit en rafale et le temps de traitement, puis surveillez les compteurs. `ethtool -S <if>` expose les compteurs du pilote ; `ip -s link` et `ss -ti` complètent la vision. Un drop peut être silencieux pour l'application : un flux de market data qui saute un numéro de séquence est déjà un incident.

Commandes de diagnostic (à adapter au pilote et au laboratoire) :

```bash
ethtool -i eth0
ethtool -g eth0
ethtool -c eth0
ethtool -l eth0
ethtool -S eth0 | grep -Ei 'drop|miss|error|pause|fifo'
cat /proc/interrupts | grep -E 'eth0|mlx|ixgbe|ice'
ls /sys/class/net/eth0/queues/
cat /sys/class/net/eth0/device/numa_node
numactl -H
```

Un **IRQ imbalance** se voit dans `/proc/interrupts` : une queue reçoit beaucoup plus que les autres, ou toutes les IRQ tombent sur le CPU 0. Vérifiez que `irqbalance` ne déplace pas les IRQ critiques, ou fixez l'affinité manuellement. Pour les flux critiques, isolez les cœurs (`isolcpus`, `nohz_full`, `rcu_nocbs`) et dédiez un cœur au polling. Ne mélangez pas sur le même cœur l'IRQ, le thread applicatif et les tâches système.

## 2.2 TP 2 — Audit RSS, IRQ et équilibrage

**Objectif** : à partir d'un relevé synthétique, calculer la charge par CPU, détecter un déséquilibre et proposer une nouvelle affinité.

```python
from __future__ import annotations

from collections import Counter


queues = {
    "eth0-TxRx-0": {"cpu": 0, "packets": 1_200_000},
    "eth0-TxRx-1": {"cpu": 0, "packets": 1_150_000},
    "eth0-TxRx-2": {"cpu": 2, "packets": 120_000},
    "eth0-TxRx-3": {"cpu": 3, "packets": 110_000},
}
cpu_count = 8
by_cpu: Counter[int] = Counter()
for queue in queues.values():
    by_cpu[queue["cpu"]] += queue["packets"]

total = sum(by_cpu.values())
max_cpu, max_packets = by_cpu.most_common(1)[0]
used = [cpu for cpu, packets in by_cpu.items() if packets > 0]
min_packets = min(by_cpu[cpu] for cpu in used)
imbalance_pct = round((max_packets - min_packets) / max_packets * 100, 1)
target = round(total / cpu_count)
rebalance = {
    name: {"from": data["cpu"], "to": i % cpu_count}
    for i, (name, data) in enumerate(sorted(queues.items()))
}
print(f"total_paquets={total} cpus_utilises={len(used)}/{cpu_count}")
print(f"par_cpu={dict(sorted(by_cpu.items()))}")
print(f"cpu_chaud={max_cpu} desequilibre_pct={imbalance_pct}")
print(f"cible_par_cpu={target}")
print(f"affinite_proposee={ {name: v['to'] for name, v in rebalance.items()} }")
```

**Travail demandé** :

1. Pourquoi les queues 0 et 1 sur le même CPU créent-elles un déséquilibre même si la NIC a quatre queues ? Quel rôle joue RSS ?
2. Modifiez le script pour lire un fichier `/proc/interrupts` réel et calculer la répartition par IRQ. Quelles précautions de parsing ?
3. Proposez une politique d'affinité pour 8 cœurs : quels cœurs pour les IRQ, le polling, l'application et les tâches système ? Justifiez.
4. Le ring reçoit des drops en rafale mais le CPU est à 40 %. Quelles causes possibles et quelles mesures ?
5. Pourquoi le coalescing peut-il améliorer le débit et dégrader le p99 ? Comment le vérifier ?

**Résultat attendu** : `total_paquets=2580000 cpus_utilises=3/8`, `par_cpu={0: 2350000, 2: 120000, 3: 110000}`, `cpu_chaud=0 desequilibre_pct=95.3`, `cible_par_cpu=322500`, puis une proposition d'affinité répartie. Le script est un outil d'audit ; la configuration réelle doit être testée avec un rollback.

### Dépannage

- **Toutes les IRQ sur le CPU 0** : vérifiez `irqbalance`, l'affinité manuelle et la politique de la NIC.
- **Drops NIC sans CPU saturé** : ring trop petit, rafale, pause frames, ou coalescing/NAPI mal réglé.
- **Latence qui augmente avec le nombre de queues** : accès NUMA distants ou contention sur les locks ; vérifiez le placement mémoire et les cœurs.

## 2.3 Quiz

1. Quel est le rôle de RSS, et en quoi diffère-t-il de RPS/RFS ?
2. Pourquoi le coalescing est-il un compromis débit/latence ?
3. Quels compteurs regarder pour détecter des drops ?
4. Pourquoi le placement NUMA d'une NIC et d'un thread compte-t-il ?
5. Que risque-t-on en désactivant l'IOMMU pour gagner quelques microsecondes ?

> **À retenir**
> Le chemin NIC est un pipeline de **rings, DMA, IRQ et queues**. Le bon réglage est un placement cohérent : une queue, une IRQ, un cœur et une NUMA, avec des compteurs de drops et une mesure de tail latency.

# Module 3 — TCP/UDP et tuning socket

> **Objectifs**
>
> - Comprendre les coûts du stack TCP/UDP et les options qui influencent la latence.
> - Dimensionner les buffers avec le produit bande passante × délai (BDP) et éviter les pièges de l'autotuning.
> - Utiliser `TCP_NODELAY`, `SO_BUSY_POLL`, l'horodatage, le pacing et le zerocopy à bon escient.
> - Réaliser le TP 3 : calculer le BDP et les buffers recommandés pour plusieurs chemins.

**Durée** : 4 h · **Prérequis** : modules 1 et 2, TCP/IP · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

TCP garantit l'ordre et la fiabilité au prix de l'acquittement, de la retransmission, de la fenêtre et de la congestion. Pour un flux d'ordres, une retransmission peut coûter des millisecondes ; pour un flux de market data, une perte non détectée est pire qu'une perte détectée. UDP supprime la connexion et les acquittements, mais laisse à l'application la gestion des séquences, de la perte, de la duplication et de la sécurité. Le choix dépend du contrat : un ordre doit souvent être fiable et idempotent ; un flux de prix peut préférer l'UDP multicast avec récupération de gap.

Le **BDP** (*Bandwidth-Delay Product*) est la quantité de données « en vol » pour remplir un lien : `BDP = bande passante × RTT`. Sur un lien 10 Gbit/s avec 80 µs de RTT, le BDP est de 100 000 octets. Un buffer trop petit limite le débit ; un buffer trop grand ajoute de la latence de queue et masque la congestion. Le buffer socket n'est qu'une partie du chemin : rings NIC, `net.core.rmem_max`, `tcp_rmem`, `tcp_wmem` et la fenêtre TCP doivent être cohérents.

`TCP_NODELAY` désactive l'algorithme de Nagle : les petits messages partent immédiatement, au prix d'un plus grand nombre de paquets. Pour un ordre ou un acquittement, c'est généralement souhaitable ; pour un flux bulk, Nagle peut améliorer l'efficacité. `TCP_QUICKACK` réduit l'attente d'acquittement, mais son effet est transitoire. `TCP_USER_TIMEOUT` borne le temps avant abandon d'une connexion bloquée ; `SO_KEEPALIVE` détecte une connexion morte mais avec des délais longs.

Les options de **busy polling** (`SO_BUSY_POLL`) font attendre le kernel en polling sur le socket pendant un temps borné, ce qui réduit la latence de réveil au prix du CPU. Le **pacing** (`SO_TXTIME`, `tc`) espace les paquets pour éviter les rafales et la pression sur les files du switch. Le **zerocopy** (`MSG_ZEROCOPY`, `sendfile`, `splice`) évite certaines copies user/kernel, mais complique la gestion des buffers et n'est pas toujours plus rapide pour de petits messages.

L'**horodatage** (`SO_TIMESTAMPING`) permet de dater les paquets au plus près de la NIC (hardware) ou du kernel (software). Sans horodatage matériel, la mesure de latence inclut le réveil, l'ordonnanceur et les copies ; elle ne permet pas de distinguer le réseau de l'application. Activez-le sur les flux critiques et vérifiez que la NIC et le pilote le supportent.

**GRO/GSO/TSO** agrègent des segments pour réduire le coût par paquet ; ils peuvent ajouter de la latence et fausser la visibilité des petits messages. Sur un chemin de trading, mesurez avec et sans, et désactivez sélectivement si le profil de trafic est composé de petits messages. **Jumbo frames** réduisent le nombre de paquets mais exigent un MTU de bout en bout ; un MTU mal aligné provoque des fragmentations ou des drops silencieux.

## 3.1 Options et pièges

| Option | Effet | Coût / risque |
|---|---|---|
| `TCP_NODELAY` | Envoi immédiat des petits messages | Plus de paquets, moins d'agrégation |
| `SO_RCVBUF` / `SO_SNDBUF` | Taille des buffers socket | Latence de queue si trop grand |
| `SO_BUSY_POLL` | Polling kernel borné | CPU, consommation, configuration |
| `SO_TIMESTAMPING` | Timestamps kernel/NIC | Support matériel, complexité |
| `TCP_USER_TIMEOUT` | Abandon plus rapide d'une connexion | Peut couper une connexion lente mais valide |
| `MSG_ZEROCOPY` | Réduit les copies d'émission | Gestion des buffers, gains variables |
| `SO_REUSEPORT` | Plusieurs sockets sur le même port | Répartition, sécurité, ordre |

Ne réglez pas `net.ipv4.tcp_low_latency` ou des paramètres obscurs sans mesure : beaucoup sont obsolètes ou ont des effets de bord. Préférez les options par socket pour les flux critiques et gardez les réglages globaux documentés. Testez chaque changement avec un profil de charge réaliste, pas avec un `ping`.

## 3.2 TP 3 — Dimensionner le BDP et les buffers

**Objectif** : calculer le BDP, le buffer socket recommandé et le nombre de paquets en vol pour deux chemins.

```python
from __future__ import annotations


paths = [
    {"name": "colo", "rtt_us": 80, "bandwidth_gbps": 10.0, "mtu": 1500},
    {"name": "wan", "rtt_us": 25_000, "bandwidth_gbps": 1.0, "mtu": 1500},
]
for path in paths:
    bdp_bytes = int(path["bandwidth_gbps"] * 1_000_000_000 / 8 * path["rtt_us"] / 1_000_000)
    buffer_bytes = bdp_bytes * 2
    packets = (bdp_bytes + path["mtu"] - 1) // path["mtu"]
    print(
        f"{path['name']}: bdp_bytes={bdp_bytes} buffer_bytes={buffer_bytes} "
        f"paquets_en_vol={packets}"
    )
```

**Travail demandé** :

1. Pourquoi un buffer de 2 × BDP est-il un point de départ et pas une règle absolue ? Que se passe-t-il si le buffer est partagé par plusieurs flux ?
2. Calculez le BDP pour un lien 25 Gbit/s avec 40 µs de RTT. Combien de paquets de 1500 octets sont en vol ?
3. Le débit est bon mais le p99 se dégrade après augmentation du buffer. Expliquez et proposez une mesure de queue.
4. Pour un flux d'ordres de 200 octets, quelles options activez-vous ? Justifiez `TCP_NODELAY`, le buffer et l'horodatage.
5. Pourquoi GRO/TSO peut-il fausser une mesure de latence applicative ? Comment le détecter ?

**Résultat attendu** : `colo: bdp_bytes=100000 buffer_bytes=200000 paquets_en_vol=67`, `wan: bdp_bytes=3125000 buffer_bytes=6250000 paquets_en_vol=2084`. Ces valeurs sont des ordres de grandeur ; vérifiez la configuration réelle du kernel et de la NIC.

### Dépannage

- **Débit plafonné malgré un lien rapide** : buffer trop petit, fenêtre TCP, pertes, ou RTT sous-estimé.
- **Latence qui explose après tuning** : buffer trop grand, queue dans le switch ou coalescing.
- **Horodatage absent** : la NIC ou le pilote ne supporte pas le timestamping matériel ; vérifiez `ethtool -T`.

## 3.3 Quiz

1. Pourquoi `TCP_NODELAY` est-il souvent activé pour les ordres ?
2. Qu'est-ce que le BDP, et comment dimensionne-t-il un buffer ?
3. Quel est le compromis du busy polling ?
4. Pourquoi le zerocopy n'est-il pas toujours plus rapide ?
5. Comment vérifier que l'horodatage matériel est réellement utilisé ?

> **À retenir**
> Le tuning socket est un compromis entre **latence, débit, mémoire et CPU**. Partez du BDP et du profil de messages, activez les options par socket, et validez chaque changement avec des mesures de queue et de tail latency.

# Module 4 — Kernel bypass et frameworks

> **Objectifs**
>
> - Comprendre les coûts du chemin kernel et les modèles de contournement : polling, AF_XDP, DPDK, RDMA, Onload, io_uring.
> - Choisir un framework selon la latence, le débit, la sécurité, l'observabilité et les compétences de l'équipe.
> - Dimensionner les cœurs, la mémoire hugepages et les queues d'un chemin poll-mode.
> - Réaliser le TP 4 : comparer la capacité de plusieurs profils kernel/bypass.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 3, Linux bas niveau · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

Le **kernel bypass** consiste à faire traiter les paquets par une application ou un pilote en espace utilisateur, sans traverser la pile réseau du kernel. On supprime des interruptions, des copies et des changements de contexte, mais on perd les services du kernel : routage, pare-feu, TCP, socket API, outils de diagnostic et isolation. C'est un choix d'architecture, pas un réglage. Un bypass mal isolé peut aussi contourner des politiques de sécurité et rendre l'observabilité difficile.

Les grandes familles :

- **AF_XDP** : socket kernel récent qui expose des rings de paquets à l'utilisateur avec un pilote compatible ; bon compromis entre performance et intégration kernel, mais support matériel/pilote à vérifier.
- **DPDK** : ensemble de pilotes poll-mode en espace utilisateur, très performant, avec gestion mémoire, hugepages, VFIO et outils propres ; l'application gère tout le cycle de vie.
- **RDMA/RoCE** : accès mémoire direct entre machines, faible latence et faible CPU, mais configuration réseau (PFC/ECN), sécurité et complexité opérationnelle.
- **Onload/Solarflare** : accélération TCP avec API socket, souvent transparente ; dépend du matériel et de la licence.
- **io_uring** : file de soumission/complétion asynchrone pour les I/O ; utile pour le disque et certains chemins réseau, mais ce n'est pas un bypass de la pile TCP.
- **eBPF/XDP** : traitement programmable très tôt dans le chemin, filtrage et redirection ; excellent pour la politique et l'observabilité, mais pas pour remplacer une application TCP complète.
- **VFIO** : accès direct au périphérique depuis l'utilisateur, avec IOMMU ; puissant et dangereux sans isolation.

Le **poll-mode** dédie un ou plusieurs cœurs à la vérification continue des descripteurs. Il supprime la latence de réveil mais consomme du CPU même sans trafic. Le nombre de cœurs, la fréquence, les cycles par paquet et la taille des batches déterminent la capacité. Les **hugepages** réduisent les défauts de page et la pression TLB ; réservez-les au démarrage et vérifiez la NUMA. Le **CPU isolation** (`isolcpus`, `nohz_full`, `rcu_nocbs`) évite que l'ordonnanceur ou les interruptions perturbent le polling.

Les compromis à documenter : performance mesurée, complexité de build et de déploiement, support des pilotes/firmwares, observabilité (compteurs, captures), sécurité (IOMMU, capabilities, root), compétences, coût matériel et capacité de rollback. Un bypass qui gagne 20 µs mais empêche de diagnostiquer une panne ou de patcher un pilote n'est pas un bon investissement.

## 4.1 Capacité et dimensionnement

Pour estimer la capacité d'un cœur poll-mode : `capacité_pps ≈ fréquence_Hz / cycles_par_paquet`. Si un cœur à 3,2 GHz traite un paquet en 180 cycles, sa capacité théorique est d'environ 17,8 Mpps. Les cycles réels incluent le parsing, les accès mémoire, les batches et les pauses ; mesurez avec le trafic réel. La capacité totale est la somme des cœurs dédiés, moins la marge pour les rafales, les tâches de contrôle et les pics.

Le **budget de cœurs** doit inclure : cœurs de polling, cœurs applicatifs, cœurs pour l'administration et l'observabilité, et un ou deux cœurs de réserve pour le basculement. Ne saturez pas tous les cœurs : un incident sur un cœur ne doit pas supprimer la capacité de diagnostic. Vérifiez aussi les limites PCIe, la bande passante mémoire et les accès NUMA ; un CPU rapide peut être bloqué par la mémoire.

## 4.2 TP 4 — Comparer des profils de capacité

**Objectif** : calculer la capacité et le nombre de cœurs nécessaires pour un trafic cible selon trois profils.

```python
from __future__ import annotations

import math


target_pps = 14_000_000
freq_hz = 3_200_000_000
available_cores = 8
profiles = {
    "kernel": 1_200,
    "af_xdp": 350,
    "dpdk": 180,
}
for name, cycles_per_packet in profiles.items():
    capacity_per_core = freq_hz / cycles_per_packet
    total_capacity = capacity_per_core * available_cores
    cores_needed = math.ceil(target_pps / capacity_per_core)
    utilization = target_pps / total_capacity
    print(
        f"{name}: pps_par_coeur={capacity_per_core / 1_000_000:.2f}M "
        f"coeurs_necessaires={cores_needed} utilisation={utilization:.1%}"
    )
```

**Travail demandé** :

1. Pourquoi les cycles par paquet du profil kernel sont-ils beaucoup plus élevés ? Citez trois coûts supprimés par le bypass.
2. Le trafic cible est 14 Mpps et le profil DPDK utilise 180 cycles. Combien de cœurs faut-il, et quelle marge gardez-vous ?
3. Ajoutez un profil `af_xdp` avec 350 cycles et un batch de 32 paquets. Comment le batch influence-t-il la latence et la capacité ?
4. Quels risques de sécurité crée le VFIO, et quelles protections conservez-vous ?
5. Pourquoi un benchmark DPDK en laboratoire peut-il ne pas se reproduire en production ? Listez trois différences.

**Résultat attendu** : `kernel: pps_par_coeur=2.67M coeurs_necessaires=6 utilisation=65.6%`, `af_xdp: pps_par_coeur=9.14M coeurs_necessaires=2 utilisation=19.1%`, `dpdk: pps_par_coeur=17.78M coeurs_necessaires=1 utilisation=9.8%`. Ces chiffres sont théoriques ; la capacité réelle dépend du paquet, du batch, de la mémoire et de la NIC.

### Dépannage

- **Capacité théorique non atteinte** : vérifiez la taille des batches, les accès NUMA, les hugepages et les limites PCIe.
- **Latence qui augmente avec le batch** : le batch améliore le débit mais retarde le premier paquet ; mesurez le p99, pas seulement le pps.
- **Bypass impossible à observer** : prévoyez des compteurs, des captures et un chemin de contrôle avant de le déployer.

## 4.3 Quiz

1. Quels services du kernel perd-on avec un bypass complet ?
2. Quelle différence entre AF_XDP, DPDK et RDMA ?
3. Pourquoi le poll-mode consomme-t-il du CPU même sans trafic ?
4. Quel est le rôle des hugepages et de l'isolation CPU ?
5. Quels critères non fonctionnels doivent accompagner le choix d'un framework ?

> **À retenir**
> Le kernel bypass supprime des coûts mais déplace la complexité vers l'application et l'exploitation. Choisissez-le avec un **budget de latence**, une **capacité mesurée**, une **isolation** et un plan d'observabilité, pas par mode.

# Module 5 — Horodatage, PTP et synchronisation

> **Objectifs**
>
> - Comprendre les sources de temps (TSC, horloge système, PHC, timestamping NIC) et leurs domaines.
> - Distinguer offset, dérive, jitter et erreur de mesure, et interpréter PTP/NTP correctement.
> - Configurer et vérifier l'horodatage matériel sans casser la mesure.
> - Réaliser le TP 5 : analyser des offsets, calculer une dérive et décider d'une action.

**Durée** : 4 h · **Prérequis** : modules 1 à 4, notions d'horloges · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

Le **temps** d'un système n'est pas unique : le TSC compte des cycles CPU, l'horloge système (`CLOCK_REALTIME`) suit NTP/PTP, la NIC possède une horloge matérielle (PHC), et l'exchange a la sienne. Comparer des timestamps de domaines différents sans conversion produit des latences négatives ou des distributions absurdes. La première question d'une mesure de latence est donc : **quel timestamp, pris où, dans quel domaine, synchronisé comment ?**

Le **timestamping matériel** date un paquet au plus près de la NIC, à la réception ou à l'émission. Il réduit l'incertitude liée au réveil, à l'ordonnanceur et aux copies. Le timestamping logiciel du kernel est plus disponible mais inclut davantage de chemin. `SO_TIMESTAMPING` expose plusieurs modes ; vérifiez le support avec `ethtool -T` et testez la précision réelle. Un timestamp matériel non converti vers l'horloge applicative reste inutilisable pour une latence de bout en bout.

**PTP** (*Precision Time Protocol*, IEEE 1588) synchronise des horloges sur un réseau local avec une précision de l'ordre de la sous-microseconde à la nanoseconde selon le matériel et la configuration. **NTP** est plus simple et convient à la synchronisation générale, mais sa précision est généralement de l'ordre de la milliseconde. PTP dépend de la topologie, des switches transparents, du grandmaster et de la qualité des timestamps ; un switch non compatible peut dégrader la précision.

**Offset** : écart entre l'horloge locale et la référence. **Dérive** (*drift*) : variation de cet écart dans le temps, souvent exprimée en ppm. **Jitter** : variation rapide de l'offset. Une dérive lente peut être corrigée par l'asservissement ; un saut brutal doit alerter. **Leap seconds** et **smearing** compliquent les comparaisons : deux systèmes peuvent être « à l'heure » avec des conventions différentes. Documentez la convention et évitez les comparaisons naïves autour d'un saut.

## 5.1 Mesurer et vérifier

Vérifications de base :

```bash
timedatectl
chronyc tracking
chronyc sources -v
pmc -u -b 0 'GET TIME_STATUS_NP'
ethtool -T eth0
ptp4l -i eth0 -m -s
phc2sys -s eth0 -c CLOCK_REALTIME -m
```

Ne comparez pas des timestamps pris sur des machines non synchronisées. Pour une latence de bout en bout, utilisez une source de temps commune (PTP) ou mesurez des segments séparés avec leurs propres horloges. Pour un flux de market data, distinguez le timestamp exchange, le timestamp NIC à la réception et le timestamp applicatif ; la différence entre les deux derniers est votre latence d'ingestion, pas la latence exchange.

Une bonne pratique est de **journaliser l'offset et la qualité de synchronisation** avec les mesures. Une latence p99 de 50 µs n'a pas la même valeur si l'horloge dérive de 100 µs. Ajoutez des alertes sur l'offset maximal, la perte de grandmaster et la qualité des sources.

## 5.2 TP 5 — Offsets, dérive et décision

**Objectif** : analyser une série d'offsets, calculer la dérive et appliquer un seuil d'alerte.

```python
from __future__ import annotations

import statistics


offsets_us = [12, 9, 7, 4, 2, -1, -3, -6]
elapsed_s = 60
threshold_ppm = 1.0
mean_us = statistics.mean(offsets_us)
max_abs_us = max(abs(value) for value in offsets_us)
delta_us = offsets_us[-1] - offsets_us[0]
drift_ppm = delta_us / elapsed_s
status = "OK" if abs(drift_ppm) <= threshold_ppm and max_abs_us <= 50 else "ALERTE"
print(
    f"n={len(offsets_us)} mean_us={mean_us:.1f} max_abs_us={max_abs_us} "
    f"derive_ppm={drift_ppm:.2f} statut={status}"
)
```

**Travail demandé** :

1. Pourquoi une dérive de quelques ppm peut-elle fausser une mesure de latence sur une heure ? Faites le calcul.
2. Ajoutez un timestamp exchange et un timestamp NIC ; comment calculer la latence d'ingestion sans mélanger les horloges ?
3. Le grandmaster PTP disparaît. Que doivent faire l'application et l'alerting ? Quel comportement par défaut choisissez-vous ?
4. Pourquoi `chronyc tracking` et `pmc` peuvent-ils afficher des informations différentes ? Laquelle utilisez-vous pour une mesure de trading ?
5. Un saut d'offset de 2 ms est observé. Est-ce un problème de dérive ou un saut d'horloge ? Quelles vérifications ?

**Résultat attendu** : `n=8 mean_us=3.0 max_abs_us=12 derive_ppm=-0.30 statut=OK`. Le seuil de 50 µs est un exemple ; adaptez-le à votre budget et à votre matériel.

### Dépannage

- **Latences négatives** : timestamps de domaines différents ou ordre de capture inversé.
- **Offset instable** : congestion du réseau PTP, switch non transparent, source de temps mauvaise, ou charge CPU excessive.
- **Timestamp matériel absent** : pilote/NIC non compatible, ou option non activée dans l'application.

## 5.3 Quiz

1. Quelles sont les différences entre TSC, horloge système et PHC ?
2. Pourquoi le timestamping matériel réduit-il l'incertitude ?
3. Quelle différence entre offset, dérive et jitter ?
4. Pourquoi PTP est-il plus adapté que NTP à la mesure de latence locale ?
5. Que faire si la synchronisation est perdue pendant une session de trading ?

> **À retenir**
> Une mesure de latence n'est fiable que si les **horloges** le sont. Utilisez le timestamping matériel quand c'est possible, surveillez offset et dérive, et documentez la convention de temps avant de comparer des événements.

# Module 6 — Capture, observabilité et diagnostic

> **Objectifs**
>
> - Choisir le bon niveau de capture et de métriques sans perturber le chemin critique.
> - Utiliser `tcpdump`, `tshark`, `perf`, `ftrace`, eBPF et les compteurs NIC pour localiser une latence.
> - Distinguer perte, retransmission, drop, coalescing et attente applicative.
> - Réaliser l'atelier : analyser une trace synthétique et produire un diagnostic.

**Durée** : 4 h · **Prérequis** : modules 1 à 5 · **Atelier associé** : analyse de traces.

## 6.0 Comprendre les concepts

Observer un système à faible latence est un compromis : une capture complète peut saturer le disque, le CPU et la NIC ; un échantillonnage trop agressif rate l'événement rare. La bonne stratégie est **multi-niveaux** : compteurs matériels peu coûteux en permanence, métriques kernel agrégées, traces applicatives échantillonnées, captures déclenchées sur seuil ou sur erreur. Le diagnostic doit pouvoir répondre à : le paquet est-il arrivé ? quand ? a-t-il été dropé ? combien de temps est-il resté dans chaque file ? où l'application l'a-t-elle traité ?

Les **compteurs NIC** (`ethtool -S`) révèlent les drops, erreurs, pause frames et événements de ring. Les compteurs kernel (`ss -ti`, `nstat`, `netstat -s`) montrent retransmissions, pertes, erreurs de socket et files. Les **traces** (`perf`, `ftrace`, eBPF) montrent les fonctions, les réveils et les chemins chauds. Les **captures** (`tcpdump`, `tshark`, AF_PACKET) donnent le contenu et les timestamps, mais ajoutent du coût et peuvent exposer des données sensibles.

La **capture** doit être filtrée au plus tôt (BPF), bornée en taille et en durée, et si possible écrite sur un disque dédié. Pour un flux de marché, capturez les en-têtes ou un échantillon, pas nécessairement la charge utile complète. Pour un ordre, la traçabilité peut exiger la capture complète, mais avec chiffrement et contrôle d'accès. Ne laissez pas une capture `tcpdump -w` illimitée sur un serveur de production.

Les **timestamps** de capture ont leur propre précision : `tcpdump` peut utiliser l'horloge système ou un timestamp matériel selon l'option et la plateforme. Vérifiez la source avant de conclure. Une différence de 50 µs entre deux captures peut être une différence d'horloge, pas de réseau.

## 6.1 Du symptôme à la mesure

| Symptôme | Première mesure | Piège |
|---|---|---|
| p99 élevé, moyenne correcte | histogramme, queue, drops | Regarder seulement la moyenne |
| Perte de messages | séquences, compteurs NIC/kernel | Confondre perte et retard |
| Jitter | inter-arrivée, réveils, IRQ | Capture trop lente |
| Débit plafonné | BDP, fenêtre, retransmissions | Buffer trop grand |
| Latence applicative | traces, timestamps, profilage | Mélanger les horloges |
| CPU saturé | `perf top`, flame graph, IRQ | Optimiser sans profil |

Commandes utiles (à adapter, certaines sont coûteuses) :

```bash
tcpdump -i eth0 -nn -tttt -c 1000 'udp port 12345'
tshark -i eth0 -f 'tcp port 4001' -T fields -e frame.time_epoch -e tcp.seq -e tcp.ack
ss -ti
nstat -az
perf top
perf record -g -p <pid> -- sleep 10
perf script | stackcollapse-perf.pl | flamegraph.pl > flame.svg
bpftrace -e 'tracepoint:syscalls:sys_enter_recvfrom { @[pid] = count(); }'
```

## 6.2 Atelier — Analyser une trace synthétique

**Objectif** : calculer les inter-arrivées, le jitter, les gaps de séquence et proposer un diagnostic.

```python
from __future__ import annotations

import statistics


arrivals_us = [0, 12, 23, 35, 50, 70, 95, 130, 180, 250]
sequences = [1001, 1002, 1003, 1004, 1005, 1006, 1008, 1009, 1010, 1011]
expected_interval_us = 12.0
gaps = [b - a for a, b in zip(arrivals_us, arrivals_us[1:])]
late = [gap for gap in gaps if gap > expected_interval_us * 1.5]
missing = [
    (a + 1, b - 1)
    for a, b in zip(sequences, sequences[1:])
    if b != a + 1
]
jitter_us = statistics.pstdev(gaps)
print(f"paquets={len(arrivals_us)} gaps={gaps}")
print(f"gap_max_us={max(gaps)} jitter_us={jitter_us:.2f} retards={late}")
print(f"sequences_manquantes={missing}")
print(f"diagnostic={'gap de sequence' if missing else 'latence'}")
```

**Travail demandé** :

1. Pourquoi un gap de séquence est-il plus grave qu'une arrivée tardive pour un flux de market data ? Que doit faire l'application ?
2. Ajoutez un timestamp matériel et un timestamp applicatif ; comment calculer la latence d'ingestion et la latence de traitement ?
3. Le jitter augmente mais les gaps sont stables. Quelles causes privilégiez-vous : réseau, IRQ, ordonnanceur, application ?
4. Proposez une politique de capture pour un flux d'ordres et un flux de market data. Quelles données masquez-vous ?
5. Comment vérifier que la capture elle-même ne crée pas la latence observée ?

**Résultat attendu** : `paquets=10 gaps=[12, 11, 12, 15, 20, 25, 35, 50, 70]`, `gap_max_us=70 jitter_us=19.26 retards=[20, 25, 35, 50, 70]`, `sequences_manquantes=[(1007, 1007)]`, `diagnostic=gap de sequence`. Le jitter et les retards indiquent une perturbation à partir du paquet 6 ; le gap de séquence confirme une perte.

### Dépannage

- **Capture vide** : filtre trop restrictif, interface incorrecte ou trafic sur un autre namespace.
- **Timestamps incohérents** : source d'horloge différente entre capture et application.
- **Capture qui sature le CPU** : filtre BPF plus strict, snaplen réduit, écriture disque dédiée, échantillonnage.

## 6.3 Quiz

1. Pourquoi faut-il plusieurs niveaux d'observation ?
2. Quels compteurs distinguent un drop NIC d'une perte applicative ?
3. Pourquoi les timestamps de capture peuvent-ils induire en erreur ?
4. Quand une capture complète est-elle justifiée, et comment la protéger ?
5. Que révèle un flame graph qu'un compteur global ne montre pas ?

> **À retenir**
> Diagnostiquez du **symptôme vers la mesure** : compteurs, queues, traces, captures. Filtrez tôt, bornez le coût, vérifiez les horloges et ne confondez jamais perte, retard et attente applicative.

# Module 7 — Architecture du chemin critique

> **Objectifs**
>
> - Concevoir une topologie réseau à faible latence : NIC, queues, CPU, NUMA, switches et redondance.
> - Comprendre les compromis entre colocation, cloud, bare metal et virtualisation.
> - Organiser le multicast, le failover, la supervision et les chemins de secours.
> - Réaliser l'atelier : auditer une conception et identifier les points de rupture.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 6 · **Atelier associé** : conception.

## 7.0 Comprendre les concepts

Une architecture de trading à faible latence se conçoit **de bout en bout**, pas composant par composant. Le chemin critique relie l'exchange, le réseau, la NIC, le kernel/bypass, l'application, la risk gateway, l'ordre de sortie et l'accusé. Chaque ajout (firewall, proxy, load balancer, sidecar, encryption) ajoute des sauts, des files et des points de panne. La question n'est pas « quel est le composant le plus rapide ? » mais « quel est le chemin le plus court et le plus déterministe qui satisfait les exigences de sécurité et de contrôle ? ».

La **colocation** place les serveurs près de l'exchange pour réduire la propagation ; elle impose des contraintes de baie, d'alimentation, de refroidissement, de câblage et d'accès. Le **cloud** offre l'élasticité mais ajoute de la virtualisation, du réseau overlay et une variabilité de performance souvent incompatible avec les budgets les plus stricts. Une architecture hybride est fréquente : recherche/backtest dans le cloud, exécution colocalisée sur bare metal.

Le **multicast** est courant pour le market data : un émetteur, plusieurs abonnés, un arbre de distribution. Il faut gérer l'adhésion (IGMP/PIM), la perte, les gaps de séquence, la récupération (snapshot, replay), le filtrage et la sécurité. Le **unicast** simplifie la sécurité et le contrôle de flux mais multiplie les flux et la charge. Le choix dépend de la venue, du nombre de consommateurs et du besoin de scalabilité.

La **redondance** doit être testée : deux NIC, deux switches, deux liens, deux alimentations, deux chemins de temps. Un basculement non testé est une hypothèse. Définissez le mode (actif/passif, actif/actif, anycast, bonding LACP), le temps de détection, le temps de convergence et le comportement des sessions TCP/FIX pendant le basculement. Un `bonding` mal configuré peut hasher les flux sur un lien saturé ; un `failover` peut perdre les sessions.

La **supervision** doit être sur le chemin ou à côté sans le perturber : compteurs NIC, drops, offsets PTP, latence par segment, profondeur de file, taux de messages, gaps de séquence, état des sessions, erreurs applicatives. Les captures et traces lourdes doivent être déclenchées, pas permanentes.

## 7.1 Modèle de conception

Un modèle simple par flux :

1. **Entrée** : NIC dédiée, queue RSS, IRQ sur un cœur dédié, ring dimensionné, timestamp matériel.
2. **Traitement** : cœur isolé, mémoire NUMA locale, zéro copie si possible, parsing borné, pas d'allocation dans le chemin chaud.
3. **Sortie** : socket/queue dédiée, `TCP_NODELAY`, pacing, buffer dimensionné, horodatage, acquittement.
4. **Contrôle** : risk gateway, limites, kill switch, journal d'audit, métriques.
5. **Secours** : deuxième NIC/switch, chemin de secours, basculement testé, rollback documenté.

Les **points de rupture** typiques : un seul switch, une seule NIC, un seul cœur pour toutes les IRQ, un firewall stateful sur le chemin critique, un DNS ou un annuaire sur le chemin, un collecteur de logs synchrone, un disque partagé lent, ou une dépendance de configuration non versionnée.

## 7.2 Atelier — Auditer une conception

**Objectif** : évaluer une description de plateforme et produire des constats priorisés.

```python
from __future__ import annotations


design = {
    "nic_numa": 0,
    "app_numa": 1,
    "critical_cores": [2, 3],
    "irq_on_critical_cores": True,
    "redundant_nics": 1,
    "redundant_switches": 1,
    "ptp_sources": 1,
    "capture_permanent": True,
    "stateful_firewall_on_path": True,
    "buffer_bytes": 8_000_000,
    "rtt_us": 80,
    "bandwidth_gbps": 10,
}
findings: list[str] = []
if design["nic_numa"] != design["app_numa"]:
    findings.append("NUMA: NIC et application sur des noeuds differents")
if design["irq_on_critical_cores"]:
    findings.append("IRQ: interruption sur un coeur applicatif critique")
if design["redundant_nics"] < 2 or design["redundant_switches"] < 2:
    findings.append("Redondance: NIC ou switch unique")
if design["ptp_sources"] < 2:
    findings.append("Temps: source PTP unique")
if design["capture_permanent"]:
    findings.append("Observabilite: capture permanente couteuse")
if design["stateful_firewall_on_path"]:
    findings.append("Securite: firewall stateful sur le chemin critique")
bdp = int(design["bandwidth_gbps"] * 1e9 / 8 * design["rtt_us"] / 1e6)
if design["buffer_bytes"] > bdp * 4:
    findings.append("Buffer: surdimensionne par rapport au BDP")
print(f"constats={len(findings)} bdp_bytes={bdp}")
for finding in findings:
    print(f"- {finding}")
```

**Travail demandé** :

1. Pourquoi l'application et la NIC doivent-elles être sur la même NUMA ? Que mesure-t-on si ce n'est pas le cas ?
2. Proposez une topologie redondée pour une passerelle d'ordres : NIC, switches, PTP, alimentation, sessions.
3. Un firewall stateful est exigé par la sécurité. Quelles options permettent de le sortir du chemin critique tout en gardant le contrôle ?
4. Comment tester un basculement sans perturber la production ? Décrivez le plan et les métriques.
5. Quelles métriques placeriez-vous sur un dashboard de chemin critique, et à quelle fréquence ?

**Résultat attendu** : `constats=7 bdp_bytes=100000`, puis les sept constats : NUMA, IRQ, redondance, PTP, capture, firewall et buffer. Tous ne sont pas également graves ; priorisez selon le budget de latence et le risque.

### Dépannage

- **Basculement qui perd les sessions** : vérifiez le mode de bonding, le hash, les timeouts TCP et l'état des sessions FIX.
- **Multicast qui ne converge pas** : vérifiez IGMP/PIM, le TTL, les ACL et le rendu de l'arbre.
- **Latence qui varie selon le jour** : charge du switch, PTP, voisinage, ou captures permanentes.

## 7.3 Quiz

1. Pourquoi le chemin le plus court n'est-il pas toujours le meilleur ?
2. Quels sont les risques du multicast pour le market data ?
3. Pourquoi un basculement non testé est-il une fausse redondance ?
4. Quels composants doivent être hors du chemin critique ?
5. Comment concilier sécurité et latence pour un firewall ?

> **À retenir**
> Une architecture faible latence est un **chemin court, déterministe et observable**, avec une redondance testée et des contrôles de sécurité placés intelligemment. Chaque saut doit être justifié par un besoin et mesuré.

# Module 8 — Sécurité, isolation et durcissement

> **Objectifs**
>
> - Construire un modèle de menace pour un chemin de trading à faible latence.
> - Isoler les composants sans ajouter de sauts inutiles : namespaces, capabilities, seccomp, IOMMU, réseaux dédiés.
> - Protéger les sessions, les secrets, les journaux et la chaîne de build.
> - Réaliser l'atelier : auditer une configuration et produire un plan de remédiation.

**Durée** : 4 h · **Prérequis** : modules 1 à 7, bases sécurité Linux · **Atelier associé** : durcissement.

## 8.0 Comprendre les concepts

La sécurité d'un système de trading ne se résume pas à un firewall. Le modèle de menace inclut l'accès physique à la baie, le vol de credentials, l'altération du code, l'injection d'ordres, la fuite de market data, le déni de service, l'erreur de configuration et l'insider. Chaque actif a une valeur et chaque chemin a un coût. L'objectif est de réduire le risque **sans créer un chemin critique plus lent ou plus fragile**.

L'**isolation** repose sur plusieurs couches : machines ou VMs dédiées, namespaces réseau, utilisateurs non privilégiés, capabilities minimales, seccomp/AppArmor/SELinux, IOMMU pour le VFIO, réseaux et VLAN dédiés, ACL, mTLS. Le kernel bypass ne doit pas contourner ces contrôles : une application DPDK qui accède à la NIC en root et ignore le firewall est un risque majeur. Documentez les exceptions et compensez par une isolation réseau et un contrôle d'accès strict.

Les **sessions** FIX/TCP doivent être authentifiées, chiffrées si le réseau n'est pas physiquement dédié, et protégées contre le rejeu. Utilisez des identifiants par session, des secrets stockés dans un coffre (Vault, KMS, secret manager), une rotation, et des journaux d'audit. Ne mettez jamais de credentials dans un dépôt, une image ou une variable d'environnement lisible par tous. Les logs peuvent contenir des ordres et des données sensibles : chiffrez, contrôlez l'accès, fixez la rétention.

La **chaîne d'approvisionnement** est une cible : dépendances, images de conteneurs, firmwares, pilotes, binaires DPDK. Épinglez les versions, vérifiez les signatures, scannez les vulnérabilités, construisez de façon reproductible et testez les mises à jour hors production. Un bypass performant avec un pilote non patché est une dette de sécurité.

Le **déni de service** peut venir d'une rafale de market data, d'un flux malformé, d'une boucle de retransmission ou d'un composant saturé. Prévoyez des limites de débit, des tailles maximales de message, des timeouts, des files bornées et un **kill switch** applicatif. Le kill switch doit être testé et ne doit pas dépendre du composant défaillant.

## 8.1 Principes de durcissement

| Contrôle | Objectif | Piège latence |
|---|---|---|
| Utilisateur non root | Réduire l'impact d'une compromission | Capacités à accorder finement |
| `CAP_NET_RAW`/`CAP_BPF` | Limiter les privilèges | Ne pas donner `CAP_SYS_ADMIN` par confort |
| seccomp/AppArmor | Réduire la surface système | Profil trop large ou non testé |
| IOMMU/VFIO | Isoler la DMA | Coût et complexité de configuration |
| mTLS | Authentifier et chiffrer | Handshake et CPU ; sessions persistantes |
| Réseau dédié/VLAN | Segmentation | Ne remplace pas l'authentification |
| Coffre de secrets | Protéger les credentials | Dépendance disponible hors chemin critique |
| Journal d'audit | Traçabilité | Écriture synchrone sur le chemin chaud |
| Limites de ressources | Éviter l'épuisement | Files trop petites = pertes |

Le **moindre privilège** s'applique aussi aux outils d'observation : une capture réseau peut lire des données sensibles ; un accès `perf` peut exposer la mémoire. Accordez ces droits à des comptes dédiés, avec justification et expiration.

## 8.2 Atelier — Auditer une configuration

**Objectif** : détecter les écarts majeurs et proposer une remédiation priorisée.

```python
from __future__ import annotations


config = {
    "runs_as_root": True,
    "iommu_enabled": False,
    "seccomp_enabled": False,
    "network_dedicated": True,
    "mtls_enabled": False,
    "secrets_in_env": True,
    "audit_log_enabled": True,
    "audit_log_sync": True,
    "dependency_pinned": False,
    "kill_switch_tested": False,
}
findings: list[tuple[str, str]] = []
if config["runs_as_root"]:
    findings.append(("haute", "application en root"))
if not config["iommu_enabled"]:
    findings.append(("haute", "IOMMU desactive avec acces direct au peripherique"))
if not config["seccomp_enabled"]:
    findings.append(("moyenne", "seccomp absent"))
if not config["mtls_enabled"] and not config["network_dedicated"]:
    findings.append(("haute", "session non chiffree sur reseau non dedie"))
if config["secrets_in_env"]:
    findings.append(("haute", "secrets dans l'environnement"))
if config["audit_log_sync"]:
    findings.append(("moyenne", "journal d'audit synchrone sur le chemin critique"))
if not config["dependency_pinned"]:
    findings.append(("moyenne", "dependances non epinglees"))
if not config["kill_switch_tested"]:
    findings.append(("haute", "kill switch non teste"))
for severity, message in sorted(findings):
    print(f"[{severity}] {message}")
print(f"total={len(findings)}")
```

**Travail demandé** :

1. Pourquoi `runs_as_root` est-il un constat de sévérité haute même sur un réseau dédié ? Quelles capacités sont réellement nécessaires ?
2. Proposez une remédiation pour les secrets et pour le journal d'audit synchrone, sans ajouter de latence au chemin critique.
3. IOMMU est désactivé pour gagner quelques microsecondes. Quels risques et quelles alternatives ?
4. Comment tester un kill switch sans envoyer d'ordres réels ? Quelles métriques et quels garde-fous ?
5. Classez les constats par risque et effort. Quel plan en trois vagues proposez-vous ?

**Résultat attendu** : sept constats triés par sévérité, dont root, IOMMU, secrets et kill switch en haute. Le script est un point de départ : adaptez les contrôles à votre modèle de menace et à vos obligations réglementaires.

### Dépannage

- **Application qui ne démarre plus après durcissement** : vérifiez les capabilities, les chemins autorisés par seccomp/AppArmor et les accès réseau.
- **Latence dégradée par le chiffrement** : mesurez le handshake, réutilisez les sessions, vérifiez l'accélération matérielle.
- **Audit incomplet** : les logs asynchrones peuvent perdre des événements en cas de crash ; compensez par un journal local borné et une collecte fiable.

## 8.3 Quiz

1. Pourquoi un bypass kernel peut-il affaiblir la sécurité ?
2. Quels contrôles remplacent un firewall stateful sur le chemin critique ?
3. Comment protéger les secrets sans les mettre dans l'environnement ?
4. Pourquoi le kill switch doit-il être testé et indépendant ?
5. Quels risques crée une dépendance non épinglée ?

> **À retenir**
> La sécurité à faible latence est une **isolation par couches** avec un chemin de contrôle testé. Moindre privilège, sessions authentifiées, secrets protégés, journalisation asynchrone et kill switch sont des exigences, pas des options.

# Module 9 — Capacité, benchmarks et validation

> **Objectifs**
>
> - Concevoir un benchmark représentatif : charge ouverte, warmup, durée, percentiles, erreurs et ressources.
> - Éviter les pièges classiques : coordinated omission, système fermé, mesure locale, trafic irréaliste.
> - Déterminer une capacité sûre et un point de rupture, puis définir des seuils d'alerte.
> - Réaliser le TP 6 : modéliser la latence de queue selon la charge et choisir une capacité cible.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 8 · **TP associé** : TP 6.

## 9.0 Comprendre les concepts

Un benchmark de latence répond à une question précise : « à quelle charge, avec quel trafic, sur quelle topologie, quel p99 et quel taux d'erreur ? ». Sans ces paramètres, un chiffre est un slogan. La **charge ouverte** envoie des requêtes à un rythme indépendant du temps de réponse ; la **charge fermée** attend la réponse avant d'envoyer la suivante. La charge fermée sous-estime la latence quand le système ralentit, car elle réduit naturellement le débit. Utilisez une charge ouverte pour mesurer la latence sous débit imposé.

Le **coordinated omission** est le biais qui consiste à ne pas mesurer les requêtes qui auraient dû être envoyées pendant une pause. Si le générateur attend, il rate les pires latences. Corrigez avec des timestamps d'émission planifiés et un histogramme qui inclut l'attente. Les benchmarks doivent aussi inclure le **warmup** (JIT, caches, connexions), une **durée suffisante** (minutes à heures), des **périodes de repos**, et une mesure des ressources (CPU, mémoire, réseau, drops).

La **capacité sûre** est la charge maximale qui respecte le budget de latence et le taux d'erreur avec une marge. Le **point de rupture** est la charge où la queue explose ou les erreurs deviennent inacceptables. Entre les deux, il y a une zone de risque. Définissez des seuils d'alerte sur le p99, le taux d'erreur, la profondeur de file et les drops, et testez le comportement en **saturation** : le système doit échouer proprement, pas s'effondrer silencieusement.

Un benchmark doit être **reproductible** : version du code, du kernel, du firmware, de la NIC, de la configuration, du générateur, de la topologie et de la charge. Conservez les résultats et comparez à configuration égale. Un gain de 5 µs peut être du bruit si la variance run-to-run est de 20 µs. Utilisez plusieurs runs, des intervalles de confiance et des histogrammes, pas seulement une moyenne.

## 9.1 Modèle de queue et capacité

Pour une file M/M/1 de taux d'arrivée `λ` et de taux de service `μ`, l'utilisation est `ρ = λ/μ`. Le temps d'attente moyen est `W = ρ / (μ - λ)`, et le quantile de temps d'attente peut être estimé par `t_q = ln(1/(1-q) / ρ) / (μ - λ)` lorsque `ρ < 1`. Ces formules sont simplificatrices mais montrent l'essentiel : quand `ρ` approche 1, la queue croît fortement et le p99 devient très sensible à la charge. Un système à 95 % d'utilisation n'a presque plus de marge pour les rafales.

En pratique, mesurez la distribution complète, pas seulement le modèle. Le trafic de marché est bursty, les services ne sont pas exponentiels et les files sont finies. Le modèle sert à **raisonner** et à choisir des ordres de grandeur ; le benchmark sert à **décider**.

## 9.2 TP 6 — Capacité et latence de queue

**Objectif** : calculer le p99 d'attente pour plusieurs taux de charge et identifier la charge qui respecte un budget.

```python
from __future__ import annotations

import math


service_us = 6.0
budget_p99_us = 250.0
mu = 1_000_000 / service_us
for rho in [0.50, 0.70, 0.80, 0.90, 0.95]:
    lam = rho * mu
    wait_p99_us = math.log(100 * rho) / (mu - lam) * 1_000_000
    status = "OK" if wait_p99_us <= budget_p99_us else "DEPASSEMENT"
    print(
        f"rho={rho:.2f} lambda_pps={lam:,.0f} "
        f"attente_p99_us={wait_p99_us:.1f} statut={status}"
    )
```

**Travail demandé** :

1. Pourquoi le p99 d'attente augmente-t-il fortement entre 0,80 et 0,95 ? Que signifie « garder de la marge » en capacité ?
2. Le budget est 250 µs. Quelle charge maximale retenez-vous, et quelle marge appliquez-vous pour les rafales ?
3. Ajoutez une file finie et un taux de drop. Comment le résultat change-t-il quand la file est pleine ?
4. Pourquoi un benchmark en charge fermée peut-il afficher un p99 flatteur ? Comment le corriger ?
5. Proposez un plan de test de saturation : étapes, métriques, critères d'arrêt et rollback.

**Résultat attendu** : `rho=0.50 ... attente_p99_us=46.9 statut=OK`, `rho=0.70 ... 85.0 OK`, `rho=0.80 ... 131.5 OK`, `rho=0.90 ... 270.0 DEPASSEMENT`, `rho=0.95 ... 546.5 DEPASSEMENT`. Retenez la tendance et la nécessité d'une marge. Le modèle M/M/1 est une approximation : validez avec votre trafic réel.

### Dépannage

- **Résultats instables** : warmup insuffisant, charge non contrôlée, bruit système, voisinage, ou durée trop courte.
- **Latence locale bonne, latence externe mauvaise** : le générateur ou la mesure ne représentent pas le chemin réel.
- **Débit qui s'effondre en saturation** : files non bornées, retransmissions, thrashing, ou absence de backpressure.

## 9.3 Quiz

1. Quelle différence entre charge ouverte et charge fermée ?
2. Qu'est-ce que le coordinated omission ?
3. Pourquoi une capacité sûre doit-elle inclure une marge ?
4. Quels paramètres doivent être versionnés pour un benchmark reproductible ?
5. Que doit faire un système en saturation pour « échouer proprement » ?

> **À retenir**
> Un benchmark est une **expérience contrôlée**, pas une capture de chiffres. Mesurez en charge ouverte, incluez les queues, versionnez la configuration et choisissez une capacité avec marge et un comportement de saturation testé.

# Module 10 — Projet réel et runbook

> **Objectifs**
>
> - Assembler les briques du cours dans une conception complète et justifiée.
> - Produire un runbook exploitable : démarrage, supervision, incident, basculement, rollback.
> - Définir les preuves d'acceptation et les critères de mise en production.
> - Réaliser l'atelier final : valider un dossier de conception et un runbook.

**Durée** : 5 h · **Prérequis** : modules 1 à 9 · **Atelier associé** : projet final.

## 10.0 Comprendre les concepts

Un projet de réseau à faible latence ne se termine pas avec un benchmark. Il se termine avec un **système exploitable** : une architecture documentée, des métriques, des alertes, des procédures de basculement, un plan de capacité, une revue de sécurité et une preuve de rollback. Le runbook est le contrat opérationnel : il doit permettre à une personne de garde de comprendre l'état du système, de diagnostiquer un incident et de revenir à un état sain sans improviser.

Le **dossier de conception** décrit le chemin critique, les flux, les composants, les budgets, les dépendances, les modes de défaillance et les choix. Il inclut un schéma de topologie, les adresses/ports, les VLAN, les sessions, les horloges, les files, les cœurs, la NUMA, les limites et les procédures. Il doit être versionné avec le code et mis à jour à chaque changement.

Le **runbook** contient au minimum : prérequis et vérifications avant démarrage, ordre de démarrage, vérifications de santé, métriques et seuils, diagnostic par symptôme, procédure de basculement, procédure de rollback, contacts et escalade, et un journal des changements. Les commandes doivent être copiables et testées ; les chemins et noms d'interface doivent être paramétrés, pas codés en dur dans la tête de l'opérateur.

Les **preuves d'acceptation** sont mesurables : p99 sous budget à la charge cible, zéro drop sur une durée définie, offset PTP sous seuil, basculement réussi avec perte de session bornée, capture/diagnostic fonctionnel, revue de sécurité sans constat bloquant, et test de rollback réussi. Un projet sans preuve de rollback n'est pas prêt pour la production.

## 10.1 Structure du projet final

Le projet demandé consiste à concevoir une **passerelle de market data et d'ordres** à faible latence, avec :

1. **Topologie** : deux NIC, deux switches, deux sources de temps, cœurs isolés, NUMA cohérente, réseau de management séparé.
2. **Chemin d'entrée** : multicast ou TCP, queues RSS, IRQ dédiées, timestamping matériel, gestion des gaps et snapshot.
3. **Traitement** : parsing borné, order book, filtres, risk checks, pas d'allocation dans le chemin chaud.
4. **Chemin de sortie** : session FIX/TCP, `TCP_NODELAY`, pacing, buffers dimensionnés, acquittement et journal.
5. **Exploitation** : métriques, alertes, captures déclenchées, runbook, basculement et rollback.
6. **Sécurité** : moindre privilège, secrets, mTLS ou réseau dédié, audit, kill switch testé.
7. **Validation** : benchmark en charge ouverte, test de saturation, test de basculement, test de reprise.

Livrables : schéma, tableau des flux et budgets, configuration versionnée, runbook, résultats de benchmark, rapport d'incident simulé, et liste des risques résiduels.

## 10.2 Atelier — Valider un dossier et un runbook

**Objectif** : vérifier les preuves minimales et rendre un verdict de mise en production.

```python
from __future__ import annotations


evidence = {
    "p99_us": 210,
    "budget_us": 250,
    "drop_rate": 0.0,
    "ptp_offset_us": 8,
    "ptp_threshold_us": 50,
    "failover_tested": True,
    "rollback_tested": True,
    "security_blocking_findings": 0,
    "runbook_complete": True,
    "capacity_margin_pct": 25,
}
checks = {
    "latence": evidence["p99_us"] <= evidence["budget_us"],
    "drops": evidence["drop_rate"] == 0,
    "horloge": evidence["ptp_offset_us"] <= evidence["ptp_threshold_us"],
    "basculement": evidence["failover_tested"],
    "rollback": evidence["rollback_tested"],
    "securite": evidence["security_blocking_findings"] == 0,
    "runbook": evidence["runbook_complete"],
    "marge": evidence["capacity_margin_pct"] >= 20,
}
for name, ok in checks.items():
    print(f"{name}={'OK' if ok else 'KO'}")
print(f"verdict={'PRET' if all(checks.values()) else 'NON PRET'}")
```

**Travail demandé** :

1. Pourquoi un p99 sous budget ne suffit-il pas à valider la mise en production ? Citez trois preuves supplémentaires.
2. Rédigez la procédure de basculement : détection, décision, action, vérification, retour arrière.
3. Un incident provoque une hausse du p99 mais aucun drop. Quelles hypothèses et quelles mesures ?
4. Le rollback échoue en préproduction. Que faites-vous avant la mise en production ?
5. Proposez trois alertes qui détectent un début de dégradation avant que le p99 ne dépasse le budget.

**Résultat attendu** : huit `OK` et `verdict=PRET` pour le jeu de preuves fourni. En réalité, le verdict doit être accompagné d'une revue humaine et d'un plan de communication.

### Dépannage

- **Runbook incomplet** : simulez un incident avec une personne qui ne connaît pas le projet ; notez chaque blocage.
- **Basculement non concluant** : vérifiez les timeouts, l'état des sessions, le hash de bonding et la convergence du réseau.
- **Métriques absentes** : ajoutez-les avant la production ; une preuve non mesurée n'existe pas.

## 10.3 Quiz

1. Quels éléments sont indispensables dans un runbook ?
2. Pourquoi le rollback doit-il être testé avant la production ?
3. Quelles preuves d'acceptation sont mesurables ?
4. Comment documenter les risques résiduels ?
5. Que faire si une preuve est manquante mais la pression de mise en production est forte ?

> **À retenir**
> Un système faible latence est **conçu, mesuré, exploité et réversible**. Le dossier de conception, le runbook, les preuves d'acceptation et le rollback font partie du livrable, pas de la décoration.

# Examen final — Low-Latency Networking & Kernel Bypass

**Durée conseillée** : 2 h · **Sans documents** pour la partie 1, **avec documents et calculatrice** pour les parties 2 et 3. Les corrigés détaillés sont en **annexe E**.

**Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif est de démontrer un raisonnement rigoureux : hypothèse, mesure, interprétation, décision, limites.

## Partie 1 — Questions de compréhension (30 points)

Répondez en 3 à 6 lignes par question, en justifiant.

1. **(3 pts)** Pourquoi un système à 50 µs de moyenne et 5 ms au p99 est-il inadapté à un flux d'ordres ? Quelles métriques complémentaires suivez-vous ?
2. **(3 pts)** Expliquez la différence entre RSS, RPS, RFS et XPS. Dans quel cas chacun est-il utile ?
3. **(3 pts)** Pourquoi le coalescing NIC peut-il améliorer le débit et dégrader le p99 ? Comment mesurez-vous le compromis ?
4. **(3 pts)** Un buffer socket est augmenté et le p99 se dégrade. Expliquez le mécanisme et proposez deux mesures de diagnostic.
5. **(3 pts)** Comparez AF_XDP, DPDK et RDMA sur la latence, la complexité et l'observabilité.
6. **(3 pts)** Pourquoi le timestamping matériel est-il préférable au timestamping logiciel pour mesurer une latence d'ingestion ? Quelles conditions doivent être remplies ?
7. **(3 pts)** Quelle différence entre offset, dérive et jitter d'horloge ? Comment chacune se manifeste-t-elle dans les mesures ?
8. **(3 pts)** Pourquoi une capture `tcpdump` permanente est-elle dangereuse sur un serveur de trading ? Proposez une alternative.
9. **(3 pts)** Un flux multicast saute des numéros de séquence sans drop NIC visible. Quelles causes possibles et quelles vérifications ?
10. **(3 pts)** Pourquoi un basculement actif/passif non testé ne constitue-t-il pas une redondance fiable ? Citez trois éléments à vérifier.

## Partie 2 — Analyse et calcul (30 points)

### Exercice 2.1 — Budget et BDP (12 points)

Un flux traverse un lien 10 Gbit/s avec un RTT de 120 µs. Le budget de bout en bout est de 1 500 µs. Les mesures donnent un p50 de 780 µs et un p99 de 1 420 µs.

1. **(4 pts)** Calculez le BDP en octets et le nombre de paquets de 1 500 octets en vol. Quel buffer socket de départ proposez-vous ?
2. **(4 pts)** Le p99 est sous le budget de 80 µs. Quelle marge relative cela représente-t-il ? Pourquoi cette marge peut-elle être insuffisante en cas de rafale ?
3. **(4 pts)** Le buffer est porté à 10 × BDP et le p99 passe à 2 ms. Proposez une explication et une expérience pour la vérifier.

### Exercice 2.2 — Capacité poll-mode (10 points)

Un serveur dispose de 8 cœurs à 3,2 GHz. Un profil DPDK consomme 180 cycles par paquet ; un profil kernel en consomme 1 200. Le trafic cible est de 12 Mpps.

1. **(3 pts)** Calculez la capacité théorique par cœur pour chaque profil.
2. **(4 pts)** Combien de cœurs faut-il pour le trafic cible dans chaque cas ? Quelle marge gardez-vous ?
3. **(3 pts)** Citez trois raisons pour lesquelles la capacité réelle peut être inférieure au calcul.

### Exercice 2.3 — Horloges (8 points)

Une série d'offsets PTP (en µs) est relevée sur 60 s : `[10, 8, 6, 4, 2, 0, -2, -4]`. Le seuil d'alerte est de 1 ppm et l'offset maximal admissible est de 50 µs.

1. **(3 pts)** Calculez l'offset moyen, l'offset absolu maximal et la dérive en ppm.
2. **(3 pts)** Le statut doit-il être OK ou ALERTE ? Justifiez.
3. **(2 pts)** Que se passe-t-il si le grandmaster disparaît pendant 10 minutes ? Quel comportement recommandez-vous ?

## Partie 3 — Études de cas (40 points)

### Cas 1 — La passerelle qui « perd des ticks » (20 points)

Une passerelle de market data reçoit un flux multicast. Les compteurs NIC ne montrent aucun drop, mais l'application détecte des gaps de séquence de plus en plus fréquents aux heures de pointe. Le CPU total est à 55 %, mais un cœur est à 100 % et les IRQ de la NIC sont concentrées sur ce cœur. Le p99 de traitement passe de 80 µs à 1,8 ms. Une capture permanente tourne sur le serveur. Le buffer socket a été augmenté récemment.

**Questions** :

1. **(6 pts)** Identifiez au moins cinq causes plausibles et classez-les.
2. **(7 pts)** Proposez un plan d'investigation avec les commandes et les précautions.
3. **(7 pts)** Proposez un plan de correction à court et moyen terme, avec les risques et le rollback.

### Cas 2 — Le bypass qui coûte plus qu'il ne rapporte (20 points)

Une équipe migre un service de market data vers DPDK pour gagner 30 µs. Après migration, la latence médiane baisse, mais le p99 se dégrade, l'observabilité devient difficile, l'équipe ne peut plus utiliser `tcpdump`, et une faille de sécurité est détectée dans un pilote. La direction demande de revenir en arrière mais le rollback n'a jamais été testé.

**Questions** :

1. **(5 pts)** Pourquoi la médiane peut-elle s'améliorer alors que le p99 se dégrade ?
2. **(5 pts)** Quels facteurs non fonctionnels ont été négligés ? Classez-les par impact.
3. **(5 pts)** Proposez un plan de retour arrière et de validation.
4. **(5 pts)** Rédigez cinq recommandations pour un futur projet de bypass.

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Diagnostic | Affirmations sans mécanisme | Mécanismes corrects, hypothèses claires | Hiérarchise, relie les couches, identifie les limites |
| Mesure | Aucune métrique ou métrique inadaptée | Métriques pertinentes, protocole simple | Protocole contrôlé, queues, biais, coût de l'outil |
| Correction | Solution unique non justifiée | Plusieurs options, arbitrages | Décision argumentée, risque, réversibilité, prévention |
| Sécurité | Ignorée | Mentionnée | Intégrée aux arbitrages, pas de raccourci dangereux |
| Communication | Confus | Claire | Synthétique, priorisée, actionnable |

> **Consigne de correction** : toute réponse qui propose une optimisation sans mesure, ou qui désactive une protection de sécurité sans analyse de risque documentée, ne peut pas obtenir la note maximale sur le critère concerné.

# Annexe A — Glossaire

| Terme | Définition opérationnelle |
|---|---|
| **AF_XDP** | Socket Linux exposant des rings de paquets à l'espace utilisateur via un pilote compatible, avec un compromis performance/intégration. |
| **BDP** | *Bandwidth-Delay Product* : bande passante × RTT ; quantité de données en vol pour remplir un lien. |
| **Busy polling** | Attente active d'un événement sans dormir, pour supprimer le coût de réveil et d'ordonnancement. |
| **Coalescing** | Regroupement de plusieurs paquets avant interruption ou traitement ; réduit les IRQ mais ajoute de la latence. |
| **Colocation** | Placement physique d'un serveur près de l'infrastructure de l'exchange pour réduire la propagation. |
| **Coordinated omission** | Biais de mesure où les requêtes retardées ou non envoyées ne sont pas comptées, ce qui flatte la distribution. |
| **CPU isolation** | Retrait de cœurs de l'ordonnanceur général (`isolcpus`, `nohz_full`) pour dédier du CPU au polling ou à l'application. |
| **DMA** | *Direct Memory Access* : transfert mémoire par la NIC sans intervention du CPU. |
| **DPDK** | *Data Plane Development Kit* : pilotes poll-mode et bibliothèques en espace utilisateur pour un traitement réseau très rapide. |
| **Dérive (drift)** | Variation lente de l'offset d'une horloge, souvent exprimée en ppm. |
| **eBPF** | Mécanisme kernel programmable pour l'observation, le filtrage et la politique réseau, avec vérification de sûreté. |
| **FIX** | Protocole texte standardisé pour les sessions d'ordres et d'exécution. |
| **GRO / GSO / TSO** | Mécanismes d'agrégation de segments réseau ; réduisent le coût par paquet mais peuvent modifier la visibilité et la latence. |
| **Huge page** | Page mémoire de grande taille (2 Mo ou 1 Go) réduisant la pression TLB. |
| **IOMMU** | Unité de traduction des adresses DMA ; isole les périphériques et permet le VFIO. |
| **IRQ** | Interruption matérielle ; son affinité détermine le CPU qui traite l'événement. |
| **Jitter** | Variation de la latence ou de l'offset autour de sa valeur attendue. |
| **Kernel bypass** | Traitement réseau en espace utilisateur contournant tout ou partie de la pile kernel. |
| **Kill switch** | Mécanisme applicatif qui arrête ou limite les ordres en cas d'incident. |
| **Loi de Little** | `L = λ × W` : nombre moyen d'éléments = débit × temps moyen dans le système. |
| **Multicast** | Diffusion d'un flux à plusieurs abonnés via un arbre de distribution. |
| **NAPI** | Mécanisme kernel alternant interruptions et polling pour traiter les paquets efficacement. |
| **NIC** | Carte réseau ; ses rings, queues, pilote et timestamping déterminent la latence d'ingestion. |
| **NUMA** | Architecture mémoire non uniforme ; les accès distants sont plus lents. |
| **Offset** | Écart entre une horloge locale et une référence. |
| **PCIe** | Bus reliant la NIC au CPU et à la mémoire ; sa génération et son placement comptent. |
| **Percentile** | Valeur sous laquelle se trouve un pourcentage donné des observations ; p99, p999 décrivent la queue. |
| **PHC** | *PTP Hardware Clock* : horloge matérielle de la NIC, utilisée pour l'horodatage précis. |
| **Poll-mode** | Mode où un cœur vérifie continuellement les descripteurs au lieu d'attendre une interruption. |
| **PTP** | *Precision Time Protocol* (IEEE 1588) : synchronisation fine des horloges sur un réseau local. |
| **RSS** | *Receive Side Scaling* : distribution matérielle des flux vers plusieurs queues via un hash. |
| **RPS / RFS / XPS** | Répartition software des paquets, localité applicative et sélection du CPU d'émission. |
| **RDMA** | Accès mémoire direct entre machines, faible latence et faible CPU ; RoCE est une variante Ethernet. |
| **Ring** | Buffer circulaire de descripteurs entre la NIC et le pilote. |
| **RTT** | *Round-Trip Time* : temps aller-retour d'un paquet. |
| **SO_BUSY_POLL** | Option socket de polling kernel borné pour réduire la latence de réveil. |
| **SO_TIMESTAMPING** | Option socket demandant des timestamps kernel ou matériels. |
| **Tail latency** | Latence des percentiles élevés (p99, p999), souvent déterminante pour l'expérience et le trading. |
| **TCP_NODELAY** | Option désactivant Nagle pour envoyer immédiatement les petits messages. |
| **TSC** | *Time Stamp Counter* : compteur de cycles CPU, utile pour mesurer avec précautions. |
| **VFIO** | Cadre Linux d'accès direct à un périphérique depuis l'espace utilisateur, protégé par l'IOMMU. |
| **XDP** | Point de traitement eBPF très tôt dans la réception, avant la pile réseau. |
| **Zerocopy** | Techniques évitant certaines copies user/kernel, avec des compromis de complexité et de gain. |

# Annexe B — Checklists et modèles

## B.1 Audit d'un serveur réseau à faible latence

**Matériel et firmware**

- [ ] Modèle CPU, sockets, cœurs/threads, SMT, microcode, topologie NUMA.
- [ ] NIC : modèle, firmware, pilote, génération PCIe, slot, nœud NUMA.
- [ ] Mémoire : canaux peuplés, vitesse, ECC, quantité, alignement.
- [ ] BIOS/UEFI : profil performance, C-states, turbo, VT-d/IOMMU, Secure Boot.
- [ ] Switches : modèle, firmware, buffers, QoS, PTP transparent clock.
- [ ] Alimentation et refroidissement : redondance, température, throttling.

**Noyau et réseau**

- [ ] `/proc/cmdline` : `isolcpus`, `nohz_full`, `rcu_nocbs`, `irqaffinity`, `intel_pstate`.
- [ ] Governor, EPP, fréquence observée sous charge, C-states.
- [ ] Affinité des IRQ NIC, stockage, timers ; `irqbalance` maîtrisé.
- [ ] Rings RX/TX, drops, erreurs, pause frames, coalescing.
- [ ] RSS/RPS/RFS/XPS, nombre de queues, répartition par cœur.
- [ ] `tcp_rmem`/`tcp_wmem`, `rmem_max`, `wmem_max`, BDP, retransmissions.
- [ ] Hugepages, THP, `mlock`, swap, `numa_balancing`.
- [ ] Horloge : PTP/NTP, sources, offset, dérive, timestamping NIC.

**Application**

- [ ] Threads épinglés, priorités, ordonnancement, mémoire verrouillée.
- [ ] Buffers pré-alloués, placement NUMA, absence d'allocation dans le hot path.
- [ ] Files bornées, backpressure, gestion des gaps et des erreurs.
- [ ] Options socket critiques, horodatage, pacing, journalisation asynchrone.
- [ ] Métriques exposées, seuils, captures déclenchées, kill switch.
- [ ] Version du binaire et de la configuration, procédure de rollback.

## B.2 Checklist de déploiement

- [ ] Binaire reproductible, empreinte publiée, dépendances vérifiées.
- [ ] Configuration versionnée et validée sur un environnement de référence.
- [ ] Firmware et BIOS identiques à la référence testée, ou écart documenté.
- [ ] NIC, queues, IRQ, NUMA, hugepages et horloge vérifiés après démarrage.
- [ ] Supervision branchée : latence, drops, offsets, files, sessions, erreurs.
- [ ] Test de charge courte et test de basculement avant ouverture.
- [ ] Rollback prêt et testé : version précédente, configuration, données.
- [ ] Fenêtre, communication, responsabilités et critères d'arrêt définis.

## B.3 Runbook d'incident « latence réseau »

1. **Qualifier** : depuis quand, quel flux, quel percentile, quel impact, quels changements récents.
2. **Sécuriser** : kill switch si nécessaire, préserver les journaux, éviter les captures lourdes non bornées.
3. **Collecter** : compteurs NIC/kernel, `ss -ti`, `/proc/interrupts`, `perf stat` court, offset PTP, état des switches.
4. **Localiser** : réseau, NIC/PCIe, IRQ/ordonnanceur, mémoire/NUMA, application, horloge, mesure biaisée.
5. **Tester une hypothèse** : un changement à la fois, comparer à une baseline, mesurer le p99 et les drops.
6. **Corriger ou mitiger** : rollback, ajustement de configuration, redémarrage contrôlé, routage de secours.
7. **Clore** : cause racine, chronologie, impact, actions, prévention, mise à jour du runbook.

## B.4 Modèle de rapport de mesure

```text
Titre :
Date / auteur / commit :
Question :
Hypothèse :

Environnement
- CPU, microcode, BIOS, noyau, NIC, firmware, pilote
- Topologie NUMA, SMT, PCIe, switches
- Configuration : isolcpus, nohz_full, IRQ, rings, coalescing, PTP

Charge
- Type de trafic, taille des messages, débit moyen/pointe, rafales
- Durée, warm-up, nombre de runs, générateur

Protocole
- Points de mesure, horloge, timestamping, ordre des variantes
- Outils et surcoût estimé

Résultats
- p50, p95, p99, p999, max par étage et de bout en bout
- Débit, drops, retransmissions, occupation des files
- CPU, fréquence, température, offsets PTP

Interprétation
- Gain/perte, variance run-to-run, limites, risques
- Décision et prochaine expérience
```

# Annexe C — Bibliographie et sources

## Documents techniques

- Documentation du noyau Linux, section networking : `https://docs.kernel.org/networking/`.
- AF_XDP : `https://docs.kernel.org/networking/af_xdp.html`.
- DPDK, documentation et guides : `https://doc.dpdk.org/`.
- `linuxptp` et PTP : `https://linuxptp.sourceforge.net/`.
- eBPF et XDP : `https://docs.ebpf.io/` et `https://www.iovisor.org/technology/xdp`.
- `ethtool`, `iproute2`, `perf` : pages de manuel et documentation des projets.
- FIX Trading Community : `https://www.fixtrading.org/`.
- IEEE 1588 (PTP) : norme et documentation IEEE.
- Prometheus et OpenTelemetry : `https://prometheus.io/docs/` et `https://opentelemetry.io/docs/`.
- Cloudflare, « The quantum of latency » et articles sur la queue ; Netflix Tech Blog sur la tail latency.

## Livres

- Brendan Gregg, *Systems Performance: Enterprise and the Cloud*, 2e édition.
- Brendan Gregg, *BPF Performance Tools*.
- W. Richard Stevens, *UNIX Network Programming, Volume 1*.
- Andrew S. Tanenbaum et David J. Wetherall, *Computer Networks*.
- Raj Jain, *The Art of Computer Systems Performance Analysis*.
- Gil Tene, travaux et conférences sur la mesure de latence et la coordinated omission.
- Martin Thompson, articles sur la faible latence et les files concurrentes.

## Outils à installer dans un laboratoire

```bash
sudo apt install ethtool iproute2 tcpdump tshark linux-tools-common \
  linux-tools-generic bpftrace trace-cmd numactl hwloc linuxptp
```

Pour DPDK, AF_XDP et RDMA, suivez les guides officiels et vérifiez la compatibilité de la NIC, du firmware et du noyau. Ne testez jamais un bypass ou un changement de pilote sur une machine de production sans console et rollback.

## Pour aller plus loin

- Lire les compteurs et les traces avant d'optimiser.
- Reproduire les benchmarks avec le même matériel, le même noyau et la même charge.
- Étudier les post-mortems publics d'incidents réseau et de trading.
- Comparer les architectures kernel, AF_XDP, DPDK et RDMA sur un cas réel, avec un budget de latence et des critères de sécurité.

# Annexe D — Aide-mémoire commandes et code

## D.1 Inventaire réseau

```bash
ip -br link
ip -br addr
ethtool -i eth0
ethtool -g eth0
ethtool -c eth0
ethtool -l eth0
ethtool -S eth0
ethtool -T eth0
cat /sys/class/net/eth0/device/numa_node
cat /proc/interrupts | grep eth0
ls /sys/class/net/eth0/queues/
```

## D.2 Diagnostic et performance

```bash
ss -ti
nstat -az
tcpdump -i eth0 -nn -tttt -c 500 'udp port 12345'
tshark -i eth0 -f 'tcp port 4001' -T fields -e frame.time_epoch -e tcp.seq
perf stat -a -- sleep 5
perf top
perf record -g -p <pid> -- sleep 10
bpftrace -e 'tracepoint:syscalls:sys_enter_recvfrom { @[pid] = count(); }'
trace-cmd record -p function_graph -l tcp_recvmsg -- sleep 5
```

## D.3 Horloge et PTP

```bash
timedatectl
chronyc tracking
chronyc sources -v
pmc -u -b 0 'GET TIME_STATUS_NP'
ptp4l -i eth0 -m -s
phc2sys -s eth0 -c CLOCK_REALTIME -m
```

## D.4 Calculs utiles en Python

```python
from __future__ import annotations

import math


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]


def bdp_bytes(bandwidth_gbps: float, rtt_us: float) -> int:
    return int(bandwidth_gbps * 1_000_000_000 / 8 * rtt_us / 1_000_000)


def wait_p99_us(service_us: float, rho: float) -> float:
    mu = 1_000_000 / service_us
    return math.log(100 * rho) / (mu - rho * mu)


print(percentile([10, 20, 30, 40], 95))
print(bdp_bytes(10, 80))
print(round(wait_p99_us(6, 0.8), 1))
```

## D.5 Réglages à vérifier avant de changer

- `net.core.rmem_max`, `net.core.wmem_max`, `net.ipv4.tcp_rmem`, `net.ipv4.tcp_wmem`.
- `net.core.netdev_max_backlog`, `net.core.netdev_budget`, `net.core.netdev_budget_usecs`.
- `net.ipv4.tcp_congestion_control`, `net.ipv4.tcp_no_metrics_save`.
- Affinité des IRQ, `irqbalance`, `isolcpus`, `nohz_full`, `rcu_nocbs`.
- Rings NIC, coalescing, RSS, RPS/RFS/XPS.
- Hugepages, THP, `mlock`, `swappiness`, `numa_balancing`.

## D.6 Squelette d'un audit reproductible

```text
1. Relever la configuration (uname, ethtool, sysctl, /proc/cmdline, firmware).
2. Mesurer une baseline pendant une durée définie, sans capture lourde.
3. Formuler une hypothèse unique et la tester sur une machine de référence.
4. Comparer p50/p99/p999, drops, CPU, fréquence, horloge, variance.
5. Documenter le changement, le résultat, les limites et le rollback.
6. Mettre à jour le runbook et les seuils d'alerte.
```

# Annexe E — Corrigés des TP, ateliers et examen

## E.1 TP 1 — Budget et percentiles

Sortie attendue :

```text
n=12 p50=810 p95=1200 p99=1200 max=1200
budget_us=1500 reste_us=300 marge_pct=20.0
verdict=OK
```

Le p99 est plus utile qu'une moyenne car il décrit la queue. Une moyenne de 810 µs peut cacher 1 % de messages à 1 200 µs. Un p999 et un compteur de dépassements complètent l'analyse ; avec 12 échantillons, le p999 n'a pas de sens statistique. Un budget doit être versionné et accompagné de la méthode de percentile, de la fenêtre et du point de mesure.

## E.2 TP 2 — Audit RSS, IRQ

Sortie attendue :

```text
total_paquets=2580000 cpus_utilises=3/8
par_cpu={0: 2350000, 2: 120000, 3: 110000}
cpu_chaud=0 desequilibre_pct=95.3
cible_par_cpu=322500
affinite_proposee={'eth0-TxRx-0': 0, 'eth0-TxRx-1': 1, 'eth0-TxRx-2': 2, 'eth0-TxRx-3': 3}
```

Deux queues sur le même CPU créent un déséquilibre même si la NIC a quatre queues : RSS choisit la queue, mais l'affinité des IRQ décide du CPU. Une politique raisonnable réserve des cœurs aux IRQ, un ou deux au polling, et place l'application sur des cœurs isolés, avec une NUMA cohérente. Les drops avec CPU à 40 % peuvent venir d'un ring trop petit, d'une rafale, de pause frames ou d'un NAPI mal réglé.

## E.3 TP 3 — BDP et buffers

Sortie attendue :

```text
colo: bdp_bytes=100000 buffer_bytes=200000 paquets_en_vol=67
wan: bdp_bytes=3125000 buffer_bytes=6250000 paquets_en_vol=2084
```

Le buffer de 2 × BDP est un point de départ, pas une règle : il doit être partagé entre flux, cohérent avec la fenêtre TCP et les rings, et ne pas créer de bufferbloat. Un buffer trop grand ajoute de la latence de queue et masque la congestion. Pour un ordre de 200 octets, `TCP_NODELAY` et un buffer borné sont pertinents ; l'horodatage doit être vérifié avec `ethtool -T`.

## E.4 TP 4 — Capacité poll-mode

Sortie attendue :

```text
kernel: pps_par_coeur=2.67M coeurs_necessaires=6 utilisation=65.6%
af_xdp: pps_par_coeur=9.14M coeurs_necessaires=2 utilisation=19.1%
dpdk: pps_par_coeur=17.78M coeurs_necessaires=1 utilisation=9.8%
```

Le profil kernel inclut interruptions, copies, pile réseau et changements de contexte. Le bypass supprime une partie de ces coûts mais déplace la complexité vers l'application. La capacité réelle peut être inférieure à cause des accès mémoire, du PCIe, des batches, du parsing, des drops et de la NUMA. Gardez toujours des cœurs de réserve et un plan d'observabilité.

## E.5 TP 5 — Offsets et dérive

Sortie attendue :

```text
n=8 mean_us=3.0 max_abs_us=12 derive_ppm=-0.30 statut=OK
```

Une dérive de 1 ppm vaut 1 µs/s, soit 3,6 ms/h ; quelques ppm suffisent à fausser une mesure horaire. Pour une latence d'ingestion, comparez des timestamps du même domaine ou convertissez-les explicitement. Si le grandmaster disparaît, passez en holdover, alertez, surveillez la dérive et suspendez les décisions si l'offset dépasse le seuil métier.

## E.6 TP 6 — Capacité et latence de queue

Sortie attendue :

```text
rho=0.50 lambda_pps=83,333 attente_p99_us=46.9 statut=OK
rho=0.70 lambda_pps=116,667 attente_p99_us=85.0 statut=OK
rho=0.80 lambda_pps=133,333 attente_p99_us=131.5 statut=OK
rho=0.90 lambda_pps=150,000 attente_p99_us=270.0 statut=DEPASSEMENT
rho=0.95 lambda_pps=158,333 attente_p99_us=546.5 statut=DEPASSEMENT
```

Avec un budget de 250 µs, la charge de 0,80 est la dernière à passer dans ce modèle. Il faut encore retirer une marge pour les rafales et les erreurs. Une file finie introduit des drops quand elle est pleine ; un benchmark en charge fermée peut sous-estimer la latence. En saturation, le système doit ralentir l'amont, borner les files et alerter, pas s'effondrer.

## E.7 Ateliers

### Atelier 6 — Trace synthétique

```text
paquets=10 gaps=[12, 11, 12, 15, 20, 25, 35, 50, 70]
gap_max_us=70 jitter_us=19.26 retards=[20, 25, 35, 50, 70]
sequences_manquantes=[(1007, 1007)]
diagnostic=gap de sequence
```

Un gap de séquence indique une perte ou un saut de traitement ; l'application doit détecter, journaliser et récupérer via snapshot/replay. Une arrivée tardive peut être tolérable si la décision n'est pas prise sur une donnée périmée. Vérifiez les timestamps matériels, les drops NIC, les IRQ et la charge du cœur avant d'accuser le réseau.

### Atelier 7 — Audit de conception

```text
constats=7 bdp_bytes=100000
- NUMA: NIC et application sur des noeuds differents
- IRQ: interruption sur un coeur applicatif critique
- Redondance: NIC ou switch unique
- Temps: source PTP unique
- Observabilite: capture permanente couteuse
- Securite: firewall stateful sur le chemin critique
- Buffer: surdimensionne par rapport au BDP
```

Priorisez la redondance, le temps et l'isolation ; un firewall stateful peut être déporté hors du chemin critique avec une politique adaptée. Testez le basculement et le rollback avant de considérer la conception comme validée.

### Atelier 8 — Durcissement

```text
[haute] IOMMU desactive avec acces direct au peripherique
[haute] application en root
[haute] kill switch non teste
[haute] secrets dans l'environnement
[moyenne] dependances non epinglees
[moyenne] journal d'audit synchrone sur le chemin critique
[moyenne] seccomp absent
total=7
```

Remédiations : utilisateur dédié et capabilities minimales, IOMMU si VFIO, secrets dans un coffre, journalisation asynchrone bornée, dépendances épinglées et kill switch testé hors production. Le chiffrement et le durcissement doivent être mesurés, pas supposés gratuits.

### Atelier 10 — Validation finale

```text
latence=OK
drops=OK
horloge=OK
basculement=OK
rollback=OK
securite=OK
runbook=OK
marge=OK
verdict=PRET
```

Un p99 sous budget ne suffit pas : il faut aussi zéro drop sur la durée définie, un offset PTP sous seuil, un basculement et un rollback testés, une revue sécurité sans constat bloquant et un runbook complet. Le verdict doit être confirmé par une revue humaine.

## E.8 Corrigé de l'examen

### Partie 1 — Éléments de réponse

1. Une moyenne basse cache une queue ; un p99 de 5 ms signifie que 1 % des ordres sont très lents. Suivez p99/p999, le taux de dépassement, les drops, le jitter et la latence par étage.
2. RSS distribue côté NIC ; RPS le fait en software ; RFS ajoute la localité applicative ; XPS choisit le CPU d'émission. Utilisez-les selon le matériel et le profil de flux.
3. Le coalescing regroupe les paquets et réduit les IRQ, mais retarde le premier paquet. Mesurez p50/p99 avec et sans, à charge égale, et vérifiez les drops et le CPU.
4. Un buffer trop grand crée de la latence de queue et peut masquer la congestion. Mesurez l'occupation, les drops, `ss -ti`, et comparez plusieurs tailles à charge contrôlée.
5. AF_XDP : bon compromis, intégration kernel ; DPDK : très performant mais complexe et moins observable ; RDMA : latence très faible, configuration et sécurité plus délicates.
6. Le timestamp matériel date au plus près de la NIC et évite le réveil, les copies et l'ordonnanceur. Il faut une NIC/pilote compatible, `SO_TIMESTAMPING`, une conversion vers l'horloge applicative et une synchronisation PTP.
7. Offset = écart instantané ; dérive = variation lente ; jitter = variation rapide. Un offset constant est facile à corriger ; une dérive fausse les mesures longues ; un jitter élevé crée des pics.
8. Une capture permanente coûte du CPU, du disque et expose des données. Préférez des compteurs, des traces déclenchées, un snaplen réduit et une capture bornée avec accès contrôlé.
9. Causes : perte dans le switch, gap de séquence, filtrage, buffer applicatif, déséquencement, ou capture incomplète. Vérifiez les compteurs NIC/switch, les séquences, les logs et la charge.
10. Un basculement non testé peut perdre les sessions, hasher sur le mauvais lien ou ne pas converger. Vérifiez les timeouts, l'état des sessions, le hash de bonding, les routes et le temps de convergence.

### Partie 2 — Calculs

**2.1** BDP = `10e9/8 × 120e-6 = 150 000` octets ; `150 000/1500 = 100` paquets. Buffer de départ : 300 000 octets (2 × BDP). Marge : `(1500-1420)/1500 = 5,33 %`, insuffisante pour une rafale ou un changement de charge. Un buffer à 10 × BDP peut créer du bufferbloat ; testez 2 × BDP, mesurez la queue et vérifiez le switch et le qdisc.

**2.2** DPDK : `3,2e9/180 = 17,78 Mpps` par cœur ; kernel : `3,2e9/1200 = 2,67 Mpps`. Pour 12 Mpps : DPDK 1 cœur, kernel 5 cœurs. Gardez au moins un cœur de réserve et testez la capacité réelle. Les écarts viennent de la mémoire, du PCIe, des batches, du parsing, des drops et de la NUMA.

**2.3** Moyenne = `(10+8+6+4+2+0-2-4)/8 = 3 µs` ; max absolu = 10 µs ; dérive = `(-4-10)/60 = -0,233 ppm`. Statut OK car `0,233 < 1` et `10 < 50`. Si le grandmaster disparaît 10 minutes, passez en holdover, alertez, surveillez la dérive et suspendez les décisions si l'offset dépasse le seuil.

### Partie 3 — Études de cas

**Cas 1** : causes probables : IRQ concentrées sur un cœur déjà chargé, ring/queue mal réglé, buffer socket trop grand, capture permanente, coalescing, NUMA, switch saturé, gap multicast. Plan : vérifier `/proc/interrupts`, `ethtool -S`, `ss -ti`, les compteurs du switch, l'offset PTP, la charge par cœur, puis tester un changement à la fois. Corrections : répartir les IRQ, isoler les cœurs, réduire la capture, ajuster les buffers/rings, ajouter une récupération de gap, tester le rollback.

**Cas 2** : la médiane peut baisser car le chemin moyen est plus court, tandis que le p99 se dégrade à cause des batches, de la mémoire, des drops, des queues ou d'un cœur saturé. Les facteurs négligés sont l'observabilité, la sécurité, la maintenance, la compatibilité, le rollback et les compétences. Plan de retour : geler les changements, restaurer la version précédente, vérifier les sessions et les flux, comparer les métriques, documenter l'incident. Recommandations : budget de latence, benchmark réaliste, observabilité dès la conception, revue sécurité, rollback testé et formation.
