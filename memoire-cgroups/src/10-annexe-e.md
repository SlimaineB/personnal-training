# Annexe E : Corrigés des TP et de l'examen

<!-- ESSENTIEL:DEBUT -->
## En bref

- Le tableau anonyme privé (256 Mo) doit apparaître en `RssAnon`/`Anonymous` (RSS, PSS ≈ RSS si non partagé, USS ≈ RSS) et dans `smaps_rollup` ; avant le toucher, `VmRSS` reste bas (allocation virtuelle).
- Le fichier mappé (`MAP_SHARED`) apparaît dans `RssFile`/`Shared_Clean` (ou `Shared_Dirty` si modifié) et dans le page cache ; il n'est pas dans USS. Le RSS le compte dans le processus, mais PSS le divise si d'autres le mappent.
- Le segment `shm_open` apparaît en `RssShmem`/`Shmem` (et `ShmemPmdMapped`/`ShmemHugePages` éventuellement) ; il est compté dans le cgroup créateur. Deux processus qui le mappent : somme des RSS = 2 × segment, somme des PSS ≈ segment, USS de chaque processus ≈ 0 pour ce segment.
- Les défauts de page : `VmRSS` ne bouge pas avant le toucher ; `minflt` augmente au toucher (allocation zéro + PTE) ; `majflt` apparaît si le fichier doit être lu. `perf stat -e page-faults,minor-faults,major-faults` le confirme.
- `MADV_HUGEPAGE` : `AnonHugePages` augmente si THP est en `always`/`madvise` et si l'allocation réussit ; les défauts mineurs diminuent souvent (une page 2 Mo au lieu de 512 pages de 4 Ko), mais cela dépend de la compaction. **Pièges**

## Parcours du chapitre

- E.1 TP 1 : Attribuer la mémoire d'un processus
- E.2 TP 2 : `mmap`, page cache et reclaim
- E.3 TP 3 : Fragmentation, THP, hugetlbfs
- E.4 TP 4 : cgroups v2
- E.5 TP 5 : Pression et OOM
- E.6 TP 6 : Audit et dimensionnement
- E.7 Corrigé de l'examen : Partie 1
- E.8 Corrigé de l'examen : Partie 2
- E.9 Corrigé de l'examen : Partie 3
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> Les valeurs dépendent du noyau, de la distribution et de la machine. Les corrigés donnent la démarche et les raisonnements attendus.

## E.1 TP 1 : Attribuer la mémoire d'un processus

- Le tableau anonyme privé (256 Mo) doit apparaître en `RssAnon`/`Anonymous` (RSS, PSS ≈ RSS si non partagé, USS ≈ RSS) et dans `smaps_rollup` ; avant le toucher, `VmRSS` reste bas (allocation virtuelle).
- Le fichier mappé (`MAP_SHARED`) apparaît dans `RssFile`/`Shared_Clean` (ou `Shared_Dirty` si modifié) et dans le page cache ; il n'est pas dans USS. Le RSS le compte dans le processus, mais PSS le divise si d'autres le mappent.
- Le segment `shm_open` apparaît en `RssShmem`/`Shmem` (et `ShmemPmdMapped`/`ShmemHugePages` éventuellement) ; il est compté dans le cgroup créateur. Deux processus qui le mappent : somme des RSS = 2 × segment, somme des PSS ≈ segment, USS de chaque processus ≈ 0 pour ce segment.
- Les défauts de page : `VmRSS` ne bouge pas avant le toucher ; `minflt` augmente au toucher (allocation zéro + PTE) ; `majflt` apparaît si le fichier doit être lu. `perf stat -e page-faults,minor-faults,major-faults` le confirme.
- `MADV_HUGEPAGE` : `AnonHugePages` augmente si THP est en `always`/`madvise` et si l'allocation réussit ; les défauts mineurs diminuent souvent (une page 2 Mo au lieu de 512 pages de 4 Ko), mais cela dépend de la compaction.

**Pièges**

- RSS lu avant que les pages soient touchées
- `smaps_rollup` ne montre pas tout
- Le double comptage du shmem entre processus
- Le compilateur qui supprime les écritures.


## E.2 TP 2 : `mmap`, page cache et reclaim

**Lecture**

- `mmap` sans `MAP_POPULATE` génère des défauts de page mineurs au parcours
- Avec `MAP_POPULATE`, les pages sont préchargées au mapping (coût déplacé au début).
- `read` copie dans le buffer utilisateur et peut déclencher readahead
- Les défauts de page sont moins visibles mais la copie coûte.
- Pour un accès séquentiel unique, les deux peuvent être proches
- Pour un accès aléatoire répété sur des pages chaudes, `mmap` évite les copies.
- `MADV_RANDOM` désactive/limite le readahead et peut améliorer ou dégrader selon le motif.


**Écriture**

- `write` copie dans le page cache et marque les pages sales
- `Dirty` augmente jusqu'à ce que le writeback (ou `fsync`) les écrive.
- `mmap` `MAP_SHARED` + écriture salit les pages de la même façon
- `msync(MS_SYNC)` force l'écriture.
- `MAP_PRIVATE` ne propage pas au fichier.


**Sous pression**

- Dans un cgroup avec `memory.max`, le page cache compté est récupéré en premier s'il est propre
- Les pages sales peuvent bloquer le reclaim (writeback).
- Si le cgroup est rempli d'anonyme non swappable (`swap.max=0`), le cache ne suffit pas et l'OOM approche.
- `posix_fadvise(DONTNEED)` ou `madvise(DONTNEED)` peut réduire la résidence du fichier et le compteur `file`
- `MADV_FREE` marque l'anonyme libérable paresseusement
- `MADV_PAGEOUT` nécessite du swap et est coûteux.


**Pièges**

- `drop_caches` global non représentatif
- Mesurer le fichier encore en page cache chaud après le premier passage
- Confondre `DONTNEED` sur anon (contenu perdu) et sur fichier (cache)
- Oublier que tmpfs/shmem est swappable.


## E.3 TP 3 : Fragmentation, THP, hugetlbfs

**Fragmentation**

- Après allocation de nombreux blocs de 4 Ko puis libération d'un sur deux, `/proc/buddyinfo` montre peu de blocs d'ordre élevé (9 pour 2 Mo) alors que la mémoire libre totale reste importante.
- Tenter une allocation contiguë de 2 Mo peut déclencher une compaction (`compact_stall` augmente) ou échouer (`compact_fail`), ou réussir après migration.
- Le temps d'allocation est plus élevé.
- Les allocateurs utilisateur (malloc) peuvent réutiliser des blocs libérés sans rendre au noyau, ce qui masque la fragmentation physique
- Tester avec des `mmap`/huge pages est plus direct.


**THP**

- Sans `MADV_HUGEPAGE` ou avec `enabled=never`, `AnonHugePages` peut rester bas.
- Avec `madvise` + `MADV_HUGEPAGE` (ou `always`), une allocation alignée et pré-touchée peut obtenir des pages 2 Mo
- `thp_fault_alloc` augmente.
- `MADV_COLLAPSE` force le repliement synchrone (coût).
- `MADV_NOHUGEPAGE` l'évite.
- Un échec de compaction laisse des pages 4 Ko
- Le résultat dépend de la fragmentation et de la pression.
- Sous cgroup avec `memory.max`, la compaction peut être limitée par la limite et échouer, ou provoquer des pics.


**Hugetlbfs**

- Si `nr_hugepages=0` ou pool insuffisant, `mmap(MAP_HUGETLB)` échoue (`ENOMEM`).
- Après réservation par nœud, le mapping réussi montre `HugetlbPages` dans `smaps_rollup`, `HugePages_Free` diminue, et `numastat -m` montre la répartition.
- Une page hugetlb sur le nœud distant reste distante.


**Pièges**

- `nr_hugepages` global ne se répartit pas toujours également
- Réservation à chaud peut échouer si la mémoire est fragmentée
- Un cgroup sans autorisation hugetlb peut ne pas pouvoir consommer le pool
- `mlockall` peut échouer sur `RLIMIT_MEMLOCK`.


## E.4 TP 4 : cgroups v2

**Création**

- `stat -fc %T /sys/fs/cgroup` doit afficher `cgroup2fs`.
- Activer `+memory` dans `cgroup.subtree_control` du parent pour rendre le contrôleur disponible aux enfants.
- Un cgroup qui distribue des contrôleurs ne peut pas avoir de processus (règle no internal processes) : déplacer les processus dans un enfant ou retirer le contrôleur.
- `systemd-run --scope -p MemoryMax=...` crée un scope avec les limites et un cgroup propre
- `systemctl show -p ControlGroup` donne le chemin
- `systemd-cgls` le montre.


**Délégation**

- `Delegate=yes` dans l'unité (ou `chown` du répertoire et des fichiers de contrôle) permet à l'utilisateur du service de créer des sous-cgroupes et d'écrire `cgroup.subtree_control`
- Les contrôleurs disponibles dépendent de ce que le parent a activé.
- Un processus non privilégié ne peut pas écrire dans les cgroups de l'hôte hors de son sous-arbre délégué.


**Pièges**

- Cgroup v1/hybride
- Chemin réel différent de celui attendu
- Processus restants empêchant `rmdir`
- `cgroup.kill` brutal
- `memory.max` sur le parent qui s'applique aussi aux enfants
- Ne pas oublier `memory.swap.max`.


## E.5 TP 5 : Pression et OOM

**Chronologie attendue**

- `memory.current` augmente jusqu'à `memory.max`
- Le reclaim tente de récupérer du cache
- S'il n'y a que de l'anonyme non swappable (`swap.max=0`), `memory.events` `max` augmente, puis `oom`/`oom_kill` (et `oom_group_kill` si `oom.group=1`).
- Le processus est tué (`SIGKILL`, code 137).
- `memory.peak` reste au pic.
- `memory.pressure` `some`/`full` augmentent pendant la pression.


Avec `memory.high` plus bas que `max`, les allocations sont ralenties/reclaim agressif avant d'atteindre `max`
- `memory.events high` s'incrémente
- Le programme ralentit fortement, mais aucun OOM direct n'est provoqué.
- Si la pression persiste et que `max` est fixé, l'OOM peut quand même survenir
- Sans `max`, le cgroup peut consommer jusqu'à ce que le parent/nœud réagisse.


Avec du page cache, `memory.stat` `file` monte et le reclaim peut l'évincer sans OOM
- Les pages sales peuvent bloquer.
- Avec `memory.min/low` sur un cgroup protégé, le reclaim des parents épargne ce cgroup
- Le cgroup agresseur non protégé est récupéré en premier.
- `memory.reclaim` réduit `file` (ou l'anonyme swappable) de manière proactive
- Demander plus que le récupérable ne peut pas créer de mémoire.


**Dimensionnement du service exemple**

- Working set 120 Mo, pic 180 Mo, fichiers 200 Mo de cache : `memory.max` au moins 180 Mo + marge (par exemple 256-300 Mo) pour absorber le pic et le cache actif
- `memory.high` vers 200-240 Mo pour lisser
- `swap.max=0` si la latence ne tolère pas le swap
- `oom.group=1` pour le pod
- Surveiller `file_dirty`/`file_writeback` et PSI.


## E.6 TP 6 : Audit et dimensionnement

Un bon rapport contient :
- L'inventaire : noyau, cgroup v2, swap, overcommit, THP, KSM, huge pages, dirty ratios, réservations Kubernetes.
- Les mesures par service et par nœud sur une fenêtre représentative.
- L'analyse des risques.
- Un dimensionnement justifié : requests, limits, high, swap.max, tmpfs/emptyDir.
- Un scénario de saturation testé.

Erreurs fréquentes à corriger :
- Confondre working set et usage total.
- Ignorer le cache sale ou les sidecars.
- Proposer une limite égale au pic sans marge.
- Ne pas vérifier les limites du nœud et les DaemonSets.
- Oublier la sécurité : secrets, core dumps, KSM, tmpfs, privilèges.


---

## E.7 Corrigé de l'examen : Partie 1

1. **Somme des RSS > mémoire physique** : les pages partagées (page cache mappé, shmem, bibliothèques) sont comptées dans le RSS de chaque processus
    - Le RSS inclut aussi des pages récupérables.
    - Indicateurs : PSS, USS, `memory.current`/`memory.stat` par cgroup, `MemAvailable`, page cache réellement utilisé, cartographie `smaps`.

2. **Types** : anon privé → compté dans le cgroup du processus, récupérable via swap (sinon OOM) :
    - Shmem → compté dans le cgroup créateur, récupérable via swap, visible dans RSS des mappeurs
    - Page cache fichier → compté dans le cgroup qui a chargé la page (règles de réattribution), récupérable s'il est propre, writeback s'il est sale
    - Slab noyau → partiellement récupérable (`SReclaimable`), le reste (`SUnreclaim`) non attribué directement aux processus, compté selon les cas dans le cgroup/kernel.

3. **`free`** : `used` inclut une partie du cache/shmem :
    - `MemAvailable` estime la mémoire récupérable sans swap.
    - Une application qui lit beaucoup de fichiers peut avoir un cache élevé (sain), mais si elle dépend de ce cache pour ses performances, son éviction peut dégrader la latence
    - Un cache sale peut aussi bloquer le reclaim.

4. **`memory.high` vs `max`** : `high` déclenche throttling et reclaim agressif sans OOM direct :
    - Les allocations sont ralenties, la latence augmente, les pages sont récupérées
    - `max` est la limite dure qui mène à l'OOM si le reclaim échoue.
    - Un `high` trop bas dégrade le service même sans tuer de processus.

5. **OOM avec page cache** : seules les pages récupérables peuvent être libérées : page cache propre, anonyme avec swap disponible, slab récupérable.
    - Ne sont pas récupérables ou le sont difficilement : anonyme sans swap (`swap.max=0`), `mlock`, `unevictable`, shmem sans swap, pages sales en cours d'écriture, hugetlb, slab non récupérable, structures noyau.
    - Si `memory.current` est dominé par ces pages, le reclaim échoue et l'OOM survient.

6. **No internal processes** : un cgroup qui active des contrôleurs dans `subtree_control` ne peut pas contenir de processus (hors root), car les ressources doivent être réparties entre ses enfants
    - Mettre des processus dans un tel cgroup rendrait la répartition ambiguë.
    - Les processus vont dans les feuilles ou dans des cgroups sans contrôleurs distribués.

7. **`/dev/shm` et swap** : tmpfs utilise shmem, qui est éligible au swap comme l'anonyme :
    - Si le swap est actif et autorisé dans le cgroup, des pages de `/dev/shm` peuvent être écrites sur le disque de swap.
    - Pour un secret : risque de fuite sur disque
    - Utiliser swap chiffré, `mlock`/`memfd_secret`, limiter la durée de vie, éviter les core dumps.

8. **`memory.current` après lecture** : le page cache des fichiers lus est compté dans le cgroup (selon les règles de comptabilité) :
    - `memory.current` augmente sans allocation anonyme.
    - Le reclaim peut le récupérer, mais il peut aussi causer de la pression et des latences.

9. **Requests** : elles servent à la planification et à certaines protections (`memory.min/low`), mais ne plafonnent pas l'usage :
    - Les limites du nœud, l'éviction kubelet, les OOM de pod/nœud, les sidecars et la sursouscription peuvent tuer un pod même si ses requests sont respectées.

10. **Fragmentation** : `MemAvailable` compte les pages libres, pas leur contiguïté :
    - Une huge page exige un bloc physiquement contigu (ordre 9 pour 2 Mo), que la fragmentation peut empêcher, déclenchant compaction ou échec malgré une mémoire libre abondante.


## E.8 Corrigé de l'examen : Partie 2

### Exercice 2.1

1. `memory.current` à 510M/512M est proche de la limite, mais la composition montre `file=220M` (dont `file_dirty=40M`, `file_writeback=20M`) et `anon=260M`, `shmem=30M`, `slab=12M`, `unevictable=8M`.
    - Le cache propre est récupérable
    - Le cache sale nécessite un writeback et peut ralentir le reclaim.
    - `max=120` signifie que le cgroup a atteint `memory.max` 120 fois et a dû récupérer/allouer sous pression, pas qu'il a tué un processus
    - `oom=0` indique qu'aucun OOM n'a eu lieu pour l'instant.
    - Ce n'est pas un danger immédiat si le reclaim du cache propre suffit, mais la marge est très faible et les pages sales peuvent bloquer.

2. Priorité : `file` propre (éviction immédiate) :
    - Le `file` sale doit être écrit (writeback) avant libération
    - `anon` est non swappable ici (`swap.max=0`) donc non récupérable
    - `shmem=30M` non swappable non plus
    - `slab` partiellement récupérable
    - `unevictable=8M` non récupérable.
    - Si le service lit en continu des fichiers (cache qui grossit) tout en allouant de l'anonyme, l'anonyme ne peut pas être récupéré et la limite est vite atteinte
    - Le page cache est évincé au profit de l'anonyme puis l'OOM survient quand l'anonyme dépasse la capacité restante.

3. Actions sans changer la limite : réduire le working set anonyme (pools, streaming, libérer les buffers, corriger une fuite), limiter/réduire le cache sale (écritures plus régulières, `fsync` groupé, ralentir le débit), éviter de lire des fichiers inutiles, `posix_fadvise(DONTNEED)` après usage, passer en streaming pour les gros fichiers.
    - Dimensionnement : augmenter `memory.max` selon le pic de working set + marge
    - Si l'anonyme augmente vraiment, aucune limite ne suffira sans corriger la fuite/le besoin
    - Ajouter `swap.max` si la latence le tolère (pas pour un service critique), et surveiller `memory.events`/PSI.


### Exercice 2.2

1. Le cgroup pod `P` a une limite de 500M :
    - `A` (280M) + `B` (60M) = 340M, donc pas au niveau du pod immédiatement, sauf si d'autres conteneurs (sidecar) ou page cache/slab complètent.
    - Hypothèses : `B` a dépassé sa propre limite (200M) et a été tué (mais `A` aussi est mort → OOM du pod ou du parent)
    - Le pod a atteint sa limite (cache/slab/anon) et `oom.group=1` a tué tout le pod
    - Un parent (QoS/slice) ou le nœud est en pression et tue les deux, ou le nœud évince le pod.
    - Vérifier : `memory.events` du pod (oom/oom_group_kill), des conteneurs et des parents
    - `kubectl describe pod`/événements, `kubectl describe node`, `dmesg`, logs kubelet, métriques working set/limites sur la fenêtre, limites réelles du pod (sum vs configuré).

2. Avec `oom.group=1` sur le pod, un OOM cgroup du pod tue tous les processus du pod (événement `oom_group_kill`), évitant un état incohérent :
    - Sans, le noyau tue un ou plusieurs processus selon les scores (souvent le plus gros), et un sidecar ou un conteneur peut survivre.
    - Si l'OOM vient d'un conteneur seul, `oom.group` du pod peut ne pas s'appliquer à ce niveau
    - Vérifiez la configuration effective.

3. Donner des requests réalistes à `A` et `B` (par exemple `A` 300M, `B` 80M) et des limites au-dessus des pics :
    - Utiliser `memory.min/low` pour protéger la mémoire garantie de `B` contre le reclaim du parent (mais pas contre la limite propre de `B`)
    - `memory.high` sur `A` pour le throttler avant la limite du pod
    - `memory.oom.group=1` pour un redémarrage propre de tout le pod
    - Séparer les charges critiques dans des pods/nœuds dédiés
    - Vérifier la somme des limites du pod et la capacité du nœud.


### Exercice 2.3

1. `MemAvailable` bas et PSI global `some=40`, `full=10` indiquent une pression mémoire réelle au niveau du nœud.
    - Les cgroups `S1`/`S2` peuvent afficher `full=0` si leur propre hiérarchie n'est pas directement throttlée (le reclaim global ou un autre cgroup/noyau subit la pression) ou si les métriques PSI par cgroup ne capturent pas le temps d'attente global
    - Les limites du nœud, DaemonSets, noyau, ou la pression vient d'autres cgroups/du swap.
    - Vérifier `/proc/pressure/memory` du nœud, les PSI des cgroups, le swap, `Slab`, `PageTables`, les DaemonSets, et l'évolution temporelle.

2. Alertes : PSI global `some/full` sur le nœud, `MemAvailable` sous seuil avec tendance, swap et I/O, OOM/évictions, `MemoryPressure` Kubernetes, working set/limite des services, page cache sale, noyau non récupérable.
    - Actions : identifier le consommateur (cgroups, DaemonSets, cache sale, noyau, fuite), réduire le cache sale/écritures, augmenter la capacité ou déplacer des charges, ajuster les limites/requests et protections, vérifier la fuite, ajouter de la marge
    - Une alerte `usage > 80 %` serait trop bruyante avec le page cache et ne dirait pas si le service souffre (PSI), tout en pouvant manquer une pression réelle à 70 % avec beaucoup de non-récupérable.


## E.9 Corrigé de l'examen : Partie 3

### Cas 1 : Conteneur tué chaque nuit

1. Causes : (a) **limite conteneur trop basse** : working set jusqu'à 1,8 Go > limite 1,5 Go les jours de forte volumétrie (cause principale) :
    - (b) **volume `emptyDir` mémoire 256 Mo** compté dans le pod/conteneur et consommant le budget
    - (c) **sidecar 50 Mo** et traitements batch qui ajoutent de la mémoire non comptée dans le seul RSS du processus
    - (d) **cache applicatif/index** qui n'est pas libéré ou qui grandit avec la volumétrie (fuite/besoin non borné)
    - (e) **pression du nœud** : d'autres pods/évictions/OOM de nœud peuvent tuer le conteneur, mais un `OOMKilled` avec limite conteneur pointe d'abord la limite
    - (f) **QoS Burstable sans request** : mauvaise planification/protection et éviction possible en pression
    - (g) lecture de CSV en mémoire (chargement complet) au lieu de streaming
    - (h) page cache compté / shmem / `/dev/shm` si utilisé.

2. Diagnostic : `kubectl describe pod` (raison, code, événements), `kubectl get pod -o yaml` (limites/QoS/volumes), logs du conteneur et du sidecar, `journalctl -u kubelet` autour de 3 h, `dmesg` du nœud, `kubectl describe node` (conditions, capacité, allocated), métriques cAdvisor/Prometheus sur la fenêtre (working set, usage, cache, rss, limite, swap, sidecar, pod), `memory.events`/`memory.stat` du cgroup si accessible.
    - Corréler l'heure de l'OOM avec le début du batch, la volumétrie du jour, les déploiements.
    - Ne pas relancer le batch en production pour reproduire
    - Utiliser un environnement de test avec la même volumétrie.

3. Court terme : augmenter la limite/les requests au-dessus du pic observé (par exemple 1,8-2,2 Go pour le conteneur + marge, pod en conséquence), passer en Guaranteed ou au moins donner des requests réalistes, supprimer/réduire le `emptyDir` mémoire s'il n'est pas nécessaire, donner une limite au sidecar, limiter la mémoire de l'index/cache, traiter les CSV en streaming (lecture par blocs, index externe ou compressé, libération après chaque lot), ajouter un checkpoint et une reprise.
    - Refonte : pipeline stream/MapReduce local, index sur disque mappé/compact, traitement par partitions avec borne mémoire, pools réutilisés, mesure de la mémoire par lot, tests de volumétrie, dimensionnement par le pire cas.

4. Vérification : rejouer la nuit de forte volumétrie en pré-production avec les nouvelles limites, surveiller working set/limite, `memory.events`, PSI, durée et résultats
    - S'assurer que le pic reste sous la limite avec marge et que l'OOM ne se produit plus
    - Test de non-régression : test de charge avec volumétrie max, seuil d'alerte sur working set/limite, revue de code sur les allocations, test de reprise après crash, monitoring du sidecar et du volume.


### Cas 2 : « La mémoire n'est pas utilisée mais le service s'arrête »

1. Le service peut être tué parce que : (a) la limite conteneur de 1 Go est atteinte en comptant le page cache (250 Mo) et la mémoire noyau, même si le RSS du processus principal est 700 Mo
    - (b) le **pod** a une limite agrégée (workers, sidecar)
    - (c) le **nœud** est en pression (MemoryPressure intermittent, DaemonSet de logs, autres pods) et le kubelet évince ou l'OOM global survient
    - (d) les workers `multiprocessing` multiplient la mémoire (chaque worker a son propre espace, le RSS du processus parent ne montre pas tout)
    - (e) le cache applicatif non borné croît jusqu'à la limite
    - (f) `kubectl top`/métriques sont arrondis/échantillonnés et ne montrent pas le pic exact.

2. Effet du page cache : récupérable s'il est propre, mais sale il bloque le reclaim et compte dans `memory.current` :
    - Il peut augmenter la latence de reclaim et déclencher l'OOM si l'anonyme ne peut être swappé.
    - Le cache applicatif non borné est de l'anonyme non récupérable (sans swap) et contribue directement au working set.
    - Les distinguer dans `memory.stat` (`file` vs `anon`), `memory.usage`/`cache`/`rss` (cAdvisor), `smaps_rollup` par processus, et la courbe d'évolution (cache applicatif croît avec les requêtes, pas le page cache).

3. Stratégie : mesurer le working set total (tous workers + sidecar) sur un cycle, fixer `requests` réalistes et `limits` avec marge (par exemple 1,3-1,5 Go si le pic est 1,1 Go), borner le cache applicatif (LRU, TTL, taille max), limiter le nombre de workers et la mémoire par worker, éviter de dupliquer les données entre workers (partage en lecture seule, shmem maîtrisé, streaming), utiliser `memory.high` pour throttler avant `max`, surveiller PSI/`events`, et vérifier la somme des limites du pod/nœud.
    - Alerter sur working set/limite et tendance, pas sur `usage > 80 %`.

4. Sécurité : vérifier que les secrets ne sont pas dans les logs/env/l’image, utiliser des volumes secret et la rotation :
    - `RLIMIT_CORE=0`/coredump filter, `PR_SET_DUMPABLE=0`, pas de core dumps accessibles
    - Swap chiffré ou désactivé
    - KSM désactivé ou `MADV_UNMERGEABLE` pour les secrets
    - `/dev/shm` et `emptyDir` mémoire de taille limitée et non partagés avec l'hôte
    - Conteneur non-root, capabilities minimales, `readOnlyRootFilesystem`, seccomp/AppArmor/SELinux, pas de `hostPID`/`hostIPC`/`hostPath` sensible
    - Vérifier `memfd_secret` si utilisé et les accès aux cgroups.
<!-- DETAIL:FIN -->
