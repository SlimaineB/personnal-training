# Avant-propos — mode d'emploi

Ce cours s'adresse aux **SRE, platform engineers, administrateurs Linux et ingénieurs Kubernetes** qui veulent comprendre où va la mémoire d'un serveur, pourquoi un conteneur est tué, pourquoi le page cache « mange » la RAM affichée par `free`, et comment dimensionner et isoler des charges multi-tenant sans mauvaise surprise.

Le fil rouge : **la mémoire est une ressource partagée, comptée et récupérable**. Chaque page a un propriétaire (processus, page cache, shmem, noyau), une politique de reclaim, et un chemin vers l'OOM. Comprendre ces chemins permet de diagnostiquer un pic de latence, une éviction de cache, un `OOMKilled` ou une fuite lente.

> **Avertissement**
> Les commandes et réglages présentés (`sysctl`, `echo` dans `/sys/fs/cgroup`, `drop_caches`, `swapoff`, `oom_score_adj`, `memory.max`) modifient le comportement d'une machine et peuvent tuer des processus ou dégrader un service. Testez toujours sur une machine ou un conteneur de test, documentez, mesurez avant/après, et ne désactivez pas les protections sans analyse de risque. Les valeurs de noyau et les chemins varient selon la distribution et la version (cgroups v2 supposé dans ce cours).

**Durée** : environ 36 heures de contenu structuré, TP inclus (dont environ 4 heures pour le chapitre de préliminaires, à adapter à votre rythme), plus 1 h 30 d'examen. **Niveau** : avancé. **Prérequis** : Linux en production, notions de processus, fichiers, virtualisation et conteneurs ; aucune connaissance préalable de l'architecture mémoire n'est supposée, le chapitre 0 reprend les bases indispensables.

## Mode d'emploi

Ce cours se lit dans l'ordre, mais il est conçu pour être repris à plusieurs niveaux :

1. **Si vous partez de loin** (vous ne savez pas ce qu'est une page, une MMU, un cgroup ou la différence entre RSS et PSS) : commencez par `00-bases-indispensables.md`. Chaque terme y est défini avant d'être utilisé, avec une analogie, un schéma ASCII et un exemple chiffré. Ne passez au module 1 qu'une fois les notions de P.1 à P.10 familières ; le glossaire de l'annexe A sert de rappel rapide.
2. **Si vous avez déjà les bases** : lisez rapidement le chapitre 0 pour vérifier les points sensibles (types de pages, propriétaire cgroup, lecture de `memory.stat`, `free` vs `MemAvailable`) puis suivez les modules dans l'ordre. Chaque module commence par un bloc **« Prérequis et vocabulaire »** qui rappelle les termes nécessaires et signale les renvois vers le chapitre 0.
3. **Pour chaque module** : lisez une première fois `N.0 Comprendre les concepts` sans vous arrêter sur les commandes, puis reprenez les sections avec les blocs **« lecture pas à pas »**. Pour les commandes et configurations, demandez-vous à chaque ligne : quel fichier est lu ou écrit, quelle est l'unité, quel est le périmètre (processus, cgroup, nœud), et qu'est-ce qui prouve l'hypothèse.
4. **Pour les TP** : faites-les sur une machine de test ou une VM, notez les valeurs avant/après et rédigez une phrase d'interprétation à chaque étape. Le but n'est pas d'obtenir un chiffre, mais de savoir expliquer pourquoi il a cette valeur et ce qu'il aurait été dans un autre type de page ou de limite.
5. **Méthode de diagnostic à réutiliser partout** : identifier d'abord le **périmètre** (processus, cgroup, nœud), le **type de page** (anon, fichier, shmem, noyau), la **comptabilité** (RSS/PSS/USS, `memory.current`/`memory.stat`, compteurs du nœud), puis la **pression** (reclaim, PSI, événements) et seulement ensuite la cause applicative. Ce réflexe évite de chercher une fuite là où il n'y a que du page cache récupérable, ou de modifier une limite alors que le coupable est un cgroup parent ou un volume tmpfs.

> **Fil rouge** : une page a toujours un **type**, un **propriétaire** et une **politique de reclaim**. Avant de conclure « il manque de la RAM », demandez-vous : de quelle page parle-t-on, dans quel cgroup est-elle comptée, et le noyau a-t-il réellement essayé de la récupérer ?

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **0 — Préliminaires : les bases indispensables** | Bits/octets/Kio/Mio/Gio, adresse virtuelle/physique/bus, MMU/TLB, page, VMA, tables de pages PGD→PTE, page fault (mineur, majeur, COW), types de pages, page cache, swap, RSS/PSS/USS, processus/threads, noyau vs utilisateur, cgroup v2, lecture de `free`, `/proc/meminfo`, `smaps_rollup`, `memory.current/stat` | Lecture active, schémas personnels et expérimentations simples sur machine de test |
| **1 — Modèle mémoire et comptabilité** | Espace virtuel, VMA, page faults, RSS/PSS/USS, anon/file/shmem, page cache, overcommit, OOM score | TP 1 : mesurer et attribuer la mémoire d'un processus |
| **2 — Page cache, mmap, writeback et swap** | Cycle de vie des pages, dirty pages, writeback, reclaim, mmap, `madvise`, readahead, swap, PSI | TP 2 : mmap, page cache, `madvise` et pression |
| **3 — Allocateurs, fragmentation et grandes pages** | malloc/arènes, jemalloc/tcmalloc/mimalloc, slab, fragmentation, THP, hugetlb, compaction, `mlock` | TP 3 : fragmentation, THP et hugetlbfs |
| **4 — cgroups v2 : architecture et délégation** | Hiérarchie, contrôleurs, no internal process, threaded, `subtree_control`, systemd, runtimes | TP 4 : créer et déléguer un cgroup v2 |
| **5 — Limites, reclaim et OOM** | `memory.max/high/low/min`, `swap.max`, PSI, reclaim proactif, `memory.reclaim`, OOM killer et `oom.group` | TP 5 : provoquer et analyser pression et OOM |
| **6 — Mémoire partagée, tmpfs et secrets** | tmpfs, `/dev/shm`, POSIX shm, `memfd`, `memfd_secret`, KSM, page cache partagé, fuites, core dumps | — |
| **7 — Conteneurs et Kubernetes** | Comptabilité, limites requests/limits, QoS, `OOMKilled`, eviction, page cache, dimensions, sidecars | — |
| **8 — Dimensionner, exploiter, sécuriser et auditer** | Capacité, marges, alertes, PSI, audit, politique multi-tenant, checklist, exercices de résilience | TP 6 : audit mémoire et dimensionnement multi-tenant |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie (C) et un formulaire d'aide-mémoire (D).

## Les principes directeurs

1. **Une page mémoire a un type et un propriétaire.** Anonyme privée, anonyme partagée, fichier, tmpfs, noyau : le comptage, le reclaim et l'OOM diffèrent. Ne raisonnez jamais sur « la RAM utilisée » sans préciser le type.
2. **RSS n'est pas la consommation réelle.** De la mémoire partagée peut être comptée dans plusieurs processus ; PSS et USS donnent une vue plus juste, et la mémoire d'un cgroup se lit dans ses propres compteurs.
3. **Le page cache est récupérable… jusqu'à un point.** Il améliore les performances mais peut entrer en concurrence avec la mémoire anonyme et déclencher du reclaim, des latences et de l'OOM.
4. **Une limite mémoire n'est pas une garantie de disponibilité.** `memory.max` déclenche reclaim puis OOM ; `memory.high` throttlé ; `memory.min/low` protège. Comprendre la hiérarchie avant de poser des chiffres.
5. **La fragmentation et les grandes pages sont des sujets de queue.** THP et compaction peuvent créer des pics ; hugetlbfs est plus déterministe mais se dimensionne.
6. **Le noyau et les contrôleurs de cgroups partagent la RAM.** Slab, piles réseau, buffers, dentry/inode cache, comptabilité et structures de pages consomment aussi ; un conteneur n'est pas une VM.
7. **Mesurez avant de dimensionner, et testez la pression.** Un service ne se juge pas à vide mais sous charge, avec ses fichiers, ses caches froids et ses rafales.

# Préliminaires — Les bases indispensables de la mémoire Linux

> **Objectifs**
>
> - Acquérir le vocabulaire minimal pour lire les modules suivants sans blocage : octets, page, adresse virtuelle, MMU, VMA, table de pages, page fault, page cache, swap, RSS/PSS/USS, cgroup.
> - Comprendre le trajet complet d'un accès mémoire : adresse virtuelle → traduction matérielle → adresse physique → donnée en RAM.
> - Savoir distinguer les types de pages et leur mode de comptabilité, car c'est la clé de tous les diagnostics mémoire.
> - Apprendre à lire les quatre sources de vérité de base : `free`, `/proc/meminfo`, `/proc/<pid>/smaps_rollup` et `memory.current`/`memory.stat` d'un cgroup v2.
> - Servir de socle au reste du cours : chaque notion est d'abord définie simplement, puis illustrée par un schéma, un exemple chiffré et une erreur fréquente.

**Durée** : environ 4 h en lecture active (2 h de lecture, 1 h de schémas personnels, 1 h d'expérimentations sur une machine de test). **Prérequis** : savoir ouvrir un terminal, lancer une commande et lire un fichier `.md`. Aucune connaissance préalable de l'architecture mémoire n'est supposée.

> **Comment lire ce chapitre**
> Ne cherchez pas à mémoriser tous les sigles dès la première lecture. Lisez P.1 à P.5 pour construire le modèle « adresse virtuelle → page physique », puis P.6 à P.8 pour comprendre ce que le noyau garde en mémoire, puis P.9 et P.10 pour relire les chiffres affichés par les outils. Le glossaire de l'annexe A reprend les définitions ; ce chapitre les explique avec des analogies et des exemples.

## P.1 Ce que l'on compte : bits, octets, Kio, Mio et Gio

Avant de parler de mémoire, il faut être précis sur l'unité. Un **bit** est une valeur binaire (0 ou 1). Un **octet** (*byte* en anglais) est un groupe de 8 bits. Une **adresse mémoire** désigne un octet, pas un bit : quand on dit qu'un système est « 64 bits », cela décrit la taille des registres et des adresses virtuelles manipulées par le processeur, pas le nombre de bits d'une page.

En informatique système, les tailles sont presque toujours des multiples de 1 024, pas de 1 000. Deux familles de notation cohabitent et c'est une source constante d'erreurs :

| Nom | Symbole | Valeur | Usage typique |
|---|---:|---:|---|
| Kibi-octet | Kio / KiB | 1 024 octets = 2¹⁰ | Page mémoire, `free`, noyau Linux |
| Méga-octet binaire | Mio / MiB | 1 048 576 octets = 2²⁰ | Cgroup, limites Kubernetes, `smaps` |
| Gibi-octet | Gio / GiB | 1 073 741 824 octets = 2³⁰ | RAM d'un serveur, limites de pod |
| Kilo-octet décimal | ko / kB | 1 000 octets | Étiquetage de disques, débit réseau |
| Méga-octet décimal | Mo / MB | 1 000 000 octets | Débits, tailles commerciales |
| Giga-octet décimal | Go / GB | 1 000 000 000 octets | Disques, réseau |

Dans ce cours, nous écrivons **Kio, Mio, Gio** pour les puissances de 1 024. Attention : de nombreux outils affichent `kB` ou `M` alors qu'ils calculent en 1 024 (c'est le cas de `/proc/meminfo` et de `free -h` sur Linux). Le suffixe affiché n'est donc pas toujours la convention que l'on croit. Quand un chiffre compte, vérifiez l'unité dans la documentation de l'outil ou comparez avec la valeur brute en octets.

**Exemples chiffrés à retenir :**

- Une **page** courante fait 4 Kio, soit 4 096 octets, soit 32 768 bits.
- 1 Mio = 256 pages de 4 Kio.
- 1 Gio = 1 024 Mio = 262 144 pages de 4 Kio.
- 256 Mio = 268 435 456 octets = 65 536 pages de 4 Kio.
- Une **huge page** de 2 Mio couvre 512 pages de 4 Kio.
- Sur `free -h`, 1,0 Gio peut s'afficher « 1,0G » ou « 1024M » selon la version ; ne mélangez pas ce chiffre avec un quota Kubernetes écrit `1G`, qui peut être décimal selon le format accepté par l'API.

**Erreur fréquente.** Convertir 8 Gio en 8 milliards d'octets puis comparer à un `memory.max` écrit `8G` sans savoir si le runtime interprète `G` comme 1 024³ ou 10⁹. Pour les limites Kubernetes, préférez les suffixes binaires explicites (`Gi`, `Mi`) ou les valeurs en octets quand vous calculez une marge. En cgroup v2, les fichiers attendent des octets et acceptent des suffixes binaires (`K`, `M`, `G`) ; vérifiez la valeur relue dans le fichier pour éviter toute ambiguïté.

**Pourquoi c'est important pour la suite.** Presque tous les calculs de ce cours sont des divisions par 4 Kio (nombre de pages), des comparaisons de pages à une limite en octets, ou des additions de compteurs où un facteur 1 024 change la conclusion. Un écart de 2,4 % entre Mio et Mo suffit à rendre un dimensionnement faux à grande échelle.

## P.2 Adresse virtuelle, adresse physique et bus mémoire

Un programme C ou Python ne manipule jamais directement une adresse physique de la RAM. Il manipule des **adresses virtuelles** : des numéros comme `0x7f3a2c000000` ou `0x401000`. Le processeur les traduit à chaque accès en **adresses physiques**, qui désignent un emplacement réel dans une barrette mémoire ou une zone de MMIO.

Trois objets doivent être distingués :

1. **L'espace d'adressage virtuel** : l'ensemble des adresses virtuelles qu'un processus a le droit d'utiliser. Chaque processus a le sien ; deux processus peuvent donc avoir la même adresse virtuelle `0x400000` sans partager la même donnée.
2. **La mémoire physique** : les octets réellement stockés dans les barrettes RAM, numérotés de 0 à la capacité installée (moins les trous réservés au matériel). Une adresse physique est unique sur la machine.
3. **Le bus mémoire** : le chemin matériel (contrôleur mémoire, bus DDR, interconnexion) qui transporte les requêtes et les données entre le processeur, le cache, la RAM et les périphériques. Le bus n'est pas un endroit où l'on stocke de la mémoire ; c'est un moyen de transport. Une **adresse physique** est une destination ; le **bus** est la route.

**Analogie.** Imaginez une grande entreprise avec plusieurs services. Chaque service appelle un client par un numéro interne (« dossier 42 »). Ce numéro est une **adresse virtuelle** : il ne signifie rien pour le magasinier. Un annuaire propre à chaque service (**la table de pages**) traduit « dossier 42 » en un numéro d'étagère physique (« travée 7, casier 12 »). L'étagère est l'**adresse physique**. Le couloir et le chariot qui transportent les dossiers sont le **bus** : ils ne contiennent pas les dossiers de façon permanente, ils les déplacent. Deux services peuvent avoir chacun leur « dossier 42 » ; l'annuaire de chacun les envoie vers des casiers différents, ou vers le même casier s'ils partagent volontairement un document.

**Schéma du trajet d'un accès :**

```text
  Processus (espace utilisateur)
  instruction : lire l'octet à l'adresse virtuelle 0x7f3a2c001234
        |
        v
  +---------------------------+
  | CPU : MMU (unité de       |  1. découpe l'adresse virtuelle en indices
  | traduction mémoire)       |  2. parcourt les tables de pages (ou TLB)
  +---------------------------+
        | adresse physique (ex. 0x1a4b0000)
        v
  +---------------------------+
  | Bus mémoire / contrôleur  |  transport de la requête et de la donnée
  +---------------------------+
        |
        v
  +---------------------------+
  | RAM physique : une page   |  octet stocké à l'adresse physique
  | (4 Kio) dans une barrette |
  +---------------------------+
```

**Ce que le processeur fait concrètement.** Pour traduire une adresse virtuelle, la **MMU** (*Memory Management Unit*) consulte d'abord un petit cache matériel appelé **TLB** (*Translation Lookaside Buffer*). Si la traduction est présente dans le TLB, elle est immédiate. Sinon, la MMU effectue un **page walk** : elle lit les tables de pages en mémoire, niveau après niveau, jusqu'à trouver l'adresse physique, puis mémorise le résultat dans le TLB. Si une entrée manque ou n'est pas valide, le processeur lève une exception : c'est le **page fault**, traité par le noyau (section P.5).

**Nuance importante : le noyau et les périphériques.** Le processeur n'est pas le seul à accéder à la mémoire. Une carte réseau ou un disque peut écrire en RAM par **DMA** (*Direct Memory Access*), en utilisant une adresse physique (ou une adresse « I/O » traduite par l'IOMMU). C'est pour cela qu'une page qui va être lue par un périphérique doit être épinglée en RAM et ne pas être déplacée ou swappée pendant l'opération. Vous verrez ce mécanisme dans les modules sur le page cache et `io_uring`, mais retenez dès maintenant : **une adresse physique est une ressource réelle et unique ; une adresse virtuelle est une vue locale et multipliable**.

**Sur x86-64.** Un processus typique possède un espace virtuel de 128 Tio (47 bits utiles) avec des tables à quatre niveaux ; les processeurs récents peuvent activer le mode 5 niveaux (57 bits utiles), donnant un espace virtuel bien plus grand. Ces chiffres paraissent énormes parce que l'espace virtuel est une abstraction : la plupart des adresses ne correspondent à aucune page physique tant qu'elles ne sont pas touchées.

**Erreur fréquente.** Croire que `VmSize` (taille virtuelle) ou `VSZ` mesure la RAM consommée. Un programme qui appelle `mmap()` pour réserver 10 Gio obtient aussitôt un `VmSize` de 10 Gio, mais son **RSS** peut rester à quelques Mio tant qu'il n'a écrit dans aucune page. Inversement, un petit programme peut avoir un RSS élevé à cause de pages partagées ou de caches comptés dans son espace. Le virtuel décrit un droit d'accès ; le résident décrit ce qui est réellement en RAM à un instant donné.

## P.3 Page, cadre de page et VMA

Le matériel et le noyau ne gèrent pas la mémoire octet par octet. Ils la découpent en **pages** de taille fixe, presque toujours **4 Kio** sur x86-64 et ARM64. Une page est l'unité minimale de :

- traduction dans la MMU (une entrée de table de pages par page) ;
- allocation par le noyau (le **buddy allocator** distribue des blocs de pages) ;
- comptabilité et remplacement (reclaim/swap) ;
- protection (lecture, écriture, exécution).

Il faut distinguer deux mots proches :

- **Page** (ou *page frame* quand on parle de la ressource physique) : un bloc de 4 Kio en mémoire physique. Le noyau décrit chaque page physique par une structure de métadonnées appelée `struct page` (ou un `folio` pour un groupe de pages, notion introduite dans les noyaux récents). Cette métadonnée indique le compteur de références, le propriétaire éventuel, l'état (sale, verrouillée, en swap, etc.) et le cgroup qui l'a facturée.
- **VMA** (*Virtual Memory Area*, ou `vm_area_struct`) : une plage **contiguë d'adresses virtuelles** ayant les mêmes protections et la même origine (un fichier, de l'anonyme, la pile, le tas, un segment partagé). Une VMA n'est pas de la mémoire physique ; c'est une **règle de mappage**. Le noyau attache à chaque processus une liste (aujourd'hui indexée par un *maple tree*) de VMA qui couvre son espace virtuel.

**Analogie.** La VMA est un plan de bibliothèque : « les rayons 100 à 200 sont réservés aux livres de droit, en lecture seule, et proviennent du dépôt central ». Le plan ne contient aucun livre. Les **pages** sont les livres réellement posés sur les rayons, un par emplacement de 4 Kio. Quand un lecteur demande un livre, on consulte le plan (VMA) pour savoir où le chercher, puis on installe le livre sur le rayon (page physique) et on note l'emplacement dans le catalogue (table de pages).

**Comment lire `/proc/<pid>/maps`.** Chaque ligne décrit une VMA :

```text
7f3a2c000000-7f3a2c021000 r-xp 00000000 08:01 123456 /usr/lib/libc.so.6
        |              |   | |    |      |    |       |
        |              |   | |    |      |    |       +-- fichier d'origine
        |              |   | |    |      |    +---------- inode
        |              |   | |    |      +--------------- périphérique (majeur:mineur)
        |              |   | |    +---------------------- offset dans le fichier
        |              |   | +--------------------------- permissions (r-x = lecture+exécution, p = privé)
        |              |   +----------------------------- lecture/écriture/exécution
        |              +--------------------------------- fin de VMA (exclue)
        +------------------------------------------------ début de VMA (inclus)
```

Les colonnes se lisent ainsi : une VMA de `0x21000` octets (132 Kio) mappée depuis le fichier `libc.so.6`, en lecture et exécution, privée (`p`), à l'offset 0. La ligne suivante peut décrire une autre VMA, par exemple le tas (`[heap]`), la pile (`[stack]`), une région anonyme sans nom, ou un mapping `memfd`. Les VMA sans nom de fichier sont souvent anonymes ou shmem ; `smaps` permet de les distinguer avec les champs `Anonymous` et `Shmem`.

**Ce qu'il faut comprendre pour la suite.** Un `mmap()` de 1 Gio crée une VMA de 1 Gio mais ne crée aucune page physique. Le premier accès à une adresse de cette VMA déclenche un page fault qui installe une page (ou lit une page du fichier) et crée l'entrée correspondante dans la table de pages. C'est le mécanisme d'**allocation paresseuse** (*lazy allocation*), central dans tout le cours.

**Exemple chiffré.** Un programme réserve 512 Mio avec `mmap(MAP_PRIVATE|MAP_ANONYMOUS)` : `VmSize` augmente de 512 Mio, `Rss` reste à ~0. Il touche ensuite un octet toutes les 4 Kio : au bout de 512 Mio parcourus, il a touché 131 072 pages, et son `Rss` atteint environ 512 Mio (hors pages de code et de pile). S'il ne touche qu'un octet par page sur la première moitié, le RSS augmente de 256 Mio, pas de 512.

**Erreur fréquente.** Confondre « nombre de VMA » et « nombre de pages ». Un processus avec 100 000 petits mappings peut avoir peu de RSS mais beaucoup de VMAs et de tables de pages ; à l'inverse, une seule VMA de 100 Gio peut ne contenir aucune page résidente. Les compteurs mémoire ne mesurent pas la même chose : `VmSize` mesure la taille des VMA, `Rss` mesure les pages résidentes, `PageTables` mesure les tables de pages.

## P.4 Tables de pages et hiérarchie PGD/PUD/PMD/PTE

La **table de pages** est la structure de données qui associe une adresse virtuelle à une adresse physique. Comme un espace virtuel est immense et qu'un processus n'utilise qu'une petite fraction de ses adresses, le noyau ne stocke pas une table plate géante : il utilise un **arbre à plusieurs niveaux**. Sur x86-64 avec 4 niveaux, une adresse virtuelle de 48 bits est découpée ainsi :

```text
 bits 47..39     bits 38..30     bits 29..21     bits 20..12     bits 11..0
+-----------+   +-----------+   +-----------+   +-----------+   +-----------+
|   PGD     |   |   PUD     |   |   PMD     |   |   PTE     |   |  offset   |
| index 0.. |   | index 0.. |   | index 0.. |   | index 0.. |   | 0..4095   |
|   511     |   |   511     |   |   511     |   |   511     |   | (dans la  |
+-----------+   +-----------+   +-----------+   +-----------+   |  page)    |
     |               |               |               |           +-----------+
     v               v               v               v
  table PGD       table PUD       table PMD       table PTE
  (512 entrées)   (512 entrées)   (512 entrées)   (512 entrées)
     |               |               |               |
     +-------------->+-------------->+-------------->+
                                                      |
                                                      v
                                              adresse physique de
                                              la page (frame) de 4 Kio
```

Chaque niveau est une **table de 512 entrées de 8 octets**, soit exactement 4 Kio — une page. Chaque entrée contient l'adresse physique de la table suivante (ou de la page finale au dernier niveau) et des bits de contrôle.

**Exemple de lecture d'une adresse, bit par bit.** Prenons l'adresse virtuelle `0x00007f3a2c001234` dans un espace 48 bits. Le processeur la découpe en cinq champs : les bits 47 à 39 donnent l'index dans la table PGD, 38 à 30 l'index dans la PUD, 29 à 21 celui dans la PMD, 20 à 12 celui dans la PTE, et les 12 derniers bits (0 à 11) l'offset dans la page. Les 12 bits d'offset suffisent parce que 2¹² = 4 096, soit une page de 4 Kio. Le parcours est alors mécanique :

1. Le registre du processeur qui pointe vers la table racine (sur x86-64, `CR3`) donne l'adresse physique de la PGD de ce processus.
2. Le champ PGD (9 bits) choisit une des 512 entrées de la PGD ; l'entrée contient l'adresse physique de la PUD (ou un bit indiquant que la page n'est pas présente).
3. Le champ PUD choisit l'entrée qui pointe vers la PMD ; le champ PMD choisit l'entrée qui pointe vers la PTE.
4. L'entrée PTE donne le numéro de cadre physique de la page de 4 Kio.
5. L'offset (12 bits) est ajouté à l'adresse de ce cadre : on obtient l'adresse physique de l'octet demandé.

Chaque entrée contient aussi des bits comme *present*, *writable*, *user*, *executable* ou *dirty*. Si un niveau n'est pas présent, le parcours s'arrête et le matériel lève un page fault : le noyau saura à quel niveau la chaîne manque. Une entrée PMD peut aussi pointer directement vers une page de 2 Mio, auquel cas les champs PTE et offset sont remplacés par un offset de 21 bits : c'est exactement ce qui se passe pour une huge page.

Les noms sont traditionnels :

- **PGD** (*Page Global Directory*) : niveau supérieur, propre à chaque processus (souvent partagé pour la moitié noyau).
- **PUD** (*Page Upper Directory*) : niveau intermédiaire.
- **PMD** (*Page Middle Directory*) : niveau intermédiaire, point d'ancrage des **huge pages** de 2 Mio. Quand une entrée PMD pointe directement vers une page de 2 Mio, on économise une table PTE entière et 512 entrées.
- **PTE** (*Page Table Entry*) : dernière entrée, qui pointe vers la page physique de 4 Kio.

**Ce que contient une entrée PTE.** Au minimum un numéro de cadre de page (*Physical Frame Number*, PFN) et des bits : *present* (la page est en RAM), *read/write*, *user/supervisor*, *executable* (NX), *accessed* (récemment lue), *dirty* (modifiée). Pour une page absente, l'entrée peut contenir une référence de **swap** (l'emplacement sur le disque d'échange) ou un marqueur de page à charger. Quand le noyau modifie une PTE, il doit invalider le TLB des cœurs qui utilisent le même espace d'adressage : c'est le **TLB shootdown**, invisible dans le code applicatif mais coûteux sur les machines multi-cœurs. Le TLB est un cache de traductions, pas de données : si une traduction ancienne y restait, un cœur pourrait lire une page qui n'est plus valide ou écrire dans une page devenue en lecture seule. Le noyau envoie donc une interruption aux autres cœurs (un « IPI ») et attend qu'ils aient vidé l'entrée concernée. C'est pour cela qu'un `munmap()` ou un changement de protection sur une grande plage peut faire grimper le temps système et créer des pics sur un serveur très multi-thread.

**Exemple chiffré : le coût des tables de pages.** Pour 256 Mio de mémoire anonyme en pages de 4 Kio, il faut 65 536 PTE. Une table PTE contient 512 entrées, donc 128 tables PTE, soit 128 × 4 Kio = 512 Kio. Il faut ajouter les tables des niveaux supérieurs (quelques pages PUD/PMD) : au total environ 514 Kio de `PageTables` pour 256 Mio de données, soit ~0,2 %. Pour 1 Gio : 262 144 pages → 512 tables PTE = 2 Mio, plus les niveaux supérieurs. Ces chiffres sont faibles pour de gros mappings linéaires, mais deviennent significatifs quand un processus crée des dizaines de milliers de petits mappings dispersés, car chaque région peut nécessiter sa propre chaîne de tables à plusieurs niveaux. Un conteneur qui ouvre des milliers de bibliothèques ou de segments mémoire peut donc consommer plusieurs Mio de `PageTables` sans données applicatives volumineuses.

**Lien avec les huge pages.** Une page de 2 Mio est mappée directement par une entrée PMD : une seule entrée couvre 2 Mio, au lieu de 512 entrées PTE et d'une table PTE complète. C'est l'origine du gain de TLB : moins d'entrées à mettre en cache, donc moins de *TLB misses*. Le coût est la granularité : allouer 2 Mio pour n'utiliser que quelques Kio gaspille de la mémoire, et trouver 2 Mio physiquement contigus peut demander une **compaction** (module 3).

**Erreur fréquente.** Croire que les tables de pages sont « gratuites » ou qu'elles appartiennent au processus au sens du RSS. Elles sont allouées par le noyau, comptées dans `PageTables` (et, en cgroup, dans `pagetables` de `memory.stat` quand le contrôleur les facture), et augmentent avec le nombre de pages **touchées** et la dispersion des mappings, pas avec `VmSize` seul.

## P.5 Page fault : mineur, majeur et copy-on-write

Un **page fault** (ou défaut de page) est une exception matérielle levée par le processeur lorsque la traduction d'une adresse virtuelle n'est pas satisfaite. Ce n'est **pas** une erreur fatale en soi : c'est le mécanisme normal par lequel le noyau crée les mappings à la demande. Le noyau intercepte l'exception, regarde la VMA concernée, vérifie que l'accès est autorisé, puis installe ou fabrique la page avant de relancer l'instruction fautive.

**Mécanisme pas à pas d'un page fault.** Le déroulement est toujours le même, quel que soit le type de page :

1. Le processeur exécute une instruction qui lit ou écrit une adresse virtuelle. La MMU ne trouve pas de traduction valide (entrée absente, protection incompatible ou bit *present* à zéro).
2. Le processeur bascule en mode noyau et appelle le gestionnaire de défaut de page du noyau en lui indiquant l'adresse fautive et la cause (lecture, écriture, exécution).
3. Le noyau cherche la **VMA** qui couvre cette adresse. Si aucune VMA ne la couvre, ou si les protections sont incompatibles avec l'accès, le signal `SIGSEGV` est envoyé au processus : c'est un vrai bug ou une corruption, pas un simple défaut à réparer.
4. Si la VMA autorise l'accès, le noyau regarde le type de page : anonyme, fichier mappé, shmem, swap. Il alloue ou récupère la page physique (page zéro pour un anonyme neuf, page du page cache pour un fichier, nouvel emplacement pour un COW).
5. Le noyau lit éventuellement la page depuis le disque ou le swap : c'est ce qui distingue un défaut majeur d'un défaut mineur. Pendant l'attente, le processus est endormi (état `D` ou `S` selon le cas) et un autre processus peut s'exécuter.
6. Le noyau installe l'adresse physique dans la PTE, met les bits de protection, puis invalide le cas échéant la traduction dans le TLB.
7. Le noyau revient en mode utilisateur et **relance l'instruction fautive**. Cette fois, la MMU trouve la traduction et l'accès réussit : l'application ne voit aucun signe du défaut, sinon une absence des données chargées ou un temps plus long.

Trois grandes familles doivent être distinguées :

1. **Défaut mineur** (*minor fault*) : la page est **déjà en mémoire physique** (par exemple dans le page cache, ou déjà résidente dans une autre page anonyme), mais l'entrée PTE manque pour ce processus. Le noyau n'a qu'à créer la PTE et mettre à jour le TLB. Coût typique : de l'ordre de la microseconde.
2. **Défaut majeur** (*major fault*) : la page n'est pas en RAM ; il faut la **lire depuis le stockage** (fichier sur disque ou page en swap). Le processus est endormi pendant l'I/O. Coût typique : de l'ordre de la milliseconde sur disque, de quelques dizaines à quelques centaines de microsecondes sur SSD, sans compter la contention.
3. **Défaut d'allocation** : pour une page anonyme touchée en écriture pour la première fois, le noyau alloue une page physique, la met à zéro et l'installe. Ce défaut est en général « mineur » du point de vue du compteur (pas d'I/O), mais il déclenche une allocation qui peut échouer ou provoquer du reclaim si la mémoire manque.

**Le cas `copy-on-write` (COW).** Après un `fork()`, le noyau ne copie pas immédiatement toute la mémoire du père : il copie les tables de pages, fait pointer les deux processus vers **les mêmes pages physiques**, retire le bit d'écriture de ces pages dans les deux PTE et incrémente le compteur de références de chaque page. Tant que personne n'écrit, père et fils partagent réellement la mémoire et le coût du `fork` est très faible. Au premier accès en **écriture**, la MMU lève un défaut de protection ; le noyau voit que la page est partagée (`page_count > 1`), alloue une nouvelle page, copie les 4 Kio, met à jour la PTE du fautif et retire l'écriture du père. C'est le défaut **COW**.

```text
Avant fork :       Père ---> page physique A (données)
Après fork :       Père ---> page physique A (lecture seule, ref=2)
                   Fils ---> page physique A (lecture seule, ref=2)
Écriture du fils : Fils écrit -> page fault COW
                   Père ---> page physique A (ref=1)
                   Fils ---> page physique B (copie des 4 Kio)
```

**Exemple chiffré.** Un père qui possède 100 Mio anonymes appelle `fork()`. Immédiatement, le fils peut lire les 100 Mio sans aucune copie : les deux processus partagent les mêmes pages, et le compteur de références de chaque page vaut 2. Si le fils écrit ensuite dans 10 Mio de ces pages (une page sur dix), le noyau copie 10 Mio : le fils obtient 10 Mio de pages privées, le père conserve les 100 Mio d'origine, et 90 Mio restent partagées en lecture seule. Le RSS du fils inclut les 100 Mio (partagés + privés), mais son **USS** n'augmente que de 10 Mio. C'est pour cela qu'observer le RSS après un `fork` ne dit rien sur la copie réelle : ce qui compte est ce qui a été écrit.

**Défaut sur fichier et `mmap`.** Au moment d'un `mmap()` sur un fichier, le noyau crée une VMA et retient le fichier et l'offset, mais ne charge rien. Au premier accès, le défaut cherche la page dans le **page cache** : si elle y est, c'est un défaut mineur (création de la PTE) ; sinon, le noyau lit la page depuis le stockage (défaut majeur) et la place dans le page cache avant de l'installer dans la table de pages. Le noyau peut aussi lire plusieurs pages voisines d'un coup (**fault-around**, **readahead**), ce qui réduit le nombre de défauts pour un accès séquentiel.

**Défaut sur shmem.** Les pages `shmem` (tmpfs, `/dev/shm`, `memfd`) sont stockées dans le page cache mais ne sont adossées à aucun fichier disque : le défaut alloue une page dans le page cache, la met à zéro et l'installe. Sous pression, ces pages peuvent être écrites dans le swap si le swap est autorisé, puis relues plus tard comme un fichier. C'est un point clé pour les secrets en mémoire (module 6).

**Ordre de grandeur et piège de lecture.** Un programme qui touche 1 Gio en pages de 4 Kio génère jusqu'à 262 144 défauts mineurs s'il n'y a ni fault-around ni THP ; avec des THP de 2 Mio, il n'en génère que 512, mais chaque défaut peut déclencher une allocation plus lourde et de la compaction. Les compteurs `pgfault`/`pgmajfault` de `/proc/vmstat` et les champs `minflt`/`majflt` de `/proc/<pid>/stat` sont **cumulatifs** : lisez toujours un delta entre deux instants. Un pic de défauts mineurs au démarrage d'un service est normal (chargement du binaire, des bibliothèques, du tas) ; des défauts majeurs continus en régime signalent un accès disque/swap non maîtrisé.

**Erreur fréquente.** Croire qu'un « page fault » est un bug ou une corruption. Le noyau utilise les page faults pour tout : démarrage d'un exécutable, allocation `malloc`, lecture de fichier mappé, copie COW, swap-in. La bonne question n'est pas « y a-t-il des défauts ? » mais « sont-ils mineurs ou majeurs, à quelle fréquence, et sur quel type de page ? ».

## P.6 Types de pages : anonyme, fichier, shmem, noyau et slab

Toute la comptabilité mémoire repose sur une distinction simple mais cruciale : **d'où vient la page et que peut-on en faire sous pression ?** Une page `malloc` ne se comporte pas comme une page de fichier, qui ne se comporte pas comme une page `/dev/shm`, qui ne se comporte pas comme un objet du noyau. Voici les familles principales.

| Type de page | Origine typique | Adossée à quoi ? | Récupérable sous pression ? | Où la voir |
|---|---|---|---|---|
| **Anonyme privée** | `malloc`/tas, pile, BSS, `mmap(MAP_PRIVATE\|MAP_ANONYMOUS)` | Swap (ou rien si pas de swap) | Oui si swap, sinon OOM | `Rss`, `AnonPages`, `memory.stat: anon` |
| **Anonyme partagée / shmem** | `mmap(MAP_SHARED\|MAP_ANONYMOUS)`, `shm_open`, tmpfs, `/dev/shm`, `memfd` | Page cache + swap | Oui via swap (tmpfs peut swapper) | `Shmem`, `Rss` des mappeurs, `memory.stat: shmem` |
| **Page cache fichier** | `read`/`write` sur fichier, `mmap` de fichier | Fichier sur stockage | Oui : page propre évincée sans I/O, page sale après writeback | `Cached`, `Buffers`, `Rss` si mappée, `memory.stat: file` |
| **Pages noyau / slab** | Structures noyau, dentry/inode, sockets, `task_struct`, buffers | Noyau | Partiellement (dentries/inodes récupérables, le reste non) | `Slab`, `SReclaimable`, `SUnreclaim`, `memory.stat: kernel` |
| **Tables de pages / piles noyau** | Traduction mémoire, appels système | Noyau | Non (sauf libération des mappings) | `PageTables`, `KernelStack`, `memory.stat: pagetables` |
| **Huge pages** | THP (2 Mio transparent) ou hugetlbfs (2 Mio/1 Gio réservés) | Selon le type de base | Comme leur type de base (hugetlb verrouillé) | `AnonHugePages`, `ShmemHugePages`, `HugePages_*` |

**Le page cache, en une phrase.** Le **page cache** est la portion de RAM où le noyau garde le contenu des fichiers (et des `shmem`) pour éviter de relire le stockage. Quand un programme lit un fichier, le noyau place les pages lues dans le page cache ; une lecture suivante les sert depuis la RAM. Quand un programme écrit, les pages modifiées deviennent **sales** (*dirty*) et doivent être écrites sur le stockage par le **writeback** avant de pouvoir être évincées proprement. Une page propre du page cache est donc « de la mémoire utilisée mais disponible » : le noyau peut l'évincer instantanément sans I/O si une application a besoin de RAM.

**Analogie pour le page cache.** Un bureau garde sur sa table les dossiers consultés récemment. S'ils ne servent plus et qu'un collègue a besoin de place, on les remet dans l'armoire (éviction d'une page propre) sans perte ; s'ils contiennent des notes nouvellement ajoutées (page sale), il faut d'abord les ranger correctement dans l'armoire (writeback) avant de libérer la table. Un classeur mis dans l'armoire n'est pas perdu, mais le relire coûte du temps.

**Un exemple chiffré pour comprendre `free`.** Serveur de 16 Gio. Vous lisez un fichier de 10 Gio une fois. Après lecture, `MemFree` est bas (disons 1 Gio), `Cached` est élevé (~10 Gio), et pourtant `MemAvailable` reste confortable (~12 Gio) : le noyau peut rendre une grande partie du cache si une application demande de la mémoire. Si maintenant une application alloue et touche 12 Gio d'anonyme sans swap, le noyau évince le cache fichier, mais la mémoire anonyme n'est pas récupérable : l'`OOM killer` peut devenir nécessaire. **Le page cache n'est pas un gaspillage, mais il ne remplace pas la mémoire anonyme quand la pression dure.**

**Pourquoi shmem est un cas à part.** Une page `shmem` (par exemple un fichier dans `/dev/shm`) ressemble à un fichier du point de vue des mappings et de l'API, mais il n'y a **pas de stockage disque derrière** : les données vivent en RAM (page cache) et, sous pression, peuvent être déplacées vers le **swap**. Deux conséquences pratiques :

- Un `df -h /dev/shm` peut afficher de l'espace disponible alors que la mémoire du ou des cgroups est saturée : la limite tmpfs et la limite cgroup ne mesurent pas la même chose.
- Une page `shmem` est **facturée au cgroup qui l'a créée/allouée en premier** (le créateur ou le premier écrivain), même si un autre cgroup la mappe ensuite. Un conteneur « consommateur » peut voir son RSS augmenter sans que son `memory.current` ne bouge, tandis que le cgroup créateur peut être tué par un OOM qu'il n'explique pas.

**Mémoire noyau et slab.** Le noyau alloue aussi de la mémoire pour ses propres objets : descripteurs de fichiers, dentries/inodes (cache des métadonnées de fichiers), sockets, structures de tâches, tables de pages, piles noyau. Une partie de ces objets est mise en cache dans des **slab caches** visibles dans `/proc/slabinfo` et `/proc/meminfo` (`Slab`, `SReclaimable`, `SUnreclaim`). Certains sont récupérables (les dentries et inodes inutilisés peuvent être libérés), d'autres non (`kmalloc` actif, connexions, structures en cours d'utilisation). En cgroup v2, une partie de cette mémoire est facturée aux cgroups (`kernel`, `slab`, `sock`, `pagetables`, `kernel_stack` dans `memory.stat`), mais toutes les allocations noyau ne sont pas attribuables. C'est pourquoi un nœud peut manquer de mémoire alors que tous les pods sont sous leur limite : la mémoire noyau non attribuée et les gros caches globaux comptent aussi.

**Erreur fréquente n°1.** Additionner `anon + file + shmem + slab` dans `memory.stat` et croire obtenir `memory.current`. En réalité, `shmem` est un sous-ensemble de `file`, et `slab`/`sock`/`pagetables`/`kernel_stack` sont déjà inclus dans `kernel`, lui-même agrégé dans `memory.current`. Nous détaillerons les règles exactes en P.10 et au module 4.

**Erreur fréquente n°2.** Croire que « supprimer un fichier » libère immédiatement le page cache ou le tmpfs correspondant. Un fichier `unlink`é mais encore ouvert garde ses pages jusqu'à la fermeture des descripteurs ; un fichier tmpfs supprimé libère ses pages quand plus personne ne le mappe ou ne l'ouvre. Les outils comme `lsof +L1` révèlent les fichiers supprimés encore ouverts.

## P.7 Processus, threads, espace d'adressage et frontière noyau/utilisateur

Un **processus** est une instance de programme en cours d'exécution. Le noyau le représente par une structure de tâche (`task_struct`), un identifiant (`PID` / `TGID`), un **espace d'adressage** (`mm_struct`) et des ressources (fichiers ouverts, signaux, cgroup, etc.). Un **thread** est une unité d'exécution qui partage l'espace d'adressage de son processus : il possède ses propres registres, sa pile utilisateur et sa pile noyau, mais il voit les mêmes variables globales, le même tas et les mêmes mappings que les autres threads du processus. Sous Linux, chaque thread est une tâche planifiable (`task_struct`) avec son propre identifiant de tâche, mais tous les threads d'un processus partagent le même `mm_struct` et le même `TGID` (le PID affiché par `ps`).

**Conséquences pour la mémoire :**

- Les threads d'un même processus ne multiplient pas les pages anonymes : ils partagent le tas et les mappings. En revanche, chaque thread ajoute une **pile utilisateur** (souvent une VMA de 8 Mio réservée, dont seules quelques pages sont résidentes) et une **pile noyau** de taille fixe (souvent 16 Kio sur x86-64). Beaucoup de threads créent donc beaucoup de VMAs, de piles et de `KernelStack`, même si le code partagé ne change pas.
- Un **cgroup mémoire** s'applique à des tâches, mais en pratique un processus et tous ses threads sont dans le même cgroup de domaine. Le mode *threaded* existe pour des cas particuliers (module 4), mais la comptabilité mémoire est conçue pour un groupe de processus, pas pour facturer chaque thread séparément.
- Après un `fork()`, le fils a un **nouveau** `mm_struct` avec des copies des tables de pages pointant d'abord vers les mêmes pages physiques (COW, section P.5). Après un `clone()` avec `CLONE_VM`, le nouveau thread partage le même espace d'adressage.

**Espace utilisateur et noyau.** Le processeur fonctionne dans deux modes de privilège :

- Le **mode utilisateur** exécute le code de l'application. Il ne peut pas accéder directement à la mémoire noyau ni exécuter les instructions privilégiées (modifier les tables de pages, désactiver les interruptions, accéder aux registres de la MMU).
- Le **mode noyau** exécute le noyau Linux lorsqu'une application fait un **appel système** (syscall), déclenche une interruption ou un page fault. Le noyau voit toute la mémoire physique et peut modifier les tables de pages.

Pour passer d'un mode à l'autre, le processeur change de niveau de privilège et saute dans un point d'entrée du noyau. Le noyau travaille ensuite dans l'espace d'adressage du processus courant (pour les appels système), mais avec des droits complets. C'est pour cela qu'un `read()` ou un `malloc()` se traduit par du code noyau qui peut allouer des pages, mettre à jour des PTE, facturer un cgroup et potentiellement bloquer le processus.

```text
+-------------------------------------------------------------+
| Espace virtuel du processus (vue utilisateur)               |
|  [code] [données] [tas] [mmap fichiers] [pile]              |
|  adresses virtuelles ; protections r/x, r/w                  |
+-------------------------------------------------------------+
| Frontière utilisateur / noyau : syscalls, page faults       |
+-------------------------------------------------------------+
| Noyau : tables de pages, VMA, page cache, slab, pilotes,     |
|         ordonnanceur, contrôleurs cgroups                    |
|  mémoire noyau : souvent non mappée dans l'espace utilisateur|
+-------------------------------------------------------------+
```

**Le conteneur n'est pas une VM.** Un conteneur est un ensemble de processus isolés par des **namespaces** (ce qu'ils voient : PID, réseau, montages, IPC, hôte, cgroup) et limités par des **cgroups** (ce qu'ils peuvent consommer). Tous les conteneurs d'un nœud partagent le même noyau Linux. Une fuite noyau, un bug de pilote, une pression sur le slab ou une limite de nœud peuvent donc affecter tous les conteneurs. Les cgroups isolent la consommation des processus utilisateur, pas l'intégrité du noyau.

**Exemple concret de lecture.** Un processus Java avec 200 threads peut avoir un RSS de 2 Gio, dont 1,5 Gio de tas partagé par tous les threads et 200 × quelques pages de piles. Un `ps` qui affiche un seul processus montrera 2 Gio ; un outil qui liste les threads séparément et additionne leurs RSS produirait un chiffre trompeur (les threads partagent le tas). Pour la mémoire d'un cgroup, on ne somme pas les RSS thread par thread : on lit `memory.current` du cgroup, qui facture chaque page une fois au bon niveau.

## P.8 Swap, reclaim, overcommit et pression

Quand la RAM disponible diminue, le noyau ne tue pas immédiatement. Il tente d'abord de **récupérer** (*reclaim*) de la mémoire. Le mot « récupérer » signifie « rendre une page physique disponible », pas nécessairement « détruire la donnée » : une page de fichier propre peut être jetée car elle existe déjà sur le disque ; une page anonyme peut être **écrite dans le swap** pour être relue plus tard ; une page sale doit d'abord être écrite par le **writeback**.

**Ordre général du reclaim.** Le noyau parcourt des listes de pages appelées **LRU** (*Least Recently Used*), séparées en actif/inactif et anonyme/fichier (`active_anon`, `inactive_anon`, `active_file`, `inactive_file`). Il évince en priorité les pages de fichier propres et froides (coût nul ou presque), puis les pages de fichier sales (après writeback), puis les pages anonymes et shmem si le swap est disponible. Les pages verrouillées (`mlock`, hugetlb) sont dans une liste **unevictable** et ne peuvent pas être récupérées. Si le reclaim ne libère pas assez de pages, le processus qui alloue peut être obligé de faire du **reclaim direct** (il attend), et en dernier recours l'**OOM killer** intervient.

**Le swap n'est pas de la RAM gratuite.** Le **swap** est un espace d'échange sur disque ou fichier (parfois un périphérique compressé comme zram). Il permet de sortir des pages anonymes de la RAM, au prix d'une I/O et d'une latence au moment du **swap-out** puis du **swap-in** (défaut majeur). Il est utile pour absorber les pages froides et éviter un OOM sur un serveur qui a beaucoup de mémoire inactive, mais il est généralement indésirable pour un service à faible latence ou une base de données. Une page shmem (`tmpfs`) peut aussi être swappée : un fichier dans `/dev/shm` « en RAM » peut donc finir sur le disque de swap sous pression, ce qui a des implications de sécurité pour les secrets (module 6).

**Paramètre `vm.swappiness`.** Ce réglage (0 à 200, souvent 60) n'est pas un interrupteur « swapper ou pas ». Il pondère la préférence relative entre récupérer de l'anonyme (via swap) et du fichier dans le reclaim. À 0, le noyau évite le swap tant que du cache fichier propre est disponible, mais peut encore swapper en cas de pression aiguë ou si le cgroup n'a plus de fichier à évincer. À l'inverse, un `swappiness` élevé ne déclenche aucun swap s'il n'y a pas de pression mémoire : le noyau ne swappe pas « pour remplir le disque ».

**zswap et zram.** **zswap** est un cache compressé placé devant le disque de swap : les pages évincées sont compressées en RAM et écrites sur le vrai swap seulement si le cache est plein. **zram** expose un périphérique bloc compressé en RAM que l'on monte comme swap : les pages ne quittent jamais la RAM, mais sous forme compressée. Les deux réduisent les I/O, mais la mémoire du pool compressé est de la mémoire noyau (ou facturée au cgroup selon la configuration) : un système peut donc manquer de mémoire avec du « swap libre » si le pool zram/zswap est saturé. En cgroup, `memory.swap.max` plafonne le swap d'un groupe ; à `0`, les pages anonymes du cgroup ne peuvent pas être swappées et l'OOM cgroup arrive plus tôt.

**Overcommit.** Le noyau peut accepter des réservations virtuelles qui dépassent la RAM physique, en pariant que les processus ne toucheront pas tout en même temps. Trois politiques existent via `vm.overcommit_memory` :

- `0` (heuristique par défaut) : accepte les demandes raisonnables et refuse les demandes extravagantes ;
- `1` (toujours) : accepte presque tout ; l'échec intervient au moment du **page fault**, où l'OOM killer peut tuer un processus ;
- `2` (strict) : plafonne l'engagement total à `CommitLimit` ; les `mmap()`/`brk()` qui dépassent échouent avec `ENOMEM`, même si la RAM est libre.

**Exemple chiffré.** Machine de 8 Gio sans swap, `overcommit_memory=0`. Un processus réserve 6 Gio avec `mmap()` : l'appel réussit souvent, mais aucune page n'est allouée. S'il touche 7 Gio, le noyau doit trouver 7 Gio de pages physiques : il évince le page cache, puis échoue et déclenche l'OOM. En mode `2` avec `CommitLimit` à 4 Gio, le `mmap()` de 6 Gio aurait échoué immédiatement avec `ENOMEM`, ce qui est plus prévisible mais casse les applications (JVM, bases de données) qui réservent de grandes zones virtuelles sans les toucher. Le risque de l'overcommit n'est donc pas le refus à l'allocation, mais la **faute différée** : le programme croit avoir réservé, puis meurt au moment où il touche la mémoire.

**PSI, la pression vue par les tâches.** L'occupation mémoire (`MemAvailable`, `memory.current`) dit combien de mémoire est utilisée ; elle ne dit pas si les tâches souffrent. La **PSI** (*Pressure Stall Information*), lue dans `/proc/pressure/memory` et `memory.pressure`, mesure le temps où des tâches sont retardées par un manque de mémoire :

- `some` : pourcentage de temps où **au moins une** tâche a été bloquée par la mémoire ;
- `full` : pourcentage de temps où **toutes** les tâches non inactives ont été bloquées.

Un système avec 90 % de RAM occupée mais `full=0` peut très bien fonctionner (beaucoup de cache récupérable). Un système avec 60 % d'occupation mais un `full` élevé souffre réellement (reclaim direct, compaction, swap). Les fenêtres `avg10`, `avg60`, `avg300` lissent le signal sur 10, 60 et 300 secondes ; `total` est un cumul en microsecondes à lire en delta.

**Erreur fréquente.** Interpréter `MemFree` bas comme une alerte. Sur un serveur sain, `MemFree` est souvent faible parce que le noyau utilise la RAM libre pour le page cache. La bonne lecture combine `MemAvailable` (ce qui peut être récupéré sans swapper), la composition (anon vs fichier vs shmem vs slab), et la PSI (les tâches attendent-elles ?).

## P.9 Comptabilité : RSS, PSS, USS et la somme des parties

Les outils comme `ps`, `top` et `smaps` affichent plusieurs tailles qu'il ne faut jamais confondre. La question à se poser avant de lire un chiffre est : **« ce chiffre compte-t-il les pages partagées, et combien de fois ? »**

| Indicateur | Définition simple | Pages partagées | Ce que cela mesure |
|---|---|---|---|
| **VmSize / VSZ** | Taille de l'espace virtuel (VMA) | Comptées dans chaque processus | Réservation virtuelle, pas la RAM |
| **RSS** (*Resident Set Size*) | Pages résidentes mappées dans le processus | Comptées **une fois par mappeur** | Ce qui est en RAM dans cet espace, partage inclus |
| **PSS** (*Proportional Set Size*) | RSS où chaque page partagée est divisée par le nombre de mappeurs | Réparties entre mappeurs | Estimation de la contribution d'un processus |
| **USS** (*Unique Set Size*) | Pages privées uniquement (ce qui disparaîtrait si le processus mourait) | Exclues | Mémoire propre au processus |
| **RssAnon / RssFile / RssShmem** | Détail du RSS par type de page | Selon le type | Composition du RSS |
| **memory.current** (cgroup) | Mémoire facturée au cgroup (anon, fichier, shmem, noyau attribué) | Facturée une fois au cgroup propriétaire | La base des limites et de l'OOM du cgroup |

**Exemple chiffré guidé.** Trois processus A, B et C mappent le **même** segment shmem de 100 Mio. Chacun possède par ailleurs 20 Mio de mémoire anonyme privée.

- **RSS de chaque processus** : 20 Mio privés + 100 Mio partagés = 120 Mio. **Somme des RSS** = 360 Mio. Or il n'y a que 100 Mio de segment partagé en RAM, pas 300.
- **PSS de chaque processus** : 20 Mio privés + 100/3 ≈ 33,3 Mio = 53,3 Mio. **Somme des PSS** = 160 Mio, soit exactement les 100 Mio partagés une fois + 3 × 20 Mio privés.
- **USS de chaque processus** : 20 Mio (le segment shmem survivrait à la mort d'un mappeur tant que d'autres le mappent).
- **Cgroup créateur du segment** : `memory.current` contient les 100 Mio une seule fois (chez le cgroup qui a alloué/écrit le segment), plus les 60 Mio d'anonyme si les trois processus sont dans ce cgroup. Si le segment a été créé par un conteneur « plateforme » et mappé par trois conteneurs applicatifs, la limite et l'OOM restent chez le créateur : les trois consommateurs voient leur RSS augmenter sans que leur `memory.current` ne bouge.

**Comment lire `smaps_rollup`.** Ce fichier agrège les statistiques de tous les mappings d'un processus sans parcourir les détails ligne par ligne (mais il coûte quand même un parcours des VMA/PTE). Exemple commenté :

```text
Rss:              448000 kB   # pages résidentes mappées : 256M anon + 128M fichier + 64M shmem
Pss:              416000 kB   # chaque page partagée divisée par le nombre de mappeurs
Shared_Clean:     131072 kB   # 128M de fichier propre partagé (page cache)
Shared_Dirty:      65536 kB   # 64M de shmem sale partagé avec un autre mappeur
Private_Clean:          0 kB   # pages privées propres (souvent peu)
Private_Dirty:    262144 kB   # 256M anonymes privés (tas, mmap privé)
Swap:                  0 kB   # pages du processus actuellement dans le swap
Locked:                0 kB   # pages verrouillées par mlock
AnonHugePages:         0 kB   # portion des pages anonymes en THP (2 Mio)
```

Règles de lecture :

- `Rss` = tout ce qui est mappé et résident dans le processus, partage compris.
- `Pss` = contribution proportionnelle ; la **somme des PSS** de tous les processus donne une bonne estimation de l'occupation physique des pages mappées (aux pages non mappées et au noyau près).
- `Private_Clean + Private_Dirty` ≈ **USS**.
- `Shared_Clean + Shared_Dirty` = pages partagées avec au moins un autre mappeur.
- `Swap` indique ce qui a été sorti de la RAM pour ce processus ; cela n'apparaît pas dans `Rss`.
- `AnonHugePages` indique la part des pages anonymes couvertes par des THP de 2 Mio ; un `Rss` de 2 Mio peut donc représenter une seule THP.

**Pourquoi `smaps` peut être coûteux.** Lire `/proc/<pid>/smaps` (pas `smaps_rollup`) parcourt chaque VMA et ses PTE, en prenant le verrou d'espace d'adressage (`mmap_lock`). Sur un processus avec des millions de pages, interroger `smaps` en boucle peut lui-même créer de la latence ou de la contention. En production, préférez `smaps_rollup` à intervalle raisonnable et gardez `smaps` détaillé pour une enquête ponctuelle.

**Erreur fréquente.** Comparer la somme des RSS de tous les processus d'un serveur avec `MemTotal`. La somme dépasse souvent la RAM physique à cause des bibliothèques partagées, du page cache mappé et des pages shmem partagées. De même, comparer le RSS d'un processus avec `memory.current` de son cgroup n'a pas de sens direct : le cgroup compte aussi le page cache non mappé, le noyau attribué et applique ses propres règles de propriété (notamment pour shmem et page cache fichier).

## P.10 cgroup v2 et lire les outils de base

Un **cgroup** (*control group*) est un groupe de processus auquel le noyau applique des **contrôleurs** (mémoire, CPU, I/O, PIDs, etc.) et dont il tient la comptabilité. En **cgroup v2**, il existe une **hiérarchie unique** montée sur `/sys/fs/cgroup` : chaque cgroup est un répertoire, ses processus sont listés dans `cgroup.procs` (et les threads dans `cgroup.threads`), et ses enfants sont des sous-répertoires. Un processus appartient à un seul cgroup à un instant donné (dans la hiérarchie), et cet emplacement détermine les limites qui s'appliquent à lui.

**Termes à distinguer :**

- **Hiérarchie** : l'arbre des cgroups, de la racine `/` aux feuilles. Les limites se cumulent le long du chemin : un enfant est soumis à la fois à ses propres limites et à celles de ses ancêtres.
- **Contrôleur** : une fonction du noyau activable par cgroup (`memory`, `cpu`, `io`, `pids`, etc.). Les contrôleurs disponibles apparaissent dans `cgroup.controllers` ; un parent rend un contrôleur disponible à ses enfants en l'activant dans son `cgroup.subtree_control`. Un contrôleur activé dans `subtree_control` ne s'applique pas nécessairement au parent lui-même : il est **distribué** aux enfants.
- **Règle « no internal processes »** : un cgroup qui distribue des contrôleurs à ses enfants (donc a des contrôleurs dans `cgroup.subtree_control`) ne doit pas contenir de processus (hors racine), sinon la répartition entre le cgroup et ses enfants serait ambiguë. Les processus doivent vivre dans des feuilles ou dans des cgroups sans contrôleurs distribués ; sinon l'écriture renvoie `EBUSY`.
- **Délégation** : donner à un service ou à un runtime le droit de créer et gérer un sous-arbre (par `chown` des fichiers de contrôle ou via systemd `Delegate=yes`), sans accès à toute la hiérarchie.
- **Limite** : valeur écrite dans un fichier de contrôle du cgroup (par exemple `memory.max`). Une limite n'est pas une réservation : elle plafonne, elle ne garantit pas la disponibilité. Les mécanismes de protection sont `memory.min`/`memory.low`.

**Schéma minimal d'une hiérarchie :**

```text
/ (racine)
├── cgroup.controllers        liste des contrôleurs disponibles
├── cgroup.subtree_control    contrôleurs activés pour les enfants
├── system.slice/
│   ├── nginx.service/        cgroup d'un service systemd
│   │   ├── cgroup.procs      PID des processus nginx
│   │   ├── memory.current
│   │   ├── memory.max
│   │   └── memory.stat
│   └── kubepods.slice/       cgroup des pods Kubernetes
│       └── kubepods-burstable.slice/
│           └── pod<uid>.slice/
│               └── cri-containerd-<id>.scope/  (limite du conteneur)
└── user.slice/
    └── user-1000.slice/
```

**Les fichiers mémoire essentiels d'un cgroup v2 :**

| Fichier | Ce qu'il dit | Piège de lecture |
|---|---|---|
| `memory.current` | Mémoire actuellement facturée au cgroup (anon + fichier + shmem + noyau attribué), **hors swap** | Ne pas comparer directement à la somme des RSS ; inclut le cache et le noyau |
| `memory.stat` | Détail par poste (`anon`, `file`, `shmem`, `kernel`, `slab`, `sock`, `pagetables`, `inactive_file`, `active_file`, etc.) | `shmem` est inclus dans `file` ; `slab`/`sock`/`pagetables` sont inclus dans `kernel` ; ne pas double-compter |
| `memory.max` | Limite dure ; au-delà, reclaim puis OOM cgroup | Peut être atteint par du page cache récupérable sans OOM immédiat ; les événements `max` peuvent s'incrémenter avant `oom` |
| `memory.high` | Seuil de throttling et de reclaim agressif | Pas d'OOM direct, mais ralentissement ; un `high` mal réglé dégrade sans alerter |
| `memory.low` / `memory.min` | Protection contre le reclaim des ancêtres (best-effort / dure) | Ne protège pas contre son propre `memory.max` ; `min` doit être réellement garantissable sur le nœud |
| `memory.swap.max` | Plafond de swap du cgroup | `0` n'interdit pas seulement le swap : cela rend l'anonyme non récupérable sous pression et rapproche l'OOM |
| `memory.events` | Compteurs d'événements (`low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill`) **agrégés avec les descendants** | Cumulatifs depuis la création ; lire en delta ; `memory.events.local` ne compte que le cgroup lui-même |
| `memory.peak` | Pic d'usage depuis la création | Peut rester marqué par un ancien pic ; à remettre à zéro si supporté et pertinent |
| `memory.pressure` | PSI du cgroup (`some`, `full`) | Lire les moyennes et les deltas, pas une valeur isolée |
| `memory.reclaim` | Écriture : demander un reclaim proactif d'un nombre d'octets (noyau 6.1+) | Best-effort, coûteux ; mesurer avant/après |

**Lire `memory.stat` sans se tromper.** Extrait typique (valeurs en octets) :

```text
anon                 314572800   # 300 Mio d'anonyme (tas, piles, mmap privés)
file                 209715200   # 200 Mio de page cache fichier, shmem inclus
shmem                 104857600   # 100 Mio de tmpfs/shmem, déjà compris dans file
kernel                41943040   # 40 Mio de noyau attribué au cgroup
slab                   5242880   # 5 Mio de slab, déjà inclus dans kernel
sock                    131072   # 128 Kio de sockets, déjà inclus dans kernel
pagetables              524288   # 512 Kio de tables de pages, déjà inclus dans kernel
inactive_file         104857600   # 100 Mio de cache fichier froid, candidat au reclaim
active_file            52428800   # 50 Mio de cache fichier actif
inactive_anon          67108864   # 64 Mio d'anonyme froid
active_anon           247463936   # ~236 Mio d'anonyme actif
file_dirty               262144   # 256 Kio sales à écrire
file_writeback                0
unevictable                   0
```

Trois règles suffisent pour 90 % des lectures :

1. **`shmem` ⊂ `file`** : additionner `anon + file + shmem` double les pages tmpfs. Le total « données » est plutôt `anon + file` (les postes `file_mapped`, `file_dirty`, etc. sont aussi des sous-ensembles de `file`).
2. **`slab`, `sock`, `pagetables`, `kernel_stack` ⊂ `kernel`** : `memory.current` agrège `anon + file + kernel` (aux arrondis et postes près) ; additionner le détail et le total double la mémoire noyau.
3. **`memory.current` n'inclut pas le swap** : l'usage total d'un cgroup pour l'anonyme est borné par `memory.max` en RAM et `memory.swap.max` pour la partie swappée. Un cgroup avec `memory.max=200M` et `memory.swap.max=0` ne peut pas garder plus de ~200 Mio d'anonyme vivant ; avec `memory.swap.max=200M`, il peut conserver 200 Mio en RAM + 200 Mio en swap (au prix d'I/O).

**Lire `free -h`.** Exemple sur une machine de 16 Gio :

```text
               total        used        free      shared  buff/cache   available
Mem:            15Gi       4.2Gi       1.1Gi       256Mi       9.7Gi       10Gi
Swap:          2.0Gi       0B          2.0Gi
```

- `total` : RAM totale vue par le noyau (`MemTotal`).
- `used` : mémoire « utilisée » par les applications et le noyau, calculée par `free` selon sa convention ; elle n'inclut pas le cache récupérable mais peut surprendre car elle diffère des compteurs internes.
- `free` : mémoire totalement libre (`MemFree`), souvent faible sur un serveur qui utilise le cache.
- `shared` : souvent proche de `Shmem` (tmpfs, IPC), donc de la mémoire réellement consommée par des pages partagées.
- `buff/cache` : `Buffers + Cached + SReclaimable` (selon les versions), dont une grande partie est récupérable, mais qui peut aussi contenir du `Shmem` et des pages sales non immédiatement libérables.
- `available` : estimation de ce qu'une nouvelle charge peut utiliser sans swapper ; **c'est l'indicateur à regarder en priorité** avec la composition et la PSI. Il est calculé par le noyau à partir de `MemFree`, d'une fraction du cache réclamable, de `SReclaimable` et de réserves (watermarks).

Un `free` avec `free` très bas et `available` confortable est normal (le cache utilise la RAM libre). Un `available` bas, un `Shmem` élevé, un `Slab` non récupérable élevé ou un `Dirty`/`Writeback` qui reste haut sont des signaux de vraie contrainte.

**Lire `/proc/meminfo`.** Les champs les plus utiles et leur signification :

| Champ | Signification | Comment l'utiliser |
|---|---|---|
| `MemTotal` | RAM utilisable par le noyau au boot | Référence de capacité |
| `MemFree` | Pages entièrement libres | Faible valeur diagnostic seule |
| `MemAvailable` | Estimation de la mémoire mobilisable sans swap | Meilleur indicateur global de marge |
| `Buffers` | Cache de métadonnées de blocs | Relativement faible aujourd'hui |
| `Cached` | Page cache fichier, **incluant généralement `Shmem`** | Ne pas confondre `Cached` et cache fichier pur |
| `Shmem` | Pages tmpfs/shmem, déjà incluses dans `Cached` | Mémoire non gratuite, swappable si swap |
| `Slab` | Mémoire des slab caches noyau | `SReclaimable` + `SUnreclaim` |
| `SReclaimable` | Part du slab récupérable (dentries/inodes) | Peut être libérée sous pression |
| `SUnreclaim` | Part du slab non récupérable | Croissance anormale = fuite/caches réseau/noeud |
| `PageTables` | Tables de pages de tous les processus | Augmente avec les mappings dispersés |
| `KernelStack` | Piles noyau des threads | Augmente avec le nombre de threads |
| `Dirty` | Pages sales en attente de writeback | Doit rester borné ; pic = stockage saturé |
| `Writeback` | Pages en cours d'écriture | Complète `Dirty` |
| `SwapCached` | Pages swap encore présentes en cache | Transitatoire |
| `Committed_AS` / `CommitLimit` | Engagement virtuel et plafond strict | Pertinent surtout en `overcommit_memory=2` |

**Scénario guidé pour relier les quatre outils.** Considérons un conteneur avec `memory.max=512M`, `memory.swap.max=0`, exécutant un service qui a 300 Mio d'anonyme vivant et lit un fichier de 1 Gio en boucle. Pendant la lecture, `memory.current` se stabilise autour de 512 Mio : environ 300 Mio d'`anon` non récupérables et environ 212 Mio de `file` récupérable. Chaque nouveau bloc lu fait dépasser `max`, le noyau évince du cache fichier (`pgscan`/`pgsteal` augmentent) et la lecture continue : **pas d'OOM**, mais du reclaim permanent et une baisse de débit. Si le service passe à 500 Mio d'anonyme, le reclaim n'a presque plus de fichier à évincer ; `memory.events` incrémente `max`, puis `oom`/`oom_kill`, et le processus meurt. La même limite de 512 Mio donne donc deux issues très différentes selon la **composition** des pages, pas seulement leur total. Reliez cela à `free` (ou à `MemAvailable` du nœud), à `memory.stat` (part anon vs file vs shmem/kernel) et à `memory.pressure` (les tâches attendent-elles ?).

**Comment trouver le cgroup d'un processus.** Trois commandes complémentaires :

```bash
cat /proc/<pid>/cgroup              # chemin logique du cgroup vu par le processus
systemd-cgls                         # arbre des cgroups et des processus
systemd-cgtop                        # consommation en temps réel par cgroup
```

Dans un conteneur, `/proc/<pid>/cgroup` peut afficher `0::/` si un **namespace de cgroup** privé virtuaise la racine : le processus voit son propre sous-arbre comme la racine. Sur l'hôte, le même processus apparaît sous `/sys/fs/cgroup/system.slice/...` ou `/sys/fs/cgroup/kubepods.slice/...`. Pour diagnostiquer, travaillez toujours avec le chemin vu par l'hôte, sinon vous risquez de lire des fichiers qui ne correspondent pas au bon cgroup.

**Erreur fréquente de diagnostic.** Lire `memory.current`, voir un chiffre proche de `memory.max`, et conclure à une fuite applicative. Il faut d'abord regarder `memory.stat` : si la majorité est `inactive_file` propre, le cgroup peut être « plein » de cache récupérable sans risque immédiat ; si la majorité est `anon` (sans swap) ou `shmem`/`kernel` non récupérable, la marge est réellement faible. Ensuite, regarder `memory.events` et `memory.pressure` pour savoir si le noyau a déjà dû lutter (reclaim, throttling, OOM). Enfin, comparer avec les limites du parent et du nœud, car un cgroup peut être tué sans avoir atteint sa propre `memory.max`.

> **À retenir absolument avant de passer au module 1**
>
> - **Adresse virtuelle ≠ adresse physique** : la MMU traduit via les tables de pages (PGD→PUD→PMD→PTE), avec le TLB comme cache.
> - **VMA = règle de mappage ; page = 4 Kio de RAM réelle** ; le page fault crée le lien à la demande (mineur, majeur, allocation, COW).
> - **Quatre familles de pages** : anonyme, fichier, shmem, noyau/slab. Leur récupérabilité et leur propriétaire cgroup diffèrent.
> - **RSS surestime le partage ; PSS le répartit ; USS isole le privé ; `memory.current` est une autre comptabilité** (cgroup, cache et noyau inclus).
> - **`free` : regarder `available` et la composition**, pas `free` seul ; **PSI** dit si les tâches souffrent.
> - **cgroup v2** : hiérarchie unique, contrôleurs distribués via `subtree_control`, pas de processus internes, `max` plafonne, `high` ralentit, `low/min` protègent, `swap.max` borne le swap.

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

## 1.4 TP 1 — Mesurer et attribuer la mémoire d'un processus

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

# Module 2 — Page cache, mmap, writeback et swap

> **Objectifs**
>
> - Comprendre le cycle de vie d'une page dans le page cache : lecture, readahead, dirty, writeback, reclaim, éviction.
> - Choisir entre `read`/`write`, `mmap`, `O_DIRECT`, `io_uring` et leurs implications mémoire.
> - Utiliser `madvise`, `posix_fadvise`, `MADV_PAGEOUT`, `MADV_FREE`, `MAP_POPULATE`, `mlock` à bon escient.
> - Comprendre swap, zswap/zram, `swappiness`, la pression (PSI) et les pièges de `/proc/sys/vm/drop_caches`.
> - Réaliser le TP 2 : comparer `mmap` et `read`, observer le page cache et le reclaim sous pression.

**Durée** : 4 h · **Prérequis** : Module 1 · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module reprend les notions du chapitre 0 (P.3, P.5, P.6, P.8, P.9) et du module 1. Avant de commencer, vérifiez que vous savez définir :

- **Page propre / page sale** (*clean* / *dirty*) : une page propre correspond exactement au contenu du stockage et peut être évincée sans écriture ; une page sale a été modifiée en RAM et doit être écrite par le **writeback** avant d'être libérée proprement.
- **Page cache** : pages de fichiers (et de shmem) conservées en RAM par le noyau ; elle est récupérable, mais son éviction d'une page sale ou d'une page mappée a un coût.
- **Read-ahead** : lecture anticipée de pages voisines d'un fichier par le noyau, pour transformer des défauts majeurs en défauts mineurs lors d'un accès séquentiel.
- **`mmap`** : crée une VMA qui projette un fichier (ou de l'anonyme) dans l'espace virtuel ; aucune page n'est lue au moment de l'appel, tout se passe aux **page faults** (mineurs si la page est déjà dans le page cache, majeurs sinon).
- **Dirty writeback** : mécanisme asynchrone (threads flusher) qui écrit les pages sales sur le stockage ; les seuils `dirty_*` déterminent quand il démarre et quand les écrivains sont ralentis.
- **LRU** : listes `active`/`inactive`, séparées pour l'anonyme et le fichier, qui ordonnent les pages candidates au reclaim ; le bit *referenced* promeut une page chaude.
- **Swap** : espace disque/fichier où le noyau écrit les pages anonymes ou shmem pour libérer de la RAM ; le retour en mémoire coûte un défaut majeur.
- **PSI** : temps perdu par les tâches à attendre la mémoire (`some`/`full`) ; mesure la pression réelle, contrairement à un simple pourcentage d'occupation.
- **`madvise` / `posix_fadvise`** : **indices** donnés au noyau sur l'usage futur d'une plage mémoire ou d'un fichier ; ce ne sont pas des ordres absolus, et leurs effets diffèrent selon que le mapping est anonyme privé, fichier ou shmem.

Si ces définitions sont floues, relisez P.6 (types de pages, page cache) et P.8 (reclaim, swap, PSI) du chapitre 0 : le module 2 les applique à des cas concrets et chiffrés.

Le **page cache** est la mémoire que le noyau consacre aux fichiers : quand un programme lit un fichier, le noyau garde les pages lues pour servir les accès suivants sans repasser par le disque. Ce cache n'est pas « perdu » : une page propre peut être évincée immédiatement si de la mémoire est nécessaire, tandis qu'une page **dirty** (modifiée en mémoire) doit d'abord être écrite sur le stockage par le **writeback**. C'est pourquoi `fsync` et les politiques de writeback ont un coût direct sur la latence et la durabilité.

`read`/`write` passent par le page cache et copient les données entre l'espace noyau et l'espace utilisateur. `mmap` mappe directement les pages du fichier dans l'espace du processus : il évite une copie, mais il expose le programme aux défauts de page, au writeback et aux signaux `SIGBUS` si le fichier est tronqué. `O_DIRECT` contourne le page cache et impose des contraintes d'alignement ; `io_uring` permet de soumettre plusieurs I/O de façon asynchrone. Aucun mode n'est universellement meilleur : tout dépend de la taille des accès, du partage et de la latence acceptable.

Quand la RAM manque, le noyau récupère d'abord les pages propres, puis peut écrire les pages anonymes dans le **swap** ou les compresser avec **zswap**/**zram**. Ces mécanismes évitent l'OOM mais ajoutent de la latence et de la pression ; la **PSI** (*pressure stall information*) mesure le temps perdu à attendre la mémoire, ce qui est souvent plus parlant qu'un taux d'occupation. Le module apprend à lire ces signaux sans confondre cache utile, mémoire récupérable et fuite réelle.

## 2.1 Le cycle de vie d'une page de fichier

Quand un processus lit un fichier, le noyau tente de servir la demande depuis le **page cache**. S'il manque des pages, il déclenche des lectures (et souvent un **readahead** prédictif). Les pages lues deviennent propres (*clean*) ; une écriture via `write` ou `mmap` les marque *dirty*. Le noyau les écrit sur le stockage selon des seuils (`dirty_background_ratio`, `dirty_ratio`, `dirty_bytes`, `dirty_background_bytes`, `dirty_expire_centisecs`, `dirty_writeback_centisecs`) par les threads de writeback (flusher) et les filesystems. Une fois écrites, les pages restent dans le cache jusqu'à ce qu'elles soient évincées (**reclaim**) ou que le fichier soit tronqué.

**Reclaim** : sous pression mémoire, le noyau récupère d'abord les pages propres (cache fichier) sans I/O ; les pages anonymes nécessitent du swap (ou de la compression zswap/zram) ; les pages shmem suivent le même chemin que l'anonyme (swap) ; les pages sales doivent être écrites avant d'être libérées. Si aucune page récupérable ne suffit, le noyau peut déclencher compaction, reclaim direct, puis OOM.

Le paramètre `vm.vfs_cache_pressure` influence la tendance à récupérer les caches de métadonnées (dentry/inode) ; `vm.swappiness` (0-200, défaut souvent 60) module la propension à swapper l'anonyme par rapport au cache fichier. Un `swappiness` à 0 ne interdit pas totalement le swap (reclaim d'urgence), et un `swappiness` élevé ne force pas le swap s'il n'y a pas de pression.

**Outils de lecture** :

```bash
free -h
grep -E 'Buffers|Cached|SwapCached|Dirty|Writeback|Shmem|MemAvailable' /proc/meminfo
cat /proc/sys/vm/dirty_ratio /proc/sys/vm/dirty_background_ratio
cat /proc/vmstat | grep -E 'pgpgin|pgpgout|nr_dirty|nr_writeback|nr_file_pages|pgscan|pgsteal|pgmajfault'
vmtouch /some/dir 2>/dev/null || true
```

**Lecture pas à pas des outils de lecture.**

- `free -h` : `buff/cache` donne une vue globale du cache, mais il mélange `Buffers`, `Cached` (dont `Shmem`) et `SReclaimable`. Ne l'utilisez pas seul pour juger si un fichier est en cache : regardez les champs détaillés.
- `grep -E 'Buffers|Cached|SwapCached|Dirty|Writeback|Shmem|MemAvailable' /proc/meminfo` : `Buffers` = métadonnées de blocs (aujourd'hui souvent faible) ; `Cached` = page cache fichier (incluant généralement `Shmem`) ; `SwapCached` = pages de swap encore référencées en RAM ; `Dirty` = pages modifiées non encore écrites ; `Writeback` = pages en cours d'écriture ; `Shmem` = tmpfs/shmem déjà dans `Cached` ; `MemAvailable` = marge mobilisable sans swapper. Piège : `Dirty` + `Writeback` ne sont pas deux populations disjointes à la lecture (une page en cours de writeback a été comptée dans `Dirty` au moment de l'écriture) ; lisez les tendances sur une fenêtre.
- `cat /proc/sys/vm/dirty_ratio /proc/sys/vm/dirty_background_ratio` : `dirty_background_ratio` est le seuil (% de la RAM) au-delà duquel le writeback asynchrone démarre ; `dirty_ratio` est le seuil au-delà duquel les processus écrivains sont bloqués/ralentis dans `balance_dirty_pages()` jusqu'à ce que le stockage rattrape. Piège : ces valeurs sont des pourcentages de la mémoire du **nœud** (ou du cgroup selon le contexte) et les variantes `dirty_bytes`/`dirty_background_bytes` les remplacent si définies.
- `cat /proc/vmstat | grep ...` : `pgpgin`/`pgpgout` comptent les pages lues/écrites depuis/vers le stockage (cumulatif, en pages de 4 Kio, pas en octets) ; `nr_dirty`/`nr_writeback`/`nr_file_pages` sont des **jauges** instantanées ; `pgscan`/`pgsteal` comptent le scan et le vol de pages par le reclaim ; `pgmajfault` les défauts majeurs (I/O). Piège : les cumulatifs doivent être lus en delta ; une jauge peut être élevée ponctuellement sans anomalie.
- `vmtouch /some/dir` : outil externe qui interroge `mincore()` pour afficher quelles pages d'un fichier sont résidentes dans le page cache. S'il n'est pas installé, `|| true` masque l'échec ; utilisez `mincore()` dans un petit programme (comme le TP) ou `fincore`/`vmtouch` si disponible. Piège : la résidence peut changer immédiatement après la mesure sous pression.

`Buffers` correspond aux métadonnées de blocs (relativement faible aujourd'hui), `Cached` au page cache (incluant parfois shmem) ; `Dirty` et `Writeback` doivent rester bornés : des pages sales trop nombreuses augmentent la latence des écritures et le risque de blocage au writeback. En réseau et bases de données, des écritures synchrones (`fsync`, `O_SYNC`) sont coûteuses ; il faut les regrouper et les sortir du hot path quand c'est possible.

**Pages sales et pic de latence** : une écriture `mmap` ou `write` n'est pas immédiatement sur disque ; un `fsync` attend l'écriture. Un gros travail d'écriture peut saturer le stockage et créer des `allocstall` ou des `D`-states. Pour un service sensible, limitez le débit d'écriture, dimensionnez les dirty ratios, surveillez `Dirty`, `Writeback`, PSI I/O et la latence disque.

**Mécanique interne du page cache.** Chaque fichier ouvert possède un `address_space` dont l'index (une xarray, anciennement un radix tree) associe un numéro de page de fichier à un folio résident en RAM. Une lecture `read()` copie depuis ce folio vers le buffer utilisateur ; une lecture `mmap` mappe directement le folio dans les tables de pages du processus. En cas de défaut sur une page absente, `filemap_fault()` ou le chemin `read()` appelle le système de fichiers pour lire la page depuis le stockage, l'insère dans l'xarray, puis la déverrouille. Le **readahead** ne lit pas une page isolée : le noyau détecte un motif séquentiel, agrandit une fenêtre (souvent jusqu'à 128 Kio ou plus selon le fichier et le `ra_pages` du block device) et soumet les lectures en un seul lot. Un accès aléatoire déclaré (`MADV_RANDOM`, `POSIX_FADV_RANDOM`) coupe cette anticipation, ce qui évite de lire et de facturer en cache des pages inutiles.

**Cycle de vie pas à pas, avec les états et les compteurs associés.** Pour une page de fichier de 4 Kio, le trajet complet ressemble à ceci :

```text
[absent du cache]
      |  1. read() ou défaut mmap -> I/O disque
      v
[en page cache, propre, inactive]   Cached↑, pgpgin↑, défaut majeur
      |  2. relecture -> accès servi depuis la RAM, bit referenced
      v
[en page cache, propre, active]     Cached stable, pas de pgpgin, défaut mineur
      |  3. write() ou mmap MAP_SHARED modifié -> page sale
      v
[en page cache, sale, LRU]          Dirty↑, nr_dirty↑
      |  4. writeback (seuil ou fsync) -> I/O d'écriture
      v
[en page cache, en cours d'écriture] Writeback↑, Dirty commence à baisser
      |  5. I/O terminée
      v
[en page cache, propre]             Writeback↓, Dirty↓, pgpgout↑
      |  6. reclaim sous pression -> éviction sans I/O
      v
[absent du cache]                   Cached↓, pgsteal↑
      |  7. nouvel accès plus tard -> défaut majeur, refault
      v
[en page cache, propre]             pgmajfault↑, workingset_refault↑
```

| Étape | Ce qui déclenche le passage | Ce que vous observez | Piège d'interprétation |
|---|---|---|---|
| 1 | Lecture d'une page absente (`read`, `pread`, défaut `mmap`) | `pgmajfault` et `pgpgin` augmentent, `Cached` monte en delta | Une lecture à froid n'est pas une fuite mémoire : c'est du cache |
| 2 | Nouvel accès à la page déjà en cache | `minflt` pour `mmap`, pas de `pgpgin`; la page est promue | `Cached` élevé est sain tant que `MemAvailable` reste confortable |
| 3 | `write()` ou écriture dans un mapping `MAP_SHARED` | `Dirty`/`nr_dirty` montent, `Cached` ne change pas | `write()` a rendu avant l'écriture disque : ce n'est pas encore durable |
| 4 | Dépassement de `dirty_background_ratio` ou `fsync`/`msync` | `Writeback` monte, les flushers écrivent | Un `Dirty` qui reste haut avec `Writeback` bas = disque trop lent |
| 5 | Fin de l'I/O de writeback | `Dirty` et `Writeback` redescendent, `pgpgout` augmente | Une page propre reste en cache : elle n'est pas « libérée » tout de suite |
| 6 | Pression mémoire ou `posix_fadvise(DONTNEED)` | `pgscan`/`pgsteal` augmentent, `Cached` baisse | Une page mappée par un processus peut rester résidente jusqu'à ce qu'il la libère |
| 7 | Nouvel accès après éviction | Nouveau défaut majeur, `workingset_refault` si la page était récemment utilisée | Beaucoup de refaults = working set plus grand que la mémoire disponible |

**Pourquoi c'est important.** Le même chiffre `Cached` peut signifier « le serveur a chaud » ou « le serveur va swapper » selon la pression et la composition. De même, une page sale n'est pas libérable sans I/O : sous `memory.max`, un cgroup peut être bloqué en reclaim alors que son cache paraît abondant. Enfin, une page évincée puis immédiatement relue génère un défaut majeur et un refault : c'est le signe que le cache ne sert plus à rien parce qu'il est trop petit pour le working set.

**Erreur fréquente.** Lire `Cached` comme « mémoire disponible » et conclure qu'un serveur avec `free` bas est en détresse, ou inversement lire `Cached` comme « mémoire perdue ». La bonne lecture est ternaire : `Cached` propre et non mappé ≈ récupérable ; `Cached` sale ≈ récupérable après writeback (donc dépend du disque) ; `Shmem` dans `Cached` ≈ récupérable seulement via swap. **Lien avec le diagnostic réel** : avant d'augmenter une limite, regardez si le cgroup est bloqué sur du `file_dirty`, du `shmem` ou de l'`anon`, et comparez `pgscan`/`pgsteal` sur une fenêtre. Un ratio `pgsteal/pgscan` élevé avec beaucoup de `file` est souvent un fonctionnement normal du cache sous limite, pas une fuite.

Les folios nouvellement introduits sont placés sur la liste LRU **inactive**. Un accès ultérieur marque le bit *referenced* (`mark_page_accessed()`) ; lors du passage du scanner de reclaim, les pages référencées sont promues vers la liste **active**, les autres sont candidates à l'éviction. C'est le même mécanisme à deux mains qui gère l'anonyme et le fichier, avec des listes séparées (`active_anon`, `inactive_anon`, `active_file`, `inactive_file`). Un folio de fichier propre et non mappé est le candidat idéal : il suffit de retirer son entrée de l'xarray et de rendre sa page au buddy allocator, sans aucune I/O. Un folio sale doit d'abord passer par le writeback ; un folio anonyme doit d'abord être écrit en swap (ou compressé) pour être libéré. C'est pourquoi le mélange « beaucoup d'écritures + pression mémoire » est bien plus dangereux que « beaucoup de lectures + pression mémoire ».

**Le writeback n'est pas une écriture immédiate.** `write()` copie les octets dans le page cache et marque le folio sale, puis retourne. Les threads de writeback (`kworker` de chaque block device) écrivent en arrière-plan dès que le volume sale dépasse `dirty_background_ratio` (ou `dirty_background_bytes`). Le seuil `dirty_ratio` est différent : lorsqu'il est franchi, ce sont les processus eux-mêmes qui sont ralentis dans `balance_dirty_pages()` jusqu'à ce que le disque rattrape. Sur une machine de 32 Gio avec `dirty_ratio=20`, le plafond global est de 6,4 Gio ; si un service écrit à 1 Gio/s sur un stockage qui encaisse 200 Mio/s, `Dirty` monte pendant environ 8 secondes, puis les écrivains sont bridés à la vitesse du disque et leur latence explose. Un `fsync()` dans ce contexte attend que *ses* pages et les métadonnées soient sur le support, ce qui peut prendre des centaines de millisecondes voire plus. `dirty_expire_centisecs` borne l'âge des pages avant écriture forcée, et `dirty_writeback_centisecs` la fréquence de réveil des flushers : ce sont des bornes de fraîcheur, pas des garanties de débit.

**Lire les compteurs sans se tromper.** Un relevé de `/proc/meminfo` et `/proc/vmstat` pendant une lecture massive peut ressembler à ceci :

```text
Cached:       20971520 kB   # ~20 Gio de page cache, dont une partie en attente de reclaim
Dirty:          524288 kB   # 512 Mio sales, pas encore écrits
Writeback:      131072 kB   # 128 Mio en cours d'écriture vers le stockage
# vmstat :
pgpgin       5242880        # pages lues depuis le stockage (cumulatif, 4 Kio par page)
pgpgout      1310720        # pages écrites
nr_file_pages 5242880       # nombre de pages de fichier en cache (ici 20 Gio / 4 Kio)
nr_dirty       131072       # pages sales
pgscan       2621440        # pages examinées par le reclaim
pgsteal       524288        # pages effectivement récupérées
```

**Lecture pas à pas du relevé.**

1. `Cached` (20 Gio) et `nr_file_pages` (5 242 880 pages × 4 Kio = 20 Gio) décrivent la même réalité sous deux formes : l'un en Kio dans `meminfo`, l'autre en nombre de pages dans `vmstat`. C'est un bon moyen de vérifier que vous ne confondez pas Kio et pages.
2. `Dirty` (512 Mio) et `nr_dirty` (131 072 pages × 4 Kio = 512 Mio) concordent : il y a 512 Mio de données modifiées en attente d'écriture. `Writeback` (128 Mio) indique qu'une partie est déjà en cours d'envoi vers le stockage. Si `Dirty` reste élevé et `Writeback` faible, le débit d'écriture applicatif dépasse la capacité du disque : le writeback n'arrive pas à suivre, et un `fsync` ou un franchissement de `dirty_ratio` va faire exploser la latence.
3. `pgscan` (2 621 440 pages examinées, soit ~10 Gio) et `pgsteal` (524 288 pages récupérées, soit ~2 Gio) donnent un ratio de réussite d'environ 20 %. Si ce ratio s'effondre (beaucoup de scan, peu de vol), le noyau tourne à vide sur des pages non récupérables ou immédiatement rechargées ; c'est le signe d'un **thrashing** ou d'un working set trop grand pour la mémoire disponible.
4. `pgpgin`/`pgpgout` sont des cumuls depuis le boot : 5 242 880 pages lues = 20 Gio lus au total depuis le démarrage, pas « 20 Gio en ce moment ». Seule leur **variation** sur une fenêtre (par exemple 10 s) a un sens pour le diagnostic.
5. Le lien avec le TP : après un `drop_caches` (test uniquement), `Cached` et `nr_file_pages` chutent, `pgmajfault` augmente fortement lors de la relecture, et `pgpgin` progresse vite. Après une écriture massive, `Dirty` monte, puis `Writeback` monte pendant que `Dirty` redescend, puis les deux reviennent à un niveau de repos : vous devez reconnaître cette séquence temporelle plutôt que lire une valeur isolée.

`pgscan`/`pgsteal` qui augmentent sans que `MemAvailable` remonte signalent un thrashing : le noyau parcourt les LRU et ne trouve presque rien à libérer, ou les pages récupérées sont immédiatement rechargées (voir `workingset_refault` au Module 5). Un `nr_dirty` élevé avec `Writeback` faible indique un débit d'écriture supérieur à la capacité du stockage, pas un bug du noyau. Toujours lire ces compteurs en delta sur une fenêtre, jamais comme des valeurs absolues : `pgpgin` est un cumul depuis le boot.

**Fichiers supprimés mais ouverts** : un `unlink` ne libère pas les pages/blocs tant qu'un descripteur est ouvert ; `lsof +L1` révèle ces fichiers, cause classique de saturation disque ou de mémoire (tmpfs). Un processus qui écrit dans un fichier supprimé peut aussi maintenir des pages sales.

## 2.2 `read`/`write`, `mmap`, `O_DIRECT`, `io_uring`

| Approche | Coût | Avantages | Inconvénients |
|---|---|---|---|
| `read`/`write` | Copie noyau ↔ utilisateur, appels système | Simple, sûr, compatible | Copies, syscalls, pas de mappage direct |
| `mmap` fichier | Défauts de page, TLB, pas de copie | Accès direct, partage entre processus, code plus simple pour grands fichiers | Gestion des défauts, pas de contrôle explicite de l'I/O, page cache récupérable, `msync` pour la persistance, pièges de SIGBUS si le fichier est tronqué |
| `O_DIRECT` | I/O directe, alignements stricts (512/4K) | Évite le page cache, contrôle de la persistance | Pas de cache, complexité, performances variables selon FS/disque |
| `io_uring` | Soumission/complétion asynchrones | Nombreuses I/O sans threads, polling possible | Complexité, version noyau, sécurité (`io_uring_disabled`), débogage |
| `splice`/`sendfile` | Zéro copie entre fichiers/sockets | Efficace pour proxy/fichiers | Cas d'usage spécifiques |

**Lecture pas à pas du tableau — ce que chaque ligne implique en mémoire.**

- `read`/`write` : le noyau lit/écrit dans le **page cache** puis copie entre la page du cache et votre buffer utilisateur. Vous payez donc une copie mémoire (souvent ~2 Gio de copies pour lire 1 Gio) et des appels système, mais vous gardez le contrôle du rythme et du buffer, et vous ne créez pas de VMA persistante. C'est le choix par défaut pour un flux séquentiel ponctuel.
- `mmap` fichier : au premier accès à chaque page, un **page fault** installe la PTE ; si la page est déjà dans le page cache, le coût est celui d'un défaut mineur ; sinon, I/O et défaut majeur. Vous supprimez la copie noyau→utilisateur, mais vous multipliez les défauts de page et vous devez gérer le cycle de vie du mapping (`munmap`, `msync`, `SIGBUS` si le fichier est tronqué). Le partage entre processus est naturel : tous mappent les mêmes pages physiques du page cache.
- `O_DIRECT` : la lecture/écriture contourne le page cache et va (presque) directement du stockage vers le buffer utilisateur. Il faut des tailles, offsets et adresses alignés sur le bloc (512 ou 4 Kio) et le système de fichiers doit le supporter ; en contrepartie, vous maîtrisez le cache applicatif, mais vous perdez le read-ahead et le partage du cache. Piège : `O_DIRECT` ne garantit pas la persistance sans `fsync`/`fdatasync` et n'élimine pas la mémoire des buffers temporaires.
- `io_uring` : les anneaux de soumission/complétion (SQ/CQ) et les buffers enregistrés vivent en mémoire partagée avec le noyau ; les buffers épinglés comptent dans la mémoire du processus et peuvent être limités par `RLIMIT_MEMLOCK`. Utile pour beaucoup d'I/O asynchrones (bases de données, réseau), mais complexe à déboguer et soumis aux restrictions de sécurité (`kernel.io_uring_disabled`).
- `splice`/`sendfile` : déplacent des données entre descripteurs sans copier dans l'espace utilisateur (copie noyau à noyau ou vers socket). Intéressant pour un proxy ou l'envoi de fichier, mais ne résout pas la pression mémoire : les pages de fichier restent dans le page cache et le socket a ses propres buffers.

`mmap` n'est pas « plus rapide » par principe : il déplace le coût vers les défauts de page et la gestion du cache. Pour une lecture séquentielle unique d'un gros fichier, `read` avec un buffer réutilisé peut être plus simple et aussi rapide. Pour un accès aléatoire répété à des pages chaudes, `mmap` évite les copies. Pour un service qui doit lire des fichiers de configuration au démarrage, préchargez et verrouillez (`MAP_POPULATE`, `mlock`).

**`msync`** : pour un mapping `MAP_SHARED`, `msync(MS_SYNC)` force l'écriture ; sans lui, la persistance n'est pas garantie (le noyau écrira plus tard). `MAP_PRIVATE` ne propage pas les écritures au fichier. `mmap` peut recevoir `SIGBUS` si le fichier est tronqué ou si l'I/O échoue ; gérez ce cas.

**`MAP_SHARED` contre `MAP_PRIVATE` : ce que voit l'autre processus.** Pour un fichier mappé, le choix n'est pas anodin :

- Avec `MAP_SHARED`, les écritures passent par les pages du page cache : un second processus qui mappe le même fichier voit les modifications (après écriture), et le contenu finit par être écrit sur le stockage via writeback/`msync`. C'est un mécanisme de communication et de persistance entre processus, avec le risque de pages sales et de contenu incohérent entre processus si vous n'utilisez pas de synchronisation explicite.
- Avec `MAP_PRIVATE`, les lectures partagent les pages du page cache tant que personne n'écrit. À la première écriture d'une page, le noyau déclenche un **COW** : il copie la page dans une page anonyme privée au processus. Les modifications ne sont **jamais** écrites dans le fichier, et les autres mappeurs ne les voient pas. C'est le mode à utiliser pour lire un fichier en lecture seule ou pour créer une copie modifiable éphémère.
- Pour un mapping `MAP_SHARED|MAP_ANONYMOUS` ou `shm_open`, il n'y a pas de fichier disque derrière : les pages sont du **shmem** (tmpfs), partagées entre processus et comptées dans le cgroup créateur. `MAP_PRIVATE|MAP_ANONYMOUS` est le tas classique, purement privé et swappable.

**Pas à pas d'un `read()` et d'un `mmap` sur le même fichier chaud.** Prenons un fichier de 1 Mio déjà présent dans le page cache et lisons-le une fois :

1. `read(fd, buf, 1 Mi)` : le noyau cherche les pages dans l'`address_space` du fichier. Elles sont là : aucune I/O. Il copie 1 Mio depuis les pages du cache vers votre `buf` (une copie mémoire), retourne `1048576`, et marque les pages comme récemment utilisées. Coût : un appel système et une copie, pas de défaut de page pour ce processus.
2. `mmap(NULL, 1 Mi, PROT_READ, MAP_PRIVATE, fd, 0)` : le noyau crée une VMA qui référence le fichier et l'offset, sans lire les pages. Aucun `RSS` n'apparaît encore.
3. Accès à `m[0]`, puis `m[4096]`, etc. : chaque premier accès à une page déclenche un défaut mineur (la page est déjà en cache), le noyau installe la PTE et retourne. Le processeur lit directement la page du cache, sans copie. Si l'accès est séquentiel, le *fault-around* peut mapper plusieurs PTE voisines d'un coup ; si le fichier était froid, le premier accès paierait un défaut majeur et un readahead.

**Choisir en quatre questions.** (1) Le fichier sera-t-il lu une seule fois et séquentiellement ? → `read` avec un buffer réutilisé est simple et suffisant. (2) Va-t-il être relu souvent ou accédé aléatoirement avec des pages chaudes ? → `mmap` évite les copies, à condition de gérer les défauts de page et le cycle de vie du mapping. (3) Plusieurs processus doivent-ils partager les mêmes pages ou écrire dans le fichier ? → `MAP_SHARED` (en acceptant la cohérence et le writeback). (4) Faut-il un cache applicatif hors page cache ou des I/O asynchrones massives ? → `O_DIRECT` ou `io_uring`, en mesurant la complexité ajoutée. **Erreur fréquente** : choisir `mmap` uniquement pour « éviter une copie » sans mesurer les défauts de page et le coût de gestion des VMA ; sur une lecture séquentielle unique, `read` peut être plus rapide et plus simple. **Lien diagnostic** : un pic de `minflt`/`majflt` avec un `RSS` qui monte sur un mapping fichier n'est pas une fuite ; c'est le remplissage du mapping. En revanche, un `SIGBUS` ou un `Dirty` qui persiste après un `msync` mérite une enquête sur le fichier tronqué ou le stockage.

**Mécanique d'un défaut `mmap` et ordre de grandeur.** Au moment de `mmap()`, le noyau crée une VMA et enregistre `vm_file` et `vm_pgoff` ; aucune page n'est chargée, à moins de demander `MAP_POPULATE`. Au premier accès, le `#PF` entre dans `filemap_fault()` : recherche du folio dans l'`address_space`, lecture s'il est absent, puis installation de la PTE. Le noyau pratique aussi le **fault-around** : pour un défaut sur un fichier, il peut mapper d'un coup les PTE voisines déjà présentes dans le page cache (souvent jusqu'à une fenêtre de 16 pages, soit 64 Kio en 4 Kio), ce qui réduit mécaniquement le nombre de défauts mineurs. Voici la comparaison pour lire 1 Gio séquentiellement depuis un fichier déjà en cache :

```text
read() avec buffer de 1 Mio      : 1024 appels syscall, ~2 Gio de copies mémoire (noyau -> utilisateur)
mmap() + parcours octet par octet: 262 144 défauts mineurs si aucune agrégation (1 Gio / 4 Kio)
                                 : ~16 384 à ~262 144 selon le fault-around et les THP
coût typique d'un défaut mineur  : ~0,5 à 2 µs (parcours VMA, PTE, TLB)
coût d'un défaut majeur          : latence de l'I/O, souvent > 100 µs sur SSD, millisecondes sur disque
tables de pages pour 1 Gio       : 512 tables PTE de 4 Kio = 2 Mio, plus les niveaux supérieurs
```

Le `mmap` supprime les copies mais transforme chaque accès en potentiel défaut ; le `read` fait des copies mais contrôle l'I/O par lots. Sur un fichier déjà chaud, les deux approches peuvent converger ; sur un fichier froid, le readahead de `read` ou de `mmap` fait la différence. Il faut mesurer avec `perf stat` ou `getrusage()` (`ru_minflt`, `ru_majflt`) plutôt que supposer qu'un mapping est toujours plus rapide.

**Détail de `madvise` et `posix_fadvise`.** Le contrat n'est pas uniforme. Sur une VMA **anonyme privée**, `MADV_DONTNEED` retire les PTE et rend les pages au buddy allocator immédiatement ; la prochaine lecture réinstallera une page zéro. C'est une vraie libération, synchrone et visible dans `RSS`. Sur un **fichier mappé**, `MADV_DONTNEED` ne supprime pas les pages du page cache : il retire seulement les PTE du processus, ce qui baisse son RSS mais laisse la page disponible pour les autres processus et pour un remappage immédiat. `MADV_FREE` est plus subtil : le noyau marque la page comme paresseusement libérable (`PageLazyFree`). Tant qu'elle n'est pas récupérée, une lecture voit toujours l'ancienne valeur et une écriture annule simplement le marquage ; sous pression, elle peut disparaître et la prochaine lecture verra zéro. C'est adapté à un cache applicatif dont la perte est acceptable, dangereux pour une structure dont on attend la persistance.

`posix_fadvise(fd, off, len, POSIX_FADV_DONTNEED)` s'applique au fichier, pas à un mapping : il demande l'éviction des pages propres de la plage, sans invalider les PTE d'autres processus (le noyau les retirera si nécessaire). Pour un batch qui lit 50 Gio une seule fois, appeler `posix_fadvise` par blocs après traitement évite de remplacer le working set chaud des autres services par des pages qui ne seront jamais relues. En revanche, `MADV_WILLNEED` et `POSIX_FADV_WILLNEED` sont des indices de prélecture : ils déclenchent les I/O, mais ne garantissent ni que les pages resteront en cache, ni que l'I/O sera terminée avant l'appel suivant.

**`madvise`** (principaux modes) :

- `MADV_SEQUENTIAL`, `MADV_RANDOM` : indice sur le motif d'accès (readahead).
- `MADV_WILLNEED` : déclencher la lecture anticipée.
- `MADV_DONTNEED` : pour un mapping privé anonyme, libérer les pages (retour à zéro au prochain accès) ; pour un fichier, réduire la résidence (les pages restent en cache) ; coûteux s'il est utilisé en boucle sur du chaud.
- `MADV_FREE` : marquer les pages anonymes comme libérables paresseusement sous pression (sans garantie immédiate) ; utile pour des caches applicatifs, mais le contenu peut disparaître.
- `MADV_PAGEOUT` : demander le reclaim (swap) de pages anonymes/fichier ; à utiliser avec prudence (coûteux, peut réveiller de la latence).
- `MADV_HUGEPAGE`/`MADV_NOHUGEPAGE` : voir Module 3.
- `MADV_DONTFORK`/`MADV_DOFORK`, `MADV_UNMERGEABLE` : contrôle du fork/KSM.

**`posix_fadvise`** : `POSIX_FADV_WILLNEED` (prélecture), `POSIX_FADV_DONTNEED` (libérer le cache d'un fichier après usage), `POSIX_FADV_SEQUENTIAL`, `POSIX_FADV_RANDOM`. Pour les sauvegardes/lectures massives qui ne seront pas relues, `DONTNEED` évite de polluer le cache et d'évincer les données chaudes des autres services ; c'est souvent plus utile que `drop_caches`.

**`io_uring` et mémoire** : les buffers et anneaux SQ/CQ sont en mémoire partagée avec le noyau ; pour les opérations I/O, le noyau peut épingler les pages des buffers (`io_uring` registered buffers) et les compter. Un usage massif de buffers enregistrés ou de files profondes consomme de la mémoire non anon et peut être limité par `RLIMIT_MEMLOCK` ou les paramètres du noyau. Vérifiez la configuration et les compteurs de votre pile.

## 2.3 Swap, zswap, zram et pression

**Swap** : espace d'échange sur disque ou fichier. Il permet de récupérer des pages anonymes sous pression, au prix d'I/O et de latence. Les pages shmem (tmpfs) peuvent aussi être swappées, ce qui surprend parfois : un `/dev/shm` « en RAM » peut être écrit sur swap en cas de pression, et son contenu reste accessible. Le swap n'est pas toujours un ennemi : dans un système avec beaucoup de mémoire froide, il évite l'OOM ; pour une base de données ou un système à faible latence, il est généralement indésirable ou strictement dimensionné.

**Swap, de la PTE au disque.** Le sous-système swap découpe l'espace d'échange en pages indexées par un couple `(type, offset)` stocké directement dans la PTE du processus : la page n'est plus résidente, la PTE devient une entrée de swap non présente, et la page physique est libérée. La page reste aussi, transitoirement, dans un **swap cache** (une page du page cache adossée au swap) tant que des mappeurs la référencent ou qu'une I/O est en cours, ce qui permet un partage propre en cas de remappage rapide et explique le compteur `SwapCached` de `/proc/meminfo`. Au défaut suivant, le noyau relit la page depuis le swap (`swapin_readahead`), réinstalle la PTE et incrémente `pgmajfault`. Une page shmem suit exactement ce chemin : tmpfs est adossé au page cache et au swap, et son contenu peut donc finir sur disque. Sur une machine où le swap est un fichier ordinaire sur le même disque que les données, une pression mémoire se traduit en I/O aléatoires qui concurrencent les lectures applicatives : c'est souvent pire qu'un OOM contrôlé pour un service sensible.

Le paramètre `vm.swappiness` (0-200) ne décide pas « swapper ou ne pas swapper » ; il pondère le coût relatif du scan de l'anonyme par rapport au fichier dans le reclaim. Le noyau calcule une pression de scan pour chaque liste LRU : le fichier est scanné en priorité tant qu'il a des pages propres récupérables ; quand l'anonyme et le fichier sont tous deux sous pression, `swappiness` détermine combien l'anonyme est recyclé plutôt que le fichier. Même à `swappiness=0`, le reclaim peut swapper s'il ne reste rien d'autre, en particulier sous pression aiguë ou dans un cgroup dont le fichier est épuisé. À l'inverse, un `swappiness` élevé n'a aucun effet sans pression : le noyau ne swappe pas pour occuper le disque.

**Pas à pas d'un swap-out et d'un swap-in.** Le swap ne déplace pas le fichier : il déplace une **page anonyme ou shmem** vers un espace d'échange, en conservant la traduction dans la PTE. Voici la séquence exacte :

1. Le noyau choisit une page anonyme froide (sur `inactive_anon`) à évincer. Il alloue un emplacement dans l'espace de swap (un couple type+offset), puis écrit les 4 Kio vers le disque ou le pool zswap/zram.
2. Pendant l'écriture, la page reste en RAM dans le **swap cache** (`SwapCached` peut augmenter) ; les processus qui la mappent peuvent encore y accéder.
3. Une fois l'écriture terminée, la PTE du processus est remplacée par une entrée de swap non présente (elle contient le type et l'offset, plus les bits de protection). La page physique est libérée et peut servir à une autre allocation ; `memory.current` du cgroup baisse (hors swap), `memory.swap.current` augmente.
4. Si le processus accède plus tard à l'adresse, la MMU lève un défaut (la PTE n'est pas présente). Le noyau lit l'entrée de swap, lance une I/O de **swap-in** (souvent avec un readahead de swap), recharge la page en RAM, l'installe dans la PTE et relance l'instruction. C'est un **défaut majeur** : latence d'I/O et éventuellement de compression.
5. Si la page était encore dans le swap cache au moment du swap-in, le noyau peut la réutiliser sans I/O. C'est ce que reflète `SwapCached` : des pages déjà ramenées ou encore en cours d'écriture, qui ne sont pas perdues mais ne sont pas non plus de la RAM libre.

**Exemple chiffré : un cgroup à 100 Mio d'anonyme avec 50 Mio de RAM et 50 Mio de swap.** Si `memory.max=50M` et `memory.swap.max=50M`, le cgroup peut conserver 100 Mio d'anonyme vivant : une partie en RAM (≤ 50 Mio), le reste en swap (≤ 50 Mio). Si les 100 Mio sont touchées en boucle, le noyau passe son temps à faire swap-out/swap-in : `memory.current` reste collé à 50 Mio, `memory.swap.current` reste autour de 50 Mio, `pgmajfault` augmente, `memory.pressure` monte et la latence explose. Si `memory.swap.max=0`, la même charge déclenche l'OOM de cgroup dès que l'anonyme dépasse 50 Mio. C'est pourquoi `swap.max=0` « pour éviter le swap » n'est pas une protection universelle : cela rapproche l'OOM.

**Lire un relevé PSI pas à pas.** Reprenez l'exemple `some avg10=12.40 avg60=8.10 avg300=2.35` et `full avg10=3.10 avg60=1.20 avg300=0.30`. (1) `avg10 > avg60 > avg300` indique un épisode **récent** qui n'existait pas il y a cinq minutes : cherchez ce qui a changé (déploiement, batch, pic de trafic). (2) `full` non nul signifie que des tâches n'ont pas pu progresser du tout pendant ce temps ; ce n'est pas un simple ralentissement, c'est un blocage. (3) Pour savoir si la pression dure, relevez le `total` en microsecondes à deux instants et divisez la différence par la durée écoulée : `delta(total) / (durée_en_µs)` donne la fraction du temps où au moins une tâche a été retardée sur la fenêtre. (4) Comparez le PSI du nœud (`/proc/pressure/memory`) et celui du cgroup (`memory.pressure`) : une pression nulle dans le cgroup mais élevée sur le nœud signale un voisin bruyant ou une limite de nœud ; l'inverse signale que le cgroup lui-même est contraint (limite, swap, compaction). **Erreur fréquente** : citer `total` comme un pourcentage ou comme une valeur instantanée ; c'est un cumul depuis le démarrage. **Lien diagnostic** : le PSI monte souvent avant l'OOM et sans que `MemAvailable` soit bas, parce qu'il capture le temps d'attente dans le reclaim direct, la compaction ou les I/O de swap.

**zswap et zram changent la comptabilité.** zswap agit comme un cache compressé devant le disque de swap : les pages évincées sont compressées (zpool/zsmalloc) et stockées en RAM ; si le cache est plein, les pages les plus anciennes sont écrites sur le vrai swap. zram expose un block device compressé, sur lequel on monte un swap : les pages ne quittent jamais la RAM, mais sous forme compressée. Les deux réduisent fortement les I/O ; en contrepartie, la mémoire utilisée par le pool compressé est de la mémoire noyau, et elle peut être comptabilisée dans le cgroup propriétaire de la page (selon version et configuration) ou dans un compte distinct. Un OOM peut donc survenir alors que le « swap » affiche de l'espace libre : le pool zswap/zram est lui-même limité en RAM. Surveillez `zswapped`, `zswap` dans `memory.stat`, et les compteurs du module zram, pas seulement `SwapFree`.

**Swappiness et OOM** : avec ou sans swap, une allocation qui ne peut être satisfaite déclenche du reclaim direct puis, en dernier recours, l'OOM. En cgroup, `memory.max` et `memory.swap.max` déterminent le budget total ; si swap.max=0, le reclaim anonyme ne peut pas dépasser la limite et l'OOM cgroup survient plus tôt.

**PSI** (*Pressure Stall Information*, `/proc/pressure/memory`) : mesure le temps où les tâches sont retardées par un manque de mémoire (`some` : au moins une tâche ; `full` : toutes les tâches non inactives). C'est un indicateur clé de pression, complémentaire de l'occupation mémoire : un système avec 90 % de RAM occupée mais sans `full` élevé peut très bien fonctionner ; l'inverse (peu de RAM affichée mais `full` élevé) signale un vrai problème. Les cgroups exposent aussi `memory.pressure`.

```bash
cat /proc/pressure/memory
cat /sys/fs/cgroup/<path>/memory.pressure
cat /proc/pressure/io /proc/pressure/cpu
```

Voici une lecture commentée d'une sortie typique :

```text
some avg10=12.40 avg60=8.10 avg300=2.35 total=184320000
full avg10=3.10  avg60=1.20 avg300=0.30 total=41200000
```

`some avg10=12.40` signifie que, sur les 10 dernières secondes (moyenne exponentielle), 12,4 % du temps au moins une tâche a été retardée par un manque de mémoire ; `full avg10=3.10` signifie que pendant 3,1 % du temps, **toutes** les tâches non inactives étaient bloquées. `total` est un cumul en microsecondes depuis le démarrage : `184 320 000 µs` représentent environ 184 secondes cumulées où au moins une tâche a attendu, ce qui n'a de sens qu'en delta entre deux relevés. Un `full` à 3 % sur un nœud de production est déjà un signal sérieux, même si `MemAvailable` paraît confortable : le manque vient souvent du reclaim direct, de la compaction, d'une limite cgroup ou d'une I/O de swap, pas d'une absence totale de pages libres. À l'inverse, un `some` modéré avec `full=0` peut refléter un pic ponctuel absorbé. Les fenêtres 10/60/300 s servent à distinguer un incident soudain d'une dégradation chronique ; les seuils d'alerte doivent être posés sur l'évolution et corrélés avec la latence applicative, pas sur une valeur magique isolée.

**`drop_caches`** : écrire dans `/proc/sys/vm/drop_caches` (1 = page cache propre, 2 = slab récupérable, 3 = les deux) libère des caches pour un test ou une mesure. **À ne pas utiliser en production** : cela dégrade les performances, ne libère pas les pages sales, ne règle pas une pression réelle, et rend les mesures non représentatives. Pour évaluer un service avec un cache froid, préférez un test dédié ou `posix_fadvise(DONTNEED)` ciblé.

**Ce que `drop_caches` fait exactement.** Écrire `1` parcourt les superblocs et appelle `invalidate_mapping_pages()` sur le page cache : seules les pages propres, non mappées et non épinglées sont libérées. Les pages sales restent, les pages mappées restent, les pages de shmem ne sont pas concernées de la même façon (et peuvent avoir des mappeurs). Écrire `2` demande au slab de libérer ses objets récupérables (dentries, inodes, certains caches), pas les objets actifs. L'écriture `3` combine les deux. Conséquence contre-intuitive : sur un système avec beaucoup de `Dirty` ou de `mlock`, `drop_caches` rend très peu de mémoire et donne l'illusion que « le noyau refuse de libérer ». En production, il vide le cache chaud, provoque une salve de défauts majeurs et de lectures disque, et peut aggraver une tempête d'I/O. Pour un test de dimensionnement, partez d'une VM ou d'un conteneur neuf, ou utilisez `posix_fadvise(POSIX_FADV_DONTNEED)` sur les seuls fichiers du scénario.

## 2.4 TP 2 — `mmap`, page cache, `madvise` et pression

**Objectif** : comparer les comportements mémoire de `read` et `mmap`, observer le page cache, et voir l'effet du reclaim sous pression.

**Étape 1**. Créez un fichier de 1 Go sur un système de test (stockage assez rapide). Mesurez avec `/usr/bin/time -v` ou des compteurs de temps/faults :

- une lecture séquentielle par `read()` avec un buffer de 1 Mo réutilisé ;
- une lecture séquentielle par `mmap` + parcours, avec et sans `MAP_POPULATE` ;
- une lecture aléatoire de 100 000 pages par `pread()` puis par `mmap` (avec `madvise(MADV_RANDOM)`).

Notez `ru_minflt`, `ru_majflt`, temps et débit. Expliquez les différences.

**Étape 2**. Observez le page cache : `grep -E 'Cached|Dirty|Writeback' /proc/meminfo`, `/proc/<pid>/smaps_rollup` pour les mappings, `mincore()` pour la résidence. Écrivez 256 Mo via `write` puis via `mmap` : quelles pages sont sales, quand sont-elles écrites ? Utilisez `sync`/`fsync` et observez `Dirty`.

**Étape 3**. Sous pression mémoire (par exemple un cgroup de 512 Mo avec `memory.max`), lisez un fichier de 1 Go en boucle et observez `memory.current`, `memory.stat` (`file`, `anon`, `shmem`, `inactive_file`, `active_file`), `memory.events` et `memory.pressure`. Ajoutez `posix_fadvise(DONTNEED)` ou `madvise(MADV_DONTNEED)` et comparez le comportement.

**Étape 4**. Testez `MADV_FREE` sur un tableau anonyme : vérifiez que les pages peuvent disparaître sous pression (le contenu n'est plus garanti) et que l'effet n'est pas immédiat. Testez `MADV_PAGEOUT` sur un tableau anonyme avec swap activé (machine de test) : observez `VmSwap`, `SwapCached` et le coût.

**But de chaque étape et résultat à comprendre.**

- **Étape 1** : comparer `read` et `mmap` sur un fichier **d'abord chaud puis froid**. À chaud, les deux approches servent depuis le page cache ; `read` paie des copies et des syscalls, `mmap` paie des défauts mineurs (et éventuellement du fault-around). À froid (après `drop_caches` ou sur un fichier neuf), les deux paient des défauts majeurs, mais `read` lit par gros buffers et bénéficie du read-ahead, tandis qu'un `mmap` mal préparé peut multiplier les défauts si l'accès n'est pas séquentiel. Vous devez constater que le « gagnant » change selon le scénario et expliquer pourquoi avec `ru_minflt`/`ru_majflt`.
- **Étape 2** : visualiser que `write()` ne rend pas la donnée durable immédiatement. Après 256 Mio écrites, `Dirty` monte ; un `fsync` ou un `sync` le fait redescendre et `Writeback` passe par un pic. Avec `mmap MAP_SHARED`, les pages sont également sales dans le page cache ; `msync(MS_SYNC)` force leur écriture. Comprenez que la mémoire « utilisée » par les pages sales n'est pas libérable avant writeback, ce qui explique les blocages sous `memory.max`.
- **Étape 3** : observer le **reclaim ciblé par cgroup**. Un fichier de 1 Gio lu dans un cgroup de 512 Mio ne tient pas en cache : `memory.current` reste collé à la limite, `memory.stat` montre `file` élevé et `inactive_file`/`active_file` qui varient, `pgscan`/`pgsteal` augmentent et `memory.events` peut incrémenter `max` sans OOM. `posix_fadvise(DONTNEED)` ou `madvise(DONTNEED)` après traitement diminue le cache et réduit le scan, mais ne change pas la limite. Si le fichier est relu en boucle et que `workingset_refault` monte, le working set dépasse réellement le budget.
- **Étape 4** : comprendre la différence entre « libérer immédiatement » (`MADV_DONTNEED` sur anonyme privé), « libérer paresseusement » (`MADV_FREE`, contenu encore lisible jusqu'à ce que le noyau récupère, puis remis à zéro) et « forcer le swap » (`MADV_PAGEOUT`, coûteux, dépend du swap disponible). Après `MADV_FREE`, le RSS ne baisse pas tout de suite : c'est normal, le noyau marque les pages comme récupérables sans les reprendre tant qu'il n'a pas besoin de RAM. Après `MADV_PAGEOUT`, `VmSwap` et `SwapCached` doivent bouger si le swap est actif ; sinon l'appel échoue ou ne fait rien d'utile.

**Grille d'observation des résultats.** Consignez pour chaque scénario le temps, les défauts et l'état du cache, puis expliquez l'écart par le mécanisme plutôt que par un « c'est plus rapide » :

| Scénario | `ru_minflt` attendu | `ru_majflt` attendu | `Cached` / `Dirty` observés | Explication à savoir donner |
|---|---|---|---|---|
| `read` séquentiel, cache chaud | faible (copies, pas de défauts) | 0 | `Cached` déjà haut, `Dirty` stable | Copie noyau→utilisateur, pas d'I/O |
| `read` séquentiel, cache froid | faible | élevé au début puis amorti | `Cached` monte, `pgpgin` progresse | Readahead par blocs de 1 Mio |
| `mmap` séquentiel, cache chaud | ≈ une par page ou moins (fault-around) | 0 | `Cached` déjà haut | Installation des PTE à la demande, pas de copie |
| `mmap` séquentiel, cache froid | ≈ une par page | élevé | `Cached` monte, `pgmajfault` progresse | Défauts majeurs au premier accès |
| Écriture 256 Mio puis `fsync` | 0 | 0 (hors métadonnées) | `Dirty` monte puis baisse, `Writeback` passe par un pic | Les pages sales ne sont libérables qu'après writeback |
| Lecture 1 Gio en boucle dans un cgroup 512 Mio | 0 | boucle de défauts | `file`/`inactive_file` oscillent, `pgscan`/`pgsteal` montent | Working set > limite : reclaim continu, pas de fuite |

**Critères de réussite** : vous savez expliquer les défauts de page, le rôle du page cache et du writeback, et pourquoi `madvise`/`fadvise` sont des indices et non des ordres absolus.

### Programme complet prêt à copier

Ce programme compare `read()` séquentiel, `mmap()` séquentiel et des accès aléatoires `pread()`/`mmap()` sur un fichier existant. Il affiche le temps et un débit approximatif.

```c
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

static uint64_t next_rand(uint64_t *s) {
    *s = *s * 6364136223846793005ULL + 1;
    return *s >> 33;
}

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: %s fichier\n", argv[0]); return 1; }
    int fd = open(argv[1], O_RDONLY);
    if (fd < 0) { perror("open"); return 1; }
    struct stat st;
    if (fstat(fd, &st) < 0) { perror("fstat"); return 1; }
    size_t sz = (size_t)st.st_size;
    if (sz == 0) { fprintf(stderr, "fichier vide\n"); return 1; }

    char *buf = malloc(1 << 20);
    if (!buf) { perror("malloc"); return 1; }
    double t0 = now();
    ssize_t n;
    while ((n = read(fd, buf, 1 << 20)) > 0) {}
    double t_read = now() - t0;
    printf("read seq      : %.3f s (%.1f Mo/s)\n", t_read, sz / 1048576.0 / t_read);

    t0 = now();
    char *m = mmap(NULL, sz, PROT_READ, MAP_PRIVATE, fd, 0);
    if (m == MAP_FAILED) { perror("mmap"); return 1; }
    volatile unsigned char sum = 0;
    for (size_t i = 0; i < sz; i += 4096) sum += m[i];
    double t_mmap = now() - t0;
    printf("mmap seq      : %.3f s (%.1f Mo/s) sum=%u\n", t_mmap, sz / 1048576.0 / t_mmap, sum);
    munmap(m, sz);

    size_t pages = (sz + 4095) / 4096;
    off_t *offs = malloc(pages * sizeof(*offs));
    if (!offs) { perror("malloc"); return 1; }
    for (size_t i = 0; i < pages; i++) offs[i] = (off_t)i * 4096;
    uint64_t seed = 1;
    for (size_t i = pages - 1; i > 0; i--) {
        size_t j = next_rand(&seed) % (i + 1);
        off_t tmp = offs[i]; offs[i] = offs[j]; offs[j] = tmp;
    }
    size_t k = pages < 100000 ? pages : 100000;

    t0 = now();
    for (size_t i = 0; i < k; i++) {
        if (pread(fd, buf, 4096, offs[i]) != 4096) break;
    }
    double t_pread = now() - t0;

    m = mmap(NULL, sz, PROT_READ, MAP_PRIVATE, fd, 0);
    madvise(m, sz, MADV_RANDOM);
    t0 = now();
    for (size_t i = 0; i < k; i++) sum += m[offs[i]];
    double t_mmap_rand = now() - t0;
    printf("pread alea    : %.3f s ; mmap alea : %.3f s (%zu pages) sum=%u\n",
           t_pread, t_mmap_rand, k, sum);

    munmap(m, sz);
    close(fd);
    free(offs);
    free(buf);
    return 0;
}
```

**Lecture pas à pas du programme de benchmark.**

1. `open(argv[1], O_RDONLY)` + `fstat()` récupèrent la taille `sz` du fichier. Le programme alloue un buffer de 1 Mio (`malloc(1 << 20)`) qui servira à la fois à `read()` et à `pread()` : ce sont des copies noyau→utilisateur, pas des allocations du fichier.
2. **Lecture séquentielle `read`** : `while ((n = read(fd, buf, 1 << 20)) > 0)` boucle par blocs de 1 Mio. Chaque appel lit dans le page cache (ou déclenche une I/O) puis copie 1 Mio dans `buf`. Le time et le débit sont mesurés avec `CLOCK_MONOTONIC`. Attendez-vous à des défauts majeurs au premier passage à froid, puis à des synchronisations mémoire à chaud.
3. **Lecture séquentielle `mmap`** : `mmap(NULL, sz, PROT_READ, MAP_PRIVATE, fd, 0)` crée une VMA sur tout le fichier. La boucle `for (i = 0; i < sz; i += 4096) sum += m[i];` lit un octet par page : chaque première lecture d'une page provoque un défaut (majeur si la page n'est pas en cache, mineur sinon). `volatile` empêche le compilateur de supprimer la boucle. `munmap(m, sz)` détruit le mapping et retire les PTE ; les pages restent dans le page cache (elles y étaient déjà).
4. **Préparation des accès aléatoires** : `pages = (sz + 4095) / 4096` calcule le nombre de pages ; `offs` contient un offset par page ; la boucle de Fisher-Yates avec `next_rand()` mélange ce tableau. Le benchmark ne fait pas un accès purement aléatoire sur tout le fichier si `pages > 100000` : `k` est plafonné à 100 000 pages (soit ~390 Mio) pour garder un temps raisonnable.
5. **`pread` aléatoire** : chaque `pread(fd, buf, 4096, offs[i])` est un appel système qui lit une page à un offset donné et la copie dans `buf`. Il n'y a pas de read-ahead séquentiel (mais le noyau peut quand même lire par blocs) et chaque page froide provoque une I/O.
6. **`mmap` aléatoire** : `madvise(m, sz, MADV_RANDOM)` dit au noyau d'arrêter le read-ahead agressif, puis la boucle `sum += m[offs[i]]` provoque un défaut par page visitée. Comparez `t_pread` et `t_mmap_rand` : `mmap` évite la copie mais paie des défauts de page et la gestion des PTE/TLB ; `pread` fait une copie mais contrôle l'I/O par appel système. Le résultat dépend fortement de la taille du fichier, de la chaleur du cache et du stockage.
7. Le programme ne mesure pas les défauts lui-même : utilisez `/usr/bin/time -v` (qui affiche `Minor page faults`, `Major page faults`, `Maximum resident set size`) ou `perf stat`. `sum` est imprimé pour empêcher l'élimination des accès, mais sa valeur n'a pas de signification métier.

Créez un fichier de test de 256 MiB, compilez et exécutez :

```bash
fallocate -l 256M /tmp/cache-test.bin
gcc -O2 -Wall -Wextra -o /tmp/mmap_bench /tmp/mmap_bench.c
/usr/bin/time -v /tmp/mmap_bench /tmp/cache-test.bin
sync
echo 3 | sudo tee /proc/sys/vm/drop_caches
/usr/bin/time -v /tmp/mmap_bench /tmp/cache-test.bin
```

La première exécution peut être favorisée par le cache déjà chaud ; après `drop_caches`, le `read` et le `mmap` paient les défauts de page. Regardez `Minor page faults`, `Major page faults` et `Maximum resident set size` dans la sortie de `/usr/bin/time`. Pour observer les compteurs du cgroup, lancez le benchmark dans un scope :

```bash
sudo systemd-run --scope --unit=bench-mmap -p MemoryMax=512M /tmp/mmap_bench /tmp/cache-test.bin
```

Puis lisez `file`, `anon`, `inactive_file`, `active_file` dans `memory.stat` pendant l'exécution. Nettoyez ensuite avec `rm -f /tmp/cache-test.bin`.

**Lecture pas à pas des commandes du TP.**

- `fallocate -l 256M /tmp/cache-test.bin` réserve 256 Mio de blocs sur le système de fichiers sans écrire de données utiles. En le lisant, le noyau lira des zéros (ou des blocs non initialisés selon le FS) et remplira le page cache : le fichier existe, mais son contenu n'est aucunement en RAM avant la lecture. Piège : `fallocate` peut échouer sur certains FS ; `dd if=/dev/zero of=... bs=1M count=256` est un repli plus lent mais universel.
- Première exécution de `/usr/bin/time -v /tmp/mmap_bench` : le fichier n'est pas encore en cache (ou partiellement). `Major page faults` peut être élevé, `Maximum resident set size` reste modéré car le programme ne mappe que le fichier (les pages du page cache ne sont pas toutes comptées dans le RSS du processus une fois le mapping défait). Lisez le temps de `read seq`, `mmap seq`, `pread alea` et `mmap alea`.
- `sync` force l'écriture des pages sales éventuelles (ici aucune, le fichier n'a pas été écrit), puis `echo 3 | sudo tee /proc/sys/vm/drop_caches` vide les caches **propre** (page cache + slab récupérable) sur une machine de test uniquement. C'est destructeur pour les performances de tous les services de la machine : sur un serveur partagé, ne le faites pas ; utilisez un fichier neuf ou `posix_fadvise(DONTNEED)` ciblé.
- Deuxième exécution : vous devez voir les défauts majeurs augmenter et les temps se dégrader, surtout pour `mmap` aléatoire et `read` séquentiel à froid. L'écart entre les deux passes mesure le coût du cache et du read-ahead.
- `systemd-run --scope ... -p MemoryMax=512M` exécute le benchmark dans un cgroup limité à 512 Mio (sans swap ou avec le swap par défaut du parent). Pendant l'exécution, `memory.current` suit la limite, `file` monte puis est évincé par le reclaim, `inactive_file`/`active_file` montrent les pages candidates ; si le fichier de 256 Mio tient, il n'y a pas de pression ; avec un fichier plus gros que la limite, observez `pgscan`/`pgsteal` dans `memory.stat` et `memory.pressure`. Piège : le scope systemd peut hériter de limites du parent `user.slice`/`system.slice` ; vérifiez le chemin dans `/proc/self/cgroup` du processus.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `mmap` plus lent que `read` | Défauts de page, accès aléatoire non préchargé | `MAP_POPULATE`, `madvise(WILLNEED/RANDOM/SEQUENTIAL)`, comparer sur données chaudes |
| `SIGBUS` sur `mmap` | Fichier tronqué ou I/O échouée | Ne pas tronquer un fichier mappé, gérer `SIGBUS`, utiliser `read` |
| `Dirty` élevé en continu | Débit d'écriture > capacité de writeback | Réduire le débit, ajuster dirty ratios, surveiller le stockage |
| `madvise(DONTNEED)` sans effet visible | Pages encore mappées/référencées, mauvaise granularité | Vérifier l'alignement/plage, `mincore`, mesurer | 
| `MADV_PAGEOUT` échoue | Pas de swap, pages non éligibles | Vérifier `SwapTotal`, le type de mapping ; ne pas forcer en boucle |
| Pression mémoire sans OOM | Reclaim ralentit sans tuer | Lire PSI (`some`/`full`), `memory.high`, réduire la charge ou la limite |

## 2.5 Vérifiez votre compréhension

1. Pourquoi `mmap` sur un fichier ne garantit-il pas que le contenu est en RAM après l'appel ?
2. Que fait `write` sur un fichier, et que garantit `fsync` ?
3. Pourquoi les pages de `/dev/shm` peuvent-elles être swappées, et quel impact pour un secret ?
4. Quelle différence entre `MADV_DONTNEED`, `MADV_FREE` et `posix_fadvise(DONTNEED)` ?
5. Pourquoi `drop_caches` est-il un mauvais outil de diagnostic en production ?

**Éléments de réponse**

1. Parce que `mmap` crée seulement un mapping virtuel :
    - Les pages sont lues à la demande lors des défauts de page (sauf `MAP_POPULATE`, et encore, sans garantie de non-éviction ultérieure).

2. `write` copie les données dans le page cache et marque les pages sales :
    - `fsync` force leur écriture et la mise à jour des métadonnées (selon le FS), garantissant la persistance.

3. Parce que shmem/tmpfs utilise le page cache et est éligible au swap sous pression :
    - Un secret en `/dev/shm` peut finir sur le disque de swap, ce qui impose de le chiffrer ou d'utiliser des mécanismes dédiés (`mlock`, `memfd_secret`, swap chiffré).

4. `MADV_DONTNEED` sur anon privé libère immédiatement les pages (contenu perdu, remis à zéro) :
    - Sur fichier, il réduit la résidence sans supprimer le page cache
    - `MADV_FREE` marque les pages anonymes libérables paresseusement (contenu non garanti après pression)
    - `posix_fadvise(DONTNEED)` libère le cache d'un fichier après usage (indice, pas garanti).

5. Parce qu'il détruit les caches utiles, ne libère pas les pages sales, fausse les mesures de performance, peut créer des pics et n'adresse pas la cause de la pression mémoire.


> **À retenir**
> - **Page cache = vitesse, pas gaspillage** ; il est récupérable, mais les pages sales et le writeback ont un coût.
> - **`mmap` échange des copies contre des défauts de page** ; choisissez selon le motif d'accès et mesurez.
> - **`madvise`/`fadvise` sont des indices** ; ne bouclez pas sur des opérations coûteuses dans le hot path.
> - **PSI, `memory.current` et `memory.stat`** racontent la pression mieux que le seul `free`.

# Module 3 — Allocateurs, fragmentation et grandes pages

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

**Dans les entrailles de glibc (`ptmalloc2`).** Un bloc `malloc(n)` n'est pas une page : c'est un *chunk* dont l'en-tête occupe 8 ou 16 octets (taille du chunk précédent + taille courante + drapeaux) et dont la taille est arrondie à un multiple de 16 octets sur x86-64. Une demande de 24 octets occupe donc 32 octets utiles plus l'en-tête, ce qui illustre la fragmentation interne. Les libérations récentes sont sans verrou dans le cache par thread (`tcache`, un nombre borné de blocs par classe) ; au-delà, elles rejoignent les *fastbins* (petites tailles), puis les *smallbins* triées, l'*unsorted bin* en attente de classement, ou les *largebins*. Un chunk libre adjacent est fusionné avec ses voisins (coalescing) quand il sort du tcache, ce qui limite la fragmentation externe mais ne l'élimine pas.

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

## 3.4 TP 3 — Fragmentation, THP et hugetlbfs

**Objectif** : observer l'effet de la fragmentation et des grandes pages sur un programme, et vérifier le comportement de THP vs hugetlbfs dans un cgroup limité.

**Étape 1 — Fragmentation**. Écrivez un programme qui alloue un grand nombre de blocs de 4 Ko, puis libère un bloc sur deux, puis tente d'allouer des blocs de 2 Mo (ou utilise des tableaux). Observez `/proc/buddyinfo`, `compact_stall`, le temps d'allocation et les échecs. Refaites avec des blocs de tailles variées et avec `malloc` vs `mmap`.

**Étape 2 — THP**. Allouez 1 Go anonyme, touchez-le page par page, lisez `AnonHugePages` dans `smaps_rollup` et `thp_fault_alloc` dans `vmstat`. Testez `enabled=madvise` + `MADV_HUGEPAGE` + `MADV_COLLAPSE`, puis `MADV_NOHUGEPAGE`. Mesurez les défauts de page et le temps total d'initialisation.

**Étape 3 — Hugetlbfs**. Sur une machine de test avec deux nœuds si possible, réservez des pages 2 Mo par nœud, mappez avec `MAP_HUGETLB|MAP_HUGE_2MB`, pré-touchez, vérifiez `HugetlbPages` dans `smaps_rollup`, `numastat -m`. Comparez la latence d'accès aléatoire avec THP (Module 4 du cours HFT si vous l'avez suivi).

**Étape 4 — Cgroup**. Dans un cgroup v2 avec `memory.max` = 512 Mo et `memory.swap.max=0`, essayez d'allouer 400 Mo avec THP activé vs désactivé, puis un pool hugetlbfs. Que se passe-t-il en cas de dépassement ? Quels compteurs (`memory.events`, `memory.stat`, `memory.pressure`) le montrent ?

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
- `grep -E 'Rss|AnonHugePages|HugetlbPages' /proc/$PID/smaps_rollup` : `Rss` donne le total résident (qui peut dépasser ~768 Mio si les deux phases ont réussi) ; `AnonHugePages` dit quelle part du RSS anonyme est en THP (0 si le mode global l'interdit ou si la compaction a échoué) ; `HugetlbPages` reste à 0 ici car le programme n'utilise pas `MAP_HUGETLB` — il mappe de l'anonyme avec THP. Ne confondez pas ces deux compteurs.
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

# Module 4 — cgroups v2 : architecture, délégation et contrôleurs

> **Objectifs**
>
> - Comprendre la hiérarchie cgroups v2, les contrôleurs, les règles d'activation (`cgroup.subtree_control`, `cgroup.controllers`, no internal process, threaded).
> - Créer, déléguer et nettoyer des cgroups manuellement et via systemd, et connaître les pièges (processus internes, contrôleurs hérités, `cgroup.kill`).
> - Lire les compteurs du contrôleur mémoire : `memory.current`, `memory.max/high/low/min`, `memory.stat`, `memory.events`, `memory.pressure`, `memory.peak`, `memory.numa_stat`.
> - Comprendre la délégation aux conteneurs et runtimes (Docker, containerd, Kubernetes) et les modes `cgroupns`.
> - Réaliser le TP 4 : créer un cgroup v2, déléguer et appliquer des limites mémoire.

**Durée** : 4 h · **Prérequis** : Modules 1-3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module suppose connus les notions de processus, de page et de comptabilité vues dans le chapitre 0 (P.6, P.9, P.10) et les modules 1 à 3. Voici les termes spécifiques aux cgroups v2, définis avant utilisation :

- **Hiérarchie** : arborescence unique de cgroups montée sur `/sys/fs/cgroup`. Chaque cgroup est un répertoire ; ses processus sont dans `cgroup.procs`, ses threads dans `cgroup.threads`, ses enfants dans des sous-répertoires. Les limites s'appliquent à chaque niveau et se cumulent le long du chemin.
- **Contrôleur** : fonction du noyau activable par cgroup (`memory`, `cpu`, `io`, `pids`, `cpuset`, `hugetlb`, `freezer`, etc.). `cgroup.controllers` liste ceux **disponibles** dans un cgroup (hérités du parent) ; `cgroup.subtree_control` liste ceux que ce cgroup **active pour ses enfants**.
- **No internal processes** : un cgroup non racine qui distribue des contrôleurs de domaine à ses enfants ne peut pas contenir de processus directs ; ceux-ci doivent être dans des feuilles ou des sous-groupes sans distribution. Sinon, le noyau renvoie `EBUSY` à l'écriture dans `cgroup.procs` parce que la répartition entre le parent et ses enfants serait ambiguë.
- **Mode threaded** : sous-arbre où les threads d'un processus peuvent appartenir à des cgroups différents ; seuls les contrôleurs compatibles threads (typiquement `cpu`, `pids`) y sont autorisés. Le contrôleur `memory` est un contrôleur de **domaine** et n'est pas utilisable en threaded : pour la mémoire, restez en hiérarchie de domaine.
- **Délégation** : donner à un service non-root le droit de gérer un sous-arbre (créer des enfants, écrire leurs limites, y déplacer ses processus) sans donner accès au reste de la hiérarchie ; via `chown` des fichiers de contrôle ou systemd `Delegate=yes`.
- **Namespace de cgroup (`cgroupns`)** : virtuaise la racine visible par un processus. Dans un namespace privé, le conteneur voit son sous-arbre délégué comme `/sys/fs/cgroup` et `0::/` dans `/proc/self/cgroup` ; avec `cgroupns=host`, il voit la hiérarchie réelle de l'hôte, ce qui est un risque d'isolation s'il a des droits d'écriture.
- **Fichiers du contrôleur mémoire** : `memory.current` (usage facturé, hors swap), `memory.max` (limite dure → reclaim puis OOM), `memory.high` (throttling), `memory.low`/`min` (protections), `memory.swap.max` (plafond swap), `memory.stat` (détail par poste), `memory.events` (compteurs d'événements), `memory.peak` (pic), `memory.pressure` (PSI), `memory.reclaim` (reclaim proactif).
- **Reclaim / OOM de cgroup** : sous pression dans le cgroup, le noyau évince d'abord son page cache propre/sale, puis swap l'anonyme si `swap.max` le permet, puis tue un processus du cgroup (ou tout le groupe avec `memory.oom.group`) si `memory.max` ne peut être respecté.
- **Unités et périmètre** : les fichiers `memory.*` s'expriment en octets (suffixes binaires `K`/`M`/`G` acceptés) et comptent les pages **facturées au cgroup** (anon, fichier, shmem, noyau attribué), pas la somme des RSS de ses processus.

Renvois : P.10 du chapitre 0 pour la lecture de `memory.current`/`memory.stat`, module 1 pour la différence entre RSS et comptabilité cgroup, module 5 pour le détail du reclaim et de l'OOM. Si la notion de « contrôleur distribué » reste abstraite, pensez à un budget qu'un parent répartit entre ses enfants : le parent ne dépense pas lui-même le budget qu'il distribue.

Un **cgroup** n'est ni un namespace ni un conteneur : c'est un groupe de processus auquel le noyau applique des **contrôleurs** (mémoire, CPU, I/O, pids, etc.) et dont il tient la comptabilité. En cgroup v2, les groupes forment une hiérarchie unique : chaque processus appartient à une feuille, les limites et les poids se combinent le long du chemin, et un contrôleur doit être activé dans les parents avant de pouvoir être utilisé dans les enfants. La **délégation** permet de laisser un gestionnaire (systemd, runtime de conteneurs, orchestrateur) créer et piloter ses propres sous-groupes sans donner accès à toute la hiérarchie.

Le contrôleur mémoire expose des fichiers qui n'ont pas tous le même rôle : `memory.current` est l'usage courant, `memory.min`/`low` protègent une quantité en cas de pression, `memory.high` déclenche un throttling avant la limite, `memory.max` est la limite dure qui peut mener à l'OOM, et `memory.stat` détaille anon, file, shmem, slab, etc. Comprendre cette différence évite de confondre « protéger » et « plafonner » : `low` influence le reclaim, `max` tue ou refuse l'allocation.

La comptabilité mémoire d'un cgroup inclut des pages de fichier et de la mémoire noyau selon les versions et les réglages ; elle ne se résume pas à la somme des RSS des processus. Un conteneur peut donc voir `memory.current` augmenter à cause du page cache d'un fichier qu'il lit, sans fuite applicative. Le module montre comment lire la hiérarchie, vérifier quel contrôleur s'applique, déléguer proprement et diagnostiquer un dépassement avec `memory.events` plutôt qu'avec le seul `dmesg`.

**Le modèle mental en une image : des budgets imbriqués.** Imaginez une entreprise avec une direction générale (la racine), des départements (`system.slice`, `user.slice`), des services (`nginx.service`) et des équipes (`kubepods...`). Chaque niveau peut fixer un plafond de dépense à ses enfants ; un enfant ne peut jamais dépenser plus que le plus contraignant des plafonds sur son chemin. Un parent qui « distribue » un contrôleur à ses enfants ne dépense pas ce budget lui-même : il le répartit. C'est la règle **no internal processes** : si le parent gardait des processus en plus de ses enfants, on ne saurait pas à qui imputer ce qu'il consomme.

```text
/ (racine, pas de limite directe)
└── app.slice              memory.max = 1 Gio  (plafond global du département)
    ├── svc-a.service      memory.max = 700 Mio, memory.low = 300 Mio
    │     └── 1 processus
    ├── svc-b.service      memory.max = 700 Mio, memory.low = 200 Mio
    │     └── 1 processus
    └── batch.service      memory.max = 700 Mio, memory.min = 100 Mio
          └── 1 processus
```

**Exemple chiffré de limites cumulées.** Dans cet arbre, `svc-a` a sa propre limite de 700 Mio, mais il est aussi soumis au `memory.max=1 Gio` de `app.slice`. Si `svc-a` consomme 500 Mio, `svc-b` 400 Mio et `batch` 300 Mio, la somme demandée est de 1,2 Gio pour un plafond parent de 1 Gio. Le noyau ne peut pas satisfaire tout le monde en RAM : il réclame d'abord les pages récupérables (cache, shmem swappable) dans les enfants, en respectant `batch` (`min=100 Mio`, protégé) puis `svc-a`/`svc-b` (`low` best-effort), et si la pression persiste il peut déclencher un OOM dans `app.slice` (donc tuer un processus d'un enfant) alors qu'aucun enfant n'a atteint ses 700 Mio. **Conséquence de diagnostic** : lire uniquement le `memory.events` du service fautif peut ne rien montrer ; il faut aussi lire celui du parent (`app.slice`), car les événements remontent la hiérarchie. **Erreur fréquente** : additionner les `memory.max` des enfants (2,1 Gio) et croire que le parent peut les honorer simultanément ; le parent reste la borne réelle.

Deux protections à ne pas confondre avec des plafonds : `memory.min` est une garantie dure tant que le parent peut l'honorer (le reclaim ne descend pas sous ce seuil), `memory.low` est une protection best-effort qui cède si la pression augmente ou si plusieurs protégés dépassent le budget. Ni l'une ni l'autre n'empêche un processus de dépasser son propre `memory.max` et d'être tué par l'OOM de son cgroup.

## 4.1 Hiérarchie et contrôleurs

cgroups v2 organise les processus en une **arborescence unique** montée sur `/sys/fs/cgroup`. Chaque cgroup est un répertoire ; ses processus sont listés dans `cgroup.procs` (threads : `cgroup.threads`), et ses enfants dans les sous-répertoires. Les **contrôleurs** (cpu, memory, io, pids, cpuset, hugetlb, freezer, devices via eBPF, etc.) sont listés dans `cgroup.controllers` (disponibles) et activés dans les enfants via `cgroup.subtree_control`.

Règles fondamentales :

- Un contrôleur doit être activé dans `cgroup.subtree_control` d'un parent pour être disponible dans ses enfants ; l'activer dans un parent le rend disponible, pas automatiquement actif pour le parent.
- **No internal processes** (règle par défaut) : un cgroup qui a des contrôleurs activés dans `subtree_control` ne peut pas avoir de processus (hors root) dans `cgroup.procs` ; les processus doivent être dans les feuilles ou dans des cgroups sans contrôleurs distribués. Sinon l'écriture échoue (`EBUSY`) ou les processus sont répartis selon les règles.
- Le **cgroup racine** contient les processus du système et les contrôleurs ; on n'y met généralement pas de limites directes.
- **Threaded mode** : permet des sous-arbres « threaded » où les threads d'un même processus peuvent appartenir à des cgroups différents (utile pour certains runtimes/thread pools) ; les contrôleurs de domaine (memory, cpu, pids, etc.) ne peuvent pas être utilisés dans la partie threaded, seuls les contrôleurs thread (cpu, pids) selon les cas. En pratique, pour la mémoire, on reste en mode domaine.
- **Délégation** : donner à un utilisateur/service le droit de gérer un sous-arbre (chown des fichiers `cgroup.procs`, `cgroup.subtree_control`, `cgroup.controllers` et des fichiers de contrôle aux enfants, ou via systemd `Delegate=`). systemd utilise les cgroups pour chaque service (slice) ; les conteneurs créent leurs propres sous-arbres sous la délégation.

**systemd** : chaque unité a un cgroup `/sys/fs/cgroup/system.slice/<unit>` (ou `user.slice`, etc.) ; les directives `MemoryMax=`, `MemoryHigh=`, `MemoryLow=`, `MemoryMin=`, `MemorySwapMax=`, `CPUQuota=`, `TasksMax=`, `Delegate=`, `KillMode=`, `ManagedOOM*=` configurent les limites. `systemctl set-property <unit> MemoryMax=1G` applique à chaud (et persiste dans `/etc/systemd/system.control`). Les slices permettent de regrouper (par exemple `system.slice/kubepods.slice`). Les runtimes de conteneurs créent des cgroups enfants (souvent via systemd) pour chaque conteneur et chaque pod.

**Sous le capot : kernfs, cgroup et css_set.** Les répertoires de `/sys/fs/cgroup` ne sont pas des répertoires sur disque : ce sont des nœuds **kernfs** générés par le noyau. Chaque cgroup est représenté par un `struct cgroup` ; les tâches sont rattachées via un `css_set` qui contient un `cgroup_subsys_state` par contrôleur actif (mémoire, CPU, io, etc.). Déplacer un processus dans `cgroup.procs` ne change pas son identité : le noyau modifie son `css_set`, puis attache les threads au nouveau cgroup pour chaque contrôleur. Pour un contrôleur comme `memory`, cela a un effet immédiat sur la comptabilité : les pages déjà chargées ne sont pas rétroactivement déplacées vers le nouveau cgroup dans le cas général, mais les allocations suivantes le sont. Pour le CPU ou l'io, les attributs de tâche sont mis à jour au moment de la migration.

La règle **no internal processes** découle du modèle de distribution : un parent qui active `memory` dans `cgroup.subtree_control` ne fait pas de gestion mémoire directe, il répartit la ressource entre ses enfants. Si des processus vivaient à la fois dans le parent et dans un enfant, la part du parent serait ambiguë (le parent et l'enfant se disputeraient la même enveloppe) et les limites hiérarchiques perdraient leur sens. Le noyau refuse donc d'écrire un PID dans le `cgroup.procs` d'un cgroup non racine qui distribue déjà un contrôleur de domaine, avec `EBUSY` ; il faut créer un enfant feuille et y déplacer le processus. Inversement, `memory` (contrôleur de domaine) ne peut pas être activé dans un sous-arbre `threaded` ; seuls des contrôleurs compatibles threads (typiquement `cpu` et `pids`) y fonctionnent.

Voici une hiérarchie minimale et sa lecture :

```text
/ (racine, cgroup.controllers: cpuset cpu io memory pids)
  /system.slice (controllers: cpuset cpu io memory pids)
     subtree_control: +cpu +memory +pids
    /system.slice/nginx.service (contrôleurs actifs : cpu, memory, pids)
       cgroup.procs contient les PID de nginx
    /system.slice/kubepods.slice
       subtree_control: +memory +pids
       /system.slice/kubepods.slice/kubepods-burstable.slice
          /.../kubepods-burstable-pod<uid>.slice
             /.../cri-containerd-<id>.scope  (memory.max écrit ici)
```

Les contrôleurs listés dans `cgroup.controllers` d'un cgroup sont **disponibles** parce que son parent les a activés dans son propre `cgroup.subtree_control` ; ceux que ce cgroup active ensuite dans son `cgroup.subtree_control` deviennent disponibles pour ses enfants. Activer `memory` dans `subtree_control` ne signifie pas que le parent est lui-même soumis à une limite : ça signifie qu'il expose le contrôleur à ses enfants. C'est une source fréquente de confusion quand on cherche où lire `memory.max` : la limite se trouve sur le cgroup cible, pas sur le parent qui a distribué le contrôleur.

**Lecture pas à pas de la hiérarchie.**

1. À la racine `/`, `cgroup.controllers` liste tous les contrôleurs supportés par le noyau (`cpuset cpu io memory pids ...`). La racine a généralement tous les processus du système dans son `cgroup.procs` (ou des processus système) et aucun contrôleur distribué n'y est nécessaire pour qu'un parent puisse les activer.
2. Pour `system.slice`, `cgroup.controllers` indique ce que la racine a bien voulu rendre disponible (par `cgroup.subtree_control`). `system.slice/cgroup.subtree_control` contient `+cpu +memory +pids` : cela signifie que `system.slice` **expose** ces contrôleurs à ses enfants (`nginx.service`, `kubepods.slice`, etc.), pas qu'il s'applique une limite mémoire à lui-même. Le `+` active, le `-` retire (hérité du parent).
3. `system.slice/nginx.service` hérite donc des contrôleurs disponibles ; ses processus sont dans son `cgroup.procs` ; ses fichiers `memory.max`, `memory.high`, etc. sont les limites qui s'appliquent à nginx. Si `nginx.service` distribue à son tour `memory` à un enfant, il ne peut plus contenir de processus directement (règle no internal processes).
4. `kubepods.slice` distribue `memory` et `pids` ; les slices de QoS (`burstable`, `guaranteed`, `besteffort`), puis les slices de pod, puis le scope du conteneur reçoivent le contrôleur et portent les limites. La limite d'un conteneur peut être `memory.max` sur le scope `cri-containerd-<id>.scope`, tandis qu'une limite de pod ou de nœud s'applique au niveau parent : un OOM peut donc survenir au parent alors que l'enfant est sous sa propre limite.
5. Pour savoir ce qui s'applique réellement à un processus, ne lisez pas seulement son cgroup feuille : remontez la chaîne des ancêtres et lisez `memory.max`/`memory.high`/`memory.min` à chaque niveau, ainsi que `cgroup.subtree_control` pour comprendre pourquoi un fichier existe ou non. Si un fichier `memory.*` n'existe pas dans un cgroup, c'est généralement que le contrôleur `memory` n'a pas été activé dans le `subtree_control` du parent (ou que le parent ne l'avait pas disponible).

**Pourquoi un fichier `memory.max` est absent ou une écriture échoue : diagnostic pas à pas.** C'est l'erreur la plus fréquente quand on découvre cgroups v2. Procédez dans cet ordre :

1. Vérifiez le type de montage : `stat -fc %T /sys/fs/cgroup` doit renvoyer `cgroup2fs` ; sinon vous êtes en v1 ou en mode hybride et les noms de fichiers diffèrent (`memory.limit_in_bytes`, etc.).
2. Identifiez le cgroup réel du processus : `cat /proc/<pid>/cgroup` donne `0::/chemin`. Dans un conteneur avec un namespace privé, ce chemin peut être `/` alors que le vrai cgroup hôte est plus profond : faites la lecture depuis l'hôte ou via `systemd-cgls`.
3. Remontez la chaîne des ancêtres depuis `/sys/fs/cgroup` jusqu'au cgroup cible. À chaque niveau, lisez `cgroup.controllers` (ce qui est disponible) et `cgroup.subtree_control` (ce qui est distribué aux enfants). Pour que `memory.max` existe dans le cgroup enfant, il faut que `memory` soit disponible **et** distribué par son parent ; s'il manque à un niveau, le contrôleur n'apparaît pas dans les enfants.
4. Si `memory.max` existe mais que l'écriture dans `cgroup.procs` échoue avec `EBUSY`, le cgroup contient déjà des processus et distribue des contrôleurs à ses enfants : violez la règle no internal processes. Créez un enfant feuille et déplacez-y le processus.
5. Si l'écriture échoue avec `EACCES`, vérifiez les droits du fichier et la délégation ; avec `ENOENT`, le fichier n'existe pas (contrôleur non activé ou mauvais chemin) ; avec `EINVAL`, la valeur ou l'unité est invalide (par exemple `-1` n'est pas accepté partout pour `memory.max` ; la valeur `max` signifie illimité).
6. Si le cgroup est en mode `threaded`, `memory` — contrôleur de domaine — n'est pas disponible ; revenez à une hiérarchie de domaine pour la mémoire.

**Lien avec le diagnostic réel** : avant de conclure qu'une limite « ne fonctionne pas », vérifiez que le processus est bien dans le cgroup que vous lisez (`cat /proc/<pid>/cgroup`), que le contrôleur est distribué à chaque niveau et que vous n'avez pas écrit dans un parent alors que le processus vit dans un enfant. Les trois quarts des « limites ignorées » viennent d'un mauvais cgroup ou d'un `memory.max` écrit dans un autre chemin que celui du processus.

**Namespaces de cgroup.** Un namespace de cgroup (`cgroupns`) virtuaise la racine visible : un processus dans un namespace privé voit son cgroup de délégation comme `/sys/fs/cgroup` et lit `0::/` dans `/proc/self/cgroup`. Le montage `cgroup2` avec `nsdelegate` empêche un processus dans un namespace de remonter ou de modifier des cgroups situés hors de sa racine visible. Un conteneur qui tourne avec le namespace de l'hôte (`--cgroupns=host`) voit la vraie hiérarchie et, s'il a les droits, peut écrire dans les fichiers de contrôle de l'hôte : c'est une brèche d'isolation, pas un raccourci de diagnostic. Pour vérifier ce que voit un processus, comparez `cat /proc/<pid>/cgroup` et `cat /proc/<pid>/mountinfo | grep cgroup2` sur l'hôte et dans le conteneur.

**Commandes de base** :

```bash
mount | grep cgroup
ls /sys/fs/cgroup
cat /sys/fs/cgroup/cgroup.controllers
cat /sys/fs/cgroup/cgroup.subtree_control
cat /proc/self/cgroup
systemd-cgls
systemd-cgtop
```

**Lecture pas à pas des commandes de base.**

- `mount | grep cgroup` : vérifie le type de montage. En v2 pur, on attend `cgroup2 on /sys/fs/cgroup type cgroup2 (...)` ; en mode hybride, vous verrez aussi des montages `cgroup` v1 (`/sys/fs/cgroup/memory`, etc.). Si vous voyez des montages v1 mémoire, les fichiers `memory.max`/`memory.stat` décrits ici ne sont pas au même endroit (v1 utilise `memory.limit_in_bytes`, `memory.usage_in_bytes`, etc.). `stat -fc %T /sys/fs/cgroup` doit renvoyer `cgroup2fs` pour confirmer.
- `ls /sys/fs/cgroup` : montre les cgroups de premier niveau (`system.slice`, `user.slice`, etc.) et les fichiers de la racine (`cgroup.controllers`, `cgroup.subtree_control`, `cgroup.procs`, `cgroup.kill`, etc.).
- `cat /sys/fs/cgroup/cgroup.controllers` : contrôleurs **disponibles** à la racine. S'il manque `memory`, le contrôleur n'est pas compilé/activé dans le noyau ou le montage ne le supporte pas.
- `cat /sys/fs/cgroup/cgroup.subtree_control` : contrôleurs que la racine active pour ses enfants. Le format est une liste précédée de `+`/`-` en écriture, mais la lecture montre les contrôleurs actifs (`cpu memory pids ...`). Piège : un contrôleur listé dans `cgroup.controllers` n'est pas forcément dans `subtree_control` ; c'est `subtree_control` qui détermine ce que verront les enfants.
- `cat /proc/self/cgroup` : chemin logique du processus courant, au format `0::/chemin`. Dans un conteneur avec cgroupns privé, vous verrez souvent `0::/` même si, sur l'hôte, le processus est dans `/kubepods.slice/...`. C'est le décalage de point de vue qui piège le plus souvent.
- `systemd-cgls` : affiche l'arbre des cgroups et les processus qu'ils contiennent. Utile pour trouver le cgroup réel d'un service ou d'un conteneur ; `systemd-cgtop` affiche un classement dynamique par consommation (mémoire, CPU, I/O) mais ses chiffres sont agrégés et rafraîchis périodiquement, pas une source de vérité pour un diagnostic fin.

## 4.2 Le contrôleur mémoire : fichiers et sémantique

Dans un cgroup v2 avec le contrôleur `memory` activé :

| Fichier | Rôle |
|---|---|
| `memory.current` | Consommation actuelle (anon, file, shmem, slab comptabilisé, etc., selon les postes de `memory.stat`) |
| `memory.peak` | Pic observé depuis la création (utile pour dimensionner, à remettre à zéro par écriture si supporté) |
| `memory.max` | Limite dure : au-delà, reclaim puis OOM dans le cgroup |
| `memory.high` | Seuil de throttling : au-delà, reclaim plus agressif et ralentissement des allocations (pas d'OOM direct) |
| `memory.low` | Protection « best-effort » contre le reclaim des parents, tant que la pression reste sous le seuil |
| `memory.min` | Protection dure : la mémoire du cgroup n'est pas récupérée tant que cette quantité est disponible |
| `memory.swap.max` | Limite de swap pour le cgroup (défaut hérité/illimité selon parent) |
| `memory.swap.current` / `memory.swap.peak` | Usage et pic de swap |
| `memory.events` | Compteurs d'événements : `low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill` |
| `memory.events.local` | Événements du cgroup seul (sans les descendants) |
| `memory.stat` | Détail : `anon`, `file`, `kernel`, `kernel_stack`, `pagetables`, `slab`, `slab_reclaimable`, `slab_unreclaimable`, `sock`, `shmem`, `zswap`, `zswapped`, `file_mapped`, `file_dirty`, `file_writeback`, `anon_thp`, `shmem_thp`, `inactive_anon`, `active_anon`, `inactive_file`, `active_file`, `unevictable`, `workingset_*`, `pgfault`, `pgmajfault`, `pgrefill`, `pgscan`, `pgsteal`, `pgactivate`, `pgdeactivate`, `pglazyfree`, `pglazyfreed`, `thp_fault_alloc`, `thp_collapse_alloc`, `hugetlb`, etc. |
| `memory.numa_stat` | Répartition par nœud (`anon`, `file`, `kernel`, `shmem`, `unevictable`, `slab`, etc.) |
| `memory.oom.group` | Si `1`, le noyau tue tout le cgroup plutôt qu'un seul processus lors d'un OOM cgroup (utile pour pods) |
| `memory.reclaim` | Fichier d'écriture : demander un reclaim proactif d'un nombre d'octets (noyau 6.1+) |
| `memory.pressure` | PSI du cgroup (`some`, `full`) |
| `memory.zswap.*` / `memory.swap.high` | Selon version : gestion zswap et throttling swap |
| `memory.oom_control` (v1) | N'existe pas en v2 ; utiliser `memory.events`, `memory.oom.group`, `cgroup.freeze`/`cgroup.kill` |

**Comptabilité** : `memory.current` inclut la mémoire des processus (anon, file mappé, shmem, piles, tables de pages, slab associés, sockets, etc.) selon les règles du noyau. Le page cache est compté dans le cgroup qui a amené la page (ou celui qui l'a allouée), avec des subtilités : un fichier lu par un conteneur peut être compté dans son cgroup puis réattribué/changé lors de l'éviction ou du chargement par un autre. Les pages `shmem` sont comptées dans le cgroup créateur ; c'est pourquoi un volume `/dev/shm` partagé ou des `tmpfs` peuvent créer des surprises entre conteneurs. Le slab et les structures noyau sont partiellement comptés (`kernel`, `slab`, `sock`, `pagetables`) ; `memory.stat` détaille.

**Lire `memory.stat` sans additionner n'importe quoi.** Un relevé réel ressemble à ceci (octets) :

```text
anon                 314572800   # 300 Mio anonymes (tas, piles, mmap privés)
file                 209715200   # 200 Mio de page cache fichier, shmem inclus
kernel                83886080   # 80 Mio de mémoire noyau comptabilisée
kernel_stack           2097152   # 2 Mio de piles noyau des threads
pagetables              4194304   # 4 Mio de tables de pages
slab                   5242880   # 5 Mio de slab attribué à ce cgroup
sock                    131072   # 128 Kio de structures/buffers de sockets
shmem                 104857600   # 100 Mio de tmpfs/shmem, déjà compris dans `file`
file_mapped             1048576   # 1 Mio de page cache réellement mappé
file_dirty              262144   # 256 Kio sales à écrire
file_writeback               0
inactive_anon        104857600
active_anon          209715200
inactive_file        104857600   # candidat idéal au reclaim (propre, froid)
active_file           52428800
unevictable                  0
thp_fault_alloc              0
```

**Lecture pas à pas du relevé `memory.stat`.**

1. Commencez par les trois grands postes : `anon` (~314 Mio), `file` (~210 Mio) et `kernel` (~84 Mio). Leur somme (~608 Mio) donne l'ordre de grandeur de `memory.current`, aux postes et arrondis près. Si `memory.current` est très différent, vérifiez si des postes récents du noyau (zswap, hugetlb, etc.) existent dans votre version.
2. Dans `file`, repérez `shmem` (~100 Mio) : c'est une **partie** de `file`, pas un ajout. Les pages tmpfs ne sont pas adossées à un disque mais restent comptées dans le cache fichier pour le reclaim. Calculez le « file non-shmem » comme `file - shmem` (~110 Mio) si vous voulez la part de vrai page cache disque.
3. Dans `kernel`, repérez les sous-postes : `slab` (~5 Mio), `sock` (~128 Kio), `pagetables` (~4 Mio), `kernel_stack` (~2 Mio) sont déjà inclus dans `kernel` (~80 Mio). La différence `kernel - (slab + sock + pagetables + kernel_stack)` correspond à d'autres allocations noyau facturées (structures de pages, buffers, etc. selon les compteurs disponibles). Ne les additionnez pas à `kernel`.
4. Regardez les listes LRU : `inactive_anon` (~100 Mio), `active_anon` (~200 Mio), `inactive_file` (~100 Mio), `active_file` (~50 Mio). `inactive_file` propre est le candidat idéal au reclaim : si `memory.current` approche `memory.max` avec beaucoup d'`inactive_file`, le noyau pourra évincer sans OOM. Si `anon` domine et que `swap.max=0`, la récupération est beaucoup plus limitée.
5. Vérifiez `file_dirty` (~256 Kio) et `file_writeback` (0) : des pages sales bloquent l'éviction jusqu'à leur écriture. Un `file_dirty` élevé qui persiste sous `memory.max` explique un cgroup bloqué sur le reclaim alors qu'il a du « cache ».
6. Les compteurs `pgfault`, `pgmajfault`, `pgscan`, `pgsteal`, `thp_fault_alloc`, etc. sont **cumulatifs depuis la création du cgroup**. Lisez-les en delta entre deux relevés, jamais comme une valeur instantanée ; un `pgscan` élevé qui augmente en continu avec un `pgsteal` faible signale un thrashing ou un working set trop grand.

Trois règles de lecture évitent 90 % des erreurs. D'abord, `shmem` est un **sous-ensemble** de `file` : additionner `anon + file + shmem` double les pages tmpfs. Ensuite, `slab`, `sock`, `pagetables` et `kernel_stack` sont déjà compris dans `kernel` (et `memory.current` agrège anon + file + kernel, aux arrondis et postes près) ; additionner le détail et le total double une partie du noyau. Enfin, `memory.current` ne contient pas le swap : l'usage total d'un cgroup pour l'anonyme est borné par `memory.max` en RAM et par `memory.swap.max` pour la partie swappée ; le swap courant se lit dans `memory.swap.current`. Un cgroup avec `memory.max=200M` et `memory.swap.max=0` ne peut donc pas conserver plus de 200 Mio d'anonyme vivant et tuera un processus dès que l'anonyme approche la limite, alors qu'un `memory.swap.max=200M` lui permet de conserver jusqu'à 200 Mio d'anonyme en RAM et 200 Mio en swap, soit 400 Mio d'anonyme vivant au total, au prix d'I/O de swap.

Le reclaim décide à partir des listes `inactive_file`/`active_file` et `inactive_anon`/`active_anon` ; `workingset_refault_file` et `workingset_refault_anon` comptent les pages récupérées puis rechargées, signe que le working set dépasse la limite ou que le reclaim a évincé des pages encore utiles. `file_dirty` et `file_writeback` exposent le cache en attente d'écriture : s'ils persistent près de la limite, le cgroup peut être bloqué en reclaim et déclencher du PSI ou un OOM alors que la majorité du compteur est classée `file` récupérable. Les compteurs `pgscan`, `pgsteal`, `pgfault`, `pgmajfault` sont cumulatifs depuis la création du cgroup ; lisez-les en delta.

**Arbre de décision quand `memory.current` approche `memory.max`.** Un chiffre proche de la limite ne dit pas à lui seul s'il faut s'alarmer. Déroulez ces vérifications dans l'ordre :

1. **Composition** : lisez `memory.stat` et calculez les grands postes `anon`, `file` (dont `shmem`) et `kernel`. Si `file - shmem` propre et `inactive_file` dominent, une grande partie est évincable presque gratuitement. Si `anon` ou `shmem` dominent sans swap, la marge réelle est faible.
2. **Pages sales** : regardez `file_dirty` et `file_writeback`. Un cache propre est évincable ; un cache sale ne l'est qu'après écriture disque. Si `file_dirty` reste haut, la pression peut bloquer sur le stockage plus que sur la RAM.
3. **Événements et pression** : lisez `memory.events` en delta (`max`, `oom`, `oom_kill`) et `memory.pressure` (`some`/`full`). Des `max` qui augmentent sans `oom` signifient que le noyau a dû réclamer ; un `full` élevé signifie que les tâches attendent réellement.
4. **Swap** : lisez `memory.swap.current` et `memory.swap.max`. Si le swap est à zéro ou saturé, l'anonyme n'a nulle part où aller ; si le swap est actif, un `memory.current` stable peut cacher des swap-in/swap-out coûteux (`memory.pressure` monte, `pgmajfault` augmente).
5. **Hiérarchie** : remontez les parents et vérifiez leurs `memory.max`/`high`/`min` et leurs événements. Un cgroup tué peut avoir été victime d'une limite parent ou d'un OOM de parent alors qu'il avait de la marge.
6. **Action** : si la mémoire non récupérable est sous le pic normal et que la pression est nulle, ne changez rien ; si `anon`/`shmem` approchent la limite, réduisez le working set ou corrigez la limite avec une marge ; si `file_dirty` sature, corrigez le débit d'écriture ou le stockage ; si seulement `high` déclenche du throttling, ajustez `high` avant de toucher à `max`.

**Exemple chiffré de lecture complète.** Limite `memory.max=256M`, `memory.current=250M`. `memory.stat` indique `anon=120M`, `file=100M` dont `shmem=40M`, `kernel=30M`. Part récupérable en RAM : `file - shmem = 60M` de cache disque, plus éventuellement du shmem si le swap est autorisé. Si `swap.max=0`, les seuls 40M de shmem ne sont pas récupérables sans swap (ils peuvent rester en RAM et bloquer le reclaim), donc la mémoire non évincable immédiatement est `120 + 40 + 30 = 190M`, et il reste 60M de cache évincable. Le prochain pic d'anonyme de 70M évincera les 60M de cache puis atteindra `max` : `memory.events max` augmentera, puis l'OOM surviendra si l'anonyme continue de croître. À l'inverse, avec `file=100M` entièrement propre et non shmem et `anon=120M`, les 100M de cache sont évincables : le cgroup peut rester « plein » à 250M sans OOM tant que l'anonyme ne grossit pas. C'est exactement la différence entre « plein de cache » et « plein de mémoire vivante ».

**Événements et propagation hiérarchique.** `memory.events` agrège les événements du cgroup **et de ses descendants** ; `memory.events.local` ne compte que ceux du cgroup lui-même. Si un pod contient plusieurs conteneurs, l'OOM d'un conteneur incrémente `oom`/`oom_kill` dans le cgroup du conteneur, puis remonte dans le pod et dans les ancêtres. C'est souvent la seule trace après redémarrage : un conteneur tué et recréé peut avoir disparu avant votre enquête, mais le cgroup parent et `dmesg` gardent la trace. `memory.peak` suit le maximum atteint depuis la création ; il faut le remettre à zéro (par écriture `0`, si supporté) après une mise en service ou un changement de charge pour éviter qu'un ancien pic ne fausse indéfiniment l'analyse. `memory.events high` comptabilise les épisodes de throttling par `memory.high` : un compteur qui ne cesse d'augmenter en heures creuses signale un seuil mal placé ou une fuite.

**Hiérarchie** : les limites d'un enfant s'appliquent en plus de celles du parent ; un parent avec `memory.max` bas peut déclencher un OOM de ses descendants même si l'enfant a de la marge. `memory.low`/`min` protègent contre le reclaim exercé par les **ancêtres** ; ils ne protègent pas contre le dépassement de sa propre `memory.max`. `memory.high` est souvent plus utile qu'un `max` dur pour lisser la pression sans tuer, mais il peut throttler fortement.

**Exemple de création manuelle** (machine de test, root) :

```bash
cd /sys/fs/cgroup
echo '+memory' > cgroup.subtree_control
mkdir demo
echo '200M' > demo/memory.high
echo '256M' > demo/memory.max
echo '0' > demo/memory.swap.max
echo $$ > demo/cgroup.procs
# vérifier :
cat /proc/self/cgroup
cat demo/memory.current demo/memory.stat | head
```

**Lecture pas à pas de la création manuelle.**

- `cd /sys/fs/cgroup` puis `echo '+memory' > cgroup.subtree_control` : active `memory` pour les enfants de la racine. Le `+` ajoute le contrôleur sans retirer les autres ; l'écriture échoue si `memory` n'est pas dans `cgroup.controllers`, si le shell n'est pas root, ou si la règle no internal processes est violée (rare, la racine est traitée spécialement). Piège : ne faites pas cela à l'aveugle sur une racine de production ; les gestionnaires systemd/runtime le font déjà pour leurs sous-arbres.
- `mkdir demo` : crée le cgroup ; les fichiers `memory.current`, `memory.stat`, etc. apparaissent aussitôt parce que `memory` est disponible pour les enfants de la racine. L'écriture de `200M`/`256M` utilise les suffixes binaires du noyau (M = 1 024²). `echo '0' > demo/memory.swap.max` interdit le swap du cgroup : combiné à `memory.max=256M`, l'anonyme ne peut pas dépasser ~256 Mio et l'OOM cgroup survient dès que le reclaim ne suffit plus.
- `echo $$ > demo/cgroup.procs` : déplace le shell courant (`$$` est son PID) dans `demo`. **Tous les processus qu'il lancera ensuite hériteront de ce cgroup**. C'est pratique pour un test mais dangereux si le shell est votre shell de connexion : vous restez dans `demo` jusqu'à en sortir ; les processus shell existants ne sont pas déplacés, seul le shell et ses futurs enfants. Pour un test propre, utilisez un sous-shell `bash -c '...'` ou `systemd-run --scope` qui crée un cgroup transitoire et le nettoie.
- `cat /proc/self/cgroup` : doit montrer `0::/demo` (ou le chemin avec les slices systemd si vous êtes passé par systemd). `cat demo/memory.current` : lit le chiffre courant en octets (pas en Mio), comparez-le à la limite. `cat demo/memory.stat | head` : montre les postes ; `head` tronque, ne croyez pas que les compteurs importants sont forcément dans les 10 premières lignes. Pour un relevé ciblé, utilisez `grep -E '^(anon|file|shmem|slab|inactive_file|active_file) '`.

**Attention** : écrire `$$` dans `cgroup.procs` déplace le shell courant (et ses futurs enfants) dans `demo` ; pour un test, utilisez un sous-shell ou `systemd-run --scope -p MemoryMax=256M` et nettoyez ensuite (`rmdir demo` après avoir déplacé les processus). `systemd-run --user` ou `--scope` simplifie la création et la suppression.

**Nettoyage et `cgroup.kill`** : supprimer un cgroup vide (`rmdir`), ou écrire `1` dans `cgroup.kill` pour tuer tous les processus du sous-arbre (noyau 5.14+) — utile pour un runtime, mais brutal. `cgroup.freeze` (1/0) gèle les tâches du cgroup (utilisé pour le checkpoint/restore et la gestion d'incidents).

## 4.3 Délégation, runtimes et conteneurs

**Délégation** : pour qu'un service non-root puisse créer des cgroups enfants (par exemple un runtime de conteneurs rootless), le parent doit déléguer : `chown` du répertoire et des fichiers de contrôle à l'utilisateur, et l'utilisateur peut alors écrire `cgroup.subtree_control` et créer des sous-cgroupes. systemd `Delegate=yes` configure cela pour une unité ; le service doit avoir les droits sur les fichiers (`cgroup.procs`, `cgroup.threads`, `cgroup.subtree_control`, `cgroup.controllers` et les fichiers de contrôle des enfants). Les contrôleurs disponibles dans le sous-arbre dépendent de ce que le parent a activé ; la délégation ne donne pas accès à des contrôleurs non activés.

**Portée exacte de la délégation.** Donner les droits sur le répertoire délégué ne donne pas les droits sur le parent ni sur la racine : un service délégaté peut créer des enfants sous son propre cgroup, écrire leurs limites (`memory.max`, `memory.high`, etc.), y déplacer ses processus et utiliser `cgroup.kill` ou `cgroup.freeze` dans ce sous-arbre, mais ne peut pas élargir `cgroup.controllers` au-delà de ce que son parent a activé ni remonter ses tâches. Avec systemd, `Delegate=yes` (ou `Delegate=memory pids` pour restreindre) chown le répertoire de l'unité et les fichiers nécessaires ; sur les versions récentes, `DelegateSubgroup=group` place le processus principal dans un sous-cgroup `group` pour que l'unité elle-même puisse distribuer les contrôleurs sans violer la règle *no internal processes*. Un service qui utilise ce mode doit donc créer ses sous-cgroupes sous `group`, pas directement dans le cgroup de l'unité. Les étapes manuelles équivalentes consistent à créer un cgroup parent, activer les contrôleurs dans son `subtree_control`, puis `chown` récursivement la propriété du répertoire et des fichiers de contrôle à l'utilisateur cible ; vérifiez toujours avec `ls -l` et un test d'écriture réel, car un `chown` incomplet produit des `EACCES` trompeurs.

Les runtimes de conteneurs s'appuient sur ce contrat. Avec le driver systemd de kubelet/containerd, les cgroups sont créés sous forme d'unités/scopes transitoires gérés par systemd (`kubepods.slice`, puis `kubepods-burstable.slice`, puis un scope par pod), ce qui garantit que systemd et le runtime ne se marchent pas dessus et que les limites survivent aux redémarrages du runtime. Avec le driver `cgroupfs`, le runtime crée directement les répertoires sous le cgroup du pod ; cela fonctionne mais se combine mal avec la gestion systemd et complique la délégation, d'où la recommandation d'utiliser `systemd` sur cgroup v2. Dans les deux cas, le runtime écrit les limites dans le cgroup du conteneur, déplace le processus dans `cgroup.procs`, puis un namespace de cgroup permet au processus de voir ce sous-arbre comme sa racine. En rootless, l'utilisateur doit avoir reçu une délégation systemd (`systemd-run --user` ou un scope délégué) et un namespace utilisateur pour que `UID 0` dans le conteneur puisse écrire les fichiers de contrôle sans être root sur l'hôte.

**Docker/containerd** : chaque conteneur a son cgroup (souvent `/sys/fs/cgroup/system.slice/docker-<id>.scope` ou `kubepods.slice/...`), avec les limites passées (`--memory`, `--memory-swap`, `--memory-reservation`, `--oom-kill-disable` déconseillé). Le runtime écrit les limites, place le processus dans le cgroup et monte un namespace de cgroup (`cgroupns`) pour que le conteneur voie son propre sous-arbre. **Attention** : si vous montez `/sys/fs/cgroup` dans le conteneur avec `cgroupns=host`, le conteneur voit la hiérarchie de l'hôte et peut tenter de la modifier ; privilégiez les namespaces privés et les droits minimaux.

**Kubernetes** : le kubelet crée des cgroups pour les pods et les conteneurs, configure `memory.min/low` selon les requests (selon les fonctionnalités et la QoS), `memory.max` selon les limites, et utilise `memory.oom.group=1` pour les pods (selon configuration). Le détail est au Module 7.

**Pourquoi cgroups v2** : hiérarchie unique, règles cohérentes, contrôleurs modernes (PSI, `memory.high`, `memory.reclaim`, PSI par cgroup, Zoom), meilleure délégation, `cgroup.kill`, `memory.oom.group`. Les distributions modernes utilisent v2 par défaut ; en mode hybride, certaines fonctions manquent. Vérifiez `stat -fc %T /sys/fs/cgroup` (`cgroup2fs`) et `mount`.

## 4.4 TP 4 — Créer, déléguer et limiter un cgroup v2

**Objectif** : manipuler un cgroup v2 en toute sécurité sur une machine de test, lire ses compteurs et comprendre la délégation.

**Étape 1 — Inspection**. Relevez `cat /proc/self/cgroup`, `systemd-cgls`, `cat /sys/fs/cgroup/cgroup.controllers`, `cat /sys/fs/cgroup/cgroup.subtree_control`, `cat /sys/fs/cgroup/cgroup.type`. Vérifiez que c'est bien cgroup v2 (`stat -fc %T /sys/fs/cgroup`).

**Étape 2 — Création simple avec systemd-run** (plus sûr que manipuler le cgroup racine) :

```bash
systemd-run --scope --unit=memdemo -p MemoryMax=256M -p MemoryHigh=200M -p MemorySwapMax=0 \
  bash -c 'cat /proc/self/cgroup; sleep 60'
systemctl show memdemo -p ControlGroup -p MemoryMax -p MemoryHigh -p MemorySwapMax
```

Pendant le `sleep`, trouvez le cgroup (`systemd-cgls` ou `systemctl show -p ControlGroup`) et lisez `memory.current`, `memory.stat`, `memory.events`, `memory.pressure`. Créez un sous-cgroup si vous le souhaitez (avec `Delegate=yes` ou en root) et activez `+memory` dans `subtree_control`.

**Étape 3 — Limites en action**. Dans un sous-cgroup avec `memory.max=256M`, lancez un programme qui alloue 128 Mo puis 256 Mo, observez `memory.current`, `memory.events` (`high`/`max`), `memory.pressure`, `memory.peak`. Testez `memory.high` plus bas que `max` pour voir le throttling. Testez `memory.oom.group=1` et plusieurs processus dans le cgroup.

**Étape 4 — Délégation**. Créez un utilisateur de test ou utilisez un utilisateur non privilégié, configurez un cgroup parent avec `Delegate=yes` (ou `chown` manuel), vérifiez que l'utilisateur peut créer un enfant et écrire `memory.max` dans cet enfant, mais pas dans le parent non délégué. Notez les erreurs (`EACCES`, `EBUSY` si processus internes).

**Étape 5 — Nettoyage**. Quittez le scope, vérifiez que le cgroup est vide, supprimez-le (`rmdir` ou `systemctl stop memdemo`). Ne laissez pas de limites ou de processus orphelins.

**But de chaque étape et résultat à comprendre.**

- **Étape 1** : prendre la photo de l'état initial (type de cgroup, contrôleurs disponibles, position du shell). Sans cette étape, on ne sait pas si un échec vient du noyau (v1/hybride), du montage ou d'un contrôleur non distribué. Vous devez pouvoir dire si `/sys/fs/cgroup` est `cgroup2fs` et citer les contrôleurs disponibles à la racine.
- **Étape 2** : créer un scope systemd avec des limites est la méthode la plus sûre pour un TP, car systemd gère la hiérarchie, la délégation et le nettoyage. `systemd-run --scope` exécute la commande dans un cgroup transitoire ; `--unit=memdemo` lui donne un nom trouvable par `systemctl show`. Regardez `ControlGroup` pour obtenir le chemin réel, puis lisez `memory.current`, `memory.stat`, `memory.events`, `memory.pressure`. Comprenez que `MemoryHigh=200M` et `MemoryMax=256M` sont traduits en `memory.high` et `memory.max` dans le cgroup du scope.
- **Étape 3** : observer la différence entre **ralentir** et **tuer**. Avec `memory.high` bas, le programme ralentit (allocations freinées, `memory.events high` augmente) mais n'est pas tué tant que `memory.max` n'est pas franchi. Avec une demande qui dépasse `memory.max` et `swap.max=0`, le reclaim échoue, `memory.events` incrémente `max` puis `oom`/`oom_kill`, et le processus disparaît (code 137 dans systemd). Si plusieurs processus sont dans le cgroup, testez `memory.oom.group=1` : tout le groupe est tué au lieu d'une seule victime. Vous devez savoir lire la chronologie dans `memory.events` (cumulatif) et `memory.pressure`.
- **Étape 4** : tester la **délégation** et ses limites. Un utilisateur à qui l'on a donné un sous-arbre peut créer des enfants et écrire leurs limites, mais ne peut pas modifier le parent non délégué ni activer un contrôleur que le parent n'a pas distribué. Les erreurs typiques sont `EACCES` (droits insuffisants sur un fichier) et `EBUSY` (tentative de placer un processus dans un cgroup qui distribue des contrôleurs). Vous devez savoir à quel niveau créer le cgroup et quels fichiers `chown`/`Delegate=` couvrent.
- **Étape 5** : nettoyer complètement. Un cgroup ne peut pas être supprimé (`rmdir` → `EBUSY`) s'il contient encore des processus ou des sous-cgroupes. Vérifiez `cgroup.procs` vide et l'absence d'enfants ; `systemctl stop`/`--collect` nettoie les scopes systemd. L'objectif est d'éviter de laisser des limites actives sur un shell ou des processus orphelins.

**Grille de résultats du TP 4.** Consignez les valeurs relevées dans ce tableau et justifiez chaque écart :

| Observation | Étape 2 (`memory.high=200M`, `max=256M`) | Étape 3 (demande 300M, `oom.group=1`) | Ce qu'il faut savoir expliquer |
|---|---|---|---|
| `systemctl show -p ControlGroup` | chemin réel du scope | même type de chemin | Pourquoi `/proc/self/cgroup` dans un conteneur peut différer |
| `memory.current` vs `memory.max` | reste sous 256M, oscille | atteint 256M avant l'OOM | Un usage proche de `max` avec du cache n'est pas forcément une alerte |
| `memory.high` / `memory.max` effectifs | 209715200 / 268435456 octets | inchangés | Les suffixes `M` sont binaires (1 024²) |
| `memory.events` (`high`, `max`, `oom`, `oom_kill`) | `high` augmente le premier | `max` puis `oom`/`oom_kill` | Chronologie : `high` n'est pas une erreur ; `oom` est local à la contrainte |
| `memory.pressure` | `some` monte dès le throttling | `full` peut apparaître avant l'OOM | PSI mesure l'attente réelle, pas l'occupation |
| `memory.stat` (`anon`, `file`, `inactive_file`) | `anon` domine | `anon` ≈ la limite, `file` résiduel | L'anonyme sans swap n'est pas récupérable |
| Code de sortie / statut | service encore vivant | `137`/`KILL`, événement OOM | `137 = 128 + 9` (SIGKILL) ; corréler avec les événements |
| Nettoyage | `cgroup.procs` vide, `rmdir` OK | cgroup vide après arrêt | Un cgroup non vide ne peut pas être supprimé |

**Critères de réussite** : vous savez créer un cgroup, activer un contrôleur pour ses enfants, déléguer, lire les compteurs et expliquer `memory.high` vs `memory.max`.

### Programme et commandes prêts à copier

Ce programme alloue et touche un nombre configurable de MiB, puis attend. Il sert à peupler un cgroup et à lire ses compteurs pendant qu'il est vivant.

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    size_t mb = argc > 1 ? strtoul(argv[1], NULL, 10) : 128;
    int hold = argc > 2 ? atoi(argv[2]) : 30;
    char **chunks = calloc(mb, sizeof(*chunks));
    if (!chunks) { perror("calloc"); return 1; }
    for (size_t i = 0; i < mb; i++) {
        chunks[i] = malloc(1UL << 20);
        if (!chunks[i]) { perror("malloc"); return 1; }
        memset(chunks[i], 1, 1UL << 20);
        if ((i + 1) % 32 == 0) printf("%zu MiB touchés\n", i + 1);
    }
    printf("pid=%d maintenu %d s\n", getpid(), hold);
    fflush(stdout);
    sleep(hold);
    return 0;
}
```

**Lecture pas à pas du programme `cgalloc`.**

1. `mb` est le nombre de Mio à allouer (par défaut 128), `hold` la durée d'attente en secondes. `chunks = calloc(mb, sizeof(*chunks))` réserve un tableau de pointeurs pour conserver les blocs alloués jusqu'à la fin : sans ce tableau, le compilateur ou l'allocateur pourrait réutiliser/libérer les blocs et le test ne maintiendrait pas la pression.
2. Pour chaque MiB, `malloc(1UL << 20)` demande 1 Mio ; au-delà du seuil `M_MMAP_THRESHOLD` de glibc (souvent 128 Kio), chaque allocation est un `mmap` anonyme privé distinct. `memset(chunks[i], 1, 1UL << 20)` **touche toutes les pages** : c'est ce qui transforme les VMA en pages résidentes et déclenche la facturation dans le cgroup (`anon`). Sans `memset`, `memory.current` bougerait à peine.
3. Le message tous les 32 Mio permet de suivre la progression pendant que vous lisez `memory.current` ; `fflush(stdout)` évite que la sortie soit bufferisée et invisible dans les logs. Le `sleep(hold)` garde le processus vivant pour l'inspection ; une fois le programme terminé, ses pages sont libérées et `memory.current` chute (si le cgroup n'a pas d'autre usage).
4. Dans un cgroup avec `memory.high=180M` et `memory.max=256M`, le programme demande 220 Mio : vers 180 Mio, le noyau commence à throttler et à réclamer ; le programme peut encore progresser jusqu'à 256 Mio, mais lentement. Si la demande dépasse 256 Mio sans swap, le reclaim ne peut pas satisfaire l'allocation : OOM cgroup, processus tué. Vous devez observer `memory.events high` avant `max`, `max` avant `oom`, et `memory.pressure` augmenter dès le throttling.

Compilez, créez un scope systemd limité, puis inspectez le cgroup :

```bash
gcc -O2 -Wall -Wextra -o /tmp/cgalloc /tmp/cgalloc.c
sudo systemd-run --unit=cgdemo --collect \
  -p MemoryHigh=180M -p MemoryMax=256M -p MemorySwapMax=0 \
  /tmp/cgalloc 220 60
CG=$(systemctl show -p ControlGroup --value cgdemo.service | sed 's#^/##')
echo "/sys/fs/cgroup/$CG"
for f in memory.current memory.peak memory.high memory.max memory.events memory.pressure; do
  echo "== $f =="
  cat "/sys/fs/cgroup/$CG/$f"
done
grep -E 'anon |file |shmem |slab |inactive_file |active_file' "/sys/fs/cgroup/$CG/memory.stat"
sudo systemctl stop cgdemo.service
```

**Lecture pas à pas des commandes du TP.**

- `gcc ... -o /tmp/cgalloc /tmp/cgalloc.c` compile le programme. `systemd-run --unit=cgdemo --collect -p MemoryHigh=180M -p MemoryMax=256M -p MemorySwapMax=0 /tmp/cgalloc 220 60` lance un service transitoire nommé `cgdemo.service` qui s'exécute dans son propre cgroup, avec `memory.high=180M`, `memory.max=256M`, `memory.swap.max=0`, et demande 220 Mio pendant 60 s. `--collect` nettoie automatiquement l'unité après son arrêt, mais pas avant que vous ayez lu les compteurs. L'option `-p MemorySwapMax=0` est importante : sans elle, un swap hérité du parent pourrait absorber l'anonyme et masquer l'OOM.
- `CG=$(systemctl show -p ControlGroup --value cgdemo.service | sed 's#^/##')` récupère le chemin réel du cgroup (sans le `/` initial) et `echo "/sys/fs/cgroup/$CG"` l'affiche. Piège : le chemin peut contenir des slices (`system.slice/cgdemo.service`), ne le reconstruisez pas à la main. Si `CG` est vide, l'unité n'a pas démarré ; lisez `systemctl status cgdemo`.
- La boucle `for f in memory.current memory.peak memory.high memory.max memory.events memory.pressure; do ...` lit chaque fichier et imprime son contenu. `memory.high` et `memory.max` montrent les limites effectives en octets (200M s'affiche `209715200` etc.) ; `memory.current` l'usage courant ; `memory.peak` le maximum atteint ; `memory.events` les compteurs d'événements (agrégés avec les descendants) ; `memory.pressure` les lignes `some`/`full`.
- `grep -E 'anon |file |shmem |slab |inactive_file |active_file' "/sys/fs/cgroup/$CG/memory.stat"` : affiche la composition. Avec `cgalloc`, `anon` doit dominer ; si `file` domine, le programme n'a pas encore touché les pages ou le cgroup contient autre chose. Les motifs incluent l'espace après le nom pour éviter de matcher `anon_thp`, etc. ; adaptez-les selon votre version.
- `sudo systemctl stop cgdemo.service` arrête le service et libère la mémoire ; vérifiez que le cgroup disparaît ou est vide. Si vous ajoutez `-p MemoryOOMGroup=yes` et demandez 300 Mio, le noyau tue tout le cgroup ; `memory.events` montre `oom_group_kill` (selon version) et `systemctl status` un code 137. Piège : si le programme termine avant que vous lisiez les compteurs (durée `hold` trop courte), `memory.current` sera retombé à zéro ; utilisez une durée suffisante ou lisez en continu.

`memory.max=256M` est la limite dure ; `memory.high=180M` déclenche le reclaim et le throttling avant d'atteindre `max`. Le programme demande 220 MiB : il doit ralentir autour de `high`, mais peut encore progresser jusqu'à `max`. Regardez `memory.events` (`high`, `max`) augmenter. Pour tester `memory.oom.group=1`, ajoutez `-p MemoryOOMGroup=yes` et une demande supérieure à `max` (par exemple `300`) : le noyau tue alors tout le cgroup plutôt qu'un seul processus.

Si `systemd-run` n'est pas disponible (conteneur sans systemd), créez le cgroup à la main sur une machine de test :

```bash
sudo mkdir -p /sys/fs/cgroup/cgdemo
echo '+memory' | sudo tee /sys/fs/cgroup/cgroup.subtree_control
echo 256M | sudo tee /sys/fs/cgroup/cgdemo/memory.max
echo 180M | sudo tee /sys/fs/cgroup/cgdemo/memory.high
echo 0 | sudo tee /sys/fs/cgroup/cgdemo/memory.swap.max
sudo sh -c 'echo $$ > /sys/fs/cgroup/cgdemo/cgroup.procs; exec /tmp/cgalloc 220 60'
```

**Lecture pas à pas de la variante manuelle.**

- `sudo mkdir -p /sys/fs/cgroup/cgdemo` crée le cgroup sous la racine. Il faut d'abord que `memory` soit activé dans `/sys/fs/cgroup/cgroup.subtree_control` (commande suivante) pour que les fichiers `memory.*` apparaissent dans `cgdemo`. Piège : si vous créez un cgroup sous un slice qui n'a pas `+memory` dans son `subtree_control`, le répertoire existe mais les fichiers mémoire peuvent manquer ou l'écriture échoue.
- `echo '+memory' | sudo tee /sys/fs/cgroup/cgroup.subtree_control` : le `tee` avec `sudo` évite le problème de redirection où le shell ouvrirait le fichier sans root. `echo 256M | sudo tee .../memory.max` écrit la limite dure ; `echo 180M` la limite de throttling ; `echo 0` interdit le swap.
- `sudo sh -c 'echo $$ > .../cgroup.procs; exec /tmp/cgalloc 220 60'` : le sous-shell `sudo sh -c` exécute `echo $$` (PID du shell enfant) puis `exec` remplace le shell par `cgalloc` **dans le même cgroup**. Sans `exec`, le shell resterait dans le cgroup et le programme serait un enfant ; avec `exec`, le PID reste le même et le processus est bien dans `cgdemo`. Piège : les guillemets simples empêchent le shell appelant d'expandre `$$` ; c'est le shell de `sudo` qui doit l'expandre pour écrire son propre PID.
- Après le test, vérifiez `cat /sys/fs/cgroup/cgdemo/cgroup.procs` (doit être vide) puis `sudo rmdir /sys/fs/cgroup/cgdemo` ; si `EBUSY`, tuez les processus restants (`cgroup.kill` ou `kill`) ou déplacez-les. Ne laissez pas `cgdemo` accroché à votre shell si vous avez testé sans sous-shell.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `echo '+memory' > cgroup.subtree_control` échoue | Contrôleur non disponible ou processus dans le cgroup | Lire `cgroup.controllers`, déplacer les processus, vérifier le parent |
| `EBUSY` en écrivant `cgroup.procs` | No internal process : contrôleurs distribués dans le parent | Déplacer les processus dans un enfant ou retirer le contrôleur du `subtree_control` |
| Imposible de créer un cgroup | cgroup v1/hybride, système de fichiers en lecture seule | Vérifier `mount`, `stat -fc %T`, options de montage |
| `memory.high` ne déclenche pas d'OOM | C'est un seuil de throttling, pas une limite dure | Utiliser `memory.max` pour une limite dure, surveiller `events`/`pressure` |
| `memory.max` impossible à écrire | Contrôleur absent, processus interne, valeur invalide | Vérifier `cgroup.controllers`, le type de cgroup et la syntaxe |
| Limites sans effet dans un conteneur | cgroupns host/privé, limites écrites au mauvais niveau | Lire `/proc/self/cgroup`, `systemd-cgls`, vérifier le chemin réel |

## 4.5 Vérifiez votre compréhension

1. Pourquoi ne peut-on pas mettre de processus dans un cgroup qui distribue des contrôleurs à ses enfants ?
2. Quelle différence entre `cgroup.controllers` et `cgroup.subtree_control` ?
3. Pourquoi `memory.high` est-il parfois préférable à `memory.max` pour un service ?
4. Comment un processus non-root peut-il gérer ses propres cgroups ?
5. Pourquoi `memory.current` peut-il différer de la somme des RSS des processus du cgroup ?

**Éléments de réponse**

1. Parce que la règle « no internal processes » garantit que les ressources d'un cgroup sont réparties uniquement entre ses enfants lorsque des contrôleurs y sont distribués
    - Sinon la sémantique de répartition serait ambiguë.

2. `cgroup.controllers` liste les contrôleurs disponibles pour ce cgroup (hérités du parent) :
    - `cgroup.subtree_control` liste ceux que ce cgroup a activés pour ses enfants (et qui deviennent disponibles pour eux).

3. Parce qu'il permet de throttler et de déclencher du reclaim avant d'atteindre une limite dure, lissant la pression sans tuer de processus :
    - Mais il peut réduire fortement les performances, donc il se choisit avec des mesures et des marges.

4. Par délégation : le parent active les contrôleurs et donne les droits sur les fichiers de contrôle et `cgroup.procs`/`subtree_control` de son sous-arbre (ou via systemd `Delegate=yes`).

5. Parce que `memory.current` inclut aussi la comptabilité du noyau (slab, piles, tables de pages, sockets), le page cache, shmem, et applique des règles de comptabilité différentes du RSS
    - Certains pages partagées sont comptées une seule fois ou dans un autre cgroup.


> **À retenir**
> - **Hiérarchie unique, contrôleurs distribués** : comprendre `controllers`/`subtree_control` et la règle des processus internes.
> - **`memory.current/stat/events/peak/pressure`** sont les yeux du contrôleur mémoire.
> - **`high` throttlé, `max` tue, `low/min` protègent, `swap.max` borne le swap, `oom.group` tue le groupe.**
> - **Déléguez proprement** ; ne donnez pas accès à la hiérarchie de l'hôte depuis un conteneur non privilégié.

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

### Prérequis et vocabulaire

Ce module est le cœur du diagnostic de pression mémoire. Il suppose acquis le chapitre 0 (P.6 types de pages, P.8 swap/reclaim/overcommit/PSI, P.9 comptabilité, P.10 cgroups v2) et les modules 1 à 4. Voici les termes à maîtriser avant de continuer :

- **Reclaim** : processus par lequel le noyau libère des pages physiques (éviction de page cache propre, writeback de pages sales, swap de l'anonyme/shmem, libération de slab récupérable). Ce n'est pas synonyme de « tuer un processus » ; l'OOM est le dernier recours.
- **LRU** : listes de pages (`active_anon`, `inactive_anon`, `active_file`, `inactive_file`, `unevictable`) qui ordonnent les candidates au reclaim ; une page récemment utilisée est promue, une page froide est candidate à l'éviction.
- **kswapd / reclaim direct / `allocstall`** : `kswapd` est un thread noyau par nœud NUMA qui récupère en arrière-plan ; le **reclaim direct** s'exécute dans le processus qui alloue quand la pression est trop forte, ce qui bloque l'application et incrémente `allocstall`.
- **Watermark (`min`/`low`/`high`)** : seuils de pages libres par zone NUMA, dérivés de `vm.min_free_kbytes`. Sous `low`, `kswapd` est réveillé ; sous `min`, seules les allocations d'urgence et le reclaim direct peuvent progresser. Ce ne sont pas des limites de cgroup.
- **Compaction** : déplacement de pages mobiles pour créer un bloc contigu (souvent pour THP/hugetlb) ; peut bloquer ou échouer et créer des pics de latence.
- **Overcommit** : politique d'acceptation des réservations virtuelles (`vm.overcommit_memory` = 0 heuristique, 1 toujours, 2 strict). Le risque est la **faute différée** : le processus meurt ou échoue au moment où il touche la mémoire, pas à la réservation.
- **OOM global / OOM de cgroup** : l'OOM global intervient quand le nœud NUMA n'a plus de mémoire récupérable (`CONSTRAINT_NODE` dans `dmesg`) ; l'OOM de cgroup intervient quand un cgroup atteint `memory.max` sans reclaim possible (`CONSTRAINT_MEMCG`).
- **`memory.high`, `memory.max`, `memory.low`, `memory.min`, `memory.swap.max`** : respectivement seuil de throttling, limite dure, protection best-effort, protection dure, plafond de swap. Relire le module 4 pour la sémantique exacte.
- **`memory.oom.group`** : si `1`, un OOM de cgroup tue toutes les tâches du cgroup au lieu d'une seule ; recommandé pour les conteneurs/pods dont tous les processus partagent le même cycle de vie.
- **`oom_score` / `oom_score_adj`** : score calculé par `oom_badness()` (taille résidente, swap, tables de pages, etc.) modulé par un ajustement de -1000 à +1000 ; `-1000` rend la tâche inéligible à l'OOM global mais ne protège pas d'un OOM de cgroup, d'un `cgroup.kill` ou d'un `SIGKILL`.
- **PSI (`some`, `full`)** : `some` = au moins une tâche retardée ; `full` = toutes les tâches non inactives retardées. `memory.pressure` (cgroup) et `/proc/pressure/memory` (nœud) exposent `avg10/avg60/avg300` et `total` (cumul en µs).
- **Refault / `workingset_refault`** : page évincée puis rechargée rapidement ; un compteur de refault élevé signifie que le working set dépasse la mémoire disponible ou que le reclaim a évincé des pages encore utiles.
- **`memory.reclaim`** : fichier d'écriture permettant de demander un reclaim proactif (best-effort) d'un nombre d'octets dans un cgroup (noyau 6.1+).
- **`memory.events` / `memory.events.local`** : compteurs d'événements (`low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill`) ; le premier agrège les descendants, le second ne compte que le cgroup lui-même. Toujours lus en delta car cumulatifs depuis la création.

Renvois : P.8 du chapitre 0 pour le modèle de reclaim/swap/PSI, module 1 pour `oom_score_adj`, module 4 pour `memory.max`/`high`/`low`/`min` et `memory.stat`.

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

**Chronologie complète d'une allocation qui déclenche du reclaim, pas à pas.** Reprenons le cas d'un service qui écrit 1 Mio de plus alors que le nœud est sous pression :

1. Le processus appelle `malloc`/`memset` : le noyau tente d'obtenir une page depuis le buddy allocator. Tant qu'il y a des pages libres au-dessus du watermark `low`, l'allocation est rapide et il ne se passe rien de visible.
2. La zone passe sous `low` : le noyau réveille `kswapd` pour le nœud. `kswapd` commence à scanner les LRU en arrière-plan et `pgscan`/`pgsteal` augmentent, sans bloquer le processus.
3. Le besoin est immédiat et les pages libres manquent : le processus entre en **reclaim direct**. Il évince d'abord les pages de fichier propres et froides (`inactive_file`), ce qui est presque gratuit : `pgsteal` progresse.
4. S'il rencontre des pages sales, il lance ou attend leur writeback (`file_dirty`/`file_writeback`, I/O disque). C'est ici que la latence peut passer de quelques microsecondes à plusieurs millisecondes, voire plus si le disque est saturé.
5. S'il doit récupérer de l'anonyme et que le swap est autorisé, il écrit vers le swap puis libère la page ; sans swap (`swap.max=0` ou pas de swap), les pages anonymes ne sont **pas** récupérables.
6. Si l'allocation demandait un ordre élevé (THP, hugetlb, gros buffer), le noyau tente la **compaction** avant de se replier sur un ordre plus faible ou d'échouer. Cela peut ajouter un pic de CPU et de latence (`compact_stall`).
7. Si après plusieurs passes le reclaim ne libère rien de plus (mémoire non récupérable, `mlock`, shmem sans swap, cgroup à `max`), l'allocation échoue ou l'OOM intervient. Dans un cgroup, c'est l'OOM de cgroup ; sur le nœud, l'OOM global. Le processus peut aussi recevoir `ENOMEM`/`NULL` selon le contexte, mais un `memset` sur une page déjà réservée se termine souvent par un OOM plutôt qu'un retour d'erreur.

**Exemple chiffré : lire `allocstall` et `pgsteal`.** Sur un nœud de 8 Gio, un service lit en boucle 2 Gio de fichiers et alloue 5 Gio d'anonyme sans swap. Au début, le cache de 2 Gio est évincé sans douleur : `pgscan` et `pgsteal` augmentent ensemble, `pgsteal` porte surtout sur `file`, `allocstall` reste faible. Quand il ne reste plus que de l'anonyme et du noyau non récupérable, `pgscan` continue mais `pgsteal` stagne, `allocstall` explose et le reclaim direct devient visible dans la latence, puis l'OOM global ou de cgroup intervient. **Erreur fréquente** : conclure « il y a encore 1 Gio de cache, donc pas de problème » sans regarder si ce cache est propre, sale ou composé de shmem non swappable. **Lien avec le diagnostic réel** : sur une fenêtre, comparez les deltas de `pgscan`, `pgsteal` et `allocstall` ; un ratio `pgsteal/pgscan` qui s'effondre avec `allocstall` qui monte est le signe d'une mémoire de plus en plus difficile à récupérer, bien avant que l'OOM ne soit visible.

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

**Tableau de synthèse des réglages et de leur effet.** Pour choisir un réglage, il faut savoir ce qu'il change et ce qu'il ne change pas :

| Réglage | Ce qu'il fait | Observable principal | Erreur fréquente | Bon usage |
|---|---|---|---|---|
| `memory.max` | Limite dure : reclaim puis OOM de cgroup si insuffisant | `memory.current` plafonne, `memory.events` `max`/`oom`/`oom_kill` | Le fixer au niveau du régime sans marge de pic | Pic soutenu + marge, testé sous charge |
| `memory.high` | Frein : reclaim agressif et endormissement des allocations au-dessus du seuil | `memory.events high`, `memory.pressure` (`some`/`full`) montent, latence | Le fixer sous le working set normal (throttling permanent) | Lisser un service sans le tuer, avec marge sous `max` |
| `memory.low` | Protection best-effort des pages du cgroup face au reclaim des frères | Reclaim épargne le groupe tant que la pression reste modérée | Croire que c'est une garantie absolue | Charges importantes non contractuelles |
| `memory.min` | Protection dure : le reclaim ne descend pas sous `min` | Pages protégées même sous pression | Additionner des `min` > RAM réelle | Charges critiques, somme des `min` ≤ mémoire garantie |
| `memory.swap.max` | Plafonne le swap du cgroup (`0` = pas de swap) | `memory.swap.current`/`memory.swap.events` | Croire que `0` évite l'OOM (il le rapproche) | Dimensionner le swap quand la latence le permet |
| `memory.oom.group` | Tue tout le cgroup au lieu d'un processus | `memory.events oom_group_kill` | Laisser survivre un sidecar après la mort du principal | Conteneurs/pods à cycle de vie unique |
| `memory.reclaim` | Demande un reclaim proactif d'un volume | `memory.current` et `memory.stat` après écriture | Boucler dessus sur le hot path | Rendre du cache après un batch ou tester |

**Dimensionner `high` et `max` pas à pas.** (1) Mesurez le **working set** réel (anon + shmem + noyau attribué + cache actif) et non le seul `Rss` sur plusieurs minutes de charge normale. (2) Relevez le **pic soutenu** sur au moins un cycle complet (journée, batch, déploiement). (3) Fixez `memory.max` au-dessus du pic soutenu avec une marge explicite ; par exemple pour un service décrit dans le TP, 120 Mio de working set anon en régime, pic à 180 Mio et 200 Mio de cache utile : le pic total peut atteindre 180 + 200 + noyau, mais le cache propre est récupérable ; dimensionnez surtout l'anonyme non swappable (180 Mio + marge) et vérifiez le comportement avec `swap.max=0`. (4) Placez `memory.high` entre le régime soutenu et `max`, par exemple 160-180 Mio si l'anonyme de régime est 120 Mio et le pic 180, pour lisser avant la limite dure sans throttler en permanence. (5) Testez avec un générateur de charge et lisez `memory.events`, `memory.pressure` et la latence : si `high` s'incrémente en permanence au repos, il est trop bas ; si `oom` apparaît avant tout `high`, il n'y a pas de marge ou `high` est trop proche de `max`. **Erreur fréquente** : fixer `max` au pic observé pendant un incident, sans marge, ce qui rend le service fragile au prochain pic ; ou fixer `max` à la somme des limites des conteneurs sans vérifier la capacité du parent et du nœud.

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

**Lire `memory.pressure` et `memory.events` ensemble, pas à pas.** (1) Relevez `memory.pressure` et `memory.events` à `T0`, puis à `T1` après un intervalle connu (par exemple 60 s). (2) Calculez les deltas des compteurs d'événements : `Δhigh = high(T1) - high(T0)`, etc. Un compteur qui ne bouge pas ne témoigne d'aucun nouvel épisode, même si sa valeur absolue est élevée (c'est un cumul depuis la création du cgroup). (3) Pour le PSI, calculez la fraction de temps d'attente sur la fenêtre : `Δtotal / Δt` (avec `total` en microsecondes et `Δt` en microsecondes donne un ratio ; multipliez par 100 pour un pourcentage). `avg10` donne la tendance des 10 dernières secondes, `avg60` celle de la dernière minute ; un `avg10` bien supérieur à `avg300` signale un épisode récent. (4) Interprétez la combinaison : `high` seul qui augmente = le frein fonctionne, le service ralentit mais survit ; `max` qui augmente = la limite dure a été atteinte et le reclaim a été déclenché ; `oom`/`oom_kill` qui augmentent = une victime a été choisie ; `some` qui monte sans `full` = certaines tâches attendent ; `full` non nul = toutes les tâches non inactives sont bloquées. (5) Corrélez avec `memory.stat` (`anon`, `file`, `file_dirty`, `inactive_file`) et `vmstat` (`allocstall`, `pgscan`, `pgsteal`) pour savoir **ce qui** a causé l'attente. (6) Agissez selon la cause : cache propre → rien à faire si la latence reste bonne ; cache sale → améliorer le stockage ou lisser les écritures ; anonyme sans swap → réduire le working set ou augmenter `max`/autoriser le swap ; `high` trop bas → le remonter. **Erreur fréquente** : alerter sur la valeur absolue de `memory.events` sans delta, ou regarder `memory.current` seul et manquer un `full` élevé qui explique la latence. **Lien avec le diagnostic réel** : un service qui devient lent avec `memory.current` stable et `memory.events high` qui grimpe est freiné par `high`, pas en fuite ; un service qui meurt avec `memory.current` collé à `max` et `anon` ≈ `max` a un working set incompatible avec la limite.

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

**Comment le noyau choisit la victime, pas à pas.** (1) Le déclencheur est identifié : `CONSTRAINT_MEMCG` pour un cgroup, `CONSTRAINT_NODE` pour un nœud, éventuellement `CONSTRAINT_CPUSET`. Le domaine de sélection est le cgroup fautif (et ses descendants) ou le nœud. (2) Pour chaque tâche éligible du domaine, `oom_badness()` calcule un score à partir des pages résidentes (anon, fichier, shmem), du swap utilisé et des tables de pages, normalisé par la taille du domaine, puis ajoute `oom_score_adj`. Une tâche avec `oom_score_adj=-1000` a un score nul et n'est pas retenue pour l'OOM global ; elle reste exposée à un OOM de cgroup, à `oom.group` ou à un `SIGKILL`. (3) La tâche au score le plus élevé est choisie, avec un facteur d'âge/priorité historique qui favorise les gros consommateurs. (4) Si `memory.oom.group=1`, le noyau ne s'arrête pas à une tâche : il tue toutes les tâches du cgroup et incrémente `oom_group_kill` ; sinon il tue une seule tâche et incrémente `oom_kill`. (5) `oom_reaper` libère le `mm` de la victime sans attendre la fin complète de sa mort, ce qui explique qu'un OOM puisse être suivi d'un second OOM si une autre tâche consomme encore trop pendant la libération. (6) Le processus meurt avec `SIGKILL` (code 137) ; le runtime/redémarre selon sa politique.

**Exemple chiffré : trois processus dans un cgroup de 300 Mio.** Un pod contient un processus principal (200 Mio d'anonyme), un sidecar (60 Mio) et un petit helper (10 Mio), soit 270 Mio ; le pic suivant pousse le cgroup à 300 Mio sans swap et sans cache récupérable. Le reclaim ne peut rien libérer : l'OOM de cgroup choisit d'abord le processus principal (score le plus élevé, 200 Mio). Sans `oom.group`, le sidecar et le helper survivent, le pod reste dans un état incohérent jusqu'au redémarrage ou au prochain OOM. Avec `oom.group=1`, les trois processus sont tués ensemble : le conteneur redémarre proprement, mais le sidecar est aussi tué. Si ce sidecar était critique et devait survivre, il ne fallait pas le mettre dans le même cgroup de cycle de vie (ou il faut accepter que le pod soit l'unité de vie). **Erreur fréquente** : protéger le processus principal avec `oom_score_adj=-1000` en croyant qu'il survivra à un OOM de cgroup ; cela ne le protège que de l'OOM global. La bonne réponse est de dimensionner `max` au-dessus du pic, de réduire le working set, ou de sortir le processus du cgroup concerné.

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

**But de chaque étape :**

- **Étape 1** : provoquer un OOM de cgroup contrôlé et identifier la différence entre `high`, `max`, `oom` et `oom_kill` dans `memory.events`, ainsi que le pic (`memory.peak`) et la victime. C'est le scénario de référence.
- **Étape 2** : isoler l'effet de `memory.high` sans `max` (ou avec `max` plus haut), pour comprendre le **throttling** et la latence avant toute mise à mort. Vous devez voir `events high` augmenter avant tout OOM.
- **Étape 3** : ajouter du **page cache** et comparer `anon`/`file` ; montrer que le cache propre est récupérable sans tuer, puis tester `min`/`low` avec deux cgroups concurrents pour observer la protection hiérarchique.
- **Étape 4** : tester `memory.reclaim` sur du cache propre et sur une demande supérieure au récupérable, pour distinguer « reclaim partiel best-effort » et « échec/demande ignorée ».
- **Étape 5** : transformer les observations en **chronologie** et en **dimensionnement** justifié (working set anon 120 Mio, pic 180 Mio, 200 Mio de fichiers lus) ; c'est l'objectif pédagogique final : décider d'un `high`, d'un `max`, d'un `swap.max` et d'un `oom.group` avec des marges.

**Étape 1**. Créez un cgroup/scope avec `memory.max=200M`, `memory.swap.max=0`, `memory.oom.group=1`. Lancez un programme qui alloue des pages anonymes par blocs de 1 Mo toutes les 100 ms et les touche, jusqu'à atteindre 300 Mo, en affichant l'usage toutes les secondes (ou lisez `memory.current` en parallèle). Observez `memory.current`, `memory.events`, `memory.pressure`, `memory.stat`, `memory.peak` pendant l'expérience. Notez le moment où l'OOM survient et le processus tué.

**Étape 2**. Refaites avec `memory.high=150M` et `memory.max=200M` (ou pas de max) : observez le throttling, `memory.events high`, la latence des allocations (mesurez le temps par pas de 1 Mo). Combien de temps le programme met-il à dépasser 150 Mo ? Que se passe-t-il sans `max` ?

**Étape 3**. Ajoutez du page cache : lisez un fichier de 300 Mo dans le même cgroup (ou mappez-le) en même temps que l'allocation anonyme. Observez la composition `anon`/`file` et le reclaim. Puis testez avec `memory.min`/`low` sur un cgroup protégé et un cgroup « agresseur » sous pression : lequel est récupéré ?

**Étape 4**. Testez `memory.reclaim` : écrivez par exemple `50M` dans `memory.reclaim` après avoir rempli du page cache ; observez `file` diminuer et `memory.events`/`memory.pressure`. Que se passe-t-il si vous demandez plus que la mémoire récupérable ?

**Étape 5**. Rédigez une chronologie : événements, compteurs, processus tués, latence observée. Proposez un dimensionnement (`high`, `max`, `swap.max`, `oom.group`) pour un service dont le working set anon est de 120 Mo, le pic à 180 Mo, et qui lit 200 Mo de fichiers.

**Grille de résultats à consigner.** Remplissez ce tableau pendant les étapes, puis écrivez une phrase de diagnostic par ligne :

| Mesure | Étape 1 (`high=150M`, `max=200M`) | Étape 2 (`max` retiré ou plus haut) | Étape 3 (avec cache) | Ce qu'il faut savoir expliquer |
|---|---|---|---|---|
| `memory.current` max observé | ≈ 200 Mio au plus haut | reste sous la nouvelle limite, oscille autour de `high` | ≈ `max` avec cache, `anon` stable | Le cache comble la limite sans être de la mémoire vivante |
| `memory.peak` | ≈ limite (200 Mio) | dépend de la nouvelle limite | ≈ limite | Le pic est un maxima jamais décroissant depuis la création |
| `memory.events` `high` | augmente avant l'OOM | augmente fortement, sans `oom` | peut rester bas si `max` seul | `high` = throttling, pas de mort |
| `memory.events` `max` | augmente avant l'OOM | 0 ou faible selon limite | augmente quand le cache pousse à la limite | `max` = limite atteinte et reclaim tenté |
| `memory.events` `oom` / `oom_kill` | > 0 à la fin | 0 | 0 si cache récupérable, > 0 sinon | L'OOM survient quand l'anonyme non swappable sature |
| `memory.pressure` (`some`/`full`) | `some` monte, `full` possible avant l'OOM | `some` élevé, `full` faible ou nul | `some` modéré pendant le scan de cache | Le PSI mesure l'attente, pas seulement l'occupation |
| Latence par pas de 1 Mio | augmente nettement près de `max` | augmente dès `high` | stable tant que le cache est évincé | Le reclaim direct et le throttling coûtent du temps |
| Composition (`anon`/`file`/`shmem`) | `anon` domine près de `max` | `anon` ≈ `high`/limite | `file` important et récupérable | C'est la composition qui explique l'issue, pas le total seul |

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

**Lecture pas à pas du programme et des commandes.** Voici ce que fait chaque élément et ce que vous devez en observer :

1. `char **chunks = calloc(mb, sizeof(*chunks));` réserve le tableau de pointeurs (300 × 8 octets) ; il ne consomme pas les 300 Mio. Le tableau sert seulement à garder les adresses allouées pour empêcher le compilateur ou l'allocateur de les recycler.
2. À chaque itération, `malloc(1UL << 20)` demande 1 Mio. Comme 1 Mio dépasse généralement le seuil `MMAP_THRESHOLD` de glibc, chaque bloc est probablement un mapping `mmap` anonyme privé distinct ; le noyau réserve l'espace virtuel sans charger de page physique.
3. `memset(chunks[i], 1, 1UL << 20)` est l'étape qui **touche** les 1 024 pages de 4 Kio. C'est ce toucher qui crée les pages anonymes résidentes et les facture au cgroup : le défaut de page entre dans le reclaim du contrôleur mémoire. Sans le `memset`, le programme afficherait « alloué » sans jamais approcher la limite.
4. `printf` + `fflush(stdout)` + `attendre_ms(100)` ralentissent volontairement la croissance (environ 10 Mio/s) pour que vous puissiez observer les compteurs et voir la chronologie ; le `fflush` garantit que la progression apparaît dans `journalctl` même si la sortie est redirigée. `time.sleep` n'existe pas en C : c'est `nanosleep` qui attend.
5. `systemd-run --unit=oomdemo -p MemoryHigh=150M -p MemoryMax=200M -p MemorySwapMax=0 -p MemoryOOMGroup=yes /tmp/oom_alloc 300` crée un service transitoire dont le cgroup reçoit ces quatre réglages (les noms systemd `MemoryHigh`/`MemoryMax`/`MemorySwapMax`/`MemoryOOMGroup` correspondent respectivement à `memory.high`, `memory.max`, `memory.swap.max` et `memory.oom.group`). `MemorySwapMax=0` est essentiel pour que l'anonyme ne puisse pas partir en swap et que la limite soit réellement atteinte.
6. `CG=$(systemctl show -p ControlGroup --value oomdemo.service | sed 's#^/##')` récupère le chemin réel du cgroup ; le `sed` retire le `/` initial pour construire `/sys/fs/cgroup/$CG`. Si le service est déjà mort, `ControlGroup` peut être vide ou le chemin peut ne plus exister : relancez l'expérience ou lisez les compteurs avant la fin.
7. `watch -n 0.5 "cat ..."` rafraîchit toutes les 500 ms l'usage, les événements et le PSI. Lecture attendue : `memory.current` monte par paliers d'environ 1 Mio, `memory.events high` augmente dès 150 Mio (throttling), `memory.events max` augmente vers 200 Mio, puis `oom`/`oom_kill` apparaissent et le processus meurt. `memory.peak` reste à la valeur maximale atteinte (~200 Mio). Dans `memory.stat`, `anon` domine et `file` reste faible ; c'est la preuve que le manque est dans l'anonyme non swappable.
8. `journalctl -u oomdemo` montre la progression « alloué N MiB » jusqu'à l'arrêt et `systemctl status` affiche `status=137/KILL` (ou `oom-kill`). Le code 137 = 128 + 9 (SIGKILL) ; il ne prouve pas l'OOM à lui seul, mais avec `memory.events oom_kill > 0` et l'arrêt juste après le passage vers 200 Mio, la chaîne est complète. Si vous ne voyez pas `oom_kill`, vérifiez que le programme n'a pas échoué avant (par exemple `malloc` retournant `NULL` à cause d'une autre limite) et que vous lisez bien le cgroup du service.
9. Pour l'étape 2, retirez `-p MemoryMax=200M` (ou mettez `MemoryMax=1G`) : les allocations ralentissent au-dessus de `MemoryHigh=150M` mais ne meurent pas ; `memory.events high` augmente et la latence par palier s'allonge. C'est la différence entre **freiner** (`high`) et **tuer** (`max`).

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

# Module 6 — Mémoire partagée, tmpfs, shmem et secrets

> **Objectifs**
>
> - Comprendre la mémoire anonyme partagée : `MAP_SHARED|MAP_ANONYMOUS`, POSIX shm, `memfd`, tmpfs, et leur comptabilité (shmem).
> - Maîtriser le cycle de vie et la limitation des segments partagés, y compris swap et cgroups.
> - Comparer les mécanismes de secrets en mémoire (`mlock`, `memfd_secret`, chiffrement, core dumps, swap) et leurs limites.
> - Connaître KSM, les pages zéro, la déduplication et leurs risques (côté canal, empreinte, sécurité).
> - Diagnostiquer les fuites et les surprises inter-conteneurs (tmpfs partagé, shmem, `/dev/shm`).

**Durée** : 3 h · **Prérequis** : Modules 1-5.

## 6.0 Comprendre les concepts

La mémoire partagée permet à plusieurs processus de voir les mêmes pages : `mmap(MAP_SHARED)`, `shm_open`, `memfd_create`, tmpfs et `/dev/shm`. Le noyau stocke ces pages dans le **shmem** (une forme de page cache) : elles peuvent être évincées vers le swap, mais elles ne disparaissent pas quand un mappeur se termine tant qu'un autre les utilise. Le **copy-on-write** après `fork` est un partage temporaire : les pages restent communes en lecture et deviennent privées à la première écriture. Le **KSM** (*Kernel Samepage Merging*) peut dédupliquer des pages anonymes identiques, ce qui économise de la RAM mais crée aussi un canal latéral et un coût CPU.

Le partage a des conséquences de sécurité. Une page `shmem` est comptée dans le cgroup qui l'a allouée, même si un autre conteneur la mappe : un conteneur peut ainsi consommer la mémoire d'un autre ou observer indirectement son activité. Les secrets (clés, jetons, mots de passe) ne doivent pas être laissés dans des buffers partagés, des core dumps, du swap non chiffré ou des logs ; `mlock`/`mlockall` empêchent le swap mais pas les fuites applicatives, et `MADV_DONTDUMP` exclut une zone des core dumps. Les pages récupérées par le noyau sont normalement remises à zéro avant d'être réutilisées, mais une mauvaise gestion des tailles et des cycles de vie peut exposer des données résiduelles.

Le module relie ainsi **performance** (éviter les copies), **comptabilité** (savoir quel cgroup paie) et **confidentialité** (limiter la durée de vie et la visibilité des secrets). Il faut penser au propriétaire de chaque segment, à sa durée de vie, à son nettoyage et aux permissions avant de choisir un mécanisme de partage.

## 6.1 Mémoire partagée : les mécanismes

Plusieurs mécanismes permettent à des processus de partager de la mémoire :

| Mécanisme | Allocation | Comptage | Persistance | Remarques |
|---|---|---|---|---|
| `mmap(MAP_SHARED|MAP_ANONYMOUS)` | Anonyme, non lié à un fichier | shmem, cgroup créateur | Fin au dernier `munmap`/mort | Hérité après `fork`, partagé entre processus via `fork` uniquement (ou `SCM_RIGHTS`/pidfd? pas de nom) |
| POSIX shm (`shm_open`) | Objet dans `/dev/shm` (tmpfs) | shmem | Persiste jusqu'à `shm_unlink` et dernière fermeture | Nom global dans le namespace IPC/mount ; fichiers visibles dans `/dev/shm` |
| `memfd_create` | Fichier anonyme en mémoire (tmpfs interne) | shmem | Tant qu'un fd/ mapping existe | Peut être scellé (`F_SEAL_*`), passé via `SCM_RIGHTS`, utilisé par `memfd_secret` (secret) |
| tmpfs monté | Fichier dans un tmpfs | shmem | Jusqu'à suppression/démontage | `size=`, `nr_inodes=` ; `/dev/shm` est un tmpfs |
| Fichier mappé `MAP_SHARED` | Page cache du fichier | Page cache (file), pas shmem | Sur disque | Peut être `mlock`é, `msync` pour la persistance |
| KSM | Déduplication de pages anonymes | Comptée selon les pages | - | Désactivé par défaut sur beaucoup de distributions ; voir 6.4 |

**Points clés** :

- Un **shmem** est un objet de page cache « sans fichier sur disque » : il vit en RAM et peut être **swappé** si le swap est actif et autorisé. Le nom « tmpfs » ne signifie pas « épinglé en RAM ». Un fichier de `/dev/shm` peut donc être écrit sur disque de swap, ce qui est un problème pour des secrets et une surprise pour le dimensionnement.
- **Comptabilité** : les pages shmem sont comptées dans le cgroup qui les alloue/crée (premier écrivain, allocation), pas dans celui qui les mappe simplement ; elles apparaissent aussi dans le RSS des mappeurs. Un segment créé par un processus « plateforme » et mappé par 10 conteneurs est compté chez le créateur ; si le conteneur crée lui-même son `/dev/shm`, il est compté chez lui.
- **`/dev/shm` en conteneur** : chaque conteneur a typiquement son propre montage `/dev/shm` (taille par défaut 64 Mo dans Docker, réglable via `--shm-size` ; Kubernetes `emptyDir` medium Memory, `shm` size dans les volumes). Un `/dev/shm` trop petit fait échouer les applications (bases de données, navigateurs, calcul distribué) avec `ENOSPC` ou `SIGBUS` ; un `/dev/shm` trop grand augmente la mémoire du cgroup (les pages écrites sont comptées) et peut déclencher l'OOM. Vérifiez `df -h /dev/shm` **et** la limite cgroup : le tmpfs peut afficher de l'espace libre alors que le cgroup est proche de `memory.max`.
- **Shm partagé entre conteneurs** : un volume `hostPath` pointant sur `/dev/shm` de l'hôte ou un montage tmpfs partagé expose la mémoire de l'hôte et casse l'isolation ; à éviter. `emptyDir{medium: Memory}` est par pod et limité par la limite mémoire du pod ; un volume `emptyDir` mémoire consomme de la mémoire du pod (shmem), pas du disque.
- **`shm_unlink`** : supprime le nom, pas les pages tant que des mappings/fds existent ; un processus peut donc garder des pages « supprimées » visibles via `lsof +L1`/`/proc/*/maps`.
- **`memfd_create`** : crée un fichier mémoire anonyme avec un fd, sans nom dans le système de fichiers (nom de debug seulement). Sceaux : `F_SEAL_SHRINK`, `F_SEAL_GROW`, `F_SEAL_WRITE`, `F_SEAL_SEAL` ; utiles pour passer un buffer immuable à un autre processus ou au noyau (par exemple pour `execve`/`fexecve` d'un exécutable mémoire, ou pour des bibliothèques). Un `memfd` scellé en écriture ne peut plus être modifié, ce qui protège l'intégrité du contenu, pas sa confidentialité.
- **`memfd_secret`** (noyau 5.14+, `CONFIG_SECRETMEM`, x86) : alloue de la mémoire **retirée du direct map du noyau** (« secret memory »), non accessible via les mappings linéaires, pour limiter les fuites par des failles ou des lectures noyau. Elle n'est pas swappable, pas dumpable par défaut (selon configuration) et destinée à des secrets cryptographiques à courte durée de vie. Vérifiez le support (`/proc/sys/kernel/io_uring_disabled` n'a rien à voir ; regardez `memfd_secret` dans la doc noyau et `grep -i secretmem /proc/kallsyms` ou testez l'appel), les restrictions (souvent root/capabilities, noyau configuré) et les limites de taille (`RLIMIT_MEMLOCK` ou `secretmem` comptabilité). Tous les processus n'en ont pas besoin ; pour la plupart des applications, `mlock` + pas de core dump + swap chiffré suffisent, mais `memfd_secret` apporte une défense en profondeur contre les lectures du direct map.

**Sous le capot de tmpfs et shmem.** Un tmpfs est un système de fichiers sans support de stockage : ses inodes et ses données vivent dans le page cache. Chaque fichier tmpfs a un `address_space` dont les pages sont marquées `PageSwapBacked` et comptées comme `shmem` (dans `memory.stat`, `shmem` est un sous-ensemble de `file` ; dans `/proc/meminfo`, `Shmem` est distinct de `Cached` selon les noyaux, mais participe à `MemAvailable` de façon moins favorable qu'un fichier disque car swapper du shmem coûte des I/O). Quand le noyau a besoin de mémoire, il peut écrire ces pages dans le swap : elles sortent de la RAM, mais restent accessibles via le fichier tant que le swap existe. Un `tmpfs` monté sans swap (ou dans un cgroup avec `memory.swap.max=0`) est donc un stockage éphémère dont la capacité réelle est le minimum de `size=` et de la mémoire disponible dans le cgroup.

Le montage tmpfs possède ses propres limites : `size=` (capacité totale, moitié de la RAM par défaut pour un tmpfs classique), `nr_inodes=`, `mode=`, `huge=`/`huge=never|always|within_size` pour les THP shmem. Ces limites sont **indépendantes** de `memory.max` du cgroup : un `/dev/shm` de 64 Mio dans un conteneur peut afficher de l'espace libre alors que le cgroup est à 99 % de sa limite, et inversement un tmpfs de 8 Gio peut être plafonné par un cgroup de 512 Mio. Le comptage des pages se fait au premier écrivain/allocateur (`shmem_add_to_page_cache` → charge memcg), donc si un processus A crée un fichier dans un tmpfs et que B le mappe ensuite, la page reste comptée dans le cgroup de A (selon les règles de charge à l'allocation) : un consommateur peut faire grossir le cgroup d'un producteur. C'est le mécanisme exact derrière les surprises inter-conteneurs décrites plus bas.

**Sous le capot de `memfd_create` et `memfd_secret`.** `memfd_create()` crée un fichier anonyme dans un tmpfs interne (non lié à un point de montage), identifié par un nom de debug seulement. Le fd se transmet par `SCM_RIGHTS` ou par héritage, et les données vivent dans le page cache shmem : comme tout shmem, elles peuvent être swappées et sont comptées dans le cgroup qui les a chargées. Les sceaux (`F_ADD_SEALS`) sont implémentés par des drapeaux sur l'inode : `F_SEAL_SHRINK`/`F_SEAL_GROW` empêchent les changements de taille, `F_SEAL_WRITE` empêche toute écriture future (après avoir retiré les mappings inscriptibles existants), `F_SEAL_FUTURE_WRITE` interdit les nouveaux mappings inscriptibles, `F_SEAL_SEAL` verrouille les sceaux eux-mêmes. Ils garantissent l'intégrité du contenu, pas sa confidentialité : un processus qui a le fd ou un mapping en lecture peut lire les données.

`memfd_secret()` va plus loin : il crée un fichier dont les pages sont allouées hors du **direct map** du noyau. Le noyau retire la plage de la traduction linéaire (`set_direct_map_invalid_noflush()`), si bien qu'une lecture arbitraire de la mémoire noyau à une adresse du direct map ne peut pas lire le secret ; seul le mapping utilisateur explicite (et le code noyau qui y accède via ce mapping) y parvient. Les pages sont non swappables, le mapping porte des attributs qui empêchent le dump et l'héritage par `fork()` selon la configuration, et l'usage passe par des limites dédiées (`RLIMIT_MEMLOCK` ou comptabilité secretmem selon version). Les contraintes pratiques sont réelles : support noyau/architecture (`CONFIG_SECRETMEM`), parfois activation par paramètre de boot ou restriction de privilèges selon la distribution, nombre de pages limité et absence de partage simple. Il faut donc le voir comme une couche de défense en profondeur pour les secrets très sensibles, pas comme un substitut à la limitation des privilèges, au chiffrement du swap et à une durée de vie courte.

## 6.2 Fuites, doubles comptages et diagnostic

**Fuites de shmem** : un processus crée un segment, le mappe, puis meurt sans `shm_unlink` (pour POSIX shm) → l'objet reste dans `/dev/shm` et consomme de la mémoire jusqu'à suppression manuelle ou redémarrage. `df -h /dev/shm`, `ls -lh /dev/shm`, `lsof +L1` et `ipcs -m` (pour SysV) aident. Les segments SysV (`shmget`) ont des limites (`kernel.shmmni`, `shmmax`, `shmall`) et ne sont pas automatiquement nettoyés ; `ipcs -m`, `ipcrm` sont les outils. Un segment `MAP_SHARED|MAP_ANONYMOUS` disparaît quand tous les mappeurs le ferment, mais un enfant qui en hérite et reste vivant le maintient.

**Page cache partagé et cgroup** : un fichier lu par un conteneur est compté dans son cgroup ; s'il est partagé par plusieurs, le comptage peut être réattribué selon les lectures/évictions. Ne concluez pas qu'un conteneur « possède » le fichier simplement parce que `memory.current` a augmenté après une lecture ; regardez `memory.stat` (`file`, `file_mapped`, `file_dirty`) et le comportement du reclaim.

**`memory.stat` pour shmem** : `shmem` (pages shmem), `shmem_thp`, `shmem_pmdmapped`, `shmem_file` (selon version) ; `inactive_anon`/`active_anon` classent le shmem/anonyme. `unevictable` indique ce qui ne peut pas être récupéré (mlock, hugetlb, etc.).

**Outils** :

```bash
df -h /dev/shm; ls -lah /dev/shm; find /dev/shm -maxdepth 2 -ls
ipcs -m; ipcs -l
lsof +L1 | grep -E 'deleted|shm' | head
ls -l /proc/<pid>/fd | grep -E 'memfd|shm'
cat /proc/<pid>/maps | grep -E 'dev/shm|memfd|rw-s'
grep -E 'Shmem|ShmemHuge|ShmemPmd|AnonHuge' /proc/meminfo
grep -E 'shmem|unevictable|slab|file|anon' /sys/fs/cgroup/<path>/memory.stat
```

**Un diagnostic de fuite shmem pas à pas.** Un pod en `CrashLoopBackOff` ou un nœud qui perd de la mémoire sans processus coupable : commencez par `ls -lah /dev/shm` et `df -h /dev/shm` **dans le namespace du conteneur concerné** (et non sur l'hôte, où `/dev/shm` est un autre tmpfs). Un fichier de 64 Mio resté là après la mort du processus peut être un segment POSIX shm jamais `shm_unlink`é, ou un fichier temporaire d'application. Sur l'hôte, `lsof +L1` révèle les fichiers supprimés encore ouverts ou mappés : un processus qui a appelé `unlink()` puis continue d'écrire dans le fd conserve les pages en mémoire et sur tmpfs, invisibles dans `ls`. `ipcs -m` couvre les segments SysV, qui survivent souvent aux processus et sont limités par `kernel.shmmni`, `kernel.shmmax`, `kernel.shmall`.

Ensuite, lisez `memory.stat` du cgroup : si `shmem` représente 90 % de `memory.current` et que `inactive_anon`/`active_anon` suivent, le budget est consommé par du tmpfs ; si `file` est élevé mais `shmem` faible et `file_dirty` nul, il s'agit plutôt de page cache de fichiers disque, récupérable. Comparez avec `/proc/<pid>/maps` : une ligne `/dev/shm/foo (deleted)` ou `memfd:nom (deleted)` indique un mapping vivant. Enfin, ne confondez pas `df /dev/shm` et la limite du cgroup : un tmpfs de 1 Gio dans un cgroup limité à 300 Mio affichera de l'espace libre jusqu'à ce que le cgroup déclenche reclaim/OOM ; à l'inverse, un tmpfs de 64 Mio peut être vide alors que le cgroup est plein à cause du page cache d'autres fichiers. La seule mesure qui compte pour la limite est `memory.stat`/`memory.current`, pas `df`.

**Partage et comptage du page cache entre cgroups.** Un fichier disque lu par plusieurs conteneurs n'est présent qu'une fois en RAM, dans le page cache. La page est facturée au premier cgroup qui l'a chargée ; quand un autre conteneur la lit, il touche la même page physique sans créer de nouvelle charge tant qu'elle reste résidente. Si le premier conteneur est arrêté, sa page peut rester en cache (ou être récupérée) ; un redémarrage peut alors facturer la page au nouveau lecteur. Il en résulte des `memory.current` qui ne suivent pas exactement la somme des RSS et des écarts d'un nœud à l'autre selon l'ordre des lectures. Pour diagnostiquer, comparez `file`, `file_mapped` et `file_dirty` avec la liste des fichiers accessibles via les volumes ; un volume réseau ou un fichier partagé sur l'hôte peut ainsi « prêter » de la mémoire à un pod sans qu'il l'ait demandée. Vérifiez aussi les montages `hostPath` de `/dev/shm`, de `/tmp` ou de tout tmpfs de l'hôte : ils exposent des pages comptées dans le cgroup de l'hôte ou d'un autre locataire et cassent l'isolation mémoire.

## 6.3 Secrets en mémoire : menaces et défenses

Un secret (clé, mot de passe, jeton, certificat privé) peut fuiter par :

- **swap** : pages anonymes ou shmem écrites sur disque ; `mlock`/`mlockall` empêchent le swap, mais nécessitent des limites/capabilities et augmentent l'usage mémoire non récupérable (risque d'OOM) ; un swap chiffré réduit la menace disque.
- **core dumps** : un crash peut écrire la mémoire du processus dans un fichier core lisible ; `prctl(PR_SET_DUMPABLE, 0)`, limites `RLIMIT_CORE=0`, `coredump_filter`, ou configuration systemd (`LimitCORE=0`, `CoredumpFilter=`) ; attention aux outils de crash reporting (sentry, etc.) et aux minidumps.
- **ptrace/proc mem** : un processus du même utilisateur (ou root) peut lire `/proc/<pid>/mem` si `ptrace` est autorisé ; `prctl(PR_SET_DUMPABLE, 0)`, `prctl(PR_SET_PTRACER, ...)`, Yama (`kernel.yama.ptrace_scope`), et séparation des utilisateurs/namespaces ; `memfd_secret` retire la mémoire du direct map mais n'empêche pas un processus compromis avec les mêmes privilèges de lire ses propres secrets.
- **mémoire non initialisée** : `malloc` renvoie de la mémoire potentiellement issue d'anciennes pages (ou zéro pour les nouvelles pages anonymes, mais pas garanti pour les réutilisations) ; utilisez `calloc`/`explicit_bzero`/`memset_s` pour les secrets, et attention aux copies temporaires (chaînes, logs, `std::string`, swap des bibliothèques). `mlock` + `madvise(MADV_DONTDUMP)` + `MADV_DONTNEED`/`MADV_FREE` à la fin (avec prudence), et effacement explicite).
- **fork/COW** : un secret dans une page partagée après `fork` peut être copié dans le processus enfant, ou rester dans une page COW ; un child qui dump ou fuit la mémoire expose le secret. `memfd_secret` n'est pas héritable/partageable de la même manière (selon spécifications), vérifiez.
- **KSM** : la déduplication peut créer des canaux auxiliaires (timing, *dedup* attacks) permettant de déduire le contenu de pages secrètes en observant la mémoire ou les temps d'accès ; pour des secrets, désactivez KSM sur les VMA concernées (`MADV_UNMERGEABLE`, `prctl(PR_SET_MDWE, ...)` selon version) ou globalement. KSM est désactivé par défaut sur beaucoup de distributions ; s'il est activé, comprenez le risque.
- **logs et monitoring** : ne journalisez jamais un secret (même en debug) ; attention aux crash reports, aux traces, aux erreurs qui incluent des buffers, aux `env`/`/proc/<pid>/environ` (lisible par le même utilisateur, et parfois par root/agents de monitoring). Les variables d'environnement sont souvent exposées aux sidecars, aux dumps et aux logs ; préférez des fichiers/volumes ou des mécanismes dédiés (HSM, Vault, secrets injectés en mémoire avec fd, etc.).
- **cgroups/namespaces** : un conteneur compromise peut lire la mémoire de ses propres processus (normal) et, s'il est privilégié ou partage des IPC/mount namespaces, celle d'autres ; attention aux volumes `/dev/shm` partagés, aux `hostPID`/`hostIPC`, aux sockets et aux bibliothèques partagées.
- **hibernation/suspend** : l'image d'hibernation contient la RAM (chiffrée ou non) ; à considérer pour les postes/ordinateurs portables ; sur serveurs, rarement activée.

**Ce que contient réellement un core dump.** Un core n'est pas un dump exhaustif de tout l'espace virtuel par défaut : le noyau filtre les VMA selon `coredump_filter` (visible dans `/proc/<pid>/coredump_filter` ou via `prctl(PR_SET_DUMPABLE)`/`coredump_filter` dans `systemd`). Les bits classiques incluent l'anonyme privé (bit 0), l'anonyme partagé (bit 1), les mappings privés de fichiers (bit 2), les mappings partagés de fichiers (bit 3), l'ELF headers (bit 4), les pages hugetlb privées/partagées (bits 5/6), et les pages anonymes privées non dumpables (`MADV_DONTDUMP`, bit 7). Un secret en mémoire anonyme privée peut donc se retrouver dans un core si `RLIMIT_CORE` est non nul et si le filtrage l'inclut ; un secret dans une VMA marquée `MADV_DONTDUMP` est exclu (mais peut être copié ailleurs par l'application). `RLIMIT_CORE=0`, `PR_SET_DUMPABLE=0`, la désactivation via `systemd-coredump`/`LimitCORE=0`, et `MADV_DONTDUMP` sur les zones sensibles réduisent le risque ; attention aux `core_pattern` qui envoient les cores vers un collecteur tiers (Sentry, Apport, coredumpctl) où ils sont conservés et accessibles par d'autres. Un core peut aussi contenir les variables d'environnement, les arguments de ligne de commande, les clés chargées en RAM, les buffers de bibliothèques et parfois des pages de fichiers mappés.

**Accès par `/proc` et `ptrace`.** Sur Linux, un processus du même UID peut souvent lire `/proc/<pid>/mem`, `/proc/<pid>/environ` (variables d'environnement, souvent sur la pile initiale) et utiliser `ptrace()` ou `process_vm_readv()` pour lire la mémoire d'un autre processus, selon les droits et `kernel.yama.ptrace_scope` (0 = classique, 1 = restriction aux descendants, 2 = admin seulement, 3 = aucun ptrace). Un conteneur partageant le PID namespace de l'hôte ou tournant avec des privilèges proches peut ainsi inspecter d'autres processus ; `hostPID`, `hostIPC`, `privileged` et les montages de `/proc` de l'hôte sont à proscrire. `PR_SET_DUMPABLE=0` empêche notamment `ptrace` non privilégié et la lecture de `/proc/<pid>/mem` par un autre UID, mais ne protège pas d'un processus root, d'un accès au direct map via une faille noyau, ni d'un dump effectué avant le durcissement.

**Secrets dans le page cache et tmpfs.** Un secret écrit dans un fichier ordinaire (même supprimé ensuite) ou dans `/dev/shm` survit dans le page cache ou les pages shmem jusqu'à leur éviction ; un autre processus avec accès au fichier ou au montage peut les relire, et un dump mémoire ou une hibernation peut les capturer. Pour un secret en tmpfs, `mlock` empêche le swap, `MADV_DONTDUMP` empêche le core, mais le contenu reste lisible par quiconque peut lire le fichier ou a les privilèges sur le cgroup/namespace. Pour les opérations cryptographiques, préférez des buffers verrouillés et effacés explicitement (`explicit_bzero`, `memset_s`, `OPENSSL_cleanse`) car le compilateur peut optimiser un `memset` sur une variable morte ; attention aux copies temporaires (`std::string`, logs, exceptions, messages d'erreur) qui recopient le secret hors du buffer protégé. `mlock` ne chiffre rien et ne protège pas contre un dump obtenu par root avant que la protection ne soit posée.

**Défenses pratiques** : minimiser la durée de vie des secrets en clair, les chiffrer au repos et en mémoire si l'application le permet, éviter les copies, `mlock` (avec des limites), `madvise(MADV_DONTDUMP)`, `RLIMIT_CORE=0`, `PR_SET_DUMPABLE=0`, swap chiffré ou désactivé, `memfd_secret` si disponible pour les secrets critiques, désactiver KSM sur les secrets, et limiter les accès (`ptrace_scope`, utilisateurs dédiés, namespaces). Aucune de ces mesures n'est parfaite : combinez-les et documentez le modèle de menace.

## 6.4 KSM, pages zéro et déduplication

**Page zéro** : les pages anonymes neuves sont initialisées à zéro par le noyau ; une lecture d'une page anonyme non touchée peut être servie par la page zéro partagée sans allouer de page physique. `perf`/`smaps` peuvent montrer des pages non résidentes ou partagées. Cela économise de la mémoire pour les grandes zones virtuelles peu utilisées, mais ne doit pas être confondu avec un manque d'engagement.

**KSM** (*Kernel Samepage Merging*) : un thread noyau (`ksmd`) scanne les pages anonymes marquées `MADV_MERGEABLE` (ou globalement selon configuration) et fusionne les pages identiques dans une seule page en lecture seule, économisant de la RAM (utile pour les VM, les conteneurs avec des pages identiques, certains workloads). Contreparties : CPU de scan, latence de déduplication, et **risques de sécurité** (canaux auxiliaires, *memory dedup attacks*), ainsi qu'une augmentation de la latence au premier accès après fusion. `/sys/kernel/mm/ksm/` expose `run`, `pages_shared`, `pages_sharing`, `pages_unshared`, `pages_volatile`, `sleep_millisecs`, etc. ; `MADV_UNMERGEABLE` ou `PR_SET_MDWE` (noyau récent) limite la fusion sur certaines zones. Pour des conteneurs multi-tenant non fiables, KSM est généralement déconseillé ; pour des VM de même modèle, il peut être utile mais doit être évalué.

**Zswap/zram** déduisent/compressent aussi, mais au niveau du swap ; voir Module 2.

## 6.5 Atelier pratique — segment partagé et inspection

Le programme suivant crée un segment POSIX de 1 MiB, l'écrit, le verrouille partiellement avec `mlock`, puis un processus fils relit et modifie la même zone. Les deux processus restent vivants 20 secondes pour permettre d'inspecter `/proc` et `/dev/shm`.

```c
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void) {
    const size_t sz = 1UL << 20;
    int fd = shm_open("/demo_secret", O_CREAT | O_RDWR, 0600);
    if (fd < 0) { perror("shm_open"); return 1; }
    if (ftruncate(fd, sz) < 0) { perror("ftruncate"); return 1; }
    char *p = mmap(NULL, sz, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (p == MAP_FAILED) { perror("mmap"); return 1; }

    strcpy(p, "token=secret-demo");
    if (mlock(p, 4096) != 0) perror("mlock");

    pid_t pid = fork();
    if (pid < 0) { perror("fork"); return 1; }
    if (pid == 0) {
        printf("enfant %d lit : %s\n", getpid(), p);
        strcpy(p, "ack=ok");
        sleep(20);
        return 0;
    }
    int st;
    waitpid(pid, &st, 0);
    printf("parent %d lit : %s\n", getpid(), p);
    fflush(stdout);
    sleep(20);
    munmap(p, sz);
    close(fd);
    shm_unlink("/demo_secret");
    return 0;
}
```

Compilez, exécutez et inspectez les deux processus :

```bash
gcc -O2 -Wall -Wextra -o /tmp/shm_demo /tmp/shm_demo.c -lrt
/tmp/shm_demo &
PID=$!
ENFANT=$(pgrep -P $PID)
sleep 1
ls -l /dev/shm/demo_secret
grep -E 'VmRSS|RssShmem|VmLck' /proc/$PID/status
grep -E 'demo_secret|^Rss|^Pss|^Shared|^Private|^Shmem|^Locked' /proc/$PID/smaps
grep -E 'demo_secret|^Rss|^Pss|^Shared|^Private|^Shmem|^Locked' /proc/$ENFANT/smaps
kill $PID $ENFANT
rm -f /dev/shm/demo_secret
```

`mlock` apparaît dans `Locked`/`VmLck` et empêche la page d'être swappée, mais ne la rend pas secrète : tout processus avec les bons droits ou disposant de `CAP_SYS_PTRACE` peut lire le segment via `/proc/<pid>/mem` ou `process_vm_readv`. Pour des secrets en mémoire, combinez permissions `0600`, utilisateur non privilégié, suppression du nom (`shm_unlink` immédiatement après `shm_open`), `mlock`, `madvise(MADV_DONTDUMP)` pour exclure des core dumps, et si disponible `memfd_secret(2)` pour retirer les pages du mapping direct du noyau.

## 6.6 Vérifiez votre compréhension

1. Pourquoi un fichier `/dev/shm` peut-il être écrit sur disque, et quelles conséquences pour un secret ?
2. Dans quel cgroup est comptée une page shmem créée par un processus et mappée par dix autres ?
3. Pourquoi `df -h /dev/shm` peut-il afficher de l'espace alors qu'un conteneur est proche de l'OOM ?
4. Qu'apporte `memfd_secret` par rapport à `mlock`, et quelles sont ses limites ?
5. Pourquoi KSM peut-il être dangereux pour des secrets ou des locataires non fiables ?

**Éléments de réponse**

1. Parce que tmpfs/shmem est éligible au swap (comme l'anonyme) si le swap est actif et autorisé dans le cgroup :
    - Un secret peut alors être écrit sur le disque de swap, d'où le besoin de swap chiffré, `mlock`/`memfd_secret` ou désactivation du swap.

2. Dans le cgroup qui a alloué/créé la page (premier écrivain/allocateur), selon les règles de comptabilité shmem :
    - Elle apparaît aussi dans le RSS des mappeurs, mais n'est pas comptée dix fois dans les cgroups.

3. Parce que le tmpfs a sa propre limite (`size=`, ou valeur par défaut) et que l'espace affiché est celui du montage :
    - La limite du cgroup (`memory.max`) s'applique à la somme de la mémoire du conteneur, y compris les pages shmem déjà écrites, qui peuvent avoir été comptées et non encore récupérées.

4. `memfd_secret` retire la mémoire du direct map du noyau et la rend non swappable/non dumpable par défaut, ce qui limite les fuites par le noyau ou les dumps
    - Limites : support noyau/arch/config, privilèges/capabilities, pas de partage facile avec d'autres processus, taille limitée, ne protège pas contre un processus compromis ayant les mêmes droits que le propriétaire du secret.

5. Parce que KSM crée des pages partagées entre processus qui peuvent être contrôlés par des locataires différents :
    - Les canaux auxiliaires (timing, accès, écriture) peuvent permettre de déduire la présence ou le contenu de données, et le coût CPU/latence n'est pas nul.


> **À retenir**
> - **Shmem = RAM swappable, comptée dans le cgroup créateur** ; `/dev/shm` n'est pas épinglé.
> - **`memfd_create`/sceaux** pour l'intégrité et le partage de buffers ; **`memfd_secret`** pour retirer les secrets du direct map quand disponible.
> - **Secrets** : minimiser la durée de vie, `mlock`, pas de core dump, pas de logs, swap chiffré, KSM maîtrisé.
> - **Diagnostiquer avec `memory.stat`, `smaps`, `lsof`, `ipcs`, `/dev/shm`**, pas seulement avec `free`.

# Module 7 — Conteneurs, Kubernetes et isolation mémoire

> **Objectifs**
>
> - Comprendre comment Docker/containerd et Kubernetes traduisent les demandes de mémoire en cgroups, limites et protections.
> - Maîtriser requests/limits, QoS (Guaranteed/Burstable/BestEffort), working set, éviction kubelet, `OOMKilled` et redémarrages.
> - Comprendre les pièges spécifiques : page cache compté, `/dev/shm`, `emptyDir` mémoire, sidecars, pods `Guaranteed`, limites du nœud.
> - Diagnostiquer un `OOMKilled` ou une éviction et dimensionner des workloads avec méthode.
> - Réaliser un audit de dimensionnement et un exercice de saturation.

**Durée** : 4 h · **Prérequis** : Modules 1-6.

## 7.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module relie Kubernetes aux mécanismes cgroups du module 4 et à l'OOM du module 5. Il suppose connus les compteurs `memory.current`, `memory.max`, `memory.high`, `memory.events`, `memory.stat`, `memory.pressure`, le page cache et les notions de reclaim/OOM. Voici les termes Kubernetes et runtime à maîtriser avant de continuer :

- **Nœud** : machine (ou VM) qui exécute des pods, avec une capacité mémoire physique/`allocatable` et des réservations système (module 5 et 4). Plusieurs pods partagent le noyau et la mémoire du nœud.
- **Pod** : unité de déploiement partageant un réseau, un IPC et éventuellement des volumes ; il contient un ou plusieurs conteneurs et possède un cgroup de pod agrégé (avec `PodLevelResources` selon version) et un cgroup par conteneur.
- **Conteneur** : processus (et ses enfants) isolé par namespaces et limité par cgroups ; dans Kubernetes, chaque conteneur a son cgroup et son propre `memory.max` si une limite est définie.
- **Requests** : mémoire demandée au scheduler pour placer le pod ; sert aussi de base à la QoS et, selon la configuration (`MemoryQoS`), à `memory.min`/`low`. Ce n'est pas un plafond.
- **Limits** : plafond d'usage mémoire traduit en `memory.max` (ou `memory.high` avec `MemoryQoS`), appliqué par le cgroup ; si l'usage insiste, OOM de cgroup.
- **QoS (`qosClass`)** : classe `Guaranteed` (requests = limits pour mémoire et CPU sur tous les conteneurs), `Burstable` (au moins une request ou limite, non Guaranteed) ou `BestEffort` (aucune request/limite). Elle influence l'éviction et la protection.
- **Working set** : usage mémoire moins le cache de fichiers inactif (`inactive_file`) ; c'est la métrique utilisée par `kubectl top` et le dimensionnement, à ne pas confondre avec `container_memory_usage_bytes` qui inclut tout le cache.
- **`OOMKilled`** : motif de terminaison (`Reason`) quand un processus est tué par l'OOM killer (souvent code 137 = SIGKILL) ; peut venir du cgroup conteneur, du pod, du parent ou du nœud.
- **`Evicted`** : décision du kubelet de supprimer un pod sous pression du nœud (`MemoryPressure`), distincte d'un OOM de cgroup. Le pod passe en `Failed`/`Evicted` avec un événement kubelet.
- **`Pending`** : le pod n'a pas encore été planifié (`FailedScheduling`) ou n'a pas démarré ; une mémoire insuffisante au scheduler produit `Pending`, pas `OOMKilled`.
- **`MemoryPressure`** : condition du nœud signalant une mémoire disponible sous les seuils d'éviction ; elle déclenche l'éviction des pods, généralement BestEffort puis Burstable.
- **`emptyDir` Memory / `/dev/shm`** : volumes tmpfs dont les pages sont comptées dans la mémoire du cgroup (shmem) et donc dans `memory.max` et le working set.
- **Kubelet / CRI / runtime** : le kubelet surveille les pods et le nœud, transmet la spécification au runtime via le CRI (containerd/CRI-O), qui crée les cgroups et applique les limites ; le driver `systemd` est recommandé.
- **Eviction (`evictionHard`, `evictionSoft`)** : seuils du kubelet sur la mémoire disponible du nœud (par exemple `memory.available<100Mi`) qui déclenchent l'éviction ; à distinguer de l'OOM killer du noyau.

Un conteneur n'est pas une petite VM : c'est un processus Linux isolé par des **namespaces** (ce qu'il voit) et limité par des **cgroups** (ce qu'il peut consommer). Tous les conteneurs d'un nœud partagent le même noyau, donc une fuite mémoire, un OOM ou une faille noyau ne restent pas forcément confinés. Kubernetes ajoute une couche de politique : `requests` sert au dimensionnement et à la QoS, `limits` est traduit en limite de cgroup, et la **QoS** (Guaranteed, Burstable, BestEffort) influence les décisions d'éviction en cas de pression sur le nœud.

Il faut distinguer plusieurs fins de vie. Un conteneur peut être tué par l'**OOM killer du cgroup** parce qu'il dépasse sa limite mémoire (`OOMKilled`), ou être **évincé** par le kubelet parce que le nœud manque de mémoire (`Evicted`). Un pod peut aussi être en `Pending` parce que le scheduler ne trouve pas de nœud avec assez de ressources *request*. Le page cache, les volumes `emptyDir` en mémoire (`medium: Memory`) et les buffers du runtime compliquent la lecture de `kubectl top`, qui ne montre qu'une partie de la comptabilité.

Enfin, les limites ne sont pas une allocation garantie : un `limit` élevé autorise le pic, mais ne protège pas du voisin bruyant si le nœud est surchargé. Le module propose de raisonner en **classe de charge** (latence critique, batch, cache), en marge de sécurité et en métriques de pression (PSI, `memory.events`, `oom_kill`), plutôt qu'à partir d'un seul chiffre de RSS. Il montre aussi comment auditer les réglages du runtime et du kubelet qui déterminent la réalité des limites.

**Qui décide quoi : le modèle mental en une image.** Un pod est un **immeuble** dans un quartier (le nœud). Le **scheduler** est le bureau de logement : il accepte un locataire si la somme des **requests** tient dans la capacité restante, sans vérifier les limites (un locataire peut demander 64 Mio et avoir le droit d'utiliser jusqu'à 256 Mio). Le **kubelet** est le gestionnaire de l'immeuble : il crée les compteurs (cgroups), applique les limites et surveille la pression du quartier pour **expulser** (éviction) des locataires. Le **runtime** (containerd/CRI-O) est le déménageur qui place réellement les processus dans les cgroups. Le **noyau** est le règlement intérieur : il facture chaque page au cgroup, déclenche le reclaim puis l'**OOM** si un appartement dépasse sa limite. Enfin, le **scheduler** peut refuser un pod (`Pending`) alors que le nœud a de la RAM libre, parce que les requests des autres pods réservent déjà cette RAM.

| Décideur | Décision | Signal observable | Ce qu'il ne fait pas |
|---|---|---|---|
| Scheduler | Place le pod sur un nœud selon requests/capacité | `Pending`, `FailedScheduling` | Ne regarde pas les pics réels ni les limites |
| Kubelet / CRI | Crée les cgroups et écrit `memory.max` (et `memory.min`/`low`/`high` selon config) | Fichiers cgroup, statut du pod | Ne remplace pas l'OOM killer du noyau |
| Kubelet (éviction) | Expulse un pod si le nœud manque de `memory.available` | `Evicted`, `MemoryPressure`, événements | N'est pas un OOM de cgroup |
| Noyau (memcg OOM) | Tue un processus (ou tout le cgroup avec `oom.group`) au-delà de `memory.max` | `OOMKilled`, `memory.events`, `dmesg` | Ne connaît pas les requests ni la QoS |
| Noyau (OOM global) | Tue une victime sur le nœud sans mémoire récupérable | `CONSTRAINT_NODE`, `oom_score_adj` | Ne tient pas compte des pods comme unités |

## 7.1 De la requête Kubernetes au cgroup

Dans Kubernetes, chaque pod est un ensemble de conteneurs partageant un cgroup de pod (et un namespace réseau, IPC, etc.). Le kubelet, via le CRI (containerd/CRI-O), crée :

- un **cgroup de pod** (souvent `/kubepods.slice/kubepods-<qos>.slice/kubepods-<qos>-<poduid>.slice`) qui contient les cgroups des conteneurs ;
- un **cgroup par conteneur**, avec les limites mémoire.

**Pas à pas : d'un manifeste à la mort d'un conteneur.** Prenons un pod Burstable avec un conteneur demandant `requests.memory: 512Mi` et `limits.memory: 1Gi` :

1. **Admission et valeurs par défaut.** L'API server/les webhooks appliquent les valeurs par défaut. Si vous n'avez déclaré qu'une limite, Kubernetes recopie souvent la limite dans la request ; si vous n'avez déclaré ni l'une ni l'autre, le conteneur est BestEffort. Ici, 512 Mi < 1 Gi : la QoS est **Burstable**. Le scheduler ne regarde que la request (512 Mi), pas la limite.
2. **Planification.** Le scheduler cherche un nœud dont l'`allocatable` restant (après réservations et requests des autres pods) couvre 512 Mi ; s'il n'en trouve pas, le pod reste `Pending` (`FailedScheduling`). S'il en trouve un, il y place le pod même si la somme des limites des pods du nœud dépasse la RAM : les limites sont des plafonds, pas des réservations.
3. **Création des cgroups.** Le kubelet transmet la spécification au CRI ; containerd/CRI-O crée les cgroups (souvent sous `/kubepods.slice/...`) et écrit `memory.max = 1 Gi` sur le cgroup du conteneur. Le cgroup du pod sert à la comptabilité et, selon la version/configuration, à une limite de pod (`PodLevelResources`). Selon `MemoryQoS`, le kubelet peut aussi écrire `memory.min`/`memory.low` (à partir de la request) et `memory.high`.
4. **Exécution et comptabilité.** Les pages du processus sont facturées au cgroup du conteneur, puis remontent au cgroup du pod et à ses ancêtres. Le page cache des fichiers lus est inclus (récupérable), `/dev/shm` et `emptyDir: {medium: Memory}` sont du shmem (compté, swappable seulement si le swap est autorisé), et la mémoire noyau attribuée (slab, sockets, tables) compte aussi. Le **working set** affiché par `kubectl top` retire le cache inactif : il peut donc être bien plus bas que `memory.current`.
5. **Dépassement de la limite.** Si le conteneur touche assez d'anonyme pour dépasser 1 Gi, le contrôleur mémoire tente d'abord de récupérer du cache dans le cgroup. Si l'anonyme non swappable ne peut pas être récupéré, l'OOM de cgroup tue un processus (ou tout le cgroup si `memory.oom.group=1`). Le conteneur se termine avec le motif `OOMKilled` et le code 137 ; le kubelet le redémarre selon `restartPolicy` (avec backoff) ou le laisse en échec.
6. **Autres fins de vie.** Si le nœud manque de mémoire avant que le conteneur n'atteigne 1 Gi, le kubelet peut **évincer** le pod (`Evicted`, `MemoryPressure`) ou le noyau déclencher un OOM global (`CONSTRAINT_NODE`). Un `SIGKILL` d'une sonde, d'un `kubectl delete` ou d'une préemption peut aussi donner 137 sans OOM : vérifiez toujours la raison et le niveau avant de conclure (voir 7.1.1).

**Exemple chiffré : pourquoi 512 Mi de request et 1 Gi de limite ne protègent pas du nœud.** Supposons un nœud avec 2 Gi d'`allocatable` et 4 pods identiques (request 512 Mi, limite 1 Gi). Les requests totalisent exactement 2 Gi : le scheduler accepte les 4 pods et le nœud est « plein » au sens des requests. Si les 4 pods montent en même temps à 800 Mi (sous leur limite), la consommation réelle atteint 3,2 Gi > 2 Gi : le nœud entre en pression, le kubelet évince des pods ou le noyau déclenche un OOM global, alors qu'aucun conteneur n'a atteint sa limite de 1 Gi. Inversement, un seul pod pourrait monter à 1 Gi sans OOM de cgroup, mais il laisserait les trois autres à 333 Mi en moyenne... ou provoquerait l'éviction des autres s'il est seul à consommer. C'est la différence entre **planification sur requests** et **protection réelle sur limites**.

**Requests et limits** :

- **Requests** : mémoire demandée pour la planification (scheduler) et la protection (`memory.min`/`low` selon les fonctionnalités et la QoS ; le kubelet configure `memory.min` à la request pour les pods Guaranteed/Burstable selon les versions et configurations, ou utilise des mécanismes de protection du nœud). Une request n'est pas une limite dure ; le conteneur peut utiliser plus si le nœud a de la place. Si une limite est déclarée sans request, l'API recopie en général la limite dans la request.
- **Limits** : `memory.max` du conteneur (limite dure). Si le conteneur dépasse sa limite et que le reclaim ne suffit pas, l'OOM cgroup tue un processus (souvent le processus principal) → statut `OOMKilled`, redémarrage selon `restartPolicy`.
- **Limite du pod** : historiquement, Kubernetes n'a pas de champ `limits.memory` au niveau du pod ; le kubelet écrit les `memory.max` sur les cgroups de conteneurs, et le cgroup du pod sert au regroupement, à la comptabilité et à l'éviction. Les versions récentes peuvent ajouter une limite de pod (`PodLevelResources`, selon version et feature gates) ; vérifiez les deux niveaux. Les sidecars comptent dans le pod, mais chacun a son propre cgroup et sa propre limite.
- **Limite du nœud** : la capacité du nœud (allocatable) est partagée ; le kubelet réserve de la mémoire pour le système (`kube-reserved`, `system-reserved`, `eviction-hard`), et évince des pods si le nœud manque de mémoire (voir 7.3).

**QoS** :

- **Guaranteed** : tous les conteneurs ont des requests et limites mémoire (et CPU) égales ; pods prioritaires pour la protection et le placement ; le kubelet peut protéger leur mémoire (`memory.min` = request) et ils sont moins susceptibles d'être évincés.
- **Burstable** : au moins une request/limite définie et pas Guaranteed ; usage élastique jusqu'à la limite ; éviction possible en cas de pression du nœud.
- **BestEffort** : aucune request/limite ; peut utiliser la mémoire disponible mais est le premier évincé et le premier soumis à l'OOM du nœud.

**`OOMKilled`** : le processus a été tué par l'OOM killer du cgroup (limite du conteneur) ou du nœud. Vérifiez `kubectl describe pod` (`Last State: Terminated, Reason: OOMKilled, Exit Code: 137`), `kubectl get pod -o yaml`, les événements, les logs du kubelet et `dmesg` du nœud. Attention : un conteneur peut être tué par l'OOM du **pod** (limite agrégée) ou du **nœud** (pression globale/éviction), pas seulement par sa propre limite ; et un `SIGKILL` par `kubectl delete`/liveness probe a aussi le code 137 sans OOM.

**Page cache** : le working set mémoire d'un conteneur (dans `kubectl top pod`/cAdvisor) est calculé à partir de l'usage mémoire moins le page cache inactif (selon les métriques cAdvisor/Kubernetes). Un conteneur qui lit beaucoup de fichiers peut voir `container_memory_usage_bytes` élevé (cache), sans que son working set le soit ; sa limite `memory.max` s'applique néanmoins à l'usage complet (y compris le cache compté), qui peut être récupéré sous pression. Un cache sale (écritures) peut bloquer le reclaim. En cas de dimensionnement, considérez le working set (anon + cache actif + shmem) et le pic, pas seulement la moyenne.

**`/dev/shm`** : dans Docker, `--shm-size` (défaut 64 Mo) crée un tmpfs ; dans Kubernetes, le montage `/dev/shm` par défaut est un `emptyDir` medium Memory avec une taille par défaut (souvent 64 Mo, dépend du runtime/CRI). Pour les bases de données ou les applications qui utilisent beaucoup `/dev/shm`, il faut un volume `emptyDir: {medium: Memory, sizeLimit: ...}` ou un volume dédié ; les pages écrites comptent dans la mémoire du pod et peuvent provoquer un `OOMKilled`. Un volume `hostPath` vers `/dev/shm` de l'hôte est à proscrire (isolation).

**Volumes `emptyDir` mémoire** : `medium: Memory` → tmpfs, compté dans la mémoire du pod ; `sizeLimit` limite la taille du volume, mais l'usage entre aussi dans `memory.max` du conteneur. `emptyDir` par défaut écrit sur le disque du nœud, peut déclencher l'éviction disque (`ephemeral-storage`), pas la mémoire. Les volumes `secret` sont montés en tmpfs (mémoire) mais leur taille est limitée par le pod ; attention aux fuites et aux permissions.

**Sidecars et init containers** : chaque conteneur a son cgroup et sa limite ; les sidecars (proxy, log, metrics) consomment de la mémoire et comptent dans le pod, mais leur limite est distincte de celle du conteneur principal. Un sidecar en `BestEffort` peut être tué sans affecter le principal, mais peut aussi consommer la mémoire du nœud ; en pratique, donnez des requests/limits à tous les conteneurs. Les init containers s'exécutent séquentiellement ; leur pic compte dans le pod, mais une fois terminés leur mémoire est libérée.

**Limites du nœud et eviction** : le kubelet surveille la mémoire du nœud (`memory.available`, working set, etc.) et déclenche des évictions selon `evictionHard`, `evictionSoft`, `evictionPressureTransitionPeriod`, et la priorité des pods (QoS, `priorityClassName`, usage au-delà des requests). Les évictions tuent des pods (souvent BestEffort/Burstable en premier) pour préserver le nœud ; elles peuvent être précédées de `MemoryPressure` et de l'arrêt de nouveaux pods. Les réservations `kube-reserved`/`system-reserved` et `evictionHard` doivent être configurées selon la capacité et la charge ; les valeurs par défaut (par exemple `memory.available<100Mi`) ne conviennent pas à tous les nœuds.

### 7.1.1 Du manifeste au cgroup, et trois fins de vie distinctes

Le scheduler ne planifie que sur les **requests** : il place un pod si la somme des requests tient, même si la somme des limites dépasse le nœud. Le kubelet transmet la spécification au runtime (CRI), qui crée les cgroups et écrit les limites (`systemd` : `/sys/fs/cgroup/kubepods.slice/...`). Selon la version et `MemoryQoS`, le kubelet configure aussi `memory.min`/`low`/`high` ; sinon la request reste une valeur de planification et de classement à l'éviction.

Un même exit code `137` recouvre des décideurs différents ; lisez la raison et le niveau avant de corriger :

| Mécanisme | Déclencheur | Trace typique | Mitigation |
|---|---|---|---|
| OOM de cgroup | `memory.max` d'un conteneur, pod ou parent atteint, reclaim insuffisant | Noyau ; `OOMKilled`, `memory.events oom_kill`, `dmesg CONSTRAINT_MEMCG` | Limite au-dessus du pic, réduire shmem/fuite, `oom.group` |
| Éviction kubelet | Pression du nœud (`memory.available`, `MemoryPressure`) | Kubelet ; `status.reason: Evicted`, événements `Evicted` | Réservations/seuils, requests réalistes, priorité, capacité |
| OOM global du nœud | Nœud sans mémoire récupérable | Noyau ; `dmesg CONSTRAINT_NODE`, `oom_score_adj` | Réservations, overcommit maîtrisé, surveiller noyau/DaemonSets |

Un pod `Pending` (`FailedScheduling`, mémoire insuffisante) n'a atteint aucune limite : le scheduler n'a pas trouvé de nœud dont la request tient. Un exit `137` peut aussi venir d'une sonde, d'un `delete` ou d'une préemption : le code seul ne prouve pas l'OOM.

### 7.1.2 Working set, usage et cache : lire les métriques

`memory.current` et `container_memory_usage_bytes` agrègent anonyme, page cache (dont shmem selon le noyau) et noyau attribué (slab, sockets, tables, piles), hors swap. Le **working set** utilisé par `kubectl top`, l'éviction et le dimensionnement retire le cache inactif : `working_set ≈ usage - inactive_file` (`total_inactive_file` en v1). Un usage de 500 Mio pour une limite de 512 peut n'être que 150 Mio de working set si 350 Mio sont du cache propre inactif, évincé presque gratuitement. À l'inverse, 470 Mio dont 430 d'anonyme, 20 de shmem et 20 de noyau, avec peu d'`inactive_file`, donnent un working set à 92 % : le prochain pic peut tuer. `memory.current` est ramené sous `memory.max` par reclaim ; s'il y reste collé, lisez `memory.events`, `inactive_file`, `file_dirty` et PSI.

`kubectl top pod` est échantillonné, arrondi et agrège les conteneurs sans montrer limite ni composition : utilisez-le pour une tendance. Dans Prometheus/cAdvisor, excluez le conteneur pause (`POD`) et n'additionnez pas working set et champs de `memory.stat` déjà inclus.

## 7.2 Diagnostiquer un OOMKilled

**Méthode** :

1. **Confirmer l'OOM** : `kubectl describe pod` (reason `OOMKilled`, exit 137), événements, logs du kubelet (`journalctl -u kubelet`), `dmesg` du nœud. Vérifier que ce n'est pas un `SIGKILL` d'une probe, d'un delete ou d'un preemption.
2. **Identifier le niveau** : limite du conteneur, limite du pod, mémoire du nœud (éviction), ou OOM global. `kubectl get pod -o yaml` pour limits/requests/QoS ; comparer la somme des limites au nœud ; regarder `kubectl describe node` (`Allocated resources`, conditions `MemoryPressure`), métriques cAdvisor/Prometheus, `memory.events` du cgroup si accessible.
3. **Regarder la courbe** : `container_memory_working_set_bytes`, `container_memory_usage_bytes`, `container_memory_rss`, `container_memory_cache`, `container_memory_swap`, `container_spec_memory_limit_bytes` ; dériver sur la durée, corréler avec la charge et les déploiements. Le pic précède-t-il l'OOM ? Quelle est la part cache vs anon vs shmem ?
4. **Expliquer** : fuite mémoire, pic de trafic, traitement de gros fichier, `/dev/shm`, sidecar, init container, volume mémoire, limite trop basse, fragmentation/THP, page cache compté, ou nœud en pression.
5. **Corriger** : dimensionner la limite (avec marge), réduire le working set (streaming, pagination, libérer les buffers), corriger la fuite, séparer les charges, ajuster `/dev/shm`/`emptyDir`, protéger les charges critiques (`Guaranteed`, `priorityClass`), configurer l'éviction du nœud, alerter sur working set/PSI.

**Attention aux métriques** : `container_memory_usage_bytes` et `container_memory_working_set_bytes` diffèrent ; `kubectl top` peut ne pas refléter exactement la limite ; la limite du pod et la somme des limites des conteneurs ; les métriques peuvent être agrégées ou échantillonnées. Ne basez pas un dimensionnement sur un seul panneau Grafana sans comprendre la définition.

**Exemple guidé : diagnostiquer un `OOMKilled` pas à pas.** Un pod redémarre en boucle ; `kubectl describe pod` indique `Last State: Terminated`, `Reason: OOMKilled`, `Exit Code: 137`, et la limite du conteneur est `512Mi`. Voici la lecture ordonnée :

1. **Confirmer la source.** `kubectl describe pod` et les événements donnent `OOMKilled` ; `journalctl -k` ou `dmesg` sur le nœud montre une ligne `CONSTRAINT_MEMCG` avec `oom_memcg=.../pod...` et `task_memcg=.../conteneur`, `Memory cgroup out of memory: Killed process ... anon-rss:500000kB, file-rss:20480kB, shmem-rss:8192kB, pgtables:4096kB`. La présence de `CONSTRAINT_MEMCG` et d'un `oom_kill` dans le cgroup confirme l'OOM de cgroup, pas une éviction ni une sonde.
2. **Lire la composition.** Ici `anon-rss ≈ 488 Mio` sur une limite de 512 Mio, `file-rss ≈ 20 Mio`, `shmem-rss ≈ 8 Mio`, tables ≈ 4 Mio. L'anonyme domine et approche la limite : ce n'est pas un pic de page cache récupérable, c'est une mémoire vivante qui ne peut pas être évincée sans swap. `working set ≈ 500 Mio` sur 512 (≈ 98 %) : le moindre pic tue.
3. **Vérifier le niveau et l'historique.** `task_memcg` est le conteneur, `oom_memcg` peut être le pod ou un parent. Regardez `kubectl get pod -o yaml` pour `requests`/`limits`, `qosClass`, le `restartCount` et les `lastState` précédents. Si `requests.memory` vaut 128 Mi et `limits.memory` 512 Mi, le pod est Burstable ; si un parent pod a une limite agrégée plus basse, l'OOM peut venir de lui. Si `restartCount` augmente depuis des jours avec la même pente, penchez pour une fuite ou un working set sous-dimensionné plutôt qu'un pic ponctuel.
4. **Relier à la charge et aux volumes.** Corrélez l'heure de l'OOM avec un déploiement, un batch, une requête lourde, un sidecar (logs, proxy) ou un volume `emptyDir`/`/dev/shm`. Un `shmem-rss` élevé pointe vers tmpfs ; un `file-rss` élevé avec `file_dirty` pointe vers des écritures ou un stockage lent ; un `anon-rss` qui monte linéairement pointe vers une fuite ou un cache applicatif non borné.
5. **Choisir la correction.** Si le working set de régime est 450 Mio et le pic 500 Mio, une limite de 512 Mi est trop proche : passez à une limite avec marge (par exemple 700 Mi), vérifiez la capacité du nœud et des requests, corrigez le pic ou la fuite, et testez avec un pod de charge. Si le pic est réel et non fuitif, ajustez aussi la request et la QoS pour que le scheduler réserve la bonne capacité. Ne vous contentez pas d'augmenter la limite : sans corriger la cause (fuite, volume mémoire, sidecar), le pod continuera à monter.
6. **Conserver les preuves.** Avant de supprimer le pod : `kubectl describe`, `kubectl logs --previous`, `kubectl get pod -o yaml`, événements, ligne `dmesg`, et si possible une capture des courbes `working_set`, `usage`, `cache`, `rss` et de la fenêtre d'événement. Après recréation, l'UID et les compteurs cgroup repartent à zéro : sans preuve, l'incident devient impossible à reconstituer.

**Erreur fréquente** : voir `OOMKilled` et augmenter immédiatement la limite de 512 Mi à 2 Gi sans regarder la courbe. Si la cause est une fuite, vous ne gagnez que quelques heures ; si la cause est un working set mal mesuré (par exemple cache inclus), vous gaspillez la capacité du nœud et déplacez le problème vers l'éviction. **Lien avec le diagnostic réel** : un `OOMKilled` avec `anon-rss` proche de la limite et une pente régulière n'a pas la même correction qu'un `OOMKilled` avec `file-rss` élevé et des `file_dirty` qui stagnent (stockage/writeback) ou qu'une éviction avec `MemoryPressure` sur le nœud (reservations et capacité).

**Exemple de dimensionnement** : un service présente 300 Mio de working set anonyme en régime, un pic à 450, 40 de shmem, 200 de cache utile, 30 de noyau attribué et un sidecar (request 50, limite 80), avec 20 % de marge. Pic principal : 450 + 40 + 200 + 30 = 720 Mio ; limite : 720 × 1,20 = 864, arrondie à 900. Request : 300 + 40 + 200 + 30 = 570, soit 600 (inclure le cache utile ; l'exclure est un choix de performance). Le pod demande 650 Mio et plafonne à 980. Placez `memory.high` au-dessus du pic soutenu et sous `max` (ici 800-850 Mio). Sur 8 Gio (allocatable ≈ 7 168 Mio), dix pods demandent 6 500 Mio de requests (91 %, sans DaemonSets) et 9 800 Mio de limites (137 %) ; un pic simultané à 800 Mio dépasse l'allocatable et déclenche reclaim/éviction.

**Preuves à conserver** : avant de redémarrer le pod, notez `restartCount`, `lastState.terminated`, les événements, `memory.events` et les métriques de la fenêtre précédente. Un `kubectl logs --previous` vide ne prouve rien : `SIGKILL` ne vide pas les buffers. Un pod recréé a un nouvel UID et des compteurs à zéro ; corrélez avec `dmesg`.

## 7.3 Isolation multi-tenant et pièges

- **Nœuds partagés** : la somme des limites des pods peut dépasser la capacité du nœud (overcommit) ; c'est normal (requests pour la planification, limites pour le plafond), mais en cas de saturation les pods peuvent être évincés/OOM. Dimensionnez la capacité et les réservations système, surveillez l'usage réel et le PSI du nœud.
- **Sidecars et daemonsets** : les DaemonSets (CNI, logs, monitoring) consomment sur chaque nœud, souvent hors budget des pods applicatifs ; comptez-les dans la capacité et donnez-leur des limites.
- **Mémoire noyau et comptabilité** : une partie de la mémoire noyau (slab, sockets, conntrack, buffers réseau) n'est pas toujours attribuée aux pods ; le nœud peut manquer de mémoire sans qu'un pod n'atteigne sa limite. Surveillez la mémoire noyau et les réservations.
- **Shmem et IPC** : volumes `/dev/shm` partagés, `hostIPC`, `hostPID`, sockets Unix entre pods ; un pod qui lit `/dev/shm` d'un autre peut voir ses données ; isolez les namespaces et les volumes.
- **Huge pages** : les pods qui demandent des huge pages (`resources.limits.hugepages-2Mi`) consomment des pages réservées du nœud ; le pool doit être dimensionné et les pods planifiés sur les nœuds appropriés. Les fautes et la fragmentation peuvent différer de la VM.
- **`MemoryQoS`/cgroup v2** : selon la version de Kubernetes et les fonctionnalités activées, le kubelet peut configurer `memory.min`/`low` et `memory.high` pour les pods (par exemple `MemoryQoS` alpha/beta), et `memory.oom.group=1` pour les pods. Vérifiez la version, les feature gates et la configuration de votre cluster ; ne supposez pas que les requests protègent automatiquement.
- **Runtime et cgroup driver** : `systemd` est le driver recommandé ; un driver `cgroupfs` avec cgroups v2 peut fonctionner mais complique la délégation et la coexistence avec systemd. Vérifiez `kubelet --cgroup-driver` et `stat -fc %T /sys/fs/cgroup`.
- **Rootless/root** : un conteneur privilégié ou avec des capabilities peut modifier les cgroups de l'hôte, monter des systèmes de fichiers, lire la mémoire d'autres processus ; limitez les privilèges, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `seccomp`, `AppArmor`/SELinux, `capabilities.drop: ["ALL"]`. La sécurité mémoire n'est pas qu'une question de limites.

**Diagnostic d'un nœud en pression, pas à pas.** Quand plusieurs pods sont tués ou évincés en même temps, ne commencez pas par le pod : commencez par le nœud.

1. **Conditions et réservations.** `kubectl describe node` : lisez les conditions (`MemoryPressure`), les `Allocated resources` (requests et limits), `Capacity`/`Allocatable` et les réservations `kube-reserved`/`system-reserved`. Vérifiez que les `evictionHard`/`evictionSoft` sont adaptés et que `--enforce-node-allocatable` inclut bien les réservations attendues.
2. **Somme des requests et des limites.** Comparez les requests à l'`allocatable` : si elles sont proches de 100 %, le nœud est planifié plein et le moindre pic imprévu (pods au-delà de leur request) crée de la pression. Comparez les limites à l'`allocatable` : si elles dépassent largement, l'overcommit est assumé et les pics simultanés sont le risque principal.
3. **Usage réel par pod.** Additionnez les working sets réels (hors cache inactif) et les `container_memory_usage_bytes` par conteneur, en incluant les DaemonSets, les sidecars et les conteneurs d'infrastructure. Un pod peut être sous sa request mais l'ensemble des pods au-dessus de leurs requests peut suffire à saturer le nœud.
4. **Mémoire non attribuée.** Regardez la mémoire noyau (slab, sockets, conntrack, buffers), les volumes tmpfs et les processus hors Kubernetes. Une partie de la mémoire noyau n'est pas toujours imputée aux pods : le nœud peut manquer de mémoire sans qu'aucun pod n'atteigne sa limite.
5. **Qui a été tué et comment.** Distinguez les événements `Evicted` (kubelet) des `OOMKilled` (noyau/memcg) et des OOM globaux (`CONSTRAINT_NODE` dans `dmesg`). Regardez les priorités (`priorityClassName`), la QoS et l'ordre temporel : le kubelet évince généralement BestEffort, puis Burstable au-delà de leurs requests, et protège les Guaranteed.
6. **Corriger à la bonne échelle.** Ajustez les requests (pour que le scheduler réserve la vraie capacité), les limites (pour plafonner les pics), les réservations/eviction (pour préserver le nœud), la répartition des charges (anti-affinité, DaemonSets limités) et les volumes mémoire. Ajoutez une marge N+1 et testez une saturation contrôlée avant la production.

**Exemple chiffré.** Un nœud de 8 Gio d'`allocatable` héberge des pods dont les requests totalisent 7,2 Gio (90 %) et dont les working sets réels totalisent 8,4 Gio (105 %) parce que plusieurs Burstable dépassent leurs requests. Un batch lance 2 Gio de lecture en cache et un pod memory-hungry monte à 1 Gio : `memory.available` passe sous `evictionHard`, le kubelet passe le nœud en `MemoryPressure` et évince des pods BestEffort/Burstable ; si la pression continue, le noyau peut déclencher un OOM global. Aucun conteneur n'a forcément dépassé son `memory.max` : le problème est la somme des working sets par rapport à la capacité, pas un seul pod. **Erreur fréquente** : se fier uniquement à `kubectl top nodes` (échantillonné et incomplet) ou à la somme des `limits` pour conclure que le nœud est surchargé alors que ce sont les requests/réservations ou la mémoire noyau qui manquent. **Lien avec le diagnostic réel** : corrélez `MemoryPressure`, `Evicted`, `OOMKilled`, `dmesg`, les requests et les working sets réels ; une éviction sans `OOMKilled` n'est pas un OOM de cgroup.

### 7.3.1 Capacité du nœud, sidecars et limites de l'isolation

La capacité planifiable d'un nœud vaut approximativement `allocatable ≈ capacity - system-reserved - kube-reserved - evictionHard`. Sur 16 Gio (16 384 Mio) avec 1 024 de `system-reserved`, 1 024 de `kube-reserved` et 200 de `evictionHard`, allocatable ≈ 14 136 Mio. Après 1 200 Mio de DaemonSets et 15 % de marge, il reste environ 10 996 Mio de requests applicatives. Avec des pods à 650/980 Mio, on en place 16 par les requests (10 400 Mio), mais leurs limites totalisent 15 680 Mio et un pic corrélé (16 × 800 + 1 200 = 14 000 Mio) frôle l'allocatable : `MemoryPressure` et évictions. Vérifiez l'application des réservations (`--enforce-node-allocatable`) et prévoyez N+1, drain et `maxSurge`.

Un sidecar a son cgroup et sa limite propres ; un init container peut réserver plus que le régime normal au démarrage, et les pages qu'il écrit dans un volume mémoire persistent après sa mort. Un sidecar `BestEffort` est évincé en premier ; overhead de runtime et conteneurs de debug s'ajoutent aussi. Enfin, les cgroups ne protègent ni du noyau partagé, ni des canaux auxiliaires (KSM, THP, cache), ni d'un conteneur privilégié, de `hostPID`/`hostIPC`, d'un `hostPath` vers `/dev/shm` ou `/proc`, ni d'un `/sys/fs/cgroup` accessible en écriture : exigez non-root, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`, seccomp/LSM et `cgroupns` privé, et vérifiez-le dans les manifestes et le cluster.

## 7.4 TP associé / exercice de dimensionnement

Le TP 6 (Module 8) propose un audit mémoire et un dimensionnement multi-tenant complet. Pour ce module, réalisez l'exercice suivant sur un cluster de test ou un nœud local (kind/minikube) :

**But de chaque étape :**

- **Étape 1** : reproduire un `OOMKilled` de cgroup et apprendre à lire la chaîne complète (manifeste → QoS → cgroup → OOM → `restartPolicy`). Vous devez expliquer pourquoi le pod est Burstable et pourquoi le processus meurt vers 256 Mio et non à 512 Mio.
- **Étape 2** : montrer que `/dev/shm` ou `emptyDir: {medium: Memory}` est de la mémoire comptée dans le cgroup ; comparer `df`, `memory.current` et le working set, et distinguer `ENOSPC` (volume plein) d'un `OOMKilled` (cgroup plein).
- **Étape 3** : comparer `Guaranteed` et `Burstable` sous pression du nœud : ce n'est pas la limite qui change, c'est la protection et l'ordre d'éviction. Vous devez savoir dire pourquoi `requests = limits` ne garantit pas l'absence d'OOM de nœud si la capacité totale est insuffisante.
- **Étape 4** : transformer les mesures en dimensionnement (requests, limits, marge, sidecar, volumes) et justifier chaque valeur par un working set, un pic et un test, pas par une intuition.

1. Déployez un pod avec un conteneur qui alloue progressivement de la mémoire anonyme, une limite de 256 Mo, et un sidecar léger. Provoquez un dépassement et observez `OOMKilled`, les événements, les métriques et les logs du nœud.
2. Ajoutez un volume `emptyDir` `medium: Memory` et écrivez-y 100 Mo ; observez la mémoire du pod et la limite.
3. Passez le pod en `Guaranteed` (requests = limits) et comparez le comportement à la pression du nœud (avec précaution).
4. Rédigez un dimensionnement (requests, limits, sidecar, `/dev/shm`, marge) pour un service décrit : 250 Mo de working set anon en régime, pics à 400 Mo, 150 Mo de page cache utile, sidecar 60 Mo, un traitement batch qui lit un CSV de 2 Go en streaming.

**Grille de résultats à consigner.** Notez les valeurs et l'explication attendue pour chaque scénario :

| Observation | Pod Burstable (`64Mi`/`256Mi`) | Pod Guaranteed (`256Mi`/`256Mi`) | Volume `emptyDir` Memory (`64Mi`) | Ce qu'il faut savoir expliquer |
|---|---|---|---|---|
| `status.qosClass` | `Burstable` | `Guaranteed` (`requests.cpu` et `limits.cpu` égaux aussi) | dépend du pod hôte | `Guaranteed` exige l'égalité mémoire **et** CPU pour tous les conteneurs |
| Raison de fin (`lastState.terminated.reason`) | `OOMKilled` | `OOMKilled` si dépassement de 256 Mio | pas d'OOM si volume borné à 64 Mio, pod vivant | Un volume plein peut donner `ENOSPC` sans tuer le processus |
| Code de sortie | `137` | `137` (ou autre si sonde/delete) | 0 ou processus vivant | `137` seul ne prouve pas l'OOM : corréler avec `reason` |
| `restartCount` | augmente (si `restartPolicy: Always`/`OnFailure`) ; 0 avec `Never` | idem | 0 tant que le pod ne meurt pas | `restartPolicy: Never` fige l'état pour l'observation |
| `kubectl describe pod` / événements | `OOMKilled`, éventuel `BackOff` | `OOMKilled`, pas d'`Evicted` si le nœud va bien | événements de volume ou d'écriture | Les événements donnent la chronologie et la raison |
| `dmesg` sur le nœud | `CONSTRAINT_MEMCG`, `oom_memcg` = pod/conteneur | idem, mais la protection `min` peut changer le comportement | pas de ligne OOM si `ENOSPC` | `oom_memcg` et `task_memcg` peuvent différer |
| Mémoire du pod (`kubectl top`, cAdvisor) | working set ≈ 250 Mio au pic, usage ≈ limite | working set ≈ 250 Mio, `min` ≈ request | `memory.current` monte avec les écritures tmpfs | `working_set` exclut le cache inactif, pas le shmem |
| Occupation du volume | n/a | n/a | `df` ≈ 64 Mio pleins ; `ENOSPC` au-delà | `sizeLimit` borne le tmpfs, `memory.max` borne le cgroup |
| Capacité du nœud | somme des requests ≤ allocatable ; somme des limites peut la dépasser | protection à l'éviction, pas une garantie absolue | le shmem grignote la capacité du nœud | Dimensionner avec les working sets et les réservations, pas les seuls `limits` |

**Critères de réussite** : vous savez distinguer OOM conteneur/pod/nœud, lire les métriques pertinentes, et justifier les valeurs avec des marges et des tests.

### Manifeste prêt à copier

Le manifeste suivant crée un pod qui alloue 64 blocs de 8 MiB, soit 512 MiB, alors que sa limite est de 256 MiB. C'est volontaire : le conteneur doit être tué par l'OOM du cgroup et finir en `OOMKilled`.

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: mem-oom-demo
spec:
  restartPolicy: Never
  containers:
  - name: app
    image: python:3.12-alpine
    command:
    - python
    - -c
    - |
      import time
      blocks = []
      for i in range(64):
          blocks.append(bytearray(8 * 1024 * 1024))
          print(f"{i + 1} x 8 MiB alloués", flush=True)
          time.sleep(0.05)
    resources:
      requests:
        memory: "64Mi"
      limits:
        memory: "256Mi"
```

Enregistrez ce contenu dans `mem-oom-demo.yaml`, puis exécutez :

```bash
kubectl apply -f mem-oom-demo.yaml
kubectl get pod mem-oom-demo -w
```

Dans un autre terminal, pendant ou après l'exécution :

```bash
kubectl describe pod mem-oom-demo
kubectl get pod mem-oom-demo -o jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}{"\n"}'
kubectl get pod mem-oom-demo -o jsonpath='{.status.qosClass}{"\n"}'
kubectl logs mem-oom-demo --previous
kubectl delete pod mem-oom-demo
```

La sortie attendue contient `OOMKilled`, un code de sortie `137` et une QoS `Burstable` (request `64Mi` différente de la limite `256Mi`). Pour observer un pod `Guaranteed`, remplacez `requests.memory` par `"256Mi"` et ajoutez `requests.cpu` et `limits.cpu` à la même valeur (par exemple `100m`), puis recréez-le : la QoS n'est `Guaranteed` que si les requêtes et limites CPU et mémoire sont définies et égales pour tous les conteneurs.

**Lecture pas à pas du manifeste et des commandes.** Chaque ligne du manifeste sert une démonstration précise :

1. `apiVersion: v1`, `kind: Pod`, `metadata.name: mem-oom-demo` : un pod nu, sans contrôleur (Deployment/ReplicaSet). `restartPolicy: Never` est essentiel : avec `Always`, le kubelet redémarrerait le conteneur en boucle et vous ne verriez pas facilement l'état `OOMKilled` stabilisé. Avec `Never`, le conteneur reste terminé et `lastState.terminated.reason` est lisible.
2. `image: python:3.12-alpine` et `command: [python, -c, ...]` : l'image fournit Python ; `command` remplace l'entrypoint/CMD de l'image. Le script s'exécute comme processus principal du conteneur (PID 1 dans le namespace PID du conteneur).
3. Le script : `blocks = []` garde une référence à chaque bloc pour empêcher le ramasse-miettes de les libérer ; la boucle `for i in range(64)` crée `bytearray(8 * 1024 * 1024)`, soit 8 Mio **initialisés et touchés** (pas seulement réservés virtuellement) ; `blocks.append(...)` les conserve ; `print(..., flush=True)` rend la progression visible dans les logs, et `time.sleep(0.05)` ralentit la croissance (environ 160 Mio/s) pour laisser le temps d'observer les métriques. Au total, le script veut 64 × 8 = 512 Mio, soit le double de la limite de 256 Mio : l'OOM doit survenir vers le 32e bloc, avant la fin de la boucle.
4. `resources.requests.memory: "64Mi"` et `resources.limits.memory: "256Mi"` : la request sert au scheduler et à la QoS ; la limite est écrite dans `memory.max` du cgroup du conteneur. Avec 64 Mi de request et 256 Mi de limite, la QoS est `Burstable` (et non `Guaranteed`, qui exigerait requests = limits pour la mémoire **et** le CPU sur tous les conteneurs). Notez que `Mi` est binaire (1 Mi = 1 048 576 octets) : 256 Mi valent 268 435 456 octets.
5. `kubectl apply -f mem-oom-demo.yaml` crée le pod ; `kubectl get pod mem-oom-demo -w` suit ses phases (`Pending` → `Running` → `CrashLoopBackOff` ou `Error`/terminé selon le redémarrage). `Pending` signalerait un problème de planification (requests/capacité, image), pas un OOM.
6. `kubectl describe pod mem-oom-demo` affiche `State`/`Last State`, `Reason: OOMKilled`, `Exit Code: 137`, les événements (`Created`, `Started`, `BackOff` éventuel) et la limite. La commande `jsonpath` sur `lastState.terminated.reason` extrait la raison ; si le conteneur n'a pas encore terminé ou si `restartPolicy: Always` l'a déjà redémarré, vérifiez aussi `state.terminated` et l'historique. `kubectl logs mem-oom-demo --previous` montre les dernières lignes avant la mort (utile car `flush=True` a vidé le tampon) : vous devez voir la progression s'arrêter autour de 32 × 8 Mio.
7. `kubectl get pod ... qosClass` doit afficher `Burstable`. `kubectl delete pod mem-oom-demo` nettoie le pod et son cgroup ; avant de supprimer, notez `restartCount`, `lastState`, les événements et, si possible, la ligne OOM de `dmesg` sur le nœud (`CONSTRAINT_MEMCG`, `oom_memcg`, `task_memcg`, `anon-rss`).
8. Pour observer un `Guaranteed` à la place, remplacez `requests.memory` par `256Mi` et ajoutez `requests.cpu: "100m"` et `limits.cpu: "100m"` (même valeur). Sans la partie CPU, le pod resterait `Burstable` malgré l'égalité mémoire. Pour obtenir un `BestEffort`, retirez complètement le bloc `resources`.
9. Pour le volume mémoire : le snippet `volumeMounts`/`volumes` doit être fusionné au bon niveau (`volumeMounts` sous le conteneur, `volumes` sous `spec`). Le volume `emptyDir` avec `medium: Memory` est un tmpfs ; `sizeLimit: 64Mi` borne le système de fichiers, tandis que les pages écrites sont aussi comptées dans `memory.max` du conteneur/pod. `dd if=/dev/zero of=/data/fill bs=1M count=200` doit échouer vers 64 Mio avec `No space left on device` (`ENOSPC`) sans nécessairement déclencher d'OOM ; si le conteneur a déjà consommé l'essentiel de sa limite en anonyme, l'écriture peut déclencher un OOM avant le `ENOSPC`. Après coup, `df -h /data` et `cat /sys/fs/cgroup/.../memory.current` ne mesurent pas la même chose : le premier mesure le tmpfs, le second tout le cgroup.
10. Si vous voyez `Pending`, `Evicted` ou `137` sans `OOMKilled`, référez-vous au tableau 7.1.1 : le diagnostic change complètement (capacité du nœud, pression kubelet ou signal externe).

Pour un volume mémoire explicitement borné, ajoutez ce volume et ce montage dans le conteneur :

```yaml
    volumeMounts:
    - name: data-memoire
      mountPath: /data
  volumes:
  - name: data-memoire
    emptyDir:
      medium: Memory
      sizeLimit: 64Mi
```

Puis écrivez dedans avec `kubectl exec mem-oom-demo -- dd if=/dev/zero of=/data/fill bs=1M count=200` depuis un conteneur qui reste vivant (ajoutez un `sleep`, sinon il se termine avant). Deux limites se superposent : `sizeLimit: 64Mi` borne le tmpfs (`ENOSPC` vers 64 Mio), mais les pages écrites comptent aussi dans `memory.max` et le working set. Un volume plein n'est donc pas un OOM ; pour un OOM par volume, conteneur, volumes et sidecars doivent dépasser la limite du conteneur ou du pod. `df` et `memory.current` ne mesurent pas la même chose.

## 7.5 Vérifiez votre compréhension

1. Pourquoi un pod peut-il être tué par OOM alors que son conteneur n'a pas atteint sa limite ?
2. Quelles métriques regarder pour un `OOMKilled` et pourquoi `container_memory_usage_bytes` seul peut-il tromper ?
3. Pourquoi `/dev/shm` ou un `emptyDir` mémoire peuvent-ils provoquer un `OOMKilled` ?
4. Pourquoi les DaemonSets et la mémoire noyau compliquent-ils le dimensionnement d'un nœud ?
5. Pourquoi les requests ne protègent-elles pas toujours contre l'éviction ou l'OOM ?

**Éléments de réponse**

1. Parce que la limite du pod (agrégée), celle du nœud, l'OOM global ou l'éviction du kubelet peuvent survenir avant la limite de son conteneur
    - Le sidecar ou un autre conteneur du pod peut aussi consommer le budget.

2. `container_memory_working_set_bytes` (working set), `container_memory_usage_bytes`, `container_memory_rss`, `container_memory_cache`, les limites (`container_spec_memory_limit_bytes`), `container_memory_swap`, et les événements/dmesg.
    - L'usage inclut le page cache récupérable, donc un usage proche de la limite peut être sain si le working set est bas, et inversement un working set sous-estimé peut cacher la pression.

3. Parce que les fichiers tmpfs/shmem sont stockés en RAM et comptés dans la mémoire du conteneur/pod :
    - Écrire dans `/dev/shm` ou un volume `emptyDir` mémoire consomme le budget `memory.max` et peut déclencher le reclaim/l'OOM.

4. Parce que les DaemonSets s'exécutent sur chaque nœud et consomment de la mémoire hors des pods applicatifs :
    - La mémoire noyau (slab, sockets, conntrack, buffers) peut être importante et n'est pas entièrement attribuée aux pods
    - Il faut réserver (`kube-reserved`/`system-reserved`) et surveiller.

5. Parce que les requests servent à la planification et à certaines protections (`memory.min/low`) mais pas à plafonner l'usage :
    - En cas de pression du nœud, les pods Burstable/BestEffort peuvent être évincés, et les OOM de pod/nœud ou les dépassements de limites peuvent tuer des processus.
    - Les requests ne sont pas des garanties absolues de mémoire physique.


> **À retenir**
> - **Requests = planification/protection, limits = plafond dur** ; le pod et le nœud ont aussi leurs limites.
> - **`OOMKilled` se diagnostique à trois niveaux** : conteneur, pod, nœud ; vérifiez les événements et les métriques.
> - **`/dev/shm`, `emptyDir` Memory, sidecars et init containers comptent** dans la mémoire.
> - **Le page cache et la mémoire noyau** ne se lisent pas dans le seul RSS ; dimensionnez avec le working set et les pics.

# Module 8 — Dimensionner, exploiter, sécuriser et auditer

> **Objectifs**
>
> - Construire un budget mémoire par service et par nœud : working set, pics, cache, noyau, marges.
> - Choisir les limites (`high`, `max`, `low/min`, `swap.max`), les alertes et les indicateurs (PSI, `events`, working set).
> - Organiser l'exploitation : changements, tests de pression, incidents, fuites, redémarrages.
> - Auditer la sécurité mémoire : secrets, core dumps, swap, KSM, privilèges, isolation, tmpfs.
> - Réaliser le TP 6 : audit mémoire complet et dimensionnement multi-tenant, avec rapport reproductible.

**Durée** : 4 h · **Prérequis** : Modules 1-7 · **TP associé** : TP 6.

## 8.0 Comprendre les concepts

Dimensionner n'est pas « prendre le pic observé et ajouter 20 % ». Il faut d'abord comprendre le **working set** : les pages réellement nécessaires pour que l'application garde ses performances, par opposition aux pages de cache que le noyau peut récupérer. Un service qui a besoin de 1 Go de tas et de 3 Go de page cache peut très bien fonctionner avec une limite de 2 Go si le cache est froid, mais ralentira fortement si le cache est essentiel à son débit. On dimensionne donc par classe de charge et par marge de queue, pas seulement par moyenne.

L'audit mémoire consiste à croiser plusieurs vues : consommation par cgroup, pression PSI, défauts de page majeurs, swap, récupération, fragmentation, statistiques de l'allocateur et journaux d'OOM. Une fuite se reconnaît à une croissance monotone de la mémoire anonyme ou d'un type d'objet, pas à un RSS élevé ; une fragmentation se voit dans les échecs d'allocation ou de compaction malgré de la RAM libre ; un pic de latence peut venir du reclaim ou de la compaction et non d'une fuite.

Le module insiste enfin sur le **cycle de vie** : prévoir la montée en charge, les redémarrages, les déploiements, les sauvegardes et les pics de trafic. Les alertes utiles combinent seuil d'usage, vitesse de croissance, PSI et compteurs d'événements, avec un runbook qui dit quoi regarder et quelle action prendre. Un système bien dimensionné n'est pas celui qui ne souffre jamais, c'est celui dont on comprend la marge et dont les dégradations restent bornées et observables.

## 8.1 Construire un budget mémoire

Un budget mémoire crédible part de mesures sous charge, pas d'une moyenne historique. Pour chaque service, établissez :

| Poste | Mesure / source | Marge |
|---|---|---|
| Anonyme privé (working set) | RSS/USS, `memory.stat` `anon`, courbe sur cycle complet (jour, semaine, mois) | Pic observé + marge (10-30 % selon variance) |
| Anonyme partagé / shmem | `shmem`, `/dev/shm`, volumes `emptyDir` Memory, IPC | Selon usage réel, borné par `size` et par la limite |
| Page cache utile | `file`, cache chaud, taux de réutilisation | Récupérable, mais à inclure si la performance en dépend |
| Page cache sale | `file_dirty`, `file_writeback` | Marge I/O ; limité par le writeback |
| Kernel attribué | `slab`, `sock`, `pagetables`, `kernel_stack` | Selon profil, souvent sous-estimé |
| Huge pages | `hugetlb`, THP | Prévoir la granularité (2 Mo/1 Go) |
| Pic de rafale | test de charge, benchmark, replay | Marge explicite |
| Pic de traitement | batch, import, indexation, sauvegarde | Fenêtre dédiée ou limite adaptée |
| Fragmentation / compaction | `compact_stall`, échecs THP | Marge ou stratégie hugetlbfs |

**Règles** :

- Le **working set** (anon + cache actif + shmem + une partie du noyau) est la base du dimensionnement ; le page cache inactif est récupérable, mais son éviction peut coûter des performances.
- Une limite `memory.max` doit être **au-dessus du pic soutenu**, pas du pic théorique inconnu : prévoyez une marge pour les rafales, les fuites lentes et les variations de charge. Une limite trop basse provoque des OOM ; trop haute, elle laisse un service envahir le nœud et déclencher l'éviction des autres.
- `memory.high` peut être placé à un niveau qui déclenche le reclaim/throttling avant `max` (par exemple working set + marge, ou 80-90 % de `max`) ; il ne doit pas être si bas qu'il throttle le service en régime normal.
- **Requests** : proches du besoin réel (working set moyen/pic raisonnable) pour une planification correcte et une protection ; ne sous-estimez pas pour « faire tenir plus de pods », car le nœud peut se retrouver en pression.
- **Sum des limites vs capacité du nœud** : l'overcommit des limites est normal (les pics ne sont pas simultanés), mais surveillez l'usage réel, la pression (PSI) et les évictions. Réservez la mémoire système et les DaemonSets.
- **Tests** : scénarios de rafale, de fuite simulée, de fichier géant, de saturation de `/dev/shm`, de charge multi-tenant ; vérifiez les seuils, les alertes, le comportement de redémarrage et la récupération.

### 8.1.1 Du working set au budget chiffré, et le piège de l'overcommit

Le budget ne se calcule pas en ajoutant « 20 % » à un RSS moyen. Il faut partir du **pic soutenu** et de sa composition, puis distinguer ce qui est récupérable de ce qui ne l'est pas. Exemple pour un service en régime : 400 Mio d'anonyme (working set), un pic de rafale à 700 Mio, 200 Mio de page cache utile à la latence, 40 Mio de shmem, 30 Mio de mémoire noyau attribuée (slab, sockets, tables) et un sidecar de 80 Mio. Le pic du conteneur principal vaut `700 + 200 + 40 + 30 = 970 Mio` ; avec 20 % de marge, sa limite se place autour de 1 164 Mio, arrondie à 1 200 Mio. La request ne se calcule pas sur le pic de rafale mais sur le régime soutenu et les besoins de planification : `(400 + 200 + 40 + 30) × 1,10 ≈ 737 Mio`, soit environ 750 Mio. Le sidecar a son propre cgroup : ajoutez sa request et sa limite au pod, pas au conteneur principal.

Le cache utile mérite une décision explicite. Le retirer de la request sous-estime la mémoire nécessaire à la performance ; le retirer de la limite laisse le noyau évincer le cache sous pression, ce qui peut faire chuter le débit sans OOM. À l'inverse, compter deux fois le même cache (dans le working set et dans une ligne « cache » séparée) conduit à surdimensionner. Les **huge pages**, elles, sont réservées et ne se récupèrent pas comme du page cache : traitez-les comme un poste à part, avec leur granularité (2 Mio ou 1 Gio) et leur pool par nœud. Les pages sales (`file_dirty`, `file_writeback`) peuvent retarder le reclaim : prévoyez la latence d'écriture et la limite de writeback, pas seulement l'occupation.

L'**overcommit** est normal : la somme des limites des pods dépasse souvent la capacité du nœud parce que les pics ne sont pas simultanés. Sur un nœud de 8 Gio, des pods qui totalisent 12 Gio de limites peuvent tenir si leurs working sets restent sous la capacité disponible et si le reclaim fonctionne. Le risque apparaît quand les pics sont **corrélés** (tous les pods traitent le même lot à la même heure, un déploiement recharge les caches, un DaemonSet grossit) ou quand la somme des requests remplit déjà le nœud et que les pics ne laissent aucune marge de reclaim. Vérifiez donc trois choses séparément : les requests du scheduler, la somme des limites et le scénario de pic simultané. Ajoutez les DaemonSets, la mémoire noyau et les réservations système ; un nœud peut manquer de mémoire sans qu'aucun pod n'ait atteint sa propre limite.

`memory.high` est un outil de lissage, pas une seconde limite dure : placez-le au-dessus du pic soutenu et sous `memory.max` pour que le noyau ralentisse les allocations et récupère le cache avant d'arriver à l'OOM. S'il est trop bas, le service subit un throttling permanent et des latences inutiles ; s'il est trop haut, il ne sert à rien. Après un changement, mesurez `memory.events` (`high`, `max`, `oom`, `oom_kill`), le PSI et la latence applicative sur un cycle complet ; une baisse de RSS obtenue par une éviction agressive du cache n'est pas un gain si le p99 se dégrade.

## 8.2 Alertes et supervision

Indicateurs à suivre par service et par nœud :

- **Mémoire** : `working_set`, `memory.current`/`memory.max` (ratio), `memory.peak`, `memory.stat` (anon/file/shmem/slab), `memory.events` (`high`/`max`/`oom`/`oom_kill`), `memory.pressure` (`some`/`full`).
- **Nœud** : `MemAvailable`, PSI global (`/proc/pressure/memory`), `Dirty`/`Writeback`, `SlabSUnreclaim`, `PageTables`, `numa_*`, `compact_stall`, `swap` (usage, I/O), évictions Kubernetes, `MemoryPressure`.
- **Applicatif** : latence p99/p99.9, erreurs, GC (pour les langages à GC), taille des files, âge des sessions, taux de cache, `OOMKilled`/redémarrages.
- **Stockage** : si le service utilise `emptyDir` disque, `/dev/shm`, volumes temporaires, swap/zram : capacité, inodes, latence.

**Seuils** : ne posez pas seulement une alerte sur « usage > 80 % » : un page cache élevé est sain ; une alerte sur PSI, sur la dérive du working set (croissance monotone), sur `memory.events` (oom/high) et sur le ratio working set/limite est plus pertinente. Prévoyez des seuils d'avertissement et critique, une fenêtre de lissage, et des alertes sur les redémarrages/OOM. Testez les alertes (fault injection) et documentez les runbooks.

**Métriques et comptabilité** : dans Prometheus/cAdvisor, vérifiez la définition de `container_memory_working_set_bytes`, `container_memory_usage_bytes`, `container_memory_cache`, `container_memory_rss`, `kube_pod_container_resource_limits`, etc. Un panneau peut être trompeur si la métrique inclut le cache ou si l'agrégation est mauvaise ; documentez la formule utilisée.

**Capacity planning** : suivez la tendance du working set par service (p95/p99 sur 7/30 jours), la croissance liée aux données (cache, index, sessions, fuites), la marge du nœud, le nombre de pods par nœud, les réservations, les évictions. Prévoyez la capacité avant que le ratio working set/limite ou la pression ne devienne critique ; n'attendez pas l'OOM.

### 8.2.1 Concevoir des alertes qui distinguent croissance, pression et cache

Une alerte « mémoire > 80 % » est presque toujours mauvaise parce qu'elle mélange trois signaux : le cache récupérable, la pression réelle et la croissance lente. Séparez-les. Le **ratio working set / limite** répond à « le service approche-t-il de son plafond ? » ; le **PSI** (`some` et `full`) répond à « les tâches perdent-elles du temps à attendre la mémoire ? » ; `memory.events` (`high`, `max`, `oom`, `oom_kill`) répond à « le noyau a-t-il déjà dû intervenir ? » ; la **dérive** du working set sur une fenêtre longue répond à « le service fuit-il ou grossit-il ? ». Un service avec 85 % d'usage mais 40 % de working set et un PSI nul est probablement sain ; un service à 60 % avec un PSI `some` élevé et des `memory.events` qui montent souffre déjà.

Les compteurs de `memory.events` et les compteurs d'OOM sont monotones : une alerte sur leur valeur absolue se déclencherait indéfiniment après un incident. Utilisez une variation (`increase`/`delta`) sur une fenêtre courte pour l'incident aigu, et une fenêtre plus longue pour la fuite lente. Pour éviter les allers-retours, combinez un seuil maintenu quelques minutes avec un second seuil de confirmation, et testez l'alerte par injection de charge ou de pression. Une règle qui ne s'est jamais déclenchée en test est une hypothèse, pas un garde-fou.

Exemple de politique lisible : alerte **page** si `working_set / limite > 0,90` pendant 5 minutes **ou** si `PSI some > 0,20` pendant 10 minutes **ou** si `oom_kill` augmente sur 5 minutes ; alerte **ticket** si le working set croît de plus de 10 % par heure pendant 6 heures sans hausse de charge, ou si le ratio dépasse 0,75 sur 7 jours. Chaque alerte doit nommer le service, le pod, la version, le nœud et le runbook. Ajoutez un indicateur de **marge du nœud** (working sets agrégés + réservations + DaemonSets comparés à l'allocatable) et une alerte `MemoryPressure`/`Evicted`, car un pod peut être tué par le nœud sans avoir atteint sa limite.

Enfin, vérifiez la **définition des métriques** avant de poser un seuil : `container_memory_working_set_bytes` et `container_memory_usage_bytes` ne comptent pas la même chose ; les conteneurs `POD` (pause) et les sidecars sont parfois agrégés ou exclus selon la requête ; `kubectl top` est échantillonné et arrondi. Écrivez la formule dans le tableau de bord et testez-la sur un pod connu. Une alerte correcte sur une métrique mal définie produit soit du bruit, soit un silence dangereux.

## 8.3 Exploitation et sécurité mémoire

**Gestion des changements** : toute modification de limite, de configuration de noyau, de swap, de THP, de KSM ou de `/dev/shm` doit être testée, mesurée et réversible. Versionnez les manifestes et les paramètres (Ansible, Helm, GitOps), documentez les valeurs et les raisons.

**Incidents** : runbook pour OOM, pression mémoire, fuite, saturation `/dev/shm`, éviction de nœud ; collecter les métriques, événements kubelet, logs applicatifs, `dmesg`, `memory.events`, `memory.stat` avant de redémarrer ; identifier le niveau (conteneur/pod/nœud) ; corriger ou mitiguer (augmenter la limite temporairement si le nœud a de la marge, déplacer la charge, redémarrer proprement, ajuster `/dev/shm`) ; faire un post-mortem avec la cause racine et les actions de prévention.

**Fuites** : une croissance lente et monotone du working set, non expliquée par la charge, est suspecte. Outils : profils mémoire (heap profilers, `pprof`, `valgrind massif`, `heaptrack`, `jemalloc` profiling), suivi des allocations, `smaps_rollup` par période, comparaison après redémarrage. En conteneur, un redémarrage planifié peut être une mitigation temporaire, pas une solution ; identifiez la fuite (objets, caches non bornés, connexions, buffers, références, shmem).

**Sécurité** :

- **Secrets** : pas de secrets dans les logs, variables d'environnement visibles, images, manifestes en clair ; volumes secret, chiffrement, rotation, durée de vie courte ; `mlock`/`memfd_secret` si pertinent ; core dumps limités ; swap chiffré/désactivé.
- **Isolation** : namespaces, utilisateurs non root, `readOnlyRootFilesystem`, capabilities minimales, seccomp/AppArmor/SELinux, `allowPrivilegeEscalation: false` ; pas de `hostPath` vers `/dev/shm` ou `/proc` de l'hôte ; attention aux conteneurs privilégiés (ils peuvent lire la mémoire de l'hôte).
- **Cgroups** : ne donnez pas accès en écriture à `/sys/fs/cgroup` de l'hôte ; utilisez `cgroupns` privé ; vérifiez les délégations.
- **KSM / THP / zswap** : ce sont des mécanismes partagés ; évaluez les canaux auxiliaires et la confidentialité dans un environnement multi-tenant hostile ; isolez les charges sensibles sur des nœuds dédiés si nécessaire.
- **Kernel** : mises à jour de sécurité, `unprivileged_bpf_disabled`, `kptr_restrict`, `dmesg_restrict`, `perf_event_paranoid` ; un conteneur compromis ne doit pas pouvoir lire la mémoire d'autres locataires ni charger du code noyau.
- **Sauvegardes et rétention** : les volumes mémoire ne sont pas sauvegardés (ou seulement via snapshot applicatif) ; les données sensibles ne doivent pas se retrouver dans des core dumps ou des logs de crash.

### 8.3.1 Auditer la sécurité mémoire par scénarios, pas par cases à cocher

Un audit concret part de trois scénarios d'attaque et remonte les contrôles qui les bloquent. **Scénario 1 : un pod compromis lit la mémoire d'un voisin.** Le pod tente d'accéder à `/proc/<pid>/mem`, d'utiliser `ptrace`, de monter `/sys/fs/cgroup` ou `/dev/shm` de l'hôte, ou d'exploiter un conteneur privilégié. Les contrôles sont : utilisateur non root, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`, `hostPID`/`hostIPC` à false, pas de `hostPath` vers `/proc`, `/sys` ou `/dev/shm`, seccomp et AppArmor/SELinux actifs, `cgroupns` privé, et aucun accès en écriture aux cgroups de l'hôte.

**Scénario 2 : un secret fuit par un fichier ou un canal mémoire.** Le secret peut partir dans un core dump, un log de crash, un volume `emptyDir` mémoire, `/dev/shm`, le swap, un snapshot de VM ou une image de conteneur. Vérifiez la politique de core dump (`core_pattern`, limites `RLIMIT_CORE`, `systemd-coredump`), la présence de swap chiffré ou désactivé, les droits de `/dev/shm`, la durée de vie des volumes mémoire, et la manière dont les secrets sont montés (fichier, variable d'environnement, agent). Un secret dans une variable d'environnement est visible dans `/proc/<pid>/environ` pour un processus du même espace de noms ; un secret dans un fichier tmpfs reste en mémoire et peut finir dans un core. Préférez des secrets à durée de vie courte, montés en lecture seule, avec rotation et sans journalisation.

**Scénario 3 : un locataire dégrade ou observe les autres.** KSM, THP, zswap, compression de mémoire et partage de pages sont des mécanismes globaux qui peuvent créer des canaux auxiliaires ou des effets de bord. Un locataire peut aussi déclencher de la pression mémoire pour évincer les pods d'un autre, ou saturer les nœuds avec des `emptyDir` et des huge pages. Les contrôles sont : nœuds dédiés pour les charges sensibles, quotas et limites par locataire, priorityClass et protections `Guaranteed`, surveillance du PSI par pod et par nœud, et politiques d'éviction testées. KSM n'est pas « gratuit » : désactivez-le ou limitez-le sur les nœuds multi-tenant hostiles, et vérifiez son état réel (`/sys/kernel/mm/ksm/run`, pages partagées).

Un audit reproductible collecte des **preuves** : manifestes YAML des pods et des sidecars, sortie de `kubectl get pod -o yaml`, configuration du runtime, paramètres noyau et cgroup, droits des volumes, résultats de tests négatifs (un pod non privilégié doit échouer à monter `/dev/shm` de l'hôte). Horodatez, calculez le hash ou conservez les fichiers, et limitez la collecte aux métadonnées : ne copiez jamais de secrets ni de contenu de `/proc` dans le rapport. Classez les écarts par risque (accès direct à la mémoire de l'hôte, secret exposé, absence d'isolation) et proposez une remédiation réversible : supprimer le privilège, restreindre le volume, activer seccomp, déplacer la charge sur un nœud dédié. Un audit qui se contente de cocher « non-root : oui » sans tester les montages et les capacités manque l'essentiel.

## 8.4 TP 6 — Audit mémoire et dimensionnement multi-tenant

**Objectif** : produire un rapport d'audit reproductible d'un serveur ou d'un cluster de test, et un dimensionnement argumenté pour 2-3 services.

**Étape 1 — Inventaire**. Relevez : version du noyau et de Kubernetes/Docker/containerd, cgroup v2, swappiness, overcommit, THP (mode, defrag), KSM, zram/zswap, HugePages (total/libre/par nœud), `vm.dirty_*`, `vm.min_free_kbytes`, `vm.vfs_cache_pressure`, limites de nœud (`kube-reserved`, `system-reserved`, `evictionHard`), QoS des pods, DaemonSets, volumes mémoire, `/dev/shm`.

**Étape 2 — Mesure**. Sur une fenêtre représentative (par exemple 24 h ou un test de charge) :

- par service : working set (p50/p95/p99), pic, `memory.stat` (anon/file/shmem/slab), `memory.events`, `memory.pressure`, limites, OOM/redémarrages ;
- par nœud : `MemAvailable`, PSI, `Slab`, `SUnreclaim`, `PageTables`, `Dirty/Writeback`, swap, compaction, évictions ;
- applicatif : latence, erreurs, débit, GC, logs d'OOM.

**Étape 3 — Analyse**. Identifiez les services à risque (working set proche de la limite, croissance monotone, OOM, pression), les gaspillages (limites surdimensionnées sans usage, caches inutiles), les risques de sécurité (secrets, KSM, `/dev/shm` partagé, privilèges), les nœuds surchargés ou sous-utilisés.

**Étape 4 — Dimensionnement**. Pour chaque service, proposer `requests`, `limits` (et `high`/`low`/`min` si pertinent), `swap.max`, `/dev/shm` et volumes, avec justification chiffrée et marge. Pour un service type : working set 400 Mo en régime, pic 700 Mo en rafale, page cache utile 200 Mo, sidecar 80 Mo, traitement batch en streaming. Justifiez la limite du conteneur principal, la limite du pod, les requests, la marge de nœud.

**Étape 5 — Test et rapport**. Testez au moins un scénario de saturation (sur un environnement de test) : montée en charge jusqu'à l'OOM ou la pression, vérification des alertes, du comportement de redémarrage et des runbooks. Rédigez un rapport de 3 à 5 pages : résumé, inventaire, mesures, analyse, dimensionnement, risques, plan d'action priorisé, limites de l'audit.

**Critères de réussite** : le rapport permet à un tiers de reproduire les mesures et de comprendre chaque chiffre ; aucune limite n'est proposée sans justification ni marge ; les risques de sécurité et les pièges (cache, shmem, noyau, sidecars) sont traités.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Alertes « mémoire > 80 % » trop bruyantes | Page cache inclus, pas de distinction working set | Alerter sur working set, PSI, `events`, dérive |
| OOM malgré une limite augmentée | Fuite, pic au-delà, pod/nœud, sidecar | Analyser la courbe et le niveau, corriger la cause |
| Dimensionnement instable d'un jour à l'autre | Charge non représentative, cache froid/chaud | Mesurer sur plusieurs cycles, scénarios de rafale |
| Impossible de reproduire un OOM | Événement rare, dépendance à la charge, hétérogénéité des nœuds | Rejouer la charge, instrumenter, vérifier les nœuds concernés |
| Volume `emptyDir` plein | `sizeLimit` atteinte, disque du nœud | Augmenter ou déplacer vers un volume persistant, surveiller `ephemeral-storage` |
| Secrets présents dans les logs/core | Mauvaise configuration | Désactiver les core dumps, filtrer les logs, rotation, audit |

### Script d'audit prêt à copier

Ce script collecte l'inventaire et les compteurs de la machine dans un fichier texte horodaté. Il ne modifie rien et peut être relancé avant/après un test de charge.

```bash
cat > /tmp/audit-memoire.sh <<'EOF'
#!/usr/bin/env bash
set -u
out="${1:-/tmp/audit-memoire-$(date +%F-%H%M%S).txt}"
{
  echo "== Date =="
  date -Is
  echo "== Noyau =="
  uname -a
  echo "== Cgroup =="
  stat -fc %T /sys/fs/cgroup
  cat /proc/self/cgroup
  echo "== Meminfo =="
  grep -E 'MemTotal|MemFree|MemAvailable|Buffers|Cached|Swap|Dirty|Writeback|Slab|SUnreclaim|PageTables|Huge' /proc/meminfo
  echo "== Swap et overcommit =="
  swapon --show || true
  sysctl vm.swappiness vm.overcommit_memory vm.min_free_kbytes vm.dirty_ratio vm.dirty_background_ratio 2>/dev/null || true
  echo "== THP et KSM =="
  cat /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null || true
  cat /sys/kernel/mm/transparent_hugepage/defrag 2>/dev/null || true
  test -r /sys/kernel/mm/ksm/run && cat /sys/kernel/mm/ksm/run || true
  echo "== Pression memoire =="
  cat /proc/pressure/memory 2>/dev/null || true
  echo "== Top RSS =="
  ps -eo pid,user,rss,vsz,comm --sort=-rss | head -15
  echo "== Cgroups systemd =="
  for d in /sys/fs/cgroup/system.slice/*.service /sys/fs/cgroup/system.slice/*.scope; do
    test -d "$d" || continue
    echo "-- $d"
    for f in memory.current memory.max memory.peak memory.events memory.pressure; do
      test -r "$d/$f" && { echo "[$f]"; cat "$d/$f"; }
    done
  done
} >"$out"
echo "Rapport écrit dans $out"
EOF
chmod +x /tmp/audit-memoire.sh
/tmp/audit-memoire.sh
```

Pour lire les compteurs d'un conteneur ou d'un service précis :

```bash
CG=$(systemctl show -p ControlGroup --value <unite>.service | sed 's#^/##')
for f in memory.current memory.max memory.peak memory.high memory.swap.max memory.events memory.pressure; do
  test -r "/sys/fs/cgroup/$CG/$f" && { echo "== $f =="; cat "/sys/fs/cgroup/$CG/$f"; }
done
grep -E 'anon |file |shmem |slab |inactive_file |active_file |workingset' "/sys/fs/cgroup/$CG/memory.stat"
```

### Calculateur de budget prêt à copier

Adaptez les six valeurs d'entrée : le script applique une marge, calcule les requests et limites du conteneur principal, ajoute le sidecar et vérifie la cohérence avec la capacité du nœud.

```python
#!/usr/bin/env python3
working_set_mb = 400
burst_mb = 700
cache_utile_mb = 200
sidecar_mb = 80
marge = 0.20
capacite_noeud_mb = 8192

pic = max(working_set_mb, burst_mb) + cache_utile_mb
limite_app = round(pic * (1 + marge))
request_app = round((working_set_mb + cache_utile_mb) * 1.10)
limite_app = max(limite_app, request_app + 1)
limite_pod = limite_app + sidecar_mb
requests_pod = request_app + sidecar_mb

print(f"pic observé + cache       : {pic} Mo")
print(f"request conteneur         : {request_app} Mo")
print(f"limit conteneur           : {limite_app} Mo")
print(f"request pod (avec sidecar): {requests_pod} Mo")
print(f"limit pod (avec sidecar)  : {limite_pod} Mo")
print(f"part du nœud (requests)   : {requests_pod / capacite_noeud_mb:.1%}")
print(f"part du nœud (limits)     : {limite_pod / capacite_noeud_mb:.1%}")
assert limite_app >= pic
assert requests_pod <= limite_pod <= capacite_noeud_mb
```

### Rapport minimal prêt à copier

```bash
cat > /tmp/rapport-memoire.md <<'EOF'
# Audit mémoire — <date>

## Inventaire
- Noyau / cgroup :
- CPU / RAM / nœuds :
- Swap, THP, KSM, overcommit :
- Nœud Kubernetes / runtime :

## Mesures
| Service | Working set p50/p95/p99 | Pic | Limit | Events | PSI |
|---|---:|---:|---:|---|---|

## Analyse
- Services à risque :
- Gaspillages :
- Risques sécurité :

## Dimensionnement
| Service | Requests | Limits | /dev/shm | Justification |
|---|---:|---:|---:|---|

## Test de saturation
- Scénario :
- Résultat observé :
- Alertes et récupération :

## Plan d'action
1. ...
EOF
```

## 8.5 Vérifiez votre compréhension

1. Pourquoi une limite `memory.max` égale au pic mesuré est-elle risquée ?
2. Pourquoi le working set est-il un meilleur indicateur que `memory.current` pour un SLO ?
3. Pourquoi les requests ne doivent-elles pas être sous-estimées pour « caser plus de pods » ?
4. Pourquoi un audit mémoire doit-il inclure la sécurité ?
5. Quels tests de pression faut-il prévoir avant de mettre un service en production ?

**Éléments de réponse**

1. Parce que les pics futurs varient (rafales, cache, fuites, traitements batch) :
    - Sans marge, le premier dépassement déclenche reclaim/OOM, et la limite ne laisse aucun espace pour la variabilité.

2. Parce que `memory.current` inclut le page cache récupérable, qui peut être élevé sans impact sur la performance :
    - Le working set mesure la mémoire réellement engagée pour le fonctionnement du service.

3. Parce que les requests servent à la planification et à la protection :
    - Les sous-estimer conduit à surcharger les nœuds, à déclencher de la pression, des évictions et des OOM, même si les limites semblent tenir sur le papier.

4. Parce que la mémoire contient des secrets, des données d'autres locataires et des mécanismes partagés (KSM, shmem, cgroups, swap, core dumps)
    - Un audit qui ignore la sécurité peut recommander des réglages qui exposent des données ou augmentent la surface d'attaque.

5. Une montée progressive jusqu'à la saturation/OOM dans un cgroup, des rafales, un traitement de gros fichier en streaming, une saturation de `/dev/shm`/volumes mémoire, une pression multi-tenant sur le nœud, et la vérification des alertes, du redémarrage et de la récupération.


> **À retenir**
> - **Dimensionner avec le working set et les pics, pas avec une moyenne** ; garder des marges et tester la rafale.
> - **Alerter sur PSI, `events`, working set et tendance**, pas sur le seul pourcentage d'occupation.
> - **L'audit mémoire inclut la sécurité** : secrets, cgroups, KSM, swap, core dumps, privilèges, /dev/shm.
> - **Un rapport reproductible** vaut plus qu'une capture d'écran : commandes, périodes, définitions, limites.

# À retenir — Mémoire Linux & cgroups

Cette fiche condense les notions à garder en tête avant un entretien ou un incident mémoire. Elle sert de carte de diagnostic rapide, pas de substitut aux TP : les commandes prennent sens après avoir observé les compteurs sur une machine de test.

## Les notions expliquées simplement

1. **Page mémoire et types de pages.** Le noyau découpe la mémoire en pages (4 Kio en général) rangées en quatre familles : anonymes (tas et pile d'un programme), fichiers (cache disque), partagées ou tmpfs (shmem) et noyau (slab). Chaque famille a sa propre façon d'être comptée et récupérée. Exemple : un serveur qui lit beaucoup de fichiers a des pages « fichier » inoffensives, alors qu'une fuite applicative gonfle l'anonyme. Pourquoi ça compte en production : sans savoir de quel type de page on parle, « la RAM est pleine » ne permet pas de décider s'il faut redémarrer, régler un cgroup ou corriger le code.

2. **RSS, PSS et USS.** RSS (Resident Set Size) compte toutes les pages résidentes d'un processus, y compris celles partagées ; PSS (Proportional Set Size) répartit les pages partagées entre leurs mappeurs ; USS (Unique Set Size) ne garde que le privé. Analogie : additionner les RSS revient à compter plusieurs fois la même page quand plusieurs processus utilisent la même bibliothèque. Pourquoi ça compte en production : la somme des PSS donne la vraie consommation d'un ensemble de services et évite de croire à une fuite ou de surdimensionner un pod.

3. **`free`, `MemFree` et `MemAvailable`.** `free` affiche peu de mémoire libre parce que le noyau garde en cache les fichiers lus, et `MemFree` ignore ce cache récupérable. `MemAvailable` estime ce qui reste réellement utilisable sans recourir au swap. Exemple : un serveur sain peut afficher 90 % de RAM occupée tout en ayant beaucoup de mémoire disponible. Pourquoi ça compte en production : alerter sur `MemFree` crée de fausses pages d'incident, alors que `MemAvailable` et la PSI déclenchent les bonnes interventions.

4. **Reclaim, page propre et page sale.** Le noyau ne libère pas la mémoire au hasard : il « récupère » (reclaim) d'abord les pages de fichier propres, presque gratuitement, via l'algorithme LRU (Least Recently Used, pages les moins récemment utilisées). Une page sale doit d'abord être écrite sur disque (writeback) avant de pouvoir partir, tandis que `mlock` et hugetlb épinglent définitivement certaines pages. Pourquoi ça compte en production : un cgroup proche de sa limite avec beaucoup de fichier propre n'est pas en danger, mais un writeback saturé peut faire exploser la latence.

5. **Les limites de cgroup v2 : `memory.max`, `high`, `low` et `min`.** Un cgroup est un groupe de processus dont le noyau encadre l'usage mémoire. `memory.max` est le plafond dur qui déclenche reclaim puis OOM (Out Of Memory, mémoire épuisée), `memory.high` ralentit sans tuer, et `low`/`min` protègent seulement du reclaim des ancêtres. Poser une limite n'est pas réserver de la mémoire. Pourquoi ça compte en production : confondre ces seuils mène soit à des OOM en rafale, soit à un throttling qui dégrade la latence des services.

6. **Hiérarchie cgroup et `memory.events`.** Les cgroups forment un arbre : un enfant peut être tué par un ancêtre saturé ou par la pression du nœud sans jamais atteindre sa propre limite. Les compteurs `memory.events` agrègent les descendants, et shmem/tmpfs est imputé au cgroup qui l'a créé. Exemple : un pod meurt alors que sa feuille est sous son plafond parce que le parent est plein. Pourquoi ça compte en production : chercher la cause uniquement dans le pod fait perdre du temps en incident, alors que la politique réelle se lit en remontant l'arbre.

7. **PSI (Pressure Stall Information).** La PSI mesure le temps où des tâches attendent la mémoire, pas le taux d'occupation : `some` signifie qu'au moins une tâche a été retardée, `full` que toutes les tâches non inactives ont été bloquées, avec des moyennes 10/60/300 s. Un système chargé à 90 % avec un `full` nul peut très bien fonctionner. Pourquoi ça compte en production : c'est le signal le plus proche de la latence réellement subie par les applications, contrairement à `memory.current` qui ne dit rien de la souffrance.

8. **Swap, zswap et zram.** Le swap déplace des pages anonymes vers le disque pour éviter l'OOM, au prix de défauts majeurs très lents ; zswap et zram les compressent en RAM en consommant du CPU. `vm.swappiness` pondère le choix entre anonyme et fichier sans interdire le swap, et `memory.swap.max=0` rapproche souvent l'OOM. Pourquoi ça compte en production : un swap mal dimensionné transforme un pic mémoire en latence non bornée, et dans un hedge fund un ordre retardé peut coûter plus cher que l'OOM lui-même.

9. **OOM killer, `OOMKilled` et éviction Kubernetes.** Quand le reclaim échoue, le noyau tue un processus : c'est l'OOM killer ; dans Kubernetes, un dépassement de limite donne le statut `OOMKilled` (code 137), et le kubelet peut aussi évincer un pod quand `memory.available` du nœud baisse. Les requests servent au placement et à la QoS (Quality of Service), les limits deviennent `memory.max`. Pourquoi ça compte en production : distinguer un OOM de cgroup d'une éviction de nœud, et lire le pic réel plutôt que `kubectl top`, évite d'augmenter une limite sans corriger la cause.

10. **Huge pages, THP et fragmentation.** Les pages de 4 Kio multiplient les entrées TLB (Translation Lookaside Buffer, cache des traductions d'adresses) ; les THP (Transparent Huge Pages) et la compaction réduisent ces défauts mais créent des pauses, tandis que hugetlbfs impose un pool réservé. `mlock` épingle des pages sans les protéger de l'OOM. Pourquoi ça compte en production : activer les grandes pages partout sans mesurer compaction et mémoire perdue peut dégrader le p99 d'un service sans régler son vrai goulot.

## L'essentiel en 10 idées

1. **Une page a un type, un propriétaire et une politique de reclaim.** Elle est anonyme privée, fichier, shmem ou noyau, et ces catégories ne se comptent ni ne se récupèrent pareil. Sans préciser ce type, « la RAM est pleine » ne dit rien. Le piège est de chercher une fuite dans un cgroup rempli de page cache propre.

2. **`free` et `MemFree` mentent par omission ; `MemAvailable` et la composition disent la vérité.** Le noyau garde les fichiers lus en cache, donc un serveur sain affiche peu de mémoire libre. Lisez `MemAvailable`, puis distinguez anonyme et fichier récupérable. Le piège est d'alerter sur `free` bas alors que le cache peut être évincé sans swapper.

3. **RSS n'est pas la consommation réelle, PSS et USS corrigent le partage.** RSS inclut les pages partagées, ce qui surestime la somme des processus ; PSS répartit ces pages entre mappeurs et USS ne garde que le privé. La somme des PSS approche la mémoire physique utilisée. Le piège est d'additionner des RSS ou de conclure à une fuite sur un chiffre de `pmap`.

4. **Le page cache est récupérable, sauf s'il est sale.** Une page de fichier propre s'évince presque gratuitement, mais une page sale attend le writeback, et `mlock`/hugetlb sont unevictables. Un cgroup proche de `memory.max` avec beaucoup de `file` propre n'est pas en danger immédiat. Le piège est de conclure à un OOM sur `memory.current` seul.

5. **`memory.max`, `high`, `low` et `min` n'ont pas le même rôle.** `max` est la limite dure qui déclenche reclaim puis OOM, `high` un seuil de throttling sans OOM direct, `low`/`min` protègent du reclaim des ancêtres sans protéger contre sa propre limite. Poser une limite n'est pas réserver de la mémoire. Le piège est de croire qu'un `max` élevé empêche un OOM dû au parent ou au nœud.

6. **La hiérarchie cgroup compte autant que la limite locale.** Un processus peut être tué par un ancêtre ou par la pression du nœud sans atteindre son plafond ; `memory.events` agrège les descendants, et shmem/tmpfs sont comptés dans le cgroup créateur. Lisez aussi `cgroup.controllers`, `subtree_control` et le parent. Le piège est de régler la feuille en ignorant que le parent est saturé ou que « no internal processes » s'applique.

7. **La PSI mesure la souffrance, pas l'occupation.** `/proc/pressure/memory` et `memory.pressure` donnent le temps où les tâches sont retardées (`some`) ou bloquées (`full`), en moyennes 10/60/300 s et en cumul. Un système chargé à 90 % sans `full` peut bien fonctionner. Le piège est de lire `total` comme un pourcentage instantané ou de confondre pression du cgroup et du nœud.

8. **Swap, zswap et zram changent la latence, pas la quantité de travail.** Le swap évite l'OOM au prix de défauts majeurs ; zswap et zram compressent en RAM mais consomment du CPU. `vm.swappiness` pondère anonyme contre fichier sans forcer le swap, et `memory.swap.max=0` rapproche souvent l'OOM. Le piège est de croire qu'un `swappiness=0` interdit tout swap sous pression aiguë.

9. **Fragmentation et grandes pages sont des problèmes de queue.** THP et compaction réduisent les défauts de page et la pression TLB mais créent des pauses ; hugetlbfs est plus déterministe, mais exige un pool réservé. `mlock` empêche l'expulsion sans protéger de l'OOM. Le piège est d'activer les huge pages partout sans mesurer compaction et mémoire perdue.

10. **Kubernetes traduit requests/limits en cgroups et en éviction.** Requests influencent placement et QoS, limits devient `memory.max`, et un dépassement donne `OOMKilled` (code 137). Le kubelet peut aussi évincer un pod quand `memory.available` du nœud baisse, et `emptyDir` mémoire compte dans le pod. Le piège est de régler les limits sans regarder working set, sidecars et événements d'éviction.

## Le modèle mental en une page

```text
Allocation / accès
       │
       ▼
[Espace virtuel : VMA, mmap, brk]  ── pas encore de RAM physique
       │ page fault (mineur/majeur, COW)
       ▼
[Page physique] ──► anon │ file (page cache) │ shmem/tmpfs │ slab/noyau
       │                    │            │
       │                    │            └─ sale ? writeback avant reclaim
       │                    └─ propre : reclaim rapide
       ▼
[Comptabilité] RSS/PSS/USS, /proc/meminfo, memory.current/stat
       │
       ▼
[Politique] reclaim (LRU) ──► memory.high (throttle) ──► memory.max / nœud
       │
       └─ échec ──► OOM killer (cgroup, nœud)  + PSI some/full en signal
```

Une allocation virtuelle ne consomme rien tant qu'elle n'est pas touchée, et une page ne devient un problème que quand le reclaim ne peut plus la récupérer dans le périmètre concerné. Le diagnostic suit donc toujours le même ordre : périmètre, type de page, comptabilité, pression, puis cause applicative.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Vue globale du nœud | `free -h; grep -E 'MemAvailable\|Cached\|Shmem\|Slab' /proc/meminfo` | `MemAvailable`, anon/file/shmem/slab | Lire `free` seul |
| Processus suspect | `cat /proc/<pid>/smaps_rollup` | RSS, PSS, USS, Swap, Locked | Prendre RSS pour l'exclusif |
| Fuite lente | Relever `Pss`/`Anonymous` sur 10-30 min | Tendance de l'anonyme | Confondre cache et fuite heap |
| Cgroup limite | `cat memory.current memory.max memory.events memory.stat` | `anon`, `file`, `inactive_file`, `oom_kill` | Ignorer `memory.events` |
| Pression réelle | `cat /proc/pressure/memory` et `memory.pressure` | `some`/`full`, deltas de `total` | Lire `total` comme un pourcentage |
| Pages sales ou swap | `grep -E 'Dirty\|Writeback' /proc/meminfo`; `swap.current`, `pgmajfault` | `file_dirty`, `file_writeback`, défauts majeurs | `swap.max=0` comme « protection » |
| Huge pages et fragmentation | `AnonHugePages`, `transparent_hugepage/*`, `/proc/buddyinfo` | Mode THP, compaction, ordres libres | Activer THP sans mesurer les pics |
| Conteneur tué | `kubectl describe pod`, `lastState.terminated`, `kubectl top` | `OOMKilled`, code 137, working set | Regarder seulement la limite déclarée |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Alerter sur `MemFree` bas | Fausses alertes sur serveurs sains | Alerter sur `MemAvailable`, PSI et composition |
| Additionner les RSS | Surestimer la mémoire de 20 à 50 % | Utiliser PSS pour les ensembles partagés |
| Poser `memory.max` sans marge | OOM en rafale ou throttling | Mesurer pic et working set, garder une marge |
| `drop_caches` en production | Latence et perte de cache chaud | Utiliser `posix_fadvise`/`madvise` ciblés |
| `swappiness=0` comme interdit | OOM inattendu sous pression | Comprendre la pondération, dimensionner le swap |
| Ignorer parent et nœud | Chercher dans la mauvaise cgroup | Remonter la hiérarchie et lire `/proc/pressure` |

## Ce qu'il faut savoir expliquer à l'oral

**Pourquoi `free` affiche-t-il presque toute la RAM utilisée ?** Le noyau garde en cache les fichiers lus pour accélérer les accès ; cette mémoire est récupérable. Il faut lire `MemAvailable` et la part de `Cached`/`Buffers`, pas `MemFree`.

**Quelle différence entre RSS, PSS et USS ?** RSS compte toutes les pages résidentes, partagées incluses ; PSS répartit les pages partagées entre mappeurs et USS ne garde que le privé. La somme des PSS est la bonne mesure d'un ensemble de processus.

**Que déclenche exactement `memory.max` ?** Le noyau tente d'abord du reclaim dans le cgroup ; s'il ne libère pas assez, il déclenche l'OOM cgroup et tue selon `oom.group`. `memory.high` ne tue pas, il ralentit et incite au reclaim.

**Pourquoi un cgroup peut-il être tué sans atteindre sa propre limite ?** Parce qu'un ancêtre saturé, un volume tmpfs ou la pression du nœud peuvent déclencher reclaim ou OOM avant la feuille. Il faut remonter la hiérarchie et lire la PSI du nœud.

**Comment lire la PSI correctement ?** `some` indique qu'au moins une tâche a attendu, `full` que toutes les tâches non inactives ont été bloquées ; `avg10/60/300` donnent la tendance et `total` se lit en delta. Une PSI `full` non nulle signale un vrai blocage.

**Quel est le piège des huge pages en conteneur ?** THP peut déclencher compaction et défauts coûteux, et hugetlb exige un pool réservé qui ne se crée pas à la demande. La comptabilité dépend aussi du nœud et du parent, pas seulement du pod.

**Comment diagnostiquer un `OOMKilled` Kubernetes ?** Vérifier `lastState.terminated` (code 137), `memory.events`, le working set, les sidecars et les événements kubelet. Distinguer OOM cgroup et éviction de nœud avant d'augmenter la limite.

## Mini-scénario

1. **Alerte** : le pod `api` redémarre avec `OOMKilled` (code 137) alors que `kubectl top` affiche 420 Mi pour une limite de 512 Mi. On identifie le cgroup et l'instant du pic avant de toucher à la limite.
2. **Périmètre** : `kubectl describe pod` et `crictl inspect` montrent que `memory.events` incrémente `oom_kill` et `max`. Le pic est local au pod, ce n'est pas une éviction du nœud.
3. **Composition** : `memory.stat` montre `anon` à 470 Mi, `file` faible et du `shmem` ; le cache n'est pas le coupable. `memory.peak` confirme un pic au-dessus de 512 Mi.
4. **Cause** : l'application charge un gros fichier dans un buffer pendant un batch nocturne. `kubectl top` sous-échantillonne le pic ; le working set et `memory.peak` donnent la vraie tendance.
5. **Correction** : streamer le fichier au lieu de tout charger, puis placer `memory.high` sous `memory.max` pour ralentir avant l'OOM. Ajouter une alerte sur `oom_kill` et sur le working set à 80 %.
6. **Validation** : rejouer le batch en staging avec la même limite et vérifier que `memory.peak` reste sous le seuil et que `memory.pressure` ne montre pas de `full` prolongé.

## Si vous ne retenez que cinq choses

Une page a toujours un type et un propriétaire : sans cette précision, tout chiffre de RAM est ambigu.

Le page cache est récupérable, mais une page sale ou anonyme sans swap transforme la pression en OOM.

Lisez périmètre, composition et pression avant toute limite : `memory.stat`, `memory.events` et PSI valent mieux que `memory.current` seul.

`memory.max` plafonne sans garantir, `memory.high` ralentit sans tuer, et le parent ou le nœud peut tuer avant la limite locale.

Un `OOMKilled` se diagnostique avec les événements, le pic et le working set, puis se corrige dans le code ou le dimensionnement.

# Examen final — Mémoire Linux & cgroups en pratique

**Durée conseillée** : 1 h 30 · Parties 1 sans documents, parties 2 et 3 avec documents et accès à une machine de test si possible. Corrigés en **annexe E**. **Barème indicatif** : partie 1 : 30 pts ; partie 2 : 30 pts ; partie 3 : 40 pts. Seuil suggéré : 70/100.

## Partie 1 — Questions de compréhension (30 points)

Répondez en 3 à 6 lignes, en justifiant.

1. **(3 pts)** Pourquoi la somme des RSS de tous les processus d'un serveur peut-elle dépasser la mémoire physique ? Quels indicateurs donnent une vue plus juste ?
2. **(3 pts)** Distinguez anon privé, anon partagé (shmem), page cache fichier et slab noyau : pour chacun, dites où il est compté et s'il est récupérable.
3. **(3 pts)** Pourquoi `free` peut-il afficher une mémoire « utilisée » élevée alors que `MemAvailable` est confortable ? Quel comportement de l'application peut rendre cette apparence trompeuse ?
4. **(3 pts)** Expliquez le rôle de `memory.high` et de `memory.max`. Pourquoi `high` peut-il dégrader la latence sans provoquer d'OOM ?
5. **(3 pts)** Pourquoi un cgroup avec `memory.max` peut-il tuer un processus alors qu'il reste du page cache ? Quelles pages sont récupérables et lesquelles ne le sont pas ?
6. **(3 pts)** Expliquez la règle « no internal processes » et pourquoi elle existe.
7. **(3 pts)** Pourquoi un fichier `/dev/shm` peut-il finir sur le disque de swap, et qu'est-ce que cela implique pour un secret ?
8. **(3 pts)** Pourquoi `memory.current` d'un conteneur peut-il augmenter après une simple lecture de fichiers, sans allocation anonyme ?
9. **(3 pts)** Pourquoi les requests Kubernetes ne protègent-elles pas toujours de l'éviction ou de l'OOM ?
10. **(3 pts)** Pourquoi la fragmentation physique peut-elle empêcher l'allocation d'une huge page alors que `MemAvailable` est élevé ?

## Partie 2 — Analyse et calcul (30 points)

### Exercice 2.1 — Lecture de compteurs (12 points)

Un conteneur a `memory.max=512M`, `memory.swap.max=0`. `memory.current=510M`. `memory.stat` (extrait, en octets) : `anon=260M`, `file=220M`, `file_dirty=40M`, `file_writeback=20M`, `shmem=30M`, `slab=12M`, `kernel_stack=2M`, `pagetables=4M`, `unevictable=8M`. `memory.events` : `high=0`, `max=120`, `oom=0`, `oom_kill=0`. Le service traite des fichiers volumineux et alloue des buffers en mémoire.

1. **(4 pts)** Commentez la valeur de `memory.current` et la composition de la mémoire. Le conteneur est-il en danger immédiat ? Que signifie `max=120` ?
2. **(4 pts)** Quelles pages le noyau peut-il récupérer en priorité ? Quelles pages la récupération peut-elle bloquer ou ne pas libérer ? Que se passe-t-il si le service lit en continu des fichiers tout en allouant de l'anonyme ?
3. **(4 pts)** Proposez deux actions pour réduire le risque d'OOM sans changer la limite, et une action de dimensionnement si la charge doit augmenter.

### Exercice 2.2 — Hiérarchie de cgroups (10 points)

Un nœud Kubernetes a un pod `P` avec deux conteneurs `A` (limite 300M) et `B` (limite 200M), un cgroup de pod `P` avec une limite calculée de 500M, et des parents (Burstable/QoS) avec des limites. `A` utilise 280M d'anonyme non swappable ; `B` utilise 60M. Soudain, `A` et `B` sont tués, avec `oom_kill` dans `memory.events` du pod.

1. **(4 pts)** Quelles hypothèses de niveau expliquent la mort des deux conteneurs ? Comment vérifier ?
2. **(3 pts)** Si `memory.oom.group=1` est activé sur le pod, quel est le comportement attendu ? Et sans cette option ?
3. **(3 pts)** Comment le dimensionnement des requests/limits et `memory.min/low` pourrait-il éviter que `B` soit tué à cause de `A` ?

### Exercice 2.3 — PSI et alertes (8 points)

Deux services sur un même nœud : `S1` a un working set de 2 Go, une limite de 2,2 Go, un page cache de 3 Go ; `S2` a un working set de 1 Go, une limite de 1,1 Go, un page cache de 0,5 Go. Le nœud affiche `MemAvailable` à 5 %, `memory.pressure` global `some=40`, `full=10`. `S1` et `S2` ont `memory.pressure` `full=0` (cgroup).

1. **(4 pts)** Interprétez ces chiffres : où est la pression ? Pourquoi les cgroups peuvent-ils afficher `full=0` ?
2. **(4 pts)** Quelles alertes et quelles actions recommandez-vous ? Pourquoi une alerte `usage > 80 %` serait-elle insuffisante ici ?

## Partie 3 — Études de cas (40 points)

### Cas 1 — Le conteneur tué chaque nuit (20 points)

Un service de traitement par lots lit chaque nuit des fichiers CSV de 5 Go, construit un index en mémoire (working set 600 Mo en fin de traitement, jusqu'à 1,8 Go les jours de forte volumétrie) et écrit des résultats. Il tourne dans un pod avec une limite conteneur de 1,5 Go, aucune request, un sidecar de logs de 50 Mo, et un volume `emptyDir` mémoire de 256 Mo. Le pod est en QoS Burstable. Chaque nuit, autour de 3 h, le conteneur est `OOMKilled` avec le code 137 ; le sidecar survit parfois. Le nœud héberge d'autres pods et affiche de la pression mémoire.

**Questions** :

1. **(5 pts)** Identifiez au moins quatre causes plausibles et distinguez ce qui relève de la limite, du pod, du nœud et du code.
2. **(6 pts)** Proposez un plan de diagnostic avec les métriques, commandes et événements à collecter, sans perturber la production.
3. **(5 pts)** Proposez des correctifs à court terme (sans refonte) et une refonte ciblée pour le traitement (index, streaming, batch).
4. **(4 pts)** Comment vérifier après correction que le problème est réglé, et quels tests de non-régression mettre en place ?

### Cas 2 — « La mémoire n'est pas utilisée mais le service s'arrête » (20 points)

Un service Python en conteneur a une limite de 1 Go et un working set RSS de 700 Mo. Le page cache du conteneur est à 250 Mo (fichiers de configuration et de données lus régulièrement). Le service est lent à répondre, parfois tué, alors que `kubectl top pod` affiche environ 700-800 Mo. Le nœud a un `MemoryPressure` intermittent, plusieurs pods et un DaemonSet de logs. `memory.events` du conteneur montre `high=...`, `max=...`, `oom_kill=2`. Le service utilise un cache applicatif en mémoire non borné et un `multiprocessing` avec plusieurs workers.

**Questions** :

1. **(5 pts)** Expliquez pourquoi le service peut être tué alors que la mémoire « ne semble pas pleine ». Identifiez les niveaux possibles.
2. **(5 pts)** Quel est l'effet du page cache et du cache applicatif non borné ? Comment les distinguer dans les compteurs ?
3. **(5 pts)** Proposez une stratégie de dimensionnement et de limitation (requests, limits, cache, workers, `memory.high`, alertes).
4. **(5 pts)** Quelles vérifications de sécurité mémoire feriez-vous dans ce conteneur (secrets, core dumps, KSM, tmpfs, privilèges) ?

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Diagnostic | Confond les niveaux, pas de compteurs | Distingue conteneur/pod/nœud, lit `memory.stat` | Relie compteurs, courbes, PSI et comportement applicatif |
| Mesure | Aucune commande ou métrique | Commandes pertinentes | Protocole, définition des métriques, vérification des biais |
| Dimensionnement | Valeur arbitraire | Valeurs justifiées avec marge | Scénarios de rafale, tests, rollback, alertes |
| Sécurité | Ignorée | Mentionnée | Risques concrets (secret, shmem, KSM, privilèges) et parades |
| Communication | Confus | Structuré | Priorisé, actionnable, reproductible |

> **Consigne** : toute réponse qui propose de supprimer le swap ou les limites sans mesure, ou qui considère que « supprimer le cache » règle la pression, ne peut pas obtenir la note maximale.

# Annexe A — Glossaire

| Terme | Définition |
|---|---|
| **Anon** | Mémoire anonyme (sans fichier de support) : tas, pile, BSS, `mmap` anonyme. Privée ou partagée. |
| **AnonHugePages** | Pages anonymes transparentes géantes (THP) résidentes. |
| **Buffers** | Cache de métadonnées de blocs (relativement faible sur les systèmes modernes). |
| **Cached / Page cache** | Pages de fichiers en mémoire, accélérant les lectures ; récupérables sous pression (sauf si sales ou verrouillées). |
| **cgroup v2** | Hiérarchie unique de contrôle des ressources (CPU, mémoire, I/O, PIDs, etc.) sur `/sys/fs/cgroup`. |
| **`cgroup.controllers`** | Contrôleurs disponibles pour un cgroup (hérités du parent). |
| **`cgroup.subtree_control`** | Contrôleurs que ce cgroup active pour ses enfants. |
| **`cgroup.kill`** | Écriture de `1` pour tuer tous les processus du cgroup et de ses descendants. |
| **Compaction** | Déplacement de pages pour obtenir des blocs physiquement contigus (huge pages) ; coûteux. |
| **Cow (copy-on-write)** | Partage d'une page après `fork` jusqu'à la première écriture, qui déclenche une copie. |
| **Dirty / Writeback** | Pages modifiées en attente d'écriture / en cours d'écriture vers le stockage. |
| **Dentry / inode cache** | Caches de métadonnées de fichiers (slab récupérable). |
| **`drop_caches`** | Interface de test pour libérer les caches ; à éviter en production. |
| **`emptyDir` (Memory)** | Volume Kubernetes `tmpfs` compté dans la mémoire du pod. |
| **Eviction (kubelet)** | Expulsion de pods par le kubelet quand le nœud manque de mémoire ou de stockage. |
| **first-touch** | Allocation physique d'une page au premier accès ; détermine le placement NUMA. |
| **Fragmentation externe/interne** | Blocs libres trop petits pour une demande / espace perdu dans un bloc alloué. |
| **Fragmentation physique** | Absence de plages physiques contiguës d'un ordre donné malgré de la mémoire libre. |
| **Huge page / THP / hugetlbfs** | Page de 2 Mo ou 1 Go ; THP est transparent, hugetlbfs utilise un pool réservé explicite. |
| **`khugepaged`** | Thread noyau qui replie des pages en huge pages THP. |
| **KSM** | Fusion de pages identiques (déduplication) ; risque de canaux auxiliaires. |
| **LRU (active/inactive)** | Listes de gestion du reclaim pour l'anonyme et le fichier. |
| **`memory.current`** | Consommation actuelle du cgroup (anon, file, shmem, slab/sockets comptabilisés, etc.). |
| **`memory.max`** | Limite dure : reclaim puis OOM du cgroup en cas de dépassement irrécupérable. |
| **`memory.high`** | Seuil de throttling/reclaim agressif ; pas d'OOM direct. |
| **`memory.low` / `min`** | Protections best-effort / dure contre le reclaim des ancêtres. |
| **`memory.events`** | Compteurs d'événements (`low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill`). |
| **`memory.stat`** | Détail de la composition mémoire du cgroup. |
| **`memory.peak`** | Pic de consommation depuis la création du cgroup. |
| **`memory.reclaim`** | Demande de reclaim proactif (noyau 6.1+). |
| **`memory.oom.group`** | Si `1`, tout le cgroup est tué lors d'un OOM cgroup. |
| **`memory.pressure`** | Pression PSI du cgroup. |
| **`memfd_create`** | Fichier anonyme en mémoire (shmem) avec fd, scellable (`F_SEAL_*`). |
| **`memfd_secret`** | Mémoire retirée du direct map du noyau, non swappable, pour secrets ; support/limites variables. |
| **`mlock`** | Verrouillage de pages en RAM (empêche swap/expulsion) ; ne protège pas de l'OOM. |
| **`mmap`** | Mappage d'un fichier ou d'une zone anonyme dans l'espace virtuel. |
| **`madvise`** | Conseils au noyau sur une plage (`DONTNEED`, `FREE`, `PAGEOUT`, `HUGEPAGE`, ...). |
| **No internal processes** | Un cgroup qui distribue des contrôleurs à ses enfants ne peut pas contenir de processus. |
| **OOM killer** | Mécanisme noyau qui tue un processus (ou un groupe) quand la mémoire ne peut être récupérée. |
| **OOMKilled** | Statut Kubernetes/Docker d'un conteneur tué par l'OOM killer (souvent code 137). |
| **Overcommit** | Politique d'acceptation des réservations virtuelles au-delà de la mémoire physique (`vm.overcommit_memory`). |
| **Page fault** | Exception lors d'un accès à une page non mappée/non résidente ; mineur ou majeur. |
| **PSS / USS / RSS** | Proportional Set Size / Unique Set Size / Resident Set Size ; mesures de mémoire d'un processus. |
| **PSI** | Pressure Stall Information : temps perdu à cause de la pression mémoire/CPU/I/O ; `some` et `full`. |
| **Reclaim** | Récupération de pages sous pression (page cache propre, anonyme via swap, etc.). |
| **`memory.reclaim`** | Reclaim proactif demandé par l'utilisateur. |
| **Requests / Limits (K8s)** | Mémoire demandée pour la planification/protection / plafond dur du conteneur. |
| **QoS (K8s)** | Guaranteed, Burstable, BestEffort ; influence la protection et l'éviction. |
| **Shmem / tmpfs** | Mémoire anonyme partagée sans fichier disque, éligible au swap, comptée dans le cgroup créateur. |
| **Slab** | Cache d'objets noyau ; `SReclaimable`/`SUnreclaim`. |
| **Swap / zswap / zram** | Espace d'échange disque / cache compressé en RAM devant le swap / bloc compressé en RAM. |
| **Swappiness** | Tendance relative du noyau à swapper l'anonyme plutôt qu'à évincer le page cache. |
| **Working set (K8s)** | Mémoire de travail estimée (usage moins page cache inactif), utilisée pour les métriques et l'éviction. |

# Annexe B — Checklists et modèles

## B.1 Audit mémoire d'un hôte

- [ ] `uname -a`, version noyau, distribution, `stat -fc %T /sys/fs/cgroup` (cgroup2fs ?).
- [ ] `free -h`, `MemTotal`, `MemAvailable`, `SwapTotal`/`SwapFree`, `Committed_AS`/`CommitLimit`.
- [ ] `vm.overcommit_memory`, `swappiness`, `dirty_ratio`, `dirty_background_ratio`, `dirty_bytes`, `min_free_kbytes`, `vfs_cache_pressure`, `numa_balancing`.
- [ ] THP (`enabled`, `defrag`, `khugepaged`), HugePages (total/libre/par nœud), `AnonHugePages`, `ShmemHugePages`.
- [ ] KSM (`run`, `pages_shared`, `pages_sharing`), zswap/zram, swap actif et chiffré ?
- [ ] `Slab`, `SUnreclaim`, `PageTables`, `KernelStack`, `VmallocUsed`, `kmalloc`/caches suspects (`slabtop`).
- [ ] Topologie NUMA, `numastat -m`, équilibre mémoire entre nœuds.
- [ ] Pression : `/proc/pressure/memory`, `some`/`full` ; `dmesg` pour OOM/erreurs ; `vmstat` (`allocstall`, `compact_*`, `pgscan/pgsteal`).
- [ ] Services : `systemd-cgtop`, cgroups des services, `MemoryMax`/`MemoryHigh`/`SwapMax`, slices, DaemonSets.

## B.2 Audit d'un workload conteneurisé

- [ ] Requests/limits de tous les conteneurs, QoS, limites du pod, priorités, `oom.group`.
- [ ] Working set (p50/p95/p99/pic), `memory.current`, `memory.stat` (`anon`, `file`, `shmem`, `slab`, `unevictable`), `memory.events`, `memory.pressure`.
- [ ] Croissance sur plusieurs jours (fuite ?), corrélation avec la charge et les déploiements.
- [ ] `/dev/shm` (taille, usage, volume), `emptyDir` Memory, volumes `secret`, sidecars, init containers.
- [ ] Page cache sale, I/O, latence ; `OOMKilled`/redémarrages ; logs.
- [ ] Sécurité : root/non-root, privilèges, `hostPath`/`hostPID`/`hostIPC`, secrets en clair, capabilities, seccomp/AppArmor/SELinux, core dumps, KSM, tmpfs.
- [ ] Huge pages demandées, `hugepages-2Mi` limités, planification sur nœuds compatibles.

## B.3 Checklist de dimensionnement

- [ ] Mesurer le working set sur un cycle complet, sous charge nominale et en rafale.
- [ ] Identifier la composition (anon, shmem, cache utile, noyau) et les pics (batch, import, sauvegarde).
- [ ] Choisir requests (planification/protection) et limits (plafond + marge), `memory.high` (lissage) éventuel, `swap.max`.
- [ ] Vérifier la somme des limites et des requests par rapport au nœud et aux DaemonSets ; réserver la mémoire système.
- [ ] Tester : rafale, saturation, fuite simulée, saturation `/dev/shm`, pression multi-tenant, éviction/OOM.
- [ ] Définir les alertes : working set/limite, PSI, `events`, tendance, OOM/redémarrages, mémoire noyau, évictions.
- [ ] Documenter le rollback et la procédure d'incident.

## B.4 Modèle de rapport d'incident OOM

```text
Titre / date / service / cluster / nœud / version :

Symptôme
- Statut, code de sortie, heure, redémarrages, impact

Contexte
- Manifeste (requests/limits/QoS), deployment récent, charge, volumes, sidecars

Collecte
- kubectl describe pod, événements, logs kubelet, dmesg
- Métriques : working set, usage, cache, rss, limite, swap, sur la fenêtre
- memory.stat / memory.events / memory.pressure du cgroup (si accessible)
- État du nœud : MemAvailable, PSI, évictions, DaemonSets

Analyse
- Niveau : conteneur / pod / nœud / éviction / SIGKILL externe
- Cause probable et preuves
- Limites de l'analyse

Actions
- Correctif immédiat, correctif durable, prévention (alerte, test, dimensionnement)
- Validation et suivi
```

## B.5 Modèle de dimensionnement multi-tenant

| Service | Anon régime | Pic anon | Shmem/tmpfs | Cache utile | Sidecar | Request | Limit | High | Swap.max | Marge / justification |
|---|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | | |
| | | | | | | | | | | |

Règles : le total des limites n'est pas une garantie de capacité simultanée ; les requests servent la planification et la protection ; testez les scénarios de rafale et de pression avant de généraliser.

# Annexe C — Bibliographie et sources primaires

- **Documentation du noyau Linux** (`docs.kernel.org`) : `admin-guide/mm/`, `vm/`, `cgroup-v2`, `admin-guide/cgroup-v2.rst`, `mm/` (reclaim, shmem, hugetlbfs, KSM, `memfd_secret`, PSI), `admin-guide/hw-vuln/`.
- **Pages de manuel** : `cgroups(7)`, `systemd.resource-control(7)`, `systemd.exec(7)`, `mmap(2)`, `madvise(2)`, `mlock(2)`, `mlock2(2)`, `memfd_create(2)`, `memfd_secret(2)`, `shm_open(3)`, `posix_fadvise(2)`, `prctl(2)`, `proc(5)`, `proc_pid_smaps(5)`, `perf(1)`, `numactl(8)`, `numastat(8)`, `choom(1)`, `sysctl(8)`, `cgroup(7)` (selon version).
- **Noyau** : `Documentation/admin-guide/cgroup-v2.rst` (sémantique de `memory.max/high/low/min`, `memory.reclaim`, `memory.oom.group`, PSI) ; `Documentation/mm/` ; `Documentation/vm/` ; `Documentation/admin-guide/mm/transhuge.rst`, `Documentation/admin-guide/mm/hugetlbpage.rst`, `Documentation/admin-guide/mm/ksm.rst`, `Documentation/userspace-api/secretmem.rst` (selon version).
- **Kubernetes** : documentation officielle « Resource Management for Pods and Containers », « Configure Out of Resource Handling », « Node-pressure Eviction », « Pod Quality of Service Classes », « Managing Resources for Containers », « Memory Manager », « Runtime Class » ; release notes et feature gates pour `MemoryQoS`, `MemoryManager`, `SidecarContainers`.
- **containerd / CRI-O / Docker** : documentation des options de cgroups, cgroup driver (`systemd`), `--memory`, `--memory-swap`, `--shm-size`, `cgroupns`, rootless ; code et release notes pour la délégation.
- **Brendan Gregg**, *Systems Performance*, 2e éd., Pearson, 2020 (mémoire, PSI, outils, méthodologie USE) ; *BPF Performance Tools*, 2019.
- **Bovet & Cesati**, *Understanding the Linux Kernel* (éditions anciennes) pour les bases de la pagination et de la mémoire ; compléter par la documentation récente.
- **Mel Gorman**, *Understanding the Linux Virtual Memory Manager* (2003, en ligne) : classique sur les bases du reclaim et des listes LRU ; les paramètres et algorithmes ont évolué depuis.
- **Linux Plumbers / LWN.net** : articles sur PSI, MGLRU (multi-generational LRU), `memory.reclaim`, cgroup v2, zswap, `memfd_secret`, DAMON ; utiles pour comprendre les évolutions récentes.
- **CIS Benchmarks** (Linux, Kubernetes) et **NIST SP 800-190** pour la sécurité des conteneurs ; **NSA/CISA Kubernetes Hardening Guide**.
- **Documentation systemd** : `MemoryMax`, `MemoryHigh`, `MemoryLow`, `MemoryMin`, `MemorySwapMax`, `TasksMax`, `Delegate`, `ManagedOOMMemoryPressure`, `systemd-oomd`.
- **Perf et tracing** : wiki `perf`, documentation `bpftrace`, `Documentation/trace/` du noyau, articles de Brendan Gregg.
- **Sécurité mémoire** : documentation `prctl(2)` (`PR_SET_DUMPABLE`, `PR_SET_MDWE`, `PR_SET_VMA`), `proc(5)` (`coredump_filter`), `madvise(2)` (`MADV_DONTDUMP`, `MADV_UNMERGEABLE`), `memfd_secret`, `yama` (`ptrace_scope`), `seccomp`, capabilities.

> **Méthode** : les fichiers de configuration et les comportements varient selon la version du noyau et la distribution ; vérifiez la documentation correspondant à votre version (`man` local, documentation du paquet noyau) et testez sur une machine de test. Les valeurs par défaut de Kubernetes et des runtimes évoluent également : consultez les release notes.

# Annexe D — Formulaire et aide-mémoire

## D.1 Formules et ordres de grandeur

- **Mémoire d'un processus** : RSS = pages résidentes (partagées incluses) ; PSS = RSS avec pages partagées divisées par le nombre de mappeurs ; USS = pages privées seulement.
- **Somme PSS d'un ensemble de processus** ≈ mémoire physique utilisée par ces processus (hors page cache non mappé, noyau, etc.).
- **Capacité d'un cgroup** : limite dure `memory.max` ; avec swap, budget effectif approximatif `memory.max + memory.swap.max` pour les pages swappables (anon/shmem), hors noyau non swappable.
- **Ratio d'utilisation** : `memory.current / memory.max`, `memory.swap.current / memory.swap.max` ; préférer le working set pour un SLO.
- **PSI** : `some` = au moins une tâche retardée ; `full` = toutes les tâches non inactives retardées ; en pourcentage du temps (moyennes 10/60/300 s). `full` n'existe que pour mémoire et I/O.
- **Page** : 4 Ko (standard), 64 lignes de cache de 64 octets ; 2 Mo = 512 pages de 4 Ko ; 1 Go = 512 pages de 2 Mo.
- **Ordres de grandeur** (variables) : page fault mineur ≈ centaines de ns à µs ; page fault majeur ≈ dizaines de µs à ms selon stockage ; reclaim direct/écriture de page sale ≈ µs à ms ; OOM ≈ immédiat après échec du reclaim.
- **Kubernetes** : `requests <= limits` (sinon refus/ajustement) ; QoS Guaranteed si requests = limits pour tous les conteneurs (CPU + mémoire) ; working set ≈ usage - page cache inactif (selon métrique).
- **Seuil d'éviction kubelet** : `memory.available` (par défaut souvent 100Mi) comparé à la quantité disponible ; les valeurs par défaut sont à réviser.

## D.2 Aide-mémoire des commandes

**Vue système**

```bash
free -h; cat /proc/meminfo
grep -E 'MemTotal|MemAvailable|Buffers|Cached|Shmem|Slab|SReclaimable|SUnreclaim|PageTables|KernelStack|VmallocUsed|Committed_AS|CommitLimit|HugePages|AnonHugePages' /proc/meminfo
cat /proc/pressure/memory
cat /proc/vmstat | grep -E 'pgfault|pgmajfault|pgscan|pgsteal|pgmigrate|compact|thp_|oom_kill|allocstall|nr_dirty|nr_writeback|workingset'
cat /proc/buddyinfo; cat /proc/pagetypeinfo
cat /proc/sys/vm/overcommit_memory /proc/sys/vm/swappiness /proc/sys/vm/dirty_ratio /proc/sys/vm/dirty_background_ratio /proc/sys/vm/vfs_cache_pressure /proc/sys/kernel/numa_balancing
```

**Processus**

```bash
cat /proc/<pid>/status | grep -E 'Vm|Rss|Hugetlb'
cat /proc/<pid>/smaps_rollup
pmap -x <pid> | tail -5
grep -E '^[0-9a-f]+|^Rss|^Pss|^Private|^Shared|^Anonymous|^Shmem|^Swap' /proc/<pid>/smaps | head -80
cat /proc/<pid>/numa_maps
cat /proc/<pid>/oom_score; echo <adj> > /proc/<pid>/oom_score_adj   # ou choom -p <pid> -n <adj>
ls -l /proc/<pid>/fd | grep -E 'shm|memfd|deleted'
lsof +L1 | head
```

**Allocateurs et noyau**

```bash
MALLOC_ARENA_MAX=4 ./app
MALLOC_CONF=stats_print:true,prof:true ./app    # jemalloc
slabtop -o; head -30 /proc/slabinfo
grep -E 'Slab|SUnreclaim|SReclaimable|PageTables|KernelStack' /proc/meminfo
```

**Huge pages / THP / KSM**

```bash
cat /sys/kernel/mm/transparent_hugepage/enabled /sys/kernel/mm/transparent_hugepage/defrag
cat /sys/kernel/mm/transparent_hugepage/khugepaged/pages_collapsed
cat /proc/sys/vm/nr_hugepages /proc/sys/vm/nr_overcommit_hugepages
grep -i huge /proc/meminfo
grep -i huge /sys/devices/system/node/node*/meminfo
cat /sys/kernel/mm/ksm/run /sys/kernel/mm/ksm/pages_shared /sys/kernel/mm/ksm/pages_sharing
```

**Page cache / I/O**

```bash
grep -E 'Buffers|Cached|Dirty|Writeback|WritebackTmp|Shmem|MemAvailable' /proc/meminfo
cat /proc/sys/vm/dirty_ratio /proc/sys/vm/dirty_background_ratio /proc/sys/vm/dirty_expire_centisecs /proc/sys/vm/dirty_writeback_centisecs
sync; echo 1 > /proc/sys/vm/drop_caches   # TEST uniquement, jamais en prod
posix_fadvise(fd, 0, 0, POSIX_FADV_DONTNEED)
```

**cgroups v2**

```bash
stat -fc %T /sys/fs/cgroup
ls /sys/fs/cgroup; cat /sys/fs/cgroup/cgroup.controllers /sys/fs/cgroup/cgroup.subtree_control
cat /proc/self/cgroup; systemd-cgls; systemd-cgtop
systemd-run --scope -p MemoryMax=256M -p MemoryHigh=200M -p MemorySwapMax=0 -- bash
systemctl set-property <unit> MemoryMax=1G MemoryHigh=800M
cd /sys/fs/cgroup && echo '+memory' > cgroup.subtree_control && mkdir demo
echo 256M > demo/memory.max; echo 200M > demo/memory.high; echo 0 > demo/memory.swap.max
cat demo/memory.current demo/memory.peak demo/memory.stat demo/memory.events demo/memory.pressure
echo 50M > demo/memory.reclaim
cat demo/memory.oom.group; echo 1 > demo/memory.oom.group
cat demo/cgroup.procs; echo 1 > demo/cgroup.kill
```

**Kubernetes**

```bash
kubectl describe pod <pod>; kubectl get pod <pod> -o yaml
kubectl top pod <pod> --containers; kubectl top node
kubectl describe node <node> | sed -n '/Allocatable/,/Events/p'
kubectl get events -A --sort-by=.lastTimestamp | tail -30
kubectl get pod <pod> -o jsonpath='{.status.containerStatuses[*].lastState.terminated}'
journalctl -u kubelet --since '1 hour ago' | tail -50
crictl ps -a; crictl inspect <id>
```

**Prometheus / cAdvisor (noms usuels, à vérifier)**

```text
container_memory_working_set_bytes
container_memory_usage_bytes
container_memory_rss
container_memory_cache
container_memory_swap
container_spec_memory_limit_bytes
container_oom_events_total
kube_pod_container_resource_requests / limits
kube_pod_status_reason{reason="Evicted"}
node_memory_MemAvailable_bytes
node_pressure_memory_waiting_seconds_total  (selon exportateur)
```

## D.3 Fichiers clés

| Fichier | Rôle |
|---|---|
| `/proc/meminfo` | Vue globale de la mémoire (anon, file, shmem, slab, huge pages, commit) |
| `/proc/vmstat` | Compteurs noyau (faults, reclaim, compaction, THP, OOM, dirty) |
| `/proc/pressure/memory` | PSI global |
| `/proc/buddyinfo`, `/proc/pagetypeinfo` | Fragmentation physique |
| `/proc/<pid>/smaps_rollup` | RSS/PSS/USS, swap, huge pages par processus |
| `/sys/fs/cgroup/.../memory.*` | Comptage, limites, événements, PSI, stat |
| `/sys/kernel/mm/transparent_hugepage/` | Mode THP, defrag, khugepaged |
| `/proc/sys/vm/nr_hugepages`, `/sys/devices/system/node/node*/hugepages/` | Pools HugeTLB |
| `/sys/kernel/mm/ksm/` | KSM |
| `/proc/sys/vm/dirty_*`, `swappiness`, `overcommit_memory` | Politique VM |
| `/dev/shm`, `df`, `ipcs -m` | Mémoire partagée |
| `/proc/<pid>/fd`, `lsof +L1` | Fichiers supprimés ouverts, memfd |

## D.4 Règles de décision rapides

- **Mémoire pleine mais `MemAvailable` bas + PSI `full` élevé** → pression réelle : réduire le working set, ajouter de la mémoire/limite, traiter le reclaim (swap, cache, compaction).
- **`memory.current` proche de `max`, beaucoup de `file`** → le cache est récupérable : vérifier `file_dirty`/`file_writeback`, sinon la situation peut être saine.
- **`OOMKilled`** → identifier le niveau (conteneur, pod, nœud), lire `memory.events`, `dmesg`, événements kubelet, métriques de working set.
- **Croissance lente non liée à la charge** → fuite probable : profiler la heap, vérifier shmem/threads/connexions/caches.
- **Latence sous charge** → regarder PSI, reclaim direct, compaction, swap, dirty pages, pas seulement le CPU.
- **Secrets** → swap chiffré, `mlock`/`memfd_secret`, pas de core dump, pas de logs, KSM maîtrisé, `dev/shm` limité.
- **Multi-tenant** → `memory.low/min` pour les charges garanties, `high/max` pour les autres, `oom.group` pour les pods, limites de nœud et éviction, isolation des namespaces.

# Annexe E — Corrigés des TP et de l'examen

> Les valeurs dépendent du noyau, de la distribution et de la machine. Les corrigés donnent la démarche et les raisonnements attendus.

## E.1 TP 1 — Attribuer la mémoire d'un processus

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


## E.2 TP 2 — `mmap`, page cache et reclaim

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


## E.3 TP 3 — Fragmentation, THP, hugetlbfs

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


## E.4 TP 4 — cgroups v2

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


## E.5 TP 5 — Pression et OOM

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


## E.6 TP 6 — Audit et dimensionnement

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

## E.7 Corrigé de l'examen — Partie 1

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


## E.8 Corrigé de l'examen — Partie 2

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


## E.9 Corrigé de l'examen — Partie 3

### Cas 1 — Conteneur tué chaque nuit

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


### Cas 2 — « La mémoire n'est pas utilisée mais le service s'arrête »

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
