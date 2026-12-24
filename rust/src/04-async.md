# Module 4 — Async, runtimes et I/O

> **Objectifs**
>
> - Comprendre `Future`, le polling, les wakers, `async`/`await` et le rôle d'un runtime.
> - Utiliser Tokio avec discernement : tâches, `spawn`, `select!`, timers, timeouts, annulation, `spawn_blocking`.
> - Concevoir des serveurs réseau avec limites, backpressure, gestion de la concurrence et arrêt propre.
> - Éviter les pièges : blocage du runtime, futures non pollés, cancellation non sûre, files non bornées, panics.
> - Réaliser le TP 4 : un serveur TCP line-based avec limites, timeouts et instrumentation.

**Durée** : 4 h · **Prérequis** : Modules 1-3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

Un `Future` n'est pas une tâche qui tourne en arrière-plan : c'est une **machine à états** qui ne fait rien tant qu'on ne la poll pas. Le runtime (Tokio, async-std, smol, etc.) appelle `poll()` sur les futures prêts, et le future enregistre un **Waker** pour être réveillé lorsqu'une ressource (socket, timer, canal) devient prête. Cette coopération signifie qu'un future qui bloque le thread (calcul long, I/O bloquante, verrou tenu longtemps) empêche les autres tâches du même runtime d'avancer : il faut déléguer à `spawn_blocking` ou à un pool dédié.

`async` décrit donc un **modèle d'exécution**, pas seulement une syntaxe. Le runtime fournit un ordonnanceur, des timers, des I/O non bloquantes et parfois plusieurs threads de travail ; spawner une tâche crée une unité indépendante que l'on peut annuler, attendre ou abandonner. L'**annulation** en Rust est coopérative et se produit quand un future est abandonné : toute opération partiellement commencée doit être conçue pour être interrompue sans laisser d'état incohérent (utiliser `select!` avec prudence, fermer les ressources dans `Drop`, éviter les effets de bord non idempotents).

Enfin, l'asynchrone ne supprime pas la **backpressure** : si un producteur va plus vite que le consommateur, les buffers et les canaux grossissent jusqu'à épuiser la mémoire. Les canaux bornés, les sémaphores, les limites de concurrence et les timeouts font partie du contrat. Le module aide à choisir entre threads, async et parallélisme CPU (Rayon), et à mesurer ce que l'on gagne réellement.

## 4.1 Ce qu'est un `Future`

Un `Future` est une valeur qui représente un calcul qui n'est pas encore terminé. Son trait central (simplifié) :

```rust
pub trait Future {
    type Output;
    fn poll(self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<Self::Output>;
}
```

`Poll::Pending` signifie « pas prêt, réveille-moi quand ça peut avancer » ; le **waker** stocké dans `Context` permet au futur de notifier le runtime. `async fn` compile en une machine à états qui implémente `Future` ; chaque `.await` suspend le futur jusqu'à ce que le futur interne soit prêt. **Rien ne se passe tant que le futur n'est pas pollé** : un `async fn` appelé sans `.await` ou sans être confié à un runtime ne s'exécute pas (le compilateur émet un avertissement `unused_must_use`).

**Runtime** : fournit l'exécuteur (poll les tâches prêtes), le réacteur d'I/O (epoll/kqueue/IOCP), les timers et un pool de threads bloquants. Tokio, async-std, smol, Monoio, Glommio (thread-per-core) sont des runtimes ; leurs futures sont compatibles au niveau du trait, mais les I/O et timers dépendent du runtime. `#[tokio::main]` crée un runtime multi-thread par défaut ; `current_thread` exécute tout sur un thread (utile pour certaines charges, tests, `spawn_local`).

**Pourquoi async** : gérer un grand nombre de connexions concurrentes avec peu de threads, sans bloquer par I/O. Ce n'est pas une baguette magique : le CPU-bound reste à paralléliser avec des threads/Rayon, et une opération bloquante dans une tâche async bloque un worker (et donc toutes les tâches qui y sont planifiées). Utilisez `spawn_blocking` (Tokio) pour les appels bloquants (fichiers, `std::sync` long, bibliothèques C) ou un pool dédié.

**Pinning** : un futur peut contenir des références à lui-même (générateurs), donc il doit rester à une adresse stable une fois pollé ; `Pin<Box<...>>` ou `Box::pin` pour les futurs dynamiques, `tokio::spawn` exige `Send + 'static`. En pratique, avec `async`/`await` et Tokio, vous utilisez rarement `Pin` directement, mais vous le rencontrez dans les API bas niveau (Module 6).

Pour comprendre le coût d'un `async fn`, il faut voir ce que le compilateur génère : une `struct` anonyme qui contient l'état courant (les variables locales vivantes au point de suspension) et une implémentation de `Future` dont `poll` avance la machine à états jusqu'au prochain `.await` non prêt. Chaque `.await` est un point de suspension : le futur retourne `Poll::Pending` et rend la main au runtime, qui pourra poller d'autres tâches sur le même thread. Il n'y a pas de pile dédiée par tâche comme pour un thread OS : les variables vivantes sont stockées dans le futur, qui est souvent alloué sur le tas par `tokio::spawn` ou `Box::pin`. Un futur très gros (beaucoup de variables locales, gros tableaux) produit une tâche coûteuse à déplacer et à stocker ; découper en fonctions `async` plus petites ou `Box::pin` les parties lourdes peut aider, mais la vraie réponse est de mesurer et d'éviter les buffers inutiles dans les fonctions `async`.

Le runtime n'est pas un détail interchangeable : Tokio fournit un réacteur I/O basé sur `epoll`/`kqueue`/IOCP, des timers, un pool de threads de travail et un pool `spawn_blocking`. Un `async fn` qui appelle `std::fs::read` ou `std::thread::sleep` bloque le thread de travail, pas seulement la tâche : les autres tâches assignées à ce thread attendent. `spawn_blocking` déplace l'opération vers un thread dédié et retourne un `JoinHandle` asynchrone ; utilisez-le pour les fichiers bloquants, les bibliothèques C synchrones, les calculs longs ou les verrous standard tenus longtemps. À l'inverse, `tokio::sync::Mutex` est conçu pour être tenu à travers un `.await`, mais il est plus coûteux qu'un `std::sync::Mutex` ; n'utilisez un mutex async que si vous devez réellement garder le verrou pendant une attente asynchrone. Pour un calcul CPU long, `spawn_blocking` ou un pool Rayon dédié est préférable à une boucle qui appelle `yield_now().await` : le `yield` laisse le runtime respirer mais ne rend pas le calcul parallèle.

L'annulation est un autre point de conception : quand un `timeout` ou un `select!` abandonne une branche, le futur est simplement `drop`. Les destructeurs s'exécutent, mais une opération partielle (écriture commencée, transaction ouverte, fichier créé) peut rester dans un état intermédiaire. Un `TcpStream::read` annulé peut avoir consommé une partie des données ; un `write_all` annulé peut avoir écrit un préfixe. Pour les opérations critiques, préférez une tâche détachée avec un canal de résultat, une transaction idempotente, ou un protocole qui permet de reprendre. Les paniques dans une tâche `tokio::spawn` sont capturées dans le `JoinHandle` ; si vous ne l'attendez jamais, la panique peut passer inaperçue ou être seulement journalisée. Pour un serveur, surveillez les tâches, utilisez `JoinSet` pour attendre et collecter les erreurs, et prévoyez un arrêt propre sur SIGTERM : arrêter d'accepter, laisser un délai aux requêtes en cours, puis quitter.

## 4.2 Tokio en pratique

```rust
use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader};
use tokio::net::{TcpListener, TcpStream};
use tokio::time::{timeout, Duration};

async fn handle(stream: TcpStream) -> std::io::Result<()> {
    let (read, mut write) = stream.into_split();
    let mut lines = BufReader::new(read).lines();
    while let Some(line) = lines.next_line().await? {
        let resp = format!("echo: {line}\n");
        timeout(Duration::from_secs(2), write.write_all(resp.as_bytes())).await
            .map_err(|_| std::io::Error::new(std::io::ErrorKind::TimedOut, "write timeout"))??;
    }
    Ok(())
}

#[tokio::main]
async fn main() -> std::io::Result<()> {
    let listener = TcpListener::bind("127.0.0.1:8080").await?;
    loop {
        let (stream, _) = listener.accept().await?;
        tokio::spawn(async move {
            if let Err(e) = handle(stream).await { eprintln!("connection error: {e}"); }
        });
    }
}
```

**Points clés** :

- **`tokio::spawn`** : crée une tâche détachée ; une panique dans la tâche est récupérée par le `JoinHandle` (si vous l'attendez) ou journalisée par le runtime ; ne laissez pas des tâches errer sans supervision. Pour un serveur, chaque connexion = une tâche avec timeout et limites.
- **`timeout`** : enveloppe un futur et l'annule (drop) s'il dépasse la durée. **L'annulation en Rust est coopérative** : un futur annulé est simplement drop ; les ressources sont libérées par Drop, mais une opération en cours (écriture partielle, transaction) peut être laissée dans un état intermédiaire. Concevez vos opérations pour être annulables (idempotence, transactions, pas de ressources fuitées) ou utilisez `spawn` + canal pour les opérations critiques qui doivent se terminer.
- **`select!`** : attend le premier de plusieurs futurs ; les autres branches sont droppées (annulées) — attention aux futurs non annulables ou qui ont déjà progressé (par exemple `read` partiel). Utilisez des garde-fous (`biased;`, conditions, canaux de résultat) et testez l'annulation.
- **Canaux** : `tokio::sync::mpsc` (multi-producteur, un consommateur), `oneshot` (un message), `broadcast` (plusieurs consommateurs), `watch` (dernière valeur). Les versions `tokio::sync` sont asynchrones ; `std::sync::mpsc` bloquerait le runtime. Préférez des canaux **bornés** (`channel(capacity)`) pour la backpressure ; un canal non borné peut faire croître la mémoire sans limite.
- **`spawn_blocking`** : pour les opérations bloquantes (fichiers, `std::sync::Mutex` long, appels FFI, calculs longs) ; Tokio les exécute dans un pool de threads dédié. Ne bloquez jamais le runtime avec `std::thread::sleep` (utilisez `tokio::time::sleep`) ou une boucle CPU longue (découpez avec `yield_now().await` ou déportez dans un pool CPU).
- **Mutex async** : `tokio::sync::Mutex` si vous devez tenir le verrou à travers un `.await` ; sinon `std::sync::Mutex` est plus rapide et suffit (ne le tenez pas à travers `.await`). Les verrous std ne sont pas conscients du runtime ; les tenir trop longtemps bloque le worker.
- **Arrêt propre** : `tokio::signal::ctrl_c()` ou signaux Unix, `CancellationToken` (Tokio util), arrêt du `TcpListener`, attente des tâches en cours avec un timeout, fermeture des canaux. Un serveur bien élevé répond à SIGTERM, finit les requêtes en cours et libère les ressources.

## 4.3 Backpressure, limites et robustesse

Un serveur async sans limites peut accepter des milliers de connexions, accumuler des buffers et consommer toute la mémoire. Limitez :

- **Connexions simultanées** : `Semaphore` (Tokio) avec un nombre de permits ; acceptez puis attendez un permit avant de traiter, ou fermez/différez.
- **Taille des messages/lignes** : un `BufReader::lines()` sans limite peut lire une ligne infinie ; utilisez `read_until` avec une limite ou un codec avec taille max (`LengthDelimitedCodec` avec `max_frame_len`).
- **Files** : canaux bornés, rejet ou ralentissement en amont, timeouts d'écriture/lecture.
- **Temps de traitement** : timeouts par requête, limites de concurrence par client, budget de CPU.
- **Tâches** : nombre borné de tâches ou `JoinSet` avec limites ; ne spawn pas une tâche par message sans contrôle.

**Erreurs** : distinguez les erreurs d'I/O transitoires (réessayer) des erreurs de protocole (fermer la connexion) ; journalisez sans secrets ; ne paniquez pas sur une entrée réseau invalide. Pour les tâches, surveillez les `JoinError` (panique ou annulation) et comptez-les.

**Tests** : Tokio fournit `#[tokio::test]`, `tokio::time::pause`/`advance` pour les timers (avec `test-util`), et `tokio::io::duplex` pour simuler un flux. Testez l'annulation, les timeouts, les messages partiels, les clients lents (backpressure) et l'arrêt. Les tests d'intégration peuvent lancer le serveur sur un port éphémère et utiliser un client.

## 4.4 TP 4 — Serveur TCP line-based avec limites

**Objectif** : implémenter un serveur TCP qui lit des lignes, répond, et reste robuste face aux clients lents, aux lignes trop longues et aux arrêts.

**Étape 1**. Implémentez le serveur avec Tokio : `TcpListener`, une tâche par connexion, `BufReader` avec `read_until(b'\n')` limité à 4 Ko, réponse `echo`, timeout de lecture (par exemple 30 s d'inactivité) et d'écriture (2 s). Comptez les connexions actives avec un `AtomicUsize` ou un `Semaphore` de 100 permits ; refusez ou attendez au-delà.

**Étape 2**. Ajoutez des métriques : connexions acceptées/actives/terminées, lignes traitées, erreurs, timeouts, octets ; exposez-les via un endpoint simple ou un log périodique. Utilisez des compteurs par tâche ou agrégés avec peu de contention.

**Étape 3**. Testez la robustesse : client qui envoie une ligne de 1 Mo (doit être rejetée sans exploser la mémoire), client lent qui n'écrit plus (timeout), client qui se ferme brutalement, arrêt SIGTERM (arrêter d'accepter, attendre les connexions en cours avec un délai, sortir). Vérifiez avec `ss`, `perf`, `/proc/<pid>/status` (RSS stable) et un test de charge simple (par exemple un script ou `wrk`/`hey` adapté).

**Étape 4**. Comparez une version avec canal non borné (tâches qui poussent vers un writer) et une version à canal borné : que se passe-t-il avec un client très lent ? Où est la backpressure ?

**Critères de réussite** : pas de blocage du runtime, mémoire bornée, timeouts effectifs, arrêt propre, métriques cohérentes, tests couvrant les cas limites.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Serveur qui gèle sous charge | Opération bloquante dans une tâche async | `spawn_blocking`, canaux, éviter `std::thread::sleep`, calculs longs |
| Mémoire qui explose | Connexions/files/buffers non bornés, lignes infinies | `Semaphore`, canaux bornés, limite de taille |
| Timeout qui n'annule pas l'opération | Opération non annulable ou spawnée séparément | Rendre l'opération annulable, utiliser un canal de résultat, gérer les ressources |
| `select!` laisse des messages perdus | Futur annulé après progrès | Éviter `select!` sur des reads partiels non annulables, utiliser des canaux/états |
| Tâche paniquée silencieuse | `JoinHandle` ignoré | Superviser, journaliser, compter les `JoinError` |
| Arrêt qui laisse des connexions | Aucun signal ni attente | `CancellationToken`, fermeture listener, drain avec timeout |

## 4.5 Vérifiez votre compréhension

1. Pourquoi un `async fn` sans `.await` ne s'exécute-t-il pas ?
2. Pourquoi une opération bloquante dans une tâche Tokio peut-elle bloquer tout le runtime ?
3. Comment fonctionne l'annulation d'un futur en Rust, et quels pièges cela crée-t-il ?
4. Pourquoi préférer un canal borné pour un serveur ?
5. Quand utiliser `tokio::sync::Mutex` plutôt que `std::sync::Mutex` ?

**Éléments de réponse**

1. Parce qu'un `async fn` retourne un `Future` paresseux : il ne fait rien tant qu'un runtime ne le poll pas ; sans `.await` ou `spawn`, le futur est simplement droppé sans exécution.
2. Parce que le runtime exécute de nombreuses tâches sur un pool limité de threads ; une opération bloquante (sleep, I/O bloquante, calcul long) occupe un thread worker et empêche les autres tâches de progresser. Il faut `spawn_blocking` ou un pool dédié.
3. L'annulation est le drop du futur : le runtime cesse de le poller et Drop libère les ressources ; pièges : opérations partielles (écritures, transactions) laissées dans un état intermédiaire, ressources non libérées si mal gérées, futurs non annulables ou partagés, `select!` qui annule des branches déjà avancées.
4. Parce qu'il applique la backpressure : le producteur attend quand la file est pleine, ce qui borne la mémoire et régule le débit ; un canal non borné peut accumuler indéfiniment si le consommateur est plus lent.
5. Quand le verrou doit être tenu à travers un `.await` (par exemple pour protéger un état utilisé pendant une I/O asynchrone) ; sinon `std::sync::Mutex` est plus rapide et suffit, à condition de ne pas le tenir à travers un point d'attente async.

> **À retenir**
> - **Future = machine à états paresseuse ; le runtime poll et réveille via wakers.**
> - **Ne bloquez jamais le runtime** : `spawn_blocking`, timers Tokio, découpage CPU.
> - **Annulation = drop coopératif** : concevez des opérations annulables et testez les timeouts/`select!`.
> - **Backpressure et limites** (Semaphore, canaux bornés, taille de message, timeouts) sont obligatoires pour un serveur robuste.
