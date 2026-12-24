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
