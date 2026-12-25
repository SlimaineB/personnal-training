# Module 8 — Cohérence, concurrence et communication inter-cœurs

> **Objectifs**
>
> - Relier le modèle mémoire C++/C et le matériel : `relaxed`, `acquire`, `release`, `seq_cst`, barrières et dépendances.
> - Choisir entre verrous, atomiques, files sans verrou et passage de messages selon le chemin critique.
> - Concevoir un anneau SPSC sans contention, calculer sa capacité, gérer les sauts de séquence, le warm-up et le retour à la ligne.
> - Comprendre les coûts de la communication inter-cœurs : partage de lignes, transferts de cache, latence et débit.
> - Éviter les pièges : faux partage, ABA, torn reads, réordonnancement, débordement, absence de progrès, mesures biaisées.
> - Réaliser des mesures fiables de l'échange de messages entre deux cœurs.

**Durée** : 4 h · **Prérequis** : Modules 3-6.

## 8.0 Comprendre les concepts

La **cohérence** est la règle qui garantit que tous les cœurs voient la même valeur pour une donnée partagée ; le **modèle mémoire** est le contrat qui dit dans quel ordre un thread peut observer les écritures des autres. Les deux ne sont pas la même chose : du matériel cohérent peut tout de même réordonner des accès du point de vue du programme, ce qui rend la synchronisation nécessaire. Les **atomics** et les ordres `Acquire`/`Release`/`SeqCst` servent à imposer les relations de visibilité dont le programme a besoin, sans payer une barrière globale inutile.

Le coût de la concurrence vient de la communication entre caches. Une ligne partagée en écriture doit être déplacée d'un cœur à l'autre ; deux variables indépendantes sur la même ligne créent du **false sharing**, et un compteur global incrémenté par tous les cœurs sérialise le trafic. Les **anneaux** (ring buffers) à producteur unique et consommateur unique sont populaires parce qu'ils transforment un partage coûteux en un échange de messages avec des indices atomiques, souvent alignés sur des lignes séparées.

Il faut aussi penser au **DMA** et aux périphériques : la NIC écrit dans des buffers mémoire sans passer par le CPU, ce qui nécessite des barrières et une gestion de propriété claire. Un verrou, un canal ou un anneau ne sont pas équivalents : le verrou protège un état, le canal transfère une responsabilité, l'anneau organise un flux. Le module aide à choisir le bon outil et à mesurer son coût réel : contention, latence de réveil, faux partage, migrations et réordonnancements.

## 8.1 Le modèle mémoire, du matériel au langage

Un compilateur peut réordonner des accès mémoire (tant que le comportement mono-thread est préservé), et le CPU peut exécuter des charges/stores dans un ordre différent de l'ordre du programme, en particulier sur x86 (où les stores peuvent être réordonnés avec des charges ultérieures : *store-load*). Les protocoles de cohérence garantissent qu'une fois qu'une écriture est visible, elle l'est pour tous les cœurs dans le même ordre par rapport à une même ligne, mais **pas** que deux écritures sur des lignes différentes arrivent dans l'ordre du programme pour un autre cœur.

Le mécanisme matériel qui rend cela possible est le couple de buffers de store/load et le modèle mémoire x86-TSO. Un cœur peut retirer une écriture du pipeline vers son *store buffer* sans attendre que la ligne soit en cache ; une lecture ultérieure sur la même adresse peut être satisfaite par le store buffer (*store-to-load forwarding*), mais une lecture sur une autre adresse peut passer devant le store en attente. C'est pourquoi deux écritures A puis B dans un thread peuvent être observées B puis A par un autre cœur sur x86. Une instruction `mfence` ou une opération atomique `lock` draine le store buffer et impose l'ordre ; un `release` compile généralement en une barrière qui empêche les stores suivants de passer avant, tandis qu'un `acquire` en x86 est souvent gratuit à l'exécution (le matériel ne réordonne pas les lectures entre elles) mais reste une barrière de compilation. Sur ARM, les deux peuvent nécessiter des instructions `dmb`/`ldar` explicites. Ce détail explique un piège courant : un code testé sur x86 avec des accès `relaxed` peut sembler correct pendant des années puis échouer sur ARM ou après une compilation différente, car le compilateur a réordonné les accès ou le matériel a un modèle plus faible. Il faut donc raisonner selon le modèle C++11 et non selon le comportement accidentel d'une architecture. Un exemple classique de réordonnancement est l'algorithme de Dekker ou les drapeaux d'initialisation : sans barrières, le compilateur peut hisser la lecture d'une donnée avant la vérification du drapeau. Les barrières `acquire`/`release` sur un couple de variables atomiques sont plus faciles à raisonner qu'un ensemble de `fences` dispersées, et coûtent moins cher qu'un `seq_cst` global qui sérialise toutes les opérations atomiques.

Le modèle mémoire C++11 (et C11) définit des **ordres** qui s'appuient sur des barrières matérielles et des contraintes de compilateur :

| Ordre | Effet | Usage |
|---|---|---|
| `memory_order_relaxed` | Aucune synchronisation ; seule l'atomicité est garantie | Compteurs, statistiques, indices dans un anneau avec barrières séparées |
| `memory_order_acquire` | Une charge voit les écritures `release` qui la précèdent ; interdit les réordonnancements suivants | Consommateur après lecture d'un drapeau/index |
| `memory_order_release` | Les écritures précédentes sont visibles avant cette écriture par un `acquire` correspondant | Producteur avant de publier une donnée |
| `memory_order_acq_rel` | Les deux | RMW dans un algorithme concurrent |
| `memory_order_seq_cst` | Ordre total cohérent entre toutes les opérations `seq_cst` | Valeur par défaut, plus coûteuse, souvent inutile |

**Le motif producteur-consommateur** : le producteur écrit les données (non atomiques), puis publie avec un **release store** sur un index ou un drapeau ; le consommateur fait un **acquire load** du drapeau, puis lit les données. Le `release`/`acquire` crée une relation *happens-before* : le consommateur est garanti de voir les données. Sans cela, le consommateur pourrait voir le drapeau avant les données, ou le compilateur pourrait déplacer la lecture avant la vérification.

```cpp
// Producteur
data = 42;
ready.store(true, std::memory_order_release);

// Consommateur
while (!ready.load(std::memory_order_acquire)) {}
assert(data == 42); // garanti
```

Sur x86, `release` est peu coûteux (les stores sont ordonnés), mais `acquire` empêche le réordonnancement du compilateur et des charges ; `seq_cst` peut nécessiter un `mfence` ou un `lock` selon l'opération. Sur ARM/PowerPC, les barrières sont plus coûteuses et explicites : le code portable doit utiliser les ordres C++ correctement, pas dépendre de x86.

**Barrières explicites** : `std::atomic_thread_fence(memory_order_acquire/release)` encadre un ensemble d'accès ; `std::atomic_signal_fence` n'est qu'une barrière compilateur. En C, `stdatomic.h` ou les builtins GCC (`__atomic_*`, `__sync_*`). Les barrières sont puissantes mais faciles à mal placer ; préférez les paires release/acquire sur des variables atomiques, plus faciles à raisonner.

**`volatile` n'est pas une primitive de concurrence** : il empêche certaines optimisations du compilateur (accès au matériel, signaux), mais n'offre ni atomicité ni ordonnancement entre threads. N'utilisez pas `volatile` pour un drapeau partagé entre threads ; utilisez `std::atomic` (ou le C équivalent).

## 8.2 Verrous, atomiques et files

- **Mutex** : simple à raisonner, mais un verrou contesté implique des changements de contexte ou de la famine ; en temps réel, un thread `SCHED_FIFO` qui bloque sur un mutex peut inverser les priorités (priority inversion) sans protocole d'héritage. `PTHREAD_PRIO_INHERIT` existe, mais le noyau doit supporter l'héritage ; le hot path doit éviter les verrous bloquants.
- **Spinlock** : attente active, adapté aux sections critiques très courtes sur des cœurs dédiés ; mais un spinlock partagé entre cœurs crée du trafic de cohérence (la ligne du verrou ping-pongue), et un thread préempté qui le détient bloque les autres. Les spinlocks avec backoff ou MCS/ticket réduisent la contention.
- **Atomiques** : `fetch_add`, `compare_exchange` ; un compteur atomique très sollicité par plusieurs cœurs devient un point chaud (cache line), même avec `relaxed`. Les opérations RMW (`lock xadd`, `lock cmpxchg`) coûtent plus que des charges/stores simples.
- **Files sans verrou** : une file **SPSC** (un producteur, un consommateur) est simple et efficace ; une file **MPMC** (multi-producteurs, multi-consommateurs) est beaucoup plus complexe (algorithme de type Vyukov, risques d'ABA, de mémoire réutilisée). Pour le HFT, on privilégie souvent des files SPSC par paire de threads, du sharding, ou un design où un seul thread possède l'état et les autres communiquent par messages.
- **Seqlock, RCU, hazard pointers** : techniques pour des lectures peu coûteuses et des écritures plus rares ; le modèle C++20/23 fournit `std::atomic_ref`, `std::atomic<std::shared_ptr>` (C++20) et des API de RCU (C++26/expérimentales). Pour le hot path, seqlock (version impaire pendant l'écriture, relire si impaire/change) est utile pour des snapshots de configuration lus souvent et écrits rarement.
- **Passage de messages** : au lieu de partager un état mutable, un thread propriétaire reçoit des messages par une file ; il n'y a pas de verrou sur l'état, mais il faut copier/déplacer les données ou transférer la propriété.

Derrière ces choix, le coût matériel d'une opération atomique dépend du nombre de cœurs qui touchent la même ligne. Un `lock xadd` ou un `lock cmpxchg` implique une opération atomique et une barrière ; quand un seul cœur travaille sur la ligne, il coûte quelques dizaines de cycles. Quand plusieurs cœurs contestent la ligne, chacun doit l'obtenir en exclusivité, ce qui déclenche des invalidations et des transferts à chaque tentative : le débit peut s'effondrer et la latence par opération augmenter d'un ordre de grandeur. Un mutex non contesté est très rapide, mais un mutex contesté implique un `futex` et un réveil de thread, avec un coût de plusieurs microsecondes et un risque d'inversion de priorité si un thread temps réel attend un thread non temps réel. Un spinlock a l'avantage d'éviter le réveil, mais si le détenteur est préempté, les autres cœurs tournent à vide en consommant de la cohérence ; sur SMT, le thread frère qui tourne sur le même cœur physique peut empêcher le détenteur de progresser. Un seqlock exploite le fait que les écritures sont rares : l'écrivain incrémente une version (impaire), écrit les données, puis incrémente à nouveau (paire) avec un `release` ; le lecteur lit la version, lit les données, puis relit la version avec un `acquire` et recommence si elle a changé ou est impaire. C'est sans verrou côté lecteur mais la lecture peut être répétée ; il faut que les données soient des types atomiques ou que les accès soient correctement protégés contre les accès concurrents et le déchirement. RCU va plus loin pour des structures lues très souvent et modifiées rarement : le lecteur entre dans une section critique sans verrou, l'écrivain publie une nouvelle version et attend une période de grâce avant de libérer l'ancienne, ce qui convient aux tables de configuration mais pas au hot path s'il faut allouer ou attendre.

**Principe de conception** : **un écrivain par donnée**. Si un seul thread modifie une structure, il n'y a pas de contention sur cette structure ; les autres la lisent par des messages ou des snapshots. Les compteurs par cœur (shardés) puis agrégés hors hot path sont souvent préférables à un compteur global atomique.

## 8.3 Anneau SPSC en pratique

Un anneau SPSC (single-producer, single-consumer) transmet des messages d'un cœur à un autre sans verrou. Éléments clés :

- **Capacité puissance de deux** : le modulo devient un masque (`idx & (cap - 1)`).
- **Indices monotones** (non masqués) ou masqués ; avec des indices monotones, la différence donne le nombre d'éléments.
- **`head` et `tail`** : le producteur écrit `head` (release), le consommateur lit `head` (acquire) et écrit `tail` (release), le producteur lit `tail` (acquire). Placez-les sur des lignes différentes (Module 3) pour éviter le false sharing.
- **Mémoire** : chaque côté ne touche que sa partie ; côté producteur, tous les accès `relaxed`, puis `head.store(n, release)`. Côté consommateur, `head.load(acquire)`, lecture, puis `tail.store(n, release)`.
- **Pas de dépassement** : le producteur vérifie `(head + 1) & mask != tail` ou calcule l'espace libre ; le consommateur vérifie `tail != head`. Une file pleine peut être un cas normal (backpressure) : le producteur décide d'attendre, d'abandonner le message ou de déclencher une alerte, selon la politique métier.
- **Sauts de séquence** : en HFT, certains messages ont un numéro de séquence (prix, ordre). Le consommateur doit détecter les trous, les doublons et gérer la resynchronisation (snapshot, retransmission). L'anneau transporte les messages, mais la cohérence applicative se gère au-dessus.
- **Warm-up** : au démarrage, faites tourner la file à vide ou avec des messages d'entraînement pour que les pages, le TLB, le code et les caches soient chauds. Attention à ne pas laisser traîner de données de test une fois le trading commencé.

Détaillons la sémantique des indices pour éviter les erreurs classiques. `head` est le prochain emplacement à écrire, `tail` le prochain emplacement à lire ; la différence `head - tail` est le nombre d'éléments présents, comprise entre 0 et N. Le producteur ne modifie que `head`, le consommateur ne modifie que `tail`. Le producteur lit `tail` avec `acquire` avant de vérifier la capacité : il voit ainsi les libérations du consommateur ; le consommateur lit `head` avec `acquire` pour voir les données publiées. Quand le producteur écrit `buf_[h & (N - 1)]` puis publie `head = h + 1` avec `release`, le `release` garantit que toutes les écritures précédentes dans le buffer sont visibles avant la nouvelle valeur de `head`. Le consommateur qui lit `head` avec `acquire` est donc assuré de voir les données entières. Inversement, quand il a fini de lire et publie `tail` avec `release`, le producteur sait que l'emplacement est libre. Si `head` et `tail` étaient sur la même ligne, chaque publication du producteur invaliderait le cache du consommateur et réciproquement, même si les deux variables sont logiquement indépendantes ; c'est pourquoi on les aligne sur des lignes distinctes. Attention à la distinction entre capacité N et places utilisables : dans l'implémentation ci-dessus, la file peut contenir jusqu'à N éléments car la condition de pleine utilise `h - t == N` et non un emplacement sentinelle. Une variante avec `head == tail` pour vide et `(head + 1) & mask == tail` pour plein limite la capacité à N - 1 ; choisissez la convention explicitement et testez les cas limites (file vide, file pleine, capacité 2, débordement après 2^64 messages). Le wrap des indices 64 bits est sûr tant que la différence reste inférieure à N, ce qui est le cas si la file ne dépasse jamais sa capacité.

Exemple simplifié (à adapter, avec vérification de capacité et types trivially copyable) :

```cpp
template <typename T, size_t N>
class SpscRing {
    static_assert((N & (N - 1)) == 0, "N must be power of two");
    struct alignas(64) Index { std::atomic<size_t> v{0}; };
    Index head_, tail_;
    std::array<T, N> buf_;

public:
    bool try_push(const T& x) {
        size_t h = head_.v.load(std::memory_order_relaxed);
        size_t t = tail_.v.load(std::memory_order_acquire);
        if (h - t == N) return false; // plein
        buf_[h & (N - 1)] = x;
        head_.v.store(h + 1, std::memory_order_release);
        return true;
    }
    bool try_pop(T& x) {
        size_t t = tail_.v.load(std::memory_order_relaxed);
        size_t h = head_.v.load(std::memory_order_acquire);
        if (t == h) return false; // vide
        x = buf_[t & (N - 1)];
        tail_.v.store(t + 1, std::memory_order_release);
        return true;
    }
};
```

**Pièges** : ne pas copier un objet non trivially copyable de façon non synchronisée ; si `T` contient des pointeurs ou des `std::string`, la propriété et la durée de vie doivent être gérées (transfert de propriété, pool, `std::move` et destruction côté consommateur). Un anneau de descripteurs vers des buffers possédés par le producteur exige que le consommateur signale quand il a fini (ring de retour ou compteur de crédits). Attention aux tailles : si `size_t` est 64 bits, la différence `head - tail` fonctionne modulo 2^64, théoriquement sujet au wrap après 2^64 messages — négligeable en pratique mais à connaître.

## 8.4 Latence et débit de communication entre cœurs

Quand un cœur écrit une ligne et qu'un autre la lit, le transfert se fait par la hiérarchie de cohérence (L1/L2/LLC, interconnect) : la latence est de l'ordre de **quelques dizaines à quelques centaines de nanosecondes** selon les sockets et l'état (M vers S, propriété). Les lignes partagées en écriture créent du trafic et des invalidations ; les échanges doivent être **groupés** (batch) plutôt que d'écrire un champ à la fois sur une ligne partagée.

**Mesurer un aller-retour** : un ping-pong entre deux cœurs (chaque côté incrémente un compteur ou un indice et attend l'autre) donne la latence d'un aller-retour. Pour un aller simple, on peut utiliser des horodatages TSC synchronisés (vérifier la synchronisation et la stabilité du TSC, Module 1) ; attention aux décalages et aux migrations. Pour un flux de messages, mesurez la **latence de bout en bout** (de l'arrivée à la sortie) et le **débit** (messages/s), avec des tailles de lots variées. Le ping-pong mesure le coût de la communication, pas la performance du système complet.

Le ping-pong mérite un ordre de grandeur pour interpréter les résultats. Sur deux cœurs d'un même socket partageant la LLC, un aller-retour classique se situe souvent entre 100 et 200 ns, soit 50 à 100 ns par sens ; sur deux sockets, il peut monter à 200 à 400 ns ou plus. Ce coût comprend la propagation de la requête de cohérence, l'accès à la ligne chez le propriétaire, le transfert et la mise à jour des états MESI. Il ne comprend ni le traitement applicatif, ni le réveil d'un thread endormi, ni la copie des données si elles dépassent une ligne. Un flux de messages de 64 octets par élément avec un batch de 8 publie un seul index pour 512 octets de données : le coût de cohérence est amorti sur huit messages, mais le premier message du lot attend que les huit soient prêts, ce qui ajoute jusqu'à sept périodes de production à sa latence. Un batch trop grand réduit le débit de cohérence mais augmente la latence de queue ; un batch trop petit multiplie les transferts de ligne et sature l'interconnexion. Pour un ping-pong, chaque côté doit éviter de tourner sur le même cœur physique SMT que l'autre et doit être épinglé ; sinon le résultat mesure la contention de ressources partagées et non la latence de cohérence. Enfin, les TSC de deux sockets peuvent avoir un décalage ou une dérive ; ne mesurez pas un aller simple par différence de TSC entre sockets sans vérifier la synchronisation, préférez un aller-retour ou des timestamps matériels.

**Cache injection / transfert** : le producteur peut écrire directement dans des buffers que le consommateur va lire ; le matériel transfère la ligne au consommateur (snoop) plutôt que de passer par la DRAM. C'est un avantage du partage de cache par rapport à une communication via DRAM. Attention au contraire à ne pas créer de partage d'écriture involontaire.

**Alignment, batching, polling** : groupez les messages dans une ligne ou quelques lignes, publiez un seul index, évitez les structures à moitié écrites. Le consommateur qui poll voit la mise à jour plus vite qu'un consommateur réveillé par IRQ (Module 6). Le polling consomme un cœur ; le batch augmente la latence du premier message mais réduit le coût par message.

**Interconnexions et sockets** : sur un système multi-sockets, la communication inter-sockets passe par l'interconnexion (UPI/Infinity Fabric), plus lente que la communication intra-socket. Placez les producteurs et consommateurs d'un flux critique sur le **même socket**, idéalement sur le même CCD/LLC. Les files réseau, les journaux et les autres consommateurs peuvent être ailleurs.

**`mlock`, `madvise`, placement** : verrouillez les buffers partagés et placez-les sur le bon nœud ; un anneau alloué sur le nœud du producteur mais lu par un consommateur distant paie le coût NUMA à chaque échange. Pour un anneau entre deux cœurs du même socket, la donnée est dans la LLC partagée.

## 8.5 TP associé — Mesurer un anneau SPSC

**Objectif** : implémenter un anneau SPSC, mesurer la latence et le débit entre deux cœurs, et observer l'effet du batch, de la taille et du placement.

**Étape 1** : implémentez `SpscRing<uint64_t, 1024>` avec `head`/`tail` alignés. Épinglez le producteur sur CPU 4 et le consommateur sur CPU 6 (deux cœurs physiques, pas frères SMT). Faites tourner le producteur qui pousse des messages horodatés et le consommateur qui les consomme et mesure la latence ; le producteur attend que la file ait de l'espace (ou abandonne et compte les pertes). Mesurez p50/p99/p99.9 et le débit.

**Étape 2** : faites varier la taille de l'anneau (64, 1024, 65536) et le mode : message par message ou lots de 8/32. Expliquez l'effet sur la latence et le débit.

Quand vous agrandissez l'anneau, la latence d'un message qui arrive alors que la file est vide ne change pas, mais la probabilité de rencontrer une file pleine diminue : le producteur peut absorber une rafale sans attendre ni rejeter, au prix d'un temps de séjour moyen plus élevé si la file se remplit. À l'inverse, un anneau petit exerce une contre-pression rapide et garde les messages récents, mais il peut faire perdre des données ou bloquer le producteur pendant que le consommateur traite. Avec un batch de 8, le producteur écrit huit messages puis publie un seul index : le débit de transfert de ligne augmente, mais le consommateur attend le huitième avant de publier son propre `tail`, ce qui ajoute une latence en charge faible. Mesurez les deux régimes séparément : débit maximal en continu et latence p50/p99 à charge faible et moyenne. Le même anneau peut être excellent en débit et médiocre en latence de queue ; la bonne taille dépend de la rafale à absorber et du budget de latence du consommateur, pas d'une règle universelle.

**Étape 3** : déplacez le consommateur sur l'autre socket (si disponible) et comparez. Vérifiez `perf c2c` : y a-t-il du `HITM` inattendu sur les lignes de données ou d'index ?

**Étape 4** : ajoutez un `alignas(64)` sur `head_` et `tail_` si ce n'est pas déjà fait ; retirez-le et comparez. Ajoutez un compteur de pertes et vérifiez qu'il reste nul en régime nominal.

**Critères de réussite** : vous obtenez une file sans verrou fonctionnelle, comprenez pourquoi `release`/`acquire` sont nécessaires, savez expliquer l'effet du batch et du placement, et savez détecter un partage involontaire.

### Programme complet prêt à copier

Ce programme implémente l'anneau SPSC, épingle producteur et consommateur sur deux cœurs (4 et 6 par défaut, à adapter) et vérifie l'ordre des 20 millions de messages pendant qu'il mesure le débit.

```cpp
#include <array>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <pthread.h>
#include <sched.h>
#include <thread>

template <typename T, size_t N>
class SpscRing {
    static_assert((N & (N - 1)) == 0, "N doit être une puissance de deux");
    struct alignas(64) Index { std::atomic<size_t> v{0}; };
    Index head_, tail_;
    std::array<T, N> buf_;

public:
    bool try_push(const T& x) {
        size_t h = head_.v.load(std::memory_order_relaxed);
        size_t t = tail_.v.load(std::memory_order_acquire);
        if (h - t == N) return false;
        buf_[h & (N - 1)] = x;
        head_.v.store(h + 1, std::memory_order_release);
        return true;
    }
    bool try_pop(T& x) {
        size_t t = tail_.v.load(std::memory_order_relaxed);
        size_t h = head_.v.load(std::memory_order_acquire);
        if (t == h) return false;
        x = buf_[t & (N - 1)];
        tail_.v.store(t + 1, std::memory_order_release);
        return true;
    }
};

static void pin(int cpu) {
    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(cpu, &set);
    if (pthread_setaffinity_np(pthread_self(), sizeof(set), &set) != 0)
        std::perror("affinité");
}

int main(int argc, char **argv) {
    int cpu_prod = argc > 1 ? std::atoi(argv[1]) : 4;
    int cpu_cons = argc > 2 ? std::atoi(argv[2]) : 6;
    constexpr uint64_t total = 20000000ULL;
    SpscRing<uint64_t, 1024> q;
    uint64_t recu = 0;
    bool ordre_ok = true;

    auto t0 = std::chrono::steady_clock::now();
    std::thread prod([&] {
        pin(cpu_prod);
        for (uint64_t i = 0; i < total; i++)
            while (!q.try_push(i)) {}
    });
    std::thread cons([&] {
        pin(cpu_cons);
        uint64_t v = 0;
        while (recu < total) {
            if (q.try_pop(v)) {
                if (v != recu) ordre_ok = false;
                recu++;
            }
        }
    });
    prod.join();
    cons.join();
    double s = std::chrono::duration<double>(
        std::chrono::steady_clock::now() - t0).count();
    std::printf("messages=%llu duree=%.3f s debit=%.1f Mmsg/s ordre=%s\n",
                (unsigned long long)total, s, total / s / 1e6,
                ordre_ok ? "ok" : "ERREUR");
    return 0;
}
```

Compilez et exécutez sur deux cœurs physiques distincts :

```bash
g++ -O2 -std=c++20 -pthread -Wall -Wextra -o /tmp/spsc_bench /tmp/spsc_bench.cpp
/tmp/spsc_bench 4 6
/tmp/spsc_bench 4 6
perf c2c record -F 1000 -- taskset -c 4,6 /tmp/spsc_bench 4 6
perf c2c report --stdio
```

Vérifiez d'abord que `ordre=ok` et que le débit est stable sur plusieurs exécutions. Si `perf c2c` montre des `HITM` sur les lignes de données, vérifiez que la charge utile est bien copiée avant la publication de `head_` et que `head_`/`tail_` ne partagent pas une ligne. Pour ajouter la latence p50/p99, horodatez chaque message avec un TSC synchronisé ou mesurez un ping-pong séparé ; ne mélangez pas la mesure de débit et la mesure de latence dans la même boucle.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Messages perdus/dupliqués | Indices mal ordonnés, course, file pleine non gérée | Revoir `acquire`/`release`, vérifier la capacité, compter les pertes |
| Latence très élevée ou variable | Cœurs distants NUMA, SMT, IRQ, thread préempté | Cœurs même socket, pas SMT, isoler, épingler, priorité |
| `perf c2c` montre HITM sur index | `head`/`tail` sur la même ligne, écritures fréquentes | Aligner sur 64 octets, séparer les deux indices |
| Le compilateur supprime des accès | Utilisation de `volatile` ou absence d'atomic | `std::atomic`, ordres corrects, `asm volatile` pour les benchmarks |
| Débit plafonné par les sauts de branche | Trop de tests par message, pas de batch | Grouper, prévoir un chemin rapide, réduire les branches |
| Latence d'aller-retour incohérente | TSC non synchronisé, migrations, mesures non appariées | Synchroniser/valider TSC, épingler, mesurer des distributions |

## 8.6 Vérifiez votre compréhension

1. Pourquoi un `release`/`acquire` est-il nécessaire entre l'écriture des données et la publication d'un index ?
2. Pourquoi `volatile` ne suffit-il pas pour un drapeau partagé entre threads ?
3. Pourquoi un anneau MPSC est-il plus difficile qu'un SPSC, et comment éviter cette complexité en HFT ?
4. Pourquoi un compteur atomique global peut-il devenir un goulot d'étranglement, et quelle est l'alternative ?
5. Pourquoi `head` et `tail` doivent-ils être sur des lignes différentes ?
6. Que mesure un ping-pong entre cœurs, et que ne mesure-t-il pas ?

**Éléments de réponse**

1. Parce que sans relation happens-before, le consommateur pourrait voir l'index avant que les données ne soient visibles, ou le compilateur/CPU pourrait réordonner les accès
    - `release` publie les écritures précédentes, `acquire` garantit que le consommateur les voit après avoir lu l'index.

2. Parce que `volatile` ne garantit ni atomicité, ni ordonnancement entre threads, ni synchronisation :
    - Il ne fait qu'empêcher certaines optimisations.
    - Il faut `std::atomic` (ou équivalent) avec des ordres adaptés.

3. Parce que plusieurs producteurs doivent se coordonner pour réserver des emplacements sans se marcher dessus (CAS, ABA, mémoire réutilisée), ce qui ajoute de la contention et de la complexité
    - En HFT, on préfère des files SPSC par paire de threads, du sharding ou un unique propriétaire de l'état.

4. Parce que tous les cœurs écrivent la même ligne de cache, ce qui provoque des invalidations et des transferts à chaque incrément :
    - On utilise des compteurs par cœur (shardés) agrégés hors du hot path.

5. Parce que le producteur écrit `head` et le consommateur écrit `tail` :
    - Sur la même ligne, chaque écriture invalide la ligne chez l'autre, créant du false sharing et des ralentissements.

6. Il mesure le coût d'un aller-retour de communication et de cohérence entre deux cœurs :
    - Il ne mesure pas la latence applicative de bout en bout, le débit, ni le coût du traitement des messages.


> **À retenir**
> - **Un écrivain par donnée**, et des messages plutôt que des états partagés mutables.
> - **`release`/`acquire`** pour publier et consommer ; `relaxed` pour les indices internes quand les barrières sont correctement placées.
> - **SPSC** est le choix sûr pour une communication point à point ; alignez les indices, évitez le false sharing.
> - **Batch, même socket, cœurs dédiés** ; mesurez les distributions de latence et le débit, pas seulement la moyenne.
