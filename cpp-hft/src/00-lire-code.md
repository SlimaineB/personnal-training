# Lire du code C/C++ : méthode et syntaxe

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Dans un moteur HFT, on passe plus de temps à lire qu'à écrire : code d'un collègue, sortie de générateur, extrait de bibliothèque, diff de production. Ce chapitre donne une méthode reproductible pour aborder un fichier inconnu sans sauter de ligne, et les repères syntaxiques qui font gagner du temps. L'objectif n'est pas de réécrire le langage, mais de savoir répondre à sept questions sur n'importe quel bloc.

## 2. L'intuition

> **À retenir** : sept questions (entrée, types, propriétaire, flux, invariants, erreurs, tests) donnent une lecture fiable de n'importe quel bloc. Pour chaque vue ou pointeur, sachez qui possède la cible et jusqu'à quand. Et ne spéculez jamais sur un comportement : reproduisez-le avec le compilateur, les sanitizers et le débogueur.

## 3. La construction mentale

![Carte du chapitre : Lire du code C/C++ : méthode et syntaxe](assets/parcours/00-lire-code.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **La grille de lecture en sept étapes**
- **Durée de vie, portée et catégories de stockage**
- **Tableaux, pointeurs, vues et syntaxe des déclarations**
- **Vérifier une hypothèse : compilateur et débogueur**

## 4. Le mécanisme réel

### La grille de lecture en sept étapes

Face à un extrait, déroulez toujours la même séquence, même mentalement :

1. **Point d'entrée** : où commence l'exécution ? `main`, un test, un callback enregistré, le corps d'un thread ou un constructeur de thread ? Quelles fonctions sont appelées en premier ?
2. **Types** : quels types dominent (entiers de largeur fixe, pointeurs, références, classes, `std::span`, `std::atomic`) ? Quelles tailles et quelles plages ? Y a-t-il des conversions implicites ?
3. **Propriétaire** : qui possède chaque ressource, objet de pile, `unique_ptr`, `vector`, arène, descripteur de fichier, socket ? Qui la libère, et quand ?
4. **Flux de données** : d'où viennent les octets ou les valeurs, par quelles transformations passent-ils, où sont-ils écrits ? Repérez copies, vues et buffers.
5. **Invariants** : que doit toujours vérifier l'état, quantité positive, séquence croissante, prix non nul, taille suffisante, alignement ? Où sont-ils vérifiés, et que se passe-t-il s'ils sont violés ?
6. **Erreurs** : comment le code signale-t-il une entrée invalide, un échec d'allocation, une erreur système ? Les erreurs sont-elles propagées ou avalées silencieusement ?
7. **Tests** : quels cas limites sont couverts, vide, nul, négatif, trop grand, tronqué, doublon, concurrence ? Le composant est-il testable isolément ?

Appliquée à une fonction qui somme le notionnel d'une liste de transactions, la grille révèle vite ce qui manque : si `qty` est un `uint32_t` et le prix un `int64_t`, la multiplication doit convertir la quantité en 64 bits **avant** de multiplier. La grille signale aussi que rien ne vérifie un prix négatif ni un débordement, que le vecteur est emprunté par référence const et donc non copié, et que les cas utiles de test sont le vecteur vide, la quantité nulle et le produit proche de la limite. Une lecture qui répond aux sept questions prend quelques minutes et évite trois heures de débogage.

### Durée de vie, portée et catégories de stockage

Les objets se répartissent selon leur **durée de vie** et leur **catégorie de stockage**. Un objet automatique vit jusqu'à la fin de son bloc : il est créé sur la pile à l'entrée de la portée et détruit à la sortie, dans l'ordre inverse de construction. Un objet statique (variable globale, variable `static` locale ou de fichier) vit jusqu'à la fin du programme ; une variable `static` locale à une fonction est initialisée une seule fois, au premier passage. Un objet dynamique vit dans le tas jusqu'à `delete` ou à la destruction de son propriétaire intelligent. Un paramètre passé par valeur est un objet local de la fonction ; un paramètre par référence désigne un objet d'une autre durée de vie.

La portée détermine *où* un nom est visible ; la durée de vie détermine *quand* l'objet existe. Les deux se recoupent souvent mais pas toujours : une variable `static` locale n'est visible que dans la fonction, mais survit à l'appel ; un pointeur copié hors d'un bloc survit à la portée de la variable pointée et devient pendant. En C++, un `static` de fonction est initialisé de manière thread-safe (depuis C++11), mais l'ordre d'initialisation des variables globales réparties entre fichiers reste un piège : ne faites pas dépendre l'initialisation d'un global d'un autre global d'une autre unité. Préférez des fonctions de fabrique ou des `constexpr`.

Un cas concret : une fonction renvoyant `const std::string&` vers une variable locale compile sans avertissement mais rend une référence pendante ; tout accès ultérieur est indéfini. De même, `std::span` construit sur un `std::vector` local puis retourné pointe sur une mémoire libérée. La règle de lecture est simple : pour chaque pointeur, référence ou vue, tracez la ligne qui garantit que la cible vit plus longtemps que l'utilisateur.

### Tableaux, pointeurs, vues et syntaxe des déclarations

En C et C++, un tableau local `int t[10];` est un bloc contigu de 10 entiers ; l'expression `t` se convertit en `int*` vers son premier élément, et `sizeof(t)` ne fonctionne que dans la portée où le tableau est déclaré. Dans une fonction, `int t[]` dans un paramètre est en réalité un pointeur : la taille est perdue. C'est pourquoi les API modernes transmettent une **vue** (`std::span<const T>`) qui porte pointeur et taille ensemble, interdit les dépassements involontaires et documente le contrat. `std::span` ne possède rien : sa validité est liée à celle du buffer sous-jacent.

Les déclarations C++ se lisent en respectant la priorité : `const T&` est une référence vers un `T` constant ; `T const*` et `const T*` sont équivalents (pointeur modifiable vers `T` constant) ; `T* const` est un pointeur constant vers `T` modifiable ; `int (*f)(int)` est un pointeur de fonction. Le C++ ajoute `::` pour la résolution de portée et les namespaces (`std::uint64_t`, `hft::Book::apply`), `.` pour un objet, `->` pour un pointeur, `&` et `*` pour l'adresse et le déréférencement, `[]` pour l'indexation. Un `reinterpret_cast<const std::uint64_t*>(buf + 4)` se lit : « prendre l'adresse de l'octet 4 du buffer, la réinterpréter comme un pointeur vers un entier 64 bits non signé constant, puis lire les 8 octets à cette adresse », opération à ne faire que si l'alignement et l'aliasing sont garantis, ce qui n'est presque jamais le cas sur un buffer réseau.

| Écriture | Lecture |
|---|---|
| `const T& r = x;` | alias lecture seule, aucune copie |
| `T* p = &x;` | p contient l'adresse de x |
| `const T* const p = &x;` | pointeur constant vers donnée constante |
| `std::span<const T> s{ptr, n};` | vue sur n éléments, ne possède pas |
| `std::string_view sv = "AAPL";` | vue sur des caractères, ne possède pas |
| `std::uint64_t* p = reinterpret_cast<...>(buf + 4);` | réinterprétation, à justifier |

Les **templates** se lisent comme des fonctions ou des classes paramétrées : `std::vector<std::int64_t>` est un vecteur d'entiers 64 bits, `std::array<T, N>` un tableau de taille fixe connue à la compilation. Les **lambdas** se lisent en trois blocs : captures, paramètres, corps. Les **itérateurs** se lisent comme des pointeurs vers un élément, avec un `end()` qui désigne la position après le dernier. Les **surcharges** d'opérateurs (`operator[]`, `operator==`) peuvent cacher un coût ou une allocation : vérifiez l'implémentation avant de conclure qu'une ligne est gratuite.

Quelques pièges de syntaxe reviennent souvent en lecture. Le **most vexing parse** transforme `T x(U());` en déclaration de fonction plutôt qu'en variable ; utilisez `T x{U()};`. Les **narrowing conversions** interdisent un `double` vers `int` dans une initialisation par accolades, ce qui attrape des pertes de précision à la compilation. `auto` avec une référence ne déduit pas ce que l'on croit : `auto&` pour modifier, `const auto&` pour lire, `auto` pour copier. Un `=` dans une condition (`if (x = 0)`) compile et affecte au lieu de comparer : activez `-Wparentheses`. Une macro mal parenthésée se comporte comme du texte : préférez `constexpr` et les fonctions `inline`. Enfin, l'ordre d'évaluation des arguments d'une fonction n'est pas spécifié et un accès non séquencé (`a[i] = i++`) est un comportement indéfini : ne mélangez pas lecture et écriture dans la même expression.

### Vérifier une hypothèse : compilateur et débogueur

Ne devinez pas le comportement d'un code : faites-le parler. Le compilateur offre d'abord sa chaîne d'étapes : `-E` montre le texte après préprocesseur, `-S` l'assembleur, `-c` l'objet. Les avertissements maximaux (`-Wall -Wextra -Wpedantic`) et les sanitizers en test (`-fsanitize=address,undefined`) révèlent ce que la lecture ne voit pas. Pour observer une valeur intermédiaire, un `static_assert` ou un petit programme de reproduction vaut souvent mieux qu'une longue discussion.

Le débogueur `gdb` (ou `lldb`) complète la lecture statique. Compilez avec `-g -O0` pour conserver les symboles et désactiver les optimisations qui rendent le suivi confus. Les commandes de base : `break main` ou `break fichier.cpp:12` pose un point d'arrêt ; `run` démarre ; `next` avance d'une ligne sans entrer dans les appels ; `step` entre dans l'appel ; `print x` affiche une variable ; `print *p` affiche l'objet pointé ; `ptype x` donne le type ; `backtrace` affiche la pile d'appels ; `info locals` liste les locales ; `continue` reprend ; `quit` sort. La boucle de travail : formuler une hypothèse précise (« à cet instant, `total` vaut la somme de 1 à `i` »), poser un point d'arrêt au bon endroit, exécuter pas à pas et comparer l'observé au prédit.

Les erreurs de compilation les plus fréquentes ont des signatures reconnaissables. `undefined reference to ...` signale un symbole déclaré mais jamais défini ou une bibliothèque non liée ; `multiple definition` un symbole global défini dans deux unités ou dans un en-tête sans `inline` ; `was not declared in this scope` un en-tête manquant ou un nom hors portée ; `invalid conversion from const T* to T*` une tentative de retirer `const` ; `no matching function` une signature ou un type de paramètre incompatible. Lire l'erreur de haut en bas et à la ligne citée dans votre code, pas dans les en-têtes système, règle la majorité des cas.

Un exemple utile : la fonction récursive ou itérative qui calcule la somme de 1 à n. L'hypothèse « après la boucle, `total` vaut 15 pour n = 5 » se vérifie avec un point d'arrêt sur la ligne de retour et `print total`. Si le débogueur affiche 15, le code est correct pour ce cas ; il faut ensuite tester n = 0, n = 1 et un grand n pour vérifier les bornes et l'absence de débordement. La même démarche s'applique à un parseur : injecter un buffer tronqué, observer le retour d'erreur et vérifier qu'aucune lecture hors bornes n'a eu lieu sous ASan.

## 5. L'application

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Reformulez le problème traité par ce chapitre en trois phrases.
2. Donnez un exemple chiffré qui montre le mécanisme principal.
3. Citez deux pièges ou limites et la manière de les vérifier.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce chapitre préliminaire répond à une difficulté fréquente : on reconnaît un `if`, une boucle ou une fonction, mais on ne sait pas lire une ligne comme `const std::uint64_t* p = reinterpret_cast<const std::uint64_t*>(buf + 4);` ni deviner ce qu'elle fait dans un moteur HFT. L'objectif n'est pas de réécrire le langage en entier, mais de donner une **méthode de lecture** et le **vocabulaire syntaxique minimal** pour aborder les chapitres suivants sans sauter de ligne.

Chaque construction est expliquée avant d'être utilisée. Les exemples sont autonomes et compilables avec :

```text
g++ -std=c++20 -Wall -Wextra -Wpedantic exemple.cpp -o exemple
./exemple
```

Quand un exemple est donné comme sortie de compilateur ou de débogueur, il est placé dans un bloc `text` : ce n'est pas du code à compiler.

## L.1 Structure d'un programme : préprocesseur, includes, déclarations, définitions, `main`

Un fichier source C/C++ est appelé **unité de compilation**. Le compilateur le lit de haut en bas, mais le préprocesseur s'exécute avant la compilation réelle. Les lignes qui commencent par `#` sont des **directives du préprocesseur** : elles ne sont pas exécutées à l'exécution du programme, elles transforment le texte avant la compilation.

- `#include <cstdint>` inclut un en-tête de la bibliothèque standard (ou du système). Les chevrons cherchent dans les répertoires d'inclusion système.
- `#include "order.hpp"` inclut un en-tête local ou de projet ; les guillemets cherchent d'abord dans le répertoire courant ou les chemins du projet.
- `#define NOM (valeur)` définit une macro textuelle. À éviter quand un `constexpr` ou une fonction `inline` convient.
- `#if` / `#else` / `#endif` activent ou désactivent du code à la compilation.
- `#pragma once` ou une garde `#ifndef ... #define ... #endif` empêche d'inclure deux fois le même en-tête dans une unité de compilation.

Une **déclaration** dit au compilateur qu'un nom existe et quel est son type. Une **définition** fournit le contenu ou la zone mémoire. Par exemple, `std::int64_t doubler(std::int64_t x);` est une déclaration de fonction (elle se termine par `;`), tandis que la version avec un corps `{ ... }` est sa définition. Une variable déclarée est définie si le compilateur lui réserve une place et l'initialise.

Le point d'entrée d'un programme C/C++ est la fonction globale `int main()`. Le type de retour `int` est un code rendu au système d'exploitation : `0` signale le succès, une valeur non nulle une erreur. `main` peut prendre des paramètres pour les arguments de ligne de commande, mais beaucoup d'exemples de ce cours ne le font pas.

```cpp
// fichier: bonjour.cpp
#include <cstdint>
#include <iostream>

std::int64_t doubler(std::int64_t x);

std::int64_t doubler(std::int64_t x) {
    return x * 2;
}

int main() {
    const std::int64_t valeur = 21;
    std::cout << doubler(valeur) << "\n";
    return 0;
}
```

Lecture ligne par ligne :

1. `// ...` est un commentaire de ligne, ignoré par le compilateur.
2. `#include <cstdint>` apporte `std::int64_t`, un entier signé de 64 bits.
3. `#include <iostream>` apporte les flux standard, dont `std::cout`.
4. `std::int64_t doubler(std::int64_t x);` déclare la fonction : le compilateur sait qu'elle existe et qu'elle prend un `std::int64_t` pour rendre un `std::int64_t`.
5. La définition suivante donne le corps : `return x * 2;` calcule et rend le résultat. Le type de retour est écrit avant le nom.
6. `int main()` commence l'exécution. `const std::int64_t valeur = 21;` déclare et définit une constante de type entier 64 bits signé.
7. `std::cout << doubler(valeur) << "\n";` appelle `doubler`, puis envoie le résultat dans le flux de sortie standard, suivi d'un saut de ligne. `std::` signifie que `cout` appartient à l'espace de noms standard.
8. `return 0;` termine `main` et rend `0`.

Résultat attendu à l'exécution :

```text
42
```

À retenir pour la lecture : cherchez d'abord les `#include` (d'où viennent les types), puis les déclarations de fonctions, puis `main` (le point d'entrée), et seulement ensuite les définitions appelées par `main`.

## L.2 Types et littéraux : entiers, flottants, caractères, chaînes

Le type d'une variable détermine sa taille, sa plage de valeurs et les opérations possibles. En C/C++, les types natifs dépendent de la plateforme ; dès que la taille compte (formats binaires, compteurs, horodatages), utilisez `<cstdint>` : `std::int8_t`, `std::uint8_t`, `std::int16_t`, `std::uint16_t`, `std::int32_t`, `std::uint32_t`, `std::int64_t`, `std::uint64_t`. Le préfixe `u` signifie non signé (`unsigned`), donc les valeurs négatives sont impossibles et le débordement se fait modulo la puissance de deux.

Les types principaux :

- `bool` : `true` ou `false`.
- `char` : un petit caractère ou octet ; `signed char` et `unsigned char` sont distincts. `std::byte` (C++17) représente un octet brut sans sémantique de caractère.
- `short`, `int`, `long`, `long long` : entiers de tailles variables. Préférez les types `<cstdint>` pour les interfaces et les structures.
- `float`, `double`, `long double` : nombres à virgule flottante. `double` est le défaut usuel ; comparez avec une tolérance, jamais avec `==` sur un calcul.
- `void` : absence de type ; utilisé pour une fonction qui ne rend rien.
- `auto` : demande au compilateur de déduire le type depuis l'initialiseur (C++11).
- `nullptr` : pointeur nul typé en C++ ; remplace `NULL`.

Un **littéral** est une valeur écrite directement dans le code. Les préfixes et suffixes changent son type et sa base :

| Littéral | Sens | Remarque |
|---|---|---|
| `42` | décimal | type entier courant |
| `0x2A` | hexadécimal | `0x` suivi de chiffres 0-9, a-f |
| `0b101010` | binaire | C++14, utile pour les masques |
| `052` | octal | piège fréquent : `010` vaut 8 |
| `1'000'000` | séparateur de chiffres | C++14, purement lisible |
| `42u`, `42ul`, `42ull` | non signé, long, long long | les suffixes fixent le type |
| `42L`, `42LL` | long, long long signé | |
| `3.14`, `1.5e-3` | flottant double | notation scientifique possible |
| `1.5f` | flottant float | suffixe `f` |
| `'A'`, `'\n'` | caractère | apostrophes simples, échappements |
| `"AAPL"` | chaîne littérale | guillemets doubles, terminée par `'\0'` |
| `true`, `false` | booléens | |

Les échappements courants dans un caractère ou une chaîne sont `'\n'` (saut de ligne), `'\t'` (tabulation), `'\0'` (octet nul), `'\\'` (antislash), `'\''` (apostrophe) et `'\"'` (guillemet). Une chaîne littérale brute s'écrit `R"(texte)"` et ne traite pas les antislashs comme des échappements : pratique pour les chemins ou les expressions régulières.

```cpp
#include <cstdint>
#include <iostream>

int main() {
    const std::uint32_t masque = 0xFFu;
    const int binaire = 0b1010;
    const int hexadecimal = 0x2A;
    const std::int64_t grand = 1'000'000LL;
    const float ratio = 1.5e-2f;
    const char saut = '\n';
    const char* nom = "AAPL";

    std::cout << masque << ' ' << binaire << ' ' << hexadecimal << ' '
              << grand << ' ' << sizeof(ratio) << ' ' << nom << saut;
    return 0;
}
```

Lecture :

- `const std::uint32_t masque = 0xFFu;` : `0xFF` vaut 255 en hexadécimal ; le suffixe `u` confirme le type non signé.
- `0b1010` vaut 10 ; `0x2A` vaut 42.
- `1'000'000LL` vaut un million, type `long long` signé.
- `1.5e-2f` vaut `0.015` en `float` ; `1.5e-2` signifie `1.5 × 10^-2`.
- `sizeof(ratio)` rend le nombre d'octets du type `float`, généralement 4 sur x86-64. `sizeof` est un opérateur, pas une fonction.
- `const char* nom = "AAPL";` : `nom` est un pointeur vers le premier caractère de la chaîne littérale. La chaîne contient en réalité `'A','A','P','L','\0'`, soit 5 octets.
- `std::cout` enchaîne les valeurs séparées par `' '` ; `saut` provoque le retour à la ligne.

Résultat attendu sur une plateforme x86-64 Linux classique :

```text
255 10 42 1000000 4 AAPL
```

Piège de lecture : `sizeof` d'un pointeur (`sizeof(nom)`) donne la taille du pointeur (8 octets sur 64 bits), pas la longueur de la chaîne. Pour la longueur, on utilise `std::strlen` (C) ou `std::string` / `std::string_view` (C++).

## L.3 Déclarations, définitions, initialisation, affectation, `const`, `auto`

Distinguer ces quatre notions évite la moitié des erreurs de lecture :

- **Déclaration** : introduit un nom avec son type. `int x;` déclare `x`.
- **Définition** : crée l'objet ou fournit le corps. `int x = 3;` définit `x`.
- **Initialisation** : donne une valeur au moment de la création. `int x = 3;`, `int x{3};`, `int x(3);` sont des initialisations.
- **Affectation** : remplace la valeur d'un objet déjà existant. `x = 5;` est une affectation.

Une variable locale non initialisée contient une valeur indéterminée ; la lire est un comportement indéfini. Préférez l'initialisation à zéro avec `{}` : `int x{};` vaut `0`, `std::uint64_t total{};` vaut `0`, et un agrégat `Order o{};` initialise tous les champs à zéro. L'initialisation par liste `{}` interdit aussi les conversions restrictives silencieuses (par exemple `int x{3.5};` ne compile pas).

`const` promet qu'un objet ne sera pas modifié après son initialisation ; c'est une aide au lecteur et au compilateur. `constexpr` indique que la valeur ou la fonction peut être évaluée à la compilation. `auto` déduit le type depuis l'initialiseur : `auto n = std::int64_t{4};` donne `n` de type `std::int64_t` ; `auto& r = x;` déduit une référence ; `const auto& r = x;` déduit une référence const sans copie.

Les conversions entre types peuvent être **implicites** (l'ordinateur convertit seul) ou **explicites** avec un cast. Préférez `static_cast<T>(v)` aux casts C `(T)v` : il est visible, recherchable et refuse certaines conversions dangereuses. Une division entre deux entiers donne un entier : `7 / 2` vaut `3`, pas `3.5`. Pour obtenir une division flottante, convertissez au moins un opérande en flottant avant la division.

```cpp
#include <cstdint>
#include <iostream>

int main() {
    int non_init;
    (void)non_init;

    int compteur{};
    compteur = 3;

    const std::int64_t prix = 15'025;
    auto quantite = std::int64_t{4};
    auto copie = prix;
    const auto& alias = prix;
    const double moyenne = static_cast<double>(prix * quantite) / 100.0;

    std::cout << compteur << ' ' << alias << ' ' << copie << ' '
              << moyenne << "\n";
    return 0;
}
```

Lecture :

- `int non_init;` déclare sans initialiser. On ne la lit pas ; `(void)non_init;` dit explicitement au compilateur que l'absence d'utilisation est voulue, sans générer d'avertissement.
- `int compteur{};` initialise à zéro ; `compteur = 3;` affecte ensuite `3`.
- `const std::int64_t prix = 15'025;` définit une constante.
- `auto quantite = std::int64_t{4};` : le type de droite est `std::int64_t`, donc `quantite` est `std::int64_t`.
- `auto copie = prix;` copie la valeur. Modifier `copie` ne changerait pas `prix`.
- `const auto& alias = prix;` crée une référence const : `alias` est un autre nom pour `prix`, sans copie et sans droit de modification.
- `static_cast<double>(prix * quantite)` convertit le produit (60 100) en `double` ; la division par `100.0` donne `601.0`. Sans le cast, `prix * quantite / 100` serait une division entière et donnerait `601`, ce qui est ici le même résultat numérique mais pas le même type.
- `std::cout` affiche `3 15025 15025 601`.

Résultat attendu :

```text
3 15025 15025 601
```

## L.4 Expressions et opérateurs : arithmétique, comparaison, logique, bitwise, ternaire, priorité

Une **expression** produit une valeur ; elle peut être lue comme une formule. Les opérateurs principaux :

- Arithmétiques : `+`, `-`, `*`, `/`, `%` (reste de division entière), `++` et `--` (incrément/décrément). `++i` incrémente puis rend la nouvelle valeur, `i++` rend l'ancienne puis incrémente.
- Comparaison : `==`, `!=`, `<`, `<=`, `>`, `>=`. Le résultat est un `bool`.
- Logiques : `&&` (et), `||` (ou), `!` (non). `&&` et `||` évaluent paresseusement : dans `a && b`, `b` n'est pas évalué si `a` est faux ; dans `a || b`, `b` n'est pas évalué si `a` est vrai. C'est utile pour `p != nullptr && p->champ`.
- Bitwise : `&` (et bit à bit), `|` (ou bit à bit), `^` (ou exclusif), `~` (complément), `<<` (décalage gauche), `>>` (décalage droit). À réserver aux entiers non signés pour les masques et les formats binaires.
- Affectation : `=`, `+=`, `-=`, `*=`, `/=`, `%=`, `&=`, `|=`, `^=`, `<<=`, `>>=`.
- Ternaire : `condition ? valeur_si_vrai : valeur_si_faux`.
- Virgule : `a, b` évalue `a` puis `b` et rend `b` ; à éviter hors situations très locales comme `for`.
- Accès : `.` membre d'objet, `->` membre via pointeur, `[]` indice, `::` portée, `&` adresse, `*` déréférencement.

**Priorité** : en cas de doute, mettez des parenthèses. Les pièges classiques : `&` bit à bit est moins prioritaire que `==`, donc `x & 0x0F == 0` est lu comme `x & (0x0F == 0)` ; `a = b = c` affecte de droite à gauche ; `*p++` incrémente le pointeur puis déréférence l'ancienne adresse ; `(*p)++` incrémente la valeur pointée. Une table simplifiée du plus fort au plus faible : `::`, `.`/`->`/`[]`/appels, postfixes `++`/`--`, préfixes `!`/`~`/`++`/`--`/cast/`*`/`&`/`sizeof`, `*`/`/`/`%`, `+`/`-`, `<<`/`>>`, comparaisons `<`/`<=`/`>`/`>=`, `==`/`!=`, `&`, `^`, `|`, `&&`, `||`, `?:`, affectations, virgule.

```cpp
#include <cstdint>
#include <iostream>

int main() {
    const std::uint32_t a = 0b1100u;
    const std::uint32_t b = 0b1010u;
    const std::uint32_t et = a & b;
    const std::uint32_t ou = a | b;
    const std::uint32_t xor_ = a ^ b;
    const std::uint32_t decale = a << 1;
    const bool actif = (et != 0) && (a > b);
    const int maximum = (a > b) ? static_cast<int>(a) : static_cast<int>(b);

    std::cout << et << ' ' << ou << ' ' << xor_ << ' ' << decale << ' '
              << actif << ' ' << maximum << "\n";
    return 0;
}
```

Lecture :

- `a` vaut `1100` binaire soit 12 ; `b` vaut `1010` soit 10.
- `a & b` garde les bits présents des deux côtés : `1000` soit 8.
- `a | b` réunit les bits : `1110` soit 14.
- `a ^ b` garde les bits différents : `0110` soit 6.
- `a << 1` décale vers la gauche : `11000` soit 24. Pour un entier non signé, les décalages sont bien définis tant que le nombre de bits décalés est inférieur à la largeur du type.
- `(et != 0) && (a > b)` : `et` vaut 8 donc la première condition est vraie, puis `12 > 10` est vrai, résultat `1`.
- Le ternaire choisit `static_cast<int>(a)`, soit `12`. Les casts sont nécessaires ici pour que les deux branches aient le même type `int` avant l'affectation.
- `std::cout` affiche `bool` comme `0` ou `1` par défaut.

Résultat attendu :

```text
8 14 6 24 1 12
```

En HFT, les opérations bitwise servent à lire des champs binaires (`(v >> 8) & 0xFF`), à aligner des tailles (`(n + 63) & ~63`), à construire des masques et à écrire des variantes sans branche. Relisez toujours ces lignes en notant la largeur du type et la position des bits.

## L.5 Portée et durée de vie : blocs, pile, tas, `static`, objets détruits

La **portée** (*scope*) est la zone du texte où un nom est visible. Les accolades `{ ... }` créent une portée locale. Un nom déclaré dans un bloc interne peut **masquer** un nom externe du même nom : c'est légal mais souvent source de confusion. Le compilateur résout chaque nom par recherche depuis l'endroit courant vers les portées englobantes.

La **durée de vie** est la période pendant laquelle l'objet existe réellement en mémoire :

- **Automatique** (pile, *stack*) : objets locaux non `static`, détruits à la sortie de leur bloc. La pile est rapide mais limitée (quelques Mo par thread en général).
- **Statique** : variables globales, variables `static` locales ou de portée fichier, importantes pour toute la durée du programme. Une variable `static` locale est initialisée une seule fois.
- **Dynamique** (tas, *heap*) : objets créés avec `new`/`std::make_unique`/`malloc`, détruits explicitement ou par un destructeur de type propriétaire. Le tas est grand mais l'allocation est coûteuse et imprévisible.
- **De thread** (`thread_local`) : un objet par thread, détruit à la fin du thread.

Un pointeur ou une référence vers un objet détruit devient **pendant** (*dangling*) : le lire est un comportement indéfini. Une référence ne peut pas être nulle et ne se réassigne pas, mais elle ne prolonge pas la vie de l'objet référencé.

`std::make_unique<T>(args...)` crée un objet `T` sur le tas et rend un `std::unique_ptr<T>` qui le détruit automatiquement à la fin de sa portée. C'est un exemple de **RAII** (*Resource Acquisition Is Initialization*) : la ressource est libérée par le destructeur du propriétaire, pas par un appel manuel oublié.

```cpp
#include <iostream>
#include <memory>

static int global_vie = 1;

int main() {
    int locale = 2;
    {
        int locale = 3;
        std::cout << locale << ' ';
    }
    std::cout << locale << ' ' << global_vie << ' ';

    auto tas = std::make_unique<int>(4);
    std::cout << *tas << "\n";
    return 0;
}
```

Lecture :

- `static int global_vie = 1;` : variable de portée fichier, durée statique, visible dans tout le fichier.
- `int locale = 2;` : objet automatique dans `main`.
- Le bloc interne déclare une autre `locale` valant `3` : c'est un masquage. À la sortie du bloc, la `locale` interne est détruite et la `locale` externe redevient visible.
- `std::make_unique<int>(4)` alloue un `int` initialisé à `4` sur le tas. `tas` est le propriétaire ; `*tas` déréférence le pointeur intelligent pour lire la valeur.
- À la fin de `main`, `tas` est détruit et libère l'entier automatiquement, puis les locales sont détruites.

Résultat attendu :

```text
3 2 1 4
```

En lecture de code, demandez-vous toujours : qui possède cet objet, où commence sa vie, où finit-elle, et un pointeur ou une référence peut-il survivre au propriétaire ?

## L.6 Fonctions : signature, type de retour, paramètres, passage par valeur, pointeur, référence et `const`

Une fonction se lit comme un contrat : **type de retour**, **nom**, **liste de paramètres entre parenthèses**, puis un corps entre accolades. La **signature** au sens de la surcharge comprend le nom et les types des paramètres (et la portée classe/espace de noms) ; le type de retour ne sert pas à choisir entre deux surcharges. On peut déclarer plusieurs fonctions de même nom si leurs types de paramètres diffèrent : c'est la **surcharge** (*overloading*).

Avant toute utilisation dans une autre fonction, le compilateur doit connaître la déclaration (prototype). Le mot-clé `static` devant une fonction au niveau fichier lui donne une **liaison interne** : elle n'est visible que dans son unité de compilation. `inline` suggère au compilateur d'insérer le corps ; ce n'est pas une obligation. `noexcept` promet qu'une fonction ne lance pas d'exception ; si elle en lance, le programme termine.

Les modes de passage des paramètres :

- **Par valeur** `T x` : la fonction reçoit une copie. Modifier `x` ne change pas l'argument appelant. Pour un gros objet, la copie coûte cher.
- **Par pointeur** `T* p` : la fonction reçoit une adresse. Elle peut modifier l'objet pointé avec `*p` ou `p->membre`. Le pointeur peut être nul : vérifiez `if (p)`.
- **Par référence** `T& r` : la fonction reçoit un alias de l'argument, sans copie. `r` ne peut pas être nul et toute modification affecte l'appelant. La syntaxe d'appel est la même qu'un passage par valeur : `f(x)`.
- **Par référence const** `const T& r` : alias non modifiable, sans copie. C'est le défaut pour lire un gros objet comme `std::string` ou `std::vector`. La fonction peut recevoir un temporaire, car `const T&` prolonge sa vie pendant l'appel.
- **Par valeur pour les petits types** (`int`, pointeur, petit agrégat) : la copie est souvent moins chère qu'une indirection et ne crée pas de dépendance à la durée de vie de l'argument.

Une méthode membre `const` (par exemple `std::int64_t prix() const`) promet de ne pas modifier l'objet ; elle est appelable sur un objet const.

```cpp
#include <iostream>
#include <string>

static void par_valeur(int x) { x += 10; }
static void par_pointeur(int* p) { if (p) *p += 10; }
static void par_reference(int& r) { r += 10; }
static void par_const_ref(const std::string& s) { std::cout << s.size() << ' '; }

int main() {
    int a = 1;
    int b = 1;
    int c = 1;
    par_valeur(a);
    par_pointeur(&b);
    par_reference(c);
    std::cout << a << ' ' << b << ' ' << c << ' ';
    par_const_ref("AAPL");
    std::cout << "\n";
    return 0;
}
```

Lecture :

- `par_valeur(a)` copie `1` dans `x` ; `x += 10` modifie la copie, puis la copie est détruite. `a` reste `1`.
- `par_pointeur(&b)` passe l'adresse de `b`. `p` n'est pas nul ; `*p += 10` modifie `b` à `11`.
- `par_reference(c)` lie `r` à `c` ; `r += 10` modifie `c` à `11`.
- `par_const_ref("AAPL")` construit un `std::string` temporaire, le passe par référence const sans le copier à l'intérieur de la fonction, affiche sa taille (`4`), puis le temporaire est détruit.
- L'affichage final produit `1 11 11 4 `.

Résultat attendu :

```text
1 11 11 4
```

Pour lire un appel comme `parse(buf, sizeof(buf), &sortie)`, repérez les `&` (l'appelant donne une adresse pour que la fonction écrive dans `sortie`) et les `*` dans la signature (la fonction déréférence pour écrire). Pour un appel comme `parse(view, sortie)`, vérifiez dans la signature si `sortie` est une référence, une référence const ou une copie.

## L.7 Tableaux, pointeurs, décroissance et vues

Un tableau C de taille fixe `T tab[N]` est une zone contiguë de `N` éléments de type `T`. `tab[i]` est strictement équivalent à `*(tab + i)` : on calcule l'adresse `tab` décalée de `i` éléments (pas `i` octets), puis on déréférence. Il n'y a **aucune vérification de borne** : `tab[N]` compile et lit hors de la zone, ce qui est un comportement indéfini.

Quand un tableau est passé à une fonction, il **décroît** en pointeur vers son premier élément (`T*`). La fonction ne connaît plus `N` : `sizeof(tab)` dans la fonction donnerait la taille d'un pointeur. C'est pourquoi on passe traditionnellement un couple `(pointeur, taille)` ou une vue C++ `std::span<T>`.

`std::array<T, N>` (C++) possède sa taille et ne décroît pas implicitement ; `std::span<T>` (C++20) est une **vue non propriétaire** sur une zone contiguë (un pointeur et une taille), qui ne copie pas les données et ne prolonge pas leur durée de vie. `std::string_view` joue le même rôle pour des caractères.

Pour les pointeurs :

- `&x` rend l'adresse de `x` ; `T* p = &x;` déclare un pointeur vers `T`.
- `*p` lit ou écrit l'objet pointé ; `p->m` est équivalent à `(*p).m`.
- Un pointeur nul `nullptr` ne pointe vers rien ; le déréférencer est interdit.
- `p + i` avance de `i` éléments ; `p[i]` lit l'élément d'indice `i` ; `p - q` donne la distance en éléments entre deux pointeurs du même tableau.
- `p + N` (un past-the-end) est valide comme adresse mais ne doit pas être déréférencé.

Une chaîne C est un tableau de `char` terminé par `'\0'`. `"AAPL"` est un tableau de 5 `char` dont le dernier est nul ; `"AAPL"[0]` vaut `'A'`. Ne confondez pas `char` (un caractère) et `char*` / `const char*` (adresse d'un caractère, souvent d'une chaîne).

```cpp
#include <cstddef>
#include <iostream>
#include <span>

static int somme(const int* p, std::size_t n) {
    int total = 0;
    for (std::size_t i = 0; i < n; ++i) total += p[i];
    return total;
}

static int somme_span(std::span<const int> vue) {
    int total = 0;
    for (int v : vue) total += v;
    return total;
}

int main() {
    int tab[4] = {1, 2, 3, 4};
    const std::size_t n = sizeof(tab) / sizeof(tab[0]);
    std::cout << somme(tab, n) << ' ' << somme_span(tab) << ' '
              << *(tab + 2) << ' ' << "AAPL"[0] << "\n";
    return 0;
}
```

Lecture :

- `int tab[4] = {1, 2, 3, 4};` crée 4 entiers contigus. Rien n'indique dans le type que la taille est 4 en dehors de cette déclaration.
- `sizeof(tab) / sizeof(tab[0])` calcule `16 / 4 = 4` dans la portée où `tab` est encore un tableau (ici `main`). C'est l'idiome C pour obtenir le nombre d'éléments.
- `somme(tab, n)` : `tab` décroît en `const int*` ; la boucle utilise `p[i]` avec `i` de type `std::size_t`, un entier non signé adapté aux tailles.
- `somme_span(tab)`: `tab` se convertit implicitement en `std::span<const int>` pointant sur les 4 éléments ; la boucle `for (int v : vue)` copie chaque `int` par valeur, ce qui est peu coûteux.
- `*(tab + 2)` : `tab + 2` pointe sur le troisième élément, le déréférencement donne `3`.
- `"AAPL"[0]` lit le premier caractère de la chaîne littérale, soit `'A'`.
- `std::cout` affiche `10 10 3 A`.

Résultat attendu :

```text
10 10 3 A
```

Piège : `sizeof(tab) / sizeof(tab[0])` ne fonctionne plus si `tab` est un paramètre de fonction, car il a décroi en pointeur. Dans ce cas, `sizeof(tab)` vaut la taille du pointeur, pas celle du tableau.

## L.8 Structures, classes, membres et opérateurs `.`, `->`, `::`, `&`, `*`, `[]`, casts, `auto`, namespaces

Une `struct` regroupe des champs nommés (ses **membres**) dans un seul type. Une `class` est identique, avec un accès `private` par défaut ; dans une `struct`, l'accès par défaut est `public`. Les membres peuvent être des données ou des fonctions appelées **méthodes** :

- `objet.membre` accède à un membre ou appelle une méthode sur un objet (ou une référence) : `o.prix()`.
- `pointeur->membre` est l'équivalent de `(*pointeur).membre` : `p->prix`.
- `Nom::membre` qualifie un nom dans un espace de noms, une classe ou une énumération : `hft::Order`, `EngineState::Running`, `hft::Order::max_id`.
- `&objet` prend l'adresse ; `*pointeur` déréférence ; `tableau[i]` indexe (et peut appeler un `operator[]` sur une classe).
- `.` et `->` peuvent être surchargés par un type, mais leur lecture reste : accès à un membre.

Un **constructeur** porte le nom de la classe, n'a pas de type de retour et initialise l'objet. La liste d'initialisation `: membre_(valeur)` précède le corps et initialise directement les membres ; c'est plus efficace et obligatoire pour certains membres que d'affecter dans le corps. Un **destructeur** s'écrit `~Classe()` et libère les ressources. Les méthodes peuvent être `const` pour promettre qu'elles ne modifient pas l'objet.

Les **espaces de noms** (`namespace hft { ... }`) évitent les collisions de noms. En lecture, `std::vector` signifie « le type `vector` dans l'espace de noms `std` ». En pratique, on écrit rarement `using namespace std;` dans du code sérieux ; on préfère `std::` explicite ou des alias locaux.

Les **casts** convertissent un type en un autre :

- `static_cast<T>(expr)` : conversion vérifiable à la compilation (entier vers flottant, pointeur de base vers pointeur dérivé si la relation est connue, etc.). À préférer dans presque tous les cas.
- `reinterpret_cast<T>(expr)` : réinterprète les bits d'un pointeur ou d'un entier ; très dangereux, réservé aux interfaces bas niveau et aux buffers alignés.
- `const_cast<T>(expr)` : retire ou ajoute `const` ; modifier un objet réellement const via ce cast est un comportement indéfini.
- `dynamic_cast<T>(expr)` : conversion polymorphe vérifiée à l'exécution ; coûteuse, à éviter sur le hot path.

`auto` déduit le type d'une variable depuis l'initialiseur. `auto&` déduit une référence, `const auto&` une référence const. `auto` ne remplace pas la documentation d'un type de domaine (prix, quantité, identifiant) : utilisez-le pour les itérateurs, les types longs de la STL ou les variables locales évidentes, et restez explicite pour les interfaces.

```cpp
#include <cstdint>
#include <iostream>

namespace hft {
class Order {
public:
    static constexpr std::int64_t unite = 1;

    Order(std::uint64_t id, std::int64_t prix) : id_(id), prix_(prix) {}
    std::int64_t prix() const noexcept { return prix_; }
    void appliquer(std::int64_t delta) { prix_ += delta; }

private:
    std::uint64_t id_;
    std::int64_t prix_;
};

struct Niveau {
    std::int64_t prix;
    std::uint32_t quantite;
};
} // namespace hft

int main() {
    hft::Order o{7, 10'000};
    o.appliquer(25);

    hft::Niveau niveau{10'025, 300};
    hft::Niveau* p = &niveau;
    const std::int64_t prix = p->prix;
    const double arrondi = static_cast<double>(prix / 100);
    const auto unite = hft::Order::unite;

    std::cout << o.prix() << ' ' << prix << ' ' << p->quantite << ' '
              << arrondi << ' ' << unite << "\n";
    return 0;
}
```

Lecture :

- `namespace hft { ... }` place `Order`, `Niveau` et `unite` dans l'espace `hft`.
- Dans `Order`, `static constexpr std::int64_t unite = 1;` est une constante partagée par la classe, accessible avec `hft::Order::unite` : le `::` qualifie le membre statique.
- Le constructeur `Order(std::uint64_t id, std::int64_t prix) : id_(id), prix_(prix) {}` initialise `id_` et `prix_` directement depuis les paramètres. Le suffixe `_` distingue les membres des paramètres.
- `hft::Order o{7, 10'000};` construit un objet local sur la pile ; l'initialisation par accolades appelle le constructeur.
- `o.appliquer(25)` appelle une méthode non const qui modifie `prix_` ; `prix_` vaut alors `10 025`.
- `o.prix()` appelle une méthode `const noexcept` : elle lit sans modifier et promet de ne pas lancer d'exception.
- `hft::Niveau niveau{10'025, 300};` agrège deux champs publics : l'agrégat est initialisé dans l'ordre des champs.
- `hft::Niveau* p = &niveau;` prend l'adresse de `niveau` ; `p->prix` lit `10 025` ; `p->quantite` lit `300`.
- `prix / 100` est une division entière qui donne `100`, puis `static_cast<double>` donne `100.0` ; `std::cout` affiche `100`.
- `unite` vaut `1`.

Résultat attendu :

```text
10025 10025 300 100 1
```

## L.9 Templates, lambdas, itérateurs et STL, `std::` et includes

La bibliothèque standard C++ (STL) fournit des conteneurs (`std::vector`, `std::array`, `std::string`, `std::map`, `std::unordered_map`), des algorithmes (`std::sort`, `std::find`, `std::accumulate`) et des vues (`std::span`, `std::string_view`). Chaque élément est déclaré dans un en-tête (`<vector>`, `<algorithm>`, `<span>`) et vit dans l'espace de noms `std`. En lecture, si vous voyez `std::vector`, cherchez `#include <vector>` en haut du fichier.

Un **template** est un modèle de fonction ou de classe paramétré par un ou plusieurs types ou valeurs. La syntaxe commence par `template <typename T>` (ou `template <class T>`) juste avant la fonction ou la classe. Le compilateur génère une version concrète pour chaque type utilisé : `plus_grand<int>`, `plus_grand<std::int64_t>`, etc. L'argument de type est souvent déduit des arguments de la fonction, ou donné explicitement avec `plus_grand<std::int64_t>(a, b)`. Les templates servent au polymorphisme statique sans coût d'indirection à l'exécution, mais augmentent la taille du binaire et le temps de compilation.

Une **lambda** est une fonction anonyme écrite sur place : `[captures](paramètres) -> type_retour { corps }`. Le type de retour est souvent déduit. La liste de captures indique comment la lambda accède aux variables de la fonction englobante : `[]` rien, `[x]` copie de `x`, `[&x]` référence vers `x`, `[=]` copie tout ce qui est utilisé, `[&]` référence tout ce qui est utilisé, `[&, x]` référence par défaut et copie pour `x`. Une lambda peut être appelée immédiatement (`[](int x){ return x + 1; }(2)`) ou passée à un algorithme. Attention aux captures par référence : si la lambda survit à la portée des variables capturées, les références deviennent pendantes.

Les **itérateurs** sont des objets qui désignent une position dans un conteneur. `conteneur.begin()` désigne le premier élément, `conteneur.end()` désigne la position après le dernier ; le parcours standard est `for (auto it = c.begin(); it != c.end(); ++it)`. `*it` lit l'élément désigné. La boucle `for (auto v : c)` (range-for) est du sucre pour ce parcours ; `for (auto& v : c)` évite la copie et permet de modifier, `for (const auto& v : c)` évite la copie seule.

```cpp
#include <algorithm>
#include <cstdint>
#include <iostream>
#include <vector>

template <typename T>
static T plus_grand(const T& a, const T& b) {
    return a > b ? a : b;
}

int main() {
    std::vector<std::int64_t> prix{150, 250, 75, 400};
    const auto maximum = *std::max_element(prix.begin(), prix.end());
    std::sort(prix.begin(), prix.end());

    std::int64_t total = 0;
    for (const auto& p : prix) total += p;

    auto double_si_grand = [](std::int64_t x) { return x > 100 ? x * 2 : x; };

    std::cout << plus_grand(3, 7) << ' ' << maximum << ' '
              << prix.front() << ' ' << total << ' '
              << double_si_grand(150) << "\n";
    return 0;
}
```

Lecture :

- `template <typename T>` déclare le paramètre de type `T` pour la fonction suivante. `const T& a` et `const T& b` évitent la copie. `plus_grand(3, 7)` déduit `T = int` et rend `7`.
- `std::vector<std::int64_t> prix{150, 250, 75, 400};` crée un vecteur dynamique de 4 entiers 64 bits.
- `std::max_element(prix.begin(), prix.end())` parcourt l'intervalle `[begin, end)` et retourne un itérateur sur le plus grand élément (`400`). `*` déréférence l'itérateur pour obtenir la valeur. On copie la valeur dans `maximum` avant de trier.
- `std::sort` trie le vecteur en place ; les éléments deviennent `75, 150, 250, 400`. `prix.front()` lit le premier élément, `75`.
- La boucle range-for lit chaque élément par référence const sans copie ; `total` vaut `75 + 150 + 250 + 400 = 875`.
- `auto double_si_grand = [](std::int64_t x) { ... };` définit une lambda qui capture `[]` (rien). Pour `150`, elle rend `300`. Son type est un type unique généré par le compilateur ; on le stocke avec `auto` car on ne peut pas l'écrire facilement.
- Les valeurs affichées sont `7 400 75 875 300`.

Résultat attendu :

```text
7 400 75 875 300
```

## L.10 Erreurs fréquentes de compilation et d'édition de liens

Un message du compilateur se lit en trois parties : le fichier, la ligne et la colonne, puis le niveau (`error`, `warning`, `note`). Les `note` expliquent souvent une instanciation de template ou une déclaration précédente. Commencez toujours par la **première erreur** : les suivantes sont souvent des conséquences.

Erreurs de compilation classiques :

- `expected ';' after expression` : point-virgule manquant, souvent à la ligne précédente.
- `'x' was not declared in this scope` : nom mal orthographié, portée incorrecte, en-tête manquant, ou namespace omis (`std::`).
- `no matching function for call to ...` : mauvais nombre ou types d'arguments ; lisez les notes de candidats.
- `cannot convert ... from ... to ...` : conversion implicite interdite ; utilisez `static_cast` si elle est voulue.
- `redefinition of ...` : même nom défini deux fois dans la même unité, souvent un en-tête sans garde inclus deux fois.
- `invalid use of incomplete type` : type déclaré mais pas défini ; il manque un `#include`.
- `warning: unused variable` ou `-Wconversion` : le compilateur signale un risque ; en projet, traitez ces avertissements avec `-Werror`.
- `static assertion failed` : un `static_assert` a échoué à la compilation, par exemple un layout de structure inattendu.

Erreur d'**édition de liens** (*linker*) : la compilation a réussi, mais l'éditeur de liens ne trouve pas un symbole ou en trouve deux.

- `undefined reference to 'fonction()'` : la déclaration existe, mais pas la définition ; il manque un fichier `.cpp`/`.c`, un objet `.o`, une bibliothèque (`-l...`) ou le nom est dans un mauvais namespace / sans `extern "C"`.
- `multiple definition of 'variable'` : une variable globale est définie dans un en-tête inclus par plusieurs unités ; mettez `extern` dans l'en-tête et la définition dans un seul `.cpp`, ou utilisez `inline` (C++17).
- `undefined reference to vtable for ...` : destructeur virtuel ou méthode virtuelle déclarée sans définition.

Outils de diagnostic utiles :

```text
g++ -std=c++20 -Wall -Wextra -Wpedantic -c fichier.cpp -o fichier.o
nm -C fichier.o
objdump -d -M intel fichier.o
g++ fichier.o autre.o -o programme
ldd programme
```

`-c` compile sans lier ; `nm -C` liste les symboles définis et non définis (avec démanglement des noms C++) ; `objdump -d` montre le code assembleur ; `ldd` liste les bibliothèques dynamiques requises. En lecture d'un projet, vérifiez que chaque `.cpp` est bien listé dans le build (CMake, Makefile) : un fichier oublié produit typiquement un `undefined reference`.

## L.11 Méthode de lecture en 7 étapes

Pour lire n'importe quel extrait C/C++, appliquez la séquence suivante, même mentalement :

1. **Point d'entrée** : où commence l'exécution (`main`, un test, un callback enregistré, un constructeur de thread) ? Quelles fonctions sont appelées en premier ?
2. **Types** : quels types dominent (entiers de largeur fixe, pointeurs, références, classes, `std::span`, `std::atomic`) ? Quelles tailles et quelles plages ? Y a-t-il des conversions implicites ?
3. **Propriétaire** : qui possède chaque ressource (objet sur la pile, `unique_ptr`, `vector`, arène, descripteur de fichier, socket) ? Qui la libère et quand ?
4. **Flux de données** : d'où viennent les octets ou valeurs d'entrée, par quelles transformations passent-ils, où sont-ils écrits ? Repérez les copies, les vues et les buffers.
5. **Invariants** : que doit toujours vérifier l'état (quantité positive, séquence croissante, prix non nul, taille suffisante, alignement) ? Où sont-ils vérifiés ?
6. **Erreurs** : comment le code signale-t-il une entrée invalide, une allocation échouée, une erreur système (code de retour, `std::optional`, exception, `errno`) ? Les erreurs sont-elles propagées ou ignorées ?
7. **Tests** : quels cas limites sont testés (vide, nul, négatif, trop grand, tronqué, doublon, concurrence) ? Le code est-il testable isolément ?

Appliquons la méthode à cet exemple :

```cpp
#include <cstdint>
#include <iostream>
#include <vector>

struct Trade {
    std::int64_t prix;
    std::uint32_t qty;
};

static std::int64_t notionnel(const std::vector<Trade>& trades) {
    std::int64_t total = 0;
    for (const Trade& t : trades) {
        if (t.qty == 0) continue;
        total += static_cast<std::int64_t>(t.qty) * t.prix;
    }
    return total;
}

int main() {
    std::vector<Trade> trades{{100, 2}, {150, 0}, {200, 3}};
    std::cout << notionnel(trades) << "\n";
    return 0;
}
```

1. **Point d'entrée** : `main` construit un vecteur de trois `Trade`, puis appelle `notionnel` et affiche le résultat. `notionnel` est `static`, donc visible seulement dans ce fichier.
2. **Types** : `Trade` contient un prix signé 64 bits et une quantité non signée 32 bits. `std::vector<Trade>` est un conteneur dynamique. `const std::vector<Trade>&` évite la copie du vecteur dans `notionnel`. La boucle utilise `const Trade&`.
3. **Propriétaire** : `trades` est un objet local de `main`, propriétaire de son tampon interne ; il est détruit à la fin de `main`. `notionnel` ne possède rien, elle emprunte les données par référence const.
4. **Flux de données** : les éléments sont lus un par un ; `t.qty == 0` saute l'élément ; sinon la quantité est convertie en `std::int64_t`, multipliée par le prix, puis ajoutée à `total`. Le résultat remonte par `return` et est écrit sur `std::cout`.
5. **Invariants** : le code suppose implicitement que `prix` est positif ou nul et que `t.qty * t.prix` ne déborde pas `std::int64_t`. Ce n'est pas vérifié. Un prix négatif pourrait rendre le total incohérent ; un très grand produit déborderait (comportement indéfini sur signé).
6. **Erreurs** : aucune erreur n'est signalée pour un prix négatif, une quantité énorme ou un dépassement. Le code ne rend pas de statut ; il pourrait lever une exception ou retourner un `std::optional`/une structure d'erreur. Un `continue` ignore silencieusement les quantités nulles, ce qui est une décision métier à vérifier.
7. **Tests** : cas utiles : vecteur vide (attendu `0`), un seul trade à quantité nulle (`0`), trade normal (`100 * 2 = 200`), prix négatif (rejet ou valeur à définir), produit proche de la limite de `std::int64_t` pour détecter le débordement. Calcul manuel de l'exemple : `100*2 = 200`, ligne nulle ignorée, `200*3 = 600`, total `800`.

Résultat attendu :

```text
800
```

Cette grille est réutilisable pour tous les modules : dès qu'un bloc de code paraît dense, écrivez ces sept lignes dans vos notes avant de lire les détails.

## L.12 Vérifier une hypothèse avec le compilateur et le débogueur

Ne devinez pas le comportement : vérifiez-le. Le compilateur et le débogueur sont les deux outils de lecture les plus puissants.

**Étapes de compilation** : `g++ -E fichier.cpp` s'arrête après le préprocesseur et montre le texte inclus et les macros développées ; `g++ -S fichier.cpp` produit l'assembleur ; `g++ -c fichier.cpp -o fichier.o` produit un objet ; l'édition de liens produit l'exécutable. Pour un examen rapide, demandez au compilateur les avertissements maximaux (`-Wall -Wextra -Wpedantic`) et les sanitizers en test (`-fsanitize=address,undefined`).

**Débogueur `gdb`** : compilez avec `-g -O0` pour conserver les symboles et désactiver les optimisations qui compliquent le suivi. Les commandes de base :

- `gdb -q ./programme` lance le débogueur.
- `break main` ou `break fichier.cpp:12` pose un point d'arrêt.
- `run` démarre le programme ; `continue` reprend jusqu'au point d'arrêt suivant.
- `next` exécute la ligne suivante sans entrer dans les appels ; `step` entre dans l'appel.
- `print x` affiche une variable ; `print *p` affiche l'objet pointé ; `ptype x` affiche le type de `x`.
- `backtrace` (ou `bt`) affiche la pile d'appels ; `info locals` affiche les variables locales.
- `quit` quitte.

Prenons un programme simple :

```cpp
#include <iostream>

static int somme(int n) {
    int total = 0;
    for (int i = 1; i <= n; ++i) total += i;
    return total;
}

int main() {
    std::cout << somme(5) << "\n";
    return 0;
}
```

Hypothèse à vérifier : « pendant la boucle, `total` vaut la somme des entiers de 1 à `i`, puis `somme(5)` rend 15 ». Compilation et session de débogage (les chemins et adresses varient, seul le déroulé compte) :

```text
$ g++ -std=c++20 -g -O0 -Wall -Wextra -Wpedantic somme.cpp -o somme
$ gdb -q ./somme
(gdb) break somme
Breakpoint 1 at 0x...: file somme.cpp, line 4.
(gdb) run
Breakpoint 1, somme (n=5) at somme.cpp:4
(gdb) next
5       int total = 0;
(gdb) next
6       for (int i = 1; i <= n; ++i) total += i;
(gdb) print n
$1 = 5
(gdb) next
6       for (int i = 1; i <= n; ++i) total += i;
(gdb) print i
$2 = 2
(gdb) print total
$3 = 1
(gdb) continue
15
[Inferior 1 exited normally]
```

Lecture de la session : `break somme` arrête l'exécution à l'entrée de la fonction ; `print n` confirme le paramètre `5` ; après une itération, `i` vaut 2 et `total` vaut 1 (la somme de 1 à 1). `continue` laisse le programme finir et afficher `15`. Ce type de vérification est indispensable pour les pointeurs, les tailles de structures, les indices de boucle et les états d'objets.

Pour vérifier un layout ou une taille sans exécuter, utilisez `static_assert(sizeof(Order) == 24);` dans le code, ou compilez un petit programme qui affiche `sizeof` et `offsetof`. Pour vérifier qu'un comportement indéfini n'est pas masqué, compilez avec `-fsanitize=address,undefined` et exécutez les tests ; pour la concurrence, utilisez `-fsanitize=thread`. Enfin, pour vérifier une hypothèse sur un algorithme, écrivez un test minimal avec assertions (`assert` ou vérification manuelle et code de retour non nul) plutôt que de regarder seulement la sortie à l'œil.
<!-- DETAIL:FIN -->
