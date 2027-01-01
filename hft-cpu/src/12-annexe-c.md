# Annexe C : Bibliographie et sources primaires

<!-- ESSENTIEL:DEBUT -->
## En bref

Les sources primaires (manuels constructeurs, documentation du noyau, spécifications) priment sur les articles de blog, souvent datés ou simplifiés. Vérifiez toujours la version et la date. - **Intel 64 and IA-32 Architectures Software Developer's Manual** (SDM), volumes 3A/3B/3C : pagination, caches, cohérence, MSR, performances. Publication et mises à jour régulières sur le site Intel Developer.
- **Intel Intrinsics Guide** : référence des instructions SIMD et des intrinsics ; utile pour le prefetch, les stores non temporels, `rdtscp`.
- **AMD64 Architecture Programmer's Manual**, volumes 1-3 : architecture, pagination, caches, `MONITOR`/`MWAIT`, MSR ; les modes NPS et la topologie EPYC sont aussi documentés dans les guides de tuning AMD (EPYC Tuning Guide, selon génération).
- **ARM Architecture Reference Manual** et *Arm Neoverse* tuning guides, pour les architectures ARM et le modèle mémoire faible.
- **Documentation des cartes réseau** (Mellanox/NVIDIA ConnectX, Intel E810, Solarflare/Xilinx Onload) : timestamps matériels, RSS/RFS, SR-IOV, VFIO, modes de polling ; les manuels et release notes du pilote sont la référence.

## Parcours du chapitre

- Manuels et documentation constructeur
- Livres
- Documentation du noyau Linux et outils
- Modèle mémoire et langages
- Articles et conférences
- Normes, sécurité et conformité
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Les sources primaires (manuels constructeurs, documentation du noyau, spécifications) priment sur les articles de blog, souvent datés ou simplifiés. Vérifiez toujours la version et la date.

## Manuels et documentation constructeur

- **Intel 64 and IA-32 Architectures Software Developer's Manual** (SDM), volumes 3A/3B/3C : pagination, caches, cohérence, MSR, performances. Publication et mises à jour régulières sur le site Intel Developer.
- **Intel Intrinsics Guide** : référence des instructions SIMD et des intrinsics ; utile pour le prefetch, les stores non temporels, `rdtscp`.
- **AMD64 Architecture Programmer's Manual**, volumes 1-3 : architecture, pagination, caches, `MONITOR`/`MWAIT`, MSR ; les modes NPS et la topologie EPYC sont aussi documentés dans les guides de tuning AMD (EPYC Tuning Guide, selon génération).
- **ARM Architecture Reference Manual** et *Arm Neoverse* tuning guides, pour les architectures ARM et le modèle mémoire faible.
- **Documentation des cartes réseau** (Mellanox/NVIDIA ConnectX, Intel E810, Solarflare/Xilinx Onload) : timestamps matériels, RSS/RFS, SR-IOV, VFIO, modes de polling ; les manuels et release notes du pilote sont la référence.

## Livres

- **Brendan Gregg**, *Systems Performance: Enterprise and the Cloud*, 2e édition, Pearson, 2020. Méthodologie USE, CPU, mémoire, réseau, outils Linux, traces.
- **Brendan Gregg**, *BPF Performance Tools*, Addison-Wesley, 2019. `bpftrace`, eBPF, traçage en production.
- **Ulrich Drepper**, *What Every Programmer Should Know About Memory*, 2007. Référence classique sur la hiérarchie mémoire, caches, cohérence, prefetch ; certaines parties (matériel, coûts) ont évolué depuis, mais les mécanismes restent utiles.
- **Agner Fog**, manuels de microarchitecture, optimisation C++ et instruction tables (agner.org/optimize). Très détaillés sur les caches, le pipeline et les latences d'instructions.
- **Denis Bakhvalov**, *Performance Analysis and Tuning on Modern CPUs*, 2020 (édition en ligne). Méthodes top-down, compteurs, étude de cas.
- **Anthony Williams**, *C++ Concurrency in Action*, 2e édition, Manning, 2019. Modèle mémoire, atomics, files, conception concurrente.
- **Maurice Herlihy, Nir Shavit**, *The Art of Multiprocessor Programming* : verrous, files concurrentes, consensus, algorithmes sans verrou.
- **Paul McKenney**, *Is Parallel Programming Hard, And, If So, What Can You Do About It?* : RCU, mémoire, concurrence, gratuit en ligne.
- **Daniel P. Bovet, Marco Cesati**, *Understanding the Linux Kernel* (éditions anciennes) : pour les mécanismes de pagination et d'ordonnancement, à compléter par la documentation récente du noyau.
- **Martin Kleppmann**, *Designing Data-Intensive Applications* : pour le contexte système distribué, la cohérence et les compromis, en complément.

## Documentation du noyau Linux et outils

- **Documentation du noyau** (`docs.kernel.org`) : `admin-guide/`, `scheduler/`, `vm/`, `trace/`, `RCU/`, `cputopology`, `isolcpus`, `nohz_full`, `cgroup-v2`, `damon`, `mm/`.
- **Pages de manuel** (man7.org) : `perf`, `numactl`, `numastat`, `taskset`, `chrt`, `sched(7)`, `membarrier(2)`, `mbind(2)`, `set_mempolicy(2)`, `mlock(2)`, `madvise(2)`, `mmap(2)`, `perf_event_open(2)`, `io_uring(7)`.
- **perf wiki** : tutoriels, événements, exemples `perf stat`, `perf record`, `perf c2c`, `perf mem`.
- **`trace-cmd` et `ftrace`** : documentation du noyau et pages de manuel ; `Documentation/trace/`.
- **`bpftrace`** : repository et documentation officielle (bpftrace), exemples de one-liners.
- **`iptraf-ng`/`ethtool`/`iproute2`/`ss`** : pages de manuel et documentation des distributions.
- **systemd** : `systemd.resource-control(7)`, `systemd.exec(7)` pour `LimitMEMLOCK`, `CPUAffinity`, `AllowedCPUs`, cgroups.

## Modèle mémoire et langages

- **ISO/IEC 14882 (C++)**, chapitre *Multi-threaded executions and data races* et `atomics` ; brouillons publics sur `eel.is/c++draft`.
- **cppreference.com** : `std::memory_order`, `std::atomic`, `std::atomic_thread_fence`, `std::jthread`, `std::barrier`, `std::latch` ; références pratiques mais vérifier le standard applicable.
- **Programmation Linux** : `man 7 pthreads`, `pthread_setaffinity_np`, `pthread_attr_setinheritsched`, `sched_setattr`, `sched(7)` ; `seccomp`, capabilities, `prctl`, pour les aspects sécurité et privilèges.
- **Go, Java, Rust** : les modèles mémoire de ces langages (Rust `std::sync::atomic`, `Ordering` ; Java JMM ; Go memory model) ne se transposent pas directement au C++ ; lisez les spécifications du langage utilisé.

## Articles et conférences

- **Gil Tene**, *How NOT to Measure Latency* (talk et articles associés) : coordinated omission, percentiles, mesure de la queue.
- **Paul E. McKenney**, articles et talks sur RCU, `nohz_full`, le déterminisme Linux et *real-time*.
- **Andreia Oportot / équipes performance Intel et AMD**, *tuning guides* Serveur, publications sur les topologies NPS, le cache et les interconnexions.
- **Brendan Gregg**, site et blog (brendangregg.com) : méthodologie, outils, études de cas.
- **LWN.net** : articles de fond sur l'ordonnancement (EEVDF), la mémoire, les cgroups, les noyaux temps réel ; bonne source pour comprendre les évolutions.
- **Papers de microarchitecture** : actes ISCA/MICRO/HPCA sur les caches, le prefetch, les TLB et les interconnexions ; pour aller au-delà des manuels constructeurs.
- **Blogs de places de marché et de fournisseurs HFT** : à lire avec prudence (contexte commercial, versions, matériel) ; utiles pour des ordres de grandeur et des retours d'expérience.

## Normes, sécurité et conformité

- **NIST SP 800-53 / 800-190** (sécurité des systèmes et des conteneurs) pour le vocabulaire de conformité ; **CIS Benchmarks** pour Linux et Kubernetes.
- **Documentation des vulnérabilités CPU** : `/sys/devices/system/cpu/vulnerabilities/`, notes constructeurs et noyau (Spectre/Meltdown, MDS, L1TF, Retbleed, etc.) ; les pages `Documentation/admin-guide/hw-vuln/` du noyau sont la référence d'exploitation.
- **PTP/IEEE 1588**, **NTP** : pour la synchronisation d'horloges et la mesure de bout en bout ; les documents de la NIC et du switch précisent les capacités de timestamping matériel.

> **Méthode de lecture** : quand un article et un manuel constructeur se contredisent, le manuel et la mesure sur le matériel cible priment. Notez la date, la version du CPU, du microcode, du noyau et des bibliothèques : une optimisation valable sur une génération peut être contre-productive sur la suivante.
<!-- DETAIL:FIN -->
