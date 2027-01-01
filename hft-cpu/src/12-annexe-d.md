# Annexe D : Formulaire, ordres de grandeur et aide-mémoire

<!-- ESSENTIEL:DEBUT -->
## En bref

- **Latence d'un étage** : $\Delta t = t_{\text{sortie}} - t_{\text{entrée}}$, mesurée avec la même horloge ou des horloges synchronisées.
- **Débit** : $D = N / \Delta T$ ; pour une file, $D \le 1 / (t_{\text{prod}} + t_{\text{cons}})$ en pipeline strictement séquentiel, davantage avec parallélisme.
- **Cycles par accès** : $C = (\text{TSC}_{\text{fin}} - \text{TSC}_{\text{début}}) / N_{\text{accès}}$, à fréquence TSC connue et stable.
- **Part de messages perdus** : $(N_{\text{émis}} - N_{\text{reçus}}) / N_{\text{émis}}$, à surveiller en cas de rafale.
- **Portée TLB approximative** : $\text{entrées TLB} \times \text{taille de page}$.
- **Temps de propagation** : $t \approx d / v$ avec $v \approx c / n$ dans la fibre ($n \approx 1,47$, soit ≈ 204 000 km/s, ≈ 4,9 µs/km).
- **Little's law** : $L = \lambda W$ (nombre moyen dans le système = débit × temps de séjour), utile pour dimensionner les files et détecter l'accumulation.
- **Capacité d'un anneau** : avec des indices monotones, nombre d'éléments = `head - tail` ; libre = `N - (head - tail)`. Attention au mod 2^64 en théorie. **Topologie et matériel**

## Parcours du chapitre

- D.1 Ordres de grandeur (à vérifier sur votre matériel)
- D.2 Formules utiles
- D.3 Aide-mémoire des commandes
- D.4 Fichiers et paramètres clés
- D.5 Règles de décision rapides
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## D.1 Ordres de grandeur (à vérifier sur votre matériel)

| Élément | Ordre de grandeur | Remarque |
|---|---|---|
| Cycle CPU à 3 GHz | ≈ 0,33 ns | 1 µs ≈ 3 000 cycles |
| L1 data | 4-6 cycles | taille typique 32-64 Ko |
| L2 | 12-18 cycles | 0,5-2 Mo |
| L3 / LLC | 40-80 cycles | 16-128 Mo, partagée |
| DRAM locale | 80-130 ns | ≈ 200-400 cycles |
| DRAM distante (NUMA) | 130-250 ns | selon interconnect |
| Ligne de cache x86 | 64 octets | parfois secteurs de 32 |
| Page standard | 4 Ko | 64 lignes de cache |
| Huge page | 2 Mo / 1 Go | TLB et pagination |
| Portée TLB 4 Ko | quelques Mo | ~1 500-2 000 entrées STLB |
| Portée TLB 2 Mo | plusieurs Go | ~2 000 × 2 Mo |
| TLB miss + page walk | dizaines à centaines de cycles | selon localité des tables |
| Propagation fibre | ≈ 5 µs/km | aller simple, indice ~1,47 |
| Changement de contexte | ~1-5 µs | variable, mitigations comprises |
| Appel système simple | ~0,1-1 µs | variable, KPTI/spectre |
| Ping-pong entre cœurs | dizaines à centaines de ns | intra-socket vs inter-socket |

## D.2 Formules utiles

- **Latence d'un étage** : $\Delta t = t_{\text{sortie}} - t_{\text{entrée}}$, mesurée avec la même horloge ou des horloges synchronisées.
- **Débit** : $D = N / \Delta T$ ; pour une file, $D \le 1 / (t_{\text{prod}} + t_{\text{cons}})$ en pipeline strictement séquentiel, davantage avec parallélisme.
- **Cycles par accès** : $C = (\text{TSC}_{\text{fin}} - \text{TSC}_{\text{début}}) / N_{\text{accès}}$, à fréquence TSC connue et stable.
- **Part de messages perdus** : $(N_{\text{émis}} - N_{\text{reçus}}) / N_{\text{émis}}$, à surveiller en cas de rafale.
- **Portée TLB approximative** : $\text{entrées TLB} \times \text{taille de page}$.
- **Temps de propagation** : $t \approx d / v$ avec $v \approx c / n$ dans la fibre ($n \approx 1,47$, soit ≈ 204 000 km/s, ≈ 4,9 µs/km).
- **Little's law** : $L = \lambda W$ (nombre moyen dans le système = débit × temps de séjour), utile pour dimensionner les files et détecter l'accumulation.
- **Capacité d'un anneau** : avec des indices monotones, nombre d'éléments = `head - tail` ; libre = `N - (head - tail)`. Attention au mod 2^64 en théorie.

## D.3 Aide-mémoire des commandes

**Topologie et matériel**

```bash
lscpu; lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE; lscpu -C
numactl -H; numastat; numastat -m; numastat -p <pid>
lstopo-no-graphics 2>/dev/null || lstopo
lspci -vvv | grep -i -E 'ethernet|network|infiniband' -A3
ethtool -i <if>; ethtool -k <if>; ethtool -l <if>; ethtool -x <if>
dmidecode -t bios -t system -t memory   # root
cat /proc/cmdline; uname -a
grep -m1 'model name' /proc/cpuinfo; grep -m1 microcode /proc/cpuinfo
```

**Affinité et ordonnancement**

```bash
taskset -pc <pid>; taskset -c 4-7 ./app
chrt -f -p 80 <pid>; chrt -f 80 ./app
sched_setaffinity(pid, ...); pthread_setaffinity_np(...)
ps -eo pid,psr,cls,rtprio,pcpu,comm --sort=-rtprio
cat /sys/devices/system/cpu/cpu4/topology/thread_siblings_list
cat /sys/devices/system/cpu/isolated; cat /sys/devices/system/cpu/nohz_full
```

**Fréquence, énergie, thermique**

```bash
cpupower frequency-info; cpupower frequency-set -g performance
cpupower idle-info; cpupower monitor
cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | sort | uniq -c
cat /sys/devices/system/cpu/intel_pstate/no_turbo
cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference
turbostat --interval 1
cat /sys/class/thermal/thermal_zone*/temp
cat /sys/devices/system/cpu/cpu*/thermal_throttle/*_throttle_count
```

**Mémoire, NUMA, huge pages**

```bash
cat /proc/meminfo | grep -i -E 'mem|huge|swap'
cat /proc/sys/vm/overcommit_memory; cat /proc/sys/vm/swappiness
cat /proc/sys/kernel/numa_balancing
cat /sys/kernel/mm/transparent_hugepage/enabled; cat /sys/kernel/mm/transparent_hugepage/defrag
cat /proc/sys/vm/nr_hugepages; cat /proc/sys/vm/nr_overcommit_hugepages
grep -i huge /sys/devices/system/node/node*/meminfo
grep -E 'Vm|Hugetlb|AnonHuge|Rss' /proc/<pid>/smaps_rollup
cat /proc/<pid>/numa_maps
cat /proc/vmstat | grep -E 'thp_|compact|numa_|pgfault|pgmajfault'
```

**Interruptions et bruit**

```bash
cat /proc/interrupts; cat /proc/softirqs
cat /proc/irq/<n>/smp_affinity_list
systemctl status irqbalance
cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 60
trace-cmd record -e sched_switch -e sched_wakeup -e irq_handler_entry -e softirq_entry -- sleep 10
trace-cmd report
perf sched latency; perf sched timehist
```

**Mesure et profilage**

```bash
perf stat -e cycles,instructions,branches,branch-misses,cache-misses,LLC-load-misses,dTLB-load-misses,context-switches,cpu-migrations,page-faults -- taskset -c 4 ./app
perf record -F 999 -g --call-graph dwarf -- ./app; perf report --stdio
perf annotate --symbol=fn --stdio
perf c2c record -- ./app; perf c2c report --stdio
perf mem record -- ./app; perf mem report --stdio
strace -c -f ./app
bpftrace -e '...'
```

**Réseau et files**

```bash
ip -s link show <if>; ss -s; ss -tinp
ethtool -S <if> | head -50
cat /sys/class/net/<if>/queues/rx-*/rps_cpus; cat /sys/class/net/<if>/queues/tx-*/xps_cpus
sysctl net.core.busy_poll net.core.busy_read net.core.rmem_max net.core.wmem_max
```

**Sécurité et intégrité**

```bash
cat /sys/devices/system/cpu/vulnerabilities/*
dmesg -T | tail -50
journalctl -k --since '1 hour ago'
```

## D.4 Fichiers et paramètres clés

| Fichier / paramètre | Rôle |
|---|---|
| `/sys/devices/system/cpu/isolated` | CPU retirés de l'ordonnanceur général |
| `/sys/devices/system/cpu/nohz_full` | CPU en mode sans tick |
| `/sys/devices/system/cpu/cpu*/cpufreq/scaling_governor` | Governor de fréquence |
| `/sys/devices/system/cpu/intel_pstate/no_turbo` | Désactivation turbo Intel |
| `/sys/devices/system/cpu/cpu*/cpuidle/state*/` | États C et statistiques |
| `/sys/kernel/mm/transparent_hugepage/enabled` | Mode THP global |
| `/proc/sys/vm/nr_hugepages` | Pool de huge pages (ou par nœud) |
| `/proc/sys/kernel/numa_balancing` | Migration automatique NUMA |
| `/proc/sys/vm/swappiness` | Tendance au swap |
| `/proc/<pid>/smaps_rollup` | Résumé mémoire par mapping |
| `/proc/<pid>/numa_maps` | Placement NUMA détaillé |
| `/proc/interrupts`, `/proc/irq/*/smp_affinity_list` | IRQ et affinité |
| `/proc/vmstat` | Compteurs mémoire, THP, NUMA |
| `/sys/devices/system/cpu/vulnerabilities/` | Mitigations actives |

## D.5 Règles de décision rapides

- **Latence moyenne bonne, queue mauvaise** → chercher les événements périodiques/rares, l'isolation, les IRQ, la fréquence, la mémoire, la mesure (coordinated omission).
- **CPU bas mais latence haute** → attente (verrou, I/O, réveil, réseau) ou mauvaise mesure ; corréler scheduling/block/net.
- **Cache misses élevés** → vérifier la localité, la taille des structures, le false sharing (`perf c2c`), le prefetch, le THP/TLB.
- **TLB misses élevés** → huge pages, accès aléatoire, portée du TLB, first-touch NUMA.
- **Pics après démarrage** → défauts de page, allocations, compaction/khugepaged, warm-up incomplet.
- **Dégradation progressive** → fuite, fragmentation, fréquence/thermique, file qui grossit, logs.
- **Résultats instables** → bruit, ordonnancement des essais, charge de fond, hyperviseur ; randomiser et répéter.
<!-- DETAIL:FIN -->
