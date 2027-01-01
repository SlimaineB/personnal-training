# Module 4 : Async, runtimes et I/O

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

L'asynchrone permet de faire attendre des milliers de tâches sans consacrer un thread à chacune. En Rust, cela repose sur une séparation nette : le langage fournit les `Future` et `async`/`.await`, mais un **runtime** (Tokio, async-std, smol) fournit l'exécuteur, le réacteur d'I/O et les timers. Comprendre cette frontière évite les blocages d'exécuteur et les serveurs qui s'effondrent sous la charge.

## 2. L'intuition

> **À retenir**
> - Un `Future` est une machine à états paresseuse : sans runtime et sans `poll`, rien ne se passe.
> - Ne bloquez jamais un worker async : `spawn_blocking`, timers et opérations non bloquantes.
> - Annulation = `drop` coopératif : rendez les effets de bord idempotents et testez les timeouts.
> - Bornez tout : messages, files, connexions, concurrence et échéances.

## 3. La construction mentale

![Carte du chapitre : Module 4 : Async, runtimes et I/O](assets/parcours/04-async.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Future, poll et waker**
- **Tokio : utilisation**
- **Annulation, timeouts et budgets**
- **Backpressure, limites et serveur robuste**
- **Pièges transversaux et TP**

## 4. Le mécanisme réel

### Future, poll et waker

**Définitions.** Un `Future` est une valeur **paresseuse** qui représente un calcul non terminé ; elle n'avance que lorsqu'on appelle `poll`. `poll` retourne `Poll::Ready(valeur)` quand c'est fini, ou `Poll::Pending` quand il faut attendre. Un **waker** est le mécanisme par lequel une ressource (socket, timer, canal) prévient le runtime qu'un futur en attente peut être repollé. Un **runtime** est l'exécuteur qui poll les tâches prêtes, fournit le réacteur d'I/O, les timers et un pool de threads bloquants. `async fn` est compilé en **machine à états** ; chaque `.await` est un point de suspension où la tâche rend la main. `Pin` garantit qu'un futur auto-référent ne bouge plus en mémoire ; `Unpin` indique qu'un type peut être déplacé sans casser ses références internes, ce qui est le cas de la plupart des types ordinaires.

**Analogie.** Un `Future` est une **recette en plusieurs étapes** posée sur un comptoir. Le runtime est le cuisinier qui lit une étape (`poll`) ; si un ingrédient manque (`Pending`), il pose un minuteur (le waker) et passe à une autre recette au lieu de rester planté devant le four. Un serveur qui appelle une fonction bloquante dans une tâche async est un cuisinier qui s'endort devant le four : tout le comptoir attend.

**Pourquoi `Pin`.** Un `async fn` peut contenir des références vers ses propres variables locales ; la machine à états est donc **auto-référente**. Si on la déplaçait après avoir pris ces références, celles-ci deviendraient invalides. `Pin<&mut T>` promet que la valeur ne bougera plus jusqu'à sa destruction. En pratique, on manipule rarement `Pin` directement : les macros `async` et les runtimes s'en chargent, sauf dans les cas avancés (futurs manuels, FFI).

**Taille et récursion.** La taille d'un futur est la somme de ses états et des valeurs vivantes à travers les `.await`. Une fonction `async` récursive doit passer par `Box::pin` pour donner une taille connue, sinon le compilateur signale un futur de taille infinie. Un futur énorme dans une boucle ou un `Vec` peut aussi coûter cher : découpez les grosses fonctions async en sous-fonctions.

**Pièges.** Créer un futur sans jamais `.await` ni le passer à `spawn` ne fait rien : c'est la paresse. Un `async fn` n'est pas un thread ; il ne consomme du temps CPU que lorsqu'il est pollé. Enfin, un futur ne doit pas être pollé après avoir renvoyé `Ready` (contrat de l'API), ce que les runtimes respectent.

### Tokio : utilisation

`#[tokio::main]` transforme une fonction `main` async en construction de runtime et exécution de la tâche principale. Les runtimes offrent plusieurs saveurs : mono-thread (`current_thread`) pour les tests ou les charges simples, multi-thread pour le parallélisme. Une **tâche** (`tokio::spawn`) est une unité indépendante confiée au runtime ; elle exige `Send + 'static` et retourne un `JoinHandle`, qu'il faut awaited (ou surveillé) pour récupérer le résultat et les paniques.

**Définitions.** `join!` attend plusieurs futurs sur la même tâche et renvoie tous leurs résultats ; `try_join!` s'arrête à la première erreur. `JoinSet` supervise un ensemble borné de tâches et récupère leurs résultats ou paniques au fur et à mesure ; c'est le bon outil quand le nombre de tâches grandit dynamiquement. `spawn_blocking` déporte une opération bloquante vers un pool de threads dédié. Les timers (`tokio::time::sleep`, `timeout`) sont des futurs et ne bloquent pas le worker.

**Analogie.** Le runtime est un **standard téléphonique** : les appels prêts sont traités par un opérateur ; un appel en attente est mis en attente avec un rappel (waker). `spawn_blocking` envoie les appels qui nécessitent un déplacement physique à une équipe dédiée, pour que les opérateurs du standard ne quittent pas leur poste.

**Règles d'or.** Ne bloquez jamais un worker async : pas de `std::fs` lourd, pas de `.wait()`, pas de boucle CPU de plusieurs centaines de millisecondes, pas de mutex `std` tenu à travers un `.await`. Utilisez les équivalents Tokio (`tokio::fs`, `tokio::net`), `spawn_blocking` pour le CPU ou les bibliothèques bloquantes, et un `tokio::sync::Mutex` si un verrou doit réellement être tenu pendant une suspension (garder un `std::sync::Mutex` à travers un `.await` est refusé par le compilateur car le garde n'est pas `Send`). Les limites de concurrence s'obtiennent avec un `Semaphore`.

**Exemple chiffré.** Un serveur à 1 000 requêtes/s où chaque requête fait un `sleep` de 50 ms ne nécessite qu'environ 50 requêtes simultanées en vol (`L = λ × W` = 1 000 × 0,05). Un seul worker peut suffire si le travail est surtout de l'attente ; en revanche, 50 ms de calcul CPU par requête imposeraient 50 cœurs ou une réduction du débit. Le dimensionnement se fait avec Little, pas au hasard.

**Pièges.** `tokio::spawn` sur une tâche qui panique ne fait pas tomber le runtime, mais l'erreur n'apparaît que si le `JoinHandle` est inspecté ; les tâches détachées peuvent donc échouer en silence. `select!` sans `biased` choisit de façon aléatoire parmi les branches prêtes, ce qui est souvent souhaitable pour l'équité, mais pas pour la reproductibilité. Évitez d'abriter un `RefCell` ou un `Rc` dans une tâche multidimensionnelle : préférez `Arc` et les types `Send`.

### Annulation, timeouts et budgets

En Rust, annuler un futur revient à le **drop** : `tokio::time::timeout`, `select!` ou l'abandon d'un `JoinHandle` détruisent le futur et libèrent ses ressources par `Drop`. C'est une **annulation coopérative** : le code n'est pas interrompu à n'importe quelle instruction, il est simplement abandonné à un point de suspension, ce qui laisse les opérations partielles possibles. Toute action non atomique (écriture réseau, commit, incrément) doit donc être **idempotente** ou nettoyée.

**Analogie.** Annuler, c'est retirer une commande du comptoir : si le cuisinier a déjà commencé à couper les légumes, il faut soit jeter proprement, soit pouvoir reprendre la recette. Un timeout n'est pas une garantie que l'opération distante s'est arrêtée ; le serveur d'en face peut avoir traité la requête. Les API de paiement le savent bien : une requête annulée côté client peut avoir réussi côté serveur, d'où les clés d'idempotence.

**Budgets.** Un **budget de temps** est une échéance globale propagée à travers les appels : au lieu d'un timeout de 30 s par étape (qui laisse 3 minutes à une requête), on fixe une échéance de bout en bout (par exemple 1 s) et chaque étape reçoit le temps restant. Tokio fournit `timeout`, `timeout_at` ; on peut aussi calculer `Instant::now() + Duration`. Un budget court protège les ressources et la latence, mais un budget trop court transforme des charges normales en erreurs : mesurez la distribution des latences (p50, p95, p99), pas seulement la moyenne.

**Timeout et `select!`.** `select!` attend le premier des futurs ; pensez à l'équité et à l'annulation : les branches non retenues sont droppées. Si une branche a des effets de bord, assurez-vous qu'ils sont sans conséquence. Un `JoinHandle` abandonné continue de tourner (la tâche n'est pas annulée par le drop du handle, sauf si `abort()` est appelé) ; c'est une source classique de travail « fantôme ».

**Pièges.** Ne mettez pas un timeout uniquement côté client en espérant limiter le serveur : le serveur doit aussi borner ses traitements. Ne confondez pas annulation et rollback ; si une transaction doit être annulée, gérez-le explicitement (garde scopée, compensation, journal). Testez les chemins d'annulation : un test qui ne vérifie que le succès ne verra jamais les états partiels.

### Backpressure, limites et serveur robuste

Un serveur robuste se fixe des bornes à chaque étage : taille de message, nombre de connexions, requêtes en vol, taille de file, durée de traitement. Ces limites transforment une surcharge incontrôlée en refus explicite ou en ralentissement, ce qui est préférable à un épuisement mémoire. Les canaux bornés appliquent la backpressure en amont ; un `Semaphore` limite la concurrence des opérations coûteuses ; un `timeout` borne l'attente ; le **load shedding** rejette tôt quand le système est saturé (par exemple HTTP 503 avec `Retry-After`).

**Analogie.** La salle d'embarquement d'un aéroport a un nombre de places limité : au-delà, on fait attendre en amont ou on refuse, plutôt que d'empiler les passagers sur la piste. Un serveur qui accepte tout sans limite est un aéroport qui laisse entrer tout le monde jusqu'à l'effondrement des portiques.

**Framing TCP.** TCP est un **flux d'octets**, pas une suite de messages : une lecture peut renvoyer un morceau de ligne, deux lignes ou un octet. Le **framing** définit la frontière (délimiteur `\n`, préfixe de longueur, en-tête fixe) et impose un tampon borné. Un serveur **line-based** lit dans un buffer de taille maximale (par exemple 64 Kio), cherche le délimiteur, refuse une ligne trop longue et traite chaque ligne complète. Les lectures partielles (`partial reads`) sont la norme, pas l'exception ; un `read` renvoyant 0 signifie la fin de flux.

**Checklist de robustesse.** Borner la taille des messages et des files ; borner le nombre de connexions et de tâches ; appliquer des timeouts d'inactivité et d'échéance globale ; gérer proprement la fermeture (fin de flux, `shutdown`, libération des tâches) ; journaliser sans secrets ; exposer des métriques peu cardinales (nombre de connexions, latence, files, erreurs par catégorie) ; prévoir un signal d'arrêt (SIGTERM) qui cesse d'accepter, draine les requêtes en cours avec un délai maximal, puis sort.

**Pièges.** Une `String` grandissant sans limite à chaque lecture est une bombe à retardement : une seule connexion peut consommer toute la mémoire. Un `Mutex` partagé entre toutes les connexions crée un point de sérialisation. Un `spawn` par connexion sans sémaphore explose sous une attaque de connexions. Enfin, un serveur qui tolère les erreurs de parsing mais ne journalise pas leur catégorie prive l'exploitation du signal nécessaire.

### Pièges transversaux et TP

Le TP type est un serveur TCP **line-based** avec limites : accepter une connexion, lire des lignes bornées, traiter (écho, calcul ou routage), écrire une réponse, gérer les erreurs et l'arrêt. Il combine le framing, les tokens, l'`async`, les canaux et les limites. Mesurez le nombre de requêtes en vol, la taille maximale d'un message et le comportement quand un client est lent (slowloris) ; un client qui n'envoie jamais la fin de ligne doit être coupé par un timeout.

**Définitions.** Le **slowloris** est une attaque qui ouvre des connexions et envoie très lentement pour épuiser les connexions ou la mémoire. Un **drain** est la phase d'arrêt pendant laquelle on refuse les nouvelles requêtes et on laisse finir les requêtes en cours dans un délai borné. Une **métrique** est une mesure agrégée dans le temps (compteur, jauge, histogramme) ; une **trace** suit une requête précise à travers les couches.

**Test.** Écrivez des tests d'intégration qui lancent le serveur sur un port éphémère, envoient une ligne géante, une ligne valide, un flux coupé en deux, une connexion oisive ; vérifiez les réponses et l'absence de panique. Utilisez un timeout dans les tests pour éviter qu'un test bloqué ne gèle la CI. Vérifiez que le serveur s'arrête proprement et libère le port.

## 5. L'application

**Objectifs du chapitre**

- Comprendre `Future`, le polling, les wakers, `async`/`await` et le rôle d'un runtime.
- Utiliser Tokio avec discernement : tâches, `spawn`, `select!`, timers, timeouts, annulation, `spawn_blocking`.
- Concevoir des serveurs réseau avec limites, backpressure, gestion de la concurrence et arrêt propre.
- Éviter les pièges : blocage du runtime, futures non pollés, cancellation non sûre, files non bornées, panics.
- Réaliser le TP 4 : un serveur TCP line-based avec limites, timeouts et instrumentation.

**Mise en pratique guidée**

- **4.4 TP 4 : Serveur TCP line-based avec limites** — implémenter un serveur TCP qui lit des lignes, répond, et reste robuste face aux clients lents, aux lignes trop longues et aux arrêts.

## 6. La vérification

1. Pourquoi un `async fn` sans `.await` ne s'exécute-t-il pas ?
2. Pourquoi une opération bloquante dans une tâche Tokio peut-elle bloquer tout le runtime ?
3. Comment fonctionne l'annulation d'un futur en Rust, et quels pièges cela crée-t-il ?
4. Pourquoi préférer un canal borné pour un serveur ?
5. Quand utiliser `tokio::sync::Mutex` plutôt que `std::sync::Mutex` ?

<details>
<summary>Réponses</summary>

1. Parce qu'un `async fn` retourne un `Future` paresseux : il ne fait rien tant qu'un runtime ne le poll pas :
    - Sans `.await` ou `spawn`, le futur est simplement droppé sans exécution.

2. Parce que le runtime exécute de nombreuses tâches sur un pool limité de threads :
    - Une opération bloquante (sleep, I/O bloquante, calcul long) occupe un thread worker et empêche les autres tâches de progresser.
    - Il faut `spawn_blocking` ou un pool dédié.

3. L'annulation est le drop du futur : le runtime cesse de le poller et Drop libère les ressources :
    - Pièges : opérations partielles (écritures, transactions) laissées dans un état intermédiaire, ressources non libérées si mal gérées, futurs non annulables ou partagés, `select!` qui annule des branches déjà avancées.

4. Parce qu'il applique la backpressure : le producteur attend quand la file est pleine, ce qui borne la mémoire et régule le débit :
    - Un canal non borné peut accumuler indéfiniment si le consommateur est plus lent.

5. Quand le verrou doit être tenu à travers un `.await` (par exemple pour protéger un état utilisé pendant une I/O asynchrone) :
    - Sinon `std::sync::Mutex` est plus rapide et suffit, à condition de ne pas le tenir à travers un point d'attente async.


> **À retenir**
> - **Future = machine à états paresseuse ; le runtime poll et réveille via wakers.**
> - **Ne bloquez jamais le runtime** : `spawn_blocking`, timers Tokio, découpage CPU.
> - **Annulation = drop coopératif** : concevez des opérations annulables et testez les timeouts/`select!`.
> - **Backpressure et limites** (Semaphore, canaux bornés, taille de message, timeouts) sont obligatoires pour un serveur robuste.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre `Future`, le polling, les wakers, `async`/`await` et le rôle d'un runtime.
> - Utiliser Tokio avec discernement : tâches, `spawn`, `select!`, timers, timeouts, annulation, `spawn_blocking`.
> - Concevoir des serveurs réseau avec limites, backpressure, gestion de la concurrence et arrêt propre.
> - Éviter les pièges : blocage du runtime, futures non pollés, cancellation non sûre, files non bornées, panics.
> - Réaliser le TP 4 : un serveur TCP line-based avec limites, timeouts et instrumentation.

**Durée** : 4 h · **Prérequis** : Modules 1-3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : comprendre les threads, `Send`/`Sync`, les canaux et `Result` (modules 2 et 3). Aucune expérience préalable de Tokio n'est nécessaire ; le module explique d'abord ce que fait `poll` avant de montrer `#[tokio::main]`.

Avant d'écrire `async fn`, fixez ces mots :

- **`Future`** : valeur paresseuse qui représente un calcul non terminé ; elle n'avance que lorsqu'on appelle `poll`.
- **`poll` / `Poll`** : méthode qui fait avancer un futur d'un cran et retourne `Poll::Ready(valeur)` ou `Poll::Pending`.
- **Waker** : mécanisme par lequel une ressource (socket, timer, canal) prévient le runtime qu'un futur en attente peut être repollé.
- **Runtime** : exécuteur qui poll les tâches prêtes, fournit le réacteur d'I/O, les timers et un pool de threads bloquants (`Tokio`, `async-std`, `smol`).
- **`async` / `.await`** : `async fn` compile en machine à états ; chaque `.await` est un point de suspension où le futur rend la main au runtime.
- **`Pin` / `Unpin`** : `Pin` garantit qu'un futur auto-référent ne bouge plus en mémoire ; la plupart des types ordinaires sont `Unpin`.
- **Tâche (`tokio::spawn`)** : unité indépendante confiée au runtime, qui exige `Send + 'static` et retourne un `JoinHandle`.
- **`join!` / `JoinSet`** : `join!` poll plusieurs futurs sur la même tâche ; `JoinSet` supervise un ensemble borné de tâches et récupère leurs erreurs ou paniques.
- **`spawn_blocking`** : déporte une opération bloquante vers un pool de threads dédié pour ne pas bloquer les workers async.
- **Annulation coopérative** : annuler un futur revient à le `drop` ; les ressources sont libérées par `Drop`, mais une opération partielle doit être rendue idempotente ou nettoyée.
- **Backpressure / budget** : canaux bornés, sémaphores et limites de concurrence bornent la mémoire ; une échéance globale borne la latence cumulée des appels.

**Analogie** : un `Future` est une **recette en plusieurs étapes** posée sur un comptoir. Le runtime est le cuisinier qui lit une étape (`poll`) ; si un ingrédient manque (`Pending`), il pose un minuteur (le waker) et passe à une autre recette au lieu de rester planté devant le four. `spawn_blocking` envoie les tâches qui bloquent vraiment (décongélation, appel à un fournisseur) à un second cuisinier, pour que le comptoir async continue de servir.

```text
main ──spawn──▶ tâche A : poll ──Pending──▶ waker enregistré
                   │                             │
                   └─▶ tâche B : poll ──Ready    │ événement I/O/timer
                                                 ▼
              runtime ◀── réveil ───────────────┘
                 │
                 └─▶ repoll tâche A ──▶ Ready(résultat)
```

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

**Lecture pas à pas du trait.** `type Output` est le type de la valeur produite quand le calcul se termine. `poll` prend `Pin<&mut Self>` car un futur peut contenir des références vers ses propres champs : il ne doit pas être déplacé après le premier appel. `cx` porte le `Waker` que le futur doit conserver s'il retourne `Pending`, afin qu'une I/O ou un timer puisse le réveiller. Un appel à `poll` ne bloque jamais : il retourne soit une valeur prête, soit la main avec l'engagement « préviens-moi quand ça pourra avancer ». C'est ce contrat qui permet à un seul thread de gérer des milliers de connexions.

`Poll::Pending` signifie « pas prêt, réveille-moi quand ça peut avancer » ; le **waker** stocké dans `Context` permet au futur de notifier le runtime. `async fn` compile en une machine à états qui implémente `Future` ; chaque `.await` suspend le futur jusqu'à ce que le futur interne soit prêt. **Rien ne se passe tant que le futur n'est pas pollé** : un `async fn` appelé sans `.await` ou sans être confié à un runtime ne s'exécute pas (le compilateur émet un avertissement `unused_must_use`).

**Runtime** : fournit l'exécuteur (poll les tâches prêtes), le réacteur d'I/O (epoll/kqueue/IOCP), les timers et un pool de threads bloquants. Tokio, async-std, smol, Monoio, Glommio (thread-per-core) sont des runtimes ; leurs futures sont compatibles au niveau du trait, mais les I/O et timers dépendent du runtime. `#[tokio::main]` crée un runtime multi-thread par défaut ; `current_thread` exécute tout sur un thread (utile pour certaines charges, tests, `spawn_local`).

**Pourquoi async** : gérer un grand nombre de connexions concurrentes avec peu de threads, sans bloquer par I/O. Ce n'est pas une baguette magique : le CPU-bound reste à paralléliser avec des threads/Rayon, et une opération bloquante dans une tâche async bloque un worker (et donc toutes les tâches qui y sont planifiées). Utilisez `spawn_blocking` (Tokio) pour les appels bloquants (fichiers, `std::sync` long, bibliothèques C) ou un pool dédié.

**Pinning** : un futur peut contenir des références à lui-même (générateurs), donc il doit rester à une adresse stable une fois pollé ; `Pin<Box<...>>` ou `Box::pin` pour les futurs dynamiques, `tokio::spawn` exige `Send + 'static`. En pratique, avec `async`/`await` et Tokio, vous utilisez rarement `Pin` directement, mais vous le rencontrez dans les API bas niveau (Module 6).

Pour comprendre le coût d'un `async fn`, il faut voir ce que le compilateur génère : une `struct` anonyme qui contient l'état courant (les variables locales vivantes au point de suspension) et une implémentation de `Future` dont `poll` avance la machine à états jusqu'au prochain `.await` non prêt. Chaque `.await` est un point de suspension : le futur retourne `Poll::Pending` et rend la main au runtime, qui pourra poller d'autres tâches sur le même thread. Il n'y a pas de pile dédiée par tâche comme pour un thread OS : les variables vivantes sont stockées dans le futur, qui est souvent alloué sur le tas par `tokio::spawn` ou `Box::pin`. Un futur très gros (beaucoup de variables locales, gros tableaux) produit une tâche coûteuse à déplacer et à stocker ; découper en fonctions `async` plus petites ou `Box::pin` les parties lourdes peut aider, mais la vraie réponse est de mesurer et d'éviter les buffers inutiles dans les fonctions `async`.

### 4.1.1 Taille d'un futur et récursion asynchrone

Le futur généré par un `async fn` est un `enum` implicite dont chaque variante correspond à un point de suspension `.await` et contient les variables locales encore vivantes à cet endroit. Sa taille est donc dominée par le **maximum** de la taille des variables vivantes sur tous les états, plus le discriminant, et non par la somme des variables de la fonction. Une fonction `async` qui déclare un `[u8; 64 * 1024]` avant un `.await` produit un futur d'au moins 64 Kio, même si ce buffer n'est plus utilisé après ; `tokio::spawn` réservera alors cette taille sur le tas pour chaque tâche. Écrire `let buf = Box::new([0u8; 64 * 1024]);` réduit le futur à la taille d'un pointeur et déplace le coût vers une allocation explicite, ce qui peut être préférable pour des milliers de connexions. À l'inverse, découper les variables dans des blocs ou des fonctions `async` plus petites permet au compilateur de ne garder que ce qui traverse réellement un `.await`. Mesurez `size_of_val(&future)` quand une tâche est créée en masse : c'est un indicateur direct de la mémoire par connexion.

La récursion `async` illustre une contrainte de taille : `async fn f(n: u64) { if n > 0 { f(n - 1).await; } }` ne compile pas (`recursion in an async fn requires boxing`), car le futur contiendrait un futur de même type, de taille infinie. Il faut une indirection (`Box::pin(f(n - 1)).await`) ou une boucle `while`. Le même phénomène explique pourquoi les futurs ne sont pas `Unpin` en général : ils peuvent contenir des références à leurs propres champs, et `Pin` garantit qu'ils ne bougeront plus une fois pollés. Reconnaître cette structure aide à comprendre les erreurs de taille, de `Pin` et la nécessité de `Box::pin` dans les API récursives ou les types effacés (`Pin<Box<dyn Future<Output = T> + Send>>`).

Le runtime n'est pas un détail interchangeable : Tokio fournit un réacteur I/O basé sur `epoll`/`kqueue`/IOCP, des timers, un pool de threads de travail et un pool `spawn_blocking`. Un `async fn` qui appelle `std::fs::read` ou `std::thread::sleep` bloque le thread de travail, pas seulement la tâche : les autres tâches assignées à ce thread attendent. `spawn_blocking` déplace l'opération vers un thread dédié et retourne un `JoinHandle` asynchrone ; utilisez-le pour les fichiers bloquants, les bibliothèques C synchrones, les calculs longs ou les verrous standard tenus longtemps. À l'inverse, `tokio::sync::Mutex` est conçu pour être tenu à travers un `.await`, mais il est plus coûteux qu'un `std::sync::Mutex` ; n'utilisez un mutex async que si vous devez réellement garder le verrou pendant une attente asynchrone. Pour un calcul CPU long, `spawn_blocking` ou un pool Rayon dédié est préférable à une boucle qui appelle `yield_now().await` : le `yield` laisse le runtime respirer mais ne rend pas le calcul parallèle.

> **Erreur de débutant** : appeler `std::thread::sleep`, `std::fs::read`, une requête HTTP bloquante ou un calcul de plusieurs centaines de millisecondes directement dans une `async fn`. Le runtime ne peut pas préempter ce code : tous les workers occupés restent bloqués et la latence des autres connexions explose. Utilisez `tokio::time::sleep`, les API Tokio pour l'I/O, `spawn_blocking` pour les bibliothèques synchrones et un pool CPU dédié pour les calculs longs. Vérifiez aussi qu'un futur n'est pas stocké sans être attendu : sans `.await` ni `spawn`, il ne s'exécute jamais.

L'annulation est un autre point de conception : quand un `timeout` ou un `select!` abandonne une branche, le futur est simplement `drop`. Les destructeurs s'exécutent, mais une opération partielle (écriture commencée, transaction ouverte, fichier créé) peut rester dans un état intermédiaire. Un `TcpStream::read` annulé peut avoir consommé une partie des données ; un `write_all` annulé peut avoir écrit un préfixe. Pour les opérations critiques, préférez une tâche détachée avec un canal de résultat, une transaction idempotente, ou un protocole qui permet de reprendre. Les paniques dans une tâche `tokio::spawn` sont capturées dans le `JoinHandle` ; si vous ne l'attendez jamais, la panique peut passer inaperçue ou être seulement journalisée. Pour un serveur, surveillez les tâches, utilisez `JoinSet` pour attendre et collecter les erreurs, et prévoyez un arrêt propre sur SIGTERM : arrêter d'accepter, laisser un délai aux requêtes en cours, puis quitter.

## 4.2 Tokio : utilisation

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

**Lecture pas à pas du serveur.** `#[tokio::main]` transforme `main` en fonction synchrone qui crée un runtime puis bloque sur le futur `async main`. `TcpListener::bind(...).await?` attend la liaison sans bloquer le thread ; l'opérateur `?` convertit une erreur d'I/O en retour propre. Dans la boucle, `accept().await` rend un `TcpStream` par client ; `tokio::spawn` déplace ce flux dans une tâche indépendante, qui exécute `handle`. Dans `handle`, `into_split()` sépare lecture et écriture pour permettre un `BufReader` sur la lecture ; `lines.next_line().await?` rend `None` à la fermeture du client et s'arrête. `timeout(...)` enveloppe `write_all` : si le client ne lit pas pendant deux secondes, le futur d'écriture est annulé et l'erreur est convertie en `TimedOut`. Ce code d'exemple n'a ni limite de lignes, ni sémaphore de connexions, ni arrêt propre : le TP 4 ajoute ces garde-fous.

**Points clés** :

- **`tokio::spawn`** : crée une tâche détachée ; une panique dans la tâche est récupérée par le `JoinHandle` (si vous l'attendez) ou journalisée par le runtime ; ne laissez pas des tâches errer sans supervision. Pour un serveur, chaque connexion = une tâche avec timeout et limites.
- **`timeout`** : enveloppe un futur et l'annule (drop) s'il dépasse la durée. **L'annulation en Rust est coopérative** : un futur annulé est simplement drop ; les ressources sont libérées par Drop, mais une opération en cours (écriture partielle, transaction) peut être laissée dans un état intermédiaire. Concevez vos opérations pour être annulables (idempotence, transactions, pas de ressources fuitées) ou utilisez `spawn` + canal pour les opérations critiques qui doivent se terminer.
- **`select!`** : attend le premier de plusieurs futurs ; les autres branches sont droppées (annulées), attention aux futurs non annulables ou qui ont déjà progressé (par exemple `read` partiel). Utilisez des garde-fous (`biased;`, conditions, canaux de résultat) et testez l'annulation.
- **Canaux** : `tokio::sync::mpsc` (multi-producteur, un consommateur), `oneshot` (un message), `broadcast` (plusieurs consommateurs), `watch` (dernière valeur). Les versions `tokio::sync` sont asynchrones ; `std::sync::mpsc` bloquerait le runtime. Préférez des canaux **bornés** (`channel(capacity)`) pour la backpressure ; un canal non borné peut faire croître la mémoire sans limite.
- **`spawn_blocking`** : pour les opérations bloquantes (fichiers, `std::sync::Mutex` long, appels FFI, calculs longs) ; Tokio les exécute dans un pool de threads dédié. Ne bloquez jamais le runtime avec `std::thread::sleep` (utilisez `tokio::time::sleep`) ou une boucle CPU longue (découpez avec `yield_now().await` ou déportez dans un pool CPU).
- **Mutex async** : `tokio::sync::Mutex` si vous devez tenir le verrou à travers un `.await` ; sinon `std::sync::Mutex` est plus rapide et suffit (ne le tenez pas à travers `.await`). Les verrous std ne sont pas conscients du runtime ; les tenir trop longtemps bloque le worker.
- **Arrêt propre** : `tokio::signal::ctrl_c()` ou signaux Unix, `CancellationToken` (Tokio util), arrêt du `TcpListener`, attente des tâches en cours avec un timeout, fermeture des canaux. Un serveur bien élevé répond à SIGTERM, finit les requêtes en cours et libère les ressources.

### 4.2.1 `join!`, `spawn` et concurrence structurée

`tokio::join!(a, b)` poll les deux futurs sur la **même tâche** et rend un tuple de résultats ; pas de nouveau worker, pas d'exigence `Send + 'static`, et l'annulation de la tâche annule les deux branches. C'est l'outil adapté à deux appels I/O indépendants : les latences se recouvrent (`max(t1, t2)` au lieu de `t1 + t2`). En revanche, si l'un des futurs calcule longtemps ou bloque, l'autre ne progresse pas puisqu'ils partagent le thread. `tokio::try_join!` s'arrête à la première erreur et annule les branches restantes, avec les précautions d'annulation de `select!`.

`tokio::spawn` crée une tâche indépendante qui peut s'exécuter sur n'importe quel worker ; elle exige `Send + 'static` car le runtime peut la déplacer et la conserver après le retour de la fonction qui l'a lancée. Une panique dans une tâche `spawn` ne tue pas le runtime : elle est stockée dans le `JoinHandle` (`Err(JoinError)`) et, si personne ne l'attend, elle est généralement journalisée puis oubliée. `JoinSet` permet de lancer un nombre borné de tâches, d'attendre la première terminée (`join_next().await`) et de récupérer les erreurs ou paniques au fil de l'eau ; c'est le bon outil pour un fan-out contrôlé (par exemple interroger 20 shards avec au plus 8 requêtes en vol). Pour un serveur, la règle est de toujours savoir qui attend et qui supervise chaque tâche : une tâche détachée sans `JoinSet`, sans canal de résultat ni journal d'erreur est invisible en exploitation.

Le dimensionnement se calcule avec le temps de séjour : si chaque requête occupe un worker pendant 200 ms et que le runtime a 8 threads, le débit maximal théorique est `8 / 0,2 = 40` requêtes/s. Déporter l'opération dans `spawn_blocking` la retire du pool async, mais le pool bloquant a lui aussi une limite (`max_blocking_threads`, 512 par défaut dans Tokio), au-delà de laquelle les appels attendent. Si 1 000 requêtes/s appellent une fonction C bloquante de 100 ms, il faut environ `1000 × 0,1 = 100` threads bloquants simultanés : `spawn_blocking` n'est pas une ressource infinie.

## 4.3 Backpressure, limites et robustesse

Un serveur async sans limites peut accepter des milliers de connexions, accumuler des buffers et consommer toute la mémoire. Limitez :

- **Connexions simultanées** : `Semaphore` (Tokio) avec un nombre de permits ; acceptez puis attendez un permit avant de traiter, ou fermez/différez.
- **Taille des messages/lignes** : un `BufReader::lines()` sans limite peut lire une ligne infinie ; utilisez `read_until` avec une limite ou un codec avec taille max (`LengthDelimitedCodec` avec `max_frame_len`).
- **Files** : canaux bornés, rejet ou ralentissement en amont, timeouts d'écriture/lecture.
- **Temps de traitement** : timeouts par requête, limites de concurrence par client, budget de CPU.
- **Tâches** : nombre borné de tâches ou `JoinSet` avec limites ; ne spawn pas une tâche par message sans contrôle.

### 4.3.1 Budgets de temps et propagation

Un timeout par appel ne borne pas la latence d'une requête : trois services avec un timeout de 500 ms et deux essais atteignent 3 s au pire. Il faut raisonner en **budget global** : une échéance (`tokio::time::Instant::now() + Duration::from_secs(2)`) est fixée à l'entrée, chaque appel reçoit la durée restante (`deadline.saturating_duration_since(Instant::now())`), et les appels suivants sont abandonnés dès qu'elle est dépassée. Cette propagation évite qu'un service en difficulté ne consomme tous les workers de ses appelants ; on la combine avec un contexte de requête portant l'échéance et un identifiant de corrélation. `tokio::time::timeout` retourne `Elapsed` et **drop** le futur en cours : il ne tue pas une opération déjà partie sur un autre thread, comme un `spawn_blocking` ou une écriture réseau partielle. Une écriture critique doit donc s'appuyer sur une tâche supervisée ou accepter et journaliser une exécution après expiration.

Pour des tests déterministes, `tokio::test` avec `start_paused = true` et `tokio::time::advance` fait avancer l'horloge virtuelle sans attendre : un timeout de 30 s se teste en quelques millisecondes, à condition d'utiliser les primitives Tokio et non `std::thread::sleep`. Comptez les timeouts séparément des erreurs applicatives : leur hausse précède souvent les erreurs 500 et signale une saturation de queue.

**Erreurs** : distinguez les erreurs d'I/O transitoires (réessayer) des erreurs de protocole (fermer la connexion) ; journalisez sans secrets ; ne paniquez pas sur une entrée réseau invalide. Pour les tâches, surveillez les `JoinError` (panique ou annulation) et comptez-les.

**Tests** : Tokio fournit `#[tokio::test]`, `tokio::time::pause`/`advance` pour les timers (avec `test-util`), et `tokio::io::duplex` pour simuler un flux. Testez l'annulation, les timeouts, les messages partiels, les clients lents (backpressure) et l'arrêt. Les tests d'intégration peuvent lancer le serveur sur un port éphémère et utiliser un client.

> **En production / DevOps** : un serveur async se juge sur trois courbes sous charge : mémoire par connexion, latence p99 et nombre de tâches en vol. Bornez toujours la taille d'une ligne/trame, le nombre de connexions et la profondeur des canaux ; sans cela, un client lent suffit à épuiser la RAM. À l'arrêt, passez la readiness à échec, cessez d'accepter, drainez les requêtes dans le budget puis quittez : un `SIGTERM` qui tue le processus au milieu d'une écriture laisse des états partiels.

## 4.4 TP 4 : Serveur TCP line-based avec limites

**Objectif** : implémenter un serveur TCP qui lit des lignes, répond, et reste robuste face aux clients lents, aux lignes trop longues et aux arrêts.

**Lecture pas à pas du TP.** Commencez par le cas nominal : un client envoie `ping\n`, le serveur répond `echo: ping\n` puis attend la ligne suivante. Ajoutez ensuite `read_until(b'\n')` avec un buffer plafonné à 4 Kio et vérifiez qu'une ligne de 1 Mio est rejetée sans que la RSS augmente durablement. Ajoutez un `Semaphore` avant de lancer la tâche de connexion : la 101e connexion doit attendre ou être refusée selon votre politique, pas créer une tâche de plus. Terminez par un test d'arrêt sous charge : le listener s'arrête, les requêtes en cours ont leur budget, puis le processus quitte avec un code propre.

**Étape 1**. Implémentez le serveur avec Tokio : `TcpListener`, une tâche par connexion, `BufReader` avec `read_until(b'\n')` limité à 4 Ko, réponse `echo`, timeout de lecture (par exemple 30 s d'inactivité) et d'écriture (2 s). Comptez les connexions actives avec un `AtomicUsize` ou un `Semaphore` de 100 permits ; refusez ou attendez au-delà.

**Étape 2**. Ajoutez des métriques : connexions acceptées/actives/terminées, lignes traitées, erreurs, timeouts, octets ; exposez-les via un endpoint simple ou un log périodique. Utilisez des compteurs par tâche ou agrégés avec peu de contention.

**Étape 3**. Testez la robustesse : client qui envoie une ligne de 1 Mo (doit être rejetée sans exploser la mémoire), client lent qui n'écrit plus (timeout), client qui se ferme brutalement, arrêt SIGTERM (arrêter d'accepter, attendre les connexions en cours avec un délai, sortir). Vérifiez avec `ss`, `perf`, `/proc/<pid>/status` (RSS stable) et un test de charge simple (par exemple un script ou `wrk`/`hey` adapté).

**Étape 4**. Comparez une version avec canal non borné (tâches qui poussent vers un writer) et une version à canal borné : que se passe-t-il avec un client très lent ? Où est la backpressure ?

**Critères de réussite** : pas de blocage du runtime, mémoire bornée, timeouts effectifs, arrêt propre, métriques cohérentes, tests couvrant les cas limites.

> **À savoir expliquer** : pourquoi un `async fn` non attendu ne s'exécute pas, pourquoi une opération bloquante gèle les autres tâches du même worker, comment `timeout` annule un futur, et pourquoi un canal non borné peut faire exploser la mémoire malgré l'asynchrone.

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

1. Parce qu'un `async fn` retourne un `Future` paresseux : il ne fait rien tant qu'un runtime ne le poll pas :
    - Sans `.await` ou `spawn`, le futur est simplement droppé sans exécution.

2. Parce que le runtime exécute de nombreuses tâches sur un pool limité de threads :
    - Une opération bloquante (sleep, I/O bloquante, calcul long) occupe un thread worker et empêche les autres tâches de progresser.
    - Il faut `spawn_blocking` ou un pool dédié.

3. L'annulation est le drop du futur : le runtime cesse de le poller et Drop libère les ressources :
    - Pièges : opérations partielles (écritures, transactions) laissées dans un état intermédiaire, ressources non libérées si mal gérées, futurs non annulables ou partagés, `select!` qui annule des branches déjà avancées.

4. Parce qu'il applique la backpressure : le producteur attend quand la file est pleine, ce qui borne la mémoire et régule le débit :
    - Un canal non borné peut accumuler indéfiniment si le consommateur est plus lent.

5. Quand le verrou doit être tenu à travers un `.await` (par exemple pour protéger un état utilisé pendant une I/O asynchrone) :
    - Sinon `std::sync::Mutex` est plus rapide et suffit, à condition de ne pas le tenir à travers un point d'attente async.


> **À retenir**
> - **Future = machine à états paresseuse ; le runtime poll et réveille via wakers.**
> - **Ne bloquez jamais le runtime** : `spawn_blocking`, timers Tokio, découpage CPU.
> - **Annulation = drop coopératif** : concevez des opérations annulables et testez les timeouts/`select!`.
> - **Backpressure et limites** (Semaphore, canaux bornés, taille de message, timeouts) sont obligatoires pour un serveur robuste.
<!-- DETAIL:FIN -->
