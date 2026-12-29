# Version condensée — Rust en pratique pour ingénieurs systèmes

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante.

## L'essentiel en 7 idées

### 1. Ownership, move et drop

Chaque valeur a un propriétaire unique ; à sa sortie de portée, `Drop` libère automatiquement la ressource. Une affectation déplace la propriété, sauf pour les types `Copy`, et `clone()` copie explicitement. Le compilateur suit ces règles à la compilation, sans ramasse-miettes à l'exécution, ce qui évite les doubles libérations.

[Approfondir : propriété, move et drop →](cours-complet.html#11-propriete-move-et-drop)

### 2. Emprunts et lifetimes

`&T` autorise plusieurs lecteurs, `&mut T` un seul écrivain sans aucun autre accès, et le borrow checker refuse les combinaisons dangereuses à la compilation. Une lifetime (`'a`) relie une référence à sa donnée sans mesurer une durée réelle. Les vues `&str` et `&[T]` évitent les copies tant que le buffer vit, et un conflit révèle souvent une responsabilité mal placée.

[Approfondir : emprunts et règles d'aliasing →](cours-complet.html#12-emprunts-et-regles-daliasing)

### 3. Traits, génériques et dispatch

Un trait est un contrat de comportements. Un générique est spécialisé par type à la compilation (monomorphisation), tandis que `dyn Trait` passe par une vtable (table de pointeurs de fonctions) pour traiter des types hétérogènes. Un `enum` fermé avec un `match` exhaustif reste souvent le choix le plus simple ; choisissez selon le chemin critique et la taille du binaire.

[Approfondir : dispatch statique, dynamique et enums →](cours-complet.html#22-dispatch-statique-dynamique-et-enums)

### 4. Les erreurs dans le type

`Result<T, E>` et `Option<T>` rendent l'échec et l'absence visibles, et `?` propage l'erreur en la convertissant via `From`. `panic!` est réservé aux invariants cassés et ne doit pas traverser une frontière C. `thiserror` type les erreurs de bibliothèque, `anyhow` ajoute du contexte dans un binaire, et les frontières traduisent les erreurs internes en messages stables.

[Approfondir : Result, typage et contexte →](cours-complet.html#23-erreurs-result-typage-et-contexte)

### 5. Concurrence : Send, Sync et canaux bornés

Rust interdit les data races (accès concurrent dont un écrit sans synchronisation), mais pas les races logiques liées à l'ordre des opérations. `Send` autorise le transfert entre threads et `Sync` le partage par référence ; un canal borné bloque le producteur quand il est plein, ce qui applique la backpressure. Un `Mutex` ou un `RwLock` doit rester tenu sur une section critique courte, jamais pendant une entrée/sortie, et on mesure la contention avant d'ajouter des verrous.

[Approfondir : threads et canaux →](cours-complet.html#32-threads-et-canaux)

### 6. Un Future ne tourne pas tout seul

Un `Future` est une machine à états paresseuse : il n'avance que lorsqu'un runtime comme Tokio le poll et enregistre un waker. `async`/`await` suspend la tâche, et `spawn_blocking` sort un appel bloquant des workers. Annuler un future abandonne l'opération : toute action partielle doit donc être idempotente, et l'on borne concurrence, files et échéances pour éviter l'emballement.

[Approfondir : ce qu'est un Future →](cours-complet.html#41-ce-quest-un-future)

### 7. Unsafe et FFI : un contrat local

`unsafe` autorise des opérations que le compilateur ne peut pas vérifier (pointeurs bruts, `transmute`, FFI ou interface de fonctions étrangères) sans désactiver le borrow checker. Le comportement indéfini n'a plus aucune sémantique garantie, même si le bug se manifeste loin. Chaque bloc porte un commentaire `SAFETY`, expose une API sûre et se teste avec Miri, sanitizers et fuzzing, qui restent des preuves partielles.

[Approfondir : ce que signifie unsafe →](cours-complet.html#61-ce-que-signifie-unsafe)

## Les 5 pièges à éviter

- Cloner pour satisfaire le compilateur au lieu d'emprunter ou de repenser l'API.
- Garder un verrou pendant une entrée/sortie, ce qui crée contention et latence en cascade.
- Appeler `unwrap()` sur une entrée externe ou laisser une panique traverser une frontière C.
- Lancer des tâches ou des canaux non bornés, puis découvrir l'épuisement mémoire en pic de charge.
- Confondre `Cargo.lock` et innocuité : `--locked`, `cargo audit`, `cargo deny` et revue de `build.rs` restent nécessaires.

## Si vous ne retenez que cinq choses

- Ownership et emprunts rendent propriété et durée de vie explicites.
- `Result` et `Option` placent l'échec dans le type ; `panic!` est un bug.
- Rust interdit les data races ; le reste exige files bornées et verrous courts.
- Un future ne progresse que poll par un runtime : jamais de blocage.
- Mesurer avant d'optimiser, auditer Cargo et livrer avec SLO et retour arrière.
