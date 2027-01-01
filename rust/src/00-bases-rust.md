# Les bases de Rust : premiers pas

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Rust est un langage compilé en code natif, sans ramasse-miettes, dont la promesse centrale est de garantir la sûreté mémoire et l'absence de data races à la compilation. Pour un débutant, la difficulté n'est pas la syntaxe : elle vient du **modèle de propriété** et du **borrow checker**. Ce premier chapitre installe les réflexes nécessaires pour lire les erreurs du compilateur et écrire des programmes simples avant d'attaquer les modules spécialisés.

## 2. L'intuition

> **À retenir**
> - Rust compile en natif et vérifie types, propriété et emprunts avant l'exécution.
> - `cargo check`, `fmt`, `clippy` et `test` forment la boucle quotidienne.
> - `Option` et `Result` rendent absence et échec visibles ; `panic!` est pour les bugs.
> - Un `enum` et un `match` exhaustif valent mieux qu'un booléen ou une sentinelle.

## 3. La construction mentale

![Carte du chapitre : Les bases de Rust : premiers pas](assets/parcours/00-bases-rust.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **De l'installation au premier binaire**
- **Variables, types et mutabilité**
- **Structures, énumérations et pattern matching**
- **Collections, itérateurs et modules Cargo**
- **Erreurs, outils quotidiens et pièges de débutant**

## 4. Le mécanisme réel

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

### Variables, types et mutabilité

Par défaut, une variable est **immuable** ; `mut` autorise la réécriture. Le **shadowing** consistant à redéclarer un nom crée une nouvelle variable qui masque la précédente : c'est pratique pour transformer une valeur tout en gardant un nom lisible. La mutabilité est une propriété déclarée, pas un détail interne.

Les types essentiels sont les entiers signés (`i8` à `i128`, `isize`), non signés (`u8` à `u128`, `usize`), les flottants (`f32`, `f64`), `bool`, `char`, les tableaux de taille fixe, les tuples, les slices et les types possédés comme `String` et `Vec<T>`. Les conversions numériques ne sont jamais implicites : il faut écrire `as`, `TryFrom` ou `From`. Un `i32` occupe 4 octets et vaut de l'ordre de ±2,1 milliards ; un `usize` est la taille d'un indice mémoire, 8 octets sur une machine 64 bits. En debug, `i32::MAX + 1` panique ; en release, le débordement enveloppe silencieusement, d'où l'intérêt de `checked_add`, `wrapping_add` ou `saturating_add` selon l'intention.

**Définitions utiles.** Une **référence** `&T` emprunte une valeur sans en prendre la propriété ; `&mut T` autorise la modification de façon exclusive. Une **slice** `&[T]` est une vue composée d'un pointeur et d'une longueur ; `&str` est une slice d'octets UTF-8 validée. `String` possède un buffer sur le tas, `&str` ne possède rien.

**Pièges.** Les chaînes UTF-8 ne s'indexent pas par entier : un `char` n'a pas forcément un octet, et indexer `s[0]` ne compile pas. Préférez les itérateurs de caractères ou d'octets, ou `chars().nth(n)` à bon escient. Utilisez `usize` pour les indices et longueurs, les types signés pour les différences et les calculs métier.

### Structures, énumérations et pattern matching

Une **structure** regroupe des champs nommés ou positionnels ; ses champs sont privés par défaut hors du module. Une **énumération** définit un ensemble fermé de variantes, éventuellement porteuses de données. Le **pattern matching** (`match`, `if let`, `while let`) déstructure ces valeurs et vérifie que tous les cas sont couverts : le compilateur refuse un `match` non exhaustif. C'est l'outil qui remplace les chaînes de conditions et les sentinelles `null`.

Un `enum` bien choisi rend les états impossibles explicites. Par exemple, `enum Etat { EnAttente, Connecte { id: u64 }, Ferme(Erreur) }` force le traitement de chaque cas et interdit de lire un `id` quand on est `EnAttente`. Les `Option<T>` et `Result<T, E>` sont eux-mêmes des énumérations de la bibliothèque standard : `Some`/`None` et `Ok`/`Err`.

**Pièges.** Ne mettez pas un `_ =>` fourre-tout dès le premier jet : vous perdrez l'avertissement quand une variante sera ajoutée. Préférez un `match` exhaustif et laissez le compilateur vous guider. De même, un `struct` avec un booléen `est_valide` combiné à cinq champs optionnels cache souvent un `enum` ou des newtypes validés.

### Collections, itérateurs et modules Cargo

La bibliothèque standard fournit `Vec<T>` (tableau dynamique), `String` (texte possédé UTF-8), `HashMap<K, V>` (table de hachage), `BTreeMap`, `VecDeque`, `HashSet`, etc. `Vec` et `String` séparent **longueur** (éléments utiles) et **capacité** (places réservées) : dépasser la capacité déclenche une réallocation qui recopie les éléments. `Vec::with_capacity(n)` évite des déménagements quand `n` est connu, mais réserver trop gaspille.

Les **itérateurs** sont paresseux : `iter()`, `map`, `filter`, `take`, `collect` forment une chaîne qui ne travaille qu'à la consommation. `collect()` matérialise et alloue ; `for` désucre en boucle d'itérateur. Préférer `iter()` à l'indexation manuelle est souvent plus clair et parfois plus rapide, car le compilateur élimine les vérifications de bornes inutiles.

**Modules et dépendances.** Un module regroupe code et visibilité (`pub`, `pub(crate)`) ; `mod` déclare, `use` importe. Cargo déclare les dépendances dans `[dependencies]`, avec une version et éventuellement des features. Le fichier `Cargo.lock` fige les versions résolues : versionnez-le pour un binaire, et utilisez `--locked` en CI. Ne confondez pas une dépendance de développement (`[dev-dependencies]`) avec une dépendance de production : le graphe réel se lit avec `cargo tree`, pas seulement dans le manifeste.

**Pièges.** `HashMap` n'a pas d'ordre stable ; ne basez jamais un format sérialisé ou un affichage reproductible sur son itération. Une chaîne de `clone()` dans une boucle chaude est un signal d'alerte. Et une dépendance déclarée avec `*` ou une version trop large peut casser demain : préférez une version mineure bornée et un lockfile relu.

### Erreurs, outils quotidiens et pièges de débutant

`Option<T>` exprime l'absence, `Result<T, E>` un échec récupérable. L'opérateur `?` propage l'échec en convertissant l'erreur via `From` et renvoie tôt. `unwrap()` et `expect()` sont acceptables pour un prototype ou un invariant réellement impossible ; sur une entrée externe, ils transforment une erreur attendue en panique. `panic!` sert à signaler un bug, pas une requête invalide.

**Définitions.** Le **type unité** `()` est l'absence de valeur utile. **Exhaustivité** signifie que tous les cas d'un `enum` sont traités. Le **lint** est un avertissement automatisé sur un motif suspect, fourni par `clippy`.

**Outils quotidiens.** `cargo fmt` normalise le style ; `cargo clippy -- -D warnings` traite les avertissements comme des erreurs ; `cargo test` exécute les tests unitaires, d'intégration et de documentation ; `cargo doc --open` construit la documentation ; `cargo check --message-format=short` compacte les erreurs. Prenez l'habitude de lancer `fmt`, `clippy` et `test` avant de partager du code.

**Pièges fréquents.** Modifier une variable sans `mut` ; oublier que `String` et `&str` sont deux types distincts ; croire qu'une affectation copie systématiquement (`String` est déplacé) ; indexer une `str` ; utiliser `unwrap()` sur une entrée réseau ; ignorer les avertissements de `clippy` ; confondre `==` et `PartialEq` sur les flottants (`NaN != NaN`, ne comparez pas des flottants avec `==`) ; enfin, abuser de `clone()` pour faire taire le borrow checker au lieu de repenser la propriété.

## 5. L'application

**Objectifs du chapitre**

- Installer Rust, créer un projet avec Cargo et exécuter un programme.
- Comprendre les variables, les types, les fonctions, les conditions, les boucles et les collections.
- Découvrir l'ownership, les emprunts et les slices par l'usage, avant d'entrer dans les détails du module 1.
- Écrire des structures, des énumérations et du pattern matching, et gérer les erreurs avec `Result`.
- Connaître les outils quotidiens (`cargo check`, `fmt`, `clippy`, `test`) et les pièges de débutant.

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Expliquez sans notes : Installer Rust, créer un projet avec Cargo et exécuter un programme.
2. Expliquez sans notes : Comprendre les variables, les types, les fonctions, les conditions, les boucles et les collections.
3. Expliquez sans notes : Découvrir l'ownership, les emprunts et les slices par l'usage, avant d'entrer dans les détails du module 1.
4. Expliquez sans notes : Écrire des structures, des énumérations et du pattern matching, et gérer les erreurs avec `Result`.
5. Expliquez sans notes : Connaître les outils quotidiens (`cargo check`, `fmt`, `clippy`, `test`) et les pièges de débutant.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Installer Rust, créer un projet avec Cargo et exécuter un programme.
> - Comprendre les variables, les types, les fonctions, les conditions, les boucles et les collections.
> - Découvrir l'ownership, les emprunts et les slices par l'usage, avant d'entrer dans les détails du module 1.
> - Écrire des structures, des énumérations et du pattern matching, et gérer les erreurs avec `Result`.
> - Connaître les outils quotidiens (`cargo check`, `fmt`, `clippy`, `test`) et les pièges de débutant.

**Durée** : 8 à 10 heures en tapant et modifiant les exemples. **Public** : débutant en Rust, avec une expérience de programmation dans un autre langage ou une forte motivation systèmes. **Prérequis** : savoir utiliser un terminal et éditer un fichier. Aucune connaissance préalable de Rust n'est nécessaire ; des notions de C, Go, Python ou Java facilitent la lecture de certains parallèles.

Rust est un langage compilé, sans ramasse-miettes, dont l'ambition est de garantir la sûreté mémoire et des accès concurrents sans data races à la compilation. Pour un débutant, la difficulté principale n'est pas la syntaxe : c'est le **modèle de propriété** (`ownership`) et le **borrow checker**. Ce chapitre donne les bases pour écrire et lire des programmes simples. Le module 1 reprend ensuite l'ownership en profondeur ; le module 2 les traits et les erreurs ; le module 3 la concurrence ; le module 4 l'asynchrone ; le module 5 la performance ; le module 6 `unsafe` et la FFI.

### Prérequis et vocabulaire

**Prérequis** : savoir ouvrir un terminal, se déplacer dans une arborescence et éditer un fichier ; comprendre ce qu'est une fonction, une variable, une condition et une boucle dans un autre langage. Aucune connaissance préalable de Rust n'est nécessaire, mais il faut accepter de lire les messages du compilateur avant d'exécuter le programme.

Avant de taper le premier exemple, fixez ces mots :

- **Compilation** : le code source est traduit en code machine natif par `rustc` avant l'exécution. Contrairement à Python, une erreur de type ou d'emprunt est détectée avant de lancer le binaire.
- **Crate** : unité de compilation et de distribution Cargo : un binaire (`src/main.rs`) et/ou une bibliothèque (`src/lib.rs`) avec ses dépendances déclarées dans `Cargo.toml`.
- **Cargo** : orchestrateur de projet (création, dépendances, compilation, tests, documentation). `rustc` compile un fichier ; `cargo` pilote un crate.
- **Type** : nature d'une valeur (`i32`, `bool`, `String`, `&str`, `Vec<T>`) et ensemble d'opérations valides. En Rust, le type d'une variable est fixé à la compilation ; les conversions entre types numériques doivent être explicites.
- **Mutabilité** : par défaut une variable est immuable ; `mut` autorise la réécriture. La mutabilité est une propriété déclarée dans le type, pas un détail d'implémentation.
- **Ownership (propriété)** : chaque valeur a un propriétaire unique ; quand il sort de portée, la valeur est libérée automatiquement. Une affectation ou un passage par valeur peut **déplacer** cette responsabilité.
- **Emprunt (borrow)** : référence temporaire à une valeur sans en prendre la propriété. `&T` lit ; `&mut T` modifie et est exclusif.
- **`Option<T>` / `Result<T, E>`** : types qui rendent explicites l'absence (`Some`/`None`) et l'échec récupérable (`Ok`/`Err`). Ils remplacent les exceptions et les valeurs nulles implicites.
- **Macro** : appel terminé par `!` (`println!`, `format!`, `vec!`) développé à la compilation. Ce n'est pas une fonction ordinaire : elle peut accepter un nombre variable d'arguments et vérifier le format.
- **Édition** : version de la syntaxe et des règles du langage (2015, 2018, 2021, 2024), choisie dans `Cargo.toml`. Elle ne change pas le compilateur installé, seulement le dialecte du crate.
- **Mode debug / release** : `cargo run` compile sans optimisation et active les vérifications de débordement ; `cargo build --release` optimise et désactive par défaut ces vérifications. Un programme peut donc se comporter différemment entre les deux.

**Analogie** : un crate est une **cuisine de restaurant**. `Cargo.toml` est la recette et la liste des fournisseurs ; `Cargo.lock` fige les lots exacts livrés ; le compilateur est le chef qui vérifie chaque geste avant le service ; `cargo run` sert le plat en mode dégustation (debug), `cargo build --release` en mode production optimisé. L'ownership est la règle « un seul chef responsable d'un couteau à la fois » : on peut le prêter pour lire la recette (`&`) ou le confier pour couper (`&mut`), mais pas le confier à deux personnes en même temps.

```text
src/main.rs ──▶ rustc / cargo check ──▶ types + ownership + emprunts
      │                                        │
      │                                  erreurs avant exécution
      ▼
cargo build (debug ou --release) ──▶ binaire natif ──▶ exécution
      │
      └─▶ cargo test / clippy / fmt / doc (mêmes sources, autres contrôles)
```

## R.1 Comment Rust s'exécute

Un programme Rust est compilé en code machine natif. Le compilateur `rustc` transforme le code source en binaire ; Cargo orchestre la compilation, les dépendances, les tests et la documentation. Il n'y a pas de machine virtuelle ni de ramasse-miettes à l'exécution : la mémoire est libérée de façon déterministe, notamment quand une valeur qui possède une ressource sort de portée.

Pour créer un projet :

```bash
cargo new bonjour
cd bonjour
cargo run
cargo check
cargo build --release
```

`cargo new` crée un dossier avec `Cargo.toml` et `src/main.rs`. `cargo run` compile puis exécute le binaire de développement. `cargo check` vérifie les types et les emprunts sans produire de binaire, ce qui est plus rapide pendant le développement. `cargo build --release` active les optimisations ; les temps d'exécution et les comportements de débordement d'entiers peuvent différer du mode debug.

**Lecture pas à pas des commandes.** Chaque commande observe une étape différente du même cycle :

1. `cargo new bonjour` : crée `bonjour/Cargo.toml`, `bonjour/src/main.rs` et initialise un dépôt Git par défaut. Attendu : un programme qui affiche `Hello, world!`. Piège : lancer `cargo new` dans un dossier déjà versionné peut imbriquer deux dépôts ; `--vcs none` l'évite.
2. `cd bonjour` : les commandes suivantes doivent viser ce crate. Si vous voyez `could not find Cargo.toml`, vous n'êtes pas à la racine du projet.
3. `cargo run` : compile en debug puis exécute `target/debug/bonjour`. Attendu : `Hello, world!`. Le premier build télécharge les dépendances éventuelles et crée `target/` ; ne le versionnez pas.
4. `cargo check` : refait l'analyse de types sans écrire de binaire ; plus rapide après une petite modification. Il ne remplace pas un test à l'exécution : un programme peut compiler et paniquer sur ses données.
5. `cargo build --release` : produit `target/release/bonjour`. Attendu : un binaire optimisé. Piège : les débordements d'entiers n'y sont plus détectés par défaut ; testez les cas limites en debug ou avec `checked_*`.

**Déboguer** : lisez toujours le premier message `error[E....]` et sa ligne ; les erreurs suivantes sont souvent des conséquences. `cargo check --message-format=short` donne une vue compacte, et `cargo clippy` signale des motifs suspects avant l'exécution.

Le fichier `src/main.rs` minimal ressemble à ceci :

```rust
fn main() {
    let message = "Bonjour, Rust";
    println!("{message}");
    println!("{}", 2 + 3);
}
```

`fn main()` est le point d'entrée. `println!` est une **macro**, reconnaissable au `!` ; elle vérifie le format à la compilation et ajoute une nouvelle ligne. Une expression sans point-virgule est renvoyée comme valeur de la fonction ou du bloc ; un point-virgule transforme l'expression en instruction et produit `()`. Cette distinction devient importante dès qu'une fonction retourne une valeur.

Les éditions de Rust (2015, 2018, 2021, 2024) définissent des changements de syntaxe et de sémantique. Un projet Cargo déclare son édition dans `Cargo.toml` ; les exemples de ce chapitre restent compatibles avec les éditions récentes. Les messages du compilateur sont particulièrement détaillés : lisez-les en entier, ils indiquent souvent la cause et la correction. Une erreur de borrow checker n'est pas un bug du compilateur, mais une information sur la propriété des valeurs.

## R.2 Variables, types et mutabilité

Par défaut, une variable Rust est **immuable**. Pour la modifier, il faut écrire `mut`. Rust autorise aussi le **shadowing** : redéclarer une variable avec le même nom crée une nouvelle variable qui masque la précédente. Cela permet de transformer une valeur tout en gardant un nom lisible.

```rust
fn main() {
    let x = 10;
    let mut y = 20;
    y += 5;

    let x = x + 1;
    let flottant: f64 = 3.14;
    let actif: bool = true;
    let lettre: char = 'A';

    println!("{x} {y} {flottant} {actif} {lettre}");
    println!("{} {} {} {}", 7 / 2, 7 % 2, 2_i64.pow(10), 1_000_000);
}
```

**Lecture pas à pas du bloc.** Lisez chaque ligne comme une déclaration de contrat :

1. `let x = 10;` : type `i32` inféré, variable immuable. Toute réaffectation `x = 11;` sera refusée (`cannot assign twice to immutable variable`).
2. `let mut y = 20; y += 5;` : `mut` autorise la mutation ; `y` vaut `25`. Le type reste `i32`.
3. `let x = x + 1;` : ce n'est pas une mutation de l'ancien `x` mais un **shadowing** : un nouveau `x` de type `i32` masque le précédent. L'ancien n'est plus accessible par ce nom ; le compilateur peut réutiliser son emplacement.
4. `let flottant: f64 = 3.14;` : annotation explicite ; contrairement à Python, `3.14` n'est pas un `float` à précision arbitraire, c'est un `f64` IEEE-754. `let actif: bool = true;` et `let lettre: char = 'A';` montrent que `char` est un scalaire Unicode, pas une chaîne d'un octet.
5. `println!("{x} {y} {flottant} {actif} {lettre}");` : formatage par capture de variables, vérifié à la compilation. Attendu : `11 25 3.14 true A`.
6. `7 / 2` vaut `3` (division entière), `7 % 2` vaut `1`, `2_i64.pow(10)` vaut `1024` et `1_000_000` utilise `_` comme séparateur lisible. Piège : `7 / 2.0` ne compile pas sans conversion explicite (`7 as f64 / 2.0`) ; Rust n'a pas de promotion numérique implicite.

> **Erreur de débutant** : écrire `let x: u8 = 300;` ou convertir avec `as` sans vérifier la plage. `u8` ne peut contenir que `0..=255` ; le littéral est refusé à la compilation, mais `300_i32 as u8` tronque silencieusement à `44`. Pour les entrées externes, préférez `u8::try_from(valeur)` et traitez l'erreur.

Les types entiers courants sont `i8`, `i16`, `i32`, `i64`, `i128`, `isize` (signés) et `u8`, `u16`, `u32`, `u64`, `u128`, `usize` (non signés). `usize` sert aux indices et aux tailles de collections ; `isize` sert aux différences d'indices. Le type par défaut d'un entier littéral est `i32`. `f32` et `f64` sont les flottants, `bool` vaut `true` ou `false`, `char` est un scalaire Unicode (pas un octet). Les chaînes sont traitées plus loin : `&str` est une vue empruntée sur des UTF-8, `String` est une chaîne possédée et extensible.

En mode debug, un débordement d'entier provoque une panique ; en mode release, il peut envelopper la valeur par défaut. Pour un calcul où le débordement est possible et doit être traité, utilisez `checked_add`, `checked_mul`, `saturating_*` ou `wrapping_*` et explicitez le comportement attendu. Convertissez les types avec `as` avec prudence : `as` tronque ou change le signe sans vérifier la plage. Pour un contrôle strict, utilisez `TryFrom` ou `try_into()`.

Les tuples regroupent des valeurs de types différents ; les tableaux ont une taille fixe connue à la compilation.

```rust
fn main() {
    let point: (i32, i32) = (3, 4);
    println!("{} {}", point.0, point.1);

    let nombres: [i32; 3] = [1, 2, 3];
    println!("{} {}", nombres.len(), nombres[0]);

    let (x, y) = point;
    println!("{x} {y}");
}
```

L'accès à un tableau par index est vérifié à l'exécution : `nombres[10]` panique. Si l'index vient de l'extérieur, utilisez `nombres.get(10)`, qui renvoie `Option<&i32>`, puis traitez le cas absent.

## R.3 Fonctions, conditions et boucles

Une fonction déclare ses types de paramètres et son type de retour. La dernière expression sans point-virgule est la valeur de retour ; `return` reste possible pour un retour anticipé. Les blocs `if`, `loop`, `while` et `for` sont des expressions : ils peuvent produire une valeur.

```rust
fn prix_ttc(prix_ht: f64, tva: f64) -> f64 {
    (prix_ht * (1.0 + tva) * 100.0).round() / 100.0
}

fn main() {
    let montant = prix_ttc(100.0, 0.20);
    println!("{montant}");

    let statut = if montant > 100.0 { "grand" } else { "petit" };
    println!("{statut}");

    for i in 1..=3 {
        println!("tour {i}");
    }

    let mut n = 0;
    while n < 3 {
        n += 1;
    }

    let valeur = loop {
        n += 1;
        if n == 6 {
            break n * 2;
        }
    };
    println!("{n} {valeur}");
}
```

`1..=3` est une plage inclusive (1, 2, 3) ; `1..3` est exclusive (1, 2). `loop` est une boucle infinie qui peut renvoyer une valeur via `break valeur`. `if` est une expression, mais les deux branches doivent avoir le même type. Rust n'a pas de conversion implicite entre `i32` et `i64` ou entre `f32` et `f64` : écrivez `x as i64` quand vous avez vérifié que la conversion est sûre, ou utilisez `i64::from(x)` pour les conversions infaillibles.

Les fonctions courtes et explicites sont la norme. Une fonction qui ne fait pas d'effet de bord et renvoie une valeur est plus facile à tester. Les paramètres sont immuables par défaut ; pour modifier une valeur appartenant à l'appelant, il faut prendre un emprunt mutable explicite (`&mut T`), ce que nous voyons dans la section suivante.

## R.4 Ownership et emprunts : premier contact

Chaque valeur a un **propriétaire** unique. Quand le propriétaire sort de portée, la valeur est libérée. Une affectation déplace (`move`) la propriété pour les types qui possèdent une ressource, comme `String` ou `Vec` ; les types simples comme les entiers, les booléens ou les chars sont `Copy` et sont copiés bit à bit. Pour prêter une valeur sans transférer la propriété, on utilise une **référence** : `&T` pour lire, `&mut T` pour modifier.

```rust
fn main() {
    let s1 = String::from("bonjour");
    let s2 = s1;
    // println!("{s1}"); // erreur : s1 a été déplacé dans s2
    println!("{s2}");

    let entier = 10;
    let copie = entier;
    println!("{entier} {copie}");

    let mut texte = String::from("bonjour");
    let longueur = calculer_longueur(&texte);
    ajouter_suffixe(&mut texte);
    println!("{longueur} {texte}");
}

fn calculer_longueur(s: &str) -> usize {
    s.len()
}

fn ajouter_suffixe(s: &mut String) {
    s.push_str(" !");
}
```

Points à retenir dès maintenant :

- Un `String` déplacé ne peut plus être utilisé par l'ancien propriétaire. Le compilateur signale l'erreur `borrow of moved value`.
- `clone()` duplique explicitement une valeur possédée. Il ne faut pas l'appeler par réflexe pour faire taire le borrow checker : cela coûte une allocation et peut masquer un problème de conception.
- On peut avoir **soit plusieurs emprunts partagés `&T`, soit un seul emprunt mutable `&mut T`** à un instant donné, jamais les deux simultanément. Cette règle élimine les data races à la compilation.
- Une fonction qui accepte `&str` est plus générale qu'une fonction qui accepte `&String` : elle accepte les littéraux, les slices et les `String` par deref coercion.
- Une référence ne doit jamais survivre à la valeur qu'elle emprunte. Le compilateur vérifie cette durée de vie ; les annotations `'a` explicites, vues au module 1, servent à exprimer les relations entre plusieurs références.

Le borrow checker peut sembler strict au début. Lisez le message : il indique souvent où a lieu le premier emprunt, où le second entre en conflit, et pourquoi la valeur est déplacée. Beaucoup d'erreurs se corrigent en réduisant la portée d'un emprunt, en restructurant les données ou en séparant lecture et écriture. Le module 1 traite les slices, les structs emprunteuses, les lifetimes et les choix de conception.

## R.5 Structures, énumérations et pattern matching

Une `struct` regroupe des champs nommés. Un bloc `impl` ajoute des méthodes et des fonctions associées. Une `enum` énumère des variantes, éventuellement porteuses de données ; combinée à `match`, elle permet de rendre les états impossibles explicites et de traiter chaque cas. `Option<T>` et `Result<T, E>` sont des énumérations de la bibliothèque standard.

```rust
#[derive(Debug, Clone, PartialEq)]
struct Commande {
    id: String,
    total_cents: u32,
}

impl Commande {
    fn new(id: &str, total_cents: u32) -> Self {
        Self {
            id: id.to_string(),
            total_cents,
        }
    }

    fn total_eur(&self) -> f64 {
        self.total_cents as f64 / 100.0
    }
}

#[derive(Debug)]
enum Statut {
    EnAttente,
    Payee,
    Refusee(String),
}

fn main() {
    let commande = Commande::new("cmd-1", 1290);
    println!("{} {:.2} {:?}", commande.id, commande.total_eur(), commande);

    let statuts = [
        Statut::EnAttente,
        Statut::Payee,
        Statut::Refusee(String::from("solde insuffisant")),
    ];
    for statut in statuts {
        match statut {
            Statut::EnAttente => println!("en attente"),
            Statut::Payee => println!("payée"),
            Statut::Refusee(raison) => println!("refusée : {raison}"),
        }
    }

    let nombre: Option<i32> = Some(42);
    if let Some(valeur) = nombre {
        println!("{valeur}");
    }
    let absent: Option<i32> = None;
    println!("{}", absent.unwrap_or(0));
}
```

`#[derive(Debug)]` génère l'affichage de débogage utilisé par `{:?}` ; `Clone` permet `.clone()`, `PartialEq` permet `==`. Les dérivations ne sont pas magiques : `Clone` sur une structure coûte ce que coûtent ses champs, et une égalité doit avoir du sens pour le type.

`match` doit être **exhaustif** : chaque variante possible doit être couverte, ou un cas générique `_` doit exister. C'est une protection, pas une contrainte agaçante : quand vous ajoutez une variante à une énumération, le compilateur vous montre tous les `match` à mettre à jour. `if let` est un raccourci pour un seul cas, `let...else` (Rust 1.65+) permet de sortir tôt si un motif ne correspond pas.

## R.6 Collections et itérateurs

Les collections principales sont `Vec<T>` (tableau dynamique), `String` (texte UTF-8 possédé), `HashMap<K, V>` (table de hachage), `BTreeMap<K, V>` (ordre trié), `HashSet<T>` et `BTreeSet<T>`. Elles possèdent leurs éléments ; pour les parcourir sans les consommer, utilisez `.iter()` ou `&collection`.

```rust
use std::collections::HashMap;

fn main() {
    let mut panier: Vec<String> = vec![String::from("pomme"), String::from("banane")];
    panier.push(String::from("pomme"));

    for (index, fruit) in panier.iter().enumerate() {
        println!("{index}: {fruit}");
    }

    let mut stock: HashMap<String, u32> = HashMap::new();
    for fruit in &panier {
        *stock.entry(fruit.clone()).or_insert(0) += 1;
    }

    let mut paires: Vec<(String, u32)> = stock.into_iter().collect();
    paires.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(&b.0)));
    println!("{paires:?}");

    let nombres = vec![1, 2, 3, 4, 5];
    let carres: Vec<i32> = nombres
        .iter()
        .copied()
        .filter(|n| n % 2 == 1)
        .map(|n| n * n)
        .collect();
    let somme: i32 = nombres.iter().sum();
    println!("{carres:?} {somme}");
}
```

Les itérateurs sont **paresseux** : `map`, `filter` et `take` ne font rien tant qu'un consommateur (`collect`, `sum`, `for`, `count`, `find`, etc.) ne les parcourt pas. Cela permet des chaînes lisibles et souvent optimisées par le compilateur, mais il faut savoir quand une allocation est créée : `collect()` matérialise une collection, `sum()` réduit à une valeur.

Attention à la propriété dans les boucles : `for element in collection` consomme la collection (elle ne sera plus utilisable après), `for element in &collection` emprunte chaque élément (`&T`), `for element in &mut collection` permet de modifier les éléments (`&mut T`). Pour un `Vec` de types `Copy`, préférez `.iter().copied()` quand vous voulez des valeurs, ou `.iter()` si vous voulez seulement lire. Pour un `String`, l'indexation par octet n'est pas autorisée comme en C : une chaîne UTF-8 n'est pas une séquence d'octets indexable sans risque. Utilisez `.chars()`, `.bytes()`, `.as_str()` ou des slices de chaînes avec précaution ; le module 1 détaille les slices et les frontières UTF-8.

## R.7 Modules, Cargo et dépendances

Un projet Cargo est un **crate**. Le fichier `src/main.rs` est la racine d'un binaire ; `src/lib.rs` est la racine d'une bibliothèque. Les modules organisent le code à l'intérieur d'un crate avec `mod`, et la visibilité est privée par défaut ; `pub` expose un élément à l'extérieur du module.

```rust
mod calcul {
    pub fn tva(montant: f64, taux: f64) -> f64 {
        (montant * (1.0 + taux) * 100.0).round() / 100.0
    }
}

fn main() {
    println!("{}", calcul::tva(100.0, 0.20));
}
```

Pour un module dans un fichier séparé, créez `src/calcul.rs` et déclarez `mod calcul;` dans `src/main.rs` ou `src/lib.rs`. Les chemins `crate::`, `super::` et `self::` permettent de référencer les modules ; `use` importe des noms pour alléger l'écriture. Évitez `use crate::*` : les imports explicites rendent les dépendances visibles.

`Cargo.toml` décrit le crate, son édition et ses dépendances. Exemple minimal :

```toml
[package]
name = "mon_projet"
version = "0.1.0"
edition = "2021"

[dependencies]
serde = { version = "1", features = ["derive"] }
```

`Cargo.lock` fige les versions exactes résolues pour un binaire ou une application. Il doit être versionné pour une application ; pour une bibliothèque, la convention est de ne pas le versionner ou de le laisser à la discrétion de l'utilisateur selon l'écosystème. Les dépendances ne sont pas gratuites : abordez-les avec les mêmes questions que dans les autres langages (mainteneur, licence, surface d'attaque, poids de compilation, alternatives). Le module 7 détaille `cargo audit`, `cargo deny`, le fuzzing et la supply chain.

## R.8 Gestion des erreurs : `Option` et `Result`

Rust distingue les erreurs **attendues**, modélisées par `Result<T, E>`, des bugs ou des états impossibles, qui peuvent provoquer une panique. `Option<T>` représente une valeur peut-être absente ; `Result<T, E>` représente un succès `Ok(T)` ou un échec `Err(E)`. L'opérateur `?` propage l'erreur à l'appelant sans écrire de `match` répétitif.

```rust
#[derive(Debug)]
enum ErreurCommande {
    IdentifiantVide,
    MontantInvalide,
}

fn valider(id: &str, texte: &str) -> Result<i64, ErreurCommande> {
    if id.trim().is_empty() {
        return Err(ErreurCommande::IdentifiantVide);
    }
    let montant: i64 = texte
        .trim()
        .parse()
        .map_err(|_| ErreurCommande::MontantInvalide)?;
    if montant < 0 {
        return Err(ErreurCommande::MontantInvalide);
    }
    Ok(montant)
}

fn main() {
    for (id, texte) in [("cmd-1", "1290"), ("", "500"), ("cmd-2", "abc"), ("cmd-3", "-10")] {
        match valider(id, texte) {
            Ok(montant) => println!("{id}: {montant}"),
            Err(ErreurCommande::IdentifiantVide) => println!("{id}: identifiant vide"),
            Err(ErreurCommande::MontantInvalide) => println!("{id}: montant invalide"),
        }
    }
}
```

`parse()` renvoie un `Result<i64, ParseIntError>` ; `map_err` transforme l'erreur de la bibliothèque en erreur métier, puis `?` la propage. Dans un vrai projet, vous implémenteriez `std::fmt::Display` et `std::error::Error` pour votre type d'erreur, ou utiliseriez une bibliothèque comme `thiserror` pour les bibliothèques et `anyhow` pour les applications. Le module 2 traite les erreurs typées, les conversions `From`, les erreurs de bibliothèque et les frontières d'API.

À l'inverse, `unwrap()`, `expect()` et l'indexation directe paniquent en cas d'absence ou de dépassement. Ils sont acceptables dans un test, un prototype ou un cas où l'invariant est réellement garanti par le code environnant. En production, préférez `unwrap_or`, `unwrap_or_else`, `match`, `if let`, `?` ou une erreur explicite. Une panique dans un thread peut être isolée, mais dans le thread principal elle termine le processus : traitez les entrées externes sans paniquer.

## R.9 Outils quotidiens

```bash
cargo check
cargo fmt
cargo clippy --all-targets --all-features
cargo test
cargo doc --open
```

`cargo check` détecte les erreurs de types et d'emprunts sans générer de binaire. `cargo fmt` applique le format standard ; `cargo clippy` propose des corrections et des simplifications, avec des faux positifs possibles à évaluer. `cargo test` exécute les tests unitaires et d'intégration. Un test unitaire vit souvent dans le même fichier :

```rust
fn prix_ttc(prix_ht: f64, tva: f64) -> f64 {
    (prix_ht * (1.0 + tva) * 100.0).round() / 100.0
}

fn main() {
    println!("{}", prix_ttc(100.0, 0.20));
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn calcule_la_tva() {
        assert_eq!(prix_ttc(100.0, 0.20), 120.0);
        assert_eq!(prix_ttc(10.0, 0.055), 10.55);
    }
}
```

`#[cfg(test)]` compile le module seulement pendant les tests ; `#[test]` marque une fonction de test. Pour tester un résultat qui peut être `Err`, utilisez `assert!(resultat.is_err())` ou `match`. Le module 7 montre les tests de propriétés, le fuzzing et Miri pour le code `unsafe`.

## R.10 Pièges fréquents et bonnes habitudes

- **Déplacer sans le vouloir.** `let b = a;` déplace un `String` ou un `Vec`. Utilisez `&a` pour prêter, ou `a.clone()` seulement si une copie possédée est réellement nécessaire.
- **Cloner pour faire taire le borrow checker.** Un `.clone()` dans une boucle chaude peut transformer une opération gratuite en allocation. Comprenez d'abord quel emprunt est en conflit.
- **`String` contre `&str`.** Une fonction qui lit une chaîne doit généralement prendre `&str` ; une structure qui possède son texte utilise `String`. Ne stockez pas de `&str` dans une structure sans comprendre les lifetimes.
- **Indexer une chaîne.** Les indices de `String` sont des octets et peuvent couper un caractère UTF-8. Utilisez `.chars()`, `.bytes()` ou des méthode de découpage adaptées.
- **`unwrap()` dans un chemin utilisateur.** Une entrée JSON, un fichier absent ou une variable d'environnement manquante ne doit pas paniquer. Retournez un `Result` ou traitez explicitement l'absence.
- **Débordement d'entier.** En debug, il panique ; en release, il peut envelopper. Utilisez `checked_*` ou `saturating_*` pour les calculs financiers, les tailles et les index.
- **Conversions `as`.** `as` tronque, change le signe ou perd de la précision sans avertir. Préférez `try_into()` quand la conversion peut échouer.
- **Boucles et propriété.** `for x in collection` consomme la collection ; `&collection` emprunte. Si vous modifiez une collection en la parcourant, le borrow checker vous arrêtera : construisez une nouvelle collection ou utilisez un index de manière contrôlée.
- **Enum non exhaustive.** `match` doit couvrir toutes les variantes. N'ajoutez pas `_ => ...` trop tôt : cela masque les cas oubliés quand l'énumération évolue.
- **`unsafe` pour contourner une difficulté.** Les bases ne nécessitent jamais `unsafe`. Le module 6 explique les invariants et les outils de vérification ; n'utilisez pas `unsafe` pour éviter de comprendre le borrow checker.
- **Ignorer les avertissements.** Un avertissement de type, de variable inutilisée ou de `clippy` révèle souvent un bug. Gardez la compilation propre.
- **Oublier `cargo check` pendant l'édition.** Un retour rapide du compilateur vaut mieux qu'une longue session de corrections à la fin.

## R.11 Exercices guidés

### Exercice 1 : Prix TTC et conversion

Écrivez une fonction `prix_ttc(prix_ht: f64, tva: f64) -> f64` qui arrondit au centime. Écrivez ensuite `lire_montant(texte: &str) -> Result<f64, String>` qui accepte un nombre positif ou nul et renvoie une erreur lisible sinon. Affichez le prix TTC pour plusieurs entrées, y compris une entrée invalide.

### Exercice 2 : Commande et statut

Définissez une structure `Commande` avec `id: String`, `client: String` et `total_cents: u32`, ainsi qu'une énumération `Statut` avec `EnAttente`, `Payee` et `Refusee(String)`. Écrivez une fonction `afficher_statut(statut: &Statut)` qui utilise `match` et affiche une phrase pour chaque variante. Testez les trois variantes.

### Exercice 3 : Compter les mots

Écrivez `compter_mots(texte: &str) -> Vec<(String, usize)>` qui compte les mots en minuscules, sans ponctuation simple, puis renvoie les paires triées par fréquence décroissante et ordre alphabétique. Testez avec `"Bonjour, le monde ! Le monde est grand."`.

### Exercice 4 : Validation avec `Result`

Définissez une fonction `valider_commande(id: &str, montant_cents: i64) -> Result<(), String>` qui refuse un identifiant vide ou un montant négatif. Utilisez `?` dans une fonction `traiter(id: &str, montant: &str) -> Result<i64, String>` qui parse puis valide le montant. Testez un cas valide, un identifiant vide et un montant invalide.

## R.12 Corrigés des exercices

### Corrigé 1 : Prix TTC et conversion

```rust
fn prix_ttc(prix_ht: f64, tva: f64) -> f64 {
    (prix_ht * (1.0 + tva) * 100.0).round() / 100.0
}

fn lire_montant(texte: &str) -> Result<f64, String> {
    let valeur: f64 = texte
        .trim()
        .parse()
        .map_err(|_| format!("montant invalide : {texte:?}"))?;
    if !valeur.is_finite() || valeur < 0.0 {
        return Err(format!("montant hors limites : {valeur}"));
    }
    Ok(valeur)
}

fn main() {
    for texte in ["100", "0", "-5", "abc", "NaN"] {
        match lire_montant(texte) {
            Ok(montant) => println!("{texte} -> {}", prix_ttc(montant, 0.20)),
            Err(erreur) => println!("{texte} -> {erreur}"),
        }
    }
}
```

- `parse()` échoue sur `"abc"` ; `map_err` ajoute le contexte sans perdre l'information d'origine dans le message.
- `is_finite()` écarte `NaN` et l'infini ; `NaN` n'est pas inférieur à zéro, donc sans ce test il passerait la validation.
- Le calcul en `f64` est acceptable ici pour un exercice d'affichage ; pour de la facturation réelle, travaillez en centimes entiers ou avec une bibliothèque décimale.

### Corrigé 2 : Commande et statut

```rust
#[derive(Debug)]
struct Commande {
    id: String,
    client: String,
    total_cents: u32,
}

#[derive(Debug)]
enum Statut {
    EnAttente,
    Payee,
    Refusee(String),
}

fn afficher_statut(statut: &Statut) {
    match statut {
        Statut::EnAttente => println!("en attente de paiement"),
        Statut::Payee => println!("payée"),
        Statut::Refusee(raison) => println!("refusée : {raison}"),
    }
}

fn main() {
    let commande = Commande {
        id: String::from("cmd-1"),
        client: String::from("alice"),
        total_cents: 1290,
    };
    println!("{:?}", commande);

    afficher_statut(&Statut::EnAttente);
    afficher_statut(&Statut::Payee);
    afficher_statut(&Statut::Refusee(String::from("solde insuffisant")));
}
```

- `afficher_statut` prend `&Statut` : elle n'a pas besoin de consommer le statut.
- Le motif `Statut::Refusee(raison)` lie la chaîne contenue dans la variante ; on peut la lire sans la cloner.
- `match` est exhaustif : ajouter une variante au `enum` produira une erreur de compilation ici, ce qui force la mise à jour.

### Corrigé 3 : Compter les mots

```rust
use std::collections::HashMap;

fn compter_mots(texte: &str) -> Vec<(String, usize)> {
    let mut compteur: HashMap<String, usize> = HashMap::new();
    for mot in texte.split_whitespace() {
        let mot = mot
            .trim_matches(|c: char| !c.is_alphanumeric())
            .to_lowercase();
        if !mot.is_empty() {
            *compteur.entry(mot).or_insert(0) += 1;
        }
    }
    let mut resultat: Vec<(String, usize)> = compteur.into_iter().collect();
    resultat.sort_by(|a, b| b.1.cmp(&a.1).then(a.0.cmp(&b.0)));
    resultat
}

fn main() {
    let resultat = compter_mots("Bonjour, le monde ! Le monde est grand.");
    assert_eq!(
        resultat,
        vec![
            (String::from("le"), 2),
            (String::from("monde"), 2),
            (String::from("bonjour"), 1),
            (String::from("est"), 1),
            (String::from("grand"), 1),
        ]
    );
    println!("{resultat:?}");
}
```

- `split_whitespace` sépare sur les espaces et les retours à la ligne, puis `trim_matches` enlève la ponctuation aux extrémités. Pour une tokenisation Unicode complète, il faudrait traiter les apostrophes et les traits d'union selon le besoin.
- `entry(...).or_insert(0)` évite un double accès au dictionnaire.
- Le tri utilise une comparaison en deux temps : fréquence décroissante, puis mot croissant. `sort_by` prend une fermeture qui compare deux références.

### Corrigé 4 : Validation avec `Result`

```rust
fn valider_commande(id: &str, montant_cents: i64) -> Result<(), String> {
    if id.trim().is_empty() {
        return Err(String::from("identifiant vide"));
    }
    if montant_cents < 0 {
        return Err(format!("montant négatif : {montant_cents}"));
    }
    Ok(())
}

fn traiter(id: &str, montant: &str) -> Result<i64, String> {
    let valeur: i64 = montant
        .trim()
        .parse()
        .map_err(|_| format!("montant invalide : {montant:?}"))?;
    valider_commande(id, valeur)?;
    Ok(valeur)
}

fn main() {
    assert_eq!(traiter("cmd-1", "1290"), Ok(1290));
    assert!(traiter("", "500").is_err());
    assert!(traiter("cmd-2", "abc").is_err());
    assert!(traiter("cmd-3", "-10").is_err());
    println!("validations ok");
}
```

- `?` propage l'erreur de `parse` puis celle de `valider_commande` sans `match` imbriqué.
- Le message d'erreur est applicable à un humain ; dans une API, vous utiliseriez plutôt une erreur typée avec un code stable et un message séparé.
- Les tests couvrent un cas valide et trois cas d'échec ; ajoutez des bornes (montant nul, espaces, identifiant composé d'espaces) pour verrouiller le comportement.

## R.13 Où continuer

Vous savez maintenant créer un projet Cargo, écrire des fonctions, manipuler les types et collections de base, structurer des données avec `struct` et `enum`, traiter les cas avec `match` et gérer les erreurs avec `Result`. Vous avez aussi rencontré l'ownership, les emprunts et les slices, qui sont le cœur de Rust.

Le module 1 approfondit l'ownership, le borrowing, les lifetimes et les slices, avec un TP de parseur de tokens sans copie. Le module 2 traite les traits, la généricité et les erreurs typées ; le module 3 la concurrence ; le module 4 l'asynchrone ; le module 5 la performance et les allocations ; le module 6 `unsafe`, `Pin` et la FFI ; le module 7 la sécurité de la chaîne d'outils ; le module 8 l'architecture d'un projet réel.

Si vous débutez, pratiquez les exercices avant de passer au module 1 : la syntaxe doit devenir fluide pour que votre attention se porte sur la propriété et les invariants. Si vous venez de C ou de Go, méfiez-vous des réflexes de copie implicite et de libération manuelle : en Rust, le compilateur vérifie la durée de vie des emprunts, mais il ne devine pas votre intention. Écrivez des fonctions courtes, laissez les messages du compilateur vous guider et testez chaque petite étape.

> **À retenir**
>
> - Les variables sont immuables par défaut ; `mut` rend la mutation explicite, et le shadowing remplace une valeur par une nouvelle variable.
> - Une valeur a un propriétaire unique ; une affectation déplace les types possédés, tandis que les types `Copy` sont copiés.
> - Les emprunts suivent la règle « plusieurs lecteurs ou un seul écrivain » ; le compilateur vérifie qu'une référence ne survit pas à sa donnée.
> - `struct`, `enum`, `match` et `Result` permettent de modéliser les états et les erreurs de façon exhaustive.
> - `cargo check`, `fmt`, `clippy` et `test` font partie de la boucle de développement normale.
> - Ne clonez pas et n'utilisez pas `unsafe` pour contourner le borrow checker : comprenez d'abord ce qu'il vous signale.
<!-- DETAIL:FIN -->
