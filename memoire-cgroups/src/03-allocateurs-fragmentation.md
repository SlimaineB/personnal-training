# Module 3 — Allocateurs, fragmentation et grandes pages

> **Objectifs**
>
> - Comprendre le chemin d'une allocation : glibc malloc, arènes, mmap, brk, allocateurs alternatifs, slab noyau.
> - Distinguer fragmentation interne, externe et fragmentation physique de la mémoire ; mesurer leurs effets.
> - Comprendre THP, hugetlbfs, HugeTLB, compaction, `khugepaged` et leurs pièges en conteneur.
> - Utiliser `mlock`, `madvise`, `MAP_HUGETLB`, pools et arènes pour des charges à forte mémoire.
> - Réaliser le TP 3 : observer fragmentation, THP et hugetlbfs sur une machine de test.

**Durée** : 4 h · **Prérequis** : Modules 1-2 · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

Entre le programme et le noyau, il y a les **allocateurs** : `malloc`/`free` dans la libc, les arènes par thread, les caches de taille, puis les appels `brk`/`sbrk` et `mmap`/`munmap` pour obtenir des pages. Un programme qui appelle `free` ne rend pas forcément la mémoire au système : l'allocateur garde souvent les blocs pour les réutiliser, ce qui explique qu'un RSS reste élevé après un pic d'allocation. Inversement, un `malloc` peut réserver une grande plage virtuelle (**VSZ**) sans toucher les pages, donc sans consommer de RAM résidente.

La **fragmentation interne** est de l'espace perdu à l'intérieur d'un bloc alloué (par exemple un allocateur qui arrondit à une classe de taille) ; la **fragmentation externe** est de l'espace libre morcelé qui ne satisfait plus une demande plus grande. Les allocateurs modernes (jemalloc, tcmalloc, mimalloc) utilisent des arènes, des classes de taille et parfois des pages transparentes pour limiter ces effets, mais aucun ne supprime le problème : un mélange de petites allocations durables et de gros objets temporaires fragmente les arènes.

Les **grandes pages** réduisent la pression sur le TLB et les entrées de tables de pages, mais elles augmentent la granularité de la mémoire perdue et peuvent déclencher de la compaction. Un RSS qui monte n'est donc pas automatiquement une fuite : il faut distinguer cache, arènes, fragmentation et objets réellement retenus. Le module propose de mesurer avec `smaps`, les compteurs de l'allocateur et des profils d'allocation, puis de choisir entre pools, réutilisation, allocateur alternatif et politique de libération.

## 3.1 Le chemin d'une allocation en espace utilisateur

`malloc(size)` dans glibc ne fait pas toujours un appel système :

- petites tailles : servies par des **bins** et le tas (`brk`/`sbrk`), avec des arènes par thread pour réduire la contention ;
- tailles moyennes/grandes (seuil `M_MMAP_THRESHOLD`, dynamique, souvent 128 Ko-32 Mo) : `mmap` anonyme privé, libéré par `munmap` ;
- objets très grands : `mmap` direct, pages non résidentes jusqu'au toucher.

Conséquences : le RSS peut augmenter sans que `VmSize` change de façon visible, ou l'inverse ; la libération d'un grand bloc via `munmap` peut déclencher des TLB shootdowns et rendre la mémoire au système ; les arènes par thread peuvent retenir de la mémoire libre après des pics (fragmentation interne à l'allocateur). Les variables `MALLOC_ARENA_MAX`, `MALLOC_TRIM_THRESHOLD_`, `MALLOC_MMAP_THRESHOLD_`, `MALLOC_TOP_PAD_` et `malloc_stats()`/`malloc_info()` (glibc) aident à diagnostiquer et régler.

**Allocateurs alternatifs** : jemalloc, tcmalloc (gperftools), mimalloc, rpmalloc. Ils utilisent des arènes/extents, des classes de tailles, des caches par thread, et libèrent la mémoire plus ou moins agressivement (`MALLOC_CONF` avec `dirty_decay_ms`/`muzzy_decay_ms` pour jemalloc, par exemple). Avantages : moins de fragmentation, meilleure scalabilité multi-thread, profils (`prof`), contrôle du retour au système. Inconvénients : comportement différent de la libc, mémoire retenue (RSS apparent élevé), réglages à ajuster, compatibilité avec `fork`/`dlclose`. Pour les charges de type serveur, un bon allocateur réduit la latence de pointe ; pour le hot path HFT, on préfère des pools pré-alloués.

**Dans les entrailles de glibc (`ptmalloc2`).** Un bloc `malloc(n)` n'est pas une page : c'est un *chunk* dont l'en-tête occupe 8 ou 16 octets (taille du chunk précédent + taille courante + drapeaux) et dont la taille est arrondie à un multiple de 16 octets sur x86-64. Une demande de 24 octets occupe donc 32 octets utiles plus l'en-tête, ce qui illustre la fragmentation interne. Les libérations récentes sont sans verrou dans le cache par thread (`tcache`, un nombre borné de blocs par classe) ; au-delà, elles rejoignent les *fastbins* (petites tailles), puis les *smallbins* triées, l'*unsorted bin* en attente de classement, ou les *largebins*. Un chunk libre adjacent est fusionné avec ses voisins (coalescing) quand il sort du tcache, ce qui limite la fragmentation externe mais ne l'élimine pas.

Le **tas principal** grandit par `brk()`/`sbrk()` et ne rend réellement au noyau que lorsque le bloc libre en haut du tas dépasse `M_TRIM_THRESHOLD` (128 Kio par défaut) ; le reste des trous libres reste dans le tas, mappé et compté dans le RSS s'il a été touché. Les **arènes secondaires** sont créées pour réduire la contention entre threads : chacune réserve un grand segment par `mmap()` (heaps de 64 Mio sur 64 bits, jusqu'à 8 × nombre de CPU par défaut, plafonné par `MALLOC_ARENA_MAX`). C'est pour cela qu'un programme multi-thread qui libère une grosse rafale peut garder un RSS élevé alors que ses structures vivantes sont petites : les pages libres sont dispersées dans plusieurs arènes et dans les tcache. À l'inverse, les blocs dépassant `M_MMAP_THRESHOLD` (128 Kio par défaut, seuil rendu dynamique jusqu'à 32 Mio selon l'historique) partent en `mmap()` anonyme et retournent immédiatement au système via `munmap()` ; les TLB shootdowns correspondants peuvent coûter cher si le motif alloue/libère en boucle. `malloc_trim(0)` force un retour des pages libres du tas principal, et les variables `MALLOC_MMAP_THRESHOLD_`, `MALLOC_ARENA_MAX`, `MALLOC_TRIM_THRESHOLD_` permettent de fixer ces comportements sans recompiler.

Les allocateurs modernes répondent différemment à ces problèmes. **jemalloc** segmente l'espace en arènes, en classes de tailles et en extents, avec des caches par thread et des politiques de décroissance (`dirty_decay_ms` pour les pages sales réutilisables, `muzzy_decay_ms` pour les pages fragiles) qui rendent la mémoire au noyau après un délai configurable ; ses statistiques (`stats.arenas`, `stats.resident`) distinguent mémoire allouée, résidente et retournée. **tcmalloc** s'appuie sur des caches par thread, une table centrale de taille et un tas de pages, avec un retour périodique des pages inutilisées. **mimalloc** regroupe ses objets en segments et utilise des listes libres locales. Tous déplacent le curseur : moins de latence et de fragmentation dans le hot path, mais une mémoire retenue qui ne correspond plus au `malloc` applicatif, et un comportement vis-à-vis de `fork()` à vérifier (les verrous internes ne sont pas forcément pris par le fils). En conteneur, c'est un angle d'optimisation utile mais qui doit être validé par une mesure du RSS sous charge, pas par la seule lecture du code.

**Slab noyau** : le noyau alloue ses objets (descripteurs de fichiers, dentry, inode, sockets, `struct file`, etc.) via des slab caches, visibles dans `/proc/slabinfo` et `/proc/meminfo` (`Slab`, `SReclaimable`, `SUnreclaim`). Une partie est récupérable (`dentry`, `inode`), une autre ne l'est pas. Une croissance de `SUnreclaim` (par exemple `kmalloc-*`, `task_struct`, `files_cache`, objets réseau) peut expliquer une consommation noyau non attribuée aux processus. Des fuites noyau ou des caches réseau (conntrack, sockets en `TIME_WAIT`, fragments) sont des causes classiques. En conteneur, une partie de cette mémoire est comptée dans le cgroup qui a déclenché l'allocation (selon le type et la version du noyau), pas dans le processus lui-même.

**Lire `/proc/slabinfo` et relier le slab aux cgroups.** Chaque ligne décrit un `kmem_cache` : `active_objs` (objets en service), `num_objs` (objets alloués dans les slabs), `objsize` (taille d'un objet, arrondie au cache), `objperslab` (objets par page ou par slab), `pagesperslab`, `limit`, puis des compteurs d'activité. Un cache dont `active_objs` reste élevé alors que la charge applicative est retombée signale une rétention (dentries, inodes, sockets fermés, conntrack) ; un cache dont `num_objs` dépasse largement `active_objs` illustre la fragmentation interne du slab. Le noyau SLUB garde des listes par CPU pour servir les allocations chaudes sans verrou global, et des slabs partiels pour les autres ; les slabs entièrement libres peuvent être rendus au buddy, mais un slab partiellement occupé reste entier, ce qui peut immobiliser une page pour quelques objets.

Depuis cgroups v2, les allocations slab qui portent le drapeau `SLAB_ACCOUNT` (et une partie des allocations via `kmem_cache_alloc` dans un contexte memcg) sont facturées au cgroup à l'aide d'un `obj_cgroup` stocké dans la page. On les retrouve dans `memory.stat` sous `slab`, `slab_reclaimable`, `slab_unreclaimable`, et les sockets sous `sock`. Toutes les allocations noyau ne sont pas attribuables : les buffers de bloc, une partie des caches globaux, les piles noyau ou les structures de page tables peuvent rester hors cgroup ou apparaître globalement. C'est pourquoi un nœud peut manquer de mémoire avec des pods tous sous leur limite : la ligne `SUnreclaim` de `/proc/meminfo`, `slabtop -o` ou `crash`/`bpftrace` selon le contexte sont alors plus parlants que le RSS. Attention aussi aux sockets : un service qui accumule des connexions en `CLOSE_WAIT` ou `TIME_WAIT` consomme des `struct socket`, `struct sock` et buffers de réception/send (`net.ipv4.tcp_rmem`, `tcp_wmem`, `optmem_max`), comptabilisés dans `sock` du cgroup ou dans la mémoire noyau selon le chemin.

**Mémoire des pages et tables** : chaque page physique a des métadonnées (`struct page`, `vmemmap`) et les page tables consomment de la mémoire (`PageTables`). Un grand nombre de mappings (par exemple des milliers de VMA ou de bibliothèques) augmente la mémoire de pagination. Les allocations `vmalloc`/`vmap` du noyau sont comptées dans `VmallocUsed`.

## 3.2 Fragmentation : trois niveaux

- **Fragmentation interne** : un objet est plus petit que le bloc alloué (arrondi à une classe de taille). Inévitable, elle gaspille une part de la mémoire ; les allocateurs la réduisent par des classes fines.
- **Fragmentation externe** : des blocs libres existent mais aucun n'est assez grand pour une demande ; arrive avec les allocateurs simples à blocs contigus, moins avec les allocateurs modernes qui combinent/étendent.
- **Fragmentation physique** : impossible de trouver une plage physiquement contiguë de l'ordre demandé (par exemple 2 Mo pour une huge page). Le noyau peut **compacter** (déplacer des pages mobiles), mais cela coûte CPU et latence et peut échouer sous pression. `/proc/buddyinfo` et `/proc/pagetypeinfo` montrent la répartition des blocs libres par ordre et type de page ; `/proc/vmstat` (`compact_stall`, `compact_fail`, `compact_success`, `pgmigrate_success`) mesure l'activité de compaction.

**Pourquoi c'est important** : une allocation de huge page peut échouer ou attendre une compaction même s'il reste beaucoup de mémoire libre globale. Une application qui alloue/libère de gros blocs en continu fragmente la mémoire physique et rend THP imprévisible. En conteneur, la limite mémoire et les allocations d'autres conteneurs du nœud affectent la compaction.

**Le buddy allocator et les types de migration.** Le noyau ne gère pas la mémoire physique octet par octet : il la découpe en blocs de `2^order` pages (ordre 0 = 4 Kio, ordre 9 = 2 Mio, ordre 10 = 4 Mio). Pour chaque zone NUMA, `/proc/buddyinfo` affiche le nombre de blocs libres par ordre :

```text
Node 0, zone      DMA      1      0      0      0 ...
Node 0, zone    DMA32   2300   1100    520    240     90     30      8      0      0      0      0
Node 0, zone   Normal  14200   6200   2800  1100    420    160     55     12      3      0      0
```

La colonne 0 compte les pages seules libres, la colonne 9 les blocs contigus de 2 Mio, la colonne 10 ceux de 4 Mio. Si la colonne 9 est à zéro alors que la colonne 0 est élevée, il y a beaucoup de mémoire libre mais aucune plage de 2 Mio contiguë : une allocation THP ou hugetlb devra soit compacter, soit échouer. Les blocs ne sont pas interchangeables pour autant : chaque page block (souvent 2 Mio) porte un type de migration (`UNMOVABLE`, `RECLAIMABLE`, `MOVABLE`) pour éviter qu'une allocation noyau non déplaçable ne se retrouve au milieu d'une zone qu'on voudrait compacter. `/proc/pagetypeinfo` montre cette répartition par type et par ordre, précieuse quand `buddyinfo` semble confortable mais que la compaction échoue.

**Compaction : déplacer pour rassembler.** `kcompactd` (par nœud) et la compaction directe tentent de créer un bloc contigu de l'ordre demandé en migrant des pages mobiles hors d'un page block, via `migrate_pages()`. Seules les pages marquées *movable* peuvent être déplacées ; les pages anonymes et le page cache le sont généralement, les allocations slab et une partie du noyau non. La compaction consomme du CPU, peut attendre des I/O et échouer si les pages non déplaçables sont trop dispersées. Les compteurs `/proc/vmstat` `compact_stall` (compaction directe déclenchée par une allocation qui ne trouve pas de bloc), `compact_fail` et `compact_success` racontent l'historique ; un `compact_stall` qui monte en parallèle de `thp_fault_fallback` indique une fragmentation qui coûte déjà de la latence. Une compaction réussie reste locale et temporaire : les allocations suivantes peuvent la défaire, ce qui rend le comportement des grandes pages non déterministe sur une machine chargée.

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

**Ce que THP fait au défaut et au repliement.** Une THP anonyme est un folio d'ordre 9 mappé directement au niveau PMD : au lieu d'une PTE par page de 4 Kio, une seule entrée PMD couvre 2 Mio, ce qui réduit la pression sur le TLB et le nombre de défauts. Au défaut, si le mode et la VMA le permettent, le noyau tente `alloc_pages()` en ordre 9 ; selon `defrag`, il peut compacter de façon synchrone, se contenter d'une tentative non bloquante (`defer`) ou abandonner et retomber sur des pages de 4 Kio. En cas d'échec, `thp_fault_fallback` augmente et l'application ne voit qu'une latence supplémentaire. Pour les régions déjà peuplées en 4 Kio, `khugepaged` scanne périodiquement les VMA éligibles et tente de replier 512 pages en un folio ; `MADV_COLLAPSE` demande ce repliement immédiatement. Les compteurs `thp_fault_alloc`, `thp_fault_fallback`, `thp_collapse_alloc`, `thp_split` et `/sys/kernel/mm/transparent_hugepage/khugepaged/pages_collapsed` permettent de vérifier ce qui se passe réellement, plutôt que de supposer que « THP est activé » parce que `enabled` vaut `always`.

**Coût caché et granularité.** Une THP occupe 2 Mio même si la VMA n'en utilise que quelques kilo-octets : la fragmentation interne peut être importante pour des allocations de taille moyenne ou des tas fragmentés. Le noyau peut scinder une THP (`split_huge_page`) quand la pression ou un `munmap` partiel l'exige, ce qui coûte du temps et des allocations ; inversement, une THP évincée peut être découpée en 512 pages de swap. Depuis les noyaux 6.8+, les **mTHP** (multi-size THP) permettent des tailles intermédiaires (64 Kio, 128 Kio, 256 Kio, etc.) pilotées par `/sys/kernel/mm/transparent_hugepage/hugepages-<taille>kB/`, ce qui réduit le gaspillage et la latence de compaction par rapport au tout-ou-rien 2 Mio. En conteneur, `AnonHugePages` et `ShmemPmdMapped` dans `memory.stat`/`smaps_rollup` montrent l'empreinte réelle ; une limite `memory.max` calée sur le RSS avec pages de 4 Kio peut se retrouver dépassée plus vite avec THP à cause de l'arrondi et des folios partiellement utilisés.

**HugeTLB / hugetlbfs** : pages géantes pré-réservées dans un pool (`nr_hugepages`, `nr_overcommit_hugepages`, `HugePages_Total/Free/Rsvd/Surp`), mappées explicitement (`mmap` avec `MAP_HUGETLB | MAP_HUGE_2MB` ou `MAP_HUGE_1GB`, ou fichiers hugetlbfs). Caractéristiques :

- Pas de compaction à la demande : si le pool est vide, l'allocation échoue (ou utilise l'overcommit si configuré).
- Placement NUMA contrôlable : pages réservées par nœud (`/sys/devices/system/node/node*/hugepages/hugepages-*/nr_hugepages`) ; `numastat`/`meminfo` par nœud.
- Dimensionnement statique ; le pool est global au noyau (ou par cgroup via `hugetlb.<size>.max` dans cgroups v2) ; en conteneur, il faut que l'hôte ait réservé les pages et que le cgroup ait le droit d'en consommer.
- Vérification : `smaps_rollup` (`HugetlbPages`), `/proc/meminfo`, `numastat -m`, `HugePages_Free`.

**Pages de 1 Go** : support CPU `pdpe1gb`, `CONFIG_HUGETLB_PAGE`, mémoire contiguë d'1 Go, pool réservé. Très utile pour de très gros buffers (bases en mémoire, market data), mais granularité grossière et réservation difficile.

**`mlock` et `mlockall`** : verrouillent les pages (pas de swap/reclaim), pas le placement NUMA. `mlockall(MCL_CURRENT|MCL_FUTURE)` peut faire échouer des allocations futures et buter sur `RLIMIT_MEMLOCK` ; en conteneur, la limite est complexe (capability `IPC_LOCK`, `RLIMIT_MEMLOCK`, cgroup). `mlock2(MLOCK_ONFAULT)` verrouille paresseusement, mais laisse des défauts de page au premier accès. Verrouiller trop de mémoire dans un cgroup peut précipiter l'OOM ; dimensionnez.

**Mécanique du verrouillage.** `mlock()` ne fait pas une copie : il parcourt les VMA concernées, peuple les pages si nécessaire (`populate`), positionne le drapeau `VM_LOCKED` et déplace les folios sur la liste LRU **unevictable**. Le reclaim ne les examine plus, et le swap ne peut pas les sortir ; `mlock` échoue si la quantité dépasse `RLIMIT_MEMLOCK`, sauf capacité `CAP_IPC_LOCK`. `mlockall(MCL_FUTURE)` étend ce drapeau aux futurs mappings, ce qui transforme chaque allocation en mémoire non récupérable : une fuite ou une croissance inattendue devient beaucoup plus dangereuse. `mlock2(MLOCK_ONFAULT)` marque la VMA sans peupler immédiatement, ce qui évite un coût de démarrage mais laisse les pages entrer en mémoire au premier accès. Dans `smaps_rollup`, `Locked` indique la quantité verrouillée et `memory.stat` la retrouve dans `unevictable` ; un `unevictable` élevé est un palliatif à surveiller car il réduit d'autant la marge de reclaim sous pression.

## 3.4 TP 3 — Fragmentation, THP et hugetlbfs

**Objectif** : observer l'effet de la fragmentation et des grandes pages sur un programme, et vérifier le comportement de THP vs hugetlbfs dans un cgroup limité.

**Étape 1 — Fragmentation**. Écrivez un programme qui alloue un grand nombre de blocs de 4 Ko, puis libère un bloc sur deux, puis tente d'allouer des blocs de 2 Mo (ou utilise des tableaux). Observez `/proc/buddyinfo`, `compact_stall`, le temps d'allocation et les échecs. Refaites avec des blocs de tailles variées et avec `malloc` vs `mmap`.

**Étape 2 — THP**. Allouez 1 Go anonyme, touchez-le page par page, lisez `AnonHugePages` dans `smaps_rollup` et `thp_fault_alloc` dans `vmstat`. Testez `enabled=madvise` + `MADV_HUGEPAGE` + `MADV_COLLAPSE`, puis `MADV_NOHUGEPAGE`. Mesurez les défauts de page et le temps total d'initialisation.

**Étape 3 — Hugetlbfs**. Sur une machine de test avec deux nœuds si possible, réservez des pages 2 Mo par nœud, mappez avec `MAP_HUGETLB|MAP_HUGE_2MB`, pré-touchez, vérifiez `HugetlbPages` dans `smaps_rollup`, `numastat -m`. Comparez la latence d'accès aléatoire avec THP (Module 4 du cours HFT si vous l'avez suivi).

**Étape 4 — Cgroup**. Dans un cgroup v2 avec `memory.max` = 512 Mo et `memory.swap.max=0`, essayez d'allouer 400 Mo avec THP activé vs désactivé, puis un pool hugetlbfs. Que se passe-t-il en cas de dépassement ? Quels compteurs (`memory.events`, `memory.stat`, `memory.pressure`) le montrent ?

**Critères de réussite** : vous distinguez fragmentation physique et fragmentation de l'allocateur, savez lire `buddyinfo`/`vmstat`, et savez expliquer pourquoi THP peut échouer ou provoquer des pics en conteneur.

### Programme complet prêt à copier

Ce programme fragmente un espace avec des blocs de 4 KiB, tente ensuite des allocations de 2 MiB, puis, si on lui passe `huge`, mappe 256 MiB avec `MADV_HUGEPAGE` et attend 60 secondes pour permettre l'inspection de `smaps_rollup`.

```c
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

#define SMALL_COUNT 65536
#define SMALL_SIZE  4096
#define BIG_SIZE    (2UL << 20)

int main(int argc, char **argv) {
    int huge = argc > 1 && strcmp(argv[1], "huge") == 0;

    void **small = calloc(SMALL_COUNT, sizeof(*small));
    if (!small) { perror("calloc"); return 1; }
    for (size_t i = 0; i < SMALL_COUNT; i++) {
        small[i] = malloc(SMALL_SIZE);
        if (!small[i]) { perror("malloc small"); return 1; }
        memset(small[i], (int)(i & 255), SMALL_SIZE);
    }
    for (size_t i = 0; i < SMALL_COUNT; i += 2) {
        free(small[i]);
        small[i] = NULL;
    }

    size_t big_ok = 0;
    void **big = calloc(256, sizeof(*big));
    if (!big) { perror("calloc big"); return 1; }
    for (size_t i = 0; i < 256; i++) {
        big[i] = mmap(NULL, BIG_SIZE, PROT_READ | PROT_WRITE,
                      MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
        if (big[i] == MAP_FAILED) break;
        memset(big[i], 1, BIG_SIZE);
        big_ok++;
    }

    size_t huge_sz = (size_t)256 << 20;
    char *h = mmap(NULL, huge_sz, PROT_READ | PROT_WRITE,
                   MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (h == MAP_FAILED) { perror("mmap huge"); return 1; }
    if (huge && madvise(h, huge_sz, MADV_HUGEPAGE) != 0) perror("madvise HUGEPAGE");
    for (size_t i = 0; i < huge_sz; i += 4096) h[i] = 1;

    printf("pid=%d blocs_2Mo=%zu mode=%s\n", getpid(), big_ok, huge ? "huge" : "normal");
    fflush(stdout);
    sleep(60);
    return 0;
}
```

Compilez et lancez les deux modes :

```bash
gcc -O2 -Wall -Wextra -o /tmp/frag_thp /tmp/frag_thp.c
/usr/bin/time -v /tmp/frag_thp
/tmp/frag_thp huge &
PID=$!
sleep 2
grep -E 'Rss|AnonHugePages|HugetlbPages' /proc/$PID/smaps_rollup
grep -E 'thp_fault_alloc|thp_collapse_alloc|compact_stall|pgmajfault' /proc/vmstat
cat /proc/buddyinfo
kill $PID
```

Répétez avec THP désactivé pour le processus (`echo never | sudo tee /sys/kernel/mm/transparent_hugepage/enabled` sur une machine de test) ou en remplaçant `MADV_HUGEPAGE` par `MADV_NOHUGEPAGE`. Pour tester hugetlbfs explicitement, réservez des pages 2 MiB puis vérifiez `HugetlbPages` dans `smaps_rollup` :

```bash
echo 128 | sudo tee /sys/kernel/mm/hugepages/hugepages-2048kB/nr_hugepages
grep -i huge /proc/meminfo
sudo systemd-run --scope -p MemoryMax=512M -p MemorySwapMax=0 /tmp/frag_thp huge
```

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

1. Parce que l'allocateur garde des arènes/bins pour réutiliser la mémoire, ou que `munmap` n'est pas appelé :
    - Le RSS reste élevé même si la mémoire est libre pour le processus.

2. La première concerne les blocs gérés par l'allocateur (interne/externe) :
    - La seconde concerne l'incapacité du noyau à trouver des pages physiques contiguës d'un ordre donné, même avec de la mémoire libre fragmentée.

3. Parce que l'allocation de 2 Mo peut exiger une compaction synchrone, `khugepaged`, ou être scindée/reformée, ce qui introduit des blocages et de la variabilité
    - En conteneur, la limite et la fragmentation aggravent le phénomène.

4. Parce que le pool est pré-réservé et fixe :
    - Sans pages libres de la bonne taille, `mmap` échoue (ou recourt à l'overcommit si activé).
    - On le dimensionne selon le pic d'usage, par nœud, avec une marge, et on surveille `HugePages_Free`.

5. Parce que `mlock` empêche le swap/l'expulsion mais les pages restent comptées dans la limite du cgroup et dans la mémoire du nœud :
    - Si la limite est dépassée, l'OOM cgroup peut tuer le processus (et des pages verrouillées ne sont pas récupérables).


> **À retenir**
> - **Allocation = arènes, mmap, slab** : le RSS apparent ne dit pas tout ; libérez et réglez selon votre charge.
> - **Fragmentation physique et compaction** expliquent les échecs de huge pages et les pics.
> - **THP** : pratique mais variable ; **hugetlbfs** : prévisible mais à réserver et dimensionner.
> - **`mlock` verrouille, ne protège pas de l'OOM.**
