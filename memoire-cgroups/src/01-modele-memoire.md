# Module 1 : Modèle mémoire Linux et comptabilité

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> - Le virtuel décrit un droit ; le RSS décrit ce qui est en RAM ; le PSS répartit le partage ; l'USS isole le privé.
> - `smaps_rollup` distingue `Private_*` et `Shared_*` ; `somme(PSS)` estime la mémoire physique réelle.
> - `MemAvailable` est l'indicateur de marge ; `MemFree` bas est normal avec un cache chaud.
> - L'overcommit déplace le risque vers la faute différée ; `CommitLimit` ne s'applique qu'en mode strict.
> - L'OOM se diagnostique par le niveau (`MEMCG` ou `NODE`), la composition des pages, les compteurs en delta et la pression.

## 3. La construction mentale

![Compteurs RSS, PSS et USS](assets/diagrams/compteurs-rss-pss-uss.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **2.1 Du virtuel au physique : VMA, PTE et allocation paresseuse**
- **2.2 RSS, PSS, USS : trois chiffres, trois questions**
- **2.3 free, MemAvailable et overcommit**
- **2.4 OOM score et méthode de diagnostic**

## 4. Le mécanisme réel

### 2.1 Du virtuel au physique : VMA, PTE et allocation paresseuse

Ce chapitre applique les bases à des cas mesurables. Chaque processus possède un `mm_struct`, un ensemble de VMA et des tables de pages. Le noyau décrit chaque page physique par un `struct page` (ou un folio pour un groupe de pages) : compteur de références, état, appartenance à un cgroup, éventuel mappage. Ces métadonnées ne sont pas gratuites : `struct page` pèse une soixantaine d'octets par page de 4 Kio, soit environ 1,6 % de la RAM physique, ce qui approche le gibioctet sur une machine de 64 Gio. Les tables de pages, les piles noyau, les slab caches et les sockets complètent une mémoire noyau qu'il faut savoir lire.

Le trajet d'un défaut de page mérite d'être connu par étapes. Le matériel lève `#PF`, le noyau prend le verrou d'espace d'adressage (`mmap_lock`), cherche la VMA, vérifie la protection, puis appelle le gestionnaire adapté : allocation anonyme, lecture de fichier via le page cache, gestion d'écriture COW. Ensuite seulement, la PTE est installée et l'instruction relancée. Les coûts se mesurent en `minflt`/`majflt` (compteurs cumulatifs de `/proc/<pid>/stat`) ou dans `/proc/vmstat` (`pgfault`, `pgmajfault`). Un pic au démarrage est normal ; une hausse continue de défauts majeurs en régime signale un working set qui ne tient pas en RAM ou un stockage trop lent.

**Exemple chiffré complet : 1 Gio d'anonyme, du `mmap` au compteur.** Un programme réserve 1 Gio avec `mmap(MAP_PRIVATE|MAP_ANONYMOUS)` : `VmSize` augmente d'un gibioctet, mais `Rss`, `PageTables` et `memory.stat: anon` ne bougent pas. Une première lecture peut mapper la page zéro partagée ; la première écriture dans chaque page alloue 4 Kio et les facture au cgroup. À la fin du parcours, si rien n'a été swappé, le RSS atteint environ 1 Gio, les tables PTE environ 2 Mio, et `anon` du cgroup grimpe d'autant. Si le processus se contente de réserver 10 Gio sans les toucher, `VmSize` est énorme mais la consommation réelle reste minuscule : chercher une fuite dans `VmSize` conduit à une fausse alerte.

Les types de pages se comportent différemment sous pression. L'anonyme privé n'est récupérable que via le swap ; sans swap, il reste ou déclenche un OOM. Le fichier propre s'évince presque gratuitement ; le fichier sale attend le writeback. Le shmem est swappable mais facturé au créateur. Le noyau/slab est partiellement récupérable (`dentry`, `inode`) et partiellement non récupérable. C'est pourquoi un `memory.current` élevé peut cacher une situation saine (beaucoup de cache propre) ou critique (beaucoup d'anonyme non swappable).

**Piège** : regarder `memory.current` sans lire `memory.stat`. Si `file - shmem` propre et `inactive_file` dominent, la marge est bonne ; si `anon` ou `shmem` dominent avec `swap.max=0`, la marge réelle est faible. Autre piège : croire qu'un accès en lecture à une page anonyme neuve alloue toujours une page privée. Ce n'est pas le cas tant qu'on n'écrit pas.

### 2.2 RSS, PSS, USS : trois chiffres, trois questions

Les trois indicateurs répondent à trois questions différentes : « qu'est-ce qui est mappé et résident chez ce processus ? » (RSS), « quelle est sa contribution proportionnelle au partage ? » (PSS), « que libérerait sa mort ? » (USS). `RssAnon`, `RssFile` et `RssShmem` ventilent le RSS ; `VmHWM` donne le pic historique de RSS, `VmSwap` la part sortie en swap, `Locked` la part verrouillée. `smaps_rollup` agrège tout cela sans parcourir le détail ligne par ligne, mais lit malgré tout les PTE et prend le `mmap_lock` : mieux vaut l'interroger à intervalle raisonnable, et réserver `smaps` complet à une enquête ponctuelle.

**Formules à retenir.** Pour une page physique mappée par `n` processus, le RSS la compte une fois dans chacun des `n` processus, le PSS pour `1/n` dans chacun, et l'USS la compte en entier seulement si `n = 1`. Pour un ensemble de processus : `somme(RSS) ≥ somme(PSS) ≈ mémoire physique des pages mappées`. Le PSS dépend du nombre de mappeurs : si 90 des 100 processus qui partagent une bibliothèque meurent, le PSS des dix survivants augmente brutalement sans qu'une seule page ait été allouée. Il faut donc lire la somme des PSS, pas la variation d'un PSS isolé.

**Calcul guidé.** Trois processus A, B et C partagent une bibliothèque de 60 Mio et un segment shmem de 40 Mio mappé par A et B seulement ; chacun a 10 Mio privés. Pour A : RSS = 10 + 60 + 40 = 110 Mio, PSS = 10 + 60/3 + 40/2 = 50 Mio, USS = 10 Mio. Pour C : RSS = 70 Mio, PSS = 30 Mio, USS = 10 Mio. Somme des PSS = 130 Mio, soit exactement 30 Mio privés + 60 Mio de bibliothèque + 40 Mio de shmem, chaque page physique comptée une fois. Somme des RSS = 290 Mio : le même contenu apparaît plusieurs fois. Somme des USS = 30 Mio : uniquement ce qui disparaîtrait si les trois processus mouraient ensemble.

Une recette de diagnostic évite les erreurs classiques : (1) `free -h` et `/proc/meminfo` pour la marge réelle du nœud ; (2) `ps -eo pid,rss,comm --sort=-rss | head` pour repérer les gros RSS ; (3) `smaps_rollup` pour séparer privé et partagé ; (4) comparer `somme(PSS)` et `somme(RSS)` : un écart énorme signale du partage, pas une fuite ; (5) descendre au cgroup avec `memory.stat` pour voir si `file`/`shmem` ou `anon` domine ; (6) lire `memory.events` et `memory.pressure` pour savoir si le noyau a réellement souffert.

**Piège** : voir le RSS monter sur un fichier mappé ou une bibliothèque et conclure à une fuite. Vérifiez `Private_*` (ce qui disparaîtrait) et `Shared_*` (ce qui survit grâce aux autres). **Piège inverse** : tuer le processus au plus gros RSS alors qu'il ne fait que mapper des pages partagées ; le cgroup ou l'USS aurait montré une tout autre réalité.

### 2.3 free, MemAvailable et overcommit

`free` résume `/proc/meminfo` en une ligne lisible. `total` correspond à `MemTotal`, `free` à `MemFree`, `buff/cache` mélange `Buffers`, `Cached`, `Shmem` et une partie du slab récupérable, et `available` reprend l'estimation `MemAvailable`. Cette dernière n'est pas `MemFree + Cached` : le noyau la calcule en pondérant le page cache actif et inactif, le slab récupérable et les réserves de watermarks. Sur une machine de 16 Gio, voir 1 Gio de `free` et 10 Gio d'`available` est parfaitement sain : le cache occupe ce qui serait sinon perdu.

**Exemple de lecture.** Sur un hôte de 64 Gio : `MemFree` 1 Gio, `MemAvailable` 44 Gio, `Cached` 40 Gio dont `Shmem` 2 Gio, `SReclaimable` 3 Gio, `Slab` 4 Gio. Le faible `MemFree` n'est pas une alerte ; `MemAvailable` montre une réelle marge. En revanche, si `MemAvailable` tombe bas, si `Shmem` ou `SUnreclaim` grimpent, ou si `Dirty`/`Writeback` restent hauts, la contrainte est réelle. Un service à 90 % d'occupation saine (cache chaud) et un service à 70 % déjà en difficulté (anonyme non swappable + shmem + slab non récupérable) ne se diagnostiquent pas de la même façon.

L'**overcommit** décrit la politique d'acceptation des réservations virtuelles au-delà de la RAM. `vm.overcommit_memory=0` (heuristique, défaut) accepte les demandes plausibles et refuse les extravagantes. À `1` (« toujours »), presque tout est accepté et l'échec survient au page fault, sous forme d'OOM ou d'`ENOMEM`. À `2` (strict), l'engagement total est plafonné par `CommitLimit` (calculé depuis la RAM, le swap et `overcommit_ratio`/`overcommit_kbytes`) : une réservation qui dépasse échoue immédiatement à l'appel, même si la RAM est libre. `Committed_AS` suit cet engagement virtuel ; le comparer à `CommitLimit` n'a de sens qu'en mode strict.

**Exemple chiffré.** Machine de 8 Gio, swap 4 Gio, `CommitLimit` à 8 Gio. Un service réserve 6 Gio mais n'en touche que 1 Gio : les modes 0 et 1 acceptent, et la consommation réelle reste 1 Gio. Une seconde réservation de 4 Gio est refusée en mode 2 (`Committed_AS` atteindrait 10 Gio), alors qu'elle passerait en mode heuristique. Le risque de l'overcommit n'est donc pas le refus immédiat, mais la **faute différée** : le programme croit avoir réservé, puis meurt au moment où il touche la mémoire.

**Piège** : interpréter un `ENOMEM` à l'appel comme un manque de RAM libre alors que `MemAvailable` est confortable. Vérifiez d'abord `vm.overcommit_memory`, `CommitLimit`, puis la limite du cgroup. **Piège** : alerter sur `used` ou `MemFree` sans regarder `available`, `Shmem`, `SUnreclaim` et la pression.

### 2.4 OOM score et méthode de diagnostic

Quand le noyau doit sacrifier un processus, il calcule un **`oom_score`** via `oom_badness()` : pages résidentes, swap, tables de pages, normalisés par la taille du domaine, puis facteur dérivé de `oom_score_adj` (de -1000 à +1000). Un ajustement de -1000 rend la tâche inéligible à l'**OOM global** ; il ne la protège ni d'un OOM de cgroup, ni d'un `cgroup.kill`, ni d'un `SIGKILL`. Un ajustement positif la rend prioritaire à l'abattage. Le noyau distingue l'OOM global (`CONSTRAINT_NODE` dans `dmesg`) de l'OOM de cgroup (`CONSTRAINT_MEMCG`) ; cette distinction est la première chose à vérifier dans un incident.

L'outillage courant se résume à quelques gestes : `cat /proc/<pid>/oom_score`, `choom -p <pid> -n <adj>`, `cat /proc/vmstat | grep -E 'pgfault|pgmajfault|pgscan|pgsteal|allocstall|oom_kill'`, `cat /sys/fs/cgroup/<chemin>/memory.stat`, `memory.events` et `memory.pressure`. Tous les compteurs de `vmstat`, de `memory.events` et de `memory.stat` sont **cumulatifs** : lisez-les en delta sur une fenêtre, jamais comme une valeur instantanée.

**Scénario guidé.** Un conteneur avec `memory.max=512M`, `memory.swap.max=0` a 300 Mio d'anonyme et lit un fichier de 1 Gio en boucle. `memory.current` reste collé autour de 512 Mio, mais `anon` tourne autour de 300 Mio et `file` autour de 212 Mio : le reclaim évince du cache propre en continu, `pgscan` et `pgsteal` augmentent, `memory.events max` s'incrémente parfois, mais `oom` reste à zéro. Le service survit, avec un débit éventuellement plafonné. Si l'anonyme monte à 500 Mio, il ne reste presque plus de cache à évincer : `max` s'incrémente, `pgsteal` stagne, puis `oom`/`oom_kill` apparaissent. La même limite de 512 Mio produit donc deux issues opposées selon la composition des pages, pas selon leur seul total.

**Piège** : comparer `Committed_AS` à `CommitLimit` en mode heuristique, ou croire qu'un `oom_score_adj=-1000` met un service à l'abri d'un OOM de cgroup. **Piège** : regarder uniquement le processus ou le chiffre global sans lire la composition `anon`/`file`/`shmem`/`kernel` et la pression. La méthode complète consiste à relier `free`/`meminfo`, `smaps_rollup`, `memory.stat`, `memory.events` et `memory.pressure` dans cet ordre, en vérifiant toujours le périmètre.

## 5. L'application

**Objectifs du chapitre**

- Décrire le chemin d'une adresse virtuelle vers la mémoire physique et les objets noyau associés (VMA, PTE, page, page cache, shmem).
- Distinguer les types de pages et comprendre leur comptage : anon, file, shmem, slab, noyau, non récupérable.
- Interpréter RSS, PSS, USS, `smaps_rollup`, `/proc/meminfo`, `/proc/vmstat` et les compteurs de mémoire d'un cgroup.
- Comprendre overcommit, OOM score, commit limit et pourquoi `free` peut être trompeur.
- Réaliser le TP 1 : attribuer la mémoire d'un processus et suivre ses défauts de page.

**Mise en pratique guidée**

- **1.4 TP 1 : Mesurer et attribuer la mémoire d'un processus** — observer l'évolution de la mémoire d'un programme, distinguer les types de pages, et comparer RSS, PSS, USS et la vue cgroup.
  - Étapes : Programme complet prêt à copier

## 6. La vérification

1. Pourquoi la somme des RSS de plusieurs processus peut-elle dépasser la mémoire réellement utilisée ? Quel indicateur corrige ce biais ?
2. Où est comptée une page tmpfs mappée par un processus qui ne l'a pas créée ?
3. Pourquoi `free` affiche-t-il peu de mémoire libre alors que `MemAvailable` est élevé ?
4. Que change `vm.overcommit_memory=1` et quel risque introduit-il ?
5. Pourquoi `oom_score_adj=-1000` n'est-il pas une protection absolue ?

<details>
<summary>Réponses</summary>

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

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Décrire le chemin d'une adresse virtuelle vers la mémoire physique et les objets noyau associés (VMA, PTE, page, page cache, shmem).
> - Distinguer les types de pages et comprendre leur comptage : anon, file, shmem, slab, noyau, non récupérable.
> - Interpréter RSS, PSS, USS, `smaps_rollup`, `/proc/meminfo`, `/proc/vmstat` et les compteurs de mémoire d'un cgroup.
> - Comprendre overcommit, OOM score, commit limit et pourquoi `free` peut être trompeur.
> - Réaliser le TP 1 : attribuer la mémoire d'un processus et suivre ses défauts de page.

**Durée** : 4 h · **Prérequis** : Linux en production · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module suppose connus les termes suivants, tous définis avec analogies et exemples dans le chapitre 0 (renvois indiqués) :

- **Page** : bloc de 4 Kio en mémoire physique, unité de traduction, d'allocation et de reclaim (P.3) ; **page frame** désigne l'emplacement physique, **folio** un groupe de pages géré comme une unité.
- **VMA** (*Virtual Memory Area*) : plage contiguë d'adresses virtuelles avec des protections et une origine communes ; une VMA est une règle de mappage, pas de la RAM (P.3).
- **Table de pages** : arbre PGD → PUD → PMD → PTE qui associe une adresse virtuelle à une page physique ; le TLB en est le cache matériel (P.4).
- **Page fault** : exception matérielle qui déclenche l'installation d'une page ou d'une PTE ; **mineur** si la page est déjà en RAM, **majeur** s'il faut une I/O, **COW** si une page partagée doit être copiée à l'écriture (P.5).
- **Anonyme / fichier / shmem / noyau (slab)** : les quatre familles de pages ; elles diffèrent par leur origine, leur récupérabilité et leur propriétaire cgroup (P.6).
- **Page cache** : pages de fichiers (et de shmem) gardées en RAM pour éviter les I/O ; une page propre s'évince sans écriture, une page **sale** doit passer par le **writeback** (P.6).
- **RSS / PSS / USS** : pages résidentes mappées (partage compris), contribution proportionnelle au partage, pages strictement privées (P.9).
- **Cgroup v2** : groupe de processus hiérarchique avec des contrôleurs ; le contrôleur mémoire facture les pages et applique `memory.max`/`high`/`low`/`min` (P.10).
- **Overcommit / commit** : politique d'acceptation des réservations virtuelles au-delà de la RAM ; le **commit** est la quantité de mémoire promise, pas la RAM résidente (P.8).
- **OOM score** : score calculé par le noyau pour classer les victimes potentielles d'un OOM ; modulé par `oom_score_adj` de -1000 à +1000.

Si l'un de ces termes reste flou, relisez la section correspondante du chapitre 0 avant de continuer : le module 1 s'appuie sur eux à chaque paragraphe.

La mémoire virtuelle est une **indirection** : un processus manipule des adresses virtuelles, et le processeur les traduit en adresses physiques via les tables de pages. Cette indirection permet à chaque processus de croire qu'il dispose d'un espace contigu, tout en partageant la RAM physique avec les autres et en protégeant les zones auxquelles il n'a pas droit. Une adresse virtuelle n'est pas une page physique : tant qu'elle n'est pas touchée, elle peut ne correspondre à rien. Le **page fault** est le mécanisme qui crée ce lien à la demande, en chargeant une page depuis un fichier, en allouant une page anonyme ou en copiant une page après un `fork` (**copy-on-write**).

Les chiffres que l'on lit dans `ps`, `top` ou `smaps` répondent à des questions différentes. Le **RSS** compte les pages résidentes mappées par le processus, y compris les pages partagées : additionner les RSS de dix processus qui partagent le même fichier compte donc dix fois les mêmes pages. Le **PSS** divise chaque page partagée par le nombre de mappeurs, et l'**USS** ne garde que les pages privées, celles qui disparaîtraient si le processus mourait. Un `free` avec peu de mémoire « libre » mais beaucoup de `buff/cache` n'est pas forcément un problème : le page cache est récupérable.

Le **cgroup** ajoute une autre comptabilité : il facture les pages au groupe qui les a allouées ou chargées, pas nécessairement à celui qui les mappe. Comprendre ces périmètres évite les diagnostics faux : une page shmem peut être visible dans le RSS de plusieurs processus mais ne compter que dans la limite d'un seul cgroup. Le module construit ce modèle mental avant d'aborder les limites et l'OOM.

**Le modèle mental à garder sous les yeux.** Toute la suite du cours découle de cette chaîne, qu'il faut savoir parcourir dans les deux sens :

```text
processus (mm_struct)
  └── VMA : plage virtuelle + protections + origine (anon, fichier, shmem)
        └── table de pages : PGD → PUD → PMD → PTE → page physique de 4 Kio
              └── page physique (folio) : type + état (propre/sale) + propriétaire cgroup
                    └── compteurs : RSS/PSS/USS (vue processus),
                                    memory.current/stat (vue cgroup),
                                    Cached/Dirty/Slab (vue nœud)
```

Quand vous lisez un chiffre mémoire, posez-vous toujours les trois mêmes questions, dans cet ordre : **(1) de quel type de page parle-t-on ?** (anonyme, fichier, shmem, noyau) ; **(2) dans quel périmètre est-il compté ?** (processus, cgroup, nœud) ; **(3) que dit la politique de reclaim ?** (récupérable sans I/O, swappable, verrouillé, non récupérable). Un diagnostic correct répond aux trois ; un diagnostic faux saute directement au nom d'un processus ou à un pourcentage global.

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

**Exemple chiffré complet : suivre 1 Gio d'anonyme de `mmap` jusqu'aux compteurs.** Un programme réserve 1 Gio avec `mmap(NULL, 1 GiB, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0)`, puis écrit un octet toutes les 4 Kio sur toute la plage. Voici ce que l'on observe à chaque étape :

| Étape | Ce qui se passe dans le noyau | `VmSize` | `Rss` | `PageTables` | `memory.stat` du cgroup |
|---|---|---|---|---|---|
| Après `mmap` | Une VMA anonyme de 1 Gio est créée ; aucune page physique | +1 Gio | inchangé | inchangé | inchangé |
| Premier accès en lecture | Défaut : pour un anonyme non écrit, le noyau peut mapper la **page zéro partagée** en lecture seule ; aucune allocation privée | +1 Gio | +4 Kio | +quelques tables | `anon` ≈ 0 |
| Premier accès en écriture | Défaut d'allocation : nouvelle page de 4 Kio, mise à zéro, PTE installée, page facturée au cgroup | +1 Gio | +4 Kio privés | +pages de tables | `anon` +4 Kio |
| 1 Gio entièrement écrit | 262 144 pages de 4 Kio résidentes (sans THP) | +1 Gio | ≈ 1 Gio | ≈ 2 Mio de tables PTE + niveaux supérieurs | `anon` ≈ 1 Gio |

**Pourquoi c'est important.** Ce tableau explique trois confusions fréquentes. D'abord, `VmSize` augmente dès le `mmap`, avant toute RAM : il ne mesure pas la consommation. Ensuite, un accès en lecture à un anonyme neuf n'alloue pas forcément une page privée, car la page zéro partagée suffit ; c'est l'écriture qui déclenche l'allocation. Enfin, les tables de pages consomment de la mémoire noyau **proportionnelle au nombre de pages touchées et à la dispersion des mappings**, même si elles restent modestes pour un grand mapping linéaire (environ 0,2 % ici). En cgroup, ces tables sont comptées dans `pagetables`, inclus dans `kernel`.

**Erreur fréquente et lien avec le diagnostic réel.** Un programme qui écrit 1 Gio voit son `Rss` augmenter de 1 Gio, mais le `memory.current` du cgroup peut augmenter d'un peu plus (tables, piles) ou d'un peu moins si une partie a été swappée. À l'inverse, un processus qui a réservé 10 Gio sans les toucher affiche un `VmSize` énorme et un `Rss` minuscule : chercher une fuite dans `VmSize` mène à une fausse alerte. En production, si `memory.current` monte sans que `anon` monte, regardez `file`, `shmem`, `kernel` et `pagetables` avant d'accuser le tas applicatif.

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

**Lecture pas à pas de ces commandes.**

- `cat /proc/<pid>/status | grep ...` : lit une synthèse produite par le noyau pour ce processus. `VmPeak` est le maximum historique de `VmSize` (espace virtuel), `VmSize` la taille virtuelle actuelle ; `VmRSS` le total résident ; `RssAnon`, `RssFile`, `RssShmem` la ventilation du RSS par type de page ; `VmHWM` le pic historique de RSS ; `VmSwap` ce qui est actuellement sorti en swap. Piège : `VmSize` peut être énorme sans consommation de RAM, et `VmRSS` inclut les pages partagées (fichiers et shmem).
- `grep ... /proc/<pid>/smaps_rollup` : agrège les compteurs de tous les mappings. `Rss` est le total résident du processus ; `Pss` la somme des contributions proportionnelles ; `Private_Clean`/`Private_Dirty` les pages privées (leur somme est l'USS) ; `Shared_Clean`/`Shared_Dirty` les pages partagées ; `Swap` les pages en swap ; `Locked` celles verrouillées par `mlock` ; `AnonHuge` la portion en THP. Piège : les champs exacts varient avec la version du noyau et `smaps_rollup` prend le verrou d'espace d'adressage, donc évitez les relevés trop fréquents sur un processus à millions de pages.
- `pmap -x <pid> | tail -5` : affiche le détail par VMA puis une ligne de total (`Kbytes`, `RSS`, `Dirty`, `Swap`). Utile pour repérer **quelle** VMA (binaire, bibliothèque, anonyme, shmem) porte le RSS ; `tail -5` ne garde que les totaux, retirez-le pour voir les mappings. Piège : `pmap` peut lire `smaps`, donc même coût que `smaps`.
- `ps -eo pid,rss,vsz,pmem,comm --sort=-rss | head` : classe les processus par RSS décroissant. `rss` est en Kio, `vsz` en Kio, `pmem` un pourcentage de RAM qui utilise le RSS (donc surestimé pour les processus partageant des pages). Piège : les 10 premiers ne sont pas forcément les 10 plus gros consommateurs uniques ; vérifiez avec PSS/USS.
- `smem -tk ...` : tente d'estimer PSS/USS par processus (option `-t` pour les totaux, `-k` pour les unités). Si `smem` n'est pas installé, la commande échoue silencieusement grâce à `|| true` ; utilisez `smaps_rollup` en repli. Piège : les totaux de `smem` restent des estimations et dépendent de la lecture de `smaps`.

`smaps_rollup` est le plus utile : il agrège RSS, PSS, USS (Private_Clean + Private_Dirty), Shared_Clean/Dirty, Swap, Locked, AnonHugePages, HugetlbPages. Pour un conteneur, lisez aussi `memory.current` et `memory.stat` (Module 4-5) : c'est la comptabilité qui s'applique à la limite, plus fiable que la somme des RSS.

**Attention aux doubles comptages** : un même page cache partagé par 10 processus apparaît 10 fois dans la somme des RSS, une fois (divisée) dans PSS, et le `memory.current` du cgroup qui l'a chargée (ou de chaque cgroup mappeur, selon le contexte) peut le compter. Ne comparez pas des RSS de processus avec `memory.current` d'un cgroup sans comprendre le périmètre.

**Formules à connaître par cœur.** Pour un processus donné, avec une page physique `p` mappée par `n_p` processus :

- `RSS = somme des pages résidentes mappées` (une page partagée compte 1 dans chacun des `n_p` processus).
- `PSS = somme sur les pages de (taille de la page / n_p)` ; une page privée a `n_p = 1` et compte en entier, une page partagée par 4 processus compte pour un quart.
- `USS = somme des pages dont ce processus est le seul mappeur` (en pratique `Private_Clean + Private_Dirty` dans `smaps_rollup`).
- Pour l'ensemble des processus : `somme(RSS) ≥ somme(PSS) ≈ mémoire physique des pages mappées ≤ somme(USS) + pages partagées comptées une fois`.

**Calcul guidé avec deux segments partagés.** Trois processus A, B et C mappent la même bibliothèque de 60 Mio (partagée par les trois) et un même segment shmem de 40 Mio (partagé par A et B seulement). Chacun a 10 Mio d'anonyme privé. Pour A : `RSS = 10 + 60 + 40 = 110 Mio` ; `PSS = 10 + 60/3 + 40/2 = 10 + 20 + 20 = 50 Mio` ; `USS = 10 Mio`. Pour C (qui ne mappe pas le shmem) : `RSS = 10 + 60 = 70 Mio` ; `PSS = 10 + 20 = 30 Mio` ; `USS = 10 Mio`. Vérification : `somme(PSS) = 50 + 50 + 30 = 130 Mio`, ce qui correspond exactement aux `3 × 10` Mio privés + 60 Mio de bibliothèque + 40 Mio de shmem, chaque page physique étant comptée une fois. `somme(RSS) = 110 + 110 + 70 = 290 Mio` : la même mémoire physique apparaît plusieurs fois. `somme(USS) = 30 Mio` ne représente que ce qui disparaîtrait si les trois processus mouraient simultanément.

**Deuxième piège : PSS dépend du nombre de mappeurs.** Une page de bibliothèque partagée par 100 processus ne compte que pour 1/100 dans le PSS de chacun. Si vous tuez 90 de ces processus, le PSS des 10 survivants augmente brutalement sans qu'une seule page ait été allouée. Ne lisez donc pas une variation de PSS comme une variation de consommation : lisez la somme des PSS, plus stable, et la composition `Pss_Anon`/`Pss_File`/`Pss_Shmem` lorsqu'elle est disponible.

**Recette de diagnostic « qui consomme vraiment ? ».** Procédez dans cet ordre :

1. `free -h` et `cat /proc/meminfo` pour voir si le nœud manque réellement de marge (`MemAvailable`) ou si seul `MemFree` est bas.
2. `ps -eo pid,rss,comm --sort=-rss | head` pour repérer les gros RSS, puis `smaps_rollup` sur les candidats pour distinguer privé (`Private_*` = USS) et partagé (`Shared_*`).
3. Si le doute persiste entre plusieurs processus partageant des pages, comparez `somme(PSS)` et `RSS` : un écart énorme signale du partage, pas une fuite.
4. Descendez au niveau cgroup (`memory.current`, `memory.stat`) : si `file` ou `shmem` domine, la cause n'est pas le tas anonyme ; si `anon` domine et que la limite est proche, cherchez le processus et le type d'allocation dans son `smaps`.
5. Regardez enfin `memory.events` et `memory.pressure` : le noyau a-t-il réellement souffert, ou le chiffre est-il simplement proche d'un seuil sans conséquence ?

Cette recette évite les trois erreurs les plus courantes : accuser un processus à fort RSS alors qu'il ne fait que mapper une bibliothèque partagée, confondre un cache chaud avec une fuite, et comparer des chiffres qui ne parlent pas du même périmètre.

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

**Lecture pas à pas de la vue système.**

- `free -h` : lit `/proc/meminfo` et présente `total`, `used`, `free`, `shared`, `buff/cache`, `available`. `used` est une convention de l'outil (elle retire le cache récupérable mais inclut une partie du reste) ; `available` est l'estimation noyau de ce qu'une nouvelle charge peut consommer sans swapper. Piège : `shared` n'est pas tout le partage entre processus, c'est essentiellement `Shmem`/tmpfs ; `buff/cache` mélange du récupérable et du non immédiatement récupérable (`Shmem`, pages sales).
- `cat /proc/meminfo` : source brute, en Kio, sans arrondi. `MemAvailable` est calculé par le noyau (`si_mem_available()`) en pondérant le page cache actif/inactif, `SReclaimable` et les réserves de watermarks : ce n'est pas une simple soustraction `MemFree + Cached`. Piège : `Cached` contient généralement `Shmem` ; ne lisez pas `Cached` comme « cache fichier pur ».
- `grep ... /proc/meminfo` : sélectionne les champs utiles. `MemTotal` est la RAM visible du noyau ; `MemFree` la mémoire totalement libre ; `Buffers` le cache de métadonnées de blocs ; `Slab` se décompose en `SReclaimable` (dentries/inodes libérables) et `SUnreclaim` (non libérable) ; `PageTables` et `KernelStack` comptent la mémoire noyau liée aux processus ; `Dirty`/`Writeback` les pages en attente d'écriture ; `Committed_AS`/`CommitLimit` l'engagement virtuel.
- `cat /proc/vmstat | grep ...` : relevé de compteurs **cumulatifs depuis le boot**, en pages ou en événements selon le champ. `pgfault`/`pgmajfault` comptent défauts mineurs/majeurs ; `pgscan`/`pgsteal` les pages examinées/récupérées par le reclaim ; `pgmigrate` les pages migrées par compaction ; `compact_*` les tentatives de compaction ; `thp_*` les allocations/replis de transparent huge pages ; `oom_kill` le nombre de tués par OOM ; `allocstall` les reclaims directs dans le contexte d'une allocation. Piège : une valeur élevée ne dit rien sans delta sur une fenêtre et sans comparaison au trafic.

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

**Lecture pas à pas du relevé.**

1. Comparez `MemTotal` (64 Gio) à `MemFree` (1 Gio) : le faible `MemFree` n'est pas une alerte en soi, il signifie que le noyau utilise la RAM libre pour le cache.
2. Regardez `MemAvailable` (~44 Gio) : c'est la marge réelle pour une nouvelle charge sans swapper. C'est le premier chiffre à regarder.
3. Décomposez le reste : `Cached` (~40 Gio) contient `Shmem` (2 Gio) ; `SReclaimable` (3 Gio) est récupérable ; `Slab` (4 Gio) inclut aussi `SUnreclaim` (~1 Gio) qui ne l'est pas. La partie saine récupérable est donc large, mais `Shmem` n'est pas gratuite (elle ne se libère que via swap).
4. Vérifiez `Committed_AS` vs `CommitLimit` : l'engagement virtuel dépasse le plafond ici parce que le mode heuristique (`overcommit_memory=0`) est actif ; `CommitLimit` ne s'applique qu'en mode strict. Ne tirez pas d'alerte d'une comparaison qui ne correspond pas à la politique active.
5. Avec `free -h`, cherchez la ligne `available`, pas `free` : `used` élevé + `buff/cache` élevé + `available` confortable = serveur sain. `available` bas + `Shmem`/`SUnreclaim`/`Dirty` élevés = vraie contrainte.

Un `free -h` affichera `used` élevé et `free` faible alors que `MemAvailable` est confortable. À l'inverse, un `MemAvailable` bas avec `MemFree` bas et peu de cache récupérable, ou un `Dirty`/`Writeback` élevé, signale une vraie contrainte. Le piège classique est d'alerter sur `used` ou sur « pourcentage de RAM consommée » sans distinguer `Shmem` et `Slab` non récupérable : un service peut afficher 90 % d'occupation saine (cache chaud) ou 70 % déjà en difficulté (anon non swappable + shmem + slab non récupérable).

**Ce que « commit » signifie vraiment.** Avec `overcommit_memory=2`, la réservation est comptabilisée dans `vm_committed_as` dès `mmap()`/`brk()` et contrôlée par `__vm_enough_memory()` : si `Committed_AS + demande > CommitLimit`, l'appel échoue immédiatement avec `ENOMEM`, même si la RAM est libre. C'est reproductible pour les allocations futures, mais cela casse les JVM, bases de données et allocateurs qui réservent de vastes zones virtuelles avant de n'en toucher qu'une fraction. Le mode heuristique (0) accepte les demandes qui ne dépassent pas une fraction raisonnable de la RAM et du swap, mais laisse passer un pic ; le mode 1 accepte presque tout et déplace l'échec au défaut de page, où l'OOM killer devient le seul recours. Le vrai risque de l'overcommit n'est donc pas le refus à l'allocation, mais la **faute différée** : le processus croit avoir réservé 10 Gio, puis meurt au 7e Gio touché.

**Les trois politiques d'overcommit, en pratique.** Le mode d'overcommit ne change pas la quantité de RAM physique ; il change le **moment** où une demande trop grosse est refusée ou fait échouer le processus.

| `vm.overcommit_memory` | Comportement à l'appel (`mmap`/`brk`) | Moment de l'échec | Observables utiles | Usage typique |
|---|---|---|---|---|
| `0` (heuristique) | Accepte si la demande reste plausible au regard de la RAM, du swap et de l'historique ; refuse les demandes manifestement énormes | Parfois à l'appel, sinon au page fault (OOM possible) | `Committed_AS` peut dépasser `CommitLimit`, ce qui est normal | Défaut de la plupart des serveurs |
| `1` (toujours) | Accepte presque tout | Au page fault, quand la RAM manque réellement : OOM killer ou `ENOMEM` | `Committed_AS` devient peu significatif ; `dmesg` montre les OOM | Workloads qui réservent de vastes espaces virtuels (JVM, bases de données, allocateurs) |
| `2` (strict) | Refuse dès que `Committed_AS + demande > CommitLimit` | À l'appel, immédiatement (`ENOMEM`), même si la RAM est libre | `Committed_AS` proche de `CommitLimit` ; `overcommit_ratio`/`overcommit_kbytes` définissent le plafond | Souhait d'un échec prévisible et d'éviter l'OOM différé ; à réserver aux charges maîtrisées |

**Exemple chiffré : le même service dans les trois modes.** Machine de 8 Gio, sans swap initialement, puis avec 4 Gio de swap. Un service réserve 6 Gio avec `mmap` mais n'en touche que 1 Gio.

- Mode `0` : la réservation passe (6 Gio reste plausible sur 8 Gio + swap), et le service ne consomme que 1 Gio de RAM. Si plus tard il touche les 6 Gio, le noyau devra récupérer du cache puis, sans swap, déclencher un OOM.
- Mode `1` : la réservation passe aussi ; sans swap, le toucher de 6 Gio sur 8 Gio fonctionne tant que le reste du système tient, puis l'OOM intervient si la somme des touches dépasse la RAM. Le mode `1` déplace tout le risque au fault.
- Mode `2` : avec `CommitLimit` calculé à partir de la RAM et du swap (par exemple 50 % de 8 Gio + 4 Gio de swap = 8 Gio), une réservation de 6 Gio passe encore ; une deuxième réservation de 4 Gio est refusée immédiatement (`Committed_AS` deviendrait 10 Gio > 8 Gio), même si seulement 1 Gio est réellement utilisé. C'est prévisible, mais cela peut casser un service qui réserve beaucoup pour ne toucher qu'une fraction.

**Lien avec le diagnostic réel.** Trois réflexes : (1) ne comparez `Committed_AS` à `CommitLimit` que si `overcommit_memory=2`, sinon la comparaison n'a pas de sens ; (2) si un service meurt au moment où il commence à écrire dans une grande zone réservée, pensez « faute différée » et non « fuite soudaine » : regardez `VmSize` (réservé) contre `Rss` (touché) et la courbe de `anon` ; (3) si vous voyez un `ENOMEM` à l'appel alors que `MemAvailable` est confortable, vérifiez d'abord `overcommit_memory` et la limite éventuelle du cgroup, pas la RAM libre.

**Lire le score OOM.** `oom_score` est recalculé au moment de la décision par `oom_badness()` : le noyau additionne les pages résidentes (RSS, tables de pages, swap éventuellement), applique une échelle selon la mémoire totale du nœud, puis multiplie par un facteur dérivé de `oom_score_adj` (de -1000 à +1000). Un ajustement de -1000 rend la tâche inéligible à l'OOM global ; un ajustement positif la rend prioritaire pour le sacrifice. Les processus root ou privilégiés reçoivent historiquement une petite réduction automatique, mais elle ne remplace pas une politique explicite. En cgroup, `memory.events` et `dmesg` montrent la victime et la contrainte (`CONSTRAINT_MEMCG` ou `CONSTRAINT_NODE`), ce qui permet de distinguer un OOM local d'un OOM global. `oom_score_adj` n'est pas un verrou : un OOM de cgroup, un `SIGKILL` manuel, un `cgroup.kill` ou un OOM du parent peuvent tuer le processus protégé s'il se trouve dans le mauvais groupe.

**OOM score** : chaque processus a un `oom_score` (0-1000) calculé par le noyau à partir de la mémoire utilisée, de l'âge, du `oom_score_adj` (-1000 à 1000) et d'autres facteurs. Le noyau choisit en priorité les processus au score élevé dans le cgroup ou le nœud qui subit l'OOM. `oom_score_adj=-1000` protège un processus de l'OOM global (pas des OOM de cgroup où la hiérarchie et `memory.oom.group` s'appliquent, et pas d'un `SIGKILL` explicite) ; à réserver à des processus réellement critiques, car un service protégé qui consomme trop peut faire tuer les autres. `choom -p <pid> -n <adj>`, `/proc/<pid>/oom_score`.

## 1.4 TP 1 : Mesurer et attribuer la mémoire d'un processus

**Objectif** : observer l'évolution de la mémoire d'un programme, distinguer les types de pages, et comparer RSS, PSS, USS et la vue cgroup.

**Étape 1**. Compilez un petit programme qui alloue :

- un tableau anonyme privé de 128 Mo touché page par page ;
- un fichier de 64 Mo écrit puis mappé en `MAP_SHARED` ;
- un segment `shm_open` de 32 Mo touché puis mappé par deux processus (père et fils) ;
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

**But de chaque étape et résultat à comprendre.**

- **Étape 1** : construire volontairement trois types de pages dans un même processus (anonyme privée, fichier partagé, shmem partagé) pour voir qu'ils n'ont ni la même origine ni la même comptabilité. Vous devez pouvoir pointer dans `smaps` la VMA correspondant à chaque allocation.
- **Étape 2** : observer la **composition** du RSS, pas seulement son total. Dans `status`, `RssAnon` doit refléter le tableau anonyme, `RssShmem` le segment `shm_open`, et `RssFile` tout ou partie du fichier mappé ; dans `smaps_rollup`, `Private_Dirty` porte l'anonyme privé, `Shared_Dirty` le shmem partagé, `Shared_Clean` le fichier propre. Si un chiffre ne correspond pas, vérifiez si la page a été touchée (le toucher crée la résidence) et si elle a été écrite (page sale) ou seulement lue.
- **Étape 3** : vérifier expérimentalement la règle de partage. Le segment shmem de 32 Mio apparaît dans le RSS du père **et** du fils (donc deux fois dans la somme des RSS), mais la somme des PSS ne compte les 32 Mio qu'une fois. L'USS du fils doit rester proche de ses seules pages privées (code, pile, tas), pas du segment partagé. C'est la démonstration que RSS n'est pas additif.
- **Étape 4** : relier le **toucher** aux **page faults**. Avant le toucher, la VMA existe (`VmSize`) mais `RSS` est bas ; après, le nombre de défauts mineurs augmente d'environ une page par 4 Kio touchés (sans THP ni fault-around). Avec `MADV_DONTNEED` sur l'anonyme privé, les pages sont libérées et le prochain accès réinstalle une page zéro : le compteur de défauts augmente à nouveau. Vous devez comprendre la différence entre « mapping établi » et « page résidente ».
- **Étape 5** : vérifier l'effet de la granularité. Avec `MADV_HUGEPAGE` et si THP est activé/éligible, `AnonHugePages` doit devenir non nul et les défauts diminuer d'un facteur proche de 512 (une THP de 2 Mio couvre 512 pages de 4 Kio). Si rien ne change, vérifiez le mode global de THP et l'alignement de la VMA (module 3) ; ne concluez pas que « THP ne marche pas » sans lire les compteurs.

**Grille de résultats à remplir pendant le TP.** Notez vos valeurs dans un tableau comme celui-ci (les ordres de grandeur dépendent de votre machine, ce qui compte est la cohérence entre les colonnes) :

| Allocation | Type de page | `RssAnon` | `RssFile` | `RssShmem` | `Private_Dirty` | `Shared_Dirty` | `Shared_Clean` | Compté dans quel cgroup ? | Récupérable sous pression ? |
|---|---|---|---|---|---|---|---|---|---|
| 128 Mio `MAP_ANONYMOUS\|MAP_PRIVATE` touchés | anonyme privée | ≈ 128 Mio | 0 | 0 | ≈ 128 Mio | 0 | 0 | créateur/écrivain | oui si swap, sinon non |
| 64 Mio fichier `MAP_SHARED` écrits | fichier | 0 | ≈ 64 Mio | 0 | 0 | ≈ 64 Mio (sale) | 0 puis ≈ 64 Mio après writeback | cgroup qui a chargé la page | oui après writeback |
| 32 Mio `shm_open` touchés | shmem | 0 | 0 | ≈ 32 Mio (dans `RssShmem`) | 0 | ≈ 32 Mio partagé | 0 | cgroup créateur | oui via swap si autorisé |
| 128 Mio anonymes hérités après `fork` sans écriture | anonyme partagée en COW | ≈ 128 Mio (hérité) | 0 | 0 | 0 | 0 | ≈ 128 Mio (COW propre, compté une fois) | cgroup du père/créateur | oui si swap |

**Comment interpréter les écarts.** Si `Private_Dirty` est très inférieur à 128 Mio, c'est probablement que le compilateur a optimisé une écriture ou que le `memset`/toucher n'a pas couvert toutes les pages ; vérifiez la boucle `for (i = 0; i < n; i += 4096) c[i] = 1;`. Si `Shared_Clean` du fichier reste bas après le writeback, le fichier a peut-être été tronqué ou les pages ont déjà été évincées sous pression. Si le `Rss` du fils contient les 128 Mio anonymes, c'est normal : il a hérité du mapping en COW ; mais son `USS` ne doit pas les inclure tant qu'il n'a pas écrit dedans (ils restent partagés avec le père). Après une écriture du fils dans une page, cette page devient `Private_Dirty` chez lui ; le père garde sa propre copie de la page originale, et leurs compteurs divergent à partir de là. Le classement exact entre `Shared_Clean` et d'autres champs de `smaps` pour les pages COW peut varier selon la version du noyau : fiez-vous surtout à `Private_Dirty` (0 avant écriture) et à `Pss`, qui divise la page entre les deux mappeurs. Si le segment shmem apparaît dans les deux RSS mais que la somme des PSS ne le compte qu'une fois, vous avez la preuve expérimentale que RSS n'est pas additif.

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

**Lecture pas à pas du programme.**

1. `touch(void *p, size_t n)` parcourt le mapping par pas de `4096` et écrit un octet par page. Comme une page fait 4 Kio, cela force un **défaut d'allocation** par page anonyme touchée : c'est ce qui transforme une VMA réservée en pages résidentes. Sans ce toucher, `mmap()` ne consommerait presque aucune RAM.
2. `mmap(NULL, anon_sz, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0)` crée une VMA anonyme privée de 128 Mio. `MAP_PRIVATE` signifie que les écritures ne sont pas partagées avec un autre processus ; `MAP_ANONYMOUS` signifie qu'il n'y a pas de fichier derrière (pages anonymes, swappables). Après `touch`, ces 128 Mio sont comptés dans `RssAnon`, `Private_Dirty` et `memory.stat: anon`.
3. `open("/tmp/memdemo.bin", ...)` + `ftruncate(fd, file_sz)` crée un fichier de 64 Mio rempli de zéros logiques (sans écrire forcément toutes ses pages) ; `mmap(..., MAP_SHARED, fd, 0)` mappe ce fichier dans l'espace du processus. `touch` écrit dans chaque page : les pages deviennent **sales** dans le **page cache** (elles appartiennent au fichier, pas au processus). Elles sont visibles dans `RssFile`/`Shared_Clean` (ou sales selon l'état) et dans `Cached`/`Dirty` ; le processus les voit dans son RSS mais elles sont récupérables après writeback.
4. `shm_open("/memdemo", O_RDWR|O_CREAT, 0600)` crée un objet **shmem** dans `/dev/shm` (tmpfs) ; `ftruncate` fixe sa taille ; `mmap(..., MAP_SHARED, sfd, 0)` le mappe. Les pages touchées sont dans le **page cache shmem** : comptées dans `Shmem`, dans `Shared_Dirty` du processus et dans `memory.stat: shmem` du cgroup créateur (pas de support disque, mais swappables si le swap est autorisé).
5. `fork()` duplique les tables de pages en COW. L'enfant hérite des mappings puis retouche `shm` (déjà partagé, donc aucun COW sur shmem : les deux processus voient les mêmes pages). Les 128 Mio anonymes sont initialement partagés en lecture seule : si le père ou le fils écrivait dedans après le fork, chaque page écrite serait copiée (défaut COW) et deviendrait privée au processus fautif. Le `sleep(60)` laisse le temps d'inspecter les deux processus.
6. `printf("parent=%d enfant=%d\n", ...)` affiche les PID et `fflush(stdout)` garantit l'affichage avant le `sleep`. C'est ce qui permet de retrouver les processus dans `/proc`.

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

**Lecture pas à pas des relevés du TP.**

- `/tmp/memdemo &` lance le programme en arrière-plan ; `PID=$!` récupère le PID du père, `sleep 1` laisse le temps aux allocations et au `fork`. `ENFANT=$(pgrep -P $PID)` retrouve l'enfant par son parent. Piège : si le programme meurt tout de suite (mémoire insuffisante, `shm_open` refusé), `$PID` n'existe plus et les `grep` échouent ; vérifiez d'abord le message d'erreur.
- `grep -E 'VmRSS|RssAnon|RssFile|RssShmem|VmSwap' /proc/$PID/status` : compare la somme `RssAnon + RssFile + RssShmem` à `VmRSS` (elle doit être proche, aux pages partagées près) et repère si `VmSwap` est non nul (pages sorties en swap).
- `cat /proc/$PID/smaps_rollup` : vérifie les totaux. Ici `Private_Dirty` doit contenir les 128 Mio anonymes (plus piles/tas), `Shared_Dirty` les 32 Mio shmem partagés, `Shared_Clean`/`Private_Dirty` une partie du fichier de 64 Mio selon que les pages ont été écrites et sont encore dans le cache. Si `Rss` est proche de 224 Mio (128 + 64 + 32), c'est cohérent avec un relevé après toucher ; les pages de code/pile ajoutent quelques Mio.
- `grep ... /proc/$PID/smaps` : filtre les lignes d'en-tête de VMA (adresses) et les champs `Rss:`, `Pss:`, `Private_`, `Shared_`, `Anonymous:`, `Shmem:`. Cherchez les lignes contenant `memdemo` (shmem) et `memdemo.bin` (fichier), et les VMA anonymes (sans nom) : vous associez chaque chiffre à une allocation précise. `head -80` limite la sortie ; ne concluez pas sur un extrait tronqué.
- `grep ... /proc/$ENFANT/status` et `smaps | tail -30` : compare l'enfant au père. Le segment shmem doit apparaître dans les deux RSS ; le `Pss` de chaque processus ne compte que la moitié (ou le tiers, etc.) du segment selon le nombre de mappeurs ; l'USS de l'enfant ne doit pas inclure ce segment. Piège : le fils a hérité du mapping anonyme du père en COW, mais tant que le fils ne l'écrit pas, ces pages restent comptées comme partagées et non comme privées du fils.
- `sudo pmap -x` : nécessite souvent root pour lire les détails d'un processus d'un autre utilisateur. La dernière ligne donne les totaux ; si `pmap` indique `Permission denied`, utilisez `smaps_rollup` avec les mêmes droits que le processus.
- `kill $PID` puis `rm -f /dev/shm/memdemo /tmp/memdemo.bin` : arrête le père et supprime le segment shmem (sinon il reste dans `/dev/shm` et continue de consommer de la mémoire jusqu'à suppression ou reboot) et le fichier de test. Piège : tuer le père ne tue pas forcément l'enfant laissé en `sleep` ; vérifiez avec `pgrep memdemo` et tuez-le aussi si nécessaire.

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
<!-- DETAIL:FIN -->
