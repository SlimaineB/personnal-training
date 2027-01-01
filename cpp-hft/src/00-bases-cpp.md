# Les bases de C++ : passage au C++ moderne

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le C++ n'est pas « du C avec des classes ». Il ajoute des références, des constructeurs et destructeurs, la propriété exprimée par les types, des conteneurs, des templates et un modèle d'erreurs plus riche. Pour le HFT, l'objectif est double : écrire du code sûr, où les ressources se libèrent seules, et garder un contrôle fin sur ce qui est copié, alloué ou déplacé. Ce chapitre pose les fondations que les modules suivants supposent acquises.

## 2. L'intuition

> **À retenir** : en C++, la propriété se lit dans le type (RAII, `unique_ptr`, conteneurs), les copies se suppriment ou se déplacent explicitement, les vues ne possèdent rien et les erreurs se choisissent selon leur fréquence. Écrivez peu de destructeurs, beaucoup de types qui s'auto-libèrent, et gardez `new`/`delete` hors du code métier.

## 3. La construction mentale

![Carte du chapitre : Les bases de C++ : passage au C++ moderne](assets/parcours/00-bases-cpp.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Références, const, auto et portées**
- **Classes, RAII et propriété**
- **Conteneurs, vues, itérateurs et move**
- **Templates, erreurs et premiers pas concurrents**

## 4. Le mécanisme réel

### Références, const, auto et portées

Une **référence** est un alias obligatoire vers un objet existant : elle ne peut pas être nulle et ne se réassigne pas. Le paramètre `const T&` transmet un alias en lecture seule, sans copie : passer un `std::vector` de 100 000 éléments par `const&` coûte un pointeur, le passer par valeur copie un mégaoctet. Une référence qui survit à l'objet référencé est **pendante** et tout accès est indéfini : ne retournez jamais une référence vers une variable locale, ni vers un élément d'un `std::vector` susceptible d'être réalloué.

`auto` déduit le type de l'initialiseur en retirant les `const` de premier niveau et les références, comme la déduction de template. Il faut donc écrire la forme voulue : `auto x = prix;` copie, `const auto& r = prix;` observe sans copier, `auto& r = prix;` permet de modifier. Pour les types du domaine (prix, quantités, identifiants) préférez les types explicites de largeur fixe : un `auto` sur un `uint32_t` reste correct, mais cache l'unité et la largeur à la lecture. `constexpr` va plus loin que `const` : la valeur ou la fonction est calculable à la compilation, ce qui permet de l'utiliser comme taille de tableau ou dans un `static_assert`. Les quatre conversions nommées remplacent les casts C : `static_cast` pour une conversion vérifiée, `reinterpret_cast` pour réinterpréter des bits (à éviter), `const_cast` pour retirer `const` (rare et suspect), `dynamic_cast` pour le polymorphisme à l'exécution (coûteux).

Les **portées** suivent les accolades. Un nom interne masque un nom externe, qui redevient visible à la sortie du bloc. Les paramètres et les variables locales sont détruits en fin de portée dans l'ordre inverse de leur construction. Comprendre cet ordre évite deux erreurs fréquentes : utiliser un objet après sa destruction et dépendre de l'ordre d'initialisation de variables globales réparties entre fichiers.

### Classes, RAII et propriété

Une **classe** regroupe des données et des invariants. Le **constructeur** établit ces invariants à la création : une quantité non négative, un prix strictement positif, une taille de buffer valide : et le **destructeur** libère les ressources à la destruction. C'est le **RAII** (*Resource Acquisition Is Initialization*) : la ressource est acquise dans le constructeur et rendue dans le destructeur, y compris si une exception est levée plus tard. Un fichier, une socket, un verrou ou un bloc mémoire deviennent ainsi des objets dont la durée de vie est garantie par le compilateur. Pour libérer un descripteur POSIX, on enveloppe le `int` dans un `std::unique_ptr` avec un deleter personnalisé appelant `close` ; pour un verrou, on utilise `std::lock_guard` ou `std::unique_lock`.

La **règle de zéro** dit : si vos membres gèrent déjà leur propriété (`std::string`, `std::vector`, `std::unique_ptr`), n'écrivez ni destructeur, ni copie, ni affectation manuels. Si vous devez écrire un destructeur, il faut aussi traiter copie et déplacement (règle de trois ou de cinq) ou les supprimer avec `= delete`. Un constructeur à un argument qui pourrait être appelé implicitement mérite `explicit` : `Position p = 100;` doit être une erreur, pas une conversion silencieuse. Si une classe sert de base polymorphe et que des objets dérivés sont détruits via un pointeur de base, le destructeur doit être `virtual`, sinon la partie dérivée n'est pas détruite : fuite et comportement indéfini.

Côté propriété, trois pointeurs intelligents suffisent au quotidien : `std::unique_ptr<T>` possède seul et se déplace, `std::shared_ptr<T>` partage la propriété par comptage de références (coûteux, atomique, à réserver aux cas où la durée de vie est réellement partagée), `std::weak_ptr<T>` observe un `shared_ptr` sans le maintenir en vie. En HFT, `unique_ptr` est le choix par défaut pour les ressources hors hot path ; `shared_ptr` est suspect dans une boucle chaude à cause de son comptage atomique et de son allocation de contrôle. `new` et `delete` nus disparaissent presque toujours au profit de ces types ou de conteneurs.

### Conteneurs, vues, itérateurs et move

La bibliothèque standard fournit `std::array` (taille fixe, stockage dans l'objet, aucune allocation), `std::vector` (tableau dynamique contigu), `std::string`, `std::span` (vue non propriétaire sur une zone contiguë, C++20), `std::string_view`, `std::map` (arbre ordonné, O(log n), peu local) et `std::unordered_map` (table de hachage, O(1) moyen, nœuds alloués). Le choix dépend de trois questions : la complexité attendue, la localité mémoire et le nombre d'allocations. Pour un buffer chaud, `std::array` et `std::span` sont les briques naturelles : le premier possède les octets sans tas, le second les observe sans copie. Une **vue** ne prolonge pas la durée de vie de son buffer : si le `vector` sous-jacent est détruit, réalloué ou déplacé, la vue devient pendante.

Un **itérateur** désigne une position dans un conteneur ; les algorithmes standard travaillent sur une paire `[début, fin)`, où `fin` n'est jamais déréférencé. Toute modification structurelle peut invalider les itérateurs : un `push_back` qui réalloue un `vector` invalide tout, un `erase` invalide l'élément effacé et les suivants. Les **lambdas** `[captures](paramètres) { corps }` capturent par copie `[x]`, par référence `[&x]` ou par défaut `[=]`/`[&]`. Une capture par référence ne doit pas survivre à la variable capturée ; une capture par copie d'un gros conteneur coûte cher. Dans un `vector` de threads, capturez par référence les objets partagés et par copie les indices de boucle, sinon plusieurs threads lisent la même valeur finale.

Le **déplacement** (*move*) transfère une ressource au lieu de la dupliquer. `std::move(x)` ne déplace rien par lui-même : il convertit `x` en référence rvalue pour sélectionner le constructeur de déplacement. Après un déplacement, l'objet reste valide mais son contenu est indéterminé : un `std::unique_ptr` devient nul, une `std::string` peut être vide, mais on ne lit plus sa valeur métier. `std::vector` déplace ses éléments lors d'une réallocation si leur constructeur de déplacement est `noexcept` ; sinon il copie pour préserver la garantie forte en cas d'exception. D'où l'importance de marquer `noexcept` un déplacement qui ne peut pas échouer. `reserve` et `emplace_back` évitent respectivement les réallocations et les temporaires inutiles. Attention au piège classique : `return std::move(local);` empêche l'élision de copie et ralentit le retour. Un autre piège est le déplacement d'un objet `const` : un constructeur de déplacement prend un `T&&`, mais un `const T` ne peut pas être lié à `T&&`, donc le compilateur retombe silencieusement sur la copie.

La **sécurité exceptionnelle** guide les choix de mouvement : si une opération de `vector` qui grandit échoue en cours de route, le conteneur doit rester dans un état valide. C'est pourquoi `std::vector` préfère copier des éléments dont le déplacement n'est pas `noexcept`, et pourquoi marquer `noexcept` un déplacement qui ne peut pas échouer est une optimisation réelle et pas seulement une annotation. Le **strong guarantee** (en cas d'échec, l'état reste celui d'avant) est plus coûteux que le **basic guarantee** (l'état reste valide mais indéterminé) ; pour du code métier, choisissez explicitement le contrat de chaque fonction qui modifie un état. Enfin, `std::string` et `std::vector` peuvent allouer lors d'une copie : dans le hot path, préférez les vues et les buffers pré-alloués du chapitre 5.

| Opération | Coût typique | Usage |
|---|---|---|
| copie d'un `vector` de N éléments | O(N), nouvelle allocation | rare, explicite |
| déplacement d'un `vector` | O(1), transfert du pointeur | retour, insertion dans un conteneur |
| `const T&` en paramètre | O(1), aucune copie | lecture de gros objets |
| `std::span` / `std::string_view` | O(1), vue non propriétaire | API de lecture sans copie |
| `push_back` sans `reserve` | réallocations amorties, copies/déplacements | croissance dynamique hors hot path |

### Templates, erreurs et premiers pas concurrents

Un **template** produit du code pour plusieurs types sans indirection à l'exécution : `template <typename T> T max(T a, T b)` est instancié à la compilation pour chaque type utilisé. Les **concepts** C++20 (`std::integral`, `std::copyable`, `requires`) expriment les prérequis et améliorent les messages d'erreur. Un template n'existe pas comme code compilé avant son instanciation : sa définition complète doit être visible, ce qui explique qu'ils vivent dans les en-têtes. Le coût est la taille du binaire et le temps de compilation si les instanciations se multiplient. En HFT, les templates servent surtout au dispatch statique de politiques (codec, stratégie, allocateur) pour éviter les appels virtuels dans les boucles chaudes.

Pour les erreurs, trois mécanismes coexistent. L'**exception** est réservée aux cas rares ou impossibles dans le cours normal (configuration invalide au démarrage, allocation échouée, invariant cassé) ; elle a un coût nul tant qu'elle n'est pas lancée, mais son lancement déroule la pile et peut allouer. Ne la laissez jamais traverser une frontière `extern "C"`, et ne lancez jamais depuis un destructeur, implicitement `noexcept` : une exception qui en sort appelle `std::terminate`. `std::optional<T>` représente « une valeur ou rien » sans détail d'erreur, utile pour une recherche ou une lecture facultative. Le **code d'erreur typé**, une `enum class ParseError` ou un `Result`, est le choix des parseurs, des appels système et des frontières réseau : le coût est borné et l'appelant doit décider. À la frontière POSIX, la convention est un retour `-1` (ou `NULL`) avec `errno` positionné, testé immédiatement.

Enfin, le premier contact avec la concurrence tient en trois objets : `std::thread` lance un thread, `std::atomic` rend une opération indivisible, `std::mutex` protège une section critique via un verrou RAII. Un thread doit toujours être relié : `join()` attend sa fin, un thread détaché qui touche des objets locaux crée une référence pendante ou une data race. `std::jthread` (C++20) se joint automatiquement et accepte un jeton d'arrêt. Un compteur atomique partagé par quatre threads incrémentant chacun 1 000 fois rend exactement `4000` ; un `int` ordinaire donnerait une data race, donc un comportement indéfini même si le résultat semble parfois correct. Le module 8 détaille les ordres mémoire et les files sans verrou.

## 5. L'application

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Reformulez le problème traité par ce chapitre en trois phrases.
2. Donnez un exemple chiffré qui montre le mécanisme principal.
3. Citez deux pièges ou limites et la manière de les vérifier.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce chapitre prolonge les bases de C pour amener jusqu'à un C++ moderne, sûr et lisible. C++ n'est pas « C avec des classes » : il apporte des références, des constructeurs et destructeurs, la propriété exprimée par des types, la bibliothèque standard, les templates et un modèle mémoire plus riche. Les exemples se compilent avec `g++ -std=c++20 -Wall -Wextra -Wpedantic`.

**Prérequis et vocabulaire.** Il faut savoir lire un programme C simple (types, tableaux, pointeurs, `struct`, compilation séparée, pile et tas). Les termes suivants reviennent dans tout le chapitre et dans les modules : *objet* (une zone mémoire typée et sa durée de vie), *référence* (alias obligatoire d'un objet existant), *valeur* / *lvalue* (objet nommé et adressable) et *rvalue* (valeur temporaire), *constructeur* (code qui établit les invariants à la création), *destructeur* (code qui libère à la destruction), *RAII* (acquisition d'une ressource dans un constructeur, libération dans le destructeur), *propriété* (quel objet est responsable de la libération), *surcharge* (même nom, paramètres différents), *template* (code paramétré par un type ou une valeur), *lambda* (fonction anonyme avec captures), *itérateur* (objet qui désigne une position dans un conteneur), *move* (transfert de ressource au lieu d'une copie) et *exception* (propagation d'une erreur hors du flot normal). Le chapitre **Lire du code C/C++ : méthode et syntaxe** donne la grammaire de lecture et la méthode en 7 étapes : gardez-le ouvert en parallèle si une ligne `std::` ou un `template` vous arrête.

Chaque exemple de ce chapitre est suivi d'une lecture pas à pas et du résultat attendu. Compilez-le vous-même avant de lire la sortie : c'est le moyen le plus fiable de distinguer ce que vous croyez comprendre de ce que le compilateur comprend.

## CPP.1 Compiler du C++ et choisir ses outils

Un programme C++ se compile généralement avec `g++` ou `clang++`. Utilisez un standard explicite (`-std=c++20`), des avertissements stricts et des sanitizers en test. Les fichiers d'en-tête standard n'ont pas de suffixe `.h` (`<vector>`, `<string>`, `<cstdint>`), alors que les en-têtes C compatibles existent en version C++ (`<cstdio>`, `<cstring>`).

```cpp
#include <cstdint>
#include <iostream>
#include <string>

int main() {
    const std::string symbole = "AAPL";
    const std::int64_t prix_cents = 15025;
    std::cout << symbole << " " << prix_cents / 100 << "."
              << (prix_cents % 100) / 10 << (prix_cents % 10) << " EUR\n";
    return 0;
}
```

Compilation : `g++ -std=c++20 -Wall -Wextra -Wpedantic -O2 bonjour.cpp -o bonjour`. En C++, préférez `nullptr` à `NULL`, `static_cast` aux conversions C, et les conteneurs standard aux tableaux nus tant que le coût mémoire et les performances sont acceptables.

**Lecture pas à pas.**

1. `#include <cstdint>` rend disponibles `std::int32_t`, `std::int64_t`, etc. ; `#include <iostream>` rend `std::cout` et `std::cerr` ; `#include <string>` rend `std::string`.
2. `int main()` est le point d'entrée. Le type de retour `int` est le code rendu au shell (`0` = succès).
3. `const std::string symbole = "AAPL";` déclare une chaîne possédée par `main`, initialisée depuis une chaîne littérale. `const` promet qu'elle ne sera pas réassignée ; `std::string` gère elle-même sa mémoire.
4. `const std::int64_t prix_cents = 15025;` stocke un entier signé de 64 bits en centimes. Le suffixe `_cents` documente l'unité : en HFT, ne mélangez jamais centimes, unités et nanosecondes.
5. `std::cout << symbole << " " << prix_cents / 100 << "."` envoie successivement la chaîne, une espace, la division entière `15025 / 100 = 150`, puis un point. La division entre deux entiers tronque : pour afficher `150.25`, il faut calculer les centièmes séparément.
6. `(prix_cents % 100) / 10` donne le chiffre des dizaines (`2`) et `prix_cents % 10` le chiffre des unités (`5`). `<< "\n"` termine la ligne sans forcer de flush, contrairement à `std::endl`.
7. `return 0;` détruit automatiquement `symbole` puis rend `0` au système.

**Résultat attendu.**

```text
AAPL 150.25 EUR
```

### Chaîne de compilation, en-têtes et édition de liens

Le compilateur C++ travaille en quatre étapes : préprocesseur (`#include`, macros), compilation de chaque `.cpp` en objet `.o` (avec vérification des types), assemblage/liaison des objets et bibliothèques (`std::cout` vient de la bibliothèque standard), puis exécution. En pratique :

```text
g++ -std=c++20 -Wall -Wextra -Wpedantic -c bonjour.cpp -o bonjour.o
g++ bonjour.o -o bonjour
```

Un en-tête `.hpp`/`.h` contient des **déclarations** (types, prototypes, `inline`, templates) ; un `.cpp` contient les **définitions** de fonctions non `inline` et les variables globales. La règle ODR (*one definition rule*) interdit de définir deux fois un même symbole non `inline` dans un programme : d'où les gardes `#pragma once` dans les en-têtes, `inline` pour les fonctions définies dans un en-tête, et `extern` pour déclarer une variable globale définie dans un seul `.cpp`. `static` au niveau fichier donne une liaison interne (visible seulement dans l'unité de compilation). Pour exposer une fonction C à un appelant C, ou l'inverse, utilisez `extern "C"` : cela désactive le *name mangling* C++ qui encode les types de paramètres dans le nom du symbole. Le compteur d'exécution ou l'outil `nm -C` montre ces symboles (`T` défini, `U` à résoudre).

## CPP.2 Références, `const`, `auto` et portées

Une référence est un alias obligatoire vers un objet existant ; elle ne peut pas être nulle et ne se réassigne pas. `const T&` évite une copie sans donner le droit de modifier. `auto` déduit le type à partir de l'initialiseur ; utilisez-le pour les types longs et itérateurs, mais soyez explicite sur les types du domaine et les largeurs fixes.

```cpp
#include <cstdint>
#include <iostream>
#include <string>
#include <vector>

static void afficher(const std::string& nom, const std::vector<std::int64_t>& prix) {
    std::int64_t total = 0;
    for (const auto prix_unitaire : prix) {
        total += prix_unitaire;
    }
    std::cout << nom << ": " << total << " centimes\n";
}

int main() {
    std::vector<std::int64_t> prix{15000, 15025, 15050};
    afficher("AAPL", prix);
    return 0;
}
```

**Lecture pas à pas.**

- `static void afficher(...)` définit une fonction visible uniquement dans ce fichier. Le mot-clé `static` ici signifie *liaison interne*, pas « variable statique ».
- `const std::string& nom` et `const std::vector<std::int64_t>& prix` sont des **références const** : la fonction reçoit un alias des objets de l'appelant, sans copier le vecteur, et n'a pas le droit de les modifier. Sans `&`, `afficher("AAPL", prix)` copierait tout le vecteur.
- `std::int64_t total = 0;` est une variable locale sur la pile, détruite à la sortie de la fonction.
- `for (const auto prix_unitaire : prix)` parcourt le vecteur par valeur. Ici le type déduit est `std::int64_t` (une copie de 8 octets, peu coûteuse). Pour un objet plus gros, on écrirait `const auto& prix_unitaire` pour éviter la copie.
- `total += prix_unitaire;` additionne chaque prix. `prix` vaut `{15000, 15025, 15050}`, donc `total = 45250`.
- `std::cout << nom << ": " << total << " centimes\n";` affiche le nom, le total et l'unité.
- Dans `main`, `std::vector<std::int64_t> prix{15000, 15025, 15050};` construit un vecteur dynamique de trois éléments ; il est détruit à la fin de `main`.

**Résultat attendu.**

```text
AAPL: 45250 centimes
```

Une référence pendante (référence vers une variable locale détruite) est un comportement indéfini. Ne retournez jamais une référence vers une variable locale ni une référence vers un élément d'un `std::vector` qui peut être réalloué pendant son utilisation.

### Déduire sans se tromper : `auto`, `const` et `constexpr`

`auto` déduit le type exact de l'initialiseur en appliquant les règles de la déduction de template : les `const` de premier niveau et les références sont **retirés**. Écrivez donc la forme dont vous avez besoin :

| Déclaration | Type déduit / sens |
|---|---|
| `auto x = prix;` | une copie de type `std::int64_t` (le `const` de `prix` est perdu) |
| `const auto x = prix;` | une copie constante |
| `auto& r = prix;` | une référence non const (interdite ici si `prix` est const) |
| `const auto& r = prix;` | une référence const, sans copie, le forme usuelle pour lire |
| `auto* p = &prix;` | un pointeur vers const (`const std::int64_t*`) |
| `auto y = static_cast<double>(prix) / 2.0;` | un `double` |

`constexpr` va plus loin que `const` : la valeur ou la fonction est calculable **à la compilation**. `constexpr std::int64_t max_prix = 1'000'000;` peut servir de taille de tableau ou d'argument de `static_assert`. `const` signifie seulement « non modifiable après initialisation », y compris pour une valeur calculée à l'exécution. `constinit` (C++20) impose une initialisation statique sans exiger que la valeur soit une constante de compilation.

Les **portées** suivent les accolades `{ ... }`. Un nom déclaré dans un bloc interne masque le nom externe du même nom ; le nom externe redevient visible à la sortie du bloc. Un objet `const` local est détruit en fin de portée comme les autres. Pour les conversions, distinguez les quatre casts C++ : `static_cast<T>(x)` (conversion vérifiée à la compilation), `reinterpret_cast<T>(x)` (réinterprétation de bits, à éviter), `const_cast<T>(x)` (ajout/retrait de `const`, uniquement si l'objet d'origine n'est pas const) et `dynamic_cast<T>(x)` (conversion polymorphe à l'exécution, coûteuse).

## CPP.3 Classes, constructeurs et RAII

Une classe regroupe des données et des invariants. Le constructeur les établit, le destructeur libère les ressources : c'est le **RAII** (*Resource Acquisition Is Initialization*). Un objet bien conçu ne laisse jamais fuir une ressource, même en cas d'exception. La règle de zéro consiste à ne pas écrire de destructeur/copie manuels quand les membres standard (`std::string`, `std::vector`, `std::unique_ptr`) gèrent déjà la propriété.

```cpp
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>

class Position {
public:
    Position(std::string symbole, std::int64_t quantite)
        : symbole_(std::move(symbole)), quantite_(quantite) {
        if (quantite_ < 0) {
            throw std::invalid_argument("quantite negative");
        }
    }

    const std::string& symbole() const noexcept { return symbole_; }
    std::int64_t quantite() const noexcept { return quantite_; }
    void ajouter(std::int64_t delta) {
        if (quantite_ + delta < 0) {
            throw std::invalid_argument("position negative");
        }
        quantite_ += delta;
    }

private:
    std::string symbole_;
    std::int64_t quantite_{0};
};

int main() {
    Position p{"AAPL", 100};
    p.ajouter(50);
    std::cout << p.symbole() << " " << p.quantite() << "\n";
    return 0;
}
```

**Lecture pas à pas.**

- `class Position {` définit un type avec une interface `public:` et un état `private:`. Par défaut, les membres d'une `class` sont privés ; dans une `struct`, ils sont publics.
- `Position(std::string symbole, std::int64_t quantite)` est le **constructeur** : il porte le même nom que la classe, n'a pas de type de retour et reçoit ses arguments par valeur. `std::move(symbole)` transforme le paramètre local en valeur déplaçable vers `symbole_`, évitant une copie de chaîne.
- `: symbole_(std::move(symbole)), quantite_(quantite)` est la **liste d'initialisation** des membres. Les membres sont initialisés dans l'ordre de leur déclaration dans la classe, pas dans l'ordre de cette liste ; `symbole_` est déclaré avant `quantite_`, donc l'ordre est correct ici.
- Le corps du constructeur vérifie l'invariant `quantite_ >= 0` et lance `std::invalid_argument` sinon. Une exception dans un constructeur détruit les membres déjà construits et empêche l'objet d'exister.
- `const std::string& symbole() const noexcept` est un accesseur : il rend une référence const au membre, ne copie pas la chaîne, ne modifie pas l'objet (`const` après la parenthèse) et promet de ne pas lancer d'exception (`noexcept`).
- `void ajouter(std::int64_t delta)` est une méthode non const : elle peut modifier `quantite_`. Elle vérifie l'invariant avant d'écrire `quantite_ += delta`.
- `private:` cache `symbole_` et `quantite_{0}` : `quantite_{0}` est un **initialiseur de membre par défaut**, utilisé si le constructeur ne le remplace pas explicitement.
- Dans `main`, `Position p{"AAPL", 100};` appelle le constructeur ; `p.ajouter(50);` passe la quantité à `150` ; `p.symbole()` rend `"AAPL"`. À la fin de `main`, le destructeur implicite détruit `p`, d'abord `quantite_`, puis `symbole_`.

**Résultat attendu.**

```text
AAPL 150
```

Les méthodes `const` ne modifient pas l'objet et peuvent être appelées sur une référence `const`. Préférez les invariants explicites dans le constructeur ou une fabrique `static` dédiée. Pour une classe de base polymorphique, le destructeur doit être `virtual` si les objets sont supprimés par un pointeur de base.

### Destructeur, copies, déplacements et règle de zéro

Un **destructeur** `~Position()` s'exécute automatiquement quand l'objet quitte sa portée (ou est détruit par son propriétaire). Il libère les ressources possédées : mémoire (`new`/`malloc`), descripteur de fichier, socket, verrou. C'est le principe **RAII** : la ressource est acquise dans le constructeur et rendue dans le destructeur, y compris si une exception est levée plus tard. Un objet RAII ne peut pas être « oublié » par un `return` anticipé.

La **règle de zéro** dit : si vos membres sont déjà des types qui gèrent leur propriété (`std::string`, `std::vector`, `std::unique_ptr`), n'écrivez ni destructeur, ni constructeur de copie, ni opérateur d'affectation manuels ; les versions par défaut sont correctes. Si vous devez écrire un destructeur, écrivez aussi ou supprimez les opérations de copie/déplacement selon la **règle de trois/cinq** (destructeur, copie, affectation de copie, déplacement, affectation de déplacement). Pour interdire une copie coûteuse ou dangereuse :

```cpp
#include <cstdint>
#include <string>
#include <utility>

class Position {
public:
    explicit Position(std::string symbole, std::int64_t quantite)
        : symbole_(std::move(symbole)), quantite_(quantite) {}
    Position(const Position&) = delete;
    Position& operator=(const Position&) = delete;
    Position(Position&&) noexcept = default;
    Position& operator=(Position&&) noexcept = default;
private:
    std::string symbole_;
    std::int64_t quantite_;
};
```

`explicit` empêche une conversion implicite d'un argument vers `Position` ; c'est souhaitable dès qu'un constructeur à un argument pourrait masquer une erreur. `= delete` supprime une opération (toute copie devient une erreur de compilation) ; `= default` demande la génération automatique. `noexcept` sur le déplacement permet à `std::vector` de déplacer les éléments lors d'une réallocation au lieu de les copier : sans cette garantie, `std::vector` préfère copier pour rester cohérent en cas d'exception.

Si une classe sert de base polymorphe et que des objets dérivés sont détruits via un `Base*`, déclarez `virtual ~Base() = default;`, sinon le destructeur dérivé n'est pas appelé et les ressources fuient (comportement indéfini). Un membre `static` appartient à la classe, pas à chaque objet ; une méthode `static` n'a pas de `this` et ne peut pas lire de membre non statique.

## CPP.4 Propriété et pointeurs intelligents

`std::unique_ptr<T>` possède seul un objet alloué sur le tas et le détruit automatiquement ; il se déplace mais ne se copie pas. `std::shared_ptr<T>` partage la propriété avec un compteur de références atomique ; il résout des besoins de durée de vie partagée mais a un coût et peut créer des cycles (utilisez `std::weak_ptr`). `std::make_unique` et `std::make_shared` évitent les `new` nus.

```cpp
#include <iostream>
#include <memory>
#include <string>

struct Filtrations {
    explicit Filtrations(std::string nom) : nom(std::move(nom)) {}
    std::string nom;
    ~Filtrations() { std::cout << "destruction " << nom << "\n"; }
};

int main() {
    auto f = std::make_unique<Filtrations>("risk");
    std::cout << f->nom << "\n";
    auto copie = std::move(f);
    if (!f) {
        std::cout << "original vide apres move\n";
    }
    return 0;
}
```

**Lecture pas à pas.**

- `struct Filtrations` est une ressource pédagogique : son destructeur affiche une trace, ce qui rend visible le moment exact de la libération.
- `explicit Filtrations(std::string nom) : nom(std::move(nom)) {}` initialise le membre `nom` en déplaçant le paramètre ; `~Filtrations()` est appelé automatiquement.
- `auto f = std::make_unique<Filtrations>("risk");` alloue un objet `Filtrations` sur le tas et rend un `std::unique_ptr<Filtrations>`. Le type `auto` déduit est `std::unique_ptr<Filtrations>`. `f` est le seul propriétaire : le destructeur sera appelé à la fin de `main` ou lors d'un déplacement.
- `std::cout << f->nom << "\n";` utilise `operator->` du pointeur intelligent, qui rend un pointeur brut vers l'objet possédé ; `f->nom` lit le champ.
- `auto copie = std::move(f);` transfère la propriété de `f` vers `copie` : `move` ne copie pas l'objet pointé, il transfère le pointeur interne et met `f` à `nullptr`. Une copie `auto copie = f;` ne compilerait pas : `unique_ptr` n'est pas copiable.
- `if (!f)` teste `f.get() == nullptr` : l'original est vide après le déplacement.
- À la fin de `main`, `copie` est détruit, ce qui appelle `~Filtrations()` et affiche `destruction risk`.

**Résultat attendu** (l'ordre exact des deux premières lignes est celui du programme) :

```text
risk
original vide apres move
destruction risk
```

Les pointeurs intelligents expriment la propriété dans le type :

| Type | Propriété | Copie | Déplacement | Usage |
|---|---|---|---|---|
| `T*` brut | aucune (observateur ou propriétaire conventionnel) | oui | oui | paramètre non propriétaire, si le propriétaire survit à l'appel |
| `std::unique_ptr<T>` | exclusive | non | oui | propriétaire unique, retour d'une fabrique, membre d'une classe |
| `std::shared_ptr<T>` | partagée (compteur atomique) | oui | oui | durée de vie réellement partagée, rare sur le hot path |
| `std::weak_ptr<T>` | observe sans posséder | oui | oui | casser un cycle de `shared_ptr`, vérifier que l'objet existe encore |

Un `shared_ptr` partagé entre threads incrémente un compteur atomique à chaque copie et détruit l'objet quand le dernier propriétaire disparaît ; un cycle `A` possède `B` qui possède `A` ne libère jamais rien, d'où `weak_ptr` sur un des deux liens. Pour un descripteur POSIX ou un handle C, `unique_ptr` accepte un **deleter** personnalisé : `std::unique_ptr<int, decltype(&::close)> fd(::open(...), &::close);` ou une lambda ; la ressource est ainsi fermée sur tous les chemins, y compris les retours d'erreur. Ne créez pas deux propriétaires à partir du même pointeur brut (`std::shared_ptr<T>(raw)` deux fois) : chacun détruira l'objet et vous aurez un double free. Préférez `std::make_unique` et `std::make_shared`.

Sur le chemin critique HFT, évitez toute allocation dynamique et tout comptage de références atomique. Les smart pointers servent au démarrage, à la configuration et aux objets de longue durée ; les buffers chauds sont pré-alloués et possédés par une arène ou un pool.

## CPP.5 Conteneurs, itérateurs, algorithmes et lambdas

La STL fournit `std::array` (taille fixe sur pile ou membre), `std::vector` (taille dynamique), `std::string`, `std::span` (vue non propriétaire sur une zone contiguë, C++20), `std::unordered_map`, `std::map`, `std::deque`, etc. Choisissez selon la complexité, la localité et l'allocation. `std::array` et `std::span` sont particulièrement utiles pour les buffers chauds.

```cpp
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>
#include <span>

static std::int64_t somme(std::span<const std::int64_t> valeurs) {
    std::int64_t total = 0;
    for (auto v : valeurs) {
        total += v;
    }
    return total;
}

int main() {
    std::array<std::int64_t, 5> prix{100, 250, 75, 400, 150};
    std::sort(prix.begin(), prix.end());
    prix[0] *= 2;
    std::cout << "somme=" << somme(prix) << " max=" << prix.back() << "\n";
    return 0;
}
```

**Lecture pas à pas.**

- `std::span<const std::int64_t> valeurs` est une **vue** sur des entiers 64 bits constants : elle contient un pointeur et une taille, ne possède rien et ne copie pas les données. On peut lui passer un `std::array`, un `std::vector` ou un tableau C.
- `for (auto v : valeurs)` parcourt la vue et copie chaque `std::int64_t` dans `v`.
- Dans `main`, `std::array<std::int64_t, 5> prix{100, 250, 75, 400, 150};` réserve les 5 entiers directement dans l'objet (pas d'allocation dynamique).
- `std::sort(prix.begin(), prix.end());` trie l'intervalle `[begin, end)`. `begin()` et `end()` sont des **itérateurs** : des objets qui désignent une position ; `end()` désigne la position *après* le dernier élément et n'est jamais déréférencé. Après tri, `prix` vaut `{75, 100, 150, 250, 400}`.
- `prix[0] *= 2;` modifie le premier élément : `75` devient `150`, soit `{150, 100, 150, 250, 400}`.
- `somme(prix)` convertit implicitement `prix` en `std::span<const std::int64_t>` de taille 5 ; la somme vaut `150 + 100 + 150 + 250 + 400 = 1050`.
- `prix.back()` rend le dernier élément après tri, `400`.

**Résultat attendu.**

```text
somme=1050 max=400
```

### Itérateurs, invalidation et lambdas

Un itérateur se lit comme un pointeur vers un élément, mais avec une sémantique dépendant du conteneur : `it++` avance à l'élément suivant, `*it` donne l'élément, `it->champ` accède à un membre. Les algorithmes standard prennent une paire d'itérateurs `[debut, fin)` ; `std::begin(c)`/`std::end(c)` ou `c.begin()`/`c.end()` fournissent cette paire. Toute modification structurelle d'un conteneur peut **invalider** ses itérateurs et références : un `push_back` sur `std::vector` qui réalloue invalide tout ; un `erase` invalide l'itérateur effacé et tous les suivants ; sur une liste chaînée, seuls les itérateurs de l'élément effacé sont invalidés. Ne conservez jamais un itérateur ou une référence à un élément de `std::vector` à travers une opération qui peut le redimensionner (`reserve` avant la boucle si la taille est connue, ou index stable).

Une **lambda** s'écrit `[captures](paramètres) -> type_retour { corps }`. Le type de retour est déduit s'il est omis ; la liste de captures contrôle l'accès aux variables locales :

- `[]` : aucune capture ;
- `[x]` : copie de `x` au moment de la création de la lambda ;
- `[&x]` : référence vers `x` (la lambda voit les modifications et doit ne pas survivre à `x`) ;
- `[=]` / `[&]` : copie / référence par défaut des variables utilisées ;
- `[&, x]` : référence par défaut, copie explicite pour `x`.

```cpp
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>

int main() {
    std::vector<std::int64_t> prix{150, 250, 75, 400};
    std::int64_t seuil = 100;
    std::int64_t total = 0;

    auto au_dessus = [seuil](std::int64_t p) { return p > seuil; };
    const auto it = std::find_if(prix.begin(), prix.end(), au_dessus);
    if (it != prix.end()) {
        std::cout << "premier au-dessus=" << *it << "\n";
    }

    std::for_each(prix.begin(), prix.end(), [&total](std::int64_t p) {
        if (p > 100) total += p;
    });
    std::cout << "total=" << total << "\n";
    return 0;
}
```

**Lecture pas à pas.** `au_dessus` capture `seuil` **par copie** : si `seuil` change ensuite, la lambda garde l'ancienne valeur, ce qui est sûr si la lambda est stockée plus longtemps. `std::find_if` applique la lambda à chaque élément et rend un itérateur sur le premier pour lequel elle rend `true`, soit `150` ; le test `it != prix.end()` protège le déréférencement si aucun élément ne correspond. La seconde lambda capture `total` **par référence** `[&total]` : elle peut le modifier, et elle ne survit pas à la boucle. `250 + 150 + 400 = 800`. Évitez `[&]` dans une lambda qui est stockée, envoyée à un thread ou retournée : les variables capturées par référence peuvent être détruites avant son appel (référence pendante). Capturez explicitement ce dont vous avez besoin et préférez la copie pour les petites valeurs.

**Résultat attendu.**

```text
premier au-dessus=150
total=800
```

Les algorithmes (`std::sort`, `std::find_if`, `std::transform`, `std::accumulate`) sont plus lisibles et souvent mieux optimisés qu'une boucle manuelle. Une lambda capture par référence `[&]` ou par valeur `[=]` ; capturez explicitement (`[&compteur]`, `[prix]`) pour contrôler la durée de vie et éviter les références pendantes.

## CPP.6 Move semantics et copies

Une copie duplique les ressources ; un déplacement transfère la propriété sans copie coûteuse. `std::move` ne déplace rien par lui-même : il convertit une expression en référence rvalue pour sélectionner un constructeur de déplacement. Après un déplacement, un objet est dans un état valide mais indéterminé : ne lisez que ce que son contrat garantit (souvent sa taille, mais pas son contenu).

```cpp
#include <iostream>
#include <string>
#include <utility>
#include <vector>

int main() {
    std::vector<std::string> symboles;
    symboles.reserve(3);
    symboles.emplace_back("AAPL");
    symboles.emplace_back("MSFT");

    std::string copie = symboles[0];
    std::string deplace = std::move(symboles[1]);
    std::cout << copie << " " << deplace << " taille=" << symboles.size() << "\n";
    return 0;
}
```

**Lecture pas à pas.**

- `std::vector<std::string> symboles;` crée un vecteur vide.
- `symboles.reserve(3);` réserve la capacité pour 3 `std::string` sans les construire. Sans `reserve`, les `emplace_back` successifs pourraient réallouer le tampon et déplacer les chaînes existantes.
- `symboles.emplace_back("AAPL");` construit un `std::string` directement dans le slot du vecteur à partir de la chaîne littérale, sans temporaire intermédiaire. `emplace_back` vs `push_back` : `push_back` reçoit un objet déjà construit (souvent un temporaire), `emplace_back` transmet les arguments au constructeur.
- `std::string copie = symboles[0];` copie réellement la chaîne `"AAPL"` : deux tampons indépendants en mémoire.
- `std::string deplace = std::move(symboles[1]);` appelle le constructeur de déplacement de `std::string` : le tampon de `symboles[1]` est transféré à `deplace`, sans recopier les caractères. `symboles[1]` existe toujours (le vecteur a toujours 2 éléments) mais son contenu est valide et indéterminé ; ne l'utilisez plus comme valeur métier.
- `symboles.size()` vaut toujours `2` : un déplacement ne supprime pas l'élément du conteneur.

**Résultat attendu.**

```text
AAPL MSFT taille=2
```

`reserve` évite les réallocations pendant la croissance ; `emplace_back` construit l'élément en place. Ne retournez pas `std::move` sur une variable locale (cela empêche l'élision de copie) et n'utilisez pas `std::move` sur un objet `const`.

### Lvalue, rvalue, constructeurs de déplacement et retour par valeur

Une **lvalue** est une expression qui désigne un objet qui persiste (une variable nommée, `*p`, `tab[i]`). Une **rvalue** est une valeur temporaire (un littéral, le résultat d'une fonction, un `std::move(x)`). Une fonction peut être surchargée sur `T&` et `T&&` : la première reçoit une lvalue, la seconde une rvalue, et peut « voler » les ressources de la seconde. `std::move(x)` ne déplace rien par lui-même : il fait un `static_cast<T&&>(x)` pour indiquer que vous acceptez que `x` soit vidé. C'est un contrat d'usage : après `std::move(x)`, ne lisez `x` que pour le réaffecter ou le détruire, sauf si son type documente un état résiduel précis (par exemple `std::unique_ptr` devient `nullptr`).

Un type propriétaire typique écrit :

```cpp
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <utility>

class Tampon {
public:
    explicit Tampon(std::size_t n) : data_(new std::uint8_t[n]), taille_(n) {}
    ~Tampon() { delete[] data_; }
    Tampon(const Tampon& autre) : data_(new std::uint8_t[autre.taille_]), taille_(autre.taille_) {
        std::copy(autre.data_, autre.data_ + taille_, data_);
    }
    Tampon& operator=(const Tampon& autre) {
        if (this != &autre) {
            Tampon copie(autre);
            std::swap(data_, copie.data_);
            std::swap(taille_, copie.taille_);
        }
        return *this;
    }
    Tampon(Tampon&& autre) noexcept : data_(autre.data_), taille_(autre.taille_) {
        autre.data_ = nullptr;
        autre.taille_ = 0;
    }
    Tampon& operator=(Tampon&& autre) noexcept {
        if (this != &autre) {
            delete[] data_;
            data_ = autre.data_;
            taille_ = autre.taille_;
            autre.data_ = nullptr;
            autre.taille_ = 0;
        }
        return *this;
    }
private:
    std::uint8_t* data_;
    std::size_t taille_;
};
```

La copie alloue et recopie ; l'affectation de copie utilise l'idiome *copy-and-swap* pour rester sûre en cas d'échec d'allocation ou d'auto-affectation ; le déplacement transfère le pointeur et laisse la source vide (`nullptr`, taille `0`) afin que son destructeur ne libère pas deux fois. `noexcept` est important pour que `std::vector` utilise le déplacement lors des réallocations. Ce code est pédagogique : en pratique, préférez la règle de zéro avec `std::vector` ou `std::unique_ptr`, qui s'en chargent.

Un `return valeur;` sur une variable locale bénéficie de l'élision de copie (RVO/NRVO) : le compilateur construit directement le résultat chez l'appelant, donc n'écrivez pas `return std::move(valeur);`, qui désactiverait cette optimisation et forcerait un déplacement. Le déplacement est utile quand vous stockez ou transmettez un objet existant dont vous n'avez plus besoin : `v.push_back(std::move(gros_objet));` ou `fonction(std::move(proprietaire));`.

## CPP.7 Templates et généricité

Un template produit du code pour plusieurs types sans coût d'indirection à l'exécution. Utilisez-le pour les structures de données et les algorithmes génériques, mais gardez les instanciations maîtrisées : le code binaire peut grossir et les temps de compilation augmenter. Les concepts C++20 permettent d'exprimer des contraintes lisibles sur les paramètres de type.

```cpp
#include <concepts>
#include <cstdint>
#include <iostream>

template <std::integral T>
constexpr T carre(T x) {
    return x * x;
}

template <typename T>
class Anneau {
public:
    explicit Anneau(T valeur_initiale) : valeur_(valeur_initiale) {}
    const T& valeur() const noexcept { return valeur_; }
private:
    T valeur_;
};

int main() {
    std::cout << carre<std::int64_t>(12) << " " << Anneau<int>{7}.valeur() << "\n";
    return 0;
}
```

**Lecture pas à pas.**

- `template <std::integral T>` déclare un paramètre de type `T` contraint par le **concept** `std::integral` (C++20) : `T` doit être un type entier (`int`, `std::int64_t`, `unsigned`, etc.). Si vous appelez `carre(1.5)`, le compilateur refuse avec un message qui cite la contrainte violée.
- `constexpr T carre(T x) { return x * x; }` est une fonction template `constexpr` : pour un argument constant, `carre(12)` peut être évalué à la compilation ; sinon, une version est instanciée pour le type de l'argument.
- `template <typename T> class Anneau` déclare une classe template. `T` est remplacé par le type concret à chaque instanciation ; `Anneau<int>` et `Anneau<std::int64_t>` sont deux types distincts.
- `explicit Anneau(T valeur_initiale) : valeur_(valeur_initiale) {}` initialise le membre `valeur_` de type `T` ; l'argument est copié (pour un gros `T`, on passerait `const T&` ou `T&&`).
- `const T& valeur() const noexcept { return valeur_; }` rend une référence const au membre.
- `carre<std::int64_t>(12)` force explicitement `T = std::int64_t` et rend `144`. `Anneau<int>{7}.valeur()` construit un temporaire `Anneau<int>`, appelle `valeur()` et rend `7` ; le temporaire est détruit en fin d'expression.

**Résultat attendu.**

```text
144 7
```

En HFT, les templates servent au dispatch statique (politiques, types de messages, allocateurs) sans appels virtuels. Mesurez toutefois la taille du binaire et le temps de compilation : un excès de templates rend le build et l'analyse plus difficiles.

### Lire et écrire un template sans se perdre

Trois formes se rencontrent dans le code réel :

1. **Template de fonction** : `template <typename T> T max_deux(T a, T b) { return a > b ? a : b; }`. Le type `T` est déduit des arguments (`max_deux(3, 7)` instancie `max_deux<int>`), ou donné explicitement (`max_deux<double>(3, 7)`). Les paramètres peuvent être des valeurs : `template <std::size_t N> struct Fixe { std::array<int, N> data; };` s'utilise `Fixe<16>`.
2. **Template de classe** : chaque membre défini hors de la classe doit répéter `template <typename T>` et préfixer le nom par `Anneau<T>::`. En lecture, `std::vector<std::int64_t>` se lit « vecteur d'éléments de type `std::int64_t` » ; les `>>` imbriqués sont valides depuis C++11 (plus besoin d'espace).
3. **Spécialisation** : `template <> struct Traitement<OrderMsg> { ... };` fournit une implémentation particulière pour un type précis. C'est une technique avancée : en HFT, préférez une surcharge ou un `if constexpr` quand c'est possible, et gardez les spécialisations visibles dans le même en-tête que le template primaire.

Un template n'existe pas comme code compilé tant qu'il n'est pas **instancié** : le compilateur doit voir la définition complète (pas seulement une déclaration) au point d'instanciation. C'est pourquoi les templates vivent presque toujours dans les en-têtes. Les **concepts** remplacent les longues `static_assert` pour exprimer les prérequis (`std::integral`, `std::copyable`, `requires`), et les erreurs de compilation deviennent lisibles. Un template engendre une copie du code par type utilisé : trop d'instanciations augmentent la taille du binaire (I-cache) et le temps de build ; à l'inverse, `virtual` ajoute une indirection et empêche l'inlining. Choisissez selon la mesure et la stabilité des types.

## CPP.8 Erreurs : exceptions, `optional` et codes de retour

Les exceptions signalent des erreurs qui ne devraient pas arriver dans le cours normal ; elles ne doivent pas traverser une frontière `extern "C"` ni être utilisées dans un hot path où leur coût et leurs allocations sont incontrôlés. `std::optional<T>` représente une valeur absente sans exception ; un code de retour ou un `Result`-like explicite convient aux parseurs et aux frontières réseau.

```cpp
#include <cstdint>
#include <iostream>
#include <optional>
#include <string_view>

static std::optional<std::int64_t> parser_quantite(std::string_view texte) {
    std::int64_t valeur = 0;
    if (texte.empty()) {
        return std::nullopt;
    }
    for (char c : texte) {
        if (c < '0' || c > '9') {
            return std::nullopt;
        }
        valeur = valeur * 10 + (c - '0');
        if (valeur > 1'000'000) {
            return std::nullopt;
        }
    }
    return valeur;
}

int main() {
    for (auto texte : {"100", "12x", "-1", "99999999"}) {
        auto q = parser_quantite(texte);
        std::cout << texte << " -> " << (q ? *q : -1) << "\n";
    }
    return 0;
}
```

**Lecture pas à pas.**

- La signature `static std::optional<std::int64_t> parser_quantite(std::string_view texte)` promet soit une valeur `std::int64_t`, soit l'absence de valeur (`std::nullopt`). Aucune allocation n'est nécessaire pour retourner l'absence. `std::string_view` est une vue non propriétaire sur des caractères : on peut lui passer une chaîne littérale ou un `std::string` sans copie.
- `if (texte.empty()) return std::nullopt;` rejette l'entrée vide : `std::nullopt` représente « pas de valeur » (distinct d'une valeur `0`).
- `for (char c : texte)` parcourt chaque caractère. `if (c < '0' || c > '9')` rejette tout caractère qui n'est pas un chiffre décimal : pas de signe, d'espace, de point, de lettre.
- `valeur = valeur * 10 + (c - '0');` accumule le chiffre. `'0'` vaut 48 en ASCII ; `c - '0'` donne la valeur numérique `0` à `9`. La borne `if (valeur > 1'000'000) return std::nullopt;` vérifie **après chaque chiffre** pour éviter qu'un très long texte ne déborde `std::int64_t` avant la fin de la boucle.
- `return valeur;` convertit implicitement la valeur en `std::optional` engage.
- Dans `main`, `for (auto texte : {"100", "12x", "-1", "99999999"})` parcourt une liste initializer de chaînes littérales (type déduit : `const char*`). `auto q = parser_quantite(texte);` stocke un `std::optional`. `q ? *q : -1` teste si `q` contient une valeur (`operator bool`) et déréférence avec `*q` ; sinon affiche `-1`. `"99999999"` dépasse la borne dès les premiers chiffres et rend `std::nullopt`.

**Résultat attendu.**

```text
100 -> 100
12x -> -1
-1 -> -1
99999999 -> -1
```

Pour un parseur binaire, retournez une structure d'erreur compacte (`enum class ParseError`) et conservez le message détaillé pour les logs hors hot path. Ne mélangez pas exceptions et codes d'erreur sans convention claire.

### Choisir un modèle d'erreur : exception, `optional`, code d'erreur

Trois mécanismes, trois usages :

- **Exception** (`throw`, `try`/`catch`) : pour une erreur rare ou impossible à ignorer dans le cours normal (configuration invalide au démarrage, allocation échouée via `std::bad_alloc`, invariant cassé). Coût nul tant qu'elle n'est pas lancée, mais son lancement déroule la pile et alloue parfois. Ne l'utilisez pas pour un rejet d'entrée fréquent sur le hot path ; ne laissez jamais une exception traverser une frontière `extern "C"` ou un destructeur (`noexcept` par défaut sur les destructeurs : une exception qui en sort appelle `std::terminate`).
- **`std::optional<T>`** : pour « une valeur ou rien », sans détail d'erreur. Idéal pour une recherche, une lecture de champ optionnel, un parseur simple. Testez `if (opt)` avant `*opt` ; l'appel `opt.value()` lance `std::bad_optional_access` si vide.
- **Code d'erreur / type résultat** : `enum class ParseError { Ok, TooShort, BadLength, UnknownType, InvalidValue };` retourné avec la valeur dans une structure (`struct ParseResult { ParseError erreur; T valeur; };`) ou, en C++23, `std::expected<T, E>`. C'est le choix des parseurs, des appels système (`errno`) et des frontières réseau : le coût est borné, l'erreur est une valeur ordinaire, et l'appelant doit décider.

À la frontière C/POSIX, le motif est : une fonction rend `-1` (ou `NULL`) et positionne `errno` ; testez immédiatement le retour, sauvegardez `errno` si vous appelez autre chose avant de formater le message, et n'utilisez jamais `errno` sans avoir vérifié le retour. Une `std::error_code` (`<system_error>`) encapsule un code numérique et une catégorie, utile avec `std::filesystem`.

## CPP.9 Fichiers et entrées/sorties

`std::ifstream` et `std::ofstream` gèrent des fichiers avec RAII ; `std::getline` lit une ligne, `std::read` lit des blocs binaires. Vérifiez toujours l'ouverture et l'état après lecture. Pour les fichiers de configuration, validez les champs et les bornes avant de construire les objets du domaine.

```cpp
#include <fstream>
#include <iostream>
#include <string>

int main() {
    const std::string chemin = "/tmp/cpp_hft_demo.txt";
    {
        std::ofstream out(chemin);
        if (!out) {
            std::cerr << "ouverture en ecriture impossible\n";
            return 1;
        }
        out << "symbol=AAPL\nprice_cents=15025\n";
    }

    std::ifstream in(chemin);
    if (!in) {
        std::cerr << "ouverture en lecture impossible\n";
        return 1;
    }
    std::string ligne;
    while (std::getline(in, ligne)) {
        std::cout << ligne << "\n";
    }
    return 0;
}
```

**Lecture pas à pas.**

- `const std::string chemin = "/tmp/cpp_hft_demo.txt";` fixe le chemin.
- Le bloc `{ std::ofstream out(chemin); ... }` limite la durée de vie du flux d'écriture. À la fermeture de l'accolade, le destructeur de `std::ofstream` vide les tampons et ferme le fichier, même si la fonction sort par un `return` intermédiaire. C'est encore du RAII.
- `if (!out)` teste l'état du flux après l'ouverture : si le fichier n'a pas pu être créé (permissions, répertoire absent), le flux est en échec et il faut arrêter.
- `out << "symbol=AAPL\nprice_cents=15025\n";` écrit deux lignes. Le second `\n` termine la dernière ligne.
- Après le bloc, le fichier est fermé et son contenu est visible. `std::ifstream in(chemin);` l'ouvre en lecture ; `if (!in)` vérifie l'échec.
- `std::string ligne;` est réutilisée à chaque tour. `while (std::getline(in, ligne))` lit une ligne sans le `\n` et rend un flux convertible en `bool` : la boucle s'arrête à la fin du fichier ou en cas d'erreur. `std::cout << ligne << "\n";` réaffiche chaque ligne.
- À la fin de `main`, `in` est détruit et ferme le fichier.

**Résultat attendu.**

```text
symbol=AAPL
price_cents=15025
```

En C++ moderne, `<filesystem>` fournit `std::filesystem::path`, `exists`, `create_directories` ; vérifiez les erreurs avec `std::error_code` pour éviter les exceptions dans le code de démarrage.

### Fichiers binaires et syntaxe des appels système POSIX

Pour un flux binaire (snapshot, fichier de rejeu, capture réseau), ouvrez en mode binaire et lisez toujours la taille exacte et le nombre d'octets effectivement transférés. En C, on utilise `fopen`/`fread`/`fwrite` ; en C++, `std::ifstream fichier(chemin, std::ios::binary);` puis `fichier.read(reinterpret_cast<char*>(buffer.data()), static_cast<std::streamsize>(buffer.size()));` et `const auto lus = fichier.gcount();`. Un `read` peut lire moins que demandé (fin de fichier, fichier spécial, socket) : bouclez ou vérifiez `lus`, et ne lisez pas au-delà de la capacité du buffer. `reinterpret_cast<char*>` est autorisé ici parce que `char`/`std::byte` peuvent inspecter la représentation d'un objet, mais le type relu doit rester trivialement copiable et son layout documenté.

Les appels système, `open`, `read`, `write`, `close`, et plus tard `socket`, `recvfrom`, `sendto`, `epoll_wait`, sont des fonctions de la bibliothèque C qui passent au noyau. Leur convention est uniforme :

- le retour est un **descripteur** (`int` non négatif) ou un nombre d'octets, et vaut `-1` en cas d'erreur ;
- en cas d'erreur, `errno` (déclaré dans `<cerrno>`) contient le code (`EAGAIN`, `EINTR`, `ENOENT`, `EPIPE`, `EACCES`, etc.) ;
- un appel bloquant peut rendre `-1` avec `errno == EINTR` après un signal : c'est souvent à réessayer, pas une erreur fatale ;
- une lecture ou écriture peut être **partielle** : bouclez jusqu'à avoir tout transféré ou obtenu `0` (fin de fichier) ;
- tout descripteur ouvert doit être fermé sur tous les chemins, y compris d'erreur.

Sur Linux, les déclarations POSIX sont disponibles sous `g++ -std=c++20` via `<fcntl.h>`, `<unistd.h>` et `<cerrno>`. Voici un exemple autonome qui écrit puis relit un fichier avec les appels système, en gérant les transferts partiels et `EINTR` :

```cpp
#include <cerrno>
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <iostream>
#include <unistd.h>

static bool ecrire_tout(int fd, const std::byte* data, std::size_t n) {
    std::size_t ecrit = 0;
    while (ecrit < n) {
        const ssize_t r = ::write(fd, data + ecrit, n - ecrit);
        if (r < 0) {
            if (errno == EINTR) continue;
            return false;
        }
        if (r == 0) return false;
        ecrit += static_cast<std::size_t>(r);
    }
    return true;
}

int main() {
    const char* chemin = "/tmp/cpp_hft_syscall.bin";
    const int fd = ::open(chemin, O_CREAT | O_TRUNC | O_RDWR, 0644);
    if (fd < 0) {
        std::fprintf(stderr, "open: %s\n", std::strerror(errno));
        return 1;
    }
    const std::uint32_t valeur = 15025;
    const std::byte* octets = reinterpret_cast<const std::byte*>(&valeur);
    const bool ok = ecrire_tout(fd, octets, sizeof(valeur));
    if (!ok) {
        std::fprintf(stderr, "write: %s\n", std::strerror(errno));
        ::close(fd);
        return 1;
    }
    if (::lseek(fd, 0, SEEK_SET) < 0) {
        std::fprintf(stderr, "lseek: %s\n", std::strerror(errno));
        ::close(fd);
        return 1;
    }
    std::uint32_t relu = 0;
    std::byte* cible = reinterpret_cast<std::byte*>(&relu);
    std::size_t recu = 0;
    while (recu < sizeof(relu)) {
        const ssize_t r = ::read(fd, cible + recu, sizeof(relu) - recu);
        if (r < 0) {
            if (errno == EINTR) continue;
            std::fprintf(stderr, "read: %s\n", std::strerror(errno));
            ::close(fd);
            return 1;
        }
        if (r == 0) break;
        recu += static_cast<std::size_t>(r);
    }
    ::close(fd);
    std::cout << "relu=" << relu << " octets=" << recu << "\n";
    return 0;
}
```

**Lecture pas à pas.** `ecrire_tout` reçoit un descripteur, un pointeur d'octets et une taille, puis boucle : `write` rend le nombre d'octets écrits, ou `-1` avec `errno` ; `EINTR` est réessayé, toute autre erreur rend `false`. `::open(..., O_CREAT | O_TRUNC | O_RDWR, 0644)` ouvre en lecture/écriture, crée le fichier si besoin et le vide s'il existe ; le mode `0644` ne s'applique qu'à la création. `reinterpret_cast<const std::byte*>(&valeur)` prend l'adresse de `valeur` et la traite comme une suite d'octets : en mémoire little-endian sur x86-64, `15025 = 0x3AB1` s'écrit `B1 3A 00 00` ; ce format natif n'est pas portable, un vrai format de fichier préciserait l'endianness. `lseek(fd, 0, SEEK_SET)` revient au début du fichier. La boucle de lecture accumule jusqu'à 4 octets ou la fin de fichier, puis `::close(fd)` ferme le descripteur sur le chemin nominal (et sur les chemins d'erreur précédents). `valeur` et `relu` sont des objets triviaux, l'écriture/lecture de leur représentation est licite pour vérifier un échange brut ; pour des types non triviaux (`std::string`, `std::vector`), sérialisez champ par champ. Résultat attendu :

```text
relu=15025 octets=4
```

## CPP.10 Premier contact avec la concurrence

`std::thread` lance un thread ; `std::atomic` fournit des opérations atomiques ; `std::mutex` protège une section critique. Ce chapitre se limite à un exemple simple : le module 5 détaille le modèle mémoire, les ordres `acquire`/`release`, les ring buffers et les pièges de performance.

```cpp
#include <atomic>
#include <iostream>
#include <thread>
#include <vector>

int main() {
    std::atomic<std::int64_t> total{0};
    std::vector<std::thread> threads;
    for (int i = 0; i < 4; ++i) {
        threads.emplace_back([&total] {
            for (int j = 0; j < 1000; ++j) {
                total.fetch_add(1, std::memory_order_relaxed);
            }
        });
    }
    for (auto& t : threads) {
        t.join();
    }
    std::cout << "total=" << total.load() << "\n";
    return 0;
}
```

**Lecture pas à pas.**

- `std::atomic<std::int64_t> total{0};` crée un entier 64 bits dont les opérations sont atomiques : un autre thread ne peut pas observer une valeur « à moitié écrite ». `total` est capturé par référence dans les lambdas.
- `std::vector<std::thread> threads;` stocke les objets thread. Un `std::thread` n'est pas copiable mais déplaçable, d'où `emplace_back` construit sur place.
- La boucle `for (int i = 0; i < 4; ++i)` crée 4 threads. Chaque lambda capture `[&total]` (référence vers le compteur de `main`) : elle doit terminer avant que `total` soit détruit, ce que garantit `join()`.
- `total.fetch_add(1, std::memory_order_relaxed);` ajoute `1` atomiquement. `relaxed` garantit l'atomicité de l'incrément mais aucun ordre avec d'autres accès : suffisant pour un simple compteur statistique, pas pour publier des données.
- `for (auto& t : threads) t.join();` attend la fin de chaque thread. Oublier `join()` (ou `detach()`) provoque l'appel à `std::terminate` à la destruction d'un thread encore joignable ; un thread détaché qui accède à `total` après la fin de `main` crée une référence pendante.
- 4 threads x 1000 incréments = 4000 ; aucune incrémentation n'est perdue car `fetch_add` est atomique.
- Avec un `std::int64_t total` ordinaire et `++total`, le code compile mais produit une **data race** (comportement indéfini), même si le résultat semble souvent correct sur un petit test. Compilez avec `-fsanitize=thread` pour la détecter.

**Résultat attendu.**

```text
total=4000
```

Même un compteur atomique partagé peut créer de la contention de cache. En HFT, on préfère des compteurs par cœur, des files SPSC et des structures alignées pour éviter la fausse répartition.

### Threads, mutex et modèle mémoire : le minimum à reconnaître

`std::thread` lance une fonction ou un lambda dans un nouveau thread du système. Il faut toujours relier sa fin : `join()` bloque jusqu'à la fin, `detach()` laisse le thread vivre seul (dangereux s'il touche des objets locaux). C++20 ajoute `std::jthread`, qui se joint automatiquement à sa destruction et accepte un `std::stop_token` pour demander l'arrêt. Un `std::mutex` protège une section critique avec un verrou RAII : `std::lock_guard<std::mutex> verrou(mutex);` ou `std::unique_lock<std::mutex> verrou(mutex);` (ce dernier permet `unlock()` anticipé, `try_lock()`, et la combinaison avec `std::condition_variable`). Le verrou est pris à la construction du `lock_guard` et rendu à sa destruction, même si une exception est levée : jamais de `mutex.lock()`/`mutex.unlock()` manuels sans RAII.

`std::condition_variable` attend qu'une condition devienne vraie : `cv.wait(verrou, [&] { return !file_vide || arret; });`, et le producteur notifie `cv.notify_one()` après avoir modifié l'état sous le même mutex. Attention aux **réveils spurieux** (d'où la boucle du prédicat) et à l'ordre : modifiez l'état sous le verrou, puis notifiez. Les opérations atomiques acceptent un `memory_order` : `relaxed` (atomicité seule), `acquire` (une lecture qui rend visibles les écritures publiées par un `release` correspondant), `release` (publie les écritures précédentes), `acq_rel` (les deux) et `seq_cst` (ordre total, le défaut). La règle pratique : `relaxed` pour des statistiques, `release` sur l'écriture d'un drapeau/index après avoir rempli des données, `acquire` sur sa lecture avant de lire les données, `seq_cst` en cas de doute ou pour un protocole complexe. `volatile` n'est **pas** un outil de synchronisation : il ne garantit ni atomicité ni ordre entre threads. Le module 5 détaille les files SPSC et les tests TSan.

## CPP.11 Pièges fréquents

- **Référence ou pointeur pendant** : une référence vers un local, un élément de `vector` réalloué ou un objet détruit.
- **Copie implicite coûteuse** : passage par valeur d'un gros objet ou capture `[=]` d'un grand conteneur.
- **Exception dans le hot path** : allocation, déroulement de pile, incertitude de latence.
- **`std::endl` dans une boucle** : force un flush ; utilisez `'\n'`.
- **Mélange signé/non signé** : `size_t` et `int` dans une comparaison ou une soustraction.
- **Comportement indéfini** : accès hors borne via `operator[]`, `reinterpret_cast` abusif, lecture d'objet non initialisé, data race.
- **Polymorphisme coûteux** : `virtual` dans une boucle chaude, `dynamic_cast`, RTTI ; préférez templates, variantes fermées ou tables de fonctions.
- **Abstraction qui alloue** : `std::function` peut allouer, `std::string` peut allouer, `std::map` alloue un nœud par élément.
- **Objet déplacé puis relu** : après `std::move(x)`, `x` est valide mais indéterminé ; ne lisez pas sa valeur métier sans réaffectation.
- **Vue ou référence pendante** : un `std::string_view`/`std::span`/`const T&` ne possède pas les données ; si le `std::string` ou le `std::vector` sous-jacent est détruit, réalloué ou déplacé, la vue devient invalide.
- **Tranchement d'objet (*slicing*)** : copier un objet dérivé dans une variable de type base (`Base b = derive;`) ne copie que la partie `Base` et perd le polymorphisme ; passez par référence ou pointeur (`const Base&`).
- **Destructeur non virtuel** : supprimer un objet dérivé via un `Base*` sans `virtual ~Base()` ne détruit pas la partie dérivée et provoque un comportement indéfini.
- **Exception dans un destructeur** : un destructeur est implicitement `noexcept` ; une exception qui en sort appelle `std::terminate`. Ne lancez pas dans un destructeur.
- **Ordre d'initialisation statique** : une variable globale d'un fichier ne doit pas dépendre d'une variable globale définie dans un autre fichier avant son initialisation. Préférez des fonctions locales statiques ou des `constexpr`.
- **Recursion de template/dépendances** : un excès de templates ou d'inclusions dans un en-tête augmente le temps de compilation ; mettez les déclarations dans les en-têtes et les définitions lourdes dans les `.cpp`.
- **Prototype avant utilisation** : contrairement à certains langages, une fonction doit être déclarée avant son appel ; en C++, l'ordre dans un `.cpp` compte, et un en-tête oublié produit `was not declared in this scope`.
- **Conversion signé/non signé** : `std::vector::size()` rend un `std::size_t` non signé ; comparer `i >= 0` avec un `std::size_t` ou soustraire `i - 1` quand `i == 0` produit un très grand nombre. Activez `-Wconversion -Wsign-conversion`. La conversion d'un flottant hors plage vers un entier signé est un comportement indéfini, pas une saturation.

## CPP.12 Exercices guidés

1. Écrire une classe `Prix` qui stocke des centimes dans un `std::int64_t`, refuse les valeurs négatives et expose `centimes()` et `formate()`.
2. Écrire une fonction qui prend `std::span<const Order>` et retourne la quantité totale par côté, sans copier le tableau.
3. Transformer une fonction qui retourne `std::optional<int>` en fonction qui distingue `vide`, `invalide` et `trop_grand` avec une `enum class`.
4. Écrire un petit `RingBuffer<T, N>` circulaire à taille fixe avec `push` et `pop`, sans allocation, et tester les cas plein et vide.
5. Expliquer pourquoi `std::vector<std::string>` peut invalider les références lors d'un `push_back`, et proposer deux précautions.
6. Comparer `std::map` et `std::unordered_map` pour un carnet d'ordres : complexité, localité mémoire, allocation, ordre de parcours.

## CPP.13 Corrigés des exercices

**1. Prix.** Stockez `centimes_`, vérifiez `>= 0` dans le constructeur et formatez avec un `std::ostringstream` ou un tampon `std::array` ; évitez `std::to_string` dans le hot path s'il allouait.

**2. Quantité par côté.** Faites deux accumulateurs et parcourez `span` une fois, en utilisant `enum class Side` et `std::array<std::int64_t, 2>` indexé par le côté.

**3. Erreurs typées.** Retournez une structure `{ Statut statut; std::int64_t valeur; }` ou `std::variant<std::int64_t, Erreur>` ; évitez les exceptions pour une entrée utilisateur fréquente.

**4. Ring buffer.** Maintenez `head_`, `tail_` et `size_` (ou des indices monotones), stockez `std::array<T, N>` ; vérifiez `size_ == 0` et `size_ == N`. Pour un usage mono-thread, aucun atomic n'est nécessaire ; pour un usage SPSC, voir module 5.

**5. Invalidation.** `push_back` peut réallouer le buffer et détruire les anciens éléments ; réservez la capacité avant de prendre des références, ou utilisez des indices/identifiants stables plutôt que des pointeurs ou références.

**6. Carnet.** `unordered_map` donne un accès moyen O(1) mais alloue des nœuds et souffre des collisions ; `map` est ordonné et O(log n) mais peu local. Pour un carnet HFT, une table plate ouverte indexée par identifiant de niveau, ou un arbre compact dans une arène, dépasse souvent les deux.

## CPP.14 Où continuer

Vous êtes prêt pour le module 1 : outillage, build reproductible, DevOps et qualité. Les modules suivants supposent que vous savez lire du C++ moderne, comprendre la propriété et écrire un programme testable. Si un exemple vous paraît opaque, recompilez-le avec `-g`, parcourez-le au débogueur et relisez la section correspondante avant d'avancer.
<!-- DETAIL:FIN -->
