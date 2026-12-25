# Module 1 — Modèle mémoire Linux et comptabilité

> **Objectifs**
>
> - Décrire le chemin d'une adresse virtuelle vers la mémoire physique et les objets noyau associés (VMA, PTE, page, page cache, shmem).
> - Distinguer les types de pages et comprendre leur comptage : anon, file, shmem, slab, noyau, non récupérable.
> - Interpréter RSS, PSS, USS, `smaps_rollup`, `/proc/meminfo`, `/proc/vmstat` et les compteurs de mémoire d'un cgroup.
> - Comprendre overcommit, OOM score, commit limit et pourquoi `free` peut être trompeur.
> - Réaliser le TP 1 : attribuer la mémoire d'un processus et suivre ses défauts de page.

**Durée** : 4 h · **Prérequis** : Linux en production · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

La mémoire virtuelle est une **indirection** : un processus manipule des adresses virtuelles, et le processeur les traduit en adresses physiques via les tables de pages. Cette indirection permet à chaque processus de croire qu'il dispose d'un espace contigu, tout en partageant la RAM physique avec les autres et en protégeant les zones auxquelles il n'a pas droit. Une adresse virtuelle n'est pas une page physique : tant qu'elle n'est pas touchée, elle peut ne correspondre à rien. Le **page fault** est le mécanisme qui crée ce lien à la demande, en chargeant une page depuis un fichier, en allouant une page anonyme ou en copiant une page après un `fork` (**copy-on-write**).

Les chiffres que l'on lit dans `ps`, `top` ou `smaps` répondent à des questions différentes. Le **RSS** compte les pages résidentes mappées par le processus, y compris les pages partagées : additionner les RSS de dix processus qui partagent le même fichier compte donc dix fois les mêmes pages. Le **PSS** divise chaque page partagée par le nombre de mappeurs, et l'**USS** ne garde que les pages privées, celles qui disparaîtraient si le processus mourait. Un `free` avec peu de mémoire « libre » mais beaucoup de `buff/cache` n'est pas forcément un problème : le page cache est récupérable.

Le **cgroup** ajoute une autre comptabilité : il facture les pages au groupe qui les a allouées ou chargées, pas nécessairement à celui qui les mappe. Comprendre ces périmètres évite les diagnostics faux : une page shmem peut être visible dans le RSS de plusieurs processus mais ne compter que dans la limite d'un seul cgroup. Le module construit ce modèle mental avant d'aborder les limites et l'OOM.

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

**Ce qui se passe réellement lors d'un défaut de page.** Un processus ne voit pas directement la mémoire physique : son `mm_struct` décrit son espace d'adressage, et le noyau y attache des `vm_area_struct` (VMA) qui portent les bornes, les protections, le fichier éventuel et l'offset. En noyau récent, l'index des VMA est un maple tree plutôt qu'un arbre rouge-noir, mais le contrat reste le même : trouver la VMA qui couvre l'adresse fautive, puis résoudre la page. La traduction d'une adresse passe par les tables de pages (PGD, PUD, PMD, PTE), généralement à quatre niveaux, cinq avec `LA57` sur x86-64. Une entrée PTE valide porte les bits *present*, *rw*, *user*, *accessed*, *dirty* et, pour une page anonyme, un pointeur vers la page physique. Le processeur ne lit pas ces tables à chaque accès : il met en cache les traductions dans le TLB, et toute modification d'une PTE impose un **TLB shootdown** sur les cœurs qui partagent le `mm`.

Quand le matériel ne trouve pas de traduction valide, il lève une exception `#PF` ; le handler `do_page_fault()` prend le `mmap_lock` en lecture, cherche la VMA (`find_vma()`), vérifie la protection, puis appelle `handle_mm_fault()`. Selon le cas, `handle_pte_fault()` va : soit allouer une page zéro et une page anonyme (`do_anonymous_page()`), soit charger le fichier via le page cache (`filemap_fault()`, potentiellement avec readahead), soit gérer un **COW** (`do_wp_page()`). Un défaut **mineur** s'arrête à cette étape : la page est déjà en RAM (page cache ou page anonyme existante), seules les tables de pages manquent. Un défaut **majeur** doit d'abord soumettre une I/O de lecture depuis le stockage ou le swap, ce qui explique un coût de l'ordre de la milliseconde sur disque contre quelques microsecondes pour un défaut mineur.

Le **COW** illustre bien la comptabilité par références. `fork()` copie les tables de pages du parent en pointant les deux processus vers les mêmes pages anonymes, en retirant le bit d'écriture et en incrémentant le compteur de références de chaque page. Tant que personne n'écrit, le partage est réel. Au premier accès en écriture, le `#PF` déclenche `do_wp_page()` : si `page_count` est supérieur à un, le noyau alloue une nouvelle page, copie les 4 Kio, met à jour la PTE du fautif et décrémente l'ancienne. Le partage a donc un coût différé, et la mémoire du processus enfant ne devient « propre » qu'au rythme des écritures.

**Ordres de grandeur.** Un tableau anonyme de 256 Mio représente 65 536 pages de 4 Kio. Les tables de pages correspondantes consomment 128 tables PTE de 4 Kio, soit 512 Kio, plus les niveaux supérieurs : infime par rapport aux 256 Mio, mais un processus qui crée des centaines de milliers de mappings ou de petits segments paie cette structure en `PageTables`. Le `struct page` (ou les métadonnées de folio selon les versions) pèse typiquement une soixantaine d'octets par page de 4 Kio, soit environ 1,6 % de la RAM physique : sur 64 Gio, `vmemmap` approche le gibioctet. Les métadonnées restent indexées par page de base dans le cas général, même si des optimisations comme HVO (hugetlb vmemmap optimization) permettent de partager une partie de ces structures pour les très grandes pages. Enfin, les `struct page` d'un fichier partagé ne sont pas des copies par processus : une seule page physique dans le page cache sert tous les mappeurs, ce qui est la source des écarts entre somme des RSS et mémoire réellement consommée décrits en 1.2.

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

**Lire concrètement `smaps_rollup`.** Voici un extrait commenté de ce que produit un processus qui a 256 Mio anonymes touchés, 128 Mio de fichier mappés et 64 Mio de shmem :

```text
Rss:              448000 kB   # 256M anon + 128M fichier + 64M shmem, chaque page résidente une fois ici
Pss:              416000 kB   # 256M anon + 128M fichier (seul mappeur) + 32M shmem (partagé par 2)
Shared_Clean:     131072 kB   # 128M de fichier mappé, pages de page cache partagées
Shared_Dirty:      65536 kB   # 64M de shmem, sale et partagé avec l'autre mappeur
Private_Clean:          0 kB
Private_Dirty:    262144 kB   # 256M anonymes privés (le tas touché)
Swap:                  0 kB
Locked:                0 kB
AnonHugePages:         0 kB
ShmemPmdMapped:        0 kB
```

Les champs exacts et les inclusions varient selon la version du noyau (`Pss_Anon`, `Pss_File`, `Pss_Shmem` notamment ne sont pas toujours présents, et le shmem est classé tantôt avec l'anonyme, tantôt à part). La règle de lecture reste : `Rss` = ce qui est mappé et résident chez ce processus, `Pss` = somme totale si chaque mappeur était seul, `Private_*` = ce qui disparaîtrait avec lui, `Shared_*` = ce qui survit grâce à d'autres. `smaps` n'est pas gratuit : sa lecture prend le `mmap_lock` et parcourt les PTE de chaque VMA ; sur un processus à plusieurs millions de pages, relever `smaps` toutes les secondes est lui-même une source de latence. En production, préférez `smaps_rollup` ou des échantillonnages espacés, et réservez `smaps` détaillé au diagnostic hors hot path.

**Un cas chiffré de partage.** Trois processus mappent le même segment shmem de 100 Mio. Chacun a par ailleurs 20 Mio anonymes privés. Somme des RSS : `3 × 120 = 360 Mio`. PSS de chaque processus : 20 Mio privés + 100/3 ≈ 53 Mio. Somme des PSS : 160 Mio, soit exactement les 100 Mio physiques du segment plus 3 × 20 Mio privés. USS de chaque processus : 20 Mio, car le segment shmem survivrait à la mort d'un mappeur. Le `memory.current` du cgroup créateur du segment contient les 100 Mio une seule fois, plus les 60 Mio d'anonyme si les trois processus sont dans ce cgroup. Si le segment a été créé par un conteneur « plateforme » et est mappé par trois conteneurs, la comptabilité de la limite reste chez le créateur : les trois consommateurs peuvent voir leur RSS monter sans que leur `memory.current` ne bouge, et le créateur peut être tué par un OOM qu'il n'explique pas. C'est la raison pour laquelle la première question d'un incident n'est pas « quel processus consomme ? » mais « quelle page, de quel type, comptée dans quel cgroup ? ».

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

**Comment `free` construit sa réponse.** Le noyau ne considère pas le page cache comme « utilisé » au sens des applications, mais il n'est pas libre pour autant : il est récupérable. `MemAvailable` est une estimation de ce qu'une nouvelle charge pourrait consommer sans swapper, calculée dans `si_mem_available()` à partir de `MemFree`, d'une partie du page cache (les pages actives/intouchables sont pondérées), de `SReclaimable` et de `Slab` récupérable, avec des réserves liées aux watermarks. Voici un relevé typique sur une machine de 64 Gio qui ne manque pas de mémoire :

```text
MemTotal:       65781248 kB
MemFree:         1048576 kB   # seulement 1 Gio libre : normal, le reste fait du cache
MemAvailable:   46137344 kB   # ~44 Gio réellement mobilisables pour une nouvelle charge
Buffers:          131072 kB
Cached:         41943040 kB   # ~40 Gio de page cache, dont une partie Shmem
Shmem:           2097152 kB   # 2 Gio de tmpfs/shmem, swappables mais pas « gratuits »
SReclaimable:    3145728 kB   # 3 Gio de slab récupérable (dentry/inode)
Slab:            4194304 kB
Committed_AS:    88000000 kB   # engagement virtuel : dépasse CommitLimit car le mode courant est heuristique (0)
CommitLimit:     32890624 kB   # plafond qui ne s'applique qu'en mode strict (2) : moitié de la RAM + swap
```

Un `free -h` affichera `used` élevé et `free` faible alors que `MemAvailable` est confortable. À l'inverse, un `MemAvailable` bas avec `MemFree` bas et peu de cache récupérable, ou un `Dirty`/`Writeback` élevé, signale une vraie contrainte. Le piège classique est d'alerter sur `used` ou sur « pourcentage de RAM consommée » sans distinguer `Shmem` et `Slab` non récupérable : un service peut afficher 90 % d'occupation saine (cache chaud) ou 70 % déjà en difficulté (anon non swappable + shmem + slab non récupérable).

**Ce que « commit » signifie vraiment.** Avec `overcommit_memory=2`, la réservation est comptabilisée dans `vm_committed_as` dès `mmap()`/`brk()` et contrôlée par `__vm_enough_memory()` : si `Committed_AS + demande > CommitLimit`, l'appel échoue immédiatement avec `ENOMEM`, même si la RAM est libre. C'est reproductible pour les allocations futures, mais cela casse les JVM, bases de données et allocateurs qui réservent de vastes zones virtuelles avant de n'en toucher qu'une fraction. Le mode heuristique (0) accepte les demandes qui ne dépassent pas une fraction raisonnable de la RAM et du swap, mais laisse passer un pic ; le mode 1 accepte presque tout et déplace l'échec au défaut de page, où l'OOM killer devient le seul recours. Le vrai risque de l'overcommit n'est donc pas le refus à l'allocation, mais la **faute différée** : le processus croit avoir réservé 10 Gio, puis meurt au 7e Gio touché.

**Lire le score OOM.** `oom_score` est recalculé au moment de la décision par `oom_badness()` : le noyau additionne les pages résidentes (RSS, tables de pages, swap éventuellement), applique une échelle selon la mémoire totale du nœud, puis multiplie par un facteur dérivé de `oom_score_adj` (de -1000 à +1000). Un ajustement de -1000 rend la tâche inéligible à l'OOM global ; un ajustement positif la rend prioritaire pour le sacrifice. Les processus root ou privilégiés reçoivent historiquement une petite réduction automatique, mais elle ne remplace pas une politique explicite. En cgroup, `memory.events` et `dmesg` montrent la victime et la contrainte (`CONSTRAINT_MEMCG` ou `CONSTRAINT_NODE`), ce qui permet de distinguer un OOM local d'un OOM global. `oom_score_adj` n'est pas un verrou : un OOM de cgroup, un `SIGKILL` manuel, un `cgroup.kill` ou un OOM du parent peuvent tuer le processus protégé s'il se trouve dans le mauvais groupe.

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

### Programme complet prêt à copier

Le programme crée un mapping anonyme privé de 128 MiB, un fichier `MAP_SHARED` de 64 MiB, un segment POSIX `shm_open` de 32 MiB, puis un fils qui touche le segment partagé. Réduisez les tailles si votre machine de test a moins de 512 MiB disponibles.

```c
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

static void touch(void *p, size_t n) {
    char *c = p;
    for (size_t i = 0; i < n; i += 4096) c[i] = 1;
}

int main(void) {
    size_t anon_sz = (size_t)128 << 20;
    size_t file_sz = (size_t)64 << 20;
    size_t shm_sz = (size_t)32 << 20;

    char *anon = mmap(NULL, anon_sz, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (anon == MAP_FAILED) { perror("mmap anon"); return 1; }
    touch(anon, anon_sz);

    int fd = open("/tmp/memdemo.bin", O_RDWR | O_CREAT | O_TRUNC, 0600);
    if (fd < 0 || ftruncate(fd, file_sz) < 0) { perror("fichier"); return 1; }
    char *file = mmap(NULL, file_sz, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (file == MAP_FAILED) { perror("mmap fichier"); return 1; }
    touch(file, file_sz);

    int sfd = shm_open("/memdemo", O_RDWR | O_CREAT, 0600);
    if (sfd < 0 || ftruncate(sfd, shm_sz) < 0) { perror("shm_open"); return 1; }
    char *shm = mmap(NULL, shm_sz, PROT_READ | PROT_WRITE, MAP_SHARED, sfd, 0);
    if (shm == MAP_FAILED) { perror("mmap shm"); return 1; }
    touch(shm, shm_sz);

    pid_t pid = fork();
    if (pid < 0) { perror("fork"); return 1; }
    if (pid == 0) {
        touch(shm, shm_sz);
        sleep(60);
        return 0;
    }
    printf("parent=%d enfant=%d\n", getpid(), pid);
    fflush(stdout);
    sleep(60);
    return 0;
}
```

Compilez et lancez le programme en arrière-plan :

```bash
gcc -O2 -Wall -Wextra -o /tmp/memdemo /tmp/memdemo.c -lrt
/tmp/memdemo &
PID=$!
sleep 1
```

Relevez les compteurs du parent et de l'enfant :

```bash
ENFANT=$(pgrep -P $PID)
grep -E 'VmRSS|RssAnon|RssFile|RssShmem|VmSwap' /proc/$PID/status
cat /proc/$PID/smaps_rollup
grep -E '^[0-9a-f]+-[0-9a-f]+|^Rss:|^Pss:|^Private_|^Shared_|^Anonymous:|^Shmem:' /proc/$PID/smaps | head -80
grep -E 'VmRSS|RssShmem' /proc/$ENFANT/status
grep -E '^[0-9a-f]+-[0-9a-f]+|^Rss:|^Pss:|^Shmem:' /proc/$ENFANT/smaps | tail -30
sudo pmap -x $PID | tail -5
```

Pendant que le programme tourne, cherchez les lignes `memdemo` et `memdemo.bin` dans `smaps` : le mapping anonyme apparaît en `Anonymous`, le fichier en `Private_Dirty`/`Shared_Clean` selon l'état du page cache, et le segment `shm_open` en `Shmem`. Comparez `Rss` du fils et du père : le segment partagé est compté dans les deux RSS, tandis que les PSS se partagent la page (la somme des PSS reste égale à l'occupation physique). N'oubliez pas de terminer et nettoyer :

```bash
kill $PID
rm -f /dev/shm/memdemo /tmp/memdemo.bin
```

Pour mesurer les défauts de page, relancez avec `perf stat -e page-faults,minor-faults,major-faults /tmp/memdemo` ou lisez les champs 10 et 12 de `/proc/$PID/stat` avant et après un toucher.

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

1. Parce que les pages partagées (page cache, shmem) sont comptées dans le RSS de chaque processus qui les mappe :
    - PSS divise par le nombre de mappeurs et USS ne retient que le privé.

2. Dans le cgroup qui a alloué/créé la page shmem (premier écrivain/allocateur), et elle apparaît aussi dans le RSS des processus qui la mappent
    - Son éviction/reclaim suit les règles shmem/swap.

3. Parce que `buff/cache` contient du page cache récupérable et du slab récupérable :
    - `MemAvailable` estime ce qui peut être récupéré sans swapper.

4. Il accepte presque toutes les réservations virtuelles :
    - Les pages physiques sont allouées au fault, ce qui peut provoquer un OOM imprévu si la charge réelle dépasse la RAM (ou un échec d'allocation plus tard).

5. Parce qu'il peut être tué par un OOM de cgroup, par un `SIGKILL` explicite, ou ne pas être éligible selon le contexte :
    - Et protéger un processus trop gourmand peut faire tuer les autres.


> **À retenir**
> - **Type de page + propriétaire + cgroup** : trois questions avant tout diagnostic mémoire.
> - **RSS surestime le partage, PSS et USS le corrigent ; `memory.current`/`memory.stat` sont la référence pour un cgroup.**
> - **Le page cache est récupérable ; tmpfs/shmem et anon suivent des chemins différents.**
> - **Overcommit et OOM score sont des politiques, pas des pouvoirs magiques.**
