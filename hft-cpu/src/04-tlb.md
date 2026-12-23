# Module 4 — TLB, pagination et huge pages

> **Objectifs**
>
> - Décrire la traduction d'adresse virtuelle → physique sur x86-64 : niveaux de tables, rôles de chaque niveau, rôle du TLB et du *page walker*.
> - Calculer et interpréter la portée du TLB (*TLB reach*) et les coûts d'un TLB miss.
> - Choisir entre pages de 4 Ko, 2 Mo (THP ou hugetlbfs) et 1 Go selon l'usage, mesurer leur effet.
> - Éviter les pièges : compaction/khugepaged, fragmentation, épuisement du pool, shootdowns TLB, fork/COW, politiques NUMA.
> - Diagnostiquer un coût de pagination avec `perf` et `smaps_rollup`.

**Durée** : 4 h · **Prérequis** : Modules 1-3 · **TP associé** : TP 3.

## 4.1 Pourquoi la pagination coûte

Chaque accès mémoire dans un programme utilise une **adresse virtuelle**. Le CPU doit la traduire en adresse physique (ou en adresse de machine physique) avant de lire le cache ou la DRAM. La traduction se fait grâce aux **tables de pages**, maintenues par le noyau, et accélérée par un cache matériel : le **TLB** (*Translation Lookaside Buffer*).

Sans TLB, chaque accès mémoire coûterait plusieurs accès mémoire supplémentaires pour lire les tables de pages : c'est prohibitif. Le TLB stocke les traductions récentes ; quand une traduction manque, le **page walker** matériel parcourt les niveaux de tables (4 ou 5 sur x86-64) jusqu'à la feuille, et remplit le TLB (sauf si la page est absente). Un *page walk* coûte typiquement **plusieurs dizaines de cycles si les tables sont en cache, plusieurs centaines si elles sont en DRAM**. Sur le chemin critique, un TLB miss peut coûter plus cher qu'un accès cache raté.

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

1. Parce qu'avant de charger la donnée, le CPU doit parcourir les niveaux de tables de pages pour retrouver la traduction ; si les tables ne sont pas en cache, ces accès s'ajoutent en série au chargement de la donnée.
2. Une invalidation de traduction sur tous les cœurs (IPI) déclenchée par une modification de tables de pages (`munmap`, `mprotect`, `mremap`, changement de mapping) ; elle peut venir d'allocations/libérations, de forks, de protections modifiées ou d'appels `madvise`/`mprotect` dans le hot path.
3. THP est automatique/transparent mais peut dépendre de la compaction, de khugepaged et de la fragmentation, ce qui crée de la variabilité ; hugetlbfs utilise un pool pré-réservé, plus déterministe mais à dimensionner et à gérer (épuisement, NUMA, overcommit).
4. Parce que la page géante ne réduit pas la latence NUMA : un accès distant sur une page de 2 Mo reste distant, avec en plus une granularité de migration/allocation grossière et un risque de monopoliser de la mémoire distante.
5. Il demande au noyau de replier immédiatement une région en huge page, ce qui peut coûter cher (copie, compaction) ; à faire au démarrage ou hors chemin critique.
6. En lisant `smaps_rollup` (`AnonHugePages`, `HugetlbPages`), `/proc/meminfo`, les compteurs `perf` de TLB/page walks et les statistiques `vmstat` (`thp_*`).

> **À retenir**
> - Le TLB est un cache de traductions ; sa portée en 4 Ko est petite (quelques Mo), d'où l'intérêt des **pages de 2 Mo et 1 Go**.
> - Un **TLB miss** ajoute un page walk en série, potentiellement des centaines de cycles ; un **shootdown** ajoute des IPI sur d'autres cœurs.
> - **Pré-réservez, pré-touchez, mlockez** ; évitez les changements de mapping et les cycles allocation/libération sur le hot path.
> - **Mesurez** avec `perf` et `smaps_rollup` : le nom des compteurs et les tailles de TLB varient selon le CPU.
