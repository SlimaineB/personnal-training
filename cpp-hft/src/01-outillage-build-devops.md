# Module 1 — Outillage, build reproductible et DevOps C/C++

> **Objectifs**
>
> - Organiser un projet C/C++ avec CMake, Ninja et des options de compilation maîtrisées.
> - Comprendre la chaîne préprocesseur, compilation, liaison, ABI et symboles.
> - Intégrer warnings, sanitizers, analyse statique, formatage et tests dans une CI locale puis distante.
> - Produire des builds reproductibles, versionnés, mis en cache et vérifiables (hash, SBOM, signature).
> - Appliquer les bonnes pratiques DevOps sans sacrifier la performance du binaire de production.

**Durée** : 4 h · **Prérequis** : bases C et C++ ou expérience équivalente · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

**Prérequis et vocabulaire.** Ce module suppose que vous savez lire un programme C++ simple et le compiler avec `g++` (chapitres de bases). Avant de commencer, sachez ce que signifient : *unité de compilation* (un `.cpp` avec ses en-têtes inclus), *objet* (fichier `.o` produit par la compilation, avant liaison), *symbole* (nom de fonction ou de variable vu par l'éditeur de liens), *liaison interne/externe* (`static` vs symbole exporté), *ABI* (*Application Binary Interface* : convention d'appel, tailles, alignements et disposition des structures entre binaires), *en-tête* (`.h`/`.hpp`, déclarations), *bibliothèque statique* (`.a`, code copié dans le binaire) et *bibliothèque dynamique* (`.so`, chargée à l'exécution), *cible CMake* (une bibliothèque ou un exécutable avec ses propres options), *sanitizer* (instrumentation de détection de bugs mémoire/concurrence), *artefact* (binaire, paquet ou manifeste livrable) et *reproductibilité* (même source + même outil = même binaire). Le chapitre **Lire du code C/C++** donne la méthode de lecture ; ce module l'applique au **build** lui-même : lire un `CMakeLists.txt`, un log de compilation et un message de l'éditeur de liens.

Un binaire HFT n'est pas seulement du code source : c'est le résultat d'une chaîne d'outils, d'options de compilation, d'une version de bibliothèques, d'un en-tête système, d'un éditeur de liens et de règles de déploiement. Deux builds du même commit peuvent différer en latence, en taille ou en sûreté si le compilateur, les flags, la libc ou les options de liaison changent. Le **build reproductible** consiste à rendre cette transformation déterministe et vérifiable : même source, même toolchain, même sortie.

Les modes de défaillance sont classiques : un warning ignoré devient un débordement ; un sanitizer absent laisse passer une fuite ; une dépendance téléchargée sans vérification introduit du code arbitraire ; un binaire compilé avec `-march=native` ne démarre pas sur un autre CPU ; un benchmark exécuté sur un runner CI bruité produit des faux positifs. Le DevOps C/C++ consiste à automatiser les contrôles **avant** la production, à conserver la traçabilité des artefacts et à prévoir un retour arrière rapide.

Le principe directeur : **le build de production et le build de test doivent partager le même code et les mêmes définitions**, mais pas les mêmes options de diagnostic. On compile souvent deux configurations : `Debug`/`ASan`/`UBSan` pour les tests, et `Release` avec `-O3 -DNDEBUG -flto` pour la performance. Chaque configuration est nommée, versionnée et archivée.

## 1.1 Anatomie d'un build C/C++

Les étapes sont les suivantes :

1. **Préprocesseur** : inclusion des en-têtes, expansion des macros, compilation conditionnelle.
2. **Compilation** : traduction de chaque unité en fichier objet, avec optimisation et génération de code.
3. **Liaison** : résolution des symboles, sélection des bibliothèques statiques ou dynamiques, production du binaire.
4. **Post-traitement** : strip des symboles de debug pour la production, LTO, PGO, BOLT, packaging, signature.

Un projet minimal avec CMake sépare les cibles, les options et les tests :

```cmake
cmake_minimum_required(VERSION 3.24)
project(cpp_hft LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(HFT_ENABLE_SANITIZERS "Build with ASan and UBSan" OFF)
option(HFT_ENABLE_TSAN "Build with ThreadSanitizer" OFF)

add_library(hft_options INTERFACE)
target_compile_options(hft_options INTERFACE
    -Wall -Wextra -Wpedantic -Wconversion -Wshadow
    $<$<CONFIG:Release>:-O3;-DNDEBUG;-flto>
)
target_link_options(hft_options INTERFACE
    $<$<CONFIG:Release>:-flto>
)
if(HFT_ENABLE_SANITIZERS)
    target_compile_options(hft_options INTERFACE -O1 -g -fno-omit-frame-pointer -fsanitize=address,undefined)
    target_link_options(hft_options INTERFACE -fsanitize=address,undefined)
endif()
if(HFT_ENABLE_TSAN)
    target_compile_options(hft_options INTERFACE -O1 -g -fno-omit-frame-pointer -fsanitize=thread)
    target_link_options(hft_options INTERFACE -fsanitize=thread)
endif()

add_library(hft_core STATIC src/core.cpp)
target_include_directories(hft_core PUBLIC include)
target_link_libraries(hft_core PUBLIC hft_options)

add_executable(hft_demo src/main.cpp)
target_link_libraries(hft_demo PRIVATE hft_core)

enable_testing()
add_executable(hft_demo_tests tests/demo_test.cpp)
target_link_libraries(hft_demo_tests PRIVATE hft_core)
add_test(NAME demo COMMAND hft_demo_tests)
```

**Lecture guidée du `CMakeLists.txt`.** Lisez un fichier CMake par blocs, du haut vers le bas :

- `cmake_minimum_required(VERSION 3.24)` et `project(cpp_hft LANGUAGES CXX)` fixent la version minimale de CMake et déclarent un projet C++ seul ; `LANGUAGES CXX` évite de chercher un compilateur C inutile.
- `set(CMAKE_CXX_STANDARD 20)` et `set(CMAKE_CXX_STANDARD_REQUIRED ON)` imposent C++20 ; `CMAKE_CXX_EXTENSIONS OFF` demande `-std=c++20` au lieu de `-std=gnu++20`, donc pas d'extensions GNU implicites.
- `option(HFT_ENABLE_SANITIZERS "..." OFF)` crée une variable booléenne modifiable par `-DHFT_ENABLE_SANITIZERS=ON` ; sa valeur par défaut est sûre (désactivée).
- `add_library(hft_options INTERFACE)` crée une cible sans source qui transporte des options de compilation et de liaison. `target_compile_options(hft_options INTERFACE ...)` et `target_link_options(hft_options INTERFACE ...)` définissent ces options une seule fois pour tous les consommateurs : avertissements, `-O3 -DNDEBUG -flto` en `Release` (y compris `-flto` à l'édition de liens, nécessaire pour activer réellement le LTO), et sanitizers.
- `add_library(hft_core STATIC src/core.cpp)` crée une cible bibliothèque statique nommée `hft_core` ; `target_include_directories(hft_core PUBLIC include)` met `include/` dans les chemins d'inclusion des consommateurs de la cible (`PUBLIC`), pas seulement de ses propres sources (`PRIVATE`). `target_link_libraries(hft_core PUBLIC hft_options)` applique les options à la bibliothèque et les propage aux exécutables qui la lient.
- `add_executable(hft_demo src/main.cpp)` crée l'exécutable ; `target_link_libraries(hft_demo PRIVATE hft_core)` le lie à la bibliothèque et lui transmet les options de `hft_options` (les en-têtes `PUBLIC` de `hft_core` deviennent aussi visibles pour `main.cpp`). `PRIVATE` signifie que la dépendance `hft_demo -> hft_core` ne se propage pas aux cibles qui lieraient `hft_demo`.
- Le générateur d'expressions `$<$<CONFIG:Release>:-O3;-DNDEBUG;-flto>` ajoute ces options uniquement quand le type de build vaut `Release` ; les points-virgules séparent les options dans la liste CMake.
- Le bloc `if(HFT_ENABLE_SANITIZERS)` ajoute à la fois les options de **compilation** et de **liaison** (`target_link_options`) : oublier la liaison laisse des symboles `__asan_*` non résolus. ASan/UBSan forcent `-O1 -g -fno-omit-frame-pointer` pour des piles exploitables ; en `Release`, `-O1` est placé après `-O3` et l'emporte.
- Le bloc `if(HFT_ENABLE_TSAN)` fait de même avec `-fsanitize=thread` ; TSan et ASan ne se combinent pas dans un même binaire, d'où deux options distinctes.
- Comme les options sont portées par `hft_options` et liées `PUBLIC` à `hft_core`, la bibliothèque, la démo et les tests sont compilés et liés avec les mêmes réglages ; sinon les tests pourraient manquer les sanitizers ou le LTO.
- `enable_testing()`, `add_executable(hft_demo_tests ...)`, `add_test(NAME demo COMMAND hft_demo_tests)` enregistrent le test auprès de CTest ; `ctest` le lance et renvoie un code non nul en cas d'échec.

Commandes usuelles :

```text
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
cmake -S . -B build-asan -G Ninja -DCMAKE_BUILD_TYPE=Debug -DHFT_ENABLE_SANITIZERS=ON
cmake --build build-asan --parallel && ctest --test-dir build-asan --output-on-failure
```

**Lecture des commandes.** `cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release` configure le projet depuis la source `.` vers un répertoire séparé `build/` avec le générateur Ninja et le type `Release` ; `cmake --build build --parallel` compile toutes les cibles en parallèle ; `ctest --test-dir build --output-on-failure` exécute les tests enregistrés et n'affiche la sortie d'un test que s'il échoue. Le second couple configure un répertoire distinct `build-asan` avec `Debug` et `HFT_ENABLE_SANITIZERS=ON` : garder des répertoires de build séparés évite qu'un cache CMake mélange deux jeux de flags. Ne réutilisez pas le même répertoire pour Release et ASan sans reconfigurer proprement.

Ne mettez pas les flags de performance dans une variable globale non contrôlée. Utilisez des options de cible (`target_compile_options`), des *presets* CMake versionnés (`CMakePresets.json`) et un verrouillage des versions d'outils dans la CI (image conteneur ou toolchain épinglée).

## 1.2 Flags utiles et leurs pièges

| Option | Effet | Précautions |
|---|---|---|
| `-O0` / `-O1` / `-O2` / `-O3` | Niveau d'optimisation | `-O3` peut exposer du comportement indéfini et augmenter la taille du binaire |
| `-g` | Symboles de debug | Nécessaire aux profils et sanitizers ; ne pas livrer si la taille ou les secrets de symboles importent |
| `-DNDEBUG` | Désactive `assert` | Les effets de bord dans un `assert` disparaissent : jamais d'appel métier dans un `assert` |
| `-march=native` | Optimise pour le CPU local | Binaire non portable ; interdit si le déploiement n'a pas exactement le même CPU |
| `-flto` | Optimisation inter-unités | Build plus lent, comportement parfois différent ; vérifier les bibliothèques et la reproductibilité |
| `-fno-exceptions` / `-fno-rtti` | Supprime exceptions/RTTI | À n'utiliser que si toutes les dépendances et le modèle d'erreur sont compatibles |
| `-fsanitize=address,undefined` | Détecte fuites, OOB, UB | Coût mémoire/temps ; ne pas utiliser pour mesurer la latence |
| `-fsanitize=thread` | Détecte les data races | Incompatible avec ASan ; à lancer sur des tests dédiés |
| `-Werror` | Transforme les warnings en erreurs | Utile en CI, mais gérer les warnings de dépendances tierces séparément |

**Reproductibilité** : activez `-ffile-prefix-map` ou `SOURCE_DATE_EPOCH`, figez la version du compilateur, de la libc et des dépendances, évitez les chemins absolus et les dates dans les binaires. Vérifiez avec `sha256sum` et `diffoscope` si nécessaire. Un build reproductible n'est pas seulement une bonne pratique de sécurité : il permet de comparer deux exécutions, de reproduire un incident et de signer un artefact avec confiance.

## 1.3 Dépendances, ABI et symboles

Une dépendance C/C++ peut être header-only, statique (`.a`), dynamique (`.so`) ou externe (paquet système). Chaque choix a un impact sur le déploiement et la latence. Pour un service HFT, les bibliothèques critiques sont souvent liées statiquement ou vendorisées avec une version verrouillée ; les bibliothèques système (`libc`, `libpthread`, `libstdc++`) doivent être compatibles avec l'image de production.

Bonnes pratiques :

- verrouillez les versions (commit ou hash) et vérifiez les sommes de contrôle ;
- préférez les gestionnaires de paquets matures (`vcpkg` en manifeste, `Conan`, `FetchContent` avec `GIT_TAG` immuable et option de vérification) ;
- documentez l'ABI : `extern "C"`, `#pragma pack` éventuel, types de largeur fixe, ordre des champs ;
- n'exposez pas une API C++ instable à travers une frontière binaire ou une bibliothèque dynamique ;
- inspectez les symboles avec `nm -C`, `objdump -T`, `ldd` et `readelf -d` ;
- activez `-Wl,--as-needed`, `-Wl,-z,relro,-z,now` et le cas échéant `-fstack-protector-strong` selon votre politique de sécurité, en mesurant le coût.

**Lire les symboles et l'ABI.** `nm -C build/hft_demo | head` liste les symboles du binaire ; `nm -C build/libhft_core.a` montre les objets de la bibliothèque statique. Un `T` signifie fonction définie dans le code, `U` un symbole référencé mais non défini dans cet objet (résolu par l'édition de liens), `D`/`B` des variables initialisées/non initialisées, `W` un symbole faible (souvent `inline`/template). Le suffixe `-C` démangle les noms C++ : sans lui, `hft::notionnel(std::uint32_t, long)` apparaît sous forme `_ZN3hft9notionnelEjl`. Pour un `extern "C"`, le nom reste `notionnel`. `ldd build/hft_demo` montre les bibliothèques dynamiques (`libstdc++`, `libc`, `libpthread`) et leurs chemins ; `readelf -d` détaille les dépendances, les rpaths et les flags (`BIND_NOW`, `RELRO`). `objdump -T` liste les symboles dynamiques attendus/fournis. En cas d'erreur de liaison, comparez le nom non résolu (`nm -u`) avec les définitions réellement compilées : un namespace, une signature (`const` sur un paramètre par valeur ne change rien au type, mais `const T&` si) ou un `extern "C"` oublié suffit à créer deux symboles différents.

**ABI et hot path** : une fonction virtuelle, un appel via pointeur de fonction ou une bibliothèque dynamique peut empêcher l'inlining et ajouter une indirection. Gardez les frontières stables aux bords (réseau, stockage, plugins) et les composants chauds dans des unités compilées ensemble, avec LTO si les mesures le justifient.

## 1.4 Qualité automatique : warnings, sanitizers, analyse statique et tests

La chaîne minimale d'un projet C/C++ sérieux :

- compilation avec `-Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror` en CI ;
- tests unitaires et tests de propriétés/fuzzing sur les parseurs ;
- ASan + UBSan sur les tests fonctionnels ;
- TSan sur les tests concurrents ;
- `clang-tidy` ou `cppcheck` pour les règles de style, de durée de vie et de sécurité ;
- `clang-format` pour un formatage déterministe ;
- `gdb`/`lldb` avec symboles de debug pour les analyses post-mortem ;
- tests de non-régression de performance (voir module 8), séparés des tests fonctionnels pour éviter le bruit.

Exemple de configuration minimale de `clang-tidy` :

```yaml
Checks: >-
  bugprone-*,
  cppcoreguidelines-*,
  performance-*,
  modernize-*,
  -modernize-use-trailing-return-type,
  -cppcoreguidelines-avoid-magic-numbers
WarningsAsErrors: '*'
HeaderFilterRegex: 'src/.*'
```

Une règle importante : **ne corrigez pas un warning par un cast silencieux ou un `#pragma` sans comprendre**. Un `reinterpret_cast` qui masque un problème d'alignement ou un `memcpy` sur un type non trivial peut produire un comportement indéfini.

## 1.5 CI/CD, cache et artefacts

Une pipeline C/C++ typique comporte des étapes indépendantes et ordonnées :

1. **Lint et format** : `clang-format --dry-run --Werror`, `clang-tidy`, analyse de licence.
2. **Build** : configurations `Release`, `ASan/UBSan`, `TSan` sur un cache de compilation.
3. **Tests** : unitaires, intégration, fuzzing court, tests de reproductibilité.
4. **Benchmarks** : microbenchmarks stables sur un runner dédié, comparaison à une baseline.
5. **Packaging** : archive ou paquet (`.deb`, conteneur, tarball), manifeste de dépendances, SBOM (CycloneDX/SPDX).
6. **Signature et publication** : signature de l'artefact (Sigstore/cosign, GPG ou solution interne), hash publié, changelog.

Les caches accélèrent le build mais sont une surface d'attaque : ne cachez pas des dépendances non vérifiées sans clé de cache liée au hash du lockfile, et ne publiez jamais un cache accessible en écriture à des contributions non fiables. Les *artefacts* doivent être immuables et identifiés par un hash, pas par un tag mutable.

Exemple de principe de pipeline :

```yaml
name: cpp-ci
on: [push, pull_request]
jobs:
  build-test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        preset: [release, asan]
    steps:
      - uses: actions/checkout@v4
      - run: cmake --preset ${{ matrix.preset }}
      - run: cmake --build --preset ${{ matrix.preset }}
      - run: ctest --preset ${{ matrix.preset }} --output-on-failure
```

**Lecture du pipeline YAML.** `on: [push, pull_request]` déclenche le workflow sur les poussées et les PR ; `jobs.build-test` définit un job ; `matrix.preset: [release, asan]` crée deux exécutions parallèles, une par configuration, accessibles par `${{ matrix.preset }}` ; `steps` s'exécutent dans l'ordre. `actions/checkout@v4` récupère le dépôt, puis chaque `run:` lance une commande shell. En production, épinglez les actions par SHA (pas par tag mutable), utilisez un runner dédié pour les benchmarks, et ne donnez pas au job de PR les secrets de publication : un job de build non fiable ne doit pas pouvoir signer ou publier un artefact. `--preset` lit les configurations dans `CMakePresets.json` : versionnez ce fichier pour que la CI et le poste local compilent exactement pareil.

Ce YAML est un squelette : en production, épinglez les actions par SHA, utilisez un runner dédié pour les benchmarks, et ne donnez pas au job de PR les secrets de publication.

## 1.6 TP 1 — Projet CMake, CI locale et chaîne de qualité

**Objectif** : créer un projet minimal `cpp-hft-lab` avec une bibliothèque `hft_core`, un exécutable de démonstration et des tests, puis le compiler dans deux configurations.

**Étapes** :

1. Créez `include/order.hpp`, `src/order.cpp`, `src/main.cpp`, `tests/order_test.cpp` et un `CMakeLists.txt` inspiré de la section 1.1.
2. Implémentez une fonction `std::int64_t notionnel_cents(std::uint32_t quantite, std::int64_t prix_cents)` avec validation des bornes (retourne `-1` ou un `Result` si négatif).
3. Ajoutez un test qui vérifie les cas normaux, quantité nulle et produit proche de la limite de `int64_t`.
4. Compilez avec le preset `release` puis le preset `asan`, exécutez `ctest` dans les deux cas.
5. Ajoutez un `clang-tidy` minimal et corrigez tous les warnings ; ajoutez un formatage `clang-format`.
6. Mesurez `sha256sum build/hft_demo` après deux builds propres avec les mêmes options ; vérifiez si les binaires sont identiques.

**Critères de réussite** :

- aucun warning avec `-Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror` ;
- tests verts en Release et en ASan/UBSan ;
- le binaire de test TSan compile et passe sur un test concurrent minimal ;
- le rapport indique les flags, versions de compilateur/CMake/Ninja, hash des binaires et limites de reproductibilité observées.

## 1.7 Vérifiez votre compréhension

1. Pourquoi un `assert` qui appelle une fonction métier est-il dangereux en Release ?
2. Quelle est la différence entre `-O3` et `-DNDEBUG` ? Pourquoi ne faut-il pas les confondre ?
3. Pourquoi un build avec `-march=native` peut-il fonctionner sur la machine de développement et échouer en production ?
4. Pourquoi ASan et TSan ne doivent-ils pas être utilisés ensemble ni pour mesurer la latence ?
5. Quels éléments doivent figurer dans un manifeste d'artefact reproductible ?
6. Expliquez le risque d'un cache CI partagé entre branches non fiables.

**Éléments de réponse**

1. Car en `NDEBUG`, la macro `assert` est supprimée : l'appel n'est plus exécuté. Un invariant métier disparaît silencieusement.
2. `-O3` choisit le niveau d'optimisation ; `-DNDEBUG` supprime les assertions. Un code peut être très optimisé tout en gardant ses assertions en Debug, ou désactiver les assertions sans changer l'optimisation.
3. Le compilateur peut émettre des instructions spécifiques à l'architecture locale (AVX-512, extensions) que le CPU de production ne supporte pas. Utilisez `-march=x86-64-v2`/`v3` selon votre parc ou compilez sur la machine cible.
4. ASan et TSan utilisent des runtime et des transformations incompatibles ; leurs coûts mémoire et temporels rendent toute mesure de latence non représentative. Utilisez-les pour la correction, puis un build Release pour la mesure.
5. Version du compilateur et de la libc, flags de compilation, hash du commit, hash des dépendances, hash de l'artefact, recette de build et éventuellement SBOM et signature.
6. Une branche ou une PR peut empoisonner le cache avec un artefact malveillant ou corrompu, réutilisé ensuite par une branche de confiance. Liez la clé de cache au commit/lockfile et isolez les caches en écriture.
