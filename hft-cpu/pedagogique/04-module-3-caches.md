# Module 3 — Caches et localité

> [← Module 2](03-module-2-microarchitecture.md) · [Index](README.md) · [Module 4 →](05-module-4-tlb.md)

## 📖 Leçon du jour

Tu vas apprendre pourquoi **la disposition de tes données compte souvent plus que ton algorithme**. Un accès qui coûte 1 ns en L1 peut coûter plusieurs centaines de cycles s'il part en DRAM : entre les deux, il y a la ligne de cache de 64 octets, les ensembles, la cohérence entre cœurs, le false sharing et le préfetcheur. À la fin de cette leçon, tu sauras lire un `perf stat`, traquer un false sharing avec `perf c2c` et structurer un carnet d'ordres pour qu'il reste dans le cache.

**Durée** : 4 h · **Prérequis** : modules 1 et 2 · **TP associé** : TP 2.

> ⚠️ **Avertissement** : tous les chiffres de ce chapitre (cycles, ns, tailles de cache, nombre de voies) sont des **ordres de grandeur** qui varient selon le CPU, le BIOS et la génération. Mesure sur ta machine avant de conclure.

---

## 🗄️ L'analogie du prof : le bureau de l'étudiant bien rangé

Imagine que tu prépares un concours de calcul mental. Tu as trois rangements :

- **L1** : ce que tu as dans la main, 32 à 64 Ko de fiches — tu lis en 4 à 6 cycles, presque sans effort.
- **L2** : le tiroir de ton bureau, 0,5 à 2 Mo — 12 à 18 cycles pour l'ouvrir.
- **L3** : la bibliothèque de la salle, 16 à 128 Mo partagée avec tes voisins — 40 à 80 cycles.
- **DRAM** : la réserve au sous-sol — 80 à 130 ns, soit 200 à 400 cycles pour y descendre.

Le bibliothécaire ne te tend jamais **une seule fiche** : il te tend toujours un **paquet de 64 octets** (une ligne de cache) attaché par une ficelle. Si tu as besoin de la fiche suivante du même paquet, elle est déjà sur ton bureau : c'est la **localité spatiale**. Si tu relis la même fiche trente fois dans la minute, elle reste devant toi : c'est la **localité temporelle**.

Et le drame du **false sharing** ? Deux étudiants écrivent chacun sur *leur* fiche, mais les deux fiches sont dans le **même paquet ficelé**. Pour écrire, chacun doit réclamer le paquet entier à l'autre : ils passent leur temps à se l'échanger au lieu de travailler. Le bibliothécaire ne sait pas découper la ficelle : il ne voit que des paquets de 64 octets.

---

## 3.1 La hiérarchie mémoire en chiffres

| Niveau | Taille typique par cœur | Latence approximative | Accès typique | Partagé entre |
|---|---|---|---|---|
| Registres | quelques centaines d'octets | 0 à 1 cycle | immédiat | thread |
| L1 data / instructions | 32 à 64 Ko | 4 à 6 cycles | ligne de 64 octets | cœur physique (SMT) |
| L2 | 0,5 à 2 Mo | 12 à 18 cycles | ligne de 64 octets | cœur physique (SMT) |
| L3 / LLC | 16 à 128 Mo par socket | 40 à 80 cycles | ligne de 64 octets | cœurs du socket ou du CCD |
| DRAM locale | plusieurs Go | 80 à 130 ns, soit ≈ 200 à 400 cycles | ligne + ouverture de rang | nœud NUMA |
| DRAM distante | plusieurs Go | 130 à 250 ns | ligne | autre nœud NUMA |
| PCIe / NIC | — | centaines de ns | DMA / TLP | périphérique |

Lecture immédiate : **un cache miss DRAM coûte environ 100 fois un accès L1**. Un parseur qui fait 20 accès aléatoires en DRAM sur le chemin critique dépense plus de 2 000 cycles (≈ 1 µs à 2 GHz) uniquement en attente mémoire.

```mermaid
flowchart TD
    A["Registres du cœur<br/>0 à 1 cycle"] --> B["L1 data 32 à 64 Ko<br/>4 à 6 cycles<br/>privé du cœur"]
    B -->|"miss L1"| C["L2 0,5 à 2 Mo<br/>12 à 18 cycles<br/>privé du cœur"]
    C -->|"miss L2"| D["L3 LLC 16 à 128 Mo<br/>40 à 80 cycles<br/>partagé socket ou CCD"]
    D -->|"miss LLC"| E["DRAM locale<br/>80 à 130 ns<br/>200 à 400 cycles"]
    D -->|"autre nœud"| F["DRAM distante<br/>130 à 250 ns"]
    style A fill:#f3e8ff,stroke:#6b21a8
    style B fill:#e8f7f1,stroke:#047857
    style C fill:#e8f1fb,stroke:#1d4ed8
    style D fill:#fff7e8,stroke:#9a5b06
    style E fill:#fdecec,stroke:#b91c1c
    style F fill:#fdecec,stroke:#b91c1c
```

📐 **[Schéma : hiérarchie des caches, ligne et partage](diagrams/hierarchie-caches.svg)**

### Que se passe-t-il lors d'un chargement ? (mécanisme pas à pas)

Soit l'instruction `mov rax, [rbx]`, où `rbx` contient l'adresse d'un élément de tableau :

1. **Traduction** : l'unité d'adresse calcule l'adresse effective, puis le TLB traduit virtuel → physique (module 4). S'il manque, un page walk s'ajoute **avant** l'accès au cache.
2. **L1D** : le cache est indexé par l'adresse physique. Si le tag correspond et que la ligne est valide, c'est un **hit** (4 à 6 cycles) ; si la ligne est dans l'état M ou E pour ce cœur, aucun trafic ne sort.
3. **Miss L1** : la requête est enregistrée dans un **MSHR** (*Miss Status Holding Register*), et le L2 est consulté (12 à 18 cycles). Pendant ce temps, d'autres chargements **indépendants** continuent si des MSHR et des ports mémoire sont libres.
4. **Miss L2** : la requête descend vers la LLC, tranche du CCD ou du socket (40 à 80 cycles). Si un autre cœur détient la ligne modifiée, la cohérence la transfère directement, sans passer par la DRAM.
5. **Miss LLC** : le contrôleur mémoire lit la ligne en DRAM (80 à 150 ns, soit 250 à 450 cycles à 3 GHz, en local ; 130 à 220 ns en distant) et la remonte dans les niveaux traversés. Une ligne sale évincée est écrite en retour (*write-back*).
6. **Reprise** : la donnée arrive, la µop se termine, l'instruction se retire.

> 💡 **Idée clé** : un accès isolé paie **toute la chaîne**. Une rafale d'accès **indépendants** recouvre une partie de la latence grâce au parallélisme mémoire, à condition que MSHR et files de requêtes ne saturent pas. Un pointeur dépendant, lui, ne peut pas être demandé avant que le précédent ne revienne : chaque miss s'additionne **en série**.

---

## 3.2 La ligne de cache : 64 octets, l'unité de tout

Le CPU ne charge pas un octet isolé : il charge une **ligne de 64 octets** (parfois par secteurs de 32 octets) depuis le niveau inférieur. Conséquence directe : deux variables distantes de 8 octets sont **dans la même ligne**, et un tableau de `uint64_t` fait tenir 8 éléments par ligne.

**Exemple chiffré : tableau contigu contre liste chaînée.**

- Un tableau de 20 `uint64_t` contigus = 160 octets = **3 lignes**. Parcouru séquentiellement, il tient en L1 après chargement : environ une dizaine de cycles par élément, et le préfetcheur charge les lignes suivantes à l'avance.
- Une liste chaînée de 20 nœuds dispersés en DRAM impose 20 chargements **dépendants**. Si 15 manquent le cache à 100 ns et 5 touchent la LLC à 25 ns : `15 × 100 + 5 × 25 = 1 625 ns`, soit ≈ **4 875 cycles à 3 GHz**, pour lire 160 octets utiles.

Même « travail algorithmique », coût matériel très différent. En HFT, les carnets, tables de prix et files de messages doivent être **contigus et compactés** ; pointeurs et listes chaînées ajoutent des accès dépendants imprévisibles qui dominent la queue de latence.

---

## 3.3 Ensembles, voies et conflits d'associativité

Un cache n'est pas une simple boîte : une adresse se découpe en **numéro d'ensemble** (*set*), **tag** et **offset**. Pour un cache à `N` voies, chaque ensemble contient `N` lignes ; une nouvelle ligne évince une ligne de **son** ensemble, selon la politique de remplacement (LRU, pseudo-LRU…).

**Calcul à connaître** : un cache de 48 Ko, 12 voies, 64 octets par ligne contient

```text
48 Ko / (12 voies × 64 octets) = 64 ensembles
```

Deux adresses distantes d'un multiple de la taille du cache (48 Ko) peuvent viser le **même ensemble** et s'évincer mutuellement alors que le cache est presque vide : c'est un **conflit d'ensemble**. Les boucles qui parcourent des tableaux avec un pas de puissance de deux (64 Ko, 1 Mo…) sont les premières victimes ; un padding ou un ordre de parcours différent aide.

Côté LLC, retiens qu'elle est **généralement partagée** entre les cœurs d'un socket ou d'un CCD : un thread qui balaie de gros tableaux peut évincer les données chaudes d'un autre thread. Selon les CPU, elle est inclusive, exclusive ou *victim cache* — cela change le coût d'un miss, pas la stratégie de programmation.

> ⚠️ **Piège** : « mon cache fait 48 Ko, donc 48 Ko de données tiennent sans conflit » est faux. Sans connaître le nombre de voies et l'alignement, un tableau de 40 Ko peut déjà se battre tout seul.

---

## 3.4 Localité temporelle et spatiale : les deux moteurs du cache

- **Localité temporelle** : une donnée relue a des chances d'être encore là. D'où l'intérêt de garder chaudes les structures du hot path (carnet, table de prix) et de repousser les données d'audit.
- **Localité spatiale** : lire un octet charge 64 octets. D'où l'intérêt des tableaux contigus, des accès séquentiels et des champs utiles regroupés.

### AoS ou SoA ? La procédure de choix

**Exemple chiffré du carnet d'ordres.** 100 000 niveaux de prix, chacun décrit par un prix `int64_t`, une quantité `uint32_t`, un nombre d'ordres `uint16_t` et un pointeur d'historique `void*` : 32 octets par entrée en **AoS** (*Array of Structures*). Pour calculer une moyenne des prix, on charge 32 octets par entrée alors que 8 sont utiles : **3,2 Mo lus au lieu de 0,8 Mo**, soit quatre fois plus de lignes. En **SoA** (*Structure of Arrays*), le tableau de prix de 800 Ko tient presque entièrement dans une LLC de 32 Mo et se parcourt à pleine bande passante. En revanche, si la stratégie lit prix **et** quantité ensemble à chaque événement, un AoS compact de 16 octets (sans le pointeur froid) peut battre deux tableaux séparés.

La procédure, pas à pas :

1. Listez les champs lus à chaque événement du hot path : ils sont **chauds** ; audit, historique et logs sont **froids**.
2. Pour le motif dominant, comptez les octets utiles par ligne de 64 octets. Si un parcours ne lit qu'un champ, le SoA gagne.
3. Si un événement lit tous les champs chauds du même objet, un AoS compact sans pointeur ni champ froid reste contigu et évite deux flux.
4. Vérifiez `sizeof` : un enregistrement de 48 ou 72 octets chevauche deux lignes et ajoute un accès par objet. Ajoutez ou retirez du padding **en mesurant**.
5. Testez avec la taille de travail réelle : si le tableau tient dans L2, le gain SoA est masqué. Puis testez au-delà de la LLC, comme en production.

### Séparer le chaud du froid, éviter les pointeurs

Dans un nœud d'ordre, prix, quantité, côté et statut sont lus à chaque événement ; l'identifiant client, l'horodatage de création et le pointeur de journal ne servent qu'à l'audit. Mettez-les dans une structure annexe. Et **évitez les pointeurs** : chacun est un accès supplémentaire, souvent imprévisible et **dépendant**. Un tableau contigu indexé par un entier compact (ou un indice dans un pool) bat presque toujours une liste chaînée, même si l'insertion est moins élégante.

> 💡 **Idée clé** : une recherche dichotomique dans un grand tableau fait un accès aléatoire par niveau et rate souvent le cache ; un balayage linéaire d'un tableau compact ou une table de hachage à seaux contigus peut être plus rapide malgré une complexité asymptotique supérieure.

---

## 3.5 Cohérence et partage entre cœurs

Sans protocole de cohérence, deux threads écrivant la même variable verraient des valeurs différentes. **MESI** (et ses variantes **MOESI**, MESIF) maintient l'illusion d'une mémoire unique :

| État | Signification |
|---|---|
| **M** (*Modified*) | ligne modifiée dans ce cache uniquement ; la DRAM est périmée |
| **E** (*Exclusive*) | ligne propre, présente uniquement dans ce cache |
| **S** (*Shared*) | ligne propre, éventuellement présente dans plusieurs caches |
| **I** (*Invalid*) | ligne invalide dans ce cache |
| **O** (*Owned*, MOESI) | ligne modifiée mais partagée ; le propriétaire fournit la donnée aux autres |

Pour écrire dans une ligne qu'il ne possède pas seul, un cœur émet une **RFO** (*Read For Ownership*) : les autres caches invalident leur copie, et si la ligne était modifiée ailleurs, la donnée est transférée d'abord. Ce trafic est invisible dans le code, mais bien réel dans les performances.

### False sharing contre true sharing

- **True sharing** : plusieurs threads accèdent réellement à la même donnée (compteur global, carnet partagé, file d'ordres). Le coût est **intrinsèque** ; on le réduit par découpage (*sharding*), passage de messages ou structure concurrente adaptée.
- **False sharing** : deux threads écrivent des variables **différentes** situées dans la **même ligne de 64 octets**. Le matériel ne sait pas distinguer les octets : chaque écriture invalide la ligne chez l'autre, qui doit la reprendre. Le ping-pong peut multiplier le coût par 10 ou plus et rendre la latence erratique.

**Déroulé d'une écriture en ligne partagée** :

1. Le cœur 0 possède la ligne en **M** et incrémente son compteur : local, quelques cycles.
2. Le cœur 1 veut écrire *son* compteur, dans la même ligne : il envoie une RFO, le cœur 0 rétrograde et fournit la ligne. Le cœur 1 attend un aller-retour de cohérence, typiquement **40 à 100 cycles** intra-socket.
3. Le cœur 0 veut réécrire : rebelote. Les deux cœurs passent leur temps à se voler la ligne.

**Exemple chiffré** : si l'aller-retour pour obtenir la propriété exclusive coûte 60 cycles et que deux cœurs incrémentent le même compteur en alternance, 1 million d'incréments prennent au moins `60 × 10⁶` cycles, soit **20 ms à 3 GHz**. Avec deux compteurs locaux alignés sur des lignes distinctes, chaque incrément reste dans le L1 (disons 2 cycles) : `2 × 10⁶` cycles, soit **0,67 ms**, et le total est agrégé plus tard hors hot path.

```mermaid
flowchart TD
    subgraph MAUVAIS["Sans padding : deux compteurs dans une seule ligne de 64 octets"]
        M1["a : 8 octets"] --> M2["b : 8 octets"] --> M3["52 octets inutilisés"]
    end
    C0["Cœur 0 écrit a"] -->|"RFO : invalide la ligne"| M1
    C1["Cœur 1 écrit b"] -->|"RFO : invalide la ligne"| M2
    subgraph BON["Avec alignas 64 : deux lignes distinctes"]
        B1["a : 64 octets dont 56 de padding"] --> B2["b : 64 octets dont 56 de padding"]
    end
    style M1 fill:#fdecec,stroke:#b91c1c
    style M2 fill:#fdecec,stroke:#b91c1c
    style M3 fill:#fdecec,stroke:#b91c1c
    style B1 fill:#e8f7f1,stroke:#047857
    style B2 fill:#e8f7f1,stroke:#047857
    style C0 fill:#e8f1fb,stroke:#1d4ed8
    style C1 fill:#e8f1fb,stroke:#1d4ed8
    style MAUVAIS fill:#fff7e8,stroke:#9a5b06
    style BON fill:#e8f1fb,stroke:#1d4ed8
```

### Le code correct et le piège du rembourrage inutile

```cpp
// Mauvais : les deux compteurs partagent probablement une ligne
struct BadCounters { uint64_t rx; uint64_t tx; };

// Bon : chaque variable chaude a sa propre ligne
struct alignas(64) PaddedCounter { std::atomic<uint64_t> value{0}; };
struct GoodCounters { PaddedCounter rx; PaddedCounter tx; };
static_assert(sizeof(GoodCounters) % 64 == 0);
```

En C++17, `std::hardware_destructive_interference_size` donne la taille recommandée si l'implémentation la définit ; `alignas(64)` est explicite et portable sur x86. Vérifiez que `sizeof(FixedCounters) == 128` et que `&c.a` et `&c.b` diffèrent d'un multiple de 64.

> ⚠️ **Piège du padding systématique** : mettre 64 octets entre chaque petit objet fait exploser l'empreinte mémoire et dégrade la localité (plus de lignes, plus de TLB). Le padding se justifie pour des variables **écrites fréquemment par des cœurs différents** ; pour des données lues seules, le partage n'est pas un problème (copies en état S, lecture concurrente gratuite tant que personne n'écrit). Et `std::atomic` ne supprime pas le false sharing : il garantit l'atomicité, pas l'isolation de cache.

**4K aliasing et store forwarding** : sur certains CPU, un chargement peut entrer en conflit avec un stockage récent dont l'adresse diffère de 4 Ko (même ensemble ou mauvais alias), ce qui provoque un faux échec de *store-to-load forwarding*. Les compteurs `ld_blocks.no_sr` ou `store_forward_blocks.*` (selon CPU) et l'expérimentation aident au diagnostic.

---

## 3.6 Concevoir pour le cache : alignement, anneaux, structures

- **Alignement** : `alignas(64)` sur les buffers et structures chaudes, `posix_memalign` ou `aligned_alloc` pour les allocations dynamiques. Un buffer aligné évite qu'une ligne soit partagée ou qu'un objet traverse deux lignes. Attention aux gros buffers alignés sur des tailles particulières : ils peuvent créer des conflits d'ensemble.
- **Anneaux** : un ring buffer producteur-consommateur place `head` et `tail` sur des **lignes séparées**, utilise une capacité puissance de deux (masque au lieu de modulo) et évite les branches inutiles. On y revient au module 8.
- **Structures compactes** : indices plutôt que pointeurs, champs chauds regroupés, champs froids déportés, pools par thread, pas d'allocation dans le hot path.

### Le procédé : mesurer avant de croire

> ✅ **À retenir** : écris d'abord la version la plus lisible et contiguë possible, vérifie `sizeof` et les adresses des variables chaudes (`alignas`, `static_assert`), puis mesure avec la **vraie** taille de travail et le **vrai** motif d'accès, sur des runs répétés et alternés : `L1-dcache-load-misses`, `LLC-load-misses` et latence p99 par événement. Ne garde padding, prefetch ou stores non temporels que si la mesure le justifie.

---

## 3.7 Prefetch et écritures non temporelles

### Prefetch matériel et logiciel

Le **préfetcheur matériel** détecte les motifs réguliers (séquentiel, pas constant, flux) et charge les lignes à l'avance. Il est **aveugle** aux accès aléatoires et aux pointeurs : une liste chaînée ne sera pas préchargée. Pour ces cas, on peut utiliser un **prefetch logiciel** :

```cpp
for (size_t i = 0; i < n; ++i) {
    if (i + 8 < n) __builtin_prefetch(&items[i + 8], 0, 1);
    process(items[i]);
}
```

**Calcul de la distance** : si un accès DRAM coûte 300 cycles et que le corps de boucle prend 20 cycles par élément, il faut précharger environ `300 / 20 = 15` itérations à l'avance. Avec 8 itérations d'avance, il reste 140 cycles d'attente ; avec 30, la ligne peut être évincée avant usage ou voler des MSHR aux autres accès.

> ⚠️ **Piège** : dans une liste chaînée, l'adresse du nœud suivant n'est connue qu'après avoir chargé le nœud courant : un prefetch sur `node->next` ne peut partir qu'après ce chargement et ne masque pas la latence du saut suivant. La technique utile est le **déroulage par blocs** : charger les adresses de plusieurs nœuds en parallèle, puis précharger le bloc suivant. Un prefetch matériel déjà efficace sur un accès séquentiel ne doit pas être doublé d'un prefetch logiciel inutile.

### Écritures non temporelles et vidage explicite

Pour de **gros volumes** écrits une fois et non relus de sitôt (journaux, buffers de log, copies de snapshots), les stores non temporels (`movntdq`, `_mm_stream_si128`, `_mm256_stream_si256`) évitent de polluer la LLC et de déclencher une RFO par ligne. Mais ils exigent :

- un **alignement** sur la ligne de cache ;
- une barrière `sfence` avant de rendre les données visibles ;
- de ne **pas** relire la donnée peu après, sous peine de forcer un aller-retour mémoire plus coûteux qu'un store ordinaire.

`CLFLUSH` / `CLWB` vident explicitement une ligne : utiles pour la persistance ou pour éviter des fuites, mais coûteux et jamais un outil de performance du hot path.

---

## 3.8 Mesurer les caches avec `perf`

> 🛠️ **Commande** : commence par des compteurs explicites, puis `perf c2c` pour la cohérence.
>
> ```bash
> perf stat -e cycles,instructions,branches,branch-misses,\
> cache-references,cache-misses,L1-dcache-loads,L1-dcache-load-misses,\
> LLC-loads,LLC-load-misses,dTLB-load-misses \
> taskset -c 4 ./bench
>
> perf c2c record -F 1000 -- taskset -c 4,6 ./bench
> perf c2c report --stdio
> ```

### Lecture pas à pas d'un `perf stat` commenté

```text
2,000,000,000      cycles                  # fréquence moyenne déduite du temps écoulé
4,000,000,000      instructions            # IPC = 2,00 insn/cycle
1,000,000,000      L1-dcache-loads         # chargements passés en L1
  500,000,000      L1-dcache-load-misses   # 50 % des chargements ratent L1
   50,000,000      LLC-loads               # requêtes atteignant la LLC
   10,000,000      LLC-load-misses         # 20 % des chargements LLC ratent
  700,000,000      dTLB-load-misses        # symptôme possible de pagination
    4,000,000      branch-misses           # speculation selon le code
```

1. **Calcule les ratios, pas les absolus** : `500 M / 1 000 M = 50 %` de misses L1 indique un accès très dispersé ou non contigu. `10 M / 500 M = 2 %` des misses L1 vont jusqu'à la DRAM : beaucoup de misses L1 mais peu de misses LLC signifie que les données **tiennent dans la LLC** (coût de 40 à 80 cycles, pas 100 ns). Agis sur la localité L2/LLC ou la structure.
2. **Croise avec `dTLB-load-misses`** : un nombre élevé signale que les traductions de pages manquent aussi. Un accès aléatoire cumule souvent miss cache **et** miss TLB (module 4). Avec des pages géantes, ce compteur doit baisser.
3. **Croise avec la latence réelle** : un taux de miss élevé **hors** chemin critique (un log horodaté toutes les secondes) est tolérable. Ce qui compte, c'est la latence p99 de l'événement.
4. **Méfie-toi des événements génériques** : `cache-references` et `cache-misses` peuvent compter la LLC ou un autre niveau selon le CPU. Préfère `L1-dcache-*`, `LLC-*`, `dTLB-*` et vérifie les noms avec `perf list | grep -i cache`.
5. **`perf c2c`** : `record -F 1000` échantillonne à 1 kHz (à ajuster selon la durée de la charge). Le rapport `--stdio` classe les lignes par nombre de **HITM** (*Hit Modified*) : une ligne modifiée par un cœur et demandée par un autre, signe de partage d'écriture (false ou true sharing). Cherche l'adresse, le symbole de la variable et les deux CPU concernés.
6. **Un `perf c2c` vide ne prouve rien** : il faut assez d'échantillons, un support CPU/noyau des événements de cohérence, et des droits suffisants (`perf_event_paranoid`). En VM, replie sur le microbenchmark du TP 2.
7. **Répète et alterne** : A/B sur la même machine, même fréquence, même taille de travail, même affinité. Un run unique avec un cache chaud différent entre A et B est une preuve fragile.

> ⚠️ **Piège** : lire « `cache-misses: 10 %` » et conclure « 10 % de latence en plus ». Un miss L2, L3 et DRAM n'ont pas le même coût, et un miss recouvert par le parallélisme mémoire ou le préfetcheur coûte moins qu'un miss dépendant.

---

## 3.9 TP 2 — Cache, alignement et false sharing

**Objectif** : reproduire un false sharing, le corriger, nettoyer un microbenchmark contaminé par le compilateur, puis observer les paliers de cache et l'échec du prefetch sur un accès aléatoire.

| Étape | Ce que tu cherches à prouver | Ce qu'il faut mesurer |
|---|---|---|
| 1 — benchmark naïf | deux variables de la même ligne écrites par deux cœurs se disputent la ligne | temps total, dispersion entre runs, `HITM` dans `perf c2c` |
| 1 — version alignée | le padding supprime le ping-pong et stabilise la latence | même temps total, mêmes 10⁷ incréments par thread, mêmes CPU |
| 2 — anti-optimisation | le compilateur ne supprime pas le travail mesuré | temps de la version vide, assembleur `objdump -d` |
| 3 — tailles de travail | les paliers de latence correspondent à L1, L2, L3 | latence par accès et compteurs L1/LLC pour 64, 4 096, 65 536, 4 000 000 d'éléments |
| 4 — accès aléatoire | le préfetcheur matériel ne suit pas un parcours aléatoire dépendant | cycles par accès et LLC misses avec ou sans prefetch logiciel |

### Étape 1 — Le benchmark naïf, puis la version alignée

```cpp
// /tmp/false_sharing.cpp — version naïve : false sharing probable
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <thread>

struct Counters { std::atomic<uint64_t> a{0}, b{0}; };

int main() {
    Counters c;
    auto work = [](std::atomic<uint64_t>& x) {
        for (int i = 0; i < 10'000'000; ++i)
            x.fetch_add(1, std::memory_order_relaxed);
    };
    auto t0 = std::chrono::steady_clock::now();
    std::thread t1(work, std::ref(c.a));
    std::thread t2(work, std::ref(c.b));
    t1.join(); t2.join();
    double s = std::chrono::duration<double>(
        std::chrono::steady_clock::now() - t0).count();
    std::printf("shared: %.3f s  a=%lu b=%lu\n", s,
                c.a.load(), c.b.load());   // les load() forcent la lecture réelle
}
```

```cpp
// /tmp/false_sharing_fixed.cpp — version alignée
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
    t1.join(); t2.join();
    double s = std::chrono::duration<double>(
        std::chrono::steady_clock::now() - t0).count();
    std::printf("fixed: %.3f s  a=%lu b=%lu\n", s,
                c.a.value.load(), c.b.value.load());
}
```

```bash
g++ -O2 -std=c++20 -pthread -o /tmp/false_sharing /tmp/false_sharing.cpp
g++ -O2 -std=c++20 -pthread -o /tmp/false_sharing_fixed /tmp/false_sharing_fixed.cpp
taskset -c 4,6 /tmp/false_sharing
taskset -c 4,6 /tmp/false_sharing_fixed
perf c2c record -F 1000 -- taskset -c 4,6 /tmp/false_sharing
perf c2c report --stdio
```

### Lecture pas à pas des programmes

- `struct Counters { std::atomic<uint64_t> a{0}, b{0}; };` : deux atomiques de 8 octets, typiquement côte à côte sur 16 octets, donc dans la **même ligne de 64 octets**. C'est la condition du false sharing.
- `std::thread t1(work, std::ref(c.a));` et `t2(work, std::ref(c.b));` : chaque thread incrémente *son* compteur, mais les deux écrivent la **même ligne matérielle**.
- `x.fetch_add(1, std::memory_order_relaxed);` : l'atomicité est garantie ; `relaxed` n'impose aucun ordre entre threads, ce qui suffit pour un compteur dont seul le total final importe. Le coût restant vient de la **cohérence**, pas d'une barrière.
- `c.a.load()` / `c.b.load()` dans le `printf` : force une lecture réelle et vérifie que chaque compteur vaut bien 10 000 000. Un compteur faux invalide la mesure.
- `taskset -c 4,6` : le masque d'affinité s'applique aux threads du processus. Vérifie avec `lscpu -e` que 4 et 6 sont sur des **cœurs physiques différents** (pas des frères SMT).
- `struct alignas(64) PaddedCounter` : chaque compteur est aligné sur 64 octets et occupe une ligne complète (padding implicite). `FixedCounters` fait alors 128 octets : `a` et `b` sont sur deux lignes distinctes.
- `-pthread` : requis pour `std::thread` et les symboles POSIX ; sans lui, l'édition de liens échoue ou l'atomicité de certaines bibliothèques est incomplète.
- `perf c2c record -F 1000` puis `report --stdio` : relance les deux versions et compare les `HITM`. La version naïve doit montrer des accès concurrents sur la ligne des compteurs ; la version alignée beaucoup moins.
- Le temps est mesuré autour des deux `join()`, ce qui inclut la création des threads et la fin des incréments : garde la même structure pour comparer, répète, et ne compare que des runs **alternés**.

**Résultat attendu** : la version non alignée est souvent plusieurs fois plus lente, avec une forte variance ; la version alignée est nettement plus rapide et stable. Le facteur exact dépend du CPU et de la charge : c'est un ordre de grandeur, pas une constante.

### Étape 2 — Ne te fais pas piéger par le compilateur

Dans un benchmark de lecture, le compilateur peut supprimer une boucle dont le résultat n'est pas utilisé. Imprime le résultat ou ajoute `asm volatile("" : : "r"(x) : "memory")` après la boucle, puis vérifie l'assembleur avec `objdump -d` ou `perf annotate`.

### Étape 3 — Localité : les paliers de cache

Fais tourner le TP 1 avec un tableau de **64**, **4 096**, **65 536** et **4 000 000** d'éléments de 8 octets :

| Éléments | Empreinte | Régime attendu (à comparer à `lscpu -C`) |
|---:|---:|---|
| 64 | 512 octets | tient en L1 |
| 4 096 | 32 Kio | limite de L1 |
| 65 536 | 512 Kio | L2 |
| 4 000 000 | 32 Mio | L3 ou DRAM selon la machine |

Touche tout le tableau avant de mesurer : sinon les premiers accès mesurent des défauts de page, pas la hiérarchie de cache. Les paliers attendus séparent ces régimes, mais SMT, préfetcheur et fréquence déplacent les seuils.

### Étape 4 — Accès aléatoire et prefetch

Compare un parcours **séquentiel** et un parcours **aléatoire** d'un tableau de 64 Mo (indices mélangés **une fois pour toutes**, hors mesure). Mesure les LLC misses et la latence par accès, puis ajoute un `__builtin_prefetch` sur l'indice suivant. Pourquoi le prefetch matériel ne suffit-il pas ? Parce qu'il ne devine pas des indices aléatoires ; et le prefetch logiciel ne peut être émis qu'une fois `next` connu, ce qui limite son efficacité sur une chaîne dépendante. Sur 64 Mo, le TLB est aussi mis à contribution (module 4).

### Dépannage du TP

| Symptôme | Cause probable | Correction |
|---|---|---|
| Aucun effet du padding | compteurs déjà sur deux lignes, ou threads sur le même cœur / SMT | vérifier `sizeof`, `&c.a`, `&c.b`, l'affinité réelle |
| `perf` refuse de mesurer | `perf_event_paranoid` trop restrictif | `sudo` sur machine de test ou capability adaptée ; ne pas assouplir en prod |
| Résultats très variables | fréquence, IRQ, SMT, autres tâches | isoler, fixer la fréquence, répéter et alterner |
| Code trop rapide | boucle supprimée ou vectorisée | lire l'assembleur, utiliser le résultat, `asm volatile` |
| `perf c2c` vide | CPU/noyau sans support des événements | vérifier `perf list`, revenir au microbenchmark |

---

## 3.10 Les pièges du module 3

| Piège | Réalité |
|---|---|
| « 64 Ko de cache = 64 Ko de données sans conflit » | les ensembles et l'alignement créent des conflits bien avant d'être plein |
| « `std::atomic` protège du false sharing » | il garantit l'atomicité, pas l'isolation de ligne : une ligne reste partagée |
| « Il faut du padding partout » | seulement pour les variables **écrites** par plusieurs cœurs ; le padding coûte en empreinte et en localité |
| « Un miss cache = une latence fixe » | miss L2, L3, DRAM, prédit ou dépendant : des coûts très différents |
| « Le prefetch accélère tout » | inutile sur un accès séquentiel déjà préfetche, inefficace sur une chaîne de pointeurs |
| « SoA est toujours plus cache-friendly » | tout dépend du motif : lire tous les champs d'un objet plaide pour un AoS compact |
| « Un benchmark sur 4 Mo reflète la production » | mesure avec la taille et le motif réels, sinon le cache flatte tout |

---

## 🧠 Vérifie ta compréhension

**1.** Pourquoi deux variables `a` et `b` distinctes peuvent-elles provoquer des invalidations de cache ? Comment le détecter et le corriger ?

<details><summary>Voir la réponse</summary>

Parce que le cache travaille par **lignes de 64 octets** : si `a` et `b` tombent dans la même ligne, chaque écriture d'un cœur invalide la copie de l'autre (RFO). On le détecte avec `perf c2c` (compteur `HITM`) ou un microbenchmark à deux threads sur deux cœurs physiques ; on le corrige par `alignas(64)`, du padding ou une structure par cœur, puis on vérifie que les adresses diffèrent d'au moins une ligne (et idéalement d'un multiple de 64).

</details>

**2.** Qu'est-ce qu'un conflit d'ensemble, et comment un pas de puissance de deux peut-il le provoquer ?

<details><summary>Voir la réponse</summary>

Une adresse est répartie en ensemble, tag et offset. Pour un cache de 48 Ko à 12 voies et 64 octets par ligne, il y a `48 Ko / (12 × 64) = 64` ensembles. Deux adresses séparées d'un multiple de 48 Ko (ou d'un pas aligné sur la taille du cache) visent le même ensemble et peuvent s'évincer mutuellement même s'il reste des voies libres ailleurs. Un parcours avec un pas de 64 Ko ou 1 Mo reproduit ce phénomène ; un padding ou un changement d'ordre de parcours l'atténue.

</details>

**3.** Pourquoi vaut-il mieux stocker des indices compacts que des pointeurs dans une structure du chemin critique ?

<details><summary>Voir la réponse</summary>

Chaque pointeur ajoute un accès **dépendant** et souvent imprévisible, dans une autre ligne (voire une autre page), que le préfetcheur ne peut pas anticiper. Un indice compact dans un tableau contigu améliore la localité spatiale, permet le préchargement, réduit le nombre de lignes et de TLB touchés. En HFT, on utilise des pools et des indices plutôt que des allocations individuelles et des listes chaînées.

</details>

**4.** Quand un store non temporel est-il utile, et quels sont ses pièges ?

<details><summary>Voir la réponse</summary>

Pour de gros volumes écrits une fois et non relus de sitôt (journaux, buffers de log, copies de snapshots), afin d'éviter de polluer la LLC et de déclencher une RFO par ligne. Pièges : il exige un alignement sur la ligne, une barrière `sfence` pour rendre les écritures visibles, et il devient contre-productif si la donnée est relue rapidement, car il faut alors un aller-retour mémoire.

</details>

**5.** Pourquoi le prefetch matériel est-il inefficace sur une liste chaînée ? Que peut-on faire ?

<details><summary>Voir la réponse</summary>

Le préfetcheur matériel détecte des motifs réguliers (séquentiel, pas constant) ; dans une liste chaînée, l'adresse du nœud suivant dépend du chargement courant, donc elle est imprévisible. On peut aplatir la structure en tableau contigu, utiliser un prefetch logiciel à distance calculée quand l'indice est connu (parcours aléatoire d'un tableau), ou dérouler par blocs : charger plusieurs adresses de nœuds en parallèle puis précharger le bloc suivant.

</details>

**6.** Comment `perf c2c` met-il en évidence le false sharing, et pourquoi faut-il interpréter le résultat avec prudence ?

<details><summary>Voir la réponse</summary>

Il échantillonne les accès mémoire et compte les **HITM** (*Hit Modified*) : une ligne modifiée par un cœur puis demandée par un autre, ce qui signale un partage d'écriture (false ou true sharing). Le rapport `--stdio` donne l'adresse, le symbole et les CPU concernés. Prudence : un échantillonnage trop faible donne un rapport vide qui ne prouve rien, les événements de cohérence ne sont pas supportés partout (VM, vieux CPU), et il faut vérifier que les threads tournent réellement en parallèle sur des cœurs distincts et que le coût observé est bien dans le chemin critique.

</details>

---

## ✅ Synthèse

- **64 octets** est l'unité de travail du cache : aligne, sépare le chaud du froid, évite le partage d'écriture.
- La hiérarchie L1 (4 à 6 cycles) → L2 (12 à 18) → L3 (40 à 80) → DRAM (80 à 130 ns locale, 130 à 250 ns distante) explique pourquoi un miss DRAM coûte environ **100 fois** un accès L1.
- Les **conflits d'ensemble** peuvent surgir bien avant que le cache soit plein : attention aux pas de puissance de deux et à la taille réelle (nombre de voies, alignement).
- La **localité temporelle et spatiale** bat souvent les structures à pointeurs et les algorithmes asymptotiquement meilleurs : tableaux contigus, indices compacts, AoS ou SoA choisi selon le motif d'accès.
- **False sharing** : deux variables différentes dans la même ligne, deux cœurs qui écrivent → ping-pong. On le détecte avec `perf c2c` (`HITM`) et on le corrige par `alignas(64)`, le padding ou un découpage par cœur. Le **true sharing** est un partage réel, à réduire par découpage ou passage de messages.
- Le **prefetch** logiciel et les **stores non temporels** sont des outils spécifiques, à mesurer : distance calculée, alignement, `sfence`, jamais de remplacement d'une bonne structure de données.
- Mesure toujours en **ratios** (`L1 misses / L1 loads`, `LLC misses / L1 misses`), croise avec `dTLB-load-misses` et la latence réelle, et compare des runs **alternés** sur la même machine.
- Le TP 2 se réussit quand tu as reproduit le false sharing, l'as corrigé, constaté l'effet avec `perf`, expliqué les paliers de cache et l'échec du prefetch matériel sur un parcours aléatoire.
