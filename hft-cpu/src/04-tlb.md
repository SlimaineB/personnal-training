# Module 4 : TLB, pagination et huge pages

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un programme manipule des adresses virtuelles ; avant chaque accès, le processeur doit les traduire en adresses physiques. Cette indirection garantit l'isolation entre processus, les protections mémoire et le partage de pages, mais elle a un coût matériel. Le **TLB** (*Translation Lookaside Buffer*) est le cache des traductions récentes ; quand il manque, le **page walker** parcourt les tables de pages, et ce parcours s'ajoute en série à l'accès à la donnée. Sur un parcours aléatoire de plusieurs centaines de mégaoctets, les TLB misses peuvent dominer la latence. Ce chapitre décrit la mécanique, les ordres de grandeur et les compromis entre pages de 4 Kio, 2 Mio et 1 Gio.

## 2. L'intuition

> **À retenir** : la traduction d'adresse est un cache à part entière ; un TLB miss sur des tables froides peut coûter des centaines de cycles et se cumule avec le cache miss ; la portée dépend du nombre d'entrées et de la taille de page ; les pages géantes aident surtout les accès aléatoires sur de grandes structures ; pré-toucher, pré-mapper et éviter les modifications de mapping protègent la queue de latence ; et toute configuration THP/HugeTLB se mesure avec son lot de risques de compaction, de fragmentation et de shootdowns.

## 3. La construction mentale

![Traduction d'adresse, TLB, page walk et pages géantes](assets/diagrams/tlb-pagination.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **5.1 Pourquoi la pagination coûte**
- **5.2 TLB miss, page walk et shootdowns**
- **5.3 Pages géantes : THP, hugetlbfs et 1 Gio**
- **5.4 Diagnostic, mesure et méthode**

## 4. Le mécanisme réel

<!-- CONCEPT:tlb-pages-geantes -->

### 5.1 Pourquoi la pagination coûte

Les tables de pages forment un arbre en mémoire qui associe chaque page virtuelle à une page physique et à un ensemble de droits. Sur x86-64 classique, une adresse virtuelle de 48 bits utiles se décompose en quatre indices de 9 bits (**PML4/PGD**, **PUD**, **PMD**, **PTE**) et un offset de 12 bits pour une page de 4 Kio. Chaque table contient 512 entrées de 8 octets, soit exactement 4 Kio. Le registre `CR3` pointe vers la racine PML4 du processus courant. En mode **LA57** (5 niveaux), un niveau PML5 est ajouté au-dessus, ce qui allonge un page walk en cas de TLB miss.

Sans TLB, un accès à une page de 4 Kio nécessiterait quatre lectures de tables (chaque adresse de table suivante dépend de l'entrée précédente) plus la lecture de la donnée : jusqu'à cinq accès mémoire en série. Si les tables sont en DRAM à 100 ns, cela fait environ 400 ns de page walk plus 100 ns pour la donnée, soit 500 ns ou 1 500 cycles à 3 GHz pour un seul accès. C'est pour cela que le TLB existe et qu'un TLB miss sur des tables froides peut coûter plus cher qu'un cache miss ordinaire.

Décodons une adresse concrète, `0x00007f2a3c4d5e6f`. Les formules sont `(adresse >> 39) & 0x1ff` pour PML4, `(adresse >> 30) & 0x1ff` pour PUD, `(adresse >> 21) & 0x1ff` pour PMD, `(adresse >> 12) & 0x1ff` pour PTE et `adresse & 0xfff` pour l'offset. On obtient les indices PML4 = 254, PUD = 168, PMD = 482, PTE = 213 et un offset de `0xe6f` (3 695). Le parcours se lit : entrée 254 de la table racine → table PUD, entrée 168 → table PMD, entrée 482 → table PT, entrée 213 → cadre physique de la page, puis ajout de l'offset. Pour une page de 2 Mio, l'entrée PMD porte le bit `PS` et l'offset est sur 21 bits, soit `0x4d5e6f` : le PTE n'est pas lu. Pour une page de 1 Gio, l'entrée PUD est une feuille et l'offset porte sur 30 bits. Le page walk s'arrête donc un ou deux niveaux plus tôt, et une seule entrée TLB couvre 2 Mio ou 1 Gio.

Le **TLB** est lui-même hiérarchisé : un **L1 dTLB** de quelques dizaines d'entrées, très rapide, et un **STLB** (second-level TLB) de l'ordre de 1 500 à 2 000 entrées partagées entre chargements et stockages. Les CPU modernes ajoutent des *paging-structure caches* qui mémorisent les entrées intermédiaires (PML4, PUD, PMD) afin qu'un miss de TLB ne reparte pas toujours de la racine. La **portée du TLB** (*TLB reach*) est le produit du nombre d'entrées par la taille de page : avec 2 000 entrées de 4 Kio, on couvre environ 8 Mio ; avec des pages de 2 Mio, on couvre environ 4 Gio ; avec des pages de 1 Gio, plusieurs téraoctets (pour un petit nombre d'entrées dédiées aux grosses pages). Attention : ces valeurs sont des ordres de grandeur, les entrées disponibles par taille de page varient fortement selon Intel, AMD et la génération.

### 5.2 TLB miss, page walk et shootdowns

Quand une traduction manque, le matériel consulte d'abord les caches de structures de pages, puis lance le **page walker**. Le coût dépend de la localité des tables : quelques dizaines de cycles si elles sont chaudes en L1/L2, plusieurs dizaines à une centaine si elles sont en LLC, plusieurs centaines si elles sont en DRAM. Sur un accès aléatoire, ce coût s'ajoute à celui du cache miss sur la donnée : d'abord il faut connaître l'adresse physique, ensuite il faut aller chercher la donnée. Un buffer de 1 Gio en pages de 4 Kio contient 262 144 pages ; aucun TLB ne peut le couvrir, donc un parcours aléatoire paie un page walk presque à chaque pas. À l'inverse, un accès séquentiel bénéficie du préfetcheur de TLB et peut sembler insensible au phénomène : c'est pourquoi un benchmark séquentiel ne prouve rien sur le comportement en production.

Un **défaut de page** (*page fault*) est différent d'un TLB miss : il survient quand la page n'est pas mappée ou pas résidente. Le noyau résout le défaut, allouer un cadre physique pour une page anonyme, lire une page de fichier, copier une page en **COW** (*Copy-On-Write*) après un `fork`, puis l'instruction fautive est rejouée. Un défaut est **mineur** si la page est déjà en mémoire (page cache, page zéro, COW) et **majeur** s'il faut lire le stockage. Sur un chemin critique, tout défaut de page est une perturbation : sa résolution coûte au minimum des microsecondes, souvent davantage, et elle peut déclencher des allocations ou de la compaction. D'où les pré-touchers, les pools persistants et les mappings préétablis.

Les **TLB shootdowns** sont une autre source de pics. Modifier un mapping utilisé par d'autres cœurs (`munmap`, `mprotect`, `mremap`, `madvise(MADV_DONTNEED)`, changement de protection) oblige le noyau à invalider les traductions correspondantes sur tous les cœurs qui partagent ce `mm`. Il envoie des **IPI** (*Inter-Processor Interrupts*) : les cœurs cibles sont interrompus, exécutent un court gestionnaire, invalident et acquittent, puis reprennent. Même un cœur « isolé » reçoit ces IPI : l'isolation de l'ordonnanceur n'empêche pas les interruptions de cohérence. Un allocateur qui rend de grandes zones au système ou un `fork` dans un autre thread peut déclencher des rafales de shootdowns corrélées sur tous les threads. En HFT, on pré-mappe, on pré-touche, on garde les pools vivants et on évite les opérations de mappage pendant l'exécution critique ; on peut aussi séparer les composants qui modifient fréquemment leurs mappings dans d'autres processus.

Le **PCID** (*Process-Context Identifier*) permet au TLB de conserver les traductions de plusieurs processus et d'éviter un vidage complet à chaque changement de contexte ; **INVPCID** permet des invalidations ciblées. C'est une des raisons pour lesquelles les mitigations de type KPTI coûtent moins cher sur les processeurs modernes que sur les premiers. Vérifiez la présence de `pcid` dans `/proc/cpuinfo` et l'état des mitigations dans `/sys/devices/system/cpu/vulnerabilities/`.

### 5.3 Pages géantes : THP, hugetlbfs et 1 Gio

Linux propose deux familles de pages géantes. Les **THP** (*Transparent Huge Pages*) laissent le noyau regrouper automatiquement des pages de 4 Kio en blocs de 2 Mio. Le mode global se lit dans `/sys/kernel/mm/transparent_hugepage/enabled` : `always` (allocation transparente, thread `khugepaged` qui replie les régions existantes), `madvise` (seules les zones marquées `MADV_HUGEPAGE` sont éligibles) ou `never`. Le réglage de **défragmentation** (`defrag`) contrôle les tentatives de **compaction** pour créer des blocs contigus ; l'option `defer` limite les compactations synchrones mais laisse `khugepaged` agir en arrière-plan. Les THP sont pratiques, mais elles introduisent de la variabilité : une allocation de 2 Mio peut déclencher une compaction et bloquer, et `khugepaged` peut provoquer des pauses aléatoires. Un système HFT préfère souvent `madvise` avec des zones explicitement marquées et pré-touchées, ou `never` si les pages géantes sont gérées manuellement.

Les pages **HugeTLB / hugetlbfs** sont réservées explicitement dans un pool noyau (`vm.nr_hugepages`, `HugePages_Total` et `HugePages_Free` dans `/proc/meminfo`, `HugePages_Free` par nœud dans `numactl -H`). On les mappe via `mmap(..., MAP_HUGETLB | MAP_HUGE_2MB)` ou via un montage `hugetlbfs`. Avantages : pas de compaction à la demande, pages préexistantes, placement NUMA contrôlable, latence plus prévisible. Inconvénients : dimensionnement statique, risque d'épuisement du pool, gestion manuelle, fragmentation si le pool est mal réparti entre nœuds. Les pages de **1 Gio** (`MAP_HUGE_1GB`) exigent un support matériel (`pdpe1gb` dans les flags CPU) et une réservation très tôt au démarrage, car obtenir un bloc contigu d'un gigaoctet après une longue uptime est difficile.

Le choix dépend du motif d'accès. Sur un accès purement séquentiel déjà bien préfetcheur, une page géante n'apporte presque rien ; sur des accès aléatoires dans des structures de plusieurs centaines de mégaoctets, elle réduit fortement les TLB misses et les page walks. Elle ne remplace ni un pré-toucher, ni un `mlock`, ni un placement NUMA correct, et elle peut augmenter le coût de certaines opérations (allocation, fork, comptabilité mémoire). Mesurez avec et sans, sur votre motif réel, en regardant à la fois la latence médiane, la queue et la consommation mémoire.

### 5.4 Diagnostic, mesure et méthode

Les sources d'information sont réparties entre le noyau et `perf`. `/proc/<pid>/smaps_rollup` résume les tailles résidentes, les pages anonymes et les éventuelles pages géantes d'un processus ; `/proc/<pid>/numa_maps` détaille par VMA la politique et le nombre de pages par nœud ; `/proc/meminfo` montre `AnonHugePages`, `ShmemHugePages`, `HugePages_Total/Free`. `/proc/vmstat` expose `thp_fault_alloc`, `thp_collapse_alloc`, `compact_stall`, `compact_fail` ; une valeur élevée de `compact_stall` signale des allocations qui attendent une compaction. Côté compteurs matériels, `dTLB-loads`, `dTLB-load-misses`, `dTLB-store-misses`, `page-faults` et `dtlb_load_misses.walk_active` (selon CPU) orientent le diagnostic.

```bash
grep -E 'AnonHugePages|HugePages|Hugepagesize' /proc/meminfo
cat /sys/kernel/mm/transparent_hugepage/enabled
cat /sys/kernel/mm/transparent_hugepage/defrag
cat /proc/<pid>/smaps_rollup | grep -E 'VmRSS|AnonHuge|Hugetlb'
perf stat -e dTLB-loads,dTLB-load-misses,page-faults,\
stalled-cycles-backend taskset -c 4 ./bench
```

Méthode en quatre étapes : (1) identifier le motif, taille de travail, accès aléatoire ou séquentiel, partage entre threads ; (2) mesurer `dTLB-load-misses` et `page-faults` en régime établi, après warm-up ; (3) corriger d'abord les défauts et le placement (pré-toucher, pools, NUMA), puis tester les pages géantes avec la même charge ; (4) vérifier que le gain se voit dans le temps par événement et dans la queue, pas seulement dans un compteur. Le TP 3 compare précisément les régimes 4 Kio, 2 Mio et 1 Gio.

Pièges fréquents : confondre TLB miss et page fault ; croire qu'une page géante supprime les défauts ou accélère un balayage séquentiel ; activer `always` sur une machine chargée et découvrir des pauses de compaction ; oublier de dimensionner le pool HugeTLB par nœud NUMA ; utiliser `madvise` sur une zone non alignée ou déjà peuplée ; mesurer sans warm-up et attribuer au TLB le coût des premiers défauts ; ou déclencher des shootdowns avec des `munmap`/`madvise` répétés dans un autre thread du même processus. Enfin, gardez à l'esprit que les entrées TLB et les paging-structure caches sont des caches : un changement de processus, un `fork` ou une saturation de la LLC par un autre thread peut les faire évincer, ce qui réintroduit des page walks sans qu'aucun paramètre n'ait changé.

## 5. L'application

**Objectifs du chapitre**

- Décrire la traduction d'adresse virtuelle → physique sur x86-64 : niveaux de tables, rôles de chaque niveau, rôle du TLB et du *page walker*.
- Calculer et interpréter la portée du TLB (*TLB reach*) et les coûts d'un TLB miss.
- Choisir entre pages de 4 Ko, 2 Mo (THP ou hugetlbfs) et 1 Go selon l'usage, mesurer leur effet.
- Éviter les pièges : compaction/khugepaged, fragmentation, épuisement du pool, shootdowns TLB, fork/COW, politiques NUMA.
- Diagnostiquer un coût de pagination avec `perf` et `smaps_rollup`.

**Mise en pratique guidée**

- **4.6 TP 3 : TLB : 4 Ko, 2 Mo et 1 Go** — mesurer l'effet des pages géantes sur un parcours aléatoire en mémoire, puis vérifier la répartition NUMA.
  - Étapes : Programme complet prêt à copier

## 6. La vérification

1. Pourquoi un TLB miss sur un gros parcours aléatoire coûte-t-il plus qu'un simple accès cache manqué ?
2. Qu'est-ce qu'un TLB shootdown et comment un HFT peut-il en provoquer involontairement ?
3. Quelle est la différence pratique entre THP et hugetlbfs en termes de latence et de prévisibilité ?
4. Pourquoi une page géante allouée sur le mauvais nœud NUMA peut-elle être contre-productive ?
5. Que fait `MADV_COLLAPSE` et pourquoi ne faut-il pas l'appeler sur le chemin critique ?
6. Comment vérifier qu'une région utilise réellement des pages géantes ?

<details>
<summary>Réponses</summary>

1. Parce qu'avant de charger la donnée, le CPU doit parcourir les niveaux de tables de pages pour retrouver la traduction :
    - Si les tables ne sont pas en cache, ces accès s'ajoutent en série au chargement de la donnée.

2. Une invalidation de traduction sur tous les cœurs (IPI) déclenchée par une modification de tables de pages (`munmap`, `mprotect`, `mremap`, changement de mapping)
    - Elle peut venir d'allocations/libérations, de forks, de protections modifiées ou d'appels `madvise`/`mprotect` dans le hot path.

3. THP est automatique/transparent mais peut dépendre de la compaction, de khugepaged et de la fragmentation, ce qui crée de la variabilité :
    - Hugetlbfs utilise un pool pré-réservé, plus déterministe mais à dimensionner et à gérer (épuisement, NUMA, overcommit).

4. Parce que la page géante ne réduit pas la latence NUMA : un accès distant sur une page de 2 Mo reste distant, avec en plus une granularité de migration/allocation grossière et un risque de monopoliser de la mémoire distante.

5. Il demande au noyau de replier immédiatement une région en huge page, ce qui peut coûter cher (copie, compaction) :
    - À faire au démarrage ou hors chemin critique.

6. En lisant `smaps_rollup` (`AnonHugePages`, `HugetlbPages`), `/proc/meminfo`, les compteurs `perf` de TLB/page walks et les statistiques `vmstat` (`thp_*`).


> **À retenir**
> - Le TLB est un cache de traductions ; sa portée en 4 Ko est petite (quelques Mo), d'où l'intérêt des **pages de 2 Mo et 1 Go**.
> - Un **TLB miss** ajoute un page walk en série, potentiellement des centaines de cycles ; un **shootdown** ajoute des IPI sur d'autres cœurs.
> - **Pré-réservez, pré-touchez, mlockez** ; évitez les changements de mapping et les cycles allocation/libération sur le hot path.
> - **Mesurez** avec `perf` et `smaps_rollup` : le nom des compteurs et les tailles de TLB varient selon le CPU.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Décrire la traduction d'adresse virtuelle → physique sur x86-64 : niveaux de tables, rôles de chaque niveau, rôle du TLB et du *page walker*.
> - Calculer et interpréter la portée du TLB (*TLB reach*) et les coûts d'un TLB miss.
> - Choisir entre pages de 4 Ko, 2 Mo (THP ou hugetlbfs) et 1 Go selon l'usage, mesurer leur effet.
> - Éviter les pièges : compaction/khugepaged, fragmentation, épuisement du pool, shootdowns TLB, fork/COW, politiques NUMA.
> - Diagnostiquer un coût de pagination avec `perf` et `smaps_rollup`.

**Durée** : 4 h · **Prérequis** : Modules 1-3 · **TP associé** : TP 3.

## 4.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module réutilise la notion de cycle, de ligne de cache et de cache miss (chapitre **Préliminaires**, P.1, P.7 et P.8). Voici les termes de pagination employés ensuite, définis avant usage.

| Terme | Définition simple |
|---|---|
| **MMU** (*Memory Management Unit*) | unité matérielle du cœur qui traduit chaque adresse virtuelle en adresse physique et vérifie les droits (lecture, écriture, exécution). |
| **Adresse virtuelle / physique** | l'adresse que voit le programme (espace propre à chaque processus) ; l'adresse réelle de la case mémoire, choisie par le noyau. Le CPU ne lit la mémoire qu'après traduction. |
| **Table de pages** | structure en arbre, en mémoire, qui associe à chaque page virtuelle une page physique et des droits. Chaque entrée mesure 8 octets ; une table remplit 4 Kio (512 entrées). |
| **Niveaux** | sur x86-64 : PML4/PGD (racine, pointée par `CR3`), PUD, PMD, PTE (feuille). Chaque niveau ajoute un index de 9 bits. |
| **Page walker** | automate matériel qui parcourt les niveaux de tables quand le TLB ne connaît pas la traduction. |
| **TLB** (*Translation Lookaside Buffer*) | cache matériel des traductions récentes, organisé en L1 dTLB et TLB de second niveau (STLB). |
| **TLB reach** | quantité de mémoire couverte par le TLB : nombre d'entrées × taille de page. C'est la métrique qui explique l'intérêt des pages géantes. |
| **Page fault** | exception levée quand la page demandée n'est pas mappée ou pas résidente. Le noyau la résout (allocation, lecture de fichier, COW), puis l'instruction fautive est rejouée. |
| **Fault mineur / majeur** | mineur : la page est déjà en mémoire (page cache, zéro, COW) et il suffit de créer le mapping ; majeur : il faut lire le stockage (disque ou fichier non caché). |
| **THP** (*Transparent Huge Pages*) | pages de 2 Mo gérées automatiquement par le noyau (`always`, `madvise`, `never`), avec compaction et thread `khugepaged`. |
| **hugetlbfs / pool HugeTLB** | pages géantes (2 Mo ou 1 Go) réservées à l'avance dans un pool visible dans `/proc/meminfo`, mappées explicitement (`MAP_HUGETLB`). |
| **PCID / INVPCID** | identifiant de processus dans le TLB / instruction d'invalidation ciblée : évite de vider tout le TLB à chaque changement de contexte. |
| **TLB shootdown** | invalidation d'une traduction sur tous les cœurs qui partagent le même espace mémoire, envoyée par IPI (*inter-processor interrupt*). |
| **COW** (*Copy-On-Write*) | après un `fork`, les pages sont partagées en lecture ; la première écriture déclenche un fault et une copie privée. |

**Pourquoi ce module compte.** Une adresse virtuelle n'est pas une adresse physique : avant de lire un octet, le cœur doit obtenir sa traduction. Si elle est dans le TLB, la traduction coûte presque rien (quelques cycles, en parallèle de l'accès L1). Si elle manque, le page walker fait plusieurs lectures en série avant même de savoir où chercher la donnée. Un buffer de 1 Go en pages de 4 Ko contient 262 144 pages : aucun TLB ne peut le couvrir, donc un parcours aléatoire paie un page walk presque à chaque accès. En HFT, cela se traduit directement en dizaines ou centaines de nanosecondes ajoutées à la latence de queue, d'où les pages géantes et la préparation des mappings hors hot path.

La mémoire virtuelle est une indirection : un programme manipule des **adresses virtuelles**, et le processeur les traduit en adresses physiques grâce aux **tables de pages**. Cette indirection permet l'isolation entre processus, la protection mémoire, la pagination et le partage de pages. Sur x86-64, la traduction traverse généralement quatre niveaux (PML4, PUD, PMD, PTE), voire cinq avec LA57 ; chaque niveau ajoute une lecture mémoire si la traduction n'est pas déjà en cache.

Le **TLB** est le cache des traductions. Quand il manque, le **page walker** parcourt les tables : quelques dizaines de cycles si les tables sont chaudes en cache, plusieurs centaines si elles sont en DRAM. Un accès aléatoire peut donc payer deux fois : un TLB miss pour trouver l'adresse physique, puis un cache miss pour lire la donnée. C'est la raison d'être des **pages géantes** : une page de 2 Mo ou 1 Go couvre beaucoup plus d'espace avec une seule entrée TLB et raccourcit le page walk.

Les pages ont aussi un coût de gestion. Un **page fault** crée le mapping ou charge la page ; un `fork` peut utiliser le **COW** ; modifier un mapping partagé déclenche des **TLB shootdowns** sur les autres cœurs, qui reçoivent des interruptions. Les pages transparentes (THP) et les pages réservées (hugetlbfs) ont des compromis différents : THP est automatique mais peut compacter et créer des pauses, hugetlbfs est prévisible mais statique et doit être dimensionné par nœud NUMA. Comprendre ces mécanismes évite de voir les huge pages comme un simple « bouton magique ».

## 4.1 Pourquoi la pagination coûte

Chaque accès mémoire dans un programme utilise une **adresse virtuelle**. Le CPU doit la traduire en adresse physique (ou en adresse de machine physique) avant de lire le cache ou la DRAM. La traduction se fait grâce aux **tables de pages**, maintenues par le noyau, et accélérée par un cache matériel : le **TLB** (*Translation Lookaside Buffer*).

### Mécanisme pas à pas : de l'adresse virtuelle à la donnée

Prenons une instruction `mov rax, [rbx]` où `rbx` contient `0x00007f2a3c4d5e6f`. Voici ce qui se passe dans l'ordre :

1. **Calcul de l'adresse virtuelle** : l'unité d'adresse additionne base et déplacement et obtient l'adresse virtuelle `0x00007f2a3c4d5e6f`.
2. **Consultation du TLB** : la MMU découpe l'adresse en indices (PML4, PUD, PMD, PTE, offset). Le TLB est indexé par la partie virtuelle de la page ; si une entrée valide correspond et que les droits autorisent l'accès, la MMU obtient immédiatement l'adresse physique. C'est un **TLB hit**, coût typique de quelques cycles, souvent recouvert par la latence de l'accès L1.
3. **TLB miss et page walk** : si aucune entrée ne correspond, le page walker part du registre `CR3` (adresse physique de la racine PML4 du processus). Il lit l'entrée PML4, en extrait l'adresse de la table PUD, lit l'entrée PUD, puis le PMD, puis le PTE. Chaque lecture peut elle-même manquer le cache ; le matériel consulte d'abord les *paging-structure caches* qui gardent les entrées intermédiaires récentes. Si un niveau n'est pas présent, le CPU lève un **page fault** avant d'avoir trouvé une page physique.
4. **Résolution éventuelle du page fault** : le noyau examine la `VMA` (région virtuelle) et la cause. Pour une page anonyme jamais touchée, il alloue un cadre physique, met le PTE à jour et revient ; pour une page de fichier absente, il la lit depuis le page cache ou le stockage ; pour une écriture sur une page COW, il copie la page. Au retour, l'instruction `mov` est rejouée.
5. **Remplissage du TLB** : le matériel installe la traduction dans le L1 dTLB et/ou le STLB (avec le PCID courant), puis l'accès à la donnée suit : L1, L2, L3, DRAM selon les caches.
6. **Accès à la donnée** : l'adresse physique obtenue sert à interroger les caches et la DRAM. Un TLB miss et un cache miss peuvent donc s'additionner en série : d'abord le temps de connaître l'adresse physique, ensuite le temps d'aller chercher la donnée.

**Exemple chiffré.** Supposons un page walk à 4 niveaux dont les tables sont toutes en DRAM. Chaque lecture est dépendante de la précédente (on ne connaît l'adresse de la table suivante qu'après avoir lu l'entrée courante). Si une lecture DRAM coûte 100 ns, le page walk coûte environ 4 × 100 = **400 ns**, auxquelles s'ajoute la lecture de la donnée elle-même, disons 100 ns : **500 ns au total**, soit environ **1 500 cycles à 3 GHz**, pour un seul accès mémoire. Si les tables sont chaudes dans les caches (cas courant après un peu d'activité), le même walk tombe à quelques dizaines de cycles. C'est pourquoi la localité des tables et le fait que le processus soit multi-thread (plusieurs `mm`, donc plus de pression sur les tables et le TLB) changent beaucoup le coût. En pratique on ne paie pas 400 ns à chaque accès : le TLB et les paging-structure caches amortissent la majorité, et le préfetcheur de TLB anticipe les pages séquentielles. Le coût réapparaît sur les **accès aléatoires** qui dépassent la portée du TLB.

**Erreur fréquente** : croire qu'une page géante supprime tous les défauts de page ou accélère un accès purement séquentiel déjà bien préfetche. Elle réduit surtout les TLB misses et les page walks ; elle ne remplace ni un pré-touch, ni un `mlock`, ni un placement NUMA correct. **Lien HFT** : le gain est concentré sur les structures parcourues au hasard (carnets, tables de hachage, fichiers de market data) dont la taille dépasse quelques mégaoctets ; mesurez avec le motif d'accès réel de votre stratégie.

Sans TLB, chaque accès mémoire coûterait plusieurs accès mémoire supplémentaires pour lire les tables de pages : c'est prohibitif. Le TLB stocke les traductions récentes ; quand une traduction manque, le **page walker** matériel parcourt les niveaux de tables (4 ou 5 sur x86-64) jusqu'à la feuille, et remplit le TLB (sauf si la page est absente). Un *page walk* coûte typiquement **plusieurs dizaines de cycles si les tables sont en cache, plusieurs centaines si elles sont en DRAM**. Sur le chemin critique, un TLB miss peut coûter plus cher qu'un accès cache raté.

Le TLB est organisé lui aussi en niveaux et en ensembles. Sur un cœur moderne, on trouve un L1 dTLB de quelques dizaines d'entrées, plus rapide, et un TLB de second niveau (STLB) de l'ordre de 1 500 à 2 000 entrées, partagé entre les chargements et les stockages. Le L1 dTLB ne couvre que les pages les plus récemment utilisées ; quand il manque, la requête consulte les *paging-structure caches* qui mémorisent les tables intermédiaires (PML4, PDPTE, PDE) avant de lancer un page walk complet. Ce détail est important : un miss de TLB sur une adresse dont les tables intermédiaires sont déjà en cache peut coûter quelques dizaines de cycles, alors qu'un miss dont les tables sont froides peut coûter plusieurs centaines de cycles, car le page walker doit lui-même lire la mémoire à chaque niveau. Sur un accès aléatoire, ces deux coûts se cumulent : la traduction manque, puis l'accès à la donnée manque aussi dans les caches. C'est pour cela que les pages géantes ont un effet multiplicatif sur les parcours aléatoires : elles réduisent le nombre de traductions nécessaires et, par ricochet, le nombre de page walks. À l'inverse, un accès séquentiel bénéficie du préfetcheur de TLB qui détecte les pages adjacentes et les charge à l'avance, ce qui explique pourquoi un benchmark séquentiel peut sembler insensible aux TLB alors qu'un accès aléatoire sur le même volume souffre fortement. Mesurez donc avec un motif d'accès représentatif, pas seulement avec un balayage linéaire.

Les pages sont la granularité de gestion mémoire du noyau. La taille standard x86-64 est **4 Ko**. Une page de 4 Ko signifie que 64 lignes de cache y tiennent (64 × 64 octets). Une région de 1 Go représente **262 144 pages de 4 Ko** : le TLB, qui a de l'ordre de 1 500 à 2 000 entrées de second niveau, ne peut pas couvrir plus de quelques Mo à 8-16 Mo dans ce mode. D'où l'intérêt des pages géantes.

## 4.2 Les niveaux des tables de pages

Sur x86-64 à 4 niveaux (48 bits d'adresses virtuelles utiles), une adresse virtuelle est découpée en :

```text
[ bits 47..39 | bits 38..30 | bits 29..21 | bits 20..12 | bits 11..0 ]
     PGD/PML4      PUD          PMD          PTE          offset
       9 bits       9 bits       9 bits       9 bits       12 bits
```

- **PGD/PML4** : racine des tables de pages, pointée par le registre `CR3` du processus.
- **PUD** : niveau intermédiaire supérieur.
- **PMD** : niveau intermédiaire moyen. Une entrée PMD peut pointer vers une table de pages (PTE) ou décrire directement une **page géante de 2 Mo** (si le bit PS est actif).
- **PTE** : décrit une page de 4 Ko avec ses droits et son adresse physique.
- **Offset** : 12 bits pour 4 Ko.

Avec **5 niveaux** (LA57, bits 56..0), un niveau supplémentaire (PML5) est ajouté au-dessus de PML4. Les systèmes modernes peuvent l'activer ("la57") pour dépasser 128 To d'espace virtuel ; cela ajoute un niveau de parcours en cas de TLB miss. Vérifiez `lscpu | grep la57` et `/proc/cpuinfo` ; pour les applications HFT, l'espace virtuel est rarement le facteur limitant, mais le coût d'un page walk à 5 niveaux est un argument de plus pour éviter les TLB misses.

Un exemple de traduction permet de fixer les ordres de grandeur. Soit une adresse virtuelle `0x00007f2a3c4d5e6f`. En 4 niveaux, l'index PML4 est obtenu par `(adresse >> 39) & 0x1ff`, l'index PDPT par `(adresse >> 30) & 0x1ff`, l'index PD par `(adresse >> 21) & 0x1ff`, l'index PT par `(adresse >> 12) & 0x1ff`, et l'offset par `adresse & 0xfff`. Le registre `CR3` pointe vers la table PML4 du processus ; chaque table contient 512 entrées de 8 octets, soit 4 Ko. Pour une page de 4 Ko, il faut donc lire quatre entrées (PML4, PDPTE, PDE, PTE) avant de connaître l'adresse physique, puis lire la donnée : sans TLB ni caches de tables, un accès peut nécessiter jusqu'à cinq accès mémoire. Une entrée PML4 couvre 512 × 512 × 512 × 4 Ko = 512 Go d'espace virtuel avec des pages de 4 Ko ; une table PML4 complète (512 entrées) couvre donc 512 × 512 Go = 256 To. Si une entrée PDE a le bit `PS` activé pour une page de 2 Mo, le niveau PTE n'est pas lu et l'offset utilise 21 bits ; le page walk s'arrête un niveau plus tôt, et une seule entrée TLB couvre alors 2 Mo. Pour une page de 1 Go, l'entrée PUD (PDPTE) a le bit `PS` et l'offset utilise 30 bits : le page walk s'arrête au niveau PUD sans lire le PD ni le PT, et la couverture par entrée TLB devient énorme. Le revers est la granularité : allouer une page de 1 Go exige 1 Go de mémoire physique contiguë, ce qui est difficile à obtenir après un démarrage prolongé sans réservation préalable.

**Décodage chiffré de l'adresse `0x00007f2a3c4d5e6f`.** Appliquons les formules du paragraphe précédent pour vérifier qu'on sait lire une adresse de bout en bout :

| Champ | Extraction | Valeur (hex) | Valeur (déc.) | Rôle |
|---|---|---:|---:|---|
| PML4 | `(addr >> 39) & 0x1ff` | `0xfe` | 254 | entrée dans la table racine pointée par `CR3` |
| PUD | `(addr >> 30) & 0x1ff` | `0xa8` | 168 | entrée dans la table PUD désignée par le PML4 |
| PMD | `(addr >> 21) & 0x1ff` | `0x1e2` | 482 | entrée dans la table PMD (feuille si page de 2 Mo) |
| PTE | `(addr >> 12) & 0x1ff` | `0xd5` | 213 | entrée de la table PT qui porte la page de 4 Ko |
| Offset | `addr & 0xfff` | `0xe6f` | 3 695 | décalage dans la page de 4 096 octets |

Le parcours se lit donc : lire l'entrée 254 de la table PML4 → elle donne l'adresse de la table contenant l'entrée 168 → cette entrée PUD donne la table dont l'entrée 482 est un PMD → lire le PMD 482 pour obtenir la table PT → lire le PTE 213 pour obtenir le cadre physique de la page → ajouter l'offset `0xe6f` pour obtenir l'octet exact. Pour une page de 2 Mo, le PMD 482 porterait directement le bit `PS` et l'offset serait les 21 bits bas, soit `0x4d5e6f` ; le PTE ne serait pas lu. Pour une page de 1 Go, l'entrée PUD `0xa8` serait une feuille et l'offset serait les 30 bits bas. Remarquez que chaque table ne contient que 512 entrées de 8 octets : c'est pourquoi une table de 4 Kio est exactement une page, et pourquoi le format est un arbre à quatre branches de 9 bits plus 12 bits d'offset (48 bits utiles).

**Grandes pages** :

| Taille | Niveau de feuille | Couverture par entrée TLB (ordre de grandeur) | Usage typique |
|---|---|---|---|
| 4 Ko | PTE | 4 Ko | Mémoire générale, petites allocations, pages partagées, fichiers |
| 2 Mo | PMD | 2 Mo | Grosses structures, parseurs, buffers, tas, piles de threads |
| 1 Go | PUD | 1 Go | Très gros buffers, mémoire partagée massive, bases en mémoire |

**Portée du TLB** : si le TLB de second niveau a ~2 000 entrées, la portée est d'environ **8 Mo en pages de 4 Ko**, mais de &#8776; **4 Go en pages de 2 Mo** (2 000 × 2 Mo), et de plusieurs To en pages de 1 Go (les entrées pour 1 Go sont moins nombreuses, par exemple ~16-64 selon CPU, mais chaque entrée couvre 1 Go). Attention : ces valeurs sont des ordres de grandeur, les TLB L1/L2 et les entrées pour pages géantes varient fortement selon Intel/AMD et la génération. Mesurez sur votre CPU.

**Portée réelle** : mélanger L1 dTLB (64 entrées), STLB (entrées partagées) et grosses pages. Un mélange de données chaudes (4 Ko) et de gros buffers (2 Mo) donne des régimes différents qu'un simple calcul ne remplace pas.

## 4.3 TLB miss, page walk et shootdowns

**TLB miss** : le CPU tente de trouver la traduction dans les caches de tables de pages (paging-structure caches) puis lance le page walker. Coût observé selon la localité des tables :

- Tables de pages chaudes dans L1/L2 : dizaines de cycles.
- Tables en L3 : plusieurs dizaines à ~100 cycles.
- Tables en DRAM : centaines de cycles.

Le coût ne se limite pas à l'accès : sur un accès aléatoire en DRAM, un TLB miss ajoute un ou plusieurs accès mémoire **en série** avant l'accès aux données. C'est pour cela qu'un parcours aléatoire sur un gros tableau souffre à la fois des cache misses et des TLB misses ; les pages géantes suppriment le second étage.

**TLB shootdowns** : modifier une table de pages qui est utilisée par un autre cœur (par exemple `munmap`, `mprotect`, `mremap`, `madvise` qui change le placement, changement de protection) nécessite d'invalider les entrées TLB correspondantes sur tous les cœurs concernés. Le noyau envoie des **IPI** (*Inter-Processor Interrupts*) aux cœurs qui ont le mm actif, ce qui provoque des interruptions et de la latence sur ces cœurs. En HFT :

- Évitez les `munmap`/`mprotect`/`mremap` sur des régions utilisées par des cœurs isolés en cours de fonctionnement.
- Pré-mappez et pré-touchez les régions ; utilisez des pools persistants plutôt que des allocations libérées/réallouées.
- Attention aux allocations de tas qui appellent `mmap`/`munmap` (grandes tailles, changement de seuil) : un allocateur qui rend des pages au système peut déclencher des shootdowns.
- Pour un processus mono-thread ou quand le mm n'est pas partagé, les shootdowns sont moins fréquents ; le noyau utilise des optimisations (`lazy TLB`, `tlb_flush_pending`) mais ne comptez pas sur elles sur un serveur multi-threads.

Le coût d'un shootdown ne se limite pas à l'invalidation elle-même. Le cœur qui modifie le mapping doit envoyer une IPI à chaque cœur qui exécute le même `mm`, attendre que ces cœurs aient désactivé les interruptions, invalidé l'entrée et acquitté, puis reprendre son travail. Le cœur cible voit son flux interrompu et exécute un gestionnaire court mais non nul ; s'il est en train de traiter un événement critique, la latence de cet événement augmente de quelques centaines de nanosecondes à quelques microsecondes selon la plateforme et la charge. Si les cœurs cibles sont isolés et hors ligne du point de vue de l'ordonnanceur, l'IPI arrive quand même : l'isolation n'empêche pas les interruptions de cohérence. Sur un processus qui alloue et libère de grands buffers en continu, les `munmap` et les retours de pages au système peuvent déclencher des shootdowns en rafale, produisant des pics corrélés sur tous les threads partageant le `mm`. Pour éviter cela, pré-mappez les régions, gardez les pools vivants, évitez les `madvise(MADV_DONTNEED)` sur les buffers critiques et séparez les processus si un composant doit modifier des mappings fréquemment. Vérifiez les shootdowns avec les tracepoints noyau (`tlb_flush`, `ipi_entry`, `ipi_exit` selon le noyau) et les compteurs de `perf` ; une augmentation soudaine du nombre d'IPI sur un cœur isolé est souvent le symptôme d'une allocation ou d'un `fork` dans un autre thread du même processus.

**PCID** (*Process-Context Identifier*) permet de conserver les entrées TLB d'un processus lors d'un basculement de contexte au lieu de tout vider ; **INVPCID** permet des invalidations ciblées. C'est une des raisons pour lesquelles KPTI (isolation des tables noyau/utilisateur) coûte moins sur les CPU modernes. Vérifiez `grep -o pcid /proc/cpuinfo | head` et l'état des mitigations.

## 4.4 Pages géantes : THP, hugetlbfs, 1 Go

Linux propose deux familles :

1. **Transparent Huge Pages (THP)** : le noyau tente automatiquement de regrouper des pages de 4 Ko en pages de 2 Mo. Modes globaux :
   - `always` : allocation transparente ; khugepaged replie des régions existantes ; compaction possible.
   - `madvise` : seules les régions marquées `MADV_HUGEPAGE` (ou alignées et adaptées) sont éligibles.
   - `never` : désactivé.
   `/sys/kernel/mm/transparent_hugepage/enabled` et `defrag` (`always`, `madvise`, `defer`, `defer+madvise`, `never`). `khugepaged` est un thread de fond qui scanne et replie les pages ; il peut créer des pauses et de la compaction mémoire.
2. **Huge TLB / hugetlbfs** : pages géantes **réservées explicitement** dans un pool noyau (`vm.nr_hugepages`, `vm.nr_overcommit_hugepages`, `HugePages_Total/Free`) et mappées via `mmap(..., MAP_HUGETLB | MAP_HUGE_2MB ...)` ou hugetlbfs. Avantage : pas de compaction à la demande, pages préexistantes, placement NUMA contrôlable. Inconvénient : dimensionnement statique/overcommit, épuisement du pool, fragmentation, gestion plus manuelle.

**THP : pièges de latence.** Un `MADV_HUGEPAGE` au démarrage ne garantit pas que la page sera allouée en 2 Mo si la mémoire est fragmentée ou sous pression : le noyau peut tenter une **compaction** pour créer un bloc contigu, ce qui coûte du temps et peut bloquer. `khugepaged` peut promouvoir des pages plus tard et générer des pauses. `always` + `defrag=madvise` (mode courant) limite les risques mais réintroduit de la variabilité. Pour un système HFT, on préfère souvent :

- démarrer avec une **faible fragmentation** (pas de mémoire anormalement saturée) et dimensionner les pools ;
- réserver les pages géantes au boot (`nr_hugepages`), les pré-toucher et les mlocker ;
- éviter les cycles d'allocation/libération dans le hot path ;
- mesurer `compact_stall`, `thp_fault_alloc`, `thp_collapse_alloc` dans `/proc/vmstat`.

**Pages de 1 Go** (`MAP_HUGE_1GB`) : réservées via le pool (ou au boot), nécessitent un support CPU (`pdpe1gb` dans `/proc/cpuinfo`) et un noyau configuré (`CONFIG_HUGETLB_PAGE`), et une mémoire physiquement contiguë d'un Go. Elles éliminent quasi entièrement le TLB miss pour un très gros buffer, au prix d'une allocation grossière (1 Go minimum) et d'un pool à dimensionner. Utiles pour les buffers de market data en cache, pas pour de petits objets.

La différence de comportement entre THP et hugetlbfs vient du moment où l'allocation a lieu et de qui la contrôle. En THP, le défaut de page sur une région marquée est traité par le noyau au fil de l'eau : il cherche un bloc de 2 Mo libre ou tente d'en créer un par compaction (*compaction* déplace des pages existantes pour former un bloc contigu), ce qui peut prendre du temps et créer une latence imprévisible au moment du premier accès. En parallèle, `khugepaged` scanne périodiquement les régions éligibles et tente de replier des pages de 4 Ko en une page de 2 Mo ; ce thread de fond peut consommer du CPU et générer des copies, et son activité dépend de la fragmentation et des réglages. Avec hugetlbfs, les pages de 2 Mo sont réservées à l'avance dans le pool global ; un `mmap` échoue ou réussit immédiatement selon la disponibilité, et le premier accès ne déclenche pas de compaction. En revanche, le pool est statique : s'il est mal dimensionné, l'application manque de mémoire alors que la RAM système est libre, et les pages libérées ne sont pas immédiatement réutilisables pour d'autres tailles. En production, on réserve le pool au démarrage, on le répartit par nœud NUMA et on le surveille (`HugePages_Free`, `nr_overcommit_hugepages`). Si vous utilisez THP, restez en mode `madvise` avec `MADV_HUGEPAGE` sur les régions réellement bénéficiaires, évitez `always` sur toute la mémoire et pré-touchez avant la phase critique.

**Huge pages et NUMA** : les pages géantes doivent être allouées sur le bon nœud. Le pool global peut être réparti entre nœuds (`/sys/devices/system/node/node*/hugepages/`), et les politiques de mémoire (`mbind`, `set_mempolicy`, Module 5) s'appliquent à l'allocation. Vérifiez `numastat -m` pour la répartition des HugePages par nœud : une page géante sur le mauvais nœud coûte plus cher qu'une petite page locale.

**Fork, COW et mlock** : un fork du processus peut transformer des pages privées en copies sur écriture (COW), provoquer des défauts de page et dupliquer les mappings ; en HFT, on évite `fork` après le démarrage (y compris pour les workers/relais). `mlock`/`mlockall` empêchent le swap et le reclaim mais doivent être dimensionnés (`RLIMIT_MEMLOCK`, `systemd` `LimitMEMLOCK=infinity`). Les pages géantes THP peuvent se scinder en 4 Ko lors de modifications (`mprotect`, `munmap` partiel) et créer des TLB shootdowns.

**`MADV_COLLAPSE`** (Linux 6.1+) : demander explicitement le repliement d'une région en huge page à la place d'attendre `khugepaged`, avec un coût synchrone. Utile pour « chauffer » les huge pages au démarrage, pas sur le hot path.

**Files mappées et page cache** : un fichier mappé avec `mmap` est composé de pages de 4 Ko (ou de pages géantes via hugetlbfs) ; le page cache peut être expulsé sous pression, `mlock` les retient, `MAP_POPULATE` précharge. Voir Module 5.

## 4.5 Diagnostic et mesure

Outils et fichiers :

```bash
grep -E 'Huge|AnonHuge' /proc/meminfo
cat /sys/kernel/mm/transparent_hugepage/enabled
cat /sys/kernel/mm/transparent_hugepage/defrag
cat /proc/sys/vm/nr_hugepages
ls /sys/kernel/mm/hugepages/
grep -i huge /sys/devices/system/node/node*/meminfo
cat /proc/vmstat | grep -E 'thp_|compact|pgfault|pgmajfault'
cat /sys/kernel/mm/transparent_hugepage/khugepaged/pages_collapsed 2>/dev/null
cat /sys/kernel/debug/khugepaged/stats 2>/dev/null
```

Par processus :

```bash
grep -E 'Vm|Hugetlb|Rss|AnonHuge' /proc/$$/smaps_rollup
grep -i -A2 'AnonHugePages' /proc/$$/smaps_rollup
```

Compteurs `perf` (noms variables selon Intel/AMD) :

```bash
perf stat -e dTLB-loads,dTLB-load-misses,DTLB_LOAD_MISSES.WALK_PENDING,\
dtlb_load_misses.walk_completed,dtlb_load_misses.miss_causes_a_walk \
taskset -c 4 ./bench
perf list | grep -i -E 'tlb|walk|page' | head -40
```

### Lecture pas à pas des commandes de diagnostic

**Lire l'état global des huge pages.**

- `grep -E 'Huge|AnonHuge' /proc/meminfo` : `HugePages_Total` et `HugePages_Free` décrivent le **pool HugeTLB** (pages 2 Mo/1 Go réservées, pas le THP). `AnonHugePages` compte les pages anonymes actuellement repliées en THP. Si `HugePages_Free` vaut presque `HugePages_Total` alors que votre application tourne, elle n'utilise pas le pool ; si `AnonHugePages` est élevé, elle utilise THP. `Hugepagesize` donne la taille du pool par défaut (souvent 2 048 Ko ; les pages de 1 Go ont leur propre répertoire).
- `cat /sys/kernel/mm/transparent_hugepage/enabled` : la valeur active est entre crochets, par exemple `always [madvise] never`. En mode `madvise`, une région `mmap` sans `MADV_HUGEPAGE` ne recevra pas de THP : mettre `always` sans distinguer les régions revient à imposer le comportement à tout le système, y compris aux buffers non critiques.
- `cat .../defrag` : indique quand le noyau tente une compaction synchrone pour satisfaire une allocation de 2 Mo. `[defer+madvise]` ou `[madvise]` limite les blocages aux régions qui demandent explicitement THP ; `always` peut produire des pauses de compaction à l'exécution.
- `cat /proc/sys/vm/nr_hugepages` et `ls /sys/kernel/mm/hugepages/` : taille du pool et tailles supportées (`hugepages-2048kB`, éventuellement `hugepages-1048576kB`). Le réglage est global ; pour répartir par nœud, utilisez les fichiers sous `/sys/devices/system/node/node*/hugepages/`.
- `grep -i huge /sys/devices/system/node/node*/meminfo` : nombre de pages du pool et pages libres **par nœud NUMA**. C'est la vérification à faire quand un `mmap` HugeTLB échoue alors que `HugePages_Free` global est non nul : le nœud cible peut être vide.
- `cat /proc/vmstat | grep -E 'thp_|compact|pgfault|pgmajfault'` : `thp_fault_alloc` compte les THP créées sur défaut, `thp_collapse_alloc` celles repliées par `khugepaged`, `compact_stall` les blocages de compaction. Un `compact_stall` qui augmente pendant la charge est le signal d'une latence de compaction à investiguer. `pgfault`/`pgmajfault` mesurent tous les défauts, pas seulement les pages géantes.
- `cat /sys/kernel/mm/transparent_hugepage/khugepaged/pages_collapsed` et `/sys/kernel/debug/khugepaged/stats` : activité du thread de repli. Un compteur qui augmente pendant une session de trading signifie que le noyau modifie des mappings en arrière-plan.

**Lire la pagination d'un processus.**

- `grep -E 'Vm|Hugetlb|Rss|AnonHuge' /proc/$$/smaps_rollup` : `VmRSS` est la mémoire résidente, `HugetlbPages` la part mappée via le pool HugeTLB, `AnonHugePages` la part THP. Pour votre application, remplacez `$$` par son PID et lisez ces champs avant et après pré-touch : une valeur `AnonHugePages` nulle après un `madvise` signifie que le noyau n'a pas (encore) promu les pages, souvent à cause de la fragmentation ou d'un mauvais alignement de la taille.
- `grep -i -A2 'AnonHugePages' /proc/$$/smaps_rollup` : le contexte aide à vérifier l'unité (Ko). Comparez au nombre d'octets de votre buffer : 512 Mo de THP représentent environ 524 288 Ko d'`AnonHugePages`, pas 512.

**Lire les compteurs `perf` de TLB.**

- `dTLB-loads` / `dTLB-load-misses` : chargements de données ayant interrogé le TLB / ayant manqué le TLB (selon CPU, le compteur peut compter le L1 dTLB ou l'ensemble du chemin ; vérifiez `perf list`). Le ratio `misses / loads` est le taux de miss ; il doit être interprété avec le motif d'accès et la taille du buffer.
- `DTLB_LOAD_MISSES.WALK_PENDING` / `dtlb_load_misses.walk_completed` : cycles passés en page walk / nombre de walks terminés. Ce sont les compteurs qui relient directement le miss au coût en cycles ; les noms et la casse varient selon Intel/AMD et la génération, et certains peuvent renvoyer `<not supported>` en VM ou sans droits.
- `dtlb_load_misses.miss_causes_a_walk` : nombre de misses ayant effectivement déclenché un page walk (plutôt qu'un hit dans un cache de structures). Utile pour distinguer un miss résolu par le paging-structure cache d'un vrai walk.
- `perf list | grep -i -E 'tlb|walk|page' | head -40` : la liste exacte des événements exposés par votre machine. Ne comparez jamais deux machines sur des événements dont le nom ou la définition diffère.

**Pièges de mesure.** Un `perf stat` trop chargé en événements peut multiplexer les compteurs (colonnes dans la sortie) : seuls les compteurs actifs pendant tout le run sont exacts. Faites tourner le programme assez longtemps pour amortir le démarrage, fixez le buffer et le motif d'accès, épinglrez le thread, et comparez des runs identiques en alternance. Pour vérifier l'effet d'une page géante, mesurez **le même parcours aléatoire** avec et sans `MADV_HUGEPAGE` ou pool HugeTLB : un balayage séquentiel flatte le TLB et vos chiffres sembleront plats même si les pages géantes changent tout sur un accès aléatoire.

Pour un test contrôlé, mesurez la latence d'un **parcours de pointeurs** sur des régions de taille croissante (par exemple 8 Mo, 64 Mo, 1 Go) en 4 Ko, 2 Mo THP et 2 Mo hugetlbfs/1 Go. Le nombre d'accès aléatoires se traduit directement en comparaison TLB/cache.

## 4.6 TP 3 : TLB : 4 Ko, 2 Mo et 1 Go

**Objectif** : mesurer l'effet des pages géantes sur un parcours aléatoire en mémoire, puis vérifier la répartition NUMA.

**But des étapes.** L'étape 1 établit la **ligne de base** en pages de 4 Ko : sans elle, aucun gain n'est interprétable. L'étape 2 isole l'effet de THP sur le même binaire et le même parcours, en vérifiant dans `smaps_rollup` que les pages sont réellement promues. L'étape 3 compare avec un pool HugeTLB explicite, prévisible mais à réserver, pour séparer le coût de gestion (compaction, `khugepaged`) du gain de traduction. L'étape 4 vérifie que la localité NUMA n'est pas annulée par une page géante : une grande page distante reste un accès distant. À chaque étape, notez les cycles par accès, les misses TLB et la résidence réelle des pages.

**Préparation** : vérifiez le support.

```bash
lscpu | grep -i -E 'la57|pdpe1gb'
grep -o -E 'pdpe1gb|pse|pcid' /proc/cpuinfo | sort -u
cat /proc/meminfo | grep -i huge
```

**Étape 1 : Parcours aléatoire.** Écrivez un programme qui alloue un tableau de $N$ entrées de 64 octets (pour que chaque accès touche une ligne distincte), crée une permutation aléatoire (cycle de permutation), puis effectue $K$ accès suivis dans cet ordre. Mesurez les cycles par accès avec `rdtscp`. Testez $N$ correspondant à environ 8 Mo, 64 Mo et 512 Mo.

```cpp
// Extrait : construction d'un cycle de permutation sur un buffer d'entrées de 64 octets
struct Entry { uint64_t next; uint64_t pad[7]; };
std::vector<Entry> mem(n);
std::vector<size_t> order(n);
std::iota(order.begin(), order.end(), 0);
std::shuffle(order.begin(), order.end(), rng);
for (size_t i = 0; i < n; ++i) mem[order[i]].next = order[(i + 1) % n];
// Boucle de mesure : suivre next pendant K itérations, empêcher l'optimisation
```

**Étape 2 : 4 Ko vs THP.** Ajoutez `madvise(ptr, size, MADV_HUGEPAGE)` (et vérifiez que THP est en `madvise` ou `always`), puis comparez les cycles par accès et les compteurs `dTLB-load-misses`. Vérifiez dans `/proc/<pid>/smaps_rollup` la part d'`AnonHugePages`.

**Étape 3 : Hugetlbfs explicite.** Réservez des pages 2 Mo :

```bash
  # machine de test uniquement ; dimensionnez selon vos besoins
echo 512 | sudo tee /sys/kernel/mm/hugepages/hugepages-2048kB/nr_hugepages
grep -i huge /proc/meminfo
```

**Lecture pas à pas de cette commande.** `echo 512 | sudo tee .../nr_hugepages` demande au noyau de réserver 512 pages de 2 Mo, soit **1 Gio de RAM** (512 × 2 Mio) sur des blocs physiques contigus. Le pool peut être partiellement satisfait si la mémoire est fragmentée : lisez la nouvelle valeur de `HugePages_Total` dans `/proc/meminfo`, elle peut être inférieure à 512. `HugePages_Free` indique ce qui reste disponible pour vos `mmap`. Si vous avez plusieurs nœuds, cette écriture répartit selon la politique par défaut ; pour cibler un nœud, écrivez plutôt dans `/sys/devices/system/node/nodeN/hugepages/hugepages-2048kB/nr_hugepages`. Après la réservation, vérifiez `grep -i huge /sys/devices/system/node/node*/meminfo` et gardez le pool dans une limite qui laisse de la mémoire aux autres services : un pool plein peut faire échouer les allocations ordinaires.

Adaptez le programme pour mapper avec `mmap(nullptr, size, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS|MAP_HUGETLB|MAP_HUGE_2MB, -1, 0)`, puis `MAP_POPULATE` ou un toucher explicite avant la mesure. Vérifiez `HugetlbPages` dans `smaps_rollup` et comparez les cycles par accès.

**Étape 4 : NUMA.** Si la machine a plusieurs nœuds, lancez le programme avec `numactl --membind=0 --cpunodebind=0`, puis avec `--membind=1 --cpunodebind=0` (accès distant). Comparez latence et `numastat`. Regardez les pages géantes par nœud :

```bash
numactl -H
numastat -m
grep -H hugepages /sys/devices/system/node/node*/meminfo
```

**Résultat attendu** : à 4 Ko, la latence par accès augmente fortement avec la taille (TLB et cache), et les `dTLB-load-misses` explosent. En 2 Mo, la latence est plus basse et plus stable sur les grandes régions ; en 1 Go, pour les très gros buffers, la pagination disparaît pratiquement. En accès distant NUMA, ajoutez la pénalité inter-socket.

**Critères de réussite** : vous avez mesuré les trois tailles de pages, vérifié l'usage réel des huge pages (`smaps_rollup`, `/proc/meminfo`), observé les compteurs TLB et identifié le coût d'un accès distant.

### Programme complet prêt à copier

Ce programme construit un cycle de permutation sur un tableau d'entrées de 64 octets, touche toutes les pages pour les rendre résidentes, puis mesure les cycles par accès avec `rdtscp`. Le second argument `thp` demande des transparent huge pages avec `madvise(MADV_HUGEPAGE)`.

```c
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <x86intrin.h>

typedef struct {
    size_t next;
    uint64_t pad[7];
} Entry;

static uint64_t next_rand(uint64_t *s) {
    *s = *s * 6364136223846793005ULL + 1;
    return *s >> 33;
}

int main(int argc, char **argv) {
    size_t mb = argc > 1 ? strtoul(argv[1], NULL, 10) : 64;
    int thp = argc > 2 && argv[2][0] == 't';
    size_t bytes = mb << 20;
    size_t n = bytes / sizeof(Entry);
    if (n < 2) n = 2;

    Entry *mem = mmap(NULL, n * sizeof(Entry), PROT_READ | PROT_WRITE,
                      MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (mem == MAP_FAILED) { perror("mmap"); return 1; }
    if (thp && madvise(mem, n * sizeof(Entry), MADV_HUGEPAGE) != 0)
        perror("madvise");

    size_t *order = malloc(n * sizeof(*order));
    if (!order) { perror("malloc"); return 1; }
    for (size_t i = 0; i < n; i++) order[i] = i;
    uint64_t seed = 42;
    for (size_t i = n - 1; i > 0; i--) {
        size_t j = next_rand(&seed) % (i + 1);
        size_t tmp = order[i]; order[i] = order[j]; order[j] = tmp;
    }
    for (size_t i = 0; i < n; i++)
        mem[order[i]].next = order[(i + 1) % n];

    for (size_t i = 0; i < n; i += 64) (void)mem[order[i]].next;

    size_t idx = order[0];
    uint64_t acc = 0;
    const uint64_t steps = 20000000ULL;
    unsigned aux;
    uint64_t t0 = __rdtscp(&aux);
    for (uint64_t i = 0; i < steps; i++) {
        idx = mem[idx].next;
        acc += idx;
    }
    uint64_t t1 = __rdtscp(&aux);
    printf("taille=%zu Mo mode=%s cycles/acces=%.2f checksum=%llu\n",
           mb, thp ? "thp" : "4k",
           (double)(t1 - t0) / (double)steps, (unsigned long long)acc);
    munmap(mem, n * sizeof(Entry));
    free(order);
    return 0;
}
```

Compilez et comparez les tailles et les modes :

```bash
gcc -O2 -Wall -Wextra -o /tmp/tlb_bench /tmp/tlb_bench.c
for mb in 8 64 512; do
  /tmp/tlb_bench "$mb"
  /tmp/tlb_bench "$mb" thp
done
perf stat -e cycles,instructions,dTLB-loads,dTLB-load-misses,LLC-load-misses \
  taskset -c 2 /tmp/tlb_bench 512
```

Sur une machine où THP est disponible, `thp` réduit généralement les `dTLB-load-misses` et la latence sur les grands buffers. Vérifiez la résidence réelle dans `/proc/<pid>/smaps_rollup` (lancez le programme avec un `sleep` ou une pause si nécessaire) et les compteurs `thp_fault_alloc` dans `/proc/vmstat`. Pour tester hugetlbfs explicite, adaptez le `mmap` avec `MAP_HUGETLB | MAP_HUGE_2MB` et vérifiez `HugetlbPages` dans `smaps_rollup`.

### Lecture pas à pas du programme complet

**Structure et choix des types.**

- `typedef struct { size_t next; uint64_t pad[7]; } Entry;` : chaque entrée fait `8 + 7 × 8 = 64` octets, soit exactement une ligne de cache. C'est volontaire : l'index `next` et l'entrée voisine ne tiennent pas dans la même ligne, donc chaque saut du cycle touche une ligne et potentiellement une page distincte. Sans ce padding, plusieurs `next` consécutifs tiendraient dans la même ligne et le parcours mesurerait surtout le cache, pas la pagination.
- `size_t n = bytes / sizeof(Entry);` : le nombre d'entrées, donc le nombre de lignes de 64 octets. Pour 512 Mo, `n` vaut environ 8,4 millions ; à raison de 64 lignes par page de 4 Ko, cela représente 131 072 pages.
- `mmap(NULL, n * sizeof(Entry), PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0)` : réserve l'espace virtuel sans choisir tout de suite les pages physiques. Le mapping est anonyme et privé. Les pages seront matérialisées au premier toucher (first-touch), ce qui est justement ce que le pré-touch suivant contrôle.
- `madvise(mem, ..., MADV_HUGEPAGE)` : demande au noyau d'utiliser THP pour cette région si le mode global le permet. L'appel peut réussir même si aucune page de 2 Mo n'est finalement allouée ; la vérification se fait dans `smaps_rollup` ou via `AnonHugePages`, pas via le code de retour.
- `order` et la boucle de Fisher-Yates (`next_rand`, échange `i`/`j`) : construisent une permutation aléatoire reproductible (`seed = 42`) des indices. La graine fixe permet de comparer les modes avec le même parcours ; en production, changez la graine ou faites plusieurs parcours pour éviter qu'un alignement favorable ne fausse la conclusion.
- `for (i...) mem[order[i]].next = order[(i + 1) % n];` : transforme la permutation en un **cycle** unique. On ne suit jamais de pointeur nul, on revient à l'entrée de départ après `n` pas, et chaque entrée est visitée une fois par tour. C'est ce qui rend les accès dépendants : on ne peut pas connaître l'adresse du saut suivant avant d'avoir lu `next`.
- `for (i = 0; i < n; i += 64) (void)mem[order[i]].next;` : pré-touche le buffer en écrivant/lisant une entrée tous les 64 éléments, soit environ une entrée par page de 4 Ko (64 × 64 = 4 096 octets). Ce pré-touch matérialise les pages physiques et remplit le TLB avant la mesure ; sans lui, la boucle chronométrée mesurerait des page faults. Notez qu'il ne touche qu'une entrée par page : les autres lignes de la page sont chargées à la demande pendant la mesure, ce qui est le comportement réaliste d'un parcours aléatoire.
- `idx = mem[idx].next; acc += idx;` : la boucle chaude. `mem[idx].next` est une **dépendance de chargement** : le CPU ne peut pas lancer le chargement suivant avant d'avoir reçu `idx`. C'est pourquoi les latences s'additionnent au lieu d'être recouvertes par le parallélisme mémoire. `acc += idx` empêche le compilateur de supprimer la chaîne ; `asm volatile` ou l'utilisation de `acc` dans le `printf` joue le même rôle.
- `__rdtscp(&aux)` : lit le compteur de cycles du processeur et sérialise les accès ; il encadre la boucle pour mesurer des cycles bruts. Sur un CPU dont la fréquence varie, convertissez les cycles en nanosecondes avec la fréquence réelle du moment (Module 7) ou comparez des rapports de cycles entre modes, pas des temps absolus.
- `printf("... cycles/acces=%.2f ...")` : le chiffre utile est `(t1 - t0) / steps`. Comparez les modes à taille égale et le même nombre de pas ; un écart de 2 à 3× sur 512 Mo est typique entre 4 Ko et THP, mais il dépend de la génération de CPU, du TLB et du mode THP. Si le chiffre est identique pour 8 et 512 Mo, suspectez que le buffer tient en cache, que le mode THP n'a pas été appliqué, ou que la boucle a été optimisée.
- `munmap` et `free` : libèrent le mapping et le tableau d'ordre. En HFT, ces opérations seraient faites au démarrage ou jamais sur le hot path ; ici elles évitent de fuir la mémoire entre les runs.

**Lire les commandes de compilation et de mesure.**

- `gcc -O2 -Wall -Wextra -o /tmp/tlb_bench /tmp/tlb_bench.c` : compile en optimisant sans désactiver la boucle (vérifiez avec `objdump -d` que le chargement chaîné est présent). Si vous ajoutez `-O3`, contrôlez que le compilateur n'a pas transformé le cycle en autre chose.
- La boucle `for mb in 8 64 512; do ... done` exécute le même binaire en mode `4k` puis `thp` pour chaque taille. `8 Mo` tient en partie dans les caches et dans le TLB ; `64 Mo` dépasse la LLC et le TLB ; `512 Mo` est franchement en DRAM. Les trois tailles montrent la transition de régime : ne concluez pas d'après le seul point où tout tient en cache.
- `perf stat -e cycles,instructions,dTLB-loads,dTLB-load-misses,LLC-load-misses taskset -c 2 /tmp/tlb_bench 512` : épingle le programme sur le CPU 2 pour éviter les migrations, puis compte les événements matériels. `dTLB-load-misses` doit baisser en mode THP pour un grand buffer ; `LLC-load-misses` dépend surtout du motif et de la taille, pas de la taille de page, ce qui aide à séparer l'effet TLB de l'effet cache. Si `perf` indique `<not supported>`, utilisez les événements disponibles sur votre CPU ou un compteur logiciel de repli ; ne comparez pas un run sans compteur à un run avec compteur.
- `smaps_rollup` doit être lu **pendant** que le programme tient le mapping : ajoutez une pause (`sleep(30)` ou `getchar()`) avant `munmap` dans une copie de test, puis lisez `/proc/<pid>/smaps_rollup`. Un `AnonHugePages` élevé pour un buffer de 512 Mo valide que le mode `thp` a bien produit des pages de 2 Mo ; sinon, même si le chronomètre baisse, vous ne mesurez pas ce que vous croyez.

**Ce qu'il faut mesurer au final** : cycles par accès pour chaque taille et chaque mode, taux de `dTLB-load-misses`, résidence réelle (`AnonHugePages`/`HugetlbPages`), et dispersion entre plusieurs runs. Un seul chiffre moyen ne prouve pas un gain reproductible ; gardez la médiane et l'étendue.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Aucune huge page allouée | `nr_hugepages` à 0, fragmentation, pool épuisé | Réserver au boot, augmenter le pool, vérifier `HugePages_Free` et `nr_overcommit_hugepages` |
| THP non utilisé | Mode `never`, région non alignée, `MADV_HUGEPAGE` absent | Vérifier `enabled`, aligner, `madvise`, ou utiliser hugetlbfs |
| `mmap` hugetlb échoue (ENOMEM) | Pool vide, taille non multiple de 2 Mo, nœud sans pages | Vérifier le pool/overcommit, la taille, les pages par nœud |
| Pics de latence pendant la mesure | Compaction/khugepaged, IRQ, migration | Pré-toucher, `MADV_COLLAPSE` ou pool explicite, isoler (Module 6) |
| TLB non concluant | Trop petit ou trop grand buffer, accès séquentiel | Utiliser un parcours aléatoire, couvrir un nombre de pages >> TLB |
| Impossible d'augmenter `nr_hugepages` | Mémoire fragmentée | Réserver tôt au boot, défragmenter, redémarrer avec paramètre de boot |

## 4.7 Vérifiez votre compréhension

1. Pourquoi un TLB miss sur un gros parcours aléatoire coûte-t-il plus qu'un simple accès cache manqué ?
2. Qu'est-ce qu'un TLB shootdown et comment un HFT peut-il en provoquer involontairement ?
3. Quelle est la différence pratique entre THP et hugetlbfs en termes de latence et de prévisibilité ?
4. Pourquoi une page géante allouée sur le mauvais nœud NUMA peut-elle être contre-productive ?
5. Que fait `MADV_COLLAPSE` et pourquoi ne faut-il pas l'appeler sur le chemin critique ?
6. Comment vérifier qu'une région utilise réellement des pages géantes ?

**Éléments de réponse**

1. Parce qu'avant de charger la donnée, le CPU doit parcourir les niveaux de tables de pages pour retrouver la traduction :
    - Si les tables ne sont pas en cache, ces accès s'ajoutent en série au chargement de la donnée.

2. Une invalidation de traduction sur tous les cœurs (IPI) déclenchée par une modification de tables de pages (`munmap`, `mprotect`, `mremap`, changement de mapping)
    - Elle peut venir d'allocations/libérations, de forks, de protections modifiées ou d'appels `madvise`/`mprotect` dans le hot path.

3. THP est automatique/transparent mais peut dépendre de la compaction, de khugepaged et de la fragmentation, ce qui crée de la variabilité :
    - Hugetlbfs utilise un pool pré-réservé, plus déterministe mais à dimensionner et à gérer (épuisement, NUMA, overcommit).

4. Parce que la page géante ne réduit pas la latence NUMA : un accès distant sur une page de 2 Mo reste distant, avec en plus une granularité de migration/allocation grossière et un risque de monopoliser de la mémoire distante.

5. Il demande au noyau de replier immédiatement une région en huge page, ce qui peut coûter cher (copie, compaction) :
    - À faire au démarrage ou hors chemin critique.

6. En lisant `smaps_rollup` (`AnonHugePages`, `HugetlbPages`), `/proc/meminfo`, les compteurs `perf` de TLB/page walks et les statistiques `vmstat` (`thp_*`).


> **À retenir**
> - Le TLB est un cache de traductions ; sa portée en 4 Ko est petite (quelques Mo), d'où l'intérêt des **pages de 2 Mo et 1 Go**.
> - Un **TLB miss** ajoute un page walk en série, potentiellement des centaines de cycles ; un **shootdown** ajoute des IPI sur d'autres cœurs.
> - **Pré-réservez, pré-touchez, mlockez** ; évitez les changements de mapping et les cycles allocation/libération sur le hot path.
> - **Mesurez** avec `perf` et `smaps_rollup` : le nom des compteurs et les tailles de TLB varient selon le CPU.
<!-- DETAIL:FIN -->
