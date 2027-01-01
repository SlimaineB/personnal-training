# Module 2 : Microarchitecture et topologie

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un cœur moderne ne ressemble pas à un automate qui exécute une instruction à la fois : c'est un pipeline profond, superscalaire et hors ordre, qui décompose le code en opérations internes, les renomme, les ordonne et les exécute sur des ports spécialisés. Comprendre cette chaîne est indispensable en HFT, car deux fonctions qui font « le même travail » en nombre d'instructions peuvent différer d'un facteur dix à cause d'une chaîne de dépendances, d'une branche imprévisible ou d'un port saturé. Ce chapitre relie le code source, les micro-opérations, l'IPC, la topologie et les mitigations de sécurité, puis donne une méthode de diagnostic. Les chiffres varient d'une génération à l'autre : ils fixent des ordres de grandeur, pas des vérités universelles.

## 2. L'intuition

> **À retenir** : le chemin critique se pense en chaîne de dépendances et en ports, pas en nombre d'instructions ; l'IPC est un symptôme à expliquer par le top-down ; la fréquence réelle et la topologie se mesurent ; les mitigations et la virtualisation font partie du modèle de coût ; et tout placement se vérifie dans `lscpu -e`, `lstopo` et `numactl`.

## 3. La construction mentale

![Pipeline, exécution dans le désordre, ports et prédiction](assets/diagrams/microarchitecture.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **3.1 Du C aux micro-opérations**
- **3.2 IPC, fréquence et latence : lire sans se tromper**
- **3.3 Lire la topologie et placer les threads**
- **3.4 Mitigations, microcode et virtualisation**
- **3.5 Pièges, atelier et synthèse**

## 4. Le mécanisme réel

### 3.1 Du C aux micro-opérations

Le **jeu d'instructions** (*ISA*) est le contrat entre le compilateur et le processeur. Sur x86-64, une instruction comme `mov rax, [rbx]` est décodée en une ou plusieurs **micro-opérations** (µops) : une µop de calcul d'adresse et une µop de chargement. Le **front-end** cherche les instructions, prédit le flux, les décode et alimente un cache de µops. Le **renommage** remplace les registres architecturaux par des registres physiques, ce qui élimine les fausses dépendances d'écriture (WAW, WAR) et permet d'exécuter en parallèle des instructions qui réécrivent le même registre. Le **ROB** (*Reorder Buffer*) suit les µops en vol et impose un retrait (*retire*) dans l'ordre du programme ; sa taille borne la fenêtre de parallélisme visible. Les µops prêtes partent sur des **ports d'exécution** : unités arithmétiques, multiplicateurs, divisions, chargements, stockages, unités vectorielles.

Le mécanisme explique pourquoi le **débit** et la **latence** sont deux notions distinctes. Une addition entière a une latence d'un cycle et peut être émise sur plusieurs ports ; une division entière a une latence de plusieurs dizaines de cycles et un débit faible. Une chaîne de 1 000 additions dépendantes prend environ 1 000 cycles, alors que 1 000 additions indépendantes réparties sur quatre accumulateurs peuvent descendre vers 250 cycles. Le nombre d'opérations n'a pas changé : seule la **chaîne de dépendances** a été cassée. C'est le principe du déroulage de boucles (*unrolling*) et des accumulateurs multiples. À l'inverse, ajouter du travail indépendant ne coûte presque rien tant que les ports ne sont pas saturés ; ajouter une opération dans la chaîne critique allonge directement le chemin.

Les **aléas** se classent en trois familles : aléas de données (attendre un résultat), aléas structurels (deux µops veulent le même port) et aléas de contrôle (branche mal prédite). La **prédiction de branches** utilise un prédicteur directionnel, un **BTB** (*Branch Target Buffer*) pour la cible et une pile de retour matérielle. Une **misprediction** vide le pipeline et coûte couramment 15 à 25 cycles. Un `if` dont la condition dépend d'un prix ou d'un flux d'événements quasi aléatoire peut donc coûter plus cher que le calcul qu'il protège. Les transformations sans branche (`cmov`, sélection des deux résultats) exécutent parfois plus de travail à chaque événement mais suppriment les pics ; le compilateur les choisit parfois seul, l'inspection de l'assembleur (`objdump -d`, `perf annotate`) tranche.

Les **MSHR** (*Miss Status Holding Registers*) suivent plusieurs défauts de cache simultanés. Un chargement qui rate L1 n'immobilise pas tout le cœur : d'autres µops indépendantes peuvent progresser, et plusieurs misses peuvent se recouvrir. En revanche, une chaîne de pointeurs dépendants (`node = node->next`) interdit ce recouvrement : chaque adresse ne devient connue qu'après le retour de la précédente, et les latences s'additionnent. Sur le chemin critique d'un carnet ou d'un parseur, la question n'est donc pas seulement « combien d'accès mémoire ? », mais « combien d'accès dépendants et combien de lignes distinctes ? ».

### 3.2 IPC, fréquence et latence : lire sans se tromper

La latence en secondes s'écrit $T = N_{\text{cycles}} / f$. Optimiser revient soit à réduire $N_{\text{cycles}}$ (code, cache, TLB, prédiction), soit à augmenter la fréquence (turbo, refroidissement, governor). Les deux sont couplés : une charge vectorielle intense ou un grand nombre de cœurs actifs peut faire baisser le turbo, et un code qui consomme moins de cycles peut permettre une fréquence plus élevée. L'**IPC** (*instructions per cycle*) vaut instructions retirées divisées par cycles. Un IPC élevé n'est pas une fin en soi : un étage A de 500 instructions à IPC 1,5 prend 333 cycles, soit 111 ns à 3 GHz ; un étage B de 10 000 instructions à IPC 4 prend 2 500 cycles, soit 833 ns. B a un meilleur IPC et reste sept fois plus lent.

Un IPC bas doit se diagnostiquer, pas se deviner. Vérifiez d'abord la **fréquence réelle** : `cycles / ref-cycles` dans `perf stat` ou `Bzy_MHz` dans `turbostat`, car une mesure pendant une baisse de fréquence n'est pas comparable. Vérifiez ensuite l'**affinité** et les migrations (`cpu-migrations`, `context-switches`) : un thread qui migre entre cœurs de fréquences ou de localités différentes fausse la moyenne. Regardez les **mauvaises spéculations** (`branch-misses / branches`), puis la **mémoire** (`stalled-cycles-backend`, `L1-dcache-load-misses`, `LLC-load-misses`, `dTLB-load-misses`), puis le **front-end** (code trop gros, sauts fréquents, µop cache) et enfin les **ports** (division, multiplication vectorielle, port unique saturé).

L'analyse **top-down** range les cycles en quatre catégories : *retiring* (travail utile), *bad speculation* (travail jeté), *front-end bound* (le décodeur ne fournit pas assez de µops) et *backend bound* (ports saturés ou attente mémoire). Elle est disponible via `perf stat --topdown` ou des événements `topdown.*` selon le processeur. Pour un parseur ou un carnet de trading, le diagnostic aboutit souvent à *backend/mémoire* : le cœur attend des données qui ne sont pas dans le cache. Avant de vectoriser des calculs, vérifiez donc que vous n'êtes pas simplement en attente de DRAM ou d'un accès distant.

Exemple chiffré de port saturé : un calcul de prix fait 20 multiplications indépendantes et 20 additions en chaîne. Les multiplications, sur deux ports à une par cycle, prennent environ 10 cycles de débit et la dernière finit vers le cycle 12 (latence de 3 cycles). Les additions dépendantes, à un cycle chacune, imposent 20 cycles. Le chemin critique est la chaîne d'additions ; ajouter des multiplications indépendantes ne coûte presque rien, ajouter une multiplication dans la chaîne rallonge le chemin. La bonne question est toujours : quel est le chemin de dépendances le plus long et quelles ressources sont saturées ?

```bash
perf stat -e cycles,ref-cycles,instructions,branches,branch-misses,\
L1-dcache-load-misses,LLC-load-misses,dTLB-load-misses,\
stalled-cycles-backend,cpu-migrations,context-switches \
taskset -c 4 ./bench
```

### 3.3 Lire la topologie et placer les threads

La topologie n'est pas un détail administratif : elle détermine quels threads partagent un cœur physique, une L3, un contrôleur mémoire et une interconnexion. Un **socket** est la puce physique ; un **cœur** physique contient un ou deux threads matériels **SMT** (*Simultaneous Multithreading*, Hyper-Threading chez Intel) qui partagent L1, L2, TLB, prédicteur et ports d'exécution mais ont des registres distincts. Un **CCD** (*Core Complex Die*) AMD regroupe des cœurs et une tranche de L3 ; chez Intel, la **LLC** (*Last Level Cache*) est souvent partagée à l'échelle du socket, en tranches sur un anneau ou un maillage. Ne déduisez jamais cela du numéro de CPU.

Les commandes de lecture sont courtes et doivent devenir des réflexes :

```bash
lscpu
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
lstopo --of console
numactl -H
cat /sys/devices/system/cpu/cpu4/topology/thread_siblings_list
```

Dans `lscpu -e`, deux lignes avec le même `CORE` et le même `SOCKET` sont deux frères SMT. Placer un producteur et un consommateur sur ces deux CPU logiques crée de la contention sur L1, L2, TLB et ports, pas du parallélisme ; choisissez des cœurs physiques distincts ou désactivez SMT (`nosmt`, BIOS). Vérifiez que `Socket(s) × Core(s) per socket × Thread(s) per core = CPU(s)` et lisez les caches avec leur nombre d'instances : `32 MiB (2 instances)` signifie 16 Mio par instance. Un `lscpu` dans une VM affiche le drapeau `hypervisor` : la topologie vue peut être virtuelle et les compteurs PMU partiels. Sur les CPU hybrides, évitez les **E-cores** (efficacité) pour le chemin critique et vérifiez que l'affinité empêche la migration vers eux. N'oubliez pas la fréquence **uncore** (anneau, LLC, contrôleur mémoire) : une valeur basse augmente la latence LLC et DRAM sans que la fréquence des cœurs le montre.

Pour le placement, procédez dans l'ordre : choisir le **nœud NUMA** des buffers et des IRQ, prendre un **cœur physique** libre (pas un frère SMT), rester dans le même **CCD/domaine de LLC** pour les échanges fréquents, puis vérifier avec `taskset` et `lstopo` que le thread ne migre pas. Les pièges classiques sont de croire que `taskset -c 4,5` occupe deux cœurs, de lire la fréquence instantanée de `lscpu` comme une fréquence garantie, ou de supposer « un socket = un nœud » alors qu'un mode NPS4 ou SNC découpe un socket en plusieurs nœuds.

### 3.4 Mitigations, microcode et virtualisation

Depuis 2018, les processeurs embarquent des **mitigations** contre les attaques par exécution spéculative et canaux auxiliaires : **KPTI** (*Kernel Page Table Isolation*) contre Meltdown, **retpoline** puis **IBRS/eIBRS** et **STIBP** contre Spectre, vidages de buffers contre MDS/TAA, **VERW**, correctifs Retbleed, BHI, GDS. Leur coût dépend du profil d'activité : KPTI taxe les transitions noyau/utilisateur et les changements de contexte ; les branches indirectes coûtent plus cher avec retpoline ; les vidages L1D pèsent à chaque commutation. Le coût n'est donc pas un pourcentage universel : un programme qui reste en espace utilisateur et fait peu d'appels système paie peu de KPTI, tandis qu'un serveur réseau qui bascule souvent entre noyau et application paie davantage. Le **PCID** (*Process-Context Identifier*) permet de conserver des traductions de plusieurs processus et d'atténuer le vidage TLB lors des changements de contexte.

Mesurez le coût sur **votre** charge : comparez les mêmes scénarios avec mitigations actives et avec `mitigations=off` ou des réglages ciblés, en notant le risque de sécurité accepté. Les états sont lisibles dans `/sys/devices/system/cpu/vulnerabilities/*`. Le **microcode** du CPU, chargé par le BIOS ou par le noyau, influence à la fois la correction des failles et les performances ; une mise à jour de microcode ou de BIOS peut déplacer la baseline. Documentez systématiquement version de BIOS, microcode, noyau et paramètres de mitigation dans vos rapports.

La **virtualisation** ajoute une couche : le thread s'exécute sur un **vCPU**, et l'hyperviseur peut partager un cœur physique avec d'autres invités. Le **steal time** mesure le temps où le vCPU est prêt mais n'obtient pas de CPU physique. Les VM exposent souvent moins de compteurs PMU, ne permettent pas toujours de fixer le turbo ou les C-states, et les latences de sortie d'IRQ y sont moins déterministes. Pour un chemin critique, on préfère le métal nu, un noyau dédié ou au minimum une configuration d'hôte où les vCPU critiques sont épinglés, isolés et sans sursouscription. Sachez aussi distinguer **SMT** au niveau de l'hôte, qui s'y applique aussi, des cœurs virtuels annoncés à l'invité.

### 3.5 Pièges, atelier et synthèse

Un atelier utile consiste à compiler un petit calcul en quatre variantes : une boucle dépendante, une boucle à quatre accumulateurs, une version avec un `if` imprévisible et une version sans branche, puis à comparer le temps, l'IPC et `branch-misses` avec `perf stat`. Vous devez observer que l'IPC ne remplace pas la mesure de latence de bout en bout : la bonne démarche est de mesurer le temps par événement et sa distribution, puis d'utiliser IPC, top-down et ports pour expliquer pourquoi ce temps est long. Un autre atelier compare `taskset -c 4,5` (frères SMT probables) et `taskset -c 4,6` (cœurs distincts) sur un ping-pong entre threads : l'écart de latence et de débit montre directement le coût du partage SMT.

Pièges fréquents du chapitre : croire qu'un IPC élevé signifie un code rapide ; attribuer un IPC bas à la mémoire sans lire le top-down ; oublier que `instructions` compte les instructions retirées, pas les µops ; confondre fréquence demandée par le governor et fréquence effective mesurée par `turbostat` ; placer deux threads critiques sur les frères SMT d'un même cœur ; ignorer la fréquence uncore ; ou appliquer un réglage trouvé en ligne sans mesurer ni documenter le profil de sécurité. Enfin, ne demandez pas à `perf` plus d'événements que les compteurs matériels ne peuvent en mesurer simultanément : le multiplexage produit des estimations et un pourcentage de temps mesuré inférieur à 100 %.

## 5. L'application

**Objectifs du chapitre**

- Comprendre où passent les cycles : front-end, exécution hors ordre, prédiction de branches, accès mémoire et ports d'exécution.
- Lire la topologie réelle d'un serveur (sockets, nœuds NUMA, cœurs, SMT, LLC, CCD/CCX) et en déduire les placements à éviter.
- Expliquer le coût des mitigations matérielles (Spectre, Meltdown, MDS/TAA, etc.) et les arbitrages sécurité/latence.
- Identifier les réglages BIOS/firmware qui changent la latence et le jitter.
- Lire les grands indicateurs PMU (IPC, stalled cycles, top-down) pour orienter une optimisation.

**Mise en pratique guidée**

- **2.6 Atelier pratique : mesurer IPC et dépendances** — Comprendre où passent les cycles : front-end, exécution hors ordre, prédiction de branches, accès mémoire et ports d'exécution.
  - Étapes : But de l'atelier

## 6. La vérification

1. Pourquoi une branche imprévisible peut-elle coûter plus cher que le calcul qu'elle évite ?
2. Que signifie « backend bound » en analyse top-down, et quel type de code HFT est souvent concerné ?
3. Pourquoi faut-il lire `thread_siblings_list` plutôt que supposer que le CPU 8 et le CPU 9 sont des cœurs physiques différents ?
4. Comment expliquer qu'un code plus économe en instructions puisse être plus lent qu'un code plus long ?
5. Pourquoi la désactivation des mitigations Spectre/Meltdown n'est-elle jamais une décision purement technique ?
6. Citez deux réglages BIOS qui peuvent créer du jitter et un moyen de les vérifier.

<details>
<summary>Réponses</summary>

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

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

## 2.6 Atelier pratique : mesurer IPC et dépendances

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
<!-- DETAIL:FIN -->
