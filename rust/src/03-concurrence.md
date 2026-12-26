# Module 3 — Concurrence : threads, canaux, verrous et atomiques

> **Objectifs**
>
> - Comprendre `Send` et `Sync`, les data races et pourquoi Rust les empêche en code sûr.
> - Choisir entre threads OS, scoped threads, Rayon, canaux, `Mutex`/`RwLock`, atomiques et passage de messages.
> - Concevoir des workers avec files bornées, backpressure, arrêt propre et gestion des paniques.
> - Mesurer la contention et éviter les pièges : deadlocks, contention de cache, faux partage, verrous tenus trop longtemps.
> - Réaliser le TP 3 : pool de workers avec file bornée et métriques.

**Durée** : 4 h · **Prérequis** : Modules 1-2 · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : savoir créer un thread, partager une donnée entre fonctions et écrire une boucle. Le module 1 (ownership) et le module 2 (traits, `Result`) sont utiles pour comprendre `Send`, `Sync` et les erreurs de panique.

Avant de lancer plusieurs threads, fixez ces mots :

- **Data race** : deux threads accèdent à la même donnée, au moins un écrit, sans synchronisation. Rust l'interdit en code sûr.
- **Race condition** : le résultat dépend de l'ordre d'exécution, même avec des accès protégés. Rust ne l'interdit pas : c'est un problème de conception.
- **`Send` / `Sync`** : `Send` autorise le transfert de propriété entre threads ; `Sync` autorise le partage de `&T` entre threads.
- **Scoped thread** : `thread::scope` garantit que les threads sont joints avant la fin de la portée, ce qui permet d'emprunter des données locales.
- **Canal / backpressure** : `mpsc` transfère des messages par propriété ; un canal **borné** (`sync_channel(n)`) bloque le producteur quand le buffer est plein et borne la mémoire.
- **`Mutex` / `RwLock`** : `Mutex` protège une donnée par un accès exclusif ; `RwLock` autorise plusieurs lecteurs ou un écrivain. Le garde (`MutexGuard`) déverrouille au `Drop`.
- **Empoisonnement (poisoning)** : après une panique sous verrou, `lock()` renvoie `Err(PoisonError)` car l'invariant protégé peut être incohérent.
- **Atomique / `Ordering`** : opération indivisible sur un scalaire ; `Relaxed`, `Acquire`, `Release`, `AcqRel`, `SeqCst` contrôlent la visibilité des écritures entre threads.
- **Happens-before** : relation qui garantit qu'une écriture est visible avant une lecture ; un couple `Release` → `Acquire` crée cette relation.
- **Faux partage (false sharing)** : deux variables indépendantes dans la même ligne de cache sont modifiées par deux cœurs, ce qui provoque des invalidations coûteuses.
- **Deadlock** : threads bloqués en attente circulaire de verrous ou de ressources.

**Analogie** : un canal est un **convoyeur de colis** avec une capacité limitée ; quand la chaîne est pleine, le convoyeur ralentit (backpressure) au lieu d'empiler les colis jusqu'au plafond. Un `Mutex` est une **salle de réunion à clé unique** : une seule personne entre, et si elle trébuche (panique) en laissant un désordre, la clé suivante est marquée « à vérifier » (empoisonnement). Une opération `Release`/`Acquire` est un avis « j'ai fini d'écrire, tu peux lire » affiché après le dépôt des données, pas avant.

```text
producteur(s) ──send──▶ [ file bornée N ] ──recv──▶ consommateur(s)
                              │ pleine
                              ▼
                         blocage / rejet : backpressure

sans verrou :  données stables ──Release──▶ drapeau ──Acquire──▶ lecture sûre
avec verrou :  lock() ──▶ section critique courte ──Drop──▶ unlock()
```

La concurrence en Rust repose sur une distinction entre **data race** (deux threads accèdent à la même donnée dont au moins un écrit, sans synchronisation) et **race condition** (le résultat dépend de l'ordre d'exécution, même avec des accès protégés). Rust interdit les data races en code sûr grâce aux traits `Send` (transférable entre threads) et `Sync` (partageable par référence entre threads), mais il ne peut pas interdire toutes les races logiques : un `Mutex` protège l'accès, pas la cohérence métier de la séquence d'opérations.

Les outils correspondent à des modèles différents. Un **canal** transfère la propriété d'un message : il évite de partager un état mutable et rend le flux explicite. Un **Mutex** protège une section critique et bloque les autres threads ; un **RwLock** autorise plusieurs lecteurs ou un seul écrivain ; les **atomics** permettent des opérations sans verrou sur des types simples, avec des ordres mémoire (`Relaxed`, `Acquire`, `Release`, `SeqCst`) qui contrôlent la visibilité. Les verrous ne sont pas « lents » par nature : ce qui coûte, c'est la **contention**, les réveils et le temps passé sous verrou.

Les threads natifs, les threads scopés, Rayon et les runtimes asynchrones répondent à des besoins différents. Le module insiste sur la conception : préférer l'immutabilité et le passage de messages, découper par clé, éviter de tenir un verrou pendant une I/O ou un appel inconnu, mesurer le débit et la latence de queue. Une implémentation sans verrou n'est pas automatiquement plus rapide : elle est souvent plus complexe et doit être prouvée par des tests, Miri, sanitizers et benchmarks.

## 3.1 `Send`, `Sync` et le modèle de propriété

- **`Send`** : un type peut être transféré entre threads (propriété déplacée). La plupart des types possèdent leurs données sont `Send` ; `Rc<T>`, les raw pointers et certains handles ne le sont pas.
- **`Sync`** : un type peut être partagé par référence entre threads (`&T` est `Send`). `T` est `Sync` si `&T: Send`. `Mutex<T>` est `Sync` si `T: Send` ; `Cell`/`RefCell` ne sont pas `Sync`.
- `T: 'static` pour `thread::spawn` : le thread peut vivre plus longtemps que la fonction qui l'a créé, donc il ne doit pas emprunter de données locales. **`thread::scope`** (Rust 1.63+) permet d'emprunter des données locales en garantissant que les threads sont joints avant la fin de la portée.

Rust vérifie `Send`/`Sync` à la compilation pour le code sûr. Si vous implémentez `unsafe impl Send/Sync` (pour un wrapper FFI, un type avec `unsafe`), vous prenez la responsabilité de l'invariant : le type doit réellement être sûr à transférer/partager. Documentez et testez.

**Data races** : deux threads accèdent à la même donnée, au moins un écrit, sans synchronisation. Rust les interdit en code sûr grâce à l'aliasing et aux types de synchronisation ; les courses logiques (ordre des opérations, invariants applicatifs) restent possibles et nécessitent une conception (et des tests comme Loom pour les algorithmes concurrents).

`Send` et `Sync` sont des **auto-traits** : le compilateur les implémente pour une structure si tous ses champs les implémentent, ce qui propage la propriété aux génériques (`Vec<T>: Send` si `T: Send`, `Arc<T>: Send + Sync` si `T: Send + Sync`). Les pointeurs bruts `*const T`/`*mut T` ne sont ni `Send` ni `Sync` ; un wrapper peut rétablir la propriété avec `unsafe impl Send for MonHandle` à condition de démontrer que l'accès interne est synchronisé. `Arc<T>` est `Send` et `Sync` dès que `T` l'est grâce à son compteur atomique, tandis que `Rc<T>` reste volontairement hors de cette famille. `PhantomData<T>` déclare qu'une structure se comporte comme si elle contenait un `T` sans en stocker la valeur ; il ajuste `Send`, `Sync` et la variance, à choisir avec soin dans les abstractions FFI.

## 3.2 Threads et canaux

```rust
use std::sync::mpsc;
use std::thread;

let (tx, rx) = mpsc::channel();
for id in 0..4 {
    let tx = tx.clone();
    thread::spawn(move || {
        tx.send((id, "done")).unwrap();
    });
}
drop(tx);
for msg in rx { println!("{msg:?}"); }
```

**Lecture pas à pas du bloc.** `mpsc::channel()` crée un canal non borné et renvoie le producteur `tx` et le consommateur `rx`. Dans la boucle, `tx.clone()` crée un émetteur par thread ; chaque closure est `move`, donc elle possède son `tx` et le `id` copié. `drop(tx)` ferme l'émetteur original : quand le dernier clone est détruit par les threads, `for msg in rx` se termine au lieu d'attendre indéfiniment. Chaque message `(id, "done")` est déplacé dans le canal : le consommateur en devient propriétaire. Remplacez `channel()` par `sync_channel(2)` pour observer le producteur se bloquer dès que deux messages ne sont pas consommés.

`std::sync::mpsc` est multi-producteur, mono-consommateur ; `channel` est non borné (risque de croissance mémoire), `sync_channel(n)` est borné (backpressure : `send` bloque quand le buffer est plein). Depuis Rust 1.67, `mpsc` est basé sur `crossbeam-channel` (performances améliorées). Pour des besoins avancés (MPMC, `select!`, timers, channels sans allocation), `crossbeam-channel`, `flume` ou `tokio::sync::mpsc` sont courants. Le dimensionnement est simple : si un producteur émet 100 000 messages/s de 1 Kio et que le consommateur n'en traite que 20 000/s, une file non bornée absorbe 80 000 messages/s, soit 80 Mio/s, et épuise 1 Gio en une douzaine de secondes. Bornée à 1 000 messages, elle plafonne à environ 1 Mio et le producteur est ralenti ou reçoit un refus (`try_send`). La backpressure n'accélère pas le consommateur : elle déplace la décision (ralentir, rejeter, alerter) dans le code applicatif plutôt que dans l'OOM killer.

**Scoped threads** :

```rust
let data = vec![1, 2, 3];
let sum: i32 = std::thread::scope(|s| {
    let handles: Vec<_> = data.chunks(2).map(|chunk| s.spawn(move || chunk.iter().sum::<i32>())).collect();
    handles.into_iter().map(|h| h.join().unwrap()).sum()
});
```

**Lecture pas à pas du bloc.** `thread::scope` emprunte la pile locale : `data` n'a pas besoin d'être `'static` ni `Arc`. `data.chunks(2)` produit des vues `&[i32]` ; chaque closure `move` déplace la slice (deux mots) dans le thread, pas le vecteur. Les `handles` sont joints explicitement pour récupérer les sommes ; même sans `join`, `scope` refuserait de sortir avant la fin des threads et propagerait une panique non gérée. Le `unwrap()` sur `join()` est acceptable ici pour l'exemple, mais dans un serveur il faut convertir la panique en erreur supervisée.

Les handles renvoyés par `scope` sont joints automatiquement à la fin de la portée (ou vous pouvez `join` explicitement pour récupérer les résultats/erreurs). Une panique dans un thread enfant est propagée par `join` (`Err`), mais ne tue pas les autres threads ; dans un serveur, gérez les paniques par tâche et prévoyez un redémarrage ou une supervision.

**Rayon** : parallélisme de données avec `par_iter`, `par_sort`, `reduce`, `ParallelIterator` ; utilise un pool de threads global (configurable) et vole du travail (*work stealing*). Excellent pour les traitements CPU-bound sur des collections, mais attention aux allocations, à la granularité, aux I/O bloquantes (à éviter dans le pool Rayon) et à la réentrance. Pour des tâches bloquantes (I/O, accès disque), utilisez un pool dédié ou async.

**Choix** : threads OS + canaux pour un contrôle fin et des charges CPU ; Rayon pour le parallélisme de données ; Tokio/async pour les I/O massives ; threads dédiés pour les tâches bloquantes. Ne mélangez pas async et calculs longs sans `spawn_blocking` / pool dédié.

## 3.3 Verrous, atomiques et contention

**`Mutex<T>`** : protège les données (pas seulement le code) ; `lock()` retourne un `MutexGuard` qui déverrouille au drop. Les verrous empoisonnés (poisoning) après panique : `lock()` retourne `Err(PoisonError)` ; décidez si vous récupérez (`into_inner`) ou propagez. **`RwLock<T>`** : plusieurs lecteurs ou un écrivain ; utile si lectures dominantes et longues, mais coûteux si contention ; les implémentations peuvent préférer les écrivains ou les lecteurs (famine possible). Sur Linux, `parking_lot` est souvent plus rapide et plus compact que `std` ; mesurez.

**Atomiques** : `AtomicBool`, `AtomicUsize`, `AtomicU64`, `AtomicPtr`, etc., avec `Ordering` (`Relaxed`, `Acquire`, `Release`, `AcqRel`, `SeqCst`). Un compteur global très sollicité crée de la contention de cache : préférez des compteurs par thread/shard, agrégés périodiquement. Pour un anneau SPSC, voir le Module 8 du cours HFT : indices `head`/`tail` alignés, `release`/`acquire` aux bons endroits.

Les `Ordering` d'atomics ne sont pas interchangeables, et les choisir au hasard est une source de bugs subtils. `Relaxed` garantit seulement l'atomicité de l'accès (pas de déchirure), sans ordonner les autres accès mémoire ; il suffit pour un compteur de statistiques dont la valeur exacte importe peu, mais pas pour publier des données. `Release` sur une écriture garantit que les écritures précédentes du même thread sont visibles avant cette écriture ; `Acquire` sur une lecture garantit que les lectures/écritures suivantes voient les écritures publiées par un `Release` correspondant. C'est le schéma classique du producteur/consommateur : le producteur écrit les données, puis fait `store(true, Release)` sur un drapeau ; le consommateur fait `load(Acquire)` sur le drapeau et, s'il voit `true`, peut lire les données sans course. `SeqCst` ajoute un ordre total global et coûte plus cher ; il est parfois nécessaire pour un algorithme complexe, mais souvent remplaçable par `AcqRel` bien placé. Un `AtomicUsize` utilisé comme compteur global très sollicité crée de la contention de cache : chaque `fetch_add` invalide la ligne de cache chez les autres cœurs. Des compteurs par thread ou par shard, agrégés périodiquement, réduisent cette contention ; c'est un compromis entre exactitude instantanée et débit.

### 3.3.1 Ordres mémoire : un schéma de publication

Le schéma le plus utile à connaître est la **publication** d'une donnée par un producteur vers un consommateur. Le producteur écrit la donnée, puis publie un drapeau avec `Release` ; le consommateur lit le drapeau avec `Acquire` et, s'il le voit vrai, lit la donnée. Le `Release` empêche le compilateur et le CPU de remonter l'écriture du drapeau avant l'écriture de la donnée ; l'`Acquire` empêche de descendre la lecture de la donnée avant la lecture du drapeau. Le couple crée une relation *happens-before* : la donnée est garantie visible. Avec `Relaxed` des deux côtés, rien n'interdit au consommateur de voir le drapeau à `true` et une valeur encore ancienne ; sur x86 (modèle TSO) ce bug est rare et difficile à reproduire, sur ARM ou POWER il devient fréquent. Voici une version sans `unsafe` du schéma, où les deux valeurs sont des atomiques :

```rust
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::Arc;
use std::thread;

fn main() {
    let pret = Arc::new(AtomicBool::new(false));
    let valeur = Arc::new(AtomicU64::new(0));

    let p_prod = Arc::clone(&pret);
    let v_prod = Arc::clone(&valeur);
    let producteur = thread::spawn(move || {
        v_prod.store(42, Ordering::Relaxed);  // donnée avant la publication
        p_prod.store(true, Ordering::Release); // publie tout ce qui précède
    });

    let p_cons = Arc::clone(&pret);
    let v_cons = Arc::clone(&valeur);
    let consommateur = thread::spawn(move || {
        while !p_cons.load(Ordering::Acquire) {
            std::hint::spin_loop();
        }
        v_cons.load(Ordering::Relaxed) // voit nécessairement 42
    });

    producteur.join().unwrap();
    assert_eq!(consommateur.join().unwrap(), 42);
}
```

**Lecture pas à pas du bloc.** Les deux `Arc` sont clonés avant chaque `spawn` : le thread producteur et le thread consommateur possèdent chacun une part du compteur atomique, et le `Arc` original reste dans `main`. Le producteur écrit `42` avec `Relaxed` (l'atomicité suffit pour la valeur elle-même), puis publie le drapeau avec `Release`. Le consommateur tourne jusqu'à voir `true` avec `Acquire`, puis lit la valeur : le couple `Release`/`Acquire` garantit qu'il voit `42` et pas une valeur ancienne. `join()` attend les deux threads et propage une éventuelle panique ; le `assert_eq!` vérifie la propriété plutôt que de supposer que le test a « généralement » raison.

Ici `Relaxed` suffit pour la donnée : l'atomicité garantit l'absence de valeur déchirée, et `Release`/`Acquire` ordonne les deux variables. Remplacer `Release` par `Relaxed` peut passer des millions de fois puis échouer sous charge ou sur une autre architecture. `SeqCst` fonctionne aussi mais impose un ordre total plus coûteux (`XCHG`/`MFENCE` sur x86) ; il n'est nécessaire que si plusieurs variables atomiques doivent être observées dans le même ordre par tous les threads. Règle pratique : `Relaxed` pour les statistiques indépendantes, `Acquire`/`Release` pour la publication et les drapeaux, `AcqRel` pour les lectures-modifications-écritures (`swap`, `fetch_add`), `SeqCst` seulement après preuve.

> **Erreur de débutant** : mettre `SeqCst` partout « pour être sûr », ou au contraire `Relaxed` sur un drapeau de publication parce que « ça marche sur x86 ». Le premier choix masque la logique de synchronisation et paie un ordre global inutile ; le second produit un bug rare sur ARM ou sous charge. Écrivez dans un commentaire la relation happens-before visée, puis choisissez l'ordre le plus faible qui la garantit : `Relaxed` pour un compteur isolé, `Release`/`Acquire` pour publier une donnée, `AcqRel` pour un `fetch_*`.

### 3.3.2 Deadlock et diagnostic

Un deadlock par verrous croisés tient en quelques lignes : le thread A verrouille `m1` puis `m2`, le thread B `m2` puis `m1` ; les deux attendent indéfiniment sans erreur. La prévention est une **discipline d'ordre global** : dériver un rang pour chaque verrou et toujours les acquérir dans cet ordre, ou éviter de tenir deux verrous en calculant hors verrou puis en publiant le résultat par un canal. En test, `try_lock` transforme l'attente infinie en erreur détectable. En production, un processus figé se diagnostique avec `gdb -p <pid>` puis `thread apply all bt` (threads bloqués dans `pthread_mutex_lock` ou `futex`), `perf lock`/`perf trace` pour le graphe des verrous, ou `/proc/<pid>/task/*/stack`. Un CPU inactif et un débit nul sous charge sont le symptôme typique.

### 3.3.3 Faux partage et contention

Les lignes de cache font typiquement 64 octets. Si deux threads incrémentent deux `AtomicU64` adjacents, chaque écriture invalide la ligne chez l'autre cœur même si les variables sont indépendantes : c'est le **faux partage**. Un compteur global unique subit le même sort avec en plus la sérialisation du `lock xadd`. La parade est d'espacer les compteurs (`#[repr(align(64))]` sur un wrapper) et de les agréger périodiquement, ou de sharder par thread. Le gain dépend de la fréquence : quelques dizaines de nanosecondes par écriture sur huit cœurs peuvent représenter plusieurs pour cent du temps CPU si le compteur est mis à jour par requête, et rien s'il l'est par minute. Mesurez avec `perf stat`, `perf c2c` et un benchmark multi-thread avant de complexifier.

Les verrous ont un coût même sans contention : `Mutex` standard effectue un appel système ou une opération atomique pour verrouiller/déverrouiller, et le garde `MutexGuard` doit être relâché rapidement. Ne tenez jamais un verrou pendant une I/O, un appel réseau, un `sleep` ou un rappel inconnu ; cela transforme un verrou local en goulot d'étranglement et peut provoquer un deadlock si le rappel tente de reprendre le même verrou (les mutex standard ne sont pas réentrants). Préférez calculer hors verrou, puis mettre à jour une petite section critique ; ou passer par des messages/canaux pour éviter l'état partagé. Un `RwLock` n'est pas toujours plus rapide qu'un `Mutex` : avec beaucoup de lecteurs et peu d'écrivains, il peut aider, mais l'implémentation peut favoriser les écrivains et provoquer la famine des lecteurs (ou l'inverse selon la plateforme). Mesurez avec `perf lock` ou des benchmarks avant de remplacer un `Mutex` par un `RwLock` ou `parking_lot`. Enfin, après une panique dans un thread qui tenait un verrou, le mutex est « empoisonné » : `lock()` retourne une erreur, car l'invariant protégé peut être incohérent. Récupérer avec `into_inner()` n'est sûr que si vous savez que la structure reste valide ; sinon, propagez l'erreur ou terminez la tâche.

**Pièges** :

- **Deadlock** : ordre de verrouillage incohérent, verrou non réentrant (un `Mutex` std n'est pas réentrant), attente croisée. Établissez un ordre global, gardez les sections courtes, évitez d'appeler du code inconnu sous verrou, utilisez `try_lock` avec timeout/backoff dans les cas complexes.
- **Contention** : un verrou global tenu pour chaque message sérialise tout ; découpez par clé/shard ou passez par messages.
- **Trop de clones/allocations sous verrou** ; préférez calculer hors verrou.
- **`RwLock` write starvation** possible ; vérifiez la politique de votre implémentation.
- **Faux partage** : deux atomiques dans la même ligne de cache écrits par deux threads ; `#[repr(align(64))]` ou cache padding.
- **`SeqCst` partout** : coûteux et souvent inutile ; utilisez les ordres adaptés (Module 8 HFT).
- **Empoisonnement** : après une panique sous verrou, l'invariant peut être cassé ; ne récupérez pas aveuglément.

> **En production / DevOps** : dimensionnez d'abord la file et le nombre de workers, pas l'inverse. Un canal non borné entre un producteur réseau et un worker disque est une fuite mémoire programmée ; un canal borné transforme la surcharge en latence puis en refus contrôlé. Ne tenez jamais un verrou pendant un appel réseau ou une écriture disque : calculez hors verrou, puis publiez le résultat. En incident, un débit nul avec CPU faible oriente vers un deadlock ou une file pleine, pas vers un manque de CPU ; inspectez les stacks et `perf lock` avant d'ajouter des threads.

## 3.4 TP 3 — Pool de workers avec file bornée

**Objectif** : implémenter un pool de N workers qui consomment des tâches d'une file bornée, avec arrêt propre, gestion des erreurs et mesure de débit/contention.

**Lecture pas à pas du TP.** Commencez par le cas le plus simple : un `sync_channel(4)`, deux workers et dix tâches numérotées. Le producteur doit `drop(tx)` après la dernière tâche ; chaque worker boucle sur `rx.recv()` et s'arrête quand le canal est fermé. Vérifiez d'abord que le programme se termine sans `join` bloqué, puis remplacez la capacité par 1 et observez le producteur ralentir. Ensuite seulement ajoutez les métriques atomiques par worker et agrégez-les après `join` : vous devez pouvoir expliquer pourquoi un compteur global unique serait plus contentionné qu'un compteur par worker.

**Étape 1**. Définissez un type `Job` (par exemple une closure `Box<dyn FnOnce() + Send + 'static>` ou une énumération de tâches) et un pool avec `sync_channel` (ou `crossbeam`/`flume`) borné. Le producteur envoie des tâches ; les workers les exécutent. Prévoyez un message d'arrêt ou un mécanisme de fermeture (`drop(tx)` + `join`) ; évitez les boucles infinies qui empêchent le `join`.

**Étape 2**. Ajoutez les métriques : nombre de tâches traitées, temps d'attente dans la file, temps d'exécution, tâches en échec, taille courante de la file. Utilisez des `AtomicU64` par worker (ou par thread) et agrègez à la fin pour éviter la contention ; mesurez avec `perf stat`/`perf c2c` si disponible.

**Étape 3**. Provoquez la contention : comparez 1 verrou global autour de l'état partagé vs des shards par worker ; comparez un canal non borné vs borné avec un producteur rapide et des consommateurs lents (backpressure). Que se passe-t-il avec un canal non borné ? Comment le producteur est-il ralenti avec un canal borné ?

**Étape 4**. Testez les cas limites : file pleine, workers qui paniquent (récupérer l'erreur, ne pas bloquer le pool), arrêt pendant que des tâches sont en cours, producteur qui disparaît (`drop(tx)`), tâche très longue. Ajoutez un test de stress avec `loom` si vous écrivez un algorithme concurrent sans verrou (optionnel).

**Critères de réussite** : pas de deadlock, arrêt propre, backpressure effective, métriques cohérentes, et vous savez expliquer où se trouve la contention.

> **À savoir expliquer** : pourquoi `Rc` n'est pas `Send`, pourquoi un canal borné stabilise la mémoire mais pas la vitesse du consommateur, comment un deadlock se produit sans erreur du compilateur, et pourquoi un `AtomicUsize` global peut être plus lent que plusieurs compteurs locaux.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Programme bloqué au `join` | Worker en attente infinie, canal non fermé, tâche bloquante | Fermer les émetteurs, utiliser un signal d'arrêt, `join` avec timeout en test |
| Deadlock | Verrous pris dans un ordre différent, rappel sous verrou | Ordre global, éviter les rappels/IO sous verrou, `try_lock` |
| Débit qui n'augmente pas | Contention d'un verrou/compteur, faux partage, une seule file | Sharder, compteurs par thread, mesurer `perf c2c` |
| Panique dans un worker | `unwrap` sur une tâche, invariant violé | Gérer l'erreur par tâche, superviser, redémarrer proprement |
| `Rc`/`RefCell` non `Send` | Type non thread-safe utilisé entre threads | `Arc`/`Mutex`/canaux, ou rester sur un seul thread |

## 3.5 Vérifiez votre compréhension

1. Pourquoi `Rc<T>` n'est-il pas `Send`, et pourquoi `Arc<T>` l'est-il si `T: Send + Sync` ?
2. Quelle différence entre `thread::spawn` et `thread::scope` ?
3. Pourquoi un canal non borné peut-il être dangereux, et comment le borné applique-t-il la backpressure ?
4. Pourquoi un `AtomicUsize` global partagé peut-il être plus lent que plusieurs compteurs locaux ?
5. Pourquoi `Mutex` std peut-il être empoisonné, et que faire après une panique ?

**Éléments de réponse**

1. Parce que `Rc` utilise un compteur de références non atomique, ce qui provoquerait des data races entre threads :
    - `Arc` utilise des atomiques, et `T` doit être `Send + Sync` pour être partagé/sûr entre threads.

2. `spawn` exige `'static` car le thread peut survivre à la portée :
    - `scope` garantit que tous les threads sont joints avant la fin de la portée, permettant d'emprunter des données locales en toute sécurité.

3. Parce qu'un producteur plus rapide que les consommateurs fait croître la file jusqu'à épuiser la mémoire :
    - Un canal borné bloque (ou échoue selon l'API) quand il est plein, ce qui ralentit le producteur et stabilise la mémoire (backpressure).

4. Parce que tous les threads écrivent la même ligne de cache et le RMW atomique (lock xadd) sérialise et provoque des invalidations :
    - Des compteurs par thread/shard agrégés plus tard évitent cette contention.

5. Parce qu'une panique pendant qu'un thread détient le verrou laisse les données potentiellement incohérentes :
    - `lock()` renvoie alors `Err(PoisonError)`.
    - Décidez explicitement : propager l'erreur/redémarrer, ou récupérer les données après avoir vérifié/restauré l'invariant (pas de récupération aveugle).


> **À retenir**
> - **`Send`/`Sync` encodent la sûreté au type** ; les data races sont interdites en code sûr, mais les courses logiques restent votre responsabilité.
> - **Préférez la propriété, les canaux et les données immuables** ; verrous/atomiques pour ce qui doit être partagé.
> - **Borné = backpressure ; sharding = moins de contention ; sections critiques courtes = moins de blocages.**
> - **Testez les arrêts, les paniques et la charge**, pas seulement le cas nominal.
