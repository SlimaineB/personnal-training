# Les bases de C++ — passage au C++ moderne

Ce chapitre prolonge les bases de C pour amener jusqu'à un C++ moderne, sûr et lisible. C++ n'est pas « C avec des classes » : il apporte des références, des constructeurs et destructeurs, la propriété exprimée par des types, la bibliothèque standard, les templates et un modèle mémoire plus riche. Les exemples se compilent avec `g++ -std=c++20 -Wall -Wextra -Wpedantic`.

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

Une référence pendante (référence vers une variable locale détruite) est un comportement indéfini. Ne retournez jamais une référence vers une variable locale ni une référence vers un élément d'un `std::vector` qui peut être réalloué pendant son utilisation.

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

Les méthodes `const` ne modifient pas l'objet et peuvent être appelées sur une référence `const`. Préférez les invariants explicites dans le constructeur ou une fabrique `static` dédiée. Pour une classe de base polymorphique, le destructeur doit être `virtual` si les objets sont supprimés par un pointeur de base.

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

`reserve` évite les réallocations pendant la croissance ; `emplace_back` construit l'élément en place. Ne retournez pas `std::move` sur une variable locale (cela empêche l'élision de copie) et n'utilisez pas `std::move` sur un objet `const`.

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

En HFT, les templates servent au dispatch statique (politiques, types de messages, allocateurs) sans appels virtuels. Mesurez toutefois la taille du binaire et le temps de compilation : un excès de templates rend le build et l'analyse plus difficiles.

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

Pour un parseur binaire, retournez une structure d'erreur compacte (`enum class ParseError`) et conservez le message détaillé pour les logs hors hot path. Ne mélangez pas exceptions et codes d'erreur sans convention claire.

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

En C++ moderne, `<filesystem>` fournit `std::filesystem::path`, `exists`, `create_directories` ; vérifiez les erreurs avec `std::error_code` pour éviter les exceptions dans le code de démarrage.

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

Même un compteur atomique partagé peut créer de la contention de cache. En HFT, on préfère des compteurs par cœur, des files SPSC et des structures alignées pour éviter la fausse répartition.

## CPP.11 Pièges fréquents

- **Référence ou pointeur pendant** : une référence vers un local, un élément de `vector` réalloué ou un objet détruit.
- **Copie implicite coûteuse** : passage par valeur d'un gros objet ou capture `[=]` d'un grand conteneur.
- **Exception dans le hot path** : allocation, déroulement de pile, incertitude de latence.
- **`std::endl` dans une boucle** : force un flush ; utilisez `'\n'`.
- **Mélange signé/non signé** : `size_t` et `int` dans une comparaison ou une soustraction.
- **Comportement indéfini** : accès hors borne via `operator[]`, `reinterpret_cast` abusif, lecture d'objet non initialisé, data race.
- **Polymorphisme coûteux** : `virtual` dans une boucle chaude, `dynamic_cast`, RTTI ; préférez templates, variantes fermées ou tables de fonctions.
- **Abstraction qui alloue** : `std::function` peut allouer, `std::string` peut allouer, `std::map` alloue un nœud par élément.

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
