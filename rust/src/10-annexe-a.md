# Annexe A : Glossaire

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce chapitre (Annexe A : Glossaire) complète le cours : il précise le cadre, les règles ou les ressources utiles.

## Parcours du chapitre

- Lisez le détail ci-dessous pour les exemples, les tableaux et les références.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
| **Niche optimization** | Optimisation de layout où une valeur invalide d'un type (référence nulle, `NonZero`) représente une variante, par exemple `Option<&T>` fait la taille d'un pointeur. |
| **Ownership** | Propriété unique d'une valeur ; transférée par move ou empruntée (référence) ; à la fin de la vie du propriétaire, la valeur est droppée. |
| **Panic / unwind** | Erreur qui déroule la pile (par défaut) ou termine le processus (`abort`) ; ne doit pas traverser une frontière `extern "C"` ; `catch_unwind` pour rattraper. |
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
<!-- DETAIL:FIN -->
