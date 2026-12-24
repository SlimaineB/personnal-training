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
