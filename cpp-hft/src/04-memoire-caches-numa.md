# Module 4 : Mémoire, caches, TLB et NUMA

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le chapitre 5 a posé le layout ; celui-ci explique le **coût d'accès** et le **placement physique**. Un accès L1 coûte quelques cycles, L2 une dizaine, L3 quelques dizaines, la DRAM des centaines ; à cela s'ajoutent la traduction d'adresses par le TLB et, sur les serveurs multi-sockets, la distance entre le cœur et le nœud mémoire. Ces coûts sont la principale source de variance d'un moteur à faible latence, et ils sont invisibles dans le code C++ si l'on ne mesure pas.

## 2. L'intuition

> **À retenir** : les caches, le TLB et la topologie NUMA dominent la latence réelle. Séparez les données chaudes, alignez les objets contentieux sur 64 octets, pré-touchez les pages dans le thread et sur le nœud qui les utiliseront, et documentez la topologie de chaque mesure. Une allocation bien placée vaut souvent mieux qu'une optimisation d'instruction.

## 3. La construction mentale

![Carte du chapitre : Module 4 : Mémoire, caches, TLB et NUMA](assets/parcours/04-memoire-caches-numa.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **La hiérarchie mémoire et ses ordres de grandeur**
- **Alignement, false sharing et compteurs par cœur**
- **Arènes, huge pages, mlock et pré-touch**
- **NUMA et first-touch**

## 4. Le mécanisme réel

<!-- CONCEPT:caches-cpu -->

<!-- CONCEPT:numa -->

### La hiérarchie mémoire et ses ordres de grandeur

Chaque cœur possède ses caches L1 (données et instructions) et L2 ; le L3 ou LLC est partagé. Un cache ne transfère pas un octet mais une **ligne de cache**, généralement 64 octets sur x86 : lire un entier charge les 63 octets voisins. C'est pourquoi la localité spatiale est reine : parcourir un tableau contigu est bien plus rapide que suivre des pointeurs épars, même pour le même nombre d'éléments. Les caches sont maintenus cohérents entre cœurs par un protocole qui invalide ou transfère les lignes lors d'une écriture.

| Élément | Ordre de grandeur | Remarque |
|---|---|---|
| L1 données | 4 à 6 cycles | 32 à 64 Ko par cœur |
| L2 | 12 à 18 cycles | 0,5 à 2 Mo par cœur |
| L3 / LLC | 40 à 80 cycles | partagé, dépend de la topologie |
| DRAM locale | 80 à 130 ns | plusieurs centaines de cycles |
| DRAM distante (NUMA) | 130 à 250 ns | selon interconnect et charge |
| Ligne de cache | 64 octets (x86) | unité de cohérence |
| Page standard | 4 Ko | 64 lignes de cache |
| Page géante | 2 Mo ou 1 Go | réduit les défauts de TLB |
| `malloc`/`free` | dizaines de ns à µs | verrous, fragmentation, cache |
| Défaut de page | µs à ms | dépend du type et du disque/swap |

À cette hiérarchie s'ajoute la **traduction d'adresses** : le CPU traduit chaque adresse virtuelle en adresse physique via les tables de pages, mises en cache dans le **TLB** (*Translation Lookaside Buffer*). Avec des pages de 4 Ko, un buffer de plusieurs gigaoctets multiplie les TLB misses et les parcours de tables (*page walks*), coûteux. Les pages géantes (2 Mo, 1 Go) réduisent ce coût mais introduisent leurs propres pièges : fragmentation, compaction par `khugepaged`, allocation inégale sur NUMA. Le bon réflexe est de mesurer d'abord : `perf stat -e dTLB-load-misses,page-faults,cache-misses` et `/usr/bin/time -v` donnent des indices concrets avant toute optimisation.

Un buffer chaud de quelques kilo-octets tient dans L1/L2 ; un carnet de plusieurs mégaoctets déborde vers L3 et DRAM. Le travail d'optimisation consiste à garder les structures réellement utilisées à chaque message dans les niveaux rapides et à éviter de parcourir les structures froides. C'est la traduction matérielle de la séparation chaud/froid du chapitre 5.

### Alignement, false sharing et compteurs par cœur

Le **false sharing** (*fausse répartition*) survient quand deux variables indépendantes partagent la même ligne de cache de 64 octets et sont écrites par deux cœurs différents. Chaque écriture invalide la copie de l'autre cœur ; la ligne « ping-pongue » entre les caches et le temps par incrément grimpe, alors que les variables n'ont aucun rapport logique. C'est l'un des fléaux les plus fréquents des compteurs et des files de messages.

L'exemple canonique compare deux structures : `CompteursNonAlignes` place deux `std::atomic<uint64_t>` aux offsets 0 et 8, dans la même ligne ; `CompteursAlignes` utilise `struct alignas(64) Compteur { std::atomic<uint64_t> valeur{0}; };`, si bien que chaque compteur occupe sa propre ligne (offsets 0–63 et 64–127). Deux threads incrémentent chacun leur compteur 200 000 fois avec `fetch_add(1, relaxed)`. Les deux versions rendent la même somme, `400 000`, mais la version alignée évite les invalidations croisées et peut être plusieurs fois plus rapide selon le matériel et l'épinglage. Le point clé est le diagnostic : si le temps par incrément augmente avec le nombre de threads alors que les compteurs sont indépendants, suspectez le false sharing. `perf c2c` visualise les accès cache-to-cache (`HITM`) et confirme l'hypothèse.

Pour une file SPSC, placez aussi `head` et `tail` sur des lignes séparées si le producteur et le consommateur les écrivent chacun de leur côté ; sinon ils se disputent la même ligne et la file ralentit. Pour un compteur par cœur ou par thread, `alignas(64)` est la parade. Attention au gaspillage : n'alignez que les structures réellement contentieuses, pas tous les objets d'un tableau chaud. `alignas(64)` sur un type de 8 octets multiplie sa taille par huit ; c'est acceptable pour 4 compteurs, pas pour un million d'entrées.

### Arènes, huge pages, mlock et pré-touch

Une arène de production complète les principes du chapitre 5 par une taille fixe et bornée (toute demande supérieure échoue proprement), un alignement systématique, un suivi d'occupation avec seuil d'alerte, une destruction explicite des types non triviaux et une **initialisation préalable**. Un pool stocke des blocs de taille fixe et rend un pointeur ou `nullptr` quand il est vide ; un pool intrusif range la liste libre dans les blocs libres et évite jusqu'au tableau de pointeurs. Dans tous les cas, le pool n'est pas thread-safe par défaut : un pool par thread est le motif le plus simple.

La démarche de mesure précède l'optimisation : `perf stat -e dTLB-load-misses,page-faults,cache-misses` sur un parcours de buffer donne une première idée ; `/usr/bin/time -v` affiche le nombre de défauts de page majeurs et mineurs ; `numactl -H` et `lscpu -e` donnent la topologie ; `numastat -p <pid>` montre où sont réellement les pages d'un processus. Un buffer de 64 Mo représente 16 384 pages de 4 Ko : sans pages géantes, chaque parcours peut multiplier les défauts de TLB ; avec des pages de 2 Mo, il ne reste que 32 pages à traduire. Le coût d'un TLB miss n'est pas visible dans le code C++ : il apparaît dans les compteurs et dans la latence de queue.

Réserver de la mémoire avec `malloc` ou `aligned_alloc` ne crée pas immédiatement les pages physiques : elles sont attribuées au premier accès, ce qui provoque un **défaut de page** de plusieurs microsecondes, voire davantage selon la pression mémoire. Le **pré-touch** consiste à écrire un octet par page au démarrage pour payer ces défauts hors du chemin critique. Exemple : un buffer de 2 Mo pré-touché par pas de 4 096 octets génère 512 défauts de page au démarrage, puis plus aucun pendant la session. Un `std::aligned_alloc(2 * 1024 * 1024, taille)` exige que la taille soit un multiple de l'alignement ; on vérifie toujours le retour et on affiche l'erreur avec `perror` en cas d'échec de `madvise` ou `mlock`.

Trois stratégies de pages se complètent :

1. **THP** (*Transparent Huge Pages*) : `madvise(MADV_HUGEPAGE)` ou réglage système. Simple, mais `khugepaged` et la compaction peuvent introduire des pics de latence.
2. **HugeTLB explicite** : `mmap` avec `MAP_HUGETLB` ou hugetlbfs. Plus déterministe, mais nécessite de réserver un pool de pages au démarrage et de le dimensionner.
3. **Pages standard + `mlock`** : simple, empêche l'expulsion vers le swap, mais les TLB misses restent nombreux sur les gros buffers. `mlock` échoue souvent sans privilèges ou au-delà de `RLIMIT_MEMLOCK` ; gérez l'échec explicitement.

Le pré-touch doit être fait par le thread qui utilisera la mémoire sur le bon nœud NUMA (section suivante), et non par un thread principal avant la création des workers. Un `mlock` réussi n'est pas une garantie de latence stable : il évite le swap, pas la compaction ni les TLB misses.

### NUMA et first-touch

Sur un serveur multi-socket, la mémoire est **NUMA** (*Non-Uniform Memory Access*) : chaque socket a ses contrôleurs mémoire et un cœur accède plus vite à la mémoire de son socket qu'à celle du socket distant. La distance relative est visible avec `numactl -H`, qui affiche les nœuds, leurs CPU et les distances (10 pour local, 20 ou plus pour distant selon la topologie). `lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE` associe chaque CPU logique à son cœur physique, son socket et son nœud ; il permet d'épingler deux threads sur des cœurs **physiques** distincts plutôt que sur deux hyperthreads du même cœur.

Le placement réel d'une page est décidé au **first-touch** : la page physique est attribuée sur le nœud du thread qui la touche en premier, sous la politique par défaut. Un buffer alloué et zéro-initialisé dans le thread principal avant le démarrage des workers est donc déjà attaché au nœud du thread principal ; le « réallouer sur le nœud 1 » après coup ne suffit pas si les pages ont déjà été touchées. Pour un thread épinglé sur le nœud 1, allouez et initialisez ses buffers depuis ce thread, ou utilisez `numa_alloc_onnode`/`mbind` avec `MPOL_BIND` avant le premier accès. `numactl --cpunodebind=1 --membind=1 ./hft_demo` exécute le programme sur les cœurs et la mémoire du nœud 1 ; `numastat -p <pid>` et `/proc/<pid>/numa_maps` montrent la répartition réelle des pages.

```text
numactl -H
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
numactl --cpunodebind=1 --membind=1 ./hft_demo
numastat -p <pid>
```

Le piège symétrique est de croire que `numactl --interleave` ou une répartition uniforme est toujours meilleure : l'entrelacement répartit les pages mais dégrade la localité des buffers chauds. À l'inverse, tout forcer sur un nœud surcharge son contrôleur mémoire et son LLC. Mesurez la latence locale et distante, puis choisissez par buffer : les structures chaudes près de leur thread, les données partagées selon leur motif d'accès. Un rapport de mesure doit mentionner la topologie, le placement et le pré-touch, sinon les chiffres ne sont pas reproductibles.

## 5. L'application

**Objectifs du chapitre**

- Relier temps d'accès, lignes de cache, TLB et topologie NUMA aux performances d'un moteur HFT.
- Détecter et corriger la fausse répartition (*false sharing*) avec alignement et padding.
- Choisir entre allocation standard, arène, pool, huge pages et mémoire verrouillée.
- Comprendre first-touch, politiques NUMA et défauts de page sur le chemin critique.
- Mettre en place une méthodologie de mesure mémoire reproductible.

**Mise en pratique guidée**

- **4.6 TP 4 : False sharing, arène et placement NUMA** — démontrer expérimentalement l'effet de la fausse répartition et d'une allocation localisée.

## 6. La vérification

1. Pourquoi deux variables non liées peuvent-elles ralentir deux threads si elles sont adjacentes en mémoire ?
2. Quelle est la différence entre `mlock` et les huge pages ?
3. Pourquoi les TLB misses augmentent-ils avec un accès aléatoire sur 1 Go ?
4. Pourquoi le first-touch détermine-t-il le placement NUMA ?
5. Pourquoi `madvise(MADV_HUGEPAGE)` peut-il dégrader la queue de latence ?

<details>
<summary>Réponses</summary>

1. Elles partagent une ligne de cache ; chaque écriture exclusive invalide la copie de l'autre cœur et force un transfert de ligne.
2. `mlock` empêche l'expulsion vers le swap mais ne change pas la taille des pages ; les huge pages augmentent la taille de page pour réduire les TLB misses.
3. Le TLB a une portée limitée ; un accès aléatoire sur un très grand volume change souvent de page et fait échouer le TLB.
4. La page physique est allouée lors du premier accès et placée sur le nœud du CPU qui effectue cet accès (selon la politique en vigueur).
5. La compaction et `khugepaged` peuvent s'exécuter en arrière-plan et bloquer brièvement des threads ; l'allocation initiale peut aussi être plus coûteuse.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Relier temps d'accès, lignes de cache, TLB et topologie NUMA aux performances d'un moteur HFT.
> - Détecter et corriger la fausse répartition (*false sharing*) avec alignement et padding.
> - Choisir entre allocation standard, arène, pool, huge pages et mémoire verrouillée.
> - Comprendre first-touch, politiques NUMA et défauts de page sur le chemin critique.
> - Mettre en place une méthodologie de mesure mémoire reproductible.

**Durée** : 4 h · **Prérequis** : modules 1 à 3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

**Prérequis et vocabulaire.** Il faut avoir lu les modules 1 à 3 et savoir lire `std::atomic`, les pointeurs et les structures. Vocabulaire : *hiérarchie mémoire* (registres, L1, L2, L3/LLC, DRAM), *ligne de cache* (unité de transfert, souvent 64 octets sur x86), *cohérence de cache* (protocole qui maintient les copies cohérentes entre cœurs), *fausse répartition* (*false sharing* : deux variables indépendantes partageant une ligne et écrites par des cœurs différents), *TLB* (*Translation Lookaside Buffer*, cache des traductions d'adresses virtuelles), *page* (bloc de 4 Ko en général), *huge page* (page de 2 Mo ou 1 Go), *NUMA* (*Non-Uniform Memory Access*, latence différente selon le nœud mémoire), *first-touch* (la page physique est attribuée au premier accès), *pré-touch* (forcer les défauts de page au démarrage), *`mlock`* (empêcher l'expulsion d'une page vers le swap) et *arène/pool* (allocation par blocs pré-réservés). Le module 2 a posé le layout ; ici on étudie le **coût d'accès** et le **placement physique**.

Chaque accès mémoire passe par une hiérarchie de caches de plus en plus grands et lents : registres, L1, L2, L3/LLC, puis DRAM. Un cache ne transfère pas un octet isolé mais une **ligne de cache** (souvent 64 octets sur x86). Deux variables indépendantes situées sur la même ligne sont donc liées par le protocole de cohérence : si deux cœurs écrivent chacune la sienne, la ligne « ping-pongue » entre les caches. C'est le **false sharing**, un des fléaux les plus fréquents des compteurs et des files de messages.

À cette hiérarchie s'ajoute la **traduction d'adresses** : le CPU traduit chaque adresse virtuelle en adresse physique via les tables de pages et leur cache, le TLB. Avec des pages de 4 Ko, un buffer de plusieurs gigaoctets provoque de nombreux TLB misses et des *page walks* coûteux. Les pages géantes (2 Mo, 1 Go) réduisent ce coût mais introduisent leurs propres pièges (fragmentation, compaction, `khugepaged`, allocation inégale sur NUMA).

Enfin, sur un serveur multi-socket, la mémoire est **NUMA** : un cœur accède plus vite à la mémoire de son socket qu'à celle du socket distant. Le placement réel d'une page est décidé au premier accès (**first-touch**) ou par une politique explicite (`mbind`, `set_mempolicy`, `numactl`). Un buffer alloué sur le nœud 0 puis utilisé par un thread du nœud 1 paie une latence supplémentaire à chaque accès, sans aucun signe visible dans le code C++.

## 4.1 Comprendre les tailles et les coûts

Les ordres de grandeur aident à choisir un levier, mais mesurent toujours :

| Élément | Ordre de grandeur | Remarque |
|---|---|---|
| L1 data | 4 à 6 cycles | 32 à 64 Ko par cœur |
| L2 | 12 à 18 cycles | 0,5 à 2 Mo par cœur |
| L3 / LLC | 40 à 80 cycles | partagée, dépend de la topologie |
| DRAM locale | 80 à 130 ns | plusieurs centaines de cycles |
| DRAM distante NUMA | 130 à 250 ns | selon interconnect et charge |
| Ligne de cache | 64 octets (x86) | unité de cohérence |
| Page standard | 4 Ko | 64 lignes de cache |
| Page géante | 2 Mo / 1 Go | réduit les TLB misses |
| `malloc`/`free` | dizaines de ns à µs | verrous, fragmentation, cache |
| Défaut de page | µs à ms | dépend du type et du disque/swap |

Un petit buffer chaud (quelques Ko) tient dans L1/L2 ; un carnet de plusieurs Mo déborde vers L3/DRAM. Le travail d'optimisation consiste à garder les structures réellement utilisées à chaque message dans les niveaux rapides et à éviter de parcourir des structures froides.

## 4.2 Alignement, padding et false sharing

Pour un compteur par cœur, alignez chaque compteur sur une ligne de cache (ou séparez-les de 64 octets). Sans padding, deux `std::atomic<uint64_t>` peuvent partager la même ligne et provoquer des invalidations inutiles.

```cpp
#include <atomic>
#include <cstdint>
#include <iostream>
#include <thread>
#include <vector>

struct CompteurNonAligne {
    std::atomic<std::uint64_t> valeur{0};
};

struct CompteursNonAlignes {
    CompteurNonAligne a;
    CompteurNonAligne b;
};

struct alignas(64) CompteurAligne {
    std::atomic<std::uint64_t> valeur{0};
};

struct CompteursAlignes {
    CompteurAligne a;
    CompteurAligne b;
};

template <typename Compteurs>
static std::uint64_t mesurer(Compteurs& c, int iterations) {
    std::thread t1([&] {
        for (int i = 0; i < iterations; ++i) {
            c.a.valeur.fetch_add(1, std::memory_order_relaxed);
        }
    });
    std::thread t2([&] {
        for (int i = 0; i < iterations; ++i) {
            c.b.valeur.fetch_add(1, std::memory_order_relaxed);
        }
    });
    t1.join();
    t2.join();
    return c.a.valeur.load() + c.b.valeur.load();
}

int main() {
    CompteursNonAlignes na;
    CompteursAlignes al;
    constexpr int n = 200000;
    std::cout << mesurer(na, n) << " " << mesurer(al, n) << "\n";
    return 0;
}
```

**Lecture guidée.** `CompteurNonAligne` contient un seul `std::atomic<std::uint64_t> valeur{0}` ; l'initialiseur `{0}` valeur-initialise l'atomic à zéro. `CompteursNonAlignes` place `a` puis `b` côte à côte : `a` occupe les offsets 0 à 7 et `b` les offsets 8 à 15, dans la **même** ligne de cache de 64 octets. `CompteurAligne` avec `struct alignas(64)` force l'alignement de chaque instance sur 64 octets et sa taille à 64 ; dans `CompteursAlignes`, `a` occupe 0–63 et `b` 64–127, donc deux lignes distinctes. `template <typename Compteurs> static std::uint64_t mesurer(Compteurs& c, int iterations)` est une fonction template qui accepte les deux types : `c` est une référence, capturée par `[&]` dans les lambdas. Chaque thread incrémente **son** compteur (`c.a` pour `t1`, `c.b` pour `t2`) avec `fetch_add(1, relaxed)` en boucle ; `t1.join()` et `t2.join()` attendent la fin avant de lire les résultats. Les deux versions rendent la même valeur (`2 × 200000 = 400000`), mais la version alignée évite les invalidations croisées : le temps mesuré diminue, parfois d'un facteur plusieurs, selon le matériel et l'épinglage des threads. Le programme affiche :

```text
400000 400000
```

Les deux structures exposent la même interface `a.valeur` et `b.valeur`, ce qui permet de comparer les deux dispositions avec le même code de mesure. Le point important est le diagnostic : si le temps par incrément augmente avec le nombre de threads alors que les compteurs sont indépendants, suspectez la fausse répartition. `perf c2c` permet de visualiser les accès `HITM` (cache-to-cache) et de confirmer.

Pour un anneau ou un objet partagé entre producteur et consommateur, placez les indices `head` et `tail` sur des lignes séparées si chacun est écrit par un thread différent. Attention : aligner sur 64 octets augmente la taille mémoire ; ne le faites que pour les structures réellement contended.

## 4.3 Arènes, pools et pré-allocation

Le module 2 a introduit l'arène. En production, complétez-la par :

- une **taille fixe et bornée** : toute demande supérieure retourne une erreur ;
- un **alignement** systématique (au moins `alignof(std::max_align_t)` ou 64 octets pour les buffers chauds) ;
- un **suivi de l'occupation** et un seuil d'alerte ;
- une **destruction explicite** des objets non triviaux ou une restriction aux types triviaux ;
- une **initialisation préalable** (pré-touch) pour éviter les défauts de page au premier message.

```cpp
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <new>
#include <vector>

class Pool {
public:
    Pool(std::size_t bloc_size, std::size_t count)
        : count_(count), memory_(std::malloc(bloc_size * count)), free_list_(count) {
        if (!memory_) throw std::bad_alloc();
        for (std::size_t i = 0; i < count; ++i) {
            free_list_[i] = static_cast<std::uint8_t*>(memory_) + i * bloc_size;
        }
    }
    ~Pool() { std::free(memory_); }
    void* acquire() {
        if (used_ == count_) return nullptr;
        return free_list_[used_++];
    }
    void reset() noexcept { used_ = 0; }
private:
    std::size_t count_;
    void* memory_;
    std::vector<void*> free_list_;
    std::size_t used_{0};
};
```

**Lecture guidée.** Le constructeur `Pool(std::size_t bloc_size, std::size_t count)` réserve `bloc_size * count` octets avec `std::malloc` et remplit `free_list_` (un `std::vector<void*>` de `count` entrées) d'adresses de blocs successifs : `static_cast<std::uint8_t*>(memory_) + i * bloc_size` fait de l'arithmétique **en octets** (car `std::uint8_t` a size 1), contrairement à une arithmétique sur `void*` qui n'est pas permise en C++. `used_` est l'indice du prochain bloc libre : `acquire()` rend `nullptr` quand `used_ == count_`, sinon `free_list_[used_++]` et incrémente `used_`. `reset()` remet `used_` à zéro en O(1), sans libérer chaque bloc : le propriétaire doit avoir fini d'utiliser les blocs ou avoir appelé leurs destructeurs si nécessaire. Le destructeur `~Pool()` appelle `std::free(memory_)` et `free_list_` se détruit tout seul. Attention : `bloc_size` doit être un multiple de l'alignement requis par les types stockés, et ce pool n'est pas thread-safe (chaque thread doit avoir le sien ou une synchronisation explicite).

Ici `free_list_` alloue lui-même un vecteur dynamique ; dans une version zéro-allocation, stockez la liste libre dans les blocs libres eux-mêmes (intrusive free list) ou dans un tableau fixe pré-alloué. Pour les blocs de même taille, un pool intrusif est compact et O(1).

## 4.4 Huge pages, `mlock` et pré-touch

Activer les pages géantes réduit les TLB misses mais peut créer des pics si le noyau compacte ou alloue à la demande. Trois stratégies :

1. **THP** (`madvise(MADV_HUGEPAGE)` ou `/sys/kernel/mm/transparent_hugepage`) : simple, mais `khugepaged` et la compaction peuvent introduire de la latence.
2. **HugeTLB explicite** (`mmap` avec `MAP_HUGETLB` ou hugetlbfs) : plus déterministe, nécessite de réserver un pool de pages au démarrage et de dimensionner correctement.
3. **Pages standards + mlock** : simple, mais les TLB misses restent nombreux sur les gros buffers.

```cpp
#ifndef _GNU_SOURCE
#define _GNU_SOURCE
#endif
#include <sys/mman.h>
#include <cstddef>
#include <cstdlib>
#include <iostream>

int main() {
    constexpr std::size_t taille = 2 * 1024 * 1024; // 2 Mo, multiple de l'alignement
    void* p = std::aligned_alloc(2 * 1024 * 1024, taille);
    if (!p) return 1;
    if (madvise(p, taille, MADV_HUGEPAGE) != 0) {
        std::perror("madvise");
    }
    if (mlock(p, taille) != 0) {
        std::perror("mlock");
    }
    auto* octets = static_cast<volatile unsigned char*>(p);
    for (std::size_t i = 0; i < taille; i += 4096) {
        octets[i] = 1; // pre-touch: force le fault maintenant
    }
    std::cout << "pret\n";
    munlock(p, taille);
    std::free(p);
    return 0;
}
```

**Lecture guidée.** `#ifndef _GNU_SOURCE / #define _GNU_SOURCE / #endif` active les déclarations GNU (comme `madvise`) avant d'inclure les en-têtes ; cet ordre est obligatoire, définir la macro après `#include` est sans effet. `constexpr std::size_t taille = 2 * 1024 * 1024;` vaut 2 Mo. `std::aligned_alloc(2 * 1024 * 1024, taille)` réserve 2 Mo alignés sur 2 Mo ; le standard impose que la taille soit un multiple de l'alignement, ce qui est le cas ici. `if (!p) return 1;` gère l'échec (par exemple mémoire insuffisante). `madvise(p, taille, MADV_HUGEPAGE)` demande au noyau d'utiliser des pages transparentes géantes pour cette zone ; `mlock(p, taille)` demande de verrouiller les pages en RAM pour éviter qu'elles soient expulsées. Les deux rendent `-1` en cas d'échec et positionnent `errno` ; `std::perror("...")` affiche le message système correspondant. La boucle `for (std::size_t i = 0; i < taille; i += 4096) octets[i] = 1;` écrit un octet par page de 4 Ko : c'est le **pré-touch**, qui provoque les défauts de page maintenant plutôt qu'au premier message de marché. `octets` est un `volatile unsigned char*` pour que le compilateur ne supprime pas les écritures dans cette démonstration. À la fin, `munlock` puis `std::free` rendent la mémoire. Le programme n'affiche que `pret` si tout réussit ; sur un environnement sans permission `mlock`, il affiche `mlock: ...` sans planter, ce qui est le comportement attendu d'un diagnostic.

Dans le code réel, gérez `RLIMIT_MEMLOCK`, vérifiez que la taille est un multiple de l'alignement et testez le retour de `madvise`/`mlock`. Un `mlock` échoue souvent sans privilèges ou limite suffisante.

## 4.5 NUMA et first-touch

Sur Linux, identifiez la topologie avec `numactl -H`, `lscpu -e` et `lstopo`. Pour un thread épinglé sur le nœud 1, allouez et initialisez ses buffers depuis ce thread, ou utilisez `numa_alloc_onnode`/`mbind` avec `MPOL_BIND`. `numactl --interleave` répartit les pages mais peut dégrader la localité ; mesurez.

```text
numactl -H
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
numactl --cpunodebind=1 --membind=1 ./hft_demo
numastat -p <pid>
cat /proc/<pid>/numa_maps | head
```

**Lecture des commandes.** `numactl -H` affiche les nœuds, leurs CPU et les distances relatives (une distance plus grande signifie un accès plus lent). `lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE` associe chaque CPU logique à son cœur physique, son socket et son nœud NUMA : c'est ce qui permet d'épingler deux threads sur deux cœurs **physiques** distincts (pas deux hyperthreads du même cœur). `numactl --cpunodebind=1 --membind=1 ./hft_demo` exécute le programme sur les cœurs du nœud 1 et demande que ses allocations mémoire viennent du nœud 1 ; `numastat -p <pid>` montre la répartition réelle des pages du processus, et `/proc/<pid>/numa_maps` détaille chaque zone (nombre de pages sur chaque nœud, politiques). Ces commandes sont en lecture seule sauf `numactl` qui lance un processus : vérifiez la topologie avant d'interpréter une mesure.

**Piège** : un buffer alloué et zéro-initialisé dans le thread principal avant la création des threads est déjà attaché au nœud du thread principal. « Réallouer sur le nœud 1 » après coup ne suffit pas si les pages ont déjà été touchées. Allouez tard, dans le thread cible, ou utilisez `mbind`/`numa_tonode_memory` avant le premier accès.

## 4.6 TP 4 : False sharing, arène et placement NUMA

**Objectif** : démontrer expérimentalement l'effet de la fausse répartition et d'une allocation localisée.

1. Implémentez deux compteurs par thread : une version `struct { std::atomic<uint64_t> v; }` sans alignement et une version avec `alignas(64)`. Épinglez deux threads sur deux cœurs physiques distincts (`taskset` ou `pthread_setaffinity_np`) et comparez le temps de 10 millions d'incréments.
2. Utilisez `perf c2c` ou `perf stat` pour confirmer les transferts de cache.
3. Implémentez une arène de 64 Mo, pré-touchez toutes les pages au démarrage et mesurez le temps du premier accès avec et sans pré-touch (`/usr/bin/time -v` et compteur de défauts de page).
4. Sur une machine à deux nœuds NUMA si disponible, comparez un buffer alloué/touché sur le nœud 0 puis lu depuis un thread du nœud 1, avec la version allouée/touchée localement. Sinon, documentez les commandes et la démarche.
5. Rédigez un rapport avec les valeurs p50/p99, les limites (SMT, fréquence, charge, cache chaud) et une recommandation pour un serveur HFT.

**Critères de réussite** : le rapport distingue clairement le coût de l'alignement, du first-touch et du NUMA ; aucune conclusion ne repose sur un seul run ; les commandes sont reproductibles.

## 4.7 Vérifiez votre compréhension

1. Pourquoi deux variables non liées peuvent-elles ralentir deux threads si elles sont adjacentes en mémoire ?
2. Quelle est la différence entre `mlock` et les huge pages ?
3. Pourquoi les TLB misses augmentent-ils avec un accès aléatoire sur 1 Go ?
4. Pourquoi le first-touch détermine-t-il le placement NUMA ?
5. Pourquoi `madvise(MADV_HUGEPAGE)` peut-il dégrader la queue de latence ?

**Éléments de réponse**

1. Elles partagent une ligne de cache ; chaque écriture exclusive invalide la copie de l'autre cœur et force un transfert de ligne.
2. `mlock` empêche l'expulsion vers le swap mais ne change pas la taille des pages ; les huge pages augmentent la taille de page pour réduire les TLB misses.
3. Le TLB a une portée limitée ; un accès aléatoire sur un très grand volume change souvent de page et fait échouer le TLB.
4. La page physique est allouée lors du premier accès et placée sur le nœud du CPU qui effectue cet accès (selon la politique en vigueur).
5. La compaction et `khugepaged` peuvent s'exécuter en arrière-plan et bloquer brièvement des threads ; l'allocation initiale peut aussi être plus coûteuse.
<!-- DETAIL:FIN -->
