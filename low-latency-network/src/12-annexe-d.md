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
    return math.log(100 * rho) / (mu - rho * mu) * 1_000_000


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

## D.7 Cœurs, IRQ, NUMA et ordonnancement

```bash
lscpu -e
lscpu | grep -E 'NUMA|Thread|Core|Socket'
numactl --hardware
cat /proc/cmdline
grep -E 'isolcpus|nohz_full|rcu_nocbs|intel_pstate' /proc/cmdline
cat /sys/devices/system/cpu/isolated
cat /sys/devices/system/cpu/nohz_full
ps -eLo pid,tid,psr,cls,rtprio,comm | grep -E '<app>|<irq>'
mpstat -P ALL 1
watch -n 1 cat /proc/interrupts
ethtool -l eth0
ethtool -x eth0
ethtool -X eth0 equal 4
ethtool -L eth0 combined 4
taskset -pc <pid>
chrt -p <pid>
numactl --cpunodebind=0 --membind=0 <commande>
```

Vérifiez la topologie avant de fixer les affinités : un cœur logique SMT ne doit pas être utilisé comme cœur dédié si le sibling travaille. Après changement d'affinité, mesurez les IRQ par cœur (`/proc/interrupts`), les drops et le p99 à charge égale. Ne modifiez pas `isolcpus`/`nohz_full` à chaud : planifiez un redémarrage et vérifiez que le système reste joignable et supervisé.

## D.8 Capture bornée et diagnostic approfondi

```bash
tcpdump -D
ip -s link show eth0
ethtool -S eth0 | grep -E 'drop|err|buffer|pause|discard'
ethtool -g eth0
ethtool -c eth0
ethtool -T eth0
ss -tin
cat /proc/net/softnet_stat
cat /proc/net/snmp
perf stat -e cycles,instructions,cache-misses,context-switches,cpu-migrations -p <pid> -- sleep 5
perf record -F 99 -g -p <pid> -- sleep 10
perf sched latency
bpftrace -e 'tracepoint:irq:softirq_entry { @[args->vec] = count(); }'
bpftrace -e 'kprobe:tcp_rcv_established { @[comm] = count(); }'
trace-cmd record -p function -l tcp_recvmsg -- sleep 5
```

Capture bornée avec filtre et rotation (adapter le débit et le disque) :

```text
tcpdump -i eth0 -nn -tttt -s 128 -B 131072 -C 100 -W 3 -G 60 \
  -w /data/captures/diag_%Y%m%d_%H%M%S.pcap \
  'host 10.20.0.5 and (udp port 12345 or tcp port 4001)'
```

Avant de lancer : vérifier l'espace libre, le disque dédié, le filtre, la durée, la source de timestamp et l'habilitation. Pendant : surveiller le taux d'écriture, les drops de capture et le CPU. Après : arrêter, chiffrer/limiter l'accès, analyser avec `tshark` sur des champs ciblés, puis supprimer selon la rétention. Pour un diagnostic de gaps, extraire les numéros de séquence et les timestamps plutôt que la charge utile complète.

## D.9 Vérifier le durcissement et l'isolation

```bash
getpcaps <pid>
cat /proc/<pid>/status | grep -E 'Uid|Gid|Cap|Seccomp|NoNewPrivs'
cat /proc/<pid>/attr/current
ls -l /proc/<pid>/fd
tr '\0' '\n' < /proc/<pid>/environ
systemd-analyze security <service>
dmesg | grep -i -E 'iommu|vfio|dmar'
ls /sys/kernel/iommu_groups/
findmnt -t tmpfs,devpts,sysfs,proc
ss -lntup
ip rule show
ip route show table all
nft list ruleset
auditctl -l
ausearch -m avc -ts recent
```

`systemd-analyze security` donne une vue indicative, pas une certification. Vérifiez manuellement que le processus n'a pas accès aux secrets des autres services, qu'il ne peut pas ouvrir de connexions sortantes non prévues, que les refus seccomp/AppArmor sont journalisés et que les volumes montés sont minimaux. Pour un composant VFIO/DPDK, vérifiez le groupe IOMMU, les hugepages, `memlock`, le pilote lié (`vfio-pci`) et l'absence de repli silencieux vers un chemin non isolé.

## D.10 Calculs complémentaires

```python
from __future__ import annotations


def blocking_probability(rho: float, k: int) -> float:
    if abs(rho - 1.0) < 1e-12:
        return 1 / (k + 1)
    return (1 - rho) * rho**k / (1 - rho ** (k + 1))


def drift_ppm(offset_start_us: float, offset_end_us: float, seconds: float) -> float:
    return (offset_end_us - offset_start_us) / seconds


def capture_gbps(pps: float, snaplen: int, overhead: int = 64) -> float:
    return pps * (snaplen + overhead) * 8 / 1_000_000_000


print(f"p_block_r095_k10={blocking_probability(0.95, 10):.4f}")
print(f"drift_ppm={drift_ppm(10.0, -4.0, 60.0):.3f}")
print(f"capture_gbps={capture_gbps(250_000, 128):.3f}")
```

Sortie attendue :

```text
p_block_r095_k10=0.0694
drift_ppm=-0.233
capture_gbps=0.384
```

Les formules sont des ordres de grandeur : la probabilité de blocage suppose Poisson et un service exponentiel ; la dérive en ppm se calcule sur l'évolution de l'offset, pas sur sa valeur absolue ; le débit de capture inclut un en-tête de capture forfaitaire à ajuster selon l'outil et le snaplen.
