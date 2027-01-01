# Préliminaires : Les bases CPU indispensables

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Ce chapitre fournit le vocabulaire sans lequel les modules suivants restent opaques. On y part du bit pour arriver au thread, au pipeline, aux caches, au TLB et au NUMA. Les chiffres cités sont des ordres de grandeur à confirmer sur votre machine : ils servent à construire une intuition, pas à remplacer une mesure. L'objectif est de pouvoir lire `lscpu`, `numactl -H` et `perf stat` en comprenant ce que chaque colonne raconte.

## 2. L'intuition

> **À retenir** : un cycle à 3 GHz dure un tiers de nanoseconde ; un cœur moderne exécute des µops hors ordre autour de chaînes de dépendances ; la mémoire se gagne par localité (cache, ligne, page, nœud) ; et la topologie réelle se lit dans `lscpu`, `lstopo` et `numactl`, jamais dans les numéros de CPU.

## 3. La construction mentale

![Échelle de latence du cycle CPU à la DRAM et au réseau](assets/diagrams/anatomie-latence.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **1.1 Bits, octets, fréquence et temps**
- **1.2 Du socket au thread matériel**
- **1.3 Instructions, pipeline et exécution dans le désordre**
- **1.4 Caches, mémoire virtuelle et TLB en première approche**
- **1.5 Noyau, interruptions et NUMA**

## 4. Le mécanisme réel

### 1.1 Bits, octets, fréquence et temps

Un **bit** est l'unité binaire élémentaire, valant 0 ou 1 ; huit bits forment un **octet** (*byte*), et quatre bits forment un **nibble**, qui s'écrit avec un chiffre **hexadécimal** (base 16, préfixe `0x` en C). L'hexadécimal est un raccourci pratique pour lire les adresses et les tailles : une **ligne de cache** de 64 octets vaut `0x40`, une **page mémoire** standard de 4 096 octets vaut `0x1000`. Un masque comme `0x3f` isole les 6 bits de poids faible, donc la position dans une ligne de 64 octets. Attention aux préfixes : en mémoire, Kio et Mio valent respectivement 1 024 et 1 048 576 octets, alors qu'en réseau ou en fréquence les préfixes k, M et G sont décimaux.

La **fréquence** d'un cœur indique combien de **cycles** d'horloge il effectue par seconde ; elle s'exprime en hertz (Hz). La relation centrale est simple : le temps en secondes vaut le nombre de cycles divisé par la fréquence. À 3 GHz, un cycle dure environ 0,333 ns : 300 cycles font 100 ns, 3 000 cycles font 1 µs. À 2 GHz, le même cycle vaut 0,5 ns. Une **nanoseconde** (ns) vaut 10⁻⁹ s, une **microseconde** (µs) 10⁻⁶ s et une **milliseconde** (ms) 10⁻³ s. Un accès DRAM de 100 ns représente donc 300 cycles à 3 GHz et 240 cycles à 2,4 GHz : le coût en cycles change avec la fréquence, pas le nombre d'instructions.

Un piège majeur concerne le **TSC** (*Time Stamp Counter*), compteur d'horodatage 64 bits lu par `rdtsc` sur x86. Il n'avance pas nécessairement à la fréquence instantanée du cœur : il suit une fréquence de référence constante, souvent la fréquence de base. Si le TSC est calibré à 2,5 GHz et que le cœur tourne à 3,8 GHz, un tick TSC correspond à environ 1,52 cycle cœur. Convertir 1 000 ticks avec 2,5 GHz donne 400 ns, pas 263 ns. Il faut donc toujours identifier l'horloge utilisée (TSC, cycles cœur, horloge monotone) et documenter la fréquence réelle pendant la mesure. Un budget de 1 µs correspond à environ 3 000 cycles à 3 GHz : cela aide à comparer un besoin exprimé en temps et un coût exprimé en instructions.

### 1.2 Du socket au thread matériel

Un **CPU** désigne la puce montée dans un **socket**, support physique de la carte mère ; un serveur peut avoir deux sockets (2S), quatre (4S), etc. Chaque socket contient plusieurs **cœurs** physiques, et chaque cœur peut exposer un ou deux **threads matériels** (ou CPU logiques). Le **SMT** (*Simultaneous Multithreading*, Hyper-Threading chez Intel) fait apparaître deux threads matériels par cœur physique ; ils partagent les unités d'exécution, les caches L1 et L2, le TLB et le prédicteur de branches, mais possèdent des registres architecturaux distincts. Un **thread logiciel** est, lui, un flux créé par le programme (`std::thread`, pthread) que l'ordonnanceur place sur un CPU logique : ne confondez pas les deux emplois du mot « thread ».

Résumé du partage des ressources :

| Ressource | Partagée par | Conséquence |
|---|---|---|
| Registres, `rip`, pile | un thread logiciel | état indépendant |
| L1 instruction/données, L2, TLB L1 | les deux threads SMT d'un cœur | contention et variabilité |
| LLC (*Last Level Cache*, souvent L3) | cœurs d'un CCD ou d'un socket | transferts et évictions mutuelles |
| Contrôleur mémoire et DRAM | cœurs d'un nœud NUMA | latence et bande passante locales ou distantes |
| Interconnexion inter-sockets | tous les cœurs du serveur | latence plus élevée entre sockets |

Chez AMD, un **CCD** (*Core Complex Die*) regroupe des cœurs et une tranche de L3 ; un **CCX** (*Core Complex*) est un sous-ensemble historique de cœurs partageant une L3. Deux cœurs de CCD différents ne partagent pas leur L3 et communiquent par l'interconnexion interne. Chez Intel, la LLC est généralement partagée à l'échelle du socket, parfois en tranches sur un anneau ou un maillage ; les CPU hybrides mélangent **P-cores** (performance) et **E-cores** (efficacité), avec fréquences et latences différentes. La règle pratique : ne déduisez jamais la topologie du numéro de CPU. Lisez `lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE` et `lstopo --of console`. Si `lscpu -e` montre `CPU=4 CORE=2` et `CPU=5 CORE=2` sur le même socket, 4 et 5 sont deux frères SMT du même cœur physique : les placer comme producteur et consommateur crée de la contention, pas du parallélisme.

### 1.3 Instructions, pipeline et exécution dans le désordre

Le **jeu d'instructions** (*ISA*, *Instruction Set Architecture*) est le contrat entre le logiciel et le processeur : il définit les instructions et les **registres** (petites mémoires du cœur à accès quasi immédiat). x86-64 est une architecture **CISC** à encodage variable, ARM une architecture **RISC** à encodage fixe, mais les CPU x86 découpent eux-mêmes les instructions en **micro-opérations** (µops). En x86-64, `rax` à `r15` sont des registres généraux de 64 bits, `rsp` le pointeur de pile, `rip` le pointeur d'instruction, et `xmm`/`ymm`/`zmm` des registres vectoriels SSE/AVX. Trop de variables vivantes simultanément obligent le compilateur à les déverser sur la pile (*spilling*), ce qui ajoute des accès mémoire.

Le **pipeline** est une chaîne de montage : **fetch** (lire les octets d'instruction à l'adresse `rip`), **decode** (traduire en µops), **rename/allocate** (renommer les registres pour supprimer les fausses dépendances et réserver une entrée dans le **ROB**, *Reorder Buffer*), **issue/execute** (envoyer les µops prêtes sur des **ports d'exécution** spécialisés), **memory** (chargements et stockages via l'unité d'adresse, le TLB et les caches), puis **retire** (valider les résultats dans l'ordre du programme). Un cœur **superscalaire** émet plusieurs µops par cycle ; un pipeline profond permet une fréquence élevée mais amplifie le coût d'un mauvais pari de branche.

Deux notions ne doivent pas être confondues : le **débit** (*throughput*) compte les opérations terminées par cycle, tandis que la **latence** mesure les cycles entre le début et la fin d'une opération. Une addition entière a une latence de 1 cycle et un débit de plusieurs par cycle ; une division a une latence de plusieurs dizaines de cycles et un débit faible. Une chaîne de 100 additions dépendantes prend environ 100 cycles, alors que 100 additions indépendantes réparties sur quatre accumulateurs peuvent prendre environ 25 cycles : le nombre d'opérations n'a pas changé, seule la **chaîne de dépendances** a changé. Les trois familles d'aléas sont les aléas de données (une instruction attend le résultat d'une précédente), les aléas structurels (deux µops veulent le même port) et les aléas de contrôle (branche mal prédite).

L'**exécution hors ordre** (*out-of-order*) utilise le renommage et un **scheduler** pour lancer une µop dès que ses opérandes sont prêtes, même si elle est plus loin dans le programme. Des **MSHR** (*Miss Status Holding Registers*) suivent plusieurs cache misses en vol, ce qui permet de recouvrir leur latence avec d'autres accès indépendants. La **prédiction de branches** devine la direction et la cible grâce au prédicteur directionnel, au **BTB** (*Branch Target Buffer*) et à une pile de retour matérielle. Une **misprediction** (mauvaise prédiction) vide le pipeline et coûte couramment 15 à 25 cycles. Un `if` dont la condition est un tirage aléatoire peut donc coûter plus cher que le calcul qu'il protège ; une version sans branche (`cmov`, sélection des deux résultats) exécute parfois plus de travail à chaque fois mais supprime les pics. Enfin, l'analyse **top-down** classe les cycles en travail utile (*retiring*), mauvaise spéculation, front-end et back-end/mémoire : elle indique où chercher avant de lire le code.

### 1.4 Caches, mémoire virtuelle et TLB en première approche

La **DRAM** (mémoire principale) est grande mais lente : environ 80 à 150 ns pour un accès local, soit 250 à 450 cycles à 3 GHz. Les **caches** sont des mémoires SRAM rapides intercalées entre le cœur et la DRAM : L1 (32 à 64 Kio, 4 à 6 cycles), L2 (0,5 à 2 Mio, 12 à 18 cycles), LLC (16 à 128 Mio, 40 à 80 cycles). Le cache travaille par **ligne de cache** de 64 octets : charger un octet charge toute la ligne. Deux principes guident son efficacité : la **localité temporelle** (une donnée relue reste probablement en cache) et la **localité spatiale** (une donnée voisine est dans la même ligne). Un tableau contigu parcouru séquentiellement est préchargé par le **préfetcheur** matériel ; une liste chaînée ou un accès aléatoire impose des accès dépendants qui s'additionnent.

Quand plusieurs cœurs partagent une ligne, un protocole de **cohérence** comme **MESI** (*Modified, Exclusive, Shared, Invalid*) maintient une vision commune. Une écriture dans une ligne détenue en lecture ailleurs exige une requête **RFO** (*Read For Ownership*) et invalide les copies des autres cœurs. Le **true sharing** est un partage réel de la même donnée ; le **false sharing** se produit quand deux threads écrivent deux variables différentes situées sur la même ligne de 64 octets. Le coût est un ping-pong de cohérence qui peut multiplier le temps par 10 ; on le corrige en alignant ou en espaçant les variables chaudes sur 64 octets (`alignas(64)`).

La mémoire n'est pas adressée directement : un programme utilise des **adresses virtuelles**, traduites en **adresses physiques** par les **tables de pages** via la **MMU** (*Memory Management Unit*). Une **page** standard mesure 4 Kio ; sur x86-64 à quatre niveaux, l'adresse se découpe en PML4, PUD, PMD, PTE (9 bits chacun) et un offset de 12 bits, et le registre `CR3` pointe vers la racine. Le **TLB** (*Translation Lookaside Buffer*) est le cache de ces traductions : quelques dizaines d'entrées en L1 et environ 1 500 à 2 000 entrées en second niveau. Un **TLB miss** déclenche un **page walk** de plusieurs dizaines de cycles si les tables sont en cache, jusqu'à plusieurs centaines si elles sont en DRAM. Un **défaut de page** (*page fault*) survient quand la page n'est pas mappée ou résidente ; il est **mineur** si la page est déjà en mémoire (page cache, zéros, COW) et **majeur** s'il faut lire le stockage. Les **pages géantes** (2 Mio via **THP**, *Transparent Huge Pages*, ou pool **hugetlbfs** ; 1 Gio via `MAP_HUGE_1GB`) couvrent beaucoup plus d'espace par entrée TLB et raccourcissent le page walk. Une modification de mapping partagé (`munmap`, `mprotect`) déclenche des **TLB shootdowns** : des **IPI** (*Inter-Processor Interrupts*) interrompent les autres cœurs pour invalider leurs traductions.

### 1.5 Noyau, interruptions et NUMA

x86 fonctionne par niveaux de privilège : l'application s'exécute en **mode utilisateur** (ring 3), le **noyau** en **mode noyau** (ring 0). Un **appel système** (*syscall*) est la porte d'entrée contrôlée vers le noyau ; il coûte typiquement quelques centaines de nanosecondes, davantage avec certaines mitigations. La **vDSO** accélère certaines opérations comme `clock_gettime(CLOCK_MONOTONIC)`, qui lit une page partagée sans vrai appel système. Un **changement de contexte** (*context switch*) est plus lourd : il sauvegarde et restaure des registres, change éventuellement d'espace d'adressage et pollue caches et TLB.

Une **interruption** est un événement asynchrone qui suspend le code courant pour exécuter un gestionnaire (**ISR**, *Interrupt Service Routine*). On distingue les **IRQ** matérielles (NIC, stockage, timers), les **softirqs** et traitements différés (réseau, block, timers), les **NMI** (*Non-Maskable Interrupts*, événements critiques non masquables), les **IPI** entre cœurs (shootdown TLB, réveil) et le **tick** périodique de l'ordonnanceur. Une IRQ sur le cœur critique coûte non seulement le gestionnaire, mais aussi le froid des caches et du TLB au retour.

Côté mémoire, un serveur mono-socket est **UMA** (*Uniform Memory Access*) ; un serveur multi-sockets est **NUMA** (*Non-Uniform Memory Access*) : chaque socket possède son contrôleur mémoire, et accéder à la DRAM d'un autre nœud traverse l'interconnexion (UPI ou Infinity Fabric) avec une latence souvent multipliée par 1,5 à 2. La règle du **first-touch** attribue une page physique au nœud du cœur qui la touche en premier : un buffer initialisé par le thread principal sur le nœud 0 puis utilisé par un thread du nœud 1 sera distant. `mlock` empêche le swap et le reclaim mais ne choisit pas le nœud ; `mbind` et `set_mempolicy` appliquent une politique avant le premier toucher.

Les trois commandes de lecture à connaître dès maintenant :

```bash
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE   # carte des CPU logiques, cœurs, sockets, nœuds
numactl -H                             # nœuds, mémoire libre, matrice des distances
perf stat -e cycles,instructions,cache-misses taskset -c 4 ./bench
```

Dans `lscpu`, le produit `Socket(s) × Core(s) per socket × Thread(s) per core` doit égaler `CPU(s)` ; les tailles de cache sont souvent données avec un nombre d'instances (`32 MiB (2 instances)` signifie 16 Mio par instance). Dans `numactl -H`, la distance 10 correspond au local et 21 à un accès distant environ deux fois plus coûteux en relatif : ce n'est pas une valeur en nanosecondes. Dans `perf stat`, calculez d'abord les ratios (`instructions / cycles` pour l'IPC, `branch-misses / branches`, `cache-misses / cache-references`) avant de conclure.

Pièges fréquents de ce chapitre : confondre CPU logiques et cœurs physiques ; croire que deux numéros consécutifs sont deux cœurs distincts ; multiplier des cycles par une fréquence mal convertie ; ignorer que `volatile` n'est ni atomique ni une barrière inter-threads ; penser qu'un `malloc` choisit immédiatement un nœud NUMA ; ou lire un compteur `perf` isolé sans regarder la fréquence, le nombre de runs et la définition exacte de l'événement.

## 5. L'application

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

Répondez oralement ou par écrit avant de passer au Module 1 :

1. Pourquoi 64 octets s'écrivent-ils `0x40`, et pourquoi une page de 4 Kio s'écrit-elle `0x1000` ?
2. Un cœur à 3 GHz exécute une chaîne dépendante de 900 cycles. Combien de temps cela prend-il ? Et à 2,4 GHz ?
3. Deux CPU logiques `4` et `5` ont le même `CORE` dans `lscpu -e`. Que se passe-t-il si on y place producteur et consommateur ?
4. Quelle est la différence entre latence et débit d'une instruction ? Donnez l'exemple d'une division et d'une addition.
5. Pourquoi quatre accumulateurs peuvent-ils accélérer une boucle dont le nombre d'opérations ne change pas ?
6. Pourquoi un `if` aléatoire coûte-t-il plus cher qu'un `cmov`, et dans quel cas l'inverse est-il vrai ?
7. Que signifie `false sharing` ? Comment le corriger sans casser la localité ?
8. Pourquoi une page de 4 Kio ne couvre-t-elle que 4 Kio dans le TLB, et quel est l'intérêt d'une page de 2 Mio ?
9. Pourquoi un `malloc` suivi d'un `memset` sur le nœud 0 place-t-il les pages sur le nœud 0 ?
10. Que lisent `Thread(s) per core: 2`, `pdpe1gb`, `Numa_Miss` et `branch-misses` ?

**Réponses synthétiques** : (1) 64 = 0x40, 4 096 = 0x1000, car un chiffre hexadécimal = 4 bits. (2) 900 / 3 GHz = 300 ns ; 900 / 2,4 GHz = 375 ns. (3) Ils partagent L1/L2, TLB et ports : contention et latence imprévisible ; placer sur des cœurs physiques distincts. (4) La latence est le temps d'une opération ; le débit est le nombre d'opérations par cycle. Une division a une latence et un coût de port élevés ; une addition est rapide. (5) Elles cassent la chaîne de dépendances et remplissent les ports d'exécution en parallèle. (6) Une branche imprévisible vide le pipeline (15-25 cycles) alors que le `cmov` fait un calcul constant ; si la condition est rarement vraie et bien prédite, la branche est moins coûteuse. (7) Deux variables différentes sur la même ligne de 64 octets écrites par deux cœurs ; aligner/espacer les variables chaudes sur des lignes distinctes. (8) Le TLB stocke des traductions de pages, pas des octets ; une page géante réduit le nombre d'entrées nécessaires. (9) Le first-touch alloue la page physique sur le nœud du CPU qui écrit le premier. (10) SMT actif ; support des pages de 1 Gio ; accès mémoire ayant manqué le nœud local ; proportion de branches mal prédites.

Vous êtes prêt pour le **Module 1 : Latence, débit et déterminisme**, puis le Module 2 qui réutilise directement le pipeline, les branches, la topologie et les caches de ce préliminaire. Gardez ce chapitre ouvert comme glossaire de poche ; les annexes A (glossaire) et D (formulaire) complètent les définitions et les ordres de grandeur.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce chapitre est une **passerelle pour débutants** vers le reste du cours. Le public visé connaît Linux et un peu de C/C++, mais les termes « cœur logique », « LLC », « TLB », « branche mal prédite », « nœud NUMA », « C-state » ou « IPC » ne sont pas supposés connus. Chaque terme est introduit avant d'être utilisé, avec une analogie, un schéma et un ordre de grandeur.

Lisez-le une première fois sans chercher à tout retenir, puis revenez-y dès qu'un module utilise un mot qui vous échappe. **Durée conseillée : 1 h 30 à 2 h**, plus 30 min de manipulation des commandes de la section P.11. Les chiffres matériels sont des ordres de grandeur : votre CPU, votre noyau et votre charge les déplacent.

> **Comment lire ce chapitre**
> - Une notion = une définition simple, pourquoi elle compte, un mécanisme, un exemple chiffré, une erreur fréquente et le lien avec le HFT.
> - Les schémas sont en ASCII : ils décrivent une coupe simplifiée, pas un plan à l'échelle.
> - Les commandes sont à exécuter sur une machine de test. Lisez la sortie avant de conclure.

## P.1 Nombres, unités et conversions

### Binaire, octets et hexadécimal

Un ordinateur stocke tout en **bits**, chacun valant 0 ou 1. Un regroupement de 8 bits s'appelle un **octet** (*byte*). Un **nibble** est un groupe de 4 bits, qui s'écrit avec un seul chiffre hexadécimal (de `0` à `f`).

L'**hexadécimal** est une écriture compacte du binaire en base 16 : chaque chiffre représente exactement 4 bits. En C, le préfixe `0x` signale une valeur hexadécimale.

| Hex | Décimal | Binaire (4 bits) | Hex | Décimal | Binaire (4 bits) |
|---:|---:|---|---:|---:|---|
| `0x0` | 0 | `0000` | `0x8` | 8 | `1000` |
| `0x1` | 1 | `0001` | `0x9` | 9 | `1001` |
| `0x2` | 2 | `0010` | `0xa` | 10 | `1010` |
| `0x3` | 3 | `0011` | `0xb` | 11 | `1011` |
| `0x4` | 4 | `0100` | `0xc` | 12 | `1100` |
| `0x5` | 5 | `0101` | `0xd` | 13 | `1101` |
| `0x6` | 6 | `0110` | `0xe` | 14 | `1110` |
| `0x7` | 7 | `0111` | `0xf` | 15 | `1111` |

Pourquoi c'est utile en performance : une **ligne de cache** mesure 64 octets, soit `0x40` ; une **page mémoire** standard mesure 4 096 octets, soit `0x1000`. Les décalages dans les adresses (`& 0xfff`, `>> 12`, `alignas(64)`) se lisent directement en hexadécimal. Un masque comme `0x3f` sélectionne les 6 bits de poids faible, c'est-à-dire un offset dans une ligne de 64 octets.

Quelques puissances de deux à connaître :

| Valeur | Puissance de 2 | Décimal |
|---|---:|---:|
| 1 Kio (kibioctet) | 2^10 | 1 024 |
| 1 Mio | 2^20 | 1 048 576 |
| 4 Kio (page) | 2^12 | 4 096 |
| 2 Mio (page géante) | 2^21 | 2 097 152 |
| 1 Gio (page géante) | 2^30 | 1 073 741 824 |

Attention aux deux familles de préfixes : en mémoire, « Ko/Kio » et « Mo/Mio » sont souvent binaires (multiples de 1 024), tandis qu'en réseau et en fréquence « k/M/G » sont décimaux (multiples de 1 000). Lisez toujours la convention indiquée par l'outil.

### Fréquence, cycle et temps

La **fréquence** d'un cœur est le nombre de **cycles** (périodes d'horloge) par seconde. Elle se mesure en hertz (Hz) : 1 Hz = 1 événement par seconde ; 1 GHz = 1 milliard de cycles par seconde.

La relation fondamentale est :

$$T_{\text{secondes}} = \frac{N_{\text{cycles}}}{f_{\text{Hz}}} \qquad \text{et} \qquad 1\ \text{cycle} = \frac{1}{f}$$

À 3 GHz, un cycle dure 1 / 3·10^9 = **0,333 ns**. Donc 300 cycles durent 100 ns, et 3 000 cycles durent 1 µs. À 2 GHz, un cycle dure 0,5 ns : le même code de 3 000 cycles prend 1,5 µs. Le nombre de cycles ne change pas ; la fréquence change le temps.

| Unité | Valeur en secondes | Ordre de grandeur utile |
|---|---:|---|
| 1 ns (nanoseconde) | 10^-9 | 3 cycles à 3 GHz |
| 1 µs (microseconde) | 10^-6 | 1 000 ns = 3 000 cycles à 3 GHz |
| 1 ms (milliseconde) | 10^-3 | 1 000 µs |
| 1 s | 1 | 3 milliards de cycles à 3 GHz |

**Le piège du TSC.** Le compteur `rdtsc` des CPU x86 n'avance pas forcément à la fréquence instantanée du cœur : il suit une fréquence de référence constante (souvent la fréquence de base, par exemple 2,5 GHz). Si le cœur tourne à 3,8 GHz, un tick TSC correspond à 1,52 cycle cœur. Un écart de 1 000 ticks TSC vaut 400 ns (car 1 000 / 2,5 GHz), pas 263 ns. Le Module 1 détaille la mesure ; retenez dès maintenant qu'il faut **toujours convertir avec la bonne horloge** et documenter la fréquence réelle.

**Exemple chiffré.** Un accès DRAM coûte 100 ns. À 3 GHz cela représente 300 cycles ; à 2,4 GHz, 240 cycles. Une chaîne de 20 accès dépendants coûte donc environ 2 µs, soit 6 000 cycles à 3 GHz. C'est le genre de calcul qui permet de comparer un budget de latence en nanosecondes et un coût en cycles.

**Erreur fréquente** : diviser des cycles par une fréquence en GHz sans convertir les nanosecondes correctement, ou mélanger des mesures TSC et des cycles cœur. **Lien HFT** : un budget tick-to-trade de 1 µs correspond à environ 3 000 cycles à 3 GHz ; chaque microseconde économisée se paie en milliers de cycles gagnés.

## P.2 CPU, cœur, thread, SMT, socket, CCD/CCX

### Du boîtier au thread

Un **CPU** désigne dans le langage courant la puce (ou le processeur) montée dans un **socket**, c'est-à-dire le support physique sur la carte mère. Un serveur peut avoir plusieurs sockets : on parle alors de serveur **2S** (deux sockets), **4S**, etc. Chaque socket contient plusieurs **cœurs** (*cores*) physiques, chacun capable d'exécuter un flux d'instructions.

Un **thread matériel** (*hardware thread* ou CPU logique) est un flux d'exécution que le processeur expose au système d'exploitation. Sans SMT, un cœur physique exécute un thread matériel. Avec **SMT** (*Simultaneous Multithreading*, Hyper-Threading chez Intel), un cœur physique expose deux threads matériels qui partagent le même matériel d'exécution.

```text
Socket 0 (puce physique)
+-----------------------------------------------------------+
|  Cœur 0 (physique)          Cœur 1 (physique)             |
|  +-----------+-----------+  +-----------+-----------+     |
|  | Thread 0  | Thread 1  |  | Thread 2  | Thread 3  |     |
|  | (logique) | (logique) |  | (logique) | (logique) |     |
|  +-----------+-----------+  +-----------+-----------+     |
|   partagent : ALUs, L1, L2, TLB, prédicteur               |
|                                                           |
|  LLC (cache de dernier niveau, ex. L3) partagée           |
+-----------------------------------------------------------+
```

Le système d'exploitation voit ces threads matériels comme des **CPU logiques** numérotés 0, 1, 2, … Dans `lscpu`, `CPU(s)` compte les CPU logiques, pas les cœurs physiques. Un **thread logiciel** (par exemple un `std::thread` C++ ou une tâche POSIX) est un flux d'exécution créé par le programme ; l'ordonnanceur le place sur un CPU logique. Ne confondez pas « thread matériel » (ce que le CPU expose) et « thread logiciel » (ce que le programme crée).

### SMT : mise en œuvre

Deux threads SMT d'un même cœur partagent les unités d'exécution, les caches L1 et L2, le TLB et le prédicteur de branches, mais ont des **registres architecturaux distincts** (chacun a ses propres `rax`, `rsp`, `rip`, etc.). Le matériel alterne entre les deux flux pour combler les temps morts : quand le thread A attend une donnée, le thread B peut utiliser les unités.

Conséquence : deux threads SMT peuvent exécuter deux flux différents, mais ils ne doublent pas les ressources. Si les deux travaillent intensivement sur les mêmes unités, chacun ralentit l'autre, et la latence devient moins prévisible. Pour un chemin critique, on évite de placer producteur et consommateur sur deux threads frères du même cœur. On peut aussi désactiver SMT dans le BIOS ; on y revient au Module 2 et au Module 7.

### Topologie : socket, CCD/CCX, LLC

Chez AMD, un socket peut être composé de plusieurs **CCD** (*Core Complex Die*) : chaque CCD regroupe des cœurs et une tranche de cache L3. Historiquement, un **CCX** (*Core Complex*) regroupait 4 cœurs et leur L3 ; sur les générations récentes, un CCD contient un ou deux CCX. Deux cœurs du même CCD partagent leur L3 ; deux cœurs de CCD différents ne la partagent pas et communiquent par l'interconnexion interne.

Chez Intel, le cache de dernier niveau est généralement partagé à l'échelle du socket (souvent organisé en tranches sur un anneau ou un maillage), mais les topologies multi-tuiles et hybrides compliquent le tableau. Ne déduisez jamais la hiérarchie du numéro de CPU : lisez `lscpu -e` et `lstopo`.

```text
Socket 0
+---------------------------+   +---------------------------+
| CCD 0                     |   | CCD 1                     |
| +--------+ +--------+     |   | +--------+ +--------+     |
| | Cœur 0 | | Cœur 1 | ... |   | | Cœur 4 | | Cœur 5 | ... |
| +--------+ +--------+     |   | +--------+ +--------+     |
|   L3 partagée (CCD 0)     |   |   L3 partagée (CCD 1)     |
+---------------------------+   +---------------------------+
             \                         /
              +--- interconnexion -----+
```

Le tableau suivant résume qui partage quoi, ce qui est la clé de tous les placements du cours :

| Ressource | Partagée par | Conséquence pratique |
|---|---|---|
| Registres, `rip`, pile | un seul thread logiciel | indépendants entre threads |
| L1 instruction/données, L2, TLB L1 | les deux threads SMT d'un cœur | contention si les deux travaillent |
| L3 (LLC) | cœurs d'un même CCD/socket ou socket | transferts de cache et évictions mutuelles |
| Contrôleur mémoire et DRAM | cœurs d'un même nœud NUMA | bande passante et latence locales ou distantes |
| Interconnexion inter-sockets | tous les cœurs du serveur | latence plus élevée entre sockets |

**Exemple de lecture.** Si `lscpu -e` affiche `CPU=4 CORE=2` et `CPU=5 CORE=2` sur le même `SOCKET` et le même `NODE`, alors 4 et 5 sont deux threads SMT du cœur physique 2. Placer un producteur sur 4 et un consommateur sur 5 ne donne pas « deux cœurs » : ils se disputent le L1/L2 et les ports d'exécution. Choisissez plutôt un CPU rattaché à un autre `CORE`, par exemple 6, et vérifiez qu'ils ne sont pas non plus dans le même CCD si le partage de LLC vous importe.

**Erreur fréquente** : croire que `nproc` ou le nombre de CPU logiques donne le nombre de cœurs physiques, ou que deux numéros consécutifs sont deux cœurs distincts. **Lien HFT** : la localité des threads, des buffers et des interruptions dépend directement de cette carte ; le Module 2 apprend à la lire, le Module 3 en tire les conséquences pour les caches et le Module 5 pour la mémoire.

## P.3 Registres et instructions

### Le jeu d'instructions et les registres

Le **jeu d'instructions** (*ISA*, *Instruction Set Architecture*) est le contrat entre le logiciel et le processeur : il liste les instructions que le CPU sait exécuter et les registres qu'elles utilisent. x86-64 (Intel et AMD) est une ISA **CISC** à encodage variable ; ARM est une ISA **RISC** à encodage fixe. La distinction est moins importante qu'autrefois, car les CPU x86 découpent eux-mêmes les instructions en **micro-opérations** (µops) internes. Ce qui compte pour nous : une instruction machine occupe un certain nombre de cycles et de ressources.

Les **registres** sont de petites mémoires ultra-rapides situées dans le cœur (accès en 0 à 1 cycle). En x86-64, on trouve notamment :

| Registre | Taille | Rôle courant |
|---|---|---|
| `rax`, `rbx`, `rcx`, `rdx`, `rsi`, `rdi`, `r8`-`r15` | 64 bits | valeurs générales, arguments, résultats |
| `eax`, `ax`, `al` (et équivalents) | 32/16/8 bits | sous-parties des registres 64 bits (`rax` contient `eax`, etc.) |
| `rsp` | 64 bits | pointeur de pile (*stack pointer*) |
| `rbp` | 64 bits | pointeur de base de la pile (souvent) |
| `rip` | 64 bits | pointeur d'instruction : adresse de la prochaine instruction |
| `eflags`/`rflags` | 64 bits | drapeaux (zéro, retenue, signe, etc.) |
| `xmm0`-`xmm15`, `ymm0`-`ymm15`, `zmm0`-`zmm31` | 128/256/512 bits | registres vectoriels (SSE, AVX, AVX-512) |

Un registre est beaucoup plus rapide qu'un accès mémoire, mais il y en a peu. Le compilateur s'efforce de garder les variables chaudes dans les registres ; trop de variables vivantes en même temps l'obligent à les « déverser » sur la pile (*spilling*), ce qui ajoute des accès mémoire.

### Ce que fait une instruction

Une instruction élémentaire peut faire un calcul (`add`, `imul`), charger ou stocker en mémoire (`mov`), comparer (`cmp`), sauter (`jmp`, `jne`, `call`, `ret`), ou réaliser une opération atomique (`lock xadd`, `lock cmpxchg`). Même les instructions x86 avec opérande mémoire, comme `add rax, [rdi]`, sont généralement décomposées en une µop de chargement, une µop d'addition et éventuellement une µop de stockage.

Voici une fonction C et une traduction assembleur simplifiée (syntaxe Intel) :

```c
int add_mul(int a, int b, int c) {
    return (a + b) * c;
}
```

```text
; entrées : edi=a, esi=b, edx=c ; sortie : eax
lea   eax, [rdi + rsi]   ; eax = a + b  (calcul sans attendre de chargement mémoire)
imul  eax, edx           ; eax = eax * c
ret                      ; retour à l'appelant
```

Chaîne de dépendances : `imul` attend le résultat de `lea`. On ne peut pas exécuter les deux hors ordre à la fois ; en revanche, si plusieurs appels indépendants sont déroulés, leurs chaînes respectives peuvent se chevaucher.

Pour observer la traduction réelle de votre code :

```bash
gcc -O2 -S -masm=intel add_mul.c -o add_mul.s   # assembleur lisible
objdump -d --no-show-raw-insn ./a.out           # désassemble le binaire
```

**Compilateur et optimisation.** Avec `-O2` ou `-O3`, le compilateur réordonne les instructions, supprime du code mort, fusionne des boucles, vectorise (traite plusieurs valeurs avec une instruction SIMD) et peut même supprimer complètement un calcul dont le résultat n'est pas utilisé. `-march=native` autorise les jeux d'instructions du CPU local (par exemple AVX2/AVX-512), ce qui améliore le débit mais rend le binaire moins portable. Pour un microbenchmark, il faut donc lire le désassemblage et utiliser un résultat ou une barrière (`asm volatile("" : "+r"(x))`) pour empêcher la suppression.

**Erreur fréquente** : compter les lignes de C comme des instructions, ou croire que `volatile` rend un accès sûr entre threads. En réalité, une ligne C peut devenir zéro, une ou plusieurs instructions, et le compilateur peut déplacer des accès mémoire. **Lien HFT** : sur le hot path, on privilégie des opérations simples, sans division ni allocation, et on inspecte l'assembleur des fonctions critiques pour vérifier l'absence de branches imprévisibles ou d'appels cachés.

## P.4 Le pipeline : de l'instruction au résultat

### Les étages

Un processeur moderne fonctionne comme une chaîne de montage : chaque étage s'occupe d'une partie du travail et les instructions se chevauchent. On distingue grossièrement :

```text
[Fetch] -> [Decode] -> [Rename/Allocate] -> [Issue/Execute] -> [Memory] -> [Retire]
 adresse    instruction    registres      ports ALU/AGU      L1/L2/L3     ordre
 suivante   -> µops        physiques      branches, etc.     DRAM         du programme
```

1. **Fetch** : lire les octets d'instruction depuis le cache d'instructions (L1I) à l'adresse `rip`, en suivant une prédiction de branche pour savoir quoi lire après.
2. **Decode** : traduire les instructions x86 en µops internes. Un cache de µops évite de redécoder les séquences déjà vues.
3. **Rename/Allocate** : renommer les registres architecturaux en registres physiques pour éliminer les fausses dépendances, puis réserver une entrée dans le **ROB** (*Reorder Buffer*, fenêtre d'instruction).
4. **Issue/Execute** : dès que les opérandes d'une µop sont prêtes et qu'un port d'exécution est libre (ALU, multiplication, chargement, branche, etc.), elle part s'exécuter.
5. **Memory** : les chargements et stockages passent par l'unité d'adresse, le TLB et les caches.
6. **Retire** : les instructions se terminent **dans l'ordre du programme** ; le résultat devient visible et l'entrée du ROB est libérée. Une branche mal prédite ou un long chargement bloque le retrait des instructions suivantes.

Un cœur **superscalaire** peut décoder et exécuter plusieurs µops par cycle (souvent 4 à 6 côtés issues, selon le modèle). Un **pipeline** profond (par exemple 15 à 20 étages) permet une fréquence élevée mais amplifie le coût d'un mauvais pari de branche.

### Latence et débit

Deux notions différentes :

- Le **débit** (*throughput*) est le nombre d'opérations terminées par cycle (sur l'ensemble des ports d'exécution).
- La **latence** est le nombre de cycles entre le début et la fin d'une opération donnée.

Une addition entière a une latence de 1 cycle et un débit de plusieurs par cycle. Une multiplication entière a une latence de quelques cycles et un débit d'une ou deux par cycle. Une division entière a une latence de plusieurs dizaines de cycles et un débit faible : c'est une opération coûteuse sur un chemin critique.

**Exemple chiffré.** Une chaîne de 100 additions dépendantes `x = x + 1` prend environ 100 cycles (chaque résultat attend le précédent), soit 33 ns à 3 GHz. Les mêmes 100 additions sur quatre accumulateurs indépendants peuvent se répartir sur les ports et prendre environ 25 cycles, car quatre opérations avancent en parallèle. Le nombre d'instructions n'a pas changé ; seule la **chaîne de dépendances** a changé.

**Les trois types d'aléas** :

| Aléa | Cause | Effet |
|---|---|---|
| Données (RAW) | une instruction attend le résultat d'une précédente | bulle ou attente de latence |
| Structurel | deux µops veulent le même port/ressource | attente d'un port libre |
| Contrôle | branche mal prédite | vidage du pipeline |

**Erreur fréquente** : optimiser le nombre d'instructions sans regarder les dépendances ni les ports. Un code court mais bloqué sur une chaîne dépendante peut être plus lent qu'un code plus long parallélisé. **Lien HFT** : les parseurs et calculs de risque gagnent à être des chaînes courtes de calculs simples, déroulées, sans divisions, avec le minimum de branches et d'accès mémoire imprévisibles.

## P.5 Exécution dans le désordre

### Pourquoi et comment

Un processeur **in-order** exécuterait les instructions strictement dans l'ordre du programme : dès qu'une instruction attend une donnée mémoire, tout le reste s'arrête. Un processeur **out-of-order** (OoO) possède une fenêtre d'instructions (ROB, par exemple 200 à 500 µops) et un **scheduler** : il repère les µops dont les opérandes sont prêtes et les lance, même si elles sont plus loin dans le programme, puis **retire** les résultats dans l'ordre pour préserver le comportement visible.

Deux mécanismes rendent cela possible :

1. **Renommage des registres** : chaque écriture dans un registre architectural reçoit un registre physique libre. Deux instructions qui écrivent `rax` sans lien réel (fausse dépendance WAW/WAR) ne se bloquent plus.
2. **Scheduler et exécution parallèle** : quand une µop est prête, le matériel l'envoie sur un port libre ; les chargements peuvent être émis vers L1/L2/DRAM et attendus sans bloquer le reste, dans la limite des buffers de chargement/stockage et des **MSHR** (*Miss Status Holding Registers*, qui suivent les cache misses en cours).

```text
Programme :   A = chargement rapide
              B = chargement lent (DRAM)   <- bloque C
              C = utilise B
              D = calcul indépendant       <- peut s'exécuter pendant l'attente de B
              E = calcul indépendant

OoO :         A, B(émis), D, E s'exécutent ; C attend B ; puis C se retire après B
```

### Ce qui limite le désordre

Le parallélisme a des limites physiques :

- La fenêtre (ROB) est finie : si trop d'instructions attendent, le front-end est bloqué et le CPU ne voit plus assez loin.
- Le nombre de ports d'exécution est fini : trop d'additions ou de multiplications saturent les ports.
- Les buffers de chargement/stockage et les MSHR sont limités : trop de cache misses simultanés et les nouveaux chargements attendent.
- Une branche mal prédite vide le pipeline et force le front-end à repartir sur le bon chemin.
- Un **alias mémoire** ou un doute sur une adresse (le CPU ne sait pas si un store et un load visent la même adresse) peut introduire une dépendance conservatrice.

**Exemple chiffré : rupture de chaîne.** Un checksum écrit `x = (x ^ v) * 1099511628211ULL` dans une boucle. Chaque itération dépend de la précédente : si la multiplication a une latence de 3 cycles, 1 000 itérations coûtent au moins 3 000 cycles, soit 1 µs à 3 GHz. Avec quatre accumulateurs `x0..x3` traitant chacun un quart des données, le CPU peut mener quatre chaînes en parallèle et descendre théoriquement vers 750 cycles (0,25 µs), à condition que le compilateur ne refusionne pas les accumulateurs et que les ports de multiplication ne saturent pas. C'est le principe du **déroulage** (*loop unrolling*) et des accumulateurs multiples.

**Erreur fréquente** : dire « l'IPC est élevé donc le code est rapide ». L'**IPC** (*instructions per cycle*) est le ratio instructions retirées / cycles. Un code peut avoir un IPC élevé et être globalement plus lent qu'un code à faible IPC mais beaucoup plus court. L'analyse top-down du Module 2 distingue le temps perdu en front-end, en mauvaises spéculations, en attente mémoire/backend et en exécution utile. **Lien HFT** : casser les chaînes de dépendances et utiliser des structures de données qui permettent au CPU de voir plusieurs travaux indépendants est souvent plus rentable qu'une réécriture algorithmique.

## P.6 Prédiction de branches

### Le problème

Une **branche** est une instruction qui change le flot d'exécution : `if`/`else`, boucle, `switch`, appel de fonction, retour. Le processeur doit commencer à charger et décoder l'instruction suivante **avant** de savoir si la condition d'un `if` est vraie, ou quelle adresse cible un appel indirect. Pour ne pas attendre, le **prédicteur de branches** devine la direction et la cible.

On distingue :

- **Branche conditionnelle** : « si `rax == 0` alors va à L1 sinon continue ». Le prédicteur directionnel apprend l'historique des résultats (local, global, corrélations entre branches) ; le **BTB** (*Branch Target Buffer*) mémorise la cible des branches déjà vues.
- **Appel/retour** : un **return stack buffer** (pile de retour matérielle) prédit l'adresse de retour des fonctions.
- **Branche indirecte** : cible calculée à l'exécution (`call *%rax`, table de fonctions, `switch` compilé en saut indirect). Plus difficile à prédire, elle peut coûter très cher.

Quand la prédiction est bonne, aucun temps d'attente particulier : le pipeline continue. Quand elle est fausse (**misprediction**), le processeur a chargé et parfois exécuté des instructions sur le mauvais chemin ; il doit les annuler et repartir de la bonne adresse. Le coût typique est de **l'ordre de 15 à 25 cycles** sur les architectures modernes (variable selon la profondeur du pipeline et si le mauvais chemin a déjà pollué le cache).

### Exemple chiffré

Supposons un `if` dont la condition est un tirage aléatoire à pile ou face, et dont le corps coûte 2 cycles. Le prédicteur ne peut pas faire mieux qu'environ 50 % de bonnes prédictions. Le coût moyen est alors :

- 50 % des cas : 2 cycles (corps exécuté ou sauté correctement) ;
- 50 % des cas : 2 cycles + 20 cycles de pénalité = 22 cycles ;
- moyenne ≈ 12 cycles par itération, contre 2 cycles si le test était résolu sans branche.

Une version **sans branche** (`cmov` ou calcul des deux résultats puis sélection) exécute peut-être 4 cycles de calcul à chaque fois, mais sans vidage de pipeline : 4 cycles constants au lieu de 12 en moyenne et sans pics. C'est presque toujours gagnant quand le calcul est court et la branche imprévisible. À l'inverse, pour un test très rarement vrai (par exemple une erreur une fois sur un million), la branche est bien prédite et son coût est négligeable : inutile de calculer les deux chemins.

Les boucles sont généralement bien prédites (le prédicteur apprend le motif « pris N-1 fois, pas pris la dernière »), sauf si le nombre d'itérations ou le chemin interne varie de façon imprévisible. Un `switch` avec des cas aléatoires est un cas classique de mauvaise prédiction des branches indirectes.

**Erreur fréquente** : croire qu'un `if` est gratuit parce que la condition est logique. Sur des données de marché aléatoires, chaque décision imprévisible peut coûter plus cher que le calcul qu'elle protège. Les indices `__builtin_expect`/`[[likely]]` orientent le placement du code mais ne suppriment pas la branche. **Lien HFT** : les stratégies et parseurs de messages gagnent à transformer les décisions chaudes en sélections sans branche, à trier ou regrouper les événements, et à vérifier la génération `cmov` dans l'assembleur. Le compteur `perf stat -e branch-misses` et l'analyse `topdown-bad-spec` révèlent ce coût.

## P.7 Mémoire et hiérarchie de caches

### Pourquoi plusieurs niveaux

La DRAM est grande (plusieurs dizaines ou centaines de Gio) mais lente : environ **80 à 150 ns** pour un accès local, soit 250 à 450 cycles à 3 GHz. Les caches sont de petites mémoires SRAM rapides, placées entre le cœur et la DRAM. L'idée est simple : garder près du cœur les données récemment ou bientôt utilisées.

| Niveau | Taille typique | Latence approximative | Partagé par |
|---|---|---|---|
| Registres | quelques centaines d'octets | 0-1 cycle | thread |
| L1 données / instructions | 32-64 Kio | 4-6 cycles | cœur physique (SMT) |
| L2 | 0,5-2 Mio | 12-18 cycles | cœur physique (SMT) |
| L3 / LLC | 16-128 Mio | 40-80 cycles | cœurs du CCD/socket |
| DRAM locale | plusieurs Gio | 80-150 ns (250-450 cycles) | nœud NUMA |
| DRAM distante | plusieurs Gio | 130-220 ns ou plus | autre socket |

Ces nombres sont des ordres de grandeur : le L1 est environ 100 fois plus rapide qu'un accès DRAM. Un cache miss en DRAM coûte aussi une **ligne de cache** entière, pas seulement l'octet demandé.

### Ligne de cache et correspondance

Le cache ne travaille pas à l'octet mais à la **ligne de cache** (*cache line*), généralement **64 octets** sur x86. Charger un octet fait charger les 64 octets de la ligne depuis le niveau inférieur. Deux variables dans la même ligne sont donc solidaires : si un cœur écrit l'une, l'autre est concernée par le même transfert de cohérence.

Une adresse mémoire se décompose en trois champs pour un cache à `N` voies :

```text
adresse : [      tag      |   index (set)   | offset dans la ligne ]
           bits hauts       bits du set        log2(taille ligne)
```

Un cache de 32 Kio, 8 voies, ligne de 64 octets contient 32 768 / (8 × 64) = **64 ensembles**. Chaque ensemble peut contenir jusqu'à 8 lignes (les 8 voies). Deux adresses qui ont le même `index` mais des `tag` différents se disputent les voies de cet ensemble : si plus de 8 lignes chaudes visent le même ensemble, il y a **conflit d'ensemble** et éviction mutuelle, même si le cache n'est pas plein ailleurs. Un parcours avec un pas de 32 Kio ou 64 Kio peut retomber systématiquement sur les mêmes ensembles, d'où l'intérêt de comprendre l'organisation.

### Localité, cohérence et false sharing

Deux principes guident l'usage du cache :

- **Localité temporelle** : une donnée relue a des chances d'être encore dans le cache.
- **Localité spatiale** : une donnée proche d'une autre déjà chargée a des chances d'être dans la même ligne.

Un accès séquentiel sur un tableau contigu bénéficie du **préfetcheur matériel**, qui détecte le motif et charge les lignes à l'avance. Un parcours de liste chaînée ou un accès aléatoire en DRAM ne peut pas être préchargé : chaque saut dépend du chargement précédent. **Exemple chiffré** : 20 accès aléatoires dépendants en DRAM à 100 ns coûtent environ 2 µs, contre quelques dizaines de cycles si les données tiennent dans le cache.

Quand plusieurs cœurs partagent des données, un protocole de **cohérence** (par exemple MESI : *Modified*, *Exclusive*, *Shared*, *Invalid*) garantit qu'ils voient une vision cohérente. Une écriture dans une ligne détenue en lecture par un autre cœur doit d'abord obtenir la propriété exclusive (**RFO**, *Read For Ownership*) et invalider les copies des autres cœurs. C'est le **true sharing** quand deux threads accèdent réellement à la même donnée. Le **false sharing** se produit quand deux threads écrivent des variables **différentes** situées sur la **même ligne de 64 octets** : chaque écriture invalide la ligne chez l'autre et provoque un ping-pong de cohérence coûteux. La correction typique est d'aligner/espacer les variables chaudes sur 64 octets (`alignas(64)`, padding).

```text
Mauvaise disposition (une ligne de 64 octets) :
+-------------------------------------------------------------+
| compteur_thread_A (8 o) | compteur_thread_B (8 o) | ...     |
+-------------------------------------------------------------+
  A écrit -> ligne exclusive chez A -> B doit la reprendre -> A doit la reprendre...

Bonne disposition :
+------------------------------+ +------------------------------+
| compteur_thread_A + padding  | | compteur_thread_B + padding  |
+------------------------------+ +------------------------------+
  A et B restent propriétaires de leur propre ligne.
```

**Erreur fréquente** : croire qu'un cache miss coûte toujours la même chose, ou que « mettre tout en cache » suffit. Un cache miss en L3 coûte quelques dizaines de cycles, en DRAM plusieurs centaines ; le padding systématique gaspille de la mémoire et dégrade la localité s'il est appliqué à des données lues seules. **Lien HFT** : structures compactes, tableaux contigus plutôt que listes de pointeurs, séparation des champs chauds et froids, alignement des buffers critiques et mesure des compteurs `L1-dcache-load-misses`, `LLC-load-misses` et `perf c2c` (Modules 3 et 8).

## P.8 Mémoire virtuelle, pages et TLB

### Adresse virtuelle et adresse physique

Un programme ne manipule pas directement la mémoire physique. Il utilise des **adresses virtuelles** dans un espace d'adressage propre à chaque processus. Le processeur et le noyau traduisent ces adresses virtuelles en **adresses physiques** (les cases réelles de la DRAM) grâce aux **tables de pages**. Cette indirection permet l'isolation entre processus, les droits d'accès (lecture, écriture, exécution), la pagination sur disque et le partage de pages.

La mémoire est découpée en **pages** virtuelles de taille fixe, généralement **4 Kio**, et en **cadres physiques** (*frames*) de même taille. Sur x86-64 à 4 niveaux, une adresse virtuelle de 48 bits utiles se découpe ainsi :

```text
bits 47..39    bits 38..30    bits 29..21    bits 20..12    bits 11..0
  9 bits          9 bits         9 bits         9 bits        12 bits
  PML4            PUD            PMD            PTE          offset
 (table racine) (table sup.)    (table moy.)   (feuille)    dans la page
```

Chaque table contient 512 entrées de 8 octets (4 Kio). Le registre `CR3` du processus pointe vers la table racine (PML4). Pour traduire une adresse de page de 4 Kio, le **page walker** matériel lit successivement l'entrée PML4, l'entrée PUD, l'entrée PMD et l'entrée PTE, puis combine l'adresse physique de la page avec l'offset de 12 bits. Sans caches, cela ferait jusqu'à 4 accès mémoire supplémentaires avant l'accès à la donnée.

Avec une **page géante de 2 Mio**, l'entrée PMD décrit directement la page (bit `PS`) : on s'arrête au niveau PMD et l'offset utilise 21 bits. Avec une page de 1 Gio, on s'arrête au niveau PUD et l'offset utilise 30 bits. Le page walk est plus court, et surtout une seule entrée TLB couvre une bien plus grande région.

### Le TLB

Le **TLB** (*Translation Lookaside Buffer*) est un cache de traductions virtuelles → physiques. Sur un cœur moderne, on trouve un L1 dTLB de quelques dizaines d'entrées et un TLB de second niveau (STLB) de l'ordre de 1 500 à 2 000 entrées. Si la traduction cherchée n'est pas dans le TLB, c'est un **TLB miss** : le matériel consulte des caches intermédiaires de tables de pages, puis lance un page walk. Un page walk coûte quelques dizaines de cycles si les tables sont en cache, plusieurs centaines si elles sont en DRAM. Sur un accès aléatoire, le coût du TLB miss s'ajoute en série au cache miss de la donnée.

**Exemple chiffré : pourquoi les pages géantes.** Avec des pages de 4 Kio, 2 000 entrées de STLB couvrent au mieux 2 000 × 4 Kio = **8 Mio** de mémoire distincte. Une région de 1 Gio nécessite 262 144 pages de 4 Kio et ne peut pas tenir dans le TLB. Avec des pages de 2 Mio, la même région ne nécessite que 512 pages et tient dans le STLB ; chaque entrée couvre 2 Mio. La page de 1 Gio réduit encore le nombre d'entrées, au prix d'une allocation très grossière.

### Défauts de page, pagination et shootdowns

Un **défaut de page** (*page fault*) survient quand le processeur accède à une page dont la traduction n'est pas présente ou valide :

- **Défaut mineur** : la page est déjà en mémoire (par exemple dans le page cache) ou il suffit de créer un mappage ou une page anonyme zéro ; le noyau complète la table de pages et reprend l'instruction. Coût typique : de quelques centaines de nanosecondes à quelques microsecondes.
- **Défaut majeur** : la page doit être lue depuis le stockage (fichier non en cache, swap). Coût : des microsecondes à des millisecondes, inacceptable sur un chemin critique.
- **Défaut invalide** : accès non autorisé (par exemple `SIGSEGV`).

Deux familles de pages géantes existent sous Linux : les **THP** (*Transparent Huge Pages*), créées automatiquement ou à la demande via `madvise(MADV_HUGEPAGE)`, et les pages **hugetlbfs** (`MAP_HUGETLB`), réservées explicitement dans un pool. Les THP peuvent dépendre de la compaction mémoire et du thread `khugepaged`, ce qui introduit de la variabilité ; les hugetlbfs sont plus prévisibles mais demandent de dimensionner le pool et de le répartir par nœud NUMA.

Quand le noyau modifie une table de pages utilisée par un autre cœur (`munmap`, `mprotect`, `mremap`, changement de protection), il doit invalider les traductions correspondantes sur tous les cœurs concernés : ce sont les **TLB shootdowns**. Le noyau envoie des **IPI** (*Inter-Processor Interrupts*) aux autres cœurs, ce qui les interrompt et ajoute de la latence. Un programme qui alloue et libère de grands buffers en continu, ou qui change des protections en boucle, peut donc provoquer des pics de latence sur tous les threads du processus.

**Erreur fréquente** : croire que `malloc` alloue immédiatement de la mémoire physique, ou que les pages géantes corrigent un mauvais placement NUMA (elles ne le corrigent pas, elles le rendent seulement plus grossier). **Lien HFT** : pré-allouer, pré-toucher, verrouiller (`mlock`), utiliser des pages géantes dimensionnées et éviter `mmap`/`munmap`/`mprotect` sur le hot path (Module 4).

## P.9 Noyau vs utilisateur, appels système, interruptions et IRQ

### Deux mondes : noyau et utilisateur

Un processeur x86 fonctionne à plusieurs **niveaux de privilège** (rings). Le code applicatif s'exécute en **mode utilisateur** (ring 3) : il ne peut pas accéder directement aux périphériques, à la mémoire du noyau ni modifier les tables de pages. Le **noyau** s'exécute en **mode noyau** (ring 0) et contrôle ces ressources.

Un **appel système** (*syscall*) est la porte d'entrée contrôlée de l'utilisateur vers le noyau : `read`, `write`, `open`, `mmap`, `socket`, `futex`, etc. Le processeur bascule du mode utilisateur au mode noyau, exécute le service demandé, puis revient. Cette transition coûte typiquement de l'ordre de **centaines de nanosecondes** (variable selon le CPU, les mitigations comme KPTI et la qualité du cache), bien plus qu'un appel de fonction ordinaire (quelques cycles). Certaines opérations fréquentes sont accélérées par la **vDSO** : par exemple `clock_gettime(CLOCK_MONOTONIC)` peut lire une horloge partagée sans passer par un vrai appel système.

Un **changement de contexte** (*context switch*) est plus lourd qu'un appel système : l'ordonnanceur retire un thread du CPU et en installe un autre, ce qui implique de sauvegarder/restaurer les registres, changer éventuellement d'espace d'adressage (et donc de tables de pages/TLB) et mettre à jour des structures du noyau. Il peut coûter de quelques centaines de nanosecondes à plusieurs microsecondes et polluer les caches.

### Interruptions et IRQ

Une **interruption** est un événement asynchrone qui force le CPU à suspendre le code courant pour exécuter un gestionnaire. On distingue notamment :

- les **IRQ** matérielles : la carte réseau signale l'arrivée d'un paquet, un disque signale la fin d'une E/S, le contrôleur d'interruption distribue le signal ;
- les **interruptions logicielles** et *softirqs* : traitement différé de paquets réseau, tâches de fond ;
- les **NMI** (*Non-Maskable Interrupts*) : événements matériels critiques (erreur, watchdog) que l'on ne peut pas masquer ;
- les **IPI** : interruptions envoyées d'un cœur à un autre par le noyau, par exemple pour un TLB shootdown ou une migration d'ordonnancement ;
- les **interruptions du timer** : le tick périodique qui permet à l'ordonnanceur de reprendre la main.

Le gestionnaire d'interruption (**ISR**) doit être court : il acquitte le matériel, note le travail à faire et renvoie souvent la suite à un mécanisme différé (softirq, thread noyau). Même court, chaque IRQ coûte un changement de mode, des sauvegardes de contexte et de la pollution de cache ; sur un chemin critique, une IRQ sur le mauvais cœur peut ajouter des microsecondes. On peut orienter certaines IRQ vers des cœurs dédiés via `/proc/irq/<n>/smp_affinity` ou `irqbalance`, et isoler les cœurs critiques (`isolcpus`, `nohz_full`, Module 6). Attention : l'isolation ne supprime pas les IPI de cohérence, les NMI ni toute activité du firmware.

**Exemple chiffré.** Un service qui fait 50 000 appels système par seconde à 500 ns chacun consomme 25 ms de CPU par seconde, soit 2,5 % d'un cœur, sans compter les caches pollués et les mitigations. Sur un événement critique, un seul appel système peut manger la moitié d'un budget de 1 µs. À l'inverse, un thread en **busy polling** qui interroge une file en mémoire sans appel système évite ces transitions, au prix d'un cœur occupé à 100 % et d'une consommation élevée.

**Erreur fréquente** : penser qu'un thread épinglé et temps réel ne subit plus aucune interruption, ou que `isolcpus` supprime tout le bruit. **Lien HFT** : réduire les appels système et les changements de contexte sur le hot path, utiliser le polling et le kernel bypass quand c'est justifié, placer les IRQ réseau sur les bons cœurs et mesurer les `context-switches`, `cpu-migrations` et les interruptions avec `perf` et `/proc/interrupts`.

## P.10 NUMA : mémoire locale et distante

### Le modèle NUMA

Sur un serveur mono-socket, tous les cœurs accèdent à la mémoire via le même contrôleur : c'est un modèle **UMA** (*Uniform Memory Access*). Sur un serveur multi-sockets (ou avec découpage *sub-NUMA clustering*), chaque socket ou groupe de cœurs possède son propre contrôleur mémoire et ses propres barrettes : c'est le modèle **NUMA** (*Non-Uniform Memory Access*). Un nœud NUMA regroupe des CPU et un ensemble de mémoire physique.

Un cœur accède à la mémoire de **son nœud** avec la latence locale (par exemple 80-120 ns) et à la mémoire d'un **autre nœud** en traversant l'interconnexion inter-sockets (par exemple 130-220 ns, parfois plus selon la congestion). La bande passante distante est elle aussi plus faible et partagée entre tous les flux qui traversent le lien.

```text
+----------------------+        interconnexion        +----------------------+
| Nœud NUMA 0          |<----------------------------->| Nœud NUMA 1          |
| CPU 0..15, L3        |      (UPI / Infinity Fabric) | CPU 16..31, L3       |
| contrôleur mémoire 0 |                              | contrôleur mémoire 1 |
| DRAM locale 0        |                              | DRAM locale 1        |
+----------------------+                              +----------------------+
   accès local ~80-120 ns                                accès distant ~130-220 ns
```

`numactl -H` affiche la matrice des distances relatives. Une valeur de 10 pour la diagonale et 21 hors diagonale signifie par exemple que l'accès distant est environ deux fois plus coûteux en latence relative. Ces distances sont des indicateurs, pas des nanosecondes absolues : mesurez sur votre machine.

### First-touch : qui touche la page en premier la possède

Un appel `malloc` ou `mmap` réserve surtout de l'**espace virtuel** : aucune page physique n'est choisie immédiatement. La page physique est allouée au **premier toucher** (*first-touch*), c'est-à-dire au premier accès en écriture (ou au premier accès selon le type de mapping), sur le nœud NUMA du cœur qui exécute cet accès.

Conséquence classique : le thread principal, épinglé sur le nœud 0, alloue et initialise un grand tableau, puis lance un thread de travail sur le nœud 1. Les pages sont déjà sur le nœud 0 ; le thread du nœud 1 fera des accès distants pendant toute sa vie. À l'inverse, chaque thread doit allouer et initialiser ses propres buffers sur son nœud, ou une politique mémoire (`mbind`, `set_mempolicy`) doit être appliquée **avant** le premier toucher.

```text
Mauvais :
  thread principal (nœud 0) : malloc + memset(tableau 256 Mio) -> pages sur nœud 0
  thread travail (nœud 1)  : lit/écrit le tableau -> 100 % d'accès distants

Bon :
  thread travail (nœud 1)  : malloc + memset(tableau local) -> pages sur nœud 1
  puis traite ses données   -> accès locaux
```

Les politiques mémoire Linux principales :

| Politique | Effet | Usage typique |
|---|---|---|
| `MPOL_DEFAULT` | suit le comportement local/first-touch | comportement par défaut |
| `MPOL_LOCAL` | alloue sur le nœud du CPU courant | buffer d'un thread local |
| `MPOL_BIND` | alloue uniquement sur les nœuds listés, échoue sinon | garantir la localité |
| `MPOL_PREFERRED` | préfère un nœud, se replie ailleurs si indisponible | souplesse |
| `MPOL_INTERLEAVE` | répartit les pages en tourniquet entre nœuds | bande passante agrégée, latence variable |

`mbind` s'applique à une plage d'adresses, `set_mempolicy` à la politique par défaut du thread. Un cgroup `cpuset` restreint à la fois les CPU (`cpuset.cpus`) et les nœuds mémoire (`cpuset.mems`). Le **NUMA balancing** du noyau (`kernel.numa_balancing`) tente de déplacer pages et threads vers leur nœud d'usage, mais il introduit des défauts de page et des migrations : sur un serveur HFT, on préfère généralement le désactiver et gérer le placement explicitement.

**Erreur fréquente** : `mlock` empêche le swap et l'éviction des pages verrouillées, mais **ne choisit pas le nœud** ; un buffer verrouillé peut parfaitement être sur le nœud distant. De même, agrandir les pages géantes ne rapproche pas la mémoire. **Lien HFT** : allouer, toucher, verrouiller et utiliser chaque buffer sur le nœud de son thread ; placer les IRQ et les files NIC du même côté ; vérifier avec `numactl -H`, `numastat` et `/proc/<pid>/numa_maps` (Modules 5 et 6).

## P.11 Lire les sorties : `lscpu`, `numactl -H`, `perf stat`

Cette section est un mode d'emploi de lecture. Les valeurs sont des exemples typiques ; les vôtres différeront. L'objectif est de savoir repérer la topologie, les caches, le SMT et les premiers indicateurs de performance avant de lancer les TP.

### `lscpu` : la carte du processeur

Exemple : 2 sockets, 8 cœurs physiques par socket, 2 threads par cœur, soit 2 × 8 × 2 = 32 CPU logiques, répartis en 2 nœuds NUMA (un par socket).

```text
Architecture:            x86_64
  CPU op-mode(s):        32-bit, 64-bit
  On-line CPU(s) list:   0-31
Vendor ID:               AuthenticAMD
  Model name:            Exemple 2 sockets x 8 cœurs x 2 threads
    Thread(s) per core:  2
    Core(s) per socket:  8
    Socket(s):           2
    NUMA node(s):        2
    CPU(s):              32
    L1d cache:           1 MiB (32 instances)
    L2 cache:            16 MiB (16 instances)
    L3 cache:            64 MiB (2 instances)
    NUMA node0 CPU(s):   0-15
    NUMA node1 CPU(s):   16-31
    Flags:               ... avx2 avx512f ... la57 pcid pdpe1gb ...
```

Lecture pas à pas :

1. **`CPU(s): 32`** est le nombre de CPU **logiques** visibles (threads matériels). Le calcul est : `Socket(s) × Core(s) per socket × Thread(s) per core = 2 × 8 × 2 = 32`. Vérifiez toujours que ce produit correspond ; sinon, une ligne est interprétée différemment ou la plateforme est virtuelle/hybride. Croisez avec `lscpu -e` plutôt que de deviner.
2. **`Thread(s) per core: 2`** indique que SMT est actif : chaque cœur expose deux threads matériels.
3. **`NUMA node(s): 2`** et `NUMA node0 CPU(s)` donnent la répartition des CPU logiques entre nœuds ; ici le socket 0 est le nœud 0 et le socket 1 le nœud 1.
4. **Caches** : `L1d cache: 1 MiB (32 instances)` signifie 32 instances de L1d dont la somme fait 1 Mio, soit environ 32 Kio par instance. `L2 cache: 16 MiB (16 instances)` correspond à 1 Mio par cœur physique (il y en a 16), et `L3 cache: 64 MiB (2 instances)` à 32 Mio par socket. Il faut lire le nombre d'instances pour connaître la taille par cœur ou par socket, pas seulement le total. La topologie exacte se vérifie avec `lstopo`/`lscpu -e` et le comportement se mesure.
5. **`Flags`** : `avx2`/`avx512f` indiquent les extensions vectorielles utilisables ; `pdpe1gb` indique le support des pages de 1 Gio ; `pcid` indique les identifiants de contexte de processus pour le TLB ; `la57` indique le support d'adresses virtuelles sur 5 niveaux ; `hypervisor` indique que vous êtes dans une machine virtuelle (les compteurs et réglages peuvent être masqués).

Pour voir le détail par CPU logique et repérer les frères SMT :

```bash
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
```

```text
CPU  CORE  SOCKET  NODE  ONLINE
  0     0       0     0     yes
  1     1       0     0     yes
  ...
  8     0       0     0     yes   <- frère SMT du CPU 0 (même CORE, même SOCKET)
  ...
 16     0       1     1     yes
```

Si deux CPU logiques partagent le même `CORE` (et le même `SOCKET`), ce sont des frères SMT : ici 0 et 8, pas nécessairement deux numéros voisins. Deux CPU avec le même `NODE` mais des `CORE` différents sont deux cœurs physiques du même nœud NUMA. Pour une vue graphique, `lstopo` ou `lstopo --of console` affiche l'arbre sockets/cœurs/caches.

### `numactl -H` : les distances et les nœuds

```text
available: 2 nodes (0-1)
node 0 cpus: 0 1 2 ... 15
node 0 size: 257000 MB
node 0 free: 120000 MB
node 1 cpus: 16 17 ... 31
node 1 size: 257000 MB
node 1 free: 118000 MB
node distances:
node   0   1
  0:  10  21
  1:  21  10
```

- **Liste des nodes** : `node 0 cpus` indique quels CPU logiques appartiennent au nœud 0 ; un thread critique doit être placé sur un CPU de ce nœud pour accéder localement à sa mémoire.
- **`size` et `free`** : mémoire totale et libre par nœud. Un nœud peut être plein alors que l'autre est libre ; une politique `MPOL_BIND` sur le nœud plein échouera ou sera contrainte.
- **`node distances`** : distance relative. La diagonale vaut 10 (local) ; 21 en face signifie un accès distant environ deux fois plus coûteux en latence relative. Ce n'est pas une latence en ns, mais cela suffit à repérer le mauvais placement.
- `numactl --show` donne la politique du processus courant ; `numastat` et `numastat -p <pid>` montrent les allocations par nœud (les colonnes `Numa_Hit` et `Numa_Miss` sont parlantes : un `Numa_Miss` élevé signale des accès distants ou une allocation hors politique).
- `numactl --cpunodebind=0 --membind=0 ./app` épingle à la fois les CPU et la mémoire sur le nœud 0. C'est un outil de test et de déploiement, mais il ne remplace pas le first-touch à l'intérieur du processus : un thread créé sur un autre nœud garde sa propre politique.

### `perf stat` : lire les premiers compteurs

```bash
perf stat -e cycles,instructions,branches,branch-misses,cache-references,cache-misses \
  -r 5 taskset -c 4 ./bench
```

```text
 Performance counter stats for 'taskset -c 4 ./bench' (5 runs):

      2,000,000,000      cycles                    #    3.000 GHz
      4,000,000,000      instructions              #    2.00  insn per cycle
        500,000,000      branches                  #  250.000 M/sec
         25,000,000      branch-misses             #    5.00% of all branches
        300,000,000      cache-references          #  150.000 M/sec
         30,000,000      cache-misses              #   10.00% of all cache refs

       0.666666667 seconds time elapsed
```

Lecture pas à pas :

1. **`cycles` / `time elapsed`** donne une fréquence moyenne approximative : ici 2 milliards de cycles en 0,6667 s = 3,0 GHz. Ce n'est pas la fréquence instantanée ; elle mélange les périodes actives et les changements de fréquence. Comparez `cycles` à `ref-cycles` pour une indication relative.
2. **`instructions / cycles`** = IPC. Ici 4 milliards / 2 milliards = **2,0 instructions par cycle**. Ce n'est ni bon ni mauvais en soi : un IPC bas peut venir de dépendances, de cache misses ou de branches ; il faut le croiser avec les autres compteurs et la latence mesurée.
3. **`branch-misses / branches`** = taux de mauvaises prédictions : 25 M / 500 M = **5 %**. Un taux élevé sur un code critique oriente vers la prédiction de branches (P.6 et Module 2).
4. **`cache-misses / cache-references`** : ici 10 %. Attention à la définition générique : selon le CPU, `cache-references` et `cache-misses` peuvent compter la LLC ou un autre niveau. Préférez des événements plus précis (`L1-dcache-load-misses`, `LLC-load-misses`, `dTLB-load-misses`) si disponibles ; vérifiez avec `perf list`.
5. **`-r 5`** répète la mesure 5 fois : regardez la dispersion entre runs, pas seulement la moyenne. Un résultat qui varie de 20 % ne permet pas de conclure à un gain de 5 %.
6. **Événements non supportés** : `<not supported>` ou `<not counted>` signifie que le CPU, le noyau ou la VM n'expose pas le compteur. Ne comparez jamais deux machines sur des compteurs dont la définition diffère.
7. **Permissions** : `perf_event_paranoid` peut refuser la mesure. Sur une machine de test, utilisez `sudo` ou une capability adaptée plutôt que d'abaisser globalement la sécurité en production.
8. **Overhead de mesure** : `perf stat` lit des compteurs matériels et produit peu de perturbation par rapport à un profilage par événements, mais les mesures répétées, l'affichage et le pinning doivent être identiques d'un run à l'autre. Faites un warm-up, figez la fréquence si possible et documentez la charge.

**Exercice rapide de lecture.** Avec les chiffres ci-dessus, calculez : (a) le temps d'un cycle à cette fréquence ; (b) le nombre moyen de cycles par mauvaise prédiction si l'on suppose que les 25 M de branch-misses coûtent chacun 20 cycles ; (c) la part des cycles consommée par ces erreurs. Réponses : (a) 1 / 3 GHz ≈ 0,333 ns ; (b) 25 M × 20 = 500 M cycles de pénalité ; (c) 500 M / 2 000 M = 25 % des cycles. Ce calcul approximatif montre pourquoi une branche imprévisible sur 5 % des branches peut dominer un budget.

**Erreur fréquente** : lire un compteur isolé sans regarder le temps écoulé, la fréquence, le nombre de runs et la définition des événements. **Lien HFT** : `lscpu`/`numactl` servent à placer les threads et les buffers, `perf stat` sert à formuler une hypothèse sur les cycles perdus ; la décision finale reste la distribution de latence mesurée (Module 1 et Module 9).

## P.12 Auto-évaluation et passerelle

Répondez oralement ou par écrit avant de passer au Module 1 :

1. Pourquoi 64 octets s'écrivent-ils `0x40`, et pourquoi une page de 4 Kio s'écrit-elle `0x1000` ?
2. Un cœur à 3 GHz exécute une chaîne dépendante de 900 cycles. Combien de temps cela prend-il ? Et à 2,4 GHz ?
3. Deux CPU logiques `4` et `5` ont le même `CORE` dans `lscpu -e`. Que se passe-t-il si on y place producteur et consommateur ?
4. Quelle est la différence entre latence et débit d'une instruction ? Donnez l'exemple d'une division et d'une addition.
5. Pourquoi quatre accumulateurs peuvent-ils accélérer une boucle dont le nombre d'opérations ne change pas ?
6. Pourquoi un `if` aléatoire coûte-t-il plus cher qu'un `cmov`, et dans quel cas l'inverse est-il vrai ?
7. Que signifie `false sharing` ? Comment le corriger sans casser la localité ?
8. Pourquoi une page de 4 Kio ne couvre-t-elle que 4 Kio dans le TLB, et quel est l'intérêt d'une page de 2 Mio ?
9. Pourquoi un `malloc` suivi d'un `memset` sur le nœud 0 place-t-il les pages sur le nœud 0 ?
10. Que lisent `Thread(s) per core: 2`, `pdpe1gb`, `Numa_Miss` et `branch-misses` ?

**Réponses synthétiques** : (1) 64 = 0x40, 4 096 = 0x1000, car un chiffre hexadécimal = 4 bits. (2) 900 / 3 GHz = 300 ns ; 900 / 2,4 GHz = 375 ns. (3) Ils partagent L1/L2, TLB et ports : contention et latence imprévisible ; placer sur des cœurs physiques distincts. (4) La latence est le temps d'une opération ; le débit est le nombre d'opérations par cycle. Une division a une latence et un coût de port élevés ; une addition est rapide. (5) Elles cassent la chaîne de dépendances et remplissent les ports d'exécution en parallèle. (6) Une branche imprévisible vide le pipeline (15-25 cycles) alors que le `cmov` fait un calcul constant ; si la condition est rarement vraie et bien prédite, la branche est moins coûteuse. (7) Deux variables différentes sur la même ligne de 64 octets écrites par deux cœurs ; aligner/espacer les variables chaudes sur des lignes distinctes. (8) Le TLB stocke des traductions de pages, pas des octets ; une page géante réduit le nombre d'entrées nécessaires. (9) Le first-touch alloue la page physique sur le nœud du CPU qui écrit le premier. (10) SMT actif ; support des pages de 1 Gio ; accès mémoire ayant manqué le nœud local ; proportion de branches mal prédites.

Vous êtes prêt pour le **Module 1 : Latence, débit et déterminisme**, puis le Module 2 qui réutilise directement le pipeline, les branches, la topologie et les caches de ce préliminaire. Gardez ce chapitre ouvert comme glossaire de poche ; les annexes A (glossaire) et D (formulaire) complètent les définitions et les ordres de grandeur.
<!-- DETAIL:FIN -->
