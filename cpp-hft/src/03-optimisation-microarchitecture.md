# Module 3 : Optimisation, compilateur et microarchitecture

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Optimiser en C/C++ ne consiste presque jamais à remplacer `i++` par `++i`. Les gains significatifs viennent de la réduction du travail, de la suppression des allocations et des copies, de la localité, de la prédictibilité des branches et de l'exploitation du parallélisme matériel. Le compilateur fait une grande partie du travail, mais seulement quand il peut prouver que la transformation est légale : comportement indéfini, aliasing, exceptions et appels externes limitent son champ d'action.

## 2. L'intuition

> **À retenir** : le compilateur optimise ce qu'il peut prouver ; l'UB et l'aliasing limitent son travail. Mesurez d'abord, supprimez branches imprévisibles, indirections et copies, puis envisagez SIMD ou PGO avec un désassemblage et des compteurs matériels à l'appui. Un gain non mesuré et non vérifié n'existe pas.

## 3. La construction mentale

![Carte du chapitre : Module 3 : Optimisation, compilateur et microarchitecture](assets/parcours/03-optimisation-microarchitecture.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Ce que fait le compilateur**
- **Branches, prédiction et code sans branche**
- **Indirections, virtual et dispatch statique**
- **SIMD, boucles et désassemblage**

## 4. Le mécanisme réel

### Ce que fait le compilateur

À `-O2`, GCC et Clang suppriment le code mort, propagent les constantes, placent les variables en registres, déroulent certaines boucles et éliminent les allocations inutiles. `-O3` ajoute de l'inlining et de la vectorisation. `-flto` (*Link-Time Optimization*) optimise entre unités de compilation ; `-fprofile-generate` puis `-fprofile-use` (**PGO**, *Profile-Guided Optimization*) guident l'inlining et le layout à partir d'un profil d'exécution réel. Une fonction marquée `[[likely]]`/`[[unlikely]]` ou via `__builtin_expect` documente une probabilité, mais ne remplace pas un profil. `__attribute__((noinline))` interdit l'inlining, utile pour retrouver une fonction dans le désassemblage ou mesurer un appel réel.

Un exemple simple le montre : une boucle qui somme `data[i] * 3` sur 1 024 entiers vaut `3 × (1023 × 1024 / 2) = 1 571 328`. Avec `-O3`, le compilateur peut remplacer la multiplication par des additions et décalages, ou vectoriser ; avec `-O3 -march=native`, il peut produire des instructions AVX2 ou AVX-512. La même source donne donc des binaires différents. Le piège majeur du microbenchmark naît ici : si le résultat n'est pas utilisé, une écriture dans une variable locale non lue ou une boucle sans effet observable peut être supprimée purement et simplement. Le temps mesuré devient alors celui du vide. Pour éviter cela, accumulez un résultat, imprimez-le ou rendez-le dépendant d'une entrée, et vérifiez le désassemblage.

Autre limite du compilateur : l'**aliasing**. Si deux pointeurs peuvent désigner la même zone, il ne peut pas réordonner les écritures ni vectoriser certaines boucles. Les qualificateurs `restrict` en C ou `__restrict` en C++ promettent que les zones ne se recouvrent pas ; cette promesse est un contrat que vous devez respecter sous peine de résultat faux. Enfin, le comportement indéfini est un permis d'optimiser : un débordement signé ou un accès hors bornes autorise le compilateur à supposer qu'il ne se produit jamais. Corrigez d'abord l'UB, mesurez ensuite.

Le flux **PGO** mérite d'être connu dans l'ordre : compiler avec `-fprofile-generate`, exécuter une charge représentative (pas un test unitaire), reconstruire avec `-fprofile-use` et le fichier de profil produit. Le compilateur utilise alors les compteurs de branches réels pour choisir les chemins chauds, l'inlining et le layout du code. Un profil non représentatif peut dégrader le binaire sur un autre motif de trafic : documez la charge de référence et conservez-la avec le profil. **LTO** pose un problème similaire de périmètre : il optimise entre unités compilées ensemble, ce qui suppose que la bibliothèque globale est visible à la liaison ; il augmente aussi le temps de build et peut révéler des violations ODR (*One Definition Rule*, deux définitions différentes du même symbole dans des unités distinctes). Activez-le avec mesure et vérifiez que les symboles exportés restent stables si le binaire est lié dynamiquement.

### Branches, prédiction et code sans branche

Une **branche** est un saut conditionnel (`if`, boucle, `switch`). Le processeur prédit son résultat ; une prédiction correcte est quasi gratuite, une **mauvaise prédiction** coûte typiquement 15 à 30 cycles, car le pipeline doit être vidé et rechargé. Les motifs réguliers (une condition presque toujours vraie, des messages majoritairement du même type) sont bien prédits ; les décisions aléatoires (risque, filtrage sur des valeurs uniformes) sont mal prédites. La parade locale consiste à supprimer la branche par du **code sans branche** (*branchless*) : calculer un masque entier et l'appliquer.

Le motif classique : pour additionner `v` si `v > 100`, la version branchée utilise `if (v > 100) total += v;`. La version sans branche calcule `masque = -(v > 100)` (0 ou `0xFFFFFFFF` en 32 bits non signés), puis `total += v & masque;`. Le résultat est identique, sur `{50, 150, 20, 300, 80}`, les deux donnent `450`, mais la seconde exécute toujours le masquage sans saut. Elle n'est pas toujours plus rapide : elle calcule les deux côtés, consomme des instructions et peut être moins lisible. Mesurez sur une distribution représentative avant de l'adopter.

| Technique | Quand l'utiliser | Risque |
|---|---|---|
| `[[likely]]` / `__builtin_expect` | après profil, motif stable | n'améliore guère un prédicteur déjà bon |
| code sans branche (masque) | condition imprévisible, calcul simple | travail inutile si le cas est rare |
| trier ou regrouper les messages | par type ou instrument | coût du tri, latence supplémentaire |
| table de correspondance | petit ensemble, index borné | accès mémoire, cache froid |
| `switch` dense | enum fermée, compilateur -> saut | mauvaise prédiction si aléatoire |

Un piège : transformer une branche en table de dispatch peut remplacer un saut mal prédit par un accès mémoire et une indirection. Le gain n'est pas garanti. Autre piège : le code sans branche avec `-(v > 100)` repose sur la conversion du booléen en entier puis sur l'arithmétique non signée modulo `2^32` ; c'est défini pour un type non signé, mais peu lisible. Isolez ces motifs dans une fonction nommée et documentez l'invariant. Enfin, le prédicteur matériel apprend les motifs locaux : un `if` qui semble aléatoire peut devenir prévisible si les données arrivent groupées. La mesure sur le flux réel reste le seul juge.

### Indirections, virtual et dispatch statique

Un appel virtuel coûte un chargement de pointeur de vtable, une branche indirecte et empêche souvent l'inlining : le compilateur ne connaît pas la cible à la compilation. Sur un chemin critique, on remplace le polymorphisme d'exécution par du **dispatch statique** quand le type est connu à la compilation : templates et politiques. Un exemple : deux politiques sans héritage `PolitiqueA` (`x * 2`) et `PolitiqueB` (`x * 3 + 1`) exposant la même méthode `calcul`. Un template `appliquer<Politique>(p, x)` génère deux fonctions distinctes où l'appel est direct et inline ; `appliquer(a, 10)` rend `20` et `appliquer(b, 10)` rend `31`.

Le coût du dispatch statique est la taille du binaire et le temps de compilation : chaque type instancié duplique le code. Si le choix n'est connu qu'à l'exécution, plusieurs options se classent par coût croissant : une **variante fermée** (`std::variant` ou `enum` + `switch`) quand l'ensemble des types est petit ; une **table de fonctions** dimensionnée au petit ensemble ; un `virtual` hors de la boucle chaude ; un `std::function` (qui peut allouer et ajoute une indirection) uniquement quand la flexibilité est indispensable. Dans un moteur HFT, les stratégies, codecs et allocateurs sont souvent choisis au démarrage ou à la compilation, ce qui rend le template pertinent ; à l'inverse, un composant configurable dynamiquement gagne à payer une seule indirection au démarrage plutôt qu'une par message.

| Mécanisme | Indirection | Inlining | Taille / flexibilité |
|---|---|---|---|
| template / politique | aucune | oui | code dupliqué par type |
| `std::variant` + `std::visit` | saut fermé | parfois | ensemble de types fixé |
| table de fonctions | pointeur | rarement | petit ensemble borné |
| `virtual` | vtable | non | extensible, coût par appel |
| `std::function` | effacement de type | non | peut allouer, coûteux |

Le piège : ajouter des templates partout pour « aller plus vite » sans mesurer. Un excès d'instanciations gonfle le binaire, dégrade l'I-cache et ralentit les builds ; un `virtual` caché dans un getter appelé par message peut, lui, coûter plus cher qu'une indirection hors boucle. Choisissez selon la fréquence d'appel, la stabilité des types et la taille mesurée avec `size` ou `bloaty`.

### SIMD, boucles et désassemblage

Le **SIMD** (*Single Instruction Multiple Data*) traite plusieurs valeurs en une instruction : SSE, AVX2 (8 entiers 32 bits ou 4 entiers 64 bits par registre), AVX-512, NEON sur ARM. Le compilateur auto-vectorise les boucles simples quand il peut prouver l'absence de dépendances entre itérations et d'aliasing. Des bornes connues, des données contiguës et des pointeurs `__restrict` facilitent cette preuve. Exemple : une boucle `out[i] = in[i] * facteur` sur 1 024 entiers avec `-O3 -march=x86-64-v3` peut devenir une série d'instructions AVX2 ; le résultat reste `21` pour `in` rempli de 7 et un facteur 3.

Pour écrire des intrinsics explicites (`_mm256_loadu_si256`, `_mm256_add_epi32`, `_mm256_store_si256`), isolez-les dans une fonction dédiée et prévoyez un repli scalaire. Une fonction `target("avx2")` ne doit être appelée qu'après vérification `__builtin_cpu_supports("avx2")`, sinon `SIGILL` sur un CPU plus ancien. Attention à l'alignement : `loadu` accepte des adresses non alignées, les variantes alignées exigent 32 octets ; un `store` aligné sur un tampon non aligné est un comportement indéfini. Préférez `alignas(32)` local ou des charges non alignées. N'utilisez AVX-512 que si la fréquence, le downclocking et le parc matériel sont vérifiés.

Avant de vectoriser, réduisez les accès mémoire : parcours séquentiel, **tuilage** (*blocking*) pour rester dans le cache, suppression des dépendances de données, évitement des écritures dans des tableaux lointains. Le **préchargement** logiciel (`__builtin_prefetch`) peut masquer une latence quand l'adresse future est connue d'avance, mais peut aussi polluer le cache ou coûter des instructions inutiles ; mesurez. Le désassemblage (`objdump -d -M intel`, `perf annotate`) et `perf stat` avec `cycles`, `instructions`, `branches`, `branch-misses`, `cache-misses` montrent ce qui a réellement été généré. Un microbenchmark doit fixer le CPU (`taskset -c`), chauffer les caches, répéter et empêcher l'élimination du travail ; un `perf stat` sur 1 ms mesure surtout le démarrage.

## 5. L'application

**Objectifs du chapitre**

- Comprendre ce que fait réellement le compilateur avec `-O2`, `-O3`, LTO, PGO et l'inlining.
- Identifier les coûts de branchement, d'indirection, de virtual dispatch et d'aliasing.
- Concevoir des structures et boucles vectorisables, et utiliser SIMD avec discernement.
- Lire un désassemblage et relier les optimisations aux compteurs matériels.
- Mesurer un gain sans tomber dans les pièges du microbenchmark.

**Mise en pratique guidée**

- **3.6 TP 3 : Microbenchmark d'un parseur et d'un matching** — comparer plusieurs implémentations d'une opération simple sur des messages d'ordres et expliquer les écarts avec le désassemblage et `perf`.

## 6. La vérification

1. Pourquoi `-O3` peut-il révéler un bug qui ne se manifestait pas avec `-O0` ?
2. Quel est l'effet d'un appel virtuel dans une boucle chaude sur l'inlining et la prédiction ?
3. Pourquoi `restrict`/`__restrict` peut-il aider le compilateur, et quel contrat impose-t-il ?
4. Pourquoi une fonction intrinsics AVX2 doit-elle être testée sur le CPU cible et avec un fallback ?
5. Comment vérifier qu'une optimisation n'a pas simplement fait disparaître le travail mesuré ?

<details>
<summary>Réponses</summary>

1. Le compilateur exploite le comportement indéfini pour optimiser : un débordement signé, un accès hors borne ou un aliasing interdit peut produire un code différent. `-O0` masque parfois le bug.
2. Il empêche l'inlining, introduit une branche indirecte et charge la vtable ; la prédiction peut échouer si plusieurs types alternent. Le coût dépend du nombre de cibles et du contexte.
3. Il promet que deux pointeurs ne désignent pas la même zone mémoire ; si la promesse est violée, le code a un comportement indéfini. Il aide la vectorisation et la réorganisation des accès.
4. Certains CPU n'ont pas AVX2/AVX-512 ; exécuter l'instruction provoque `SIGILL`. Utilisez une détection de fonctionnalité et une implémentation de repli.
5. Stockez et imprimez une somme de contrôle, comparez avec une version non optimisée, désassemblez et vérifiez que la boucle est présente ; utilisez `volatile` ou des barrières uniquement dans le banc.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre ce que fait réellement le compilateur avec `-O2`, `-O3`, LTO, PGO et l'inlining.
> - Identifier les coûts de branchement, d'indirection, de virtual dispatch et d'aliasing.
> - Concevoir des structures et boucles vectorisables, et utiliser SIMD avec discernement.
> - Lire un désassemblage et relier les optimisations aux compteurs matériels.
> - Mesurer un gain sans tomber dans les pièges du microbenchmark.

**Durée** : 4 h · **Prérequis** : modules 1 et 2 · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

**Prérequis et vocabulaire.** Ce module suppose que vous savez lire du C++ moderne (`const`, références, templates simples) et que vous avez déjà compilé avec `-O2`/`-O3`. Vocabulaire : *optimisation* (transformation sémantiquement équivalente qui réduit cycles, taille ou bande passante), *inlining* (remplacement d'un appel par le corps de la fonction), *LTO* (*Link-Time Optimization*, optimisation entre unités de compilation), *PGO* (*Profile-Guided Optimization*, optimisation guidée par un profil d'exécution), *aliasing* (deux pointeurs qui désignent la même zone), *vectorisation* (traitement de plusieurs valeurs en une instruction SIMD), *SIMD* (*Single Instruction Multiple Data*), *désassemblage* (code assembleur lisible par l'humain), *UB* (comportement indéfini), *branche* (`if`, saut conditionnel) et *prédiction de branche* (mécanisme matériel qui devine le chemin). Le chapitre **Lire du code C/C++** fournit la lecture des types et opérateurs ; ici on apprend à lire le **code machine** et les décisions du compilateur.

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

**Lecture guidée.** `__attribute__((noinline))` est une extension GCC/Clang qui interdit au compilateur d'intégrer `traiter` dans `main` : utile pour trouver la fonction dans le désassemblage, ou pour mesurer un appel réel. La signature `const std::int64_t* data, std::size_t n` reçoit un pointeur vers des données const et une taille ; le contrat implicite est que `data[0..n-1]` est lisible, ce que l'appelant doit garantir. La boucle `for (std::size_t i = 0; i < n; ++i) total += data[i] * 3;` accumule une multiplication par 3 ; `-O3` peut la transformer en additions/décalages ou en instructions SIMD si les bornes et l'absence de débordement signé le permettent. Attention : ici `total` est signé et peut déborder si `n` et `data[i]` sont grands, ce qui serait un comportement indéfini ; pour un vérificateur strict, utilisez un entier non signé ou bornez les valeurs. Dans `main`, `constexpr std::size_t n = 1024;` est une constante de compilation, `std::int64_t data[n];` est un tableau de pile, la boucle l'initialise à `0..1023`. La somme vaut `3 * (1023 * 1024 / 2) = 1 571 328`. Le programme affiche ce nombre sans autre texte :

```text
1571328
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

**Lecture guidée.** `filtrer_branche` parcourt le vecteur par valeur (`auto v` copie un `uint32_t` de 4 octets) et additionne seulement les éléments `> 100`. La branche `if (v > 100)` est bien prédite si la distribution est régulière, mal prédite si elle est aléatoire. `filtrer_sans_branche` calcule `-(v > 100)` : le booléen est converti en `0` ou `1`, puis son opposé en `0` ou `0xFFFFFFFF` (complément à deux sur 32 bits non signés). `v & masque` donne `v` si la condition est vraie, `0` sinon ; `total += ...` additionne sans saut conditionnel. Le second code fait toujours le travail de masquage mais évite un saut mal prédit. Sur `{50, 150, 20, 300, 80}`, les deux versions sélectionnent `150 + 300 = 450`. L'affichage est :

```text
450 450
```

La conversion `static_cast<std::uint32_t>(-(v > 100))` repose sur la conversion d'un `bool` en entier puis sur l'arithmétique non signée modulo `2^32` : c'est défini pour `uint32_t`, mais reste subtil à lire. Écrivez une petite fonction nommée (`masque_si_vrai`) ou commentez l'invariant si ce motif apparaît dans du code de production.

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

**Lecture guidée.** `PolitiqueA` et `PolitiqueB` sont deux types sans relation d'héritage qui exposent la même méthode `calcul`. `template <typename Politique> std::int64_t appliquer(const Politique& p, std::int64_t x)` accepte n'importe quel type fournissant `calcul` : `T` est déduit à l'appel (`PolitiqueA` ou `PolitiqueB`), et le compilateur génère deux fonctions distinctes. Dans chacune, `p.calcul(x)` est un appel **direct** que le compilateur peut intégrer (inliner), sans vtable ni branche indirecte. `PolitiqueA::calcul(10)` rend `20` ; `PolitiqueB::calcul(10)` rend `3 * 10 + 1 = 31`. L'affichage est :

```text
20 31
```

Si vous ajoutiez une troisième politique utilisée dans un même binaire, vous auriez trois copies du code de `appliquer` ; si les types ne sont connus qu'à l'exécution, un `std::variant<PolitiqueA, PolitiqueB>` avec `std::visit` ou une vtable reste nécessaire. Le dispatch statique est donc un choix de conception : il échange de la flexibilité à l'exécution contre du code généré et un choix fait à la compilation. En HFT, les politiques (codec, stratégie, allocateur) sont souvent choisies au démarrage ou à la compilation, ce qui rend le template pertinent ; mesurez la taille du binaire (`size build/app`) avant de généraliser.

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

**Lecture guidée.** `std::int32_t* __restrict out` et `const std::int32_t* __restrict in` promettent au compilateur que les zones pointées ne se recouvrent pas ; sans cette promesse, écrire `out[i]` pourrait modifier `in[i+1]` et interdire la vectorisation. La boucle `for (std::size_t i = 0; i < n; ++i) out[i] = in[i] * facteur;` est un motif simple, sans dépendance entre itérations. Dans `main`, `std::vector<std::int32_t> in(1024, 7), out(1024);` crée deux vecteurs de 1024 entiers (taille fixée au démarrage, hors hot path), `in` rempli de `7`, `out` de zéros. L'appel `multiplier(out.data(), in.data(), in.size(), 3);` passe les pointeurs bruts et la taille ; `out.back()` vaut `21`. Compilé avec `-O3 -march=x86-64-v3`, la boucle peut devenir des instructions AVX2 ; sans options, elle reste scalaire mais le résultat est identique.

**Résultat attendu.**

```text
21
```

Avec `-O3 -march=x86-64-v3`, cette boucle peut utiliser AVX2. Pour écrire des intrinsics explicites, isolez-les derrière une fonction et une détection de support (`__builtin_cpu_supports("avx2")`) ou une compilation séparée par architecture. N'utilisez AVX-512 que si vous avez vérifié la fréquence, le downclocking et la disponibilité sur votre parc.

```cpp
#include <immintrin.h>
#include <cstdint>
#include <iostream>

__attribute__((target("avx2")))
static std::int32_t somme_avx2(const std::int32_t* p, std::size_t n) {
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
}

static std::int32_t somme_scalaire(const std::int32_t* p, std::size_t n) {
    std::int32_t total = 0;
    for (std::size_t i = 0; i < n; ++i) total += p[i];
    return total;
}

static std::int32_t somme(const std::int32_t* p, std::size_t n) {
    if (__builtin_cpu_supports("avx2")) {
        return somme_avx2(p, n);
    }
    return somme_scalaire(p, n);
}

int main() {
    __builtin_cpu_init();
    std::int32_t data[16];
    for (int i = 0; i < 16; ++i) data[i] = i;
    std::cout << somme(data, 16) << "\n";
    return 0;
}
```

**Lecture guidée du bloc AVX2.** `#include <immintrin.h>` apporte les intrinsics x86 (et les types `__m256i`). `__attribute__((target("avx2")))` autorise le compilateur à générer des instructions AVX2 dans `somme_avx2` même si l'unité est compilée sans `-mavx2` ; il ne faut donc pas entourer le corps d'un `#if defined(__AVX2__)`, car cette macro n'est pas définie sans option globale et le code AVX2 serait silencieusement retiré. À la place, `somme()` teste `__builtin_cpu_supports("avx2")` à l'exécution et appelle `somme_avx2` ou le repli `somme_scalaire` : appeler directement une fonction `target("avx2")` sur un CPU plus ancien provoquerait `SIGILL`. `__builtin_cpu_init()` initialise la détection CPU avant l'appel (utile surtout dans les constructeurs/ifunc, sans danger dans `main`). `_mm256_setzero_si256()` crée un registre de 8 entiers 32 bits à zéro. La boucle principale avance de 8 éléments (`i += 8`), charge 8 entiers non alignés avec `_mm256_loadu_si256` (le `u` signifie *unaligned* : pas d'exigence d'alignement 32 octets), additionne dans `acc` avec `_mm256_add_epi32`. `alignas(32) std::int32_t tmp[8];` garantit l'alignement nécessaire au store `_mm256_store_si256` ; sans `alignas(32)`, le store aligné serait un comportement indéfini. La boucle finale `for (; i < n; ++i)` traite les éléments restants (queue), indispensable si `n` n'est pas multiple de 8. Pour `data[i] = i` sur 16 éléments, la somme vaut `0+1+...+15 = 120`, que la version AVX2 ou le repli affiche :

```text
120
```

La fonction utilise `target("avx2")` et un dispatch runtime `__builtin_cpu_supports` avec fallback scalaire ; vous pouvez aussi compiler une unité dédiée avec `-mavx2` si vous acceptez un binaire réservé aux CPU AVX2. Ne mélangez pas intrinsics et accès non alignés sans vérifier les contraintes d'alignement (`loadu` accepte les accès non alignés, `load_si256` exige 32 octets).

## 3.5 Boucles, cache et désassemblage

Avant de vectoriser, réduisez les accès mémoire : parcourez les données séquentiellement, bloquez les boucles (tiling) pour rester dans le cache, évitez les dépendances de données et les écritures dans des tableaux lointains. Le **prefetch** logiciel (`__builtin_prefetch`) peut masquer une latence quand l'adresse future est connue d'avance, mais il peut aussi polluer le cache ou coûter des instructions inutiles. Mesurez.

`perf stat -e cycles,instructions,branches,branch-misses,cache-references,cache-misses` et `perf record -g` donnent une vue matérielle. Pour un microbenchmark, fixez le CPU (`taskset -c`), chauffez le cache et répétez. Un `perf stat` sur un programme de 1 ms est dominé par le démarrage ; mesurez une boucle de plusieurs centaines de milliers d'itérations et vérifiez la fréquence réelle.

## 3.6 TP 3 : Microbenchmark d'un parseur et d'un matching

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
<!-- DETAIL:FIN -->
