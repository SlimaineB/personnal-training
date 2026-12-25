# Avant-propos — mode d'emploi

Ce cours est un tutoriel complet de **C et C++ orienté performance et trading haute fréquence (HFT)**. Il part de zéro pour les deux langages, puis construit progressivement les compétences d'ingénierie nécessaires à un chemin critique déterministe : maîtrise du modèle mémoire, cache et allocations, concurrence sans verrou, réseau et I/O, décodage binaire, carnet d'ordres, mesure de latence, build reproductible, CI/CD, benchmark, déploiement et exploitation.

Le fil rouge est un **moteur de trading didactique** : un flux de market data binaire est décodé sans allocation, mis à jour dans un carnet compact, confronté à des règles de risque, transformé en décision et transmis dans un budget de latence mesuré. Chaque module ajoute une couche au moteur ou à son outillage. Le code présenté est volontairement autonome et compilable avec GCC ou Clang récents, sans dépendre d'un framework propriétaire.

> **Avertissement**
> Les exemples réseau, mémoire, `mmap`, `mlock`, affinité CPU, ordonnancement temps réel, `io_uring`, AF_XDP, DPDK, options de compilation et déploiement modifient le comportement d'une machine. Testez-les dans un environnement de formation ou une machine dédiée. Ne désactivez jamais des protections de sécurité, ne copiez pas de code `unsafe` ou bas niveau sans comprendre ses invariants, et ne mettez jamais une clé de trading réelle dans un exercice. Les ordres de grandeur de latence et de débit dépendent du matériel, du noyau, du réseau et de la charge : mesurez votre propre baseline.

**Durée** : environ 45 heures de contenu structuré, TP inclus, plus 12 à 16 heures pour les préliminaires si vous débutez en C/C++, plus 2 heures d'examen blanc. **Niveau** : débutant à avancé. **Prérequis** : aucune connaissance préalable de C ou C++ si vous suivez les deux chapitres de bases ; Linux, ligne de commande, Git et notions de mémoire ou de réseau facilitent la suite.

## Comment utiliser ce support

- Si vous débutez en C : lisez **Les bases de C — premiers pas**, compilez chaque exemple et faites les exercices avant le module 1.
- Si vous venez de C ou d'un autre langage : lisez **Les bases de C++ — passage au C++ moderne** en entier, puis relisez les pièges de propriété, d'exceptions et de move semantics.
- Si vous êtes déjà à l'aise avec C et C++ : parcourez les deux chapitres en diagonale, puis attaquez le module 1. Les modules 2 à 10 supposent que vous savez compiler, lire un message d'erreur et utiliser un débogueur.
- Les TP sont progressifs : chacun produit un composant réutilisé dans le TP suivant et dans le projet final. Les corrigés sont en annexe E.

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **Préliminaires C — Les bases de C** | Compilation, types, entrées/sorties, conditions, boucles, fonctions, tableaux, pointeurs, chaînes, structures, allocation dynamique, fichiers, erreurs, pièges, exercices corrigés | Exercices guidés |
| **Préliminaires C++ — passage au C++ moderne** | Références, `const`, RAII, classes, constructeurs/destructeurs, smart pointers, STL, algorithmes, lambdas, move semantics, templates, exceptions, pièges, exercices corrigés | Exercices guidés |
| **1 — Outillage, build reproductible et DevOps C/C++** | Chaîne de compilation, flags, CMake/Ninja, dépendances, ABI, symboles, sanitizers, analyse statique, CI/CD, cache, artefacts, SBOM, signatures | TP 1 : projet CMake, CI locale et chaîne de qualité |
| **2 — Types, layout et zéro allocation** | Types de largeur fixe, endianness, padding, alignement, AoS/SoA, hot/cold, arènes, pools, `std::array`, `std::span`, `bit_cast`, objets en place | TP 2 : structures compactes et arène d'ordres |
| **3 — Optimisation, compilateur et microarchitecture** | `-O3`, LTO, PGO, aliasing, branches, prédiction, dispatch, inlining, SIMD, intrinsics, désassemblage, pièges UB | TP 3 : microbenchmark d'un parseur et d'un matching |
| **4 — Mémoire, caches, TLB et NUMA** | Hiérarchie cache, fausse répartition, alignement, huge pages, `mlock`, first-touch, NUMA, allocateurs, défauts de page | TP 4 : fausse répartition, arène et placement NUMA |
| **5 — Concurrence, atomics et lock-free** | Modèle mémoire C++11+, `atomic`, acquire/release, fences, spinlocks, SPSC ring buffer, busy polling, affinité, TSAN | TP 5 : file SPSC sans verrou et test de stress |
| **6 — Réseau, sockets et I/O faible latence** | UDP multicast, TCP, options, non-bloquant, epoll, busy polling, `io_uring`, AF_XDP/DPDK, horodatage, zéro-copie | — |
| **7 — Décodage binaire, carnet et risque** | SBE/ITCH/FIX minimal, parseur zéro-copie, gaps de séquence, carnet compact, tables plates, risque pré-trade, kill switch, réconciliation | TP 6 : parseur, carnet et portail de risque |
| **8 — Mesure, benchmark et performance en CI** | `rdtsc`/`clock_gettime`, histogrammes, coordinated omission, warm-up, perf/PMU, flamegraphs, Google Benchmark, gates de régression | — |
| **9 — Architecture HFT et exploitation DevOps** | Topologie single-writer, handoff lock-free, événements, rejeu, observabilité, CI/CD, déploiement, rollback, runbook, sécurité | — |
| **10 — Projet final guidé** | Assemblage du moteur tick-to-trade, budget de latence, tests de défaillance, rejeu déterministe, audit et dossier d'exploitation | Projet intégrateur |

Les annexes contiennent un glossaire (A), des checklists de revue et de production (B), des sources primaires (C), un formulaire et un aide-mémoire de commandes (D), et les corrigés des TP et de l'examen (E).

## Les principes directeurs

1. **La correction d'abord, la performance ensuite.** Un benchmark rapide sur du code avec comportement indéfini, fuite mémoire ou data race ne prouve rien.
2. **Mesurer avant d'optimiser.** Définissez le point de mesure, la charge, le percentile et le coût de l'instrumentation. Un gain non reproductible n'est pas un gain.
3. **Le chemin critique ne doit pas allouer.** Pré-allouer, pré-toucher, verrouiller les pages et supprimer les appels système évitent des queues imprévisibles.
4. **La localité domine.** Layout compact, accès séquentiels, thread et buffer sur le même nœud NUMA, pas de partage inutile de lignes de cache.
5. **La simplicité est une optimisation.** Moins de couches, moins d'indirections, moins de synchronisation, moins de travail non borné.
6. **Chaque optimisation a un coût.** Lisibilité, portabilité, sécurité, maintenance et temps de build doivent être arbitrés explicitement.
7. **Le build fait partie du produit.** Un binaire reproductible, testé, analysé, signé et déployable est la seule unité de livraison crédible.
8. **Les benchmarks sont des tests.** Ils doivent tourner en CI avec une baseline, des seuils, un environnement contrôlé et une procédure claire en cas de régression.
9. **La production se prépare.** Kill switch, rejeu, réconciliation, métriques, logs bornés, rollback et runbook sont conçus avant l'incident.
10. **La sécurité n'est pas optionnelle.** Entrées non fiables, chaîne d'outils, dépendances, secrets et artefacts sont des surfaces d'attaque.

## Ce que ce cours n'est pas

Ce n'est pas un cours de finance quantitative ni une garantie de rentabilité : les stratégies, signaux et règles de risque sont simplifiés pour se concentrer sur l'ingénierie. Ce n'est pas non plus une introduction à un fournisseur de marché ou à une API propriétaire : les exemples utilisent des formats binaires génériques inspirés de SBE/ITCH/FIX et des sockets POSIX. Enfin, ce n'est pas un manuel de « micro-optimisation magique » : les gains durables viennent de la suppression des allocations, défauts de page, copies, verrous, appels système, branches imprévisibles et mesures biaisées.

# Les bases de C — premiers pas

Ce chapitre est un préliminaire pour découvrir le langage C sans supposer d'expérience préalable. Il couvre ce qu'il faut pour lire et écrire du C sûr, compiler un programme, comprendre les pointeurs et l'allocation dynamique, et éviter les comportements indéfinis qui ruinent les benchmarks HFT. Les exemples sont compilables avec `gcc -std=c17 -Wall -Wextra`.

## C.1 Comment C s'exécute

Un fichier `.c` passe par quatre étapes : préprocesseur (inclusion des en-têtes, macros), compilation en assembleur, assemblage en fichier objet `.o`, puis édition de liens avec la bibliothèque C pour produire un exécutable. Le point d'entrée standard est `main`, qui retourne un entier au système d'exploitation : `0` pour succès, une valeur non nulle pour erreur.

```c
#include <stdio.h>

int main(void) {
    puts("Bonjour, C");
    return 0;
}
```

Compilation et exécution :

```text
gcc -std=c17 -Wall -Wextra -O2 bonjour.c -o bonjour
./bonjour
```

`-Wall -Wextra` active les avertissements utiles. Prenez l'habitude de les traiter comme des erreurs dans vos projets (`-Werror` en CI), car une conversion implicite ou une variable non initialisée est souvent un bug de logique ou de sécurité.

## C.2 Types, variables et opérateurs

Les types de base sont `char`, `short`, `int`, `long`, `long long`, `float`, `double` et `void`. Leur taille exacte dépend de la plateforme : utilisez `<stdint.h>` (`int32_t`, `uint64_t`, etc.) dès que la taille compte, notamment pour les formats binaires et les entiers monétaires en centimes.

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    int32_t quantite = 3;
    uint64_t prix_unitaire_cents = 150;
    double total = (double)(quantite * (int64_t)prix_unitaire_cents) / 100.0;
    const char *symbole = "AAPL";

    printf("%s: %d x %llu centimes = %.2f\n",
           symbole, quantite,
           (unsigned long long)prix_unitaire_cents, total);
    return 0;
}
```

Attention aux conversions : `int` peut déborder, la division d'entiers tronque, et comparer un entier signé à un `size_t` non signé peut inverser la condition. Préférez les types de largeur fixe et des conversions explicites.

## C.3 Conditions, boucles et contrôle de flux

C fournit `if`/`else`, `switch`, `while`, `do`/`while`, `for`, `break` et `continue`. Une condition est vraie si elle est non nulle ; les expressions comme `if (x = 0)` compilent mais affectent `x` au lieu de comparer. Activez les avertissements du compilateur pour détecter ce piège.

```c
#include <stdio.h>

int main(void) {
    int ordres[] = {12, 0, 7, 3, 0, 9};
    int total = 0;

    for (size_t i = 0; i < sizeof(ordres) / sizeof(ordres[0]); ++i) {
        if (ordres[i] == 0) {
            continue;
        }
        if (ordres[i] > 10) {
            printf("ordre volumineux: %d\n", ordres[i]);
        }
        total += ordres[i];
    }
    printf("total=%d\n", total);
    return 0;
}
```

## C.4 Tableaux, chaînes et fonctions

Un tableau C est une zone contiguë d'éléments ; son nom se convertit souvent en pointeur vers son premier élément. Il ne connaît pas sa longueur : passez-la explicitement ou utilisez une taille constante calculée avec `sizeof`. Une chaîne C est un tableau de `char` terminé par `'\0'` ; les fonctions `<string.h>` comme `strlen`, `strcmp`, `snprintf` travaillent sur cette convention.

```c
#include <stdio.h>
#include <string.h>

static size_t longueur(const char *s) {
    return s ? strlen(s) : 0;
}

static void afficher(const char *nom, int prix_cents) {
    char tampon[64];
    int n = snprintf(tampon, sizeof(tampon), "%s=%d.%02d",
                     nom, prix_cents / 100, prix_cents % 100);
    if (n < 0 || (size_t)n >= sizeof(tampon)) {
        puts("tampon trop petit");
        return;
    }
    printf("%s (longueur=%zu)\n", tampon, longueur(tampon));
}

int main(void) {
    afficher("AAPL", 15025);
    return 0;
}
```

`snprintf` retourne le nombre de caractères qui *auraient* été écrits ; vérifiez qu'il tient dans le tampon. Ne copiez jamais une entrée externe avec `strcpy` ou `sprintf` sans borne.

## C.5 Structures, énumérations et types composés

Une `struct` regroupe des champs ; son layout dépend de l'alignement et du padding. `typedef` et `enum` rendent les types du domaine plus lisibles. En HFT, les structures envoyées sur le réseau ou partagées entre threads utilisent des types de largeur fixe et un layout vérifié.

```c
#include <stdint.h>
#include <stdio.h>

typedef enum { SIDE_BUY = 0, SIDE_SELL = 1 } Side;

typedef struct {
    uint64_t id;
    uint32_t symbol_id;
    uint32_t quantity;
    int64_t price_cents;
    Side side;
} Order;

int main(void) {
    Order o = {
        .id = 1001,
        .symbol_id = 42,
        .quantity = 200,
        .price_cents = 15025,
        .side = SIDE_BUY,
    };
    printf("taille=%zu id=%llu qty=%u prix=%lld cote=%d\n",
           sizeof(Order), (unsigned long long)o.id, o.quantity,
           (long long)o.price_cents, (int)o.side);
    return 0;
}
```

Les champs peuvent être réordonnés pour réduire le padding : placez les plus gros alignements d'abord. Vérifiez avec `sizeof` et `offsetof` plutôt que de supposer.

## C.6 Pointeurs et références indirectes

Un pointeur contient une adresse. `&x` prend l'adresse de `x`, `*p` déréférence `p`. Un pointeur non initialisé ou libéré puis réutilisé est un bug grave (undefined behavior). Un pointeur peut être nul ; vérifiez-le avant déréférencement lorsqu'il vient d'une entrée ou d'une allocation.

```c
#include <stdio.h>

static void ajouter_cents(int *prix, int delta) {
    if (prix == NULL) {
        return;
    }
    *prix += delta;
}

int main(void) {
    int prix = 15000;
    ajouter_cents(&prix, 25);
    printf("prix=%d\n", prix);
    return 0;
}
```

En C, les tableaux sont souvent parcourus par pointeur ; c'est idiomatique mais source d'erreurs de borne. Préférez `size_t` pour les indices et ne mélangez pas `int` et `size_t` dans les comparaisons.

## C.7 Allocation dynamique : `malloc`, `calloc`, `realloc`, `free`

Le tas permet d'allouer à l'exécution. `malloc` retourne `NULL` en cas d'échec, `calloc` initialise à zéro, `realloc` redimensionne et peut déplacer le bloc, `free` libère. Chaque allocation doit avoir un propriétaire clair et un chemin de libération unique, y compris en cas d'erreur.

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    size_t n = 4;
    uint64_t *prix = calloc(n, sizeof(*prix));
    if (prix == NULL) {
        fprintf(stderr, "allocation impossible\n");
        return 1;
    }
    for (size_t i = 0; i < n; ++i) {
        prix[i] = 10000 + i * 25;
    }
    uint64_t somme = 0;
    for (size_t i = 0; i < n; ++i) {
        somme += prix[i];
    }
    printf("somme=%llu\n", (unsigned long long)somme);
    free(prix);
    return 0;
}
```

Sur le chemin critique d'un moteur HFT, `malloc` est généralement banni : il peut prendre un verrou, provoquer un défaut de page ou échouer à un moment critique. Les modules 2 et 4 remplacent les allocations dynamiques par des arènes et des pools pré-alloués.

## C.8 Fichiers, entrées/sorties et erreurs

`fopen` ouvre un fichier, `fread`/`fwrite` manipulent des blocs binaires, `fgets` lit une ligne, `fclose` ferme et vérifie les erreurs d'écriture. Les appels système bas niveau (`open`, `read`, `write`, `close`) évitent la bufférisation cachée de `stdio` ; choisissez selon le besoin et vérifiez systématiquement les valeurs de retour.

```c
#include <stdio.h>
#include <string.h>

int main(void) {
    const char *chemin = "/tmp/cpp_hft_demo.txt";
    FILE *out = fopen(chemin, "w");
    if (out == NULL) {
        perror("fopen écriture");
        return 1;
    }
    if (fprintf(out, "symbol=AAPL\nprice_cents=15025\n") < 0) {
        perror("fprintf");
        fclose(out);
        return 1;
    }
    if (fclose(out) != 0) {
        perror("fclose");
        return 1;
    }

    FILE *in = fopen(chemin, "r");
    if (in == NULL) {
        perror("fopen lecture");
        return 1;
    }
    char ligne[128];
    while (fgets(ligne, sizeof(ligne), in) != NULL) {
        ligne[strcspn(ligne, "\n")] = '\0';
        puts(ligne);
    }
    fclose(in);
    return 0;
}
```

## C.9 Modularité : en-têtes et compilation séparée

Un projet C sérieux sépare les déclarations (`.h`) des définitions (`.c`). Une unité de compilation inclut le `.h`, et l'éditeur de liens relie les symboles. Utilisez des gardes d'inclusion (`#ifndef` ou `#pragma once`), limitez les macros et compilez chaque fichier avec les mêmes options.

```c
/* order.h — déclarations */
#ifndef ORDER_H
#define ORDER_H
#include <stdint.h>
int64_t notionnel_cents(uint32_t quantite, int64_t prix_cents);
#endif
```

```c
/* order.c — définition */
#include "order.h"
int64_t notionnel_cents(uint32_t quantite, int64_t prix_cents) {
    return (int64_t)quantite * prix_cents;
}
```

```text
gcc -std=c17 -Wall -Wextra -O2 -c order.c -o order.o
gcc -std=c17 -Wall -Wextra -O2 -c main.c -o main.o
gcc order.o main.o -o app
```

## C.10 Pièges et comportement indéfini

Le C laisse le compilateur optimiser agressivement les cas de comportement indéfini : débordement d'entier signé, accès hors borne, déréférencement d'un pointeur nul ou libéré, lecture d'une variable non initialisée, aliasing strict non respecté. Un programme qui « marche » avec `-O0` peut se comporter autrement avec `-O3`. Pour du code critique :

- compilez avec `-Wall -Wextra -Werror` et les sanitizers (`-fsanitize=address,undefined`) en test ;
- initialisez les variables et les structures ;
- vérifiez les tailles et les retours d'allocation ;
- n'utilisez pas `volatile` comme mécanisme de synchronisation entre threads ;
- préférez les API bornées (`snprintf`, `memcpy` avec taille vérifiée) ;
- documentez les préconditions et testez les cas limites (taille nulle, doublon, saturation, entrée tronquée).

## C.11 Exercices guidés

1. Écrire un programme qui lit un entier `n` puis affiche la somme des `n` premiers entiers sans dépasser `n = 1 000 000` ; vérifier le type utilisé pour la somme.
2. Écrire une fonction `int parse_prix(const char *s, int64_t *out)` qui accepte un prix décimal comme `150.25` et le convertit en centimes, sans accepter de caractère parasite ni de dépassement.
3. Définir une structure `Trade` avec identifiant, prix en centimes, quantité et côté, puis écrire une fonction qui calcule le notionnel total d'un tableau de trades.
4. Écrire un programme qui lit un fichier ligne par ligne, ignore les lignes vides et compte les lignes valides ; tester avec un fichier absent et un fichier trop long.
5. Expliquer pourquoi ce code est dangereux et proposer une version sûre : `char buf[16]; strcpy(buf, entree_externe);`.
6. Écrire une fonction qui inverse un tableau d'entiers en place sans utiliser de tableau auxiliaire, puis vérifier les cas vide et un élément.

## C.12 Corrigés des exercices

**1. Somme des entiers.** Utilisez `uint64_t` pour la somme et calculez `n * (n + 1) / 2` ou une boucle avec `uint64_t`. Avec `int`, le dépassement pour `n = 1 000 000` est un comportement indéfini.

**2. Prix décimal.** Lisez avec `strtoll` la partie entière, exigez un point et exactement deux chiffres, vérifiez `errno` et la plage avant de multiplier par 100 puis d'ajouter les centimes. Refusez signe négatif, espaces et caractères restants.

**3. Notionnel.** Parcourez le tableau avec un `size_t`, vérifiez la quantité et le prix, puis accumulez dans `int64_t` ou `__int128` si le produit peut dépasser 64 bits. Documentez l'unité.

**4. Fichier.** Ouvrez avec `fopen`, vérifiez `NULL`, lisez avec `fgets`, supprimez le saut de ligne et comptez les lignes dont la longueur est strictement positive et inférieure à la taille du tampon. Fermez toujours le fichier.

**5. Copie non bornée.** `strcpy` écrit sans connaître la taille de destination : un débordement corrompt la pile. Utilisez `snprintf(buf, sizeof(buf), "%s", entree)` puis vérifiez que le résultat est complet, ou allouez et copiez avec une taille calculée.

**6. Inversion.** Utilisez deux indices `size_t i = 0, j = n;` et échangez `a[i]` avec `a[j - 1]` tant que `i < j`, en gérant `n == 0` sans calcul d'indice négatif.

## C.13 Où continuer

Vous savez maintenant écrire un programme C, le découper en unités, gérer des structures et des fichiers, et reconnaître les pièges de base. Le chapitre suivant présente C++ moderne et RAII : il réutilise ces fondations mais remplace progressivement les tableaux nus et `malloc` par des types qui expriment la propriété et la durée de vie.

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

add_library(hft_core STATIC src/core.cpp)
target_include_directories(hft_core PUBLIC include)

add_executable(hft_demo src/main.cpp)
target_link_libraries(hft_demo PRIVATE hft_core)
target_compile_options(hft_demo PRIVATE
    -Wall -Wextra -Wpedantic -Wconversion -Wshadow
    $<$<CONFIG:Release>:-O3 -DNDEBUG -flto>
)
if(HFT_ENABLE_SANITIZERS)
    target_compile_options(hft_demo PRIVATE -O1 -g -fno-omit-frame-pointer -fsanitize=address,undefined)
    target_link_options(hft_demo PRIVATE -fsanitize=address,undefined)
endif()
if(HFT_ENABLE_TSAN)
    target_compile_options(hft_demo PRIVATE -O1 -g -fno-omit-frame-pointer -fsanitize=thread)
    target_link_options(hft_demo PRIVATE -fsanitize=thread)
endif()

enable_testing()
add_executable(hft_demo_tests tests/demo_test.cpp)
target_link_libraries(hft_demo_tests PRIVATE hft_core)
add_test(NAME demo COMMAND hft_demo_tests)
```

Commandes usuelles :

```text
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
cmake -S . -B build-asan -G Ninja -DCMAKE_BUILD_TYPE=Debug -DHFT_ENABLE_SANITIZERS=ON
cmake --build build-asan --parallel && ctest --test-dir build-asan --output-on-failure
```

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

# Module 2 — Types, layout et zéro allocation

> **Objectifs**
>
> - Choisir des types de largeur fixe et un layout mémoire explicite pour les messages et structures chaudes.
> - Comprendre padding, alignement, `offsetof`, `static_assert`, endianness et représentations binaires.
> - Concevoir des structures compactes (AoS/SoA, hot/cold) qui tiennent dans les caches.
> - Remplacer les allocations dynamiques du hot path par des arènes, pools et buffers pré-alloués.
> - Maîtriser `std::array`, `std::span`, `std::bit_cast`, `placement new` et les règles de durée de vie.

**Durée** : 4 h · **Prérequis** : bases C/C++ · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

En HFT, le coût d'un accès mémoire dépasse souvent celui de l'instruction elle-même : un accès L1 coûte quelques cycles, un accès DRAM des centaines de cycles, un défaut de page ou un appel à l'allocateur des milliers de cycles avec une queue imprévisible. Le layout des données et la politique d'allocation déterminent donc directement la latence et le déterminisme.

Le **zéro allocation** ne signifie pas « ne jamais allouer » : il signifie **aucune allocation dynamique non bornée pendant le traitement d'un événement critique**. On alloue au démarrage ou lors d'une phase de préparation : buffers réseau, carnets, tables d'ordres, arènes de décodage. Pendant la session, les événements réutilisent ces zones et ne dépendent ni de `malloc` ni du ramasse-miettes (C/C++ n'en a pas, mais `new` et les conteneurs peuvent allouer).

Un autre principe est la **séparation chaud/froid** : les champs lus à chaque message (prix, quantité, identifiant, side) doivent être proches et compacts ; les champs rarement utilisés (commentaire, identifiant de session, timestamp de debug) vont dans une structure annexe ou un tableau séparé. On évite ainsi de charger des lignes de cache inutiles et de gaspiller de la bande passante mémoire.

## 2.1 Types, endianness et contrats binaires

Pour les données du marché et les messages réseau, n'utilisez pas `int`, `long` ou `unsigned` sans certitude sur leur taille. Utilisez `<cstdint>` : `std::uint8_t`, `std::uint16_t`, `std::uint32_t`, `std::uint64_t`, `std::int64_t`. Définissez des unités explicites : centimes, nanosecondes, quantités entières, identifiants d'instrument.

```cpp
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <type_traits>

struct MarketUpdate {
    std::uint64_t sequence;
    std::uint32_t instrument_id;
    std::uint32_t quantity;
    std::int64_t price_cents;
    std::uint64_t timestamp_ns;
};

static_assert(std::is_trivially_copyable_v<MarketUpdate>);
static_assert(sizeof(MarketUpdate) == 32, "layout attendu: 32 octets");
static_assert(offsetof(MarketUpdate, price_cents) == 16);
static_assert(offsetof(MarketUpdate, timestamp_ns) == 24);

int main() {
    std::printf("sizeof=%zu\n", sizeof(MarketUpdate));
    return 0;
}
```

Le layout dépend de l'ABI et de la plateforme. Si un format réseau impose un ordonnancement ou un endianness précis, définissez un format filaire (`wire format`) documenté et convertissez explicitement. Sur x86-64, les entiers sont généralement little-endian, mais le code portable utilise `std::endian` et des fonctions de conversion ou une sérialisation octet par octet.

```cpp
#include <bit>
#include <cstdint>
#include <cstdio>

static std::uint32_t lire_u32_be(const std::uint8_t* p) {
    return (static_cast<std::uint32_t>(p[0]) << 24) |
           (static_cast<std::uint32_t>(p[1]) << 16) |
           (static_cast<std::uint32_t>(p[2]) << 8) |
           static_cast<std::uint32_t>(p[3]);
}

int main() {
    std::uint8_t buf[4] = {0x00, 0x01, 0xE2, 0x40};
    std::printf("valeur=%u endian_native=%s\n",
                lire_u32_be(buf), std::endian::native == std::endian::little ? "little" : "big");
    return 0;
}
```

N'utilisez pas `reinterpret_cast` d'un buffer `char*` vers une structure si l'alignement n'est pas garanti ou si le compilateur peut supposer l'aliasing strict. Lisez champ par champ avec `std::memcpy` ou découpez les octets, puis validez les bornes avant d'accéder.

## 2.2 Padding, alignement et ordre des champs

Le compilateur insère du padding pour que chaque champ soit aligné sur sa taille naturelle. L'ordre des champs change la taille totale. Placez les champs les plus alignés en premier, ou regroupez-les par taille, puis vérifiez avec `static_assert`.

```cpp
#include <cstdint>
#include <cstdio>

struct Mauvais {
    std::uint8_t side;
    std::uint64_t id;
    std::uint8_t venue;
    std::uint32_t qty;
};

struct Bon {
    std::uint64_t id;
    std::uint32_t qty;
    std::uint8_t side;
    std::uint8_t venue;
};

int main() {
    std::printf("mauvais=%zu bon=%zu\n", sizeof(Mauvais), sizeof(Bon));
    return 0;
}
```

Sur une ABI 64 bits classique, `Mauvais` occupe souvent 32 octets et `Bon` 16. Pour un tableau de millions d'ordres, cela divise par deux la mémoire et les lignes de cache touchées. Utilisez `alignas(64)` sur une structure qui doit occuper une ligne de cache complète (par exemple un compteur par cœur) et vérifiez la taille avec `sizeof`.

## 2.3 AoS, SoA et structures chaudes

En **AoS** (*array of structures*), chaque élément contient tous ses champs. En **SoA** (*structure of arrays*), chaque champ a son propre tableau. AoS est pratique pour traiter un objet complet ; SoA est souvent meilleur quand un traitement ne lit qu'un sous-ensemble de champs ou quand on veut vectoriser.

```cpp
#include <array>
#include <cstdint>
#include <iostream>

struct TickAoS {
    std::uint64_t ts;
    std::int64_t price;
    std::uint32_t qty;
};

struct TicksSoA {
    std::array<std::uint64_t, 4> ts{};
    std::array<std::int64_t, 4> price{};
    std::array<std::uint32_t, 4> qty{};
};

int main() {
    std::array<TickAoS, 4> aos{};
    TicksSoA soa{};
    aos[0] = {1, 10010, 50};
    soa.ts[0] = 1;
    soa.price[0] = 10010;
    soa.qty[0] = 50;
    std::cout << "AoS=" << sizeof(TickAoS) * aos.size()
              << " SoA~=" << sizeof(soa) << "\n";
    return 0;
}
```

Pour un carnet d'ordres, on peut garder un tableau compact de niveaux de prix (prix, quantité, nombre d'ordres) et une structure séparée pour les métadonnées rares. Pour les journaux ou l'audit, stockez les événements dans un ring buffer AoS compact ; pour les calculs vectorisés, préférez SoA.

## 2.4 Arènes, pools et allocation déterministe

Une **arène** est un grand bloc alloué une fois ; chaque allocation incrémente un pointeur et retourne une zone alignée. On ne libère pas individuellement : on réinitialise toute l'arène à la fin d'une phase ou d'un événement. Un **pool** gère des blocs de taille fixe avec une liste libre, utile pour des objets de même taille.

```cpp
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <new>
#include <utility>

class Arena {
public:
    explicit Arena(std::size_t taille) : buffer_(static_cast<std::byte*>(std::malloc(taille))), taille_(taille) {
        if (!buffer_) throw std::bad_alloc();
    }
    ~Arena() { std::free(buffer_); }
    Arena(const Arena&) = delete;
    Arena& operator=(const Arena&) = delete;

    template <typename T, typename... Args>
    T* emplace(Args&&... args) {
        const std::size_t align = alignof(T);
        const std::size_t offset = (position_ + align - 1) & ~(align - 1);
        if (offset + sizeof(T) > taille_) {
            throw std::bad_alloc();
        }
        T* objet = new (buffer_ + offset) T(std::forward<Args>(args)...);
        position_ = offset + sizeof(T);
        return objet;
    }

    void reset() noexcept { position_ = 0; }
    std::size_t utilise() const noexcept { return position_; }

private:
    std::byte* buffer_;
    std::size_t taille_;
    std::size_t position_{0};
};

struct Order {
    std::uint64_t id;
    std::int64_t prix;
};

int main() {
    Arena arena(1024);
    for (std::uint64_t i = 0; i < 10; ++i) {
        arena.emplace<Order>(i, static_cast<std::int64_t>(10000 + i));
    }
    std::cout << "utilise=" << arena.utilise() << "\n";
    arena.reset();
    return 0;
}
```

`emplace` utilise le *placement new* et aligne le pointeur. Les objets construits doivent être détruits avant de réutiliser la mémoire s'ils ont un destructeur non trivial (ce n'est pas le cas de `Order`). Dans une arène réelle, stockez aussi une liste de destructeurs ou limitez l'arène à des types triviaux. Pour les performances, pré-allouez avec `mmap`/`mlock`, pré-touchez les pages et surveillez les défauts de page (module 4).

## 2.5 Vues, buffers et objets en place

`std::array` stocke ses éléments directement (pas d'allocation), `std::span` est une vue non propriétaire sur une zone contiguë, `std::string_view` est une vue sur des caractères. Utilisez-les pour les API qui ne possèdent pas les données. Attention à la durée de vie : une vue ne prolonge pas la vie du buffer sous-jacent.

```cpp
#include <array>
#include <cstdint>
#include <iostream>
#include <span>

struct Message {
    std::uint32_t type;
    std::uint32_t length;
    std::array<std::byte, 32> payload{};
};

static std::uint32_t lire_type(std::span<const std::byte> octets) {
    if (octets.size() < 4) return 0;
    return static_cast<std::uint32_t>(octets[0]) |
           (static_cast<std::uint32_t>(octets[1]) << 8) |
           (static_cast<std::uint32_t>(octets[2]) << 16) |
           (static_cast<std::uint32_t>(octets[3]) << 24);
}

int main() {
    Message m{};
    m.type = 7;
    m.length = 4;
    m.payload[0] = std::byte{7};
    std::cout << "type=" << lire_type(std::span<const std::byte>{m.payload.data(), 4}) << "\n";
    return 0;
}
```

Pour convertir entre représentations binaires de même taille, `std::bit_cast<T>` (C++20) est plus sûr que `memcpy`/`reinterpret_cast` quand le type est trivially copyable et de même taille. Vérifiez `sizeof` à la compilation.

## 2.6 TP 2 — Structures compactes et arène d'ordres

**Objectif** : concevoir un modèle d'ordre compact et une arène capable de stocker un million d'ordres sans allocation pendant le traitement.

**Étapes** :

1. Définissez `Order` avec identifiant 64 bits, prix 64 bits signé (centimes), quantité 32 bits, side 8 bits et venue 8 bits. Réordonnez les champs pour obtenir la taille minimale et ajoutez des `static_assert`.
2. Ajoutez un `static_assert(sizeof(Order) == 24)` ou expliquez pourquoi la taille diffère sur votre ABI.
3. Implémentez `Arena::allocate<T>()` avec alignement, compteur d'occupation et calcul du gaspillage ; refusez une allocation qui dépasse la capacité sans lancer d'exception dans le hot path (retournez `nullptr`).
4. Créez un tableau de 1 000 000 d'ordres via l'arène et mesurez le temps d'initialisation, puis le temps d'insertion de 100 000 ordres par un pool fixe.
5. Comparez avec `std::vector<Order>` qui grandit dynamiquement : nombre d'allocations, temps, taille mémoire, nombre de défauts de page (`/usr/bin/time -v`).
6. Ajoutez un test qui vérifie l'alignement (`reinterpret_cast<std::uintptr_t>(ptr) % alignof(T) == 0`) et les bornes.

**Critères de réussite** : aucune allocation dynamique après l'initialisation de l'arène ; assertions de layout documentées ; rapport avec mesures avant/après et limites (CPU, cache chaud, charge).

## 2.7 Vérifiez votre compréhension

1. Pourquoi `reinterpret_cast` d'un buffer réseau vers une `struct` peut-il être un comportement indéfini ?
2. Quels sont les avantages et inconvénients d'un tableau SoA pour un carnet d'ordres ?
3. Pourquoi une arène n'a-t-elle pas besoin de libérer chaque objet ?
4. Quand un `std::span` devient-il dangereux ?
5. Pourquoi `static_assert` est-il préférable à un commentaire pour un layout binaire ?

**Éléments de réponse**

1. Alignement insuffisant, aliasing strict, accès à des champs non initialisés ou représentation invalide (booléen, pointeur) : le comportement n'est pas garanti. Lisez avec `memcpy` ou découpez les octets.
2. SoA améliore la localité et la vectorisation des traitements par champ, mais complique les accès par objet complet et le code générique. AoS est plus simple pour un événement traité en bloc.
3. Les objets alloués dans l'arène ont une durée de vie liée à la phase ; on détruit ou réinitialise en bloc. C'est valable pour des types triviaux ou avec destruction explicite.
4. Quand le buffer sous-jacent est détruit, réalloué ou réutilisé avant la fin de vie de la vue ; `span` ne possède pas la mémoire.
5. Une assertion de compilation échoue immédiatement si le layout change, tandis qu'un commentaire peut devenir faux sans alerte.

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

# Module 5 — Concurrence, atomics et lock-free

> **Objectifs**
>
> - Comprendre le modèle mémoire C++ et distinguer data race, atomicité et ordre mémoire.
> - Utiliser `std::atomic`, `memory_order_relaxed`, `acquire`/`release` et les fences à bon escient.
> - Écrire une file SPSC bornée sans verrou, sans allocation et sans fausse répartition.
> - Choisir entre mutex, spinlock, compteurs par cœur et passage de messages.
> - Tester et mesurer un composant concurrent avec TSAN et des charges réalistes.

**Durée** : 4 h · **Prérequis** : modules 2 et 4 · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

En C++, deux threads qui accèdent à la même donnée, dont au moins un écrit, sans synchronisation, produisent une **data race** : le comportement est indéfini, pas seulement « imprévisible ». Le compilateur et le CPU peuvent réordonner les accès, mettre en cache des valeurs, déplacer des instructions. Le modèle mémoire C++ définit ce qu'un programme peut observer et quelles relations de synchronisation garantissent la visibilité.

Le HFT privilégie les architectures **single-writer** : un thread possède le carnet, un autre le risque, un autre l'exécution. Les échanges passent par des files bornées SPSC (*single producer, single consumer*) ou des anneaux de messages. Un SPSC bien conçu évite les verrous et les contentions : le producteur écrit à `tail`, le consommateur lit à `head`, et des opérations `release`/`acquire` publient/consomment les données. Il reste cependant possible de mal l'écrire : réutiliser un slot non consommé, oublier l'alignement, utiliser `relaxed` pour les données, ou faire des attentes actives qui monopolisent un cœur.

Le **mutex** reste excellent quand la section critique est rare, non déterministe ou de taille variable : il est lisible et correct. Un **spinlock** peut être pire qu'un mutex sous contention ou sur un système préemptif (le thread qui détient le verrou est désordonné pendant que les autres brûlent du CPU). Un **atomic** n'est pas magique : chaque `fetch_add` partagé peut créer un ping-pong de ligne de cache et un coût de plusieurs dizaines de cycles par thread.

## 5.1 Atomics et ordres mémoire

Les opérations `std::atomic<T>` sont atomiques et fournissent un ordre mémoire. `memory_order_relaxed` garantit l'atomicité mais aucune relation d'ordre avec les autres variables. `release` sur une écriture et `acquire` sur la lecture correspondante établissent une relation *synchronizes-with* : tout ce qui précède le `release` est visible après l'`acquire`.

```cpp
#include <atomic>
#include <cstdint>
#include <iostream>
#include <thread>

int main() {
    std::atomic<std::uint64_t> compteur{0};
    std::uint64_t local = 0;
    std::thread producteur([&] {
        for (int i = 0; i < 100000; ++i) {
            local = static_cast<std::uint64_t>(i);
            compteur.store(local, std::memory_order_release);
        }
    });
    std::thread consommateur([&] {
        std::uint64_t lu = 0;
        for (int i = 0; i < 100000; ++i) {
            lu = compteur.load(std::memory_order_acquire);
        }
        std::cout << "derniere valeur=" << lu << "\n";
    });
    producteur.join();
    consommateur.join();
    return 0;
}
```

Dans un vrai protocole, le producteur écrit d'abord les données dans un buffer, puis publie un indicateur avec `release` ; le consommateur lit l'indicateur avec `acquire`, puis lit les données. `volatile` n'offre aucune garantie d'atomicité ni de synchronisation entre threads : ne l'utilisez jamais pour cela.

`std::memory_order_seq_cst` est le défaut et le plus fort ; il simplifie le raisonnement mais peut coûter plus cher. Utilisez `relaxed` pour des compteurs statistiques indépendants, `acquire`/`release` pour les publications de données, et `seq_cst` si vous n'êtes pas certain de la correction (puis mesurez et affinez).

## 5.2 SPSC ring buffer borné sans allocation

Le schéma classique avec indices monotones : `head` est écrit par le producteur, `tail` par le consommateur. Un message est disponible si `tail != head`. Le producteur écrit dans `slots[head & mask]`, puis publie `head` avec `release` ; le consommateur lit `head` avec `acquire`, lit le slot, puis publie `tail` avec `release`.

```cpp
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <thread>

template <typename T, std::size_t Capacity>
class SpscRing {
    static_assert((Capacity & (Capacity - 1)) == 0, "Capacity doit etre une puissance de 2");
public:
    bool push(const T& value) noexcept {
        const std::size_t head = head_.load(std::memory_order_relaxed);
        const std::size_t tail = tail_.load(std::memory_order_acquire);
        if (head - tail == Capacity) {
            return false;
        }
        slots_[head & (Capacity - 1)] = value;
        head_.store(head + 1, std::memory_order_release);
        return true;
    }

    bool pop(T& out) noexcept {
        const std::size_t tail = tail_.load(std::memory_order_relaxed);
        const std::size_t head = head_.load(std::memory_order_acquire);
        if (tail == head) {
            return false;
        }
        out = slots_[tail & (Capacity - 1)];
        tail_.store(tail + 1, std::memory_order_release);
        return true;
    }

    std::size_t size() const noexcept {
        return head_.load(std::memory_order_acquire) - tail_.load(std::memory_order_acquire);
    }

private:
    alignas(64) std::atomic<std::size_t> head_{0};
    alignas(64) std::atomic<std::size_t> tail_{0};
    alignas(64) T slots_[Capacity]{};
};

int main() {
    SpscRing<std::uint64_t, 1024> ring;
    std::thread producer([&] {
        for (std::uint64_t i = 0; i < 100000; ++i) {
            while (!ring.push(i)) {
                // attente active courte; en production, mesurer le backoff
            }
        }
    });
    std::uint64_t recu = 0;
    std::uint64_t somme = 0;
    std::thread consumer([&] {
        std::uint64_t value = 0;
        while (recu < 100000) {
            if (ring.pop(value)) {
                somme += value;
                ++recu;
            }
        }
    });
    producer.join();
    consumer.join();
    std::cout << "recus=" << recu << " somme=" << somme << "\n";
    return 0;
}
```

Ce ring buffer suppose que `T` est copiable/assignable et que la durée de vie des données est bornée. En production, évitez la copie de gros messages (stockez des indices ou déplacez des objets), ajoutez un backoff (`_mm_pause`/`std::this_thread::yield` selon le contexte), et mesurez la latence de bout en bout. Pour un MPMC, la complexité augmente fortement : préférez un seul producteur par cœur ou une bibliothèque éprouvée plutôt qu'un ring buffer « maison » non testé.

## 5.3 Mutex, spinlock et compteurs par cœur

Un `std::mutex` est souvent le bon choix pour une structure partagée rarement modifiée. Le coût apparaît sous contention : les threads se bloquent, le noyau intervient, la latence de queue augmente. Pour un compteur global, un `std::atomic::fetch_add` peut sembler simple mais devient un point de sérialisation si tous les cœurs l'utilisent à haute fréquence.

```cpp
#include <array>
#include <atomic>
#include <cstdint>
#include <iostream>
#include <thread>
#include <vector>

struct alignas(64) Compteur {
    std::atomic<std::uint64_t> valeur{0};
};

int main() {
    constexpr int threads = 4;
    std::array<Compteur, threads> compteurs{};
    std::vector<std::thread> pool;
    for (int t = 0; t < threads; ++t) {
        pool.emplace_back([&, t] {
            for (int i = 0; i < 100000; ++i) {
                compteurs[t].valeur.fetch_add(1, std::memory_order_relaxed);
            }
        });
    }
    for (auto& th : pool) th.join();
    std::uint64_t total = 0;
    for (const auto& c : compteurs) total += c.valeur.load(std::memory_order_relaxed);
    std::cout << "total=" << total << "\n";
    return 0;
}
```

Agréger les compteurs par cœur ou par thread supprime la contention ; on peut lire une approximation cohérente pendant l'exécution et une somme exacte à l'arrêt. Attention à la sémantique métier : un compteur de risque ou de position ne tolère pas une approximation.

## 5.4 Affinité, polling et ordonnancement

Épingler un thread sur un cœur (`pthread_setaffinity_np`, `sched_setaffinity`, `taskset -c`) réduit les migrations et améliore la localité, mais isole mal si d'autres tâches, IRQ ou kthreads partagent le cœur. Pour un thread de polling réseau, choisissez un cœur dédié, désactivez les migrations et surveillez les interruptions. Un thread temps réel (`SCHED_FIFO`) mal utilisé peut affamer le système : limitez la priorité, prévoyez un watchdog et documentez la politique.

**Attente active** : `while (!ready)` consomme 100 % d'un cœur et empêche les C-states bas. Elle réduit la latence de réveil mais augmente la consommation et peut masquer un problème de disponibilité. Ajoutez une stratégie de repli (`pause`, `yield`, `sleep` court) selon la phase et mesurez la latence et l'usage CPU.

## 5.5 TP 5 — File SPSC sans verrou et test de stress

**Objectif** : implémenter et tester le ring buffer SPSC du module, puis le comparer à une version protégée par mutex.

1. Implémentez `SpscRing<T, N>` avec indices monotones, alignement, `release`/`acquire` et assertion de taille.
2. Ajoutez un test mono-thread : remplissage complet, refus du `push` suivant, vidage complet, ordre FIFO conservé.
3. Ajoutez un test producteur/consommateur : 10 millions de messages, vérification de la somme, de l'ordre et de l'absence de perte ; mesurez la latence par message (p50, p99, max) avec `steady_clock`.
4. Écrivez une variante protégée par `std::mutex` et comparez le débit et la latence sur deux cœurs physiques.
5. Compilez avec `-fsanitize=thread` et exécutez les tests ; corrigez tout accès non atomique aux index ou données partagées.
6. Faites varier la capacité (64, 1024, 65536) et le backoff ; expliquez l'effet sur la latence et sur les messages rejetés.

**Critères de réussite** : TSAN propre, aucun message perdu, ordre vérifié, mesure sur plusieurs runs, explication des limites (backoff, mémoire, cache, préemption).

## 5.6 Vérifiez votre compréhension

1. Pourquoi `volatile` n'est-il pas un mécanisme de synchronisation C++ ?
2. Pourquoi `relaxed` suffit-il pour `head`/`tail` dans le SPSC du module ? Est-ce suffisant pour les données du message ?
3. Quelle relation garantit qu'un consommateur voit les données écrites avant un `release` ?
4. Pourquoi un `fetch_add` partagé entre cœurs ralentit-il quand on augmente le nombre de threads ?
5. Quand un mutex est-il préférable à un spinlock ?

**Éléments de réponse**

1. `volatile` empêche certaines optimisations d'accès mais ne garantit ni atomicité ni ordre entre threads ; il ne crée pas de relation *synchronizes-with*.
2. Les indices atomiques garantissent l'unicité des slots, mais les données écrites dans le slot doivent être publiées par le `release` de `head` et lues après l'`acquire` de `head` (ou par une synchronisation équivalente). Sans cela, le consommateur peut lire des données obsolètes ou une data race.
3. La relation `release`/`acquire` (ou `seq_cst`) : l'écriture `release` de l'indicateur synchronise avec la lecture `acquire` de cet indicateur, rendant visibles les écritures précédentes.
4. Chaque incrément exclusif invalide la ligne chez les autres cœurs, forçant des transferts de cache et une sérialisation de la ligne.
5. Quand la section critique peut être longue, bloquer, ou quand le nombre de threads dépasse le nombre de cœurs disponibles ; le mutex évite de brûler du CPU et laisse l'ordonnanceur travailler.

# Module 6 — Réseau, sockets et I/O faible latence

> **Objectifs**
>
> - Comprendre le chemin d'un paquet de la NIC à l'application et les sources de latence.
> - Écrire un récepteur/émetteur POSIX UDP efficace, non bloquant et sans allocations.
> - Choisir entre pile noyau classique, `epoll`, `io_uring`, busy polling et kernel bypass.
> - Configurer les options sockets utiles et comprendre leurs pièges.
> - Horodater et mesurer un flux sans casser le déterminisme.

**Durée** : 3 h · **Prérequis** : modules 1 à 5 et bases réseau Linux.

## 6.0 Comprendre les concepts

Le chemin réseau d'un serveur HFT est un pipeline : le paquet arrive au PHY, traverse la NIC, est écrit en mémoire par DMA, notifié au pilote, puis remis à l'application via une file ou un buffer. Chaque étape a un coût et une variance : coalescence des interruptions, traitement des softirqs, copies mémoire, appels système, planification du thread, cache froid. La différence entre un traitement « moyen » et un traitement déterministe se joue souvent dans les rares paquets qui attendent une interruption ou un réveil.

Pour le market data, le transport typique est **UDP multicast** (un flux par canal, plusieurs abonnés) ; pour l'order entry, on trouve TCP, des protocoles binaires sur UDP avec séquencement applicatif, ou des liaisons spécialisées. Le code C/C++ doit donc gérer des datagrammes, le framing applicatif, la perte, les gaps de séquence, la duplication, le tri et la reconnexion. Les protocoles et les ordres exacts sont détaillés dans le module 7 et dans le cours *Trading & Market Data Infrastructure*.

Le choix de l'interface d'I/O est un arbitrage : `recvfrom` bloquant est simple mais paie le réveil ; `epoll` gère beaucoup de flux mais ajoute un appel système ; busy polling sur un socket UDP réduit le réveil mais consomme un cœur ; AF_XDP/DPDK contourne la pile noyau mais exige du matériel, des pilotes et une ingénierie lourde. Commencez par mesurer la pile classique et ne complexifiez que si le budget l'exige.

## 6.1 Sockets POSIX : UDP, TCP et options

Un socket UDP se crée avec `socket(AF_INET, SOCK_DGRAM, 0)`. Pour recevoir, `bind` associe une adresse et un port ; `recvfrom` remplit un buffer et l'adresse source. Pour émettre, `sendto` cible une adresse. Un socket TCP se crée avec `SOCK_STREAM`, puis `connect` (client) ou `bind`/`listen`/`accept` (serveur). Vérifiez chaque appel et gérez `EINTR` sur les opérations bloquantes.

```cpp
#include <arpa/inet.h>
#include <cerrno>
#include <cstring>
#include <iostream>
#include <sys/socket.h>
#include <unistd.h>

int main() {
    int fd = ::socket(AF_INET, SOCK_DGRAM, 0);
    if (fd < 0) {
        std::perror("socket");
        return 1;
    }
    int reuse = 1;
    ::setsockopt(fd, SOL_SOCKET, SO_REUSEADDR, &reuse, sizeof(reuse));

    sockaddr_in addr{};
    addr.sin_family = AF_INET;
    addr.sin_port = htons(9999);
    addr.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    if (::bind(fd, reinterpret_cast<sockaddr*>(&addr), sizeof(addr)) < 0) {
        std::perror("bind");
        ::close(fd);
        return 1;
    }

    char buffer[2048];
    sockaddr_in from{};
    socklen_t from_len = sizeof(from);
    ssize_t n = ::recvfrom(fd, buffer, sizeof(buffer), MSG_DONTWAIT,
                           reinterpret_cast<sockaddr*>(&from), &from_len);
    if (n < 0) {
        if (errno == EAGAIN || errno == EWOULDBLOCK) {
            std::cout << "aucun datagramme disponible\n";
        } else {
            std::perror("recvfrom");
        }
    } else {
        std::cout << "recu " << n << " octets\n";
    }
    ::close(fd);
    return 0;
}
```

Options utiles :

- `TCP_NODELAY` : désactive l'algorithme de Nagle pour les petits messages TCP ; réduit la latence mais peut augmenter le nombre de paquets.
- `SO_REUSEADDR` / `SO_REUSEPORT` : partage ou réutilisation de port ; attention à la répartition des flux et aux doubles abonnements multicast.
- `SO_RCVBUF` / `SO_SNDBUF` : tailles de buffers ; dimensionnez selon le débit et la rafale, pas au hasard.
- `SO_BUSY_POLL` : polling actif côté noyau (si supporté) ; réduit la latence de réveil mais consomme du CPU.
- `SO_TIMESTAMPING` / `SO_TIMESTAMPNS` : horodatage noyau ou matériel ; vérifiez la source et la précision.
- `IP_ADD_MEMBERSHIP` : rejoindre un groupe multicast ; sur plusieurs interfaces, précisez l'interface et le filtre.

**Erreur classique** : confondre `recv` sur UDP et flux TCP. Un datagramme UDP peut être tronqué si le buffer est trop petit ; `recvfrom` retourne alors la taille tronquée sans erreur. Prévoyez la taille maximale (par exemple 1500/9000 octets ou plus selon le MTU) et vérifiez le protocole.

## 6.2 Multicast, séquencement et perte

Un flux multicast est identifié par un groupe et un port ; l'application rejoint le groupe et reçoit les datagrammes émis par la source. Les switches et NIC dupliquent le flux, mais UDP ne garantit ni ordre ni livraison. Les protocoles de marché ajoutent un numéro de séquence, des messages de heartbeat, de snapshot et de fin de session.

Le récepteur doit :

1. Vérifier la taille minimale du datagramme et le type de message.
2. Lire le numéro de séquence et détecter les gaps, doublons et messages hors ordre.
3. Appliquer la politique de récupération : buffer de réordonnancement borné, demande de retransmission, snapshot, ou déclaration d'instrument incomplet.
4. Ne jamais allouer par message : buffers pré-alloués, parser dans une arène.
5. Horodater à l'arrivée (et si possible au niveau NIC) avant tout traitement coûteux.

## 6.3 `epoll`, `io_uring` et boucles d'événements

`epoll` surveille plusieurs descripteurs et retourne ceux qui sont prêts. Il est adapté à un serveur gérant de nombreuses connexions ou à des flux hétérogènes (réseau, timers, signaux). Pour un flux unique à très faible latence, le busy polling sur un socket non bloquant peut être plus simple et plus déterministe.

```cpp
#include <cerrno>
#include <iostream>
#include <sys/epoll.h>
#include <sys/socket.h>
#include <unistd.h>

int main() {
    int ep = ::epoll_create1(0);
    if (ep < 0) return 1;
    int fd = ::socket(AF_INET, SOCK_DGRAM | SOCK_NONBLOCK, 0);
    if (fd < 0) { ::close(ep); return 1; }
    epoll_event ev{};
    ev.events = EPOLLIN;
    ev.data.fd = fd;
    if (::epoll_ctl(ep, EPOLL_CTL_ADD, fd, &ev) < 0) {
        std::perror("epoll_ctl");
    }
    epoll_event events[8];
    int n = ::epoll_wait(ep, events, 8, 0);
    std::cout << "prets=" << n << " errno=" << errno << "\n";
    ::close(fd);
    ::close(ep);
    return 0;
}
```

`io_uring` permet de soumettre des opérations asynchrones (lecture, écriture, `recv`, `send`, timeouts) via des anneaux partagés et de réduire les appels système. Il est utile pour des charges mixtes, mais sa latence et sa complexité ne le rendent pas automatiquement supérieur à `epoll` ou au busy polling pour un flux unique. Vérifiez la version du noyau, les restrictions de sécurité (`io_uring_disabled`) et les politiques de l'entreprise.

## 6.4 Busy polling et kernel bypass

Trois niveaux d'optimisation :

| Niveau | Principe | Avantage | Coût / risque |
|---|---|---|---|
| Pile noyau + IRQ | Interruption à l'arrivée | Simple, économe | Réveil, softirq, ordonnanceur, variance |
| Busy polling noyau (`SO_BUSY_POLL`) | Le noyau poll la NIC pendant `recv` | Moins de réveils | CPU consommé, support pilote |
| AF_XDP / DPDK | Accès direct aux files NIC depuis l'espace utilisateur | Latence et débit élevés | Matériel, pilotes, huge pages, isolation, complexité |

AF_XDP associe un socket XDP à une UMEM et à des anneaux (RX/TX/FILL/COMPLETION) ; DPDK prend en charge les files et le polling dans une application dédiée. Dans les deux cas, l'application devient responsable de la configuration des queues, des filtres, du DMA, de la mémoire et de la supervision. Ce n'est pas un « flag de compilation » : c'est un sous-système à part entière, à tester et à intégrer avec l'horodatage, la sécurité et le runbook.

## 6.5 Horodatage et mesure

Pour le tick-to-trade, l'horloge de référence est souvent l'horodatage matériel de la NIC ou du switch, synchronisé par PTP. Côté C++, vous pouvez lire `clock_gettime(CLOCK_MONOTONIC_RAW)` via vDSO (coût de quelques dizaines de nanosecondes) ou `clock_gettime(CLOCK_REALTIME)` pour corréler avec des logs, mais la précision et la dérive dépendent de la configuration. Pour les sockets, `SO_TIMESTAMPING` peut fournir un timestamp matériel associé au paquet ; lisez la documentation de votre NIC et de votre noyau.

Ne prenez pas un timestamp avec `gettimeofday` pour des durées ; il peut reculer. Ne comparez pas des horloges non synchronisées entre deux machines sans documenter l'incertitude. Enfin, instrumenter chaque paquet avec une écriture disque ou un log synchrone détruit la latence : utilisez des compteurs par cœur, des histogrammes en mémoire et un thread de télémétrie hors du chemin critique.

## 6.6 Pièges de sécurité et de robustesse

- Un datagramme externe ne doit jamais être interprété sans vérifier sa taille, ses bornes et ses valeurs.
- Un buffer de réception trop petit tronque silencieusement un message ; préférez une taille maximale documentée et un rejet explicite.
- `recvfrom` peut retourner `EINTR` ; ne confondez pas interruption et erreur fatale.
- Les descripteurs et sockets doivent être fermés sur tous les chemins, y compris les erreurs : RAII (`std::unique_ptr` avec destructeur custom) aide à éviter les fuites.
- Ne désactivez pas les protections du compilateur ou de la pile pour « gagner quelques nanosecondes » sans analyse de risque et mesure.

## 6.7 Vérifiez votre compréhension

1. Pourquoi un buffer de réception UDP trop petit peut-il produire un bug silencieux ?
2. Quelle option réduit le délai d'envoi de petits messages TCP, et quel est son inconvénient ?
3. Pourquoi `SO_BUSY_POLL` n'est-il pas gratuit ?
4. Quand `epoll` est-il préférable à une boucle de polling sur un socket unique ?
5. Pourquoi un log synchrone dans le callback de réception ruine-t-il la latence de queue ?

**Éléments de réponse**

1. Le datagramme est tronqué à la taille du buffer et l'application peut interpréter un message incomplet comme valide si elle ne vérifie pas la taille et les champs de longueur.
2. `TCP_NODELAY` désactive Nagle et envoie immédiatement ; il augmente le nombre de petits paquets et la charge réseau/CPU.
3. Le thread ou le noyau consomme des cycles à poller en continu ; cela réduit la disponibilité des cœurs, chauffe le CPU et peut déclencher throttling.
4. Quand il faut surveiller plusieurs flux ou gérer des connexions nombreuses et hétérogènes ; pour un flux unique très critique, une boucle non bloquante dédiée peut être plus déterministe.
5. L'écriture disque, le formatage, les verrous et les allocations ajoutent une latence et une variance imprévisibles sur chaque message, et peuvent bloquer le thread producteur/consommateur.

# Module 7 — Décodage binaire, carnet et risque

> **Objectifs**
>
> - Décoder un flux binaire de marché sans allocation, avec vérification des bornes et de l'endianness.
> - Détecter et traiter gaps, doublons et messages hors ordre.
> - Concevoir un carnet d'ordres compact et prévisible en mémoire.
> - Implémenter un portail de risque pré-trade et un kill switch testable.
> - Garantir la réconciliation et l'idempotence des décisions.

**Durée** : 5 h · **Prérequis** : modules 2, 4 et 5 · **TP associé** : TP 6.

## 7.0 Comprendre les concepts

Un message de marché est une structure binaire envoyée par la bourse ou un fournisseur : en-tête (type, longueur, séquence), identifiant d'instrument, prix, quantité, côté, horodatage. Les formats réels (SBE, ITCH, OUCH, FIX binaire, protocoles propriétaires) varient, mais les principes sont stables : **ne pas faire confiance à l'entrée**, lire champ par champ, valider la longueur et les plages, et traiter le message dans un budget constant.

Le carnet d'ordres est l'état dérivé du flux : pour chaque instrument, les niveaux d'achat et de vente triés par prix, avec les quantités agrégées. Les opérations sont nombreuses et doivent être rapides : mise à jour d'un niveau, ajout/suppression d'un ordre, calcul du meilleur bid/ask, détection de croisement. Une structure de données mal choisie (par exemple `std::map` avec allocation par niveau) introduit des allocations, des pointeurs et des sauts mémoire incompatibles avec un hot path déterministe.

Le **risque pré-trade** vérifie chaque ordre avant émission : limites de position, notionnel, débit, prix, kill switch, instrument autorisé. Un contrôle de risque doit être local, borné et testé, et ne doit jamais dépendre d'une allocation ou d'un verrou non borné. Enfin, la **réconciliation** compare l'état local (positions, ordres ouverts, séquences) à l'état de la bourse ou du broker ; elle doit être idempotente et reproductible après incident.

## 7.1 Décodage zéro-copie et validation

Définissez un format filaire explicite. Exemple pédagogique : chaque message commence par `[type:u8][flags:u8][len:u16 BE][seq:u64 BE]`, suivi d'une charge utile de `len` octets. Pour un message de marché, la charge contient `symbol:u32 BE`, `bid:int64 BE`, `bid_qty:u32 BE`, `ask:int64 BE`, `ask_qty:u32 BE`. Les prix sont en centimes, les quantités en unités entières.

```cpp
#include <array>
#include <cstdint>
#include <iostream>
#include <span>
#include <string_view>

enum class ParseError { Ok, TooShort, BadLength, UnknownType, InvalidValue };

struct MarketUpdate {
    std::uint32_t symbol;
    std::int64_t bid;
    std::uint32_t bid_qty;
    std::int64_t ask;
    std::uint32_t ask_qty;
    std::uint64_t seq;
};

static std::uint16_t u16be(const std::uint8_t* p) {
    return static_cast<std::uint16_t>((static_cast<std::uint16_t>(p[0]) << 8) | p[1]);
}
static std::uint32_t u32be(const std::uint8_t* p) {
    return (static_cast<std::uint32_t>(p[0]) << 24) | (static_cast<std::uint32_t>(p[1]) << 16) |
           (static_cast<std::uint32_t>(p[2]) << 8) | p[3];
}
static std::uint64_t u64be(const std::uint8_t* p) {
    std::uint64_t v = 0;
    for (int i = 0; i < 8; ++i) v = (v << 8) | p[i];
    return v;
}
static std::int64_t i64be(const std::uint8_t* p) {
    return static_cast<std::int64_t>(u64be(p));
}

static ParseError parse_update(std::span<const std::uint8_t> bytes, MarketUpdate& out) {
    if (bytes.size() < 12) return ParseError::TooShort;
    const std::uint8_t type = bytes[0];
    const std::uint16_t len = u16be(bytes.data() + 2);
    if (bytes.size() < 12 + static_cast<std::size_t>(len)) return ParseError::BadLength;
    if (type != 1 || len != 28) return ParseError::UnknownType;
    const std::uint8_t* p = bytes.data() + 12;
    out.seq = u64be(bytes.data() + 4);
    out.symbol = u32be(p);
    out.bid = i64be(p + 4);
    out.bid_qty = u32be(p + 12);
    out.ask = i64be(p + 16);
    out.ask_qty = u32be(p + 24);
    if (out.bid <= 0 || out.ask <= 0 || out.bid >= out.ask) return ParseError::InvalidValue;
    return ParseError::Ok;
}

int main() {
    const std::array<std::uint8_t, 40> buffer{
        1, 0, 0, 28, 0, 0, 0, 0, 0, 0, 0, 7,
        0, 0, 0, 42, 0, 0, 0, 0, 0, 0, 0x27, 0x10,
        0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0x27, 0x11,
        0, 0, 0, 200};
    MarketUpdate u{};
    auto err = parse_update(buffer, u);
    std::cout << static_cast<int>(err) << " seq=" << u.seq
              << " bid=" << u.bid << " ask=" << u.ask << "\n";
    return 0;
}
```

Attention : l'exemple ci-dessus ne lit que 28 octets de charge utile alors que le buffer contient 40 octets et que la structure de charge décrite fait 4 + 8 + 4 + 8 + 4 = 28 ; vérifiez les tailles et les offsets avec des tests. En production, un parseur doit vérifier `len` avant chaque lecture, gérer les versions de protocole et rejeter proprement les messages inconnus. N'utilisez pas de cast direct sur le buffer sans garantie d'alignement.

## 7.2 Séquences, gaps et réordonnancement

Chaque flux possède un numéro de séquence attendu. Les cas à tester :

- **doublon** : séquence déjà traitée ; ignorer sans réappliquer l'effet.
- **gap** : séquence reçue supérieure à l'attendue ; mettre de côté un buffer borné, demander la retransmission ou un snapshot, marquer le carnet incomplet.
- **hors ordre** : séquence inférieure mais nouvelle ; décider si on ignore (souvent) ou si on bufferise selon le protocole.
- **saut de session** : reset de séquence ; réinitialiser l'état et recharger un snapshot.
- **perte prolongée** : ne jamais bloquer indéfiniment ; passer en état dégradé et alerter.

Le buffer de réordonnancement doit avoir une taille maximale et une politique claire quand il est plein : rejeter le plus ancien, marquer l'instrument incomplet ou déclencher une resynchronisation. Ne laissez jamais une structure grandir sans borne dans un flux externe.

## 7.3 Carnet compact et tables plates

Pour un instrument, un carnet peut être représenté par un tableau de niveaux de prix triés ou par un index par prix. Pour les meilleurs bid/ask et les quelques niveaux proches, un tableau contigu de `Level { int64_t price; uint32_t qty; uint32_t orders; }` est simple et local. Pour un carnet complet avec des milliers d'ordres, une table ouverte (open addressing) de `Order` indexée par identifiant et un arbre/segment de niveaux de prix évitent les allocations par ordre.

```cpp
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>

struct Level {
    std::int64_t price{0};
    std::uint32_t qty{0};
};

class TopBook {
public:
    void set_bid(std::int64_t price, std::uint32_t qty) {
        if (price <= 0) return;
        best_bid_ = {price, qty};
    }
    void set_ask(std::int64_t price, std::uint32_t qty) {
        if (price <= 0) return;
        best_ask_ = {price, qty};
    }
    bool crossed() const {
        return best_bid_.price > 0 && best_ask_.price > 0 && best_bid_.price >= best_ask_.price;
    }
    const Level& bid() const noexcept { return best_bid_; }
    const Level& ask() const noexcept { return best_ask_; }
private:
    Level best_bid_{};
    Level best_ask_{};
};

int main() {
    TopBook book;
    book.set_bid(10025, 300);
    book.set_ask(10050, 200);
    std::cout << "bid=" << book.bid().price << " ask=" << book.ask().price
              << " croise=" << book.crossed() << "\n";
    return 0;
}
```

Un carnet réel doit gérer les mises à jour de quantité, les suppressions, les ajouts d'ordres au même prix, les niveaux vides et les snapshots. Pour un haut débit, évitez les `std::map` et les allocations par mise à jour ; pré-allouez les niveaux et utilisez des indices/identifiants plutôt que des pointeurs. Testez toujours le croisement du carnet et les invariants (quantités non négatives, prix strictement positifs, bid < ask ou carnet croisé intentionnel).

## 7.4 Risque pré-trade, kill switch et réconciliation

Un portail de risque minimal vérifie :

- instrument autorisé et côté valide ;
- quantité > 0 et <= limite par ordre ;
- prix dans une plage plausible (limite de variation) ;
- position courante + ordre <= limite de position ;
- notionnel <= limite de notionnel ;
- débit d'ordres <= limite par seconde ;
- kill switch inactif ;
- version du carnet/état valide (pas de gap non résolu).

```cpp
#include <cstdint>
#include <iostream>

enum class RiskDecision { Accept, Reject };

struct RiskLimits {
    std::int64_t max_position = 10000;
    std::int64_t max_notional_cents = 1'000'000'000;
    std::uint32_t max_order_qty = 5000;
};

struct RiskState {
    bool kill_switch = false;
    std::int64_t position = 0;
};

static RiskDecision check_order(const RiskLimits& limits, const RiskState& state,
                                std::uint32_t qty, std::int64_t price_cents) {
    if (state.kill_switch) return RiskDecision::Reject;
    if (qty == 0 || qty > limits.max_order_qty) return RiskDecision::Reject;
    if (price_cents <= 0) return RiskDecision::Reject;
    const std::int64_t notionnel = static_cast<std::int64_t>(qty) * price_cents;
    if (notionnel > limits.max_notional_cents) return RiskDecision::Reject;
    if (state.position + static_cast<std::int64_t>(qty) > limits.max_position) {
        return RiskDecision::Reject;
    }
    return RiskDecision::Accept;
}

int main() {
    RiskLimits limits{};
    RiskState state{};
    std::cout << (check_order(limits, state, 100, 15025) == RiskDecision::Accept)
              << (check_order(limits, state, 0, 15025) == RiskDecision::Reject) << "\n";
    return 0;
}
```

Le kill switch doit être testé périodiquement et en conditions réelles : il doit bloquer les nouveaux ordres tout en permettant les annulations et la réconciliation. Un ordre déjà envoyé peut être en vol : le risque doit être idempotent et l'état réconcilié auprès de la bourse. Les erreurs de risque doivent être journalisées de manière bornée (compteurs, échantillonnage) sans jamais bloquer le hot path.

## 7.5 TP 6 — Parseur, carnet et portail de risque

**Objectif** : construire un pipeline complet, sans allocation pendant le traitement, qui lit un flux binaire synthétique, met à jour un carnet et vérifie les ordres.

1. Définissez un format binaire documenté pour deux types de messages : mise à jour de carnet (`type=1`) et fin de session (`type=2`). Utilisez des entiers big-endian et des longueurs explicites.
2. Écrivez un parseur qui prend `std::span<const std::uint8_t>`, valide la taille et les champs, retourne une erreur typée et ne fait aucune allocation.
3. Générez un flux de test de 100 000 messages contenant des doublons, des gaps, un message tronqué et des prix invalides ; vérifiez que le parseur ne lit jamais hors bornes (ASan/UBSan).
4. Implémentez un carnet compact pour un instrument (top-of-book et au moins 5 niveaux), gérez les mises à jour et les gaps ; exposez l'état `incomplete` si nécessaire.
5. Ajoutez un portail de risque avec limites de quantité, position, notionnel et kill switch. Testez chaque rejet et vérifiez que le kill switch laisse passer les annulations.
6. Écrivez un test de rejeu déterministe : même flux + même snapshot => même état final et mêmes décisions. Mesurez le temps par message et la queue de latence.

**Critères de réussite** : parseur sans allocation, aucune lecture hors bornes, séquences/gaps correctement traités, carnet cohérent après chaque message, décisions de risque reproductibles, rapport de mesures avec nombre de messages, p50/p99/max et limites.

## 7.6 Vérifiez votre compréhension

1. Pourquoi faut-il valider la longueur avant de lire un champ d'un message binaire ?
2. Pourquoi un doublon de séquence ne doit-il pas être réappliqué au carnet ?
3. Quelle est la différence entre un gap comblé par un buffer et un carnet déclaré incomplet ?
4. Pourquoi une allocation dans le parseur peut-elle créer un pic de latence ?
5. Pourquoi le kill switch doit-il autoriser les annulations et la réconciliation ?

**Éléments de réponse**

1. Le message vient d'un flux externe potentiellement corrompu ou malveillant ; lire au-delà de la longueur déclarée provoque un accès hors borne ou un comportement indéfini.
2. Le message a déjà modifié l'état ; le réappliquer doublerait la quantité ou corromprait les niveaux. Il faut mémoriser les séquences traitées.
3. Un buffer de réordonnancement comble un petit écart dans l'ordre d'arrivée ; au-delà de sa capacité ou après une perte, l'état peut être incomplet et nécessite un snapshot/resynchronisation.
4. L'allocateur peut prendre un verrou, provoquer un défaut de page ou une compaction ; son coût est variable et non borné, donc incompatible avec un budget de latence déterministe.
5. Bloquer les annulations empêcherait de réduire le risque et laisserait des ordres ouverts ; la réconciliation est nécessaire pour connaître l'état réel après incident.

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

# Module 9 — Architecture HFT et exploitation DevOps

> **Objectifs**
>
> - Concevoir une architecture single-writer où chaque état a un propriétaire clair.
> - Définir les frontières, les files, les timeouts et les modes dégradés d'un moteur HFT.
> - Industrialiser le build, la livraison et l'exploitation : CI/CD, artefacts, configuration, secrets, observabilité, rollback.
> - Préparer les incidents : kill switch, rejeu, réconciliation, runbook et tests de défaillance.
> - Sécuriser le code, les dépendances et la chaîne d'outils sans sacrifier la performance.

**Durée** : 4 h · **Prérequis** : modules 1 à 8.

## 9.0 Comprendre les concepts

Un moteur de trading à faible latence est un système distribué à l'intérieur d'une machine : réception marché, décodage, carnet, stratégie, risque, exécution, journalisation et supervision. La difficulté n'est pas seulement d'écrire une fonction rapide, mais de **contenir la complexité** : un seul thread doit posséder chaque état mutable, les échanges se font par messages bornés, les défaillances sont détectées et le système peut être arrêté ou rejoué sans ambiguïté.

L'architecture **single-writer** est le principe central : le carnet appartient au thread de market data, la position au thread de risque/exécution, la configuration est immuable après démarrage. Les autres threads ne modifient pas ces états directement ; ils envoient des commandes et reçoivent des événements. On élimine ainsi les verrous, les data races et les inversions d'ordre imprévisibles.

Le volet **DevOps** prolonge cette rigueur : un binaire reproductible, des tests automatisés, une CI qui exécute sanitizers et analyse statique, un benchmark de non-régression, un artefact signé accompagné d'un SBOM, une configuration versionnée, un déploiement progressif, des métriques et des logs bornés, un runbook et un rollback testé. En HFT, le déploiement est un événement à risque : une erreur de configuration ou un binaire non testé peut envoyer des ordres réels.

## 9.1 Topologie d'un moteur didactique

```text
[Feed A] [Feed B]          [Admin / contrôle]
    │         │                    │
    ▼         ▼                    ▼
[Gateway réseau] ──SPSC──▶ [Thread market data / carnet]
                                  │
                                  ├─SPSC─▶ [Thread stratégie]
                                  │              │
                                  │              ├─SPSC─▶ [Thread risque]
                                  │              │              │
                                  │              │              ├─SPSC─▶ [Thread exécution] ──▶ [Venue]
                                  │              │              │
                                  │              │              └─▶ [Kill switch / audit]
                                  │              └─▶ [Journal de décisions]
                                  └─▶ [Thread télémétrie / snapshots]
```

Chaque flèche est un canal borné avec un producteur et un consommateur identifiés. Les commandes admin (kill switch, pause, snapshot, rechargement de configuration) passent par une file dédiée et sont validées par le thread propriétaire de l'état. Le thread de télémétrie agrège des compteurs et des histogrammes sans jamais bloquer le hot path : il lit des copies ou des buffers dédiés.

**Règles de conception** :

- un état mutable, un propriétaire ;
- pas d'allocation après la phase de démarrage ;
- files bornées avec politique explicite quand elles sont pleines (rejet, backpressure, arrêt) ;
- pas de verrou dans le hot path ; si un verrou est inévitable, il est borné et mesuré ;
- tout message est validé et idempotent ;
- toute décision est traçable (identifiant, séquence, horodatage, version de configuration) ;
- le mode dégradé est un état de première classe, pas une exception.

## 9.2 Machines à états et modes dégradés

Un moteur doit avoir des états explicites : `Init`, `Warmup`, `Running`, `Degraded`, `Halted`, `Reconciling`. Une transition invalide doit être refusée, pas ignorée. Le kill switch ne fait pas seulement « arrêter le thread » : il bloque les nouveaux ordres, autorise les annulations et la réconciliation, et exige une action explicite pour reprendre.

```cpp
#include <iostream>
#include <string_view>

enum class EngineState { Init, Warmup, Running, Degraded, Halted, Reconciling };

static std::string_view nom(EngineState s) {
    switch (s) {
        case EngineState::Init: return "Init";
        case EngineState::Warmup: return "Warmup";
        case EngineState::Running: return "Running";
        case EngineState::Degraded: return "Degraded";
        case EngineState::Halted: return "Halted";
        case EngineState::Reconciling: return "Reconciling";
    }
    return "?";
}

static bool transition(EngineState& state, EngineState next) {
    switch (state) {
        case EngineState::Init: return next == EngineState::Warmup && (state = next, true);
        case EngineState::Warmup: return next == EngineState::Running && (state = next, true);
        case EngineState::Running:
            if (next == EngineState::Degraded || next == EngineState::Halted) { state = next; return true; }
            return false;
        case EngineState::Degraded:
            if (next == EngineState::Running || next == EngineState::Halted) { state = next; return true; }
            return false;
        case EngineState::Halted:
            if (next == EngineState::Reconciling) { state = next; return true; }
            return false;
        case EngineState::Reconciling:
            if (next == EngineState::Warmup || next == EngineState::Halted) { state = next; return true; }
            return false;
    }
    return false;
}

int main() {
    EngineState s = EngineState::Init;
    transition(s, EngineState::Warmup);
    transition(s, EngineState::Running);
    transition(s, EngineState::Halted);
    transition(s, EngineState::Reconciling);
    std::cout << nom(s) << "\n";
    return 0;
}
```

Les transitions doivent être testées, journalisées et exposées en métrique. Un `Degraded` peut signifier « carnet incomplet », « flux B absent », « horloge non synchronisée » ou « risque en mode conservateur » ; le mode doit nommer la cause et la condition de retour à `Running`.

## 9.3 Build, CI/CD et chaîne d'approvisionnement

La chaîne de livraison d'un binaire HFT doit répondre à quatre questions : **qui a construit quoi, à partir de quelle source, avec quels outils, et comment le vérifier**. Pratiques recommandées :

- **Build hermétique** : image ou environnement de build épinglé, dépendances verrouillées, pas de téléchargement silencieux pendant la compilation.
- **CI multi-configurations** : Release, Debug+ASan/UBSan, TSan, analyse statique, tests, fuzzing court, benchmark dédié.
- **Reproductibilité** : `SOURCE_DATE_EPOCH`, chemins normalisés, compilateur et libc figés ; comparez les hashes de deux builds.
- **SBOM** : inventaire des composants (bibliothèques, versions, licences) généré au build et archivé avec l'artefact.
- **Signature** : artefact signé et hash publié ; le déploiement vérifie la signature avant installation.
- **Séparation des rôles** : une PR non fiable ne peut pas lire les secrets de production ni publier un artefact.
- **Rétention** : conserver les symboles de debug séparément (paquet debug) et les artefacts des versions déployées.

Un pipeline réaliste :

```text
commit → lint/format → build Release → tests → ASan/UBSan → TSan →
benchmark (runner dédié, baseline) → SBOM → package → signature → staging →
canary/paper trading → production avec rollback prêt
```

**Configuration** : traitez la configuration comme du code versionné, validée au démarrage (schéma, bornes, cohérence), avec un hash inclus dans les logs et les événements. Ne mettez jamais de secret dans le binaire ou dans un fichier world-readable ; utilisez un coffre ou un agent d'identité et chargez les secrets en mémoire verrouillée si nécessaire. Un changement de configuration doit être réversible sans reconstruire le binaire.

## 9.4 Observabilité, logs et exploitation

L'observabilité d'un moteur HFT combine trois signaux : métriques (latences par étage, files, rejets, gaps, kills, CPU, mémoire, IRQ), logs structurés et bornés (erreurs, changements d'état, décisions échantillonnées), et traces/rejeu (événements horodatés permettant de reconstruire une décision). Les logs ne doivent jamais écrire de secret ni bloquer le hot path : préférez un ring buffer asynchrone avec un thread dédié, un taux d'échantillonnage et une rotation.

Dashboards et alertes minimales :

- latence tick-to-trade p50/p99/p99.9 et taux de dépassement du budget ;
- occupations des files SPSC et rejets ;
- gaps de séquence, doublons, messages invalides ;
- état du carnet (complet/incomplet), dérive de position, ordres en vol ;
- état du kill switch, mode dégradé, reconnexions ;
- CPU par cœur, migrations, IRQ, fréquence, page faults, mémoire, latence disque ;
- erreurs de build/déploiement, version et hash de l'artefact.

**Runbook d'incident** : qualifier (impact, depuis quand, quelle métrique), sécuriser (kill switch si risque de trading, préserver les journaux), collecter sans aggraver, identifier la couche (réseau, horloge, mémoire, code, configuration), tester une hypothèse à la fois, corriger ou rollback, puis post-mortem sans recherche de faute.

## 9.5 Sécurité et tests de défaillance

Les menaces principales : entrées réseau malformées, dépendances compromises, binaires non signés, secrets exposés, accès administrateur trop large, logs contenant des données sensibles, configuration erronée. Mesures :

- valider toutes les entrées et faire du fuzzing sur les parseurs (libFuzzer/AFL++) ;
- compiler avec les protections adaptées, exécuter ASan/UBSan/TSan en CI, activer `-D_FORTIFY_SOURCE=3` si compatible avec la performance ;
- limiter les privilèges du processus, isoler les cœurs et les interfaces réseau, utiliser seccomp/capabilities si le contexte le permet ;
- vérifier les dépendances (hash, licences, vulnérabilités) et verrouiller les versions ;
- signer et vérifier les artefacts avant déploiement ;
- tester les défaillances : perte de flux, gap, horloge en dérive, disque plein, mémoire épuisée, file pleine, kill switch, redémarrage avec snapshot, rejeu.

Un test de défaillance réussi ne doit jamais produire d'ordre non contrôlé, de fuite mémoire, de blocage définitif ou de corruption d'état. Le système doit entrer dans un mode connu, alerter et permettre une reprise explicite.

## 9.6 Vérifiez votre compréhension

1. Pourquoi un seul thread doit-il posséder le carnet d'ordres ?
2. Pourquoi une file de messages doit-elle être bornée et avoir une politique de rejet ?
3. Quels sont les avantages et limites d'un log asynchrone dans le hot path ?
4. Pourquoi un binaire reproductible et signé facilite-t-il un incident ?
5. Citez trois tests de défaillance indispensables avant la production.

**Éléments de réponse**

1. Pour éviter les data races, les verrous et les ordres d'application imprévisibles ; le thread propriétaire applique les messages séquentiellement et publie un état cohérent.
2. Une file non bornée peut consommer toute la mémoire et créer un délai non borné ; une politique explicite (rejet, backpressure, mode dégradé) préserve le déterminisme et la visibilité.
3. Il réduit la latence du hot path comparé à une écriture disque synchrone, mais introduit une file à borner, un risque de perte en cas de crash et une consommation CPU ; les logs doivent être échantillonnés, structurés et sans secrets.
4. On peut reproduire exactement l'artefact, vérifier son origine et sa conformité, comparer le binaire en incident et revenir à une version connue en confiance.
5. Par exemple : perte/gap de flux market data, file pleine ou saturation, kill switch et reprise avec réconciliation, épuisement mémoire, redémarrage avec snapshot/rejeu. Toute réponse cohérente avec trois scénarios réels est acceptée.

# Module 10 — Projet final guidé : mini moteur HFT

> **Objectifs**
>
> - Assembler les briques des modules précédents dans un moteur didactique complet.
> - Justifier l'architecture, les frontières de threads, les files et le budget de latence.
> - Livrer un binaire reproductible, testé, mesuré, documenté et exploitable.
> - Présenter une démonstration reproductible avec incidents simulés et reprise.

**Durée** : 8 à 12 h · **Prérequis** : modules 1 à 9 et TP 1 à 6.

## 10.0 Comprendre les concepts

Le projet final n'est pas « un moteur de trading complet » : c'est un **système didactique crédible** qui prouve que vous savez relier décodage, carnet, décision, risque, exécution simulée, mesure, tests et exploitation. Le périmètre est volontairement réduit pour que chaque exigence soit démontrable et évaluable. Un moteur réel ajoute des dizaines de contraintes (venues, protocoles, conformité, colocation, haute disponibilité) ; les principes, eux, sont les mêmes.

Le livrable est un dépôt ou un sous-répertoire `projet/` contenant : du code C++20, un build CMake reproductible, des tests, un harnais de benchmark, un flux de test synthétique, une configuration validée, un court document d'architecture (ADR), un runbook et un rapport de mesures. Le moteur doit tourner en **paper trading** uniquement : aucune connexion à une bourse réelle, aucun ordre réel.

## 10.1 Périmètre fonctionnel obligatoire

Le moteur reçoit un flux binaire synthétique de market data (format du module 7), met à jour un carnet pour au moins deux instruments, calcule une décision simple (par exemple un signal de déséquilibre bid/ask avec seuil), passe la décision au portail de risque, puis émet un ordre simulé vers un exécuteur en mémoire. Il expose un état de santé, un kill switch et un journal de décisions borné.

**Exigences minimales** :

1. **Market data** : parseur zéro-allocation, validation des bornes, big-endian, gestion des séquences, gaps, doublons, messages tronqués et types inconnus.
2. **Carnet** : top-of-book et au moins 5 niveaux par instrument, mise à jour sans allocation après démarrage, indicateur `complete/incomplete`, détection de croisement.
3. **Stratégie** : règle déterministe et documentée, paramètres dans une configuration validée ; aucune allocation dans la décision.
4. **Risque** : limites quantité/position/notionnel/débit, kill switch, mode dégradé si carnet incomplet, décisions idempotentes.
5. **Exécution simulée** : file d'ordres en mémoire, identifiants monotones, accusés et positions, aucun ordre réel.
6. **Concurrence** : au moins deux états à propriétaire unique reliés par une file SPSC bornée (par exemple market data → stratégie → risque/exécution) ; pas de verrou dans le hot path.
7. **Observabilité** : métriques par étage (p50/p99/p99.9/max), occupations de files, rejets, gaps, kills, version et hash de configuration ; logs structurés hors hot path.
8. **Exploitation** : arrêt propre, redémarrage avec snapshot ou rejeu, procédure de kill switch et de reprise, runbook d'incident.

**Hors périmètre** : connexion réelle à une bourse, DPDK/AF_XDP obligatoire, machine learning, ordres réels, haute disponibilité multi-machines. Ces sujets peuvent être mentionnés comme extensions.

## 10.2 Architecture attendue et justification

```text
[Générateur de flux] → [Gateway] → SPSC → [MarketData/Carnet] → SPSC → [Stratégie]
                                                                         │
                                                                         ▼
[Exécuteur simulé] ← SPSC ← [Risque + Kill switch] ← SPSC ← [Décision]
        │
        └──→ [Journal/Compteurs] (hors hot path)

[Admin] → commandes validées → kill switch, snapshot, rechargement config
```

Votre document d'architecture doit expliquer :

- pourquoi chaque état a un seul propriétaire ;
- pourquoi chaque file est bornée et quelle est sa politique quand elle est pleine ;
- quelles allocations existent au démarrage et pourquoi il n'y en a plus dans le hot path ;
- comment les séquences, snapshots et redémarrages préservent la cohérence ;
- quel est le budget de latence par étage et comment il est mesuré ;
- quelles défaillances sont testées et quel est le mode dégradé attendu.

## 10.3 Organisation du rendu

```text
projet/
├── CMakeLists.txt
├── CMakePresets.json
├── README.md
├── docs/
│   ├── architecture.md
│   ├── adr-001-boucles-et-threads.md
│   └── runbook.md
├── include/hft/...
├── src/
│   ├── main.cpp
│   ├── feed.cpp
│   ├── book.cpp
│   ├── strategy.cpp
│   ├── risk.cpp
│   └── executor.cpp
├── tests/
│   ├── test_parser.cpp
│   ├── test_book.cpp
│   ├── test_risk.cpp
│   └── test_pipeline.cpp
├── bench/
│   └── bench_pipeline.cpp
├── config/
│   └── paper.toml
└── scripts/
    ├── build.sh
    └── run_demo.sh
```

Le build doit produire une cible Release et une cible de tests ; utilisez les presets ou des options explicites. Les avertissements `-Wall -Wextra -Wpedantic` doivent être propres sur votre code (les dépendances tierces peuvent être isolées). Ajoutez ASan/UBSan et TSan dans des configurations CI séparées.

## 10.4 Étapes conseillées

### Étape 1 — Cadrage et configuration (1 h)

Rédigez une page de périmètre, le format binaire, les paramètres de stratégie et de risque, et les invariants. Validez la configuration au démarrage : types, bornes, cohérence, hash. Refusez de démarrer si la configuration est invalide.

### Étape 2 — Flux, parseur et carnet (2 à 3 h)

Réutilisez ou améliorez les briques des TP 2, 4 et 6. Écrivez des tests unitaires et un test de robustesse avec des messages tronqués, des longueurs incohérentes, des prix négatifs, des séquences dupliquées et des gaps. Exécutez sous ASan/UBSan.

### Étape 3 — Décision, risque et exécution simulée (2 h)

Implémentez une stratégie déterministe (par exemple : si `bid_qty / (bid_qty + ask_qty) > seuil`, acheter ; si `< 1 - seuil`, vendre ; sinon ne rien faire). Toute décision porte un identifiant, une séquence, un horodatage et la version de configuration. Le risque vérifie chaque ordre ; l'exécuteur simulé tient position et ordres ouverts.

### Étape 4 — Concurrence, files et arrêt propre (1 à 2 h)

Reliez les étages par des files SPSC bornées avec des politiques explicites. Le kill switch et les commandes admin doivent être traités par le propriétaire de l'état concerné. Assurez un arrêt propre : signal, drainage des files, arrêt des threads, flush des compteurs et sortie avec code 0.

### Étape 5 — Mesure, tests et CI (2 h)

Ajoutez un harnais de benchmark qui mesure chaque étage et la latence de bout en bout sur un flux représentatif, avec warm-up, nombre d'échantillons et percentiles. Ajoutez une CI : format/lint, build Release, tests, ASan/UBSan, TSan, et un job de benchmark avec comparaison à une baseline ou au moins publication des résultats.

### Étape 6 — Documentation et démonstration (1 h)

Rédigez le README, l'architecture, l'ADR et le runbook. Préparez une démonstration reproductible : lancement du flux, état nominal, perte de flux/gap, kill switch, reprise après snapshot ou rejeu, arrêt propre. La démonstration doit afficher les métriques et les décisions, sans jamais envoyer d'ordre réel.

## 10.5 Exigences DevOps et critères d'acceptation

Le rendu est accepté si :

- un build propre depuis un clone fonctionne avec les commandes documentées et sans téléchargement non maîtrisé ;
- les tests unitaires et d'intégration passent, y compris sous ASan/UBSan et TSan (au moins pour les tests de concurrence) ;
- le parseur rejette proprement les entrées malformées, sans crash ni lecture hors bornes ;
- le carnet reste cohérent après doublons, gaps et snapshots ;
- le risque rejette les ordres hors limites et le kill switch bloque les nouveaux ordres tout en permettant les annulations ;
- le hot path ne contient aucune allocation après démarrage (vérifiée par revue de code et, si possible, par un compteur d'allocations ou un hook) ;
- les métriques, logs et décisions permettent de reconstruire un incident ;
- la démonstration d'incident et de reprise est reproductible ;
- l'artefact est reproductible et son hash est publié avec la version et la configuration ;
- le rapport de benchmark documente CPU, compilateur, flags, charge, nombre d'échantillons, p50/p99/p99.9/max et limites.

## 10.6 Barème indicatif (100 points)

| Critère | Points |
|---|---:|
| Fonctionnel : parseur, carnet, stratégie, risque, exécution simulée | 25 |
| Concurrence : propriété des états, SPSC bornées, absence de data race, arrêt propre | 15 |
| Performance : zéro allocation hot path, choix de structures, mesure et analyse | 15 |
| Tests : unitaires, intégration, entrées malformées, ASan/UBSan/TSan | 15 |
| DevOps : build reproductible, CI, configuration, artefact, secrets, SBOM/signature si applicable | 15 |
| Exploitation : observabilité, kill switch, runbook, démonstration d'incident et reprise | 10 |
| Documentation : architecture, ADR, README, limites et extensions | 5 |

Une implémentation simple mais correcte, mesurée et bien testée vaut mieux qu'une architecture ambitieuse non vérifiée. Documentez honnêtement ce qui n'a pas été mesuré ou testé.

## 10.7 Vérifiez votre compréhension

1. Pourquoi le projet sépare-t-il la stratégie du risque et de l'exécution ?
2. Quelles preuves devez-vous fournir pour affirmer que le hot path n'alloue pas ?
3. Pourquoi un snapshot et un rejeu sont-ils tous deux nécessaires dans la stratégie de reprise ?
4. Que doit démontrer la scène de kill switch dans votre démonstration ?
5. Pourquoi un projet didactique ne doit-il jamais se connecter à une bourse réelle ?

**Éléments de réponse**

1. Pour isoler les responsabilités et les propriétaires d'état, limiter le rayon d'action d'un bug et rendre le risque et l'exécution testables indépendamment de la stratégie.
2. Revue de code, compteur d'allocations ou surcharge de l'allocateur en test, analyse de désassemblage ou de `perf`, et benchmark montrant l'absence de pics liés à l'allocateur ; la simple absence de `new` visible ne suffit pas si des bibliothèques allouent.
3. Le snapshot fournit un état de départ borné et rapide ; le rejeu restaure la cohérence exacte et permet de vérifier que l'état reconstruit correspond au snapshot et de traiter les événements manquants.
4. Que les nouveaux ordres sont refusés, que les annulations et la réconciliation restent possibles, que l'état est visible/alerté, et que la reprise exige une action explicite.
5. Pour éviter tout risque financier, toute obligation réglementaire et toute ambiguïté sur la sécurité ; le projet doit rester en simulation et être clairement étiqueté comme pédagogique.

# Examen final — C/C++ pour le HFT en pratique

**Durée** : 2 heures · **Matériel autorisé** : notes personnelles d'une page, documentation officielle en cas d'examen ouvert · **Total** : 100 points.

**Consignes** : répondez de manière concise mais justifiée. Pour le code, la lisibilité, la sécurité mémoire et le déterminisme priment sur la longueur. Pour les calculs, indiquez la formule et l'unité. Les corrigés se trouvent en **annexe E**.

## Partie 1 — QCM (20 questions, 1 point chacune)

Pour chaque question, une seule réponse est correcte.

1. Quelle est la principale raison d'utiliser `emplace_back` plutôt que `push_back` pour un objet lourd ?
   - A. `emplace_back` est toujours plus lent mais plus lisible
   - B. Il construit l'objet directement dans le stockage du vecteur, sans objet temporaire dans le cas typique
   - C. Il évite toute réallocation du vecteur
   - D. Il rend le vecteur thread-safe

2. Que garantit `std::vector::reserve(n)` ?
   - A. La taille du vecteur devient `n`
   - B. Les `n` premiers éléments sont initialisés à zéro
   - C. La capacité est au moins `n`, mais la taille reste inchangée
   - D. Le vecteur ne peut plus grandir au-delà de `n`

3. Que fait `std::move(x)` sur une variable locale `x` ?
   - A. Il déplace physiquement la mémoire de `x`
   - B. Il vide toujours `x` immédiatement
   - C. Il rend `x` constant
   - D. Il produit une rvalue/référence rvalue, permettant de sélectionner un constructeur de déplacement

4. Quelle affirmation sur `std::unique_ptr` est correcte ?
   - A. Il peut être copié librement
   - B. Il partage la propriété entre plusieurs pointeurs
   - C. Il possède exclusivement la ressource et peut être déplacé mais pas copié
   - D. Il faut toujours appeler `delete` manuellement

5. Que fait `std::atomic<T>::load(std::memory_order_acquire)` ?
   - A. Elle acquiert une sémantique de synchronisation avec une écriture `release` correspondante, sans imposer un ordre total global
   - B. Elle interdit toute lecture concurrente
   - C. Elle équivaut à `seq_cst` dans tous les cas
   - D. Elle est réservée aux types de 64 bits

6. Pourquoi `alignas(64)` est-il souvent utilisé sur une structure partagée entre cœurs ?
   - A. Pour accélérer l'allocation dynamique
   - B. Pour placer la structure sur sa propre ligne de cache et réduire le false sharing
   - C. Pour rendre les accès atomiques
   - D. Pour supprimer les migrations de thread

7. Que mesure un compteur PMU `dTLB-load-misses` ?
   - A. Les défauts de page disque
   - B. Les erreurs de cache L1 d'instructions
   - C. Les échecs de traduction d'adresse dans le TLB de données
   - D. Les interruptions réseau

8. Pourquoi `offsetof` est-il préférable à un calcul manuel pour décrire la disposition d'une structure standard-layout ?
   - A. Il est évalué à la compilation et reflète les règles d'alignement/padding du compilateur
   - B. Il force l'alignement à 1
   - C. Il supprime le padding
   - D. Il fonctionne sur les types non standard-layout

9. Dans un carnet d'ordres, pourquoi un `std::map` par niveau peut-il être problématique dans le hot path ?
   - A. Il est trop précis
   - B. Il n'accepte que des entiers
   - C. Il impose un verrou global
   - D. Il alloue un nœud par insertion et les pointeurs nuisent à la localité mémoire

10. Pourquoi un gap de séquence ne doit-il pas être ignoré silencieusement ?
    - A. Parce que l'état du carnet peut être incomplet ou faux et les décisions suivantes corrompues
    - B. Parce que UDP est fiable
    - C. Parce que le compilateur refuse les gaps
    - D. Parce que cela change le prix des ordres

11. Quel est l'effet de `TCP_NODELAY` ?
    - A. Il comprime les paquets TCP
    - B. Il rend TCP non fiable
    - C. Il augmente toujours la latence
    - D. Il désactive l'algorithme de Nagle et réduit le délai d'envoi des petits messages, au prix d'un possible surplus de paquets

12. Pourquoi un buffer de réception UDP trop petit est-il dangereux ?
    - A. Le noyau réémet le paquet automatiquement
    - B. Le socket devient bloquant
    - C. Le datagramme peut être tronqué sans erreur évidente et être mal interprété
    - D. Cela désactive multicast

13. Pourquoi un p99.9 sur 500 mesures est-il peu fiable ?
    - A. Parce qu'il correspond au maximum ou presque et dépend d'un très petit nombre d'observations
    - B. Parce que le calcul est impossible
    - C. Parce que les percentiles ne s'appliquent qu'aux débits
    - D. Parce que `std::sort` n'est pas déterministe

14. Qu'est-ce que le coordinated omission ?
    - A. Une technique d'ordonnancement des threads
    - B. Une erreur de cache L3
    - C. Un défaut de compilation avec `-O3`
    - D. Un biais où un générateur en boucle fermée n'émet pas pendant une pause et sous-estime la queue de latence

15. Pourquoi ne faut-il jamais comparer un build ASan à un build Release pour juger de la performance ?
    - A. ASan change l'ABI du processeur
    - B. ASan/UBSan ajoutent des contrôles, de la mémoire et des modifications de disposition/accès qui changent les temps et le cache
    - C. Release ne compile pas les tests
    - D. ASan désactive les optimisations du compilateur

16. Que doit inclure une configuration de moteur HFT validée au démarrage ?
    - A. Uniquement le nom de l'instrument
    - B. Les secrets en clair dans le dépôt
    - C. Les types, bornes, cohérence des paramètres et un hash/une version pour la traçabilité
    - D. Une liste de tous les ordres futurs

17. Pourquoi une file SPSC doit-elle être bornée ?
    - A. Pour garantir que le producteur ne s'arrête jamais
    - B. Pour éviter une consommation mémoire non bornée et rendre explicite la politique en cas de saturation
    - C. Parce que les atomics n'existent pas pour les files non bornées
    - D. Pour supprimer le besoin de memory order

18. Pourquoi un kill switch doit-il laisser passer les annulations et la réconciliation ?
    - A. Parce que les annulations ne sont pas des ordres
    - B. Parce que le risque est inutile en production
    - C. Pour accélérer le hot path
    - D. Pour réduire le risque et connaître l'état réel des ordres et positions après incident

19. Que garantit principalement un build reproductible ?
    - A. Que les mêmes sources et outils produisent un artefact vérifiable et comparable, généralement de hash identique dans un environnement contrôlé
    - B. Un temps de compilation nul
    - C. Que le binaire est immunisé contre les vulnérabilités
    - D. Qu'il n'y a plus besoin de tests

20. Pourquoi un log synchrone dans le callback de réception dégrade-t-il fortement la latence ?
    - A. Parce que les logs sont toujours plus gros que les paquets
    - B. À cause du formatage, des verrous, des accès disque et des allocations qui ajoutent une latence et une variance non bornées
    - C. Parce que le noyau interdit les logs
    - D. Parce que `std::cout` est plus lent que `printf` uniquement sur Windows

## Partie 2 — Questions courtes (5 questions, 4 points chacune)

21. Expliquez la différence entre latence moyenne et queue de latence (p99/p99.9) dans un moteur HFT, et pourquoi la queue est souvent plus importante.
22. Expliquez le rôle de `memory_order_acquire` et `memory_order_release` dans une file SPSC entre deux threads. Donnez un exemple de paire producteur/consommateur correcte.
23. Pourquoi l'utilisation de `std::map` ou d'allocations par message est-elle risquée dans un parseur de flux binaire ? Proposez une alternative et justifiez.
24. Décrivez trois mécanismes de défense contre un message réseau malformé et une dépendance compromise.
25. Expliquez pourquoi un snapshot et un rejeu sont complémentaires pour reprendre après un incident, et comment vous vérifieriez leur cohérence.

## Partie 3 — Décodage et validation (20 points)

On considère un message binaire big-endian de 20 octets :

```text
offset  taille  champ
0       1       type (1 = mise a jour de carnet)
1       1       flags
2       2       longueur de charge utile (doit valoir 14)
4       4       sequence (entier non signe)
8       4       symbole (entier non signe)
12      4       prix (entier signe, en centimes)
16      4       quantite (entier non signe)
```

26. (8 pts) Écrivez une fonction C++ `parse_update` qui prend `std::span<const std::uint8_t>`, remplit une structure `Update { seq, symbol, price, quantity }` et retourne une erreur typée (`Ok`, `TropCourt`, `LongueurInvalide`, `TypeInconnu`, `ValeurInvalide`). Elle ne doit effectuer aucune allocation et ne doit jamais lire hors des bornes.
27. (6 pts) Listez les valeurs invalides à vérifier (type, longueur, prix, quantité) et justifiez chaque règle.
28. (6 pts) Écrivez trois cas de test (un valide, un tronqué, un avec longueur incohérente) et indiquez le résultat attendu.

## Partie 4 — Risque et concurrence (20 points)

29. (10 pts) Concevez, en pseudo-code ou en C++, un portail de risque pré-trade avec position courante, limite de position, limite de notionnel, limite de quantité par ordre et kill switch. Expliquez comment le rendre idempotent et comment gérer un ordre « en vol ».
30. (10 pts) Vous devez transmettre les mises à jour du carnet au thread de stratégie dans un moteur à faible latence. Comparez trois options : verrou mutex, file SPSC lock-free et double buffering avec publication atomique. Recommandez une option et décrivez les garanties mémoire nécessaires.

## Partie 5 — DevOps, build et diagnostic (20 points)

31. (8 pts) Proposez un pipeline CI/CD pour un binaire C++ HFT : étapes, jobs, artefacts, contrôles de sécurité et critères de blocage. Justifiez la séparation entre tests fonctionnels et benchmark.
32. (6 pts) Un benchmark montre que p50 est stable mais que p99.9 se dégrade de 50 µs à 2 ms depuis une version. Proposez une démarche de diagnostic en cinq étapes, avec les outils et les métriques à examiner.
33. (6 pts) Expliquez comment rendre un build reproductible et pourquoi cela facilite la réponse à incident. Citez deux pratiques concrètes et une limite de la reproductibilité.

La qualité de la rédaction, la clarté des hypothèses et la justification des compromis sont prises en compte dans toutes les parties.

# Annexe A — Glossaire

## A.1 Langage C et C++

- **Allocation** : réservation de mémoire dynamique (`new`, `malloc`, conteneurs) ; dans le hot path, une allocation introduit un coût non borné et un risque de contention.
- **Arène** (*arena*) : zone mémoire pré-allouée dont on distribue des blocs par simple incrément ou liste libre ; la libération est souvent groupée.
- **`alignas`** : spécifie l'alignement requis d'une variable ou d'un type ; `alignas(64)` aligne sur une ligne de cache typique (à vérifier sur l'architecture cible).
- **`auto`** : déduction automatique du type par le compilateur à partir de l'initialiseur ; ne change pas le type à l'exécution.
- **`constexpr`** : expression ou fonction évaluable à la compilation lorsqu'elle satisfait les contraintes ; utile pour les constantes et validations statiques.
- **`consteval`** : fonction obligatoirement évaluée à la compilation (C++20).
- **Dangling pointer / référence** : pointeur ou référence vers un objet détruit ; source classique de comportement indéfini.
- **Déplacement** (*move*) : transfert des ressources d'un objet vers un autre via une rvalue ; l'état de la source après déplacement doit être valide mais non spécifié.
- **Déréférencement** : accès à la valeur pointée ; doit respecter la durée de vie et l'alignement.
- **Durée de vie** : intervalle pendant lequel un objet existe ; dépasser la fin de vie est un comportement indéfini.
- **Exception safety** : garanties qu'une opération laisse le programme dans un état valide quand une exception survient (basique, forte, `noexcept`).
- **Famille `std::atomic`** : types supportant des opérations atomiques et des ordres mémoire ; indispensable pour les fichiers SPSC/MPMC.
- **Faux partage** (*false sharing*) : deux variables sur la même ligne de cache modifiées par des cœurs différents, provoquant des invalidations coûteuses.
- **HOT path** : chemin critique exécuté à chaque événement; opposé au *cold path* (démarrage, erreur, reprise).
- **Ligne de cache** : unité de transfert entre mémoire et cache, généralement 64 octets sur x86_64 (mesurer sur la cible).
- **Memory order** : contrainte d'ordonnancement mémoire pour les atomiques (`relaxed`, `acquire`, `release`, `acq_rel`, `seq_cst`).
- **`noexcept`** : promesse qu'une fonction ne propage pas d'exception ; permet certaines optimisations et garantit l'appel à `std::terminate` sinon.
- **Padding** : octets insérés pour satisfaire l'alignement des membres d'une structure ; il fait partie de la taille et de la disposition.
- **`placement new`** : construction d'un objet dans une zone mémoire déjà allouée, par exemple un emplacement d'arène.
- **RAII** (*Resource Acquisition Is Initialization*) : acquisition d'une ressource dans un constructeur et libération dans le destructeur ; base de `unique_ptr`, `lock_guard`, fichiers, sockets.
- **Rvalue / lvalue** : catégories de valeur ; une lvalue désigne un objet persistant, une rvalue un temporaire ou une valeur déplaçable.
- **`std::span`** : vue non propriétaire sur une séquence contiguë (pointeur + taille), sans allocation.
- **`std::string_view`** : vue non propriétaire sur des caractères ; ne possède pas les données et ne garantit pas la terminaison nulle.
- **Standard-layout** : catégorie de type dont la disposition est compatible avec le C et pour laquelle `offsetof` est utilisable.
- **Strict aliasing** : règle interdisant d'accéder au même objet via des types incompatibles ; les violations sont du comportement indéfini.
- **Trivially copyable** : type dont la copie peut être réalisée octet par octet avec `memcpy` sans violer sa sémantique.
- **UB** (*Undefined Behavior*) : comportement non défini par le standard ; le compilateur peut en supposer l'absence et produire des résultats inattendus.
- **Valeur non spécifiée / valide mais non spécifiée** : état légal après un déplacement ou une opération partielle ; ne pas présumer du contenu.
- **Zone mémoire** : objet alloué dont il faut gérer l'alignement, la taille, la durée de vie et l'accès concurrent.

## A.2 Performance, microarchitecture et mesure

- **Branch misprediction** : prédiction erronée d'une branche, causant un vidage du pipeline ; un `perf stat` permet de la suivre.
- **Cache L1/L2/L3** : niveaux de cache; latences et tailles varient selon le CPU ; les accès contigus et prévisibles sont favorisés.
- **Compteur PMU** : compteur matériel de performance (cycles, instructions, miss, branches) lisible par `perf`.
- **Coordinated omission** : biais où un générateur en boucle fermée omet d'envoyer pendant une pause, masquant la queue de latence.
- **Débit vs latence** : nombre d'opérations par unité de temps vs temps d'une opération ; un système peut avoir un bon débit et une mauvaise queue.
- **Flamegraph** : visualisation agrégée de piles d'appels échantillonnées, utile pour repérer les points chauds.
- **Huge pages** : pages mémoire de grande taille (par exemple 2 Mo ou 1 Go) réduisant la pression sur le TLB.
- **Latence** : temps entre l'événement et sa prise en compte ; en HFT, on raisonne en ns/µs et en distribution.
- **NUMA** : architecture où la mémoire est attachée à des nœuds CPU ; un accès distant est plus lent.
- **Percentile (p50, p99, p99.9)** : valeur sous laquelle se trouve un pourcentage donné des observations ; sensible aux faibles effectifs pour les queues.
- **P50 / médiane** : valeur qui sépare 50 % des observations ; moins sensible aux valeurs extrêmes que la moyenne.
- **Prefetch** : instruction ou indice pour charger une ligne de cache avant son usage ; peut aider ou nuire selon la charge.
- **Skid** : décalage entre la fin de l'événement échantillonné et l'interruption de `perf`/PMU, qui attribue l'échantillon à l'instruction suivante.
- **TLB** : cache de traduction d'adresses virtuelles vers physiques ; ses miss coûtent cher.
- **Turbo / fréquence dynamique** : la fréquence CPU varie selon la charge et la thermique ; les mesures doivent documenter ou stabiliser la fréquence.

## A.3 Réseau et HFT

- **AF_XDP** : socket de paquets utilisant XDP pour échanger des paquets entre la NIC et l'espace utilisateur via des anneaux et une UMEM.
- **Busy polling** : attente active sur un socket ou une file pour réduire la latence de réveil, au prix de CPU.
- **Coalescence d'interruptions** : regroupement d'interruptions réseau pour réduire leur coût ; peut augmenter la latence.
- **Datagramme** : unité de message UDP, non fragmentée par la couche applicative ; préserve les frontières de message mais pas la livraison.
- **DPDK** : ensemble de bibliothèques pour piloter des NIC depuis l'espace utilisateur en polling.
- **`epoll`** : mécanisme Linux de surveillance de nombreux descripteurs et notification d'événements.
- **`io_uring`** : interface Linux asynchrone basée sur des anneaux partagés pour les opérations d'I/O.
- **Kernel bypass** : contournement de la pile réseau du noyau par une application ou une bibliothèque dédiée.
- **Multicast** : diffusion d'un flux vers un groupe d'abonnés ; UDP multicast est courant pour le market data.
- **Nagle** : algorithme TCP regroupant les petits envois ; `TCP_NODELAY` le désactive.
- **RSS / RPS / XPS** : mécanismes de répartition des flux et de traitement réseau sur plusieurs cœurs/files.
- **`SO_BUSY_POLL`** : option de polling actif côté noyau pour certains sockets.
- **`SO_TIMESTAMPING`** : option d'horodatage des paquets (noyau ou matériel selon le support).
- **Tick-to-trade** : latence entre la réception d'un événement de marché et l'envoi d'un ordre réactif.
- **vDSO** : zone de code du noyau mappée en espace utilisateur permettant certains appels (dont l'horloge) sans transition complète.

## A.4 Concurrence et architecture

- **Acquire / release** : paire de barrières assurant qu'une écriture `release` est visible avant une lecture `acquire` correspondante.
- **Backpressure** : ralentissement ou rejet en amont lorsque l'aval est saturé ; une file doit définir sa politique.
- **Data race** : accès concurrent à une même donnée dont au moins un est une écriture, sans synchronisation ; comportement indéfini en C++.
- **Idempotence** : propriété d'une opération qui peut être répétée sans changer le résultat au-delà de la première application.
- **Kill switch** : mécanisme d'arrêt d'urgence des nouveaux ordres, tout en permettant les annulations et la réconciliation.
- **Lock-free** : algorithmes dont la progression globale ne dépend pas d'un thread bloqué ou tué ; ne signifie pas sans attente.
- **MPMC / MPSC / SPSC** : files multi-producteurs/multi-consommateurs, multi-producteurs/consommateur unique, producteur unique/consommateur unique.
- **Reconciling** : état où le système compare son état local (carnet, ordres, positions) avec la source de vérité et corrige les écarts.
- **Single-writer** : principe où un seul thread modifie un état donné, ce qui élimine les verrous et simplifie la cohérence.
- **Snapshot** : copie cohérente d'un état à un instant/une séquence donnée, utilisée pour redémarrer ou rattraper un flux.
- **SPSC** : file à un producteur et un consommateur, souvent implémentée avec des indices atomiques et un buffer circulaire.
- **Thread pinning / affinité CPU** : fixation d'un thread à un ou plusieurs cœurs pour réduire migrations et interférences.
- **Wait-free** : progression bornée de chaque opération en un nombre fini d'étapes, quelle que soit la charge.

## A.5 DevOps, sécurité et exploitation

- **ADR** : document court de décision d'architecture (contexte, options, décision, conséquences).
- **Artifact / artefact** : binaire, archive ou paquet produit par le build et promu entre environnements.
- **ASan / UBSan / TSan** : sanitizers Clang/GCC pour mémoire, comportement indéfini et data races ; instrumentent le programme et changent ses performances.
- **Baseline** : résultat de référence versionné auquel on compare un benchmark pour détecter une régression.
- **Build hermétique** : build isolé des ressources externes non déclarées et reproductible.
- **Canary** : déploiement progressif sur un sous-ensemble limité avant généralisation.
- **CI/CD** : intégration continue et livraison/déploiement continu.
- **Configuration as code** : configuration versionnée, revue, validée et déployée par des mécanismes automatisés.
- **Fuzzing** : génération aléatoire ou guidée d'entrées pour trouver des crashs et des comportements incorrects.
- **Kill switch (exploitation)** : procédure d'arrêt d'urgence, ici centrée sur le risque de trading ; à tester régulièrement.
- **Post-mortem** : analyse sans recherche de faute d'un incident, avec chronologie, causes, actions correctives et préventives.
- **Reproductibilité** : capacité à reconstruire un artefact identique ou vérifiable à partir des mêmes sources et outils.
- **Runbook** : procédure opérationnelle pas à pas pour diagnostiquer, contenir, reprendre et escalader un incident.
- **SBOM** (*Software Bill of Materials*) : inventaire des composants logiciels et de leurs versions/relations, utile à la sécurité de la chaîne d'approvisionnement.
- **Secret** : information sensible (clé, jeton, mot de passe) à ne jamais commiter ni journaliser ; à charger depuis un coffre ou un agent d'identité.
- **SLSA** : cadre de niveaux de sécurité pour la chaîne d'approvisionnement logicielle (provenance, isolation du build, revue).
- **Staging** : environnement de préproduction aussi proche que possible de la production.
- **Static analysis** : analyse du code sans exécution (clang-tidy, analyzers, vérificateurs de règles).

# Annexe B — Checklists et modèles

## B.1 Nouveau projet C/C++ HFT

- [ ] Périmètre, modes (`paper`, `live` interdit), limites et responsabilités écrits.
- [ ] Compilateur, version de libstdc++/libc, architecture cible et flags documentés.
- [ ] `CMakeLists.txt` avec cibles séparées (`lib`, `app`, `tests`, `bench`), warnings activés.
- [ ] Presets `debug`, `release`, `asan`, `tsan` et options explicites.
- [ ] Dépendances verrouillées et licences vérifiées.
- [ ] Configuration versionnée, schéma, bornes, validation au démarrage et hash loggé.
- [ ] Aucun secret dans le dépôt ; chargement par coffre/agent et permissions minimales.
- [ ] Arborescence claire (`include`, `src`, `tests`, `bench`, `config`, `scripts`, `docs`).
- [ ] CI qui construit, teste et exécute les sanitizers.
- [ ] Runbook, kill switch et procédure de reprise définis avant toute connexion réelle.

## B.2 Revue de code performance C++

- [ ] Le hot path alloue-t-il ? Vérifier `new`, conteneurs dynamiques, `std::string`, exceptions, `std::function`, appels de bibliothèques.
- [ ] Les structures sont-elles contiguës et alignées ? Le padding est-il compris et mesuré ?
- [ ] Y a-t-il des copies inutiles ou des passages par valeur d'objets lourds ?
- [ ] Les branches du hot path sont-elles prévisibles et testées ?
- [ ] Les appels système ou verrous sont-ils hors du hot path ?
- [ ] Les accès atomiques ont-ils l'ordre mémoire minimal nécessaire et correct ?
- [ ] Les buffers ont-ils des bornes vérifiées avant lecture/écriture ?
- [ ] Les erreurs sont-elles traitées sans exception non maîtrisée dans le hot path ?
- [ ] Le code est-il portable ou les extensions (intrinsics, `__attribute__`) sont-elles isolées et testées ?
- [ ] Les performances sont-elles mesurées sur la cible, avec fréquence et charge documentées ?

## B.3 Checklist réseau et I/O

- [ ] Taille maximale des datagrammes connue et buffer au moins égale à cette taille.
- [ ] Chaque message est validé avant interprétation (longueur, bornes, champs).
- [ ] `recvfrom`/`recv` gère `EINTR`, `EAGAIN`, troncature et erreurs.
- [ ] Socket configuré explicitement (`SO_REUSEADDR`, buffers, `TCP_NODELAY` si TCP, multicast si applicable).
- [ ] Le thread réseau a une affinité CPU et des files dédiées ; les IRQ sont examinées.
- [ ] Horodatage à l'arrivée et source d'horloge documentés (noyau, NIC, PTP).
- [ ] Gaps, doublons, hors-ordre et pertes ont des tests et une politique.
- [ ] Aucun log bloquant ni allocation dans le callback de réception.
- [ ] Les descripteurs sont fermés sur tous les chemins d'erreur.
- [ ] Un plan de capacité (débit, rafale, buffer, CPU) est écrit.

## B.4 Checklist concurrence et lock-free

- [ ] Chaque état mutable a un propriétaire unique documenté.
- [ ] Les files sont bornées, avec politique de rejet/backpressure/arrêt.
- [ ] Les accès partagés sont atomiques ou synchronisés ; TSan est exécuté.
- [ ] Les ordres mémoire sont justifiés (`acquire`/`release` pour SPSC, `seq_cst` seulement si nécessaire).
- [ ] Les indices de file gèrent les débordements d'entiers (`size_t` modulo, masque puissance de 2).
- [ ] Les structures partagées sont alignées pour éviter le false sharing.
- [ ] L'arrêt des threads est propre, sans attente infinie ni destruction concurrente.
- [ ] Les scénarios de saturation, producteur arrêté, consommateur arrêté et exception sont testés.
- [ ] Le code évite les boucles d'attente sans `pause`/`yield` approprié et sans condition de sortie.

## B.5 Checklist build et CI/CD

- [ ] Build depuis un clone propre en une commande documentée.
- [ ] Versions de compilateur, CMake et dépendances épinglées.
- [ ] Warnings traités (`-Wall -Wextra -Wpedantic`, éventuellement `-Werror` sur le code projet).
- [ ] Jobs : format/lint, Release, tests, ASan/UBSan, TSan, fuzzing court, benchmark dédié.
- [ ] Tests reproductibles et indépendants de l'ordre/réseau ; temps d'exécution raisonnable.
- [ ] Artefact nommé avec version/commit, hash publié, binaire signé si production.
- [ ] SBOM généré et archivé avec l'artefact.
- [ ] Politique de licence et scan de vulnérabilités des dépendances.
- [ ] Séparation des secrets et des droits entre PR et environnement de production.
- [ ] Benchmark sur runner dédié, baseline versionnée, seuils explicables et revus.
- [ ] Rollback documenté et testé ; conservation des symboles de debug.

## B.6 Checklist benchmark et mesure

- [ ] Objectif mesuré clairement défini (latence, débit, coût CPU, queue).
- [ ] Environnement documenté : CPU, mère, BIOS, fréquence, OS, noyau, compilateur, flags.
- [ ] Warm-up et nombre d'échantillons suffisants pour les percentiles publiés.
- [ ] Travail non éliminé par le compilateur (`DoNotOptimize`, résultats consommés).
- [ ] Mesure en lots ou horloge adaptée ; coût de l'instrumentation évalué.
- [ ] Search de coordinated omission : boucle ouverte et boucle fermée comparées si latence.
- [ ] Variabilité inter-runs publiée (médiane, min/max ou écart-type).
- [ ] A/B alterné pour réduire les effets de dérive thermique.
- [ ] Aucun build Debug/ASan comparé à Release.
- [ ] Résultats et configuration conservés pour audit.

## B.7 Checklist incident et runbook

- [ ] Qualifier : impact trading, instruments, ordres ouverts, positions, depuis quand.
- [ ] Contenir : kill switch si risque, préserver logs/snapshots, éviter les actions destructrices.
- [ ] Vérifier l'état : flux market data, gaps, horloge, files, CPU, mémoire, réseau, configuration.
- [ ] Identifier la couche responsable et formuler une hypothèse à la fois.
- [ ] Corriger ou rollback selon le runbook ; ne jamais improviser de connexion de production.
- [ ] Vérifier la réconciliation (ordres, positions, séquences) avant reprise.
- [ ] Reprendre explicitement en mode contrôlé ; surveiller les métriques clés.
- [ ] Clore par un post-mortem sans recherche de faute avec actions datées et responsables.
- [ ] Mettre à jour tests, alertes et runbook à partir des leçons apprises.

## B.8 Modèle d'ADR

```text
Titre : ADR-00X — <decision courte>
Statut : propose | accepte | remplace | abandonne
Date : AAAA-MM-JJ
Contexte
- Contraintes, charge, matériel, équipe, risques, alternatives déjà envisagées.
Décision
- Ce qui est choisi, à quel périmètre, avec quelles interfaces.
Conséquences
- Positives, négatives, dettes techniques, impacts performance/exploitation/sécurité.
Mesure
- Comment vérifier que la décision tient (benchmark, SLO, tests, métriques).
Alternatives
- Options rejetées et raison du rejet.
```

## B.9 Modèle de rapport de benchmark

```text
Objectif :
Version / commit / hash artefact :
CPU, fréquence, OS, noyau, compilateur, flags :
Charge et méthode (warm-up, n, boucle ouverte/fermée) :
Résultats : p50 / p99 / p99.9 / max, débit, CPU, misses, migrations :
Variabilité inter-runs :
Comparaison baseline :
Limites et menaces sur la validité :
Conclusion et décision :
```

# Annexe C — Bibliographie et sources primaires

Les sources ci-dessous sont les documentations officielles et ouvrages de référence à privilégier. Les versions, API et bonnes pratiques évoluent : vérifiez toujours la documentation de la version utilisée par votre projet.

## C.1 Langage C et C++

- ISO/IEC 9899, *Programming languages — C* : norme de référence du C (versions C11/C17/C23 selon le compilateur).
- ISO/IEC 14882, *Programming languages — C++* : norme de référence (C++17, C++20, C++23).
- cppreference.com : référence en ligne des bibliothèques et du langage C/C++ ; pratique pour vérifier les signatures, les complexités et les règles de mémoire.
- isocpp.org : FAQ, Core Guidelines et ressources du comité C++.
- Bjarne Stroustrup, *The C++ Programming Language* et *A Tour of C++* : ouvrages de référence pour le langage et les idioms.
- Scott Meyers, *Effective Modern C++* : mouvement, smart pointers, lambdas, `auto`, concurrence ; à compléter par les règles modernes.
- Nicolai Josuttis, *C++17 — The Complete Guide* : référence détaillée sur les fonctionnalités C++17.
- Anthony Williams, *C++ Concurrency in Action* : threads, atomics, memory model et structures lock-free.
- Herb Sutter, *Effective Concurrency* et articles sur le modèle mémoire : bonnes pratiques de synchronisation.
- Documentation GCC et Clang : `-fsanitize=address,undefined,thread`, optimisations, warnings, attributs de cible.
- Intel et AMD : manuels d'optimisation et guides de microarchitecture pour les détails de cache, pipeline, SIMD et TLB.

## C.2 Outils de build et DevOps

- Documentation officielle CMake : `cmake-buildsystem`, presets, dépendances et cibles.
- Documentation Ninja : générateur de build rapide et fichiers `build.ninja`.
- Google Benchmark : documentation et dépôt officiel pour les microbenchmarks C++.
- LLVM/Clang Tools : `clang-tidy`, `clang-format`, sanitizers, `libFuzzer`.
- GitHub Actions / GitLab CI : documentation sur les runners, la matrice de builds, les artefacts et les environnements protégés.
- SLSA (Supply-chain Levels for Software Artifacts) : cadre de sécurité de la chaîne d'approvisionnement.
- NIST SP 800-218, *Secure Software Development Framework* : pratiques de développement sécurisé.
- OpenSSF : guides et bonnes pratiques de sécurité open source.
- Documentation SPDX et CycloneDX : formats de SBOM.
- *Accelerate* (Forsgren, Humble, Kim) et *Continuous Delivery* (Humble, Farley) : principes de livraison et de mesure du flux.
- *Site Reliability Engineering* (Google) : SLO, gestion d'incident, post-mortem et runbooks.

## C.3 Performance, CPU et mémoire

- Documentation `perf` et du noyau Linux : événements PMU, échantillonnage, `perf stat`/`record`/`report`.
- perfwiki.org et tutoriels `perf` : prise en main et interprétation des compteurs.
- Brendan Gregg, *Systems Performance* et *BPF Performance Tools* : méthodologie de mesure, flamegraphs, latence et outils Linux.
- Ulrich Drepper, *What Every Programmer Should Know About Memory* : caches, TLB, NUMA et hiérarchie mémoire (à compléter par les spécificités des CPU récents).
- Documentation Linux : NUMA, huge pages, cgroups, affinité CPU, `sched_setaffinity`, `numactl`, `mbind`.
- Documentation des processeurs cibles : Intel Optimization Reference Manual, AMD Software Optimization Guide.

## C.4 Réseau, horodatage et HFT

- Documentation Linux networking : sockets, `epoll`, `io_uring`, `SO_BUSY_POLL`, `SO_TIMESTAMPING`, multicast et XDP/AF_XDP.
- Documentation DPDK : guide de démarrage, pilotes, `l3fwd`, gestion des buffers et des files.
- Documentation AF_XDP du noyau Linux et guides des fabricants de NIC : UMEM, anneaux et filtres XDP.
- Documentation PTP (IEEE 1588) et des NIC : horodatage matériel, synchronisation et limites de précision.
- Documentation des venues et fournisseurs de market data : spécifications de protocoles, séquences, snapshots et politique de retransmission.
- *Flash Boys* (Michael Lewis) : lecture de contexte, pas une référence technique.
- *Algorithmic and High-Frequency Trading* (Cartea, Jaimungal, Penalva) : contexte académique sur les marchés et les stratégies ; ne remplace pas la documentation des protocoles.

## C.5 Sécurité et sûreté

- OWASP : guides de sécurité applicative et de chaîne d'approvisionnement.
- Documentation MITRE CWE : catalogue de faiblesses logicielles ; utile pour les revues et le fuzzing.
- Documentation des sanitizers et de `libFuzzer` : détection des erreurs mémoire, UB, data races et entrées malformées.
- NIST sur la gestion des secrets et la sécurité de la chaîne logicielle.
- Guides de l'ANSSI sur la sécurité des systèmes industriels et la chaîne d'approvisionnement (contexte réglementaire francophone).

## C.6 Méthode de lecture

Pour chaque sujet, privilégiez dans cet ordre :

1. la norme ou la documentation officielle de l'outil et de la version utilisées ;
2. un ouvrage de référence reconnu pour le modèle mental ;
3. un retour d'expérience mesuré et reproductible ;
4. les articles de blog et vidéos, uniquement comme point d'entrée, à vérifier par la mesure.

Ne copiez jamais un extrait de code trouvé en ligne sans vérifier sa licence, sa portabilité, ses hypothèses et son comportement face aux erreurs.

# Annexe D — Aide-mémoire commandes, code et configuration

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

# Annexe E — Corrigés des TP, ateliers et examen

Les corrigés donnent les résultats attendus et les points clés d'analyse.

- Pour les exercices ouverts, plusieurs réponses sont acceptables si elles sont justifiées, cohérentes avec les définitions et mesurables.
- Les exemples de code sont des squelettes pédagogiques : complétez les tests, la gestion d'erreurs et la configuration avant tout usage réel.
- Aucun exemple ne doit être connecté à une bourse réelle ni utilisé pour envoyer des ordres réels.

## E.1 Repères pour les TP

### TP 1 — Atelier build et DevOps (module 1)

- Un build reproductible fixe les versions du compilateur, de CMake et des dépendances, utilise des options explicites et un répertoire de build propre.
- Le preset Release active `-O2`/`-O3` et `-DNDEBUG` ; le preset ASan/UBSan utilise `-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer`.
- La CI doit échouer sur warnings du projet, tests en échec, sanitizer en erreur et défaut de format ; le benchmark tourne sur un runner dédié avec baseline.
- Un artefact est identifié par commit, version, hash et SBOM ; les secrets ne sont jamais dans le dépôt ni dans les logs.

### TP 2 — Arène et structures compactes (module 2)

- L'arène pré-alloue une zone (par exemple `std::vector<std::byte>` ou `std::unique_ptr<std::byte[]>`) et distribue l'espace par `allocate<T>` avec alignement correct.
- Vérifiez la taille, l'alignement et le débordement (`n > capacity - used`), et ne construisez que des types triviaux ou gérez explicitement la durée de vie (`std::construct_at`/`std::destroy_at`).
- Comparez avec un `std::vector` classique : allocations, localité, temps de mise à jour, taille mémoire ; testez sous ASan/UBSan.
- Une table plate par identifiant ou par prix évite les pointeurs et les allocations par entrée ; mesurez avant de conclure.

### TP 3 — Optimisation et SIMD (module 3)

- Mesurez d'abord la version scalaire, puis les variantes (cache, alignement, préchargement, SIMD) une à une.
- La version AVX2 doit être isolée derrière une détection de support (`__builtin_cpu_supports("avx2")`) et un fallback portable ; ne compilez pas l'instruction sans cible compatible.
- Vérifiez les résultats numériques contre la version scalaire (tolérance adaptée), testez les longueurs non multiples de la largeur SIMD et les cas vides.
- Un `perf stat` avant/après doit montrer l'effet (instructions, branches, cache) ; un gain non reproductible n'est pas un gain.

### TP 4 — Mémoire, caches et NUMA (module 4)

- Comparez accès contigus, accès aléatoires, structures alignées et non alignées sur une charge représentative.
- Vérifiez la topologie avec `lscpu`/`numactl --hardware`, fixez le thread et la mémoire (`numactl --cpunodebind`, `--membind`) et mesurez les accès locaux et distants.
- Pour le false sharing, faites varier l'espacement entre compteurs (8, 16, 64, 128 octets) et observez le temps et les compteurs `perf c2c`.
- Expliquez les résultats par les lignes de cache, le TLB, la bande passante et les défauts de page ; ne vous limitez pas à un seul chiffre.

### TP 5 — Concurrence et SPSC (module 5)

- La file SPSC correcte utilise `tail`/`head` atomiques, un ordre `release` à l'écriture de l'indice et `acquire` à sa lecture, et une Capacite puissance de 2 pour l'indexation masquée.
- Testez avec un producteur et un consommateur, vérifiez l'ordre et l'absence de perte, exécutez sous TSan et avec des charges variables.
- Comparez mutex, SPSC et file MPMC ; mesurez latence de bout en bout, occupation et politique de saturation.
- Ne concluez pas « lock-free = plus rapide » : sur un flux faible ou très chargé, un mutex bien conçu peut suffire.

### TP 6 — Parseur, carnet et risque (module 7)

- Le parseur valide la taille minimale, la longueur déclarée, les types, les plages et l'endianness avant toute lecture ; il ne fait aucune allocation.
- Le carnet traite doublons, gaps et snapshots ; il expose un indicateur de complétude et vérifie les invariants (prix positifs, quantités non négatives, croisement).
- Le portail de risque est une fonction pure sur des limites/état simples, testée pour chaque rejet ; le kill switch bloque les nouveaux ordres mais autorise annulations et réconciliation.
- Le rejeu déterministe comparerait l'état final et les décisions pour le même flux ; le rapport de mesures indique le nombre de messages, p50/p99/max et les limites.

## E.2 Corrigé du QCM de l'examen

| Question | Réponse | Justification courte |
|---:|---|---|
| 1 | B | `emplace_back` construit sur place et évite le temporaire dans le cas typique. |
| 2 | C | `reserve` change la capacité, pas la taille. |
| 3 | D | `std::move` est un cast en rvalue ; il ne déplace rien par lui-même. |
| 4 | C | `unique_ptr` a une propriété exclusive, déplaçable, non copiable. |
| 5 | A | `acquire` synchronise avec un `release` correspondant. |
| 6 | B | L'alignement sur 64 octets sépare les lignes de cache et limite le false sharing. |
| 7 | C | `dTLB-load-misses` compte les échecs de traduction TLB de données. |
| 8 | A | `offsetof` est une constante de compilation qui respecte le layout du compilateur. |
| 9 | D | `std::map` alloue des nœuds et nuit à la localité. |
| 10 | A | Un gap peut rendre le carnet incomplet ou faux. |
| 11 | D | `TCP_NODELAY` désactive Nagle ; plus de petits paquets possibles. |
| 12 | C | Le datagramme peut être tronqué silencieusement. |
| 13 | A | p99.9 sur 500 points est dominé par quelques observations extrêmes. |
| 14 | D | Le générateur en boucle fermée n'émet pas pendant une pause. |
| 15 | B | Les sanitizers instrumentent le binaire et changent les temps/caches. |
| 16 | C | Une configuration doit être validée, bornée et tracée par version/hash. |
| 17 | B | Une file non bornée consomme la mémoire et cache une panne de saturation. |
| 18 | D | Annulations et réconciliation réduisent le risque et rétablissent l'état réel. |
| 19 | A | La reproductibilité rend l'artefact vérifiable et comparable. |
| 20 | B | Formatage, verrous, disque et allocations ajoutent latence et variance. |

## E.3 Questions courtes

### 21. Latence moyenne et queue de latence

La moyenne agrège toutes les observations et peut masquer des pauses rares. En HFT, les moments où le marché bouge sont aussi ceux où le système est le plus sollicité ; un p99 ou p99.9 élevé signifie que 1 % ou 0,1 % des événements subissent un délai important, ce qui peut correspondre à des opportunités perdues ou à des ordres envoyés trop tard. On publie donc la distribution (p50, p99, p99.9, max), le nombre d'échantillons et la charge. La queue est souvent plus importante que la moyenne car elle reflète les pires cas en conditions réelles et les risques de défaillance.

### 22. Acquire/release dans une file SPSC

Le producteur écrit la donnée puis met à jour l'indice `tail` avec `release` ; le consommateur lit `tail` avec `acquire`, ce qui garantit que la donnée est visible avant de la lire. Inversement, le consommateur libère un emplacement avec `release` sur `head` et le producteur lit `head` avec `acquire`. Un exemple correct figure en annexe D.4 : `push` charge `tail` en `relaxed` (seul le producteur l'écrit), vérifie `next == head acquire`, écrit `slots_[t]`, puis publie `tail` en `release` ; `pop` symétrique. Les indices doivent être mis à jour après la donnée et la capacité doit être correctement bornée.

### 23. `std::map` et allocations dans un parseur

Chaque insertion dans `std::map` alloue un nœud, et les pointeurs entre nœuds rendent les accès dépendants et dispersés en mémoire. Dans un parseur de flux, cela ajoute un coût non borné, de la fragmentation et des pics de latence ; de plus, une allocation peut échouer ou prendre un verrou. Alternative : table plate pré-allouée (par exemple open addressing indexée par identifiant ou par prix), buffers et arènes, parseur en lecture seule sur `std::span`, et zéro allocation après démarrage. Justification : accès contigus, coût prévisible, meilleure localité et facilité de mesure.

### 24. Défenses réseaux et dépendances

- Valider toutes les entrées : taille, bornes, types, plages, longueurs internes, cohérence de séquence ; rejeter proprement sans lire hors bornes.
- Fuzzer les parseurs et exécuter ASan/UBSan ; ajouter des tests de messages tronqués, incohérents et aléatoires.
- Verrouiller les dépendances (versions, hashes), vérifier licences et vulnérabilités, générer un SBOM, signer/vérifier les artefacts et limiter les privilèges du processus. Toute combinaison cohérente de ces mesures est acceptée.

### 25. Snapshot et rejeu

Le snapshot donne un état de départ compact à une séquence connue et permet un redémarrage rapide ; le rejeu réapplique les événements après cette séquence pour vérifier la cohérence et compléter les données manquantes. On vérifie en comparant l'état reconstruit par rejeu au snapshot suivant (carnets, positions, ordres, séquences), en testant qu'un même flux produit le même état et en alertant sur toute divergence. Le snapshot seul peut être obsolète ou corrompu ; le rejeu seul peut être long. Les deux se contrôlent mutuellement.

## E.4 Partie 3 — Décodage et validation

### 26. Fonction `parse_update`

```cpp
#include <cstdint>
#include <iostream>
#include <span>

enum class ParseError { Ok, TropCourt, LongueurInvalide, TypeInconnu, ValeurInvalide };

struct Update {
    std::uint32_t seq{0};
    std::uint32_t symbol{0};
    std::int32_t price{0};
    std::uint32_t quantity{0};
};

static std::uint16_t read_u16be(const std::uint8_t* p) {
    return static_cast<std::uint16_t>((static_cast<std::uint16_t>(p[0]) << 8) | p[1]);
}
static std::uint32_t read_u32be(const std::uint8_t* p) {
    return (static_cast<std::uint32_t>(p[0]) << 24) |
           (static_cast<std::uint32_t>(p[1]) << 16) |
           (static_cast<std::uint32_t>(p[2]) << 8) |
           static_cast<std::uint32_t>(p[3]);
}

ParseError parse_update(std::span<const std::uint8_t> bytes, Update& out) {
    if (bytes.size() < 20) return ParseError::TropCourt;
    if (bytes[0] != 1) return ParseError::TypeInconnu;
    if (read_u16be(bytes.data() + 2) != 14) return ParseError::LongueurInvalide;
    out.seq = read_u32be(bytes.data() + 4);
    out.symbol = read_u32be(bytes.data() + 8);
    out.price = static_cast<std::int32_t>(read_u32be(bytes.data() + 12));
    out.quantity = read_u32be(bytes.data() + 16);
    if (out.symbol == 0 || out.price <= 0 || out.quantity == 0) {
        return ParseError::ValeurInvalide;
    }
    return ParseError::Ok;
}

int main() {
    const std::uint8_t ok[20] = {1, 0, 0, 14, 0, 0, 0, 7, 0, 0, 0, 42,
                                 0, 0, 0x27, 0x10, 0, 0, 0, 5};
    Update u{};
    std::cout << static_cast<int>(parse_update(ok, u)) << " " << u.symbol << "\n";
    return 0;
}
```

### 27. Valeurs invalides

- **Type** : différent de 1 → `TypeInconnu` (message non géré).
- **Longueur** : différente de 14 → `LongueurInvalide` (incohérence en-tête/charge).
- **Taille du buffer** : inférieure à 20 → `TropCourt` avant toute lecture.
- **Symbole** : 0 → invalide (identifiant réservé/absent).
- **Prix** : négatif ou nul → invalide (un prix de marché doit être strictement positif ; adapter selon le protocole).
- **Quantité** : nulle → invalide pour une mise à jour de taille ; à adapter selon les messages de suppression.

Justification : ces règles empêchent les accès hors bornes, les divisions ou multiplications absurdes et les mises à jour d'état corrompues. Les bornes doivent être documentées et testées ; un message de suppression peut légitimement avoir une quantité nulle, d'où l'importance de définir le contrat par type.

### 28. Cas de test

1. **Valide** : tableau de 20 octets conforme (type 1, longueur 14, symbole 42, prix 10000, quantité 5) → `Ok`, champs corrects.
2. **Tronqué** : tableau de 19 octets → `TropCourt`, aucune lecture des champs.
3. **Longueur incohérente** : 20 octets avec longueur déclarée 15 → `LongueurInvalide`. On peut ajouter un test type inconnu et un test prix négatif → `TypeInconnu`/`ValeurInvalide`.

## E.5 Partie 4 — Risque et concurrence

### 29. Portail de risque

Un exemple minimal figure au module 7.4 (`check_order`). Points attendus :

- entrées : limites immuables, état de position, quantité, prix, sens, kill switch ;
- rejets : quantité nulle ou > limite, prix <= 0, notionnel > limite, position projetée > limite, kill switch actif ;
- **idempotence** : chaque ordre porte un identifiant unique ; le portail mémorise les identifiants acceptés et ne réserve la position qu'une fois. Un rejeu du même ordre retourne la même décision sans double comptage ;
- **ordres en vol** : la position « projetée » inclut les ordres envoyés non encore exécutés/annulés (réservations). À l'accusé ou à l'annulation, on libère ou matérialise la réservation. Une réconciliation périodique compare ces réservations à l'état de la bourse ;
- **concurrence** : le portail est exécuté par le thread propriétaire de la position, ou protégé par une file/commande ; pas de verrou non borné dans le hot path ;
- **observabilité** : compteurs par motif de rejet, journal borné des décisions, alerte si le kill switch est actif ou si la position dérive.

### 30. Mutex, SPSC, double buffering

| Option | Avantages | Inconvénients |
|---|---|---|
| Mutex | Simple, général, correct facilement | Contention, réveil, priorité inversée, latence variable ; risque de blocage du hot path |
| SPSC lock-free | Producteur/consommateur dédiés, pas de verrou, latence prévisible | Une seule paire, capacité bornée, mémoire order à justifier, politique de saturation à définir |
| Double buffering + publication atomique | Lecture d'un snapshot cohérent sans copie par événement, adapté au partage d'état | Deux buffers et bascule à gérer, cohérence/durée de vie des données, pas adapté à un flux d'événements fin par fin |

Recommandation : **SPSC pour transmettre les événements** entre étages (market data → stratégie → risque), car chaque étage a un propriétaire et le débit est borné ; éventuellement double buffering pour publier un snapshot agrégé (carnet) à un consommateur secondaire. Garanties nécessaires : indices atomiques, `release` à la publication, `acquire` à la lecture, un seul producteur et un seul consommateur, capacité bornée, alignement pour éviter le false sharing, tests TSan et scénarios de saturation. Un mutex peut rester acceptable hors du hot path ou pour des commandes rares.

## E.6 Partie 5 — DevOps, build et diagnostic

### 31. Pipeline CI/CD

Exemple d'organisation :

1. **Qualité** : format, lint, analyse statique (clang-tidy, warnings).
2. **Build Release** : configuration reproductible, compilateur/versions épinglés, artefact temporaire.
3. **Tests** : unitaires, intégration, entrées malformées ; ASan/UBSan et TSan dans des jobs ou matrices séparés ; fuzzing court.
4. **Benchmark** : job dédié sur runner perf, build Release uniquement, baseline versionnée, publication des résultats et gate si régression au-delà du seuil revu.
5. **Sécurité/livraison** : scan dépendances/licences, SBOM, signature, publication de l'artefact avec version/commit/hash.
6. **Déploiement** : staging puis paper/canary, approbation sur environnement protégé, rollback documenté.

Séparer les tests fonctionnels (rapides, bloquants sur chaque PR) du benchmark (long, sensible à l'environnement, runner dédié) évite les faux positifs et garde la CI utile. Les seuils de performance doivent être explicables et révisables via une mise à jour de baseline justifiée.

### 32. Diagnostic d'une dégradation de p99.9

1. **Constater et cadrer** : confirmer la régression sur le même runner/CPU, comparer les commits, vérifier la charge et la fréquence ; mesurer plusieurs runs.
2. **Localiser l'étage** : instrumenter chaque étage (réseau, parseur, carnet, stratégie, risque, exécution) et comparer les distributions avant/après.
3. **Observer le système** : `perf stat`/`perf record`, `perf c2c`, compteurs de migrations, page faults, IRQ, CPU throttling, mémoire/GC éventuel, occupations de files.
4. **Formuler et tester une hypothèse** : par exemple nouvelle allocation dans le hot path, changement de layout/faux partage, branche ou cache miss, contention, configuration ou journalisation ; isoler par bissection.
5. **Corriger et prévenir** : test de non-régression ciblé, benchmark de queue, alerte, revue de code et documentation. Vérifier que p50 reste stable et que la correction améliore bien la queue sans dégrader le débit.

### 33. Build reproductible

Deux pratiques concrètes : épingler l'image/le compilateur et les dépendances avec hashes ; normaliser les chemins et horodatages (`SOURCE_DATE_EPOCH`, flags déterministes) puis comparer les hashes de deux builds dans un environnement identique. On peut aussi isoler le build réseau et archiver la provenance/SBOM. Cela facilite l'incident car on peut reconstruire et vérifier le binaire exact déployé, comparer un artefact suspect à une reconstruction de référence et revenir à une version connue. Limite : la reproductibilité bit-à-bit dépend de l'environnement (compilateur, libc, chemins, horodatage, matériel) et ne garantit ni l'absence de vulnérabilités ni la correction fonctionnelle ; elle repose sur la confiance dans la chaîne de build et la protection des clés de signature.
