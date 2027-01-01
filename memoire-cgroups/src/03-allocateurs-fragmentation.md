# Module 3 : Allocateurs, fragmentation et grandes pages

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> - `malloc` ne touche le noyau que pour les gros blocs ou à l'extension du tas ; `free` rend souvent le bloc à l'allocateur, pas à l'OS.
> - Fragmentation interne (arrondi), externe (allocateur), physique (contiguïté) : trois problèmes, trois jeux d'outils.
> - `buddyinfo`/`pagetypeinfo` mesurent la contiguïté ; `compact_stall` et `thp_fault_fallback` mesurent le coût de la compaction.
> - THP est automatique et opportuniste ; hugetlbfs est pré-réservé et déterministe ; `mlock` sort les pages du reclaim.
> - Un RSS qui monte n'est pas une fuite : distinguez cache, arènes, fragmentation et objets vivants avec `smaps`, les stats d'allocateur et `slabinfo`.

## 3. La construction mentale

![Allocateurs et fragmentation mémoire](assets/diagrams/allocateurs-fragmentation.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **4.1 Le chemin d'une allocation en espace utilisateur**
- **4.2 Fragmentation : trois niveaux**
- **4.3 THP, hugetlbfs et compaction**
- **4.4 Mesurer et diagnostiquer la mémoire d'un allocateur**

## 4. Le mécanisme réel

### 4.1 Le chemin d'une allocation en espace utilisateur

Un appel `malloc(size)` ne se traduit pas toujours par un appel système. Dans glibc (`ptmalloc2`), les petites tailles sont servies par des **chunks** pris dans le tas (`brk`/`sbrk`), avec des caches par thread (**tcache**) et des listes de blocs libres (**bins**) ; les tailles moyennes et grandes dépassent le seuil `M_MMAP_THRESHOLD` (souvent 128 Kio, dynamique jusqu'à 32 Mio) et partent en `mmap` anonyme privé, rendu au noyau par `munmap` au `free`. Un chunk porte un en-tête de 8 à 16 octets et sa taille est arrondie à un multiple de 16 octets : une demande de 24 octets occupe ainsi 32 octets utiles, ce qui illustre la fragmentation interne.

**Trois `malloc` très différents.** `malloc(24)` consomme un petit chunk dans une page déjà mappée ; après `free`, le bloc reste dans le tcache et la page reste résidente. `malloc(4096)` utilise environ 4 Kio plus en-tête, reste dans le tas, et ne baisse pas forcément le RSS après libération. `malloc(4 MiB)` dépasse le seuil et déclenche un `mmap` dédié : les pages ne deviennent résidentes qu'au premier toucher, et `free` appelle `munmap`, qui rend réellement la mémoire au noyau (au prix de TLB shootdowns). C'est pourquoi un service qui alloue et libère beaucoup de petits objets peut garder un RSS élevé après un pic sans qu'il s'agisse d'une fuite : l'allocateur retient de la mémoire pour éviter de redemander des pages.

Les **arènes** compliquent le tableau. Pour réduire la contention entre threads, glibc crée des arènes secondaires, chacune réservant un grand segment par `mmap` (souvent 64 Mio sur 64 bits, jusqu'à 8 × nombre de CPU, plafonné par `MALLOC_ARENA_MAX`). Un programme multi-thread qui libère une rafale peut donc conserver un RSS élevé alors que ses structures vivantes sont petites : les pages libres sont dispersées entre plusieurs arènes et tcache. `malloc_trim(0)` force le retour des pages libres du tas principal ; `MALLOC_ARENA_MAX`, `MALLOC_TRIM_THRESHOLD_` et `MALLOC_MMAP_THRESHOLD_` permettent de régler ces comportements sans recompiler. `malloc_info()` et `malloc_stats()` aident à séparer mémoire allouée, résidente et rendue.

Les **allocateurs alternatifs** (jemalloc, tcmalloc, mimalloc) reposent sur des arènes, classes de taille et caches par thread, avec des politiques de retour au noyau (`dirty_decay_ms`, `muzzy_decay_ms`). Ils réduisent la fragmentation et la latence de pointe, mais leur mémoire retenue ne correspond plus au `malloc` applicatif et leur compatibilité avec `fork()` doit être vérifiée. Validez tout changement par une mesure de RSS sous charge.

Côté noyau, les objets (descripteurs de fichiers, dentries, inodes, sockets, `task_struct`) sont servis par des **slab caches** visibles dans `/proc/slabinfo` (`active_objs`, `num_objs`, `objsize`) et `/proc/meminfo` (`Slab`, `SReclaimable`, `SUnreclaim`). Une partie est récupérable (dentries, inodes inactifs), le reste non. En cgroup v2, les allocations `SLAB_ACCOUNT` sont facturées au cgroup et apparaissent dans `slab`, `slab_reclaimable`, `slab_unreclaimable`, `sock`. Une croissance de `SUnreclaim` (sockets en `TIME_WAIT`, conntrack) explique parfois une pression noyau sans processus coupable.

**Piège** : comparer le RSS au nombre d'octets vivants de l'application et crier à la fuite alors que l'allocateur retient. Testez avec `malloc_trim(0)` ou `MALLOC_ARENA_MAX=1` : si le RSS baisse, c'était de la rétention. **Piège** : oublier que `free()` rend un bloc à l'allocateur, pas nécessairement à l'OS.

### 4.2 Fragmentation : trois niveaux

La **fragmentation interne** est l'espace perdu à l'intérieur d'un bloc alloué : arrondi à une classe de taille, en-tête, objets plus petits que la page ou le slab. Elle est inévitable et proportionnelle ; on la réduit par des classes plus fines ou des pools adaptés. La **fragmentation externe** concerne l'allocateur : des blocs libres existent, mais aucun n'est assez grand pour la demande suivante. Elle est moins fréquente avec les allocateurs modernes qui fusionnent et étendent les blocs, mais reste visible dans `malloc_info` quand le RSS est élevé avec peu d'objets vivants. La **fragmentation physique** est propre au noyau : il n'existe plus de plage de pages physiquement contiguës de l'ordre demandé (par exemple 2 Mio pour une THP), même si beaucoup de pages sont libres séparément.

Le noyau distribue la RAM via le **buddy allocator**, en blocs de `2^order` pages : ordre 0 = 4 Kio, ordre 9 = 2 Mio, ordre 10 = 4 Mio. `/proc/buddyinfo` affiche, par zone NUMA, le nombre de blocs libres à chaque ordre. Une colonne 0 élevée avec une colonne 9 à zéro signifie « beaucoup de mémoire libre, aucune plage de 2 Mio contiguë ». Les **page blocks** (souvent 2 Mio) portent un type de migration (`UNMOVABLE`, `RECLAIMABLE`, `MOVABLE`) pour que les allocations noyau non déplaçables ne se retrouvent pas au milieu d'une zone à compacter ; `/proc/pagetypeinfo` montre cette répartition. Un page block `UNMOVABLE` rempli d'objets noyau peut bloquer la compaction d'un voisin.

La **compaction** déplace les pages mobiles (anonymes, page cache) pour rassembler un bloc contigu, via `kcompactd` en arrière-plan ou la compaction directe dans le contexte de l'allocation. Elle consomme du CPU, peut attendre des I/O et échouer si les pages non déplaçables sont trop dispersées. Les compteurs `/proc/vmstat` racontent l'histoire : `compact_stall` (compaction directe déclenchée par une allocation), `compact_fail`, `compact_success`, `pgmigrate_success`. Une compaction réussie reste locale et temporaire : les allocations suivantes peuvent la défaire.

**Analogie du parking.** Un parking de 16 places rangées en ligne accueille quatre voitures de 4 places (A, B, C, D). Vous libérez B et D : 8 places sont libres, mais en deux blocs de 4 non adjacents. Une camionnette de 8 places ne peut pas se garer, c'est la fragmentation externe physique. Si chaque voiture réservait 4,5 places pour n'en utiliser que 3, les demi-places perdues sont la fragmentation interne. Si le gestionnaire gardait des places « réservées » ou refusait de fusionner les blocs, c'est la fragmentation de l'allocateur.

**Exemple chiffré et diagnostic.** 500 pages libres séparées en deux groupes de 250 par une page non déplaçable ne suffisent pas pour un bloc d'ordre 9 (512 pages contiguës). L'allocation THP échoue ou déclenche une compaction coûteuse alors que `MemFree` paraît confortable. Observez `buddyinfo`, `pagetypeinfo`, `compact_stall`/`compact_fail`, `pgmigrate_success` et `thp_fault_fallback` en delta avant et après l'allocation. **Piège** : conclure que « la RAM est suffisante pour une huge page » à partir de `MemAvailable` ou `MemFree` seul ; il faut regarder la distribution des ordres et les types de migration. **Piège** : confondre les trois niveaux : une fragmentation d'allocateur (utilisateur) ne se voit pas dans `buddyinfo`, et une fragmentation physique n'explique pas un `malloc` qui échoue alors que l'allocateur a des trous.

### 4.3 THP, hugetlbfs et compaction

Les **THP** (*Transparent Huge Pages*) sont des pages de 2 Mio allouées automatiquement par le noyau pour les mappings anonymes ou shmem éligibles. Le mode global (`enabled`) vaut `always`, `madvise` ou `never` ; la politique `defrag` contrôle la compaction (`always`, `madvise`, `defer`, `never`). En mode `always`, chaque défaut éligible tente un folio d'ordre 9 ; si aucun bloc contigu n'est disponible et que `defrag` authorise la compaction, le noyau tente de migrer des pages, ce qui peut bloquer l'application pendant des millisecondes. En cas d'échec, il retombe sur une page de 4 Kio et incrémente `thp_fault_fallback` : l'application ne voit qu'une latence supplémentaire, sans bénéfice de THP. En mode `madvise`, seules les VMA marquées `MADV_HUGEPAGE` sont candidates, ce qui est plus prévisible. Le thread `khugepaged` replie en arrière-plan des pages de 4 Kio déjà peuplées ; `MADV_COLLAPSE` (noyau 6.1+) demande ce repliement de façon synchrone, à réserver au démarrage ou hors hot path. Les noyaux récents ajoutent les **mTHP** (64 Kio, 128 Kio, 256 Kio, etc.) pour réduire le gaspillage du tout-ou-rien 2 Mio.

**Exemple chiffré.** 1 Gio touché en 4 Kio représente 262 144 pages et autant de défauts mineurs sans agrégation ; avec THP de 2 Mio, cela tombe à 512 défauts et 512 entrées PMD au lieu de 262 144 PTE. Mais si le mode est `madvise` et la VMA non annotée, ou si la compaction échoue, vous payez le coût de compaction sans obtenir les 512 grandes pages. `AnonHugePages` dans `smaps_rollup`, `thp_fault_alloc`, `thp_fault_fallback`, `thp_collapse_alloc` et `thp_split` disent ce qui s'est réellement passé. `AnonHugePages` est un sous-ensemble d'`AnonPages`, pas une quantité supplémentaire.

**HugeTLB / hugetlbfs** est un contrat différent : les pages géantes (2 Mio ou 1 Gio) sont **pré-réservées** dans un pool (`nr_hugepages`, `nr_overcommit_hugepages`, `HugePages_Total/Free/Rsvd/Surp`) et mappées explicitement par `mmap(MAP_HUGETLB)` ou un fichier hugetlbfs. Il n'y a pas de compaction à la demande : si le pool est vide, l'allocation échoue (ou puise dans l'overcommit). Le placement NUMA est contrôlable. En conteneur, il faut que l'hôte ait réservé les pages et que le cgroup ait le droit d'en consommer (`hugetlb.<taille>.max`). `HugetlbPages` dans `smaps_rollup` et le compteur `hugetlb` du cgroup montrent l'empreinte.

| Critère | THP | HugeTLB / hugetlbfs |
|---|---|---|
| Déclenchement | Automatique (défaut ou `khugepaged`), selon mode | Explicite, par l'application ou l'admin |
| Réservation préalable | Aucune | Pool pré-réservé, souvent au boot |
| Fragmentation | Compaction possible, repli sur 4 Kio | Échec immédiat si le pool est vide |
| Latence | Variable (succès ou compaction) | Déterministe à l'accès |
| Comptabilité | `AnonHugePages`, `thp_*` | `HugePages_*`, `HugetlbPages`, `hugetlb` |
| Bon usage | Grands tableaux anonymes ou shmem best-effort | Bases de données exigeant des pages garanties |

Les pages verrouillées (`mlock`, `mlockall`, hugetlb) vont sur la liste **unevictable** : le reclaim ne les examine plus, le swap ne peut pas les sortir. `mlock` échoue si la quantité dépasse `RLIMIT_MEMLOCK` (sauf `CAP_IPC_LOCK`). `mlockall(MCL_FUTURE)` transforme chaque allocation future en mémoire non récupérable : une fuite devient beaucoup plus dangereuse. `mlock2(MLOCK_ONFAULT)` verrouille paresseusement. `Locked` dans `smaps_rollup` et `unevictable` dans `memory.stat` mesurent cette empreinte.

**Piège** : croire que `enabled=always` signifie « toutes les pages sont en THP » ; vérifiez `AnonHugePages` et les compteurs `thp_*`. **Piège** : additionner `AnonHugePages` à `AnonPages`. **Piège** : un `HugePages_Free` à zéro avec un `mmap(MAP_HUGETLB)` qui échoue n'est pas un manque de RAM libre mais un pool non réservé. **Piège** : verrouiller trop de pages dans un cgroup réduit la marge de reclaim et peut précipiter l'OOM.

### 4.4 Mesurer et diagnostiquer la mémoire d'un allocateur

Le diagnostic utile combine plusieurs vues : `smaps` pour localiser la croissance (`[heap]`, mappings anonymes séparés, shmem), les statistiques de l'allocateur (`malloc_info`, `malloc_stats`, profils jemalloc/tcmalloc) pour distinguer alloué et résident, `/proc/buddyinfo` et `pagetypeinfo` pour la contiguïté, `/proc/slabinfo` et `slabtop` pour le noyau, et `smaps_rollup` pour l'évolution dans le temps. Un RSS qui monte n'est pas automatiquement une fuite : il faut distinguer cache, arènes, fragmentation et objets réellement retenus.

**Arbre de décision simplifié.** Le RSS croît-il de façon monotone et corrélée à la charge ? Si oui, cherchez une fuite applicative (objets, caches non bornés, connexions) avec un profilage de tas. S'il croît puis se stabilise après un pic, c'est souvent de la rétention d'allocateur : testez `malloc_trim(0)`, `MALLOC_ARENA_MAX`, ou lisez les statistiques de l'allocateur. Si les temps d'allocation de gros blocs piquent sans changement de charge, corrélez avec `compact_stall` et `thp_fault_fallback` : c'est de la compaction. Si `SUnreclaim` grimpe, regardez les sockets, conntrack et caches noyau. Si `Shmem` grimpe, cherchez dans `/dev/shm`, les `memfd` et les volumes mémoire.

**Exemple de lecture.** Un processus affiche un RSS de 600 Mio alors que le profilage indique 150 Mio d'objets vivants. `smaps` montre une croissance dans des arènes anonymes du tas ; `malloc_info` révèle de grands espaces libres répartis entre plusieurs arènes ; `malloc_trim(0)` rend 50 Mio et `MALLOC_ARENA_MAX=1` stabilise le RSS à 300 Mio. Ce n'était pas une fuite, mais une rétention d'allocateur multi-thread. À l'inverse, un mapping anonyme croissant linéairement sans lien avec les arènes oriente vers une vraie fuite.

**Piège** : redémarrer un service parce que le RSS est haut, sans avoir distingué rétention, cache et fuite. **Piège** : changer d'allocateur ou activer THP sans mesure avant/après. **Piège** : oublier que `RssAnon`/`RssFile`/`RssShmem` et `Private_*`/`Shared_*` répondent à des questions différentes ; un RSS élevé peut n'être que du page cache mappé ou du shmem.

## 5. L'application

**Objectifs du chapitre**

- Comprendre le chemin d'une allocation : glibc malloc, arènes, mmap, brk, allocateurs alternatifs, slab noyau.
- Distinguer fragmentation interne, externe et fragmentation physique de la mémoire ; mesurer leurs effets.
- Comprendre THP, hugetlbfs, HugeTLB, compaction, `khugepaged` et leurs pièges en conteneur.
- Utiliser `mlock`, `madvise`, `MAP_HUGETLB`, pools et arènes pour des charges à forte mémoire.
- Réaliser le TP 3 : observer fragmentation, THP et hugetlbfs sur une machine de test.

**Mise en pratique guidée**

- **3.4 TP 3 : Fragmentation, THP et hugetlbfs** — observer l'effet de la fragmentation et des grandes pages sur un programme, et vérifier le comportement de THP vs hugetlbfs dans un cgroup limité.
  - Étapes : Programme complet prêt à copier

## 6. La vérification

1. Pourquoi une libération `free()` ne réduit-elle pas toujours le RSS ?
2. Quelle différence entre fragmentation de l'allocateur et fragmentation physique ?
3. Pourquoi THP peut-il provoquer des pics de latence alors qu'il réduit les TLB misses ?
4. Pourquoi hugetlbfs échoue-t-il si le pool est vide, et comment le dimensionner ?
5. Pourquoi `mlock` ne protège-t-il pas du risque d'OOM ?

<details>
<summary>Réponses</summary>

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

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre le chemin d'une allocation : glibc malloc, arènes, mmap, brk, allocateurs alternatifs, slab noyau.
> - Distinguer fragmentation interne, externe et fragmentation physique de la mémoire ; mesurer leurs effets.
> - Comprendre THP, hugetlbfs, HugeTLB, compaction, `khugepaged` et leurs pièges en conteneur.
> - Utiliser `mlock`, `madvise`, `MAP_HUGETLB`, pools et arènes pour des charges à forte mémoire.
> - Réaliser le TP 3 : observer fragmentation, THP et hugetlbfs sur une machine de test.

**Durée** : 4 h · **Prérequis** : Modules 1-2 · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module s'appuie sur les modules 1 et 2 et sur le chapitre 0 (P.3, P.4, P.6, P.9). Avant de commencer, sachez définir :

- **Allocateur** : bibliothèque (glibc `malloc`, jemalloc, tcmalloc, mimalloc) qui sert les demandes d'allocation de l'application à partir de blocs et de pages obtenus du noyau via `brk()`/`mmap()`.
- **Chunk / arène / bin / tcache** : dans glibc, un `chunk` est l'unité allouée par `malloc` (en-tête + données arrondies) ; une **arène** est un espace de tas géré par thread pour réduire la contention ; les **bins** et le **tcache** sont des listes de blocs libres classés par taille, réutilisés avant de rendre la mémoire au noyau.
- **Fragmentation interne / externe / physique** : perte à l'intérieur d'un bloc alloué (arrondi), espace libre morcelé inutilisable pour une demande plus grande, et impossibilité de trouver des pages physiquement contiguës d'un ordre donné (P.3, module 3).
- **Buddy allocator / ordre / page block / type de migration** : le noyau distribue la RAM en blocs de `2^order` pages (ordre 0 = 4 Kio, ordre 9 = 2 Mio) ; les pages sont regroupées en page blocks avec un type (`MOVABLE`, `RECLAIMABLE`, `UNMOVABLE`) pour faciliter la compaction.
- **Compaction** : déplacement de pages mobiles pour créer un bloc physiquement contigu plus grand ; peut réussir, échouer ou bloquer l'allocateur.
- **THP** (*Transparent Huge Pages*) : pages de 2 Mio (ou tailles intermédiaires avec les mTHP) allouées automatiquement par le noyau selon le mode `always`/`madvise`/`never` et la politique `defrag` ; `khugepaged` est le thread qui replie des pages de 4 Kio en THP.
- **HugeTLB / hugetlbfs** : pages géantes (2 Mio ou 1 Gio) **pré-réservées** dans un pool (`nr_hugepages`), mappées explicitement via `MAP_HUGETLB` ou un fichier hugetlbfs ; pas de compaction à la demande.
- **`mlock` / `unevictable`** : verrouillage de pages en RAM (interdiction de swap/reclaim) ; les pages verrouillées sont placées sur la liste LRU `unevictable` et comptées dans `Locked`/`memory.stat: unevictable`.
- **Slab / SLUB** : caches du noyau qui regroupent des objets de même type (dentries, inodes, sockets, `task_struct`) dans des pages ; `SReclaimable` vs `SUnreclaim` dans `/proc/meminfo` (P.6).

Renvois utiles : P.4 pour les tables de pages et les huge pages au niveau PMD, P.6 pour les types de pages, P.8 pour le reclaim et l'overcommit. Si le vocabulaire de `malloc`/`free` vous échappe, gardez en tête qu'un `free()` rend un bloc à l'allocateur, pas nécessairement à l'OS.

Entre le programme et le noyau, il y a les **allocateurs** : `malloc`/`free` dans la libc, les arènes par thread, les caches de taille, puis les appels `brk`/`sbrk` et `mmap`/`munmap` pour obtenir des pages. Un programme qui appelle `free` ne rend pas forcément la mémoire au système : l'allocateur garde souvent les blocs pour les réutiliser, ce qui explique qu'un RSS reste élevé après un pic d'allocation. Inversement, un `malloc` peut réserver une grande plage virtuelle (**VSZ**) sans toucher les pages, donc sans consommer de RAM résidente.

La **fragmentation interne** est de l'espace perdu à l'intérieur d'un bloc alloué (par exemple un allocateur qui arrondit à une classe de taille) ; la **fragmentation externe** est de l'espace libre morcelé qui ne satisfait plus une demande plus grande. Les allocateurs modernes (jemalloc, tcmalloc, mimalloc) utilisent des arènes, des classes de taille et parfois des pages transparentes pour limiter ces effets, mais aucun ne supprime le problème : un mélange de petites allocations durables et de gros objets temporaires fragmente les arènes.

Les **grandes pages** réduisent la pression sur le TLB et les entrées de tables de pages, mais elles augmentent la granularité de la mémoire perdue et peuvent déclencher de la compaction. Un RSS qui monte n'est donc pas automatiquement une fuite : il faut distinguer cache, arènes, fragmentation et objets réellement retenus. Le module propose de mesurer avec `smaps`, les compteurs de l'allocateur et des profils d'allocation, puis de choisir entre pools, réutilisation, allocateur alternatif et politique de libération.

## 3.1 Le chemin d'une allocation en espace utilisateur

`malloc(size)` dans glibc ne fait pas toujours un appel système :

- petites tailles : servies par des **bins** et le tas (`brk`/`sbrk`), avec des arènes par thread pour réduire la contention ;
- tailles moyennes/grandes (seuil `M_MMAP_THRESHOLD`, dynamique, souvent 128 Ko-32 Mo) : `mmap` anonyme privé, libéré par `munmap` ;
- objets très grands : `mmap` direct, pages non résidentes jusqu'au toucher.

Conséquences : le RSS peut augmenter sans que `VmSize` change de façon visible, ou l'inverse ; la libération d'un grand bloc via `munmap` peut déclencher des TLB shootdowns et rendre la mémoire au système ; les arènes par thread peuvent retenir de la mémoire libre après des pics (fragmentation interne à l'allocateur). Les variables `MALLOC_ARENA_MAX`, `MALLOC_TRIM_THRESHOLD_`, `MALLOC_MMAP_THRESHOLD_`, `MALLOC_TOP_PAD_` et `malloc_stats()`/`malloc_info()` (glibc) aident à diagnostiquer et régler.

**Trois `malloc` très différents, pas à pas.** Pour comprendre où va la mémoire, comparez ces trois demandes dans un programme glibc x86-64 :

| Demande | Chemin typique | Ce qui est réellement consommé | Après `free()` |
|---|---|---|---|
| `malloc(24)` | Chunk servi dans le tas (`brk`) ou le `tcache` du thread | Un chunk minimal d'environ 32 octets (en-tête + alignement) ; plusieurs allocations tiennent dans une même page de 4 Kio | Le bloc reste dans le `tcache`/bins ; la page reste mappée et souvent résidente |
| `malloc(4096)` | Chunk dans le tas ou une arène secondaire ; le seuil `M_MMAP_THRESHOLD` (souvent 128 Kio) n'est pas atteint | Environ 4 Kio + en-tête, arrondis ; la page devient résidente au premier `memset` | Le bloc est recyclé pour une demande future ; le RSS ne baisse pas forcément |
| `malloc(4 MiB)` | Au-delà du seuil, glibc appelle `mmap()` anonyme privé pour ce bloc | Une VMA dédiée ; les pages ne deviennent résidentes qu'au premier toucher | `munmap()` est appelé : les pages retournent au noyau, le RSS baisse (aux TLB shootdowns près) |

**Pourquoi c'est important.** Un service qui alloue et libère des millions de petits objets peut voir son `Rss` rester haut après un pic : ce n'est pas nécessairement une fuite, c'est la mémoire **retenue** par l'allocateur pour éviter de redemander des pages au noyau. À l'inverse, un gros bloc de 4 MiB libéré disparaît vraiment du RSS. Distinguer les deux évite de redémarrer un service inutilement ou, à l'inverse, de laisser fuir un tas qui grossit sans fin. **Erreur fréquente** : comparer le `Rss` au nombre d'octets vivants de l'application et conclure « fuite = 200 Mio » alors que l'allocateur en garde une grande partie pour de futures allocations. **Lien avec le diagnostic réel** : utilisez `malloc_info()`/`malloc_stats()` (glibc) ou les statistiques de jemalloc pour séparer mémoire allouée vive, mémoire résidente de l'allocateur et pages rendues ; dans `smaps`, regardez si la croissance est dans les VMA `[heap]`/anonymes du tas ou dans des mappings `mmap` séparés. Un test utile : plafonner `MALLOC_ARENA_MAX=1` ou appeler `malloc_trim(0)` et voir si le RSS baisse ; si oui, c'était de la rétention, pas une fuite.

**Allocateurs alternatifs** : jemalloc, tcmalloc (gperftools), mimalloc, rpmalloc. Ils utilisent des arènes/extents, des classes de tailles, des caches par thread, et libèrent la mémoire plus ou moins agressivement (`MALLOC_CONF` avec `dirty_decay_ms`/`muzzy_decay_ms` pour jemalloc, par exemple). Avantages : moins de fragmentation, meilleure scalabilité multi-thread, profils (`prof`), contrôle du retour au système. Inconvénients : comportement différent de la libc, mémoire retenue (RSS apparent élevé), réglages à ajuster, compatibilité avec `fork`/`dlclose`. Pour les charges de type serveur, un bon allocateur réduit la latence de pointe ; pour le hot path HFT, on préfère des pools pré-alloués.

**Dans les entrailles de glibc (`ptmalloc2`).** Un bloc `malloc(n)` n'est pas une page : c'est un *chunk* dont l'en-tête occupe 8 ou 16 octets (taille du chunk précédent + taille courante + drapeaux) et dont la taille est arrondie à un multiple de 16 octets sur x86-64. Une demande de 24 octets occupe donc un chunk de 32 octets au total, en-tête compris, soit 24 octets utiles : l'arrondi et l'en-tête illustrent la fragmentation interne. Les libérations récentes sont sans verrou dans le cache par thread (`tcache`, un nombre borné de blocs par classe) ; au-delà, elles rejoignent les *fastbins* (petites tailles), puis les *smallbins* triées, l'*unsorted bin* en attente de classement, ou les *largebins*. Un chunk libre adjacent est fusionné avec ses voisins (coalescing) quand il sort du tcache, ce qui limite la fragmentation externe mais ne l'élimine pas.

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

**Analogie et expérience de pensée pour les trois fragmentations.** Imaginez un parking de 16 places rangées en ligne, et quatre voitures de 4 places chacune (A, B, C, D) qui occupent exactement le parking. Vous libérez les voitures B et D : il reste 8 places libres, mais elles sont en deux blocs de 4 non adjacents. Une camionnette qui a besoin de 8 places contiguës ne peut pas se garer, même s'il reste la moitié du parking : c'est la **fragmentation externe** physique. Si chaque voiture réservait en réalité 4,5 places et n'en utilisait que 3, les demi-places inutilisées à l'intérieur d'un bloc seraient de la **fragmentation interne**. Enfin, si le gestionnaire du parking refusait de fusionner les petites places libres ou gardait des places « réservées » pour un usage futur, ce serait la fragmentation de l'**allocateur** (bins, tcache, arènes).

| Type de fragmentation | Où elle se produit | Comment l'observer | Ce qu'elle cause | Remède possible |
|---|---|---|---|---|
| Interne | Dans un bloc alloué (arrondi, en-tête, classes de taille) | Comparer taille demandée et taille réellement consommée (`malloc_usable_size`, `malloc_info`, surcoût des slabs) | Surconsommation proportionnelle, jamais éliminée complètement | Classes de taille plus fines, moins d'en-têtes, pools adaptés |
| Externe (allocateur) | Dans le tas ou les arènes : blocs libres morcelés | `malloc_info`, `mallinfo2`, profils jemalloc/tcmalloc ; RSS élevé avec peu d'objets vivants | Une demande plus grande ne trouve pas de bloc libre alors que le total libre suffit | Meilleur allocateur, compaction applicative, allocation par blocs de taille homogène |
| Physique (noyau) | Dans les zones NUMA : pas de plages contiguës d'ordre demandé | `/proc/buddyinfo`, `/proc/pagetypeinfo`, `compact_stall`/`compact_fail` | Échec ou lenteur des allocations de grandes pages (THP, hugetlb, gros buffers) | Réserver tôt, compacter, limiter la dispersion des pages non déplaçables |

**Exemple chiffré : pourquoi 8 Kio libres ne suffisent pas pour 2 Mio.** Le buddy allocator ne peut satisfaire une allocation d'ordre 9 (2 Mio) qu'avec un bloc libre d'ordre 9, c'est-à-dire 512 pages contiguës. Si 500 pages sont libres mais séparées en deux groupes de 250 par une page non déplaçable (par exemple un slab actif), il n'y a aucun bloc d'ordre 9. Le noyau peut tenter de **compacter** en déplaçant les pages mobiles autour de la page non déplaçable ; si cette page est un objet noyau `UNMOVABLE` au mauvais endroit, la compaction peut échouer. C'est pour cela qu'un serveur avec `MemFree` confortable peut quand même refuser une huge page. **Erreur fréquente** : regarder `MemFree` ou `MemAvailable` et conclure que la mémoire est suffisante pour THP/hugetlb ; il faut regarder la distribution des ordres dans `buddyinfo` et le type de migration dans `pagetypeinfo`. **Lien diagnostic** : un service qui voit ses temps d'allocation de gros buffers varier sans changement de charge peut subir la compaction ; corrélez avec `compact_stall` et `thp_fault_fallback`.

**Trois chiffres à ne pas confondre.** `MemFree` élevé ne dit rien sur la contiguïté ; `buddyinfo` colonne 9 à zéro dit qu'aucun bloc de 2 Mio n'est disponible immédiatement ; `compact_fail` élevé dit que le noyau a essayé de fabriquer un tel bloc et n'a pas réussi. Une allocation de 2 Mio peut réussir après compaction (latence payée) ou retomber sur des pages de 4 Kio (THP en repli) ; dans les deux cas, la fragmentation a un coût même sans échec visible.

**Le buddy allocator et les types de migration.** Le noyau ne gère pas la mémoire physique octet par octet : il la découpe en blocs de `2^order` pages (ordre 0 = 4 Kio, ordre 9 = 2 Mio, ordre 10 = 4 Mio). Pour chaque zone NUMA, `/proc/buddyinfo` affiche le nombre de blocs libres par ordre :

```text
Node 0, zone      DMA      1      0      0      0 ...
Node 0, zone    DMA32   2300   1100    520    240     90     30      8      0      0      0      0
Node 0, zone   Normal  14200   6200   2800  1100    420    160     55     12      3      0      0
```

La colonne 0 compte les pages seules libres, la colonne 9 les blocs contigus de 2 Mio, la colonne 10 ceux de 4 Mio. Si la colonne 9 est à zéro alors que la colonne 0 est élevée, il y a beaucoup de mémoire libre mais aucune plage de 2 Mio contiguë : une allocation THP ou hugetlb devra soit compacter, soit échouer. Les blocs ne sont pas interchangeables pour autant : chaque page block (souvent 2 Mio) porte un type de migration (`UNMOVABLE`, `RECLAIMABLE`, `MOVABLE`) pour éviter qu'une allocation noyau non déplaçable ne se retrouve au milieu d'une zone qu'on voudrait compacter. `/proc/pagetypeinfo` montre cette répartition par type et par ordre, précieuse quand `buddyinfo` semble confortable mais que la compaction échoue.

**Lecture pas à pas de `buddyinfo` et `pagetypeinfo`.**

1. Dans une ligne `Node 0, zone Normal 14200 6200 2800 ...`, la première valeur est le nombre de blocs libres d'ordre 0 (4 Kio), la deuxième d'ordre 1 (8 Kio), etc. Une colonne 0 élevée avec une colonne 9 à zéro signifie « beaucoup de pages libres, aucune plage de 2 Mio contiguë ». C'est la situation typique qui fait échouer une allocation THP ou hugetlb.
2. Ne lisez pas seulement la colonne 9 : regardez la **distribution complète**. Si les ordres 0–4 sont abondants mais que les ordres ≥ 5 sont vides, le noyau devra compacter pour toute allocation supérieure à 128 Kio, même si `MemFree` est confortable.
3. `pagetypeinfo` ajoute la dimension **type de migration** : un page block `UNMOVABLE` rempli d'objets noyau peut bloquer la compaction d'un page block voisin, car ses pages ne peuvent pas être déplacées. Comparez les lignes `UNMOVABLE`, `MOVABLE`, `RECLAIMABLE` : un déséquilibre marqué explique des échecs de compaction malgré un `buddyinfo` apparemment sain.
4. Lisez toujours en delta : `compact_stall` qui augmente pendant que vous allouez des THP indique que la compaction directe est dans le chemin critique ; `compact_fail` qui augmente avec `thp_fault_fallback` signifie que le noyau abandonne et retombe sur des pages de 4 Kio (latence payée sans bénéfice de THP). `pgmigrate_success` compte les pages déplacées avec succès : s'il croît en parallèle, le noyau travaille fort pour rassembler des blocs.

**Compaction : déplacer pour rassembler.** `kcompactd` (par nœud) et la compaction directe tentent de créer un bloc contigu de l'ordre demandé en migrant des pages mobiles hors d'un page block, via `migrate_pages()`. Seules les pages marquées *movable* peuvent être déplacées ; les pages anonymes et le page cache le sont généralement, les allocations slab et une partie du noyau non. La compaction consomme du CPU, peut attendre des I/O et échouer si les pages non déplaçables sont trop dispersées. Les compteurs `/proc/vmstat` `compact_stall` (compaction directe déclenchée par une allocation qui ne trouve pas de bloc), `compact_fail` et `compact_success` racontent l'historique ; un `compact_stall` qui monte en parallèle de `thp_fault_fallback` indique une fragmentation qui coûte déjà de la latence. Une compaction réussie reste locale et temporaire : les allocations suivantes peuvent la défaire, ce qui rend le comportement des grandes pages non déterministe sur une machine chargée.

**Mesure** :

```bash
cat /proc/buddyinfo
cat /proc/pagetypeinfo
grep -E 'compact|pgmigrate|thp_' /proc/vmstat
cat /proc/meminfo | grep -E 'MemFree|MemAvailable|HugePages|AnonHugePages|ShmemHugePages'
```

**Lecture pas à pas des commandes de mesure.**

- `cat /proc/buddyinfo` : montre la fragmentation **physique** par zone NUMA. Il ne dit rien sur la fragmentation des allocateurs utilisateur ni sur le nombre de VMA. Utilisez-le avant/après une allocation de THP pour voir si un ordre 9 apparaît/disparaît.
- `cat /proc/pagetypeinfo` : même information ventilée par type de migration et par page block ; plus verbeux, il aide à comprendre pourquoi la compaction échoue (trop de pages non déplaçables). Nécessite souvent root pour lire certaines sections.
- `grep -E 'compact|pgmigrate|thp_' /proc/vmstat` : compteurs cumulatifs de compaction et de THP. `thp_fault_alloc` = THP allouée au défaut ; `thp_fault_fallback` = échec de THP au défaut et repli sur 4 Kio ; `thp_collapse_alloc` = THP créée par repliement (`khugepaged`/`MADV_COLLAPSE`) ; `compact_stall` = compaction directe déclenchée dans le contexte d'une allocation ; `compact_fail`/`compact_success` = issue des tentatives. Lisez les deltas sur la durée du test.
- `cat /proc/meminfo | grep ...` : `AnonHugePages` et `ShmemHugePages` sont des **sous-ensembles** de `AnonPages`/`Shmem` (pas des tailles supplémentaires à additionner) ; `HugePages_Total/Free/Rsvd/Surp` concernent le pool **hugetlb**, pas THP. Piège : si `HugePages_Total=0`, `HugePages_Free=0` ne signifie pas que THP est désactivé ; ce sont deux mécanismes distincts.

## 3.3 THP, hugetlbfs et compaction

**THP** (*Transparent Huge Pages*) : le noyau tente d'allouer des pages de 2 Mo (ordre 9) de façon transparente.

- Mode `always` : tente pour les mappings anonymes et shmem éligibles ; `khugepaged` peut replier des pages existantes ; `defrag` peut compacter.
- Mode `madvise` : uniquement les régions marquées `MADV_HUGEPAGE` (et éligibles) ; plus prévisible, mode recommandé sur beaucoup de serveurs.
- Mode `never` : désactivé.
- `/sys/kernel/mm/transparent_hugepage/defrag` contrôle la compaction (`always`, `madvise`, `defer`, `defer+madvise`, `never`). `defer` évite les blocages synchrones mais peut différer le repliement.
- `khugepaged` : thread de fond qui scanne les régions pour les replier ; coût CPU et pics possibles. Ses statistiques : `/sys/kernel/mm/transparent_hugepage/khugepaged/` (pages_collapsed, etc.) et `/sys/kernel/debug/khugepaged/stats` si debugfs monté.
- `MADV_COLLAPSE` (noyau 6.1+) : repliement synchrone demandé par l'application ; à faire au démarrage ou avant la mesure, pas dans le hot path.
- `MADV_NOHUGEPAGE` : exclure une région (par exemple un buffer où les pages de 4 Ko sont préférables).

**Lecture pas à pas des réglages THP.**

- `enabled=always` : le noyau tente une THP pour les VMA anonymes et shmem éligibles sans que l'application le demande. Avantage : moins de défauts et de TLB misses si l'allocation réussit ; inconvénient : compaction possible dans le chemin critique, gaspillage sur les petites VMA, comportement variable selon la fragmentation. Piège : `enabled=always` ne garantit pas que chaque page est une THP ; lisez `AnonHugePages`/`thp_fault_alloc` pour vérifier l'effet réel.
- `enabled=madvise` : seules les régions marquées `MADV_HUGEPAGE` sont candidates. C'est le mode le plus prévisible pour un service qui sait quelles zones gagneraient à être en 2 Mio (grands tableaux, buffers de données) et qui veut garder les petites allocations en 4 Kio. Piège : un `mmap` non annoté ne bénéficiera pas de THP, même si le mode global est `always` (ou inversement `MADV_NOHUGEPAGE` exclut une zone).
- `enabled=never` : aucune THP anonyme automatique. Utile pour reproduire un comportement 4 Kio ou éviter des pics de compaction, mais les mTHP/hugetlb explicites peuvent rester disponibles selon la configuration.
- `defrag` : contrôle si un défaut THP peut déclencher de la compaction synchrone. `always` peut bloquer l'application pendant des millisecondes ; `defer`/`madvise` privilégient une tentative non bloquante et laissent `khugepaged` travailler en arrière-plan ; `never` refuse la compaction au défaut (plus de replis, mais moins de pics). Piège : `defrag=never` ne désactive pas THP, il désactive seulement la compaction à la demande ; vous pouvez donc avoir moins de THP allouées et plus de `thp_fault_fallback`.
- `MADV_COLLAPSE` (noyau 6.1+) : demande un repliement synchrone de pages 4 Kio existantes en une THP, utile au démarrage ou après allocation d'un grand buffer ; ne l'appelez pas dans le hot path car il peut coûter cher et échouer sous fragmentation.
- `khugepaged` : thread de fond qui scanne les VMA et tente de replier 512 pages en THP. Il lisse le coût dans le temps mais consomme du CPU et peut créer des pics discrets ; ses statistiques (`pages_collapsed`, `scan_sleep_millisecs`, etc.) se lisent sous `/sys/kernel/mm/transparent_hugepage/khugepaged/`.

**Ce que THP fait au défaut et au repliement.** Une THP anonyme est un folio d'ordre 9 mappé directement au niveau PMD : au lieu d'une PTE par page de 4 Kio, une seule entrée PMD couvre 2 Mio, ce qui réduit la pression sur le TLB et le nombre de défauts. Au défaut, si le mode et la VMA le permettent, le noyau tente `alloc_pages()` en ordre 9 ; selon `defrag`, il peut compacter de façon synchrone, se contenter d'une tentative non bloquante (`defer`) ou abandonner et retomber sur des pages de 4 Kio. En cas d'échec, `thp_fault_fallback` augmente et l'application ne voit qu'une latence supplémentaire. Pour les régions déjà peuplées en 4 Kio, `khugepaged` scanne périodiquement les VMA éligibles et tente de replier 512 pages en un folio ; `MADV_COLLAPSE` demande ce repliement immédiatement. Les compteurs `thp_fault_alloc`, `thp_fault_fallback`, `thp_collapse_alloc`, `thp_split` et `/sys/kernel/mm/transparent_hugepage/khugepaged/pages_collapsed` permettent de vérifier ce qui se passe réellement, plutôt que de supposer que « THP est activé » parce que `enabled` vaut `always`.

**THP contre hugetlb : tableau de décision.** Ces deux mécanismes portent tous deux des pages de 2 Mio (ou 1 Gio), mais ce ne sont pas du tout le même contrat :

| Critère | THP (transparent huge pages) | HugeTLB / hugetlbfs |
|---|---|---|
| Qui déclenche l'allocation ? | Le noyau, automatiquement au page fault ou via `khugepaged`, selon `enabled`/`defrag` | L'application ou l'administrateur, explicitement (`MAP_HUGETLB` ou fichier hugetlbfs) |
| Réservation préalable | Aucune ; le noyau tente d'allouer ou de compacter à la demande | Pool pré-réservé (`nr_hugepages`), souvent au boot ; pas de compaction à la demande |
| Comportement en cas de fragmentation | Compaction possible, puis repli silencieux sur des pages de 4 Kio (`thp_fault_fallback`) | Échec immédiat (`ENOMEM`) si le pool est vide, ou recours à `nr_overcommit_hugepages` |
| Granularité et gaspillage | 2 Mio par défaut (ou tailles mTHP) ; une VMA peu utilisée peut gaspiller | 2 Mio ou 1 Gio ; le pool est un budget fixe, donc le gaspillage est visible |
| Latence | Variable : succès rapide ou compaction coûteuse | Déterministe à l'accès, mais réservation et dimensionnement contraignants |
| Comptabilité | `AnonHugePages`, `ShmemHugePages`, `thp_fault_alloc`, `thp_fault_fallback` ; les THP sont dans `anon`/`shmem` | `HugePages_Total/Free/Rsvd/Surp`, `HugetlbPages` dans `smaps_rollup`, compteur `hugetlb` du cgroup |
| Bon usage | Grands tableaux anonymes ou shmem éligibles, bénéfice TLB, tolérance au best-effort | Bases de données / market data exigeant des pages garanties et contiguës, avec dimensionnement statique |

**Pas à pas d'un défaut THP.** L'application écrit dans une VMA anonyme éligible. Le noyau constate que le mode autorise THP et que la VMA est alignée. Il appelle `alloc_pages()` pour un folio d'ordre 9 (2 Mio). Si un bloc contigu est disponible, il mappe le folio au niveau PMD d'un seul coup : une seule entrée de table de pages couvre 2 Mio, et `AnonHugePages` augmente de 2 Mio. Si aucun bloc n'est disponible et que `defrag` autorise la compaction, le noyau tente de déplacer des pages mobiles ; s'il réussit, le défaut a coûté le temps de compaction ; s'il échoue, il alloue une page de 4 Kio, incrémente `thp_fault_fallback`, et l'application continue sans erreur mais sans le bénéfice de la huge page. Plus tard, `khugepaged` peut passer et replier 512 pages de 4 Kio en une THP si la VMA est toujours éligible.

**Exemple chiffré : 1 Gio touché en 4 Kio contre THP.** Sans THP ni fault-around, 1 Gio = 262 144 pages = 262 144 défauts mineurs ; avec des THP de 2 Mio, 1 Gio = 512 défauts (et 512 entrées PMD au lieu de 262 144 PTE). Mais si le mode est `madvise` et que la VMA n'est pas annotée, vous restez à 262 144 défauts. Si le mode est `always` mais que la compaction échoue à cause de la fragmentation, vous pouvez voir 512 tentatives de THP, un grand nombre de `thp_fault_fallback`, et au final 262 144 pages de 4 Kio : le surcoût de compaction a été payé sans gain. **Erreur fréquente** : croire que `enabled=always` signifie « tout est en THP » ; vérifiez toujours `AnonHugePages` dans `smaps_rollup` et les compteurs `thp_*` de `vmstat`/`memory.stat`. Autre erreur : additionner `AnonHugePages` aux `AnonPages` comme s'il s'agissait de mémoire supplémentaire ; c'est un sous-ensemble.

**Lien avec le diagnostic réel.** Une latence qui pique pendant les phases d'allocation, avec `compact_stall` et `thp_fault_fallback` qui augmentent, est typiquement une compaction THP dans le chemin critique : `defrag=madvise`/`defer` et `MADV_HUGEPAGE` ciblé réduisent le risque. Un `HugePages_Free` à zéro avec `mmap(MAP_HUGETLB)` qui échoue n'est pas un problème de RAM libre mais de pool non réservé ou insuffisant. En conteneur, vérifiez à la fois le pool du nœud et l'autorisation du cgroup (`hugetlb.<taille>.max`) : les deux doivent être dimensionnés.

**Coût caché et granularité.** Une THP occupe 2 Mio même si la VMA n'en utilise que quelques kilo-octets : la fragmentation interne peut être importante pour des allocations de taille moyenne ou des tas fragmentés. Le noyau peut scinder une THP (`split_huge_page`) quand la pression ou un `munmap` partiel l'exige, ce qui coûte du temps et des allocations ; inversement, une THP évincée peut être découpée en 512 pages de swap. Depuis les noyaux 6.8+, les **mTHP** (multi-size THP) permettent des tailles intermédiaires (64 Kio, 128 Kio, 256 Kio, etc.) pilotées par `/sys/kernel/mm/transparent_hugepage/hugepages-<taille>kB/`, ce qui réduit le gaspillage et la latence de compaction par rapport au tout-ou-rien 2 Mio. En conteneur, `AnonHugePages` et `ShmemPmdMapped` dans `memory.stat`/`smaps_rollup` montrent l'empreinte réelle ; une limite `memory.max` calée sur le RSS avec pages de 4 Kio peut se retrouver dépassée plus vite avec THP à cause de l'arrondi et des folios partiellement utilisés.

**HugeTLB / hugetlbfs** : pages géantes pré-réservées dans un pool (`nr_hugepages`, `nr_overcommit_hugepages`, `HugePages_Total/Free/Rsvd/Surp`), mappées explicitement (`mmap` avec `MAP_HUGETLB | MAP_HUGE_2MB` ou `MAP_HUGE_1GB`, ou fichiers hugetlbfs). Caractéristiques :

- Pas de compaction à la demande : si le pool est vide, l'allocation échoue (ou utilise l'overcommit si configuré).
- Placement NUMA contrôlable : pages réservées par nœud (`/sys/devices/system/node/node*/hugepages/hugepages-*/nr_hugepages`) ; `numastat`/`meminfo` par nœud.
- Dimensionnement statique ; le pool est global au noyau (ou par cgroup via `hugetlb.<size>.max` dans cgroups v2) ; en conteneur, il faut que l'hôte ait réservé les pages et que le cgroup ait le droit d'en consommer.
- Vérification : `smaps_rollup` (`HugetlbPages`), `/proc/meminfo`, `numastat -m`, `HugePages_Free`.

**Pages de 1 Go** : support CPU `pdpe1gb`, `CONFIG_HUGETLB_PAGE`, mémoire contiguë d'1 Go, pool réservé. Très utile pour de très gros buffers (bases en mémoire, market data), mais granularité grossière et réservation difficile.

**`mlock` et `mlockall`** : verrouillent les pages (pas de swap/reclaim), pas le placement NUMA. `mlockall(MCL_CURRENT|MCL_FUTURE)` peut faire échouer des allocations futures et buter sur `RLIMIT_MEMLOCK` ; en conteneur, la limite est complexe (capability `IPC_LOCK`, `RLIMIT_MEMLOCK`, cgroup). `mlock2(MLOCK_ONFAULT)` verrouille paresseusement, mais laisse des défauts de page au premier accès. Verrouiller trop de mémoire dans un cgroup peut précipiter l'OOM ; dimensionnez.

**Mécanique du verrouillage.** `mlock()` ne fait pas une copie : il parcourt les VMA concernées, peuple les pages si nécessaire (`populate`), positionne le drapeau `VM_LOCKED` et déplace les folios sur la liste LRU **unevictable**. Le reclaim ne les examine plus, et le swap ne peut pas les sortir ; `mlock` échoue si la quantité dépasse `RLIMIT_MEMLOCK`, sauf capacité `CAP_IPC_LOCK`. `mlockall(MCL_FUTURE)` étend ce drapeau aux futurs mappings, ce qui transforme chaque allocation en mémoire non récupérable : une fuite ou une croissance inattendue devient beaucoup plus dangereuse. `mlock2(MLOCK_ONFAULT)` marque la VMA sans peupler immédiatement, ce qui évite un coût de démarrage mais laisse les pages entrer en mémoire au premier accès. Dans `smaps_rollup`, `Locked` indique la quantité verrouillée et `memory.stat` la retrouve dans `unevictable` ; un `unevictable` élevé est un palliatif à surveiller car il réduit d'autant la marge de reclaim sous pression.

## 3.4 TP 3 : Fragmentation, THP et hugetlbfs

**Objectif** : observer l'effet de la fragmentation et des grandes pages sur un programme, et vérifier le comportement de THP vs hugetlbfs dans un cgroup limité.

**Étape 1 : Fragmentation**. Écrivez un programme qui alloue un grand nombre de blocs de 4 Ko, puis libère un bloc sur deux, puis tente d'allouer des blocs de 2 Mo (ou utilise des tableaux). Observez `/proc/buddyinfo`, `compact_stall`, le temps d'allocation et les échecs. Refaites avec des blocs de tailles variées et avec `malloc` vs `mmap`.

**Étape 2 : THP**. Allouez 1 Go anonyme, touchez-le page par page, lisez `AnonHugePages` dans `smaps_rollup` et `thp_fault_alloc` dans `vmstat`. Testez `enabled=madvise` + `MADV_HUGEPAGE` + `MADV_COLLAPSE`, puis `MADV_NOHUGEPAGE`. Mesurez les défauts de page et le temps total d'initialisation.

**Étape 3 : Hugetlbfs**. Sur une machine de test avec deux nœuds si possible, réservez des pages 2 Mo par nœud, mappez avec `MAP_HUGETLB|MAP_HUGE_2MB`, pré-touchez, vérifiez `HugetlbPages` dans `smaps_rollup`, `numastat -m`. Comparez la latence d'accès aléatoire avec THP (Module 4 du cours HFT si vous l'avez suivi).

**Étape 4 : Cgroup**. Dans un cgroup v2 avec `memory.max` = 512 Mo et `memory.swap.max=0`, essayez d'allouer 400 Mo avec THP activé vs désactivé, puis un pool hugetlbfs. Que se passe-t-il en cas de dépassement ? Quels compteurs (`memory.events`, `memory.stat`, `memory.pressure`) le montrent ?

**But de chaque étape et résultat à comprendre.**

- **Étape 1** : distinguer la fragmentation de l'allocateur (blocs libres morcelés dans le tas, visibles par `malloc_info()`/`mallinfo` et par un RSS qui ne redescend pas) de la fragmentation physique (pas de bloc contigu dans `buddyinfo`). En libérant un bloc sur deux puis en demandant de gros blocs, vous devez voir que les `malloc` de 2 Mio réussissent souvent (car au-delà de `M_MMAP_THRESHOLD`, glibc fait un `mmap` séparé) tandis que le tas conserve les pages libérées au milieu ; comparez avec `mmap`/`munmap` explicite, qui rend immédiatement les pages au noyau mais coûte des TLB shootdowns.
- **Étape 2** : vérifier que THP n'est pas « tout ou rien » et dépend de la VMA, du mode et de la fragmentation. Après avoir touché 1 Gio avec `MADV_HUGEPAGE` et `defrag` adapté, `AnonHugePages` doit augmenter (idéalement proche de 1 Gio si la THP est en mode `always`/`madvise` et si la compaction réussit). Avec `MADV_NOHUGEPAGE`, il doit rester bas et les défauts mineurs doivent être ~262 144 au lieu de ~512. Entre les deux, observez `thp_fault_fallback` et `compact_stall` : ce sont eux qui expliquent la latence.
- **Étape 3** : comparer le **déterministe** (hugetlb) au **best-effort** (THP). Le pool hugetlb doit être réservé avant l'allocation (`nr_hugepages`) ; si le pool est vide, `mmap(MAP_HUGETLB)` échoue immédiatement (`ENOMEM`) au lieu de compacter. Vérifiez `HugetlbPages` dans `smaps_rollup` et `HugePages_Free` dans `/proc/meminfo` avant/après. `numastat -m` montre la répartition par nœud : réserver des pages sur le mauvais nœud ne sert pas une application contrainte par affinité NUMA.
- **Étape 4** : relier les grandes pages à la comptabilité cgroup. Une THP de 2 Mio est facturée en entier dès qu'elle est allouée, même si l'application n'en utilise qu'une partie ; dans un cgroup limité à 512 Mio, une allocation de 400 Mio en THP peut donc consommer plus près de la limite que la même allocation en 4 Kio (arrondis, folios partiellement utilisés, compaction). Si `memory.max` est dépassé et que le swap est à 0, le reclaim ne peut pas libérer l'anonyme : `memory.events` incrémente `max` puis `oom`/`oom_kill`, `memory.pressure` monte. Pour hugetlb, le pool est global ou par cgroup (`hugetlb.<taille>.max`) ; si le cgroup n'a pas de quota ou si le pool hôte est vide, l'allocation échoue ou tue le processus selon le chemin.

**Grille de résultats à consigner.** Pour chaque mode (`normal`, `huge`, puis hugetlb), notez les compteurs avant/après et écrivez une phrase d'interprétation :

| Mesure | Mode normal (4 Kio) | Mode `huge` (`MADV_HUGEPAGE`) | Attendu / interprétation |
|---|---|---|---|
| `top`/`time -v` : pic RSS | ≈ 768 Mio si toutes les phases réussissent | ≈ 768 Mio (les THP sont comptées dans le RSS) | Le RSS ne doit pas être plus petit avec THP ; seule la granularité change |
| Défauts mineurs | plusieurs centaines de milliers | divisés par jusqu'à 512 pour la partie THP | Un repli (`thp_fault_fallback`) annule le gain |
| `AnonHugePages` (`smaps_rollup`) | proche de 0 en mode `madvise` non annoté | > 0 et idéalement proche de 256 Mio pour `h` | Si 0 malgré `MADV_HUGEPAGE`, vérifiez `enabled`, alignement, fragmentation |
| `HugetlbPages` (`smaps_rollup`) | 0 | 0 (sauf ajout d'un mapping `MAP_HUGETLB`) | Ne pas confondre avec `AnonHugePages` |
| `thp_fault_alloc` / `thp_fault_fallback` | 0 si `madvise` | `alloc` élevé ; `fallback` idéalement faible | Un `fallback` élevé = compaction ou fragmentation |
| `compact_stall` / `compact_fail` | 0 | peuvent augmenter si la mémoire est fragmentée | Un pic de latence pendant les défauts s'explique ici |
| `HugePages_Total/Free` | 0 / 0 | 0 / 0 sans pool hugetlb | Après `echo 128 > nr_hugepages`, `Total=128`, `Free` baisse à l'usage |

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

**Lecture pas à pas du programme.**

1. `calloc(SMALL_COUNT, sizeof(*small))` alloue un tableau de pointeurs (65536 entrées, soit 512 Kio sur 64 bits) pour mémoriser les blocs ; ce n'est pas la charge mémoire principale.
2. La boucle `malloc(SMALL_SIZE)` alloue 65 536 blocs de 4 Kio et `memset` les touche tous : côté application, il y a ~256 Mio de données ; côté allocateur, chaque `malloc` ajoute un en-tête et arrondit la taille, donc le tas consomme un peu plus que 256 Mio. Une partie de ces allocations est servie par le tas (`brk`), une autre par des `mmap` selon les seuils de glibc : c'est pour cela que la fragmentation observée n'est pas seulement « physique ».
3. La boucle `free(small[i])` libère un bloc sur deux. L'allocateur marque ces blocs comme libres dans les bins/arènes, mais ne rend pas forcément les pages au noyau : un `Rss` élevé après cette étape est normal et illustre la **fragmentation/rétention de l'allocateur**, pas une fuite.
4. La boucle `mmap(..., BIG_SIZE, ..., MAP_PRIVATE|MAP_ANONYMOUS, ...)` demande 256 blocs de 2 Mio, soit 512 Mio, et les `memset` immédiatement. Comme 2 Mio est supérieur au seuil `M_MMAP_THRESHOLD` (sauf réglage), chaque bloc est un mapping séparé ; le noyau doit trouver 2 Mio contigus (ou compacter) pour chaque bloc, alors que l'espace physique est déjà fragmenté par les petits blocs. `big_ok` indique combien de blocs ont réussi : si `big_ok < 256`, vous avez une preuve directe de fragmentation/limite (ou d'un OOM).
5. Le mapping `h` de 256 Mio est ensuite mappé et touché page par page. En mode `huge`, `madvise(MADV_HUGEPAGE)` marque la VMA ; sans `huge`, aucune annotation n'est faite. Si le mode global THP est `madvise`, seul le mode `huge` utilisera THP ; si le mode est `always`, les deux pourront l'utiliser. Le `sleep(60)` permet d'inspecter `smaps_rollup` et `vmstat` pendant que le processus vit.
6. Le programme affiche `pid`, `blocs_2Mo` et `mode` : notez le PID pour lire `/proc/<pid>/smaps_rollup` et `AnonHugePages`. N'oubliez pas que `memset` sur 512 Mio + 256 Mio peut déclencher un OOM si la machine de test a moins de ~800 Mio disponibles ; réduisez les constantes si nécessaire.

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

**Lecture pas à pas des commandes du TP.**

- `gcc ... -o /tmp/frag_thp /tmp/frag_thp.c` : compile le programme ; `/usr/bin/time -v /tmp/frag_thp` exécute le premier mode (sans `huge`) et affiche le pic RSS, les défauts mineurs/majeurs et les fautes de contexte. Le programme dure 60 s : interrompez-le avec `Ctrl-C` si l'inspection est finie, ou lancez-le en arrière-plan comme ci-dessous.
- `/tmp/frag_thp huge &` lance le mode annoté en arrière-plan ; `PID=$!` récupère son PID. `sleep 2` laisse le temps aux allocations et aux `memset` (si la machine est lente, attendez davantage ou vérifiez que `/proc/$PID` existe).
- `grep -E 'Rss|AnonHugePages|HugetlbPages' /proc/$PID/smaps_rollup` : `Rss` donne le total résident (qui peut dépasser ~768 Mio si les deux phases ont réussi) ; `AnonHugePages` dit quelle part du RSS anonyme est en THP (0 si le mode global l'interdit ou si la compaction a échoué) ; `HugetlbPages` reste à 0 ici car le programme n'utilise pas `MAP_HUGETLB`, il mappe de l'anonyme avec THP. Ne confondez pas ces deux compteurs.
- `grep -E 'thp_fault_alloc|thp_collapse_alloc|compact_stall|pgmajfault' /proc/vmstat` : comparez avant/après. Si `thp_fault_alloc` a augmenté, THP a été allouée au défaut ; si `thp_fault_fallback` augmente à la place, les tentatives ont échoué. `compact_stall` qui croît indique une compaction synchrone dans le chemin des défauts ; `pgmajfault` doit rester bas si la mémoire est suffisante (pas de swap).
- `cat /proc/buddyinfo` : observez la colonne d'ordre 9 avant/après. Après avoir mangé 512 Mio en blocs de 2 Mio + 256 Mio, le nombre de blocs contigus d'ordre 9 chute ; c'est la preuve que l'allocation de grandes pages consomme une ressource différente des pages isolées.
- `echo 128 | sudo tee /sys/kernel/mm/hugepages/hugepages-2048kB/nr_hugepages` : réserve 128 × 2 Mio = 256 Mio dans le pool hugetlb global. `grep -i huge /proc/meminfo` doit montrer `HugePages_Total: 128` et `HugePages_Free` proche de 128 (moins ce qui est déjà utilisé). Piège : si le pool ne monte pas, la mémoire est trop fragmentée (réservez tôt au boot) ou la valeur dépasse ce que le noyau peut allouer ; lisez `dmesg` et `nr_overcommit_hugepages`.
- `sudo systemd-run --scope -p MemoryMax=512M -p MemorySwapMax=0 /tmp/frag_thp huge` : exécute le programme dans un cgroup limité à 512 Mio sans swap. Le programme demande ~768 Mio (512 en blocs de 2 Mio + 256 en THP/4 Kio) : il devrait être tué par l'OOM cgroup vers 512 Mio, ou ralentir fortement avant. Vérifiez `memory.events`/`memory.pressure` du scope et le code de sortie (`137`). Piège : le scope systemd englobe le processus et ses enfants ; si `frag_thp` alloue par `mmap` des zones qui ne sont pas encore touchées, le dépassement n'arrive qu'au `memset`, pas au `mmap`.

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
<!-- DETAIL:FIN -->
