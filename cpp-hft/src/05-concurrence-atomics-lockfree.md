# Module 5 : Concurrence, atomics et lock-free

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le HFT privilégie les architectures **single-writer** : un thread possède le carnet, un autre la stratégie, un autre le risque ou l'exécution, et les échanges passent par des files bornées. Pour que cette organisation soit correcte, il faut comprendre le modèle mémoire C++, les ordres d'accès, et les pièges des files sans verrou. Ce chapitre donne le minimum solide pour écrire et tester un composant concurrent.

## 2. L'intuition

> **À retenir** : un état mutable a un seul écrivain ; les échanges passent par des files SPSC bornées, alignées et sans allocation, avec `release`/`acquire` autour des données. `relaxed` pour les statistiques, `seq_cst` en cas de doute, `volatile` jamais pour synchroniser. Testez avec TSan et mesurez la contention : un atomic partagé est un goulot d'étranglement déguisé.

## 3. La construction mentale

![Carte du chapitre : Module 5 : Concurrence, atomics et lock-free](assets/parcours/05-concurrence-atomics-lockfree.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Data race, atomicité et ordres mémoire**
- **File SPSC bornée sans allocation**
- **Mutex, spinlock et compteurs par cœur**
- **Affinité, polling, ordonnancement et test**

## 4. Le mécanisme réel

### Data race, atomicité et ordres mémoire

Une **data race** se produit quand deux threads accèdent à la même donnée, au moins l'un en écriture, sans synchronisation. En C++, ce n'est pas seulement « imprévisible » : c'est un comportement indéfini. Le compilateur et le CPU peuvent réordonner les accès, garder des valeurs en cache, déplacer des instructions. Le **modèle mémoire** C++ définit ce qui est permis et quelles relations de synchronisation garantissent la visibilité. Une opération `std::atomic<T>` est **atomique** : elle apparaît indivisible aux autres threads. Mais l'atomicité seule ne dit rien de l'ordre des autres variables.

Quatre ordres principaux se lisent comme des contrats :

| Ordre | Ce qui est garanti | Usage typique |
|---|---|---|
| `relaxed` | atomicité seule, aucun ordre autour | compteurs statistiques indépendants |
| `release` (écriture) | tout ce qui précède est publié avec la valeur | publier un buffer après l'avoir rempli |
| `acquire` (lecture) | tout ce qui a été publié avant la valeur lue est visible | lire le buffer après l'indicateur |
| `acq_rel` | `acquire` + `release` | opération lecture-modification-écriture |
| `seq_cst` | ordre total entre toutes les opérations `seq_cst` | cas douteux, protocoles complexes |

La relation **synchronizes-with** se noue quand une écriture `release` sur une variable atomique est lue par un `acquire` sur la même variable : tout ce que le producteur a écrit avant le `release` devient visible au consommateur après l'`acquire`. Le protocole type : le producteur remplit un buffer non atomique, puis publie un indice ou un drapeau avec `release` ; le consommateur lit l'indice avec `acquire`, puis lit le buffer. L'analogie : le `release` est le coup de tampon apposé sur un colis déjà emballé ; l'`acquire` est la vérification du tampon avant d'ouvrir le colis. Un compteur où personne ne dépend d'autres données peut utiliser `relaxed` et coûte moins cher ; `seq_cst`, valeur par défaut, simplifie le raisonnement mais ajoute des contraintes. `volatile` n'offre ni atomicité ni synchronisation entre threads : ne l'utilisez jamais pour cela.

```cpp
// Schéma, pas un programme complet :
// producteur : buffer.data = ...; flag.store(1, release);
// consommateur : if (flag.load(acquire) == 1) lire buffer.data;
```

Un exemple pédagogique avec deux threads montre la mécanique : un compteur atomique est incrémenté 100 000 fois pendant que le consommateur lit en boucle avec `acquire`. La dernière valeur affichée dépend de l'ordonnancement (souvent proche de 99 999), et ce n'est pas un bug : c'est une démonstration de publication, pas de déterminisme. Compilez avec `-fsanitize=thread` pour vérifier l'absence de course. Pour un drapeau qui protège un buffer non atomique, `release`/`acquire` est le minimum correct.

### File SPSC bornée sans allocation

Une file **SPSC** (*Single Producer, Single Consumer*) a exactement un producteur et un consommateur. C'est le composant d'échange idéal entre deux threads propriétaires d'états. Le schéma classique utilise deux indices **monotones** (qui ne reviennent jamais à zéro) : `head`, écrit uniquement par le producteur, et `tail`, écrit uniquement par le consommateur. La différence `head - tail` donne le nombre d'éléments sans ambiguïté entre plein et vide ; des indices modulo seraient égaux dans les deux cas. La capacité doit être une **puissance de deux** pour remplacer le modulo par un masque `& (Capacity - 1)`, beaucoup moins coûteux qu'une division ; un `static_assert` vérifie cette contrainte à la compilation.

Le protocole de `push` : le producteur lit son `head` en `relaxed` (il est seul à l'écrire), lit `tail` en `acquire` pour voir les places libérées, refuse si `head - tail == Capacity`, écrit la donnée dans `slots[head & mask]`, puis publie `head + 1` avec `release`. Le protocole de `pop` : le consommateur lit son `tail` en `relaxed`, lit `head` en `acquire` pour voir les publications, refuse si `tail == head`, copie `slots[tail & mask]` dans sa sortie, puis publie `tail + 1` avec `release` pour libérer le slot. L'ordre est essentiel : écrire la donnée **avant** le `release` de `head`, et lire `head` en `acquire` **avant** la donnée. Les indices `head` et `tail` sont sur des lignes de cache séparées (`alignas(64)`) pour éviter le false sharing.

```text
Capacité 1024 (masque 1023), producteur pousse 0..99999, consommateur somme :
100000 messages reçus, somme = 0 + 1 + ... + 99999 = 4 999 950 000
```

Le type stocké `T` doit être copiable ou déplaçable sans allocation pendant l'opération ; pour de gros messages, stockez des indices ou déplacez des poignées plutôt que de recopier 64 octets à chaque fois. Le fruit de `size()` lit les deux indices avec `acquire` et rend un instantané approximatif : utile pour un diagnostic, pas pour une décision métier. En production, ajoutez un **backoff** quand la file est pleine ou vide : `_mm_pause()` quelques tours, puis `std::this_thread::yield()`, selon le contexte et le CPU. Une boucle d'attente active sans pause consomme un cœur et peut affamer d'autres tâches. Enfin, étendre ce schéma à plusieurs producteurs ou consommateurs (MPMC) change radicalement la complexité : préférez des files par cœur ou une bibliothèque éprouvée plutôt qu'un anneau maison non testé.

### Mutex, spinlock et compteurs par cœur

Le **mutex** (`std::mutex`) reste excellent quand la section critique est rare, non déterministe ou de taille variable : il est lisible et correct. Il se prend via un verrou RAII (`std::lock_guard`, `std::unique_lock`), jamais par `lock()`/`unlock()` manuels. Sous contention, les threads se bloquent, le noyau intervient et la latence de queue augmente. Un **spinlock** (boucle d'attente sur un drapeau atomique) peut être pire qu'un mutex sur un système préemptif : si le détenteur est désordonné, les autres brûlent leur quantum à tourner. Ne l'utilisez que sur un système correctement isolé, avec mesure et backoff, et jamais pour protéger une section qui peut dormir ou bloquer.

Un compteur global atomique paraît simple mais devient un point de sérialisation si tous les cœurs l'incrémentent à haute fréquence : chaque `fetch_add` provoque un ping-pong de ligne de cache. La solution est le **compteur par cœur** ou par thread : un tableau de `N` compteurs alignés sur 64 octets, chacun incrémenté en `relaxed` par un seul thread. Avec 4 threads et 100 000 incréments chacun, le total final vaut exactement `400 000`, tandis que la version non alignée/partagée peut coûter plusieurs fois plus cher. La somme exacte est faite à l'arrêt ou par le thread propriétaire ; une lecture en cours de session est une approximation cohérente par compteur. Attention à la sémantique métier : un compteur de risque ou une position ne tolère pas une approximation ; ces grandeurs restent sur un thread propriétaire unique.

Le piège de capture dans une boucle de threads : `for (int t = 0; t < N; ++t) threads.emplace_back([&, t] { ... });`. Capturer `t` par copie (`[&, t]`) est crucial, car `t` change à chaque itération et le thread peut démarrer après l'itération suivante ; sans copie, plusieurs threads liraient la même valeur finale et écriraient dans le même compteur. De même, un `std::vector<std::thread>` doit être `reserve` ou ne pas être utilisé pendant que les threads le modifient. `std::jthread` et un `stop_token` simplifient l'arrêt coopératif.

### Affinité, polling, ordonnancement et test

Épingler un thread sur un cœur (`pthread_setaffinity_np`, `sched_setaffinity`, `taskset -c`) réduit les migrations et améliore la localité, mais n'isole pas des IRQ, des kthreads ou d'autres tâches qui partagent le cœur. Pour un thread de polling réseau, choisissez un cœur dédié, surveillez les interruptions et la fréquence. Un thread temps réel (`SCHED_FIFO`) mal utilisé peut affamer le système : limitez la priorité, prévoyez un watchdog et documentez la politique. L'**attente active** (`while (!ready)`) réduit la latence de réveil mais consomme 100 % d'un cœur, empêche les états C bas et masque parfois un problème de disponibilité ; ajoutez un repli (`pause`, `yield`, sommeil court) selon la phase et mesurez latence et usage CPU.

Pour tester un composant concurrent, la démarche est toujours la même : un test mono-thread vérifie la logique (remplissage complet, refus du push suivant, vidage, ordre FIFO) ; un test producteur/consommateur pousse 10 millions de messages et vérifie somme, ordre et absence de perte ; on mesure la latence par message (p50, p99, maximum) avec `steady_clock` ; on compare à une variante protégée par mutex ; on compile avec `-fsanitize=thread` et on exécute les tests ; enfin on fait varier la capacité (64, 1024, 65536) et le backoff pour comprendre l'effet sur la latence et les rejets. Les critères de réussite : TSan propre, aucun message perdu, ordre conservé, mesures sur plusieurs runs et explication honnête des limites (backoff, préemption, topologie).

TSan détecte les data races et les synchronisations incorrectes, mais il ne prouve pas la correction d'un protocole mémoire : une exécution sans alerte ne couvre pas tous les entrelacements. Complétez par des tests de stress (producteur et consommateur à des vitesses variables, pauses aléatoires), des tests de remplissage/vidage aux bornes et une revue du protocole `release`/`acquire`. TSan ne signale pas non plus le false sharing ni les performances : c'est le rôle de `perf c2c` et des mesures de latence. Enfin, TSan et ASan ne se combinent pas dans un même binaire et ralentissent l'exécution ; gardez des configurations séparées et des tests dédiés.

## 5. L'application

**Objectifs du chapitre**

- Comprendre le modèle mémoire C++ et distinguer data race, atomicité et ordre mémoire.
- Utiliser `std::atomic`, `memory_order_relaxed`, `acquire`/`release` et les fences à bon escient.
- Écrire une file SPSC bornée sans verrou, sans allocation et sans fausse répartition.
- Choisir entre mutex, spinlock, compteurs par cœur et passage de messages.
- Tester et mesurer un composant concurrent avec TSAN et des charges réalistes.

**Mise en pratique guidée**

- **5.5 TP 5 : File SPSC sans verrou et test de stress** — implémenter et tester le ring buffer SPSC du module, puis le comparer à une version protégée par mutex.

## 6. La vérification

1. Pourquoi `volatile` n'est-il pas un mécanisme de synchronisation C++ ?
2. Pourquoi `relaxed` suffit-il pour `head`/`tail` dans le SPSC du module ? Est-ce suffisant pour les données du message ?
3. Quelle relation garantit qu'un consommateur voit les données écrites avant un `release` ?
4. Pourquoi un `fetch_add` partagé entre cœurs ralentit-il quand on augmente le nombre de threads ?
5. Quand un mutex est-il préférable à un spinlock ?

<details>
<summary>Réponses</summary>

1. `volatile` empêche certaines optimisations d'accès mais ne garantit ni atomicité ni ordre entre threads ; il ne crée pas de relation *synchronizes-with*.
2. Les indices atomiques garantissent l'unicité des slots, mais les données écrites dans le slot doivent être publiées par le `release` de `head` et lues après l'`acquire` de `head` (ou par une synchronisation équivalente). Sans cela, le consommateur peut lire des données obsolètes ou une data race.
3. La relation `release`/`acquire` (ou `seq_cst`) : l'écriture `release` de l'indicateur synchronise avec la lecture `acquire` de cet indicateur, rendant visibles les écritures précédentes.
4. Chaque incrément exclusif invalide la ligne chez les autres cœurs, forçant des transferts de cache et une sérialisation de la ligne.
5. Quand la section critique peut être longue, bloquer, ou quand le nombre de threads dépasse le nombre de cœurs disponibles ; le mutex évite de brûler du CPU et laisse l'ordonnanceur travailler.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre le modèle mémoire C++ et distinguer data race, atomicité et ordre mémoire.
> - Utiliser `std::atomic`, `memory_order_relaxed`, `acquire`/`release` et les fences à bon escient.
> - Écrire une file SPSC bornée sans verrou, sans allocation et sans fausse répartition.
> - Choisir entre mutex, spinlock, compteurs par cœur et passage de messages.
> - Tester et mesurer un composant concurrent avec TSAN et des charges réalistes.

**Durée** : 4 h · **Prérequis** : modules 2 et 4 · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

**Prérequis et vocabulaire.** Il faut savoir lire `std::thread`, une capture de lambda et un `std::atomic` simple (ou avoir lu CPP.10), ainsi que les notions de cache et de ligne de 64 octets du module 4. Vocabulaire : *data race* (deux accès concurrents, dont au moins une écriture, non synchronisés), *atomicité* (une opération apparaît indivisible aux autres threads), *modèle mémoire* (règles qui définissent quelles réordonnancements et quelles observations sont légales), *ordre mémoire* (`relaxed`, `acquire`, `release`, `acq_rel`, `seq_cst`), *relation synchronizes-with* (le `release` d'un thread et l'`acquire` d'un autre qui lit la même variable), *SPSC* (*single producer, single consumer*), *lock-free* (au moins un thread progresse sans attendre un verrou), *polling/attente active* (boucle qui vérifie une condition sans dormir), *backoff* (pause ou `yield` pour réduire la contention), *fausse répartition* (deux atomics dans la même ligne de cache) et *TSan* (*ThreadSanitizer*). Le module 4 a montré le coût du partage de ligne ; ce module montre comment **publier** des données entre threads sans verrou.

En C++, deux threads qui accèdent à la même donnée, dont au moins un écrit, sans synchronisation, produisent une **data race** : le comportement est indéfini, pas seulement « imprévisible ». Le compilateur et le CPU peuvent réordonner les accès, mettre en cache des valeurs, déplacer des instructions. Le modèle mémoire C++ définit ce qu'un programme peut observer et quelles relations de synchronisation garantissent la visibilité.

Le HFT privilégie les architectures **single-writer** : un thread possède le carnet, un autre le risque, un autre l'exécution. Les échanges passent par des files bornées SPSC (*single producer, single consumer*) ou des anneaux de messages. Un SPSC bien conçu évite les verrous et les contentions : le producteur écrit à `tail`, le consommateur lit à `head`, et des opérations `release`/`acquire` publient/consomment les données. Il reste cependant possible de mal l'écrire : réutiliser un slot non consommé, oublier l'alignement, utiliser `relaxed` pour les données, ou faire des attentes actives qui monopolisent un cœur.

Le **mutex** reste excellent quand la section critique est rare, non déterministe ou de taille variable : il est lisible et correct. Un **spinlock** peut être pire qu'un mutex sous contention ou sur un système préemptif (le thread qui détient le verrou est désordonné pendant que les autres brûlent du CPU). Un **atomic** n'est pas magique : chaque `fetch_add` partagé peut créer un ping-pong de ligne de cache et un coût de plusieurs dizaines de cycles par thread.

## 5.1 Atomics et ordres mémoire

Les opérations `std::atomic<T>` sont atomiques et fournissent un ordre mémoire. `memory_order_relaxed` garantit l'atomicité mais aucune relation d'ordre avec les autres variables. `release` sur une écriture et `acquire` sur la lecture correspondante établissent une relation *synchronizes-with* : tout ce qui précède le `release` est visible après l'`acquire`.

```cpp
#include <atomic>
#include <cstdint>
#include <iostream>
#include <thread>

int main() {
    std::atomic<std::uint64_t> compteur{0};
    std::uint64_t local = 0;
    std::thread producteur([&] {
        for (int i = 0; i < 100000; ++i) {
            local = static_cast<std::uint64_t>(i);
            compteur.store(local, std::memory_order_release);
        }
    });
    std::thread consommateur([&] {
        std::uint64_t lu = 0;
        for (int i = 0; i < 100000; ++i) {
            lu = compteur.load(std::memory_order_acquire);
        }
        std::cout << "derniere valeur=" << lu << "\n";
    });
    producteur.join();
    consommateur.join();
    return 0;
}
```

**Lecture guidée.** `std::atomic<std::uint64_t> compteur{0};` est l'unique variable partagée : toutes ses lectures/écritures passent par des opérations atomiques. `std::uint64_t local = 0;` est une variable locale au thread principal, capturée par référence `[&]` dans les deux lambdas, mais **chaque lambda est exécutée par son propre thread** ; `local` n'est utilisé que par le producteur (il est en fait déclaré dans `main` mais non lu par le consommateur). Le producteur écrit `local = i` puis `compteur.store(local, std::memory_order_release)` : le `release` garantit que toute écriture antérieure (ici `local`, même si elle n'est pas lue ailleurs) est visible d'un thread qui ferait un `acquire` sur `compteur`. Le consommateur fait `lu = compteur.load(std::memory_order_acquire)` en boucle ; chaque `acquire` qui lit la valeur publiée par un `release` établit la relation *synchronizes-with*. Les deux threads sont joints avant la fin de `main`, sinon `std::terminate` ou une référence pendante. La dernière valeur affichée dépend de l'ordonnancement : elle sera comprise entre `0` et `99999` (souvent proche de `99999`), donc le résultat de ce programme n'est pas déterministe à la ligne près ; c'est normal pour cette démonstration. Compilez avec `-fsanitize=thread` pour vérifier l'absence de data race.

Dans un vrai protocole, le producteur écrit d'abord les données dans un buffer, puis publie un indicateur avec `release` ; le consommateur lit l'indicateur avec `acquire`, puis lit les données. `volatile` n'offre aucune garantie d'atomicité ni de synchronisation entre threads : ne l'utilisez jamais pour cela.

À retenir : `relaxed` dit « cette opération est atomique, mais je n'ordonne rien autour » ; `release` sur une écriture dit « tout ce que j'ai écrit avant est publié avec cette valeur » ; `acquire` sur une lecture dit « si je lis cette valeur, je vois tout ce qui a été publié avant son `release` » ; `acq_rel` combine les deux pour une opération lecture-modification-écriture comme `fetch_add` participe à une chaîne de publication. Pour un compteur statistique dont personne ne dépend pour lire d'autres données, `relaxed` suffit et coûte moins cher. Pour un drapeau qui protège un buffer non atomique, `release`/`acquire` est le minimum correct. `seq_cst` ajoute un ordre total entre toutes les opérations `seq_cst` ; c'est le défaut et le plus facile à raisonner, mais aussi le plus contraignant.

`std::memory_order_seq_cst` est le défaut et le plus fort ; il simplifie le raisonnement mais peut coûter plus cher. Utilisez `relaxed` pour des compteurs statistiques indépendants, `acquire`/`release` pour les publications de données, et `seq_cst` si vous n'êtes pas certain de la correction (puis mesurez et affinez).

## 5.2 SPSC ring buffer borné sans allocation

Le schéma classique avec indices monotones : `head` est écrit par le producteur, `tail` par le consommateur. Un message est disponible si `tail != head`. Le producteur écrit dans `slots[head & mask]`, puis publie `head` avec `release` ; le consommateur lit `head` avec `acquire`, lit le slot, puis publie `tail` avec `release`.

```cpp
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <iostream>
#include <thread>

template <typename T, std::size_t Capacity>
class SpscRing {
    static_assert((Capacity & (Capacity - 1)) == 0, "Capacity doit etre une puissance de 2");
public:
    bool push(const T& value) noexcept {
        const std::size_t head = head_.load(std::memory_order_relaxed);
        const std::size_t tail = tail_.load(std::memory_order_acquire);
        if (head - tail == Capacity) {
            return false;
        }
        slots_[head & (Capacity - 1)] = value;
        head_.store(head + 1, std::memory_order_release);
        return true;
    }

    bool pop(T& out) noexcept {
        const std::size_t tail = tail_.load(std::memory_order_relaxed);
        const std::size_t head = head_.load(std::memory_order_acquire);
        if (tail == head) {
            return false;
        }
        out = slots_[tail & (Capacity - 1)];
        tail_.store(tail + 1, std::memory_order_release);
        return true;
    }

    std::size_t size() const noexcept {
        return head_.load(std::memory_order_acquire) - tail_.load(std::memory_order_acquire);
    }

private:
    alignas(64) std::atomic<std::size_t> head_{0};
    alignas(64) std::atomic<std::size_t> tail_{0};
    alignas(64) T slots_[Capacity]{};
};

int main() {
    SpscRing<std::uint64_t, 1024> ring;
    std::thread producer([&] {
        for (std::uint64_t i = 0; i < 100000; ++i) {
            while (!ring.push(i)) {
                // attente active courte; en production, mesurer le backoff
            }
        }
    });
    std::uint64_t recu = 0;
    std::uint64_t somme = 0;
    std::thread consumer([&] {
        std::uint64_t value = 0;
        while (recu < 100000) {
            if (ring.pop(value)) {
                somme += value;
                ++recu;
            }
        }
    });
    producer.join();
    consumer.join();
    std::cout << "recus=" << recu << " somme=" << somme << "\n";
    return 0;
}
```

**Lecture guidée du SPSC.** `#include <cstddef>` fournit `std::size_t`, `#include <cstdint>` les entiers de largeur fixe, `<atomic>` les atomiques et `<thread>` les threads. `template <typename T, std::size_t Capacity> class SpscRing` est un anneau de capacité fixe : `Capacity` doit être une **puissance de deux** pour remplacer le modulo par un masque `& (Capacity - 1)` (beaucoup moins coûteux qu'une division). Le `static_assert((Capacity & (Capacity - 1)) == 0, ...)` vérifie cette contrainte à la compilation ; le message s'affiche si l'utilisateur instancie `SpscRing<int, 1000>`. Les index `head_` et `tail_` sont **monotones** (ils ne reviennent jamais à zéro) : `head_ - tail_` donne le nombre d'éléments sans ambiguïté entre plein et vide, contrairement à des indices modulo qui seraient égaux dans les deux cas. Chaque index a un seul écrivain : `head_` est écrit uniquement par le producteur (dans `push`), `tail_` uniquement par le consommateur (dans `pop`) ; c'est ce qui rend un simple `store`/`load` atomique suffisant et évite un `fetch_add` coûteux.

Dans `push(const T& value)`, le producteur lit d'abord son propre `head_` avec `relaxed` (personne d'autre ne l'écrit ; il connaît sa propre valeur), puis lit `tail_` avec `acquire` pour voir jusqu'où le consommateur a libéré des places. `if (head - tail == Capacity) return false;` refuse quand l'anneau est plein. `slots_[head & (Capacity - 1)] = value;` écrit la donnée dans le slot ; cette écriture **non atomique** est ensuite publiée par `head_.store(head + 1, release)`. L'ordre est essentiel : écrire la donnée **avant** le `release` de `head_` ; le `acquire` correspondant chez le consommateur garantit qu'il verra la donnée. Dans `pop(T& out)`, le consommateur lit son `tail_` avec `relaxed`, lit `head_` avec `acquire` pour voir les publications du producteur, vérifie `if (tail == head) return false;` (anneau vide), copie `slots_[tail & (Capacity - 1)]` dans `out`, puis publie `tail_.store(tail + 1, release)` pour que le producteur sache que le slot est libre et ne l'écrase pas pendant la lecture. `size()` lit les deux index avec `acquire` et rend une valeur approximative (instantané non atomique des deux) : utile pour un diagnostic, pas pour une décision métier.

Le slot `T` doit être copiable/assignable sans allocation ; `T` doit rester valide pendant la copie. Dans `main`, le producteur pousse `0..99999` et réessaie tant que l'anneau est plein ; le consommateur boucle jusqu'à `recu == 100000`, additionne les valeurs et `producer.join()`/`consumer.join()` ferment proprement. La capacité `1024` est largement inférieure au million de messages, donc le producteur et le consommateur se synchronisent en continu : le résultat est la somme `0 + 1 + ... + 99999 = 4 999 950 000`, affichée avec `recus=100000`. L'ordre FIFO est conservé par construction : le producteur incrémente `head` après chaque écriture, le consommateur ne lit qu'entre `tail` et `head`. Les membres `alignas(64) std::atomic<std::size_t> head_` et `tail_` sont sur des lignes différentes pour éviter la fausse répartition ; `slots_` est aussi aligné à 64 au début, mais chaque `T` n'est pas individuellement aligné sur une ligne, si `T` est un petit type et que producteur/consommateur travaillent sur des indices voisins, vérifiez le partage de ligne (pour un message de 64 octets ou plus, chaque slot occupe déjà une ligne).

**Résultat attendu** (le producteur et le consommateur se synchronisent : la somme et le nombre sont déterministes) :

```text
recus=100000 somme=4999950000
```

Ce ring buffer suppose que `T` est copiable/assignable et que la durée de vie des données est bornée. En production, évitez la copie de gros messages (stockez des indices ou déplacez des objets), ajoutez un backoff (`_mm_pause`/`std::this_thread::yield` selon le contexte), et mesurez la latence de bout en bout. Pour un MPMC, la complexité augmente fortement : préférez un seul producteur par cœur ou une bibliothèque éprouvée plutôt qu'un ring buffer « maison » non testé.

## 5.3 Mutex, spinlock et compteurs par cœur

Un `std::mutex` est souvent le bon choix pour une structure partagée rarement modifiée. Le coût apparaît sous contention : les threads se bloquent, le noyau intervient, la latence de queue augmente. Pour un compteur global, un `std::atomic::fetch_add` peut sembler simple mais devient un point de sérialisation si tous les cœurs l'utilisent à haute fréquence.

```cpp
#include <array>
#include <atomic>
#include <cstdint>
#include <iostream>
#include <thread>
#include <vector>

struct alignas(64) Compteur {
    std::atomic<std::uint64_t> valeur{0};
};

int main() {
    constexpr int threads = 4;
    std::array<Compteur, threads> compteurs{};
    std::vector<std::thread> pool;
    for (int t = 0; t < threads; ++t) {
        pool.emplace_back([&, t] {
            for (int i = 0; i < 100000; ++i) {
                compteurs[t].valeur.fetch_add(1, std::memory_order_relaxed);
            }
        });
    }
    for (auto& th : pool) th.join();
    std::uint64_t total = 0;
    for (const auto& c : compteurs) total += c.valeur.load(std::memory_order_relaxed);
    std::cout << "total=" << total << "\n";
    return 0;
}
```

**Lecture guidée.** `struct alignas(64) Compteur { std::atomic<std::uint64_t> valeur{0}; };` fait que chaque `Compteur` occupe une ligne de cache complète (64 octets) et commence à une adresse multiple de 64 : `std::array<Compteur, 4>` place donc chaque compteur sur sa propre ligne, sans partage entre cœurs. `constexpr int threads = 4;` fixe le nombre de threads ; `std::array<Compteur, threads> compteurs{};` les initialise tous à zéro. La boucle `for (int t = 0; t < threads; ++t)` crée un thread par compteur ; la capture `[&, t]` capture `compteurs` et `pool` **par référence** et `t` **par copie**. La copie de `t` est cruciale : `t` change à chaque itération et le thread peut démarrer après l'itération suivante ; sans copie, plusieurs threads pourraient lire la même valeur finale de `t` et écrire dans le même compteur. Chaque thread appelle `compteurs[t].valeur.fetch_add(1, relaxed)` 100 000 fois : aucune autre écriture ne touche ce compteur, le `relaxed` suffit et chaque compteur reste dans sa propre ligne. `pool.emplace_back(...)` construit l'objet `std::thread` directement dans le vecteur (le vecteur doit être capable de déplacer les threads ; il alloue au démarrage, hors hot path). `for (auto& th : pool) th.join();` attend tous les threads ; la somme finale `4 × 100000 = 400000` est exacte. Le programme affiche :

```text
total=400000
```

Agréger les compteurs par cœur ou par thread supprime la contention ; on peut lire une approximation cohérente pendant l'exécution et une somme exacte à l'arrêt. Attention à la sémantique métier : un compteur de risque ou de position ne tolère pas une approximation.

## 5.4 Affinité, polling et ordonnancement

Épingler un thread sur un cœur (`pthread_setaffinity_np`, `sched_setaffinity`, `taskset -c`) réduit les migrations et améliore la localité, mais isole mal si d'autres tâches, IRQ ou kthreads partagent le cœur. Pour un thread de polling réseau, choisissez un cœur dédié, désactivez les migrations et surveillez les interruptions. Un thread temps réel (`SCHED_FIFO`) mal utilisé peut affamer le système : limitez la priorité, prévoyez un watchdog et documentez la politique.

**Attente active** : `while (!ready)` consomme 100 % d'un cœur et empêche les C-states bas. Elle réduit la latence de réveil mais augmente la consommation et peut masquer un problème de disponibilité. Ajoutez une stratégie de repli (`pause`, `yield`, `sleep` court) selon la phase et mesurez la latence et l'usage CPU.

## 5.5 TP 5 : File SPSC sans verrou et test de stress

**Objectif** : implémenter et tester le ring buffer SPSC du module, puis le comparer à une version protégée par mutex.

1. Implémentez `SpscRing<T, N>` avec indices monotones, alignement, `release`/`acquire` et assertion de taille.
2. Ajoutez un test mono-thread : remplissage complet, refus du `push` suivant, vidage complet, ordre FIFO conservé.
3. Ajoutez un test producteur/consommateur : 10 millions de messages, vérification de la somme, de l'ordre et de l'absence de perte ; mesurez la latence par message (p50, p99, max) avec `steady_clock`.
4. Écrivez une variante protégée par `std::mutex` et comparez le débit et la latence sur deux cœurs physiques.
5. Compilez avec `-fsanitize=thread` et exécutez les tests ; corrigez tout accès non atomique aux index ou données partagées.
6. Faites varier la capacité (64, 1024, 65536) et le backoff ; expliquez l'effet sur la latence et sur les messages rejetés.

**Critères de réussite** : TSAN propre, aucun message perdu, ordre vérifié, mesure sur plusieurs runs, explication des limites (backoff, mémoire, cache, préemption).

## 5.6 Vérifiez votre compréhension

1. Pourquoi `volatile` n'est-il pas un mécanisme de synchronisation C++ ?
2. Pourquoi `relaxed` suffit-il pour `head`/`tail` dans le SPSC du module ? Est-ce suffisant pour les données du message ?
3. Quelle relation garantit qu'un consommateur voit les données écrites avant un `release` ?
4. Pourquoi un `fetch_add` partagé entre cœurs ralentit-il quand on augmente le nombre de threads ?
5. Quand un mutex est-il préférable à un spinlock ?

**Éléments de réponse**

1. `volatile` empêche certaines optimisations d'accès mais ne garantit ni atomicité ni ordre entre threads ; il ne crée pas de relation *synchronizes-with*.
2. Les indices atomiques garantissent l'unicité des slots, mais les données écrites dans le slot doivent être publiées par le `release` de `head` et lues après l'`acquire` de `head` (ou par une synchronisation équivalente). Sans cela, le consommateur peut lire des données obsolètes ou une data race.
3. La relation `release`/`acquire` (ou `seq_cst`) : l'écriture `release` de l'indicateur synchronise avec la lecture `acquire` de cet indicateur, rendant visibles les écritures précédentes.
4. Chaque incrément exclusif invalide la ligne chez les autres cœurs, forçant des transferts de cache et une sérialisation de la ligne.
5. Quand la section critique peut être longue, bloquer, ou quand le nombre de threads dépasse le nombre de cœurs disponibles ; le mutex évite de brûler du CPU et laisse l'ordonnanceur travailler.
<!-- DETAIL:FIN -->
