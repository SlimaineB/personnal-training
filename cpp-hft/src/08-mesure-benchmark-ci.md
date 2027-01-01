# Module 8 : Mesure, benchmark et performance en CI

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Mesurer est une discipline à part entière : un benchmark mal conçu mesure le démarrage, le cache chaud, le coût de l'horloge ou un travail supprimé par le compilateur. En HFT, la distribution compte plus que la moyenne : un système qui traite 99 % des messages en 2 µs mais dont le p99.9 atteint 2 ms n'est pas « presque bon », car les queues correspondent souvent aux moments où le marché bouge. Ce chapitre explique comment produire des chiffres honnêtes, reproductibles et utiles en CI.

## 2. L'intuition

> **À retenir** : une latence se juge sur une distribution (p50, p99, p99.9, max) après warm-up, avec le bon nombre d'échantillons et sans coordinated omission. `perf` et les PMU expliquent un écart, un microbenchmark reproductible le prouve, et une baseline en CI le protège. Publiez toujours les conditions de mesure : sans elles, le chiffre est du bruit.

## 3. La construction mentale

![Carte du chapitre : Module 8 : Mesure, benchmark et performance en CI](assets/parcours/08-mesure-benchmark-ci.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Horloges, coût de l'instrumentation et warm-up**
- **Histogrammes, percentiles et coordinated omission**
- **Profilage avec perf et les PMU**
- **Microbenchmark reproductible et performance en CI**

## 4. Le mécanisme réel

### Horloges, coût de l'instrumentation et warm-up

Pour mesurer une durée, utilisez une **horloge monotone** : `std::chrono::steady_clock` en C++ portable, `clock_gettime(CLOCK_MONOTONIC_RAW)` en POSIX. Une horloge monotone ne recule pas lors d'un ajustement de l'heure système ; `gettimeofday` ou `CLOCK_REALTIME` peuvent sauter en arrière et ne conviennent pas aux durées. Sur x86, `rdtsc`/`rdtscp` donnent des cycles, à condition de connaître la fréquence du **TSC** (*Time Stamp Counter*) et de gérer le réordonnancement des instructions ; le TSC peut varier avec la fréquence turbo et entre cœurs, ce qui en fait un outil délicat pour des durées absolues. La valeur d'un appel `clock_gettime` via le **vDSO** (zone de code noyau mappée en espace utilisateur) est de quelques dizaines de nanosecondes. Si la fonction mesurée dure elle-même quelques centaines de nanosecondes, l'horloge et la boucle de mesure peuvent dominer le résultat.

Le premier piège est donc de mesurer le mauvais objet. Un petit programme qui prend `now()` avant et après une addition et enregistre la différence mesure surtout le coût de `now()` plus celui de l'enregistrement. Pour mesurer une fonction réelle, deux approches : soit enregistrer chaque latence individuelle quand la précision le permet, soit chronométrer un lot de K appels et diviser, en vérifiant que le travail n'a pas été supprimé. Le **warm-up** (échauffement) écarte les premières itérations : les caches, le TLB, le prédicteur de branche et la fréquence turbo se stabilisent après quelques milliers d'appels. Dans un exemple avec 1 000 000 d'itérations, ignorer les 10 000 premières est un choix courant ; publiez toujours combien d'itérations sont écartées et pourquoi.

Le deuxième piège est l'élimination du travail. Le compilateur supprime une opération dont le résultat n'est jamais utilisé, ou une boucle sans effet observable. Utilisez un résultat dépendant d'une entrée, accumulez-le dans une variable `volatile` (uniquement dans le harnais de mesure, jamais dans le code de production) ou passez par `benchmark::DoNotOptimize` et `ClobberMemory` si vous utilisez Google Benchmark. Le troisième piège est le bruit : fréquence variable, voisin sur la machine, migrations de thread, interruptions. Épinglez le thread (`taskset -c`), fixez ou mesurez la fréquence, répétez plusieurs runs et publiez la variabilité, pas seulement la médiane d'un run.

```text
mesure honnête = fonction isolée + résultat consommé + warm-up
               + thread épinglé + runs répétés + conditions documentées
```

N'oubliez pas que l'instrumentation modifie le système observé. Un compteur global incrémenté à chaque message, un histogramme non borné ou un log synchrone peuvent ajouter plus de latence que l'optimisation recherchée. En production, on utilise des compteurs par cœur et des histogrammes en mémoire, agrégés hors hot path par un thread de télémétrie.

### Histogrammes, percentiles et coordinated omission

Un **percentile** p (p50, p99, p99.9) est la valeur en dessous de laquelle se trouve p % des observations. Définissez précisément la convention : « plus petite valeur telle que p % des observations soient inférieures ou égales », ou interpolation entre deux rangs voisins. Un tri de 10 millions de valeurs coûte cher et consomme 80 Mo ; un **histogramme** (logarithmique ou à classes fixes) stocke la distribution en quelques centaines de cases avec une précision relative bornée, et se fusionne facilement entre threads. Pour des percentiles exacts sur un échantillon, triez ou utilisez un algorithme de sélection ; pour un service en production, l'histogramme par thread agrégé hors hot path est le bon compromis.

La stabilité statistique dépend du nombre d'échantillons. Un p99.9 calculé sur 1 000 mesures est en pratique le maximum ou presque : il n'est pas reproductible. Pour un p99.9 raisonnable, visez plusieurs dizaines de milliers d'observations ; pour un p99.99, des centaines de milliers. Publiez toujours le nombre d'échantillons, la période, la charge et les seuils. Un percentile sans débit ni durée ne veut rien dire : traitez 20 000 messages en 10 ms ou en 10 s donne le même p99 en microsecondes mais pas le même système.

Le **coordinated omission** est le biais le plus important des benchmarks de latence. Il survient quand le générateur en boucle fermée attend la réponse avant d'envoyer l'événement suivant : si le système marque une pause de 10 ms, les événements qui auraient dû arriver pendant cette pause ne sont jamais émis et la latence observée reste petite. Le benchmark « omet » les événements qu'il aurait dû coordonner. Pour le détecter, comparez une **boucle ouverte** (les échéances sont planifiées à l'avance et l'écart entre heure prévue et heure réelle est enregistré) à une boucle fermée. Un exemple : un générateur doit envoyer un message toutes les 100 µs ; s'il attend la réponse et que celle-ci prend 5 ms, il envoie 50 fois moins de messages et ne voit qu'une latence de 5 ms, alors que la vraie file d'attente aurait été de plusieurs dizaines de millisecondes.

| Grandeur | Ce qu'elle mesure | Piège |
|---|---|---|
| moyenne | tendance centrale | masque les pauses et les queues |
| p50 (médiane) | cas typique | rassurant mais insuffisant en HFT |
| p99 / p99.9 | queue de distribution | instable si peu d'échantillons |
| max | pire cas observé | dépend fortement de la durée du test |
| débit | événements par seconde | un débit élevé peut cacher une queue longue |

Distinguez aussi **latence de service** (temps de traitement d'un message), **latence d'attente** (temps passé en file) et **latence de bout en bout** (de l'arrivée réseau à l'ordre émis). Un composant peut être rapide seul et lent dans le système à cause de l'attente ou de la contention. Enfin, méfiez-vous des benchmarks de débit seul : une boucle interne qui enchaîne les appels masque la queue. Complétez toujours par un harnais qui enregistre chaque latence ou alimente un histogramme.

### Profilage avec perf et les PMU

Les **PMU** (*Performance Monitoring Unit*) sont des compteurs matériels du CPU : cycles, instructions, branches, défauts de cache, défauts de TLB, défauts de page, changements de contexte, migrations. `perf stat` agrège ces compteurs sur l'exécution d'un programme ; `perf record -F 999 -g` échantillonne les piles d'appels à environ 999 Hz ; `perf report --stdio` agrège par fonction ; les **flamegraphs** visualisent les piles sous forme de barres empilées.

```bash
perf stat -e cycles,instructions,branches,branch-misses,cache-misses,page-faults ./build/hft_demo
perf record -F 999 -g -- ./build/hft_demo
perf report --stdio
perf c2c record -- ./build/hft_demo
perf c2c report --stdio
```

Lecture des compteurs : `cycles` et `instructions` donnent l'**IPC** (*instructions per cycle*, `instructions / cycles`) ; un IPC très bas avec beaucoup de `cache-misses` signale une attente mémoire, un IPC bas avec `branch-misses` sur des branches imprévisibles signale des mauvaises prédictions. `dTLB-load-misses` oriente vers les pages géantes ou la localité ; `page-faults` vers un défaut de pré-touch ou d'allocation ; `context-switches` et `cpu-migrations` vers un problème d'épinglage ou de charge. `perf c2c` cible les accès cache-to-cache (`HITM`) typiques du false sharing. Un compteur non supporté apparaît `<not supported>` ou `<not counted>` : ne l'interprétez pas comme zéro. Sur une machine virtualisée ou sans permissions (`perf_event_paranoid`), certains compteurs sont masqués ; documentez-le dans le rapport.

Un profil sur un programme trop court mesure surtout le démarrage : lancez une charge représentative de plusieurs secondes ou une boucle suffisamment longue. Attention au **skid** (décalage entre l'échantillon et l'instruction fautive) et à l'effet de l'échantillonnage lui-même : un prélèvement trop agressif modifie le comportement. En production, préférez des compteurs agrégés et un échantillonnage limité. Enfin, reliez toujours un compteur à une hypothèse : « les branch-misses ont doublé après le changement de distribution » ou « les LLC-load-misses expliquent l'écart entre les deux tailles de données ». Un compteur sans question est une curiosité, pas un diagnostic.

### Microbenchmark reproductible et performance en CI

Un bon microbenchmark suit six règles : isoler la fonction mesurée et empêcher l'élimination du travail ; chauffer code, données et TLB ; épingler le thread et fixer ou mesurer la fréquence ; répéter plusieurs runs et publier la variabilité ; comparer A/B en alternance dans le même processus pour annuler la dérive thermique ; documenter CPU, compilateur, flags, charge et versions. Google Benchmark fournit `DoNotOptimize`, `ClobberMemory`, les répétitions et les statistiques ; un harnais autonome peut suffire pour un besoin simple. Un exemple de harnais compare `somme` sur 1 024 et 65 536 éléments : 1 024 tient dans les caches, 65 536 (512 Ko) commence à dépasser L1/L2. La boucle d'échauffement remplit les caches, puis 10 000 répétitions donnent une durée moyenne par appel ; pour une latence de queue, il faut enregistrer chaque durée, pas seulement la moyenne.

Les **tests de performance en CI** ne sont utiles que si l'environnement est contrôlé ; sinon ils produisent des échecs aléatoires et finissent désactivés. Recommandations : exécuter les benchmarks sur un **runner dédié** (même CPU, même image, même governor si possible) ; comparer à une **baseline** versionnée ; mesurer la variabilité et fixer des seuils tolérants (par exemple régression de plus de 10 % sur le p50 avec un test statistique) plutôt qu'un écart absolu ; séparer les tests fonctionnels bloquants des tests de performance ; conserver résultats, environnement et hash du binaire ; ne jamais comparer un build Debug ou ASan à un build Release. Un job type construit en Release, exécute le benchmark en JSON, puis un script compare au fichier de baseline avec `--max-regression 0.10`. Le seuil doit être justifié par la variabilité observée, et une régression volontaire (nouvel algorithme, fonctionnalité) doit pouvoir être acceptée par une mise à jour explicite de la baseline en revue.

Les benchmarks ne tournent pas dans le même job que les sanitizers, qui faussent les temps, ni sur le runner mutualisé qui compile les tests. Un rapport de benchmark minimum contient : CPU, nombre de cœurs et topologie, compilateur et flags, version du système, charge, nombre d'échantillons, durée, p50/p99/p99.9/max, débit et limites connues. Sans ces éléments, un chiffre n'est pas reproductible et ne doit pas servir à décider d'une optimisation.

## 5. L'application

**Objectifs du chapitre**

- Mesurer des durées en nanosecondes avec la bonne horloge et le bon coût d'instrumentation.
- Construire des histogrammes exploitables (p50, p99, p99.9, max) et éviter le coordinated omission.
- Utiliser `perf`, les PMU, les flamegraphs et les compteurs matériels pour expliquer un résultat.
- Écrire des microbenchmarks reproductibles avec Google Benchmark ou un harnais maison.
- Intégrer des tests de performance en CI sans créer de faux positifs ni de dette de build.

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Pourquoi un p99.9 calculé sur 500 événements est-il peu fiable ?
2. Qu'est-ce que le coordinated omission et comment le corriger ?
3. Pourquoi mesurer une fonction avec `steady_clock` autour de chaque itération peut-il fausser le résultat ?
4. Pourquoi un benchmark ASan ne doit-il jamais servir à comparer des performances ?
5. Quels éléments rendent un test de performance CI exploitable plutôt que source de bruit ?

<details>
<summary>Réponses</summary>

1. Le p99.9 correspond alors au maximum ou à l'avant-dernier maximum ; un seul événement déplace arbitrairement la valeur. Il faut nettement plus d'échantillons.
2. Un générateur en boucle fermée n'émet pas les événements pendant une pause et sous-estime la queue. Corrigez en mesurant l'écart entre échéance planifiée et traitement réel, ou en utilisant une boucle ouverte.
3. L'horloge elle-même coûte des dizaines de ns et peut dominer une opération courte ; l'appel crée une dépendance et empêche certaines optimisations. Mesurez un lot ou utilisez une instrumentation adaptée.
4. ASan/UBSan/TSan ajoutent des contrôles, de la mémoire et des instrumentations qui changent radicalement le temps et le comportement du cache.
5. Un runner dédié et stable, une baseline versionnée, la variabilité mesurée, des seuils tolérants, des jobs séparés et la conservation des résultats et de l'environnement.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Mesurer des durées en nanosecondes avec la bonne horloge et le bon coût d'instrumentation.
> - Construire des histogrammes exploitables (p50, p99, p99.9, max) et éviter le coordinated omission.
> - Utiliser `perf`, les PMU, les flamegraphs et les compteurs matériels pour expliquer un résultat.
> - Écrire des microbenchmarks reproductibles avec Google Benchmark ou un harnais maison.
> - Intégrer des tests de performance en CI sans créer de faux positifs ni de dette de build.

**Durée** : 3 h · **Prérequis** : modules 1 à 5 · **Lié aux TP 1, 3 et 5.**

## 8.0 Comprendre les concepts

**Prérequis et vocabulaire.** Il faut savoir lire un programme C++ avec `std::chrono`, un vecteur et une boucle (chapitres de bases et module 3), et comprendre ce qu'est un cache chaud/froid (module 4). Vocabulaire : *latence* (temps d'un événement à sa réponse), *débit* (*throughput*, événements par seconde), *percentile* (`p50` médiane, `p99`, `p99.9`, `max`), *histogramme* (comptage par classes de valeurs), *horloge monotone* (`steady_clock`/`CLOCK_MONOTONIC`, ne recule pas), *TSC* (*Time Stamp Counter*, compteur de cycles x86), *warm-up* (échauffement des caches, TLB et prédicteurs), *coordinated omission* (biais d'une boucle fermée qui n'émet pas d'événements pendant une pause), *PMU* (*Performance Monitoring Unit*, compteurs matériels du CPU), *échantillonnage* (`perf record`), *flamegraph* (visualisation des piles d'appels), *baseline* (référence versionnée) et *gate de régression* (seuil de performance bloquant en CI). Le module 3 a expliqué l'optimisation ; ce module explique comment **prouver** qu'elle marche, sans se mentir.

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

**Lecture guidée.** `using Clock = std::chrono::steady_clock;` crée un alias pour l'horloge monotone : elle ne recule pas si l'heure système est ajustée, ce qui est indispensable pour mesurer une durée. `maintenant_ns()` appelle `Clock::now()`, soustrait l'epoch (`time_since_epoch()`), convertit en `std::chrono::nanoseconds` avec `duration_cast` et extrait le nombre entier avec `.count()`. Dans `main`, `std::vector<std::uint64_t> latences; latences.reserve(n);` réserve la place pour `n` mesures (un million d'échantillons = 8 Mo) ; `volatile std::uint64_t somme = 0;` empêche le compilateur de supprimer l'addition mesurée. La boucle enregistre `debut = maintenant_ns()`, effectue `somme += i`, puis `fin = maintenant_ns()` ; `fin - debut` est la durée de cette itération. `if (i >= 10000) latences.push_back(...)` écarte les 10 000 premières itérations comme **warm-up** (le coût de l'horloge, du cache et du prédicteur se stabilise). `std::sort` trie les latences ; la lambda `p(q)` prend l'élément d'indice `q * (size - 1)` (définition simple du percentile par rang, sans interpolation). L'affichage donne `n=990000` et des valeurs en nanosecondes qui varient selon le CPU : ce ne sont pas des nombres universels, et une grande partie de ce qui est mesuré est le coût de `clock_gettime` + la boucle + le `push_back`, pas une fonction métier.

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

**Lecture des commandes `perf`.** `perf stat -e ... ./programme` exécute le programme et affiche les compteurs demandés : `cycles` et `instructions` donnent l'IPC (`instructions / cycles`), `branches` et `branch-misses` le taux de mauvaise prédiction, `cache-misses` et `LLC-load-misses` la pression mémoire, `page-faults` les défauts de page et `context-switches` les changements de thread. Un compteur qui n'est pas supporté par le CPU apparaît `<not supported>` ou `<not counted>` : ne l'interprétez pas comme zéro. `perf record -F 999 -g -- ./programme` échantillonne à environ 999 Hz avec les piles d'appels (`-g`) ; `perf report --stdio` agrège les échantillons par fonction. `perf c2c` sert à détecter les accès cache-to-cache (`HITM`) liés à la fausse répartition. Sur une machine virtualisée ou sans permissions (`perf_event_paranoid`), certains compteurs sont masqués : documentez-le dans le rapport.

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

**Lecture guidée.** `somme(const std::vector<std::int64_t>& data)` prend le vecteur par référence const pour éviter une copie et parcourt les éléments par valeur (`auto v` copie un `int64_t`). `volatile std::int64_t sink = 0;` est une variable que le compilateur doit préserver : elle reçoit le résultat des appels, ce qui empêche l'élimination du travail mesuré. La boucle externe `for (std::size_t taille : {std::size_t{1024}, std::size_t{65536}})` teste deux tailles de données : 1024 éléments tiennent dans les caches, 65536 (512 Ko) commencent à dépasser L1/L2. `std::vector<std::int64_t> data(taille, 3);` alloue et remplit le vecteur avant la mesure (hors zone chronométrée). Les 1000 appels d'échauffement remplissent les caches et le TLB. `const auto debut = Clock::now();` démarre le chronomètre ; la boucle interne répète `repetitions = 10000` fois `total += somme(data);` ; `fin` arrête. `static_cast<double>(ns) / repetitions` convertit les nanosecondes totales en moyenne par appel (attention : `repetitions` est `int`, la conversion en `double` évite une division entière). `sink = total;` empêche l'élimination de la somme. La sortie dépend du CPU et de la taille, mais le format est :

```text
n=1024 ns/appel=...
n=65536 ns/appel=...
```

Ce harnais ne mesure qu'une moyenne : une latence de queue (p99) nécessiterait d'enregistrer chaque durée. Il ne compare pas deux variantes dans le même processus ni n'alterne A/B ; pour cela, mesurez les deux dans le même run et faites plusieurs répétitions.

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

**Lecture du job CI.** `runs-on: [self-hosted, perf]` cible un runner dédié étiqueté `perf` (CPU et charge contrôlés), pas un runner mutualisé. Les étapes rejouent le build `Release`, lancent le binaire de benchmark en sortie JSON et le comparent à `baseline/bench.json` via un script qui applique `--max-regression 0.10` (10 %). Le seuil doit être justifié par la variabilité observée, pas choisi arbitrairement ; le JSON doit contenir le CPU, le nombre d'itérations et les percentiles. Un job de benchmark échoue s'il dépasse le seuil, mais une mise à jour explicite de la baseline dans la revue permet d'accepter un changement volontaire. Les benchmarks ne doivent pas tourner dans le même job que les tests ASan/UBSan/TSan, qui faussent les temps.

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
3. L'horloge elle-même coûte des dizaines de ns et peut dominer une opération courte ; l'appel crée une dépendance et empêche certaines optimisations. Mesurez un lot ou utilisez une instrumentation adaptée.
4. ASan/UBSan/TSan ajoutent des contrôles, de la mémoire et des instrumentations qui changent radicalement le temps et le comportement du cache.
5. Un runner dédié et stable, une baseline versionnée, la variabilité mesurée, des seuils tolérants, des jobs séparés et la conservation des résultats et de l'environnement.
<!-- DETAIL:FIN -->
