# Module 8 — Concevoir un projet Rust réel

> **Objectifs**
>
> - Concevoir l'architecture d'un service ou outil Rust : frontières, modules, types, dépendances, erreurs et extensibilité.
> - Construire un pipeline de parsing zéro-copie, un serveur réseau robuste, une observabilité exploitable et un déploiement sûr.
> - Organiser les tests (unitaires, intégration, propriétés, fuzzing, Miri/sanitizers, charge) et la revue de code.
> - Mener un audit complet et prioriser les corrections.
> - Réaliser le TP 6 : audit d'un projet Rust réel et plan de remédiation.

**Durée** : 5 h · **Prérequis** : Modules 1-7 · **TP associé** : TP 6.

## 8.0 Comprendre les concepts

Un projet Rust réel se conçoit par **frontières** : quels modules possèdent les données, quels types traversent les couches, où se trouvent les erreurs et comment les tâches communiquent. L'ownership influence l'architecture plus qu'en C++ ou en Java : un buffer réseau peut être prêté à un parseur zéro-copie, mais il faut décider qui le conserve pendant la durée de vie des vues qu'il produit. Les types et les erreurs doivent rendre les états invalides difficiles à représenter, pas seulement compiler.

Le **runtime** et le modèle de concurrence font partie du design. Un serveur Tokio, un pool de threads bloquants, un canal borné et un mécanisme d'annulation doivent être choisis ensemble ; les limites de concurrence et la backpressure évitent qu'un pic de trafic ne se transforme en saturation mémoire. Les erreurs sont catégorisées (erreur utilisateur, dépendance, bug interne) et enrichies à la frontière du service sans exposer de détails sensibles. L'observabilité (logs structurés, métriques, traces) est prévue dès le départ, car elle conditionne le diagnostic en production.

Enfin, un projet se livre : tests unitaires, intégration, propriétés, fuzzing, benchmarks, revue de code, CI, packaging, vérification des dépendances et déploiement progressif. Le module propose une méthode de revue et de conception qui relie **sûreté**, **performance**, **sécurité** et **exploitabilité**. Rust n'est pas un objectif en soi : c'est un ensemble d'outils pour rendre les invariants explicites et vérifiables, y compris après le déploiement.

## 8.1 Architecture et frontières

Un projet Rust lisible sépare **le domaine** (types et règles métier), **les adaptateurs** (réseau, stockage, CLI, FFI) et **la composition** (`main`, configuration, câblage). Les types du domaine ne dépendent pas de Tokio, de la base de données ni du format de transport : ils manipulent des données valides et expriment les invariants (newtypes, enums, constructeurs validants). Les adaptateurs traduisent les entrées externes en types du domaine et les erreurs du domaine en réponses/erreurs d'infrastructure.

**Modules et visibilité** : découpez par responsabilité, pas par type (`parser`, `orderbook`, `transport`, `config`, `telemetry`, `ffi`). Exposez une API minimale (`pub(crate)` par défaut, `pub` seulement pour ce qui doit l'être) ; les frontières de modules sont aussi des frontières de sûreté (concentrer `unsafe` dans un module). Utilisez des **newtypes** pour éviter de mélanger identifiants, unités et chaînes (`OrderId`, `Price`, `Quantity`, `ClientId`) et des **enums** pour les états/messages fermés. Les traits servent aux frontières qui doivent varier (stockage, horloge, transport) ou aux génériques de performance ; n'abusez pas des traits objets (`dyn`) dans les chemins chauds (indirection, vtable, allocations).

**Dépendances** : minimisez-les, évaluez la maintenance, la licence, les `build.rs`, les features et la surface `unsafe` ; préférez la bibliothèque standard ou de petites crates ciblées. Verrouillez `Cargo.lock`, activez seulement les features nécessaires, et isolez les dépendances lourdes derrière des adaptateurs. Séparez les crates (workspace) quand les frontières sont réelles : `core`/domaine sans I/O, `adapters`, `app`/binaire, `ffi` ; cela accélère les builds et clarifie les dépendances.

**Configuration** : chargez et validez au démarrage (types, plages, fichiers, secrets), échouez tôt avec un message clair, prévoyez des valeurs par défaut sûres et une configuration d'exemple. Ne lisez pas l'environnement au fond des fonctions ; injectez la configuration ou un contexte. Documentez les variables et les options dans le README et `--help`.

**Erreurs** : erreurs typées dans le domaine (`thiserror` ou enums manuels), contexte aux frontières (`anyhow` pour les binaires/outils, jamais pour une API de bibliothèque), conversion explicite vers les codes HTTP/exit codes, pas de panique pour une entrée utilisateur. Journalisez l'erreur avec son contexte et un identifiant de corrélation, sans secret.

## 8.2 Parsing zéro-copie et traitement de flux

Pour un parseur (protocole, CSV, logs, messages binaires), délimitez les couches :

1. **Découpage** : lire des octets depuis un buffer (`Bytes`, `&[u8]`, `BufRead`) et trouver les frontières (ligne, longueur, délimiteur) avec `memchr`/`split`/codec ; valider les tailles maximales avant de progresser.
2. **Validation** : vérifier structure, encodage, champs obligatoires, plages ; retourner des erreurs typées avec position/contexte ; ne jamais paniquer sur une entrée.
3. **Interprétation** : produire soit des vues empruntant le buffer (`&'a str`, slices, `Cow`), soit des types du domaine possédés si nécessaire. Attention aux durées de vie : les vues ne peuvent pas survivre au buffer ; si vous devez stocker au-delà, copiez ou utilisez `Bytes`/`Arc` selon le modèle de propriété.

**Buffer et framing** : pour le TCP, un flux n'est pas une suite de messages : il faut un framing (longueur préfixée, ligne, codec). Tokio `Framed` + `LengthDelimitedCodec` ou `LinesCodec` avec taille max, ou un parseur manuel avec buffer croissant borné. Gérez les messages partiels (attendre plus d'octets), les messages multiples dans un read, les tailles invalides (fermer, journaliser, limiter). Évitez de concaténer des `Vec<u8>` à chaque read ; utilisez un buffer circulaire ou `BytesMut` et découpez par `split_to`.

**Zéro-copie vs simplicité** : commencez par une version claire, mesurez, puis introduisez les vues/Cow là où le profiling montre des allocations dominantes. Un parseur zéro-copie est plus difficile à faire correctement (durées de vie, échappements, erreurs) ; gardez des tests différentiels contre une version naïve et du fuzzing. Ne conservez jamais une `&str` vers un buffer réutilisé.

**Streaming et mémoire bornée** : traitez des fichiers/ensembles ligne par ligne ou par lots (`chunks`, `BufReader::lines` avec limite, itérateurs), évitez de charger tout en mémoire ; pour les traitements longs, fournissez une progression, un arrêt propre et des métriques. Pour les gros messages, fixez un budget et rejetez tôt (HTTP 413, code fermé) plutôt que d'allouer.

### Exemple complet : parseur zéro-copie testable

Voici un mini-projet compilable qui applique la séparation domaine/adaptateur et le parsing emprunté. Créez-le avec `cargo new demo_parse`, puis remplacez `src/main.rs` par :

```rust
#[derive(Debug, PartialEq, Eq)]
pub struct Commande<'a> {
    pub nom: &'a str,
    pub valeur: &'a str,
}

pub fn parser_ligne(ligne: &str) -> Result<Commande<'_>, &'static str> {
    let ligne = ligne.trim_end_matches(|c| c == '\r' || c == '\n');
    let (nom, valeur) = ligne.split_once('=').ok_or("séparateur '=' manquant")?;
    if nom.is_empty() {
        return Err("nom vide");
    }
    if valeur.contains('\0') {
        return Err("octet nul interdit");
    }
    Ok(Commande { nom, valeur })
}

fn main() {
    let ligne = "mode=prod\n";
    match parser_ligne(ligne) {
        Ok(c) => println!("nom={} valeur={}", c.nom, c.valeur),
        Err(e) => eprintln!("erreur: {e}"),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ligne_nominale() {
        assert_eq!(
            parser_ligne("mode=prod\r\n"),
            Ok(Commande { nom: "mode", valeur: "prod" })
        );
    }

    #[test]
    fn ligne_invalide() {
        assert!(parser_ligne("sans_separateur").is_err());
        assert!(parser_ligne("=valeur").is_err());
    }
}
```

Exécutez et testez :

```bash
cargo run --quiet
cargo test --quiet
```

La sortie de `cargo run` doit être `nom=mode valeur=prod`, et les deux tests doivent passer. Ce code n'alloue aucune `String` pour les champs : `Commande<'a>` emprunte le buffer d'entrée, et le compilateur refuse de retourner une `Commande` qui survivrait à la chaîne passée à `parser_ligne`. C'est exactement le contrat d'un parseur zéro-copie : le domaine manipulate des vues tant que le buffer est vivant, et l'adaptateur (lecture fichier, socket, CLI) décide s'il doit conserver une copie avec `to_owned()` ou `String`. Pour un vrai service, remplacez `main` par un adaptateur qui lit des lignes avec `BufRead`, limite la taille de chaque ligne (par exemple 4 Kio), rejette les entrées trop longues et transforme les erreurs en réponse ou code de sortie ; gardez `parser_ligne` sans I/O pour qu'il reste testable et réutilisable. Ajoutez ensuite des tests de propriétés (`proptest`) qui vérifient qu'aucune entrée arbitraire ne provoque de panique et que `parser_ligne(format!("{nom}={valeur}"))` restitue les champs attendus. Ce petit exemple montre aussi pourquoi les lifetimes ne sont pas un obstacle : elles rendent explicite la durée de vie du buffer et empêchent une utilisation après libération, sans coût à l'exécution.

## 8.3 Réseau, concurrence et observabilité

**Serveur réseau** : écoute, accept, limite de connexions (`Semaphore`), une tâche par connexion ou un pool/event-loop selon la charge, timeouts de lecture/écriture/idle, limites de framing, arrêt propre (SIGINT/SIGTERM, drain avec délai, fermeture des canaux). Utilisez TLS via `rustls` (configuré correctement : versions, suites, certificats, ALPN, mTLS si nécessaire) ou terminez TLS au proxy selon l'architecture ; ne réimplémentez pas la crypto.

**Concurrence** : partagez l'état immuable via `Arc`/références, utilisez des canaux bornés pour les messages et la backpressure, des `Semaphore` pour les ressources, des `JoinSet`/supervision pour les tâches, et des `CancellationToken` pour l'arrêt. Évitez les verrous tenus à travers `.await` ; si nécessaire, `tokio::sync::Mutex` et sections critiques courtes. Pour les opérations bloquantes, `spawn_blocking` avec un pool borné. Pour les charges CPU, un pool dédié/Rayon ; ne mélangez pas calculs longs et I/O sur les mêmes workers.

**Observabilité** : utilisez `tracing` (spans, champs structurés, niveaux, filtres) plutôt que des `println!` ; logs JSON en production, identifiant de corrélation, latence/débit/erreurs, saturation des files/du pool, version du binaire, sans secrets. Exposez des métriques (compteurs, histogrammes) via Prometheus/OpenTelemetry ou un endpoint interne ; instrumentez les frontières (requête, message, appel externe) sans surcharger le hot path. Alertes sur symptômes (latence de queue, taux d'erreur, saturation), pas seulement sur CPU. Tracez les erreurs avec leur chaîne de causes ; échantillonnez les traces en production.

**Déploiement** : binaire statique ou image minimale (distroless), utilisateur non root, système de fichiers en lecture seule, limites CPU/mémoire/pids, healthchecks, arrêt propre, logs sur stdout/stderr, configuration par environnement/fichier, secrets montés et non dans l'image. Fournissez une procédure de rollback et des métriques de démarrage (version, config validée).

## 8.4 Tests, revue et audit

**Pyramide** : tests unitaires du domaine et du parseur (cas normaux, limites, erreurs), tests d'intégration du serveur (port éphémère, client réel, timeouts, arrêt), tests de propriétés (`proptest`) pour les parseurs/encodeurs (aller-retour, invariants, pas de panique), fuzzing (`cargo-fuzz`) aux frontières binaires/réseau, Miri pour les modules `unsafe`, sanitizers pour la FFI, tests de charge pour la latence/backpressure. Tests déterministes : horloge/timers injectés (`tokio::time::pause`), pas de `sleep` arbitraire, pas de dépendance à l'ordre des tests. Couverture utile (pas un objectif absolu) et tests de régression pour chaque bug.

**Revue de code** : cherchez les invariants et les frontières (entrées non validées, `unwrap`/indexation, tailles non bornées, `unsafe` sans `SAFETY`, dépendances ajoutées, fuites de secrets, tâches non supervisées, annulation dangereuse, verrous à travers `.await`, erreurs avalées). Utilisez Clippy (`-D warnings` selon le contexte), fmt, `cargo deny`/audit en CI, et une checklist de revue (annexe B).

**Audit complet (TP 6)** : pour un projet donné (le vôtre ou open source) :

1. **Cartographier** : architecture, données sensibles, frontières de confiance, dépendances directes/transitives, zones `unsafe`/FFI, `build.rs`/proc-macros, points d'entrée réseau/fichier/CLI.
2. **Outils** : `cargo audit`, `cargo deny check`, `cargo geiger` (si installé), `cargo tree -d`, `cargo metadata`, `cargo outdated` (information), Clippy, tests, Miri/sanitizers sur les zones concernées.
3. **Revue manuelle ciblée** : validation des entrées, tailles/limites, crypto/RNG, secrets (`grep` ciblé, historique git, logs), permissions/déploiement, CI, gestion des erreurs/paniques, dependence `build.rs`.
4. **Dynamique** : fuzzing des parseurs, tests de charge/DoS (payloads profonds, grandes tailles), vérification des timeouts et de l'arrêt, observation des logs (pas de secrets).
5. **Rapport** : constats classés par sévérité (critique/élevé/moyen/faible) avec preuve, impact, correctif, effort ; quick wins vs refontes ; plan de vérification et de suivi. Ne confondez pas absence de vulnérabilité signalée et absence de risque ; documentez les risques acceptés.

Le corrigé du TP 6 (annexe E) fournit une grille de notation et un exemple de rapport.

## 8.5 Vérifiez votre compréhension

1. Pourquoi les types du domaine ne doivent-ils pas dépendre de Tokio ou de la base de données ?
2. Pourquoi un flux TCP doit-il être « framé », et que se passe-t-il sans framing ?
3. Pourquoi une architecture à crates multiples peut-elle améliorer la sécurité et la vitesse de build ?
4. Quels tests privilégier pour un parseur binaire, et pourquoi ?
5. Pourquoi `cargo audit` et Clippy ne suffisent-ils pas pour un audit de sécurité ?

**Éléments de réponse**

1. Parce que le domaine doit rester testable, réutilisable et indépendant des choix d'infrastructure ; les dépendances I/O/runtime dans le domaine couplent la logique métier à un runtime et rendent les tests plus lourds et les changements plus coûteux. Les adaptateurs traduisent les entrées/sorties.
2. Parce que TCP est un flux d'octets sans frontières de messages : les lectures peuvent contenir un message partiel, plusieurs messages ou des octets d'un message suivant. Sans framing (longueur, délimiteur, codec), le parseur ne sait pas où commence/finit un message et peut désynchroniser ou allouer sans limite.
3. Parce que les dépendances d'une crate `core` sans I/O sont plus petites et plus faciles à auditer ; les frontières empêchent les dépendances lourdes (Tokio, TLS, base) de contaminer le domaine, réduisent les features et découpent les compilations ; la crate `unsafe`/FFI peut être isolée et testée séparément.
4. Des tests de propriétés (aller-retour, invariants, absence de panique sur entrées arbitraires), du fuzzing avec corpus et comparaison à une implémentation de référence, des tests de cas limites et de tailles invalides, et Miri/sanitizers si `unsafe` ; parce que les parseurs binaires sont exposés à des entrées malformées et que les bugs y sont souvent des cas limites ou des dépassements.
5. Parce qu'ils ne détectent que les problèmes connus ou certains motifs : un `cargo audit` ne voit pas les vulnérabilités inconnues, la logique, les secrets, les mauvaises configurations, les `build.rs` malveillants ou l'absence de limites ; Clippy analyse la forme du code, pas les exigences de sécurité ni le comportement à l'exécution.

> **À retenir**
> - **Domaine au centre, adaptateurs autour, dépendances minimales et verrouillées.**
> - **Framing, limites, backpressure, timeouts et arrêt propre** sont non négociables pour un service réseau.
> - **Observabilité structurée et sans secrets** : logs, métriques, traces, corrélation.
> - **Tests différentiels + propriétés + fuzzing** pour les parseurs ; Miri/sanitizers pour l'`unsafe` ; audit outillé ET revue manuelle.
