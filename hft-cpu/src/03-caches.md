# Module 3 : Caches et localité

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

La mémoire est le goulot dominant de la plupart des chemins critiques HFT : un accès L1 coûte quelques cycles, un accès DRAM locale 250 à 450 cycles à 3 GHz, et un accès distant encore plus. Les caches masquent cet écart grâce à la localité, mais leur efficacité dépend de la disposition des données, du motif d'accès et du comportement des autres cœurs. Ce chapitre explique l'organisation matérielle d'un cache, la cohérence entre cœurs, les techniques de conception et les outils de mesure. La règle directrice : **un cache miss DRAM coûte environ cent fois un accès L1**, donc la localité bat souvent l'optimisation algorithmique.

## 2. L'intuition

> **À retenir** : une ligne de 64 octets est l'unité de coût ; la localité et le motif d'accès pèsent plus que le nombre d'instructions ; le false sharing se corrige par l'alignement et la séparation des données écrites par des cœurs différents ; le préchargement et les stores non temporels sont des outils à mesurer ; et `perf stat`, `perf c2c` et un banc contrôlé sont les juges de paix.

## 3. La construction mentale

![Hiérarchie des caches et ligne de 64 octets](assets/diagrams/hierarchie-caches.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **4.1 Hiérarchie, ligne de 64 octets et adressage**
- **4.2 Cohérence, false sharing et true sharing**
- **4.3 Concevoir pour le cache**
- **4.4 Mesurer les caches avec `perf`**
- **4.5 Pièges et méthode de travail**

## 4. Le mécanisme réel

<!-- CONCEPT:caches-cpu -->

### 4.1 Hiérarchie, ligne de 64 octets et adressage

Un cache est une mémoire SRAM rapide organisée en niveaux : **L1** (32 à 64 Kio par cœur, 4 à 6 cycles), **L2** (0,5 à 2 Mio, 12 à 18 cycles) et **LLC** (*Last Level Cache*, souvent L3, 16 à 128 Mio partagés, 40 à 80 cycles). La DRAM locale se situe autour de 80 à 130 ns, la DRAM distante autour de 130 à 250 ns. Les registres et les buffers de store/load sont les niveaux les plus proches (0 à 1 cycle). Ces valeurs sont des ordres de grandeur à confirmer sur votre machine, mais le rapport de cent entre L1 et DRAM est structurant.

L'unité de transfert est la **ligne de cache** (*cache line*), de 64 octets sur x86 et la plupart des serveurs. Charger un octet charge la ligne entière : lire deux champs voisins coûte presque le même prix que lire un seul, alors que toucher deux lignes distinctes paie deux fois. Le cache est organisé en **ensembles** (*sets*), chacun contenant $N$ **voies** (*ways*) ; une adresse est décomposée en **tag** (bits hauts), indice d'ensemble et **offset** dans la ligne. Un cache de 48 Kio à 12 voies et 64 octets par ligne comporte $48\,\text{Kio}/(12 \times 64) = 64$ ensembles. Une éviction remplace une ligne de l'ensemble selon une politique de type **LRU** ou pseudo-LRU. Conséquence contre-intuitive : deux adresses distantes d'un multiple de la taille du cache (par exemple 48 Kio) peuvent se disputer le même ensemble et s'évincer mutuellement, même si le cache est loin d'être plein : c'est un **conflit d'ensemble** (*cache aliasing*). Les boucles qui parcourent de grands tableaux avec un pas de puissance de deux (64 Kio, 1 Mio) y sont sensibles ; un padding ou un ordre de parcours différent peut aider.

Quand un chargement rate L1, la requête est enregistrée dans un **MSHR** (*Miss Status Holding Register*). D'autres chargements indépendants peuvent alors progresser ; la requête descend vers L2, puis la LLC, puis le contrôleur mémoire. Si la ligne est détenue dans un autre cache, la cohérence la transfère directement sans passer par la DRAM, avec une latence intermédiaire. À chaque niveau, la ligne installée remonte et devient accessible aux niveaux supérieurs ; une ligne sale évincée doit être écrite vers le bas (*write-back*). C'est pourquoi une chaîne de chargements dépendants est si coûteuse : chaque miss s'additionne en série, alors qu'un balayage séquentiel déclenche le **préfetcheur** matériel qui recouvre les latences.

Exemple chiffré : un tableau de 20 `uint64_t` contigus occupe 160 octets, soit 3 lignes ; parcouru séquentiellement, il tient en L1 et le préfetcheur charge la suite à l'avance, pour quelques dizaines de cycles au total. Une liste chaînée de 20 nœuds dispersés en DRAM, chacun contenant l'adresse du suivant, impose 20 chargements dépendants ; si 15 ratent le cache à 100 ns et 5 touchent la LLC à 25 ns, le coût est d'environ $15 \times 100 + 5 \times 25 = 1\,625$ ns, soit près de 4 900 cycles à 3 GHz, pour lire la même quantité de données utiles. La différence ne vient pas de l'algorithme mais de la disposition et des dépendances.

### 4.2 Cohérence, false sharing et true sharing

Les caches de plusieurs cœurs doivent donner l'illusion d'une mémoire unique : c'est la **cohérence**, assurée par un protocole de type **MESI** : *Modified* (modifiée dans ce cache uniquement, DRAM périmée), *Exclusive* (propre, présente uniquement ici), *Shared* (propre, copie possible ailleurs), *Invalid* (non valide). Le protocole **MOESI** ajoute *Owned* : une ligne modifiée mais partagée, dont le propriétaire fournit la donnée aux autres. Pour écrire dans une ligne qu'il ne détient pas seul, un cœur émet une requête **RFO** (*Read For Ownership*) : il obtient la ligne en exclusivité et les autres copies sont invalidées. Si la ligne était modifiée ailleurs, elle est d'abord transférée cache-à-cache.

Le **true sharing** est un partage logique réel : plusieurs cœurs lisent ou écrivent la même variable, un compteur, une file ou un carnet. Le coût est intrinsèque, mais on peut le réduire par découpage (*sharding*), par compteurs par cœur agrégés hors chemin critique, ou par passage de messages. Le **false sharing** est un partage accidentel : deux threads écrivent deux variables **différentes** situées sur la **même ligne de 64 octets**. Le matériel ne distingue pas les octets : chaque écriture invalide la ligne chez l'autre, qui doit la reprendre pour écrire à son tour. Le ping-pong de lignes peut multiplier le coût par 10 ou plus et produire une latence erratique.

Déroulons le coût : le cœur 0 détient la ligne en état M et incrémente son compteur en quelques cycles. Le cœur 1 veut incrémenter le sien, sur la même ligne : il envoie une RFO, attend le transfert (souvent 40 à 100 cycles intra-socket), écrit, puis le cœur 0 doit reprendre la ligne. Si un aller-retour intra-socket coûte 60 cycles et que deux cœurs alternent sur un même compteur, un million d'incréments prend au moins 60 millions de cycles, soit environ 20 ms à 3 GHz. Avec deux compteurs séparés sur des lignes distinctes, chaque incrément reste en L1 autour de 2 cycles : environ 2 millions de cycles, soit 0,67 ms, et l'agrégation se fait hors hot path. Pour des variables chaudes, on aligne et espace : `struct alignas(64) PaddedCounter { std::atomic<uint64_t> value{0}; };` ou `std::hardware_destructive_interference_size` lorsqu'il est défini.

Attention aux nuances : les lectures concurrentes d'une ligne en état S sont gratuites tant que personne n'écrit, donc mettre du padding partout gaspille de la mémoire et dégrade la localité et le TLB. Un `std::atomic` garantit l'atomicité et l'ordonnancement, pas l'absence de partage de ligne. Vérifiez la taille de vos structures : un objet de 72 octets chevauche deux lignes, et une structure alignée suivie d'un autre champ peut recréer un partage inattendu. Enfin, le **4K aliasing** et les échecs de **store-to-load forwarding** (chargement et stockage récents dont les adresses diffèrent de 4 Kio) peuvent ajouter des ralentissements dans les boucles de copie ; les compteurs dédiés et un test contrôlé permettent de les identifier.

### 4.3 Concevoir pour le cache

La conception commence par le motif d'accès réel. Un tableau contigu parcouru séquentiellement est optimal ; une table de hachage ouverte à seaux contigus peut battre un arbre de pointeurs malgré une complexité théorique moins bonne. La comparaison **AoS** (*Array of Structures*) et **SoA** (*Structure of Arrays*) se tranche par la mesure : si vous ne lisez qu'un champ sur tous les éléments (par exemple les prix pour un VWAP ou une statistique), un tableau par champ évite de charger les champs inutiles, sur 100 000 entrées de 32 octets dont 8 utiles, on lit 3,2 Mo en AoS contre 0,8 Mo en SoA. Si vous lisez toujours prix, quantité et côté ensemble pour un niveau de carnet, un AoS compact de 16 à 24 octets, sans pointeur froid ni champ d'audit, est souvent meilleur et tient dans une seule ligne.

Deux principes complémentaires : **séparer chaud et froid** (les champs d'historique, d'identifiant client ou de journal ne doivent pas occuper la ligne du hot path) et **éviter les pointeurs**. Chaque pointeur ajoute un accès dépendant souvent imprévisible ; des indices compacts dans un tableau contigu ou une arène pré-allouée remplacent avantageusement listes chaînées et allocations individuelles. L'**alignement** sur 64 octets des buffers et des indices chauds évite qu'une ligne soit partagée ou qu'un objet traverse deux lignes ; pour les allocations dynamiques, utilisez `posix_memalign` ou `aligned_alloc`. Attention aux anneaux : capacité puissance de deux pour remplacer le modulo par un masque, indices `head` et `tail` sur des lignes séparées, copies de messages trivialement copiables (Module 8).

Le **préchargement** (*prefetch*) existe sous deux formes. Le préfetcheur matériel reconnaît les motifs séquentiels et certains motifs réguliers ; il ne peut pas deviner un accès aléatoire. Le préchargement logiciel (`__builtin_prefetch(addr, rw, locality)`) demande une ligne à l'avance ; il aide quand la chaîne de dépendances empêche le recouvrement (par exemple parcourir un tableau d'indices pour précharger les lignes qui seront lues ensuite), mais mal placé il gaspille de la bande passante, pollue le cache et ajoute des instructions. Mesurez le nombre de lignes utiles et le gain réel plutôt que d'en saupoudrer partout. Les **écritures non temporelles** (`movntdq`, stores non temporaires) contournent le cache pour les grosses écritures séquentielles qui ne seront pas relues, afin de ne pas évincer les données chaudes ; elles exigent alignement et barrière, et sont dangereuses pour de petites structures réutilisées immédiatement.

Autre levier : **réduire la taille de travail** pour qu'elle tienne dans L2 ou la LLC. Un carnet, une table de correspondance ou un historique de court terme qui tient dans 32 Mio au lieu de 200 Mio évite des millions d'accès DRAM. Pensez aussi aux **set-associativity conflicts** : des tableaux de taille puissance de deux accédés avec un pas régulier peuvent se concentrer sur quelques ensembles ; changer la taille, ajouter un décalage ou transformer le motif d'accès peut supprimer ces conflits sans changer l'algorithme.

### 4.4 Mesurer les caches avec `perf`

Les compteurs génériques donnent d'abord une orientation : `L1-dcache-load-misses`, `LLC-loads`, `LLC-load-misses`, `cache-misses`, `dTLB-load-misses`. Calculez des ratios (misses par chargement, par instruction, par événement métier) plutôt que de lire des totaux isolés. Un LLC miss rate élevé sur un chemin court signale des données trop grosses ou trop dispersées ; un taux L1 élevé avec peu de LLC misses peut venir d'un conflit d'ensemble ou d'un motif irrégulier ; des chargements dépendants se voient au fait que le temps croît linéairement avec la profondeur de chaîne alors que le nombre d'instructions reste stable.

`perf c2c` met en évidence le partage entre cœurs et les accès **HITM** (une ligne modifiée dans un autre cache au moment de l'accès), typiques du false sharing ou du true sharing intense. `perf mem record` et `perf mem report` donnent les accès mémoire par adresse et par symbole, utiles pour trouver les structures qui pèsent. Ces outils dépendent du processeur et du noyau ; en VM ou sur certains CPU, ils peuvent être indisponibles ou partiels. Complétez avec `perf stat` sur un microbenchmark qui isole le motif (accès séquentiel contre aléatoire, une variable par ligne contre variables voisines, taille de travail balayée de 1 Kio à 256 Mio) pour obtenir les courbes de latence qui correspondent à votre hiérarchie.

```bash
perf stat -e cycles,instructions,L1-dcache-loads,L1-dcache-load-misses,\
LLC-loads,LLC-load-misses,cache-misses \
taskset -c 4 ./bench
perf c2c record -F 999 -- taskset -c 4,6 ./bench
perf c2c report --stdio
```

### 4.5 Pièges et méthode de travail

Les erreurs les plus fréquentes sont de raisonner en nombre d'accès sans compter les lignes et les dépendances ; de croire qu'un `std::atomic` supprime le false sharing ; de déclarer le false sharing absent parce que les threads ne s'exécutent jamais en même temps dans le test ; de choisir SoA « par principe » alors que le motif lit tous les champs ensemble ; de mettre du padding sur des données lues seules ; de précharger sans mesurer ; ou de tester sur une taille de travail qui tient déjà en L2 et de conclure que la disposition n'a aucun effet. Vérifiez toujours la fréquence, l'affinité et le warm-up de votre banc avant de comparer.

Une méthode fiable : (1) décrire le motif d'accès dominant et le budget de lignes par événement ; (2) mesurer avec `perf stat` et, si besoin, `perf c2c` ; (3) localiser les structures responsables avec `perf report`/`perf annotate` ; (4) proposer une modification unique (compacter, séparer, aligner, précharger) ; (5) comparer sur plusieurs runs en alternant A/B/B/A, avec une taille de travail réaliste et une distribution de latence complète, pas seulement une moyenne. Le TP 2 du cours formalise cette démarche sur l'alignement et le false sharing.

## 5. L'application

**Objectifs du chapitre**

- Expliquer la hiérarchie de caches, l'organisation par ligne de 64 octets, les correspondances et les politiques de remplacement.
- Comprendre la cohérence de cache (MESI/MOESI), le false sharing, le true sharing et le coût des écritures partagées.
- Concevoir des structures de données et des buffers adaptés au cache : tableaux contigus, séparation chaud/froid, alignement, padding, anneaux SPSC.
- Utiliser prefetch, préchargement logiciel et écritures non temporelles à bon escient.
- Mesurer les cache misses et le false sharing avec `perf` et `perf c2c`, et corriger un microbenchmark contaminé.

**Mise en pratique guidée**

- **3.5 TP 2 : Cache, alignement et false sharing** — mesurer l'effet du false sharing et le corriger, puis nettoyer un microbenchmark contaminé par le compilateur.

## 6. La vérification

1. Pourquoi deux variables différentes peuvent-elles provoquer des invalidations de cache ? Comment le détecter et le corriger ?
2. Qu'est-ce qu'un conflit d'ensemble et comment un pas de puissance de deux peut-il le provoquer ?
3. Pourquoi vaut-il mieux stocker des indices compacts que des pointeurs dans une structure parcourue sur le chemin critique ?
4. Quand un store non temporel est-il utile, et quels sont ses pièges ?
5. Pourquoi le prefetch matériel est-il inefficace sur une liste chaînée ? Que peut-on faire ?
6. Comment `perf c2c` met-il en évidence le false sharing, et pourquoi faut-il tout de même interpréter avec prudence ?

<details>
<summary>Réponses</summary>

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

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

## 3.5 TP 2 : Cache, alignement et false sharing

**Objectif** : mesurer l'effet du false sharing et le corriger, puis nettoyer un microbenchmark contaminé par le compilateur.

**But de chaque étape** :

| Étape | Ce que vous cherchez à prouver | Ce qu'il faut mesurer |
|---|---|---|
| 1, benchmark naïf | deux variables sur la même ligne écrites par deux cœurs se disputent la ligne | temps total, dispersion entre runs, `HITM` dans `perf c2c` |
| 1, version alignée | le padding supprime le ping-pong et stabilise la latence | même temps total, même nombre d'incréments, mêmes CPU |
| 2, anti-optimisation | le compilateur ne supprime pas le travail mesuré et le résultat est utilisé | temps de la version vide/optimisée, assemblage `objdump -d` |
| 3, tailles de travail | les paliers de latence correspondent aux capacités L1/L2/L3 | latence par accès et compteurs L1/LLC pour 64, 4 096, 65 536, 4 000 000 d'éléments |
| 4, accès aléatoire | le préfetcheur matériel ne suit pas un parcours aléatoire dépendant | cycles par accès et LLC misses avec/sans prefetch logiciel |

**Étape 1 : Le benchmark naïf.** Deux threads incrémentent chacun un compteur situé dans la même ligne, sur deux cœurs physiques distincts (vérifiez `thread_siblings_list` ; par exemple CPU 4 et CPU 6 si 4 et 5 sont frères). Mesurez le temps total pour $10^7$ incrémentations par thread.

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

**Étape 2 : Ne vous faites pas piéger par le compilateur.** Dans un benchmark de lecture, le compilateur peut supprimer une boucle dont le résultat n'est pas utilisé. Ajoutez un résultat imprimé ou un `asm volatile("" : : "r"(x) : "memory")` après la boucle, et vérifiez l'assembleur (`objdump -d` ou `perf annotate`) pour confirmer que le travail est réellement exécuté.

**Étape 3 : Localité.** Faites tourner le TP 1 avec un tableau de 64, 4 096, 65 536 et 4 000 000 d'éléments ; notez les latences par accès et les compteurs L1/LLC. Expliquez les paliers en fonction des tailles de L1, L2 et L3 de votre machine (`lscpu -C`).

**Étape 4 : Accès aléatoire.** Comparez un parcours séquentiel et un parcours aléatoire d'un tableau de 64 Mo (indices mélangés à l'avance). Mesurez les LLC misses et la latence par accès. Que se passe-t-il si vous ajoutez un `__builtin_prefetch` sur l'indice suivant du parcours aléatoire ? Pourquoi le prefetch matériel ne suffit-il pas ?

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
<!-- DETAIL:FIN -->
