# Chapitre 0 — Les bases indispensables de la mémoire Linux

> [Index](README.md) · [Module 1 →](02-module-1-modele-memoire.md)

## 📖 Leçon du jour

Objectif : pouvoir lire les modules suivants **sans jamais bloquer sur un mot**. Tu vas apprendre ce qu'est une page, comment le processeur traduit une adresse virtuelle, pourquoi `free` peut te mentir, ce que signifient RSS/PSS/USS et comment un cgroup facture la mémoire. Rien de tout cela n'est difficile si on part du problème concret.

**Durée** : ≈ 4 h en lecture active (2 h de lecture, 1 h de schémas personnels, 1 h d'expérimentations sur une machine de test).

---

## 🏠 L'analogie du prof : l'hôtel et les chambres

Imagine un **hôtel** (la RAM physique) avec des **chambres** de taille fixe (des pages de 4 Kio). Les clients (les processus) ne reçoivent pas directement un numéro de chambre : ils utilisent des **numéros de porte virtuels** (adresses virtuelles). À la réception, le **concierge** (la MMU, aidée de sa table de correspondance) traduit le numéro de porte virtuel en vrai numéro de chambre.

- Une **page** = une chambre de 4 Kio.
- Une **VMA** = une aile de l'hôtel réservée pour un usage donné (une aile « données du programme », une aile « bibliothèque partagée », une aile « pile »). L'aile est décrite sur le papier, mais les chambres ne sont attribuées qu'au fur et à mesure des visites.
- Le **page fault** = le client arrive devant une porte virtuelle qui ne correspond à aucune chambre réelle : le concierge ouvre une chambre, la prépare, puis met à jour la correspondance.
- Le **page cache** = les chambres où l'on garde les **documents de l'hôtel** (les fichiers) parce qu'un client vient de les lire et qu'un autre pourrait les redemander bientôt.
- Le **swap** = un garde-meubles au sous-sol (le disque) où l'on descend temporairement les bagages des clients peu utilisés.
- L'**OOM killer** = le videur qui, en dernier recours, met un client à la porte quand il n'y a plus une seule chambre libre ni au sous-sol.

Et surtout : chaque chambre a **une étiquette** (quel type de client), **un payeur** (à quel cgroup la facturer) et **une règle d'expulsion** (récupérable ou non). C'est le fil rouge du cours.

---

## P.1 Ce que l'on compte : bits, octets, Kio, Mio, Gio

Avant de parler de mémoire, soyons précis sur les unités. Un **bit** vaut 0 ou 1 ; un **octet** (*byte*) vaut 8 bits. Une adresse mémoire désigne un **octet**.

En mémoire, on compte presque toujours en puissances de 1 024, pas de 1 000. Deux familles de notation cohabitent — et c'est une source constante d'erreurs de dimensionnement :

| Nom | Symbole | Valeur | Usage typique |
|---|---:|---:|---|
| Kibi-octet | Kio / KiB | 1 024 octets = 2¹⁰ | page mémoire, noyau Linux |
| Méga-octet binaire | Mio / MiB | 1 048 576 octets = 2²⁰ | cgroups, limites Kubernetes, `smaps` |
| Gibi-octet | Gio / GiB | 1 073 741 824 octets = 2³⁰ | RAM d'un serveur, limites de pod |
| Kilo-octet décimal | ko / kB | 1 000 octets | étiquetage disque |
| Méga-octet décimal | Mo / MB | 1 000 000 octets | débits réseau |
| Giga-octet décimal | Go / GB | 1 000 000 000 octets | disques, tailles commerciales |

> ⚠️ **Piège** : `256M` dans un fichier cgroup ou `256Mi` dans un manifeste Kubernetes valent **268 435 456 octets**, soit 256 Mio. `250 Go` sur une facture disque valent 250 000 000 000 octets. Un écart de 7,4 % entre les deux familles suffit à expliquer un « il me manque 15 Gio » sur un serveur de 200 Gio.

**Repères à connaître par cœur** :

- 1 page standard = **4 Kio** = 4 096 octets ;
- 1 Gio = **262 144 pages** de 4 Kio ;
- 1 page géante THP = **2 Mio** = 512 pages de 4 Kio ;
- 1 Gio = **512 pages** de 2 Mio ;
- 1 Gio de pages de 4 Kio « coûte » environ 16 Mio de `struct page` de métadonnées (≈ 1,6 % de la RAM) ;
- un mapping linéaire de 1 Gio « coûte » environ 2 Mio de tables de pages PTE (≈ 0,2 %).

---

## P.2 Adresse virtuelle, adresse physique et bus mémoire

Un programme C ou Python ne manipule jamais une adresse physique de la RAM. Il manipule des **adresses virtuelles** : `0x7f3a2c000000`, `0x401000`, etc. Le processeur les traduit à chaque accès en **adresses physiques**, qui désignent un emplacement réel dans une barrette.

Trois objets à ne pas confondre :

1. **L'espace d'adressage virtuel** : l'ensemble des adresses virtuelles qu'un processus a le droit d'utiliser. Chaque processus a le sien ; deux processus peuvent afficher la même adresse virtuelle `0x400000` sans partager la même donnée.
2. **La mémoire physique** : les octets réellement stockés dans les barrettes, numérotés de 0 à la capacité installée.
3. **Le bus mémoire** : le chemin matériel (contrôleur mémoire, bus DDR) qui transporte les requêtes entre processeur, caches, RAM et périphériques. Ce n'est pas un endroit où l'on stocke ; c'est un moyen de transport.

```text
Processus A            Processus B
0x400000 ─┐            0x400000 ─┐
          │ (table A)            │ (table B)
          ▼                      ▼
     Page physique 17       Page physique 42
```

Deux adresses virtuelles identiques peuvent donc pointer vers **deux pages physiques différentes** (isolation), et deux adresses virtuelles différentes peuvent pointer vers **la même page physique** (partage : bibliothèques, `mmap` partagé, COW, shmem).

---

## P.3 Page, cadre de page et VMA

Le matériel et le noyau ne gèrent pas la mémoire octet par octet. Ils la découpent en **pages** de taille fixe, presque toujours **4 Kio** sur x86-64 et ARM64. La page est l'unité minimale de :

- **traduction** dans la MMU (une entrée de table par page) ;
- **allocation** par le noyau (le *buddy allocator* distribue des blocs de pages d'ordre 0, 1, 2…) ;
- **comptabilité** et **remplacement** (reclaim, swap) ;
- **protection** (lecture, écriture, exécution).

Deux mots proches à distinguer :

- **Page / page frame** : le bloc de 4 Kio en mémoire physique. Le noyau décrit chaque page physique par une structure de métadonnées (`struct page`, ou un *folio* pour un groupe de pages dans les noyaux récents) : compteur de références, état (sale, verrouillée, en swap), appartenance éventuelle à un cgroup.
- **VMA** (*Virtual Memory Area*, `vm_area_struct`) : une plage **contiguë d'adresses virtuelles** ayant les mêmes protections et la même origine (fichier, anonyme, pile, tas, segment partagé). Une VMA est une **règle de mappage**, pas de la RAM. `cat /proc/<pid>/maps` les affiche.

> 💡 **À retenir** : une VMA de 1 Gio ne consomme **aucune RAM** tant que ses pages ne sont pas touchées. C'est pour cela que `VmSize` (ou `VSZ`) peut être énorme sans aucun problème.

---

## P.4 Tables de pages et hiérarchie PGD/PUD/PMD/PTE

La **table de pages** associe chaque adresse virtuelle à une adresse physique. Comme l'espace virtuel est immense et qu'un processus n'en utilise qu'une fraction, le noyau utilise un **arbre à plusieurs niveaux**. Sur x86-64 à 4 niveaux, une adresse virtuelle de 48 bits est découpée ainsi :

```text
 47      39 38      30 29      21 20      12 11             0
┌──────────┬──────────┬──────────┬──────────┬────────────────┐
│  PGD idx │  PUD idx │  PMD idx │  PTE idx │ offset (4 Kio) │
└──────────┴──────────┴──────────┴──────────┴────────────────┘
     9 bits    9 bits     9 bits     9 bits        12 bits
```

Chaque table fait **512 entrées de 8 octets = 4 Kio**, exactement une page. Chaque entrée contient l'adresse physique de la table suivante (ou de la page finale) et des **bits de contrôle** : `present`, `rw`, `user`, `accessed`, `dirty`, `NX`, etc.

**Exemple de lecture d'une adresse** : `0x00007f3a2c001234`. Les bits 47–39 indexent la PGD, 38–30 la PUD, 29–21 la PMD, 20–12 la PTE, et les 12 derniers bits sont l'offset dans la page (2¹² = 4 096). Le processeur parcourt les quatre tables, trouve le numéro de page physique, ajoute l'offset, et accède à la donnée.

**Le TLB** (*Translation Lookaside Buffer*) est le cache matériel des traductions récentes. Sans lui, chaque accès mémoire exigerait quatre lectures de tables ! Quand le noyau modifie une PTE (COW, swap, `munmap`), il doit invalider le TLB des cœurs concernés : c'est le **TLB shootdown**, un coût invisible mais réel des allocations/libérations massives.

📐 **[Schéma : de l'adresse virtuelle à la page physique](diagrams/memoire-virtuelle.svg)**

```mermaid
flowchart TD
    VA["Adresse virtuelle<br/>0x7f3a2c001234"] --> TLB{"Traduction<br/>dans le TLB ?"}
    TLB -- "oui (hit)" --> PA["Adresse physique<br/>page + offset"]
    TLB -- "non (miss)" --> WALK["Marche des tables<br/>PGD → PUD → PMD → PTE"]
    WALK --> PRES{"Entrée PTE<br/>present ?"}
    PRES -- "oui" --> PA
    PRES -- "non" --> PF["#PF : page fault"]
    PF --> KIND{"Pourquoi ?"}
    KIND -- "page déjà en RAM" --> MIN["Défaut mineur<br/>installer la PTE"]
    KIND -- "I/O disque/swap" --> MAJ["Défaut majeur<br/>lire la page puis PTE"]
    KIND -- "anon neuve" --> ANON["Allouer une page<br/>4 Kio, mise à zéro"]
    KIND -- "écriture sur page COW" --> COW["Copier 4 Kio<br/>nouvelle page privée"]
    KIND -- "accès interdit / hors VMA" --> SEGV["SIGSEGV"]
    MIN --> PA
    MAJ --> PA
    ANON --> PA
    COW --> PA
    PA --> DATA["Donnée en RAM"]
    style TLB fill:#e8f1fb,stroke:#1d4ed8
    style PF fill:#fff7e8,stroke:#9a5b06
    style SEGV fill:#fdecec,stroke:#b91c1c
```

---

## P.5 Page fault : mineur, majeur et copy-on-write

Un **page fault** (défaut de page) est une exception matérielle levée quand la traduction d'une adresse virtuelle n'est pas satisfaite. Ce n'est **pas** une erreur fatale : c'est le mécanisme normal par lequel le noyau crée les mappings à la demande. Le noyau intercepte l'exception, cherche la VMA, vérifie les droits, fabrique ou charge la page, puis relance l'instruction.

**Déroulement pas à pas** :

1. Le processeur exécute une instruction qui lit ou écrit une adresse. La MMU ne trouve pas de traduction valide (entrée absente, bit `present` à zéro, protection incompatible).
2. Bascule en mode noyau : le handler `do_page_fault()` prend le verrou de l'espace d'adressage (`mmap_lock`), cherche la VMA (`find_vma()`), vérifie la protection.
3. S'il n'y a pas de VMA ou si l'accès est interdit → `SIGSEGV`.
4. Sinon, selon le cas :
   - **anon** : allouer une page physique, l'initialiser à zéro, installer la PTE (`do_anonymous_page()`) ;
   - **fichier** : charger la page via le page cache (`filemap_fault()`, avec readahead éventuel) ;
   - **COW** : si la page est partagée et qu'on écrit, allouer une nouvelle page, copier 4 Kio (`do_wp_page()`) ;
   - **swap** : relire la page depuis le swap (défaut majeur).
5. L'instruction fautive est relancée ; cette fois la traduction existe.

| Type de défaut | Ce qui manque | Coût typique | Compteur |
|---|---|---|---|
| **Mineur** | Seule la PTE (la page est déjà en RAM) | centaines de ns à µs | `minflt`, `pgfault` |
| **Majeur** | La page elle-même (disque ou swap) | dizaines de µs à ms | `majflt`, `pgmajfault` |
| **COW** | Une page privée après `fork` | proche d'un défaut mineur | `minflt` |
| **Allocation** | Une page anonyme neuve | proche d'un défaut mineur | `minflt` |

**Exemple du COW** : `fork()` copie les tables de pages du parent en pointant les deux processus vers les mêmes pages, en retirant le bit d'écriture et en incrémentant le compteur de références. Tant que personne n'écrit, le partage est réel : une seule page physique. Au premier accès en écriture, `do_wp_page()` alloue une nouvelle page, copie 4 Kio, met à jour la PTE du fautif, décrémente l'ancienne. Les pages ne deviennent privées qu'au rythme des écritures.

> ⚠️ **Piège** : un `fork()` sur un processus qui a 1 Gio de tas ne duplique pas 1 Gio immédiatement. Mais si l'enfant écrit partout, il peut finir par coûter 1 Gio de plus, page par page — et faire exploser un cgroup dimensionné pour le seul processus père.

---

## P.6 Types de pages : anonyme, fichier, shmem, noyau et slab

Toute la comptabilité mémoire repose sur une distinction simple : **d'où vient la page, et que peut-on en faire sous pression ?**

| Type de page | Origine typique | Adossée à quoi ? | Récupérable sous pression ? | Où la voir |
|---|---|---|---|---|
| **Anonyme privée** | `malloc`/tas, pile, BSS, `mmap(MAP_PRIVATE\|MAP_ANONYMOUS)` | swap (ou rien si pas de swap) | Oui si swap, sinon OOM | `Rss`, `AnonPages`, `memory.stat: anon` |
| **Anonyme partagée / shmem** | `mmap(MAP_SHARED\|MAP_ANONYMOUS)`, `shm_open`, tmpfs, `/dev/shm`, `memfd` | page cache + swap | Oui via swap (tmpfs peut swapper) | `Shmem`, RSS des mappeurs, `memory.stat: shmem` |
| **Page cache fichier** | `read`/`write` sur fichier, `mmap` de fichier | fichier sur stockage | Oui : page propre évincée sans I/O, page sale après writeback | `Cached`, `Rss` si mappée, `memory.stat: file` |
| **Pages noyau / slab** | structures noyau, dentry/inode, sockets, tables de pages, piles | noyau | Partiellement (`SReclaimable`), parfois non | `Slab`, `SReclaimable`, `SUnreclaim`, `KernelStack`, `PageTables` |
| **Huge pages** | THP (anon/file/shmem) ou hugetlbfs | comme leur type de base | comme leur type de base ; hugetlb pré-réservé | `AnonHugePages`, `ShmemHugePages`, `HugePages_*` |

```mermaid
flowchart LR
    P["Une page physique"] --> A["Anonyme"]
    P --> F["Page cache<br/>de fichier"]
    P --> K["Noyau / slab"]
    A --> A1["Privée<br/>malloc, pile, BSS"]
    A --> A2["Partagée / shmem<br/>tmpfs, /dev/shm, memfd"]
    F --> F1["Propre<br/>éviction gratuite"]
    F --> F2["Sale<br/>writeback d'abord"]
    K --> K1["Récupérable<br/>dentries, inodes"]
    K --> K2["Non récupérable<br/>SUnreclaim"]
    style A2 fill:#e8f7f1,stroke:#047857
    style F2 fill:#fff7e8,stroke:#9a5b06
    style K2 fill:#fdecec,stroke:#b91c1c
```

**Trois subtilités capitales** :

1. **`shmem ⊂ file`** dans `memory.stat` et `Shmem ⊂ Cached` dans `/proc/meminfo`. Un tmpfs est du « page cache sans disque », swappable. Le nom « tmpfs » ne veut pas dire « épinglé en RAM ».
2. **La page shmem est facturée au cgroup qui l'a créée/allouée** (premier écrivain), pas à celui qui la mappe. Elle apparaît pourtant dans le RSS de tous les mappeurs.
3. **`slab`, `sock`, `pagetables`, `kernel_stack` ⊂ `kernel`** dans `memory.stat`, et sont inclus dans `memory.current` — mais pas dans le RSS des processus.

> 🧠 **Exercice mental** : un processus écrit 100 Mio dans un fichier de `/dev/shm`, puis un second processus mappe ce fichier. Qui paie les 100 Mio dans les cgroups ? Combien de pages physiques existent ? Et que voit le RSS de chacun ?
>
> <details><summary>Réponse</summary>
>
> - Les 100 Mio de pages shmem sont facturées au **cgroup du premier processus** (créateur/allocateur). Le second ne paie rien pour ces pages, même s'il les mappe.
> - Il n'existe qu'**une seule copie physique** des pages : c'est du partage.
> - Le **RSS des deux processus** compte environ 100 Mio chacun (le même contenu, deux fois dans la somme des RSS). C'est exactement pour cela que la somme des RSS n'est pas la RAM consommée.
> </details>

---

## P.7 Processus, threads, espace d'adressage et frontière noyau/utilisateur

Un **processus** est une instance de programme en cours d'exécution. Le noyau le représente par une `task_struct` (PID/TGID), un **espace d'adressage** (`mm_struct`), des fichiers ouverts, des signaux, un cgroup… Un **thread** est une unité d'exécution qui **partage l'espace d'adressage** de son processus : mêmes variables globales, même tas, mêmes mappings, mais ses propres registres, sa pile utilisateur et sa pile noyau.

Conséquences pour la mémoire :

- Les threads d'un même processus **ne multiplient pas** les pages anonymes : ils partagent le tas.
- Chaque thread ajoute une **pile utilisateur** (VMA souvent de 8 Mio réservée, quelques pages résidentes) et une **pile noyau** (de l'ordre de 16 Kio sur x86-64, comptée dans `KernelStack`).
- Un `fork()` crée un **nouveau** `mm_struct` (donc des tables de pages copiées), avec partage COW des pages. Un `clone()` avec `CLONE_VM` crée un thread qui partage le `mm_struct`.

Le processus n'accède jamais directement au matériel : il passe par des **appels système**. Chaque appel système coûte un passage utilisateur → noyau (spectre/meltdown ont rendu ce passage plus cher avec les mitigations KPTI). Une page peut être « à toi » au sens virtuel, mais sa présence physique est gérée par le noyau.

---

## P.8 Swap, reclaim, overcommit et pression

Quand la RAM disponible diminue, le noyau ne tue pas immédiatement : il tente d'abord de **récupérer** (*reclaim*) de la mémoire. « Récupérer » signifie « rendre une page physique disponible », pas forcément « détruire la donnée ».

**Ordre général du reclaim** :

1. **Pages de fichier propres** : éviction quasi gratuite (la donnée est déjà sur disque).
2. **Pages de fichier sales** : il faut d'abord les écrire (**writeback**) ; peut bloquer.
3. **Pages anonymes et shmem** : écriture dans le **swap** (ou compression via zswap/zram), puis libération de la page physique.
4. **Slab récupérable** (dentries, inodes) : selon `vfs_cache_pressure`.
5. Si cela ne suffit pas : **compaction** (pour les grosses pages), **reclaim direct** dans le processus qui alloue (il attend), et en dernier recours l'**OOM killer**.

Les pages en **LRU** (*Least Recently Used*) sont classées en `active_anon`, `inactive_anon`, `active_file`, `inactive_file` et `unevictable` (verrouillées par `mlock`/hugetlb). Une page récemment utilisée est promue ; une page froide est candidate à l'éviction.

**Overcommit** : le noyau accepte souvent des réservations virtuelles au-delà de la RAM (mode heuristique 0, « toujours » 1, ou strict 2 via `vm.overcommit_memory`). Le risque est la **faute différée** : le processus meurt au moment où il touche réellement la page, pas au moment du `malloc`. `Committed_AS` suit les octets promis, `CommitLimit` la limite comptable.

**PSI** (*Pressure Stall Information*) : `/proc/pressure/memory` (et `memory.pressure` par cgroup) mesure le **temps perdu à attendre la mémoire** :

- `some` : au moins une tâche a été retardée ;
- `full` : **toutes** les tâches non inactives ont été retardées.

```text
some avg10=12.40 avg60=8.10 avg300=2.35 total=184320000
full avg10=3.10  avg60=1.20 avg300=0.30 total=41200000
```

`avg10 = 12,40` veut dire que sur les 10 dernières secondes, 12,4 % du temps au moins une tâche a attendu. `full = 3,10` veut dire que pendant 3,1 % du temps, plus personne ne pouvait avancer. C'est souvent **plus parlant** qu'un pourcentage d'occupation : un serveur avec 90 % de cache et `full=0` se porte bien ; un serveur à 60 % d'usage avec `full` élevé est en crise.

**Repères sur l'overcommit** :

| `vm.overcommit_memory` | Comportement | Moment de l'échec |
|---|---|---|
| `0` (heuristique, souvent défaut) | accepte si la demande reste plausible | parfois à l'appel, sinon au page fault |
| `1` (toujours) | accepte presque tout | au page fault : OOM ou `ENOMEM` |
| `2` (strict) | refuse si `Committed_AS + demande > CommitLimit` | dès l'appel (`ENOMEM`), même si la RAM est libre |

---

## P.9 Comptabilité : RSS, PSS, USS et la somme des parties

Les outils `ps`, `top` et `smaps` affichent plusieurs tailles qu'il ne faut **jamais** confondre. La bonne question avant de lire un chiffre : **« ce chiffre compte-t-il les pages partagées, et combien de fois ? »**

| Indicateur | Définition simple | Pages partagées | Ce que cela mesure |
|---|---|---|---|
| **VmSize / VSZ** | taille de l'espace virtuel (VMA) | comptées pour chaque processus | une réservation virtuelle, **pas** la RAM |
| **RSS** | pages résidentes mappées dans le processus | comptées **une fois par mappeur** | ce qui est en RAM dans cet espace, partage inclus |
| **PSS** | RSS où chaque page partagée est divisée par le nombre de mappeurs | réparties entre mappeurs | contribution proportionnelle du processus |
| **USS** | pages privées uniquement | exclues | ce qui disparaîtrait si le processus mourait |
| **RssAnon / RssFile / RssShmem** | détail du RSS par type de page | selon le type | composition du RSS |
| **`memory.current`** (cgroup) | mémoire facturée au cgroup (anon, fichier, shmem, noyau attribué), **hors swap** | une seule fois par page | budget réel du groupe |

**Exemple des trois processus** : une bibliothèque partagée occupe 100 Mio de pages résidentes, mappées par 3 processus. Une page anonyme privée de 50 Mio appartient au processus A.

| Processus | RSS | PSS | USS |
|---|---:|---:|---:|
| A (bibliothèque + 50 Mio privés) | 150 Mio | 50 + 100/3 ≈ 83 Mio | 50 Mio |
| B (bibliothèque seule) | 100 Mio | 100/3 ≈ 33 Mio | 0 |
| C (bibliothèque seule) | 100 Mio | 100/3 ≈ 33 Mio | 0 |
| **Somme** | **350 Mio** | **≈ 150 Mio** | **50 Mio** |

La somme des RSS (350 Mio) compte la bibliothèque **trois fois** ; la somme des PSS (≈ 150 Mio) correspond à la RAM réellement utilisée par ces trois processus (100 Mio de bibliothèque + 50 Mio privés). C'est pour cela qu'on ne dimensionne jamais un serveur en additionnant les RSS.

📐 **[Schéma : RSS, PSS et USS sur une page partagée](diagrams/compteurs-rss-pss-uss.svg)**

---

## P.10 cgroup v2 et les quatre sources de vérité

Un **cgroup** (*control group*) est un groupe de processus auquel le noyau applique des **contrôleurs** (mémoire, CPU, I/O, PIDs…) et dont il tient la comptabilité. En **cgroup v2**, il existe une **hiérarchie unique** montée sur `/sys/fs/cgroup` : chaque cgroup est un répertoire, ses processus sont dans `cgroup.procs`, ses enfants sont des sous-répertoires.

Termes à distinguer :

- **Hiérarchie** : l'arbre des cgroups. Les limites se cumulent le long du chemin : un enfant subit ses limites **et** celles de ses ancêtres.
- **Contrôleur** : une fonction activable par cgroup (`memory`, `cpu`, `io`, `pids`, `cpuset`…). `cgroup.controllers` liste ce qui est **disponible** ; `cgroup.subtree_control` liste ce que le cgroup **active pour ses enfants**.
- **Règle no internal processes** : un cgroup qui distribue un contrôleur à ses enfants ne peut pas contenir de processus directs (sinon on ne saurait pas à qui imputer sa consommation). On met les processus dans une feuille.
- **Délégation** : donner à un service non-root le droit de gérer son propre sous-arbre (systemd `Delegate=yes`, `chown` des fichiers de contrôle).

Les fichiers mémoire essentiels (tu les verras en détail au module 4) :

| Fichier | Rôle |
|---|---|
| `memory.current` | usage facturé actuel (hors swap) |
| `memory.max` | limite dure → reclaim puis OOM de cgroup |
| `memory.high` | seuil de throttling (freine avant `max`) |
| `memory.low` / `memory.min` | protections best-effort / dure contre le reclaim des voisins |
| `memory.swap.max` | plafond de swap du cgroup |
| `memory.stat` | détail : `anon`, `file`, `shmem`, `slab`, `inactive_file`, `file_dirty`, `unevictable`… |
| `memory.events` | compteurs `low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill` (cumulatifs, à lire en delta) |
| `memory.pressure` | PSI du cgroup (`some` / `full`) |
| `memory.peak` | pic observé depuis la création |
| `memory.reclaim` | fichier d'écriture : demander un reclaim proactif (noyau 6.1+) |

### Les quatre sources de vérité

Quand tu diagnostiques, ne regarde jamais une seule source. Croise :

1. **`free -h` / `/proc/meminfo`** → vue **nœud** : `MemTotal`, `MemAvailable`, `Cached`, `Shmem`, `Slab`, `SReclaimable`, `SUnreclaim`, `SwapTotal`, `Dirty`, `Writeback`. Retiens surtout `MemAvailable` (estimation de ce qui est mobilisable sans swap) plus que `free` ou `used`.
2. **`/proc/<pid>/smaps_rollup`** → vue **processus** : `Rss`, `Pss`, `Private_Clean`, `Private_Dirty`, `Shared_Clean`, `Shared_Dirty`, `Anonymous`, `Shmem`, `Swap`, `Locked`. `smaps` (sans `_rollup`) détaille par VMA.
3. **`/sys/fs/cgroup/.../memory.current` + `memory.stat`** → vue **cgroup** : ce que le noyau facture réellement, y compris page cache et noyau attribué, hors swap.
4. **`memory.pressure` / `/proc/pressure/memory` + `memory.events`** → vue **pression** : qui attend, combien de temps, et quelles interventions du noyau ont eu lieu.

```mermaid
flowchart LR
    N["Nœud<br/>free, /proc/meminfo,<br/>/proc/pressure/memory"] --> Q["Ta question :<br/>où est la mémoire ?<br/>qui attend ?"]
    P["Processus<br/>smaps_rollup,<br/>status"] --> Q
    C["Cgroup<br/>memory.current,<br/>memory.stat, events"] --> Q
    Q --> D["Décision :<br/>cache sain, pression réelle,<br/>fuite, limite trop basse"]
    style N fill:#e8f1fb,stroke:#1d4ed8
    style P fill:#e8f7f1,stroke:#047857
    style C fill:#fff7e8,stroke:#9a5b06
    style Q fill:#f3e8ff,stroke:#6b21a8
```

> ⚠️ **Les trois erreurs de débutant** :
> 1. croire que `free` bas = manque de RAM (regarder `MemAvailable` et PSI) ;
> 2. additionner les RSS de tous les processus pour dimensionner un serveur (utiliser PSS, `memory.current`, le working set) ;
> 3. confondre `VmSize` (virtuel) avec de la mémoire consommée.

---

## 🧠 Auto-évaluation du chapitre 0

1. Combien de pages de 4 Kio y a-t-il dans 1 Gio ? Et dans une THP de 2 Mio ?
2. Un processus réserve 2 Gio avec `mmap` sans toucher les pages. Que valent `VmSize`, `Rss` et `memory.current` ?
3. Pourquoi la somme des RSS des processus dépasse-t-elle souvent la RAM physique ?
4. Où est comptée une page `/dev/shm` mappée par trois conteneurs ? Qui paie ?
5. Que signifient `some` et `full` dans la PSI ?
6. Pourquoi `memory.current` n'est-il pas la somme des RSS des processus du cgroup ?

<details><summary>Réponses</summary>

1. 1 Gio = 262 144 pages de 4 Kio ; une THP de 2 Mio = 512 pages de 4 Kio.
2. `VmSize` augmente de 2 Gio ; `Rss` reste ≈ 0 ; `memory.current` ne bouge quasiment pas (juste quelques tables de pages).
3. Parce que les pages partagées (bibliothèques, page cache mappé, shmem, COW) sont comptées dans le RSS de **chaque** mappeur.
4. Dans le cgroup qui a **créé/alloué** les pages (premier écrivain), pas dans ceux qui les mappent. Les trois conteneurs voient ces pages dans leur RSS, mais un seul les paie.
5. `some` = au moins une tâche retardée par un manque de mémoire ; `full` = toutes les tâches non inactives retardées. Ce sont des pourcentages du temps, en moyennes 10/60/300 s plus un cumul `total`.
6. Parce que `memory.current` inclut le page cache (y compris shmem) et la mémoire noyau attribuée au cgroup, qui n'apparaissent pas dans le RSS des processus ; et il facture les pages shmem une seule fois, au créateur.
</details>

---

## ✅ Ce que tu sais faire maintenant

- [x] Convertir Kio/Mio/Gio et repérer les confusions binaires/décimales.
- [x] Expliquer le trajet adresse virtuelle → MMU/TLB → tables PGD–PTE → page physique.
- [x] Distinguer page, VMA, page fault mineur/majeur, COW.
- [x] Classer une page par type (anon, shmem, file, slab, huge) et dire si elle est récupérable.
- [x] Lire RSS, PSS, USS et expliquer pourquoi leur somme diffère.
- [x] Citer les quatre sources de vérité et les fichiers `memory.*` essentiels.

> **À retenir** : toute page a un **type**, un **propriétaire** et une **politique de reclaim**. Savoir répondre à ces trois questions, c'est déjà faire 80 % du diagnostic.

---

> [Index](README.md) · [Module 1 →](02-module-1-modele-memoire.md)
