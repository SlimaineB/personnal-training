# Annexe D : Aide-mémoire commandes et code

<!-- ESSENTIEL:DEBUT -->
## En bref

import math def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]

## Parcours du chapitre

- D.1 Inventaire réseau
- D.2 Diagnostic et performance
- D.3 Horloge et PTP
- D.4 Calculs utiles en Python
- D.5 Réglages à vérifier avant de changer
- D.6 Squelette d'un audit reproductible
- D.7 Cœurs, IRQ, NUMA et ordonnancement
- D.8 Capture bornée et diagnostic approfondi
- D.9 Vérifier le durcissement et l'isolation
- D.10 Calculs complémentaires
- D.11 Tuning Linux réseau : lire, régler, vérifier
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## D.1 Inventaire réseau

```bash
ip -br link
ip -br addr
ip -s link show eth0
ethtool -i eth0
ethtool -g eth0
ethtool -c eth0
ethtool -l eth0
ethtool -S eth0
ethtool -T eth0
cat /sys/class/net/eth0/device/numa_node
cat /proc/interrupts | grep eth0
ls /sys/class/net/eth0/queues/
cat /proc/net/softnet_stat
cat /proc/net/sockstat
ss -tm
tc qdisc show dev eth0
tc -s qdisc show dev eth0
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

- `net.core.rmem_max`, `net.core.wmem_max`, `net.ipv4.tcp_rmem`, `net.ipv4.tcp_wmem`, `tcp_moderate_rcvbuf`.
- `net.core.netdev_max_backlog`, `net.core.netdev_budget`, `net.core.netdev_budget_usecs`, `net.core.dev_weight`.
- `net.ipv4.tcp_congestion_control`, `net.ipv4.tcp_no_metrics_save`, `net.ipv4.tcp_slow_start_after_idle`.
- `net.core.default_qdisc`, `txqueuelen`, qdisc racine et ingress de chaque interface.
- `net.core.rps_sock_flow_entries`, `rps_flow_cnt`, `rps_cpus`, `xps_cpus`.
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

## D.11 Tuning Linux réseau : lire, régler, vérifier

Cette annexe est un aide-mémoire inspiré des guides de référence sur les paramètres réseau de Linux (voir annexe C). Elle complète les modules 2, 3 et 6 : l'ordre de lecture d'un problème, les paramètres les plus utiles, les commandes pour les appliquer et les pièges qui font perdre du temps.

### D.11.1 Lire l'état avant de régler

| Fichier / outil | Ce qu'il montre | Signature utile |
|---|---|---|
| `/proc/net/softnet_stat` | Une ligne par CPU, colonnes en **hexadécimal** : paquets traités, `dropped` (backlog plein), `time_squeeze` (budget NAPI épuisé), `cpu_collision`, `received_rps`, `flow_limit_count` | `dropped` ou `time_squeeze` qui croissent pendant une rafale |
| `/proc/net/sockstat` | Sockets et mémoire par protocole : `inuse`, `orphan`, `tw`, `alloc`, `mem` (en pages, somme des `sk_buff->truesize`) | `mem` qui grimpe sans hausse de sockets, `orphan`/`tw` anormaux |
| `ss -tm` (`-t` TCP, `-m` mémoire) | Par socket : `skmem:(r,rb,t,tb,f,w,o,bl,d)`, alloué/plafond réception et émission, `w` en attente d'émission, `bl` backlog socket, `d` drops avant démultiplexage | `Recv-Q` qui ne redescend pas, `w` élevé, `d` > 0 |
| `/proc/softirqs` | Compteurs `NET_RX` / `NET_TX` par CPU | Déséquilibre entre cœurs, croissance d'un seul cœur |
| `/proc/interrupts` | IRQ par vecteur MSI-X et par CPU | Toutes les IRQ sur CPU 0, une file qui absorbe tout |
| `ethtool -S <if>` | Compteurs du pilote : ring, drops, pauses, erreurs | `rx_out_of_buffer`, `rx_missed_errors`, `rx_no_buffer_count`, `tx_timeout` |
| `tc -s qdisc show dev <if>` | Discipline, backlogs, drops, overlimits, requeues | `backlog` et `dropped` qui augmentent côté émission |
| `ip -s link show <if>` | Compteurs agrégés RX/TX, erreurs, drops | Écart entre compteurs NIC et compteurs kernel |
| `nstat -az`, `netstat -s` | Compteurs TCP/UDP/IP du noyau | `RcvbufErrors`, `ListenDrops`, `RetransSegs`, `TCPTimeouts` |

Deux réflexes : (1) ce sont des **compteurs croissants**, comparez des deltas sur une durée et corrélés au débit ; (2) un drop peut naître à quatre endroits différents (ring NIC, backlog softnet, file d'émission/qdisc, buffer socket) et les remédiations n'ont rien à voir. Suivez le chemin dans l'ordre : NIC (`ethtool -S`) → NAPI/softnet (`softnet_stat`, `softirqs`) → socket (`sockstat`, `ss -tm`, `nstat`) → application (temps de lecture, files internes).

### D.11.2 Paramètres noyau de réception et de transmission

| Paramètre (`sysctl -n`) | Rôle | Défaut indicatif | Quand y toucher / piège |
|---|---|---|---|
| `net.core.netdev_budget` | Paquets max traités par cycle NAPI/softirq (tous devices) | 300 | À augmenter seulement si `time_squeeze` croît ; un budget trop haut retarde les tâches normales |
| `net.core.netdev_budget_usecs` | Temps max (µs) d'un cycle NAPI | Variable selon noyau/distribution (souvent 2 000 à 8 000) | Même logique que `netdev_budget` ; lire la valeur réelle avec `sysctl -n` |
| `net.core.dev_weight` | Paquets max par appel du poll NAPI, **par CPU** (un paquet GRO compte pour 1) | 64 | Augmenter pour un flux de petits paquets ; plus de temps en softirq par passage |
| `net.core.netdev_max_backlog` | Taille du backlog d'entrée **par CPU** | 1 000 en amont, souvent relevé par la distribution | Drops = colonne 2 de `softnet_stat` ; files plus longues = latence de queue |
| `net.core.rps_sock_flow_entries` | Taille globale de la table RFS (flux → CPU applicatif) | 0 | Nécessite RPS ; dimensionner au nombre de flux actifs (souvent 32 768) |
| `net.core.default_qdisc` | Discipline par défaut des **nouveaux** périphériques | `pfifo_fast` en amont, `fq_codel` sur beaucoup de distributions | Ne remplace pas le qdisc d'une interface déjà en service : utiliser `tc qdisc replace` |
| `net.core.rmem_max` / `wmem_max` | Plafond des buffers socket (hors autotuning TCP) | ~208–256 Ko selon distribution | Nécessaire pour un gros BDP ; trop haut favorise le bufferbloat |
| `net.ipv4.tcp_rmem` / `tcp_wmem` | Triple `min default max` des buffers TCP, autotunés | `tcp_rmem` ~4 Ko / 128 Ko / 6 Mo ; `tcp_wmem` ~4 Ko / 16 Ko / 4 Mo | Cohérent avec le BDP ; `SO_RCVBUF`/`SO_SNDBUF` désactivent l'autotuning de la socket |
| `net.ipv4.tcp_moderate_rcvbuf` | Autotuning de la fenêtre de réception | 1 | Laisser à 1 sauf profil fixe explicitement testé |
| `net.ipv4.tcp_congestion_control` | Algorithme de congestion par défaut | `cubic` (souvent) | `bbr` pour un WAN avec pertes, à valider sous charge ; vérifier aussi `tcp_available_congestion_control` |
| `net.ipv4.tcp_limit_output_bytes` | TSQ : octets d'un socket en attente dans qdisc + driver | ~1 Mo | Baisser pour la latence d'émission (dizaines de Ko), surveiller le débit mono-flux |
| `net.ipv4.tcp_notsent_lowat` / `TCP_NOTSENT_LOWAT` | Octets non envoyés gardés dans la socket | Défaut élevé | Borne la file applicative ; peut bloquer `send()` plus tôt |
| `net.ipv4.tcp_slow_start_after_idle` | Remet `cwnd` à l'état initial après inactivité | 1 | Mettre à 0 pour un flux d'ordres intermittent, après mesure |
| `net.ipv4.tcp_no_metrics_save` | Ne pas réutiliser les métriques des anciennes connexions | 0 | Évite un `cwnd` hérité d'un incident ; coût : réapprentissage |
| `net.core.somaxconn` / `net.ipv4.tcp_max_syn_backlog` | Files d'écoute `accept` / `SYN` | 4096 / 1024 selon noyau | À coupler avec un `accept()` rapide ; `ListenOverflows` dans `nstat -az` |

Appliquez les changements **de façon persistante et versionnée** : un fichier dans `/etc/sysctl.d/99-reseau.conf`, puis `sysctl --system` (ou `sysctl -p fichier`). `sysctl -w` est temporaire et disparaît au redémarrage ; les paramètres par namespace réseau doivent être vérifiés depuis le namespace concerné. Vérifiez toujours la valeur **effective** (`sysctl -n`) et pas seulement le fichier de configuration.

### D.11.3 Réglages par interface : rings, coalescing, IRQ, RPS/RFS/XPS

```bash
# Rings : lire les maxima et l'état courant, puis agrandir (persistance via udev/systemd/networkd)
ethtool -g eth0
ethtool -G eth0 rx 4096 tx 4096

# Interrupt coalescence : lire, désactiver l'adaptatif, réduire la latence
ethtool -c eth0
ethtool -C eth0 adaptive-rx off rx-usecs 0 rx-frames 0

# Canaux et table RSS
ethtool -l eth0
ethtool -L eth0 combined 8
ethtool -x eth0
ethtool -X eth0 equal 8

# Affinité des IRQ (liste décimale de CPU ; smp_affinity est un masque hexadécimal)
grep -E 'eth0|mlx|ixgbe|ice' /proc/interrupts
cat /proc/irq/<N>/smp_affinity_list
echo 8 > /proc/irq/<N>/smp_affinity_list
# irqbalance peut défaire ce placement : l'arrêter ou bannir les IRQ concernées

# RPS (masque de CPU en hexadécimal : 4 = CPU 2), RFS, XPS
echo 4 > /sys/class/net/eth0/queues/rx-0/rps_cpus
echo 1024 > /sys/class/net/eth0/queues/rx-0/rps_flow_cnt
sysctl -w net.core.rps_sock_flow_entries=32768
echo 2 > /sys/class/net/eth0/queues/tx-0/xps_cpus
```

- **Rings** : agrandir surtout si des drops surviennent en rafale alors que le CPU suit ; un ring plus grand absorbe les bursts mais ajoute de la latence de queue.
- **Coalescing** : `rx-usecs 0`/`rx-frames 0` donne la latence minimale mais un maximum d'IRQ ; certains pilotes imposent un minimum ou ignorent certaines valeurs, relisez `ethtool -c` après écriture. Le réglage n'est pas forcément persistant après redémarrage ou rechargement du pilote.
- **IRQ** : une IRQ par file sur un cœur dédié du même nœud NUMA que la NIC ; au-delà de 32 cœurs, `smp_affinity` s'écrit en groupes de 32 bits séparés par des virgules, tandis que `smp_affinity_list` accepte une liste de CPU.
- **RPS/RFS** : RPS est un répartiteur logiciel qui coûte une IPI et un passage de `sk_buff` ; pour la latence, préférez RSS + affinité. RFS ne s'active qu'avec RPS et une table `rps_sock_flow_entries` non nulle ; le total des `rps_flow_cnt` par file doit rester cohérent avec cette table. XPS choisit la file Tx selon le cœur émetteur.

### D.11.4 Files d'attente d'entrée et de sortie : ingress qdisc, txqueuelen, qdisc

```bash
# Ingress : point d'accroche filtrage/policing avant la pile IP (pas une file d'attente)
tc qdisc add dev eth0 handle ffff: ingress
tc filter add dev eth0 parent ffff: protocol ip u32 match u32 0 0 \
  police rate 10gbit burst 100k drop flowid :1
tc -s qdisc show dev eth0 ingress

# Egress : longueur de file et discipline
ip link set dev eth0 txqueuelen 1000
tc qdisc replace dev eth0 root fq_codel
tc -s qdisc show dev eth0
sysctl net.core.default_qdisc
```

- L'**ingress qdisc** ne bufferise pas : elle sert à compter, filtrer, rediriger ou policer tôt. Un dépassement du policeur est un drop volontaire, pas une congestion.
- **`txqueuelen`** borne la file de l'interface ; un qdisc comme `fq_codel` ou `fq` peut avoir ses propres paramètres. Baisser `txqueuelen` réduit la latence de queue mais peut augmenter les drops si l'émetteur n'est pas cadencé (pacing, TSQ).
- **`default_qdisc`** n'agit qu'à la création des périphériques ; pour agir à chaud, `tc qdisc replace`. Vérifiez ce qui est réellement en place avec `tc qdisc show`.
- Pour la latence d'émission, `fq`/`fq_codel` avec pacing ou `etf`/`taprio` (TSN, `SO_TXTIME`) sont plus utiles qu'un gros `pfifo` : ils évitent d'empiler les rafales.

### D.11.5 Du socket à la carte : le spectre du traitement de paquets

| Chemin | Où le paquet est traité | Copie / coût | Dépendances et limites | Usage typique |
|---|---|---|---|---|
| Socket TCP/UDP | Pile noyau complète | Copies et changements de contexte | Rien de particulier | Applications standard, contrôle, management |
| `AF_PACKET` | Socket brute noyau (hooks avant la pile) | Copie par trame | `CAP_NET_RAW`, trafic visible par le noyau | Capture, filtrage, petits moteurs spécialisés |
| `PACKET_MMAP` | Anneau de trames partagé kernel/user | Réduit copies et appels système, mais reste dans le noyau | `AF_PACKET` v3, support pilote, taille de ring | Capture haut débit, `tcpdump`, flux market data |
| XDP | Très tôt dans le pilote (ou generic/offload) | Sans `sk_buff` en mode natif | Programme vérifié, pilote compatible, pas de TCP complet | Filtrage, DDoS, redirection, comptage |
| `AF_XDP` | Socket XDP + `UMEM` | Zero-copy si le pilote le supporte, sinon copie | Support pilote, gestion de l'UMEM, UDP/IP brut | Traitement user-space intégré au kernel |
| PF_RING | Module noyau + anneau partagé, variantes matérielles | Faible copie, polling | Module hors arbre selon version, support pilote/commercial | Capture et moteurs réseau historiques |
| DPDK | Pilote poll-mode entièrement user-space | Aucune copie kernel, CPU dédié à 100 % | NIC supportée, VFIO/IOMMU, tout à réécrire | Traitement à ultra-faible latence et très haut débit |
| RDMA/RoCE | Carte réseau écrit dans la mémoire distante | Contourne la pile des deux côtés | Réseau dédié, PFC/ECN, verbs, exploitation spécifique | Interconnexion HPC/trading à très faible latence |

Ce tableau est un **spectre**, pas un classement : plus on descend, plus on gagne en latence et en débit, plus on perd en simplicité, en observabilité et en sécurité. Le choix se fait par budget de latence et contraintes d'exploitation (module 4).

### D.11.6 Les pièges qui coûtent une session de tuning

- **Régler avant de mesurer** : sans baseline (p99, drops, CPU, débit), aucun changement n'est évaluable. Un `sysctl` appliqué pendant une session de trading n'a pas sa place.
- **Confondre les drops** : ring NIC (`ethtool -S`), backlog softnet (`softnet_stat` colonne 2), qdisc (`tc -s qdisc`), buffer socket (`sockstat`/`ss -tm`, `RcvbufErrors`) sont quatre problèmes distincts.
- **Lire des compteurs non normalisés** : `softnet_stat` est en hexadécimal, `sockstat mem` en pages, `skmem` en octets ; comparez des deltas au débit, pas une photo isolée.
- **Oublier la persistance** : `sysctl -w`, `ethtool -C/-G/-L`, `ip link set txqueuelen` et les réglages sysfs sont perdus au reboot ou au rechargement du pilote s'ils ne sont pas gérés par systemd/networkd/udev/init.
- **Empiler RPS/RFS par-dessus RSS** : coût d'IPI et de migration de `sk_buff` ; utile pour le débit multi-flux, souvent nuisible pour la latence d'un flux critique.
- **Désactiver `irqbalance` sans mapper les IRQ** : on concentre tout sur un cœur au lieu de répartir. Vérifiez le placement effectif dans `/proc/interrupts`.
- **Augmenter tous les buffers** : le bufferbloat déplace la perte en retard et fait exploser le p99 sous charge ; à l'inverse, un buffer trop petit plafonne le débit (BDP, fenêtre).
- **Ignorer NUMA et SMT** : une IRQ ou un buffer sur le mauvais nœud, ou un thread sur le sibling SMT d'un cœur chargé, annule le gain d'un réglage.
- **Modifier `default_qdisc` sans vérifier le qdisc actif** : la valeur ne s'applique qu'aux nouveaux devices ; contrôlez avec `tc qdisc show` et remplacez à chaud si nécessaire.
- **Croire qu'un bypass résout tout** : il déplace le coût vers l'application, l'isolation, l'observabilité et le cycle de vie des pilotes. Il se justifie par un budget chiffré, pas par un benchmark isolé.
<!-- DETAIL:FIN -->
