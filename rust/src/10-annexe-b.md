# Annexe B : Checklists et modèles

<!-- ESSENTIEL:DEBUT -->
## En bref

**Propriété et API** - [ ] Les types du domaine ne dépendent pas d'I/O, de Tokio, de la couche de stockage ou du format de transport.
- [ ] Les identifiants/unités sont distingués par des newtypes ; les états fermés par des enums.
- [ ] Les fonctions empruntent (`&str`, `&[T]`, `impl AsRef`) plutôt que d'exiger `String`/`Vec` quand la propriété n'est pas nécessaire.
- [ ] Les lifetimes explicites sont justifiées ; pas de `'static` ajouté pour contourner un problème de conception sans raison (tâche, cache, thread).
- [ ] Pas de `clone()`/`to_string()`/`collect()` dans un chemin chaud sans justification mesurée.
- [ ] Les traits sont utilisés pour l'abstraction réelle ; pas de `dyn` dans un hot path sans mesure.

## Parcours du chapitre

- B.1 Revue de code Rust
- B.2 Checklist d'audit de sécurité d'un projet Rust (TP 6)
- B.3 Modèle de rapport de constat
- B.4 Modèle de `SAFETY` pour FFI
- B.5 Checklist de revue d'une dépendance critique
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
<!-- DETAIL:FIN -->
