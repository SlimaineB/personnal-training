# Chapitre 0 — Préliminaires : les bases CPU indispensables

> [Index](README.md) · [Module 1 →](02-module-1-latence.md)

## 📖 Leçon du jour

Bienvenue dans le cours HFT ! Avant de parler de nanosecondes, de *tick-to-trade* et de *queue de distribution*, il faut poser un vocabulaire commun. Ce chapitre est une **passerelle pour débutants** : il ne suppose aucune connaissance de microarchitecture, de pagination, de NUMA ou de `perf`. Chaque terme est introduit avant d'être utilisé, avec une définition simple, un ordre de grandeur et un exemple concret.

À la fin, tu sauras lire sans hésiter un `lscpu`, un `numactl -H` et un premier `perf stat`, et tu sauras dire où se trouve la mémoire, qui partage quoi, et pourquoi une ligne de code C peut coûter des centaines de cycles.

**Durée conseillée** : 1 h 30 à 2 h, plus 30 min de manipulation des commandes. **Prérequis** : Linux en ligne de commande et notions de C.

> 💡 **Idée clé** : On n'optimise bien que ce que l'on sait nommer. Ce chapitre installe les mots du cours — du bit au nœud NUMA — pour que les modules suivants parlent enfin la même langue.
>
> Les chiffres matériels cités sont des **ordres de grandeur** : ton CPU, ton noyau et ta charge les déplacent.

---

## 🏭 L'analogie du prof : l'usine et le bibliothécaire

Imagine une usine de montage. Le **cœur** est une chaîne de travail : on y lit une fiche (`fetch`), on la décode, on prépare les pièces, on assemble, on emballe. Le **pipeline** est cette chaîne où plusieurs fiches avancent en même temps ; l'**exécution dans le désordre** permet à l'ouvrier de sortir une pièce déjà prête même si une autre commande attend un camion. Le **prédicteur de branches** est le contremaître qui parie sur la prochaine fiche pour ne pas arrêter la chaîne : s'il se trompe, il faut tout reprendre, et cela coûte 15 à 25 cycles.

Les **caches** sont les bacs de pièces posés à côté du poste : le registre est dans la main (0 à 1 cycle), le L1 est sur l'établi (4 à 6 cycles), le L2 dans le meuble (12 à 18 cycles), le L3 dans le couloir (40 à 80 cycles), et la **DRAM** est l'entrepôt au bout de la rue (**80 à 150 ns**, soit 250 à 450 cycles à 3 GHz). Le **TLB** est le classeur des plans qui dit où se trouve chaque bac ; s'il manque une fiche, un bibliothécaire (`page walker`) refait le chemin. Enfin, le **noyau** est le chef d'atelier : on ne lui parle que par **appels système**, et chaque interruption (**IRQ**) est un téléphone qui sonne et détourne l'ouvrier de sa tâche.

Tout le cours tient dans cet écart : **une donnée à portée de main coûte 1 cycle ; la même donnée au bout de la rue en coûte 300.**

---

## 0.1 Binaire, hexadécimal et unités

### Bits, octets et hexadécimal

Un ordinateur stocke tout en **bits** (0 ou 1). Un groupe de 8 bits est un **octet** (*byte*), un groupe de 4 bits un **nibble**, qui s'écrit avec un seul chiffre **hexadécimal** (base 16, préfixe `0x` en C). Chaque chiffre hexadécimal représente exactement 4 bits :

```text
hex -> binaire : 0=0000  1=0001  2=0010  3=0011  4=0100  5=0101  6=0110  7=0111
                 8=1000  9=1001  a=1010  b=1011  c=1100  d=1101  e=1110  f=1111
```

Pourquoi c'est utile en performance : une **ligne de cache** mesure 64 octets, soit `0x40` ; une **page mémoire** standard mesure 4 096 octets, soit `0x1000`. Les décalages dans les adresses se lisent directement en hexadécimal : `& 0xfff` isole l'offset dans une page, `>> 12` donne le numéro de page, `alignas(64)` aligne sur une ligne, et `0x3f` sélectionne les 6 bits de poids faible, c'est-à-dire l'offset dans une ligne de 64 octets.

### Puissances de deux et préfixes binaires

| Valeur | Puissance de 2 | Décimal |
|---|---:|---:|
| 1 Kio (kibioctet) | 2^10 | 1 024 |
| 1 Mio | 2^20 | 1 048 576 |
| 4 Kio (une page) | 2^12 | 4 096 |
| 2 Mio (page géante) | 2^21 | 2 097 152 |
| 1 Gio (page géante) | 2^30 | 1 073 741 824 |

Attention aux deux familles de préfixes : en mémoire, « Ko/Kio » et « Mo/Mio » sont souvent **binaires** (multiples de 1 024), tandis qu'en réseau et en fréquence « k/M/G » sont **décimaux** (multiples de 1 000). Un `1 Go` décimal vaut 10^9 octets, un `1 Gio` binaire vaut 2^30 octets, soit environ 1,074 Go. Lis toujours la convention indiquée par l'outil.

### Fréquence, cycle et temps

La **fréquence** d'un cœur est le nombre de **cycles** (périodes d'horloge) par seconde : 1 Hz = 1 cycle par seconde, 1 GHz = 1 milliard de cycles par seconde. La relation fondamentale est :

$$T_{\text{secondes}} = \frac{N_{\text{cycles}}}{f_{\text{Hz}}} \qquad \text{et} \qquad 1\ \text{cycle} = \frac{1}{f}$$

À **3 GHz**, un cycle dure 1 / (3·10^9) = **0,333 ns**. Donc 300 cycles durent 100 ns, et 3 000 cycles durent 1 µs. À **2 GHz**, un cycle dure 0,5 ns : le même code de 3 000 cycles prend 1,5 µs. Le nombre de cycles n'a pas changé ; c'est la fréquence qui change le temps.

| Unité | En secondes | Ordre de grandeur utile |
|---|---:|---|
| 1 ns (nanoseconde) | 10^-9 | 3 cycles à 3 GHz |
| 1 µs (microseconde) | 10^-6 | 1 000 ns = 3 000 cycles à 3 GHz |
| 1 ms (milliseconde) | 10^-3 | 1 000 µs |
| 1 s | 1 | 3 milliards de cycles à 3 GHz |

**Exemple chiffré.** Un accès DRAM coûte 100 ns : à 3 GHz cela représente 300 cycles, à 2,4 GHz 240 cycles. Une chaîne de 20 accès dépendants coûte donc environ 2 µs, soit 6 000 cycles à 3 GHz. Un budget *tick-to-trade* de 1 µs correspond à environ 3 000 cycles à 3 GHz.

> ⚠️ **Piège du TSC** : le compteur `rdtsc` des CPU x86 n'avance pas à la fréquence instantanée du cœur, mais à une **fréquence de référence constante** (souvent la fréquence de base, par exemple 2,5 GHz). Si le cœur turbine à 3,8 GHz, un tick TSC correspond à 1,52 cycle cœur. Un écart de 1 000 ticks TSC vaut 400 ns (1 000 / 2,5 GHz), pas 263 ns. Documente toujours l'horloge utilisée.

---

## 0.2 Du socket au thread : la carte du processeur

Un **socket** est le support physique de la puce ; un serveur peut être **2S** (deux sockets), 4S, etc. Chaque socket contient des **cœurs** physiques, chacun capable d'exécuter un flux d'instructions. Un **thread matériel** (ou CPU logique) est un flux exposé au système d'exploitation. Sans **SMT** (*Simultaneous Multithreading*, Hyper-Threading chez Intel), un cœur physique exécute un thread matériel ; avec SMT, il en expose **deux** qui partagent le même matériel d'exécution. Ne confonds pas avec le **thread logiciel** (`std::thread`, tâche POSIX), créé par le programme et placé par l'ordonnanceur sur un CPU logique.

Deux threads SMT ont des **registres architecturaux distincts** (`rax`, `rsp`, `rip`…), mais partagent les unités d'exécution, les caches L1/L2, le TLB et le prédicteur de branches. Quand le thread A attend une donnée, B peut utiliser les unités : c'est utile pour le débit, mais si les deux travaillent intensivement, ils ralentissent l'autre et la latence devient imprévisible. Pour un chemin critique, on **ne place jamais producteur et consommateur sur deux threads frères du même cœur** ; on peut aussi désactiver SMT dans le BIOS.

Chez AMD, un socket est découpé en **CCD** (*Core Complex Die*), chacun regroupant des cœurs et une tranche de L3 ; historiquement, un **CCX** (*Core Complex*) regroupait 4 cœurs et leur L3. Deux cœurs du même CCD partagent leur L3 ; deux cœurs de CCD différents ne la partagent pas et communiquent par l'interconnexion interne. Chez Intel, la LLC est généralement partagée à l'échelle du socket, souvent en tranches sur un anneau ou un maillage. **Ne déduis jamais la hiérarchie du numéro de CPU** : lis `lscpu -e` et `lstopo`.

| Ressource | Partagée par | Conséquence pratique |
|---|---|---|
| Registres, `rip`, pile | un seul thread logiciel | indépendants entre threads |
| L1 instructions/données, L2, TLB L1 | les deux threads SMT d'un cœur | contention si les deux travaillent |
| L3 (LLC) | cœurs d'un même CCD/socket | transferts de cache, évictions mutuelles |
| Contrôleur mémoire et DRAM | cœurs d'un même nœud NUMA | latence et bande passante locales ou distantes |
| Interconnexion inter-sockets | tous les cœurs du serveur | latence plus élevée entre sockets |

```mermaid
flowchart TB
    S0["Socket 0 — LLC partagée"] --> C0["Cœur physique 0"]
    S0 --> C1["Cœur physique 1"]
    C0 --> T0["Thread matériel 0"]
    C0 --> T1["Thread matériel 1"]
    C1 --> T2["Thread matériel 2"]
    C1 --> T3["Thread matériel 3"]
    T0 -.->|"partagent ALU, L1, L2, TLB, prédicteur"| T1
    T2 -.->|"partagent ALU, L1, L2, TLB, prédicteur"| T3
    style S0 fill:#e8f1fb,stroke:#1d4ed8
    style C0 fill:#e8f7f1,stroke:#047857
    style C1 fill:#e8f7f1,stroke:#047857
    style T0 fill:#fff7e8,stroke:#9a5b06
    style T1 fill:#fff7e8,stroke:#9a5b06
    style T2 fill:#f3e8ff,stroke:#6b21a8
    style T3 fill:#f3e8ff,stroke:#6b21a8
```

**Exemple de lecture.** Si `lscpu -e` affiche `CPU=4 CORE=2` et `CPU=5 CORE=2` avec le même `SOCKET` et le même `NODE`, alors 4 et 5 sont **deux threads SMT du cœur physique 2**. Placer un producteur sur 4 et un consommateur sur 5 ne donne pas « deux cœurs » : ils se disputent L1/L2, TLB et ports d'exécution. Choisis plutôt un CPU rattaché à un autre `CORE`, par exemple 6, et vérifie qu'il n'est pas non plus dans le même CCD si le partage de LLC t'importe.

> ⚠️ **Piège** : `nproc` et `lscpu` comptent les **CPU logiques**, pas les cœurs physiques. Deux numéros consécutifs ne sont pas forcément deux cœurs distincts.

---

## 0.3 Registres, instructions et pipeline

Le **jeu d'instructions** (*ISA*) est le contrat entre le logiciel et le processeur : x86-64 est une ISA **CISC** à encodage variable, ARM une ISA **RISC** à encodage fixe. La distinction compte moins qu'autrefois : les CPU x86 découpent eux-mêmes les instructions en **micro-opérations** (µops) internes. Les **registres** sont de minuscules mémoires ultra-rapides dans le cœur (accès en 0 à 1 cycle) :

| Registre | Taille | Rôle courant |
|---|---|---|
| `rax`, `rbx`, `rcx`, `rdx`, `rsi`, `rdi`, `r8`-`r15` | 64 bits | valeurs générales, arguments, résultats |
| `eax`, `ax`, `al`… | 32/16/8 bits | sous-parties des registres 64 bits |
| `rsp` / `rbp` | 64 bits | pointeur de pile / pointeur de base |
| `rip` | 64 bits | adresse de la prochaine instruction |
| `rflags` | 64 bits | drapeaux (zéro, retenue, signe…) |
| `xmm0`-`15`, `ymm0`-`15`, `zmm0`-`31` | 128/256/512 bits | registres vectoriels (SSE, AVX, AVX-512) |

Une instruction peut calculer (`add`, `imul`), charger ou stocker (`mov`), comparer (`cmp`), sauter (`jmp`, `jne`, `call`, `ret`) ou être atomique (`lock xadd`, `lock cmpxchg`). Une instruction comme `add rax, [rdi]` est généralement décomposée en une µop de chargement, une µop d'addition et éventuellement une µop de stockage. Voici une fonction C et sa traduction assembleur simplifiée (syntaxe Intel) :

Soit la fonction C `int add_mul(int a, int b, int c) { return (a + b) * c; }`. Sa traduction assembleur simplifiée :

```text
; entrées : edi=a, esi=b, edx=c ; sortie : eax
lea   eax, [rdi + rsi]   ; eax = a + b, sans chargement mémoire
imul  eax, edx           ; eax = eax * c : attend le résultat de lea
ret                      ; retour à l'appelant
```

`imul` attend `lea` : c'est une **chaîne de dépendances**. En revanche, si plusieurs appels indépendants sont déroulés, leurs chaînes peuvent se chevaucher. Avec `-O2`/`-O3`, le compilateur réordonne, supprime du code mort, fusionne, vectorise et peut supprimer un calcul dont le résultat n'est jamais utilisé ; `-march=native` autorise AVX2/AVX-512 mais rend le binaire moins portable. Pour observer la traduction réelle :

```bash
gcc -O2 -S -masm=intel add_mul.c -o add_mul.s   # assembleur lisible
objdump -d --no-show-raw-insn ./a.out           # désassemble le binaire
```

Un cœur moderne est un **pipeline** : chaque étage s'occupe d'une partie du travail et les instructions se chevauchent.

```text
[Fetch] -> [Decode] -> [Rename/Allocate] -> [Issue/Execute] -> [Memory] -> [Retire]
 adresse    instruction   registres         ports ALU/AGU       L1/L2/L3    ordre
 suivante   -> µops       physiques         branches, etc.      DRAM        du programme
```

**Fetch** lit les octets depuis le cache d'instructions à l'adresse `rip`, en suivant une prédiction de branche. **Decode** traduit les instructions x86 en µops (un cache de µops évite de redécoder). **Rename/Allocate** renomme les registres architecturaux en registres physiques pour éliminer les fausses dépendances, puis réserve une entrée dans le **ROB** (*Reorder Buffer*). **Issue/Execute** part dès que les opérandes sont prêtes et qu'un port d'exécution est libre. **Memory** fait passer chargements et stockages par l'unité d'adresse, le TLB et les caches. **Retire** termine les instructions **dans l'ordre du programme** : une branche mal prédite ou un long chargement bloque le retrait des suivantes.

Un cœur **superscalaire** exécute plusieurs µops par cycle (souvent 4 à 6), et un pipeline profond (15 à 20 étages) permet une fréquence élevée mais amplifie le coût d'un mauvais pari de branche.

**Latence ou débit ?** Le **débit** (*throughput*) est le nombre d'opérations terminées par cycle ; la **latence** est le temps entre le début et la fin d'une opération. Une addition entière a une latence de 1 cycle et un débit de plusieurs par cycle ; une multiplication entière a une latence de quelques cycles et un débit d'une ou deux par cycle ; une division entière a une latence de plusieurs dizaines de cycles et un débit faible. **Exemple chiffré** : 100 additions dépendantes `x = x + 1` prennent environ 100 cycles (33 ns à 3 GHz) ; les mêmes 100 additions réparties sur quatre accumulateurs indépendants prennent environ 25 cycles. Le nombre d'instructions n'a pas changé, seule la **chaîne de dépendances** a changé.

Trois familles d'aléas créent des bulles : l'**aléa de données** (RAW : une instruction attend le résultat d'une précédente), l'**aléa structurel** (deux µops veulent le même port ou la même ressource) et l'**aléa de contrôle** (branche mal prédite, qui vide le pipeline).

> ⚠️ **Piège** : optimiser le nombre d'instructions sans regarder les dépendances ni les ports. Un code court bloqué sur une chaîne dépendante peut être plus lent qu'un code plus long mais parallélisé. Une ligne de C peut devenir zéro, une ou plusieurs instructions ; `volatile` ne rend pas un accès sûr entre threads.

---

## 0.4 Exécution dans le désordre et prédiction de branches

Un processeur **in-order** s'arrêterait dès qu'une instruction attend une donnée mémoire. Un processeur **out-of-order** (OoO) possède une fenêtre d'instructions (ROB, par exemple **200 à 500 µops**) et un **scheduler** : il repère les µops dont les opérandes sont prêtes et les lance, même si elles sont plus loin dans le programme, puis **retire** les résultats dans l'ordre pour préserver le comportement visible. Deux mécanismes rendent cela possible :

1. **Le renommage des registres** : chaque écriture dans un registre architectural reçoit un registre physique libre ; deux instructions qui écrivent `rax` sans lien réel (fausses dépendances WAW/WAR) ne se bloquent plus.
2. **Le scheduler et l'exécution parallèle** : une µop prête part sur un port libre ; les chargements peuvent être émis vers L1/L2/DRAM et attendus sans bloquer le reste, dans la limite des buffers et des **MSHR** (*Miss Status Holding Registers*) qui suivent les cache misses en cours.

Exemple : `A` est un chargement rapide ; `B` un chargement DRAM lent que `C` utilise ; `D` et `E` sont des calculs indépendants. Le OoO exécute `A`, émet `B`, puis exécute `D` et `E` pendant l'attente de `B` ; `C` attend `B`, et le retrait reste dans l'ordre. Le parallélisme a tout de même des limites : ROB fini, ports en nombre fini, buffers et MSHR limités, branche mal prédite qui vide le pipeline, ou **alias mémoire** (le CPU ne sait pas si un store et un load visent la même adresse, donc il attend prudemment).

**Exemple chiffré — casser une chaîne.** Un checksum écrit `x = (x ^ v) * 1099511628211ULL` dans une boucle. Chaque itération dépend de la précédente : si la multiplication a une latence de 3 cycles, 1 000 itérations coûtent au moins **3 000 cycles**, soit 1 µs à 3 GHz. Avec quatre accumulateurs `x0..x3` traitant chacun un quart des données, le CPU mène quatre chaînes en parallèle et descend théoriquement vers **750 cycles** (0,25 µs), à condition que le compilateur ne refusionne pas les accumulateurs et que les ports de multiplication ne saturent pas. C'est le principe du **déroulage** (*loop unrolling*) et des accumulateurs multiples.

Une **branche** (`if`/`else`, boucle, `switch`, appel, retour) change le flot d'exécution. Le processeur doit charger et décoder l'instruction suivante **avant** de connaître le résultat : il devine grâce au **prédicteur de branches**. On distingue la branche conditionnelle (prédicteur directionnel, **BTB** pour la cible), les appels/retours (pile de retour matérielle) et les branches indirectes (`call *%rax`, tables de fonctions, `switch` compilé en saut indirect), plus difficiles à prédire.

Quand la prédiction est fausse (**misprediction**), le processeur annule le mauvais chemin et repart : le coût typique est de **15 à 25 cycles** sur les architectures modernes, variable selon la profondeur du pipeline et la pollution du cache. **Exemple chiffré** : un `if` dont la condition est un tirage à pile ou face et dont le corps coûte 2 cycles. Le prédicteur se trompe environ une fois sur deux : 50 % × 2 cycles + 50 % × (2 + 20) cycles = **12 cycles en moyenne**, contre 2 cycles si le test était résolu sans branche. Une version **sans branche** (`cmov` ou calcul des deux chemins puis sélection) exécute peut-être 4 cycles à chaque fois, mais sans vidage : 4 cycles constants au lieu de 12 en moyenne, et sans pics. À l'inverse, pour un test très rarement vrai (une erreur sur un million), la branche est très bien prédite et coûte négligeable. Les boucles sont bien prédites, sauf si le nombre d'itérations ou le chemin interne varie imprévisiblement ; un `switch` à cas aléatoires est un cas classique de mauvaise prédiction indirecte.

> 💡 **Idée clé** : Sur des données de marché aléatoires, chaque décision imprévisible peut coûter plus cher que le calcul qu'elle protège. `__builtin_expect`/`[[likely]]` orientent le placement du code mais ne suppriment pas la branche ; vérifie dans l'assembleur que le compilateur génère bien `cmov`. Les compteurs `perf stat -e branch-misses` et l'analyse `topdown-bad-spec` révèlent ce coût.

---

## 0.5 Mémoire et hiérarchie de caches

La DRAM est grande (plusieurs dizaines ou centaines de Gio) mais lente : environ **80 à 150 ns** pour un accès local, soit 250 à 450 cycles à 3 GHz. Les caches sont de petites mémoires SRAM rapides placées entre le cœur et la DRAM : l'idée est de garder près du cœur les données récemment ou bientôt utilisées.

| Niveau | Taille typique | Latence approximative | Partagé par |
|---|---|---|---|
| Registres | quelques centaines d'octets | 0-1 cycle | thread |
| L1 données / instructions | 32-64 Kio | 4-6 cycles | cœur physique (SMT) |
| L2 | 0,5-2 Mio | 12-18 cycles | cœur physique (SMT) |
| L3 / LLC | 16-128 Mio | 40-80 cycles | cœurs du CCD/socket |
| DRAM locale | plusieurs Gio | 80-150 ns (250-450 cycles) | nœud NUMA |
| DRAM distante | plusieurs Gio | 130-220 ns ou plus | autre socket |

Ces nombres sont des **ordres de grandeur** : le L1 est environ 100 fois plus rapide qu'un accès DRAM. Un cache miss DRAM coûte aussi une **ligne de cache** entière, pas seulement l'octet demandé.

📐 **[Schéma : l'échelle des latences CPU et mémoire](diagrams/anatomie-latence.svg)**

📐 **[Schéma : la hiérarchie des caches](diagrams/hierarchie-caches.svg)**

Le cache ne travaille pas à l'octet mais à la **ligne de cache** (*cache line*), généralement **64 octets** sur x86. Charger un octet fait charger les 64 octets de la ligne depuis le niveau inférieur : deux variables dans la même ligne sont solidaires. Une adresse se décompose en trois champs pour un cache à `N` voies :

```text
adresse : [      tag      |   index (set)   | offset dans la ligne ]
           bits hauts       bits du set        log2(taille ligne)
```

Un cache de 32 Kio, 8 voies, ligne de 64 octets contient 32 768 / (8 × 64) = **64 ensembles**, chacun pouvant contenir jusqu'à 8 lignes (les 8 voies). Deux adresses qui ont le même `index` mais des `tag` différents se disputent les voies : si plus de 8 lignes chaudes visent le même ensemble, il y a **conflit d'ensemble** et éviction mutuelle, même si le cache n'est pas plein ailleurs. Un parcours avec un pas de 32 Kio ou 64 Kio peut retomber systématiquement sur les mêmes ensembles.

Deux principes guident l'usage du cache : la **localité temporelle** (une donnée relue a des chances d'être encore là) et la **localité spatiale** (une donnée proche d'une autre déjà chargée est souvent dans la même ligne). Un accès séquentiel sur un tableau contigu bénéficie du **préfetcheur matériel**, qui détecte le motif et charge les lignes à l'avance ; une liste chaînée ou un accès aléatoire en DRAM ne peut pas être préchargé. **Exemple chiffré** : 20 accès aléatoires dépendants en DRAM à 100 ns coûtent environ **2 µs**, contre quelques dizaines de cycles si les données tiennent dans le cache.

Quand plusieurs cœurs partagent des données, un protocole de **cohérence** (par exemple **MESI** : *Modified*, *Exclusive*, *Shared*, *Invalid*) garantit qu'ils voient une vision cohérente. Une écriture dans une ligne détenue en lecture par un autre cœur doit d'abord obtenir la propriété exclusive (**RFO**, *Read For Ownership*) et invalider les copies : c'est le **true sharing** quand deux threads accèdent réellement à la même donnée. Le **false sharing** se produit quand deux threads écrivent des variables **différentes** situées sur la **même ligne de 64 octets** : chaque écriture invalide la ligne chez l'autre et provoque un ping-pong de cohérence coûteux. La correction typique est d'aligner et d'espacer les variables chaudes sur 64 octets (`alignas(64)`, padding).

```text
Mauvaise disposition : [compteur A | compteur B | ...] sur une même ligne de 64 octets
  -> A écrit, la ligne part chez A, B la reprend, A la reprend : ping-pong de cohérence.
Bonne disposition : [compteur A + padding 64 o] [compteur B + padding 64 o]
  -> chacun reste propriétaire de sa propre ligne.
```

> ⚠️ **Piège** : croire qu'un cache miss coûte toujours la même chose, ou que « mettre tout en cache » suffit. Un miss L3 coûte quelques dizaines de cycles, un miss DRAM plusieurs centaines ; le padding systématique gaspille de la mémoire et dégrade la localité s'il est appliqué à des données lues seules.

---

## 0.6 Pagination, TLB et mémoire virtuelle

Un programme ne manipule pas directement la mémoire physique : il utilise des **adresses virtuelles** dans un espace propre à chaque processus. Le processeur et le noyau les traduisent en **adresses physiques** grâce aux **tables de pages**, ce qui assure l'isolation entre processus, les droits d'accès (lecture, écriture, exécution), la pagination sur disque et le partage de pages. La mémoire est découpée en **pages** virtuelles de taille fixe, généralement **4 Kio**, et en **cadres physiques** (*frames*) de même taille.

Sur x86-64 à 4 niveaux, une adresse virtuelle de 48 bits utiles se découpe ainsi :

```text
bits 47..39 | 38..30 | 29..21 | 20..12 | 11..0
   9 bits     9 bits   9 bits   9 bits   12 bits
   PML4       PUD      PMD      PTE      offset dans la page
```

Chaque table contient **512 entrées de 8 octets** (4 Kio). Le registre `CR3` du processus pointe vers la table racine (PML4). Pour traduire une adresse de page de 4 Kio, le **page walker** matériel lit successivement l'entrée PML4, l'entrée PUD, l'entrée PMD et l'entrée PTE, puis combine l'adresse physique de la page avec l'offset de 12 bits : sans caches, cela ferait jusqu'à **4 accès mémoire supplémentaires** avant l'accès à la donnée. Avec une **page géante de 2 Mio**, l'entrée PMD décrit directement la page (bit `PS`) et l'offset utilise 21 bits ; avec une page de **1 Gio**, on s'arrête au niveau PUD et l'offset utilise 30 bits. Le page walk est plus court, et surtout une seule entrée TLB couvre une bien plus grande région.

Le **TLB** (*Translation Lookaside Buffer*) est un cache de traductions virtuelles → physiques. Sur un cœur moderne, on trouve un L1 dTLB de quelques dizaines d'entrées et un TLB de second niveau (STLB) de l'ordre de **1 500 à 2 000 entrées**. Si la traduction cherchée n'est pas dans le TLB, c'est un **TLB miss** : le matériel consulte des caches intermédiaires de tables de pages, puis lance un **page walk**. Un page walk coûte quelques dizaines de cycles si les tables sont en cache, plusieurs centaines si elles sont en DRAM. Sur un accès aléatoire, le coût du TLB miss s'ajoute en série au cache miss de la donnée.

```mermaid
flowchart LR
    VA["Adresse virtuelle"] --> TLB{"Présente dans le TLB ?"}
    TLB -->|"hit"| PA["Adresse physique"]
    TLB -->|"miss"| PW["Page walk : PML4 vers PUD vers PMD vers PTE"]
    PW --> PA
    PW -.->|"tables en DRAM"| COST["Plusieurs centaines de cycles"]
    style VA fill:#e8f1fb,stroke:#1d4ed8
    style TLB fill:#fff7e8,stroke:#9a5b06
    style PA fill:#e8f7f1,stroke:#047857
    style PW fill:#fdecec,stroke:#b91c1c
    style COST fill:#f3e8ff,stroke:#6b21a8
```

**Exemple chiffré : pourquoi les pages géantes.** Avec des pages de 4 Kio, 2 000 entrées de STLB couvrent au mieux 2 000 × 4 Kio = **8 Mio** de mémoire distincte. Une région de 1 Gio nécessite 262 144 pages de 4 Kio et ne peut pas tenir dans le TLB. Avec des pages de 2 Mio, la même région ne nécessite que **512 pages** et tient dans le STLB ; chaque entrée couvre 2 Mio. La page de 1 Gio réduit encore le nombre d'entrées, au prix d'une allocation très grossière.

Un **défaut de page** (*page fault*) survient quand le processeur accède à une page dont la traduction n'est pas présente ou valide : **mineur** si la page est déjà en mémoire ou s'il suffit de créer un mappage (quelques centaines de nanosecondes à quelques microsecondes), **majeur** si la page doit être lue depuis le stockage (des microsecondes à des millisecondes, inacceptable sur un chemin critique), **invalide** si l'accès est interdit (`SIGSEGV`). Deux familles de pages géantes existent sous Linux : les **THP** (*Transparent Huge Pages*), créées automatiquement ou à la demande via `madvise(MADV_HUGEPAGE)`, et les pages **hugetlbfs** (`MAP_HUGETLB`), réservées explicitement dans un pool. Les THP dépendent de la compaction mémoire et de `khugepaged`, ce qui introduit de la variabilité ; les hugetlbfs sont plus prévisibles mais demandent de dimensionner le pool et de le répartir par nœud NUMA.

Quand le noyau modifie une table de pages utilisée par un autre cœur (`munmap`, `mprotect`, `mremap`, changement de protection), il doit invalider les traductions correspondantes sur tous les cœurs concernés : ce sont les **TLB shootdowns**. Le noyau envoie des **IPI** (*Inter-Processor Interrupts*) aux autres cœurs, ce qui les interrompt et ajoute de la latence. Un programme qui alloue et libère de grands buffers en continu, ou qui change des protections en boucle, peut donc provoquer des pics de latence sur tous les threads du processus.

> ⚠️ **Piège** : `malloc` ne réserve pas immédiatement de la mémoire physique, et des pages géantes ne corrigent **pas** un mauvais placement NUMA : elles le rendent seulement plus grossier. Sur le hot path : pré-allouer, pré-toucher, verrouiller (`mlock`) et éviter `mmap`/`munmap`/`mprotect`.

---

## 0.7 Noyau, utilisateur, interruptions et IRQ

Un processeur x86 fonctionne à plusieurs **niveaux de privilège** (rings). Le code applicatif s'exécute en **mode utilisateur** (ring 3) : il ne peut pas accéder directement aux périphériques, à la mémoire du noyau ni modifier les tables de pages. Le **noyau** s'exécute en **mode noyau** (ring 0) et contrôle ces ressources. Un **appel système** (*syscall*) est la porte d'entrée contrôlée de l'utilisateur vers le noyau : `read`, `write`, `open`, `mmap`, `socket`, `futex`, etc. La transition coûte typiquement de l'ordre de **centaines de nanosecondes** (variable selon le CPU, les mitigations comme KPTI et l'état du cache), bien plus qu'un appel de fonction ordinaire (quelques cycles). Certaines opérations fréquentes sont accélérées par la **vDSO** : `clock_gettime(CLOCK_MONOTONIC)` peut lire une horloge partagée sans vrai appel système. Un **changement de contexte** (*context switch*) est plus lourd : sauvegarde/restauration des registres, changement éventuel d'espace d'adressage (donc de tables de pages/TLB) et mise à jour des structures du noyau ; il coûte de quelques centaines de nanosecondes à plusieurs microsecondes et pollue les caches.

Une **interruption** est un événement asynchrone qui force le CPU à suspendre le code courant pour exécuter un gestionnaire. On distingue les **IRQ matérielles** (paquet réseau, fin d'E/S), les **interruptions logicielles** et *softirqs* (traitement différé), les **NMI** (*Non-Maskable Interrupts*, erreur ou watchdog, non masquables), les **IPI** (d'un cœur à l'autre, par exemple pour un TLB shootdown ou une migration) et le **tick du timer** qui rend la main à l'ordonnanceur.

Le gestionnaire (**ISR**) doit être court : il acquitte le matériel, note le travail et renvoie souvent la suite à un mécanisme différé. Même court, chaque IRQ coûte un changement de mode, des sauvegardes de contexte et de la pollution de cache ; sur un chemin critique, une IRQ sur le mauvais cœur peut ajouter des microsecondes. On peut orienter certaines IRQ vers des cœurs dédiés via `/proc/irq/<n>/smp_affinity` ou `irqbalance`, et isoler les cœurs critiques (`isolcpus`, `nohz_full`, Module 6). Attention : l'isolation ne supprime ni les IPI de cohérence, ni les NMI, ni toute activité du firmware.

**Exemple chiffré.** Un service qui fait 50 000 appels système par seconde à 500 ns chacun consomme 25 ms de CPU par seconde, soit **2,5 % d'un cœur**, sans compter les caches pollués et les mitigations. Sur un événement critique, un seul appel système peut manger la moitié d'un budget de 1 µs. À l'inverse, un thread en **busy polling** qui interroge une file en mémoire sans appel système évite ces transitions, au prix d'un cœur occupé à 100 % et d'une consommation élevée.

> ⚠️ **Piège** : penser qu'un thread épinglé et temps réel ne subit plus aucune interruption, ou que `isolcpus` supprime tout le bruit.

---

## 0.8 NUMA : mémoire locale et distante

Sur un serveur mono-socket, tous les cœurs accèdent à la mémoire via le même contrôleur : c'est **UMA** (*Uniform Memory Access*). Sur un serveur multi-sockets (ou avec du *sub-NUMA clustering*), chaque socket ou groupe de cœurs possède son propre contrôleur mémoire et ses barrettes : c'est **NUMA** (*Non-Uniform Memory Access*). Un nœud NUMA regroupe des CPU et un ensemble de mémoire physique. Un cœur accède à la mémoire de **son nœud** avec la latence locale (par exemple **80-120 ns**) et à la mémoire d'un **autre nœud** en traversant l'interconnexion inter-sockets (par exemple **130-220 ns**, parfois plus selon la congestion). La bande passante distante est elle aussi plus faible et partagée entre tous les flux qui traversent le lien.

```text
Nœud 0 : CPU 0..15, L3, contrôleur mémoire 0, DRAM locale 0   ~80-120 ns
                 <---- UPI / Infinity Fabric (interconnexion) ---->
Nœud 1 : CPU 16..31, L3, contrôleur mémoire 1, DRAM locale 1  ~130-220 ns
```

`numactl -H` affiche la matrice des distances relatives : une diagonale à 10 et une valeur hors diagonale à 21 signifient que l'accès distant est environ **deux fois plus coûteux en latence relative**. Ces distances sont des indicateurs, pas des nanosecondes absolues : mesure sur ta machine.

**First-touch : qui touche la page en premier la possède.** Un `malloc` ou un `mmap` réserve surtout de l'**espace virtuel** ; la page physique est allouée au **premier toucher** (*first-touch*), c'est-à-dire au premier accès en écriture (ou au premier accès selon le type de mapping), **sur le nœud NUMA du cœur qui exécute cet accès**. Conséquence classique : le thread principal, sur le nœud 0, alloue et initialise un grand tableau, puis lance un thread de travail sur le nœud 1. Les pages sont déjà sur le nœud 0 ; le thread du nœud 1 fera des accès distants pendant toute sa vie. Chaque thread doit donc allouer et initialiser ses propres buffers sur son nœud, ou une politique mémoire (`mbind`, `set_mempolicy`) doit être appliquée **avant** le premier toucher.

| Politique | Effet | Usage typique |
|---|---|---|
| `MPOL_DEFAULT` | suit le comportement local/first-touch | comportement par défaut |
| `MPOL_LOCAL` | alloue sur le nœud du CPU courant | buffer d'un thread local |
| `MPOL_BIND` | alloue uniquement sur les nœuds listés, échoue sinon | garantir la localité |
| `MPOL_PREFERRED` | préfère un nœud, se replie ailleurs si indisponible | souplesse |
| `MPOL_INTERLEAVE` | répartit les pages en tourniquet entre nœuds | bande passante agrégée, latence variable |

`mbind` s'applique à une plage d'adresses, `set_mempolicy` à la politique par défaut du thread. Un cgroup `cpuset` restreint à la fois les CPU (`cpuset.cpus`) et les nœuds mémoire (`cpuset.mems`). Le **NUMA balancing** du noyau (`kernel.numa_balancing`) tente de déplacer pages et threads vers leur nœud d'usage, mais il introduit des défauts de page et des migrations : sur un serveur HFT, on préfère généralement le désactiver et gérer le placement explicitement.

> ⚠️ **Piège** : `mlock` empêche le swap et l'éviction des pages verrouillées, mais **ne choisit pas le nœud** ; un buffer verrouillé peut parfaitement être sur le nœud distant. Agrandir les pages géantes ne rapproche pas non plus la mémoire.

---

## 0.9 Lire `lscpu`, `numactl -H` et `perf stat`

Cette section est un mode d'emploi de lecture. Les valeurs sont des exemples typiques ; les tiennes différeront. L'objectif est de repérer la topologie, les caches, le SMT et les premiers indicateurs de performance avant de lancer les TP.

### `lscpu` : la carte du processeur

Exemple : 2 sockets, 8 cœurs physiques par socket, 2 threads par cœur, soit 2 × 8 × 2 = **32 CPU logiques**, répartis en 2 nœuds NUMA (un par socket).

```text
Architecture: x86_64          On-line CPU(s) list: 0-31
Vendor ID:    AuthenticAMD
  Thread(s) per core:  2      Core(s) per socket: 8
  Socket(s):           2      NUMA node(s):        2
  CPU(s):              32
  L1d cache:           1 MiB (32 instances)
  L2 cache:            16 MiB (16 instances)
  L3 cache:            64 MiB (2 instances)
  NUMA node0 CPU(s):   0-15   NUMA node1 CPU(s): 16-31
  Flags:               ... avx2 avx512f ... la57 pcid pdpe1gb ...
```

**Lecture pas à pas :**

1. **`CPU(s): 32`** est le nombre de CPU **logiques** visibles. Vérifie le produit `Socket(s) × Core(s) per socket × Thread(s) per core = 2 × 8 × 2 = 32` ; sinon, la plateforme est virtuelle/hybride ou une ligne est interprétée différemment.
2. **`Thread(s) per core: 2`** indique que SMT est actif : chaque cœur expose deux threads matériels.
3. **`NUMA node(s): 2`** et `NUMA node0 CPU(s): 0-15` donnent la répartition des CPU logiques entre nœuds ; ici socket 0 = nœud 0, socket 1 = nœud 1.
4. **Caches** : `L1d cache: 1 MiB (32 instances)` signifie 32 instances dont la somme fait 1 Mio, soit environ 32 Kio par instance ; `L2 cache: 16 MiB (16 instances)` correspond à 1 Mio par cœur physique (il y en a 16) ; `L3 cache: 64 MiB (2 instances)` à 32 Mio par socket. Lis toujours le **nombre d'instances**, pas seulement le total.
5. **`Flags`** : `avx2`/`avx512f` indiquent les extensions vectorielles ; `pdpe1gb` les pages de 1 Gio ; `pcid` les identifiants de contexte TLB ; `la57` les adresses virtuelles sur 5 niveaux ; `hypervisor` signale une machine virtuelle, où compteurs et réglages peuvent être masqués.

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

Deux lignes avec le même `CORE` et le même `SOCKET` sont des frères SMT (ici 0 et 8, pas nécessairement des numéros voisins). Deux CPU avec le même `NODE` mais des `CORE` différents sont deux cœurs physiques du même nœud. Pour une vue graphique, `lstopo` ou `lstopo --of console` affiche l'arbre sockets/cœurs/caches.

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
- **`node distances`** : la diagonale vaut 10 (local) ; 21 en face signifie un accès distant environ deux fois plus coûteux en latence relative. Ce n'est pas une latence en ns, mais cela suffit à repérer un mauvais placement.
- `numactl --show` donne la politique du processus courant ; `numastat` et `numastat -p <pid>` montrent les allocations par nœud (un `Numa_Miss` élevé signale des accès distants ou une allocation hors politique). `numactl --cpunodebind=0 --membind=0 ./app` épingle CPU et mémoire sur le nœud 0, mais ne remplace pas le first-touch à l'intérieur du processus.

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

**Lecture pas à pas :**

1. **`cycles` / `time elapsed`** donne une fréquence moyenne approximative : ici 2 milliards de cycles en 0,6667 s = 3,0 GHz. Ce n'est pas la fréquence instantanée ; elle mélange périodes actives et changements de fréquence. Compare `cycles` à `ref-cycles` pour une indication relative.
2. **`instructions / cycles`** = **IPC**. Ici 4 milliards / 2 milliards = **2,0 instructions par cycle**. Ce n'est ni bon ni mauvais en soi : un IPC bas peut venir de dépendances, de cache misses ou de branches ; croise-le avec les autres compteurs et la latence mesurée.
3. **`branch-misses / branches`** = taux de mauvaises prédictions : 25 M / 500 M = **5 %**. Un taux élevé sur du code critique oriente vers la prédiction de branches.
4. **`cache-misses / cache-references`** : ici 10 %. Attention à la définition générique : selon le CPU, ces événements peuvent compter la LLC ou un autre niveau. Préfère des événements plus précis (`L1-dcache-load-misses`, `LLC-load-misses`, `dTLB-load-misses`) si disponibles ; vérifie avec `perf list`.
5. **`-r 5`** répète la mesure 5 fois : regarde la **dispersion entre runs**, pas seulement la moyenne. Un résultat qui varie de 20 % ne permet pas de conclure à un gain de 5 %.
6. **Limites** : `<not supported>` ou `<not counted>` signifie que le CPU, le noyau ou la VM n'expose pas le compteur ; `perf_event_paranoid` peut refuser la mesure (utilise `sudo` ou une capability ponctuelle plutôt que d'abaisser la sécurité en production). `perf stat` perturbe peu, mais fais un warm-up, fige la fréquence si possible et documente la charge.

**Exercice rapide de lecture.** Avec les chiffres ci-dessus, calcule : (a) le temps d'un cycle à cette fréquence ; (b) le nombre de cycles de pénalité si les 25 M de branch-misses coûtent chacun 20 cycles ; (c) la part des cycles consommée par ces erreurs. **Réponses** : (a) 1 / 3 GHz ≈ **0,333 ns** ; (b) 25 M × 20 = **500 M cycles** ; (c) 500 M / 2 000 M = **25 % des cycles**. Une branche imprévisible sur 5 % des branches peut donc dominer un budget.

---

## 0.10 Auto-évaluation et manipulations guidées

Avant de passer au Module 1, réponds oralement ou par écrit à ces dix questions. Si une réponse hésite, relis la section indiquée.

1. Pourquoi 64 octets s'écrivent-ils `0x40`, et pourquoi une page de 4 Kio s'écrit-elle `0x1000` ? *(0.1)*
2. Un cœur à 3 GHz exécute une chaîne dépendante de 900 cycles. Combien de temps cela prend-il ? Et à 2,4 GHz ? *(0.1)*
3. Deux CPU logiques `4` et `5` ont le même `CORE` dans `lscpu -e`. Que se passe-t-il si on y place producteur et consommateur ? *(0.2)*
4. Quelle est la différence entre latence et débit d'une instruction ? Donne l'exemple d'une division et d'une addition. *(0.3)*
5. Pourquoi quatre accumulateurs peuvent-ils accélérer une boucle dont le nombre d'opérations ne change pas ? *(0.4)*
6. Pourquoi un `if` aléatoire coûte-t-il plus cher qu'un `cmov`, et dans quel cas l'inverse est-il vrai ? *(0.4)*
7. Que signifie *false sharing* ? Comment le corriger sans casser la localité ? *(0.5)*
8. Pourquoi une page de 4 Kio ne couvre-t-elle que 4 Kio dans le TLB, et quel est l'intérêt d'une page de 2 Mio ? *(0.6)*
9. Pourquoi un `malloc` suivi d'un `memset` sur le nœud 0 place-t-il les pages sur le nœud 0 ? *(0.8)*
10. Que lisent `Thread(s) per core: 2`, `pdpe1gb`, `Numa_Miss` et `branch-misses` ? *(0.2, 0.9)*

**Corrigé express** : (1) 64 = `0x40` et 4 096 = `0x1000`, car un chiffre hexadécimal vaut 4 bits ; (2) 300 ns à 3 GHz, 375 ns à 2,4 GHz ; (3) frères SMT : ils partagent L1/L2, TLB et ports, donc place-les sur deux `CORE` distincts ; (4) la latence est le temps d'une opération, le débit le nombre d'opérations par cycle (division coûteuse, addition rapide) ; (5) les quatre accumulateurs cassent la chaîne de dépendances et remplissent les ports ; (6) une branche imprévisible vide le pipeline (15-25 cycles), mais reste rentable pour un cas rare et bien prédit ; (7) variables différentes sur la même ligne de 64 octets, à aligner/espacer ; (8) le TLB stocke des traductions de pages, une page géante réduit le nombre d'entrées ; (9) le first-touch alloue sur le nœud du CPU qui écrit le premier ; (10) SMT actif, pages de 1 Gio, accès hors nœud local, branches mal prédites.

**Manipulation guidée (30 min, machine de test).** Exécute ces commandes, qui sont **non destructives** :

```bash
lscpu | grep -E 'Socket|Core|Thread|NUMA|L1d|L2|L3|Flags'
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
numactl -H
cat /sys/devices/system/cpu/cpu0/topology/thread_siblings_list
perf stat -e cycles,instructions,branches,branch-misses -r 5 ./votre_binaire
```

> 🛠️ **Commande** : vérifie le produit `Socket(s) × Core(s) per socket × Thread(s) per core = CPU(s)`, repère une paire de frères SMT, lis la diagonale de `numactl -H`, puis interprète IPC et taux de branch-misses (utilise `sudo` ponctuellement si `perf_event_paranoid` refuse la mesure). Ces lectures sont non destructives ; ne modifie à ce stade ni `kernel.numa_balancing`, ni `isolcpus`, ni le gouvernor, ni les pages géantes : chaque réglage sera présenté avec son rollback.

---

## 🧠 Vérifie ta compréhension

1. Pourquoi 64 octets s'écrivent-ils `0x40` et 4 096 octets `0x1000` ?
<details><summary>Voir la réponse</summary> Un chiffre hexadécimal représente 4 bits : 64 = 4 × 16 = `0x40`, et 4 096 = 16^3 = `0x1000`. En C, `0x` signale la base 16.</details>

2. Un cœur à 3 GHz exécute 900 cycles : combien de temps cela dure-t-il ? Et à 2,4 GHz ?
<details><summary>Voir la réponse</summary> 900 / 3·10^9 = 300 ns ; 900 / 2,4·10^9 = 375 ns. Le nombre de cycles est identique, seule la durée du cycle change.</details>

3. Deux CPU logiques `4` et `5` partagent le même `CORE`. Que se passe-t-il si on y place un producteur et un consommateur ?
<details><summary>Voir la réponse</summary> 4 et 5 sont deux threads matériels d'un même cœur physique : ils partagent les unités d'exécution, L1/L2, le TLB et le prédicteur. Producteur et consommateur se disputent le matériel, ce qui crée contention et latence imprévisible. Choisis deux `CORE` distincts, et vérifie le CCD/la LLC si nécessaire.</details>

4. Pourquoi une chaîne de 1 000 itérations dépendantes coûte-t-elle au moins 3 000 cycles si chaque multiplication a une latence de 3 cycles ? Pourquoi quatre accumulateurs accélèrent-ils le même travail ?
<details><summary>Voir la réponse</summary> Chaque itération attend le résultat de la précédente : 1 000 × 3 = 3 000 cycles au minimum. Quatre accumulateurs indépendants créent quatre chaînes parallèles exécutées sur plusieurs ports ; le plancher théorique tombe vers 750 cycles (0,25 µs à 3 GHz), si le compilateur ne refusionne pas les accumulateurs et que les ports ne saturent pas.</details>

5. Qu'est-ce que le *false sharing* et comment le corriger sans casser la localité ?
<details><summary>Voir la réponse</summary> Deux threads écrivent des variables **différentes** situées sur la même ligne de cache de 64 octets ; chaque écriture invalide la ligne chez l'autre (ping-pong de cohérence). On aligne et espace les variables chaudes sur 64 octets (`alignas(64)`, padding) sans ajouter de padding aux données lues seules, ce qui préserverait la localité.</details>

6. Que signifient `Thread(s) per core: 2`, `pdpe1gb`, `Numa_Miss` et un taux de `branch-misses` de 5 % ?
<details><summary>Voir la réponse</summary> SMT est actif (deux threads matériels par cœur) ; `pdpe1gb` indique le support des pages de 1 Gio ; `Numa_Miss` compte les accès mémoire ayant manqué le nœud local ; 5 % de `branch-misses` est la proportion de branches mal prédites, à croiser avec le coût de 15 à 25 cycles par misprediction.</details>

---

## ✅ Synthèse

- **Hexadécimal et unités** : 1 chiffre hex = 4 bits ; ligne de cache = 64 octets = `0x40` ; page = 4 Kio = `0x1000`. `1 cycle = 1/f` ; à 3 GHz, 1 cycle = 0,333 ns et 1 µs = 3 000 cycles. Distingue préfixes binaires (Kio, Mio, Gio) et décimaux (k, M, G).
- **Topologie** : socket → cœur physique → thread matériel. SMT expose deux threads qui partagent ALU, L1/L2, TLB et prédicteur. Chez AMD, les CCD/CCX définissent le partage de la L3 ; ne devine jamais la topologie, lis `lscpu -e` et `lstopo`.
- **Instructions et pipeline** : le CPU voit des µops, pas du C. Fetch → Decode → Rename/Allocate → Issue/Execute → Memory → Retire. Ce qui compte est la **chaîne de dépendances** et la disponibilité des ports, pas le nombre d'instructions.
- **Exécution dans le désordre et branches** : ROB de 200 à 500 µops, renommage des registres, scheduler, MSHR ; limité par la fenêtre, les ports, les buffers et les branches mal prédites (15 à 25 cycles). Une branche imprévisible coûte souvent plus cher que le calcul qu'elle protège ; `cmov`/code sans branche gagne sur les décisions aléatoires courtes, la branche reste rentable pour les cas rares et bien prédits.
- **Caches** : registres 0-1 cycle, L1 4-6, L2 12-18, L3 40-80, DRAM locale 80-150 ns, distante 130-220 ns. Ligne de 64 octets ; localité temporelle/spatiale ; cohérence MESI, RFO, false sharing à corriger par alignement.
- **Pagination et TLB** : 4 niveaux x86-64 (PML4, PUD, PMD, PTE), tables de 512 entrées de 8 octets. Le TLB couvre peu avec des pages de 4 Kio (2 000 entrées = 8 Mio) ; les pages de 2 Mio ou 1 Gio réduisent les misses. Défauts mineurs/majeurs, THP, hugetlbfs, TLB shootdowns par IPI.
- **Noyau, IRQ, NUMA et outils** : un appel système coûte des centaines de ns, un changement de contexte davantage ; les IRQ, NMI, IPI et le timer interrompent le chemin critique. Le first-touch place les pages sur le nœud du cœur qui les touche ; `mlock` ne choisit pas le nœud. `lscpu`/`lscpu -e` donnent la topologie, `numactl -H` les nœuds et distances, `perf stat` l'IPC, les branches, les caches et les migrations. Reçois toujours les chiffres comme des ordres de grandeur à mesurer sur ta machine.

> ✅ **À retenir** : la performance HFT commence par cette carte mentale. Le Module 1 va transformer cette carte en **protocole de mesure** : que mesurer, comment convertir en nanosecondes, et pourquoi la moyenne ne suffit jamais.

---

> [Index](README.md) · [Module 1 →](02-module-1-latence.md)
