# Annexe E : Corrigés des TP et de l'examen

<!-- ESSENTIEL:DEBUT -->
## En bref

**Attendu** : un parseur qui découpe une entrée (`&str` ou `&[u8]`) en tokens empruntant l'entrée, avec positions et erreurs typées. pub fn tokenize(input: &str) -> Result<Vec<Spanned<'_>>, ParseError> { todo!() }
```

## Parcours du chapitre

- E.1 TP 1 : Parseur de tokens zéro-copie
- E.2 TP 2 : Machine à états typée et CLI
- E.3 TP 3 : Pool de workers avec file bornée
- E.4 TP 4 : Serveur TCP line-based avec limites
- E.5 TP 5 : Benchmark et réduction des allocations
- E.6 TP 6 : Audit complet d'un projet Rust : grille
- E.7 Corrigé de l'examen : Partie 1
- E.8 Corrigé de l'examen : Partie 2
- E.9 Corrigé de l'examen : Partie 3
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Avertissement sur les corrigés de TP** : les choix d'API, de types et de crates varient selon le contexte. Les corrigés donnent la **démarche**, les **invariants**, les **tests attendus** et les **pièges** ; un TP est réussi si le code compile sans `unsafe` injustifié, que les invariants sont explicites et que les tests couvrent les cas limites, pas si la solution ressemble mot pour mot à celle-ci.

## E.1 TP 1 : Parseur de tokens zéro-copie

**Attendu** : un parseur qui découpe une entrée (`&str` ou `&[u8]`) en tokens empruntant l'entrée, avec positions et erreurs typées.

```rust
#[derive(Debug, PartialEq)]
pub enum Token<'a> {
    Ident(&'a str),
    Number(&'a str),
    Str(&'a str),
    LParen,
    RParen,
    Comma,
}

#[derive(Debug, PartialEq)]
pub struct Spanned<'a> { pub token: Token<'a>, pub start: usize, pub end: usize }

#[derive(Debug, PartialEq)]
pub enum ParseError { UnexpectedChar { pos: usize }, UnterminatedString { pos: usize }, Empty }

pub fn tokenize(input: &str) -> Result<Vec<Spanned<'_>>, ParseError> { todo!() }
```

**Points clés** :

- La durée de vie de `Token<'a>` est liée à l'entrée ; aucune `String` allouée pour les identifiants/nombres. Pour les chaînes avec échappements, soit renvoyer `Cow<'a, str>` (emprunt sans échappement, possédé avec), soit documenter que les échappements ne sont pas supportés, soit parser dans un buffer fourni. Ne stockez jamais une vue vers un buffer réutilisé.
- Positions en **octets** (`&input[start..end]`) ou en caractères/`char` selon le besoin ; documentez l'unité. Pour Unicode, `str::char_indices` évite de couper un `char` ; pour les octets, validez l'UTF-8 si le contrat l'exige.
- Erreurs avec position, sans panique : caractère inattendu, chaîne non terminée, entrée vide, nombre invalide (selon le lexer), profondeur/anomalies.
- Tests : cas normaux, entrée vide, token en fin de flux, ponctuation adjacente, Unicode, chaîne avec échappement/NUL, très longue entrée (mémoire stable), propriétés (`proptest`/fuzzing) : pas de panique, positions croissantes et bornées, concaténation des spans cohérente.

**Pièges**

- Lifetimes trop restrictives sur les helpers (`fn skip_ws(s: &str) -> &str` pour renvoyer le reste emprunté)
- Utilisation de `split_whitespace` qui perd la ponctuation
- `char` vs octet
- Allouer `String` dans une boucle chaude
- Parser une chaîne avec `trim()` qui invalide le span.
- Comparez avec une version naïve pour valider les résultats.


## E.2 TP 2 : Machine à états typée et CLI

**Attendu** : un automate où les états illégaux ne sont pas représentables, avec transitions explicites et CLI typée (sous-commandes, options validées, erreurs, codes de sortie).

```rust
#[derive(Debug)]
pub enum State { Idle, Running { attempts: u32 }, Done { ok: u32 }, Failed { reason: String } }

#[derive(Debug)]
pub enum Event { Start, AttemptOk, AttemptErr(String), Finish }

#[derive(Debug, PartialEq)]
pub enum TransitionError { Invalid { from: &'static str, event: &'static str }, TooManyAttempts }

impl State {
    pub fn apply(self, event: Event) -> Result<State, TransitionError> { todo!() }
}
```

**Points clés** :

- Représentez les états avec des données utiles (`Running { attempts }`) et les transitions comme des méthodes pures `self -> Result<State, Error>` ; les événements invalides renvoient une erreur typée (ou un type d'état cible qui exclut le cas par construction, par exemple machine typée générique, plus complexe).
- CLI : `clap` (dérive) ou parseur manuel si zéro dépendance ; options typées (`PathBuf`, enums de sous-commandes), validation au démarrage, `--help`, `--version`, erreurs lisibles, `ExitCode`/codes différents pour usage (2), erreur métier (1), succès (0). Variez le code de sortie pour les scripts, pas seulement 1.
- Erreurs : `thiserror` pour une bibliothèque, `anyhow` avec contexte pour le binaire ; ne perdez pas la cause ; ne journalisez pas les secrets.
- Tests : toutes les transitions valides/invalides, séquences, `clap` avec arguments manquants/invalides (tests d'intégration ou `try_parse_from`), entrées/sorties de fichiers, codes de sortie ; propriétés : toute séquence d'événements produit un état valide ou une erreur, pas de panique.

**Pièges**

- États incohérents (`Running` avec `attempts=0`), transitions partielles, mutations avant validation (laissez `self` être remplacé atomiquement), `unwrap` sur les arguments, erreurs qui affichent des valeurs sensibles.


## E.3 TP 3 : Pool de workers avec file bornée

**Attendu** : un pool de N workers consommant des tâches d'une file **bornée**, avec métriques, arrêt propre et supervision.

```rust
pub struct Job { pub id: u64, /* payload, réponse via oneshot/canal */ }
pub struct Pool { tx: std::sync::mpsc::SyncSender<Job>, handles: Vec<std::thread::JoinHandle<()>>, /* counts */ }
```

**Points clés** :

- File bornée (`sync_channel(cap)` ou `ArrayQueue` + `Condvar`) : `send` attend/renvoie `Full` quand le pool est saturé → backpressure visible par l'appelant. Documentez la politique (bloquer, `try_send` + rejet, timeout).
- Un `Arc` pour les métriques (compteurs atomiques) et pour l'état partagé ; pour les résultats, `oneshot` (Tokio) ou canal dédié par tâche ; éviter un `Mutex<Vec<Results>>` global non borné.
- Arrêt : fermer la file (drop des producteurs/envoi d'un signal `Shutdown`), joindre les workers, vider/compter les tâches restantes selon la politique, ne pas perdre silencieusement des tâches ; goutte d'eau (`Drop`) qui arrête et joint.
- Gestion des paniques : un worker qui panique doit être détecté (compteur `JoinHandle`/supervision) ; attrapez les paniques au niveau tâche (`catch_unwind` si le travail est `UnwindSafe`, ou isolez le worker) et remplacez-le/alertez plutôt que de laisser le pool silencieusement mort. Ne masquez pas les paniques en production sans log.
- Tests : `N` tâches de durée variable, file pleine (vérifier backpressure), arrêt pendant le traitement, panique d'une tâche, métriques exactes, pas de deadlock ; stress test avec comptage (chaque tâche produit exactement un résultat), Miri/loom pour les primitives maison.

**Pièges**

- File non bornée (mémoire illimitée), workers qui meurent sur panique sans remplacement, verrou tenu pendant l'exécution d'un job, `Arc<Mutex<Receiver>>` (sérialise la réception, acceptable mais mesurez-le), deadlock si les workers envoient des résultats dans un canal dont personne ne lit et que ce canal est borné.


## E.4 TP 4 : Serveur TCP line-based avec limites

**Attendu**

- Serveur Tokio avec framing ligne limité (4 Ko), `Semaphore` de connexions (par exemple 100), timeouts de lecture (inactivité 30 s) et d'écriture (2 s), compteurs, arrêt SIGTERM propre.


- **Lecture** : imposer la borne explicitement (par exemple `LinesCodec::new_with_max_length(4096)`, `AsyncReadExt::take(limite + 1)` ou une boucle `fill_buf`/`consume` avec compteur) ; `BufReader::read_until(b'\n', &mut buf)` seul peut accumuler une ligne arbitrairement longue. Ne pas utiliser `lines()` sans vérifier la taille max. Si la ligne dépasse la limite : répondre une erreur ou fermer, sans accumuler. Supprimer `\r\n`/`\n` proprement ; gérer UTF-8 invalide (octets) selon le protocole.
- **Écriture** : `write_all` sous `timeout` ; un client qui ne lit pas remplit le buffer TCP puis bloque l'écriture → le timeout libère le worker/la tâche. Limiter le budget par connexion et la taille des réponses.
- **Connexions** : `Semaphore` avec `acquire_owned().await` avant de traiter ; décider si l'acceptation attend un permis (backpressure) ou ferme ; compter actifs/refusés. `JoinSet`/liste de handles pour attendre les tâches au shutdown.
- **Arrêt** : `tokio::signal::ctrl_c()`/`unix::signal(SignalKind::terminate())`, `CancellationToken` ; arrêter d'accepter, annuler les tâches en cours ou les laisser finir avec un délai (`timeout`), joindre, journaliser le nombre restant.
- **Mesures/tests** : client ligne de 1 Mo (rejet, RSS stable), client muet (timeout), client qui ferme brutalement (pas de panique), 200 connexions (limite tenue), SIGTERM (sortie < délai), charge soutenue (RSS/latence). Tests unitaires du framing (plusieurs lignes dans un read, ligne partielle, limite exacte), test d'intégration TCP sur port éphémère.

**Erreurs fréquentes**

- Bloquer dans une tâche (`std::thread::sleep`, traitement CPU long, `std::io` bloquant)
- Spawn sans limite
- Pas de timeout d'écriture
- Compter les octets mais pas la taille de ligne
- Oublier `shutdown`
- Annuler une écriture partielle sans politique de reprise.


## E.5 TP 5 : Benchmark et réduction des allocations

**Attendu** : mesure reproductible avant/après, réduction documentée des allocations, pas de régression de correction.

- **Baseline** : `criterion` avec tailles d'entrée (par exemple 1 K, 100 K, 1 M lignes), `black_box` sur l'entrée et le résultat, échauffement, échantillons suffisants ; compteur d'allocations via `#[global_allocator]` de test ou `heaptrack`/`dhat`. Notez temps, allocations, RSS.
- **Optimisations typiques** : parser des `&str`/slices au lieu de `String`, `split_once`/`memchr`, éviter `Vec<String>` par ligne (réutiliser des buffers ou des indices), `write!` dans un `String` réutilisé, `BufWriter`, `with_capacity` quand la taille est connue, `Cow` pour les champs optionnels, ignorer les champs inutiles sans allouer.
- **Profiling** : `perf record`/`flamegraph`, vérifier les fonctions chaudes, les allocations, les divisions, les bornes ; tester `target-cpu=native` sur une machine dédiée et documenter la portabilité ; ne pas utiliser `get_unchecked` sans preuve de borne et test.
- **Correction** : tests de propriétés/fuzzing comparant la version optimisée à la version naïve (mêmes résultats/erreurs), gestion des entrées invalides, pas de panique. Un gain sans test de correction n'est pas accepté.
- **Rapport** : tableau avant/après (temps, allocations, mémoire), commandes exécutées, limites (machine, charge, bruit), conclusion. Exemple d'attendu : « sur 100 K lignes, allocations divisées par 10, temps -40 %, mêmes résultats sur 10 000 entrées aléatoires + corpus fuzz ».

## E.6 TP 6 : Audit complet d'un projet Rust : grille

**Rendu attendu** : un rapport (modèle en annexe B.3) + preuves exécutables (commandes, tests, PoC) + plan de remédiation priorisé.

| Domaine | Solide | À améliorer |
|---|---|---|
| Périmètre et cartographie | Flux, frontières de confiance, actifs, zones `unsafe`/FFI/`build.rs` identifiés | Liste de fichiers sans modèle de menace |
| Dépendances | `Cargo.lock`/`--locked`, `cargo audit`/`deny`/`tree`, revue des crates critiques et des licences, sources épinglées | Seulement `cargo audit` |
| Revue manuelle | Entrées, authz, crypto/RNG, secrets, erreurs/paniques, concurrence, déploiement | Surface partielle, pas de preuve |
| Dynamique | Tests + Miri/sanitizers + fuzzing + charge/DoS contrôlés | Uniquement tests unitaires |
| Constats | Sévérité justifiée, preuve reproductible, impact, correctif, effort | Liste de symptômes sans priorisation |
| Plan | Quick wins puis refontes, tests de non-régression, propriétaires/échéances, risques acceptés documentés | Recommandations générales |

**Exemples de constats attendus**

- Taille de ligne/frame non bornée (DoS mémoire), `unwrap` sur entrée réseau, `Cargo.lock` absent ou build CI sans `--locked`, dépendance critique non maintenue/avec `build.rs` réseau, secret dans un log ou l'historique git, `unsafe` sans `SAFETY`/Miri, tâche Tokio non supervisée, absence de timeout/backpressure, crypto maison ou RNG non cryptographique, désérialisation non bornée, permissions de conteneur excessives, workflow CI `pull_request_target` avec secrets.


**Ce qui fait échouer l'audit**

- Rapport sans commande ni preuve, constats non localisés, absence de revue des dépendances/`unsafe`, ou conclusion « pas de vulnérabilité trouvée » sans limites méthodologiques.


## E.7 Corrigé de l'examen : Partie 1

1. **Borrow** : `w` emprunte `s` (référence immutable) puis `s.clear()` exige un emprunt mutable alors que `w` est encore utilisé par `println!`.
    - Corrections : (a) rendre `w` possédé (`let w = first_word(&s).to_owned();`) ou utiliser un index/`String`
    - (b) limiter la portée de `w`/utiliser `w` avant `clear` (`let n = first_word(&s).len();` puis clear) ou ne pas muter `s`
    - Changer la signature en `fn first_word(s: &str) -> &str` est une bonne pratique mais ne résout pas le conflit d'utilisation.

2. **Rc/Arc** : `Rc` incrémente un compteur non atomique, ce qui serait une data race entre threads → `!Send`/`!Sync` :
    - `Arc` rend le comptage sûr mais `Arc<T>` ne donne que des références partagées immuables à `T`
    - Pour muter, il faut une intériorité mutable (`Mutex`, `RwLock`, atomiques) avec ses coûts et règles.

3. **RwLock** : utile quand lectures concurrentes nombreuses et écritures rares (plusieurs lecteurs simultanés).
    - Pièges : coût des primitives, risque de famine (lecteurs ou écrivain selon politique/OS), poison si un détenteur panique, sous-optimal si écritures fréquentes ou sections courtes
    - Attention au cache-line bouncing et à l'absence de récursivité.

4. **Future paresseux** : un `async fn` construit une machine à états sans l'exécuter :
    - Sans `.await`/`spawn`, `f` est droppé sans progresser.
    - Le compilateur émet un avertissement `unused_must_use` (le type `impl Future` est `#[must_use]`)
    - Avec `let _ = f;`, l'avertissement peut disparaître mais rien n'est exécuté.

5. **Annulation** : dropper un futur l'arrête immédiatement (il ne sera plus pollé et ses destructeurs s'exécutent) ; `JoinHandle::abort` est différent :
    - `JoinHandle::abort` demande l'annulation d'une tâche spawnée, effective au prochain point de suspension (pas préemptif : un calcul long sans `.await` continue).
    - Une écriture partielle peut avoir déjà émis des octets : annuler laisse le pair dans un état incertain, un retry peut dupliquer/mélanger
    - Il faut idempotence, framing, transaction ou terminaison explicite.

6. **Vec vs futur auto-référencé** : déplacer un `Vec` ne déplace que le triplet pointeur/capacité/longueur :
    - Le buffer tas reste à la même adresse, donc les éléments ne bougent pas.
    - Un futur `async` peut contenir des références vers ses propres champs
    - Le déplacer invaliderait ces références.
    - `Pin` empêche de déplacer la valeur (pour les types non-`Unpin`) en n'exposant pas de `&mut` permettant un move.

7. **Transmute invalide** : un `bool` doit valoir 0 ou 1 :
    - Les autres motifs sont des valeurs invalides, et produire une valeur invalide est immédiatement UB même sans la lire.
    - Autres exemples : référence nulle (`transmute::<usize, &T>(0)`), discriminant d'enum hors variantes, `char` hors scalaire Unicode (par exemple surrogate `0xD800`), `NonZeroU32` à zéro.

8. **`build.rs`** : exécuté à la compilation avec les droits de l'utilisateur/CI, il peut lire des secrets, écrire des fichiers, accéder au réseau, lancer des processus
    - Une dépendance compromise peut exfiltrer ou altérer le binaire.
    - Mesures : CI éphémère et isolée, pas de secrets exposés aux builds de PR, réseau sortant restreint ou miroir/vendor contrôlé, revue/`cargo vet` des crates critiques, épinglage, SBOM, absence de `pull_request_target` dangereux, exécution des builds non fiables dans un conteneur sans privilèges.

9. **Angles morts de `cargo audit`** : vulnérabilités non encore publiées/inconnues :
    - Bugs logiques, configuration, secrets et permissions
    - Crates malveillantes ou typosquatting
    - `unsafe`/FFI incorrect
    - Code soumis à des features non activées ou dépendances de build
    - Absence de mesures dynamiques (fuzzing, Miri, charge).
    - Il compare aussi un lock à une base, pas le comportement à l'exécution.

10. **Debug et secrets** : `#[derive(Debug)]` affiche les champs, qui peuvent finir dans les logs, traces, erreurs ou dumps.
    - Concevez un newtype sans `Debug` dérivé ou avec une implémentation manuelle redacted (`Token(***)`), utilisez `secrecy`/`zeroize`, ne mettez pas le secret dans les messages d'erreur, et auditez les logs.


## E.8 Corrigé de l'examen : Partie 2

### E.8.1 Cache et borrow checker

- Avec `get(&self, key: &str) -> Option<&str>` (lifetime élidée liée à `&self`), le code compile et évite les copies, mais la référence retournée maintient un emprunt partagé de `cache` ; tant qu'elle est utilisée, impossible d'appeler `insert(&mut self, ...)`. Avec `&mut self` sur `get`, l'emprunt serait exclusif et bloquerait toute autre utilisation du cache.
- **Alternative 1 (référence partagée, mutation par cellules séparées)** : `get(&self, key: &str) -> Option<&str>` et réserver `&mut self` à `insert` ; l'appelant clone/convertit s'il doit muter tout en gardant la valeur, ou structure le code en deux phases. Pour permettre get+insert concurrents sans conflit global, utiliser un cache shardé (`DashMap`, `RwLock` par shard) ou un design par indices.
- **Alternative 2 (valeur possédée partagée)** : stocker `Arc<str>` (ou `Rc<str>`) et retourner `Option<Arc<str>>` cloné (clone = incrément de compteur, pas de copie de chaîne) ; l'appelant possède sa valeur indépendamment du cache, au prix d'une allocation par clé et d'une indirection.
- **Alternative 3 (index/handle)** : `get` retourne un `Option<KeyId>`/index et une méthode `resolve(&self, id) -> &str` ; la valeur peut être utilisée après mutation si l'id reste valide (génération pour éviter l'ABA), mais l'API est plus lourde.
- **Appelant** : `let v = cache.get(k); cache.insert(k2, v2); use(v);` échoue car `v` emprunte `cache` immuablement jusqu'à sa dernière utilisation (NLL) et `insert` demande `&mut cache`. Solutions : utiliser `v` avant `insert` ; cloner en `String`/`Arc<str>` ; faire retourner une valeur possédée par `get` ; restructurer en `let owned = cache.get(k).map(str::to_owned); drop(v); cache.insert(...); use(owned)`. Le clonage n'est évitable que si l'API ou le découpage en shards le permet ; ne rendez pas le cache `&mut` pour obtenir une référence, cela aggrave le conflit.

### E.8.2 Contention des métriques

- Sources : (1) un `Mutex<HashMap>` global sérialise toutes les mises à jour, même sur des clés différentes (contention de verrou, files d'attente, cache line) ; (2) lookup allouant ou hachage coûteux (`String` par requête si `HashMap<String, _>` est interrogé avec `&str` correctement, mais insertion initiale alloue) ; (3) `AtomicU64` global unique : toutes les mises à jour touchant la même ligne de cache rebondissent entre cœurs (cache-line ping-pong), et le compteur devient un point chaud unique, surtout avec `fetch_add` ; (4) agrandissements du `HashMap` et allocations sous verrou ; (5) contention de l'allocateur si des `String` sont créées.
- Conception : sharder par hash de clé (N `Mutex<HashMap>` ou `DashMap`) pour parallélisme ; **compteurs par thread/cœur** (thread-local ou tableau `[CachePadded<AtomicU64>; N]`) agrégés périodiquement, avec padding pour éviter le false sharing ; sémantique : exacte si chaque incrément est atomique et l'agrégation somme tous les compteurs ; une approche par échantillonnage/HDR donne de l'approximation pour la latence. Mémoire : chaque compteur/échantillon coûte ; bornez le nombre de clés (sinon cardinalité explosive) avec une éviction/limite ou des métriques pré-agrégées.
- Cohérence à l'arrêt : joindre les workers, vider les compteurs locaux/canaux, agréger une dernière fois ; ne pas perdre de tâches en vol (drainer la file ou compter les rejets). Tests : injecter un nombre connu de requêtes par thread, vérifier somme exacte ; stress concurrent avec `loom` pour les primitives maison ; vérifier la propriété « somme des compteurs == total » à chaque barrière ; tester la cardinalité bornée.

### E.8.3 FFI `parse`

- Problèmes : (1) `s.as_ptr()` n'est pas NUL-terminé même si la fonction C pourrait attendre `char*` terminé (ici elle prend `n`, mais le contrat doit être clair ; les octets NUL internes restent autorisés pour `len`) ; (2) types : `c_char`/`c_int`/`size_t` exacts, alignement et layout de `ResultStruct` (`#[repr(C)]`) ; (3) `MaybeUninit` : `assume_init` n'est valide que si C initialise entièrement `out` ; sur `rc != 0`, ne pas supposer un contenu valide ; sur succès, C peut n'avoir écrit qu'en partie (contrat non documenté) ; (4) `s.as_ptr()` est valide pendant l'appel seulement (pas de conservation par C) ; (5) `len` n'est pas borné, `s` peut être vide (pointeur valide mais longueur 0 : vérifier ce que C accepte) ; (6) `unsafe fn` sans section `# Safety` ; `MaybeUninit::uninit` puis passage à C est okay si C écrit tout sur succès, mais `ResultStruct` doit être FFI-safe ; (7) code d'erreur : `i32` brut sans mapping ni doc, risque de confusion avec `errno` ; (8) pas de vérification des pointeurs nuls/alignement côté C, pas de gestion de panique (C ne panique pas, mais wrapper Rust doit éviter de traverser C avec unwind).
- Signature plus sûre :

```rust
#[repr(C)]
#[derive(Debug, Clone, Copy)]
pub struct ResultStruct { pub len: usize, pub flags: u32 }

#[derive(Debug, PartialEq)]
pub enum ParseError { InvalidArgument, Ffi(i32) }

/// Wrapper sûr : valide l'entrée, garantit que C ne conserve pas les pointeurs.
pub fn parse_rs(s: &str) -> Result<ResultStruct, ParseError> {
    if s.len() > MAX_INPUT { return Err(ParseError::InvalidArgument); }
    let mut out = MaybeUninit::<ResultStruct>::uninit();
    // SAFETY: s.as_ptr() est valide pour s.len() octets pendant l'appel ;
    // out est aligné et assez grand ; le contrat C spécifie que sur rc == 0,
    // out est entièrement initialisé et ne conserve pas le pointeur.
    let rc = unsafe { parse(s.as_ptr().cast::<c_char>(), s.len(), out.as_mut_ptr()) };
    if rc == 0 {
        // SAFETY: rc == 0 implique selon le contrat que out est initialisé.
        Ok(unsafe { out.assume_init() })
    } else {
        Err(ParseError::Ffi(rc))
    }
}
```

Si C exige une chaîne NUL-terminée, utiliser `CString::new(s)` (gérer l'erreur d'octet NUL) et passer `cstr.as_ptr()` avec une longueur qui inclut le `\0` si l'API C attend la taille du buffer.
- Si C peut échouer après avoir partiellement écrit, ne pas lire `out`.
- Documenter `parse` (C ne retient pas `s`, n'écrit que sur succès, etc.).
- Tests : entrée vide, NUL interne, max+1, retour d'erreur (ne pas lire `out`), succès, tests d'intégration en C (test binaire ou harnais C compilé), ASan/UBSan/Valgrind
- Si le wrapper a de l'`unsafe` en Rust hors appel C, Miri ne peut pas exécuter l'appel C mais peut tester les helpers purs.


## E.9 Corrigé de l'examen : Partie 3

### E.9.1 Service de parsing

**Problèmes**

- (1) lignes non bornées → `BufReader::lines`/read alloue une ligne de 10 Mo (voire infinie) par connexion × N connexions → OOM
- (2) `serde_json::Value` alloue une arborescence pour chaque message et sans borne de profondeur/taille
- (3) `Arc<Mutex<Vec<Message>>>` accumule un historique non borné, et le verrou global sérialise/sert de point de contention, voire tenu pendant la sérialisation HTTP
- (4) endpoint qui renvoie l'historique complet = amplification mémoire/réseau, pas de pagination/streaming
- (5) 5 000 connexions sans `Semaphore` ni limite de tâches
- (6) clients qui ne lisent pas → écritures bloquantes sans timeout, buffers TCP en growth
- (7) `unwrap()` sur parsing utilisateur → panique, tâche morte, logs de panique, éventuelle indisponibilité
- (8) `JoinHandle` Tokio ignoré → paniques/annulations non observées, tâches zombies
- (9) pas de backpressure ni métriques de saturation, arrêt non maîtrisé.


**Architecture/correctifs**

- Framing avec `LinesCodec`/`LengthDelimitedCodec` et taille max (par exemple 64 Ko) → rejet/fermeture
- Parser en types métier `#[derive(Deserialize)]` avec limites, parsing dans un pool CPU si nécessaire, pas de `Value` dans le hot path
- Stockage borné (ring buffer/NDJSON sur disque/base) ou stream direct sans historique, ou limite par client avec rejet
- Ne pas stocker sous un unique `Mutex` : acteur avec canal borné, ou stockage par connexion
- Endpoint HTTP paginé/streamé avec taille max
- `Semaphore` de connexions et de requêtes, timeouts lecture/écriture/idle, `JoinSet` supervisé, limitation de concurrence par client
- Gestion d'erreurs `Result` sans panique, réponse d'erreur et fermeture propre
- Métriques (connexions, octets, refus, latence de parse, taille d'historique, saturation), logs structurés sans contenu sensible
- Arrêt propre (SIGTERM, drain, annulation).
- Invariants : mémoire O(connexions × taille max buffer) + stockage borné
- Toute entrée invalide produit une erreur, jamais une panique
- Aucune tâche non supervisée.


**Tests/mesures**

- Tests unitaires du framing (ligne partielle, 10 Mo, limite exacte, plusieurs lignes), parsing (JSON malformé, profond, noms inconnus, UTF-8), propriétés/fuzzing (pas de panique, bornes respectées)
- Tests d'intégration Tokio (`duplex`/port éphémère, client lent, 5 000 connexions en environnement de test avec limite attendue, SIGTERM)
- Charge réelle avec mémoire RSS bornée, latence p99, débit, refus
- Test d'annulation (`select!`/timeout/abort)
- Vérifier logs/métriques et absence de secrets.
- Comparer avant/après avec un budget mémoire explicite par connexion.


### E.9.2 Crate `fastbuf`

**Risques**

- (a) préconditions non documentées → appelants Rust inventent des contrats, UB (pointeur invalide/alignement/allocateur différent), impossible à auditer
- (b) `into_parts` consomme mais Drop libère aussi → double free/use-after-free si l'appelant réutilise le pointeur, ou UB à la destruction
- (c) panique traversant `extern "C"` → comportement indéfini/abort (selon version), service interrompu
- (d) `from_raw_parts(null, 0)` est UB même avec longueur nulle (pointeur doit être non nul et aligné) : Miri a raison
- (e) `build.rs` télécharge sans hash → exécution de code arbitraire à la compilation, supply chain compromise, build non reproductible.


**Refonte** : séparer les deux propriétaires. Pour un buffer possédé par Rust, préférez `Vec<u8>`/`Box<[u8]>` et une conversion explicite ; pour un buffer alloué par C, encapsulez-le dans un type dédié dont le constructeur `unsafe` documente l'allocateur et le `Drop` appelle le libérateur correspondant (`free` pour `malloc`, jamais pour un `Vec`). Exemple pour le cas C :

```rust
#[repr(C)]
pub struct FastBuf { ptr: NonNull<u8>, len: usize, cap: usize } // propriété C : libéré par libc::free

impl FastBuf {
    /// # Safety
    /// `ptr` doit provenir de `malloc`/`calloc` avec une allocation de `cap` octets encore valide,
    /// `len <= cap`, et l'appelant transfère la propriété (ne libère plus le pointeur).
    /// N'utilisez pas ce type pour un buffer alloué par `Vec` : le `Drop` ci-dessous appelle `free`.
    pub unsafe fn from_malloc(ptr: *mut u8, len: usize, cap: usize) -> Result<Self, Error> {
        let ptr = NonNull::new(ptr).ok_or(Error::Null)?;
        if len > cap { return Err(Error::InvalidLen); }
        Ok(Self { ptr, len, cap })
    }
    pub fn as_slice(&self) -> &[u8] {
        // SAFETY: invariant du type : ptr valide pour len octets initialisés.
        unsafe { std::slice::from_raw_parts(self.ptr.as_ptr(), self.len) }
    }
    pub fn into_raw(self) -> (*mut u8, usize, usize) {
        let me = std::mem::ManuallyDrop::new(self);
        (me.ptr.as_ptr(), me.len, me.cap)
    }
}
impl Drop for FastBuf {
    fn drop(&mut self) {
        // SAFETY: l'allocation vient de malloc (invariant du constructeur).
        unsafe { libc::free(self.ptr.as_ptr().cast()) };
    }
}
```

- Ne pas utiliser `Box::from_raw` sur un buffer `malloc` (allocateur différent) ; `into_raw` avec `ManuallyDrop` (ou `mem::forget`) transfère la propriété à l'appelant C, qui doit appeler `fastbuf_free(ptr)`/`free` selon le contrat. Documenter `cap` et l'allocateur attendu ; si le buffer peut être réalloué par Rust, utiliser l'allocateur Rust et `Box`/`Vec`, pas `malloc` mélangé.
- Exposer `extern "C"` avec `#[no_mangle]` et `#[repr(C)]`, valider pointeurs/longueurs, jamais de panique à travers C : envelopper le corps dans `catch_unwind` ou utiliser une fonction interne `Result` et retourner un code ; les callbacks C appelés depuis Rust doivent être protégés de la même manière (ou documenter qu'ils ne paniquent pas). `Send`/`Sync` selon l'usage réel (pas de `unsafe impl` par défaut ; si le buffer est possédé et non partagé, justifier).
- `build.rs` : télécharger depuis une URL HTTPS, vérifier un **hash SHA-256 épinglé** dans le dépôt avant extraction (ou vendoriser l'archive dans le dépôt), échouer si mismatch, épingler la version ; idéalement éviter le téléchargement au build et utiliser une source contrôlée. Documenter la provenance.
- Tests : cas nuls/longueur > capacité (doivent renvoyer erreur, sans `from_raw_parts`), allocation `malloc` puis `from_malloc`/drop sous ASan/LSan/Valgrind, `into_raw` puis libération C, harnais C avec callbacks qui paniquent (doit être rattrapé/abort contrôlé, pas UB), Miri pour les helpers Rust sans appel C (attention à l'allocateur libc non modélisé), fuzzing des entrées vers `parse`/constructeurs, test de hash du `build.rs` (archive altérée → échec). Outils : Miri ne voit pas la FFI C ni `malloc`/`free` réels ; ASan/UBSan/Valgrind ne prouvent pas l'absence de bugs logiques, de courses ou de problèmes de spécification ; les tests ne couvrent que les chemins exercés.
<!-- DETAIL:FIN -->
