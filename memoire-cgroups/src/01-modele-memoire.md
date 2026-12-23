# Module 1 — Modèle mémoire Linux et comptabilité

> **Objectifs**
>
> - Décrire le chemin d'une adresse virtuelle vers la mémoire physique et les objets noyau associés (VMA, PTE, page, page cache, shmem).
> - Distinguer les types de pages et comprendre leur comptage : anon, file, shmem, slab, noyau, non récupérable.
> - Interpréter RSS, PSS, USS, `smaps_rollup`, `/proc/meminfo`, `/proc/vmstat` et les compteurs de mémoire d'un cgroup.
> - Comprendre overcommit, OOM score, commit limit et pourquoi `free` peut être trompeur.
> - Réaliser le TP 1 : attribuer la mémoire d'un processus et suivre ses défauts de page.

**Durée** : 4 h · **Prérequis** : Linux en production · **TP associé** : TP 1.

## 1.1 De l'adresse virtuelle à la page physique

Chaque processus possède un espace virtuel découpé en **VMA** (*Virtual Memory Areas*) : des plages contiguës de même protection (lecture/écriture/exécution) et de même origine (fichier, anonyme, pile, tas, mapping). `cat /proc/<pid>/maps` les montre ; `smaps` et `smaps_rollup` ajoutent les statistiques par VMA.

Une adresse virtuelle n'a pas de page physique tant qu'elle n'est pas touchée (allocation paresseuse). Le **page fault** (défaut de page) intervient :

- **mineur** : la page est déjà en page cache ou anonyme résidente, il faut établir la PTE et le mapping ;
- **majeur** : la page doit être lue depuis le stockage (ou swap) ;
- **anonyme** : il faut allouer une page physique et l'initialiser à zéro ;
- **COW** : après `fork`, la page est partagée en lecture et copiée à la première écriture ;
- **shmem/tmpfs** : allocation dans le page cache partagé, comptée comme shmem ;
- **fichier** : lecture/readahead dans le page cache, puis mapping dans la page table.

Le noyau décrit chaque page physique par un `struct page` (métadonnées : compteur de références, mapping, état, appartenance à un cgroup, etc.). La mémoire noyau elle-même est consommée par ces structures de pages (`vmemmap`), les slab caches, les piles, les tables de pages, les sockets et les buffers. Sur une machine avec beaucoup de RAM, `vmemmap` et les tables de pages ne sont pas négligeables ; les compteurs `/proc/meminfo` (`Slab`, `PageTables`, `KernelStack`, `VmallocUsed`, `PageTables`, `Committed_AS`) aident à les suivre.

**Types de pages** :

| Type | Origine | Récupérable ? | Compté où | Remarques |
|---|---|---|---|---|
| Anonyme privée | `malloc`, pile, BSS, mmap `MAP_ANONYMOUS|MAP_PRIVATE` | Oui, via swap (ou OOM si pas de swap) | RSS, `AnonPages`, `memory.stat` anon | Non partagée après COW |
| Anonyme partagée / shmem | `MAP_SHARED|MAP_ANONYMOUS`, `shm_open`, tmpfs, `memfd` | Oui, via swap (tmpfs peut swapper) | `Shmem`, RSS de chaque mappeur, `memory.stat` shmem | Comptée dans le cgroup qui l'a créée/allouée, pas seulement celui qui la mappe |
| Page cache fichier | `read`, `mmap` de fichier | Oui, éviction sans swap | `Cached`, `Buffers` (métadonnées), RSS pour les mappings | Peut être `mlock`ée ; `Dirty` en attente d'écriture |
| Pages noyau / slab | Structures noyau, dentry/inode, buffers réseau | Partiellement (`drop_caches` pour certains) | `Slab`, `SReclaimable`, `SUnreclaim`, `KernelStack`, `PageTables` | Non attribuées directement à un cgroup utilisateur (selon comptabilité) |
| Huge pages | THP (anon ou file/shmem) ou hugetlbfs | Comme leur type de base | `AnonHugePages`, `ShmemHugePages`, `HugePages_*` | Le comptage peut surprendre dans RSS/cgroup |

**Important** : une page `shmem` (tmpfs, `/dev/shm`, POSIX shm) est comptée dans la mémoire du **cgroup qui l'a allouée** (création/écriture), même si un autre cgroup la mappe ; c'est une source classique de fuite inter-conteneurs. Une page de fichier mappée est comptée dans le page cache ; le RSS du processus qui la mappe la compte aussi, mais elle n'est pas « possédée » par lui au sens de la limite cgroup (le page cache est imputé au cgroup qui a chargé la page, avec des nuances selon les versions et les options de montage).

## 1.2 Lire la mémoire d'un processus

**RSS** (*Resident Set Size*) : pages résidentes mappées dans le processus, y compris les pages partagées (fichiers, shmem) et les pages anonymes. Elle **double compte** les pages partagées entre processus et inclut des pages récupérables.

**PSS** (*Proportional Set Size*) : RSS où chaque page partagée est divisée par le nombre de processus qui la mappent. Meilleure estimation de l'usage réel d'un processus seul, mais dépend du nombre de mappeurs.

**USS** (*Unique Set Size*) : pages privées uniquement (anon privée + pages fichiers privées) ; c'est ce qui serait libéré si le processus mourait (hors pages partagées encore utilisées). Très utile pour un cgroup mono-processus.

```bash
cat /proc/<pid>/status | grep -E 'VmPeak|VmSize|VmRSS|RssAnon|RssFile|RssShmem|VmSwap|VmHWM'
grep -E 'Rss|Pss|Private|Shared|Swap|Anonymous|Locked|AnonHuge|Hugetlb' /proc/<pid>/smaps_rollup
pmap -x <pid> | tail -5
ps -eo pid,rss,vsz,pmem,comm --sort=-rss | head
smem -tk 2>/dev/null || true
```

`smaps_rollup` est le plus utile : il agrège RSS, PSS, USS (Private_Clean + Private_Dirty), Shared_Clean/Dirty, Swap, Locked, AnonHugePages, HugetlbPages. Pour un conteneur, lisez aussi `memory.current` et `memory.stat` (Module 4-5) : c'est la comptabilité qui s'applique à la limite, plus fiable que la somme des RSS.

**Attention aux doubles comptages** : un même page cache partagé par 10 processus apparaît 10 fois dans la somme des RSS, une fois (divisée) dans PSS, et le `memory.current` du cgroup qui l'a chargée (ou de chaque cgroup mappeur, selon le contexte) peut le compter. Ne comparez pas des RSS de processus avec `memory.current` d'un cgroup sans comprendre le périmètre.

## 1.3 Vue système : `/proc/meminfo`, `free` et overcommit

```bash
free -h
cat /proc/meminfo
grep -E 'MemTotal|MemFree|MemAvailable|Buffers|Cached|SReclaimable|Shmem|Slab|PageTables|KernelStack|Committed_AS|CommitLimit|HugePages' /proc/meminfo
cat /proc/vmstat | grep -E 'pgfault|pgmajfault|pgscan|pgsteal|pgmigrate|compact|thp_|oom_kill|allocstall'
```

`free` affiche `available` : une estimation de la mémoire utilisable pour de nouvelles allocations sans swap (page cache récupérable inclus, moins les réserves). `buff/cache` inclut page cache, buffers, shmem (partiellement) et slab récupérable : un `free` avec peu de `free` mais beaucoup de `buff/cache` n'est pas forcément un problème. `Shmem` est souvent inclus dans `Cached` et dans `buff/cache` : lisez `MemAvailable` et les compteurs détaillés plutôt que le seul `used`.

**Overcommit** :

- `vm.overcommit_memory = 0` (heuristique) : le noyau accepte les allocations raisonnables, refuse les plus extravagantes.
- `= 1` (toujours) : accepte presque tout ; risque d'OOM au fault, nécessaire pour certains workloads (allocateurs, JVM, ...), à utiliser avec conscience.
- `= 2` (strict, via `overcommit_ratio`/`overcommit_kbytes`) : plafonne l'engagement total à `CommitLimit` ; les allocations qui dépassent échouent (utile pour garantir, mais peut casser des applications qui réservent beaucoup virtuellement).

`Committed_AS` suit la mémoire engagée (y compris virtuelles non résidentes pour les mappings privés inscriptibles) ; les allocations `MAP_NORESERVE` ne sont pas comptées. `vm.overcommit_memory=1` rend `Committed_AS` moins significatif. En Kubernetes, le kubelet et le noyau gèrent l'overcommit ; ne réglez pas ces paramètres à l'aveugle sur un nœud partagé.

**OOM score** : chaque processus a un `oom_score` (0-1000) calculé par le noyau à partir de la mémoire utilisée, de l'âge, du `oom_score_adj` (-1000 à 1000) et d'autres facteurs. Le noyau choisit en priorité les processus au score élevé dans le cgroup ou le nœud qui subit l'OOM. `oom_score_adj=-1000` protège un processus de l'OOM global (pas des OOM de cgroup où la hiérarchie et `memory.oom.group` s'appliquent, et pas d'un `SIGKILL` explicite) ; à réserver à des processus réellement critiques, car un service protégé qui consomme trop peut faire tuer les autres. `choom -p <pid> -n <adj>`, `/proc/<pid>/oom_score`.

## 1.4 TP 1 — Mesurer et attribuer la mémoire d'un processus

**Objectif** : observer l'évolution de la mémoire d'un programme, distinguer les types de pages, et comparer RSS, PSS, USS et la vue cgroup.

**Étape 1**. Compilez un petit programme qui alloue :

- un tableau anonyme privé de 256 Mo touché page par page ;
- un fichier de 128 Mo écrit puis mappé en `MAP_SHARED` ;
- un segment `shm_open` de 64 Mo touché puis mappé par deux processus (père et fils) ;
- éventuellement un `fork` avec COW avant/après écriture.

**Étape 2**. Pendant l'exécution, relevez :

```bash
cat /proc/<pid>/status | grep -E 'VmRSS|RssAnon|RssFile|RssShmem|VmSwap'
cat /proc/<pid>/smaps_rollup
pmap -x <pid> | tail -3
sudo cat /proc/<pid>/smaps | grep -E '^[0-9a-f]+|^Rss|^Pss|^Private|^Shared|^Anonymous|^Shmem'
```

Mettez en évidence les mappings correspondant au tableau anonyme, au fichier et au shmem.

**Étape 3**. Lancez deux processus qui mappent le même segment shmem, comparez la somme des RSS, les PSS et les USS. Que vaut la somme des PSS ? Que vaut l'USS du second processus ?

**Étape 4**. Mesurez les défauts de page avant/après le toucher (`/proc/<pid>/stat` champs 10 et 12, ou `perf stat -e page-faults,minor-faults,major-faults`). Utilisez `mincore()` ou `madvise(MADV_DONTNEED)` pour observer le comportement de résidence.

**Étape 5**. Recommencez avec `madvise(MADV_HUGEPAGE)` et comparez `AnonHugePages` dans `smaps_rollup` et les compteurs de défauts.

**Critères de réussite** : vous savez dire, pour chaque allocation, son type, où elle est comptée, pourquoi les RSS ne s'additionnent pas, et quel indicateur utiliser pour un cgroup.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| RSS élevé mais PSS bas | Pages partagées avec beaucoup de processus | Utiliser PSS/USS, comprendre le partage |
| `smaps_rollup` absent | Noyau ancien ou restriction | Lire `smaps`, mettre à jour le noyau si possible |
| Pas de différence avant/après `MADV_DONTNEED` | Pages encore référencées/mappées, mesure tardive | Vérifier les mappings, forcer un `mincore`, relire après un délai |
| `shm_open` échoue | `/dev/shm` trop petit/monté `noexec`? droits | Vérifier `df -h /dev/shm`, les droits, le nom (pas d'espaces) |
| Defauts de page innombrables | `mmap` de fichier non préchargé, lecture aléatoire | `MAP_POPULATE`, `readahead`, `madvise(WILLNEED)` |

## 1.5 Vérifiez votre compréhension

1. Pourquoi la somme des RSS de plusieurs processus peut-elle dépasser la mémoire réellement utilisée ? Quel indicateur corrige ce biais ?
2. Où est comptée une page tmpfs mappée par un processus qui ne l'a pas créée ?
3. Pourquoi `free` affiche-t-il peu de mémoire libre alors que `MemAvailable` est élevé ?
4. Que change `vm.overcommit_memory=1` et quel risque introduit-il ?
5. Pourquoi `oom_score_adj=-1000` n'est-il pas une protection absolue ?

**Éléments de réponse**

1. Parce que les pages partagées (page cache, shmem) sont comptées dans le RSS de chaque processus qui les mappe ; PSS divise par le nombre de mappeurs et USS ne retient que le privé.
2. Dans le cgroup qui a alloué/créé la page shmem (premier écrivain/allocateur), et elle apparaît aussi dans le RSS des processus qui la mappent ; son éviction/reclaim suit les règles shmem/swap.
3. Parce que `buff/cache` contient du page cache récupérable et du slab récupérable ; `MemAvailable` estime ce qui peut être récupéré sans swapper.
4. Il accepte presque toutes les réservations virtuelles ; les pages physiques sont allouées au fault, ce qui peut provoquer un OOM imprévu si la charge réelle dépasse la RAM (ou un échec d'allocation plus tard).
5. Parce qu'il peut être tué par un OOM de cgroup, par un `SIGKILL` explicite, ou ne pas être éligible selon le contexte ; et protéger un processus trop gourmand peut faire tuer les autres.

> **À retenir**
> - **Type de page + propriétaire + cgroup** : trois questions avant tout diagnostic mémoire.
> - **RSS surestime le partage, PSS et USS le corrigent ; `memory.current`/`memory.stat` sont la référence pour un cgroup.**
> - **Le page cache est récupérable ; tmpfs/shmem et anon suivent des chemins différents.**
> - **Overcommit et OOM score sont des politiques, pas des pouvoirs magiques.**
