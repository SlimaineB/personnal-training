# Version condensée — C/C++ pour le HFT

Ce condensé propose un parcours essentiel de 2 à 4 heures pour acquérir le socle C/C++, la méthode de mesure et les réflexes d'architecture d'un moteur de trading à faible latence. Chaque chapitre résume un module du cours complet, conserve les définitions, exemples chiffrés et pièges indispensables, et renvoie aux sections détaillées pour approfondir. Lisez-le dans l'ordre une première fois, puis servez-vous des liens et du parcours de révision pour revenir cibler un point précis.

## 1. Les bases de C — le socle mémoire

Le C reste la langue commune de la basse couche : appels système, sockets, manuscrits binaires, allocation, interaction avec le matériel. Même en C++ moderne, comprendre comment un programme C devient des octets, comment un pointeur désigne une adresse et ce que signifie « comportement indéfini » évite les erreurs les plus coûteuses en latence comme en correction.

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

Les types de base du C (`char`, `short`, `int`, `long`, `float`, `double`) ont des tailles qui dépendent de la plateforme. Dès que la taille ou la plage compte — prix en centimes, identifiants, numéros de séquence, horodatage — on utilise les types de largeur fixe de `<stdint.h>` : `int32_t`, `uint32_t`, `int64_t`, `uint64_t`. Un entier non signé de N bits obéit à l'arithmétique modulo `2^N` : `UINT32_MAX + 1` revient à zéro sans comportement indéfini. Un entier signé est représenté en pratique en complément à deux sur x86-64 (`-1` s'écrit `0xFFFFFFFF` sur 32 bits), mais son débordement, lui, est **indéfini** : le compilateur est autorisé à supposer qu'il ne se produit jamais.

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

Définir tôt les unités du domaine — centimes, nanosecondes, quantités entières — évite de mélanger des flottants et des entiers dans les calculs critiques. Un `double` peut sembler commode pour un prix, mais il ne représente pas exactement `0,10` et rend les tests d'égalité fragiles.

### Pointeurs, tableaux, structures et disposition en mémoire

Un **pointeur** contient une adresse ; `&x` prend l'adresse d'un objet, `*p` lit ou écrit l'objet pointé. Un tableau passé à une fonction se convertit en pointeur vers son premier élément : la taille disparaît de la signature, d'où l'intérêt de la transmettre séparément et de préférer `size_t` pour les indices. Un pointeur non initialisé, nul déréférencé, ou utilisé après libération constitue un comportement indéfini. Les **pointeurs de fonction** (`int (*f)(int, int)`) permettent les callbacks et les tables de dispatch ; leur syntaxe se lit de l'intérieur vers l'extérieur, et un `typedef` rend la signature lisible.

Une `struct` regroupe des champs, mais le compilateur insère du **padding** pour que chaque champ soit aligné sur une puissance de deux : un `uint64_t` sur 8 octets, un `uint32_t` sur 4, un `uint8_t` sur 1, et la taille totale doit être un multiple de l'alignement maximal. L'ordre des champs change donc la taille réelle. Dans l'exemple pédagogique d'un ordre contenant identifiant 64 bits, instrument 32 bits, quantité 32 bits, prix 64 bits et côté, le layout bien ordonné tient en 32 octets, tandis qu'un petit champ placé avant un grand crée des trous. `offsetof(Type, champ)` donne le décalage d'un champ, `sizeof` la taille, et `_Static_assert` (C11) ou `static_assert` (C++) figent le contrat à la compilation.

```text
struct { uint8_t side; uint64_t id; uint8_t venue; uint32_t qty; } -> 24 octets
struct { uint64_t id; uint32_t qty; uint8_t side; uint8_t venue; } -> 16 octets
```

Cette différence de 8 octets par élément peut sembler anecdotique ; sur un million d'ordres, elle représente 8 Mo et des lignes de cache supplémentaires. Le layout n'est pas un détail d'esthétique : c'est une décision de performance et, pour les formats réseau, un contrat binaire qu'il faut documenter, vérifier et ne jamais supposer identique à celui d'une structure C. Le lien suivant détaille pointeurs, tableaux et structures.

[Approfondir : pointeurs, tableaux et structures →](cours-complet.html#c6-pointeurs-et-references-indirectes)

### Pile, tas, propriété et comportement indéfini

La **pile** (*stack*) stocke les variables locales et les arguments ; son allocation est quasi gratuite (un déplacement de pointeur), mais sa taille est limitée — souvent 8 Mo par thread sous Linux — et un grand tableau local peut provoquer un débordement de pile. Le **tas** (*heap*) est la mémoire dynamique : `malloc` réserve un bloc, `calloc` le zéro-initialise, `realloc` redimensionne (et peut déplacer), `free` libère. Chaque allocation doit avoir un **propriétaire** clair et un unique chemin de libération, y compris en cas d'erreur. Trois fautes classiques structurent la revue de code : la **fuite** (bloc jamais libéré), l'**usage après libération** (*use-after-free*) et le **double free**.

L'allocateur du tas n'est pas gratuit : il gère des listes, parfois des verrous et des appels système (`brk`, `mmap`). Dans un moteur HFT, `malloc` est banni du chemin critique non par dogme mais parce qu'il introduit une latence non bornée, des défauts de page et une fragmentation. On réserve au démarrage des arènes et des pools, puis on découpe sans appeler l'allocateur. Le chapitre 5 revient sur ces techniques ; retenez ici que la durée de vie et la propriété se décident avant d'écrire la première ligne.

Le **comportement indéfini** (UB, *undefined behavior*) regroupe les cas que le standard ne définit pas : débordement signé, accès hors bornes, déréférencement d'un pointeur nul ou libéré, lecture d'une variable non initialisée, violation de l'*aliasing* strict, mauvais format `printf`, data race. Le compilateur peut alors optimiser en supposant que ces cas n'arrivent jamais : un programme « qui marche » en `-O0` peut changer de comportement en `-O3`. La parade est méthodique : compiler avec `-Wall -Wextra -Werror`, initialiser les variables et les structures, vérifier les tailles et les retours, utiliser les sanitizers en test (`-fsanitize=address,undefined`), préférer les API bornées (`snprintf`, `memcpy` avec taille vérifiée) et tester les limites : taille nulle, doublon, saturation, entrée tronquée.

Un exemple concret : `int prix = 15000; ajouter_cents(&prix, 25);` modifie la variable de l'appelant via l'adresse, et le résultat vaut `15025`. Si `ajouter_cents` oublie de vérifier `prix == NULL`, un appel depuis une entrée invalide ou une allocation échouée plante. Le C ne vous protège pas ; il vous donne le contrôle, à condition de le prendre sérieusement. Le langage ne gère pas non plus la mémoire automatiquement : `free` après `printf` est une obligation, pas une option, et relire le pointeur après `free` est une faute.

[Approfondir : allocation dynamique et propriété →](cours-complet.html#c7-allocation-dynamique-malloc-calloc-realloc-free)

[Approfondir : pièges et comportement indéfini →](cours-complet.html#c10-pieges-et-comportement-indefini)

> **À retenir** : en C, la taille des types se fixe explicitement, le layout se vérifie à la compilation, la mémoire a un propriétaire unique et tout cas non défini doit être éliminé avant de parler de performance. Les sanitizers et les warnings ne sont pas des options de confort : ils sont le filet de sécurité du hot path.

## 2. Les bases de C++ — propriété, abstraction et mouvement

Le C++ n'est pas « du C avec des classes ». Il ajoute des références, des constructeurs et destructeurs, la propriété exprimée par les types, des conteneurs, des templates et un modèle d'erreurs plus riche. Pour le HFT, l'objectif est double : écrire du code sûr, où les ressources se libèrent seules, et garder un contrôle fin sur ce qui est copié, alloué ou déplacé. Ce chapitre pose les fondations que les modules suivants supposent acquises.

### Références, const, auto et portées

Une **référence** est un alias obligatoire vers un objet existant : elle ne peut pas être nulle et ne se réassigne pas. Le paramètre `const T&` transmet un alias en lecture seule, sans copie : passer un `std::vector` de 100 000 éléments par `const&` coûte un pointeur, le passer par valeur copie un mégaoctet. Une référence qui survit à l'objet référencé est **pendante** et tout accès est indéfini : ne retournez jamais une référence vers une variable locale, ni vers un élément d'un `std::vector` susceptible d'être réalloué.

`auto` déduit le type de l'initialiseur en retirant les `const` de premier niveau et les références, comme la déduction de template. Il faut donc écrire la forme voulue : `auto x = prix;` copie, `const auto& r = prix;` observe sans copier, `auto& r = prix;` permet de modifier. Pour les types du domaine — prix, quantités, identifiants — préférez les types explicites de largeur fixe : un `auto` sur un `uint32_t` reste correct, mais cache l'unité et la largeur à la lecture. `constexpr` va plus loin que `const` : la valeur ou la fonction est calculable à la compilation, ce qui permet de l'utiliser comme taille de tableau ou dans un `static_assert`. Les quatre conversions nommées remplacent les casts C : `static_cast` pour une conversion vérifiée, `reinterpret_cast` pour réinterpréter des bits (à éviter), `const_cast` pour retirer `const` (rare et suspect), `dynamic_cast` pour le polymorphisme à l'exécution (coûteux).

Les **portées** suivent les accolades. Un nom interne masque un nom externe, qui redevient visible à la sortie du bloc. Les paramètres et les variables locales sont détruits en fin de portée dans l'ordre inverse de leur construction. Comprendre cet ordre évite deux erreurs fréquentes : utiliser un objet après sa destruction et dépendre de l'ordre d'initialisation de variables globales réparties entre fichiers.


### Classes, RAII et propriété

Une **classe** regroupe des données et des invariants. Le **constructeur** établit ces invariants à la création — une quantité non négative, un prix strictement positif, une taille de buffer valide — et le **destructeur** libère les ressources à la destruction. C'est le **RAII** (*Resource Acquisition Is Initialization*) : la ressource est acquise dans le constructeur et rendue dans le destructeur, y compris si une exception est levée plus tard. Un fichier, une socket, un verrou ou un bloc mémoire deviennent ainsi des objets dont la durée de vie est garantie par le compilateur. Pour libérer un descripteur POSIX, on enveloppe le `int` dans un `std::unique_ptr` avec un deleter personnalisé appelant `close` ; pour un verrou, on utilise `std::lock_guard` ou `std::unique_lock`.

La **règle de zéro** dit : si vos membres gèrent déjà leur propriété (`std::string`, `std::vector`, `std::unique_ptr`), n'écrivez ni destructeur, ni copie, ni affectation manuels. Si vous devez écrire un destructeur, il faut aussi traiter copie et déplacement — règle de trois ou de cinq — ou les supprimer avec `= delete`. Un constructeur à un argument qui pourrait être appelé implicitement mérite `explicit` : `Position p = 100;` doit être une erreur, pas une conversion silencieuse. Si une classe sert de base polymorphe et que des objets dérivés sont détruits via un pointeur de base, le destructeur doit être `virtual`, sinon la partie dérivée n'est pas détruite : fuite et comportement indéfini.

Côté propriété, trois pointeurs intelligents suffisent au quotidien : `std::unique_ptr<T>` possède seul et se déplace, `std::shared_ptr<T>` partage la propriété par comptage de références (coûteux, atomique, à réserver aux cas où la durée de vie est réellement partagée), `std::weak_ptr<T>` observe un `shared_ptr` sans le maintenir en vie. En HFT, `unique_ptr` est le choix par défaut pour les ressources hors hot path ; `shared_ptr` est suspect dans une boucle chaude à cause de son comptage atomique et de son allocation de contrôle. `new` et `delete` nus disparaissent presque toujours au profit de ces types ou de conteneurs.

[Approfondir : classes, constructeurs et RAII →](cours-complet.html#cpp3-classes-constructeurs-et-raii)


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

[Approfondir : conteneurs, itérateurs, algorithmes et lambdas →](cours-complet.html#cpp5-conteneurs-iterateurs-algorithmes-et-lambdas)

[Approfondir : move semantics et copies →](cours-complet.html#cpp6-move-semantics-et-copies)

### Templates, erreurs et premiers pas concurrents

Un **template** produit du code pour plusieurs types sans indirection à l'exécution : `template <typename T> T max(T a, T b)` est instancié à la compilation pour chaque type utilisé. Les **concepts** C++20 (`std::integral`, `std::copyable`, `requires`) expriment les prérequis et améliorent les messages d'erreur. Un template n'existe pas comme code compilé avant son instanciation : sa définition complète doit être visible, ce qui explique qu'ils vivent dans les en-têtes. Le coût est la taille du binaire et le temps de compilation si les instanciations se multiplient. En HFT, les templates servent surtout au dispatch statique de politiques (codec, stratégie, allocateur) pour éviter les appels virtuels dans les boucles chaudes.

Pour les erreurs, trois mécanismes coexistent. L'**exception** est réservée aux cas rares ou impossibles dans le cours normal (configuration invalide au démarrage, allocation échouée, invariant cassé) ; elle a un coût nul tant qu'elle n'est pas lancée, mais son lancement déroule la pile et peut allouer. Ne la laissez jamais traverser une frontière `extern "C"`, et ne lancez jamais depuis un destructeur, implicitement `noexcept` : une exception qui en sort appelle `std::terminate`. `std::optional<T>` représente « une valeur ou rien » sans détail d'erreur, utile pour une recherche ou une lecture facultative. Le **code d'erreur typé** — une `enum class ParseError` ou un `Result` — est le choix des parseurs, des appels système et des frontières réseau : le coût est borné et l'appelant doit décider. À la frontière POSIX, la convention est un retour `-1` (ou `NULL`) avec `errno` positionné, testé immédiatement.

Enfin, le premier contact avec la concurrence tient en trois objets : `std::thread` lance un thread, `std::atomic` rend une opération indivisible, `std::mutex` protège une section critique via un verrou RAII. Un thread doit toujours être relié : `join()` attend sa fin, un thread détaché qui touche des objets locaux crée une référence pendante ou une data race. `std::jthread` (C++20) se joint automatiquement et accepte un jeton d'arrêt. Un compteur atomique partagé par quatre threads incrémentant chacun 1 000 fois rend exactement `4000` ; un `int` ordinaire donnerait une data race, donc un comportement indéfini même si le résultat semble parfois correct. Le module 8 détaille les ordres mémoire et les files sans verrou.

[Approfondir : erreurs, exceptions, optional et codes de retour →](cours-complet.html#cpp8-erreurs-exceptions-optional-et-codes-de-retour)

> **À retenir** : en C++, la propriété se lit dans le type (RAII, `unique_ptr`, conteneurs), les copies se suppriment ou se déplacent explicitement, les vues ne possèdent rien et les erreurs se choisissent selon leur fréquence. Écrivez peu de destructeurs, beaucoup de types qui s'auto-libèrent, et gardez `new`/`delete` hors du code métier.

## 3. Lire du code C/C++ — méthode et syntaxe

Dans un moteur HFT, on passe plus de temps à lire qu'à écrire : code d'un collègue, sortie de générateur, extrait de bibliothèque, diff de production. Ce chapitre donne une méthode reproductible pour aborder un fichier inconnu sans sauter de ligne, et les repères syntaxiques qui font gagner du temps. L'objectif n'est pas de réécrire le langage, mais de savoir répondre à sept questions sur n'importe quel bloc.

### La grille de lecture en sept étapes

Face à un extrait, déroulez toujours la même séquence, même mentalement :

1. **Point d'entrée** : où commence l'exécution ? `main`, un test, un callback enregistré, le corps d'un thread ou un constructeur de thread ? Quelles fonctions sont appelées en premier ?
2. **Types** : quels types dominent (entiers de largeur fixe, pointeurs, références, classes, `std::span`, `std::atomic`) ? Quelles tailles et quelles plages ? Y a-t-il des conversions implicites ?
3. **Propriétaire** : qui possède chaque ressource — objet de pile, `unique_ptr`, `vector`, arène, descripteur de fichier, socket ? Qui la libère, et quand ?
4. **Flux de données** : d'où viennent les octets ou les valeurs, par quelles transformations passent-ils, où sont-ils écrits ? Repérez copies, vues et buffers.
5. **Invariants** : que doit toujours vérifier l'état — quantité positive, séquence croissante, prix non nul, taille suffisante, alignement ? Où sont-ils vérifiés, et que se passe-t-il s'ils sont violés ?
6. **Erreurs** : comment le code signale-t-il une entrée invalide, un échec d'allocation, une erreur système ? Les erreurs sont-elles propagées ou avalées silencieusement ?
7. **Tests** : quels cas limites sont couverts — vide, nul, négatif, trop grand, tronqué, doublon, concurrence ? Le composant est-il testable isolément ?

Appliquée à une fonction qui somme le notionnel d'une liste de transactions, la grille révèle vite ce qui manque : si `qty` est un `uint32_t` et le prix un `int64_t`, la multiplication doit convertir la quantité en 64 bits **avant** de multiplier. La grille signale aussi que rien ne vérifie un prix négatif ni un débordement, que le vecteur est emprunté par référence const et donc non copié, et que les cas utiles de test sont le vecteur vide, la quantité nulle et le produit proche de la limite. Une lecture qui répond aux sept questions prend quelques minutes et évite trois heures de débogage.

[Approfondir : méthode de lecture en 7 étapes →](cours-complet.html#l11-methode-de-lecture-en-7-etapes)

### Durée de vie, portée et catégories de stockage

Les objets se répartissent selon leur **durée de vie** et leur **catégorie de stockage**. Un objet automatique vit jusqu'à la fin de son bloc : il est créé sur la pile à l'entrée de la portée et détruit à la sortie, dans l'ordre inverse de construction. Un objet statique (variable globale, variable `static` locale ou de fichier) vit jusqu'à la fin du programme ; une variable `static` locale à une fonction est initialisée une seule fois, au premier passage. Un objet dynamique vit dans le tas jusqu'à `delete` ou à la destruction de son propriétaire intelligent. Un paramètre passé par valeur est un objet local de la fonction ; un paramètre par référence désigne un objet d'une autre durée de vie.

La portée détermine *où* un nom est visible ; la durée de vie détermine *quand* l'objet existe. Les deux se recoupent souvent mais pas toujours : une variable `static` locale n'est visible que dans la fonction, mais survit à l'appel ; un pointeur copié hors d'un bloc survit à la portée de la variable pointée et devient pendant. En C++, un `static` de fonction est initialisé de manière thread-safe (depuis C++11), mais l'ordre d'initialisation des variables globales réparties entre fichiers reste un piège : ne faites pas dépendre l'initialisation d'un global d'un autre global d'une autre unité. Préférez des fonctions de fabrique ou des `constexpr`.

Un cas concret : une fonction renvoyant `const std::string&` vers une variable locale compile sans avertissement mais rend une référence pendante ; tout accès ultérieur est indéfini. De même, `std::span` construit sur un `std::vector` local puis retourné pointe sur une mémoire libérée. La règle de lecture est simple : pour chaque pointeur, référence ou vue, tracez la ligne qui garantit que la cible vit plus longtemps que l'utilisateur.

[Approfondir : portée et durée de vie →](cours-complet.html#l5-portee-et-duree-de-vie-blocs-pile-tas-static-objets-detruits)

### Tableaux, pointeurs, vues et syntaxe des déclarations

En C et C++, un tableau local `int t[10];` est un bloc contigu de 10 entiers ; l'expression `t` se convertit en `int*` vers son premier élément, et `sizeof(t)` ne fonctionne que dans la portée où le tableau est déclaré. Dans une fonction, `int t[]` dans un paramètre est en réalité un pointeur : la taille est perdue. C'est pourquoi les API modernes transmettent une **vue** (`std::span<const T>`) qui porte pointeur et taille ensemble, interdit les dépassements involontaires et documente le contrat. `std::span` ne possède rien : sa validité est liée à celle du buffer sous-jacent.

Les déclarations C++ se lisent en respectant la priorité : `const T&` est une référence vers un `T` constant ; `T const*` et `const T*` sont équivalents (pointeur modifiable vers `T` constant) ; `T* const` est un pointeur constant vers `T` modifiable ; `int (*f)(int)` est un pointeur de fonction. Le C++ ajoute `::` pour la résolution de portée et les namespaces (`std::uint64_t`, `hft::Book::apply`), `.` pour un objet, `->` pour un pointeur, `&` et `*` pour l'adresse et le déréférencement, `[]` pour l'indexation. Un `reinterpret_cast<const std::uint64_t*>(buf + 4)` se lit : « prendre l'adresse de l'octet 4 du buffer, la réinterpréter comme un pointeur vers un entier 64 bits non signé constant, puis lire les 8 octets à cette adresse » — opération à ne faire que si l'alignement et l'aliasing sont garantis, ce qui n'est presque jamais le cas sur un buffer réseau.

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

[Approfondir : tableaux, pointeurs, décroissance et vues →](cours-complet.html#l7-tableaux-pointeurs-decroissance-et-vues)

### Vérifier une hypothèse : compilateur et débogueur

Ne devinez pas le comportement d'un code : faites-le parler. Le compilateur offre d'abord sa chaîne d'étapes : `-E` montre le texte après préprocesseur, `-S` l'assembleur, `-c` l'objet. Les avertissements maximaux (`-Wall -Wextra -Wpedantic`) et les sanitizers en test (`-fsanitize=address,undefined`) révèlent ce que la lecture ne voit pas. Pour observer une valeur intermédiaire, un `static_assert` ou un petit programme de reproduction vaut souvent mieux qu'une longue discussion.

Le débogueur `gdb` (ou `lldb`) complète la lecture statique. Compilez avec `-g -O0` pour conserver les symboles et désactiver les optimisations qui rendent le suivi confus. Les commandes de base : `break main` ou `break fichier.cpp:12` pose un point d'arrêt ; `run` démarre ; `next` avance d'une ligne sans entrer dans les appels ; `step` entre dans l'appel ; `print x` affiche une variable ; `print *p` affiche l'objet pointé ; `ptype x` donne le type ; `backtrace` affiche la pile d'appels ; `info locals` liste les locales ; `continue` reprend ; `quit` sort. La boucle de travail : formuler une hypothèse précise (« à cet instant, `total` vaut la somme de 1 à `i` »), poser un point d'arrêt au bon endroit, exécuter pas à pas et comparer l'observé au prédit.

Les erreurs de compilation les plus fréquentes ont des signatures reconnaissables. `undefined reference to ...` signale un symbole déclaré mais jamais défini ou une bibliothèque non liée ; `multiple definition` un symbole global défini dans deux unités ou dans un en-tête sans `inline` ; `was not declared in this scope` un en-tête manquant ou un nom hors portée ; `invalid conversion from const T* to T*` une tentative de retirer `const` ; `no matching function` une signature ou un type de paramètre incompatible. Lire l'erreur de haut en bas et à la ligne citée dans votre code, pas dans les en-têtes système, règle la majorité des cas.

Un exemple utile : la fonction récursive ou itérative qui calcule la somme de 1 à n. L'hypothèse « après la boucle, `total` vaut 15 pour n = 5 » se vérifie avec un point d'arrêt sur la ligne de retour et `print total`. Si le débogueur affiche 15, le code est correct pour ce cas ; il faut ensuite tester n = 0, n = 1 et un grand n pour vérifier les bornes et l'absence de débordement. La même démarche s'applique à un parseur : injecter un buffer tronqué, observer le retour d'erreur et vérifier qu'aucune lecture hors bornes n'a eu lieu sous ASan.

[Approfondir : vérifier une hypothèse avec le compilateur et le débogueur →](cours-complet.html#l12-verifier-une-hypothese-avec-le-compilateur-et-le-debogueur)

> **À retenir** : sept questions — entrée, types, propriétaire, flux, invariants, erreurs, tests — donnent une lecture fiable de n'importe quel bloc. Pour chaque vue ou pointeur, sachez qui possède la cible et jusqu'à quand. Et ne spéculez jamais sur un comportement : reproduisez-le avec le compilateur, les sanitizers et le débogueur.

## 4. Outillage, build reproductible et DevOps

Un binaire HFT n'est pas seulement du code source : c'est le produit d'un compilateur, d'options, d'en-têtes système, d'une bibliothèque C, d'un éditeur de liens et de règles de packaging. Deux builds du même commit peuvent différer en taille, en sûreté et en latence si l'un change de compilateur, de flags ou de bibliothèque. Le DevOps C/C++ consiste à rendre cette transformation déterministe, observable et vérifiable, et à automatiser les contrôles avant la production.

### Anatomie d'un build et projet CMake

Le build se lit en quatre étapes : préprocesseur (en-têtes, macros, conditions), compilation (chaque unité vers un objet avec optimisation et génération de code), liaison (résolution des symboles, choix des bibliothèques statiques ou dynamiques), post-traitement (suppression des symboles de debug en production, LTO, PGO, packaging, signature). Un projet lisible sépare les **cibles** — une bibliothèque statique `hft_core` et un exécutable `hft_demo` par exemple — et attache les options à la cible, pas dans une variable globale. CMake fournit `target_compile_options`, les dépendances `PUBLIC`/`PRIVATE` et les générateurs d'expressions pour appliquer `-O3 -DNDEBUG -flto` uniquement en `Release`.

```cmake
cmake_minimum_required(VERSION 3.24)
project(cpp_hft LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
add_library(hft_core STATIC src/core.cpp)
target_include_directories(hft_core PUBLIC include)
add_executable(hft_demo src/main.cpp)
target_link_libraries(hft_demo PRIVATE hft_core)
target_compile_options(hft_demo PRIVATE -Wall -Wextra -Wpedantic -Wconversion -Wshadow)
```

Ce squelette expose un point important : `hft_core` porte ses propres options et ses en-têtes publics ; `hft_demo` hérite des include directories via `PUBLIC` mais applique ses warnings à lui. Les options de sanitizer doivent être ajoutées à la fois à la compilation et à la liaison (`target_compile_options` et `target_link_options`), sinon les symboles `__asan_*` restent non résolus. Les répertoires de build sont séparés par configuration (`build-release`, `build-asan`, `build-tsan`) pour ne jamais mélanger deux jeux de flags dans un même cache CMake.

```bash
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel
ctest --test-dir build --output-on-failure
```

La lecture d'un `CMakeLists.txt` suit toujours le même ordre : version minimale et projet, standard C++, options, cibles bibliothèque, cibles exécutables, dépendances, options par cible, tests. Un `CMakePresets.json` versionné fige ces combinaisons pour que le poste local et la CI compilent exactement pareil. Les presets évitent les commandes magiques recopiées de README en README.

[Approfondir : anatomie d'un build C/C++ →](cours-complet.html#11-anatomie-dun-build-cc)

### Flags utiles, pièges et reproductibilité

Chaque option de compilation est un contrat : elle change ce que le compilateur garantit ou ce que le binaire exige de la machine.

| Option | Effet | Piège |
|---|---|---|
| `-O0` à `-O3` | niveau d'optimisation | `-O3` peut exposer un UB latent et grossir le code |
| `-g` | symboles de debug | ne pas livrer tel quel si taille ou symboles sensibles |
| `-DNDEBUG` | désactive `assert` | jamais d'appel métier dans un `assert` |
| `-march=native` | optimise pour le CPU local | binaire non portable sur un autre CPU |
| `-flto` | optimisation inter-unités | build plus lent, comportement parfois différent |
| `-fno-exceptions`/`-fno-rtti` | retire exceptions/RTTI | uniquement si tout l'écosystème est compatible |
| `-fsanitize=address,undefined` | mémoire et UB | coût mémoire/temps, jamais pour mesurer la latence |
| `-fsanitize=thread` | data races | incompatible avec ASan, tests dédiés |
| `-Werror` | warnings en erreurs | isoler les warnings des dépendances tierces |

La **reproductibilité** vise le même binaire pour mêmes sources, mêmes outils, mêmes options. On y arrive en figeant compilateur, libc et dépendances, en normalisant les chemins (`-ffile-prefix-map`) et les dates (`SOURCE_DATE_EPOCH`), en évitant les chemins absolus et les numéros de build dans les binaires. On vérifie avec `sha256sum` sur deux builds propres, et `diffoscope` si les hashes diffèrent. Un build reproductible n'est pas qu'une coquetterie : il permet de comparer deux exécutions, de reproduire un incident et de signer un artefact en confiance.

Côté dépendances, trois règles : verrouiller les versions par commit ou hash et vérifier les sommes de contrôle ; préférer les gestionnaires matures (`vcpkg` en manifeste, `Conan`, `FetchContent` avec un `GIT_TAG` immuable) ; documenter l'**ABI** (*Application Binary Interface* : conventions d'appel, tailles, alignements, layout des structures) à chaque frontière binaire. Ne traversez pas une frontière `extern "C"` ou une bibliothèque dynamique avec une API C++ instable. Inspectez les symboles avec `nm -C` (`T` défini, `U` non résolu, `W` faible), les dépendances dynamiques avec `ldd`, et les en-têtes de liaison avec `readelf -d`. En cas d'erreur de liaison, comparez le nom non résolu dans `nm -u` avec la définition : un namespace, un `const` ou un `extern "C"` oublié suffit à créer deux symboles distincts.

[Approfondir : flags utiles et leurs pièges →](cours-complet.html#12-flags-utiles-et-leurs-pieges)

### Qualité automatique : warnings, sanitizers, analyse statique et tests

La chaîne minimale d'un projet sérieux enchaîne : compilation stricte `-Wall -Wextra -Wpedantic -Wconversion -Wshadow -Werror` ; tests unitaires et de propriétés ; **fuzzing** des parseurs ; ASan + UBSan sur les tests fonctionnels ; TSan sur les tests concurrents ; `clang-tidy` ou `cppcheck` pour la durée de vie et la sécurité ; `clang-format` pour un style déterministe ; débogueur avec symboles ; et tests de performance séparés.

Les **sanitizers** instrumentent le binaire pour détecter à l'exécution ce qu'un test rapide ne voit pas. ASan (*AddressSanitizer*) attrape débordements, usage après libération et fuites ; UBSan (*UndefinedBehaviorSanitizer*) signale les dépassements signés, décalages invalides, pointeurs nuls et conversions douteuses ; TSan (*ThreadSanitizer*) détecte les data races et les usages de synchronisation incorrects. Leur coût est élevé (facteur 2 à 20) et ils ne se combinent pas tous : on garde donc des configurations dédiées, exécutées en CI ou localement sur des tests ciblés. Un benchmark lancé sur du code instrumenté ne mesure rien d'utile sur la performance réelle.

Un **warning** ne se corrige jamais par un cast silencieux ou un `#pragma` sans comprendre. Un `reinterpret_cast` qui masque un problème d'alignement ou un `memcpy` sur un type non trivial peut créer un comportement indéfini. `clang-tidy` avec `bugprone-*`, `cppcoreguidelines-*`, `performance-*` et `modernize-*` repère des motifs connus ; son verdict reste une alerte à analyser, pas une vérité automatique. Pour les parseurs, le fuzzing (libFuzzer, AFL++) complète les tests d'exemples : il génère des entrées aléatoires et cherche les chemins qui plantent, bouclent ou lisent hors bornes. Un parseur qui n'a jamais vu de fuzz ne peut pas prétendre résister à un flux hostile.

[Approfondir : qualité automatique, warnings, sanitizers et tests →](cours-complet.html#14-qualite-automatique-warnings-sanitizers-analyse-statique-et-tests)

### CI/CD, cache et artefacts

Une pipeline C/C++ organise des étapes ordonnées : lint et format, build en plusieurs configurations (Release, ASan/UBSan, TSan), tests, benchmarks sur runner dédié, packaging, génération du **SBOM** (*Software Bill of Materials*, inventaire des composants et licences), signature et publication. Chaque étape qui échoue arrête le pipeline avant la publication : c'est le principe *fail fast*. Un job de pull request ne doit pas accéder aux secrets de signature ni publier d'artefact ; un job de publication tourne sur une branche protégée, avec des actions épinglées par SHA et non par tag mutable.

| Étape | Objectif | Garde-fou |
|---|---|---|
| Lint/format | style et motifs suspects | `clang-format --dry-run --Werror` |
| Build Release | binaire optimisé | compiler déterministe, options versionnées |
| Tests + sanitizers | correction et sûreté | ASan/UBSan/TSan dans des jobs séparés |
| Benchmark | non-régression | runner dédié, baseline, seuil justifié |
| Package + SBOM | traçabilité | hashes, licences, versions verrouillées |
| Signature + publication | intégrité | secrets isolés, vérification avant déploiement |

Les **caches** accélèrent les builds mais sont une surface d'attaque : une clé de cache doit être liée au hash du lockfile, et un cache en écriture ne doit pas être alimenté par une contribution non fiable. Un **artefact** se référence par son hash, jamais par un tag mutable. La reproductibilité et la signature se complètent : la première permet de reconstruire, la seconde prouve l'origine. Enfin, séparez les tests fonctionnels (bloquants, rapides, sans bruit) des tests de performance (sur machine contrôlée), sous peine de rendre la CI instable et de finir par la désactiver — le module 11 y revient en détail.

[Approfondir : CI/CD, cache et artefacts →](cours-complet.html#15-cicd-cache-et-artefacts)

### Pièges transverses et checklist de build

Quelques pièges relient toutes les couches du build. Un warning ignoré aujourd'hui devient un débordement demain : traitez `-Werror` comme un contrat, mais isolez les en-têtes tiers pour ne pas dépendre de leurs warnings. Un `-DNDEBUG` qui désactive un `assert` contenant un appel métier supprime le calcul en Release et laisse passer un bug invisible en Debug : jamais d'effet de bord dans un `assert`, jamais de test de sécurité reposant sur `assert`. Un binaire compilé avec `-march=native` fonctionne sur la machine de build et peut lever `SIGILL` sur un CPU de production plus ancien : choisissez une architecture cible explicite (`-march=x86-64-v3`, par exemple) et testez-la sur le parc cible.

La **reproductibilité** se vérifie concrètement : deux répertoires de build propres, mêmes sources, mêmes flags, puis `sha256sum build-release/hft_demo build-release-2/hft_demo`. Si les hashes diffèrent, cherchez les causes habituelles : chemin absolu dans les symboles de debug (`-ffile-prefix-map`), date d'inclusion (`SOURCE_DATE_EPOCH`), ordre de liaison non déterministe, version de compilateur ou de bibliothèque différente. Un build reproductible ne signifie pas qu'il est identique à un build Debug+ASan : chaque configuration est un contrat distinct, documenté et nommé.

Pour les dépendances, `ldd build/hft_demo` montre les bibliothèques dynamiques effectivement liées et leurs chemins, `readelf -d` détaille les entrées dynamiques et les protections (`RELRO`, `BIND_NOW`), `nm -C` liste les symboles, `objdump -T` les symboles dynamiques. Un `rpath` pointant vers un répertoire de build local est un piège de déploiement fréquent. Enfin, un artefact ne se référence jamais par un tag mutable mais par un hash et un manifeste : c'est ce qui permet de répondre à « quelle version tourne en production ? » sans se fier à une étiquette.

> **À retenir** : un build se conçoit comme un produit versionné, pas comme une commande tapée de mémoire. Cibles CMake séparées, options par cible, configurations de diagnostic distinctes, sanitizers et fuzzing en test, artefacts hashés et signés : la performance ne commence qu'une fois cette chaîne de confiance en place.

## 5. Types, layout et zéro allocation

En HFT, le coût d'un accès mémoire dépasse souvent celui de l'instruction elle-même : quelques cycles pour L1, des dizaines pour L2, des centaines pour la DRAM, des milliers pour un défaut de page ou un appel à l'allocateur. Le **layout** — la disposition des octets d'un objet — et la politique d'allocation décident donc directement de la latence et de son déterminisme. Le **zéro allocation** ne veut pas dire « ne jamais allouer » : il signifie qu'aucune allocation dynamique non bornée n'a lieu pendant le traitement d'un événement critique. On réserve au démarrage, puis on recycle.

### Types de largeur fixe, endianness et contrats binaires

Pour tout ce qui touche au réseau, au stockage binaire ou aux horodatages, les types `int`, `long` et `unsigned` sont inadaptés car leur taille dépend de la plateforme. On utilise `<cstdint>` : `std::uint8_t`, `std::uint16_t`, `std::uint32_t`, `std::uint64_t`, `std::int64_t`. On nomme et documente les unités : centimes, nanosecondes, quantités entières, identifiants d'instrument. Un type `Price` qui encapsule un `int64_t` en centimes évite de mélanger un prix en euros et un prix en ticks. Un type `trivially copyable` peut être copié octet par octet et relu après `memcpy` ; `std::is_trivially_copyable_v<T>` le vérifie à la compilation.

L'**endianness** est l'ordre des octets d'un entier en mémoire. Sur x86-64, les entiers sont **little-endian** (octet de poids faible en premier) ; la plupart des protocoles réseau sont **big-endian** (poids fort en premier). Un fichier ou un datagramme définit un **format filaire** (*wire format*) documenté : largeurs, offsets, ordre des octets, valeurs autorisées. On ne lit jamais un entier réseau par un cast direct du buffer vers une structure : on découpe octet par octet, on décale explicitement et on compose. Pour quatre octets `{0x00, 0x01, 0xE2, 0x40}`, la lecture big-endian donne `0x0001E240`, soit `123456`. Chaque octet est d'abord promu en `uint32_t` pour que les décalages se fassent dans la bonne largeur, puis combinés avec `|`.

Le contrat binaire se fige avec `static_assert` : taille totale, offsets des champs, présence du type dans la catégorie trivially copyable. Si l'ABI ou le compilateur change, le build échoue immédiatement au lieu de corrompre silencieusement un protocole. `offsetof(Type, membre)` donne le décalage en octets ; combiné à `sizeof`, il documente le layout exact. Pour réinterpréter un motif de bits de même taille (par exemple un `uint32_t` vers un `float` IEEE-754), `std::bit_cast` (C++20) est préférable à `memcpy` ou `reinterpret_cast` : il produit une valeur, exige des types triviaux de même taille et ne crée pas de pointeur aliasant.

```text
MarketUpdate : sequence 8 o (offset 0), instrument 4 o (8), quantity 4 o (12),
               price 8 o (16), timestamp 8 o (24) -> 32 octets, sans padding
```

Attention à l'**aliasing strict** : lire un objet par un pointeur d'un type incompatible est un comportement indéfini. Le cast d'un `char*` réseau vers une `struct` n'est sûr que si l'alignement est garanti et si le type est trivialement copiable au sens de la règle d'aliasing — dans la pratique, on passe par `memcpy` ou par une lecture champ par champ. Le module 10 applique cette discipline au parseur.

[Approfondir : types, endianness et contrats binaires →](cours-complet.html#21-types-endianness-et-contrats-binaires)

### Padding, alignement et ordre des champs

Chaque type a un **alignement** : l'adresse d'un objet doit être un multiple de cette valeur, généralement égale à sa taille pour les entiers (8 pour `uint64_t`, 4 pour `uint32_t`, 1 pour `uint8_t`, souvent 4 pour un `enum`). Le compilateur insère du **padding** — des octets inutilisés — entre les champs et après le dernier, pour que chaque champ et chaque élément d'un tableau de structures respectent sa contrainte. La taille totale est un multiple de l'alignement maximal de la structure.

L'ordre des champs change donc la taille. Un enregistrement `{uint8_t side; uint64_t id; uint8_t venue; uint32_t qty;}` occupe 24 octets : 7 octets de padding après `side`, 3 après `venue`, puis 4 octets de queue pour atteindre un multiple de 8. Le même contenu trié du plus aligné au moins aligné `{uint64_t id; uint32_t qty; uint8_t side; uint8_t venue;}` tient en 16 octets. Sur un million d'objets, l'écart est de 8 Mo et se traduit par moins de lignes de cache traversées, moins de bande passante mémoire et des parcours plus rapides. On vérifie toujours avec `sizeof`, `offsetof` et `static_assert` plutôt qu'en comptant de tête.

`alignas(64)` force l'alignement d'une structure sur une ligne de cache entière et arrondit sa taille à 64 octets. C'est utile pour un compteur par cœur ou un objet partagé entre threads (chapitre 7), mais coûteux si on l'applique à chaque élément d'un tableau chaud : un tableau de 10 000 éléments de 8 octets alignés sur 64 consomme 640 Ko au lieu de 80 Ko. L'alignement est un outil ciblé, pas un défaut global. De même, `#pragma pack` ou `__attribute__((packed))` réduisent le padding mais créent des accès non alignés, plus lents sur certaines architectures et interdits par certaines instructions SIMD ; à n'envisager que pour un format filaire documenté, pas pour des structures chaudes en mémoire.

[Approfondir : padding, alignement et ordre des champs →](cours-complet.html#22-padding-alignement-et-ordre-des-champs)

### AoS, SoA et séparation chaud/froid

En **AoS** (*Array of Structures*), chaque élément contient tous ses champs côte à côte : variante naturelle quand on traite un objet complet (un message, un ordre). En **SoA** (*Structure of Arrays*), chaque champ a son propre tableau : quand une boucle ne lit qu'un sous-ensemble de champs, elle ne charge que les tableaux utiles et peut être vectorisée. Un exemple chiffré : pour quatre ticks `{ts, price, qty}`, l'AoS occupe 4 × 24 = 96 octets (chaque tick a 4 octets de padding final), tandis que la SoA occupe 4×(8+8+4) = 80 octets, et un calcul sur les seuls prix ne parcourt que 32 octets contigus au lieu de 96. En revanche, mettre à jour un tick complet en SoA touche trois flux mémoire distincts : le choix dépend du motif d'accès dominant, et se mesure.

La **séparation chaud/froid** est le prolongement logique : les champs lus à chaque message (prix, quantité, côté, identifiant, séquence) restent proches et compacts ; les champs rarement utilisés (commentaire, identifiant de session, timestamp de debug, métadonnées d'audit) partent dans une structure annexe ou un tableau séparé. Un carnet de niveaux garde `{prix, quantité, nombre d'ordres}` en tableau contigu, tandis que les informations par ordre vivent dans une table à part. On évite ainsi de charger des lignes de cache inutiles et de gaspiller de la bande passante.

| Critère | AoS | SoA |
|---|---|---|
| Traiter un objet complet | bon | nécessite plusieurs flux |
| Lire un seul champ sur N éléments | charge des octets inutiles | bon, contigu, vectorisable |
| Mise à jour d'un enregistrement | locale | plusieurs tableaux à écrire |
| Taille pour petits champs | padding possible | pas de padding entre champs |

Un piège fréquent est d'appliquer SoA à des structures que l'on traite toujours en entier, ou AoS à des colonnes que l'on agrège séparément. La règle : identifier la boucle la plus chaude, lister les champs qu'elle lit réellement, et disposer les données pour cette boucle. Le reste du code s'adapte.

[Approfondir : AoS, SoA et structures chaudes →](cours-complet.html#23-aos-soa-et-structures-chaudes)

### Arènes, pools, vues et objets en place

Une **arène** est un grand bloc réservé une fois ; chaque allocation incrémente un pointeur après arrondi à l'alignement requis, et la libération se fait en bloc par `reset()`. Un **pool** gère des blocs de taille fixe avec une liste libre, adapte aux objets de même taille. Le `placement new` construit un objet dans une zone déjà allouée ; le **destructeur** doit être appelé explicitement si le type n'est pas trivialement destructible. Un calcul d'alignement classique : `(position + align - 1) & ~(align - 1)` arrondit au multiple supérieur, valable parce que `align` est une puissance de deux. On vérifie `offset + sizeof(T) > capacité` avant d'écrire, et on retourne une erreur ou `nullptr` plutôt que de lancer une exception dans le hot path.

```text
Arène de 1 024 octets, 10 objets Order de 16 octets : utilisés = 160 octets
reset() -> position = 0, réutilisation immédiate sans free()
```

Une arène réelle ajoute une capacité bornée, un alignement systématique (au moins 64 octets pour les buffers chauds), un suivi d'occupation et une alerte de seuil, et une règle claire sur les types stockés : soit triviaux, soit destruction explicite avant réutilisation. Un pool intrusif stocke la liste libre dans les blocs libres eux-mêmes, ce qui évite même l'allocation du tableau de pointeurs. Dans tous les cas, l'arène n'est pas thread-safe par défaut : chaque thread possède la sienne, ou une synchronisation explicite est ajoutée.

Un **pool intrusif** illustre bien le gain : au lieu de maintenir un `std::vector<void*>` de blocs libres (qui alloue lui-même), on réutilise les premiers octets de chaque bloc libre pour stocker le pointeur suivant. La liste libre tient dans la mémoire réservée et ne coûte aucune allocation. Pour une arène, le suivi de l'occupation (`position / capacité`) et un seuil d'alerte à 80 % évitent une saturation silencieuse en pleine session ; un compteur de gaspillage (octets consommés par le padding d'alignement) aide à choisir entre arène et pool. Enfin, un `reset()` n'est valide que si tous les objets construits dans l'arène sont soit triviaux, soit détruits explicitement : mélanger les deux dans une même arène est une source classique de fuite de ressources non triviales.

Pour observer sans copier, `std::array` stocke ses éléments dans l'objet (aucune allocation), `std::span` est une vue pointeur + taille sur une zone contiguë, `std::string_view` une vue sur des caractères. Ces vues ne possèdent rien et ne prolongent pas la durée de vie du buffer : une vue retournée hors de la portée de son tableau ou d'un `vector` réalloué devient pendante. `std::span` est idéal pour les API de décodage : il porte la taille avec le pointeur, se sous-découpe avec `subspan` et empêche d'oublier une borne. Enfin, l'arène ne dispense pas de pré-toucher les pages ni de surveiller les défauts de page : réserver 64 Mo ne coûte rien tant qu'on n'y écrit pas, et le premier message paiera sinon la facture.

[Approfondir : arènes, pools et allocation déterministe →](cours-complet.html#24-arenes-pools-et-allocation-deterministe)

> **À retenir** : le layout est une décision de performance et un contrat binaire. Types de largeur fixe, unités explicites, champs triés par alignement, `static_assert` sur taille et offsets, AoS ou SoA selon la boucle chaude, arènes pré-allouées et vues non propriétaires : tout se vérifie à la compilation et se mesure à l'exécution.

## 6. Optimisation, compilateur et microarchitecture

Optimiser en C/C++ ne consiste presque jamais à remplacer `i++` par `++i`. Les gains significatifs viennent de la réduction du travail, de la suppression des allocations et des copies, de la localité, de la prédictibilité des branches et de l'exploitation du parallélisme matériel. Le compilateur fait une grande partie du travail, mais seulement quand il peut prouver que la transformation est légale : comportement indéfini, aliasing, exceptions et appels externes limitent son champ d'action.

### Ce que fait le compilateur

À `-O2`, GCC et Clang suppriment le code mort, propagent les constantes, placent les variables en registres, déroulent certaines boucles et éliminent les allocations inutiles. `-O3` ajoute de l'inlining et de la vectorisation. `-flto` (*Link-Time Optimization*) optimise entre unités de compilation ; `-fprofile-generate` puis `-fprofile-use` (**PGO**, *Profile-Guided Optimization*) guident l'inlining et le layout à partir d'un profil d'exécution réel. Une fonction marquée `[[likely]]`/`[[unlikely]]` ou via `__builtin_expect` documente une probabilité, mais ne remplace pas un profil. `__attribute__((noinline))` interdit l'inlining, utile pour retrouver une fonction dans le désassemblage ou mesurer un appel réel.

Un exemple simple le montre : une boucle qui somme `data[i] * 3` sur 1 024 entiers vaut `3 × (1023 × 1024 / 2) = 1 571 328`. Avec `-O3`, le compilateur peut remplacer la multiplication par des additions et décalages, ou vectoriser ; avec `-O3 -march=native`, il peut produire des instructions AVX2 ou AVX-512. La même source donne donc des binaires différents. Le piège majeur du microbenchmark naît ici : si le résultat n'est pas utilisé, une écriture dans une variable locale non lue ou une boucle sans effet observable peut être supprimée purement et simplement. Le temps mesuré devient alors celui du vide. Pour éviter cela, accumulez un résultat, imprimez-le ou rendez-le dépendant d'une entrée, et vérifiez le désassemblage.

Autre limite du compilateur : l'**aliasing**. Si deux pointeurs peuvent désigner la même zone, il ne peut pas réordonner les écritures ni vectoriser certaines boucles. Les qualificateurs `restrict` en C ou `__restrict` en C++ promettent que les zones ne se recouvrent pas ; cette promesse est un contrat que vous devez respecter sous peine de résultat faux. Enfin, le comportement indéfini est un permis d'optimiser : un débordement signé ou un accès hors bornes autorise le compilateur à supposer qu'il ne se produit jamais. Corrigez d'abord l'UB, mesurez ensuite.

Le flux **PGO** mérite d'être connu dans l'ordre : compiler avec `-fprofile-generate`, exécuter une charge représentative (pas un test unitaire), reconstruire avec `-fprofile-use` et le fichier de profil produit. Le compilateur utilise alors les compteurs de branches réels pour choisir les chemins chauds, l'inlining et le layout du code. Un profil non représentatif peut dégrader le binaire sur un autre motif de trafic : documez la charge de référence et conservez-la avec le profil. **LTO** pose un problème similaire de périmètre : il optimise entre unités compilées ensemble, ce qui suppose que la bibliothèque globale est visible à la liaison ; il augmente aussi le temps de build et peut révéler des violations ODR (*One Definition Rule*, deux définitions différentes du même symbole dans des unités distinctes). Activez-le avec mesure et vérifiez que les symboles exportés restent stables si le binaire est lié dynamiquement.

[Approfondir : ce que fait le compilateur →](cours-complet.html#31-ce-que-fait-le-compilateur)

### Branches, prédiction et code sans branche

Une **branche** est un saut conditionnel (`if`, boucle, `switch`). Le processeur prédit son résultat ; une prédiction correcte est quasi gratuite, une **mauvaise prédiction** coûte typiquement 15 à 30 cycles, car le pipeline doit être vidé et rechargé. Les motifs réguliers (une condition presque toujours vraie, des messages majoritairement du même type) sont bien prédits ; les décisions aléatoires (risque, filtrage sur des valeurs uniformes) sont mal prédites. La parade locale consiste à supprimer la branche par du **code sans branche** (*branchless*) : calculer un masque entier et l'appliquer.

Le motif classique : pour additionner `v` si `v > 100`, la version branchée utilise `if (v > 100) total += v;`. La version sans branche calcule `masque = -(v > 100)` (0 ou `0xFFFFFFFF` en 32 bits non signés), puis `total += v & masque;`. Le résultat est identique — sur `{50, 150, 20, 300, 80}`, les deux donnent `450` — mais la seconde exécute toujours le masquage sans saut. Elle n'est pas toujours plus rapide : elle calcule les deux côtés, consomme des instructions et peut être moins lisible. Mesurez sur une distribution représentative avant de l'adopter.

| Technique | Quand l'utiliser | Risque |
|---|---|---|
| `[[likely]]` / `__builtin_expect` | après profil, motif stable | n'améliore guère un prédicteur déjà bon |
| code sans branche (masque) | condition imprévisible, calcul simple | travail inutile si le cas est rare |
| trier ou regrouper les messages | par type ou instrument | coût du tri, latence supplémentaire |
| table de correspondance | petit ensemble, index borné | accès mémoire, cache froid |
| `switch` dense | enum fermée, compilateur -> saut | mauvaise prédiction si aléatoire |

Un piège : transformer une branche en table de dispatch peut remplacer un saut mal prédit par un accès mémoire et une indirection. Le gain n'est pas garanti. Autre piège : le code sans branche avec `-(v > 100)` repose sur la conversion du booléen en entier puis sur l'arithmétique non signée modulo `2^32` ; c'est défini pour un type non signé, mais peu lisible. Isolez ces motifs dans une fonction nommée et documentez l'invariant. Enfin, le prédicteur matériel apprend les motifs locaux : un `if` qui semble aléatoire peut devenir prévisible si les données arrivent groupées. La mesure sur le flux réel reste le seul juge.

[Approfondir : branches, prédiction et code sans branche →](cours-complet.html#32-branches-prediction-et-code-sans-branche)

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

[Approfondir : indirections, virtual et dispatch statique →](cours-complet.html#33-indirections-virtual-et-dispatch-statique)

### SIMD, boucles et désassemblage

Le **SIMD** (*Single Instruction Multiple Data*) traite plusieurs valeurs en une instruction : SSE, AVX2 (8 entiers 32 bits ou 4 entiers 64 bits par registre), AVX-512, NEON sur ARM. Le compilateur auto-vectorise les boucles simples quand il peut prouver l'absence de dépendances entre itérations et d'aliasing. Des bornes connues, des données contiguës et des pointeurs `__restrict` facilitent cette preuve. Exemple : une boucle `out[i] = in[i] * facteur` sur 1 024 entiers avec `-O3 -march=x86-64-v3` peut devenir une série d'instructions AVX2 ; le résultat reste `21` pour `in` rempli de 7 et un facteur 3.

Pour écrire des intrinsics explicites (`_mm256_loadu_si256`, `_mm256_add_epi32`, `_mm256_store_si256`), isolez-les dans une fonction dédiée et prévoyez un repli scalaire. Une fonction `target("avx2")` ne doit être appelée qu'après vérification `__builtin_cpu_supports("avx2")`, sinon `SIGILL` sur un CPU plus ancien. Attention à l'alignement : `loadu` accepte des adresses non alignées, les variantes alignées exigent 32 octets ; un `store` aligné sur un tampon non aligné est un comportement indéfini. Préférez `alignas(32)` local ou des charges non alignées. N'utilisez AVX-512 que si la fréquence, le downclocking et le parc matériel sont vérifiés.

Avant de vectoriser, réduisez les accès mémoire : parcours séquentiel, **tuilage** (*blocking*) pour rester dans le cache, suppression des dépendances de données, évitement des écritures dans des tableaux lointains. Le **préchargement** logiciel (`__builtin_prefetch`) peut masquer une latence quand l'adresse future est connue d'avance, mais peut aussi polluer le cache ou coûter des instructions inutiles ; mesurez. Le désassemblage (`objdump -d -M intel`, `perf annotate`) et `perf stat` avec `cycles`, `instructions`, `branches`, `branch-misses`, `cache-misses` montrent ce qui a réellement été généré. Un microbenchmark doit fixer le CPU (`taskset -c`), chauffer les caches, répéter et empêcher l'élimination du travail ; un `perf stat` sur 1 ms mesure surtout le démarrage.

[Approfondir : SIMD et vectorisation →](cours-complet.html#34-simd-et-vectorisation)

> **À retenir** : le compilateur optimise ce qu'il peut prouver ; l'UB et l'aliasing limitent son travail. Mesurez d'abord, supprimez branches imprévisibles, indirections et copies, puis envisagez SIMD ou PGO avec un désassemblage et des compteurs matériels à l'appui. Un gain non mesuré et non vérifié n'existe pas.

## 7. Mémoire, caches, TLB et NUMA

Le chapitre 5 a posé le layout ; celui-ci explique le **coût d'accès** et le **placement physique**. Un accès L1 coûte quelques cycles, L2 une dizaine, L3 quelques dizaines, la DRAM des centaines ; à cela s'ajoutent la traduction d'adresses par le TLB et, sur les serveurs multi-sockets, la distance entre le cœur et le nœud mémoire. Ces coûts sont la principale source de variance d'un moteur à faible latence, et ils sont invisibles dans le code C++ si l'on ne mesure pas.

### La hiérarchie mémoire et ses ordres de grandeur

Chaque cœur possède ses caches L1 (données et instructions) et L2 ; le L3 ou LLC est partagé. Un cache ne transfère pas un octet mais une **ligne de cache**, généralement 64 octets sur x86 : lire un entier charge les 63 octets voisins. C'est pourquoi la localité spatiale est reine : parcourir un tableau contigu est bien plus rapide que suivre des pointeurs épars, même pour le même nombre d'éléments. Les caches sont maintenus cohérents entre cœurs par un protocole qui invalide ou transfère les lignes lors d'une écriture.

| Élément | Ordre de grandeur | Remarque |
|---|---|---|
| L1 données | 4 à 6 cycles | 32 à 64 Ko par cœur |
| L2 | 12 à 18 cycles | 0,5 à 2 Mo par cœur |
| L3 / LLC | 40 à 80 cycles | partagé, dépend de la topologie |
| DRAM locale | 80 à 130 ns | plusieurs centaines de cycles |
| DRAM distante (NUMA) | 130 à 250 ns | selon interconnect et charge |
| Ligne de cache | 64 octets (x86) | unité de cohérence |
| Page standard | 4 Ko | 64 lignes de cache |
| Page géante | 2 Mo ou 1 Go | réduit les défauts de TLB |
| `malloc`/`free` | dizaines de ns à µs | verrous, fragmentation, cache |
| Défaut de page | µs à ms | dépend du type et du disque/swap |

À cette hiérarchie s'ajoute la **traduction d'adresses** : le CPU traduit chaque adresse virtuelle en adresse physique via les tables de pages, mises en cache dans le **TLB** (*Translation Lookaside Buffer*). Avec des pages de 4 Ko, un buffer de plusieurs gigaoctets multiplie les TLB misses et les parcours de tables (*page walks*), coûteux. Les pages géantes (2 Mo, 1 Go) réduisent ce coût mais introduisent leurs propres pièges : fragmentation, compaction par `khugepaged`, allocation inégale sur NUMA. Le bon réflexe est de mesurer d'abord : `perf stat -e dTLB-load-misses,page-faults,cache-misses` et `/usr/bin/time -v` donnent des indices concrets avant toute optimisation.

Un buffer chaud de quelques kilo-octets tient dans L1/L2 ; un carnet de plusieurs mégaoctets déborde vers L3 et DRAM. Le travail d'optimisation consiste à garder les structures réellement utilisées à chaque message dans les niveaux rapides et à éviter de parcourir les structures froides. C'est la traduction matérielle de la séparation chaud/froid du chapitre 5.

[Approfondir : comprendre les tailles et les coûts →](cours-complet.html#41-comprendre-les-tailles-et-les-couts)

### Alignement, false sharing et compteurs par cœur

Le **false sharing** (*fausse répartition*) survient quand deux variables indépendantes partagent la même ligne de cache de 64 octets et sont écrites par deux cœurs différents. Chaque écriture invalide la copie de l'autre cœur ; la ligne « ping-pongue » entre les caches et le temps par incrément grimpe, alors que les variables n'ont aucun rapport logique. C'est l'un des fléaux les plus fréquents des compteurs et des files de messages.

L'exemple canonique compare deux structures : `CompteursNonAlignes` place deux `std::atomic<uint64_t>` aux offsets 0 et 8, dans la même ligne ; `CompteursAlignes` utilise `struct alignas(64) Compteur { std::atomic<uint64_t> valeur{0}; };`, si bien que chaque compteur occupe sa propre ligne (offsets 0–63 et 64–127). Deux threads incrémentent chacun leur compteur 200 000 fois avec `fetch_add(1, relaxed)`. Les deux versions rendent la même somme, `400 000`, mais la version alignée évite les invalidations croisées et peut être plusieurs fois plus rapide selon le matériel et l'épinglage. Le point clé est le diagnostic : si le temps par incrément augmente avec le nombre de threads alors que les compteurs sont indépendants, suspectez le false sharing. `perf c2c` visualise les accès cache-to-cache (`HITM`) et confirme l'hypothèse.

Pour une file SPSC, placez aussi `head` et `tail` sur des lignes séparées si le producteur et le consommateur les écrivent chacun de leur côté ; sinon ils se disputent la même ligne et la file ralentit. Pour un compteur par cœur ou par thread, `alignas(64)` est la parade. Attention au gaspillage : n'alignez que les structures réellement contentieuses, pas tous les objets d'un tableau chaud. `alignas(64)` sur un type de 8 octets multiplie sa taille par huit ; c'est acceptable pour 4 compteurs, pas pour un million d'entrées.

[Approfondir : alignement, padding et false sharing →](cours-complet.html#42-alignement-padding-et-false-sharing)

### Arènes, huge pages, mlock et pré-touch

Une arène de production complète les principes du chapitre 5 par une taille fixe et bornée (toute demande supérieure échoue proprement), un alignement systématique, un suivi d'occupation avec seuil d'alerte, une destruction explicite des types non triviaux et une **initialisation préalable**. Un pool stocke des blocs de taille fixe et rend un pointeur ou `nullptr` quand il est vide ; un pool intrusif range la liste libre dans les blocs libres et évite jusqu'au tableau de pointeurs. Dans tous les cas, le pool n'est pas thread-safe par défaut : un pool par thread est le motif le plus simple.

La démarche de mesure précède l'optimisation : `perf stat -e dTLB-load-misses,page-faults,cache-misses` sur un parcours de buffer donne une première idée ; `/usr/bin/time -v` affiche le nombre de défauts de page majeurs et mineurs ; `numactl -H` et `lscpu -e` donnent la topologie ; `numastat -p <pid>` montre où sont réellement les pages d'un processus. Un buffer de 64 Mo représente 16 384 pages de 4 Ko : sans pages géantes, chaque parcours peut multiplier les défauts de TLB ; avec des pages de 2 Mo, il ne reste que 32 pages à traduire. Le coût d'un TLB miss n'est pas visible dans le code C++ : il apparaît dans les compteurs et dans la latence de queue.

Réserver de la mémoire avec `malloc` ou `aligned_alloc` ne crée pas immédiatement les pages physiques : elles sont attribuées au premier accès, ce qui provoque un **défaut de page** de plusieurs microsecondes, voire davantage selon la pression mémoire. Le **pré-touch** consiste à écrire un octet par page au démarrage pour payer ces défauts hors du chemin critique. Exemple : un buffer de 2 Mo pré-touché par pas de 4 096 octets génère 512 défauts de page au démarrage, puis plus aucun pendant la session. Un `std::aligned_alloc(2 * 1024 * 1024, taille)` exige que la taille soit un multiple de l'alignement ; on vérifie toujours le retour et on affiche l'erreur avec `perror` en cas d'échec de `madvise` ou `mlock`.

Trois stratégies de pages se complètent :

1. **THP** (*Transparent Huge Pages*) : `madvise(MADV_HUGEPAGE)` ou réglage système. Simple, mais `khugepaged` et la compaction peuvent introduire des pics de latence.
2. **HugeTLB explicite** : `mmap` avec `MAP_HUGETLB` ou hugetlbfs. Plus déterministe, mais nécessite de réserver un pool de pages au démarrage et de le dimensionner.
3. **Pages standard + `mlock`** : simple, empêche l'expulsion vers le swap, mais les TLB misses restent nombreux sur les gros buffers. `mlock` échoue souvent sans privilèges ou au-delà de `RLIMIT_MEMLOCK` ; gérez l'échec explicitement.

Le pré-touch doit être fait par le thread qui utilisera la mémoire sur le bon nœud NUMA (section suivante), et non par un thread principal avant la création des workers. Un `mlock` réussi n'est pas une garantie de latence stable : il évite le swap, pas la compaction ni les TLB misses.

[Approfondir : huge pages, mlock et pré-touch →](cours-complet.html#44-huge-pages-mlock-et-pre-touch)

### NUMA et first-touch

Sur un serveur multi-socket, la mémoire est **NUMA** (*Non-Uniform Memory Access*) : chaque socket a ses contrôleurs mémoire et un cœur accède plus vite à la mémoire de son socket qu'à celle du socket distant. La distance relative est visible avec `numactl -H`, qui affiche les nœuds, leurs CPU et les distances (10 pour local, 20 ou plus pour distant selon la topologie). `lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE` associe chaque CPU logique à son cœur physique, son socket et son nœud ; il permet d'épingler deux threads sur des cœurs **physiques** distincts plutôt que sur deux hyperthreads du même cœur.

Le placement réel d'une page est décidé au **first-touch** : la page physique est attribuée sur le nœud du thread qui la touche en premier, sous la politique par défaut. Un buffer alloué et zéro-initialisé dans le thread principal avant le démarrage des workers est donc déjà attaché au nœud du thread principal ; le « réallouer sur le nœud 1 » après coup ne suffit pas si les pages ont déjà été touchées. Pour un thread épinglé sur le nœud 1, allouez et initialisez ses buffers depuis ce thread, ou utilisez `numa_alloc_onnode`/`mbind` avec `MPOL_BIND` avant le premier accès. `numactl --cpunodebind=1 --membind=1 ./hft_demo` exécute le programme sur les cœurs et la mémoire du nœud 1 ; `numastat -p <pid>` et `/proc/<pid>/numa_maps` montrent la répartition réelle des pages.

```text
numactl -H
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
numactl --cpunodebind=1 --membind=1 ./hft_demo
numastat -p <pid>
```

Le piège symétrique est de croire que `numactl --interleave` ou une répartition uniforme est toujours meilleure : l'entrelacement répartit les pages mais dégrade la localité des buffers chauds. À l'inverse, tout forcer sur un nœud surcharge son contrôleur mémoire et son LLC. Mesurez la latence locale et distante, puis choisissez par buffer : les structures chaudes près de leur thread, les données partagées selon leur motif d'accès. Un rapport de mesure doit mentionner la topologie, le placement et le pré-touch, sinon les chiffres ne sont pas reproductibles.

[Approfondir : NUMA et first-touch →](cours-complet.html#45-numa-et-first-touch)

> **À retenir** : les caches, le TLB et la topologie NUMA dominent la latence réelle. Séparez les données chaudes, alignez les objets contentieux sur 64 octets, pré-touchez les pages dans le thread et sur le nœud qui les utiliseront, et documentez la topologie de chaque mesure. Une allocation bien placée vaut souvent mieux qu'une optimisation d'instruction.

## 8. Concurrence, atomics et lock-free

Le HFT privilégie les architectures **single-writer** : un thread possède le carnet, un autre la stratégie, un autre le risque ou l'exécution, et les échanges passent par des files bornées. Pour que cette organisation soit correcte, il faut comprendre le modèle mémoire C++, les ordres d'accès, et les pièges des files sans verrou. Ce chapitre donne le minimum solide pour écrire et tester un composant concurrent.

### Data race, atomicité et ordres mémoire

Une **data race** se produit quand deux threads accèdent à la même donnée, au moins l'un en écriture, sans synchronisation. En C++, ce n'est pas seulement « imprévisible » : c'est un comportement indéfini. Le compilateur et le CPU peuvent réordonner les accès, garder des valeurs en cache, déplacer des instructions. Le **modèle mémoire** C++ définit ce qui est permis et quelles relations de synchronisation garantissent la visibilité. Une opération `std::atomic<T>` est **atomique** : elle apparaît indivisible aux autres threads. Mais l'atomicité seule ne dit rien de l'ordre des autres variables.

Quatre ordres principaux se lisent comme des contrats :

| Ordre | Ce qui est garanti | Usage typique |
|---|---|---|
| `relaxed` | atomicité seule, aucun ordre autour | compteurs statistiques indépendants |
| `release` (écriture) | tout ce qui précède est publié avec la valeur | publier un buffer après l'avoir rempli |
| `acquire` (lecture) | tout ce qui a été publié avant la valeur lue est visible | lire le buffer après l'indicateur |
| `acq_rel` | `acquire` + `release` | opération lecture-modification-écriture |
| `seq_cst` | ordre total entre toutes les opérations `seq_cst` | cas douteux, protocoles complexes |

La relation **synchronizes-with** se noue quand une écriture `release` sur une variable atomique est lue par un `acquire` sur la même variable : tout ce que le producteur a écrit avant le `release` devient visible au consommateur après l'`acquire`. Le protocole type : le producteur remplit un buffer non atomique, puis publie un indice ou un drapeau avec `release` ; le consommateur lit l'indice avec `acquire`, puis lit le buffer. L'analogie : le `release` est le coup de tampon apposé sur un colis déjà emballé ; l'`acquire` est la vérification du tampon avant d'ouvrir le colis. Un compteur où personne ne dépend d'autres données peut utiliser `relaxed` et coûte moins cher ; `seq_cst`, valeur par défaut, simplifie le raisonnement mais ajoute des contraintes. `volatile` n'offre ni atomicité ni synchronisation entre threads : ne l'utilisez jamais pour cela.

```cpp
// Schéma, pas un programme complet :
// producteur : buffer.data = ...; flag.store(1, release);
// consommateur : if (flag.load(acquire) == 1) lire buffer.data;
```

Un exemple pédagogique avec deux threads montre la mécanique : un compteur atomique est incrémenté 100 000 fois pendant que le consommateur lit en boucle avec `acquire`. La dernière valeur affichée dépend de l'ordonnancement (souvent proche de 99 999), et ce n'est pas un bug : c'est une démonstration de publication, pas de déterminisme. Compilez avec `-fsanitize=thread` pour vérifier l'absence de course. Pour un drapeau qui protège un buffer non atomique, `release`/`acquire` est le minimum correct.

[Approfondir : atomics et ordres mémoire →](cours-complet.html#51-atomics-et-ordres-memoire)

### File SPSC bornée sans allocation

Une file **SPSC** (*Single Producer, Single Consumer*) a exactement un producteur et un consommateur. C'est le composant d'échange idéal entre deux threads propriétaires d'états. Le schéma classique utilise deux indices **monotones** (qui ne reviennent jamais à zéro) : `head`, écrit uniquement par le producteur, et `tail`, écrit uniquement par le consommateur. La différence `head - tail` donne le nombre d'éléments sans ambiguïté entre plein et vide ; des indices modulo seraient égaux dans les deux cas. La capacité doit être une **puissance de deux** pour remplacer le modulo par un masque `& (Capacity - 1)`, beaucoup moins coûteux qu'une division ; un `static_assert` vérifie cette contrainte à la compilation.

Le protocole de `push` : le producteur lit son `head` en `relaxed` (il est seul à l'écrire), lit `tail` en `acquire` pour voir les places libérées, refuse si `head - tail == Capacity`, écrit la donnée dans `slots[head & mask]`, puis publie `head + 1` avec `release`. Le protocole de `pop` : le consommateur lit son `tail` en `relaxed`, lit `head` en `acquire` pour voir les publications, refuse si `tail == head`, copie `slots[tail & mask]` dans sa sortie, puis publie `tail + 1` avec `release` pour libérer le slot. L'ordre est essentiel : écrire la donnée **avant** le `release` de `head`, et lire `head` en `acquire` **avant** la donnée. Les indices `head` et `tail` sont sur des lignes de cache séparées (`alignas(64)`) pour éviter le false sharing.

```text
Capacité 1024 (masque 1023), producteur pousse 0..99999, consommateur somme :
100000 messages reçus, somme = 0 + 1 + ... + 99999 = 4 999 950 000
```

Le type stocké `T` doit être copiable ou déplaçable sans allocation pendant l'opération ; pour de gros messages, stockez des indices ou déplacez des poignées plutôt que de recopier 64 octets à chaque fois. Le fruit de `size()` lit les deux indices avec `acquire` et rend un instantané approximatif : utile pour un diagnostic, pas pour une décision métier. En production, ajoutez un **backoff** quand la file est pleine ou vide : `_mm_pause()` quelques tours, puis `std::this_thread::yield()`, selon le contexte et le CPU. Une boucle d'attente active sans pause consomme un cœur et peut affamer d'autres tâches. Enfin, étendre ce schéma à plusieurs producteurs ou consommateurs (MPMC) change radicalement la complexité : préférez des files par cœur ou une bibliothèque éprouvée plutôt qu'un anneau maison non testé.

[Approfondir : SPSC ring buffer borné sans allocation →](cours-complet.html#52-spsc-ring-buffer-borne-sans-allocation)

### Mutex, spinlock et compteurs par cœur

Le **mutex** (`std::mutex`) reste excellent quand la section critique est rare, non déterministe ou de taille variable : il est lisible et correct. Il se prend via un verrou RAII (`std::lock_guard`, `std::unique_lock`), jamais par `lock()`/`unlock()` manuels. Sous contention, les threads se bloquent, le noyau intervient et la latence de queue augmente. Un **spinlock** (boucle d'attente sur un drapeau atomique) peut être pire qu'un mutex sur un système préemptif : si le détenteur est désordonné, les autres brûlent leur quantum à tourner. Ne l'utilisez que sur un système correctement isolé, avec mesure et backoff, et jamais pour protéger une section qui peut dormir ou bloquer.

Un compteur global atomique paraît simple mais devient un point de sérialisation si tous les cœurs l'incrémentent à haute fréquence : chaque `fetch_add` provoque un ping-pong de ligne de cache. La solution est le **compteur par cœur** ou par thread : un tableau de `N` compteurs alignés sur 64 octets, chacun incrémenté en `relaxed` par un seul thread. Avec 4 threads et 100 000 incréments chacun, le total final vaut exactement `400 000`, tandis que la version non alignée/partagée peut coûter plusieurs fois plus cher. La somme exacte est faite à l'arrêt ou par le thread propriétaire ; une lecture en cours de session est une approximation cohérente par compteur. Attention à la sémantique métier : un compteur de risque ou une position ne tolère pas une approximation ; ces grandeurs restent sur un thread propriétaire unique.

Le piège de capture dans une boucle de threads : `for (int t = 0; t < N; ++t) threads.emplace_back([&, t] { ... });`. Capturer `t` par copie (`[&, t]`) est crucial, car `t` change à chaque itération et le thread peut démarrer après l'itération suivante ; sans copie, plusieurs threads liraient la même valeur finale et écriraient dans le même compteur. De même, un `std::vector<std::thread>` doit être `reserve` ou ne pas être utilisé pendant que les threads le modifient. `std::jthread` et un `stop_token` simplifient l'arrêt coopératif.

[Approfondir : mutex, spinlock et compteurs par cœur →](cours-complet.html#53-mutex-spinlock-et-compteurs-par-cur)

### Affinité, polling, ordonnancement et test

Épingler un thread sur un cœur (`pthread_setaffinity_np`, `sched_setaffinity`, `taskset -c`) réduit les migrations et améliore la localité, mais n'isole pas des IRQ, des kthreads ou d'autres tâches qui partagent le cœur. Pour un thread de polling réseau, choisissez un cœur dédié, surveillez les interruptions et la fréquence. Un thread temps réel (`SCHED_FIFO`) mal utilisé peut affamer le système : limitez la priorité, prévoyez un watchdog et documentez la politique. L'**attente active** (`while (!ready)`) réduit la latence de réveil mais consomme 100 % d'un cœur, empêche les états C bas et masque parfois un problème de disponibilité ; ajoutez un repli (`pause`, `yield`, sommeil court) selon la phase et mesurez latence et usage CPU.

Pour tester un composant concurrent, la démarche est toujours la même : un test mono-thread vérifie la logique (remplissage complet, refus du push suivant, vidage, ordre FIFO) ; un test producteur/consommateur pousse 10 millions de messages et vérifie somme, ordre et absence de perte ; on mesure la latence par message (p50, p99, maximum) avec `steady_clock` ; on compare à une variante protégée par mutex ; on compile avec `-fsanitize=thread` et on exécute les tests ; enfin on fait varier la capacité (64, 1024, 65536) et le backoff pour comprendre l'effet sur la latence et les rejets. Les critères de réussite : TSan propre, aucun message perdu, ordre conservé, mesures sur plusieurs runs et explication honnête des limites (backoff, préemption, topologie).

TSan détecte les data races et les synchronisations incorrectes, mais il ne prouve pas la correction d'un protocole mémoire : une exécution sans alerte ne couvre pas tous les entrelacements. Complétez par des tests de stress (producteur et consommateur à des vitesses variables, pauses aléatoires), des tests de remplissage/vidage aux bornes et une revue du protocole `release`/`acquire`. TSan ne signale pas non plus le false sharing ni les performances : c'est le rôle de `perf c2c` et des mesures de latence. Enfin, TSan et ASan ne se combinent pas dans un même binaire et ralentissent l'exécution ; gardez des configurations séparées et des tests dédiés.

[Approfondir : affinité, polling et ordonnancement →](cours-complet.html#54-affinite-polling-et-ordonnancement)

> **À retenir** : un état mutable a un seul écrivain ; les échanges passent par des files SPSC bornées, alignées et sans allocation, avec `release`/`acquire` autour des données. `relaxed` pour les statistiques, `seq_cst` en cas de doute, `volatile` jamais pour synchroniser. Testez avec TSan et mesurez la contention : un atomic partagé est un goulot d'étranglement déguisé.

## 9. Réseau, sockets et I/O faible latence

Le moteur HFT reçoit le marché par le réseau et y envoie ses ordres. Le chemin d'un paquet, les options de socket et le mode d'attente des données décident d'une partie majeure de la latence de bout en bout. Ce chapitre relie le socket POSIX au flux d'événements et montre comment choisir entre pile noyau classique, `epoll`, `io_uring`, busy polling et contournement du noyau.

### Du paquet à l'application : le pipeline réseau

Un paquet traverse une chaîne : PHY, NIC, écriture en mémoire par **DMA** (*Direct Memory Access*), notification au pilote, file de réception, traitement des *softirqs*, puis remise à l'application via un buffer ou un appel système. Chaque étape a un coût et une variance : coalescence des interruptions, réveil du thread, copie mémoire, appel système, planificateur, cache froid. La différence entre un traitement moyen et un traitement déterministe se joue souvent dans les rares paquets qui attendent une interruption ou un réveil.

Le transport typique du market data est **UDP multicast** : un émetteur vers un groupe d'abonnés, sans connexion, sans ordre ni livraison garantis. L'order entry utilise souvent TCP (flux ordonné et fiable, avec réassemblage et contrôle de congestion), parfois un protocole binaire sur UDP avec séquencement applicatif, ou des liaisons spécialisées. Le code doit donc gérer des **datagrammes** (un paquet UDP et ses limites), le *framing* applicatif, la perte, les gaps de séquence, la duplication, le tri et la reconnexion. Un datagramme peut être tronqué si le buffer de réception est trop petit : `recvfrom` rend alors la taille tronquée sans erreur, d'où l'importance de connaître la taille maximale du protocole et la MTU (*Maximum Transmission Unit*, souvent 1 500 octets sur Ethernet, jusqu'à 9 000 en jumbo).

Les sources de latence se classent en trois familles : le **coût** (copies, appels système, calcul), la **variance** (réveils, migrations, interruptions, planification) et les **pertes** (buffer plein, drops NIC, gaps). Le choix de l'interface d'I/O agit sur les trois. `recvfrom` bloquant est simple mais paie le réveil ; `epoll` gère beaucoup de flux mais ajoute un appel système ; le busy polling réduit le réveil mais consomme un cœur ; AF_XDP ou DPDK contourne la pile noyau mais exige matériel, pilotes et ingénierie. Commencez par mesurer la pile classique et ne complexifiez que si le budget l'exige.

### Sockets POSIX, UDP/TCP et options

Un socket est une extrémité de communication représentée par un **descripteur** (`int`), à fermer avec `close` sur tous les chemins, y compris d'erreur. Un socket UDP se crée avec `socket(AF_INET, SOCK_DGRAM, 0)` ; on associe une adresse et un port avec `bind`, on reçoit avec `recvfrom` et on émet avec `sendto`. Un socket TCP utilise `SOCK_STREAM`, puis `connect` côté client ou `bind`/`listen`/`accept` côté serveur. Le socket peut être créé non bloquant avec `SOCK_NONBLOCK` ou `O_NONBLOCK` : les opérations rendent alors `EAGAIN`/`EWOULDBLOCK` au lieu d'attendre. Vérifiez chaque appel et distinguez `EINTR` (interruption, à réessayer) d'une vraie erreur.

```cpp
// Motif minimal, sans gestion d'erreur complète :
// fd = socket(AF_INET, SOCK_DGRAM, 0);
// bind(fd, (sockaddr*)&addr, sizeof(addr)); // DNS: htons(port), htonl(adresse)
// n = recvfrom(fd, buf, sizeof(buf), MSG_DONTWAIT, &from, &from_len);
// n < 0 && errno == EAGAIN -> aucun datagramme disponible
// close(fd);
```

Les conversions d'adresse et de port passent par l'**endianness réseau** (big-endian) : `htons` pour le port, `htonl` pour l'adresse IPv4, `inet_pton` pour convertir une chaîne. La structure `sockaddr_in` se remplit après zéro-initialisation (`{}`), et `bind` reçoit un `reinterpret_cast<sockaddr*>` vers la vue générique : ce cast est l'un des rares légitimes car les types sont conçus pour l'aliasing. Un `std::unique_ptr` avec deleter `close` évite d'oublier la fermeture.

| Option | Effet | Précaution |
|---|---|---|
| `SO_REUSEADDR` / `SO_REUSEPORT` | réutiliser un port, répartir des flux | attention aux doubles abonnements multicast |
| `TCP_NODELAY` | désactive Nagle pour les petits messages TCP | plus de paquets, mais latence réduite |
| `SO_RCVBUF` / `SO_SNDBUF` | tailles de buffers noyau | dimensionner selon débit et rafales, mesurer |
| `SO_BUSY_POLL` | polling actif côté noyau | consomme du CPU, dépend du pilote |
| `SO_TIMESTAMPING` / `SO_TIMESTAMPNS` | horodatage noyau ou matériel | vérifier source et précision |
| `IP_ADD_MEMBERSHIP` | rejoindre un groupe multicast | préciser l'interface et le filtre |

Deux pièges classiques : confondre `recv` sur UDP avec un flux TCP (un datagramme est une unité indivisible, pas un octet-stream), et croire qu'un `recvfrom` qui rend `n` garantit la taille maximale du protocole. En UDP, un buffer de 2 048 octets tronque silencieusement un datagramme de 9 000. En TCP, `recv` peut rendre moins d'octets que demandé : le framing applicatif doit accumuler jusqu'à une longueur complète, sinon le parseur lit un message incomplet. Enfin, une socket non bloquante dont on ignore `EAGAIN` boucle ou plante ; une socket bloquante dans le hot path fait pire encore.

[Approfondir : sockets POSIX : UDP, TCP et options →](cours-complet.html#61-sockets-posix-udp-tcp-et-options)

### Multicast, séquencement et perte

Un flux **multicast** est identifié par un groupe et un port ; l'application rejoint le groupe et reçoit les datagrammes émis par la source, tandis que les switches et NIC dupliquent le flux. UDP ne garantit ni ordre ni livraison : les protocoles de marché ajoutent un numéro de **séquence**, des messages de *heartbeat*, des *snapshots* et des fins de session. Le récepteur doit appliquer une discipline stricte, dans cet ordre :

1. Vérifier la taille minimale du datagramme et le type de message avant toute lecture de champ.
2. Lire la séquence et détecter gaps, doublons et messages hors ordre.
3. Appliquer une politique bornée : buffer de réordonnancement de taille fixe, demande de retransmission, chargement d'un snapshot, ou déclaration d'instrument **incomplet**.
4. Ne jamais allouer par message : buffers pré-alloués, parseur dans une arène.
5. Horodater à l'arrivée, si possible au niveau NIC, avant tout traitement coûteux.

Le nombre de séquences manquantes se calcule par différence : si la séquence attendue est 1 000 et que le message reçu porte 1 003, il manque 1 001 et 1 002. Un buffer de réordonnancement doit avoir une taille maximale et une politique claire quand il est plein : rejeter le plus ancien, marquer l'instrument incomplet ou déclencher une resynchronisation. Un flux externe ne doit jamais faire grandir une structure sans borne. Un **snapshot** est un état complet à un instant, échangé sur un canal séparé ou encapsulé ; il permet de repartir d'un carnet cohérent quand le gap est trop ancien ou le buffer insuffisant.

Les pièges de robustesse : un doublon doit être ignoré sans réappliquer son effet (sinon une quantité est décrémentée deux fois) ; un message hors ordre (séquence inférieure mais nouvelle) est souvent ignoré ou bufferisé selon le protocole ; un saut de session réinitialise les séquences et impose un snapshot ; une perte prolongée ne doit jamais bloquer indéfiniment le moteur, mais mener à un mode dégradé et à une alerte. Ces règles seront codées au chapitre 10 et testées par fuzzing et scénarios synthétiques.

[Approfondir : multicast, séquencement et perte →](cours-complet.html#62-multicast-sequencement-et-perte)

### epoll, io_uring, busy polling, kernel bypass et horodatage

`epoll` surveille plusieurs descripteurs et rend ceux qui sont prêts. On crée l'instance avec `epoll_create1(0)`, on ajoute un descripteur avec `epoll_ctl(..., EPOLL_CTL_ADD, fd, &ev)` où `ev.events = EPOLLIN` et `ev.data.fd = fd`, puis on appelle `epoll_wait(ep, events, max, timeout)` qui rend le nombre d'événements prêts (0 si timeout, -1 en erreur). Une boucle réelle parcourt les `events[i]`, lit chaque socket non bloquante jusqu'à `EAGAIN`, et traite `EPOLLERR`/`EPOLLHUP` par une fermeture ou une reconnexion. `EPOLLIN` n'est qu'une indication de lisibilité, pas une garantie qu'un datagramme complet est disponible ; l'ordre des événements n'est pas garanti.

```text
epoll_create1(0) -> ep
epoll_ctl(ep, EPOLL_CTL_ADD, fd, {EPOLLIN, fd})
n = epoll_wait(ep, events, 8, timeout_ms)
```

`epoll` est adapté à de nombreuses connexions ou à des flux hétérogènes (réseau, timers, signaux) ; pour un flux unique critique, une boucle de `recvfrom` non bloquante peut être plus simple et plus déterministe. **`io_uring`** soumet des opérations asynchrones (lecture, écriture, `recv`, `send`, timeouts) via des anneaux partagés et réduit les appels système ; il est utile pour des charges mixtes mais n'est pas automatiquement plus rapide qu'`epoll` ou le busy polling sur un flux unique. Vérifiez la version du noyau, les restrictions de sécurité (`io_uring_disabled`) et les politiques de l'entreprise.

Le **busy polling** consiste à interroger activement plutôt qu'à attendre une interruption :

| Niveau | Principe | Avantage | Coût / risque |
|---|---|---|---|
| Pile noyau + IRQ | interruption à l'arrivée | simple, économe | réveil, softirq, ordonnanceur, variance |
| Busy polling noyau (`SO_BUSY_POLL`) | le noyau poll la NIC pendant `recv` | moins de réveils | CPU consommé, support pilote |
| AF_XDP / DPDK | accès direct aux files NIC depuis l'espace utilisateur | latence et débit élevés | matériel, pilotes, huge pages, isolation |

**AF_XDP** associe un socket XDP à une UMEM et à des anneaux (RX/TX/FILL/COMPLETION) ; **DPDK** prend en charge les files et le polling dans une application dédiée. Dans les deux cas, l'application devient responsable de la configuration des queues, du DMA, de la mémoire et de la supervision : ce n'est pas un flag de compilation mais un sous-système à part entière, à intégrer avec l'horodatage, la sécurité et le runbook.

Pour l'**horodatage**, la référence du *tick-to-trade* est souvent l'horodatage matériel de la NIC ou du switch, synchronisé par PTP. Côté C++, `clock_gettime(CLOCK_MONOTONIC_RAW)` via vDSO coûte quelques dizaines de nanosecondes et ne recule pas ; `CLOCK_REALTIME` sert à corréler avec les logs, à condition d'accepter les ajustements d'heure. `SO_TIMESTAMPING` peut fournir un horodatage matériel associé au paquet ; lisez la documentation de votre NIC et de votre noyau. N'utilisez pas `gettimeofday` pour des durées (il peut reculer), ne comparez pas des horloges non synchronisées sans documenter l'incertitude, et n'instrumentez jamais chaque paquet avec une écriture disque ou un log synchrone : compteurs par cœur, histogrammes en mémoire et thread de télémétrie hors du chemin critique.

Les pièges de sécurité et de robustesse ferment le chapitre : ne jamais interpréter un datagramme sans vérifier taille, bornes et valeurs ; rejeter explicitement un message trop grand plutôt que de le tronquer ; traiter `EINTR` ; fermer les descripteurs par RAII ; ne pas désactiver les protections du compilateur ou de la pile pour « gagner quelques nanosecondes » sans analyse de risque et mesure. Un parseur réseau est une surface hostile : le chapitre 10 en fait un principe de conception.

[Approfondir : epoll, io_uring et boucles d'événements →](cours-complet.html#63-epoll-io_uring-et-boucles-devenements)

[Approfondir : busy polling et kernel bypass →](cours-complet.html#64-busy-polling-et-kernel-bypass)

> **À retenir** : le réseau apporte coût, variance et pertes. UDP multicast pour le marché, TCP ou protocole séquencé pour l'ordre, buffers dimensionnés, vérification de taille avant lecture, détection des gaps et des doublons, politique bornée de réordonnancement. Choisissez l'interface d'I/O en fonction du budget de latence mesuré, pas de la mode ; horodatez au plus tôt avec une horloge monotone.

## 10. Décodage binaire, carnet et risque

Le réseau fournit des octets ; ce module les transforme en **état métier** : messages validés, carnet d'ordres cohérent, décisions et contrôles de risque. Trois idées gouvernent l'ensemble : ne jamais faire confiance à l'entrée, ne rien allouer pendant le traitement d'un message, et rendre chaque décision traçable, bornée et reproductible. Les formats réels (SBE, ITCH, OUCH, FIX binaire, protocoles propriétaires) varient, mais les principes sont stables.

### Format filaire, parseur zéro-copie et validation

Un message filaire est une suite d'octets décrite par un format documenté : en-tête (type, drapeaux, longueur, séquence) puis charge utile (instrument, prix, quantités, côté, horodatage). Exemple pédagogique : en-tête de 12 octets `[type:u8][flags:u8][len:u16 BE][seq:u64 BE]`, suivi d'une charge de `len` octets. Pour un message de marché de type 1, la charge fait 28 octets : `symbol:u32`, `bid:i64`, `bid_qty:u32`, `ask:i64`, `ask_qty:u32`, tous en big-endian, prix en centimes. La séquence est dans l'en-tête, à l'offset 4.

Le parseur **zéro-copie** lit les champs directement dans le buffer reçu via une vue `std::span<const std::uint8_t>` et écrit le résultat dans une structure de sortie passée par référence ; il ne construit ni `std::string`, ni `std::vector`, ni objet alloué. La validation suit un ordre strict : d'abord la taille minimale de l'en-tête (12 octets), puis la longueur annoncée (`bytes.size() < 12 + len`), puis le type et la longueur attendue (`type == 1 && len == 28`), puis les valeurs métier (prix strictement positifs, `bid < ask`, quantités dans les bornes). Chaque échec rend une erreur typée — `enum class ParseError { Ok, TooShort, BadLength, UnknownType, InvalidValue }` — sans exception ni allocation.

```text
en-tête : type=1, flags=0, len=28, seq=7
charge  : symbol=42, bid=0x2710=10000, bid_qty=100, ask=0x2711=10001, ask_qty=200
résultat: Ok, seq=7, bid=10000, ask=10001
```

Chaque lecture big-endian se fait octet par octet avec promotion explicite en entier non signé assez large avant décalage ; un `u64` se compose par boucle `v = (v << 8) | p[i]`. On n'accède jamais à la charge avant d'avoir vérifié `12 + len <= bytes.size()`. On n'utilise pas `reinterpret_cast` d'un buffer vers une structure sans garantie d'alignement et d'aliasing ; sur un flux réseau, cette garantie n'existe pas. `span` est préféré à un couple pointeur+taille : il porte la taille avec le pointeur, se sous-découpe avec `subspan` et rend les bornes visibles. Les tests couvrent les messages tronqués à chaque offset, les longueurs incohérentes, les types inconnus, les valeurs négatives ou nulles, `bid >= ask`, les séquences invalides et les entrées aléatoires (fuzzing). ASan et UBSan doivent rester silencieux.

Le piège du « ça marche pour le message nominal » est le plus courant : un exemple bien formé passe, mais un `len` de 65 535 ou un buffer de 5 octets provoque une lecture hors bornes. Le parseur doit être conçu pour l'adversaire, pas pour le flux heureux. Autre piège : les tailles en octets et les offsets se comptent en octets, pas en champs ; une erreur de 4 octets entre `bid_qty` et `ask` décale tous les prix et produit un carnet absurde sans plantage. Les `static_assert` sur les tailles et des tests de valeurs coincent ces décalages tôt.

[Approfondir : décodage zéro-copie et validation →](cours-complet.html#71-decodage-zero-copie-et-validation)

### Séquences, gaps, doublons et états du carnet

Chaque flux possède un numéro de séquence attendu. Les cas à traiter sont peu nombreux mais leurs conséquences sont majeures : un **doublon** (séquence déjà traitée) doit être ignoré sans réappliquer son effet ; un **gap** (séquence reçue supérieure à l'attendue) impose une décision — mettre de côté dans un buffer borné, demander une retransmission ou un snapshot, ou marquer le carnet **incomplet** ; un message **hors ordre** (séquence inférieure mais nouvelle) est le plus souvent ignoré ou bufferisé selon le protocole ; un **saut de session** réinitialise les séquences et exige un rechargement de snapshot ; une **perte prolongée** ne doit jamais bloquer le moteur et fait passer en mode dégradé avec alerte.

Le carnet expose un indicateur `complete`/`incomplete` et une raison lisible (gap non résolu, snapshot en cours, flux absent). Les décisions de stratégie et de risque consultent cet indicateur : trader sur un carnet incomplet produit des ordres faux, même si le code ne plante pas. Le buffer de réordonnancement a une capacité maximale, une politique de rejet explicite et une borne temporelle : au-delà, on resynchronise. Le nombre de gaps, de doublons et de messages invalides est compté par flux et par instrument, sans jamais allouer de log dans le hot path.

Un test de rejeu déterministe est la preuve de correction : le même flux et le même snapshot doivent produire le même état final et les mêmes décisions. Un test qui échoue aléatoirement selon l'ordre d'arrivée signale une dépendance cachée à l'ordonnancement ou à une allocation. Le chapitre 13 reprend ces exigences pour le projet final.

[Approfondir : séquences, gaps et réordonnancement →](cours-complet.html#72-sequences-gaps-et-reordonnancement)

### Carnet compact et tables plates

Le **carnet d'ordres** (*order book*) est l'état dérivé du flux : pour chaque instrument, les niveaux d'achat et de vente triés par prix, avec quantités agrégées. Le **top-of-book** est le meilleur bid et le meilleur ask ; un **croisement** se produit quand `bid >= ask`, ce qui est anormal sur un marché sain et doit déclencher une alerte ou un mode dégradé. Les opérations chaudes sont la mise à jour d'un niveau, l'ajout ou la suppression d'un ordre, le calcul du meilleur prix et la détection de croisement : chacune doit rester à budget constant.

Une structure mal choisie — `std::map` avec une allocation par niveau, `unordered_map` avec des nœuds épars — introduit des allocations, des pointeurs et des sauts mémoire incompatibles avec le déterminisme. On préfère des **tables plates** : un tableau contigu de niveaux `{prix, quantité, nombre d'ordres}` pour les meilleurs niveaux ou un petit instrument, une table ouverte (adressage ouvert) indexée par identifiant d'ordre pour le suivi complet, et des indices ou identifiants plutôt que des pointeurs. Le carnet travaille sur des indices stables : une table qui grandit ou réordonne ne doit pas invalider les références utilisées par les autres niveaux.

```text
Level { int64_t price; uint32_t qty; } -> 16 octets (padding final de 4)
TopBook { Level bid; Level ask; } -> 32 octets, aucune allocation
```

Un `TopBook` minimal stocke deux `Level` (32 octets) et vérifie `price > 0` à l'écriture ; il n'a ni profondeur, ni suppression, ni plusieurs instruments, mais il illustre le principe : tout tient dans l'objet, l'accès est direct, l'état est trivialement copiable pour un snapshot. Un carnet réel ajoute la profondeur (au moins 5 niveaux par instrument dans le projet), les mises à jour de quantité, les suppressions, les niveaux vides, les additions d'ordres au même prix et les snapshots. Les invariants — quantités non négatives, prix strictement positifs, cohérence du nombre d'ordres — sont vérifiés en test et, pour les moins coûteux, en debug.

Le compromis à connaître : une table plate indexée par prix suppose un pas de prix borné (un tick) et un nombre de niveaux fini ; un carnet sans limite de profondeur ou avec des prix très dispersés demande une structure plus riche (piles de niveaux, arbre compact dans une arène). Dans tous les cas, la mémoire est pré-allouée par instrument et par session, et le nombre de niveaux actifs est borné. La bonne question n'est pas « quelle structure est la plus élégante » mais « combien d'allocations, de lignes de cache et de sauts mémoire par message, et quel est le pire cas ».

[Approfondir : carnet compact et tables plates →](cours-complet.html#73-carnet-compact-et-tables-plates)

### Risque pré-trade, kill switch et réconciliation

Le **risque pré-trade** vérifie chaque ordre avant émission. La liste minimale : instrument autorisé et côté valide ; quantité strictement positive et inférieure à la limite par ordre ; prix dans une plage plausible (limite de variation) ; position courante plus ordre dans la limite ; notionnel sous le plafond ; débit d'ordres sous la limite par seconde ; **kill switch** inactif ; carnet complet et à jour (pas de gap non résolu). Chaque contrôle est local, borné et ne dépend ni d'une allocation ni d'un verrou non borné. L'ordre des contrôles va du plus simple au plus coûteux pour rejeter tôt.

Un exemple chiffré : quantité 100, prix 15 025 centimes, notionnel `100 × 15 025 = 1 502 500` centimes, sous un plafond de `1 000 000 000` (10 millions d'euros en centimes) ; position résultante `100 <= 10 000` ; la décision est `Accept`. Avec une quantité nulle, `Reject`. Le calcul doit convertir la quantité en `int64_t` **avant** de multiplier : sinon le mélange non signé 32 bits et signé 64 bits peut déborder ou convertir de façon surprenante. La vérification de position traite les deux côtés et les positions négatives ; un ordre de vente qui réduit une position n'est pas contrôlé comme un achat. Un vrai portail borne aussi la somme `position + quantité` contre le débordement.

Le **kill switch** n'est pas un arrêt brutal du thread : il bloque les nouveaux ordres, autorise les annulations et la réconciliation, et exige une action explicite pour reprendre. Il doit être testé en conditions réelles, y compris avec des ordres en vol. Les erreurs de risque sont journalisées de manière bornée — compteurs, échantillonnage, structuration — sans jamais écrire ni bloquer dans le hot path. La **réconciliation** compare l'état local (positions, ordres ouverts, séquences) à l'état de la bourse ou du broker ; elle est idempotente et reproductible après incident. Un snapshot et un rejeu permettent de reconstruire l'état local et de vérifier qu'il converge vers l'état de référence.

Le piège de conception le plus dangereux est de traiter le risque comme une fonction purement locale alors qu'il dépend d'un état partagé (position, ordres ouverts, kill switch) : cet état doit avoir un propriétaire unique, généralement le thread d'exécution ou de risque, et recevoir des commandes par file bornée. Un second piège est d'oublier les annulations dans le kill switch ou de rendre la reprise automatique après un incident : la reprise doit être explicite, journalisée et testée. Enfin, une décision de risque doit porter un identifiant, une séquence, un horodatage et la version de configuration, sinon l'audit après incident est impossible.

[Approfondir : risque pré-trade, kill switch et réconciliation →](cours-complet.html#74-risque-pre-trade-kill-switch-et-reconciliation)

> **À retenir** : un parseur ne fait jamais confiance à l'entrée : taille, longueur, bornes et valeurs sont vérifiées avant toute lecture, sans allocation ni exception. Un carnet se conçoit comme une structure plate et bornée, avec un état `incomplete` explicite en cas de gap. Le risque est un portail local, idempotent et testé, dont le kill switch bloque les nouveaux ordres mais laisse passer les annulations.

## 11. Mesure, benchmark et performance en CI

Mesurer est une discipline à part entière : un benchmark mal conçu mesure le démarrage, le cache chaud, le coût de l'horloge ou un travail supprimé par le compilateur. En HFT, la distribution compte plus que la moyenne : un système qui traite 99 % des messages en 2 µs mais dont le p99.9 atteint 2 ms n'est pas « presque bon », car les queues correspondent souvent aux moments où le marché bouge. Ce chapitre explique comment produire des chiffres honnêtes, reproductibles et utiles en CI.

### Horloges, coût de l'instrumentation et warm-up

Pour mesurer une durée, utilisez une **horloge monotone** : `std::chrono::steady_clock` en C++ portable, `clock_gettime(CLOCK_MONOTONIC_RAW)` en POSIX. Une horloge monotone ne recule pas lors d'un ajustement de l'heure système ; `gettimeofday` ou `CLOCK_REALTIME` peuvent sauter en arrière et ne conviennent pas aux durées. Sur x86, `rdtsc`/`rdtscp` donnent des cycles, à condition de connaître la fréquence du **TSC** (*Time Stamp Counter*) et de gérer le réordonnancement des instructions ; le TSC peut varier avec la fréquence turbo et entre cœurs, ce qui en fait un outil délicat pour des durées absolues. La valeur d'un appel `clock_gettime` via le **vDSO** (zone de code noyau mappée en espace utilisateur) est de quelques dizaines de nanosecondes. Si la fonction mesurée dure elle-même quelques centaines de nanosecondes, l'horloge et la boucle de mesure peuvent dominer le résultat.

Le premier piège est donc de mesurer le mauvais objet. Un petit programme qui prend `now()` avant et après une addition et enregistre la différence mesure surtout le coût de `now()` plus celui de l'enregistrement. Pour mesurer une fonction réelle, deux approches : soit enregistrer chaque latence individuelle quand la précision le permet, soit chronométrer un lot de K appels et diviser, en vérifiant que le travail n'a pas été supprimé. Le **warm-up** (échauffement) écarte les premières itérations : les caches, le TLB, le prédicteur de branche et la fréquence turbo se stabilisent après quelques milliers d'appels. Dans un exemple avec 1 000 000 d'itérations, ignorer les 10 000 premières est un choix courant ; publiez toujours combien d'itérations sont écartées et pourquoi.

Le deuxième piège est l'élimination du travail. Le compilateur supprime une opération dont le résultat n'est jamais utilisé, ou une boucle sans effet observable. Utilisez un résultat dépendant d'une entrée, accumulez-le dans une variable `volatile` (uniquement dans le harnais de mesure, jamais dans le code de production) ou passez par `benchmark::DoNotOptimize` et `ClobberMemory` si vous utilisez Google Benchmark. Le troisième piège est le bruit : fréquence variable, voisin sur la machine, migrations de thread, interruptions. Épinglez le thread (`taskset -c`), fixez ou mesurez la fréquence, répétez plusieurs runs et publiez la variabilité, pas seulement la médiane d'un run.

```text
mesure honnête = fonction isolée + résultat consommé + warm-up
               + thread épinglé + runs répétés + conditions documentées
```

N'oubliez pas que l'instrumentation modifie le système observé. Un compteur global incrémenté à chaque message, un histogramme non borné ou un log synchrone peuvent ajouter plus de latence que l'optimisation recherchée. En production, on utilise des compteurs par cœur et des histogrammes en mémoire, agrégés hors hot path par un thread de télémétrie.

[Approfondir : horloges et coût de l'instrumentation →](cours-complet.html#81-horloges-et-cout-de-linstrumentation)

### Histogrammes, percentiles et coordinated omission

Un **percentile** p (p50, p99, p99.9) est la valeur en dessous de laquelle se trouve p % des observations. Définissez précisément la convention : « plus petite valeur telle que p % des observations soient inférieures ou égales », ou interpolation entre deux rangs voisins. Un tri de 10 millions de valeurs coûte cher et consomme 80 Mo ; un **histogramme** — logarithmique ou à classes fixes — stocke la distribution en quelques centaines de cases avec une précision relative bornée, et se fusionne facilement entre threads. Pour des percentiles exacts sur un échantillon, triez ou utilisez un algorithme de sélection ; pour un service en production, l'histogramme par thread agrégé hors hot path est le bon compromis.

La stabilité statistique dépend du nombre d'échantillons. Un p99.9 calculé sur 1 000 mesures est en pratique le maximum ou presque : il n'est pas reproductible. Pour un p99.9 raisonnable, visez plusieurs dizaines de milliers d'observations ; pour un p99.99, des centaines de milliers. Publiez toujours le nombre d'échantillons, la période, la charge et les seuils. Un percentile sans débit ni durée ne veut rien dire : traitez 20 000 messages en 10 ms ou en 10 s donne le même p99 en microsecondes mais pas le même système.

Le **coordinated omission** est le biais le plus important des benchmarks de latence. Il survient quand le générateur en boucle fermée attend la réponse avant d'envoyer l'événement suivant : si le système marque une pause de 10 ms, les événements qui auraient dû arriver pendant cette pause ne sont jamais émis et la latence observée reste petite. Le benchmark « omet » les événements qu'il aurait dû coordonner. Pour le détecter, comparez une **boucle ouverte** — les échéances sont planifiées à l'avance et l'écart entre heure prévue et heure réelle est enregistré — à une boucle fermée. Un exemple : un générateur doit envoyer un message toutes les 100 µs ; s'il attend la réponse et que celle-ci prend 5 ms, il envoie 50 fois moins de messages et ne voit qu'une latence de 5 ms, alors que la vraie file d'attente aurait été de plusieurs dizaines de millisecondes.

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

[Approfondir : profilage avec perf et les PMU →](cours-complet.html#83-profilage-avec-perf-et-les-pmu)

### Microbenchmark reproductible et performance en CI

Un bon microbenchmark suit six règles : isoler la fonction mesurée et empêcher l'élimination du travail ; chauffer code, données et TLB ; épingler le thread et fixer ou mesurer la fréquence ; répéter plusieurs runs et publier la variabilité ; comparer A/B en alternance dans le même processus pour annuler la dérive thermique ; documenter CPU, compilateur, flags, charge et versions. Google Benchmark fournit `DoNotOptimize`, `ClobberMemory`, les répétitions et les statistiques ; un harnais autonome peut suffire pour un besoin simple. Un exemple de harnais compare `somme` sur 1 024 et 65 536 éléments : 1 024 tient dans les caches, 65 536 (512 Ko) commence à dépasser L1/L2. La boucle d'échauffement remplit les caches, puis 10 000 répétitions donnent une durée moyenne par appel ; pour une latence de queue, il faut enregistrer chaque durée, pas seulement la moyenne.

Les **tests de performance en CI** ne sont utiles que si l'environnement est contrôlé ; sinon ils produisent des échecs aléatoires et finissent désactivés. Recommandations : exécuter les benchmarks sur un **runner dédié** (même CPU, même image, même governor si possible) ; comparer à une **baseline** versionnée ; mesurer la variabilité et fixer des seuils tolérants (par exemple régression de plus de 10 % sur le p50 avec un test statistique) plutôt qu'un écart absolu ; séparer les tests fonctionnels bloquants des tests de performance ; conserver résultats, environnement et hash du binaire ; ne jamais comparer un build Debug ou ASan à un build Release. Un job type construit en Release, exécute le benchmark en JSON, puis un script compare au fichier de baseline avec `--max-regression 0.10`. Le seuil doit être justifié par la variabilité observée, et une régression volontaire (nouvel algorithme, fonctionnalité) doit pouvoir être acceptée par une mise à jour explicite de la baseline en revue.

Les benchmarks ne tournent pas dans le même job que les sanitizers, qui faussent les temps, ni sur le runner mutualisé qui compile les tests. Un rapport de benchmark minimum contient : CPU, nombre de cœurs et topologie, compilateur et flags, version du système, charge, nombre d'échantillons, durée, p50/p99/p99.9/max, débit et limites connues. Sans ces éléments, un chiffre n'est pas reproductible et ne doit pas servir à décider d'une optimisation.

[Approfondir : tests de performance en CI →](cours-complet.html#85-tests-de-performance-en-ci)

> **À retenir** : une latence se juge sur une distribution (p50, p99, p99.9, max) après warm-up, avec le bon nombre d'échantillons et sans coordinated omission. `perf` et les PMU expliquent un écart, un microbenchmark reproductible le prouve, et une baseline en CI le protège. Publiez toujours les conditions de mesure : sans elles, le chiffre est du bruit.

## 12. Architecture HFT et exploitation DevOps

Un moteur de trading à faible latence est un système distribué à l'intérieur d'une machine : réception marché, décodage, carnet, stratégie, risque, exécution, journalisation, supervision. La difficulté n'est pas seulement d'écrire une fonction rapide, mais de contenir la complexité : chaque état mutable a un propriétaire unique, les échanges se font par messages bornés, les défaillances sont détectées et le système peut être arrêté, rejoué ou réconcilié sans ambiguïté. Ce chapitre organise les briques des chapitres précédents en un système exploitable.

### Topologie single-writer et frontières

L'architecture **single-writer** est le principe central : le carnet appartient au thread de market data, la position au thread de risque ou d'exécution, la configuration est immuable après démarrage. Les autres threads ne modifient pas ces états directement ; ils envoient des commandes et reçoivent des événements. On élimine ainsi les verrous, les data races et les inversions d'ordre imprévisibles. La topologie type s'écrit comme une chaîne de boîtes reliées par des flèches, chaque flèche étant une file **bornée** avec un producteur et un consommateur identifiés :

```text
[Flux A] [Flux B] -> [Gateway] --SPSC--> [Market data / carnet]
                                            |
                                            +--SPSC--> [Stratégie]
                                                           |
                                                           +--SPSC--> [Risque]
                                                                          |
                                                                          +--SPSC--> [Exécution] -> [Venue]
                                                                          |
                                                                          +--> [Kill switch / audit]
```

Les commandes d'administration (kill switch, pause, snapshot, rechargement de configuration) passent par une file dédiée et sont appliquées par le thread propriétaire de l'état concerné. Le journal de décisions et le thread de télémétrie sont **hors du chemin critique** : ils reçoivent des copies, des compteurs ou des échantillons et ne bloquent jamais la production. Les flèches ne doivent pas former de cycle de files, sinon un blocage ou une file pleine peut geler le système ; chaque flèche a un budget de latence et une politique explicite quand la file est pleine (rejet, backpressure, arrêt, mode dégradé).

Les règles de conception se retiennent en une liste : un état mutable, un propriétaire ; aucune allocation après le démarrage ; files bornées avec politique de rejet ; pas de verrou dans le hot path (si inévitable, borné et mesuré) ; tout message validé et idempotent ; toute décision traçable (identifiant, séquence, horodatage, version de configuration) ; le mode dégradé est un état de première classe. Une file non bornée est un piège classique : sous surcharge, elle consomme toute la mémoire et introduit un délai non borné, alors qu'un rejet explicite préserve le déterminisme et la visibilité. De même, un journal synchrone dans le hot path transforme une rafale de marché en pause disque.

Un budget de latence par étage clarifie les arbitrages : par exemple 20 µs pour la réception et le décodage, 10 µs pour la mise à jour du carnet et la décision, 5 µs pour le risque et la sérialisation de l'ordre, le reste pour le réseau et la marge. Ces chiffres sont illustratifs et se mesurent ; leur rôle est de rendre explicite ce que chaque composant peut dépenser et de détecter l'étage qui dépasse. Sans budget, toute optimisation est locale et le bout en bout reste imprévisible.

[Approfondir : topologie d'un moteur didactique →](cours-complet.html#91-topologie-dun-moteur-didactique)

### Machines à états et modes dégradés

Un moteur doit avoir des états explicites : `Init`, `Warmup`, `Running`, `Degraded`, `Halted`, `Reconciling`. Une transition invalide est refusée, journalisée et exposée en métrique, pas ignorée. Les transitions attendues : `Init -> Warmup -> Running` ; `Running -> Degraded` ou `Halted` ; `Degraded -> Running` ou `Halted` ; `Halted -> Reconciling` ; `Reconciling -> Warmup` ou `Halted`. Le kill switch ne « tue » pas le thread : il fait passer l'état à `Halted`, bloque les nouveaux ordres, autorise les annulations et la réconciliation, et exige une action explicite pour reprendre.

Une machine à états se code avec une `enum class` et une fonction `transition(EngineState& courant, EngineState cible)` qui rend `true` si la transition est autorisée. `enum class` empêche les conversions implicites vers un entier ; un `switch` exhaustif (avec un cas par défaut de diagnostic) convertit l'état en `std::string_view` sans allocation. Chaque transition doit être testée : on vérifie qu'une transition légale met l'état à jour et qu'une transition illégale le laisse inchangé et rend `false`. En production, chaque transition émet un événement horodaté avec la cause et la version de configuration, sans écrire de log synchrone dans le hot path.

Le mode `Degraded` doit nommer sa cause et sa condition de retour : carnet incomplet (gap non résolu), flux B absent, horloge non synchronisée, risque en mode conservateur, file saturée. Un carnet incomplet peut autoriser la télémétrie et la réconciliation mais interdire les nouvelles décisions ; un flux absent peut déclencher un basculement sur un flux de secours ou un arrêt propre. La règle : le mode dégradé ne doit jamais produire d'ordre non contrôlé ni de blocage définitif ; il alerte et permet une reprise explicite. Le test de défaillance correspondant injecte un gap, un flux coupé, une file pleine, un disque plein ou une horloge dérivée, et vérifie que le système entre dans un état connu, alerte et se rétablit.

[Approfondir : machines à états et modes dégradés →](cours-complet.html#92-machines-a-etats-et-modes-degrades)

### Build, CI/CD, chaîne d'approvisionnement et configuration

La chaîne de livraison doit répondre à quatre questions : qui a construit quoi, à partir de quelle source, avec quels outils, et comment le vérifier. Les pratiques : un **build hermétique** (image ou environnement épinglé, dépendances verrouillées, aucun téléchargement silencieux pendant la compilation) ; une CI multi-configurations (Release, Debug+ASan/UBSan, TSan, analyse statique, tests, fuzzing court, benchmark dédié) ; la **reproductibilité** (`SOURCE_DATE_EPOCH`, chemins normalisés, compilateur et libc figés, hashes comparés) ; un **SBOM** généré au build et archivé avec l'artefact ; une **signature** de l'artefact et publication du hash ; une séparation des rôles (une PR non fiable ne peut ni lire les secrets de production ni publier) ; une rétention des symboles de debug dans un paquet séparé et des versions déployées.

Le pipeline se lit de gauche à droite : commit, lint et format, build Release, tests, ASan/UBSan, TSan, benchmark sur runner dédié contre baseline, génération du SBOM, packaging, signature, staging, canary ou paper trading, production avec rollback prêt. Un échec à n'importe quelle étape arrête le pipeline avant publication (*fail fast*). Le job de publication tourne sur une branche protégée et vérifie la signature avant de déployer ; le déploiement progressif (canary sur une fraction du trafic) permet de détecter une régression avant l'exposition complète. Un **rollback** n'est crédible que s'il a été testé et si l'artefact précédent est encore disponible et vérifié.

La **configuration** est traitée comme du code : versionnée, validée au démarrage (schéma, bornes, cohérence), avec un hash inclus dans les logs, les événements et les décisions. Un fichier de configuration invalide doit empêcher le démarrage, pas produire un moteur à demi configuré. Les secrets ne vont ni dans le binaire ni dans un fichier lisible par tous ; on utilise un coffre ou un agent d'identité et on charge les secrets en mémoire verrouillée si nécessaire. Un changement de configuration doit être réversible sans reconstruire le binaire. Le couplage entre version du binaire, version de configuration et hash d'artefact est ce qui rend un incident reproductible.

Un exemple de configuration validée : un fichier TOML ou YAML contient les instruments autorisés, les seuils de stratégie, les limites de risque, les capacités de files et les chemins de flux. Au démarrage, un schéma vérifie les types et les clés inconnues, puis des contrôles de cohérence vérifient les bornes (`max_position > 0`, `max_notional >= max_position × prix_max`, `taux de messages > 0`, limites de débit cohérentes entre elles). Un hash canonique de la configuration est calculé, journalisé et inclus dans chaque décision ; un rechargement à chaud n'est accepté que par le thread propriétaire et seulement pour les paramètres déclarés rechargables. Le déploiement suit des gates : build signé, tests verts, benchmark sous le seuil, configuration relue, canary sur une fraction du trafic ou paper trading, puis passage complet avec rollback prêt. Chaque gate a un responsable et une trace.

### Observabilité, runbook, sécurité et tests de défaillance

L'observabilité combine trois signaux : des **métriques** (latences par étage p50/p99/p99.9 et taux de dépassement du budget, occupations et rejets des files SPSC, gaps de séquence, doublons, messages invalides, état du carnet complet ou incomplet, dérive de position, ordres en vol, état du kill switch et des reconnexions, CPU par cœur, migrations, IRQ, fréquence, page faults, mémoire, latence disque, version et hash de l'artefact) ; des **logs structurés et bornés** (erreurs, changements d'état, décisions échantillonnées, sans secrets, avec rotation et débit limité) ; des **traces ou journaux de rejeu** permettant de reconstruire une décision. Les logs ne doivent jamais bloquer le hot path : ring buffer asynchrone, thread dédié, échantillonnage.

Le **runbook** d'incident suit une séquence : qualifier l'impact, la date de début et les métriques concernées ; sécuriser (kill switch si un risque de trading existe, préserver les journaux) ; collecter sans aggraver ; identifier la couche (réseau, horloge, mémoire, code, configuration) ; tester une hypothèse à la fois ; corriger ou revenir en arrière ; puis rédiger un post-mortem sans recherche de faute. Un runbook est un document opérationnel testé, pas une liste de vœux : chaque commande qu'il contient doit avoir été exécutée sur un environnement de test.

Les menaces principales sont les entrées réseau malformées, les dépendances compromises, les binaires non signés, les secrets exposés, les accès administrateur trop larges, les logs contenant des données sensibles et la configuration erronée. Les mesures correspondantes : valider toutes les entrées et fuzzer les parseurs ; compiler avec les protections adaptées et exécuter ASan/UBSan/TSan en CI ; limiter les privilèges du processus, isoler les cœurs et les interfaces, utiliser seccomp ou les capabilities si le contexte le permet ; vérifier les dépendances (hash, licences, vulnérabilités) ; signer et vérifier les artefacts ; tester les défaillances (perte de flux, gap, dérive d'horloge, disque plein, mémoire épuisée, file pleine, kill switch, redémarrage avec snapshot, rejeu). Un test de défaillance réussi ne produit jamais d'ordre non contrôlé, de fuite mémoire, de blocage définitif ou de corruption d'état : le système entre dans un mode connu, alerte et permet une reprise explicite.

[Approfondir : chaîne d'approvisionnement et livraison →](cours-complet.html#93-build-cicd-et-chaine-dapprovisionnement)

[Approfondir : observabilité, logs et exploitation →](cours-complet.html#94-observabilite-logs-et-exploitation)

> **À retenir** : un état, un propriétaire ; une file, une borne et une politique ; un mode dégradé, une cause et un chemin de retour. Le build et la configuration sont versionnés, signés et reproductibles, les logs sont hors du hot path, et chaque défaillance a un runbook testé. L'exploitabilité fait partie de la performance : un moteur rapide qu'on ne peut ni diagnostiquer ni arrêter proprement est un risque, pas un atout.

## 13. Projet final — mini moteur HFT

Le projet final n'est pas un moteur de trading complet : c'est un système didactique crédible qui prouve que vous savez relier décodage, carnet, décision, risque, exécution simulée, mesure, tests et exploitation. Le périmètre est volontairement réduit pour que chaque exigence soit démontrable et évaluable. Un moteur réel ajoute des dizaines de contraintes (venues, protocoles, conformité, colocation, haute disponibilité) ; les principes, eux, sont les mêmes. Le moteur tourne en **paper trading** uniquement : aucune connexion à une bourse réelle, aucun ordre réel.

### Périmètre fonctionnel et invariants

Le moteur reçoit un flux binaire synthétique de market data au format du chapitre 10, met à jour un carnet pour au moins deux instruments, calcule une décision simple (par exemple un signal de déséquilibre entre quantités bid et ask par rapport à un seuil), passe la décision au portail de risque, puis émet un ordre simulé vers un exécuteur en mémoire. Il expose un état de santé, un kill switch et un journal de décisions borné. Les exigences minimales se lisent comme une liste de contrats :

1. **Market data** : parseur zéro-allocation, validation des bornes, big-endian, gestion des séquences, gaps, doublons, messages tronqués et types inconnus.
2. **Carnet** : top-of-book et au moins 5 niveaux par instrument, mise à jour sans allocation après démarrage, indicateur `complete`/`incomplete`, détection de croisement.
3. **Stratégie** : règle déterministe et documentée, paramètres dans une configuration validée, aucune allocation dans la décision.
4. **Risque** : limites de quantité, position, notionnel et débit, kill switch, mode dégradé si carnet incomplet, décisions idempotentes.
5. **Exécution simulée** : file d'ordres en mémoire, identifiants monotones, accusés et positions, aucun ordre réel.
6. **Concurrence** : au moins deux états à propriétaire unique reliés par une file SPSC bornée (par exemple market data → stratégie → risque/exécution), pas de verrou dans le hot path.
7. **Observabilité** : métriques par étage (p50/p99/p99.9/max), occupations de files, rejets, gaps, kills, version et hash de configuration, logs structurés hors hot path.
8. **Exploitation** : arrêt propre, redémarrage avec snapshot ou rejeu, procédure de kill switch et de reprise, runbook d'incident.

Hors périmètre : connexion réelle à une bourse, DPDK ou AF_XDP obligatoire, apprentissage automatique, ordres réels, haute disponibilité multi-machines. Ces sujets peuvent être mentionnés comme extensions, à condition de ne pas masquer le cœur du livrable. Les **invariants** du système sont explicites et testés : `bid < ask` ou croisement signalé ; quantité et prix strictement positifs ; position dans les limites ; séquence traitée au plus une fois ; ordre émis seulement après acceptation du risque ; aucune allocation après le démarrage. Un invariant violé doit être détectable, journalisé et, si possible, conduire à un mode dégradé plutôt qu'à une continuation silencieuse.

Le **budget de latence** par étage fait partie du périmètre : par exemple un décodage sous 20 µs au p99, une décision sous 10 µs, un risque sous 5 µs, une latence de bout en bout mesurée et publiée avec le débit. Ces valeurs sont des cibles à justifier et à mesurer, pas des constantes magiques. Le projet doit aussi documenter ce qui n'est pas mesuré ou testé : une limite honnête vaut mieux qu'une affirmation invérifiable.

[Approfondir : périmètre fonctionnel obligatoire →](cours-complet.html#101-perimetre-fonctionnel-obligatoire)

### Architecture attendue et organisation du dépôt

L'architecture reprend la topologie single-writer du chapitre 12, en version réduite : un générateur de flux alimente une gateway qui publie par file SPSC vers le thread market data et son carnet ; celui-ci publie des décisions vers la stratégie, qui passe par le risque et le kill switch avant d'atteindre l'exécuteur simulé. Un canal séparé mène au journal et aux compteurs, hors hot path. Les commandes d'administration (kill switch, snapshot, rechargement de configuration) arrivent par une file dédiée et sont appliquées par le thread propriétaire de l'état.

```text
[Générateur] -> [Gateway] --SPSC--> [MarketData/Carnet] --SPSC--> [Stratégie]
                                                                    |
                                                                    v
[Exécuteur simulé] <--SPSC-- [Risque + Kill switch] <--SPSC-- [Décision]
       |
       +--> [Journal / Compteurs] (hors hot path)
[Admin] -> commandes validées -> kill switch, snapshot, rechargement config
```

Le document d'architecture doit justifier six points : pourquoi chaque état a un seul propriétaire ; pourquoi chaque file est bornée et quelle est sa politique quand elle est pleine ; quelles allocations existent au démarrage et pourquoi il n'y en a plus dans le hot path ; comment séquences, snapshots et redémarrages préservent la cohérence ; quel est le budget de latence par étage et comment il est mesuré ; quelles défaillances sont testées et quel mode dégradé est attendu. Un **ADR** (*Architecture Decision Record*) court par décision importante — par exemple les frontières de threads et les files — suffit pour tracer le « pourquoi » et les alternatives écartées.

L'organisation du dépôt sépare le cœur testable du point d'entrée :

```text
projet/
├── CMakeLists.txt, CMakePresets.json
├── include/hft/...
├── src/  feed.cpp book.cpp strategy.cpp risk.cpp executor.cpp main.cpp
├── tests/ test_parser.cpp test_book.cpp test_risk.cpp test_pipeline.cpp
├── bench/ bench_pipeline.cpp
├── config/paper.toml
└── docs/ architecture.md adr-001-boucles-et-threads.md runbook.md
```

`hft_core` est une bibliothèque statique qui contient feed, book, strategy, risk et executor ; `main.cpp` ne fait que câbler les composants et gérer l'arrêt propre. Les tests lient `hft_core` et vérifient chaque composant puis l'intégration ; `bench/` est un binaire séparé pour ne pas polluer les tests ; la configuration est versionnée et validée au démarrage. Le `CMakeLists.txt` minimal déclare C++20, `hft_core` avec ses includes `PUBLIC`, l'exécutable de démonstration, un exécutable de tests et l'option ASan propagée en `PUBLIC` pour la compilation et la liaison. Les presets `release`, `asan` et `tsan` utilisent des répertoires de build distincts. Un build propre depuis un clone doit fonctionner avec les commandes documentées, sans téléchargement non maîtrisé.

[Approfondir : architecture attendue et justification →](cours-complet.html#102-architecture-attendue-et-justification)

### Étapes conseillées et budget de temps

Le projet se mène en six étapes, avec un budget indicatif de 8 à 12 heures :

1. **Cadrage et configuration (1 h)** : rédiger une page de périmètre, le format binaire, les paramètres de stratégie et de risque, les invariants. Valider la configuration au démarrage (types, bornes, cohérence, hash) et refuser de démarrer si elle est invalide.
2. **Flux, parseur et carnet (2 à 3 h)** : réutiliser ou améliorer les briques des TP 2, 4 et 6. Écrire des tests unitaires et un test de robustesse avec messages tronqués, longueurs incohérentes, prix négatifs, séquences dupliquées et gaps. Exécuter sous ASan/UBSan.
3. **Décision, risque et exécution simulée (2 h)** : implémenter une stratégie déterministe (par exemple acheter si `bid_qty / (bid_qty + ask_qty) > seuil`, vendre si inférieur à `1 - seuil`, sinon ne rien faire). Chaque décision porte un identifiant, une séquence, un horodatage et la version de configuration. Le risque vérifie chaque ordre ; l'exécuteur simulé tient position et ordres ouverts.
4. **Concurrence, files et arrêt propre (1 à 2 h)** : relier les étages par des files SPSC bornées avec politiques explicites. Les commandes d'administration sont traitées par le propriétaire de l'état. L'arrêt propre gère un signal, draine les files, arrête les threads, vide les compteurs et sort avec le code 0.
5. **Mesure, tests et CI (2 h)** : ajouter un harnais qui mesure chaque étage et la latence de bout en bout sur un flux représentatif, avec warm-up, nombre d'échantillons et percentiles. Ajouter une CI : format et lint, build Release, tests, ASan/UBSan, TSan, et un job de benchmark avec comparaison à une baseline ou au moins publication des résultats.
6. **Documentation et démonstration (1 h)** : rédiger README, architecture, ADR et runbook. Préparer une démonstration reproductible : lancement du flux, état nominal, perte de flux ou gap, kill switch, reprise après snapshot ou rejeu, arrêt propre. La démonstration affiche métriques et décisions, sans jamais envoyer d'ordre réel.

Chaque étape produit un artefact et un test observable : étape 1, configuration validée et ADR ; étape 2, `feed.cpp`/`book.cpp` et tests de messages tronqués, prix invalides, gaps et doublons ; étape 3, `strategy.cpp`/`risk.cpp`/`executor.cpp` et tests de limites et d'idempotence ; étape 4, files SPSC et `main.cpp` avec test sous TSan et arrêt propre ; étape 5, `bench/` et CI avec sanitizers et rapport de percentiles ; étape 6, README, architecture, runbook et démonstration d'incident. Si une étape ne produit pas un artefact ou un test observable, elle n'est pas terminée. Lors de la relecture, suivez l'ordre du chapitre 3 : flux de données et propriétaires, puis invariants, puis erreurs, puis tests.

[Approfondir : étapes conseillées →](cours-complet.html#104-etapes-conseillees)

### Critères d'acceptation, barème et démonstration

Le rendu est accepté si : un build propre depuis un clone fonctionne avec les commandes documentées et sans téléchargement non maîtrisé ; les tests unitaires et d'intégration passent, y compris sous ASan/UBSan et TSan pour la concurrence ; le parseur rejette proprement les entrées malformées sans crash ni lecture hors bornes ; le carnet reste cohérent après doublons, gaps et snapshots ; le risque rejette les ordres hors limites et le kill switch bloque les nouveaux ordres tout en permettant les annulations ; le hot path ne contient aucune allocation après démarrage, vérifié par revue de code et, si possible, par un compteur d'allocations ou un hook ; les métriques, logs et décisions permettent de reconstruire un incident ; la démonstration d'incident et de reprise est reproductible ; l'artefact est reproductible et son hash est publié avec la version et la configuration ; le rapport de benchmark documente CPU, compilateur, flags, charge, nombre d'échantillons, p50/p99/p99.9/max et limites.

Le barème indicatif sur 100 points donne le poids relatif des dimensions : fonctionnel (parseur, carnet, stratégie, risque, exécution simulée) 25 points ; concurrence (propriété des états, SPSC bornées, absence de data race, arrêt propre) 15 ; performance (zéro allocation hot path, choix de structures, mesure et analyse) 15 ; tests (unitaires, intégration, entrées malformées, ASan/UBSan/TSan) 15 ; DevOps (build reproductible, CI, configuration, artefact, secrets, SBOM/signature si applicable) 15 ; exploitation (observabilité, kill switch, runbook, démonstration d'incident et reprise) 10 ; documentation (architecture, ADR, README, limites et extensions) 5. Une implémentation simple mais correcte, mesurée et bien testée vaut mieux qu'une architecture ambitieuse non vérifiée.

La démonstration orale suit quelques questions clés. Pourquoi le projet sépare-t-il stratégie, risque et exécution ? Parce que chaque état a un propriétaire et que les responsabilités se testent isolément ; le risque peut refuser une décision sans que la stratégie connaisse les limites. Quelles preuves fournir pour affirmer que le hot path n'alloue pas ? Revue de code, compteur d'allocations ou hook sur `operator new`, et absence de conteneur allouant dans les chemins chauds. Pourquoi un snapshot et un rejeu sont-ils tous deux utiles ? Le snapshot restaure vite un état complet ; le rejeu reconstruit depuis les entrées et prouve le déterminisme ; l'un vérifie l'autre. Que doit démontrer la scène de kill switch ? Le blocage des nouveaux ordres, la possibilité d'annuler les ordres en vol, la réconciliation et une reprise explicite. Pourquoi ne jamais se connecter à une bourse réelle ? Parce que le projet est didactique : un bug d'implémentation ne doit jamais pouvoir engager de l'argent réel.

> **À retenir** : le projet final prouve la chaîne complète — flux binaire validé, carnet cohérent, décision traçable, risque borné, exécution simulée, files SPSC, mesure, CI et runbook. Chaque exigence s'appuie sur un test ou un artefact observable. Restez dans le périmètre, documentez les limites, et préférez un système modeste qui se démontre à une architecture impressionnante qui ne se vérifie pas.

## Parcours de révision

Ce parcours tient en 2 à 4 heures et suppose une première lecture du condensé. Il alterne relecture active, questions et exercices courts. Écrivez vos réponses avant de relire le chapitre : la récupération en mémoire est ce qui fixe les connaissances.

### Séance 1 — socle et outillage (60 à 75 minutes)

Relisez les chapitres 1 à 4 en vous posant les questions suivantes. Pour le C : quelles sont les quatre étapes de la compilation, et quel outil observe chacune ? Quelle est la différence entre un débordement non signé et un débordement signé ? Comment l'ordre des champs change-t-il `sizeof` ? Quels sont les trois bugs mémoire classiques et comment les sanitizers les détectent-ils ? Pour le C++ : qu'est-ce que le RAII, la règle de zéro, une référence pendante, le déplacement et l'élision de copie ? Pour la lecture de code : déroulez les sept étapes sur un petit extrait de parseur ou de calcul de notionnel. Pour le build : pourquoi ASan et TSan ne se combinent-ils pas, que fait `-DNDEBUG` à un `assert`, et pourquoi `-march=native` interdit-il la portabilité ?

Exercice court : écrire un `struct` de 5 champs dont la taille passe de 24 à 16 octets par simple réordonnancement, avec `static_assert` sur `sizeof` et `offsetof`. Puis écrire un `CMakeLists.txt` minimal avec deux cibles et une option de sanitizer liée correctement en compilation et en liaison. Vérifiez de mémoire les commandes `cmake -S . -B build`, `cmake --build`, `ctest`.

### Séance 2 — layout, microarchitecture et mémoire (60 à 75 minutes)

Relisez les chapitres 5 à 7. Questions : pourquoi `std::span` ne prolonge-t-il pas la durée de vie d'un buffer ? Quand choisir AoS plutôt que SoA ? Quels sont les coûts approximatifs de L1, L2, L3 et DRAM ? Qu'est-ce que le false sharing et comment le confirmer avec `perf c2c` ? Pourquoi le pré-touch doit-il être fait par le thread et sur le nœud qui utiliseront la mémoire ? Qu'explique un taux élevé de `branch-misses` ? Quelle différence entre `-O3`, LTO et PGO ?

Exercices courts : calculer le nombre de pages de 4 Ko et de lignes de cache de 64 octets dans un buffer de 2 Mo, puis le nombre de défauts de page évités par le pré-touch. Comparer mentalement une boucle qui lit 8 octets par élément en AoS et en SoA sur 1 000 000 d'éléments : quels octets sont chargés ? Réécrire une condition imprévisible en version sans branche et expliquer dans quels cas elle est plus lente. Imaginer un compteur par cœur non aligné et décrire le symptôme observé quand on passe de 1 à 4 threads.

### Séance 3 — concurrence, réseau et décodage (60 à 75 minutes)

Relisez les chapitres 8 à 10. Questions : définir data race, atomicité, relation synchronizes-with et les cinq ordres mémoire. Pourquoi les indices d'une file SPSC sont-ils monotones ? Quelles opérations entourent l'écriture du slot et sa lecture ? Pourquoi un spinlock peut-il être pire qu'un mutex ? Quels sont les niveaux de la pile réseau et leurs coûts respectifs ? Pourquoi `recvfrom` peut-il tronquer un datagramme sans erreur ? Quelles vérifications fait un parseur avant de lire chaque champ ? Comment traiter un doublon, un gap, un message hors ordre et un saut de session ? Que doit faire un kill switch aux ordres en vol ?

Exercices courts : écrire de mémoire le protocole `push`/`pop` d'un SPSC avec `release`/`acquire`, puis le comparer au cours. À partir d'un en-tête de 12 octets et d'une charge de 28, calculer les offsets de `seq`, `symbol`, `bid`, `bid_qty`, `ask`, `ask_qty`. Calculer le notionnel d'un ordre de 300 unités à 12 345 centimes et dire s'il passe un plafond de 3 000 000 centimes. Décrire les états d'une machine à états et les transitions interdites.

### Séance 4 — mesure, architecture et projet (45 à 60 minutes)

Relisez les chapitres 11 à 13. Questions : pourquoi la moyenne est-elle insuffisante et combien d'échantillons pour un p99.9 stable ? Qu'est-ce que le coordinated omission et comment le détecter ? Quels compteurs `perf` regarder pour un problème de cache, de TLB, de branche ou de planification ? Quelles sont les règles d'un microbenchmark reproductible ? Qu'est-ce qu'un test de performance en CI sain ? Pourquoi une file non bornée est-elle dangereuse ? Quels signaux d'observabilité sont minimaux ? Que contient un runbook ? Quelles preuves exigées pour le projet final ?

Exercice synthèse : concevoir sur papier la topologie d'un mini moteur (générateur, gateway, market data, stratégie, risque, exécution, journal), nommer le propriétaire de chaque état, la capacité et la politique de chaque file, le budget de latence par étage et les trois tests de défaillance prioritaires. Si le temps le permet, coder le parseur et un test de fuzz court plutôt que de relire une troisième fois.

### Astuces de révision

- Expliquez chaque notion à voix haute en une phrase, puis en trois phrases avec un exemple chiffré ; si vous bloquez, c'est le chapitre à relire.
- Écrivez les commandes reflexes sans aide : `cmake`, `ctest`, `perf stat`, `numactl -H`, `nm -C`, `taskset -c`, lecture d'un `gdb` minimal.
- Pour les chiffres, retenez les ordres de grandeur et sachez les justifier, pas les décimales.
- Refaites les calculs de layout, de notionnel, de pages et de pourcentages à la main : ce sont les questions les plus faciles à poser à l'oral.
- Les liens « Approfondir » du condensé pointent vers la section exacte du cours complet : utilisez-les pour combler un point précis, pas pour relire tout le module.

## Si vous ne retenez que dix choses

1. **Correction d'abord** : un débordement signé, une lecture hors bornes, une fuite ou une data race rendent toute mesure de performance vide de sens. Warnings stricts, sanitizers et tests passent avant l'optimisation.
2. **Le build est un produit** : compilateur et dépendances épinglés, options par cible, configurations Release et diagnostic séparées, artefact hashé, reproductible et signé. Un incident se rejoue avec le même binaire.
3. **Le layout est une décision** : types de largeur fixe, unités explicites, champs triés par alignement, `static_assert` sur taille et offsets, AoS ou SoA selon la boucle chaude. Le format filaire se documente et se valide octet par octet.
4. **Zéro allocation dans le hot path** : arènes et pools pré-alloués au démarrage, pré-touch des pages, vues `std::span` et `string_view` non propriétaires, aucun conteneur qui alloue par message.
5. **La mémoire physique gouverne** : caches, TLB et NUMA coûtent plus que les instructions. Alignez les objets contentieux, éliminez le false sharing, placez les buffers sur le nœud du thread qui les utilise.
6. **Single-writer et SPSC** : un état mutable, un propriétaire ; des files bornées à indices monotones, alignées, avec écriture des données puis `release` de l'indice et lecture `acquire` avant les données. `relaxed` pour les statistiques, jamais pour publier des données ; `volatile` n'est pas une synchronisation.
7. **Un parseur ne fait jamais confiance à l'entrée** : vérifier taille, longueur, bornes et valeurs avant toute lecture, gérer doublons, gaps et hors ordre, exposer un état incomplet du carnet plutôt que de corrompre l'état.
8. **Le risque est local, borné et testé** : limites de quantité, position, notionnel et débit, kill switch qui bloque les nouveaux ordres mais autorise les annulations, décisions idempotentes et traçables, réconciliation et rejeu.
9. **La latence est une distribution** : warm-up, échantillons suffisants, p50/p99/p99.9/max, boucle ouverte pour éviter le coordinated omission, conditions de mesure documentées, `perf` et les PMU pour expliquer, baseline en CI pour protéger.
10. **L'exploitabilité fait partie du système** : états explicites et modes dégradés avec cause et retour, logs et métriques hors hot path, configuration validée et hashée, runbook et tests de défaillance. Un moteur qui ne s'arrête ni ne se réconcilie proprement n'est pas plus sûr parce qu'il est rapide.
