# Avant-propos — mode d'emploi

Ce cours s'adresse à des **ingénieurs systèmes, quant developers, SRE et performance engineers de niveau senior** qui veulent comprendre et maîtriser le comportement d'un serveur de trading à très faible latence : du cycle CPU au paquet réseau, du cache L1 au TLB, du page fault à la politique d'ordonnancement.

Le fil rouge est **la latence de queue dans un système déterministe**. En HFT, la moyenne ne dit presque rien : ce qui compte est la distribution des temps de traitement, en particulier p99, p99.9, p99.99 et le maximum observé aux pires moments (ouverture, pic de volatilité, rafale de market data, migration de page, interruption). Un système peut avoir une latence médiane excellente et perdre de l'argent parce que 0,1 % de ses ordres partent trop tard. Tout le cours tourne autour d'une question : **comment réduire, mesurer et prouver cette queue de distribution sans introduire de risque système ?**

> **Avertissement**
> Les réglages présentés (isolation de cœurs, désactivation de C-states, `isolcpus`, `nohz_full`, `mlock`, huge pages, politiques NUMA, fréquence, mitigations) modifient le comportement d'une machine et parfois sa sécurité ou sa stabilité. Ne les appliquez jamais à l'aveugle sur une machine de production ou mutualisée : testez sur une machine dédiée, documentez chaque changement, mesurez avant/après et vérifiez les exigences de sécurité, de conformité et de support de votre plateforme. Les chiffres cités sont des ordres de grandeur : votre matériel, votre noyau et votre charge décident.

**Durée** : environ 43 h de contenu structuré, TP inclus (5 jours intensifs), dont un préliminaire de 1 h 30 à 2 h pour les bases CPU, plus 1 h 30 d'examen. **Niveau** : avancé, avec un chapitre 0 de mise à niveau progressive. **Dernière mise à jour éditoriale** : décembre 2026.

**Prérequis** : Linux en ligne de commande, notions de C/C++ (variables, pointeurs, compilation), idées générales sur le réseau et les processus. Aucune connaissance préalable de microarchitecture, de pagination, de NUMA ou de `perf` n'est supposée : le chapitre **0 — Préliminaires** introduit binaire/hexadécimal et unités, pipeline, caches, TLB, noyau/utilisateur, IRQ, NUMA et la lecture de `lscpu`, `numactl -H` et `perf stat`. Si vous êtes déjà à l'aise avec ces notions, parcourez le P.12 (auto-évaluation) pour vérifier vos acquis et passez directement au Module 1.

## Comment utiliser ce support

Chaque chapitre suit la même structure : objectifs, mécanismes expliqués, chiffres et formules, exemples de configuration ou de code, pièges, travail pratique guidé, questions de compréhension et éléments de réponse. Les modules 2 à 8 commencent par un bloc **Prérequis et vocabulaire** qui redéfinit les termes nécessaires avant de plonger dans le mécanisme, et leurs programmes/commandes sont accompagnés d'une **lecture pas à pas** (ce que fait chaque ligne, comment lire la sortie, ce qu'il faut mesurer). Les TP supposent un **serveur de test dédié** (idéalement deux sockets NUMA, ou au minimum un CPU avec plusieurs cœurs et SMT configurable), un accès `root`, Linux récent (6.x) et la possibilité de redémarrer avec des paramètres de noyau modifiés. Sur une VM cloud, de nombreux réglages (gouverneur, C-states, TLB, BIOS, isolation) sont masqués ou contrôlés par l'hôte : les TP restent utiles pour comprendre et mesurer, mais les résultats ne sont pas représentatifs d'un serveur bare metal.

Suggestion de progression : lisez le chapitre 0 en entier sans chercher à tout mémoriser, puis gardez-le ouvert comme glossaire de poche. Abordez ensuite les modules dans l'ordre ; chaque module réutilise explicitement les notions du précédent. Pour une session intensive de 5 jours, comptez une demi-journée pour le chapitre 0 et les rappels Linux/outils, puis environ une demi-journée par module, TP compris.

Outils utilisés : `gcc`/`clang`/`g++`, `perf`, `cpupower`, `turbostat`, `numactl`, `numastat`, `taskset`, `chrt`, `lstopo`, `lscpu`, `ethtool`, `trace-cmd`, `bpftrace`, `stress-ng`, `sysstat`. Vérifiez versions et provenance avant de les installer.

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **0 — Préliminaires : les bases CPU indispensables** | Binaire/hexadécimal et unités, cœurs/SMT/socket/CCD, registres et instructions, pipeline, exécution dans le désordre, branches, caches, pagination/TLB, noyau/utilisateur et IRQ, NUMA, lecture de `lscpu`/`numactl -H`/`perf stat` | — (manipulations guidées P.11) |
| **1 — Latence, débit et déterminisme** | Tick-to-trade, percentiles, jitter, TSC, méthodologie de mesure | TP 1 : banc de mesure de latence et d'histogramme |
| **2 — Microarchitecture et topologie** | Pipeline, exécution dans le désordre, prédiction de branches, SMT, topologie NUMA/LLC, mitigations | — |
| **3 — Caches et localité** | Hiérarchie, cohérence, false sharing, alignement, structures, prefetch | TP 2 : cache, alignement, false sharing |
| **4 — TLB et pagination** | Traduction d'adresses, TLB, page walks, huge pages, THP, shootdowns | TP 3 : TLB, 4 Ko vs 2 Mo vs 1 Go |
| **5 — NUMA, allocation et politiques mémoire** | First-touch, `mbind`, `set_mempolicy`, huge pages par nœud, allocateurs, `mlock` | TP 4 : NUMA, first-touch et politiques |
| **6 — Ordonnancement, isolation et IRQ** | EEVDF, temps réel, affinité, `isolcpus`, `nohz_full`, `rcu_nocbs`, IRQ, polling | TP 5 : isolation, bruit système et IRQ |
| **7 — Fréquence, énergie, BIOS et politiques** | P-states, C-states, governors, turbo, fréquence uncore, SMT, BIOS, mitigations | — |
| **8 — Cohérence, concurrence et communication** | Modèle mémoire, atomics, ring buffers, contention, false sharing, NIC/DMA | — |
| **9 — Mesure, profilage et chasse aux latences** | `perf`, PMU, top-down, tracing, histogrammes, coordination, études de cas | — |
| **10 — Concevoir un chemin critique HFT** | Architecture de bout en bout, kernel bypass, NIC, horloges, risque, validation | TP 6 : audit serveur et budget tick-to-trade |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent également un glossaire (A), des checklists et modèles de rapport (B), une bibliographie de sources primaires (C) et un formulaire d'ordres de grandeur et d'aide-mémoire (D).

## Les principes directeurs

1. **Mesurer avant de régler.** Un réglage non mesuré est une croyance. Définissez la métrique, le point de mesure, la charge et le percentile avant de toucher à quoi que ce soit.
2. **La queue de distribution est le produit.** Optimisez p99.9 et le jitter, pas la moyenne d'un benchmark propre.
3. **Un seul changement à la fois.** Sans baseline et sans isolement des variables, vous ne saurez pas ce qui a amélioré ou dégradé le système.
4. **Le déterminisme se construit par soustraction.** Moins d'interruptions, moins d'allocations, moins de partage, moins de migrations, moins de travail non borné sur le chemin critique.
5. **La localité est reine.** Données, code, piles, buffers et interruptions doivent être sur le bon nœud NUMA, le bon cache, le bon cœur, au bon moment.
6. **La pagination est un impôt invisible.** Un TLB miss ou un page fault sur le chemin critique coûte des centaines à des milliers de cycles ; préparez, pré-allouez, pré-touchez.
7. **La concurrence coûte cher.** Ce qui est partagé entre cœurs se paie en cohérence de cache, en invalidation et en attente. Préférez le découpage par cœur et le passage de messages.
8. **La politique système fait partie du code.** Governor, C-states, SMT, IRQ, mitigations et BIOS changent la latence autant qu'une optimisation algorithmique.
9. **Sécurité et latence se arbitrent explicitement.** Désactiver une mitigation ou SMT n'est pas anodin : décision documentée, périmètre dédié, compensation.
10. **La preuve avant l'opinion.** Conservez les configurations, les versions, les histogrammes, les compteurs et les conditions de mesure. Un résultat reproductible vaut mieux qu'un ressenti.

## Édition décembre 2026 : ce qui compte pour ce cours

| Sujet | État pratique | Impact |
|---|---|---|
| Noyaux Linux 6.x | EEVDF, `madvise(MADV_COLLAPSE)`, cgroup v2 mature, `io_uring`, sched_ext en progression | Le ordonnanceur et les politiques mémoire évoluent ; vérifiez le comportement sur votre noyau, ne copiez pas des recettes de 2018 |
| CPU serveurs | Multiples CCD/CCX, LLC non inclusive, 5 niveaux de pagination possibles, 1 Go de pages géantes, SMT | La topologie et le partage de LLC déterminent la latence ; mesurez la topologie réelle avec `lscpu -e` et `lstopo` |
| Mitigations | KPTI, Spectre/Meltdown, MDS/TAA, Retbleed, BHI, GDS/RFDS et successeurs | Leur coût dépend de la charge ; les désactiver est une décision de sécurité, pas un réglage de performance anodin |
| Réseau | NIC 100/200/400 GbE, PTP matériel, RSS/flow steering, kernel bypass (DPDK, OpenOnload/ef_vi, RDMA) | Le chemin réseau et PCIe est souvent le premier poste du budget ; sa localité NUMA compte autant que le CPU |
| Mesure | PMU précises, PEBS/IBS, `perf` top-down, eBPF, horodatage NIC | On peut mesurer finement, mais l'instrumentation elle-même perturbe : choisissez le point de mesure et le coût |
| Menaces | Attaques par canaux auxiliaires, microarchitecture et supply chain | Un serveur de trading est une cible de valeur ; sécurité physique, accès, firmware et mises à jour font partie du système |

> **À retenir**
> - Ce cours vous apprend à **expliquer** une latence par ses causes matérielles et système, puis à la **mesurer** et à la **réduire** sans casser le déterminisme.
> - Les gains les plus rentables viennent rarement d'une micro-optimisation isolée : ils viennent de la suppression des pages faults, des migrations, des interruptions, des partages de cache et des blocages sur le chemin critique.
> - Chaque réglage doit être accompagné de sa justification, de son coût (sécurité, énergie, complexité) et de sa mesure.

# Préliminaires — Les bases CPU indispensables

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

### SMT en pratique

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

**Erreur fréquente** : `mlock` n'empêche pas le swap mais **ne choisit pas le nœud** ; un buffer verrouillé peut parfaitement être sur le nœud distant. De même, agrandir les pages géantes ne rapproche pas la mémoire. **Lien HFT** : allouer, toucher, verrouiller et utiliser chaque buffer sur le nœud de son thread ; placer les IRQ et les files NIC du même côté ; vérifier avec `numactl -H`, `numastat` et `/proc/<pid>/numa_maps` (Modules 5 et 6).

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

Vous êtes prêt pour le **Module 1 — Latence, débit et déterminisme**, puis le Module 2 qui réutilise directement le pipeline, les branches, la topologie et les caches de ce préliminaire. Gardez ce chapitre ouvert comme glossaire de poche ; les annexes A (glossaire) et D (formulaire) complètent les définitions et les ordres de grandeur.

# Module 1 — Latence, débit et déterminisme

> **Objectifs**
>
> - Décomposer la latence d'un système HFT en étapes mesurables : réception, traitement, décision, risque, émission.
> - Distinguer moyenne, médiane, percentiles, jitter, débit et latence de queue, et reconnaître les pièges du *coordinated omission*.
> - Mesurer en nanosecondes ou en cycles avec un coût d'instrumentation maîtrisé (`rdtsc`, `rdtscp`, horloge monotone, horodatage matériel).
> - Construire une baseline reproductible et un budget de latence par étage.
> - Réaliser un banc de mesure minimal qui produit un histogramme exploitable.

**Durée** : 4 h · **Prérequis** : Linux, notions de C/C++ et de réseau · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

Ce module manipule quatre notions que l'on confond souvent : le **débit** (combien d'événements par seconde), la **latence** (combien de temps met un événement), la **latence de queue** (le temps des événements les plus lents) et le **déterminisme** (la régularité de ces temps). Un système peut traiter énormément d'événements en moyenne tout en étant inutilisable en HFT si 0,1 % de ses décisions arrivent trop tard. Pensez à un péage autoroutier : augmenter le nombre de voies améliore le débit, mais si un camion bloqué immobilise une voie pendant une minute, les voitures qui arrivent à ce moment subissent une latence de queue que la moyenne ne montre pas.

La chaîne **tick-to-trade** est le chemin complet entre la réception d'un message de marché et l'envoi d'un ordre. Chaque étage (NIC, pile réseau, décodage, carnet, stratégie, risque, émission) ajoute sa propre latence et sa propre variabilité. Un budget en médianes ne donne qu'une intuition du coût typique : les queues de chaque étage se combinent et peuvent se déclencher ensemble lors d'une rafale. La **loi de Little** relie le nombre d'éléments en cours, le débit et le temps de séjour ; elle explique pourquoi un étage qui ralentit accumule une file même si le débit d'entrée n'a pas changé.

Les percentiles décrivent la distribution : p50 est le cas typique, p99.9 les pires instants fréquents. Leur estimation dépend du nombre d'échantillons : mesurer un p99.9 sur 500 événements revient à regarder le hasard. Enfin, le **coordinated omission** est un biais de mesure : si le générateur attend la réponse avant d'envoyer l'événement suivant, il « omet » les événements qui auraient dû arriver pendant une pause et sous-estime gravement la queue. Le module apprend donc à définir la métrique, choisir le point de mesure et publier la distribution complète avant d'optimiser quoi que ce soit.

## 1.1 Pourquoi la latence gagne

Dans un marché électronique, la valeur d'une information décroît avec le temps. Un signal qui prédit un mouvement de prix pendant quelques microsecondes ne vaut rien s'il est exploité après la disparition de l'opportunité. Pour un teneur de marché, être plus lent qu'un concurrent signifie :

- **perdre la file d'attente** (*queue position*) : le prix affiché n'est plus le vôtre en premier, donc vous ne recevez pas l'exécution au moment où le marché bouge ;
- **subir la sélection adverse** : vos ordres sont exécutés précisément quand le prix va contre vous, parce que les acteurs plus rapides ont déjà annulé ou décalé les leurs ;
- **laisser fuir l'alpha** : un signal d'arbitrage ou de *momentum* se périme en quelques dizaines de microsecondes.

En HFT, la compétition n'est pas seulement « qui a le meilleur modèle » : c'est **qui traite l'événement le plus tôt, avec le moins de variance**. Un système dont la latence médiane est de 2 µs mais qui produit des pics à 80 µs une fois par minute perdra sur les moments qui comptent, car les pics arrivent justement lors des rafales de marché, des changements de volatilité et des événements réseau.

Le mécanisme économique derrière cette course est simple à formaliser. Le carnet d'ordres d'une bourse est un objet séquentiel : les messages sont horodatés et traités dans un ordre total par le matching engine. À un niveau de prix donné, la priorité est d'abord le temps d'arrivée, puis éventuellement le volume. Deux participants qui envoient un ordre au même prix à 3 µs d'intervalle n'ont pas une chance « presque égale » : le premier est dans la file, le second attend derrière. Si le flux suivant consomme la liquidité, le premier est exécuté et le second non. De même, lorsqu'un ordre de marché arrive, les teneurs de marché plus rapides annulent leur quote avant que le prix ne traverse ; le teneur plus lent voit son ordre exécuté précisément au moment où le prix devient défavorable. La latence n'est donc pas une qualité abstraite : elle détermine la probabilité d'être au bon endroit de la file et d'éviter la sélection adverse. C'est pour cela qu'on raisonne en **distribution conditionnelle aux moments actifs** : la latence pendant une rafale compte davantage que la latence pendant un marché calme, et un percentile global mélangeant les deux peut masquer le comportement critique.

La latence a donc deux composantes à optimiser séparément :

1. **La latence centrale** (médiane, p50) : elle reflète le coût moyen du chemin critique — nombre d'instructions, accès mémoire, appels système, copies.
2. **La queue de latence** (p99, p99.9, p99.99, max) et le **jitter** : ils reflètent les événements rares et non déterministes — interruption, page fault, migration de tâche, compaction mémoire, TLB shootdown, lock contention, changement de fréquence, contention de bande passante.

> **Piège — optimiser la moyenne**
> Un benchmark qui affiche « latence moyenne : 1,8 µs » ne dit rien sur la queue. Un système peut améliorer sa moyenne en supprimant du travail sur les cas fréquents tout en dégradant les pics (par exemple en déclenchant des réveils du noyau ou des allocations sur les cas rares). Publiez toujours une distribution, au minimum p50, p99, p99.9 et max, avec le nombre d'échantillons et la durée de la mesure.

## 1.2 La chaîne tick-to-trade

Le chemin critique type d'un système de trading se décompose en étages. Les durées sont des ordres de grandeur à remplacer par vos mesures ; elles servent à raisonner sur les budgets.

```text
Marché / bourse
   │  paquet réseau (ordre, trade, quote, statut)
   ▼
[1] NIC + PCIe + DMA ──────────────── réception dans un buffer mémoire
   ▼
[2] Kernel bypass / pile réseau ───── polling, désencapsulation, timestamp
   ▼
[3] Ring buffer RX → parseur ─────── décodage binaire (SBE, FIX, ITCH, etc.)
   ▼
[4] Carnet d'ordres ───────────────── mise à jour du libro, événements
   ▼
[5] Stratégie ─────────────────────── calcul de signal, décision
   ▼
[6] Risque pré-trade ─────────────── limites, expositions, kill switch
   ▼
[7] Génération d'ordre ────────────── encodage, numéro de séquence
   ▼
[8] Ring buffer TX → NIC ──────────── transmission, horodatage sortie
   ▼
Bourse
```

Chaque frontière est un point de mesure potentiel : avant/après un ring buffer, à l'entrée et à la sortie du parseur, avant et après la décision. Un **budget tick-to-trade** se construit de bas en haut :

| Étage | Budget cible (exemple) | Poste de latence dominant | Levier principal |
|---|---|---|---|
| NIC/PCIe/DMA | 300-800 ns | latence PCIe, traitement NIC, coalescence | régler la NIC, le polling, la localité |
| Pile réseau / bypass | 200-700 ns | interruptions, copies, syscalls | kernel bypass, busy polling, IRQ sur le bon cœur |
| Décodage | 150-500 ns | accès mémoire, branches, format | parseur sans allocation, données compactes |
| Carnet | 200-800 ns | cache misses, pointeurs, contention | structures compactes, localité, sharding |
| Stratégie | 100-1000 ns | calcul, branches, appels | code droit, pas d'allocation, pas de lock |
| Risque | 50-300 ns | accès partagés, atomicité | état local, règles bornées |
| Émission + NIC | 300-800 ns | encodage, ring, porte, PCIe | émission directe, batching maîtrisé |

La somme d'un budget réaliste se situe aujourd'hui souvent entre **1 et 5 µs** pour un chemin critique très optimisé, et entre **10 et 100 µs** pour un système classique en espace utilisateur avec pile noyau. Les acteurs les plus rapides descendent sous la microseconde sur certaines étapes grâce à du matériel dédié (FPGA, NIC intelligente), mais le coût d'ingénierie et de validation croît brutalement.

Prenons un scénario chiffré pour voir comment les étages se composent réellement. Supposons un chemin kernel bypass sur un serveur colocalisé : réception NIC et DMA 350 ns, polling et désencapsulation 250 ns, décodage binaire 300 ns, mise à jour du carnet 450 ns, décision de stratégie 200 ns, contrôle de risque 100 ns, encodage et émission 350 ns. La somme des médianes vaut 2 000 ns, soit 2 µs. Ce chiffre n'est pas la latence p99. Chaque étage a sa propre queue : si la mise à jour du carnet rate la LLC dans 1 % des cas et coûte alors 2 µs de plus, et si le décodage subit un défaut de page ou une IRQ à 5 µs une fois sur mille, la somme des queues ne s'additionne pas linéairement mais le p99 du chemin complet se situe plutôt autour de 5 à 8 µs, et le p99.9 peut dépasser 20 µs. Autrement dit, un budget en médianes donne une intuition du coût moyen, pas une garantie sur la queue. Pour dimensionner un SLA, il faut mesurer la distribution **par étage** sur la même charge, puis vérifier empiriquement la distribution de bout en bout : les queues ne sont pas indépendantes, et un même événement (une migration de page, une rafale de marché) peut dégrader plusieurs étages à la fois.

La **loi de Little**, $L = \lambda W$, donne un deuxième outil de raisonnement. Si un flux de 100 000 messages par seconde traverse un étage dont le temps de séjour moyen est de 20 µs, le nombre moyen d'éléments en cours vaut $100\,000 \times 20\cdot10^{-6} = 2$. Si la latence double à cause d'une contention, le nombre en vol double à débit constant ; si le débit entrant reste le même alors que le service ralentit, la file d'attente croît au rythme de la différence entre arrivées et départs. Un buffer dimensionné pour « le débit moyen » sans marge de latence se remplit donc pendant les rafales, et une fois plein, la politique de rejet ou de blocage détermine la perte. La loi de Little ne prédit pas la forme de la queue, mais elle relie trois grandeurs que l'on peut mesurer séparément : débit, temps de séjour et occupation.

**Débit ou latence ?** On ne peut pas maximiser les deux au même moment. Le *batching* (traiter 10 paquets à la fois) améliore le débit et l'efficacité CPU mais ajoute l'attente du dernier paquet du lot. Le polling permanent (`busy polling`) réduit la latence de réveil mais consomme un cœur entier et de l'énergie. En HFT, on privilégie la latence **bornée** et le débit **suffisant** : traiter un flux soutenu sans construire de files qui explosent en cas de rafale. La **loi de Little** rappelle que le nombre moyen d'éléments dans un système est le produit du débit par le temps de séjour : si le temps de séjour double, la file double à débit constant, jusqu'à saturation.

## 1.3 Les métriques qui comptent

### Distribution et percentiles

Soit une série de $N$ mesures de latence triées $t_{(1)} \le \dots \le t_{(N)}$. La médiane est $t_{(N/2)}$, le p99 est la valeur en dessous de laquelle 99 % des mesures tombent, le p99.9 la valeur à 99,9 %, etc. **Le maximum seul est fragile** (un seul échantillon peut être aberrant), mais un maximum proche du p99.99 signale une queue lourde structurelle.

| Métrique | Ce qu'elle raconte | Piège |
|---|---|---|
| Moyenne | Coût moyen | Masque complètement les pics |
| p50 | Comportement typique | Rassure à tort sur les rafales |
| p99 / p99.9 | Expérience des pires instants fréquents | Nécessite assez d'échantillons pour être stable |
| p99.99 / max | Événements rares : OOM, compaction, IRQ | Très sensible au volume et à la charge |
| Écart-type | Dispersion globale | Suppose une distribution gaussienne, faux ici |
| Jitter | Variation d'une mesure à l'autre ou de l'intervalle entre événements | Sensible à la définition utilisée |

**Combien d'échantillons ?** Pour estimer un p99.9 de façon raisonnable, il faut au moins plusieurs milliers d'observations, idéalement des dizaines de milliers ou plus. Un p99.99 stable demande des centaines de milliers d'échantillons sur des heures. Si vous mesurez 500 ordres, le p99.9 est la 1re ou la 2e pire valeur : vous ne mesurez pas le p99.9, vous mesurez le hasard.

Le calcul derrière cette règle est utile à refaire. Pour un quantile $q$, le nombre d'observations attendues au-dessus du seuil est $N(1-q)$. Avec $N = 10\,000$ et $q = 0{,}999$, on attend environ 10 observations dans la queue : l'estimation de la valeur du percentile est encore bruitée, mais l'ordre de grandeur de la queue est visible. Avec $N = 1\,000\,000$, on en attend 1 000, et une variation de quelques dizaines d'exceptions ne déplace plus beaucoup le seuil. Avec $N = 500$, on attend 0,5 observation : le « p99.9 » tombe sur le maximum ou l'avant-dernier maximum, et changer un seul événement le déplace arbitrairement. En pratique, les percentiles élevés ne sont pas des propriétés intrinsèques du code mais des statistiques d'échantillon : publiez toujours $N$, la durée de la fenêtre, la charge et le seuil exact utilisé pour la troncature éventuelle des valeurs aberrantes. Si vous tronquez les latences à 1 ms dans l'histogramme, dites-le, car cela change la lecture de la queue.

Un exemple de *coordinated omission* permet de mesurer l'ampleur du biais. Un générateur envoie une requête toutes les 100 µs pendant 10 secondes, soit 100 000 requêtes. Une pause de 10 ms survient : pendant cette pause, 100 échéances ne sont jamais émises si le générateur attend chaque réponse. Le système enregistre 99 900 requêtes avec une latence normale et une seule requête avec une latence de 10 ms. Sur 100 000 échantillons, le p99.9 correspond aux 100 observations les plus élevées : avec la mesure biaisée, une seule valeur élevée est disponible et le seuil estimé reste proche des latences normales, alors qu'une mesure corrigée produirait 100 échantillons à 10 ms et placerait le p99.9 dans cette queue. Le biais peut ainsi déplacer le p99.9 d'un facteur plusieurs sans qu'aucune requête n'ait été perdue. La correction consiste à enregistrer pour chaque échéance planifiée l'heure prévue et l'heure réelle de traitement : la latence corrigée est l'heure de fin moins l'heure prévue, et les échéances manquées produisent des échantillons de latence élevée même si aucune requête n'a été envoyée.

### Coordinated omission et boucles de mesure

Le **coordinated omission** se produit quand le système est ralenti par une pause et que la mesure « saute » les événements qui auraient dû arriver pendant cette pause. Exemple classique : un générateur envoie un tick toutes les 100 µs et attend la réponse avant d'envoyer le suivant. Si une pause de 10 ms survient, le générateur n'envoie rien pendant la pause, et l'histogramme enregistre une seule latence élevée au lieu des 100 événements manqués. La queue de latence est sous-estimée.

Solution : mesurer en **boucle ouverte** (générer ou recevoir à intervalle planifié et horodater l'heure prévue et l'heure réelle) ou corriger les mesures en enregistrant l'écart entre l'échéance et l'événement traité. En production, l'horodatage matériel du NIC et l'horodatage applicatif donnent deux points fiables ; le reste est une estimation de la file d'attente.

### Latence de service, latence d'attente, latence de bout en bout

Trois mesures différentes sont souvent mélangées :

- **Latence de traitement** : temps CPU entre le début et la fin d'une fonction (par exemple le parseur). Utile pour optimiser un étage, insuffisante pour juger l'expérience.
- **Latence d'attente** : temps passé dans une file avant d'être traité. C'est ici que le batching, le manque de cœurs ou une pause GC/logging se voient.
- **Latence de bout en bout** : de l'événement externe (timestamp NIC à l'entrée de la bourse) à l'effet externe (timestamp NIC de sortie ou acquittement bourse). C'est la seule qui compte pour le P&L, mais elle exige une horloge comparable entre les points.

## 1.4 Mesurer des nanosecondes

### TSC : le compteur de cycles de référence

Sur x86, le **Time Stamp Counter** (`rdtsc`) est un compteur 64 bits incrémenté à une fréquence constante (`constant_tsc`, `nonstop_tsc`). Ce n'est pas exactement le nombre de cycles du cœur à chaque instant : il suit une fréquence de référence, alors que le cœur peut « turboter » ou changer de fréquence. Pour convertir des cycles TSC en nanosecondes, on mesure la fréquence TSC une fois au démarrage, ou on récupère la valeur dans `/proc/cpuinfo` / `dmesg`.

```cpp
#include <x86intrin.h>
#include <cstdint>

inline uint64_t tsc_begin() {
    _mm_lfence();            // empêche la réordonnancement avant rdtsc
    return __rdtsc();
}
inline uint64_t tsc_end() {
    uint64_t t = __rdtscp(nullptr);  // rdtscp est partiellement sérialisant
    _mm_lfence();
    return t;
}
```

Pour mesurer une petite fonction, le coût de l'horodatage lui-même (quelques dizaines de cycles) doit être soustrait ou rendu négligeable. `rdtsc` peut être réordonné par le processeur autour de la charge mesurée ; `lfence` avant/après ou `rdtscp` limite ce réordonnancement. Pour des intervalles de quelques nanosecondes, la précision est mauvaise ; pour des fonctions de centaines de cycles, elle est excellente.

Ce point mérite d'être détaillé car il est la source d'erreurs systématiques dans les benchmarks. Le TSC est un compteur matériel qui compte à la fréquence nominale du processeur (par exemple `TSC_MHz = 2500`), pas à la fréquence instantanée du cœur. Un cœur qui tourne à 3,8 GHz exécute environ 1,52 cycle cœur par tick TSC ; à 2,2 GHz, il en exécute 0,88. Quand vous lisez `rdtsc` avant et après une fonction, la différence est en ticks TSC, et `delta_ticks / 2.5` donne des nanosecondes si le TSC est bien 2,5 GHz. En revanche, si vous voulez comparer au nombre de cycles d'exécution du cœur, il faut multiplier par le rapport de fréquences ou lire les compteurs PMU `cycles` et `ref-cycles` : `ref-cycles` suit la fréquence de référence, `cycles` celle du cœur. Un même code de 1 000 cycles cœur dure 263 ns à 3,8 GHz et 455 ns à 2,2 GHz ; exprimé en ticks TSC à 2,5 GHz, il mesure respectivement 658 et 1 138 ticks. C'est pourquoi un benchmark qui change de fréquence sans le dire semble « ralentir » alors que le nombre de cycles est identique. Le coût de `lfence` et de `rdtscp` lui-même est de l'ordre de quelques dizaines de cycles ; pour une fonction de 200 cycles, l'instrumentation peut représenter 10 à 30 % du temps mesuré. Mesurez le coût d'une paire vide (`begin(); end();`) et soustrayez-le, ou évitez d'instrumenter chaque itération si la fonction est très courte. Attention aussi au fait que `rdtsc` n'est pas une barrière de mémoire complète : sans `lfence`, le CPU peut charger des données de la fonction avant la lecture du compteur, ce qui sous-estime la latence des accès mémoire justement là où on veut la mesurer.

**TSC et fréquence :** `perf stat` distingue `cycles` (cycles du cœur) et `ref-cycles` (référence). Un code qui prend 1 000 cycles à 2,5 GHz dure 400 ns ; le même code à 3,8 GHz dure 263 ns. Si le governor change de fréquence pendant la mesure, vos résultats deviennent incomparables. Pour les benchmarks, fixez la fréquence ou verrouillez le gouvernor (Module 7), et documentez la fréquence réelle (`turbostat` donne la fréquence effective).

### Horloge monotone et horodatage matériel

`clock_gettime(CLOCK_MONOTONIC_RAW, ...)` est implémenté via vDSO : pas d'appel système, mais un coût de l'ordre de 15-30 ns et une précision dépendante de la source d'horloge. Pour le P&L et la corrélation avec la bourse, la référence est l'**horodatage matériel** : NIC avec PTP, commutateurs et horloges de bourse. Il faut alors soigner la synchronisation (PTP, phc2sys, vérification de l'offset et de la dérive) et savoir quel timestamp est pris (avant/après la désérialisation, à la sortie du PHY, etc.).

**Le coût de l'instrumentation** : écrire un timestamp dans un tableau à chaque événement ajoute un accès mémoire, parfois un défaut de cache, et peut changer le comportement du code. En production, on échantillonne, on agrège dans des compteurs par cœur, ou on enregistre dans un ring buffer dédié à un cœur de télémétrie. En benchmark, on peut mesurer chaque itération mais on vérifie que le résultat ne dépend pas de la mesure (comparer avec/sans instrumentation).

## 1.5 Construire une baseline reproductible

Une mesure isolée ne vaut rien. Une baseline doit documenter :

| Élément | À noter |
|---|---|
| Matériel | CPU, microcode, BIOS, sockets, NUMA, SMT, RAM (fréquence, canaux), NIC, disque |
| Noyau | Version, paramètres de boot (`/proc/cmdline`), mitigations actives, modules |
| Politiques | Governor, C-states, turbo, `isolcpus`, `nohz_full`, IRQ, THP, huge pages, `numa_balancing` |
| Logiciel | Commit, options de compilation (`-O3`, `-march=native`, LTO), versions des bibliothèques |
| Charge | Débit, taille des messages, nombre de flux, durée, taux de rafale, warmup |
| Méthode | Boucle ouverte/fermée, point de mesure, nombre d'échantillons, pinning, fréquence effective |

**Protocole minimal** : (1) isoler la machine de toute charge non nécessaire ; (2) épingler le processus de mesure et la cible sur des cœurs dédiés ; (3) fixer la fréquence ou mesurer la fréquence à chaque run ; (4) faire un warmup suffisant pour charger le code et les données ; (5) alterner A/B (A, B, A, B) pour annuler la dérive thermique et les effets de cache ; (6) répéter le run et publier la variabilité entre runs ; (7) conserver les histogrammes bruts.

Le warm-up n'est pas une formalité : au premier passage, le code et les données froides paient des défauts de page, des remplissages de TLB, des chargements de lignes dans L1/L2/L3 et l'entraînement des prédicteurs de branche. Sur un banc de 20 000 itérations, les premières centaines d'itérations peuvent être deux à dix fois plus lentes et contaminer le p99 si elles sont incluses. Le nombre d'itérations de chauffe doit couvrir au moins la taille des structures utilisées et laisser les préfetcheurs stabiliser leur état. Inversement, un warm-up trop long peut masquer une pathologie réelle (par exemple une allocation paresseuse qui ne se produit qu'au premier événement) : si le comportement en production inclut des démarrages à froid ou des reprises après incident, mesurez aussi ce cas séparément. L'alternance A/B/B/A répond à un autre biais : la fréquence et la température dérivent au cours d'une session, et un run A toujours en premier peut sembler plus rapide grâce à un turbo plus élevé ou des caches plus propres. Enfin, comparez toujours la dispersion entre runs à l'écart que vous cherchez à mesurer : un gain de 5 % sur un banc dont la variabilité inter-runs est de 10 % n'est pas démontré. Pour les microbenchmarks, publiez au minimum la médiane, le p99 et l'écart entre le meilleur et le pire run dans des conditions documentées ; pour les mesures de production, conservez les histogrammes bruts afin de pouvoir recalculer les percentiles et détecter une dérive de distribution.

> **Piège — le banc qui mesure le banc**
> Un benchmark qui alloue dynamiquement, écrit sur stdout, fait des appels système ou mesure avec une horloge coûteuse sur chaque événement mesure surtout le coût de son instrumentation. Vérifiez que la latence observée ne s'effondre pas quand vous retirez l'instrumentation, et que l'ordre de grandeur est cohérent avec le nombre d'instructions et les accès mémoire attendus.

## 1.6 TP 1 — Banc de mesure de latence et d'histogramme

**Objectif** : écrire un petit banc qui mesure la latence d'une fonction et produit un histogramme en percentiles, sur un cœur épinglé.

**Étape 1 — Préparer la machine.** Vérifiez la topologie et la fréquence.

```bash
lscpu -e
cat /proc/cmdline
cpupower frequency-info | head -30
taskset -pc $$
```

Notez un cœur isolé (par exemple le CPU 4) que vous utiliserez pour le banc. Pour un premier TP, contentez-vous d'épingler le processus avec `taskset -c 4` ; l'isolation complète sera vue au Module 6.

**Étape 2 — Écrire le banc.** Le programme suivant mesure une fonction de hachage ou une somme de tableau, collecte des milliers d'échantillons et imprime un histogramme logarithmique simple.

```cpp
#include <x86intrin.h>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <vector>

static inline uint64_t begin() { _mm_lfence(); return __rdtsc(); }
static inline uint64_t end()   { uint64_t t = __rdtscp(nullptr); _mm_lfence(); return t; }

// Travail à mesurer : remplacez par votre fonction.
__attribute__((noinline))
uint64_t work(uint64_t x, const uint64_t* data, size_t n) {
    for (size_t i = 0; i < n; ++i) x = (x ^ data[i]) * 1099511628211ULL;
    return x;
}

int main() {
    const size_t N = 20000;
    std::vector<uint64_t> data(4096, 0x9e3779b97f4a7c15ULL);
    std::vector<uint64_t> samples; samples.reserve(N);
    uint64_t x = 1;
    for (int i = 0; i < 2000; ++i) x ^= work(x, data.data(), data.size()); // warmup
    for (size_t i = 0; i < N; ++i) {
        uint64_t a = begin();
        x ^= work(x, data.data(), data.size());
        uint64_t b = end();
        samples.push_back(b - a);
    }
    std::sort(samples.begin(), samples.end());
    auto pct = [&](double p) { return samples[(size_t)(p * (samples.size() - 1))]; };
    double tsc_ghz = 2.5; // mesurez la vôtre !
    printf("tsc_ghz=%.3f  p50=%.0f cyc (%.0f ns)  p99=%.0f cyc (%.0f ns)  p99.9=%.0f cyc  max=%.0f cyc\n",
           tsc_ghz,
           (double)pct(0.50), pct(0.50) / tsc_ghz,
           (double)pct(0.99), pct(0.99) / tsc_ghz,
           (double)pct(0.999), (double)pct(1.0));
    return 0;
}
```

Compilez et exécutez :

```bash
g++ -O3 -march=native -std=c++20 bench.cpp -o bench
taskset -c 4 ./bench
taskset -c 4 ./bench
```

**Résultat attendu** : des valeurs de l'ordre de quelques centaines à quelques milliers de cycles selon la taille du tableau, avec un p99 proche du p50 si rien ne perturbe le banc. Si vous observez des pics à 10 000-50 000 cycles, cherchez : fréquence variable, contention, IRQ sur le cœur, migration (vérifiez avec `taskset -pc`), défauts de cache du warmup, ou compilateur qui a supprimé/transformé le travail.

**Étape 3 — Faire varier la charge.** Réduisez `data.size()` à 64 puis augmentez à 1 000 000 d'éléments. Que devient la latence ? Pourquoi ? (Indice : L1/L2/L3, TLB, DRAM.)

**Étape 4 — Instrumenter sans mesurer.** Enregistrez la fréquence effective avec `turbostat --show Bzy_MHz` ou `perf stat -e cycles,ref-cycles` pendant le run. Refaites le run avec le gouvernor `performance` (si vous pouvez) et comparez les cycles, pas seulement les nanosecondes.

**Critères de réussite** : vous savez convertir cycles TSC en ns, vous avez produit un histogramme, vous avez vérifié l'épinglage et la fréquence, et vous pouvez expliquer l'écart entre deux runs.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Temps négatif ou aberrant | `rdtsc` non sérialisé, migration, TSC instable | `lfence`/`rdtscp`, épinglage, vérifier `constant_tsc` |
| Latence multipliée par 2-3 | Fréquence du cœur changée, turbo | Fixer le gouvernor ou mesurer `cycles` et la fréquence |
| Pics réguliers | IRQ, tick noyau, tâche de fond | Isoler les cœurs (Module 6), surveiller `/proc/interrupts` |
| Code trop rapide | Compilateur a optimisé le travail | `noinline`, `asm volatile("" : "+r"(x))`, lire le résultat |
| p99.9 identique au max | Trop peu d'échantillons | Augmenter N ou mesurer plus longtemps |

## 1.7 Vérifiez votre compréhension

1. Pourquoi la latence moyenne est-elle une métrique trompeuse pour un système HFT ?
2. Qu'est-ce que le *coordinated omission* et comment le corriger ?
3. Quelle est la différence entre un cycle TSC et un cycle du cœur ? Pourquoi faut-il mesurer la fréquence pour convertir des cycles en nanosecondes ?
4. Pourquoi un p99.9 estimé sur 500 événements n'est-il pas fiable ?
5. Que mesure la loi de Little et quel est son intérêt pour dimensionner une file ?
6. Citez trois éléments à documenter dans une baseline de performance.

**Éléments de réponse**

1. Parce que la queue de distribution (p99.9, pire cas) détermine les pertes lors des rafales et des pics de volatilité :
    - Des pics rares peuvent dominer le P&L alors que la moyenne reste basse.

2. Le générateur cesse d'envoyer pendant une pause et ne mesure qu'une seule latence élevée au lieu de toutes les échéances manquées :
    - Il faut mesurer en boucle ouverte ou enregistrer l'écart entre l'échéance prévue et l'événement traité.

3. Le TSC suit une fréquence de référence constante, tandis que le cœur peut changer de fréquence (turbo, P-states).
    - Convertir des cycles en ns exige la fréquence effective, ou mesurer en cycles et documenter la fréquence.

4. Parce que le p99.9 tomberait sur la 1re ou 2e valeur extrême d'une série trop courte : c'est un maximum déguisé, très instable statistiquement.

5. Le nombre moyen d'éléments dans un système est le débit multiplié par le temps de séjour :
    - À débit constant, une hausse de la latence fait croître la file, ce qui permet de dimensionner les buffers et de détecter les points de saturation.

6. Matériel/BIOS/microcode, version du noyau et paramètres de boot, politiques CPU (governor, C-states, turbo), options de compilation, charge et méthode de mesure, fréquence effective, point de mesure et nombre d'échantillons.


> **À retenir**
> - Optimisez **la distribution**, pas la moyenne : p50, p99, p99.9, p99.99, jitter, et le contexte de mesure.
> - **Mesurez avant de régler** et documentez la fréquence, l'isolation, la charge et le point de mesure.
> - Le **budget tick-to-trade** se construit étage par étage ; chaque étage a un poste dominant et un levier.
> - Le coût de l'instrumentation et le *coordinated omission* peuvent fausser complètement vos conclusions.

# Module 2 — Microarchitecture et topologie

> **Objectifs**
>
> - Comprendre où passent les cycles : front-end, exécution hors ordre, prédiction de branches, accès mémoire et ports d'exécution.
> - Lire la topologie réelle d'un serveur (sockets, nœuds NUMA, cœurs, SMT, LLC, CCD/CCX) et en déduire les placements à éviter.
> - Expliquer le coût des mitigations matérielles (Spectre, Meltdown, MDS/TAA, etc.) et les arbitrages sécurité/latence.
> - Identifier les réglages BIOS/firmware qui changent la latence et le jitter.
> - Lire les grands indicateurs PMU (IPC, stalled cycles, top-down) pour orienter une optimisation.

**Durée** : 3 h 30 · **Prérequis** : Module 1 · **TP associé** : aucun (à intégrer au TP 6).

## 2.0 Comprendre les concepts

### Prérequis et vocabulaire

Avant d'entrer dans le détail, fixons les termes employés dans tout le module. Si l'un d'eux vous est inconnu, le chapitre **Préliminaires** (P.2 à P.7) le reprend avec des exemples chiffrés.

| Terme | Définition simple dans ce module |
|---|---|
| **µop** (micro-opération) | opération interne élémentaire en laquelle le CPU décompose une instruction x86. Le front-end en fournit, les ports en exécutent. |
| **Front-end** | partie du cœur qui cherche, prédit, décode et alimente en µops : BTB, prédicteur, cache d'instructions, µop cache. |
| **Back-end** | partie qui renomme, ordonne, exécute et retire : registres physiques, ROB, ports d'exécution, unités mémoire. |
| **ROB** (*Reorder Buffer*) | fenêtre circulaire qui suit les µops en vol et impose un retrait dans l'ordre du programme ; sa taille borne le parallélisme visible. |
| **Renommage** | remplacement du registre architectural (`rax`, etc.) par un registre physique pour éliminer les fausses dépendances WAW/WAR. |
| **Port d'exécution** | unité spécialisée (ALU, multiplicateur, chargement, branche, magasin) ; plusieurs µops qui visent le même port attendent. |
| **IPC** (*instructions per cycle*) | instructions retirées divisées par cycles ; indicateur de remplissage du pipeline, pas une cible en soi. |
| **Top-down** | classification des cycles en retire, bad speculation, front-end bound et backend bound, disponible via `perf stat --topdown` ou les compteurs `topdown.*` selon CPU. |
| **SMT** | deux threads matériels partageant un cœur physique, ses caches L1/L2, son TLB et ses ports d'exécution. |
| **LLC** | cache de dernier niveau (souvent L3), partagé par les cœurs d'un socket, d'un CCD ou d'une tranche selon la plateforme. |
| **CCD / CCX** | bloc de cœurs avec sa propre tranche de L3 chez AMD (CCD = die, CCX = complexe de cœurs) ; deux cœurs de CCD différents ne partagent pas la L3. |
| **NUMA** | mémoire non uniforme : chaque socket ou groupe de cœurs a son contrôleur mémoire ; l'accès distant est plus lent. |
| **Mitigation** | correctif matériel/microcode/noyau qui réduit une attaque par canal auxiliaire (KPTI, retpoline, IBRS/eIBRS, STIBP, vidages MDS, etc.) au prix d'un coût variable. |
| **PCID** | identifiant de contexte dans le TLB qui permet de conserver des traductions de plusieurs processus et d'éviter un vidage complet lors d'un changement de contexte. |

Un cœur moderne fonctionne comme une chaîne de montage : le **front-end** fournit un flux d'instructions décodées, le **renommage** élimine les fausses dépendances, l'**exécution hors ordre** lance les opérations dès que leurs données sont prêtes, puis le **retirement** valide le résultat dans l'ordre du programme. Cette organisation explique pourquoi deux codes équivalents en nombre d'instructions peuvent avoir des temps très différents : ce qui compte est la **chaîne de dépendances** et la disponibilité des données, pas seulement l'IPC.

La **prédiction de branches** évite d'attendre une décision conditionnelle ; quand elle se trompe, le pipeline est vidé et une branche imprévisible coûte des dizaines de cycles. L'**IPC** (instructions par cycle) est un symptôme utile mais pas une cible : un code à fort IPC peut être plus lent qu'un code plus court et bien parallélisé. L'analyse **top-down** classe le temps perdu en front-end, bad speculation, backend d'exécution ou mémoire, ce qui indique où agir.

La **topologie** transforme ce modèle en contraintes physiques. Deux threads logiques SMT partagent un cœur et ses caches ; deux cœurs d'un même socket partagent la LLC ; deux sockets ont des mémoires locales distinctes (NUMA). Enfin, les **mitigations** matérielles (KPTI, Spectre, MDS) ont un coût qui dépend du nombre de transitions noyau/utilisateur et de changements de contexte : elles ne se résument pas à un pourcentage constant. Comprendre ces mécanismes permet de lire `perf` et `lscpu` comme une carte du système, pas comme une liste de réglages.

## 2.1 Où passent les cycles

Un cœur moderne n'exécute pas les instructions dans l'ordre du programme. Il découpe les instructions x86 en **micro-opérations** (µops), les renomme, les place dans une fenêtre d'exécution hors ordre (ROB, *reorder buffer*), les exécute dès que leurs opérandes sont prêtes sur des ports d'exécution parallèles, puis les valide dans l'ordre. Comprendre ce pipeline permet de savoir pourquoi deux codes qui « font la même chose » ont des latences différentes.

Les grandes étapes :

1. **Front-end** : prédiction de branche (BTB, prédicteur directionnel), cache d'instructions, décodage, µops cache. Un bon code droit sans branche imprévisible alimente le front-end sans bulle.
2. **Renommage et ordonnancement** : les registres architecturaux sont renommés pour éliminer les dépendances fausses (WAW/WAR). Le ROB et le *scheduler* attendent les opérandes. Un manque de registres ou un ROB saturé limite le parallélisme.
3. **Exécution** : ports d'exécution (ALU, multiplication, divisions, chargements, stockages, SIMD). Une division ou une multiplication vectorielle coûte plusieurs cycles de latence et peut bloquer un port.
4. **Mémoire** : chargements et stockages passent par les buffers dédiés et la hiérarchie de caches. C'est souvent le goulot dominant des applications de trading : la mémoire est loin, le cache est petit.
5. **Retirement** : les instructions se terminent dans l'ordre ; une branche mal prédite ou un chargement manqué bloque le retirement et vide une partie du pipeline.

**Misprediction de branche** : une branche conditionnelle imprévisible coûte couramment de l'ordre de **15 à 25 cycles** sur les architectures modernes (à vérifier avec `perf stat -e branch-misses`). Un `if` sur un événement de marché aléatoire peut donc coûter plus cher que le calcul qu'il protège. Techniques : branches sans condition (*branchless*), tables de correspondance, données triées, traitement par lots, `cmov` généré par le compilateur, ou acceptation explicite du coût.

**Débit vs latence des instructions** : une addition a une latence de 1 cycle et un débit de plusieurs par cycle ; une division entière a une latence de plusieurs dizaines de cycles et un débit faible. Pour le chemin critique, la **chaîne de dépendances** compte souvent plus que le nombre total d'instructions : une boucle de 100 additions dépendantes prend ~100 cycles, alors que 100 additions indépendantes peuvent s'exécuter en une fraction de cela. Le compilateur et le CPU réordonnent les indépendantes ; ils ne peuvent pas casser une dépendance de données.

Pour rendre ce mécanisme concret, prenons une boucle de calcul de checksum ou de mise à jour de prix. Chaque itération lit un tableau, applique une multiplication et un XOR, puis réinjecte le résultat dans l'itération suivante. La dépendance de données impose une latence égale au produit de la longueur de la chaîne de dépendances par la latence de l'opération critique : si la multiplication a une latence de 3 cycles et que la chaîne comporte 1 000 itérations dépendantes, le plancher est de 3 000 cycles, quelle que soit la largeur du CPU. Le même travail écrit avec quatre accumulateurs indépendants peut utiliser quatre ports d'exécution en parallèle et descendre près de 750 cycles, à condition que le compilateur accepte de réordonner et que les boucles soient dépliées. C'est typiquement le rôle du *loop unrolling* et des accumulateurs multiples : ne pas réduire le nombre d'opérations, mais casser la chaîne de dépendances. À l'inverse, un code qui additionne des valeurs indépendantes mais les stocke dans une même variable globale dépendante d'un accès mémoire peut rester bloqué sur le store-to-load forwarding. Le même raisonnement s'applique aux branches : le prédicteur apprend les motifs réguliers et les historiques, mais un événement de marché aléatoire produit une suite de décisions imprévisibles. Un `if` dont la condition dépend du prix courant peut donc coûter 15 à 25 cycles de vidage de pipeline à chaque mauvaise prédiction, même si le corps du `if` ne contient qu'une addition. La transformation en `cmov` ou en calcul sans branche supprime ce coût en exécutant les deux chemins, ce qui est gagnant quand le calcul est court et la branche imprévisible. Le compilateur décide parfois seul d'utiliser `cmov`, mais son choix dépend de l'optimisation et de la cible ; l'inspection de l'assembleur reste nécessaire.

**Top-down** : pour savoir si un code est limité par le front-end, l'exécution, la mémoire ou les mauvaises spéculations, on utilise l'analyse *top-down* (`perf stat --topdown` ou des événements `topdown.*` selon CPU). Les quatre catégories sont :

| Catégorie | Signification | Indices typiques |
|---|---|---|
| **Retiring** | Instructions utiles retirées | IPC élevé, peu de stalls |
| **Bad speculation** | Travail jeté (branches mal prédites) | `branch-misses` élevé, `topdown-bad-spec` |
| **Frontend bound** | Le front-end ne fournit pas assez de µops | I-cache misses, décodage, gros code |
| **Backend bound** | Ports d'exécution saturés ou attente mémoire | `stalled-cycles-backend`, cache misses, `memory_bound` |

Un code de trading typique est souvent **backend/mémoire** : il attend des données qui ne sont pas dans le cache. Avant d'optimiser une chaîne de calculs, vérifiez que vous n'êtes pas simplement en attente de DRAM ou d'un accès non local.

### Mécanisme pas à pas : suivre une micro-opération dans le cœur

Prenons quatre µops indépendantes ou dépendantes et suivons ce qui se passe pendant quelques cycles. Le schéma est volontairement simplifié (largeur 4, latence d'addition 1 cycle, chargement L1 4 cycles, chargement DRAM 300 cycles).

```text
Instructions du programme :
  I1: add  rax, rbx        ; rax = rax + rbx  (dépend de rax et rbx déjà prêts)
  I2: imul rcx, rax, 3     ; rcx = rax * 3     (dépend de I1)
  I3: mov  rdx, [rsi]      ; chargement mémoire, adresse rsi prête -> part en DRAM
  I4: add  r8, 9           ; indépendant de I1, I2, I3
```

1. **Fetch** : le front-end lit le bloc d'instructions qui contient I1 à I4 et prédit la suite (ici un flux droit).
2. **Decode** : chaque instruction devient une ou plusieurs µops. `mov rdx, [rsi]` produit une µop de calcul d'adresse et une µop de chargement ; `imul` produit une µop de multiplication.
3. **Rename/Allocate** : I1 et I2 écrivent `rax` puis `rcx` ; le matériel leur attribue des registres physiques distincts. I4 écrit `r8` sans conflit. Les quatre entrées sont réservées dans le ROB.
4. **Issue** : au cycle suivant, I1 part sur un port ALU et I3 part sur un port de chargement. Le chargement manque L1, remplit un **MSHR** et part vers L2/L3/DRAM. Pendant ces 300 cycles, I4 est lancée sur un autre port ALU car elle est prête ; elle se termine et attend son tour de retrait.
5. **Dépendance** : I2 ne peut pas partir tant que le résultat de I1 n'est pas disponible. Elle attend 1 cycle (latence de l'addition), puis s'exécute.
6. **Retire** : I1 et I2 se retirent dès que I1 a fini et que I2 a fini, dans l'ordre. I3 et I4 sont plus loin dans le programme : le retrait des instructions suivantes attend que I3, qui a raté le cache, soit terminée, à moins que le ROB ne se remplisse. C'est pourquoi un seul chargement DRAM peut figer le débit du retrait malgré les unités ALU libres.

**Point clé** : le CPU ne « voit » pas le C, il voit des µops et des dépendances de données. Deux codes qui font la même chose diffèrent par le nombre de µops, la longueur des chaînes de dépendances, les ports utilisés et les accès mémoire. Le compteur `instructions` compte les instructions retirées, pas les µops : une instruction complexe peut coûter plusieurs cycles de front-end et plusieurs ports.

### Exemple chiffré : latence, débit et port saturé

Supposons un calcul de prix qui doit faire, par événement, 20 multiplications indépendantes en 64 bits et 20 additions dépendantes en chaîne.

- Les 20 multiplications indépendantes peuvent s'exécuter sur 2 ports de multiplication à raison d'une par cycle chacune : environ 10 cycles de débit, mais chaque multiplication a une latence de 3 cycles, donc la dernière finit au moins au cycle 12.
- Les 20 additions dépendantes, avec une latence de 1 cycle et un port unique disponible par chaîne, prennent environ 20 cycles, même si le CPU a d'autres ports libres.
- Total en parallèle : le chemin le plus long (la chaîne d'additions, 20 cycles, plus le temps de démarrage) domine ; ajouter des multiplications indépendantes supplémentaires ne coûte presque rien tant que les ports ne saturent pas. À l'inverse, ajouter une multiplication **dans** la chaîne allonge le chemin.

**Erreur fréquente** : regarder le nombre total d'instructions ou l'IPC moyen et conclure « ce code est rapide ». Un code avec 10 000 instructions à IPC 4 (2 500 cycles) peut être plus lent qu'un code de 500 instructions à IPC 1,5 (333 cycles). La bonne question est : quel est le chemin de dépendances le plus long et quelles ressources sont saturées ? **Lien HFT** : sur un parseur de message ou une stratégie, dérouler les boucles, séparer les calculs indépendants, éviter les divisions et les chaînes de chargements dépendants. Le Module 9 montre comment confirmer ces hypothèses avec `perf stat` et `perf record`.

## 2.2 IPC, fréquence et latence

La latence en secondes est le produit du nombre de cycles par la durée d'un cycle :

$$T = \frac{N_{\text{cycles}}}{f}$$

Optimiser la latence peut donc passer par **réduire les cycles** (code, cache, TLB) ou **augmenter la fréquence** (turbo, refroidissement, governor). Les deux interagissent : une charge vectorielle intense ou un nombre élevé de cœurs actifs peut réduire la fréquence turbo. Un code qui consomme moins de cycles peut aussi permettre un turbo plus élevé, surtout s'il utilise moins de cœurs simultanément.

**IPC** (*instructions per cycle*) = instructions retirées / cycles. Un IPC élevé n'est pas une fin en soi : un code qui exécute 10 000 instructions à IPC 4 peut être plus lent qu'un code qui en exécute 500 à IPC 1,5. Mesurez toujours la latence de bout en bout de l'étage, puis regardez les compteurs pour comprendre.

Appliquons la formule à un exemple chiffré. Un étage de décodage A exécute 500 instructions utiles à IPC 1,5, soit 333 cycles ; à 3 GHz, cela dure environ 111 ns. Un étage B exécute 10 000 instructions à IPC 4, soit 2 500 cycles, soit environ 833 ns. B a un « meilleur IPC » et pourtant il est sept fois plus lent. De même, comparer deux implémentations uniquement par leur nombre d'instructions est insuffisant : celle qui fait 500 instructions peut être bloquée à 1,5 IPC par une chaîne de dépendances ou des cache misses, tandis qu'une version vectorisée fait moins d'instructions mais peut saturer un port d'exécution ou déclencher des transitions de fréquence. L'IPC est un symptôme, pas une cible : il indique si le pipeline est bien alimenté, mais la métrique de décision reste le temps par événement et sa distribution. Un IPC très bas avec peu de cache misses signale souvent des dépendances de données ou des mauvaises prédictions de branche ; un IPC bas avec beaucoup de `stalled-cycles-backend` signale la mémoire ; un IPC bas avec frontend bound signale le décodage, les instructions trop longues ou des sauts fréquents. Le diagnostic doit toujours associer le compteur au code et à la charge, pas à une moyenne abstraite.

Sur les serveurs multi-cœurs, la fréquence n'est pas uniforme : elle dépend du nombre de cœurs actifs, de la puissance, de la température, des limites de package et de la qualité du refroidissement. En HFT, on privilégie souvent des fréquences plus basses mais **stables** plutôt qu'un turbo agressif qui varie avec la charge et crée du jitter. C'est un arbitrage à mesurer sur votre charge réelle.

### Méthode pas à pas : diagnostiquer un IPC bas

Quand `perf stat` indique un IPC faible, ne dites pas « le CPU est lent ». Procédez dans cet ordre :

1. **Vérifiez la charge et la fréquence réelles.** Un IPC mesuré pendant un downward clock (fréquence réduite) n'est pas comparable. Relevez `cycles`, `ref-cycles`, `time elapsed` et, si possible, `turbostat`. Le rapport `cycles / ref-cycles` indique la fréquence relative du cœur.
2. **Vérifiez le pinning et les migrations.** `context-switches` et `cpu-migrations` doivent être quasi nuls sur un thread épinglé et isolé. Une migration entre cœurs de fréquences ou de localités différentes fausse la moyenne.
3. **Regardez les mauvaises spéculations.** `branch-misses / branches` et `topdown-bad-spec` disent si le pipeline jette du travail sur des branches imprévisibles.
4. **Regardez la mémoire.** `stalled-cycles-backend`, `L1-dcache-load-misses`, `LLC-load-misses`, `dTLB-load-misses` disent si le back-end attend des données. C'est le cas le plus courant dans un parseur ou un carnet.
5. **Regardez le front-end.** Un IPC bas avec peu de misses mémoire et peu de branches mal prédites peut venir de sauts/retours fréquents, d'un code trop gros pour l'icône/µop cache ou de dépendances de données. `topdown-fe-bound` ou `frontend_bound` le confirme.
6. **Regardez les ports et les dépendances.** Un code avec beaucoup d'opérations sur un seul port (division, multiplication vectorielle) ou une chaîne dépendante longue donne un IPC bas sans miss mémoire. L'analyse des ports (`perf stat -e uops_dispatched_port.*` selon CPU) aide.

**Erreur fréquente** : attribuer un IPC bas à la mémoire alors que les compteurs montrent `bad_spec` ou `frontend_bound`, ou inversement. Un IPC **élevé** n'est pas non plus une garantie : un code qui fait beaucoup d'instructions inutiles à IPC élevé peut être plus lent qu'un code court à IPC moyen. **Lien HFT** : fixez d'abord le chemin critique (la latence de bout en bout mesurée), puis utilisez l'IPC et le top-down pour comprendre **pourquoi** ce chemin est long, pas pour le remplacer.

## 2.3 Lire la topologie : sockets, NUMA, SMT, LLC

La topologie réelle est la carte qui détermine où placer les threads, les buffers, les IRQ et les files NIC. Ne la supposez jamais : lisez-la.

```bash
lscpu
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE,MAXMHZ,MINMHZ
lstopo --of console
numactl -H
cat /sys/devices/system/cpu/cpu*/topology/thread_siblings_list
```

**SMT** (*Simultaneous Multithreading*, Hyper-Threading chez Intel) : deux threads logiques partagent le cœur physique et ses ressources (L1/L2, ports d'exécution, BTB, buffers). Un thread seul peut utiliser tout le cœur ; deux threads qui travaillent en même temps se disputent les ressources et créent de la variabilité. Pour un chemin critique, les options sont : (a) désactiver SMT (`nosmt` ou BIOS) pour maximiser la prévisibilité ; (b) laisser SMT activé mais placer les threads critiques sur des cœurs physiques distincts, jamais sur les deux frères SMT du même cœur ; (c) réserver les frères SMT à des tâches non critiques. Vérifiez toujours `thread_siblings_list` : le numéro logique ne suffit pas, la numérotation dépend de la plateforme.

**LLC** (*Last Level Cache*, généralement L3) : partagé entre les cœurs d'un socket, parfois entre plusieurs *slices* (anneaux Intel, CCD/CCX AMD). Deux cœurs qui partagent la même LLC communiquent plus vite et se disputent le même cache ; deux cœurs sur des CCD différents ont une latence de cohérence plus élevée et un cache séparé. Sur AMD EPYC, chaque CCD regroupe plusieurs cœurs et sa propre L3 ; sur Intel, la LLC est souvent partagée à l'échelle du socket avec des tranches. `lstopo` et `lscpu -e` montrent les nœuds ; les compteurs `perf` et des benchmarks de latence confirment le coût réel des traversées.

Un exemple de lecture concrète : `lscpu -e` peut afficher `CPU=4 CORE=2 SOCKET=0 NODE=0` et `CPU=5 CORE=2 SOCKET=0 NODE=0`, ce qui signifie que les CPU logiques 4 et 5 sont deux frères SMT du même cœur physique. Si vous placez un producteur sur CPU 4 et un consommateur sur CPU 5 en pensant utiliser « deux cœurs », ils partagent L1, L2, le TLB et les ports d'exécution : le producteur et le consommateur se disputent le même matériel, et un thread peut ralentir l'autre de façon non déterministe. Il faut choisir des cœurs physiques distincts, par exemple CPU 4 et CPU 6 si `CORE` diffère, ou désactiver SMT. De même, deux cœurs portant des numéros `CORE` différents mais appartenant à des CCD différents n'ont pas la même relation : ils ne partagent pas la L3 et toute communication passe par l'interconnexion du socket. Sur les CPU hybrides, `lscpu -e` peut exposer une colonne de type de cœur (`Core`/`Atom` selon les versions) ; placer un thread critique sur un E-core baisse la fréquence et peut modifier les latences d'accès mémoire, même si le noyau peut migrer le thread entre types si l'affinité n'est pas stricte. Enfin, la fréquence uncore (`UNCORE` dans `turbostat`) peut être réglée indépendamment des cœurs : une fréquence uncore basse augmente la latence de la LLC et de la mémoire sans que les fréquences des cœurs le montrent. Vérifiez donc à la fois la fréquence des cœurs et celle de l'uncore avant de conclure qu'un ralentissement vient du code.

**NUMA** : chaque socket (ou parfois chaque groupe de cœurs, *sub-NUMA clustering*) a son contrôleur mémoire. Accéder à la mémoire d'un autre nœud passe par l'interconnexion inter-sockets : latence et bande passante dégradées. Voir Module 5. Pour la topologie, retenez qu'un thread doit être placé sur un cœur du nœud où sont ses buffers, ses files NIC et ses interruptions.

**CPU hybrides (P/E cores)** : certaines générations Intel combinent cœurs performance et efficacité, avec des jeux d'instructions et des fréquences différents. Pour un chemin critique HFT, on évite les cœurs E (fréquence et latence moindres) et on vérifie que le placement ne migre pas vers eux. `lscpu -e` expose le type de cœur sur les plates-formes concernées.

**Fréquence uncore** : la fréquence de l'anneau, du contrôleur mémoire et du cache de dernier niveau peut être réglée séparément (sur certains CPU). Une fréquence uncore basse peut augmenter la latence LLC et mémoire même si les cœurs sont rapides.

### Lecture pas à pas des commandes de topologie

```bash
lscpu
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
lstopo --of console
numactl -H
cat /sys/devices/system/cpu/cpu*/topology/thread_siblings_list
```

1. **`lscpu`** donne la synthèse : nombres de sockets, cœurs par socket, threads par cœur, nœuds NUMA et tailles de caches. Vérifiez la cohérence `Socket(s) × Core(s) per socket × Thread(s) per core = CPU(s)`. Lisez les tailles de cache avec le nombre d'instances : `32 MiB (2 instances)` signifie 16 Mio par instance, pas 32 Mio par cœur. Les `Flags` indiquent le support `la57`, `pcid`, `pdpe1gb` et, si vous voyez `hypervisor`, vous êtes dans une VM.
2. **`lscpu -e`** donne une ligne par CPU logique. `CORE` identifie le cœur physique, `SOCKET` la puce, `NODE` le nœud NUMA. Deux lignes avec le même `CORE` et le même `SOCKET` sont des frères SMT. Deux lignes avec le même `NODE` mais des `CORE` différents sont deux cœurs physiques du même nœud. `ONLINE=no` signale un CPU logique désactivé (par exemple SMT désactivé au boot) : ne l'utilisez pas dans une affinité.
3. **`lstopo --of console`** affiche l'arbre : paquets, cœurs, threads, caches L1/L2/L3, nœuds NUMAs et parfois périphériques. Utilisez-le pour vérifier visuellement quels CPU partagent une LLC et un nœud. L'option `--of console` produit une sortie texte adaptée au terminal ; `lstopo` seul ouvre une fenêtre graphique.
4. **`numactl -H`** donne les CPU par nœud, la mémoire totale/libre par nœud et la matrice des distances. Une distance diagonale de 10 et hors diagonale de 21 signifie que l'accès distant est environ deux fois plus coûteux en latence relative sur cette plateforme. Lisez aussi `node X free` pour repérer un nœud saturé.
5. **`thread_siblings_list`** liste, pour chaque CPU logique, les CPU logiques qui partagent son cœur physique. Sur un cœur SMT, `cpu4/thread_siblings_list` peut contenir `4,5` ou `4,20` selon la numérotation. Vérifiez ce fichier avant de placer deux threads : les numéros consécutifs ne sont pas une garantie. `cat /sys/devices/system/cpu/cpu4/topology/core_id` et `physical_package_id` donnent le numéro de cœur et de package.

**Pièges de lecture** :

- `lscpu` peut afficher la fréquence courante (`CPU MHz`) qui varie à chaque lecture (turbo, C-states) : ce n'est pas une fréquence garantie. Utilisez `turbostat` ou `cpupower` pour une observation dans le temps.
- Le nombre de lignes de `lscpu -e` est le nombre de CPU logiques, pas le nombre de cœurs. Un serveur 2 sockets × 32 cœurs × 2 threads affiche 128 lignes.
- `numactl -H` peut montrer que `node 0 cpus` contient tous les CPU d'un socket et `node 1` ceux de l'autre, mais sur un serveur NPS4 ou SNC, un socket est découpé en plusieurs nœuds : ne supposez pas « 1 socket = 1 nœud ».
- `lstopo` peut montrer une LLC dont la taille agrégée est la somme de plusieurs tranches (par exemple 8 × 4 Mio) : deux cœurs peuvent partager la LLC du socket sans partager exactement la même tranche physique.

**Ce qu'il faut retenir pour le placement** : choisissez d'abord le **nœud NUMA** des buffers et des IRQ, puis un **cœur physique** libre (pas un frère SMT), idéalement dans le même **CCD/domaine de LLC** pour les échanges fréquents, et vérifiez avec `taskset`/`lstopo` que le thread ne migre pas. **Erreur fréquente** : supposer que `taskset -c 4,5` occupe deux cœurs alors que 4 et 5 sont frères SMT. **Lien HFT** : la topologie est le point de départ de tous les TP ; un mauvais placement produit de la latence variable que le code ne peut pas corriger.

## 2.4 Mitigations matérielles et sécurité

Depuis 2018, les CPU ont reçu des mécanismes pour limiter les attaques par exécution spéculative et canaux auxiliaires : Meltdown (KPTI/PTI, PCID), Spectre v1/v2 (retpoline, IBRS/eIBRS, STIBP, IBPB), MDS/TAA (VERW, vidage L1D à la commutation de contexte), Retbleed, BHI, GDS/RFDS, entre autres. Chaque mitigation a un coût qui dépend du profil d'utilisation :

- **KPTI** isole les tables de pages noyau et utilisateur ; il coûte surtout sur les appels système et les fautes de page, moins sur du calcul pur. PCID réduit le coût des basculements.
- **Spectre v2** : retpoline (thunks), IBRS/eIBRS, STIBP pour SMT ; leur coût dépend du nombre de transitions noyau/utilisateur et des branchements indirects.
- **MDS/TAA** : vidage des buffers lors des changements de contexte, coût visible sur des IA/O et des context switches élevés.
- **GDS/RFDS** : mitigations liées aux registres vectoriels et aux fautes, coût sur certaines charges.

Le mécanisme aide à prédire où le coût apparaîtra. KPTI maintient deux ensembles de tables de pages, un pour l'espace utilisateur et un pour le noyau, et bascule le registre `CR3` à chaque entrée ou sortie du noyau. Une bascule de `CR3` sans PCID vide une partie du TLB et allonge chaque appel système ou interruption ; avec PCID, le noyau étiquette les entrées par contexte pour éviter le vidage complet, mais la bascule reste un point de sérialisation. Un code qui fait 50 000 appels système par seconde paie donc cette mitigation 50 000 fois par seconde, alors qu'un code en polling qui n'appelle jamais le noyau ne la paie presque pas : le coût d'une mitigation n'est pas une constante du CPU, c'est une fonction du profil de transitions. Spectre v2 cible les branchements indirects : la retpoline remplace un saut indirect par une séquence de retour prédite qui empêche la spéculation, ce qui coûte sur les appels virtuels, les tables de fonctions et les callbacks ; IBRS/eIBRS déplace une partie du coût vers le matériel ou les transitions. MDS et TAA imposent de vider des buffers internes lors de changements de contexte ou de certaines instructions, ce qui pénalise les serveurs qui font beaucoup de context switches. C'est pour cela qu'un benchmark de calcul pur peut montrer un coût quasi nul des mitigations, tandis qu'un serveur réseau à fort taux d'interruptions et de syscalls les voit clairement. Pour mesurer, comparez la même charge avec la politique de mitigations active et inactive sur une machine isolée, en notant aussi la version du microcode et du noyau : les chiffres publiés sur un autre CPU ne se transposent pas.

Sur un serveur de trading **dédié**, mono-tenant, sans exécution de code non fiable d'un autre locataire, certaines mitigations peuvent avoir un coût disproportionné par rapport au risque. Mais les désactiver n'est jamais neutre :

1. Le serveur exécute du code tiers (bibliothèques, connecteurs, agents de monitoring, conteneurs) et reçoit des données externes : la surface n'est pas nulle.
2. Le BIOS/microcode et les engagements clients/réglementaires peuvent exiger des mitigations actives.
3. Une faille future peut toucher une mitigation désactivée.
4. En colocation, le risque de canal auxiliaire entre locataires est matériel.

**Décision documentée** : identifiez la politique (exigence client, référence CIS, politique interne), évaluez le coût mesuré sur votre charge, décidez par machine/profil, et compensez (isolation physique, accès restreint, pas de code non fiable, surveillance). Vérifiez l'état réel :

```bash
lscpu | grep -i -E 'vulnerab|mitig'
for f in /sys/devices/system/cpu/vulnerabilities/*; do echo "$f: $(cat "$f")"; done
cat /proc/cmdline
```

Les paramètres noyau (`mitigations=auto`, `nosmt`, `pti=on/off`, etc.) et les réglages microcode/Bios interagissent : ne vous fiez pas à un seul fichier.

### Mécanisme pas à pas : compter le coût d'une mitigation sur votre charge

Le meilleur moyen de comprendre une mitigation est de compter combien de fois elle s'active par événement utile. Appliquons-le à trois mécanismes.

**KPTI (isolation des tables de pages).** Sans KPTI, la table de pages du processus contient à la fois les mappings utilisateur et le noyau (protégés par des droits). Depuis Meltdown, le mode par défaut isole les deux :

1. En mode utilisateur, `CR3` pointe vers une table qui ne contient que les mappings utilisateur (et un trampoline minimal).
2. Un appel système, une IRQ ou un défaut de page déclenche une transition vers le noyau : le CPU bascule sur la table complète (noyau + utilisateur), donc écrit `CR3`.
3. Le service noyau s'exécute.
4. Au retour en mode utilisateur, le CPU rebascule sur la table utilisateur, encore un changement de `CR3`.
5. Avec **PCID**, les entrées de TLB sont étiquetées par contexte : le noyau n'a pas besoin de vider tout le TLB à chaque bascule, ce qui réduit le coût par rapport à une bascule sans PCID. Le coût reste une sérialisation et un accès aux tables de pages.

**Calcul chiffré** : un serveur qui fait 50 000 appels système par seconde paie 50 000 cycles entrée/sortie de KPTI par seconde. Si chaque transition coûte 200 ns de plus (chiffre d'ordre de grandeur, dépendant du CPU/microcode), cela fait 50 000 × 200 ns = 10 ms/s, soit 1 % d'un cœur en temps brut, **plus** la perte de cache et de prédiction. Pour un événement HFT qui déclenche un appel système dans un budget de 1 µs, 200 ns représentent 20 % du budget : d'où l'intérêt de les supprimer ou de les regrouper. À l'inverse, un code de calcul pur qui ne fait aucun appel système ne paie presque rien.

**Spectre v2 / retpoline.** Un saut indirect (`call *%rax`, table de fonctions virtuelles) peut être détourné par spéculation. La **retpoline** remplace le saut indirect par une boucle de retour prédite qui empêche le CPU de spéculer vers une cible non vérifiée ; le coût apparaît sur chaque branchement indirect. Un parseur qui appelle une fonction par type de message via un pointeur de fonction paie ce coût à chaque message ; un code qui utilise un `switch` compilé en saut direct ou une table de données le paie moins. **IBRS/eIBRS** déplace le coût vers le matériel ou les transitions ; `STIBP` protège contre les fuites entre threads SMT sur les branches. Un code sans SMT et sans branches indirectes chaudes voit un coût très différent d'un serveur applicatif classique.

**MDS/TAA.** Les vulnérabilités de type *Microarchitectural Data Sampling* imposent de vider certains buffers internes (et parfois les caches) lors de changements de contexte ou de certains transitions. Le coût est proportionnel au nombre de context switches et d'IRQ, pas au calcul pur. Un serveur qui bascule entre threads ou processus des milliers de fois par seconde paie plusieurs microsecondes par bascule sur certaines générations ; un thread épinglé en polling qui ne change presque jamais de contexte est peu affecté.

**Protocole d'évaluation** : pour chaque mitigation que vous envisagez de désactiver, mesurez quatre charges : (a) calcul pur sans appel système (témoin) ; (b) boucle d'appels système (`getpid`, `read` sur un tube) ; (c) ping-pong de contexte entre deux threads épinglés ; (d) chemin applicatif complet avec IRQ et accès mémoire. Comparez avec la politique par défaut puis avec la variante testée, sur la même machine, même microcode et même fréquence. Un écart de 2 à 5 % sur (a) et de 20 à 50 % sur (b) est fréquent. Si le gain sur (d) est inférieur à la variabilité de la mesure, la désactivation n'est pas démontrée.

**Erreur fréquente** : lire un article qui annonce « KPTI coûte 30 % » et l'appliquer à votre serveur. Le coût dépend du nombre de transitions, pas du CPU seul ; un serveur de trading en polling peut n'en payer qu'une fraction. À l'inverse, croire que désactiver une mitigation est gratuit parce qu'on est « dédié » : le serveur exécute des bibliothèques tierces, des agents de monitoring et reçoit des données externes. **Lien HFT** : réduisez d'abord le nombre de transitions (syscalls, IRQ, context switches) ; ensuite seulement, avec une décision de sécurité documentée et des mesures par charge, évaluez si une désactivation ciblée apporte un gain réel sur le chemin critique.

## 2.5 BIOS, firmware et virtualisation

Le BIOS/UEFI et le firmware déterminent une partie du comportement que le noyau ne peut pas corriger :

| Réglage | Effet typique | Recommandation HFT (à valider) |
|---|---|---|
| Turbo / Boost | Fréquence maximale variable | Tester stable vs max ; mesurer le jitter |
| C-states / Deep sleep | Latence de réveil, économie d'énergie | Souvent désactivés ou limités (Module 7) |
| SMT / Hyper-Threading | Débit vs prévisibilité et sécurité | Décider par profil ; isoler les frères |
| Power profile / Performance | Limites de puissance, fréquence | Profil performance ou OS control, vérifier la dissipation |
| IOMMU / VT-d | Isolation DMA, latence et compatibilité | Nécessaire pour VFIO/DPDK ; mesurer le coût |
| ASPM (PCIe) | Économie d'énergie, latence des liens | Désactiver l'ASPM agressif sur les liens NIC/SSD critiques |
| NMI watchdog | Détection de blocages, NMI périodiques | Utile en debug ; comprendre le coût et l'effet sur l'isolation |
| SMM / IPMI / gestion | Interruptions système hors OS, latence | Vérifier la fréquence des SMI, firmware à jour, accès restreint |
| Débit mémoire, canaux, ECC | Bande passante et latence | Peupler tous les canaux, timings validés, ECC si requis |
| Virtualisation / VBS | Isolation, coût mémoire/IO | Sur bare metal dédié, évaluer le besoin |
| Above 4G decoding, SR-IOV | Accès mémoire 64 bits, files NIC | Nécessaire pour grandes BAR et NIC avancées |

**Microcode** : mettez à jour BIOS et microcode (`microcode` package de la distribution ou firmware fournisseur). Les correctifs de sécurité et de stabilité microarchitecturale peuvent modifier la performance ; testez après mise à jour.

**Machines virtuelles** : en VM, le vCPU peut être préempté par l'hyperviseur, les caches et TLB sont virtualisés (souvent avec des coûts), les compteurs PMU sont limités et les politiques freq/C-state/IRQ ne sont pas sous votre contrôle. Un HFT sérieux utilise du bare metal, ou à défaut un hôte dédié avec CPU pinning, huge pages et passthrough NIC (VFIO/SR-IOV), et mesure l'impact de l'hyperviseur.

Le mécanisme de virtualisation explique pourquoi le déterminisme se dégrade avant même que la moyenne ne change. Le vCPU est un thread de l'hyperviseur : quand l'hôte décide de le désordonner, votre thread n'exécute pas, et le temps passé à attendre apparaît comme du *steal time* pour l'invité. Les caches et TLB physiques sont réels, mais leurs entrées peuvent être invalidées par les changements de contexte de l'hyperviseur ou les commutations entre invités ; un accès mémoire qui semblait local peut donc payer un défaut de traduction ou une éviction inattendue. Les interruptions matérielles arrivent au niveau de l'hôte puis sont injectées dans l'invité, ce qui ajoute une couche de latence difficile à borner. Même avec une machine dédiée et du passthrough, l'injection d'interruptions et les transitions VM-exit/VM-entry ont un coût mesurable. Si vous devez mesurer en VM, documentez précisément le mode de virtualisation, le placement des vCPU, le mode de passthrough et le nombre de co-locataires ; comparez toujours avec une mesure bare metal de référence sur le même matériel. Un résultat obtenu sur un hôte partagé n'est pas une baseline de production, même s'il est reproductible à un instant donné.

### Lecture pas à pas de la table BIOS : relier un réglage à un mécanisme

Chaque ligne du tableau précédent correspond à un mécanisme précis. Voici comment passer de « je vois une option » à « je sais ce qu'elle change et comment la tester » :

| Réglage | Ce qui se passe quand il est mal réglé | Observation / test |
|---|---|---|
| Turbo/Boost | la fréquence varie avec le nombre de cœurs actifs, la puissance et la température | `turbostat --show Bzy_MHz,PkgWatt,Temp` sous charge soutenue ; comparer début et fin |
| C-states profonds | un cœur réveillé depuis C6 paie une latence de sortie (centaines de cycles à µs) | `cpupower idle-info`, compteurs de résidence C-state, latence d'une IRQ de test |
| SMT | deux threads se disputent L1/L2, ports et prédicteur | `lscpu -e=CPU,CORE` et `thread_siblings_list` ; benchmark avec/sans charge sur le frère |
| Power profile | limites de puissance plus strictes, fréquence plus basse sous charge | `turbostat` (PkgWatt/PPT) et `thermal_throttle` ; ne pas conclure sur un run court |
| IOMMU/VT-d | si activé sans passthrough, chaque DMA passe par la traduction IOMMU | selon usage VFIO/DPDK ; `dmesg | grep -i iommu`, mesurer débit/latence DMA |
| ASPM | le lien PCIe entre en veille entre deux rafales, réveil au premier TLP | `lspci -vv` (ASPM L0s/L1), test de rafales espacées vers la NIC |
| NMI watchdog | NMI périodiques pour détecter un blocage noyau | comprendre le coût, le désactiver seulement si nécessaire ; vérifier `/proc/sys/kernel/nmi_watchdog` |
| SMM/IPMI | le firmware peut prendre la main (SMI) de façon invisible pour l'OS | logs BMC/IPMI, surveillance des événements SMI si exposés, firmware à jour |
| Débit mémoire/ECC | un seul canal ou populations partielles réduit la bande passante | `dmidecode -t memory`, `lscpu`, benchmarks mémoire stream ; vérifier tous les canaux |
| Above 4G / SR-IOV | pas d'accès aux BAR 64 bits ou aux VF | `lspci`, `dmesg`, pilote et firmware ; nécessaire pour NIC avancées |
| VBS/Virtualisation | overhead de mémoire/IO et microcode sur l'hôte ou l'invité | mesurer avec/sans, ou documenter l'exigence de sécurité |

**Marche à suivre** : (1) notez la version du BIOS, du microcode (`dmesg | grep -i microcode`) et le noyau ; (2) modifiez **un seul réglage** à la fois ; (3) mesurez une charge représentative avec au minimum 30 minutes de stabilisation thermique ; (4) comparez la distribution de latence et pas seulement le débit ; (5) notez le résultat dans un runbook versionné. Un réglage qui améliore le benchmark court en supprimant un C-state peut augmenter la consommation et la chaleur, puis dégrader la fréquence après vingt minutes : c'est le piège classique du « turbo qui throttle ».

**Erreur fréquente** : croire que le BIOS est figé ou que le noyau contrôle tout. Un changement de microcode livré par une mise à jour de firmware peut modifier le coût des mitigations et la fréquence turbo sans que votre code change. **Lien HFT** : le BIOS fait partie de la baseline de performance et de sécurité ; il doit être documenté, testé et réaudité après mise à jour, comme n'importe quelle version logicielle (Module 7).

## 2.6 Atelier pratique — mesurer IPC et dépendances

Ce programme exécute une chaîne de calcul dépendante, sans accès mémoire significatif. Il sert à lire l'IPC, la fréquence relative et l'effet d'une dépendance de données avec `perf stat`.

```c
#include <stdint.h>
#include <stdio.h>

static volatile uint64_t sink;

int main(void) {
    uint64_t x = 1;
    for (uint64_t i = 0; i < 300000000UL; i++) {
        x = x * 6364136223846793005ULL + 1;
        __asm__ volatile("" : "+r"(x));
    }
    sink = x;
    printf("checksum=%llu\n", (unsigned long long)sink);
    return 0;
}
```

Compilez, épinglez sur un cœur et mesurez :

```bash
gcc -O2 -Wall -Wextra -o /tmp/ipc /tmp/ipc.c
taskset -c 2 /tmp/ipc
perf stat -e cycles,instructions,branches,branch-misses,context-switches,cpu-migrations \
  -r 5 taskset -c 2 /tmp/ipc
lscpu -C
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
```

La chaîne `x = x * ... + 1` est dépendante : chaque itération attend le résultat de la précédente, ce qui limite l'IPC et illustre la **latence** d'une dépendance. Pour obtenir le pendant **débit**, déroulez quatre chaînes indépendantes (`x0`, `x1`, `x2`, `x3`) avant de mesurer à nouveau : l'IPC doit augmenter si le CPU a des unités d'exécution libres. Comparez aussi les compteurs `cycles` et `ref-cycles` : leur rapport indique la fréquence relative par rapport à la fréquence de référence, sans donner une fréquence absolue fiable en VM.

### Lecture pas à pas du code et des commandes de l'atelier

**Le programme C, ligne par ligne** :

- `#include <stdint.h>` et `<stdio.h>` : types entiers de largeur fixe (`uint64_t`) et sortie standard.
- `static volatile uint64_t sink;` : variable globale que le compilateur ne peut pas supprimer ; `volatile` force une écriture réelle à la fin, ce qui empêche d'éliminer toute la boucle comme « code mort ». Ce n'est pas une variable partagée entre threads, seulement un témoin de sortie.
- `uint64_t x = 1;` : état de la chaîne de dépendances. La multiplication et l'addition de chaque itération dépendent du `x` précédent.
- La boucle `for (uint64_t i = 0; i < 300000000UL; i++)` : 300 millions d'itérations. La constante `6364136223846793005ULL` est un multiplicateur classique de générateur congruentiel ; le `+ 1` garantit une dépendance supplémentaire.
- `__asm__ volatile("" : "+r"(x));` : barrière vide pour le compilateur qui déclare que `x` est lu et écrit dans un registre. Elle empêche le compilateur de fusionner ou de supprimer les itérations ; elle n'ajoute aucune instruction machine visible dans le chemin critique (à vérifier avec `objdump -d`).
- `printf("checksum=%llu\n", ...)` : imprime le résultat pour prouver que le travail a eu lieu et éviter une optimisation globale.

**Les commandes, ligne par ligne** :

```bash
gcc -O2 -Wall -Wextra -o /tmp/ipc /tmp/ipc.c
taskset -c 2 /tmp/ipc
perf stat -e cycles,instructions,branches,branch-misses,context-switches,cpu-migrations \
  -r 5 taskset -c 2 /tmp/ipc
lscpu -C
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
```

1. `gcc -O2 -Wall -Wextra -o /tmp/ipc /tmp/ipc.c` : compile avec optimisation raisonnable et avertissements. `-O2` peut déjà dérouler ou vectoriser ; lisez l'assembleur si vous voulez savoir ce qui a changé. `-march=native` est optionnel ici et modifie les instructions générées.
2. `taskset -c 2 /tmp/ipc` : force le processus à tourner sur le CPU logique 2. Vérifiez d'abord dans `lscpu -e` que ce CPU est en ligne et idéalement qu'il n'est pas le frère SMT d'un autre thread critique. Sans `taskset`, le thread peut migrer et la mesure devient bruitée.
3. `perf stat -e cycles,instructions,branches,branch-misses,context-switches,cpu-migrations` : lit les compteurs matériels et logiciels. `cycles` et `instructions` donnent l'IPC ; `branches` et `branch-misses` le taux de mauvaises prédictions ; `context-switches` et `cpu-migrations` détectent une perturbation de l'ordonnanceur. Le résultat attendu est un IPC proche de 1 ou moins sur une chaîne dépendante (selon microarchitecture), et surtout une augmentation nette de l'IPC avec quatre chaînes indépendantes.
4. `-r 5` : répète la mesure cinq fois pour observer la dispersion. Regardez l'écart entre les runs, pas seulement le chiffre moyen.
5. `lscpu -C` : liste les tailles de caches par niveau et par instance. Notez la taille de L1d et L2 pour interpréter le prochain point.
6. `lscpu -e=...` : relève la topologie réelle. Notez `CPU`, `CORE`, `SOCKET`, `NODE` et `ONLINE` pour choisir les CPU des runs suivants.

**Ce qu'il faut mesurer et conclure** : (a) l'IPC des chaînes dépendantes ; (b) l'IPC des quatre chaînes indépendantes ; (c) la dispersion entre les 5 runs ; (d) `context-switches` et `cpu-migrations` (idéalement nuls ou quasi) ; (e) la fréquence relative via `cycles / ref-cycles` si vous ajoutez `ref-cycles`. Si l'IPC des quatre chaînes n'augmente pas, vérifiez l'assembleur : le compilateur a peut-être refusionné les accumulateurs, ou un port est saturé.

**Pièges spécifiques** : `perf stat` peut échouer avec `No permission` si `perf_event_paranoid` est trop strict ; sur machine de test, utilisez une capability ou `sudo` ponctuel. En VM, certains compteurs sont absents (`<not supported>`) et la fréquence est contrôlée par l'hôte. Un run trop court peut être dominé par le démarrage ; un run trop long chauffe et fait baisser le turbo. Vérifiez que le binaire n'a pas été optimisé en boucle vide en comparant le temps d'un run avec et sans le `asm volatile`.

### But de l'atelier

L'atelier ne cherche pas à « battre un record » : il sert à **voir** l'effet d'une dépendance et à apprendre à lire trois compteurs (`cycles`, `instructions`, `branch-misses`) avec un pinning correct. Vous devez être capable de répondre : pourquoi l'IPC est bas sur une chaîne, pourquoi il monte avec quatre chaînes, et comment distinguer un blocage par dépendance d'un blocage par cache ou par migration. C'est la compétence qui sera réutilisée dans les TP 1, 2 et 6.

## 2.7 Vérifiez votre compréhension

1. Pourquoi une branche imprévisible peut-elle coûter plus cher que le calcul qu'elle évite ?
2. Que signifie « backend bound » en analyse top-down, et quel type de code HFT est souvent concerné ?
3. Pourquoi faut-il lire `thread_siblings_list` plutôt que supposer que le CPU 8 et le CPU 9 sont des cœurs physiques différents ?
4. Comment expliquer qu'un code plus économe en instructions puisse être plus lent qu'un code plus long ?
5. Pourquoi la désactivation des mitigations Spectre/Meltdown n'est-elle jamais une décision purement technique ?
6. Citez deux réglages BIOS qui peuvent créer du jitter et un moyen de les vérifier.

**Éléments de réponse**

1. Une mauvaise prédiction vide le pipeline et coûte de l'ordre de 15 à 25 cycles :
    - Si la branche est aléatoire et que le calcul évité est court, le misprediction coûte plus que le calcul.

2. Le CPU attend des données ou des ports d'exécution : c'est fréquent dans les parseurs, carnets d'ordres et accès aux grosses structures :
    - Les cache/TLB misses et la bande passante mémoire dominent.

3. Parce que la numérotation logique est arbitraire et que SMT expose deux threads logiques par cœur physique :
    - Deux threads frères se disputent L1/L2 et les ports.

4. Si le code plus long a moins de dépendances, moins de branches mal prédites, moins de cache misses ou un meilleur parallélisme, il consomme moins de cycles réels que le code court mais bloqué sur une chaîne de dépendances ou un accès mémoire.

5. Parce que le serveur reste exposé à du code tiers, aux données externes et aux futures failles, et que des exigences de sécurité, de conformité ou de colocation peuvent s'appliquer
    - Il faut une décision de risque documentée et des compensations.

6. Par exemple C-states profonds, turbo/power caps, SMT, ASPM ou SMI/IPMI :
    - Vérifier avec `turbostat`, `cpupower idle-info`, les logs de fréquence, et des benchmarks de réveil/jitter.


> **À retenir**
> - La latence se joue sur les **dépendances, branches, accès mémoire et topologie**, pas sur le seul nombre d'instructions.
> - **Lisez la topologie réelle** : sockets, nœuds NUMA, SMT, LLC/CCD, E-cores ; placez threads, buffers et IRQ en conséquence.
> - Les **mitigations** et les réglages **BIOS/firmware** ont un coût mesurable et des implications de sécurité : documentez l'arbitrage.
> - En VM, le contrôle est partiel : mesurez ce que l'hyperviseur laisse voir et comparez au bare metal.

# Module 3 — Caches et localité

> **Objectifs**
>
> - Expliquer la hiérarchie de caches, l'organisation par ligne de 64 octets, les correspondances et les politiques de remplacement.
> - Comprendre la cohérence de cache (MESI/MOESI), le false sharing, le true sharing et le coût des écritures partagées.
> - Concevoir des structures de données et des buffers adaptés au cache : tableaux contigus, séparation chaud/froid, alignement, padding, anneaux SPSC.
> - Utiliser prefetch, préchargement logiciel et écritures non temporelles à bon escient.
> - Mesurer les cache misses et le false sharing avec `perf` et `perf c2c`, et corriger un microbenchmark contaminé.

**Durée** : 4 h · **Prérequis** : Modules 1-2 · **TP associé** : TP 2.

## 3.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module suppose que vous savez ce qu'est un cycle, une ligne de cache et un cache miss (chapitre **Préliminaires**, P.1, P.2 et P.7). Voici les termes précis employés ensuite.

| Terme | Définition simple |
|---|---|
| **Ligne de cache** (*cache line*) | bloc de 64 octets sur x86, unité de transfert entre les niveaux de cache et la DRAM. Charger un octet charge la ligne entière. |
| **Ensemble** (*set*) | groupe de `N` voies ; une adresse est hachée vers un ensemble par ses bits d'index. |
| **Voie** (*way*) | emplacement dans un ensemble ; un cache à `N` voies peut contenir `N` lignes concurrentes par ensemble. |
| **Tag** | bits hauts de l'adresse conservés avec la ligne pour vérifier que c'est bien la bonne adresse. |
| **Éviction** | remplacement d'une ligne d'un ensemble par une nouvelle ligne ; dépend de la politique (LRU, pseudo-LRU, etc.). |
| **MSHR** (*Miss Status Holding Register*) | registre qui suit une requête de cache manquée en cours ; plusieurs MSHR permettent de recouvrir plusieurs misses. |
| **Cohérence** | garantie que tous les cœurs voient la même valeur pour une donnée ; protocole MESI/MOESI. |
| **RFO** (*Read For Ownership*) | demande d'une ligne en état exclusif avant d'y écrire ; invalide les copies des autres caches. |
| **False sharing** | deux threads écrivent des variables **différentes** situées dans la **même ligne** ; le cache ping-pongue sans partage logique. |
| **True sharing** | plusieurs threads accèdent réellement à la même donnée (compteur, file, carnet) ; le coût est intrinsèque. |
| **Prefetch** | chargement anticipé d'une ligne ; matériel (détection de motif) ou logiciel (`__builtin_prefetch`). |
| **Store non temporel** | écriture qui contourne le cache (`movntdq`) pour ne pas polluer L1/L2/L3 ; nécessite alignement et barrière. |
| **LLC** (*Last Level Cache*) | cache le plus bas (souvent L3), partagé selon la topologie (socket, CCD, tranches). |

Un cache est une petite mémoire rapide qui garde une copie des données récemment ou bientôt utilisées. La hiérarchie L1/L2/L3/DRAM repose sur deux propriétés : la **localité temporelle** (une donnée relue a des chances d'être encore là) et la **localité spatiale** (lire un octet fait charger toute une **ligne de cache**, généralement 64 octets). Un accès qui « coûte 1 ns » en L1 peut coûter plusieurs centaines de cycles s'il part en DRAM : c'est pourquoi la disposition des données et l'ordre des accès pèsent souvent plus que le nombre d'opérations.

Quand plusieurs cœurs lisent et écrivent les mêmes lignes, le matériel maintient la **cohérence** via un protocole comme MESI : une ligne passe d'un état partagé à exclusif ou modifié, et une écriture invalide les copies des autres cœurs. Deux variables indépendantes situées sur la même ligne et modifiées par deux threads créent du **false sharing** : le cache « ping-pongue » la ligne sans qu'il y ait de vraie dépendance logique. À l'inverse, le **true sharing** est un partage réel qu'il faut réduire par un découpage ou un passage de messages.

Le **prefetch** matériel ou logiciel anticipe les accès séquentiels et les parcours de pointeurs réguliers, mais il peut aussi gaspiller de la bande passante. Les écritures non temporelles contournent le cache pour éviter de polluer la LLC. Pour concevoir, il faut donc penser en structures compactes, en tableaux contigus, en accès séquentiels et en alignement, puis vérifier avec des compteurs de cache plutôt que supposer que le compilateur a bien fait.

## 3.1 La hiérarchie mémoire en chiffres

Les chiffres exacts varient selon le CPU, mais les ordres de grandeur sont stables et expliquent l'essentiel :

| Niveau | Taille typique par cœur | Latence approximative | Accès typique | Partagé entre |
|---|---|---|---|---|
| Registres | quelques centaines d'octets | 0-1 cycle | immédiat | thread |
| L1 data / instr | 32-64 Ko | 4-6 cycles | ligne 64 octets | cœur physique (SMT) |
| L2 | 0,5-2 Mo | 12-18 cycles | ligne 64 octets | cœur physique (SMT) |
| L3 / LLC | 16-128 Mo (socket) | 40-80 cycles | ligne 64 octets | cœurs du socket/CCD |
| DRAM locale | plusieurs Go | 80-130 ns (~200-400 cycles) | ligne + ouverture | nœud NUMA |
| DRAM distante | plusieurs Go | 130-250 ns | ligne | autre nœud NUMA |
| Interconnexion PCIe / NIC | - | centaines de ns | DMA/TLP | périphérique |

Ces chiffres suffisent à guider les priorités : **un cache miss DRAM coûte environ 100 fois un accès L1**. Un parseur qui fait 20 accès aléatoires en DRAM sur le chemin critique peut dépenser plus de 2 000 cycles (~1 µs à 2 GHz) uniquement en attente mémoire. Le travail algorithmique devient secondaire par rapport à la localité.

Le chemin exact d'un cache miss explique pourquoi le coût n'est pas une simple addition. Le chargement part du cœur, consulte le L1D ; en cas d'échec, la requête est enregistrée dans un *Miss Status Holding Register* (MSHR) qui permet à d'autres accès indépendants de continuer pendant que la ligne est cherchée. Le contrôleur de cache interroge le L2, puis la LLC, puis le contrôleur mémoire ; à chaque niveau, la ligne est installée dans les niveaux traversés. Si la ligne est présente dans un autre cœur, elle est transférée par le protocole de cohérence sans passer par la DRAM, avec une latence intermédiaire (quelques dizaines à une centaine de cycles selon la distance). Un accès isolé paie toute la chaîne ; une rafale d'accès indépendants peut recouvrir une partie de la latence grâce au parallélisme mémoire, à condition que les MSHR et les files de requêtes ne soient pas saturés. C'est pourquoi un code qui fait un seul pointeur dépendant à la fois est particulièrement sensible : le pointeur suivant ne peut pas être demandé avant que le précédent ne revienne, et chaque miss s'additionne en série. Un parcours de liste chaînée de 20 éléments en DRAM prend ainsi environ 20 × 100 ns = 2 µs, alors qu'un tableau de 20 éléments préchargés peut coûter quelques cycles. Le nombre de lignes utiles par cache line (64 octets) et le nombre de lignes touchées par objet déterminent donc directement le budget.

**Une ligne de cache** mesure 64 octets sur x86 (et sur la plupart des architectures serveurs). Le CPU ne charge pas un octet isolé : il charge une ligne entière (parfois par secteurs de 32 octets) depuis le niveau inférieur. Ensuite, un accès proche (dans la même ligne) est quasi gratuit ; un accès dans une autre ligne peut coûter un accès cache complet.

**Le cache est organisé en ensembles** : une adresse mémoire est répartie entre un numéro d'ensemble (*set*), un *tag* et un offset dans la ligne. Pour un cache à $N$ voies (*N-way set associative*), chaque ensemble contient $N$ lignes ; une nouvelle ligne évince une ligne de la même voie. Un cache à 48 Ko, 12 voies, 64 octets par ligne contient 64 ensembles. Conséquence : deux adresses distantes d'un multiple de la taille du cache (par exemple 48 Ko) peuvent se disputer le même ensemble et s'évincer mutuellement, même si le cache est loin d'être plein : c'est un **conflit d'ensemble** (associativité). Les boucles qui parcourent des tableaux avec un pas de puissance de deux (64 Ko, 1 Mo) peuvent créer des conflits ; ajouter un padding ou changer l'ordre de parcours aide.

**Inclusif ou non inclusif** : la LLC peut être inclusive (elle contient une copie de tout ce qui est dans L1/L2), exclusive ou *victim cache* (non inclusive). Cela change le coût d'un miss et la manière dont les lignes sont évincées. Retenez surtout que la LLC est généralement **partagée** entre les cœurs d'un socket ou d'un CCD : un thread qui balaie de gros tableaux peut évincer les données chaudes d'un autre thread.

### Mécanisme pas à pas : que se passe-t-il lors d'un chargement ?

Prenons une instruction `mov rax, [rbx]` où `rbx` contient une adresse virtuelle d'un élément d'un tableau. Le parcours simplifié est le suivant :

1. **Calcul d'adresse et traduction** : l'unité d'adresse calcule l'adresse effective ; le TLB cherche la traduction virtuelle → physique (Module 4). Si elle manque, un page walk s'ajoute avant même l'accès au cache.
2. **L1D** : le cache L1 données (32-64 Kio, 4-6 cycles) est indexé par les bits de l'adresse physique. Si le `tag` correspond et que la ligne est valide, c'est un **hit** : la donnée est extraite de l'offset et l'instruction continue. Si la ligne est dans l'état M ou E pour ce cœur, pas de trafic externe.
3. **Miss L1** : la requête est enregistrée dans un **MSHR** ; le cache L2 du cœur est consulté (12-18 cycles). En cas de hit L2, la ligne est installée en L1 et la requête se termine. Pendant ce temps, d'autres chargements indépendants peuvent continuer si des MSHR et des ports mémoire sont libres.
4. **Miss L2** : la requête descend vers la LLC. Selon la topologie, elle consulte la tranche du CCD ou du socket (40-80 cycles). Si un autre cœur détient la ligne modifiée, la cohérence la transfère directement (latence intermédiaire selon la distance : même cœur, même CCD, autre CCD, autre socket).
5. **Miss LLC** : le contrôleur mémoire lit la ligne en DRAM locale (80-150 ns, soit 250-450 cycles à 3 GHz) ou distante (130-220 ns) puis la ligne est remontée et installée dans les niveaux traversés. Le cache peut aussi avoir à écrire une ligne sale évincée (*write-back*) vers la mémoire ou vers un autre cache.
6. **Reprise** : la donnée arrive, la µop de chargement se termine et l'instruction peut se retirer. Une chaîne de pointeurs dépendants fait les étapes 1 à 6 **en série** pour chaque élément ; un balayage séquentiel les recouvre grâce au préfetcheur.

**Exemple chiffré : tableau contigu contre liste chaînée.** Un tableau de 20 `uint64_t` contigus (160 octets, soit 3 lignes de 64 octets) parcouru séquentiellement tient dans trois lignes L1 après chargement : environ une dizaine de cycles par élément, et le préfetcheur charge les lignes suivantes à l'avance. Une liste chaînée de 20 nœuds dispersés en DRAM dont chaque nœud contient l'adresse du suivant impose 20 chargements dépendants : si 15 manquent le cache à 100 ns et 5 touchent la LLC à 25 ns, le temps est d'environ 15 × 100 + 5 × 25 = **1 625 ns**, soit environ 4 875 cycles à 3 GHz, pour lire seulement 160 octets utiles. C'est le même « travail algorithmique », mais un coût matériel très différent.

**Erreur fréquente** : raisonner en « nombre d'accès » sans regarder les lignes et les dépendances. Deux tableaux de même taille peuvent avoir des temps trois à dix fois différents selon leur disposition et le motif d'accès. **Lien HFT** : les carnets, tables de prix et files de messages doivent être contigus et compactés ; les pointeurs et les listes chaînées ajoutent des accès dépendants imprévisibles qui dominent la queue de latence.

## 3.2 Cohérence et partage entre cœurs

Si chaque cœur avait son propre cache sans coordination, deux threads écrivant la même variable verraient des valeurs différentes. Les protocoles de cohérence (MESI, MOESI, etc.) maintiennent l'illusion d'une mémoire unique :

- **M (Modified)** : la ligne est modifiée dans ce cache uniquement ; la mémoire principale est périmée.
- **E (Exclusive)** : la ligne est propre et présente uniquement dans ce cache.
- **S (Shared)** : la ligne est propre et peut être présente dans plusieurs caches.
- **I (Invalid)** : la ligne n'est pas valide dans ce cache.
- **O (Owned, MOESI)** : ligne modifiée mais partagée, le propriétaire fournit la donnée aux autres.

Lorsqu'un cœur veut écrire dans une ligne qu'il ne possède pas seul, il doit obtenir la propriété exclusive : les autres caches invalident leur copie. C'est une **requête de propriété** (*RFO*, *Read For Ownership*) suivie d'une invalidation. Si la ligne était modifiée ailleurs, la donnée doit d'abord être transférée. Ce trafic est invisible dans le code mais bien réel dans les performances.

### False sharing et true sharing

- **True sharing** : plusieurs threads accèdent réellement à la même donnée (compteur partagé, file d'ordres, carnet partagé). Le coût est intrinsèque ; il se réduit par le découpage (sharding), le passage de messages ou des structures concurrentes adaptées.
- **False sharing** : deux threads écrivent dans des variables **différentes** mais situées sur la **même ligne de cache**. Le matériel ne sait pas distinguer les octets : chaque écriture invalide la ligne chez l'autre cœur, qui doit la reprendre pour écrire la sienne. Le ping-pong de lignes peut multiplier le coût par 10 ou plus, et créer une latence erratique.

Exemple classique : deux compteurs par cœur dans un tableau `uint64_t counters[2]` : ils tiennent dans la même ligne de 64 octets si rien ne les sépare. Chaque incrémentation par deux cœurs différents provoque des invalidations mutuelles.

Déroulons le scénario cycle par cycle pour comprendre l'ampleur. Le cœur 0 possède la ligne en état M et incrémente son compteur : l'opération est locale et rapide, quelques cycles. Le cœur 1 veut incrémenter son propre compteur, situé dans la même ligne. Il doit envoyer une requête RFO pour obtenir la ligne en exclusivité ; le cache du cœur 0 doit rétrograder sa copie et fournir la ligne. Le cœur 1 attend donc le temps d'un aller-retour de cohérence, typiquement 40 à 100 cycles intra-socket, puis effectue son incrément. Immédiatement après, le cœur 0 veut incrémenter à nouveau et doit reprendre la ligne : les deux cœurs passent leur temps à se voler la même ligne au lieu de travailler. Dans une boucle serrée de 10 millions d'incréments par thread, le débit peut chuter d'un facteur 5 à 20 par rapport à des compteurs séparés, et surtout la latence par opération devient erratique car elle dépend de l'ordre d'arrivée des requêtes. Le `lock` implicite de `fetch_add` aggrave le phénomène : chaque opération atomique est déjà un accès exclusif, et le partage de ligne ajoute la migration de la ligne à chaque itération. Avec deux lignes distinctes alignées sur 64 octets, chaque cœur reste propriétaire de sa ligne et l'incrément ne quitte pas son L1. Mesurez toujours l'effet sur un cas où les deux threads travaillent réellement en parallèle : si l'un finit avant que l'autre ne commence, le partage ne se manifeste pas et le benchmark ne prouve rien.

### Mécanisme pas à pas : les états de cohérence et le coût d'une écriture

Pour éviter de réciter MESI sans le relier au matériel, suivez une même ligne à travers les cœurs. Supposez une variable `x` initialement lue par le cœur A puis modifiée par A, puis lue et modifiée par le cœur B.

1. **Lecture A** : la ligne n'est pas dans A ; A émet une requête de lecture. La DRAM ou la LLC fournit la ligne, installée en état **E** (exclusive, propre) ou **S** (shared, propre) selon qu'un autre cache la détient.
2. **Écriture A** : si la ligne est en **S**, A doit invalider les autres copies (requête RFO/invalidation) puis passer en **M**. Si elle est déjà en **E**, A passe directement en **M** sans trafic. En **M**, la copie de la DRAM est périmée ; une écriture ultérieure dans la même ligne reste locale et rapide.
3. **Lecture B** : B envoie une requête de lecture ; le contrôleur de cohérence localise la ligne chez A (état M), A fournit la donnée et rétrograde sa copie en **S** (ou **O** selon protocole), B installe la ligne en **S**. La donnée ne va pas forcément en DRAM : c'est un transfert cache-à-cache, plus rapide qu'un aller-retour mémoire.
4. **Écriture B** : B doit obtenir la propriété exclusive ; il envoie une requête d'invalidation/RFO, A invalide sa copie (**I**), B passe en **M** et écrit. Si la ligne avait été modifiée par A, la donnée à jour est transférée avant l'invalidation.
5. **Éviction** : si une ligne **M** est évincée de tous les caches, elle doit être écrite en DRAM (ou dans le cache suivant) pour ne pas perdre la modification ; une ligne **S** ou **E** propre peut être simplement abandonnée.

Le **coût** d'une écriture n'est donc pas constant : il dépend de l'état de la ligne et de sa propriétaire. Une écriture dans une ligne déjà **M** dans le L1 local coûte quelques cycles ; une écriture dans une ligne **S** partagée par un autre socket paie un aller-retour inter-sockets (des dizaines à des centaines de cycles) et le transfert éventuel. C'est pour cela qu'un compteur global atomique est un mauvais choix de conception : chaque incrément fait voyager la ligne d'un cœur à l'autre.

**Exemple chiffré** : si un aller-retour intra-socket pour obtenir la propriété exclusive coûte 60 cycles et que deux cœurs incrémentent le même compteur en alternance, 1 million d'incréments prennent au moins ~60 millions de cycles, soit 20 ms à 3 GHz. Avec deux compteurs locaux alignés sur des lignes distinctes, chaque incrément reste dans le L1 (disons 2 cycles) : ~2 millions de cycles, soit 0,67 ms, et le total est agrégé plus tard hors hot path.

**Erreur fréquente** : conclure d'un benchmark que le false sharing est absent parce que les threads ne s'exécutent jamais en même temps, ou oublier que `std::atomic` ne supprime pas le partage de ligne : il garantit l'atomicité, pas l'isolation du cache. Autre erreur : mettre du padding partout, y compris sur des données lues seules (une lecture concurrente en état S ne nécessite aucune invalidation tant que personne n'écrit). **Lien HFT** : un compteur par cœur, des files par thread et des structures de messages par paire producteur/consommateur évitent la cohérence sur le hot path ; on vérifie avec `perf c2c` et les `HITM` (Modules 8 et 9).

```cpp
// Mauvais : les deux compteurs partagent probablement une ligne
struct BadCounters { uint64_t rx; uint64_t tx; };

// Bon : chaque variable chaude a sa propre ligne (ou une structure par cœur)
struct alignas(64) PaddedCounter { std::atomic<uint64_t> value{0}; };
struct GoodCounters { PaddedCounter rx; PaddedCounter tx; };
```

En C++17, `std::hardware_destructive_interference_size` (si défini par l'implémentation) donne la taille de ligne recommandée ; `alignas(64)` est explicite et portable sur x86, à adapter si l'architecture diffère. Attention aux structures de taille multiple de 64 : si deux structures sont allouées contiguës, elles ne partagent pas de ligne ; si vous ajoutez un champ après, vous pouvez décaler le suivant et créer un partage inattendu. Vérifiez avec `static_assert(sizeof(GoodCounters) % 64 == 0)` ou un padding explicite.

**Le piège du rembourrage inutile** : les caches ne sont pas gratuits. Mettre 64 octets entre chaque petit objet peut faire exploser l'empreinte mémoire et dégrader la localité (plus de lignes à charger, plus de TLB). Le padding se justifie pour des variables **écrites fréquemment par des cœurs différents** ; pour des données lues seules, le partage n'est pas un problème (copies en S : lecture concurrente gratuite tant que personne n'écrit).

**4K aliasing et store forwarding** : sur certains CPU, un chargement peut entrer en conflit avec un stockage récent dont l'adresse diffère de 4 Ko (même index d'ensemble ou mauvaise prédiction d'alias), ce qui provoque un faux échec de *store-to-load forwarding* et ralentit le chargement. Cela apparaît dans des boucles de copie ou des structures à tailles critiques. Les compteurs `perf` spécifiques (`ld_blocks.no_sr`, `store_forward_blocks.*` selon CPU) et l'expérimentation aident à diagnostiquer.

## 3.3 Concevoir pour le cache

### Structures compactes et accès séquentiel

Le CPU et les préfetcheurs matériels adorent les accès **séquentiels** et **contigus**. Une recherche dichotomique dans un grand tableau fait des accès aléatoires (un par niveau) et rate souvent le cache ; un balayage linéaire d'un tableau compact, ou une table de hachage ouverte avec des seaux contigus, peut être plus rapide malgré une complexité algorithmique supérieure. En HFT, le carnet d'ordres et les tables de prix sont souvent des structures contiguës de petite taille, indexées par niveau ou par identifiant, plutôt que des arbres de pointeurs.

**SoA vs AoS** : si vous parcourez un champ sur tous les éléments (par exemple tous les prix), une structure de tableaux (*Structure of Arrays*) charge des lignes utiles et laisse les champs inutilisés hors du cache. Si vous accédez à tous les champs d'un même objet, un tableau de structures (*Array of Structures*) est adapté. En pratique : séparez les champs **chauds** (utilisés souvent) des champs **froids** (métadonnées, historique), et stockez les objets chauds dans un tableau compact.

Chiffrons l'écart sur un cas de carnet d'ordres. Imaginez 100 000 niveaux de prix, chacun décrit par un prix `int64_t`, une quantité `uint32_t`, un nombre d'ordres `uint16_t` et un pointeur vers l'historique `void*`, soit 32 octets par entrée en AoS. Pour calculer une moyenne de prix sur tous les niveaux, un parcours AoS charge 32 octets par entrée alors que 8 octets sont utiles : quatre fois plus de lignes de cache que nécessaire, soit 3,2 Mo lus au lieu de 0,8 Mo. En SoA, un tableau de `int64_t` prix de 800 Ko tient presque entièrement dans une LLC de 32 Mo et peut être parcouru par le préfetcheur séquentiel à pleine bande passante. En revanche, si la stratégie a besoin de prix et de quantité ensemble pour chaque niveau, un AoS compact de 16 octets sans le pointeur froid peut être plus efficace qu'un accès à deux tableaux distincts, car chaque ligne chargée contient les deux champs utiles. La bonne réponse dépend du motif d'accès dominant : identifiez quels champs sont lus ensemble à chaque événement, mesurez le nombre de lignes par événement avec `perf`, et évitez les structures dont la taille dépasse 64 octets alors que seuls quelques octets sont lus à chaque fois. Le pointeur vers l'historique illustre le troisième piège : un pointeur de 8 octets occupe la ligne et pointe vers une autre ligne, souvent froide, ce qui ajoute un accès dépendant et imprévisible.

**Procédure de choix AoS/SoA, pas à pas** :

1. Listez les champs lus à chaque événement du hot path et marquez-les chauds ; les champs d'audit, d'historique, de logs sont froids.
2. Pour le motif dominant, comptez les octets utiles par ligne de 64 octets. Si un parcours ne lit qu'un ou deux champs, un tableau par champ (SoA) améliore l'utilisation de la ligne et permet au préfetcheur de suivre un flux régulier.
3. Si un événement lit souvent tous les champs chauds d'un même objet, un AoS compact (sans champs froids ni pointeurs) évite deux flux distincts et reste contigu.
4. Vérifiez la taille de l'enregistrement : un `sizeof` de 48 ou 72 octets peut faire chevaucher deux lignes et ajouter un accès par objet. Ajoutez/retirez du padding en le mesurant, pas par principe.
5. Testez avec la taille de travail réelle (si le tableau tient déjà dans L2, le gain de SoA peut être masqué), puis avec une taille qui dépasse L2/LLC comme en production. Regardez `L1-dcache-load-misses`, `LLC-load-misses`, le nombre de lignes lues et la latence p99.

**Erreur fréquente** : choisir SoA parce que « c'est plus cache-friendly » sans regarder le motif. Un carnet qui pour chaque niveau lit prix + quantité + côté gagne souvent à garder ces trois champs ensemble dans une structure de 16-24 octets, tandis qu'un scan de statistiques sur les seuls prix gagne à séparer les tableaux. **Lien HFT** : la structure doit être dérivée du chemin d'accès réel (mise à jour par événement, calcul de VWAP, contrôle de risque), pas d'une mode.

**Séparation chaud/froid** : dans un nœud d'ordre, les champs prix, quantité, côté, statut sont lus à chaque événement ; l'identifiant client, l'horodatage de création ou un pointeur de journal ne sont nécessaires qu'à l'audit ou sur incident. Placez ces derniers dans une structure annexe, pour que le chemin critique ne charge pas des lignes inutiles.

**Éviter les pointeurs** : chaque pointeur est un accès supplémentaire, souvent imprévisible, avec une dépendance de données. Un tableau contigu indexé par un entier compact bat souvent une liste chaînée ou un arbre de pointeurs en latence, même si l'insertion est moins efficace. Pour les files d'ordres à forte rotation, on utilise des pools/arènes et des indices plutôt que des allocations individuelles.

**Alignement** : aligner les buffers et les structures chaudes sur 64 octets évite qu'une ligne soit partagée ou qu'un accès traverse deux lignes. `alignas(64)` sur un tampon de ring buffer et sur les têtes de file, `posix_memalign`/`aligned_alloc` pour les allocations dynamiques. Attention : sur certains modèles, les gros buffers alignés sur des tailles particulières peuvent créer des conflits d'ensemble (cache aliasing) ; les préfetcheurs matériels et les benchmarks le révèlent.

**Ring buffers** : un anneau producteur-consommateur bien conçu place les indices `head` et `tail` sur des lignes séparées, utilise des capacités puissance de deux pour remplacer le modulo par un masque, et évite les branches inutiles. On y revient au Module 8.

### Prefetch : matériel et logiciel

Le **préfetcheur matériel** détecte des motifs d'accès (séquentiel, pas constant, flux) et charge les lignes à l'avance. Il est aveugle aux accès aléatoires et aux pointeurs : une liste chaînée ne sera pas préchargée. Pour ces cas, on peut utiliser un **prefetch logiciel** (`__builtin_prefetch(ptr, rw, locality)` ou `_mm_prefetch`) à distance calculée, ou mieux, restructurer les données pour rendre l'accès séquentiel.

```cpp
// Exemple : traiter un lot de N entrées en préchargeant quelques itérations à l'avance
for (size_t i = 0; i < n; ++i) {
    if (i + 8 < n) __builtin_prefetch(&items[i + 8], 0, 1);
    process(items[i]);
}
```

Un prefetch trop tôt fait évincer la ligne avant usage ; trop tard, il ne sert à rien. La bonne distance dépend de la latence mémoire et du débit de la boucle : mesurez avec `perf stat -e l1d_pend_miss.*,l2_lines_in.*` ou des variantes selon CPU. Un prefetch sur une adresse invalide ou non mappée est généralement sûr (il est ignoré) mais peut coûter du temps ; ne le faites pas sur des pointeurs non validés dans du code sensible.

La distance se calcule approximativement à partir du nombre de cycles d'attente et du coût par itération. Si un accès DRAM coûte 300 cycles et que le corps de la boucle prend 20 cycles par élément, il faut précharger environ 15 itérations à l'avance (300 / 20) pour que la ligne soit arrivée au moment où l'élément est traité. Avec 8 itérations d'avance, il resterait 140 cycles d'attente ; avec 30, la ligne pourrait être évincée avant usage si le tableau dépasse la capacité du cache ou si plusieurs prefetchs se disputent les mêmes MSHR. Cette estimation est une point de départ : le préfetcheur matériel peut déjà couvrir les accès séquentiels, et un prefetch logiciel sur un accès que le matériel gère déjà ajoute des instructions inutiles. Sur un parcours aléatoire, le prefetch ne peut être calculé que si l'indice suivant est connu à l'avance ; dans une liste chaînée, l'adresse suivante dépend du chargement courant, donc un prefetch sur `node->next` ne peut partir qu'après avoir chargé `node`, ce qui ne masque pas la latence du saut suivant. Une technique fréquente consiste à parcourir par blocs : charger les adresses de plusieurs nœuds en parallèle (déroulage logiciel), puis émettre les prefetchs pour le bloc suivant. Enfin, les stores non temporels (`movntdq`) ne passent pas par le cache et s'accumulent dans des buffers de combinaison d'écriture (*write-combining buffers*) avant d'être vidés vers la mémoire ; il faut un alignement sur la ligne et une instruction de barrière (`sfence`) pour garantir l'ordre des écritures visibles. Utilisés sur un buffer relu immédiatement, ils forcent un aller-retour mémoire et coûtent plus cher qu'un store ordinaire.

### Écritures non temporelles et contournement du cache

Pour écrire de gros volumes qui ne seront pas relus de sitôt (journaux, buffers de log, copies de snapshots), les **stores non temporels** (`movntdq`, `_mm_stream_si128`, `_mm256_stream_si256`) évitent de polluer les caches et de déclencher des RFO pour chaque ligne. Attention : ils nécessitent un alignement, un acheminement mémoire approprié (`sfence` avant de rendre la donnée visible), et sont néfastes si la donnée est relue bientôt. En HFT, ils servent surtout aux journaux et aux copies hors chemin critique ; le hot path préfère garder ses données chaudes.

**CLFLUSH/CLWB** : vider explicitement une ligne peut être utile pour la persistance ou pour éviter des fuites, mais coûte cher et n'est pas un outil de performance pour le chemin critique.

## 3.4 Mesurer les caches avec `perf`

Les compteurs varient selon le CPU, mais les familles utiles sont :

```bash
perf stat -e cycles,instructions,branches,branch-misses,\
cache-references,cache-misses,L1-dcache-loads,L1-dcache-load-misses,\
LLC-loads,LLC-load-misses,dTLB-load-misses \
taskset -c 4 ./bench

perf c2c record -F 1000 -- taskset -c 4,6 ./bench
perf c2c report --stdio
```

`perf c2c` est l'outil de référence pour le **false sharing** : il détecte les accès concurrents à une même ligne (`HITM`, *Hit Modified*) et affiche les variables responsables. Il faut que le noyau et le CPU supportent les événements nécessaires, et que `perf_event_paranoid` soit réglé pour autoriser la mesure (en production, préférez une capability ou une politique de sécurité adaptée plutôt qu'un `-1` permanent).

Les ratios à interpréter :

- `cache-misses / cache-references` global donne une tendance, mais ne distingue pas L1/L2/L3.
- `L1-dcache-load-misses` et `LLC-load-misses` sont plus parlants pour un microbenchmark.
- `dTLB-load-misses` signale la pagination (Module 4).
- Un nombre élevé de `LLC-load-misses` sur un code qui ne lit que quelques Mo indique souvent un mauvais ordre d'accès ou un partage excessif.
- Corrélez toujours avec la latence observée : des cache misses peuvent être tolérables s'ils sont hors du chemin critique.

Une sortie typique mérite d'être lue en ratios plutôt qu'en valeurs absolues. Si `perf stat` rapporte 4 000 000 000 d'instructions, 2 000 000 000 de cycles, 50 000 000 de `L1-dcache-load-misses` et 8 000 000 de `LLC-load-misses` pour 100 000 000 de chargements L1, alors l'IPC vaut 2, le taux de miss L1 est de 50 % et le taux de miss LLC de 16 % des misses L1. Cela indique un accès très dispersé qui dépasse la capacité du cache de dernier niveau, et non un simple problème de L1. À l'inverse, un grand nombre de `L1-dcache-load-misses` avec très peu de `LLC-load-misses` signifie que les données tiennent en LLC : le coût est d'environ 40-80 cycles par miss, pas 100 ns, et une restructuration pour améliorer la localité L2 peut suffire. Attention aux événements génériques `cache-references` et `cache-misses` : selon le CPU, ils peuvent compter la LLC ou un autre niveau, et leur définition varie. Vérifiez `perf list` et les événements natifs disponibles (`lscpu`, `perf list | grep -i cache`) avant de comparer deux machines. Vérifiez aussi le nombre de runs et la charge : un taux de miss mesuré sur un warm-up incomplet ou sur un tableau de travail trop petit ne reflète pas le comportement en production. Un code qui parcourt 4 Mo en boucle peut avoir un taux de miss LLC faible alors que le même code sur 4 Go en production en aura un très élevé ; mesurez avec la taille et le motif d'accès réels.

### Lecture pas à pas de `perf stat` et `perf c2c`

```bash
perf stat -e cycles,instructions,branches,branch-misses,\
cache-references,cache-misses,L1-dcache-loads,L1-dcache-load-misses,\
LLC-loads,LLC-load-misses,dTLB-load-misses \
taskset -c 4 ./bench

perf c2c record -F 1000 -- taskset -c 4,6 ./bench
perf c2c report --stdio
```

**Sortie `perf stat` commentée (exemple)** :

```text
  2,000,000,000      cycles                  # fréquence moyenne déduite du temps écoulé
  4,000,000,000      instructions            # IPC = 2,00 insn/cycle
  1,000,000,000      L1-dcache-loads         # chargements passés en L1
    500,000,000      L1-dcache-load-misses   # 50 % des chargements ratent L1
     50,000,000      LLC-loads               # requêtes atteignant la LLC
     10,000,000      LLC-load-misses         # 20 % des chargements LLC ratent (DRAM)
    700,000,000      dTLB-load-misses        # symptôme possible de pagination
      4,000,000      branch-misses           # selon le code, bad speculation
```

1. **Calculez les ratios, pas les absolus** : `L1 misses / L1 loads = 50 %` indique un tableau de travail très dispersé ou des accès non contigus. `LLC misses / L1 misses` (ici 10 M / 500 M = 2 %) nuance le diagnostic : beaucoup de misses L1 mais peu de misses LLC signifie que les données tiennent dans la LLC, donc un coût de 40-80 cycles, pas 100 ns de DRAM. Il faut agir sur la localité L2/LLC ou la structure, pas nécessairement sur la DRAM.
2. **Croisez avec `dTLB-load-misses`** : un nombre élevé signale que les traductions de pages manquent aussi. Un parcours aléatoire peut cumuler un miss cache et un miss TLB (Module 4). Si les pages sont géantes, ce compteur doit baisser.
3. **Croisez avec la latence** : un taux de miss LLC élevé hors du chemin critique (par exemple un log horodaté toutes les secondes) peut être tolérable. Ce qui compte est la latence p99 de l'événement, pas le taux global sur tout le processus.
4. **Attention aux compteurs génériques** : `cache-references`/`cache-misses` peuvent compter la LLC ou un autre niveau selon le CPU. Préférez les événements explicites (`L1-dcache-*`, `LLC-*`, `dTLB-*`) et vérifiez leur disponibilité avec `perf list` ou `lscpu`.
5. **`perf c2c`** : `record -F 1000` échantillonne à 1 kHz (à ajuster selon la durée de la charge). Le rapport `--stdio` classe les lignes par nombre de `HITM` (*Hit Modified*) : une ligne de cache modifiée par un cœur et demandée par un autre, signe de partage d'écriture (false ou true sharing). Cherchez l'adresse, le symbole de la variable et les deux CPU concernés. Vérifiez que l'échantillonnage a vu assez d'événements : un `perf c2c` vide ne prouve pas l'absence de partage.
6. **`perf c2c` exige des privilèges** et un support des événements de cohérence. En VM ou sur certains CPU, il peut ne pas fonctionner ; utilisez alors un microbenchmark contrôlé (TP 2) et `numastat`/`/proc/interrupts` selon le cas.
7. **Répétez et alternez** : comparez A/B sur la même machine, même fréquence, même taille de travail, même affinité. Un run unique avec un cache chaud différent entre A et B est une preuve fragile.

**Erreur fréquente** : lire `cache-misses: 10 %` et conclure « 10 % de latence en plus ». Un miss L2, L3 et DRAM n'ont pas le même coût ; un miss prédit et recouvert par du parallélisme mémoire ou par le préfetcheur coûte moins qu'un miss dépendant. **Lien HFT** : utilisez ces compteurs pour orienter une hypothèse (structure, taille de travail, partage, pagination), puis validez avec la distribution de latence par événement.

## 3.5 TP 2 — Cache, alignement et false sharing

**Objectif** : mesurer l'effet du false sharing et le corriger, puis nettoyer un microbenchmark contaminé par le compilateur.

**But de chaque étape** :

| Étape | Ce que vous cherchez à prouver | Ce qu'il faut mesurer |
|---|---|---|
| 1 — benchmark naïf | deux variables sur la même ligne écrites par deux cœurs se disputent la ligne | temps total, dispersion entre runs, `HITM` dans `perf c2c` |
| 1 — version alignée | le padding supprime le ping-pong et stabilise la latence | même temps total, même nombre d'incréments, mêmes CPU |
| 2 — anti-optimisation | le compilateur ne supprime pas le travail mesuré et le résultat est utilisé | temps de la version vide/optimisée, assemblage `objdump -d` |
| 3 — tailles de travail | les paliers de latence correspondent aux capacités L1/L2/L3 | latence par accès et compteurs L1/LLC pour 64, 4 096, 65 536, 4 000 000 d'éléments |
| 4 — accès aléatoire | le préfetcheur matériel ne suit pas un parcours aléatoire dépendant | cycles par accès et LLC misses avec/sans prefetch logiciel |

**Étape 1 — Le benchmark naïf.** Deux threads incrémentent chacun un compteur situé dans la même ligne, sur deux cœurs physiques distincts (vérifiez `thread_siblings_list` ; par exemple CPU 4 et CPU 6 si 4 et 5 sont frères). Mesurez le temps total pour $10^7$ incrémentations par thread.

```cpp
#include <atomic>
#include <cstdint>
#include <thread>
#include <vector>
#include <chrono>
#include <cstdio>

struct Counters { std::atomic<uint64_t> a{0}, b{0}; }; // false sharing probable

int main() {
    Counters c;
    auto work = [](std::atomic<uint64_t>& x) {
        for (int i = 0; i < 10'000'000; ++i) x.fetch_add(1, std::memory_order_relaxed);
    };
    auto t0 = std::chrono::steady_clock::now();
    std::thread t1(work, std::ref(c.a));
    std::thread t2(work, std::ref(c.b));
    t1.join(); t2.join();
    auto t1n = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    printf("shared: %.3f s  a=%lu b=%lu\n", t1n, c.a.load(), c.b.load());
}
```

Épinglez chaque thread avec `pthread_setaffinity_np` (ou utilisez `taskset -c 4,6` pour le processus puis placez les threads dans le code) et refaites la mesure avec :

```cpp
struct alignas(64) Pad { std::atomic<uint64_t> v{0}; };
struct FixedCounters { Pad a, b; };
```

**Résultat attendu** : la version non alignée est souvent plusieurs fois plus lente, avec une variance élevée ; la version alignée est nettement plus rapide et stable. Le facteur exact dépend du CPU et de la charge. Utilisez `perf c2c` sur les deux versions et cherchez les lignes `HITM`.

Compilez la version naïve (enregistrez le code dans `/tmp/false_sharing.cpp`) et lancez-la sur deux cœurs distincts :

```bash
g++ -O2 -std=c++20 -pthread -o /tmp/false_sharing /tmp/false_sharing.cpp
taskset -c 4,6 /tmp/false_sharing
```

La version corrigée complète, à copier dans `/tmp/false_sharing_fixed.cpp` :

```cpp
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <thread>

struct alignas(64) PaddedCounter { std::atomic<uint64_t> value{0}; };
struct FixedCounters { PaddedCounter a, b; };

int main() {
    FixedCounters c;
    auto work = [](std::atomic<uint64_t>& x) {
        for (int i = 0; i < 10'000'000; ++i)
            x.fetch_add(1, std::memory_order_relaxed);
    };
    auto t0 = std::chrono::steady_clock::now();
    std::thread t1(work, std::ref(c.a.value));
    std::thread t2(work, std::ref(c.b.value));
    t1.join();
    t2.join();
    double elapsed = std::chrono::duration<double>(
        std::chrono::steady_clock::now() - t0).count();
    std::printf("fixed: %.3f s  a=%lu b=%lu\n", elapsed,
                c.a.value.load(), c.b.value.load());
    return 0;
}
```

```bash
g++ -O2 -std=c++20 -pthread -o /tmp/false_sharing_fixed /tmp/false_sharing_fixed.cpp
taskset -c 4,6 /tmp/false_sharing_fixed
```

**Étape 2 — Ne vous faites pas piéger par le compilateur.** Dans un benchmark de lecture, le compilateur peut supprimer une boucle dont le résultat n'est pas utilisé. Ajoutez un résultat imprimé ou un `asm volatile("" : : "r"(x) : "memory")` après la boucle, et vérifiez l'assembleur (`objdump -d` ou `perf annotate`) pour confirmer que le travail est réellement exécuté.

**Étape 3 — Localité.** Faites tourner le TP 1 avec un tableau de 64, 4 096, 65 536 et 4 000 000 d'éléments ; notez les latences par accès et les compteurs L1/LLC. Expliquez les paliers en fonction des tailles de L1, L2 et L3 de votre machine (`lscpu -C`).

**Étape 4 — Accès aléatoire.** Comparez un parcours séquentiel et un parcours aléatoire d'un tableau de 64 Mo (indices mélangés à l'avance). Mesurez les LLC misses et la latence par accès. Que se passe-t-il si vous ajoutez un `__builtin_prefetch` sur l'indice suivant du parcours aléatoire ? Pourquoi le prefetch matériel ne suffit-il pas ?

**Critères de réussite** : vous avez reproduit le false sharing, l'avez corrigé, constaté l'effet avec `perf`, et savez expliquer les paliers de cache et l'échec du prefetch matériel sur un parcours aléatoire.

### Lecture pas à pas des programmes du TP

**Version naïve** :

- `struct Counters { std::atomic<uint64_t> a{0}, b{0}; };` : deux `atomic` de 8 octets. Le compilateur les place typiquement côte à côte sur 16 octets, donc dans la **même ligne de 64 octets**. C'est la condition du false sharing.
- `std::thread t1(work, std::ref(c.a));` et `t2(work, std::ref(c.b));` : chaque thread incrémente son propre compteur, mais les deux écrivent la même ligne matérielle.
- `x.fetch_add(1, std::memory_order_relaxed);` : l'atomicité est garantie, mais `relaxed` n'impose pas d'ordre entre threads ; cela suffit pour un compteur où seul le total final importe. Le coût restant vient de la cohérence, pas de la barrière mémoire.
- `taskset -c 4,6 /tmp/false_sharing` : le masque d'affinité s'applique aux **threads** créés par le processus ; vérifiez avec `lscpu -e` que 4 et 6 sont sur des cœurs physiques différents (pas des frères SMT). Sans cela, le résultat est faussé.
- Le temps est mesuré autour des deux `join()`, ce qui inclut la création des threads et la fin de l'incrémentation ; pour comparer deux versions, gardez la même structure et répétez.

**Version alignée** :

- `struct alignas(64) PaddedCounter { std::atomic<uint64_t> value{0}; };` : chaque compteur est aligné sur 64 octets et occupe une ligne complète (avec du padding implicite).
- `struct FixedCounters { PaddedCounter a, b; };` : `a` et `b` sont chacun sur une ligne distincte. Vérifiez `sizeof(FixedCounters) == 128` et que `&c.a` et `&c.b` diffèrent d'un multiple de 64, pas seulement que `a` et `b` sont « à côté ».
- `c.a.value.load()` à la fin force une lecture réelle des valeurs et vérifie que les comptes sont bien 10 000 000 chacun. Un compteur faux (perte ou duplication) invalide la mesure.

**Commandes de compilation et d'exécution** :

- `g++ -O2 -std=c++20 -pthread` : `-pthread` est requis pour `std::thread` et les symboles POSIX ; sans lui, l'édition de liens peut échouer ou l'atomicité de certaines bibliothèques peut être incomplète.
- `perf c2c record -F 1000 -- taskset -c 4,6 ./bench` : relancez avec la version alignée et comparez le nombre de `HITM`. La version naïve doit montrer des accès concurrents sur la ligne des compteurs, la version alignée non (ou beaucoup moins).

**Étape 3 (tailles)** : le tableau de travail doit être touché entièrement avant mesure pour que les pages soient résidentes ; sinon les premiers accès mesurent des page faults et non la hiérarchie de cache. Pour chaque taille, calculez l'empreinte (nombre d'éléments × taille d'élément) et comparez-la aux tailles données par `lscpu -C` : 64 éléments tiennent en L1, 4 096 éléments de 8 octets = 32 Kio (limite L1), 65 536 × 8 = 512 Kio (L2), 4 000 000 × 8 = 32 Mio (L3/DRAM selon machine). Les paliers attendus séparent ces régimes, mais la machine réelle (SMT, préfetcheur, fréquence) peut les déplacer.

**Étape 4 (aléatoire)** : construisez la permutation à l'avance (hors mesure) pour que l'accès suivant soit aléatoire mais **dépendant** ; si vous utilisez un générateur à l'intérieur de la boucle, vous mesurez aussi le coût du générateur. Un `__builtin_prefetch(&table[next])` ne peut être émis que si l'indice `next` est déjà connu, ce qui limite son efficacité sur une chaîne de pointeurs ; sur un tableau de taille 64 Mo, le prefetch matériel ne peut pas deviner les indices aléatoires et le TLB est aussi mis à contribution (Module 4).

**Pièges** : réutilisez la même ligne de commande et la même machine pour A et B ; vérifiez que `std::thread` n'a pas été placé sur le même cœur par l'ordonnanceur (`taskset` au niveau du processus ne garantit pas toujours la répartition) ; un `perf` sur un binaire trop court échantillonne peu de lignes, allongez la charge ou augmentez la fréquence d'échantillonnage avec mesure de l'overhead.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Aucun effet du padding | Les compteurs ne sont pas sur la même ligne, ou les threads sur le même cœur/SMT | Vérifier `sizeof`, adresses (`&c.a`, `&c.b`), affinité réelle |
| `perf` refuse de mesurer | `perf_event_paranoid` trop restrictif | Utiliser `sudo` sur machine de test ou capability adaptée, ne pas assouplir en prod |
| Résultats très variables | Fréquence, IRQ, SMT, autres tâches | Isoler, fixer la fréquence, répéter et alterner |
| Code trop rapide | Boucle supprimée ou vectorisée différemment | Lire l'assembleur, utiliser le résultat, `asm volatile` |
| `perf c2c` vide | CPU/noyau sans support ou événements indisponibles | Vérifier `perf list`, utiliser un autre outil/compteur |

## 3.6 Vérifiez votre compréhension

1. Pourquoi deux variables différentes peuvent-elles provoquer des invalidations de cache ? Comment le détecter et le corriger ?
2. Qu'est-ce qu'un conflit d'ensemble et comment un pas de puissance de deux peut-il le provoquer ?
3. Pourquoi vaut-il mieux stocker des indices compacts que des pointeurs dans une structure parcourue sur le chemin critique ?
4. Quand un store non temporel est-il utile, et quels sont ses pièges ?
5. Pourquoi le prefetch matériel est-il inefficace sur une liste chaînée ? Que peut-on faire ?
6. Comment `perf c2c` met-il en évidence le false sharing, et pourquoi faut-il tout de même interpréter avec prudence ?

**Éléments de réponse**

1. Parce que le cache travaille par lignes de 64 octets : deux variables sur la même ligne sont invalidées mutuellement quand deux cœurs écrivent.
    - On le détecte avec `perf c2c` (HITM) ou un microbenchmark, on corrige par `alignas(64)`, le padding ou la séparation des structures par cœur.

2. Une adresse est répartie entre ensemble, tag et offset :
    - Deux adresses distantes d'un multiple de la taille du cache (ou d'un pas critiquement aligné) peuvent viser le même ensemble et s'évincer mutuellement malgré des voies libres ailleurs.

3. Chaque pointeur ajoute un accès dépendant et souvent imprévisible :
    - Un indice compact dans un tableau contigu améliore la localité, permet le préchargement et réduit les lignes nécessaires.

4. Pour de gros volumes écrits une fois et non relus (journaux, copies), afin d'éviter de polluer les caches et les RFO :
    - Pièges : alignement requis, `sfence` de visibilité, et forte dégradation si la donnée est relue rapidement.

5. Le préfetcheur matériel détecte des motifs réguliers :
    - Une liste chaînée a des adresses dépendantes imprévisibles.
    - On peut aplatir la structure en tableau contigu, utiliser un prefetch logiciel à distance, ou précharger par lots.

6. Il échantillonne les accès et repère les lignes modifiées partagées entre cœurs :
    - Il faut vérifier que l'échantillonnage est suffisant, que les threads sont bien placés et que le coût observé est réellement dans le chemin critique.


> **À retenir**
> - **64 octets** est l'unité de travail du cache : alignez, séparez le chaud du froid, évitez le partage d'écriture.
> - **La localité et le parcours séquentiel** battent souvent les structures à pointeurs et les algorithmes asymptotiquement meilleurs.
> - Le **false sharing** se détecte avec `perf c2c` et se corrige par le padding/alignement ou par le découpage par cœur.
> - Prefetch et stores non temporels sont des outils **spécifiques**, à mesurer ; ils ne remplacent pas une bonne structure de données.

# Module 4 — TLB, pagination et huge pages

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

Un exemple de traduction permet de fixer les ordres de grandeur. Soit une adresse virtuelle `0x00007f2a3c4d5e6f`. En 4 niveaux, l'index PML4 est obtenu par `(adresse >> 39) & 0x1ff`, l'index PDPT par `(adresse >> 30) & 0x1ff`, l'index PD par `(adresse >> 21) & 0x1ff`, l'index PT par `(adresse >> 12) & 0x1ff`, et l'offset par `adresse & 0xfff`. Le registre `CR3` pointe vers la table PML4 du processus ; chaque table contient 512 entrées de 8 octets, soit 4 Ko. Pour une page de 4 Ko, il faut donc lire quatre entrées (PML4, PDPTE, PDE, PTE) avant de connaître l'adresse physique, puis lire la donnée : sans TLB ni caches de tables, un accès peut nécessiter jusqu'à cinq accès mémoire. Une table PML4 de 4 Ko couvre 512 × 512 × 512 × 4 Ko = 512 Go d'espace virtuel avec des pages de 4 Ko. Si une entrée PDE a le bit `PS` activé pour une page de 2 Mo, le niveau PTE n'est pas lu et l'offset utilise 21 bits ; le page walk s'arrête un niveau plus tôt, et une seule entrée TLB couvre alors 2 Mo. Pour une page de 1 Go, l'entrée PUD (PDPTE) a le bit `PS` et l'offset utilise 30 bits : le page walk s'arrête au niveau PUD sans lire le PD ni le PT, et la couverture par entrée TLB devient énorme. Le revers est la granularité : allouer une page de 1 Go exige 1 Go de mémoire physique contiguë, ce qui est difficile à obtenir après un démarrage prolongé sans réservation préalable.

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

## 4.6 TP 3 — TLB : 4 Ko, 2 Mo et 1 Go

**Objectif** : mesurer l'effet des pages géantes sur un parcours aléatoire en mémoire, puis vérifier la répartition NUMA.

**But des étapes.** L'étape 1 établit la **ligne de base** en pages de 4 Ko : sans elle, aucun gain n'est interprétable. L'étape 2 isole l'effet de THP sur le même binaire et le même parcours, en vérifiant dans `smaps_rollup` que les pages sont réellement promues. L'étape 3 compare avec un pool HugeTLB explicite, prévisible mais à réserver, pour séparer le coût de gestion (compaction, `khugepaged`) du gain de traduction. L'étape 4 vérifie que la localité NUMA n'est pas annulée par une page géante : une grande page distante reste un accès distant. À chaque étape, notez les cycles par accès, les misses TLB et la résidence réelle des pages.

**Préparation** : vérifiez le support.

```bash
lscpu | grep -i -E 'la57|pdpe1gb'
grep -o -E 'pdpe1gb|pse|pcid' /proc/cpuinfo | sort -u
cat /proc/meminfo | grep -i huge
```

**Étape 1 — Parcours aléatoire.** Écrivez un programme qui alloue un tableau de $N$ entrées de 64 octets (pour que chaque accès touche une ligne distincte), crée une permutation aléatoire (cycle de permutation), puis effectue $K$ accès suivis dans cet ordre. Mesurez les cycles par accès avec `rdtscp`. Testez $N$ correspondant à environ 8 Mo, 64 Mo et 512 Mo.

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

**Étape 2 — 4 Ko vs THP.** Ajoutez `madvise(ptr, size, MADV_HUGEPAGE)` (et vérifiez que THP est en `madvise` ou `always`), puis comparez les cycles par accès et les compteurs `dTLB-load-misses`. Vérifiez dans `/proc/<pid>/smaps_rollup` la part d'`AnonHugePages`.

**Étape 3 — Hugetlbfs explicite.** Réservez des pages 2 Mo :

```bash
  # machine de test uniquement ; dimensionnez selon vos besoins
echo 512 | sudo tee /sys/kernel/mm/hugepages/hugepages-2048kB/nr_hugepages
grep -i huge /proc/meminfo
```

**Lecture pas à pas de cette commande.** `echo 512 | sudo tee .../nr_hugepages` demande au noyau de réserver 512 pages de 2 Mo, soit **1 Gio de RAM** (512 × 2 Mio) sur des blocs physiques contigus. Le pool peut être partiellement satisfait si la mémoire est fragmentée : lisez la nouvelle valeur de `HugePages_Total` dans `/proc/meminfo`, elle peut être inférieure à 512. `HugePages_Free` indique ce qui reste disponible pour vos `mmap`. Si vous avez plusieurs nœuds, cette écriture répartit selon la politique par défaut ; pour cibler un nœud, écrivez plutôt dans `/sys/devices/system/node/nodeN/hugepages/hugepages-2048kB/nr_hugepages`. Après la réservation, vérifiez `grep -i huge /sys/devices/system/node/node*/meminfo` et gardez le pool dans une limite qui laisse de la mémoire aux autres services : un pool plein peut faire échouer les allocations ordinaires.

Adaptez le programme pour mapper avec `mmap(nullptr, size, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS|MAP_HUGETLB|MAP_HUGE_2MB, -1, 0)`, puis `MAP_POPULATE` ou un toucher explicite avant la mesure. Vérifiez `HugetlbPages` dans `smaps_rollup` et comparez les cycles par accès.

**Étape 4 — NUMA.** Si la machine a plusieurs nœuds, lancez le programme avec `numactl --membind=0 --cpunodebind=0`, puis avec `--membind=1 --cpunodebind=0` (accès distant). Comparez latence et `numastat`. Regardez les pages géantes par nœud :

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

### Prérequis et vocabulaire

Ce module s'appuie sur les pages, le TLB et le first-touch du Module 4, ainsi que sur la topologie du Module 2. Voici les termes employés ensuite.

| Terme | Définition simple |
|---|---|
| **Nœud NUMA** | groupe de cœurs partageant un contrôleur mémoire et une latence propre vers la RAM ; un socket peut former un ou plusieurs nœuds selon le mode BIOS (NPS/SNC). |
| **Accès local / distant** | accès à une page située sur le contrôleur mémoire du nœud qui exécute le thread / sur un autre nœud. Le distant traverse l'interconnexion inter-sockets ou inter-CCD. |
| **Distance NUMA** | valeur relative affichée par `numactl -H` (10 = local, 21 ≈ deux fois plus loin) ; ce n'est pas une latence en nanosecondes. |
| **First-touch** | règle d'allocation de Linux : la page physique est choisie au premier accès, sur le nœud du CPU qui déclenche le défaut de page. |
| **VMA** (*Virtual Memory Area*) | description d'une région virtuelle d'un processus (`mmap`, tas, pile) conservée par le noyau ; elle ne contient pas encore de pages physiques. |
| **Défaut de page** | exception levée au premier accès à une page non résidente ; le noyau alloue et mappe le cadre physique, sur le nœud déterminé par la politique du thread courant. |
| **`mbind` / `set_mempolicy`** | appels qui appliquent une politique respectivement à une plage mémoire / aux allocations futures d'un thread. `get_mempolicy` relit la politique. |
| **`MPOL_DEFAULT`, `LOCAL`, `BIND`, `PREFERRED`, `INTERLEAVE`** | politiques d'allocation : comportement par défaut, nœud courant, liste strictement autorisée, préférence avec repli, répartition en tourniquet. |
| **`cpuset.cpus` / `cpuset.mems`** | fichiers d'un cgroup cpuset qui restreignent les CPU et les nœuds mémoire accessibles par un service. |
| **AutoNUMA / `numa_balancing`** | mécanisme du noyau qui détecte les accès distants et migre pages ou threads ; utile en général, source de variabilité en HFT. |
| **NPS / SNC** | modes BIOS AMD (*NUMA Per Socket*) / Intel (*Sub-NUMA Clustering*) qui découpent un socket en plusieurs nœuds pour rapprocher cœurs et mémoire. |
| **`numastat` / `numa_maps`** | outils d'observation : compteurs agrégés par nœud / détail par VMA du placement réel des pages d'un processus. |
| **`mlock` / `mlockall`** | verrouillent des pages en RAM pour empêcher swap et reclaim ; ils ne choisissent pas le nœud. |
| **Overcommit / OOM killer** | sursouscription de la mémoire autorisée par le noyau / mécanisme qui tue un processus quand la mémoire ou le cgroup est épuisé. |
| **Swap / reclaim** | écriture des pages anonymes sur disque / récupération de pages (anonymes ou page cache) sous pression mémoire. |

**Pourquoi ce module compte.** Un serveur de trading moderne a presque toujours plusieurs nœuds NUMA, ne serait-ce que par socket ou par CCD. Sur un accès qui rate les caches, la différence entre 90 ns (local) et 160 ns (distant) représente environ 70 ns, soit 210 cycles à 3 GHz, **par accès**. Un parcours dépendant de 1 000 accès paie donc 70 µs de plus, et cette pénalité s'ajoute aux pics quand le lien inter-sockets est congestionné. Le piège est que rien dans le code ne dit « je suis sur le mauvais nœud » : seul le placement réel des pages et l'affinité des threads le révèlent.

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

**Lecture pas à pas de `numactl -H`.** La première ligne (`available: 2 nodes (0-1)`) indique le nombre de nœuds exposés par le noyau ; ce nombre dépend du BIOS (NPS/SNC) et peut être supérieur au nombre de sockets. `node 0 cpus:` et `node 1 cpus:` listent les CPU logiques rattachés à chaque nœud : servez-vous-en pour choisir les cœurs de vos threads critiques et vérifier qu'ils ne sont pas à cheval sur deux nœuds. `size` est la capacité totale de RAM vue pour le nœud, `free` ce qui reste disponible ; un `free` faible sur un nœud alors que l'autre est libre explique un échec de `MPOL_BIND`. La matrice `node distances` donne une distance relative : 10 sur la diagonale (accès local), 21 entre sockets ici. Les valeurs exactes (10, 12, 21, 32, etc.) sont propres à la plateforme ; ne les interprétez pas comme des nanosecondes, mais comme un ordre relatif. `lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE` complète la carte : `CPU` est le numéro logique (SMT inclus), `CORE` le cœur physique, `SOCKET` le paquet, `NODE` le nœud NUMA, `ONLINE` indique si le CPU est actif. Un même `CORE` sur deux lignes = deux threads SMT ; un même `NODE` avec des `CORE` différents = cœurs physiques partageant le contrôleur mémoire du nœud.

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

**Exemple chiffré du piège du first-touch.** Un buffer de 256 MiB représente `256 × 1024 / 4 = 65 536` pages de 4 Kio. Le thread principal, épinglé sur le nœud 0, alloue et remplit le buffer : les 65 536 pages sont allouées sur le nœud 0. On crée ensuite un thread de travail sur le nœud 1 qui parcourt une table de 1 000 entrées pointant aléatoirement dans ce buffer. Si chaque accès rate les caches et vise une page sur le nœud 0, chaque accès paie environ 160 ns au lieu de 90 ns, soit **70 µs de plus** pour 1 000 accès dépendants — un coût qui peut dépasser tout le budget de latence d'une décision. La correction ne consiste pas à migrer les pages après coup avec `move_pages` (coûteux), mais à faire allouer et toucher chaque buffer par le thread qui l'utilisera, ou à appliquer une politique `MPOL_BIND` avant le premier toucher. Après correction, `numastat -p <pid>` doit montrer les pages du thread 1 sur le nœud 1 et les compteurs `Numa_Miss` proches de zéro pour son flux local. Autre subtilité : deux threads partageant le même buffer mais sur des nœuds différents ne peuvent pas tous les deux être locaux ; il faut alors **dupliquer** le buffer par nœud (chacun avec sa copie alimentée localement) ou déplacer le thread sur le nœud des données, pas espérer qu'une seule copie soit locale pour tous.

**Erreur fréquente** : croire que `malloc` ou `mmap` « appartient » au nœud où l'appel a été fait, ou que `mlock` fixe le placement. C'est le **premier accès** qui décide, et `mlock` ne fait que retenir la page là où elle est déjà. Autre erreur : lancer un benchmark avec `numactl --membind=0` puis conclure sur le NUMA en oubliant que le benchmark a modifié le placement qu'il prétend mesurer. **Lien HFT** : le placement se décide à l'initialisation, se vérifie avec `numastat`/`numa_maps`, et se fige avant la phase de trading ; sur le hot path, aucune migration ni défaut de page ne doit avoir lieu.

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

**Lecture pas à pas du code.**

- `#include <numaif.h>` déclare `mbind`, `set_mempolicy` et les constantes `MPOL_*` ; `#include <numa.h>` fournit les utilitaires libnuma (dont vous pouvez avoir besoin pour `numa_available()` et l'édition de liens `-lnuma`). Vérifiez que la bibliothèque est installée et que l'en-tête correspond à votre noyau.
- `unsigned long nodemask = 1UL << 0;` construit un masque de nœuds : le bit 0 représente le nœud 0. Pour le nœud 1, écrivez `1UL << 1` ; pour les nœuds 0 et 1, `(1UL << 0) | (1UL << 1)`. Le masque a la largeur d'un `unsigned long` sur la plateforme (64 bits sur x86-64).
- `mbind(ptr, len, MPOL_BIND, &nodemask, sizeof(nodemask) * 8, flags)` : `ptr` doit être aligné sur une page et `len` couvre la plage ; le cinquième argument est le nombre de bits valides dans le masque, soit `sizeof(unsigned long) * 8` (et non `sizeof(nodemask)` seul). `MPOL_BIND` impose la liste ; sans `MPOL_MF_MOVE`, seules les pages **pas encore touchées** respecteront la politique. Avec `MPOL_MF_MOVE`, le noyau tente de déplacer les pages existantes, ce qui coûte cher et peut provoquer des shootdowns TLB. Le test `!= 0` puis `perror` est essentiel : un `mbind` sur une plage déjà peuplée ou hors cpuset peut échouer silencieusement si vous ignorez le retour.
- `set_mempolicy(MPOL_BIND, &nodemask, ...)` : fixe la politique par défaut du **thread appelant** pour ses allocations futures ; elle n'est pas rétroactive sur les pages déjà allouées ni sur les autres threads. `MPOL_PREFERRED` remplace `MPOL_BIND` si vous acceptez un repli sur un autre nœud quand le nœud préféré est plein ; `MPOL_LOCAL` utilise le nœud du CPU courant sans liste explicite. Appelez cette fonction dans chaque thread après son épinglage, ou utilisez `numactl` au lancement.
- Erreur classique : allouer avec `malloc` puis appeler `mbind` **après** avoir initialisé le buffer ; les pages sont déjà sur un nœud et ne bougeront pas sans `MPOL_MF_MOVE`. L'ordre correct est : `mmap`/`malloc` (réservation virtuelle) → `mbind`/`set_mempolicy` → pré-touch sur le nœud cible. Vérifiez le placement ensuite avec `/proc/<pid>/numa_maps` (chaque VMA indique `N0=… N1=…`) plutôt que de supposer que l'appel a suffi.

**Lecture pas à pas des options `numactl`.**

- `--cpunodebind=0` restreint l'affinité du processus aux CPU du nœud 0 ; `--membind=0` impose que les allocations soient sur le nœud 0 (équivalent pratique de `MPOL_BIND`). Ensemble, ils forcent le couple thread+mémoire sur le même nœud.
- `--preferred=0` préfère le nœud 0 mais se rabat sur un autre nœud si la mémoire manque : plus tolérant, moins déterministe. `--interleave=all` répartit les pages en tourniquet sur tous les nœuds : utile pour maximiser la bande passante agrégée d'une charge parallèle, défavorable à la latence d'un buffer critique qui sera partiellement distant.
- Attention : `numactl` applique la politique au processus et à ses threads au lancement ; un thread qui change ensuite sa politique ou un cgroup `cpuset` plus restrictif peut modifier le résultat effectif. Vérifiez toujours avec `numactl --show` dans le processus et `numa_maps` sur le mapping.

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

**But des étapes.** L'étape 1 établit la carte réelle (nœuds, CPU, distances) sans laquelle on ne peut pas interpréter les mesures. L'étape 2 reproduit le bug classique : allocation sur le nœud 0, travail sur le nœud 1, puis vérification du placement dans `numastat`. L'étape 3 corrige par le first-touch local : chaque thread alloue et initialise ce qu'il utilise, et l'on compare les deux scénarios à charge identique. L'étape 4 remplace le hasard du first-touch par une politique explicite (`mbind`/`MPOL_BIND`), y compris le cas volontairement défavorable d'un thread sur le nœud 1 lisant un buffer lié au nœud 0, et observe les échecs quand la politique est impossible. L'étape 5 combine pages géantes et NUMA pour vérifier que la taille de page ne corrige pas un mauvais placement, et que `numa_balancing` ajoute ou non de la variabilité.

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

### Lecture pas à pas du programme et des commandes

**Le programme `numa_touch.c`.**

- `size_t bytes = mb << 20;` : convertit des MiB en octets (256 MiB = 268 435 456 octets, soit 65 536 pages de 4 Kio). Le paramètre est volontairement en MiB pour lire facilement la taille du buffer.
- `mmap(NULL, bytes, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0)` : réserve la plage virtuelle. Aucune page physique n'est encore choisie ; le nœud dépendra du thread qui touchera chaque page et de sa politique au moment du défaut de page.
- `clock_gettime(CLOCK_MONOTONIC, ...)` et `now()` : chronomètre monotone, non affecté par les changements d'heure ; il mesure la durée du **premier toucher** (allocation + mapping), pas une lecture chaude. La précision est suffisante pour comparer des runs de plusieurs dizaines de millisecondes.
- `for (size_t i = 0; i < bytes; i += 4096) { p[i] = ...; sum += p[i]; }` : écrit un octet par page puis le relit. C'est le **pré-touch** explicite : chaque itération provoque un défaut de page mineur (allocation d'un cadre et mise à jour du PTE), puis l'écriture matérialise la page sur le nœud courant. Le pas de 4 096 doit correspondre à la taille de page de la plateforme ; avec des pages géantes, cette boucle ne pré-touche qu'un octet par page de 4 Kio et ne crée pas de THP à elle seule (il faut `madvise` ou le pool).
- `printf("%zu MiB touchés en %.4f s (%.1f Mo/s)...", mb, elapsed, mb / elapsed, ...)` : le débit affiché est le nombre de MiB pré-touchés par seconde. Un débit plus faible en accès distant qu'en local est le symptôme attendu, mais il dépend aussi du coût des défauts de page et de la bande passante mémoire : ce n'est pas une mesure de latence d'accès chaude. Pour la latence chaude, utilisez le programme du TP 3 (parcours aléatoire) ou une boucle de lecture après pré-touch.

**Lire les commandes.**

- `gcc -O2 -Wall -Wextra ...` : compile sans supprimer la boucle de pré-touch (elle a un effet observable et `sum` est utilisé). Vérifiez qu'aucun avertissement ne signale une conversion de taille ou un type tronqué.
- `numactl -H` et `numastat -m` : relevez la carte et l'état **avant** l'expérience. `numastat -m` agrège par nœud les compteurs `Numa_Hit`/`Numa_Miss`, `MemTotal`/`MemFree` ; notez la consommation initiale pour distinguer vos allocations de celles des autres services.
- `numactl --cpunodebind=0 --membind=0 /tmp/numa_touch 256` : exécute le thread sur un CPU du nœud 0 et impose que ses allocations soient sur le nœud 0 ; c'est le cas « local » de référence. `--membind=1` avec le même `--cpunodebind=0` force le thread du nœud 0 à allouer/toucher sur le nœud 1 : le débit de pré-touch baisse, et le premier toucher paie le chemin inter-sockets à chaque défaut.
- `--preferred=0` : compare la politique préférentielle ; sur une machine où le nœud 0 a de la mémoire libre, le résultat doit ressembler au local, mais la garantie de localité n'est pas stricte si le nœud se remplit.
- `perf stat -e cycles,instructions,page-faults,minor-faults numactl ...`: `page-faults` et `minor-faults` doivent être du même ordre que le nombre de pages touchées (environ 65 536 pour 256 MiB), ce qui vérifie que le pré-touch fait bien un défaut par page. Un écart important (par exemple beaucoup plus de fautes) signale des THP, des migrations ou une fragmentation ; un écart plus faible peut venir d'un compteur qui ne voit qu'une partie des fautes selon l'environnement.
- Pour observer `numastat -p <pid>` et `numa_maps`, le programme doit rester vivant : ajoutez un `sleep(30)` avant la sortie ou lancez-le en arrière-plan (`&`), puis lisez `/proc/<pid>/numa_maps`. Dans `numastat -p`, la colonne `Numa_Miss` élevée sur le nœud du thread signale des accès distants ; dans `numa_maps`, la ligne du mapping affiche la politique et le nombre de pages par nœud (`N0=65536 N1=0` par exemple). Si vous voyez `N0=0 N1=65536` alors que le thread est sur le nœud 0, la politique ou le thread d'allocation n'est pas celui attendu.
- Enfin, ne comparez que des runs avec la même charge, le même nombre de pages et le même état de fragmentation. Un premier run après démarrage peut être plus rapide qu'un run après plusieurs expériences parce que la mémoire fraîche est plus facile à allouer.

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

# Module 6 — Ordonnancement, isolation et interruptions

> **Objectifs**
>
> - Comprendre le cycle de vie d'un thread Linux : états, réveil, migration, préemption, steal time.
> - Choisir un modèle d'exécution déterministe : thread épinglé, boucle de polling, ordonnanceur temps réel ou `SCHED_DEADLINE`.
> - Isoler des cœurs avec `isolcpus`, `nohz_full`, `rcu_nocbs`, `TUNED` et vérifier l'absence de bruit.
> - Router les interruptions (IRQ, timers) et configurer un noyau/BIOS adapté à la latence.
> - Mesurer et diagnostiquer les perturbations : `ftrace`, `trace-cmd`, `cyclictest`, `/proc/interrupts`, `softirqs`.
> - Réaliser le TP 5 : isoler un cœur et mesurer le bruit résiduel.

**Durée** : 5 h · **Prérequis** : Modules 2-5 · **TP associé** : TP 5.

## 6.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module suppose connus les notions de cœur/SMT, d'IRQ (chapitre **Préliminaires**, P.2 et P.9), de cache et de TLB (Modules 3 et 4). Voici le vocabulaire d'ordonnancement et d'isolation utilisé ensuite.

| Terme | Définition simple |
|---|---|
| **Ordonnanceur** | partie du noyau qui choisit, sur chaque cœur, quel thread prêt s'exécute à un instant donné. |
| **Runnable / running** | un thread runnable est prêt mais attend un cœur ; running signifie qu'il est en train de s'exécuter sur un cœur. Trop de runnables = attente et jitter. |
| **Préemption** | retrait du CPU à un thread au profit d'un autre plus prioritaire ou dont l'échéance est plus proche ; le contexte est sauvegardé puis restauré. |
| **Context switch** | changement de thread sur un cœur : sauvegarde/restauration des registres, changement d'espace mémoire (et de TLB), effet sur les caches. |
| **Jitter** | variation de la latence d'un événement à l'autre ; c'est la queue et la variance qui comptent en HFT, pas la moyenne. |
| **CFS / EEVDF** | ordonnanceur des tâches normales (`SCHED_OTHER`) : équité proportionnelle au poids (`nice`), avec des échéances virtuelles pour EEVDF. |
| **Temps réel POSIX** | `SCHED_FIFO` (priorité stricte, reste jusqu'à blocage/yield), `SCHED_RR` (même chose avec quantum), `SCHED_DEADLINE` (budget par période). |
| **`nice`** | poids d'une tâche `SCHED_OTHER`, de -20 (prioritaire) à 19 (faible) ; n'a pas le sens d'une priorité stricte temps réel. |
| **Affinité** | ensemble de CPU sur lesquels un thread peut s'exécuter (`taskset`, `sched_setaffinity`, `cpuset`). |
| **IRQ / MSI-X** | interruption matérielle / forme moderne véhiculée par message PCIe, routée vers un vecteur et donc vers un cœur. |
| **Softirq / ksoftirqd** | traitement différé des interruptions (réseau, block, timers) exécuté au retour d'IRQ ou par un thread noyau par cœur. |
| **IPI** | interruption envoyée d'un cœur à un autre (réveil, shootdown TLB, arrêt). |
| **NMI / SMI** | NMI : interruption non masquable utilisée par le noyau/PMU ; SMI : interruption firmware invisible à l'OS, souvent liée au BMC/gestion. |
| **Tick / hrtimer** | interruption périodique de l'ordonnanceur / minuteur haute résolution ; `nohz_full` supprime le tick sur un cœur dédié. |
| **`isolcpus`, `nohz_full`, `rcu_nocbs`** | paramètres noyau qui retirent des cœurs de l'ordonnanceur général / arrêtent le tick / déportent les callbacks RCU. |
| **kthread / RCU** | thread noyau (`kworker`, `rcuop`, `ksoftirqd`, `migration`, `khugepaged`) / mécanisme de libération différée sans verrou dont les callbacks peuvent réveiller un cœur. |
| **Busy-poll** | le thread reste actif à interroger une file ou la NIC au lieu de dormir et d'être réveillé par IRQ. |
| **Steal time** | temps où le vCPU est prêt mais où l'hyperviseur ne lui donne pas de CPU physique (virtualisation). |
| **`cyclictest`** | outil qui mesure l'écart entre réveil attendu et réveil réel d'un thread temps réel périodique. |

**Pourquoi ce module compte.** Un thread critique ne court pas seul : il partage son cœur avec l'ordonnanceur, les IRQ, les softirqs, les kthreads et le tick du noyau. Chaque préemption coûte non seulement le temps du gestionnaire, mais aussi du cache froid, du TLB rechargé et un prédicteur de branche dérouté. Un système dont le code est parfait mais qui reçoit une IRQ réseau de 2 µs sur le cœur critique toutes les millisecondes produit une latence de queue inacceptable. L'isolation et le routage des IRQ ne sont donc pas des « optimisations système » optionnelles : ce sont des conditions pour que les chiffres des modules précédents tiennent en production.

L'ordonnanceur décide quel thread s'exécute sur quel cœur et pendant combien de temps. Un thread est **runnable** quand il est prêt à s'exécuter mais attend un cœur, et **running** quand il est sur un cœur. Plus le nombre de threads runnables dépasse le nombre de cœurs, plus la latence d'attente augmente et plus le système est imprévisible : c'est la source de **jitter** la plus banale, avant même de parler de code.

Les ordonnanceurs modernes (EEVDF, CFS) cherchent l'équité et le débit ; le temps réel (SCHED_FIFO, SCHED_RR) privilégie la priorité et la prédictibilité, au prix du risque de faim des autres tâches. L'**affinité** (`taskset`, `cpuset`) force un thread sur un ensemble de cœurs, et l'**isolation** (`isolcpus`, `nohz_full`, `rcu_nocbs`) retire des cœurs du travail de fond du noyau. Mais isoler ne suffit pas : les interruptions, les RCU callbacks, les migrations et les IRQ peuvent encore toucher ces cœurs si on ne les configure pas.

Les **interruptions** sont un autre ordonnanceur implicite. Une NIC qui interrompt le même cœur que le thread critique le préempte ; `irqbalance` ou l'affinité manuelle des IRQ permettent de les déplacer. Le polling (busy polling, `SO_BUSY_POLL`) échange du CPU contre de la latence de réveil. Il faut enfin distinguer **isolation** (ne pas être dérangé) et **ordonnancement** (être choisi au bon moment) : un thread temps réel sur un cœur non isolé subira quand même les interruptions. Le module fournit les outils pour observer, mesurer et réduire cette variabilité sans casser la stabilité du système.

## 6.1 Ce qui peut interrompre votre thread

Un thread en espace utilisateur croit souvent qu'il s'exécute en continu. En réalité, sur un cœur donné, il subit :

- des **interruptions matérielles** (IRQ) : réseau, stockage, timers, IPI (inter-processor interrupts), NMI ;
- des **softirqs** et tasklets : traitement différé du réseau, block, RCU, timers ;
- des **réveils d'autres threads** : le scheduler peut préempter votre thread pour exécuter une autre tâche, ou le migrer ;
- des **événements noyau** : `ksoftirqd`, `rcu_*`, `khugepaged`, `kcompactd`, `kworker`, migration, watchdog ;
- des **micro-événements** : SMI (System Management Interrupt), mises à jour microcode, gestion thermique, C-states, turbo ;
- des **défauts** : TLB shootdowns, page faults, allocations ;
- la **virtualisation** : steal time, co-tenants, hyperviseur.

Chacun de ces événements ajoute des cycles et de la variance. Le but d'un système HFT n'est pas seulement d'avoir une latence moyenne basse, mais de **borner la queue** (p99.9/p99.99) et de comprendre les pics.

Le coût d'une interruption ne se limite pas à la durée du gestionnaire. Quand une IRQ arrive sur un cœur qui exécute votre thread, le matériel sauve un contexte minimal, saute vers le vecteur, le noyau exécute le gestionnaire (souvent court, mais peut réveiller un softirq ou un thread), puis revient. Le thread critique perd non seulement les cycles du gestionnaire mais aussi la chaleur de ses microarchitectures : les lignes de cache et les entrées TLB de son état courant peuvent être évincées par le code du noyau, le prédicteur de branche a été entraîné sur un autre flux, et le pipeline a été vidé. Au retour, les premiers accès du thread peuvent rater L1/L2 et coûter plus que la durée apparente de l'IRQ. Un scénario typique : un thread de trading traite un paquet en 400 ns, une IRQ réseau arrive sur le même cœur et dure 2 µs, puis le thread reprend et paie 1 µs de cache froid ; le pic observé est de 3,4 µs alors que le gestionnaire ne représentait que 2 µs. C'est pour cette raison que l'on déplace les IRQ hors des cœurs critiques plutôt que de se contenter de les rendre courtes, et que l'on mesure la latence de bout en bout avec les compteurs système en parallèle. Un autre cas est la préemption par l'ordonnanceur : si un thread plus prioritaire devient exécutable, votre thread est désordonné, son contexte sauvegardé, et le retour peut être retardé par la charge des autres cœurs (réveil, migration). Même un context switch « rapide » coûte de l'ordre du microseconde dès qu'on inclut les effets de cache et de TLB, bien plus que les quelques centaines de cycles de la commutation de registres.

### Mécanisme pas à pas : d'un paquet réseau au réveil du thread

Pour rendre le coût concret, suivons un paquet qui arrive sur une NIC et doit réveiller un thread applicatif endormi (modèle « réveil par IRQ », par opposition au polling du Module 10) :

1. **DMA** : la NIC écrit le paquet dans un buffer de réception en mémoire, sans CPU ; un descripteur est mis à jour dans un anneau.
2. **MSI-X** : la NIC émet une interruption ciblée sur un vecteur MSI-X ; l'affinité de cette IRQ détermine le cœur qui la reçoit. Si ce cœur est votre cœur critique, la préemption est immédiate.
3. **Top-half (ISR)** : le noyau entre dans le gestionnaire du pilote, acquitte l'interruption, masque éventuellement le vecteur, et planifie un softirq `NET_RX`. Le top-half doit rester court ; il ne traite pas tout le paquet.
4. **Softirq `NET_RX`** : il s'exécute au retour d'IRQ sur le même cœur, ou plus tard sur `ksoftirqd/N` si la charge est trop forte. Il parcourt les descripteurs, construit les `sk_buff`, fait remonter le paquet dans la pile (TCP/IP, socket).
5. **Réveil de la tâche** : la pile appelle `wake_up_process` sur le thread qui attend la socket. L'ordonnanceur le rend runnable et choisit le cœur cible (celui de son affinité, ou un autre selon la charge et l'éveil). Si le thread cible est sur un autre cœur, une **IPI de reschedule** prévient ce cœur.
6. **Context switch et reprise** : le thread reprend à la sortie du noyau ; son état utilisateur, ses caches et son TLB ont été perturbés par le code noyau et par l'attente. Le premier accès de la boucle de trading peut manquer L1/L2 et le TLB.
7. **Coût cumulé** : la latence de bout en bout inclut la chaîne ISR → softirq → wake-up → IPI → ordonnanceur → context switch → cache froid. C'est rarement un seul chiffre ; sur un serveur chargé, cette chaîne peut facilement dépasser plusieurs microsecondes, et sa queue dépend des IRQ concurrentes et des kthreads.

Le **polling** court-circuite les étapes 2 à 5 : le thread lit directement les complétions dans l'anneau DMA fourni par le pilote, sans IRQ ni réveil. En échange, il consomme 100 % d'un cœur et exige que la NIC/pilote supporte le mode (AF_XDP, DPDK, `SO_BUSY_POLL` selon le cas). Le choix n'est pas idéologique : sur un flux critique à forte fréquence, le polling supprime une queue entière ; sur un flux rare, il gaspille un cœur. Mesurez la latence de bout en bout et le coût opérationnel des deux modèles.

**Erreur fréquente** : isoler un cœur avec `isolcpus` puis croire que rien ne l'interrompt. `isolcpus` ne déplace ni les IRQ, ni les timers, ni les kthreads, ni les callbacks RCU, et les IPI de TLB shootdown arrivent quand même. Autre erreur : mesurer le code utilisateur seul et attribuer au code une latence qui vient en réalité d'une IRQ réseau mal routée ou d'un kworker. **Lien HFT** : un cœur critique doit être épinglé, isolé, sans IRQ, sans kthread et sur un thread qui poll ou qui est réveillé par un chemin maîtrisé ; chaque élément retiré réduit la queue.

## 6.2 Ordonnancement Linux en bref

Linux utilise **CFS/EEVDF** pour les tâches normales (`SCHED_OTHER`), un ordonnanceur équitable qui vise la répartition du CPU. Il existe des classes temps réel POSIX (`SCHED_FIFO`, `SCHED_RR`) et `SCHED_DEADLINE` (budget de temps d'exécution par période). Points clés :

- **Priorités** : `nice` (-20..19) pour `SCHED_OTHER` ; priorités 1..99 pour `SCHED_FIFO`/`SCHED_RR`, 1..99 aussi pour `SCHED_DEADLINE` (avec `sched_runtime`/`sched_deadline`/`sched_period`).
- **Préemption** : un thread `SCHED_FIFO` de priorité plus haute préempte les tâches normales. Un `SCHED_FIFO` peut affamer le système s'il ne dort jamais ; un thread `SCHED_FIFO` qui appelle `sched_yield` ne cède qu'à une priorité égale ou supérieure.
- **Migration** : le scheduler peut déplacer un thread sur un autre cœur pour équilibrer la charge, sauf si son affinité le restreint.
- **Wake-up latency** : un thread qui dort est réveillé par une IRQ ou un timer ; le réveil peut être placé sur un autre CPU, avec un coût de migration et de cache. Un thread qui **poll** (busy-wait) élimine le coût de réveil mais consomme un cœur.
- **Tick** : le timer tick (`CONFIG_NO_HZ_IDLE`/`FULL`) génère des interruptions périodiques ; `nohz_full` les supprime sur les cœurs isolés dédiés à un seul thread.
- **RCU** : les callbacks RCU et `rcuog`/`rcuc` peuvent s'exécuter sur les cœurs ; `rcu_nocbs` et `rcu_nocb_poll` déportent les callbacks. `rcu_normal_after_boot` réduit les synchronisations coûteuses après le démarrage ; un noyau `CONFIG_PREEMPT_RT` (PREEMPT_RT) ou `PREEMPT_DYNAMIC` influence la préemption et le déterminisme.

Le détail de l'ordonnanceur explique les comportements observables. Sous CFS/EEVDF, chaque tâche a une part de CPU proportionnelle à son poids (`nice`), et l'ordonnanceur choisit la tâche dont l'échéance virtuelle est la plus proche ; un thread qui vient d'être réveillé peut préempter le thread courant si son échéance est plus avantageuse, même sur un cœur chargé. Un thread `SCHED_OTHER` épinglé sur un cœur partagé peut donc être interrompu à tout moment par un réveil de tâche, une IRQ ou un kthread : son temps d'exécution est correct en moyenne mais sa latence par événement n'est pas bornée. Les classes temps réel sont ordonnées strictement : un `SCHED_FIFO` de priorité 80 s'exécute avant un `SCHED_OTHER` et avant un `SCHED_FIFO` de priorité 50 ; il reste sur le CPU jusqu'à ce qu'il bloque, appelle `sched_yield` ou soit préempté par une priorité supérieure. Le noyau limite toutefois le temps réel par défaut via `sched_rt_runtime_us` et `sched_rt_period_us` (souvent 950 ms sur 1 s) pour éviter de geler la machine : si vous dépassez ce budget, le thread est throttlé pendant le reste de la période, ce qui produit une pause périodique exactement là où vous ne l'attendiez pas. Surveillez `/proc/sys/kernel/sched_rt_runtime_us` et les statistiques `sched_rt` dans `/proc/sched_debug` ou `perf sched`. Un thread `SCHED_FIFO` qui ne dort jamais et consomme 100 % d'un cœur peut donc être throttlé même s'il est seul sur ce cœur, sauf si le budget temps réel a été désactivé (`sched_rt_runtime_us=-1`) ; cette désactivation supprime la protection contre un thread temps réel qui boucle et doit être réservée à un système où un watchdog externe et un mécanisme de sortie sûr existent. Enfin, le coût d'un réveil dépend du cœur qui exécute le réveil et du cœur cible : le réveilleur envoie une IPI de réveil, le thread cible est placé dans la runqueue, et le temps entre l'événement et la reprise du thread inclut la latence de l'IPI, la décision de l'ordonnanceur et le changement de contexte. C'est cette chaîne que le polling supprime.

**Modèles HFT typiques** :

1. **Busy-poll thread épinglé** en `SCHED_FIFO` (souvent priorité ~50-80) sur un cœur isolé, qui poll la NIC ou une file sans dormir. Il ne reçoit pas le tick avec `nohz_full` ; aucune autre tâche ne doit tourner sur ce cœur. C'est le plus déterministe mais coûte un cœur par thread et brûle de l'énergie.
2. **Réveil par IRQ** : le thread dort et est réveillé par l'arrivée d'un paquet. Latence de réveil plus élevée et variable ; acceptable pour certains usages, pas pour le tick-to-trade le plus critique.
3. **Thread temps réel + `SCHED_DEADLINE`** : utile pour des tâches périodiques avec budget ; à réserver aux cas où une analyse de WCET existe. Attention : `SCHED_DEADLINE` n'est pas un « temps réel dur » au sens d'un microcontrôleur ; le noyau Linux standard n'offre pas de garanties de latence d'interruption absolues.
4. **Hybride** : I/O et logique non critique sur des cœurs partagés, chemin critique sur cœurs isolés ; transmission de données par anneaux sans verrou.

**Règles pratiques** :

- Un cœur isolé = un thread critique. Ne pas y mettre deux threads qui se disputent le CPU.
- Éviter les appels bloquants, les verrous, les allocations, les `print` et les exceptions sur le cœur critique.
- Pour un thread `SCHED_FIFO` qui poll, prévoir un mécanisme de sortie sûr (watchdog externe, signal de terminaison) : un blocage dans une boucle temps réel peut geler un cœur.
- `SCHED_FIFO` sans `mlock` : un défaut de page ou un swap peut bloquer le thread temps réel.

## 6.3 Isolation : `isolcpus`, `nohz_full`, `rcu_nocbs`

L'isolation se configure typiquement via les paramètres de ligne de commande du noyau (GRUB) et, à chaud, via affinité/cgroups.

- **`isolcpus=2-7`** : retire les CPU listés de l'ordonnanceur général ; les tâches normales ne sont pas placées dessus automatiquement. Vous devez explicitement épingler les threads critiques avec `taskset`/`sched_setaffinity`. Les IRQ ne sont pas automatiquement déplacées ! `isolcpus` seul n'isole ni les IRQ, ni les timers, ni certains kthreads.
- **`nohz_full=2-7`** : sur ces CPU, le tick est arrêté quand un seul thread exécutable tourne (adaptatif), réduisant les interruptions de timer. Nécessite souvent `rcu_nocbs` et une configuration cohérente ; sur certains noyaux, le tick reste actif à cause de tâches périodiques ou de charges mixtes.
- **`rcu_nocbs=2-7`** : déplace les callbacks RCU hors des cœurs listés vers des `rcuop`/`rcuoc` kthreads. Pour un cœur `nohz_full`, les callbacks doivent être déportés pour éviter des réveils.
- **`nohz_full` et `isolcpus` peuvent être synchronisés** : depuis Linux 5.x, `nohz_full` implique une forme d'isolation pour les CPU listés (le noyau exclut les CPU `nohz_full` de l'ordonnanceur général), mais vérifiez la documentation de votre noyau et votre configuration. `isolcpus=domain,managed_irq,...` permet des réglages plus fins (garder les IRQ gérées hors des CPU isolés) ; les noms exacts varient selon la version du noyau.
- **`irqaffinity=0-1`** : oriente les IRQ par défaut et les kthreads non affinités vers les cœurs non isolés.
- **`default_boot_cpu`/`skew_tick`** : rarement nécessaires, à documenter si utilisés.
- **`intel_idle.max_cstate`/`processor.max_cstate`** et C-states : désactiver les C-states profonds (C6) sur les cœurs critiques évite le temps de réveil après un blocage ; en busy-poll, le cœur reste actif (C0/C1). Attention à la consommation et à la chaleur.
- **`intel_pstate=disable`** ou governor `performance` : fréquence stable, pas de rampe. Voir Module 7.

Le fonctionnement de `nohz_full` vaut la peine d'être précisé, car beaucoup de configurations l'activent sans obtenir le silence attendu. Sur un cœur `nohz_full`, le noyau arrête le tick périodique lorsqu'il n'y a qu'une seule tâche exécutable et qu'elle est en espace utilisateur ; si une deuxième tâche devient exécutable, le tick est réactivé pour gérer l'ordonnancement. Tout kthread qui s'exécute sur ce cœur, toute IRQ qui y est routée et tout callback RCU qui y est traité réveillent le noyau et rouvrent la porte à des interruptions périodiques. C'est pourquoi ces paramètres forment un ensemble : `nohz_full` sans `rcu_nocbs` laisse des callbacks RCU réveiller le cœur, et `nohz_full` avec une IRQ mal routée laisse le tick se réactiver en continu. Vérifiez l'état effectif dans `/sys/devices/system/cpu/nohz_full`, les en-têtes de `/proc/interrupts` par CPU, les compteurs `timer` par CPU dans `/proc/interrupts`, et les tâches présentes sur le cœur avec `ps -eo pid,psr,cls,comm`. Sous Linux, `isolcpus` et `nohz_full` peuvent se recouvrir mais ne sont pas synonymes : `isolcpus` influence le placement des tâches, `nohz_full` le comportement du tick, et `rcu_nocbs` le traitement des callbacks. Les noms et combinaisons exacts évoluent selon les versions du noyau ; lisez la documentation de la version déployée et validez par la mesure plutôt que par la présence d'une option dans `/proc/cmdline`.

Exemple de configuration (à adapter, ne pas copier aveuglément en production) :

```text
GRUB_CMDLINE_LINUX="... isolcpus=2-7 nohz_full=2-7 rcu_nocbs=2-7 irqaffinity=0-1 \
  processor.max_cstate=1 intel_idle.max_cstate=1 intel_pstate=disable"
```

Vérifiez ensuite :

```bash
cat /proc/cmdline
cat /sys/devices/system/cpu/isolated
cat /sys/devices/system/cpu/nohz_full
ps -eo pid,psr,cls,rtprio,comm | grep -E 'rcu|migration|watchdog'
```

**Lecture pas à pas de la configuration d'isolation.**

- La ligne `GRUB_CMDLINE_LINUX="..."` s'édite dans `/etc/default/grub` (ou l'équivalent de votre distribution), puis on régénère la configuration du chargeur (`update-grub` ou `grub2-mkconfig`) et on redémarre. Ne recopiez pas les valeurs : adaptez la plage aux numéros de vos cœurs critiques, en laissant au moins un ou deux cœurs non isolés pour le noyau, les IRQ et vos outils d'administration.
- `isolcpus=2-7` : indique au noyau de ne pas placer automatiquement les tâches normales sur les CPU 2 à 7. Les threads critiques doivent malgré tout être **épinglés explicitement** (`taskset`, `sched_setaffinity`, `cpuset`), sinon ils peuvent rester sur les CPU 0-1 ; `isolcpus` ne force pas un thread à aller sur un cœur isolé.
- `nohz_full=2-7` : demande d'arrêter le tick périodique sur ces CPU lorsqu'une seule tâche utilisateur exécutable y tourne. Si un kthread, une IRQ ou une seconde tâche apparaît, le tick peut se réactiver : vérifiez que rien ne tourne sur ces cœurs.
- `rcu_nocbs=2-7` : déporte les callbacks RCU de ces CPU vers des threads `rcuop/N` ou `rcuog/N` qui tournent ailleurs. Sans cela, un callback RCU peut réveiller un cœur isolé et interrompre votre boucle.
- `irqaffinity=0-1` : oriente les IRQ et les threads noyau non affinités par défaut vers les CPU 0-1. Les IRQ déjà configurées par udev/irqbalance peuvent néanmoins rester sur d'autres cœurs : vérifiez `/proc/irq/*/smp_affinity_list` et `/proc/interrupts`.
- `processor.max_cstate=1 intel_idle.max_cstate=1` : limite les C-states profonds (voir Module 7) pour éviter un temps de réveil long après une période d'inactivité ; en busy-poll, le cœur reste surtout en C0/C1. `intel_pstate=disable` et les autres réglages de fréquence sont traités au Module 7.
- `cat /proc/cmdline` confirme que les paramètres sont bien arrivés au noyau (une faute de frappe ou une ligne non régénérée ne produit aucun message). `cat /sys/devices/system/cpu/isolated` et `nohz_full` montrent les plages effectivement reconnues. `ps -eo pid,psr,cls,rtprio,comm | grep -E 'rcu|migration|watchdog'` liste les kthreads concernés, leur CPU (`psr`) et leur classe ; `ps -eo pid,psr,comm` sans filtre montre **tous** les threads et permet de vérifier qu'aucun `kworker` ou `ksoftirqd` ne s'exécute sur le cœur critique. Un `psr` égal à votre cœur isolé après le démarrage est un signal d'alerte à investiguer.

**`TUNED` et `tuned-adm`** : Ubuntu/RHEL disposent de profils (`latency-performance`, `realtime`, `network-latency`) qui ajustent governor, THP, `vm.swappiness`, `sched_*`, IRQ, C-states. Ils offrent une base, mais un profil générique ne remplace pas une configuration testée pour votre NIC/CPU/BIOS. Inspectez ce que fait le profil (`tuned-adm profile_info`, fichiers `/usr/lib/tuned/...`) et mesurez.

**Cgroups** : `cpuset.cpus`/`cpuset.mems` réservent des cœurs/nœuds à un service ; `cpu.max` limite la bande passante CPU. Pour du temps réel, `cpuset` et affinité sont plus importants que `cpu.weight` (CFS). Un `SCHED_FIFO` dans un cgroup avec `cpu.max` peut être throttlé, ce qui est indésirable : ne limitez pas le cgroup critique en CPU.

**Watchdogs et NMI** : `nmi_watchdog=0` (ou désactivation via sysctl si supportée) supprime les NMI périodiques de surveillance, au prix de la perte de détection de certains blocages ; `hung_task` et `watchdog` peuvent être réglés, mais ne désactivez pas toute surveillance sur un système de production sans plan de reprise.

## 6.4 Interruptions réseau et routage IRQ

Pour qu'une NIC réveille ou alimente un thread sur le cœur isolé, plusieurs options :

- **Polling pur** (`io_uring` avec `IORING_SETUP_SQPOLL`, `SO_BUSY_POLL`, `AF_XDP` en mode zéro-copie et polling) : le thread lit les complétions sans IRQ. `SO_BUSY_POLL` demande à la pile réseau de poller la NIC pendant un temps donné après un paquet ; il faut régler `sysctl net.core.busy_poll` et `busy_read`, et que le pilote supporte `ndo_busy_poll`. Coût CPU, gain de latence.
- **IRQ dédiée + thread RT** : l'IRQ de la NIC arrive sur un cœur (souvent différent), le noyau traite et réveille le thread. Latence de réveil plus élevée, mais le cœur critique n'est pas dérangé par l'IRQ si l'affinité est bien choisie.
- **RPS/RFS/XPS** : répartition des flux/réceptions réseau sur les CPU. Pour un flux critique unique, on peut forcer la réception sur un CPU via `ethtool -N`/`-X` ou les affinités IRQ, mais attention à la synchronisation avec le thread. `irqbalance` peut défaire vos réglages : désactivez-le ou configurez une politique stable.
- **`SO_INCOMING_CPU`/`SO_REUSEPORT`** : pour les serveurs réseau multi-flux, orienter les connexions vers le cœur qui traite le flux (BPF, `SO_ATTACH_REUSEPORT_CBPF`, etc.). Pour un flux unique, le gain vient surtout du polling et de l'affinité.

Vérifiez :

```bash
cat /proc/interrupts | head -30
for i in /sys/bus/pci/devices/*/msi_irq; do ...
ls /proc/irq/*/smp_affinity_list
cat /proc/softirqs
watch -n1 'cat /proc/interrupts | grep -E "eth|nvme|virtio"'
```

Outils : `ethtool -l/-c/-k <if>`, `ethtool -x <if>` (XPS/RSS), `ethtool -N <if>` (filters), `cat /sys/class/net/<if>/queues/*/rps_cpus`. Le nom exact des interruptions dépend du pilote (MSI-X, `mlx5_comp*`, `eth*-TxRx-*`).

Le chemin d'une réception réseau illustre pourquoi le réglage des IRQ est un compromis. Le paquet arrive dans le FIFO de la NIC, le moteur DMA l'écrit dans un buffer de réception, puis la NIC lève une interruption MSI-X sur le vecteur configuré ; le numéro de vecteur détermine le cœur qui exécute le gestionnaire. Le pilote entre dans son gestionnaire, masque éventuellement l'interruption, planifie un softirq `NET_RX` et retourne ; le softirq est exécuté plus tard, sur le même cœur ou sur un `ksoftirqd`, il parcourt les descripteurs, construit une `sk_buff`, la remonte dans la pile et réveille le socket ou le thread applicatif. Chaque étape ajoute de la latence et peut être déportée ou coalescée. Les paramètres de coalescence (`ethtool -c`) regroupent plusieurs paquets par interruption pour économiser du CPU : c'est excellent pour le débit, néfaste pour la latence du premier paquet d'une rafale. Avec `SO_BUSY_POLL`, le thread qui attend des données fait lui-même du polling dans le pilote pendant un budget de temps, ce qui court-circuite une partie de la chaîne mais consomme du CPU et nécessite le support `ndo_busy_poll` du pilote. Avec `io_uring` en mode `SQPOLL`, un thread noyau poll les soumissions et les complétions ; le coût est déplacé vers ce thread et la configuration devient plus complexe. Avec le kernel bypass (AF_XDP zéro-copie, DPDK, Onload), le paquet est traité directement dans l'espace utilisateur à partir d'anneaux DMA, sans passage par la pile noyau ni réveil de socket ; en échange, l'application doit gérer la configuration de la NIC, les files, les descripteurs et la mémoire, et le support dépend du matériel et des pilotes. Le choix entre IRQ classique, busy polling et bypass se fait par la mesure de la latence de bout en bout et du coût opérationnel, pas par principe.

**IRQ et TLB shootdowns** : les IPI de shootdown arrivent sur les cœurs qui ont le mm actif, même isolés. Minimisez les changements de mapping, les `munmap`, les fork, les `mprotect`. Pour un processus mono-thread sur un cœur isolé, évitez de partager son mm avec des threads qui modifient les mappings.

**`irqbalance` et pinning** : si vous isolez des cœurs, retirez-les de `IRQBALANCE_BANNED_CPUS` ou désactivez `irqbalance` et appliquez votre propre mapping. Vérifiez la cohérence après redémarrage (systemd units, scripts d'init) et après toute mise à jour du noyau.

## 6.5 Mesurer les perturbations

`cyclictest` est l'outil de référence pour la latence d'un thread temps réel :

```bash
sudo cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 30
  # -p priorité SCHED_FIFO, -a cpu, -i intervalle µs, -m mlock, -n clock_nanosleep, -D durée
```

**Lecture pas à pas de `cyclictest`.** `-t 1` crée un thread de mesure ; `-p 80` le met en `SCHED_FIFO` priorité 80 (le thread doit avoir la permission de l'utiliser, d'où `sudo` ou `CAP_SYS_NICE`) ; `-a 4` l'épingle sur le CPU 4 ; `-i 1000` demande un réveil toutes les 1 000 µs (1 ms) ; `-m` verrouille la mémoire du thread pour éviter les défauts de page pendant la mesure ; `-n` utilise `clock_nanosleep` (minuteur relatif) plutôt que `nanosleep` ; `-D 30` limite la durée à 30 secondes. Chaque itération note l'heure de réveil attendue et l'heure réelle ; l'écart positif est la latence de réveil. Ajoutez `-h 400` (histogramme jusqu'à 400 µs selon la version) pour voir la distribution et pas seulement le maximum, et `-q` pour une sortie synthétique. Comparez toujours **les mêmes options** et le même cœur : changer `-i`, `-p` ou `-n` change la mesure. Sur une VM, `-p` peut être refusé ou inefficace et l'hyperviseur ajoute du steal time ; les chiffres ne sont pas ceux d'un serveur dédié.

Il mesure l'écart entre le réveil attendu et le réveil réel. Sur un système mal isolé, les pics peuvent atteindre des centaines de µs ; sur un cœur bien isolé et sans IRQ, ils descendent à quelques µs, voire moins selon matériel.

Une ligne de sortie typique de `cyclictest` ressemble à `T: 0 (12345) P:80 I:1000 C:30000 Min: 2 Act: 3 Avg: 3 Max: 87`. `Min` est le meilleur écart, `Avg` la moyenne, `Max` le pire cas sur 30 000 cycles d'un intervalle de 1 ms. Le maximum est la métrique la plus parlante pour un système temps réel, mais un maximum isolé peut venir d'un événement ponctuel ; regardez aussi la distribution en activant l'histogramme (`-h` ou `-H` selon la version) et le nombre de cycles au-delà d'un seuil. Un `Max` de quelques dizaines de µs sur une machine bien réglée vient souvent d'un timer, d'une IRQ ou d'une migration ; un `Max` de plusieurs millisecondes indique un événement plus grave : SMI, compaction, réveil de kthread, hyperviseur ou throttling. Attention : `cyclictest` mesure la latence de réveil d'un thread qui dort, pas la latence d'un thread qui poll, et il utilise sa propre horloge et son propre motif ; comparez toujours les mêmes options (`-m`, `-n`, nombre de threads, priorité) et le même cœur. Pour un thread qui poll, la latence pertinente est plutôt mesurée par des horodatages dans la boucle de travail et par des compteurs système, car le réveil n'existe pas. Enfin, un `Max` stable sur plusieurs heures est plus informatif qu'un pic unique sur 30 secondes : un système peut sembler bon à froid et dégrader après 20 minutes de charge si la température ou la limite de puissance réduit la fréquence.

`ftrace`/`trace-cmd` permettent de voir précisément ce qui se passe :

```bash
sudo trace-cmd record -e sched_switch -e sched_wakeup -e irq_handler_entry -e irq_handler_exit \
  -e softirq_entry -e timer_start -e timer_expire_entry -e hrtimer_expire_entry -- sleep 10
sudo trace-cmd report | head -100
```

**Lecture pas à pas de `trace-cmd`.** `trace-cmd record` attache des tracepoints ftrace pendant la durée de la commande qui suit (`-- sleep 10` ici, ou `cyclictest` dans le TP). `-e sched_switch` enregistre chaque changement de thread sur chaque cœur ; `-e sched_wakeup` l'instant où une tâche est rendue runnable ; `-e irq_handler_entry`/`irq_handler_exit` encadrent les gestionnaires d'interruption ; `-e softirq_entry`/`softirq_exit` les softirqs ; `-e timer_*`/`hrtimer_*` les minuteurs. Le fichier produit est lisible par `trace-cmd report`, qui affiche une chronologie par CPU (`CPU:...`) avec les timestamps. Pour trouver la cause d'un pic, cherchez dans `report` les lignes `irq_handler_entry`/`softirq_entry` ou `sched_switch` qui encadrent votre événement : un `irq` de NIC ou un `kworker` sur le bon CPU est une preuve directe. Attention au volume : tracer dix événements sur 10 secondes produit beaucoup de données et peut lui-même ajouter du surcoût ; ciblez les événements et la durée, et ne tracez pas la production en continu. Vérifiez que les tracepoints existent (`/sys/kernel/debug/tracing/events/`) et que `trace-cmd` a les droits (`sudo`, accès à `tracefs`). `perf sched timehist` donne une vue agrégée sans écrire un énorme fichier ; `bpftrace` permet un filtre ciblé côté noyau.

Alternatives : `perf sched latency` (statistiques de latence d'ordonnancement), `perf sched timehist`, `perf trace`, `bpftrace` (tracing eBPF) pour des événements ciblés. Les tracepoints disponibles varient selon le noyau (`/sys/kernel/debug/tracing/events/`).

Indicateurs système :

- `/proc/interrupts`, `/proc/softirqs` : déportés ou non sur le cœur isolé.
- `/proc/stat` : `steal` (virtualisation), `guest`, `iowait`.
- `/sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq`, `scaling_governor`.
- `/sys/devices/system/cpu/cpu*/thermal_throttle/*` : throttling thermique.
- `/proc/pressure/cpu`, `/proc/pressure/memory` (PSI) : pression globale.
- `dmesg | grep -i -E 'mce|thermal|throttl|nmi'` : événements matériels.

## 6.6 TP 5 — Isoler un cœur et mesurer le bruit

**Objectif** : configurer un cœur isolé (dans une VM ou sur une machine de test), épingler un thread temps réel et mesurer la latence résiduelle avec `cyclictest`, puis identifier les sources de bruit.

**Attention** : sur une VM ou un serveur partagé, l'isolation est limitée par l'hyperviseur ; les résultats ne sont pas ceux d'une machine dédiée. Sur une machine physique, les modifications GRUB nécessitent un redémarrage — faites-le sur un système de test, pas sur votre poste de travail principal sans sauvegarde de la configuration.

**But des étapes.** L'étape 1 établit la **baseline sans isolation** : relevez la distribution complète (pas seulement max) et les sources actives (IRQ, kthreads, governor, C-states). Sans cette référence, impossible de savoir ce que l'isolation a changé. L'étape 2 configure l'isolation et vérifie que les paramètres sont réellement actifs après redémarrage ; une option mal orthographiée ou non régénérée donne l'illusion d'une isolation inexistante. L'étape 3 répète exactement la même mesure sur le cœur isolé et compare à la baseline. L'étape 4 corrèle les pics restants avec `trace-cmd` pour identifier l'événement (IRQ, timer, kthread, migration) plutôt que de deviner. L'étape 5 compare thread réveillé et busy-poll : mesurez la latence **et** la consommation CPU, car le polling n'est pas gratuit.

**Étape 1 — État initial.** Sans isolation, lancez :

```bash
sudo cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 30
```

Notez min/avg/max et le nombre de pics > 100 µs. Relevez `cat /proc/cmdline`, le governor, C-states, `irqbalance`.

**Étape 2 — Isolation.** Ajoutez à la ligne de commande du noyau (exemple avec cœurs 2-7 isolés, à adapter) :

```text
isolcpus=2-7 nohz_full=2-7 rcu_nocbs=2-7 irqaffinity=0-1 processor.max_cstate=1 intel_idle.max_cstate=1
```

Redémarrez, vérifiez :

```bash
cat /proc/cmdline
cat /sys/devices/system/cpu/isolated
cat /sys/devices/system/cpu/nohz_full
cat /proc/interrupts
```

**Étape 3 — Mesure.** Relancez `cyclictest` sur un cœur isolé (par exemple CPU 4) avec `SCHED_FIFO`, mlock et un thread. Relevez les distributions. Regardez si des IRQ ou des kthreads apparaissent encore sur le cœur : `ps -eo pid,psr,cls,rtprio,comm | awk '$2==4'`, `cat /proc/interrupts` filtré sur CPU 4.

**Étape 4 — Identifier un pic.** Si un pic important apparaît, utilisez `trace-cmd` ou `perf sched` pour voir l'événement :

```bash
sudo trace-cmd record -e sched_switch -e sched_wakeup -e irq_handler_entry \
  -e irq_handler_exit -e softirq_entry -e softirq_exit -- cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 10
sudo trace-cmd report | grep -B5 -A5 'IRQ'
```

**Étape 5 — Comparaison.** Comparez trois scénarios : (a) sans isolation, (b) isolation sans polling (thread réveillé), (c) busy-poll sur cœur isolé (boucle qui lit un compteur/TSC). Expliquez les différences de min/avg/max et de consommation CPU.

**Critères de réussite** : vous avez réduit la latence maximale et le nombre de pics, identifié au moins une source de bruit (IRQ, kthread, timer, migration, hyperviseur), et savez expliquer pourquoi un busy-poll améliore la régularité au prix du CPU.

### Programme complet prêt à copier

Ce programme épingle un thread sur un cœur, exécute une charge CPU pure et détecte les trous de planification (temps entre deux observations supérieur à 100 µs). Il ne remplace pas `cyclictest`, mais il montre le bruit résiduel avec un binaire que vous maîtrisez.

```c
#define _GNU_SOURCE
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static uint64_t now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

int main(int argc, char **argv) {
    int cpu = argc > 1 ? atoi(argv[1]) : 2;
    double seconds = argc > 2 ? atof(argv[2]) : 10.0;
    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(cpu, &set);
    if (sched_setaffinity(0, sizeof(set), &set) != 0) {
        perror("sched_setaffinity");
        return 1;
    }
    uint64_t end = now_ns() + (uint64_t)(seconds * 1e9);
    uint64_t prev = now_ns(), max_gap = 0, spikes = 0, loops = 0;
    volatile uint64_t x = 1;
    while (now_ns() < end) {
        for (int i = 0; i < 10000; i++)
            x = x * 6364136223846793005ULL + 1;
        uint64_t t = now_ns();
        uint64_t gap = t - prev;
        if (gap > max_gap) max_gap = gap;
        if (gap > 100000ULL) spikes++;
        prev = t;
        loops++;
    }
    printf("cpu=%d boucles=%llu max_gap=%.1f us gaps>100us=%llu\n",
           cpu, (unsigned long long)loops, (double)max_gap / 1000.0,
           (unsigned long long)spikes);
    return 0;
}
```

Compilez et lancez :

```bash
gcc -O2 -Wall -Wextra -o /tmp/irq_bench /tmp/irq_bench.c
taskset -c 2 /tmp/irq_bench 2 10
sudo chrt -f 80 taskset -c 2 /tmp/irq_bench 2 10
perf stat -e context-switches,cpu-migrations,page-faults,cycles,instructions \
  taskset -c 2 /tmp/irq_bench 2 10
ps -eo pid,psr,cls,rtprio,comm | awk '$2==2'
grep -E '^[[:space:]]*[0-9]+:' /proc/interrupts | head
```

Comparez les trois scénarios du TP : sans isolation, avec cœur isolé, puis en temps réel (`chrt -f`). Un pic est visible si `max_gap` dépasse nettement la médiane ou si `gaps>100us` est non nul. Corrélez ensuite les horodatages avec `trace-cmd` ou `perf sched` pour trouver la source.

### Lecture pas à pas du programme et des scénarios

**Le programme `irq_bench.c`.**

- `sched_setaffinity(0, sizeof(set), &set)` : épingle le thread appelant (PID 0 = soi) sur le CPU passé en argument. Sans cela, le résultat mélange plusieurs cœurs et les migrations ressemblent à des pics. Le CPU 2 doit exister et être autorisé par votre cgroup cpuset.
- `now_ns()` avec `CLOCK_MONOTONIC` : mesure des intervalles en nanosecondes. La boucle appelle `now_ns()` toutes les 10 000 itérations ; elle mesure donc le temps écoulé par paquet de travail, pas la latence d'un événement externe. Un pic de `gap` signifie que le thread n'a pas été planifié ou que le travail a été ralenti par une interruption ou un changement de fréquence.
- La boucle interne `x = x * ... + 1` sur une variable `volatile` : crée une charge CPU dépendante que le compilateur ne peut pas supprimer. La chaîne de dépendance garantit que le temps par itération n'est pas réduit à presque rien par le parallélisme ; c'est un témoin de fréquence et de disponibilité du cœur.
- `max_gap` et `spikes` : `max_gap` est le pire intervalle observé ; `spikes` compte les intervalles > 100 µs. Un `max_gap` isolé peut venir d'un événement ponctuel (démarrage, migration initiale, IRQ rare) ; un grand nombre de `spikes` indique un bruit systématique. Publiez les deux et comparez plusieurs runs.
- `printf("cpu=%d boucles=... max_gap=... us gaps>100us=...")` : `boucles` compte les paquets de 10 000 itérations ; un débit qui s'effondre peut signaler un throttling ou une contention. Le programme ne remplace pas `cyclictest` pour la latence de réveil (il ne dort pas), mais il révèle les trous de planification sur un thread actif.

**Lire les commandes.**

- `taskset -c 2 /tmp/irq_bench 2 10` : exécute le binaire sur le CPU 2 pendant 10 secondes, **sans** priorité temps réel. C'est le scénario de référence : il peut être préempté par des tâches `SCHED_OTHER` et par les IRQ.
- `sudo chrt -f 80 taskset -c 2 /tmp/irq_bench 2 10` : lance le processus en `SCHED_FIFO` priorité 80. Le CPU 2 n'est plus partagé avec les tâches normales, mais les IRQ, timers, kthreads et IPI continuent de l'interrompre : c'est ce qui distingue l'ordonnancement de l'isolation. Un thread `SCHED_FIFO` qui boucle 100 % peut être throttlé par `sched_rt_runtime_us` (Module 6.2) : vérifiez les paramètres si le débit chute périodiquement.
- `perf stat -e context-switches,cpu-migrations,page-faults,cycles,instructions ...` : sur un thread épinglé et sans allocation, `cpu-migrations` doit être nul, `context-switches` quasi nul en `SCHED_FIFO` (hors interruptions), `page-faults` nul après le démarrage. Des page-faults pendant la boucle signalent que le binaire ou la pile touche des pages neuves ; des context-switches en mode `chrt` signalent une préemption ou un événement noyau.
- `ps -eo pid,psr,cls,rtprio,comm | awk '$2==2'` : liste tous les processus et threads dont le CPU courant (`psr`) est 2. Un `kworker`, `ksoftirqd` ou `rcu*` dans cette liste pendant la mesure est un candidat direct pour expliquer un pic ; notez que `psr` est un instantané, pas une trace.
- `grep -E '^[[:space:]]*[0-9]+:' /proc/interrupts | head` : affiche les compteurs d'IRQ par CPU ; les en-têtes de colonnes donnent les numéros de CPU. Comparez les compteurs avant/après sur votre cœur pour voir si des IRQ y sont arrivées. Une IRQ dont le compteur augmente sur le cœur isolé pendant la mesure doit être déplacée (`/proc/irq/<n>/smp_affinity_list`) ou le pilote configuré autrement.
- `trace-cmd record ... -- cyclictest ...` puis `trace-cmd report | grep -B5 -A5 'IRQ'` : cherche les événements d'IRQ autour des pics. `-B5 -A5` affiche cinq lignes de contexte avant et après ; corrélez les timestamps avec les pics de `cyclictest`. Si le pic n'a pas d'événement visible (SMI, hyperviseur, throttling), cherchez dans `dmesg`, la température et `turbostat` (Module 7).

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `cyclictest` ne démarre pas | Pas de droits temps réel (`RLIMIT_RTPRIO`), pas de `CAP_SYS_NICE` | Lancer en root sur machine de test ou donner la capability |
| Pics réguliers ~1 ms | Tick timer actif, `nohz_full` mal configuré | Vérifier `nohz_full`, `rcu_nocbs`, tâches sur le cœur |
| Pics liés aux IRQ | Affinité IRQ sur le cœur isolé | Router les IRQ vers CPU non isolés, désactiver `irqbalance` ou le configurer |
| Pas de gain après isolation | VM, CPU sisters SMT, kthreads, migrations | Désactiver SMT pour le cœur critique ou isoler les deux threads frères |
| `isolcpus` ignoré | Paramètre mal placé, noyau récent avec mode différent | Vérifier `/proc/cmdline`, version noyau, documentation |
| Latence variable malgré tout | Fréquence (turbo/rampe), thermique, hyperviseur, NUMA | Governor performance, C-states, monitoring thermique, voir Module 7 |

## 6.7 Vérifiez votre compréhension

1. Pourquoi `isolcpus` ne suffit-il pas à garantir un cœur silencieux ?
2. Quelle est la différence entre un thread temps réel réveillé et un thread qui poll ?
3. À quoi servent `nohz_full` et `rcu_nocbs`, et pourquoi vont-ils souvent ensemble ?
4. Pourquoi un TLB shootdown peut-il perturber un cœur isolé ?
5. Comment `SO_BUSY_POLL`/`io_uring` SQPOLL changent-ils le chemin d'interruption, et quels sont leurs coûts ?
6. Comment vérifier qu'aucune IRQ n'arrive sur votre cœur critique ?

**Éléments de réponse**

1. Parce que `isolcpus` ne retire que le placement automatique des tâches :
    - Les IRQ, timers, kthreads, RCU et IPI peuvent encore s'exécuter sur ces cœurs, et il faut une configuration complémentaire (affinité IRQ, `nohz_full`, `rcu_nocbs`, etc.).

2. Un thread réveillé dort jusqu'à une IRQ/timer, ce qui ajoute la latence de réveil, du scheduler et des caches froids :
    - Un thread qui poll reste actif, supprime ce coût mais consomme 100 % d'un cœur et nécessite une sortie sûre.

3. `nohz_full` arrête le tick sur les cœurs isolés pour éliminer les interruptions de timer :
    - `rcu_nocbs` déporte les callbacks RCU sur des kthreads dédiés pour que ces cœurs ne soient pas réveillés par RCU.

4. Parce qu'une invalidation de TLB est envoyée par IPI aux cœurs qui ont le mm actif, même isolés :
    - Elle survient lors de modifications de mappings (`munmap`, `mprotect`, `fork`, etc.).

5. Ils permettent à l'application de poller la NIC ou les files sans dépendre des IRQ, réduisant la latence de réveil et les interruptions :
    - Coûts : CPU brûlé, configuration matérielle/pilote, complexité, et un cœur par flux critique.

6. En regardant `/proc/interrupts` par CPU, `/proc/softirqs`, l'affinité des IRQ (`/proc/irq/*/smp_affinity_list`), et les threads présents sur le cœur (`ps -eo psr,cls,comm`), complété par du tracing.


> **À retenir**
> - **Un cœur, un thread critique** : `isolcpus`, affinité stricte, IRQ ailleurs, kthreads déportés.
> - **Busy-poll** pour la latence minimale ; **réveil** pour l'efficacité ; le choix se mesure.
> - **`nohz_full` + `rcu_nocbs` + `irqaffinity`** forment un ensemble cohérent ; ne croyez pas qu'un seul paramètre suffise.
> - **Mesurez le bruit résiduel** avec `cyclictest` et `ftrace` : l'isolation n'est jamais parfaite, surtout en VM.

# Module 7 — Fréquence, énergie, BIOS et politiques CPU

> **Objectifs**
>
> - Comprendre P-states, C-states, turbo, avenants de fréquence et leur impact sur la latence et l'incertitude.
> - Choisir un governor et des réglages de fréquence adaptés à un serveur HFT, avec les bons outils.
> - Lire et régler les politiques BIOS/UEFI : C-states, turbo, SMT, VT-d/IOMMU, SR-IOV, NPS/SNC, profil énergétique.
> - Comprendre les mitigations CPU (Spectre/Meltdown, etc.) et leur coût sur les changements de contexte, appels système et transitions.
> - Mesurer le throttling thermique, la fréquence effective et la stabilité avec `turbostat`, `cpupower`, `perf`.
> - Intégrer ces réglages dans une politique reproductible et sécurisée.

**Durée** : 3 h · **Prérequis** : Modules 2 et 6.

## 7.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module réutilise la relation entre cycles, fréquence et temps (chapitre **Préliminaires**, P.1), les notions de SMT, de topologie et de mitigations (Module 2), et l'ordonnancement (Module 6). Voici les termes de fréquence et d'énergie employés ensuite.

| Terme | Définition simple |
|---|---|
| **P-state** | couple fréquence/tension d'un cœur ; P0 est le plus rapide, les P-states plus élevés sont plus lents et économes. |
| **DVFS** (*Dynamic Voltage and Frequency Scaling*) | ajustement dynamique de la tension et de la fréquence ; une fréquence plus haute exige une tension plus haute. |
| **PLL** (*Phase-Locked Loop*) | circuit qui verrouille l'horloge sur la fréquence demandée ; sa stabilisation prend un temps non nul après un changement. |
| **Turbo / Precision Boost** | fréquence au-delà de la fréquence de base, autorisée selon le nombre de cœurs actifs, la puissance et la température. |
| **C-state** | état de veille d'un cœur ou du paquet : C0 actif, C1 halt léger, C2/C3/C6 plus profonds (réveil plus lent). |
| **Latence de sortie de C-state** | temps nécessaire pour revenir à C0 et traiter une interruption ; dépend de la profondeur et du CPU. |
| **Busy-poll** | le thread reste actif au lieu de dormir : le cœur reste en C0/C1, le réveil est immédiat mais le CPU est consommé à 100 %. |
| **Uncore** | partie du CPU hors cœurs : anneau/interconnexion, LLC, contrôleur mémoire ; sa fréquence se règle parfois séparément. |
| **Governor `cpufreq`** | politique logicielle qui choisit le P-state (`performance`, `powersave`, `schedutil`, `ondemand`…). |
| **`intel_pstate` / `amd-pstate`** | pilotes de fréquence ; en mode actif, le matériel (HWP) choisit la fréquence, en mode passif un governor logiciel la demande. |
| **HWP / EPP** | *Hardware P-States* (Speed Shift) : transitions gérées par le matériel ; *Energy Performance Preference* : curseur performance/énergie (`performance`, `balance_performance`, `balance_power`, `power`). |
| **PL1 / PL2 / PPT / TDC / EDC** | limites de puissance : PL1 soutenue, PL2 en rafale côté Intel ; PPT/TDC/EDC côté AMD (puissance, courant, courant électrique). |
| **Throttling** | réduction automatique de fréquence par le matériel/firmware quand une limite thermique, de puissance ou de courant est atteinte. |
| **`APERF` / `MPERF`** | compteurs matériels des cycles réels / des cycles de référence ; leur rapport donne la fréquence effective utilisée par `turbostat`. |
| **`TSC` / `TSC_MHz`** | compteur d'horodatage invariant du processeur ; sa fréquence nominale sert de référence à `perf` et `turbostat`. |
| **`Bzy_MHz` / `Avg_MHz` / `Busy%`** | fréquence pendant les cycles actifs / fréquence moyenne sur l'intervalle (inactivité incluse) / part du temps où le cœur n'est pas idle. |
| **ASPM** | gestion d'énergie des liens PCIe : le lien se met en veille et paie un réveil au premier transfert. |
| **IOMMU / VT-d** | unité de traduction DMA pour les périphériques ; `iommu=pt` utilise une traduction d'identité pour les périphériques assignés. |
| **SR-IOV** | découpage d'un périphérique PCIe en fonctions virtuelles pour plusieurs invités/flux. |
| **NPS / SNC** | découpage NUMA au niveau BIOS (AMD NUMA Per Socket / Intel Sub-NUMA Clustering). |
| **SMI** | *System Management Interrupt* : interruption du firmware (gestion, thermique, BMC) invisible du noyau, qui gèle tous les cœurs. |
| **Mitigation / KPTI / IBRS / retpoline** | correctifs matériels, microcode ou noyau contre les attaques par canal auxiliaire (Spectre, Meltdown, etc.) ; ils ajoutent un coût aux transitions et aux branches indirectes. |
| **Microcode** | firmware interne du CPU, chargé par le BIOS ou le noyau ; il peut corriger des failles et modifier les performances. |
| **P-core / E-core** | cœurs performance / efficacité des CPU hybrides : performances, fréquences et latences différentes. |

**Pourquoi ce module compte.** Le temps d'un programme est `cycles / fréquence` : si la fréquence baisse de 3,6 GHz à 2,4 GHz, **tous** les cycles du chemin critique coûtent 50 % plus cher, même si le code n'a pas changé. Un C-state profond ajoute une latence de réveil au premier événement après une période de calme ; une limite de puissance fait throttler après quelques minutes de charge ; une option BIOS (ASPM, IOMMU, SMI) peut créer des pics que le code ne peut pas voir. En HFT, la stabilité de la fréquence et l'absence de transitions imprévisibles valent souvent mieux qu'un turbo maximal qui varie avec la charge. Ce module explique comment ces mécanismes fonctionnent, comment les mesurer et quels compromis sont acceptables.

Un processeur ne tourne pas à une fréquence fixe. Il ajuste sa fréquence et sa tension par paliers (**P-states**) selon la charge, la température et les limites de puissance ; il peut aussi entrer dans des états de veille profonds (**C-states**) quand il est inactif. Un réveil depuis un C-state profond coûte du temps, et un turbo agressif peut augmenter le débit moyen tout en créant de la variabilité : en HFT, une fréquence stable est souvent préférable à une fréquence maximale qui oscille.

La **fréquence uncore** (anneau, contrôleur mémoire, LLC) peut être réglée séparément des cœurs. Si elle baisse, la latence de la LLC et de la DRAM augmente même si les cœurs restent rapides : un benchmark qui ne regarde que la fréquence CPU peut manquer le goulot. Sur les CPU hybrides (P-cores/E-cores), les cœurs n'ont ni les mêmes performances ni les mêmes latences ; il faut vérifier que le thread critique ne migre pas vers un E-core.

Le **BIOS/UEFI**, le microcode et les paramètres noyau déterminent une partie du comportement que Linux ne peut pas corriger : turbo, C-states, SMT, ASPM, NMI watchdog, SMM/management, IOMMU, alimentation mémoire. Chaque réglage a un compromis entre latence, jitter, énergie, sécurité et stabilité. Le module propose de raisonner en **profil de machine** : définir la charge, mesurer avant/après, documenter la décision et vérifier qu'une mise à jour de BIOS ou de microcode n'a pas modifié la baseline. La fréquence n'est qu'un paramètre parmi d'autres dans la recherche de déterminisme.

## 7.1 P-states, C-states et turbo

**P-state** (performance state) : couple fréquence/tension d'un cœur. Les états plus élevés (P0) sont les plus rapides et consomment plus. La fréquence n'est pas fixe : elle dépend du governor, du nombre de cœurs actifs, de la température, des limites de puissance (PL1/PL2, PPT/TDP) et de la qualité du silicium.

Le mécanisme physique sous-jacent est la mise à l'échelle dynamique de tension et de fréquence (DVFS). Pour tenir une fréquence plus élevée, il faut une tension plus élevée, et la puissance dynamique croît approximativement comme le produit de la capacité, de la tension au carré et de la fréquence. Une transition de P-state implique donc une séquence de changement de fréquence et de tension, avec un temps de stabilisation des verrous à retard de phase (PLL) ; le matériel ou le firmware peut refuser un couple fréquence/tension trop agressif. Le nombre de cœurs actifs intervient parce que le budget de puissance du paquet est partagé : un cœur seul peut monter à un turbo élevé, mais quand tous les cœurs travaillent, la limite PL1/PL2 ou la température impose une fréquence plus basse. Un benchmark mono-thread qui montre 4,5 GHz ne prédit donc pas la fréquence d'une charge qui occupe 16 cœurs. De même, la montée en fréquence après une période d'inactivité n'est pas instantanée : un thread qui sort d'un état de repos peut s'exécuter à une fréquence intermédiaire pendant quelques centaines de microsecondes avant que le turbo ne s'établisse, ce qui allonge les premiers événements d'une rafale. Dans un système HFT, on préfère souvent une fréquence plafonnée mais stable, ou un governor qui maintient la fréquence haute en continu, pour que le temps par cycle ne dépende pas de l'historique de charge.

### Mécanisme pas à pas : une demande de fréquence vers la fréquence réelle

1. **Demande** : le governor (ou le matériel via HWP) constate une charge, une politique `performance` ou une température, et choisit un P-state cible (par exemple 3,2 GHz au lieu de 3,6 GHz).
2. **Négociation tension/fréquence** : le contrôleur de tension change la tension en premier (pour rester stable à fréquence plus haute) ou l'abaisse après la baisse de fréquence, puis la PLL se verrouille sur la nouvelle horloge. La transition prend des microsecondes à quelques dizaines de microsecondes, avec un temps de latence qui dépend du saut.
3. **Contraintes de paquet** : la fréquence accordée peut être inférieure à la demande si trop de cœurs sont actifs, si `PL1`/`PL2`/`PPT` est atteint, ou si la température approche le seuil de throttling. Le matériel peut aussi maintenir la fréquence haute pendant un temps (`PL2` en rafale) puis la réduire : c'est ce qui explique qu'un benchmark court soit plus rapide qu'une charge soutenue.
4. **Limite de puissance** : la puissance dynamique est environ `C × V² × f` ; passer de 3,2 à 3,6 GHz peut exiger une tension plus élevée et une puissance nettement supérieure, dépassant le budget. Le throttling thermique intervient après une montée en température, avec une constante de temps de l'ordre de la seconde à la minute selon le refroidissement.
5. **Effet mesurable** : `scaling_cur_freq` (souvent une demande ou une estimation) peut afficher 3,6 GHz alors que `turbostat` mesure `Bzy_MHz` à 3,1 GHz. Seule la mesure matérielle des compteurs `APERF`/`MPERF` (ou le rapport `cycles/ref-cycles` de `perf`) montre la vraie fréquence pendant la charge.

**Exemple chiffré.** Un chemin critique de 1 000 cycles dure 278 ns à 3,6 GHz (1 000 / 3,6 GHz) et 312 ns à 3,2 GHz : **34 ns** de plus par événement, soit 12 % de latence en plus sans une ligne de code modifiée. Si une rafale de marché déclenche brièvement le turbo à 4,0 GHz puis que la limite de puissance ramène le paquet à 3,0 GHz après 30 secondes, le même chemin passe de 250 ns à 333 ns : la mesure faite à froid ne prédit pas la latence soutenue. C'est pourquoi on documente la fréquence pendant la mesure et on teste au moins 30 minutes avec une charge représentative.

**C-state** (idle state) : état de veille d'un cœur ou d'un paquet. C0 = actif ; C1 = halt léger (réveil rapide) ; C2/C3/C6 = sommeil plus profond (réveil plus lent, économies d'énergie). Un cœur en C6 qui doit traiter une IRQ met plus de temps à se réveiller ; en busy-poll, il reste en C0/C1 et le réveil est immédiat, au prix d'une consommation élevée.

La profondeur d'un C-state est un compromis entre énergie et temps de sortie. En C1, le cœur arrête son horloge interne mais conserve l'état architectural et les caches ; la sortie prend quelques dizaines de cycles. En C6, le cœur peut éteindre une grande partie de ses unités, y compris les caches L1/L2 selon les générations, et le réveil nécessite de restaurer l'état, de rallumer les horloges et éventuellement de recharger des données : la latence de sortie se compte alors en centaines de cycles, voire en microsecondes sur certains états de paquet. Pour un thread qui traite un événement toutes les 100 µs, entrer en C6 entre deux événements puis en sortir coûte plus cher que de rester en C1, et la décision dépend du taux d'arrivée : si les événements sont espacés de plusieurs millisecondes, le C-state profond économise beaucoup d'énergie pour un coût amorti ; s'ils sont rapprochés, il détruit la latence. Les heuristiques `menu`/`teo` du noyau tentent de prédire la durée d'inactivité avant de choisir un état, mais elles se trompent sur des charges irrégulières. C'est pourquoi on limite souvent les C-states des cœurs critiques à C1, tout en laissant les autres cœurs utiliser les états profonds pour limiter la consommation et la chaleur. Vérifiez les latences et les résidus avec `cpupower idle-info`, qui expose pour chaque état la latence de sortie et le temps de résidence ; un état avec une latence élevée mais une résidence quasi nulle sur vos cœurs critiques est probablement inutile à conserver, tandis qu'un C1 avec une résidence importante et une latence faible est un bon compromis.

### Mécanisme pas à pas : entrer et sortir d'un C-state

1. **Inactivité détectée** : quand aucun thread runnable n'existe sur le cœur, l'ordonnanceur appelle l'idle loop. Le governor `menu` ou `teo` estime la durée probable d'inactivité à partir de l'historique et des timers programmés.
2. **Choix de l'état** : si l'inactivité estimée est longue, le noyau programme l'entrée dans un C-state profond (C3/C6) ; sinon il reste en C1 ou en polling (C0). L'entrée sauvegarde l'état nécessaire et coupe horloges et alimentations partielles.
3. **Arrivée d'une IRQ ou d'un réveil** : le matériel reçoit l'interruption, sort le cœur du C-state, restaure l'état, rétablit les horloges et saute vers le gestionnaire. La latence de sortie s'ajoute avant même que le gestionnaire ne s'exécute.
4. **Coût après sortie** : selon la profondeur, les caches L1/L2 peuvent avoir été conservés ou vidés, le TLB et le prédicteur sont froids, et la fréquence peut repartir d'un P-state bas avant de remonter. Le coût réel dépasse donc la latence nominale de sortie.
5. **Choix de configuration** : limiter les C-states sur les cœurs critiques (`processor.max_cstate=1`, `intel_idle.max_cstate=1`, ou BIOS) supprime les sorties profondes ; garder les C-states profonds sur les autres cœurs réduit la consommation et la chaleur du paquet, ce qui protège la fréquence des cœurs critiques.

Ordres de grandeur indicatifs de latence de sortie (à vérifier avec `cpupower idle-info` sur votre CPU) :

| État | Latence typique | Remarque |
|---|---|---|
| C0 | 0 | cœur actif |
| C1 | quelques dizaines de cycles | halt léger, état et caches conservés |
| C2/C3 | ~100 à quelques centaines de cycles | veille plus profonde |
| C6 | plusieurs centaines de cycles à quelques µs | caches/état partiellement perdus, fréquence à reconstruire |

**Exemple chiffré.** Un thread traite un événement toutes les 100 µs et s'endort entre deux. S'il entre en C6 avec une sortie de 2 µs, il perd 2 % du temps par événement et, surtout, le premier accès après le réveil rate ses caches : la latence de queue augmente de plusieurs microsecondes. S'il reste en C1 avec une sortie de 0,1 µs (100 ns), le coût est négligeable devant les 100 µs d'intervalle. À l'inverse, si les événements sont espacés de 100 ms, la même sortie de 2 µs ne représente que 0,002 % et le C6 économise une énergie considérable. La bonne politique dépend donc du **taux d'arrivée** et de la **queue**, pas d'un dogme « C-state désactivé partout ».

**Erreur fréquente** : croire que `scaling_governor=performance` suffit à garantir la fréquence maximale, ou que désactiver les C-states sur tous les cœurs est toujours gagnant. Le premier ne protège ni du throttling ni des limites de puissance ; le second chauffe le paquet et peut au contraire déclencher du throttling. Autre erreur : interpréter `Avg_MHz` comme la fréquence d'exécution alors qu'il inclut l'inactivité (`Bzy_MHz` est la fréquence pendant les cycles actifs). **Lien HFT** : ce qui compte est la fréquence **pendant le traitement de l'événement** et la latence de réveil ; mesurez les deux avec `turbostat` et la distribution de latence applicative.

**Turbo Boost / Precision Boost** : la fréquence maximale dépend de la charge, de la température et du nombre de cœurs actifs. Un cœur seul peut atteindre une fréquence plus haute que tous les cœurs chargés. En HFT, on cherche la **stabilité** : une fréquence qui change en cours de journée (turbo, throttling thermique, limite de puissance) modifie les cycles par événement et rend les mesures et les budgets incertains. On privilégie souvent une fréquence fixe (turbo désactivé ou plafonné, governor `performance`, P-state fixe) sur les cœurs critiques, même si le débit maximal théorique est un peu plus bas.

**HWP** (*Hardware P-States*, Intel Speed Shift) : le matériel gère les transitions de fréquence plus rapidement que le governor logiciel. Avec HWP, `intel_pstate` en mode actif expose des réglages `energy_performance_preference` et `no_turbo`. Selon les plateformes, HWP peut réagir plus vite et être plus efficace ; pour un HFT, on vérifie que la fréquence reste stable et on compare `intel_pstate=active`/`passive`/`disable` avec `cpufrequtils` si nécessaire.

**Limites de puissance** : `PL1` (puissance soutenue) et `PL2` (burst) côté Intel, `PPT/TDC/EDC` côté AMD. Un pic de charge peut faire baisser la fréquence si la limite de puissance est atteinte. Vérifiez via `turbostat` ou les fichiers `/sys/class/powercap/` (interface RAPL), si exposés.

## 7.2 Governors et réglages

**Governors `cpufreq` courants** :

- `performance` : demande la fréquence maximale autorisée ; adapté aux cœurs critiques et aux serveurs à faible variation de charge. Ne garantit pas une fréquence constante si turbo/limites thermiques/puissance entrent en jeu.
- `powersave` : peut rester à la fréquence minimale (attention, le nom prête à confusion : ce n'est pas « adapter intelligemment » sur tous les pilotes) ; à réserver aux cœurs non critiques ou aux portables.
- `schedutil` : pilote la fréquence à partir de la charge CPU et des signaux du scheduler (intégré au noyau récent). Bon compromis pour une charge générale, mais la fréquence peut fluctuer.
- `ondemand`/`conservative` : historiques, souvent déconseillés sur serveurs modernes (latence de réaction, dépendance au tick).

**Outils** :

```bash
cpupower frequency-info
cpupower frequency-set -g performance
cpupower frequency-set -f 3.5GHz        # si le pilote le permet
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_driver
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_available_governors
cat /sys/devices/system/cpu/intel_pstate/no_turbo
cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference 2>/dev/null
```

**Lecture pas à pas des commandes de fréquence.**

- `cpupower frequency-info` : synthèse du pilote (`driver`), des limites (`hardware limits`, `available frequency steps`), du governor et de la fréquence courante. Commencez par vérifier le pilote : `intel_pstate`, `amd-pstate`, `acpi-cpufreq` ou `intel_cpufreq` n'offrent pas les mêmes réglages ni la même réactivité. `current policy` et `current CPU frequency` reflètent souvent une demande ou une estimation ; ne les confondez pas avec une mesure matérielle.
- `cpupower frequency-set -g performance` : demande le governor `performance` sur tous les CPU (ou `-c 0,2` pour cibler). Ce n'est pas persistant après redémarrage et ne garantit pas une fréquence fixe face au turbo/limites de puissance/thermique. Vérifiez le résultat dans `scaling_governor` et surtout avec `turbostat`.
- `cpupower frequency-set -f 3.5GHz` : demande une fréquence fixe, seulement si le pilote l'autorise (souvent en mode `userspace` ou passif). Vérifiez `scaling_available_frequencies` et `scaling_driver` ; un échec silencieux ou un arrondi à une fréquence voisine est fréquent. Une fréquence fixe ne protège pas du throttling si le refroidissement est insuffisant.
- `cat .../scaling_driver` / `scaling_governor` / `scaling_available_governors` : identifient le pilote actif, le governor appliqué à ce CPU et les choix réellement disponibles. Lisez-les **par CPU** si vous avez configuré des politiques différentes ; un réglage global peut être ignoré sur certains cœurs.
- `cat .../intel_pstate/no_turbo` : `0` signifie turbo autorisé, `1` interdit (seulement si `intel_pstate` est actif). Attention : désactiver le turbo abaisse aussi le débit maximal ; à réserver aux cas où la stabilité primer sur le pic de fréquence.
- `cat .../energy_performance_preference` : visible avec HWP/EPP. `performance` pousse vers la fréquence haute, `balance_performance` est un compromis, `power` favorise l'économie. L'effet réel se mesure avec `turbostat` et la latence ; ce n'est pas un synonyme de governor.

Pour fixer de façon persistante : `tuned` (profil personnalisé ou `latency-performance`), unités systemd `cpupower.service`, ou configuration du BIOS. Évitez les scripts ad hoc non versionnés : documentez la configuration dans votre dépôt d'exploitation et vérifiez-la après chaque mise à jour ou redémarrage.

Lire les réglages ne suffit pas à connaître la fréquence réelle. `scaling_cur_freq` indique souvent la fréquence demandée ou une estimation du dernier état connu, pas la fréquence instantanée mesurée ; `scaling_governor` indique la politique, pas son résultat. Pour obtenir une mesure effective, utilisez `turbostat`, qui lit les compteurs matériels `APERF`/`MPERF` et calcule `Bzy_MHz` (fréquence effective pendant l'intervalle), `Avg_MHz` et le pourcentage de temps passé en C-states. Une valeur `Bzy_MHz` proche de la fréquence de base alors que le governor est `performance` peut signaler une limite de puissance, un throttling thermique ou une absence de turbo ; une valeur supérieure à la fréquence de base confirme que le turbo est actif. Avec `perf stat -e cycles,instructions,ref-cycles`, le rapport `cycles / ref-cycles` donne une estimation de la fréquence relative du cœur par rapport à la fréquence de référence du TSC : si `ref-cycles` reste constant et que `cycles` double, la fréquence effective a doublé. Cette estimation est utile quand `turbostat` n'est pas disponible (VM, MSR non exposés), mais elle repose sur la qualité des compteurs et ne remplace pas une mesure matérielle. Vérifiez aussi les résidences C-states : un cœur censé être en performance qui passe 60 % de son temps en C6 ne se comporte pas comme un cœur actif, et la latence de réveil de ses IRQ sera dégradée.

**`intel_pstate`** :

- mode `active` avec HWP : le matériel choisit la fréquence ; `energy_performance_preference` (`performance`, `balance_performance`, `balance_power`, `power`) oriente.
- mode `passive` : `intel_pstate` expose des governors `powersave`/`performance` compatibles `cpufreq` ; utile si vous voulez un contrôle logiciel.
- `intel_pstate=disable` : utilise `acpi-cpufreq` (governors `ondemand`, `performance`, etc.). Sur les CPU récents, le mode actif/passif est généralement préférable ; le choix se mesure.

**AMD** : `amd-pstate` (`active`/`passive`, EPP) sur les générations récentes ; vérifiez le pilote avec `cpupower frequency-info` et les réglages BIOS (CPB/Core Performance Boost, PPC, etc.).

**C-states** : pour réduire les latences de réveil, on limite souvent les C-states profonds sur les cœurs critiques :

```text
processor.max_cstate=1 intel_idle.max_cstate=1
```

ou via BIOS (C6 désactivé / *C-state control*). Attention : `processor.max_cstate` peut être ignoré selon le pilote ; `intel_idle.max_cstate` s'applique au pilote `intel_idle`. Vérifiez les états résiduels :

```bash
cpupower idle-info
cat /sys/devices/system/cpu/cpu0/cpuidle/state*/name
cat /sys/devices/system/cpu/cpu0/cpuidle/state*/usage
```

En pratique, en busy-poll le cœur n'entre pas en C-state profond ; le réglage C-state importe surtout pour les cœurs qui dorment (attente d'IRQ, autres services).

**Fréquence et latence** : plus de fréquence réduit le temps d'exécution et la latence pour un même nombre de cycles ; mais chaleur et limites de puissance peuvent faire baisser la fréquence soutenue. Un serveur HFT bien refroidi avec une fréquence fixe modérée peut être plus prévisible qu'un serveur qui turbo puis throttle. Mesurez la fréquence effective pendant la charge (`turbostat --interval 1`, `perf stat -e cycles,instructions,ref-cycles,msr/aperf/,msr/mperf/` selon accès) et non seulement la fréquence demandée.

## 7.3 BIOS/UEFI : les réglages qui comptent

Les réglages BIOS varient selon le constructeur ; retenez les familles :

- **Profil d'alimentation** : `Performance`/`Maximum Performance` vs `Balanced`/`Power Saving`. Évite les états d'économie qui augmentent la latence.
- **Turbo/Boost** : activé pour le débit, désactivé ou plafonné pour la stabilité (à choisir selon l'usage et la charge réelle). Si activé, vérifiez l'absence de throttling thermique/limite de puissance.
- **C-states** : désactiver C6 ou limiter les C-states profonds pour les cœurs critiques ; garder C1 pour permettre un relâchement sans pénalité de réveil.
- **SMT/Hyper-Threading** : un thread frère SMT partage L1/L2, les unités d'exécution et le TLB. Pour le HFT, on désactive souvent SMT sur les cœurs critiques (ou globalement) pour éliminer la contention et les attaques par similarité de cache (voir mitigations). Si vous gardez SMT, isolez les **deux** threads frères pour la même charge ou laissez-les pour des tâches non critiques, jamais un thread critique avec un thread quelconque.
- **IOMMU/VT-d et SR-IOV** : nécessaires pour le passage direct de périphériques aux VM (VFIO), DPDK, AF_XDP zéro-copie, etc. L'IOMMU ajoute une traduction DMA (coût faible mais non nul) ; il faut vérifier sa configuration (`iommu=pt` en mode passthrough pour les performances, selon la plateforme et la sécurité). SR-IOV permet des fonctions virtuelles pour séparer les flux réseau.
- **NPS/SNC (AMD/Intel)** : la topologie NUMA exposée au système d'exploitation. Un mode plus granulaire (NPS4, SNC2) rapproche cœurs et mémoire mais multiplie les nœuds à gérer. Le choix dépend du nombre de sockets, de la localité de la charge et du logiciel ; documentez-le et mesurez.
- **VT-x/AMD-V** : nécessaire pour les VM ; si vous exécutez en VM pour du HFT, acceptez la perte de déterminisme liée à l'hyperviseur (steal time, co-tenants, latence d'interruption virtuelle).
- **LLC Dead Line Alloc / Directory/Snoop** : options avancées de gestion LLC et cohérence ; suivre les recommandations du constructeur, ne pas bricoler sans mesures.
- **Power/Performance Bias, Energy Efficient Turbo, Hardware P-State** : profil énergétique ; privilégier performance et comportement stable.
- **CEC/ErP, Fan control, thermal** : un refroidissement inadéquat provoque du throttling ; configurer les courbes de ventilation pour éviter les baisses de fréquence, ou au moins surveiller.
- **Secure Boot, TPM, mesures NVDIMM** : à considérer pour la sécurité et la conformité ; ne désactivez pas les fonctions de sécurité sans décision documentée.
- **Mise à jour BIOS/microcode** : les correctifs de sécurité et de stabilité sont importants ; testez avant déploiement. `microcode` peut être chargé par le BIOS ou par l'OS (`intel-ucode`/`amd-ucode`), vérifiez `dmesg | grep -i microcode` et `/sys/devices/system/cpu/vulnerabilities/`.

Trois réglages méritent un examen particulier. D'abord l'**ASPM** (Active State Power Management) : sur un lien PCIe, l'ASPM permet de mettre le lien en état de faible consommation quand il est inactif ; le réveil du lien ajoute une latence de plusieurs centaines de nanosecondes à quelques microsecondes au premier TLP après une période d'inactivité. Sur un flux réseau soutenu, le lien reste actif et l'effet est faible ; sur un flux en rafales espacées, chaque rafale paie le réveil. Désactiver l'ASPM sur les liens NIC/SSD critiques est courant, mais vérifiez la consommation et la compatibilité. Ensuite l'**IOMMU** : en mode passthrough (`iommu=pt`), les périphériques assignés utilisent une traduction d'identité, ce qui préserve l'isolation sans imposer le coût de traduction complet ; en mode traduit, chaque DMA passe par les tables de pages de l'IOMMU et un TLB d'I/O, avec un coût généralement faible mais non nul et des invalidations possibles. N'activez ou ne désactivez pas l'IOMMU sans comprendre le modèle de sécurité de la machine. Enfin les **SMI** (System Management Interrupts) et l'activité du BMC/IPMI : le firmware peut interrompre tous les cœurs pour gérer un événement de gestion, d'alimentation ou de simulation clavier/vidéo, avec une latence invisible pour l'OS et parfois de plusieurs millisecondes. Un BMC exposé ou un firmware bavard peut ainsi créer des pics que ni `perf` ni `ftrace` n'attribuent à un thread. Surveillez les événements SMI si votre plateforme l'expose, mettez à jour le firmware et isolez le réseau de management. Les courbes de ventilation et les limites thermiques doivent être réglées pour éviter que la fréquence baisse au milieu d'une session ; un serveur dont les ventilateurs sont en mode silencieux peut throttler après quelques minutes de charge et produire une dégradation progressive de la latence.

**Attention au BIOS et à l'audit** : modifiez un réglage à la fois, notez la version du BIOS, la configuration et les mesures avant/après. Un serveur HFT est souvent partagé entre plusieurs équipes ; ces changements doivent être approuvés et réversibles.

## 7.4 Mitigations CPU et sécurité

Les vulnérabilités de type Spectre/Meltdown et leurs variantes ont conduit à des **mitigations** qui réduisent les performances dans certains scénarios : changements de contexte, appels système, transitions utilisateur/noyau (KPTI), prédiction de branchement (IBRS/IBPB, retpoline, eIBRS), échantillonnage (MDS/L1TF), etc. Les coûts varient fortement selon le CPU, le microcode et la charge. Pour un HFT :

- Les **appels système** et les **interruptions** sont plus coûteux avec KPTI ; c'est une raison de plus pour réduire les appels système sur le hot path, utiliser le polling et regrouper les opérations.
- **Ne désactivez pas les mitigations** sur un système exposé à du code non fiable ou multi-tenant. Si vous évaluez une désactivation pour un serveur dédié et strictement isolé, c'est une décision de sécurité documentée, avec analyse de risque et validation ; la valeur par défaut doit rester sécurisée.
- Vérifiez l'état :

```bash
cat /sys/devices/system/cpu/vulnerabilities/*
lscpu | grep -i -E 'bugs|mitigation'
cat /sys/devices/system/cpu/retbleed  # selon version
```

- Les performances relatives des mitigations dépendent du microcode et du BIOS ; comparez avec et sans sur votre matériel, mais dans un environnement de test isolé.
- Les bibliothèques et le noyau doivent être à jour : une faille non corrigée est un risque plus grave qu'une perte de quelques pourcents de performance.

Pour quantifier l'effet sur votre charge, ne vous contentez pas d'un benchmark synthétique. Construisez deux profils de test sur la même machine, l'un avec la politique par défaut, l'autre avec l'option que vous évaluez, et mesurez au minimum : un appel système en boucle (`getpid`, `read` sur un tube, `recvmsg`) pour le coût des transitions ; une commutation de contexte entre deux threads épinglés ; un calcul pur sans appels système comme témoin ; et le chemin applicatif complet avec des IRQ. Le coût de KPTI apparaît surtout sur les transitions et les commutations, pas sur le calcul pur ; celui de Spectre v2 sur les branchements indirects ; celui de MDS sur les commutations. Un écart de 2 à 5 % sur le calcul pur avec 20 à 50 % sur les appels système est un schéma fréquent. Si le gain d'une désactivation est significatif sur votre chemin critique, comparez-le au risque : un serveur dédié qui n'exécute qu'un code maîtrisé et ne reçoit pas de données exécutables a une surface réduite, mais le traitement de données de marché, les bibliothèques tierces et la mise à jour logicielle restent des vecteurs. La décision doit être écrite, datée, associée à une version de microcode et réévaluée après mise à jour, car un correctif matériel peut changer à la fois la vulnérabilité et le coût.

**Autres aspects sécurité et isolation** : verrouillez le BIOS (mot de passe administrateur), activez le démarrage sécurisé si compatible, désactivez les périphériques inutiles, segmentez le réseau de trading, surveillez les accès physiques et les accès BMC/IPMI (réseau dédié, mots de passe forts, journalisation). Un serveur HFT est une cible : des réglages de performance ne doivent pas ouvrir de brèche (par exemple un BMC exposé sur Internet, un accès root partagé, des logs contenant des données sensibles).

## 7.5 Mesurer fréquence, énergie et stabilité

```bash
turbostat --interval 1        # fréquences réelles, PkgWatt, températures, C-states (Intel)
turbostat --quiet --interval 1 --show Core,CPU,Avg_MHz,Busy%,Bzy_MHz,TSC_MHz,PkgWatt,RAMWatt,Temp
cpupower monitor              # selon plateforme
cat /proc/cpuinfo | grep -m1 'cpu MHz'
grep -E 'cpu MHz' /proc/cpuinfo | sort -u | head
cat /sys/class/thermal/thermal_zone*/temp
cat /sys/class/hwmon/hwmon*/temp*_input 2>/dev/null
cat /sys/devices/system/cpu/cpu*/thermal_throttle/core_throttle_count
cat /sys/devices/system/cpu/cpu*/thermal_throttle/package_throttle_count
```

**Lecture pas à pas des commandes de mesure.**

- `turbostat --interval 1` : affiche une ligne par seconde avec les fréquences, la puissance et les C-states. Sans droits root ou sans accès aux MSR, il échoue ou affiche des valeurs manquantes ; utilisez `sudo` sur machine de test.
- `turbostat --quiet --interval 1 --show Core,CPU,Avg_MHz,Busy%,Bzy_MHz,TSC_MHz,PkgWatt,RAMWatt,Temp` : limite les colonnes pour rendre la sortie lisible. `--quiet` supprime l'en-tête répété ; `--interval 1` fixe la période. `--show` est plus robuste que de parser une sortie par défaut qui change selon la version et le CPU. `PkgWatt`/`RAMWatt` viennent de RAPL et peuvent être absents ou imprécis selon la plateforme ; `Temp` est une température en °C.
- `cpupower monitor` : autre lecture des compteurs selon la plateforme/pilote ; comparez les colonnes avec `turbostat` pour vérifier la cohérence.
- `cat /proc/cpuinfo | grep -m1 'cpu MHz'` et `grep -E 'cpu MHz' /proc/cpuinfo | sort -u | head` : ces valeurs sont souvent des estimations instantanées ou des fréquences de base, et peuvent différer d'un cœur à l'autre. Elles ne remplacent pas `turbostat` ; utilisez-les seulement comme contrôle grossier.
- `cat /sys/class/thermal/thermal_zone*/temp` et `/sys/class/hwmon/hwmon*/temp*_input` : températures en milli-degrés Celsius (parfois en degrés selon le pilote ; vérifiez l'échelle). Utile pour corréler une baisse de fréquence avec la température, en complément de `turbostat`.
- `cat /sys/devices/system/cpu/cpu*/thermal_throttle/core_throttle_count` et `package_throttle_count` : compteurs de throttling thermique par cœur et par paquet. Une valeur qui augmente pendant la charge prouve un throttling ; un compteur constant alors que `Bzy_MHz` baisse oriente plutôt vers une limite de puissance (`PL1`/`PL2`/`PPT`) ou une politique de fréquence.
- `perf stat -e cycles,instructions,ref-cycles` : le rapport `cycles/ref-cycles` donne une fréquence relative par rapport à la fréquence de référence du TSC ; `instructions/cycles` reste l'IPC. Ce n'est pas une mesure absolue : `turbostat` lit `APERF`/`MPERF` et donne la fréquence réelle.

`turbostat` nécessite des droits et un support MSR ; en VM, les informations peuvent être absentes ou non fiables. `perf stat` peut aider à voir la fréquence effective via `cycles`/`ref-cycles` (le rapport cycles/ref-cycles donne une indication de la fréquence relative, pas une valeur absolue).

Interprétons une ligne de `turbostat` typique : `CPU Avg_MHz Bzy_MHz TSC_MHz Busy% PkgWatt Temp`. Si `Avg_MHz` vaut 1 800 et `Bzy_MHz` 3 600 alors que `Busy%` est de 50 %, cela signifie que le cœur a travaillé à 3,6 GHz pendant la moitié du temps et est resté inactif (C-states) le reste, donnant une moyenne de 1,8 GHz ; la fréquence pendant l'exécution réelle est donc 3,6 GHz, pas 1,8. À l'inverse, si `Bzy_MHz` vaut 3 600 et `Busy%` 100 % mais que `Avg_MHz` baisse à 2 900 après vingt minutes, cherchez une limite de puissance (`PkgWatt` proche du plafond), une température élevée ou un throttling. `TSC_MHz` doit rester constant ; une variation apparente signale un problème de mesure ou de virtualisation. Pour un test de stabilité, mesurez pendant au moins trente minutes avec une charge représentative, en échantillonnant `turbostat`, `thermal_throttle` et la latence applicative ; comparez le début et la fin de la fenêtre. Un système stable peut avoir une fréquence plus basse qu'un système qui turbo puis throttle, mais il produit des distributions de latence plus étroites. Documentez la fréquence de base, la fréquence turbo observée, la température ambiante et le refroidissement : sans ces éléments, une mesure de latence n'est pas reproductible.

**Test de stabilité** : lancez une charge représentative (pas seulement un idle) pendant plusieurs heures, avec surveillance de la fréquence, de la température, du throttling et des latences. Un système peut être stable à froid et throttler après 20 minutes. Prévoyez des alertes sur température/fréquence/throttling et un plan de remplacement ou de dégagement thermique.

### Programme complet prêt à copier

Ce programme exécute une charge CPU pure dépendante et mesure le débit en millions d'itérations par seconde. Il sert de témoin reproductible pendant que `turbostat` ou `perf stat` observe la fréquence et le throttling.

```c
#include <stdint.h>
#include <stdio.h>
#include <time.h>

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

int main(void) {
    const uint64_t n = 300000000ULL;
    uint64_t x = 1;
    double t0 = now();
    for (uint64_t i = 0; i < n; i++) {
        x = x * 6364136223846793005ULL + 1;
        __asm__ volatile("" : "+r"(x));
    }
    double dt = now() - t0;
    printf("duree=%.3f s debit=%.1f Mops/s checksum=%llu\n",
           dt, n / dt / 1e6, (unsigned long long)x);
    return 0;
}
```

**Lecture pas à pas du programme `burn.c`.**

- `const uint64_t n = 300000000ULL;` : nombre d'itérations ; à ~1 cycle par itération dépendante, cela dure quelques dixièmes de seconde à quelques secondes selon la fréquence. Assez long pour stabiliser la fréquence, assez court pour répéter.
- `x = x * 6364136223846793005ULL + 1;` : générateur congruentiel simple, **entièrement dépendant** de la valeur précédente de `x`. Le CPU ne peut pas paralléliser les itérations : le débit mesure directement la vitesse d'exécution du cœur et la fréquence réelle. Un calcul indépendant donnerait un débit limité par les ports d'exécution, moins sensible à la fréquence.
- `__asm__ volatile("" : "+r"(x));` : barrière vide qui force le compilateur à garder `x` dans un registre et à ne pas supprimer ni vectoriser la boucle. Sans elle, `-O2` pourrait calculer une forme fermée ou éliminer le travail.
- `clock_gettime(CLOCK_MONOTONIC, ...)` : mesure la durée réelle, pas les cycles ; c'est `perf stat`/`turbostat` qui fournissent la fréquence. Le `printf` affiche les Mops/s (`n / dt / 1e6`) et un checksum pour vérifier que la boucle a bien tourné.
- Un débit qui baisse de manière durable pendant le test, alors que le binaire et l'affinité ne changent pas, signale une baisse de fréquence (throttling, limite de puissance) ou une contention CPU ; corrélez avec `Bzy_MHz`, `PkgWatt`, `Temp` et les compteurs `thermal_throttle`.

Compilez et observez la fréquence pendant l'exécution :

```bash
gcc -O2 -Wall -Wextra -o /tmp/burn /tmp/burn.c
taskset -c 0 /tmp/burn
perf stat -e cycles,ref-cycles,instructions,task-clock,context-switches \
  -r 3 taskset -c 0 /tmp/burn
lscpu | grep -E 'Model name|MHz'
```

**Lecture pas à pas des commandes de test.**

- `gcc -O2 -Wall -Wextra -o /tmp/burn /tmp/burn.c` : compile avec optimisation ; vérifiez qu'aucun avertissement ne signale une boucle vide ou un type inattendu. Une compilation `-O0` changerait complètement le débit et ne mesurerait plus la même chose.
- `taskset -c 0 /tmp/burn` : exécute sur le CPU 0 pour éviter les migrations et fixer la fréquence observée. Si le CPU 0 est aussi utilisé par des services, choisissez un cœur dédié et notez-le dans le rapport.
- `perf stat -e cycles,ref-cycles,instructions,task-clock,context-switches -r 3 taskset -c 0 /tmp/burn` : `-r 3` répète trois fois et affiche la dispersion ; `task-clock` est le temps CPU effectif, `context-switches` doit être faible sur un thread épinglé. `cycles/ref-cycles` est le rapport de fréquence relative : si `ref-cycles` reste stable et que `cycles` augmente, la fréquence a monté. Comparez les trois runs et pas seulement la moyenne.
- `lscpu | grep -E 'Model name|MHz'` : relève le modèle et les fréquences annoncées (souvent fréquence de base/min/max). Ce sont des valeurs déclaratives, pas la fréquence observée sous charge.
- Le `turbostat` lancé dans un autre terminal doit être corrélé **au même moment** que le burn : notez l'horodatage ou utilisez deux terminaux côte à côte. Après trente minutes, comparez le début et la fin : débit, `Bzy_MHz`, `Busy%`, `PkgWatt`, `Temp`, compteurs de throttling. Un système stable peut avoir une fréquence plus basse qu'un système qui turbo puis throttle ; ce qui compte pour le HFT est la **largeur de la distribution de latence** pendant la charge soutenue.

Dans un autre terminal, lancez `turbostat --quiet --interval 1 --show Core,CPU,Avg_MHz,Busy%,Bzy_MHz,TSC_MHz,PkgWatt,RAMWatt,Temp` et comparez `cycles/ref-cycles` avec `Bzy_MHz`/la fréquence de base. Le rapport `cycles/ref-cycles` est une indication relative : seule `turbostat` (ou les compteurs matériels de fréquence selon la plateforme) donne la fréquence réelle. Répétez le test trente minutes et vérifiez que le débit et `Bzy_MHz` ne chutent pas après les premières minutes ; si c'est le cas, suspectez un plafond de puissance ou un problème thermique.

## 7.6 Vérifiez votre compréhension

1. Pourquoi la fréquence observée peut-elle différer de la fréquence demandée ? Quels facteurs la font varier ?
2. Pourquoi un busy-poll réduit-il l'importance des C-states profonds, sans les rendre inutiles pour les autres cœurs ?
3. Pourquoi désactiver SMT peut-il améliorer la latence d'un cœur critique, et que faut-il vérifier si on le garde ?
4. Pourquoi faut-il se méfier d'un serveur qui « turbo » au démarrage puis throttle sous charge ?
5. Que change `iommu=pt` et dans quel cas est-il utilisé ?
6. Pourquoi les mitigations CPU augmentent-elles le coût des appels système, et quelle est la bonne approche pour un système HFT ?

**Éléments de réponse**

1. La fréquence dépend du governor, de HWP, du turbo (nombre de cœurs actifs, température, limites de puissance PL1/PL2/PPT), du throttling thermique et de la qualité du silicium
    - Un cœur seul peut atteindre une fréquence supérieure à tous les cœurs chargés.

2. Un cœur qui poll reste actif en C0/C1 et n'a pas de réveil depuis un sommeil profond :
    - Mais les autres cœurs (IRQ, noyau, autres services) bénéficient toujours des C-states, et un thread non poll qui dort subit leur coût.

3. Parce que SMT partage L1/L2, TLB et unités d'exécution entre threads frères :
    - Un thread frère non contrôlé crée de la contention et des fuites de cache.
    - Si SMT est conservé, il faut isoler et contrôler les deux threads frères ou accepter la variabilité.

4. Parce que les limites de puissance et la température réduisent la fréquence soutenue :
    - Les mesures à froid ne représentent pas la charge continue, et la latence augmente quand la fréquence baisse.

5. Il active l'IOMMU en mode passthrough : les traductions DMA utilisent l'identité pour les périphériques assignés, ce qui réduit le surcoût tout en gardant l'isolation
    - Utilisé pour VFIO, DPDK, AF_XDP et l'assignation de périphériques, selon la plateforme et la politique de sécurité.

6. Parce que KPTI et les autres mitigations ajoutent du travail aux transitions utilisateur/noyau et aux changements de contexte :
    - La bonne approche est de réduire les appels système sur le hot path, de garder les mitigations activées par défaut, et de n'évaluer une désactivation que sur un système strictement dédié avec analyse de risque documentée.


> **À retenir**
> - **Fréquence stable > fréquence maximale** : préférez un governor `performance`, un turbo maîtrisé ou une fréquence fixe, et surveillez le throttling.
> - **C-states profonds** = latence de réveil ; busy-poll ou limitation des C-states sur les cœurs critiques.
> - **SMT** partage les ressources : isolez les deux threads frères ou désactivez-le pour le critique.
> - **BIOS/UEFI** fait partie de la configuration de performance et de sécurité : versionnez, mesurez, documentez.
> - **Gardez les mitigations** sauf décision de sécurité explicite et validée ; réduisez plutôt les transitions.

# Module 8 — Cohérence, concurrence et communication inter-cœurs

> **Objectifs**
>
> - Relier le modèle mémoire C++/C et le matériel : `relaxed`, `acquire`, `release`, `seq_cst`, barrières et dépendances.
> - Choisir entre verrous, atomiques, files sans verrou et passage de messages selon le chemin critique.
> - Concevoir un anneau SPSC sans contention, calculer sa capacité, gérer les sauts de séquence, le warm-up et le retour à la ligne.
> - Comprendre les coûts de la communication inter-cœurs : partage de lignes, transferts de cache, latence et débit.
> - Éviter les pièges : faux partage, ABA, torn reads, réordonnancement, débordement, absence de progrès, mesures biaisées.
> - Réaliser des mesures fiables de l'échange de messages entre deux cœurs.

**Durée** : 4 h · **Prérequis** : Modules 3-6.

## 8.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module réutilise les états de cohérence MESI/MOESI, le false sharing et les lignes de cache (Module 3), le TLB/shootdown (Module 4), la topologie NUMA (Module 5), l'ordonnancement (Module 6) et l'idée de pipeline (Module 2). Voici les termes de concurrence employés ensuite.

| Terme | Définition simple |
|---|---|
| **Cohérence** | garantie matérielle que tous les cœurs finissent par voir la même valeur pour une même adresse, selon un ordre cohérent par ligne (MESI/MOESI). |
| **Modèle mémoire** | contrat qui définit quels réordonnancements un compilateur et un CPU peuvent faire, et donc ce qu'un thread peut observer des écritures d'un autre. |
| **x86-TSO** | modèle mémoire de x86 : les lectures ne passent pas devant les lectures, mais un store peut rester dans un *store buffer* et une lecture ultérieure d'une autre adresse peut passer devant lui. |
| **Store buffer** | file interne qui retient les écritures en attente de devenir visibles dans le cache ; explique le réordonnancement store→load. |
| **Store-to-load forwarding** | une lecture de la même adresse que le store en attente est servie depuis le store buffer, ce qui préserve le programme mono-thread. |
| **Barrière / fence** | instruction ou contrainte de compilateur qui interdit certains réordonnancements (`mfence`, `lock`, `atomic_thread_fence`). |
| **`relaxed` / `acquire` / `release` / `seq_cst`** | ordres d'accès atomiques C++/C11 : atomicité seule / rend visibles les écritures publiées par un `release` / publie les écritures précédentes / ordre total global. |
| **Happens-before** | relation de visibilité garantie entre une écriture et une lecture synchronisées (par exemple `release` → `acquire` sur le même objet). |
| **RMW / CAS** | opération lecture-modification-écriture atomique (`fetch_add`, `exchange`) / *compare-and-swap* (`compare_exchange_*`) qui conditionne l'écriture à une valeur attendue. |
| **Data race / UB** | accès concurrent non synchronisé dont au moins un est une écriture ; en C/C++, c'est un comportement indéfini, pas seulement un résultat imprévisible. |
| **ABA** | un CAS réussit parce que la valeur est revenue à A, alors qu'elle a changé entre-temps, ce qui peut masquer une modification ou une réutilisation mémoire. |
| **Torn read** | lecture d'une valeur partiellement mise à jour (par exemple un `uint64_t` non atomique sur une plateforme où les accès ne sont pas atomiques) ; sur x86 les accès alignés ≤ 64 bits ne déchirent pas, mais les structures composées si. |
| **SPSC / MPSC / MPMC** | file à un producteur et un consommateur / plusieurs producteurs et un consommateur / plusieurs des deux ; la complexité et la contention augmentent avec le nombre de participants. |
| **Seqlock / RCU** | schéma de lecture sans verrou avec version (seqlock) / publication d'une nouvelle version et grâce avant libération (RCU) ; adapté aux lectures fréquentes et écritures rares. |
| **DMA** | accès mémoire direct par un périphérique (NIC, disque) sans passer par le CPU ; la propriété du buffer et les barrières doivent être explicites. |
| **Ping-pong de ligne** | migration répétée d'une ligne de cache entre cœurs à cause d'écritures partagées (false ou true sharing). |
| **Batch** | regroupement de plusieurs messages avant de publier un seul index, pour amortir le coût de cohérence. |
| **Backpressure** | politique du producteur quand la file est pleine : attendre, abandonner, compter une perte ou alerter ; ne jamais écrire par-dessus des données non consommées. |
| **`head` / `tail`** | dans un anneau SPSC : prochain emplacement à écrire (modifié par le producteur) / prochain emplacement à lire (modifié par le consommateur). |

**Pourquoi ce module compte.** Dès que deux cœurs échangent des données, la latence ne dépend plus seulement du calcul : elle dépend d'un aller-retour de cohérence dont l'ordre de grandeur est de **50 à 200 ns** intra-socket, davantage entre sockets. Une file SPSC bien conçue peut transmettre des millions de messages par seconde avec une latence de queue faible ; un compteur global atomique ou deux variables sur la même ligne peuvent multiplier le coût par 10 et créer des pics imprévisibles. Comprendre le modèle mémoire évite aussi les bugs les plus vicieux du HFT : un code qui « marche sur x86 » parce que le matériel ne réordonne pas ce qu'on croyait, puis échoue sur une autre architecture, un autre compilateur ou une autre optimisation. Ce module relie le matériel (cohérence, cache), le langage (`std::atomic`, ordres) et la conception (SPSC, un écrivain par donnée).

La **cohérence** est la règle qui garantit que tous les cœurs voient la même valeur pour une donnée partagée ; le **modèle mémoire** est le contrat qui dit dans quel ordre un thread peut observer les écritures des autres. Les deux ne sont pas la même chose : du matériel cohérent peut tout de même réordonner des accès du point de vue du programme, ce qui rend la synchronisation nécessaire. Les **atomics** et les ordres `Acquire`/`Release`/`SeqCst` servent à imposer les relations de visibilité dont le programme a besoin, sans payer une barrière globale inutile.

Le coût de la concurrence vient de la communication entre caches. Une ligne partagée en écriture doit être déplacée d'un cœur à l'autre ; deux variables indépendantes sur la même ligne créent du **false sharing**, et un compteur global incrémenté par tous les cœurs sérialise le trafic. Les **anneaux** (ring buffers) à producteur unique et consommateur unique sont populaires parce qu'ils transforment un partage coûteux en un échange de messages avec des indices atomiques, souvent alignés sur des lignes séparées.

Il faut aussi penser au **DMA** et aux périphériques : la NIC écrit dans des buffers mémoire sans passer par le CPU, ce qui nécessite des barrières et une gestion de propriété claire. Un verrou, un canal ou un anneau ne sont pas équivalents : le verrou protège un état, le canal transfère une responsabilité, l'anneau organise un flux. Le module aide à choisir le bon outil et à mesurer son coût réel : contention, latence de réveil, faux partage, migrations et réordonnancements.

## 8.1 Le modèle mémoire, du matériel au langage

Un compilateur peut réordonner des accès mémoire (tant que le comportement mono-thread est préservé), et le CPU peut exécuter des charges/stores dans un ordre différent de l'ordre du programme, en particulier sur x86 (où les stores peuvent être réordonnés avec des charges ultérieures : *store-load*). Les protocoles de cohérence garantissent qu'une fois qu'une écriture est visible, elle l'est pour tous les cœurs dans le même ordre par rapport à une même ligne, mais **pas** que deux écritures sur des lignes différentes arrivent dans l'ordre du programme pour un autre cœur.

Le mécanisme matériel qui rend cela possible est le couple de buffers de store/load et le modèle mémoire x86-TSO. Un cœur peut retirer une écriture du pipeline vers son *store buffer* sans attendre que la ligne soit en cache ; une lecture ultérieure sur la même adresse peut être satisfaite par le store buffer (*store-to-load forwarding*), mais une lecture sur une autre adresse peut passer devant le store en attente. C'est pourquoi deux écritures A puis B dans un thread peuvent être observées B puis A par un autre cœur sur x86. Une instruction `mfence` ou une opération atomique `lock` draine le store buffer et impose l'ordre ; un `release` compile généralement en une barrière qui empêche les stores suivants de passer avant, tandis qu'un `acquire` en x86 est souvent gratuit à l'exécution (le matériel ne réordonne pas les lectures entre elles) mais reste une barrière de compilation. Sur ARM, les deux peuvent nécessiter des instructions `dmb`/`ldar` explicites. Ce détail explique un piège courant : un code testé sur x86 avec des accès `relaxed` peut sembler correct pendant des années puis échouer sur ARM ou après une compilation différente, car le compilateur a réordonné les accès ou le matériel a un modèle plus faible. Il faut donc raisonner selon le modèle C++11 et non selon le comportement accidentel d'une architecture. Un exemple classique de réordonnancement est l'algorithme de Dekker ou les drapeaux d'initialisation : sans barrières, le compilateur peut hisser la lecture d'une donnée avant la vérification du drapeau. Les barrières `acquire`/`release` sur un couple de variables atomiques sont plus faciles à raisonner qu'un ensemble de `fences` dispersées, et coûtent moins cher qu'un `seq_cst` global qui sérialise toutes les opérations atomiques.

Le modèle mémoire C++11 (et C11) définit des **ordres** qui s'appuient sur des barrières matérielles et des contraintes de compilateur :

| Ordre | Effet | Usage |
|---|---|---|
| `memory_order_relaxed` | Aucune synchronisation ; seule l'atomicité est garantie | Compteurs, statistiques, indices dans un anneau avec barrières séparées |
| `memory_order_acquire` | Une charge voit les écritures `release` qui la précèdent ; interdit les réordonnancements suivants | Consommateur après lecture d'un drapeau/index |
| `memory_order_release` | Les écritures précédentes sont visibles avant cette écriture par un `acquire` correspondant | Producteur avant de publier une donnée |
| `memory_order_acq_rel` | Les deux | RMW dans un algorithme concurrent |
| `memory_order_seq_cst` | Ordre total cohérent entre toutes les opérations `seq_cst` | Valeur par défaut, plus coûteuse, souvent inutile |

**Le motif producteur-consommateur** : le producteur écrit les données (non atomiques), puis publie avec un **release store** sur un index ou un drapeau ; le consommateur fait un **acquire load** du drapeau, puis lit les données. Le `release`/`acquire` crée une relation *happens-before* : le consommateur est garanti de voir les données. Sans cela, le consommateur pourrait voir le drapeau avant les données, ou le compilateur pourrait déplacer la lecture avant la vérification.

```cpp
// Producteur
data = 42;
ready.store(true, std::memory_order_release);

// Consommateur
while (!ready.load(std::memory_order_acquire)) {}
assert(data == 42); // garanti
```

Sur x86, `release` est peu coûteux (les stores sont ordonnés), mais `acquire` empêche le réordonnancement du compilateur et des charges ; `seq_cst` peut nécessiter un `mfence` ou un `lock` selon l'opération. Sur ARM/PowerPC, les barrières sont plus coûteuses et explicites : le code portable doit utiliser les ordres C++ correctement, pas dépendre de x86.

### Mécanisme pas à pas : ce que garantit `release`/`acquire`

Reprenons le motif producteur-consommateur et suivons les événements dans l'ordre :

1. **Producteur : écriture des données.** `data = 42;` (non atomique) écrit dans le cache local, qui obtient la ligne en état **M** via un RFO si nécessaire. L'écriture n'est peut-être pas encore visible des autres cœurs (elle peut rester dans le store buffer ou la ligne n'est pas encore transférée).
2. **Producteur : publication.** `ready.store(true, memory_order_release)` garantit que *toutes* les écritures qui précèdent dans le thread producteur sont visibles avant (ou au plus tard avec) la publication de `ready`. Le compilateur ne peut pas déplacer `data = 42` après le store `release`, et le matériel ordonne le store `data` avant le store `ready` (sur x86, l'ordre des stores est déjà respecté, mais la contrainte compilateur reste indispensable).
3. **Consommateur : lecture du drapeau.** `ready.load(memory_order_acquire)` observe `true`. L'acquire garantit que toutes les écritures publiées par le `release` qui a rendu cette valeur visible sont **happens-before** la suite du thread consommateur : le compilateur ne peut pas déplacer `assert(data == 42)` avant la boucle, et le matériel ne peut pas servir une valeur ancienne de `data` après avoir vu `ready == true`.
4. **Consommateur : lecture des données.** `data` est lu avec la garantie de voir 42, même si `data` n'est pas atomique. La synchronisation porte sur la paire `release`/`acquire`, pas sur `data` elle-même.
5. **Ce que `relaxed` ne garantit pas.** Si le producteur utilisait `relaxed` pour `ready.store` et le consommateur `relaxed` pour `ready.load`, l'atomicité de `ready` serait préservée, mais rien n'empêcherait le compilateur de réordonner `data = 42` après la publication, ou le consommateur de lire `data` avant de voir `ready = true`. Le résultat serait un `assert` qui échoue de manière rare et difficile à reproduire.
6. **Pourquoi `seq_cst` coûte plus.** Un ordre `seq_cst` impose un ordre total cohérent entre *toutes* les opérations `seq_cst`, ce qui peut nécessiter un `mfence` ou une instruction `lock` et sérialiser des accès qui n'avaient pas besoin de l'être. Pour un drapeau unique producteur/consommateur, la paire `release`/`acquire` suffit et coûte moins cher.

**Exemple de coût.** Un `release`/`acquire` sur une ligne déjà dans le cache local coûte quelques cycles à quelques dizaines de cycles selon l'architecture ; le vrai coût apparaît quand la ligne `ready` ou les données doivent être transférées d'un cœur à l'autre : l'aller-retour de cohérence est de l'ordre de 50 à 200 ns intra-socket. Un `seq_cst` sur un compteur très partagé peut ajouter une sérialisation globale et faire chuter le débit. En HFT, on préfère donc des paires `release`/`acquire` sur des indices alignés et un découpage par cœur plutôt qu'un `seq_cst` global sur une structure commune.

**Erreur fréquente** : tester sur x86 et conclure que `relaxed` suffit, ou utiliser `volatile` comme barrière. Sur x86, le matériel ne réordonne pas les stores entre eux ni les lectures entre elles, ce qui masque certaines erreurs ; le compilateur, lui, peut toujours réordonner, et ARM/PowerPC exposent le problème. Un autre piège est de croire qu'un `std::atomic` rend automatiquement tout le reste de la structure atomique : il ne protège que l'objet atomique et les accès reliés par une relation happens-before correcte. **Lien HFT** : les anneaux SPSC, les drapeaux de configuration et les échanges NIC/application reposent tous sur ce contrat ; une erreur de barrière se manifeste par des messages corrompus ou perdus, pas par un crash immédiat.

**Barrières explicites** : `std::atomic_thread_fence(memory_order_acquire/release)` encadre un ensemble d'accès ; `std::atomic_signal_fence` n'est qu'une barrière compilateur. En C, `stdatomic.h` ou les builtins GCC (`__atomic_*`, `__sync_*`). Les barrières sont puissantes mais faciles à mal placer ; préférez les paires release/acquire sur des variables atomiques, plus faciles à raisonner.

**`volatile` n'est pas une primitive de concurrence** : il empêche certaines optimisations du compilateur (accès au matériel, signaux), mais n'offre ni atomicité ni ordonnancement entre threads. N'utilisez pas `volatile` pour un drapeau partagé entre threads ; utilisez `std::atomic` (ou le C équivalent).

## 8.2 Verrous, atomiques et files

- **Mutex** : simple à raisonner, mais un verrou contesté implique des changements de contexte ou de la famine ; en temps réel, un thread `SCHED_FIFO` qui bloque sur un mutex peut inverser les priorités (priority inversion) sans protocole d'héritage. `PTHREAD_PRIO_INHERIT` existe, mais le noyau doit supporter l'héritage ; le hot path doit éviter les verrous bloquants.
- **Spinlock** : attente active, adapté aux sections critiques très courtes sur des cœurs dédiés ; mais un spinlock partagé entre cœurs crée du trafic de cohérence (la ligne du verrou ping-pongue), et un thread préempté qui le détient bloque les autres. Les spinlocks avec backoff ou MCS/ticket réduisent la contention.
- **Atomiques** : `fetch_add`, `compare_exchange` ; un compteur atomique très sollicité par plusieurs cœurs devient un point chaud (cache line), même avec `relaxed`. Les opérations RMW (`lock xadd`, `lock cmpxchg`) coûtent plus que des charges/stores simples.
- **Files sans verrou** : une file **SPSC** (un producteur, un consommateur) est simple et efficace ; une file **MPMC** (multi-producteurs, multi-consommateurs) est beaucoup plus complexe (algorithme de type Vyukov, risques d'ABA, de mémoire réutilisée). Pour le HFT, on privilégie souvent des files SPSC par paire de threads, du sharding, ou un design où un seul thread possède l'état et les autres communiquent par messages.
- **Seqlock, RCU, hazard pointers** : techniques pour des lectures peu coûteuses et des écritures plus rares ; le modèle C++20/23 fournit `std::atomic_ref`, `std::atomic<std::shared_ptr>` (C++20) et des API de RCU (C++26/expérimentales). Pour le hot path, seqlock (version impaire pendant l'écriture, relire si impaire/change) est utile pour des snapshots de configuration lus souvent et écrits rarement.
- **Passage de messages** : au lieu de partager un état mutable, un thread propriétaire reçoit des messages par une file ; il n'y a pas de verrou sur l'état, mais il faut copier/déplacer les données ou transférer la propriété.

Derrière ces choix, le coût matériel d'une opération atomique dépend du nombre de cœurs qui touchent la même ligne. Un `lock xadd` ou un `lock cmpxchg` implique une opération atomique et une barrière ; quand un seul cœur travaille sur la ligne, il coûte quelques dizaines de cycles. Quand plusieurs cœurs contestent la ligne, chacun doit l'obtenir en exclusivité, ce qui déclenche des invalidations et des transferts à chaque tentative : le débit peut s'effondrer et la latence par opération augmenter d'un ordre de grandeur. Un mutex non contesté est très rapide, mais un mutex contesté implique un `futex` et un réveil de thread, avec un coût de plusieurs microsecondes et un risque d'inversion de priorité si un thread temps réel attend un thread non temps réel. Un spinlock a l'avantage d'éviter le réveil, mais si le détenteur est préempté, les autres cœurs tournent à vide en consommant de la cohérence ; sur SMT, le thread frère qui tourne sur le même cœur physique peut empêcher le détenteur de progresser. Un seqlock exploite le fait que les écritures sont rares : l'écrivain incrémente une version (impaire), écrit les données, puis incrémente à nouveau (paire) avec un `release` ; le lecteur lit la version, lit les données, puis relit la version avec un `acquire` et recommence si elle a changé ou est impaire. C'est sans verrou côté lecteur mais la lecture peut être répétée ; il faut que les données soient des types atomiques ou que les accès soient correctement protégés contre les accès concurrents et le déchirement. RCU va plus loin pour des structures lues très souvent et modifiées rarement : le lecteur entre dans une section critique sans verrou, l'écrivain publie une nouvelle version et attend une période de grâce avant de libérer l'ancienne, ce qui convient aux tables de configuration mais pas au hot path s'il faut allouer ou attendre.

**Principe de conception** : **un écrivain par donnée**. Si un seul thread modifie une structure, il n'y a pas de contention sur cette structure ; les autres la lisent par des messages ou des snapshots. Les compteurs par cœur (shardés) puis agrégés hors hot path sont souvent préférables à un compteur global atomique.

## 8.3 Anneau SPSC en pratique

Un anneau SPSC (single-producer, single-consumer) transmet des messages d'un cœur à un autre sans verrou. Éléments clés :

- **Capacité puissance de deux** : le modulo devient un masque (`idx & (cap - 1)`).
- **Indices monotones** (non masqués) ou masqués ; avec des indices monotones, la différence donne le nombre d'éléments.
- **`head` et `tail`** : le producteur écrit `head` (release), le consommateur lit `head` (acquire) et écrit `tail` (release), le producteur lit `tail` (acquire). Placez-les sur des lignes différentes (Module 3) pour éviter le false sharing.
- **Mémoire** : chaque côté ne touche que sa partie ; côté producteur, tous les accès `relaxed`, puis `head.store(n, release)`. Côté consommateur, `head.load(acquire)`, lecture, puis `tail.store(n, release)`.
- **Pas de dépassement** : le producteur vérifie `(head + 1) & mask != tail` ou calcule l'espace libre ; le consommateur vérifie `tail != head`. Une file pleine peut être un cas normal (backpressure) : le producteur décide d'attendre, d'abandonner le message ou de déclencher une alerte, selon la politique métier.
- **Sauts de séquence** : en HFT, certains messages ont un numéro de séquence (prix, ordre). Le consommateur doit détecter les trous, les doublons et gérer la resynchronisation (snapshot, retransmission). L'anneau transporte les messages, mais la cohérence applicative se gère au-dessus.
- **Warm-up** : au démarrage, faites tourner la file à vide ou avec des messages d'entraînement pour que les pages, le TLB, le code et les caches soient chauds. Attention à ne pas laisser traîner de données de test une fois le trading commencé.

Détaillons la sémantique des indices pour éviter les erreurs classiques. `head` est le prochain emplacement à écrire, `tail` le prochain emplacement à lire ; la différence `head - tail` est le nombre d'éléments présents, comprise entre 0 et N. Le producteur ne modifie que `head`, le consommateur ne modifie que `tail`. Le producteur lit `tail` avec `acquire` avant de vérifier la capacité : il voit ainsi les libérations du consommateur ; le consommateur lit `head` avec `acquire` pour voir les données publiées. Quand le producteur écrit `buf_[h & (N - 1)]` puis publie `head = h + 1` avec `release`, le `release` garantit que toutes les écritures précédentes dans le buffer sont visibles avant la nouvelle valeur de `head`. Le consommateur qui lit `head` avec `acquire` est donc assuré de voir les données entières. Inversement, quand il a fini de lire et publie `tail` avec `release`, le producteur sait que l'emplacement est libre. Si `head` et `tail` étaient sur la même ligne, chaque publication du producteur invaliderait le cache du consommateur et réciproquement, même si les deux variables sont logiquement indépendantes ; c'est pourquoi on les aligne sur des lignes distinctes. Attention à la distinction entre capacité N et places utilisables : dans l'implémentation ci-dessus, la file peut contenir jusqu'à N éléments car la condition de pleine utilise `h - t == N` et non un emplacement sentinelle. Une variante avec `head == tail` pour vide et `(head + 1) & mask == tail` pour plein limite la capacité à N - 1 ; choisissez la convention explicitement et testez les cas limites (file vide, file pleine, capacité 2, débordement après 2^64 messages). Le wrap des indices 64 bits est sûr tant que la différence reste inférieure à N, ce qui est le cas si la file ne dépasse jamais sa capacité.

Exemple simplifié (à adapter, avec vérification de capacité et types trivially copyable) :

```cpp
template <typename T, size_t N>
class SpscRing {
    static_assert((N & (N - 1)) == 0, "N must be power of two");
    struct alignas(64) Index { std::atomic<size_t> v{0}; };
    Index head_, tail_;
    std::array<T, N> buf_;

public:
    bool try_push(const T& x) {
        size_t h = head_.v.load(std::memory_order_relaxed);
        size_t t = tail_.v.load(std::memory_order_acquire);
        if (h - t == N) return false; // plein
        buf_[h & (N - 1)] = x;
        head_.v.store(h + 1, std::memory_order_release);
        return true;
    }
    bool try_pop(T& x) {
        size_t t = tail_.v.load(std::memory_order_relaxed);
        size_t h = head_.v.load(std::memory_order_acquire);
        if (t == h) return false; // vide
        x = buf_[t & (N - 1)];
        tail_.v.store(t + 1, std::memory_order_release);
        return true;
    }
};
```

**Lecture pas à pas de l'anneau SPSC.**

- `static_assert((N & (N - 1)) == 0, ...)` : impose une capacité puissance de deux. Le modulo devient un simple masque `idx & (N - 1)`, moins coûteux qu'une division et sans branche. Choisissez `N` en fonction de la rafale à absorber (voir TP) ; `1024` entrées de 8 octets occupent 8 Kio de données.
- `struct alignas(64) Index { std::atomic<size_t> v{0}; };` : chaque index atomique est placé sur sa propre ligne de 64 octets. Sans cela, `head_` et `tail_` partageraient probablement la même ligne : chaque publication du producteur invaliderait le cache du consommateur et réciproquement, créant du false sharing qui domine tout le coût de l'anneau. `alignas(64)` sur la structure décale son adresse sur une frontière de ligne ; vérifiez que le compilateur n'a pas de raison de réduire l'alignement.
- `std::array<T, N> buf_;` : stockage contigu des messages. Les écritures/lectures de `buf_` ne sont pas atomiques : c'est la relation `release`/`acquire` sur `head_`/`tail_` qui garantit qu'un emplacement écrit par le producteur est entièrement visible avant d'être lu. Le type `T` doit être trivialement copiable (POD) pour que la copie ne déclenche pas d'allocation ou de code caché ; un pointeur vers un buffer possédé par le producteur exige un mécanisme de retour de crédits.
- `try_push` : `size_t h = head_.v.load(relaxed)` lit la position d'écriture **du seul producteur** ; `relaxed` suffit car personne d'autre n'écrit `head_` et le producteur est le seul à lire sa propre valeur. `size_t t = tail_.v.load(acquire)` lit la position du consommateur avec `acquire` : le producteur doit voir les écritures du consommateur qui libèrent des emplacements. `if (h - t == N) return false;` teste le plein : `h - t` est le nombre d'éléments occupant l'anneau (0 à N) ; la différence fonctionne modulo `2^64` et reste correcte tant que `N` est petit devant `2^64`. `buf_[h & (N - 1)] = x;` écrit les données (non atomiques) dans l'emplacement réservé. `head_.v.store(h + 1, release)` publie l'écriture : le `release` garantit que l'écriture de `buf_` est visible avant que le consommateur ne voie le nouvel index.
- `try_pop` : `size_t t = tail_.v.load(relaxed)` lit la position de lecture **du seul consommateur** ; `size_t h = head_.v.load(acquire)` lit la publication du producteur et garantit que les données de `buf_` sont visibles. `if (t == h) return false;` teste le vide (produit vide). `x = buf_[t & (N - 1)];` copie le message ; si `T` est grand (plusieurs lignes), la copie elle-même coûte de la bande passante, d'où l'intérêt de messages compacts ou d'un transfert par pointeur géré. `tail_.v.store(t + 1, release)` libère l'emplacement et publie cette libération pour que le producteur puisse réutiliser la place.
- **Capacité et convention.** Ici la file peut contenir jusqu'à `N` éléments (`h - t == N` signifie plein) ; le vide est `t == h`. Une variante à emplacement sentinelle limite la capacité à `N - 1` (`(h + 1) & mask == t` pour plein). Choisissez une convention, documentez-la et testez les cas limites `N = 2`, file vide, file pleine, débordement après un très grand nombre de messages. Le masque `& (N - 1)` n'est valide que parce que `N` est une puissance de deux et que les indices sont non signés : une taille non puissance de deux donnerait des emplacements faux.
- **Pourquoi `relaxed` sur ses propres indices ?** Le producteur est le seul écrivain de `head_`, le consommateur le seul écrivain de `tail_`. Lire sa propre écriture avec `relaxed` ne nécessite pas de synchronisation avec un autre cœur ; la synchronisation nécessaire est portée par l'`acquire` sur l'index de l'autre côté. Remplacer tous les `relaxed` par `seq_cst` fonctionnerait mais ajouterait des barrières inutiles ; mettre `relaxed` partout casserait la visibilité des données.
- **Piège du wrap et de la taille.** Sur une machine 32 bits, `size_t` fait 32 bits et le wrap arrive après `2^32` messages ; sur x86-64, après `2^64`, ce qui est inatteignable à court terme. En pratique, le risque n'est pas le wrap lui-même mais le débordement logique si `N` est comparé en signé ou si la file dépasse sa capacité à cause d'une condition de plein mal écrite. Vérifiez avec un compteur de pertes et un test qui sature volontairement la file.

**Pièges** : ne pas copier un objet non trivially copyable de façon non synchronisée ; si `T` contient des pointeurs ou des `std::string`, la propriété et la durée de vie doivent être gérées (transfert de propriété, pool, `std::move` et destruction côté consommateur). Un anneau de descripteurs vers des buffers possédés par le producteur exige que le consommateur signale quand il a fini (ring de retour ou compteur de crédits). Attention aux tailles : si `size_t` est 64 bits, la différence `head - tail` fonctionne modulo 2^64, théoriquement sujet au wrap après 2^64 messages — négligeable en pratique mais à connaître.

## 8.4 Latence et débit de communication entre cœurs

Quand un cœur écrit une ligne et qu'un autre la lit, le transfert se fait par la hiérarchie de cohérence (L1/L2/LLC, interconnect) : la latence est de l'ordre de **quelques dizaines à quelques centaines de nanosecondes** selon les sockets et l'état (M vers S, propriété). Les lignes partagées en écriture créent du trafic et des invalidations ; les échanges doivent être **groupés** (batch) plutôt que d'écrire un champ à la fois sur une ligne partagée.

**Mesurer un aller-retour** : un ping-pong entre deux cœurs (chaque côté incrémente un compteur ou un indice et attend l'autre) donne la latence d'un aller-retour. Pour un aller simple, on peut utiliser des horodatages TSC synchronisés (vérifier la synchronisation et la stabilité du TSC, Module 1) ; attention aux décalages et aux migrations. Pour un flux de messages, mesurez la **latence de bout en bout** (de l'arrivée à la sortie) et le **débit** (messages/s), avec des tailles de lots variées. Le ping-pong mesure le coût de la communication, pas la performance du système complet.

Le ping-pong mérite un ordre de grandeur pour interpréter les résultats. Sur deux cœurs d'un même socket partageant la LLC, un aller-retour classique se situe souvent entre 100 et 200 ns, soit 50 à 100 ns par sens ; sur deux sockets, il peut monter à 200 à 400 ns ou plus. Ce coût comprend la propagation de la requête de cohérence, l'accès à la ligne chez le propriétaire, le transfert et la mise à jour des états MESI. Il ne comprend ni le traitement applicatif, ni le réveil d'un thread endormi, ni la copie des données si elles dépassent une ligne. Un flux de messages de 64 octets par élément avec un batch de 8 publie un seul index pour 512 octets de données : le coût de cohérence est amorti sur huit messages, mais le premier message du lot attend que les huit soient prêts, ce qui ajoute jusqu'à sept périodes de production à sa latence. Un batch trop grand réduit le débit de cohérence mais augmente la latence de queue ; un batch trop petit multiplie les transferts de ligne et sature l'interconnexion. Pour un ping-pong, chaque côté doit éviter de tourner sur le même cœur physique SMT que l'autre et doit être épinglé ; sinon le résultat mesure la contention de ressources partagées et non la latence de cohérence. Enfin, les TSC de deux sockets peuvent avoir un décalage ou une dérive ; ne mesurez pas un aller simple par différence de TSC entre sockets sans vérifier la synchronisation, préférez un aller-retour ou des timestamps matériels.

**Cache injection / transfert** : le producteur peut écrire directement dans des buffers que le consommateur va lire ; le matériel transfère la ligne au consommateur (snoop) plutôt que de passer par la DRAM. C'est un avantage du partage de cache par rapport à une communication via DRAM. Attention au contraire à ne pas créer de partage d'écriture involontaire.

**Alignment, batching, polling** : groupez les messages dans une ligne ou quelques lignes, publiez un seul index, évitez les structures à moitié écrites. Le consommateur qui poll voit la mise à jour plus vite qu'un consommateur réveillé par IRQ (Module 6). Le polling consomme un cœur ; le batch augmente la latence du premier message mais réduit le coût par message.

**Interconnexions et sockets** : sur un système multi-sockets, la communication inter-sockets passe par l'interconnexion (UPI/Infinity Fabric), plus lente que la communication intra-socket. Placez les producteurs et consommateurs d'un flux critique sur le **même socket**, idéalement sur le même CCD/LLC. Les files réseau, les journaux et les autres consommateurs peuvent être ailleurs.

**`mlock`, `madvise`, placement** : verrouillez les buffers partagés et placez-les sur le bon nœud ; un anneau alloué sur le nœud du producteur mais lu par un consommateur distant paie le coût NUMA à chaque échange. Pour un anneau entre deux cœurs du même socket, la donnée est dans la LLC partagée.

## 8.5 TP associé — Mesurer un anneau SPSC

**Objectif** : implémenter un anneau SPSC, mesurer la latence et le débit entre deux cœurs, et observer l'effet du batch, de la taille et du placement.

**But des étapes.** L'étape 1 vérifie que l'anneau est **correct** (ordre des messages, pas de perte) et mesure le débit de référence sur deux cœurs physiques distincts ; une mesure de latence sur un anneau incorrect n'a aucune valeur. L'étape 2 fait varier taille et batch pour montrer le compromis entre absorption des rafales, latence du premier message et débit de cohérence : un grand anneau absorbe mieux les pics, un petit batch publie plus vite, un grand batch amortit les transferts de ligne. L'étape 3 déplace le consommateur sur l'autre socket et compare : la communication inter-sockets est plus lente et `perf c2c` révèle les transferts de ligne (`HITM`) éventuels. L'étape 4 retire ou remet l'alignement pour observer le false sharing sur les indices ; c'est la démonstration la plus directe du rôle de `alignas(64)`. À chaque étape, séparez la mesure de **débit** (en continu) de la mesure de **latence** (p50/p99), car un bon débit peut coexister avec une mauvaise queue.

**Étape 1** : implémentez `SpscRing<uint64_t, 1024>` avec `head`/`tail` alignés. Épinglez le producteur sur CPU 4 et le consommateur sur CPU 6 (deux cœurs physiques, pas frères SMT). Faites tourner le producteur qui pousse des messages horodatés et le consommateur qui les consomme et mesure la latence ; le producteur attend que la file ait de l'espace (ou abandonne et compte les pertes). Mesurez p50/p99/p99.9 et le débit.

**Étape 2** : faites varier la taille de l'anneau (64, 1024, 65536) et le mode : message par message ou lots de 8/32. Expliquez l'effet sur la latence et le débit.

Quand vous agrandissez l'anneau, la latence d'un message qui arrive alors que la file est vide ne change pas, mais la probabilité de rencontrer une file pleine diminue : le producteur peut absorber une rafale sans attendre ni rejeter, au prix d'un temps de séjour moyen plus élevé si la file se remplit. À l'inverse, un anneau petit exerce une contre-pression rapide et garde les messages récents, mais il peut faire perdre des données ou bloquer le producteur pendant que le consommateur traite. Avec un batch de 8, le producteur écrit huit messages puis publie un seul index : le débit de transfert de ligne augmente, mais le consommateur attend le huitième avant de publier son propre `tail`, ce qui ajoute une latence en charge faible. Mesurez les deux régimes séparément : débit maximal en continu et latence p50/p99 à charge faible et moyenne. Le même anneau peut être excellent en débit et médiocre en latence de queue ; la bonne taille dépend de la rafale à absorber et du budget de latence du consommateur, pas d'une règle universelle.

**Étape 3** : déplacez le consommateur sur l'autre socket (si disponible) et comparez. Vérifiez `perf c2c` : y a-t-il du `HITM` inattendu sur les lignes de données ou d'index ?

**Étape 4** : ajoutez un `alignas(64)` sur `head_` et `tail_` si ce n'est pas déjà fait ; retirez-le et comparez. Ajoutez un compteur de pertes et vérifiez qu'il reste nul en régime nominal.

**Critères de réussite** : vous obtenez une file sans verrou fonctionnelle, comprenez pourquoi `release`/`acquire` sont nécessaires, savez expliquer l'effet du batch et du placement, et savez détecter un partage involontaire.

### Programme complet prêt à copier

Ce programme implémente l'anneau SPSC, épingle producteur et consommateur sur deux cœurs (4 et 6 par défaut, à adapter) et vérifie l'ordre des 20 millions de messages pendant qu'il mesure le débit.

```cpp
#include <array>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <pthread.h>
#include <sched.h>
#include <thread>

template <typename T, size_t N>
class SpscRing {
    static_assert((N & (N - 1)) == 0, "N doit être une puissance de deux");
    struct alignas(64) Index { std::atomic<size_t> v{0}; };
    Index head_, tail_;
    std::array<T, N> buf_;

public:
    bool try_push(const T& x) {
        size_t h = head_.v.load(std::memory_order_relaxed);
        size_t t = tail_.v.load(std::memory_order_acquire);
        if (h - t == N) return false;
        buf_[h & (N - 1)] = x;
        head_.v.store(h + 1, std::memory_order_release);
        return true;
    }
    bool try_pop(T& x) {
        size_t t = tail_.v.load(std::memory_order_relaxed);
        size_t h = head_.v.load(std::memory_order_acquire);
        if (t == h) return false;
        x = buf_[t & (N - 1)];
        tail_.v.store(t + 1, std::memory_order_release);
        return true;
    }
};

static void pin(int cpu) {
    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(cpu, &set);
    if (pthread_setaffinity_np(pthread_self(), sizeof(set), &set) != 0)
        std::perror("affinité");
}

int main(int argc, char **argv) {
    int cpu_prod = argc > 1 ? std::atoi(argv[1]) : 4;
    int cpu_cons = argc > 2 ? std::atoi(argv[2]) : 6;
    constexpr uint64_t total = 20000000ULL;
    SpscRing<uint64_t, 1024> q;
    uint64_t recu = 0;
    bool ordre_ok = true;

    auto t0 = std::chrono::steady_clock::now();
    std::thread prod([&] {
        pin(cpu_prod);
        for (uint64_t i = 0; i < total; i++)
            while (!q.try_push(i)) {}
    });
    std::thread cons([&] {
        pin(cpu_cons);
        uint64_t v = 0;
        while (recu < total) {
            if (q.try_pop(v)) {
                if (v != recu) ordre_ok = false;
                recu++;
            }
        }
    });
    prod.join();
    cons.join();
    double s = std::chrono::duration<double>(
        std::chrono::steady_clock::now() - t0).count();
    std::printf("messages=%llu duree=%.3f s debit=%.1f Mmsg/s ordre=%s\n",
                (unsigned long long)total, s, total / s / 1e6,
                ordre_ok ? "ok" : "ERREUR");
    return 0;
}
```

Compilez et exécutez sur deux cœurs physiques distincts :

```bash
g++ -O2 -std=c++20 -pthread -Wall -Wextra -o /tmp/spsc_bench /tmp/spsc_bench.cpp
/tmp/spsc_bench 4 6
/tmp/spsc_bench 4 6
perf c2c record -F 1000 -- taskset -c 4,6 /tmp/spsc_bench 4 6
perf c2c report --stdio
```

Vérifiez d'abord que `ordre=ok` et que le débit est stable sur plusieurs exécutions. Si `perf c2c` montre des `HITM` sur les lignes de données, vérifiez que la charge utile est bien copiée avant la publication de `head_` et que `head_`/`tail_` ne partagent pas une ligne. Pour ajouter la latence p50/p99, horodatez chaque message avec un TSC synchronisé ou mesurez un ping-pong séparé ; ne mélangez pas la mesure de débit et la mesure de latence dans la même boucle.

### Lecture pas à pas du programme et des commandes

**Le programme `spsc_bench.cpp`.**

- `SpscRing<uint64_t, 1024> q;` : la capacité 1024 est une puissance de deux ; `q` est construit avant les threads, donc déjà alloué (pas d'allocation dans le hot path). Le tableau `buf_` et les deux indices tiennent dans quelques pages qui seront touchées par le producteur et le consommateur : idéalement, faites un warm-up (pousser/consommer quelques messages) avant de chronométrer, surtout pour la mesure de latence.
- `constexpr uint64_t total = 20000000ULL;` : volume total suffisant pour dépasser le coût de création des threads et stabiliser le débit. Pour un test de latence, ce volume est trop grand pour stocker chaque échantillon ; utilisez un histogramme ou un échantillonnage.
- `pin(cpu_prod)` / `pin(cpu_cons)` : `pthread_setaffinity_np` épingle chaque thread sur son CPU. Vérifiez que 4 et 6 sont **deux cœurs physiques distincts** et pas deux threads SMT du même cœur : dans `lscpu -e`, regardez la colonne `CORE` ; si les deux CPU partagent le même `CORE`, vous mesurez la contention SMT, pas la communication entre cœurs. Adaptez aussi les CPU à votre topologie NUMA : deux CPU du même socket/CCD coûtent moins cher qu'un aller-retour inter-sockets.
- `while (!q.try_push(i)) {}` : le producteur tourne à vide jusqu'à ce qu'une place se libère. C'est un **busy-wait** (backpressure) : il consomme 100 % de son cœur et garde le message prêt à être publié. En production, il faut choisir entre attendre, abandonner le message ou alerter ; ici, l'attente garantit qu'aucun message n'est perdu et que l'ordre est vérifiable. Si le consommateur est trop lent, le producteur passe son temps à relire `tail_` (forte pression sur la ligne de `tail_`) : la mesure de débit est alors limitée par le consommateur, ce qui est le comportement voulu pour un test de débit soutenu.
- `if (q.try_pop(v)) { if (v != recu) ordre_ok = false; recu++; }` : le consommateur vérifie que les valeurs arrivent dans l'ordre 0, 1, 2, … jusqu'à `total`. Une seule valeur hors ordre met `ordre_ok` à `false` ; le test ne s'arrête pas immédiatement pour laisser le benchmark finir et afficher le résultat. En cas d'erreur, cherchez d'abord un problème de barrière (`release`/`acquire`), puis une course sur `recu` (ici mono-consommateur donc sans danger) ou un dépassement de capacité.
- `std::chrono::steady_clock::now()` autour des threads : le débit affiché inclut la création et la destruction des threads. Sur 20 millions de messages, ce coût est négligeable ; pour de petits volumes, il fausserait complètement le chiffre. Le chronomètre partagé ne mesure pas la latence par message ; il ne sert qu'au débit global.
- `printf("messages=... duree=... debit=... Mmsg/s ordre=%s")` : lisez d'abord `ordre=ok`, puis le débit. Un débit très élevé avec `ordre=ERREUR` ne signifie rien : c'est un bug de synchronisation, pas une performance. Un débit qui varie beaucoup entre deux exécutions identiques signale du bruit (migrations, fréquence, co-tenants, SMT) ou une contention sur les lignes.

**Lire les commandes.**

- `g++ -O2 -std=c++20 -pthread -Wall -Wextra ...` : `-pthread` est nécessaire pour les threads et la mémoire atomique sur certaines plateformes ; `-O2` optimise sans supprimer les accès atomiques (le compilateur ne peut pas les éliminer à cause de leur sémantique). Vérifiez les avertissements : un `static_assert` ou un type non trivially copyable doit être corrigé avant de mesurer.
- `/tmp/spsc_bench 4 6` exécuté deux fois : comparez la stabilité du débit et l'ordre. Pour un test plus sérieux, faites 5 à 10 runs en alternant les tailles/batches et notez la médiane et l'étendue, pas un seul chiffre.
- `perf c2c record -F 1000 -- taskset -c 4,6 /tmp/spsc_bench 4 6` puis `perf c2c report --stdio` : `-F 1000` fixe la fréquence d'échantillonnage (1000 Hz) ; `taskset -c 4,6` restreint le processus aux deux CPU concernés (le programme les épingle déjà, mais cela évite qu'un thread de démarrage parte ailleurs). Dans le rapport, cherchez les lignes de cache avec beaucoup de `HITM` (cache-to-cache modified transfers) : des `HITM` sur `head_`/`tail_` sont normaux (ce sont les points de synchronisation) ; des `HITM` massifs sur `buf_` ou sur une ligne partagée par plusieurs champs signalent un partage involontaire. Si `perf c2c` n'est pas disponible ou échoue en VM, utilisez `perf stat` et comparez les débits avec/sans alignement.
- Pour mesurer la latence en plus du débit : horodatez chaque message avec `rdtscp` ou `clock_gettime` avant `try_push` et après `try_pop`, stockez les échantillons dans un tableau pré-alloué ou un histogramme, puis calculez p50/p99/p99.9. Attention au coût de l'horodatage (~20-30 cycles) et à la synchronisation des TSC entre cœurs ; pour un aller simple, préférez un ping-pong ou des timestamps matériels. Séparer la boucle de débit et la boucle de latence évite que l'instrumentation ne modifie le phénomène mesuré.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Messages perdus/dupliqués | Indices mal ordonnés, course, file pleine non gérée | Revoir `acquire`/`release`, vérifier la capacité, compter les pertes |
| Latence très élevée ou variable | Cœurs distants NUMA, SMT, IRQ, thread préempté | Cœurs même socket, pas SMT, isoler, épingler, priorité |
| `perf c2c` montre HITM sur index | `head`/`tail` sur la même ligne, écritures fréquentes | Aligner sur 64 octets, séparer les deux indices |
| Le compilateur supprime des accès | Utilisation de `volatile` ou absence d'atomic | `std::atomic`, ordres corrects, `asm volatile` pour les benchmarks |
| Débit plafonné par les sauts de branche | Trop de tests par message, pas de batch | Grouper, prévoir un chemin rapide, réduire les branches |
| Latence d'aller-retour incohérente | TSC non synchronisé, migrations, mesures non appariées | Synchroniser/valider TSC, épingler, mesurer des distributions |

## 8.6 Vérifiez votre compréhension

1. Pourquoi un `release`/`acquire` est-il nécessaire entre l'écriture des données et la publication d'un index ?
2. Pourquoi `volatile` ne suffit-il pas pour un drapeau partagé entre threads ?
3. Pourquoi un anneau MPSC est-il plus difficile qu'un SPSC, et comment éviter cette complexité en HFT ?
4. Pourquoi un compteur atomique global peut-il devenir un goulot d'étranglement, et quelle est l'alternative ?
5. Pourquoi `head` et `tail` doivent-ils être sur des lignes différentes ?
6. Que mesure un ping-pong entre cœurs, et que ne mesure-t-il pas ?

**Éléments de réponse**

1. Parce que sans relation happens-before, le consommateur pourrait voir l'index avant que les données ne soient visibles, ou le compilateur/CPU pourrait réordonner les accès
    - `release` publie les écritures précédentes, `acquire` garantit que le consommateur les voit après avoir lu l'index.

2. Parce que `volatile` ne garantit ni atomicité, ni ordonnancement entre threads, ni synchronisation :
    - Il ne fait qu'empêcher certaines optimisations.
    - Il faut `std::atomic` (ou équivalent) avec des ordres adaptés.

3. Parce que plusieurs producteurs doivent se coordonner pour réserver des emplacements sans se marcher dessus (CAS, ABA, mémoire réutilisée), ce qui ajoute de la contention et de la complexité
    - En HFT, on préfère des files SPSC par paire de threads, du sharding ou un unique propriétaire de l'état.

4. Parce que tous les cœurs écrivent la même ligne de cache, ce qui provoque des invalidations et des transferts à chaque incrément :
    - On utilise des compteurs par cœur (shardés) agrégés hors du hot path.

5. Parce que le producteur écrit `head` et le consommateur écrit `tail` :
    - Sur la même ligne, chaque écriture invalide la ligne chez l'autre, créant du false sharing et des ralentissements.

6. Il mesure le coût d'un aller-retour de communication et de cohérence entre deux cœurs :
    - Il ne mesure pas la latence applicative de bout en bout, le débit, ni le coût du traitement des messages.


> **À retenir**
> - **Un écrivain par donnée**, et des messages plutôt que des états partagés mutables.
> - **`release`/`acquire`** pour publier et consommer ; `relaxed` pour les indices internes quand les barrières sont correctement placées.
> - **SPSC** est le choix sûr pour une communication point à point ; alignez les indices, évitez le false sharing.
> - **Batch, même socket, cœurs dédiés** ; mesurez les distributions de latence et le débit, pas seulement la moyenne.

# Module 9 — Mesure, profilage et chasse aux latences

> **Objectifs**
>
> - Construire un plan de mesure crédible : unité de mesure, charge représentative, métriques, garde-fous d'expérimentation.
> - Choisir le bon outil selon la question : `perf stat`, `perf record`, `perf c2c`, `bpftrace`, `ftrace`, `strace`, `valgrind`, compteurs matériels, instrumentation applicative.
> - Éviter les biais : ordonnancement des benchmarks, fréquence, cache froid, warm-up, coordonnées manquantes, bruit système, mesures qui changent le système.
> - Diagnostiquer un chemin critique par élimination : réseau → noyau → ordonnanceur → application → mémoire → sortie.
> - Automatiser la collecte et la comparaison, et documenter les résultats.
> - Réaliser une investigation guidée sur un système qui « a des pics ».

**Durée** : 5 h · **Prérequis** : Modules 1-8.

## 9.0 Comprendre les concepts

Mesurer un système, c'est observer un système qui continue de fonctionner : l'instrumentation elle-même consomme des cycles, remplit des caches, prend des verrous ou déclenche des interruptions. Deux stratégies se complètent : le **comptage** (PMU) donne des totaux matériels précis avec peu de perturbation, tandis que l'**échantillonnage** et le **tracing** reconstituent où le temps passe, au prix d'un surcoût et d'une résolution limités. Le bon outil dépend de la question : « combien de cache misses ? », « quelle fonction est chaude ? », « quel événement a précédé ce pic ? ».

L'approche **top-down** (`perf stat --topdown`) classe les cycles en travail utile, mauvaise spéculation, front-end et back-end/mémoire. Elle oriente la recherche avant de descendre dans le code. Les tracepoints, `bpftrace`, `perf record` et les temporisations applicatives donnent ensuite la chronologie. Il faut toujours se demander si la mesure perturbe ce qu'elle mesure : un timer par événement peut coûter plus cher que l'événement ; un log synchrone déplace la queue qu'on cherche à observer.

La méthodologie compte autant que l'outil : définir la question et la métrique, établir une **baseline** sur une charge représentative, ne changer qu'une variable, répéter, comparer les distributions et conserver les conditions de mesure (versions, fréquence, mitigations, topologie). Attention au **coordinated omission** et aux benchmarks en boucle fermée qui sous-estiment les pauses. Enfin, corréler plusieurs sources (PMU, traces, compteurs réseau, journaux) vaut mieux qu'un chiffre unique : une latence élevée est un symptôme, pas une cause.

## 9.1 Ce qu'on mesure et comment le mesurer

Avant d'ouvrir un profileur, clarifiez la question :

- **Latence** : temps d'un événement de bout en bout (arrivée du paquet → ordre émis), en distribution (p50, p99, p99.9, p99.99, max) et pas seulement en moyenne. La queue est ce qui compte pour un système HFT : une moyenne excellente avec des pics à 10 ms est un problème.
- **Débit** : événements/seconde, messages/seconde, ticks traités ; attention aux unités (pps, Mpps, Mbps, ordres/s).
- **Utilisation** : CPU (par cœur), cycles, instructions, misses, bande passante mémoire, occupation des files, pauses.
- **Stabilité** : variance, dérive dans le temps, comportement sous charge soutenue, sous rafale, à froid/chaud, avec/sans autres services.
- **Coût** : énergie/consommation si pertinent, mais rarement prioritaire pour un HFT dédié.

Une mesure fiable repose sur :

1. **Une charge représentative** : tailles de messages, taux, rafales, mix d'ordres, positions, périodes de calme et de stress. Un benchmark synthétique qui ne reproduit que le cas moyen ne révèle pas les pics.
2. **Une horloge adaptée** : `clock_gettime(CLOCK_MONOTONIC_RAW)` ou TSC validé pour les durées fines ; comprendre la résolution, la stabilité et le coût de l'horodatage. Éviter `gettimeofday` (non monotone, peut reculer) et les appels système dans le hot path.
3. **Un échantillonnage honnête** : gérer la *coordinated omission* (Module 1), enregistrer les latences des événements manqués ou retardés, ne pas mesurer uniquement les événements traités à temps.
4. **Une répétition et une randomisation** : alterner les variantes (A/B/B/A) pour éviter les dérives de fréquence/thermique/cache ; plusieurs runs ; intervalles de confiance ou au moins médiane et dispersion.
5. **Un contrôle des facteurs** : affinité, fréquence, turbo, C-states, SMT, IRQ, autres processus, THP, NUMA. Documentez ce qui est contrôlé et ce qui ne l'est pas.
6. **Un impact mesuré** : l'instrumentation elle-même ajoute du coût (horodatage, stockage, syscalls, trace). Mesurez le surcoût sur un banc étalon et désactivez l'instrumentation lourde en production, ou utilisez un échantillonnage léger et des compteurs agrégés.

Un plan de mesure solide ressemble à un protocole expérimental. On formule d'abord une hypothèse quantitative : « le remplacement de la recherche linéaire par une table de hachage doit réduire le p99 de 40 µs à 10 µs sur la charge nominale ». On définit ensuite l'unité expérimentale (un événement de bout en bout, une requête, une rafale), la grandeur mesurée (latence corrigée de la coordinated omission), la population (quelle proportion de la journée ou de la charge) et la procédure (nombre de runs, ordre, durée). Un point souvent oublié est que la métrique globale mélange des régimes : une moyenne sur une journée inclut des heures calmes et des ouvertures de marché où la charge et la latence ne sont pas comparables. Segmentez par régime de charge ou de volatilité, ou mesurez sur une charge synthétique contrôlée qui reproduit chaque régime. Deuxième point : la comparaison de deux moyennes sans estimation de la variabilité conduit à des conclusions fragiles. Si un run A donne un p99 de 12 µs et un run B 10 µs, mais que la variabilité inter-runs du même binaire est de ±4 µs, la différence n'est pas démontrée. Alterner A/B/B/A, répéter au moins cinq fois et rapporter la médiane et l'étendue des runs, ou un intervalle de confiance bootstrap sur les percentiles, est un minimum. Troisième point : changer un seul facteur à la fois. Si vous modifiez à la fois le compilateur, la taille des buffers et le nombre de threads, aucune amélioration ne peut être attribuée à un levier ; vous pouvez seulement dire que la combinaison change le résultat, ce qui est insuffisant pour guider la suite.

**Erreurs classiques** :

- **Optimiser une moyenne** : améliorer un chemin moyen en dégradant la queue est souvent une mauvaise affaire.
- **Benchmark contaminé** : compilateur qui supprime du travail, boucle trop courte (warm-up), cache chaud/froid, branche parfaitement prédite, données trop petites.
- **Mesures non comparables** : changer deux paramètres à la fois, fréquence qui varie, charge de fond, version du compilateur/noyau.
- **Observer sans agir** : un profileur qui collecte énormément de données ralentit le système et crée des pics qu'il mesure.
- **Confondre corrélation et causalité** : un `LLC-load-misses` élevé n'est pas la cause ; il faut relier au code et au comportement.

## 9.2 Boîte à outils

### Compteurs matériels et `perf stat`

`perf stat` donne des compteurs agrégés sur un processus ou un système : cycles, instructions, IPC, branches, cache misses, TLB misses, page faults, context switches, migrations, fréquence relative. Sélectionnez les événements selon la question :

```bash
perf stat -e cycles,instructions,branches,branch-misses,\
cache-references,cache-misses,L1-dcache-loads,L1-dcache-load-misses,\
LLC-loads,LLC-load-misses,dTLB-loads,dTLB-load-misses,\
context-switches,cpu-migrations,page-faults \
taskset -c 4 ./app

perf stat -e '{cycles,instructions}:S' ...  # mode système si pertinent
```

**Interprétation** : IPC bas, beaucoup de cache misses et branchements imprévisibles → optimiser les données/le contrôle. Beaucoup de branches prises mal prédites → simplifier les chemins, utiliser des tables, réduire les conditions. Beaucoup de context switches → contention CPU, I/O, scheduling. `page-faults` non nul après le warm-up → allocation paresseuse, `mmap` non pré-touché, THP. `cpu-migrations` → affinité insuffisante. Attention aux événements qui ont un coût de multiplexage quand trop nombreux ; vérifiez `perf stat -v` et le pourcentage de temps mesuré.

Le mécanisme de multiplexage explique cette dernière mise en garde. Un CPU expose un nombre limité de compteurs matériels programmables simultanément (souvent 4 à 8 selon l'architecture) ; si vous demandez plus d'événements que de compteurs disponibles, le noyau et le matériel font tourner les groupes par tranches de temps et extrapolent. `perf stat` affiche alors `N events not counted` ou un pourcentage de temps actif inférieur à 100 %, et les valeurs deviennent des estimations sujettes à erreur, surtout pour des événements rares. Préférez peu d'événements bien choisis, ou regroupez ceux qui doivent être corrélés dans un même groupe (`{...}`) pour qu'ils soient mesurés ensemble. Un autre piège est la *skid* : un échantillon d'événement matériel est attribué à l'instruction qui suit de quelques instructions celle qui a réellement causé l'événement, car l'interruption arrive avec un délai ; avec `perf record`, les adresses chaudes peuvent être décalées de quelques instructions, et la source exacte doit être confirmée par `perf annotate`. Pour les cache misses et branches, les mécanismes *PEBS* (Intel) ou IBS (AMD) réduisent cette imprécision en enregistrant l'état au moment de l'événement, mais ils ne sont pas toujours disponibles en VM. Enfin, les événements génériques (`cycles`, `instructions`, `cache-misses`) peuvent avoir une définition différente selon la génération ; les événements natifs (`perf list`) sont plus précis mais non portables. Documentez toujours les noms exacts des événements, la version de `perf` et le CPU.

### `perf record`/`perf report` et `perf top`

Le profilage par échantillonnage :

```bash
perf record -F 999 -g --call-graph dwarf -- taskset -c 4 ./app
perf report --stdio --percent-limit 1
perf annotate --symbol=hot_function --stdio
perf top -C 4
```

`-F 999` évite les fréquences synchronisées avec des motifs périodiques ; `--call-graph dwarf` donne des piles complètes mais coûte plus cher que `frame-pointer` (compilez avec `-fno-omit-frame-pointer` si acceptable) ou LBR. `perf record` enregistre des échantillons ; les fonctions courtes et rares peuvent être sous-représentées, et les optimisations (`-O2`, inlining) brouillent l'attribution. Pour un hot path, combinez `perf record` avec la lecture du code et les compteurs.

Le choix de la fréquence d'échantillonnage est un compromis entre résolution et perturbation. À 999 Hz sur un processus qui traite 100 000 événements par seconde, un événement a environ 1 % de chance d'être échantillonné ; une fonction qui prend 5 % du temps sera vue environ 50 fois par seconde, ce qui suffit pour un profil, mais une fonction qui ne s'exécute que pendant une rafale de 10 ms peut être manquée ou surreprésentée selon la phase. Monter à 10 000 Hz augmente la probabilité de capturer les pics mais multiplie le coût des échantillons, des piles et des écritures ; le profil peut alors modifier le comportement mesuré, surtout avec `--call-graph dwarf` qui collecte beaucoup de données. Utilisez `perf record -g -F 999` pour un premier diagnostic, puis ciblez une fonction ou un intervalle avec `--start`/`--stop`, `perf probe` ou des tracepoints. Pour les piles, la méthode `dwarf` déroule la pile à partir des informations de débogage et fonctionne même sans frame pointer, au prix d'un volume important ; `fp` est plus rapide mais nécessite le frame pointer ; `lbr` (Last Branch Record) utilise un petit buffer matériel de branches récentes, très léger mais de profondeur limitée. Vérifiez dans `perf report` que le pourcentage de symboles inconnus n'est pas trop élevé : des symboles manquants signalent des binaires sans symbols, des JIT ou des modules noyau non résolus.

`perf annotate` permet de voir les instructions et les sources (si compilé avec `-g`) ; utile pour repérer une division, un accès mémoire non prévu ou une branche mal prédite. Pour les bibliothèques et le noyau, installez les debug symbols (`debuginfod`, `linux-image-*-dbgsym`).

### `perf c2c` et `perf mem`

`perf c2c` met en évidence les lignes partagées et les accès `HITM` (false sharing). `perf mem record`/`perf mem report` donne les accès mémoire (charges/stores) par adresse et par symbole, utile pour trouver les accès perdus. Ces outils dépendent du CPU et du noyau.

### `ftrace`, `bpftrace`, eBPF, `strace`

- **`ftrace`/`trace-cmd`** : événements noyau (scheduling, IRQ, softirq, syscalls, timer), sans recompilation ; idéal pour comprendre une perturbation.
- **`bpftrace`** : scripts eBPF pour mesurer des latences ciblées (temps passé dans un appel système, entre deux événements, nombre d'invocations), avec un surcoût faible si le script est bien écrit ; nécessite des privilèges et un noyau compatible.
- **`strace`** : liste les appels système ; très utile pour détecter des appels inattendus dans le hot path (allocation, I/O, `mmap`, `futex`), mais très coûteux ; à utiliser avec `-c` (résumé) ou `-f` sur une courte durée, pas en permanence.
- **`ltrace`**, wrappers malloc : pour les appels de bibliothèque et les allocations.
- **`bpftrace`/`perf trace` en production** : limitez la fréquence et la taille des buffers ; préférez les agrégations dans le noyau (histogrammes) plutôt que l'envoi de chaque événement en espace utilisateur.

Pour choisir entre ces outils, pensez à ce que chacun coûte par événement. `strace` arrête le processus à chaque appel système (ptrace), copie les arguments et les résultats vers le traceur, puis reprend : un millier d'appels par seconde peut suffire à dégrader un service, et le profil temporel est fortement biaisé vers les syscalls qu'il observe. Il reste irremplaçable pour découvrir *quels* syscalls un code fait, surtout avec `strace -c` qui agrège les compteurs et les temps, ou `-e trace=...` pour filtrer. `bpftrace` compile un programme eBPF attaché à un tracepoint ou kprobe ; le programme tourne dans le noyau et n'agrandit pas le chemin si l'agrégation se fait dans une map (histogramme, compteur), mais chaque événement attaché a un coût d'exécution et une sonde sur une fonction très chaude (par exemple `sched_switch` ou une fonction appelée 100 000 fois par seconde) peut introduire des microsecondes. Préférez les tracepoints stables aux kprobes sur des fonctions internes du noyau, qui peuvent changer entre versions. `ftrace` est très léger quand on active peu d'événements, mais le buffer circulaire par cœur et la conversion en texte au report peuvent produire des volumes importants ; limitez la durée et filtrez par PID ou par CPU. En production, collectez des agrégats (histogrammes, compteurs) plutôt que des traces brutes, et comparez la latence avec et sans instrumentation pour vérifier que le biais reste acceptable.

### Outils de validation et de désassemblage

- `objdump -d`, `perf annotate`, `llvm-mca` (modèle de prédiction de débit sur microarchitecture), Compiler Explorer ; pour vérifier que le code attendu est généré.
- `valgrind`/`cachegrind`, `callgrind` : modes déterministes mais très lents ; utiles pour compter les accès mémoire dans un microbenchmark, pas pour la latence réelle.
- `gdb`, `rr` (record/replay) : reproduction d'un bug ou d'une condition rare. `rr` peut être très utile pour comprendre une race, mais n'est pas un outil de performance.
- `numactl`, `numastat`, `lscpu`, `turbostat`, `cyclictest`, `ethtool -S`, `ss`, `ip -s link`, `sar`, `pidstat`, `mpstat`, `iostat`, `vmstat`, `pressure` : mesure système et réseau.

**Choisir l'outil** : `perf stat` pour un diagnostic macro ; `perf record` pour trouver la fonction chaude ; `perf c2c` pour le partage de cache ; `ftrace`/`bpftrace` pour les événements noyau et les latences ; `strace` pour les appels système ; l'instrumentation applicative pour la latence métier de bout en bout. Aucun outil ne remplace une hypothèse claire et une expérience contrôlée.

## 9.3 Méthode de chasse aux latences

Une démarche efficace, du haut vers le bas :

1. **Définir le symptôme** : latence moyenne, p99, pics sporadiques, dégradation progressive, baisse de débit, perte de messages. Définir une métrique mesurable et un seuil d'acceptation.
2. **Reproduire** : trouver un scénario stable (charge, durée, environnement). Sans reproduction contrôlée, l'analyse devient anecdotique.
3. **Mesurer de bout en bout** : segmenter le chemin en étapes horodatées (arrivée NIC → réveil/poll → parsing → décision → émission → acquittement). Identifier l'étape qui porte la queue. Attention au coût et à la perturbation de chaque horodatage.
4. **Regarder le système** : CPU par cœur, IRQ/softirq, migrations, context switches, fréquence, throttling, température, mémoire/PSI, réseau (pertes, bufferbloat). Un pic applicatif peut venir d'un throttling ou d'une IRQ.
5. **Descendre dans le code** : `perf record`, `perf annotate`, compteurs, code désassemblé. Chercher les accès mémoire, branches, divisions, allocations, verrous, appels système.
6. **Formuler une hypothèse et tester** : une modification à la fois, A/B/A/B, mesure sur plusieurs runs. Si le résultat n'est pas reproductible, ne concluez pas.
7. **Documenter et automatiser** : enregistrer la configuration, la version du code, les paramètres, les métriques et la décision. Ajouter un test de non-régression si possible.

Un exemple d'application de cette méthode éclaire l'importance de l'étape 3. Supposons qu'un service signale un p99.9 de 2 ms alors que la moyenne est de 40 µs et que le CPU n'est pas saturé. Si l'horodatage est pris uniquement à l'entrée et à la sortie du parseur, la latence d'attente dans la file réseau et la latence de réveil sont invisibles ; le p99.9 mesuré peut sembler bon alors que l'expérience utilisateur est mauvaise, ou inversement un pic de 2 ms peut être entièrement dû à l'attente avant l'entrée dans le parseur. En segmentant le chemin avec des horodatages peu coûteux (arrivée dans le buffer RX, début de parsing, fin de parsing, décision, émission), on localise l'étage où la queue apparaît. Si la queue est dans l'étage d'attente, regardez la profondeur de file, le débit d'arrivée, les réveils et les context switches ; si elle est dans le parsing, regardez les cache/TLB misses et le code ; si elle est dans l'émission, regardez les syscalls, les verrous et la NIC. Un compteur agrégé seul (par exemple `LLC-load-misses`) ne prouve pas la causalité : il faut montrer que le pic de latence coïncide avec une hausse du compteur ou avec un événement de trace sur la même fenêtre temporelle. Pour établir la causalité, modifiez une seule chose (par exemple préchargez le buffer ou déplacez l'IRQ) et vérifiez que le pic disparaît et que le compteur associé baisse. Si les deux changent ensemble mais que le pic persiste, l'hypothèse est incomplète. Enfin, méfiez-vous des moyennes globales sur une fenêtre trop longue : un pic de 2 ms toutes les 10 secondes représente une faible contribution à la moyenne mais domine le p99.9 ; calculez toujours les métriques sur des fenêtres glissantes et gardez le nombre d'événements par fenêtre.

**Cas typiques** :

- **Pics périodiques** : timers, `khugepaged`, `kswapd`, `rcu`, cron, sauvegarde, logrotate, GC, rééquilibrage. Corréler les horodatages avec les logs noyau (`dmesg -T`), `ftrace`, `trace-cmd`.
- **Pics aléatoires** : IRQ réseau, TLB shootdown, page fault, allocation, hyperviseur (steal), throttling thermique, autre tâche sur le cœur. Vérifier l'isolation et les compteurs.
- **Dégradation progressive** : fuite mémoire, fragmentation, baisse de fréquence, saturation d'une file, accumulation de messages non traités, croissance des logs.
- **Queue de latence longue sans CPU saturé** : attente de verrou, I/O, réveil de thread, réseau, GC, ou mesure contaminée par la coordinated omission.

## 9.4 Investigation guidée (exercice de synthèse)

Scénario : un service de traitement de flux signale des pics de latence p99.9 à 2 ms alors que la moyenne est de 40 µs. Le CPU n'est pas à 100 %. Vous disposez de la machine de test, des binaires et des logs. Rédigez un plan d'investigation en 10 étapes maximum, avec les commandes/outils et les hypothèses.

**Plan attendu (exemple)** :

1. Vérifier la définition de la métrique et la présence de coordinated omission ; instrumenter les événements manqués.
2. Capturer 15 minutes de données : latences par étape, CPU par cœur, IRQ/softirq, fréquence, throttling, PSI, réseau (`ethtool -S`, `ip -s link`).
3. Épingler et vérifier l'affinité, SMT, IRQ sur les cœurs critiques ; vérifier `isolcpus`/`nohz_full`.
4. `perf stat` sur le processus : IPC, cache/TLB misses, context switches, migrations, page faults.
5. `perf record` sur les pics (difficile) ou en continu avec une fréquence modérée, puis `perf report/annotate`.
6. `perf c2c` si suspicion de partage ; `perf mem` si accès mémoire.
7. `trace-cmd`/`bpftrace` pour les événements noyau pendant un pic : IRQ, sched_switch, page faults, TLB shootdown, RCU, timer.
8. Corréler les horodatages des pics avec logs applicatifs, `dmesg`, monitoring.
9. Formuler et tester une hypothèse (par exemple THP/khugepaged, IRQ non routée, IRQ storm, mauvaise affinité, verrou, allocation) ; une modification à la fois, répétée.
10. Documenter la cause racine, le correctif, les mesures avant/après et la prévention (test, alerte, configuration).

## 9.5 Atelier pratique — préparer un binaire pour `perf`

Ce programme effectue des accès aléatoires dans un tableau de 256 MiB, donc largement au-delà des caches. Il produit un profil lisible avec `perf record` et `perf report` et montre la différence entre une moyenne et un profil d'échantillonnage.

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    size_t n = 256UL << 20;
    unsigned char *p = malloc(n);
    if (!p) { perror("malloc"); return 1; }
    for (size_t i = 0; i < n; i += 4096) p[i] = (unsigned char)(i >> 12);

    uint64_t x = 1, acc = 0;
    for (uint64_t i = 0; i < 50000000ULL; i++) {
        x = x * 6364136223846793005ULL + 1;
        acc += p[(x >> 20) & (n - 1)];
    }
    printf("checksum=%llu\n", (unsigned long long)acc);
    return 0;
}
```

Compilez avec symboles et lancez les outils :

```bash
gcc -O2 -g -fno-omit-frame-pointer -Wall -Wextra -o /tmp/cache_thrash /tmp/cache_thrash.c
taskset -c 2 /tmp/cache_thrash
perf stat -e cycles,instructions,cache-references,cache-misses,LLC-loads,LLC-load-misses,branches,branch-misses \
  taskset -c 2 /tmp/cache_thrash
perf record -F 999 -g --call-graph dwarf -o /tmp/perf.data -- taskset -c 2 /tmp/cache_thrash
perf report -i /tmp/perf.data --stdio --no-children --percent-limit 1
perf annotate -i /tmp/perf.data --stdio --symbol=main
```

Le profil doit concentrer les échantillons sur l'accès `acc += p[...]` et ses alentours (chargement dépendant de `x`), avec un taux de misses LLC élevé. Remplacez l'index aléatoire par un parcours séquentiel (`p[i & (n - 1)]`) et comparez `perf stat` : les miss LLC et la durée changent, ce qui valide que le symptôme vient bien du motif d'accès. Utilisez `perf report --sort=symbol` ou `--sort=dso` selon que vous cherchez une fonction ou une bibliothèque, et `perf script` pour exporter les échantillons vers un tableur.

## 9.6 Vérifiez votre compréhension

1. Pourquoi la moyenne de latence est-elle insuffisante pour un système HFT ?
2. Qu'est-ce que la coordinated omission et comment la corrige-t-on ?
3. Quand utiliser `perf stat` plutôt que `perf record` ?
4. Pourquoi `strace` ne doit-il pas être laissé actif en production sur un chemin critique ?
5. Comment distinguer un pic dû au CPU d'un pic dû à l'attente (I/O, verrou, réseau)?
6. Pourquoi une mesure qui change deux paramètres n'est-elle pas exploitable ?

**Éléments de réponse**

1. Parce que la queue de distribution (p99, p99.9, max) détermine l'expérience et le risque :
    - Une moyenne basse peut cacher des pics coûteux ou des événements manqués.

2. C'est le biais qui consiste à ne mesurer que les événements traités à temps et à ignorer les retards : on sous-estime la queue.
    - On corrige en horodatant l'arrivée prévue et la sortie réelle, en comptant les événements en retard/manqués et en incluant leur latence.

3. Pour un diagnostic macro et des ratios agrégés (IPC, misses, context switches, migrations) sans vouloir l'attribution par fonction :
    - `perf record` est préférable pour trouver où le temps est passé.

4. Parce que chaque appel système intercepté est ralenti et génère des événements, ce qui dégrade fortement le chemin critique et peut créer les problèmes observés
    - On l'utilise ponctuellement, avec un résumé ou sur un banc.

5. En corrélant la latence avec les compteurs : CPU saturé, run queue, context switches, attentes de verrou/futex, I/O (`iowait`, PSI I/O), réseau (pertes, retransmissions, bufferbloat), et le tracing sched/block/net.

6. Parce qu'on ne peut pas attribuer l'effet à l'un ou l'autre paramètre :
    - Il faut modifier une variable à la fois et randomiser l'ordre des essais.


> **À retenir**
> - **Une question, une métrique, une charge représentative** : la queue et la stabilité avant la moyenne.
> - **`perf stat` pour le diagnostic, `perf record` pour le code, `perf c2c` pour le partage, ftrace/bpf pour le noyau** ; l'instrumentation applicative pour le bout en bout.
> - **Reproduire, isoler, modifier une variable, répéter, documenter** ; ne jamais optimiser sur une mesure contaminée.
> - **L'observation coûte** : échantillonnez, agréguez, et mesurez l'impact de vos outils.

# Module 10 — Concevoir et exploiter un chemin critique HFT

> **Objectifs**
>
> - Traduire une exigence de latence en budget temps par étage (tick-to-trade) et en choix d'architecture.
> - Concevoir un pipeline déterministe : ingestion, décodage, carnet, décision, risque, émission, journalisation.
> - Réaliser un audit serveur complet et un budget tick-to-trade mesuré sur une machine de test.
> - Organiser le déploiement, l'exploitation et la supervision sans polluer le hot path.
> - Préparer la suite : TP 6 (audit + budget), examen final.

**Durée** : 5 h · **Prérequis** : Modules 1-9 · **TP associé** : TP 6.

## 10.0 Comprendre les concepts

Un chemin critique HFT n'est pas une collection de micro-optimisations : c'est une **architecture** dont chaque étage a une propriété claire. Le flux entrant doit arriver avec un horodatage fiable, être décodé sans allocation, mettre à jour un carnet cohérent, déclencher une décision bornée, passer un contrôle de risque, puis sortir avec une latence maîtrisée. À chaque frontière, il faut savoir qui possède la donnée, quel est le budget de latence, quel est le mode de défaillance et comment le mesurer.

Le **kernel bypass**, les NIC intelligentes, le polling, le matériel dédié et les horloges matérielles (PTP) réduisent des coûts réels, mais ils augmentent la complexité, diminuent la portée des outils standard et créent de nouveaux risques : perte de paquets dans un ring, désynchronisation d'horloges, panne d'un cœur isolé, comportement inattendu d'un firmware. Un système rapide mais difficile à observer ou à faire basculer n'est pas un bon système de production. La **validation** (tests de charge, injection de pannes, rollback, comparaison avec la baseline) fait partie de l'architecture au même titre que le choix du parseur.

Enfin, sécurité et latence s'arbitrent explicitement. Désactiver une mitigation, le SMT ou un C-state peut gagner des microsecondes mais change le profil de risque et de stabilité ; il faut le documenter et le compenser. Le module invite à raisonner en **budget de bout en bout**, avec des hypothèses mesurées, des marges de queue et des preuves reproductibles, plutôt qu'à empiler des réglages trouvés en ligne.

## 10.1 Du besoin métier au budget

Une exigence « nous voulons être rapides » n'est pas une spécification. Un système HFT se conçoit à partir de contraintes mesurables :

- **Latence cible** : par exemple p50 ≤ 5 µs, p99 ≤ 20 µs, p99.9 ≤ 100 µs pour le tick-to-trade, selon le marché et la stratégie. Ces chiffres sont des exemples, pas des promesses : la faisabilité dépend du matériel, du réseau, du venue, du protocole et du budget.
- **Débit** : messages de marché par seconde en pointe (Mpps), ordres par seconde, taille des rafales.
- **Déterminisme** : taux de pics, latence maximale, comportement en cas de rafale ou de panne.
- **Fiabilité** : perte de messages tolérée ? reprise après crash ? réconciliation ? limites de risque ?
- **Coût** : cœurs, sockets, NIC, colocation, énergie, maintenance.

**Décomposer tick-to-trade** :

| Étage | Ce qui se passe | Sources de latence | Leviers |
|---|---|---|---|
| 1. Réseau physique | Fibre, switch, câblage, distance | Propagation (~5 µs/km dans la fibre), commutation | Colocation, câblage, switches à faible latence |
| 2. Réception NIC | DMA, classification, timestamp matériel | PCIe, pilote, buffers, coalescence | Kernel bypass, timestamps HW, polling, RSS/flow steering |
| 3. Décodage | Parsing du protocole (ITCH/OUCH, SBE, FIX binaire) | Branches, copies, allocations, cache | Parseur zéro-copie, messages mappés, décodage paresseux, pré-allocation |
| 4. Carnet / état | Mise à jour du carnet, indexation | Localité, taille des structures, cohérence | Structures compactes, pool, sharding, un écrivain par livre |
| 5. Signal / décision | Calcul du signal, règles, risque pré-trade | Calculs, branches, verrous, appels | Pré-calcul, branches prévisibles, pas d'allocation, vérification de risque en ligne minimale |
| 6. Émission | Encodage de l'ordre, envoi | Sérialisation, syscalls, confirmations | Encodage dans un buffer pré-alloué, `sendmmsg`/TX ring, contournement du noyau |
| 7. Confirmation | Ack, exécution | Aller-retour réseau | Mesure séparée ; ne pas confondre avec tick-to-trade |
| 8. Journalisation | Audit, persistance | I/O, copies, verrous | Hors hot path, buffer asynchrone, cœur dédié |

Le budget se construit **de bas en haut** : mesurez chaque étage sur votre plateforme, puis allouez des marges. Un budget théorique qui ne laisse aucune place aux rafales et aux IRQ est un budget faux. La latence de propagation réseau et les switches imposent souvent un plancher que le logiciel ne peut pas réduire ; l'objectif est de ne pas ajouter un ordre de grandeur au-dessus.

Construisons un budget chiffré avec marges pour voir comment raisonner. Prenons un étage de réception dont la médiane mesurée est de 400 ns et le p99 de 900 ns, un décodage médian de 350 ns et p99 de 1 200 ns, une mise à jour de carnet médiane de 500 ns et p99 de 1 500 ns, une décision médiane de 250 ns et p99 de 600 ns, un risque médian de 100 ns et p99 de 300 ns, une émission médiane de 450 ns et p99 de 1 100 ns. La somme des médianes vaut 2 050 ns ; la somme des p99 vaut 5 600 ns. La somme des p99 est une borne supérieure pessimiste si les queues étaient parfaitement corrélées, et une borne très conservatrice si elles étaient indépendantes ; la réalité se situe entre les deux, et il faut la mesurer de bout en bout. Pour fixer un objectif p99.9 de 20 µs, il reste environ 14 µs de marge au-dessus de la somme des p99, ce qui absorbe quelques événements rares (IRQ, défaut de page, rafale) sans dépasser la cible. Si la mesure de bout en bout montre un p99.9 de 35 µs alors que les étages totalisent 5,6 µs, le problème n'est pas dans le calcul mais dans un événement non comptabilisé par les étages : attente dans une file, réveil, migration, I/O, ou biais de mesure. Le budget devient alors un outil de diagnostic : l'écart entre la somme des étages et le bout en bout indique précisément où chercher. Attention aussi à la différence entre *tick-to-trade* (de l'arrivée d'un événement de marché à l'envoi de l'ordre) et *order-to-ack* (de l'envoi à la confirmation boursière) : le second inclut l'aller-retour réseau et la file du venue, typiquement des dizaines à des centaines de microsecondes, et ne doit pas être mélangé avec le budget logiciel.

**Exemple de budget (illustratif, à remplacer par vos mesures)** : sur un chemin colocalisé avec kernel bypass, on peut viser quelques microsecondes pour la réception et le décodage, quelques microsecondes pour la décision, et quelques microsecondes pour l'émission, soit un tick-to-trade logiciel de l'ordre de 10-30 µs p99 avec des matériels et des implémentations maîtrisés. Sans kernel bypass, les syscalls, le noyau, les IRQ et les copies ajoutent souvent des dizaines à des centaines de microsecondes. Ces ordres de grandeur servent à discuter, pas à garantir.

## 10.2 Architecture de référence

**Principes** :

1. **Un thread propriétaire par flux de données** (par instrument, par livre ou par shard), épinglé sur un cœur isolé, avec ses buffers locaux NUMA.
2. **Pipeline par messages** : chaque étage reçoit des messages d'une file, les traite, transmet ; les files sont bornées et la politique de saturation est explicite (bloquer, abandonner, alerter).
3. **Chemins chaud et froid séparés** : le hot path ne fait que le strict nécessaire ; la persistance, la télémétrie, la réconciliation, les logs, les reprises et les calculs lourds sont hors du thread critique.
4. **Pré-allocation et pools** : tout est réservé, initialisé et touché au démarrage ; pas de `malloc`, `mmap`, `munmap`, `fork`, exceptions ou I/O dans le hot path.
5. **Zéro copie autant que possible** : les messages décodés pointent dans les buffers reçus ou dans des pools ; les copies sont mesurées et justifiées.
6. **Un écrivain par donnée** : les carnets et les positions sont mis à jour par un thread ; les autres reçoivent des mises à jour ou des snapshots.
7. **Simplicité du contrôle** : branches prévisibles, pas de chaînes de conditions complexes ni de virtualisation excessive sur le hot path ; les tables de dispatch et les fonctions en ligne peuvent aider, à condition de mesurer.
8. **Dégradation contrôlée** : si la file est pleine, si une donnée manque ou si un check de risque échoue, on sait quoi faire (rejeter l'ordre, passer en mode sûr, alerter) sans bloquer le pipeline.
9. **Reprise et cohérence** : journal d'entrée/sortie, numéros de séquence, snapshots, réconciliation des positions et des ordres ouverts ; la latence ne doit pas sacrifier la correction.
10. **Observabilité hors chemin** : métriques agrégées en mémoire (compteurs par cœur), exportées par un thread dédié ; traces échantillonnées, jamais de log synchrone dans le hot path.

Ces principes ont un coût et un ordre de grandeur qu'il faut comprendre. Un pipeline par messages ajoute de la latence à chaque étage : un événement traverse une file, est copié ou déplacé, puis est traité par l'étage suivant. Si le consommateur poll sa file, la latence ajoutée est de l'ordre de quelques dizaines à quelques centaines de nanosecondes par étage ; s'il dort et est réveillé, elle monte en microsecondes et devient variable. Le nombre d'étages doit donc rester petit sur le chemin critique, et chaque file doit avoir une taille et une politique de saturation explicites. Une file bornée qui se remplit doit déclencher une décision métier : bloquer le producteur (et propager la contre-pression), abandonner le message le plus ancien, rejeter le nouveau, ou passer en mode dégradé. Choisir « augmenter la file » repousse le problème et augmente la latence de queue : plus la file est longue, plus un message peut attendre avant d'être traité, et la mémoire/le cache consommés augmentent.

La séparation chaud/froid est une propriété de conception avant d'être une optimisation. Le thread critique ne doit pas partager son cache avec des logs ou des structures de supervision ; il ne doit pas allouer ni bloquer ; toute opération dont la durée n'est pas bornée doit être déportée. Une architecture où le thread critique écrit ses événements dans un anneau SPSC et un thread dédié les journalise est plus déterministe qu'un log synchrone, mais elle introduit une responsabilité : que se passe-t-il si l'anneau de log est plein ? Si la réponse est « on attend », le hot path dépend à nouveau de l'I/O ; si la réponse est « on abandonne », il faut accepter une perte d'audit et la documenter. De même, la reprise après incident et la réconciliation des positions ne sont pas des détails hors performance : un système qui perd un message ou applique deux fois un ordre pour gagner quelques microsecondes crée un risque financier bien plus grand qu'un pic de latence. La conception doit donc expliciter, pour chaque file et chaque état partagé, le propriétaire, la politique de saturation, le mécanisme de reprise et la façon dont la correction est vérifiée. C'est cet ensemble, et pas seulement le nombre de nanosecondes par étage, qui fait un système HFT exploitable.

**Kernel bypass ou pile noyau ?** Les technologies comme DPDK, AF_XDP (zéro-copie avec `XDP_TX`/`XDP_REDIRECT`), Solarflare/Onload, ef_vi, RDMA (RoCE) ou les modes de polling des pilotes permettent de réduire les interruptions et les copies. Elles ajoutent de la complexité, des contraintes matérielles (NIC compatible, IOMMU, huge pages, CPU pinnés) et des compétences d'exploitation. Pour beaucoup de cas, une pile noyau bien réglée (polling, IRQ steering, `io_uring`, `SO_BUSY_POLL`, buffer tuning) suffit ; le choix se fait par la mesure et la maîtrise opérationnelle, pas par la mode. Une architecture à base de FPGA ou de NIC programmable peut réduire encore, au prix d'un tout autre cycle de développement et de validation.

**Colocation et temps** : la distance au matching engine, le choix du fournisseur et du switch comptent souvent plus que des micro-optimisations logicielles. Synchronisez les horloges (PTP, GPS, PPS) et documentez la précision ; les timestamps matériels de la NIC et du switch aident à mesurer chaque segment. Attention aux dérives de fréquence et aux sauts d'horloge dans les mesures.

## 10.3 TP 6 — Audit serveur et budget tick-to-trade

**Objectif** : produire un rapport d'audit reproductible d'un serveur de test et un budget de latence tick-to-trade mesuré, avec les commandes et les résultats.

**Étape 1 — Inventaire matériel et firmware**.

```bash
lscpu
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
numactl -H
lspci -vvv | grep -E 'Ethernet|Network|InfiniBand' -A3
ethtool -i <if>
ethtool -k <if> | head
dmidecode -t bios -t system   # droits root
cat /proc/cmdline
uname -a
grep -i microcode /proc/cpuinfo | head -1
cat /sys/devices/system/cpu/vulnerabilities/*
```

Consignez : CPU (modèle, cœurs, SMT), sockets, nœuds NUMA, topologie NIC (PCIe attaché à quel socket/CCD), version BIOS/microcode, modèle NIC et pilote, options de boot, mitigations.

**Étape 2 — Configuration système**.

```bash
tuned-adm active 2>/dev/null || true
cpupower frequency-info | head -30
cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | sort | uniq -c
cat /sys/devices/system/cpu/intel_pstate/no_turbo 2>/dev/null
cat /sys/kernel/mm/transparent_hugepage/enabled
cat /sys/kernel/mm/transparent_hugepage/defrag
cat /proc/sys/kernel/numa_balancing
cat /proc/sys/vm/swappiness
cat /proc/meminfo | grep -E 'Huge|MemTotal|MemAvailable'
systemctl status irqbalance --no-pager 2>/dev/null | head
ps -eo pid,psr,cls,rtprio,comm --sort=-rtprio | head -20
```

Consignez les écarts par rapport à la politique cible (gouverneur, turbo, C-states, THP, NUMA balancing, swap, HugePages, IRQ, SMT).

**Étape 3 — Isolation et bruit**.

```bash
cat /sys/devices/system/cpu/isolated
cat /sys/devices/system/cpu/nohz_full
cat /proc/interrupts | head -20
cat /proc/softirqs | head -20
sudo cyclictest -t 1 -p 80 -a <cpu_isolé> -i 1000 -m -n -D 60
```

Consignez les IRQ/softirqs sur le cœur critique, la distribution de `cyclictest` (min/avg/max, nombre de pics), la présence de kthreads sur le cœur (`ps -eo psr,cls,comm | awk '$1==<cpu>'`).

**Étape 4 — Mesure du pipeline**. Utilisez une application de test ou votre service en mode simulation, instrumenté aux étapes clés (arrivée, décodage, décision, émission) avec des horodatages TSC ou `CLOCK_MONOTONIC_RAW`. Mesurez sur au moins 30 minutes, avec des charges calme, nominale et en rafale. Calculez p50, p99, p99.9, p99.99 et max par étage et de bout en bout. Vérifiez la coordinated omission.

```bash
perf stat -e cycles,instructions,branches,branch-misses,\
cache-misses,LLC-load-misses,dTLB-load-misses,context-switches,cpu-migrations \
taskset -c <cpu> ./pipeline_sim --duration 1800 --load nominal
```

**Étape 5 — Rapport**. Rédigez un document d'environ 2 à 4 pages avec :

- résumé exécutif : configuration, points forts, risques, écarts ;
- topologie et chemins (cœur ↔ NIC ↔ nœud mémoire ↔ consommateur) ;
- tableau de configuration (cible vs réel) ;
- budget de latence par étage avec valeurs mesurées et écarts/pics ;
- analyse des queues : causes identifiées, hypothèses restantes ;
- recommandations priorisées (impact vs effort), avec commandes de vérification ;
- limites : ce qui n'a pas été mesuré (VM, autre trafic, charge réelle, etc.).

**Critères de réussite** : le rapport est reproductible par un tiers avec les commandes fournies ; le budget est cohérent avec les mesures ; les risques (IRQ, throttling, NUMA, SMT, THP, dépendances) sont identifiés ; aucune optimisation n'est affirmée sans mesure.

Pourquoi insister sur la reproductibilité du rapport ? Parce qu'un audit HFT est souvent relu des mois plus tard, après un changement de firmware, de noyau ou de charge, et que la question sera « pourquoi cette machine était-elle plus lente en mars qu'en janvier ? ». Un rapport qui ne contient que « p99 = 12 µs » ne permet pas de répondre ; un rapport qui contient la version du BIOS, le microcode, `/proc/cmdline`, le governor, la topologie NUMA, les versions de compilateur et de bibliothèques, la charge exacte et les commandes de mesure le permet. Il faut aussi conserver les données brutes ou au moins les histogrammes, pas seulement les valeurs agrégées : si la définition de la métrique change ou si un percentile doit être recalculé, les brutes restent exploitables. Un piège fréquent est de mesurer une machine « propre » sans charge de fond, puis de déployer sur une machine qui exécute un agent de supervision, des sauvegardes ou un collecteur de métriques sur les mêmes cœurs ; le budget mesuré n'est alors pas celui de la production. Un autre est de conclure sur un seul run : un p99.9 sur trente minutes peut être dominé par un ou deux événements, et un second run peut donner un chiffre très différent. Le rapport doit donc indiquer la durée, le nombre d'événements, le nombre de runs et l'écart observé, et signaler explicitement toute mesure non répétable. Enfin, les recommandations doivent être priorisées par impact mesuré et coût opérationnel : une modification qui améliore le p50 de 2 % mais ajoute un service à maintenir est souvent moins prioritaire qu'une correction qui supprime des pics de 5 ms dus à une IRQ mal routée.

### Script d'audit et budget prêts à copier

Ce script collecte un inventaire reproductible d'un serveur de test. Passez l'interface réseau critique en argument (par exemple `eth0`) ; tout est écrit dans un fichier horodaté.

```bash
cat > /tmp/audit-hft.sh <<'EOF'
#!/usr/bin/env bash
set -u
IFACE="${1:-}"
OUT="${2:-/tmp/audit-hft-$(date +%F-%H%M%S).txt}"
{
  echo "== Date =="; date -Is
  echo "== Noyau =="; uname -a
  echo "== CPU =="; lscpu; lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
  echo "== NUMA =="; numactl -H; numastat -m 2>/dev/null || true
  echo "== Mémoire =="; grep -E 'MemTotal|MemAvailable|Huge|AnonHuge' /proc/meminfo
  echo "== Boot =="; cat /proc/cmdline
  echo "== Microcode =="; grep -m1 microcode /proc/cpuinfo
  echo "== Vulnérabilités =="; cat /sys/devices/system/cpu/vulnerabilities/* 2>/dev/null || true
  echo "== Fréquence =="; cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor 2>/dev/null | sort | uniq -c
  grep -E 'MHz' /proc/cpuinfo | sort -u | head
  echo "== THP =="; cat /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null || true
  cat /sys/kernel/mm/transparent_hugepage/defrag 2>/dev/null || true
  echo "== Isolation =="; cat /sys/devices/system/cpu/isolated 2>/dev/null || true
  cat /sys/devices/system/cpu/nohz_full 2>/dev/null || true
  echo "== PCI réseau =="; lspci -nn | grep -Ei 'ethernet|network|infiniband' || true
  if [ -n "$IFACE" ]; then
    echo "== Interface $IFACE =="
    ethtool -i "$IFACE" 2>/dev/null || true
    ethtool -k "$IFACE" 2>/dev/null | head -40 || true
    ethtool -l "$IFACE" 2>/dev/null || true
    ethtool -x "$IFACE" 2>/dev/null || true
  fi
  echo "== IRQ =="; grep -Ei 'eth|mlx|nvme|nmi|timer' /proc/interrupts | head -40
  echo "== Processus RT =="; ps -eo pid,psr,cls,rtprio,comm --sort=-rtprio | head -20
} >"$OUT"
echo "Rapport écrit dans $OUT"
EOF
chmod +x /tmp/audit-hft.sh
/tmp/audit-hft.sh eth0
```

Le budget tick-to-trade se calcule ensuite à partir des mesures p99/p99.9 de chaque étage. Ce script Python applique une marge et affiche le budget restant :

```python
#!/usr/bin/env python3
etages = {
    "nic_rx": 3.0,
    "decode": 2.0,
    "strategie": 8.0,
    "emission": 2.0,
    "nic_tx": 2.0,
}
budget_us = 50.0
marge_pct = 0.20

somme = sum(etages.values())
marge = somme * marge_pct
total = somme + marge
for nom, valeur in etages.items():
    print(f"{nom:12s} {valeur:6.1f} us  ({valeur / budget_us:.1%})")
print(f"sous-total mesuré : {somme:.1f} us")
print(f"marge             : {marge:.1f} us ({marge_pct:.0%})")
print(f"total avec marge  : {total:.1f} us")
print(f"budget            : {budget_us:.1f} us")
print(f"disponible        : {budget_us - total:.1f} us")
if total > budget_us:
    print("ALERTE : le budget est dépassé, réduire ou déporter un étage")
```

Remplacez les valeurs par vos mesures p99.9 (et gardez les brutes pour recalculer). Si le total dépasse le budget, la marge et les étages d'architecture doivent être revus avant d'optimiser le code.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `dmidecode`/`ethtool` refusent | Droits insuffisants | Utiliser `sudo` sur machine de test ; ne pas élargir les droits en production |
| Budget incohérent avec mesures | Horodatages biaisés, étages mal définis, charge irréaliste | Revoir la définition des points de mesure, synchroniser les horloges, randomiser |
| Pics non expliqués | IRQ, throttling, hyperviseur, autre service | Corréler avec ftrace/turbostat/monitoring, isoler davantage |
| Impossible d'isoler (VM) | Hyperviseur, co-tenants | Documenter la limite, utiliser une machine physique pour les mesures de référence |
| Résultats non reproductibles | Fréquence, cache, charge de fond, ordre des tests | Fixer la fréquence, A/B/B/A, plusieurs runs, documenter l'environnement |

## 10.4 Exploitation et suite

**Déploiement** : versions reproductibles (binaire, bibliothèques, configuration, modèle de CPU, noyau, firmware), déploiement automatisé et testé, rollback, vérification post-démarrage (affinité, mlock, NUMA, THP, IRQ, horloge). Un serveur HFT redémarre rarement mais doit redémarrer proprement : scripts d'initialisation, pré-touch, warm-up, vérification des connexions et des séquences.

Une vérification post-démarrage mérite d'être scriptée et exécutée à chaque boot, car les réglages peuvent être perdus ou modifiés par une mise à jour. Le script doit vérifier, avant d'autoriser la connexion au marché, que les cœurs critiques sont bien isolés et que les threads y sont épinglés, que les pages critiques sont résidentes et verrouillées, que les buffers sont sur le bon nœud NUMA, que les IRQ de la NIC ne tombent pas sur le cœur critique, que la fréquence est dans la plage attendue, que les C-states profonds sont désactivés sur ces cœurs, que les mitigations correspondent à la politique documentée et que l'horloge est synchronisée dans la tolérance. Chaque vérification doit produire un code de sortie non nul en cas d'écart, et le déploiement doit refuser de démarrer en trading tant que les vérifications bloquantes ne sont pas passées. Pour un rollout, préférez un déploiement progressif (canari sur une machine ou un flux secondaire), comparez les distributions de latence et les compteurs à la version précédente, et gardez un retour arrière simple. Un changement de BIOS ou de microcode est un changement de version à part entière : il peut modifier les fréquences, les mitigations et même la topologie NUMA exposée, et doit être testé avec le même protocole avant d'être généralisé.

**Supervision** : indicateurs par cœur (latence, occupation, pertes, files), santé système (température, fréquence, throttling, erreurs NIC, drops), alertes sur dérives et seuils. Les métriques doivent être collectées **hors** des cœurs critiques (thread dédié, carte dédiée, push asynchrone) et leur coût mesuré. Les logs doivent être structurés, limités en volume et ne jamais contenir de secrets ; les journaux d'audit doivent être intègres et horodatés.

**Gestion des incidents** : procédures de désactivation, de passage en mode sûr, de réconciliation, de redémarrage et de post-mortem. Conserver les traces minimales nécessaires (échantillons, compteurs, journaux d' événements) sans stocker de données sensibles inutiles. Le temps passé à réagir à un incident peut coûter plus cher qu'une micro-optimisation.

**Pistes avancées** : FPGA/NIC programmable pour le parsing et le pré-traitement ; timestamps matériels ; kernel bypass ; tuning du bus et de la mémoire ; placement des IRQ et des flows ; ordonnancement `SCHED_DEADLINE` pour des tâches périodiques ; cohérence de bout en bout avec le risque et les référentiels. Chaque piste doit être justifiée par un gain mesuré et un coût opérationnel maîtrisé.

Le TP 6 clôt la partie pratique ; l'examen final propose des études de cas et des questions de synthèse. Les annexes regroupent glossaire, checklists, bibliographie et corrigés.

## 10.5 Vérifiez votre compréhension

1. Pourquoi un budget de latence doit-il être mesuré étage par étage plutôt que global ?
2. Quels éléments du hot path doivent être absolument pré-alloués ou pré-touchés, et pourquoi ?
3. Pourquoi la journalisation synchrone dans le thread critique est-elle une mauvaise idée ?
4. Quels compromis implique le kernel bypass, et comment décider s'il est pertinent ?
5. Pourquoi la colocation et le choix du switch peuvent-ils dominer les optimisations logicielles ?
6. Que doit contenir un rapport d'audit pour être reproductible ?

**Éléments de réponse**

1. Parce qu'un budget global ne dit pas où agir :
    - La décomposition identifie l'étage dominant, les pics et les leviers, et permet de valider chaque hypothèse par la mesure.

2. Buffers, files, structures de carnet, pools, pages de sortie, journaux :
    - Pour éviter les défauts de page, allocations, `mmap`/`munmap`, TLB shootdowns, compaction et contention au moment critique.

3. Parce que l'I/O, les verrous, les copies et les syscalls introduisent des latences imprévisibles et bloquent le thread critique :
    - La journalisation doit être asynchrone, bufferisée, hors hot path, avec récupération et durabilité gérées séparément.

4. Il réduit les interruptions, copies et couches noyau, mais impose du matériel/pilotes compatibles, plus de complexité, des contraintes d'isolation (huge pages, IOMMU, CPU pinnés) et des compétences d'exploitation
    - Il se justifie par un gain mesuré et une maîtrise opérationnelle.

5. Parce que la latence de propagation et de commutation est un plancher physique que le logiciel ne peut pas réduire :
    - Être plus proche du venue et sur un switch à faible latence peut dominer des gains de quelques microsecondes dans le code.

6. L'inventaire matériel/firmware, la configuration système, la topologie, les commandes exécutées, la charge et la durée, les résultats détaillés (distributions, compteurs), les limites et les recommandations, le tout daté et versionné.


> **À retenir**
> - **Un budget mesuré, pas une intuition** : chaque étage, chaque pic, chaque marge.
> - **Hot path minimal et pré-alloué** ; tout le reste (logs, supervision, persistance) sur des chemins et des cœurs dédiés.
> - **La correction et la reprise** font partie du système ; la latence ne justifie pas de perdre des messages ou de fausser les positions.
> - **Le réseau et la colocation** fixent souvent le plancher ; optimisez le logiciel en connaissance de cause.

# À retenir — CPU & HFT en pratique

Cette fiche condense les mécanismes et réflexes d'un serveur de trading à faible latence. Elle sert à réviser avant un entretien ou à cadrer un diagnostic, sans remplacer les TP : les chiffres dépendent de votre matériel et de votre charge. Utilisez-la pour retrouver le modèle mental, la commande et le piège associés.

## Les notions expliquées simplement

### 1. Latence, queue et jitter
En trading haute fréquence (HFT, high-frequency trading), la latence est le délai entre un événement et sa prise en compte, et elle se lit comme une distribution. Les percentiles p99, p99.9 et p99.99 donnent le délai respecté par 99 %, 99,9 % ou 99,99 % des messages, tandis que le jitter est la variation de ce délai. Sur une autoroute, la vitesse moyenne ne dit rien des embouteillages qui bloquent quelques trajets. Pourquoi ça compte : en production, un p99.9 mauvais fait manquer des opportunités même si la médiane est excellente.

### 2. Tick-to-trade et budget par étage
Le tick-to-trade est le temps entre la réception d'un prix (un tick) et l'envoi de l'ordre ; chaque étage (réseau, carte réseau, décodage, carnet, décision, risque, émission) ajoute un temps de service et une attente dans une file. Additionner les péages et les bouchons de chaque tronçon vaut mieux que regarder la voiture la plus rapide. Pourquoi ça compte : optimiser un étage rapide ne sert à rien si la file se forme en amont ou en aval.

### 3. Pipeline CPU, branches et fréquence
Le processeur exécute les instructions dans un pipeline et devine les branches (if/else) pour gagner du temps ; l'IPC (instructions par cycle) mesure combien d'instructions sortent réellement par cycle, et à 3 GHz un cycle dure environ 0,33 ns. Une mauvaise prédiction de branche ou une dépendance coûte des dizaines de cycles, comme une chaîne de montage qui s'arrête à chaque hésitation. Pourquoi ça compte : la fréquence réelle et l'IPC sous charge fixent le coût en nanosecondes du chemin critique, bien plus que la fréquence nominale.

### 4. Cache, localité et false sharing
Les données transitent par les caches L1, L2 et LLC (Last Level Cache, dernier niveau de cache) avant la DRAM (mémoire principale), et une ligne de cache fait 64 octets. Le false sharing survient quand deux cœurs écrivent deux variables différentes situées sur la même ligne, si bien que la cohérence l'invalide en boucle. C'est comme deux personnes qui se disputent la même feuille pour écrire chacune leur colonne. Pourquoi ça compte : un false sharing non détecté crée des pics de p99 sans faute apparente dans le code ; on le traque avec `perf c2c` et on corrige par alignement.

### 5. Pagination, TLB et huge pages
La mémoire virtuelle est découpée en pages (souvent 4 Ko) dont le TLB (Translation Lookaside Buffer, cache de traduction d'adresses) garde les traductions ; un TLB miss déclenche un page walk de dizaines à centaines de cycles, et les pages géantes (huge pages) réduisent ces défauts. Un annuaire trop petit oblige à rechercher l'adresse à chaque appel. Pourquoi ça compte : on préalloue, on pré-touche et on utilise `mlock` (verrouillage des pages en RAM contre le swap) pour éviter défauts de page et compaction sur le chemin critique.

### 6. NUMA, first-touch et placement mémoire
Sur un serveur NUMA (Non-Uniform Memory Access, accès mémoire non uniforme), chaque socket a sa mémoire locale et accéder à la DRAM d'un autre nœud est plus lent. Le first-touch attribue une page au nœud du CPU qui l'écrit en premier ; `mlock` interdit le swap mais ne choisit pas le nœud, et l'on vérifie le placement avec `numa_maps` et `numastat`. C'est un bureau dont les documents du collègue sont dans une autre pièce. Pourquoi ça compte : allouer sur un thread puis consommer sur un autre nœud dégrade le p99 sans aucun signe d'erreur.

### 7. Isolation des cœurs et IRQ
L'isolation retire les perturbations d'un cœur critique : affinité (le thread reste sur son cœur), `isolcpus`, `nohz_full` (suppression des ticks du noyau), `rcu_nocbs` (déport des callbacks RCU, Read-Copy-Update) et routage des IRQ (interruptions matérielles). Un cœur ainsi isolé peut encore recevoir des IRQ, des IPI (Inter-Processor Interrupts, interruptions entre cœurs), des timers ou des kthreads (threads du noyau), comme une salle insonorisée où le téléphone passe encore. Pourquoi ça compte : un réveil tardif ou une IRQ mal placée fabrique le p99, et seule une vérification sous charge prouve l'isolation.

### 8. Fréquence, énergie et mitigations
Les P-states (états de performance fréquence/tension), les C-states (états de repos des cœurs, avec un coût de sortie), le governor, le turbo et le SMT (Simultaneous Multithreading, deux threads par cœur physique) modifient la latence autant que le code. Le throttling réduit la fréquence quand puissance ou température sature, et les mitigations contre les failles matérielles (Meltdown, Spectre) ont aussi un coût. C'est un moteur annoncé à 300 ch mais bridé par la chaleur. Pourquoi ça compte : mesurer à froid en turbo puis subir un throttling en séance fausse les chiffres ; on lit la fréquence réelle avec `turbostat` et on documente toute mitigation désactivée.

### 9. Concurrence et synchronisation
Un anneau SPSC (Single Producer Single Consumer, un producteur et un consommateur uniques) transporte des données sans verrou, et les atomics C++ `acquire`/`release` encadrent les accès mémoire alors que `volatile` n'est pas une synchronisation. Un verrou global ou un compteur partagé fait attendre tous les cœurs et réveille les lignes de cache, comme une porte unique verrouillée sur un tapis roulant. Pourquoi ça compte : une course de données ou un réordonnancement provoque des bugs rares en production et un p99 imprévisible.

### 10. Mesurer sans créer la latence
Une mesure fiable fixe d'abord la métrique, le point de mesure, l'horloge, la charge et la durée, puis ne change qu'un réglage à la fois face à une baseline reproductible. Les outils `perf` et eBPF (Extended BPF, sondes dynamiques dans le noyau) peuvent ajouter une surcharge si l'instrumentation est trop lourde. C'est peser un colis sans compter l'emballage. Pourquoi ça compte : sans baseline ni A/B, on confond bruit et gain, et on finit par mesurer la latence créée par l'outil.

## L'essentiel en 10 idées

1. **La latence est une distribution, pas une moyenne.** En HFT, ce qui compte est la queue (p99, p99.9, p99.99) et le jitter, car quelques ordres très lents suffisent à perdre une opportunité. Le piège est de valider un système sur sa médiane ou sur un benchmark propre sans mesurer les rafales, les réveils et les événements rares.

2. **Mesurer avant de régler.** Définissez la métrique, le point de mesure, l'horloge, la charge, la durée et le percentile avant de toucher à quoi que ce soit. Un réglage non mesuré est une croyance ; un seul changement à la fois, avec baseline reproductible, évite de confondre gain réel et bruit.

3. **Le tick-to-trade est un budget par étage.** Réseau, NIC, décodage, carnet, décision, risque et émission s'additionnent, chacun avec un temps de service et une attente dans une file. Le piège est d'optimiser un étage rapide alors que la queue se forme dans une file en amont ou en aval.

4. **Le pipeline et les branches fixent le coût en cycles.** Exécution dans le désordre, prédiction de branches, IPC et fréquence déterminent le temps réel ; un cycle coûte environ 0,3 ns à 3 GHz. Le piège est de lire la fréquence nominale sans regarder les dépendances, les branches imprévisibles et la fréquence tenue sous charge.

5. **La localité cache est reine.** Une ligne de cache fait 64 octets ; L1, L2, LLC et DRAM sont séparés par des ordres de grandeur. Le piège majeur est le false sharing : deux variables différentes sur la même ligne, écrites par deux cœurs, s'invalident mutuellement et créent des pics.

6. **La pagination est un impôt invisible.** Un TLB miss et un page walk coûtent des dizaines à des centaines de cycles ; les pages de 4 Ko ne couvrent que quelques Mo de TLB. Le piège est de subir des défauts de page, de la compaction ou des shootdowns sur le chemin critique au lieu de préallouer, de pré-toucher et d'utiliser des huge pages.

7. **NUMA détermine où vit la donnée.** Sur un serveur multi-socket, la DRAM distante est plus lente et le first-touch place les pages sur le nœud du CPU qui les écrit le premier. Le piège est d'allouer depuis un thread puis de consommer ailleurs, ou de croire que `mlock` fixe le placement NUMA — il empêche seulement le swap.

8. **L'isolation se construit par soustraction.** Affinité, priorité, `isolcpus`, `nohz_full`, `rcu_nocbs`, routage des IRQ et polling retirent tour à tour migrations, ticks, callbacks et interruptions. Le piège est de croire qu'`isolcpus` suffit : les IRQ, les timers, les IPI et les kthreads peuvent encore toucher le cœur critique.

9. **Fréquence, énergie et sécurité font partie de l'architecture.** P-states, C-states, governor, turbo, uncore, SMT, BIOS et mitigations changent la latence autant que le code. Le piège est de mesurer à froid en turbo puis de subir un throttling, ou de désactiver une mitigation sans décision documentée.

10. **La concurrence coûte cher et se mesure.** Un anneau SPSC, des atomics `acquire`/`release` et un écrivain par donnée coûtent moins qu'un verrou global ou un compteur partagé. Le piège est de se fier à `volatile`, d'ignorer le réordonnancement, ou d'utiliser `perf` et eBPF avec une instrumentation si lourde qu'elle crée la latence observée.

## Le modèle mental en une page

```text
tick venue
  -> réseau / switch          [propagation + files de sortie]
  -> NIC : DMA, ring, IRQ     [RSS, coalescing, NAPI]
  -> PCIe / mémoire NUMA      [nœud local ou distant]
  -> kernel ou bypass         [copies, réveils, polling]
  -> application              [décodage, carnet, décision, risque]
  -> socket / NIC Tx          [qdisc, ring Tx]
  -> ordre venue

horloges : TSC (cycles) | MONOTONIC (durées) | REALTIME (logs) | PHC (ligne)
chaque étage = temps de service + attente dans une file
p99 global ≈ somme des services + la pire file active
```

Le p99 ne se fabrique presque jamais dans le calcul : il vient de l'attente dans une file, d'un réveil tardif, d'une IRQ mal placée ou d'un événement mémoire. Raisonnez toujours en propriétaire de données, de cœur, de nœud NUMA et d'horloge pour chaque étage.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Connaître la topologie | `lscpu -e`, `lstopo`, `numactl -H` | sockets, cœurs, SMT, nœuds, LLC | se fier au nombre de vCPU d'une VM |
| Voir les compteurs CPU | `perf stat -e cycles,instructions,branches,branch-misses,cache-misses` | IPC, misses, migrations, défauts | comparer sans charge ni fréquence identiques |
| Chercher un partage coûteux | `perf c2c record` puis `perf c2c report` | lignes chaudes, false sharing | oublier de pinner les threads |
| Voir les IRQ | `cat /proc/interrupts`, `smp_affinity_list` | IRQ par cœur, déséquilibre | désactiver `irqbalance` sans replacer les IRQ |
| Vérifier le bruit | `cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 60` | écart max entre réveil attendu et réel | mesurer sur un cœur non isolé |
| Vérifier le placement mémoire | `cat /proc/<pid>/numa_maps`, `numastat -p <pid>` | pages locales vs distantes | changer `mbind` après allocation |
| Vérifier les huge pages | `grep -i huge /proc/meminfo`, `/proc/vmstat` | pool, défauts, compaction | réservation trop tardive ou fragmentée |
| Vérifier la fréquence réelle | `turbostat --interval 1`, `cpupower frequency-info` | Bzy_MHz, C-states, throttling | lire `scaling_cur_freq` comme vérité |
| Vérifier les C-states | `cpupower idle-info`, `cpupower monitor` | latence de sortie, résidence | laisser C6 sur un cœur critique |
| Vérifier les mitigations | `cat /sys/devices/system/cpu/vulnerabilities/*` | atténuations actives, coût | désactiver sans analyse de risque |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Optimiser sur la moyenne | p99.9 inchangé, incidents en rafale | mesurer p50/p99/p999/max et la profondeur des files |
| Changer plusieurs réglages à la fois | gain impossible à attribuer, régression cachée | baseline, un changement, répétition, même charge |
| Croire que `isolcpus` isole complètement | jitter par IRQ, ticks, RCU, IPI | déporter IRQ, activer `nohz_full` et `rcu_nocbs`, vérifier |
| Laisser les allocations dans le hot path | page faults, latence non bornée | pools préalloués, pré-touchés, `mlock`, zéro allocation |
| Utiliser `volatile` comme synchronisation | course de données, bug rare | atomics C++ avec `acquire`/`release` ou SPSC correct |
| Allouer puis consommer sur un autre nœud | accès DRAM distants, p99 dégradé | first-touch local, politiques NUMA, vérification `numa_maps` |
| Mesurer avec une instrumentation lourde | observer la latence créée par l'outil | compteurs légers, traces échantillonnées, A/B avec/sans |
## Ce qu'il faut savoir expliquer à l'oral

**Pourquoi la moyenne ne suffit-elle pas en HFT ?** Parce que la performance dépend de la queue : un p99.9 mauvais fait manquer des opportunités même si la médiane est excellente. La latence est une distribution faite de services et d'attentes dans les files.

**Qu'est-ce qu'un false sharing et comment le détecte-t-on ?** Deux cœurs écrivent des variables différentes sur la même ligne de 64 octets, et la cohérence l'invalide en boucle. On l'identifie avec `perf c2c` et on corrige par alignement.

**Pourquoi ne pas utiliser `mlock` pour placer la mémoire sur un nœud ?** `mlock` interdit le swap mais ne change pas le nœud d'allocation. Le placement vient du first-touch et des politiques `mbind`/`set_mempolicy`.

**Pourquoi les pages géantes réduisent-elles la latence ?** Elles couvrent plus de mémoire par entrée TLB et réduisent les TLB misses et page walks. Il faut les réserver tôt et éviter la compaction sur le chemin critique.

**Pourquoi `isolcpus` ne garantit-il pas le déterminisme ?** Parce que les IRQ, softirqs, timers, RCU, NMI et IPI peuvent encore préempter le cœur. L'isolation complète demande plusieurs réglages cohérents et une vérification mesurée.

**Comment choisir entre polling et réveil par IRQ ?** Le polling supprime le réveil et une partie de la variance au prix d'un cœur dédié à 100 %. L'IRQ convient aux flux rares ; la décision dépend du budget, du taux d'arrivée et du coût opérationnel.

**Pourquoi la fréquence réelle peut-elle différer de la fréquence demandée ?** Parce que turbo, limites de puissance, température et nombre de cœurs actifs imposent le throttling. Seuls les compteurs matériels lus par `turbostat` donnent la fréquence effective.

## Mini-scénario

Un serveur de trading voit son p99.9 passer de 20 µs à 400 µs après trente minutes d'ouverture, alors que le CPU moyen est à 40 %.

1. **Qualifier** : noter l'heure, le flux, la charge, les changements récents et vérifier la mesure (même horloge, même point, pas de coordinated omission). Les pics sont périodiques.
2. **Collecter sans perturber** : relever `perf stat` court, `/proc/interrupts`, `turbostat`, `numastat -p`, `numamaps` et les page faults, sans trace lourde.
3. **Former une hypothèse** : `turbostat` montre une fréquence qui chute et des C-states profonds sur le cœur critique ; `/proc/interrupts` y montre une IRQ réseau.
4. **Tester un changement à la fois** : déplacer l'IRQ hors du cœur critique, vérifier la fréquence, puis comparer p50, p99.9, jitter et débit à charge identique.
5. **Corriger la cause** : compléter l'isolation avec `nohz_full`, `rcu_nocbs` et un governor stable, sans toucher aux mitigations ou au BIOS sans décision.
6. **Clore** : documenter baseline, réglage, gain, risques et rollback, puis alerter sur la fréquence réelle et le jitter.

## Si vous ne retenez que cinq choses

La latence en HFT est une distribution dont la queue décide, jamais une moyenne. Chaque étage a un budget et une file : cherchez où l'attente se forme. La donnée doit rester locale au cœur, au cache, au nœud NUMA et à la bonne page. L'isolation est un ensemble cohérent, pas un paramètre magique, et se vérifie sous charge. Aucun réglage ne vaut sans mesure reproductible, coût explicite et procédure de retour.

# Examen final — CPU & HFT en pratique

**Durée conseillée** : 1 h 30 · **Sans documents** pour la partie 1, **avec documents et calculatrice** pour les parties 2 et 3. Les corrigés détaillés sont en **annexe E**.

**Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif n'est pas de mémoriser des commandes, mais de démontrer un raisonnement rigoureux : hypothèse, mesure, interprétation, décision, limites.

## Partie 1 — Questions de compréhension (30 points)

Répondez en 3 à 6 lignes par question, en justifiant.

1. **(3 pts)** Pourquoi une moyenne de latence de 20 µs avec un p99.9 de 5 ms est-elle incompatible avec un système HFT censé être déterministe ? Quelles métriques complémentaires suivriez-vous ?
2. **(3 pts)** Expliquez la *coordinated omission* dans un générateur de charge. Donnez un exemple concret où la distribution mesurée est flatteuse à tort.
3. **(3 pts)** Un compteur global est incrémenté par 8 threads sur 8 cœurs. Le débit s'effondre quand on passe de 1 à 8 threads. Expliquez le mécanisme matériel et proposez deux corrections.
4. **(3 pts)** Pourquoi `memory_order_relaxed` peut-il suffire pour `head`/`tail` dans un anneau SPSC, alors qu'il ne suffit pas pour publier les données d'un message ? Où placer les `release`/`acquire` ?
5. **(3 pts)** Un access pattern aléatoire sur 256 Mo a des `LLC-load-misses` élevés et des `dTLB-load-misses` élevés. Quels leviers actionnez-vous, dans quel ordre, et comment vérifiez-vous l'effet de chacun ?
6. **(3 pts)** Pourquoi `isolcpus=4-7` ne garantit-il pas qu'aucune IRQ n'arrive sur le CPU 4 ? Citez trois mécanismes concurrents et leur parade.
7. **(3 pts)** Expliquez le rôle de `nohz_full` et de `rcu_nocbs`. Pourquoi les deux sont-ils souvent configurés ensemble, et quel est le risque d'une configuration partielle ?
8. **(3 pts)** Vous constatez que la fréquence du serveur passe de 3,8 GHz à vide à 3,1 GHz sous charge continue, avec `core_throttle_count` qui augmente. Quelles sont les causes possibles et quelles décisions prenez-vous ?
9. **(3 pts)** Pourquoi un TLB shootdown peut-il provoquer un pic de latence sur un cœur isolé ? Citez deux opérations applicatives qui peuvent en déclencher un sans que le développeur y pense.
10. **(3 pts)** Un collègue propose de désactiver toutes les mitigations CPU pour « gagner 5 % » sur le serveur de production multi-clients. Rédigez une réponse argumentée en trois points.

## Partie 2 — Analyse et calcul (30 points)

### Exercice 2.1 — Budget de latence (12 points)

Vous disposez des mesures suivantes pour un flux unique, sur un serveur à deux sockets, en colocation avec le venue :

| Étage | p50 | p99 | p99.9 | Commentaire |
|---|---|---|---|---|
| Propagation + switch | 40 µs | 45 µs | 60 µs | fixe par la physique et le réseau |
| Réception NIC (polling) | 2 µs | 3 µs | 5 µs | aucun IRQ sur le cœur critique |
| Décodage | 1 µs | 2 µs | 12 µs | 3 % de messages avec attributs optionnels |
| Mise à jour carnet | 2 µs | 4 µs | 9 µs | structures contiguës |
| Décision | 3 µs | 6 µs | 15 µs | quelques branches et calculs |
| Émission | 2 µs | 3 µs | 20 µs | parfois attend une entrée de TX ring |
| **Total mesuré** | **50 µs** | **63 µs** | **121 µs** | - |

1. **(4 pts)** Que pensez-vous de la somme des percentiles par étage par rapport au percentile du total ? Expliquez pourquoi elles diffèrent.
2. **(4 pts)** Le p99.9 de l'émission (20 µs) attire l'attention. Proposez une hypothèse et une expérience pour la vérifier. Quel indicateur système regarderiez-vous ?
3. **(4 pts)** L'exigence métier est un p99.9 de 100 µs pour le tick-to-trade logiciel. Proposez deux actions prioritaires et estimez leur effet attendu, sans promettre de chiffre ferme.

### Exercice 2.2 — Cache et cohérence (10 points)

Deux threads, sur deux cœurs physiques, traitent chacun leurs messages entrants. Chaque thread incrémente un compteur de messages dans un tableau `uint64_t counters[2]`, et tous les 1 000 messages, il met à jour un compteur partagé `std::atomic<uint64_t> total` avec `fetch_add(1, relaxed)`.

1. **(3 pts)** Identifiez les deux sources de contention et expliquez le mécanisme matériel pour chacune.
2. **(4 pts)** Proposez une structure de données et une stratégie de mise à jour qui éliminent ou réduisent fortement ces contentions, sans changer la sémantique globale (`total` doit refléter exactement le nombre de mises à jour, `counters[i]` le nombre de messages du thread i).
3. **(3 pts)** Comment vérifieriez-vous que votre correction a bien eu un effet, et quelles réserves auriez-vous sur la mesure ?

### Exercice 2.3 — First-touch et NUMA (8 points)

Un service démarre, alloue un buffer de 4 Go dans le thread principal épinglé sur le nœud 0, l'initialise, puis crée 4 threads de traitement épinglés sur les nœuds 0 et 1. En production, les threads du nœud 1 ont une latence mémoire plus élevée que les autres.

1. **(4 pts)** Expliquez le mécanisme et proposez trois corrections possibles avec leurs avantages et inconvénients.
2. **(4 pts)** Comment vérifieriez-vous le placement réel des pages avant et après correction ? Quelles commandes utilisez-vous, et quel indicateur vous paraît le plus fiable ?

## Partie 3 — Études de cas (40 points)

### Cas 1 — Le carnet qui « rame le vendredi soir » (20 points)

Un service de tenue de carnet traite les mises à jour d'un instrument très liquide. La latence p99.9 passe de 80 µs en journée à 2 ms lors des pics d'activité du vendredi soir. Le débit de messages est multiplié par 4 pendant ces pics. Le CPU par cœur montre des migrations, des context switches, des IRQ réseau concentrées sur les cœurs de traitement, et `perf stat` indique une hausse des `LLC-load-misses`, des `dTLB-load-misses` et des `page-faults`. `turbostat` montre la fréquence qui passe de 3,6 à 3,0 GHz. `/proc/interrupts` montre que l'IRQ de la NIC tombe sur le cœur 6, qui exécute aussi un des threads de carnet. Les buffers sont alloués dynamiquement avec `std::vector` qui grandit pendant la journée.

**Questions** :

1. **(6 pts)** Identifiez au moins cinq facteurs explicatifs distincts et classez-les par ordre de plausibilité. Justifiez.
2. **(7 pts)** Proposez un plan d'investigation ordonné, avec les commandes et les précautions pour ne pas perturber la production.
3. **(7 pts)** Proposez un plan d'action priorisé (correctifs à court terme, changements structurels, prévention), en précisant pour chaque action le gain attendu, le coût et le risque.

### Cas 2 — Le passage à 2 Mo qui ne tient pas ses promesses (20 points)

Une équipe active `MADV_HUGEPAGE` sur des buffers de 1 Go et observe une amélioration moyenne, mais des pics de latence imprévisibles de plusieurs millisecondes pendant les heures de forte activité. `khugepaged` tourne, `compact_stall` augmente, `/proc/vmstat` montre des `thp_fault_alloc` élevés et `numastat` montre des HugePages réparties inégalement entre les nœuds. Le système tourne dans un conteneur avec une limite mémoire, sur un nœud NUMA dont la mémoire est très fragmentée par d'autres services.

**Questions** :

1. **(5 pts)** Expliquez pourquoi les pages géantes peuvent améliorer la moyenne tout en dégradant la queue.
2. **(5 pts)** Pourquoi le contexte conteneur et la fragmentation rendent-ils le comportement de THP difficile à maîtriser ?
3. **(5 pts)** Comparez deux stratégies : (a) THP avec `MADV_HUGEPAGE` et pré-touche au démarrage, (b) pool hugetlbfs explicite. Avantages, inconvénients, prérequis opérationnels.
4. **(5 pts)** Rédigez une recommandation opérationnelle en cinq points maximum, incluant la mesure et le plan de rollback.

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Diagnostic | Affirmations sans mécanisme | Mécanismes corrects, hypothèses claires | Hiérarchise, relie les couches, identifie les limites |
| Mesure | Aucune métrique ou métrique inadaptée | Métriques pertinentes, protocole simple | Protocole contrôlé, queues, biais, coût de l'outil |
| Correction | Solution unique non justifiée | Plusieurs options, arbitrages | Décision argumentée, risque, réversibilité, prévention |
| Sécurité | Ignorée | Mentionnée | Intégrée aux arbitrages, pas de raccourci dangereux |
| Communication | Confus | Claire | Synthétique, priorisée, actionnable |

> **Consigne de correction** : toute réponse qui propose une optimisation sans mesure, ou qui désactive une protection de sécurité sans analyse de risque documentée, ne peut pas obtenir la note maximale sur le critère concerné.

# Annexe A — Glossaire

| Terme | Définition opérationnelle |
|---|---|
| **Acquire / Release** | Ordres mémoire C++ : `release` publie les écritures précédentes, `acquire` garantit que les écritures publiées sont visibles avant les accès suivants. |
| **Affinité (CPU)** | Contrainte imposant qu'un thread s'exécute sur un ensemble de CPU donnés (`sched_setaffinity`, `taskset`). |
| **Anneau (ring buffer)** | File circulaire de taille fixe ; en version SPSC, un seul producteur et un seul consommateur évitent les verrous. |
| **Backpressure** | Politique appliquée quand une file est pleine : bloquer, abandonner des messages, ralentir l'amont ou alerter. |
| **Bandwidth (bande passante mémoire)** | Débit de transfert entre mémoire et CPU ; à ne pas confondre avec la latence. |
| **Batch** | Regroupement de plusieurs messages ou opérations pour amortir un coût fixe (publication, syscall, branche). |
| **Bimodal** | Distribution de latence présentant deux modes (par exemple rapide et lent), souvent révélatrice d'un chemin alternatif ou d'un événement périodique. |
| **Branche imprévisible** | Branche dont le résultat ne peut être prédit par le prédicteur matériel, provoquant un vidage partiel du pipeline. |
| **Busy-poll** | Attente active d'un événement (paquet, message) sans dormir, pour supprimer le coût de réveil et d'ordonnancement. |
| **Cache line (ligne de cache)** | Unité de transfert des caches, généralement 64 octets sur x86 ; deux variables sur la même ligne peuvent se partager involontairement. |
| **C-state** | État de veille d'un cœur (C0 actif, C1 halt, C6 profond) ; plus l'état est profond, plus le réveil est lent. |
| **CCD / CCX** | Bloc de cœurs partageant notamment la LLC chez AMD ; la localité intra-CCD est meilleure. |
| **CFS / EEVDF** | Ordonnanceur Linux pour les tâches normales (`SCHED_OTHER`) ; EEVDF a succédé à CFS dans les noyaux récents. |
| **Cache cohérence** | Ensemble de protocoles (MESI, MOESI, etc.) garantissant une vue cohérente de la mémoire malgré les caches privés. |
| **Colocation** | Placement d'un serveur à proximité physique de l'infrastructure de marché (même centre de données, même cage). |
| **Compaction mémoire** | Réorganisation des pages pour former des blocs contigus (utile pour les huge pages) ; peut bloquer et créer des pics. |
| **Coordinated omission** | Biais de mesure où les événements retardés ou manqués ne sont pas comptés dans la distribution, ce qui flatte la queue. |
| **COW (copy-on-write)** | Copie paresseuse d'une page mémoire lors d'une écriture après `fork` ; provoque des défauts de page au premier accès. |
| **Déterminisme** | Propriété d'un système dont la latence reste bornée et reproductible malgré les perturbations ; jamais absolue sur un OS généraliste. |
| **DPDK / kernel bypass** | Bibliothèques ou modes permettant de piloter la NIC depuis l'espace utilisateur en contournant une partie de la pile noyau. |
| **False sharing** | Accès concurrents à des variables *différentes* situées sur la même ligne de cache, provoquant des invalidations mutuelles. |
| **First-touch** | Allocation physique d'une page au premier accès, sur le nœud NUMA du CPU qui écrit ; détermine le placement réel. |
| **Fréquence de base / boost** | Fréquence nominale garantie et fréquence maximale dynamique (turbo/boost), dépendante de la charge, de la température et des limites de puissance. |
| **Huge page (2 Mo / 1 Go)** | Page mémoire de grande taille qui réduit le nombre d'entrées TLB nécessaires et donc les TLB misses. |
| **HugeTLB / hugetlbfs** | Pool de pages géantes pré-réservées et mappées explicitement, plus déterministe que THP. |
| **Interrupt (IRQ)** | Signal matériel provoquant l'exécution d'un gestionnaire d'interruption sur un CPU ; déplaçable via l'affinité d'IRQ. |
| **IOMMU** | Unité de traduction des adresses DMA ; `iommu=pt` permet un mode passthrough pour certains périphériques. |
| **IPC (instructions par cycle)** | Rapport instructions/cycles ; utile mais ambigu (un IPC élevé peut refléter des cycles d'attente). |
| **Jitter** | Variation de la latence autour de sa valeur attendue ; la queue et le jitter comptent plus que la moyenne. |
| **Kernel bypass** | Voir DPDK / kernel bypass. |
| **LLC** | *Last-level cache*, souvent L3, partagé par plusieurs cœurs ; sa portée et son inclusivité varient selon le CPU. |
| **`mbind` / `set_mempolicy`** | Appels Linux fixant la politique NUMA d'une plage ou du thread (`MPOL_BIND`, `MPOL_PREFERRED`, `MPOL_INTERLEAVE`, etc.). |
| **MESI / MOESI** | Protocoles d'états de lignes de cache (Modified, Exclusive, Shared, Invalid, Owned). |
| **Mitigations** | Correctifs matériels/logiciels contre les attaques de type Spectre/Meltdown (KPTI, IBRS, retpoline, etc.) ; coût variable sur les transitions. |
| **`mlock` / `mlockall`** | Verrouillage de pages en RAM pour empêcher le swap et l'expulsion ; ne fixe pas le placement NUMA. |
| **mmap** | Projection d'un fichier ou de mémoire anonyme dans l'espace virtuel ; défauts de page et page cache possibles. |
| **NIC** | Carte réseau ; son placement PCIe, son pilote, ses files et son mode de polling/IRQ déterminent la latence d'ingestion. |
| **`nohz_full`** | Mode sans tick pour des CPU isolés exécutant un seul thread ; réduit les interruptions de timer. |
| **NPS / SNC** | Modes de découpage NUMA d'un socket (AMD NPS, Intel SNC) qui changent la granularité et les distances mémoire. |
| **NUMA** | Architecture mémoire non uniforme : chaque socket a ses contrôleurs et banques ; les accès distants sont plus lents. |
| **Page fault** | Exception déclenchée lors d'un accès à une page non mappée ou non résidente ; mineur (résidence à établir) ou majeur (I/O disque). |
| **Page walk** | Parcours des tables de pages par le matériel pour traduire une adresse virtuelle en l'absence d'entrée TLB. |
| **P-state / HWP** | État fréquence/tension ; HWP (Intel Speed Shift) permet au matériel de gérer les transitions plus finement. |
| **Percentile (p99, p99.9)** | Valeur en dessous de laquelle se situent 99 % / 99,9 % des observations ; mesure de la queue d'une distribution. |
| **Prefetch** | Chargement anticipé d'une ligne de cache, par le matériel (motifs réguliers) ou par instruction logicielle. |
| **`rcu_nocbs`** | Déport des callbacks RCU hors des CPU listés, pour éviter des réveils sur les cœurs isolés. |
| **RFO** | *Read For Ownership* : lecture d'une ligne en vue de l'écrire exclusivement, déclenchant l'invalidation des autres copies. |
| **SCHED_DEADLINE** | Classe d'ordonnancement Linux basée sur un budget d'exécution et une échéance par période. |
| **SCHED_FIFO** | Ordonnancement temps réel POSIX : un thread de priorité donnée s'exécute jusqu'à ce qu'il bloque ou cède à une priorité supérieure. |
| **SMT** | Simultaneous multithreading : deux threads logiques partagent les ressources d'un cœur physique. |
| **SPSC / MPMC** | Single-producer single-consumer / multi-producer multi-consumer : modèles de files concurrentes de complexités très différentes. |
| **Swap** | Espace d'échange sur disque ; indésirable pour un système à faible latence (défauts majeurs, latence imprévisible). |
| **TMA (top-down)** | Méthode d'analyse des compteurs CPU classant le temps en frontend, backend, bad speculation, retiring. |
| **THP** | *Transparent Huge Pages* : allocation automatique par le noyau de pages de 2 Mo lorsque c'est possible. |
| **Tick** | Interruption périodique de l'ordonnanceur ; `nohz`/`nohz_full` la suppriment sur les CPU inactifs ou isolés. |
| **TLB** | Cache matériel des traductions d'adresses ; sa portée est limitée, d'où l'intérêt des huge pages. |
| **TLB shootdown** | Invalidation des traductions TLB sur plusieurs cœurs via IPI après modification des tables de pages. |
| **TSC** | *Time Stamp Counter* x86, compteur de cycles ; utile pour mesurer, à condition de vérifier stabilité et synchronisation. |
| **Turbo / throttling** | Augmentation opportuniste de fréquence puis réduction sous contraintes thermiques/électriques ; source d'incertitude. |
| **`turbostat`** | Outil Intel mesurant fréquences réelles, C-states, consommation et températures. |
| **Uncore** | Partie du CPU hors cœurs (LLC, contrôleurs mémoire, interconnexions) ; sa fréquence influe aussi sur la latence. |
| **Volatile** | Qualificatif C/C++ empêchant certaines optimisations d'accès, mais sans garantie d'atomicité ni de synchronisation inter-threads. |
| **Warm-up** | Phase d'échauffement des caches, du TLB, du code et des files avant de mesurer ou de trader. |

# Annexe B — Checklists et modèles

## B.1 Checklist d'audit d'un serveur de latence

**Matériel et firmware**

- [ ] Modèle CPU exact, nombre de cœurs/threads, SMT actif ou non, microcode, révision.
- [ ] Nombre de sockets, topologie NUMA (`numactl -H`), mode NPS/SNC, distances.
- [ ] Fréquence de base, fréquence maximale, enveloppe thermique, refroidissement.
- [ ] Mémoire : quantité, canaux peuplés, vitesse, erreurs ECC, alignement des barrettes.
- [ ] Cartes réseau : modèle, firmware, pilote, interface PCIe (socket/CCD), SR-IOV/VF.
- [ ] BIOS/UEFI : version, profil d'alimentation, turbo, C-states, SMT, VT-d/IOMMU, Secure Boot, ventilation.
- [ ] Accès BMC/IPMI : réseau dédié, authentification forte, journalisation, firmware à jour.

**Noyau et système**

- [ ] Version du noyau, paramètres de boot (`/proc/cmdline`), `isolcpus`, `nohz_full`, `rcu_nocbs`, `irqaffinity`, C-states.
- [ ] Governor, `intel_pstate`/`amd-pstate`, EPP, turbo, fréquence observée sous charge.
- [ ] THP (mode, defrag), `khugepaged`, HugePages (pool total/libre/par nœud), overcommit.
- [ ] Swap activé ? `swappiness`, `mlock` limites (`RLIMIT_MEMLOCK`, systemd), `numa_balancing`.
- [ ] `irqbalance` actif ou configuré ; affinité des IRQ de la NIC, du stockage, des timers.
- [ ] Tâches système et kthreads susceptibles de s'exécuter sur les cœurs critiques.
- [ ] Profils `tuned`, limites systemd, services non essentiels désactivés.
- [ ] Journalisation, sauvegardes, supervision : coût et placement.
- [ ] État des mitigations CPU, politique de sécurité, mises à jour.

**Application**

- [ ] Affinité des threads, priorités, politique d'ordonnancement, `mlock`.
- [ ] Placement NUMA des buffers, first-touch, pools pré-alloués, absence d'allocation dynamique dans le hot path.
- [ ] Taille et alignement des structures chaudes, absence de false sharing, files SPSC bornées.
- [ ] Appels système sur le hot path, E/S, logs, exceptions, verrous.
- [ ] Horodatage, mesure bout en bout, coordinated omission, warm-up, gestion des pics.
- [ ] Mécanisme de backpressure, reprise, réconciliation, limites de risque.
- [ ] Plan de déploiement/rollback, version du binaire et de la configuration, tests post-démarrage.

## B.2 Checklist de déploiement

- [ ] Binaire reproductible, empreinte publiée, dépendances vérifiées.
- [ ] Configuration versionnée et validée (fréquence, isolation, THP, IRQ, limites).
- [ ] BIOS/firmware identique à la référence testée (ou écart documenté).
- [ ] Démarrage : services essentiels seuls, affinité vérifiée, mémoire verrouillée, pages pré-touchées, warm-up effectué.
- [ ] Vérifications post-démarrage automatisées : `taskset -pc`, `mlock`, `numastat`, `/proc/interrupts`, horloge, files, connexions.
- [ ] Supervision branchée : latences, pertes, files, température, fréquence, erreurs NIC.
- [ ] Rollback prêt : version précédente, configuration précédente, procédure testée.
- [ ] Fenêtre de déploiement, communication, responsabilités.

## B.3 Runbook d'incident « pics de latence »

1. **Qualifier** : depuis quand, à quelle fréquence, quelle métrique, quel impact (ordres retardés/rejetés, perte, dégradation), corréler avec les changements récents.
2. **Sécuriser** : si un risque de trading existe, appliquer la politique de mode sûr/préserver les journaux et les traces minimales.
3. **Collecter sans aggraver** : métriques agrégées par cœur, `turbostat`, `perf stat` court, `trace-cmd`/`bpftrace` ciblé, `dmesg`, état réseau, sans lancer de profileur lourd sur le hot path.
4. **Identifier la couche** : réseau/venue, IRQ/ordonnanceur, fréquence/thermique, mémoire/TLB/THP, allocation, verrou, code applicatif, mesure biaisée.
5. **Hypothèse et test** : un seul changement à la fois si possible, comparer avec une baseline, répéter.
6. **Corriger/mitiger** : appliquer le correctif ou la mitigation (routage IRQ, rollback, redémarrage contrôlé, ajustement de configuration), avec validation.
7. **Clore** : cause racine, chronologie, impact, actions, prévention, mise à jour des runbooks et des tests.

## B.4 Modèle de rapport de mesure

```text
Titre :
Date / auteur / commit :
Question :
Hypothèse :

Environnement
- Machine / VM, CPU, microcode, BIOS, noyau, versions des bibliothèques
- Topologie NUMA, SMT, NIC, pilotes
- Configuration : governor, turbo, C-states, isolcpus/nohz_full, THP, IRQ, tuned

Charge
- Type, taille des messages, débit moyen/pointe, durée, warm-up, données

Protocole
- Points de mesure, horloge, ordonnancement des variantes, répétitions
- Outils et surcoût estimé de l'instrumentation

Résultats
- Tableaux : p50, p99, p99.9, p99.99, max par étage et de bout en bout
- Débit, pertes, occupation des files
- Compteurs CPU/mémoire/IRQ/ordonnanceur significatifs

Analyse
- Où est la queue ? Causes identifiées, hypothèses restantes
- Limites de la mesure, facteurs non contrôlés

Décision
- Action, gain observé, coût, risque, réversibilité
- Prochaine expérience
```

## B.5 Modèle de budget tick-to-trade

| Étage | p50 cible | p99 cible | p99.9 cible | Mesuré p50 | Mesuré p99 | Mesuré p99.9 | Écart / cause |
|---|---|---|---|---|---|---|---|
| Propagation + switch | | | | | | | |
| Réception NIC | | | | | | | |
| Décodage | | | | | | | |
| Carnet / état | | | | | | | |
| Décision / risque | | | | | | | |
| Encodage + émission | | | | | | | |
| **Bout en bout** | | | | | | | |

Règles : les cibles par étage ne s'additionnent pas arithmétiquement pour donner un percentile global ; mesurez toujours le total de bout en bout. Laissez une marge explicite pour les rafales, les événements système et la variabilité matérielle. Documentez la définition exacte des points de mesure (timestamp matériel NIC, timestamp logiciel, etc.).

# Annexe C — Bibliographie et sources primaires

Les sources primaires (manuels constructeurs, documentation du noyau, spécifications) priment sur les articles de blog, souvent datés ou simplifiés. Vérifiez toujours la version et la date.

## Manuels et documentation constructeur

- **Intel 64 and IA-32 Architectures Software Developer's Manual** (SDM), volumes 3A/3B/3C : pagination, caches, cohérence, MSR, performances. Publication et mises à jour régulières sur le site Intel Developer.
- **Intel Intrinsics Guide** : référence des instructions SIMD et des intrinsics ; utile pour le prefetch, les stores non temporels, `rdtscp`.
- **AMD64 Architecture Programmer's Manual**, volumes 1-3 : architecture, pagination, caches, `MONITOR`/`MWAIT`, MSR ; les modes NPS et la topologie EPYC sont aussi documentés dans les guides de tuning AMD (EPYC Tuning Guide, selon génération).
- **ARM Architecture Reference Manual** et *Arm Neoverse* tuning guides, pour les architectures ARM et le modèle mémoire faible.
- **Documentation des cartes réseau** (Mellanox/NVIDIA ConnectX, Intel E810, Solarflare/Xilinx Onload) : timestamps matériels, RSS/RFS, SR-IOV, VFIO, modes de polling ; les manuels et release notes du pilote sont la référence.

## Livres

- **Brendan Gregg**, *Systems Performance: Enterprise and the Cloud*, 2e édition, Pearson, 2020. Méthodologie USE, CPU, mémoire, réseau, outils Linux, traces.
- **Brendan Gregg**, *BPF Performance Tools*, Addison-Wesley, 2019. `bpftrace`, eBPF, traçage en production.
- **Ulrich Drepper**, *What Every Programmer Should Know About Memory*, 2007. Référence classique sur la hiérarchie mémoire, caches, cohérence, prefetch ; certaines parties (matériel, coûts) ont évolué depuis, mais les mécanismes restent utiles.
- **Agner Fog**, manuels de microarchitecture, optimisation C++ et instruction tables (agner.org/optimize). Très détaillés sur les caches, le pipeline et les latences d'instructions.
- **Denis Bakhvalov**, *Performance Analysis and Tuning on Modern CPUs*, 2020 (édition en ligne). Méthodes top-down, compteurs, étude de cas.
- **Anthony Williams**, *C++ Concurrency in Action*, 2e édition, Manning, 2019. Modèle mémoire, atomics, files, conception concurrente.
- **Maurice Herlihy, Nir Shavit**, *The Art of Multiprocessor Programming* : verrous, files concurrentes, consensus, algorithmes sans verrou.
- **Paul McKenney**, *Is Parallel Programming Hard, And, If So, What Can You Do About It?* : RCU, mémoire, concurrence, gratuit en ligne.
- **Daniel P. Bovet, Marco Cesati**, *Understanding the Linux Kernel* (éditions anciennes) : pour les mécanismes de pagination et d'ordonnancement, à compléter par la documentation récente du noyau.
- **Martin Kleppmann**, *Designing Data-Intensive Applications* : pour le contexte système distribué, la cohérence et les compromis, en complément.

## Documentation du noyau Linux et outils

- **Documentation du noyau** (`docs.kernel.org`) : `admin-guide/`, `scheduler/`, `vm/`, `trace/`, `RCU/`, `cputopology`, `isolcpus`, `nohz_full`, `cgroup-v2`, `damon`, `mm/`.
- **Pages de manuel** (man7.org) : `perf`, `numactl`, `numastat`, `taskset`, `chrt`, `sched(7)`, `membarrier(2)`, `mbind(2)`, `set_mempolicy(2)`, `mlock(2)`, `madvise(2)`, `mmap(2)`, `perf_event_open(2)`, `io_uring(7)`.
- **perf wiki** : tutoriels, événements, exemples `perf stat`, `perf record`, `perf c2c`, `perf mem`.
- **`trace-cmd` et `ftrace`** : documentation du noyau et pages de manuel ; `Documentation/trace/`.
- **`bpftrace`** : repository et documentation officielle (bpftrace), exemples de one-liners.
- **`iptraf-ng`/`ethtool`/`iproute2`/`ss`** : pages de manuel et documentation des distributions.
- **systemd** : `systemd.resource-control(7)`, `systemd.exec(7)` pour `LimitMEMLOCK`, `CPUAffinity`, `AllowedCPUs`, cgroups.

## Modèle mémoire et langages

- **ISO/IEC 14882 (C++)**, chapitre *Multi-threaded executions and data races* et `atomics` ; brouillons publics sur `eel.is/c++draft`.
- **cppreference.com** : `std::memory_order`, `std::atomic`, `std::atomic_thread_fence`, `std::jthread`, `std::barrier`, `std::latch` ; références pratiques mais vérifier le standard applicable.
- **Programmation Linux** : `man 7 pthreads`, `pthread_setaffinity_np`, `pthread_attr_setinheritsched`, `sched_setattr`, `sched(7)` ; `seccomp`, capabilities, `prctl`, pour les aspects sécurité et privilèges.
- **Go, Java, Rust** : les modèles mémoire de ces langages (Rust `std::sync::atomic`, `Ordering` ; Java JMM ; Go memory model) ne se transposent pas directement au C++ ; lisez les spécifications du langage utilisé.

## Articles et conférences

- **Gil Tene**, *How NOT to Measure Latency* (talk et articles associés) : coordinated omission, percentiles, mesure de la queue.
- **Paul E. McKenney**, articles et talks sur RCU, `nohz_full`, le déterminisme Linux et *real-time*.
- **Andreia Oportot / équipes performance Intel et AMD**, *tuning guides* Serveur, publications sur les topologies NPS, le cache et les interconnexions.
- **Brendan Gregg**, site et blog (brendangregg.com) : méthodologie, outils, études de cas.
- **LWN.net** : articles de fond sur l'ordonnancement (EEVDF), la mémoire, les cgroups, les noyaux temps réel ; bonne source pour comprendre les évolutions.
- **Papers de microarchitecture** : actes ISCA/MICRO/HPCA sur les caches, le prefetch, les TLB et les interconnexions ; pour aller au-delà des manuels constructeurs.
- **Blogs de places de marché et de fournisseurs HFT** : à lire avec prudence (contexte commercial, versions, matériel) ; utiles pour des ordres de grandeur et des retours d'expérience.

## Normes, sécurité et conformité

- **NIST SP 800-53 / 800-190** (sécurité des systèmes et des conteneurs) pour le vocabulaire de conformité ; **CIS Benchmarks** pour Linux et Kubernetes.
- **Documentation des vulnérabilités CPU** : `/sys/devices/system/cpu/vulnerabilities/`, notes constructeurs et noyau (Spectre/Meltdown, MDS, L1TF, Retbleed, etc.) ; les pages `Documentation/admin-guide/hw-vuln/` du noyau sont la référence d'exploitation.
- **PTP/IEEE 1588**, **NTP** : pour la synchronisation d'horloges et la mesure de bout en bout ; les documents de la NIC et du switch précisent les capacités de timestamping matériel.

> **Méthode de lecture** : quand un article et un manuel constructeur se contredisent, le manuel et la mesure sur le matériel cible priment. Notez la date, la version du CPU, du microcode, du noyau et des bibliothèques : une optimisation valable sur une génération peut être contre-productive sur la suivante.

# Annexe D — Formulaire, ordres de grandeur et aide-mémoire

## D.1 Ordres de grandeur (à vérifier sur votre matériel)

| Élément | Ordre de grandeur | Remarque |
|---|---|---|
| Cycle CPU à 3 GHz | ≈ 0,33 ns | 1 µs ≈ 3 000 cycles |
| L1 data | 4-6 cycles | taille typique 32-64 Ko |
| L2 | 12-18 cycles | 0,5-2 Mo |
| L3 / LLC | 40-80 cycles | 16-128 Mo, partagée |
| DRAM locale | 80-130 ns | ≈ 200-400 cycles |
| DRAM distante (NUMA) | 130-250 ns | selon interconnect |
| Ligne de cache x86 | 64 octets | parfois secteurs de 32 |
| Page standard | 4 Ko | 64 lignes de cache |
| Huge page | 2 Mo / 1 Go | TLB et pagination |
| Portée TLB 4 Ko | quelques Mo | ~1 500-2 000 entrées STLB |
| Portée TLB 2 Mo | plusieurs Go | ~2 000 × 2 Mo |
| TLB miss + page walk | dizaines à centaines de cycles | selon localité des tables |
| Propagation fibre | ≈ 5 µs/km | aller simple, indice ~1,47 |
| Changement de contexte | ~1-5 µs | variable, mitigations comprises |
| Appel système simple | ~0,1-1 µs | variable, KPTI/spectre |
| Ping-pong entre cœurs | dizaines à centaines de ns | intra-socket vs inter-socket |

## D.2 Formules utiles

- **Latence d'un étage** : $\Delta t = t_{\text{sortie}} - t_{\text{entrée}}$, mesurée avec la même horloge ou des horloges synchronisées.
- **Débit** : $D = N / \Delta T$ ; pour une file, $D \le 1 / (t_{\text{prod}} + t_{\text{cons}})$ en pipeline strictement séquentiel, davantage avec parallélisme.
- **Cycles par accès** : $C = (\text{TSC}_{\text{fin}} - \text{TSC}_{\text{début}}) / N_{\text{accès}}$, à fréquence TSC connue et stable.
- **Part de messages perdus** : $(N_{\text{émis}} - N_{\text{reçus}}) / N_{\text{émis}}$, à surveiller en cas de rafale.
- **Portée TLB approximative** : $\text{entrées TLB} \times \text{taille de page}$.
- **Temps de propagation** : $t \approx d / v$ avec $v \approx c / n$ dans la fibre ($n \approx 1,47$, soit ≈ 204 000 km/s, ≈ 4,9 µs/km).
- **Little's law** : $L = \lambda W$ (nombre moyen dans le système = débit × temps de séjour), utile pour dimensionner les files et détecter l'accumulation.
- **Capacité d'un anneau** : avec des indices monotones, nombre d'éléments = `head - tail` ; libre = `N - (head - tail)`. Attention au mod 2^64 en théorie.

## D.3 Aide-mémoire des commandes

**Topologie et matériel**

```bash
lscpu; lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE; lscpu -C
numactl -H; numastat; numastat -m; numastat -p <pid>
lstopo-no-graphics 2>/dev/null || lstopo
lspci -vvv | grep -i -E 'ethernet|network|infiniband' -A3
ethtool -i <if>; ethtool -k <if>; ethtool -l <if>; ethtool -x <if>
dmidecode -t bios -t system -t memory   # root
cat /proc/cmdline; uname -a
grep -m1 'model name' /proc/cpuinfo; grep -m1 microcode /proc/cpuinfo
```

**Affinité et ordonnancement**

```bash
taskset -pc <pid>; taskset -c 4-7 ./app
chrt -f -p 80 <pid>; chrt -f 80 ./app
sched_setaffinity(pid, ...); pthread_setaffinity_np(...)
ps -eo pid,psr,cls,rtprio,pcpu,comm --sort=-rtprio
cat /sys/devices/system/cpu/cpu4/topology/thread_siblings_list
cat /sys/devices/system/cpu/isolated; cat /sys/devices/system/cpu/nohz_full
```

**Fréquence, énergie, thermique**

```bash
cpupower frequency-info; cpupower frequency-set -g performance
cpupower idle-info; cpupower monitor
cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | sort | uniq -c
cat /sys/devices/system/cpu/intel_pstate/no_turbo
cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference
turbostat --interval 1
cat /sys/class/thermal/thermal_zone*/temp
cat /sys/devices/system/cpu/cpu*/thermal_throttle/*_throttle_count
```

**Mémoire, NUMA, huge pages**

```bash
cat /proc/meminfo | grep -i -E 'mem|huge|swap'
cat /proc/sys/vm/overcommit_memory; cat /proc/sys/vm/swappiness
cat /proc/sys/kernel/numa_balancing
cat /sys/kernel/mm/transparent_hugepage/enabled; cat /sys/kernel/mm/transparent_hugepage/defrag
cat /proc/sys/vm/nr_hugepages; cat /proc/sys/vm/nr_overcommit_hugepages
grep -i huge /sys/devices/system/node/node*/meminfo
grep -E 'Vm|Hugetlb|AnonHuge|Rss' /proc/<pid>/smaps_rollup
cat /proc/<pid>/numa_maps
cat /proc/vmstat | grep -E 'thp_|compact|numa_|pgfault|pgmajfault'
```

**Interruptions et bruit**

```bash
cat /proc/interrupts; cat /proc/softirqs
cat /proc/irq/<n>/smp_affinity_list
systemctl status irqbalance
cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 60
trace-cmd record -e sched_switch -e sched_wakeup -e irq_handler_entry -e softirq_entry -- sleep 10
trace-cmd report
perf sched latency; perf sched timehist
```

**Mesure et profilage**

```bash
perf stat -e cycles,instructions,branches,branch-misses,cache-misses,LLC-load-misses,dTLB-load-misses,context-switches,cpu-migrations,page-faults -- taskset -c 4 ./app
perf record -F 999 -g --call-graph dwarf -- ./app; perf report --stdio
perf annotate --symbol=fn --stdio
perf c2c record -- ./app; perf c2c report --stdio
perf mem record -- ./app; perf mem report --stdio
strace -c -f ./app
bpftrace -e '...'
```

**Réseau et files**

```bash
ip -s link show <if>; ss -s; ss -tinp
ethtool -S <if> | head -50
cat /sys/class/net/<if>/queues/rx-*/rps_cpus; cat /sys/class/net/<if>/queues/tx-*/xps_cpus
sysctl net.core.busy_poll net.core.busy_read net.core.rmem_max net.core.wmem_max
```

**Sécurité et intégrité**

```bash
cat /sys/devices/system/cpu/vulnerabilities/*
dmesg -T | tail -50
journalctl -k --since '1 hour ago'
```

## D.4 Fichiers et paramètres clés

| Fichier / paramètre | Rôle |
|---|---|
| `/sys/devices/system/cpu/isolated` | CPU retirés de l'ordonnanceur général |
| `/sys/devices/system/cpu/nohz_full` | CPU en mode sans tick |
| `/sys/devices/system/cpu/cpu*/cpufreq/scaling_governor` | Governor de fréquence |
| `/sys/devices/system/cpu/intel_pstate/no_turbo` | Désactivation turbo Intel |
| `/sys/devices/system/cpu/cpu*/cpuidle/state*/` | États C et statistiques |
| `/sys/kernel/mm/transparent_hugepage/enabled` | Mode THP global |
| `/proc/sys/vm/nr_hugepages` | Pool de huge pages (ou par nœud) |
| `/proc/sys/kernel/numa_balancing` | Migration automatique NUMA |
| `/proc/sys/vm/swappiness` | Tendance au swap |
| `/proc/<pid>/smaps_rollup` | Résumé mémoire par mapping |
| `/proc/<pid>/numa_maps` | Placement NUMA détaillé |
| `/proc/interrupts`, `/proc/irq/*/smp_affinity_list` | IRQ et affinité |
| `/proc/vmstat` | Compteurs mémoire, THP, NUMA |
| `/sys/devices/system/cpu/vulnerabilities/` | Mitigations actives |

## D.5 Règles de décision rapides

- **Latence moyenne bonne, queue mauvaise** → chercher les événements périodiques/rares, l'isolation, les IRQ, la fréquence, la mémoire, la mesure (coordinated omission).
- **CPU bas mais latence haute** → attente (verrou, I/O, réveil, réseau) ou mauvaise mesure ; corréler scheduling/block/net.
- **Cache misses élevés** → vérifier la localité, la taille des structures, le false sharing (`perf c2c`), le prefetch, le THP/TLB.
- **TLB misses élevés** → huge pages, accès aléatoire, portée du TLB, first-touch NUMA.
- **Pics après démarrage** → défauts de page, allocations, compaction/khugepaged, warm-up incomplet.
- **Dégradation progressive** → fuite, fragmentation, fréquence/thermique, file qui grossit, logs.
- **Résultats instables** → bruit, ordonnancement des essais, charge de fond, hyperviseur ; randomiser et répéter.

# Annexe E — Corrigés des TP et de l'examen

> **Avertissement sur les corrigés de TP** : les valeurs numériques exactes dépendent du CPU, du microcode, du noyau, de la charge et de la configuration. Les corrigés donnent la **démarche**, les **ordres de grandeur attendus** et les **pièges** ; un TP est réussi si la mesure est reproductible et l'explication cohérente, pas si le chiffre correspond à un exemple.

## E.1 TP 1 — Banc de mesure de latence et histogramme

**Attendu** : un programme qui mesure une opération (par exemple un accès mémoire ou un traitement de message) sur un grand nombre d'itérations, avec :

- horodatage par `rdtscp` ou `clock_gettime(CLOCK_MONOTONIC_RAW)`, jamais `gettimeofday` pour les durées ;
- stockage des échantillons dans un tableau pré-alloué (pas de `vector::push_back` non réservé pendant la mesure), ou histogramme à buckets logarithmiques pour limiter la mémoire ;
- suppression des optimisations par `asm volatile` sur le résultat ou impression d'une somme de contrôle ;
- calcul des percentiles exacts sur les échantillons ou à partir de l'histogramme, avec la définition précise (plus petite valeur telle que p % des observations soient ≤, ou interpolation — précisez) ;
- échauffement, affinité fixe, nombre d'itérations suffisant (par exemple 10⁶ à 10⁷), plusieurs runs.

**Résultats attendus**

- Latence faible et étroite si l'opération tient en cache
- Si l'on fait un accès aléatoire sur 256 Mo, la distribution s'élargit (cache/TLB misses, DRAM).
- Un histogramme logarithmique montre la queue
- Comparer la moyenne et p99.9.


**Coordinated omission**

- Un générateur qui attend la fin du traitement avant d'envoyer l'événement suivant (boucle fermée) ne mesure que les événements traités à temps.
- Pour la mettre en évidence, ajoutez un générateur qui envoie à intervalle fixe (boucle ouverte) et comparez les distributions.
- Corrigez en horodatant l'heure d'arrivée prévue et l'heure de fin réelle, en incluant les événements en retard/abandonnés.


**Pièges**

- Résolution du TSC et fréquence variable (vérifier `constant_tsc`/`nonstop_tsc`)
- Migration de thread (épingler)
- Coût de l'horodatage inclus dans la mesure (mesurer le coût d'une paire d'horodatages sur un banc)
- Boucle supprimée par le compilateur
- Cache chaud faussant une mesure « à froid ».


## E.2 TP 2 — Cache, alignement et false sharing

**False sharing**

- Par construction, `Counters { atomic<uint64_t> a, b; }` place `a` et `b` sur la même ligne de 64 octets (deux `atomic<uint64_t>` = 16 octets, et l'objet est généralement aligné sur 8 ou 16).
- Deux threads sur deux cœurs physiques écrivent donc dans la même ligne : chaque `fetch_add` doit obtenir la propriété exclusive, invalide la ligne chez l'autre, et provoque des transferts en ping-pong.
- Le facteur de ralentissement dépend du CPU et de la fréquence des écritures
- L'écriture à chaque itération maximise le effet.


**Correction**

- `struct alignas(64) Pad { atomic<uint64_t> v{0}; }; struct Fixed { Pad a, b; };` (vérifier `sizeof(Fixed) % 64 == 0` ou ajouter du padding).
- La version alignée supprime le partage
- Le temps par incrément se rapproche du coût d'un `lock xadd` local.
- Avec `perf c2c`, la version non alignée montre des `HITM` sur la ligne concernée, la version alignée non.


**Localité**

- Pour un tableau de `Entry` de 64 octets, chaque accès touche une ligne distincte.
- Pour des tailles de quelques Ko à quelques Mo, les accès tiennent dans L1/L2/L3
- Au-delà de la LLC, les latences augmentent fortement (DRAM).
- Les paliers correspondent aux tailles de cache données par `lscpu -C`
- Ils sont flous à cause de l'associativité, du prefetch et des TLB.


**Accès aléatoire**

- Les LLC misses augmentent (chaque accès est un miss si la région dépasse largement la LLC), et les TLB misses aussi.
- Le prefetch matériel ne détecte pas une permutation aléatoire.
- Un prefetch logiciel sur l'indice suivant (connu à l'avance dans le cycle) peut réduire la latence si la distance est bien choisie : trop tôt, la ligne est évincée
- Trop tard, elle n'est pas prête.
- Il ne réduit pas le nombre de misses, il en cache la latence derrière du travail.


**Pièges**

- Threads sur le même cœur physique (SMT) → pas de cohérence entre cœurs, faux négatif
- Compteurs suffisamment utilisés
- Mesure dominée par le coût du `thread::join` si trop peu d'itérations
- Compilateur qui vectorise ou supprime.


## E.3 TP 3 — TLB : 4 Ko, 2 Mo et 1 Go

**Attendu**

- Un parcours de cycle aléatoire sur des entrées de 64 octets (une par ligne), avec un nombre d'accès suffisant (plusieurs millions) pour dominer le surcoût de construction.
- En 4 Ko, quand la région dépasse la portée du TLB (quelques Mo à dizaines de Mo pour les pages de 4 Ko), les `dTLB-load-misses` augmentent et la latence par accès aussi.
- En 2 Mo (THP ou hugetlbfs), le nombre d'entrées TLB nécessaires chute d'un facteur ~512 : la latence est plus basse et plus stable sur les grandes régions.
- En 1 Go, pour les très gros buffers, la pagination disparaît pratiquement.


**Vérifications**

- `grep -E 'AnonHugePages|HugetlbPages' /proc/<pid>/smaps_rollup`
- `/proc/meminfo` (`HugePages_Total/Free`, `AnonHugePages`), `/sys/kernel/mm/hugepages/`, compteurs `dTLB-load-misses` et `dtlb_load_misses.walk_completed` (noms variables).
- Pour THP, vérifier `enabled` et `defrag`
- Une région non alignée ou trop fragmentée peut ne pas obtenir de huge page.
- Pour hugetlbfs, le `mmap` échoue si le pool est vide ou si la taille n'est pas un multiple de 2 Mo
- Il faut mapper avec `MAP_HUGETLB | MAP_HUGE_2MB` et pré-toucher/populate.


**NUMA**

- `numactl --cpunodebind=0 --membind=1` force un accès distant
- La latence et les compteurs montrent la pénalité.
- Vérifier la répartition des huge pages par nœud (`/sys/devices/system/node/node*/meminfo`)
- Une page géante allouée sur le nœud distant ne réduit pas la latence NUMA.


**Pièges**

- Mesure sur une région trop petite (tout tient dans le TLB)
- THP non appliqué (compaction, alignement, mode `never`)
- Pool hugetlb insuffisant
- Pré-toucher sans vérifier le placement
- Confondre réduction des TLB misses et réduction des cache misses (les deux se cumulent).


## E.4 TP 4 — NUMA, first-touch et politiques

**First-touch naïf**

- Le thread principal sur le nœud 0 alloue et initialise
- Toutes les pages sont sur le nœud 0.
- Le thread du nœud 1 lit des pages distantes : latence plus élevée, bande passante réduite et compteurs NUMA `numa_hit`/`numa_miss` (ou `numastat`) côté nœud 1.
- `numastat -p <pid>` le confirme.


**Correction par first-touch local**

- Chaque thread alloue, initialise et utilise ses propres buffers
- Ses pages sont sur son nœud.
- C'est la solution la plus simple et la plus robuste pour des buffers par thread.
- Pour des buffers partagés, appliquer `mbind`/`set_mempolicy` **avant** le premier toucher, ou utiliser une politique par défaut (`MPOL_BIND`) sur le thread allocateur.
- `MPOL_BIND` avec `MPOL_MF_STRICT` échoue si la mémoire ne peut être placée sur le nœud demandé : comportement souhaitable pour ne pas obtenir silencieusement une page distante, mais il faut gérer l'échec.


**`MPOL_PREFERRED`**

- Tolère le repli sur un autre nœud
- Pratique si le nœud préféré peut être saturé, mais la localité n'est pas garantie.
- **`MPOL_INTERLEAVE`** : bande passante agrégée, latence et placement variables
- Rarement pour un buffer critique unique.


**Vérifications**

- `numastat -p`, `/proc/<pid>/numa_maps` (nœud et nombre de pages par mapping), `numastat -m`, `smaps_rollup` pour les huge pages.
- `numa_maps` est le plus direct pour vérifier mapping par mapping
- Attention à la lecture (les compteurs peuvent être agrégés et évoluer).


**Pièges**

- Pages déjà touchées avant `mbind` → l'effet peut être partiel sans `MPOL_MF_MOVE`
- `numa_balancing` qui remigre
- Cgroup cpuset qui restreint les nœuds
- Pool hugetlb global non réparti
- Mémoire du nœud cible insuffisante.


## E.5 TP 5 — Isolation, bruit et IRQ

**Sans isolation**

- `cyclictest` montre des pics plus élevés et plus fréquents, surtout en VM.
- L'ordonnanceur, les IRQ, les timers et les kthreads peuvent s'exécuter sur le cœur choisi.


**Avec isolation**

- `isolcpus=2-7`, `nohz_full=2-7`, `rcu_nocbs=2-7`, `irqaffinity=0-1` et C-states limités réduisent généralement les pics et la latence maximale.
- Vérifiez dans `/proc/cmdline` que les paramètres sont actifs, dans `/sys/devices/system/cpu/isolated` et `nohz_full` que les CPU sont bien listés, et dans `/proc/interrupts` que les IRQ ne tombent plus sur le cœur critique.
- `ps -eo pid,psr,cls,rtprio,comm` vérifie les kthreads.


**Busy-poll vs réveil**

- Un thread qui poll supprime la latence de réveil et de scheduling, mais occupe le cœur.
- `cyclictest` avec `-m -n` dort entre les échéances
- Il mesure la latence de réveil, pas le busy-poll.
- Pour comparer, écrivez un petit programme qui échange des messages entre deux cœurs (Module 8) et mesurez aller-retour et latence de bout en bout.


**Sources de bruit à identifier**

- Tick résiduel, IRQ mal routée, `irqbalance` qui déplace, kthreads (`rcu*`, `ksoftirqd`, `watchdog`, `migration`), timers, SMT (thread frère actif), hyperviseur (steal), fréquence/C-states, thermique, mémoire (khugepaged, compaction), TLB shootdowns.
- Utilisez `ftrace`/`trace-cmd` ou `perf sched` pour corréler les pics avec les événements.


**Pièges**

- VM/cloud (l'hyperviseur domine, l'isolation est partielle)
- Modifications GRUB non appliquées
- `irqbalance` réactivé au redémarrage
- `nohz_full` sans `rcu_nocbs`
- `isolcpus` sans affinité explicite des threads
- Attentes irréalistes (Linux n'est pas un RTOS dur sans préparation spécifique).


## E.6 TP 6 — Audit et budget tick-to-trade

**Attendu** : un rapport structuré, reproductible, comprenant :

- inventaire matériel/firmware (CPU, microcode, BIOS, topologie NUMA, NIC, pilotes, PCIe, IOMMU, SMT, NPS/SNC) ;
- configuration système cible vs réelle (governor, turbo, C-states, THP/huge pages, swap, `numa_balancing`, isolation, IRQ, mitigations) ;
- mesures de bruit (`cyclictest`) et placement (IRQ, kthreads, affinité, NUMA) ;
- budget par étage (réception, décodage, carnet, décision, émission) avec p50/p99/p99.9/p99.99/max, durées, charges, coordinated omission ;
- analyse : causes probables des queues, limites de la mesure, risques (thermique, IRQ, fragmentation, dépendances) ;
- recommandations priorisées et vérifiables, avec rollback.

**Points de correction**

- Un budget qui somme des percentiles par étage pour obtenir un percentile global est faux
- Le total doit être mesuré de bout en bout.
- Un rapport sans charge/durée/version n'est pas reproductible.
- Un audit qui ne mentionne pas la sécurité (mitigations, BIOS, BMC, IOMMU, accès) est incomplet.
- Les mesures doivent indiquer l'incertitude et les facteurs non contrôlés (VM, trafic de fond, fréquence).


---

## E.7 Corrigé de l'examen — Partie 1

1. **Moyenne vs queue** : la moyenne est dominée par le cas courant :
    - P99.9 à 5 ms signifie qu'un événement sur mille subit un retard de 5 ms, ce qui peut faire manquer une opportunité, déclencher un rejet ou un risque.
    - Pour un HFT, la queue et le jitter déterminent la performance et le risque.
    - Métriques : p50, p99, p99.9, p99.99, max, histogramme, taux d'événements en retard/perdus, latence par étage, nombre de pics par heure, stabilité dans le temps.


2. **Coordinated omission** : dans une boucle fermée, le générateur attend la réponse avant d'envoyer la requête suivante :
    - Si le système ralentit, le générateur ralentit aussi et n'envoie pas les requêtes qui auraient dû s'accumuler.
    - La distribution mesurée exclut donc les retards subis par les requêtes « manquées ».
    - Exemple : un service qui traite normalement en 100 µs mais bloque 100 ms une fois par seconde
    - Un générateur qui attend chaque réponse ne verra qu'une latence de 100 µs pour les requêtes traitées et sous-estimera fortement la latence subie par un flux à débit constant.
    - Correction : générateur à cadence fixe (boucle ouverte), horodatage de l'échéance prévue et de la fin réelle, comptage des requêtes en retard/abandonnées.


3. **Compteur global** : tous les threads écrivent la même ligne :
    - Chaque `fetch_add` est un RMW qui exige la propriété exclusive, invalide la ligne chez les autres cœurs et provoque des transferts de cohérence
    - Le débit s'effondre.
    - Corrections : (a) compteurs par cœur/shard dans des lignes séparées (`alignas(64)`), agrégés périodiquement hors du hot path
    - (b) réduire la fréquence de mise à jour (batch), ou remplacer le compteur partagé par des messages vers un thread propriétaire.


4. **Relaxed dans un anneau SPSC** : `head` et `tail` sont des indices de synchronisation :
    - Le producteur écrit les données puis fait `head.store(n, release)`, le consommateur fait `head.load(acquire)` avant de lire les données.
    - Les indices `tail`/`head` internes peuvent être lus en `relaxed` quand leur rôle ne publie pas de données : par exemple, le producteur lit `tail` en `acquire` pour vérifier l'espace (ou `relaxed` si la seule conséquence est un faux « plein » temporaire, sans danger), et le consommateur met à jour `tail` avec `release` pour que le producteur ne réutilise pas un emplacement avant que la lecture soit terminée.
    - Les données elles-mêmes ne doivent jamais être publiées par un simple `relaxed`.
    - En résumé : `release` sur la publication de `head` et sur la libération de `tail`
    - `acquire` en face
    - `relaxed` pour les lectures d'indices dont la course est bénigne (faux plein) et les opérations internes.


5. **Accès aléatoire 256 Mo** : ordre des leviers : (1) réduire l'empreinte/améliorer la localité (structures compactes, pré-calcul, tri par adresse, batch)
    - (2) huge pages (THP `MADV_HUGEPAGE` ou hugetlbfs) pour réduire les TLB misses, avec pré-touch et vérification
    - (3) prefetch logiciel si les indices suivants sont connus à l'avance (par exemple parcours d'un cycle avec next)
    - (4) vérifier le placement NUMA (mémoire locale) et l'isolation
    - (5) éventuellement paralléliser sur plusieurs cœurs pour la bande passante, si le débit le permet.
    - Vérifier chaque étape avec `perf stat` (`LLC-load-misses`, `dTLB-load-misses`), `smaps_rollup`, et la latence par accès.
    - Attention : les huge pages réduisent les TLB misses mais pas les cache misses
    - Le prefetch réduit la latence apparente mais pas le nombre de misses.


6. **`isolcpus` et IRQ** : `isolcpus` retire les CPU de l'ordonnanceur général mais ne déplace pas les IRQ, les timers, les kthreads, ni les IPI.
    - Mécanismes : (a) IRQ de la NIC routée sur le cœur isolé → `irqaffinity`, `smp_affinity_list` des IRQ, désactiver/configurer `irqbalance`, RSS/XPS
    - (b) tick/timers → `nohz_full` et vérification des tâches résiduelles
    - (c) kthreads RCU/migration/watchdog → `rcu_nocbs`, affinité, `irqaffinity`, `nohz_full`
    - (d) IPI de TLB shootdown et `membarrier` → éviter les modifications de mapping, `fork`, `munmap` sur les cœurs critiques
    - (e) NMI/watchdog → paramètres noyau si approprié, en gardant une supervision externe.


7. **`nohz_full` et `rcu_nocbs`** : `nohz_full` arrête le tick sur les CPU listés quand un seul thread y tourne, ce qui supprime les interruptions de timer périodiques
    - Mais RCU peut encore réveiller ces CPU pour exécuter des callbacks.
    - `rcu_nocbs` déporte ces callbacks sur des kthreads dédiés, permettant au CPU isolé de rester sans tick.
    - Une configuration partielle (nohz_full sans rcu_nocbs) laisse des réveils RCU et des ticks reprendre
    - À l'inverse, `rcu_nocbs` seul ne supprime pas le tick.
    - Vérifier la cohérence avec la version du noyau et `rcu_nocb_poll` selon les cas.


8. **Fréquence qui baisse sous charge** : causes possibles : limite de puissance (PL1/PL2, PPT), throttling thermique (ventilation, pâte, température ambiante), configuration BIOS (profil énergétique), governor/HWP qui ajuste, turbo désactivé ou limité par le nombre de cœurs actifs, limite de courant, bug/erreur de capteur.
    - Décisions : mesurer `turbostat` (fréquence, PkgWatt, Temp, throttle counts), vérifier BIOS/refroidissement, fixer governor `performance`, plafonner/désactiver turbo pour la stabilité, vérifier les limites de puissance, documenter la fréquence soutenue et refaire les tests à chaud
    - Si la charge réelle nécessite plus de performance, envisager un refroidissement supérieur ou un matériel plus adapté.
    - Ne pas se contenter de désactiver les alertes.


9. **TLB shootdown** : invalidation des traductions sur d'autres cœurs via IPI :
    - Même un cœur isolé reçoit l'IPI s'il a le mm actif.
    - Opérations applicatives : `munmap`/libération de gros blocs (retour au système, allocateur qui rend la mémoire), `mprotect` (changement de droits), `mremap`, `fork`/`clone` de processus, `madvise` qui modifie le placement ou le repliement (par exemple `MADV_DONTNEED`/`MADV_FREE`/`MADV_COLLAPSE`), chargement/déchargement de bibliothèques (`dlopen`), croissance de pile, etc. En HFT : pré-allouer, éviter les mappings dynamiques, séparer les threads qui modifient les mappings.


10. **Désactiver les mitigations pour 5 %** : (1) le serveur est multi-clients, donc les données et le code d'autres clients peuvent être exposés
    - Une attaque Spectre/Meltdown exploitant un cœur partagé peut lire des données sensibles, et le risque juridique/sécuritaire dépasse un gain de 5 %
    - (2) une décision de ce type doit être une exception documentée, limitée à un serveur strictement dédié et isolé, après analyse de risque, test des performances réelles (le gain de 5 % est souvent une estimation) et validation sécurité
    - (3) l'alternative est de réduire les transitions (moins d'appels système, polling, batching) et d'optimiser le hot path, ce qui peut apporter un gain supérieur sans exposer les données.
    - Refuser la désactivation globale en production multi-clients.


## E.8 Corrigé de l'examen — Partie 2

### Exercice 2.1

1. Les percentiles ne s'additionnent pas : le p99.9 du total n'est pas la somme des p99.9 de chaque étage, car les événements qui atteignent la queue de plusieurs étages ne sont pas les mêmes.
    - La somme des p99 donne une borne pessimiste (inégalité de Boole) : la probabilité qu'un étage au moins dépasse son p99.9 est au plus la somme des probabilités (ici quelques 0,1 % × 6), mais les dépassements peuvent être corrélés (un pic réseau peut aussi ralentir l'émission).
    - Le total mesuré (121 µs) est supérieur à la somme des p99 (63 µs) et inférieur à la somme des p99.9 (121 µs — ici égal par coïncidence), ce qui illustre qu'il faut mesurer le total de bout en bout.


2. Hypothèse : l'émission attend une entrée dans le TX ring ou une complétion, ce qui dépend de la congestion réseau, du débit d'émission, de la taille du ring ou d'un backpressure du venue.
    - Expérience : instrumenter le temps d'attente d'une entrée dans le TX ring, la taille du ring, le nombre de complétions en attente, le débit d'émission, corréler avec les pics
    - Vérifier `ethtool -S`, `ip -s link`, les drops, la latence de la NIC, la charge du cœur et les IRQ.
    - Regarder aussi si le p99.9 augmente avec le taux d'émission (test en paliers) et si agrandir le TX ring ou changer la politique de backpressure réduit la queue (au prix de la mémoire et du risque de rafale).


3. Actions prioritaires possibles : (a) traiter l'émission (ring plus grand, backpressure explicite, éviter l'attente synchrone, vérifier le débit et les drops) — c'est le p99.9 le plus élevé (20 µs)
    - (b) traiter le décodage (12 µs p99.9 pour 3 % de messages optionnels) en prévoyant un chemin rapide pour les messages courants et un chemin lent hors critique, ou en pré-traitant ces attributs
    - (c) vérifier la décision (15 µs p99.9) pour des branches imprévisibles, des calculs ou des allocations cachées.
    - Estimation : réduire l'émission de 20 à 10 µs et le décodage de 12 à 4 µs pourrait ramener le p99.9 total autour de 90-100 µs, mais c'est à mesurer
    - Ne pas promettre sans expérience contrôlée.
    - Le p50 (50 µs) est dominé par la propagation (40 µs) : le plancher physique est déjà à 40 µs, donc la marge logicielle est limitée.


### Exercice 2.2

1. Deux sources : (a) `counters[2]` : deux `uint64_t` contigus (16 octets) sur la même ligne de cache, chaque thread écrit le sien → false sharing, invalidations mutuelles
    - (b) `total` atomique partagé : tous les 1 000 messages, les deux threads font un `fetch_add` sur la même ligne → true sharing et RMW (lock), coût de cohérence à chaque mise à jour, même avec `relaxed`.


2. Structure : `struct alignas(64) PaddedCounter { uint64_t messages = 0; uint64_t pending = 0; };` par thread, sur des lignes séparées.
    - Chaque thread incrémente son compteur local (non atomique, car un seul écrivain), et accumule ses mises à jour dans `pending`
    - Quand `pending` atteint un seuil (par exemple 1000), il publie vers `total` avec `fetch_add(pending, relaxed)` puis remet `pending` à 0.
    - L'incrément local n'a pas besoin d'atomicité
    - `total` reflète exactement le nombre de mises à jour (chaque message contribue une fois, par lots).
    - Pour `counters[i]`, un seul thread l'écrit : pas besoin d'atomic
    - Le lecteur externe doit le lire avec précaution (ou via un snapshot/synchronisation), mais l'écrivain n'a pas de contention.
    - Si chaque thread doit être lu sans synchronisation, utiliser un `std::atomic<uint64_t>` local `relaxed` dans la ligne du thread, avec `alignas(64)`, ce qui reste sans contention.


3. Vérification : mesurer le débit et la latence avant/après, `perf stat` (cycles, instructions, cache misses), `perf c2c` (HITM sur les compteurs et sur `total`).
    - Réserves : le gain dépend du taux de publication (tous les 1 000 messages) et du nombre de threads
    - Un seuil trop élevé retarde la visibilité de `total` (si un lecteur externe en a besoin en temps réel) et peut sous-compter en cas de crash (il faut accepter ou journaliser les `pending` non publiés)
    - Le benchmark ne représente pas forcément la charge réelle
    - L'alignement augmente l'empreinte mémoire.


### Exercice 2.3

1. Mécanisme : le buffer est alloué et initialisé par le thread du nœud 0 → toutes les pages sont sur le nœud 0 (first-touch).
    - Les threads du nœud 1 font des accès distants, plus lents et en bande passante réduite.
    - Corrections : (a) **first-touch local** : chaque thread alloue et initialise sa portion de buffer (ou ses propres buffers)
    - Simple, robuste, mais nécessite un découpage clair et un buffer par thread ou des plages disjointes
    - (b) **politique explicite** : `mbind`/`set_mempolicy` `MPOL_BIND` sur le nœud cible avant le toucher
    - Garantit le placement, mais peut échouer si la mémoire du nœud est insuffisante
    - `MPOL_PREFERRED` tolère le repli
    - (c) **interleave** : `MPOL_INTERLEAVE` entre nœuds, ou répartition manuelle avec deux buffers
    - Plus simple à certains égards mais latence et placement variables, rarement idéal pour un flux critique unique
    - (d) déplacer les threads de traitement sur le nœud 0 (changer l'affinité) si le buffer doit rester unique
    - (e) utiliser des pools par thread et un allocateur NUMA-aware.


2. Vérifications : `numastat -p <pid>` (pages par nœud, hit/miss), `/proc/<pid>/numa_maps` (nœud et nombre de pages par mapping, détaillé), `numastat -m` (global), `smaps_rollup` pour les huge pages.
    - Le plus fiable pour un buffer donné est `numa_maps` (ou `move_pages` avec `MPOL_MF_MOVE`/`get_mempolicy` dans un test), car il montre le placement par région
    - `numastat` donne une vue agrégée.
    - Comparer avant/après correction et vérifier que `numa_balancing` n'a pas remigré les pages.


## E.9 Corrigé de l'examen — Partie 3

### Cas 1 — Le carnet qui « rame le vendredi soir »

1. Facteurs plausibles, par ordre décroissant (discutable, une justification cohérente est acceptée) :

   - **Charge et files** : débit ×4, files qui s'allongent, backpressure, latence d'attente (même si le CPU n'est pas à 100 %, un étage peut saturer).
   - **IRQ sur le cœur 6** : la NIC partage un cœur avec un thread de carnet → interruptions, softirqs et contention de cache sur le hot path.
   - **Migrations et context switches** : threads non épinglés ou mal isolés, scheduler qui déplace, caches froids à chaque migration.
   - **Allocations dynamiques** : `std::vector` qui grandit pendant la journée → réallocations, copies, défauts de page, `mmap`/`munmap`, fragmentation ; les `page-faults` le confirment.
   - **Pression mémoire et THP/TLB** : `LLC-load-misses` et `dTLB-load-misses` élevés, croissance des structures, fragmentation, THP qui ne s'applique pas ou qui se replie (`khugepaged`/compaction), TLB shootdowns.
   - **Fréquence/throttling** : baisse de 3,6 à 3,0 GHz sous charge → plus de cycles pour le même travail, latence accrue ; thermique/limite de puissance ou configuration.
   - **Bruit système** : `kswapd`, `kcompactd`, `khugepaged`, RCU, logs, sauvegardes, autres services, co-tenants (VM).
   - **Mesure** : coordinated omission ou instrumentation qui fausse la queue (moins probable si le problème est métier réel, mais à vérifier).

2. Plan : (a) qualifier la métrique et vérifier la coordinated omission/les logs :
    - (b) collecter hors hot path : latence par étage sur 30 min, CPU par cœur, `perf stat` court, `turbostat`, `/proc/interrupts`, `softirqs`, `numastat`, `/proc/vmstat`, `smaps_rollup`, `pressure`
    - (c) vérifier affinité/IRQ (lecture seule) : `taskset -pc`, `/proc/irq/*/smp_affinity_list`, `ps -eo psr,cls,comm`, `systemctl status irqbalance`
    - (d) identifier les corrélations horodatées entre pics et événements (IRQ, page faults, THP, throttling, sauvegardes) via `trace-cmd`/`bpftrace` ciblé à faible échantillonnage, ou logs
    - (e) analyser le code : où `std::vector` grandit, où des verrous/allocations/I/O existent, branchement etc.
    - (f) formuler des hypothèses et tester sur un banc reproduisant la charge ×4 (pas en production), une modification à la fois
    - (g) documenter et mesurer l'effet.
    - Précautions : ne pas lancer `perf record` lourd ni `strace` en continu sur le hot path en production
    - Limiter la fréquence
    - Utiliser des agrégats
    - Préserver les journaux
    - Prévoir une fenêtre et un rollback.


3. Plan d'action : **court terme** : router l'IRQ NIC hors du cœur 6 (ou déplacer le thread), épingler les threads et vérifier l'affinité, pré-allouer/réserver les buffers du carnet, désactiver les allocations dynamiques dans le hot path, vérifier governor/fréquence/refroidissement.
    - **Structurel** : pools par cœur, `std::vector` remplacé par des buffers pré-dimensionnés et réutilisés, découpage du carnet par instrument/shard avec un écrivain par donnée, files SPSC, placement NUMA et huge pages pré-touchées, isolation des cœurs et IRQ, séparation du logging et de la supervision sur des cœurs dédiés, monitoring des files et backpressure.
    - **Prévention** : tests de charge ×4 en pré-production, budget de latence par étage, alertes sur p99.9, revue des allocations dans le hot path, checklist de déploiement, suivi thermique/fréquence.
    - Pour chaque action : gain attendu (qualitatif ou estimation mesurée), coût (dev/ops/matériel), risque (complexité, régression, sécurité)
    - Prioriser les actions à fort impact et faible risque (IRQ, affinité, pré-allocation) avant les refontes.


### Cas 2 — Le passage à 2 Mo qui ne tient pas ses promesses

1. Les pages géantes réduisent le nombre d'entrées TLB et donc les TLB misses en moyenne, d'où l'amélioration moyenne.
    - Mais THP peut nécessiter une **compaction** ou un repliement par `khugepaged` au moment où la mémoire est fragmentée ou sous pression
    - Ces opérations bloquent ou consomment du CPU et créent des pics.
    - De plus, une page géante peut être scindée (`mprotect`, `munmap` partiel) puis reformée, générant des TLB shootdowns et de la variabilité.
    - Les `compact_stall` et `thp_fault_alloc` élevés confirment ce mécanisme.
    - Enfin, la répartition inégale des HugePages entre nœuds peut créer des accès distants.


2. Le conteneur impose une limite mémoire : le noyau ne peut pas compacter au-delà de la limite, le reclaim et la fragmentation sont plus fréquents, et les pages géantes THP consomment 2 Mo contigus qui peuvent être difficiles à obtenir dans un cgroup sous pression
    - `khugepaged` et `kcompactd` peuvent intervenir plus souvent, et les défauts de page / l'OOM sont plus proches.
    - La fragmentation par d'autres services sur le même nœud NUMA rend l'obtention de blocs contigus de 2 Mo plus difficile et variable.
    - Le `MADV_HUGEPAGE` ne garantit pas l'allocation immédiate en 2 Mo
    - Le comportement dépend du mode THP, de `defrag`, de l'alignement, de la politique NUMA et de la pression.


3. Stratégie (a) THP + `MADV_HUGEPAGE` + pré-touche : simple, transparent, pas de pool à dimensionner, mais soumise à compaction/khugepaged, à la fragmentation, aux limites du cgroup et à la variabilité
    - Prérequis : mode `madvise`, alignement, pré-touch au démarrage, surveillance de `compact_stall`/`thp_*`, accepter un risque de pics ou utiliser `MADV_COLLAPSE` au démarrage.
    - Stratégie (b) hugetlbfs : pages pré-réservées, pas de compaction à la demande, placement NUMA contrôlable, latence plus prévisible
    - Inconvénients : dimensionnement statique/overcommit, épuisement du pool, gestion par nœud, échec d'allocation si pool vide, moins flexible dans un conteneur (le pool est global ou par nœud, pas par cgroup, et nécessite des privilèges/configuration hôte).
    - Prérequis : réserver les pages au boot, répartir par nœud, mapper/toucher localement, surveiller `HugePages_Free`, documenter la procédure.
    - Pour un système HFT dédié, (b) est souvent préféré pour la prévisibilité
    - Pour une plateforme conteneurisée mutualisée, (a) avec précautions ou des buffers plus petits peut être plus pragmatique, à condition de mesurer la queue.


4. Recommandation : (1) mesurer la queue et les événements (`compact_stall`, `thp_fault_alloc`, `khugepaged`, `numastat`, `smaps_rollup`) sur 24 h et par nœud
    - (2) pré-toucher et `MADV_COLLAPSE` les buffers au démarrage, éviter les cycles d'allocation/libération et les modifications de mapping
    - (3) si la queue reste inacceptable, passer à un pool hugetlbfs dédié, réservé par nœud, avec pré-touch et vérification au démarrage, ou réduire la taille des buffers pour limiter la pression
    - (4) ajuster les limites du cgroup et la marge mémoire, surveiller `pressure/memory` et OOM
    - (5) documenter le rollback (retour à THP/`never`, libération du pool, redémarrage contrôlé) et valider sur une charge représentative avant généralisation.
