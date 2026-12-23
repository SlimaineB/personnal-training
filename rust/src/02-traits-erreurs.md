# Module 2 — Traits, généricité, abstraction zéro coût et erreurs

> **Objectifs**
>
> - Comprendre monomorphisation, dispatch statique vs dynamique, et leurs impacts sur la taille du binaire et la performance.
> - Concevoir des traits cohérents (méthodes, types associés, génériques) et éviter les pièges de cohérence et d'objet-safety.
> - Choisir les bonnes abstractions : génériques, `impl Trait`, `dyn Trait`, enums, fonctions ; comprendre `enum` fermé vs trait ouvert.
> - Concevoir une gestion d'erreurs claire : `Result`/`Option`, erreurs typées, `From`, `thiserror`/`anyhow`, contexte, `?`.
> - Réaliser le TP 2 : une machine à états typée et un CLI robuste avec erreurs et tests.

**Durée** : 4 h · **Prérequis** : Module 1 · **TP associé** : TP 2.

## 2.1 Généricité et monomorphisation

Les génériques en Rust sont compilés par **monomorphisation** : chaque utilisation concrète (`Vec<u32>`, `Vec<String>`, `foo::<MyType>`) génère une version spécialisée du code. Avantages : pas de coût d'indirection, inlining et optimisations inter-types possibles. Inconvénients : augmentation de la taille du binaire (code bloat), compilation plus lente, et impossibilité de stocker des types différents dans une même collection sans `enum` ou `dyn Trait`.

```rust
fn max<T: Ord>(a: T, b: T) -> T { if a >= b { a } else { b } }
fn print_all<T: std::fmt::Display>(items: &[T]) {
    for x in items { println!("{x}"); }
}
```

`impl Trait` en position d'argument est un sucre pour un paramètre générique (`fn f(x: impl Display)` = `fn f<T: Display>(x: T)`). En position de retour, `-> impl Iterator<Item = u32> + '_` cache le type concret tout en restant statique (pas de boxage), et la lifetime `'_` peut être nécessaire si l'itérateur emprunte. `impl Trait` en retour ne permet pas à l'appelant de choisir un type différent selon une condition ; pour cela, il faut un `enum` ou `dyn Trait`.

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

**Bonnes pratiques** : dériver `Debug` ; implémenter `Display` pour le message utilisateur ; implémenter `Error::source` pour les causes ; éviter les erreurs trop larges ; documenter les erreurs publiques ; utiliser `Result<T>` avec un alias si le type d'erreur est unique ; ne pas utiliser `unwrap()`/`expect()` dans du code de production sauf invariant démontré et documenté ; pour les tests, `unwrap()` est acceptable.

**`From`/`TryFrom`** : `From<A> for B` doit être infaillible et préserver l'information ; `TryFrom` pour les conversions faillibles (validation, plage). `Into` vient avec `From` ; implémentez `From` quand c'est naturel, sinon `TryFrom`. Pour les newtypes (`struct Port(u16)`), un constructeur `Port::new(value) -> Result<Self, Error>` qui valide l'invariant, des getters, et `FromStr`/`Display` selon le besoin, rendent le type sûr.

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

Écrivez les fonctions de transition (`authenticate`, `prepare`, `consume`, `close`) qui prennent `self` par valeur et retournent `Result<Session, SessionError>`, en ne permettant les opérations que dans les états valides. Comparez avec une approche typestate où `Session<Ready>` et `Session<Connected>` sont des types distincts (marqueurs vides) : plus de vérifications à la compilation, API parfois plus lourde. Rédigez un court avis sur le compromis.

**Étape 2**. Ajoutez des erreurs typées (`SessionError` avec variantes), implémentez `Display`/`Error` (thiserror ou manuel), et testez les transitions valides/invalides.

**Étape 3**. Construisez un petit CLI (sans dépendance lourde, ou avec `clap` si disponible) qui lit des commandes (`connect`, `auth <user>`, `prepare <credits>`, `consume <n>`, `close`) depuis stdin/ligne de commande, maintient l'état et affiche les erreurs proprement (message, code de sortie). Séparez le parsing, la machine à états et l'affichage : testez le parsing sur des chaînes sans invoquer le processus.

**Étape 4**. Ajoutez des tests (unitaires et tests d'intégration avec `assert_cmd`/`trycmd` si disponible), vérifiez que les erreurs ne contiennent pas de secrets, et mesurez la taille du binaire avec/sans génériques (optionnel).

**Critères de réussite** : les transitions invalides sont impossibles (ou refusées par le type), les erreurs sont typées et testées, le CLI gère les entrées invalides sans paniquer.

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

1. Parce que la monomorphisation génère une version du code par type concret ; `dyn Trait` donne un seul code avec vtable, utile pour des types hétérogènes ou réduire la taille, au prix d'une indirection et d'optimisations moindres.
2. `thiserror` génère des implémentations d'erreurs typées pour bibliothèques/domaines ; `anyhow` fournit une erreur effacée avec contexte pour applications/tests. Utilisez `thiserror` dans les API publiques pour permettre aux appelants de réagir, `anyhow` aux frontières applicatives où le typage détaillé n'est pas nécessaire.
3. Parce qu'une entrée invalide est un cas prévu et récupérable : la fonction doit retourner une erreur typée pour que l'appelant ou le CLI l'affiche et continue, sans faire tomber le processus ni révéler de détails internes.
4. Quand la conversion peut échouer (plage, validation, format) ; `From` doit être infaillible et totale, sinon `TryFrom`/`TryInto` avec un type d'erreur.
5. Parce que l'ensemble des cas est fermé, le `match` exhaustif garantit qu'aucun cas n'est oublié et le compilateur optimise le discriminant ; un trait est ouvert et adapté à l'extensibilité par des types extérieurs, mais ne donne pas cette exhaustivité.

> **À retenir**
> - **Génériques = performance et types forts ; `dyn` = flexibilité et code plus petit** : choisissez selon l'usage et mesurez.
> - **Enums pour les protocoles fermés, traits pour les comportements ouverts** ; les deux se combinent.
> - **Erreurs typées dans les bibliothèques, contexte aux frontières** ; `?` + `From`/`Error::source` ; pas de `unwrap` pour les cas prévus.
> - **Les newtypes validés** rendent les invariants explicites.
