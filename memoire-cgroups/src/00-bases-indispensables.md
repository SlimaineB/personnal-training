# Préliminaires : Les bases indispensables de la mémoire Linux

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> - La mémoire se compte en pages de 4 Kio ; adresse virtuelle et adresse physique sont deux choses distinctes.
> - La MMU traduit via PGD, PUD, PMD, PTE, avec le TLB comme cache ; la VMA est une règle, pas de la RAM.
> - Le page fault crée les mappings à la demande : mineur, majeur, allocation, COW.
> - Quatre familles de pages (anonyme, fichier, shmem, noyau) se comptent et se récupèrent différemment.
> - `MemAvailable` et la composition priment sur `MemFree` ; RSS surestime le partage, PSS le répartit, USS isole le privé.

## 3. La construction mentale

![Mémoire virtuelle, pages et espaces d'adressage](assets/diagrams/memoire-virtuelle.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **1.1 Ce que l'on compte : unités, pages et adresses**
- **1.2 Traduire une adresse : MMU, tables de pages et TLB**
- **1.3 Page faults, copy-on-write et familles de pages**
- **1.4 Comptabilité et lecture des outils de base**

## 4. Le mécanisme réel

### 1.1 Ce que l'on compte : unités, pages et adresses

Tout diagnostic mémoire commence par une question d'unité. Un **bit** vaut 0 ou 1, un **octet** (*byte*) regroupe huit bits, et une adresse mémoire désigne un octet. Le processeur ne manipule pas la RAM octet par octet : il la découpe en **pages**, presque toujours de **4 Kio** (4 096 octets) sur x86-64 et ARM64. Cette page est à la fois l'unité de traduction, d'allocation, de protection et de remplacement. Une page de 4 Kio, c'est 32 768 bits ; 1 Mio représente 256 pages ; 1 Gio en contient 262 144. Une **huge page** de 2 Mio couvre à elle seule 512 pages ordinaires.

Les notations binaires et décimales cohabitent et piègent les calculs. Un **Kio** vaut 1 024 octets, un **Mio** 1 048 576, un **Gio** 1 073 741 824, alors qu'un kilo-octet décimal vaut 1 000 octets. Linux, `/proc/meminfo` et `free` calculent souvent en puissances de 1 024 tout en affichant `kB` ou `M`. En Kubernetes, `512Mi` et `512M` ne désignent pas la même quantité. Pour éviter un dimensionnement faux de quelques pourcents, convertissez en octets bruts ou utilisez les suffixes binaires explicites (`Ki`, `Mi`, `Gi`) ; en cgroup v2, les fichiers `memory.*` attendent des octets et acceptent `K`, `M`, `G` au sens binaire.

Il faut ensuite distinguer trois objets que l'on confond facilement :

- **L'espace virtuel** : l'ensemble des adresses qu'un processus a le droit d'utiliser. Chaque processus possède le sien, et deux processus peuvent afficher la même adresse virtuelle sans partager la donnée.
- **La mémoire physique** : les octets réellement installés dans les barrettes, numérotés de façon unique sur la machine.
- **Le bus mémoire** : le chemin matériel qui transporte requêtes et données entre processeur, caches, RAM et périphériques. Ce n'est pas un stockage, seulement une route.

Une analogie tient en une image : chaque service d'une entreprise appelle un client par un numéro interne (« dossier 42 »). C'est l'**adresse virtuelle**. Un annuaire propre au service (**la table de pages**) traduit ce numéro en une étagère physique (« travée 7, casier 12 »), l'**adresse physique**. Le couloir et le chariot qui déplacent les dossiers sont le **bus**. Deux services peuvent avoir chacun leur « dossier 42 », pointant vers le même casier s'ils partagent volontairement un document.

**Piège n°1** : croire que la taille virtuelle (`VmSize`, `VSZ`) mesure la RAM consommée. Un programme qui réserve 10 Gio par `mmap` affiche aussitôt une taille virtuelle de 10 Gio, alors que son RSS peut rester à quelques Mio tant qu'aucune page n'est touchée. La réservation est un droit d'accès, pas une consommation. **Piège n°2** : mélanger Mio et Mo dans un budget, ou comparer un quota Kubernetes décimal avec un `memory.max` binaire.

### 1.2 Traduire une adresse : MMU, tables de pages et TLB

Un programme ne voit jamais d'adresse physique. À chaque accès, la **MMU** (*Memory Management Unit*) traduit l'adresse virtuelle. Elle consulte d'abord le **TLB** (*Translation Lookaside Buffer*), un petit cache matériel de traductions récentes. En cas de succès, l'accès est immédiat ; sinon, la MMU effectue un **page walk** dans les tables de pages, niveau après niveau. Sur x86-64 en mode 48 bits, l'adresse se découpe en cinq champs : index **PGD** (bits 47 à 39), **PUD** (38 à 30), **PMD** (29 à 21), **PTE** (20 à 12), puis offset dans la page (11 à 0). Chaque table contient 512 entrées de 8 octets, soit exactement 4 Kio. Le registre `CR3` pointe vers la table racine du processus courant.

Chaque entrée porte l'adresse de la structure suivante, ou du cadre physique final, accompagnée de bits de contrôle : *present*, *writable*, *user*, *executable*, *accessed*, *dirty*. Une entrée PMD peut aussi pointer directement vers une page de 2 Mio : c'est le mécanisme des grandes pages, qui économise une table PTE entière et 512 entrées. Le TLB ne met en cache que des traductions, pas des données ; lorsqu'une PTE change, le noyau doit invalider les copies des autres cœurs via un **TLB shootdown**, ce qui rend les `munmap` massifs ou les changements de protection coûteux sur les machines multi-cœurs.

Une **VMA** (*Virtual Memory Area*, `vm_area_struct`) est une plage contiguë d'adresses virtuelles partageant protections et origine : fichier, anonyme, tas, pile, segment partagé. Une VMA n'est pas de la mémoire physique, c'est une **règle de mappage**. Le fichier `/proc/<pid>/maps` en affiche une ligne par VMA avec début, fin, permissions, offset, périphérique, inode et nom de fichier. Un `mmap` de 1 Gio crée une VMA de 1 Gio sans allouer une seule page ; le premier accès déclenche le défaut de page qui installe la traduction.

**Exemple chiffré** : 256 Mio d'anonyme en pages de 4 Kio représentent 65 536 pages, donc 128 tables PTE de 4 Kio = 512 Kio, plus les niveaux supérieurs. Le coût des tables est d'environ 0,2 % pour un grand mapping linéaire, mais il grimpe avec des dizaines de milliers de petits mappings dispersés. Les tables de pages sont comptées dans `PageTables` et, en cgroup, dans `pagetables` (inclus dans `kernel`).

**Piège** : confondre nombre de VMA et nombre de pages. Un processus avec 100 000 petits mappings peut consommer peu de RSS mais beaucoup de tables ; une seule VMA de 100 Gio peut ne contenir aucune page résidente.

### 1.3 Page faults, copy-on-write et familles de pages

Un **page fault** (défaut de page) n'est pas une erreur fatale : c'est le mécanisme normal d'allocation paresseuse. Le processeur lève une exception quand la traduction manque ou que la protection interdit l'accès. Le noyau cherche la VMA couvrant l'adresse, vérifie les droits, puis fabrique ou installe la page avant de relancer l'instruction fautive. Si aucune VMA ne couvre l'adresse, le processus reçoit `SIGSEGV` : c'est un vrai bug.

On distingue trois familles principales :

- **Défaut mineur** : la page est déjà en RAM (page cache ou page résidente), il ne manque que l'entrée PTE. Coût typique : autour de la microseconde.
- **Défaut majeur** : il faut lire la page depuis le stockage ou le swap. Le processus attend l'I/O ; coût de l'ordre de quelques dizaines de microsecondes sur SSD à la milliseconde sur disque.
- **Défaut d'allocation** : pour une page anonyme touchée en écriture, le noyau alloue une page, la met à zéro et l'installe. Une lecture d'anonyme neuf peut se contenter de la page zéro partagée en lecture seule.

Le **copy-on-write (COW)** explique l'économie du `fork`. Le noyau copie les tables de pages, fait pointer père et fils vers les mêmes pages physiques, retire le droit d'écriture et incrémente le compteur de références. Tant que personne n'écrit, le partage est réel. Au premier accès en écriture, le défaut de protection déclenche une copie de 4 Kio pour le seul fautif. **Exemple** : un père possède 100 Mio ; le fils en écrit 10 Mio. Le RSS du fils inclut les 100 Mio (partagés et privés), mais son USS n'augmente que de 10 Mio. Le COW est donc un partage temporaire, pas une duplication immédiate.

Les quatre grandes familles de pages déterminent tout le reste : **anonyme** (tas, pile, `mmap` privé anonyme, swappable si un swap existe), **fichier** (page cache adossé à un stockage, récupérable), **shmem** (tmpfs, `/dev/shm`, `memfd`, page cache sans fichier disque, swappable), et **noyau/slab** (structures du noyau, partiellement récupérables). À cela s'ajoutent les tables de pages, les piles noyau et les huge pages. Une page shmem mérite une attention particulière : elle est facturée au cgroup qui l'a créée ou allouée, même si un autre cgroup la mappe.

**Piège** : croire qu'il faut supprimer les page faults. Un démarrage de service en génère des milliers, c'est normal ; ce qui compte, c'est leur type, leur fréquence et la page concernée. Des défauts majeurs continus en régime stable signalent un accès disque ou swap subi.

### 1.4 Comptabilité et lecture des outils de base

Toute lecture mémoire commence par trois questions : **de quel type de page parle-t-on ?**, **dans quel périmètre est-elle comptée ?** (processus, cgroup, nœud), **quelle politique de reclaim s'applique ?** (récupérable sans I/O, swappable, verrouillée, non récupérable). Un diagnostic qui saute ces questions accuse le mauvais coupable.

Les indicateurs processus ne mesurent pas la même chose. Le **RSS** (*Resident Set Size*) compte les pages résidentes mappées, pages partagées incluses : additionner les RSS de dix processus qui mappent la même bibliothèque compte dix fois les mêmes pages. Le **PSS** (*Proportional Set Size*) divise chaque page partagée par le nombre de mappeurs ; sa somme approche la mémoire physique réellement utilisée par l'ensemble. L'**USS** (*Unique Set Size*) ne garde que le privé : `Private_Clean + Private_Dirty` dans `smaps_rollup`. Le **working set** d'un cgroup vaut environ l'usage moins le cache fichier inactif.

À l'échelle du système, la jauge **`MemAvailable`** est le meilleur indicateur de marge : elle estime ce qu'une nouvelle charge peut consommer sans swapper, en pondérant le cache récupérable. `MemFree` seul est trompeur, car le noyau utilise la RAM libre pour le page cache. `Cached` contient généralement `Shmem` ; `Slab` se décompose en `SReclaimable` et `SUnreclaim`. Un serveur avec 90 % de RAM occupée mais un `MemAvailable` confortable et une pression nulle est sain.

Un **cgroup** (*control group*) regroupe des processus et expose des compteurs dans `/sys/fs/cgroup` : `memory.current` (hors swap), `memory.stat` (détail `anon`, `file`, `shmem`, `kernel`), `memory.events`, `memory.pressure`. En `memory.stat`, `shmem` est inclus dans `file`, et `slab`, `sock`, `pagetables`, `kernel_stack` sont inclus dans `kernel` : additionner le détail et les totaux double compte.

Quelques commandes de base suffisent : `free -h` et `/proc/meminfo` pour la vue nœud ; `grep -E 'Rss|Pss|Private|Shared|Swap' /proc/<pid>/smaps_rollup` pour un processus ; `cat /proc/<pid>/cgroup`, `systemd-cgls` et `cat /sys/fs/cgroup/<chemin>/memory.stat` pour le cgroup. **Exemple chiffré** : trois processus mappent un segment shmem de 100 Mio et possèdent chacun 20 Mio privés. Chaque RSS vaut 120 Mio (somme 360 Mio), chaque PSS 20 + 100/3 ≈ 53 Mio (somme 160 Mio, exacte), chaque USS 20 Mio. Le cgroup créateur du segment ne compte les 100 Mio qu'une fois.

**Piège majeur** : comparer la somme des RSS d'un serveur à `MemTotal`, ou le RSS d'un processus à `memory.current` de son cgroup. Les périmètres, les pages partagées et la comptabilité du cache diffèrent.

## 5. L'application

**Objectifs du chapitre**

- Acquérir le vocabulaire minimal pour lire les modules suivants sans blocage : octets, page, adresse virtuelle, MMU, VMA, table de pages, page fault, page cache, swap, RSS/PSS/USS, cgroup.
- Comprendre le trajet complet d'un accès mémoire : adresse virtuelle → traduction matérielle → adresse physique → donnée en RAM.
- Savoir distinguer les types de pages et leur mode de comptabilité, car c'est la clé de tous les diagnostics mémoire.
- Apprendre à lire les quatre sources de vérité de base : `free`, `/proc/meminfo`, `/proc/<pid>/smaps_rollup` et `memory.current`/`memory.stat` d'un cgroup v2.
- Servir de socle au reste du cours : chaque notion est d'abord définie simplement, puis illustrée par un schéma, un exemple chiffré et une erreur fréquente.

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Expliquez sans notes : Acquérir le vocabulaire minimal pour lire les modules suivants sans blocage : octets, page, adresse virtuelle, MMU, VMA, table de pages, page fault, page cache, swap, RSS/PSS/USS, cgroup.
2. Expliquez sans notes : Comprendre le trajet complet d'un accès mémoire : adresse virtuelle → traduction matérielle → adresse physique → donnée en RAM.
3. Expliquez sans notes : Savoir distinguer les types de pages et leur mode de comptabilité, car c'est la clé de tous les diagnostics mémoire.
4. Expliquez sans notes : Apprendre à lire les quatre sources de vérité de base : `free`, `/proc/meminfo`, `/proc/<pid>/smaps_rollup` et `memory.current`/`memory.stat` d'un cgroup v2.
5. Expliquez sans notes : Servir de socle au reste du cours : chaque notion est d'abord définie simplement, puis illustrée par un schéma, un exemple chiffré et une erreur fréquente.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

Chaque niveau est une **table de 512 entrées de 8 octets**, soit exactement 4 Kio, une page. Chaque entrée contient l'adresse physique de la table suivante (ou de la page finale au dernier niveau) et des bits de contrôle.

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
<!-- DETAIL:FIN -->
