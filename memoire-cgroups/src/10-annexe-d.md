# Annexe D : Formulaire et aide-mémoire

<!-- ESSENTIEL:DEBUT -->
## En bref

- **Mémoire d'un processus** : RSS = pages résidentes (partagées incluses) ; PSS = RSS avec pages partagées divisées par le nombre de mappeurs ; USS = pages privées seulement.
- **Somme PSS d'un ensemble de processus** ≈ mémoire physique utilisée par ces processus (hors page cache non mappé, noyau, etc.).
- **Capacité d'un cgroup** : limite dure `memory.max` ; avec swap, budget effectif approximatif `memory.max + memory.swap.max` pour les pages swappables (anon/shmem), hors noyau non swappable.
- **Ratio d'utilisation** : `memory.current / memory.max`, `memory.swap.current / memory.swap.max` ; préférer le working set pour un SLO.
- **PSI** : `some` = au moins une tâche retardée ; `full` = toutes les tâches non inactives retardées ; en pourcentage du temps (moyennes 10/60/300 s). `full` n'existe que pour mémoire et I/O.
- **Page** : 4 Ko (standard), 64 lignes de cache de 64 octets ; 2 Mo = 512 pages de 4 Ko ; 1 Go = 512 pages de 2 Mo.
- **Ordres de grandeur** (variables) : page fault mineur ≈ centaines de ns à µs ; page fault majeur ≈ dizaines de µs à ms selon stockage ; reclaim direct/écriture de page sale ≈ µs à ms ; OOM ≈ immédiat après échec du reclaim.
- **Kubernetes** : `requests <= limits` (sinon refus/ajustement) ; QoS Guaranteed si requests = limits pour tous les conteneurs (CPU + mémoire) ; working set ≈ usage - page cache inactif (selon métrique).
- **Seuil d'éviction kubelet** : `memory.available` (par défaut souvent 100Mi) comparé à la quantité disponible ; les valeurs par défaut sont à réviser. **Vue système**

## Parcours du chapitre

- D.1 Formules et ordres de grandeur
- D.2 Aide-mémoire des commandes
- D.3 Fichiers clés
- D.4 Règles de décision rapides
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## D.1 Formules et ordres de grandeur

- **Mémoire d'un processus** : RSS = pages résidentes (partagées incluses) ; PSS = RSS avec pages partagées divisées par le nombre de mappeurs ; USS = pages privées seulement.
- **Somme PSS d'un ensemble de processus** ≈ mémoire physique utilisée par ces processus (hors page cache non mappé, noyau, etc.).
- **Capacité d'un cgroup** : limite dure `memory.max` ; avec swap, budget effectif approximatif `memory.max + memory.swap.max` pour les pages swappables (anon/shmem), hors noyau non swappable.
- **Ratio d'utilisation** : `memory.current / memory.max`, `memory.swap.current / memory.swap.max` ; préférer le working set pour un SLO.
- **PSI** : `some` = au moins une tâche retardée ; `full` = toutes les tâches non inactives retardées ; en pourcentage du temps (moyennes 10/60/300 s). `full` n'existe que pour mémoire et I/O.
- **Page** : 4 Ko (standard), 64 lignes de cache de 64 octets ; 2 Mo = 512 pages de 4 Ko ; 1 Go = 512 pages de 2 Mo.
- **Ordres de grandeur** (variables) : page fault mineur ≈ centaines de ns à µs ; page fault majeur ≈ dizaines de µs à ms selon stockage ; reclaim direct/écriture de page sale ≈ µs à ms ; OOM ≈ immédiat après échec du reclaim.
- **Kubernetes** : `requests <= limits` (sinon refus/ajustement) ; QoS Guaranteed si requests = limits pour tous les conteneurs (CPU + mémoire) ; working set ≈ usage - page cache inactif (selon métrique).
- **Seuil d'éviction kubelet** : `memory.available` (par défaut souvent 100Mi) comparé à la quantité disponible ; les valeurs par défaut sont à réviser.

## D.2 Aide-mémoire des commandes

**Vue système**

```bash
free -h; cat /proc/meminfo
grep -E 'MemTotal|MemAvailable|Buffers|Cached|Shmem|Slab|SReclaimable|SUnreclaim|PageTables|KernelStack|VmallocUsed|Committed_AS|CommitLimit|HugePages|AnonHugePages' /proc/meminfo
cat /proc/pressure/memory
cat /proc/vmstat | grep -E 'pgfault|pgmajfault|pgscan|pgsteal|pgmigrate|compact|thp_|oom_kill|allocstall|nr_dirty|nr_writeback|workingset'
cat /proc/buddyinfo; cat /proc/pagetypeinfo
cat /proc/sys/vm/overcommit_memory /proc/sys/vm/swappiness /proc/sys/vm/dirty_ratio /proc/sys/vm/dirty_background_ratio /proc/sys/vm/vfs_cache_pressure /proc/sys/kernel/numa_balancing
```

**Processus**

```bash
cat /proc/<pid>/status | grep -E 'Vm|Rss|Hugetlb'
cat /proc/<pid>/smaps_rollup
pmap -x <pid> | tail -5
grep -E '^[0-9a-f]+|^Rss|^Pss|^Private|^Shared|^Anonymous|^Shmem|^Swap' /proc/<pid>/smaps | head -80
cat /proc/<pid>/numa_maps
cat /proc/<pid>/oom_score; echo <adj> > /proc/<pid>/oom_score_adj   # ou choom -p <pid> -n <adj>
ls -l /proc/<pid>/fd | grep -E 'shm|memfd|deleted'
lsof +L1 | head
```

**Allocateurs et noyau**

```bash
MALLOC_ARENA_MAX=4 ./app
MALLOC_CONF=stats_print:true,prof:true ./app    # jemalloc
slabtop -o; head -30 /proc/slabinfo
grep -E 'Slab|SUnreclaim|SReclaimable|PageTables|KernelStack' /proc/meminfo
```

**Huge pages / THP / KSM**

```bash
cat /sys/kernel/mm/transparent_hugepage/enabled /sys/kernel/mm/transparent_hugepage/defrag
cat /sys/kernel/mm/transparent_hugepage/khugepaged/pages_collapsed
cat /proc/sys/vm/nr_hugepages /proc/sys/vm/nr_overcommit_hugepages
grep -i huge /proc/meminfo
grep -i huge /sys/devices/system/node/node*/meminfo
cat /sys/kernel/mm/ksm/run /sys/kernel/mm/ksm/pages_shared /sys/kernel/mm/ksm/pages_sharing
```

**Page cache / I/O**

```bash
grep -E 'Buffers|Cached|Dirty|Writeback|WritebackTmp|Shmem|MemAvailable' /proc/meminfo
cat /proc/sys/vm/dirty_ratio /proc/sys/vm/dirty_background_ratio /proc/sys/vm/dirty_expire_centisecs /proc/sys/vm/dirty_writeback_centisecs
sync; echo 1 > /proc/sys/vm/drop_caches   # TEST uniquement, jamais en prod
posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED)
```

**cgroups v2**

```bash
stat -fc %T /sys/fs/cgroup
ls /sys/fs/cgroup; cat /sys/fs/cgroup/cgroup.controllers /sys/fs/cgroup/cgroup.subtree_control
cat /proc/self/cgroup; systemd-cgls; systemd-cgtop
systemd-run --scope -p MemoryMax=256M -p MemoryHigh=200M -p MemorySwapMax=0 -- bash
systemctl set-property <unit> MemoryMax=1G MemoryHigh=800M
cd /sys/fs/cgroup && echo '+memory' > cgroup.subtree_control && mkdir demo
echo 256M > demo/memory.max; echo 200M > demo/memory.high; echo 0 > demo/memory.swap.max
cat demo/memory.current demo/memory.peak demo/memory.stat demo/memory.events demo/memory.pressure
echo 50M > demo/memory.reclaim
cat demo/memory.oom.group; echo 1 > demo/memory.oom.group
cat demo/cgroup.procs; echo 1 > demo/cgroup.kill
```

**Kubernetes**

```bash
kubectl describe pod <pod>; kubectl get pod <pod> -o yaml
kubectl top pod <pod> --containers; kubectl top node
kubectl describe node <node> | sed -n '/Allocatable/,/Events/p'
kubectl get events -A --sort-by=.lastTimestamp | tail -30
kubectl get pod <pod> -o jsonpath='{.status.containerStatuses[*].lastState.terminated}'
journalctl -u kubelet --since '1 hour ago' | tail -50
crictl ps -a; crictl inspect <id>
```

**Prometheus / cAdvisor (noms usuels, à vérifier)**

```text
container_memory_working_set_bytes
container_memory_usage_bytes
container_memory_rss
container_memory_cache
container_memory_swap
container_spec_memory_limit_bytes
container_oom_events_total
kube_pod_container_resource_requests / limits
kube_pod_status_reason{reason="Evicted"}
node_memory_MemAvailable_bytes
node_pressure_memory_waiting_seconds_total  (selon exportateur)
```

## D.3 Fichiers clés

| Fichier | Rôle |
|---|---|
| `/proc/meminfo` | Vue globale de la mémoire (anon, file, shmem, slab, huge pages, commit) |
| `/proc/vmstat` | Compteurs noyau (faults, reclaim, compaction, THP, OOM, dirty) |
| `/proc/pressure/memory` | PSI global |
| `/proc/buddyinfo`, `/proc/pagetypeinfo` | Fragmentation physique |
| `/proc/<pid>/smaps_rollup` | RSS/PSS/USS, swap, huge pages par processus |
| `/sys/fs/cgroup/.../memory.*` | Comptage, limites, événements, PSI, stat |
| `/sys/kernel/mm/transparent_hugepage/` | Mode THP, defrag, khugepaged |
| `/proc/sys/vm/nr_hugepages`, `/sys/devices/system/node/node*/hugepages/` | Pools HugeTLB |
| `/sys/kernel/mm/ksm/` | KSM |
| `/proc/sys/vm/dirty_*`, `swappiness`, `overcommit_memory` | Politique VM |
| `/dev/shm`, `df`, `ipcs -m` | Mémoire partagée |
| `/proc/<pid>/fd`, `lsof +L1` | Fichiers supprimés ouverts, memfd |

## D.4 Règles de décision rapides

- **Mémoire pleine mais `MemAvailable` bas + PSI `full` élevé** → pression réelle : réduire le working set, ajouter de la mémoire/limite, traiter le reclaim (swap, cache, compaction).
- **`memory.current` proche de `max`, beaucoup de `file`** → le cache est récupérable : vérifier `file_dirty`/`file_writeback`, sinon la situation peut être saine.
- **`OOMKilled`** → identifier le niveau (conteneur, pod, nœud), lire `memory.events`, `dmesg`, événements kubelet, métriques de working set.
- **Croissance lente non liée à la charge** → fuite probable : profiler la heap, vérifier shmem/threads/connexions/caches.
- **Latence sous charge** → regarder PSI, reclaim direct, compaction, swap, dirty pages, pas seulement le CPU.
- **Secrets** → swap chiffré, `mlock`/`memfd_secret`, pas de core dump, pas de logs, KSM maîtrisé, `dev/shm` limité.
- **Multi-tenant** → `memory.low/min` pour les charges garanties, `high/max` pour les autres, `oom.group` pour les pods, limites de nœud et éviction, isolation des namespaces.
<!-- DETAIL:FIN -->
