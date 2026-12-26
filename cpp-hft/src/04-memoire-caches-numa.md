# Module 4 — Mémoire, caches, TLB et NUMA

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

## 4.6 TP 4 — False sharing, arène et placement NUMA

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
