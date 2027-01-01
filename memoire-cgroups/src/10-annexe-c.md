# Annexe C : Bibliographie et sources primaires

<!-- ESSENTIEL:DEBUT -->
## En bref

- **Documentation du noyau Linux** (`docs.kernel.org`) : `admin-guide/mm/`, `vm/`, `cgroup-v2`, `admin-guide/cgroup-v2.rst`, `mm/` (reclaim, shmem, hugetlbfs, KSM, `memfd_secret`, PSI), `admin-guide/hw-vuln/`.
- **Pages de manuel** : `cgroups(7)`, `systemd.resource-control(7)`, `systemd.exec(7)`, `mmap(2)`, `madvise(2)`, `mlock(2)`, `mlock2(2)`, `memfd_create(2)`, `memfd_secret(2)`, `shm_open(3)`, `posix_fadvise(2)`, `prctl(2)`, `proc(5)`, `proc_pid_smaps(5)`, `perf(1)`, `numactl(8)`, `numastat(8)`, `choom(1)`, `sysctl(8)`, `cgroup(7)` (selon version).
- **Noyau** : `Documentation/admin-guide/cgroup-v2.rst` (sémantique de `memory.max/high/low/min`, `memory.reclaim`, `memory.oom.group`, PSI) ; `Documentation/mm/` ; `Documentation/vm/` ; `Documentation/admin-guide/mm/transhuge.rst`, `Documentation/admin-guide/mm/hugetlbpage.rst`, `Documentation/admin-guide/mm/ksm.rst`, `Documentation/userspace-api/secretmem.rst` (selon version).
- **Kubernetes** : documentation officielle « Resource Management for Pods and Containers », « Configure Out of Resource Handling », « Node-pressure Eviction », « Pod Quality of Service Classes », « Managing Resources for Containers », « Memory Manager », « Runtime Class » ; release notes et feature gates pour `MemoryQoS`, `MemoryManager`, `SidecarContainers`.
- **containerd / CRI-O / Docker** : documentation des options de cgroups, cgroup driver (`systemd`), `--memory`, `--memory-swap`, `--shm-size`, `cgroupns`, rootless ; code et release notes pour la délégation.
- **Brendan Gregg**, *Systems Performance*, 2e éd., Pearson, 2020 (mémoire, PSI, outils, méthodologie USE) ; *BPF Performance Tools*, 2019.
- **Bovet & Cesati**, *Understanding the Linux Kernel* (éditions anciennes) pour les bases de la pagination et de la mémoire ; compléter par la documentation récente.
- **Mel Gorman**, *Understanding the Linux Virtual Memory Manager* (2003, en ligne) : classique sur les bases du reclaim et des listes LRU ; les paramètres et algorithmes ont évolué depuis.
- **Linux Plumbers / LWN.net** : articles sur PSI, MGLRU (multi-generational LRU), `memory.reclaim`, cgroup v2, zswap, `memfd_secret`, DAMON ; utiles pour comprendre les évolutions récentes.
- **CIS Benchmarks** (Linux, Kubernetes) et **NIST SP 800-190** pour la sécurité des conteneurs ; **NSA/CISA Kubernetes Hardening Guide**.
- **Documentation systemd** : `MemoryMax`, `MemoryHigh`, `MemoryLow`, `MemoryMin`, `MemorySwapMax`, `TasksMax`, `Delegate`, `ManagedOOMMemoryPressure`, `systemd-oomd`.
- **Perf et tracing** : wiki `perf`, documentation `bpftrace`, `Documentation/trace/` du noyau, articles de Brendan Gregg.
- **Sécurité mémoire** : documentation `prctl(2)` (`PR_SET_DUMPABLE`, `PR_SET_MDWE`, `PR_SET_VMA`), `proc(5)` (`coredump_filter`), `madvise(2)` (`MADV_DONTDUMP`, `MADV_UNMERGEABLE`), `memfd_secret`, `yama` (`ptrace_scope`), `seccomp`, capabilities.

## Parcours du chapitre

- Lisez le détail ci-dessous pour les exemples, les tableaux et les références.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
- **Documentation du noyau Linux** (`docs.kernel.org`) : `admin-guide/mm/`, `vm/`, `cgroup-v2`, `admin-guide/cgroup-v2.rst`, `mm/` (reclaim, shmem, hugetlbfs, KSM, `memfd_secret`, PSI), `admin-guide/hw-vuln/`.
- **Pages de manuel** : `cgroups(7)`, `systemd.resource-control(7)`, `systemd.exec(7)`, `mmap(2)`, `madvise(2)`, `mlock(2)`, `mlock2(2)`, `memfd_create(2)`, `memfd_secret(2)`, `shm_open(3)`, `posix_fadvise(2)`, `prctl(2)`, `proc(5)`, `proc_pid_smaps(5)`, `perf(1)`, `numactl(8)`, `numastat(8)`, `choom(1)`, `sysctl(8)`, `cgroup(7)` (selon version).
- **Noyau** : `Documentation/admin-guide/cgroup-v2.rst` (sémantique de `memory.max/high/low/min`, `memory.reclaim`, `memory.oom.group`, PSI) ; `Documentation/mm/` ; `Documentation/vm/` ; `Documentation/admin-guide/mm/transhuge.rst`, `Documentation/admin-guide/mm/hugetlbpage.rst`, `Documentation/admin-guide/mm/ksm.rst`, `Documentation/userspace-api/secretmem.rst` (selon version).
- **Kubernetes** : documentation officielle « Resource Management for Pods and Containers », « Configure Out of Resource Handling », « Node-pressure Eviction », « Pod Quality of Service Classes », « Managing Resources for Containers », « Memory Manager », « Runtime Class » ; release notes et feature gates pour `MemoryQoS`, `MemoryManager`, `SidecarContainers`.
- **containerd / CRI-O / Docker** : documentation des options de cgroups, cgroup driver (`systemd`), `--memory`, `--memory-swap`, `--shm-size`, `cgroupns`, rootless ; code et release notes pour la délégation.
- **Brendan Gregg**, *Systems Performance*, 2e éd., Pearson, 2020 (mémoire, PSI, outils, méthodologie USE) ; *BPF Performance Tools*, 2019.
- **Bovet & Cesati**, *Understanding the Linux Kernel* (éditions anciennes) pour les bases de la pagination et de la mémoire ; compléter par la documentation récente.
- **Mel Gorman**, *Understanding the Linux Virtual Memory Manager* (2003, en ligne) : classique sur les bases du reclaim et des listes LRU ; les paramètres et algorithmes ont évolué depuis.
- **Linux Plumbers / LWN.net** : articles sur PSI, MGLRU (multi-generational LRU), `memory.reclaim`, cgroup v2, zswap, `memfd_secret`, DAMON ; utiles pour comprendre les évolutions récentes.
- **CIS Benchmarks** (Linux, Kubernetes) et **NIST SP 800-190** pour la sécurité des conteneurs ; **NSA/CISA Kubernetes Hardening Guide**.
- **Documentation systemd** : `MemoryMax`, `MemoryHigh`, `MemoryLow`, `MemoryMin`, `MemorySwapMax`, `TasksMax`, `Delegate`, `ManagedOOMMemoryPressure`, `systemd-oomd`.
- **Perf et tracing** : wiki `perf`, documentation `bpftrace`, `Documentation/trace/` du noyau, articles de Brendan Gregg.
- **Sécurité mémoire** : documentation `prctl(2)` (`PR_SET_DUMPABLE`, `PR_SET_MDWE`, `PR_SET_VMA`), `proc(5)` (`coredump_filter`), `madvise(2)` (`MADV_DONTDUMP`, `MADV_UNMERGEABLE`), `memfd_secret`, `yama` (`ptrace_scope`), `seccomp`, capabilities.

> **Méthode** : les fichiers de configuration et les comportements varient selon la version du noyau et la distribution ; vérifiez la documentation correspondant à votre version (`man` local, documentation du paquet noyau) et testez sur une machine de test. Les valeurs par défaut de Kubernetes et des runtimes évoluent également : consultez les release notes.
<!-- DETAIL:FIN -->
