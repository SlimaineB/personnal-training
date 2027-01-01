# Module 1 : Ownership, borrowing, lifetimes

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Ce module est le cœur de Rust. Il faut cesser de raisonner en termes de « copie ou référence » pour penser en **responsabilités** : qui possède la ressource, qui la prête, combien de temps le prêt reste valide. Le compilateur transforme ces questions en erreurs concrètes, et la plupart des conflits révèlent une API ou une responsabilité mal placée.

## 2. L'intuition

> **À retenir**
> - Chaque valeur a un propriétaire unique ; move et drop en découlent.
> - Soit plusieurs `&T`, soit un seul `&mut T`, jamais les deux simultanément.
> - Les lifetimes expriment des relations de durée, pas des durées mesurées.
> - Choisir qui possède est une décision de conception ; `clone`, `Rc<RefCell<_>>` et lifetimes ne sont pas des rustines par défaut.

## 3. La construction mentale

![Carte du chapitre : Module 1 : Ownership, borrowing, lifetimes](assets/parcours/01-ownership.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Propriété, move et drop**
- **Emprunts, règles d'aliasing et slices**
- **Lifetimes sans mystère**
- **Concevoir avec le borrow checker**

## 4. Le mécanisme réel

### Propriété, move et drop

**Définitions.** Une **valeur** est une donnée vivante ; son **propriétaire** est la variable ou le champ responsable de sa destruction. Un **move** transfère cette propriété : l'ancienne variable devient inutilisable, même si aucun octet n'a été copié. `Copy` autorise une copie implicite bit à bit pour les types simples (entiers, booléens, références partagées, tuples de tels types) ; `Clone` exige une copie explicite, éventuellement coûteuse. **RAII** (Resource Acquisition Is Initialization) désigne la libération automatique par le destructeur `Drop` à la fin de la portée : fichiers, sockets, verrous et buffers sont libérés de façon déterministe.

**Analogie.** Un livre de bibliothèque a un propriétaire unique qui doit le rendre. Le prêter à plusieurs lecteurs correspond à `&T` ; le confier à un seul annotateur correspond à `&mut T` ; une **lifetime** est la date de retour inscrite sur le bon de prêt. Un livre déplacé change de porteur : l'ancien n'a plus le droit de le référencer.

**Chiffres et layout.** Un `String` occupe 24 octets sur une pile 64 bits (pointeur, longueur, capacité) et son buffer vit sur le tas ; `Option<String>` occupe aussi 24 octets grâce à la **niche** du pointeur non nul, tandis que `Option<u32>` en occupe 8 (valeur plus discriminant). Un `Vec<T>` est également un triplet de 3 mots machine. Ces détails comptent quand on stocke des millions de valeurs.

**Drop et move partiel.** Un type qui implémente `Drop` ne peut pas être démonté champ par champ sans précaution : le compilateur interdit de déplacer un champ hors d'un tout qui a un destructeur, sauf via `mem::take` ou `ManuallyDrop`. Un move partiel laisse le reste utilisable si le type n'a pas de `Drop`, mais rend le tout inutilisable.

**Pièges.** `clone()` sur un grand buffer coûte une allocation et une copie ; `Copy` ne doit pas masquer une ressource (ne rendez jamais `Copy` un type qui possède un handle). Retenez que `let y = x;` déplace un `String` mais copie un `i32`, et que passer une valeur à une fonction est aussi un move.

### Emprunts, règles d'aliasing et slices

Un **emprunt partagé** `&T` permet la lecture sans transfert de propriété ; plusieurs `&T` peuvent coexister. Un **emprunt mutable** `&mut T` est exclusif : pendant sa durée, personne d'autre ne peut lire ni écrire la valeur, pas même son propriétaire. Ces deux règles d'**aliasing** (soit plusieurs lecteurs, soit un seul écrivain) sont vérifiées à la compilation par le **borrow checker**. Depuis les **NLL** (non-lexical lifetimes), un emprunt se termine à sa dernière utilisation réelle, pas à la fin du bloc.

**Définitions.** Une **slice** `&[T]` ou `&str` est un **pointeur épais** : adresse plus longueur. Elle emprunte une séquence sans la posséder, ce qui permet de passer des vues sur un buffer sans allouer. La **variance** décrit la manière dont les lifetimes se propagent : `&'a T` est covariant en `'a` (une référence à vie longue se raccourcit), tandis que `&'a mut T` est invariant en `T`, ce qui empêche de glisser un type à vie courte dans un emplacement mutable.

**Exemple chiffré.** Un parseur reçoit un fichier de 10 Mo. S'il découpe chaque ligne en `String`, il recopie potentiellement 10 Mo ; s'il produit des `&str` pointant dans le buffer d'entrée, il ne fait que stocker des couples (adresse, longueur), soit 16 octets par vue sur 64 bits, et zéro allocation. La contrepartie est que ces vues ne peuvent pas survivre au buffer : la lifetime l'exprime.

**Règles pratiques.** Pour lire, préférez `&str` et `&[T]` ; pour posséder, `String` et `Vec<T>` ; pour posséder seulement si nécessaire, `Cow<'a, str>`. Dans une struct, stocker une référence impose un paramètre de lifetime explicite ; stocker la donnée possédée simplifie souvent l'API. Un emprunt mutable ne peut pas coexister avec un autre accès, même en lecture, ce qui interdit de muter une collection pendant qu'on l'itère par référence.

**Pièges.** Le motif « je parcours `Vec` et j'y ajoute un élément » ne compile pas : l'itérateur emprunte le vecteur. Collectez les indices ou les données nécessaires, puis modifiez, ou utilisez `retain`, `drain` ou un index explicite. De même, renvoyer une référence vers une variable locale est refusé : elle mourrait avant l'appelant.

### Lifetimes sans mystère

Une **lifetime** (`'a`) est une contrainte de relation entre références, pas une durée mesurée à l'exécution. Elle dit par exemple « la référence retournée vit au plus aussi longtemps que l'entrée ». Le plus souvent, l'**élision** les rend implicites : une fonction à un seul paramètre référence retourne une référence de même lifetime. Dans une struct emprunteuse, il faut nommer le paramètre : `struct Vue<'a> { texte: &'a str }`.

**Pourquoi `'static`.** `'static` désigne une donnée valable pour toute l'exécution : littéraux, variables globales immuables, allocations fuitées volontairement (`Box::leak`). Une `&'static str` peut se raccourcir en `&'a str` par covariance, l'inverse est faux. Attention : `T: 'static` ne signifie pas que `T` vit éternellement, mais qu'il ne contient aucune référence de durée plus courte que le programme ; un `String` possédé est `'static`.

**Analogie.** La lifetime est le **bon de prêt** qui relie la fiche (la référence) au livre (la donnée). Le compilateur ne chronomètre pas la lecture ; il vérifie que le livre reste sur l'étagère tant qu'une fiche circule. Deux fiches sur le même livre sont permises pour lire, mais une fiche « annotation » exclut toutes les autres.

**Cas concrets.** `fn premier<'a>(s: &'a str) -> &'a str` renvoie une vue liée à l'entrée. Si une fonction prend `(&'a str, &'a str) -> &'a str`, elle doit choisir une donnée qui vit au moins aussi longtemps que les deux : souvent on écrit `fn choisir<'a>(a: &'a str, b: &'a str) -> &'a str` et le compilateur impose que `'a` soit l'intersection de vivacité. Les lifetimes dans les types génériques (`Iter<'a, T>`) documentent les emprunts internes ; les macros et les dérives (`#[derive(Clone)]`) gèrent la plupart des cas.

**Pièges.** Ajouter des lifetimes partout ne résout rien si la responsabilité est mauvaise. Une struct qui emprunte un buffer d'entrée complique les tests et le stockage ; si la donnée doit survivre, possédez-la ou utilisez `Arc<str>`. Ne cherchez pas à « allonger » une référence locale : c'est impossible par construction.

### Concevoir avec le borrow checker

Le borrow checker n'est pas un obstacle arbitraire : chaque diagnostic pointe un endroit où deux responsabilités se chevauchent. Lisez la **note** et la suggestion : « value borrowed here after move », « cannot borrow as mutable because it is also borrowed as immutable », « returns a value referencing data owned by the current function ». Ces trois messages couvrent une grande partie des débuts.

**Stratégies de refactor.** Pour un conflit d'emprunt, demandez-vous qui devrait posséder : passer un `&mut` au lieu d'un `&`, déplacer la mutation dans une méthode, scinder un gros `struct` en deux (souvent la solution : deux champs distincts peuvent être empruntés mutuellement), ou retourner une valeur au lieu d'écrire dans un paramètre. Pour un graphe, préférez des **indices** (`Vec<Noeud>` + `Vec<usize>`) ou une **arena** plutôt qu'une forêt de `Rc<RefCell<...>>`. Pour des données partagées en lecture, `Arc<T>` suffit tant qu'il n'y a pas de mutation ; `RefCell` et `Mutex` ne sont à introduire qu'après avoir vérifié que le partage est réel.

**Définitions.** `Rc<T>` partage la propriété sur un seul thread ; `Arc<T>` est sa version atomique pour plusieurs threads. `RefCell<T>` déplace les vérifications d'emprunt à l'exécution et peut paniquer en cas de conflit ; `Cell<T>` copie des valeurs simples sans référence. `Cow<'a, T>` emprunte ou possède selon la modification.

**TP et mesure.** Un parseur de tokens **zéro-copie** stocke typiquement `enum Token<'a> { Mot(&'a str), Nombre(u64), Ponct(char) }` et parcourt le buffer avec un index. On évite ainsi une allocation par token ; sur 1 million de tokens, cela économise potentiellement des dizaines de mégaoctets et des millions d'appels à l'allocateur. Le prix est une lifetime liée au buffer, ce qui est acceptable tant que le parseur et la consommation restent dans la même portée.

**Pièges.** `Rc<RefCell<T>>` pour tout est un anti-pattern : il déplace les erreurs à l'exécution, crée des cycles de références (`Rc` fuit si le graphe est cyclique, d'où `Weak`), et masque une architecture floue. De même, `clone()` pour « satisfaire le compilateur » masque souvent un partage ou une propriété mal définis ; mesurez avant de céder.

## 5. L'application

**Objectifs du chapitre**

- Expliquer move, copy, drop, emprunts partagés/mutables et les règles d'aliasing sans réciter par cœur.
- Choisir entre posséder (`T`), emprunter (`&T`, `&mut T`), cloner, partager (`Rc<T>`, `Arc<T>`) ou utiliser des indices.
- Écrire des lifetimes explicites quand elles clarifient une API, et comprendre l'élision et les structs emprunteuses.
- Concevoir des API qui évitent les conflits du borrow checker au lieu de les contourner par `clone()`/`RefCell`.
- Réaliser le TP 1 : un parseur de tokens zéro-copie qui emprunte le buffer d'entrée.

**Mise en pratique guidée**

- **1.4 TP 1 : Parseur de tokens zéro-copie** — écrire un lexer simple qui produit des tokens empruntant le buffer d'entrée, sans allouer de `String` par token, et l'utiliser pour parser une ligne de commande ou une requête.

## 6. La vérification

1. Pourquoi Rust interdit-il d'utiliser `s1` après `let s2 = s1` pour un `String`, et pourquoi un entier est-il autorisé ?
2. Que signifie « plusieurs lecteurs ou un seul écrivain » et comment le compilateur l'applique-t-il ?
3. Quand une lifetime explicite est-elle nécessaire ? Que signifie `'static` pour une référence et pour un type `T: 'static` ?
4. Pourquoi `RefCell`/`Rc<RefCell<T>>` peut-il poser problème, et quelles alternatives privilégier ?
5. Pourquoi une struct emprunteuse ne peut-elle pas être stockée arbitrairement dans une collection possédée ?

<details>
<summary>Réponses</summary>

1. Parce que `String` possède un buffer alloué : le move transfère la propriété pour éviter une double libération :
    - Un entier est `Copy`, la copie est bon marché et ne possède pas de ressource, donc l'original reste valide.

2. Un `&T` peut être dupliqué tant que la donnée n'est pas modifiée :
    - Un `&mut T` est exclusif, aucun autre emprunt ni usage du propriétaire n'est permis pendant sa durée de vie.
    - Le compilateur (borrow checker) l'applique statiquement.

3. Quand plusieurs entrées pourraient être à l'origine de la sortie ou que la relation n'est pas unique :
    - `'static` pour une référence : valable toute la durée du programme
    - Pour un type `T: 'static` : le type ne contient pas de références empruntées de durée plus courte (il peut contenir des données possédées ou des références `'static`).

4. Parce que les vérifications d'emprunt se font à l'exécution (panique possible), que les cycles de `Rc` fuient, et que cela complique la concurrence et le raisonnement.
    - Préférer des indices/arena, des phases de construction/emprunt, des canaux, des types possédés ou `Arc` sans `RefCell` si mutable partagé nécessaire.

5. Parce que la struct emprunte un buffer dont la durée de vie doit dépasser celle de la collection :
    - Si la collection possède des valeurs qui empruntent un buffer local, le compilateur ne peut pas garantir la validité après la fin de vie du buffer.


> **À retenir**
> - **Propriété unique, emprunts aliasés suivis par le compilateur** : move, `Copy`, drop sont vos outils de base.
> - **Choisir la propriété est une décision de conception** : `&str` pour lire, `String` pour posséder, `Cow` pour les deux, indices/arena pour les graphes.
> - **Lifetimes = relations de durée de vie** ; l'élision suffit souvent, explicitez quand la relation est ambiguë ou dans les structs emprunteuses.
> - **`RefCell`/`clone()` ne sont pas des solutions par défaut** : préférez la restructuration.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Expliquer move, copy, drop, emprunts partagés/mutables et les règles d'aliasing sans réciter par cœur.
> - Choisir entre posséder (`T`), emprunter (`&T`, `&mut T`), cloner, partager (`Rc<T>`, `Arc<T>`) ou utiliser des indices.
> - Écrire des lifetimes explicites quand elles clarifient une API, et comprendre l'élision et les structs emprunteuses.
> - Concevoir des API qui évitent les conflits du borrow checker au lieu de les contourner par `clone()`/`RefCell`.
> - Réaliser le TP 1 : un parseur de tokens zéro-copie qui emprunte le buffer d'entrée.

**Durée** : 4 h · **Prérequis** : programmation systèmes · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : avoir écrit un petit programme Rust (`let`, fonctions, `String`, `Vec`) et savoir ce qu'est une pile, un tas et une référence. Aucune connaissance préalable des lifetimes ni du borrow checker n'est nécessaire ; le module part du diagnostic du compilateur.

Avant de lire les règles, fixez ces mots :

- **Valeur / propriétaire** : une valeur est une donnée vivante ; son propriétaire est la variable ou le champ responsable de sa destruction. Un `String` possède son buffer sur le tas.
- **Move (déplacement)** : transfert de la propriété d'une valeur à une autre variable ou à une fonction. L'ancienne variable devient inutilisable, même si les octets n'ont pas été copiés.
- **`Copy` / `Clone`** : `Copy` autorise une copie implicite bit à bit (entiers, booléens, références partagées) ; `Clone` est une copie explicite qui peut allouer et doit rester visible dans le code.
- **Drop / RAII** : à la fin d'une portée, Rust exécute le destructeur d'une valeur (`Drop`) puis détruit ses champs. C'est la base de la libération déterministe des fichiers, sockets et verrous.
- **Emprunt partagé `&T`** : lecture sans transfert de propriété ; plusieurs emprunts partagés peuvent coexister.
- **Emprunt mutable `&mut T`** : accès en lecture/écriture exclusif ; aucun autre emprunt ni usage du propriétaire n'est autorisé pendant sa durée de vie.
- **Lifetime** : contrainte vérifiée à la compilation qui relie une référence à la donnée empruntée. Ce n'est pas une durée mesurée à l'exécution.
- **Borrow checker / NLL** : analyse qui vérifie les emprunts et calcule leur fin à la dernière utilisation réelle (non-lexical lifetimes).
- **Variance** : règle de sous-typage des lifetimes (`&'a T` covariant, `&'a mut T` invariant en `T`).
- **Slice / pointeur épais** : `&str` et `&[T]` contiennent une adresse et une longueur ; ils empruntent une séquence sans la posséder.

**Analogie** : un livre de bibliothèque a **un propriétaire unique** qui doit le rendre ou le détruire. On peut le prêter à plusieurs lecteurs (`&T`) ou le confier à un seul annotateur (`&mut T`), jamais les deux en même temps. Une lifetime est la date de retour inscrite sur le bon de prêt : elle borne la durée pendant laquelle le livre doit rester sur l'étagère.

```text
propriétaire unique ──move──▶ nouveau propriétaire ──fin de portée──▶ drop
        │
        ├── &T   : plusieurs lecteurs simultanés
        └── &mut T : un seul écrivain, aucun autre accès

buffer propriétaire  [----------------------------]
emprunt &'a str         [--------------]  'a ≤ vie du buffer
```

L'**ownership** répond à une question simple : qui est responsable de libérer une ressource, et quand ? En Rust, chaque valeur a un propriétaire unique ; quand il sort de portée, la valeur est détruite automatiquement (RAII). Une affectation ou un passage par valeur **déplace** cette responsabilité : l'ancienne variable devient inutilisable, ce qui interdit la double libération et l'usage après libération. Les types `Copy` (entiers, booléens, références partagées) sont copiés bit à bit parce qu'ils ne possèdent aucune ressource ; pour les autres, `clone()` rend la copie explicite et visible dans le code.

Un **emprunt** (`&T` ou `&mut T`) permet d'utiliser une valeur sans en prendre la propriété. La règle fondamentale est « soit plusieurs lecteurs, ou un seul écrivain, jamais les deux en même temps » : elle garantit l'absence de data races et autorise le compilateur à optimiser. Une **lifetime** n'est pas une durée à l'exécution : c'est une relation vérifiée à la compilation entre une référence et la donnée qu'elle emprunte. Le borrow checker refuse un code qui garderait une référence pendant qu'un autre accès la déplacerait ou la modifierait.

Le réflexe utile est de voir les erreurs du borrow checker comme des questions de **conception** : qui doit posséder cette donnée ? Combien de temps ? L'appelant a-t-il besoin de la valeur après l'appel ? Faut-il emprunter, cloner, partager avec `Rc`/`Arc` ou utiliser un indice ? Le module construit ce modèle mental avant d'aborder les lifetimes explicites et les structs emprunteuses.

## 1.1 Propriété, move et drop

En Rust, chaque valeur a un **propriétaire** unique. Quand le propriétaire sort de portée, la valeur est libérée (drop). Une affectation ou un passage par valeur **déplace** (move) la propriété, sauf pour les types `Copy` (entiers, bool, char, références partagées, tuples/tableaux de types `Copy`). Après un move, l'ancienne variable ne peut plus être utilisée : le compilateur le vérifie, ce qui empêche les doubles libérations, les pointeurs pendants et les utilisations après libération.

```rust
let s1 = String::from("hello");
let s2 = s1;          // move : s1 n'est plus utilisable
// println!("{s1}");  // erreur de compilation
```

**Lecture pas à pas du bloc.** Trois lignes, trois contrats différents :

1. `let s1 = String::from("hello");` alloue un buffer sur le tas et place dans `s1` un triplet `(pointeur, longueur, capacité)`. `s1` est le seul propriétaire du buffer.
2. `let s2 = s1;` recopie ce triplet dans `s2`, puis marque `s1` comme **déplacé**. Aucun octet du texte n'est copié ; seule la responsabilité de libération change de main.
3. `println!("{s1}");` serait refusé avec `E0382` car `s1` ne possède plus rien. Utiliser `&s1` pour lire, `s1.clone()` pour obtenir deux buffers indépendants, ou déplacer `s1` vers une fonction qui le rend ensuite.

**Ce qui se passe réellement.** Un `String` n'est pas le buffer d'octets lui-même : c'est une structure de trois mots `(ptr, len, cap)` sur la pile (24 octets sur une cible 64 bits) qui décrit une allocation sur le tas. L'affectation `let s2 = s1;` recopie ce triplet, puis le compilateur marque `s1` comme déplacé : toute lecture ultérieure est refusée et le drop de `s1` est supprimé. Sans cette invalidation, les deux variables posséderaient le même buffer et le destructeur appellerait `free` deux fois. Le move ne déplace donc pas les octets : il déplace la responsabilité de libération. En C++, `std::move` laisse la source dans un état « valide mais non spécifié » et rien n'interdit de la lire ; Rust rend cet état inutilisable à la compilation, si bien qu'un objet déplacé ne peut pas être utilisé par erreur dans une branche conditionnelle.

```text
error[E0382]: borrow of moved value: `s1`
 --> src/main.rs:4:20
  |
2 |     let s1 = String::from("hello");
  |         -- move occurs because `s1` has type `String`,
  |            which does not implement the `Copy` trait
3 |     let s2 = s1;
  |              -- value moved here
4 |     println!("{s1}");
  |                ^^ value borrowed here after move
```

La lecture du diagnostic est instructive : `rustc` nomme la variable, le type qui rend le move obligatoire, le point exact du déplacement et le point d'utilisation fautif. Les corrections légitimes sont explicites : utiliser `&s1` si la fonction n'a besoin que de lire, `s1.clone()` si deux propriétaires indépendants sont réellement nécessaires, ou structurer le code pour que la valeur soit rendue par la fonction qui la consomme. Le réflexe « ajouter un `.clone()` pour faire taire l'erreur » masque souvent une question de conception : qui doit vraiment posséder cette donnée, et pour combien de temps ?

> **Erreur de débutant** : ajouter `.clone()` à chaque erreur `E0382` ou `E0502` pour faire compiler le projet. Le code compile, mais chaque clone dans une boucle chaude transforme une question de propriété en copie mémoire et peut masquer un vrai partage (`Arc`) ou un simple emprunt (`&T`). Avant de cloner, écrivez en commentaire qui doit posséder la donnée et pendant combien de temps.

**Un type ne peut pas être à la fois `Copy` et `Drop`.** `Copy` signifie que l'affectation duplique la valeur bit à bit ; si la valeur possédait une ressource, la copie créerait un second propriétaire du même buffer, donc une double libération. Le compilateur l'interdit par construction : `Copy` est un trait marqueur (vide) qui exige `Clone` mais dont le compilateur vérifie que tous les champs sont eux-mêmes `Copy`, et il refuse `Copy` sur un type qui implémente `Drop`. `Clone` est, lui, une méthode ordinaire que vous écrivez ou dérivez ; elle alloue et copie explicitement les ressources, ce qui rend le coût visible dans le code source. C'est pour cela qu'un `u64` est copié implicitement alors qu'un `String` doit être cloné ou emprunté : la copie d'un scalaire ne crée aucune propriété partagée.

**Drop** s'exécute à la fin de la portée, dans l'ordre inverse de déclaration, y compris en cas de retour, de `?` ou de panique (déroulement). Pour une ressource (fichier, socket, verrou), un type qui implémente `Drop` libère automatiquement ; c'est la base de RAII. `std::mem::drop(v)` libère explicitement ; `ManuallyDrop` et `mem::forget` permettent de désactiver le drop (à réserver à `unsafe`/FFI).

**Ce qui se passe réellement au drop.** Quand une valeur sort de portée, le compilateur insère un « drop glue » : il appelle d'abord `Drop::drop(&mut self)` si le type l'implémente, puis détruit les champs dans leur ordre de déclaration. À l'intérieur de `Drop::drop`, les champs sont encore valides, c'est le dernier moment où l'on peut lire l'état pour journaliser, fermer un descripteur ou libérer un sous-objet. Sur un retour anticipé (`return`, `?`) ou une panique déroulée, le compilateur place des « drop flags » sur la pile pour ne détruire que les variables déjà initialisées ; c'est ce mécanisme qui rend les blocs conditionnels sûrs sans fuite ni double drop. Avec `panic = "abort"`, le déroulement n'a pas lieu et les destructeurs ne s'exécutent pas : un service qui repose sur `Drop` pour libérer des ressources partagées doit en tenir compte. `mem::drop` n'est pas magique : c'est une fonction qui prend son argument par valeur et le laisse sortir de portée à la fin de son propre corps. `mem::forget` et `ManuallyDrop` désactivent la libération et peuvent donc fuir des ressources ou casser des invariants ; ils ne sont justifiés que pour transférer une propriété à une API externe (FFI, `into_raw`).

**Cloner** est explicite (`clone()`), ce qui rend le coût visible. `Copy` ne s'applique qu'aux types bon marché ; implémenter `Copy` sur un type qui possède une ressource (par exemple `String` ou un handle) serait incorrect.

### 1.1.1 Layout, niches et ordre des grandeurs

Les règles d'ownership deviennent plus concrètes quand on connaît la taille des valeurs. Sur une cible 64 bits, un `String` et un `Vec<u8>` occupent 24 octets sur la pile (pointeur, capacité, longueur), un `Box<u8>` 8 octets, une référence `&u8` ou `&mut u8` 8 octets, mais une `&str` ou une `&[u8]` 16 octets car ce sont des pointeurs épais (adresse + longueur). Un tableau `[u8; 32]` occupe les 32 octets directement dans la structure qui le contient : le déplacer copie les 32 octets, alors que déplacer un `Box<[u8; 32]>` ne copie que 8 octets et laisse le tableau sur le tas. C'est le premier arbitrage de layout : embarquer une petite valeur pour supprimer une allocation et une indirection, ou la boxer pour garder les structures petites et les déplacements bon marché.

Le compilateur exploite aussi les **niches**, c'est-à-dire les valeurs invalides d'un type (un pointeur non nul, un `NonZeroU32`, un discriminant d'énumération) pour encoder un cas supplémentaire sans ajouter de mot. Ainsi `size_of::<Option<Box<u8>>>()` vaut 8 octets : `None` est représenté par le pointeur nul, sans discriminant séparé. En revanche `Option<u32>` occupe 8 octets car toutes les valeurs de `u32` sont valides et il faut un octet ou un mot de discriminant (aligné). `Option<NonZeroU32>` retombe à 4 octets. Le même mécanisme explique qu'un `enum` à variantes de tailles très différentes prenne la taille de la plus grande variante plus le discriminant : si une variante contient un `[u8; 1024]` et les autres un entier, toutes les valeurs de l'enum font plus de 1 Kio, même quand la variante courante est petite. Boxer la variante volumineuse (`Box<[u8; 1024]>`) ramène l'enum à la taille d'un pointeur, au prix d'une allocation uniquement quand cette variante est construite.

```rust
use std::mem::{align_of, size_of};

#[repr(C)]
struct LayoutC { a: u8, b: u64, c: u8 }

#[derive(Default)]
struct LayoutRust { a: u8, b: u64, c: u8 }

fn main() {
    println!("String={} Vec={} Box={} &str={}",
        size_of::<String>(), size_of::<Vec<u8>>(),
        size_of::<Box<u8>>(), size_of::<&str>());
    println!("Option<Box<u8>>={} Option<u32>={} Option<NonZeroU32>={}",
        size_of::<Option<Box<u8>>>(),
        size_of::<Option<u32>>(),
        size_of::<Option<std::num::NonZeroU32>>());
    println!("LayoutC={} (align {}) LayoutRust={} (align {})",
        size_of::<LayoutC>(), align_of::<LayoutC>(),
        size_of::<LayoutRust>(), align_of::<LayoutRust>());
}
```

Sur une cible 64 bits, ce programme affiche `LayoutC=24` et `LayoutRust=16` : `#[repr(C)]` impose l'ordre de déclaration et laisse 7 octets de bourrage entre `a` et `b` puis 7 après `c`, tandis que `#[repr(Rust)]` réordonne les champs en `(b, a, c)` et ne gaspille que 6 octets de fin. La taille n'est pas un détail d'implémentation quand on stocke des millions d'éléments dans un `Vec` : passer d'une structure de 24 à 16 octets économise un tiers de la bande passante mémoire et améliore le taux de remplissage du cache. Pour l'ABI et la FFI, en revanche, `#[repr(C)]` est obligatoire car le réordonnancement de `repr(Rust)` n'est pas stable d'une version du compilateur à l'autre.

### 1.1.2 Déplacements partiels et types `Drop`

Le déplacement ne porte pas toujours sur la valeur entière. Si une structure ne possède pas de `Drop`, on peut déplacer un champ isolé et continuer à utiliser les autres :

```rust
struct Paire { nom: String, id: u32 }

fn main() {
    let p = Paire { nom: String::from("capteur-7"), id: 7 };
    let nom = p.nom;              // déplace seulement le champ `nom`
    println!("id={} nom={nom}", p.id); // `p.id` est encore utilisable (Copy)
    // println!("{}", p.nom);     // erreur : champ déjà déplacé (E0382)
}
```

Ce mécanisme explique une erreur fréquente : un type qui implémente `Drop` interdit le déplacement partiel de ses champs (E0509), car son destructeur suppose que tous les champs sont encore valides. Pour extraire un champ d'un type avec `Drop`, on le remplace par une valeur de substitution (`mem::replace`, `Option::take`) plutôt que de le déplacer directement, ce qui laisse toujours un objet complet à détruire. C'est aussi pourquoi `Option<T>::take(&mut self)` est si courant dans les machines à états : il déplace l'ancienne valeur tout en laissant `None` à la place, sans `clone()` ni état « partiellement déplacé ».

**Propriété et API** : une fonction qui prend `String` consomme la valeur (ownership transféré) ; si elle doit seulement lire, elle prend `&str` ; si elle doit modifier, `&mut String` ; si elle doit posséder pour stocker, `String`. Le choix appartient à l'appelant : une API qui clone inutilement impose un coût ; une API qui prend tout par `&` peut compliquer la vie quand la valeur doit être stockée.

**Choisir le type de paramètre est un contrat d'API.** `fn parse_schema(s: &str)` accepte un littéral, un `String` emprunté et une slice d'un buffer réseau sans exiger d'allocation ni de transfert de propriété ; c'est le choix par défaut pour la lecture. `fn normalize(s: String) -> String` prend la propriété parce qu'elle peut transformer le buffer sur place (par exemple `make_ascii_uppercase`) et rendre l'original sans copie supplémentaire ; l'appelant sait alors qu'il perd son `String`. `fn store(s: &str)` oblige à appeler `.to_owned()` à l'intérieur si la valeur doit être conservée, ce qui cache l'allocation à l'appelant et empêche de la réutiliser. Enfin, retourner `&str` depuis une fonction qui a construit un `String` local est impossible : la référence sortirait avant le buffer. La règle pratique est de refléter dans la signature ce que la fonction fait réellement des données, lire (`&str`), modifier (`&mut str`/`&mut String`), consommer (`String`), ou produire une vue empruntant une entrée (`&'a str`).

> **En production / DevOps** : dans un service réseau, la signature de vos fonctions de parsing dicte le coût par requête. Un handler qui prend `&str` ou `&[u8]` évite des allocations par champ ; un type de configuration qui stocke ses valeurs possède des `String`. Les gardes `Drop` libèrent sockets et fichiers même en cas d'erreur, mais `mem::forget` ou `ManuallyDrop` peuvent fuir des descripteurs : réservez-les à une frontière FFI explicite et testée.

## 1.2 Emprunts et règles d'aliasing

Un **emprunt partagé** `&T` permet la lecture sans prendre la propriété ; plusieurs `&T` coexistent. Un **emprunt mutable** `&mut T` est exclusif : pendant sa durée de vie, aucun autre emprunt (partagé ou mutable) à la même donnée n'est autorisé, et le propriétaire ne peut pas être utilisé. Le compilateur applique ces règles à la compilation, ce qui élimine les data races en code sûr.

**Ce qui se passe réellement dans le borrow checker.** Une référence `&T` est représentée par un pointeur non nul, aligné, garanti valide pour toute la région `'a` ; `&mut T` ajoute la garantie d'unicité : aucune autre référence vivante ni aucun accès via le propriétaire ne peut coexister avec elle. Le compilateur ne raisonne pas en temps d'exécution mais en **régions** (ensembles de points du programme) : chaque emprunt crée un « loan » qui couvre toutes les utilisations de la référence qui en dépend, et le vérificateur refuse qu'un accès mutable ou un move du propriétaire tombe dans cette région. Depuis l'édition 2018, l'analyse NLL (non-lexical lifetimes) arrête la région à la **dernière utilisation réelle** de la référence, et non à la fin du bloc lexical. Cela explique pourquoi ce code compile :

```rust
let mut v = vec![1, 2, 3];
let first = &v[0];     // emprunt partagé de `v`
println!("{first}");   // dernière utilisation de `first`
v.push(4);             // OK : l'emprunt est terminé, `v` redevient libre
```

Alors que celui-ci est refusé, car `first` est encore utilisé après le `push` :

```rust
let mut v = vec![1, 2, 3];
let first = &v[0];
v.push(4);             // erreur E0502 : `v` est déjà emprunté
println!("{first}");   // `first` est encore vivant ici
```

La raison n'est pas arbitraire : `push` peut réallouer le buffer du `Vec`, ce qui libérerait l'ancien et laisserait `first` pointer sur de la mémoire libérée, un use-after-free en C/C++. Comme `push` prend `&mut self`, l'unicité de l'emprunt mutable interdit précisément cette combinaison. Le message du compilateur relie les deux emprunts :

```text
error[E0502]: cannot borrow `v` as mutable because it is also borrowed as immutable
 --> src/main.rs:3:5
  |
2 |     let first = &v[0];
  |                  - immutable borrow occurs here
3 |     v.push(4);
  |     ^^^^^^^^^ mutable borrow occurs here
4 |     println!("{first}");
  |               ------- immutable borrow later used here
```

Les corrections reflètent le problème réel : copier la valeur (`let first = v[0];` pour un `i32`), terminer la lecture avant la mutation, ou utiliser un indice plutôt qu'une référence si l'on doit modifier la collection ensuite. La même règle explique le refus classique de muter une collection pendant qu'on l'itère (`for x in &v { v.push(*x); }` échoue avec E0502) : l'itérateur détient un emprunt partagé pendant toute la boucle. Pour muter des éléments sans conflit, on utilise `iter_mut`, et pour obtenir deux sous-tranches mutables disjointes, `split_at_mut`. L'exclusivité de `&mut` autorise aussi `rustc` et LLVM à marquer la référence `noalias` : le compilateur peut optimiser des lectures et des écritures en supposant qu'aucune autre référence ne touche la donnée, ce qui serait invalide avec des pointeurs C aliasés.

Un point souvent mal compris est qu'un `&mut T` n'est pas « un pointeur mutable » au sens C : c'est une **capacité temporaire exclusive** sur une donnée. On peut le déplacer, le réemprunter (`&mut *r` ou passage direct à une fonction, qui crée un nouveau loan de durée plus courte), le convertir en `&T`, mais on ne peut pas le dupliquer. Le réemprunt explique qu'une méthode prenant `&mut self` puisse appeler une autre méthode `&mut self` : le compilateur crée un emprunt imbriqué dont la portée est l'appel.

**Deux-phase borrows.** Un cas qui surprend en arrivant d'autres langages est `v.push(v.len())` : l'expression semble emprunter `v` en mutable (`push`) et en partagé (`v.len()`) au même instant. Le compilateur accepte parce qu'il traite l'emprunt mutable comme *réservé* pendant l'évaluation des arguments, puis comme *activé* seulement au moment de l'appel. Pendant la phase de réservation, des lectures partagées restent autorisées ; elles doivent avoir cessé avant l'activation. Ce mécanisme est ce qui permet d'écrire des méthodes naturelles comme `trie.insert(trie.len())` ou `map.insert(k, map.len())` sans passer par une variable temporaire, tout en conservant la garantie d'exclusivité au moment où la mutation commence réellement.

### 1.2.1 Variance : pourquoi `&'static str` se raccourcit mais pas `&mut T`

Les lifetimes sont des paramètres génériques et Rust applique dessus des règles de sous-typage appelées **variance**. `&'a T` est *covariant* en `'a` et en `T` : une `&'static str` peut être passée là où une `&'a str` est attendue, et une `&'a &'static str` peut devenir `&'a &'a str`. C'est ce qui rend naturel le passage d'un littéral statique à une fonction qui n'en garde qu'une vue temporaire. `&'a mut T` est covariant en `'a` mais **invariant** en `T` : on peut raccourcir la durée de l'emprunt, mais pas remplacer le type pointé par un sous-type. La raison est qu'on peut lire *et écrire* à travers `&mut T` : une API qui écrirait un `&'static str` dans un emplacement vu comme `&'a str` laisserait une référence statique dans un conteneur de durée plus courte, ce qui est sans danger dans ce sens, mais la conversion inverse écrirait une référence courte dans un emplacement censé être statique. L'invariance bloque les deux sens par prudence.

Cette règle apparaît dans les diagnostic quand on essaie de stocker une référence de durée courte dans une structure qui en attend une plus longue, ou quand un conteneur comme `Vec<&'a str>` est passé à une fonction attendant `Vec<&'static str>` : `Vec<T>` est covariant en `T` (via son pointeur possédé), donc `Vec<&'static str>` se raccourcit en `Vec<&'a str>`, mais pas l'inverse. Les types à mutabilité intérieure comme `Cell<&'a str>` ou `RefCell<&'a str>` sont invariants en `'a` car ils permettent d'écrire une référence à l'intérieur d'un emprunt partagé. Retenez le principe pratique : plus un type permet d'écrire dans un emplacement, moins ses paramètres sont flexibles. C'est aussi pour cela que les signatures avec `&mut` exigent souvent des lifetimes plus explicites que celles avec `&`.

Conséquences pratiques :

- On peut avoir **plusieurs lecteurs** ou **un seul écrivain**, jamais les deux en même temps.
- Pour modifier une partie d'une structure, on peut prendre un `&mut` sur un champ pendant qu'un autre champ est emprunté partagé, si le compilateur peut le voir ; sinon, il faut restructurer ou copier les indices.
- **Slices** : `&[T]` et `&mut [T]`, `&str` sont des vues empruntant une séquence, sans propriété. Une slice porte un pointeur et une longueur ; elle est le type d'entrée idéal pour une fonction qui lit une séquence.
- **Références dans les structs** : une struct qui contient `&'a str` doit être paramétrée par la lifetime et ne peut pas vivre plus longtemps que la donnée empruntée. Pour une struct qui doit être possédée et indépendante, préférez `String`/`Vec` ou `Cow<'a, str>` selon les cas.

**Lifetimes** : indiquent au compilateur (et au lecteur) combien de temps une référence est valide. Elles ne changent pas la durée de vie à l'exécution ; elles décrivent et vérifient les relations.

- **Élision** : la plupart du temps, le compilateur infère. Pour une fonction `fn first_word(s: &str) -> &str`, la sortie emprunte l'entrée ; pour `fn get<'a>(&'a self, key: &str) -> Option<&'a Value>`, la sortie est liée à `self`, pas à `key` (sinon impossible de retourner une valeur stockée).
- **Lifetime explicite** : nécessaire quand il y a plusieurs entrées et que la sortie est ambiguë, ou pour une struct emprunteuse. Choisissez des noms parlants (`'buf`, `'req`, `'a`) et documentez la relation.
- **`'static`** : une référence valable pour toute la durée du programme (littéraux, `Box::leak`, données statiques) ; ne signifie pas « éternel » au sens de la mémoire infinie, mais une durée de vie qui ne dépend pas d'une frame. `T: 'static` pour un type signifie qu'il ne contient pas de références empruntées à des données de durée de vie plus courte ; c'est souvent requis par les threads et les runtimes async.
- **`Cow<'a, str>`** : emprunte si possible, possède si une modification est nécessaire (`Cow::Borrowed`/`Cow::Owned`). Utile pour les parseurs, la normalisation et les API qui veulent éviter les copies.

**Slices et fat pointers.** `&[T]` et `&str` ne sont pas de simples pointeurs : ce sont des **pointeurs épais** (fat pointers) composés d'une adresse et d'une longueur (deux mots sur 64 bits). La longueur est ce qui permet de connaître les bornes sans terme sentinelle et de vérifier les accès ; elle explique aussi pourquoi `size_of::<&str>() == 16` et pourquoi passer `&[T]` par valeur ne copie que l'adresse et la longueur, pas les éléments. Une `&str` est en outre un `&[u8]` dont le contenu est garanti être de l'UTF-8 valide : cette invariant est maintenu par les API `str`/`String` et c'est pourquoi découper une `&str` sur une frontière de caractère valide reste sans copie, tandis qu'un `&[u8]` arbitraire doit être validé avec `std::str::from_utf8` avant de devenir une `&str`.

**Lifetimes : ce qu'elles font et ne font pas.** Une annotation `'a` n'allonge ni ne raccourcit rien à l'exécution ; elle déclare une contrainte que le compilateur vérifie : « cette référence est valable pendant au moins `'a` ». Les trois règles d'élision sont mécaniques : chaque référence en entrée reçoit une lifetime distincte ; s'il n'y a qu'une référence en entrée, la sortie prend la sienne ; s'il y a `&self` ou `&mut self`, la sortie prend la lifetime de `self`, ce qui permet à une méthode de retourner une vue sur un champ stocké. Quand aucune règle ne s'applique (plusieurs entrées, sortie référencée), il faut écrire la relation explicite : `fn pick<'a>(x: &'a str, y: &'a str) -> &'a str` indique que la sortie peut venir de l'une ou l'autre et vivra aussi longtemps que la plus courte des deux.

**Pourquoi on ne peut pas retourner une référence vers un local.** Le code ci-dessous ne compile pas, pour une raison de fond et non de syntaxe :

```rust
fn bad() -> &String {
    let s = String::from("local");
    &s // error[E0515]: cannot return reference to local variable `s`
}
```

Le buffer `s` est libéré à la fin de `bad` ; toute référence retournée pointerait sur de la mémoire libérée. Une lifetime explicite ne peut pas « sauver » ce code : elle ne fait que décrire une durée de vie qui n'existe pas. Les solutions sont de retourner la valeur possédée (`String`), de faire emprunter un buffer fourni par l'appelant (`fn parse<'a>(input: &'a str) -> Token<'a>`), ou de retourner un indice/slice calculé sur une entrée qui vit plus longtemps. C'est exactement le contrat d'un lexer zéro-copie : la lifetime des tokens est liée à celle du buffer d'entrée, et le compilateur refuse de laisser les tokens survivre au buffer. Pour `T: 'static`, retenez qu'il s'agit d'une borne sur les **références contenues** dans `T` : un `String` ou un `Vec<u8>` est `'static` même s'il est alloué dynamiquement, car il ne contient aucune référence empruntée ; en revanche `&'a str` n'est `'static` que si `'a` l'est.

**Structs emprunteuses et collections.** Une struct `Token<'a> { text: &'a str }` ne peut pas être stockée dans une structure qui survit au buffer emprunté, et un `Vec<Token<'a>>` hérite de la même contrainte. C'est le compilateur qui propage la lifetime à travers champs, génériques et collections : un `Vec<&'a str>` est lié à `'a` parce que son paramètre de type contient `'a`. Si l'on veut détacher les tokens du buffer, il faut soit copier les données (`String`), soit partager la propriété du buffer avec un type à comptage de références (`Bytes`, `Arc<str>`, `Rc<str>`) : la slice empruntée devient alors une vue sur un buffer dont la durée de vie est gérée par le compteur, ce qui supprime la contrainte de lifetime au prix d'un comptage atomique ou non et d'une allocation partagée.

**Éviter les pièges** : `RefCell`/`Cell` déplacent les vérifications à l'exécution (panique si emprunt mutable concurrent dans le même thread) ; `Rc<RefCell<T>>` est souvent un signe d'architecture à revoir (cycles, runtime borrow panics). Pour les graphes, préférez des indices dans un `Vec` ou un arena. Pour partager entre threads, `Arc<Mutex<T>>` est correct mais peut créer de la contention ; les canaux et la propriété unique sont souvent mieux.

## 1.3 Concevoir avec le borrow checker

Les conflits du borrow checker viennent souvent de vouloir stocker des références à l'intérieur d'une structure qu'on modifie ensuite. Solutions :

1. **Stocker des indices** (`usize`, `u32`) au lieu de références dans une collection centrale ; éviter les problèmes de propriété et les cycles.
2. **Séparer les phases** : construire une représentation possédée (ou une arena) puis emprunter des vues ; ou l'inverse pour un parseur zéro-copie.
3. **Découpler la lecture et l'écriture** : collecter les modifications puis les appliquer ; ou utiliser des types qui portent la propriété.
4. **Utiliser `split_at_mut`/`chunks_mut`** pour obtenir plusieurs emprunts mutables disjoints d'une slice ; `iter_mut` pour les éléments.
5. **Interior mutability** (`Cell`, `RefCell`, `Mutex`) seulement quand la sémantique l'exige, en documentant les coûts et les risques.
6. **`Option::take`/`mem::replace`** pour sortir une valeur d'un champ mutable sans violer l'aliasing.

**Emprunts disjoints de champs.** Le compilateur sait que deux champs d'une même struct sont des emplacements distincts : il autorise un emprunt partagé sur l'un et un emprunt mutable sur l'autre tant que l'accès se fait directement par champ. C'est ce qui permet d'écrire une méthode de lecture/avancement sans copier le buffer :

```rust
struct Cursor<'a> {
    input: &'a [u8],
    pos: usize,
}

impl<'a> Cursor<'a> {
    fn next(&mut self) -> Option<u8> {
        let byte = *self.input.get(self.pos)?;
        self.pos += 1;
        Some(byte)
    }
}
```

**Lecture pas à pas de `Cursor`.** La déclaration `struct Cursor<'a>` dit que la structure emprunte un buffer qui doit vivre au moins aussi longtemps qu'elle. Dans `next`, `self.input.get(self.pos)?` emprunte seulement le champ `input` le temps de lire un octet ; le `?` retourne `None` si `pos` est hors bornes, sans panique. Ensuite `self.pos += 1` modifie un champ distinct : le compilateur accepte car `input` et `pos` sont deux emplacements séparés. Si `next` appelait `self.helper()` entre les deux, l'appel emprunterait tout `self` en mutable et le code serait refusé : copiez la valeur avant, ou passez les champs nécessaires à une fonction libre.

Ici, `self.input` est lu de façon partagée et `self.pos` est modifié ; comme ce sont deux champs distincts, l'emprunt de `self.input` ne bloque pas l'écriture de `self.pos`. En revanche, si `next` appelait une méthode `fn helper(&mut self)` pendant que `self.input` est encore emprunté, le compilateur refuserait : l'appel emprunte **tout** `self` de manière mutable, et il ne peut pas prouver que `helper` ne touche pas à `input`. La solution est alors de borner l'emprunt à la valeur copiée, de passer explicitement les champs disjoints à une fonction libre, ou de restructurer les types pour que chaque méthode ne manipule qu'un sous-état. Cette distinction entre « emprunt par champ » et « emprunt de `self` entier » explique beaucoup de conflits qui paraissent absurdes de l'extérieur.

**Sortir une valeur sans aliasing.** Pour remplacer le contenu d'un champ tout en le laissant valide, `std::mem::replace(&mut slot, new_value)` échange les deux valeurs et retourne l'ancienne, tandis que `Option::take(&mut self.field)` remplace un `Option<T>` par `None` et rend l'ancien `Some(v)`. Ces opérations déplacent proprement la propriété et évitent les `clone()` inutiles ou les indices intermédiaires. De la même manière, pour retirer un élément d'un `Vec` sans décaler toute la fin, `Vec::swap_remove` échange l'élément avec le dernier puis le dépile, ce qui modifie l'ordre mais reste en O(1) ; pour un parcours complet avec suppression, `retain` évite les conflits d'emprunt en encapsulant l'itération. Ces primitives sont la traduction directe des règles d'ownership dans la bibliothèque standard : elles ne contournent pas le borrow checker, elles expriment des opérations que le compilateur peut vérifier.

**Indices plutôt que références.** Dans un graphe, un arbre ou un parseur avec des nœuds qui se pointent entre eux, stocker des `&Node` exige de prouver que tous les nœuds vivent plus longtemps que la structure, ce qui est rarement possible et mène aux cycles de `Rc<RefCell<_>>`. Stocker des `usize` ou des newtypes (`struct NodeId(u32);`, avec `#[derive(Copy, Clone, Eq, PartialEq, Hash)]`) dans un `Vec<Node>` centralise la propriété : les liens deviennent des indices, la suppression se fait par `swap_remove` ou par une arena générationnelle (`slotmap`, `generational-arena`) qui détecte les indices périmés. Le coût est une vérification de borne et un accès indirect à l'arène ; le gain est une structure `Send`, sans comptage de références ni panique d'emprunt runtime, qui reste facile à sérialiser et à tester. Pour les API publiques, un newtype d'indice empêche par ailleurs de mélanger un `NodeId` et un `EdgeId`, un bug de type classique qui compile avec des `usize` nus.

**Ce que coûte `RefCell`.** `RefCell<T>` déplace la vérification des règles d'aliasing à l'exécution : `borrow()` renvoie un `Ref<T>` et `borrow_mut()` un `RefMut<T>` ; si un `borrow_mut` est demandé alors qu'un emprunt est actif, le programme panique. Cela permet d'écrire des structures où la relation de propriété n'est pas connue statiquement (par exemple un cache partagé dans un même thread), mais le contrat n'est plus garanti par le compilateur : un panique peut survenir sur un chemin d'exécution rare, et le type reste `!Sync`, donc inutilisable entre threads. `Rc<RefCell<T>>` ajoute les cycles de comptage (deux nœuds qui se référencent ne sont jamais libérés), les fuites mémoire et une perte de clarté sur qui possède quoi. Avant d'y recourir, se demander si les données peuvent être possédées par un parent unique avec des indices, si l'écriture peut être différée en collectant des commandes puis en les appliquant, ou si un canal vers un propriétaire unique (acteur) ne simplifie pas le modèle. `Mutex`/`RwLock` jouent le même rôle de vérification runtime mais avec synchronisation pour le multi-thread, et avec le même coût de panique/backpressure potentielle.

### 1.3.1 Lire un diagnostic du borrow checker

Un message E0502 (« cannot borrow as mutable because it is also borrowed as immutable ») se lit toujours de la même façon : d'abord la ligne marquée `mutable borrow occurs here`, puis celle marquée `immutable borrow later used here` (ou l'inverse). Ces deux annotations donnent les points exacts entre lesquels le compilateur considère que l'emprunt est vivant ; le remède consiste à raccourcir cet intervalle, pas à combattre le message. Trois cas reviennent en pratique. Si la référence partagée n'est utilisée qu'à une ligne, déplacer son utilisation avant la mutation ou copier la valeur (`let x = v[i];`) ferme la région. Si la mutation doit avoir lieu pendant la lecture, c'est que l'algorithme a besoin de deux phases séparées : collecter les modifications dans un petit `Vec`, puis les appliquer ; ou découper la collection avec `split_at_mut`. Si la référence est stockée dans une structure, le compilateur indique souvent `borrowed later used here` sur un `return` ou un `Drop` : le conflit est alors architectural et se résout par des indices, `Cow`, ou un partage de propriété explicite (`Arc`).

Deux options aggravent presque toujours les choses. `clone()` supprime le symptôme en masquant le coût réel : dans une boucle qui traite 1 000 requêtes par seconde avec un buffer de 10 Kio, cloner une fois par requête copie 10 Mio/s ; si le buffer fait 1 Mio, on atteint 1 Gio/s de bande passante mémoire, ce qui peut dominer le temps CPU du service. `RefCell` déplace le refus de compilation vers une panique à l'exécution, ce qui transforme un bug détectable en incident de production sous charge. Un bon réflexe de diagnostic est donc de lire les deux extrémités de l'emprunt, d'estimer combien de temps la donnée doit réellement rester empruntée, puis de choisir la structure de données qui reflète cette durée (`&str` pour la durée de l'appel, indice ou `Arc<str>` pour une durée plus longue). `cargo clippy` signale en outre les `clone()` de types `Copy` ou les emprunts redondants qui brouillent cette lecture.

## 1.4 TP 1 : Parseur de tokens zéro-copie

**Objectif** : écrire un lexer simple qui produit des tokens empruntant le buffer d'entrée, sans allouer de `String` par token, et l'utiliser pour parser une ligne de commande ou une requête.

**Étape 1**. Définissez un type possédé `Input { buffer: String }` (ou un `Vec<u8>`), puis un type de token :

```rust
#[derive(Debug, PartialEq)]
enum Token<'a> {
    Word(&'a str),
    Number(i64),
    Equals,
    Quote,
    Other(char),
}
```

**Lecture pas à pas du TP.** Le paramètre `'a` sur `Token<'a>` signifie qu'un jeton ne vit jamais plus longtemps que le buffer qu'il emprunte. `Word(&'a str)` est une vue sans allocation : le texte du mot reste dans l'entrée. `Number(i64)` et `Other(char)` sont possédés/copiés car ils ne référencent pas le buffer. `Equals` et `Quote` sont des variantes sans données. Ensuite, `tokenize(input: &str) -> Result<Vec<Token<'_>>, LexError>` relie la lifetime de sortie à celle de `input` : appeler `tokenize` sur un `String` local puis essayer de conserver le `Vec` après la libération du `String` provoque une erreur de compilation, ce qui est exactement la garantie recherchée.

**Étape 2**. Écrivez `fn tokenize(input: &str) -> Result<Vec<Token<'_>>, LexError>` qui parcourt les octets/caractères via `char_indices()` ou `u8` selon le besoin, découpe des slices `&str` sur les mots et nombres, et retourne des tokens qui empruntent `input`. Aucune allocation de chaîne par token (seulement le `Vec` de tokens). Gérez les erreurs (caractère invalide, chaîne non fermée, nombre trop grand) avec un type d'erreur qui emprunte éventuellement l'entrée (`&'a str` ou position).

**Étape 3**. Écrivez un parseur `fn parse(tokens: &[Token<'_>]) -> Result<Request, ParseError>` qui produit une structure possédée (par exemple `Request { name: String, args: Vec<Value> }`) uniquement à la fin, ou qui garde des `Cow<'_, str>` pour éviter les copies. Expliquez pourquoi les lifetimes sont reliées à l'entrée, et ce qui se passe si vous essayez de retourner des tokens dans un `Vec` avant de libérer le buffer (le compilateur refuse : durée de vie insuffisante).

**Étape 4**. Ajoutez des tests unitaires (cas nominal, échappements, chaînes vides, erreurs), puis un test avec `cargo miri test` si vous utilisez `unsafe` (dans ce TP, aucun `unsafe` n'est nécessaire : c'est le but). Mesurez le nombre d'allocations avec un allocateur de test ou `valgrind`/`heaptrack` avant/après une version qui clone les `String`.

**Critères de réussite** : le lexer ne compile pas si on tente de retourner des références invalides ; les tokens n'allouent pas de chaînes ; les erreurs sont typées ; un benchmark simple montre la réduction d'allocations par rapport à une version naïve.

> **À savoir expliquer** : savez dire pourquoi `Token<'a>` ne peut pas survivre au buffer d'entrée, comment `&mut self` autorise `Cursor::next` à modifier `pos` sans conflit, et pourquoi `clone()` ou `Rc<RefCell<_>>` ne sont pas les réponses par défaut à une erreur du borrow checker.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| « cannot return value referencing local » | Retour de références vers un buffer local | Retourner une struct possédée ou faire emprunter le buffer à l'appelant |
| « cannot borrow as mutable because also borrowed as immutable » | Emprunt partagé vivant pendant l'écriture | Réduire la portée de l'emprunt, `split_at_mut`, indices, ou restructurer |
| « lifetime may not live long enough » | Relation entre entrées/sortie mal exprimée | Ajouter les paramètres de lifetime et les relier correctement |
| Clone partout | Conflit de propriété mal résolu | Revoir la propriété, utiliser des indices/arena, `Cow`, `Arc` si partage réel |

## 1.5 Vérifiez votre compréhension

1. Pourquoi Rust interdit-il d'utiliser `s1` après `let s2 = s1` pour un `String`, et pourquoi un entier est-il autorisé ?
2. Que signifie « plusieurs lecteurs ou un seul écrivain » et comment le compilateur l'applique-t-il ?
3. Quand une lifetime explicite est-elle nécessaire ? Que signifie `'static` pour une référence et pour un type `T: 'static` ?
4. Pourquoi `RefCell`/`Rc<RefCell<T>>` peut-il poser problème, et quelles alternatives privilégier ?
5. Pourquoi une struct emprunteuse ne peut-elle pas être stockée arbitrairement dans une collection possédée ?

**Éléments de réponse**

1. Parce que `String` possède un buffer alloué : le move transfère la propriété pour éviter une double libération :
    - Un entier est `Copy`, la copie est bon marché et ne possède pas de ressource, donc l'original reste valide.

2. Un `&T` peut être dupliqué tant que la donnée n'est pas modifiée :
    - Un `&mut T` est exclusif, aucun autre emprunt ni usage du propriétaire n'est permis pendant sa durée de vie.
    - Le compilateur (borrow checker) l'applique statiquement.

3. Quand plusieurs entrées pourraient être à l'origine de la sortie ou que la relation n'est pas unique :
    - `'static` pour une référence : valable toute la durée du programme
    - Pour un type `T: 'static` : le type ne contient pas de références empruntées de durée plus courte (il peut contenir des données possédées ou des références `'static`).

4. Parce que les vérifications d'emprunt se font à l'exécution (panique possible), que les cycles de `Rc` fuient, et que cela complique la concurrence et le raisonnement.
    - Préférer des indices/arena, des phases de construction/emprunt, des canaux, des types possédés ou `Arc` sans `RefCell` si mutable partagé nécessaire.

5. Parce que la struct emprunte un buffer dont la durée de vie doit dépasser celle de la collection :
    - Si la collection possède des valeurs qui empruntent un buffer local, le compilateur ne peut pas garantir la validité après la fin de vie du buffer.


> **À retenir**
> - **Propriété unique, emprunts aliasés suivis par le compilateur** : move, `Copy`, drop sont vos outils de base.
> - **Choisir la propriété est une décision de conception** : `&str` pour lire, `String` pour posséder, `Cow` pour les deux, indices/arena pour les graphes.
> - **Lifetimes = relations de durée de vie** ; l'élision suffit souvent, explicitez quand la relation est ambiguë ou dans les structs emprunteuses.
> - **`RefCell`/`clone()` ne sont pas des solutions par défaut** : préférez la restructuration.
<!-- DETAIL:FIN -->
