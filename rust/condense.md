# Version condensée — Rust en pratique pour ingénieurs systèmes

Ce parcours essentiel se lit en 2 à 4 heures et suit les neuf modules du cours. Chaque chapitre condense l'essentiel d'un module, avec ses définitions, ses pièges et des liens vers les sections détaillées du cours complet.

## 1. Les bases de Rust — premiers pas

Rust est un langage compilé en code natif, sans ramasse-miettes, dont la promesse centrale est de garantir la sûreté mémoire et l'absence de data races à la compilation. Pour un débutant, la difficulté n'est pas la syntaxe : elle vient du **modèle de propriété** et du **borrow checker**. Ce premier chapitre installe les réflexes nécessaires pour lire les erreurs du compilateur et écrire des programmes simples avant d'attaquer les modules spécialisés.

### De l'installation au premier binaire

**Définitions.** `rustc` est le compilateur ; **Cargo** est l'orchestrateur qui crée le projet, résout les dépendances, lance les tests et produit la documentation. Un **crate** est une unité de compilation et de distribution : un binaire (`src/main.rs`) et/ou une bibliothèque (`src/lib.rs`), décrite par `Cargo.toml`. Une **édition** (2015, 2018, 2021, 2024) est le dialecte syntaxique du crate, déclaré dans le manifeste ; elle ne change pas la version du compilateur installé. Le **mode debug** active les vérifications de débordement, le **mode release** optimise et les désactive par défaut.

**Analogie.** Un crate est une cuisine de restaurant : `Cargo.toml` est la recette et la liste des fournisseurs, `Cargo.lock` fige les lots exacts livrés, le compilateur joue le chef qui contrôle chaque geste avant le service, et `cargo run` sert une dégustation (debug) tandis que `cargo build --release` sort le plat de production. L'ownership est la règle du couteau unique : un seul responsable à la fois, qu'on peut prêter pour lire la recette ou confier pour couper, mais pas les deux simultanément.

Le cycle quotidien tient en quelques commandes ; chacune observe une étape différente :

| Commande | Ce qu'elle fait | À retenir |
|---|---|---|
| `cargo new mon_projet` | crée `Cargo.toml`, `src/main.rs` et un dépôt Git | `--vcs none` évite un dépôt imbriqué |
| `cargo check` | vérifie types et emprunts sans produire de binaire | plus rapide que `build`, ne teste pas l'exécution |
| `cargo run` | compile en debug puis exécute | premier build crée `target/` et télécharge |
| `cargo test` | compile et exécute les tests | les tests unitaires vivent dans le même fichier |
| `cargo build --release` | optimise | débordements d'entiers non détectés par défaut |
| `cargo fmt`, `cargo clippy` | formatage et lint | à lancer avant chaque commit |

`fn main()` est le point d'entrée. Un bloc renvoie sa dernière expression sans point-virgule ; ajouter un `;` transforme l'expression en instruction et produit le type unité `()`. Les macros se reconnaissent au `!` (`println!`, `format!`, `vec!`) et sont développées à la compilation.

**Pièges.** Ne versionnez jamais `target/`. Lisez toujours le premier message `error[E....]` : les suivants sont souvent des conséquences en cascade. `cargo check` ne remplace pas un test à l'exécution ; un binaire peut très bien compiler puis paniquer sur ses données. Enfin, ne confondez pas édition et version du compilateur : `rustc --version` indique l'outil, `Cargo.toml` le dialecte.

[Approfondir : comment Rust s'exécute →](cours-complet.html#r1-comment-rust-sexecute)

### Variables, types et mutabilité

Par défaut, une variable est **immuable** ; `mut` autorise la réécriture. Le **shadowing** consistant à redéclarer un nom crée une nouvelle variable qui masque la précédente : c'est pratique pour transformer une valeur tout en gardant un nom lisible. La mutabilité est une propriété déclarée, pas un détail interne.

Les types essentiels sont les entiers signés (`i8` à `i128`, `isize`), non signés (`u8` à `u128`, `usize`), les flottants (`f32`, `f64`), `bool`, `char`, les tableaux de taille fixe, les tuples, les slices et les types possédés comme `String` et `Vec<T>`. Les conversions numériques ne sont jamais implicites : il faut écrire `as`, `TryFrom` ou `From`. Un `i32` occupe 4 octets et vaut de l'ordre de ±2,1 milliards ; un `usize` est la taille d'un indice mémoire, 8 octets sur une machine 64 bits. En debug, `i32::MAX + 1` panique ; en release, le débordement enveloppe silencieusement, d'où l'intérêt de `checked_add`, `wrapping_add` ou `saturating_add` selon l'intention.

**Définitions utiles.** Une **référence** `&T` emprunte une valeur sans en prendre la propriété ; `&mut T` autorise la modification de façon exclusive. Une **slice** `&[T]` est une vue composée d'un pointeur et d'une longueur ; `&str` est une slice d'octets UTF-8 validée. `String` possède un buffer sur le tas, `&str` ne possède rien.

**Pièges.** Les chaînes UTF-8 ne s'indexent pas par entier : un `char` n'a pas forcément un octet, et indexer `s[0]` ne compile pas. Préférez les itérateurs de caractères ou d'octets, ou `chars().nth(n)` à bon escient. Utilisez `usize` pour les indices et longueurs, les types signés pour les différences et les calculs métier.

[Approfondir : variables, types et mutabilité →](cours-complet.html#r2-variables-types-et-mutabilite)

### Structures, énumérations et pattern matching

Une **structure** regroupe des champs nommés ou positionnels ; ses champs sont privés par défaut hors du module. Une **énumération** définit un ensemble fermé de variantes, éventuellement porteuses de données. Le **pattern matching** (`match`, `if let`, `while let`) déstructure ces valeurs et vérifie que tous les cas sont couverts : le compilateur refuse un `match` non exhaustif. C'est l'outil qui remplace les chaînes de conditions et les sentinelles `null`.

Un `enum` bien choisi rend les états impossibles explicites. Par exemple, `enum Etat { EnAttente, Connecte { id: u64 }, Ferme(Erreur) }` force le traitement de chaque cas et interdit de lire un `id` quand on est `EnAttente`. Les `Option<T>` et `Result<T, E>` sont eux-mêmes des énumérations de la bibliothèque standard : `Some`/`None` et `Ok`/`Err`.

**Pièges.** Ne mettez pas un `_ =>` fourre-tout dès le premier jet : vous perdrez l'avertissement quand une variante sera ajoutée. Préférez un `match` exhaustif et laissez le compilateur vous guider. De même, un `struct` avec un booléen `est_valide` combiné à cinq champs optionnels cache souvent un `enum` ou des newtypes validés.

### Collections, itérateurs et modules Cargo

La bibliothèque standard fournit `Vec<T>` (tableau dynamique), `String` (texte possédé UTF-8), `HashMap<K, V>` (table de hachage), `BTreeMap`, `VecDeque`, `HashSet`, etc. `Vec` et `String` séparent **longueur** (éléments utiles) et **capacité** (places réservées) : dépasser la capacité déclenche une réallocation qui recopie les éléments. `Vec::with_capacity(n)` évite des déménagements quand `n` est connu, mais réserver trop gaspille.

Les **itérateurs** sont paresseux : `iter()`, `map`, `filter`, `take`, `collect` forment une chaîne qui ne travaille qu'à la consommation. `collect()` matérialise et alloue ; `for` désucre en boucle d'itérateur. Préférer `iter()` à l'indexation manuelle est souvent plus clair et parfois plus rapide, car le compilateur élimine les vérifications de bornes inutiles.

**Modules et dépendances.** Un module regroupe code et visibilité (`pub`, `pub(crate)`) ; `mod` déclare, `use` importe. Cargo déclare les dépendances dans `[dependencies]`, avec une version et éventuellement des features. Le fichier `Cargo.lock` fige les versions résolues : versionnez-le pour un binaire, et utilisez `--locked` en CI. Ne confondez pas une dépendance de développement (`[dev-dependencies]`) avec une dépendance de production : le graphe réel se lit avec `cargo tree`, pas seulement dans le manifeste.

**Pièges.** `HashMap` n'a pas d'ordre stable ; ne basez jamais un format sérialisé ou un affichage reproductible sur son itération. Une chaîne de `clone()` dans une boucle chaude est un signal d'alerte. Et une dépendance déclarée avec `*` ou une version trop large peut casser demain : préférez une version mineure bornée et un lockfile relu.

[Approfondir : collections et itérateurs →](cours-complet.html#r6-collections-et-iterateurs)
[Approfondir : modules, Cargo et dépendances →](cours-complet.html#r7-modules-cargo-et-dependances)

### Erreurs, outils quotidiens et pièges de débutant

`Option<T>` exprime l'absence, `Result<T, E>` un échec récupérable. L'opérateur `?` propage l'échec en convertissant l'erreur via `From` et renvoie tôt. `unwrap()` et `expect()` sont acceptables pour un prototype ou un invariant réellement impossible ; sur une entrée externe, ils transforment une erreur attendue en panique. `panic!` sert à signaler un bug, pas une requête invalide.

**Définitions.** Le **type unité** `()` est l'absence de valeur utile. **Exhaustivité** signifie que tous les cas d'un `enum` sont traités. Le **lint** est un avertissement automatisé sur un motif suspect, fourni par `clippy`.

**Outils quotidiens.** `cargo fmt` normalise le style ; `cargo clippy -- -D warnings` traite les avertissements comme des erreurs ; `cargo test` exécute les tests unitaires, d'intégration et de documentation ; `cargo doc --open` construit la documentation ; `cargo check --message-format=short` compacte les erreurs. Prenez l'habitude de lancer `fmt`, `clippy` et `test` avant de partager du code.

**Pièges fréquents.** Modifier une variable sans `mut` ; oublier que `String` et `&str` sont deux types distincts ; croire qu'une affectation copie systématiquement (`String` est déplacé) ; indexer une `str` ; utiliser `unwrap()` sur une entrée réseau ; ignorer les avertissements de `clippy` ; confondre `==` et `PartialEq` sur les flottants (`NaN != NaN`, ne comparez pas des flottants avec `==`) ; enfin, abuser de `clone()` pour faire taire le borrow checker au lieu de repenser la propriété.

> **À retenir**
> - Rust compile en natif et vérifie types, propriété et emprunts avant l'exécution.
> - `cargo check`, `fmt`, `clippy` et `test` forment la boucle quotidienne.
> - `Option` et `Result` rendent absence et échec visibles ; `panic!` est pour les bugs.
> - Un `enum` et un `match` exhaustif valent mieux qu'un booléen ou une sentinelle.

## 2. Ownership, borrowing et lifetimes

Ce module est le cœur de Rust. Il faut cesser de raisonner en termes de « copie ou référence » pour penser en **responsabilités** : qui possède la ressource, qui la prête, combien de temps le prêt reste valide. Le compilateur transforme ces questions en erreurs concrètes, et la plupart des conflits révèlent une API ou une responsabilité mal placée.

### Propriété, move et drop

**Définitions.** Une **valeur** est une donnée vivante ; son **propriétaire** est la variable ou le champ responsable de sa destruction. Un **move** transfère cette propriété : l'ancienne variable devient inutilisable, même si aucun octet n'a été copié. `Copy` autorise une copie implicite bit à bit pour les types simples (entiers, booléens, références partagées, tuples de tels types) ; `Clone` exige une copie explicite, éventuellement coûteuse. **RAII** (Resource Acquisition Is Initialization) désigne la libération automatique par le destructeur `Drop` à la fin de la portée : fichiers, sockets, verrous et buffers sont libérés de façon déterministe.

**Analogie.** Un livre de bibliothèque a un propriétaire unique qui doit le rendre. Le prêter à plusieurs lecteurs correspond à `&T` ; le confier à un seul annotateur correspond à `&mut T` ; une **lifetime** est la date de retour inscrite sur le bon de prêt. Un livre déplacé change de porteur : l'ancien n'a plus le droit de le référencer.

**Chiffres et layout.** Un `String` occupe 24 octets sur une pile 64 bits (pointeur, longueur, capacité) et son buffer vit sur le tas ; `Option<String>` occupe aussi 24 octets grâce à la **niche** du pointeur non nul, tandis que `Option<u32>` en occupe 8 (valeur plus discriminant). Un `Vec<T>` est également un triplet de 3 mots machine. Ces détails comptent quand on stocke des millions de valeurs.

**Drop et move partiel.** Un type qui implémente `Drop` ne peut pas être démonté champ par champ sans précaution : le compilateur interdit de déplacer un champ hors d'un tout qui a un destructeur, sauf via `mem::take` ou `ManuallyDrop`. Un move partiel laisse le reste utilisable si le type n'a pas de `Drop`, mais rend le tout inutilisable.

**Pièges.** `clone()` sur un grand buffer coûte une allocation et une copie ; `Copy` ne doit pas masquer une ressource (ne rendez jamais `Copy` un type qui possède un handle). Retenez que `let y = x;` déplace un `String` mais copie un `i32`, et que passer une valeur à une fonction est aussi un move.

[Approfondir : propriété, move et drop →](cours-complet.html#11-propriete-move-et-drop)

### Emprunts, règles d'aliasing et slices

Un **emprunt partagé** `&T` permet la lecture sans transfert de propriété ; plusieurs `&T` peuvent coexister. Un **emprunt mutable** `&mut T` est exclusif : pendant sa durée, personne d'autre ne peut lire ni écrire la valeur, pas même son propriétaire. Ces deux règles d'**aliasing** (soit plusieurs lecteurs, soit un seul écrivain) sont vérifiées à la compilation par le **borrow checker**. Depuis les **NLL** (non-lexical lifetimes), un emprunt se termine à sa dernière utilisation réelle, pas à la fin du bloc.

**Définitions.** Une **slice** `&[T]` ou `&str` est un **pointeur épais** : adresse plus longueur. Elle emprunte une séquence sans la posséder, ce qui permet de passer des vues sur un buffer sans allouer. La **variance** décrit la manière dont les lifetimes se propagent : `&'a T` est covariant en `'a` (une référence à vie longue se raccourcit), tandis que `&'a mut T` est invariant en `T`, ce qui empêche de glisser un type à vie courte dans un emplacement mutable.

**Exemple chiffré.** Un parseur reçoit un fichier de 10 Mo. S'il découpe chaque ligne en `String`, il recopie potentiellement 10 Mo ; s'il produit des `&str` pointant dans le buffer d'entrée, il ne fait que stocker des couples (adresse, longueur), soit 16 octets par vue sur 64 bits, et zéro allocation. La contrepartie est que ces vues ne peuvent pas survivre au buffer : la lifetime l'exprime.

**Règles pratiques.** Pour lire, préférez `&str` et `&[T]` ; pour posséder, `String` et `Vec<T>` ; pour posséder seulement si nécessaire, `Cow<'a, str>`. Dans une struct, stocker une référence impose un paramètre de lifetime explicite ; stocker la donnée possédée simplifie souvent l'API. Un emprunt mutable ne peut pas coexister avec un autre accès, même en lecture, ce qui interdit de muter une collection pendant qu'on l'itère par référence.

**Pièges.** Le motif « je parcours `Vec` et j'y ajoute un élément » ne compile pas : l'itérateur emprunte le vecteur. Collectez les indices ou les données nécessaires, puis modifiez, ou utilisez `retain`, `drain` ou un index explicite. De même, renvoyer une référence vers une variable locale est refusé : elle mourrait avant l'appelant.

[Approfondir : emprunts et règles d'aliasing →](cours-complet.html#12-emprunts-et-regles-daliasing)

### Lifetimes sans mystère

Une **lifetime** (`'a`) est une contrainte de relation entre références, pas une durée mesurée à l'exécution. Elle dit par exemple « la référence retournée vit au plus aussi longtemps que l'entrée ». Le plus souvent, l'**élision** les rend implicites : une fonction à un seul paramètre référence retourne une référence de même lifetime. Dans une struct emprunteuse, il faut nommer le paramètre : `struct Vue<'a> { texte: &'a str }`.

**Pourquoi `'static`.** `'static` désigne une donnée valable pour toute l'exécution : littéraux, variables globales immuables, allocations fuitées volontairement (`Box::leak`). Une `&'static str` peut se raccourcir en `&'a str` par covariance, l'inverse est faux. Attention : `T: 'static` ne signifie pas que `T` vit éternellement, mais qu'il ne contient aucune référence de durée plus courte que le programme ; un `String` possédé est `'static`.

**Analogie.** La lifetime est le **bon de prêt** qui relie la fiche (la référence) au livre (la donnée). Le compilateur ne chronomètre pas la lecture ; il vérifie que le livre reste sur l'étagère tant qu'une fiche circule. Deux fiches sur le même livre sont permises pour lire, mais une fiche « annotation » exclut toutes les autres.

**Cas concrets.** `fn premier<'a>(s: &'a str) -> &'a str` renvoie une vue liée à l'entrée. Si une fonction prend `(&'a str, &'a str) -> &'a str`, elle doit choisir une donnée qui vit au moins aussi longtemps que les deux : souvent on écrit `fn choisir<'a>(a: &'a str, b: &'a str) -> &'a str` et le compilateur impose que `'a` soit l'intersection de vivacité. Les lifetimes dans les types génériques (`Iter<'a, T>`) documentent les emprunts internes ; les macros et les dérives (`#[derive(Clone)]`) gèrent la plupart des cas.

**Pièges.** Ajouter des lifetimes partout ne résout rien si la responsabilité est mauvaise. Une struct qui emprunte un buffer d'entrée complique les tests et le stockage ; si la donnée doit survivre, possédez-la ou utilisez `Arc<str>`. Ne cherchez pas à « allonger » une référence locale : c'est impossible par construction.

[Approfondir : concevoir avec le borrow checker →](cours-complet.html#13-concevoir-avec-le-borrow-checker)

### Concevoir avec le borrow checker

Le borrow checker n'est pas un obstacle arbitraire : chaque diagnostic pointe un endroit où deux responsabilités se chevauchent. Lisez la **note** et la suggestion : « value borrowed here after move », « cannot borrow as mutable because it is also borrowed as immutable », « returns a value referencing data owned by the current function ». Ces trois messages couvrent une grande partie des débuts.

**Stratégies de refactor.** Pour un conflit d'emprunt, demandez-vous qui devrait posséder : passer un `&mut` au lieu d'un `&`, déplacer la mutation dans une méthode, scinder un gros `struct` en deux (souvent la solution : deux champs distincts peuvent être empruntés mutuellement), ou retourner une valeur au lieu d'écrire dans un paramètre. Pour un graphe, préférez des **indices** (`Vec<Noeud>` + `Vec<usize>`) ou une **arena** plutôt qu'une forêt de `Rc<RefCell<...>>`. Pour des données partagées en lecture, `Arc<T>` suffit tant qu'il n'y a pas de mutation ; `RefCell` et `Mutex` ne sont à introduire qu'après avoir vérifié que le partage est réel.

**Définitions.** `Rc<T>` partage la propriété sur un seul thread ; `Arc<T>` est sa version atomique pour plusieurs threads. `RefCell<T>` déplace les vérifications d'emprunt à l'exécution et peut paniquer en cas de conflit ; `Cell<T>` copie des valeurs simples sans référence. `Cow<'a, T>` emprunte ou possède selon la modification.

**TP et mesure.** Un parseur de tokens **zéro-copie** stocke typiquement `enum Token<'a> { Mot(&'a str), Nombre(u64), Ponct(char) }` et parcourt le buffer avec un index. On évite ainsi une allocation par token ; sur 1 million de tokens, cela économise potentiellement des dizaines de mégaoctets et des millions d'appels à l'allocateur. Le prix est une lifetime liée au buffer, ce qui est acceptable tant que le parseur et la consommation restent dans la même portée.

**Pièges.** `Rc<RefCell<T>>` pour tout est un anti-pattern : il déplace les erreurs à l'exécution, crée des cycles de références (`Rc` fuit si le graphe est cyclique, d'où `Weak`), et masque une architecture floue. De même, `clone()` pour « satisfaire le compilateur » masque souvent un partage ou une propriété mal définis ; mesurez avant de céder.

> **À retenir**
> - Chaque valeur a un propriétaire unique ; move et drop en découlent.
> - Soit plusieurs `&T`, soit un seul `&mut T`, jamais les deux simultanément.
> - Les lifetimes expriment des relations de durée, pas des durées mesurées.
> - Choisir qui possède est une décision de conception ; `clone`, `Rc<RefCell<_>>` et lifetimes ne sont pas des rustines par défaut.

## 3. Traits, généricité et erreurs

Un trait est un contrat de comportements ; un générique est la promesse que le code fonctionnera pour tout type respectant ce contrat ; un `enum` est un ensemble fermé de cas. Ce module apprend à choisir entre ces trois outils d'abstraction sans perdre en performance ni en clarté, puis à placer l'échec dans le système de types avec `Result`, `Option` et `?`.

### Traits, cohérence et types associés

**Définitions.** Un **trait** est un ensemble de méthodes qu'un type peut implémenter ; il décrit ce que le type sait faire, pas comment il est représenté. Une **implémentation par défaut** fournit un comportement réutilisable que le type peut surcharger. La **règle de l'orphelin** (ou cohérence) impose qu'une implémentation soit permise seulement si le trait ou le type est local à la crate : cela garantit qu'aucune dépendance ne peut ajouter une implémentation conflictuelle sur votre type. Un **newtype** (`struct Metres(u64)`) est un type local qui enveloppe un type étranger ; il permet de contourner proprement la règle et d'ajouter des invariants.

**Analogie.** Un trait est le **menu d'un restaurant** : il liste les plats qu'un fournisseur sait préparer, pas sa recette interne. La cohérence est la règle de la carte : vous ne pouvez pas ajouter un plat au menu d'un autre restaurant. Le newtype est une enseigne que vous créez pour votre propre établissement autour d'un produit acheté ailleurs.

**Type associé ou paramètre générique.** Un **type associé** (`trait Iterateur { type Item; }`) est unique pour chaque implémentation : un type ne peut avoir qu'un seul `Item`. Un paramètre générique (`From<T>`) autorise plusieurs implémentations pour un même type cible. Le choix guide l'API : `Iterator` utilise `Item` car un itérateur a un seul type d'élément, tandis que `From` doit accepter plusieurs sources. Les bornes se combinent (`T: Clone + Send + 'static`), et les **supertraits** (`trait MonTrait: Debug`) exigent que l'implémenteur satisfasse aussi le contrat parent.

**Pièges.** Implémenter `Display` sur un nouveau type plutôt que sur un tuple brut évite les conflits et clarifie les messages. Ne mettez pas un trait sur tout : une fonction qui prend un `Vec<String>` concret est souvent plus lisible qu'une cascade de génériques. Et rappelez-vous qu'un trait peut avoir des méthodes génériques ou renvoyer `Self`, ce qui le rend non **object-safe** (incompatible avec `dyn Trait`).

[Approfondir : généricité et monomorphisation →](cours-complet.html#21-genericite-et-monomorphisation)

### Généricité, monomorphisation et dispatch

Un **générique** (`fn afficher<T: Display>(x: T)`) est résolu à la compilation : pour chaque type concret utilisé, le compilateur génère une version spécialisée du code, c'est la **monomorphisation**. Le **dispatch statique** en résulte : appel direct, inlining possible, aucune indirection, mais un binaire qui grossit avec le nombre de types et des temps de compilation plus longs. Le **dispatch dynamique** (`&dyn Trait`, `Box<dyn Trait>`) utilise une **vtable** (table de pointeurs de fonctions) et un pointeur de données : un seul code est partagé entre des types hétérogènes, au prix d'un appel indirect et d'inlining limité.

**Analogie.** Le dispatch statique est un cuisinier prévu à l'avance pour un plat précis : on peut préparer le poste de travail avant le service. Le dispatch dynamique est un traiteur appelé par téléphone via son numéro (la vtable) : on accepte n'importe quel traiteur, mais chaque appel compose un numéro. Un `enum` est un menu fermé : toutes les commandes sont connues, et le `match` vérifie qu'aucune n'est oubliée.

**Object safety.** Un trait peut être utilisé derrière `dyn Trait` si ses méthodes ne sont pas génériques, ne renvoient pas `Self` par valeur, ne prennent pas `self` par valeur sans précaution, et ne font pas référence à `Self` dans des positions incompatibles. Les méthodes `where Self: Sized` permettent d'exclure une méthode de l'interface dynamique.

**Chiffres et arbitrage.** Dans une boucle de 10 millions d'itérations, une indirection de vtable a un coût modeste par appel, mais elle empêche l'inlining et la vectorisation ; l'écart observé va souvent de quelques pour cent à un facteur deux selon la partie critique. À l'inverse, un générique instancié pour 200 types peut produire un binaire beaucoup plus volumineux. La bonne question n'est pas « statique ou dynamique ? » mais « ai-je besoin d'hétérogénéité à l'exécution ? ». Pour un protocole réseau fermé, un `enum` est souvent le meilleur choix : exhaustivité, pas de vtable, données localisées ; pour un point d'extension ouvert (plugins, backends), `dyn Trait` est naturel.

**Pièges.** `Box<dyn Trait>` alloue sur le tas : dans une collection de milliers d'éléments, préférez un `enum` ou une slice de références. Ne vous battez pas pour éviter toute vtable avant d'avoir mesuré ; ne l'ajoutez pas non plus par confort dans un chemin critique.

[Approfondir : dispatch statique, dynamique et enums →](cours-complet.html#22-dispatch-statique-dynamique-et-enums)

### Erreurs : Result, typage et contexte

**Définitions.** `Result<T, E>` représente un succès `Ok(T)` ou un échec `Err(E)` ; `Option<T>` représente une présence `Some(T)` ou une absence `None`. L'opérateur `?` remonte l'erreur et effectue une conversion via le trait `From`. `thiserror` génère des types d'erreur et des implémentations pour les bibliothèques ; `anyhow` fournit une erreur effacée avec contexte pour les binaires. `Error::source()` conserve la cause technique sous forme de chaîne, indispensable au diagnostic.

**Analogie.** Une erreur typée est un **formulaire administratif** avec des cases précises : le service appelant sait si le problème vient de la connexion, de la validation ou d'un conflit. `anyhow` est un **dossier de synthèse** annoté de notes : pratique pour un humain, mais peu exploitable par du code qui doit réagir différemment selon la cause. Les bibliothèques exposent des formulaires stables ; les applications assemblent un dossier lisible.

**Stratégie recommandée.** Dans une bibliothèque, définissez un `enum` d'erreurs par domaine, implémentez `Display`, `Error` et `From` pour les erreurs de bas niveau ; documentez la stabilité. Dans un binaire, `anyhow::Context` permet d'ajouter « lors de la lecture de config.toml » sans multiplier les types. À la frontière HTTP ou CLI, traduisez les catégories internes en messages externes sûrs sans divulguer de chemins ou de détails sensibles.

**Règles.** Réservez `unwrap()` aux tests et aux invariants manifestement impossibles (par exemple, un littéral constant analysé avec succès), jamais aux entrées utilisateur, aux fichiers ou au réseau. Un `panic!` ne doit pas traverser une frontière `extern "C"` ni un worker critique ; utilisez `catch_unwind` avec parcimonie et conversion en erreur. `Option` n'est pas un « mini-Result » sans information : si l'absence doit être journalisée, donnez-lui une raison (un type d'erreur ou un message).

**Pièges.** `?` exige que l'erreur se convertisse ; si `From` n'existe pas, écrivez `.map_err(...)` ou créez la variante. Ne perdez pas la cause : `map_err(|_| MonErreur)` efface le diagnostic. Un `match` imbriqué sur des `Result` se simplifie souvent par `?`, `ok_or`, `transpose` ou `collect::<Result<Vec<_>, _>>()`.

[Approfondir : Result, typage et contexte →](cours-complet.html#23-erreurs-result-typage-et-contexte)

### Machine à états typée et CLI

Le **typestate** encode une phase dans un paramètre de type : `Client<NonConnecte>` et `Client<Connecte>` sont deux types distincts, et seules les méthodes pertinentes existent sur chacun. Des marqueurs zéro taille (`PhantomData<NonConnecte>`) permettent de porter l'état sans coût mémoire. Une transition invalide, comme envoyer une requête avant la connexion, devient une erreur de compilation et non un `if` oublié à l'exécution.

**Exemple.** Un tunnel de paiement peut passer par `Brouillon`, `Valide` et `Paye`. La validation renvoie `Paiement<Valide>` seulement après contrôle des champs ; impossible d'appeler la fonction de remboursement sur un `Brouillon`. Le compilateur garantit le séquencement sans base de données ni booléen fuyant. Attention : les transitions qui échouent renvoient un `Result`, ce qui préserve l'invariant.

**CLI.** `clap` (ou un parseur manuel) sépare l'analyse des arguments de la logique. Définissez une structure de **configuration** validée, puis une fonction `run(config) -> Result<()>` testable sans ligne de commande. Les erreurs d'usage sortent avec un code non nul et un message sur stderr ; les erreurs internes sont journalisées avec contexte. Un binaire bien structuré sépare `main` (plomberie, code de sortie) du reste (bibliothèque testable).

**Pièges.** Le typestate ne remplace pas la validation d'entrées externes : un message réseau ne porte pas de type Rust. Il excite aussi les types si on multiplie les phases : gardez les états réellement porteurs d'invariants. Pour un CLI, ne mettez pas de `println!` dans le cœur métier : cela complique les tests et mélange stdout (données) et stderr (diagnostic).

> **À retenir**
> - Un trait est un contrat ; la cohérence vous empêche d'implémenter pour les autres.
> - Génériques = spécialisation et performance ; `dyn Trait` = flexibilité ; `enum` = exhaustivité.
> - Erreurs typées et stables dans les bibliothèques, contexte enrichi aux frontières.
> - `?` propage et convertit ; `panic!` signale un bug et ne traverse pas une frontière.

## 4. Concurrence : threads, canaux et verrous

Rust rend les **data races** impossibles en code sûr, mais il ne supprime pas les courses logiques, les interblocages ni la contention. Ce module montre comment le système de types encadre le partage (`Send`, `Sync`), puis quels outils choisir selon la topologie : messages par canal, données partagées sous verrou, ou atomiques pour des indicateurs simples.

### Data race, race condition et Send/Sync

**Définitions.** Une **data race** survient quand deux threads accèdent à la même donnée, avec au moins une écriture, sans synchronisation. C'est un comportement indéfini en C/C++ ; Rust l'interdit en code sûr. Une **race condition** est plus large : le résultat dépend de l'ordre d'exécution même si chaque accès est protégé. Rust ne l'interdit pas ; elle relève de la conception (ordre des opérations, invariants métier). `Send` signifie qu'une valeur peut être transférée entre threads ; `Sync` qu'une référence partagée `&T` peut être utilisée depuis plusieurs threads.

**Analogie.** Une data race est deux cuisiniers qui coupent la même carotte en même temps sans se parler : le résultat est imprévisible et le couteau peut blesser. Une race condition est deux serveurs qui prennent la dernière table disponible parce qu'ils ont chacun vérifié le planning avant que l'autre ne réserve : aucune écriture simultanée sur le même octet, mais le résultat est faux. `Send` et `Sync` sont les badges d'accès au restaurant : certains plats (données) peuvent être transportés entre salles, d'autres partagés sur place.

**Qui est quoi.** La plupart des types possédés sont `Send` ; les pointeurs bruts et `Rc<T>` ne le sont pas. `Mutex<T>` est `Sync` si `T: Send`, car il organise l'accès ; `RefCell<T>` n'est pas `Sync`. Le compilateur vérifie ces propriétés sur les génériques et les closures capturées par `thread::spawn`. Une erreur « future cannot be sent between threads safely » signifie souvent qu'un `Rc` ou un `RefCell` est tenu à travers un `.await`.

**Pièges.** `unsafe impl Send` ou `Sync` est une promesse que vous faites au compilateur, pas une formalité : si l'invariante est fausse, vous réintroduisez l'UB. Les **scoped threads** (`thread::scope`) permettent d'emprunter des données locales car le scope attend tous les threads avant de se terminer ; `thread::spawn` exige `'static` et possède ses captures.

[Approfondir : Send, Sync et le modèle de propriété →](cours-complet.html#31-send-sync-et-le-modele-de-propriete)

### Threads, canaux et backpressure

Un **canal** transfère des messages par propriété : l'émetteur `send` déplace la valeur, le récepteur `recv` la récupère. La bibliothèque standard fournit `mpsc` (multi-producteur, un consommateur). Un canal **borné** (`sync_channel(n)` ou un canal Tokio borné) bloque l'émetteur quand le tampon est plein ; un canal non borné accepte tant que la mémoire le permet. C'est la différence entre une file maîtrisée et un risque d'épuisement mémoire en pic de charge.

**Analogie.** Un canal est un **convoyeur de colis** avec une capacité limitée : quand la chaîne est pleine, le convoyeur ralentit l'amont (backpressure) au lieu d'empiler les colis jusqu'au plafond. Un canal non borné est un entrepôt sans limite : il absorbe un pic puis casse le plafond. La backpressure n'est pas un défaut, c'est un mécanisme de régulation qui reporte la pression vers le producteur.

**Ordres de grandeur.** Si un producteur émet 50 000 messages/s et qu'un consommateur traite 40 000 messages/s, l'écart de 10 000/s s'accumule : un canal non borné stocke environ 10 000 messages par seconde de retard, soit 600 000 en une minute. Avec une file de 1 000 et un blocage, le producteur ralentit à 40 000/s et la latence reste bornée. En revanche, si les producteurs doivent rester non bloquants (par exemple un callback réseau), il faut définir une politique de rejet ou de fusion.

**Patterns.** Un **pool de workers** consiste à créer N threads consommant une file bornée ; le nombre N est choisi selon les cœurs et le type de travail (CPU ou I/O). Les messages doivent transporter leur propriété pour éviter les verrous ; un `Arc<Mutex<...>>` partagé est parfois nécessaire mais souvent remplaçable par des messages. Pour l'arrêt, fermez le canal (drop de l'émetteur) et utilisez `join` pour attendre chaque worker ; un `AtomicBool` peut compléter un canal bloquant si nécessaire.

**Pièges.** Un `recv()` bloquant sans timeout sur un worker peut geler l'arrêt ; utilisez `recv_timeout` ou un motif d'arrêt explicite. Ne partagez pas un émetteur entre threads sans vérifier qu'il est `Clone` (c'est le cas de `Sender`) et que le récepteur est unique (`mpsc`). Enfin, un canal non borné n'est jamais une solution de backpressure.

[Approfondir : threads et canaux →](cours-complet.html#32-threads-et-canaux)

### Verrous, empoisonnement et contention

Un **Mutex** protège une donnée par un accès exclusif : `lock()` renvoie un garde qui déverrouille à son `Drop`. Un **RwLock** autorise plusieurs lecteurs ou un seul écrivain. Le **garde** est la preuve d'accès ; tant qu'il est vivant, les autres threads attendent. Les **atomiques** (`AtomicUsize`, `AtomicBool`, `AtomicPtr`) réalisent des opérations indivisibles sans verrou, utiles pour des compteurs, des drapeaux et des structures sans contention.

**Analogie.** Un `Mutex` est une **salle de réunion à clé unique** : une seule personne entre, et si elle trébuche en laissant un désordre (panique), la clé suivante porte la mention « à vérifier » : c'est l'**empoisonnement** (`PoisonError`). Un `RwLock` est une salle avec plusieurs chaises de lecture et un seul tableau à écrire : les lecteurs entrent ensemble, l'écrivain attend que la salle soit vide. Le garde est le badge qui se rend automatiquement en sortant.

**Empoisonnement.** Après une panique pendant qu'un verrou est tenu, `lock()` renvoie `Err(PoisonError)` car l'invariant protégé peut être incohérent. En pratique, on peut inspecter l'erreur et décider de poursuivre en récupérant le garde (`into_inner`) si l'on sait que l'état reste valide, ou propager l'échec. Ignorer systématiquement l'empoisonnement sans analyse est dangereux.

**Contention et faux partage.** Tenir un verrou pendant une entrée/sortie bloque tous les autres threads : la latence grimpe en cascade. Préférez calculer hors verrou, puis verrouiller pour une mise à jour courte. Le **faux partage** apparaît quand deux variables indépendantes partagent une ligne de cache (souvent 64 octets) et sont modifiées par deux cœurs : les invalidations de cache coûtent cher. Des atomiques placés dans des structures distinctes ou espacées (`#[repr(align(64))]`) atténuent ce phénomène. Le **sharding** consiste à découper une carte ou un compteur en N sous-ensembles protégés séparément pour réduire la contention.

**Deadlock.** Un interblocage survient quand deux threads tiennent chacun un verrou et attendent l'autre. Prévenez-le en imposant un ordre global de verrouillage, en évitant de tenir plusieurs verrous, ou en utilisant `try_lock` avec reprise. Un diagnostic utile : identifier la chaîne d'attente (thread A attend le verrou tenu par B, etc.) ; les traces et les timeouts de test aident à le révéler.

[Approfondir : verrous, atomiques et contention →](cours-complet.html#33-verrous-atomiques-et-contention)

### Atomiques et ordres mémoire

Une opération atomique est indivisible, mais sa **visibilité** dépend de l'`Ordering`. `Relaxed` garantit l'atomicité sans ordre de lecture/écriture ; `Acquire` sur une lecture et `Release` sur une écriture forment un couple **happens-before** : tout ce qui précède le `Release` est visible après l'`Acquire` correspondant. `AcqRel` combine les deux pour les opérations lecture-modification-écriture ; `SeqCst` ajoute un ordre total utilisé quand l'intuition ne suffit plus, au prix d'une contrainte plus forte.

**Analogie.** Un `Release` est un avis « j'ai fini d'écrire, tu peux lire » affiché **après** le dépôt des données ; un `Acquire` est la lecture de cet avis avant de consulter les données. `Relaxed` dit seulement « l'opération a bien eu lieu », sans garantie sur l'ordre des autres écritures. Un compteur incrémenté avec `fetch_add(1, Relaxed)` est correct pour compter, pas pour publier une structure.

**Cas typique.** Un producteur initialise une structure, puis publie un drapeau `AtomicBool` avec `Release` ; le consommateur lit le drapeau avec `Acquire` et voit alors les champs. Réciproquement, un simple drapeau de test avec `Relaxed` peut lire `true` avant que les données ne soient visibles, ce qui est un bug subtil. Les verrous fournissent déjà ces barrières : on n'écrit des atomiques à la main que lorsque le profilage montre que le verrou coûte trop cher, et on documente l'invariant.

**Pièges.** Ne mélangez pas accès atomique et accès non atomique à la même donnée : tous les accès doivent être atomiques. `compare_exchange` peut échouer de façon concurrente ; utilisez une boucle ou `fetch_update`. Enfin, un `AtomicUsize` ne remplace pas une accumulation complexe : pour plusieurs champs liés, un verrou ou un canal est plus simple et souvent plus rapide.

### Pièges de conception et test

Les bugs de concurrence sont souvent **non déterministes** : un test qui passe dix fois peut échouer une fois sur mille. Testez les charges, les arrêts, les paniques et les timeouts, pas seulement le chemin nominal. Pour les structures verrouillées, exposez des tests de stress avec plusieurs threads et vérifiez des invariants (somme conservée, nombre de messages traités). Des outils comme Loom explorent les entrelacements sur de petits modèles ; Miri détecte certaines violations de règles mémoire.

**Définitions.** Le **profilage de contention** mesure le temps d'attente sur les verrous (par exemple avec des compteurs ou des traces). Un **budget** de concurrence borne le nombre de tâches ou de requêtes simultanées. La **linéarisabilité** est la propriété qu'un objet concurrent se comporte comme si les opérations s'exécutaient une par une dans un certain ordre.

**Choix par défaut.** Possédez les données dans un seul thread et échangez par messages ; utilisez des données immuables partagées via `Arc` ; réservez `Mutex`/`RwLock` aux états réellement partagés ; réservez les atomiques aux drapeaux et compteurs. Si un partage semble complexe, c'est souvent que la frontière des responsabilités doit être redessinée. Un pool de workers avec file bornée et arrêt propre est un excellent exercice de synthèse : il combine propriété, canaux, gestion des erreurs et dimensionnement.

> **À retenir**
> - `Send` et `Sync` encodent la sûreté au type ; les data races sont interdites en code sûr.
> - Les races logiques restent votre responsabilité : ordre, invariants et timeouts.
> - Un canal borné crée de la backpressure ; un canal non borné diffère l'épuisement mémoire.
> - Sections critiques courtes, ordre de verrouillage fixe, mesurer la contention avant d'optimiser.

## 5. Async, runtimes et I/O

L'asynchrone permet de faire attendre des milliers de tâches sans consacrer un thread à chacune. En Rust, cela repose sur une séparation nette : le langage fournit les `Future` et `async`/`.await`, mais un **runtime** (Tokio, async-std, smol) fournit l'exécuteur, le réacteur d'I/O et les timers. Comprendre cette frontière évite les blocages d'exécuteur et les serveurs qui s'effondrent sous la charge.

### Future, poll et waker

**Définitions.** Un `Future` est une valeur **paresseuse** qui représente un calcul non terminé ; elle n'avance que lorsqu'on appelle `poll`. `poll` retourne `Poll::Ready(valeur)` quand c'est fini, ou `Poll::Pending` quand il faut attendre. Un **waker** est le mécanisme par lequel une ressource (socket, timer, canal) prévient le runtime qu'un futur en attente peut être repollé. Un **runtime** est l'exécuteur qui poll les tâches prêtes, fournit le réacteur d'I/O, les timers et un pool de threads bloquants. `async fn` est compilé en **machine à états** ; chaque `.await` est un point de suspension où la tâche rend la main. `Pin` garantit qu'un futur auto-référent ne bouge plus en mémoire ; `Unpin` indique qu'un type peut être déplacé sans casser ses références internes, ce qui est le cas de la plupart des types ordinaires.

**Analogie.** Un `Future` est une **recette en plusieurs étapes** posée sur un comptoir. Le runtime est le cuisinier qui lit une étape (`poll`) ; si un ingrédient manque (`Pending`), il pose un minuteur (le waker) et passe à une autre recette au lieu de rester planté devant le four. Un serveur qui appelle une fonction bloquante dans une tâche async est un cuisinier qui s'endort devant le four : tout le comptoir attend.

**Pourquoi `Pin`.** Un `async fn` peut contenir des références vers ses propres variables locales ; la machine à états est donc **auto-référente**. Si on la déplaçait après avoir pris ces références, celles-ci deviendraient invalides. `Pin<&mut T>` promet que la valeur ne bougera plus jusqu'à sa destruction. En pratique, on manipule rarement `Pin` directement : les macros `async` et les runtimes s'en chargent, sauf dans les cas avancés (futurs manuels, FFI).

**Taille et récursion.** La taille d'un futur est la somme de ses états et des valeurs vivantes à travers les `.await`. Une fonction `async` récursive doit passer par `Box::pin` pour donner une taille connue, sinon le compilateur signale un futur de taille infinie. Un futur énorme dans une boucle ou un `Vec` peut aussi coûter cher : découpez les grosses fonctions async en sous-fonctions.

**Pièges.** Créer un futur sans jamais `.await` ni le passer à `spawn` ne fait rien : c'est la paresse. Un `async fn` n'est pas un thread ; il ne consomme du temps CPU que lorsqu'il est pollé. Enfin, un futur ne doit pas être pollé après avoir renvoyé `Ready` (contrat de l'API), ce que les runtimes respectent.

[Approfondir : ce qu'est un Future →](cours-complet.html#41-ce-quest-un-future)

### Tokio en pratique

`#[tokio::main]` transforme une fonction `main` async en construction de runtime et exécution de la tâche principale. Les runtimes offrent plusieurs saveurs : mono-thread (`current_thread`) pour les tests ou les charges simples, multi-thread pour le parallélisme. Une **tâche** (`tokio::spawn`) est une unité indépendante confiée au runtime ; elle exige `Send + 'static` et retourne un `JoinHandle`, qu'il faut awaited (ou surveillé) pour récupérer le résultat et les paniques.

**Définitions.** `join!` attend plusieurs futurs sur la même tâche et renvoie tous leurs résultats ; `try_join!` s'arrête à la première erreur. `JoinSet` supervise un ensemble borné de tâches et récupère leurs résultats ou paniques au fur et à mesure ; c'est le bon outil quand le nombre de tâches grandit dynamiquement. `spawn_blocking` déporte une opération bloquante vers un pool de threads dédié. Les timers (`tokio::time::sleep`, `timeout`) sont des futurs et ne bloquent pas le worker.

**Analogie.** Le runtime est un **standard téléphonique** : les appels prêts sont traités par un opérateur ; un appel en attente est mis en attente avec un rappel (waker). `spawn_blocking` envoie les appels qui nécessitent un déplacement physique à une équipe dédiée, pour que les opérateurs du standard ne quittent pas leur poste.

**Règles d'or.** Ne bloquez jamais un worker async : pas de `std::fs` lourd, pas de `.wait()`, pas de boucle CPU de plusieurs centaines de millisecondes, pas de mutex `std` tenu à travers un `.await`. Utilisez les équivalents Tokio (`tokio::fs`, `tokio::net`), `spawn_blocking` pour le CPU ou les bibliothèques bloquantes, et un `tokio::sync::Mutex` si un verrou doit réellement être tenu pendant une suspension (garder un `std::sync::Mutex` à travers un `.await` est refusé par le compilateur car le garde n'est pas `Send`). Les limites de concurrence s'obtiennent avec un `Semaphore`.

**Exemple chiffré.** Un serveur à 1 000 requêtes/s où chaque requête fait un `sleep` de 50 ms ne nécessite qu'environ 50 requêtes simultanées en vol (`L = λ × W` = 1 000 × 0,05). Un seul worker peut suffire si le travail est surtout de l'attente ; en revanche, 50 ms de calcul CPU par requête imposeraient 50 cœurs ou une réduction du débit. Le dimensionnement se fait avec Little, pas au hasard.

**Pièges.** `tokio::spawn` sur une tâche qui panique ne fait pas tomber le runtime, mais l'erreur n'apparaît que si le `JoinHandle` est inspecté ; les tâches détachées peuvent donc échouer en silence. `select!` sans `biased` choisit de façon aléatoire parmi les branches prêtes, ce qui est souvent souhaitable pour l'équité, mais pas pour la reproductibilité. Évitez d'abriter un `RefCell` ou un `Rc` dans une tâche multidimensionnelle : préférez `Arc` et les types `Send`.

[Approfondir : Tokio en pratique →](cours-complet.html#42-tokio-en-pratique)

### Annulation, timeouts et budgets

En Rust, annuler un futur revient à le **drop** : `tokio::time::timeout`, `select!` ou l'abandon d'un `JoinHandle` détruisent le futur et libèrent ses ressources par `Drop`. C'est une **annulation coopérative** : le code n'est pas interrompu à n'importe quelle instruction, il est simplement abandonné à un point de suspension, ce qui laisse les opérations partielles possibles. Toute action non atomique (écriture réseau, commit, incrément) doit donc être **idempotente** ou nettoyée.

**Analogie.** Annuler, c'est retirer une commande du comptoir : si le cuisinier a déjà commencé à couper les légumes, il faut soit jeter proprement, soit pouvoir reprendre la recette. Un timeout n'est pas une garantie que l'opération distante s'est arrêtée ; le serveur d'en face peut avoir traité la requête. Les API de paiement le savent bien : une requête annulée côté client peut avoir réussi côté serveur, d'où les clés d'idempotence.

**Budgets.** Un **budget de temps** est une échéance globale propagée à travers les appels : au lieu d'un timeout de 30 s par étape (qui laisse 3 minutes à une requête), on fixe une échéance de bout en bout (par exemple 1 s) et chaque étape reçoit le temps restant. Tokio fournit `timeout`, `timeout_at` ; on peut aussi calculer `Instant::now() + Duration`. Un budget court protège les ressources et la latence, mais un budget trop court transforme des charges normales en erreurs : mesurez la distribution des latences (p50, p95, p99), pas seulement la moyenne.

**Timeout et `select!`.** `select!` attend le premier des futurs ; pensez à l'équité et à l'annulation : les branches non retenues sont droppées. Si une branche a des effets de bord, assurez-vous qu'ils sont sans conséquence. Un `JoinHandle` abandonné continue de tourner (la tâche n'est pas annulée par le drop du handle, sauf si `abort()` est appelé) ; c'est une source classique de travail « fantôme ».

**Pièges.** Ne mettez pas un timeout uniquement côté client en espérant limiter le serveur : le serveur doit aussi borner ses traitements. Ne confondez pas annulation et rollback ; si une transaction doit être annulée, gérez-le explicitement (garde scopée, compensation, journal). Testez les chemins d'annulation : un test qui ne vérifie que le succès ne verra jamais les états partiels.

[Approfondir : backpressure, limites et robustesse →](cours-complet.html#43-backpressure-limites-et-robustesse)

### Backpressure, limites et serveur robuste

Un serveur robuste se fixe des bornes à chaque étage : taille de message, nombre de connexions, requêtes en vol, taille de file, durée de traitement. Ces limites transforment une surcharge incontrôlée en refus explicite ou en ralentissement, ce qui est préférable à un épuisement mémoire. Les canaux bornés appliquent la backpressure en amont ; un `Semaphore` limite la concurrence des opérations coûteuses ; un `timeout` borne l'attente ; le **load shedding** rejette tôt quand le système est saturé (par exemple HTTP 503 avec `Retry-After`).

**Analogie.** La salle d'embarquement d'un aéroport a un nombre de places limité : au-delà, on fait attendre en amont ou on refuse, plutôt que d'empiler les passagers sur la piste. Un serveur qui accepte tout sans limite est un aéroport qui laisse entrer tout le monde jusqu'à l'effondrement des portiques.

**Framing TCP.** TCP est un **flux d'octets**, pas une suite de messages : une lecture peut renvoyer un morceau de ligne, deux lignes ou un octet. Le **framing** définit la frontière (délimiteur `\n`, préfixe de longueur, en-tête fixe) et impose un tampon borné. Un serveur **line-based** lit dans un buffer de taille maximale (par exemple 64 Kio), cherche le délimiteur, refuse une ligne trop longue et traite chaque ligne complète. Les lectures partielles (`partial reads`) sont la norme, pas l'exception ; un `read` renvoyant 0 signifie la fin de flux.

**Checklist de robustesse.** Borner la taille des messages et des files ; borner le nombre de connexions et de tâches ; appliquer des timeouts d'inactivité et d'échéance globale ; gérer proprement la fermeture (fin de flux, `shutdown`, libération des tâches) ; journaliser sans secrets ; exposer des métriques peu cardinales (nombre de connexions, latence, files, erreurs par catégorie) ; prévoir un signal d'arrêt (SIGTERM) qui cesse d'accepter, draine les requêtes en cours avec un délai maximal, puis sort.

**Pièges.** Une `String` grandissant sans limite à chaque lecture est une bombe à retardement : une seule connexion peut consommer toute la mémoire. Un `Mutex` partagé entre toutes les connexions crée un point de sérialisation. Un `spawn` par connexion sans sémaphore explose sous une attaque de connexions. Enfin, un serveur qui tolère les erreurs de parsing mais ne journalise pas leur catégorie prive l'exploitation du signal nécessaire.

### Pièges transversaux et TP

Le TP type est un serveur TCP **line-based** avec limites : accepter une connexion, lire des lignes bornées, traiter (écho, calcul ou routage), écrire une réponse, gérer les erreurs et l'arrêt. Il combine le framing, les tokens, l'`async`, les canaux et les limites. Mesurez le nombre de requêtes en vol, la taille maximale d'un message et le comportement quand un client est lent (slowloris) ; un client qui n'envoie jamais la fin de ligne doit être coupé par un timeout.

**Définitions.** Le **slowloris** est une attaque qui ouvre des connexions et envoie très lentement pour épuiser les connexions ou la mémoire. Un **drain** est la phase d'arrêt pendant laquelle on refuse les nouvelles requêtes et on laisse finir les requêtes en cours dans un délai borné. Une **métrique** est une mesure agrégée dans le temps (compteur, jauge, histogramme) ; une **trace** suit une requête précise à travers les couches.

**Test.** Écrivez des tests d'intégration qui lancent le serveur sur un port éphémère, envoient une ligne géante, une ligne valide, un flux coupé en deux, une connexion oisive ; vérifiez les réponses et l'absence de panique. Utilisez un timeout dans les tests pour éviter qu'un test bloqué ne gèle la CI. Vérifiez que le serveur s'arrête proprement et libère le port.

> **À retenir**
> - Un `Future` est une machine à états paresseuse : sans runtime et sans `poll`, rien ne se passe.
> - Ne bloquez jamais un worker async : `spawn_blocking`, timers et opérations non bloquantes.
> - Annulation = `drop` coopératif : rendez les effets de bord idempotents et testez les timeouts.
> - Bornez tout : messages, files, connexions, concurrence et échéances.

## 6. Mémoire, performance et systèmes

Optimiser sans mesurer est une perte de temps. Ce module donne d'abord les **ordres de grandeur** du coût des types et des allocations, puis la démarche de mesure (benchmarks reproductibles, profils, comptage d'allocations). Il se termine par les contextes systèmes (`no_std`, `mmap`, I/O tamponnée) et le cadre d'un `unsafe` justifié.

### Layout, pile, tas et coût des types

**Définitions.** Le **layout** d'un type est sa taille, son alignement et la disposition de ses champs. `repr(Rust)` laisse le compilateur réordonner les champs pour réduire le remplissage ; `repr(C)` impose l'ordre du C, nécessaire pour la FFI. La **pile** stocke les valeurs de taille connue à la compilation (dont le triplet d'un `Vec`) ; le **tas** contient les buffers alloués dynamiquement. Un **slice** `&[T]` est un pointeur épais (adresse + longueur) ; `Box<T>` est un pointeur propriétaire vers une valeur sur le tas.

**Analogie.** Un `Vec` est une **étagère extensible** : la longueur dit combien de livres sont rangés, la capacité combien de places sont construites. Quand les livres dépassent la capacité, on déménage toute l'étagère vers une plus grande et on recopie chaque livre. Réserver la bonne capacité évite les déménagements ; réserver 1 000 places pour dix livres immobilise de la place pour rien. Une slice est une **fiche de lecture** (adresse du premier livre + nombre de livres) qui ne possède pas les livres.

**Ordres de grandeur.** `u8` = 1 octet, `u32` = 4, `u64` = 8, `usize` = 8 sur 64 bits. `String` et `Vec<T>` = 24 octets sur la pile (pointeur, longueur, capacité), plus le buffer sur le tas. `Box<T>` = 8 octets sur la pile, plus l'allocation. `Option<u64>` = 16 octets (pas de niche dans les entiers) tandis que `Option<Box<T>>` ou `Option<NonZeroU64>` = 8 octets grâce à la **valeur de niche** (un motif de bits interdit par le type). L'alignement d'un `u64` est 8 ; un `struct { a: u8, b: u64 }` occupe souvent 16 octets à cause du remplissage, tandis qu'un réordonnancement `b` puis `a` peut réduire à 12 ou 16 selon l'alignement global — mesurez avec `std::mem::size_of`.

**Coût de la croissance.** Un `Vec` double généralement sa capacité : pour 1 million d'éléments, on effectue environ 20 réallocations, chacune copiant les éléments existants ; le coût total reste amorti linéaire, mais le pic mémoire peut atteindre le double ou le triple. `Vec::with_capacity(n)` puis `extend` élimine ces copies quand `n` est connu. `shrink_to_fit` libère l'excédent, au prix d'une réallocation.

**Pièges.** Un `Box` par élément dans une collection ajoute une allocation et une indirection par élément ; préférez stocker les valeurs directement. Attention aux `enum` avec une grosse variante : la taille de l'enum est celle de la plus grosse variante plus le discriminant, donc boxer la variante rare (`Box<GrosseVariante>`) réduit la taille de tous les éléments. `mem::size_of` sur un type générique ne doit pas être deviné : imprimez-le.

[Approfondir : layout et coût des types →](cours-complet.html#51-layout-et-cout-des-types)

### Itérateurs, allocation et formatage

Les **itérateurs** sont paresseux et composables : `map`, `filter`, `fold`, `take`, `zip` ne font rien tant qu'on ne consomme pas (`collect`, `for`, `sum`, `count`). Le compilateur monomorphise chaque chaîne et élimine souvent les abstractions ; une boucle indexée équivalente n'est pas nécessairement plus rapide. En revanche, `collect()` matérialise et alloue : collectez seulement quand vous avez besoin de la collection. `collect::<Result<Vec<_>, _>>()` s'arrête à la première erreur et évite les `unwrap` dans une boucle.

**Définitions.** `Cow<'a, T>` (clone-on-write) emprunte tant qu'aucune modification n'est nécessaire et clone en possédé via `to_mut()`. `format!` alloue une nouvelle `String` ; `write!` écrit dans un buffer existant ; `Display`/`Debug` produisent du texte sans nécessairement allouer si l'on écrit dans un buffer. Un **adaptateur** est une méthode d'itérateur qui retourne un nouvel itérateur (`map`, `filter`) sans exécuter le travail.

**Exemple chiffré.** Construire une chaîne avec `s = s + "morceau"` en boucle recopie et réalloue à chaque tour ; pour 10 000 morceaux de 10 octets, cela peut représenter des dizaines de mégaoctets copiés. Utiliser `String::with_capacity(total)` puis `push_str` ne fait aucune réallocation tant que la capacité suffit. De même, `format!("{a}{b}")` dans une boucle chaude alloue à chaque itération ; écrire dans un buffer réutilisé (`String::clear()` conserve la capacité) élimine ces allocations.

**Parsing zéro-copie.** Un parseur efficace renvoie des vues `&str` ou des indices dans le buffer d'entrée plutôt que de nouvelles `String`. Pour un CSV de 100 Mo, copier chaque champ peut doubler la mémoire résidente et déclencher des millions d'allocations ; découper des slices ne coûte qu'un couple pointeur/longueur par champ. `Cow` est utile quand une normalisation est parfois nécessaire (échappement, minuscules) : la plupart des champs restent empruntés, seuls les champs modifiés sont possédés.

**I/O tamponnée.** Lire octet par octet sur un fichier ou un socket sans tampon déclenche un appel système par octet : sur 10 Mo, c'est catastrophique. `BufReader`/`BufWriter` (par exemple 8 à 64 Kio) regroupent les appels ; pour les fichiers mappés en mémoire, `mmap` expose le contenu comme une slice sans copie, au prix de la gestion des pages et des signaux (SIGBUS si le fichier est tronqué). En Tokio, utilisez `AsyncBufReadExt` et des tampons bornés.

**Pièges.** Ne collectez pas un itérateur pour le parcourir une seule fois ; ne formatez pas des logs coûteux quand le niveau est désactivé (vérifiez le niveau avant de construire le message) ; ne mélangez pas `println!` et écriture directe dans le même flux sans raison ; et ne supposez pas qu'un `#[inline]` ou une chaîne d'itérateurs est toujours plus rapide sans mesure.

[Approfondir : itérateurs, allocation et formatage →](cours-complet.html#52-iterateurs-allocation-et-formatage)

### Mesurer : benchmarks, profils, allocations

**Définitions.** Un **benchmark** reproductible utilise un échauffement, plusieurs essais, des paramètres contrôlés et `black_box` pour empêcher le compilateur de supprimer le calcul mesuré. Le **profilage** mesure où passe le temps (`perf stat`, `perf record`, flamegraph) ou les allocations (`heaptrack`, `valgrind --tool=massif`, compteur global personnalisé). Un **flamegraph** agrège des échantillons de pile d'appels en rectangles proportionnels au temps.

**Démarche.** 1) Définir l'objectif : latence p99, débit, mémoire résidente, nombre d'allocations. 2) Établir une mesure de référence reproductible et stable (même machine, même charge, mêmes options). 3) Profiler pour trouver le **point chaud** ; ne devinez pas. 4) Optimiser une seule chose à la fois et remesurer. 5) Vérifier que le gain est réel et ne dégrade pas les autres métriques. Sur un service, le temps CPU n'est qu'une partie : la latence d'attente, les allocations et les copies pèsent souvent davantage.

**Outils.** `cargo bench` avec Criterion pour des micro-benchmarks statistiques ; `perf stat -d` pour les compteurs matériels (cycles, branches manquées, cache) ; `perf record`/`perf report` ou `cargo flamegraph` pour le temps par fonction ; `heaptrack` ou un allocateur instrumenté pour les allocations ; `cargo llvm-cov` pour la couverture ; `miri` pour détecter l'UB. Attention aux biais : fréquences turbo, cache froid, nucléation, ordonnancement.

**Exemple de lecture.** Un service qui passe 30 % du temps à parser, 50 % à attendre une base et 20 % à sérialiser : optimiser le parseur de 10 % améliore le temps CPU total de 3 %, mais la latence de bout en bout dépend surtout de la base et des timeouts. À l'inverse, une allocation par requête de 10 000 requêtes/s fait 10 000 allocations/s ; remplacer un `Vec` recréé par un buffer réutilisé peut supprimer l'essentiel de la pression sur l'allocateur.

**Pièges.** Mesurer sans `black_box` peut faire disparaître le code ; mesurer en debug au lieu de release fausse tout ; micro-optimiser une fonction qui ne représente que 2 % du temps ; comparer des machines ou des charges différentes ; oublier que le coût d'une optimisation (complexité, maintenance) doit être justifié. `unsafe` n'est pas une optimisation en soi : il déplace la preuve vers vous.

[Approfondir : systèmes, no_std, mmap, I/O et unsafe contrôlé →](cours-complet.html#53-systemes-no_std-mmap-io-unsafe-controle)

### Systèmes : no_std, mmap, I/O et unsafe contrôlé

**`no_std`** désigne un contexte sans la bibliothèque standard (embarqué, noyau, chargeur de démarrage) : on dispose de `core` pour les types de base, de `alloc` si un allocateur est fourni, mais pas de `std::fs`, de threads ni d'allocations implicites. Il faut choisir consciemment ce qu'on alloue et gérer les erreurs sans panique imprévue. Une cible `no_std` typique impose aussi une taille de binaire et une RAM très contraintes : chaque `Box`, `Vec` ou formatage se paie.

**I/O bas niveau.** `Read`/`Write` sont les traits de base ; `BufReader`/`BufWriter` ajoutent la tamponisation. Sur Unix, `mmap` projette un fichier dans l'espace d'adressage et permet de le lire comme une slice ; l'écriture nécessite de gérer la synchronisation (`msync`) et les accès concurrents. `O_DIRECT` contourne le cache page mais impose des contraintes d'alignement. Les appels système renvoient souvent un code d'erreur dans `errno` ; `std::io::Error` le convertit, et `ErrorKind` permet de distinguer « interrompu » (`Interrupted`, à réessayer) de « plus de fichiers ouverts » ou « permission refusée ».

**Unsafe contrôlé.** `unsafe` autorise des opérations que le compilateur ne peut pas vérifier (déréférencement de pointeur brut, appel de fonction unsafe, accès à un union, `transmute`, FFI) sans désactiver le borrow checker ni le vérificateur de types. Chaque bloc doit porter un commentaire `// SAFETY:` qui énonce les invariants respectés ; l'API exposée doit rester sûre pour ses appelants. Préférez `MaybeUninit`, `ManuallyDrop`, `bytemuck` et les conversions explicites à `transmute`. Les tests complémentaires (Miri, ASan/UBSan, fuzzing) détectent une partie des erreurs, sans prouver l'absence de bug.

**Exemple.** Un parseur qui lit des entiers dans un buffer réseau peut utiliser `from_ne_bytes` sur des tranches de 4 octets avec vérification de bornes, plutôt qu'un cast de pointeur. Le cast serait plus court mais dépendrait de l'alignement et de l'endianness ; la conversion explicite est sûre et souvent compilée en une seule instruction.

**Pièges.** Convertir un `&[u8]` en `&str` sans vérifier l'UTF-8 est un UB via `from_utf8_unchecked` si les octets sont invalides ; `std::str::from_utf8` est le choix par défaut. Un `Vec` créé depuis un pointeur C avec une capacité erronée provoque une libération invalide. Enfin, en `no_std`, une panique peut être fatale : définissez un comportement de panique cohérent et testez-le.

> **À retenir**
> - Comprenez le layout et les allocations avant de micro-optimiser ; mesurez d'abord.
> - Zéro-copie, buffers réutilisés et `with_capacity` donnent souvent les plus gros gains.
> - Un benchmark fiable contrôle l'environnement, l'échauffement et `black_box`.
> - `unsafe` est un contrat documenté et testé ; il ne remplace pas une mesure.

## 7. Unsafe, FFI et Pin

`unsafe` ne désactive ni le borrow checker ni le vérificateur de types : il ouvre la porte à quelques opérations que le compilateur ne sait pas prouver, et vous en devenez le garant. La FFI (interface de fonctions étrangères, ici C) est le cas d'usage principal, avec les structures auto-référentes et les optimisations mémoire. Ce module apprend à écrire une frontière `unsafe` étroite, documentée et testée, plutôt qu'à répandre du `unsafe` dans le code métier.

### Ce que signifie unsafe

**Définitions.** Le **comportement indéfini** (UB, undefined behavior) est une situation où le programme n'a plus aucune sémantique garantie : lecture non initialisée, accès hors bornes, aliasing invalide, références nulles ou désalignées, panique à travers une ABI C, `transmute` incompatible. Les symptômes peuvent apparaître très loin de la faute, ou ne jamais apparaître dans vos tests. Un **invariant de sûreté** est une condition que le code sûr attend et que le code `unsafe` doit garantir : pointeur valide, aligné, initialisé, vivant assez longtemps, unicité d'emprunt. Un **bloc `unsafe`** autorise une liste précise d'opérations (déréférencement de pointeur brut, appel d'une fonction `unsafe`, accès à un `union`, accès à un champ de `static mut`, `transmute`) qui restent sinon interdites.

**Analogie.** `unsafe` est un **passage de douane** : dans la zone sûre, le compilateur contrôle tout ; à la frontière, vous signez une déclaration (« ce pointeur est aligné et vivant », « cette allocation appartient à C », « cette callback ne panique pas »). Le commentaire `// SAFETY:` est cette déclaration. Sans lui, le relecteur ne peut pas savoir pourquoi l'opération est valide, et le prochain changement de code le cassera sans avertissement.

**Outils de base.** Un **pointeur brut** `*const T` ou `*mut T` porte une adresse et une **provenance** (l'allocation d'origine) ; il peut être nul ou invalide et ne se déréférence qu'avec un contrat. `MaybeUninit<T>` représente un emplacement non initialisé ; on ne lit `T` qu'après initialisation complète, ce qui compte pour les types à niches où toute valeur de bits n'est pas valide. `ManuallyDrop<T>` empêche le destructeur automatique ; il sert à transférer la propriété à une API externe, au risque d'une fuite ou d'une double libération. `mem::transmute` réinterprète les bits sans contrôle : évitez-le au profit de `from_le_bytes`, `as`, `bytemuck` ou conversions explicites.

**Règles d'écriture.** Isolez chaque opération `unsafe` dans une petite fonction ou un module, exposez une API **sûre** dont les invariants sont vérifiés à l'entrée, et documentez la section `# Safety` des fonctions `unsafe` publiques. Écrivez le commentaire `SAFETY` avant le code, avec les invariants concrets, puis ajoutez des tests ciblés (cas limites, pointeurs nuls, chaînes vidées, tailles extrêmes). Les preuves partielles que sont Miri, ASan/UBSan, fuzzing et revue humaine se complètent ; aucune ne garantit l'absence totale d'UB.

**Pièges.** `unsafe` n'est pas un raccourci de performance : déréférencer un pointeur brut sans bornes peut être plus lent qu'une slice vérifiée à cause des aliasing rules et empêcher des optimisations. Ne mélangez pas `unsafe` et code métier dans un même gros bloc : un bloc de 200 lignes est invérifiable. Et ne croyez pas qu'un test qui passe sous Miri prouve la sûreté : Miri vérifie un modèle, pas toutes les entrées ni toutes les cibles.

[Approfondir : ce que signifie unsafe →](cours-complet.html#61-ce-que-signifie-unsafe)

### Pin, Unpin et auto-référence

**Définitions.** `Pin<P>` est un pointeur qui garantit que la valeur pointée ne sera pas déplacée tant que le pin vit. `Unpin` est un trait automatique marquant les types qu'on peut déplacer sans casser de références internes ; la plupart des types ordinaires sont `Unpin`. Un type **auto-référent** contient un pointeur vers une partie de lui-même (par exemple un futur qui stocke un pointeur vers ses variables locales). Le **pinage structurel** désigne la décision, pour un type composite, de pinner ou non chacun de ses champs ; les macros `pin_project` aident à écrire ces projections sans `unsafe`.

**Analogie.** `Pin` est un **clou qui fixe le meuble au sol** : on peut encore lire ou modifier ce qui est dedans, mais on ne le déplace plus, car des câbles internes relient ses tiroirs. `Unpin` est une étiquette « ce meuble n'a pas de câble interne, on peut le déplacer ». Un futur async est un meuble câblé : ses `.await` peuvent créer des références vers ses locaux, d'où le pinage.

**Pourquoi c'est important.** La machine à états produite par `async fn` peut être auto-référente. Le runtime la place sur le tas (`Box::pin`) ou dans un emplacement stable avant de la poller, et ne la déplace plus. `Pin` empêche l'utilisateur de faire `mem::replace` ou `swap` sur la valeur épinglée sans `unsafe`. Pour les futurs écrits à la main, on implémente `Future` avec `Pin<&mut Self>` et on projette les champs avec précaution ; pour la majorité du code, on n'écrit jamais `Pin` soi-même.

**Cas FFI et données stables.** Certaines bibliothèques C conservent un pointeur vers une structure Rust après l'appel (callbacks, handles opaques). Si la structure bouge, le pointeur devient pendouillant : allouez-la en `Box` (adresse stable) ou épinglez-la, et documentez que l'adresse reste valide jusqu'à la destruction. Inversement, ne renvoyez jamais à C un pointeur vers une variable de pile locale.

**Pièges.** `Pin<Box<T>>` ne rend pas un `T` magiquement immobile si vous accédez à `&mut T` sans précaution : c'est le contrat d'API qui garantit qu'aucun `mem::swap` n'a lieu. Ne dérivez pas `Unpin` sur un type qui contient un champ auto-référent : vous autorisez le déplacement qui casse l'invariant. Enfin, `Pin` n'est pas une solution de synchronisation ; il ne protège pas les accès concurrents.

[Approfondir : Pin, Unpin et auto-référence →](cours-complet.html#62-pin-unpin-et-auto-reference)

### Interopérabilité C : ABI, layout et propriété

**Définitions.** L'**ABI** (Application Binary Interface) est la convention d'appel, de nommage et de disposition des types à la frontière avec un autre langage. `#[repr(C)]` impose l'ordre et l'alignement des champs compatibles C ; `#[no_mangle]` expose un symbole sans nom mangé ; `extern "C" fn` déclare une fonction appelable depuis C. Les types Rust comme `String`, `Vec` ou `&str` ne sont **pas** compatibles avec C : il faut utiliser des pointeurs, des longueurs, `CString`/`CStr` pour les chaînes terminées par un octet nul, et des types à taille fixe (`u32`, `i64`, `c_int`) pour les entiers.

**Propriété à la frontière.** Chaque transfert de mémoire doit avoir un propriétaire unique et documenté. Un motif classique : Rust alloue un `Box<T>`, le passe à C via `Box::into_raw`, C l'utilise et le renvoie, puis Rust le récupère avec `Box::from_raw` pour le détruire. Si C doit libérer, fournissez une fonction `extern "C"` de destruction et documentez l'allocateur ; ne laissez jamais deux côtés libérer le même bloc. Pour une chaîne, `CString::into_raw` et `CString::from_raw` suivent le même principe ; côté C, un pointeur reçu n'est valable que pendant la durée convenue.

**Callbacks et `user_data`.** Une bibliothèque C appelle souvent une fonction de rappel avec un pointeur opaque. Le motif sûr consiste à passer un `Box<T>` converti en `*mut c_void` (`user_data`), et la callback `extern "C"` le reconvertit pour accéder à l'état Rust. Toute **panique ne doit jamais traverser la frontière** : `extern "C"` qui panique est un UB (ou un abort selon les versions et options). Enveloppez le corps dans `std::panic::catch_unwind` si la callback peut échouer, ou déclarez que la panique est impossible et testez-le. Ne stockez pas de référence Rust dans `user_data` sans garantie de durée de vie ; préférez un pointeur possédé jusqu'à l'appel de destruction.

**Exemple de flux.** Un analyseur C fournit des tokens via une callback. Côté Rust, on construit un `Contexte { compteur, erreurs }` en `Box`, on passe `user_data = &mut *contexte as *mut _ as *mut c_void`, la callback reçoit le pointeur, vérifie le cas nul, reconvertit en `&mut Contexte` pour la durée de l'appel et traite le token. Après l'appel, on récupère le `Box` avec `Box::from_raw` et on inspecte le résultat. Chaque ligne `unsafe` correspond à une phrase du contrat : pointeur non nul, aligné, vivant pendant l'appel, accès exclusif.

**Validations.** Un wrapper sûr doit vérifier à l'entrée : pointeurs non nuls, tailles crédibles, encodage UTF-8 (`CStr::to_str` ou `from_utf8`), entier dans les bornes, version d'ABI. Refusez plutôt que de déborder. Si la bibliothèque C attend une chaîne terminée par `\0`, ne passez pas un `&str` directement : `CString::new` échoue si la chaîne contient un octet nul, ce qui est préférable à une troncature silencieuse.

**Pièges.** Utiliser `CString` mais garder un pointeur après le drop de la `CString` ; oublier `#[repr(C)]` sur une structure partagée ; supposer que `bool` C et `bool` Rust ont la même représentation pour toutes les ABI ; passer une longueur en `usize` à une API qui attend `u32` ; ne pas vérifier qu'un callback C n'est pas appelé après la destruction de l'état. Chaque piège de ce type est un bug mémoire, pas un simple décalage fonctionnel.

[Approfondir : interopérabilité C →](cours-complet.html#63-interoperabilite-c)

### Vérifier l'unsafe : outillage et méthode

**Outils.** **Miri** interprète le code et détecte une partie des UB (accès hors bornes, aliasing, use-after-free, données non initialisées) sur des tests et des petites entrées. **ASan** (AddressSanitizer) détecte les erreurs mémoire à l'exécution, **UBSan** les comportements indéfinis du C/C++, **TSan** les data races dans du code mixte. Le **fuzzing** (`cargo-fuzz`, `libFuzzer`, `AFL`) génère des entrées malformées pour les parseurs et les frontières. Ces outils ont chacun un coût, une couverture et des angles morts ; combinez-les selon le risque.

**Méthode de revue.** Pour chaque `unsafe` : quel invariant ? qui le garantit ? que se passe-t-il si l'appelant viole le contrat (documenté comme UB ou panique contrôlée) ? la durée de vie est-elle prouvée par le type ou seulement par un commentaire ? existe-t-il un test qui exerce le cas limite ? Peut-on réduire la surface en encapsulant l'opération dans une fonction sûre plus petite ? Un `unsafe` de 3 lignes relisible est préférable à un bloc de 50 lignes.

**Frontière de panique.** Documentez et testez le comportement en cas d'erreur C : codes de retour, `errno`, pointeurs nuls. Côté Rust, `catch_unwind` exige `UnwindSafe` ; ne l'utilisez pas comme contrôle de flux. En compilation `panic = "abort"`, une panique tue le processus : c'est acceptable pour un binaire qui préfère redémarrer, pas pour une bibliothèque insérée dans un processus hôte.

**Pièges.** Croire que Miri valide les performances ; il est très lent. Croire que le fuzzing prouve la sûreté : il trouve ce qu'il trouve dans le temps imparti. Oublier de tester la version release, où les débordements enveloppent et où l'optimiseur exploite les UB. Et surtout, ajouter `unsafe` pour « gagner 5 % » sans mesure ni revue : le coût de maintenance dépasse largement le gain.

> **À retenir**
> - `unsafe` est un contrat d'invariants accompagné d'un commentaire `SAFETY` et d'une API sûre.
> - Préférez les conversions explicites (`MaybeUninit`, `ManuallyDrop`, `bytemuck`) à `transmute`.
> - `Pin` fixe les données auto-référentes ; ne l'ajoutez pas sans comprendre quel champ doit rester stable.
> - FFI : ABI claire, propriété documentée, callbacks sans panique, validation à la frontière.

## 8. Sécurité, supply chain et chaîne d'outils

La mémoire sûre de Rust ne protège ni d'une dépendance malveillante, ni d'une erreur de logique, ni d'un secret journalisé, ni d'un script de build compromis. Un projet Rust moderne est un assemblage de dizaines ou de centaines de crates, de proc-macros et de workflows CI : chaque maillon est une surface d'attaque. Ce module adopte une posture d'audit : connaître les menaces, réduire et verrouiller les dépendances, écrire du code qui résiste aux entrées hostiles, et rendre la chaîne de livraison traçable.

### Menaces sur un projet Rust

**Définitions.** La **chaîne d'approvisionnement** (supply chain) regroupe les dépendances, outils, scripts de build, registres, caches et workflows qui produisent un artefact ; une faille dans un maillon compromet le binaire final. Le **typosquatting** consiste à publier un crate au nom proche d'un crate populaire (`serde_json` vs `serde_jason`) pour piéger une faute de frappe. Une version **yankée** n'est plus proposée aux nouvelles résolutions mais reste utilisable par les lockfiles existants. La **feature unification** fusionne les features demandées par plusieurs dépendances pour un même build : une feature activée par un voisin peut élargir le code compilé de manière inattendue. Un **build.rs** est un script exécuté à la compilation avec les droits de l'utilisateur ou du runner CI ; une **proc-macro** s'exécute dans le compilateur et peut lire des fichiers, lancer des processus ou exfiltrer des données.

**Analogie.** Un projet est une **cuisine de traiteur** qui livre des repas à des clients. Les crates sont les fournisseurs, `Cargo.lock` est le bon de commande exact, `build.rs` est un livreur qui entre dans la cuisine pendant la préparation, et le SBOM est la liste des lots servis. Une serrure sur la porte d'entrée ne sert à rien si un fournisseur compromis ajoute un ingrédient pendant la cuisson : il faut contrôler les fournisseurs, les livraisons et la traçabilité des plats sortis.

**Menaces typiques.** Un mainteneur de dépendance voit son compte compromis et publie une version malveillante ; une dépendance tire une dépendance transitive vulnérable ; un `build.rs` lit des variables d'environnement contenant un jeton CI ; un cache CI empoisonné réutilise un artefact non relu ; une feature « all » active une bibliothèque native fragile ; un avis RustSec concerne une crate utilisée en profondeur ; un registre miroir ou un dépôt Git non épinglé change sous vos pieds. Les dépendances ne sont pas seulement du code : ce sont des personnes, des comptes, des scripts et des artefacts.

**Surface d'attaque.** Les données externes (réseau, fichiers, CLI, FFI) sont évidemment hostiles, mais la chaîne de build l'est aussi : un crate de développement n'est pas compilé dans le binaire final, mais son `build.rs` s'exécute pendant les tests et la CI. Les secrets (jetons, clés) fuient par les logs, les variables d'environnement affichées, les core dumps, les messages d'erreur ou les copies mémoire non effacées. Une attaque par déni de service peut venir d'une entrée qui déclenche une allocation disproportionnée (longueur 32 bits annoncée avant tout contenu, JSON imbriqué profondément, bombe zip 1000:1) ou une récursion non bornée.

**Pièges.** Croire qu'un crate très téléchargé est automatiquement sûr ; croire que `Cargo.lock` rend une dépendance inoffensive ; croire que Rust protège des injections, des autorisations manquantes ou des failles cryptographiques. Le `--locked` fige les versions, pas leur contenu : une version peut être yankée ou un dépôt Git peut être réécrit si la source n'est pas épinglée par commit.

[Approfondir : menaces sur un projet Rust →](cours-complet.html#71-menaces-sur-un-projet-rust)

### Dépendances et build : verrouiller, auditer, réduire

**Définitions et outils.** `Cargo.lock` enregistre les versions exactes et les sommes de contrôle ; `--locked` fait échouer Cargo si le build devait modifier le lockfile, ce qui garantit que la CI teste exactement les versions relues. Les **avis RustSec** sont une base de vulnérabilités connues dans les crates ; `cargo audit` compare le lockfile aux avis et signale aussi les versions yankées. `cargo deny` applique une politique configurable dans `deny.toml` (avis, licences autorisées, sources, versions multiples, doublons). `cargo vet` et `cargo crev` organisent des attestations de revue humaine des dépendances. `cargo tree` affiche le graphe réel avec les features et les versions multiples.

**Analogie.** `cargo tree -d` est le **plan des fournisseurs** : il révèle qu'une même marchandise arrive en trois versions incompatibles, chacune tirant ses propres sous-traitants. `cargo audit` compare la liste des lots livrés aux rappels de sécurité publiés ; il ne voit que ce qui est déjà connu et publié, pas une porte dérobée inédite.

| Geste | But | Limite |
|---|---|---|
| `cargo tree -d` | repérer les versions multiples | ne juge pas la qualité |
| `cargo audit` | avis RustSec et versions yankées | ne voit que le publié |
| `cargo deny check` | politique licences/sources/avis | dépend de la configuration |
| `cargo vet` / `crev` | revue humaine attestée | coût de maintien |
| revue de `build.rs` | détecter scripts hostiles | manuelle, chronophage |
| `cargo metadata` | inventaire exact des crates | pas une évaluation de risque |

**Politique de dépendances.** Minimisez le nombre de crates et préférez les bibliothèques bien maintenues, à licence compatible et à historique lisible. Épinglez les sources Git par commit (`rev = "..."`) et vérifiez les registres miroirs. Auditez les `build.rs` et les proc-macros des dépendances critiques, ou remplacez-les par une alternative sans script. Révisez les mises à jour par lots plutôt qu'une par jour : c'est plus efficace et cela limite les surprises. Utilisez `--locked` en CI et dans les builds reproductibles. Pour les dépendances internes, un workspace et une politique de propriété claire réduisent l'inventaire.

**Feature unification.** Les features Cargo sont **additives** : activer une feature ne peut qu'ajouter du code ou des dépendances. Par conséquent, une feature demandée par une dépendance transitive s'applique à votre build. Auditez avec `cargo tree -e features` les features réellement actives, en particulier celles qui activent du code natif, du réseau ou de l'`unsafe`. Ne concevez pas vos propre features de manière à casser la compilation si deux d'entre elles sont actives en même temps.

**Pièges.** Un `cargo audit` vert ne signifie pas « aucune vulnérabilité », seulement « aucune connue dans la base ». Un avis peut concerner une fonctionnalité que vous n'utilisez pas : lisez la portée, ne mettez pas à jour aveuglément. Un lockfile jamais mis à jour accumule des versions obsolètes ; un lockfile mis à jour sans revue laisse entrer du code neuf. Ne commitez jamais de jeton dans `.cargo/config.toml`.

[Approfondir : dépendances et build →](cours-complet.html#72-dependances-et-build)

### Écrire du code sûr face à des entrées hostiles

**Validation aux frontières.** Toute donnée externe doit être validée avant d'être utilisée pour dimensionner une allocation, indexer, décoder ou lancer une récursion. Définissez des bornes explicites : taille maximale de message (par exemple 1 Mio), longueur maximale de chaîne, profondeur maximale d'imbrication (par exemple 32), nombre maximal d'éléments. Refusez tôt avec une erreur typée. **Ne faites jamais confiance à une longueur annoncée** : un en-tête qui dit « 4 milliards d'octets » ne doit pas provoquer `Vec::with_capacity(4_000_000_000)` avant d'avoir lu le contenu ; allouez par blocs plafonnés ou utilisez `try_reserve` pour transformer l'échec d'allocation en erreur.

**Bombes de désérialisation.** Un format autorisant la récursion (JSON, XML, structures arborescentes) peut provoquer un débordement de pile ; un format de compression peut se décompresser avec un ratio énorme ; un texte peut contenir des millions de délimiteurs. Limitez la profondeur, la taille décompressée, le nombre de tokens et le temps de traitement. Un parseur zéro-copie reste vulnérable s'il accepte une entrée de 10 Gio.

**Secrets.** Un secret (mot de passe, clé, jeton) ne doit apparaître ni dans les logs, ni dans `Debug`, ni dans les messages d'erreur, ni dans les variables d'environnement exposées au build. `secrecy` masque le `Debug` et restreint l'accès explicite (`expose_secret`) ; `zeroize` efface la mémoire à la destruction. Attention : `String` et `Vec` peuvent être réalloués et laisser des copies ; `zeroize` fonctionne sur les buffers que vous contrôlez. Les secrets ne doivent pas être passés en arguments de ligne de commande (visibles dans `ps`) ; utilisez un fichier ou un descripteur. Prévoyez la rotation et ne réutilisez jamais un secret entre environnements.

**Cryptographie applicative.** Utilisez des bibliothèques éprouvées (`RustCrypto`, `ring`, wrappers audités) plutôt que d'écrire votre propre primitive. Un **AEAD** (chiffrement authentifié avec données associées, par exemple AES-GCM ou ChaCha20-Poly1305) chiffre et authentifie en même temps. Un **nonce** ne doit jamais être réutilisé avec la même clé : utilisez un compteur unique ou un nonce aléatoire de taille suffisante (par exemple 96 bits pour AES-GCM) et documentez la stratégie. Les mots de passe se stockent avec une fonction de dérivation lente (Argon2id, scrypt, bcrypt), jamais avec un simple hachage rapide. Comparez les secrets en temps constant (`subtle`), pas avec `==` qui peut fuiter par le temps d'exécution.

**Débordements et paniques.** En release, les débordements d'entiers enveloppent ; si une longueur ou un index peut déborder, utilisez `checked_add`/`checked_sub`, `try_into` et des bornes explicites. Une panique dans un handler de requête peut être acceptable si elle est isolée, mais une panique dans une bibliothèque ou à travers une FFI ne l'est pas. Enfin, les erreurs doivent être **génériques côté client** et **détaillées côté journal** : ne renvoyez pas une trace de pile ou un chemin de fichier à un attaquant.

**Pièges.** Valider après avoir alloué ; utiliser `unwrap()` sur un `parse()` d'entrée ; journaliser un corps de requête contenant des données personnelles ou des jetons ; implémenter un « chiffrement maison » ; réutiliser un IV/nonce ; comparer des tokens avec `==` ; oublier que le mode debug peut afficher des structures entières. Enfin, les tests de sécurité doivent inclure des cas hostiles (taille maximale, profondeur maximale, UTF-8 invalide, chaîne sans terminateur) et pas seulement des cas nominaux.

[Approfondir : écrire du code sûr →](cours-complet.html#73-ecrire-du-code-sur)

### CI/CD, build reproductible et réponse à incident

**Définitions.** Un **build reproductible** produit les mêmes octets à partir des mêmes entrées, options et versions d'outils ; on le vérifie en comparant les empreintes (hashes) de deux builds indépendants. Un **SBOM** (Software Bill of Materials) est l'inventaire des composants et de leurs versions. La **provenance** (par exemple SLSA) atteste du dépôt, du commit et du workflow qui ont produit un artefact ; les signatures (Sigstore/cosign) lient un artefact à une identité. Un **cache CI** réutilise des compilations ou des téléchargements ; s'il est partagé ou empoisonné, il peut injecter du code.

**Pipeline minimal.** À chaque changement : `cargo fmt --check` ; `cargo clippy --all-targets -- -D warnings` ; `cargo test --locked` ; `cargo audit` et `cargo deny check` ; pour les zones sensibles, fuzzing court, Miri et sanitizers ; construction avec `--locked --release` et options de reproductibilité documentées ; génération d'un SBOM et signature de l'artefact. Les secrets CI doivent être limités aux jobs qui en ont besoin, avec des permissions minimales et sans exposition aux pull requests non fiables. Les actions et images doivent être épinglées par digest ou commit, pas par tag mouvant.

**Reproductibilité.** Fixez la chaîne d'outils (`rust-toolchain.toml` avec une version et des composants précis), le lockfile, les variables d'environnement pertinentes et le répertoire de build. Évitez les chemins absolus et les dates injectées dans le binaire ; si la date de build est nécessaire, passez-la par une variable contrôlée. Vérifiez la reproductibilité par un second build dans un conteneur propre, pas dans le même cache.

**Réponse à un avis de sécurité.** Identifiez la version et la fonctionnalité concernées, la portée réelle dans votre graphe (`cargo tree -i crate`), les conditions d'exploitation et les atténuations possibles. Décidez : mise à jour, rétrogradation, désactivation de feature, correctif local documenté avec échéance. Testez le changement, déployez avec un retour arrière prévu, puis mettez à jour le lockfile et la documentation. N'improvisez pas un correctif cryptographique sous pression : isolez l'incident, limitez l'exposition et communiquez.

**TP d'audit.** Prenez un projet réel ou fourni, produisez un rapport structuré : inventaire des dépendances et versions multiples, résultats d'`audit`/`deny`, revue des `build.rs` et proc-macros, features actives, entrées non validées, secrets potentiels, état de la CI, reproductibilité, plan de remédiation priorisé. La checklist détaillée se trouve dans les annexes du cours.

**Pièges.** Un pipeline vert ne garantit pas l'absence de faille ; il garantit que les contrôles prévus ont passé. Un artefact signé peut avoir été construit depuis un code compromis : la signature prouve l'origine, pas l'innocuité. Un cache partagé entre branches ouvre la porte à l'empoisonnement. Enfin, ne stockez pas les journaux de build contenant des secrets : nettoyez les variables et les sorties.

> **À retenir**
> - La sûreté mémoire ne couvre ni les dépendances, ni la logique, ni les secrets, ni la chaîne de build.
> - Verrouillez (`--locked`), auditez (`audit`, `deny`, revue des `build.rs`) et réduisez le graphe.
> - Validez et bornez toute entrée avant d'allouer, décoder ou récurser ; protégez les secrets.
> - CI : format, lint, tests, audit, fuzzing/Miri ciblés, artefacts reproductibles et signés.

## 9. Concevoir un projet Rust réel

Un service ou un outil Rust réussi n'est pas seulement du code qui compile : c'est une architecture dont le **domaine** est isolé, des **frontières** validées, des ressources bornées et une exploitation observables. Ce dernier module assemble les briques des modules précédents dans une démarche de conception : séparer les responsabilités, traiter un flux réseau avec framing et limites, dimensionner la concurrence avec Little, instrumenter sans fuiter de secrets, puis tester et auditer ce qui compte.

### Architecture : domaine, adaptateurs et composition

**Définitions.** Le **domaine** contient les types et règles métier, sans I/O, sans runtime et sans format de transport ; il doit rester testable seul. Un **adaptateur** traduit le réseau, le stockage, la CLI ou la FFI en types du domaine et inversement. La **composition** (`main`) charge la configuration, construit les adaptateurs et câble le domaine ; c'est le seul endroit qui connaît tous les composants. Une **frontière de confiance** est le point où des données ou du code externe entrent dans le système : réseau, fichier, CLI, FFI, dépendance. Un **workspace** Cargo regroupe plusieurs crates ; la direction des dépendances doit être explicite, idéalement `domaine` ne dépend de personne, `adaptateurs` dépend du domaine, `app` dépend des deux, et `#![forbid(unsafe_code)]` s'applique hors FFI.

**Analogie.** Un service est un **aéroport**. Le domaine est le règlement de sécurité et les types de billets valides ; les adaptateurs sont les guichets (réseau, stockage, CLI) qui traduisent les demandes ; `main` est la tour de contrôle qui câble les services. Une frontière de confiance est le contrôle des passeports : on ne laisse pas entrer un bagage non contrôlé dans la zone sûre. La backpressure est le nombre limité de places dans la salle d'embarquement : au-delà, on ferme l'accès ou on fait attendre en amont plutôt que d'empiler les passagers sur la piste.

**Workspace type.** On peut viser par exemple trois crates : `domaine` (types, invariants, aucune dépendance externe), `infra` (réseau, stockage, sérialisation, traduction d'erreurs), `app` (configuration, `main`, câblage). Les dépendances pointent vers l'intérieur : `app -> infra -> domaine`. Un test du domaine ne compile pas de serveur ni de base de données ; un changement de protocole reste dans `infra`. Cette séparation réduit aussi le temps de compilation incrémental, car le cœur change moins souvent que les adaptateurs.

**Typestate et états invalides.** Représentez les phases par des types plutôt que par des booléens ou des entiers : `Client<NonConnecte>` et `Client<Connecte>`, avec des marqueurs `PhantomData`, rendent les transitions invalides impossibles à compiler. Ne multipliez pas les phases pour autant : gardez celles qui portent un invariant réel (authentifié, validé, payé). Un `enum` fermé de commandes ou d'états reste souvent plus lisible qu'une hiérarchie de traits.

**Taxonomie d'erreurs.** Distinguez trois familles : **erreur de domaine** (règle métier violée, réponse 4xx ou message utilisateur précis), **erreur d'infrastructure** (base indisponible, timeout, réseau : 5xx ou retry avec backoff borné), **bug interne** (invariant cassé : journal d'alerte, 500 générique). La frontière traduit chaque famille en réponse externe sûre et en cause interne journalisée avec un identifiant de corrélation. `thiserror` convient aux bibliothèques ; `anyhow` au binaire ; les deux peuvent coexister si la conversion est explicite.

**Configuration.** Chargez la configuration au démarrage, validez-la et transformez-la en une structure typée ; refusez de démarrer si une valeur requise manque ou est incohérente. Distinguez valeurs par défaut, fichier, variables d'environnement et arguments, avec une priorité documentée. Ne lisez pas l'environnement au milieu d'une requête : cela rend les tests et le comportement imprévisibles. Les secrets viennent d'un fichier ou d'un magasin dédié, pas de la ligne de commande.

**Pièges.** Mettre la logique métier dans les handlers HTTP ; faire dépendre le domaine d'un framework ; exposer directement des types de transport dans le domaine ; démarrer un serveur avec une configuration invalide détectée seulement à la première requête ; journaliser des données personnelles ou des jetons. Un autre piège classique est l'adaptateur qui « fuit » : un `sqlx::Error` remonte jusqu'au client, révélant le schéma ou la requête SQL.

[Approfondir : architecture et frontières →](cours-complet.html#81-architecture-et-frontieres)

### Parsing zéro-copie et traitement de flux

**Définitions.** Le **framing** définit où commence et où finit un message dans un flux d'octets ; TCP n'a pas de notion de message. Une **lecture partielle** (`partial read`) signifie qu'une lecture renvoie moins que demandé, voire un seul octet : c'est normal. Un **budget mémoire** est la quantité maximale de données qu'une connexion, une file ou le processus accepte d'accumuler. Un parseur **zéro-copie** produit des vues (`&str`, `&[u8]`, indices) sur le buffer d'entrée au lieu de nouvelles allocations.

**Analogie.** Un flux TCP est un **ruban de papier** qui arrive par morceaux : on ne peut pas supposer qu'une phrase entière est là à chaque lecture. Le framing est la règle qui dit « une phrase se termine par un point » ou « les quatre premiers octets donnent la longueur ». Le buffer est une table de travail de taille fixe ; quand une phrase est incomplète, on attend le morceau suivant ; quand elle dépasse la taille maximale, on coupe la connexion au lieu de laisser la table déborder.

**Protocole line-based borné.** Un serveur lit dans un buffer de 64 Kio, cherche `\n`, traite la ligne complète, puis compacte le reste (`copy_within`) ou fait glisser un curseur. Si aucune ligne n'est trouvée et que le buffer est plein, il répond par une erreur ou ferme : c'est la borne contre les lignes géantes. Une ligne vide est valide ou ignorée selon la spécification ; une ligne en UTF-8 invalide renvoie une erreur de protocole, pas une panique. La taille maximale et le temps d'inactivité sont des paramètres explicites, testés.

**Budget mémoire chiffré.** 1 000 connexions simultanées avec un buffer de 64 Kio immobilisent 64 Mio, même si elles n'envoient rien ; avec un buffer de 8 Kio, 8 Mio. Le choix est un compromis entre mémoire et nombre de fragments à recoller. Ajoutez à cela les files de requêtes (par exemple 1 024 entrées de 2 Kio, soit 2 Mio) et les tampons d'écriture : le budget total se calcule avant la mise en production, pas après le premier OOM.

**Zéro-copie et lifetimes.** Un parseur peut renvoyer `enum Commande<'a> { Lire(&'a str), Ecrire { cle: &'a str, valeur: &'a str } }` ; les champs pointent dans la ligne du buffer. La ligne doit rester vivante pendant le traitement, ce qui est le cas si l'on traite puis jette avant de réutiliser le buffer. Si les données doivent être conservées au-delà (file asynchrone, stockage), copiez seulement le nécessaire (`to_owned`) ou utilisez un `Arc<str>`. Pour un parseur de nombres, vérifiez les bornes avec `str::parse` ou `checked_*` plutôt qu'un cast.

**Tests d'un parseur.** Testez une entrée valide, une ligne vide, un champ manquant, un octet nul, un UTF-8 invalide, une ligne exactement à la taille maximale, une ligne une de plus, et un flux coupé au milieu d'un message. Ajoutez un test différentiel contre une implémentation naïve si la spécification est subtile, et un fuzzing court sur la fonction de parsing. Un parseur zéro-copie est vulnérable aux mêmes entrées hostiles que les autres : la performance ne dispense pas des bornes.

**Pièges.** Utiliser `read_to_string` sans limite sur un socket ; supposer qu'un `read` renvoie tout le message ; allouer un `String` par ligne dans un serveur à fort débit ; gérer `\r\n` sans décider de la convention ; oublier que `\n` peut se trouver à l'intérieur d'un champ binaire ; conserver des `&str` vers un buffer réutilisé. Chacun de ces pièges est une source de bug fonctionnel ou de sécurité.

[Approfondir : parsing zéro-copie et traitement de flux →](cours-complet.html#82-parsing-zero-copie-et-traitement-de-flux)

### Réseau, concurrence et observabilité

**Little et dimensionnement.** La loi de Little `L = λ × W` relie le nombre moyen de requêtes en vol `L`, le débit `λ` et le temps de séjour moyen `W`. Un service à 2 000 requêtes/s et 20 ms de traitement moyen a environ 40 requêtes en vol ; un timeout de 2 s peut en accumuler jusqu'à 4 000 si le débit ne baisse pas. Pour dimensionner un pool de workers ou un sémaphore, prenez le débit cible et la latence au percentile élevé, pas seulement la moyenne. Un pool trop petit sérialise et fait monter la latence ; trop grand, il consomme mémoire et amplifie la contention.

**Backpressure et arrêt.** Chaque file est bornée ; chaque connexion a un timeout d'inactivité et une échéance de requête ; chaque opération coûteuse (base, appel externe) passe par un sémaphore. Quand le système sature, rejetez tôt (`503` ou fermeture) plutôt que d'empiler. À l'arrêt, cessez d'accepter, laissez les requêtes en cours finir dans un délai maximal (par exemple 10 s), puis annulez et libérez. Le **drain** doit être testé : un serveur qui ne s'arrête jamais bloque les déploiements.

**Observabilité.** Trois signaux complémentaires : **logs structurés** (clé/valeur, niveau, horodatage, identifiant de corrélation), **métriques** peu cardinales (compteurs d'erreurs par classe, histogrammes de latence, jauges de files et de connexions) et **traces** distribuées pour suivre une requête. N'utilisez jamais l'identifiant utilisateur ou l'URL brute comme étiquette de métrique : la cardinalité explose. Masquez ou omettez les secrets et les données personnelles dans les logs. Un journal d'audit séparé peut être nécessaire pour les actions sensibles.

**SLO et alertes.** Un **SLO** (objectif de niveau de service) définit par exemple 99,9 % de requêtes réussies en moins de 200 ms sur 30 jours glissants. Le **budget d'erreur** correspondant est de 0,1 %, soit environ 43 minutes par mois. Alertez sur les symptômes (taux d'erreur, latence p99, saturation des files) et sur la consommation rapide du budget, pas seulement sur le CPU. Un tableau de bord qui montre le budget restant aligne l'exploitation et le développement.

**Concurrence et partage.** Préférez des tâches possédant leurs données et des canaux bornés aux structures partagées. Si un état doit être partagé, utilisez `Arc` pour l'immutable, un verrou court ou un acteur dédié pour le mutable. Évitez de tenir un verrou à travers un `.await` ; utilisez `tokio::sync::Mutex` seulement si c'est nécessaire, et mesurez le temps d'attente. Un pool de workers peut être supervisé par un `JoinSet` borné, avec remontée des paniques et redémarrage contrôlé.

**Pièges.** Les tâches détachées qui échouent en silence ; les files non bornées ; les retries sans backoff ni jitter qui amplifient une panne ; les timeouts absents sur les appels sortants ; les logs en texte libre non corrélables ; les métriques à cardinalité élevée ; l'arrêt brutal qui perd les requêtes acceptées. Enfin, un service qui ne mesure pas sa latence réelle ne peut pas tenir un SLO.

[Approfondir : réseau, concurrence et observabilité →](cours-complet.html#83-reseau-concurrence-et-observabilite)

### Tests, revue et audit

**Pyramide et coût.** Les tests unitaires du domaine sont nombreux, rapides et déterministes ; les tests d'intégration montent les adaptateurs (base en conteneur, serveur sur port éphémère) ; les tests de bout en bout sont rares et lents. Chaque niveau prouve une propriété différente. Un test unitaire prouve une règle ; un test d'intégration prouve un câblage ; un test de charge prouve un comportement sous contrainte. Ne cherchez pas à tout prouver au niveau le plus coûteux.

| Type de test | Ce qu'il prouve | Coût | Limite |
|---|---|---|---|
| unitaire | logique, cas limites | faible | ne voit pas l'intégration |
| intégration | câblage, protocole, I/O | moyen | dépend de l'environnement |
| propriété | invariants sur des entrées variées | moyen | nécessite de bonnes propriétés |
| différentiel | équivalence avec une référence | moyen | la référence peut être fausse |
| fuzzing | robustesse aux entrées hostiles | élevé en temps | ne prouve pas l'absence de bug |
| Miri | UB dans le code exercé | très lent | couverture limitée |
| sanitizers | erreurs mémoire/UB à l'exécution | élevé | dépend des chemins testés |
| Loom | entrelacements sur un modèle | très ciblé | ne remplace pas les tests réels |
| mutation | qualité des tests | moyen | coûteux à grande échelle |

**Tests de propriétés et différentiels.** Pour un parseur, générez des entrées aléatoires structurées et vérifiez des invariants : le parseur ne panique pas, la concaténation des champs reconstruit l'entrée, les bornes sont respectées. Un test différentiel compare votre parseur rapide à une implémentation naïve lente sur les mêmes entrées : toute divergence est un bug (ou une ambiguïté de spécification à documenter). Le fuzzing complète en explorant les cas malformés sans logique métier.

**Tests de concurrence et d'annulation.** Testez l'arrêt pendant une requête, l'annulation d'un futur à mi-parcours, la panique d'un worker, la saturation de la file et le timeout d'un client lent. Utilisez des timeouts dans les tests pour qu'un blocage échoue au lieu de geler la CI. Pour les structures verrouillées, écrivez un test de stress avec plusieurs threads et un invariant vérifiable (somme conservée, nombre de messages). Loom aide sur de petits modèles d'atomes et de verrous, mais ne remplace pas un test d'intégration réaliste.

**Revue de code.** Lisez d'abord les **frontières** : entrées externes validées ? bornes ? erreurs traduites ? secrets absents des logs ? Ensuite la **concurrence** : verrous tenus trop longtemps, `.await` sous verrou, tâches non supervisées, files non bornées. Puis la **propriété** : clones inutiles, allocations dans les boucles chaudes, `unwrap` sur entrée externe, `unsafe` sans `SAFETY`. Enfin les tests : cas hostiles, timeouts, assertions sur les erreurs, pas seulement le chemin heureux. Le style vient après ; `rustfmt` et `clippy` s'en chargent en grande partie.

**Audit outillé et manuel.** L'audit combine `cargo audit`, `cargo deny`, `cargo tree -d`, revue des `build.rs` et proc-macros, inventaire des features, vérification des secrets dans le dépôt et l'historique, et revue manuelle des zones sensibles. Les outils trouvent des motifs connus ; la revue trouve les erreurs de conception. Le rapport doit classer les constats par gravité et proposer une remédiation avec échéance et test de non-régression.

**Pièges.** Écrire des tests qui n'assertent rien ; tester uniquement le succès ; utiliser `sleep` pour synchroniser des threads ; mocker le domaine au point de ne plus tester que le mock ; considérer une couverture de 100 % comme une garantie ; oublier de tester les messages d'erreur et les codes de statut. Un test doit échouer pour la bonne raison quand le code est cassé : vérifiez-le par mutation ou en cassant volontairement l'implémentation.

[Approfondir : tests, revue et audit →](cours-complet.html#84-tests-revue-et-audit)

### Livraison, exploitation et pièges de bout en bout

**Chaîne de livraison.** Le binaire est construit avec `--locked --release`, des options de reproductibilité documentées et une chaîne d'outils épinglée. La CI exécute format, lint, tests, audit et, pour les zones sensibles, fuzzing/Miri/sanitizers. L'artefact est accompagné d'un SBOM, d'une provenance et d'une signature ; le déploiement se fait par étapes (canari, pourcentage progressif) avec des indicateurs de santé et un retour arrière testé. Les migrations de données sont compatibles avec l'ancienne et la nouvelle version pendant le déploiement.

**Exploitation.** Un service expose un endpoint de santé (vivacité et disponibilité distinctes), des métriques et des logs corrélés. Les alertes visent les symptômes visibles par l'utilisateur et la saturation imminente, pas chaque exception. Un runbook documente les gestes d'incident : identifier le périmètre, atténuer (désactiver une feature, réduire la charge, revenir en arrière), communiquer, puis corriger et ajouter un test. Les configurations de production sont versionnées et revues comme du code.

**Sécurité en production.** Moindre privilège pour le processus et le conteneur, système de fichiers en lecture seule si possible, limites de ressources (mémoire, CPU, fichiers ouverts), TLS vérifié côté client avec des certificats renouvelables, en-têtes de sécurité aux frontières HTTP, et rotation des secrets. Ne désactivez pas la vérification TLS pour « faire marcher » un appel interne : corrigez la chaîne de confiance. Limitez les ports d'écoute et les sorties réseau au strict nécessaire.

**Pièges transversaux.** Un service qui ne démarre pas si une dépendance externe est absente au lieu de servir en mode dégradé ou d'échouer proprement ; une configuration par défaut dangereuse en production (mode debug, auth désactivée) ; un retour arrière impossible faute de compatibilité de schéma ; des logs non structurés impossibles à agréger ; des métriques qui ne mesurent pas la bonne unité (secondes vs millisecondes) ; des tests de charge qui ne correspondent pas au profil réel. Enfin, la dette de dépendances non mises à jour se transforme en incident le jour où une faille critique tombe.

**Synthèse du parcours.** Vous savez maintenant concevoir des types qui portent les invariants, gérer la propriété et les erreurs, choisir entre threads et async, borner les ressources, mesurer avant d'optimiser, isoler l'`unsafe` et sécuriser la chaîne de livraison. La pratique consiste à appliquer ces réflexes sur un petit projet complet : un service line-based ou un outil d'analyse de fichiers, avec domaine séparé, adaptateurs testés, limites explicites, métriques et audit automatisé.

> **À retenir**
> - Domaine au centre, adaptateurs autour, dépendances qui pointent vers l'intérieur.
> - Framing, limites, backpressure, timeouts et arrêt propre sont non négociables pour un service réseau.
> - Logs structurés, métriques peu cardinales, traces corrélées, jamais de secrets.
> - Tests différentiels, propriétés et fuzzing pour les parseurs ; Miri/sanitizers pour l'`unsafe` ; audit outillé et revue humaine.

## Parcours de révision

Cette section propose un plan de révision actif de 2 à 4 heures, à adapter selon vos lacunes. L'objectif n'est pas de relire passivement mais de **produire** : expliquer, coder de mémoire, diagnostiquer des erreurs, refaire les exercices clés.

| Créneau | Contenu | Production attendue |
|---|---|---|
| 20 min | Chapitres 1 et 2 : propriété, emprunts, lifetimes | expliquer move/Copy/drop et les règles d'aliasing sans notes |
| 20 min | Chapitre 3 : traits, dispatch, erreurs | choisir générique/dyn/enum pour trois cas concrets |
| 20 min | Chapitre 4 : concurrence | dessiner un pool de workers avec file bornée et arrêt |
| 20 min | Chapitre 5 : async | expliquer poll/waker, annulation, timeout et backpressure |
| 20 min | Chapitre 6 : performance | citer trois coûts cachés et la démarche de mesure |
| 20 min | Chapitres 7 et 8 : unsafe/FFI et supply chain | rédiger un `SAFETY` et une checklist d'audit |
| 30 min | Chapitre 9 : conception | esquisse d'architecture en couches et choix de limites |
| 20 min | Relecture des pièges et auto-évaluation | dix questions ci-dessous traitées à l'écrit |

**Questions d'auto-évaluation.** 1) Pourquoi `let b = a;` invalide-t-il `a` pour un `String` mais pas pour un `i32` ? 2) Pourquoi `&mut T` est-il invariant en `T` et qu'est-ce que cela empêche ? 3) Quand préférer un `enum` à `dyn Trait` ? 4) Que garantit `?` et comment préserver la cause d'une erreur ? 5) Quelle est la différence entre data race et race condition ? Que vérifient `Send` et `Sync` ? 6) Pourquoi un canal non borné n'est-il jamais une backpressure ? 7) Que se passe-t-il quand on drop un futur en attente ? Pourquoi l'idempotence est-elle nécessaire ? 8) Comment un `Vec` grandit-il, et comment éviter les réallocations quand la taille est connue ? 9) Quelles opérations `unsafe` connaissez-vous et que doit contenir un commentaire `SAFETY` ? 10) Quelles protections appliquez-vous aux dépendances et à la CI ?

**Exercices express.** Écrire un parseur de tokens zéro-copie sur une ligne ; transformer une fonction qui clone en fonction qui emprunte ; remplacer une `Vec<String>` par des `&str` dans un parseur ; corriger un `Mutex` tenu à travers un `.await` ; ajouter une limite de taille à un `read_to_string` ; écrire un `extern "C"` avec `catch_unwind` ; rédiger un `deny.toml` minimal ; ajouter un test de propriété sur un parseur. Faites-les avec le compilateur, pas seulement sur papier : les messages d'erreur sont une partie de la compétence.

**Méthode de diagnostic.** Face à une erreur de borrow checker : lire la note, identifier qui possède, qui emprunte, où l'emprunt commence et se termine ; essayer `&` puis `&mut`, envisager de séparer les champs ou de retourner une valeur. Face à une erreur d'async : vérifier `Send`, `'static`, les verrous tenus à travers `.await` et les types bloquants. Face à un plantage en production : réduire l'entrée, vérifier les bornes, regarder les logs corrélés, reproduire en test avant de corriger.

**Rituel de fin de révision.** Expliquez à voix haute les dix idées ci-dessous sans relire, puis vérifiez la liste. Rejouez un exercice de chaque module. Notez les notions que vous avez dû vérifier : ce sont vos prochaines lectures. Après cette révision, le cours complet et l'examen final permettent de valider les détails et les études de cas.

## Si vous ne retenez que dix choses

1. **Chaque valeur a un propriétaire unique** ; le move transfère la responsabilité et `Drop` libère à la sortie de portée. `Copy` copie les types simples, `Clone` rend la copie explicite.
2. **Soit plusieurs `&T`, soit un seul `&mut T`** : le borrow checker vérifie l'aliasing à la compilation, et les lifetimes expriment des relations de durée.
3. **La propriété est un choix de conception** : `&str` pour lire, `String` pour posséder, `Cow` pour les deux, indices ou arena pour les graphes. `clone()` n'est pas une solution par défaut.
4. **Génériques pour la performance, `dyn Trait` pour l'hétérogénéité, `enum` pour les protocoles fermés** : choisissez selon le besoin réel et mesurez.
5. **`Result` et `Option` placent l'absence et l'échec dans le type** ; `?` propage et convertit, les bibliothèques exposent des erreurs typées, `panic!` signale un bug et ne traverse jamais une FFI.
6. **`Send` et `Sync` rendent les data races impossibles en code sûr**, mais les races logiques restent votre responsabilité : files bornées, verrous courts, ordre de verrouillage fixe, contention mesurée.
7. **Un `Future` ne progresse que pollé par un runtime** : jamais de blocage dans un worker, `spawn_blocking` pour le travail bloquant, annulation coopérative et opérations idempotentes.
8. **Mesurez avant d'optimiser** : layout, allocations, zéro-copie, buffers réutilisés et profils reproductibles guident des gains réels ; `unsafe` n'est pas une optimisation.
9. **`unsafe` est un contrat local** : invariants documentés par `SAFETY`, API sûre, `Pin` pour l'auto-référence, FFI avec ABI claire, propriété sans ambiguïté et callbacks sans panique, vérifiés par Miri, sanitizers et fuzzing.
10. **La sûreté mémoire ne suffit pas** : auditez et verrouillez les dépendances (`--locked`, `audit`, `deny`, revue des `build.rs`), validez toute entrée, protégez les secrets, livrez des builds reproductibles, observables et réversibles.
