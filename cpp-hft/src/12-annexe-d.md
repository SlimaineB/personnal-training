# Annexe D : Aide-mémoire commandes, code et configuration

<!-- ESSENTIEL:DEBUT -->
## En bref

Notes : - `-O1` est préférable pour ASan/UBSan afin de garder des diagnostics lisibles ; `-O2` reste utilisable mais complique l'interprétation.
- TSan et ASan ne se combinent pas dans le même binaire ; utilisez des configurations séparées.
- `-pthread` est nécessaire pour `std::thread` et certaines primitives de synchronisation.
- Ajoutez `-march=native` uniquement si le binaire cible exactement cette machine ou si le déploiement est maîtrisé.

## Parcours du chapitre

- D.1 Compilation C/C++ au quotidien
- D.2 CMake minimal et presets
- D.3 `perf` et analyse binaire
- D.4 File SPSC minimale
- D.5 Configuration validée
- D.6 Commandes Git et livraison utiles
- D.7 Petits réflexes de diagnostic
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## D.1 Compilation C/C++ au quotidien

```bash
g++ -std=c++20 -O2 -Wall -Wextra -Wpedantic -pthread -o demo main.cpp
g++ -std=c++20 -O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer -o demo_asan main.cpp
g++ -std=c++20 -O1 -g -fsanitize=thread -fno-omit-frame-pointer -pthread -o demo_tsan main.cpp
clang-tidy src/*.cpp -- -std=c++20 -Iinclude
clang-format --dry-run --Werror src/*.cpp include/hft/*.hpp
```

Notes :

- `-O1` est préférable pour ASan/UBSan afin de garder des diagnostics lisibles ; `-O2` reste utilisable mais complique l'interprétation.
- TSan et ASan ne se combinent pas dans le même binaire ; utilisez des configurations séparées.
- `-pthread` est nécessaire pour `std::thread` et certaines primitives de synchronisation.
- Ajoutez `-march=native` uniquement si le binaire cible exactement cette machine ou si le déploiement est maîtrisé.

## D.2 CMake minimal et presets

```cmake
cmake_minimum_required(VERSION 3.24)
project(hft_demo LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(hft_core STATIC
    src/feed.cpp
    src/book.cpp
    src/risk.cpp
)
target_include_directories(hft_core PUBLIC include)
target_compile_options(hft_core PRIVATE -Wall -Wextra -Wpedantic)
target_compile_features(hft_core PUBLIC cxx_std_20)

find_package(Threads REQUIRED)
target_link_libraries(hft_core PUBLIC Threads::Threads)

add_executable(hft_demo src/main.cpp)
target_link_libraries(hft_demo PRIVATE hft_core)

include(CTest)
if(BUILD_TESTING)
    add_executable(test_pipeline tests/test_pipeline.cpp)
    target_link_libraries(test_pipeline PRIVATE hft_core)
    add_test(NAME pipeline COMMAND test_pipeline)
endif()
```

```bash
cmake --preset release
cmake --build --preset release
ctest --preset release --output-on-failure
```

Un preset `release` doit définir `CMAKE_BUILD_TYPE=Release`, un répertoire de build dédié et éventuellement le générateur Ninja. Un preset `asan` ajoute les flags de sanitizer et un preset `tsan` les flags TSan.

## D.3 `perf` et analyse binaire

```bash
perf stat -e cycles,instructions,branches,branch-misses,cache-misses,page-faults ./build/hft_demo
perf record -F 999 -g -- ./build/hft_demo
perf report --stdio
perf c2c record -- ./build/hft_demo
perf c2c report --stdio
objdump -d -C --no-show-raw-insn ./build/hft_demo | less
size ./build/hft_demo
```

Pour lire un désassemblage, repérez les boucles chaudes, les appels inattendus (allocateur, `memcpy`, `mutex`), les divisions et les branches. Vérifiez que les données sont contiguës et que les fonctions attendues ne sont pas inlinées ou, au contraire, ne gonflent pas le code inutilement.

## D.4 File SPSC minimale

```cpp
#include <array>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <iostream>

template <typename T, std::size_t Capacite>
class SpscRing {
    static_assert(Capacite > 1 && (Capacite & (Capacite - 1)) == 0,
                  "Capacite doit etre une puissance de 2");
public:
    bool push(const T& value) {
        const auto t = tail_.load(std::memory_order_relaxed);
        const auto next = (t + 1) & (Capacite - 1);
        if (next == head_.load(std::memory_order_acquire)) return false;
        slots_[t] = value;
        tail_.store(next, std::memory_order_release);
        return true;
    }
    bool pop(T& out) {
        const auto h = head_.load(std::memory_order_relaxed);
        if (h == tail_.load(std::memory_order_acquire)) return false;
        out = slots_[h];
        head_.store((h + 1) & (Capacite - 1), std::memory_order_release);
        return true;
    }
private:
    std::array<T, Capacite> slots_{};
    alignas(64) std::atomic<std::size_t> head_{0};
    alignas(64) std::atomic<std::size_t> tail_{0};
};

int main() {
    SpscRing<std::uint64_t, 8> q;
    q.push(42);
    std::uint64_t v = 0;
    const bool ok = q.pop(v);
    std::cout << ok << " " << v << "\n";
    return 0;
}
```

C'est une base pédagogique : la capacité utile est `Capacite - 1`, un seul producteur et un seul consommateur doivent appeler `push`/`pop`, et `T` doit être déplaçable/copiable sans allocation ni exception dans le hot path. Testez avec TSan et des charges soutenues.

## D.5 Configuration validée

```toml
# config/paper.toml — exemple pedagogique, aucun ordre reel
[engine]
mode = "paper"
config_version = "2026-12-01"

[risk]
max_order_qty = 5000
max_position = 10000
max_notional_cents = 1000000000
max_orders_per_second = 50

[[instruments]]
symbol = 42
tick_size_cents = 5
enabled = true
```

Validez au démarrage : types attendus, bornes positives, cohérence des instruments, mode autorisé (`paper` uniquement pour le projet), absence de doublons. Calculez un hash de la configuration et incluez-le dans les logs, les métriques et chaque décision.

## D.6 Commandes Git et livraison utiles

```bash
git status --short
git diff --check
git log --oneline -10
git switch -c feature/mini-moteur
git add -p
git commit -m "feat: ajoute le parseur de flux"
git push -u origin feature/mini-moteur
```

Avant un commit : relisez le diff, vérifiez l'absence de secrets et de fichiers générés, exécutez les tests et les sanitizers concernés. Un commit doit raconter une intention claire et rester réversible.

## D.7 Petits réflexes de diagnostic

```bash
top -H -p "$PID"                 # threads et CPU
ps -L -o pid,tid,psr,pcpu,comm -p "$PID"
taskset -pc "$PID"               # affinite
numactl --hardware               # topologie NUMA
lscpu                            # CPU, caches, NUMA
cat /proc/interrupts             # IRQ par CPU
cat /proc/softirqs
grep -E 'Cpus_allowed|Mems_allowed' /proc/"$PID"/status
journalctl -k --since "10 min ago"
```

Pour un thread chaud, vérifiez les migrations (`psr` change), les IRQ sur le même cœur, la fréquence, les défauts de page et la pression mémoire. Un problème de queue de latence vient souvent d'un mécanisme asynchrone (IRQ, ordonnanceur, disque, GC/allocateur) plutôt que de la boucle principale.
<!-- DETAIL:FIN -->
