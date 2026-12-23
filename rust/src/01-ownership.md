# Module 1 — Ownership, borrowing, lifetimes

> **Objectifs**
>
> - Expliquer move, copy, drop, emprunts partagés/mutables et les règles d'aliasing sans réciter par cœur.
> - Choisir entre posséder (`T`), emprunter (`&T`, `&mut T`), cloner, partager (`Rc<T>`, `Arc<T>`) ou utiliser des indices.
> - Écrire des lifetimes explicites quand elles clarifient une API, et comprendre l'élision et les structs emprunteuses.
> - Concevoir des API qui évitent les conflits du borrow checker au lieu de les contourner par `clone()`/`RefCell`.
> - Réaliser le TP 1 : un parseur de tokens zéro-copie qui emprunte le buffer d'entrée.

**Durée** : 4 h · **Prérequis** : programmation systèmes · **TP associé** : TP 1.

## 1.1 Propriété, move et drop

En Rust, chaque valeur a un **propriétaire** unique. Quand le propriétaire sort de portée, la valeur est libérée (drop). Une affectation ou un passage par valeur **déplace** (move) la propriété, sauf pour les types `Copy` (entiers, bool, char, références partagées, tuples/tableaux de types `Copy`). Après un move, l'ancienne variable ne peut plus être utilisée : le compilateur le vérifie, ce qui empêche les doubles libérations, les pointeurs pendants et les utilisations après libération.

```rust
let s1 = String::from("hello");
let s2 = s1;          // move : s1 n'est plus utilisable
// println!("{s1}");  // erreur de compilation
```

**Drop** s'exécute à la fin de la portée, dans l'ordre inverse de déclaration, y compris en cas de retour, de `?` ou de panique (déroulement). Pour une ressource (fichier, socket, verrou), un type qui implémente `Drop` libère automatiquement ; c'est la base de RAII. `std::mem::drop(v)` libère explicitement ; `ManuallyDrop` et `mem::forget` permettent de désactiver le drop (à réserver à `unsafe`/FFI).

**Cloner** est explicite (`clone()`), ce qui rend le coût visible. `Copy` ne s'applique qu'aux types bon marché ; implémenter `Copy` sur un type qui possède une ressource (par exemple `String` ou un handle) serait incorrect.

**Propriété et API** : une fonction qui prend `String` consomme la valeur (ownership transféré) ; si elle doit seulement lire, elle prend `&str` ; si elle doit modifier, `&mut String` ; si elle doit posséder pour stocker, `String`. Le choix appartient à l'appelant : une API qui clone inutilement impose un coût ; une API qui prend tout par `&` peut compliquer la vie quand la valeur doit être stockée.

## 1.2 Emprunts et règles d'aliasing

Un **emprunt partagé** `&T` permet la lecture sans prendre la propriété ; plusieurs `&T` coexistent. Un **emprunt mutable** `&mut T` est exclusif : pendant sa durée de vie, aucun autre emprunt (partagé ou mutable) à la même donnée n'est autorisé, et le propriétaire ne peut pas être utilisé. Le compilateur applique ces règles à la compilation, ce qui élimine les data races en code sûr.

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

**Éviter les pièges** : `RefCell`/`Cell` déplacent les vérifications à l'exécution (panique si emprunt mutable concurrent dans le même thread) ; `Rc<RefCell<T>>` est souvent un signe d'architecture à revoir (cycles, runtime borrow panics). Pour les graphes, préférez des indices dans un `Vec` ou un arena. Pour partager entre threads, `Arc<Mutex<T>>` est correct mais peut créer de la contention ; les canaux et la propriété unique sont souvent mieux.

## 1.3 Concevoir avec le borrow checker

Les conflits du borrow checker viennent souvent de vouloir stocker des références à l'intérieur d'une structure qu'on modifie ensuite. Solutions :

1. **Stocker des indices** (`usize`, `u32`) au lieu de références dans une collection centrale ; éviter les problèmes de propriété et les cycles.
2. **Séparer les phases** : construire une représentation possédée (ou une arena) puis emprunter des vues ; ou l'inverse pour un parseur zéro-copie.
3. **Découpler la lecture et l'écriture** : collecter les modifications puis les appliquer ; ou utiliser des types qui portent la propriété.
4. **Utiliser `split_at_mut`/`chunks_mut`** pour obtenir plusieurs emprunts mutables disjoints d'une slice ; `iter_mut` pour les éléments.
5. **Interior mutability** (`Cell`, `RefCell`, `Mutex`) seulement quand la sémantique l'exige, en documentant les coûts et les risques.
6. **`Option::take`/`mem::replace`** pour sortir une valeur d'un champ mutable sans violer l'aliasing.

## 1.4 TP 1 — Parseur de tokens zéro-copie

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

**Étape 2**. Écrivez `fn tokenize(input: &str) -> Result<Vec<Token<'_>>, LexError>` qui parcourt les octets/caractères via `char_indices()` ou `u8` selon le besoin, découpe des slices `&str` sur les mots et nombres, et retourne des tokens qui empruntent `input`. Aucune allocation de chaîne par token (seulement le `Vec` de tokens). Gérez les erreurs (caractère invalide, chaîne non fermée, nombre trop grand) avec un type d'erreur qui emprunte éventuellement l'entrée (`&'a str` ou position).

**Étape 3**. Écrivez un parseur `fn parse(tokens: &[Token<'_>]) -> Result<Request, ParseError>` qui produit une structure possédée (par exemple `Request { name: String, args: Vec<Value> }`) uniquement à la fin, ou qui garde des `Cow<'_, str>` pour éviter les copies. Expliquez pourquoi les lifetimes sont reliées à l'entrée, et ce qui se passe si vous essayez de retourner des tokens dans un `Vec` avant de libérer le buffer (le compilateur refuse : durée de vie insuffisante).

**Étape 4**. Ajoutez des tests unitaires (cas nominal, échappements, chaînes vides, erreurs), puis un test avec `cargo miri test` si vous utilisez `unsafe` (dans ce TP, aucun `unsafe` n'est nécessaire : c'est le but). Mesurez le nombre d'allocations avec un allocateur de test ou `valgrind`/`heaptrack` avant/après une version qui clone les `String`.

**Critères de réussite** : le lexer ne compile pas si on tente de retourner des références invalides ; les tokens n'allouent pas de chaînes ; les erreurs sont typées ; un benchmark simple montre la réduction d'allocations par rapport à une version naïve.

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

1. Parce que `String` possède un buffer alloué : le move transfère la propriété pour éviter une double libération ; un entier est `Copy`, la copie est bon marché et ne possède pas de ressource, donc l'original reste valide.
2. Un `&T` peut être dupliqué tant que la donnée n'est pas modifiée ; un `&mut T` est exclusif, aucun autre emprunt ni usage du propriétaire n'est permis pendant sa durée de vie. Le compilateur (borrow checker) l'applique statiquement.
3. Quand plusieurs entrées pourraient être à l'origine de la sortie ou que la relation n'est pas unique ; `'static` pour une référence : valable toute la durée du programme ; pour un type `T: 'static` : le type ne contient pas de références empruntées de durée plus courte (il peut contenir des données possédées ou des références `'static`).
4. Parce que les vérifications d'emprunt se font à l'exécution (panique possible), que les cycles de `Rc` fuient, et que cela complique la concurrence et le raisonnement. Préférer des indices/arena, des phases de construction/emprunt, des canaux, des types possédés ou `Arc` sans `RefCell` si mutable partagé nécessaire.
5. Parce que la struct emprunte un buffer dont la durée de vie doit dépasser celle de la collection ; si la collection possède des valeurs qui empruntent un buffer local, le compilateur ne peut pas garantir la validité après la fin de vie du buffer.

> **À retenir**
> - **Propriété unique, emprunts aliasés suivis par le compilateur** : move, `Copy`, drop sont vos outils de base.
> - **Choisir la propriété est une décision de conception** : `&str` pour lire, `String` pour posséder, `Cow` pour les deux, indices/arena pour les graphes.
> - **Lifetimes = relations de durée de vie** ; l'élision suffit souvent, explicitez quand la relation est ambiguë ou dans les structs emprunteuses.
> - **`RefCell`/`clone()` ne sont pas des solutions par défaut** : préférez la restructuration.
