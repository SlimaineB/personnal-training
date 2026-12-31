# Module 3 — Allocateurs, fragmentation, THP et hugetlbfs

> [← Module 2](03-module-2-page-cache-mmap.md) · [Index](README.md) · [Module 4 →](05-module-4-cgroups-v2.md)

## 📖 Leçon du jour

Tu vas apprendre pourquoi un programme qui a **libéré** de la mémoire affiche encore un RSS élevé, pourquoi `malloc` n'est pas un appel système, et pourquoi le noyau peut refuser une page de 2 Mio alors que `MemAvailable` affiche plusieurs gibioctets. Au menu : arènes glibc, rétention, trois formes de fragmentation, `buddyinfo`, THP, hugetlbfs et compaction.

**Durée** : 4 h · **TP associé** : TP 3 (fragmentation, THP, hugetlbfs).

---

## 🧺 L'analogie du prof : le placard et les valises

Tu ranges des affaires dans un **placard** (la RAM) :

- L'**allocation interne** : chaque boîte a une taille standard (32, 64, 128 litres…). Une chaussette dans une boîte de 32 litres laisse 31,9 litres vides. C'est la **fragmentation interne**.
- L'**allocation externe** : il reste 100 litres dans le placard, mais répartis en 25 trous de 4 litres. Tu ne peux pas y mettre une valise de 20 litres. C'est la **fragmentation externe** (dans l'allocateur utilisateur ou dans les arènes).
- La **fragmentation physique** : le noyau, lui, a besoin de **plages contiguës** de 2 Mio pour une THP ou une hugetlb. Même s'il reste 3 Gio libres dans le buddy, s'ils sont éparpillés en pages de 4 Kio, il n'y a pas de bloc de 2 Mio contigu. Le noyau tente alors de **déménager** des pages mobiles pour fabriquer un bloc : c'est la **compaction**.

Le demenageur (l'allocateur) peut aussi **garder des cartons vides** dans l'entrée parce qu'il pense qu'il en aura besoin bientôt : c'est la mémoire **retenue** par l'allocateur (RSS haut alors que l'application a libéré).

---

## 3.1 Le chemin d'une allocation en espace utilisateur

`malloc(size)` dans glibc **ne fait pas toujours un appel système**. Il sert la demande depuis un cache ou une arène, et n'agrandit le tas ou ne mappe la mémoire que quand c'est nécessaire.

### Trois `malloc` très différents

| Demande | Chemin typique | Ce qui est réellement consommé | Après `free()` |
|---|---|---|---|
| `malloc(24)` | chunk dans le tas (`brk`) ou le `tcache` du thread | chunk minimal d'environ 32 octets (en-tête + alignement) ; plusieurs tiennent dans une page de 4 Kio | le bloc reste dans le `tcache`/les bins ; la page reste mappée et souvent résidente |
| `malloc(4096)` | chunk dans le tas ou une arène secondaire ; seuil `M_MMAP_THRESHOLD` (souvent 128 Kio) non atteint | ≈ 4 Kio + en-tête, arrondis ; résidente au premier `memset` | recyclé pour une demande future ; le RSS ne baisse pas forcément |
| `malloc(4 Mio)` | au-delà du seuil, glibc appelle `mmap()` anonyme privé | une VMA dédiée ; pages non résidentes avant le toucher | `munmap()` : les pages retournent au noyau, le RSS baisse |

### Dans les entrailles de glibc (`ptmalloc2`)

- Un bloc `malloc(n)` est un **chunk** : en-tête de 8 ou 16 octets (taille du chunk précédent + taille courante + drapeaux), taille arrondie à un multiple de 16 octets sur x86-64. Un `malloc(24)` occupe un chunk de 32 octets, soit 24 octets utiles : c'est déjà de la fragmentation interne.
- Les libérations récentes vont dans le **tcache** par thread (sans verrou, nombre borné par classe). Au-delà, elles passent par les **fastbins** (petites tailles), les **smallbins** triées, l'**unsorted bin** en attente de classement, ou les **largebins**.
- Un chunk libre adjacent est fusionné avec ses voisins (*coalescing*) quand il sort du tcache : cela limite la fragmentation externe, sans l'éliminer.
- Le **tas principal** grandit par `brk()`/`sbrk()` et ne rend au noyau que si le bloc libre en haut du tas dépasse `M_TRIM_THRESHOLD` (128 Kio par défaut). Les trous restent mappés et comptés dans le RSS s'ils ont été touchés.
- Les **arènes secondaires** sont créées pour réduire la contention entre threads : chacune réserve un grand segment par `mmap()` (heaps de 64 Mio sur 64 bits, jusqu'à 8 × nombre de CPU par défaut, plafonné par `MALLOC_ARENA_MAX`). Un programme multi-thread qui libère une grosse rafale peut donc garder un RSS élevé alors que ses structures vivantes sont petites : les pages libres sont dispersées dans plusieurs arènes et dans les tcache.

**Variables utiles** : `MALLOC_ARENA_MAX`, `MALLOC_MMAP_THRESHOLD_`, `MALLOC_TRIM_THRESHOLD_`, et les fonctions `malloc_stats()`, `malloc_info()`, `malloc_trim(0)`.

### Allocateurs alternatifs

| Allocateur | Idée | Points d'attention |
|---|---|---|
| **jemalloc** | arènes, classes de taille, extents, caches par thread, décroissance (`dirty_decay_ms`, `muzzy_decay_ms`) | statistiques riches (`stats.arenas`, `stats.resident`) ; mémoire retenue configurable ; `fork()` |
| **tcmalloc** | caches par thread, table centrale, tas de pages, retour périodique | bonne scalabilité ; mémoire retenue |
| **mimalloc** | segments, listes libres locales | léger, rapide ; comportement à valider |
| **pools pré-alloués** | l'application gère elle-même ses blocs | déterministe, zéro fragmentation dynamique dans le hot path ; dimensionnement fixe |

> ⚠️ **Piège** : un RSS qui reste haut après un pic n'est pas forcément une fuite. Test utile : `malloc_trim(0)`, ou plafonner `MALLOC_ARENA_MAX=1`, ou regarder les statistiques de l'allocateur. Si le RSS baisse, c'était de la **rétention**. S'il continue de croître linéairement avec le nombre d'objets vivants, c'est une fuite.

**Slab noyau** : le noyau alloue ses objets (descripteurs de fichiers, dentry, inode, sockets, `struct file`…) via des **slab caches**, visibles dans `/proc/slabinfo` et `/proc/meminfo` (`Slab`, `SReclaimable`, `SUnreclaim`). Une partie est récupérable (dentries, inodes), une autre ne l'est pas. Une croissance de `SUnreclaim` (par exemple `kmalloc-*`, `task_struct`, `files_cache`, objets réseau) peut expliquer une mémoire noyau non attribuée aux processus. En cgroup v2, les allocations slab qui portent le drapeau `SLAB_ACCOUNT` sont facturées au cgroup et apparaissent dans `memory.stat` sous `slab`, `slab_reclaimable`, `slab_unreclaimable`, et les sockets sous `sock`.

---

## 3.2 Fragmentation : trois niveaux

| Type | Où elle se produit | Comment l'observer | Ce qu'elle cause | Remède possible |
|---|---|---|---|---|
| **Interne** | dans un bloc alloué (arrondi, en-tête, classes de taille, slab) | comparer taille demandée et taille réellement consommée (`malloc_usable_size`, `malloc_info`, surcoût des slabs) | surconsommation proportionnelle, jamais nulle | classes plus fines, moins d'en-têtes, pools adaptés |
| **Externe (allocateur)** | dans le tas/les arènes : blocs libres morcelés | `malloc_info`, `mallinfo2`, profils jemalloc/tcmalloc ; RSS élevé avec peu d'objets vivants | une demande plus grande ne trouve pas de bloc libre alors que le total libre suffit | meilleur allocateur, compaction applicative, blocs homogènes |
| **Physique (noyau)** | dans les zones NUMA : pas de plages contiguës de l'ordre demandé | `/proc/buddyinfo`, `/proc/pagetypeinfo`, `compact_stall`/`compact_fail` | échec ou lenteur des allocations de grandes pages (THP, hugetlb, gros buffers) | réserver tôt, compacter, limiter la dispersion des pages non déplaçables |

📐 **[Schéma : arènes, rétention, fragmentation et ordres du buddy](diagrams/allocateurs-fragmentation.svg)**

### Lire `/proc/buddyinfo` et `/proc/pagetypeinfo`

```text
Node 0, zone   Normal   12   10   14   21   19    9    5    3    2    1    0
```

Chaque colonne est un **ordre** du buddy allocator : ordre 0 = 1 page (4 Kio), ordre 1 = 2 pages (8 Kio), …, ordre 9 = 512 pages = **2 Mio**, ordre 10 = 4 Mio, etc. Le nombre indique combien de blocs libres de cet ordre existent dans la zone.

**Exemple chiffré** : beaucoup de blocs d'ordre 0 et presque aucun d'ordre 9 signifie que la mémoire libre est **morcelée** : il peut rester 3 Gio libres, mais aucune plage de 2 Mio contiguë. Une allocation de THP déclenche alors la **compaction** : le noyau déplace des pages **mobiles** (anon, page cache) pour fabriquer un bloc d'ordre 9. Les pages **non déplaçables** (slab noyau, hugetlb, tables de pages, certains buffers) ne peuvent pas être déplacées et limitent la compaction.

**Coût de la compaction** : elle consomme du CPU, peut bloquer l'allocateur (`compact_stall`), échouer (`compact_fail`) et créer des pics de latence. Un système qui compacte en permanence a un problème de fragmentation ou d'ordre d'allocation.

---

## 3.3 THP, hugetlbfs et compaction

Deux mécanismes de « grandes pages », à ne surtout pas confondre :

| Critère | **THP** (transparent huge pages) | **HugeTLB / hugetlbfs** |
|---|---|---|
| Qui déclenche l'allocation ? | le noyau, automatiquement au page fault ou par `khugepaged`, selon `enabled`/`defrag` | l'application ou l'administrateur, explicitement (`MAP_HUGETLB` ou fichier hugetlbfs) |
| Réservation préalable | aucune ; le noyau tente d'allouer ou de compacter à la demande | pool pré-réservé (`nr_hugepages`), souvent au boot ; pas de compaction à la demande |
| Comportement si fragmenté | compaction possible, puis **repli silencieux** sur des pages de 4 Kio (`thp_fault_fallback`) | **échec immédiat** (`ENOMEM`) si le pool est vide, ou recours à `nr_overcommit_hugepages` |
| Granularité et gaspillage | 2 Mio par défaut (ou tailles mTHP) ; une VMA peu utilisée peut gaspiller | 2 Mio ou 1 Gio ; pool à budget fixe, gaspillage visible |
| Latence | variable : succès rapide ou compaction coûteuse | déterministe à l'accès, mais réservation contraignante |
| Comptabilité | `AnonHugePages`, `ShmemHugePages`, `thp_fault_alloc`, `thp_fault_fallback` ; dans `anon`/`shmem` | `HugePages_Total/Free/Rsvd/Surp`, `HugetlbPages` dans `smaps_rollup`, compteur `hugetlb` du cgroup |
| Bon usage | grands tableaux anonymes ou shmem, bénéfice TLB, tolérance au best-effort | bases de données, market data, charges exigeant des pages garanties et contiguës, dimensionnement statique |

### Modes THP

```bash
cat /sys/kernel/mm/transparent_hugepage/enabled
# [always] madvise never
cat /sys/kernel/mm/transparent_hugepage/defrag
# [always] defer defer+madvise madvise never
cat /sys/kernel/mm/transparent_hugepage/khugepaged/pages_collapsed
```

- `enabled=always` : le noyau tente des THP pour tous les mappings anonymes éligibles ; repli possible en 4 Kio.
- `enabled=madvise` : seules les VMA marquées `MADV_HUGEPAGE` y ont droit. C'est le mode recommandé sur beaucoup de serveurs (prévisible).
- `enabled=never` : aucune THP anonyme (mais SHMEM THP a son propre réglage `shmem_enabled`).
- `defrag` : `always` peut bloquer dans la compaction ; `defer` évite de bloquer (mais peut échouer) ; `madvise` ne compacte que pour les VMA marquées.

**Bénéfice attendu** : diviser le nombre de défauts de page et d'entrées TLB par jusqu'à 512 pour les zones concernées. **Risque** : gaspillage (une THP de 2 Mio même si 4 Kio sont utilisés), pics de compaction, et fragmentation accrue pour les autres allocations.

### HugeTLB en pratique

```bash
cat /proc/sys/vm/nr_hugepages
grep -i huge /proc/meminfo
grep -i huge /sys/devices/system/node/node*/meminfo
```

- Réserver un pool **tôt** (au boot, via `hugepages=` ou `sysctl vm.nr_hugepages=…`) : à chaud, la réservation peut échouer si la mémoire est fragmentée.
- Le pool est **par nœud NUMA** ; une page hugetlb allouée sur le nœud distant reste distante (latence).
- Un cgroup a un contrôleur `hugetlb.<taille>.max`/`.rsvd` pour limiter son usage du pool.
- `mmap(MAP_HUGETLB)` sur un pool vide → `ENOMEM`. `HugePages_Surp` indique un dépassement via `nr_overcommit_hugepages`.

**Rollback d'une modification de THP** (laboratoire) :

```bash
# noter l'état initial
cat /sys/kernel/mm/transparent_hugepage/enabled
# test : passer en madvise
echo madvise | sudo tee /sys/kernel/mm/transparent_hugepage/enabled
# retour : réécrire le mode initial (ex. always)
echo always | sudo tee /sys/kernel/mm/transparent_hugepage/enabled
```

> ⚠️ **Piège** : ne demande jamais `echo never` en production sans mesure ; les performances peuvent chuter (défauts de page × 512, pression TLB). Et ne réserve pas un pool hugetlb « au cas où » : ces pages sont **soustraites** au reste du système et ne sont pas récupérables.

---

## 3.4 TP 3 — Fragmentation, THP et hugetlbfs

**Objectif** : observer les trois fragmentations, comparer THP et hugetlb, lire `buddyinfo` et les compteurs de compaction.

### Étapes guidées

1. **Fragmenter le buddy** : allouer un grand nombre de blocs de 4 Kio (ou de petites pages), en libérer un sur deux, puis lire `/proc/buddyinfo` et `/proc/pagetypeinfo`. Observer la raréfaction des ordres élevés alors que la mémoire libre totale reste importante.
2. **Tenter une allocation contiguë** : `mmap` anonyme de 256 Mio avec `MADV_HUGEPAGE`, ou `mmap(MAP_HUGETLB)`. Comparer `AnonHugePages`, `HugetlbPages`, `thp_fault_alloc`, `thp_fault_fallback`, `compact_stall`, `compact_fail`.
3. **Hugetlbfs** : si `nr_hugepages=0`, `mmap(MAP_HUGETLB)` échoue (`ENOMEM`). Réserver `echo 128 | sudo tee /proc/sys/vm/nr_hugepages`, relancer, vérifier `HugePages_Free`, `HugetlbPages` dans `smaps_rollup`. **Rollback** : `echo 0 | sudo tee /proc/sys/vm/nr_hugepages` (une fois les mappings libérés).
4. **Défauts de page** : comparer `minflt` entre un parcours sans THP et avec THP (via `/usr/bin/time -v` ou `perf stat`).

### Tableau d'observations attendu

| Mesure | Mode normal (4 Kio) | Mode `huge` (`MADV_HUGEPAGE`) | Attendu / interprétation |
|---|---|---|---|
| Pic RSS (`time -v`) | ≈ 768 Mio si toutes les phases réussissent | ≈ 768 Mio | une THP ne réduit pas le RSS ; elle change la granularité |
| Défauts mineurs | plusieurs centaines de milliers | divisés par jusqu'à 512 pour la partie THP | un repli (`thp_fault_fallback`) annule le gain |
| `AnonHugePages` | proche de 0 en `madvise` non annoté | > 0, idéalement proche de 256 Mio | si 0 malgré `MADV_HUGEPAGE`, vérifier `enabled`, alignement, fragmentation |
| `HugetlbPages` | 0 | 0 (sauf mapping `MAP_HUGETLB`) | ne pas confondre avec `AnonHugePages` |
| `thp_fault_alloc` / `thp_fault_fallback` | 0 en `madvise` | `alloc` élevé ; `fallback` idéalement faible | `fallback` élevé = compaction ou fragmentation |
| `compact_stall` / `compact_fail` | 0 | peuvent augmenter si la mémoire est fragmentée | un pic de latence pendant les défauts s'explique ici |
| `HugePages_Total/Free` | 0 / 0 | 0 / 0 sans pool hugetlb | après `nr_hugepages=128`, `Total=128`, `Free` baisse à l'usage |

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `HugePages_Total` ne monte pas | mémoire fragmentée, pool demandé trop grand | réserver tôt au boot, réduire, redémarrer |
| THP jamais utilisé | mode `never`, région non éligible, alignement | `madvise` + `MADV_HUGEPAGE`, aligner, vérifier `smaps_rollup` |
| `mmap(MAP_HUGETLB)` échoue | pool vide, taille non multiple, nœud sans pages | vérifier `numactl`, réservation par nœud, taille |
| `mlockall` échoue | `RLIMIT_MEMLOCK`/capability | ajuster la limite/capability, réduire la mémoire verrouillée |
| `SUnreclaim` croît | fuite noyau, caches réseau, objets non libérés | `slabtop`, `kmemleak` (test), analyser sockets/conntrack |
| RSS élevé après libération | arènes/allocateur qui retiennent | `malloc_trim`, réglages de l'allocateur, pools, redémarrage planifié |

---

## 🧠 Vérifiez votre compréhension

1. Pourquoi `free(p)` ne fait-il pas toujours baisser le RSS ?
2. Que signifient les colonnes de `/proc/buddyinfo` ? Pourquoi `MemAvailable` peut-il être élevé alors qu'une allocation de 2 Mio échoue ?
3. Quelle est la différence de comportement entre une THP et une hugetlb quand la mémoire est fragmentée ?
4. Pourquoi réserver un pool hugetlb « au cas où » est-il dangereux ?
5. Citez trois mesures pour diagnostiquer une fuite plutôt qu'une rétention d'allocateur.

<details><summary>Réponses</summary>

1. Parce que l'allocateur garde les blocs libérés dans ses bins/tcache/arènes pour les réutiliser (`free` n'est pas `munmap` pour les petites tailles). Seuls les gros blocs passés par `mmap` reviennent au noyau via `munmap` ; `malloc_trim(0)` peut forcer le retour du tas principal.
2. Les colonnes sont les ordres du buddy : ordre 0 = 1 page de 4 Kio, ordre 1 = 2 pages, …, ordre 9 = 512 pages = 2 Mio. Beaucoup de blocs d'ordre 0 mais peu d'ordre 9 = mémoire libre morcelée ; une allocation contiguë de 2 Mio échoue ou déclenche une compaction coûteuse.
3. La THP est **best-effort** : le noyau tente la compaction et, en cas d'échec, se replie silencieusement sur des pages de 4 Kio (`thp_fault_fallback`). La hugetlb exige un pool pré-réservé : sans bloc libre dans le pool, `mmap` échoue immédiatement (`ENOMEM`), sauf overcommit hugetlb.
4. Parce que ces pages sont **soustraites** à la mémoire générale, non swappables et non récupérables : un pool surdimensionné peut affamer le reste du système et provoquer des OOM.
5. Croissance monotone du nombre d'objets vivants (profils heap : `pprof`, `valgrind massif`, `heaptrack`, stats jemalloc), comparaison de `smaps_rollup`/`malloc_info` avant/après un cycle de charge, et test de `malloc_trim(0)`/`MALLOC_ARENA_MAX=1` pour distinguer rétention et fuite.
</details>

---

## ⚠️ Les pièges du module 3

| Piège | Réalité |
|---|---|
| « `free()` rend la mémoire au système » | seulement pour les gros blocs `mmap`; sinon l'allocateur retient |
| « RSS haut après un pic = fuite » | souvent de la rétention d'arène ; vérifier la tendance et les profils |
| « `MemAvailable` élevé = pas de problème » | la fragmentation physique peut bloquer une allocation de 2 Mio |
| « THP = hugetlb » | THP est best-effort et automatique ; hugetlb est pré-réservé et strict |
| « THP réduit le RSS » | non, elle réduit les défauts de page et la pression TLB |
| « `compact_stall` est bénin » | coût CPU et latence pendant les pics ; peut échouer (`compact_fail`) |
| « Réserver beaucoup de huge pages est sans risque » | le pool est non récupérable et soustrait de la RAM disponible |

---

## ✅ Ce que tu sais faire à la fin du module 3

- [x] Expliquer le chemin d'un `malloc` (tcache, bins, tas, mmap) et la rétention.
- [x] Calculer/observer la fragmentation interne, externe et physique.
- [x] Lire `/proc/buddyinfo` et `/proc/pagetypeinfo` en termes d'ordres.
- [x] Choisir entre THP et hugetlb, connaître les modes et les pièges.
- [x] Lire `compact_stall`, `compact_fail`, `thp_fault_alloc/fallback`.
- [x] Réaliser le TP 3 et nettoyer le pool hugetlb.

> **À retenir** : « de la mémoire libre » n'est pas « de la mémoire **utilisable** pour une allocation contiguë ». Un RSS élevé peut être une fuite, une rétention d'allocateur, du cache ou de la fragmentation : seule la mesure permet de trancher.

---

> [← Module 2](03-module-2-page-cache-mmap.md) · [Index](README.md) · [Module 4 →](05-module-4-cgroups-v2.md)
