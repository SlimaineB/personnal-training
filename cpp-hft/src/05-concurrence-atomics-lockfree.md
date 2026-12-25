# Module 5 — Concurrence, atomics et lock-free

> **Objectifs**
>
> - Comprendre le modèle mémoire C++ et distinguer data race, atomicité et ordre mémoire.
> - Utiliser `std::atomic`, `memory_order_relaxed`, `acquire`/`release` et les fences à bon escient.
> - Écrire une file SPSC bornée sans verrou, sans allocation et sans fausse répartition.
> - Choisir entre mutex, spinlock, compteurs par cœur et passage de messages.
> - Tester et mesurer un composant concurrent avec TSAN et des charges réalistes.

**Durée** : 4 h · **Prérequis** : modules 2 et 4 · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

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

Dans un vrai protocole, le producteur écrit d'abord les données dans un buffer, puis publie un indicateur avec `release` ; le consommateur lit l'indicateur avec `acquire`, puis lit les données. `volatile` n'offre aucune garantie d'atomicité ni de synchronisation entre threads : ne l'utilisez jamais pour cela.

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

Agréger les compteurs par cœur ou par thread supprime la contention ; on peut lire une approximation cohérente pendant l'exécution et une somme exacte à l'arrêt. Attention à la sémantique métier : un compteur de risque ou de position ne tolère pas une approximation.

## 5.4 Affinité, polling et ordonnancement

Épingler un thread sur un cœur (`pthread_setaffinity_np`, `sched_setaffinity`, `taskset -c`) réduit les migrations et améliore la localité, mais isole mal si d'autres tâches, IRQ ou kthreads partagent le cœur. Pour un thread de polling réseau, choisissez un cœur dédié, désactivez les migrations et surveillez les interruptions. Un thread temps réel (`SCHED_FIFO`) mal utilisé peut affamer le système : limitez la priorité, prévoyez un watchdog et documentez la politique.

**Attente active** : `while (!ready)` consomme 100 % d'un cœur et empêche les C-states bas. Elle réduit la latence de réveil mais augmente la consommation et peut masquer un problème de disponibilité. Ajoutez une stratégie de repli (`pause`, `yield`, `sleep` court) selon la phase et mesurez la latence et l'usage CPU.

## 5.5 TP 5 — File SPSC sans verrou et test de stress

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
