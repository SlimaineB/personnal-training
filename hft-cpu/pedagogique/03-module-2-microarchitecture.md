# Module 2 — Microarchitecture et topologie

> [← Module 1](02-module-1-latence.md) · [Index](README.md) · [Module 3 →](04-module-3-caches.md)

## 📖 Leçon du jour

Un CPU moderne n'exécute pas les instructions dans l'ordre du programme : il les découpe en **micro-opérations**, les renomme, les place dans une fenêtre d'exécution hors ordre, les lance dès que leurs données sont prêtes sur des **ports d'exécution** parallèles, puis les retire dans l'ordre. Ce module t'apprend **où passent les cycles** — front-end, exécution, mémoire, mauvaises prédictions de branches — et comment lire la **topologie réelle** d'un serveur (sockets, nœuds NUMA, cœurs, SMT, LLC, CCD/CCX) pour en déduire les placements à éviter.

Tu verras aussi le coût des **mitigations matérielles** (KPTI, Spectre, MDS/TAA…), les réglages **BIOS/firmware/virtualisation** qui changent la latence et le jitter, et tu feras un **atelier pratique** pour mesurer IPC et dépendances avec `perf stat`.

**Durée** : 3 h 30 · **Prérequis** : Module 1 · **TP associé** : aucun (à intégrer au TP 6).

> 💡 **Idée clé** : La latence se joue sur les **dépendances, les branches, les accès mémoire et la topologie**, pas sur le seul nombre d'instructions. L'IPC est un symptôme utile, pas une cible.
>
> Tous les chiffres (cycles, ns, tailles) sont des **ordres de grandeur** : ton matériel, ton microcode et ta charge décident.

---

## 🎼 L'analogie du prof : la cuisine de restaurant

Le **front-end** est le commis qui prend les commandes, les lit et les découpe en tâches élémentaires (les **µops**) : il parie sur la suite grâce au **prédicteur de branches** pour ne pas s'arrêter. Le **renommage** remplace les noms de casseroles partagés par des casseroles uniques, ce qui évite que deux plats « écrivent dans la même poêle » sans lien réel. Le **ROB** est le ticket de commande : le chef peut cuire un plat prêt même si un autre attend un ingrédient, mais il **dresse les assiettes dans l'ordre** des commandes. Les **ports d'exécution** sont les postes de cuisson (rôtisseur, friteuse, planche) : trop de plats qui veulent le même poste attendent. Un **chargement DRAM** est le livreur qui part à l'entrepôt : pendant ses 300 cycles d'absence, le chef avance sur les autres plats, jusqu'à ce que le comptoir (ROB) soit plein.

La **topologie**, c'est le plan du restaurant : deux cuisiniers SMT partagent le même poste et les mêmes casseroles (L1/L2, TLB, ALU), deux cœurs d'un même CCD partagent leur desserte (L3), et deux sockets ont chacun leur chambre froide (DRAM locale), distante pour l'autre socket. Les **mitigations**, enfin, sont les règles d'hygiène : elles protègent les clients, mais chaque lavage de mains (transition noyau/utilisateur) coûte du temps.

---

## 2.1 Où passent les cycles : pipeline, µops et ports

Commençons par fixer le vocabulaire, car tout le reste du module l'utilise :

| Terme | Définition simple |
|---|---|
| **µop** | opération interne élémentaire en laquelle le CPU décompose une instruction x86 ; le front-end en fournit, les ports en exécutent |
| **Front-end** | partie qui cherche, prédit, décode et alimente en µops : BTB, prédicteur, cache d'instructions, µop cache |
| **Back-end** | partie qui renomme, ordonne, exécute et retire : registres physiques, ROB, ports, unités mémoire |
| **ROB** | *Reorder Buffer*, fenêtre circulaire qui suit les µops en vol et impose le retrait dans l'ordre ; sa taille borne le parallélisme visible |
| **Renommage** | remplace un registre architectural (`rax`…) par un registre physique pour éliminer les fausses dépendances WAW/WAR |
| **Port d'exécution** | unité spécialisée (ALU, multiplicateur, chargement, branche, magasin) ; les µops qui visent le même port attendent |
| **IPC** | *instructions per cycle* : instructions retirées divisées par cycles ; indicateur de remplissage, pas une cible |
| **Top-down** | classification des cycles en retire, bad speculation, front-end bound et back-end bound |
| **SMT** | deux threads matériels partageant un cœur, ses L1/L2, son TLB et ses ports |
| **LLC** | cache de dernier niveau (souvent L3), partagé par socket, CCD ou tranche selon la plateforme |
| **CCD / CCX** | bloc de cœurs avec sa tranche de L3 chez AMD ; deux cœurs de CCD différents ne partagent pas la L3 |
| **Mitigation** | correctif matériel/microcode/noyau contre une attaque par canal auxiliaire (KPTI, retpoline, IBRS, vidages MDS…) |
| **PCID** | identifiant de contexte dans le TLB, qui évite un vidage complet lors des bascules de `CR3` |

Le **pipeline** moderne ressemble à ceci :

```mermaid
flowchart LR
    F["Fetch<br/>L1I et prédiction"] --> D["Decode<br/>x86 vers µops"]
    D --> R["Rename / Allocate<br/>registres physiques et ROB"]
    R --> I["Issue / Execute<br/>ports ALU, AGU, branches"]
    I --> M["Memory<br/>L1, L2, L3, DRAM"]
    M --> W["Retire<br/>ordre du programme"]
    style F fill:#e8f1fb,stroke:#1d4ed8
    style D fill:#e8f7f1,stroke:#047857
    style R fill:#e8f7f1,stroke:#047857
    style I fill:#fff7e8,stroke:#9a5b06
    style M fill:#fdecec,stroke:#b91c1c
    style W fill:#f3e8ff,stroke:#6b21a8
```

📐 **[Schéma : pipeline, exécution dans le désordre et topologie](diagrams/microarchitecture.svg)**

**Mécanisme pas à pas : suivre une µop dans le cœur.** Prenons quatre instructions : `I1: add rax, rbx` (prête), `I2: imul rcx, rax, 3` (dépend de I1), `I3: mov rdx, [rsi]` (chargement qui part en DRAM), `I4: add r8, 9` (indépendante). Le schéma est simplifié : largeur 4, addition 1 cycle, chargement L1 4 cycles, chargement DRAM 300 cycles.

1. **Fetch** : le front-end lit le bloc d'instructions qui contient I1 à I4 et prédit la suite (ici un flux droit).
2. **Decode** : chaque instruction devient une ou plusieurs µops. `mov rdx, [rsi]` produit une µop de calcul d'adresse et une µop de chargement ; `imul` produit une µop de multiplication.
3. **Rename/Allocate** : I1 et I2 écrivent `rax` puis `rcx` ; le matériel leur attribue des registres physiques distincts. I4 écrit `r8` sans conflit. Les quatre entrées sont réservées dans le ROB.
4. **Issue** : au cycle suivant, I1 part sur un port ALU et I3 part sur un port de chargement. Le chargement manque L1, remplit un **MSHR** (*Miss Status Holding Register*) et part vers L2/L3/DRAM. Pendant ces 300 cycles, I4 est lancée sur un autre port ALU car elle est prête ; elle se termine et attend son tour de retrait.
5. **Dépendance** : I2 ne peut pas partir tant que le résultat de I1 n'est pas disponible ; elle attend 1 cycle (latence de l'addition), puis s'exécute.
6. **Retire** : I1 et I2 se retirent dès qu'ils ont fini, dans l'ordre. Le retrait des instructions suivantes attend que I3, qui a raté le cache, soit terminée, à moins que le ROB ne se remplisse. C'est pourquoi **un seul chargement DRAM peut figer le débit du retrait** malgré des unités ALU libres.

**Exemple chiffré : latence, débit et port saturé.** Un calcul de prix doit faire, par événement, 20 multiplications indépendantes en 64 bits et 20 additions dépendantes en chaîne.

- Les 20 multiplications indépendantes s'exécutent sur 2 ports de multiplication à raison d'une par cycle chacune : environ **10 cycles de débit**, mais chaque multiplication a une latence de 3 cycles, donc la dernière finit au moins au cycle 12.
- Les 20 additions dépendantes, avec une latence de 1 cycle et un port unique par chaîne, prennent environ **20 cycles**, même si le CPU a d'autres ports libres.
- En parallèle, le chemin le plus long (la chaîne d'additions, 20 cycles, plus le démarrage) domine ; ajouter des multiplications indépendantes ne coûte presque rien tant que les ports ne saturent pas. À l'inverse, ajouter une multiplication **dans** la chaîne allonge le chemin.

Pour savoir *pourquoi* un code est lent, l'analyse **top-down** classe les cycles en quatre catégories (`perf stat --topdown` ou événements `topdown.*` selon le CPU) :

| Catégorie | Signification | Indices typiques |
|---|---|---|
| **Retiring** | instructions utiles retirées | IPC élevé, peu de stalls |
| **Bad speculation** | travail jeté (branches mal prédites) | `branch-misses` élevé, `topdown-bad-spec` |
| **Frontend bound** | le front-end ne fournit pas assez de µops | I-cache misses, décodage, gros code |
| **Backend bound** | ports saturés ou attente mémoire | `stalled-cycles-backend`, cache misses, `memory_bound` |

Un code de trading typique est souvent **backend/mémoire** : il attend des données qui ne sont pas dans le cache. Avant d'optimiser une chaîne de calculs, vérifie que tu n'es pas simplement en attente de DRAM ou d'un accès non local.

> ⚠️ **Piège** : croire que l'IPC élevé signifie « code rapide ». Un code de 10 000 instructions à IPC 4 fait 2 500 cycles ; un code de 500 instructions à IPC 1,5 en fait 333. La bonne question est : **quel est le chemin de dépendances le plus long et quelles ressources sont saturées ?**

---

## 2.2 Dépendances, exécution dans le désordre et branches

**Débit contre latence des instructions.** Une addition a une latence de 1 cycle et un débit de plusieurs par cycle ; une multiplication entière a une latence de quelques cycles et un débit d'une ou deux par cycle ; une division entière a une latence de plusieurs dizaines de cycles et un débit faible. Le chemin critique dépend surtout de la **chaîne de dépendances** : 100 additions dépendantes prennent environ 100 cycles, tandis que 100 additions indépendantes s'exécutent en une fraction de cela. Le compilateur et le CPU réordonnent les indépendantes ; ils ne peuvent pas casser une dépendance de données.

Prenons une boucle de checksum ou de mise à jour de prix : chaque itération lit un tableau, applique une multiplication et un XOR, puis réinjecte le résultat dans l'itération suivante. La dépendance impose une latence égale au produit de la longueur de la chaîne par la latence de l'opération critique : si la multiplication a une latence de **3 cycles** et que la chaîne comporte **1 000 itérations dépendantes**, le plancher est de **3 000 cycles**, quelle que soit la largeur du CPU. Le même travail écrit avec **quatre accumulateurs indépendants** peut utiliser quatre ports d'exécution en parallèle et descendre près de **750 cycles**, à condition que le compilateur accepte de réordonner et que les boucles soient dépliées. C'est le rôle du *loop unrolling* et des accumulateurs multiples : ne pas réduire le nombre d'opérations, mais **casser la chaîne de dépendances**.

**Exécution dans le désordre.** Le processeur **out-of-order** (OoO) possède une fenêtre (ROB, par exemple **200 à 500 µops**) et un scheduler : il lance les µops dont les opérandes sont prêtes, même si elles sont plus loin dans le programme, puis retire les résultats dans l'ordre. Le **renommage** élimine les fausses dépendances WAW/WAR ; les chargements sont suivis par des **MSHR** et peuvent être attendus sans bloquer le reste. Mais le désordre a des limites : ROB fini, ports en nombre fini, buffers et MSHR limités, branche mal prédite qui vide le pipeline, et **alias mémoire** (le CPU ne sait pas si un store et un load visent la même adresse, donc il attend prudemment).

**Prédiction de branches.** Une branche conditionnelle imprévisible coûte couramment **15 à 25 cycles** sur les architectures modernes, à vérifier avec `perf stat -e branch-misses`. Un `if` sur un événement de marché aléatoire peut donc coûter plus cher que le calcul qu'il protège : le pipeline est vidé, les instructions du mauvais chemin sont jetées, et il faut repartir de la bonne cible. Les techniques : **branches sans condition** (*branchless*), `cmov`, tables de correspondance, données triées, traitement par lots, ou acceptation explicite du coût. Quand la condition est rarement vraie et bien prédite (une erreur sur un million), la branche reste au contraire très rentable. Le prédicteur apprend les motifs réguliers et les boucles ; les branches indirectes (`call *%rax`, tables de fonctions, `switch` aléatoire) sont les plus difficiles. `__builtin_expect`/`[[likely]]` orientent le placement du code mais ne suppriment pas la branche ; inspecte l'assembleur pour vérifier que le compilateur génère bien `cmov`.

> 💡 **Idée clé** : Le CPU ne « voit » pas le C ; il voit des µops, des dépendances de données, des ports et des accès mémoire. Deux codes qui font la même chose diffèrent par le nombre de µops, la longueur des chaînes, les ports utilisés et les accès mémoire.

---

## 2.3 IPC, fréquence et latence

La latence en secondes est le produit du nombre de cycles par la durée d'un cycle :

$$T = \frac{N_{\text{cycles}}}{f}$$

Optimiser la latence peut donc passer par **réduire les cycles** (code, cache, TLB) ou **augmenter la fréquence** (turbo, refroidissement, governor). Les deux interagissent : une charge vectorielle intense ou un nombre élevé de cœurs actifs peut réduire la fréquence turbo ; un code qui consomme moins de cycles peut aussi permettre un turbo plus élevé, surtout s'il utilise moins de cœurs simultanément. Sur les serveurs multi-cœurs, la fréquence n'est pas uniforme : elle dépend du nombre de cœurs actifs, de la puissance, de la température, des limites de package et du refroidissement. En HFT, on privilégie souvent des fréquences plus basses mais **stables** plutôt qu'un turbo agressif qui varie avec la charge et crée du jitter. C'est un arbitrage à mesurer sur ta charge réelle. La fréquence **uncore** (anneau, contrôleur mémoire, LLC) peut aussi être réglée séparément : une fréquence uncore basse augmente la latence LLC et mémoire sans que les fréquences des cœurs le montrent.

**L'IPC** (*instructions per cycle*) = instructions retirées / cycles. Un IPC élevé n'est pas une fin en soi. Appliquons la formule à un exemple chiffré : un étage de décodage A exécute **500 instructions utiles à IPC 1,5**, soit **333 cycles**, soit environ **111 ns à 3 GHz**. Un étage B exécute **10 000 instructions à IPC 4**, soit **2 500 cycles**, soit environ **833 ns**. B a un « meilleur IPC » et pourtant il est **sept fois plus lent**. L'IPC est un **symptôme**, pas une cible : la métrique de décision reste le temps par événement et sa distribution. Un IPC très bas avec peu de cache misses signale souvent des dépendances de données ou des mauvaises prédictions ; un IPC bas avec beaucoup de `stalled-cycles-backend` signale la mémoire ; un IPC bas avec *frontend bound* signale le décodage, un code trop gros ou des sauts fréquents.

**Méthode pas à pas : diagnostiquer un IPC bas.** Ne dis pas « le CPU est lent » ; procède dans cet ordre :

1. **Vérifie la charge et la fréquence réelles.** Un IPC mesuré pendant une baisse de fréquence n'est pas comparable. Relève `cycles`, `ref-cycles`, `time elapsed` et, si possible, `turbostat` ; le rapport `cycles / ref-cycles` indique la fréquence relative du cœur.
2. **Vérifie le pinning et les migrations.** `context-switches` et `cpu-migrations` doivent être quasi nuls sur un thread épinglé et isolé. Une migration entre cœurs de fréquences ou de localités différentes fausse la moyenne.
3. **Regarde les mauvaises spéculations.** `branch-misses / branches` et `topdown-bad-spec` disent si le pipeline jette du travail sur des branches imprévisibles.
4. **Regarde la mémoire.** `stalled-cycles-backend`, `L1-dcache-load-misses`, `LLC-load-misses`, `dTLB-load-misses` disent si le back-end attend des données. C'est le cas le plus courant dans un parseur ou un carnet.
5. **Regarde le front-end.** Un IPC bas avec peu de misses mémoire et peu de branches mal prédites peut venir de sauts/retours fréquents, d'un code trop gros pour l'I-cache/µop cache ou de dépendances. `topdown-fe-bound` ou `frontend_bound` le confirme.
6. **Regarde les ports et les dépendances.** Beaucoup d'opérations sur un seul port (division, multiplication vectorielle) ou une chaîne dépendante longue donnent un IPC bas sans miss mémoire ; l'analyse des ports (`perf stat -e uops_dispatched_port.*` selon CPU) aide.

> 🛠️ **Commande** : `perf stat -e cycles,ref-cycles,instructions,branches,branch-misses,stalled-cycles-backend,stalled-cycles-frontend -r 5 taskset -c 2 ./bench`. Compare toujours des runs sur le même cœur, avec la même charge et la même fréquence, et regarde la dispersion entre runs.

---

## 2.4 Lire la topologie : sockets, NUMA, SMT, LLC

La topologie réelle est la carte qui détermine où placer les threads, les buffers, les IRQ et les files NIC. **Ne la suppose jamais : lis-la.**

```bash
lscpu
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE,MAXMHZ,MINMHZ
lstopo --of console
numactl -H
cat /sys/devices/system/cpu/cpu*/topology/thread_siblings_list
```

```mermaid
flowchart TD
    S0["Socket 0 / nœud NUMA 0"] --> C0["CCD 0 — L3 partagée"]
    S0 --> C1["CCD 1 — L3 partagée"]
    C0 --> K0["Cœur 0"]
    C1 --> K2["Cœur 4"]
    K0 --> T0["Thread 0"]
    K0 --> T8["Thread 8 — frère SMT"]
    K2 --> T4["Thread 4"]
    K2 --> T12["Thread 12 — frère SMT"]
    S0 --> M0["DRAM locale 80-120 ns"]
    S1["Socket 1 / nœud NUMA 1"] --> M1["DRAM locale 80-120 ns"]
    M0 -->|"accès distant 130-220 ns"| M1
    style S0 fill:#e8f1fb,stroke:#1d4ed8
    style S1 fill:#e8f1fb,stroke:#1d4ed8
    style C0 fill:#e8f7f1,stroke:#047857
    style C1 fill:#e8f7f1,stroke:#047857
    style K0 fill:#fff7e8,stroke:#9a5b06
    style K2 fill:#fff7e8,stroke:#9a5b06
    style T0 fill:#f3e8ff,stroke:#6b21a8
    style T8 fill:#f3e8ff,stroke:#6b21a8
    style T4 fill:#f3e8ff,stroke:#6b21a8
    style T12 fill:#f3e8ff,stroke:#6b21a8
    style M0 fill:#fdecec,stroke:#b91c1c
    style M1 fill:#fdecec,stroke:#b91c1c
```

**SMT.** Deux threads logiques partagent le cœur physique et ses ressources (L1/L2, ports d'exécution, BTB, buffers). Un thread seul peut utiliser tout le cœur ; deux threads qui travaillent en même temps se disputent les ressources et créent de la variabilité. Pour un chemin critique : (a) désactiver SMT (`nosmt` ou BIOS) pour maximiser la prévisibilité ; (b) laisser SMT actif mais placer les threads critiques sur des cœurs physiques distincts, **jamais** sur les deux frères SMT du même cœur ; (c) réserver les frères SMT à des tâches non critiques. Vérifie toujours `thread_siblings_list` : le numéro logique ne suffit pas.

**LLC, CCD/CCX.** La LLC (généralement L3) est partagée entre les cœurs d'un socket, parfois en tranches (anneaux Intel, CCD/CCX AMD). Deux cœurs qui partagent la même LLC communiquent plus vite et se disputent le même cache ; deux cœurs sur des CCD différents ont une latence de cohérence plus élevée et un cache séparé. Sur AMD EPYC, chaque CCD regroupe plusieurs cœurs et sa propre L3 ; sur Intel, la LLC est souvent partagée à l'échelle du socket en tranches. `lstopo` et `lscpu -e` montrent les nœuds ; les compteurs `perf` et des benchmarks de latence confirment le coût réel des traversées.

**NUMA.** Chaque socket (ou groupe de cœurs avec le *sub-NUMA clustering*) a son contrôleur mémoire et ses barrettes. Accéder à la mémoire d'un autre nœud passe par l'interconnexion inter-sockets : latence et bande passante dégradées (local 80-120 ns, distant 130-220 ns ou plus). Un thread doit être placé sur un cœur du nœud où sont ses buffers, ses files NIC et ses interruptions (Module 5).

**Cœurs hybrides P/E.** Certaines générations Intel combinent cœurs performance et efficacité, avec jeux d'instructions et fréquences différents. Pour un chemin critique HFT, on évite les cœurs E (fréquence et latence moindres) et on vérifie que le placement ne migre pas vers eux ; `lscpu -e` expose le type de cœur sur les plates-formes concernées.

### Lecture pas à pas des commandes de topologie

1. **`lscpu`** donne la synthèse : sockets, cœurs par socket, threads par cœur, nœuds NUMA, tailles de caches. Vérifie la cohérence `Socket(s) × Core(s) per socket × Thread(s) per core = CPU(s)`. Lis les caches avec leur nombre d'instances (`32 MiB (2 instances)` = 16 Mio par instance, pas 32 Mio par cœur). Les `Flags` indiquent `la57`, `pcid`, `pdpe1gb` et, si tu vois `hypervisor`, tu es dans une VM.
2. **`lscpu -e`** donne une ligne par CPU logique. `CORE` identifie le cœur physique, `SOCKET` la puce, `NODE` le nœud NUMA. Deux lignes avec le même `CORE` et le même `SOCKET` sont des frères SMT ; deux lignes avec le même `NODE` mais des `CORE` différents sont deux cœurs physiques du même nœud. `ONLINE=no` signale un CPU désactivé (par exemple SMT coupé au boot) : ne l'utilise pas dans une affinité.
3. **`lstopo --of console`** affiche l'arbre : paquets, cœurs, threads, caches L1/L2/L3, nœuds NUMA et parfois périphériques. Sers-t'en pour vérifier quels CPU partagent une LLC et un nœud (sans option, `lstopo` ouvre une fenêtre graphique).
4. **`numactl -H`** donne les CPU par nœud, la mémoire totale/libre par nœud et la matrice des distances : une diagonale à 10 et un hors-diagonale à 21 signifient un accès distant environ deux fois plus coûteux en latence relative. Lis aussi `node X free` pour repérer un nœud saturé.
5. **`thread_siblings_list`** liste, pour chaque CPU logique, les CPU logiques qui partagent son cœur physique : `cpu4/thread_siblings_list` peut contenir `4,5` ou `4,20` selon la numérotation. `cat /sys/devices/system/cpu/cpu4/topology/core_id` et `physical_package_id` donnent le numéro de cœur et de package.

**Pièges de lecture** : `lscpu` peut afficher une fréquence courante (`CPU MHz`) qui varie à chaque lecture (turbo, C-states) — utilise `turbostat` ou `cpupower` pour une observation dans le temps. Le nombre de lignes de `lscpu -e` est le nombre de CPU logiques, pas de cœurs (un serveur 2 sockets × 32 cœurs × 2 threads affiche 128 lignes). Sur un serveur NPS4 ou SNC, un socket est découpé en plusieurs nœuds : ne suppose pas « 1 socket = 1 nœud ». Et `lstopo` peut montrer une LLC agrégée en plusieurs tranches (par exemple 8 × 4 Mio) : deux cœurs peuvent partager la LLC du socket sans partager exactement la même tranche physique.

**Pour le placement** : choisis d'abord le **nœud NUMA** des buffers et des IRQ, puis un **cœur physique** libre (pas un frère SMT), idéalement dans le même **CCD/domaine de LLC** pour les échanges fréquents, et vérifie avec `taskset`/`lstopo` que le thread ne migre pas. Exemple : si `lscpu -e` affiche `CPU=4 CORE=2` et `CPU=5 CORE=2`, placer producteur et consommateur sur 4 et 5 ne donne pas deux cœurs ; choisis plutôt 4 et 6 si `CORE` diffère, ou désactive SMT.

> ⚠️ **Piège** : supposer que `taskset -c 4,5` occupe deux cœurs alors que 4 et 5 sont frères SMT. Un mauvais placement produit de la latence variable que le code ne peut pas corriger.

---

## 2.5 Mitigations matérielles et sécurité

Depuis 2018, les CPU ont reçu des mécanismes pour limiter les attaques par exécution spéculative et canaux auxiliaires : **Meltdown** (KPTI/PTI, PCID), **Spectre v1/v2** (retpoline, IBRS/eIBRS, STIBP, IBPB), **MDS/TAA** (VERW, vidage L1D à la commutation de contexte), **Retbleed**, **BHI**, **GDS/RFDS**, entre autres. Chaque mitigation a un coût qui dépend du **profil d'utilisation** :

- **KPTI** isole les tables de pages noyau et utilisateur ; il coûte surtout sur les **appels système et les fautes de page**, moins sur du calcul pur. PCID réduit le coût des basculements.
- **Spectre v2** : retpoline (thunks), IBRS/eIBRS, STIBP pour SMT ; le coût dépend du nombre de transitions noyau/utilisateur et des **branchements indirects**.
- **MDS/TAA** : vidage des buffers lors des changements de contexte ; coût visible sur les E/S et les *context switches* élevés.
- **GDS/RFDS** : mitigations liées aux registres vectoriels et aux fautes, coût sur certaines charges.

**KPTI pas à pas.** Sans KPTI, la table de pages du processus contient à la fois les mappings utilisateur et le noyau (protégés par des droits). Depuis Meltdown, le mode par défaut isole les deux : (1) en mode utilisateur, `CR3` pointe vers une table qui ne contient que les mappings utilisateur et un trampoline minimal ; (2) un appel système, une IRQ ou un défaut de page déclenche la transition vers le noyau : le CPU bascule sur la table complète, donc écrit `CR3` ; (3) le service noyau s'exécute ; (4) au retour en mode utilisateur, le CPU rebascule sur la table utilisateur, encore un changement de `CR3` ; (5) avec **PCID**, les entrées de TLB sont étiquetées par contexte : le noyau n'a pas besoin de vider tout le TLB à chaque bascule, mais la bascule reste un point de sérialisation et un accès aux tables de pages.

**Calcul chiffré.** Un serveur qui fait **50 000 appels système par seconde** paie 50 000 entrées/sorties de KPTI par seconde. Si chaque transition coûte **200 ns** de plus (ordre de grandeur dépendant du CPU et du microcode), cela fait 50 000 × 200 ns = **10 ms/s**, soit **1 % d'un cœur** en temps brut, **plus** la perte de cache et de prédiction. Pour un événement HFT qui déclenche un appel système dans un budget de **1 µs**, 200 ns représentent **20 % du budget** : d'où l'intérêt de les supprimer ou de les regrouper. À l'inverse, un code de calcul pur qui ne fait aucun appel système ne paie presque rien.

**Spectre v2 / retpoline.** Un saut indirect (`call *%rax`, table de fonctions virtuelles) peut être détourné par spéculation. La **retpoline** remplace le saut indirect par une boucle de retour prédite qui empêche le CPU de spéculer vers une cible non vérifiée ; le coût apparaît sur chaque branchement indirect. Un parseur qui appelle une fonction par type de message via un pointeur de fonction paie ce coût à chaque message ; un code qui utilise un `switch` compilé en saut direct ou une table de données le paie moins. **IBRS/eIBRS** déplace le coût vers le matériel ou les transitions ; **STIBP** protège contre les fuites entre threads SMT sur les branches.

**MDS/TAA.** Ces vulnérabilités imposent de vider certains buffers internes (et parfois les caches) lors des changements de contexte ou de certaines transitions. Le coût est proportionnel au nombre de *context switches* et d'IRQ, pas au calcul pur : un thread épinglé en polling qui ne change presque jamais de contexte est peu affecté.

**Protocole d'évaluation.** Pour chaque mitigation que tu envisages de désactiver, mesure quatre charges : (a) calcul pur sans appel système (témoin) ; (b) boucle d'appels système (`getpid`, `read` sur un tube) ; (c) ping-pong de contexte entre deux threads épinglés ; (d) chemin applicatif complet avec IRQ et accès mémoire. Compare avec la politique par défaut puis la variante testée, sur la même machine, même microcode et même fréquence. Un écart de **2 à 5 % sur (a)** et de **20 à 50 % sur (b)** est fréquent. Si le gain sur (d) est inférieur à la variabilité de la mesure, la désactivation n'est pas démontrée.

**Décision documentée.** Sur un serveur de trading **dédié**, mono-tenant, sans exécution de code non fiable d'un autre locataire, certaines mitigations peuvent avoir un coût disproportionné par rapport au risque. Mais les désactiver n'est jamais neutre : (1) le serveur exécute du code tiers (bibliothèques, connecteurs, agents de monitoring, conteneurs) et reçoit des données externes ; (2) le BIOS/microcode et les engagements clients ou réglementaires peuvent exiger des mitigations actives ; (3) une faille future peut toucher une mitigation désactivée ; (4) en colocation, le risque de canal auxiliaire entre locataires est matériel. Identifie la politique (exigence client, référence CIS, politique interne), évalue le coût mesuré sur ta charge, décide par machine/profil, et compense (isolation physique, accès restreint, pas de code non fiable, surveillance).

Vérifie l'état réel :

```bash
lscpu | grep -i -E 'vulnerab|mitig'
for f in /sys/devices/system/cpu/vulnerabilities/*; do echo "$f: $(cat "$f")"; done
cat /proc/cmdline
```

Les paramètres noyau (`mitigations=auto`, `nosmt`, `pti=on/off`, etc.) et les réglages microcode/BIOS interagissent : ne te fie pas à un seul fichier.

> ⚠️ **Commande système sensible — paramètres de boot** : `mitigations=off`, `pti=off` ou `nosmt` se configurent dans le chargeur d'amorçage (`/etc/default/grub`, `grubby`, systemd-boot…) et **exigent un redémarrage**. Relève d'abord la ligne de commande exacte (`cat /proc/cmdline`), sauvegarde le fichier de configuration, applique un seul changement et vérifie après reboot avec `cat /proc/cmdline`. **Rollback** : retire le paramètre ajouté, régénère la configuration (`sudo update-grub` sur Debian/Ubuntu, ou l'équivalent de ta distribution), redémarre ; la valeur par défaut est `mitigations=auto` (aucun paramètre explicite). Une désactivation de mitigation est une **décision de sécurité**, pas un réglage de performance anodin : documente-la, avec l'accord de tes responsables sécurité/conformité.

> 💡 **Idée clé** : Réduis d'abord le **nombre de transitions** (syscalls, IRQ, context switches) ; ensuite seulement, avec une décision de sécurité documentée et des mesures par charge, évalue si une désactivation ciblée apporte un gain réel sur le chemin critique. Un article qui annonce « KPTI coûte 30 % » ne décrit pas ton serveur.

---

## 2.6 BIOS, firmware et virtualisation

Le BIOS/UEFI et le firmware déterminent une partie du comportement que le noyau ne peut pas corriger. Le tableau ci-dessous relie chaque réglage à son mécanisme et à une observation :

| Réglage | Effet typique | Observation / test |
|---|---|---|
| Turbo / Boost | fréquence maximale variable avec le nombre de cœurs actifs, la puissance et la température | `turbostat --show Bzy_MHz,PkgWatt,Temp` sous charge soutenue ; comparer début et fin |
| C-states profonds | un cœur réveillé depuis C6 paie une latence de sortie (centaines de cycles à µs) | `cpupower idle-info`, compteurs de résidence C-state, latence d'une IRQ de test |
| SMT / Hyper-Threading | débit contre prévisibilité et sécurité ; deux threads se disputent L1/L2, ports et prédicteur | `lscpu -e=CPU,CORE` et `thread_siblings_list` ; benchmark avec/sans charge sur le frère |
| Power profile | limites de puissance plus strictes, fréquence plus basse sous charge | `turbostat` (PkgWatt/PPT) et `thermal_throttle` ; ne pas conclure sur un run court |
| IOMMU / VT-d | isolation DMA, latence et compatibilité ; nécessaire pour VFIO/DPDK | `dmesg` filtré sur iommu, mesurer débit et latence DMA |
| ASPM (PCIe) | économie d'énergie, latence des liens ; le lien PCIe entre en veille entre deux rafales | `lspci -vv` (ASPM L0s/L1), test de rafales espacées vers la NIC |
| NMI watchdog | NMI périodiques pour détecter un blocage noyau | comprendre le coût, le désactiver seulement si nécessaire ; vérifier `/proc/sys/kernel/nmi_watchdog` |
| SMM / IPMI / gestion | le firmware peut prendre la main (SMI) de façon invisible pour l'OS | logs BMC/IPMI, surveillance des événements SMI si exposés, firmware à jour |
| Débit mémoire, canaux, ECC | une population partielle réduit la bande passante | `dmidecode -t memory`, `lscpu`, benchmarks mémoire stream ; vérifier tous les canaux |
| Above 4G / SR-IOV | accès aux BAR 64 bits, files NIC avancées | `lspci`, `dmesg`, pilote et firmware |
| Virtualisation / VBS | isolation, coût mémoire/IO, microcode sur l'hôte ou l'invité | mesurer avec/sans, ou documenter l'exigence de sécurité |

**Microcode.** Mets à jour BIOS et microcode (paquet `microcode` de la distribution ou firmware fournisseur). Les correctifs de sécurité et de stabilité microarchitecturale peuvent modifier la performance ; teste après mise à jour (`dmesg | grep -i microcode`).

**Machines virtuelles.** En VM, le vCPU peut être préempté par l'hyperviseur, les caches et TLB sont virtualisés (souvent avec des coûts), les compteurs PMU sont limités et les politiques fréquence/C-state/IRQ ne sont pas sous ton contrôle. Le mécanisme explique pourquoi le déterminisme se dégrade avant même que la moyenne ne change : le vCPU est un thread de l'hyperviseur ; quand l'hôte le désordonne, ton thread n'exécute pas et le temps d'attente apparaît comme du **steal time** pour l'invité. Les caches et TLB physiques sont réels, mais leurs entrées peuvent être invalidées par les bascules de l'hyperviseur ou les commutations entre invités ; un accès qui semblait local peut payer un défaut de traduction ou une éviction inattendue. Les interruptions matérielles arrivent au niveau de l'hôte puis sont injectées dans l'invité, ce qui ajoute une couche de latence difficile à borner. Même avec une machine dédiée et du passthrough, l'injection d'interruptions et les transitions VM-exit/VM-entry ont un coût mesurable. Un HFT sérieux utilise du **bare metal**, ou à défaut un hôte dédié avec CPU pinning, huge pages et passthrough NIC (VFIO/SR-IOV), et mesure l'impact de l'hyperviseur. Un résultat sur un hôte partagé n'est pas une baseline de production, même s'il est reproductible à un instant donné.

**Marche à suivre pour un réglage BIOS/firmware** : (1) note la version du BIOS, du microcode et le noyau ; (2) modifie **un seul réglage** à la fois ; (3) mesure une charge représentative avec au moins **30 minutes de stabilisation thermique** ; (4) compare la **distribution** de latence et pas seulement le débit ; (5) note le résultat dans un runbook versionné. Un réglage qui améliore un benchmark court en supprimant un C-state peut augmenter la consommation et la chaleur, puis dégrader la fréquence après vingt minutes : c'est le piège classique du « turbo qui throttle ».

> ⚠️ **Commande système sensible** : les réglages BIOS/UEFI se font au reboot (console ou BMC) et un mauvais réglage peut rendre la machine inaccessible ou instable. Sauvegarde le profil BIOS si l'outil le permet, note les valeurs d'origine, et prévois un retour aux valeurs par défaut ou au profil précédent. Évite de désactiver le NMI watchdog, les mitigations ou SMT sur une machine de production sans plan de retour et validation sécurité.

---

## 2.7 Atelier pratique — mesurer IPC et dépendances

**Objectif** : voir l'effet d'une dépendance de données sur l'IPC et apprendre à lire `cycles`, `instructions`, `branch-misses`, `context-switches` et `cpu-migrations` avec un pinning correct. Ce programme exécute une chaîne de calcul dépendante, sans accès mémoire significatif :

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

Compile, épingle sur un cœur et mesure :

```bash
gcc -O2 -Wall -Wextra -o /tmp/ipc /tmp/ipc.c
taskset -c 2 /tmp/ipc
perf stat -e cycles,instructions,branches,branch-misses,context-switches,cpu-migrations \
  -r 5 taskset -c 2 /tmp/ipc
lscpu -C
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
```

### Lecture pas à pas du programme

- `#include <stdint.h>` et `<stdio.h>` : types entiers de largeur fixe (`uint64_t`) et sortie standard.
- `static volatile uint64_t sink;` : variable globale que le compilateur ne peut pas supprimer ; `volatile` force une écriture réelle à la fin, ce qui empêche d'éliminer toute la boucle comme « code mort ». Ce n'est pas une variable partagée entre threads, seulement un témoin de sortie.
- `uint64_t x = 1;` : état de la chaîne de dépendances ; la multiplication et l'addition de chaque itération dépendent du `x` précédent.
- `for (uint64_t i = 0; i < 300000000UL; i++)` : 300 millions d'itérations. La constante `6364136223846793005ULL` est un multiplicateur classique de générateur congruentiel ; le `+ 1` garantit une dépendance supplémentaire.
- `__asm__ volatile("" : "+r"(x));` : barrière vide pour le compilateur qui déclare que `x` est lu et écrit dans un registre. Elle empêche de fusionner ou supprimer les itérations ; elle n'ajoute aucune instruction machine visible dans le chemin critique (à vérifier avec `objdump -d`).
- `printf("checksum=%llu\n", ...)` : imprime le résultat pour prouver que le travail a eu lieu et éviter une optimisation globale.

### Lecture pas à pas des commandes

1. `gcc -O2 -Wall -Wextra -o /tmp/ipc /tmp/ipc.c` : compile avec optimisation raisonnable et avertissements. `-O2` peut déjà dérouler ou vectoriser ; lis l'assembleur si tu veux savoir ce qui a changé. `-march=native` est optionnel ici et modifie les instructions générées.
2. `taskset -c 2 /tmp/ipc` : force le processus à tourner sur le CPU logique 2. Vérifie d'abord dans `lscpu -e` que ce CPU est en ligne et idéalement qu'il n'est pas le frère SMT d'un autre thread critique. Sans `taskset`, le thread peut migrer et la mesure devient bruitée.
3. `perf stat -e cycles,instructions,branches,branch-misses,context-switches,cpu-migrations` : lit les compteurs matériels et logiciels. `cycles` et `instructions` donnent l'IPC ; `branches` et `branch-misses` le taux de mauvaises prédictions ; `context-switches` et `cpu-migrations` détectent une perturbation de l'ordonnanceur. Résultat attendu : un **IPC proche de 1 ou moins** sur une chaîne dépendante (selon microarchitecture), et surtout une **augmentation nette de l'IPC avec quatre chaînes indépendantes**.
4. `-r 5` : répète la mesure cinq fois pour observer la dispersion. Regarde l'écart entre les runs, pas seulement le chiffre moyen.
5. `lscpu -C` : liste les tailles de caches par niveau et par instance. Note L1d et L2 pour interpréter la suite.
6. `lscpu -e=...` : relève la topologie réelle (`CPU`, `CORE`, `SOCKET`, `NODE`, `ONLINE`) pour choisir les CPU des runs suivants.

### Ce qu'il faut mesurer et conclure

Mesure : (a) l'IPC des chaînes dépendantes ; (b) l'IPC des **quatre chaînes indépendantes** ; (c) la dispersion entre les 5 runs ; (d) `context-switches` et `cpu-migrations` (idéalement nuls ou quasi nuls) ; (e) la fréquence relative via `cycles / ref-cycles` si tu ajoutes cet événement. Pour obtenir le pendant **débit**, déroule quatre chaînes indépendantes (`x0`, `x1`, `x2`, `x3`) avant de mesurer à nouveau : l'IPC doit augmenter si le CPU a des unités d'exécution libres.

```c
/* Variante à tester : quatre chaînes indépendantes au lieu d'une */
uint64_t x0 = 1, x1 = 2, x2 = 3, x3 = 4;
for (uint64_t i = 0; i < 75000000UL; i++) {
    x0 = x0 * 6364136223846793005ULL + 1;
    x1 = x1 * 6364136223846793005ULL + 1;
    x2 = x2 * 6364136223846793005ULL + 1;
    x3 = x3 * 6364136223846793005ULL + 1;
    __asm__ volatile("" : "+r"(x0), "+r"(x1), "+r"(x2), "+r"(x3));
}
sink = x0 ^ x1 ^ x2 ^ x3;
```

Si l'IPC des quatre chaînes n'augmente pas, vérifie l'assembleur : le compilateur a peut-être refusionné les accumulateurs, ou un port est saturé. Compare aussi `cycles` et `ref-cycles` : leur rapport indique la fréquence relative par rapport à la fréquence de référence, sans donner une fréquence absolue fiable en VM.

**Pièges spécifiques** : `perf stat` peut échouer avec `No permission` si `perf_event_paranoid` est trop strict ; sur machine de test, utilise une capability ou `sudo` ponctuel plutôt que de baisser globalement le niveau de sécurité. En VM, certains compteurs sont absents (`<not supported>`) et la fréquence est contrôlée par l'hôte. Un run trop court peut être dominé par le démarrage ; un run trop long chauffe et fait baisser le turbo. Vérifie que le binaire n'a pas été optimisé en boucle vide en comparant le temps d'un run avec et sans le `asm volatile`.

**But de l'atelier** : il ne cherche pas à « battre un record » mais à **voir** l'effet d'une dépendance et à apprendre à lire trois compteurs (`cycles`, `instructions`, `branch-misses`) avec un pinning correct. Tu dois pouvoir répondre : pourquoi l'IPC est bas sur une chaîne, pourquoi il monte avec quatre chaînes, et comment distinguer un blocage par dépendance d'un blocage par cache ou par migration.

---

## 2.8 Les pièges du module 2

| Piège | Réalité |
|---|---|
| « IPC élevé = code rapide » | un code long à fort IPC peut être bien plus lent qu'un code court à IPC moyen ; mesure le temps par événement |
| « Un `if` logique est gratuit » | une branche imprévisible coûte 15 à 25 cycles de vidage de pipeline ; `cmov` peut gagner |
| « Le CPU suit l'ordre du programme » | il exécute hors ordre et retire dans l'ordre ; les dépendances, ports, MSHR et ROB limitent le parallélisme |
| « Numéro de CPU = cœur physique » | SMT expose deux threads logiques par cœur ; lis `lscpu -e` et `thread_siblings_list` |
| « 1 socket = 1 nœud NUMA » | faux avec le sub-NUMA clustering, NPS4/SNC ou les topologies multi-tuiles |
| « Désactiver une mitigation est gratuit » | coût variable selon les transitions ; le serveur reste exposé au code tiers et aux failles futures |
| « Le BIOS est figé / le noyau contrôle tout » | un changement de microcode ou de firmware peut modifier le coût des mitigations et le turbo |
| « Une VM est représentative » | steal time, PMU masqués, TLB/caches virtualisés, interruptions injectées : mesure le bare metal |
| « L'IPC de `perf stat` est comparable entre machines » | vérifie les définitions d'événements, la fréquence, les runs et les compteurs `<not supported>` |

---

## 🧠 Vérifie ta compréhension

1. Pourquoi une branche imprévisible peut-elle coûter plus cher que le calcul qu'elle évite ?

<details><summary>Voir la réponse</summary>

Une mauvaise prédiction vide le pipeline et coûte de l'ordre de 15 à 25 cycles. Si la branche est aléatoire et que le calcul évité est court, le misprediction coûte plus que le calcul ; pour une condition rare et bien prédite, la branche reste rentable.

</details>

2. Que signifie *backend bound* en analyse top-down, et quel type de code HFT est souvent concerné ?

<details><summary>Voir la réponse</summary>

Le CPU attend des données ou des ports d'exécution sont saturés : c'est fréquent dans les parseurs, carnets d'ordres et accès aux grosses structures, où les cache/TLB misses, la bande passante mémoire et les ports dominent.

</details>

3. Pourquoi faut-il lire `thread_siblings_list` plutôt que supposer que le CPU 8 et le CPU 9 sont des cœurs physiques différents ?

<details><summary>Voir la réponse</summary>

Parce que la numérotation logique est arbitraire et que SMT expose deux threads logiques par cœur physique. Deux threads frères se disputent L1/L2, le TLB et les ports d'exécution ; il faut vérifier `thread_siblings_list` ou `lscpu -e` (même `CORE`) avant de placer deux threads.

</details>

4. Comment expliquer qu'un code plus économe en instructions puisse être plus lent qu'un code plus long ?

<details><summary>Voir la réponse</summary>

Si le code plus long a moins de dépendances, moins de branches mal prédites, moins de cache misses ou un meilleur parallélisme, il consomme moins de cycles réels que le code court bloqué sur une chaîne de dépendances ou un accès mémoire. Le nombre d'instructions seul ne détermine pas le temps.

</details>

5. Pourquoi la désactivation des mitigations Spectre/Meltdown n'est-elle jamais une décision purement technique ?

<details><summary>Voir la réponse</summary>

Parce que le serveur reste exposé à du code tiers, aux données externes et aux futures failles, et que des exigences de sécurité, de conformité ou de colocation peuvent s'appliquer. Il faut une décision de risque documentée, des compensations (isolation physique, accès restreint, surveillance) et une validation par mesure.

</details>

6. Cite deux réglages BIOS qui peuvent créer du jitter et un moyen de les vérifier.

<details><summary>Voir la réponse</summary>

Par exemple les C-states profonds et le turbo/power caps, mais aussi SMT, ASPM ou SMI/IPMI : un cœur réveillé depuis C6 paie une latence de sortie, et un turbo agressif varie avec la charge et la température. Vérifie avec `turbostat --show Bzy_MHz,PkgWatt,Temp`, `cpupower idle-info`, les logs de fréquence et des benchmarks de réveil/jitter.

</details>

---

## ✅ Synthèse

- **Où passent les cycles** : le CPU décompose x86 en µops ; front-end (fetch, prédiction, décodage), renommage/ROB, ports d'exécution, mémoire, retrait dans l'ordre. Une µop prête part sur un port libre ; un chargement DRAM peut bloquer le retrait même si les ALU sont libres.
- **Dépendances et branches** : la latence dépend de la chaîne de dépendances (1 000 itérations × 3 cycles = 3 000 cycles ; quatre accumulateurs ≈ 750 cycles) et des branches imprévisibles (15 à 25 cycles de vidage). `cmov`/code sans branche gagne sur les décisions aléatoires courtes.
- **Top-down** : Retiring, Bad speculation, Frontend bound, Backend bound ; un code HFT est souvent backend/mémoire. L'IPC est un symptôme : 500 instructions à IPC 1,5 (333 cycles, 111 ns à 3 GHz) battent 10 000 instructions à IPC 4 (2 500 cycles, 833 ns).
- **Diagnostic IPC bas** : vérifie fréquence et charge, pinning/migrations, mauvaises spéculations, mémoire (`stalled-cycles-backend`, misses L1/LLC/dTLB), front-end, ports et dépendances — dans cet ordre.
- **Topologie** : lis `lscpu`, `lscpu -e`, `lstopo --of console`, `numactl -H`, `thread_siblings_list`. SMT partage L1/L2/TLB/ports ; CCD/CCX et LLC déterminent le partage de L3 ; chaque socket ou groupe de cœurs a sa DRAM locale (NUMA). Place d'abord sur le bon nœud, puis sur un cœur physique distinct, puis dans le même domaine de LLC si nécessaire.
- **Mitigations** : KPTI (bascules de `CR3`, aidé par PCID), Spectre v2 (retpoline, IBRS/eIBRS, STIBP), MDS/TAA (vidages aux context switches), GDS/RFDS. Le coût dépend du profil de transitions : 50 000 syscalls/s × 200 ns = 10 ms/s (1 % d'un cœur) et 20 % d'un budget de 1 µs pour un seul appel. Décision documentée, mesures (a)-(d), sécurité et conformité.
- **BIOS, firmware, VM** : turbo, C-states, SMT, power profile, IOMMU/VT-d, ASPM, NMI watchdog, SMI/IPMI, canaux mémoire, SR-IOV ; mets à jour microcode et BIOS, change un réglage à la fois, mesure 30 min minimum. En VM, steal time, PMU limités, TLB/caches virtualisés et interruptions injectées : le bare metal reste la référence.
- **Atelier** : chaîne `x = x * 6364136223846793005ULL + 1` sur 300 millions d'itérations avec barrière `asm volatile` ; IPC ≤ 1 attendu, augmentation nette avec quatre chaînes indépendantes ; vérifie `context-switches`, `cpu-migrations`, la dispersion sur 5 runs et l'assembleur.

> ✅ **À retenir** : la latence se joue sur les **dépendances, branches, accès mémoire et topologie**. Lis la carte réelle de ta machine, mesure avec `perf stat` et `turbostat`, et traite les mitigations et le BIOS comme des décisions documentées, pas comme des cases à cocher.

---

> [← Module 1](02-module-1-latence.md) · [Index](README.md) · [Module 3 →](04-module-3-caches.md)
