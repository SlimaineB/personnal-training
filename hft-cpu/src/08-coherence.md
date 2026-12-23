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

## 8.1 Le modèle mémoire, du matériel au langage

Un compilateur peut réordonner des accès mémoire (tant que le comportement mono-thread est préservé), et le CPU peut exécuter des charges/stores dans un ordre différent de l'ordre du programme, en particulier sur x86 (où les stores peuvent être réordonnés avec des charges ultérieures : *store-load*). Les protocoles de cohérence garantissent qu'une fois qu'une écriture est visible, elle l'est pour tous les cœurs dans le même ordre par rapport à une même ligne, mais **pas** que deux écritures sur des lignes différentes arrivent dans l'ordre du programme pour un autre cœur.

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

**Cache injection / transfert** : le producteur peut écrire directement dans des buffers que le consommateur va lire ; le matériel transfère la ligne au consommateur (snoop) plutôt que de passer par la DRAM. C'est un avantage du partage de cache par rapport à une communication via DRAM. Attention au contraire à ne pas créer de partage d'écriture involontaire.

**Alignment, batching, polling** : groupez les messages dans une ligne ou quelques lignes, publiez un seul index, évitez les structures à moitié écrites. Le consommateur qui poll voit la mise à jour plus vite qu'un consommateur réveillé par IRQ (Module 6). Le polling consomme un cœur ; le batch augmente la latence du premier message mais réduit le coût par message.

**Interconnexions et sockets** : sur un système multi-sockets, la communication inter-sockets passe par l'interconnexion (UPI/Infinity Fabric), plus lente que la communication intra-socket. Placez les producteurs et consommateurs d'un flux critique sur le **même socket**, idéalement sur le même CCD/LLC. Les files réseau, les journaux et les autres consommateurs peuvent être ailleurs.

**`mlock`, `madvise`, placement** : verrouillez les buffers partagés et placez-les sur le bon nœud ; un anneau alloué sur le nœud du producteur mais lu par un consommateur distant paie le coût NUMA à chaque échange. Pour un anneau entre deux cœurs du même socket, la donnée est dans la LLC partagée.

## 8.5 TP associé — Mesurer un anneau SPSC

**Objectif** : implémenter un anneau SPSC, mesurer la latence et le débit entre deux cœurs, et observer l'effet du batch, de la taille et du placement.

**Étape 1** : implémentez `SpscRing<uint64_t, 1024>` avec `head`/`tail` alignés. Épinglez le producteur sur CPU 4 et le consommateur sur CPU 6 (deux cœurs physiques, pas frères SMT). Faites tourner le producteur qui pousse des messages horodatés et le consommateur qui les consomme et mesure la latence ; le producteur attend que la file ait de l'espace (ou abandonne et compte les pertes). Mesurez p50/p99/p99.9 et le débit.

**Étape 2** : faites varier la taille de l'anneau (64, 1024, 65536) et le mode : message par message ou lots de 8/32. Expliquez l'effet sur la latence et le débit.

**Étape 3** : déplacez le consommateur sur l'autre socket (si disponible) et comparez. Vérifiez `perf c2c` : y a-t-il du `HITM` inattendu sur les lignes de données ou d'index ?

**Étape 4** : ajoutez un `alignas(64)` sur `head_` et `tail_` si ce n'est pas déjà fait ; retirez-le et comparez. Ajoutez un compteur de pertes et vérifiez qu'il reste nul en régime nominal.

**Critères de réussite** : vous obtenez une file sans verrou fonctionnelle, comprenez pourquoi `release`/`acquire` sont nécessaires, savez expliquer l'effet du batch et du placement, et savez détecter un partage involontaire.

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

1. Parce que sans relation happens-before, le consommateur pourrait voir l'index avant que les données ne soient visibles, ou le compilateur/CPU pourrait réordonner les accès ; `release` publie les écritures précédentes, `acquire` garantit que le consommateur les voit après avoir lu l'index.
2. Parce que `volatile` ne garantit ni atomicité, ni ordonnancement entre threads, ni synchronisation ; il ne fait qu'empêcher certaines optimisations. Il faut `std::atomic` (ou équivalent) avec des ordres adaptés.
3. Parce que plusieurs producteurs doivent se coordonner pour réserver des emplacements sans se marcher dessus (CAS, ABA, mémoire réutilisée), ce qui ajoute de la contention et de la complexité ; en HFT, on préfère des files SPSC par paire de threads, du sharding ou un unique propriétaire de l'état.
4. Parce que tous les cœurs écrivent la même ligne de cache, ce qui provoque des invalidations et des transferts à chaque incrément ; on utilise des compteurs par cœur (shardés) agrégés hors du hot path.
5. Parce que le producteur écrit `head` et le consommateur écrit `tail` ; sur la même ligne, chaque écriture invalide la ligne chez l'autre, créant du false sharing et des ralentissements.
6. Il mesure le coût d'un aller-retour de communication et de cohérence entre deux cœurs ; il ne mesure pas la latence applicative de bout en bout, le débit, ni le coût du traitement des messages.

> **À retenir**
> - **Un écrivain par donnée**, et des messages plutôt que des états partagés mutables.
> - **`release`/`acquire`** pour publier et consommer ; `relaxed` pour les indices internes quand les barrières sont correctement placées.
> - **SPSC** est le choix sûr pour une communication point à point ; alignez les indices, évitez le false sharing.
> - **Batch, même socket, cœurs dédiés** ; mesurez les distributions de latence et le débit, pas seulement la moyenne.
