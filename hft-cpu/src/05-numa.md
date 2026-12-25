# Module 5 — NUMA, allocation et politiques mémoire

> **Objectifs**
>
> - Lire une topologie NUMA et comprendre les coûts de latence/bande passante entre nœuds.
> - Maîtriser le first-touch et les politiques mémoire Linux (`mbind`, `set_mempolicy`, `MPOL_*`, cpusets).
> - Choisir et configurer un allocateur adapté au hot path, avec pools, arènes et huge pages par nœud.
> - Verrouiller la mémoire (`mlock`, `mlockall`) sans se rendre vulnérable à l'OOM ou à la fragmentation.
> - Mesurer le placement réel avec `numastat`, `numa_maps`, `mbind` et les compteurs `perf` NUMA.
> - Réaliser le TP 4 : first-touch, politiques mémoire et accès distant.

**Durée** : 4 h · **Prérequis** : Modules 3-4 · **TP associé** : TP 4.

## 5.0 Comprendre les concepts

Sur un serveur multi-socket, toute la mémoire n'est pas à la même distance du CPU. Chaque socket (ou groupe de cœurs) est un **nœud NUMA** avec son contrôleur mémoire : un accès local reste dans le socket, un accès distant traverse l'interconnexion et paie plus de latence et de bande passante partagée. La topologie n'est pas un détail de configuration : elle détermine où doivent vivre les threads, les buffers, les files de la NIC et les interruptions.

La règle d'or est le **first-touch** : une page physique est allouée sur le nœud du cœur qui la touche en premier. Si un thread d'initialisation sur le nœud 0 remplit un tableau qui sera ensuite utilisé par un thread du nœud 1, le tableau est déjà « du mauvais côté » et chaque accès paiera le coût distant. Les politiques mémoire (`mbind`, `set_mempolicy`) et les interfaces comme `numactl` permettent de contrôler ce placement, mais elles doivent être pensées avec la durée de vie des threads et des buffers.

La bande passante est elle aussi locale : saturer le contrôleur d'un nœud ralentit tous ses cœurs, même si l'autre nœud est libre. Le **NUMA balancing** du noyau tente de corriger les mauvais placements, mais il coûte des migrations et des protections de pages, donc de la variabilité. En HFT, on préfère un placement explicite, stable et mesuré : threads et buffers sur le même nœud, IRQ sur le nœud qui traite les données, pages géantes réparties correctement, et vérification avec `numastat` ou `perf`. L'objectif n'est pas seulement la moyenne, mais l'absence de migrations et de défauts de page sur le chemin critique.

## 5.1 Pourquoi NUMA change la latence

Sur un serveur multi-sockets (ou avec *sub-NUMA clustering*), chaque socket a son propre contrôleur mémoire et ses propres barrettes. Un cœur accède :

- à la **mémoire locale** (même nœud NUMA) via son contrôleur local : latence et bande passante maximales ;
- à la **mémoire distante** (autre nœud) via l'interconnexion inter-sockets : latence souvent multipliée par 1,5 à 2, bande passante réduite et partagée.

```bash
numactl -H
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
```

Exemple de sortie (indicative) :

```text
available: 2 nodes (0-1)
node 0 cpus: 0 1 2 ...
node 0 size: 515000 MB
node 0 free: 12000 MB
node distances:
node   0   1
  0:  10  21
  1:  21  10
```

Les distances sont relatives (10 = local, 21 = distant environ 2×). La **bande passante** distante n'est pas seulement plus faible : elle est partagée entre les cœurs et les flux. Une application qui consomme beaucoup de bande passante sur un nœud distant peut saturer le lien et créer des pointes de latence pour tous les threads.

Pour traduire cette distance relative en nanosecondes, rappelez-vous qu'un accès local à la DRAM se situe souvent autour de 80 à 120 ns sur les serveurs récents, et un accès distant 1,5 à 2 fois plus lent, soit 130 à 220 ns, parfois davantage sur les sauts entre sockets et selon la congestion de l'interconnexion (UPI, Infinity Fabric). L'écart de quelques dizaines de nanosecondes paraît faible à l'échelle d'une journée, mais il s'applique à chaque accès qui rate les caches. Un parcours de 1 000 accès dépendants sur un buffer distant peut ainsi coûter 100 à 150 µs de plus qu'un parcours local. La bande passante suit la même logique : un socket expose une certaine bande passante agrégée répartie entre ses canaux mémoire, et un cœur qui lit sur un autre socket consomme à la fois la bande passante de son socket émetteur et celle du socket cible via le lien inter-sockets. Si plusieurs threads critiques sur tous les sockets tirent sur le même nœud distant, le lien sature et la latence de tous les accès distants augmente, y compris pour des flux qui étaient jusque-là raisonnables. C'est un mécanisme de congestion partagée, pas une simple constante de latence. C'est aussi pourquoi un benchmark mono-thread sur un buffer distant peut sembler acceptable alors que la charge réelle multi-threads s'effondre : le lien n'était pas partagé pendant la mesure.

**Topologies modernes** : AMD EPYC expose souvent 8, 12 ou 16 canaux mémoire répartis en plusieurs NUMA nodes (NPS1, NPS4, etc.) et des CCD avec leur propre L3 ; Intel Xeon peut exposer 2 nœuds par socket ou des modes SNC (Sub-NUMA Clustering) qui découpent le socket en plusieurs nœuds pour rapprocher cœurs et mémoire. `lstopo` et le BIOS déterminent la topologie réelle ; un réglage NPS/SNC change radicalement les distances. En HFT, on choisit généralement un mode qui aligne les cœurs, la LLC et la mémoire utilisée par le chemin critique (par exemple NPS4 sur EPYC pour plus de localité, au prix d'une gestion NUMA plus fine).

**Règle d'or** : un thread critique, ses buffers, ses piles, ses files réseau et ses interruptions doivent être sur le **même nœud NUMA**. Le code, les données froides et la télémétrie peuvent être ailleurs.

## 5.2 First-touch : le pare-feu de l'allocation

Linux applique une politique mémoire **par processus/thread** et alloue les pages physiques **au premier toucher** (*first-touch*), sur le nœud du CPU qui exécute l'écriture. Une allocation `malloc` ou `mmap` ne réserve souvent que l'espace virtuel : aucune page physique n'est choisie avant le premier accès.

Conséquence : si votre thread principal (sur le nœud 0) alloue et initialise tous les buffers avant de créer les threads de travail (sur le nœud 1), les buffers seront sur le nœud 0 et les threads du nœud 1 feront des accès distants. Inversement, si une fonction d'initialisation tourne sur le nœud 1 par hasard, les buffers peuvent être placés là où vous ne le voulez pas.

Le mécanisme interne est celui du défaut de page. Un `malloc` ou un `mmap` crée une zone virtuelle dans la table de pages du processus (`VMA`), mais aucune page physique n'est choisie ; la zone peut même être satisfaite par un réservoir virtuel. Au premier accès en écriture (ou en lecture pour une page non initialisée), le processeur lève une exception de défaut de page ; le noyau alloue un cadre physique dans la zone du nœud correspondant à la politique mémoire du thread courant, met à jour la table de pages, puis reprend l'instruction fautive. C'est ce moment qui fixe le nœud. Deux threads partageant le même `mm` mais exécutés sur des nœuds différents ont des politiques par défaut différentes si elles n'ont pas été fixées explicitement : le placement dépend donc du thread qui touche la page en premier, pas du thread qui l'a réservée virtuellement. Un appel `malloc` fait dans un thread puis un `memset` fait dans un autre peut donc placer les pages là où le second s'exécute, ce qui surprend les développeurs habitués à raisonner en termes d'allocation logique. Pour rendre le placement déterministe, appliquez la politique avant le toucher ou faites allouer et toucher par le thread qui utilisera le buffer. Vérifiez ensuite avec `/proc/<pid>/numa_maps` qui indique pour chaque VMA la politique et le nombre de pages par nœud, ou avec `numastat -p <pid>` qui agrège les pages résidentes par nœud.

Bonnes pratiques :

1. **Créer/pinner les threads avant d'allouer et de toucher** les buffers qui leur sont destinés ; chaque thread alloue et initialise ses buffers locaux.
2. **Toucher explicitement** chaque page (écrire un octet par page, ou utiliser `MAP_POPULATE`/`MAP_HUGETLB` + pré-toucher) pour matérialiser l'allocation avant la phase critique.
3. **Vérifier** avec `numastat -p <pid>`, `/proc/<pid>/numa_maps`, `move_pages` ou `numastat -m`.
4. **Éviter les allocations paresseuses sur le hot path** : un premier accès à une page non touchée provoque un défaut de page (Module 4), voire une compaction ou une migration.

`MAP_POPULATE` pré-fault les pages au `mmap` en suivant la politique mémoire du processus ; pour les pages anonymes, cela évite des défauts ultérieurs mais peut bloquer à l'appel si la mémoire est sous pression. Pour les mappings de fichiers, `MAP_POPULATE` lit le fichier ; `mlock` empêche l'expulsion ultérieure.

## 5.3 Les politiques mémoire Linux

Un processus a une politique mémoire par défaut (`set_mempolicy`) et peut appliquer une politique à une région (`mbind`).

| Politique | Signification | Usage HFT |
|---|---|---|
| `MPOL_DEFAULT` | Politique locale/nœud du CPU, ou politique d'un bloc mémoire parent | Comportement par défaut ; dépend du first-touch |
| `MPOL_LOCAL` | Allouer sur le nœud du CPU courant | Buffer local au thread |
| `MPOL_BIND` | Allouer uniquement sur une liste de nœuds ; si impossible, échouer | Épingler un buffer sur un nœud précis |
| `MPOL_PREFERRED` | Préférer un nœud, basculer ailleurs si indisponible | Souplesse avec préférence locale |
| `MPOL_INTERLEAVE` | Répartir les pages entre les nœuds en tourniquet | Bande passante agrégée, mais latence variable ; rarement pour le hot path |
| `MPOL_WEIGHTED_INTERLEAVE` | Interleave pondéré (noyaux récents) | Cas spécifiques de bande passante |

Exemples :

```c
#include <numaif.h>
#include <numa.h>

// Placer une région sur le nœud 0 avant de la toucher
unsigned long nodemask = 1UL << 0;
if (mbind(ptr, len, MPOL_BIND, &nodemask, sizeof(nodemask) * 8, MPOL_MF_STRICT | MPOL_MF_MOVE) != 0)
    perror("mbind");

// Politique par défaut du thread : nœud 0 uniquement
if (set_mempolicy(MPOL_BIND, &nodemask, sizeof(nodemask) * 8) != 0)
    perror("set_mempolicy");
```

`MPOL_MF_STRICT` fait échouer ou signale si des pages ne peuvent pas respecter la politique ; `MPOL_MF_MOVE` déplace les pages existantes (coûteux, et déconseillé sur le hot path). Sans `MPOL_MF_MOVE`, `mbind` sur des pages déjà touchées peut ne pas déplacer ou appliquer immédiatement la politique (selon noyau et options) ; appliquez la politique **avant** le first-touch.

Le comportement de `mbind` sur des pages existantes dépend précisément des drapeaux : sans `MPOL_MF_MOVE`, les pages déjà résidentes restent où elles sont et seules les nouvelles allocations respectent la politique ; `MPOL_MF_STRICT` peut alors renvoyer `EFAULT` s'il détecte des pages hors politique. Avec `MPOL_MF_MOVE`, le noyau tente de déplacer les pages, ce qui implique d'allouer de nouvelles pages sur le nœud cible, de copier le contenu, de mettre à jour les tables de pages et de déclencher des TLB shootdowns sur les cœurs qui partagent le `mm`. Sur un buffer de plusieurs centaines de mégaoctets, ce déplacement peut prendre des millisecondes et bloquer le thread appelant ; il ne doit avoir lieu qu'à l'initialisation ou dans une phase de maintenance. Une politique par défaut (`set_mempolicy`) s'applique aux allocations futures du thread et peut être écrasée par une politique de VMA ou par un `mbind`. Attention aux interactions avec `cpuset` : si le cgroup restreint `cpuset.mems` à un sous-ensemble de nœuds, une politique qui référence un nœud extérieur échoue ou est filtrée selon les cas ; vérifiez le fichier `cpuset.mems` du cgroup concerné et `numactl -H` dans le même environnement. Enfin, `set_mempolicy` est une propriété du thread, pas du processus : un nouveau thread hérite de la politique du créateur au moment du `pthread_create`, mais un changement ultérieur dans un thread n'affecte pas les autres. Pour un serveur multi-threads, fixez la politique dans chaque thread après son épinglage, ou utilisez `mbind` sur les régions partagées.

En ligne de commande :

```bash
numactl --cpunodebind=0 --membind=0 ./app
numactl --cpunodebind=0 --preferred=0 ./app
numactl --interleave=all ./app
```

**cpuset et cgroup** : un cgroup cpuset restreint à la fois les CPU (`cpuset.cpus`) et les nœuds mémoire (`cpuset.mems`). C'est la manière propre d'isoler un service dans une partition NUMA ; le processus ne peut pas allouer sur un nœud hors de son `mems` (il peut échouer ou être contraint). En combinaison avec `MemoryMax`/`MemoryHigh`, cela donne une isolation forte.

**`numa_balancing`** : le noyau peut détecter des accès mémoire distants et migrer automatiquement des pages (et des tâches) pour améliorer la localité. C'est utile pour des charges générales, mais pour un système HFT, les migrations, les promotions/démotions de pages et les `numa_migrate` créent de la variabilité et des TLB shootdowns. On le désactive généralement (`numa_balancing=disable` ou `kernel.numa_balancing=0`) et on gère le placement explicitement. Vérifiez `cat /proc/sys/kernel/numa_balancing` et les compteurs `numa_pte_updates`, `numa_hint_faults` dans `/proc/vmstat`.

Le mécanisme d'AutoNUMA repose sur une protection temporaire des pages : lors d'un défaut de page, le noyau peut marquer la PTE comme non présente pour intercepter les accès suivants et compter les fautes par nœud ; si les fautes distantes dépassent un seuil, il planifie une migration de page ou de thread. Chaque interception de PTE provoque un défaut de page et un `numa_pte_updates` du compteur, ce qui est exactement le genre d'événement que l'on cherche à éliminer sur le hot path. Le scanner périodique d'AutoNUMA parcourt aussi les tâches et peut déplacer un thread vers le nœud de ses accès, dégradant l'affinité que vous aviez fixée si elle n'est pas stricte. Sur un serveur HFT, la désactivation évite ces défauts de page « pédagogiques » et rend le placement prévisible ; elle n'empêche pas le noyau de gérer correctement la mémoire, mais elle vous laisse responsable du first-touch et des politiques. Si vous ne pouvez pas redémarrer, le réglage `kernel.numa_balancing` peut être modifié à chaud et persiste via `sysctl` ; vérifiez aussi que `numad` ou un service de gestion de la mémoire n'ajoute pas sa propre politique. Après désactivation, contrôlez `numa_hint_faults` et `numa_pte_updates` : ils doivent rester stables ou nuls pendant la charge nominale.

**`get_mempolicy` et `move_pages`** : `get_mempolicy` permet de lire la politique d'une plage ou d'une adresse ; `move_pages` déplace des pages vers des nœuds (réservé au diagnostic/démarrage, pas au hot path). L'outil `migratepages`/`migrate_pages` existe aussi.

## 5.4 Allocateurs et pools

Dans le hot path, **la meilleure allocation est celle qui n'a pas lieu**. Les allocations dynamiques apportent : verrous ou magasins par thread, recherche de blocs, fragmentation, défauts de page, appels `mmap`/`munmap` (TLB shootdowns), et parfois du travail en arrière-plan. Même les allocateurs modernes (jemalloc, tcmalloc, mimalloc, rpmalloc) sont excellents mais restent plus lents qu'un accès à un pool local.

Regardons ce qui se passe réellement dans un allocateur par défaut comme glibc malloc. Un petit objet vient d'un bac (*bin*) ou du cache par thread (*tcache*) sans verrou dans le cas courant ; un plus gros objet peut venir d'une arène par thread, et une allocation très grande passe par `mmap` directement, tandis qu'une libération rend éventuellement la zone au noyau par `munmap`. Le seuil de `mmap` est dynamique et peut changer après des libérations. Conséquence : une bibliothèque qui crée et détruit des objets de taille moyenne peut basculer entre le tas et des mappings dédiés, provoquer des défauts de page, des changements de tables de pages et des shootdowns, et laisser de la mémoire fragmentée. Les allocations multi-threads peuvent aussi se disputer un verrou d'arène ou un cache global si le cache par thread est saturé ou désactivé. Même avec jemalloc, une libération croisée entre threads (allocation dans un thread, libération dans un autre) peut traverser plusieurs arènes et coûter cher. Un pool par cœur supprime ces chemins : le thread propriétaire prend un bloc dans une liste libre locale, sans verrou, sans défaut de page et sans changement de mapping. Il faut alors dimensionner le pool, décider de la politique quand il est vide (rejet, croissance hors hot path, alerte) et vérifier que les objets recyclés ne conservent pas de pointeurs vers des données libérées. Les destructeurs C++ sont un piège particulier : un `shared_ptr` libéré dans le thread critique peut exécuter un destructeur non trivial, libérer de la mémoire ou prendre un verrou, alors que le comptage de références lui-même est atomique et partagé. Sur le hot path, préférez des indices, des pools et des types triviaux dont la durée de vie est explicite.

**Stratégies** :

1. **Pré-allouer** toutes les structures pendant l'initialisation, avant l'entrée en phase de trading.
2. **Pools par cœur** : chaque thread possède un pool d'objets libres, sans verrou, idéalement sur sa propre mémoire NUMA. Les tailles sont fixes ou en classes.
3. **Arènes / slab** : pour des objets de même taille, une liste libre locale (par exemple un `std::vector` de blocs libres) suffit ; pour des tailles variées, des classes de tailles ou un bump allocator par phase.
4. **Réutiliser** : ring buffers, tableaux de messages, objets d'ordre/carnet recyclés ; éviter `new/delete`, `malloc/free`, `std::string`, `std::vector` qui s'agrandit, `shared_ptr` (comptage atomique partagé) sur le hot path.
5. **Huge pages pour les gros buffers** : pools heap alignés, mappés avec `MAP_HUGETLB` ou THP `MADV_HUGEPAGE` + pré-touch, sur le bon nœud.
6. **Allocateurs alternatifs** : jemalloc (`MALLOC_CONF`, arènes, profils), tcmalloc, mimalloc, rpmalloc. Ils ne remplacent pas un pool par cœur dans le hot path, mais améliorent la fragmentation et la contention des allocations de contrôle. Mesurez `malloc`/`free` avec `perf` et vérifiez que la taille de votre charge ne déclenche pas de `mmap`/`munmap` fréquents.

**Danger des destructeurs et des bibliothèques** : `std::string` peut allouer sur une opération inattendue (SSO dépassé), `std::map` alloue un nœud par insertion, `std::function` peut allouer, les exceptions déroulent la pile, les mutex de bibliothèque peuvent bloquer. Auditez le hot path avec `ltrace`/`perf` ou des wrappers d'allocation personnalisés en debug.

**`mlock` et `mlockall`** : sans verrouillage, les pages peuvent être échangées (swap) ou récupérées sous pression mémoire (pages anonymes -> swap, pages de fichier -> page cache). Pour un HFT :

```c
mlockall(MCL_CURRENT | MCL_FUTURE);
// ou mlock(ptr, len) après pré-touch
```

Vérifiez `ulimit -l` (`RLIMIT_MEMLOCK`) et, avec systemd, `LimitMEMLOCK=infinity`. Attention : `mlockall(MCL_FUTURE)` peut faire échouer les allocations futures si la limite est dépassée ; dimensionnez la mémoire et surveillez. `mlock` ne garantit pas le placement NUMA ; il empêche l'expulsion et le swap. `mlock2` avec `MLOCK_ONFAULT` verrouille paresseusement, ce qui évite un blocage d'initialisation mais laisse des défauts de page au premier accès — souvent inacceptable sur le hot path.

**Swap et overcommit** : pour un serveur HFT, désactivez le swap ou réduisez-le au minimum (`swapoff -a`, `vm.swappiness` faible) et dimensionnez la mémoire avec une marge. `vm.overcommit_memory=1` peut masquer une sursouscription ; `=2` (mode strict) peut faire échouer des allocations volumineuses. Le choix dépend de votre plateforme ; documentez-le et surveillez `CommitLimit`/`Committed_AS`. Les pages `mlock`ées comptent dans le verrouillage et ne doivent pas être laissées sans limite.

**OOM killer** : si la mémoire est épuisée, le noyau choisit un processus (ou un cgroup avec `memory.oom.group`) et le tue. Un processus HFT tué au pire moment est un risque majeur. Stratégies : pools dimensionnés, marges, limites cgroup, `oom_score_adj` (-1000 pour les processus critiques ? attention aux effets de bord et aux OOM cgroup), surveillance PSI, redémarrage contrôlé, et tests de charge mémoire.

## 5.5 Fichiers, `mmap` et page cache

Deux façons de lire un fichier : `read()` (copie dans un buffer utilisateur) ou `mmap()` (projette le page cache dans l'espace virtuel). En HFT :

- **`read`** : simple, le page cache est déjà là si le fichier a été lu récemment ; le coût est la copie. `posix_fadvise(POSIX_FADV_WILLNEED)` et `POSIX_FADV_DONTNEED` peuvent aider.
- **`mmap`** : pas de copie, mais des défauts de page mineurs au premier accès et des TLB misses ; les pages peuvent être récupérées sous pression (page cache) et rechargées (majeur si stockage lent). `MAP_POPULATE` pré-charge ; `mlock` verrouille ; `madvise(MADV_WILLNEED)` donne un indice de prélecture.

Le page cache est une copie des blocs de fichiers en mémoire gérée par le noyau. Avec `read`, le noyau copie les données du page cache vers le buffer utilisateur, ce qui ajoute une copie mais laisse le fichier sous forme de pages 4 Ko ou de folios dans le page cache. Avec `mmap`, les pages du fichier sont projetées dans l'espace virtuel du processus ; le premier accès à une page non résidente déclenche un défaut de page mineur qui mappe la page du page cache (ou un défaut majeur qui lit le disque si elle n'est pas en cache). Le page cache est récupérable : sous pression mémoire, le noyau peut évincer des pages propres sans les écrire, et un accès ultérieur refait un défaut majeur. `mlock` empêche cette éviction pour les pages verrouillées, mais compte dans `RLIMIT_MEMLOCK` et consomme de la mémoire non récupérable ; il faut donc verrouiller des régions dimensionnées et surveiller la pression mémoire. Un fichier de données de marché de plusieurs gigaoctets ne doit pas être mappé puis lu de façon aléatoire sur le hot path sans préchargement et sans contrôle du placement NUMA des pages ; en pratique on lit ou mappe à l'initialisation, on touche les pages utiles, on les verrouille, puis on les indexe dans des structures compactes. Pour l'écriture de journaux, préférez un buffer pré-alloué et un thread d'écriture dédié plutôt qu'un `mmap` partagé que le noyau peut salir ou récupérer.

Pour des fichiers critiques (paramètres, carnets de référence, tables), préchargez, tactilez et `mlock`ez pendant l'initialisation. Évitez d'`mmap`er de gros fichiers de log dans le hot path ; le page cache peut être évincé. `O_DIRECT` évite le page cache mais impose des I/O synchrones et des alignements ; rarement utile pour la latence CPU, utile pour certains accès stockage. Les journaux et logs doivent être écrits hors du chemin critique, sur un cœur et un appareil dédiés, avec des buffers pré-alloués.

## 5.6 TP 4 — NUMA, first-touch et politiques mémoire

**Objectif** : reproduire un problème de first-touch, le corriger avec une politique mémoire, et mesurer l'effet des accès distants.

**Prérequis** : machine avec au moins deux nœuds NUMA (ou accepter la variante mono-nœud pour les politiques sans accès distant).

**Étape 1 — Topologie.** Relevez les nœuds, les distances et les CPU.

```bash
numactl -H
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
```

**Étape 2 — First-touch naïf.** Écrivez un programme qui alloue un tableau de 256 Mo et l'initialise entièrement depuis le thread principal épinglé sur le nœud 0, puis lance un thread travailleur épinglé sur le nœud 1 qui lit le tableau. Mesurez la latence moyenne et p99 avec `perf stat` (LLC/DRAM) et un compteur de temps simple.

```bash
taskset -c <cpu_n0> ./first_touch --allocate-on=0 --work-on=1
numastat -p $!
```

**Étape 3 — Correction par first-touch local.** Faites l'inverse : chaque thread alloue et initialise son propre buffer. Vérifiez `numastat -p` : la mémoire du thread 1 doit être sur le nœud 1. Comparez latence et compteurs.

**Étape 4 — Politique explicite.** Écrivez une variante avec `mbind(ptr, len, MPOL_BIND, mask_n0, ...)` avant le toucher, et une variante `MPOL_BIND` sur le nœud 0 alors que le thread tourne sur le nœud 1 (accès distant forcé). Mesurez les deux. Que se passe-t-il si `MPOL_BIND` pointe vers un nœud sans mémoire disponible ou avec `MPOL_MF_STRICT` ?

**Étape 5 — Huge pages et NUMA.** Réservez des pages 2 Mo sur chaque nœud (`/sys/devices/system/node/node*/hugepages/hugepages-2048kB/nr_hugepages`), mappez sur le nœud local et mesurez. Vérifiez `numastat -m` et `smaps_rollup`. Testez `numa_balancing` activé/désactivé si votre machine le permet (redémarrage ou sysctl), et observez les compteurs `numa_*` dans `/proc/vmstat`.

**Résultat attendu** : un accès distant est plus lent et moins prévisible ; le first-touch local ou un `mbind` bien placé rétablit la latence ; les politiques strictes peuvent échouer si le nœud cible est plein, ce qui est préférable à une allocation silencieuse sur le mauvais nœud dans un système HFT.

**Critères de réussite** : vous avez identifié le placement des pages avant/après correction, mesuré le surcoût distant, et savez choisir entre first-touch, `mbind`, `MPOL_BIND`, `MPOL_PREFERRED` et `cpuset`.

### Programme complet prêt à copier

Ce programme mappe et touche un tableau de 256 MiB. Lancé avec `numactl`, il compare le placement local et distant sans modifier le code.

```c
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

int main(int argc, char **argv) {
    size_t mb = argc > 1 ? strtoul(argv[1], NULL, 10) : 256;
    size_t bytes = mb << 20;
    char *p = mmap(NULL, bytes, PROT_READ | PROT_WRITE,
                   MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (p == MAP_FAILED) { perror("mmap"); return 1; }

    double t0 = now();
    uint64_t sum = 0;
    for (size_t i = 0; i < bytes; i += 4096) {
        p[i] = (char)(i >> 12);
        sum += (unsigned char)p[i];
    }
    double elapsed = now() - t0;
    printf("%zu MiB touchés en %.4f s (%.1f Mo/s) sum=%llu\n",
           mb, elapsed, mb / elapsed, (unsigned long long)sum);
    return 0;
}
```

Compilez et comparez les placements :

```bash
gcc -O2 -Wall -Wextra -o /tmp/numa_touch /tmp/numa_touch.c
numactl -H
numastat -m
numactl --cpunodebind=0 --membind=0 /tmp/numa_touch 256
numactl --cpunodebind=0 --membind=1 /tmp/numa_touch 256
numactl --cpunodebind=0 --preferred=0 /tmp/numa_touch 256
perf stat -e cycles,instructions,page-faults,minor-faults \
  numactl --cpunodebind=0 --membind=0 /tmp/numa_touch 256
```

Adaptez les nœuds à votre topologie. Le placement distant alloue et touche les pages depuis l'autre socket : le débit de first-touch baisse et `numastat`/`perf` montrent l'activité distante. Pour inspecter le placement après coup, ajoutez `sleep(30)` avant la fin, puis utilisez `numastat -p <pid>` et `grep -H hugepages /sys/devices/system/node/node*/meminfo`.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Mémoire toujours sur le nœud 0 | Thread d'allocation sur nœud 0, first-touch | Allouer/toucher depuis le thread cible, `mbind` avant le toucher |
| `mbind` sans effet | Pages déjà touchées, options absentes | Appliquer avant le first-touch ou ajouter `MPOL_MF_MOVE` (coûteux) |
| `ENOMEM` ou `EFAULT` sur `mbind` | Nœud hors cpuset, politique impossible, `MPOL_MF_STRICT` | Vérifier `numactl -H`, `cpuset.mems`, assouplir ou changer de nœud |
| Pages géantes inégalement réparties | Pool global, allocation sur un seul nœud | Réserver les pages par nœud, mapper et toucher sur le nœud cible |
| Latence instable malgré placement | `numa_balancing` actif, IRQ distantes, migrations | Désactiver `numa_balancing`, vérifier IRQ/affinité, isoler les cœurs |
| `mlockall` échoue | `RLIMIT_MEMLOCK` trop bas | Augmenter la limite via systemd/limits, dimensionner la mémoire verrouillée |

## 5.7 Vérifiez votre compréhension

1. Pourquoi une allocation `malloc` n'a-t-elle pas de nœud NUMA avant le premier accès ? Comment le garantir ?
2. Quelle est la différence entre `MPOL_BIND` et `MPOL_PREFERRED` en cas de mémoire insuffisante ?
3. Pourquoi `numa_balancing` peut-il dégrader un système HFT ?
4. Pourquoi `mlock` ne remplace-t-il pas une politique NUMA ?
5. Pourquoi `MLOCK_ONFAULT` est-il risqué pour un hot path ?
6. Pourquoi les pages géantes doivent-elles être réservées/réparties par nœud ?

**Éléments de réponse**

1. Parce que Linux alloue les pages physiques au premier toucher, sur le nœud du CPU qui écrit :
    - Pour garantir un placement, allouer/toucher depuis le thread du nœud cible ou appliquer `mbind`/`set_mempolicy` avant le first-touch.

2. `MPOL_BIND` restreint l'allocation aux nœuds listés et peut échouer si elles sont indisponibles :
    - `MPOL_PREFERRED` se rabat sur un autre nœud si le nœud préféré est plein, au prix d'une localité non garantie.

3. Parce qu'il migre pages et threads en réaction à des défauts distants, ce qui introduit des TLB shootdowns, des migrations et de la variabilité au moment où la latence doit être déterministe.

4. Parce que `mlock` empêche le swap/l'expulsion mais ne choisit pas le nœud physique des pages :
    - Un buffer verrouillé peut rester sur un nœud distant.

5. Parce que `MLOCK_ONFAULT` laisse les pages non résidentes jusqu'au premier accès sur le chemin critique, ce qui provoque des défauts de page et des latences imprévisibles.

6. Parce que le pool est global par défaut et que les pages peuvent être allouées sur un nœud différent de celui où tourne le thread :
    - Il faut répartir le pool par nœud et mapper/toucher localement.


> **À retenir**
> - **First-touch** détermine le placement réel : allouez et touchez là où le thread travaille.
> - `MPOL_BIND` garantit la localité (ou échoue), `MPOL_PREFERRED` tolère le repli, `MPOL_INTERLEAVE` privilégie la bande passante au détriment de la latence.
> - **Pré-allouez, pré-touchez, mlockez, pool par cœur** ; pas d'allocation dynamique dans le hot path.
> - **Désactivez `numa_balancing`** pour la latence et vérifiez le placement avec `numastat`/`numa_maps`.
