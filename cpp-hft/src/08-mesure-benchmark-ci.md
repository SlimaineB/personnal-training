# Module 8 — Mesure, benchmark et performance en CI

> **Objectifs**
>
> - Mesurer des durées en nanosecondes avec la bonne horloge et le bon coût d'instrumentation.
> - Construire des histogrammes exploitables (p50, p99, p99.9, max) et éviter le coordinated omission.
> - Utiliser `perf`, les PMU, les flamegraphs et les compteurs matériels pour expliquer un résultat.
> - Écrire des microbenchmarks reproductibles avec Google Benchmark ou un harnais maison.
> - Intégrer des tests de performance en CI sans créer de faux positifs ni de dette de build.

**Durée** : 3 h · **Prérequis** : modules 1 à 5 · **Lié aux TP 1, 3 et 5.**

## 8.0 Comprendre les concepts

Un benchmark C/C++ mesure souvent le mauvais objet : le temps de démarrage, le coût de l'horloge, l'effet du cache chaud, la fréquence turbo, le bruit du voisin, ou un travail supprimé par le compilateur. Un résultat n'est utile que si l'on sait **ce qui est mesuré**, **dans quelles conditions**, **avec quel coût d'instrumentation** et **avec quel biais**.

En HFT, la distribution compte plus que la moyenne. Un système qui traite 99 % des messages en 2 µs mais dont le p99.9 est à 2 ms n'est pas « presque bon » : les queues correspondent souvent aux moments où le marché bouge. Le benchmark doit donc produire une distribution, documenter le nombre d'échantillons et la durée, et distinguer latence de service, latence d'attente et latence de bout en bout.

Le **coordinated omission** survient quand un générateur en boucle fermée attend la réponse avant d'envoyer l'événement suivant : une pause de 10 ms fait « disparaître » les événements qui auraient dû arriver pendant la pause. Pour le détecter, comparez une boucle ouverte (échéances planifiées) et une boucle fermée, et enregistrez l'heure prévue et l'heure réelle.

## 8.1 Horloges et coût de l'instrumentation

Utilisez `std::chrono::steady_clock` ou `clock_gettime(CLOCK_MONOTONIC_RAW)` pour des durées portables ; sur x86, `rdtsc`/`rdtscp` donnent des cycles, à condition de connaître la fréquence TSC et de gérer le réordonnancement. Évitez `gettimeofday` pour des durées (il peut reculer). Le coût d'un appel `clock_gettime` via vDSO est de quelques dizaines de nanosecondes ; pour des fonctions de quelques centaines de nanosecondes, l'instrumentation peut dominer.

```cpp
#include <chrono>
#include <cstdint>
#include <iostream>
#include <vector>
#include <algorithm>

using Clock = std::chrono::steady_clock;

static std::uint64_t maintenant_ns() {
    return std::chrono::duration_cast<std::chrono::nanoseconds>(
        Clock::now().time_since_epoch()).count();
}

int main() {
    constexpr int n = 1000000;
    std::vector<std::uint64_t> latences;
    latences.reserve(n);
    volatile std::uint64_t somme = 0;
    for (int i = 0; i < n; ++i) {
        const auto debut = maintenant_ns();
        somme += static_cast<std::uint64_t>(i);
        const auto fin = maintenant_ns();
        if (i >= 10000) latences.push_back(fin - debut); // warm-up ignore
    }
    std::sort(latences.begin(), latences.end());
    auto p = [&](double q) {
        return latences[static_cast<std::size_t>(q * static_cast<double>(latences.size() - 1))];
    };
    std::cout << "n=" << latences.size() << " p50=" << p(0.50)
              << " p99=" << p(0.99) << " p99.9=" << p(0.999)
              << " max=" << latences.back() << " ns\n";
    return 0;
}
```

Ce code mesure surtout le coût de l'horloge et de la boucle ; c'est volontaire pour illustrer le piège. Pour mesurer une fonction réelle, sortez l'horloge de la boucle si possible, mesurez un lot de K itérations et divisez, ou utilisez un compteur matériel. Vérifiez toujours que le compilateur n'a pas supprimé l'opération mesurée.

## 8.2 Histogrammes et percentiles

Pour 10 millions de mesures, un `std::vector<uint64_t>` prend 80 Mo et un tri coûte cher. Un **histogramme logarithmique** (ou à buckets fixes) permet de stocker la distribution en quelques centaines de cases, avec une précision relative bornée. Pour des percentiles exacts, triez un échantillon ou utilisez un algorithme de sélection ; pour un service en production, un histogramme par thread agrégé hors hot path est souvent le bon compromis.

Définissez précisément le percentile : « plus petite valeur telle que p % des observations soient ≤ » ou interpolation. Publiez le nombre d'échantillons, la période, la charge et les seuils. Un p99.9 sur 1 000 mesures est le maximum ou presque : il n'est pas stable. Pour un p99.9 raisonnable, visez au moins plusieurs dizaines de milliers d'observations ; pour p99.99, des centaines de milliers.

## 8.3 Profilage avec `perf` et les PMU

`perf stat` agrège des compteurs matériels ; `perf record -g` échantillonne les piles d'appels ; `perf report` et les flamegraphs montrent où le temps est passé. Les compteurs utiles :

- `cycles`, `instructions`, `branches`, `branch-misses` ;
- `cache-references`, `cache-misses`, `LLC-load-misses` ;
- `dTLB-load-misses`, `page-faults` ;
- `context-switches`, `cpu-migrations`.

```text
perf stat -e cycles,instructions,branches,branch-misses,cache-misses,page-faults ./build/hft_demo
perf record -F 999 -g -- ./build/hft_demo
perf report --stdio
perf c2c record -- ./build/hft_demo
perf c2c report --stdio
```

Un profil `perf` sur un programme trop court mesure le démarrage ; lancez une charge représentative ou une boucle de plusieurs secondes. Attention au **skid** et aux interruptions : un échantillonnage trop agressif modifie le comportement. En production, préférez les compteurs agrégés et un échantillonnage limité.

## 8.4 Écrire un microbenchmark reproductible

Un bon microbenchmark :

1. isole la fonction mesurée et empêche l'élimination du travail ;
2. chauffe le code, les données et les TLB avant de mesurer ;
3. épingle le thread et fixe ou mesure la fréquence ;
4. répète plusieurs runs et publie la variabilité ;
5. compare A/B en alternance pour annuler la dérive thermique ;
6. documente le CPU, le compilateur, les flags et la charge.

Google Benchmark fournit une infrastructure solide (`benchmark::DoNotOptimize`, `ClobberMemory`, répétitions, statistiques) ; le harnais ci-dessous est volontairement autonome pour illustrer les principes sans dépendance externe.

```cpp
#include <chrono>
#include <cstdint>
#include <iostream>
#include <vector>

using Clock = std::chrono::steady_clock;

static std::int64_t somme(const std::vector<std::int64_t>& data) {
    std::int64_t total = 0;
    for (auto v : data) total += v;
    return total;
}

int main() {
    volatile std::int64_t sink = 0;
    for (std::size_t taille : {std::size_t{1024}, std::size_t{65536}}) {
        std::vector<std::int64_t> data(taille, 3);
        for (int i = 0; i < 1000; ++i) sink = somme(data); // warm-up
        constexpr int repetitions = 10000;
        const auto debut = Clock::now();
        std::int64_t total = 0;
        for (int i = 0; i < repetitions; ++i) total += somme(data);
        sink = total;
        const auto fin = Clock::now();
        const auto ns = std::chrono::duration_cast<std::chrono::nanoseconds>(fin - debut).count();
        std::cout << "n=" << taille << " ns/appel="
                  << static_cast<double>(ns) / repetitions << "\n";
    }
    (void)sink;
    return 0;
}
```

Ne comparez pas deux variantes dans deux processus différents si vous pouvez les mesurer dans le même run ; les fréquences, l'état du cache et le bruit système changent. Pour les mesures de latence, méfiez-vous d'un benchmark de débit seul : il mesure du débit agrégé avec une boucle interne qui peut masquer la queue ; complétez par un harnais qui enregistre chaque latence.

## 8.5 Tests de performance en CI

Un test de performance en CI est utile si l'environnement est contrôlé. Sinon, il produit des échecs aléatoires et finit désactivé. Recommandations :

- exécuter les benchmarks sur un **runner dédié**, avec le même CPU, la même image et le même governor si possible ;
- comparer à une **baseline versionnée** (dernier commit de référence ou médiane des N runs) ;
- mesurer la **variabilité** et définir des seuils tolerants (par exemple régression > 10 % sur p50 et test statistique) plutôt qu'un écart absolu ;
- séparer les tests fonctionnels (bloquants, rapides) des tests de performance (informatifs ou bloquants sur un job dédié) ;
- conserver les résultats, l'environnement et le hash du binaire pour l'audit ;
- ne jamais comparer un build Debug/ASan à un build Release.

```yaml
perf-regression:
  runs-on: [self-hosted, perf]
  steps:
    - uses: actions/checkout@v4
    - run: cmake --preset release && cmake --build --preset release
    - run: ./build/hft_bench --benchmark_format=json > bench.json
    - run: python3 scripts/compare_bench.py baseline/bench.json bench.json --max-regression 0.10
```

Les gates doivent être révisables : une régression volontaire (changement d'algorithme, nouvelle fonctionnalité) doit pouvoir être acceptée par une mise à jour explicite de la baseline, avec justification dans la revue.

## 8.6 Vérifiez votre compréhension

1. Pourquoi un p99.9 calculé sur 500 événements est-il peu fiable ?
2. Qu'est-ce que le coordinated omission et comment le corriger ?
3. Pourquoi mesurer une fonction avec `steady_clock` autour de chaque itération peut-il fausser le résultat ?
4. Pourquoi un benchmark ASan ne doit-il jamais servir à comparer des performances ?
5. Quels éléments rendent un test de performance CI exploitable plutôt que source de bruit ?

**Éléments de réponse**

1. Le p99.9 correspond alors au maximum ou à l'avant-dernier maximum ; un seul événement déplace arbitrairement la valeur. Il faut nettement plus d'échantillons.
2. Un générateur en boucle fermée n'émet pas les événements pendant une pause et sous-estime la queue. Corrigez en mesurant l'écart entre échéance planifiée et traitement réel, ou en utilisant une boucle ouverte.
3. L'horloge elle-même coûte des dizaines de ns et peut dominer une opération courte ; de plus, l'appel crée une dépendance et empêche certaines optimisations. Mesurez un lot ou utilisez une instrumentation adaptée.
4. ASan/UBSan/TSan ajoutent des contrôles, de la mémoire et des instrumentations qui changent radicalement le temps et le comportement du cache.
5. Un runner dédié et stable, une baseline versionnée, la variabilité mesurée, des seuils tolérants, des jobs séparés et la conservation des résultats et de l'environnement.
