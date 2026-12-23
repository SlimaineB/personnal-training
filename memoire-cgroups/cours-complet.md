# Avant-propos — mode d'emploi

Ce cours s'adresse aux **SRE, platform engineers, administrateurs Linux et ingénieurs Kubernetes** qui veulent comprendre où va la mémoire d'un serveur, pourquoi un conteneur est tué, pourquoi le page cache « mange » la RAM affichée par `free`, et comment dimensionner et isoler des charges multi-tenant sans mauvaise surprise.

Le fil rouge : **la mémoire est une ressource partagée, comptée et récupérable**. Chaque page a un propriétaire (processus, page cache, shmem, noyau), une politique de reclaim, et un chemin vers l'OOM. Comprendre ces chemins permet de diagnostiquer un pic de latence, une éviction de cache, un `OOMKilled` ou une fuite lente.

> **Avertissement**
> Les commandes et réglages présentés (`sysctl`, `echo` dans `/sys/fs/cgroup`, `drop_caches`, `swapoff`, `oom_score_adj`, `memory.max`) modifient le comportement d'une machine et peuvent tuer des processus ou dégrader un service. Testez toujours sur une machine ou un conteneur de test, documentez, mesurez avant/après, et ne désactivez pas les protections sans analyse de risque. Les valeurs de noyau et les chemins varient selon la distribution et la version (cgroups v2 supposé dans ce cours).

**Durée** : environ 32 heures de contenu structuré, TP inclus (4 jours intensifs), plus 1 h 30 d'examen. **Niveau** : avancé. **Prérequis** : Linux en production, notions de processus, fichiers, virtualisation et conteneurs.

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **1 — Modèle mémoire et comptabilité** | Espace virtuel, VMA, page faults, RSS/PSS/USS, anon/file/shmem, page cache, overcommit, OOM score | TP 1 : mesurer et attribuer la mémoire d'un processus |
| **2 — Page cache, mmap, writeback et swap** | Cycle de vie des pages, dirty pages, writeback, reclaim, mmap, `madvise`, readahead, swap, PSI | TP 2 : mmap, page cache, `madvise` et pression |
| **3 — Allocateurs, fragmentation et grandes pages** | malloc/arènes, jemalloc/tcmalloc/mimalloc, slab, fragmentation, THP, hugetlb, compaction, `mlock` | TP 3 : fragmentation, THP et hugetlbfs |
| **4 — cgroups v2 : architecture et délégation** | Hiérarchie, contrôleurs, no internal process, threaded, `subtree_control`, systemd, runtimes | TP 4 : créer et déléguer un cgroup v2 |
| **5 — Limites, reclaim et OOM** | `memory.max/high/low/min`, `swap.max`, PSI, reclaim proactif, `memory.reclaim`, OOM killer et `oom.group` | TP 5 : provoquer et analyser pression et OOM |
| **6 — Mémoire partagée, tmpfs et secrets** | tmpfs, `/dev/shm`, POSIX shm, `memfd`, `memfd_secret`, KSM, page cache partagé, fuites, core dumps | — |
| **7 — Conteneurs et Kubernetes** | Comptabilité, limites requests/limits, QoS, `OOMKilled`, eviction, page cache, dimensions, sidecars | — |
| **8 — Dimensionner, exploiter, sécuriser et auditer** | Capacité, marges, alertes, PSI, audit, politique multi-tenant, checklist, exercices de résilience | TP 6 : audit mémoire et dimensionnement multi-tenant |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie (C) et un formulaire d'aide-mémoire (D).

## Les principes directeurs

1. **Une page mémoire a un type et un propriétaire.** Anonyme privée, anonyme partagée, fichier, tmpfs, noyau : le comptage, le reclaim et l'OOM diffèrent. Ne raisonnez jamais sur « la RAM utilisée » sans préciser le type.
2. **RSS n'est pas la consommation réelle.** De la mémoire partagée peut être comptée dans plusieurs processus ; PSS et USS donnent une vue plus juste, et la mémoire d'un cgroup se lit dans ses propres compteurs.
3. **Le page cache est récupérable… jusqu'à un point.** Il améliore les performances mais peut entrer en concurrence avec la mémoire anonyme et déclencher du reclaim, des latences et de l'OOM.
4. **Une limite mémoire n'est pas une garantie de disponibilité.** `memory.max` déclenche reclaim puis OOM ; `memory.high` throttlé ; `memory.min/low` protège. Comprendre la hiérarchie avant de poser des chiffres.
5. **La fragmentation et les grandes pages sont des sujets de queue.** THP et compaction peuvent créer des pics ; hugetlbfs est plus déterministe mais se dimensionne.
6. **Le noyau et les contrôleurs de cgroups partagent la RAM.** Slab, piles réseau, buffers, dentry/inode cache, comptabilité et structures de pages consomment aussi ; un conteneur n'est pas une VM.
7. **Mesurez avant de dimensionner, et testez la pression.** Un service ne se juge pas à vide mais sous charge, avec ses fichiers, ses caches froids et ses rafales.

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

# Module 2 — Page cache, mmap, writeback et swap

> **Objectifs**
>
> - Comprendre le cycle de vie d'une page dans le page cache : lecture, readahead, dirty, writeback, reclaim, éviction.
> - Choisir entre `read`/`write`, `mmap`, `O_DIRECT`, `io_uring` et leurs implications mémoire.
> - Utiliser `madvise`, `posix_fadvise`, `MADV_PAGEOUT`, `MADV_FREE`, `MAP_POPULATE`, `mlock` à bon escient.
> - Comprendre swap, zswap/zram, `swappiness`, la pression (PSI) et les pièges de `/proc/sys/vm/drop_caches`.
> - Réaliser le TP 2 : comparer `mmap` et `read`, observer le page cache et le reclaim sous pression.

**Durée** : 4 h · **Prérequis** : Module 1 · **TP associé** : TP 2.

## 2.1 Le cycle de vie d'une page de fichier

Quand un processus lit un fichier, le noyau tente de servir la demande depuis le **page cache**. S'il manque des pages, il déclenche des lectures (et souvent un **readahead** prédictif). Les pages lues deviennent propres (*clean*) ; une écriture via `write` ou `mmap` les marque *dirty*. Le noyau les écrit sur le stockage selon des seuils (`dirty_background_ratio`, `dirty_ratio`, `dirty_bytes`, `dirty_background_bytes`, `dirty_expire_centisecs`, `dirty_writeback_centisecs`) par les threads de writeback (flusher) et les filesystems. Une fois écrites, les pages restent dans le cache jusqu'à ce qu'elles soient évincées (**reclaim**) ou que le fichier soit tronqué.

**Reclaim** : sous pression mémoire, le noyau récupère d'abord les pages propres (cache fichier) sans I/O ; les pages anonymes nécessitent du swap (ou de la compression zswap/zram) ; les pages shmem suivent le même chemin que l'anonyme (swap) ; les pages sales doivent être écrites avant d'être libérées. Si aucune page récupérable ne suffit, le noyau peut déclencher compaction, reclaim direct, puis OOM.

Le paramètre `vm.vfs_cache_pressure` influence la tendance à récupérer les caches de métadonnées (dentry/inode) ; `vm.swappiness` (0-200, défaut souvent 60) module la propension à swapper l'anonyme par rapport au cache fichier. Un `swappiness` à 0 ne interdit pas totalement le swap (reclaim d'urgence), et un `swappiness` élevé ne force pas le swap s'il n'y a pas de pression.

**Outils de lecture** :

```bash
free -h
grep -E 'Buffers|Cached|SwapCached|Dirty|Writeback|Shmem|MemAvailable' /proc/meminfo
cat /proc/sys/vm/dirty_ratio /proc/sys/vm/dirty_background_ratio
cat /proc/vmstat | grep -E 'pgpgin|pgpgout|nr_dirty|nr_writeback|nr_file_pages|pgscan|pgsteal|pgmajfault'
vmtouch /some/dir 2>/dev/null || true
```

`Buffers` correspond aux métadonnées de blocs (relativement faible aujourd'hui), `Cached` au page cache (incluant parfois shmem) ; `Dirty` et `Writeback` doivent rester bornés : des pages sales trop nombreuses augmentent la latence des écritures et le risque de blocage au writeback. En réseau et bases de données, des écritures synchrones (`fsync`, `O_SYNC`) sont coûteuses ; il faut les regrouper et les sortir du hot path quand c'est possible.

**Pages sales et pic de latence** : une écriture `mmap` ou `write` n'est pas immédiatement sur disque ; un `fsync` attend l'écriture. Un gros travail d'écriture peut saturer le stockage et créer des `allocstall` ou des `D`-states. Pour un service sensible, limitez le débit d'écriture, dimensionnez les dirty ratios, surveillez `Dirty`, `Writeback`, PSI I/O et la latence disque.

**Fichiers supprimés mais ouverts** : un `unlink` ne libère pas les pages/blocs tant qu'un descripteur est ouvert ; `lsof +L1` révèle ces fichiers, cause classique de saturation disque ou de mémoire (tmpfs). Un processus qui écrit dans un fichier supprimé peut aussi maintenir des pages sales.

## 2.2 `read`/`write`, `mmap`, `O_DIRECT`, `io_uring`

| Approche | Coût | Avantages | Inconvénients |
|---|---|---|---|
| `read`/`write` | Copie noyau ↔ utilisateur, appels système | Simple, sûr, compatible | Copies, syscalls, pas de mappage direct |
| `mmap` fichier | Défauts de page, TLB, pas de copie | Accès direct, partage entre processus, code plus simple pour grands fichiers | Gestion des défauts, pas de contrôle explicite de l'I/O, page cache récupérable, `msync` pour la persistance, pièges de SIGBUS si le fichier est tronqué |
| `O_DIRECT` | I/O directe, alignements stricts (512/4K) | Évite le page cache, contrôle de la persistance | Pas de cache, complexité, performances variables selon FS/disque |
| `io_uring` | Soumission/complétion asynchrones | Nombreuses I/O sans threads, polling possible | Complexité, version noyau, sécurité (`io_uring_disabled`), débogage |
| `splice`/`sendfile` | Zéro copie entre fichiers/sockets | Efficace pour proxy/fichiers | Cas d'usage spécifiques |

`mmap` n'est pas « plus rapide » par principe : il déplace le coût vers les défauts de page et la gestion du cache. Pour une lecture séquentielle unique d'un gros fichier, `read` avec un buffer réutilisé peut être plus simple et aussi rapide. Pour un accès aléatoire répété à des pages chaudes, `mmap` évite les copies. Pour un service qui doit lire des fichiers de configuration au démarrage, préchargez et verrouillez (`MAP_POPULATE`, `mlock`).

**`msync`** : pour un mapping `MAP_SHARED`, `msync(MS_SYNC)` force l'écriture ; sans lui, la persistance n'est pas garantie (le noyau écrira plus tard). `MAP_PRIVATE` ne propage pas les écritures au fichier. `mmap` peut recevoir `SIGBUS` si le fichier est tronqué ou si l'I/O échoue ; gérez ce cas.

**`madvise`** (principaux modes) :

- `MADV_SEQUENTIAL`, `MADV_RANDOM` : indice sur le motif d'accès (readahead).
- `MADV_WILLNEED` : déclencher la lecture anticipée.
- `MADV_DONTNEED` : pour un mapping privé anonyme, libérer les pages (retour à zéro au prochain accès) ; pour un fichier, réduire la résidence (les pages restent en cache) ; coûteux s'il est utilisé en boucle sur du chaud.
- `MADV_FREE` : marquer les pages anonymes comme libérables paresseusement sous pression (sans garantie immédiate) ; utile pour des caches applicatifs, mais le contenu peut disparaître.
- `MADV_PAGEOUT` : demander le reclaim (swap) de pages anonymes/fichier ; à utiliser avec prudence (coûteux, peut réveiller de la latence).
- `MADV_HUGEPAGE`/`MADV_NOHUGEPAGE` : voir Module 3.
- `MADV_DONTFORK`/`MADV_DOFORK`, `MADV_UNMERGEABLE` : contrôle du fork/KSM.

**`posix_fadvise`** : `POSIX_FADV_WILLNEED` (prélecture), `POSIX_FADV_DONTNEED` (libérer le cache d'un fichier après usage), `POSIX_FADV_SEQUENTIAL`, `POSIX_FADV_RANDOM`. Pour les sauvegardes/lectures massives qui ne seront pas relues, `DONTNEED` évite de polluer le cache et d'évincer les données chaudes des autres services ; c'est souvent plus utile que `drop_caches`.

**`io_uring` et mémoire** : les buffers et anneaux SQ/CQ sont en mémoire partagée avec le noyau ; pour les opérations I/O, le noyau peut épingler les pages des buffers (`io_uring` registered buffers) et les compter. Un usage massif de buffers enregistrés ou de files profondes consomme de la mémoire non anon et peut être limité par `RLIMIT_MEMLOCK` ou les paramètres du noyau. Vérifiez la configuration et les compteurs de votre pile.

## 2.3 Swap, zswap, zram et pression

**Swap** : espace d'échange sur disque ou fichier. Il permet de récupérer des pages anonymes sous pression, au prix d'I/O et de latence. Les pages shmem (tmpfs) peuvent aussi être swappées, ce qui surprend parfois : un `/dev/shm` « en RAM » peut être écrit sur swap en cas de pression, et son contenu reste accessible. Le swap n'est pas toujours un ennemi : dans un système avec beaucoup de mémoire froide, il évite l'OOM ; pour une base de données ou un système à faible latence, il est généralement indésirable ou strictement dimensionné.

**zswap** : cache comprimé en RAM devant le swap ; les pages évincées sont compressées et stockées en mémoire, puis écrites sur disque si nécessaire. Coût CPU, mais réduit les I/O. **zram** : bloc RAM compressé utilisé comme swap (ou autre) ; utile sur petits appareils, parfois sur serveurs. Ces mécanismes changent les compteurs : de la mémoire réellement utilisée par zswap/zram peut apparaître hors des processus et des cgroups (selon configuration).

**Swappiness et OOM** : avec ou sans swap, une allocation qui ne peut être satisfaite déclenche du reclaim direct puis, en dernier recours, l'OOM. En cgroup, `memory.max` et `memory.swap.max` déterminent le budget total ; si swap.max=0, le reclaim anonyme ne peut pas dépasser la limite et l'OOM cgroup survient plus tôt.

**PSI** (*Pressure Stall Information*, `/proc/pressure/memory`) : mesure le temps où les tâches sont retardées par un manque de mémoire (`some` : au moins une tâche ; `full` : toutes les tâches non inactives). C'est un indicateur clé de pression, complémentaire de l'occupation mémoire : un système avec 90 % de RAM occupée mais sans `full` élevé peut très bien fonctionner ; l'inverse (peu de RAM affichée mais `full` élevé) signale un vrai problème. Les cgroups exposent aussi `memory.pressure`.

```bash
cat /proc/pressure/memory
cat /sys/fs/cgroup/<path>/memory.pressure
cat /proc/pressure/io /proc/pressure/cpu
```

**`drop_caches`** : écrire dans `/proc/sys/vm/drop_caches` (1 = page cache propre, 2 = slab récupérable, 3 = les deux) libère des caches pour un test ou une mesure. **À ne pas utiliser en production** : cela dégrade les performances, ne libère pas les pages sales, ne règle pas une pression réelle, et rend les mesures non représentatives. Pour évaluer un service avec un cache froid, préférez un test dédié ou `posix_fadvise(DONTNEED)` ciblé.

## 2.4 TP 2 — `mmap`, page cache, `madvise` et pression

**Objectif** : comparer les comportements mémoire de `read` et `mmap`, observer le page cache, et voir l'effet du reclaim sous pression.

**Étape 1**. Créez un fichier de 1 Go sur un système de test (stockage assez rapide). Mesurez avec `/usr/bin/time -v` ou des compteurs de temps/faults :

- une lecture séquentielle par `read()` avec un buffer de 1 Mo réutilisé ;
- une lecture séquentielle par `mmap` + parcours, avec et sans `MAP_POPULATE` ;
- une lecture aléatoire de 100 000 pages par `pread()` puis par `mmap` (avec `madvise(MADV_RANDOM)`).

Notez `ru_minflt`, `ru_majflt`, temps et débit. Expliquez les différences.

**Étape 2**. Observez le page cache : `grep -E 'Cached|Dirty|Writeback' /proc/meminfo`, `/proc/<pid>/smaps_rollup` pour les mappings, `mincore()` pour la résidence. Écrivez 256 Mo via `write` puis via `mmap` : quelles pages sont sales, quand sont-elles écrites ? Utilisez `sync`/`fsync` et observez `Dirty`.

**Étape 3**. Sous pression mémoire (par exemple un cgroup de 512 Mo avec `memory.max`), lisez un fichier de 1 Go en boucle et observez `memory.current`, `memory.stat` (`file`, `anon`, `shmem`, `inactive_file`, `active_file`), `memory.events` et `memory.pressure`. Ajoutez `posix_fadvise(DONTNEED)` ou `madvise(MADV_DONTNEED)` et comparez le comportement.

**Étape 4**. Testez `MADV_FREE` sur un tableau anonyme : vérifiez que les pages peuvent disparaître sous pression (le contenu n'est plus garanti) et que l'effet n'est pas immédiat. Testez `MADV_PAGEOUT` sur un tableau anonyme avec swap activé (machine de test) : observez `VmSwap`, `SwapCached` et le coût.

**Critères de réussite** : vous savez expliquer les défauts de page, le rôle du page cache et du writeback, et pourquoi `madvise`/`fadvise` sont des indices et non des ordres absolus.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `mmap` plus lent que `read` | Défauts de page, accès aléatoire non préchargé | `MAP_POPULATE`, `madvise(WILLNEED/RANDOM/SEQUENTIAL)`, comparer sur données chaudes |
| `SIGBUS` sur `mmap` | Fichier tronqué ou I/O échouée | Ne pas tronquer un fichier mappé, gérer `SIGBUS`, utiliser `read` |
| `Dirty` élevé en continu | Débit d'écriture > capacité de writeback | Réduire le débit, ajuster dirty ratios, surveiller le stockage |
| `madvise(DONTNEED)` sans effet visible | Pages encore mappées/référencées, mauvaise granularité | Vérifier l'alignement/plage, `mincore`, mesurer | 
| `MADV_PAGEOUT` échoue | Pas de swap, pages non éligibles | Vérifier `SwapTotal`, le type de mapping ; ne pas forcer en boucle |
| Pression mémoire sans OOM | Reclaim ralentit sans tuer | Lire PSI (`some`/`full`), `memory.high`, réduire la charge ou la limite |

## 2.5 Vérifiez votre compréhension

1. Pourquoi `mmap` sur un fichier ne garantit-il pas que le contenu est en RAM après l'appel ?
2. Que fait `write` sur un fichier, et que garantit `fsync` ?
3. Pourquoi les pages de `/dev/shm` peuvent-elles être swappées, et quel impact pour un secret ?
4. Quelle différence entre `MADV_DONTNEED`, `MADV_FREE` et `posix_fadvise(DONTNEED)` ?
5. Pourquoi `drop_caches` est-il un mauvais outil de diagnostic en production ?

**Éléments de réponse**

1. Parce que `mmap` crée seulement un mapping virtuel ; les pages sont lues à la demande lors des défauts de page (sauf `MAP_POPULATE`, et encore, sans garantie de non-éviction ultérieure).
2. `write` copie les données dans le page cache et marque les pages sales ; `fsync` force leur écriture et la mise à jour des métadonnées (selon le FS), garantissant la persistance.
3. Parce que shmem/tmpfs utilise le page cache et est éligible au swap sous pression ; un secret en `/dev/shm` peut finir sur le disque de swap, ce qui impose de le chiffrer ou d'utiliser des mécanismes dédiés (`mlock`, `memfd_secret`, swap chiffré).
4. `MADV_DONTNEED` sur anon privé libère immédiatement les pages (contenu perdu, remis à zéro) ; sur fichier, il réduit la résidence sans supprimer le page cache ; `MADV_FREE` marque les pages anonymes libérables paresseusement (contenu non garanti après pression) ; `posix_fadvise(DONTNEED)` libère le cache d'un fichier après usage (indice, pas garanti).
5. Parce qu'il détruit les caches utiles, ne libère pas les pages sales, fausse les mesures de performance, peut créer des pics et n'adresse pas la cause de la pression mémoire.

> **À retenir**
> - **Page cache = vitesse, pas gaspillage** ; il est récupérable, mais les pages sales et le writeback ont un coût.
> - **`mmap` échange des copies contre des défauts de page** ; choisissez selon le motif d'accès et mesurez.
> - **`madvise`/`fadvise` sont des indices** ; ne bouclez pas sur des opérations coûteuses dans le hot path.
> - **PSI, `memory.current` et `memory.stat`** racontent la pression mieux que le seul `free`.

# Module 3 — Allocateurs, fragmentation et grandes pages

> **Objectifs**
>
> - Comprendre le chemin d'une allocation : glibc malloc, arènes, mmap, brk, allocateurs alternatifs, slab noyau.
> - Distinguer fragmentation interne, externe et fragmentation physique de la mémoire ; mesurer leurs effets.
> - Comprendre THP, hugetlbfs, HugeTLB, compaction, `khugepaged` et leurs pièges en conteneur.
> - Utiliser `mlock`, `madvise`, `MAP_HUGETLB`, pools et arènes pour des charges à forte mémoire.
> - Réaliser le TP 3 : observer fragmentation, THP et hugetlbfs sur une machine de test.

**Durée** : 4 h · **Prérequis** : Modules 1-2 · **TP associé** : TP 3.

## 3.1 Le chemin d'une allocation en espace utilisateur

`malloc(size)` dans glibc ne fait pas toujours un appel système :

- petites tailles : servies par des **bins** et le tas (`brk`/`sbrk`), avec des arènes par thread pour réduire la contention ;
- tailles moyennes/grandes (seuil `M_MMAP_THRESHOLD`, dynamique, souvent 128 Ko-32 Mo) : `mmap` anonyme privé, libéré par `munmap` ;
- objets très grands : `mmap` direct, pages non résidentes jusqu'au toucher.

Conséquences : le RSS peut augmenter sans que `VmSize` change de façon visible, ou l'inverse ; la libération d'un grand bloc via `munmap` peut déclencher des TLB shootdowns et rendre la mémoire au système ; les arènes par thread peuvent retenir de la mémoire libre après des pics (fragmentation interne à l'allocateur). Les variables `MALLOC_ARENA_MAX`, `MALLOC_TRIM_THRESHOLD_`, `MALLOC_MMAP_THRESHOLD_`, `MALLOC_TOP_PAD_` et `malloc_stats()`/`malloc_info()` (glibc) aident à diagnostiquer et régler.

**Allocateurs alternatifs** : jemalloc, tcmalloc (gperftools), mimalloc, rpmalloc. Ils utilisent des arènes/extents, des classes de tailles, des caches par thread, et libèrent la mémoire plus ou moins agressivement (`MALLOC_CONF` avec `dirty_decay_ms`/`muzzy_decay_ms` pour jemalloc, par exemple). Avantages : moins de fragmentation, meilleure scalabilité multi-thread, profils (`prof`), contrôle du retour au système. Inconvénients : comportement différent de la libc, mémoire retenue (RSS apparent élevé), réglages à ajuster, compatibilité avec `fork`/`dlclose`. Pour les charges de type serveur, un bon allocateur réduit la latence de pointe ; pour le hot path HFT, on préfère des pools pré-alloués.

**Slab noyau** : le noyau alloue ses objets (descripteurs de fichiers, dentry, inode, sockets, `struct file`, etc.) via des slab caches, visibles dans `/proc/slabinfo` et `/proc/meminfo` (`Slab`, `SReclaimable`, `SUnreclaim`). Une partie est récupérable (`dentry`, `inode`), une autre ne l'est pas. Une croissance de `SUnreclaim` (par exemple `kmalloc-*`, `task_struct`, `files_cache`, objets réseau) peut expliquer une consommation noyau non attribuée aux processus. Des fuites noyau ou des caches réseau (conntrack, sockets en `TIME_WAIT`, fragments) sont des causes classiques. En conteneur, une partie de cette mémoire est comptée dans le cgroup qui a déclenché l'allocation (selon le type et la version du noyau), pas dans le processus lui-même.

**Mémoire des pages et tables** : chaque page physique a des métadonnées (`struct page`, `vmemmap`) et les page tables consomment de la mémoire (`PageTables`). Un grand nombre de mappings (par exemple des milliers de VMA ou de bibliothèques) augmente la mémoire de pagination. Les allocations `vmalloc`/`vmap` du noyau sont comptées dans `VmallocUsed`.

## 3.2 Fragmentation : trois niveaux

- **Fragmentation interne** : un objet est plus petit que le bloc alloué (arrondi à une classe de taille). Inévitable, elle gaspille une part de la mémoire ; les allocateurs la réduisent par des classes fines.
- **Fragmentation externe** : des blocs libres existent mais aucun n'est assez grand pour une demande ; arrive avec les allocateurs simples à blocs contigus, moins avec les allocateurs modernes qui combinent/étendent.
- **Fragmentation physique** : impossible de trouver une plage physiquement contiguë de l'ordre demandé (par exemple 2 Mo pour une huge page). Le noyau peut **compacter** (déplacer des pages mobiles), mais cela coûte CPU et latence et peut échouer sous pression. `/proc/buddyinfo` et `/proc/pagetypeinfo` montrent la répartition des blocs libres par ordre et type de page ; `/proc/vmstat` (`compact_stall`, `compact_fail`, `compact_success`, `pgmigrate_success`) mesure l'activité de compaction.

**Pourquoi c'est important** : une allocation de huge page peut échouer ou attendre une compaction même s'il reste beaucoup de mémoire libre globale. Une application qui alloue/libère de gros blocs en continu fragmente la mémoire physique et rend THP imprévisible. En conteneur, la limite mémoire et les allocations d'autres conteneurs du nœud affectent la compaction.

**Mesure** :

```bash
cat /proc/buddyinfo
cat /proc/pagetypeinfo
grep -E 'compact|pgmigrate|thp_' /proc/vmstat
cat /proc/meminfo | grep -E 'MemFree|MemAvailable|HugePages|AnonHugePages|ShmemHugePages'
```

## 3.3 THP, hugetlbfs et compaction

**THP** (*Transparent Huge Pages*) : le noyau tente d'allouer des pages de 2 Mo (ordre 9) de façon transparente.

- Mode `always` : tente pour les mappings anonymes et shmem éligibles ; `khugepaged` peut replier des pages existantes ; `defrag` peut compacter.
- Mode `madvise` : uniquement les régions marquées `MADV_HUGEPAGE` (et éligibles) ; plus prévisible, mode recommandé sur beaucoup de serveurs.
- Mode `never` : désactivé.
- `/sys/kernel/mm/transparent_hugepage/defrag` contrôle la compaction (`always`, `madvise`, `defer`, `defer+madvise`, `never`). `defer` évite les blocages synchrones mais peut différer le repliement.
- `khugepaged` : thread de fond qui scanne les régions pour les replier ; coût CPU et pics possibles. Ses statistiques : `/sys/kernel/mm/transparent_hugepage/khugepaged/` (pages_collapsed, etc.) et `/sys/kernel/debug/khugepaged/stats` si debugfs monté.
- `MADV_COLLAPSE` (noyau 6.1+) : repliement synchrone demandé par l'application ; à faire au démarrage ou avant la mesure, pas dans le hot path.
- `MADV_NOHUGEPAGE` : exclure une région (par exemple un buffer où les pages de 4 Ko sont préférables).

**HugeTLB / hugetlbfs** : pages géantes pré-réservées dans un pool (`nr_hugepages`, `nr_overcommit_hugepages`, `HugePages_Total/Free/Rsvd/Surp`), mappées explicitement (`mmap` avec `MAP_HUGETLB | MAP_HUGE_2MB` ou `MAP_HUGE_1GB`, ou fichiers hugetlbfs). Caractéristiques :

- Pas de compaction à la demande : si le pool est vide, l'allocation échoue (ou utilise l'overcommit si configuré).
- Placement NUMA contrôlable : pages réservées par nœud (`/sys/devices/system/node/node*/hugepages/hugepages-*/nr_hugepages`) ; `numastat`/`meminfo` par nœud.
- Dimensionnement statique ; le pool est global au noyau (ou par cgroup via `hugetlb.<size>.max` dans cgroups v2) ; en conteneur, il faut que l'hôte ait réservé les pages et que le cgroup ait le droit d'en consommer.
- Vérification : `smaps_rollup` (`HugetlbPages`), `/proc/meminfo`, `numastat -m`, `HugePages_Free`.

**Pages de 1 Go** : support CPU `pdpe1gb`, `CONFIG_HUGETLB_PAGE`, mémoire contiguë d'1 Go, pool réservé. Très utile pour de très gros buffers (bases en mémoire, market data), mais granularité grossière et réservation difficile.

**`mlock` et `mlockall`** : verrouillent les pages (pas de swap/reclaim), pas le placement NUMA. `mlockall(MCL_CURRENT|MCL_FUTURE)` peut faire échouer des allocations futures et buter sur `RLIMIT_MEMLOCK` ; en conteneur, la limite est complexe (capability `IPC_LOCK`, `RLIMIT_MEMLOCK`, cgroup). `mlock2(MLOCK_ONFAULT)` verrouille paresseusement, mais laisse des défauts de page au premier accès. Verrouiller trop de mémoire dans un cgroup peut précipiter l'OOM ; dimensionnez.

## 3.4 TP 3 — Fragmentation, THP et hugetlbfs

**Objectif** : observer l'effet de la fragmentation et des grandes pages sur un programme, et vérifier le comportement de THP vs hugetlbfs dans un cgroup limité.

**Étape 1 — Fragmentation**. Écrivez un programme qui alloue un grand nombre de blocs de 4 Ko, puis libère un bloc sur deux, puis tente d'allouer des blocs de 2 Mo (ou utilise des tableaux). Observez `/proc/buddyinfo`, `compact_stall`, le temps d'allocation et les échecs. Refaites avec des blocs de tailles variées et avec `malloc` vs `mmap`.

**Étape 2 — THP**. Allouez 1 Go anonyme, touchez-le page par page, lisez `AnonHugePages` dans `smaps_rollup` et `thp_fault_alloc` dans `vmstat`. Testez `enabled=madvise` + `MADV_HUGEPAGE` + `MADV_COLLAPSE`, puis `MADV_NOHUGEPAGE`. Mesurez les défauts de page et le temps total d'initialisation.

**Étape 3 — Hugetlbfs**. Sur une machine de test avec deux nœuds si possible, réservez des pages 2 Mo par nœud, mappez avec `MAP_HUGETLB|MAP_HUGE_2MB`, pré-touchez, vérifiez `HugetlbPages` dans `smaps_rollup`, `numastat -m`. Comparez la latence d'accès aléatoire avec THP (Module 4 du cours HFT si vous l'avez suivi).

**Étape 4 — Cgroup**. Dans un cgroup v2 avec `memory.max` = 512 Mo et `memory.swap.max=0`, essayez d'allouer 400 Mo avec THP activé vs désactivé, puis un pool hugetlbfs. Que se passe-t-il en cas de dépassement ? Quels compteurs (`memory.events`, `memory.stat`, `memory.pressure`) le montrent ?

**Critères de réussite** : vous distinguez fragmentation physique et fragmentation de l'allocateur, savez lire `buddyinfo`/`vmstat`, et savez expliquer pourquoi THP peut échouer ou provoquer des pics en conteneur.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `HugePages_Total` ne monte pas | Mémoire fragmentée, pool demandé trop grand | Réserver tôt au boot, réduire, redémarrer, défragmenter |
| THP jamais utilisé | Mode `never`, région non éligible, alignement | Mode `madvise` + `MADV_HUGEPAGE`, aligner, vérifier `smaps_rollup` |
| `mmap(MAP_HUGETLB)` échoue | Pool vide, taille non multiple, nœud sans pages | Vérifier `numactl`, réservation par nœud, taille |
| `mlockall` échoue | `RLIMIT_MEMLOCK`/capability | Ajuster la limite/capability dans systemd, réduire la mémoire verrouillée |
| `SUnreclaim` qui croît | Fuite noyau, caches réseau, objets non libérés | `slabtop`, `kmemleak` (test), analyser les sockets/conntrack |
| RSS élevé après libération | Arènes/allocateur qui retiennent | `malloc_trim`, réglages allocateur, pools, redémarrage planifié |

## 3.5 Vérifiez votre compréhension

1. Pourquoi une libération `free()` ne réduit-elle pas toujours le RSS ?
2. Quelle différence entre fragmentation de l'allocateur et fragmentation physique ?
3. Pourquoi THP peut-il provoquer des pics de latence alors qu'il réduit les TLB misses ?
4. Pourquoi hugetlbfs échoue-t-il si le pool est vide, et comment le dimensionner ?
5. Pourquoi `mlock` ne protège-t-il pas du risque d'OOM ?

**Éléments de réponse**

1. Parce que l'allocateur garde des arènes/bins pour réutiliser la mémoire, ou que `munmap` n'est pas appelé ; le RSS reste élevé même si la mémoire est libre pour le processus.
2. La première concerne les blocs gérés par l'allocateur (interne/externe) ; la seconde concerne l'incapacité du noyau à trouver des pages physiques contiguës d'un ordre donné, même avec de la mémoire libre fragmentée.
3. Parce que l'allocation de 2 Mo peut exiger une compaction synchrone, `khugepaged`, ou être scindée/reformée, ce qui introduit des blocages et de la variabilité ; en conteneur, la limite et la fragmentation aggravent le phénomène.
4. Parce que le pool est pré-réservé et fixe ; sans pages libres de la bonne taille, `mmap` échoue (ou recourt à l'overcommit si activé). On le dimensionne selon le pic d'usage, par nœud, avec une marge, et on surveille `HugePages_Free`.
5. Parce que `mlock` empêche le swap/l'expulsion mais les pages restent comptées dans la limite du cgroup et dans la mémoire du nœud ; si la limite est dépassée, l'OOM cgroup peut tuer le processus (et des pages verrouillées ne sont pas récupérables).

> **À retenir**
> - **Allocation = arènes, mmap, slab** : le RSS apparent ne dit pas tout ; libérez et réglez selon votre charge.
> - **Fragmentation physique et compaction** expliquent les échecs de huge pages et les pics.
> - **THP** : pratique mais variable ; **hugetlbfs** : prévisible mais à réserver et dimensionner.
> - **`mlock` verrouille, ne protège pas de l'OOM.**

# Module 4 — cgroups v2 : architecture, délégation et contrôleurs

> **Objectifs**
>
> - Comprendre la hiérarchie cgroups v2, les contrôleurs, les règles d'activation (`cgroup.subtree_control`, `cgroup.controllers`, no internal process, threaded).
> - Créer, déléguer et nettoyer des cgroups manuellement et via systemd, et connaître les pièges (processus internes, contrôleurs hérités, `cgroup.kill`).
> - Lire les compteurs du contrôleur mémoire : `memory.current`, `memory.max/high/low/min`, `memory.stat`, `memory.events`, `memory.pressure`, `memory.peak`, `memory.numa_stat`.
> - Comprendre la délégation aux conteneurs et runtimes (Docker, containerd, Kubernetes) et les modes `cgroupns`.
> - Réaliser le TP 4 : créer un cgroup v2, déléguer et appliquer des limites mémoire.

**Durée** : 4 h · **Prérequis** : Modules 1-3 · **TP associé** : TP 4.

## 4.1 Hiérarchie et contrôleurs

cgroups v2 organise les processus en une **arborescence unique** montée sur `/sys/fs/cgroup`. Chaque cgroup est un répertoire ; ses processus sont listés dans `cgroup.procs` (threads : `cgroup.threads`), et ses enfants dans les sous-répertoires. Les **contrôleurs** (cpu, memory, io, pids, cpuset, hugetlb, freezer, devices via eBPF, etc.) sont listés dans `cgroup.controllers` (disponibles) et activés dans les enfants via `cgroup.subtree_control`.

Règles fondamentales :

- Un contrôleur doit être activé dans `cgroup.subtree_control` d'un parent pour être disponible dans ses enfants ; l'activer dans un parent le rend disponible, pas automatiquement actif pour le parent.
- **No internal processes** (règle par défaut) : un cgroup qui a des contrôleurs activés dans `subtree_control` ne peut pas avoir de processus (hors root) dans `cgroup.procs` ; les processus doivent être dans les feuilles ou dans des cgroups sans contrôleurs distribués. Sinon l'écriture échoue (`EBUSY`) ou les processus sont répartis selon les règles.
- Le **cgroup racine** contient les processus du système et les contrôleurs ; on n'y met généralement pas de limites directes.
- **Threaded mode** : permet des sous-arbres « threaded » où les threads d'un même processus peuvent appartenir à des cgroups différents (utile pour certains runtimes/thread pools) ; les contrôleurs de domaine (memory, cpu, pids, etc.) ne peuvent pas être utilisés dans la partie threaded, seuls les contrôleurs thread (cpu, pids) selon les cas. En pratique, pour la mémoire, on reste en mode domaine.
- **Délégation** : donner à un utilisateur/service le droit de gérer un sous-arbre (chown des fichiers `cgroup.procs`, `cgroup.subtree_control`, `cgroup.controllers` et des fichiers de contrôle aux enfants, ou via systemd `Delegate=`). systemd utilise les cgroups pour chaque service (slice) ; les conteneurs créent leurs propres sous-arbres sous la délégation.

**systemd** : chaque unité a un cgroup `/sys/fs/cgroup/system.slice/<unit>` (ou `user.slice`, etc.) ; les directives `MemoryMax=`, `MemoryHigh=`, `MemoryLow=`, `MemoryMin=`, `MemorySwapMax=`, `CPUQuota=`, `TasksMax=`, `Delegate=`, `KillMode=`, `ManagedOOM*=` configurent les limites. `systemctl set-property <unit> MemoryMax=1G` applique à chaud (et persiste dans `/etc/systemd/system.control`). Les slices permettent de regrouper (par exemple `system.slice/kubepods.slice`). Les runtimes de conteneurs créent des cgroups enfants (souvent via systemd) pour chaque conteneur et chaque pod.

**Commandes de base** :

```bash
mount | grep cgroup
ls /sys/fs/cgroup
cat /sys/fs/cgroup/cgroup.controllers
cat /sys/fs/cgroup/cgroup.subtree_control
cat /proc/self/cgroup
systemd-cgls
systemd-cgtop
```

## 4.2 Le contrôleur mémoire : fichiers et sémantique

Dans un cgroup v2 avec le contrôleur `memory` activé :

| Fichier | Rôle |
|---|---|
| `memory.current` | Consommation actuelle (anon, file, shmem, slab comptabilisé, etc., selon les postes de `memory.stat`) |
| `memory.peak` | Pic observé depuis la création (utile pour dimensionner, à remettre à zéro par écriture si supporté) |
| `memory.max` | Limite dure : au-delà, reclaim puis OOM dans le cgroup |
| `memory.high` | Seuil de throttling : au-delà, reclaim plus agressif et ralentissement des allocations (pas d'OOM direct) |
| `memory.low` | Protection « best-effort » contre le reclaim des parents, tant que la pression reste sous le seuil |
| `memory.min` | Protection dure : la mémoire du cgroup n'est pas récupérée tant que cette quantité est disponible |
| `memory.swap.max` | Limite de swap pour le cgroup (défaut hérité/illimité selon parent) |
| `memory.swap.current` / `memory.swap.peak` | Usage et pic de swap |
| `memory.events` | Compteurs d'événements : `low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill` |
| `memory.events.local` | Événements du cgroup seul (sans les descendants) |
| `memory.stat` | Détail : `anon`, `file`, `kernel`, `kernel_stack`, `pagetables`, `slab`, `slab_reclaimable`, `slab_unreclaimable`, `sock`, `shmem`, `zswap`, `zswapped`, `file_mapped`, `file_dirty`, `file_writeback`, `anon_thp`, `shmem_thp`, `inactive_anon`, `active_anon`, `inactive_file`, `active_file`, `unevictable`, `workingset_*`, `pgfault`, `pgmajfault`, `pgrefill`, `pgscan`, `pgsteal`, `pgactivate`, `pgdeactivate`, `pglazyfree`, `pglazyfreed`, `thp_fault_alloc`, `thp_collapse_alloc`, `hugetlb`, etc. |
| `memory.numa_stat` | Répartition par nœud (`anon`, `file`, `kernel`, `shmem`, `unevictable`, `slab`, etc.) |
| `memory.oom.group` | Si `1`, le noyau tue tout le cgroup plutôt qu'un seul processus lors d'un OOM cgroup (utile pour pods) |
| `memory.reclaim` | Fichier d'écriture : demander un reclaim proactif d'un nombre d'octets (noyau 6.1+) |
| `memory.pressure` | PSI du cgroup (`some`, `full`) |
| `memory.zswap.*` / `memory.swap.high` | Selon version : gestion zswap et throttling swap |
| `memory.oom_control` (v1) | N'existe pas en v2 ; utiliser `memory.events`, `memory.oom.group`, `cgroup.freeze`/`cgroup.kill` |

**Comptabilité** : `memory.current` inclut la mémoire des processus (anon, file mappé, shmem, piles, tables de pages, slab associés, sockets, etc.) selon les règles du noyau. Le page cache est compté dans le cgroup qui a amené la page (ou celui qui l'a allouée), avec des subtilités : un fichier lu par un conteneur peut être compté dans son cgroup puis réattribué/changé lors de l'éviction ou du chargement par un autre. Les pages `shmem` sont comptées dans le cgroup créateur ; c'est pourquoi un volume `/dev/shm` partagé ou des `tmpfs` peuvent créer des surprises entre conteneurs. Le slab et les structures noyau sont partiellement comptés (`kernel`, `slab`, `sock`, `pagetables`) ; `memory.stat` détaille.

**Hiérarchie** : les limites d'un enfant s'appliquent en plus de celles du parent ; un parent avec `memory.max` bas peut déclencher un OOM de ses descendants même si l'enfant a de la marge. `memory.low`/`min` protègent contre le reclaim exercé par les **ancêtres** ; ils ne protègent pas contre le dépassement de sa propre `memory.max`. `memory.high` est souvent plus utile qu'un `max` dur pour lisser la pression sans tuer, mais il peut throttler fortement.

**Exemple de création manuelle** (machine de test, root) :

```bash
cd /sys/fs/cgroup
echo '+memory' > cgroup.subtree_control
mkdir demo
echo '200M' > demo/memory.high
echo '256M' > demo/memory.max
echo '0' > demo/memory.swap.max
echo $$ > demo/cgroup.procs
# vérifier :
cat /proc/self/cgroup
cat demo/memory.current demo/memory.stat | head
```

**Attention** : écrire `$$` dans `cgroup.procs` déplace le shell courant (et ses futurs enfants) dans `demo` ; pour un test, utilisez un sous-shell ou `systemd-run --scope -p MemoryMax=256M` et nettoyez ensuite (`rmdir demo` après avoir déplacé les processus). `systemd-run --user` ou `--scope` simplifie la création et la suppression.

**Nettoyage et `cgroup.kill`** : supprimer un cgroup vide (`rmdir`), ou écrire `1` dans `cgroup.kill` pour tuer tous les processus du sous-arbre (noyau 5.14+) — utile pour un runtime, mais brutal. `cgroup.freeze` (1/0) gèle les tâches du cgroup (utilisé pour le checkpoint/restore et la gestion d'incidents).

## 4.3 Délégation, runtimes et conteneurs

**Délégation** : pour qu'un service non-root puisse créer des cgroups enfants (par exemple un runtime de conteneurs rootless), le parent doit déléguer : `chown` du répertoire et des fichiers de contrôle à l'utilisateur, et l'utilisateur peut alors écrire `cgroup.subtree_control` et créer des sous-cgroupes. systemd `Delegate=yes` configure cela pour une unité ; le service doit avoir les droits sur les fichiers (`cgroup.procs`, `cgroup.threads`, `cgroup.subtree_control`, `cgroup.controllers` et les fichiers de contrôle des enfants). Les contrôleurs disponibles dans le sous-arbre dépendent de ce que le parent a activé ; la délégation ne donne pas accès à des contrôleurs non activés.

**Docker/containerd** : chaque conteneur a son cgroup (souvent `/sys/fs/cgroup/system.slice/docker-<id>.scope` ou `kubepods.slice/...`), avec les limites passées (`--memory`, `--memory-swap`, `--memory-reservation`, `--oom-kill-disable` déconseillé). Le runtime écrit les limites, place le processus dans le cgroup et monte un namespace de cgroup (`cgroupns`) pour que le conteneur voie son propre sous-arbre. **Attention** : si vous montez `/sys/fs/cgroup` dans le conteneur avec `cgroupns=host`, le conteneur voit la hiérarchie de l'hôte et peut tenter de la modifier ; privilégiez les namespaces privés et les droits minimaux.

**Kubernetes** : le kubelet crée des cgroups pour les pods et les conteneurs, configure `memory.min/low` selon les requests (selon les fonctionnalités et la QoS), `memory.max` selon les limites, et utilise `memory.oom.group=1` pour les pods (selon configuration). Le détail est au Module 7.

**Pourquoi cgroups v2** : hiérarchie unique, règles cohérentes, contrôleurs modernes (PSI, `memory.high`, `memory.reclaim`, PSI par cgroup, Zoom), meilleure délégation, `cgroup.kill`, `memory.oom.group`. Les distributions modernes utilisent v2 par défaut ; en mode hybride, certaines fonctions manquent. Vérifiez `stat -fc %T /sys/fs/cgroup` (`cgroup2fs`) et `mount`.

## 4.4 TP 4 — Créer, déléguer et limiter un cgroup v2

**Objectif** : manipuler un cgroup v2 en toute sécurité sur une machine de test, lire ses compteurs et comprendre la délégation.

**Étape 1 — Inspection**. Relevez `cat /proc/self/cgroup`, `systemd-cgls`, `cat /sys/fs/cgroup/cgroup.controllers`, `cat /sys/fs/cgroup/cgroup.subtree_control`, `cat /sys/fs/cgroup/cgroup.type`. Vérifiez que c'est bien cgroup v2 (`stat -fc %T /sys/fs/cgroup`).

**Étape 2 — Création simple avec systemd-run** (plus sûr que manipuler le cgroup racine) :

```bash
systemd-run --scope --unit=memdemo -p MemoryMax=256M -p MemoryHigh=200M -p MemorySwapMax=0 \
  bash -c 'cat /proc/self/cgroup; sleep 60'
systemctl show memdemo -p ControlGroup -p MemoryMax -p MemoryHigh -p MemorySwapMax
```

Pendant le `sleep`, trouvez le cgroup (`systemd-cgls` ou `systemctl show -p ControlGroup`) et lisez `memory.current`, `memory.stat`, `memory.events`, `memory.pressure`. Créez un sous-cgroup si vous le souhaitez (avec `Delegate=yes` ou en root) et activez `+memory` dans `subtree_control`.

**Étape 3 — Limites en action**. Dans un sous-cgroup avec `memory.max=256M`, lancez un programme qui alloue 128 Mo puis 256 Mo, observez `memory.current`, `memory.events` (`high`/`max`), `memory.pressure`, `memory.peak`. Testez `memory.high` plus bas que `max` pour voir le throttling. Testez `memory.oom.group=1` et plusieurs processus dans le cgroup.

**Étape 4 — Délégation**. Créez un utilisateur de test ou utilisez un utilisateur non privilégié, configurez un cgroup parent avec `Delegate=yes` (ou `chown` manuel), vérifiez que l'utilisateur peut créer un enfant et écrire `memory.max` dans cet enfant, mais pas dans le parent non délégué. Notez les erreurs (`EACCES`, `EBUSY` si processus internes).

**Étape 5 — Nettoyage**. Quittez le scope, vérifiez que le cgroup est vide, supprimez-le (`rmdir` ou `systemctl stop memdemo`). Ne laissez pas de limites ou de processus orphelins.

**Critères de réussite** : vous savez créer un cgroup, activer un contrôleur pour ses enfants, déléguer, lire les compteurs et expliquer `memory.high` vs `memory.max`.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `echo '+memory' > cgroup.subtree_control` échoue | Contrôleur non disponible ou processus dans le cgroup | Lire `cgroup.controllers`, déplacer les processus, vérifier le parent |
| `EBUSY` en écrivant `cgroup.procs` | No internal process : contrôleurs distribués dans le parent | Déplacer les processus dans un enfant ou retirer le contrôleur du `subtree_control` |
| Imposible de créer un cgroup | cgroup v1/hybride, système de fichiers en lecture seule | Vérifier `mount`, `stat -fc %T`, options de montage |
| `memory.high` ne déclenche pas d'OOM | C'est un seuil de throttling, pas une limite dure | Utiliser `memory.max` pour une limite dure, surveiller `events`/`pressure` |
| `memory.max` impossible à écrire | Contrôleur absent, processus interne, valeur invalide | Vérifier `cgroup.controllers`, le type de cgroup et la syntaxe |
| Limites sans effet dans un conteneur | cgroupns host/privé, limites écrites au mauvais niveau | Lire `/proc/self/cgroup`, `systemd-cgls`, vérifier le chemin réel |

## 4.5 Vérifiez votre compréhension

1. Pourquoi ne peut-on pas mettre de processus dans un cgroup qui distribue des contrôleurs à ses enfants ?
2. Quelle différence entre `cgroup.controllers` et `cgroup.subtree_control` ?
3. Pourquoi `memory.high` est-il parfois préférable à `memory.max` pour un service ?
4. Comment un processus non-root peut-il gérer ses propres cgroups ?
5. Pourquoi `memory.current` peut-il différer de la somme des RSS des processus du cgroup ?

**Éléments de réponse**

1. Parce que la règle « no internal processes » garantit que les ressources d'un cgroup sont réparties uniquement entre ses enfants lorsque des contrôleurs y sont distribués ; sinon la sémantique de répartition serait ambiguë.
2. `cgroup.controllers` liste les contrôleurs disponibles pour ce cgroup (hérités du parent) ; `cgroup.subtree_control` liste ceux que ce cgroup a activés pour ses enfants (et qui deviennent disponibles pour eux).
3. Parce qu'il permet de throttler et de déclencher du reclaim avant d'atteindre une limite dure, lissant la pression sans tuer de processus ; mais il peut réduire fortement les performances, donc il se choisit avec des mesures et des marges.
4. Par délégation : le parent active les contrôleurs et donne les droits sur les fichiers de contrôle et `cgroup.procs`/`subtree_control` de son sous-arbre (ou via systemd `Delegate=yes`).
5. Parce que `memory.current` inclut aussi la comptabilité du noyau (slab, piles, tables de pages, sockets), le page cache, shmem, et applique des règles de comptabilité différentes du RSS ; certains pages partagées sont comptées une seule fois ou dans un autre cgroup.

> **À retenir**
> - **Hiérarchie unique, contrôleurs distribués** : comprendre `controllers`/`subtree_control` et la règle des processus internes.
> - **`memory.current/stat/events/peak/pressure`** sont les yeux du contrôleur mémoire.
> - **`high` throttlé, `max` tue, `low/min` protègent, `swap.max` borne le swap, `oom.group` tue le groupe.**
> - **Déléguez proprement** ; ne donnez pas accès à la hiérarchie de l'hôte depuis un conteneur non privilégié.

# Module 5 — Limites mémoire, reclaim, pression et OOM

> **Objectifs**
>
> - Comprendre comment le noyau applique `memory.high`, `memory.max`, `memory.low/min`, `swap.max` et la hiérarchie des cgroups.
> - Suivre le reclaim : listes LRU, scanners, `kswapd`, reclaim direct, `allocstall`, compaction, PSI.
> - Analyser et prévenir l'OOM : sélection de la victime, OOM global vs cgroup, `oom.group`, `oom_score_adj`, pièges en conteneur.
> - Utiliser `memory.reclaim`, `memory.pressure`, `memory.events`, `memory.stat` et les bons seuils d'alerte.
> - Réaliser le TP 5 : provoquer une pression contrôlée et un OOM dans un cgroup, puis diagnostiquer.

**Durée** : 5 h · **Prérequis** : Modules 1-4 · **TP associé** : TP 5.

## 5.1 Ce que fait le noyau quand la mémoire manque

Quand une allocation ne trouve pas de page libre, le noyau tente de **récupérer** (reclaim) des pages :

1. **Page cache propre** : éviction simple, pas d'I/O (les pages sont déjà sur disque) ; c'est le reclaim le moins coûteux.
2. **Pages anonymes / shmem** : écriture en swap (ou compression zswap/zram, ou zram) avant libération ; coût I/O et CPU.
3. **Pages sales** : writeback puis libération ; peut bloquer.
4. **Slab récupérable** : dentries/inodes selon pression (`vfs_cache_pressure`).
5. Si le reclaim ne suffit pas : **compaction** (pour les allocations d'ordre élevé), **reclaim direct** dans le contexte de l'allocation (l'application attend), **OOM killer** en dernier recours.

Deux modes de reclaim :

- **kswapd** (par nœud NUMA) : thread de fond qui maintient des marges de pages libres ; réveillé quand les zones passent sous des seuils (`watermark_low`/`watermark_high`). Il travaille en arrière-plan et peut être plus ou moins agressif.
- **Reclaim direct** : quand une allocation ne peut être satisfaite immédiatement, le processus allouateur exécute lui-même le reclaim (`allocstall`), ce qui augmente sa latence et peut bloquer. C'est la cause de nombreux pics applicatifs.

À cela s'ajoutent la **fragmentation** et la **compaction** : une allocation de 2 Mo (THP) peut déclencher une compaction synchrone, coûteuse en CPU, alors qu'il reste des pages libres fragmentées.

**Listes LRU** : le noyau maintient des listes actives/inactives pour l'anonyme et le fichier (et une liste non évincable pour `mlock`/`unevictable`). Il promeut/dégrade les pages selon les accès, ce qui influence l'ordre de récupération. Vous les voyez dans `memory.stat`: `active_anon`, `inactive_anon`, `active_file`, `inactive_file`, `unevictable`, `workingset_*`. Un gros `inactive_file` est généralement sain (cache froid récupérable) ; un `unevictable` élevé signifie que `mlock`/huge pages bloquent le reclaim, ce qui peut précipiter l'OOM.

## 5.2 Limites de cgroup : sémantique exacte

- **`memory.max`** : limite dure. Quand `memory.current` atteint `max`, le noyau tente du reclaim dans le cgroup (y compris le page cache du cgroup) ; si cela ne suffit pas, il déclenche l'**OOM du cgroup** (tue un processus, ou tout le cgroup si `memory.oom.group=1`). Les événements sont comptés dans `memory.events` (`max`, `oom`, `oom_kill`, `oom_group_kill`). `max` ne garantit pas une allocation immédiate : elle peut ralentir avant l'OOM.
- **`memory.high`** : seuil de throttling. Au-dessus, les allocations du cgroup sont ralenties et le reclaim devient plus agressif ; le cgroup est pénalisé par rapport à ses voisins. Pas d'OOM direct, mais une dégradation de performance (latence) et, si la pression persiste, un risque d'OOM par dépassement de `max` ou par un autre mécanisme. Les événements `high` comptent les épisodes. C'est un outil de lissage et de protection des voisins, à utiliser avec des marges.
- **`memory.low`** : protection « best-effort ». Le reclaim des parents évite de récupérer les pages de ce cgroup tant que la pression reste dans une plage ; au-delà, la protection peut céder. Ne protège pas contre `memory.max` du cgroup.
- **`memory.min`** : protection dure. Le noyau ne récupère pas la mémoire du cgroup en dessous de `min`, même sous pression ; si la pression globale est telle que `min` ne peut être respecté partout, le noyau peut tuer des processus pour tenir les `min` (selon configuration et disponibilité). À réserver aux charges critiques et à dimensionner avec la mémoire réellement garantie.
- **`memory.swap.max`** : plafonne le swap par cgroup. `0` empêche le swap du cgroup ; combiné à `memory.max`, l'espace mémoire effectif est `max + swap.max` (au moins pour l'anonyme/shmmem swappable). Attention à `memory.swap.high` (throttling swap) selon version.
- **`memory.max` dans les parents** : les limites s'appliquent à chaque niveau. Un parent avec une limite basse peut provoquer l'OOM d'un enfant même si `l'enfant` a de la marge ; `memory.events` du parent compte les OOM de ses descendants, `memory.events.local` seulement les siens. En Kubernetes, cela se traduit par les limites de pod et de nœud.

**Interaction avec le reclaim parent** : le noyau récupère dans la hiérarchie en tenant compte de `low/min` et de l'usage relatif ; un groupe sans protection peut être récupéré au profit d'un groupe protégé. C'est la base de l'isolation multi-tenant : `min/low` pour les charges garanties, `high/max` pour borner les autres.

**`memory.reclaim`** (noyau 6.1+) : écrire par exemple `100M` dans `memory.reclaim` demande au noyau de récupérer environ 100 Mo dans le cgroup (best-effort), de manière proactive. Utile pour un service qui veut rendre du cache après un gros traitement ou pour tester le reclaim sans attendre la pression. Coûteux (scan, I/O éventuelle) ; ne l'utilisez pas en boucle sur le hot path. Vérifiez le support : si le fichier n'existe pas, le noyau est plus ancien.

**`memory.peak`** : pic depuis la création, utile pour dimensionner et détecter les dérives. Remise à zéro par écriture (si supportée) après un redémarrage ou un cycle. En Kubernetes, les métriques de working set et de RSS complètent.

## 5.3 Pression : PSI et indicateurs

`memory.pressure` (par cgroup) et `/proc/pressure/memory` (global) exposent :

- `some avg10/avg60/avg300 = X` : pourcentage de temps où au moins une tâche a été retardée par un manque de mémoire (reclaim, attente) ; un `some` élevé indique que la pression affecte le service.
- `full` : pourcentage de temps où **toutes** les tâches non inactives ont été retardées ; plus grave, spécifique à la mémoire (pas de `full` pour CPU). Un `full` non nul est un signal d'alerte fort (l'application ne peut pas progresser à cause de la mémoire).

PSI est plus fiable que le simple taux d'occupation : un cache de 90 % avec `full=0` peut être sain ; 70 % avec `full` élevé indique un vrai problème (reclaim, fragmentation, swap). Utilisez PSI pour les alertes et pour corréler avec la latence applicative : `some`/`full` augmentent souvent **avant** l'OOM.

**`allocstall` et `pgscan/pgsteal`** : `/proc/vmstat` et `memory.stat` montrent l'activité de reclaim. Beaucoup de `pgscan`/`pgsteal` avec peu de progrès ou un `allocstall` élevé signalent un manque de pages récupérables ou une pression directe. `pgmajfault` élevé = I/O de pages (swap ou fichier), `workingset_refault` élevé = pages récupérées puis rechargées, ce qui indique un working set plus grand que la mémoire disponible ou une mauvaise protection.

**Pourquoi le reclaim peut créer des pics** : le reclaim direct s'exécute dans le processus qui alloue ; il scanne, attend des I/O de swap/writeback, etc. Une allocation dans un service peut donc prendre des millisecondes. En conteneur, la limite `memory.max` et les dirty pages aggravent. Pour limiter : dimensionner, réduire le working set, séparer page cache et anonyme, contrôler le writeback, utiliser `memory.high` avec marge, éviter le swap non maîtrisé, et surveiller PSI.

## 5.4 OOM : qui est tué, et pourquoi

**OOM global** : le noyau ne peut pas récupérer assez de mémoire sur un nœud. Il choisit un processus (ou un cgroup) à tuer selon le score OOM (mémoire utilisée, `oom_score_adj`, âge, privilèges, etc.). Les logs `dmesg`/`journalctl -k` montrent l'événement, les processus candidats et la victime (`Killed process ... (oom_score_adj=...)`).

**OOM de cgroup** : quand un cgroup atteint `memory.max` sans pouvoir récupérer assez, le noyau tue un processus **dans ce cgroup** (ou tout le cgroup si `memory.oom.group=1`, ce qui est le comportement recommandé pour les pods/conteneurs : on ne veut pas qu'un processus du pod survive à la mort d'un autre). `memory.events` : `oom`, `oom_kill`, `oom_group_kill`.

**Chronologie typique** :

1. `memory.current` monte vers `memory.max`, `memory.stat` montre la composition (`anon`, `file`, `shmem`, `slab`, etc.).
2. Reclaim : `pgscan`, `pgsteal`, `workingset_refault`, `allocstall` ; `memory.events` `max` augmente.
3. Si la récupération échoue ou si les pages ne sont pas récupérables (anon sans swap, `mlock`, `unevictable`, slab non récupérable), le noyau tue un processus.
4. `memory.events` `oom`/`oom_kill` ; `dmesg`/journal du runtime ; le processus disparaît (code 137 dans Docker/Kubernetes).

**Facteurs qui rendent l'OOM surprenant** :

- **Page cache** : un fichier lu par le conteneur peut être compté dans son cgroup ; `memory.current` monte alors que le processus n'a pas alloué d'anonyme, et le reclaim peut le récupérer (ou bloquer sur des pages sales).
- **Shmem/tmpfs** : `/dev/shm` ou volumes `emptyDir` en mémoire ; les pages shmem sont comptées dans le cgroup créateur et peuvent être swappées si `swap.max` le permet. Un `df` sur `/dev/shm` ne montre pas la limite cgroup réelle.
- **Slab et sockets** : des connexions/sockets ou des structures noyau peuvent consommer beaucoup ; `memory.stat` (`sock`, `slab`, `kernel_stack`) aide.
- **Mémoire non récupérable** : `mlock`, hugetlb, `unevictable`, pages sales en écriture, allocations noyau.
- **Hiérarchie** : un parent plus restrictif que l'enfant ; `memory.max` du pod vs des conteneurs ; limites du nœud.
- **THP/compaction** : les huge pages consomment par blocs de 2 Mo et peuvent être scindées ; la compaction échoue sous pression. En Kubernetes, la mémoire de working set et les limites d'éviction sont liées.
- **`oom_score_adj` mal placé** : un processus important avec un score élevé, ou un processus secondaire protégé qui fait tuer le principal.

**Prévention** : dimensionner avec des profils de charge, `memory.high` avec marge, `memory.max` au-dessus du pic réel + marge, `memory.oom.group=1` pour les pods, `memory.min/low` pour les charges garanties, surveiller PSI et `memory.events`, limiter le page cache sale et les shmem, préférer un stockage non mémoire pour les gros fichiers, tester les scénarios de saturation, et prévoir un redémarrage/éviction contrôlés plutôt qu'un OOM au hasard.

## 5.5 TP 5 — Pression et OOM dans un cgroup

**Objectif** : provoquer une pression contrôlée et un OOM dans un cgroup de test, lire les compteurs et expliquer la chronologie.

**Préparation** : machine de test ou VM ; ne le faites pas sur un système de production. Utilisez `systemd-run --scope` ou un cgroup dédié avec le contrôleur `memory`.

**Étape 1**. Créez un cgroup/scope avec `memory.max=200M`, `memory.swap.max=0`, `memory.oom.group=1`. Lancez un programme qui alloue des pages anonymes par blocs de 1 Mo toutes les 100 ms et les touche, jusqu'à atteindre 300 Mo, en affichant l'usage toutes les secondes (ou lisez `memory.current` en parallèle). Observez `memory.current`, `memory.events`, `memory.pressure`, `memory.stat`, `memory.peak` pendant l'expérience. Notez le moment où l'OOM survient et le processus tué.

**Étape 2**. Refaites avec `memory.high=150M` et `memory.max=200M` (ou pas de max) : observez le throttling, `memory.events high`, la latence des allocations (mesurez le temps par pas de 1 Mo). Combien de temps le programme met-il à dépasser 150 Mo ? Que se passe-t-il sans `max` ?

**Étape 3**. Ajoutez du page cache : lisez un fichier de 300 Mo dans le même cgroup (ou mappez-le) en même temps que l'allocation anonyme. Observez la composition `anon`/`file` et le reclaim. Puis testez avec `memory.min`/`low` sur un cgroup protégé et un cgroup « agresseur » sous pression : lequel est récupéré ?

**Étape 4**. Testez `memory.reclaim` : écrivez par exemple `50M` dans `memory.reclaim` après avoir rempli du page cache ; observez `file` diminuer et `memory.events`/`memory.pressure`. Que se passe-t-il si vous demandez plus que la mémoire récupérable ?

**Étape 5**. Rédigez une chronologie : événements, compteurs, processus tués, latence observée. Proposez un dimensionnement (`high`, `max`, `swap.max`, `oom.group`) pour un service dont le working set anon est de 120 Mo, le pic à 180 Mo, et qui lit 200 Mo de fichiers.

**Critères de réussite** : vous savez distinguer `high` et `max`, expliquer l'OOM, lire les événements et justifier des limites avec une marge.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Aucun OOM malgré un dépassement apparent | Page cache récupéré, `max` pas atteint ou mal lu | Lire `memory.current` et `memory.stat`, vérifier le chemin cgroup réel |
| Le processus principal survit, l'auxiliaire meurt | OOM tue un seul processus sans `oom.group` | Mettre `memory.oom.group=1` pour le groupe applicatif |
| Service tué sans `memory.events oom` dans son cgroup | OOM du parent/nœud, éviction Kubernetes, `SIGKILL` externe | Lire les événements du parent et du nœud, `dmesg`, événements kubelet |
| `memory.high` sans effet mesurable | Allocation pas assez fréquente, pression insuffisante | Augmenter la charge, mesurer latence/allocs, vérifier `events high` |
| `memory.reclaim` échoue ou ignore la demande | Pas de mémoire récupérable, noyau ancien, valeur invalide | Vérifier `memory.stat`, la version du noyau, les droits |
| `rmdir` du cgroup échoue | Processus restants dans le sous-arbre | `cgroup.kill`/déplacer les processus, vérifier les enfants |

## 5.6 Vérifiez votre compréhension

1. Quelle est la différence de comportement entre `memory.high` et `memory.max` ?
2. Pourquoi `memory.current` peut-il augmenter alors que le processus n'alloue pas de mémoire anonyme ?
3. Pourquoi PSI est-il un meilleur signal d'alerte que le taux d'occupation mémoire ?
4. Pourquoi `memory.oom.group=1` est-il recommandé pour un pod ?
5. Pourquoi un processus peut-il être tué par un OOM alors que son propre cgroup a de la marge ?

**Éléments de réponse**

1. `high` déclenche du throttling et un reclaim plus agressif sans tuer directement ; `max` est une limite dure qui déclenche reclaim puis OOM du cgroup si la mémoire ne peut être récupérée.
2. Parce que `memory.current` inclut le page cache, shmem, slab, sockets, tables de pages et piles comptabilisés dans le cgroup ; lire ou mapper un fichier augmente le cache compté dans le groupe.
3. Parce que PSI mesure le temps réel perdu à cause de la pression (reclaim, attentes), alors que le taux d'occupation ne dit pas si le système souffre : un cache élevé peut être sain, une pression élevée est un problème direct.
4. Parce qu'un pod est une unité de vie ; laisser survivre un processus secondaire après la mort du processus principal crée un état incohérent. Tuer tout le groupe simplifie le redémarrage et la cohérence.
5. Parce que les limites du parent ou du nœud peuvent être atteintes, ou un OOM global peut survenir ; les pages comptées dans d'autres cgroups (shmem partagé) ou la contrainte de nœud peuvent aussi affecter le processus.

> **À retenir**
> - **`high` lisse et throttlé, `max` tue, `low/min` protègent, `swap.max` borne le swap, `oom.group` tue le groupe.**
> - **Le reclaim direct et le writeback créent des pics ; PSI (`some`/`full`) est le signal d'alerte.**
> - **L'OOM n'est pas seulement une question de RSS** : page cache, shmem, slab, hiérarchie et nœud comptent.
> - **Dimensionnez avec les pics, testez la saturation, surveillez les événements.**

# Module 6 — Mémoire partagée, tmpfs, shmem et secrets

> **Objectifs**
>
> - Comprendre la mémoire anonyme partagée : `MAP_SHARED|MAP_ANONYMOUS`, POSIX shm, `memfd`, tmpfs, et leur comptabilité (shmem).
> - Maîtriser le cycle de vie et la limitation des segments partagés, y compris swap et cgroups.
> - Comparer les mécanismes de secrets en mémoire (`mlock`, `memfd_secret`, chiffrement, core dumps, swap) et leurs limites.
> - Connaître KSM, les pages zéro, la déduplication et leurs risques (côté canal, empreinte, sécurité).
> - Diagnostiquer les fuites et les surprises inter-conteneurs (tmpfs partagé, shmem, `/dev/shm`).

**Durée** : 3 h · **Prérequis** : Modules 1-5.

## 6.1 Mémoire partagée : les mécanismes

Plusieurs mécanismes permettent à des processus de partager de la mémoire :

| Mécanisme | Allocation | Comptage | Persistance | Remarques |
|---|---|---|---|---|
| `mmap(MAP_SHARED|MAP_ANONYMOUS)` | Anonyme, non lié à un fichier | shmem, cgroup créateur | Fin au dernier `munmap`/mort | Hérité après `fork`, partagé entre processus via `fork` uniquement (ou `SCM_RIGHTS`/pidfd? pas de nom) |
| POSIX shm (`shm_open`) | Objet dans `/dev/shm` (tmpfs) | shmem | Persiste jusqu'à `shm_unlink` et dernière fermeture | Nom global dans le namespace IPC/mount ; fichiers visibles dans `/dev/shm` |
| `memfd_create` | Fichier anonyme en mémoire (tmpfs interne) | shmem | Tant qu'un fd/ mapping existe | Peut être scellé (`F_SEAL_*`), passé via `SCM_RIGHTS`, utilisé par `memfd_secret` (secret) |
| tmpfs monté | Fichier dans un tmpfs | shmem | Jusqu'à suppression/démontage | `size=`, `nr_inodes=` ; `/dev/shm` est un tmpfs |
| Fichier mappé `MAP_SHARED` | Page cache du fichier | Page cache (file), pas shmem | Sur disque | Peut être `mlock`é, `msync` pour la persistance |
| KSM | Déduplication de pages anonymes | Comptée selon les pages | - | Désactivé par défaut sur beaucoup de distributions ; voir 6.4 |

**Points clés** :

- Un **shmem** est un objet de page cache « sans fichier sur disque » : il vit en RAM et peut être **swappé** si le swap est actif et autorisé. Le nom « tmpfs » ne signifie pas « épinglé en RAM ». Un fichier de `/dev/shm` peut donc être écrit sur disque de swap, ce qui est un problème pour des secrets et une surprise pour le dimensionnement.
- **Comptabilité** : les pages shmem sont comptées dans le cgroup qui les alloue/crée (premier écrivain, allocation), pas dans celui qui les mappe simplement ; elles apparaissent aussi dans le RSS des mappeurs. Un segment créé par un processus « plateforme » et mappé par 10 conteneurs est compté chez le créateur ; si le conteneur crée lui-même son `/dev/shm`, il est compté chez lui.
- **`/dev/shm` en conteneur** : chaque conteneur a typiquement son propre montage `/dev/shm` (taille par défaut 64 Mo dans Docker, réglable via `--shm-size` ; Kubernetes `emptyDir` medium Memory, `shm` size dans les volumes). Un `/dev/shm` trop petit fait échouer les applications (bases de données, navigateurs, calcul distribué) avec `ENOSPC` ou `SIGBUS` ; un `/dev/shm` trop grand augmente la mémoire du cgroup (les pages écrites sont comptées) et peut déclencher l'OOM. Vérifiez `df -h /dev/shm` **et** la limite cgroup : le tmpfs peut afficher de l'espace libre alors que le cgroup est proche de `memory.max`.
- **Shm partagé entre conteneurs** : un volume `hostPath` pointant sur `/dev/shm` de l'hôte ou un montage tmpfs partagé expose la mémoire de l'hôte et casse l'isolation ; à éviter. `emptyDir{medium: Memory}` est par pod et limité par la limite mémoire du pod ; un volume `emptyDir` mémoire consomme de la mémoire du pod (shmem), pas du disque.
- **`shm_unlink`** : supprime le nom, pas les pages tant que des mappings/fds existent ; un processus peut donc garder des pages « supprimées » visibles via `lsof +L1`/`/proc/*/maps`.
- **`memfd_create`** : crée un fichier mémoire anonyme avec un fd, sans nom dans le système de fichiers (nom de debug seulement). Sceaux : `F_SEAL_SHRINK`, `F_SEAL_GROW`, `F_SEAL_WRITE`, `F_SEAL_SEAL` ; utiles pour passer un buffer immuable à un autre processus ou au noyau (par exemple pour `execve`/`fexecve` d'un exécutable mémoire, ou pour des bibliothèques). Un `memfd` scellé en écriture ne peut plus être modifié, ce qui protège l'intégrité du contenu, pas sa confidentialité.
- **`memfd_secret`** (noyau 5.14+, `CONFIG_SECRETMEM`, x86) : alloue de la mémoire **retirée du direct map du noyau** (« secret memory »), non accessible via les mappings linéaires, pour limiter les fuites par des failles ou des lectures noyau. Elle n'est pas swappable, pas dumpable par défaut (selon configuration) et destinée à des secrets cryptographiques à courte durée de vie. Vérifiez le support (`/proc/sys/kernel/io_uring_disabled` n'a rien à voir ; regardez `memfd_secret` dans la doc noyau et `grep -i secretmem /proc/kallsyms` ou testez l'appel), les restrictions (souvent root/capabilities, noyau configuré) et les limites de taille (`RLIMIT_MEMLOCK` ou `secretmem` comptabilité). Tous les processus n'en ont pas besoin ; pour la plupart des applications, `mlock` + pas de core dump + swap chiffré suffisent, mais `memfd_secret` apporte une défense en profondeur contre les lectures du direct map.

## 6.2 Fuites, doubles comptages et diagnostic

**Fuites de shmem** : un processus crée un segment, le mappe, puis meurt sans `shm_unlink` (pour POSIX shm) → l'objet reste dans `/dev/shm` et consomme de la mémoire jusqu'à suppression manuelle ou redémarrage. `df -h /dev/shm`, `ls -lh /dev/shm`, `lsof +L1` et `ipcs -m` (pour SysV) aident. Les segments SysV (`shmget`) ont des limites (`kernel.shmmni`, `shmmax`, `shmall`) et ne sont pas automatiquement nettoyés ; `ipcs -m`, `ipcrm` sont les outils. Un segment `MAP_SHARED|MAP_ANONYMOUS` disparaît quand tous les mappeurs le ferment, mais un enfant qui en hérite et reste vivant le maintient.

**Page cache partagé et cgroup** : un fichier lu par un conteneur est compté dans son cgroup ; s'il est partagé par plusieurs, le comptage peut être réattribué selon les lectures/évictions. Ne concluez pas qu'un conteneur « possède » le fichier simplement parce que `memory.current` a augmenté après une lecture ; regardez `memory.stat` (`file`, `file_mapped`, `file_dirty`) et le comportement du reclaim.

**`memory.stat` pour shmem** : `shmem` (pages shmem), `shmem_thp`, `shmem_pmdmapped`, `shmem_file` (selon version) ; `inactive_anon`/`active_anon` classent le shmem/anonyme. `unevictable` indique ce qui ne peut pas être récupéré (mlock, hugetlb, etc.).

**Outils** :

```bash
df -h /dev/shm; ls -lah /dev/shm; find /dev/shm -maxdepth 2 -ls
ipcs -m; ipcs -l
lsof +L1 | grep -E 'deleted|shm' | head
ls -l /proc/<pid>/fd | grep -E 'memfd|shm'
cat /proc/<pid>/maps | grep -E 'dev/shm|memfd|rw-s'
grep -E 'Shmem|ShmemHuge|ShmemPmd|AnonHuge' /proc/meminfo
grep -E 'shmem|unevictable|slab|file|anon' /sys/fs/cgroup/<path>/memory.stat
```

## 6.3 Secrets en mémoire : menaces et défenses

Un secret (clé, mot de passe, jeton, certificat privé) peut fuiter par :

- **swap** : pages anonymes ou shmem écrites sur disque ; `mlock`/`mlockall` empêchent le swap, mais nécessitent des limites/capabilities et augmentent l'usage mémoire non récupérable (risque d'OOM) ; un swap chiffré réduit la menace disque.
- **core dumps** : un crash peut écrire la mémoire du processus dans un fichier core lisible ; `prctl(PR_SET_DUMPABLE, 0)`, limites `RLIMIT_CORE=0`, `coredump_filter`, ou configuration systemd (`LimitCORE=0`, `CoredumpFilter=`) ; attention aux outils de crash reporting (sentry, etc.) et aux minidumps.
- **ptrace/proc mem** : un processus du même utilisateur (ou root) peut lire `/proc/<pid>/mem` si `ptrace` est autorisé ; `prctl(PR_SET_DUMPABLE, 0)`, `prctl(PR_SET_PTRACER, ...)`, Yama (`kernel.yama.ptrace_scope`), et séparation des utilisateurs/namespaces ; `memfd_secret` retire la mémoire du direct map mais n'empêche pas un processus compromis avec les mêmes privilèges de lire ses propres secrets.
- **mémoire non initialisée** : `malloc` renvoie de la mémoire potentiellement issue d'anciennes pages (ou zéro pour les nouvelles pages anonymes, mais pas garanti pour les réutilisations) ; utilisez `calloc`/`explicit_bzero`/`memset_s` pour les secrets, et attention aux copies temporaires (chaînes, logs, `std::string`, swap des bibliothèques). `mlock` + `madvise(MADV_DONTDUMP)` + `MADV_DONTNEED`/`MADV_FREE` à la fin (avec prudence), et effacement explicite).
- **fork/COW** : un secret dans une page partagée après `fork` peut être copié dans le processus enfant, ou rester dans une page COW ; un child qui dump ou fuit la mémoire expose le secret. `memfd_secret` n'est pas héritable/partageable de la même manière (selon spécifications), vérifiez.
- **KSM** : la déduplication peut créer des canaux auxiliaires (timing, *dedup* attacks) permettant de déduire le contenu de pages secrètes en observant la mémoire ou les temps d'accès ; pour des secrets, désactivez KSM sur les VMA concernées (`MADV_UNMERGEABLE`, `prctl(PR_SET_MDWE, ...)` selon version) ou globalement. KSM est désactivé par défaut sur beaucoup de distributions ; s'il est activé, comprenez le risque.
- **logs et monitoring** : ne journalisez jamais un secret (même en debug) ; attention aux crash reports, aux traces, aux erreurs qui incluent des buffers, aux `env`/`/proc/<pid>/environ` (lisible par le même utilisateur, et parfois par root/agents de monitoring). Les variables d'environnement sont souvent exposées aux sidecars, aux dumps et aux logs ; préférez des fichiers/volumes ou des mécanismes dédiés (HSM, Vault, secrets injectés en mémoire avec fd, etc.).
- **cgroups/namespaces** : un conteneur compromise peut lire la mémoire de ses propres processus (normal) et, s'il est privilégié ou partage des IPC/mount namespaces, celle d'autres ; attention aux volumes `/dev/shm` partagés, aux `hostPID`/`hostIPC`, aux sockets et aux bibliothèques partagées.
- **hibernation/suspend** : l'image d'hibernation contient la RAM (chiffrée ou non) ; à considérer pour les postes/ordinateurs portables ; sur serveurs, rarement activée.

**Défenses pratiques** : minimiser la durée de vie des secrets en clair, les chiffrer au repos et en mémoire si l'application le permet, éviter les copies, `mlock` (avec des limites), `madvise(MADV_DONTDUMP)`, `RLIMIT_CORE=0`, `PR_SET_DUMPABLE=0`, swap chiffré ou désactivé, `memfd_secret` si disponible pour les secrets critiques, désactiver KSM sur les secrets, et limiter les accès (`ptrace_scope`, utilisateurs dédiés, namespaces). Aucune de ces mesures n'est parfaite : combinez-les et documentez le modèle de menace.

## 6.4 KSM, pages zéro et déduplication

**Page zéro** : les pages anonymes neuves sont initialisées à zéro par le noyau ; une lecture d'une page anonyme non touchée peut être servie par la page zéro partagée sans allouer de page physique. `perf`/`smaps` peuvent montrer des pages non résidentes ou partagées. Cela économise de la mémoire pour les grandes zones virtuelles peu utilisées, mais ne doit pas être confondu avec un manque d'engagement.

**KSM** (*Kernel Samepage Merging*) : un thread noyau (`ksmd`) scanne les pages anonymes marquées `MADV_MERGEABLE` (ou globalement selon configuration) et fusionne les pages identiques dans une seule page en lecture seule, économisant de la RAM (utile pour les VM, les conteneurs avec des pages identiques, certains workloads). Contreparties : CPU de scan, latence de déduplication, et **risques de sécurité** (canaux auxiliaires, *memory dedup attacks*), ainsi qu'une augmentation de la latence au premier accès après fusion. `/sys/kernel/mm/ksm/` expose `run`, `pages_shared`, `pages_sharing`, `pages_unshared`, `pages_volatile`, `sleep_millisecs`, etc. ; `MADV_UNMERGEABLE` ou `PR_SET_MDWE` (noyau récent) limite la fusion sur certaines zones. Pour des conteneurs multi-tenant non fiables, KSM est généralement déconseillé ; pour des VM de même modèle, il peut être utile mais doit être évalué.

**Zswap/zram** déduisent/compressent aussi, mais au niveau du swap ; voir Module 2.

## 6.5 Vérifiez votre compréhension

1. Pourquoi un fichier `/dev/shm` peut-il être écrit sur disque, et quelles conséquences pour un secret ?
2. Dans quel cgroup est comptée une page shmem créée par un processus et mappée par dix autres ?
3. Pourquoi `df -h /dev/shm` peut-il afficher de l'espace alors qu'un conteneur est proche de l'OOM ?
4. Qu'apporte `memfd_secret` par rapport à `mlock`, et quelles sont ses limites ?
5. Pourquoi KSM peut-il être dangereux pour des secrets ou des locataires non fiables ?

**Éléments de réponse**

1. Parce que tmpfs/shmem est éligible au swap (comme l'anonyme) si le swap est actif et autorisé dans le cgroup ; un secret peut alors être écrit sur le disque de swap, d'où le besoin de swap chiffré, `mlock`/`memfd_secret` ou désactivation du swap.
2. Dans le cgroup qui a alloué/créé la page (premier écrivain/allocateur), selon les règles de comptabilité shmem ; elle apparaît aussi dans le RSS des mappeurs, mais n'est pas comptée dix fois dans les cgroups.
3. Parce que le tmpfs a sa propre limite (`size=`, ou valeur par défaut) et que l'espace affiché est celui du montage ; la limite du cgroup (`memory.max`) s'applique à la somme de la mémoire du conteneur, y compris les pages shmem déjà écrites, qui peuvent avoir été comptées et non encore récupérées.
4. `memfd_secret` retire la mémoire du direct map du noyau et la rend non swappable/non dumpable par défaut, ce qui limite les fuites par le noyau ou les dumps ; limites : support noyau/arch/config, privilèges/capabilities, pas de partage facile avec d'autres processus, taille limitée, ne protège pas contre un processus compromis ayant les mêmes droits que le propriétaire du secret.
5. Parce que KSM crée des pages partagées entre processus qui peuvent être contrôlés par des locataires différents ; les canaux auxiliaires (timing, accès, écriture) peuvent permettre de déduire la présence ou le contenu de données, et le coût CPU/latence n'est pas nul.

> **À retenir**
> - **Shmem = RAM swappable, comptée dans le cgroup créateur** ; `/dev/shm` n'est pas épinglé.
> - **`memfd_create`/sceaux** pour l'intégrité et le partage de buffers ; **`memfd_secret`** pour retirer les secrets du direct map quand disponible.
> - **Secrets** : minimiser la durée de vie, `mlock`, pas de core dump, pas de logs, swap chiffré, KSM maîtrisé.
> - **Diagnostiquer avec `memory.stat`, `smaps`, `lsof`, `ipcs`, `/dev/shm`**, pas seulement avec `free`.

# Module 7 — Conteneurs, Kubernetes et isolation mémoire

> **Objectifs**
>
> - Comprendre comment Docker/containerd et Kubernetes traduisent les demandes de mémoire en cgroups, limites et protections.
> - Maîtriser requests/limits, QoS (Guaranteed/Burstable/BestEffort), working set, éviction kubelet, `OOMKilled` et redémarrages.
> - Comprendre les pièges spécifiques : page cache compté, `/dev/shm`, `emptyDir` mémoire, sidecars, pods `Guaranteed`, limites du nœud.
> - Diagnostiquer un `OOMKilled` ou une éviction et dimensionner des workloads avec méthode.
> - Réaliser un audit de dimensionnement et un exercice de saturation.

**Durée** : 4 h · **Prérequis** : Modules 1-6.

## 7.1 De la requête Kubernetes au cgroup

Dans Kubernetes, chaque pod est un ensemble de conteneurs partageant un cgroup de pod (et un namespace réseau, IPC, etc.). Le kubelet, via le CRI (containerd/CRI-O), crée :

- un **cgroup de pod** (souvent `/kubepods.slice/kubepods-<qos>.slice/kubepods-<qos>-<poduid>.slice`) qui contient les cgroups des conteneurs ;
- un **cgroup par conteneur**, avec les limites mémoire.

**Requests et limits** :

- **Requests** : mémoire demandée pour la planification (scheduler) et la protection (`memory.min`/`low` selon les fonctionnalités et la QoS ; le kubelet configure `memory.min` à la request pour les pods Guaranteed/Burstable selon les versions et configurations, ou utilise des mécanismes de protection du nœud). Une request n'est pas une limite dure ; le conteneur peut utiliser plus si le nœud a de la place.
- **Limits** : `memory.max` du conteneur (limite dure). Si le conteneur dépasse sa limite et que le reclaim ne suffit pas, l'OOM cgroup tue un processus (souvent le processus principal) → statut `OOMKilled`, redémarrage selon `restartPolicy`.
- **Limite du pod** : la somme des limites des conteneurs (ou une limite explicite ? Kubernetes n'a pas de champ `limits.memory` au niveau pod, mais le cgroup pod a une limite calculée par le kubelet) ; les sidecars comptent dans le pod.
- **Limite du nœud** : la capacité du nœud (allocatable) est partagée ; le kubelet réserve de la mémoire pour le système (`kube-reserved`, `system-reserved`, `eviction-hard`), et évince des pods si le nœud manque de mémoire (voir 7.3).

**QoS** :

- **Guaranteed** : tous les conteneurs ont des requests et limites mémoire (et CPU) égales ; pods prioritaires pour la protection et le placement ; le kubelet peut protéger leur mémoire (`memory.min` = request) et ils sont moins susceptibles d'être évincés.
- **Burstable** : au moins une request/limite définie et pas Guaranteed ; usage élastique jusqu'à la limite ; éviction possible en cas de pression du nœud.
- **BestEffort** : aucune request/limite ; peut utiliser la mémoire disponible mais est le premier évincé et le premier soumis à l'OOM du nœud.

**`OOMKilled`** : le processus a été tué par l'OOM killer du cgroup (limite du conteneur) ou du nœud. Vérifiez `kubectl describe pod` (`Last State: Terminated, Reason: OOMKilled, Exit Code: 137`), `kubectl get pod -o yaml`, les événements, les logs du kubelet et `dmesg` du nœud. Attention : un conteneur peut être tué par l'OOM du **pod** (limite agrégée) ou du **nœud** (pression globale/éviction), pas seulement par sa propre limite ; et un `SIGKILL` par `kubectl delete`/liveness probe a aussi le code 137 sans OOM.

**Page cache** : le working set mémoire d'un conteneur (dans `kubectl top pod`/cAdvisor) est calculé à partir de l'usage mémoire moins le page cache inactif (selon les métriques cAdvisor/Kubernetes). Un conteneur qui lit beaucoup de fichiers peut voir `container_memory_usage_bytes` élevé (cache), sans que son working set le soit ; sa limite `memory.max` s'applique néanmoins à l'usage complet (y compris le cache compté), qui peut être récupéré sous pression. Un cache sale (écritures) peut bloquer le reclaim. En cas de dimensionnement, considérez le working set (anon + cache actif + shmem) et le pic, pas seulement la moyenne.

**`/dev/shm`** : dans Docker, `--shm-size` (défaut 64 Mo) crée un tmpfs ; dans Kubernetes, le montage `/dev/shm` par défaut est un `emptyDir` medium Memory avec une taille par défaut (souvent 64 Mo, dépend du runtime/CRI). Pour les bases de données ou les applications qui utilisent beaucoup `/dev/shm`, il faut un volume `emptyDir: {medium: Memory, sizeLimit: ...}` ou un volume dédié ; les pages écrites comptent dans la mémoire du pod et peuvent provoquer un `OOMKilled`. Un volume `hostPath` vers `/dev/shm` de l'hôte est à proscrire (isolation).

**Volumes `emptyDir` mémoire** : `medium: Memory` → tmpfs, compté dans la mémoire du pod ; `sizeLimit` limite la taille du volume, mais l'usage entre aussi dans `memory.max` du conteneur. `emptyDir` par défaut écrit sur le disque du nœud, peut déclencher l'éviction disque (`ephemeral-storage`), pas la mémoire. Les volumes `secret` sont montés en tmpfs (mémoire) mais leur taille est limitée par le pod ; attention aux fuites et aux permissions.

**Sidecars et init containers** : chaque conteneur a son cgroup et sa limite ; les sidecars (proxy, log, metrics) consomment de la mémoire et comptent dans le pod, mais leur limite est distincte de celle du conteneur principal. Un sidecar en `BestEffort` peut être tué sans affecter le principal, mais peut aussi consommer la mémoire du nœud ; en pratique, donnez des requests/limits à tous les conteneurs. Les init containers s'exécutent séquentiellement ; leur pic compte dans le pod, mais une fois terminés leur mémoire est libérée.

**Limites du nœud et eviction** : le kubelet surveille la mémoire du nœud (`memory.available`, working set, etc.) et déclenche des évictions selon `evictionHard`, `evictionSoft`, `evictionPressureTransitionPeriod`, et la priorité des pods (QoS, `priorityClassName`, usage au-delà des requests). Les évictions tuent des pods (souvent BestEffort/Burstable en premier) pour préserver le nœud ; elles peuvent être précédées de `MemoryPressure` et de l'arrêt de nouveaux pods. Les réservations `kube-reserved`/`system-reserved` et `evictionHard` doivent être configurées selon la capacité et la charge ; les valeurs par défaut (par exemple `memory.available<100Mi`) ne conviennent pas à tous les nœuds.

## 7.2 Diagnostiquer un OOMKilled

**Méthode** :

1. **Confirmer l'OOM** : `kubectl describe pod` (reason `OOMKilled`, exit 137), événements, logs du kubelet (`journalctl -u kubelet`), `dmesg` du nœud. Vérifier que ce n'est pas un `SIGKILL` d'une probe, d'un delete ou d'un preemption.
2. **Identifier le niveau** : limite du conteneur, limite du pod, mémoire du nœud (éviction), ou OOM global. `kubectl get pod -o yaml` pour limits/requests/QoS ; comparer la somme des limites au nœud ; regarder `kubectl describe node` (`Allocated resources`, conditions `MemoryPressure`), métriques cAdvisor/Prometheus, `memory.events` du cgroup si accessible.
3. **Regarder la courbe** : `container_memory_working_set_bytes`, `container_memory_usage_bytes`, `container_memory_rss`, `container_memory_cache`, `container_memory_swap`, `container_spec_memory_limit_bytes` ; dériver sur la durée, corréler avec la charge et les déploiements. Le pic précède-t-il l'OOM ? Quelle est la part cache vs anon vs shmem ?
4. **Expliquer** : fuite mémoire, pic de trafic, traitement de gros fichier, `/dev/shm`, sidecar, init container, volume mémoire, limite trop basse, fragmentation/THP, page cache compté, ou nœud en pression.
5. **Corriger** : dimensionner la limite (avec marge), réduire le working set (streaming, pagination, libérer les buffers), corriger la fuite, séparer les charges, ajuster `/dev/shm`/`emptyDir`, protéger les charges critiques (`Guaranteed`, `priorityClass`), configurer l'éviction du nœud, alerter sur working set/PSI.

**Attention aux métriques** : `container_memory_usage_bytes` et `container_memory_working_set_bytes` diffèrent ; `kubectl top` peut ne pas refléter exactement la limite ; la limite du pod et la somme des limites des conteneurs ; les métriques peuvent être agrégées ou échantillonnées. Ne basez pas un dimensionnement sur un seul panneau Grafana sans comprendre la définition.

**Exemple de dimensionnement** : un service avec un working set anon de 300 Mo en régime, un pic à 450 Mo (rafale, cache), un page cache de 200 Mo, et un sidecar de 50 Mo. Limite conteneur principal : au moins 450 + marge (par exemple 600 Mo) pour absorber les rafales et le cache ; si le cache est vraiment nécessaire, l'inclure dans le budget. Sidecar : 100 Mo de limite. Pod : limite agrégée supérieure à la somme (le kubelet calcule), avec une marge. Requests : proches du besoin réel (300-400 Mo) pour la planification et la protection, sans sous-estimer. Tester avec un benchmark de rafale et vérifier `memory.events`/PSI.

## 7.3 Isolation multi-tenant et pièges

- **Nœuds partagés** : la somme des limites des pods peut dépasser la capacité du nœud (overcommit) ; c'est normal (requests pour la planification, limites pour le plafond), mais en cas de saturation les pods peuvent être évincés/OOM. Dimensionnez la capacité et les réservations système, surveillez l'usage réel et le PSI du nœud.
- **Sidecars et daemonsets** : les DaemonSets (CNI, logs, monitoring) consomment sur chaque nœud, souvent hors budget des pods applicatifs ; comptez-les dans la capacité et donnez-leur des limites.
- **Mémoire noyau et comptabilité** : une partie de la mémoire noyau (slab, sockets, conntrack, buffers réseau) n'est pas toujours attribuée aux pods ; le nœud peut manquer de mémoire sans qu'un pod n'atteigne sa limite. Surveillez la mémoire noyau et les réservations.
- **Shmem et IPC** : volumes `/dev/shm` partagés, `hostIPC`, `hostPID`, sockets Unix entre pods ; un pod qui lit `/dev/shm` d'un autre peut voir ses données ; isolez les namespaces et les volumes.
- **Huge pages** : les pods qui demandent des huge pages (`resources.limits.hugepages-2Mi`) consomment des pages réservées du nœud ; le pool doit être dimensionné et les pods planifiés sur les nœuds appropriés. Les fautes et la fragmentation peuvent différer de la VM.
- **`MemoryQoS`/cgroup v2** : selon la version de Kubernetes et les fonctionnalités activées, le kubelet peut configurer `memory.min`/`low` et `memory.high` pour les pods (par exemple `MemoryQoS` alpha/beta), et `memory.oom.group=1` pour les pods. Vérifiez la version, les feature gates et la configuration de votre cluster ; ne supposez pas que les requests protègent automatiquement.
- **Runtime et cgroup driver** : `systemd` est le driver recommandé ; un driver `cgroupfs` avec cgroups v2 peut fonctionner mais complique la délégation et la coexistence avec systemd. Vérifiez `kubelet --cgroup-driver` et `stat -fc %T /sys/fs/cgroup`.
- **Rootless/root** : un conteneur privilégié ou avec des capabilities peut modifier les cgroups de l'hôte, monter des systèmes de fichiers, lire la mémoire d'autres processus ; limitez les privilèges, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `seccomp`, `AppArmor`/SELinux, `capabilities.drop: ["ALL"]`. La sécurité mémoire n'est pas qu'une question de limites.

## 7.4 TP associé / exercice de dimensionnement

Le TP 6 (Module 8) propose un audit mémoire et un dimensionnement multi-tenant complet. Pour ce module, réalisez l'exercice suivant sur un cluster de test ou un nœud local (kind/minikube) :

1. Déployez un pod avec un conteneur qui alloue progressivement de la mémoire anonyme, une limite de 256 Mo, et un sidecar léger. Provoquez un dépassement et observez `OOMKilled`, les événements, les métriques et les logs du nœud.
2. Ajoutez un volume `emptyDir` `medium: Memory` et écrivez-y 100 Mo ; observez la mémoire du pod et la limite.
3. Passez le pod en `Guaranteed` (requests = limits) et comparez le comportement à la pression du nœud (avec précaution).
4. Rédigez un dimensionnement (requests, limits, sidecar, `/dev/shm`, marge) pour un service décrit : 250 Mo de working set anon en régime, pics à 400 Mo, 150 Mo de page cache utile, sidecar 60 Mo, un traitement batch qui lit un CSV de 2 Go en streaming.

**Critères de réussite** : vous savez distinguer OOM conteneur/pod/nœud, lire les métriques pertinentes, et justifier les valeurs avec des marges et des tests.

## 7.5 Vérifiez votre compréhension

1. Pourquoi un pod peut-il être tué par OOM alors que son conteneur n'a pas atteint sa limite ?
2. Quelles métriques regarder pour un `OOMKilled` et pourquoi `container_memory_usage_bytes` seul peut-il tromper ?
3. Pourquoi `/dev/shm` ou un `emptyDir` mémoire peuvent-ils provoquer un `OOMKilled` ?
4. Pourquoi les DaemonSets et la mémoire noyau compliquent-ils le dimensionnement d'un nœud ?
5. Pourquoi les requests ne protègent-elles pas toujours contre l'éviction ou l'OOM ?

**Éléments de réponse**

1. Parce que la limite du pod (agrégée), celle du nœud, l'OOM global ou l'éviction du kubelet peuvent survenir avant la limite de son conteneur ; le sidecar ou un autre conteneur du pod peut aussi consommer le budget.
2. `container_memory_working_set_bytes` (working set), `container_memory_usage_bytes`, `container_memory_rss`, `container_memory_cache`, les limites (`container_spec_memory_limit_bytes`), `container_memory_swap`, et les événements/dmesg. L'usage inclut le page cache récupérable, donc un usage proche de la limite peut être sain si le working set est bas, et inversement un working set sous-estimé peut cacher la pression.
3. Parce que les fichiers tmpfs/shmem sont stockés en RAM et comptés dans la mémoire du conteneur/pod ; écrire dans `/dev/shm` ou un volume `emptyDir` mémoire consomme le budget `memory.max` et peut déclencher le reclaim/l'OOM.
4. Parce que les DaemonSets s'exécutent sur chaque nœud et consomment de la mémoire hors des pods applicatifs ; la mémoire noyau (slab, sockets, conntrack, buffers) peut être importante et n'est pas entièrement attribuée aux pods ; il faut réserver (`kube-reserved`/`system-reserved`) et surveiller.
5. Parce que les requests servent à la planification et à certaines protections (`memory.min/low`) mais pas à plafonner l'usage ; en cas de pression du nœud, les pods Burstable/BestEffort peuvent être évincés, et les OOM de pod/nœud ou les dépassements de limites peuvent tuer des processus. Les requests ne sont pas des garanties absolues de mémoire physique.

> **À retenir**
> - **Requests = planification/protection, limits = plafond dur** ; le pod et le nœud ont aussi leurs limites.
> - **`OOMKilled` se diagnostique à trois niveaux** : conteneur, pod, nœud ; vérifiez les événements et les métriques.
> - **`/dev/shm`, `emptyDir` Memory, sidecars et init containers comptent** dans la mémoire.
> - **Le page cache et la mémoire noyau** ne se lisent pas dans le seul RSS ; dimensionnez avec le working set et les pics.

# Module 8 — Dimensionner, exploiter, sécuriser et auditer

> **Objectifs**
>
> - Construire un budget mémoire par service et par nœud : working set, pics, cache, noyau, marges.
> - Choisir les limites (`high`, `max`, `low/min`, `swap.max`), les alertes et les indicateurs (PSI, `events`, working set).
> - Organiser l'exploitation : changements, tests de pression, incidents, fuites, redémarrages.
> - Auditer la sécurité mémoire : secrets, core dumps, swap, KSM, privilèges, isolation, tmpfs.
> - Réaliser le TP 6 : audit mémoire complet et dimensionnement multi-tenant, avec rapport reproductible.

**Durée** : 4 h · **Prérequis** : Modules 1-7 · **TP associé** : TP 6.

## 8.1 Construire un budget mémoire

Un budget mémoire crédible part de mesures sous charge, pas d'une moyenne historique. Pour chaque service, établissez :

| Poste | Mesure / source | Marge |
|---|---|---|
| Anonyme privé (working set) | RSS/USS, `memory.stat` `anon`, courbe sur cycle complet (jour, semaine, mois) | Pic observé + marge (10-30 % selon variance) |
| Anonyme partagé / shmem | `shmem`, `/dev/shm`, volumes `emptyDir` Memory, IPC | Selon usage réel, borné par `size` et par la limite |
| Page cache utile | `file`, cache chaud, taux de réutilisation | Récupérable, mais à inclure si la performance en dépend |
| Page cache sale | `file_dirty`, `file_writeback` | Marge I/O ; limité par le writeback |
| Kernel attribué | `slab`, `sock`, `pagetables`, `kernel_stack` | Selon profil, souvent sous-estimé |
| Huge pages | `hugetlb`, THP | Prévoir la granularité (2 Mo/1 Go) |
| Pic de rafale | test de charge, benchmark, replay | Marge explicite |
| Pic de traitement | batch, import, indexation, sauvegarde | Fenêtre dédiée ou limite adaptée |
| Fragmentation / compaction | `compact_stall`, échecs THP | Marge ou stratégie hugetlbfs |

**Règles** :

- Le **working set** (anon + cache actif + shmem + une partie du noyau) est la base du dimensionnement ; le page cache inactif est récupérable, mais son éviction peut coûter des performances.
- Une limite `memory.max` doit être **au-dessus du pic soutenu**, pas du pic théorique inconnu : prévoyez une marge pour les rafales, les fuites lentes et les variations de charge. Une limite trop basse provoque des OOM ; trop haute, elle laisse un service envahir le nœud et déclencher l'éviction des autres.
- `memory.high` peut être placé à un niveau qui déclenche le reclaim/throttling avant `max` (par exemple working set + marge, ou 80-90 % de `max`) ; il ne doit pas être si bas qu'il throttle le service en régime normal.
- **Requests** : proches du besoin réel (working set moyen/pic raisonnable) pour une planification correcte et une protection ; ne sous-estimez pas pour « faire tenir plus de pods », car le nœud peut se retrouver en pression.
- **Sum des limites vs capacité du nœud** : l'overcommit des limites est normal (les pics ne sont pas simultanés), mais surveillez l'usage réel, la pression (PSI) et les évictions. Réservez la mémoire système et les DaemonSets.
- **Tests** : scénarios de rafale, de fuite simulée, de fichier géant, de saturation de `/dev/shm`, de charge multi-tenant ; vérifiez les seuils, les alertes, le comportement de redémarrage et la récupération.

## 8.2 Alertes et supervision

Indicateurs à suivre par service et par nœud :

- **Mémoire** : `working_set`, `memory.current`/`memory.max` (ratio), `memory.peak`, `memory.stat` (anon/file/shmem/slab), `memory.events` (`high`/`max`/`oom`/`oom_kill`), `memory.pressure` (`some`/`full`).
- **Nœud** : `MemAvailable`, PSI global (`/proc/pressure/memory`), `Dirty`/`Writeback`, `SlabSUnreclaim`, `PageTables`, `numa_*`, `compact_stall`, `swap` (usage, I/O), évictions Kubernetes, `MemoryPressure`.
- **Applicatif** : latence p99/p99.9, erreurs, GC (pour les langages à GC), taille des files, âge des sessions, taux de cache, `OOMKilled`/redémarrages.
- **Stockage** : si le service utilise `emptyDir` disque, `/dev/shm`, volumes temporaires, swap/zram : capacité, inodes, latence.

**Seuils** : ne posez pas seulement une alerte sur « usage > 80 % » : un page cache élevé est sain ; une alerte sur PSI, sur la dérive du working set (croissance monotone), sur `memory.events` (oom/high) et sur le ratio working set/limite est plus pertinente. Prévoyez des seuils d'avertissement et critique, une fenêtre de lissage, et des alertes sur les redémarrages/OOM. Testez les alertes (fault injection) et documentez les runbooks.

**Métriques et comptabilité** : dans Prometheus/cAdvisor, vérifiez la définition de `container_memory_working_set_bytes`, `container_memory_usage_bytes`, `container_memory_cache`, `container_memory_rss`, `kube_pod_container_resource_limits`, etc. Un panneau peut être trompeur si la métrique inclut le cache ou si l'agrégation est mauvaise ; documentez la formule utilisée.

**Capacity planning** : suivez la tendance du working set par service (p95/p99 sur 7/30 jours), la croissance liée aux données (cache, index, sessions, fuites), la marge du nœud, le nombre de pods par nœud, les réservations, les évictions. Prévoyez la capacité avant que le ratio working set/limite ou la pression ne devienne critique ; n'attendez pas l'OOM.

## 8.3 Exploitation et sécurité mémoire

**Gestion des changements** : toute modification de limite, de configuration de noyau, de swap, de THP, de KSM ou de `/dev/shm` doit être testée, mesurée et réversible. Versionnez les manifestes et les paramètres (Ansible, Helm, GitOps), documentez les valeurs et les raisons.

**Incidents** : runbook pour OOM, pression mémoire, fuite, saturation `/dev/shm`, éviction de nœud ; collecter les métriques, événements kubelet, logs applicatifs, `dmesg`, `memory.events`, `memory.stat` avant de redémarrer ; identifier le niveau (conteneur/pod/nœud) ; corriger ou mitiguer (augmenter la limite temporairement si le nœud a de la marge, déplacer la charge, redémarrer proprement, ajuster `/dev/shm`) ; faire un post-mortem avec la cause racine et les actions de prévention.

**Fuites** : une croissance lente et monotone du working set, non expliquée par la charge, est suspecte. Outils : profils mémoire (heap profilers, `pprof`, `valgrind massif`, `heaptrack`, `jemalloc` profiling), suivi des allocations, `smaps_rollup` par période, comparaison après redémarrage. En conteneur, un redémarrage planifié peut être une mitigation temporaire, pas une solution ; identifiez la fuite (objets, caches non bornés, connexions, buffers, références, shmem).

**Sécurité** :

- **Secrets** : pas de secrets dans les logs, variables d'environnement visibles, images, manifestes en clair ; volumes secret, chiffrement, rotation, durée de vie courte ; `mlock`/`memfd_secret` si pertinent ; core dumps limités ; swap chiffré/désactivé.
- **Isolation** : namespaces, utilisateurs non root, `readOnlyRootFilesystem`, capabilities minimales, seccomp/AppArmor/SELinux, `allowPrivilegeEscalation: false` ; pas de `hostPath` vers `/dev/shm` ou `/proc` de l'hôte ; attention aux conteneurs privilégiés (ils peuvent lire la mémoire de l'hôte).
- **Cgroups** : ne donnez pas accès en écriture à `/sys/fs/cgroup` de l'hôte ; utilisez `cgroupns` privé ; vérifiez les délégations.
- **KSM / THP / zswap** : ce sont des mécanismes partagés ; évaluez les canaux auxiliaires et la confidentialité dans un environnement multi-tenant hostile ; isolez les charges sensibles sur des nœuds dédiés si nécessaire.
- **Kernel** : mises à jour de sécurité, `unprivileged_bpf_disabled`, `kptr_restrict`, `dmesg_restrict`, `perf_event_paranoid` ; un conteneur compromis ne doit pas pouvoir lire la mémoire d'autres locataires ni charger du code noyau.
- **Sauvegardes et rétention** : les volumes mémoire ne sont pas sauvegardés (ou seulement via snapshot applicatif) ; les données sensibles ne doivent pas se retrouver dans des core dumps ou des logs de crash.

## 8.4 TP 6 — Audit mémoire et dimensionnement multi-tenant

**Objectif** : produire un rapport d'audit reproductible d'un serveur ou d'un cluster de test, et un dimensionnement argumenté pour 2-3 services.

**Étape 1 — Inventaire**. Relevez : version du noyau et de Kubernetes/Docker/containerd, cgroup v2, swappiness, overcommit, THP (mode, defrag), KSM, zram/zswap, HugePages (total/libre/par nœud), `vm.dirty_*`, `vm.min_free_kbytes`, `vm.vfs_cache_pressure`, limites de nœud (`kube-reserved`, `system-reserved`, `evictionHard`), QoS des pods, DaemonSets, volumes mémoire, `/dev/shm`.

**Étape 2 — Mesure**. Sur une fenêtre représentative (par exemple 24 h ou un test de charge) :

- par service : working set (p50/p95/p99), pic, `memory.stat` (anon/file/shmem/slab), `memory.events`, `memory.pressure`, limites, OOM/redémarrages ;
- par nœud : `MemAvailable`, PSI, `Slab`, `SUnreclaim`, `PageTables`, `Dirty/Writeback`, swap, compaction, évictions ;
- applicatif : latence, erreurs, débit, GC, logs d'OOM.

**Étape 3 — Analyse**. Identifiez les services à risque (working set proche de la limite, croissance monotone, OOM, pression), les gaspillages (limites surdimensionnées sans usage, caches inutiles), les risques de sécurité (secrets, KSM, `/dev/shm` partagé, privilèges), les nœuds surchargés ou sous-utilisés.

**Étape 4 — Dimensionnement**. Pour chaque service, proposer `requests`, `limits` (et `high`/`low`/`min` si pertinent), `swap.max`, `/dev/shm` et volumes, avec justification chiffrée et marge. Pour un service type : working set 400 Mo en régime, pic 700 Mo en rafale, page cache utile 200 Mo, sidecar 80 Mo, traitement batch en streaming. Justifiez la limite du conteneur principal, la limite du pod, les requests, la marge de nœud.

**Étape 5 — Test et rapport**. Testez au moins un scénario de saturation (sur un environnement de test) : montée en charge jusqu'à l'OOM ou la pression, vérification des alertes, du comportement de redémarrage et des runbooks. Rédigez un rapport de 3 à 5 pages : résumé, inventaire, mesures, analyse, dimensionnement, risques, plan d'action priorisé, limites de l'audit.

**Critères de réussite** : le rapport permet à un tiers de reproduire les mesures et de comprendre chaque chiffre ; aucune limite n'est proposée sans justification ni marge ; les risques de sécurité et les pièges (cache, shmem, noyau, sidecars) sont traités.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Alertes « mémoire > 80 % » trop bruyantes | Page cache inclus, pas de distinction working set | Alerter sur working set, PSI, `events`, dérive |
| OOM malgré une limite augmentée | Fuite, pic au-delà, pod/nœud, sidecar | Analyser la courbe et le niveau, corriger la cause |
| Dimensionnement instable d'un jour à l'autre | Charge non représentative, cache froid/chaud | Mesurer sur plusieurs cycles, scénarios de rafale |
| Impossible de reproduire un OOM | Événement rare, dépendance à la charge, hétérogénéité des nœuds | Rejouer la charge, instrumenter, vérifier les nœuds concernés |
| Volume `emptyDir` plein | `sizeLimit` atteinte, disque du nœud | Augmenter ou déplacer vers un volume persistant, surveiller `ephemeral-storage` |
| Secrets présents dans les logs/core | Mauvaise configuration | Désactiver les core dumps, filtrer les logs, rotation, audit |

## 8.5 Vérifiez votre compréhension

1. Pourquoi une limite `memory.max` égale au pic mesuré est-elle risquée ?
2. Pourquoi le working set est-il un meilleur indicateur que `memory.current` pour un SLO ?
3. Pourquoi les requests ne doivent-elles pas être sous-estimées pour « caser plus de pods » ?
4. Pourquoi un audit mémoire doit-il inclure la sécurité ?
5. Quels tests de pression faut-il prévoir avant de mettre un service en production ?

**Éléments de réponse**

1. Parce que les pics futurs varient (rafales, cache, fuites, traitements batch) ; sans marge, le premier dépassement déclenche reclaim/OOM, et la limite ne laisse aucun espace pour la variabilité.
2. Parce que `memory.current` inclut le page cache récupérable, qui peut être élevé sans impact sur la performance ; le working set mesure la mémoire réellement engagée pour le fonctionnement du service.
3. Parce que les requests servent à la planification et à la protection ; les sous-estimer conduit à surcharger les nœuds, à déclencher de la pression, des évictions et des OOM, même si les limites semblent tenir sur le papier.
4. Parce que la mémoire contient des secrets, des données d'autres locataires et des mécanismes partagés (KSM, shmem, cgroups, swap, core dumps) ; un audit qui ignore la sécurité peut recommander des réglages qui exposent des données ou augmentent la surface d'attaque.
5. Une montée progressive jusqu'à la saturation/OOM dans un cgroup, des rafales, un traitement de gros fichier en streaming, une saturation de `/dev/shm`/volumes mémoire, une pression multi-tenant sur le nœud, et la vérification des alertes, du redémarrage et de la récupération.

> **À retenir**
> - **Dimensionner avec le working set et les pics, pas avec une moyenne** ; garder des marges et tester la rafale.
> - **Alerter sur PSI, `events`, working set et tendance**, pas sur le seul pourcentage d'occupation.
> - **L'audit mémoire inclut la sécurité** : secrets, cgroups, KSM, swap, core dumps, privilèges, /dev/shm.
> - **Un rapport reproductible** vaut plus qu'une capture d'écran : commandes, périodes, définitions, limites.

# Examen final — Mémoire Linux & cgroups en pratique

**Durée conseillée** : 1 h 30 · Parties 1 sans documents, parties 2 et 3 avec documents et accès à une machine de test si possible. Corrigés en **annexe E**. **Barème indicatif** : partie 1 : 30 pts ; partie 2 : 30 pts ; partie 3 : 40 pts. Seuil suggéré : 70/100.

## Partie 1 — Questions de compréhension (30 points)

Répondez en 3 à 6 lignes, en justifiant.

1. **(3 pts)** Pourquoi la somme des RSS de tous les processus d'un serveur peut-elle dépasser la mémoire physique ? Quels indicateurs donnent une vue plus juste ?
2. **(3 pts)** Distinguez anon privé, anon partagé (shmem), page cache fichier et slab noyau : pour chacun, dites où il est compté et s'il est récupérable.
3. **(3 pts)** Pourquoi `free` peut-il afficher une mémoire « utilisée » élevée alors que `MemAvailable` est confortable ? Quel comportement de l'application peut rendre cette apparence trompeuse ?
4. **(3 pts)** Expliquez le rôle de `memory.high` et de `memory.max`. Pourquoi `high` peut-il dégrader la latence sans provoquer d'OOM ?
5. **(3 pts)** Pourquoi un cgroup avec `memory.max` peut-il tuer un processus alors qu'il reste du page cache ? Quelles pages sont récupérables et lesquelles ne le sont pas ?
6. **(3 pts)** Expliquez la règle « no internal processes » et pourquoi elle existe.
7. **(3 pts)** Pourquoi un fichier `/dev/shm` peut-il finir sur le disque de swap, et qu'est-ce que cela implique pour un secret ?
8. **(3 pts)** Pourquoi `memory.current` d'un conteneur peut-il augmenter après une simple lecture de fichiers, sans allocation anonyme ?
9. **(3 pts)** Pourquoi les requests Kubernetes ne protègent-elles pas toujours de l'éviction ou de l'OOM ?
10. **(3 pts)** Pourquoi la fragmentation physique peut-elle empêcher l'allocation d'une huge page alors que `MemAvailable` est élevé ?

## Partie 2 — Analyse et calcul (30 points)

### Exercice 2.1 — Lecture de compteurs (12 points)

Un conteneur a `memory.max=512M`, `memory.swap.max=0`. `memory.current=510M`. `memory.stat` (extrait, en octets) : `anon=260M`, `file=220M`, `file_dirty=40M`, `file_writeback=20M`, `shmem=30M`, `slab=12M`, `kernel_stack=2M`, `pagetables=4M`, `unevictable=8M`. `memory.events` : `high=0`, `max=120`, `oom=0`, `oom_kill=0`. Le service traite des fichiers volumineux et alloue des buffers en mémoire.

1. **(4 pts)** Commentez la valeur de `memory.current` et la composition de la mémoire. Le conteneur est-il en danger immédiat ? Que signifie `max=120` ?
2. **(4 pts)** Quelles pages le noyau peut-il récupérer en priorité ? Quelles pages la récupération peut-elle bloquer ou ne pas libérer ? Que se passe-t-il si le service lit en continu des fichiers tout en allouant de l'anonyme ?
3. **(4 pts)** Proposez deux actions pour réduire le risque d'OOM sans changer la limite, et une action de dimensionnement si la charge doit augmenter.

### Exercice 2.2 — Hiérarchie de cgroups (10 points)

Un nœud Kubernetes a un pod `P` avec deux conteneurs `A` (limite 300M) et `B` (limite 200M), un cgroup de pod `P` avec une limite calculée de 500M, et des parents (Burstable/QoS) avec des limites. `A` utilise 280M d'anonyme non swappable ; `B` utilise 60M. Soudain, `A` et `B` sont tués, avec `oom_kill` dans `memory.events` du pod.

1. **(4 pts)** Quelles hypothèses de niveau expliquent la mort des deux conteneurs ? Comment vérifier ?
2. **(3 pts)** Si `memory.oom.group=1` est activé sur le pod, quel est le comportement attendu ? Et sans cette option ?
3. **(3 pts)** Comment le dimensionnement des requests/limits et `memory.min/low` pourrait-il éviter que `B` soit tué à cause de `A` ?

### Exercice 2.3 — PSI et alertes (8 points)

Deux services sur un même nœud : `S1` a un working set de 2 Go, une limite de 2,2 Go, un page cache de 3 Go ; `S2` a un working set de 1 Go, une limite de 1,1 Go, un page cache de 0,5 Go. Le nœud affiche `MemAvailable` à 5 %, `memory.pressure` global `some=40`, `full=10`. `S1` et `S2` ont `memory.pressure` `full=0` (cgroup).

1. **(4 pts)** Interprétez ces chiffres : où est la pression ? Pourquoi les cgroups peuvent-ils afficher `full=0` ?
2. **(4 pts)** Quelles alertes et quelles actions recommandez-vous ? Pourquoi une alerte `usage > 80 %` serait-elle insuffisante ici ?

## Partie 3 — Études de cas (40 points)

### Cas 1 — Le conteneur tué chaque nuit (20 points)

Un service de traitement par lots lit chaque nuit des fichiers CSV de 5 Go, construit un index en mémoire (working set 600 Mo en fin de traitement, jusqu'à 1,8 Go les jours de forte volumétrie) et écrit des résultats. Il tourne dans un pod avec une limite conteneur de 1,5 Go, aucune request, un sidecar de logs de 50 Mo, et un volume `emptyDir` mémoire de 256 Mo. Le pod est en QoS Burstable. Chaque nuit, autour de 3 h, le conteneur est `OOMKilled` avec le code 137 ; le sidecar survit parfois. Le nœud héberge d'autres pods et affiche de la pression mémoire.

**Questions** :

1. **(5 pts)** Identifiez au moins quatre causes plausibles et distinguez ce qui relève de la limite, du pod, du nœud et du code.
2. **(6 pts)** Proposez un plan de diagnostic avec les métriques, commandes et événements à collecter, sans perturber la production.
3. **(5 pts)** Proposez des correctifs à court terme (sans refonte) et une refonte ciblée pour le traitement (index, streaming, batch).
4. **(4 pts)** Comment vérifier après correction que le problème est réglé, et quels tests de non-régression mettre en place ?

### Cas 2 — « La mémoire n'est pas utilisée mais le service s'arrête » (20 points)

Un service Python en conteneur a une limite de 1 Go et un working set RSS de 700 Mo. Le page cache du conteneur est à 250 Mo (fichiers de configuration et de données lus régulièrement). Le service est lent à répondre, parfois tué, alors que `kubectl top pod` affiche environ 700-800 Mo. Le nœud a un `MemoryPressure` intermittent, plusieurs pods et un DaemonSet de logs. `memory.events` du conteneur montre `high=...`, `max=...`, `oom_kill=2`. Le service utilise un cache applicatif en mémoire non borné et un `multiprocessing` avec plusieurs workers.

**Questions** :

1. **(5 pts)** Expliquez pourquoi le service peut être tué alors que la mémoire « ne semble pas pleine ». Identifiez les niveaux possibles.
2. **(5 pts)** Quel est l'effet du page cache et du cache applicatif non borné ? Comment les distinguer dans les compteurs ?
3. **(5 pts)** Proposez une stratégie de dimensionnement et de limitation (requests, limits, cache, workers, `memory.high`, alertes).
4. **(5 pts)** Quelles vérifications de sécurité mémoire feriez-vous dans ce conteneur (secrets, core dumps, KSM, tmpfs, privilèges) ?

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Diagnostic | Confond les niveaux, pas de compteurs | Distingue conteneur/pod/nœud, lit `memory.stat` | Relie compteurs, courbes, PSI et comportement applicatif |
| Mesure | Aucune commande ou métrique | Commandes pertinentes | Protocole, définition des métriques, vérification des biais |
| Dimensionnement | Valeur arbitraire | Valeurs justifiées avec marge | Scénarios de rafale, tests, rollback, alertes |
| Sécurité | Ignorée | Mentionnée | Risques concrets (secret, shmem, KSM, privilèges) et parades |
| Communication | Confus | Structuré | Priorisé, actionnable, reproductible |

> **Consigne** : toute réponse qui propose de supprimer le swap ou les limites sans mesure, ou qui considère que « supprimer le cache » règle la pression, ne peut pas obtenir la note maximale.

# Annexe A — Glossaire

| Terme | Définition |
|---|---|
| **Anon** | Mémoire anonyme (sans fichier de support) : tas, pile, BSS, `mmap` anonyme. Privée ou partagée. |
| **AnonHugePages** | Pages anonymes transparentes géantes (THP) résidentes. |
| **Buffers** | Cache de métadonnées de blocs (relativement faible sur les systèmes modernes). |
| **Cached / Page cache** | Pages de fichiers en mémoire, accélérant les lectures ; récupérables sous pression (sauf si sales ou verrouillées). |
| **cgroup v2** | Hiérarchie unique de contrôle des ressources (CPU, mémoire, I/O, PIDs, etc.) sur `/sys/fs/cgroup`. |
| **`cgroup.controllers`** | Contrôleurs disponibles pour un cgroup (hérités du parent). |
| **`cgroup.subtree_control`** | Contrôleurs que ce cgroup active pour ses enfants. |
| **`cgroup.kill`** | Écriture de `1` pour tuer tous les processus du cgroup et de ses descendants. |
| **Compaction** | Déplacement de pages pour obtenir des blocs physiquement contigus (huge pages) ; coûteux. |
| **Cow (copy-on-write)** | Partage d'une page après `fork` jusqu'à la première écriture, qui déclenche une copie. |
| **Dirty / Writeback** | Pages modifiées en attente d'écriture / en cours d'écriture vers le stockage. |
| **Dentry / inode cache** | Caches de métadonnées de fichiers (slab récupérable). |
| **`drop_caches`** | Interface de test pour libérer les caches ; à éviter en production. |
| **`emptyDir` (Memory)** | Volume Kubernetes `tmpfs` compté dans la mémoire du pod. |
| **Eviction (kubelet)** | Expulsion de pods par le kubelet quand le nœud manque de mémoire ou de stockage. |
| **first-touch** | Allocation physique d'une page au premier accès ; détermine le placement NUMA. |
| **Fragmentation externe/interne** | Blocs libres trop petits pour une demande / espace perdu dans un bloc alloué. |
| **Fragmentation physique** | Absence de plages physiques contiguës d'un ordre donné malgré de la mémoire libre. |
| **Huge page / THP / hugetlbfs** | Page de 2 Mo ou 1 Go ; THP est transparent, hugetlbfs utilise un pool réservé explicite. |
| **`khugepaged`** | Thread noyau qui replie des pages en huge pages THP. |
| **KSM** | Fusion de pages identiques (déduplication) ; risque de canaux auxiliaires. |
| **LRU (active/inactive)** | Listes de gestion du reclaim pour l'anonyme et le fichier. |
| **`memory.current`** | Consommation actuelle du cgroup (anon, file, shmem, slab/sockets comptabilisés, etc.). |
| **`memory.max`** | Limite dure : reclaim puis OOM du cgroup en cas de dépassement irrécupérable. |
| **`memory.high`** | Seuil de throttling/reclaim agressif ; pas d'OOM direct. |
| **`memory.low` / `min`** | Protections best-effort / dure contre le reclaim des ancêtres. |
| **`memory.events`** | Compteurs d'événements (`low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill`). |
| **`memory.stat`** | Détail de la composition mémoire du cgroup. |
| **`memory.peak`** | Pic de consommation depuis la création du cgroup. |
| **`memory.reclaim`** | Demande de reclaim proactif (noyau 6.1+). |
| **`memory.oom.group`** | Si `1`, tout le cgroup est tué lors d'un OOM cgroup. |
| **`memory.pressure`** | Pression PSI du cgroup. |
| **`memfd_create`** | Fichier anonyme en mémoire (shmem) avec fd, scellable (`F_SEAL_*`). |
| **`memfd_secret`** | Mémoire retirée du direct map du noyau, non swappable, pour secrets ; support/limites variables. |
| **`mlock`** | Verrouillage de pages en RAM (empêche swap/expulsion) ; ne protège pas de l'OOM. |
| **`mmap`** | Mappage d'un fichier ou d'une zone anonyme dans l'espace virtuel. |
| **`madvise`** | Conseils au noyau sur une plage (`DONTNEED`, `FREE`, `PAGEOUT`, `HUGEPAGE`, ...). |
| **No internal processes** | Un cgroup qui distribue des contrôleurs à ses enfants ne peut pas contenir de processus. |
| **OOM killer** | Mécanisme noyau qui tue un processus (ou un groupe) quand la mémoire ne peut être récupérée. |
| **OOMKilled** | Statut Kubernetes/Docker d'un conteneur tué par l'OOM killer (souvent code 137). |
| **Overcommit** | Politique d'acceptation des réservations virtuelles au-delà de la mémoire physique (`vm.overcommit_memory`). |
| **Page fault** | Exception lors d'un accès à une page non mappée/non résidente ; mineur ou majeur. |
| **PSS / USS / RSS** | Proportional Set Size / Unique Set Size / Resident Set Size ; mesures de mémoire d'un processus. |
| **PSI** | Pressure Stall Information : temps perdu à cause de la pression mémoire/CPU/I/O ; `some` et `full`. |
| **Reclaim** | Récupération de pages sous pression (page cache propre, anonyme via swap, etc.). |
| **`memory.reclaim`** | Reclaim proactif demandé par l'utilisateur. |
| **Requests / Limits (K8s)** | Mémoire demandée pour la planification/protection / plafond dur du conteneur. |
| **QoS (K8s)** | Guaranteed, Burstable, BestEffort ; influence la protection et l'éviction. |
| **Shmem / tmpfs** | Mémoire anonyme partagée sans fichier disque, éligible au swap, comptée dans le cgroup créateur. |
| **Slab** | Cache d'objets noyau ; `SReclaimable`/`SUnreclaim`. |
| **Swap / zswap / zram** | Espace d'échange disque / cache compressé en RAM devant le swap / bloc compressé en RAM. |
| **Swappiness** | Tendance relative du noyau à swapper l'anonyme plutôt qu'à évincer le page cache. |
| **Working set (K8s)** | Mémoire de travail estimée (usage moins page cache inactif), utilisée pour les métriques et l'éviction. |

# Annexe B — Checklists et modèles

## B.1 Audit mémoire d'un hôte

- [ ] `uname -a`, version noyau, distribution, `stat -fc %T /sys/fs/cgroup` (cgroup2fs ?).
- [ ] `free -h`, `MemTotal`, `MemAvailable`, `SwapTotal`/`SwapFree`, `Committed_AS`/`CommitLimit`.
- [ ] `vm.overcommit_memory`, `swappiness`, `dirty_ratio`, `dirty_background_ratio`, `dirty_bytes`, `min_free_kbytes`, `vfs_cache_pressure`, `numa_balancing`.
- [ ] THP (`enabled`, `defrag`, `khugepaged`), HugePages (total/libre/par nœud), `AnonHugePages`, `ShmemHugePages`.
- [ ] KSM (`run`, `pages_shared`, `pages_sharing`), zswap/zram, swap actif et chiffré ?
- [ ] `Slab`, `SUnreclaim`, `PageTables`, `KernelStack`, `VmallocUsed`, `kmalloc`/caches suspects (`slabtop`).
- [ ] Topologie NUMA, `numastat -m`, équilibre mémoire entre nœuds.
- [ ] Pression : `/proc/pressure/memory`, `some`/`full` ; `dmesg` pour OOM/erreurs ; `vmstat` (`allocstall`, `compact_*`, `pgscan/pgsteal`).
- [ ] Services : `systemd-cgtop`, cgroups des services, `MemoryMax`/`MemoryHigh`/`SwapMax`, slices, DaemonSets.

## B.2 Audit d'un workload conteneurisé

- [ ] Requests/limits de tous les conteneurs, QoS, limites du pod, priorités, `oom.group`.
- [ ] Working set (p50/p95/p99/pic), `memory.current`, `memory.stat` (`anon`, `file`, `shmem`, `slab`, `unevictable`), `memory.events`, `memory.pressure`.
- [ ] Croissance sur plusieurs jours (fuite ?), corrélation avec la charge et les déploiements.
- [ ] `/dev/shm` (taille, usage, volume), `emptyDir` Memory, volumes `secret`, sidecars, init containers.
- [ ] Page cache sale, I/O, latence ; `OOMKilled`/redémarrages ; logs.
- [ ] Sécurité : root/non-root, privilèges, `hostPath`/`hostPID`/`hostIPC`, secrets en clair, capabilities, seccomp/AppArmor/SELinux, core dumps, KSM, tmpfs.
- [ ] Huge pages demandées, `hugepages-2Mi` limités, planification sur nœuds compatibles.

## B.3 Checklist de dimensionnement

- [ ] Mesurer le working set sur un cycle complet, sous charge nominale et en rafale.
- [ ] Identifier la composition (anon, shmem, cache utile, noyau) et les pics (batch, import, sauvegarde).
- [ ] Choisir requests (planification/protection) et limits (plafond + marge), `memory.high` (lissage) éventuel, `swap.max`.
- [ ] Vérifier la somme des limites et des requests par rapport au nœud et aux DaemonSets ; réserver la mémoire système.
- [ ] Tester : rafale, saturation, fuite simulée, saturation `/dev/shm`, pression multi-tenant, éviction/OOM.
- [ ] Définir les alertes : working set/limite, PSI, `events`, tendance, OOM/redémarrages, mémoire noyau, évictions.
- [ ] Documenter le rollback et la procédure d'incident.

## B.4 Modèle de rapport d'incident OOM

```text
Titre / date / service / cluster / nœud / version :

Symptôme
- Statut, code de sortie, heure, redémarrages, impact

Contexte
- Manifeste (requests/limits/QoS), deployment récent, charge, volumes, sidecars

Collecte
- kubectl describe pod, événements, logs kubelet, dmesg
- Métriques : working set, usage, cache, rss, limite, swap, sur la fenêtre
- memory.stat / memory.events / memory.pressure du cgroup (si accessible)
- État du nœud : MemAvailable, PSI, évictions, DaemonSets

Analyse
- Niveau : conteneur / pod / nœud / éviction / SIGKILL externe
- Cause probable et preuves
- Limites de l'analyse

Actions
- Correctif immédiat, correctif durable, prévention (alerte, test, dimensionnement)
- Validation et suivi
```

## B.5 Modèle de dimensionnement multi-tenant

| Service | Anon régime | Pic anon | Shmem/tmpfs | Cache utile | Sidecar | Request | Limit | High | Swap.max | Marge / justification |
|---|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | | |
| | | | | | | | | | | |

Règles : le total des limites n'est pas une garantie de capacité simultanée ; les requests servent la planification et la protection ; testez les scénarios de rafale et de pression avant de généraliser.

# Annexe C — Bibliographie et sources primaires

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

# Annexe D — Formulaire et aide-mémoire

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

# Annexe E — Corrigés des TP et de l'examen

> Les valeurs dépendent du noyau, de la distribution et de la machine. Les corrigés donnent la démarche et les raisonnements attendus.

## E.1 TP 1 — Attribuer la mémoire d'un processus

- Le tableau anonyme privé (256 Mo) doit apparaître en `RssAnon`/`Anonymous` (RSS, PSS ≈ RSS si non partagé, USS ≈ RSS) et dans `smaps_rollup` ; avant le toucher, `VmRSS` reste bas (allocation virtuelle).
- Le fichier mappé (`MAP_SHARED`) apparaît dans `RssFile`/`Shared_Clean` (ou `Shared_Dirty` si modifié) et dans le page cache ; il n'est pas dans USS. Le RSS le compte dans le processus, mais PSS le divise si d'autres le mappent.
- Le segment `shm_open` apparaît en `RssShmem`/`Shmem` (et `ShmemPmdMapped`/`ShmemHugePages` éventuellement) ; il est compté dans le cgroup créateur. Deux processus qui le mappent : somme des RSS = 2 × segment, somme des PSS ≈ segment, USS de chaque processus ≈ 0 pour ce segment.
- Les défauts de page : `VmRSS` ne bouge pas avant le toucher ; `minflt` augmente au toucher (allocation zéro + PTE) ; `majflt` apparaît si le fichier doit être lu. `perf stat -e page-faults,minor-faults,major-faults` le confirme.
- `MADV_HUGEPAGE` : `AnonHugePages` augmente si THP est en `always`/`madvise` et si l'allocation réussit ; les défauts mineurs diminuent souvent (une page 2 Mo au lieu de 512 pages de 4 Ko), mais cela dépend de la compaction.

**Pièges** : RSS lu avant que les pages soient touchées ; `smaps_rollup` ne montre pas tout ; le double comptage du shmem entre processus ; le compilateur qui supprime les écritures.

## E.2 TP 2 — `mmap`, page cache et reclaim

**Lecture** : `mmap` sans `MAP_POPULATE` génère des défauts de page mineurs au parcours ; avec `MAP_POPULATE`, les pages sont préchargées au mapping (coût déplacé au début). `read` copie dans le buffer utilisateur et peut déclencher readahead ; les défauts de page sont moins visibles mais la copie coûte. Pour un accès séquentiel unique, les deux peuvent être proches ; pour un accès aléatoire répété sur des pages chaudes, `mmap` évite les copies. `MADV_RANDOM` désactive/limite le readahead et peut améliorer ou dégrader selon le motif.

**Écriture** : `write` copie dans le page cache et marque les pages sales ; `Dirty` augmente jusqu'à ce que le writeback (ou `fsync`) les écrive. `mmap` `MAP_SHARED` + écriture salit les pages de la même façon ; `msync(MS_SYNC)` force l'écriture. `MAP_PRIVATE` ne propage pas au fichier.

**Sous pression** : dans un cgroup avec `memory.max`, le page cache compté est récupéré en premier s'il est propre ; les pages sales peuvent bloquer le reclaim (writeback). Si le cgroup est rempli d'anonyme non swappable (`swap.max=0`), le cache ne suffit pas et l'OOM approche. `posix_fadvise(DONTNEED)` ou `madvise(DONTNEED)` peut réduire la résidence du fichier et le compteur `file` ; `MADV_FREE` marque l'anonyme libérable paresseusement ; `MADV_PAGEOUT` nécessite du swap et est coûteux.

**Pièges** : `drop_caches` global non représentatif ; mesurer le fichier encore en page cache chaud après le premier passage ; confondre `DONTNEED` sur anon (contenu perdu) et sur fichier (cache) ; oublier que tmpfs/shmem est swappable.

## E.3 TP 3 — Fragmentation, THP, hugetlbfs

**Fragmentation** : après allocation de nombreux blocs de 4 Ko puis libération d'un sur deux, `/proc/buddyinfo` montre peu de blocs d'ordre élevé (9 pour 2 Mo) alors que la mémoire libre totale reste importante. Tenter une allocation contiguë de 2 Mo peut déclencher une compaction (`compact_stall` augmente) ou échouer (`compact_fail`), ou réussir après migration. Le temps d'allocation est plus élevé. Les allocateurs utilisateur (malloc) peuvent réutiliser des blocs libérés sans rendre au noyau, ce qui masque la fragmentation physique ; tester avec des `mmap`/huge pages est plus direct.

**THP** : sans `MADV_HUGEPAGE` ou avec `enabled=never`, `AnonHugePages` peut rester bas. Avec `madvise` + `MADV_HUGEPAGE` (ou `always`), une allocation alignée et pré-touchée peut obtenir des pages 2 Mo ; `thp_fault_alloc` augmente. `MADV_COLLAPSE` force le repliement synchrone (coût). `MADV_NOHUGEPAGE` l'évite. Un échec de compaction laisse des pages 4 Ko ; le résultat dépend de la fragmentation et de la pression. Sous cgroup avec `memory.max`, la compaction peut être limitée par la limite et échouer, ou provoquer des pics.

**Hugetlbfs** : si `nr_hugepages=0` ou pool insuffisant, `mmap(MAP_HUGETLB)` échoue (`ENOMEM`). Après réservation par nœud, le mapping réussi montre `HugetlbPages` dans `smaps_rollup`, `HugePages_Free` diminue, et `numastat -m` montre la répartition. Une page hugetlb sur le nœud distant reste distante.

**Pièges** : `nr_hugepages` global ne se répartit pas toujours également ; réservation à chaud peut échouer si la mémoire est fragmentée ; un cgroup sans autorisation hugetlb peut ne pas pouvoir consommer le pool ; `mlockall` peut échouer sur `RLIMIT_MEMLOCK`.

## E.4 TP 4 — cgroups v2

**Création** : `stat -fc %T /sys/fs/cgroup` doit afficher `cgroup2fs`. Activer `+memory` dans `cgroup.subtree_control` du parent pour rendre le contrôleur disponible aux enfants. Un cgroup qui distribue des contrôleurs ne peut pas avoir de processus (règle no internal processes) : déplacer les processus dans un enfant ou retirer le contrôleur. `systemd-run --scope -p MemoryMax=...` crée un scope avec les limites et un cgroup propre ; `systemctl show -p ControlGroup` donne le chemin ; `systemd-cgls` le montre.

**Délégation** : `Delegate=yes` dans l'unité (ou `chown` du répertoire et des fichiers de contrôle) permet à l'utilisateur du service de créer des sous-cgroupes et d'écrire `cgroup.subtree_control` ; les contrôleurs disponibles dépendent de ce que le parent a activé. Un processus non privilégié ne peut pas écrire dans les cgroups de l'hôte hors de son sous-arbre délégué.

**Pièges** : cgroup v1/hybride ; chemin réel différent de celui attendu ; processus restants empêchant `rmdir` ; `cgroup.kill` brutal ; `memory.max` sur le parent qui s'applique aussi aux enfants ; ne pas oublier `memory.swap.max`.

## E.5 TP 5 — Pression et OOM

**Chronologie attendue** : `memory.current` augmente jusqu'à `memory.max` ; le reclaim tente de récupérer du cache ; s'il n'y a que de l'anonyme non swappable (`swap.max=0`), `memory.events` `max` augmente, puis `oom`/`oom_kill` (et `oom_group_kill` si `oom.group=1`). Le processus est tué (`SIGKILL`, code 137). `memory.peak` reste au pic. `memory.pressure` `some`/`full` augmentent pendant la pression.

Avec `memory.high` plus bas que `max`, les allocations sont ralenties/reclaim agressif avant d'atteindre `max` ; `memory.events high` s'incrémente ; le programme ralentit fortement, mais aucun OOM direct n'est provoqué. Si la pression persiste et que `max` est fixé, l'OOM peut quand même survenir ; sans `max`, le cgroup peut consommer jusqu'à ce que le parent/nœud réagisse.

Avec du page cache, `memory.stat` `file` monte et le reclaim peut l'évincer sans OOM ; les pages sales peuvent bloquer. Avec `memory.min/low` sur un cgroup protégé, le reclaim des parents épargne ce cgroup ; le cgroup agresseur non protégé est récupéré en premier. `memory.reclaim` réduit `file` (ou l'anonyme swappable) de manière proactive ; demander plus que le récupérable ne peut pas créer de mémoire.

**Dimensionnement du service exemple** : working set 120 Mo, pic 180 Mo, fichiers 200 Mo de cache : `memory.max` au moins 180 Mo + marge (par exemple 256-300 Mo) pour absorber le pic et le cache actif ; `memory.high` vers 200-240 Mo pour lisser ; `swap.max=0` si la latence ne tolère pas le swap ; `oom.group=1` pour le pod ; surveiller `file_dirty`/`file_writeback` et PSI.

## E.6 TP 6 — Audit et dimensionnement

Un bon rapport contient l'inventaire (noyau, cgroup v2, swap, overcommit, THP, KSM, huge pages, dirty ratios, réservations Kubernetes), les mesures par service et par nœud sur une fenêtre représentative, l'analyse des risques, un dimensionnement justifié (requests, limits, high, swap.max, tmpfs/emptyDir) et un scénario de saturation testé. Points de correction : confondre working set et usage total ; ignorer le cache sale ou les sidecars ; proposer une limite égale au pic sans marge ; ne pas vérifier les limites du nœud et les DaemonSets ; oublier la sécurité (secrets, core dumps, KSM, tmpfs, privilèges).

---

## E.7 Corrigé de l'examen — Partie 1

1. **Somme des RSS > mémoire physique** : les pages partagées (page cache mappé, shmem, bibliothèques) sont comptées dans le RSS de chaque processus ; le RSS inclut aussi des pages récupérables. Indicateurs : PSS, USS, `memory.current`/`memory.stat` par cgroup, `MemAvailable`, page cache réellement utilisé, cartographie `smaps`.
2. **Types** : anon privé → compté dans le cgroup du processus, récupérable via swap (sinon OOM) ; shmem → compté dans le cgroup créateur, récupérable via swap, visible dans RSS des mappeurs ; page cache fichier → compté dans le cgroup qui a chargé la page (règles de réattribution), récupérable s'il est propre, writeback s'il est sale ; slab noyau → partiellement récupérable (`SReclaimable`), le reste (`SUnreclaim`) non attribué directement aux processus, compté selon les cas dans le cgroup/kernel.
3. **`free`** : `used` inclut une partie du cache/shmem ; `MemAvailable` estime la mémoire récupérable sans swap. Une application qui lit beaucoup de fichiers peut avoir un cache élevé (sain), mais si elle dépend de ce cache pour ses performances, son éviction peut dégrader la latence ; un cache sale peut aussi bloquer le reclaim.
4. **`memory.high` vs `max`** : `high` déclenche throttling et reclaim agressif sans OOM direct ; les allocations sont ralenties, la latence augmente, les pages sont récupérées ; `max` est la limite dure qui mène à l'OOM si le reclaim échoue. Un `high` trop bas dégrade le service même sans tuer de processus.
5. **OOM avec page cache** : seules les pages récupérables peuvent être libérées : page cache propre, anonyme avec swap disponible, slab récupérable. Ne sont pas récupérables ou le sont difficilement : anonyme sans swap (`swap.max=0`), `mlock`, `unevictable`, shmem sans swap, pages sales en cours d'écriture, hugetlb, slab non récupérable, structures noyau. Si `memory.current` est dominé par ces pages, le reclaim échoue et l'OOM survient.
6. **No internal processes** : un cgroup qui active des contrôleurs dans `subtree_control` ne peut pas contenir de processus (hors root), car les ressources doivent être réparties entre ses enfants ; mettre des processus dans un tel cgroup rendrait la répartition ambiguë. Les processus vont dans les feuilles ou dans des cgroups sans contrôleurs distribués.
7. **`/dev/shm` et swap** : tmpfs utilise shmem, qui est éligible au swap comme l'anonyme ; si le swap est actif et autorisé dans le cgroup, des pages de `/dev/shm` peuvent être écrites sur le disque de swap. Pour un secret : risque de fuite sur disque ; utiliser swap chiffré, `mlock`/`memfd_secret`, limiter la durée de vie, éviter les core dumps.
8. **`memory.current` après lecture** : le page cache des fichiers lus est compté dans le cgroup (selon les règles de comptabilité) ; `memory.current` augmente sans allocation anonyme. Le reclaim peut le récupérer, mais il peut aussi causer de la pression et des latences.
9. **Requests** : elles servent à la planification et à certaines protections (`memory.min/low`), mais ne plafonnent pas l'usage ; les limites du nœud, l'éviction kubelet, les OOM de pod/nœud, les sidecars et la sursouscription peuvent tuer un pod même si ses requests sont respectées.
10. **Fragmentation** : `MemAvailable` compte les pages libres, pas leur contiguïté ; une huge page exige un bloc physiquement contigu (ordre 9 pour 2 Mo), que la fragmentation peut empêcher, déclenchant compaction ou échec malgré une mémoire libre abondante.

## E.8 Corrigé de l'examen — Partie 2

### Exercice 2.1

1. `memory.current` à 510M/512M est proche de la limite, mais la composition montre `file=220M` (dont `file_dirty=40M`, `file_writeback=20M`) et `anon=260M`, `shmem=30M`, `slab=12M`, `unevictable=8M`. Le cache propre est récupérable ; le cache sale nécessite un writeback et peut ralentir le reclaim. `max=120` signifie que le cgroup a atteint `memory.max` 120 fois et a dû récupérer/allouer sous pression, pas qu'il a tué un processus ; `oom=0` indique qu'aucun OOM n'a eu lieu pour l'instant. Ce n'est pas un danger immédiat si le reclaim du cache propre suffit, mais la marge est très faible et les pages sales peuvent bloquer.
2. Priorité : `file` propre (éviction immédiate) ; le `file` sale doit être écrit (writeback) avant libération ; `anon` est non swappable ici (`swap.max=0`) donc non récupérable ; `shmem=30M` non swappable non plus ; `slab` partiellement récupérable ; `unevictable=8M` non récupérable. Si le service lit en continu des fichiers (cache qui grossit) tout en allouant de l'anonyme, l'anonyme ne peut pas être récupéré et la limite est vite atteinte ; le page cache est évincé au profit de l'anonyme puis l'OOM survient quand l'anonyme dépasse la capacité restante.
3. Actions sans changer la limite : réduire le working set anonyme (pools, streaming, libérer les buffers, corriger une fuite), limiter/réduire le cache sale (écritures plus régulières, `fsync` groupé, ralentir le débit), éviter de lire des fichiers inutiles, `posix_fadvise(DONTNEED)` après usage, passer en streaming pour les gros fichiers. Dimensionnement : augmenter `memory.max` selon le pic de working set + marge ; si l'anonyme augmente vraiment, aucune limite ne suffira sans corriger la fuite/le besoin ; ajouter `swap.max` si la latence le tolère (pas pour un service critique), et surveiller `memory.events`/PSI.

### Exercice 2.2

1. Le cgroup pod `P` a une limite de 500M ; `A` (280M) + `B` (60M) = 340M, donc pas au niveau du pod immédiatement, sauf si d'autres conteneurs (sidecar) ou page cache/slab complètent. Hypothèses : `B` a dépassé sa propre limite (200M) et a été tué (mais `A` aussi est mort → OOM du pod ou du parent) ; le pod a atteint sa limite (cache/slab/anon) et `oom.group=1` a tué tout le pod ; un parent (QoS/slice) ou le nœud est en pression et tue les deux, ou le nœud évince le pod. Vérifier : `memory.events` du pod (oom/oom_group_kill), des conteneurs et des parents ; `kubectl describe pod`/événements, `kubectl describe node`, `dmesg`, logs kubelet, métriques working set/limites sur la fenêtre, limites réelles du pod (sum vs configuré).
2. Avec `oom.group=1` sur le pod, un OOM cgroup du pod tue tous les processus du pod (événement `oom_group_kill`), évitant un état incohérent ; sans, le noyau tue un ou plusieurs processus selon les scores (souvent le plus gros), et un sidecar ou un conteneur peut survivre. Si l'OOM vient d'un conteneur seul, `oom.group` du pod peut ne pas s'appliquer à ce niveau ; vérifiez la configuration effective.
3. Donner des requests réalistes à `A` et `B` (par exemple `A` 300M, `B` 80M) et des limites au-dessus des pics ; utiliser `memory.min/low` pour protéger la mémoire garantie de `B` contre le reclaim du parent (mais pas contre la limite propre de `B`) ; `memory.high` sur `A` pour le throttler avant la limite du pod ; `memory.oom.group=1` pour un redémarrage propre de tout le pod ; séparer les charges critiques dans des pods/nœuds dédiés ; vérifier la somme des limites du pod et la capacité du nœud.

### Exercice 2.3

1. `MemAvailable` bas et PSI global `some=40`, `full=10` indiquent une pression mémoire réelle au niveau du nœud. Les cgroups `S1`/`S2` peuvent afficher `full=0` si leur propre hiérarchie n'est pas directement throttlée (le reclaim global ou un autre cgroup/noyau subit la pression) ou si les métriques PSI par cgroup ne capturent pas le temps d'attente global ; les limites du nœud, DaemonSets, noyau, ou la pression vient d'autres cgroups/du swap. Vérifier `/proc/pressure/memory` du nœud, les PSI des cgroups, le swap, `Slab`, `PageTables`, les DaemonSets, et l'évolution temporelle.
2. Alertes : PSI global `some/full` sur le nœud, `MemAvailable` sous seuil avec tendance, swap et I/O, OOM/évictions, `MemoryPressure` Kubernetes, working set/limite des services, page cache sale, noyau non récupérable. Actions : identifier le consommateur (cgroups, DaemonSets, cache sale, noyau, fuite), réduire le cache sale/écritures, augmenter la capacité ou déplacer des charges, ajuster les limites/requests et protections, vérifier la fuite, ajouter de la marge ; une alerte `usage > 80 %` serait trop bruyante avec le page cache et ne dirait pas si le service souffre (PSI), tout en pouvant manquer une pression réelle à 70 % avec beaucoup de non-récupérable.

## E.9 Corrigé de l'examen — Partie 3

### Cas 1 — Conteneur tué chaque nuit

1. Causes : (a) **limite conteneur trop basse** : working set jusqu'à 1,8 Go > limite 1,5 Go les jours de forte volumétrie (cause principale) ; (b) **volume `emptyDir` mémoire 256 Mo** compté dans le pod/conteneur et consommant le budget ; (c) **sidecar 50 Mo** et traitements batch qui ajoutent de la mémoire non comptée dans le seul RSS du processus ; (d) **cache applicatif/index** qui n'est pas libéré ou qui grandit avec la volumétrie (fuite/besoin non borné) ; (e) **pression du nœud** : d'autres pods/évictions/OOM de nœud peuvent tuer le conteneur, mais un `OOMKilled` avec limite conteneur pointe d'abord la limite ; (f) **QoS Burstable sans request** : mauvaise planification/protection et éviction possible en pression ; (g) lecture de CSV en mémoire (chargement complet) au lieu de streaming ; (h) page cache compté / shmem / `/dev/shm` si utilisé.
2. Diagnostic : `kubectl describe pod` (raison, code, événements), `kubectl get pod -o yaml` (limites/QoS/volumes), logs du conteneur et du sidecar, `journalctl -u kubelet` autour de 3 h, `dmesg` du nœud, `kubectl describe node` (conditions, capacité, allocated), métriques cAdvisor/Prometheus sur la fenêtre (working set, usage, cache, rss, limite, swap, sidecar, pod), `memory.events`/`memory.stat` du cgroup si accessible. Corréler l'heure de l'OOM avec le début du batch, la volumétrie du jour, les déploiements. Ne pas relancer le batch en production pour reproduire ; utiliser un environnement de test avec la même volumétrie.
3. Court terme : augmenter la limite/les requests au-dessus du pic observé (par exemple 1,8-2,2 Go pour le conteneur + marge, pod en conséquence), passer en Guaranteed ou au moins donner des requests réalistes, supprimer/réduire le `emptyDir` mémoire s'il n'est pas nécessaire, donner une limite au sidecar, limiter la mémoire de l'index/cache, traiter les CSV en streaming (lecture par blocs, index externe ou compressé, libération après chaque lot), ajouter un checkpoint et une reprise. Refonte : pipeline stream/MapReduce local, index sur disque mappé/compact, traitement par partitions avec borne mémoire, pools réutilisés, mesure de la mémoire par lot, tests de volumétrie, dimensionnement par le pire cas.
4. Vérification : rejouer la nuit de forte volumétrie en pré-production avec les nouvelles limites, surveiller working set/limite, `memory.events`, PSI, durée et résultats ; s'assurer que le pic reste sous la limite avec marge et que l'OOM ne se produit plus ; test de non-régression : test de charge avec volumétrie max, seuil d'alerte sur working set/limite, revue de code sur les allocations, test de reprise après crash, monitoring du sidecar et du volume.

### Cas 2 — « La mémoire n'est pas utilisée mais le service s'arrête »

1. Le service peut être tué parce que : (a) la limite conteneur de 1 Go est atteinte en comptant le page cache (250 Mo) et la mémoire noyau, même si le RSS du processus principal est 700 Mo ; (b) le **pod** a une limite agrégée (workers, sidecar) ; (c) le **nœud** est en pression (MemoryPressure intermittent, DaemonSet de logs, autres pods) et le kubelet évince ou l'OOM global survient ; (d) les workers `multiprocessing` multiplient la mémoire (chaque worker a son propre espace, le RSS du processus parent ne montre pas tout) ; (e) le cache applicatif non borné croît jusqu'à la limite ; (f) `kubectl top`/métriques sont arrondis/échantillonnés et ne montrent pas le pic exact.
2. Effet du page cache : récupérable s'il est propre, mais sale il bloque le reclaim et compte dans `memory.current` ; il peut augmenter la latence de reclaim et déclencher l'OOM si l'anonyme ne peut être swappé. Le cache applicatif non borné est de l'anonyme non récupérable (sans swap) et contribue directement au working set. Les distinguer dans `memory.stat` (`file` vs `anon`), `memory.usage`/`cache`/`rss` (cAdvisor), `smaps_rollup` par processus, et la courbe d'évolution (cache applicatif croît avec les requêtes, pas le page cache).
3. Stratégie : mesurer le working set total (tous workers + sidecar) sur un cycle, fixer `requests` réalistes et `limits` avec marge (par exemple 1,3-1,5 Go si le pic est 1,1 Go), borner le cache applicatif (LRU, TTL, taille max), limiter le nombre de workers et la mémoire par worker, éviter de dupliquer les données entre workers (partage en lecture seule, shmem maîtrisé, streaming), utiliser `memory.high` pour throttler avant `max`, surveiller PSI/`events`, et vérifier la somme des limites du pod/nœud. Alerter sur working set/limite et tendance, pas sur `usage > 80 %`.
4. Sécurité : vérifier que les secrets ne sont pas dans les logs/env/l’image, utiliser des volumes secret et la rotation ; `RLIMIT_CORE=0`/coredump filter, `PR_SET_DUMPABLE=0`, pas de core dumps accessibles ; swap chiffré ou désactivé ; KSM désactivé ou `MADV_UNMERGEABLE` pour les secrets ; `/dev/shm` et `emptyDir` mémoire de taille limitée et non partagés avec l'hôte ; conteneur non-root, capabilities minimales, `readOnlyRootFilesystem`, seccomp/AppArmor/SELinux, pas de `hostPID`/`hostIPC`/`hostPath` sensible ; vérifier `memfd_secret` si utilisé et les accès aux cgroups.
