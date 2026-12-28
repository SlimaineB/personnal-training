# Avant-propos — mode d'emploi

Ce cours s'adresse aux **ingénieurs C/C++, Go, systèmes, backend, performance et sécurité** qui veulent écrire du Rust de niveau production : comprendre l'ownership sans réciter des règles, concevoir des abstractions réellement sans surcoût, maîtriser la concurrence et l'async, utiliser `unsafe` et la FFI avec méthode, et sécuriser la chaîne d'outils.

Si vous découvrez Rust, commencez par le chapitre **Les bases de Rust — premiers pas** placé juste après cet avant-propos : il couvre Cargo, les variables et types, les fonctions, les boucles, les collections, les structures et énumérations, le pattern matching, les erreurs avec `Result`, un premier contact avec l'ownership et des exercices corrigés. Vous pouvez ensuite attaquer le module 1 sans prérequis de syntaxe implicite. Si vous connaissez déjà un langage systèmes, lisez ce chapitre en diagonale pour repérer les différences de propriété, de mutabilité et de conversions, puis enchaînez sur le module 1.

Le fil rouge : **la sûreté mémoire et la concurrence sont des propriétés du code, pas des espoirs d'exécution**. Le compilateur Rust les vérifie à la compilation ; là où il faut passer outre (`unsafe`, FFI, `Pin`, `Send`/`Sync` manuels), vous devez savoir exactement quels invariants sont en jeu et comment les tester.

> **Avertissement**
> Les exemples `unsafe`, FFI, `mmap`, `io_uring`, code réseau ou cryptographique doivent être testés et audités dans votre contexte. Ne copiez pas du `unsafe` sans comprendre ses invariants, ne désactivez pas les vérifications (Miri, Clippy, tests) pour gagner du temps, et n'utilisez pas de crypto « maison ». Les versions de Rust, de crates et de noyaux évoluent : vérifiez la documentation et les notes de sécurité.

**Durée** : environ 34 heures de contenu structuré, TP inclus (4 à 5 jours selon le rythme), plus 8 à 10 heures pour les préliminaires si vous débutez, plus 1 h 30 d'examen. **Niveau** : débutant à avancé. **Prérequis** : aucune connaissance préalable de Rust si vous suivez le chapitre « Les bases de Rust » ; une expérience de programmation dans un autre langage (C, Go, Python, Java...) et des notions de mémoire et de concurrence facilitent la suite. Linux et la ligne de commande sont utiles pour les TP.

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **Préliminaires — Les bases de Rust** | Cargo, variables et types, fonctions, contrôle de flux, ownership et emprunts (premier contact), structs, enums, pattern matching, collections, modules, `Result`, outils et exercices corrigés | Exercices guidés et corrigés |
| **1 — Ownership, borrowing, lifetimes** | Move, Copy, borrow checker, slices, lifetimes explicites, structs emprunteuses, choix de design | TP 1 : parseur de tokens emprunteur sans copie |
| **2 — Traits, généricité et erreurs** | Monomorphisation, dispatch statique/dynamique, traits associés, `Result`/`Option`, erreurs, `From`/`thiserror`/`anyhow`, API | TP 2 : machine à états et CLI typée |
| **3 — Concurrence** | Threads, `Send`/`Sync`, canaux, `Mutex`/`RwLock`, atomics, scoped threads, Rayon, contention | TP 3 : pool de workers et files bornées |
| **4 — Async et I/O** | `Future`, `async`/`await`, runtime, Tokio, cancellation, timers, backpressure, `select!`, tâches bloquantes | TP 4 : serveur TCP avec limites et annulation |
| **5 — Mémoire, performance et systèmes** | Layout, `Vec`/`String`, `Cow`, allocations, itérateurs, zéro-copie, benchmark, profiling, `no_std` | TP 5 : microbenchmark et réduction d'allocations |
| **6 — Unsafe, FFI, Pin et interopérabilité** | Invariants `unsafe`, raw pointers, `Pin`, `ManuallyDrop`, ABI C, bindgen, callbacks, erreurs, Miri/sanitizers | — |
| **7 — Sécurité et chaîne d'outils** | Cargo, audit des dépendances, `cargo-deny`, fuzzing, crypto, secrets, sandbox, CI, supply chain | — |
| **8 — Concevoir un projet Rust réel** | Architecture, parsing zéro-copie, réseau, erreurs/observabilité, tests, revue de code, déploiement | TP 6 : audit complet d'un projet Rust |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie (C) et un formulaire d'aide-mémoire (D).

## Les principes directeurs

1. **L'ownership est une conception, pas un obstacle.** Choisir qui possède quoi, pour combien de temps, détermine l'API, la performance et la sûreté. Les conflits du borrow checker révèlent souvent un problème de conception.
2. **Les abstractions doivent se mesurer.** « Zéro coût » signifie que vous ne payez pas ce que vous n'utilisez pas, pas que tout est gratuit. Itérateurs, génériques et traits s'optimisent, mais vérifiez l'assembleur et les benchmarks.
3. **La concurrence se conçoit par la propriété et le passage de messages.** Préférez les canaux, les données immuables et les types qui expriment les invariants ; les verrous et les atomiques sont des outils, pas un modèle.
4. **`unsafe` est un contrat.** Chaque bloc `unsafe` doit être entouré d'un commentaire de sécurité, d'une justification des invariants et de tests (Miri, sanitizers, fuzzing).
5. **Les erreurs font partie de l'API.** Distinguez les erreurs attendues (retournées, typées) des bugs (panique), et ne perdez jamais le contexte à la frontière d'un service.
6. **La sécurité est une chaîne.** Le code est sûr, mais les dépendances, la CI, les secrets, le build et le déploiement peuvent être attaqués ; auditez la chaîne complète.
7. **Mesurez avant d'optimiser.** Profilage, benchmarks reproductibles, allocations, latence de queue ; et documentez les choix.

# Les bases de Rust — premiers pas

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

### Exercice 1 — Prix TTC et conversion

Écrivez une fonction `prix_ttc(prix_ht: f64, tva: f64) -> f64` qui arrondit au centime. Écrivez ensuite `lire_montant(texte: &str) -> Result<f64, String>` qui accepte un nombre positif ou nul et renvoie une erreur lisible sinon. Affichez le prix TTC pour plusieurs entrées, y compris une entrée invalide.

### Exercice 2 — Commande et statut

Définissez une structure `Commande` avec `id: String`, `client: String` et `total_cents: u32`, ainsi qu'une énumération `Statut` avec `EnAttente`, `Payee` et `Refusee(String)`. Écrivez une fonction `afficher_statut(statut: &Statut)` qui utilise `match` et affiche une phrase pour chaque variante. Testez les trois variantes.

### Exercice 3 — Compter les mots

Écrivez `compter_mots(texte: &str) -> Vec<(String, usize)>` qui compte les mots en minuscules, sans ponctuation simple, puis renvoie les paires triées par fréquence décroissante et ordre alphabétique. Testez avec `"Bonjour, le monde ! Le monde est grand."`.

### Exercice 4 — Validation avec `Result`

Définissez une fonction `valider_commande(id: &str, montant_cents: i64) -> Result<(), String>` qui refuse un identifiant vide ou un montant négatif. Utilisez `?` dans une fonction `traiter(id: &str, montant: &str) -> Result<i64, String>` qui parse puis valide le montant. Testez un cas valide, un identifiant vide et un montant invalide.

## R.12 Corrigés des exercices

### Corrigé 1 — Prix TTC et conversion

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

### Corrigé 2 — Commande et statut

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

### Corrigé 3 — Compter les mots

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

### Corrigé 4 — Validation avec `Result`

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

# Module 1 — Ownership, borrowing, lifetimes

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

**Ce qui se passe réellement au drop.** Quand une valeur sort de portée, le compilateur insère un « drop glue » : il appelle d'abord `Drop::drop(&mut self)` si le type l'implémente, puis détruit les champs dans leur ordre de déclaration. À l'intérieur de `Drop::drop`, les champs sont encore valides — c'est le dernier moment où l'on peut lire l'état pour journaliser, fermer un descripteur ou libérer un sous-objet. Sur un retour anticipé (`return`, `?`) ou une panique déroulée, le compilateur place des « drop flags » sur la pile pour ne détruire que les variables déjà initialisées ; c'est ce mécanisme qui rend les blocs conditionnels sûrs sans fuite ni double drop. Avec `panic = "abort"`, le déroulement n'a pas lieu et les destructeurs ne s'exécutent pas : un service qui repose sur `Drop` pour libérer des ressources partagées doit en tenir compte. `mem::drop` n'est pas magique : c'est une fonction qui prend son argument par valeur et le laisse sortir de portée à la fin de son propre corps. `mem::forget` et `ManuallyDrop` désactivent la libération et peuvent donc fuir des ressources ou casser des invariants ; ils ne sont justifiés que pour transférer une propriété à une API externe (FFI, `into_raw`).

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

**Choisir le type de paramètre est un contrat d'API.** `fn parse_schema(s: &str)` accepte un littéral, un `String` emprunté et une slice d'un buffer réseau sans exiger d'allocation ni de transfert de propriété ; c'est le choix par défaut pour la lecture. `fn normalize(s: String) -> String` prend la propriété parce qu'elle peut transformer le buffer sur place (par exemple `make_ascii_uppercase`) et rendre l'original sans copie supplémentaire ; l'appelant sait alors qu'il perd son `String`. `fn store(s: &str)` oblige à appeler `.to_owned()` à l'intérieur si la valeur doit être conservée, ce qui cache l'allocation à l'appelant et empêche de la réutiliser. Enfin, retourner `&str` depuis une fonction qui a construit un `String` local est impossible : la référence sortirait avant le buffer. La règle pratique est de refléter dans la signature ce que la fonction fait réellement des données — lire (`&str`), modifier (`&mut str`/`&mut String`), consommer (`String`), ou produire une vue empruntant une entrée (`&'a str`).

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

La raison n'est pas arbitraire : `push` peut réallouer le buffer du `Vec`, ce qui libérerait l'ancien et laisserait `first` pointer sur de la mémoire libérée — un use-after-free en C/C++. Comme `push` prend `&mut self`, l'unicité de l'emprunt mutable interdit précisément cette combinaison. Le message du compilateur relie les deux emprunts :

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

**Indices plutôt que références.** Dans un graphe, un arbre ou un parseur avec des nœuds qui se pointent entre eux, stocker des `&Node` exige de prouver que tous les nœuds vivent plus longtemps que la structure, ce qui est rarement possible et mène aux cycles de `Rc<RefCell<_>>`. Stocker des `usize` ou des newtypes (`struct NodeId(u32);`, avec `#[derive(Copy, Clone, Eq, PartialEq, Hash)]`) dans un `Vec<Node>` centralise la propriété : les liens deviennent des indices, la suppression se fait par `swap_remove` ou par une arena générationnelle (`slotmap`, `generational-arena`) qui détecte les indices périmés. Le coût est une vérification de borne et un accès indirect à l'arène ; le gain est une structure `Send`, sans comptage de références ni panique d'emprunt runtime, qui reste facile à sérialiser et à tester. Pour les API publiques, un newtype d'indice empêche par ailleurs de mélanger un `NodeId` et un `EdgeId` — un bug de type classique qui compile avec des `usize` nus.

**Ce que coûte `RefCell`.** `RefCell<T>` déplace la vérification des règles d'aliasing à l'exécution : `borrow()` renvoie un `Ref<T>` et `borrow_mut()` un `RefMut<T>` ; si un `borrow_mut` est demandé alors qu'un emprunt est actif, le programme panique. Cela permet d'écrire des structures où la relation de propriété n'est pas connue statiquement (par exemple un cache partagé dans un même thread), mais le contrat n'est plus garanti par le compilateur : un panique peut survenir sur un chemin d'exécution rare, et le type reste `!Sync`, donc inutilisable entre threads. `Rc<RefCell<T>>` ajoute les cycles de comptage (deux nœuds qui se référencent ne sont jamais libérés), les fuites mémoire et une perte de clarté sur qui possède quoi. Avant d'y recourir, se demander si les données peuvent être possédées par un parent unique avec des indices, si l'écriture peut être différée en collectant des commandes puis en les appliquant, ou si un canal vers un propriétaire unique (acteur) ne simplifie pas le modèle. `Mutex`/`RwLock` jouent le même rôle de vérification runtime mais avec synchronisation pour le multi-thread, et avec le même coût de panique/backpressure potentielle.

### 1.3.1 Lire un diagnostic du borrow checker

Un message E0502 (« cannot borrow as mutable because it is also borrowed as immutable ») se lit toujours de la même façon : d'abord la ligne marquée `mutable borrow occurs here`, puis celle marquée `immutable borrow later used here` (ou l'inverse). Ces deux annotations donnent les points exacts entre lesquels le compilateur considère que l'emprunt est vivant ; le remède consiste à raccourcir cet intervalle, pas à combattre le message. Trois cas reviennent en pratique. Si la référence partagée n'est utilisée qu'à une ligne, déplacer son utilisation avant la mutation ou copier la valeur (`let x = v[i];`) ferme la région. Si la mutation doit avoir lieu pendant la lecture, c'est que l'algorithme a besoin de deux phases séparées : collecter les modifications dans un petit `Vec`, puis les appliquer ; ou découper la collection avec `split_at_mut`. Si la référence est stockée dans une structure, le compilateur indique souvent `borrowed later used here` sur un `return` ou un `Drop` : le conflit est alors architectural et se résout par des indices, `Cow`, ou un partage de propriété explicite (`Arc`).

Deux options aggravent presque toujours les choses. `clone()` supprime le symptôme en masquant le coût réel : dans une boucle qui traite 1 000 requêtes par seconde avec un buffer de 10 Kio, cloner une fois par requête copie 10 Mio/s ; si le buffer fait 1 Mio, on atteint 1 Gio/s de bande passante mémoire, ce qui peut dominer le temps CPU du service. `RefCell` déplace le refus de compilation vers une panique à l'exécution, ce qui transforme un bug détectable en incident de production sous charge. Un bon réflexe de diagnostic est donc de lire les deux extrémités de l'emprunt, d'estimer combien de temps la donnée doit réellement rester empruntée, puis de choisir la structure de données qui reflète cette durée (`&str` pour la durée de l'appel, indice ou `Arc<str>` pour une durée plus longue). `cargo clippy` signale en outre les `clone()` de types `Copy` ou les emprunts redondants qui brouillent cette lecture.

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

# Module 2 — Traits, généricité, abstraction zéro coût et erreurs

> **Objectifs**
>
> - Comprendre monomorphisation, dispatch statique vs dynamique, et leurs impacts sur la taille du binaire et la performance.
> - Concevoir des traits cohérents (méthodes, types associés, génériques) et éviter les pièges de cohérence et d'objet-safety.
> - Choisir les bonnes abstractions : génériques, `impl Trait`, `dyn Trait`, enums, fonctions ; comprendre `enum` fermé vs trait ouvert.
> - Concevoir une gestion d'erreurs claire : `Result`/`Option`, erreurs typées, `From`, `thiserror`/`anyhow`, contexte, `?`.
> - Réaliser le TP 2 : une machine à états typée et un CLI robuste avec erreurs et tests.

**Durée** : 4 h · **Prérequis** : Module 1 · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : savoir écrire une fonction générique simple, un `enum`, un `match` et manipuler `Option`/`Result` avec `?`. Les notions d'objet, d'héritage et de compilation séparée ne sont pas nécessaires ; elles servent seulement de point de comparaison.

Avant d'écrire un trait, fixez ces mots :

- **Trait** : contrat de comportements qu'un type peut implémenter. Le trait ne dit pas comment le type est représenté en mémoire.
- **Générique / monomorphisation** : `fn f<T: Trait>(x: T)` produit une version spécialisée du code pour chaque type concret utilisé à la compilation.
- **Dispatch statique** : appel résolu à la compilation (générique, `impl Trait`), donc inlining et pas d'indirection.
- **Dispatch dynamique** : appel via `dyn Trait`, une **vtable** et un pointeur de fonction ; accepte des types hétérogènes au prix d'une indirection.
- **Object safety** : ensemble de règles qui permettent d'utiliser un trait derrière `dyn Trait` (pas de méthode générique, pas de retour de `Self` par valeur, etc.).
- **Type associé / paramètre générique** : un type associé est unique par implémentation (`Iterator::Item`) ; un paramètre générique permet plusieurs implémentations pour un même type cible (`From<T>`).
- **Règle de l'orphelin (coherence)** : on ne peut implémenter un trait que si le trait ou le type est local à la crate. Un **newtype** local contourne proprement ce cas.
- **`Result<T, E>` / `Option<T>`** : l'échec récupérable et l'absence sont visibles dans le type ; `panic!` est réservé aux invariants cassés.
- **`From` / `TryFrom` / `?`** : `?` convertit l'erreur via `From` et retourne tôt ; `TryFrom` sert aux conversions faillibles.
- **`thiserror` / `anyhow`** : `thiserror` génère des erreurs typées pour les bibliothèques ; `anyhow` convient aux binaires qui veulent une erreur effacée avec contexte. `Error::source()` conserve la cause technique.

**Analogie** : un trait est un **menu de restaurant** (les plats qu'un fournisseur sait préparer), pas la recette interne. Le dispatch statique choisit un cuisinier connu à l'avance et peut préparer le plan de travail pour lui ; le dispatch dynamique appelle un traiteur via un numéro de téléphone (la vtable) : plus flexible, mais chaque appel compose un numéro. Un `enum` est un menu fermé : on sait à l'avance toutes les commandes possibles et le `match` vérifie qu'aucune n'est oubliée.

```text
générique T: Trait  ──compilation──▶  une fonction par type T  ──▶ appel direct
Box<dyn Trait>      ──exécution───▶  pointeur données + vtable ──▶ appel indirect
enum fermé          ──compilation──▶  discriminant + variantes ──▶ match exhaustif
```

Un **trait** est un contrat : il décrit des comportements qu'un type peut fournir, sans imposer sa représentation interne. Le **dispatch statique** (génériques, `impl Trait`) fait choisir l'implémentation à la compilation : le compilateur génère une version spécialisée du code (**monomorphisation**), ce qui permet l'inlining et des abstractions sans surcoût, au prix d'un code plus volumineux et de temps de compilation. Le **dispatch dynamique** (`dyn Trait`, pointeur de fonction) garde un seul code générique et accepte des types hétérogènes, mais ajoute un indirection et empêche certains inlinings. Les enums sont un troisième outil : quand l'ensemble des variantes est fermé, ils rendent les cas explicites et permettent au compilateur de vérifier l'exhaustivité.

`Result<T, E>` et `Option<T>` expriment des états attendus dans le type : une absence ou une erreur n'est pas une exception cachée, elle est visible dans la signature et doit être traitée. `panic!` est réservé aux invariants cassés et aux bugs, pas aux erreurs prévisibles d'un service. À la frontière entre modules, il faut choisir une politique d'erreur cohérente : erreurs typées et stables pour les bibliothèques, contexte enrichi pour les applications (`thiserror`, `anyhow`), conversion via `From` pour éviter les correspondances répétitives.

Le module relie ainsi trois choix : **abstraction** (générique, dynamique ou enum), **coût** (taille du binaire, temps de compilation, indirection) et **contrat d'erreur** (ce que l'appelant doit savoir). Un bon design rend les cas d'erreur explicites et garde les frontières nettes entre logique métier, I/O et présentation.

## 2.1 Généricité et monomorphisation

Les génériques en Rust sont compilés par **monomorphisation** : chaque utilisation concrète (`Vec<u32>`, `Vec<String>`, `foo::<MyType>`) génère une version spécialisée du code. Avantages : pas de coût d'indirection, inlining et optimisations inter-types possibles. Inconvénients : augmentation de la taille du binaire (code bloat), compilation plus lente, et impossibilité de stocker des types différents dans une même collection sans `enum` ou `dyn Trait`.

Concrètement, si vous écrivez `fn affiche<T: Display>(x: T) { println!("{x}"); }` et l'appelez avec `u32` puis `String`, le compilateur produit deux fonctions distinctes dans le binaire, chacune spécialisée pour son type. Il n'y a pas de dispatch à l'exécution : l'appel est direct, et le compilateur peut même intégrer (`inline`) le corps de la fonction dans l'appelant. C'est ce qui donne l'abstraction « zéro coût » : le code générique s'exécute comme du code écrit à la main pour chaque type. En contrepartie, un générique utilisé avec vingt types produit vingt versions, ce qui peut faire grossir le binaire et allonger la compilation ; les bibliothèques très génériques (comme `serde` ou `iterator`) sont particulièrement concernées. Le `dyn Trait` évite cette duplication en compilant une seule fois le code qui manipule un trait objet, au prix d'un appel indirect via une vtable et d'une perte d'inlining. Le choix n'est donc pas « statique = mieux » : pour un hot path avec un type connu, le générique est souvent préférable ; pour une collection hétérogène ou une frontière de plugin, `Box<dyn Trait>` est plus adapté. Un `enum` est une troisième option lorsqu'on connaît à l'avance l'ensemble des variantes : il évite à la fois la duplication et l'indirection, mais ferme l'extension à de nouveaux types.

Une autre différence avec les templates C++ est que Rust vérifie le corps d'une fonction générique **à sa définition**, pas seulement à l'instanciation : si le corps utilise une méthode absente de la borne, le compilateur le signale immédiatement, ce qui améliore les messages d'erreur et évite les erreurs cryptiques découvertes tard. Rust n'a pas de spécialisation complète stable comme les templates C++ ; on obtient des comportements spécialisés avec des traits, des types marqueurs ou des fonctions distinctes. Enfin, les génériques interagissent avec les lifetimes : `fn first<T>(items: &[T]) -> &T` retourne une référence liée à l'entrée par élision, tandis que `fn first<'a, T>(items: &'a [T]) -> Option<&'a T>` rend la relation explicite. Comprendre ce mécanisme évite de croire que les génériques sont « gratuits » partout : ils déplacent le coût vers la compilation et la taille du binaire, pas vers l'exécution, mais seulement quand le compilateur peut réellement spécialiser et inliner.

```rust
fn max<T: Ord>(a: T, b: T) -> T { if a >= b { a } else { b } }
fn print_all<T: std::fmt::Display>(items: &[T]) {
    for x in items { println!("{x}"); }
}
```

**Lecture pas à pas du bloc.** `max<T: Ord>` impose à l'appelant un type totalement ordonné ; le corps utilise `>=`, qui vient du trait `Ord`, donc le compilateur vérifie le corps dès la définition. `print_all<T: Display>` accepte toute slice dont les éléments savent s'afficher ; `for x in items` itère sur des `&T` et `println!("{x}")` emprunte chaque élément. Pour `Vec<u32>`, le binaire contient une version de `max` et une version de `print_all` pour `u32` ; pour `Vec<String>`, une seconde version est générée. C'est visible avec `cargo bloat` ou `nm -C target/release/mon_binaire | grep max` : la spécialisation est réelle, pas seulement une abstraction de source.

### 2.1.1 Cohérence, règle de l'orphelin et implémentations génériques

Rust garantit qu'à un type et un trait donnés il existe **au plus une implémentation** dans tout le graphe de dépendances ; sinon deux crates pourraient définir des comportements incompatibles et le résultat dépendrait de l'ordre de liaison. La **règle de l'orphelin** n'autorise `impl Trait for Type` que si le trait est local à la crate ou si le type est local (au moins l'un des deux, en tenant compte des paramètres génériques). On ne peut donc pas écrire `impl Display for Vec<String>` : `Display` et `Vec` viennent tous deux de la bibliothèque standard. La solution idiomatique est un **newtype** local, `struct Liste(Vec<String>)`, qui peut implémenter `Display` et `From<Vec<String>>` ; avec `#[repr(transparent)]` le coût à l'exécution est nul et le type gagne un nom métier et des invariants.

Les **implémentations génériques** (`impl<T: Display> MonTrait for T`) sont globales : elles s'appliquent à tout type satisfaisant la borne, y compris les types futurs, et entrent en conflit avec toute implémentation spécifique ultérieure (`impl MonTrait for MonType` est refusé si `MonType: Display`). Les bibliothèques prudentes préfèrent donc des implémentations pour des types concrets ou utilisent le motif du **trait scellé** : un trait public qui hérite d'un trait privé non implémentable à l'extérieur, ce qui réserve l'ajout de variantes à la crate qui le définit.

`impl Trait` en position d'argument est un sucre pour un paramètre générique (`fn f(x: impl Display)` = `fn f<T: Display>(x: T)`). En position de retour, `-> impl Iterator<Item = u32> + '_` cache le type concret tout en restant statique (pas de boxage), et la lifetime `'_` peut être nécessaire si l'itérateur emprunte. `impl Trait` en retour ne permet pas à l'appelant de choisir un type différent selon une condition ; pour cela, il faut un `enum` ou `dyn Trait`.

### 2.1.2 Paramètre générique ou type associé

Un trait peut placer un type soit en **paramètre générique** (`trait Convertir<T>`), soit en **type associé** (`trait Iterateur { type Item; }`). Le choix change la signature et la façon dont le compilateur résout les implémentations. Un type associé est unique pour une implémentation donnée : `Iterator::Item` dit « pour ce type, la séquence produite a un seul type d'élément », ce qui permet d'écrire `fn somme<I: Iterator<Item = u32>>(it: I)` sans ambiguïté et laisse le compilateur inférer `Item` depuis l'implémentation. Un paramètre générique signifie « ce type peut implémenter l'opération pour plusieurs types cibles » : `Add<Rhs>` peut s'implémenter pour plusieurs `Rhs`, et l'appelant doit alors préciser lequel (`a + b` infère `Rhs = B`, mais une méthode comme `from` de `From<T>` peut avoir plusieurs implémentations pour un même type cible). `From<T>` utilise justement un paramètre générique parce que `String` implémente `From<&str>`, `From<&mut str>`, `From<Box<str>>`, etc., alors qu'un type associé aurait interdit ces implémentations multiples.

Le critère de choix est donc : type associé si la relation est fonctionnelle (un seul type de sortie par implémentation), paramètre générique si une implémentation doit piloter plusieurs types ou si l'appelant doit choisir. Un type associé fixé dans le trait objet (`dyn Iterator<Item = u32>`) facilite aussi l'object safety et l'inférence.

**Traits dérivables** : `Debug`, `Display` (manuel), `Clone`, `Copy`, `PartialEq`/`Eq`, `PartialOrd`/`Ord`, `Hash`, `Default`, `Serialize`/`Deserialize` (serde). Attention à la sémantique de `Hash`/`Eq`/`Ord` (cohérence, clés mutables, NaN pour les floats, ordre total). Pour un type métier, implémentez les traits qui ont un sens et documentez les invariants (`new` validant, champs privés, `TryFrom` plutôt que `From` pour les conversions faillibles).

## 2.2 Dispatch statique, dynamique et enums

**Dispatch statique** (générique, `impl Trait`) : le compilateur connaît le type concret, inline et optimise ; coût zéro d'indirection. **Dispatch dynamique** (`&dyn Trait`, `Box<dyn Trait>`, `Arc<dyn Trait>`) : vtable, indirection, utile pour des collections hétérogènes, des plugins, des configurations où le type n'est pas connu à la compilation. Les types `!Sized` (`str`, `[T]`, `dyn Trait`) nécessitent une indirection (référence, `Box`, `Arc`, `Vec`) ; les traits ne sont pas toujours **object-safe** (méthodes génériques, `Self` par valeur, `where Self: Sized` nécessaire pour certaines méthodes, méthodes retournant `Self`).

```rust
trait Shape { fn area(&self) -> f64; }
struct Circle { r: f64 }
impl Shape for Circle { fn area(&self) -> f64 { 3.14 * self.r * self.r } }

fn total(shapes: &[Box<dyn Shape>]) -> f64 { shapes.iter().map(|s| s.area()).sum() }
fn total_static<S: Shape>(shapes: &[S]) -> f64 { shapes.iter().map(|s| s.area()).sum() }
```

**Enum fermé vs trait ouvert** : un `enum` est un ensemble fermé de variantes, le `match` doit être exhaustif, et le compilateur peut optimiser (souvent un discriminant compact). Un `trait` est ouvert : d'autres types peuvent l'implémenter, ce qui est utile pour les bibliothèques et l'extensibilité, au prix de plus de dynamisme ou de génériques. Pour une machine à états ou un protocole avec un ensemble connu de cas, un `enum` est souvent plus simple et plus sûr ; pour une abstraction de stockage ou de transport, un trait peut être pertinent. On peut combiner : un trait pour le comportement, des enums pour les variantes d'un message.

L'**object safety** explique pourquoi certains traits ne peuvent pas être utilisés derrière `dyn Trait`. Un trait est object-safe si ses méthodes peuvent être appelées sur un trait objet sans connaître le type concret : pas de méthode générique (`fn foo<T>(&self)`), pas de méthode qui retourne `Self` par valeur ou qui prend `self` par valeur sans `where Self: Sized`, pas de méthode associée sans type concret. Un trait avec une méthode `fn clone(&self) -> Self` n'est pas object-safe, car l'appelant ne connaît pas la taille du type retourné ; c'est pourquoi `Clone` n'est pas utilisable comme `dyn Clone` directement (on utilise `dyn Clone` via des wrappers ou `Box<dyn Any>`). De même, un trait avec `fn parse<T>(&self)` ne peut pas être un trait objet, car la vtable ne peut pas contenir une entrée par type `T`. Les méthodes génériques peuvent être exclues avec `where Self: Sized`, mais elles ne seront alors pas appelables sur le trait objet. Ce n'est pas une limitation arbitraire : elle vient de la représentation d'un trait objet (pointeur de données + vtable de taille fixe) et du fait que le code appelant ne connaît pas le type concret. Si vous concevez une API qui doit accepter des implémentations hétérogènes, préférez des méthodes non génériques et des paramètres concrets, ou séparez la partie générique dans des fonctions libres.

```rust
trait Stockage {
    fn lire(&self, cle: &str) -> Option<Vec<u8>>;
    fn ecrire(&mut self, cle: &str, valeur: &[u8]) -> std::io::Result<()>;
}

struct Memoire(std::collections::HashMap<String, Vec<u8>>);

impl Stockage for Memoire {
    fn lire(&self, cle: &str) -> Option<Vec<u8>> {
        self.0.get(cle).cloned()
    }
    fn ecrire(&mut self, cle: &str, valeur: &[u8]) -> std::io::Result<()> {
        self.0.insert(cle.to_string(), valeur.to_vec());
        Ok(())
    }
}

fn sauver(store: &mut dyn Stockage) -> std::io::Result<()> {
    store.ecrire("version", b"1")?;
    Ok(())
}
```

Ici `Stockage` est object-safe : les méthodes prennent `&self`/`&mut self`, ne sont pas génériques et ne retournent pas `Self`. `sauver` peut recevoir n'importe quelle implémentation sans être générique, ce qui limite la duplication de code. À l'inverse, une méthode `fn charger<T: From<Vec<u8>>>(&self) -> T` rendrait le trait non object-safe ; il faudrait soit rendre la méthode générique hors du trait, soit utiliser un type concret ou un `enum`. Enfin, `dyn Trait` ajoute une indirection : `Box<dyn Stockage>` alloue le trait objet sur le tas et chaque appel passe par la vtable ; pour un petit nombre d'implémentations connues à la compilation, un `enum` ou un générique est souvent plus efficace. Mesurez avant de choisir, mais conceivez d'abord l'API en fonction de qui doit pouvoir l'étendre : une bibliothèque ouvre ses traits, une application ferme souvent ses variantes dans un `enum`.

### 2.2.1 Ce que contient un trait objet

Une référence `&dyn Stockage` ou un `Box<dyn Stockage>` est un **pointeur épais** de deux mots sur 64 bits : pointeur vers les données et pointeur vers la **vtable** du type concret. La vtable est une table statique qui contient le destructeur, la taille et l'alignement du type (nécessaires pour `Box`/`drop`), puis un pointeur de fonction par méthode. Un appel `store.ecrire(...)` charge le pointeur de méthode et saute à l'adresse, là où un appel générique monomorphisé peut être inliné. Le coût est de quelques nanosecondes par appel plus la perte d'optimisations inter-procédurales, pas un ordre de grandeur en soi ; dans une boucle de millions d'appels, l'écart devient visible et le prédicteur de branche indirect souffre si les types alternent. Le second coût est l'allocation : `Box<dyn Trait>` place la valeur sur le tas, alors qu'un générique ou un `enum` la garde souvent dans la pile.

Cette représentation explique l'object safety : la vtable a une taille fixe pour un trait donné, donc elle ne peut pas contenir une entrée par type `T` pour une méthode générique, ni une méthode qui retourne `Self` par valeur (l'appelant ne connaît pas la taille de la valeur de retour). Une méthode `where Self: Sized` reste hors de la vtable et n'est appelable que sur un type concret ; `Iterator` s'en sert pour `map` ou `collect`, tandis que `next` reste appelable sur `dyn Iterator`. Mesurez d'abord le nombre d'appels dynamiques par requête : un routeur avec dix handlers appelés une fois chacun supporte très bien `Box<dyn Trait>` ; un parseur qui appelle une méthode virtuelle par octet préférera un `enum` ou un générique.

**Pièges** : les génériques excessifs compliquent les signatures et augmentent le temps de compilation ; `Box<dyn Trait>` dans un hot path ajoute une indirection et empêche l'inlining ; `impl Trait` en retour peut masquer un type coûteux ; les traits avec beaucoup de méthodes par défaut deviennent difficiles à implémenter/mocker. Préférez des traits petits et composables (`Read`, `Write`, `Iterator`, `AsRef`, `Borrow`), et séparez les responsabilités.

**Traits standards utiles** : `AsRef<T>`/`Borrow<T>` pour accepter plusieurs formes (`&str`, `String`, `&Path`, `PathBuf`), `Deref` (à utiliser avec parcimonie, il peut surprendre), `From`/`Into`, `TryFrom`/`TryInto`, `Iterator` (adaptateurs paresseux, `collect`), `ExactSizeIterator`, `DoubleEndedIterator`, `Extend`, `Display`/`Debug`, `Error`, `Send`/`Sync`, `Unpin`, `Future`. N'implémentez pas `Deref` pour simuler l'héritage ; préférez la composition et les traits explicites.

## 2.3 Erreurs : `Result`, typage et contexte

Rust distingue :

- **Erreurs récupérables** : `Result<T, E>` ; l'appelant peut décider (réessayer, corriger, signaler). Les fonctions qui peuvent échouer retournent `Result`, pas de panique pour un cas prévu.
- **Bugs / invariants violés** : `panic!`, `assert!`, `unwrap`/`expect` sur des conditions impossibles ; en bibliothèque, documentez les paniques ; en service, configurez le hook de panique et la gestion des tâches.
- **Absence** : `Option<T>` pour une valeur optionnelle, pas pour une erreur (mais parfois un `Result<Option<T>, E>` pour distinguer « absent » de « erreur »).

**Erreurs typées** : définissez un `enum` d'erreurs par domaine (ou par crate) avec `Display` et `std::error::Error` (source pour le chaînage). `thiserror` génère les implémentations ; `anyhow` est pratique pour les applications et les tests (erreur effacée avec contexte), mais préférez `thiserror`/types explicites dans les bibliothèques pour que les appelants puissent réagir.

```rust
#[derive(Debug, thiserror::Error)]
enum ConfigError {
    #[error("fichier introuvable : {path}")]
    NotFound { path: String },
    #[error("valeur invalide pour {key} : {value}")]
    Invalid { key: String, value: String },
    #[error("erreur d'E/S")]
    Io(#[from] std::io::Error),
}

fn load(path: &str) -> Result<Config, ConfigError> {
    let content = std::fs::read_to_string(path)?;
    parse(&content).map_err(|e| ConfigError::Invalid { key: "config".into(), value: e })
}
```

**`?`** : convertit l'erreur via `From` et retourne tôt. Pour ajouter du contexte sans perdre la source, utilisez `map_err`, `with_context` (anyhow) ou des variantes dédiées (thiserror). Ne transformez pas toutes les erreurs en `String` trop tôt : vous perdez le typage et la possibilité de réagir (retry, distinguer « introuvable » d'« interdit »). À la frontière d'un service (HTTP, CLI), convertissez vers un message/code stable, journalisez la source complète côté serveur, et ne divulguez pas de détails sensibles au client.

> **Erreur de débutant** : écrire `fn load() -> Result<Config, String>` ou utiliser `unwrap()` pour « aller plus vite ». Une `String` perd la possibilité de distinguer un fichier absent, un JSON invalide et une erreur de permission ; l'appelant ne peut plus décider de réessayer ou d'afficher un message adapté. De même, `unwrap()` sur une entrée utilisateur transforme un cas prévu en panique de service. Gardez un type d'erreur par domaine, ajoutez le contexte à la frontière, et réservez `expect("invariant: ...")` aux cas réellement impossibles.

**Bonnes pratiques** : dériver `Debug` ; implémenter `Display` pour le message utilisateur ; implémenter `Error::source` pour les causes ; éviter les erreurs trop larges ; documenter les erreurs publiques ; utiliser `Result<T>` avec un alias si le type d'erreur est unique ; ne pas utiliser `unwrap()`/`expect()` dans du code de production sauf invariant démontré et documenté ; pour les tests, `unwrap()` est acceptable.

**Chaîner cause et contexte.** `Display` s'adresse à l'utilisateur ou au log de haut niveau ; `Error::source()` expose la cause technique pour qui veut réagir ou diagnostiquer. Voici un exemple sans dépendance qui montre les trois pièces (`Display`, `Error::source`, `From` pour `?`) :

```rust
use std::fmt;
use std::num::ParseIntError;

#[derive(Debug)]
enum ConfigError {
    CleManquante(&'static str),
    PortInvalide(ParseIntError),
}

impl fmt::Display for ConfigError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            ConfigError::CleManquante(c) => write!(f, "configuration incomplète : {c}"),
            ConfigError::PortInvalide(e) => write!(f, "port invalide ({e})"),
        }
    }
}

impl std::error::Error for ConfigError {
    fn source(&self) -> Option<&(dyn std::error::Error + 'static)> {
        match self {
            ConfigError::CleManquante(_) => None,
            ConfigError::PortInvalide(e) => Some(e),
        }
    }
}

impl From<ParseIntError> for ConfigError {
    fn from(e: ParseIntError) -> Self { ConfigError::PortInvalide(e) }
}

fn lire_port(ligne: &str) -> Result<u16, ConfigError> {
    let (cle, valeur) = ligne.split_once('=').ok_or(ConfigError::CleManquante("séparateur '='"))?;
    if cle != "port" { return Err(ConfigError::CleManquante("clé 'port'")); }
    let port: u16 = valeur.parse()?; // conversion via From<ParseIntError>
    if port == 0 { return Err(ConfigError::CleManquante("port non nul")); }
    Ok(port)
}

fn main() {
    for ligne in ["port=8080", "port=70000", "nom=x"] {
        match lire_port(ligne) {
            Ok(p) => println!("port={p}"),
            Err(e) => {
                println!("erreur: {e}");
                let mut cause = std::error::Error::source(&e);
                while let Some(c) = cause {
                    println!("  cause: {c}");
                    cause = c.source();
                }
            }
        }
    }
}
```

**Lecture pas à pas du bloc.** `lire_port` sépare la clé et la valeur avec `?` : l'absence de `=` devient `CleManquante`, puis `valeur.parse::<u16>()` produit un `ParseIntError` converti automatiquement par `impl From<ParseIntError>`. Pour `port=8080`, le résultat est `Ok(8080)`. Pour `port=70000`, `parse` échoue avant le test `port == 0` et `Display` affiche `port invalide (number too large to fit in target type)`, tandis que `source()` rend le `ParseIntError` disponible pour un log structuré. Le `while let` de `main` parcourt cette chaîne sans exposer les détails au client.

L'intérêt de `source()` apparaît pour `port=70000` : le message de premier niveau reste lisible (`port invalide`) et la cause (`number too large to fit in target type`) reste disponible pour le log. Écraser l'erreur par un `String` trop tôt supprime cette chaîne ; remonter brut une erreur de bibliothèque expose des détails internes. Conservez le type dans les couches internes, ajoutez du contexte à la frontière, puis projetez à la sortie en journalisant la chaîne complète côté serveur : `anyhow::Context` pour un binaire, une enum comme ci-dessus pour une bibliothèque.

**`From`/`TryFrom`** : `From<A> for B` doit être infaillible et préserver l'information ; `TryFrom` pour les conversions faillibles (validation, plage). `Into` vient avec `From` ; implémentez `From` quand c'est naturel, sinon `TryFrom`. Pour les newtypes (`struct Port(u16)`), un constructeur `Port::new(value) -> Result<Self, Error>` qui valide l'invariant, des getters, et `FromStr`/`Display` selon le besoin, rendent le type sûr.

> **En production / DevOps** : dans une bibliothèque partagée, un `enum` d'erreurs documenté et stable vaut mieux qu'une `String` : les appelants peuvent distinguer `NotFound` d'`Invalid` et décider d'un retry ou d'un code HTTP. Dans un binaire, `anyhow::Context` ajoute le numéro de requête et l'étape concernée avant de journaliser la chaîne complète ; à la sortie HTTP/CLI, projetez vers un message générique et un code stable sans fuiter de secret ni de chemin interne. Les traits publics sont des contrats : ajouter une méthode sans valeur par défaut casse les implémentations externes.

## 2.4 TP 2 — Machine à états typée et CLI

**Objectif** : modéliser un petit protocole (par exemple une session de commande : connexion, authentification, prêt, fermeture) avec des types qui interdisent les transitions invalides, et construire un CLI robuste.

**Étape 1**. Choisissez un `enum` d'états et un type qui porte les données valides pour chaque état (approche « typestate » ou enum avec champs par variante). Par exemple :

```rust
#[derive(Debug)]
enum Session {
    Connected { id: u64 },
    Authenticated { id: u64, user: String },
    Ready { id: u64, user: String, credits: u32 },
    Closed,
}
```

**Lecture pas à pas du TP.** Chaque variante porte uniquement les données valides à cette étape : `Connected` connaît `id` mais pas `user`, `Ready` connaît les deux et les crédits. Une transition prend `self` par valeur, ce qui interdit d'oublier l'ancien état ou de continuer à l'utiliser après coup. Dans `authenticate`, vous ne matcherez que `Session::Connected { id }` ; les autres variantes produisent une `SessionError::EtatInvalide` sans faire `panic!`. L'approche typestate (`Session<Connecte>`) déplace la vérification vers le compilateur mais complique les collections hétérogènes et les messages d'erreur : choisissez-la pour un ordre critique, gardez l'enum pour un état piloté par des événements externes.

Écrivez les fonctions de transition (`authenticate`, `prepare`, `consume`, `close`) qui prennent `self` par valeur et retournent `Result<Session, SessionError>`, en ne permettant les opérations que dans les états valides. Comparez avec une approche typestate où `Session<Ready>` et `Session<Connected>` sont des types distincts (marqueurs vides) : plus de vérifications à la compilation, API parfois plus lourde. Rédigez un court avis sur le compromis.

**Étape 2**. Ajoutez des erreurs typées (`SessionError` avec variantes), implémentez `Display`/`Error` (thiserror ou manuel), et testez les transitions valides/invalides.

**Étape 3**. Construisez un petit CLI (sans dépendance lourde, ou avec `clap` si disponible) qui lit des commandes (`connect`, `auth <user>`, `prepare <credits>`, `consume <n>`, `close`) depuis stdin/ligne de commande, maintient l'état et affiche les erreurs proprement (message, code de sortie). Séparez le parsing, la machine à états et l'affichage : testez le parsing sur des chaînes sans invoquer le processus.

**Étape 4**. Ajoutez des tests (unitaires et tests d'intégration avec `assert_cmd`/`trycmd` si disponible), vérifiez que les erreurs ne contiennent pas de secrets, et mesurez la taille du binaire avec/sans génériques (optionnel).

**Critères de réussite** : les transitions invalides sont impossibles (ou refusées par le type), les erreurs sont typées et testées, le CLI gère les entrées invalides sans paniquer.

> **À savoir expliquer** : pourquoi un générique peut accélérer un hot path mais grossir le binaire, pourquoi `Box<dyn Trait>` ne peut pas contenir une méthode générique, et pourquoi une bibliothèque doit exposer des erreurs typées plutôt qu'`anyhow`.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| « trait cannot be made into an object » | Méthode générique, `Self` par valeur, etc. | Ajouter `where Self: Sized` sur les méthodes concernées ou ne pas utiliser `dyn` |
| Code bloat/compilation lente | Trop de monomorphisations | Regrouper dans une fonction concrète, utiliser `dyn` au bon endroit, mesurer |
| `?` ne compile pas | Pas de conversion `From` | Implémenter `From`/`#[from]` ou `map_err` |
| `unwrap` panique en production | Cas d'erreur prévu non traité | Retourner `Result`, réserver `expect` aux invariants documentés |
| Erreur avalée sans contexte | Conversion en `String` trop tôt | Utiliser `thiserror`/`Error::source`, ajouter du contexte |

## 2.5 Vérifiez votre compréhension

1. Pourquoi les génériques augmentent-ils la taille du binaire, et quand préférer `dyn Trait` ?
2. Quelle différence entre `thiserror` et `anyhow`, et où utiliser chacun ?
3. Pourquoi est-il déconseillé de paniquer sur une entrée utilisateur invalide ?
4. Quand utiliser `TryFrom` plutôt que `From` ?
5. Pourquoi un `enum` est-il parfois préférable à un trait pour modéliser un protocole ?

**Éléments de réponse**

1. Parce que la monomorphisation génère une version du code par type concret :
    - `dyn Trait` donne un seul code avec vtable, utile pour des types hétérogènes ou réduire la taille, au prix d'une indirection et d'optimisations moindres.

2. `thiserror` génère des implémentations d'erreurs typées pour bibliothèques/domaines :
    - `anyhow` fournit une erreur effacée avec contexte pour applications/tests.
    - Utilisez `thiserror` dans les API publiques pour permettre aux appelants de réagir, `anyhow` aux frontières applicatives où le typage détaillé n'est pas nécessaire.

3. Parce qu'une entrée invalide est un cas prévu et récupérable : la fonction doit retourner une erreur typée pour que l'appelant ou le CLI l'affiche et continue, sans faire tomber le processus ni révéler de détails internes.

4. Quand la conversion peut échouer (plage, validation, format) :
    - `From` doit être infaillible et totale, sinon `TryFrom`/`TryInto` avec un type d'erreur.

5. Parce que l'ensemble des cas est fermé, le `match` exhaustif garantit qu'aucun cas n'est oublié et le compilateur optimise le discriminant :
    - Un trait est ouvert et adapté à l'extensibilité par des types extérieurs, mais ne donne pas cette exhaustivité.


> **À retenir**
> - **Génériques = performance et types forts ; `dyn` = flexibilité et code plus petit** : choisissez selon l'usage et mesurez.
> - **Enums pour les protocoles fermés, traits pour les comportements ouverts** ; les deux se combinent.
> - **Erreurs typées dans les bibliothèques, contexte aux frontières** ; `?` + `From`/`Error::source` ; pas de `unwrap` pour les cas prévus.
> - **Les newtypes validés** rendent les invariants explicites.

# Module 3 — Concurrence : threads, canaux, verrous et atomiques

> **Objectifs**
>
> - Comprendre `Send` et `Sync`, les data races et pourquoi Rust les empêche en code sûr.
> - Choisir entre threads OS, scoped threads, Rayon, canaux, `Mutex`/`RwLock`, atomiques et passage de messages.
> - Concevoir des workers avec files bornées, backpressure, arrêt propre et gestion des paniques.
> - Mesurer la contention et éviter les pièges : deadlocks, contention de cache, faux partage, verrous tenus trop longtemps.
> - Réaliser le TP 3 : pool de workers avec file bornée et métriques.

**Durée** : 4 h · **Prérequis** : Modules 1-2 · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : savoir créer un thread, partager une donnée entre fonctions et écrire une boucle. Le module 1 (ownership) et le module 2 (traits, `Result`) sont utiles pour comprendre `Send`, `Sync` et les erreurs de panique.

Avant de lancer plusieurs threads, fixez ces mots :

- **Data race** : deux threads accèdent à la même donnée, au moins un écrit, sans synchronisation. Rust l'interdit en code sûr.
- **Race condition** : le résultat dépend de l'ordre d'exécution, même avec des accès protégés. Rust ne l'interdit pas : c'est un problème de conception.
- **`Send` / `Sync`** : `Send` autorise le transfert de propriété entre threads ; `Sync` autorise le partage de `&T` entre threads.
- **Scoped thread** : `thread::scope` garantit que les threads sont joints avant la fin de la portée, ce qui permet d'emprunter des données locales.
- **Canal / backpressure** : `mpsc` transfère des messages par propriété ; un canal **borné** (`sync_channel(n)`) bloque le producteur quand le buffer est plein et borne la mémoire.
- **`Mutex` / `RwLock`** : `Mutex` protège une donnée par un accès exclusif ; `RwLock` autorise plusieurs lecteurs ou un écrivain. Le garde (`MutexGuard`) déverrouille au `Drop`.
- **Empoisonnement (poisoning)** : après une panique sous verrou, `lock()` renvoie `Err(PoisonError)` car l'invariant protégé peut être incohérent.
- **Atomique / `Ordering`** : opération indivisible sur un scalaire ; `Relaxed`, `Acquire`, `Release`, `AcqRel`, `SeqCst` contrôlent la visibilité des écritures entre threads.
- **Happens-before** : relation qui garantit qu'une écriture est visible avant une lecture ; un couple `Release` → `Acquire` crée cette relation.
- **Faux partage (false sharing)** : deux variables indépendantes dans la même ligne de cache sont modifiées par deux cœurs, ce qui provoque des invalidations coûteuses.
- **Deadlock** : threads bloqués en attente circulaire de verrous ou de ressources.

**Analogie** : un canal est un **convoyeur de colis** avec une capacité limitée ; quand la chaîne est pleine, le convoyeur ralentit (backpressure) au lieu d'empiler les colis jusqu'au plafond. Un `Mutex` est une **salle de réunion à clé unique** : une seule personne entre, et si elle trébuche (panique) en laissant un désordre, la clé suivante est marquée « à vérifier » (empoisonnement). Une opération `Release`/`Acquire` est un avis « j'ai fini d'écrire, tu peux lire » affiché après le dépôt des données, pas avant.

```text
producteur(s) ──send──▶ [ file bornée N ] ──recv──▶ consommateur(s)
                              │ pleine
                              ▼
                         blocage / rejet : backpressure

sans verrou :  données stables ──Release──▶ drapeau ──Acquire──▶ lecture sûre
avec verrou :  lock() ──▶ section critique courte ──Drop──▶ unlock()
```

La concurrence en Rust repose sur une distinction entre **data race** (deux threads accèdent à la même donnée dont au moins un écrit, sans synchronisation) et **race condition** (le résultat dépend de l'ordre d'exécution, même avec des accès protégés). Rust interdit les data races en code sûr grâce aux traits `Send` (transférable entre threads) et `Sync` (partageable par référence entre threads), mais il ne peut pas interdire toutes les races logiques : un `Mutex` protège l'accès, pas la cohérence métier de la séquence d'opérations.

Les outils correspondent à des modèles différents. Un **canal** transfère la propriété d'un message : il évite de partager un état mutable et rend le flux explicite. Un **Mutex** protège une section critique et bloque les autres threads ; un **RwLock** autorise plusieurs lecteurs ou un seul écrivain ; les **atomics** permettent des opérations sans verrou sur des types simples, avec des ordres mémoire (`Relaxed`, `Acquire`, `Release`, `SeqCst`) qui contrôlent la visibilité. Les verrous ne sont pas « lents » par nature : ce qui coûte, c'est la **contention**, les réveils et le temps passé sous verrou.

Les threads natifs, les threads scopés, Rayon et les runtimes asynchrones répondent à des besoins différents. Le module insiste sur la conception : préférer l'immutabilité et le passage de messages, découper par clé, éviter de tenir un verrou pendant une I/O ou un appel inconnu, mesurer le débit et la latence de queue. Une implémentation sans verrou n'est pas automatiquement plus rapide : elle est souvent plus complexe et doit être prouvée par des tests, Miri, sanitizers et benchmarks.

## 3.1 `Send`, `Sync` et le modèle de propriété

- **`Send`** : un type peut être transféré entre threads (propriété déplacée). La plupart des types possèdent leurs données sont `Send` ; `Rc<T>`, les raw pointers et certains handles ne le sont pas.
- **`Sync`** : un type peut être partagé par référence entre threads (`&T` est `Send`). `T` est `Sync` si `&T: Send`. `Mutex<T>` est `Sync` si `T: Send` ; `Cell`/`RefCell` ne sont pas `Sync`.
- `T: 'static` pour `thread::spawn` : le thread peut vivre plus longtemps que la fonction qui l'a créé, donc il ne doit pas emprunter de données locales. **`thread::scope`** (Rust 1.63+) permet d'emprunter des données locales en garantissant que les threads sont joints avant la fin de la portée.

Rust vérifie `Send`/`Sync` à la compilation pour le code sûr. Si vous implémentez `unsafe impl Send/Sync` (pour un wrapper FFI, un type avec `unsafe`), vous prenez la responsabilité de l'invariant : le type doit réellement être sûr à transférer/partager. Documentez et testez.

**Data races** : deux threads accèdent à la même donnée, au moins un écrit, sans synchronisation. Rust les interdit en code sûr grâce à l'aliasing et aux types de synchronisation ; les courses logiques (ordre des opérations, invariants applicatifs) restent possibles et nécessitent une conception (et des tests comme Loom pour les algorithmes concurrents).

`Send` et `Sync` sont des **auto-traits** : le compilateur les implémente pour une structure si tous ses champs les implémentent, ce qui propage la propriété aux génériques (`Vec<T>: Send` si `T: Send`, `Arc<T>: Send + Sync` si `T: Send + Sync`). Les pointeurs bruts `*const T`/`*mut T` ne sont ni `Send` ni `Sync` ; un wrapper peut rétablir la propriété avec `unsafe impl Send for MonHandle` à condition de démontrer que l'accès interne est synchronisé. `Arc<T>` est `Send` et `Sync` dès que `T` l'est grâce à son compteur atomique, tandis que `Rc<T>` reste volontairement hors de cette famille. `PhantomData<T>` déclare qu'une structure se comporte comme si elle contenait un `T` sans en stocker la valeur ; il ajuste `Send`, `Sync` et la variance, à choisir avec soin dans les abstractions FFI.

## 3.2 Threads et canaux

```rust
use std::sync::mpsc;
use std::thread;

let (tx, rx) = mpsc::channel();
for id in 0..4 {
    let tx = tx.clone();
    thread::spawn(move || {
        tx.send((id, "done")).unwrap();
    });
}
drop(tx);
for msg in rx { println!("{msg:?}"); }
```

**Lecture pas à pas du bloc.** `mpsc::channel()` crée un canal non borné et renvoie le producteur `tx` et le consommateur `rx`. Dans la boucle, `tx.clone()` crée un émetteur par thread ; chaque closure est `move`, donc elle possède son `tx` et le `id` copié. `drop(tx)` ferme l'émetteur original : quand le dernier clone est détruit par les threads, `for msg in rx` se termine au lieu d'attendre indéfiniment. Chaque message `(id, "done")` est déplacé dans le canal : le consommateur en devient propriétaire. Remplacez `channel()` par `sync_channel(2)` pour observer le producteur se bloquer dès que deux messages ne sont pas consommés.

`std::sync::mpsc` est multi-producteur, mono-consommateur ; `channel` est non borné (risque de croissance mémoire), `sync_channel(n)` est borné (backpressure : `send` bloque quand le buffer est plein). Depuis Rust 1.67, `mpsc` est basé sur `crossbeam-channel` (performances améliorées). Pour des besoins avancés (MPMC, `select!`, timers, channels sans allocation), `crossbeam-channel`, `flume` ou `tokio::sync::mpsc` sont courants. Le dimensionnement est simple : si un producteur émet 100 000 messages/s de 1 Kio et que le consommateur n'en traite que 20 000/s, une file non bornée absorbe 80 000 messages/s, soit 80 Mio/s, et épuise 1 Gio en une douzaine de secondes. Bornée à 1 000 messages, elle plafonne à environ 1 Mio et le producteur est ralenti ou reçoit un refus (`try_send`). La backpressure n'accélère pas le consommateur : elle déplace la décision (ralentir, rejeter, alerter) dans le code applicatif plutôt que dans l'OOM killer.

**Scoped threads** :

```rust
let data = vec![1, 2, 3];
let sum: i32 = std::thread::scope(|s| {
    let handles: Vec<_> = data.chunks(2).map(|chunk| s.spawn(move || chunk.iter().sum::<i32>())).collect();
    handles.into_iter().map(|h| h.join().unwrap()).sum()
});
```

**Lecture pas à pas du bloc.** `thread::scope` emprunte la pile locale : `data` n'a pas besoin d'être `'static` ni `Arc`. `data.chunks(2)` produit des vues `&[i32]` ; chaque closure `move` déplace la slice (deux mots) dans le thread, pas le vecteur. Les `handles` sont joints explicitement pour récupérer les sommes ; même sans `join`, `scope` refuserait de sortir avant la fin des threads et propagerait une panique non gérée. Le `unwrap()` sur `join()` est acceptable ici pour l'exemple, mais dans un serveur il faut convertir la panique en erreur supervisée.

Les handles renvoyés par `scope` sont joints automatiquement à la fin de la portée (ou vous pouvez `join` explicitement pour récupérer les résultats/erreurs). Une panique dans un thread enfant est propagée par `join` (`Err`), mais ne tue pas les autres threads ; dans un serveur, gérez les paniques par tâche et prévoyez un redémarrage ou une supervision.

**Rayon** : parallélisme de données avec `par_iter`, `par_sort`, `reduce`, `ParallelIterator` ; utilise un pool de threads global (configurable) et vole du travail (*work stealing*). Excellent pour les traitements CPU-bound sur des collections, mais attention aux allocations, à la granularité, aux I/O bloquantes (à éviter dans le pool Rayon) et à la réentrance. Pour des tâches bloquantes (I/O, accès disque), utilisez un pool dédié ou async.

**Choix** : threads OS + canaux pour un contrôle fin et des charges CPU ; Rayon pour le parallélisme de données ; Tokio/async pour les I/O massives ; threads dédiés pour les tâches bloquantes. Ne mélangez pas async et calculs longs sans `spawn_blocking` / pool dédié.

## 3.3 Verrous, atomiques et contention

**`Mutex<T>`** : protège les données (pas seulement le code) ; `lock()` retourne un `MutexGuard` qui déverrouille au drop. Les verrous empoisonnés (poisoning) après panique : `lock()` retourne `Err(PoisonError)` ; décidez si vous récupérez (`into_inner`) ou propagez. **`RwLock<T>`** : plusieurs lecteurs ou un écrivain ; utile si lectures dominantes et longues, mais coûteux si contention ; les implémentations peuvent préférer les écrivains ou les lecteurs (famine possible). Sur Linux, `parking_lot` est souvent plus rapide et plus compact que `std` ; mesurez.

**Atomiques** : `AtomicBool`, `AtomicUsize`, `AtomicU64`, `AtomicPtr`, etc., avec `Ordering` (`Relaxed`, `Acquire`, `Release`, `AcqRel`, `SeqCst`). Un compteur global très sollicité crée de la contention de cache : préférez des compteurs par thread/shard, agrégés périodiquement. Pour un anneau SPSC, voir le Module 8 du cours HFT : indices `head`/`tail` alignés, `release`/`acquire` aux bons endroits.

Les `Ordering` d'atomics ne sont pas interchangeables, et les choisir au hasard est une source de bugs subtils. `Relaxed` garantit seulement l'atomicité de l'accès (pas de déchirure), sans ordonner les autres accès mémoire ; il suffit pour un compteur de statistiques dont la valeur exacte importe peu, mais pas pour publier des données. `Release` sur une écriture garantit que les écritures précédentes du même thread sont visibles avant cette écriture ; `Acquire` sur une lecture garantit que les lectures/écritures suivantes voient les écritures publiées par un `Release` correspondant. C'est le schéma classique du producteur/consommateur : le producteur écrit les données, puis fait `store(true, Release)` sur un drapeau ; le consommateur fait `load(Acquire)` sur le drapeau et, s'il voit `true`, peut lire les données sans course. `SeqCst` ajoute un ordre total global et coûte plus cher ; il est parfois nécessaire pour un algorithme complexe, mais souvent remplaçable par `AcqRel` bien placé. Un `AtomicUsize` utilisé comme compteur global très sollicité crée de la contention de cache : chaque `fetch_add` invalide la ligne de cache chez les autres cœurs. Des compteurs par thread ou par shard, agrégés périodiquement, réduisent cette contention ; c'est un compromis entre exactitude instantanée et débit.

### 3.3.1 Ordres mémoire : un schéma de publication

Le schéma le plus utile à connaître est la **publication** d'une donnée par un producteur vers un consommateur. Le producteur écrit la donnée, puis publie un drapeau avec `Release` ; le consommateur lit le drapeau avec `Acquire` et, s'il le voit vrai, lit la donnée. Le `Release` empêche le compilateur et le CPU de remonter l'écriture du drapeau avant l'écriture de la donnée ; l'`Acquire` empêche de descendre la lecture de la donnée avant la lecture du drapeau. Le couple crée une relation *happens-before* : la donnée est garantie visible. Avec `Relaxed` des deux côtés, rien n'interdit au consommateur de voir le drapeau à `true` et une valeur encore ancienne ; sur x86 (modèle TSO) ce bug est rare et difficile à reproduire, sur ARM ou POWER il devient fréquent. Voici une version sans `unsafe` du schéma, où les deux valeurs sont des atomiques :

```rust
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::Arc;
use std::thread;

fn main() {
    let pret = Arc::new(AtomicBool::new(false));
    let valeur = Arc::new(AtomicU64::new(0));

    let p_prod = Arc::clone(&pret);
    let v_prod = Arc::clone(&valeur);
    let producteur = thread::spawn(move || {
        v_prod.store(42, Ordering::Relaxed);  // donnée avant la publication
        p_prod.store(true, Ordering::Release); // publie tout ce qui précède
    });

    let p_cons = Arc::clone(&pret);
    let v_cons = Arc::clone(&valeur);
    let consommateur = thread::spawn(move || {
        while !p_cons.load(Ordering::Acquire) {
            std::hint::spin_loop();
        }
        v_cons.load(Ordering::Relaxed) // voit nécessairement 42
    });

    producteur.join().unwrap();
    assert_eq!(consommateur.join().unwrap(), 42);
}
```

**Lecture pas à pas du bloc.** Les deux `Arc` sont clonés avant chaque `spawn` : le thread producteur et le thread consommateur possèdent chacun une part du compteur atomique, et le `Arc` original reste dans `main`. Le producteur écrit `42` avec `Relaxed` (l'atomicité suffit pour la valeur elle-même), puis publie le drapeau avec `Release`. Le consommateur tourne jusqu'à voir `true` avec `Acquire`, puis lit la valeur : le couple `Release`/`Acquire` garantit qu'il voit `42` et pas une valeur ancienne. `join()` attend les deux threads et propage une éventuelle panique ; le `assert_eq!` vérifie la propriété plutôt que de supposer que le test a « généralement » raison.

Ici `Relaxed` suffit pour la donnée : l'atomicité garantit l'absence de valeur déchirée, et `Release`/`Acquire` ordonne les deux variables. Remplacer `Release` par `Relaxed` peut passer des millions de fois puis échouer sous charge ou sur une autre architecture. `SeqCst` fonctionne aussi mais impose un ordre total plus coûteux (`XCHG`/`MFENCE` sur x86) ; il n'est nécessaire que si plusieurs variables atomiques doivent être observées dans le même ordre par tous les threads. Règle pratique : `Relaxed` pour les statistiques indépendantes, `Acquire`/`Release` pour la publication et les drapeaux, `AcqRel` pour les lectures-modifications-écritures (`swap`, `fetch_add`), `SeqCst` seulement après preuve.

> **Erreur de débutant** : mettre `SeqCst` partout « pour être sûr », ou au contraire `Relaxed` sur un drapeau de publication parce que « ça marche sur x86 ». Le premier choix masque la logique de synchronisation et paie un ordre global inutile ; le second produit un bug rare sur ARM ou sous charge. Écrivez dans un commentaire la relation happens-before visée, puis choisissez l'ordre le plus faible qui la garantit : `Relaxed` pour un compteur isolé, `Release`/`Acquire` pour publier une donnée, `AcqRel` pour un `fetch_*`.

### 3.3.2 Deadlock et diagnostic

Un deadlock par verrous croisés tient en quelques lignes : le thread A verrouille `m1` puis `m2`, le thread B `m2` puis `m1` ; les deux attendent indéfiniment sans erreur. La prévention est une **discipline d'ordre global** : dériver un rang pour chaque verrou et toujours les acquérir dans cet ordre, ou éviter de tenir deux verrous en calculant hors verrou puis en publiant le résultat par un canal. En test, `try_lock` transforme l'attente infinie en erreur détectable. En production, un processus figé se diagnostique avec `gdb -p <pid>` puis `thread apply all bt` (threads bloqués dans `pthread_mutex_lock` ou `futex`), `perf lock`/`perf trace` pour le graphe des verrous, ou `/proc/<pid>/task/*/stack`. Un CPU inactif et un débit nul sous charge sont le symptôme typique.

### 3.3.3 Faux partage et contention

Les lignes de cache font typiquement 64 octets. Si deux threads incrémentent deux `AtomicU64` adjacents, chaque écriture invalide la ligne chez l'autre cœur même si les variables sont indépendantes : c'est le **faux partage**. Un compteur global unique subit le même sort avec en plus la sérialisation du `lock xadd`. La parade est d'espacer les compteurs (`#[repr(align(64))]` sur un wrapper) et de les agréger périodiquement, ou de sharder par thread. Le gain dépend de la fréquence : quelques dizaines de nanosecondes par écriture sur huit cœurs peuvent représenter plusieurs pour cent du temps CPU si le compteur est mis à jour par requête, et rien s'il l'est par minute. Mesurez avec `perf stat`, `perf c2c` et un benchmark multi-thread avant de complexifier.

Les verrous ont un coût même sans contention : `Mutex` standard effectue un appel système ou une opération atomique pour verrouiller/déverrouiller, et le garde `MutexGuard` doit être relâché rapidement. Ne tenez jamais un verrou pendant une I/O, un appel réseau, un `sleep` ou un rappel inconnu ; cela transforme un verrou local en goulot d'étranglement et peut provoquer un deadlock si le rappel tente de reprendre le même verrou (les mutex standard ne sont pas réentrants). Préférez calculer hors verrou, puis mettre à jour une petite section critique ; ou passer par des messages/canaux pour éviter l'état partagé. Un `RwLock` n'est pas toujours plus rapide qu'un `Mutex` : avec beaucoup de lecteurs et peu d'écrivains, il peut aider, mais l'implémentation peut favoriser les écrivains et provoquer la famine des lecteurs (ou l'inverse selon la plateforme). Mesurez avec `perf lock` ou des benchmarks avant de remplacer un `Mutex` par un `RwLock` ou `parking_lot`. Enfin, après une panique dans un thread qui tenait un verrou, le mutex est « empoisonné » : `lock()` retourne une erreur, car l'invariant protégé peut être incohérent. Récupérer avec `into_inner()` n'est sûr que si vous savez que la structure reste valide ; sinon, propagez l'erreur ou terminez la tâche.

**Pièges** :

- **Deadlock** : ordre de verrouillage incohérent, verrou non réentrant (un `Mutex` std n'est pas réentrant), attente croisée. Établissez un ordre global, gardez les sections courtes, évitez d'appeler du code inconnu sous verrou, utilisez `try_lock` avec timeout/backoff dans les cas complexes.
- **Contention** : un verrou global tenu pour chaque message sérialise tout ; découpez par clé/shard ou passez par messages.
- **Trop de clones/allocations sous verrou** ; préférez calculer hors verrou.
- **`RwLock` write starvation** possible ; vérifiez la politique de votre implémentation.
- **Faux partage** : deux atomiques dans la même ligne de cache écrits par deux threads ; `#[repr(align(64))]` ou cache padding.
- **`SeqCst` partout** : coûteux et souvent inutile ; utilisez les ordres adaptés (Module 8 HFT).
- **Empoisonnement** : après une panique sous verrou, l'invariant peut être cassé ; ne récupérez pas aveuglément.

> **En production / DevOps** : dimensionnez d'abord la file et le nombre de workers, pas l'inverse. Un canal non borné entre un producteur réseau et un worker disque est une fuite mémoire programmée ; un canal borné transforme la surcharge en latence puis en refus contrôlé. Ne tenez jamais un verrou pendant un appel réseau ou une écriture disque : calculez hors verrou, puis publiez le résultat. En incident, un débit nul avec CPU faible oriente vers un deadlock ou une file pleine, pas vers un manque de CPU ; inspectez les stacks et `perf lock` avant d'ajouter des threads.

## 3.4 TP 3 — Pool de workers avec file bornée

**Objectif** : implémenter un pool de N workers qui consomment des tâches d'une file bornée, avec arrêt propre, gestion des erreurs et mesure de débit/contention.

**Lecture pas à pas du TP.** Commencez par le cas le plus simple : un `sync_channel(4)`, deux workers et dix tâches numérotées. Le producteur doit `drop(tx)` après la dernière tâche ; chaque worker boucle sur `rx.recv()` et s'arrête quand le canal est fermé. Vérifiez d'abord que le programme se termine sans `join` bloqué, puis remplacez la capacité par 1 et observez le producteur ralentir. Ensuite seulement ajoutez les métriques atomiques par worker et agrégez-les après `join` : vous devez pouvoir expliquer pourquoi un compteur global unique serait plus contentionné qu'un compteur par worker.

**Étape 1**. Définissez un type `Job` (par exemple une closure `Box<dyn FnOnce() + Send + 'static>` ou une énumération de tâches) et un pool avec `sync_channel` (ou `crossbeam`/`flume`) borné. Le producteur envoie des tâches ; les workers les exécutent. Prévoyez un message d'arrêt ou un mécanisme de fermeture (`drop(tx)` + `join`) ; évitez les boucles infinies qui empêchent le `join`.

**Étape 2**. Ajoutez les métriques : nombre de tâches traitées, temps d'attente dans la file, temps d'exécution, tâches en échec, taille courante de la file. Utilisez des `AtomicU64` par worker (ou par thread) et agrègez à la fin pour éviter la contention ; mesurez avec `perf stat`/`perf c2c` si disponible.

**Étape 3**. Provoquez la contention : comparez 1 verrou global autour de l'état partagé vs des shards par worker ; comparez un canal non borné vs borné avec un producteur rapide et des consommateurs lents (backpressure). Que se passe-t-il avec un canal non borné ? Comment le producteur est-il ralenti avec un canal borné ?

**Étape 4**. Testez les cas limites : file pleine, workers qui paniquent (récupérer l'erreur, ne pas bloquer le pool), arrêt pendant que des tâches sont en cours, producteur qui disparaît (`drop(tx)`), tâche très longue. Ajoutez un test de stress avec `loom` si vous écrivez un algorithme concurrent sans verrou (optionnel).

**Critères de réussite** : pas de deadlock, arrêt propre, backpressure effective, métriques cohérentes, et vous savez expliquer où se trouve la contention.

> **À savoir expliquer** : pourquoi `Rc` n'est pas `Send`, pourquoi un canal borné stabilise la mémoire mais pas la vitesse du consommateur, comment un deadlock se produit sans erreur du compilateur, et pourquoi un `AtomicUsize` global peut être plus lent que plusieurs compteurs locaux.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Programme bloqué au `join` | Worker en attente infinie, canal non fermé, tâche bloquante | Fermer les émetteurs, utiliser un signal d'arrêt, `join` avec timeout en test |
| Deadlock | Verrous pris dans un ordre différent, rappel sous verrou | Ordre global, éviter les rappels/IO sous verrou, `try_lock` |
| Débit qui n'augmente pas | Contention d'un verrou/compteur, faux partage, une seule file | Sharder, compteurs par thread, mesurer `perf c2c` |
| Panique dans un worker | `unwrap` sur une tâche, invariant violé | Gérer l'erreur par tâche, superviser, redémarrer proprement |
| `Rc`/`RefCell` non `Send` | Type non thread-safe utilisé entre threads | `Arc`/`Mutex`/canaux, ou rester sur un seul thread |

## 3.5 Vérifiez votre compréhension

1. Pourquoi `Rc<T>` n'est-il pas `Send`, et pourquoi `Arc<T>` l'est-il si `T: Send + Sync` ?
2. Quelle différence entre `thread::spawn` et `thread::scope` ?
3. Pourquoi un canal non borné peut-il être dangereux, et comment le borné applique-t-il la backpressure ?
4. Pourquoi un `AtomicUsize` global partagé peut-il être plus lent que plusieurs compteurs locaux ?
5. Pourquoi `Mutex` std peut-il être empoisonné, et que faire après une panique ?

**Éléments de réponse**

1. Parce que `Rc` utilise un compteur de références non atomique, ce qui provoquerait des data races entre threads :
    - `Arc` utilise des atomiques, et `T` doit être `Send + Sync` pour être partagé/sûr entre threads.

2. `spawn` exige `'static` car le thread peut survivre à la portée :
    - `scope` garantit que tous les threads sont joints avant la fin de la portée, permettant d'emprunter des données locales en toute sécurité.

3. Parce qu'un producteur plus rapide que les consommateurs fait croître la file jusqu'à épuiser la mémoire :
    - Un canal borné bloque (ou échoue selon l'API) quand il est plein, ce qui ralentit le producteur et stabilise la mémoire (backpressure).

4. Parce que tous les threads écrivent la même ligne de cache et le RMW atomique (lock xadd) sérialise et provoque des invalidations :
    - Des compteurs par thread/shard agrégés plus tard évitent cette contention.

5. Parce qu'une panique pendant qu'un thread détient le verrou laisse les données potentiellement incohérentes :
    - `lock()` renvoie alors `Err(PoisonError)`.
    - Décidez explicitement : propager l'erreur/redémarrer, ou récupérer les données après avoir vérifié/restauré l'invariant (pas de récupération aveugle).


> **À retenir**
> - **`Send`/`Sync` encodent la sûreté au type** ; les data races sont interdites en code sûr, mais les courses logiques restent votre responsabilité.
> - **Préférez la propriété, les canaux et les données immuables** ; verrous/atomiques pour ce qui doit être partagé.
> - **Borné = backpressure ; sharding = moins de contention ; sections critiques courtes = moins de blocages.**
> - **Testez les arrêts, les paniques et la charge**, pas seulement le cas nominal.

# Module 4 — Async, runtimes et I/O

> **Objectifs**
>
> - Comprendre `Future`, le polling, les wakers, `async`/`await` et le rôle d'un runtime.
> - Utiliser Tokio avec discernement : tâches, `spawn`, `select!`, timers, timeouts, annulation, `spawn_blocking`.
> - Concevoir des serveurs réseau avec limites, backpressure, gestion de la concurrence et arrêt propre.
> - Éviter les pièges : blocage du runtime, futures non pollés, cancellation non sûre, files non bornées, panics.
> - Réaliser le TP 4 : un serveur TCP line-based avec limites, timeouts et instrumentation.

**Durée** : 4 h · **Prérequis** : Modules 1-3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : comprendre les threads, `Send`/`Sync`, les canaux et `Result` (modules 2 et 3). Aucune expérience préalable de Tokio n'est nécessaire ; le module explique d'abord ce que fait `poll` avant de montrer `#[tokio::main]`.

Avant d'écrire `async fn`, fixez ces mots :

- **`Future`** : valeur paresseuse qui représente un calcul non terminé ; elle n'avance que lorsqu'on appelle `poll`.
- **`poll` / `Poll`** : méthode qui fait avancer un futur d'un cran et retourne `Poll::Ready(valeur)` ou `Poll::Pending`.
- **Waker** : mécanisme par lequel une ressource (socket, timer, canal) prévient le runtime qu'un futur en attente peut être repollé.
- **Runtime** : exécuteur qui poll les tâches prêtes, fournit le réacteur d'I/O, les timers et un pool de threads bloquants (`Tokio`, `async-std`, `smol`).
- **`async` / `.await`** : `async fn` compile en machine à états ; chaque `.await` est un point de suspension où le futur rend la main au runtime.
- **`Pin` / `Unpin`** : `Pin` garantit qu'un futur auto-référent ne bouge plus en mémoire ; la plupart des types ordinaires sont `Unpin`.
- **Tâche (`tokio::spawn`)** : unité indépendante confiée au runtime, qui exige `Send + 'static` et retourne un `JoinHandle`.
- **`join!` / `JoinSet`** : `join!` poll plusieurs futurs sur la même tâche ; `JoinSet` supervise un ensemble borné de tâches et récupère leurs erreurs ou paniques.
- **`spawn_blocking`** : déporte une opération bloquante vers un pool de threads dédié pour ne pas bloquer les workers async.
- **Annulation coopérative** : annuler un futur revient à le `drop` ; les ressources sont libérées par `Drop`, mais une opération partielle doit être rendue idempotente ou nettoyée.
- **Backpressure / budget** : canaux bornés, sémaphores et limites de concurrence bornent la mémoire ; une échéance globale borne la latence cumulée des appels.

**Analogie** : un `Future` est une **recette en plusieurs étapes** posée sur un comptoir. Le runtime est le cuisinier qui lit une étape (`poll`) ; si un ingrédient manque (`Pending`), il pose un minuteur (le waker) et passe à une autre recette au lieu de rester planté devant le four. `spawn_blocking` envoie les tâches qui bloquent vraiment (décongélation, appel à un fournisseur) à un second cuisinier, pour que le comptoir async continue de servir.

```text
main ──spawn──▶ tâche A : poll ──Pending──▶ waker enregistré
                   │                             │
                   └─▶ tâche B : poll ──Ready    │ événement I/O/timer
                                                 ▼
              runtime ◀── réveil ───────────────┘
                 │
                 └─▶ repoll tâche A ──▶ Ready(résultat)
```

Un `Future` n'est pas une tâche qui tourne en arrière-plan : c'est une **machine à états** qui ne fait rien tant qu'on ne la poll pas. Le runtime (Tokio, async-std, smol, etc.) appelle `poll()` sur les futures prêts, et le future enregistre un **Waker** pour être réveillé lorsqu'une ressource (socket, timer, canal) devient prête. Cette coopération signifie qu'un future qui bloque le thread (calcul long, I/O bloquante, verrou tenu longtemps) empêche les autres tâches du même runtime d'avancer : il faut déléguer à `spawn_blocking` ou à un pool dédié.

`async` décrit donc un **modèle d'exécution**, pas seulement une syntaxe. Le runtime fournit un ordonnanceur, des timers, des I/O non bloquantes et parfois plusieurs threads de travail ; spawner une tâche crée une unité indépendante que l'on peut annuler, attendre ou abandonner. L'**annulation** en Rust est coopérative et se produit quand un future est abandonné : toute opération partiellement commencée doit être conçue pour être interrompue sans laisser d'état incohérent (utiliser `select!` avec prudence, fermer les ressources dans `Drop`, éviter les effets de bord non idempotents).

Enfin, l'asynchrone ne supprime pas la **backpressure** : si un producteur va plus vite que le consommateur, les buffers et les canaux grossissent jusqu'à épuiser la mémoire. Les canaux bornés, les sémaphores, les limites de concurrence et les timeouts font partie du contrat. Le module aide à choisir entre threads, async et parallélisme CPU (Rayon), et à mesurer ce que l'on gagne réellement.

## 4.1 Ce qu'est un `Future`

Un `Future` est une valeur qui représente un calcul qui n'est pas encore terminé. Son trait central (simplifié) :

```rust
pub trait Future {
    type Output;
    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output>;
}
```

**Lecture pas à pas du trait.** `type Output` est le type de la valeur produite quand le calcul se termine. `poll` prend `Pin<&mut Self>` car un futur peut contenir des références vers ses propres champs : il ne doit pas être déplacé après le premier appel. `cx` porte le `Waker` que le futur doit conserver s'il retourne `Pending`, afin qu'une I/O ou un timer puisse le réveiller. Un appel à `poll` ne bloque jamais : il retourne soit une valeur prête, soit la main avec l'engagement « préviens-moi quand ça pourra avancer ». C'est ce contrat qui permet à un seul thread de gérer des milliers de connexions.

`Poll::Pending` signifie « pas prêt, réveille-moi quand ça peut avancer » ; le **waker** stocké dans `Context` permet au futur de notifier le runtime. `async fn` compile en une machine à états qui implémente `Future` ; chaque `.await` suspend le futur jusqu'à ce que le futur interne soit prêt. **Rien ne se passe tant que le futur n'est pas pollé** : un `async fn` appelé sans `.await` ou sans être confié à un runtime ne s'exécute pas (le compilateur émet un avertissement `unused_must_use`).

**Runtime** : fournit l'exécuteur (poll les tâches prêtes), le réacteur d'I/O (epoll/kqueue/IOCP), les timers et un pool de threads bloquants. Tokio, async-std, smol, Monoio, Glommio (thread-per-core) sont des runtimes ; leurs futures sont compatibles au niveau du trait, mais les I/O et timers dépendent du runtime. `#[tokio::main]` crée un runtime multi-thread par défaut ; `current_thread` exécute tout sur un thread (utile pour certaines charges, tests, `spawn_local`).

**Pourquoi async** : gérer un grand nombre de connexions concurrentes avec peu de threads, sans bloquer par I/O. Ce n'est pas une baguette magique : le CPU-bound reste à paralléliser avec des threads/Rayon, et une opération bloquante dans une tâche async bloque un worker (et donc toutes les tâches qui y sont planifiées). Utilisez `spawn_blocking` (Tokio) pour les appels bloquants (fichiers, `std::sync` long, bibliothèques C) ou un pool dédié.

**Pinning** : un futur peut contenir des références à lui-même (générateurs), donc il doit rester à une adresse stable une fois pollé ; `Pin<Box<...>>` ou `Box::pin` pour les futurs dynamiques, `tokio::spawn` exige `Send + 'static`. En pratique, avec `async`/`await` et Tokio, vous utilisez rarement `Pin` directement, mais vous le rencontrez dans les API bas niveau (Module 6).

Pour comprendre le coût d'un `async fn`, il faut voir ce que le compilateur génère : une `struct` anonyme qui contient l'état courant (les variables locales vivantes au point de suspension) et une implémentation de `Future` dont `poll` avance la machine à états jusqu'au prochain `.await` non prêt. Chaque `.await` est un point de suspension : le futur retourne `Poll::Pending` et rend la main au runtime, qui pourra poller d'autres tâches sur le même thread. Il n'y a pas de pile dédiée par tâche comme pour un thread OS : les variables vivantes sont stockées dans le futur, qui est souvent alloué sur le tas par `tokio::spawn` ou `Box::pin`. Un futur très gros (beaucoup de variables locales, gros tableaux) produit une tâche coûteuse à déplacer et à stocker ; découper en fonctions `async` plus petites ou `Box::pin` les parties lourdes peut aider, mais la vraie réponse est de mesurer et d'éviter les buffers inutiles dans les fonctions `async`.

### 4.1.1 Taille d'un futur et récursion asynchrone

Le futur généré par un `async fn` est un `enum` implicite dont chaque variante correspond à un point de suspension `.await` et contient les variables locales encore vivantes à cet endroit. Sa taille est donc dominée par le **maximum** de la taille des variables vivantes sur tous les états, plus le discriminant, et non par la somme des variables de la fonction. Une fonction `async` qui déclare un `[u8; 64 * 1024]` avant un `.await` produit un futur d'au moins 64 Kio, même si ce buffer n'est plus utilisé après ; `tokio::spawn` réservera alors cette taille sur le tas pour chaque tâche. Écrire `let buf = Box::new([0u8; 64 * 1024]);` réduit le futur à la taille d'un pointeur et déplace le coût vers une allocation explicite, ce qui peut être préférable pour des milliers de connexions. À l'inverse, découper les variables dans des blocs ou des fonctions `async` plus petites permet au compilateur de ne garder que ce qui traverse réellement un `.await`. Mesurez `size_of_val(&future)` quand une tâche est créée en masse : c'est un indicateur direct de la mémoire par connexion.

La récursion `async` illustre une contrainte de taille : `async fn f(n: u64) { if n > 0 { f(n - 1).await; } }` ne compile pas (`recursion in an async fn requires boxing`), car le futur contiendrait un futur de même type, de taille infinie. Il faut une indirection (`Box::pin(f(n - 1)).await`) ou une boucle `while`. Le même phénomène explique pourquoi les futurs ne sont pas `Unpin` en général : ils peuvent contenir des références à leurs propres champs, et `Pin` garantit qu'ils ne bougeront plus une fois pollés. Reconnaître cette structure aide à comprendre les erreurs de taille, de `Pin` et la nécessité de `Box::pin` dans les API récursives ou les types effacés (`Pin<Box<dyn Future<Output = T> + Send>>`).

Le runtime n'est pas un détail interchangeable : Tokio fournit un réacteur I/O basé sur `epoll`/`kqueue`/IOCP, des timers, un pool de threads de travail et un pool `spawn_blocking`. Un `async fn` qui appelle `std::fs::read` ou `std::thread::sleep` bloque le thread de travail, pas seulement la tâche : les autres tâches assignées à ce thread attendent. `spawn_blocking` déplace l'opération vers un thread dédié et retourne un `JoinHandle` asynchrone ; utilisez-le pour les fichiers bloquants, les bibliothèques C synchrones, les calculs longs ou les verrous standard tenus longtemps. À l'inverse, `tokio::sync::Mutex` est conçu pour être tenu à travers un `.await`, mais il est plus coûteux qu'un `std::sync::Mutex` ; n'utilisez un mutex async que si vous devez réellement garder le verrou pendant une attente asynchrone. Pour un calcul CPU long, `spawn_blocking` ou un pool Rayon dédié est préférable à une boucle qui appelle `yield_now().await` : le `yield` laisse le runtime respirer mais ne rend pas le calcul parallèle.

> **Erreur de débutant** : appeler `std::thread::sleep`, `std::fs::read`, une requête HTTP bloquante ou un calcul de plusieurs centaines de millisecondes directement dans une `async fn`. Le runtime ne peut pas préempter ce code : tous les workers occupés restent bloqués et la latence des autres connexions explose. Utilisez `tokio::time::sleep`, les API Tokio pour l'I/O, `spawn_blocking` pour les bibliothèques synchrones et un pool CPU dédié pour les calculs longs. Vérifiez aussi qu'un futur n'est pas stocké sans être attendu : sans `.await` ni `spawn`, il ne s'exécute jamais.

L'annulation est un autre point de conception : quand un `timeout` ou un `select!` abandonne une branche, le futur est simplement `drop`. Les destructeurs s'exécutent, mais une opération partielle (écriture commencée, transaction ouverte, fichier créé) peut rester dans un état intermédiaire. Un `TcpStream::read` annulé peut avoir consommé une partie des données ; un `write_all` annulé peut avoir écrit un préfixe. Pour les opérations critiques, préférez une tâche détachée avec un canal de résultat, une transaction idempotente, ou un protocole qui permet de reprendre. Les paniques dans une tâche `tokio::spawn` sont capturées dans le `JoinHandle` ; si vous ne l'attendez jamais, la panique peut passer inaperçue ou être seulement journalisée. Pour un serveur, surveillez les tâches, utilisez `JoinSet` pour attendre et collecter les erreurs, et prévoyez un arrêt propre sur SIGTERM : arrêter d'accepter, laisser un délai aux requêtes en cours, puis quitter.

## 4.2 Tokio en pratique

```rust
use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader};
use tokio::net::{TcpListener, TcpStream};
use tokio::time::{timeout, Duration};

async fn handle(stream: TcpStream) -> std::io::Result<()> {
    let (read, mut write) = stream.into_split();
    let mut lines = BufReader::new(read).lines();
    while let Some(line) = lines.next_line().await? {
        let resp = format!("echo: {line}\n");
        timeout(Duration::from_secs(2), write.write_all(resp.as_bytes())).await
            .map_err(|_| std::io::Error::new(std::io::ErrorKind::TimedOut, "write timeout"))??;
    }
    Ok(())
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let listener = TcpListener::bind("127.0.0.1:8080").await?;
    loop {
        let (stream, _) = listener.accept().await?;
        tokio::spawn(async move {
            if let Err(e) = handle(stream).await { eprintln!("connection error: {e}"); }
        });
    }
}
```

**Lecture pas à pas du serveur.** `#[tokio::main]` transforme `main` en fonction synchrone qui crée un runtime puis bloque sur le futur `async main`. `TcpListener::bind(...).await?` attend la liaison sans bloquer le thread ; l'opérateur `?` convertit une erreur d'I/O en retour propre. Dans la boucle, `accept().await` rend un `TcpStream` par client ; `tokio::spawn` déplace ce flux dans une tâche indépendante, qui exécute `handle`. Dans `handle`, `into_split()` sépare lecture et écriture pour permettre un `BufReader` sur la lecture ; `lines.next_line().await?` rend `None` à la fermeture du client et s'arrête. `timeout(...)` enveloppe `write_all` : si le client ne lit pas pendant deux secondes, le futur d'écriture est annulé et l'erreur est convertie en `TimedOut`. Ce code d'exemple n'a ni limite de lignes, ni sémaphore de connexions, ni arrêt propre : le TP 4 ajoute ces garde-fous.

**Points clés** :

- **`tokio::spawn`** : crée une tâche détachée ; une panique dans la tâche est récupérée par le `JoinHandle` (si vous l'attendez) ou journalisée par le runtime ; ne laissez pas des tâches errer sans supervision. Pour un serveur, chaque connexion = une tâche avec timeout et limites.
- **`timeout`** : enveloppe un futur et l'annule (drop) s'il dépasse la durée. **L'annulation en Rust est coopérative** : un futur annulé est simplement drop ; les ressources sont libérées par Drop, mais une opération en cours (écriture partielle, transaction) peut être laissée dans un état intermédiaire. Concevez vos opérations pour être annulables (idempotence, transactions, pas de ressources fuitées) ou utilisez `spawn` + canal pour les opérations critiques qui doivent se terminer.
- **`select!`** : attend le premier de plusieurs futurs ; les autres branches sont droppées (annulées) — attention aux futurs non annulables ou qui ont déjà progressé (par exemple `read` partiel). Utilisez des garde-fous (`biased;`, conditions, canaux de résultat) et testez l'annulation.
- **Canaux** : `tokio::sync::mpsc` (multi-producteur, un consommateur), `oneshot` (un message), `broadcast` (plusieurs consommateurs), `watch` (dernière valeur). Les versions `tokio::sync` sont asynchrones ; `std::sync::mpsc` bloquerait le runtime. Préférez des canaux **bornés** (`channel(capacity)`) pour la backpressure ; un canal non borné peut faire croître la mémoire sans limite.
- **`spawn_blocking`** : pour les opérations bloquantes (fichiers, `std::sync::Mutex` long, appels FFI, calculs longs) ; Tokio les exécute dans un pool de threads dédié. Ne bloquez jamais le runtime avec `std::thread::sleep` (utilisez `tokio::time::sleep`) ou une boucle CPU longue (découpez avec `yield_now().await` ou déportez dans un pool CPU).
- **Mutex async** : `tokio::sync::Mutex` si vous devez tenir le verrou à travers un `.await` ; sinon `std::sync::Mutex` est plus rapide et suffit (ne le tenez pas à travers `.await`). Les verrous std ne sont pas conscients du runtime ; les tenir trop longtemps bloque le worker.
- **Arrêt propre** : `tokio::signal::ctrl_c()` ou signaux Unix, `CancellationToken` (Tokio util), arrêt du `TcpListener`, attente des tâches en cours avec un timeout, fermeture des canaux. Un serveur bien élevé répond à SIGTERM, finit les requêtes en cours et libère les ressources.

### 4.2.1 `join!`, `spawn` et concurrence structurée

`tokio::join!(a, b)` poll les deux futurs sur la **même tâche** et rend un tuple de résultats ; pas de nouveau worker, pas d'exigence `Send + 'static`, et l'annulation de la tâche annule les deux branches. C'est l'outil adapté à deux appels I/O indépendants : les latences se recouvrent (`max(t1, t2)` au lieu de `t1 + t2`). En revanche, si l'un des futurs calcule longtemps ou bloque, l'autre ne progresse pas puisqu'ils partagent le thread. `tokio::try_join!` s'arrête à la première erreur et annule les branches restantes, avec les précautions d'annulation de `select!`.

`tokio::spawn` crée une tâche indépendante qui peut s'exécuter sur n'importe quel worker ; elle exige `Send + 'static` car le runtime peut la déplacer et la conserver après le retour de la fonction qui l'a lancée. Une panique dans une tâche `spawn` ne tue pas le runtime : elle est stockée dans le `JoinHandle` (`Err(JoinError)`) et, si personne ne l'attend, elle est généralement journalisée puis oubliée. `JoinSet` permet de lancer un nombre borné de tâches, d'attendre la première terminée (`join_next().await`) et de récupérer les erreurs ou paniques au fil de l'eau ; c'est le bon outil pour un fan-out contrôlé (par exemple interroger 20 shards avec au plus 8 requêtes en vol). Pour un serveur, la règle est de toujours savoir qui attend et qui supervise chaque tâche : une tâche détachée sans `JoinSet`, sans canal de résultat ni journal d'erreur est invisible en exploitation.

Le dimensionnement se calcule avec le temps de séjour : si chaque requête occupe un worker pendant 200 ms et que le runtime a 8 threads, le débit maximal théorique est `8 / 0,2 = 40` requêtes/s. Déporter l'opération dans `spawn_blocking` la retire du pool async, mais le pool bloquant a lui aussi une limite (`max_blocking_threads`, 512 par défaut dans Tokio), au-delà de laquelle les appels attendent. Si 1 000 requêtes/s appellent une fonction C bloquante de 100 ms, il faut environ `1000 × 0,1 = 100` threads bloquants simultanés : `spawn_blocking` n'est pas une ressource infinie.

## 4.3 Backpressure, limites et robustesse

Un serveur async sans limites peut accepter des milliers de connexions, accumuler des buffers et consommer toute la mémoire. Limitez :

- **Connexions simultanées** : `Semaphore` (Tokio) avec un nombre de permits ; acceptez puis attendez un permit avant de traiter, ou fermez/différez.
- **Taille des messages/lignes** : un `BufReader::lines()` sans limite peut lire une ligne infinie ; utilisez `read_until` avec une limite ou un codec avec taille max (`LengthDelimitedCodec` avec `max_frame_len`).
- **Files** : canaux bornés, rejet ou ralentissement en amont, timeouts d'écriture/lecture.
- **Temps de traitement** : timeouts par requête, limites de concurrence par client, budget de CPU.
- **Tâches** : nombre borné de tâches ou `JoinSet` avec limites ; ne spawn pas une tâche par message sans contrôle.

### 4.3.1 Budgets de temps et propagation

Un timeout par appel ne borne pas la latence d'une requête : trois services avec un timeout de 500 ms et deux essais atteignent 3 s au pire. Il faut raisonner en **budget global** : une échéance (`tokio::time::Instant::now() + Duration::from_secs(2)`) est fixée à l'entrée, chaque appel reçoit la durée restante (`deadline.saturating_duration_since(Instant::now())`), et les appels suivants sont abandonnés dès qu'elle est dépassée. Cette propagation évite qu'un service en difficulté ne consomme tous les workers de ses appelants ; on la combine avec un contexte de requête portant l'échéance et un identifiant de corrélation. `tokio::time::timeout` retourne `Elapsed` et **drop** le futur en cours : il ne tue pas une opération déjà partie sur un autre thread, comme un `spawn_blocking` ou une écriture réseau partielle. Une écriture critique doit donc s'appuyer sur une tâche supervisée ou accepter et journaliser une exécution après expiration.

Pour des tests déterministes, `tokio::test` avec `start_paused = true` et `tokio::time::advance` fait avancer l'horloge virtuelle sans attendre : un timeout de 30 s se teste en quelques millisecondes, à condition d'utiliser les primitives Tokio et non `std::thread::sleep`. Comptez les timeouts séparément des erreurs applicatives : leur hausse précède souvent les erreurs 500 et signale une saturation de queue.

**Erreurs** : distinguez les erreurs d'I/O transitoires (réessayer) des erreurs de protocole (fermer la connexion) ; journalisez sans secrets ; ne paniquez pas sur une entrée réseau invalide. Pour les tâches, surveillez les `JoinError` (panique ou annulation) et comptez-les.

**Tests** : Tokio fournit `#[tokio::test]`, `tokio::time::pause`/`advance` pour les timers (avec `test-util`), et `tokio::io::duplex` pour simuler un flux. Testez l'annulation, les timeouts, les messages partiels, les clients lents (backpressure) et l'arrêt. Les tests d'intégration peuvent lancer le serveur sur un port éphémère et utiliser un client.

> **En production / DevOps** : un serveur async se juge sur trois courbes sous charge : mémoire par connexion, latence p99 et nombre de tâches en vol. Bornez toujours la taille d'une ligne/trame, le nombre de connexions et la profondeur des canaux ; sans cela, un client lent suffit à épuiser la RAM. À l'arrêt, passez la readiness à échec, cessez d'accepter, drainez les requêtes dans le budget puis quittez : un `SIGTERM` qui tue le processus au milieu d'une écriture laisse des états partiels.

## 4.4 TP 4 — Serveur TCP line-based avec limites

**Objectif** : implémenter un serveur TCP qui lit des lignes, répond, et reste robuste face aux clients lents, aux lignes trop longues et aux arrêts.

**Lecture pas à pas du TP.** Commencez par le cas nominal : un client envoie `ping\n`, le serveur répond `echo: ping\n` puis attend la ligne suivante. Ajoutez ensuite `read_until(b'\n')` avec un buffer plafonné à 4 Kio et vérifiez qu'une ligne de 1 Mio est rejetée sans que la RSS augmente durablement. Ajoutez un `Semaphore` avant de lancer la tâche de connexion : la 101e connexion doit attendre ou être refusée selon votre politique, pas créer une tâche de plus. Terminez par un test d'arrêt sous charge : le listener s'arrête, les requêtes en cours ont leur budget, puis le processus quitte avec un code propre.

**Étape 1**. Implémentez le serveur avec Tokio : `TcpListener`, une tâche par connexion, `BufReader` avec `read_until(b'\n')` limité à 4 Ko, réponse `echo`, timeout de lecture (par exemple 30 s d'inactivité) et d'écriture (2 s). Comptez les connexions actives avec un `AtomicUsize` ou un `Semaphore` de 100 permits ; refusez ou attendez au-delà.

**Étape 2**. Ajoutez des métriques : connexions acceptées/actives/terminées, lignes traitées, erreurs, timeouts, octets ; exposez-les via un endpoint simple ou un log périodique. Utilisez des compteurs par tâche ou agrégés avec peu de contention.

**Étape 3**. Testez la robustesse : client qui envoie une ligne de 1 Mo (doit être rejetée sans exploser la mémoire), client lent qui n'écrit plus (timeout), client qui se ferme brutalement, arrêt SIGTERM (arrêter d'accepter, attendre les connexions en cours avec un délai, sortir). Vérifiez avec `ss`, `perf`, `/proc/<pid>/status` (RSS stable) et un test de charge simple (par exemple un script ou `wrk`/`hey` adapté).

**Étape 4**. Comparez une version avec canal non borné (tâches qui poussent vers un writer) et une version à canal borné : que se passe-t-il avec un client très lent ? Où est la backpressure ?

**Critères de réussite** : pas de blocage du runtime, mémoire bornée, timeouts effectifs, arrêt propre, métriques cohérentes, tests couvrant les cas limites.

> **À savoir expliquer** : pourquoi un `async fn` non attendu ne s'exécute pas, pourquoi une opération bloquante gèle les autres tâches du même worker, comment `timeout` annule un futur, et pourquoi un canal non borné peut faire exploser la mémoire malgré l'asynchrone.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Serveur qui gèle sous charge | Opération bloquante dans une tâche async | `spawn_blocking`, canaux, éviter `std::thread::sleep`, calculs longs |
| Mémoire qui explose | Connexions/files/buffers non bornés, lignes infinies | `Semaphore`, canaux bornés, limite de taille |
| Timeout qui n'annule pas l'opération | Opération non annulable ou spawnée séparément | Rendre l'opération annulable, utiliser un canal de résultat, gérer les ressources |
| `select!` laisse des messages perdus | Futur annulé après progrès | Éviter `select!` sur des reads partiels non annulables, utiliser des canaux/états |
| Tâche paniquée silencieuse | `JoinHandle` ignoré | Superviser, journaliser, compter les `JoinError` |
| Arrêt qui laisse des connexions | Aucun signal ni attente | `CancellationToken`, fermeture listener, drain avec timeout |

## 4.5 Vérifiez votre compréhension

1. Pourquoi un `async fn` sans `.await` ne s'exécute-t-il pas ?
2. Pourquoi une opération bloquante dans une tâche Tokio peut-elle bloquer tout le runtime ?
3. Comment fonctionne l'annulation d'un futur en Rust, et quels pièges cela crée-t-il ?
4. Pourquoi préférer un canal borné pour un serveur ?
5. Quand utiliser `tokio::sync::Mutex` plutôt que `std::sync::Mutex` ?

**Éléments de réponse**

1. Parce qu'un `async fn` retourne un `Future` paresseux : il ne fait rien tant qu'un runtime ne le poll pas :
    - Sans `.await` ou `spawn`, le futur est simplement droppé sans exécution.

2. Parce que le runtime exécute de nombreuses tâches sur un pool limité de threads :
    - Une opération bloquante (sleep, I/O bloquante, calcul long) occupe un thread worker et empêche les autres tâches de progresser.
    - Il faut `spawn_blocking` ou un pool dédié.

3. L'annulation est le drop du futur : le runtime cesse de le poller et Drop libère les ressources :
    - Pièges : opérations partielles (écritures, transactions) laissées dans un état intermédiaire, ressources non libérées si mal gérées, futurs non annulables ou partagés, `select!` qui annule des branches déjà avancées.

4. Parce qu'il applique la backpressure : le producteur attend quand la file est pleine, ce qui borne la mémoire et régule le débit :
    - Un canal non borné peut accumuler indéfiniment si le consommateur est plus lent.

5. Quand le verrou doit être tenu à travers un `.await` (par exemple pour protéger un état utilisé pendant une I/O asynchrone) :
    - Sinon `std::sync::Mutex` est plus rapide et suffit, à condition de ne pas le tenir à travers un point d'attente async.


> **À retenir**
> - **Future = machine à états paresseuse ; le runtime poll et réveille via wakers.**
> - **Ne bloquez jamais le runtime** : `spawn_blocking`, timers Tokio, découpage CPU.
> - **Annulation = drop coopératif** : concevez des opérations annulables et testez les timeouts/`select!`.
> - **Backpressure et limites** (Semaphore, canaux bornés, taille de message, timeouts) sont obligatoires pour un serveur robuste.

# Module 5 — Mémoire, performance et programmation systèmes

> **Objectifs**
>
> - Comprendre le layout des types Rust, `Vec`/`String`/`Box`/`Cow`, les allocations et les coûts cachés (clones, collect, formatage).
> - Choisir les bonnes structures : slices, itérateurs, small strings, buffers réutilisés, zéro-copie, `BufWriter`.
> - Mesurer : benchmarks reproductibles (Criterion), allocations, profiling (`perf`, flamegraph, `heaptrack`), micro-optimisations.
> - Utiliser `#[no_std]`, `#[repr]`, `inline`, `unsafe` contrôlé et `mmap`/I/O bas niveau avec discernement.
> - Réaliser le TP 5 : réduire les allocations et les temps d'un microbenchmark de parsing/traitement.

**Durée** : 4 h · **Prérequis** : Modules 1-4 · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : savoir utiliser `Vec`, `String`, références, itérateurs et `Result`. Comprendre `size_of` et la différence pile/tas aide, mais les ordres de grandeur sont rappelés dans le module.

Avant d'optimiser, fixez ces mots :

- **Layout** : taille, alignement et disposition des champs d'un type en mémoire. `repr(Rust)` peut réordonner ; `repr(C)` impose l'ordre pour la FFI.
- **Pile / tas** : la pile stocke les valeurs de taille connue (dont le triplet d'un `Vec`) ; le tas contient les buffers alloués dynamiquement.
- **Capacité / longueur** : `Vec` et `String` ont une longueur utile et une capacité réservée ; dépasser la capacité provoque une réallocation qui copie les éléments.
- **Slice / `&str`** : vue empruntée composée d'un pointeur et d'une longueur, sans allocation ni propriété.
- **`Box<T>`** : pointeur propriétaire vers une valeur sur le tas ; utile pour les types récursifs et les gros déplacements, mais chaque `Box` est une allocation.
- **`Cow<'a, T>`** : emprunte tant qu'aucune modification n'est nécessaire, puis clone en possédé (`to_mut()`), utile dans les parseurs et normalisations conditionnelles.
- **Itérateur paresseux** : chaîne d'adaptateurs (`map`, `filter`, `fold`) qui ne s'exécute qu'à la consommation ; `collect()` matérialise et alloue.
- **Zéro-copie** : produire des vues (`&str`, `&[u8]`, indices) sur un buffer d'entrée plutôt que de nouvelles chaînes.
- **Benchmark / `black_box`** : mesure reproductible avec warm-up, plusieurs essais et une barrière qui empêche le compilateur de supprimer le calcul.
- **Profilage** : mesure du temps par fonction et des événements matériels (`perf stat`, `perf record`, flamegraph) ou des allocations (`heaptrack`, `valgrind`, compteur global).
- **`no_std` / `unsafe`** : contexte sans bibliothèque standard (embarqué, noyau) et opérations dont le compilateur ne peut pas prouver les invariants ; chaque `unsafe` exige un contrat `SAFETY` et des tests ciblés.

**Analogie** : un `Vec` est une **étagère extensible** : la longueur dit combien de livres sont rangés, la capacité combien de places sont construites. Quand les livres dépassent la capacité, on déménage toute l'étagère vers une plus grande et on recopie chaque livre. Réserver la bonne capacité évite les déménagements ; réserver 1 000 places pour dix livres immobilise de la place pour rien. Une slice est une **fiche de lecture** (adresse du premier livre + nombre de livres) qui ne possède pas les livres.

```text
pile                                      tas
┌──────────────────────────────┐          ┌──────────────────────────┐
│ String : ptr ────────────────┼─────────▶│ buffer UTF-8 (capacité)  │
│          len | cap           │          │ [h e l l o ...          ]│
└──────────────────────────────┘          └──────────────────────────┘
&str : (ptr vers buffer, len) ──vue──────▶ même buffer, aucune copie
```

Comprendre la performance en Rust commence par le **layout mémoire** : un type possède une taille, un alignement et un ordre de champs qui déterminent les octets réellement déplacés. `Vec<T>` et `String` possèdent un buffer sur le tas et une capacité ; leur croissance réalloue et copie, donc réserver une capacité connue évite des mouvements inutiles. `Cow<'a, T>` représente une valeur empruntée ou possédée et permet de ne cloner que lorsqu'une modification est nécessaire ; les slices et `&str` sont des vues sans propriété, utiles pour éviter des copies.

Les **itérateurs** sont une abstraction à coût nul dans le bon cas : le compilateur peut les transformer en boucles optimisées, mais la chaîne d'adaptateurs et les closures capturent parfois plus que prévu. `Box<dyn Trait>` entraîne une allocation et une indirection ; `enum` ou génériques peuvent l'éviter. La **zéro-copie** consiste à prêter des vues sur un buffer plutôt qu'à allouer de nouvelles chaînes, à condition de maîtriser les lifetimes et la durée de vie du buffer source.

Le profilage doit précéder l'optimisation : temps CPU vs temps d'attente, allocations, cache misses, tailles de structures, contention, latence de queue. Les benchmarks reproductibles comparent des distributions et non une seule moyenne ; les microbenchmarks doivent être isolés des optimisations trop agressives et vérifiés en assembleur ou avec `perf`. Enfin, les contraintes systèmes (alignement, `no_std`, absence d'allocateur, ABI) changent les choix : le module montre comment mesurer le coût réel plutôt que de croire qu'une abstraction Rust est gratuite par principe.

## 5.1 Layout et coût des types

- **`#[repr(Rust)]`** (par défaut) : le compilateur peut réordonner les champs pour réduire le padding ; ne vous en servez pas pour l'ABI/FFI. **`#[repr(C)]`** pour l'interopérabilité C, **`#[repr(transparent)]`** pour un newtype sans surcoût, **`#[repr(u8)]`** etc. pour les enums à discriminant contrôlé.
- **Taille** : `size_of::<T>()`, `align_of::<T>()` ; les énumérations avec données peuvent être plus grandes qu'attendu (discriminant + payload), les `Option<&T>`/`Option<NonZeroU32>` bénéficient de la niche (pas de surcoût), mais pas les `Option<u32>` ordinaires (sauf niche). `enum` avec variantes de tailles très différentes → penser à `Box` pour la grande variante si la taille importe.
- **`Vec<T>`** : pointeur + capacité + longueur ; `push` peut réallouer (croissance amortie), `with_capacity`/`reserve` évitent les réallocations dans une boucle connue. `String` est un `Vec<u8>` UTF-8 ; concaténation dans une boucle → `String::with_capacity` + `push_str` ; `format!` alloue à chaque appel.
- **Slices** : `&[T]`/`&mut [T]`/`&str` sont pointeur + longueur (fat pointers), sans propriété ; les utiliser dans les API évite les copies et les génériques inutiles. `Vec::drain`, `retain`, `split_off`, `truncate` permettent de manipuler sans réallouer quand c'est possible.
- **`Box<T>`** : allocation tas + pointeur (taille d'un pointeur), utile pour les types récursifs, les gros types déplacés, les traits objets ; chaque `Box` est une allocation, coûteuse dans un hot path. `Box<[T]>`/`Box<str>` pour une taille fixe sans capacité.
- **`Cow<'a, T>`** : emprunte ou possède ; utile pour les parseurs, les transformations conditionnelles, les API qui évitent les copies. `to_mut()` clone si nécessaire.
- **`Rc`/`Arc`** : comptage de références (atomique pour `Arc`), allocation + surcoût ; `Arc` est indispensable pour le partage entre threads, mais chaque clone fait un `fetch_add` (contention possible). Préférez les références empruntées/indices quand la durée de vie le permet.
- **Small vectors/strings** (crates : `smallvec`, `arrayvec`, `compact_str`, `smol_str`) : stockent les petites valeurs inline pour éviter les allocations ; à utiliser quand les mesures montrent un bénéfice.

**Zéro-copie** : parser des `&[u8]`/`&str` en produisant des slices ou des indices au lieu de `String` ; utiliser `memchr`, `nom`, `winnow`, `bytes::Bytes` (références comptées sur des buffers réseau), `serde` avec `#[serde(borrow)]`/`Cow` pour désérialiser sans copier quand le format le permet (attention aux échappements et validations). Les API `AsRef<[u8]>`/`BufRead` évitent de forcer une allocation.

### 5.1.1 Coût réel de la croissance et du layout

La croissance d'un `Vec` double généralement la capacité à chaque réallocation (politique `RawVec`). Partir de zéro et pousser 1 000 000 d'éléments provoque une vingtaine de réallocations (capacités 4, 8, 16, …, 1 048 576) et recopie au total environ 2 millions d'éléments, soit deux fois le contenu final ; avec `Vec::with_capacity(1_000_000)`, il n'y a qu'une allocation et aucune recopie. Le coût est réel quand l'élément est gros (une structure de 128 octets : environ 256 Mio copiés inutilement) ou quand la collection est construite dans une boucle chaude. À l'inverse, réserver une capacité surestimée gaspille de la mémoire : un vecteur de 100 éléments réservé à 1 million occupe 8 Mio (ou plus selon la taille d'élément) jusqu'à sa libération. Estimez la taille finale, ou utilisez `size_hint` d'un itérateur (par exemple `iter.collect::<Vec<_>>()` s'en sert pour une partie de la réservation).

Le layout des éléments compte autant que le nombre d'allocations. Un `Vec<Enregistrement>` parcouru pour lire un seul champ charge en cache tous les autres ; un layout `SoA` (plusieurs `Vec` parallèles) ou un tableau d'indices améliore la localité. Une structure `u8, u64, u8` occupe 16 octets en `repr(Rust)` réordonné contre 24 en `repr(C)` : sur 10 millions d'entrées, l'écart représente 80 Mo. Mesurez les défauts de cache (`perf stat -e cache-misses,LLC-load-misses`) avant de réorganiser : un gain de 30 % sur la mémoire se traduit directement quand le traitement est limité par la bande passante.

## 5.2 Itérateurs, allocation et formatage

Les itérateurs sont paresseux et composables (`map`, `filter`, `fold`, `find`, `zip`, `chunks`, `windows`) ; bien écrits, ils se compilent souvent en boucles efficaces. Pièges : `collect()` alloue une collection (parfois nécessaire) ; `collect::<Vec<_>>()` dans une boucle chaude alloue à chaque itération ; `format!` alloue ; `to_string()`/`clone()` sur des chaînes dans un hot path. Préférez :

- écrire dans un buffer réutilisé (`String`/`Vec` avec `clear()` puis `push_str`/`extend`) ;
- utiliser `std::fmt::Write` pour formater dans un `String` sans `format!` temporaire ;
- itérer sur des références (`iter()`), éviter `.clone()` pour satisfaire le borrow checker ;
- utiliser `std::io::BufWriter`/`BufReader` pour les I/O, et des buffers de taille adaptée ; `write!` sur un `BufWriter` plutôt que `println!` dans une boucle ;
- attention à `println!` qui verrouille stdout à chaque appel et peut être lent/contention ; pour les logs, utilisez une bibliothèque (`tracing`, `log`) avec filtrage et échantillonnage.

### 5.2.1 Itérateurs et I/O tamponnée

Un itérateur bien écrit ne coûte rien à l'exécution : `v.iter().filter(|x| **x > 10).map(|x| x * 2).sum::<i32>()` se compile en une boucle sans allocation, car les adaptateurs génériques s'inlinent et se fusionnent. Chaque `collect()` matérielise en revanche une collection et alloue ; `collect::<Vec<_>>()` dans une boucle interne est un signal à vérifier. `iter()` prête des références et laisse le compilateur optimiser, tandis que `into_iter()` consomme la collection et peut réutiliser son buffer. Les bornes (`v[i]`) restent vérifiées, mais le compilateur élimine souvent la vérification dans `for x in &v` ; `get_unchecked` doit être réservé à un profil qui montre ce coût. Les chaînes avec `zip`, `rev` ou certaines fermetures peuvent empêcher la vectorisation : comparez avec une boucle indexée sur les données réelles.

L'I/O non tamponnée domine souvent une boucle apparemment légère. Chaque `println!` acquiert le verrou de `stdout` et effectue une écriture ; 100 000 lignes de 40 octets peuvent générer 100 000 appels système, alors qu'un `BufWriter` de 8 Kio n'en fait que quelques centaines. `BufReader` regroupe de même les lectures et `read_line` évite un `read` par ligne. Trop petit, le tampon multiplie les appels système ; trop grand, il gaspille la mémoire par connexion et retarde les petits messages. 8 à 64 Kio est un point de départ courant pour des lignes réseau, à ajuster selon la taille des messages et le nombre de connexions.

**Mesurer les allocations** : `valgrind --tool=massif`, `heaptrack`, `dhat`, ou un allocateur global de comptage en test (wrapper autour de `System` avec `AtomicUsize` et `#[global_allocator]`) ; `criterion` pour les benchmarks, `perf stat`/`perf record`, `flamegraph` (`cargo flamegraph`). Ne mesurez pas avec `println!` dans la boucle ; séparez le warm-up, utilisez `std::hint::black_box` pour éviter les optimisations excessives, et répétez.

Voici un compteur d'allocations minimal, prêt à copier dans un binaire de test ou un exemple Cargo :

```rust
use std::alloc::{GlobalAlloc, Layout, System};
use std::sync::atomic::{AtomicUsize, Ordering};

struct Compteur;
static ALLOCS: AtomicUsize = AtomicUsize::new(0);
static OCTETS: AtomicUsize = AtomicUsize::new(0);

unsafe impl GlobalAlloc for Compteur {
    unsafe fn alloc(&self, layout: Layout) -> *mut u8 {
        ALLOCS.fetch_add(1, Ordering::Relaxed);
        OCTETS.fetch_add(layout.size(), Ordering::Relaxed);
        System.alloc(layout)
    }
    unsafe fn dealloc(&self, ptr: *mut u8, layout: Layout) {
        System.dealloc(ptr, layout);
    }
}

#[global_allocator]
static A: Compteur = Compteur;

fn main() {
    let avant = ALLOCS.load(Ordering::Relaxed);
    let mut sortie = String::with_capacity(64);
    for i in 0..1000 {
        use std::fmt::Write;
        let _ = write!(sortie, "{i},");
    }
    let apres = ALLOCS.load(Ordering::Relaxed);
    println!("allocations: {}, octets demandés: {}, sortie: {}",
        apres - avant, OCTETS.load(Ordering::Relaxed), sortie.len());
}
```

**Lecture pas à pas du compteur.** `Compteur` implémente `GlobalAlloc` en déléguant à `System` : chaque `alloc` incrémente d'abord les deux compteurs atomiques avec `Relaxed`, puis appelle l'allocateur système. `#[global_allocator]` installe cette implémentation pour tout le binaire. Dans `main`, `let avant` capture le compteur juste avant la boucle ; `String::with_capacity(64)` réserve un buffer, puis `write!(sortie, "{i},")` utilise `std::fmt::Write` pour ajouter les nombres sans créer de `String` temporaire par itération. `apres - avant` doit rester petit (souvent zéro allocation dans la boucle) ; si vous remplacez `write!` par `format!`, le compteur augmente à chaque tour. Le `println!` final alloue lui-même après la mesure, ce qui ne fausse pas la différence.

Ce compteur mesure les appels à l'allocateur global, pas la mémoire résidente réelle : il ignore les `mmap` directs, la fragmentation et les allocations faites par le système avant `main`, et il ajoute lui-même un coût atomique qui peut fausser un benchmark très court. Il est néanmoins excellent pour comparer deux versions d'un parseur (par exemple `Vec<String>` contre `Vec<&str>`), car il rend visible chaque `to_string()`, `format!` ou `collect()` dans une boucle. Pour un benchmark de temps, utilisez `std::hint::black_box` autour de l'entrée et du résultat, faites un warm-up, mesurez plusieurs itérations et comparez des médianes ; pour une mesure de mémoire, `heaptrack` ou `valgrind --tool=massif` donnent une vue des allocations et des pics. Rappelez-vous que le compilateur peut supprimer un calcul dont le résultat n'est pas utilisé : `black_box` empêche cette optimisation, mais ne remplace pas une charge réaliste.

> **Erreur de débutant** : conclure « zéro-copie = plus rapide » ou « `with_capacity` = plus rapide » sans mesurer. Une version zéro-copie peut ajouter des branches, compliquer le code et perdre la vectorisation ; une capacité surestimée gaspille la mémoire et peut faire échouer une allocation. De même, un benchmark sans `black_box`, sans warm-up et sur une seule exécution mesure surtout le bruit. Écrivez d'abord la version naïve correcte, mesurez allocations et temps, puis ne gardez que les optimisations qui déplacent réellement le profil.

## 5.3 Systèmes : `no_std`, `mmap`, I/O, unsafe contrôlé

- **`#![no_std]`** : pour l'embarqué, les noyaux, les bibliothèques sans allocation ; nécessite `core`/`alloc`, un panic handler, et souvent une cible personnalisée. `#[no_main]`, `#[panic_handler]`, `global_allocator` sont des points d'entrée à connaître. Rust standard reste la norme pour les services ; `no_std` est un outil pour les contextes contraints.
- **`mmap`/`io_uring`** : via crates (`memmap2`, `io-uring`, `nix`, `rustix`) ou FFI ; attention aux invariants `unsafe` (mapping valide, fichier non tronqué, alignements, durée de vie, SIGBUS), aux permissions, aux TLB/`madvise`, et à la portabilité. `rustix`/`nix` offrent des wrappers sûrs pour beaucoup d'appels système ; vérifiez la couverture et les versions.
- **`unsafe` contrôlé** : accès à des pointeurs/FFI, `transmute` (à éviter presque toujours), `from_raw_parts`, `get_unchecked` (après vérification de borne), `ManuallyDrop`. Chaque utilisation doit avoir un commentaire `// SAFETY:` expliquant pourquoi les invariants sont respectés ; testez avec Miri (détecte UB dans le code testé), ASan/UBSan en nightly pour la FFI, et fuzzing.
- **`#[inline]`** : laissez le compilateur décider ; `#[inline(always)]` peut augmenter la taille et le temps de compilation ; `#[cold]` pour les chemins d'erreur, `#[inline(never)]` pour les mesures. Vérifiez l'assembleur avant de micro-optimiser.
- **Panique et `panic = "abort"`** : en `no_std`/embarqué, ou pour réduire la taille ; en service, `panic = "unwind"` permet de rattraper (`catch_unwind`, tâches Tokio) mais ajoute du code et du coût. Ne comptez pas sur `catch_unwind` pour la logique normale ; documentez le comportement en cas de panique.
- **LTO, codegen-units, target-cpu** : `lto = "thin"/true`, `codegen-units = 1`, `-C target-cpu=native` (ou un CPU baseline pour la portabilité) peuvent améliorer les performances ; à mesurer et à documenter dans la CI (binaire non portable si `native`). Attention à la reproductibilité et à la sécurité du build.

### 5.3.1 Lire un profil avant d'optimiser

`perf stat` répond d'abord à « où part le temps ? » : `task-clock` et `context-switches` distinguent un programme CPU-bound d'un programme qui attend ; `instructions` et `cycles` donnent l'IPC, un IPC très bas signalant des blocages mémoire ou des branches imprévues ; `cache-misses`, `branch-misses` et `page-faults` orientent vers le layout, les branchements ou l'allocation. Un IPC de 0,4 avec beaucoup de `LLC-load-misses` sur un parcours de `Vec` suggère un accès irrégulier ou un layout trop gros ; un IPC élevé avec peu de misses oriente vers du calcul pur. `perf record -g` et un flamegraph montrent les fonctions chaudes, `perf annotate` vérifie si les bornes, divisions ou appels subsistent. `strace -c` complète pour les appels système : un nombre élevé de `read`/`write`/`futex` pointe vers une I/O non tamponnée ou une contention invisible dans un profil CPU.

Pour les benchmarks, distinguez temps total et latence : un harnais qui mesure la moyenne masque les queues de latence ; en production, regardez médiane, p99 et p999, et évitez la *coordinated omission* (ne pas compter l'attente des requêtes non encore émises). Fixez la charge, la taille des données, les threads, le mode `--release`, faites un warm-up et plusieurs essais pour donner une dispersion. `criterion` fournit médianes et intervalles ; un harnais maison suffit avec `Instant`, `black_box` et plusieurs milliers d'itérations, à condition de ne pas chronométrer du code éliminé par le compilateur.

> **En production / DevOps** : un service HFT se juge sur la latence de queue (p99/p999) et la stabilité de la mémoire, pas sur la moyenne d'un microbenchmark. Mesurez les allocations par requête et la RSS sous charge ; une baisse du temps CPU peut être annulée par une hausse des défauts de cache ou de la variabilité. Les options `target-cpu=native`, LTO et les allocations sur mesure augmentent le risque de build non reproductible : documentez-les dans la CI et fournissez un binaire par architecture.

## 5.4 TP 5 — Benchmark et réduction des allocations

**Objectif** : partir d'une implémentation naïve d'un parseur/traitement (par exemple parser des lignes CSV en `Vec<String>`), la mesurer, puis réduire les allocations et le temps.

**Lecture pas à pas du TP.** Gardez la sortie de la version naïve comme oracle : chaque optimisation doit produire exactement les mêmes lignes, y compris sur les lignes vides, les champs entre guillemets et les nombres invalides. Mesurez d'abord le nombre d'allocations par ligne et le temps total sur un fichier de taille réaliste ; remplacez ensuite `Vec<String>` par `Vec<&str>` ou un itérateur de champs empruntés, puis vérifiez que les allocations chutent et que la sortie reste identique. Ne passez à `unsafe` ou à un parseur manuel que si le profil montre que les bornes ou les conversions dominent, et prouvez-le par un test de propriété ou de fuzzing.

**Étape 1 — Baseline**. Écrivez la version naïve : lit un fichier ou un buffer, découpe en `Vec<String>`/`Vec<Vec<String>>`, calcule une somme/filtre, écrit un résultat. Mesurez avec `criterion` (ou un harnais simple avec `Instant` et `black_box`) sur des entrées de tailles variées, et comptez les allocations avec un allocateur de test ou `heaptrack`. Notez le temps, la mémoire et le nombre d'allocations.

**Étape 2 — Zéro-copie**. Remplacez les `String` par des slices empruntant le buffer d'entrée (ou `Bytes`/`&str`), utilisez `split`/`split_once`/`memchr`, évitez `collect` inutile, parsez les nombres directement depuis `&str` (`parse` ou parseur manuel), réutilisez les buffers de sortie. Comparez les allocations et le temps. Expliquez les différences.

**Étape 3 — Profiling**. Utilisez `perf record`/`flamegraph` pour trouver la fonction chaude, `perf annotate`/`cargo asm` pour vérifier les divisions, allocations, branches, bornes (`get_unchecked` seulement après mesure et preuve de borne). Testez `target-cpu=native` (sur une machine dédiée) et l'effet des options de compilation. Documentez ce qui a réellement amélioré les performances.

**Étape 4 — Robustesse**. Ajoutez des tests de propriété/fuzzing (`proptest`, `cargo-fuzz`) pour comparer la version optimisée à la version naïve sur des entrées aléatoires (mêmes résultats, y compris erreurs). Vérifiez qu'aucune optimisation n'a introduit de panique sur des entrées invalides.

**Critères de réussite** : vous avez une mesure avant/après reproductible, une réduction documentée des allocations, aucune régression de correction (tests/fuzzing), et vous savez expliquer chaque optimisation.

> **À savoir expliquer** : pourquoi un `Vec` réalloue et copie ses éléments, quand `Cow` évite une copie, pourquoi `black_box` est nécessaire dans un benchmark, et pourquoi Miri/sanitizers ne prouvent pas l'absence de tous les bugs.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Benchmark trop optimisé/supprimé | Résultat inutilisé, compilation constante | `black_box`, résultat imprimé, regarder l'assembleur |
| Allocations inattendues | `format!`, `clone`, `collect`, `to_string` dans une boucle | Buffers réutilisés, `write!`, slices, `Cow` |
| Version zéro-copie plus lente | Complexité accrue, branches, manque de vectorisation | Mesurer sur charges réelles, simplifier, profiler |
| `unsafe` provoque Miri/sanitizer | Invariants violés, aliasing, bornes | Corriger ou revenir au safe, ajouter tests |
| Binaire `native` non portable | `target-cpu=native` | CI multi-cibles, baseline documenté, build par architecture |

## 5.5 Vérifiez votre compréhension

1. Pourquoi `Vec::with_capacity` peut-il améliorer les performances, et quand est-ce inutile ?
2. Pourquoi `Cow` est-il utile dans un parseur, et quels pièges de durée de vie/échappement ?
3. Pourquoi `Box<dyn Trait>` dans une boucle chaude peut-il coûter cher ?
4. À quoi sert `black_box` dans un benchmark ?
5. Pourquoi `unsafe` doit-il être accompagné de tests Miri/sanitizers, et que ne détectent-ils pas ?

**Éléments de réponse**

1. Parce qu'il évite les réallocations multiples pendant la croissance de la collection :
    - Inutile si la capacité par défaut suffit pour peu d'éléments ou si la collection est petite/rare, et une capacité surestimée gaspille la mémoire.

2. Parce qu'il permet d'emprunter l'entrée sans copie et de posséder seulement quand une transformation est nécessaire :
    - Pièges : durée de vie liée au buffer d'entrée, échappements (JSON, CSV) qui nécessitent une copie, types qui ne peuvent pas emprunter (données générées), et complexité accrue.

3. Parce que chaque appel passe par une vtable (indirection) et empêche souvent l'inlining et les optimisations inter-types :
    - De plus, allouer un `Box` par élément ajoute une allocation et une indirection mémoire.

4. Pour empêcher le compilateur de supprimer ou de plier le calcul mesuré (participe à la mesure sans que le résultat soit optimisé) :
    - Il force une barrière d'optimisation.

5. Parce que Miri détecte une partie des comportements indéfinis (aliasing, OOB, données non initialisées, UB dans le code exécuté) et ASan/UBSan détectent des erreurs en FFI/C sur les chemins testés
    - Ils ne prouvent pas l'absence de bugs, ne couvrent pas tous les chemins et ne détectent pas les courses logiques ou les erreurs de spécification.


> **À retenir**
> - **Layout, `Vec`/`String`, `Cow`, slices** : comprenez les coûts avant de micro-optimiser.
> - **Mesurez les allocations et le temps** avec des harnais reproductibles et des profils ; optimisez ce qui domine.
> - **Zéro-copie et buffers réutilisés** sont souvent les plus gros gains dans les parseurs et services.
> - **`unsafe` = invariants + commentaires + tests (Miri, sanitizers, fuzzing)** ; ne l'utilisez que quand c'est justifié.

# Module 6 — Unsafe, FFI, Pin et interopérabilité

> **Objectifs**
>
> - Comprendre les invariants que Rust garantit en code sûr et les responsabilités que `unsafe` transfère au programmeur.
> - Écrire et auditer des blocs `unsafe` corrects : pointeurs bruts, `MaybeUninit`, `from_raw_parts`, `ManuallyDrop`, `transmute` (à éviter).
> - Comprendre `Pin`, `Unpin` et l'auto-référence, et pourquoi les futurs et certains objets FFI les utilisent.
> - Interopérer avec C : ABI, types, chaînes, callbacks, erreurs, mémoire, build (cc, bindgen), `extern "C"`, `#[no_mangle]`.
> - Tester et sécuriser : Miri, ASan/UBSan, fuzzing, revue des invariants et frontières de confiance.

**Durée** : 5 h · **Prérequis** : Modules 1-5.

## 6.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : maîtriser ownership, emprunts, `Result`, `Box` et les bases de la compilation Rust (modules 1 à 5). Savoir lire une signature C et comprendre ce qu'est une ABI aide, mais les conventions essentielles sont rappelées.

Avant d'écrire `unsafe`, fixez ces mots :

- **Comportement indéfini (UB)** : situation où le programme n'a plus de sémantique garantie (accès hors bornes, lecture non initialisée, aliasing invalide, panique à travers une ABI C). Les symptômes peuvent apparaître très loin de la faute.
- **Invariant de sûreté** : condition que le code sûr attend et que le code `unsafe` doit garantir (pointeur valide, aligné, initialisé, durée de vie suffisante, unicité d'emprunt).
- **Bloc `unsafe`** : autorise une opération que le compilateur ne peut pas vérifier, sans désactiver le borrow checker ni le vérificateur de types.
- **Pointeur brut / provenance** : `*const T` ou `*mut T` porte une adresse et l'allocation d'origine ; il peut être nul ou invalide et ne se déréférence que sous contrat.
- **`MaybeUninit<T>`** : emplacement mémoire non initialisé ; on ne peut lire `T` qu'après l'avoir entièrement initialisé, surtout pour les types à niches.
- **`ManuallyDrop<T>` / `mem::forget`** : empêchent le destructeur automatique ; utiles pour transférer la propriété à une API externe, dangereux si l'on oublie de libérer ou si l'on libère deux fois.
- **`Pin` / `Unpin`** : `Pin` garantit qu'une valeur auto-référencée ne bouge plus ; `Unpin` indique qu'un type peut être déplacé sans casser ses références internes.
- **ABI / `#[repr(C)]`** : convention d'appel et disposition des types à la frontière avec C. Les types Rust comme `String` ou `Vec` ne sont pas compatibles tels quels.
- **`CString` / `CStr`** : chaîne C terminée par un octet nul ; `CString` possède, `CStr` emprunte une vue.
- **Callback / `user_data`** : fonction `extern "C"` appelée par C, qui reçoit un pointeur opaque vers l'état Rust ; une panique ne doit jamais traverser la frontière.
- **Miri / ASan / UBSan / fuzzing** : outils complémentaires pour détecter l'UB, les erreurs mémoire et les entrées malformées, sans garantir l'absence de tout bug.

**Analogie** : `unsafe` est un **passage de douane**. Le compilateur contrôle tout ce qui circule dans la zone sûre, mais à la frontière vous signez une déclaration : « ce pointeur est aligné et vivant », « cette allocation appartient à C », « cette callback ne panique pas ». Le commentaire `// SAFETY:` est la déclaration douanière ; sans lui, le contrôleur ne peut pas savoir pourquoi l'opération est valide. La FFI ajoute une seconde frontière : les deux pays n'ont pas les mêmes règles de mémoire et de panique, donc chaque transfert de propriété doit être documenté.

```text
code sûr ──▶ API sûre (wrapper) ──▶ bloc unsafe + SAFETY ──▶ ABI C / données brutes
                                     │
                                     ├─ pointeur valide, aligné, vivant
                                     ├─ initialisation et unicité prouvées
                                     └─ panique rattrapée avant la frontière

propriété à la frontière :
Rust alloue  ──into_raw──▶ C utilise ──from_raw──▶ Rust libère
C alloue     ──foo_new───▶ C utilise ──foo_free──▶ C libère
```

`unsafe` ne désactive pas les règles du langage : il autorise un bloc à réaliser des opérations que le compilateur ne peut pas vérifier, à condition que le programmeur garantisse un ensemble d'**invariants de sûreté**. Un bloc `unsafe` est donc un contrat local : quelles hypothèses doivent être vraies (pointeur non nul et aligné, donnée initialisée, absence d'aliasing, durée de vie valide, thread-safety) et qui en est responsable. Le commentaire de sécurité qui accompagne le bloc n'est pas une formalité : il documente le raisonnement que les outils automatiques ne peuvent pas faire.

Les **pointeurs bruts** (`*const T`, `*mut T`) ne portent ni durée de vie ni garantie d'aliasing ; les convertir en références exige de prouver que l'objet est vivant, aligné, initialisé et qu'aucune référence incompatible n'existe. **`Pin`** répond à un problème précis : garantir qu'une valeur ne sera plus déplacée en mémoire, ce qui est nécessaire pour les futures auto-référents et certaines structures liées à des adresses stables. `ManuallyDrop` et `mem::forget` contrôlent la destruction mais peuvent fuir des ressources ; ils servent surtout à transférer une propriété à une API externe.

La **FFI** ajoute une frontière de langage et d'ABI : types `#[repr(C)]`, conventions d'appel, propriété des allocations, codes d'erreur, callbacks qui doivent respecter `UnwindSafe`/pas de panique à travers la frontière, et gestion des threads. Le module recommande de réduire la surface `unsafe` au minimum, d'encapsuler chaque contrat dans une API sûre, et de vérifier avec Miri, sanitizers, tests et fuzzing. Un `unsafe` non testé n'est pas une optimisation, c'est une dette de sécurité.

## 6.1 Ce que signifie `unsafe`

En Rust, le code sûr garantit l'absence de comportement indéfini (UB : data races, accès hors bornes, lectures non initialisées, aliasing invalide, etc.). `unsafe` permet d'effectuer certaines opérations que le compilateur ne peut pas vérifier, sans désactiver le vérificateur de manière globale. Un bloc `unsafe` peut appeler des fonctions `unsafe`, déréférencer des pointeurs bruts, accéder à des champs `union`, utiliser `transmute`, `from_raw_parts`, `get_unchecked`, implémenter des traits `unsafe` (`Send`, `Sync`), etc.

**Un bloc `unsafe` n'est pas un checked-out magique** : le compilateur continue de vérifier le borrow checker, les types et les lifetimes. Vous devez garantir les **invariants de sûreté** (safety invariants) que le code sûr attend. Chaque bloc doit avoir un commentaire `// SAFETY:` expliquant pourquoi les conditions sont remplies ; une API `unsafe fn` doit documenter ses préconditions dans une section `# Safety` (et Clippy `missing_safety_doc` le rappelle).

La bonne façon de raisonner est de distinguer **ce que le compilateur prouve** et **ce que vous devez prouver**. Le compilateur garantit qu'une référence valide ne pointe pas vers un objet détruit, que deux `&mut` ne s'aliassent pas en code sûr, que les accès indexés sont dans les bornes, que les types sont correctement alignés et que les threads ne partagent pas de données non `Sync`. Un pointeur brut (`*const T`, `*mut T`) peut être nul, non aligné, pendant ou pointer vers de la mémoire non initialisée : le compilateur ne sait rien de sa validité, et le déréférencement est `unsafe`. Un bloc `unsafe` est donc une promesse que **vous** faites au compilateur : « les conditions que tu ne peux pas vérifier sont vraies ici ». Si la promesse est fausse, le comportement indéfini peut se manifester bien plus tard, dans du code sûr qui consomme la valeur, ou être « optimisé » de façon surprenante par LLVM. Une bonne API Rust ne demande pas à l'appelant de faire confiance à un pointeur sans contrat : elle encapsule l'`unsafe` dans une petite fonction qui valide ou documente ses préconditions, et expose une interface sûre (`&[T]`, `Result`, itérateur) au reste du programme.

Deux règles pratiques limitent les dégâts. Premièrement, concentrez l'`unsafe` dans un module ou une crate dédiée, avec des tests Miri/sanitizers et une revue explicite ; ne dispersez pas des blocs `unsafe` dans le code métier. Deuxièmement, écrivez les invariants sous forme de commentaires `// SAFETY:` et de tests : par exemple, « `len` est la taille réelle de l'allocation et les `len` éléments sont initialisés », « `ptr` provient de `Box::into_raw` et n'est utilisé qu'une fois », « la callback ne peut pas paniquer et ne rappelle pas le même module ». Si vous ne pouvez pas formuler l'invariant précisément, c'est souvent que l'abstraction est trop basse et qu'il faut utiliser une bibliothèque ou une API sûre à la place. Pour les conversions de types, préférez `from_le_bytes`, `bytemuck`, `TryFrom` ; pour les buffers non initialisés, `MaybeUninit` exige de suivre l'initialisation élément par élément et de ne jamais créer de référence vers des octets non initialisés, même en lecture.

**Exemples typiques** :

```rust
// SAFETY: ptr est non nul, aligné et pointe vers un u32 valide passé par FFI.
let value = unsafe { *ptr };

// SAFETY: slice est issue d'une allocation valide de len éléments initialisés.
let slice = unsafe { std::slice::from_raw_parts(ptr, len) };
```

**`transmute`** : change le type sans conversion ; à éviter presque toujours (tailles, niches, validité des énumérations, ordre des bits). Pour convertir des octets en type, utilisez `from_ne_bytes`/`from_le_bytes`, `bytemuck` (avec ses traits `Pod`/`Zeroable` vérifiés), ou des constructeurs explicites. `transmute` peut créer des valeurs invalides (par exemple un `bool` à 2, une référence nulle, un `enum` hors variante) → UB immédiat, même sans utilisation.

> **Erreur de débutant** : utiliser `transmute` pour convertir `&[u8]` en structure, `usize` en pointeur ou `Vec<T>` en `Vec<U>` « pour éviter une copie ». Les tailles, l'alignement, la validité des bits et les niches ne sont pas vérifiés ; le compilateur peut déjà considérer la valeur comme invalide avant votre première lecture. Préférez `from_le_bytes`, `TryFrom`, `bytemuck` avec ses traits vérifiés, ou un constructeur explicite. De même, ne créez pas une référence `&T` vers une donnée non alignée ou non initialisée : utilisez un pointeur brut ou une slice d'octets.

**`MaybeUninit<T>`** : pour les données non initialisées (FFI, buffers, `Vec::set_len` après écriture). Ne lisez jamais une `MaybeUninit` non initialisée (sauf en `&[u8]` de bytes via `assume_init_ref` de `[MaybeUninit<u8>]`), et assurez-vous que le type n'a pas de niche qui rendrait une valeur non initialisée invalide. `Vec::from_raw_parts`/`set_len` exigent que les éléments soient initialisés et que la capacité/allocateur correspondent exactement.

**`ManuallyDrop`** : empêche le drop automatique quand vous transférez la propriété à une API ou que vous gérez la destruction vous-même ; un oubli de drop explicite fuit la ressource, un double drop est UB.

**Pointeurs bruts** : `*const T`, `*mut T` ; peuvent être nuls, non alignés, pendants (déréférencement UB). Créez les références seulement quand les conditions de validité/aliasing/durée de vie sont assurées ; ne créez pas deux `&mut` aliasés, même temporairement. `NonNull<T>` pour un pointeur non nul ; `ptr::addr_of!`/`addr_of_mut!` pour prendre l'adresse d'un champ sans créer de référence (utile pour les unions/structs non initialisées).

### 6.1.1 Provenance, `MaybeUninit` et transfert de propriété

Un pointeur brut porte une **provenance** : il n'est valide que pour l'allocation dont il est issu et pour les accès autorisés par l'opération qui l'a créé. Miri modélise ces règles avec Stacked Borrows/Tree Borrows et signale des accès qui « marchent » sur l'architecture mais violent le modèle mémoire de Rust : utiliser un pointeur après avoir créé une référence `&mut` sur la même allocation, ou calculer un pointeur par `offset` hors de son allocation. La conséquence pratique est que les pointeurs bruts ne se manipulent pas comme des entiers : conservez-les associés à une seule allocation, ne mélangez pas plusieurs pointeurs dérivés du même `Box` pour écrire concurremment, et repassez par les API standard dès que possible.

Le motif le plus courant en code bas niveau est de construire une valeur non initialisée puis de la remplir avant de l'exposer. `MaybeUninit<T>` indique au compilateur que les octets peuvent être arbitraires ; écrire dans `MaybeUninit` ne crée pas de référence, et `assume_init()` n'est autorisé qu'après initialisation complète du type. Pour un type avec niches (référence, booléen, enum), lire des octets non initialisés comme `T` est immédiatement UB, même si la valeur n'est jamais utilisée. Voici deux opérations correctes et leurs contrats :

```rust
use std::mem::MaybeUninit;

fn main() {
    // SAFETY: on écrit une valeur entière avant de l'assumer.
    let mut brut = MaybeUninit::<u32>::uninit();
    brut.write(0xdead_beef);
    let valeur = unsafe { brut.assume_init() };
    assert_eq!(valeur, 0xdead_beef);

    // Transfert de propriété à travers un pointeur brut, sans fuite.
    let boite = Box::new([1u8, 2, 3]);
    let brut_ptr = Box::into_raw(boite);
    // SAFETY: le pointeur vient de Box::into_raw, n'a pas été libéré,
    // et aucune autre référence n'existe pendant la reprise.
    let boite = unsafe { Box::from_raw(brut_ptr) };
    assert_eq!(*boite, [1, 2, 3]);
}
```

**Lecture pas à pas du bloc.** Pour `MaybeUninit`, `MaybeUninit::<u32>::uninit()` réserve un emplacement sans valeur valide ; `brut.write(0xdead_beef)` initialise l'emplacement sans créer de référence. `assume_init()` est `unsafe` car il promet que les quatre octets sont désormais initialisés et valides pour `u32` ; l'assertion vérifie la valeur avant toute utilisation. Pour le `Box`, `Box::into_raw(boite)` transfère la propriété au pointeur brut sans libérer l'allocation. Entre `into_raw` et `from_raw`, personne d'autre ne doit créer de référence ni libérer le pointeur. `Box::from_raw(brut_ptr)` reprend exactement la même allocation et la même disposition, puis le `Box` la libère à la fin de `main`. Ne remplacez jamais `from_raw` par un `drop` manuel ou par `free` : ce serait une double libération ou un mauvais allocateur.

`Box::into_raw` et `Box::from_raw` doivent toujours être appariés ; entre les deux, le pointeur est la seule propriété et l'allocation reste vivante même si la fonction retourne tôt. Pour `Vec`, `from_raw_parts(ptr, len, cap)` exige que `ptr` vienne de l'allocateur de `Vec`, que `len <= cap`, que les `len` premiers éléments soient initialisés et que `cap` corresponde à la capacité réelle ; `set_len` exige les mêmes conditions pour les nouveaux éléments. Une erreur sur ces invariants provoque UB, souvent bien après l'appel (au drop ou à la réallocation suivante). `ManuallyDrop` est l'outil symétrique quand on veut empêcher le destructeur de libérer ce qu'une API externe vient de prendre en charge.

## 6.2 `Pin`, `Unpin` et auto-référence

`Pin<P>` garantit que la cible d'un pointeur ne bouge pas (sa veille) tant que le pin existe. Pourquoi ? Certains futurs (`async`) peuvent contenir des références vers leur propre contenu (générateurs auto-référencés) ; déplacer un tel futur invaliderait ces références. `Pin` empêche de déplacer la valeur (via les API immobilières) pour les types qui ne sont pas `Unpin`.

- **`Unpin`** : la plupart des types ordinaires (sans auto-référence) l'implémentent automatiquement ; pour ceux-là, `Pin<&mut T>` ne restreint pas réellement les opérations (`T: Unpin` permet `Pin::into_inner`). Les futurs `async` générés peuvent ne pas être `Unpin` ; `Box::pin(future)` ou `tokio::spawn` gèrent cela.
- **API** : `Pin::new(&mut x)` exige `P: DerefMut, P::Target: Unpin` ; pour un conteneur `Pin<Box<T>>`, vous pouvez `Box::pin(x)` sans exiger `Unpin`. Utilisez `pin!` (macro) ou `Box::pin`, et `Pin::as_mut()` pour repiner.
- **`Future::poll`** prend `Pin<&mut Self>` ; une implémentation manuelle doit faire attention à ne pas déplacer les champs auto-référencés. Avec `async`/`await`, le compilateur gère la majeure partie ; vous rencontrez `Pin` en écrivant des futurs/combinators/streams bas niveau ou des structures auto-référencées. Les `unsafe` liés à `Pin` (projection) sont délicats : utilisez des crates (`pin-project`, `pin-project-lite`) plutôt que de réimplémenter la projection.

**Contrat de `Pin` et projection.** `Pin<P>` ne protège pas magiquement n'importe quel type : il interdit le déplacement à travers un `Pin` seulement parce que les API qui créent un `Pin` exigent `T: Unpin` (cas sûr, où le déplacement est sans conséquence) ou sont `unsafe` (`Pin::new_unchecked`, avec pour contrat que la valeur ne bougera plus). `Pin::into_inner` exige `T: Unpin` ; `Pin::get_mut` aussi ; pour accéder à un champ d'un type épinglé non `Unpin`, il faut une **projection** qui préserve l'épinglage. La faire à la main avec `Pin::new_unchecked` est délicat car il faut garantir que les champs épinglés ne sont jamais déplacés, même lors d'un `Drop` ou d'un remplacement partiel du parent ; les crates `pin-project`/`pin-project-lite` génèrent cette projection et vérifient les conditions à la compilation. En pratique, on n'écrit de code `Pin` manuel que pour des primitives de runtime ou des wrappers FFI qui exposent une adresse stable à du code C ; dans tout autre cas, `Box::pin` et les macros de projection suffisent. Le prix de cette garantie est une contrainte d'API : `tokio::spawn` demande `Send + 'static`, et un futur qui emprunte des données locales ne peut pas être envoyé sur une tâche ainsi ; `thread::scope` n'a pas d'équivalent async, il faut soit posséder les données (`Arc`), soit rester dans la tâche parente avec `join!`.

**FFI et `Pin`** : les objets C peuvent contenir des pointeurs vers eux-mêmes ou être enregistrés après leur création ; si un callback ou un handle conserve l'adresse, la valeur ne doit pas être déplacée (ou doit être allouée sur le tas). Documentez la durée de vie et la stabilité de l'adresse.

## 6.3 Interopérabilité C

**ABI et types** : `extern "C"` pour les fonctions appelées depuis/depuis C ; `#[no_mangle] pub extern "C" fn ...` pour exporter. Les types FFI doivent être `#[repr(C)]` (ou `#[repr(transparent)]`) et ne pas contenir de types Rust non FFI (String, Vec, références avec lifetimes, enums sans repr). Utilisez les types C exacts (`c_int`, `c_char`, `size_t` via `std::ffi`/`core::ffi`, `libc`/`nix`), et vérifiez tailles/alignements sur les plateformes cibles.

**Chaînes** : `CString`/`CStr` pour les chaînes C (NUL-terminées) ; attention à l'UTF-8 et aux octets invalides ; `String` n'est pas NUL-terminé ; `&str` n'est pas compatible tel quel avec `char*` sans conversion et sans garantir la durée de vie. `CString::new` peut échouer si le contenu contient un octet nul ; ne perdez pas le propriétaire avant l'appel.

**Mémoire et propriété** : définissez clairement qui alloue et qui libère. Un pointeur retourné par une bibliothèque C doit être libéré par la fonction de libération correspondante, jamais par `drop` de Rust, sauf API explicite (par exemple `foo_free`). Si Rust allocates pour C (`Box::into_raw`, `CString::into_raw`), la libération doit correspondre (reprendre le `Box`/`CString` via `from_raw` et drop). Ne mélangez pas les allocateurs (`malloc`/`free` vs allocateur Rust) sans garanties. Fournissez des fonctions de destruction pour les ressources opaques.

**Callbacks** : `extern "C" fn` (pas de closure capturante) ; passer un pointeur `void*`/`user_data` et convertir en pointeur typé dans le callback avec les bonnes précautions. Les paniques à travers une frontière `extern "C"` sont UB (ou abort selon Rust) : ne laissez jamais une panique traverser ; enveloppez dans `catch_unwind`, ou utilisez `extern "C-unwind"` seulement si l'ABI C le supporte et que vous comprenez les conséquences. Les locks (`Mutex`) et le runtime async ne doivent pas être traversés par des callbacks C sans précaution (réentrance, threads).

### 6.3.1 Callbacks : `user_data` et frontière de panique

Un callback C typique reçoit un pointeur `void*` fourni à l'enregistrement (`user_data`) et des arguments scalaires. Côté Rust, le callback doit être un `extern "C" fn` (une fermeture capturante ne peut pas être convertie en pointeur de fonction C) ; l'état est passé via `user_data`, alloué et libéré par l'appelant, avec un contrat clair sur sa durée de vie et son alignement. Le pointeur doit rester valide jusqu'au désenregistrement, ce qui interdit de le créer depuis une variable locale qui sort de portée avant que C n'ait fini d'appeler. Une panique dans le callback ne doit jamais remonter à travers l'ABI C : rattrapez-la à l'intérieur avec `catch_unwind` et renvoyez un code d'erreur ou journalisez-la. Le code suivant illustre les deux points :

```rust
use std::ffi::c_void;
use std::panic::{catch_unwind, AssertUnwindSafe};

extern "C" fn traiter(user_data: *mut c_void, valeur: i32) {
    let resultat = catch_unwind(AssertUnwindSafe(|| {
        // SAFETY: l'appelant C garantit que user_data pointe vers un i32
        // vivant pour toute la durée de l'appel.
        let accumulateur = unsafe { &mut *(user_data as *mut i32) };
        if valeur == 0 {
            panic!("valeur interdite");
        }
        *accumulateur += valeur;
    }));
    if resultat.is_err() {
        eprintln!("callback: panique rattrapée, valeur ignorée");
    }
}

fn main() {
    let mut accumulateur = 0i32;
    let pointeur = (&mut accumulateur as *mut i32) as *mut c_void;
    traiter(pointeur, 5);
    traiter(pointeur, 0);
    assert_eq!(accumulateur, 5);
}
```

**Lecture pas à pas du callback.** `extern "C" fn traiter` utilise l'ABI C et ne capture aucun environnement : C ne saurait pas quoi mettre dans une closure capturante. `user_data: *mut c_void` est le seul canal pour retrouver l'état Rust ; le commentaire `SAFETY` énonce que l'appelant garantit un `i32` vivant et non aliasé pendant l'appel. `catch_unwind(AssertUnwindSafe(...))` rattrape la panique provoquée par `valeur == 0` avant qu'elle ne traverse la frontière C. Les deux appels de `main` montrent le cas normal (`5`) et le cas d'erreur (`0`) : `accumulateur` reste à `5`, et aucune panique n'atteint l'appelant. Si `traiter` était appelé depuis plusieurs threads, `user_data` ne suffirait plus : il faudrait protéger l'état par un `Mutex` ou garantir l'appel sur un seul thread.

Le callback est déclaré `extern "C"` et ne capture rien ; l'état vit dans `accumulateur`, que `main` garde vivant pendant les appels. Si `traiter` était appelé depuis un autre thread, il faudrait garantir l'absence de course sur `accumulateur` (par exemple via un `Mutex` ou en n'appelant que depuis le thread propriétaire). Enfin, la signature doit correspondre exactement à celle attendue par C (`c_int`, `size_t`, `c_void`), et les codes de retour doivent être documentés pour que C sache distinguer succès, erreur d'entrée et panique rattrapée.

**Erreurs** : conventions C (code de retour, `errno`, pointeur d'erreur) ; ne perdez pas le contexte. `std::io::Error::last_os_error()` pour `errno` ; pour les bibliothèques, lisez la doc. Si une bibliothèque C appelle une callback qui panique, c'est votre responsabilité de rattraper.

### Exemple complet C et Rust

Plutôt qu'un fragment, voici un exemple minimal compilable qui appelle une fonction C depuis Rust. Créez un répertoire de travail avec les deux fichiers suivants :

```c
/* petit.c */
#include <stdint.h>

int32_t addition(int32_t a, int32_t b) {
    return a + b;
}
```

```rust
// src/main.rs
#[link(name = "petit")]
extern "C" {
    fn addition(a: i32, b: i32) -> i32;
}

fn main() {
    // SAFETY: addition est une fonction C pure, sans état ni pointeur,
    // et les entiers i32 ont la même ABI que int32_t sur la cible.
    let resultat = unsafe { addition(2, 3) };
    println!("2 + 3 = {resultat}");
}
```

Compilez et exécutez depuis la racine du répertoire :

```bash
gcc -O2 -fPIC -c petit.c -o petit.o
ar rcs libpetit.a petit.o
rustc --edition=2021 src/main.rs -L . -l petit -o demo_ffi
./demo_ffi
```

**Lecture pas à pas des commandes.** `gcc -O2 -fPIC -c petit.c -o petit.o` compile le C en objet position-independent sans le lier. `ar rcs libpetit.a petit.o` crée l'archive statique que l'éditeur de liens Rust pourra consommer. `rustc ... -L . -l petit` demande à Rust de chercher `libpetit.a` dans le répertoire courant et de lier la bibliothèque `petit` ; `#[link(name = "petit")]` dans le source porte la même information. `./demo_ffi` exécute le binaire et doit afficher `2 + 3 = 5`. Si le linker dit `cannot find -lpetit`, vérifiez le nom exact de l'archive et le `-L` ; si le symbole est introuvable, inspectez `nm libpetit.a` et la signature `extern "C"`.

La sortie attendue est `2 + 3 = 5`. Trois points rendent cet exemple sûr pour ce cas précis : la fonction C ne manipule que des entiers par valeur (pas de pointeurs, pas de chaînes, pas de callbacks), la signature Rust correspond exactement à l'ABI C (`i32` ↔ `int32_t`), et aucune ressource n'est allouée ou libérée à travers la frontière. Dès que vous passez des pointeurs, des chaînes ou des callbacks, le contrat devient beaucoup plus délicat : il faut définir qui possède la mémoire, jusqu'à quand un pointeur reste valide, comment une erreur C est renvoyée et comment empêcher une panique Rust de traverser `extern "C"`. En pratique, exposez toujours une petite API Rust sûre au-dessus de la frontière et gardez les appels `unsafe` dans ce module ; pour un projet Cargo, `build.rs` avec la crate `cc` compile `petit.c`, `bindgen` génère les déclarations et `cargo test` exécute les tests d'intégration. Attention à la cible : sur 32 bits ou une architecture différente, `i32`/`int32_t` restent compatibles, mais `usize`, `long` ou les enums peuvent changer de taille ; utilisez `core::ffi::c_int`, `c_char`, `c_void` et vérifiez les tailles avec `std::mem::size_of`.

**Outils** :

- `bindgen` : génère les bindings à partir des en-têtes C (build.rs), avec `allowlist_*`, `layout_tests`, `derive_*` ; vérifiez les types générés, en particulier les callbacks et les unions.
- `cc` : compile du C/C++ dans un build script ; `cxx` pour une interopérabilité C++ plus sûre (types partagés, `UniquePtr`, `CxxString`, ponts explicites).
- `cbindgen` : génère des en-têtes C pour une bibliothèque Rust exportée (`cdylib`/`staticlib`).
- `cargo-about`/`cargo-deny` pour les licences/advisories, `cargo-semver-checks` pour l'API.

**Sécurité** : la frontière FFI est une frontière de confiance. Validez les pointeurs, les tailles, les chaînes, les codes de retour ; ne faites pas confiance aux données venant de C (et inversement, C ne fait pas confiance à Rust). Utilisez des wrappers sûrs autour des fonctions `unsafe` (une API Rust qui expose des garanties) et concentrez l'`unsafe` dans un petit module testé.

**Tests** : Miri ne peut pas exécuter les appels FFI/C ; utilisez ASan/UBSan (nightly `-Z sanitizer=address`/`undefined`), Valgrind, fuzzing à la frontière (entrées C et Rust), tests d'intégration avec la bibliothèque réelle et vérification des fuites (Valgrind/ASan/LSan). Testez les cas d'erreur, les pointeurs nuls, les tailles nulles, les chaînes invalides, les callbacks réentrants.

> **En production / DevOps** : isolez l'`unsafe` dans une petite crate ou un module avec une API sûre, des commentaires `SAFETY` et une couverture Miri/sanitizers. Une mise à jour de bibliothèque C ou de bindings peut changer l'ABI, les tailles de types ou le comportement en cas d'erreur : épinglez la version, testez sur la cible réelle et gardez un test de fumée qui exerce la frontière. En CI, activez ASan/UBSan pour la FFI ; Miri ne voit pas le code C.

> **À savoir expliquer** : la différence entre `unsafe` et « code non vérifié », pourquoi `transmute` peut créer une valeur invalide sans être utilisée, comment `Box::into_raw`/`from_raw` transfèrent la propriété, pourquoi une panique ne doit pas traverser `extern "C"`, et ce que `Pin` empêche exactement.

## 6.4 Vérifiez votre compréhension

1. Pourquoi `transmute` est-il particulièrement dangereux, même sans utiliser la valeur obtenue ?
2. Quelle est la différence entre `ManuallyDrop` et `mem::forget` ?
3. Pourquoi `Pin` existe-t-il, et pourquoi la plupart des types sont-ils `Unpin` ?
4. Qui doit libérer un pointeur alloué par une bibliothèque C ? Et un `CString::into_raw` ?
5. Pourquoi une panique traversant une frontière `extern "C"` est-elle un problème ?

**Éléments de réponse**

1. Parce que `transmute` peut produire une valeur invalide pour le type cible (booléen hors 0/1, référence nulle, enum hors variante, niches) ce qui est immédiatement un comportement indéfini, indépendamment de son utilisation ultérieure
    - Il ignore aussi les tailles et l'alignement.

2. `mem::forget` consomme la valeur et empêche son drop (fuite volontaire ou transfert vers FFI) :
    - `ManuallyDrop` enveloppe la valeur et empêche le drop automatique, mais vous pouvez toujours utiliser/dropper explicitement via `ManuallyDrop::drop` ou `into_inner`.
    - Les deux peuvent fuir si mal utilisés
    - `ManuallyDrop` est plus contrôlable dans les structures.

3. Parce qu'un futur ou une structure auto-référencée peut contenir des pointeurs vers ses propres champs :
    - Déplacer la valeur invaliderait ces pointeurs.
    - `Pin` empêche le déplacement (via les API pertinentes) pour les types non-`Unpin`.
    - La plupart des types ne contiennent pas d'auto-références, donc implémentent automatiquement `Unpin`.

4. Un pointeur alloué par une bibliothèque C doit être libéré par la fonction de libération fournie par cette bibliothèque (ou selon sa documentation), pas par l'allocateur Rust.
    - Un `CString::into_raw` doit être repris par `CString::from_raw` (ou libéré par le mécanisme prévu) car la mémoire vient de l'allocateur Rust.

5. Parce que l'ABI C ne prévoit pas le déroulement (unwinding) des paniques Rust :
    - Traverser la frontière peut provoquer un comportement indéfini ou un abort.
    - Il faut rattraper (`catch_unwind`) ou garantir l'absence de panique dans le code appelé depuis C.


> **À retenir**
> - **`unsafe` = contrat d'invariants** : commentaire `SAFETY`, API `unsafe` documentée, tests ciblés.
> - **Évitez `transmute` ; utilisez `MaybeUninit`, `ManuallyDrop`, `bytemuck`, conversions explicites.**
> - **`Pin` pour les données auto-référencées** (futurs, FFI avec adresse stable) ; laissez les macros/crates gérer la projection.
> - **FFI : ABI claire, propriété de la mémoire sans ambiguïté, callbacks sans panique, frontière validée et testée.**

# Module 7 — Sécurité, supply chain et chaîne d'outils

> **Objectifs**
>
> - Sécuriser la chaîne de build et les dépendances : Cargo.lock, audit, licences, vulnérabilités, crates malveillantes, build scripts.
> - Écrire du code Rust résistant : validation des entrées, gestion des secrets, crypto via bibliothèques éprouvées, erreurs sûres, permissions.
> - Utiliser les outils : `cargo audit`, `cargo deny`, `cargo vet`/`cargo crev`, `cargo fuzz`, Miri, sanitizers, Clippy, `cargo-geiger`.
> - Organiser la CI/CD : builds reproductibles, tests multi-cibles, SBOM, signatures, déploiement minimal.
> - Comprendre les menaces spécifiques à Rust et les limites des outils.
> - Réaliser l'audit de sécurité d'un projet (lien avec le TP 6).

**Durée** : 4 h · **Prérequis** : Modules 1-6.

## 7.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : savoir créer un projet Cargo, lire un `Cargo.toml` et lancer `cargo build`, `cargo test` et `cargo tree`. Les notions de CI, de conteneur et de variables d'environnement sont utiles pour la seconde moitié du module.

Avant d'auditer un projet, fixez ces mots :

- **Chaîne d'approvisionnement (supply chain)** : ensemble des dépendances, outils, scripts de build, registres et workflows qui produisent un artefact. Une faille dans un maillon compromet le binaire final.
- **`Cargo.lock` / `--locked`** : le lockfile fige les versions exactes ; `--locked` échoue si Cargo devrait le modifier, ce qui garantit que la CI teste exactement les versions relues.
- **Avis RustSec / `cargo audit`** : base de vulnérabilités connues dans les crates ; `audit` compare le lockfile aux avis, mais ne voit que ce qui est publié.
- **`cargo deny`** : politique configurable (avis, licences, sources, versions multiples) dans `deny.toml`.
- **Yank / typosquatting** : une version yankée n'est plus proposée aux nouvelles résolutions ; le typosquatting publie un nom proche d'un crate populaire.
- **`build.rs` / proc-macro** : code exécuté pendant la compilation avec les droits de l'utilisateur ou du runner CI ; surface d'attaque majeure.
- **Feature unification** : les features Cargo sont additives et fusionnées pour un même build ; une feature activée par une dépendance peut en activer une autre chez un voisin.
- **`cargo vet` / `cargo crev`** : curation et attestations de revue humaine des versions de dépendances.
- **SBOM / provenance** : inventaire des composants et preuve du commit/workflow ayant produit un artefact (SLSA, signatures Sigstore).
- **Build reproductible** : mêmes entrées et mêmes options produisent les mêmes octets, vérifiable par comparaison de hashes.
- **DoS / bombe de désérialisation** : entrée qui provoque une allocation, une récursion ou un temps de calcul disproportionné (longueur 32 bits, JSON profond, zip qui se décompresse 1000:1).
- **Secret / `zeroize` / `secrecy`** : valeur sensible qui ne doit pas apparaître dans les logs, l'environnement, les core dumps ou les copies mémoire ; `zeroize` efface, `secrecy` masque `Debug` et restreint l'accès.
- **AEAD / nonce** : chiffrement authentifié (AES-GCM, ChaCha20-Poly1305) ; un nonce ne doit jamais être réutilisé avec la même clé.

**Analogie** : un projet Rust est une **cuisine de traiteur** qui livre des repas à des clients. Les crates sont les fournisseurs, `Cargo.lock` est le bon de commande exact, `build.rs` est un livreur qui entre dans la cuisine pendant la préparation, et le SBOM est la liste des lots servis. Une serrure sur la porte d'entrée ne sert à rien si un fournisseur compromis ajoute un ingrédient pendant la cuisson : il faut contrôler les fournisseurs, les livraisons et la traçabilité des plats sortis.

```text
développeur ──▶ Cargo.toml/Cargo.lock ──▶ registre / dépôt Git
                                             │
                                    build.rs + proc-macros
                                             ▼
CI (runner, secrets, cache) ──▶ compilation ──▶ binaire + SBOM + signature
                                                   │
                                                   ▼
                                      déploiement (moindre privilège)
```

Une application Rust dépend de dizaines ou centaines de crates, chacune avec ses propres dépendances, scripts de build et macros procédurales. La **supply chain** ne se limite donc pas aux vulnérabilités connues : un crate peut être malveillant, un mainteneur peut être compromis, une version peut changer de comportement, et un `build.rs` ou une macro procédurale s'exécute pendant la compilation avec accès au système de fichiers et au réseau selon l'environnement. Le fichier `Cargo.lock` fixe les versions exactes ; encore faut-il l'auditer et le mettre à jour volontairement.

Les outils complètent cette lecture : `cargo audit`/`cargo deny` signalent les avis et les licences, l'analyse de dépendances montre l'arbre, la curation et les délais d'adoption réduisent le risque de typosquatting ou de version piégée, et l'épinglage par hash/commit est utile pour les dépôts critiques. Les tests de sécurité ne suffisent pas : **fuzzing** cherche des crashs et des invariants, Miri/sanitizers cherchent les erreurs mémoire et de concurrence, et les tests de propriétés vérifient des comportements. La cryptographie doit venir de bibliothèques éprouvées, avec des clés gérées hors du code.

Enfin, la chaîne de build fait partie du périmètre : CI, runners, caches, secrets, publication, signatures. Une dépendance compromise dans un job qui détient un jeton de publication peut transformer une bibliothèque en porte d'entrée. Le module relie donc **choix des dépendances**, **outillage de vérification**, **gestion des secrets** et **séparation des identités** dans une même démarche de moindre privilège.

## 7.1 Menaces sur un projet Rust

Rust élimine de nombreuses classes de bugs (débordements mémoire, UAF, data races en code sûr), mais pas :

- **dépendances compromises** : typosquatting, mainteneur malveillant, compte piraté, `build.rs` exécutant du code à la compilation, proc-macros malveillantes ;
- **vulnérabilités dans les dépendances** (crates C/C++ via FFI, bibliothèques crypto, parseurs) ;
- **logique applicative** : validation insuffisante, autorisation, injection, désérialisation, courses logiques, déni de service ;
- **`unsafe`/FFI** : UB, fuites, contournement des invariants ;
- **secrets** : dans le code, les logs, les variables d'environnement, les binaires, les core dumps ;
- **chaîne d'outils** : toolchain compromise, `rustup`/plugins, registre, build non reproductible, artefacts non signés ;
- **déploiement** : conteneur sur-privilégié, images de base vulnérables, ports exposés, fichiers de config faibles.

Le code sûr réduit la surface mais ne remplace pas la revue de sécurité, les tests et le durcissement.

## 7.2 Dépendances et build

**Cargo.lock** : pour les applications (binaires), committez `Cargo.lock` et utilisez `--locked` en CI pour garantir des versions exactes. Pour les bibliothèques, `Cargo.lock` n'est pas publié/consommé de la même manière, mais l'audit des dépendances reste nécessaire. Épinglez les versions (`=x.y.z` seulement si nécessaire), évitez les dépendances inutiles, préférez les crates maintenues et à surface réduite.

**`cargo audit`** : compare `Cargo.lock` aux avis (RustSec Advisory Database) et signale les vulnérabilités connues ; intégrez-le en CI, avec une politique pour les exceptions (`audit.toml`). Il ne détecte que les avis connus : absence de vulnérabilité signalée ≠ sûreté.

**`cargo deny`** : politique complète : avis (advisories), licences autorisées/interdites, sources autorisées (registre, git), doublons de versions, dépendances inutilisées ; configuration dans `deny.toml`. Utile en CI pour bloquer les régressions de licence/sécurité.

Un `deny.toml` minimal, prêt à adapter, ressemble à ceci :

```toml
[advisories]
yanked = "deny"
ignore = [
    # "RUSTSEC-2024-0000", # exception datée et justifiée dans la revue
]

[licenses]
allow = ["MIT", "Apache-2.0", "BSD-3-Clause", "ISC", "Unicode-3.0"]
confidence-threshold = 0.93

[bans]
multiple-versions = "warn"
wildcards = "deny"

[sources]
unknown-registry = "deny"
unknown-git = "deny"
allow-registry = ["https://github.com/rust-lang/crates.io-index"]
```

Vérifiez les versions de commandes : selon la version de `cargo-deny`, certaines clés ont changé de table ou de nom (`yanked`, `multiple-versions`, `sources`). Lancez localement les commandes suivantes et corrigez d'abord les erreurs, pas les avertissements que vous ne comprenez pas :

```bash
cargo deny check advisories licenses bans sources
cargo audit --deny warnings
cargo tree -d
cargo tree -i openssl-sys
cargo metadata --format-version 1 --no-deps > metadata.json
```

**Lecture pas à pas des commandes.** `cargo deny check advisories licenses bans sources` applique chaque section de `deny.toml` au graphe résolu : un avis non ignoré, une licence hors liste ou un registre inconnu fait échouer la commande. `cargo audit --deny warnings` fait de même pour RustSec seul et transforme les avertissements en code de sortie non nul pour la CI. `cargo tree -d` liste les crates présentes en plusieurs versions ; deux versions de `ring` ou `tokio` signifient deux copies à patcher. `cargo tree -i openssl-sys` répond à « qui tire cette dépendance ? » et permet de voir si c'est une dépendance de build, de dev ou de production. `cargo metadata` exporte le graphe et les manifestes pour un outil de SBOM. En cas d'échec, corrigez d'abord `Cargo.lock` ou la politique, puis relancez ; ne mettez pas un `ignore` sans justification datée.

`cargo audit` et `cargo deny` lisent le graphe de dépendances résolu dans `Cargo.lock` ; ils ne voient pas les dépendances systèmes (OpenSSL, glibc, bibliothèques C liées), les outils de build, ni le code de votre propre projet. Un `cargo tree -i <crate>` permet de savoir pourquoi une dépendance vulnérable est présente et si elle est réellement compilée dans la cible de production ; une dépendance de développement exposée uniquement aux tests n'a pas le même risque qu'une dépendance runtime, mais elle reste une surface d'attaque pour la CI si un `build.rs` ou une proc-macro s'exécute. Enfin, les avis RustSec ont parfois des délais de publication et des faux positifs ; documentez les exceptions dans `deny.toml` avec une date de revue et un propriétaire, et ne laissez pas une liste d'`ignore` grossir sans contrôle.

**`cargo vet`/`cargo crev`** : vérification/attestation de revue des dépendances (qui a audité quelle version) ; utile pour les organisations qui doivent justifier leur chaîne de dépendances. Coût de maintenance, à adapter à la criticité du projet.

**Build scripts (`build.rs`) et proc-macros** : ils s'exécutent **à la compilation** avec les droits de l'utilisateur et peuvent lancer du code arbitraire, télécharger des ressources, lire des variables d'environnement. Limitez les dépendances qui en contiennent, lisez-les, préférez `cargo-vet`/revue pour les crates sensibles, et en CI utilisez un environnement isolé/éphémère avec des secrets minimaux. `cargo-geiger` compte les usages d'`unsafe` dans les dépendances (indice, pas verdict).

**Registre et sources** : utilisez le registre officiel (crates.io) et un miroir/vendor contrôlé si nécessaire (`cargo vendor`, `[source]` configuré), surtout pour les builds hors ligne/reproductibles. Vérifiez les noms de crates (typosquatting), les mainteneurs, l'activité et le dépôt source. Les dépendances git doivent être épinglées par révision (`rev`), pas par branche.

**SBOM** : générez un inventaire des composants (`cargo cyclonedx`/`cargo sbom` selon outils, `cargo metadata`) avec les versions, licences et hashes ; stockez-le avec l'artefact pour la réponse aux incidents.

### 7.2.1 Lire l'arbre réel : features, versions multiples et portée

Le manifeste ne montre que les dépendances directes ; ce qui est compilé est la fermeture transitive. Une crate qui déclare 15 dépendances directes en embarque couramment 150 à 250, et chaque dépendance apporte son propre `build.rs`, ses proc-macros et ses features. Les features Cargo sont **additives et unifiées** pour une compilation donnée : si un crate active `rustls-tls` sur un client HTTP et qu'un autre active `native-tls`, les deux piles TLS peuvent être compilées et liées, avec leurs racines de certificats et leur code cryptographique. `default-features = false` réduit la surface, mais seulement si vous réactivez explicitement le strict nécessaire et vérifiez avec `cargo tree -e features` ce qui reste actif.

Trois lectures complètent l'audit. `cargo tree -d` montre les **versions multiples** d'une même crate : deux versions de `syn`, `tokio` ou `ring` signifient deux copies compilées, deux surfaces à mettre à jour et parfois des types incompatibles entre bibliothèques. `cargo tree -i <crate>` remonte les parents d'une dépendance vulnérable et indique si elle est tirée par une dépendance de développement, une cible `cfg(windows)` ou le chemin de production. `cargo tree --edges normal` exclut les dépendances de build et de test pour voir ce qui est réellement lié au binaire ; attention toutefois, une dépendance de build s'exécute pendant la compilation et reste critique pour la CI. Sur un service qui embarque 30 dépendances directes et 300 transitives, une seule mise à jour de `Cargo.lock` peut changer des dizaines de versions : relisez le diff du lockfile en revue, pas seulement `Cargo.toml`.

Le diagnostic d'un avis RustSec suit ce chemin : identifier la version touchée dans `Cargo.lock`, vérifier avec `cargo tree -i` quel parent l'impose et si l'arête est normale, build ou dev, puis vérifier si la fonctionnalité vulnérable est activée. Une dépendance transitive peut être absente de la cible de production (`--target x86_64-unknown-linux-gnu`) tout en restant présente dans le lockfile ; cela change la priorité, pas la nécessité de documenter et de planifier la mise à jour. À l'inverse, une dépendance de dev qui s'exécute en CI sur des runners avec secrets reste une surface d'attaque.

### 7.2.2 Confiance, registre et curation des dépendances

crates.io garantit qu'une version publiée n'est pas modifiée a posteriori (elle peut seulement être retirée de l'index par un *yank* pour les nouvelles résolutions), donc le contenu d'une version épinglée est stable ; le risque se déplace vers les **nouvelles versions** et la **prise de contrôle** d'un mainteneur ou d'un compte. Un attaquant peut publier une version malveillante d'un crate existant, ajouter un `build.rs` ou une proc-macro à une mise à jour mineure, ou créer un nom proche d'un crate populaire (typosquatting, suffixe `-rs`, variantes). Le délai d'adoption et la lecture du changelog réduisent ce risque, mais ne remplacent pas une politique : version épinglée dans le lockfile, mise à jour groupée et testée, revue des nouveaux `build.rs` et proc-macros, et liste blanche des sources.

Une source peut aussi être détournée par configuration : un `.cargo/config.toml` versionné peut remplacer crates.io par un miroir ou un registre alternatif (`replace-with`, `registries`). Un dépôt ou une PR qui modifie cette configuration peut faire télécharger du code arbitraire à la CI ; revoyez ce fichier comme un fichier d'exécution, pas comme un réglage anodin. Pour les dépendances Git, épinglez un `rev` (SHA) et non une branche ; pour les builds hors ligne, `cargo vendor` copie les sources avec un `.cargo-checksum.json` vérifié par Cargo. `cargo deny` peut restreindre les registres autorisés (`[sources]`), et une revue du diff de `.cargo/config.toml` fait partie des contrôles de PR.

`cargo vet` et `cargo crev` formalisent la **curation** : ils enregistrent qui a revu quelle version et avec quel niveau de confiance (`safe-to-deploy`, `safe-to-run`, exemptions, audits). Ils ne rendent pas une dépendance sûre ; ils rendent la décision auditable et obligent à traiter les changements de version. Le coût est humain et proportionnel au nombre de dépendances : commencez par les crates qui traitent les entrées, les secrets ou l'`unsafe`, utilisez les audits publiés par d'autres organisations quand vous leur faites confiance, et revoyez les exemptions à échéance. Les outils comme `cargo-geiger` donnent un indice de surface, pas un verdict : une crate sans `unsafe` peut avoir une faille logique, et une crate crypto réputée en contient pour de bonnes raisons.

Enfin, `cargo install` en CI installe du code qui s'exécute avec les droits du job : épinglez la version et utilisez `--locked`, ou installez depuis un artefact vérifié. Les actions de workflow et les outils de build font partie de la même chaîne de confiance que les dépendances du projet.

## 7.3 Écrire du code sûr

**Validation aux frontières** : validez toutes les entrées externes (réseau, fichiers, CLI, variables d'environnement, désérialisation) : tailles maximales, encodages, types, plages, nombre d'éléments, profondeur de structures imbriquées (éviter le stack overflow/DoS), timeouts. Utilisez des types qui représentent les invariants (newtypes, enums, `TryFrom`) plutôt que de revalider partout. Ne faites pas confiance aux données même internes si elles viennent d'un autre service.

**Désérialisation** : `serde` est sûr par défaut mais peut être un vecteur de DoS (structures profondes, allocations massives, `deny_unknown_fields` selon les cas, tailles limites, `serde_json` avec `StreamDeserializer`/bounded reader). Pour les formats binaires, validez les longueurs avant d'allouer ; attention aux crates qui allouent selon une taille fournie par l'entrée. `#[serde(deny_unknown_fields)]` peut aider à la validation stricte ; désactivez les features inutiles.

**Crypto** : n'implémentez pas de crypto vous-même ; utilisez des bibliothèques éprouvées (`RustCrypto` pour les primitives, `ring`, `aws-lc-rs`, `rustls` pour TLS, `libsodium`/`sodiumoxide` pour des constructions de haut niveau) avec des API sûres (AEAD, `rand`/`getrandom` pour l'aléa cryptographique, pas `rand` par défaut sans `OsRng`). Vérifiez les versions, les avis, les usages (nonce unique, clés, rotation), et ne réutilisez jamais un nonce. Pour les mots de passe, utilisez Argon2/scrypt/PBKDF2 avec paramètres recommandés, pas un hash rapide.

**Secrets** : ne les journalisez jamais ; utilisez des types qui ne les affichent pas en `Debug`/`Display` (newtype avec `Debug` redacted), chargez-les depuis des sources sûres (variables d'environnement avec prudence, fichiers avec permissions, Vault/KMS/HSM, secrets Kubernetes), limitez leur durée de vie, effacez (au mieux) les buffers (`zeroize` pour les types sensibles), désactivez les core dumps, attention aux swap/KSM/`/proc`. `secrecy`/`zeroize` aident mais ne garantissent pas l'effacement de toutes les copies (mémoire, logs, crates).

**Paniques et déni de service** : une panique dans une tâche Tokio est isolée mais consomme des ressources ; dans un thread FFI, elle peut être catastrophique. `unwrap()` sur une entrée utilisateur, `expect()` non justifié, indexation directe, tranches non vérifiées, récursion non bornée, désérialisation de structures profondes, boucles sur des tailles fournies par l'utilisateur → DoS. Configurez `panic = "abort"` en production si vous préférez un crash propre à un état incohérent, ou gérez les paniques par tâche avec supervision ; dans tous les cas, testez et alertez.

**Permissions et sandbox** : le processus doit tourner avec le minimum de privilèges (utilisateur non root, capabilities supprimées, seccomp/AppArmor/SELinux, système de fichiers en lecture seule, pas de réseau sortant si inutile). Pour les bibliothèques qui exécutent du code ou du WASM, utilisez un sandbox (Wasmtime avec limites de mémoire/CPU, isolation, pas d'accès OS par défaut). Rust n'est pas une sandbox par lui-même.

### 7.3.1 Bornes, largeurs et amplification : valider avant d'allouer

La règle qui évite la majorité des dénis de service applicatifs tient en une phrase : **ne jamais dimensionner une allocation ou une récursion à partir d'un entier non fiable sans borne supérieure**. Un préfixe de longueur codé sur 32 bits peut annoncer jusqu'à 4 294 967 295 octets : si le code fait `vec![0u8; longueur]`, une requête de 4 octets demande environ 4 Gio. Sur 64 connexions simultanées, cela fait 256 Gio avant même que le timeout ne se déclenche ; en pratique l'allocateur échoue et le processus s'arrête, car l'échec d'allocation n'est pas rattrapable par `catch_unwind`. L'amplification est du même ordre avec un payload compressé (1 Mio qui se décompresse en 1 Gio, ratio 1000:1) ou une structure récursive profonde (`[[[[...` de 10 000 niveaux) qui épuise la pile. `serde_json` impose par défaut une limite de profondeur pour cette raison ; ne la désactivez pas sur des entrées externes. Les formats binaires sans délimiteur de profondeur et les bibliothèques qui lisent une longueur avant d'allouer demandent la même vigilance.

La validation doit donc se faire **en flux** : lire l'en-tête, vérifier la longueur contre un maximum métier et contre le budget mémoire restant, vérifier les débordements d'addition (`checked_add`), puis seulement lire ou allouer le corps. Voici un extracteur minimal qui ne panique pas sur un préfixe partiel, ne dépasse pas 8 Kio et distingue « en attente » de « erreur » :

```rust
const MAX_TRAME: usize = 8 * 1024;

#[derive(Debug, PartialEq, Eq)]
enum ErreurTrame {
    TropGrande(usize),
    Incoherente,
}

fn extraire_trame(buf: &[u8]) -> Result<Option<&[u8]>, ErreurTrame> {
    if buf.len() < 4 {
        return Ok(None);
    }
    let longueur = u32::from_be_bytes([buf[0], buf[1], buf[2], buf[3]]) as usize;
    if longueur > MAX_TRAME {
        return Err(ErreurTrame::TropGrande(longueur));
    }
    let fin = 4usize
        .checked_add(longueur)
        .ok_or(ErreurTrame::Incoherente)?;
    if buf.len() < fin {
        return Ok(None);
    }
    Ok(Some(&buf[4..fin]))
}

fn main() {
    let mut buffer = Vec::new();
    buffer.extend_from_slice(&3u32.to_be_bytes());
    buffer.extend_from_slice(b"abc");
    assert_eq!(extraire_trame(&buffer), Ok(Some(&b"abc"[..])));
    assert_eq!(extraire_trame(&[0, 0]), Ok(None));
    let annonce = u32::MAX.to_be_bytes();
    assert_eq!(
        extraire_trame(&annonce),
        Err(ErreurTrame::TropGrande(u32::MAX as usize))
    );
    println!("trame valide");
}
```

**Lecture pas à pas de l'extracteur.** `extraire_trame` commence par `buf.len() < 4` : sans en-tête complet, elle retourne `Ok(None)` pour demander plus d'octets, pas une erreur. Elle lit la longueur en big-endian avec `u32::from_be_bytes`, puis la compare à `MAX_TRAME` **avant** tout calcul de taille ou allocation. `checked_add` protège le calcul `4 + longueur` sur les plateformes 32 bits ; un dépassement devient `Incoherente`. Si le buffer ne contient pas encore toute la trame, elle retourne encore `Ok(None)` ; sinon elle renvoie une slice `&buf[4..fin]` qui emprunte le buffer validé. Les tests couvrent une trame valide, un en-tête partiel et une longueur maximale : dans ce dernier cas, aucune allocation n'a lieu.

> **Erreur de débutant** : faire `vec![0u8; longueur]` ou `Vec::with_capacity(longueur)` juste après avoir lu un entier de longueur dans une requête. Un préfixe de quatre octets peut demander 4 Gio : l'allocation échoue et fait tomber le processus, ou pire, déclenche une pression mémoire qui tue les voisins. Vérifiez la longueur contre un maximum métier et le budget mémoire **avant** d'allouer, et lisez le corps en flux seulement une fois la trame complète et validée.

Le test `annonce` montre que le rejet a lieu avant toute allocation : `longueur` n'est qu'un entier comparé à `MAX_TRAME`. Le `checked_add` protège la borne supérieure sur les architectures 32 bits où l'addition pourrait déborder malgré la limite. Dans un vrai adaptateur, le buffer d'entrée doit lui-même être borné (par exemple ne grandir que jusqu'à `4 + MAX_TRAME`) et le code ne doit pas allouer la charge utile tant que la trame n'est pas complète ; `BytesMut::split_to` permet ensuite de découper la trame validée sans recopier tout le buffer. Les autres frontières suivent le même principe : refuser les chemins absolus et `..` après normalisation ou via `openat2`, vérifier les redirections et les noms d'hôtes pour le SSRF, utiliser `try_into()` plutôt que `as` pour les conversions de tailles et de signes, et borner le nombre d'en-têtes, de champs et d'éléments imbriqués.

### 7.3.2 Secrets : fuites involontaires, effacement et rotation

Un secret fuit rarement par un attaquant qui casse le chiffrement ; il fuit par un `#[derive(Debug)]` sur une structure de configuration, un message d'erreur qui inclut l'URL de connexion avec le mot de passe, un champ de log structuré, un core dump ou une variable d'environnement. Côté système, les arguments de ligne de commande sont visibles dans `ps` et `/proc/<pid>/cmdline`, l'environnement est lisible par le même utilisateur dans `/proc/<pid>/environ` et hérité par les sous-processus, et les fichiers de configuration doivent avoir des permissions restrictives (0600). Les secrets compilés dans le binaire sont extractibles avec `strings` : aucune clé de production ne doit être intégrée à l'image ou au dépôt.

En mémoire, `String` et `Vec` ne sont pas effacés au `drop` : le contenu reste dans l'allocateur, peut être réutilisé par une autre allocation, copié dans un `Clone` ou un `format!`, et se retrouve éventuellement dans un core dump ou la swap. La crate `zeroize` écrit de façon volatile avec une barrière compilateur pour empêcher l'élimination par optimisation ; la crate `secrecy` enveloppe une valeur sensible, masque son `Debug` et limite l'accès à une méthode explicite d'exposition. Aucune des deux ne peut effacer les copies que vous avez créées vous-même (logs, chaînes intermédiaires, autres crates) : la discipline consiste à limiter le nombre de copies et leur durée de vie. Un type métier avec un `Debug` manuel et une méthode d'accès explicite suffit souvent à éviter l'affichage accidentel :

```rust
use std::fmt;

struct Secret(String);

impl Secret {
    fn new(valeur: &str) -> Self {
        Self(valeur.to_owned())
    }

    fn exposer(&self) -> &str {
        &self.0
    }
}

impl fmt::Debug for Secret {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("Secret(<redacted>)")
    }
}

fn main() {
    let jeton = Secret::new("jeton-de-test-123");
    assert_eq!(format!("{jeton:?}"), "Secret(<redacted>)");
    assert!(!format!("{jeton:?}").contains("jeton-de-test-123"));
    assert_eq!(jeton.exposer(), "jeton-de-test-123");
}
```

**Lecture pas à pas du type `Secret`.** Le tuple struct `Secret(String)` est privé : le code extérieur ne peut pas lire la chaîne directement. `new` copie la valeur dans un `String` possédé ; `exposer` est la seule porte de sortie explicite. L'implémentation manuelle de `Debug` affiche `Secret(<redacted>)` au lieu du contenu, donc un `#[derive(Debug)]` sur une structure de configuration qui contient un `Secret` ne fuit rien. Le test vérifie le contrat d'affichage et l'accès explicite ; il ne prétend pas effacer la mémoire. Pour l'effacement, ajoutez `zeroize` sur le buffer et limitez les copies (`to_string`, `format!`, logs) car chaque copie crée un nouveau secret à effacer.

Le test vérifie que le `Debug` ne contient pas la valeur ; il ne prétend pas effacer la mémoire, ce que `zeroize` fait mieux au prix d'une dépendance et de contraintes sur les types. En exploitation, ajoutez la **rotation** et la moindre exposition : jetons courts, clés par usage, identifiant de clé dans les journaux plutôt que la clé, coffre ou KMS pour les clés de production, désactivation des core dumps pour les processus qui manipulent des secrets. En cas de fuite, la rotation et l'invalidation des sessions priment sur le nettoyage des logs déjà copiés.

### 7.3.3 Crypto applicative : nonces, dérivation de clés et comparaison

La plupart des bugs crypto applicatifs ne viennent pas de l'algorithme mais de son **mode d'emploi**. Avec un chiffrement authentifié (AES-GCM, ChaCha20-Poly1305), la sécurité repose sur l'unicité du couple `(clé, nonce)` : réutiliser un nonce avec la même clé révèle le XOR des messages clairs et permet des attaques sur l'authentification, pas seulement une simple perte de confidentialité. Un compteur de nonces doit être persistant et réservé par instance ; après un redémarrage ou une restauration de snapshot, repartir de zéro avec la même clé reproduit le nonce. Si vous tirez les nonces au hasard sur 96 bits, le nombre de messages par clé est borné par le paradoxe des anniversaires : à 2^32 messages la probabilité de collision est d'environ 2^-33, et à 10 000 messages par seconde on atteint 2^32 en cinq jours. Utilisez un compteur 64 bits avec une clé par période, un nonce plus long (XChaCha20-Poly1305, 192 bits) ou changez de clé bien avant la limite. N'utilisez jamais un chiffrement non authentifié seul pour des données adverses, et n'agissez pas sur un message clair avant que la vérification d'authenticité ait réussi.

Pour les mots de passe, un hash rapide comme SHA-256 se calcule des milliards de fois par seconde sur GPU ; utilisez une fonction lente et gourmande en mémoire (Argon2id, scrypt ou bcrypt selon les contraintes) avec un sel aléatoire unique par mot de passe et des paramètres calibrés sur votre matériel. Un Argon2id à 64 Mio et trois itérations coûte quelques centaines de millisecondes de CPU par tentative : c'est acceptable pour une connexion, mais 100 connexions par seconde exigent alors des dizaines de cœurs rien que pour le hachage, donc dimensionnez et limitez le débit avant d'augmenter les paramètres. Pour les jetons et les MAC, comparez en temps constant (`subtle`, `hmac::verify`) : une comparaison `==` qui s'arrête au premier octet différent fuit un préfixe, difficile à exploiter à travers le réseau mais exploitable en local, sur des services à forte répétition ou avec un attaquant qui mesure la variance. Pour l'aléa, `getrandom`/`OsRng` fournit la source système (clés, nonces, jetons) ; les générateurs reproductibles comme `StdRng` ou `SmallRng` sont réservés aux tests et aux simulations. Enfin, côté TLS, ne désactivez jamais la vérification du certificat et du nom d'hôte (`danger_accept_invalid_certs`, `NoCertificateVerification`) : ces options de test copiées en production annulent la protection. `rustls` avec un magasin de racines explicite, les versions TLS récentes et les suites par défaut est un bon point de départ ; `lingering` sur les clés et certificats reste un sujet d'exploitation à part entière.

### 7.3.4 Débordements, paniques et limites d'exécution

En mode `release`, Rust désactive par défaut la vérification des débordements d'entiers : une multiplication sur `u32` peut donc envelopper silencieusement. Un calcul de taille `largeur * hauteur * 4` avec `largeur = hauteur = 1 << 15` donne `4 294 967 296`, soit `2^32`, qui vaut `0` après enveloppement ; le code croit avoir alloué zéro octet puis écrit des mégaoctets, ce qui provoque une panique s'il reste en code sûr vérifié ou un dépassement mémoire en `unsafe`/FFI. Les tests en debug détectent le débordement, la production non. Utilisez `checked_mul`, `saturating_mul` si l'écrêtage est acceptable, `try_into()` pour les conversions, et activez `overflow-checks = true` dans le profil de release pour les services exposés à des entrées non fiables. Le coût est mesurable (souvent quelques pour cent, à vérifier au benchmark) ; le gain est qu'un bug arithmétique devient une erreur ou une panique au lieu d'une corruption silencieuse.

Le choix de gestion des paniques est un arbitrage explicite. Avec `panic = "abort"`, une panique dans une tâche ou un thread termine le processus, ce qui évite de propager un état incohérent ou de dérouler à travers une frontière C, mais empêche aussi `catch_unwind` et la supervision d'une tâche Tokio de contenir l'incident. Avec `unwind`, Tokio capture la panique d'une tâche dans son `JoinHandle` et les verrous standard deviennent empoisonnés, ce qui oblige à traiter l'erreur ou à décider consciemment de récupérer. Une panique ne doit jamais traverser `extern "C"` : l'ABI C ne connaît pas l'unwinding et le résultat est un comportement indéfini ou un abort ; rattrapez-la dans le callback avec `catch_unwind` et renvoyez un code d'erreur. Les limites d'exécution complètent cette défense : timeouts de lecture/écriture, taille maximale de requête, nombre maximal de connexions, plafonds de tâches et de canaux, limites cgroups (mémoire, CPU, pids) et `ulimit` pour les fichiers ouverts. Sans timeout d'inactivité, 5 000 connexions lentes qui gardent chacune 16 Kio de buffer immobilisent environ 80 Mio et autant de sockets ; l'attaquant n'a qu'à ouvrir de nouvelles connexions si le plafond est absent. Un profil de release durci pour un service réseau ressemble à ceci, à valider par vos mesures :

```toml
[profile.release]
overflow-checks = true
panic = "abort"
lto = "thin"
codegen-units = 1
```

## 7.4 CI/CD et build reproductible

- **Toolchain épinglée** : `rust-toolchain.toml` (version stable/nightly, composants) ; Dependabot/Renovate pour les mises à jour, avec tests.
- **CI** : `cargo fmt --check`, `cargo clippy --all-targets --all-features -- -D warnings`, `cargo test`, tests d'intégration, `cargo audit`/`cargo deny`, `cargo doc` (si pertinent), tests sur les cibles supportées, `cargo build --release --locked`.
- **Builds reproductibles** : versions épinglées, `Cargo.lock`, `--locked`, `SOURCE_DATE_EPOCH`, éviter les chemins/artefacts non déterministes, vérifier les hashes ; pour les binaires distribués, signer et publier les attestations (SLSA/provenance, signatures Sigstore/cosign selon l'écosystème).
- **Mise en cache** : caches CI (cargo registry, target) vérifiés ; ne mettez jamais de secrets dans les caches/artefacts ; attention aux PR non fiables (workflows `pull_request_target` dangereux).
- **Déploiement** : images minimales/distroless, utilisateur non root, système de fichiers en lecture seule, limites de ressources (mémoire/CPU/pids), journaux sans secrets, santé/readiness, mises à jour de sécurité.
- **Observabilité sécurité** : journalisation des erreurs d'authentification, des accès refusés, des paniques, des timeouts, avec corrélation et sans données sensibles ; alertes sur anomalies.

Un job CI minimal, copiable dans GitHub Actions ou adaptable à GitLab, enchaîne les contrôles dans un ordre utile : d'abord le formatage et la compilation, puis les tests, ensuite les contrôles de dépendances, et seulement à la fin la publication. Les étapes d'audit doivent échouer le job (`set -e` ou code de sortie non nul) ; un rapport archivé en artefact permet de comprendre une régression sans relancer localement.

```yaml
name: rust-ci
on: [push, pull_request]
jobs:
  verifier:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: dtolnay/rust-toolchain@stable
        with:
          components: rustfmt, clippy
      - run: cargo fmt --all -- --check
      - run: cargo clippy --all-targets --all-features --locked -- -D warnings
      - run: cargo test --all-features --locked
      - run: cargo build --release --locked
      - run: cargo install cargo-audit cargo-deny --locked
      - run: cargo audit --deny warnings
      - run: cargo deny check
      - uses: actions/upload-artifact@v4
        if: always()
        with:
          name: rapports
          path: |
            Cargo.lock
            deny.toml
```

**Lecture pas à pas du workflow.** `actions/checkout` récupère le commit ; l'action toolchain installe Rust avec `rustfmt` et `clippy`. Les étapes `cargo fmt --check`, `clippy -D warnings`, `test --locked` et `build --release --locked` échouent au premier écart : le job ne publie rien. `cargo install cargo-audit cargo-deny --locked` installe les outils avec leurs propres dépendances figées ; mieux vaut idéalement les obtenir d'une image ou d'un artefact vérifié. `cargo audit` et `cargo deny check` bloquent sur les avis ou licences interdites. `upload-artifact` avec `if: always()` conserve les rapports même en cas d'échec. Ce workflow n'a ni permissions minimales explicites ni épinglage des actions par SHA : à ajouter pour un dépôt sensible.

Ce workflow n'est pas une garantie : il exécute du code de dépendances et de `build.rs` dans le runner. Pour un projet sensible, séparez les jobs, limitez les permissions (`permissions: contents: read`), n'utilisez pas `pull_request_target` avec du code non fiable, épinglez les actions tierces par SHA plutôt que par tag, et ne mettez aucun secret dans les jobs de PR. Pour la publication d'un binaire, ajoutez une signature/attestation de provenance et vérifiez que l'artefact publié correspond au commit testé. Enfin, mettez à jour la toolchain et les dépendances de façon planifiée (Renovate/Dependabot) : un projet sans vulnérabilité aujourd'hui peut en avoir une demain via une dépendance transitive, et un audit ponctuel ne remplace pas une surveillance continue.

### 7.4.1 Reproductibilité, provenance et pièges du cache CI

Un build est reproductible si deux constructions du même commit, avec les mêmes entrées, produisent des octets identiques. Les sources de non-déterminisme sont nombreuses : version de rustc, `Cargo.lock`, features activées, variables d'environnement lues par un `build.rs`, chemins absolus inscrits dans les messages de panique ou les informations de debug, horodatage injecté dans un binaire, ordre de parallélisme ou données téléchargées pendant la compilation. Fixez la toolchain (`rust-toolchain.toml` + version exacte), utilisez `cargo build --release --locked`, définissez `SOURCE_DATE_EPOCH` si votre outillage le respecte et `--remap-path-prefix` pour ne pas exposer le chemin de la machine de build. Puis vérifiez réellement le résultat : construisez deux fois dans deux conteneurs propres et comparez `sha256sum` des artefacts ; une différence localisée avec `diffoscope` révèle rapidement un chemin, un timestamp ou un fichier généré. La provenance (attestations SLSA/in-toto, signatures Sigstore/cosign) répond à une autre question : elle prouve quel commit et quel workflow ont produit l'artefact, à condition que la clé de signature ne soit pas accessible au job qui compile n'importe quelle PR.

Le cache CI est une surface d'attaque souvent oubliée. Une clé de cache doit inclure `Cargo.lock`, la version de rustc et la cible ; un cache partagé entre branches ou entre PR non fiables peut contenir des dépendances ou des sorties de `build.rs` modifiées. Ne mettez jamais de secrets, de fichiers `~/.cargo/credentials` ni de répertoires `target` issus d'une exécution non fiable dans un job privilégié. Préférez des runners éphémères, des permissions minimales et des actions tierces épinglées par leur SHA de commit (un tag comme `@v4` est mutable). Le workflow donné plus haut peut servir de base, mais remplacez l'installation non épinglée des outils par des versions fixées et relisez le diff du lockfile avant de publier. Enfin, rappelez-vous que la CI exécute du code arbitraire de vos dépendances : un job de test qui détient un jeton de publication transforme une dépendance compromise en compromission de l'artefact publié.

### 7.4.2 Réagir à un avis de sécurité sans improviser

Lorsqu'un avis touche une de vos dépendances, la première question n'est pas « peut-on ignorer ? » mais « quelle version est verrouillée, qui la tire, et le code vulnérable est-il atteint ? ». Confirmez la plage de versions corrigée, inspectez `Cargo.toml`/`Cargo.lock` et `cargo tree -i`, puis vérifiez les features et les cibles concernées. Si l'avis porte sur un `build.rs` ou une proc-macro compromise publiée puis retirée, traitez la CI comme compromise : les secrets présents pendant la compilation (jetons de registre, clés cloud, variables d'environnement) doivent être révoqués et remplacés, pas seulement la dépendance mise à jour. Pour une vulnérabilité d'exécution, mettez à jour avec `cargo update -p <crate> --precise <version-corrigée>`, relisez le diff du lockfile, lancez les tests et l'audit, reconstruisez avec `--locked`, régénérez le SBOM et republiez un artefact signé.

Si un correctif n'est pas disponible, un `[patch]` ou la désactivation temporaire d'une feature peut réduire l'exposition, mais doit être daté et suivi comme une dette ; une exception dans `deny.toml` n'est pas une correction et doit porter une justification, un propriétaire et une date de réévaluation. Documentez la décision dans le rapport d'incident avec l'empreinte des artefacts déployés et la liste des environnements touchés. Enfin, vérifiez qu'aucune version yankée ou vulnérable ne reste dans les images ou binaires en circulation : le SBOM stocké avec chaque artefact permet de retrouver les déploiements concernés sans reconstruire l'historique à la main.

> **En production / DevOps** : séparez les identités qui compilent, qui signent et qui déploient. Un runner de PR ne doit avoir aucun secret de publication ; un job de release doit être déclenché depuis une branche protégée et signer l'artefact avec une clé inaccessible aux builds de PR. Activez `overflow-checks = true`, des timeouts réseau, des limites de concurrence et des profils `panic = "abort"` ou supervisés selon que vous préférez un crash propre ou une reprise contenue. En incident supply chain, révoquez d'abord les jetons exposés puis remplacez la dépendance : mettre à jour le lockfile ne suffit pas si la CI a déjà été compromise.

## 7.5 TP associé — Audit complet (TP 6, Module 8)

Le TP 6 propose l'audit d'un projet Rust réel (le vôtre ou un projet open source) : inventaire des dépendances, `cargo audit`/`deny`, revue des `unsafe`/FFI, analyse des entrées, secrets, build, CI, tests (fuzzing/Miri/sanitizers), performance. Le corrigé (annexe E) donne la grille et les points de contrôle.

**Lecture pas à pas de l'audit.** Commencez par `cargo tree --depth 1` et le diff de `Cargo.lock` pour cartographier les dépendances directes et les changements récents. Lancez ensuite `cargo audit` puis `cargo deny check` et notez chaque échec avec sa cause (avis, licence, source). Ouvrez les `build.rs` et les proc-macros des crates qui touchent les entrées ou les secrets ; vérifiez le `.cargo/config.toml` pour un miroir inattendu. Passez au code : cherchez `unsafe`, `extern "C"`, `unwrap`, `expect`, indexations et conversions `as`, puis vérifiez les bornes de taille et les timeouts. Terminez par la CI et le déploiement : qui détient les secrets, quelles actions sont épinglées par SHA, l'artefact est-il signé et le SBOM conservé ? Classez chaque constat avec preuve, impact et correctif.

> **À savoir expliquer** : pourquoi `cargo audit` ne voit pas un `build.rs` malveillant ni une faille logique, pourquoi `Cargo.lock` + `--locked` sont indispensables en CI, pourquoi une entrée de longueur 32 bits ne doit jamais dimensionner une allocation, et pourquoi un nonce réutilisé casse la confidentialité et l'authentification.

## 7.6 Vérifiez votre compréhension

1. Pourquoi `Cargo.lock` est-il important pour les applications, et pourquoi `--locked` en CI ?
2. Pourquoi un `build.rs` est-il une surface d'attaque, et comment limiter le risque ?
3. Pourquoi `cargo audit` ne suffit-il pas à garantir la sécurité ?
4. Pourquoi ne faut-il jamais implémenter sa propre crypto, et que vérifier dans une bibliothèque crypto ?
5. Pourquoi la désérialisation peut-elle provoquer un déni de service, et comment s'en protéger ?

**Éléments de réponse**

1. Parce qu'il fixe les versions exactes des dépendances transitives, assurant des builds reproductibles et évitant qu'une mise à jour surprenante introduise une régression ou une vulnérabilité
    - `--locked` échoue si le lock n'est pas à jour ou si Cargo devrait le modifier, garantissant que la CI teste exactement les versions verrouillées.

2. Parce qu'il s'exécute à la compilation avec les droits de l'utilisateur/CI et peut exécuter du code arbitraire, lire des secrets, écrire des fichiers, accéder au réseau
    - Limitez les dépendances qui en contiennent, auditez-les, isolez la CI, minimisez les secrets et utilisez des environnements éphémères.

3. Parce qu'il ne connaît que les avis publiés dans la base RustSec :
    - Une vulnérabilité non encore signalée, une crate malveillante, un bug logique, un `unsafe` incorrect ou une mauvaise configuration ne sont pas détectés.

4. Parce que la crypto est facile à mal implémenter (nonces, padding, constant-time, aléa, side-channels) et que les erreurs sont souvent invisibles
    - Utilisez des bibliothèques éprouvées, vérifiez les versions/avis, l'usage correct des API (AEAD, RNG cryptographique, gestion des nonces/clés), les tests et la documentation.

5. Parce qu'une entrée peut demander des allocations énormes, une récursion profonde, des structures complexes ou un temps de calcul excessif :
    - Limitez les tailles/profondeur, utilisez des lecteurs bornés, validez avant d'allouer, configurez des timeouts et des limites de ressources, testez avec fuzzing.


> **À retenir**
> - **La sûreté mémoire de Rust ne protège pas des dépendances, de la logique, des secrets ni de la chaîne de build.**
> - **`Cargo.lock` + `--locked`, `cargo audit`/`deny`, revue des `build.rs`/proc-macros, SBOM et builds reproductibles.**
> - **Crypto éprouvée, validation aux frontières, moindre privilège, pas de secrets dans les logs/core.**
> - **CI : fmt, clippy, tests, audit, fuzzing/Miri/sanitizers pour les zones sensibles, artefacts signés.**

# Module 8 — Concevoir un projet Rust réel

> **Objectifs**
>
> - Concevoir l'architecture d'un service ou outil Rust : frontières, modules, types, dépendances, erreurs et extensibilité.
> - Construire un pipeline de parsing zéro-copie, un serveur réseau robuste, une observabilité exploitable et un déploiement sûr.
> - Organiser les tests (unitaires, intégration, propriétés, fuzzing, Miri/sanitizers, charge) et la revue de code.
> - Mener un audit complet et prioriser les corrections.
> - Réaliser le TP 6 : audit d'un projet Rust réel et plan de remédiation.

**Durée** : 5 h · **Prérequis** : Modules 1-7 · **TP associé** : TP 6.

## 8.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : avoir assimilé ownership, erreurs typées, concurrence, async et sécurisation de la chaîne de build (modules 1 à 7). Le module ne demande pas de connaître un framework web ou une base de données : il porte sur la conception d'un service ou d'un outil Rust.

Avant de dessiner l'architecture, fixez ces mots :

- **Domaine** : types et règles métier, sans I/O, sans runtime et sans format de transport. Il doit rester testable seul.
- **Adaptateur** : couche qui traduit le réseau, le stockage, la CLI ou la FFI en types du domaine et inversement.
- **Composition** : `main` ou binaire qui charge la configuration, construit les adaptateurs et câble le domaine.
- **Frontière de confiance** : point où des données ou du code externe entrent dans le système (réseau, fichier, CLI, FFI, dépendance). C'est là que la validation et les limites sont obligatoires.
- **Workspace / direction des dépendances** : ensemble de crates où `domaine` ne dépend de personne, `adaptateurs` dépend du domaine et `app` dépend des deux ; idéalement `#![forbid(unsafe_code)]` hors FFI.
- **Typestate** : encodage d'une phase dans un paramètre de type (`Client<NonConnecte>`, `Client<Connecte>`) avec des marqueurs zéro taille (`PhantomData`) pour interdire les transitions invalides à la compilation.
- **Taxonomie d'erreurs** : distinction entre erreur de domaine (4xx), erreur d'infrastructure (5xx/retry) et bug interne (500/alerte), avec messages externes sûrs et causes internes journalisées.
- **Framing / partial read** : TCP est un flux d'octets ; il faut délimiter les messages (longueur, délimiteur) et gérer un en-tête ou un corps lu en plusieurs morceaux.
- **Backpressure / Little** : files et sémaphores bornés ; `L = λ × W` donne le nombre moyen de requêtes en vol et aide à dimensionner la concurrence.
- **Observabilité** : logs structurés, métriques peu cardinales, traces corrélées ; jamais de secrets dans les champs.
- **SLO / budget d'erreur** : objectif de disponibilité ou de latence ; les alertes visent les symptômes et la consommation du budget, pas seulement le CPU.
- **Tests différentiels / propriétés / fuzzing / Miri / Loom / mutation** : outils complémentaires ; chacun prouve une propriété différente et a un coût différent.

**Analogie** : un service est un **aéroport**. Le domaine est le règlement de sécurité et les types de billets valides ; les adaptateurs sont les guichets (réseau, stockage, CLI) qui traduisent les demandes ; `main` est la tour de contrôle qui câble les services. Une frontière de confiance est le contrôle des passeports : on ne laisse pas entrer un bagage non contrôlé dans la zone sûre. La backpressure est le nombre limité de places dans la salle d'embarquement : au-delà, on ferme l'accès ou on fait attendre en amont plutôt que d'empiler les passagers sur la piste.

```text
                 ┌─────────────────────────────────────┐
   réseau/CLI ──▶│ adaptateurs : framing, validation,   │
   fichiers/FFI  │ stockage, TLS, traduction d'erreurs   │
                 └───────────────┬─────────────────────┘
                                 ▼
                 ┌─────────────────────────────────────┐
                 │ domaine : types, invariants, règles │
                 │ erreurs typées, aucune I/O          │
                 └───────────────┬─────────────────────┘
                                 ▲
                 ┌───────────────┴─────────────────────┐
                 │ app/main : config, câblage, tâches,  │
                 │ observabilité, arrêt propre          │
                 └─────────────────────────────────────┘
```

Un projet Rust réel se conçoit par **frontières** : quels modules possèdent les données, quels types traversent les couches, où se trouvent les erreurs et comment les tâches communiquent. L'ownership influence l'architecture plus qu'en C++ ou en Java : un buffer réseau peut être prêté à un parseur zéro-copie, mais il faut décider qui le conserve pendant la durée de vie des vues qu'il produit. Les types et les erreurs doivent rendre les états invalides difficiles à représenter, pas seulement compiler.

Le **runtime** et le modèle de concurrence font partie du design. Un serveur Tokio, un pool de threads bloquants, un canal borné et un mécanisme d'annulation doivent être choisis ensemble ; les limites de concurrence et la backpressure évitent qu'un pic de trafic ne se transforme en saturation mémoire. Les erreurs sont catégorisées (erreur utilisateur, dépendance, bug interne) et enrichies à la frontière du service sans exposer de détails sensibles. L'observabilité (logs structurés, métriques, traces) est prévue dès le départ, car elle conditionne le diagnostic en production.

Enfin, un projet se livre : tests unitaires, intégration, propriétés, fuzzing, benchmarks, revue de code, CI, packaging, vérification des dépendances et déploiement progressif. Le module propose une méthode de revue et de conception qui relie **sûreté**, **performance**, **sécurité** et **exploitabilité**. Rust n'est pas un objectif en soi : c'est un ensemble d'outils pour rendre les invariants explicites et vérifiables, y compris après le déploiement.

## 8.1 Architecture et frontières

Un projet Rust lisible sépare **le domaine** (types et règles métier), **les adaptateurs** (réseau, stockage, CLI, FFI) et **la composition** (`main`, configuration, câblage). Les types du domaine ne dépendent pas de Tokio, de la base de données ni du format de transport : ils manipulent des données valides et expriment les invariants (newtypes, enums, constructeurs validants). Les adaptateurs traduisent les entrées externes en types du domaine et les erreurs du domaine en réponses/erreurs d'infrastructure.

**Modules et visibilité** : découpez par responsabilité, pas par type (`parser`, `orderbook`, `transport`, `config`, `telemetry`, `ffi`). Exposez une API minimale (`pub(crate)` par défaut, `pub` seulement pour ce qui doit l'être) ; les frontières de modules sont aussi des frontières de sûreté (concentrer `unsafe` dans un module). Utilisez des **newtypes** pour éviter de mélanger identifiants, unités et chaînes (`OrderId`, `Price`, `Quantity`, `ClientId`) et des **enums** pour les états/messages fermés. Les traits servent aux frontières qui doivent varier (stockage, horloge, transport) ou aux génériques de performance ; n'abusez pas des traits objets (`dyn`) dans les chemins chauds (indirection, vtable, allocations).

**Dépendances** : minimisez-les, évaluez la maintenance, la licence, les `build.rs`, les features et la surface `unsafe` ; préférez la bibliothèque standard ou de petites crates ciblées. Verrouillez `Cargo.lock`, activez seulement les features nécessaires, et isolez les dépendances lourdes derrière des adaptateurs. Séparez les crates (workspace) quand les frontières sont réelles : `core`/domaine sans I/O, `adapters`, `app`/binaire, `ffi` ; cela accélère les builds et clarifie les dépendances.

**Configuration** : chargez et validez au démarrage (types, plages, fichiers, secrets), échouez tôt avec un message clair, prévoyez des valeurs par défaut sûres et une configuration d'exemple. Ne lisez pas l'environnement au fond des fonctions ; injectez la configuration ou un contexte. Documentez les variables et les options dans le README et `--help`.

**Erreurs** : erreurs typées dans le domaine (`thiserror` ou enums manuels), contexte aux frontières (`anyhow` pour les binaires/outils, jamais pour une API de bibliothèque), conversion explicite vers les codes HTTP/exit codes, pas de panique pour une entrée utilisateur. Journalisez l'erreur avec son contexte et un identifiant de corrélation, sans secret.

### 8.1.1 Workspace, direction des dépendances et frontières vérifiables

Un workspace Cargo matérialise les frontières en crates : par exemple `crates/domaine` (types, règles, aucune I/O, aucune dépendance à Tokio), `crates/adaptateurs` (réseau, stockage, TLS, parseurs de transport), `crates/app` (binaire, configuration, câblage), `crates/ffi` (couche `unsafe` isolée). La règle de dépendance est unidirectionnelle : `domaine` ne connaît personne, `adaptateurs` dépend de `domaine`, `app` dépend des deux, et `ffi` est une feuille que l'on peut tester séparément. On peut alors mettre `#![forbid(unsafe_code)]` dans les crates hors FFI, restreindre leur arbre via `cargo tree -p domaine --edges normal`, et vérifier en CI qu'aucune crate de transport n'a fui dans le domaine. Le gain est autant de sûreté que de temps de compilation : une crate de domaine avec une dizaine de dépendances se teste en quelques secondes et se recompile sans reconstruire Tokio, TLS ou le pilote de base de données, alors que le binaire en embarque typiquement des centaines.

L'orphan rule influence le découpage : un trait défini dans `domaine` peut être implémenté dans `adaptateurs` pour un type local à `adaptateurs` (le type est local), mais vous ne pouvez pas implémenter `serde::Serialize` pour un type de `sqlx` dans `domaine` si aucun des deux n'est local. Dans ce cas, un newtype dans l'adaptateur règle le problème et garde le type du domaine indépendant du format. Attention aux fuites d'infrastructure dans les signatures : exposer `tokio::sync::Mutex`, `sqlx::Error` ou `reqwest::Response` depuis le domaine couple les appelants au runtime et rend les tests lourds. Enfin, les features Cargo sont unifiées à l'échelle du build : activer une feature dans `app` peut modifier la compilation de `domaine` dans le même workspace, et `cargo test --workspace` peut compiler un ensemble différent de `cargo build -p app`. Le résolveur v2 et des features additives réduisent les surprises, mais testez ce que vous livrez, pas seulement la somme des crates.

### 8.1.2 États invalides, typestate et taxonomie d'erreurs

Le compilateur ne peut pas empêcher toutes les mauvaises utilisations si l'API expose trop d'états combinatoires. Le **typestate** encode une phase dans un paramètre de type : `Client<NonConnecte>` n'a pas de méthode `envoyer`, `authentifier(self, ...)` consomme le client non connecté et retourne un `Client<Connecte>`. Les marqueurs sont des types zéro taille (`PhantomData`), donc le coût à l'exécution est nul, et l'ordre des opérations est vérifié à la compilation :

```rust
use std::marker::PhantomData;

struct NonConnecte;
struct Connecte;

struct Client<Etat> {
    adresse: String,
    jeton: Option<String>,
    _etat: PhantomData<Etat>,
}

impl Client<NonConnecte> {
    fn nouveau(adresse: &str) -> Self {
        Self {
            adresse: adresse.to_owned(),
            jeton: None,
            _etat: PhantomData,
        }
    }

    fn authentifier(self, jeton: &str) -> Client<Connecte> {
        Client {
            adresse: self.adresse,
            jeton: Some(jeton.to_owned()),
            _etat: PhantomData,
        }
    }
}

impl Client<Connecte> {
    fn envoyer(&self, requete: &str) -> String {
        format!(
            "{} -> {} (jeton {})",
            self.adresse,
            requete,
            self.jeton.as_deref().unwrap_or("?")
        )
    }
}

fn main() {
    let client = Client::nouveau("https://exemple.invalid");
    // client.envoyer("GET /"); // ne compile pas : méthode absente sur Client<NonConnecte>
    let client = client.authentifier("jeton-de-test");
    assert!(client.envoyer("GET /").contains("GET /"));
}
```

**Lecture pas à pas du typestate.** `Client<Etat>` porte un paramètre de type qui n'apparaît que dans `PhantomData<Etat>` : à l'exécution, ce champ est de taille nulle. `Client::nouveau` n'est défini que pour `Client<NonConnecte>` et retourne ce type ; `authentifier(self, ...)` consomme le client non connecté et construit un `Client<Connecte>` en déplaçant `adresse` et en ajoutant le jeton. La méthode `envoyer` n'existe que sur `Client<Connecte>` : décommenter l'appel avant `authentifier` produit une erreur de méthode absente, pas une erreur d'exécution. Après `authentifier`, le premier `client` est déplacé et ne peut plus être utilisé. Ce motif garantit la séquence sans coût runtime, mais il complique les collections hétérogènes et les messages d'erreur : réservez-le aux protocoles où une transition hors séquence est critique.

Ce motif est précieux pour un handshake, une transaction, un parseur ou une machine à états protocolaire où une transition hors séquence est un bug de sécurité. Ses coûts sont réels : les paramètres génériques envahissent les signatures et les messages d'erreur, on ne peut pas ranger des clients dans deux états dans un même `Vec` sans enum, et le dynamique (`dyn`) est difficile. Pour un état piloté par la configuration ou des entrées externes, un `enum` runtime avec validation au constructeur est plus simple et se teste plus facilement ; réservez le typestate aux invariants d'ordre critiques et exposez à la frontière un enum ou un constructeur validant.

La taxonomie des erreurs mérite le même soin. Distinguez au minimum trois catégories, car leur traitement diffère :

| Catégorie | Exemple | Représentation | Réponse et journal |
|---|---|---|---|
| Domaine | prix négatif, stock insuffisant | `enum` typée, sans détail interne | 4xx ou code de sortie dédié, message utilisateur maîtrisé |
| Infra/dépendance | timeout base, TLS refusé, disque plein | erreur de l'adaptateur avec `source()` | 503/retry seulement si l'opération est idempotente, log avec corrélation |
| Bug interne | invariant cassé, index hors borne | panique ou `Result` impossible à obtenir | 500, alerte, pas de retry automatique, pas de fuite de détail |

Une bibliothèque expose des erreurs typées et ne doit pas imposer `anyhow` à ses appelants ; le binaire ou le handler HTTP ajoute le contexte, journalise la chaîne de causes et projette vers le protocole. Ne transformez pas `Err` en `500` indifférencié : vous perdez la distinction entre une requête invalide et une panne de dépendance, et vous poussez l'utilisateur à réessayer une requête qui ne réussira jamais. À l'inverse, ne réessayez pas une écriture non idempotente après un timeout dont vous ne savez pas si elle a abouti : soit vous utilisez une clé d'idempotence, soit vous rendez l'échec visible. Enfin, ne journalisez pas `?err` brut à la frontière s'il peut contenir un mot de passe dans une URL ou une requête SQL ; construisez un message sécurisé et gardez la cause technique dans le log interne.

## 8.2 Parsing zéro-copie et traitement de flux

Pour un parseur (protocole, CSV, logs, messages binaires), délimitez les couches :

1. **Découpage** : lire des octets depuis un buffer (`Bytes`, `&[u8]`, `BufRead`) et trouver les frontières (ligne, longueur, délimiteur) avec `memchr`/`split`/codec ; valider les tailles maximales avant de progresser.
2. **Validation** : vérifier structure, encodage, champs obligatoires, plages ; retourner des erreurs typées avec position/contexte ; ne jamais paniquer sur une entrée.
3. **Interprétation** : produire soit des vues empruntant le buffer (`&'a str`, slices, `Cow`), soit des types du domaine possédés si nécessaire. Attention aux durées de vie : les vues ne peuvent pas survivre au buffer ; si vous devez stocker au-delà, copiez ou utilisez `Bytes`/`Arc` selon le modèle de propriété.

**Buffer et framing** : pour le TCP, un flux n'est pas une suite de messages : il faut un framing (longueur préfixée, ligne, codec). Tokio `Framed` + `LengthDelimitedCodec` ou `LinesCodec` avec taille max, ou un parseur manuel avec buffer croissant borné. Gérez les messages partiels (attendre plus d'octets), les messages multiples dans un read, les tailles invalides (fermer, journaliser, limiter). Évitez de concaténer des `Vec<u8>` à chaque read ; utilisez un buffer circulaire ou `BytesMut` et découpez par `split_to`.

**Zéro-copie vs simplicité** : commencez par une version claire, mesurez, puis introduisez les vues/Cow là où le profiling montre des allocations dominantes. Un parseur zéro-copie est plus difficile à faire correctement (durées de vie, échappements, erreurs) ; gardez des tests différentiels contre une version naïve et du fuzzing. Ne conservez jamais une `&str` vers un buffer réutilisé.

> **Erreur de débutant** : appeler `BufReader::lines()` ou `read_until` sans limite de taille, ou stocker une `&str` produite par un parseur zéro-copie dans une structure qui survit au buffer. La première erreur transforme une ligne de 1 Gio en allocation fatale ; la seconde ne compile généralement pas, mais un contournement avec `unsafe` ou `transmute` créerait une référence pendante. Définissez toujours une taille maximale par trame et par buffer, rejetez tôt (`413` ou fermeture), et possédez (`String`, `Bytes`) dès que la donnée doit dépasser la durée de vie du buffer d'entrée.

**Streaming et mémoire bornée** : traitez des fichiers/ensembles ligne par ligne ou par lots (`chunks`, `BufReader::lines` avec limite, itérateurs), évitez de charger tout en mémoire ; pour les traitements longs, fournissez une progression, un arrêt propre et des métriques. Pour les gros messages, fixez un budget et rejetez tôt (HTTP 413, code fermé) plutôt que d'allouer.

### 8.2.1 Framing, partial reads et budget mémoire

TCP est un flux d'octets : un `read` peut rendre un demi-en-tête, trois messages ou un octet du message suivant. Sans framing explicite, le parseur interprète des octets arbitraires comme des frontières et se désynchronise ; un attaquant peut exploiter cette confusion pour injecter un message ou provoquer une attente infinie. Trois familles de framing dominent : la **longueur préfixée** (un entier fixe indique la taille du corps, simple mais il faut valider la taille avant d'allouer), le **délimiteur** (ligne terminée par `\n`, CSV, protocole texte ; il faut gérer les échappements, les lignes vides et une longueur maximale), et la **taille fixe** (messages courts, mais gaspillage et évolution difficile). Un codec Tokio comme `Framed` avec `LengthDelimitedCodec` ou `LinesCodec` évite de réécrire l'état de découpage ; configurez toujours explicitement la taille maximale de trame ou de ligne, car la valeur par défaut n'est pas adaptée à votre budget mémoire.

Le budget se calcule avant de choisir un codec. Si 10 000 connexions conservent chacune 16 Kio de buffer, cela fait 160 Mio rien qu'en buffers, sans compter les tâches, les structures de connexion et les buffers du noyau ; avec une limite de trame d'1 Mio et 1 000 connexions, on atteint 1 Gio. Une limite de trame ne protège donc que si le nombre de connexions simultanées est lui aussi borné (sémaphore, quota par IP, limite de tâches). Pour un grand nombre de petites requêtes, un buffer de 8 à 16 Kio et une trame maximale de quelques dizaines de Kio suffisent souvent ; pour un transfert de fichiers, préférez un flux borné ou un protocole de type `Content-Length` avec écriture en morceaux, plutôt que de charger la pièce en mémoire. Les réponses ont le même problème : `write_all` peut être partiellement effectué, et une écriture lente ne doit pas bloquer tous les clients ni accumuler des messages dans une file non bornée.

Deux subtilités de concurrence frappent les adaptateurs réseau. D'abord, `read_exact` et les lectures en plusieurs morceaux ne sont pas des opérations atomiques du point de vue de l'annulation : si un timeout ou un `select!` abandonne le futur après avoir consommé une partie du flux, ces octets sont perdus pour l'appel suivant. Soit vous gardez l'état de lecture dans une structure qui survit à l'annulation, soit vous laissez la tâche de lecture propriétaire du flux et communiquez par canal, soit vous acceptez de fermer la connexion. Ensuite, une boucle qui lit des trames doit traiter tous les messages complets présents dans le buffer avant de relire (plusieurs trames par `read`), et refuser une trame de longueur nulle si elle n'a pas de sens métier, sous peine de boucle chaude ou de protocole désynchronisé. Testez avec des lectures fragmentées (un octet à la fois, `duplex`, `read_buf` aléatoire), des clients lents et des trames trop grandes. En production, instrumentez le nombre de trames rejetées, les octets bufferisés et le temps passé en attente d'un en-tête : une hausse de la mémoire par connexion ou des rejets `too large` précède souvent un incident plus grave.

### Exemple complet : parseur zéro-copie testable

Voici un mini-projet compilable qui applique la séparation domaine/adaptateur et le parsing emprunté. Créez-le avec `cargo new demo_parse`, puis remplacez `src/main.rs` par :

```rust
#[derive(Debug, PartialEq, Eq)]
pub struct Commande<'a> {
    pub nom: &'a str,
    pub valeur: &'a str,
}

pub fn parser_ligne(ligne: &str) -> Result<Commande<'_>, &'static str> {
    let ligne = ligne.trim_end_matches(|c| c == '\r' || c == '\n');
    let (nom, valeur) = ligne.split_once('=').ok_or("séparateur '=' manquant")?;
    if nom.is_empty() {
        return Err("nom vide");
    }
    if valeur.contains('\0') {
        return Err("octet nul interdit");
    }
    Ok(Commande { nom, valeur })
}

fn main() {
    let ligne = "mode=prod\n";
    match parser_ligne(ligne) {
        Ok(c) => println!("nom={} valeur={}", c.nom, c.valeur),
        Err(e) => eprintln!("erreur: {e}"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ligne_nominale() {
        assert_eq!(
            parser_ligne("mode=prod\r\n"),
            Ok(Commande { nom: "mode", valeur: "prod" })
        );
    }

    #[test]
    fn ligne_invalide() {
        assert!(parser_ligne("sans_separateur").is_err());
        assert!(parser_ligne("=valeur").is_err());
    }
}
```

**Lecture pas à pas du parseur.** `Commande<'a>` ne possède aucune chaîne : `nom` et `valeur` sont des slices du buffer d'entrée. `ligne.trim_end_matches(...)` enlève d'abord `\r` et `\n` sans allouer, puis `split_once('=')` rend deux vues autour du premier séparateur ou `None`. Les validations (`nom` non vide, pas d'octet nul) retournent des erreurs statiques avant de construire la valeur ; le `?` propage l'absence de séparateur. Le test nominal vérifie que `\r\n` est bien retiré et que les champs restent empruntés à la chaîne de test, qui vit assez longtemps. En production, remplacez le `&'static str` par un enum d'erreurs et ajoutez la limite de taille de ligne dans l'adaptateur, pas dans ce parseur sans I/O.

Exécutez et testez :

```bash
cargo run --quiet
cargo test --quiet
```

La sortie de `cargo run` doit être `nom=mode valeur=prod`, et les deux tests doivent passer. Ce code n'alloue aucune `String` pour les champs : `Commande<'a>` emprunte le buffer d'entrée, et le compilateur refuse de retourner une `Commande` qui survivrait à la chaîne passée à `parser_ligne`. C'est exactement le contrat d'un parseur zéro-copie : le domaine manipule des vues tant que le buffer est vivant, et l'adaptateur (lecture fichier, socket, CLI) décide s'il doit conserver une copie avec `to_owned()` ou `String`. Pour un vrai service, remplacez `main` par un adaptateur qui lit des lignes avec `BufRead`, limite la taille de chaque ligne (par exemple 4 Kio), rejette les entrées trop longues et transforme les erreurs en réponse ou code de sortie ; gardez `parser_ligne` sans I/O pour qu'il reste testable et réutilisable. Ajoutez ensuite des tests de propriétés (`proptest`) qui vérifient qu'aucune entrée arbitraire ne provoque de panique et que `parser_ligne(format!("{nom}={valeur}"))` restitue les champs attendus. Ce petit exemple montre aussi pourquoi les lifetimes ne sont pas un obstacle : elles rendent explicite la durée de vie du buffer et empêchent une utilisation après libération, sans coût à l'exécution.

## 8.3 Réseau, concurrence et observabilité

**Serveur réseau** : écoute, accept, limite de connexions (`Semaphore`), une tâche par connexion ou un pool/event-loop selon la charge, timeouts de lecture/écriture/idle, limites de framing, arrêt propre (SIGINT/SIGTERM, drain avec délai, fermeture des canaux). Utilisez TLS via `rustls` (configuré correctement : versions, suites, certificats, ALPN, mTLS si nécessaire) ou terminez TLS au proxy selon l'architecture ; ne réimplémentez pas la crypto.

**Concurrence** : partagez l'état immuable via `Arc`/références, utilisez des canaux bornés pour les messages et la backpressure, des `Semaphore` pour les ressources, des `JoinSet`/supervision pour les tâches, et des `CancellationToken` pour l'arrêt. Évitez les verrous tenus à travers `.await` ; si nécessaire, `tokio::sync::Mutex` et sections critiques courtes. Pour les opérations bloquantes, `spawn_blocking` avec un pool borné. Pour les charges CPU, un pool dédié/Rayon ; ne mélangez pas calculs longs et I/O sur les mêmes workers.

**Observabilité** : utilisez `tracing` (spans, champs structurés, niveaux, filtres) plutôt que des `println!` ; logs JSON en production, identifiant de corrélation, latence/débit/erreurs, saturation des files/du pool, version du binaire, sans secrets. Exposez des métriques (compteurs, histogrammes) via Prometheus/OpenTelemetry ou un endpoint interne ; instrumentez les frontières (requête, message, appel externe) sans surcharger le hot path. Alertes sur symptômes (latence de queue, taux d'erreur, saturation), pas seulement sur CPU. Tracez les erreurs avec leur chaîne de causes ; échantillonnez les traces en production.

**Déploiement** : binaire statique ou image minimale (distroless), utilisateur non root, système de fichiers en lecture seule, limites CPU/mémoire/pids, healthchecks, arrêt propre, logs sur stdout/stderr, configuration par environnement/fichier, secrets montés et non dans l'image. Fournissez une procédure de rollback et des métriques de démarrage (version, config validée).

### 8.3.1 Dimensionner la concurrence, la backpressure et l'arrêt

La loi de Little donne un ordre de grandeur solide pour dimensionner un service : le nombre moyen de requêtes en vol `L` vaut le débit `λ` multiplié par le temps de séjour `W`. À 2 000 requêtes/s et 150 ms de traitement, il y a en moyenne 300 requêtes en cours ; un `Semaphore` fixé à 400 laisse 33 % de marge pour les pics et les queues. Si le débit entrant monte à 3 000/s alors que la capacité de service reste à 2 000/s, la file croît de 1 000 requêtes/s et un file non bornée finit par consommer toute la mémoire ; une file bornée transforme la saturation en refus contrôlé (503/429 avec `Retry-After`) ou en ralentissement du producteur. Le taux d'utilisation `ρ = λ × W / capacité` approche 1 quand la file explose : à 80 % de charge, le temps d'attente augmente déjà fortement, et les histogrammes de latence le montrent mieux que la moyenne. Côté CPU, si une requête consomme 2 ms de calcul et que le débit est de 2 000/s, il faut 4 cœurs à 100 % juste pour le calcul : un pool de 8 workers n'est pas un luxe, c'est la marge nécessaire aux pics et au ramasse-miettes des allocations.

Les opérations bloquantes ont leur propre budget. `spawn_blocking` sort du pool async mais utilise un pool dont la taille par défaut est limitée (512 threads dans Tokio, selon configuration). Si 1 000 requêtes/s appellent une fonction C qui bloque 100 ms, il faut environ `1 000 × 0,1 = 100` threads bloquants simultanés ; à 5 000/s et 100 ms, on atteint 500 threads et le pool sature. Dans ce cas, la vraie réponse est de réduire le temps bloquant, d'augmenter un pool dédié avec borne, ou de passer par de l'I/O asynchrone, pas de lancer des threads sans limite. Pour un calcul CPU long, un pool dédié ou une file de travaux évite de voler les workers réseau qui doivent continuer à accepter et router les requêtes.

L'arrêt propre suit une séquence précise : passer la sonde de readiness à échec pour retirer l'instance du load balancer, cesser d'accepter de nouvelles connexions, laisser les requêtes en cours terminer jusqu'à une échéance de drainage, puis forcer la fermeture et quitter. Dans Kubernetes, le délai de grâce est de 30 s par défaut : un drainage de 20 à 25 s laisse une marge avant le `SIGKILL`. Les requêtes en vol doivent déjà avoir leur propre budget (par exemple 2 s), sinon un client lent retient un worker pendant tout le drainage. Pour HTTP/2, la fermeture gracieuse envoie `GOAWAY` et attend la fin des flux ; pour un protocole maison, prévoyez une trame de fermeture ou un `CancellationToken` partagé. Attention aux tâches détachées : un `spawn` sans `JoinSet`, sans canal de résultat ni journal d'erreur n'est pas attendu par l'arrêt et peut disparaître au milieu d'une écriture. Les tests d'arrêt envoient `SIGTERM` sous charge, vérifient que les réponses en cours aboutissent, qu'aucune nouvelle connexion n'est acceptée et que le code de sortie est propre ; un second signal peut forcer la sortie immédiate. Enfin, l'annulation d'un `select!` ou d'un `timeout` abandonne le futur : une écriture partielle, une transaction ouverte ou un verrou doivent être nettoyés par un `Drop` correct ou rendus idempotents, sinon la reprise laisse un état incohérent.

### 8.3.2 Observabilité : mesurer ce qui coûte et ce qui alerte

Un service lisible en incident expose trois signaux complémentaires : des **logs structurés** avec des champs stables (`request_id`, route normalisée, statut, latence, version), des **métriques** agrégées peu cardinales (taux, erreurs, durées, saturation) et des **traces** corrélées par un identifiant propagé. Le volume se dimensionne : 3 000 requêtes/s avec deux lignes de 300 octets par requête produisent environ 1,8 Mo/s, soit 155 Go par jour avant indexation ; passer à une ligne par requête ou échantillonner les logs de debug change l'ordre de grandeur de la facture et du temps de recherche. Ne journalisez jamais les en-têtes d'autorisation, les corps de requête sensibles ou les jetons ; utilisez un identifiant de corrélation et un identifiant d'utilisateur opaque si nécessaire. En Rust, `tracing` avec `#[instrument(skip(secret))]` et des champs explicites évite les pièges du formatage libre ; vérifiez aussi que le `Debug` des structures journalisées ne contient pas de secret.

La cardinalité des métriques est la principale cause d'explosion des coûts. Une métrique de latence étiquetée par route, statut et région peut avoir quelques milliers de séries, ce qui est gérable ; ajouter `user_id`, `request_id` ou une URL brute avec paramètres crée des millions de séries et fait échouer le stockage. Normalisez les routes (`/utilisateurs/{id}` plutôt que l'identifiant), bornez les valeurs des étiquettes et séparez les métriques des événements détaillés. Pour la latence, utilisez un histogramme avec des buckets adaptés à votre SLO (par exemple 5 ms à 2 s) et regardez p50, p99 et p999 ; la moyenne masque les queues. Un objectif de disponibilité à 99,9 % sur 30 jours autorise environ 43 minutes d'indisponibilité (0,001 × 43 200 minutes), et 99,95 % environ 21,6 minutes. Les alertes doivent viser les symptômes et la consommation du budget d'erreur (taux d'erreur et latence sur plusieurs fenêtres), pas seulement le CPU : un CPU élevé avec une latence normale peut être un service qui travaille bien, tandis qu'un CPU bas avec une latence qui explose signale un blocage, un verrou, une I/O ou une résolution DNS. Tracez les requêtes à un taux d'échantillonnage raisonnable (1 % en tête, conservation des erreurs en fin de chaîne si l'infrastructure le permet) et joignez l'identifiant de trace aux logs d'erreur : en incident, on veut relier la plainte utilisateur à une trace et à l'état d'une file, pas chercher dans des millions de lignes non corrélées. Journalisez aussi les paniques et les rejets de backpressure avec un compteur : ce sont souvent les premiers signes d'un problème de capacité.

> **En production / DevOps** : avant la mise en production, vérifiez trois choses sur le service : une limite de connexions et de taille de message est active, l'arrêt propre draine les requêtes dans le budget Kubernetes, et les métriques exposent latence, erreurs, saturation et files sans étiquette à forte cardinalité. Testez un client lent, une trame géante et un `SIGTERM` sous charge ; ce sont les scénarios qui distinguent un service robuste d'une démonstration qui ne tient que le cas nominal. Placez les secrets dans un montage ou un coffre, jamais dans l'image, et gardez un SBOM et un artefact signé pour chaque release.

## 8.4 Tests, revue et audit

**Pyramide** : tests unitaires du domaine et du parseur (cas normaux, limites, erreurs), tests d'intégration du serveur (port éphémère, client réel, timeouts, arrêt), tests de propriétés (`proptest`) pour les parseurs/encodeurs (aller-retour, invariants, pas de panique), fuzzing (`cargo-fuzz`) aux frontières binaires/réseau, Miri pour les modules `unsafe`, sanitizers pour la FFI, tests de charge pour la latence/backpressure. Tests déterministes : horloge/timers injectés (`tokio::time::pause`), pas de `sleep` arbitraire, pas de dépendance à l'ordre des tests. Couverture utile (pas un objectif absolu) et tests de régression pour chaque bug.

**Revue de code** : cherchez les invariants et les frontières (entrées non validées, `unwrap`/indexation, tailles non bornées, `unsafe` sans `SAFETY`, dépendances ajoutées, fuites de secrets, tâches non supervisées, annulation dangereuse, verrous à travers `.await`, erreurs avalées). Utilisez Clippy (`-D warnings` selon le contexte), fmt, `cargo deny`/audit en CI, et une checklist de revue (annexe B).

**Audit complet (TP 6)** : pour un projet donné (le vôtre ou open source) :

1. **Cartographier** : architecture, données sensibles, frontières de confiance, dépendances directes/transitives, zones `unsafe`/FFI, `build.rs`/proc-macros, points d'entrée réseau/fichier/CLI.
2. **Outils** : `cargo audit`, `cargo deny check`, `cargo geiger` (si installé), `cargo tree -d`, `cargo metadata`, `cargo outdated` (information), Clippy, tests, Miri/sanitizers sur les zones concernées.
3. **Revue manuelle ciblée** : validation des entrées, tailles/limites, crypto/RNG, secrets (`grep` ciblé, historique git, logs), permissions/déploiement, CI, gestion des erreurs/paniques, dépendances et `build.rs`.
4. **Dynamique** : fuzzing des parseurs, tests de charge/DoS (payloads profonds, grandes tailles), vérification des timeouts et de l'arrêt, observation des logs (pas de secrets).
5. **Rapport** : constats classés par sévérité (critique/élevé/moyen/faible) avec preuve, impact, correctif, effort ; quick wins vs refontes ; plan de vérification et de suivi. Ne confondez pas absence de vulnérabilité signalée et absence de risque ; documentez les risques acceptés.

Le corrigé du TP 6 (annexe E) fournit une grille de notation et un exemple de rapport.

**Lecture pas à pas du TP 6.** Travaillez sur un projet assez petit pour être lu en entier, ou sur une seule frontière d'un gros projet (parseur réseau, module FFI, pipeline de dépendances). Écrivez d'abord une cartographie d'une page : types du domaine, adaptateurs, points d'entrée, secrets, dépendances directes et `build.rs`. Récoltez les preuves automatiques (`cargo tree`, `audit`, `deny`, tests, Clippy) dans un dossier daté, puis relisez manuellement les cinq zones à plus fort impact : validation des entrées, tailles et conversions, `unsafe`/FFI, secrets/logs, CI et permissions. Pour chaque constat, notez la ligne exacte, reproduisez le problème par un test ou une commande, estimez l'impact et proposez un correctif avec son effort. Terminez par un plan en deux vagues : quick wins sous une journée et refontes structurantes ; vérifiez chaque correctif par un test de régression.

### 8.4.1 Ce que chaque test prouve, et combien il coûte

Les tests unitaires du domaine et du parseur sont la base : ils sont rapides, déterministes et locally ciblés, mais ils ne voient ni la configuration, ni le réseau, ni le comportement sous charge. Les tests d'intégration du serveur, sur un port éphémère (`127.0.0.1:0`), vérifient le câblage réel, les timeouts et l'arrêt ; ils sont plus lents et doivent rester peu nombreux. Les tests de propriétés explorent des entrées générées et réduisent automatiquement un contre-exemple, ce qui est excellent pour un parseur ou un encodeur, mais ils ne valent que par l'oracle : un test qui compare l'encodeur et le décodeur de la même implémentation peut passer alors que les deux partagent le même bug. Ajoutez une implémentation de référence naïve et un test différentiel pour les formats délicats.

Le fuzzing guidé par la couverture trouve des paniques, des débordements et des invariants violés sur des entrées que personne n'écrit à la main ; un fuzzer peut exécuter des milliers à des dizaines de milliers d'entrées par seconde selon le harnais, donc une nuit représente des centaines de millions d'exécutions, à condition de conserver le corpus et de le rejouer en régression. Il ne prouve pas l'absence de bug et ne trouve que ce que l'oracle exprime : si le parseur retourne une valeur fausse sans paniquer, ajoutez des assertions ou des tests de propriétés. Miri détecte l'UB, les violations d'aliasing et de provenance dans le code `unsafe`, mais il est souvent des dizaines à des centaines de fois plus lent, ignore le code C d'une FFI réelle et ne remplace pas les sanitizers (ASan/UBSan/TSan) exécutés sur des tests d'intégration. Pour un algorithme concurrent, Loom explore des entrelacements, au prix d'une explosion combinatoire : limitez le nombre de threads et d'opérations, ciblez les primitives critiques. Enfin, `cargo mutants` ou le test de mutation mesurent la qualité des assertions en modifiant le code et en vérifiant qu'un test échoue ; c'est coûteux à chaque commit, réservez-le à des modules critiques ou à des campagnes planifiées.

La règle pratique est de répartir les coûts : tests unitaires et propriétés rapides à chaque PR (objectif de quelques minutes), fuzzing/Miri/sanitizers et charge en nightly ou avant release, tests de régression ajoutés pour chaque bug corrigé. Rendez les tests déterministes en injectant l'horloge (`tokio::time::pause`), en fixant les graines, en évitant les `sleep` arbitraires et en isolant les ports et répertoires temporaires. Un test qui échoue une fois sur dix en CI consomme plus de temps qu'il n'en économise : cherchez la course ou l'hypothèse sur l'ordonnancement avant de le marquer « flaky ».

### 8.4.2 Revue de code : lire les frontières avant le style

Une revue utile commence par la question « qu'est-ce qui a changé dans les frontières de confiance ? », pas par l'indentation. Lisez d'abord les types et signatures publics : un nouveau `pub`, un champ exposé, une erreur élargie ou un paramètre `&mut` modifient le contrat. Ensuite les points d'entrée : une entrée externe est-elle validée avant allocation ou indexation, les tailles et profondeurs sont-elles bornées, les conversions utilisent-elles `try_into` plutôt que `as`, les chemins et redirections sont-ils contrôlés ? Passez aux blocs `unsafe` et `extern "C"` : chaque bloc doit avoir un commentaire `SAFETY` qui énonce les invariants (alignement, initialisation, aliasing, durée de vie, `Send`), et la revue doit vérifier que ces invariants tiennent aussi en cas d'erreur ou de panique. Cherchez ensuite les signaux de concurrence : verrou standard tenu à travers un `.await`, tâche `spawn` sans supervision, `select!` qui annule une écriture partielle, `JoinHandle` ignoré, canal non borné, `RwLock` ou `Mutex` dans un chemin chaud.

Côté dépendances, regardez le diff de `Cargo.lock`, l'arrivée d'un `build.rs` ou d'une proc-macro, l'activation d'une feature par défaut et toute modification de `.cargo/config.toml`. Une dépendance ajoutée pour économiser dix lignes de code peut valoir des centaines de milliers de lignes non auditées et un nouveau `build.rs` ; demandez pourquoi la bibliothèque standard ou une crate déjà présente ne suffit pas. Les signaux faibles dans le code applicatif méritent aussi une question : un `unwrap()` sur une valeur issue d'une entrée, un `clone()` ajouté dans une boucle chaude pour faire taire le borrow checker, un `#[allow(clippy::...)]` sans justification, un `let _ =` qui avale une erreur, un log qui ajoute un champ potentiellement sensible, une panique dans un callback FFI. Beaucoup de ces lignes compilent et passent les tests heureux ; elles ne se voient qu'en revue ou en incident.

La taille de la revue compte : au-delà de quelques centaines de lignes, l'attention chute et les frontières se noient dans le bruit. Préférez des PR découpées par intention (types/domaine, adaptateur, tests, dépendances) et laissez l'outillage traiter le formatage, Clippy, l'audit et les tests pour concentrer la lecture humaine sur les invariants. Une revue de sécurité n'est pas une chasse aux fautes de style : elle doit pouvoir répondre à « quel est le pire scénario avec une entrée malveillante, un client lent ou une dépendance compromise, et où est la limite qui l'empêche ? ».

> **À savoir expliquer** : pourquoi le domaine ne doit dépendre ni de Tokio ni du format de transport, pourquoi TCP exige un framing et des bornes, pourquoi un `Semaphore` et un canal borné limitent la mémoire, et pourquoi `cargo audit` + Clippy ne remplacent ni la revue des frontières ni le fuzzing.

## 8.5 Vérifiez votre compréhension

1. Pourquoi les types du domaine ne doivent-ils pas dépendre de Tokio ou de la base de données ?
2. Pourquoi un flux TCP doit-il être « framé », et que se passe-t-il sans framing ?
3. Pourquoi une architecture à crates multiples peut-elle améliorer la sécurité et la vitesse de build ?
4. Quels tests privilégier pour un parseur binaire, et pourquoi ?
5. Pourquoi `cargo audit` et Clippy ne suffisent-ils pas pour un audit de sécurité ?

**Éléments de réponse**

1. Parce que le domaine doit rester testable, réutilisable et indépendant des choix d'infrastructure :
    - Les dépendances I/O/runtime dans le domaine couplent la logique métier à un runtime et rendent les tests plus lourds et les changements plus coûteux.
    - Les adaptateurs traduisent les entrées/sorties.

2. Parce que TCP est un flux d'octets sans frontières de messages : les lectures peuvent contenir un message partiel, plusieurs messages ou des octets d'un message suivant.
    - Sans framing (longueur, délimiteur, codec), le parseur ne sait pas où commence/finit un message et peut désynchroniser ou allouer sans limite.

3. Parce que les dépendances d'une crate `core` sans I/O sont plus petites et plus faciles à auditer :
    - Les frontières empêchent les dépendances lourdes (Tokio, TLS, base) de contaminer le domaine, réduisent les features et découpent les compilations
    - La crate `unsafe`/FFI peut être isolée et testée séparément.

4. Des tests de propriétés (aller-retour, invariants, absence de panique sur entrées arbitraires), du fuzzing avec corpus et comparaison à une implémentation de référence, des tests de cas limites et de tailles invalides, et Miri/sanitizers si `unsafe`
    - Parce que les parseurs binaires sont exposés à des entrées malformées et que les bugs y sont souvent des cas limites ou des dépassements.

5. Parce qu'ils ne détectent que les problèmes connus ou certains motifs : un `cargo audit` ne voit pas les vulnérabilités inconnues, la logique, les secrets, les mauvaises configurations, les `build.rs` malveillants ou l'absence de limites
    - Clippy analyse la forme du code, pas les exigences de sécurité ni le comportement à l'exécution.


> **À retenir**
> - **Domaine au centre, adaptateurs autour, dépendances minimales et verrouillées.**
> - **Framing, limites, backpressure, timeouts et arrêt propre** sont non négociables pour un service réseau.
> - **Observabilité structurée et sans secrets** : logs, métriques, traces, corrélation.
> - **Tests différentiels + propriétés + fuzzing** pour les parseurs ; Miri/sanitizers pour l'`unsafe` ; audit outillé ET revue manuelle.

# À retenir — Rust en pratique pour ingénieurs systèmes

Cette fiche réunit les idées structurantes du cours Rust avant un entretien, une revue ou un incident. Elle ne remplace pas les TP.

## Les notions expliquées simplement

**Ownership, move et destruction.** Chaque valeur a un propriétaire unique ; à sa sortie de portée, `Drop` (destructeur automatique, libération à la sortie de portée) libère la ressource. Une affectation déplace la propriété, sauf pour `Copy` ; `clone()` copie explicitement. Analogie : un livre prêté à un seul détenteur. En production, pas de double libération.

**Emprunts et lifetimes.** `&T` autorise plusieurs lecteurs, `&mut T` un seul écrivain sans autre accès ; le borrow checker les refuse dans les combinaisons dangereuses. Une lifetime (`'a`) est une contrainte de compilation reliant une référence à sa donnée, pas une durée mesurée ; `&str` et `&[T]` sont des vues (adresse et longueur). Analogie : plusieurs lecteurs ou un seul annotateur, avec date de retour ; un conflit révèle une responsabilité mal placée.

**Traits, génériques et dispatch.** Un trait est un contrat de comportements ; un générique est spécialisé par type à la compilation (monomorphisation), d'où des appels directs, tandis que `dyn Trait` passe par une vtable (table de pointeurs de fonctions) pour l'hétérogène. Un `enum` fermé avec `match` exhaustif évite les deux coûts. Analogie : un menu sans la recette. Choisissez selon le chemin critique et le binaire.

**Erreurs, `Result` et contexte.** `Result<T, E>` et `Option<T>` rendent échec et absence visibles dans le type ; `?` propage en convertissant via `From`. `panic!` est réservé aux invariants cassés et ne doit pas traverser une frontière C. `thiserror` type les erreurs de bibliothèque, `anyhow` ajoute du contexte dans les binaires, `Error::source()` garde la cause. Analogie : colis renvoyé avec motif. En production, ces catégories diffèrent.

**Concurrence.** Une data race (accès concurrent dont un écrit sans synchronisation) est interdite en Rust sûr ; une race condition (résultat dépendant de l'ordre) relève de la conception. `Send` permet le transfert entre threads, `Sync` le partage par référence. Un canal borné bloque le producteur s'il est plein (backpressure). `Mutex` protège une section critique (empoisonnée après panique sous verrou), `RwLock` accepte plusieurs lecteurs ou un écrivain, les atomiques exigent un ordre mémoire précis. Analogie : convoyeur borné et salle à clé unique. Mesurez la contention ; ne verrouillez pas pendant une E/S.

**Async, futures et runtime.** Un `Future` est une machine à états paresseuse : il n'avance que lorsqu'un runtime l'appelle via `poll` et enregistre un waker. `async`/`await` suspend la tâche ; Tokio fournit ordonnanceur, timers et entrées/sorties non bloquantes. `tokio::spawn` crée une tâche détachée (`Send + 'static`), `spawn_blocking` sort un appel bloquant des workers, l'annulation abandonne le future. Analogie : recettes avancées au comptoir. Un appel bloquant gèle le worker ; bornez concurrence, files et échéances.

**Mémoire et performance.** Taille et alignement déterminent les octets déplacés ; `Vec` et `String` ont longueur et capacité, dépasser la capacité réalloue et copie. `Box` possède sur le tas, `Cow` emprunte puis clone si modification, les itérateurs sont paresseux et `collect()` matérialise ; la zéro-copie produit des vues sur le buffer. On mesure (`criterion`, `black_box`, `perf`, flamegraph, `heaptrack`) avant d'optimiser. Analogie : étagère extensible ; la bonne structure prime sur les micro-optimisations.

**Unsafe, FFI et invariants.** `unsafe` autorise des opérations non vérifiables (pointeurs bruts, `transmute`, FFI) sans désactiver le borrow checker ; l'UB (comportement indéfini) n'a plus de sémantique garantie et ses symptômes apparaissent loin de la faute. Chaque bloc porte un commentaire `SAFETY`, chaque fonction `unsafe` une section `# Safety`. La FFI (interface de fonctions étrangères) exige une ABI (interface binaire) : `#[repr(C)]`, `CString`/`CStr`, propriété des allocations, paniques confinées. `Pin` bloque le déplacement des valeurs auto-référencées ; Miri, sanitizers et fuzzing sont des preuves partielles. Analogie : douane signée ; encapsulez derrière une API sûre.

**Sécurité et chaîne d'approvisionnement.** `Cargo.lock` fige les versions et `--locked` échoue si Cargo doit le modifier. `cargo audit` compare aux avis RustSec (vulnérabilités), `cargo deny` applique licences/sources/doublons, `cargo vet` documente une revue. `build.rs` et macros procédurales s'exécutent à la compilation avec les droits du runner : surface d'attaque. Le typosquatting vise un nom proche d'un crate (paquet Rust) ; une version yankée n'est plus proposée ; les features sont additives. On produit SBOM (inventaire des composants) et provenance. Verrouillez, auditez, protégez les secrets (`zeroize`, `secrecy`) et n'utilisez jamais deux fois un nonce (nombre à usage unique).

**Service réel.** On sépare domaine (règles sans entrées/sorties), adaptateurs (réseau, stockage, CLI, FFI) et composition dans `main`, erreurs traduites aux frontières. Sur TCP (transport orienté flux), le framing délimite les messages et gère les lectures partielles ; files et sémaphores bornés appliquent la backpressure et la loi de Little relie opérations en vol, débit et latence. Observabilité (journaux structurés, métriques, traces), SLO (objectif) et budget d'erreur guident l'exploitation. Analogie : aéroport et salle d'embarquement. Tests différentiels, propriétés, fuzzing, Miri, Loom et mutation prouvent des propriétés complémentaires.

## L'essentiel en 10 idées

1. **L'ownership est une conception.** Qui possède une donnée et pour combien de temps détermine l'API et la sûreté ; un conflit révèle une responsabilité mal placée. Piège : multiplier les `clone()`.

2. **Emprunter par défaut.** Slices et `&str` évitent les copies ; l'appelant conserve le buffer aussi longtemps que les vues vivent. Piège : référence vers une variable locale.

3. **Le dispatch est un coût.** Génériques pour les chemins critiques, `dyn Trait` pour l'hétérogène, `enum` pour un ensemble fermé. Piège : croire le statique toujours meilleur.

4. **Les erreurs récupérables se retournent.** `Result`, `?` et `From` rendent la propagation lisible ; `panic!` reste un bug. Piège : `unwrap()` sur une entrée utilisateur ou panique traversant une frontière C.

5. **Rust interdit les data races, pas les races logiques.** `Send`/`Sync` protègent le partage ; la cohérence d'une séquence reste à concevoir. Piège : croire qu'un `Mutex` rend atomique une opération composée.

6. **Les canaux bornés sont une conception.** Une file non bornée transforme un pic en épuisement mémoire. Piège : tâches et messages sans limite, latence jugée en moyenne.

7. **Un future ne tourne pas tout seul.** Il progresse quand le runtime le poll ; l'abandon l'annule, donc une opération partielle doit être idempotente. Piège : appel bloquant ou `JoinHandle` ignoré.

8. **`unsafe` est un contrat local.** Le commentaire `SAFETY` énonce les invariants (pointeur valide, initialisé, aligné, vivant, sans aliasing). Piège : croire qu'`unsafe` désactive les vérifications.

9. **La chaîne de build fait partie du produit.** `Cargo.lock` commité, `--locked` en CI, audit, `cargo deny`, attention à `build.rs` et aux macros. Piège : confondre verrouillage et innocuité.

10. **Mesurer, borner, observer.** Benchmarks, profilage, backpressure, timeouts, métriques et SLO pilotent les décisions. Piège : optimiser sans profil, déployer sans canari, journaliser des secrets.

## Le modèle mental en une page

```text
entrées (réseau, fichier, CLI, FFI)
        │  frontière de confiance : framing, limites, validation
        ▼
adaptateurs (erreurs traduites, allocation contrôlée)
        │
        ▼
domaine : types, enums, invariants ──▶ décision métier
        │
        ▼
sorties / stockage / réponse ──▶ logs, métriques, traces
```

Les données non fiables descendent vers des types qui rendent les états invalides difficiles à représenter ; les adaptateurs bornent et le domaine reste pur.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Construire | `cargo build --release --locked` | `Cargo.lock`, versions, features | Cargo modifie le verrou en CI |
| Doublons | `cargo tree -d` | versions multiples, features | ignorer un doublon actif |
| Auditer | `cargo audit` ; `cargo deny check` | avis RustSec, licences, sources | croire qu'un audit suffit |
| Format et lint | `cargo fmt --check` ; `cargo clippy --all-targets -- -D warnings` | avertissements | tolérer un avertissement |
| Tester | `cargo test --all-features` ; `cargo nextest run` | échecs, ignorés | pas d'intégration |
| Vérifier l'`unsafe` | `cargo +nightly miri test` ; sanitizers ; chercher `SAFETY` | UB, alias | Miri ne couvre pas la FFI |
| Fuzzer | `cargo +nightly fuzz run parse_input` | crashs, invariants | fuzzer sans corpus |
| Mesurer | `cargo bench` ; `perf stat` ; flamegraph | cycles, cache, allocations | comparer une seule moyenne |
| Diagnostiquer | `ps -o pid,rss,cmd -p <pid>` ; `/proc/<pid>/status` | mémoire résidente (RSS), threads | tuer avant de collecter |
| Relire la concurrence | canaux, verrous, `spawn_blocking`, `JoinSet` | files bornées, I/O sous verrou | spawn non supervisé, file infinie |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Cloner pour satisfaire le compilateur | copies inutiles | emprunter, `&str`/slices ou `Cow` |
| Garder un verrou pendant une entrée/sortie | contention, latence en cascade | section critique courte, verrou par clé |
| `unwrap()` sur une entrée externe | panique du service | `Result` et contexte |
| Retourner une référence locale | erreur de compilation, sinon fuite | retourner une valeur possédée ou lier la lifetime |
| Appel bloquant dans une tâche async | worker gelé, tout ralentit | `spawn_blocking` ou pool dédié |
| Canal ou nombre de tâches non borné | mémoire et latence explosent | canal borné, sémaphore, timeout, rejet précoce |
| `unsafe` sans commentaire ni test | UB invisible | wrapper sûr, `SAFETY`, Miri, sanitizers, fuzzing |
| Dépendance non verrouillée | build non reproductible | `Cargo.lock` commité, `--locked`, audit et revue |

## Ce qu'il faut savoir expliquer à l'oral

**Pourquoi Rust n'a-t-il pas de ramasse-miettes ?** Chaque valeur a un propriétaire unique, détruite à la sortie de portée ; les emprunts sont vérifiés à la compilation.

**Générique, `dyn Trait` ou `enum` ?** Le générique spécialise à la compilation (rapide, binaire plus gros) ; `dyn Trait` accepte l'hétérogène via une vtable ; l'`enum` est fermé et donne un `match` exhaustif.

**Quand et pourquoi `unsafe` ?** Quand le compilateur ne peut pas vérifier (FFI, pointeur brut). On documente les invariants dans `SAFETY`, on encapsule dans une API sûre et on teste avec Miri et fuzzing.

**Data race ou race condition ?** La data race est un accès concurrent non synchronisé dont au moins un écrit : Rust l'interdit en code sûr. La race condition est un résultat dépendant de l'ordre, même protégé.

**Pourquoi un future est-il paresseux ?** Il ne fait rien avant d'être poll par un runtime ; il enregistre un waker et rend la main quand il attend. Non attendu ni spawné, il ne s'exécute pas.

**Pourquoi `build.rs` est-il une surface d'attaque ?** Il s'exécute à la compilation avec les droits du runner CI et peut lire fichiers ou réseau. On le relit, on limite les crates concernés et on verrouille les dépendances.

## Mini-scénario

14 h 20, le p99 (99e percentile) d'un service de messages dépasse le SLO ; les files croissent et les timeouts se multiplient.

1. **Constater sans casser.** Lire latence, saturation et files, corréler au dernier déploiement, conserver journaux, traces et profil.
2. **Qualifier le goulot.** Vérifier canaux bornés, verrous tenus pendant des E/S, tâches `spawn` non supervisées, appel bloquant sur worker Tokio ; `perf` confirme.
3. **Reproduire en charge contrôlée.** Rejouer un trafic représentatif, observer files, allocations et latence de queue ; chercher une régression.
4. **Corriger à la source.** Borner canal et concurrence, ajouter timeout et échéance, déporter le blocage dans `spawn_blocking`, réduire la section sous verrou.
5. **Déployer par palier.** Promouvoir le même binaire, envoyer une petite fraction, comparer p99, erreurs et débit, puis élargir avec retour arrière.
6. **Capitaliser.** Consigner chronologie, cause et actions, mettre à jour runbook et alertes, vérifier que le test de charge aurait détecté la régression.

## Si vous ne retenez que cinq choses

- Ownership et emprunts rendent propriété et durée de vie explicites.
- `Result` et `Option` placent l'échec dans le type ; `panic!` est un bug, `unsafe` un contrat.
- Rust interdit les data races ; le reste exige files bornées et verrous courts.
- Un future ne progresse que poll par un runtime : jamais de blocage.
- Mesurez avant d'optimiser, auditez Cargo, exploitez avec SLO et retour arrière.

# Examen final — Rust en pratique

**Durée conseillée** : 1 h 30 · Partie 1 sans documents ; parties 2 et 3 avec la documentation standard et l'accès à une machine si possible. **Corrigés en annexe E.** **Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif est de raisonner en termes d'invariants, de propriété, de coûts et de risques, pas de réciter une syntaxe.

## Partie 1 — Questions de compréhension (30 points)

Répondez en 3 à 6 lignes par question, en justifiant.

1. **(3 pts)** Expliquez pourquoi le code suivant ne compile pas et proposez deux corrections de styles différents :
   ```rust
   fn first_word(s: &String) -> &str { &s[..s.find(' ').unwrap_or(s.len())] }
   fn main() { let mut s = String::from("hello world"); let w = first_word(&s); s.clear(); println!("{w}"); }
   ```
2. **(3 pts)** Pourquoi `Rc<T>` n'est-il pas `Send`, et pourquoi `Arc<T>` ne suffit-il pas à rendre `T` modifiable depuis plusieurs threads ?
3. **(3 pts)** Un `Mutex<T>` protège une structure lue souvent et modifiée rarement. Quand `RwLock` aide-t-il, et quels pièges peut-il introduire (famine, coût, poison) ?
4. **(3 pts)** Pourquoi `async fn` retourne-t-il un futur paresseux ? Que se passe-t-il si l'on écrit `let f = handler();` sans `.await` ni `spawn`, et quels avertissements le compilateur émet-il ?
5. **(3 pts)** Expliquez la différence entre annulation coopérative d'un futur et `abort` d'une tâche. Pourquoi une écriture réseau partielle rend-elle l'annulation délicate ?
6. **(3 pts)** Pourquoi `Vec<T>` peut-il être déplacé sans que ses éléments le soient, et pourquoi ce n'est pas le cas d'un futur auto-référencé ? Quel rôle joue `Pin` ?
7. **(3 pts)** Pourquoi `transmute::<u8, bool>(2)` est-il un comportement indéfini même si l'on n'affiche jamais le booléen ? Donnez un autre exemple de valeur invalide produite par `transmute`.
8. **(3 pts)** Pourquoi un `build.rs` d'une dépendance est-il une surface d'attaque, et quelles mesures prenez-vous dans une CI qui construit des crates non fiables ?
9. **(3 pts)** Pourquoi `cargo audit` peut-il afficher « 0 vulnérabilité » alors qu'un service reste vulnérable ? Citez au moins trois angles morts.
10. **(3 pts)** Dans un service qui journalise les erreurs, pourquoi `Debug` sur une structure contenant un token est-il dangereux, et comment concevoir le type pour l'éviter ?

## Partie 2 — Analyse et code (30 points)

### Exercice 2.1 — Borrow checker et conception d'API (12 points)

On veut écrire un cache en mémoire qui stocke des entrées `String` et expose :

```rust
pub struct Cache { /* ... */ }
impl Cache {
    pub fn get(&mut self, key: &str) -> Option<&str> { todo!() }
    pub fn insert(&mut self, key: String, value: String) { todo!() }
}
```

1. **(4 pts)** Pourquoi une méthode `get(&self, key: &str) -> Option<&str>` qui retourne une référence vers une valeur interne est-elle difficile à écrire avec un `HashMap` et à utiliser ? Expliquez le lien entre durée de vie du retour et mutation du cache.
2. **(4 pts)** Proposez deux API alternatives : l'une retournant une référence avec une durée de vie correcte, l'autre évitant le conflit par un type possédé ou un mécanisme d'emprunt partagé (par exemple `Rc<str>`, `Arc<str>`, ou un index/génération). Donnez leurs avantages et inconvénients.
3. **(4 pts)** Un appelant écrit : `let v = cache.get(k); cache.insert(k2, v2); use(v);`. Expliquez pourquoi cela ne compile pas avec une API retournant `&str`, et comment le concevoir pour que l'appelant n'ait pas à cloner inutilement dans le cas courant.

### Exercice 2.2 — Concurrence et cohérence (10 points)

Un service multi-thread partage un compteur de métriques par clé (par exemple `HashMap<String, u64>`) derrière un `Mutex`, et un second compteur global `AtomicU64`. Chaque requête fait un `lock()`, cherche/insère la clé, incrémente, libère, puis incrémente le global. Sous forte charge, les temps de verrouillage augmentent et le débit plafonne.

1. **(3 pts)** Identifiez au moins trois sources de coût/contention dans ce schéma.
2. **(4 pts)** Proposez une conception qui réduit la contention : sharding par thread/cœur, compteurs par cœur avec agrégation, ou métriques par tâche avec fusion. Discutez la sémantique (exactitude vs approximation) et la taille mémoire.
3. **(3 pts)** Comment garantiriez-vous qu'aucune métrique n'est perdue à l'arrêt, et comment testeriez-vous la cohérence sous charge ?

### Exercice 2.3 — Unsafe et FFI (8 points)

On expose une fonction C `int parse(const char *s, size_t n, struct result *out);` qui remplit `out` et retourne 0 ou un code d'erreur. Un développeur propose :

```rust
pub unsafe fn parse_rs(s: &str) -> Result<ResultStruct, i32> {
    let mut out: MaybeUninit<ResultStruct> = MaybeUninit::uninit();
    let rc = parse(s.as_ptr() as *const c_char, s.len(), out.as_mut_ptr());
    if rc == 0 { Ok(out.assume_init()) } else { Err(rc) }
}
```

1. **(4 pts)** Relevez au moins trois problèmes potentiels dans ce code (types C, chaîne, `MaybeUninit`, `unsafe`, code d'erreur).
2. **(4 pts)** Proposez une signature et une implémentation plus sûres, avec les invariants documentés et les tests à ajouter.

## Partie 3 — Études de cas (40 points)

### Cas 1 — Le service de parsing qui « consomme toute la mémoire » (20 points)

Un service Rust (Tokio) reçoit des messages sur TCP, délimités par `\n`, et parse des lignes JSON en `serde_json::Value`. Il stocke chaque message parsé dans un `Vec<Message>` partagé dans un `Arc<Mutex<Vec<Message>>>` pour l'historique, et expose un endpoint HTTP qui renvoie l'historique complet. Un client envoie des lignes de 10 Mo, un autre ouvre 5 000 connexions sans lire les réponses. Le service finit `OOMKilled` ; les logs montrent des `unwrap()` sur `serde_json::from_str` et des tâches Tokio dont les `JoinHandle` sont ignorés.

**Questions** :

1. **(6 pts)** Identifiez au moins cinq problèmes distincts et reliez chacun à un mécanisme (mémoire, concurrence, DoS, robustesse, observabilité).
2. **(7 pts)** Proposez une architecture et des correctifs concrets (framing/limites, parsing, stockage, concurrence/backpressure, gestion des erreurs, arrêt) en explicitant les invariants.
3. **(7 pts)** Décrivez les tests et mesures à mettre en place pour prouver que les correctifs fonctionnent (charge, mémoire, latence, fuzzing, tests d'annulation, métriques).

### Cas 2 — La bibliothèque `unsafe` qui « ne fuit pas » (20 points)

Une crate `fastbuf` expose `pub unsafe fn from_parts(ptr: *mut u8, len: usize) -> FastBuf` qui prétend prendre possession d'un buffer alloué par `malloc`, et `pub fn into_parts(self) -> (*mut u8, usize)`. Elle est utilisée depuis Rust et depuis C. Un audit trouve : (a) `from_parts` ne documente aucune précondition ; (b) `into_parts` consomme le `FastBuf` mais la destruction libère quand même via `free` ; (c) un callback C est appelé sans `catch_unwind` ; (d) des tests Miri échouent sur un `from_raw_parts` avec pointeur nul et longueur nulle ; (e) `build.rs` télécharge une archive sans vérifier son hash.

**Questions** :

1. **(6 pts)** Expliquez le risque de chaque constat (a)-(e) et les conséquences possibles en production.
2. **(7 pts)** Proposez une refonte de l'API (propriété, type de pointeur, `NonNull`, `Box::into_raw`/`from_raw`, `free` explicite, `#[repr(C)]`, marqueurs `Send`/`Sync` si pertinents, callbacks et paniques) et les commentaires `SAFETY` attendus.
3. **(7 pts)** Décrivez le plan de tests et de vérification : Miri, ASan/UBSan, Valgrind, fuzzing, tests d'intégration C, vérification du `build.rs` et de la chaîne d'approvisionnement. Que ne peuvent pas détecter ces outils ?

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Invariants et propriété | Confond safe/unsafe, pas de contrat | Contrats clairs, lifetimes cohérentes | Justifie les choix, identifie les limites |
| Concurrence et async | Verrous bloquants, tâches non supervisées | Bonnes primitives, limites de base | Backpressure, annulation, cohérence, mesure |
| Performance et mémoire | Optimisation sans mesure | Allocations identifiées, benchmark | Profilage, compromis documentés |
| Sécurité de la chaîne | Ignore dépendances/FFI/secrets | Mesures de base | Menaces, CI, tests, réponse aux incidents |
| Communication | Confus | Structuré | Priorisé, actionnable, vérifiable |

> **Consigne** : toute réponse qui recommande de retirer les limites, de supprimer les vérifications (Miri, tests, `catch_unwind`) ou de copier du `unsafe` sans contrat ne peut pas obtenir la note maximale.

# Annexe A — Glossaire

| Terme | Définition opérationnelle |
|---|---|
| **Allocation** | Réservation de mémoire sur le tas (par exemple `Box::new`, `Vec::push` quand la capacité est dépassée, `String`, `format!`). Coût non nul : allocateur, initialisation, cache. |
| **Arc / Rc** | Pointeur intelligent à comptage de références ; `Rc` non atomique (mono-thread), `Arc` atomique (partageable entre threads). `Arc<T>` ne rend pas `T` mutable sans intériorité/verrou. |
| **Async / Future** | Calcul suspendu représenté par un type qui implémente `Future` ; paresseux, il faut le poller (`.await`, `spawn`). `async fn` compile en machine à états. |
| **Backpressure** | Mécanisme qui ralentit ou rejette un producteur quand les ressources (file, permis, buffer) sont saturées, afin de borner la mémoire et préserver la latence. |
| **Borrow checker** | Vérification statique des règles d'emprunt : à tout instant, soit une seule référence mutable, soit plusieurs références immuables ; les références ne survivent pas à leur propriétaire. |
| **Box** | Pointeur possédant vers le tas ; une allocation par `Box` ; utile pour les types récursifs, les traits objets, les gros types. |
| **`build.rs`** | Script de build exécuté à la compilation d'une crate ; peut exécuter du code arbitraire et constitue une surface d'attaque supply chain. |
| **`Cargo.lock`** | Verrouillage des versions exactes des dépendances (y compris transitives) ; à committer pour les applications et à utiliser avec `--locked` en CI. |
| **`cargo audit` / `cargo deny`** | Outils d'analyse des dépendances : avis RustSec, licences, sources, doublons. Ils ne remplacent pas une revue de sécurité. |
| **`Cow`** | Clone-on-write : emprunte (`Borrowed`) ou possède (`Owned`) ; évite des copies quand aucune transformation n'est nécessaire. |
| **Data race** | Accès concurrent à la même donnée dont au moins un est une écriture sans synchronisation ; interdit en Rust sûr, détectable par Miri/TSan sur le code testé. |
| **`Drop`** | Trait de destructeur exécuté quand une valeur sort de portée (ou est droppée explicitement) ; libère les ressources possédées. |
| **FFI** | Foreign Function Interface : appels entre Rust et C/autres langages ; nécessite ABI (`extern "C"`, `#[repr(C)]`), gestion explicite de la propriété et des erreurs. |
| **Framing** | Découpage d'un flux d'octets en messages (longueur préfixée, délimiteur, codec) ; indispensable sur TCP, qui est un flux sans frontières. |
| **Fuzzing** | Génération aléatoire/guidée d'entrées pour trouver des paniques, boucles infinies ou UB ; `cargo-fuzz`/libFuzzer, corpus, comparaison à une référence. |
| **Lifetime (`'a`)** | Durée de validité d'une référence, vérifiée statiquement ; les annotations explicites relient les entrées/sorties et expriment les contrats d'API. |
| **Miri** | Interpréteur Rust qui détecte une partie des comportements indéfinis (aliasing, OOB, données non initialisées) dans le code exécuté par les tests ; ne couvre pas la FFI C. |
| **Monomorphisation** | Génération de code spécialisé par type pour les génériques/traits (dispatch statique) ; zéro coût d'indirection mais augmente la taille du binaire et le temps de compilation. |
| **`MaybeUninit`** | Type représentant une valeur potentiellement non initialisée ; ne jamais lire avant initialisation ; utilisé pour FFI/buffers et `Vec::set_len`. |
| **NPO / Niche optimization** | Optimisation de layout où une valeur invalide d'un type (référence nulle, `NonZero`) représente une variante, par exemple `Option<&T>` fait la taille d'un pointeur. |
| **Ownership** | Propriété unique d'une valeur ; transférée par move ou empruntée (référence) ; à la fin de la vie du propriétaire, la valeur est droppée. |
| **Panic / unwind** | Erreur non récupérable qui déroule la pile (par défaut) ou abortit ; ne doit pas traverser une frontière `extern "C"` ; `catch_unwind` pour rattraper. |
| **`Pin` / `Unpin`** | `Pin` empêche de déplacer une valeur pointée pour les types non-`Unpin` (auto-référencés, futurs) ; `Unpin` marque les types que l'on peut déplacer sans risque. |
| **`poll` / waker** | Un `Future` est avancé par `poll` ; `Poll::Pending` est accompagné d'un waker qui notifie le runtime quand réessayer. |
| **`repr(C)` / `repr(transparent)`** | Contrôle du layout pour l'ABI/FFI (`repr(C)`) ou newtype sans surcoût (`repr(transparent)`). |
| **SAFETY comment** | Commentaire expliquant pourquoi un bloc `unsafe` respecte ses invariants ; attendu pour toute utilisation d'`unsafe`, avec section `# Safety` pour les fonctions `unsafe`. |
| **`Send` / `Sync`** | `Send` : peut être transféré entre threads ; `Sync` : peut être partagé par références entre threads (`&T: Send`). Implémentations manuelles = `unsafe` à justifier. |
| **`serde`** | Cadre de sérialisation/désérialisation ; sûr par défaut mais exposé au DoS par tailles/profondeur/allocations non bornées. |
| **`thiserror` / `anyhow`** | `thiserror` pour des erreurs typées de bibliothèque ; `anyhow` pour le contexte dans les binaires/outils. |
| **`tokio::spawn`** | Crée une tâche asynchrone détachée ; exige `Send + 'static` ; superviser son `JoinHandle` (panique/annulation). |
| **`transmute`** | Conversion brute entre types de même taille ; peut produire des valeurs invalides (UB) ; à éviter au profit de conversions explicites/`bytemuck`. |
| **`unsafe`** | Autorise des opérations non vérifiées (pointeurs bruts, FFI, traits `unsafe`) ; contrat d'invariants à documenter et tester. |
| **Zéro-copie** | Technique qui évite de dupliquer les données en empruntant le buffer d'entrée (slices/`Bytes`/`Cow`) ; attention aux durées de vie, échappements et validations. |

# Annexe B — Checklists et modèles

## B.1 Revue de code Rust

**Propriété et API**

- [ ] Les types du domaine ne dépendent pas d'I/O, de Tokio, de la couche de stockage ou du format de transport.
- [ ] Les identifiants/unités sont distingués par des newtypes ; les états fermés par des enums.
- [ ] Les fonctions empruntent (`&str`, `&[T]`, `impl AsRef`) plutôt que d'exiger `String`/`Vec` quand la propriété n'est pas nécessaire.
- [ ] Les lifetimes explicites sont justifiées ; pas de `'static` ajouté pour contourner un problème de conception sans raison (tâche, cache, thread).
- [ ] Pas de `clone()`/`to_string()`/`collect()` dans un chemin chaud sans justification mesurée.
- [ ] Les traits sont utilisés pour l'abstraction réelle ; pas de `dyn` dans un hot path sans mesure.

**Erreurs et robustesse**

- [ ] Pas de `unwrap()`/`expect()` sur une entrée externe, un fichier, un réseau ou une donnée utilisateur ; les invariants internes sont documentés.
- [ ] Les erreurs sont typées dans les bibliothèques ; le contexte est ajouté aux frontières ; les messages ne contiennent pas de secrets.
- [ ] Toute entrée est validée : taille, encodage, plage, profondeur, nombre d'éléments, temps.
- [ ] Les tailles de messages, files, caches, connexions et tâches sont bornées.
- [ ] Les timeouts, l'annulation et l'arrêt propre sont gérés et testés.
- [ ] Les opérations critiques pour la cohérence ne sont pas laissées dans un état partiel en cas d'annulation.

**Concurrence et async**

- [ ] Pas d'opération bloquante (I/O, sommeil, calcul long, `std::sync` long) dans une tâche async ; `spawn_blocking`/pool dédié utilisé.
- [ ] Pas de verrou tenu à travers `.await` sans nécessité ; `tokio::sync::Mutex` seulement si requis.
- [ ] Canaux bornés pour la backpressure ; tâches supervisées (`JoinHandle`, `JoinSet`), erreurs et paniques comptées.
- [ ] Pas de `select!` sur des futurs non annulables sans précaution ; les pertes de messages sont comprises.
- [ ] `unsafe impl Send/Sync` justifié ; pas d'accès non synchronisé à des données partagées.

**`unsafe` et FFI**

- [ ] Chaque bloc `unsafe` a un commentaire `SAFETY` précis ; chaque fonction `unsafe` a une section `# Safety`.
- [ ] Pointeurs : non nuls (`NonNull`), alignés, initialisés, valides pendant la durée d'utilisation ; pas d'aliasing `&mut`.
- [ ] `MaybeUninit` jamais lu avant initialisation ; `transmute` évité ou prouvé.
- [ ] ABI FFI : `extern "C"`, `#[repr(C)]`, types C exacts, chaînes `CString`/`CStr`, `#[no_mangle]` si export.
- [ ] Propriété mémoire explicite (qui alloue, qui libère, avec quel allocateur) ; pas de double libération/fuite.
- [ ] Aucune panique à travers `extern "C"` (`catch_unwind`/abort) ; callbacks sûrs (réentrance, threads).
- [ ] Miri (pour le code Rust exercé) et ASan/UBSan/Valgrind (pour la FFI) passent ; fuzzing aux frontières.

**Sécurité et chaîne d'outils**

- [ ] `Cargo.lock` commité, build CI `--locked` ; dépendances ajoutées revues (mainteneur, licence, features, `build.rs`).
- [ ] `cargo audit`/`cargo deny` en CI ; pas de vulnérabilités critiques/hautes non traitées ; exceptions documentées.
- [ ] Crypto : bibliothèque éprouvée, API de haut niveau, nonces uniques, RNG cryptographique, pas de crypto maison.
- [ ] Secrets : absents du code, des logs, des erreurs, des images et des core dumps ; types redacted ; sources externes ; durée de vie limitée.
- [ ] Désérialisation bornée (tailles, profondeur, allocations) ; `deny_unknown_fields` si pertinent.
- [ ] Permissions minimales (non root, système de fichiers lecture seule, capabilities/seccomp, réseau limité) ; image minimale.
- [ ] CI : fmt, clippy, tests, audit/deny, sanitisers/Miri sur les zones sensibles, artefacts signés/SBOM.

## B.2 Checklist d'audit de sécurité d'un projet Rust (TP 6)

**Périmètre**

- [ ] Dépôt, révision auditée, version du projet, date, auditeur, périmètre (crates, binaires, déploiement, CI).
- [ ] Diagramme des flux et des frontières de confiance (Internet ↔ service ↔ DB ↔ tiers ↔ C/FFI).
- [ ] Actifs : secrets, données personnelles, clés, états financiers/ordres, permissions.

**Inventaire et outils**

- [ ] `cargo tree`, `cargo tree -d`, `cargo metadata` : dépendances directes/transitives, doublons, features activées.
- [ ] `cargo audit`, `cargo deny check`, `cargo geiger` (information), versions/outils documentés.
- [ ] Zones `unsafe`/FFI, `build.rs`, proc-macros, `extern`, `#[no_mangle]`, types `repr` : recensés et lus.
- [ ] `Cargo.lock` présent/cohérent, sources (crates.io/git épinglé), licences, mainteneurs des crates critiques.

**Revue manuelle**

- [ ] Entrées réseau/fichier/CLI/env : validation, limites, timeouts, profondeur, encodage.
- [ ] Authn/authz : vérification côté service, moindre privilège, sessions/tokens, jetons expirants.
- [ ] Crypto/RNG/mots de passe : usages, paramètres, nonces, stockage des clés.
- [ ] Gestion des erreurs/paniques : fuite d'information, `unwrap`, logs, comportement en cas de panique.
- [ ] Secrets : code et historique git, logs, images, variables, fichiers, secrets de CI (`grep` ciblé, outils de scan).
- [ ] Concurrence/async : annulation, backpressure, tâches non supervisées, verrous, état partagé.
- [ ] Déploiement : privilèges, capacités, réseau, système de fichiers, mises à jour, limites de ressources.
- [ ] CI/CD : permissions des workflows, secrets, dépendances des actions, `pull_request_target`, caches.

**Dynamique**

- [ ] Tests unitaires/intégration exécutés ; Miri et sanitizers sur les modules concernés ; fuzzing prolongé sur les parseurs.
- [ ] Tests de charge/DoS contrôlés (environnement isolé) : grosses lignes, structures profondes, clients lents, connexions nombreuses.
- [ ] Vérification des logs/métriques : pas de secrets, corrélation, alertes, comportement à l'arrêt.

## B.3 Modèle de rapport de constat

| Champ | Contenu attendu |
|---|---|
| **ID** | `RUST-001` (unique, stable). |
| **Titre** | Exemple : « Absence de limite de taille sur la ligne TCP → DoS mémoire ». |
| **Sévérité** | Critique / Élevée / Moyenne / Faible, selon impact × exploitabilité × exposition. |
| **Localisation** | Fichier, ligne/fonction, révision ; pour les dépendances : crate + version + avis/RUSTSEC. |
| **Preuve** | Code, commande, sortie, PoC ou test reproductible (sans secret). |
| **Impact** | Confidentialité, intégrité, disponibilité ; scénario concret. |
| **Correctif** | Action recommandée, API/type proposé, contournement temporaire si urgent. |
| **Effort / risque** | Estimation (S/M/L), risque de régression, dépendances. |
| **Vérification** | Test ajouté, commande, métrique avant/après. |
| **Statut** | Ouvert / en cours / corrigé / accepté (avec justification et date). |

**Plan de remédiation** : prioriser par sévérité et exposition réelle ; corriger d'abord les quick wins à fort impact (limites, `unwrap`, secrets, dépendances critiques), puis les refontes (architecture, FFI, concurrence) ; chaque correction est accompagnée d'un test de non-régression. Suivre les constats acceptés avec un propriétaire et une échéance.

## B.4 Modèle de `SAFETY` pour FFI

```rust
/// Parse un buffer C selon le format X.
///
/// # Safety
///
/// - `ptr` doit être non nul, aligné et pointer vers `len` octets initialisés lisibles.
/// - `len` doit être inférieur ou égal à `MAX_LEN` (sinon l'allocation peut échouer/DoS).
/// - `out` doit être non nul, aligné et pointer vers une mémoire inscriptible pour `ResultStruct`.
/// - L'appel ne doit pas être concurrent sur le même `out`.
pub unsafe fn parse_c(ptr: *const u8, len: usize, out: *mut ResultStruct) -> Result<(), Error> {
    // SAFETY: préconditions documentées ci-dessus ; on vérifie les cas faciles avant.
    if ptr.is_null() || out.is_null() || len > MAX_LEN { return Err(Error::InvalidArgument); }
    // ...
}
```

Le commentaire `SAFETY` justifie chaque bloc à l'intérieur de la fonction ; la section `# Safety` documente les préconditions pour les appelants. Les invariants doivent être testés (cas nuls, zéro longueur, limites, pointeurs invalides si testables sans UB).

## B.5 Checklist de revue d'une dépendance critique

- [ ] Nom exact (typosquatting ?), dépôt source, mainteneurs, historique, activité récente, version épinglée.
- [ ] Licence compatible ; avis RustSec et historique de sécurité ; `cargo deny`.
- [ ] Features activées (par défaut ou explicites), code compilé réellement (pas de features cachées).
- [ ] `build.rs`/proc-macros : lisibles, pas de téléchargement non vérifié, pas d'accès réseau inattendu.
- [ ] Usage d'`unsafe` (cargo-geiger), FFI/C, crypto, réseau, fichiers.
- [ ] Taille et complexité ; alternatives plus petites ; coût de maintenance.
- [ ] Tests de la dépendance et notre couverture ; comportement en cas d'erreur/panique.
- [ ] Plan de mise à jour/vulnerabilité (SBOM, veille, temps de réaction).

# Annexe C — Bibliographie et sources primaires

Les sources primaires (documentation officielle, Rust Reference, manuels de sécurité) priment sur les tutoriels et articles de blog, souvent datés ou simplifiés. Vérifiez toujours la version et la date.

## Documentation Rust officielle

- **The Rust Programming Language** (« The Book ») : base du langage, ownership, traits, concurrence ; lire en parallèle du Module 1-3, mais le cours va plus loin sur les invariants et la performance.
- **The Rust Reference** : référence normative (lifetimes, coercions, `repr`, `unsafe`, ABI, `extern`, `Pin`), à consulter pour trancher un comportement précis.
- **The Rustonomicon** : guide avancé de l'`unsafe`, pointeurs bruts, `MaybeUninit`, `Vec`/`String` internes, FFI, `Pin`, `Send`/`Sync` manuels ; indispensable avant d'écrire une API `unsafe`.
- **Rust by Example**, **Rustlings** : exercices ; utiles pour la syntaxe, insuffisants pour la conception systèmes.
- **Standard library documentation** : `std::ptr`, `std::mem`, `std::pin`, `std::ffi`, `std::sync`, `std::alloc`, `std::future`, `std::hint::black_box`, `std::slice`, `std::io` ; lire les sections Safety et Examples.
- **The Async Book** et **Tokio documentation** : `Future`, `Pin`, exécuteurs, Tokio (`spawn`, `select!`, `Semaphore`, `JoinSet`, `CancellationToken`, `spawn_blocking`, `Framed`, `time::pause`), bonnes pratiques d'annulation et de backpressure.
- **Rust API Guidelines**, **Clippy lint list**, **Rust Fuzz Book** (`cargo-fuzz`), **Miri documentation**, **RustSec Advisory Database**, **`cargo-deny` book**, **`cargo-vet`/`cargo-crev`** : qualité d'API, lints, fuzzing, détection d'UB, sécurité des dépendances.
- **Rust Performance Book** et **criterion** : profilage, benchmarks, allocation, `perf`, `flamegraph`, `cargo-asm` ; compléter par la documentation de `perf` et des outils systèmes.
- **Rust Embedded / `no_std`** (Embedded Rust Book, `core`/`alloc`) pour les contextes sans système ; **`bindgen`**, **`cc`**, **`cxx`**, **`cbindgen`** pour l'interopérabilité.

## Sécurité et supply chain

- **OWASP** : Top 10 (en particulier A03 Injection, A04 Insecure Design, A08 Software and Data Integrity, A06 Vulnerable Components), **OWASP ASVS** pour les exigences de vérification ; **OWASP Cheat Sheet Series** (secrets, crypto, logging, désérialisation).
- **NIST** : SSDF (SP 800-218) pour le développement sécurisé, **NIST SP 800-190** (sécurité des conteneurs), guides de gestion des vulnérabilités et de réponse à incident.
- **SLSA** (Supply-chain Levels for Software Artifacts), **Sigstore/cosign**, **in-toto**, **SPDX/CycloneDX** (SBOM), **VEX** : provenance, signature, inventaire et exploitabilité des composants.
- **RustSec** : avis de vulnérabilités des crates ; **crates.io** : politiques de sécurité et de publication ; **Rust Security Response WG**.
- **CISA/NSA** : *Kubernetes Hardening Guide* (si déploiement conteneurisé), guides supply chain ; **CIS Benchmarks** (Linux/Kubernetes) pour le durcissement.
- **Crypto** : documentation de **RustCrypto**, **ring**, **aws-lc-rs**, **rustls**, **libsodium/sodiumoxide** ; recommandations NIST/ANSSI sur les algorithmes, les paramètres de KDF et la gestion des clés. Ne pas implémenter de crypto maison.

## Systèmes, performance et concurrence

- **Brendan Gregg**, *Systems Performance* (2e éd., 2020) et *BPF Performance Tools* (2019) : méthodologie, `perf`, flamegraphs, outils d'observation ; applicable aux services Rust.
- **Maurice Herlihy & Nir Shavit**, *The Art of Multiprocessor Programming* : fondements de la concurrence, cohérence mémoire, verrous, structures sans verrous.
- **Java Concurrency in Practice** (Goetz et al.) pour les concepts de concurrence (visibilité, publication, interblocage) transposables ; **Is Parallel Programming Hard, And, If So, What Can You Do About It?** (Paul McKenney, en ligne) pour la mémoire et les ordres mémoire.
- **Linux man pages** : `mmap(2)`, `madvise(2)`, `malloc(3)`, `pthreads(7)`, `perf_event_open(2)` ; **noyau Linux** : `Documentation/core-api/`, `Documentation/memory-barriers.txt`, `Documentation/RCU/`, `Documentation/admin-guide/mm/`.
- **Intel 64 and IA-32 Architectures SDM** et **AMD64 Architecture Programmer's Manual** : caches, cohérence, ordres mémoire, TLB, performance ; **Arm Architecture Reference Manual** et modèles mémoire faibles (le modèle de Rust s'inspire de C++11, pas d'une architecture particulière).
- **Agner Fog**, *Instruction tables* et *Microarchitecture* ; **Intel Intrinsics Guide** pour les intrinsics et le SIMD.
- **Brendan Gregg** / **Julia Evans** pour les outils d'observation ; **`strace`**, **`bpftrace`**, **`llvm-mca`**, **`cargo asm`**, **`bloaty`** pour l'analyse.

## Sécurité logicielle générale et culture

- **Bruce Schneier**, *Applied Cryptography* (bases, daté sur les recommandations) et *Secrets and Lies* ; compléter par les recommandations récentes (NIST/ANSSI).
- **Ross Anderson**, *Security Engineering* (3e éd.) : modèles de menace, conception, sécurité des systèmes.
- **Justin Cormack / Docker/containerd** : documentation sur les conteneurs, namespaces, cgroups, rootless, seccomp ; **Kubernetes documentation** : sécurité des pods, `securityContext`, réseau, secrets, limites de ressources.
- **Rust Secure Code Working Group** : documentation et recommandations ; **Rust forum/users** pour les retours d'expérience, à recouper avec les sources primaires.

## Outils à connaître

- **Chaîne Rust** : `rustup`, `cargo`, `clippy`, `rustfmt`, `rust-analyzer`, `miri`, `cargo-semver-checks`, `cargo-expand`, `cargo-msrv`, `cargo-nextest`.
- **Sécurité/dépendances** : `cargo-audit`, `cargo-deny`, `cargo-vet`, `cargo-crev`, `cargo-geiger`, `cargo-cyclonedx`/générateurs SBOM, `cargo-fuzz`, `cargo-outdated` (information).
- **Performance** : `criterion`, `cargo-flamegraph`, `perf`, `heaptrack`, `dhat`, `valgrind` (memcheck/massif), `llvm-mca`, `cargo-asm`, `hotspot`.
- **FFI** : `bindgen`, `cbindgen`, `cc`, `cxx`, `clang`/`gcc`, sanitizers LLVM (`-Zsanitizer=address|undefined|thread|leak` en nightly), `valgrind`.
- **Conteneurs/CI** : Docker/Podman, `docker scout`/`trivy`/`grype` (images et dépendances), `cosign`, `syft` (SBOM), `opa`/`conftest` (politiques), fournisseurs CI avec environnements éphémères et secrets à courte durée.

> **Conseil de lecture** : pour chaque outil, lisez la documentation de la version installée (`--help`, changelog) et vérifiez les résultats sur un projet de test avant de les appliquer en production. Les commandes et options évoluent plus vite que les principes.

# Annexe D — Formulaire et aide-mémoire

## D.1 Ordres de grandeur (à vérifier sur votre matériel)

| Élément | Ordre de grandeur | Remarque |
|---|---|---|
| Accès L1 | 4-6 cycles | donnée chaude, dépend des caches |
| Accès L2 | 12-18 cycles | 0,5-2 Mo typique |
| Accès L3/LLC | 40-80 cycles | partagée, latence variable |
| DRAM locale | 80-130 ns | ~200-400 cycles selon fréquence |
| Allocation `Box`/`Vec::push` (nouvelle capacité) | dizaines de ns à µs | dépend de l'allocateur, du cache, de la contention |
| Clone d'une `String` courte | ~allocation + copie | coût allocateur dominant |
| Appel système trivial | ~0,1-1 µs | variable selon mitigation/OS |
| `tokio::spawn` | ~centaines de ns à µs | allocation + planification |
| RTT réseau local | ~50-500 µs | selon topologie et virtualisation |
| `cargo check` incrémental | secondes | dépend de la taille du projet |
| Thread non coopératif bloquant un worker Tokio | toute la durée du blocage | impact sur toutes les tâches du worker |

## D.2 Tailles de types utiles

| Type | Taille typique (64 bits) | Notes |
|---|---|---|
| `&T`, `&mut T`, `Box<T>` | 8 octets | pointeur |
| `&str`, `&[T]`, `Box<[T]>`, `Box<str>` | 16 octets | pointeur + longueur |
| `String`, `Vec<T>` | 24 octets | pointeur + capacité + longueur |
| `Option<&T>`, `Option<NonNull<T>>`, `Option<Box<T>>` | 8 octets | optimisation de niche |
| `Option<u32>` | 8 octets | pas de niche pour 0 (sauf `NonZero`) |
| `HashMap<K,V>` | variable | contrôleur + allocation ; ~au moins 2 × taille des entrées |
| `Arc<T>`/`Rc<T>` | 8 octets + allocation | compteur(s) + valeur |

Vérifiez avec `size_of`/`align_of` et `cargo asm`/`-Z print-type-sizes` (nightly) ; les tailles ci-dessus peuvent varier selon l'ABI/plateforme.

## D.3 Aide-mémoire des API standard

| Besoin | API / crate |
|---|---|
| Convertir sans échouer | `TryFrom`/`TryInto`, `parse::<T>()`, `NonZero*` |
| Emprunter ou posséder | `Cow<'a, str>`, `Cow<'a, [u8]>` |
| Buffer réutilisable | `Vec::clear`, `String::clear`, `write!` (`std::fmt::Write`) |
| Lire un flux par ligne | `BufReader::lines` (attention à la taille), `read_until` |
| Écrire efficacement | `BufWriter`, `write_all`, `flush` |
| Framing réseau | `tokio_util::codec::{Framed, LengthDelimitedCodec, LinesCodec}` |
| Tâches async | `tokio::spawn`, `JoinSet`, `Semaphore`, `CancellationToken` |
| Blocage dans async | `tokio::task::spawn_blocking` ; jamais `thread::sleep` |
| Timer | `tokio::time::{sleep, timeout, interval}` ; tests `pause`/`advance` |
| Mutex à travers `.await` | `tokio::sync::Mutex` (sinon `std::sync::Mutex`) |
| Partage immuable | `Arc<T>`, `Arc<str>`, `bytes::Bytes` |
| Atomiques | `std::sync::atomic::{AtomicU64, Ordering}` ; ordres documentés |
| Erreurs typées | `thiserror` ; contexte binaire : `anyhow` |
| Parseur zéro-copie | `nom`, `winnow`, `memchr`, `&str`/`&[u8]`, `Bytes` |
| Désérialisation bornée | `serde` + lecteur borné, `#[serde(deny_unknown_fields)]` ; `StreamDeserializer` |
| Secrets | `secrecy`, `zeroize`, newtype redacted, sources externes |
| Aléa crypto | `getrandom`, `rand` avec `OsRng` (pas le générateur par défaut) |
| Crypto haut niveau | `rustls`, `ring`, `RustCrypto`, `sodiumoxide` (selon usage) |
| Unsafe contrôlé | `NonNull`, `MaybeUninit`, `ManuallyDrop`, `ptr::addr_of!`, `bytemuck` |
| Benchmark | `criterion`, `black_box`, `perf`, `flamegraph`, `heaptrack` |
| Tests propriétés/fuzzing | `proptest`, `arbitrary`, `cargo-fuzz`, Miri, sanitizers |

## D.4 Checklist de dimensionnement d'un service Rust

- **Débit** : messages/s, octets/s, requêtes/s, traitement par message (µs), budget CPU.
- **Latence** : p50/p99/p99.9/p99.99, budget par étage, influence de la charge, queue.
- **Mémoire** : taille des messages/buffers/files/caches, nombre de connexions/tâches, pics, RSS, allocations/s, fragmentation.
- **Concurrence** : nombre de workers Tokio, opérations bloquantes, pool `spawn_blocking`, limite de connexions (`Semaphore`), taille des canaux (backpressure).
- **Résilience** : timeouts (lecture, écriture, idle, requête), retries avec backoff/jitter (idempotence), arrêt propre, limites de taille, rejets précoces.
- **Observabilité** : logs structurés sans secrets, métriques (compteurs, histogrammes, saturation), traces corrélées, alertes sur symptômes.
- **Sécurité** : TLS/mTLS, validation, authz, secrets, permissions, limites de ressources, dépendances auditées.

## D.5 Commandes utiles

```bash
# Dépendances et sécurité
cargo tree -d
cargo metadata --format-version 1 | jq '.packages | length'
cargo audit
cargo deny check
cargo geiger 2>/dev/null || true

# Qualité et tests
cargo fmt --check
cargo clippy --all-targets --all-features -- -D warnings
cargo test --all-features
cargo nextest run 2>/dev/null || true
cargo test --release
MIRIFLAGS="-Zmiri-strict-provenance" cargo +nightly miri test
RUSTFLAGS="-Zsanitizer=address" cargo +nightly test -Zbuild-std --target x86_64-unknown-linux-gnu
cargo +nightly fuzz run parse_input

# Performance et allocation
cargo bench
cargo flamegraph --bench bench_name
perf stat -e cycles,instructions,cache-misses,page-faults ./target/release/app
heaptrack ./target/release/app
valgrind --leak-check=full ./target/release/app

# Diagnostic mémoire système d'un service
ps -o pid,rss,vsz,cmd -p <pid>
cat /proc/<pid>/status | grep -E 'VmRSS|VmSize|Threads'
ss -tanp | grep <pid>
perf stat -p <pid> sleep 10
```

Adaptez les options aux versions installées ; les commandes nightly ne doivent pas être la seule vérification avant une mise en production.

# Annexe E — Corrigés des TP et de l'examen

> **Avertissement sur les corrigés de TP** : les choix d'API, de types et de crates varient selon le contexte. Les corrigés donnent la **démarche**, les **invariants**, les **tests attendus** et les **pièges** ; un TP est réussi si le code compile sans `unsafe` injustifié, que les invariants sont explicites et que les tests couvrent les cas limites, pas si la solution ressemble mot pour mot à celle-ci.

## E.1 TP 1 — Parseur de tokens zéro-copie

**Attendu** : un parseur qui découpe une entrée (`&str` ou `&[u8]`) en tokens empruntant l'entrée, avec positions et erreurs typées.

```rust
#[derive(Debug, PartialEq)]
pub enum Token<'a> {
    Ident(&'a str),
    Number(&'a str),
    Str(&'a str),
    LParen,
    RParen,
    Comma,
}

#[derive(Debug, PartialEq)]
pub struct Spanned<'a> { pub token: Token<'a>, pub start: usize, pub end: usize }

#[derive(Debug, PartialEq)]
pub enum ParseError { UnexpectedChar { pos: usize }, UnterminatedString { pos: usize }, Empty }

pub fn tokenize(input: &str) -> Result<Vec<Spanned<'_>>, ParseError> { todo!() }
```

**Points clés** :

- La durée de vie de `Token<'a>` est liée à l'entrée ; aucune `String` allouée pour les identifiants/nombres. Pour les chaînes avec échappements, soit renvoyer `Cow<'a, str>` (emprunt sans échappement, possédé avec), soit documenter que les échappements ne sont pas supportés, soit parser dans un buffer fourni. Ne stockez jamais une vue vers un buffer réutilisé.
- Positions en **octets** (`&input[start..end]`) ou en caractères/`char` selon le besoin ; documentez l'unité. Pour Unicode, `str::char_indices` évite de couper un `char` ; pour les octets, validez l'UTF-8 si le contrat l'exige.
- Erreurs avec position, sans panique : caractère inattendu, chaîne non terminée, entrée vide, nombre invalide (selon le lexer), profondeur/anomalies.
- Tests : cas normaux, entrée vide, token en fin de flux, ponctuation adjacente, Unicode, chaîne avec échappement/NUL, très longue entrée (mémoire stable), propriétés (`proptest`/fuzzing) : pas de panique, positions croissantes et bornées, concaténation des spans cohérente.

**Pièges**

- Lifetimes trop restrictives sur les helpers (`fn skip_ws(s: &str) -> &str` pour renvoyer le reste emprunté)
- Utilisation de `split_whitespace` qui perd la ponctuation
- `char` vs octet
- Allouer `String` dans une boucle chaude
- Parser une chaîne avec `trim()` qui invalide le span.
- Comparez avec une version naïve pour valider les résultats.


## E.2 TP 2 — Machine à états typée et CLI

**Attendu** : un automate où les états illégaux ne sont pas représentables, avec transitions explicites et CLI typée (sous-commandes, options validées, erreurs, codes de sortie).

```rust
#[derive(Debug)]
pub enum State { Idle, Running { attempts: u32 }, Done { ok: u32 }, Failed { reason: String } }

#[derive(Debug)]
pub enum Event { Start, AttemptOk, AttemptErr(String), Finish }

#[derive(Debug, PartialEq)]
pub enum TransitionError { Invalid { from: &'static str, event: &'static str }, TooManyAttempts }

impl State {
    pub fn apply(self, event: Event) -> Result<State, TransitionError> { todo!() }
}
```

**Points clés** :

- Représentez les états avec des données utiles (`Running { attempts }`) et les transitions comme des méthodes pures `self -> Result<State, Error>` ; les événements invalides renvoient une erreur typée (ou un type d'état cible qui exclut le cas par construction, par exemple machine typée générique, plus complexe).
- CLI : `clap` (dérive) ou parseur manuel si zéro dépendance ; options typées (`PathBuf`, enums de sous-commandes), validation au démarrage, `--help`, `--version`, erreurs lisibles, `ExitCode`/codes différents pour usage (2), erreur métier (1), succès (0). Variez le code de sortie pour les scripts, pas seulement 1.
- Erreurs : `thiserror` pour une bibliothèque, `anyhow` avec contexte pour le binaire ; ne perdez pas la cause ; ne journalisez pas les secrets.
- Tests : toutes les transitions valides/invalides, séquences, `clap` avec arguments manquants/invalides (tests d'intégration ou `try_parse_from`), entrées/sorties de fichiers, codes de sortie ; propriétés : toute séquence d'événements produit un état valide ou une erreur, pas de panique.

**Pièges**

- États incohérents (`Running` avec `attempts=0`), transitions partielles, mutations avant validation (laissez `self` être remplacé atomiquement), `unwrap` sur les arguments, erreurs qui affichent des valeurs sensibles.


## E.3 TP 3 — Pool de workers avec file bornée

**Attendu** : un pool de N workers consommant des tâches d'une file **bornée**, avec métriques, arrêt propre et supervision.

```rust
pub struct Job { pub id: u64, /* payload, réponse via oneshot/canal */ }
pub struct Pool { tx: std::sync::mpsc::SyncSender<Job>, handles: Vec<std::thread::JoinHandle<()>>, /* counts */ }
```

**Points clés** :

- File bornée (`sync_channel(cap)` ou `ArrayQueue` + `Condvar`) : `send` attend/renvoie `Full` quand le pool est saturé → backpressure visible par l'appelant. Documentez la politique (bloquer, `try_send` + rejet, timeout).
- Un `Arc` pour les métriques (compteurs atomiques) et pour l'état partagé ; pour les résultats, `oneshot` (Tokio) ou canal dédié par tâche ; éviter un `Mutex<Vec<Results>>` global non borné.
- Arrêt : fermer la file (drop des producteurs/envoi d'un signal `Shutdown`), joindre les workers, vider/compter les tâches restantes selon la politique, ne pas perdre silencieusement des tâches ; goutte d'eau (`Drop`) qui arrête et joint.
- Gestion des paniques : un worker qui panique doit être détecté (compteur `JoinHandle`/supervision) ; attrapez les paniques au niveau tâche (`catch_unwind` si le travail est `UnwindSafe`, ou isolez le worker) et remplacez-le/alertez plutôt que de laisser le pool silencieusement mort. Ne masquez pas les paniques en production sans log.
- Tests : `N` tâches de durée variable, file pleine (vérifier backpressure), arrêt pendant le traitement, panique d'une tâche, métriques exactes, pas de deadlock ; stress test avec comptage (chaque tâche produit exactement un résultat), Miri/loom pour les primitives maison.

**Pièges**

- File non bornée (mémoire illimitée), workers qui meurent sur panique sans remplacement, verrou tenu pendant l'exécution d'un job, `Arc<Mutex<Receiver>>` (sérialise la réception, acceptable mais mesurez-le), deadlock si les workers envoient des résultats dans un canal dont personne ne lit et que ce canal est borné.


## E.4 TP 4 — Serveur TCP line-based avec limites

**Attendu**

- Serveur Tokio avec framing ligne limité (4 Ko), `Semaphore` de connexions (par exemple 100), timeouts de lecture (inactivité 30 s) et d'écriture (2 s), compteurs, arrêt SIGTERM propre.


- **Lecture** : `BufReader::read_until(b'\n', &mut buf)` avec borne ; ne pas utiliser `lines()` sans vérifier la taille max. Si la ligne dépasse la limite : répondre une erreur ou fermer, sans accumuler. Supprimer `\r\n`/`\n` proprement ; gérer UTF-8 invalide (octets) selon le protocole.
- **Écriture** : `write_all` sous `timeout` ; un client qui ne lit pas remplit le buffer TCP puis bloque l'écriture → le timeout libère le worker/la tâche. Limiter le budget par connexion et la taille des réponses.
- **Connexions** : `Semaphore` avec `acquire_owned().await` avant de traiter ; décider si l'acceptation attend un permis (backpressure) ou ferme ; compter actifs/refusés. `JoinSet`/liste de handles pour attendre les tâches au shutdown.
- **Arrêt** : `tokio::signal::ctrl_c()`/`unix::signal(SignalKind::terminate())`, `CancellationToken` ; arrêter d'accepter, annuler les tâches en cours ou les laisser finir avec un délai (`timeout`), joindre, journaliser le nombre restant.
- **Mesures/tests** : client ligne de 1 Mo (rejet, RSS stable), client muet (timeout), client qui ferme brutalement (pas de panique), 200 connexions (limite tenue), SIGTERM (sortie < délai), charge soutenue (RSS/latence). Tests unitaires du framing (plusieurs lignes dans un read, ligne partielle, limite exacte), test d'intégration TCP sur port éphémère.

**Erreurs fréquentes**

- Bloquer dans une tâche (`std::thread::sleep`, traitement CPU long, `std::io` bloquant)
- Spawn sans limite
- Pas de timeout d'écriture
- Compter les octets mais pas la taille de ligne
- Oublier `shutdown`
- Annuler une écriture partielle sans politique de reprise.


## E.5 TP 5 — Benchmark et réduction des allocations

**Attendu** : mesure reproductible avant/après, réduction documentée des allocations, pas de régression de correction.

- **Baseline** : `criterion` avec tailles d'entrée (par exemple 1 K, 100 K, 1 M lignes), `black_box` sur l'entrée et le résultat, échauffement, échantillons suffisants ; compteur d'allocations via `#[global_allocator]` de test ou `heaptrack`/`dhat`. Notez temps, allocations, RSS.
- **Optimisations typiques** : parser des `&str`/slices au lieu de `String`, `split_once`/`memchr`, éviter `Vec<String>` par ligne (réutiliser des buffers ou des indices), `write!` dans un `String` réutilisé, `BufWriter`, `with_capacity` quand la taille est connue, `Cow` pour les champs optionnels, ignorer les champs inutiles sans allouer.
- **Profiling** : `perf record`/`flamegraph`, vérifier les fonctions chaudes, les allocations, les divisions, les bornes ; tester `target-cpu=native` sur une machine dédiée et documenter la portabilité ; ne pas utiliser `get_unchecked` sans preuve de borne et test.
- **Correction** : tests de propriétés/fuzzing comparant la version optimisée à la version naïve (mêmes résultats/erreurs), gestion des entrées invalides, pas de panique. Un gain sans test de correction n'est pas accepté.
- **Rapport** : tableau avant/après (temps, allocations, mémoire), commandes exécutées, limites (machine, charge, bruit), conclusion. Exemple d'attendu : « sur 100 K lignes, allocations divisées par 10, temps -40 %, mêmes résultats sur 10 000 entrées aléatoires + corpus fuzz ».

## E.6 TP 6 — Audit complet d'un projet Rust : grille

**Rendu attendu** : un rapport (modèle en annexe B.3) + preuves exécutables (commandes, tests, PoC) + plan de remédiation priorisé.

| Domaine | Solide | À améliorer |
|---|---|---|
| Périmètre et cartographie | Flux, frontières de confiance, actifs, zones `unsafe`/FFI/`build.rs` identifiés | Liste de fichiers sans modèle de menace |
| Dépendances | `Cargo.lock`/`--locked`, `cargo audit`/`deny`/`tree`, revue des crates critiques et des licences, sources épinglées | Seulement `cargo audit` |
| Revue manuelle | Entrées, authz, crypto/RNG, secrets, erreurs/paniques, concurrence, déploiement | Surface partielle, pas de preuve |
| Dynamique | Tests + Miri/sanitizers + fuzzing + charge/DoS contrôlés | Uniquement tests unitaires |
| Constats | Sévérité justifiée, preuve reproductible, impact, correctif, effort | Liste de symptômes sans priorisation |
| Plan | Quick wins puis refontes, tests de non-régression, propriétaires/échéances, risques acceptés documentés | Recommandations générales |

**Exemples de constats attendus**

- Taille de ligne/frame non bornée (DoS mémoire), `unwrap` sur entrée réseau, `Cargo.lock` absent ou build CI sans `--locked`, dépendance critique non maintenue/avec `build.rs` réseau, secret dans un log ou l'historique git, `unsafe` sans `SAFETY`/Miri, tâche Tokio non supervisée, absence de timeout/backpressure, crypto maison ou RNG non cryptographique, désérialisation non bornée, permissions de conteneur excessives, workflow CI `pull_request_target` avec secrets.


**Ce qui fait échouer l'audit**

- Rapport sans commande ni preuve, constats non localisés, absence de revue des dépendances/`unsafe`, ou conclusion « pas de vulnérabilité trouvée » sans limites méthodologiques.


## E.7 Corrigé de l'examen — Partie 1

1. **Borrow** : `w` emprunte `s` (référence immutable) puis `s.clear()` exige un emprunt mutable alors que `w` est encore utilisé par `println!`.
    - Corrections : (a) rendre `w` possédé (`let w = first_word(&s).to_owned();`) ou utiliser un index/`String`
    - (b) limiter la portée de `w`/utiliser `w` avant `clear` (`let n = first_word(&s).len();` puis clear) ou ne pas muter `s`
    - Changer la signature en `fn first_word(s: &str) -> &str` est une bonne pratique mais ne résout pas le conflit d'utilisation.

2. **Rc/Arc** : `Rc` incrémente un compteur non atomique, ce qui serait une data race entre threads → `!Send`/`!Sync` :
    - `Arc` rend le comptage sûr mais `Arc<T>` ne donne que des références partagées immuables à `T`
    - Pour muter, il faut une intériorité mutable (`Mutex`, `RwLock`, atomiques) avec ses coûts et règles.

3. **RwLock** : utile quand lectures concurrentes nombreuses et écritures rares (plusieurs lecteurs simultanés).
    - Pièges : coût des primitives, risque de famine (lecteurs ou écrivain selon politique/OS), poison si un détenteur panique, sous-optimal si écritures fréquentes ou sections courtes
    - Attention au cache-line bouncing et à l'absence de récursivité.

4. **Future paresseux** : un `async fn` construit une machine à états sans l'exécuter :
    - Sans `.await`/`spawn`, `f` est droppé sans progresser.
    - Le compilateur émet un avertissement `unused_must_use` (le type `impl Future` est `#[must_use]`)
    - Avec `let _ = f;`, l'avertissement peut disparaître mais rien n'est exécuté.

5. **Annulation** : dropper un futur l'arrête au prochain point d'attente (coopératif) et libère ses ressources :
    - `JoinHandle::abort` demande l'annulation d'une tâche spawnée, effective au prochain rendement/point de suspension (pas préemptif : un calcul long sans `.await` continue).
    - Une écriture partielle peut avoir déjà émis des octets : annuler laisse le pair dans un état incertain, un retry peut dupliquer/mélanger
    - Il faut idempotence, framing, transaction ou terminaison explicite.

6. **Vec vs futur auto-référencé** : déplacer un `Vec` ne déplace que le triplet pointeur/capacité/longueur :
    - Le buffer tas reste à la même adresse, donc les éléments ne bougent pas.
    - Un futur `async` peut contenir des références vers ses propres champs
    - Le déplacer invaliderait ces références.
    - `Pin` empêche de déplacer la valeur (pour les types non-`Unpin`) en n'exposant pas de `&mut` permettant un move.

7. **Transmute invalide** : un `bool` doit valoir 0 ou 1 :
    - Les autres motifs sont des valeurs invalides, et produire une valeur invalide est immédiatement UB même sans la lire.
    - Autres exemples : référence nulle (`transmute::<usize, &T>(0)`), discriminant d'enum hors variantes, `char` hors scalaire Unicode (par exemple surrogate `0xD800`), `NonZeroU32` à zéro.

8. **`build.rs`** : exécuté à la compilation avec les droits de l'utilisateur/CI, il peut lire des secrets, écrire des fichiers, accéder au réseau, lancer des processus
    - Une dépendance compromise peut exfiltrer ou altérer le binaire.
    - Mesures : CI éphémère et isolée, pas de secrets exposés aux builds de PR, réseau sortant restreint ou miroir/vendor contrôlé, revue/`cargo vet` des crates critiques, épinglage, SBOM, absence de `pull_request_target` dangereux, exécution des builds non fiables dans un conteneur sans privilèges.

9. **Angles morts de `cargo audit`** : vulnérabilités non encore publiées/inconnues :
    - Bugs logiques, configuration, secrets et permissions
    - Crates malveillantes ou typosquatting
    - `unsafe`/FFI incorrect
    - Code soumis à des features non activées ou dépendances de build
    - Absence de mesures dynamiques (fuzzing, Miri, charge).
    - Il compare aussi un lock à une base, pas le comportement à l'exécution.

10. **Debug et secrets** : `#[derive(Debug)]` affiche les champs, qui peuvent finir dans les logs, traces, erreurs ou dumps.
    - Concevez un newtype sans `Debug` dérivé ou avec une implémentation manuelle redacted (`Token(***)`), utilisez `secrecy`/`zeroize`, ne mettez pas le secret dans les messages d'erreur, et auditez les logs.


## E.8 Corrigé de l'examen — Partie 2

### E.8.1 Cache et borrow checker

- Avec `get(&self, key: &str) -> Option<&str>` (lifetime élidée liée à `&self`), le code compile et évite les copies, mais la référence retournée maintient un emprunt partagé de `cache` ; tant qu'elle est utilisée, impossible d'appeler `insert(&mut self, ...)`. Avec `&mut self` sur `get`, l'emprunt serait exclusif et bloquerait toute autre utilisation du cache.
- **Alternative 1 (référence partagée, mutation par cellules séparées)** : `get(&self, key: &str) -> Option<&str>` et réserver `&mut self` à `insert` ; l'appelant clone/convertit s'il doit muter tout en gardant la valeur, ou structure le code en deux phases. Pour permettre get+insert concurrents sans conflit global, utiliser un cache shardé (`DashMap`, `RwLock` par shard) ou un design par indices.
- **Alternative 2 (valeur possédée partagée)** : stocker `Arc<str>` (ou `Rc<str>`) et retourner `Option<Arc<str>>` cloné (clone = incrément de compteur, pas de copie de chaîne) ; l'appelant possède sa valeur indépendamment du cache, au prix d'une allocation par clé et d'une indirection.
- **Alternative 3 (index/handle)** : `get` retourne un `Option<KeyId>`/index et une méthode `resolve(&self, id) -> &str` ; la valeur peut être utilisée après mutation si l'id reste valide (génération pour éviter l'ABA), mais l'API est plus lourde.
- **Appelant** : `let v = cache.get(k); cache.insert(k2, v2); use(v);` échoue car `v` emprunte `cache` immuablement jusqu'à sa dernière utilisation (NLL) et `insert` demande `&mut cache`. Solutions : utiliser `v` avant `insert` ; cloner en `String`/`Arc<str>` ; faire retourner une valeur possédée par `get` ; restructurer en `let owned = cache.get(k).map(str::to_owned); drop(v); cache.insert(...); use(owned)`. Le clonage n'est évitable que si l'API ou le découpage en shards le permet ; ne rendez pas le cache `&mut` pour obtenir une référence, cela aggrave le conflit.

### E.8.2 Contention des métriques

- Sources : (1) un `Mutex<HashMap>` global sérialise toutes les mises à jour, même sur des clés différentes (contention de verrou, files d'attente, cache line) ; (2) lookup allouant ou hachage coûteux (`String` par requête si `HashMap<String, _>` est interrogé avec `&str` correctement, mais insertion initiale alloue) ; (3) `AtomicU64` global unique : toutes les mises à jour touchant la même ligne de cache rebondissent entre cœurs (cache-line ping-pong), et le compteur devient un point chaud unique, surtout avec `fetch_add` ; (4) agrandissements du `HashMap` et allocations sous verrou ; (5) contention de l'allocateur si des `String` sont créées.
- Conception : sharder par hash de clé (N `Mutex<HashMap>` ou `DashMap`) pour parallélisme ; **compteurs par thread/cœur** (thread-local ou tableau `[CachePadded<AtomicU64>; N]`) agrégés périodiquement, avec padding pour éviter le false sharing ; sémantique : exacte si chaque incrément est atomique et l'agrégation somme tous les compteurs ; une approche par échantillonnage/HDR donne de l'approximation pour la latence. Mémoire : chaque compteur/échantillon coûte ; bornez le nombre de clés (sinon cardinalité explosive) avec une éviction/limite ou des métriques pré-agrégées.
- Cohérence à l'arrêt : joindre les workers, vider les compteurs locaux/canaux, agréger une dernière fois ; ne pas perdre de tâches en vol (drainer la file ou compter les rejets). Tests : injecter un nombre connu de requêtes par thread, vérifier somme exacte ; stress concurrent avec `loom` pour les primitives maison ; vérifier la propriété « somme des compteurs == total » à chaque barrière ; tester la cardinalité bornée.

### E.8.3 FFI `parse`

- Problèmes : (1) `s.as_ptr()` n'est pas NUL-terminé même si la fonction C pourrait attendre `char*` terminé (ici elle prend `n`, mais le contrat doit être clair ; les octets NUL internes restent autorisés pour `len`) ; (2) types : `c_char`/`c_int`/`size_t` exacts, alignement et layout de `ResultStruct` (`#[repr(C)]`) ; (3) `MaybeUninit` : `assume_init` n'est valide que si C initialise entièrement `out` ; sur `rc != 0`, ne pas supposer un contenu valide ; sur succès, C peut n'avoir écrit qu'en partie (contrat non documenté) ; (4) `s.as_ptr()` est valide pendant l'appel seulement (pas de conservation par C) ; (5) `len` n'est pas borné, `s` peut être vide (pointeur valide mais longueur 0 : vérifier ce que C accepte) ; (6) `unsafe fn` sans section `# Safety` ; `MaybeUninit::uninit` puis passage à C est okay si C écrit tout sur succès, mais `ResultStruct` doit être FFI-safe ; (7) code d'erreur : `i32` brut sans mapping ni doc, risque de confusion avec `errno` ; (8) pas de vérification des pointeurs nuls/alignement côté C, pas de gestion de panique (C ne panique pas, mais wrapper Rust doit éviter de traverser C avec unwind).
- Signature plus sûre :

```rust
#[repr(C)]
#[derive(Debug, Clone, Copy)]
pub struct ResultStruct { pub len: usize, pub flags: u32 }

#[derive(Debug, PartialEq)]
pub enum ParseError { InvalidArgument, Ffi(i32) }

/// Wrapper sûr : valide l'entrée, garantit que C ne conserve pas les pointeurs.
pub fn parse_rs(s: &str) -> Result<ResultStruct, ParseError> {
    if s.len() > MAX_INPUT { return Err(ParseError::InvalidArgument); }
    let mut out = MaybeUninit::<ResultStruct>::uninit();
    // SAFETY: s.as_ptr() est valide pour s.len() octets pendant l'appel ;
    // out est aligné et assez grand ; le contrat C spécifie que sur rc == 0,
    // out est entièrement initialisé et ne conserve pas le pointeur.
    let rc = unsafe { parse(s.as_ptr().cast::<c_char>(), s.len(), out.as_mut_ptr()) };
    if rc == 0 {
        // SAFETY: rc == 0 implique selon le contrat que out est initialisé.
        Ok(unsafe { out.assume_init() })
    } else {
        Err(ParseError::Ffi(rc))
    }
}
```

Si C exige une chaîne NUL-terminée, utiliser `CString::new(s)` (gérer l'erreur d'octet NUL) et passer `cstr.as_ptr()` avec la longueur appropriée (naissance inclut `\0`)
- Si C peut échouer après avoir partiellement écrit, ne pas lire `out`.
- Documenter `parse` (C ne retient pas `s`, n'écrit que sur succès, etc.).
- Tests : entrée vide, NUL interne, max+1, retour d'erreur (ne pas lire `out`), succès, tests d'intégration en C (test binaire ou harnais C compilé), ASan/UBSan/Valgrind
- Si le wrapper a de l'`unsafe` en Rust hors appel C, Miri ne peut pas exécuter l'appel C mais peut tester les helpers purs.


## E.9 Corrigé de l'examen — Partie 3

### E.9.1 Service de parsing

**Problèmes**

- (1) lignes non bornées → `BufReader::lines`/read alloue une ligne de 10 Mo (voire infinie) par connexion × N connexions → OOM
- (2) `serde_json::Value` alloue une arborescence pour chaque message et sans borne de profondeur/taille
- (3) `Arc<Mutex<Vec<Message>>>` accumule un historique non borné, et le verrou global sérialise/sert de point de contention, voire tenu pendant la sérialisation HTTP
- (4) endpoint qui renvoie l'historique complet = amplification mémoire/réseau, pas de pagination/streaming
- (5) 5 000 connexions sans `Semaphore` ni limite de tâches
- (6) clients qui ne lisent pas → écritures bloquantes sans timeout, buffers TCP en growth
- (7) `unwrap()` sur parsing utilisateur → panique, tâche morte, logs de panique, éventuelle indisponibilité
- (8) `JoinHandle` Tokio ignoré → paniques/annulations non observées, tâches zombies
- (9) pas de backpressure ni métriques de saturation, arrêt non maîtrisé.


**Architecture/correctifs**

- Framing avec `LinesCodec`/`LengthDelimitedCodec` et taille max (par exemple 64 Ko) → rejet/fermeture
- Parser en types métier `#[derive(Deserialize)]` avec limites, parsing dans un pool CPU si nécessaire, pas de `Value` dans le hot path
- Stockage borné (ring buffer/NDJSON sur disque/base) ou stream direct sans historique, ou limite par client avec rejet
- Ne pas stocker sous un unique `Mutex` : acteur avec canal borné, ou stockage par connexion
- Endpoint HTTP paginé/streamé avec taille max
- `Semaphore` de connexions et de requêtes, timeouts lecture/écriture/idle, `JoinSet` supervisé, limitation de concurrence par client
- Gestion d'erreurs `Result` sans panique, réponse d'erreur et fermeture propre
- Métriques (connexions, octets, refus, latence de parse, taille d'historique, saturation), logs structurés sans contenu sensible
- Arrêt propre (SIGTERM, drain, annulation).
- Invariants : mémoire O(connexions × taille max buffer) + stockage borné
- Toute entrée invalide produit une erreur, jamais une panique
- Aucune tâche non supervisée.


**Tests/mesures**

- Tests unitaires du framing (ligne partielle, 10 Mo, limite exacte, plusieurs lignes), parsing (JSON malformé, profond, noms inconnus, UTF-8), propriétés/fuzzing (pas de panique, bornes respectées)
- Tests d'intégration Tokio (`duplex`/port éphémère, client lent, 5 000 connexions en environnement de test avec limite attendue, SIGTERM)
- Charge réelle avec mémoire RSS bornée, latence p99, débit, refus
- Test d'annulation (`select!`/timeout/abort)
- Vérifier logs/métriques et absence de secrets.
- Comparer avant/après avec un budget mémoire explicite par connexion.


### E.9.2 Crate `fastbuf`

**Risques**

- (a) préconditions non documentées → appelants Rust inventent des contrats, UB (pointeur invalide/alignement/allocateur différent), impossible à auditer
- (b) `into_parts` consomme mais Drop libère aussi → double free/use-after-free si l'appelant réutilise le pointeur, ou UB à la destruction
- (c) panique traversant `extern "C"` → comportement indéfini/abort (selon version), service interrompu
- (d) `from_raw_parts(null, 0)` est UB même avec longueur nulle (pointeur doit être non nul et aligné) — Miri a raison
- (e) `build.rs` télécharge sans hash → exécution de code arbitraire à la compilation, supply chain compromise, build non reproductible.


**Refonte** : préférer un constructeur sûr en Rust (`FastBuf::from_vec(Vec<u8>)`, `from_boxed`) et une API FFI explicite :

```rust
#[repr(C)]
pub struct FastBuf { ptr: NonNull<u8>, len: usize, cap: usize, /* allocateur identifié */ }

impl FastBuf {
    /// # Safety
    /// `ptr` doit provenir de `malloc`/`calloc` avec une allocation de `cap` octets encore valide,
    /// `len <= cap`, et l'appelant transfère la propriété (ne libère plus le pointeur).
    pub unsafe fn from_malloc(ptr: *mut u8, len: usize, cap: usize) -> Result<Self, Error> {
        let ptr = NonNull::new(ptr).ok_or(Error::Null)?;
        if len > cap { return Err(Error::InvalidLen); }
        Ok(Self { ptr, len, cap })
    }
    pub fn as_slice(&self) -> &[u8] {
        // SAFETY: invariant du type : ptr valide pour len octets initialisés.
        unsafe { std::slice::from_raw_parts(self.ptr.as_ptr(), self.len) }
    }
    pub fn into_raw(self) -> (*mut u8, usize, usize) {
        let me = std::mem::ManuallyDrop::new(self);
        (me.ptr.as_ptr(), me.len, me.cap)
    }
}
impl Drop for FastBuf {
    fn drop(&mut self) {
        // SAFETY: l'allocation vient de malloc (invariant du constructeur).
        unsafe { libc::free(self.ptr.as_ptr().cast()) };
    }
}
```

- Ne pas utiliser `Box::from_raw` sur un buffer `malloc` (allocateur différent) ; `into_raw` avec `ManuallyDrop` (ou `mem::forget`) transfère la propriété à l'appelant C, qui doit appeler `fastbuf_free(ptr)`/`free` selon le contrat. Documenter `cap` et l'allocateur attendu ; si le buffer peut être réalloué par Rust, utiliser l'allocateur Rust et `Box`/`Vec`, pas `malloc` mélangé.
- Exposer `extern "C"` avec `#[no_mangle]` et `#[repr(C)]`, valider pointeurs/longueurs, jamais de panique à travers C : envelopper le corps dans `catch_unwind` ou utiliser une fonction interne `Result` et retourner un code ; les callbacks C appelés depuis Rust doivent être protégés de la même manière (ou documenter qu'ils ne paniquent pas). `Send`/`Sync` selon l'usage réel (pas de `unsafe impl` par défaut ; si le buffer est possédé et non partagé, justifier).
- `build.rs` : télécharger depuis une URL HTTPS, vérifier un **hash SHA-256 épinglé** dans le dépôt avant extraction (ou vendoriser l'archive dans le dépôt), échouer si mismatch, épingler la version ; idéalement éviter le téléchargement au build et utiliser une source contrôlée. Documenter la provenance.
- Tests : cas nuls/longueur > capacité (doivent renvoyer erreur, sans `from_raw_parts`), allocation `malloc` puis `from_malloc`/drop sous ASan/LSan/Valgrind, `into_raw` puis libération C, harnais C avec callbacks qui paniquent (doit être rattrapé/abort contrôlé, pas UB), Miri pour les helpers Rust sans appel C (attention à l'allocateur libc non modélisé), fuzzing des entrées vers `parse`/constructeurs, test de hash du `build.rs` (archive altérée → échec). Outils : Miri ne voit pas la FFI C ni `malloc`/`free` réels ; ASan/UBSan/Valgrind ne prouvent pas l'absence de bugs logiques, de courses ou de problèmes de spécification ; les tests ne couvrent que les chemins exercés.
