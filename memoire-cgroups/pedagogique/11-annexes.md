# Annexes — Glossaire, checklists, formulaire et corrigés

> [← Examen final](10-examen-final.md) · [Index](README.md)

## 📖 Comment utiliser ces annexes

- **Annexe A** : le dictionnaire de poche. Si un mot te bloque en relisant un module, viens ici.
- **Annexe B** : les checklists et modèles à imprimer ou copier avant un audit, un dimensionnement ou un post-mortem.
- **Annexe C** : les sources primaires pour vérifier un comportement selon ta version de noyau.
- **Annexe D** : le formulaire et l'aide-mémoire des commandes, à relire la veille de l'examen.
- **Annexe E** : les corrigés des six TP, de l'examen final et des deux études de cas.

> ⚠️ **Rappel** : les valeurs par défaut et les chemins changent selon la distribution, la version du noyau et celle de Kubernetes. Les corrigés donnent la **démarche** et le **raisonnement** ; adapte toujours les commandes à ta machine de test.

---

## Annexe A — Glossaire

| Terme | Définition |
|---|---|
| **Anon** | Mémoire anonyme (sans fichier de support) : tas, pile, BSS, `mmap` anonyme. Privée ou partagée. |
| **Anon partagé / shmem** | Anonyme visible par plusieurs mappeurs : `MAP_SHARED\|MAP_ANONYMOUS`, POSIX shm, tmpfs, `memfd`. Compté dans `shmem`, lui-même inclus dans `file`. |
| **AnonHugePages** | Pages anonymes transparentes géantes (THP) résidentes. |
| **Buffers** | Cache de métadonnées de blocs (souvent faible sur les systèmes modernes). |
| **Cached / page cache** | Pages de fichiers en mémoire, accélérant les lectures ; récupérables sous pression sauf si sales ou verrouillées. Inclut `Shmem` dans `/proc/meminfo`. |
| **cgroup v2** | Hiérarchie unique de contrôle des ressources (CPU, mémoire, I/O, PIDs, etc.) sur `/sys/fs/cgroup`. |
| **`cgroup.controllers`** | Contrôleurs **disponibles** pour un cgroup (hérités du parent). |
| **`cgroup.subtree_control`** | Contrôleurs que ce cgroup **active pour ses enfants** (pas pour lui-même). |
| **`cgroup.kill`** | Écrire `1` tue tous les processus du cgroup et de ses descendants. |
| **`cgroupns`** | Namespace de cgroups : privé, il montre au conteneur son propre sous-arbre comme `/` ; `host` expose la hiérarchie réelle. |
| **COW (copy-on-write)** | Partage d'une page après `fork` jusqu'à la première écriture, qui déclenche une copie privée. |
| **Compaction** | Déplacement de pages mobiles pour obtenir des blocs physiquement contigus (huge pages) ; coûteux, peut échouer. |
| **Dirty / Writeback** | Pages modifiées en attente d'écriture / en cours d'écriture vers le stockage. |
| **Dentry / inode cache** | Caches de métadonnées de fichiers (slab récupérable). |
| **`drop_caches`** | Interface de test pour libérer certains caches ; à éviter en production (vide le cache chaud, fausse les mesures). |
| **`emptyDir` (Memory)** | Volume Kubernetes `tmpfs` compté dans la mémoire du pod/conteneur ; `sizeLimit` borne le volume. |
| **Éviction (kubelet)** | Expulsion d'un pod par le kubelet quand le nœud manque de mémoire ou de stockage (`Evicted`, `MemoryPressure`). |
| **First-touch** | Allocation physique d'une page au premier accès ; détermine souvent le placement NUMA. |
| **Fragmentation interne / externe** | Espace perdu dans un bloc alloué / blocs libres trop petits pour une demande. |
| **Fragmentation physique** | Absence de plages physiques contiguës d'un ordre donné malgré de la mémoire libre. |
| **Huge page / THP / hugetlbfs** | Page de 2 Mio ou 1 Gio ; THP est transparent et best-effort, hugetlbfs utilise un pool réservé explicite. |
| **`khugepaged`** | Thread noyau qui replie des pages en THP en arrière-plan. |
| **KSM** | *Kernel Samepage Merging* : fusion de pages anonymes identiques ; risque de canaux auxiliaires. |
| **LRU (active/inactive)** | Listes de gestion du reclaim pour l'anonyme et le fichier ; `unevictable` pour les pages verrouillées. |
| **`memory.current`** | Consommation actuelle facturée au cgroup (anon, file, shmem, slab/sockets comptabilisés…), **hors swap**. |
| **`memory.max`** | Limite dure : reclaim puis OOM du cgroup en cas de dépassement irrécupérable. |
| **`memory.high`** | Seuil de throttling et de reclaim agressif ; pas d'OOM direct, mais ralentissement possible. |
| **`memory.low` / `memory.min`** | Protection best-effort / dure contre le reclaim des ancêtres et des frères. |
| **`memory.events` / `.local`** | Compteurs cumulatifs (`low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill`) ; `.local` n'inclut pas les descendants. |
| **`memory.stat`** | Détail de la composition mémoire du cgroup. |
| **`memory.peak`** | Pic de consommation depuis la création du cgroup. |
| **`memory.reclaim`** | Demande de reclaim proactif best-effort (noyau 6.1+). |
| **`memory.oom.group`** | Si `1`, tout le cgroup est tué lors d'un OOM de cgroup. |
| **`memory.pressure`** | Pression PSI du cgroup (`some` / `full`). |
| **`memory.swap.max` / `.current`** | Plafond et usage de swap du cgroup ; `0` interdit le swap au cgroup. |
| **`memfd_create`** | Fichier anonyme en mémoire (shmem) identifié par un fd, scellable (`F_SEAL_*`), transmissible par `SCM_RIGHTS`. |
| **`memfd_secret`** | Mémoire retirée du direct map du noyau, non swappable, pour secrets ; support, privilèges et limites variables. |
| **`mlock` / `mlockall`** | Verrouille des pages en RAM (empêche le swap) ; ne protège pas de l'OOM et augmente `unevictable`. |
| **`mmap`** | Mappe un fichier ou une zone anonyme dans l'espace virtuel (`MAP_SHARED` ou `MAP_PRIVATE`). |
| **`madvise`** | Conseils au noyau sur une plage (`DONTNEED`, `FREE`, `PAGEOUT`, `HUGEPAGE`, `DONTDUMP`, `UNMERGEABLE`…). |
| **No internal processes** | Un cgroup qui distribue des contrôleurs de domaine à ses enfants ne peut pas contenir de processus directs. |
| **OOM killer** | Mécanisme noyau qui tue un processus (ou un groupe) quand la mémoire ne peut être récupérée. |
| **OOMKilled** | Statut Kubernetes/Docker d'un conteneur tué par l'OOM killer (souvent code 137). |
| **Overcommit** | Politique d'acceptation des réservations virtuelles au-delà de la mémoire physique (`vm.overcommit_memory`). |
| **Page fault** | Exception lors d'un accès à une page non mappée ou non résidente ; mineur ou majeur. |
| **Page zéro** | Page partagée en lecture seule servie pour une lecture d'anonyme neuve non écrite ; aucune page privée allouée. |
| **PSS / USS / RSS** | Proportional Set Size / Unique Set Size / Resident Set Size ; mesures de mémoire d'un processus. |
| **PSI** | *Pressure Stall Information* : temps perdu à cause de la pression mémoire/CPU/I/O ; `some` et `full`. |
| **Reclaim** | Récupération de pages sous pression (page cache propre, anonyme via swap, slab récupérable…). |
| **Requests / Limits (K8s)** | Mémoire demandée pour la planification et certaines protections / plafond dur du conteneur. |
| **QoS (K8s)** | `Guaranteed`, `Burstable`, `BestEffort` ; influence la protection et l'ordre d'éviction. |
| **Slab** | Cache d'objets noyau ; `SReclaimable` / `SUnreclaim`. Une partie est attribuée aux cgroups (`slab`). |
| **Swap / zswap / zram** | Espace d'échange disque / cache compressé en RAM devant le swap / bloc compressé en RAM servant de swap. |
| **Swappiness** | Pondération du coût relatif de l'anonyme vs du fichier dans le reclaim ; ce n'est pas un interrupteur. |
| **Working set (K8s)** | Mémoire de travail estimée : `usage - inactive_file` (selon la métrique) ; sert au dimensionnement et à l'éviction. |
| **`unevictable`** | Pages non évincibles : `mlock`, hugetlb, etc. Leur croissance rapproche l'OOM. |
| **THP fallback** | Repli silencieux d'une allocation THP sur des pages de 4 Kio (`thp_fault_fallback`). |
| **Hugetlb `ENOMEM`** | Échec immédiat d'un `mmap(MAP_HUGETLB)` quand le pool pré-réservé est vide. |
| **`core_pattern`** | Destination des core dumps (fichier local, pipe vers systemd-coredump, collecteur tiers…). |
| **`coredump_filter`** | Filtre par type de VMA des pages incluses dans un core dump. |
| **`PR_SET_DUMPABLE`** | Attribut d'un processus contrôlant l'accès à `/proc/<pid>/mem`, `ptrace` et la génération de core. |
| **`ptrace_scope`** | Réglage Yama limitant `ptrace` aux processus parents ou privilégiés. |
| **`F_SEAL_*`** | Sceaux `memfd` : intégrité du contenu (taille, écriture), pas confidentialité. |

---

## Annexe B — Checklists et modèles

### B.1 Audit mémoire d'un hôte

- [ ] `uname -a`, distribution, version du noyau, `stat -fc %T /sys/fs/cgroup` (`cgroup2fs` ?).
- [ ] `free -h`, `MemTotal`, `MemAvailable`, `SwapTotal`/`SwapFree`, `Committed_AS`/`CommitLimit`.
- [ ] `vm.overcommit_memory`, `vm.overcommit_ratio`, `vm.swappiness`, `vm.dirty_ratio`, `vm.dirty_background_ratio`, `vm.dirty_expire_centisecs`, `vm.dirty_writeback_centisecs`, `vm.min_free_kbytes`, `vm.vfs_cache_pressure`.
- [ ] THP (`enabled`, `defrag`, `khugepaged`), HugePages (total/libre/par nœud), `AnonHugePages`, `ShmemHugePages`.
- [ ] KSM (`run`, `pages_shared`, `pages_sharing`), zswap/zram, swap actif et **chiffré** ?
- [ ] `Slab`, `SUnreclaim`, `PageTables`, `KernelStack`, `VmallocUsed` ; `slabtop` pour les caches suspects.
- [ ] Topologie NUMA, `numastat -m`, équilibre mémoire entre nœuds.
- [ ] Pression : `/proc/pressure/memory` (`some`/`full`), `dmesg` pour OOM/erreurs, `vmstat` (`allocstall`, `compact_*`, `pgscan`/`pgsteal`, `workingset_refault`).
- [ ] Services : `systemd-cgtop`, cgroups des services, `MemoryMax`/`MemoryHigh`/`SwapMax`, slices, DaemonSets.
- [ ] Sauvegarde des sorties dans un fichier horodaté ; aucune modification effectuée.

### B.2 Audit d'un workload conteneurisé

- [ ] Requests/limits de tous les conteneurs, QoS, limites du pod, priorités, `oom.group`.
- [ ] Working set (p50/p95/p99 et pic), `memory.current`, `memory.stat` (`anon`, `file`, `shmem`, `slab`, `unevictable`), `memory.events` (delta), `memory.pressure`.
- [ ] Croissance sur plusieurs jours (fuite ?), corrélation avec la charge et les déploiements.
- [ ] `/dev/shm` (taille, usage, volume), `emptyDir` Memory, volumes `secret`, sidecars, init containers.
- [ ] Page cache sale, I/O, latence ; `OOMKilled`/redémarrages ; logs.
- [ ] Sécurité : root/non-root, privilèges, `hostPath`/`hostPID`/`hostIPC`, secrets en clair, capabilities, seccomp/AppArmor/SELinux, core dumps, KSM, tmpfs.
- [ ] Huge pages demandées, `hugepages-2Mi` limités, planification sur nœuds compatibles.
- [ ] Nœud : `MemoryPressure`, `Allocatable`, réservations, DaemonSets, évictions.

### B.3 Checklist de dimensionnement

- [ ] Mesurer le working set sur un cycle complet, sous charge nominale et en rafale.
- [ ] Identifier la composition (anon, shmem, cache utile, noyau) et les pics (batch, import, sauvegarde).
- [ ] Choisir requests (planification/protection) et limits (plafond + marge), `memory.high` (lissage) éventuel, `swap.max`.
- [ ] Vérifier la somme des limites **et** des requests par rapport au nœud et aux DaemonSets ; réserver la mémoire système.
- [ ] Tester : rafale, saturation, fuite simulée, saturation `/dev/shm`, pression multi-tenant, éviction/OOM.
- [ ] Définir les alertes : working set/limite, PSI, `events` en delta, tendance, OOM/redémarrages, mémoire noyau, évictions.
- [ ] Documenter le rollback et la procédure d'incident.

### B.4 Modèle de rapport d'incident OOM

```text
Titre / date / service / cluster / nœud / version :

1. Symptôme
   - Statut, code de sortie, heure, redémarrages, impact utilisateur.

2. Contexte
   - Manifeste (requests/limits/QoS), déploiement récent, charge, volumes, sidecars.

3. Collecte (avant redémarrage)
   - kubectl describe pod, événements, logs kubelet, dmesg.
   - Métriques : working set, usage, cache, rss, limite, swap, sur la fenêtre.
   - memory.stat / memory.events / memory.pressure du cgroup (si accessible).
   - État du nœud : MemAvailable, PSI, évictions, DaemonSets.

4. Analyse
   - Niveau : conteneur / pod / nœud / éviction / SIGKILL externe.
   - Cause probable et preuves ; hypothèses écartées.
   - Limites de l'analyse.

5. Actions
   - Correctif immédiat, correctif durable, prévention (alerte, test, dimensionnement).
   - Validation, suivi, rollback éventuel.
```

### B.5 Modèle de dimensionnement multi-tenant

| Service | Anon régime | Pic anon | Shmem/tmpfs | Cache utile | Noyau | Sidecar | Request | Limit | High | Swap.max | Marge / justification |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| | | | | | | | | | | | |
| | | | | | | | | | | | |
| | | | | | | | | | | | |

**Règles** : le total des limites n'est pas une garantie de capacité simultanée ; les requests servent la planification et la protection ; les DaemonSets et la mémoire noyau font partie du budget du nœud ; on teste les scénarios de rafale et de pression avant de généraliser.

---

## Annexe C — Bibliographie et sources primaires

- **Documentation du noyau Linux** (`docs.kernel.org`) : `admin-guide/mm/`, `vm/`, `admin-guide/cgroup-v2.rst`, `mm/` (reclaim, shmem, hugetlbfs, KSM, `memfd_secret`, PSI), `admin-guide/hw-vuln/`.
- **Pages de manuel** : `cgroups(7)`, `systemd.resource-control(7)`, `systemd.exec(7)`, `mmap(2)`, `madvise(2)`, `mlock(2)`, `mlock2(2)`, `memfd_create(2)`, `memfd_secret(2)`, `shm_open(3)`, `posix_fadvise(2)`, `prctl(2)`, `proc(5)`, `proc_pid_smaps(5)`, `perf(1)`, `numactl(8)`, `numastat(8)`, `choom(1)`, `sysctl(8)`.
- **Noyau — fichiers de référence** : `Documentation/admin-guide/cgroup-v2.rst` (sémantique de `memory.max/high/low/min`, `memory.reclaim`, `memory.oom.group`, PSI) ; `Documentation/mm/` ; `Documentation/vm/` ; `Documentation/admin-guide/mm/transhuge.rst`, `hugetlbpage.rst`, `ksm.rst` ; `Documentation/userspace-api/secretmem.rst` (selon version).
- **Kubernetes** : documentation officielle « Resource Management for Pods and Containers », « Configure Out of Resource Handling », « Node-pressure Eviction », « Pod Quality of Service Classes », « Managing Resources for Containers », « Memory Manager », « Runtime Class » ; release notes et feature gates pour `MemoryQoS`, `MemoryManager`, `SidecarContainers`, `PodLevelResources`.
- **containerd / CRI-O / Docker** : documentation des options de cgroups, cgroup driver (`systemd`), `--memory`, `--memory-swap`, `--shm-size`, `cgroupns`, rootless ; code et release notes pour la délégation.
- **Brendan Gregg**, *Systems Performance*, 2ᵉ éd., Pearson, 2020 (mémoire, PSI, outils, méthodologie USE) ; *BPF Performance Tools*, 2019.
- **Bovet & Cesati**, *Understanding the Linux Kernel* (éditions anciennes) pour les bases de la pagination ; compléter par la documentation récente.
- **Mel Gorman**, *Understanding the Linux Virtual Memory Manager* (2003, en ligne) : classique sur le reclaim et les LRU ; les paramètres et algorithmes ont évolué depuis.
- **LWN.net / Linux Plumbers** : articles sur PSI, MGLRU, `memory.reclaim`, cgroup v2, zswap, `memfd_secret`, DAMON — utiles pour les évolutions récentes.
- **CIS Benchmarks** (Linux, Kubernetes), **NIST SP 800-190**, **NSA/CISA Kubernetes Hardening Guide** pour la sécurité des conteneurs.
- **systemd** : `MemoryMax`, `MemoryHigh`, `MemoryLow`, `MemoryMin`, `MemorySwapMax`, `Delegate`, `ManagedOOMMemoryPressure`, `systemd-oomd`.
- **Perf et tracing** : wiki `perf`, documentation `bpftrace`, `Documentation/trace/` du noyau, articles de Brendan Gregg.
- **Sécurité mémoire** : `prctl(2)` (`PR_SET_DUMPABLE`, `PR_SET_MDWE`, `PR_SET_VMA`), `proc(5)` (`coredump_filter`), `madvise(2)` (`MADV_DONTDUMP`, `MADV_UNMERGEABLE`), `memfd_secret`, Yama (`ptrace_scope`), seccomp, capabilities.

> **Méthode** : les fichiers de configuration et les comportements varient selon la version du noyau et la distribution. Vérifie la documentation correspondant à **ta** version (`man` local, paquets noyau) et teste sur une machine de test.

---

## Annexe D — Formulaire et aide-mémoire

### D.1 Formules et ordres de grandeur

| Notion | Formule / repère | Piège |
|---|---|---|
| **RSS** | pages résidentes mappées, pages partagées **comptées une fois par mappeur** | additionner les RSS surestime la RAM |
| **PSS** | RSS avec chaque page partagée divisée par son nombre de mappeurs | varie quand un autre processus meurt |
| **USS** | `Private_Clean + Private_Dirty` (pages privées seulement) | n'apparaît pas toujours comme ligne : à calculer |
| **Somme des PSS** | ≈ RAM physique engagée par ces processus | hors page cache non mappé, noyau, shmem non mappé |
| **`memory.current`** | ≈ `anon + file + kernel` (où `shmem ⊂ file`, `slab/sock/pagetables/kernel_stack ⊂ kernel`) | n'inclut pas le swap ; pas la somme des RSS |
| **Budget cgroup swappable** | ≈ `memory.max + memory.swap.max` pour anon/shmem | hors noyau non swappable |
| **Working set K8s** | ≈ `usage - inactive_file` | exclut le cache inactif, **pas** le shmem |
| **Ratio d'usage** | `memory.current / memory.max` ; préférer working set / limite pour un SLO | un cache propre peut coller `max` sans danger |
| **PSI** | `some` : au moins une tâche retardée ; `full` : toutes les tâches non inactives retardées ; `avg10/60/300` en %, `total` en µs cumulées | `full` seulement pour mémoire et I/O ; lire `total` en delta |
| **Page** | 4 Kio = 64 lignes de cache de 64 octets ; 1 Gio = 262 144 pages ; THP 2 Mio = 512 pages ; 1 Gio = 512 THP | `M`/`Mi` binaires (1 024²) |
| **Overcommit strict** | `Committed_AS + demande > CommitLimit` → `ENOMEM` ; `CommitLimit ≈ RAM × overcommit_ratio + swap` | échoue même si la RAM est libre |
| **Watermarks** | `low ≈ 1,25 × min`, `high ≈ 1,5 × min` ; `min` dérivé de `vm.min_free_kbytes` | `min_free_kbytes` trop haut réduit la mémoire utilisable |
| **Kubernetes** | `requests ≤ limits` ; `Guaranteed` si requests = limits pour **mémoire et CPU**, sur **tous** les conteneurs | mémoire seule ne suffit pas |
| **Nœud K8s** | `allocatable ≈ capacity - system-reserved - kube-reserved - evictionHard` | requests seules planifient ; limites et pics corrélés peuvent saturer |
| **Budgets types** | service 400/700 Mio + cache 200 + shmem 40 + noyau 30 + sidecar 80 → limite conteneur 1 200 Mio, request 750 Mio, pod 1 280/830 Mio | le cache utile est déjà dans le régime |
| **Ordres de grandeur** | défaut mineur ≈ centaines de ns à µs ; défaut majeur ≈ dizaines de µs à ms ; reclaim direct / writeback ≈ µs à ms ; OOM = immédiat après échec du reclaim | dépendent du stockage et de la charge |

### D.2 Aide-mémoire des commandes

**Vue système**

```bash
free -h
cat /proc/meminfo
grep -E 'MemTotal|MemAvailable|Buffers|Cached|Shmem|Slab|SReclaimable|SUnreclaim|PageTables|KernelStack|Committed_AS|CommitLimit|HugePages|AnonHugePages|ShmemHugePages' /proc/meminfo
cat /proc/pressure/memory
grep -E 'pgfault|pgmajfault|pgscan|pgsteal|allocstall|compact_|thp_fault|workingset|oom_kill|nr_dirty|nr_writeback' /proc/vmstat
cat /proc/buddyinfo; cat /proc/pagetypeinfo
sysctl vm.overcommit_memory vm.overcommit_ratio vm.swappiness vm.min_free_kbytes \
       vm.dirty_ratio vm.dirty_background_ratio vm.vfs_cache_pressure
```

**Processus**

```bash
grep -E 'Vm|Rss|Hugetlb|Threads' /proc/<pid>/status
cat /proc/<pid>/smaps_rollup
pmap -x <pid> | tail -5
grep -E '^[0-9a-f]+|^Rss|^Pss|^Private|^Shared|^Anonymous|^Shmem|^Swap' /proc/<pid>/smaps | head -80
cat /proc/<pid>/numa_maps
cat /proc/<pid>/oom_score
choom -p <pid> -n <adj>              # root pour baisser ; sinon seulement augmenter
ls -l /proc/<pid>/fd | grep -E 'shm|memfd|deleted'
grep -E 'dev/shm|memfd|deleted' /proc/<pid>/maps
lsof +L1 | grep -E 'deleted|shm' | head
```

**Allocateurs et noyau**

```bash
MALLOC_ARENA_MAX=4 ./app
MALLOC_CONF=stats_print:true,prof:true ./app        # jemalloc
slabtop -o; head -30 /proc/slabinfo
grep -E 'Slab|SReclaimable|SUnreclaim|PageTables|KernelStack' /proc/meminfo
```

**Huge pages, THP, KSM**

```bash
cat /sys/kernel/mm/transparent_hugepage/enabled /sys/kernel/mm/transparent_hugepage/defrag
cat /sys/kernel/mm/transparent_hugepage/khugepaged/pages_collapsed
cat /proc/sys/vm/nr_hugepages /proc/sys/vm/nr_overcommit_hugepages
grep -i huge /proc/meminfo
grep -i huge /sys/devices/system/node/node*/meminfo
cat /sys/kernel/mm/ksm/run /sys/kernel/mm/ksm/pages_shared /sys/kernel/mm/ksm/pages_sharing
```

**Page cache et I/O**

```bash
grep -E 'Buffers|Cached|Shmem|Dirty|Writeback|WritebackTmp|MemAvailable' /proc/meminfo
sysctl vm.dirty_ratio vm.dirty_background_ratio vm.dirty_expire_centisecs vm.dirty_writeback_centisecs
sync; echo 1 > /proc/sys/vm/drop_caches      # TEST uniquement, JAMAIS en production
# en code : posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED);
```

**cgroups v2**

```bash
stat -fc %T /sys/fs/cgroup                  # attendu : cgroup2fs
cat /sys/fs/cgroup/cgroup.controllers /sys/fs/cgroup/cgroup.subtree_control
cat /proc/self/cgroup
systemd-cgls; systemd-cgtop
systemd-run --scope -p MemoryMax=256M -p MemoryHigh=200M -p MemorySwapMax=0 -- bash
sudo systemctl set-property <unité> MemoryMax=1G MemoryHigh=800M
sudo systemctl set-property <unité> MemoryMax=infinity MemoryHigh=infinity   # rollback
```

```bash
# Création / lecture d'un cgroup de test
sudo mkdir -p /sys/fs/cgroup/demo
echo '+memory' | sudo tee /sys/fs/cgroup/cgroup.subtree_control >/dev/null
echo 256M | sudo tee /sys/fs/cgroup/demo/memory.max
echo 200M | sudo tee /sys/fs/cgroup/demo/memory.high
echo 0    | sudo tee /sys/fs/cgroup/demo/memory.swap.max
echo 1    | sudo tee /sys/fs/cgroup/demo/memory.oom.group
echo <PID> | sudo tee /sys/fs/cgroup/demo/cgroup.procs
cat /sys/fs/cgroup/demo/memory.current
cat /sys/fs/cgroup/demo/memory.stat
cat /sys/fs/cgroup/demo/memory.events
cat /sys/fs/cgroup/demo/memory.events.local
cat /sys/fs/cgroup/demo/memory.pressure
echo 50M | sudo tee /sys/fs/cgroup/demo/memory.reclaim
```

```bash
# Nettoyage
echo 1 | sudo tee /sys/fs/cgroup/demo/cgroup.kill
sudo rmdir /sys/fs/cgroup/demo
echo '-memory' | sudo tee /sys/fs/cgroup/cgroup.subtree_control >/dev/null
```

**Mémoire partagée et secrets**

```bash
df -h /dev/shm; ls -lah /dev/shm; find /dev/shm -maxdepth 2 -ls
ipcs -m; ipcs -l
grep -E 'Shmem|ShmemHuge|ShmemPmd' /proc/meminfo
cat /proc/<pid>/coredump_filter
cat /proc/sys/kernel/core_pattern
sysctl kernel.yama.ptrace_scope
cat /proc/<pid>/environ | tr '\0' '\n'     # attention aux secrets affichés !
```

**Kubernetes**

```bash
kubectl describe pod <pod>; kubectl get pod <pod> -o yaml
kubectl top pod <pod> --containers; kubectl top node
kubectl describe node <node> | sed -n '/Allocatable/,/Events/p'
kubectl get events -A --sort-by=.lastTimestamp | tail -30
kubectl get pod <pod> -o jsonpath='{.status.containerStatuses[*].lastState.terminated}'
kubectl logs <pod> --previous
journalctl -u kubelet --since '1 hour ago' | tail -50
crictl ps -a; crictl inspect <id>
```

**Prometheus / cAdvisor (noms usuels, à vérifier dans ta version)**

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
node_pressure_memory_waiting_seconds_total   (selon l'exportateur)
```

### D.3 Fichiers clés

| Fichier | Rôle |
|---|---|
| `/proc/meminfo` | Vue globale (anon, file, shmem, slab, huge pages, commit) |
| `/proc/vmstat` | Compteurs noyau (faults, reclaim, compaction, THP, OOM, dirty, refault) |
| `/proc/pressure/memory` | PSI global |
| `/proc/buddyinfo`, `/proc/pagetypeinfo` | Fragmentation physique par ordre |
| `/proc/<pid>/status`, `smaps_rollup`, `smaps` | RSS/PSS/USS, swap, huge pages, détail par VMA |
| `/proc/<pid>/maps`, `numa_maps` | Mappings et placement NUMA |
| `/sys/fs/cgroup/.../memory.*` | Comptage, limites, événements, PSI, `stat`, `peak`, `reclaim` |
| `/sys/fs/cgroup/.../cgroup.*` | Contrôleurs, `subtree_control`, `procs`, `kill`, `freeze` |
| `/sys/kernel/mm/transparent_hugepage/` | Mode THP, defrag, khugepaged |
| `/proc/sys/vm/nr_hugepages`, `/sys/devices/system/node/node*/hugepages/` | Pools HugeTLB |
| `/sys/kernel/mm/ksm/` | KSM (`run`, `pages_shared`, `pages_sharing`, `pages_unshared`) |
| `/proc/sys/vm/dirty_*`, `swappiness`, `overcommit_*`, `min_free_kbytes` | Politique VM |
| `/proc/sys/kernel/` (`core_pattern`, `yama/ptrace_scope`) | Core dumps et `ptrace` |
| `/dev/shm`, `ipcs -m`, `lsof +L1` | Mémoire partagée, fichiers supprimés encore ouverts |
| `/proc/<pid>/fd`, `/proc/<pid>/coredump_filter` | Fds ouverts, contenu des core dumps |

### D.4 Règles de décision rapides

| Observation | Interprétation | Première action |
|---|---|---|
| **RAM pleine mais `MemAvailable` bas + PSI `full` élevé** | pression réelle | réduire le working set, ajouter de la mémoire/limite, traiter reclaim/swap/compaction |
| **`memory.current` proche de `max`, beaucoup de `file`** | cache récupérable | vérifier `file_dirty`/`file_writeback` ; souvent sain |
| **`file_dirty`/`file_writeback` élevés, latence d'écriture** | stockage/writeback saturé | réduire le débit d'écriture, vérifier le stockage, regroupement de `fsync` |
| **`OOMKilled`** | OOM de cgroup, de pod ou du nœud | identifier le niveau, lire `memory.events`, `dmesg`, événements kubelet, courbes |
| **Code 137 sans `OOMKilled`** | `SIGKILL` externe (sonde, delete, préemption…) | corréler avec les événements et l'orchestrateur |
| **Croissance lente non liée à la charge** | fuite probable | profiler la heap, vérifier shmem, threads, connexions, caches |
| **Latence sous charge, CPU calme** | reclaim direct, compaction, swap, dirty pages | lire PSI, `allocstall`, `compact_stall`, `pgmajfault`, `Dirty` |
| **`MemAvailable` élevé mais huge page impossible** | fragmentation physique | `buddyinfo`, `compact_*`, réserver tôt, pool hugetlb |
| **RSS élevé mais PSS bas** | beaucoup de pages partagées | vérifier `smaps`, shmem, bibliothèques, COW |
| **Secrets** | swap, core, logs, env, tmpfs, KSM | swap chiffré, `RLIMIT_CORE=0`, `PR_SET_DUMPABLE=0`, `MADV_DONTDUMP`, `mlock`/`memfd_secret`, KSM maîtrisé |
| **Multi-tenant** | voisins, pressions corrélées, canaux auxiliaires | `low/min` pour les garanties, `high/max` pour les autres, `oom.group`, éviction et nœuds dédiés |

---

## Annexe E — Corrigés des TP et de l'examen

> Les valeurs dépendent du noyau, de la distribution et de la machine. Les corrigés donnent la **démarche** et le **raisonnement** attendus, pas une magie reproductible au chiffre près.

### E.1 TP 1 — Attribuer la mémoire d'un processus

**Ce que tu dois voir** (les tailles sont celles de ton programme : 128 ou 256 Mio selon les phases) :

| Allocation | Compteur principal | Cgroup payeur | Récupérable sous pression ? |
|---|---|---|---|
| Anonyme privée touchée (`memset`) | `RssAnon` / `Anonymous`, RSS ≈ PSS ≈ USS | créateur/écrivain | oui si swap, sinon non |
| Fichier `MAP_SHARED` touché | `RssFile`, `Shared_Clean` ou `Shared_Dirty` ; page cache | cgroup qui a chargé la page | oui après writeback |
| `shm_open` touché | `RssShmem` / `Shmem` | **cgroup créateur** | oui via swap si autorisé |
| Anonyme hérité après `fork` sans écriture | RSS compté chez les deux, PSS divisé par deux, USS bas | cgroup du père/créateur | oui si swap |
| Anonyme copié après écriture enfant | `Private_Dirty` chez l'enfant, PSS du père remonte | cgroup de l'enfant pour les copies | oui si swap |

**Défauts de page** :

- `malloc` puis `memset` : `minflt` augmente (pages anonymes + PTE) ; `majflt` ≈ 0.
- fichier froid lu par `mmap` : `minflt` et `majflt` augmentent ; deuxième passe : `majflt` retombe à 0 (cache chaud).
- `fork` sans écriture : peu de défauts ; `fork` avec écriture de l'enfant : défauts mineurs (COW), pas de défauts majeurs.
- Avant de toucher les pages, `VmRSS` reste bas : c'est normal, la VMA ne consomme pas de RAM.

**Pièges** : mesurer avant le toucher ; `smaps_rollup` absent sur vieux noyau (lire `smaps`) ; le compilateur peut supprimer un `memset` inutile ; le RSS de l'enfant avant écriture ne montre pas encore le COW ; shmem compté dans le RSS de chaque mappeur mais **une seule fois** dans le cgroup créateur.

### E.2 TP 2 — `mmap`, page cache, reclaim

**Lecture** :

- `mmap` sans `MAP_POPULATE` génère des défauts mineurs au parcours ; avec `MAP_POPULATE`, le coût est déplacé au début du mapping.
- `read` copie dans le buffer utilisateur et peut déclencher le readahead ; les défauts de page du processus sont peu visibles, mais la copie coûte.
- Pour un accès séquentiel unique, `read` et `mmap` sont souvent proches ; pour des accès aléatoires répétés sur pages chaudes, `mmap` évite les copies.
- `MADV_RANDOM` limite le readahead : utile en accès aléatoire, néfaste en séquentiel.

**Écriture** :

- `write` copie dans le page cache et marque les pages sales ; `Dirty` monte jusqu'au writeback ou `fsync`.
- `mmap(MAP_SHARED)` + écriture salit les pages de la même façon ; `msync(MS_SYNC)` force l'écriture.
- `MAP_PRIVATE` ne propage rien au fichier (COW).
- `mmap` d'un fichier tronqué peut provoquer `SIGBUS` au-delà de la nouvelle taille.

**Sous pression** :

- Dans un cgroup avec `memory.max`, le page cache propre est récupéré en premier (`pgscan`/`pgsteal` sur `file`).
- Les pages sales bloquent le reclaim jusqu'au writeback.
- Si le cgroup est rempli d'anonyme non swappable (`swap.max=0`), le cache ne suffit plus et l'OOM approche.
- `posix_fadvise(DONTNEED)` ou `madvise(DONTNEED)` peut réduire la résidence du fichier ; sur de l'anonyme, `MADV_DONTNEED` **perd le contenu**.
- `MADV_FREE` marque l'anonyme libérable paresseusement ; `MADV_PAGEOUT` exige du swap et coûte cher.

**Pièges** : `drop_caches` global n'est pas représentatif et interdit en production ; le fichier reste chaud après le premier passage ; ne pas confondre `DONTNEED` sur anon et sur fichier ; ne pas oublier que shmem/tmpfs est swappable.

### E.3 TP 3 — Fragmentation, THP, hugetlbfs

**Fragmentation** : après de nombreuses allocations de 4 Kio puis libération d'une sur deux, `/proc/buddyinfo` montre peu de blocs d'ordre élevé (ordre 9 = 2 Mio) alors que la mémoire libre totale reste importante. Une allocation contiguë de 2 Mio peut déclencher une compaction (`compact_stall` augmente), réussir après migration, ou échouer (`compact_fail`). Le temps d'allocation augmente. Les allocateurs utilisateur masquent parfois la fragmentation en réutilisant leurs blocs ; tester avec `mmap`/huge pages est plus direct.

**THP** :

- Sans `MADV_HUGEPAGE` ou avec `enabled=never`, `AnonHugePages` reste bas.
- En `madvise` + `MADV_HUGEPAGE` (ou `always`), une allocation alignée et pré-touchée peut obtenir des pages de 2 Mio : `thp_fault_alloc` augmente.
- `MADV_COLLAPSE` force un repliement synchrone (coûteux) ; `MADV_NOHUGEPAGE` l'évite.
- Un échec de compaction laisse des pages de 4 Kio : `thp_fault_fallback` augmente.
- Sous cgroup avec `memory.max`, la compaction peut être limitée par la limite ou provoquer des pics de latence.

**Hugetlbfs** :

- Si `nr_hugepages=0` ou pool insuffisant, `mmap(MAP_HUGETLB)` échoue immédiatement en `ENOMEM` (sauf overcommit hugetlb).
- Après réservation, le mapping réussi montre `HugetlbPages` dans `smaps_rollup`, `HugePages_Free` diminue, `numastat -m` montre la répartition par nœud.
- Une page hugetlb allouée sur un nœud distant reste distante.

**Pièges** : `nr_hugepages` global ne se répartit pas toujours équitablement entre nœuds ; une réservation à chaud peut échouer si la mémoire est fragmentée ; un pool surdimensionné est non récupérable ; `mlockall` peut échouer sur `RLIMIT_MEMLOCK`.

### E.4 TP 4 — cgroups v2

**Création** :

- `stat -fc %T /sys/fs/cgroup` doit afficher `cgroup2fs`.
- `echo '+memory' > cgroup.subtree_control` dans le parent rend `memory` disponible aux enfants.
- Un cgroup qui distribue des contrôleurs ne peut pas contenir de processus : les déplacer dans un enfant ou retirer le contrôleur.
- `systemd-run --scope -p MemoryMax=...` crée un scope avec un cgroup propre ; `systemctl show -p ControlGroup` et `systemd-cgls` donnent le chemin réel.

**Délégation** :

- `Delegate=yes` (ou `chown` du répertoire et des fichiers de contrôle nécessaires) permet à l'utilisateur du service de créer des sous-cgroups et d'y écrire des limites.
- Les contrôleurs disponibles dépendent de ceux que le parent a activés.
- Un processus non privilégié ne peut pas écrire hors de son sous-arbre délégué.
- Un `chown` sauvage sur la racine ou sur des cgroups non délégués casse l'isolation.

**Pièges** : cgroup v1/hybride ; chemin réel différent de celui attendu ; processus restants qui empêchent `rmdir` ; `cgroup.kill` brutal ; `memory.max` du parent qui s'applique aussi aux enfants ; oublier `memory.swap.max`.

### E.5 TP 5 — Pression et OOM

**Chronologie attendue** :

1. `memory.current` augmente jusqu'à `memory.max`.
2. Le reclaim tente de récupérer du cache (propre puis sale).
3. S'il n'y a que de l'anonyme non swappable (`swap.max=0`), `memory.events max` augmente, puis `oom`/`oom_kill` (et `oom_group_kill` si `oom.group=1`).
4. Le processus est tué par `SIGKILL` (code 137). `memory.peak` reste au pic. `memory.pressure` `some`/`full` augmentent pendant la pression.

**Avec `memory.high` plus bas que `max`** : les allocations sont ralenties et le reclaim devient agressif avant d'atteindre `max` ; `high` s'incrémente, le programme ralentit, mais il n'y a pas d'OOM direct. Si la pression persiste et que `max` est fixé, l'OOM peut quand même survenir. Sans `max`, le cgroup peut consommer jusqu'à ce que le parent ou le nœud réagisse.

**Avec du page cache** : `file` monte et le reclaim peut l'évincer sans OOM ; les pages sales peuvent bloquer. Avec `memory.min/low` sur un cgroup protégé, le reclaim des parents l'épargne et l'agresseur non protégé est récupéré en premier. `memory.reclaim` réduit `file` (ou l'anonyme swappable) de façon proactive ; demander plus que le récupérable ne crée pas de mémoire.

**Dimensionnement du service exemple** : working set 120 Mio, pic 180 Mio, fichiers 200 Mio de cache. `memory.max` au moins 180 Mio + marge (par exemple **256–300 Mio**), `memory.high` vers **200–240 Mio**, `swap.max=0` si la latence ne tolère pas le swap, `oom.group=1` pour le pod ; surveiller `file_dirty`/`file_writeback` et PSI.

### E.6 TP 6 — Audit et dimensionnement

Un bon rapport contient : l'inventaire (noyau, cgroup v2, swap, overcommit, THP, KSM, huge pages, dirty ratios, réservations Kubernetes), les mesures par service et par nœud sur une fenêtre représentative, l'analyse des risques, un dimensionnement justifié (requests, limits, `high`, `swap.max`, tmpfs/`emptyDir`), un scénario de saturation testé, un plan d'action priorisé et les limites de l'audit.

**Erreurs fréquentes à corriger** :

- confondre working set et usage total ;
- ignorer le cache sale ou les sidecars ;
- proposer une limite égale au pic sans marge ;
- ne pas vérifier les limites du nœud et les DaemonSets ;
- oublier la sécurité : secrets, core dumps, KSM, tmpfs, privilèges.

---

### E.7 Corrigé de l'examen — Partie 1

**1. Somme des RSS > mémoire physique.** Les pages partagées (page cache mappé, shmem, bibliothèques, COW) sont comptées dans le RSS de **chaque** processus, et le RSS inclut des pages récupérables. Indicateurs plus justes : **PSS**, **USS**, `memory.current`/`memory.stat` par cgroup, `MemAvailable`, `smaps` pour la cartographie.

**2. Types de pages.**

| Type | Où c'est compté | Récupérable ? |
|---|---|---|
| Anon privé | cgroup du processus (`anon`, `RssAnon`) | via swap, sinon non (OOM) |
| Anon partagé (shmem) | cgroup **créateur** (`shmem ⊂ file`), RSS des mappeurs | via swap si autorisé |
| Page cache fichier | cgroup qui a chargé la page (`file`) | oui si propre ; writeback d'abord si sale |
| Slab noyau | `Slab` / `SReclaimable` / `SUnreclaim`, partie attribuée au cgroup (`slab`) | partiellement : dentries/inodes oui, `SUnreclaim` non |

**3. `free` et `MemAvailable`.** `used` inclut une partie du cache et du shmem ; `MemAvailable` estime ce qui est mobilisable sans swap. Une application qui lit beaucoup de fichiers peut avoir un cache élevé (sain), mais si elle dépend de ce cache pour ses performances, son éviction dégrade la latence ; un cache sale peut aussi bloquer le reclaim. Il faut donc lire `MemAvailable`, `file_dirty`, `Shmem`, `SUnreclaim` et **PSI**, pas `used` seul.

**4. `memory.high` et `memory.max`.** `high` déclenche reclaim agressif et throttling sans OOM direct : les allocations sont ralenties, la latence augmente, les pages sont récupérées. `max` est la limite dure qui mène à l'OOM si le reclaim échoue. Un `high` trop bas dégrade le service en permanence **sans tuer de processus**, ce qui le rend dangereux : les tableaux de bord classiques ne montrent pas d'OOM.

**5. OOM avec du page cache.** Seules les pages récupérables peuvent être libérées : page cache propre, anonyme avec swap disponible, slab récupérable. Ne sont pas (ou difficilement) récupérables : anonyme sans swap (`swap.max=0`), `mlock`, `unevictable`, shmem sans swap, pages sales bloquées par un stockage saturé, hugetlb, slab non récupérable, structures noyau. Si `memory.current` est dominé par ces pages, le reclaim échoue et l'OOM survient.

**6. No internal processes.** Un cgroup qui active des contrôleurs de domaine dans `subtree_control` ne peut pas contenir de processus (hors racine), car les ressources doivent être réparties entre ses enfants ; sinon la part du parent et celles des enfants seraient ambiguës. Le noyau renvoie `EBUSY` à l'écriture dans `cgroup.procs`. Les processus vivent dans des feuilles ou des cgroups sans contrôleurs distribués.

**7. `/dev/shm` et swap.** tmpfs utilise shmem, éligible au swap comme l'anonyme. Si le swap est actif et autorisé dans le cgroup, des pages de `/dev/shm` peuvent être écrites sur le disque de swap → fuite possible d'un secret. Utiliser un swap chiffré, `mlock`/`memfd_secret`, limiter la durée de vie, supprimer les core dumps, éviter les logs.

**8. `memory.current` après lecture.** Le page cache des fichiers lus est facturé au cgroup qui a chargé les pages : `memory.current` augmente sans allocation anonyme. C'est récupérable sous pression, mais cela peut causer du reclaim, de la latence, et brouiller une lecture naïve de l'occupation.

**9. Requests Kubernetes.** Elles servent à la planification et à certaines protections (`memory.min/low`), mais ne plafonnent pas l'usage. Les limites du pod, du nœud, l'éviction kubelet, les OOM de pod/nœud, les sidecars, les DaemonSets et la sursouscription peuvent tuer un pod même si ses requests sont respectées.

**10. Fragmentation.** `MemAvailable` compte les pages libres, pas leur **contiguïté**. Une huge page exige un bloc physiquement contigu (ordre 9 pour 2 Mio) ; la fragmentation peut l'empêcher, déclenchant compaction puis repli/échec malgré une mémoire libre abondante.

---

### E.8 Corrigé de l'examen — Partie 2

#### Exercice 2.1 — Lecture de compteurs (12 points)

**1. Commentaire.** `memory.current = 510M` sur `max = 512M` : le cgroup est presque au plafond, mais la composition montre `file=220M` (dont `file_dirty=40M` et `file_writeback=20M`), `anon=260M`, `shmem=30M` (déjà dans `file`), `slab=12M`, noyau additionnel, `unevictable=8M`.

- `memory.current ≈ anon 260 + file 220 + slab 12 + pagetables 4 + kernel_stack 2 ≈ 498 Mio` ; l'écart avec 510 Mio vient des autres postes noyau attribués et des arrondis. **On ne rajoute pas `shmem`** : il est déjà dans `file`.
- **Pas de danger immédiat** si le cache propre est évincé à temps : sur 220 Mio de `file`, 30 Mio sont du shmem non swappable ici (`swap.max=0`), et 60 Mio sont sales (`dirty` + `writeback`), donc retardés par l'I/O. Le cache fichier **propre** restant (environ 130 Mio) est la principale soupape.
- `max=120` signifie que le cgroup a atteint `memory.max` **120 fois** (cumul) et a dû réclamer/allouer sous pression ; `oom=0` et `oom_kill=0` indiquent qu'aucun OOM n'a encore eu lieu. Ce n'est pas un nombre de tués.
- La marge est très faible et les pages sales peuvent bloquer le reclaim : le risque est réel, surtout si l'anonyme augmente.

**2. Pages récupérables / bloquantes.**

- **Priorité** : `file` propre (éviction immédiate, sans I/O).
- **Bloqué** : `file_dirty` (40 Mio) doit d'abord être écrit ; `file_writeback` (20 Mio) est en cours d'écriture ; si le stockage sature, le reclaim attend.
- **Non récupérable** : `anon=260M` (pas de swap), `shmem=30M` (non swappable ici), `unevictable=8M`, `slab_unreclaimable` et noyau non récupérable.
- Le `slab` (12 Mio) n'est que partiellement récupérable selon les caches.
- **Si le service lit en continu des fichiers tout en allouant de l'anonyme** : le page cache est évincé au profit de l'anonyme ; bientôt il ne reste plus de cache propre à évincer, l'anonyme non swappable dépasse la capacité restante, `max` s'incrémente en boucle, puis l'OOM survient.

**3. Actions.**

- **Sans changer la limite** :
  1. réduire le working set anonyme (pools, streaming, libérer les buffers, corriger une fuite) ;
  2. réduire/étaler les écritures sales (regrouper les `fsync`, ralentir le débit, augmenter la cadence de writeback) et éviter de lire des fichiers inutiles (`posix_fadvise(DONTNEED)` après usage, streaming) ;
  3. éventuellement limiter la taille des buffers ou utiliser `mmap` avec un parcours maîtrisé, et vérifier la pression avec `memory.pressure`.
- **Dimensionnement** : augmenter `memory.max` selon le pic de working set + marge (par exemple si l'anonyme de pointe monte à 400 Mio avec 100 Mio de cache utile, viser 600–700 Mio). Ajouter `swap.max` seulement si la latence le tolère ; pour un service critique, préférer réduire l'anonyme. Si l'anonyme croît sans fin, aucune limite ne suffira sans corriger la fuite ou le besoin.

#### Exercice 2.2 — Hiérarchie de cgroups (10 points)

**1. Hypothèses de niveau.**

- **Conteneur `A`** : `A` utilise 280 Mio pour une limite de 300 Mio — proche mais pas au-dessus. Un pic de cache/slab ou une allocation a pu le faire dépasser ; mais cela n'explique pas la mort de `B`.
- **Conteneur `B`** : 60 Mio pour une limite de 200 Mio — peu probable qu'il ait dépassé sa propre limite.
- **Pod `P`** : la somme `A + B = 340 Mio` est sous la limite de 500 Mio, mais **le page cache, le slab, le shmem, les sidecars ou un autre conteneur** peuvent compléter jusqu'à 500 Mio. Un OOM du pod avec `oom.group=1` tue alors **tous** les processus du pod, y compris `B`. C'est l'hypothèse la plus cohérente avec « `A` et `B` tués ensemble » et `oom_kill` dans les événements du pod.
- **Parent (QoS/slice)** : une limite parente plus basse que 500 Mio peut être franchie par `P` + ses voisins ; `oom_memcg` désignerait le parent et `task_memcg` le pod. Le noyau peut alors tuer des processus du pod.
- **Nœud** : pression globale (`CONSTRAINT_NODE`), éviction kubelet (`Evicted`, pas `oom_kill` de cgroup). À vérifier séparément.

**Comment vérifier** : lire `memory.events` et `memory.events.local` de `A`, `B`, `P` et de tous les ancêtres (delta sur la fenêtre) ; `memory.peak`, `memory.stat` de `P` ; `oom.group` effectif ; `dmesg` (`oom_memcg`, `task_memcg`, `CONSTRAINT_MEMCG`/`CONSTRAINT_NODE`) ; `kubectl describe pod` et événements ; `kubectl describe node` et courbes working set/limites ; `journalctl -u kubelet`.

**2. `memory.oom.group=1`.** Si le pod atteint sa limite et que le reclaim échoue, le noyau tue **toutes** les tâches du pod (`oom_group_kill`), ce qui donne un redémarrage propre et cohérent. Sans cette option, le noyau tue **un ou plusieurs processus** selon `oom_badness`/`oom_score_adj` — souvent le plus gros, `A` — et `B` ou un sidecar peut survivre dans un état incohérent. Attention : si l'OOM vient du **conteneur** `A` lui-même, `oom.group` du pod ne s'applique pas forcément à ce niveau ; vérifier la configuration effective à chaque niveau.

**3. Éviter que `B` meure à cause de `A`.**

- Donner des **requests réalistes** à `A` et `B` (par exemple `A` 300 Mio, `B` 80 Mio) pour que la planification et les protections correspondent au besoin réel.
- Utiliser **`memory.low`/`min`** sur `B` (et/ou sur sa charge garantie) pour que le reclaim du parent l'épargne tant que la pression reste maîtrisable ; `min` est une garantie dure, `low` best-effort. Attention : ces protections ne valent pas contre la limite propre de `B`.
- Mettre **`memory.high`** sur `A` pour le freiner avant la limite du pod, et **`memory.oom.group=1`** sur le pod pour un redémarrage propre si l'OOM est inévitable.
- Vérifier la somme des limites et des protections du pod et du parent : `min(A) + min(B) + …` doit rester ≤ mémoire garantie ; sinon les protections sont illusoires.
- Séparer les charges critiques dans des pods (voire des nœuds) dédiés et éviter qu'un conteneur bavard partage le cycle de vie d'un conteneur indispensable.

#### Exercice 2.3 — PSI et alertes (8 points)

**1. Interprétation.** `MemAvailable` à 5 %, PSI global `some=40`, `full=10` : il y a une **pression mémoire réelle au niveau du nœud**. `some=40` signifie que pendant 40 % du temps (moyenne), au moins une tâche a été retardée ; `full=10` que pendant 10 % du temps, plus aucune tâche non inactive n'a progressé. Les cgroups `S1` et `S2` peuvent afficher `full=0` parce que leur propre hiérarchie n'est pas directement throttlée : la pression vient du **nœud** (reclaim global, mémoire noyau, DaemonSets, autres cgroups, cache sale, swap), et le PSI d'un cgroup ne capture pas toute l'attente globale. Leurs working sets (2 et 1 Gio) sont proches de leurs limites (2,2 et 1,1 Gio), mais ils peuvent n'avoir atteint ni `high` ni `max` dans leur cgroup. Il faut corréler : `/proc/pressure/memory` du nœud, PSI et `memory.events` de tous les cgroups, `MemAvailable`, `Dirty`, `Slab`, `PageTables`, swap, DaemonSets, `MemoryPressure`.

**2. Alertes et actions.**

- **Alertes** :
  - PSI **nœud** `some`/`full` au-delà d'un seuil tenu quelques minutes, et `MemAvailable` sous un seuil avec tendance ;
  - `MemoryPressure` Kubernetes, événements `Evicted`, OOM (`CONSTRAINT_NODE`) ;
  - working set / limite et PSI de chaque service, `memory.events` en delta ;
  - `Dirty`/`Writeback`, `SUnreclaim`, `PageTables`, swap et I/O.
- **Actions** : identifier le consommateur (cgroups, DaemonSets, cache sale, noyau, autre pod), réduire le cache sale ou les écritures, déplacer/limiter des charges, augmenter la capacité ou améliorer la répartition, vérifier une fuite, ajuster requests/limits et protections, ajouter une marge N+1, tester à nouveau.
- **Pourquoi `usage > 80 %` est insuffisant** : avec le page cache, un usage élevé peut être parfaitement sain ; inversement, une pression réelle peut exister à 60–70 % d'usage avec beaucoup de mémoire non récupérable. Ce seuil ne dit rien sur **qui souffre** ni sur **la marge réelle**. Les signaux PSI, working set, `events` et tendance sont plus pertinents.

---

### E.9 Corrigé de l'examen — Partie 3

#### Cas 1 — Le conteneur tué chaque nuit (20 points)

**1. Causes plausibles (au moins quatre), par niveau.**

- **Limite conteneur (cause principale)** : le working set monte à **1,8 Go** les jours de forte volumétrie pour une limite de **1,5 Go** ; le dépassement est structurel, pas accidentel.
- **Pod / volumes** : le volume **`emptyDir` mémoire de 256 Mio** et le **sidecar de 50 Mio** s'ajoutent à la pression et comptent dans le budget du pod/conteneur ; si le volume est monté dans le conteneur principal, le shmem qu'il contient est facturé à ce conteneur.
- **Code** : lecture complète des CSV de 5 Go, index en mémoire non borné qui grandit avec la volumétrie, absence de streaming/partitionnement ; le pic est corrélé à la taille des fichiers.
- **Nœud** : le nœud est déjà sous pression (autres pods, DaemonSets) ; il peut évincer (`Evicted`) ou déclencher un OOM global (`CONSTRAINT_NODE`) avant que la limite du conteneur ne soit atteinte.
- **Configuration** : aucune **request** → planification et protection mauvaises ; QoS **Burstable** → éviction plus probable en pression ; pas de `memory.high` pour lisser ; le sidecar peut survivre seul (pas de `oom.group`).
- **Cache / comptabilité** : le page cache des CSV lus et le shmem du volume mémoire peuvent rapprocher `memory.current` de la limite sans que le RSS du processus ne le montre.

**2. Plan de diagnostic sans perturber la production.**

- **Constater** : `kubectl describe pod <pod>` (raison `OOMKilled`, code 137, événements, `Last State`), `kubectl get pod -o yaml` (requests/limits/QoS/volumes/sidecars), `kubectl logs <pod> --previous` et logs du sidecar.
- **Nœud** : `kubectl describe node <nœud>` (conditions `MemoryPressure`, `Allocatable`, `Allocated resources`, réservations), `kubectl get events -A --sort-by=.lastTimestamp`, `journalctl -u kubelet --since '...'`, `dmesg -T | tail -100` (chercher `CONSTRAINT_MEMCG`/`CONSTRAINT_NODE`, `oom_memcg`, `task_memcg`, `anon-rss`, `file-rss`, `shmem-rss`).
- **Courbes** (cAdvisor/Prometheus) sur la fenêtre de 3 h : `container_memory_working_set_bytes`, `container_memory_usage_bytes`, `container_memory_rss`, `container_memory_cache`, `container_memory_swap`, `container_spec_memory_limit_bytes`, par conteneur **et** pour le pod ; côté nœud : `MemAvailable`, PSI, `Dirty`, `SUnreclaim`, `Evicted`.
- **Cgroup si encore accessible** : `memory.peak`, `memory.events` (delta), `memory.stat` (`anon`, `file`, `shmem`, `slab`, `file_dirty`, `inactive_file`), `memory.pressure` ; `oom.group`.
- **Corréler** l'heure de l'OOM avec le début du batch, la volumétrie du jour, les déploiements, la charge du nœud, le côté daytime/3 h.
- **Ne pas relancer le batch en production** : reproduire en pré-production avec la même volumétrie et les mêmes limites, ou un échantillon représentatif ; collecter les preuves **avant** de supprimer le pod (les compteurs et l'UID disparaissent à la recréation).

**3. Correctifs.**

- **Court terme, sans refonte** :
  - porter la limite du conteneur au-dessus du pic observé avec marge : par exemple **1,8 Go → 2,0–2,2 Go** si le nœud a la capacité, et donner une **request réaliste** (par exemple 1,5 Go) pour une meilleure planification/protection ;
  - vérifier la somme (conteneur + sidecar + volume + autres pods) par rapport à l'`allocatable` du nœud ; si le nœud n'a pas la marge, déplacer le batch vers un nœud dédié ou une fenêtre/partition moins chargée ;
  - **supprimer ou réduire** le volume `emptyDir` mémoire s'il n'est pas indispensable (ou le remplacer par un `emptyDir` disque / volume persistant), et donner une **limite au sidecar** ;
  - borner l'index/cache en mémoire, libérer les buffers après chaque lot, passer les lectures en **streaming par blocs** (ne jamais charger 5 Go en RAM) ;
  - ajouter **`memory.high`** (par exemple 80–90 % de `max`) pour déclencher le reclaim et freiner avant l'OOM, et **`memory.oom.group=1`** pour que le sidecar ne survive pas seul à un OOM du pod ;
  - éventuellement `swap.max` si la latence du batch le tolère (pas pour un service critique).
- **Refonte ciblée** :
  - pipeline **stream/MapReduce local** : lire les CSV par partitions, construire un index partiel ou un index sur disque compact (par exemple base embarquée ou fichiers triés), fusionner à la fin ;
  - index **compressé** et borné, ou index externe, avec suivi de la mémoire par lot et **checkpoint/reprise** ;
  - pools de buffers réutilisés, pas de rétention de références ; tests de volumétrie max et dimensionnement sur le **pire cas** ; éventuellement séparer le traitement en plusieurs pods/tâches.

**4. Vérification après correction et non-régression.**

- Rejouer en pré-production une nuit de **forte volumétrie** (même taille de CSV, même parallélisme) avec les nouvelles limites/requests/volumes ; vérifier que le pic de working set reste **sous la limite avec marge** (par exemple ratio < 0,8–0,85), que `memory.events` (`high`, `max`, `oom_kill`) reste à zéro (ou `high` seulement de façon brève et attendue), que le PSI reste bas, que la durée et les résultats sont corrects et que le nœud ne passe pas en `MemoryPressure`.
- **Tests de non-régression** : test de charge avec la volumétrie maximale, seuil d'alerte sur working set/limite et PSI, revue de code sur les allocations et le parsing CSV, test de reprise après crash/checkpoint, surveillance du sidecar et du volume, et vérification que le correctif de volume n'a pas réintroduit de shmem dans le budget du conteneur.

#### Cas 2 — « La mémoire n'est pas utilisée mais le service s'arrête » (20 points)

**1. Pourquoi le service peut être tué alors que la mémoire « ne semble pas pleine ».**

- **Limite conteneur** : `memory.current` inclut le **page cache** (250 Mio) et la **mémoire noyau attribuée** ; 700 Mio de working set RSS + 250 Mio de page cache + noyau/shmem peut approcher **1 Go**. `kubectl top` affiche 700–800 Mio car il est échantillonné, arrondi et peut montrer le working set, pas le pic exact ni la composition.
- **Workers `multiprocessing`** : chaque worker a son propre espace ; le RSS du processus parent ne montre pas la somme. Le working set réel est la somme des workers + cache.
- **Cache applicatif non borné** : c'est de l'anonyme, non récupérable, qui pousse le working set et `memory.events` (`high`/`max`).
- **Pod** : sidecars, volumes, conteneurs additionnels ; une limite agrégée de pod (si elle existe) peut être atteinte.
- **Nœud** : `MemoryPressure` intermittent, DaemonSet de logs, autres pods → **éviction kubelet** (`Evicted`) ou **OOM global** (`CONSTRAINT_NODE`), même si le conteneur n'a pas atteint sa limite.
- **Code 137** : `SIGKILL` ; ici `oom_kill=2` dans le cgroup confirme au moins deux OOM de cgroup, mais il faut vérifier qu'il n'y a pas aussi des SIGKILL externes.

**2. Effet du page cache et du cache applicatif non borné.**

- Le **page cache** (`file`) est récupérable s'il est propre : il ne devrait pas tuer le service, mais il compte dans `memory.current` et peut le faire paraître plein ; s'il est **sale**, il bloque le reclaim et augmente la latence. S'il est utile aux performances, son éviction peut dégrader le service.
- Le **cache applicatif non borné** est de l'**anonyme** : non récupérable sans swap ; il contribue directement au working set et rapproche l'OOM. C'est le suspect principal ici.
- **Les distinguer** : `memory.stat` (`file` vs `anon`), cAdvisor (`container_memory_cache` vs `container_memory_rss`), `smaps_rollup` par processus, courbe d'évolution (le cache applicatif croît avec les requêtes et ne redescend pas ; le page cache suit les lectures de fichiers), `file_dirty`/`file_writeback` pour le cache sale, `memory.pressure`/`memory.events` pour la pression. Après un pic de trafic, le `file` baisse sous reclaim tandis que l'`anon` du cache applicatif reste.

**3. Stratégie de dimensionnement et de limitation.**

- **Mesurer** le working set total (tous workers + sidecar + noyau) sur un cycle complet, et le pic ; ne pas se fier au seul RSS du parent.
- **Borner le cache applicatif** : taille maximale, politique LRU/TTL, entrées expirées, métriques de hit/miss ; ne jamais le laisser croître avec le nombre de requêtes.
- **Limiter les workers** et la mémoire par worker ; éviter de dupliquer les données entre workers (partage en lecture seule, shmem maîtrisé, streaming), ou passer à un modèle asynchrone/à thread pool si pertinent.
- **Requests et limits** : par exemple, si le pic total est ~1,1 Go et le régime ~800 Mio, viser une request ~900 Mio et une limite ~1,3–1,5 Go (avec vérification de la capacité du nœud), ou plusieurs réplicas plus petits si un seul pod ne tient pas ; `Guaranteed` pour une charge critique si la capacité le permet.
- **`memory.high`** : entre le régime et `max` (par exemple 80–90 % de `max`) pour throttler et réclamer avant l'OOM ; tester que `high` ne s'incrémente pas en permanence au repos.
- **Alertes** : working set/limite, PSI, `memory.events` en delta, redémarrages, tendance ; pas `usage > 80 %` seul. Surveiller la marge du nœud et les évictions.
- **Vérifier le nœud** : DaemonSets, réservations, `MemoryPressure`, somme des working sets ; on peut être tué par le nœud sans avoir atteint sa limite.

**4. Vérifications de sécurité mémoire.**

- **Secrets** : pas de secrets dans les logs, variables d'environnement, images ou manifestes en clair ; préférer des volumes `secret` en lecture seule, un gestionnaire de secrets, une rotation courte ; vérifier `/proc/<pid>/environ` et les logs de crash.
- **Core dumps** : `RLIMIT_CORE=0` / `LimitCORE=0`, `PR_SET_DUMPABLE=0`, `MADV_DONTDUMP` pour les zones sensibles, `coredump_filter` adapté, `core_pattern` contrôlé (pas de collecteur tiers non maîtrisé).
- **Swap** : chiffré ou désactivé ; si le nœud swappe, des pages anonymes de secrets peuvent finir sur disque.
- **KSM** : désactivé ou limité sur le nœud, `MADV_UNMERGEABLE` / `PR_SET_MEMORY_MERGE=0` pour les zones sensibles ; canaux auxiliaires possibles en multi-tenant hostile.
- **tmpfs / `/dev/shm` / `emptyDir` mémoire** : taille limitée (`sizeLimit`), pas de partage avec l'hôte (`hostPath` interdit), permissions restrictives, nettoyage ; leur contenu compte dans le cgroup.
- **Privilèges et isolation** : non-root, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`, pas de `hostPID`/`hostIPC`/`hostPath` sensible, seccomp/AppArmor/SELinux, `cgroupns` privé, pas d'accès en écriture aux cgroups de l'hôte.
- **`memfd_secret`** : à évaluer si disponible et supporté pour les secrets critiques ; ce n'est pas un substitut aux contrôles précédents.

---

> **À retenir de l'annexe E** : un bon correctif commence toujours par **nommer le niveau et le type de page**, puis par une **preuve** (compteur, courbe, ligne `dmesg`), avant de proposer une valeur. C'est cette démarche qui distingue un diagnostic d'une devinette.

---

> [← Examen final](10-examen-final.md) · [Index](README.md)
