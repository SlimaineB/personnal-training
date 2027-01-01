# Les bases de C : premiers pas

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le C reste la langue commune de la basse couche : appels système, sockets, manuscrits binaires, allocation, interaction avec le matériel. Même en C++ moderne, comprendre comment un programme C devient des octets, comment un pointeur désigne une adresse et ce que signifie « comportement indéfini » évite les erreurs les plus coûteuses en latence comme en correction.

## 2. L'intuition

> **À retenir** : en C, la taille des types se fixe explicitement, le layout se vérifie à la compilation, la mémoire a un propriétaire unique et tout cas non défini doit être éliminé avant de parler de performance. Les sanitizers et les warnings ne sont pas des options de confort : ils sont le filet de sécurité du hot path.

## 3. La construction mentale

![Carte du chapitre : Les bases de C : premiers pas](assets/parcours/00-bases-c.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **De la source au processus : les quatre étapes**
- **Types, entiers et conversions : ce que voit la machine**
- **Pointeurs, tableaux, structures et disposition en mémoire**
- **Pile, tas, propriété et comportement indéfini**

## 4. Le mécanisme réel

### De la source au processus : les quatre étapes

Un fichier `.c` n'est pas exécuté directement. Il traverse d'abord le **préprocesseur**, qui inclut les en-têtes, remplace les macros et évalue les conditions `#if` ; puis le **compilateur** traduit le texte en assembleur ; l'**assembleur** produit un fichier objet `.o` contenant du code machine et une table de symboles ; enfin l'**éditeur de liens** résout les symboles entre objets et avec la bibliothèque C pour fabriquer l'exécutable. Une **unité de compilation** est le couple formé par un `.c` et tous les en-têtes qu'il inclut. Un **symbole** est le nom d'une fonction ou d'une variable globale tel que le voit l'éditeur de liens : défini (`T`) dans un objet, ou référencé mais non résolu (`U`) en attendant qu'un autre objet le fournisse.

Le point d'entrée standard est `main`, qui rend un `int` au système d'exploitation : `0` pour le succès, une valeur non nulle pour un échec. Cette convention n'est pas décorative : un script de CI qui lance un binaire de test lit ce code de retour et arrête la chaîne si le programme a échoué. On observe les étapes avec `gcc -E` (préprocesseur seul), `gcc -S` (assembleur), `gcc -c` (objet) puis une commande de liaison ; ces commandes sont l'équivalent d'une chaîne de montage où chaque poste ajoute sa transformation et où le contrôle final vérifie que toutes les pièces sont présentes.

```bash
gcc -std=c17 -Wall -Wextra -E bonjour.c | head
gcc -std=c17 -Wall -Wextra -c bonjour.c -o bonjour.o
gcc bonjour.o -o bonjour
./bonjour; echo $?
```

Un piège fréquent est de croire qu'un fichier qui compile est un fichier correct. La compilation séparée vérifie les déclarations, pas les contrats d'exécution : une signature déclarée dans un en-tête mais définie avec un autre type ailleurs peut produire un comportement imprévisible. D'où la règle : toute unité inclut l'en-tête qu'elle implémente, et les options d'avertissement sont identiques partout.

La **liaison** (`static` au niveau fichier) mérite une attention particulière. Une fonction ou une variable globale `static` n'est visible que dans son unité de compilation : c'est idéal pour un utilitaire privé, mais si vous mettez une fonction `static` dans un en-tête, chaque fichier qui l'inclut en obtient une copie privée. À l'inverse, définir une variable globale dans un en-tête sans `extern` produit un symbole dans chaque unité et une erreur `multiple definition` à l'édition de liens ; la convention C est de déclarer `extern int compteur;` dans l'en-tête et de définir `int compteur = 0;` dans un seul `.c`. En C++, `inline` autorise une définition dans un en-tête sans conflit, et `extern "C"` désactive le *name mangling* pour exposer une interface C. `nm -C` montre les symboles définis (`T`) et non résolus (`U`) d'un objet : c'est l'outil de diagnostic quand la liaison échoue.

### Types, entiers et conversions : ce que voit la machine

Les types de base du C (`char`, `short`, `int`, `long`, `float`, `double`) ont des tailles qui dépendent de la plateforme. Dès que la taille ou la plage compte (prix en centimes, identifiants, numéros de séquence, horodatage) on utilise les types de largeur fixe de `<stdint.h>` : `int32_t`, `uint32_t`, `int64_t`, `uint64_t`. Un entier non signé de N bits obéit à l'arithmétique modulo `2^N` : `UINT32_MAX + 1` revient à zéro sans comportement indéfini. Un entier signé est représenté en pratique en complément à deux sur x86-64 (`-1` s'écrit `0xFFFFFFFF` sur 32 bits), mais son débordement, lui, est **indéfini** : le compilateur est autorisé à supposer qu'il ne se produit jamais.

Les opérateurs bitwise (`&`, `|`, `^`, `~`, `<<`, `>>`) servent à découper les messages binaires, composer des masques et calculer des alignements. Deux règles évitent les surprises : travailler sur des types non signés pour les décalages, et convertir explicitement avant les décalages ou les multiplications pour que le calcul se fasse dans la bonne largeur. Par exemple, lire quatre octets big-endian consiste à placer le premier octet en poids fort, puis à décaler et combiner ; si l'on oublie de promouvoir un `uint8_t` vers `uint32_t`, le décalage peut se faire sur un type trop étroit.

```text
uint8_t p[4] = {0x00, 0x01, 0xE2, 0x40};
valeur big-endian = 0x0001E240 = 123456
```

Les **promotions entières** transforment `char`, `short` ou `uint8_t` en `int` avant une opération arithmétique ; les **conversions usuelles** alignent ensuite les types selon le plus large ou le non signé. C'est la source de bugs silencieux : `uint32_t a = 1; uint32_t b = a - 2;` donne `0xFFFFFFFF` et non `-1` ; comparer `int x = -1` avec `unsigned u = 1` convertit `x` en très grand nombre, faussant `x < u`. De même, la division entière tronque vers zéro et le reste garde le signe du dividende (`-7 / 2 == -3`, `-7 % 2 == -1`). Pour de l'argent, on reste en entiers de centimes et on documente les arrondis ; on active `-Wconversion` et `-Wsign-compare`.

| Situation | Comportement | Réflexe |
|---|---|---|
| Débordement non signé | modulo `2^N`, défini | utiliser pour masques et hachages |
| Débordement signé | indéfini | convertir en 64 bits avant de multiplier |
| Comparaison signé/non signé | conversion vers non signé | typer explicitement, activer les warnings |
| Décalage d'un signé | indéfini | décaler des types non signés |
| `printf` avec mauvais format | indéfini | caster vers le type attendu par le spécificateur |

Définir tôt les unités du domaine (centimes, nanosecondes, quantités entières) évite de mélanger des flottants et des entiers dans les calculs critiques. Un `double` peut sembler commode pour un prix, mais il ne représente pas exactement `0,10` et rend les tests d'égalité fragiles.

### Pointeurs, tableaux, structures et disposition en mémoire

Un **pointeur** contient une adresse ; `&x` prend l'adresse d'un objet, `*p` lit ou écrit l'objet pointé. Un tableau passé à une fonction se convertit en pointeur vers son premier élément : la taille disparaît de la signature, d'où l'intérêt de la transmettre séparément et de préférer `size_t` pour les indices. Un pointeur non initialisé, nul déréférencé, ou utilisé après libération constitue un comportement indéfini. Les **pointeurs de fonction** (`int (*f)(int, int)`) permettent les callbacks et les tables de dispatch ; leur syntaxe se lit de l'intérieur vers l'extérieur, et un `typedef` rend la signature lisible.

Une `struct` regroupe des champs, mais le compilateur insère du **padding** pour que chaque champ soit aligné sur une puissance de deux : un `uint64_t` sur 8 octets, un `uint32_t` sur 4, un `uint8_t` sur 1, et la taille totale doit être un multiple de l'alignement maximal. L'ordre des champs change donc la taille réelle. Dans l'exemple pédagogique d'un ordre contenant identifiant 64 bits, instrument 32 bits, quantité 32 bits, prix 64 bits et côté, le layout bien ordonné tient en 32 octets, tandis qu'un petit champ placé avant un grand crée des trous. `offsetof(Type, champ)` donne le décalage d'un champ, `sizeof` la taille, et `_Static_assert` (C11) ou `static_assert` (C++) figent le contrat à la compilation.

```text
struct { uint8_t side; uint64_t id; uint8_t venue; uint32_t qty; } -> 24 octets
struct { uint64_t id; uint32_t qty; uint8_t side; uint8_t venue; } -> 16 octets
```

Cette différence de 8 octets par élément peut sembler anecdotique ; sur un million d'ordres, elle représente 8 Mo et des lignes de cache supplémentaires. Le layout n'est pas un détail d'esthétique : c'est une décision de performance et, pour les formats réseau, un contrat binaire qu'il faut documenter, vérifier et ne jamais supposer identique à celui d'une structure C. Le lien suivant détaille pointeurs, tableaux et structures.

### Pile, tas, propriété et comportement indéfini

La **pile** (*stack*) stocke les variables locales et les arguments ; son allocation est quasi gratuite (un déplacement de pointeur), mais sa taille est limitée (souvent 8 Mo par thread sous Linux) et un grand tableau local peut provoquer un débordement de pile. Le **tas** (*heap*) est la mémoire dynamique : `malloc` réserve un bloc, `calloc` le zéro-initialise, `realloc` redimensionne (et peut déplacer), `free` libère. Chaque allocation doit avoir un **propriétaire** clair et un unique chemin de libération, y compris en cas d'erreur. Trois fautes classiques structurent la revue de code : la **fuite** (bloc jamais libéré), l'**usage après libération** (*use-after-free*) et le **double free**.

L'allocateur du tas n'est pas gratuit : il gère des listes, parfois des verrous et des appels système (`brk`, `mmap`). Dans un moteur HFT, `malloc` est banni du chemin critique non par dogme mais parce qu'il introduit une latence non bornée, des défauts de page et une fragmentation. On réserve au démarrage des arènes et des pools, puis on découpe sans appeler l'allocateur. Le chapitre 5 revient sur ces techniques ; retenez ici que la durée de vie et la propriété se décident avant d'écrire la première ligne.

Le **comportement indéfini** (UB, *undefined behavior*) regroupe les cas que le standard ne définit pas : débordement signé, accès hors bornes, déréférencement d'un pointeur nul ou libéré, lecture d'une variable non initialisée, violation de l'*aliasing* strict, mauvais format `printf`, data race. Le compilateur peut alors optimiser en supposant que ces cas n'arrivent jamais : un programme « qui marche » en `-O0` peut changer de comportement en `-O3`. La parade est méthodique : compiler avec `-Wall -Wextra -Werror`, initialiser les variables et les structures, vérifier les tailles et les retours, utiliser les sanitizers en test (`-fsanitize=address,undefined`), préférer les API bornées (`snprintf`, `memcpy` avec taille vérifiée) et tester les limites : taille nulle, doublon, saturation, entrée tronquée.

Un exemple concret : `int prix = 15000; ajouter_cents(&prix, 25);` modifie la variable de l'appelant via l'adresse, et le résultat vaut `15025`. Si `ajouter_cents` oublie de vérifier `prix == NULL`, un appel depuis une entrée invalide ou une allocation échouée plante. Le C ne vous protège pas ; il vous donne le contrôle, à condition de le prendre sérieusement. Le langage ne gère pas non plus la mémoire automatiquement : `free` après `printf` est une obligation, pas une option, et relire le pointeur après `free` est une faute.

## 5. L'application

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Reformulez le problème traité par ce chapitre en trois phrases.
2. Donnez un exemple chiffré qui montre le mécanisme principal.
3. Citez deux pièges ou limites et la manière de les vérifier.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce chapitre est un préliminaire pour découvrir le langage C sans supposer d'expérience préalable. Il couvre ce qu'il faut pour lire et écrire du C sûr, compiler un programme, comprendre les pointeurs, la représentation mémoire et l'allocation dynamique, et éviter les comportements indéfinis qui ruinent les benchmarks HFT. Les exemples sont compilables avec `gcc -std=c17 -Wall -Wextra`. Si une syntaxe vous bloque, gardez ouvert le chapitre **Lire du code C/C++ : méthode et syntaxe** : il explique les mêmes constructions avec une méthode de lecture en 7 étapes.

**Prérequis et vocabulaire.** Aucune expérience de C n'est nécessaire, mais il faut savoir ouvrir un terminal, lancer `gcc` et lire un message d'erreur. Vocabulaire utilisé dès ce chapitre : *unité de compilation* (un fichier `.c` et ses `#include`), *symbole* (nom de fonction ou de variable vu par l'éditeur de liens), *pile* (mémoire rapide et limitée des variables locales), *tas* (mémoire dynamique allouée avec `malloc`), *pointeur* (adresse d'un objet), *comportement indéfini* (cas que le langage ne définit pas et que le compilateur peut optimiser arbitrairement), *liaison* (étape qui résout les symboles entre fichiers objets).

## C.1 Comment C s'exécute

Un fichier `.c` passe par quatre étapes : préprocesseur (inclusion des en-têtes, macros), compilation en assembleur, assemblage en fichier objet `.o`, puis édition de liens avec la bibliothèque C pour produire un exécutable. Le point d'entrée standard est `main`, qui retourne un entier au système d'exploitation : `0` pour succès, une valeur non nulle pour erreur.

```c
#include <stdio.h>

int main(void) {
    puts("Bonjour, C");
    return 0;
}
```

**Lecture pas à pas.** `#include <stdio.h>` est une directive du préprocesseur : elle copie les déclarations de la bibliothèque d'entrées/sorties standard (`printf`, `puts`, `fopen`, etc.) avant la compilation. `int main(void)` est la définition de la fonction d'entrée ; `(void)` signifie explicitement « aucun paramètre ». `puts("Bonjour, C");` appelle une fonction qui écrit une chaîne suivie d'un saut de ligne sur `stdout`. `return 0;` rend le code de succès au système. Le `;` termine l'instruction ; les accolades délimitent le corps de la fonction. Le préprocesseur peut être observé avec `gcc -std=c17 -E bonjour.c` : on y voit le contenu de `<stdio.h>` remplacé avant compilation, puis le compilateur produit `bonjour.o` et l'éditeur de liens l'assemble avec la bibliothèque C.

**Résultat attendu.** À l'exécution, le programme affiche :

```text
Bonjour, C
```

Le code de sortie vaut `0` : on peut le vérifier avec `./bonjour; echo $?`. Si `main` rendait `1`, le shell afficherait `1` et un script d'orchestration pourrait détecter l'échec.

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

**Lecture pas à pas.** `int32_t` et `uint64_t` sont des alias de types entiers de largeur fixe définis par `<stdint.h>` : 32 bits signés et 64 bits non signés. `quantite * (int64_t)prix_unitaire_cents` convertit d'abord le prix en signé 64 bits pour que la multiplication ne déborde pas sur 32 bits ; le résultat est ensuite converti en `double` par `(double)`, puis divisé par `100.0` (un flottant) pour obtenir `4.5`. `const char *symbole = "AAPL";` déclare un pointeur modifiable vers des caractères constants : on peut changer le pointeur, pas le texte pointé. Dans `printf`, chaque `%` consomme l'argument suivant : `%s` une chaîne, `%d` un `int`, `%llu` un `unsigned long long` (d'où le cast `(unsigned long long)` car `uint64_t` peut être un `unsigned long` selon la plateforme), `%.2f` un `double` avec deux décimales. Ne pas fournir le bon type à `printf` est un comportement indéfini.

**Résultat attendu.**

```text
AAPL: 3 x 150 centimes = 4.50
```

Attention aux conversions : `int` peut déborder, la division d'entiers tronque, et comparer un entier signé à un `size_t` non signé peut inverser la condition. Préférez les types de largeur fixe et des conversions explicites.

### Représentation mémoire des entiers et opérations bitwise

Un entier non signé de `N` bits est stocké en binaire et ses opérations arithmétiques se font modulo `2^N` : `UINT32_MAX + 1u` revient à `0` sans comportement indéfini. Un entier signé utilise en pratique le complément à deux sur x86-64 : `-1` en `int32_t` a pour motif binaire `0xFFFFFFFF`. En revanche, le débordement d'un entier signé est un comportement indéfini : `INT32_MAX + 1` ne doit jamais être écrit.

Les opérateurs bitwise travaillent sur les bits du motif : `&` (et), `|` (ou), `^` (ou exclusif), `~` (complément), `<<` et `>>` (décalages). En HFT, ils servent à extraire des champs d'un message binaire, composer une adresse ou un identifiant, calculer un alignement ou un masque. Pour les décalages et les masques, utilisez des types **non signés** : décaler un signé ou décaler d'au moins la largeur du type est indéfini. `byte & 0xFFu` garde l'octet bas ; `(v >> 8) & 0xFFu` extrait l'octet suivant ; `(x + 7u) & ~7u` arrondit `x` au multiple de 8 supérieur.

```c
#include <stdint.h>
#include <stdio.h>

int main(void) {
    uint32_t v = 0x12345678u;
    uint8_t octet_bas = (uint8_t)(v & 0xFFu);
    uint8_t octet_suivant = (uint8_t)((v >> 8) & 0xFFu);
    uint32_t recompose = ((uint32_t)octet_suivant << 8) | octet_bas;
    int32_t negatif = -1;
    printf("bas=%u suivant=%u recompose=0x%08lX negatif=0x%08lX\n",
           (unsigned)octet_bas, (unsigned)octet_suivant,
           (unsigned long)recompose, (unsigned long)(uint32_t)negatif);
    return 0;
}
```

**Lecture pas à pas.** `0x12345678u` est un littéral hexadécimal non signé : l'octet de poids fort est `0x12`, le plus faible `0x78`. `v & 0xFFu` masque tous les bits sauf les 8 derniers, puis le cast `(uint8_t)` indique que l'on garde volontairement un octet. `(v >> 8) & 0xFFu` décale de 8 bits vers la droite pour amener `0x56` en position basse. `((uint32_t)octet_suivant << 8) | octet_bas` remet les deux octets bout à bout : `0x5678`. Enfin, `(uint32_t)negatif` réinterprète le motif de `-1` en non signé et `%08lX` demande un affichage hexadécimal largeur 8 complété par des zéros. Le cast `(unsigned long)` est nécessaire car `%X` attend un `unsigned int` ou un `unsigned long` assorti au spécificateur ; ici `lX` attend `unsigned long`.

**Résultat attendu.**

```text
bas=120 suivant=86 recompose=0x00005678 negatif=0xFFFFFFFF
```

### Promotions, conversions usuelles et types de retour

En C, une expression combine souvent des types différents et le compilateur applique les **promotions entières** (un `char`, `short` ou `uint8_t` est promu en `int` dans une opération arithmétique) puis les **conversions usuelles** (le type le plus large ou le non signé impose le type du résultat). Quelques conséquences pratiques à lire dans le code :

- `uint32_t a = 1; uint32_t b = a - 2;` donne `0xFFFFFFFF` (arithmétique non signée modulo `2^32`), pas `-1`.
- `int x = -1; unsigned u = 1;` : dans `x < u`, `x` est converti en `unsigned`, devient un très grand nombre, et la comparaison peut être fausse contre toute intuition. Activez `-Wsign-compare` (inclus dans `-Wextra`) et rendez les types explicites.
- La division de deux entiers tronque vers zéro (`-7 / 2 == -3`), et `%` garde le signe du dividende (`-7 % 2 == -1`). Pour un calcul monétaire, restez en entiers de centimes et documentez les arrondis.
- Une conversion d'un type plus large vers un type plus étroit tronque les bits de poids fort ; un dépassement d'entier **signé** est un comportement indéfini, contrairement au non signé.
- `sizeof` rend un `size_t` (non signé), `ptrdiff_t` (dans `<stddef.h>`) sert à la différence de deux pointeurs, et `ssize_t` (POSIX, dans `<sys/types.h>`) sert aux tailles pouvant valoir `-1` (retour de `read`/`write`).

Une fonction C rend une valeur par `return`, ou `void` si elle ne rend rien. Le type de retour fait partie du contrat : `int` pour un code d'erreur conventionnel (`0` succès, non nul échec), un pointeur pour un objet ou `NULL` en échec, `ssize_t` pour un nombre d'octets pouvant être négatif. Ne mélangez pas silencieusement ces conventions : appelez `if (ret < 0)` pour une erreur système et `if (ret == NULL)` pour une allocation ou une ouverture, et vérifiez toujours avant de déréférencer ou de convertir.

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

**Lecture pas à pas.** `int ordres[] = {...}` définit un tableau de 6 entiers ; le compilateur déduit la taille `6`. La condition du `for` calcule `sizeof(ordres) / sizeof(ordres[0])`, soit `24 / 4 = 6` ici : c'est le nombre d'éléments, pas d'octets. `size_t i` est un entier non signé adapté aux tailles et aux indices ; `i < 6` évite toute comparaison signé/non signé. `++i` incrémente avant la fin de l'itération (même effet que `i++` dans un `for` classique). Pour chaque élément, `if (ordres[i] == 0) continue;` saute le reste du corps et passe à l'itération suivante. `if (ordres[i] > 10)` affiche les éléments strictement supérieurs à 10. Enfin, `total += ordres[i]` ajoute les éléments non nuls. Le `printf` final affiche le total.

**Résultat attendu.**

```text
ordre volumineux: 12
total=31
```

Le calcul est `12 + 7 + 3 + 9 = 31`. En lecture, repérez les `continue` et `break` : ils changent le flux sans parenthèses visibles et sont une source fréquente d'erreur logique.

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

**Lecture pas à pas.** `static size_t longueur(const char *s)` définit une fonction visible seulement dans ce fichier ; elle prend un pointeur vers un caractère et rend un `size_t`. `s ? strlen(s) : 0` utilise le ternaire : si `s` n'est pas nul, on appelle `strlen`, sinon on rend `0`. `static void afficher(...)` ne rend rien (`void`). `char tampon[64];` réserve 64 octets sur la pile ; le contenu n'est pas initialisé, mais `snprintf` écrira au plus 63 caractères plus le `'\0'`. `snprintf` reçoit la taille du tampon, un format et les arguments : `"%s=%d.%02d"` écrit le nom, un entier, puis un point et **deux** chiffres (`%02d` complète avec un zéro si nécessaire). `prix_cents / 100` donne la partie entière et `% 100` le reste : `15025` devient `150.25`. Le retour `n` est le nombre de caractères **qui auraient été écrits** : s'il est négatif ou supérieur ou égal à 64, le résultat a été tronqué et on refuse de l'utiliser. `longueur(tampon)` rend `11`.

**Résultat attendu.**

```text
AAPL=150.25 (longueur=11)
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

**Lecture pas à pas.** `typedef enum { ... } Side;` crée un type énuméré `Side` dont les valeurs sont des constantes entières (`SIDE_BUY` vaut 0, `SIDE_SELL` vaut 1). `typedef struct { ... } Order;` déclare une structure et son alias `Order` ; les champs sont lus en mémoire dans l'ordre de déclaration, avec du **padding** inséré par le compilateur pour respecter l'alignement. Ici `id` occupe les offsets 0 à 7, `symbol_id` 8 à 11, `quantity` 12 à 15, `price_cents` 16 à 23, `side` 24 à 27 (un `enum` a généralement la taille d'un `int`), puis 4 octets de padding final pour que `sizeof(Order)` soit un multiple de l'alignement de 8 : la taille totale est 32 octets. L'initialisation `{ .id = ..., .quantity = ... }` est une initialisation désignée C99 : seuls les champs nommés sont écrits, les autres sont mis à zéro. `o.id` accède au champ ; `o.side` est converti en `int` pour `%d` et `o.id` en `unsigned long long` pour `%llu`.

**Résultat attendu.**

```text
taille=32 id=1001 qty=200 prix=15025 cote=0
```

Les champs peuvent être réordonnés pour réduire le padding : placez les plus gros alignements d'abord. Vérifiez avec `sizeof` et `offsetof` plutôt que de supposer.

### Alignement, padding et `offsetof`

Chaque type a un **alignement** (souvent égal à sa taille pour les entiers) : l'adresse d'un objet de ce type doit être un multiple de cet alignement. Le compilateur insère donc des octets inutilisés (padding) entre les champs et après le dernier pour que chaque champ et le tableau d'objets respectent cette règle. Sur x86-64, un `uint64_t` est aligné sur 8 octets, un `uint32_t` sur 4, un `uint8_t` sur 1. Mettre un petit champ avant un grand force un trou ; regrouper les grands champs puis les petits réduit la taille. Pour un tableau de millions d'ordres, un gain de 8 octets par élément économise 8 Mo et des lignes de cache.

`offsetof(Type, champ)` (dans `<stddef.h>`) donne le décalage en octets du champ depuis le début de la structure. Utilisez-le avec `sizeof` et des assertions de compilation (`_Static_assert` en C11) pour figer un layout binaire. Ne supposez jamais qu'une structure C correspond directement à un paquet réseau sans vérifier l'alignement, l'endianness et le padding.

```c
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

struct Mauvais {
    uint8_t side;
    uint64_t id;
    uint8_t venue;
    uint32_t qty;
};

struct Bon {
    uint64_t id;
    uint32_t qty;
    uint8_t side;
    uint8_t venue;
};

int main(void) {
    printf("Mauvais=%zu Bon=%zu offset_id=%zu offset_qty=%zu\n",
           sizeof(struct Mauvais), sizeof(struct Bon),
           offsetof(struct Bon, id), offsetof(struct Bon, qty));
    return 0;
}
```

**Lecture pas à pas.** Dans `struct Mauvais`, `side` occupe l'offset 0 puis 7 octets de padding avant `id` aligné sur 8 (offset 8) ; `venue` est à l'offset 16, puis 3 octets de padding avant `qty` aligné sur 4 (offset 20) ; la structure est complétée à 24 pour être alignée sur 8. Dans `struct Bon`, `id` est à 0, `qty` à 8, `side` à 12, `venue` à 13, et 2 octets de padding final donnent 16 octets. `offsetof` confirme les positions : `id` à 0 et `qty` à 8.

**Résultat attendu.**

```text
Mauvais=24 Bon=16 offset_id=0 offset_qty=8
```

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

**Lecture pas à pas.** `int *prix` dans la signature signifie que la fonction reçoit une **adresse d'entier** ; le `*` fait partie du type du paramètre. `if (prix == NULL)` vérifie que le pointeur n'est pas nul avant de le déréférencer : un pointeur nul vient souvent d'une allocation échouée ou d'une entrée invalide. `*prix += delta;` lit l'entier à l'adresse contenue dans `prix`, ajoute `delta`, puis réécrit le résultat au même endroit. Dans `main`, `int prix = 15000;` place un entier sur la pile ; `&prix` prend son adresse ; l'appel modifie donc directement la variable de `main`. `printf` lit ensuite `prix`, qui vaut `15025`.

**Résultat attendu.**

```text
prix=15025
```

En C, les tableaux sont souvent parcourus par pointeur ; c'est idiomatique mais source d'erreurs de borne. Préférez `size_t` pour les indices et ne mélangez pas `int` et `size_t` dans les comparaisons.

### Pointeurs de fonction et callbacks

Un **pointeur de fonction** stocke l'adresse d'une fonction et permet de l'appeler indirectement. La syntaxe se lit de l'intérieur vers l'extérieur : `int (*f)(int, int)` signifie « `f` est un pointeur vers une fonction prenant deux `int` et rendant un `int` ». Les parenthèses autour de `*f` sont obligatoires, sinon `int *f(int, int)` déclare une fonction qui rend un `int *`. Un `typedef` rend la signature lisible : `typedef int (*Comparateur)(int, int);`. Les callbacks servent aux tables de dispatch, aux comparateurs de tri (`qsort`), aux interfaces d'événements et aux politiques configurables ; en HFT, un appel indirect peut empêcher l'inlining, mais il est parfois préférable à un `switch` géant.

```c
#include <stdio.h>

typedef int (*Comparateur)(int, int);

static int maximum(int a, int b) { return a > b ? a : b; }
static int minimum(int a, int b) { return a < b ? a : b; }

static void appliquer(Comparateur f, int a, int b) {
    printf("%d\n", f(a, b));
}

int main(void) {
    Comparateur f = maximum;
    printf("%d\n", f(3, 7));
    f = minimum;
    appliquer(f, 3, 7);
    return 0;
}
```

**Lecture pas à pas.** `Comparateur` est un alias de type pointeur de fonction. `static int maximum(...)` définit une fonction à liaison interne ; son nom, utilisé sans parenthèses, se convertit en adresse de la fonction. `Comparateur f = maximum;` stocke cette adresse. `f(3, 7)` appelle la fonction pointée ; c'est équivalent à `(*f)(3, 7)`. `f = minimum;` change la cible du pointeur. `appliquer(f, 3, 7)` passe le pointeur comme argument et l'appelle dans son corps. Il n'y a pas de vérification que `f` est non nul ici : en production, testez `if (f != NULL)` avant l'appel.

**Résultat attendu.**

```text
7
3
```

### Qualificatifs, pointeurs de pointeurs et arithmétique de pointeurs

Lisez `const` de droite à gauche : `const int *p` (ou `int const *p`) est un pointeur **modifiable** vers un entier constant (on peut changer `p`, pas `*p`) ; `int *const p` est un pointeur **constant** vers un entier modifiable (on ne peut pas changer `p`, on peut écrire `*p`) ; `const int *const p` interdit les deux. `volatile` dit au compilateur que la valeur peut changer hors du flot visible (registre matériel, mémoire partagée avec un signal) et l'empêche d'optimiser les accès ; ce n'est **pas** une primitive d'atomicité ni de synchronisation entre threads. `restrict` (C99, ou `__restrict` en C++/extension) sur un pointeur promet qu'aucun autre pointeur n'accède à la même zone pendant la portée : le compilateur peut alors vectoriser, mais violer la promesse est un comportement indéfini.

Un `T **pp` est l'adresse d'un pointeur : il sert quand une fonction doit modifier le pointeur de l'appelant (par exemple un `malloc` qui rend un `void **` ou une fonction qui avance dans une liste). La règle de lecture : compter les `*` et vérifier qui possède quoi ; chaque déréférencement doit correspondre à un objet valide. L'arithmétique de pointeur `p + n` avance de `n` **éléments** de type `T` (soit `n * sizeof(T)` octets), `p - q` rend la distance en éléments entre deux pointeurs du même tableau, et `p[i]` équivaut à `*(p + i)`. Un pointeur à un élément après la fin (`p + n`) est valide comme adresse mais ne doit pas être déréférencé ; comparer deux pointeurs qui ne désignent pas le même tableau n'a pas de sens défini. Préférez `size_t` pour les indices et bornes, et évitez `int` pour `sizeof` ou une taille de buffer.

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

**Lecture pas à pas.** `size_t n = 4;` fixe le nombre d'éléments. `calloc(n, sizeof(*prix))` demande au tas `n` blocs de la taille d'un élément pointé (`sizeof(*prix)` vaut `sizeof(uint64_t)`, soit 8), et **zéro-initialise** la zone ; le résultat est de type `void *` converti implicitement en `uint64_t *`. `if (prix == NULL)` gère l'échec d'allocation : `fprintf(stderr, ...)` écrit sur la sortie d'erreur et `return 1` signale l'échec. La première boucle écrit `prix[i] = 10000 + i * 25`, soit `10000, 10025, 10050, 10075`. La seconde additionne ces quatre valeurs dans `somme` (`uint64_t`, pour éviter le débordement). `printf` utilise `%llu` avec un cast explicite. `free(prix);` rend la zone au tas ; après ce point, `prix` ne doit plus être lu ni libéré une seconde fois.

**Résultat attendu.**

```text
somme=40150
```

Sur le chemin critique d'un moteur HFT, `malloc` est généralement banni : il peut prendre un verrou, provoquer un défaut de page ou échouer à un moment critique. Les modules 2 et 4 remplacent les allocations dynamiques par des arènes et des pools pré-alloués.

### Pile, tas et propriété d'une allocation

La **pile** (*stack*) contient les variables locales et les arguments ; son allocation est un simple déplacement de pointeur d'une instruction, mais sa taille est limitée (souvent 8 Mo par thread sous Linux). Un grand tableau local `char buf[10 * 1024 * 1024];` peut donc provoquer un débordement de pile (`SIGSEGV`). Le **tas** (*heap*) est la mémoire dynamique : sa taille est grande, mais `malloc`/`calloc`/`realloc`/`free` passent par un allocateur qui gère des listes, des verrous et parfois des appels système (`brk`, `mmap`). Une allocation non libérée est une **fuite** ; une libération suivie d'un accès est un **use-after-free** ; libérer deux fois est un **double free**.

Chaque allocation doit avoir un propriétaire unique et un chemin de libération unique, y compris en cas d'erreur. En C, ce contrat est dans la documentation et la revue de code ; en C++, RAII et les pointeurs intelligents l'expriment dans le type. Pour les buffers chauds, la pile convient aux petits objets de durée de vie courte, une arène pré-allouée convient aux buffers de session, et le tas standard doit être réservé au démarrage.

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

**Lecture pas à pas.** `fopen(chemin, "w")` ouvre (ou tronque) un fichier en écriture et rend un `FILE *`, ou `NULL` en cas d'échec ; `perror("fopen écriture")` affiche le message système correspondant à `errno`. `fprintf(out, "symbol=AAPL\nprice_cents=15025\n")` écrit deux lignes formatées ; un retour négatif signale une erreur, et il faut alors fermer `out` avant de sortir pour ne pas fuir le descripteur. `fclose(out)` vide les tampons internes et vérifie l'écriture effective : un échec ici peut signifier un disque plein. En lecture, `fopen(chemin, "r")` échoue si le fichier n'existe pas. `char ligne[128]` est un tampon sur la pile. `while (fgets(ligne, sizeof(ligne), in) != NULL)` lit au plus 127 caractères ou jusqu'au saut de ligne inclus ; `fgets` rend `NULL` à la fin du fichier ou en cas d'erreur. `strcspn(ligne, "\n")` retourne l'indice du premier `'\n'` ou la longueur s'il n'y en a pas ; écrire `'\0'` à cet indice supprime le saut de ligne. `puts(ligne)` réaffiche la ligne avec un saut de ligne. `fclose(in)` ferme la lecture.

**Résultat attendu.**

```text
symbol=AAPL
price_cents=15025
```

### Appels système POSIX : `open`, `read`, `write`, `close`

Un **appel système** est une fonction de la bibliothèque C qui demande au noyau une opération protégée (ouvrir un fichier, lire, écrire, créer un socket). La convention POSIX est stable : la fonction rend un **descripteur** (un petit entier non négatif) ou `-1` en cas d'erreur, et positionne `errno` (déclaré dans `<errno.h>`) avec un code d'erreur consultable par `perror` ou `strerror`. Un descripteur de fichier est une ressource du processus : il doit être fermé par `close` sur tous les chemins, sinon il fuit jusqu'à épuisement de la table des descripteurs.

Les opérations ne sont pas garanties « tout ou rien » : `read` sur un fichier ou un socket peut rendre **moins** que demandé, `write` peut écrire partiellement, et un appel bloquant peut être interrompu par un signal avec `EINTR`. Un code robuste boucle jusqu'à avoir transféré le nombre voulu ou avoir détecté une erreur réelle. Les options d'ouverture sont des drapeaux combinés par `|` : `O_CREAT | O_WRONLY | O_TRUNC`, avec un mode (par exemple `0644`) requis quand `O_CREAT` est présent. Pour écrire du C portable avec les déclarations POSIX sous `-std=c17`, définissez `_POSIX_C_SOURCE 200809L` avant les `#include`.

```c
#define _POSIX_C_SOURCE 200809L
#include <fcntl.h>
#include <stdio.h>
#include <unistd.h>

int main(void) {
    const char *chemin = "/tmp/cpp_hft_syscall.txt";
    int fd = open(chemin, O_CREAT | O_WRONLY | O_TRUNC, 0644);
    if (fd < 0) {
        perror("open");
        return 1;
    }
    const char msg[] = "AAPL 15025\n";
    const ssize_t taille = (ssize_t)(sizeof(msg) - 1);
    ssize_t ecrit = write(fd, msg, (size_t)taille);
    if (ecrit != taille) {
        perror("write");
        close(fd);
        return 1;
    }
    if (close(fd) != 0) {
        perror("close");
        return 1;
    }

    fd = open(chemin, O_RDONLY);
    if (fd < 0) {
        perror("open lecture");
        return 1;
    }
    char buf[64];
    ssize_t lu = read(fd, buf, sizeof(buf) - 1);
    if (lu < 0) {
        perror("read");
        close(fd);
        return 1;
    }
    buf[lu] = '\0';
    printf("relu=%s", buf);
    close(fd);
    return 0;
}
```

**Lecture pas à pas.** `_POSIX_C_SOURCE 200809L` active les déclarations POSIX.1-2008 sous `-std=c17`. `open` rend un `int` : `fd`. Les drapeaux `O_CREAT | O_WRONLY | O_TRUNC` créent le fichier s'il n'existe pas, l'ouvrent en écriture seule et le vident s'il existait ; `0644` est le mode (propriétaire lecture/écriture, groupe et autres lecture). `sizeof(msg) - 1` exclut le `'\0'` final de la chaîne ; `ssize_t` est le type signé adapté à un nombre d'octets ou `-1`. `write` rend le nombre d'octets écrits ; ici on vérifie qu'il vaut exactement la taille voulue et que `close` réussit. La seconde ouverture passe en lecture seule `O_RDONLY`. `read(fd, buf, sizeof(buf) - 1)` lit au plus 63 octets et rend le nombre lu ; on place un `'\0'` à `buf[lu]` pour transformer le contenu en chaîne C avant `printf`. `close(fd)` est appelé aussi sur les chemins d'erreur.

**Résultat attendu.**

```text
relu=AAPL 15025
```

Attention : `sizeof(buf) - 1` laisse la place au terminateur, mais si le fichier était plus grand que 63 octets, `read` ne lirait qu'un morceau ; un vrai lecteur boucle jusqu'à `read` rende `0` (fin de fichier) ou gère le tampon partiel. De même, `write` peut écrire partiellement sur un socket ; le code de production boucle sur le reste.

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

```c
/* main.c — utilisation */
#include <stdio.h>
#include "order.h"

int main(void) {
    printf("%lld\n", (long long)notionnel_cents(200, 15025));
    return 0;
}
```

```text
gcc -std=c17 -Wall -Wextra -O2 -c order.c -o order.o
gcc -std=c17 -Wall -Wextra -O2 -c main.c -o main.o
gcc order.o main.o -o app
./app
```

**Lecture pas à pas.** `order.h` est un en-tête : il ne **définit** pas la fonction, il la **déclare** seulement. La garde `#ifndef ORDER_H / #define ORDER_H ... #endif` évite que le contenu soit traité deux fois si l'en-tête est inclus ailleurs (par exemple depuis un autre en-tête). `order.c` inclut `order.h` pour que le compilateur vérifie que la définition correspond bien à la déclaration ; il définit `notionnel_cents` et calcule en 64 bits signé car `(int64_t)quantite` convertit avant la multiplication. `main.c` inclut aussi `order.h` : le compilateur connaît le prototype et peut vérifier les types d'arguments et de retour lors de l'appel. La commande `-c` compile chaque `.c` en un objet `.o` **sans** chercher les fonctions des autres fichiers. La commande `gcc order.o main.o -o app` lance l'éditeur de liens, qui résout le symbole `notionnel_cents` défini dans `order.o` et référencé dans `main.o`, puis ajoute la bibliothèque C (pour `printf`). À l'exécution, `200 * 15025 = 3 005 000`, affiché avec `%lld` et un cast `(long long)`.

**Résultat attendu.**

```text
3005000
```

### Compilation séparée, liaison et pièges `static`/`extern`

La **compilation séparée** permet de compiler chaque `.c` indépendamment et de ne les relier qu'à la fin. Chaque objet contient des **symboles** : les fonctions et variables globales définies (symboles exportés) et celles seulement déclarées puis utilisées (symboles non résolus). `nm -C order.o` montre par exemple `T notionnel_cents` (symbole texte défini) ; `nm -C main.o` montre `U notionnel_cents` (symbole non défini, à résoudre). L'éditeur de liens échoue avec `undefined reference` s'il ne trouve aucun objet ou bibliothèque fournissant le symbole, et avec `multiple definition` si deux objets définissent le même symbole global.

Le mot-clé `static` au niveau fichier (sur une fonction ou une variable globale) réduit la **liaison interne** : le symbole n'est pas exporté vers les autres unités de compilation. C'est utile pour les fonctions utilitaires privées d'un `.c`, mais attention : si vous mettez une fonction `static` dans un `.h`, chaque `.c` qui inclut cet en-tête en obtient une copie privée ; le code grossit mais il n'y a pas de conflit de liaison. À l'inverse, une variable globale définie dans un `.h` sans `extern` sera définie dans chaque `.c` qui l'inclut, produisant un `multiple definition`. La convention C est de déclarer `extern int compteur_global;` dans le `.h` et de définir `int compteur_global = 0;` dans un seul `.c`.

En C++, `inline` sur une fonction ou une variable autorise une définition dans un en-tête sans conflit entre unités ; le compilateur C++ gère les noms en les **mangeant** (*name mangling*) pour encoder les types de paramètres, alors que le C utilise des noms simples. Une interface C appelée depuis C++ doit être déclarée avec `extern "C"` pour éviter ce mangling, ce que détaillent les modules 1 et 2.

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
<!-- DETAIL:FIN -->
