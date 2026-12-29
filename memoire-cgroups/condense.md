# Version condensée — Mémoire Linux & cgroups

Ce parcours essentiel se lit en 2 à 4 heures et reprend les neuf modules du cours dans l'ordre. Chaque chapitre condense un module, donne les définitions, les analogies et les chiffres utiles, puis renvoie au cours complet pour les démonstrations détaillées et les travaux pratiques.

## 1. Les bases indispensables de la mémoire Linux

### 1.1 Ce que l'on compte : unités, pages et adresses

Tout diagnostic mémoire commence par une question d'unité. Un **bit** vaut 0 ou 1, un **octet** (*byte*) regroupe huit bits, et une adresse mémoire désigne un octet. Le processeur ne manipule pas la RAM octet par octet : il la découpe en **pages**, presque toujours de **4 Kio** (4 096 octets) sur x86-64 et ARM64. Cette page est à la fois l'unité de traduction, d'allocation, de protection et de remplacement. Une page de 4 Kio, c'est 32 768 bits ; 1 Mio représente 256 pages ; 1 Gio en contient 262 144. Une **huge page** de 2 Mio couvre à elle seule 512 pages ordinaires.

Les notations binaires et décimales cohabitent et piègent les calculs. Un **Kio** vaut 1 024 octets, un **Mio** 1 048 576, un **Gio** 1 073 741 824, alors qu'un kilo-octet décimal vaut 1 000 octets. Linux, `/proc/meminfo` et `free` calculent souvent en puissances de 1 024 tout en affichant `kB` ou `M`. En Kubernetes, `512Mi` et `512M` ne désignent pas la même quantité. Pour éviter un dimensionnement faux de quelques pourcents, convertissez en octets bruts ou utilisez les suffixes binaires explicites (`Ki`, `Mi`, `Gi`) ; en cgroup v2, les fichiers `memory.*` attendent des octets et acceptent `K`, `M`, `G` au sens binaire.

Il faut ensuite distinguer trois objets que l'on confond facilement :

- **L'espace virtuel** : l'ensemble des adresses qu'un processus a le droit d'utiliser. Chaque processus possède le sien, et deux processus peuvent afficher la même adresse virtuelle sans partager la donnée.
- **La mémoire physique** : les octets réellement installés dans les barrettes, numérotés de façon unique sur la machine.
- **Le bus mémoire** : le chemin matériel qui transporte requêtes et données entre processeur, caches, RAM et périphériques. Ce n'est pas un stockage, seulement une route.

Une analogie tient en une image : chaque service d'une entreprise appelle un client par un numéro interne (« dossier 42 »). C'est l'**adresse virtuelle**. Un annuaire propre au service (**la table de pages**) traduit ce numéro en une étagère physique (« travée 7, casier 12 »), l'**adresse physique**. Le couloir et le chariot qui déplacent les dossiers sont le **bus**. Deux services peuvent avoir chacun leur « dossier 42 », pointant vers le même casier s'ils partagent volontairement un document.

**Piège n°1** : croire que la taille virtuelle (`VmSize`, `VSZ`) mesure la RAM consommée. Un programme qui réserve 10 Gio par `mmap` affiche aussitôt une taille virtuelle de 10 Gio, alors que son RSS peut rester à quelques Mio tant qu'aucune page n'est touchée. La réservation est un droit d'accès, pas une consommation. **Piège n°2** : mélanger Mio et Mo dans un budget, ou comparer un quota Kubernetes décimal avec un `memory.max` binaire.

[Approfondir : unités et adresses →](cours-complet.html#p1-ce-que-lon-compte-bits-octets-kio-mio-et-gio)

### 1.2 Traduire une adresse : MMU, tables de pages et TLB

Un programme ne voit jamais d'adresse physique. À chaque accès, la **MMU** (*Memory Management Unit*) traduit l'adresse virtuelle. Elle consulte d'abord le **TLB** (*Translation Lookaside Buffer*), un petit cache matériel de traductions récentes. En cas de succès, l'accès est immédiat ; sinon, la MMU effectue un **page walk** dans les tables de pages, niveau après niveau. Sur x86-64 en mode 48 bits, l'adresse se découpe en cinq champs : index **PGD** (bits 47 à 39), **PUD** (38 à 30), **PMD** (29 à 21), **PTE** (20 à 12), puis offset dans la page (11 à 0). Chaque table contient 512 entrées de 8 octets, soit exactement 4 Kio. Le registre `CR3` pointe vers la table racine du processus courant.

Chaque entrée porte l'adresse de la structure suivante, ou du cadre physique final, accompagnée de bits de contrôle : *present*, *writable*, *user*, *executable*, *accessed*, *dirty*. Une entrée PMD peut aussi pointer directement vers une page de 2 Mio : c'est le mécanisme des grandes pages, qui économise une table PTE entière et 512 entrées. Le TLB ne met en cache que des traductions, pas des données ; lorsqu'une PTE change, le noyau doit invalider les copies des autres cœurs via un **TLB shootdown**, ce qui rend les `munmap` massifs ou les changements de protection coûteux sur les machines multi-cœurs.

Une **VMA** (*Virtual Memory Area*, `vm_area_struct`) est une plage contiguë d'adresses virtuelles partageant protections et origine : fichier, anonyme, tas, pile, segment partagé. Une VMA n'est pas de la mémoire physique, c'est une **règle de mappage**. Le fichier `/proc/<pid>/maps` en affiche une ligne par VMA avec début, fin, permissions, offset, périphérique, inode et nom de fichier. Un `mmap` de 1 Gio crée une VMA de 1 Gio sans allouer une seule page ; le premier accès déclenche le défaut de page qui installe la traduction.

**Exemple chiffré** : 256 Mio d'anonyme en pages de 4 Kio représentent 65 536 pages, donc 128 tables PTE de 4 Kio = 512 Kio, plus les niveaux supérieurs. Le coût des tables est d'environ 0,2 % pour un grand mapping linéaire, mais il grimpe avec des dizaines de milliers de petits mappings dispersés. Les tables de pages sont comptées dans `PageTables` et, en cgroup, dans `pagetables` (inclus dans `kernel`).

**Piège** : confondre nombre de VMA et nombre de pages. Un processus avec 100 000 petits mappings peut consommer peu de RSS mais beaucoup de tables ; une seule VMA de 100 Gio peut ne contenir aucune page résidente.

[Approfondir : tables de pages et TLB →](cours-complet.html#p4-tables-de-pages-et-hierarchie-pgdpudpmdpte)

### 1.3 Page faults, copy-on-write et familles de pages

Un **page fault** (défaut de page) n'est pas une erreur fatale : c'est le mécanisme normal d'allocation paresseuse. Le processeur lève une exception quand la traduction manque ou que la protection interdit l'accès. Le noyau cherche la VMA couvrant l'adresse, vérifie les droits, puis fabrique ou installe la page avant de relancer l'instruction fautive. Si aucune VMA ne couvre l'adresse, le processus reçoit `SIGSEGV` : c'est un vrai bug.

On distingue trois familles principales :

- **Défaut mineur** : la page est déjà en RAM (page cache ou page résidente), il ne manque que l'entrée PTE. Coût typique : autour de la microseconde.
- **Défaut majeur** : il faut lire la page depuis le stockage ou le swap. Le processus attend l'I/O ; coût de l'ordre de quelques dizaines de microsecondes sur SSD à la milliseconde sur disque.
- **Défaut d'allocation** : pour une page anonyme touchée en écriture, le noyau alloue une page, la met à zéro et l'installe. Une lecture d'anonyme neuf peut se contenter de la page zéro partagée en lecture seule.

Le **copy-on-write (COW)** explique l'économie du `fork`. Le noyau copie les tables de pages, fait pointer père et fils vers les mêmes pages physiques, retire le droit d'écriture et incrémente le compteur de références. Tant que personne n'écrit, le partage est réel. Au premier accès en écriture, le défaut de protection déclenche une copie de 4 Kio pour le seul fautif. **Exemple** : un père possède 100 Mio ; le fils en écrit 10 Mio. Le RSS du fils inclut les 100 Mio (partagés et privés), mais son USS n'augmente que de 10 Mio. Le COW est donc un partage temporaire, pas une duplication immédiate.

Les quatre grandes familles de pages déterminent tout le reste : **anonyme** (tas, pile, `mmap` privé anonyme, swappable si un swap existe), **fichier** (page cache adossé à un stockage, récupérable), **shmem** (tmpfs, `/dev/shm`, `memfd`, page cache sans fichier disque, swappable), et **noyau/slab** (structures du noyau, partiellement récupérables). À cela s'ajoutent les tables de pages, les piles noyau et les huge pages. Une page shmem mérite une attention particulière : elle est facturée au cgroup qui l'a créée ou allouée, même si un autre cgroup la mappe.

**Piège** : croire qu'il faut supprimer les page faults. Un démarrage de service en génère des milliers, c'est normal ; ce qui compte, c'est leur type, leur fréquence et la page concernée. Des défauts majeurs continus en régime stable signalent un accès disque ou swap subi.

[Approfondir : page fault et COW →](cours-complet.html#p5-page-fault-mineur-majeur-et-copy-on-write)

### 1.4 Comptabilité et lecture des outils de base

Toute lecture mémoire commence par trois questions : **de quel type de page parle-t-on ?**, **dans quel périmètre est-elle comptée ?** (processus, cgroup, nœud), **quelle politique de reclaim s'applique ?** (récupérable sans I/O, swappable, verrouillée, non récupérable). Un diagnostic qui saute ces questions accuse le mauvais coupable.

Les indicateurs processus ne mesurent pas la même chose. Le **RSS** (*Resident Set Size*) compte les pages résidentes mappées, pages partagées incluses : additionner les RSS de dix processus qui mappent la même bibliothèque compte dix fois les mêmes pages. Le **PSS** (*Proportional Set Size*) divise chaque page partagée par le nombre de mappeurs ; sa somme approche la mémoire physique réellement utilisée par l'ensemble. L'**USS** (*Unique Set Size*) ne garde que le privé : `Private_Clean + Private_Dirty` dans `smaps_rollup`. Le **working set** d'un cgroup vaut environ l'usage moins le cache fichier inactif.

À l'échelle du système, la jauge **`MemAvailable`** est le meilleur indicateur de marge : elle estime ce qu'une nouvelle charge peut consommer sans swapper, en pondérant le cache récupérable. `MemFree` seul est trompeur, car le noyau utilise la RAM libre pour le page cache. `Cached` contient généralement `Shmem` ; `Slab` se décompose en `SReclaimable` et `SUnreclaim`. Un serveur avec 90 % de RAM occupée mais un `MemAvailable` confortable et une pression nulle est sain.

Un **cgroup** (*control group*) regroupe des processus et expose des compteurs dans `/sys/fs/cgroup` : `memory.current` (hors swap), `memory.stat` (détail `anon`, `file`, `shmem`, `kernel`), `memory.events`, `memory.pressure`. En `memory.stat`, `shmem` est inclus dans `file`, et `slab`, `sock`, `pagetables`, `kernel_stack` sont inclus dans `kernel` : additionner le détail et les totaux double compte.

Quelques commandes de base suffisent : `free -h` et `/proc/meminfo` pour la vue nœud ; `grep -E 'Rss|Pss|Private|Shared|Swap' /proc/<pid>/smaps_rollup` pour un processus ; `cat /proc/<pid>/cgroup`, `systemd-cgls` et `cat /sys/fs/cgroup/<chemin>/memory.stat` pour le cgroup. **Exemple chiffré** : trois processus mappent un segment shmem de 100 Mio et possèdent chacun 20 Mio privés. Chaque RSS vaut 120 Mio (somme 360 Mio), chaque PSS 20 + 100/3 ≈ 53 Mio (somme 160 Mio, exacte), chaque USS 20 Mio. Le cgroup créateur du segment ne compte les 100 Mio qu'une fois.

**Piège majeur** : comparer la somme des RSS d'un serveur à `MemTotal`, ou le RSS d'un processus à `memory.current` de son cgroup. Les périmètres, les pages partagées et la comptabilité du cache diffèrent.

> **À retenir**
> - La mémoire se compte en pages de 4 Kio ; adresse virtuelle et adresse physique sont deux choses distinctes.
> - La MMU traduit via PGD, PUD, PMD, PTE, avec le TLB comme cache ; la VMA est une règle, pas de la RAM.
> - Le page fault crée les mappings à la demande : mineur, majeur, allocation, COW.
> - Quatre familles de pages (anonyme, fichier, shmem, noyau) se comptent et se récupèrent différemment.
> - `MemAvailable` et la composition priment sur `MemFree` ; RSS surestime le partage, PSS le répartit, USS isole le privé.

[Approfondir : cgroup v2 et outils de base →](cours-complet.html#p10-cgroup-v2-et-lire-les-outils-de-base)

## 2. Modèle mémoire Linux et comptabilité

### 2.1 Du virtuel au physique : VMA, PTE et allocation paresseuse

Ce chapitre applique les bases à des cas mesurables. Chaque processus possède un `mm_struct`, un ensemble de VMA et des tables de pages. Le noyau décrit chaque page physique par un `struct page` (ou un folio pour un groupe de pages) : compteur de références, état, appartenance à un cgroup, éventuel mappage. Ces métadonnées ne sont pas gratuites : `struct page` pèse une soixantaine d'octets par page de 4 Kio, soit environ 1,6 % de la RAM physique, ce qui approche le gibioctet sur une machine de 64 Gio. Les tables de pages, les piles noyau, les slab caches et les sockets complètent une mémoire noyau qu'il faut savoir lire.

Le trajet d'un défaut de page mérite d'être connu par étapes. Le matériel lève `#PF`, le noyau prend le verrou d'espace d'adressage (`mmap_lock`), cherche la VMA, vérifie la protection, puis appelle le gestionnaire adapté : allocation anonyme, lecture de fichier via le page cache, gestion d'écriture COW. Ensuite seulement, la PTE est installée et l'instruction relancée. Les coûts se mesurent en `minflt`/`majflt` (compteurs cumulatifs de `/proc/<pid>/stat`) ou dans `/proc/vmstat` (`pgfault`, `pgmajfault`). Un pic au démarrage est normal ; une hausse continue de défauts majeurs en régime signale un working set qui ne tient pas en RAM ou un stockage trop lent.

**Exemple chiffré complet : 1 Gio d'anonyme, du `mmap` au compteur.** Un programme réserve 1 Gio avec `mmap(MAP_PRIVATE|MAP_ANONYMOUS)` : `VmSize` augmente d'un gibioctet, mais `Rss`, `PageTables` et `memory.stat: anon` ne bougent pas. Une première lecture peut mapper la page zéro partagée ; la première écriture dans chaque page alloue 4 Kio et les facture au cgroup. À la fin du parcours, si rien n'a été swappé, le RSS atteint environ 1 Gio, les tables PTE environ 2 Mio, et `anon` du cgroup grimpe d'autant. Si le processus se contente de réserver 10 Gio sans les toucher, `VmSize` est énorme mais la consommation réelle reste minuscule : chercher une fuite dans `VmSize` conduit à une fausse alerte.

Les types de pages se comportent différemment sous pression. L'anonyme privé n'est récupérable que via le swap ; sans swap, il reste ou déclenche un OOM. Le fichier propre s'évince presque gratuitement ; le fichier sale attend le writeback. Le shmem est swappable mais facturé au créateur. Le noyau/slab est partiellement récupérable (`dentry`, `inode`) et partiellement non récupérable. C'est pourquoi un `memory.current` élevé peut cacher une situation saine (beaucoup de cache propre) ou critique (beaucoup d'anonyme non swappable).

**Piège** : regarder `memory.current` sans lire `memory.stat`. Si `file - shmem` propre et `inactive_file` dominent, la marge est bonne ; si `anon` ou `shmem` dominent avec `swap.max=0`, la marge réelle est faible. Autre piège : croire qu'un accès en lecture à une page anonyme neuve alloue toujours une page privée. Ce n'est pas le cas tant qu'on n'écrit pas.

[Approfondir : de l'adresse virtuelle à la page →](cours-complet.html#11-de-ladresse-virtuelle-a-la-page-physique)

### 2.2 RSS, PSS, USS : trois chiffres, trois questions

Les trois indicateurs répondent à trois questions différentes : « qu'est-ce qui est mappé et résident chez ce processus ? » (RSS), « quelle est sa contribution proportionnelle au partage ? » (PSS), « que libérerait sa mort ? » (USS). `RssAnon`, `RssFile` et `RssShmem` ventilent le RSS ; `VmHWM` donne le pic historique de RSS, `VmSwap` la part sortie en swap, `Locked` la part verrouillée. `smaps_rollup` agrège tout cela sans parcourir le détail ligne par ligne, mais lit malgré tout les PTE et prend le `mmap_lock` : mieux vaut l'interroger à intervalle raisonnable, et réserver `smaps` complet à une enquête ponctuelle.

**Formules à retenir.** Pour une page physique mappée par `n` processus, le RSS la compte une fois dans chacun des `n` processus, le PSS pour `1/n` dans chacun, et l'USS la compte en entier seulement si `n = 1`. Pour un ensemble de processus : `somme(RSS) ≥ somme(PSS) ≈ mémoire physique des pages mappées`. Le PSS dépend du nombre de mappeurs : si 90 des 100 processus qui partagent une bibliothèque meurent, le PSS des dix survivants augmente brutalement sans qu'une seule page ait été allouée. Il faut donc lire la somme des PSS, pas la variation d'un PSS isolé.

**Calcul guidé.** Trois processus A, B et C partagent une bibliothèque de 60 Mio et un segment shmem de 40 Mio mappé par A et B seulement ; chacun a 10 Mio privés. Pour A : RSS = 10 + 60 + 40 = 110 Mio, PSS = 10 + 60/3 + 40/2 = 50 Mio, USS = 10 Mio. Pour C : RSS = 70 Mio, PSS = 30 Mio, USS = 10 Mio. Somme des PSS = 130 Mio, soit exactement 30 Mio privés + 60 Mio de bibliothèque + 40 Mio de shmem, chaque page physique comptée une fois. Somme des RSS = 290 Mio : le même contenu apparaît plusieurs fois. Somme des USS = 30 Mio : uniquement ce qui disparaîtrait si les trois processus mouraient ensemble.

Une recette de diagnostic évite les erreurs classiques : (1) `free -h` et `/proc/meminfo` pour la marge réelle du nœud ; (2) `ps -eo pid,rss,comm --sort=-rss | head` pour repérer les gros RSS ; (3) `smaps_rollup` pour séparer privé et partagé ; (4) comparer `somme(PSS)` et `somme(RSS)` : un écart énorme signale du partage, pas une fuite ; (5) descendre au cgroup avec `memory.stat` pour voir si `file`/`shmem` ou `anon` domine ; (6) lire `memory.events` et `memory.pressure` pour savoir si le noyau a réellement souffert.

**Piège** : voir le RSS monter sur un fichier mappé ou une bibliothèque et conclure à une fuite. Vérifiez `Private_*` (ce qui disparaîtrait) et `Shared_*` (ce qui survit grâce aux autres). **Piège inverse** : tuer le processus au plus gros RSS alors qu'il ne fait que mapper des pages partagées ; le cgroup ou l'USS aurait montré une tout autre réalité.

[Approfondir : lire la mémoire d'un processus →](cours-complet.html#12-lire-la-memoire-dun-processus)

### 2.3 free, MemAvailable et overcommit

`free` résume `/proc/meminfo` en une ligne lisible. `total` correspond à `MemTotal`, `free` à `MemFree`, `buff/cache` mélange `Buffers`, `Cached`, `Shmem` et une partie du slab récupérable, et `available` reprend l'estimation `MemAvailable`. Cette dernière n'est pas `MemFree + Cached` : le noyau la calcule en pondérant le page cache actif et inactif, le slab récupérable et les réserves de watermarks. Sur une machine de 16 Gio, voir 1 Gio de `free` et 10 Gio d'`available` est parfaitement sain : le cache occupe ce qui serait sinon perdu.

**Exemple de lecture.** Sur un hôte de 64 Gio : `MemFree` 1 Gio, `MemAvailable` 44 Gio, `Cached` 40 Gio dont `Shmem` 2 Gio, `SReclaimable` 3 Gio, `Slab` 4 Gio. Le faible `MemFree` n'est pas une alerte ; `MemAvailable` montre une réelle marge. En revanche, si `MemAvailable` tombe bas, si `Shmem` ou `SUnreclaim` grimpent, ou si `Dirty`/`Writeback` restent hauts, la contrainte est réelle. Un service à 90 % d'occupation saine (cache chaud) et un service à 70 % déjà en difficulté (anonyme non swappable + shmem + slab non récupérable) ne se diagnostiquent pas de la même façon.

L'**overcommit** décrit la politique d'acceptation des réservations virtuelles au-delà de la RAM. `vm.overcommit_memory=0` (heuristique, défaut) accepte les demandes plausibles et refuse les extravagantes. À `1` (« toujours »), presque tout est accepté et l'échec survient au page fault, sous forme d'OOM ou d'`ENOMEM`. À `2` (strict), l'engagement total est plafonné par `CommitLimit` (calculé depuis la RAM, le swap et `overcommit_ratio`/`overcommit_kbytes`) : une réservation qui dépasse échoue immédiatement à l'appel, même si la RAM est libre. `Committed_AS` suit cet engagement virtuel ; le comparer à `CommitLimit` n'a de sens qu'en mode strict.

**Exemple chiffré.** Machine de 8 Gio, swap 4 Gio, `CommitLimit` à 8 Gio. Un service réserve 6 Gio mais n'en touche que 1 Gio : les modes 0 et 1 acceptent, et la consommation réelle reste 1 Gio. Une seconde réservation de 4 Gio est refusée en mode 2 (`Committed_AS` atteindrait 10 Gio), alors qu'elle passerait en mode heuristique. Le risque de l'overcommit n'est donc pas le refus immédiat, mais la **faute différée** : le programme croit avoir réservé, puis meurt au moment où il touche la mémoire.

**Piège** : interpréter un `ENOMEM` à l'appel comme un manque de RAM libre alors que `MemAvailable` est confortable. Vérifiez d'abord `vm.overcommit_memory`, `CommitLimit`, puis la limite du cgroup. **Piège** : alerter sur `used` ou `MemFree` sans regarder `available`, `Shmem`, `SUnreclaim` et la pression.

[Approfondir : vue système, meminfo et overcommit →](cours-complet.html#13-vue-systeme-procmeminfo-free-et-overcommit)

### 2.4 OOM score et méthode de diagnostic

Quand le noyau doit sacrifier un processus, il calcule un **`oom_score`** via `oom_badness()` : pages résidentes, swap, tables de pages, normalisés par la taille du domaine, puis facteur dérivé de `oom_score_adj` (de -1000 à +1000). Un ajustement de -1000 rend la tâche inéligible à l'**OOM global** ; il ne la protège ni d'un OOM de cgroup, ni d'un `cgroup.kill`, ni d'un `SIGKILL`. Un ajustement positif la rend prioritaire à l'abattage. Le noyau distingue l'OOM global (`CONSTRAINT_NODE` dans `dmesg`) de l'OOM de cgroup (`CONSTRAINT_MEMCG`) ; cette distinction est la première chose à vérifier dans un incident.

L'outillage courant se résume à quelques gestes : `cat /proc/<pid>/oom_score`, `choom -p <pid> -n <adj>`, `cat /proc/vmstat | grep -E 'pgfault|pgmajfault|pgscan|pgsteal|allocstall|oom_kill'`, `cat /sys/fs/cgroup/<chemin>/memory.stat`, `memory.events` et `memory.pressure`. Tous les compteurs de `vmstat`, de `memory.events` et de `memory.stat` sont **cumulatifs** : lisez-les en delta sur une fenêtre, jamais comme une valeur instantanée.

**Scénario guidé.** Un conteneur avec `memory.max=512M`, `memory.swap.max=0` a 300 Mio d'anonyme et lit un fichier de 1 Gio en boucle. `memory.current` reste collé autour de 512 Mio, mais `anon` tourne autour de 300 Mio et `file` autour de 212 Mio : le reclaim évince du cache propre en continu, `pgscan` et `pgsteal` augmentent, `memory.events max` s'incrémente parfois, mais `oom` reste à zéro. Le service survit, avec un débit éventuellement plafonné. Si l'anonyme monte à 500 Mio, il ne reste presque plus de cache à évincer : `max` s'incrémente, `pgsteal` stagne, puis `oom`/`oom_kill` apparaissent. La même limite de 512 Mio produit donc deux issues opposées selon la composition des pages, pas selon leur seul total.

**Piège** : comparer `Committed_AS` à `CommitLimit` en mode heuristique, ou croire qu'un `oom_score_adj=-1000` met un service à l'abri d'un OOM de cgroup. **Piège** : regarder uniquement le processus ou le chiffre global sans lire la composition `anon`/`file`/`shmem`/`kernel` et la pression. La méthode complète consiste à relier `free`/`meminfo`, `smaps_rollup`, `memory.stat`, `memory.events` et `memory.pressure` dans cet ordre, en vérifiant toujours le périmètre.

> **À retenir**
> - Le virtuel décrit un droit ; le RSS décrit ce qui est en RAM ; le PSS répartit le partage ; l'USS isole le privé.
> - `smaps_rollup` distingue `Private_*` et `Shared_*` ; `somme(PSS)` estime la mémoire physique réelle.
> - `MemAvailable` est l'indicateur de marge ; `MemFree` bas est normal avec un cache chaud.
> - L'overcommit déplace le risque vers la faute différée ; `CommitLimit` ne s'applique qu'en mode strict.
> - L'OOM se diagnostique par le niveau (`MEMCG` ou `NODE`), la composition des pages, les compteurs en delta et la pression.

[Approfondir : TP 1 et méthode →](cours-complet.html#14-tp-1-mesurer-et-attribuer-la-memoire-dun-processus)

## 3. Page cache, mmap, writeback et swap

### 3.1 Le cycle de vie d'une page de fichier

Le **page cache** est la mémoire que le noyau consacre aux fichiers et aux shmem pour éviter de relire le stockage. Quand un programme lit un fichier, le noyau tente de servir la demande depuis ce cache ; s'il manque des pages, il lit le stockage, souvent en anticipant plusieurs pages voisines (**readahead**). Les pages lues sont **propres** (*clean*) : elles correspondent exactement au contenu du disque et peuvent être évincées sans aucune I/O. Une écriture via `write` ou `mmap` les rend **sales** (*dirty*) ; elles doivent alors passer par le **writeback** (écriture asynchrone vers le stockage) avant de pouvoir partir proprement.

Le cycle complet d'une page de 4 Kio comporte six états : absente du cache → propre et inactive après lecture → propre et active après réutilisation → sale après écriture → en cours de writeback → propre à nouveau après écriture, puis éventuellement évincée sous pression. Chaque transition a une signature observable : `pgmajfault` et `pgpgin` augmentent à la lecture froide, `Dirty`/`nr_dirty` à l'écriture, `Writeback` pendant l'écriture, `pgpgout` à la fin, `pgscan`/`pgsteal` à l'éviction. Un refault (`workingset_refault`) signale une page évincée puis rechargée trop vite : le working set dépasse la mémoire disponible.

Le noyau ordonne ces pages sur des listes **LRU** (*Least Recently Used*) séparées : `active_anon`, `inactive_anon`, `active_file`, `inactive_file`, plus `unevictable`. Une page référencée est promue ; une page froide est candidate à l'éviction. L'éviction d'un fichier propre non mappé est presque gratuite : on retire l'entrée du cache et on rend la page au buddy allocator. Une page sale attend son écriture ; une page anonyme attend le swap. **Exemple chiffré** : avec `dirty_ratio=20` sur 32 Gio, le plafond global de pages sales est de 6,4 Gio. Si un service écrit à 1 Gio/s sur un stockage qui encaisse 200 Mio/s, `Dirty` monte environ huit secondes, puis les écrivains sont bridés dans `balance_dirty_pages()` et la latence explose. Un `fsync` dans ce contexte peut attendre des centaines de millisecondes.

**Piège** : lire `Cached` comme « mémoire disponible » ou comme « mémoire perdue ». La bonne lecture est ternaire : `Cached` propre et non mappé ≈ récupérable ; `Cached` sale ≈ récupérable après writeback, donc dépendant du disque ; `Shmem` inclus dans `Cached` ≈ récupérable seulement via swap. **Piège** : croire qu'un `write()` est durable. Il copies les octets dans le page cache puis retourne ; seule la fin du writeback ou un `fsync`/`msync` garantit la persistance. Un fichier supprimé (`unlink`) mais encore ouvert garde ses pages jusqu'à la fermeture des descripteurs (`lsof +L1` les révèle).

**Réglages utiles** : `dirty_background_ratio`/`dirty_background_bytes` déclenche le writeback asynchrone ; `dirty_ratio`/`dirty_bytes` ralentit les écrivains ; `dirty_expire_centisecs` borne l'âge des pages sales ; `vfs_cache_pressure` oriente la récupération des dentries et inodes ; `swappiness` pondère anonyme contre fichier. Ces seuils sont des bornes de fraîcheur et de débit, pas des garanties de performance.

[Approfondir : cycle de vie d'une page de fichier →](cours-complet.html#21-le-cycle-de-vie-dune-page-de-fichier)

### 3.2 read/write, mmap, O_DIRECT et io_uring

Quatre approches principales s'offrent pour lire ou écrire un fichier, avec des compromis mémoire différents. **`read`/`write`** passent par le page cache et copient entre le noyau et le buffer utilisateur : simple, sûr, mais coûteux en copies et en appels système pour de gros volumes. **`mmap`** crée une VMA qui projette le fichier dans l'espace du processus : aucune copie, mais chaque premier accès à une page déclenche un défaut (mineur si la page est déjà en cache, majeur sinon), et il faut gérer le cycle de vie du mapping. **`O_DIRECT`** contourne le page cache et impose des alignements stricts (512 octets ou 4 Kio) sur les tailles, offsets et adresses ; il ne dispense pas d'un `fsync` pour la persistance. **`io_uring`** soumet et récupère de nombreuses I/O de façon asynchrone via des anneaux partagés (SQ/CQ) ; les buffers enregistrés sont épinglés et comptent dans la mémoire du processus, parfois sous `RLIMIT_MEMLOCK`.

Pour `mmap`, le drapeau change tout. **`MAP_SHARED`** fait passer les écritures par les pages du page cache : un autre processus qui mappe le même fichier voit les modifications, et le contenu finit sur le stockage via writeback ou `msync`. **`MAP_PRIVATE`** partage les pages en lecture, mais la première écriture déclenche un COW vers une page anonyme privée : les modifications ne touchent jamais le fichier et les autres mappeurs ne les voient pas. `MAP_SHARED|MAP_ANONYMOUS` et `shm_open` donnent du **shmem** partagé sans fichier disque. Une page de fichier mappée en lecture reste dans le page cache ; elle apparaît dans le RSS du processus sans être « possédée » par lui au sens de la limite cgroup.

**Ordre de grandeur.** Lire 1 Gio séquentiellement avec `read` et un buffer de 1 Mio demande environ 1 024 appels système et jusqu'à 2 Gio de copies mémoire. Avec `mmap`, le même parcours peut générer de 16 384 à 262 144 défauts mineurs selon le fault-around et les THP. Un défaut mineur coûte typiquement 0,5 à 2 µs ; un défaut majeur dépend de l'I/O, souvent plus de 100 µs sur SSD et plusieurs millisecondes sur disque. Les tables de pages pour 1 Gio représentent 512 tables PTE = 2 Mio. Conclusion : `mmap` n'est pas « plus rapide par principe » ; il déplace le coût vers les défauts de page et la gestion des VMA.

**Choisir en quatre questions.** Fichier lu une seule fois et séquentiellement ? `read` avec un buffer réutilisé suffit. Accès répétés ou aléatoires sur des pages chaudes ? `mmap` évite les copies. Plusieurs processus doivent partager les pages ou écrire dedans ? `MAP_SHARED`, en acceptant la cohérence et le writeback. Cache applicatif hors page cache ou I/O asynchrones massifs ? `O_DIRECT` ou `io_uring`, en mesurant la complexité. **Piège** : un `SIGBUS` survient si le fichier mappé est tronqué pendant l'accès ; gérez-le. **Piège** : `msync(MS_SYNC)` est nécessaire pour garantir la persistance d'un mapping partagé ; `MAP_PRIVATE` ne propage rien au fichier.

[Approfondir : read, mmap, O_DIRECT et io_uring →](cours-complet.html#22-readwrite-mmap-o_direct-io_uring)

### 3.3 madvise, posix_fadvise et pièges de mesure

Les appels `madvise` et `posix_fadvise` sont des **indices**, pas des ordres absolus, et leur contrat diffère selon le type de mapping. Sur une VMA **anonyme privée**, `MADV_DONTNEED` retire les PTE et rend les pages au noyau immédiatement : la prochaine lecture verra zéro, le RSS baisse. Sur un **fichier mappé**, `MADV_DONTNEED` retire seulement les PTE du processus : le RSS baisse, mais les pages restent dans le page cache pour les autres mappeurs. `MADV_FREE` marque des pages anonymes comme paresseusement libérables : une lecture voit encore l'ancienne valeur tant que la page n'est pas récupérée ; sous pression, elle peut disparaître et la lecture suivante verra zéro. C'est acceptable pour un cache applicatif, dangereux pour une structure persistante. `MADV_PAGEOUT` demande le reclaim (swap) de pages et peut réveiller de la latence ; `MADV_WILLNEED` prélecture ; `MADV_SEQUENTIAL`/`MADV_RANDOM` orientent le readahead ; `MADV_DONTFORK` exclut une zone du `fork` ; `MADV_UNMERGEABLE` la soustrait à KSM.

`posix_fadvise` s'applique au fichier, pas au mapping. `POSIX_FADV_DONTNEED` demande l'éviction des pages propres d'une plage : pour un batch qui lit 50 Gio une seule fois, l'appeler par blocs après traitement évite de chasser le working set chaud des autres services. `POSIX_FADV_WILLNEED` est une prélecture indicielle. Ces appels sont souvent plus utiles que `drop_caches`, qui est un instrument de test et non d'exploitation.

**`drop_caches` en détail.** Écrire `1` dans `/proc/sys/vm/drop_caches` libère uniquement les pages propres, non mappées et non épinglées : les pages sales restent, les pages mappées restent, et le shmem n'est pas concerné de la même manière. Écrire `2` libère les objets slab récupérables (dentries, inodes). Écrire `3` combine les deux. Conséquence contre-intuitive : sur un système chargé en `Dirty` ou en `mlock`, l'opération rend très peu de mémoire. En production, elle vide le cache chaud, provoque une salve de défauts majeurs et peut aggraver une tempête d'I/O. Pour comparer un service à cache froid, utilisez une VM neuve ou un `posix_fadvise(DONTNEED)` ciblé.

**Lire les compteurs en delta.** `pgpgin`/`pgpgout` sont des cumuls depuis le boot, en pages de 4 Kio ; `nr_dirty`, `nr_writeback`, `nr_file_pages` sont des jauges ; `pgscan`/`pgsteal` comptent les pages examinées et récupérées. Un `Dirty` élevé avec `Writeback` faible signifie que le débit d'écriture dépasse le stockage. Un `pgsteal/pgscan` qui s'effondre avec `allocstall` qui monte annonce un thrashing. Un `pgscan` élevé avec peu de `pgsteal` et un `MemAvailable` qui ne remonte pas indique que le working set ne tient plus.

**Piège** : boucler sur `MADV_DONTNEED` ou `drop_caches` « pour libérer de la RAM ». La mémoire n'est pas perdue, elle est récupérable ; forcer son éviction dégrade les performances sans régler une pression réelle. **Piège** : croire qu'un page cache élevé est un gaspillage ; c'est le comportement normal d'un système qui utilise sa RAM libre.

[Approfondir : swap, zswap, zram et pression →](cours-complet.html#23-swap-zswap-zram-et-pression)

### 3.4 Swap, zswap, zram et PSI

Le **swap** est un espace d'échange (partition, fichier ou périphérique compressé) où le noyau écrit les pages anonymes ou shmem pour libérer de la RAM. La PTE devient une entrée de swap non présente contenant un couple `(type, offset)` ; la page passe par un **swap cache** transitoire (`SwapCached`), puis la physique est libérée. Au défaut suivant, le noyau relit la page (**swap-in**, défaut majeur), souvent avec un readahead. Une page shmem (tmpfs, `/dev/shm`) suit le même chemin : un fichier « en RAM » peut donc finir sur le disque de swap, ce qui surprend pour le dimensionnement et pose un problème de confidentialité pour les secrets.

**`vm.swappiness`** (0 à 200, souvent 60) n'est pas un interrupteur. Il pondère la préférence relative entre récupérer de l'anonyme et du fichier dans le reclaim. À 0, le noyau évite le swap tant qu'il reste du cache fichier propre, mais peut encore swapper sous pression aiguë ou si le cgroup n'a plus de fichier à évincer. Un `swappiness` élevé ne déclenche aucun swap sans pression : le noyau ne swappe pas « pour remplir le disque ». **`zswap`** est un cache compressé devant le disque de swap : les pages évincées sont compressées en RAM, et écrites sur le vrai swap seulement si le cache débord. **`zram`** expose un périphérique bloc compressé en RAM monté comme swap : les pages ne quittent jamais la RAM, mais sous forme compressée. Les deux réduisent les I/O, mais le pool consommé est de la mémoire noyau (ou facturée au cgroup selon la configuration). Un OOM peut donc survenir alors que `SwapFree` affiche de l'espace libre.

**Exemple chiffré.** Un cgroup avec `memory.max=50M` et `memory.swap.max=50M` peut garder 100 Mio d'anonyme vivant : 50 Mio en RAM et 50 Mio en swap. Si la charge touche les 100 Mio en boucle, le noyau passe son temps en swap-out/swap-in : `memory.current` reste collé à 50 Mio, `memory.swap.current` à 50 Mio, `pgmajfault` et `memory.pressure` montent, la latence explose. Avec `memory.swap.max=0`, la même charge déclenche un OOM de cgroup dès que l'anonyme dépasse 50 Mio. Conclusion : `swap.max=0` « pour éviter le swap » n'est pas une protection universelle, cela rapproche l'OOM.

La **PSI** (*Pressure Stall Information*) mesure le temps perdu à attendre la mémoire, pas le taux d'occupation. Dans `/proc/pressure/memory` et `memory.pressure`, `some` indique le pourcentage de temps où au moins une tâche a été retardée ; `full`, celui où toutes les tâches non inactives ont été bloquées (notion qui n'existe pas pour le CPU). `avg10`, `avg60`, `avg300` lissent le signal ; `total` est un cumul en microsecondes. Un système à 90 % d'occupation avec `full=0` peut bien fonctionner ; un système à 60 % avec un `full` élevé souffre réellement (reclaim, compaction, swap). Un `avg10` très supérieur à `avg300` signale un épisode récent.

**Piège** : citer `total` comme un pourcentage instantané ; calculez `delta(total) / durée_en_µs`. **Piège** : regarder le PSI du nœud seulement ; comparez-le à celui du cgroup : une pression élevée au nœud mais nulle dans le cgroup oriente vers un voisin bruyant, l'inverse vers la limite du cgroup. **Piège** : oublier que le swap d'un service sensible peut coûter plus cher que la RAM économisée.

> **À retenir**
> - Une page de fichier propre s'évince sans I/O ; une page sale attend le writeback ; le shmem attend le swap.
> - `read`/`write` copient, `mmap` supprime les copies mais multiplie les défauts, `O_DIRECT` et `io_uring` répondent à des besoins spécifiques.
> - `madvise` et `posix_fadvise` sont des indices dont l'effet dépend du type de mapping ; `drop_caches` n'est pas une solution de production.
> - Le swap, zswap et zram ajoutent de la latence et une comptabilité propre ; `swap.max=0` rapproche l'OOM.
> - La PSI dit si les tâches souffrent : `some`, `full`, fenêtres 10/60/300 s, `total` en delta.

[Approfondir : TP 2, mmap et reclaim →](cours-complet.html#24-tp-2-mmap-page-cache-madvise-et-pression)

## 4. Allocateurs, fragmentation et grandes pages

### 4.1 Le chemin d'une allocation en espace utilisateur

Un appel `malloc(size)` ne se traduit pas toujours par un appel système. Dans glibc (`ptmalloc2`), les petites tailles sont servies par des **chunks** pris dans le tas (`brk`/`sbrk`), avec des caches par thread (**tcache**) et des listes de blocs libres (**bins**) ; les tailles moyennes et grandes dépassent le seuil `M_MMAP_THRESHOLD` (souvent 128 Kio, dynamique jusqu'à 32 Mio) et partent en `mmap` anonyme privé, rendu au noyau par `munmap` au `free`. Un chunk porte un en-tête de 8 à 16 octets et sa taille est arrondie à un multiple de 16 octets : une demande de 24 octets occupe ainsi 32 octets utiles, ce qui illustre la fragmentation interne.

**Trois `malloc` très différents.** `malloc(24)` consomme un petit chunk dans une page déjà mappée ; après `free`, le bloc reste dans le tcache et la page reste résidente. `malloc(4096)` utilise environ 4 Kio plus en-tête, reste dans le tas, et ne baisse pas forcément le RSS après libération. `malloc(4 MiB)` dépasse le seuil et déclenche un `mmap` dédié : les pages ne deviennent résidentes qu'au premier toucher, et `free` appelle `munmap`, qui rend réellement la mémoire au noyau (au prix de TLB shootdowns). C'est pourquoi un service qui alloue et libère beaucoup de petits objets peut garder un RSS élevé après un pic sans qu'il s'agisse d'une fuite : l'allocateur retient de la mémoire pour éviter de redemander des pages.

Les **arènes** compliquent le tableau. Pour réduire la contention entre threads, glibc crée des arènes secondaires, chacune réservant un grand segment par `mmap` (souvent 64 Mio sur 64 bits, jusqu'à 8 × nombre de CPU, plafonné par `MALLOC_ARENA_MAX`). Un programme multi-thread qui libère une rafale peut donc conserver un RSS élevé alors que ses structures vivantes sont petites : les pages libres sont dispersées entre plusieurs arènes et tcache. `malloc_trim(0)` force le retour des pages libres du tas principal ; `MALLOC_ARENA_MAX`, `MALLOC_TRIM_THRESHOLD_` et `MALLOC_MMAP_THRESHOLD_` permettent de régler ces comportements sans recompiler. `malloc_info()` et `malloc_stats()` aident à séparer mémoire allouée, résidente et rendue.

Les **allocateurs alternatifs** — jemalloc, tcmalloc, mimalloc — reposent sur des arènes, classes de taille et caches par thread, avec des politiques de retour au noyau (`dirty_decay_ms`, `muzzy_decay_ms`). Ils réduisent la fragmentation et la latence de pointe, mais leur mémoire retenue ne correspond plus au `malloc` applicatif et leur compatibilité avec `fork()` doit être vérifiée. Validez tout changement par une mesure de RSS sous charge.

Côté noyau, les objets (descripteurs de fichiers, dentries, inodes, sockets, `task_struct`) sont servis par des **slab caches** visibles dans `/proc/slabinfo` (`active_objs`, `num_objs`, `objsize`) et `/proc/meminfo` (`Slab`, `SReclaimable`, `SUnreclaim`). Une partie est récupérable (dentries, inodes inactifs), le reste non. En cgroup v2, les allocations `SLAB_ACCOUNT` sont facturées au cgroup et apparaissent dans `slab`, `slab_reclaimable`, `slab_unreclaimable`, `sock`. Une croissance de `SUnreclaim` (sockets en `TIME_WAIT`, conntrack) explique parfois une pression noyau sans processus coupable.

**Piège** : comparer le RSS au nombre d'octets vivants de l'application et crier à la fuite alors que l'allocateur retient. Testez avec `malloc_trim(0)` ou `MALLOC_ARENA_MAX=1` : si le RSS baisse, c'était de la rétention. **Piège** : oublier que `free()` rend un bloc à l'allocateur, pas nécessairement à l'OS.

[Approfondir : chemin d'une allocation →](cours-complet.html#31-le-chemin-dune-allocation-en-espace-utilisateur)

### 4.2 Fragmentation : trois niveaux

La **fragmentation interne** est l'espace perdu à l'intérieur d'un bloc alloué : arrondi à une classe de taille, en-tête, objets plus petits que la page ou le slab. Elle est inévitable et proportionnelle ; on la réduit par des classes plus fines ou des pools adaptés. La **fragmentation externe** concerne l'allocateur : des blocs libres existent, mais aucun n'est assez grand pour la demande suivante. Elle est moins fréquente avec les allocateurs modernes qui fusionnent et étendent les blocs, mais reste visible dans `malloc_info` quand le RSS est élevé avec peu d'objets vivants. La **fragmentation physique** est propre au noyau : il n'existe plus de plage de pages physiquement contiguës de l'ordre demandé (par exemple 2 Mio pour une THP), même si beaucoup de pages sont libres séparément.

Le noyau distribue la RAM via le **buddy allocator**, en blocs de `2^order` pages : ordre 0 = 4 Kio, ordre 9 = 2 Mio, ordre 10 = 4 Mio. `/proc/buddyinfo` affiche, par zone NUMA, le nombre de blocs libres à chaque ordre. Une colonne 0 élevée avec une colonne 9 à zéro signifie « beaucoup de mémoire libre, aucune plage de 2 Mio contiguë ». Les **page blocks** (souvent 2 Mio) portent un type de migration (`UNMOVABLE`, `RECLAIMABLE`, `MOVABLE`) pour que les allocations noyau non déplaçables ne se retrouvent pas au milieu d'une zone à compacter ; `/proc/pagetypeinfo` montre cette répartition. Un page block `UNMOVABLE` rempli d'objets noyau peut bloquer la compaction d'un voisin.

La **compaction** déplace les pages mobiles (anonymes, page cache) pour rassembler un bloc contigu, via `kcompactd` en arrière-plan ou la compaction directe dans le contexte de l'allocation. Elle consomme du CPU, peut attendre des I/O et échouer si les pages non déplaçables sont trop dispersées. Les compteurs `/proc/vmstat` racontent l'histoire : `compact_stall` (compaction directe déclenchée par une allocation), `compact_fail`, `compact_success`, `pgmigrate_success`. Une compaction réussie reste locale et temporaire : les allocations suivantes peuvent la défaire.

**Analogie du parking.** Un parking de 16 places rangées en ligne accueille quatre voitures de 4 places (A, B, C, D). Vous libérez B et D : 8 places sont libres, mais en deux blocs de 4 non adjacents. Une camionnette de 8 places ne peut pas se garer, c'est la fragmentation externe physique. Si chaque voiture réservait 4,5 places pour n'en utiliser que 3, les demi-places perdues sont la fragmentation interne. Si le gestionnaire gardait des places « réservées » ou refusait de fusionner les blocs, c'est la fragmentation de l'allocateur.

**Exemple chiffré et diagnostic.** 500 pages libres séparées en deux groupes de 250 par une page non déplaçable ne suffisent pas pour un bloc d'ordre 9 (512 pages contiguës). L'allocation THP échoue ou déclenche une compaction coûteuse alors que `MemFree` paraît confortable. Observez `buddyinfo`, `pagetypeinfo`, `compact_stall`/`compact_fail`, `pgmigrate_success` et `thp_fault_fallback` en delta avant et après l'allocation. **Piège** : conclure que « la RAM est suffisante pour une huge page » à partir de `MemAvailable` ou `MemFree` seul ; il faut regarder la distribution des ordres et les types de migration. **Piège** : confondre les trois niveaux : une fragmentation d'allocateur (utilisateur) ne se voit pas dans `buddyinfo`, et une fragmentation physique n'explique pas un `malloc` qui échoue alors que l'allocateur a des trous.

[Approfondir : les trois fragmentations →](cours-complet.html#32-fragmentation-trois-niveaux)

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

[Approfondir : THP, hugetlbfs et compaction →](cours-complet.html#33-thp-hugetlbfs-et-compaction)

### 4.4 Mesurer et diagnostiquer la mémoire d'un allocateur

Le diagnostic utile combine plusieurs vues : `smaps` pour localiser la croissance (`[heap]`, mappings anonymes séparés, shmem), les statistiques de l'allocateur (`malloc_info`, `malloc_stats`, profils jemalloc/tcmalloc) pour distinguer alloué et résident, `/proc/buddyinfo` et `pagetypeinfo` pour la contiguïté, `/proc/slabinfo` et `slabtop` pour le noyau, et `smaps_rollup` pour l'évolution dans le temps. Un RSS qui monte n'est pas automatiquement une fuite : il faut distinguer cache, arènes, fragmentation et objets réellement retenus.

**Arbre de décision simplifié.** Le RSS croît-il de façon monotone et corrélée à la charge ? Si oui, cherchez une fuite applicative (objets, caches non bornés, connexions) avec un profilage de tas. S'il croît puis se stabilise après un pic, c'est souvent de la rétention d'allocateur : testez `malloc_trim(0)`, `MALLOC_ARENA_MAX`, ou lisez les statistiques de l'allocateur. Si les temps d'allocation de gros blocs piquent sans changement de charge, corrélez avec `compact_stall` et `thp_fault_fallback` : c'est de la compaction. Si `SUnreclaim` grimpe, regardez les sockets, conntrack et caches noyau. Si `Shmem` grimpe, cherchez dans `/dev/shm`, les `memfd` et les volumes mémoire.

**Exemple de lecture.** Un processus affiche un RSS de 600 Mio alors que le profilage indique 150 Mio d'objets vivants. `smaps` montre une croissance dans des arènes anonymes du tas ; `malloc_info` révèle de grands espaces libres répartis entre plusieurs arènes ; `malloc_trim(0)` rend 50 Mio et `MALLOC_ARENA_MAX=1` stabilise le RSS à 300 Mio. Ce n'était pas une fuite, mais une rétention d'allocateur multi-thread. À l'inverse, un mapping anonyme croissant linéairement sans lien avec les arènes oriente vers une vraie fuite.

**Piège** : redémarrer un service parce que le RSS est haut, sans avoir distingué rétention, cache et fuite. **Piège** : changer d'allocateur ou activer THP sans mesure avant/après. **Piège** : oublier que `RssAnon`/`RssFile`/`RssShmem` et `Private_*`/`Shared_*` répondent à des questions différentes ; un RSS élevé peut n'être que du page cache mappé ou du shmem.

> **À retenir**
> - `malloc` ne touche le noyau que pour les gros blocs ou à l'extension du tas ; `free` rend souvent le bloc à l'allocateur, pas à l'OS.
> - Fragmentation interne (arrondi), externe (allocateur), physique (contiguïté) : trois problèmes, trois jeux d'outils.
> - `buddyinfo`/`pagetypeinfo` mesurent la contiguïté ; `compact_stall` et `thp_fault_fallback` mesurent le coût de la compaction.
> - THP est automatique et opportuniste ; hugetlbfs est pré-réservé et déterministe ; `mlock` sort les pages du reclaim.
> - Un RSS qui monte n'est pas une fuite : distinguez cache, arènes, fragmentation et objets vivants avec `smaps`, les stats d'allocateur et `slabinfo`.

[Approfondir : TP 3, fragmentation et huge pages →](cours-complet.html#34-tp-3-fragmentation-thp-et-hugetlbfs)

## 5. cgroups v2 : hiérarchie, délégation et contrôleurs

### 5.1 Hiérarchie, contrôleurs et règles d'activation

Un **cgroup** (*control group*) n'est ni un namespace ni un conteneur : c'est un groupe de processus auquel le noyau applique des **contrôleurs** (mémoire, CPU, I/O, pids, cpuset, hugetlb, freezer, etc.) et dont il tient la comptabilité. En **cgroup v2**, il existe une **hiérarchie unique** montée sur `/sys/fs/cgroup` (vérifiez avec `stat -fc %T /sys/fs/cgroup` qui doit renvoyer `cgroup2fs`). Chaque cgroup est un répertoire ; ses processus sont dans `cgroup.procs`, ses threads dans `cgroup.threads`, ses enfants dans des sous-répertoires. Un processus appartient à un seul cgroup dans cette hiérarchie à un instant donné.

Deux fichiers gouvernent l'activation des contrôleurs. **`cgroup.controllers`** liste ceux qui sont *disponibles* dans un cgroup, hérités de ce que son parent a activé. **`cgroup.subtree_control`** liste ceux que ce cgroup *expose à ses enfants* ; écrire `+memory` l'ajoute, `-memory` le retire. Point souvent mal compris : activer un contrôleur dans le `subtree_control` d'un parent ne signifie pas que le parent s'applique une limite à lui-même, cela rend le contrôleur disponible chez ses enfants. Si `memory.max` est absent d'un cgroup, c'est généralement que `memory` n'a pas été distribué à chaque niveau depuis la racine.

La règle **no internal processes** découle de cette logique de distribution : un cgroup non racine qui distribue des contrôleurs de domaine à ses enfants ne peut pas contenir de processus directs, car on ne saurait pas à qui imputer sa consommation. Toute écriture dans son `cgroup.procs` échoue avec `EBUSY` ; les processus doivent vivre dans des feuilles ou dans des cgroups sans distribution. Le **mode threaded** permet à des threads d'un même processus d'appartenir à des cgroups différents, mais seuls les contrôleurs compatibles threads (typiquement `cpu`, `pids`) y sont autorisés ; le contrôleur `memory` est un contrôleur de **domaine** et ne s'utilise pas en threaded.

**Exemple d'arbre et de limites cumulées.** `app.slice` a `memory.max=1 Gio` ; ses enfants `svc-a`, `svc-b`, `batch` ont chacun `memory.max=700 Mio`. S'ils consomment 500, 400 et 300 Mio, la somme dépasse le plafond parent de 1 Gio. Le noyau réclame dans les enfants, respecte `batch` (protégé par `min=100 Mio`), puis peut déclencher un OOM dans `app.slice` alors qu'aucun enfant n'a atteint ses 700 Mio. **Conséquence de diagnostic** : lisez aussi `memory.events` du parent, car les événements remontent la hiérarchie ; additionner les `memory.max` des enfants ne signifie pas que le parent peut les honorer simultanément.

Les commandes de lecture de base : `mount | grep cgroup`, `ls /sys/fs/cgroup`, `cat /sys/fs/cgroup/cgroup.controllers`, `cat /sys/fs/cgroup/cgroup.subtree_control`, `cat /proc/self/cgroup` (format `0::/chemin`), `systemd-cgls`, `systemd-cgtop`. Pour comprendre ce qui s'applique réellement à un processus, remontez la chaîne des ancêtres et lisez `memory.max`/`high`/`min` à chaque niveau, ainsi que le `subtree_control` de chaque parent.

**Piège** : confondre `cgroup.controllers` (disponible) et `cgroup.subtree_control` (distribué aux enfants). **Piège** : écrire une limite sur un parent alors que le processus vit dans un enfant. **Piège** : chercher `memory.*` dans un cgroup en mode threaded ou sur un système hybride v1, où les noms diffèrent (`memory.limit_in_bytes`).

[Approfondir : hiérarchie et contrôleurs →](cours-complet.html#41-hierarchie-et-controleurs)

### 5.2 Le contrôleur mémoire : fichiers et lecture de memory.stat

Le contrôleur `memory` expose une famille de fichiers qui n'ont pas tous le même rôle. **`memory.current`** est l'usage courant facturé au cgroup (anon, fichier, shmem, noyau attribué), **hors swap**. **`memory.max`** est la limite dure : au-delà, reclaim dans le cgroup puis OOM. **`memory.high`** est un seuil de throttling : au-delà, reclaim agressif et ralentissement des allocations, sans OOM direct. **`memory.low`** est une protection *best-effort* contre le reclaim des ancêtres ; **`memory.min`** une protection dure qui empêche le reclaim sous le seuil tant que le parent peut l'honorer. **`memory.swap.max`** plafonne le swap du cgroup ; `memory.swap.current` et `memory.swap.peak` le suivent. **`memory.peak`** garde le pic depuis la création (remis à zéro par écriture `0` si supporté). **`memory.events`** compte `low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill` en agrégant les descendants ; **`memory.events.local`** ne compte que le cgroup lui-même. **`memory.oom.group`** à `1` tue tout le cgroup en cas d'OOM. **`memory.reclaim`** (noyau 6.1+) permet un reclaim proactif best-effort. **`memory.pressure`** expose la PSI du cgroup, **`memory.numa_stat`** la répartition par nœud.

`memory.stat` détaille la composition : `anon`, `file`, `kernel`, `kernel_stack`, `pagetables`, `slab`, `slab_reclaimable`, `slab_unreclaimable`, `sock`, `shmem`, `file_mapped`, `file_dirty`, `file_writeback`, `anon_thp`, `shmem_thp`, `inactive_anon`, `active_anon`, `inactive_file`, `active_file`, `unevictable`, `workingset_*`, `pgfault`, `pgmajfault`, `pgscan`, `pgsteal`, `hugetlb`, etc. Trois règles de lecture évitent 90 % des erreurs : **(1) `shmem` est inclus dans `file`** — additionner `anon + file + shmem` double les pages tmpfs ; **(2) `slab`, `sock`, `pagetables` et `kernel_stack` sont inclus dans `kernel`**, et `memory.current` agrège `anon + file + kernel` aux arrondis près ; **(3) `memory.current` n'inclut pas le swap** — l'usage total d'un cgroup est borné par `memory.max` en RAM et `memory.swap.max` pour la partie swappée.

**Exemple chiffré.** `memory.max=256M`, `memory.current=250M`, avec `anon=120M`, `file=100M` dont `shmem=40M`, `kernel=30M`. Si `swap.max=0`, le cache disque évincable vaut `file - shmem = 60M` ; la mémoire non récupérable immédiatement vaut `120 + 40 + 30 = 190M`. Un pic d'anonyme de 70 Mio évincera les 60 Mio de cache, puis `memory.events max` s'incrémentera et l'OOM surviendra si l'anonyme continue de croître. À l'inverse, si les 100M de `file` sont propres et non shmem, le cgroup peut rester « plein » à 250M sans OOM tant que l'anonyme ne grossit pas. C'est la différence entre « plein de cache » et « plein de mémoire vivante ».

**Arbre de décision quand `current` approche `max`.** (1) Composition : `file - shmem` propre et `inactive_file` dominent ? La marge est bonne ; `anon`/`shmem` dominent sans swap ? Elle est faible. (2) `file_dirty` haut ? Le blocage vient peut-être du stockage. (3) `memory.events` en delta (`max`, `oom`, `oom_kill`) et `memory.pressure`. (4) Swap : `swap.current` et `swap.max`. (5) Hiérarchie : remontez les parents. (6) Agissez selon la cause : réduire le working set ou ajuster la limite avec marge pour l'anonyme, corriger le débit d'écriture si `file_dirty` sature, ajuster `high` si seul `high` déclenche du throttling.

**Piège** : conclure à une fuite parce que `memory.current` est proche de `memory.max`, sans regarder la composition. **Piège** : lire `memory.events` en valeur absolue : les compteurs sont cumulatifs depuis la création du cgroup. **Piège** : oublier que le page cache et le slab attribué sont comptés dans `memory.current`, et que `shmem` est un sous-ensemble de `file`.

[Approfondir : contrôleur mémoire et sémantique →](cours-complet.html#42-le-controleur-memoire-fichiers-et-semantique)

### 5.3 Délégation, runtimes et namespaces de cgroup

La **délégation** permet à un service non-root de gérer son propre sous-arbre sans accès au reste de la hiérarchie : on `chown` le répertoire du cgroup et ses fichiers de contrôle, ou on utilise systemd avec `Delegate=yes` (`Delegate=memory pids` pour restreindre). Le service peut créer des sous-cgroups, écrire leurs limites, y déplacer ses processus, utiliser `cgroup.kill` ou `cgroup.freeze`, mais pas élargir les contrôleurs au-delà de ce que son parent a activé ni remonter ses tâches. `DelegateSubgroup=group` place le processus principal dans un sous-cgroup pour distribuer les contrôleurs sans violer la règle no internal processes. Un `chown` incomplet produit des `EACCES` trompeurs : testez une écriture réelle.

Les **runtimes de conteneurs** s'appuient sur ce contrat. Avec le driver **systemd** (recommandé sur cgroup v2), kubelet et containerd créent des unités/scopes transitoires (`kubepods.slice`, puis `kubepods-burstable.slice`, puis un scope par pod et par conteneur), ce qui évite que systemd et le runtime se marchent dessus et fait survivre les limites aux redémarrages du runtime. Avec le driver `cgroupfs`, le runtime crée directement les répertoires sous le cgroup du pod ; cela fonctionne mais se combine mal avec systemd et complique la délégation. Dans les deux cas, le runtime écrit les limites dans le cgroup du conteneur, y déplace le processus, puis le **namespace de cgroup (`cgroupns`)** permet au processus de voir ce sous-arbre comme sa racine (`0::/`).

**Attention au `cgroupns`.** Dans un namespace privé, le conteneur voit son sous-arbre délégué comme `/sys/fs/cgroup` et ne peut pas remonter. Avec `cgroupns=host` (ou un montage en écriture de `/sys/fs/cgroup` de l'hôte), il voit la hiérarchie réelle et peut écrire les fichiers de contrôle de l'hôte s'il a les droits : c'est une brèche d'isolation. Comparez `cat /proc/<pid>/cgroup` sur l'hôte et dans le conteneur, ainsi que `mountinfo`.

Docker et containerd traduisent `--memory`, `--memory-swap`, `--memory-reservation` (souvent `memory.low`) en limites ; `--oom-kill-disable` est déconseillé. En rootless, une délégation systemd et un namespace utilisateur sont nécessaires. systemd expose `MemoryMax=`, `MemoryHigh=`, `MemoryLow=`, `MemoryMin=`, `MemorySwapMax=`, `Delegate=`, `KillMode=` ; `systemctl set-property <unit> MemoryMax=1G` applique à chaud et persiste.

**Migration de processus :** déplacer un processus dans un cgroup modifie son `css_set`. Pour la mémoire, les pages déjà chargées ne migrent pas rétroactivement ; les allocations suivantes sont facturées au nouveau cgroup. Pour le CPU ou l'I/O, les attributs sont mis à jour au moment de la migration.

**Piège** : croire que `Delegate=yes` donne accès à tous les contrôleurs ; seuls ceux que le parent a activés sont disponibles. **Piège** : utiliser `cgroupns=host` dans un conteneur non privilégié en pensant que c'est inoffensif. **Piège** : diagnostiquer un conteneur en lisant `0::/` depuis l'intérieur et conclure qu'il est à la racine de l'hôte ; lisez le chemin côté hôte (`systemd-cgls`).

[Approfondir : délégation, runtimes et conteneurs →](cours-complet.html#43-delegation-runtimes-et-conteneurs)

### 5.4 Créer, limiter, nettoyer : diagnostic des erreurs courantes

Créer un cgroup manuellement : `echo '+memory' > /sys/fs/cgroup/cgroup.subtree_control`, `mkdir demo`, écrire `200M` dans `demo/memory.high`, `256M` dans `demo/memory.max`, `0` dans `demo/memory.swap.max`, puis déplacer un processus avec `echo $$ > demo/cgroup.procs` (cela déplace le shell et ses futurs enfants ; préférez un sous-shell ou `systemd-run --scope -p MemoryMax=256M`). Vérifiez `cat /proc/self/cgroup`, `cat demo/memory.current` et `memory.stat`.

**Pourquoi un fichier `memory.max` est absent ou une écriture échoue.** (1) Vérifiez le montage (`cgroup2fs`). (2) Identifiez le cgroup réel via `/proc/<pid>/cgroup`, depuis l'hôte si nécessaire. (3) Remontez les ancêtres en lisant `cgroup.controllers` et `cgroup.subtree_control` à chaque niveau. (4) `EBUSY` sur `cgroup.procs` : règle no internal processes, créez une feuille et déplacez-y le processus. (5) `EACCES` = droits/délégation, `ENOENT` = contrôleur non activé ou mauvais chemin, `EINVAL` = valeur ou unité invalide (`max` = illimité). (6) En mode threaded, `memory` n'est pas disponible.

**Nettoyage.** Un cgroup ne se supprime (`rmdir`) que s'il est vide. `cgroup.kill` (1, noyau 5.14+) tue toutes les tâches du sous-arbre ; `cgroup.freeze` (1/0) les gèle sans les tuer. systemd nettoie les scopes transitoires avec `systemctl stop` ou `--collect`. Vérifiez qu'aucune limite ne reste sur un shell ou des processus orphelins après un TP.

**Unités.** Les fichiers `memory.*` s'expriment en octets et acceptent `K`, `M`, `G` binaires. Relisez la valeur après écriture. Choisissez `high`/`max` à partir de mesures réelles ; `min`/`low` se somment sur les frères et ne doivent pas dépasser la mémoire garantie.

**Piège** : supposer qu'une limite écrite sur un parent s'applique automatiquement à un processus qui vit dans un enfant (elle s'ajoute, mais le parent peut tuer l'enfant). **Piège** : oublier que déplacer le shell de test dans un cgroup laisse tous ses enfants suivants dedans. **Piège** : chercher `memory.oom_control` en v2 : ce fichier v1 n'existe pas, utilisez `memory.events`, `memory.oom.group` et `cgroup.kill`.

> **À retenir**
> - cgroup v2 = une hiérarchie unique ; `cgroup.controllers` = disponible, `cgroup.subtree_control` = distribué aux enfants.
> - Règle no internal processes : un parent qui distribue des contrôleurs de domaine ne contient pas de processus directs (`EBUSY`).
> - `memory.current` compte anon + file + kernel hors swap ; `shmem` ⊂ `file`, `slab`/`sock`/`pagetables` ⊂ `kernel`.
> - `max` plafonne (reclaim puis OOM), `high` ralentit, `low` protège au mieux, `min` protège durement, `swap.max` borne le swap.
> - La délégation et `cgroupns` privé sont la base de l'isolation des runtimes ; vérifiez toujours le cgroup réel côté hôte.

[Approfondir : TP 4, créer et déléguer un cgroup →](cours-complet.html#44-tp-4-creer-deleguer-et-limiter-un-cgroup-v2)

## 6. Limites mémoire, reclaim, pression et OOM

### 6.1 Ce que fait le noyau quand la mémoire manque

Quand une allocation ne trouve pas de page libre, le noyau ne tue pas immédiatement : il **réclame** (*reclaim*). L'ordre général est : éviction du page cache propre (coût quasi nul, pas d'I/O), puis pages sales après writeback, puis pages anonymes et shmem vers le swap si disponible (écriture + compression éventuelle), puis slab récupérable (dentries, inodes) selon `vfs_cache_pressure`. Si le reclaim ne suffit pas : **compaction** pour les allocations d'ordre élevé, **reclaim direct** dans le processus alloueur, puis **OOM killer** en dernier recours. Le mot « récupérer » signifie rendre une page physique disponible, pas détruire la donnée.

Deux modes de reclaim coexistent. **`kswapd`**, thread noyau par nœud NUMA, travaille en arrière-plan pour maintenir des marges de pages libres : il est réveillé quand une zone passe sous le watermark `low` et s'endort au-dessus de `high`. Le **reclaim direct** s'exécute dans le contexte du processus qui alloue lorsqu'une allocation ne peut être satisfaite immédiatement : il scanne les LRU de son cgroup et/ou du nœud, attend les I/O de writeback ou de swap, incrémente `allocstall`, et explique qu'un `malloc` ou un `read` puisse durer des dizaines de millisecondes. Les **watermarks** sont calculés depuis `vm.min_free_kbytes` : `low` vaut environ 1,25 × `min`, `high` 1,5 × `min`. En dessous de `min`, seules les allocations d'urgence et le reclaim direct progressent. Augmenter `min_free_kbytes` « pour avoir de la marge » réduit en réalité la mémoire utilisable et déclenche du reclaim plus tôt.

**Chronologie d'une allocation sous pression.** Tant que la zone est au-dessus de `low`, le buddy allocator sert la page. Sous `low`, `kswapd` est réveillé ; `pgscan`/`pgsteal` augmentent sans bloquer. Si le besoin est immédiat, le processus entre en reclaim direct : fichier propre d'abord, puis pages sales avec attente de writeback, puis anonyme vers le swap si autorisé. Pour un ordre élevé, la compaction ajoute un pic de CPU et de latence (`compact_stall`). Si le reclaim ne libère plus rien, l'allocation échoue ou l'OOM intervient.

**Exemple chiffré.** Sur un nœud de 8 Gio, un service lit 2 Gio de fichiers en boucle et alloue 5 Gio d'anonyme sans swap. Le cache est d'abord évincé sans douleur ; quand il ne reste que de l'anonyme et du noyau non récupérable, `pgscan` continue mais `pgsteal` stagne, `allocstall` explose, puis l'OOM tranche.

Le noyau maintient aussi les listes **LRU** visibles dans `memory.stat` : `active_anon`, `inactive_anon`, `active_file`, `inactive_file`, `unevictable`. Un gros `inactive_file` est généralement sain (cache froid récupérable) ; un `unevictable` élevé (`mlock`, hugetlb) réduit la marge de reclaim. Les **shadow entries** du page cache permettent depuis Linux 4.8 de détecter les **refaults** : une page évincée puis rechargée rapidement incrémente `workingset_refault_file`/`workingset_refault_anon`, signe d'un working set trop grand pour la mémoire disponible ou d'une protection insuffisante (`memory.low`/`min`).

**Piège** : conclure « il reste 1 Gio de cache, donc pas de problème » sans distinguer cache propre, sale et shmem non swappable. **Piège** : croire que le reclaim direct est réservé aux serveurs surchargés ; il frappe aussi un cgroup à `memory.max` quand le cache propre s'épuise. **Piège** : confondre watermarks du nœud (globaux, par zone NUMA) et limites de cgroup (par groupe). **Piège** : lire `pgscan`/`pgsteal` en valeur absolue alors qu'ils sont cumulatifs.

[Approfondir : reclaim et ce que fait le noyau →](cours-complet.html#51-ce-que-fait-le-noyau-quand-la-memoire-manque)

### 6.2 Sémantique exacte des limites de cgroup

Les fichiers du contrôleur mémoire ont des rôles distincts qu'il ne faut pas confondre. **`memory.max`** est le plafond dur : quand `memory.current` l'atteint, le noyau tente un reclaim dans le cgroup (cache propre, puis anonyme/shmem si le swap est autorisé) ; s'il ne peut pas assez libérer, il déclenche l'**OOM du cgroup** (un processus, ou tout le cgroup avec `memory.oom.group=1`). Les événements `max` peuvent s'incrémenter plusieurs fois pendant la lutte de reclaim avant `oom`/`oom_kill`. `memory.max` inclut la page candidate à l'allocation : un `current` exactement égal à `max` signifie généralement que la limite a été atteinte. **`memory.high`** est un frein : au-dessus, le noyau réclame agressivement puis endort les tâches qui chargent (`mem_cgroup_handle_over_high()`) jusqu'à ce que la pression retombe. Aucun OOM direct, mais un débit et une latence dégradés : un `high` placé sous le working set normal produit un throttling permanent, invisible sur les dashboards CPU/mémoire mais visible dans `memory.events high` et la latence.

**`memory.low`** protège *au mieux* contre le reclaim exercé par les frères et les ancêtres : le cgroup est épargné tant que la pression reste modérée ; si plusieurs protégés dépassent le budget, la protection peut céder. **`memory.min`** est une protection dure : le reclaim ne descend pas sous ce seuil tant que le parent peut honorer tous les `min` de ses enfants ; si la somme des `min` excède la mémoire garantie, le noyau peut tuer des processus pour tenir les engagements. Ni `low` ni `min` ne protègent contre le propre `memory.max` du cgroup ni contre un OOM du nœud. **`memory.swap.max`** plafonne le swap ; `0` l'interdit, ce qui rend l'anonyme non récupérable et rapproche l'OOM. **`memory.oom.group=1`** tue toutes les tâches du cgroup au lieu d'une seule, comportement attendu pour un conteneur ou un pod dont tous les processus partagent le même cycle de vie. **`memory.reclaim`** (noyau 6.1+) permet de demander un reclaim proactif best-effort, coûteux et à ne pas boucler sur le hot path. **`memory.peak`** garde le pic depuis la création.

**Tableau de synthèse.**

| Réglage | Effet | Observable | Erreur fréquente | Bon usage |
|---|---|---|---|---|
| `memory.max` | Limite dure : reclaim puis OOM de cgroup | `events` `max`/`oom`/`oom_kill`, `current` plafonne | Fixer au régime sans marge de pic | Pic soutenu + marge testé sous charge |
| `memory.high` | Frein : reclaim agressif, endormissement des allocations | `events high`, PSI, latence | Le placer sous le working set | Lisser sous `max` avec marge |
| `memory.low` | Protection best-effort entre frères | Reclaim épargne le groupe | Croire à une garantie absolue | Charges importantes |
| `memory.min` | Protection dure | Pages protégées sous pression | Somme des `min` > RAM garantie | Charges critiques, somme bornée |
| `memory.swap.max` | Plafond de swap (`0` = aucun) | `memory.swap.current` | Croire que `0` évite l'OOM | Dimensionner le swap selon la latence |
| `memory.oom.group` | Tue tout le cgroup | `events oom_group_kill` | Laisser survivre un sidecar | Conteneurs/pods unitaires |
| `memory.reclaim` | Reclaim proactif | `current`/`stat` après écriture | Boucler dessus | Après un batch ou pour tester |

**Mécanique de la charge (`try_charge`).** Chaque page facturée incrémente la charge du cgroup. Au dépassement de `max`, un reclaim ciblé est déclenché ; s'il échoue, l'OOM intervient. Les pages sales (`file_dirty`, `file_writeback`) ne pouvant pas être évincées avant écriture, un cgroup peut rester bloqué sous `max` avec « du cache » simplement parce que ce cache est sale.

**Dimensionner `high` et `max`.** Mesurez le working set réel et le pic soutenu sur un cycle complet, placez `max` au-dessus du pic avec une marge explicite, puis `high` entre le régime et `max` (par exemple 160-180 Mio pour un régime à 120 Mio et un pic à 180 Mio). Testez avec une charge et lisez `memory.events` et `memory.pressure` : un `high` qui s'incrémente au repos est trop bas.

**Exemple chiffré.** Pour 120 Mio d'anonyme en régime, un pic à 180 Mio et 200 Mio de cache utile, dimensionnez surtout l'anonyme non swappable : `high` vers 160-180 Mio, `max` au-dessus du pic avec marge, comportement vérifié avec `swap.max=0`. **Piège** : fixer `max` au pic de l'incident sans marge. **Piège** : additionner les `max` des enfants sans vérifier la capacité du parent. **Piège** : croire que `high` protège d'un OOM ; il ralentit seulement. **Piège** : confondre `memory.events` (agrégé) et `memory.events.local`.

[Approfondir : sémantique exacte des limites →](cours-complet.html#52-limites-de-cgroup-semantique-exacte)

### 6.3 PSI, memory.events et lecture du working set

La **PSI** répond à « les tâches perdent-elles du temps à cause de la mémoire ? », là où `memory.current` répond à « combien est utilisé ? ». `/proc/pressure/memory` donne la vue nœud, `memory.pressure` la vue cgroup. `some` = temps où au moins une tâche a été retardée ; `full` = temps où toutes les tâches non inactives ont été bloquées. `avg10`, `avg60`, `avg300` lissent le signal ; `total` est un cumul en microsecondes. Un système à 90 % d'occupation avec `full=0` peut être sain ; à 60 % avec un `full` élevé, il souffre réellement. La PSI monte souvent avant l'OOM.

**Lire `memory.pressure` et `memory.events` ensemble.** Relevez les deux fichiers sur un intervalle connu, calculez les deltas (`high`, `max`, `oom`, `oom_kill`) et `delta(total) / delta(t)` pour la PSI. `high` seul = frein actif, le service ralentit mais survit ; `max` = limite dure et reclaim ; `oom`/`oom_kill` = victime choisie ; `some` sans `full` = certaines tâches attendent ; `full` non nul = toutes les tâches non inactives sont bloquées. Corrélez avec `memory.stat` (`anon`, `file`, `file_dirty`, `inactive_file`) et `vmstat` (`allocstall`, `pgscan`, `pgsteal`) pour identifier la cause, puis agissez : cache propre → rien si la latence reste bonne ; cache sale → stockage ou lissage des écritures ; anonyme sans swap → réduire le working set ou augmenter `max` ; `high` trop bas → le remonter.

**Scénario comparatif.** Cgroup `memory.max=512M`, `swap.max=0`. Cas A : 300 Mio d'anonyme et 212 Mio de cache lu en boucle ; `pgsteal` porte sur `file`, `oom` reste à 0, le débit est plafonné par le reclaim. Cas B : 500 Mio d'anonyme et 12 Mio de fichier ; le reclaim ne trouve presque plus de pages propres, `max` s'incrémente, puis `oom`/`oom_kill` apparaissent. À limite égale, la composition et la pression décident de l'issue.

**Indicateurs complémentaires.** `workingset_refault_file` et `workingset_refault_anon` comptent les pages évincées puis rechargées : un refault élevé signifie que le working set dépasse la limite ou que le reclaim évince des pages encore utiles. `pgmajfault` élevé indique des I/O de pages (swap ou fichier). `allocstall` élevé indique du reclaim direct. `memory.swap.current` et `memory.swap.peak` montrent la pression sortie en swap. Tous les compteurs de cgroup sont **cumulatifs depuis la création** ; un cgroup recréé à chaque redémarrage de conteneur repart à zéro, ce qui peut masquer un incident récurrent. Corrélez toujours avec `dmesg` et les événements de redémarrage.

**Piège** : alerter sur la valeur absolue de `memory.events` ; utilisez des dérivées sur fenêtre. **Piège** : regarder `memory.current` seul et manquer un `full` élevé qui explique la latence. **Piège** : confondre `memory.events` agrégé et `memory.events.local`. **Piège** : croire que `total` de la PSI est un pourcentage instantané ; c'est un cumul depuis le démarrage.

[Approfondir : pression PSI et indicateurs →](cours-complet.html#53-pression-psi-et-indicateurs)

### 6.4 OOM : qui est tué, pourquoi et comment le prévenir

Il existe deux OOM. L'**OOM global** survient quand un nœud NUMA n'a plus de mémoire récupérable (`CONSTRAINT_NODE` dans `dmesg`) ; le noyau choisit une victime parmi toutes les tâches éligibles du nœud. L'**OOM de cgroup** survient quand un cgroup atteint `memory.max` sans reclaim possible (`CONSTRAINT_MEMCG`) ; la victime est choisie parmi les tâches du cgroup et de ses descendants. Un processus d'un sous-cgroup enfant peut être tué parce que le parent a atteint sa limite, ce qui explique qu'un conteneur semble « sous sa limite » alors que le pod ou la racine a déclenché l'OOM : dans le rapport noyau, `oom_memcg` désigne le cgroup dont la limite a été franchie et `task_memcg` celui où réside la victime.

**Comment le noyau choisit la victime.** Pour chaque tâche éligible du domaine, `oom_badness()` calcule un score à partir des pages résidentes (anon, fichier, shmem), du swap et des tables de pages, normalisé par la taille du domaine, puis applique `oom_score_adj` (de -1000 à +1000). Un ajustement de -1000 annule le score et rend la tâche inéligible à l'OOM global ; il ne la protège ni d'un OOM de cgroup, ni de `oom.group`, ni d'un `SIGKILL`. La tâche au score le plus élevé est retenue. Si `memory.oom.group=1`, le noyau tue toutes les tâches du cgroup et incrémente `oom_group_kill` ; sinon il tue une seule tâche et incrémente `oom_kill`. Le thread `oom_reaper` libère ensuite le `mm` de la victime sans attendre la fin complète de sa mort : un processus bloqué en état `D` peut donc produire un second OOM dans les instants qui suivent. Le processus meurt avec `SIGKILL` (code 137).

**Chronologie typique.** `memory.current` monte vers `memory.max` ; le reclaim s'intensifie (`pgscan`, `pgsteal`, `workingset_refault`, `allocstall`) et `memory.events max` augmente. Si le reclaim échoue (anon sans swap, `mlock`, `unevictable`, slab non récupérable, cache sale bloqué), le noyau tue : `oom`/`oom_kill` s'incrémentent, `dmesg`/`journalctl -k` trace `oom-kill:constraint=CONSTRAINT_MEMCG,...` avec `anon-rss`, `file-rss`, `shmem-rss`, `pgtables` et `oom_score_adj`, et le processus disparaît avec le code 137.

**Exemple chiffré.** Un pod contient un principal (200 Mio d'anonyme), un sidecar (60 Mio) et un helper (10 Mio). Sans `oom.group`, l'OOM tue probablement le principal et laisse le pod incohérent ; avec `oom.group=1`, les trois meurent ensemble et le conteneur redémarre proprement, mais le sidecar critique est aussi tué. Un sidecar qui doit survivre ne doit pas partager le même cgroup de cycle de vie. **Piège** : croire que `oom_score_adj=-1000` protège d'un OOM de cgroup ; cela ne protège que de l'OOM global.

**Facteurs qui rendent l'OOM surprenant** : page cache facturé au cgroup (récupérable, sauf s'il est sale) ; shmem de `/dev/shm` ou d'`emptyDir` mémoire ; slab et sockets ; `mlock`/huge pages ; limite d'un parent plus restrictive ; THP qui arrondit par blocs de 2 Mio ; `oom_score_adj` mal placé. La prévention combine dimensionnement avec profil de charge, `memory.high` avec marge sous `memory.max`, `memory.max` au-dessus du pic soutenu, `memory.oom.group=1` pour les pods, `memory.min`/`low` pour les charges garanties, surveillance de la PSI et de `memory.events`, limitation du cache sale et des shmem, test de saturation, et redémarrage/éviction contrôlés.

**Piège** : augmenter `memory.max` sans lire `memory.events`, le pic et la composition. Si la cause est une fuite, vous ne gagnez que quelques heures ; si la cause est un cache sale bloqué, augmenter la limite ne règle pas le stockage. **Piège** : conclure à un OOM à partir du seul code 137 ; une sonde, un `kubectl delete` ou une préemption produisent aussi 137. **Piège** : lire `memory.events` d'un conteneur recréé : ses compteurs repartent de zéro.

> **À retenir**
> - Le reclaim libère d'abord le fichier propre, puis les pages sales après writeback, puis l'anonyme via swap ; l'OOM est le dernier recours.
> - `kswapd` agit en arrière-plan ; le reclaim direct bloque l'allocateur et fait grimper `allocstall` et la latence.
> - `memory.max` plafonne et peut tuer ; `high` ralentit sans tuer ; `low` protège au mieux ; `min` protège durement ; `swap.max=0` rapproche l'OOM.
> - La PSI et `memory.events` lus en delta disent si le service souffre vraiment ; la composition `anon`/`file`/`shmem` dit pourquoi.
> - L'OOM de cgroup se distingue de l'OOM global par `CONSTRAINT_MEMCG`/`CONSTRAINT_NODE` ; `oom.group=1` tue tout le cgroup et `oom_score_adj=-1000` ne protège que de l'OOM global.

[Approfondir : OOM, victime et prévention →](cours-complet.html#54-oom-qui-est-tue-et-pourquoi)

## 7. Mémoire partagée, tmpfs, shmem et secrets

### 7.1 Les mécanismes du partage mémoire

Plusieurs mécanismes permettent à des processus de voir les mêmes pages physiques. **`mmap(MAP_SHARED|MAP_ANONYMOUS)`** crée un segment anonyme partagé, hérité après `fork` et détruit quand le dernier mappeur disparaît. **POSIX shm** (`shm_open`) crée un objet nommé dans `/dev/shm` (tmpfs) ; il persiste jusqu'à `shm_unlink` et la fermeture du dernier descripteur ou mapping. **`memfd_create`** crée un fichier mémoire anonyme identifié par un simple fd, sans nom dans le système de fichiers, transmissible par `SCM_RIGHTS` ; il peut être scellé (`F_SEAL_SHRINK`, `F_SEAL_GROW`, `F_SEAL_WRITE`, `F_SEAL_SEAL`) pour garantir l'intégrité de son contenu, pas sa confidentialité. **tmpfs** est un système de fichiers sans stockage : ses inodes et données vivent dans le page cache et sont comptés comme **shmem**. Un fichier mappé `MAP_SHARED` reste au contraire du **page cache fichier** adossé au disque.

Le **shmem** est donc un objet de page cache « sans fichier sur disque ». Sous pression, ses pages peuvent être écrites dans le **swap** si le swap est actif et autorisé par le cgroup (`memory.swap.max`) : « tmpfs » ne signifie pas « épinglé en RAM ». Un fichier de `/dev/shm` peut donc finir sur le disque de swap, ce qui surprend pour le dimensionnement et pose un problème pour les secrets. Les limites d'un tmpfs (`size=`, `nr_inodes=`, `mode=`) sont **indépendantes** de `memory.max` du cgroup : un `/dev/shm` de 64 Mio dans un conteneur peut afficher de l'espace libre alors que le cgroup est à 99 % de sa limite, et inversement un tmpfs de 8 Gio peut être plafonné par un cgroup de 512 Mio.

En conteneur, `/dev/shm` est un tmpfs propre du conteneur, souvent limité à 64 Mio par défaut dans Docker (`--shm-size`) et par un `emptyDir{medium: Memory}` dans Kubernetes (taille dépendant du runtime). Trop petit, il provoque des `ENOSPC` ou `SIGBUS` dans les applications qui l'utilisent (bases de données, navigateurs, calcul distribué) ; trop grand, il consomme la mémoire du pod et peut déclencher un `OOMKilled`. Un volume `hostPath` pointant sur `/dev/shm` de l'hôte ou un tmpfs partagé expose la mémoire d'un autre locataire et casse l'isolation : à proscrire.

**`memfd_secret`** (noyau 5.14+, `CONFIG_SECRETMEM`, x86) va plus loin : les pages sont retirées du **direct map** du noyau, si bien qu'une lecture arbitraire de la mémoire noyau à son adresse linéaire ne peut pas les atteindre. Elles ne sont pas swappables, pas dumpables par défaut et destinées à des secrets cryptographiques à courte durée de vie. Les contraintes sont réelles : support noyau et architecture, privilèges ou paramètres de boot selon la distribution, limites de taille, pas de partage simple. C'est une défense en profondeur, pas un substitut à la limitation des privilèges, au chiffrement du swap et à une durée de vie courte.

**Piège** : croire que `shm_unlink` libère immédiatement les pages ; elles restent tant qu'un mapping ou un fd existe. **Piège** : croire qu'un `memfd` scellé protège le secret ; il protège l'intégrité, pas la lecture par un processus qui possède le fd. **Piège** : confondre `df /dev/shm` et capacité mémoire du cgroup ; seule la comptabilité cgroup compte pour la limite.

[Approfondir : mécanismes de mémoire partagée →](cours-complet.html#61-memoire-partagee-les-mecanismes)

### 7.2 Comptabilité, fuites et doubles comptages

La règle de comptabilité du shmem est simple mais lourde de conséquences : une page shmem est facturée au **cgroup qui l'a créée ou allouée** (le premier écrivain), pas à celui qui la mappe simplement. Un segment créé par un conteneur « plateforme » et mappé par dix conteneurs applicatifs est compté chez le créateur : les consommateurs voient leur RSS augmenter sans que leur `memory.current` bouge, et le créateur peut être tué par un OOM qu'il n'explique pas. À l'inverse, un consommateur peut faire grossir le cgroup d'un producteur en écrivant dans un fichier tmpfs partagé. C'est une cause classique de « fuite inter-conteneurs ».

Pour le **page cache fichier**, la page n'existe qu'une fois en RAM, partagée par tous les lecteurs. Elle est facturée au premier cgroup qui l'a chargée ; un second conteneur qui lit la même page la touche sans créer de nouvelle charge tant qu'elle reste résidente. Si le premier cgroup s'arrête, la page peut rester en cache ou être récupérée, et un redémarrage peut la refacturer au nouveau lecteur. Il en résulte des `memory.current` qui ne suivent pas exactement la somme des RSS et des écarts selon l'ordre des lectures. Un volume réseau ou un fichier partagé peut ainsi « prêter » de la mémoire à un pod sans qu'il l'ait demandée.

Les **fuites de shmem** ont plusieurs formes : un segment POSIX créé puis abandonné sans `shm_unlink` reste dans `/dev/shm` ; un fichier supprimé mais encore ouvert ou mappé garde ses pages (`lsof +L1`, `/proc/<pid>/maps` montre `(deleted)`) ; un segment SysV (`shmget`) survit souvent aux processus et obéit à `kernel.shmmni`, `shmmax`, `shmall` (`ipcs -m`, `ipcrm`). Un segment `MAP_SHARED|MAP_ANONYMOUS` disparaît avec son dernier mappeur, mais un enfant qui en hérite et reste vivant le maintient.

**Diagnostic pas à pas d'une fuite shmem.** Commencez par `ls -lah /dev/shm` et `df -h /dev/shm` **dans le namespace du conteneur concerné**, pas sur l'hôte. Sur l'hôte, `lsof +L1` révèle les fichiers supprimés encore ouverts ou mappés ; `ipcs -m` couvre SysV. Ensuite, lisez `memory.stat` : si `shmem` représente 90 % de `memory.current` et que `inactive_anon`/`active_anon` suivent, le budget est consommé par du tmpfs ; si `file` est élevé mais `shmem` faible et `file_dirty` nul, il s'agit plutôt de page cache disque, récupérable. Comparez avec `/proc/<pid>/maps` : une ligne `/dev/shm/foo (deleted)` ou `memfd:nom (deleted)` indique un mapping vivant. Enfin, `unevictable` indique ce que `mlock` ou hugetlb empêche de récupérer.

**Exemple chiffré.** Un pod avec `memory.max=512Mi` voit `memory.current` à 480 Mio sans processus gros consommateur. `memory.stat` montre `shmem=300M`, `anon=120M`, `file` incluant ces 300M, `kernel=40M`. Le fichier `/dev/shm/partage` de 300 Mio a été créé par ce pod puis mappé par un autre : la limite et l'OOM restent chez le créateur. `df -h /dev/shm` affichait pourtant de l'espace libre (tmpfs dimensionné à 1 Gio). La correction consiste à réduire la taille du segment, à le sortir du cgroup créateur ou à dimensionner la limite en conséquence, pas à augmenter le tmpfs.

**Piège** : chercher le coupable dans `ps` par RSS alors que la mémoire est du shmem détenu par un fichier ou un mappage. **Piège** : additionner `shmem` et `file` dans `memory.stat` (double comptage). **Piège** : croire qu'un `unlink` libère les pages immédiatement. **Piège** : oublier les volumes `emptyDir: {medium: Memory}` et les volumes `secret` montés en tmpfs, qui consomment aussi du shmem.

[Approfondir : fuites, doubles comptages et diagnostic →](cours-complet.html#62-fuites-doubles-comptages-et-diagnostic)

### 7.3 Secrets en mémoire : menaces et défenses

Un secret (clé, mot de passe, jeton, certificat privé) peut fuiter par de nombreux canaux : **swap** (pages anonymes ou shmem écrites sur disque), **core dumps**, **ptrace** et `/proc/<pid>/mem`, **`/proc/<pid>/environ`**, mémoire non initialisée, `fork`/COW, **KSM**, logs et monitoring, volumes partagés, hibernation. Aucune mesure n'étant parfaite, il faut raisonner en couches et définir un modèle de menace.

**Core dumps.** Un core n'est pas un dump exhaustif : le noyau filtre les VMA selon `coredump_filter` (anonyme privé, anonyme partagé, mappings privés/partagés de fichiers, ELF headers, hugetlb, pages `MADV_DONTDUMP`). Un secret en anonyme privée peut donc se retrouver dans un core si `RLIMIT_CORE` est non nul et si le filtrage l'inclut. Réduisez le risque avec `RLIMIT_CORE=0`, `prctl(PR_SET_DUMPABLE, 0)`, `LimitCORE=0`/`CoredumpFilter=` via systemd, et `madvise(MADV_DONTDUMP)` sur les zones sensibles ; attention aux `core_pattern` qui envoient les cores vers un collecteur tiers (Sentry, Apport, `systemd-coredump`) où ils sont conservés et accessibles à d'autres.

**Accès par `/proc` et `ptrace`.** Un processus du même UID peut souvent lire `/proc/<pid>/mem` ou utiliser `ptrace()`/`process_vm_readv()`, selon les droits et `kernel.yama.ptrace_scope` (0 = classique, 1 = descendants, 2 = admin, 3 = aucun). `PR_SET_DUMPABLE=0` bloque le ptrace non privilégié et la lecture de `/proc/<pid>/mem` par un autre UID, mais ne protège ni d'un processus root, ni d'une faille noyau, ni d'un dump effectué avant le durcissement. Un conteneur partageant le PID namespace de l'hôte ou tournant privilégié peut inspecter d'autres processus : `hostPID`, `hostIPC`, `privileged` et les montages de `/proc` de l'hôte sont à proscrire.

**Secrets en tmpfs et page cache.** Un secret écrit dans un fichier ordinaire (même supprimé ensuite) ou dans `/dev/shm` survit dans le page cache ou les pages shmem jusqu'à leur éviction ; un autre processus avec accès au fichier ou au montage peut le relire, et un dump ou une hibernation peut le capturer. Pour un secret en tmpfs, `mlock` empêche le swap et `MADV_DONTDUMP` le core, mais le contenu reste lisible par quiconque a accès au fichier ou aux privilèges du cgroup/namespace. Préférez des buffers verrouillés et effacés explicitement (`explicit_bzero`, `memset_s`, `OPENSSL_cleanse`), car le compilateur peut optimiser un `memset` sur une variable morte ; attention aux copies temporaires (`std::string`, logs, exceptions, messages d'erreur) qui recopient le secret hors de la zone protégée.

**Défenses pratiques.** Minimisez la durée de vie des secrets en clair, chiffrez au repos et en mémoire si possible, évitez les copies et les variables d'environnement (visibles dans `/proc/<pid>/environ`, héritées par les sidecars, exposées aux dumps), préférez des secrets montés en lecture seule et renouvelés. Utilisez `mlock` avec des limites dimensionnées (pour ne pas précipiter l'OOM), `MADV_DONTDUMP`, `RLIMIT_CORE=0`, `PR_SET_DUMPABLE=0`, swap chiffré ou désactivé, `memfd_secret` pour les secrets critiques, désactivation de KSM sur les zones sensibles (`MADV_UNMERGEABLE`), et limitation des accès (`ptrace_scope`, utilisateurs dédiés, namespaces privés, pas de `hostPath` vers `/dev/shm` ou `/proc`). Les secrets dans les variables d'environnement Kubernetes sont visibles dans le pod et les manifestes ; préférez les volumes éphémères ou un agent de secrets.

**Piège** : croire que `mlock` chiffre ou protège contre les lectures applicatives ; il empêche seulement le swap/reclaim. **Piège** : journaliser un secret « en debug » ou le laisser dans un message d'erreur. **Piège** : utiliser `memset` sur une variable morte ; le compilateur peut l'éliminer. **Piège** : supposer que supprimer un fichier efface ses pages du page cache ou du swap.

[Approfondir : secrets en mémoire, menaces et défenses →](cours-complet.html#63-secrets-en-memoire-menaces-et-defenses)

### 7.4 KSM, pages zéro et déduplication

La **page zéro** est une page partagée en lecture seule servie aux lectures d'anonymes neufs non écrits : elle économise des pages physiques pour les grandes zones virtuelles peu utilisées et explique qu'un premier accès en lecture n'alloue pas nécessairement de page privée. Elle ne doit pas être confondue avec une absence d'engagement : l'écriture, elle, allouera bien une page.

**KSM** (*Kernel Samepage Merging*) est un thread noyau (`ksmd`) qui scanne les pages anonymes marquées `MADV_MERGEABLE` et fusionne les pages identiques en une seule page en lecture seule, économisant de la RAM. On l'active et le surveille via `/sys/kernel/mm/ksm/` (`run`, `pages_shared`, `pages_sharing`, `pages_unshared`, `pages_volatile`, `sleep_millisecs`). Il est utile pour des VM issues du même modèle ou des conteneurs partageant des données identiques, mais il a un coût CPU de scan, ajoute latence et faux partages, et surtout crée des **canaux auxiliaires** : des attaques de déduplication permettent de déduire le contenu d'une page en observant si elle a été fusionnée ou le temps d'accès. Pour des locataires non fiables, KSM est généralement déconseillé ; sur les zones sensibles, utilisez `MADV_UNMERGEABLE` ou `prctl(PR_SET_MDWE, ...)` selon version, ou désactivez-le globalement. Beaucoup de distributions le laissent désactivé par défaut.

**zswap/zram** compressent aussi de la mémoire, mais au niveau du swap (module 3) ; ils ne dédupliquent pas des pages anonymes actives comme KSM et posent d'autres questions de comptabilité (pool noyau ou cgroup).

**Piège** : voir KSM comme un gain « gratuit » sans mesurer `pages_sharing`/`pages_shared` (un faible taux de partage coûte du CPU pour rien). **Piège** : activer KSM sur un nœud multi-tenant hostile et croire les secrets protégés. **Piège** : confondre page zéro, pages non résidentes et mémoire réellement engagée.

> **À retenir**
> - shmem (tmpfs, `/dev/shm`, `memfd`, `MAP_SHARED|MAP_ANONYMOUS`) vit en RAM mais peut être swappé ; il est facturé au cgroup créateur.
> - `df /dev/shm` ne dit rien de la limite cgroup ; lisez `memory.stat` et `memory.current`.
> - Un fichier supprimé mais ouvert/mappé garde ses pages : `lsof +L1`, `/proc/<pid>/maps`, `ipcs -m`.
> - Les secrets fuient par swap, cores, ptrace, environ, logs et KSM ; combinez `mlock`, `MADV_DONTDUMP`, `PR_SET_DUMPABLE=0`, swap chiffré et durée de vie courte.
> - KSM et `memfd_secret` sont des outils spécialisés : KSM pour la déduplication avec risque de canal auxiliaire, `memfd_secret` pour soustraire les pages au direct map.

[Approfondir : KSM, pages zéro et déduplication →](cours-complet.html#64-ksm-pages-zero-et-deduplication)

## 8. Conteneurs, Kubernetes et isolation mémoire

### 8.1 De la requête Kubernetes au cgroup

Un **conteneur** n'est pas une petite VM : c'est un processus Linux isolé par des **namespaces** (ce qu'il voit) et limité par des **cgroups** (ce qu'il peut consommer). Tous les conteneurs d'un nœud partagent le même noyau, donc une fuite, un OOM ou une faille noyau ne restent pas forcément confinés. Un **pod** regroupe un ou plusieurs conteneurs partageant réseau, IPC et éventuellement volumes, avec un cgroup de pod agrégé et un cgroup par conteneur. Le **scheduler** place les pods selon les **requests** ; le **kubelet** et le **CRI** (containerd/CRI-O) créent les cgroups et écrivent les limites ; le **noyau** facture les pages et déclenche le reclaim ou l'OOM.

**Pas à pas d'un manifeste à la mort d'un conteneur.** Pod Burstable avec `requests.memory: 512Mi` et `limits.memory: 1Gi`. (1) Admission : si seule une limite est déclarée, l'API recopie souvent la limite dans la request ; sans request ni limite, le pod est BestEffort. (2) Planification : le scheduler cherche un nœud dont l'`allocatable` restant couvre 512 Mi ; sinon `Pending` (`FailedScheduling`). Il peut placer le pod même si la somme des limites dépasse la RAM : les limites sont des plafonds, pas des réservations. (3) Création : kubelet et CRI créent les cgroups (`/kubepods.slice/...`) et écrivent `memory.max=1Gi` sur le conteneur ; selon `MemoryQoS`, le kubelet peut aussi écrire `memory.min`/`low` depuis la request et `memory.high`. (4) Exécution : les pages sont facturées au conteneur puis remontent au pod et aux ancêtres ; page cache, shmem (`/dev/shm`, `emptyDir{medium: Memory}`) et mémoire noyau attribuée comptent. (5) Dépassement : si l'anonyme non swappable dépasse 1 Gi, l'OOM tue un processus ou tout le cgroup avec `oom.group=1` ; le conteneur finit en `OOMKilled` (137) et redémarre selon `restartPolicy`. (6) Autres fins : si le nœud manque de mémoire, kubelet peut l'**évincer** (`Evicted`, `MemoryPressure`) ou le noyau déclencher un OOM global (`CONSTRAINT_NODE`) ; sonde, `kubectl delete` ou préemption donnent aussi 137.

**Exemple chiffré : requests ≠ protection.** Nœud avec 2 Gi d'`allocatable` et quatre pods (request 512 Mi, limite 1 Gi). Les requests totalisent 2 Gi : le scheduler accepte les quatre. Si les quatre montent à 800 Mi, la consommation atteint 3,2 Gi > 2 Gi : le nœud entre en pression, kubelet évince ou le noyau déclenche un OOM global, alors qu'aucun conteneur n'a atteint 1 Gi. Un seul pod pourrait monter à 1 Gi sans OOM de cgroup, mais évincerait les autres.

**Ce que les requests et limites deviennent.** `requests` sert au scheduler, à la QoS et, selon `MemoryQoS`, aux protections `memory.min`/`low` ; ce n'est pas un plafond. `limits` devient `memory.max` du conteneur ; il n'existe historiquement pas de limite de pod (le cgroup du pod sert au regroupement et à la comptabilité), mais les versions récentes peuvent introduire `PodLevelResources` ; vérifiez les deux niveaux. Le nœud a aussi des réservations `kube-reserved`/`system-reserved` et des seuils `evictionHard`/`evictionSoft` (par exemple `memory.available<100Mi`) : ils déterminent la capacité réellement planifiable.

**Piège** : croire qu'une request garantit la mémoire ; elle réserve de la capacité de planification, pas de la RAM au moment du pic. **Piège** : déclarer une limite sans request, ou l'inverse, sans comprendre ce que l'API recopie. **Piège** : oublier que le scheduler peut refuser un pod (`Pending`) alors que le nœud a de la RAM libre, parce que les requests des autres pods réservent déjà cette RAM.

[Approfondir : de la requête Kubernetes au cgroup →](cours-complet.html#71-de-la-requete-kubernetes-au-cgroup)

### 8.2 QoS, working set et métriques

La **QoS** (`qosClass`) classe les pods selon leurs requests et limites. **Guaranteed** : tous les conteneurs ont des requests égales à leurs limites pour la mémoire et le CPU ; le pod est prioritaire pour la protection (le kubelet peut écrire `memory.min` = request) et moins susceptible d'être évincé. **Burstable** : au moins une request ou limite est définie sans être Guaranteed ; l'usage est élastique jusqu'à la limite, l'éviction est possible sous pression. **BestEffort** : aucune request ni limite ; le pod peut utiliser la mémoire disponible mais est le premier évincé et le premier soumis à l'OOM du nœud. La QoS influence l'éviction et la protection, pas la limite elle-même.

Le **working set** est la métrique clé : `working_set ≈ usage - inactive_file`. `memory.current` et `container_memory_usage_bytes` agrègent anonyme, page cache (dont shmem selon le noyau) et noyau attribué, hors swap. Un usage de 500 Mio pour une limite de 512 Mio peut n'être que 150 Mio de working set si 350 Mio sont du cache propre inactif ; à l'inverse, 470 Mio dont 430 Mio d'anonyme placent le working set à 92 %. `kubectl top pod` est échantillonné, arrondi et agrège les conteneurs sans montrer la limite ni la composition : utilisez-le pour une tendance. Dans Prometheus/cAdvisor, excluez le conteneur `pause` (`POD`) et ne doublez pas les postes déjà inclus dans `usage`.

**Tableau des fins de vie.**

| Mécanisme | Déclencheur | Trace typique | Mitigation |
|---|---|---|---|
| OOM de cgroup | `memory.max` conteneur, pod ou parent atteint, reclaim insuffisant | `OOMKilled`, `memory.events oom_kill`, `dmesg CONSTRAINT_MEMCG` | Limite au-dessus du pic, réduire shmem/fuite, `oom.group` |
| Éviction kubelet | Pression du nœud (`memory.available`, `MemoryPressure`) | `status.reason: Evicted`, événements kubelet | Réservations, seuils, requests réalistes, priorité |
| OOM global du nœud | Nœud sans mémoire récupérable | `dmesg CONSTRAINT_NODE`, `oom_score_adj` | Réservations, overcommit maîtrisé, surveiller noyau/DaemonSets |

**Volumes mémoire et sidecars.** `/dev/shm` (Docker `--shm-size`, défaut 64 Mio) et `emptyDir{medium: Memory}` sont du tmpfs compté dans le pod et soumis à `memory.max` ; `sizeLimit` borne le volume mais son usage entre aussi dans la limite. Un `emptyDir` par défaut écrit sur le disque et peut déclencher une éviction `ephemeral-storage`. Les volumes `secret` sont montés en tmpfs. Chaque sidecar a son cgroup et sa limite ; un sidecar BestEffort est évincé en premier mais consomme la mémoire du nœud. Les init containers s'exécutent séquentiellement et leur pic compte dans le pod.

**Piège** : confondre `container_memory_usage_bytes` (cache inclus) et `container_memory_working_set_bytes` (cache inactif retiré) ; écrivez la formule utilisée dans vos dashboards. **Piège** : croire que `Guaranteed` protège d'un OOM de nœud si la capacité totale est insuffisante ; `requests = limits` aide à l'éviction et à la planification, pas à créer de la RAM. **Piège** : oublier les sidecars, DaemonSets et volumes mémoire dans le budget du pod ou du nœud.

[Approfondir : travailler avec les métriques et la QoS →](cours-complet.html#71-de-la-requete-kubernetes-au-cgroup)

### 8.3 Diagnostiquer un OOMKilled

**Méthode en six étapes.** (1) **Confirmer l'OOM** : `kubectl describe pod` (`OOMKilled`, 137), événements, logs kubelet, `dmesg`/`journalctl -k` ; écarter un `SIGKILL` de sonde, de `delete` ou de préemption. (2) **Identifier le niveau** : conteneur, pod, nœud (éviction) ou OOM global ; `kubectl get pod -o yaml` pour requests, limites et QoS ; `kubectl describe node` pour `Allocated resources`, `Capacity`/`Allocatable` et `MemoryPressure` ; `memory.events` si accessible. (3) **Regarder la courbe** : `container_memory_working_set_bytes`, `usage_bytes`, `rss`, `cache`, `swap`, `spec_memory_limit_bytes` ; pic, durée, part cache/anon/shmem, corrélation avec charge et déploiements. (4) **Expliquer** : fuite, pic de trafic, gros fichier, `/dev/shm`, sidecar, init container, volume mémoire, limite trop basse, fragmentation/THP, nœud en pression. (5) **Corriger** : dimensionner avec marge, réduire le working set, corriger la fuite, séparer les charges, ajuster `/dev/shm`/`emptyDir`, protéger les charges critiques, configurer l'éviction et alerter sur le working set et la PSI. (6) **Conserver les preuves** avant suppression : `kubectl describe`, `logs --previous`, YAML, événements, ligne `dmesg`, courbes.

**Exemple guidé.** Pod en boucle de redémarrage : `Reason: OOMKilled`, `Exit Code: 137`, limite `512Mi`. `dmesg` contient `constraint=CONSTRAINT_MEMCG`, `oom_memcg=.../pod...`, `task_memcg=.../conteneur`, `anon-rss≈488 Mio`, `file-rss≈20 Mio`, `shmem-rss≈8 Mio`, `pgtables≈4 Mio`. L'anonyme domine : working set ≈ 500 Mio sur 512 (98 %), pas du cache récupérable. Si `requests.memory=128Mi` et `limits.memory=512Mi`, le pod est Burstable. Une pente qui grimpe depuis des jours oriente vers une fuite ou un sous-dimensionnement plutôt qu'un pic ponctuel. Corrélez l'heure avec un déploiement, un batch, un sidecar ou un volume; si le pic est réel, augmentez la limite avec marge (700 Mi), la request et vérifiez le nœud ; sinon corrigez la cause.

**Erreur fréquente** : passer la limite de 512 Mi à 2 Gi sans lire la courbe. **Piège** : un `kubectl logs --previous` vide ne prouve rien, `SIGKILL` ne vide pas les buffers. **Piège** : après recréation, les compteurs cgroup repartent à zéro : sans capture préalable, l'incident est impossible à reconstituer. **Piège** : `oom_memcg` (limite franchie) diffère de `task_memcg` (emplacement de la victime).

[Approfondir : diagnostiquer un OOMKilled →](cours-complet.html#72-diagnostiquer-un-oomkilled)

### 8.4 Isolation multi-tenant et nœud sous pression

Quand plusieurs pods sont tués ou évincés, commencez par le nœud. (1) `kubectl describe node` : `MemoryPressure`, `Allocated resources`, `Capacity`/`Allocatable`, `kube-reserved`/`system-reserved`, `evictionHard`/`evictionSoft`. (2) Comparez requests et limites à l'`allocatable` ; des requests à 90 % laissent peu de marge. (3) Additionnez les working sets réels, DaemonSets, sidecars et conteneurs d'infrastructure inclus. (4) Regardez la mémoire non attribuée : slab, sockets, conntrack, buffers réseau, tmpfs, processus hors Kubernetes. (5) Distinguez `Evicted` (kubelet), `OOMKilled` (memcg) et `CONSTRAINT_NODE` (OOM global), avec QoS, `priorityClassName` et ordre temporel. (6) Corrigez à la bonne échelle : requests, limites, réservations, éviction, répartition, volumes mémoire, marge N+1.

**Exemple chiffré.** Nœud de 16 384 Mio avec 1 024 Mio de `system-reserved`, 1 024 Mio de `kube-reserved` et 200 Mio d'`evictionHard` : `allocatable ≈ 14 136 Mio`. Après 1 200 Mio de DaemonSets et 15 % de marge, il reste ≈ 10 996 Mio de requests applicatives. Avec des pods à 650 Mio de request et 980 Mio de limite, 16 tiennent par les requests (10 400 Mio), mais leurs limites totalisent 15 680 Mio et un pic corrélé (16 × 800 + 1 200 = 14 000 Mio) frôle l'allocatable : `MemoryPressure` et évictions, sans qu'aucun conteneur ait forcément dépassé son `memory.max`.

**Pièges d'isolation.** Les pics corrélés (lot à la même heure, déploiement qui recharge les caches, DaemonSet qui grossit) sont le vrai risque. Les **sidecars** et **DaemonSets** consomment souvent hors budget ; limitez-les et comptez-les. Une partie de la **mémoire noyau** n'est pas attribuée aux pods. Les **volumes partagés** (`/dev/shm`, `hostPath`, `hostIPC`, `hostPID`) cassent l'isolation. Les **huge pages** (`hugepages-2Mi`) consomment un pool réservé du nœud. Vérifiez le driver `systemd` (`kubelet --cgroup-driver`, `stat -fc %T /sys/fs/cgroup`). Un conteneur privilégié peut modifier les cgroups de l'hôte : exigez non-root, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`, seccomp/AppArmor/SELinux et `cgroupns` privé.

**Piège** : se fier à `kubectl top nodes` (échantillonné et incomplet) ou à la somme des `limits` pour conclure que le nœud est surchargé, alors que ce sont les requests, les réservations ou la mémoire noyau qui manquent. **Piège** : augmenter une limite de pod sans vérifier la capacité restante du nœud ; vous déplacez le problème vers l'éviction des voisins. **Piège** : croire que les cgroups protègent du noyau partagé ou des canaux auxiliaires (KSM, cache, THP).

> **À retenir**
> - Le scheduler planifie sur les requests ; les limites deviennent `memory.max` et ne réservent rien. La QoS (Guaranteed, Burstable, BestEffort) pilote la protection et l'éviction.
> - Le working set (`usage - inactive_file`) est la métrique de dimensionnement ; `usage` inclut le cache, `kubectl top` est échantillonné.
> - `OOMKilled` = OOM de cgroup ou de nœud ; `Evicted` = décision du kubelet ; `Pending` = problème de planification ; tous peuvent partager le code 137 avec un `SIGKILL`.
> - Diagnostiquer un `OOMKilled` : confirmer, identifier le niveau, lire la courbe et la composition, corréler avec la charge, corriger la cause, conserver les preuves.
> - Nœud sous pression : vérifiez réservations, requests, somme des working sets, DaemonSets, mémoire noyau et volumes ; isolez privilèges et namespaces.

[Approfondir : isolation multi-tenant et pièges →](cours-complet.html#73-isolation-multi-tenant-et-pieges)

## 9. Dimensionner, exploiter, sécuriser et auditer

### 9.1 Construire un budget mémoire

Dimensionner n'est pas « prendre le pic observé et ajouter 20 % ». Il faut partir d'un **working set** mesuré sous charge, sur un cycle complet (journée, semaine, batch), et distinguer ce qui est récupérable de ce qui ne l'est pas. Pour chaque service, décomposez le budget en postes : **anonyme privé** (working set, base du dimensionnement), **anonyme partagé / shmem** (borné par `size` et par la limite), **page cache utile** (récupérable, mais à inclure si la performance en dépend), **page cache sale** (dépend du writeback et du stockage), **noyau attribué** (`slab`, `sock`, `pagetables`, `kernel_stack`, souvent sous-estimé), **huge pages** (granularité 2 Mio/1 Gio, non récupérable comme du cache), **pics de rafale et de traitement** (test de charge, benchmark, replay), et **fragmentation/compaction** (`compact_stall`, échecs THP).

**Exemple chiffré complet.** Service en régime : 400 Mio d'anonyme (working set), pic de rafale à 700 Mio, 200 Mio de cache utile à la latence, 40 Mio de shmem, 30 Mio de noyau attribué, sidecar de 80 Mio. Le pic du conteneur principal vaut `700 + 200 + 40 + 30 = 970 Mio` ; avec 20 % de marge, la limite se place vers 1 164 Mio, arrondie à 1 200 Mio. La request se calcule sur le régime soutenu et les besoins de planification : `(400 + 200 + 40 + 30) × 1,10 ≈ 737 Mio`, soit environ 750 Mio. Le sidecar a son propre cgroup : ajoutez sa request et sa limite au pod, pas au conteneur principal. Le cache utile mérite une décision explicite : le retirer de la request sous-estime la mémoire nécessaire à la performance ; le retirer de la limite laisse le noyau l'évincer sous pression, ce qui peut faire chuter le débit sans OOM. Ne comptez jamais deux fois le même cache (dans le working set et dans une ligne « cache » séparée).

**Choisir `max`, `high`, `low/min`, `swap.max`.** `memory.max` se place au-dessus du pic soutenu, avec une marge explicite pour les rafales et les fuites lentes ; trop bas, il provoque des OOM ; trop haut, il laisse un service envahir le nœud et déclencher l'éviction des autres. `memory.high` se place entre le régime soutenu et `max` (par exemple 80 à 90 % de `max`) pour déclencher reclaim et throttling avant la limite dure, sans étrangler le service en régime normal. `memory.low`/`min` servent aux charges importantes ou critiques, avec une somme de `min` réellement garantissable sur le nœud. `memory.swap.max` borne le swap du service : `0` rapproche l'OOM, une valeur non nulle ajoute de la latence ; choisissez selon la sensibilité du service. En Kubernetes, les **requests** doivent refléter le besoin réel (working set moyen/pic raisonnable) pour que le scheduler réserve la bonne capacité et que la QoS protège correctement ; ne les sous-estimez pas pour « faire tenir plus de pods ».

**Le piège de l'overcommit.** La somme des limites des pods dépasse souvent la capacité du nœud parce que les pics ne sont pas simultanés : sur un nœud de 8 Gio, des pods totalisant 12 Gio de limites peuvent tenir si leurs working sets restent sous la capacité disponible et si le reclaim fonctionne. Le risque apparaît quand les pics sont **corrélés** ou quand la somme des requests remplit déjà le nœud sans laisser de marge de reclaim. Vérifiez donc trois choses séparément : les requests du scheduler, la somme des limites, et le scénario de pic simultané. Ajoutez les DaemonSets, la mémoire noyau et les réservations système : un nœud peut manquer de mémoire sans qu'aucun pod n'ait atteint sa limite.

**Tests et boucle de réglage.** Éprouvez les scénarios de rafale, de fuite simulée, de fichier géant, de saturation de `/dev/shm` et de charge multi-tenant ; vérifiez les seuils, les alertes, le comportement de redémarrage et la récupération. Après chaque changement, mesurez `memory.events` (`high`, `max`, `oom`, `oom_kill`), la PSI et la latence applicative sur un cycle complet ; une baisse de RSS obtenue par une éviction agressive du cache n'est pas un gain si le p99 se dégrade.

**Piège** : baser une limite sur un RSS moyen ou sur le pic d'un incident sans marge. **Piège** : additionner les `max` des enfants sans vérifier le parent et le nœud. **Piège** : oublier huge pages, shmem, noyau attribué et sidecars dans le budget. **Piège** : considérer `memory.high` comme une seconde limite dure ; c'est un frein qui peut throttler en permanence sans jamais déclencher d'OOM.

[Approfondir : construire un budget mémoire →](cours-complet.html#81-construire-un-budget-memoire)

### 9.2 Alertes et supervision

Une alerte « mémoire > 80 % » est presque toujours mauvaise parce qu'elle mélange trois signaux : le cache récupérable, la pression réelle et la croissance lente. Séparez-les : le **ratio working set / limite** répond à « le service approche-t-il de son plafond ? » ; la **PSI** (`some` et `full`) répond à « les tâches perdent-elles du temps à attendre ? » ; `memory.events` (`high`, `max`, `oom`, `oom_kill`) répond à « le noyau a-t-il déjà dû intervenir ? » ; la **dérive** du working set sur une fenêtre longue répond à « le service fuit-il ou grossit-il ? ». Un service à 85 % d'usage mais 40 % de working set avec une PSI nulle est probablement sain ; un service à 60 % avec une PSI `some` élevée et des `memory.events` qui montent souffre déjà.

**Indicateurs à suivre.** Par service : `working_set`, `memory.current`/`memory.max`, `memory.peak`, composition `memory.stat` (`anon`, `file`, `shmem`, `slab`), `memory.events`, `memory.pressure`. Par nœud : `MemAvailable`, PSI global, `Dirty`/`Writeback`, `SUnreclaim`, `PageTables`, `numa_*`, `compact_stall`, usage et I/O de swap, évictions Kubernetes, `MemoryPressure`. Par application : latence p99/p99.9, erreurs, GC, files d'attente, taux de cache, redémarrages `OOMKilled`. Par stockage : capacité et inodes de `emptyDir`/`/dev/shm`, latence si le service écrit beaucoup ou swappe.

**Compteurs monotones.** `memory.events` et les compteurs d'OOM ne font que croître : une alerte sur leur valeur absolue se déclencherait indéfiniment après un incident. Utilisez une variation (`increase`/`delta`) sur une fenêtre courte pour l'incident aigu, et une fenêtre plus longue pour la fuite lente. Combinez un seuil maintenu quelques minutes avec un second seuil de confirmation, et testez l'alerte par injection de charge ou de pression : une règle qui ne s'est jamais déclenchée en test est une hypothèse, pas un garde-fou.

**Exemple de politique lisible.** Alerte **page** si `working_set / limite > 0,90` pendant 5 minutes, ou si `PSI some > 0,20` pendant 10 minutes, ou si `oom_kill` augmente sur 5 minutes. Alerte **ticket** si le working set croît de plus de 10 % par heure pendant 6 heures sans hausse de charge, ou si le ratio dépasse 0,75 sur 7 jours. Chaque alerte nomme le service, le pod, la version, le nœud et le runbook. Ajoutez un indicateur de **marge du nœud** (working sets agrégés + réservations + DaemonSets comparés à l'allocatable) et une alerte `MemoryPressure`/`Evicted`, car un pod peut être tué par le nœud sans avoir atteint sa limite.

**Vérifier la définition des métriques.** `container_memory_working_set_bytes` et `container_memory_usage_bytes` ne comptent pas la même chose ; les conteneurs `POD` (pause) et les sidecars sont parfois agrégés ou exclus selon la requête ; `kubectl top` est échantillonné et arrondi. Écrivez la formule dans le tableau de bord et testez-la sur un pod connu. Une alerte correcte sur une métrique mal définie produit soit du bruit, soit un silence dangereux.

Pour le **capacity planning**, suivez la tendance du working set par service (p95/p99 sur 7 et 30 jours), la croissance liée aux données (cache, index, sessions, fuites), la marge du nœud, le nombre de pods par nœud, les réservations et les évictions. Prévoyez la capacité avant que le ratio working set/limite ou la pression ne devienne critique, n'attendez pas l'OOM.

**Piège** : alerter sur `used` ou sur `MemFree` au lieu du working set, de la PSI et de la dérive. **Piège** : poser un seuil sur un compteur cumulatif. **Piège** : surveiller le pod sans surveiller la marge du nœud et les réservations. **Piège** : faire confiance à un dashboard sans connaître la définition de la métrique.

[Approfondir : alertes et supervision →](cours-complet.html#82-alertes-et-supervision)

### 9.3 Exploitation, sécurité mémoire et audit

**Gestion des changements.** Toute modification de limite, de paramètre noyau, de swap, de THP, de KSM ou de `/dev/shm` doit être testée, mesurée et réversible. Versionnez les manifestes et les paramètres (Ansible, Helm, GitOps), documentez les valeurs et les raisons. Pour les **incidents**, un runbook doit dire : collecter métriques, événements kubelet, logs applicatifs, `dmesg`, `memory.events` et `memory.stat` avant de redémarrer ; identifier le niveau (conteneur, pod, nœud) ; mitiguer (augmenter temporairement la limite si le nœud a de la marge, déplacer la charge, redémarrer proprement, ajuster `/dev/shm`) ; faire un post-mortem avec cause racine et actions de prévention. Pour les **fuites**, une croissance lente et monotone du working set non expliquée par la charge est suspecte : profilez le tas (`pprof`, `valgrind massif`, `heaptrack`, profils jemalloc), comparez `smaps_rollup` dans le temps, redémarrez de façon planifiée comme mitigation temporaire seulement, et identifiez la cause (objets, caches non bornés, connexions, buffers, shmem).

**Audit de sécurité par scénarios.** Un audit concret part de trois scénarios d'attaque plutôt que d'une liste de cases à cocher. **Scénario 1 : un pod compromis lit la mémoire d'un voisin.** Il tente `/proc/<pid>/mem`, `ptrace`, un montage de `/sys/fs/cgroup` ou `/dev/shm` de l'hôte, ou un conteneur privilégié. Contrôles : utilisateur non root, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`, `hostPID`/`hostIPC` à false, pas de `hostPath` vers `/proc`, `/sys` ou `/dev/shm`, seccomp et AppArmor/SELinux actifs, `cgroupns` privé, aucun accès en écriture aux cgroups de l'hôte. **Scénario 2 : un secret fuit par un fichier ou un canal mémoire.** Il peut partir dans un core dump, un log de crash, un volume `emptyDir` mémoire, `/dev/shm`, le swap, un snapshot de VM ou une image de conteneur ; contrôlez `core_pattern`, `RLIMIT_CORE`, `systemd-coredump`, swap chiffré ou désactivé, droits de `/dev/shm`, durée de vie des volumes, et mode d'injection des secrets. **Scénario 3 : un locataire dégrade ou observe les autres.** KSM, THP, zswap et partage de pages sont des mécanismes globaux qui créent des canaux auxiliaires ou des effets de bord ; un locataire peut aussi déclencher de la pression pour évincer les autres ou saturer le nœud. Contrôles : nœuds dédiés pour les charges sensibles, quotas et limites par locataire, `priorityClass` et protections Guaranteed, surveillance PSI par pod et par nœud, politiques d'éviction testées, KSM limité ou désactivé sur les nœuds multi-tenant hostiles.

**Collecter des preuves.** Un audit reproductible collecte les manifestes YAML des pods et sidecars, `kubectl get pod -o yaml`, la configuration du runtime, les paramètres noyau et cgroup, les droits des volumes et les résultats de tests négatifs (un pod non privilégié doit échouer à monter `/dev/shm` de l'hôte). Horodatez, calculez un hash ou conservez les fichiers, et limitez la collecte aux métadonnées : ne copiez jamais de secrets ni de contenu de `/proc` dans le rapport. Classez les écarts par risque (accès direct à la mémoire de l'hôte, secret exposé, absence d'isolation) et proposez une remédiation réversible : supprimer le privilège, restreindre le volume, activer seccomp, déplacer la charge sur un nœud dédié.

**Hygiène noyau et plateforme.** Maintenez les mises à jour de sécurité, durcissez `unprivileged_bpf_disabled`, `kptr_restrict`, `dmesg_restrict`, `perf_event_paranoid` ; un conteneur compromis ne doit pas pouvoir lire la mémoire d'autres locataires ni charger du code noyau. Vérifiez la délégation cgroup (`Delegate=`), l'absence d'accès en écriture au `/sys/fs/cgroup` de l'hôte dans les conteneurs, et les volumes `hostPath`. Les volumes mémoire ne sont pas sauvegardés (sauf snapshot applicatif) : ne placez pas de données critiques durables dans tmpfs.

**Piège** : auditer en cochant « non-root : oui » sans tester les montages, les capacités et les volumes. **Piège** : collecter des dumps contenant des secrets dans le rapport d'audit. **Piège** : croire que les cgroups suffisent à isoler la sécurité ; ils isolent la consommation, pas le noyau, les canaux auxiliaires ni les privilèges. **Piège** : corriger un incident OOM sans post-mortem ni test de non-régression ; la même cause reviendra au prochain pic.

> **À retenir**
> - Un budget mémoire part du working set mesuré, du pic soutenu et de la composition ; il sépare récupérable et non récupérable.
> - `memory.max` au-dessus du pic avec marge, `memory.high` entre régime et `max`, `low/min` pour les charges protégées, `swap.max` selon la latence acceptée.
> - L'overcommit des limites est normal ; le risque vient des pics corrélés, des requests trop serrées, des DaemonSets et de la mémoire noyau.
> - Alertez sur le ratio working set/limite, la PSI, les deltas de `memory.events` et la dérive, pas sur `used` ou `MemFree`.
> - L'audit mémoire et sécurité se fait par scénarios, avec preuves horodatées, tests négatifs et remédiations réversibles.

[Approfondir : exploitation et sécurité mémoire →](cours-complet.html#83-exploitation-et-securite-memoire)

## Parcours de révision

Ce parcours de 2 à 4 heures est conçu pour revoir l'essentiel sans relire tout le cours.

**Étape 1 — Vocabulaire et modèle mental (30 à 40 min).** Relisez les chapitres 1 et 2. Sachez redessiner la chaîne : processus → VMA → PGD/PUD/PMD/PTE → page physique → type + état + propriétaire cgroup. Sachez définir page, VMA, page fault mineur/majeur, COW, anonyme/fichier/shmem/noyau, RSS/PSS/USS, `MemAvailable`, overcommit. Faites de tête le calcul des trois processus qui partagent 100 Mio de shmem et 20 Mio privés. Vérifiez que vous savez expliquer pourquoi `free` peut afficher peu de RAM libre sans que le serveur souffre.

**Étape 2 — Pages, cache et allocateurs (30 à 40 min).** Relisez les chapitres 3 et 4. Retenez le cycle propre → sale → writeback → éviction, le rôle de `dirty_ratio` et de `fsync`, les compromis `read`/`mmap`/`O_DIRECT`/`io_uring`, l'effet exact de `MADV_DONTNEED` sur anonyme et sur fichier, et pourquoi `drop_caches` n'est pas une solution d'exploitation. Côté allocateurs, distinguez rétention, fragmentation interne/externe/physique, THP et hugetlbfs, `mlock`/`unevictable`. Sachez lire `buddyinfo`, `compact_stall` et `thp_fault_fallback`.

**Étape 3 — cgroups et pression (40 à 60 min).** Relisez les chapitres 5 et 6. Vérifiez que vous savez expliquer `cgroup.controllers` vs `cgroup.subtree_control`, la règle no internal processes, `memory.current`/`stat`/`events`/`pressure`, et la différence entre `max`, `high`, `low`, `min` et `swap.max`. Refaites l'arbre `app.slice` à 1 Gio avec trois enfants à 700 Mio et expliquez pourquoi un OOM peut venir du parent. Refaites la lecture d'un `memory.stat` sans double compter `shmem` ni `kernel`. Sachez lire la PSI en delta et distinguer `CONSTRAINT_MEMCG` de `CONSTRAINT_NODE`.

**Étape 4 — Partage, Kubernetes et exploitation (40 à 60 min).** Relisez les chapitres 7 à 9. Retenez la comptabilité du shmem au créateur, les mécanismes de fuite (`/dev/shm`, fichiers supprimés ouverts, SysV), les défenses pour les secrets (swap, cores, ptrace, KSM, `memfd_secret`). Côté Kubernetes, sachez raconter le trajet manifeste → scheduler → cgroup → OOM/éviction, distinguer `OOMKilled`, `Evicted` et `Pending`, et lire le working set. Côté exploitation, sachez construire un budget chiffré (working set, pic, cache utile, shmem, noyau, sidecar, marge), choisir `high`/`max`, poser des alertes non trompeuses et mener un audit par scénarios.

**Étape 5 — Auto-évaluation (20 à 30 min).** Sans notes, répondez à ces questions : (1) Que signifie un `memory.current` à 250 Mio pour `memory.max=256M` avec `anon=120M`, `file=100M` dont `shmem=40M`, `kernel=30M` et `swap.max=0` ? (2) Pourquoi 500 pages libres ne suffisent-elles pas pour une THP de 2 Mio ? (3) Comment distinguer une fuite d'une rétention d'allocateur ? (4) Pourquoi un OOM peut-il tuer un processus dont le cgroup est sous sa propre limite ? (5) Que vérifier avant d'augmenter une limite de pod ? (6) Pourquoi une alerte sur `memory.events` brut est-elle trompeuse ? Si une réponse reste floue, relisez la section correspondante et le TP associé.

**Checklist de commandes à connaître.** `free -h`, `/proc/meminfo`, `/proc/vmstat`, `/proc/<pid>/status`, `/proc/<pid>/smaps_rollup`, `/proc/<pid>/maps`, `ps -eo pid,rss,comm`, `/proc/buddyinfo`, `/proc/pagetypeinfo`, `/proc/slabinfo`, `stat -fc %T /sys/fs/cgroup`, `cat /proc/self/cgroup`, `systemd-cgls`, `systemd-cgtop`, `cat /sys/fs/cgroup/<path>/memory.{current,stat,events,pressure,peak,swap.current}`, `kubectl describe pod`, `kubectl describe node`, `kubectl logs --previous`, `dmesg -T | grep -i oom`, `journalctl -k`.

## Si vous ne retenez que dix choses

1. **Une page a un type et un propriétaire.** Anonyme, fichier, shmem, noyau : chacune se compte et se récupère différemment. Sans cette grille, tout chiffre de RAM est ambigu.
2. **Adresse virtuelle ≠ adresse physique.** La MMU traduit via PGD/PUD/PMD/PTE, le TLB met en cache les traductions, la VMA est une règle de mappage, le page fault crée le lien à la demande.
3. **RSS surestime le partage.** PSS le répartit, USS isole le privé, `memory.current` est une autre comptabilité (cgroup, cache et noyau inclus). Ne comparez jamais deux périmètres sans le dire.
4. **`MemAvailable` et la composition priment sur `MemFree`.** Un serveur avec 90 % d'occupation saine et une PSI nulle va bien ; un serveur à 70 % avec beaucoup d'anonyme non swappable et un `full` élevé souffre déjà.
5. **Le page cache est récupérable, sauf s'il est sale ou shmem non swappable.** Une page propre s'évince sans I/O ; une page sale attend le writeback ; le shmem attend le swap ; `mlock` et hugetlb sortent du reclaim.
6. **`memory.max` plafonne, `memory.high` ralentit, `low` protège au mieux, `min` protège durement, `swap.max` borne le swap.** Aucun de ces fichiers ne réserve de la mémoire ; `swap.max=0` rapproche l'OOM.
7. **La hiérarchie et `memory.events` comptent autant que la limite locale.** Un parent saturé, un pod plus restrictif ou un nœud en pression peuvent tuer un cgroup qui n'a jamais atteint son propre plafond. Lisez les compteurs en delta.
8. **La PSI mesure la souffrance, pas l'occupation.** `some` = au moins une tâche retardée, `full` = toutes les tâches non inactives bloquées ; `avg10/60/300` lissent, `total` est un cumul en microsecondes.
9. **Un `OOMKilled` se diagnostique, il ne se corrige pas à l'aveugle.** Confirmez le niveau (`CONSTRAINT_MEMCG` ou `CONSTRAINT_NODE`), lisez la composition (`anon-rss`, `file-rss`, `shmem-rss`), la courbe et le working set, puis corrigez la cause (fuite, volume, limite, nœud) et conservez les preuves.
10. **Le dimensionnement part du working set mesuré, pas d'un pourcentage moyen.** Budget = régime + pic soutenu + cache utile + shmem + noyau + sidecars + marge ; alertes sur ratio working set/limite, PSI, deltas d'événements et dérive ; audit par scénarios et tests négatifs.
