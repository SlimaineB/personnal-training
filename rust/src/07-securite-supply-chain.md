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

`cargo audit` et `cargo deny` lisent le graphe de dépendances résolu dans `Cargo.lock` ; ils ne voient pas les dépendances systèmes (OpenSSL, glibc, bibliothèques C liées), les outils de build, ni le code de votre propre projet. Un `cargo tree -i <crate>` permet de savoir pourquoi une dépendance vulnérable est présente et si elle est réellement compilée dans la cible de production ; une dépendance de développement exposée uniquement aux tests n'a pas le même risque qu'une dépendance runtime, mais elle reste une surface d'attaque pour la CI si un `build.rs` ou une proc-macro s'exécute. Enfin, les avis RustSec ont parfois des délais de publication et des faux positifs ; documentez les exceptions dans `deny.toml` avec une date de revue et un propriétaire, et ne laissez pas une liste d'`ignore` grossir sans contrôle.

**`cargo vet`/`cargo crev`** : vérification/attestation de revue des dépendances (qui a audité quelle version) ; utile pour les organisations qui doivent justifier leur chaîne de dépendances. Coût de maintenance, à adapter à la criticité du projet.

**Build scripts (`build.rs`) et proc-macros** : ils s'exécutent **à la compilation** avec les droits de l'utilisateur et peuvent lancer du code arbitraire, télécharger des ressources, lire des variables d'environnement. Limitez les dépendances qui en contiennent, lisez-les, préférez `cargo-vet`/revue pour les crates sensibles, et en CI utilisez un environnement isolé/éphémère avec des secrets minimaux. `cargo-geiger` compte les usages d'`unsafe` dans les dépendances (indice, pas verdict).

**Registre et sources** : utilisez le registre officiel (crates.io) et un miroir/vendor contrôlé si nécessaire (`cargo vendor`, `[source]` configuré), surtout pour les builds hors ligne/reproductibles. Vérifiez les noms de crates (typosquatting), les mainteneurs, l'activité et le dépôt source. Les dépendances git doivent être épinglées par révision (`rev`), pas par branche.

**SBOM** : générez un inventaire des composants (`cargo cyclonedx`/`cargo sbom` selon outils, `cargo metadata`) avec les versions, licences et hashes ; stockez-le avec l'artefact pour la réponse aux incidents.

## 7.3 Écrire du code sûr

**Validation aux frontières** : validez toutes les entrées externes (réseau, fichiers, CLI, variables d'environnement, désérialisation) : tailles maximales, encodages, types, plages, nombre d'éléments, profondeur de structures imbriquées (éviter le stack overflow/DoS), timeouts. Utilisez des types qui représentent les invariants (newtypes, enums, `TryFrom`) plutôt que de revalider partout. Ne faites pas confiance aux données même internes si elles viennent d'un autre service.

**Désérialisation** : `serde` est sûr par défaut mais peut être un vecteur de DoS (structures profondes, allocations massives, `deny_unknown_fields` selon les cas, tailles limites, `serde_json` avec `StreamDeserializer`/bounded reader). Pour les formats binaires, validez les longueurs avant d'allouer ; attention aux crates qui allouent selon une taille fournie par l'entrée. `#[serde(deny_unknown_fields)]` peut aider à la validation stricte ; désactivez les features inutiles.

**Crypto** : n'implémentez pas de crypto vous-même ; utilisez des bibliothèques éprouvées (`RustCrypto` pour les primitives, `ring`, `aws-lc-rs`, `rustls` pour TLS, `libsodium`/`sodiumoxide` pour des constructions de haut niveau) avec des API sûres (AEAD, `rand`/`getrandom` pour l'aléa cryptographique, pas `rand` par défaut sans `OsRng`). Vérifiez les versions, les avis, les usages (nonce unique, clés, rotation), et ne réutilisez jamais un nonce. Pour les mots de passe, utilisez Argon2/scrypt/PBKDF2 avec paramètres recommandés, pas un hash rapide.

**Secrets** : ne les journalisez jamais ; utilisez des types qui ne les affichent pas en `Debug`/`Display` (newtype avec `Debug` redacted), chargez-les depuis des sources sûres (variables d'environnement avec prudence, fichiers avec permissions, Vault/KMS/HSM, secrets Kubernetes), limitez leur durée de vie, effacez (au mieux) les buffers (`zeroize` pour les types sensibles), désactivez les core dumps, attention aux swap/KSM/`/proc`. `secrecy`/`zeroize` aident mais ne garantissent pas l'effacement de toutes les copies (mémoire, logs, crates).

**Paniques et déni de service** : une panique dans une tâche Tokio est isolée mais consomme des ressources ; dans un thread FFI, elle peut être catastrophique. `unwrap()` sur une entrée utilisateur, `expect()` non justifié, indexation directe, tranches non vérifiées, récursion non bornée, désérialisation de structures profondes, boucles sur des tailles fournies par l'utilisateur → DoS. Configurez `panic = "abort"` en production si vous préférez un crash propre à un état incohérent, ou gérez les paniques par tâche avec supervision ; dans tous les cas, testez et alertez.

**Permissions et sandbox** : le processus doit tourner avec le minimum de privilèges (utilisateur non root, capabilities supprimées, seccomp/AppArmor/SELinux, système de fichiers en lecture seule, pas de réseau sortant si inutile). Pour les bibliothèques qui exécutent du code ou du WASM, utilisez un sandbox (Wasmtime avec limites de mémoire/CPU, isolation, pas d'accès OS par défaut). Rust n'est pas une sandbox par lui-même.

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

Ce workflow n'est pas une garantie : il exécute du code de dépendances et de `build.rs` dans le runner. Pour un projet sensible, séparez les jobs, limitez les permissions (`permissions: contents: read`), n'utilisez pas `pull_request_target` avec du code non fiable, épinglez les actions tierces par SHA plutôt que par tag, et ne mettez aucun secret dans les jobs de PR. Pour la publication d'un binaire, ajoutez une signature/attestation de provenance et vérifiez que l'artefact publié correspond au commit testé. Enfin, mettez à jour la toolchain et les dépendances de façon planifiée (Renovate/Dependabot) : un projet sans vulnérabilité aujourd'hui peut en avoir une demain via une dépendance transitive, et un audit ponctuel ne remplace pas une surveillance continue.

## 7.5 TP associé — Audit complet (TP 6, Module 8)

Le TP 6 propose l'audit d'un projet Rust réel (le vôtre ou un projet open source) : inventaire des dépendances, `cargo audit`/`deny`, revue des `unsafe`/FFI, analyse des entrées, secrets, build, CI, tests (fuzzing/Miri/sanitizers), performance. Le corrigé (annexe E) donne la grille et les points de contrôle.

## 7.6 Vérifiez votre compréhension

1. Pourquoi `Cargo.lock` est-il important pour les applications, et pourquoi `--locked` en CI ?
2. Pourquoi un `build.rs` est-il une surface d'attaque, et comment limiter le risque ?
3. Pourquoi `cargo audit` ne suffit-il pas à garantir la sécurité ?
4. Pourquoi ne faut-il jamais implémenter sa propre crypto, et que vérifier dans une bibliothèque crypto ?
5. Pourquoi la désérialisation peut-elle provoquer un déni de service, et comment s'en protéger ?

**Éléments de réponse**

1. Parce qu'il fixe les versions exactes des dépendances transitives, assurant des builds reproductibles et évitant qu'une mise à jour surprenante introduise une régression ou une vulnérabilité ; `--locked` échoue si le lock n'est pas à jour ou si Cargo devrait le modifier, garantissant que la CI teste exactement les versions verrouillées.
2. Parce qu'il s'exécute à la compilation avec les droits de l'utilisateur/CI et peut exécuter du code arbitraire, lire des secrets, écrire des fichiers, accéder au réseau ; limitez les dépendances qui en contiennent, auditez-les, isolez la CI, minimisez les secrets et utilisez des environnements éphémères.
3. Parce qu'il ne connaît que les avis publiés dans la base RustSec ; une vulnérabilité non encore signalée, une crate malveillante, un bug logique, un `unsafe` incorrect ou une mauvaise configuration ne sont pas détectés.
4. Parce que la crypto est facile à mal implémenter (nonces, padding, constant-time, aléa, side-channels) et que les erreurs sont souvent invisibles ; utilisez des bibliothèques éprouvées, vérifiez les versions/avis, l'usage correct des API (AEAD, RNG cryptographique, gestion des nonces/clés), les tests et la documentation.
5. Parce qu'une entrée peut demander des allocations énormes, une récursion profonde, des structures complexes ou un temps de calcul excessif ; limitez les tailles/profondeur, utilisez des lecteurs bornés, validez avant d'allouer, configurez des timeouts et des limites de ressources, testez avec fuzzing.

> **À retenir**
> - **La sûreté mémoire de Rust ne protège pas des dépendances, de la logique, des secrets ni de la chaîne de build.**
> - **`Cargo.lock` + `--locked`, `cargo audit`/`deny`, revue des `build.rs`/proc-macros, SBOM et builds reproductibles.**
> - **Crypto éprouvée, validation aux frontières, moindre privilège, pas de secrets dans les logs/core.**
> - **CI : fmt, clippy, tests, audit, fuzzing/Miri/sanitizers pour les zones sensibles, artefacts signés.**
