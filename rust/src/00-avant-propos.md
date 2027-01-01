# Avant-propos : mode d'emploi

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce cours s'adresse aux **ingénieurs C/C++, Go, systèmes, backend, performance et sécurité** qui veulent écrire du Rust de niveau production : comprendre l'ownership sans réciter des règles, concevoir des abstractions réellement sans surcoût, maîtriser la concurrence et l'async, utiliser `unsafe` et la FFI avec méthode, et sécuriser la chaîne d'outils. Si vous découvrez Rust, commencez par le chapitre **Les bases de Rust : premiers pas** placé juste après cet avant-propos : il couvre Cargo, les variables et types, les fonctions, les boucles, les collections, les structures et énumérations, le pattern matching, les erreurs avec `Result`, un premier contact avec l'ownership et des exercices corrigés. Vous pouvez ensuite attaquer le module 1 sans prérequis de syntaxe implicite. Si vous connaissez déjà un langage systèmes, lisez ce chapitre en diagonale pour repérer les différences de propriété, de mutabilité et de conversions, puis enchaînez sur le module 1.

## Parcours du chapitre

- Parcours et travaux pratiques
- Les principes directeurs
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce cours s'adresse aux **ingénieurs C/C++, Go, systèmes, backend, performance et sécurité** qui veulent écrire du Rust de niveau production : comprendre l'ownership sans réciter des règles, concevoir des abstractions réellement sans surcoût, maîtriser la concurrence et l'async, utiliser `unsafe` et la FFI avec méthode, et sécuriser la chaîne d'outils.

Si vous découvrez Rust, commencez par le chapitre **Les bases de Rust : premiers pas** placé juste après cet avant-propos : il couvre Cargo, les variables et types, les fonctions, les boucles, les collections, les structures et énumérations, le pattern matching, les erreurs avec `Result`, un premier contact avec l'ownership et des exercices corrigés. Vous pouvez ensuite attaquer le module 1 sans prérequis de syntaxe implicite. Si vous connaissez déjà un langage systèmes, lisez ce chapitre en diagonale pour repérer les différences de propriété, de mutabilité et de conversions, puis enchaînez sur le module 1.

Le fil rouge : **la sûreté mémoire et la concurrence sont des propriétés du code, pas des espoirs d'exécution**. Le compilateur Rust les vérifie à la compilation ; là où il faut passer outre (`unsafe`, FFI, `Pin`, `Send`/`Sync` manuels), vous devez savoir exactement quels invariants sont en jeu et comment les tester.

> **Avertissement**
> Les exemples `unsafe`, FFI, `mmap`, `io_uring`, code réseau ou cryptographique doivent être testés et audités dans votre contexte. Ne copiez pas du `unsafe` sans comprendre ses invariants, ne désactivez pas les vérifications (Miri, Clippy, tests) pour gagner du temps, et n'utilisez pas de crypto « maison ». Les versions de Rust, de crates et de noyaux évoluent : vérifiez la documentation et les notes de sécurité.

**Durée** : environ 34 heures de contenu structuré, TP inclus (4 à 5 jours selon le rythme), plus 8 à 10 heures pour les préliminaires si vous débutez, plus 1 h 30 d'examen. **Niveau** : débutant à avancé. **Prérequis** : aucune connaissance préalable de Rust si vous suivez le chapitre « Les bases de Rust » ; une expérience de programmation dans un autre langage (C, Go, Python, Java...) et des notions de mémoire et de concurrence facilitent la suite. Linux et la ligne de commande sont utiles pour les TP.

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **Préliminaires : Les bases de Rust** | Cargo, variables et types, fonctions, contrôle de flux, ownership et emprunts (premier contact), structs, enums, pattern matching, collections, modules, `Result`, outils et exercices corrigés | Exercices guidés et corrigés |
| **1 : Ownership, borrowing, lifetimes** | Move, Copy, borrow checker, slices, lifetimes explicites, structs emprunteuses, choix de design | TP 1 : parseur de tokens emprunteur sans copie |
| **2 : Traits, généricité et erreurs** | Monomorphisation, dispatch statique/dynamique, traits associés, `Result`/`Option`, erreurs, `From`/`thiserror`/`anyhow`, API | TP 2 : machine à états et CLI typée |
| **3 : Concurrence** | Threads, `Send`/`Sync`, canaux, `Mutex`/`RwLock`, atomics, scoped threads, Rayon, contention | TP 3 : pool de workers et files bornées |
| **4 : Async et I/O** | `Future`, `async`/`await`, runtime, Tokio, cancellation, timers, backpressure, `select!`, tâches bloquantes | TP 4 : serveur TCP avec limites et annulation |
| **5 : Mémoire, performance et systèmes** | Layout, `Vec`/`String`, `Cow`, allocations, itérateurs, zéro-copie, benchmark, profiling, `no_std` | TP 5 : microbenchmark et réduction d'allocations |
| **6 : Unsafe, FFI, Pin et interopérabilité** | Invariants `unsafe`, raw pointers, `Pin`, `ManuallyDrop`, ABI C, bindgen, callbacks, erreurs, Miri/sanitizers | — |
| **7 : Sécurité et chaîne d'outils** | Cargo, audit des dépendances, `cargo-deny`, fuzzing, crypto, secrets, sandbox, CI, supply chain | — |
| **8 : Concevoir un projet Rust réel** | Architecture, parsing zéro-copie, réseau, erreurs/observabilité, tests, revue de code, déploiement | TP 6 : audit complet d'un projet Rust |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie (C) et un formulaire d'aide-mémoire (D).

## Les principes directeurs

1. **L'ownership est une conception, pas un obstacle.** Choisir qui possède quoi, pour combien de temps, détermine l'API, la performance et la sûreté. Les conflits du borrow checker révèlent souvent un problème de conception.
2. **Les abstractions doivent se mesurer.** « Zéro coût » signifie que vous ne payez pas ce que vous n'utilisez pas, pas que tout est gratuit. Itérateurs, génériques et traits s'optimisent, mais vérifiez l'assembleur et les benchmarks.
3. **La concurrence se conçoit par la propriété et le passage de messages.** Préférez les canaux, les données immuables et les types qui expriment les invariants ; les verrous et les atomiques sont des outils, pas un modèle.
4. **`unsafe` est un contrat.** Chaque bloc `unsafe` doit être entouré d'un commentaire de sécurité, d'une justification des invariants et de tests (Miri, sanitizers, fuzzing).
5. **Les erreurs font partie de l'API.** Distinguez les erreurs attendues (retournées, typées) des bugs (panique), et ne perdez jamais le contexte à la frontière d'un service.
6. **La sécurité est une chaîne.** Le code est sûr, mais les dépendances, la CI, les secrets, le build et le déploiement peuvent être attaqués ; auditez la chaîne complète.
7. **Mesurez avant d'optimiser.** Profilage, benchmarks reproductibles, allocations, latence de queue ; et documentez les choix.
<!-- DETAIL:FIN -->
