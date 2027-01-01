# Annexe D : Formulaire et aide-mémoire

<!-- ESSENTIEL:DEBUT -->
## En bref

Vérifiez avec `size_of`/`align_of` et `cargo asm`/`-Z print-type-sizes` (nightly) ; les tailles ci-dessus peuvent varier selon l'ABI/plateforme. - **Débit** : messages/s, octets/s, requêtes/s, traitement par message (µs), budget CPU.
- **Latence** : p50/p99/p99.9/p99.99, budget par étage, influence de la charge, queue.
- **Mémoire** : taille des messages/buffers/files/caches, nombre de connexions/tâches, pics, RSS, allocations/s, fragmentation.
- **Concurrence** : nombre de workers Tokio, opérations bloquantes, pool `spawn_blocking`, limite de connexions (`Semaphore`), taille des canaux (backpressure).
- **Résilience** : timeouts (lecture, écriture, idle, requête), retries avec backoff/jitter (idempotence), arrêt propre, limites de taille, rejets précoces.
- **Observabilité** : logs structurés sans secrets, métriques (compteurs, histogrammes, saturation), traces corrélées, alertes sur symptômes.
- **Sécurité** : TLS/mTLS, validation, authz, secrets, permissions, limites de ressources, dépendances auditées.

## Parcours du chapitre

- D.1 Ordres de grandeur (à vérifier sur votre matériel)
- D.2 Tailles de types utiles
- D.3 Aide-mémoire des API standard
- D.4 Checklist de dimensionnement d'un service Rust
- D.5 Commandes utiles
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
| Aléa crypto | `getrandom` ou `rand_core::OsRng` (pas le générateur par défaut) |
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
<!-- DETAIL:FIN -->
