# Annexe C : Bibliographie et sources primaires

<!-- ESSENTIEL:DEBUT -->
## En bref

Les sources primaires (documentation officielle, Rust Reference, manuels de sécurité) priment sur les tutoriels et articles de blog, souvent datés ou simplifiés. Vérifiez toujours la version et la date. - **The Rust Programming Language** (« The Book ») : base du langage, ownership, traits, concurrence ; lire en parallèle du Module 1-3, mais le cours va plus loin sur les invariants et la performance.
- **The Rust Reference** : référence normative (lifetimes, coercions, `repr`, `unsafe`, ABI, `extern`, `Pin`), à consulter pour trancher un comportement précis.
- **The Rustonomicon** : guide avancé de l'`unsafe`, pointeurs bruts, `MaybeUninit`, `Vec`/`String` internes, FFI, `Pin`, `Send`/`Sync` manuels ; indispensable avant d'écrire une API `unsafe`.
- **Rust by Example**, **Rustlings** : exercices ; utiles pour la syntaxe, insuffisants pour la conception systèmes.
- **Standard library documentation** : `std::ptr`, `std::mem`, `std::pin`, `std::ffi`, `std::sync`, `std::alloc`, `std::future`, `std::hint::black_box`, `std::slice`, `std::io` ; lire les sections Safety et Examples.
- **The Async Book** et **Tokio documentation** : `Future`, `Pin`, exécuteurs, Tokio (`spawn`, `select!`, `Semaphore`, `JoinSet`, `CancellationToken`, `spawn_blocking`, `Framed`, `time::pause`), bonnes pratiques d'annulation et de backpressure.
- **Rust API Guidelines**, **Clippy lint list**, **Rust Fuzz Book** (`cargo-fuzz`), **Miri documentation**, **RustSec Advisory Database**, **`cargo-deny` book**, **`cargo-vet`/`cargo-crev`** : qualité d'API, lints, fuzzing, détection d'UB, sécurité des dépendances.
- **Rust Performance Book** et **criterion** : profilage, benchmarks, allocation, `perf`, `flamegraph`, `cargo-asm` ; compléter par la documentation de `perf` et des outils systèmes.
- **Rust Embedded / `no_std`** (Embedded Rust Book, `core`/`alloc`) pour les contextes sans système ; **`bindgen`**, **`cc`**, **`cxx`**, **`cbindgen`** pour l'interopérabilité.

## Parcours du chapitre

- Documentation Rust officielle
- Sécurité et supply chain
- Systèmes, performance et concurrence
- Sécurité logicielle générale et culture
- Outils à connaître
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

- **OWASP** : Top 10 2025 (en particulier A03 Software Supply Chain Failures, A05 Injection, A06 Insecure Design, A08 Software or Data Integrity Failures), **OWASP ASVS** pour les exigences de vérification ; **OWASP Cheat Sheet Series** (secrets, crypto, logging, désérialisation).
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
<!-- DETAIL:FIN -->
