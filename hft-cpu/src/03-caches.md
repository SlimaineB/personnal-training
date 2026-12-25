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

## 3.5 TP 2 — Cache, alignement et false sharing

**Objectif** : mesurer l'effet du false sharing et le corriger, puis nettoyer un microbenchmark contaminé par le compilateur.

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
