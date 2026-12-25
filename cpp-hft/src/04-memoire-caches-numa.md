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
