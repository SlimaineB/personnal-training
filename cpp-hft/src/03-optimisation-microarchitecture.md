# Module 3 — Optimisation, compilateur et microarchitecture

> **Objectifs**
>
> - Comprendre ce que fait réellement le compilateur avec `-O2`, `-O3`, LTO, PGO et l'inlining.
> - Identifier les coûts de branchement, d'indirection, de virtual dispatch et d'aliasing.
> - Concevoir des structures et boucles vectorisables, et utiliser SIMD avec discernement.
> - Lire un désassemblage et relier les optimisations aux compteurs matériels.
> - Mesurer un gain sans tomber dans les pièges du microbenchmark.

**Durée** : 4 h · **Prérequis** : modules 1 et 2 · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

Optimiser en C/C++ consiste rarement à « remplacer `i++` par `++i` ». Les gains significatifs viennent de la réduction du travail, de la suppression des allocations et des copies, de l'amélioration de la localité, de la prédictibilité des branches et de l'exploitation du parallélisme matériel (ILP, SIMD). Le compilateur fait une grande partie du travail, mais seulement s'il peut prouver que les transformations sont légales : comportement indéfini, aliasing, exceptions, appels externes et effets de bord limitent son champ d'action.

La **loi d'Amdahl** et le **goulot d'étranglement** rappellent qu'optimiser une fonction qui représente 2 % du temps ne change presque rien. On mesure d'abord le profil d'exécution et la latence de bout en bout, puis on optimise le chemin critique. En HFT, on privilégie aussi la **latence de queue** : une optimisation qui réduit la médiane mais augmente les défauts de page ou les contentions de verrou peut dégrader la queue.

## 3.1 Ce que fait le compilateur

À `-O2`, GCC et Clang suppriment le code mort, propagent les constantes, enregistrent les variables, déroulent certaines boucles et suppriment les allocations inutiles. `-O3` ajoute davantage de vectorisation et d'inlining. `-flto` permet l'optimisation entre unités de compilation ; `-fprofile-generate`/`-fprofile-use` (PGO) utilise des profils d'exécution pour guider les décisions d'inlining et de layout.

```cpp
#include <cstdint>
#include <iostream>

__attribute__((noinline)) std::int64_t traiter(const std::int64_t* data, std::size_t n) {
    std::int64_t total = 0;
    for (std::size_t i = 0; i < n; ++i) {
        total += data[i] * 3;
    }
    return total;
}

int main() {
    constexpr std::size_t n = 1024;
    std::int64_t data[n];
    for (std::size_t i = 0; i < n; ++i) data[i] = static_cast<std::int64_t>(i);
    std::cout << traiter(data, n) << "\n";
    return 0;
}
```

Avec `-O3 -march=native`, la boucle peut être vectorisée en AVX2/AVX-512. Vérifiez avec `objdump -d -M intel build/app | grep -A20 '<.*traiter'` ou sur Compiler Explorer. Pour un profil réaliste, compilez une version avec `-fprofile-generate`, exécutez une charge représentative, puis reconstruisez avec `-fprofile-use`.

**Piège** : ne mesurez jamais une optimisation sans vérifier que le compilateur n'a pas supprimé le travail. Un résultat non utilisé, une écriture dans une variable locale non lue, ou une boucle sans effet observable peut être éliminée. Utilisez `volatile` uniquement pour empêcher la disparition dans un benchmark, ou mieux, imprimez/accumulez un résultat et comparez-le.

## 3.2 Branches, prédiction et code sans branche

Le prédicteur de branche est efficace pour les motifs réguliers et coûteux quand le résultat est aléatoire (un saut mal prédit peut coûter 15 à 30 cycles). En HFT, les messages de marché ont souvent des motifs très prévisibles (beaucoup de mises à jour de prix), mais les conditions de risque ou de filtrage peuvent être imprévisibles.

```cpp
#include <cstdint>
#include <iostream>
#include <vector>

static std::uint32_t filtrer_branche(const std::vector<std::uint32_t>& valeurs) {
    std::uint32_t total = 0;
    for (auto v : valeurs) {
        if (v > 100) total += v;
    }
    return total;
}

static std::uint32_t filtrer_sans_branche(const std::vector<std::uint32_t>& valeurs) {
    std::uint32_t total = 0;
    for (auto v : valeurs) {
        const std::uint32_t masque = static_cast<std::uint32_t>(-(v > 100));
        total += v & masque;
    }
    return total;
}

int main() {
    std::vector<std::uint32_t> v{50, 150, 20, 300, 80};
    std::cout << filtrer_branche(v) << " " << filtrer_sans_branche(v) << "\n";
    return 0;
}
```

Le code sans branche n'est pas toujours plus rapide : il calcule toujours les deux côtés et peut être moins lisible. Mesurez sur des distributions représentatives. Utilisez `__builtin_expect` uniquement après avoir observé un profil, et vérifiez que le prédicteur matériel ne fait pas déjà mieux. Pour les hot paths, `[[likely]]`/`[[unlikely]]` (C++20) documente l'intention mais reste un indice.

## 3.3 Indirections, virtual et dispatch statique

Un appel virtuel ajoute un chargement de vtable, une branche indirecte et empêche souvent l'inlining. Sur un chemin critique, préférez :

- des **templates** et politiques de compilation pour les composants connus à la compilation ;
- des **variantes fermées** (`std::variant` ou `enum` + `switch`) quand l'ensemble des types est petit ;
- des **tables de fonctions** uniquement si l'ensemble est petit et si l'indirection est mesurée ;
- des **pointeurs de fonction** mis en cache en dehors de la boucle.

```cpp
#include <cstdint>
#include <iostream>

struct PolitiqueA {
    std::int64_t calcul(std::int64_t x) const { return x * 2; }
};
struct PolitiqueB {
    std::int64_t calcul(std::int64_t x) const { return x * 3 + 1; }
};

template <typename Politique>
std::int64_t appliquer(const Politique& p, std::int64_t x) {
    return p.calcul(x);
}

int main() {
    PolitiqueA a;
    PolitiqueB b;
    std::cout << appliquer(a, 10) << " " << appliquer(b, 10) << "\n";
    return 0;
}
```

Le dispatch statique supprime l'indirection mais augmente le nombre d'instanciations. Vérifiez la taille du binaire et le temps de compilation ; pour un composant configurable au démarrage (stratégie, codec), une seule indirection hors boucle ou un `switch` par message peut suffire.

## 3.4 SIMD et vectorisation

Le SIMD traite plusieurs données en une instruction (SSE, AVX2, AVX-512, NEON). Le compilateur auto-vectorise les boucles simples quand il peut prouver l'absence d'aliasing et de dépendances. Vous pouvez aider avec `std::assume_aligned`, `restrict` (C) / `__restrict` (extension), des boucles à bornes connues et des types contigus.

```cpp
#include <cstdint>
#include <iostream>
#include <vector>

static void multiplier(std::int32_t* __restrict out,
                       const std::int32_t* __restrict in,
                       std::size_t n, std::int32_t facteur) {
    for (std::size_t i = 0; i < n; ++i) {
        out[i] = in[i] * facteur;
    }
}

int main() {
    std::vector<std::int32_t> in(1024, 7), out(1024);
    multiplier(out.data(), in.data(), in.size(), 3);
    std::cout << out.back() << "\n";
    return 0;
}
```

Avec `-O3 -march=x86-64-v3`, cette boucle peut utiliser AVX2. Pour écrire des intrinsics explicites, isolez-les derrière une fonction et une détection de support (`__builtin_cpu_supports("avx2")`) ou une compilation séparée par architecture. N'utilisez AVX-512 que si vous avez vérifié la fréquence, le downclocking et la disponibilité sur votre parc.

```cpp
#include <immintrin.h>
#include <cstdint>
#include <iostream>

__attribute__((target("avx2")))
static std::int32_t somme_avx2(const std::int32_t* p, std::size_t n) {
#if defined(__AVX2__)
    __m256i acc = _mm256_setzero_si256();
    std::size_t i = 0;
    for (; i + 8 <= n; i += 8) {
        acc = _mm256_add_epi32(acc, _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p + i)));
    }
    alignas(32) std::int32_t tmp[8];
    _mm256_store_si256(reinterpret_cast<__m256i*>(tmp), acc);
    std::int32_t total = 0;
    for (int j = 0; j < 8; ++j) total += tmp[j];
    for (; i < n; ++i) total += p[i];
    return total;
#else
    std::int32_t total = 0;
    for (std::size_t i = 0; i < n; ++i) total += p[i];
    return total;
#endif
}

int main() {
    std::int32_t data[16];
    for (int i = 0; i < 16; ++i) data[i] = i;
    std::cout << somme_avx2(data, 16) << "\n";
    return 0;
}
```

La fonction utilise `target("avx2")` et un fallback si la macro n'est pas définie ; en pratique, compilez avec `-mavx2` pour tester ou fournissez une unité de compilation dédiée. Ne mélangez pas intrinsics et accès non alignés sans vérifier les contraintes d'alignement (`loadu` accepte les accès non alignés, `load_si256` exige 32 octets).

## 3.5 Boucles, cache et désassemblage

Avant de vectoriser, réduisez les accès mémoire : parcourez les données séquentiellement, bloquez les boucles (tiling) pour rester dans le cache, évitez les dépendances de données et les écritures dans des tableaux lointains. Le **prefetch** logiciel (`__builtin_prefetch`) peut masquer une latence quand l'adresse future est connue d'avance, mais il peut aussi polluer le cache ou coûter des instructions inutiles. Mesurez.

`perf stat -e cycles,instructions,branches,branch-misses,cache-references,cache-misses` et `perf record -g` donnent une vue matérielle. Pour un microbenchmark, fixez le CPU (`taskset -c`), chauffez le cache et répétez. Un `perf stat` sur un programme de 1 ms est dominé par le démarrage ; mesurez une boucle de plusieurs centaines de milliers d'itérations et vérifiez la fréquence réelle.

## 3.6 TP 3 — Microbenchmark d'un parseur et d'un matching

**Objectif** : comparer plusieurs implémentations d'une opération simple sur des messages d'ordres et expliquer les écarts avec le désassemblage et `perf`.

**Étapes** :

1. Définissez un message `OrderMsg` compact (`uint64_t id`, `int64_t price`, `uint32_t qty`, `uint8_t side`) et générez un tableau de 1 000 000 de messages avec une distribution réaliste (10 % de messages invalides, prix aléatoires).
2. Implémentez trois variantes de traitement : (a) boucle naïve avec branches et validation par message ; (b) version avec champs séparés/SoA et branches minimisées ; (c) version avec boucle vectorisable ou `switch` sans branche.
3. Écrivez un harnais de benchmark qui mesure p50, p99 et le temps total sur 20 répétitions, avec échauffement, `taskset -c`, et somme de contrôle pour empêcher l'élimination du travail.
4. Compilez en `-O2`, `-O3 -march=native` et avec PGO. Comparez les temps et inspectez le désassemblage des boucles chaudes.
5. Lancez `perf stat` sur les variantes et identifiez au moins deux compteurs qui expliquent l'écart (branches manquées, cycles, instructions, cache-misses).
6. Rédigez une conclusion : gain par variante, conditions de validité, risque de comportement indéfini et ce que vous refuseriez de mettre en production sans test.

**Critères de réussite** : mesure reproductible sur au moins trois runs, absence de travail éliminé, analyse honnête des limites du banc (fréquence, cache chaud, bruit), aucun UB détecté par ASan/UBSan.

## 3.7 Vérifiez votre compréhension

1. Pourquoi `-O3` peut-il révéler un bug qui ne se manifestait pas avec `-O0` ?
2. Quel est l'effet d'un appel virtuel dans une boucle chaude sur l'inlining et la prédiction ?
3. Pourquoi `restrict`/`__restrict` peut-il aider le compilateur, et quel contrat impose-t-il ?
4. Pourquoi une fonction intrinsics AVX2 doit-elle être testée sur le CPU cible et avec un fallback ?
5. Comment vérifier qu'une optimisation n'a pas simplement fait disparaître le travail mesuré ?

**Éléments de réponse**

1. Le compilateur exploite le comportement indéfini pour optimiser : un débordement signé, un accès hors borne ou un aliasing interdit peut produire un code différent. `-O0` masque parfois le bug.
2. Il empêche l'inlining, introduit une branche indirecte et charge la vtable ; la prédiction peut échouer si plusieurs types alternent. Le coût dépend du nombre de cibles et du contexte.
3. Il promet que deux pointeurs ne désignent pas la même zone mémoire ; si la promesse est violée, le code a un comportement indéfini. Il aide la vectorisation et la réorganisation des accès.
4. Certains CPU n'ont pas AVX2/AVX-512 ; exécuter l'instruction provoque `SIGILL`. Utilisez une détection de fonctionnalité et une implémentation de repli.
5. Stockez et imprimez une somme de contrôle, comparez avec une version non optimisée, désassemblez et vérifiez que la boucle est présente ; utilisez `volatile` ou des barrières uniquement dans le banc.
