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
