# Module 4 — TLB, pagination et huge pages

> **Objectifs**
>
> - Décrire la traduction d'adresse virtuelle → physique sur x86-64 : niveaux de tables, rôles de chaque niveau, rôle du TLB et du *page walker*.
> - Calculer et interpréter la portée du TLB (*TLB reach*) et les coûts d'un TLB miss.
> - Choisir entre pages de 4 Ko, 2 Mo (THP ou hugetlbfs) et 1 Go selon l'usage, mesurer leur effet.
> - Éviter les pièges : compaction/khugepaged, fragmentation, épuisement du pool, shootdowns TLB, fork/COW, politiques NUMA.
> - Diagnostiquer un coût de pagination avec `perf` et `smaps_rollup`.

**Durée** : 4 h · **Prérequis** : Modules 1-3 · **TP associé** : TP 3.

## 4.0 Comprendre les concepts

La mémoire virtuelle est une indirection : un programme manipule des **adresses virtuelles**, et le processeur les traduit en adresses physiques grâce aux **tables de pages**. Cette indirection permet l'isolation entre processus, la protection mémoire, la pagination et le partage de pages. Sur x86-64, la traduction traverse généralement quatre niveaux (PML4, PUD, PMD, PTE), voire cinq avec LA57 ; chaque niveau ajoute une lecture mémoire si la traduction n'est pas déjà en cache.

Le **TLB** est le cache des traductions. Quand il manque, le **page walker** parcourt les tables : quelques dizaines de cycles si les tables sont chaudes en cache, plusieurs centaines si elles sont en DRAM. Un accès aléatoire peut donc payer deux fois : un TLB miss pour trouver l'adresse physique, puis un cache miss pour lire la donnée. C'est la raison d'être des **pages géantes** : une page de 2 Mo ou 1 Go couvre beaucoup plus d'espace avec une seule entrée TLB et raccourcit le page walk.

Les pages ont aussi un coût de gestion. Un **page fault** crée le mapping ou charge la page ; un `fork` peut utiliser le **COW** ; modifier un mapping partagé déclenche des **TLB shootdowns** sur les autres cœurs, qui reçoivent des interruptions. Les pages transparentes (THP) et les pages réservées (hugetlbfs) ont des compromis différents : THP est automatique mais peut compacter et créer des pauses, hugetlbfs est prévisible mais statique et doit être dimensionné par nœud NUMA. Comprendre ces mécanismes évite de voir les huge pages comme un simple « bouton magique ».

## 4.1 Pourquoi la pagination coûte

Chaque accès mémoire dans un programme utilise une **adresse virtuelle**. Le CPU doit la traduire en adresse physique (ou en adresse de machine physique) avant de lire le cache ou la DRAM. La traduction se fait grâce aux **tables de pages**, maintenues par le noyau, et accélérée par un cache matériel : le **TLB** (*Translation Lookaside Buffer*).

Sans TLB, chaque accès mémoire coûterait plusieurs accès mémoire supplémentaires pour lire les tables de pages : c'est prohibitif. Le TLB stocke les traductions récentes ; quand une traduction manque, le **page walker** matériel parcourt les niveaux de tables (4 ou 5 sur x86-64) jusqu'à la feuille, et remplit le TLB (sauf si la page est absente). Un *page walk* coûte typiquement **plusieurs dizaines de cycles si les tables sont en cache, plusieurs centaines si elles sont en DRAM**. Sur le chemin critique, un TLB miss peut coûter plus cher qu'un accès cache raté.

Le TLB est organisé lui aussi en niveaux et en ensembles. Sur un cœur moderne, on trouve un L1 dTLB de quelques dizaines d'entrées, plus rapide, et un TLB de second niveau (STLB) de l'ordre de 1 500 à 2 000 entrées, partagé entre les chargements et les stockages. Le L1 dTLB ne couvre que les pages les plus récemment utilisées ; quand il manque, la requête consulte les *paging-structure caches* qui mémorisent les tables intermédiaires (PML4, PDPTE, PDE) avant de lancer un page walk complet. Ce détail est important : un miss de TLB sur une adresse dont les tables intermédiaires sont déjà en cache peut coûter quelques dizaines de cycles, alors qu'un miss dont les tables sont froides peut coûter plusieurs centaines de cycles, car le page walker doit lui-même lire la mémoire à chaque niveau. Sur un accès aléatoire, ces deux coûts se cumulent : la traduction manque, puis l'accès à la donnée manque aussi dans les caches. C'est pour cela que les pages géantes ont un effet multiplicatif sur les parcours aléatoires : elles réduisent le nombre de traductions nécessaires et, par ricochet, le nombre de page walks. À l'inverse, un accès séquentiel bénéficie du préfetcheur de TLB qui détecte les pages adjacentes et les charge à l'avance, ce qui explique pourquoi un benchmark séquentiel peut sembler insensible aux TLB alors qu'un accès aléatoire sur le même volume souffre fortement. Mesurez donc avec un motif d'accès représentatif, pas seulement avec un balayage linéaire.

Les pages sont la granularité de gestion mémoire du noyau. La taille standard x86-64 est **4 Ko**. Une page de 4 Ko signifie que 64 lignes de cache y tiennent (64 × 64 octets). Une région de 1 Go représente **262 144 pages de 4 Ko** : le TLB, qui a de l'ordre de 1 500 à 2 000 entrées de second niveau, ne peut pas couvrir plus de quelques Mo à 8-16 Mo dans ce mode. D'où l'intérêt des pages géantes.

## 4.2 Les niveaux des tables de pages

Sur x86-64 à 4 niveaux (48 bits d'adresses virtuelles utiles), une adresse virtuelle est découpée en :

```text
[ bits 47..39 | bits 38..30 | bits 29..21 | bits 20..12 | bits 11..0 ]
     PGD/PML4      PUD          PMD          PTE          offset
       9 bits       9 bits       9 bits       9 bits       12 bits
```

- **PGD/PML4** : racine des tables de pages, pointée par le registre `CR3` du processus.
- **PUD** : niveau intermédiaire supérieur.
- **PMD** : niveau intermédiaire moyen. Une entrée PMD peut pointer vers une table de pages (PTE) ou décrire directement une **page géante de 2 Mo** (si le bit PS est actif).
- **PTE** : décrit une page de 4 Ko avec ses droits et son adresse physique.
- **Offset** : 12 bits pour 4 Ko.

Avec **5 niveaux** (LA57, bits 56..0), un niveau supplémentaire (PML5) est ajouté au-dessus de PML4. Les systèmes modernes peuvent l'activer ("la57") pour dépasser 128 To d'espace virtuel ; cela ajoute un niveau de parcours en cas de TLB miss. Vérifiez `lscpu | grep la57` et `/proc/cpuinfo` ; pour les applications HFT, l'espace virtuel est rarement le facteur limitant, mais le coût d'un page walk à 5 niveaux est un argument de plus pour éviter les TLB misses.

Un exemple de traduction permet de fixer les ordres de grandeur. Soit une adresse virtuelle `0x00007f2a3c4d5e6f`. En 4 niveaux, l'index PML4 est obtenu par `(adresse >> 39) & 0x1ff`, l'index PDPT par `(adresse >> 30) & 0x1ff`, l'index PD par `(adresse >> 21) & 0x1ff`, l'index PT par `(adresse >> 12) & 0x1ff`, et l'offset par `adresse & 0xfff`. Le registre `CR3` pointe vers la table PML4 du processus ; chaque table contient 512 entrées de 8 octets, soit 4 Ko. Pour une page de 4 Ko, il faut donc lire quatre entrées (PML4, PDPTE, PDE, PTE) avant de connaître l'adresse physique, puis lire la donnée : sans TLB ni caches de tables, un accès peut nécessiter jusqu'à cinq accès mémoire. Une table PML4 de 4 Ko couvre 512 × 512 × 512 × 4 Ko = 512 Go d'espace virtuel avec des pages de 4 Ko. Si une entrée PDE a le bit `PS` activé pour une page de 2 Mo, le niveau PTE n'est pas lu et l'offset utilise 21 bits ; le page walk s'arrête un niveau plus tôt, et une seule entrée TLB couvre alors 2 Mo. Pour une page de 1 Go, l'entrée PUD (PDPTE) a le bit `PS` et l'offset utilise 30 bits : le page walk s'arrête au niveau PUD sans lire le PD ni le PT, et la couverture par entrée TLB devient énorme. Le revers est la granularité : allouer une page de 1 Go exige 1 Go de mémoire physique contiguë, ce qui est difficile à obtenir après un démarrage prolongé sans réservation préalable.

**Grandes pages** :

| Taille | Niveau de feuille | Couverture par entrée TLB (ordre de grandeur) | Usage typique |
|---|---|---|---|
| 4 Ko | PTE | 4 Ko | Mémoire générale, petites allocations, pages partagées, fichiers |
| 2 Mo | PMD | 2 Mo | Grosses structures, parseurs, buffers, tas, piles de threads |
| 1 Go | PUD | 1 Go | Très gros buffers, mémoire partagée massive, bases en mémoire |

**Portée du TLB** : si le TLB de second niveau a ~2 000 entrées, la portée est d'environ **8 Mo en pages de 4 Ko**, mais de &#8776; **4 Go en pages de 2 Mo** (2 000 × 2 Mo), et de plusieurs To en pages de 1 Go (les entrées pour 1 Go sont moins nombreuses, par exemple ~16-64 selon CPU, mais chaque entrée couvre 1 Go). Attention : ces valeurs sont des ordres de grandeur, les TLB L1/L2 et les entrées pour pages géantes varient fortement selon Intel/AMD et la génération. Mesurez sur votre CPU.

**Portée réelle** : mélanger L1 dTLB (64 entrées), STLB (entrées partagées) et grosses pages. Un mélange de données chaudes (4 Ko) et de gros buffers (2 Mo) donne des régimes différents qu'un simple calcul ne remplace pas.

## 4.3 TLB miss, page walk et shootdowns

**TLB miss** : le CPU tente de trouver la traduction dans les caches de tables de pages (paging-structure caches) puis lance le page walker. Coût observé selon la localité des tables :

- Tables de pages chaudes dans L1/L2 : dizaines de cycles.
- Tables en L3 : plusieurs dizaines à ~100 cycles.
- Tables en DRAM : centaines de cycles.

Le coût ne se limite pas à l'accès : sur un accès aléatoire en DRAM, un TLB miss ajoute un ou plusieurs accès mémoire **en série** avant l'accès aux données. C'est pour cela qu'un parcours aléatoire sur un gros tableau souffre à la fois des cache misses et des TLB misses ; les pages géantes suppriment le second étage.

**TLB shootdowns** : modifier une table de pages qui est utilisée par un autre cœur (par exemple `munmap`, `mprotect`, `mremap`, `madvise` qui change le placement, changement de protection) nécessite d'invalider les entrées TLB correspondantes sur tous les cœurs concernés. Le noyau envoie des **IPI** (*Inter-Processor Interrupts*) aux cœurs qui ont le mm actif, ce qui provoque des interruptions et de la latence sur ces cœurs. En HFT :

- Évitez les `munmap`/`mprotect`/`mremap` sur des régions utilisées par des cœurs isolés en cours de fonctionnement.
- Pré-mappez et pré-touchez les régions ; utilisez des pools persistants plutôt que des allocations libérées/réallouées.
- Attention aux allocations de tas qui appellent `mmap`/`munmap` (grandes tailles, changement de seuil) : un allocateur qui rend des pages au système peut déclencher des shootdowns.
- Pour un processus mono-thread ou quand le mm n'est pas partagé, les shootdowns sont moins fréquents ; le noyau utilise des optimisations (`lazy TLB`, `tlb_flush_pending`) mais ne comptez pas sur elles sur un serveur multi-threads.

Le coût d'un shootdown ne se limite pas à l'invalidation elle-même. Le cœur qui modifie le mapping doit envoyer une IPI à chaque cœur qui exécute le même `mm`, attendre que ces cœurs aient désactivé les interruptions, invalidé l'entrée et acquitté, puis reprendre son travail. Le cœur cible voit son flux interrompu et exécute un gestionnaire court mais non nul ; s'il est en train de traiter un événement critique, la latence de cet événement augmente de quelques centaines de nanosecondes à quelques microsecondes selon la plateforme et la charge. Si les cœurs cibles sont isolés et hors ligne du point de vue de l'ordonnanceur, l'IPI arrive quand même : l'isolation n'empêche pas les interruptions de cohérence. Sur un processus qui alloue et libère de grands buffers en continu, les `munmap` et les retours de pages au système peuvent déclencher des shootdowns en rafale, produisant des pics corrélés sur tous les threads partageant le `mm`. Pour éviter cela, pré-mappez les régions, gardez les pools vivants, évitez les `madvise(MADV_DONTNEED)` sur les buffers critiques et séparez les processus si un composant doit modifier des mappings fréquemment. Vérifiez les shootdowns avec les tracepoints noyau (`tlb_flush`, `ipi_entry`, `ipi_exit` selon le noyau) et les compteurs de `perf` ; une augmentation soudaine du nombre d'IPI sur un cœur isolé est souvent le symptôme d'une allocation ou d'un `fork` dans un autre thread du même processus.

**PCID** (*Process-Context Identifier*) permet de conserver les entrées TLB d'un processus lors d'un basculement de contexte au lieu de tout vider ; **INVPCID** permet des invalidations ciblées. C'est une des raisons pour lesquelles KPTI (isolation des tables noyau/utilisateur) coûte moins sur les CPU modernes. Vérifiez `grep -o pcid /proc/cpuinfo | head` et l'état des mitigations.

## 4.4 Pages géantes : THP, hugetlbfs, 1 Go

Linux propose deux familles :

1. **Transparent Huge Pages (THP)** : le noyau tente automatiquement de regrouper des pages de 4 Ko en pages de 2 Mo. Modes globaux :
   - `always` : allocation transparente ; khugepaged replie des régions existantes ; compaction possible.
   - `madvise` : seules les régions marquées `MADV_HUGEPAGE` (ou alignées et adaptées) sont éligibles.
   - `never` : désactivé.
   `/sys/kernel/mm/transparent_hugepage/enabled` et `defrag` (`always`, `madvise`, `defer`, `defer+madvise`, `never`). `khugepaged` est un thread de fond qui scanne et replie les pages ; il peut créer des pauses et de la compaction mémoire.
2. **Huge TLB / hugetlbfs** : pages géantes **réservées explicitement** dans un pool noyau (`vm.nr_hugepages`, `vm.nr_overcommit_hugepages`, `HugePages_Total/Free`) et mappées via `mmap(..., MAP_HUGETLB | MAP_HUGE_2MB ...)` ou hugetlbfs. Avantage : pas de compaction à la demande, pages préexistantes, placement NUMA contrôlable. Inconvénient : dimensionnement statique/overcommit, épuisement du pool, fragmentation, gestion plus manuelle.

**THP : pièges de latence.** Un `MADV_HUGEPAGE` au démarrage ne garantit pas que la page sera allouée en 2 Mo si la mémoire est fragmentée ou sous pression : le noyau peut tenter une **compaction** pour créer un bloc contigu, ce qui coûte du temps et peut bloquer. `khugepaged` peut promouvoir des pages plus tard et générer des pauses. `always` + `defrag=madvise` (mode courant) limite les risques mais réintroduit de la variabilité. Pour un système HFT, on préfère souvent :

- démarrer avec une **faible fragmentation** (pas de mémoire anormalement saturée) et dimensionner les pools ;
- réserver les pages géantes au boot (`nr_hugepages`), les pré-toucher et les mlocker ;
- éviter les cycles d'allocation/libération dans le hot path ;
- mesurer `compact_stall`, `thp_fault_alloc`, `thp_collapse_alloc` dans `/proc/vmstat`.

**Pages de 1 Go** (`MAP_HUGE_1GB`) : réservées via le pool (ou au boot), nécessitent un support CPU (`pdpe1gb` dans `/proc/cpuinfo`) et un noyau configuré (`CONFIG_HUGETLB_PAGE`), et une mémoire physiquement contiguë d'un Go. Elles éliminent quasi entièrement le TLB miss pour un très gros buffer, au prix d'une allocation grossière (1 Go minimum) et d'un pool à dimensionner. Utiles pour les buffers de market data en cache, pas pour de petits objets.

La différence de comportement entre THP et hugetlbfs vient du moment où l'allocation a lieu et de qui la contrôle. En THP, le défaut de page sur une région marquée est traité par le noyau au fil de l'eau : il cherche un bloc de 2 Mo libre ou tente d'en créer un par compaction (*compaction* déplace des pages existantes pour former un bloc contigu), ce qui peut prendre du temps et créer une latence imprévisible au moment du premier accès. En parallèle, `khugepaged` scanne périodiquement les régions éligibles et tente de replier des pages de 4 Ko en une page de 2 Mo ; ce thread de fond peut consommer du CPU et générer des copies, et son activité dépend de la fragmentation et des réglages. Avec hugetlbfs, les pages de 2 Mo sont réservées à l'avance dans le pool global ; un `mmap` échoue ou réussit immédiatement selon la disponibilité, et le premier accès ne déclenche pas de compaction. En revanche, le pool est statique : s'il est mal dimensionné, l'application manque de mémoire alors que la RAM système est libre, et les pages libérées ne sont pas immédiatement réutilisables pour d'autres tailles. En production, on réserve le pool au démarrage, on le répartit par nœud NUMA et on le surveille (`HugePages_Free`, `nr_overcommit_hugepages`). Si vous utilisez THP, restez en mode `madvise` avec `MADV_HUGEPAGE` sur les régions réellement bénéficiaires, évitez `always` sur toute la mémoire et pré-touchez avant la phase critique.

**Huge pages et NUMA** : les pages géantes doivent être allouées sur le bon nœud. Le pool global peut être réparti entre nœuds (`/sys/devices/system/node/node*/hugepages/`), et les politiques de mémoire (`mbind`, `set_mempolicy`, Module 5) s'appliquent à l'allocation. Vérifiez `numastat -m` pour la répartition des HugePages par nœud : une page géante sur le mauvais nœud coûte plus cher qu'une petite page locale.

**Fork, COW et mlock** : un fork du processus peut transformer des pages privées en copies sur écriture (COW), provoquer des défauts de page et dupliquer les mappings ; en HFT, on évite `fork` après le démarrage (y compris pour les workers/relais). `mlock`/`mlockall` empêchent le swap et le reclaim mais doivent être dimensionnés (`RLIMIT_MEMLOCK`, `systemd` `LimitMEMLOCK=infinity`). Les pages géantes THP peuvent se scinder en 4 Ko lors de modifications (`mprotect`, `munmap` partiel) et créer des TLB shootdowns.

**`MADV_COLLAPSE`** (Linux 6.1+) : demander explicitement le repliement d'une région en huge page à la place d'attendre `khugepaged`, avec un coût synchrone. Utile pour « chauffer » les huge pages au démarrage, pas sur le hot path.

**Files mappées et page cache** : un fichier mappé avec `mmap` est composé de pages de 4 Ko (ou de pages géantes via hugetlbfs) ; le page cache peut être expulsé sous pression, `mlock` les retient, `MAP_POPULATE` précharge. Voir Module 5.

## 4.5 Diagnostic et mesure

Outils et fichiers :

```bash
grep -E 'Huge|AnonHuge' /proc/meminfo
cat /sys/kernel/mm/transparent_hugepage/enabled
cat /sys/kernel/mm/transparent_hugepage/defrag
cat /proc/sys/vm/nr_hugepages
ls /sys/kernel/mm/hugepages/
grep -i huge /sys/devices/system/node/node*/meminfo
cat /proc/vmstat | grep -E 'thp_|compact|pgfault|pgmajfault'
cat /sys/kernel/mm/transparent_hugepage/khugepaged/pages_collapsed 2>/dev/null
cat /sys/kernel/debug/khugepaged/stats 2>/dev/null
```

Par processus :

```bash
grep -E 'Vm|Hugetlb|Rss|AnonHuge' /proc/$$/smaps_rollup
grep -i -A2 'AnonHugePages' /proc/$$/smaps_rollup
```

Compteurs `perf` (noms variables selon Intel/AMD) :

```bash
perf stat -e dTLB-loads,dTLB-load-misses,DTLB_LOAD_MISSES.WALK_PENDING,\
dtlb_load_misses.walk_completed,dtlb_load_misses.miss_causes_a_walk \
taskset -c 4 ./bench
perf list | grep -i -E 'tlb|walk|page' | head -40
```

Pour un test contrôlé, mesurez la latence d'un **parcours de pointeurs** sur des régions de taille croissante (par exemple 8 Mo, 64 Mo, 1 Go) en 4 Ko, 2 Mo THP et 2 Mo hugetlbfs/1 Go. Le nombre d'accès aléatoires se traduit directement en comparaison TLB/cache.

## 4.6 TP 3 — TLB : 4 Ko, 2 Mo et 1 Go

**Objectif** : mesurer l'effet des pages géantes sur un parcours aléatoire en mémoire, puis vérifier la répartition NUMA.

**Préparation** : vérifiez le support.

```bash
lscpu | grep -i -E 'la57|pdpe1gb'
grep -o -E 'pdpe1gb|pse|pcid' /proc/cpuinfo | sort -u
cat /proc/meminfo | grep -i huge
```

**Étape 1 — Parcours aléatoire.** Écrivez un programme qui alloue un tableau de $N$ entrées de 64 octets (pour que chaque accès touche une ligne distincte), crée une permutation aléatoire (cycle de permutation), puis effectue $K$ accès suivis dans cet ordre. Mesurez les cycles par accès avec `rdtscp`. Testez $N$ correspondant à environ 8 Mo, 64 Mo et 512 Mo.

```cpp
// Extrait : construction d'un cycle de permutation sur un buffer d'entrées de 64 octets
struct Entry { uint64_t next; uint64_t pad[7]; };
std::vector<Entry> mem(n);
std::vector<size_t> order(n);
std::iota(order.begin(), order.end(), 0);
std::shuffle(order.begin(), order.end(), rng);
for (size_t i = 0; i < n; ++i) mem[order[i]].next = order[(i + 1) % n];
// Boucle de mesure : suivre next pendant K itérations, empêcher l'optimisation
```

**Étape 2 — 4 Ko vs THP.** Ajoutez `madvise(ptr, size, MADV_HUGEPAGE)` (et vérifiez que THP est en `madvise` ou `always`), puis comparez les cycles par accès et les compteurs `dTLB-load-misses`. Vérifiez dans `/proc/<pid>/smaps_rollup` la part d'`AnonHugePages`.

**Étape 3 — Hugetlbfs explicite.** Réservez des pages 2 Mo :

```bash
# machine de test uniquement ; dimensionnez selon vos besoins
echo 512 | sudo tee /sys/kernel/mm/hugepages/hugepages-2048kB/nr_hugepages
grep -i huge /proc/meminfo
```

Adaptez le programme pour mapper avec `mmap(nullptr, size, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS|MAP_HUGETLB|MAP_HUGE_2MB, -1, 0)`, puis `MAP_POPULATE` ou un toucher explicite avant la mesure. Vérifiez `HugetlbPages` dans `smaps_rollup` et comparez les cycles par accès.

**Étape 4 — NUMA.** Si la machine a plusieurs nœuds, lancez le programme avec `numactl --membind=0 --cpunodebind=0`, puis avec `--membind=1 --cpunodebind=0` (accès distant). Comparez latence et `numastat`. Regardez les pages géantes par nœud :

```bash
numactl -H
numastat -m
grep -H hugepages /sys/devices/system/node/node*/meminfo
```

**Résultat attendu** : à 4 Ko, la latence par accès augmente fortement avec la taille (TLB et cache), et les `dTLB-load-misses` explosent. En 2 Mo, la latence est plus basse et plus stable sur les grandes régions ; en 1 Go, pour les très gros buffers, la pagination disparaît pratiquement. En accès distant NUMA, ajoutez la pénalité inter-socket.

**Critères de réussite** : vous avez mesuré les trois tailles de pages, vérifié l'usage réel des huge pages (`smaps_rollup`, `/proc/meminfo`), observé les compteurs TLB et identifié le coût d'un accès distant.

### Programme complet prêt à copier

Ce programme construit un cycle de permutation sur un tableau d'entrées de 64 octets, touche toutes les pages pour les rendre résidentes, puis mesure les cycles par accès avec `rdtscp`. Le second argument `thp` demande des transparent huge pages avec `madvise(MADV_HUGEPAGE)`.

```c
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <x86intrin.h>

typedef struct {
    size_t next;
    uint64_t pad[7];
} Entry;

static uint64_t next_rand(uint64_t *s) {
    *s = *s * 6364136223846793005ULL + 1;
    return *s >> 33;
}

int main(int argc, char **argv) {
    size_t mb = argc > 1 ? strtoul(argv[1], NULL, 10) : 64;
    int thp = argc > 2 && argv[2][0] == 't';
    size_t bytes = mb << 20;
    size_t n = bytes / sizeof(Entry);
    if (n < 2) n = 2;

    Entry *mem = mmap(NULL, n * sizeof(Entry), PROT_READ | PROT_WRITE,
                      MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (mem == MAP_FAILED) { perror("mmap"); return 1; }
    if (thp && madvise(mem, n * sizeof(Entry), MADV_HUGEPAGE) != 0)
        perror("madvise");

    size_t *order = malloc(n * sizeof(*order));
    if (!order) { perror("malloc"); return 1; }
    for (size_t i = 0; i < n; i++) order[i] = i;
    uint64_t seed = 42;
    for (size_t i = n - 1; i > 0; i--) {
        size_t j = next_rand(&seed) % (i + 1);
        size_t tmp = order[i]; order[i] = order[j]; order[j] = tmp;
    }
    for (size_t i = 0; i < n; i++)
        mem[order[i]].next = order[(i + 1) % n];

    for (size_t i = 0; i < n; i += 64) (void)mem[order[i]].next;

    size_t idx = order[0];
    uint64_t acc = 0;
    const uint64_t steps = 20000000ULL;
    unsigned aux;
    uint64_t t0 = __rdtscp(&aux);
    for (uint64_t i = 0; i < steps; i++) {
        idx = mem[idx].next;
        acc += idx;
    }
    uint64_t t1 = __rdtscp(&aux);
    printf("taille=%zu Mo mode=%s cycles/acces=%.2f checksum=%llu\n",
           mb, thp ? "thp" : "4k",
           (double)(t1 - t0) / (double)steps, (unsigned long long)acc);
    munmap(mem, n * sizeof(Entry));
    free(order);
    return 0;
}
```

Compilez et comparez les tailles et les modes :

```bash
gcc -O2 -Wall -Wextra -o /tmp/tlb_bench /tmp/tlb_bench.c
for mb in 8 64 512; do
  /tmp/tlb_bench "$mb"
  /tmp/tlb_bench "$mb" thp
done
perf stat -e cycles,instructions,dTLB-loads,dTLB-load-misses,LLC-load-misses \
  taskset -c 2 /tmp/tlb_bench 512
```

Sur une machine où THP est disponible, `thp` réduit généralement les `dTLB-load-misses` et la latence sur les grands buffers. Vérifiez la résidence réelle dans `/proc/<pid>/smaps_rollup` (lancez le programme avec un `sleep` ou une pause si nécessaire) et les compteurs `thp_fault_alloc` dans `/proc/vmstat`. Pour tester hugetlbfs explicite, adaptez le `mmap` avec `MAP_HUGETLB | MAP_HUGE_2MB` et vérifiez `HugetlbPages` dans `smaps_rollup`.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Aucune huge page allouée | `nr_hugepages` à 0, fragmentation, pool épuisé | Réserver au boot, augmenter le pool, vérifier `HugePages_Free` et `nr_overcommit_hugepages` |
| THP non utilisé | Mode `never`, région non alignée, `MADV_HUGEPAGE` absent | Vérifier `enabled`, aligner, `madvise`, ou utiliser hugetlbfs |
| `mmap` hugetlb échoue (ENOMEM) | Pool vide, taille non multiple de 2 Mo, nœud sans pages | Vérifier le pool/overcommit, la taille, les pages par nœud |
| Pics de latence pendant la mesure | Compaction/khugepaged, IRQ, migration | Pré-toucher, `MADV_COLLAPSE` ou pool explicite, isoler (Module 6) |
| TLB non concluant | Trop petit ou trop grand buffer, accès séquentiel | Utiliser un parcours aléatoire, couvrir un nombre de pages >> TLB |
| Impossible d'augmenter `nr_hugepages` | Mémoire fragmentée | Réserver tôt au boot, défragmenter, redémarrer avec paramètre de boot |

## 4.7 Vérifiez votre compréhension

1. Pourquoi un TLB miss sur un gros parcours aléatoire coûte-t-il plus qu'un simple accès cache manqué ?
2. Qu'est-ce qu'un TLB shootdown et comment un HFT peut-il en provoquer involontairement ?
3. Quelle est la différence pratique entre THP et hugetlbfs en termes de latence et de prévisibilité ?
4. Pourquoi une page géante allouée sur le mauvais nœud NUMA peut-elle être contre-productive ?
5. Que fait `MADV_COLLAPSE` et pourquoi ne faut-il pas l'appeler sur le chemin critique ?
6. Comment vérifier qu'une région utilise réellement des pages géantes ?

**Éléments de réponse**

1. Parce qu'avant de charger la donnée, le CPU doit parcourir les niveaux de tables de pages pour retrouver la traduction :
    - Si les tables ne sont pas en cache, ces accès s'ajoutent en série au chargement de la donnée.

2. Une invalidation de traduction sur tous les cœurs (IPI) déclenchée par une modification de tables de pages (`munmap`, `mprotect`, `mremap`, changement de mapping)
    - Elle peut venir d'allocations/libérations, de forks, de protections modifiées ou d'appels `madvise`/`mprotect` dans le hot path.

3. THP est automatique/transparent mais peut dépendre de la compaction, de khugepaged et de la fragmentation, ce qui crée de la variabilité :
    - Hugetlbfs utilise un pool pré-réservé, plus déterministe mais à dimensionner et à gérer (épuisement, NUMA, overcommit).

4. Parce que la page géante ne réduit pas la latence NUMA : un accès distant sur une page de 2 Mo reste distant, avec en plus une granularité de migration/allocation grossière et un risque de monopoliser de la mémoire distante.

5. Il demande au noyau de replier immédiatement une région en huge page, ce qui peut coûter cher (copie, compaction) :
    - À faire au démarrage ou hors chemin critique.

6. En lisant `smaps_rollup` (`AnonHugePages`, `HugetlbPages`), `/proc/meminfo`, les compteurs `perf` de TLB/page walks et les statistiques `vmstat` (`thp_*`).


> **À retenir**
> - Le TLB est un cache de traductions ; sa portée en 4 Ko est petite (quelques Mo), d'où l'intérêt des **pages de 2 Mo et 1 Go**.
> - Un **TLB miss** ajoute un page walk en série, potentiellement des centaines de cycles ; un **shootdown** ajoute des IPI sur d'autres cœurs.
> - **Pré-réservez, pré-touchez, mlockez** ; évitez les changements de mapping et les cycles allocation/libération sur le hot path.
> - **Mesurez** avec `perf` et `smaps_rollup` : le nom des compteurs et les tailles de TLB varient selon le CPU.
