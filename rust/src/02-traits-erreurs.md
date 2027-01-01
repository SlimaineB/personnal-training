# Module 2 : Traits, généricité, abstraction zéro coût et erreurs

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un trait est un contrat de comportements ; un générique est la promesse que le code fonctionnera pour tout type respectant ce contrat ; un `enum` est un ensemble fermé de cas. Ce module apprend à choisir entre ces trois outils d'abstraction sans perdre en performance ni en clarté, puis à placer l'échec dans le système de types avec `Result`, `Option` et `?`.

## 2. L'intuition

> **À retenir**
> - Un trait est un contrat ; la cohérence vous empêche d'implémenter pour les autres.
> - Génériques = spécialisation et performance ; `dyn Trait` = flexibilité ; `enum` = exhaustivité.
> - Erreurs typées et stables dans les bibliothèques, contexte enrichi aux frontières.
> - `?` propage et convertit ; `panic!` signale un bug et ne traverse pas une frontière.

## 3. La construction mentale

![Carte du chapitre : Module 2 : Traits, généricité, abstraction zéro coût et erreurs](assets/parcours/02-traits-erreurs.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Traits, cohérence et types associés**
- **Généricité, monomorphisation et dispatch**
- **Erreurs : Result, typage et contexte**
- **Machine à états typée et CLI**

## 4. Le mécanisme réel

### Traits, cohérence et types associés

**Définitions.** Un **trait** est un ensemble de méthodes qu'un type peut implémenter ; il décrit ce que le type sait faire, pas comment il est représenté. Une **implémentation par défaut** fournit un comportement réutilisable que le type peut surcharger. La **règle de l'orphelin** (ou cohérence) impose qu'une implémentation soit permise seulement si le trait ou le type est local à la crate : cela garantit qu'aucune dépendance ne peut ajouter une implémentation conflictuelle sur votre type. Un **newtype** (`struct Metres(u64)`) est un type local qui enveloppe un type étranger ; il permet de contourner proprement la règle et d'ajouter des invariants.

**Analogie.** Un trait est le **menu d'un restaurant** : il liste les plats qu'un fournisseur sait préparer, pas sa recette interne. La cohérence est la règle de la carte : vous ne pouvez pas ajouter un plat au menu d'un autre restaurant. Le newtype est une enseigne que vous créez pour votre propre établissement autour d'un produit acheté ailleurs.

**Type associé ou paramètre générique.** Un **type associé** (`trait Iterateur { type Item; }`) est unique pour chaque implémentation : un type ne peut avoir qu'un seul `Item`. Un paramètre générique (`From<T>`) autorise plusieurs implémentations pour un même type cible. Le choix guide l'API : `Iterator` utilise `Item` car un itérateur a un seul type d'élément, tandis que `From` doit accepter plusieurs sources. Les bornes se combinent (`T: Clone + Send + 'static`), et les **supertraits** (`trait MonTrait: Debug`) exigent que l'implémenteur satisfasse aussi le contrat parent.

**Pièges.** Implémenter `Display` sur un nouveau type plutôt que sur un tuple brut évite les conflits et clarifie les messages. Ne mettez pas un trait sur tout : une fonction qui prend un `Vec<String>` concret est souvent plus lisible qu'une cascade de génériques. Et rappelez-vous qu'un trait peut avoir des méthodes génériques ou renvoyer `Self`, ce qui le rend non **object-safe** (incompatible avec `dyn Trait`).

### Généricité, monomorphisation et dispatch

Un **générique** (`fn afficher<T: Display>(x: T)`) est résolu à la compilation : pour chaque type concret utilisé, le compilateur génère une version spécialisée du code, c'est la **monomorphisation**. Le **dispatch statique** en résulte : appel direct, inlining possible, aucune indirection, mais un binaire qui grossit avec le nombre de types et des temps de compilation plus longs. Le **dispatch dynamique** (`&dyn Trait`, `Box<dyn Trait>`) utilise une **vtable** (table de pointeurs de fonctions) et un pointeur de données : un seul code est partagé entre des types hétérogènes, au prix d'un appel indirect et d'inlining limité.

**Analogie.** Le dispatch statique est un cuisinier prévu à l'avance pour un plat précis : on peut préparer le poste de travail avant le service. Le dispatch dynamique est un traiteur appelé par téléphone via son numéro (la vtable) : on accepte n'importe quel traiteur, mais chaque appel compose un numéro. Un `enum` est un menu fermé : toutes les commandes sont connues, et le `match` vérifie qu'aucune n'est oubliée.

**Object safety.** Un trait peut être utilisé derrière `dyn Trait` si ses méthodes ne sont pas génériques, ne renvoient pas `Self` par valeur, ne prennent pas `self` par valeur sans précaution, et ne font pas référence à `Self` dans des positions incompatibles. Les méthodes `where Self: Sized` permettent d'exclure une méthode de l'interface dynamique.

**Chiffres et arbitrage.** Dans une boucle de 10 millions d'itérations, une indirection de vtable a un coût modeste par appel, mais elle empêche l'inlining et la vectorisation ; l'écart observé va souvent de quelques pour cent à un facteur deux selon la partie critique. À l'inverse, un générique instancié pour 200 types peut produire un binaire beaucoup plus volumineux. La bonne question n'est pas « statique ou dynamique ? » mais « ai-je besoin d'hétérogénéité à l'exécution ? ». Pour un protocole réseau fermé, un `enum` est souvent le meilleur choix : exhaustivité, pas de vtable, données localisées ; pour un point d'extension ouvert (plugins, backends), `dyn Trait` est naturel.

**Pièges.** `Box<dyn Trait>` alloue sur le tas : dans une collection de milliers d'éléments, préférez un `enum` ou une slice de références. Ne vous battez pas pour éviter toute vtable avant d'avoir mesuré ; ne l'ajoutez pas non plus par confort dans un chemin critique.

### Erreurs : Result, typage et contexte

**Définitions.** `Result<T, E>` représente un succès `Ok(T)` ou un échec `Err(E)` ; `Option<T>` représente une présence `Some(T)` ou une absence `None`. L'opérateur `?` remonte l'erreur et effectue une conversion via le trait `From`. `thiserror` génère des types d'erreur et des implémentations pour les bibliothèques ; `anyhow` fournit une erreur effacée avec contexte pour les binaires. `Error::source()` conserve la cause technique sous forme de chaîne, indispensable au diagnostic.

**Analogie.** Une erreur typée est un **formulaire administratif** avec des cases précises : le service appelant sait si le problème vient de la connexion, de la validation ou d'un conflit. `anyhow` est un **dossier de synthèse** annoté de notes : pratique pour un humain, mais peu exploitable par du code qui doit réagir différemment selon la cause. Les bibliothèques exposent des formulaires stables ; les applications assemblent un dossier lisible.

**Stratégie recommandée.** Dans une bibliothèque, définissez un `enum` d'erreurs par domaine, implémentez `Display`, `Error` et `From` pour les erreurs de bas niveau ; documentez la stabilité. Dans un binaire, `anyhow::Context` permet d'ajouter « lors de la lecture de config.toml » sans multiplier les types. À la frontière HTTP ou CLI, traduisez les catégories internes en messages externes sûrs sans divulguer de chemins ou de détails sensibles.

**Règles.** Réservez `unwrap()` aux tests et aux invariants manifestement impossibles (par exemple, un littéral constant analysé avec succès), jamais aux entrées utilisateur, aux fichiers ou au réseau. Un `panic!` ne doit pas traverser une frontière `extern "C"` ni un worker critique ; utilisez `catch_unwind` avec parcimonie et conversion en erreur. `Option` n'est pas un « mini-Result » sans information : si l'absence doit être journalisée, donnez-lui une raison (un type d'erreur ou un message).

**Pièges.** `?` exige que l'erreur se convertisse ; si `From` n'existe pas, écrivez `.map_err(...)` ou créez la variante. Ne perdez pas la cause : `map_err(|_| MonErreur)` efface le diagnostic. Un `match` imbriqué sur des `Result` se simplifie souvent par `?`, `ok_or`, `transpose` ou `collect::<Result<Vec<_>, _>>()`.

### Machine à états typée et CLI

Le **typestate** encode une phase dans un paramètre de type : `Client<NonConnecte>` et `Client<Connecte>` sont deux types distincts, et seules les méthodes pertinentes existent sur chacun. Des marqueurs zéro taille (`PhantomData<NonConnecte>`) permettent de porter l'état sans coût mémoire. Une transition invalide, comme envoyer une requête avant la connexion, devient une erreur de compilation et non un `if` oublié à l'exécution.

**Exemple.** Un tunnel de paiement peut passer par `Brouillon`, `Valide` et `Paye`. La validation renvoie `Paiement<Valide>` seulement après contrôle des champs ; impossible d'appeler la fonction de remboursement sur un `Brouillon`. Le compilateur garantit le séquencement sans base de données ni booléen fuyant. Attention : les transitions qui échouent renvoient un `Result`, ce qui préserve l'invariant.

**CLI.** `clap` (ou un parseur manuel) sépare l'analyse des arguments de la logique. Définissez une structure de **configuration** validée, puis une fonction `run(config) -> Result<()>` testable sans ligne de commande. Les erreurs d'usage sortent avec un code non nul et un message sur stderr ; les erreurs internes sont journalisées avec contexte. Un binaire bien structuré sépare `main` (plomberie, code de sortie) du reste (bibliothèque testable).

**Pièges.** Le typestate ne remplace pas la validation d'entrées externes : un message réseau ne porte pas de type Rust. Il excite aussi les types si on multiplie les phases : gardez les états réellement porteurs d'invariants. Pour un CLI, ne mettez pas de `println!` dans le cœur métier : cela complique les tests et mélange stdout (données) et stderr (diagnostic).

## 5. L'application

**Objectifs du chapitre**

- Comprendre monomorphisation, dispatch statique vs dynamique, et leurs impacts sur la taille du binaire et la performance.
- Concevoir des traits cohérents (méthodes, types associés, génériques) et éviter les pièges de cohérence et d'objet-safety.
- Choisir les bonnes abstractions : génériques, `impl Trait`, `dyn Trait`, enums, fonctions ; comprendre `enum` fermé vs trait ouvert.
- Concevoir une gestion d'erreurs claire : `Result`/`Option`, erreurs typées, `From`, `thiserror`/`anyhow`, contexte, `?`.
- Réaliser le TP 2 : une machine à états typée et un CLI robuste avec erreurs et tests.

**Mise en pratique guidée**

- **2.4 TP 2 : Machine à états typée et CLI** — modéliser un petit protocole (par exemple une session de commande : connexion, authentification, prêt, fermeture) avec des types qui interdisent les transitions invalides, et construire un CLI robuste.

## 6. La vérification

1. Pourquoi les génériques augmentent-ils la taille du binaire, et quand préférer `dyn Trait` ?
2. Quelle différence entre `thiserror` et `anyhow`, et où utiliser chacun ?
3. Pourquoi est-il déconseillé de paniquer sur une entrée utilisateur invalide ?
4. Quand utiliser `TryFrom` plutôt que `From` ?
5. Pourquoi un `enum` est-il parfois préférable à un trait pour modéliser un protocole ?

<details>
<summary>Réponses</summary>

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

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

## 2.4 TP 2 : Machine à états typée et CLI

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
<!-- DETAIL:FIN -->
