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
