# Module 5 — Limites mémoire, reclaim, pression et OOM

> **Objectifs**
>
> - Comprendre comment le noyau applique `memory.high`, `memory.max`, `memory.low/min`, `swap.max` et la hiérarchie des cgroups.
> - Suivre le reclaim : listes LRU, scanners, `kswapd`, reclaim direct, `allocstall`, compaction, PSI.
> - Analyser et prévenir l'OOM : sélection de la victime, OOM global vs cgroup, `oom.group`, `oom_score_adj`, pièges en conteneur.
> - Utiliser `memory.reclaim`, `memory.pressure`, `memory.events`, `memory.stat` et les bons seuils d'alerte.
> - Réaliser le TP 5 : provoquer une pression contrôlée et un OOM dans un cgroup, puis diagnostiquer.

**Durée** : 5 h · **Prérequis** : Modules 1-4 · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

Quand la mémoire manque, le noyau ne « supprime » pas au hasard : il tente d'abord de **réclamer** (*reclaim*) des pages récupérables. Les pages de fichier propres peuvent être jetées, les pages sales doivent être écrites, les pages anonymes peuvent aller dans le swap. Le **swappiness** oriente ce choix, mais il ne décrit pas une quantité de swap : il exprime une préférence relative entre réclamer du file-backed et de l'anonyme. Si la récupération échoue ou coûte trop cher, le noyau peut throttler les allocations ou déclencher l'**OOM killer**.

L'**overcommit** permet d'accepter des allocations virtuelles au-delà de la RAM disponible, en pariant que tout le monde ne touchera pas tout en même temps. Le mode heuristique, le mode strict et le mode « toujours » changent le risque : en mode strict, `malloc` peut échouer plus tôt au lieu de laisser l'OOM tuer plus tard. L'**OOM score** classe les processus à sacrifier selon leur consommation, leur durée de vie et les réglages (`oom_score_adj`). Dans un cgroup, l'OOM peut être local au groupe : le noyau tue un processus du cgroup fautif plutôt que de prendre une victime globale, ce qui est essentiel en multi-tenant.

La **PSI** mesure le temps où les tâches sont bloquées par la pression mémoire (`some`/`full`), ce qui distingue une machine « pleine » d'une machine « lente ». Le module apprend à relier ces signaux : page faults, reclaim, swap, compaction, `memory.events`, OOM et throttling. Le bon réflexe est de prévenir par le dimensionnement et les limites, pas de subir un OOM et de chercher le coupable après coup.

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

**Le chemin complet d'une allocation qui manque de pages.** Quand le buddy allocator ne trouve pas de page libre dans la zone demandée, `__alloc_pages_slowpath()` entre en jeu dans un ordre assez précis. D'abord, si l'allocation est de faible priorité ou que la zone passe sous le watermark `low`, le noyau réveille `kswapd` pour le nœud et tente de récupérer du page cache ou de l'anonyme. Si la zone est sous le watermark `min` ou que l'allocateur est bloqué (`costly_order`, fragmentation), le processus appelant entre lui-même en **reclaim direct** : il scanne les LRU de son cgroup et/ou du nœud avec une priorité de plus en plus agressive, attend les I/O de writeback ou de swap, puis réessaie. C'est ce passage qui incrémente `allocstall` et qui explique qu'une simple `read()` ou `malloc()` puisse durer des dizaines de millisecondes. Pour une allocation d'ordre élevé (> 0), le noyau tente aussi la **compaction** (directe ou via `kcompactd`) avant de retomber sur des ordres plus faibles ou d'échouer. Enfin, si aucun progrès n'est possible et que l'allocation est `__GFP_NOFAIL` ou fatale au contexte, l'OOM killer est invoqué ; pour un `malloc` utilisateur sans swap, l'échec peut aussi se traduire par `NULL`/`ENOMEM` ou par un OOM de cgroup selon le contexte de charge.

Les **watermarks** par zone sont calculés à partir de `vm.min_free_kbytes` : le seuil `min` est réparti entre les zones, `low` vaut environ 1,25 fois `min` et `high` 1,5 fois `min`. `kswapd` se réveille quand une zone passe sous `low` et s'endort au-dessus de `high` ; en dessous de `min`, le noyau réserve de la mémoire aux allocations atomiques (IRQ, réseau) et seul le reclaim direct peut satisfaire les allocations ordinaires. Sur une machine de 64 Gio avec `min_free_kbytes=67 584` (environ 66 Mio), les puits sont de l'ordre de 66/82/99 Mio par zone : le réglage par défaut est adapté à la plupart des serveurs. Le porter à plusieurs gibioctets « pour avoir de la marge » ne crée pas de mémoire : il réduit la mémoire que l'allocateur peut utiliser, déclenche du reclaim plus tôt et peut rendre les allocations sensibles plus difficiles. À l'inverse, un `min_free_kbytes` trop faible sur un nœud avec beaucoup de trafic réseau ou de disques peut exposer à des échecs d'allocation atomique et à des `allocstall` massifs.

**Refault et working set.** Depuis Linux 4.8, le noyau conserve des *shadow entries* dans l'index du page cache pour les pages évincées. Lorsqu'une page est rechargée, il peut savoir qu'elle avait été récupérée récemment et calculer une distance de refault : `workingset_refault_file`/`workingset_refault_anon` augmentent. Un refault élevé signifie que le reclaim a évincé des pages qui étaient encore nécessaires : le working set réel est plus grand que la mémoire disponible, ou la protection `memory.low`/`min` est insuffisante. C'est un indicateur plus fin que `pgmajfault` seul, car il distingue un froid légitime d'un cycle récupération/rechargement coûteux.

## 5.2 Limites de cgroup : sémantique exacte

- **`memory.max`** : limite dure. Quand `memory.current` atteint `max`, le noyau tente du reclaim dans le cgroup (y compris le page cache du cgroup) ; si cela ne suffit pas, il déclenche l'**OOM du cgroup** (tue un processus, ou tout le cgroup si `memory.oom.group=1`). Les événements sont comptés dans `memory.events` (`max`, `oom`, `oom_kill`, `oom_group_kill`). `max` ne garantit pas une allocation immédiate : elle peut ralentir avant l'OOM.
- **`memory.high`** : seuil de throttling. Au-dessus, les allocations du cgroup sont ralenties et le reclaim devient plus agressif ; le cgroup est pénalisé par rapport à ses voisins. Pas d'OOM direct, mais une dégradation de performance (latence) et, si la pression persiste, un risque d'OOM par dépassement de `max` ou par un autre mécanisme. Les événements `high` comptent les épisodes. C'est un outil de lissage et de protection des voisins, à utiliser avec des marges.
- **`memory.low`** : protection « best-effort ». Le reclaim des parents évite de récupérer les pages de ce cgroup tant que la pression reste dans une plage ; au-delà, la protection peut céder. Ne protège pas contre `memory.max` du cgroup.
- **`memory.min`** : protection dure. Le noyau ne récupère pas la mémoire du cgroup en dessous de `min`, même sous pression ; si la pression globale est telle que `min` ne peut être respecté partout, le noyau peut tuer des processus pour tenir les `min` (selon configuration et disponibilité). À réserver aux charges critiques et à dimensionner avec la mémoire réellement garantie.
- **`memory.swap.max`** : plafonne le swap par cgroup. `0` empêche le swap du cgroup ; combiné à `memory.max`, l'espace mémoire effectif est `max + swap.max` (au moins pour l'anonyme/shmmem swappable). Attention à `memory.swap.high` (throttling swap) selon version.
- **`memory.max` dans les parents** : les limites s'appliquent à chaque niveau. Un parent avec une limite basse peut provoquer l'OOM d'un enfant même si `l'enfant` a de la marge ; `memory.events` du parent compte les OOM de ses descendants, `memory.events.local` seulement les siens. En Kubernetes, cela se traduit par les limites de pod et de nœud.

**Interaction avec le reclaim parent** : le noyau récupère dans la hiérarchie en tenant compte de `low/min` et de l'usage relatif ; un groupe sans protection peut être récupéré au profit d'un groupe protégé. C'est la base de l'isolation multi-tenant : `min/low` pour les charges garanties, `high/max` pour borner les autres.

**Ce que fait réellement `memory.high`.** Quand une allocation fait dépasser `high` à un cgroup, le noyau ne tue pas : il appelle le reclaim ciblé sur le cgroup, puis, si l'usage reste au-dessus du seuil, endort la tâche qui charge (`mem_cgroup_handle_over_high()`) jusqu'à ce que la pression retombe ou qu'elle soit réveillée. C'est un **frein**, pas une limite dure : un processus très rapide verra ses `malloc`/premiers touchers ralentis, son débit baisser, et le cache être évincé en continu. Les tâches peuvent rester bloquées dans le reclaim ou l'attente de seuil, ce qui se voit dans `memory.pressure` et dans la latence applicative, mais aucune victime n'est choisie tant que `memory.max` n'est pas atteint. Un `memory.high` mal réglé (par exemple à 50 % du working set normal) met le service en throttling permanent sans jamais déclencher d'OOM : les dashboards CPU/mémoire semblent calmes, la latence s'effondre. À l'inverse, un `high` trop proche de `max` n'a presque aucun effet de lissage.

**Ce que fait réellement `memory.max`.** Le contrôleur mémoire facture chaque page au cgroup (`try_charge()`). Si l'usage dépasse `max`, la charge tente d'abord un reclaim dans le cgroup : éviction du page cache propre, écriture/swap de l'anonyme si autorisé, puis, si cela ne suffit toujours pas, `memory.events` incrémente `max` et le noyau entre dans l'OOM de cgroup. Il ne tue pas immédiatement à la première page : les événements `max` peuvent s'incrémenter plusieurs fois pendant la lutte de reclaim avant `oom`. Un détail important : le compteur inclut la page que la tâche tente d'allouer ; si `memory.current` affiche exactement `memory.max`, c'est généralement que la limite a été atteinte et que la page candidate a déclenché le reclaim. Les pages sales (`file_dirty`, `file_writeback`) ne peuvent pas être évincées tant qu'elles ne sont pas écrites : un cgroup peut donc être bloqué sous `max` alors qu'il reste « du cache », simplement parce que ce cache est sale et que le stockage est saturé.

**Protection `low`/`min` et arbitrage entre frères.** `memory.min` est une garantie dure : tant que le parent a assez de mémoire pour honorer tous les `min` de ses enfants, le reclaim ne descend pas sous ce seuil. `memory.low` est une garantie *best-effort* : le noyau protège le cgroup tant qu'il reste de la mémoire non protégée chez ses frères ; si la pression augmente ou si plusieurs cgroup protégés dépassent le budget, la protection peut être réduite proportionnellement. L'implémentation (`mem_cgroup_protected()`) calcule pour chaque frère une protection effective à partir de son usage et de ses seuils, puis répartit l'effort de scan ; un cgroup dont l'usage est en dessous de `low` est épargné au profit des autres. En pratique, mettez `min` à un niveau que vous pouvez réellement garantir sur le nœud (pas la somme des pics), et utilisez `low` pour les charges importantes sans garantie contractuelle. Ni `min` ni `low` ne protègent contre votre propre `memory.max` ni contre un OOM du nœud si la somme des protections dépasse la RAM réelle.

**`memory.reclaim`** (noyau 6.1+) : écrire par exemple `100M` dans `memory.reclaim` demande au noyau de récupérer environ 100 Mo dans le cgroup (best-effort), de manière proactive. Utile pour un service qui veut rendre du cache après un gros traitement ou pour tester le reclaim sans attendre la pression. Coûteux (scan, I/O éventuelle) ; ne l'utilisez pas en boucle sur le hot path. Vérifiez le support : si le fichier n'existe pas, le noyau est plus ancien. La demande porte sur les pages récupérables du cgroup (page cache propre, anonyme si swap autorisé, slab récupérable attribué) ; si la quantité demandée excède ce qui est récupérable, le noyau fait au mieux, peut ne pas atteindre la cible et, selon la version, faire échouer l'écriture. Mesurez `memory.current` et `memory.stat` avant et après plutôt que de vous fier au code retour seul.

**`memory.peak`** : pic depuis la création, utile pour dimensionner et détecter les dérives. Remise à zéro par écriture (si supportée) après un redémarrage ou un cycle. En Kubernetes, les métriques de working set et de RSS complètent.

## 5.3 Pression : PSI et indicateurs

`memory.pressure` (par cgroup) et `/proc/pressure/memory` (global) exposent :

- `some avg10/avg60/avg300 = X` : pourcentage de temps où au moins une tâche a été retardée par un manque de mémoire (reclaim, attente) ; un `some` élevé indique que la pression affecte le service.
- `full` : pourcentage de temps où **toutes** les tâches non inactives ont été retardées ; plus grave, spécifique à la mémoire (pas de `full` pour CPU). Un `full` non nul est un signal d'alerte fort (l'application ne peut pas progresser à cause de la mémoire).

PSI est plus fiable que le simple taux d'occupation : un cache de 90 % avec `full=0` peut être sain ; 70 % avec `full` élevé indique un vrai problème (reclaim, fragmentation, swap). Utilisez PSI pour les alertes et pour corréler avec la latence applicative : `some`/`full` augmentent souvent **avant** l'OOM.

**`allocstall` et `pgscan/pgsteal`** : `/proc/vmstat` et `memory.stat` montrent l'activité de reclaim. Beaucoup de `pgscan`/`pgsteal` avec peu de progrès ou un `allocstall` élevé signalent un manque de pages récupérables ou une pression directe. `pgmajfault` élevé = I/O de pages (swap ou fichier), `workingset_refault` élevé = pages récupérées puis rechargées, ce qui indique un working set plus grand que la mémoire disponible ou une mauvaise protection.

**Un scénario chiffré pour lire ces compteurs.** Imaginons un cgroup avec `memory.max=512M`, `memory.swap.max=0`, qui exécute un service ayant 300 Mio d'anonyme vivant et lit un fichier de 1 Gio en boucle. `memory.current` se stabilise autour de 512 Mio : 300 Mio d'anon non récupérables et environ 212 Mio de page cache. À chaque nouveau bloc lu, le noyau facture une page de fichier, dépasse `max`, déclenche un reclaim qui évince les pages de fichier les plus anciennes (`pgscan`/`pgsteal` augmentent, `pgsteal` porte sur `file`), et la lecture continue : pas d'OOM, mais des `pgscan` élevés en continu et un `workingset_refault_file` non nul si le fichier est relu avant d'avoir été entièrement parcouru. Le service survit, mais son débit est plafonné par le scan du reclaim.

Même cgroup, mais le service a maintenant 500 Mio d'anonyme et ne lit plus qu'un fichier de 10 Mio : `memory.current` monte à 512 Mio avec 500 Mio d'anon et 12 Mio de fichier. Le reclaim ne trouve plus que quelques pages de fichier propres à évincer ; une fois épuisées, `memory.events` incrémente `max`, le reclaim échoue, puis `oom`/`oom_kill` apparaissent et un processus meurt. Dans le premier cas, `pgsteal` progresse et `memory.events oom` reste à 0 ; dans le second, `pgscan` explose sans que `pgsteal` suive, puis l'OOM tranche. Un tableau de diagnostic utile consiste à comparer, sur une fenêtre, les deltas de `pgscan` et `pgsteal`, la part `file` vs `anon` de `memory.stat`, et `workingset_refault_*` : si `pgsteal` est majoritairement du fichier et que le working set anon tient sous la limite, il s'agit de pression de cache normale ; si le ratio `pgsteal/pgscan` s'effondre et que l'anon approche `max`, l'OOM est proche.

**Attention aux métriques cumulatives.** `memory.events` et `memory.stat` sont cumulatifs depuis la création du cgroup : un `oom_kill` à 3 peut dater de trois redémarrages. En Prometheus/cAdvisor, utilisez des fonctions de dérivée et des fenêtres adaptées ; sur un cgroup recréé à chaque redémarrage de conteneur, les compteurs repartent à zéro, ce qui peut masquer un incident récurrent. Corrélez toujours avec les événements Kubernetes, `dmesg` et les redémarrages du pod pour distinguer un problème persistant d'un événement ancien.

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

**Lire un rapport OOM du noyau.** `dmesg -T` ou `journalctl -k` contient un bloc du type suivant :

```text
oom-kill:constraint=CONSTRAINT_MEMCG,nodemask=(null),cpuset=cri-containerd-abc.scope,
mems_allowed=0,oom_memcg=/kubepods.slice/kubepods-burstable.slice/pod123,
task_memcg=/kubepods.slice/kubepods-burstable.slice/pod123/cri-containerd-abc.scope,
task=java,pid=4242,uid=1000
Memory cgroup out of memory: Killed process 4242 (java) total-vm:8320000kB,
anon-rss:524000kB, file-rss:12288kB, shmem-rss:4096kB, UID:1000 pgtables:1024kB
oom_score_adj:0
```

La ligne `oom-kill` est la plus informative. `constraint=CONSTRAINT_MEMCG` indique un OOM de cgroup (par opposition à `CONSTRAINT_NODE` ou `CONSTRAINT_CPUSET`) ; `oom_memcg` désigne le cgroup dont la limite a été franchie, tandis que `task_memcg` est le cgroup où réside la victime. Les deux peuvent différer : un processus d'un sous-cgroup enfant peut être tué parce que le cgroup parent a atteint sa limite, ce qui explique qu'un conteneur semble « sous sa limite » alors que le pod ou la racine a déclenché l'OOM. `task=java,pid=4242,uid=1000` identifie la victime. Sur la seconde ligne, `anon-rss` est le poste qui ne peut pas être récupéré sans swap ; `file-rss` est du page cache mappé, récupérable en théorie ; `shmem-rss` est du tmpfs/shmem, swappable seulement si le swap l'autorise ; `total-vm` peut être énorme sans lien avec la consommation réelle. `pgtables` rappelle le coût des tables de pages. `oom_score_adj` montre la politique appliquée à la victime.

Le **choix de la victime** est fait par `oom_badness()` : le noyau somme les pages résidentes (anon, fichier, shmem), le swap et les tables de pages, normalise par la taille du domaine (nœud ou cgroup), puis applique `oom_score_adj`. Un processus qui a `oom_score_adj=-1000` obtient un score nul dans ce domaine et n'est pas choisi en priorité ; un processus à +1000 est choisi presque toujours. En OOM de cgroup, la sélection se limite aux tâches du cgroup et de ses descendants ; en OOM global, elle porte sur toutes les tâches éligibles du nœud, avec une préférence pour les processus qui ont consommé le plus et, historiquement, une petite immunité pour les tâches privilégiées. `memory.oom.group=1` change la logique : au lieu de sélectionner une victime unique, le noyau tue **toutes les tâches du cgroup** et incrémente `oom_group_kill` ; c'est le comportement attendu pour un conteneur ou un pod dont tous les processus partagent le même cycle de vie. Sans `oom.group`, un processus auxiliaire peut survivre à la mort du processus principal, laissant un conteneur « zombie » incohérent jusqu'au redémarrage.

Enfin, le noyau possède un **`oom_reaper`** : après avoir envoyé `SIGKILL`, un thread noyau tente de libérer la mémoire de la victime (unmap de `mm`) sans attendre qu'elle ait fini de mourir, car un processus bloqué en I/O ou en état `D` peut tarder à disparaître. Le message « Killed process » est donc émis avant que la mémoire soit réellement libérée ; dans les instants qui suivent, des allocations peuvent encore échouer et un second OOM peut être déclenché contre une autre tâche, d'où les doubles `oom_kill` observés dans les incidents. Un processus bloqué en `D` peut produire une série d'`oom`/`oom_kill` pour la même cause. Lire `memory.events` (`oom`, `oom_kill`, `oom_group_kill`) et les lignes `dmesg` dans l'ordre chronologique permet de reconstituer cette séquence, en se rappelant que chaque redémarrage de conteneur recrée un cgroup et remet ses compteurs à zéro.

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

### Programme et commandes prêts à copier

Ce programme alloue 1 MiB toutes les 100 ms et le touche. Lancez-le dans un cgroup limité à 200 MiB avec une demande de 300 MiB pour provoquer un OOM contrôlé.

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static void attendre_ms(long ms) {
    struct timespec ts = { .tv_sec = ms / 1000, .tv_nsec = (ms % 1000) * 1000000L };
    nanosleep(&ts, NULL);
}

int main(int argc, char **argv) {
    size_t mb = argc > 1 ? strtoul(argv[1], NULL, 10) : 300;
    char **chunks = calloc(mb, sizeof(*chunks));
    if (!chunks) { perror("calloc"); return 1; }
    for (size_t i = 0; i < mb; i++) {
        chunks[i] = malloc(1UL << 20);
        if (!chunks[i]) { perror("malloc"); return 1; }
        memset(chunks[i], 1, 1UL << 20);
        printf("alloué %zu MiB\n", i + 1);
        fflush(stdout);
        attendre_ms(100);
    }
    return 0;
}
```

Compilez puis lancez le service transient (machine de test uniquement) :

```bash
gcc -O2 -Wall -Wextra -o /tmp/oom_alloc /tmp/oom_alloc.c
sudo systemd-run --unit=oomdemo \
  -p MemoryHigh=150M -p MemoryMax=200M -p MemorySwapMax=0 -p MemoryOOMGroup=yes \
  /tmp/oom_alloc 300
sleep 4
CG=$(systemctl show -p ControlGroup --value oomdemo.service | sed 's#^/##')
echo "/sys/fs/cgroup/$CG"
watch -n 0.5 "cat /sys/fs/cgroup/$CG/memory.current; cat /sys/fs/cgroup/$CG/memory.events; cat /sys/fs/cgroup/$CG/memory.pressure"
```

Dans un autre terminal, relevez le pic et l'événement OOM :

```bash
CG=$(systemctl show -p ControlGroup --value oomdemo.service | sed 's#^/##')
cat "/sys/fs/cgroup/$CG/memory.peak"
cat "/sys/fs/cgroup/$CG/memory.events"
grep -E 'anon |file |shmem |slab ' "/sys/fs/cgroup/$CG/memory.stat"
journalctl -u oomdemo --no-pager | tail -30
systemctl status oomdemo --no-pager
```

Le compteur `oom_kill` de `memory.events` augmente et le service finit en échec (`status=137/KILL`, `oom-kill`). Si aucune pression n'apparaît avant 300 MiB, vérifiez que vous êtes bien dans le cgroup (`memory.max` dans le `cat`), que le service n'a pas été lancé hors scope et que `memory.swap.max=0`. Pour tester `memory.high` seul, retirez `MemoryMax` et relancez : les allocations ralentissent mais ne sont pas tuées, et `memory.events` montre `high` qui augmente. Nettoyez avec `sudo systemctl reset-failed oomdemo.service` ou `sudo systemctl stop oomdemo.service` si besoin.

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

1. `high` déclenche du throttling et un reclaim plus agressif sans tuer directement :
    - `max` est une limite dure qui déclenche reclaim puis OOM du cgroup si la mémoire ne peut être récupérée.

2. Parce que `memory.current` inclut le page cache, shmem, slab, sockets, tables de pages et piles comptabilisés dans le cgroup :
    - Lire ou mapper un fichier augmente le cache compté dans le groupe.

3. Parce que PSI mesure le temps réel perdu à cause de la pression (reclaim, attentes), alors que le taux d'occupation ne dit pas si le système souffre : un cache élevé peut être sain, une pression élevée est un problème direct.

4. Parce qu'un pod est une unité de vie :
    - Laisser survivre un processus secondaire après la mort du processus principal crée un état incohérent.
    - Tuer tout le groupe simplifie le redémarrage et la cohérence.

5. Parce que les limites du parent ou du nœud peuvent être atteintes, ou un OOM global peut survenir :
    - Les pages comptées dans d'autres cgroups (shmem partagé) ou la contrainte de nœud peuvent aussi affecter le processus.


> **À retenir**
> - **`high` lisse et throttlé, `max` tue, `low/min` protègent, `swap.max` borne le swap, `oom.group` tue le groupe.**
> - **Le reclaim direct et le writeback créent des pics ; PSI (`some`/`full`) est le signal d'alerte.**
> - **L'OOM n'est pas seulement une question de RSS** : page cache, shmem, slab, hiérarchie et nœud comptent.
> - **Dimensionnez avec les pics, testez la saturation, surveillez les événements.**
