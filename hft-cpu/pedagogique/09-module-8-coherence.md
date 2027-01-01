# Module 8 — Cohérence, concurrence et communication inter-cœurs

> [← Module 7](08-module-7-frequence-bios.md) · [Index](README.md) · [Module 9 →](10-module-9-mesure.md)

## 📖 Leçon du jour

Dès que deux cœurs échangent des données, la latence ne dépend plus seulement du calcul : elle dépend d'un **aller-retour de cohérence** de l'ordre de **50 à 200 ns** intra-socket, davantage entre sockets. À la fin de ce chapitre, tu sauras relier le matériel (MESI, RFO, store buffer) au langage (`std::atomic`, `memory_order`), choisir entre verrous, atomiques et files sans verrou, concevoir un **anneau SPSC** correct et sans contention, éviter le false sharing, et mesurer la latence et le débit de communication entre deux cœurs.

**Durée** : 4 h · **Prérequis** : modules 3 à 6 · **TP associé** : TP « anneau SPSC ».

---

## 📮 L'analogie du prof : les deux bureaux et le carnet partagé

Deux collègues, Alice et Bob, travaillent dans **deux bureaux séparés**. Chacun possède une copie du même carnet de commandes sur son tableau blanc local (son cache). Ils ne voient pas le tableau de l'autre : pour écrire, il faut prévenir.

- **Cohérence** : la règle qui garantit que si Alice obtient le droit d'écrire, Bob ne garde pas une vieille version. Le protocole **MESI** est le règlement intérieur : chaque ligne du carnet est *Invalide*, *Partagée*, *Exclusive* ou *Modifiée*.
- **RFO** (*Read For Ownership*) : pour écrire une ligne qu'il partage, Bob doit d'abord en prendre possession exclusive ; il demande la ligne et fait rayer la copie d'Alice.
- **Store buffer** : Bob note d'abord ses modifications sur un bout de papier (son store buffer) avant de les recopier sur le tableau. Il peut donc lire une autre ligne avant que sa propre écriture soit visible d'Alice.
- **`release` / `acquire`** : Bob range tout son dossier, **puis** inscrit le numéro du dossier sur le tableau (`release`). Alice lit le numéro, **puis seulement** ouvre le dossier (`acquire`). Sans cette discipline, Alice pourrait lire le numéro avant que le contenu soit rangé.
- **Anneau SPSC** : un bac posé entre les deux bureaux, avec deux compteurs sur des tablettes **séparées** : « prochain casier à remplir » (Alice) et « prochain casier à lire » (Bob). Chacun ne touche qu'à son compteur, et ne lit l'autre que pour savoir s'il reste de la place ou des messages.
- **False sharing** : deux personnes qui écrivent sur **la même feuille** alors qu'elles remplissent des colonnes différentes : chaque écriture oblige l'autre à refaire sa copie.

Retiens la règle d'or : **un écrivain par donnée**, et des **messages** plutôt qu'un état partagé mutable.

---

## 8.1 Le modèle mémoire, du matériel au langage

La **cohérence** garantit que tous les cœurs finissent par voir la même valeur pour une même adresse, selon un ordre cohérent par ligne. Le **modèle mémoire** est le contrat qui dit quels réordonnancements le compilateur et le CPU peuvent faire, et donc ce qu'un thread peut observer des écritures d'un autre. Ce n'est pas la même chose : du matériel cohérent peut tout de même réordonner des accès du point de vue du programme.

### MESI et RFO : le rappel du module 3

| État | Signification | Qui peut lire / écrire |
|---|---|---|
| **M** (*Modified*) | seule copie, modifiée et pas encore écrite en DRAM | ce cœur uniquement ; la ligne est « sale » |
| **E** (*Exclusive*) | seule copie, propre, identique à la DRAM | ce cœur ; une écriture locale passe en M sans trafic |
| **S** (*Shared*) | copie propre, potentiellement présente chez d'autres cœurs | lecture par plusieurs ; écrire exige un RFO |
| **I** (*Invalid*) | copie invalide ou absente | toute lecture doit être rechargée |

Une écriture sur une ligne **S** ou **I** déclenche un **RFO** : le cœur demande la propriété exclusive et invalide les copies des autres cœurs. Sur x86, les accès alignés jusqu'à 64 bits ne se déchirent pas, mais une structure composée, elle, peut être vue à moitié mise à jour sans synchronisation.

```mermaid
flowchart LR
    I["I — Invalide"] -->|"Lecture, seule copie"| E["E — Exclusif, propre"]
    I -->|"Lecture, autres copies"| S["S — Partagé, propre"]
    I -->|"Écriture : RFO"| M["M — Modifié, sale"]
    E -->|"Écriture locale"| M
    S -->|"RFO : invalide les autres"| M
    S -->|"Snoop RFO d'un autre cœur"| I
    M -->|"Snoop lecture : writeback"| S
    M -->|"Snoop RFO : fournit la ligne"| I
    style I fill:#fdecec,stroke:#b91c1c
    style E fill:#e8f7f1,stroke:#047857
    style S fill:#e8f1fb,stroke:#1d4ed8
    style M fill:#fff7e8,stroke:#9a5b06
```

📐 **[Schéma : cohérence MESI, RFO et anneau SPSC](diagrams/coherence-caches.svg)**

### x86-TSO et le store buffer

Le modèle **x86-TSO** est simple mais piégeux : les lectures ne passent pas devant les lectures, mais un **store** peut rester dans le *store buffer* et une lecture ultérieure d'une **autre** adresse peut passer devant lui. Une lecture de la même adresse que le store en attente est servie depuis le store buffer (*store-to-load forwarding*) : c'est ce qui préserve le comportement mono-thread. Conséquence : deux écritures A puis B dans un thread peuvent être observées **B puis A** par un autre cœur. Une instruction `mfence` ou une opération atomique `lock` draine le store buffer et impose l'ordre.

Sur x86, un `release` compile généralement en une barrière qui empêche les stores suivants de passer avant ; un `acquire` est souvent gratuit à l'exécution (le matériel ne réordonne pas les lectures entre elles) mais reste une barrière de compilation. Sur ARM, les deux peuvent nécessiter des instructions `dmb`/`ldar` explicites. Un code testé sur x86 avec des accès `relaxed` peut donc sembler correct pendant des années puis échouer sur ARM ou après une compilation différente.

### Les ordres C++11 / C11

| Ordre | Effet | Usage |
|---|---|---|
| `memory_order_relaxed` | aucune synchronisation, seule l'atomicité est garantie | compteurs, statistiques, indices d'anneau avec barrières séparées |
| `memory_order_acquire` | la charge voit les écritures `release` qui la précèdent ; interdit les réordonnancements suivants | consommateur après lecture d'un drapeau ou d'un index |
| `memory_order_release` | les écritures précédentes sont visibles avant cette écriture par un `acquire` correspondant | producteur avant de publier une donnée |
| `memory_order_acq_rel` | les deux | opérations RMW dans un algorithme concurrent |
| `memory_order_seq_cst` | ordre total cohérent entre toutes les opérations `seq_cst` | valeur par défaut, plus coûteuse, souvent inutile |

**Le motif producteur-consommateur** : le producteur écrit les données non atomiques, puis publie avec un **release store** sur un index ou un drapeau ; le consommateur fait un **acquire load** du drapeau, puis lit les données.

```cpp
// Producteur
data = 42;
ready.store(true, std::memory_order_release);

// Consommateur
while (!ready.load(std::memory_order_acquire)) {}
assert(data == 42); // garanti
```

**Mécanisme pas à pas.**

1. **Écriture des données** : `data = 42;` (non atomique) écrit dans le cache local, qui obtient la ligne en état **M** via un RFO si nécessaire ; l'écriture peut encore être dans le store buffer.
2. **Publication** : `ready.store(true, release)` garantit que toutes les écritures précédentes du thread sont visibles avant (ou au plus tard avec) la publication. Le compilateur ne peut pas déplacer `data = 42` après le store `release`, et le matériel ordonne `data` avant `ready`.
3. **Lecture du drapeau** : `ready.load(acquire)` observe `true`. L'`acquire` garantit que les écritures publiées par le `release` correspondant sont *happens-before* la suite : ni le compilateur ni le matériel ne peuvent servir une ancienne valeur de `data`.
4. **Lecture des données** : `data` est vu à 42, même s'il n'est pas atomique. La synchronisation porte sur la paire `release`/`acquire`, pas sur `data` elle-même.
5. **Ce que `relaxed` ne garantit pas** : l'atomicité de `ready` serait préservée, mais le compilateur pourrait réordonner `data = 42` après la publication, ou le consommateur lire `data` avant de voir `ready = true`. Résultat : un `assert` qui échoue rarement et de façon difficile à reproduire.
6. **Pourquoi `seq_cst` coûte plus** : il impose un ordre total entre **toutes** les opérations `seq_cst`, ce qui peut nécessiter un `mfence` ou un `lock` et sérialiser des accès inutiles. Pour un drapeau unique producteur/consommateur, la paire `release`/`acquire` suffit et coûte moins cher.

**Coût** : un `release`/`acquire` sur une ligne déjà dans le cache local coûte quelques cycles à quelques dizaines de cycles. Le vrai coût arrive quand la ligne `ready` ou les données doivent être transférées d'un cœur à l'autre : l'aller-retour de cohérence est de l'ordre de **50 à 200 ns** intra-socket. Un `seq_cst` sur un compteur très partagé peut ajouter une sérialisation globale et faire chuter le débit.

> ⚠️ **Piège** : `volatile` n'est **pas** une primitive de concurrence. Il empêche certaines optimisations du compilateur (accès matériel, signaux), mais n'offre ni atomicité ni ordonnancement entre threads. Utilise `std::atomic` (ou `stdatomic.h`, `__atomic_*`). Un **data race** (accès concurrent non synchronisé dont au moins un est une écriture) est en C/C++ un **comportement indéfini**, pas seulement un résultat imprévisible. Les barrières explicites (`std::atomic_thread_fence`, `atomic_signal_fence` qui n'est que compilateur) sont puissantes mais faciles à mal placer : préfère les paires `release`/`acquire` sur des variables atomiques.

> 💡 **Idée clé** : raisonne selon le **modèle C++11**, pas selon le comportement accidentel de ton x86. Un `std::atomic` ne rend pas toute la structure atomique : il ne protège que l'objet atomique et les accès reliés par une relation *happens-before* correcte.

---

## 8.2 Verrous, atomiques et files

| Outil | Principe | Coût / risque | Usage conseillé |
|---|---|---|---|
| **Mutex** | verrou bloquant, file d'attente | non contesté : très rapide ; contesté : `futex`, réveil, plusieurs µs, famine, inversion de priorité | état hors hot path, sections longues |
| **Spinlock** | attente active | ligne du verrou qui ping-pongue ; si le détenteur est préempté, les autres tournent à vide | sections très courtes sur cœurs dédiés |
| **Atomiques** (`fetch_add`, CAS) | RMW `lock xadd`/`lock cmpxchg` | point chaud si ligne partagée ; débit qui s'effondre sous contention | compteurs, drapeaux, indices |
| **File SPSC** | un producteur, un consommateur | simple, prévisible, sans verrou | communication point à point |
| **File MPMC** | plusieurs producteurs/consommateurs | beaucoup plus complexe : CAS, ABA, mémoire réutilisée | éviter sur le hot path |
| **Seqlock** | version impaire pendant l'écriture | lecture sans verrou mais parfois répétée | snapshots de configuration lus souvent, écrits rarement |
| **RCU** | publication d'une nouvelle version, grâce avant libération | adapté aux lectures fréquentes, écritures rares | tables de configuration, pas le hot path s'il faut allouer |
| **Passage de messages** | un propriétaire reçoit des messages par une file | il faut copier/déplacer les données ou transférer la propriété | remplacer un état partagé mutable |

**Derrière ces choix, le coût matériel.** Un `lock xadd` ou un `lock cmpxchg` implique une opération atomique et une barrière : quand un seul cœur travaille sur la ligne, il coûte quelques dizaines de cycles ; quand plusieurs cœurs la contestent, chacun doit l'obtenir en exclusivité, ce qui déclenche invalidations et transferts à chaque tentative. Le débit peut s'effondrer et la latence par opération augmenter d'un ordre de grandeur.

Un **mutex non contesté** est très rapide, mais un mutex contesté implique un `futex` et un réveil de thread (plusieurs microsecondes), avec un risque d'**inversion de priorité** si un thread temps réel attend un thread non temps réel. `PTHREAD_PRIO_INHERIT` existe, mais le noyau doit supporter l'héritage : le hot path doit éviter les verrous bloquants. Un **spinlock** évite le réveil, mais un spinlock partagé entre cœurs crée du trafic de cohérence ; des variantes avec backoff ou MCS/ticket réduisent la contention, et sur SMT le thread frère peut empêcher le détenteur de progresser.

**Seqlock** : l'écrivain incrémente une version (impaire), écrit les données, puis incrémente à nouveau (paire) avec un `release` ; le lecteur lit la version, lit les données, relit la version avec un `acquire` et recommence si elle a changé ou est impaire. **RCU** : le lecteur entre dans une section critique sans verrou, l'écrivain publie une nouvelle version et attend une période de grâce avant de libérer l'ancienne.

**Principe de conception : un écrivain par donnée.** Si un seul thread modifie une structure, il n'y a pas de contention sur cette structure ; les autres la lisent par messages ou par snapshots. Des **compteurs par cœur** (shardés) agrégés hors hot path valent mieux qu'un compteur global atomique.

> 💡 **Idée clé** : un verrou protège un état, un canal transfère une responsabilité, un anneau organise un flux. Choisis l'outil selon le besoin, pas par habitude.

---

## 8.3 Anneau SPSC en pratique

Un anneau **SPSC** (*single-producer, single-consumer*) transmet des messages d'un cœur à un autre **sans verrou**. Ses règles de conception :

- **Capacité puissance de deux** : le modulo devient un masque `idx & (N - 1)`, moins coûteux qu'une division et sans branche. `N = 1024` entrées de 8 octets occupent 8 Kio de données.
- **Indices monotones** (non masqués) : la différence `head - tail` donne le nombre d'éléments, entre 0 et N ; le wrap modulo 2⁶⁴ est sûr tant que la différence reste inférieure à N.
- **`head` et `tail`** : le producteur écrit `head` (release), le consommateur lit `head` (acquire) et écrit `tail` (release), le producteur lit `tail` (acquire). Place-les sur des **lignes différentes** (`alignas(64)`) pour éviter le false sharing.
- **Ordres mémoire** : côté producteur, indices internes en `relaxed`, puis `head.store(n, release)` ; côté consommateur, `head.load(acquire)`, lecture, puis `tail.store(n, release)`.
- **Capacité et convention** : ici la file peut contenir jusqu'à `N` éléments (`h - t == N` signifie plein, `t == h` signifie vide). Une variante à emplacement sentinelle limite la capacité à `N - 1` (`(h + 1) & mask == t` pour plein) : choisis, documente et teste les cas limites (`N = 2`, vide, plein).
- **Backpressure** : quand la file est pleine, le producteur attend, abandonne, compte une perte ou alerte ; il n'écrit jamais par-dessus des données non consommées. **Sauts de séquence** : le consommateur détecte trous et doublons et gère la resynchronisation au-dessus de l'anneau. **Warm-up** : fais tourner la file à vide au démarrage pour chauffer pages, TLB, code et caches, sans laisser de données de test ensuite.

Avec les en-têtes `<array>`, `<atomic>` et `<cstddef>`, la classe s'écrit :

```cpp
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
        if (h - t == N) return false;  // plein
        buf_[h & (N - 1)] = x;
        head_.v.store(h + 1, std::memory_order_release);
        return true;
    }
    bool try_pop(T& x) {
        size_t t = tail_.v.load(std::memory_order_relaxed);
        size_t h = head_.v.load(std::memory_order_acquire);
        if (t == h) return false;      // vide
        x = buf_[t & (N - 1)];
        tail_.v.store(t + 1, std::memory_order_release);
        return true;
    }
};
```

**Lecture pas à pas de l'anneau.**

- `static_assert((N & (N - 1)) == 0, ...)` impose une puissance de deux : le modulo devient le masque `idx & (N - 1)`. Choisis `N` selon la rafale à absorber.
- `struct alignas(64) Index { std::atomic<size_t> v{0}; };` place chaque index atomique sur sa propre ligne de 64 octets. Sans cela, `head_` et `tail_` partageraient probablement la même ligne : chaque publication du producteur invaliderait le cache du consommateur et réciproquement, un false sharing qui dominerait tout le coût de l'anneau.
- `std::array<T, N> buf_` stocke les messages de façon contiguë. Les accès à `buf_` ne sont pas atomiques : c'est la paire `release`/`acquire` sur `head_`/`tail_` qui garantit qu'un emplacement écrit est entièrement visible avant d'être lu. `T` doit être **trivialement copiable** (POD) pour éviter allocation ou code caché ; un pointeur vers un buffer du producteur exige un mécanisme de retour de crédits.
- `try_push` : `head_` est lu en `relaxed` car le producteur est le **seul** à l'écrire ; `tail_` est lu en `acquire` pour voir les libérations du consommateur. `h - t == N` teste le plein ; `buf_[h & (N - 1)] = x` écrit les données ; `head_.store(h + 1, release)` publie l'écriture.
- `try_pop` : `tail_` est lu en `relaxed` car le consommateur est le seul à l'écrire ; `head_` est lu en `acquire` pour voir les données publiées. `t == h` teste le vide ; `x = buf_[t & (N - 1)]` copie le message (si `T` est grand, la copie coûte de la bande passante) ; `tail_.store(t + 1, release)` libère l'emplacement.
- **Pourquoi `relaxed` sur ses propres indices ?** Personne d'autre n'écrit `head_` côté producteur, ni `tail_` côté consommateur : la synchronisation nécessaire est portée par l'`acquire` sur l'index de l'autre côté. Tout passer en `seq_cst` ajouterait des barrières inutiles ; tout passer en `relaxed` casserait la visibilité des données.
- **Piège du wrap et des tailles** : sur une machine 32 bits, `size_t` boucle après 2³² messages ; sur x86-64, après 2⁶⁴, inatteignable à court terme. Le vrai risque est le débordement logique si la condition de plein est mal écrite : vérifie avec un compteur de pertes et un test qui sature volontairement la file.

> ⚠️ **Piège de propriété** : ne copie pas un objet non trivialement copiable de façon non synchronisée. Si `T` contient des pointeurs ou des `std::string`, la propriété et la durée de vie doivent être gérées (transfert de propriété, pool, `std::move` et destruction côté consommateur). Un anneau de descripteurs vers des buffers du producteur exige que le consommateur signale la fin (anneau de retour ou compteur de crédits).

```mermaid
flowchart LR
    P["Producteur<br/>cœur 4"] -->|"écrit buf[h]"| B["buf N éléments<br/>données non atomiques"]
    P -->|"head.store n+1, release"| H["head_<br/>ligne de 64 octets"]
    H -->|"head.load acquire"| C["Consommateur<br/>cœur 6"]
    B -->|"lit buf[t]"| C
    C -->|"tail.store t+1, release"| T["tail_<br/>autre ligne de 64 octets"]
    T -->|"tail.load acquire"| P
    style P fill:#e8f1fb,stroke:#1d4ed8
    style B fill:#fff7e8,stroke:#9a5b06
    style H fill:#e8f7f1,stroke:#047857
    style C fill:#e8f1fb,stroke:#1d4ed8
    style T fill:#e8f7f1,stroke:#047857
```

---

## 8.4 Latence et débit de communication entre cœurs

Quand un cœur écrit une ligne et qu'un autre la lit, le transfert passe par la hiérarchie de cohérence (L1/L2/LLC, interconnect) : la latence est de l'ordre de **quelques dizaines à quelques centaines de nanosecondes** selon les sockets et l'état (M vers S, propriété). Les lignes partagées en écriture créent du trafic et des invalidations : **groupe** les échanges (*batch*) au lieu d'écrire un champ à la fois sur une ligne partagée.

**Le ping-pong.** Un aller-retour entre deux cœurs (chacun incrémente un compteur ou un indice et attend l'autre) mesure la latence de communication :

| Situation | Aller-retour typique | Par sens |
|---|---|---|
| Deux cœurs du même socket, LLC partagée | **100 à 200 ns** | 50 à 100 ns |
| Deux sockets différents | **200 à 400 ns ou plus** | 100 à 200 ns et plus |

Ce coût comprend la propagation de la requête de cohérence, l'accès à la ligne chez le propriétaire, le transfert et la mise à jour des états MESI. Il ne comprend **ni** le traitement applicatif, **ni** le réveil d'un thread endormi, **ni** la copie des données si elles dépassent une ligne.

**Le compromis du batch.** Un flux de messages de 64 octets par élément avec un batch de 8 publie **un seul index pour 512 octets** de données : le coût de cohérence est amorti sur huit messages, mais le premier message du lot attend que les huit soient prêts, ce qui ajoute jusqu'à **sept périodes de production** à sa latence. Un batch trop grand réduit le trafic de cohérence mais augmente la latence de queue ; un batch trop petit multiplie les transferts de ligne et sature l'interconnexion. Mesure séparément le **débit** (en continu) et la **latence** (p50/p99) : un bon débit peut coexister avec une mauvaise queue.

**Placement et topologie.** Place producteur et consommateur sur le **même socket**, idéalement sur le même CCD/LLC ; la communication inter-sockets passe par UPI/Infinity Fabric, plus lente. Évite que les deux threads tournent sur les deux frères SMT du même cœur physique : tu mesurerais la contention de ressources partagées, pas la latence de cohérence. Vérifie dans `lscpu -e` la colonne `CORE`.

**Cache injection** : le producteur écrit dans un buffer que le consommateur va lire ; le matériel transfère la ligne directement au consommateur (snoop) plutôt que de passer par la DRAM. C'est l'avantage du partage de cache par rapport à une communication via DRAM. Attention à ne pas créer de partage d'écriture involontaire.

**`mlock`, `madvise`, placement NUMA** : verrouille les buffers partagés et place-les sur le bon nœud. Un anneau alloué sur le nœud du producteur mais lu par un consommateur distant paie le coût NUMA à chaque échange ; entre deux cœurs du même socket, la donnée reste dans la LLC partagée.

**Mesurer la latence** : pour un aller simple, horodate avec un TSC synchronisé et vérifie synchronisation et stabilité ; attention aux décalages entre sockets et aux migrations. Le ping-pong est plus robuste pour un aller-retour. `perf c2c` révèle les transferts de ligne (`HITM`) et le false sharing.

> ⚠️ **Piège** : les TSC de deux sockets peuvent avoir un décalage ou une dérive. Ne mesure pas un aller simple par différence de TSC entre sockets sans vérifier la synchronisation : préfère un aller-retour ou des timestamps matériels. Et ne mesure pas un ping-pong entre deux threads posés sur le même cœur physique SMT.

---

## 8.5 TP — Mesurer un anneau SPSC

**Objectif** : implémenter un anneau SPSC, mesurer latence et débit entre deux cœurs, et observer l'effet du batch, de la taille et du placement.

**Étape 1 — Correction et référence.** Implémente `SpscRing<uint64_t, 1024>` avec `head`/`tail` alignés (classe ci-dessus). Épingle le producteur sur CPU 4 et le consommateur sur CPU 6, **deux cœurs physiques distincts**. Fais pousser des messages horodatés par le producteur, consommer par le consommateur, et vérifie l'ordre avant de mesurer : une mesure sur un anneau incorrect n'a aucune valeur. Mesure p50/p99/p99.9 et le débit.

**Étape 2 — Taille et batch.** Fais varier la taille (64, 1024, 65536) et le mode (message par message, lots de 8 ou 32). Un grand anneau absorbe mieux les rafales : la latence d'un message arrivant sur une file vide ne change pas, mais la probabilité de file pleine diminue ; en revanche, le temps de séjour moyen augmente si la file se remplit. Un petit anneau exerce une contre-pression rapide et garde les messages récents, mais peut faire perdre des données ou bloquer le producteur.

**Étape 3 — Distance NUMA.** Déplace le consommateur sur l'autre socket (si disponible) et compare. Vérifie `perf c2c` : y a-t-il du `HITM` inattendu sur les lignes de données ou d'index ?

**Étape 4 — Alignement.** Retire `alignas(64)` de `head_` et `tail_`, mesure, puis remets-le. Ajoute un compteur de pertes et vérifie qu'il reste nul en régime nominal.

### Le programme de mesure

Le `main` ci-dessous réutilise la classe `SpscRing` définie en 8.3. Il épingle producteur et consommateur sur deux cœurs (4 et 6 par défaut, à adapter) et vérifie l'ordre des 20 millions de messages pendant qu'il mesure le débit.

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
    SpscRing<uint64_t, 1024> q;   // classe définie en 8.3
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

```bash
g++ -O2 -std=c++20 -pthread -Wall -Wextra -o /tmp/spsc_bench /tmp/spsc_bench.cpp
/tmp/spsc_bench 4 6
/tmp/spsc_bench 4 6
perf c2c record -F 1000 -- taskset -c 4,6 /tmp/spsc_bench 4 6
perf c2c report --stdio
```

> 🛠️ **Commande** : avant de lancer, vérifie la topologie avec `lscpu -e` (colonne `CORE`) et contrôle l'affinité effective avec `taskset -pc <pid>`. Si `perf c2c` échoue (VM, permissions), compare les débits avec et sans alignement via `perf stat`.

### Lecture pas à pas

**Le programme.**

- `SpscRing<uint64_t, 1024> q;` : capacité 1024, puissance de deux ; `q` est construit **avant** les threads, donc déjà alloué (pas d'allocation dans le hot path). Idéalement, fais un warm-up (pousser/consommer quelques messages) avant de chronométrer, surtout pour la latence.
- `constexpr uint64_t total = 20000000ULL;` : volume suffisant pour dépasser le coût de création des threads et stabiliser le débit. Pour la latence, ce volume est trop grand pour stocker chaque échantillon : utilise un histogramme ou un échantillonnage.
- `pin(cpu_prod)` / `pin(cpu_cons)` : `pthread_setaffinity_np` épingle chaque thread. Vérifie que 4 et 6 sont deux cœurs physiques distincts en regardant la colonne `CORE` de `lscpu -e` ; adapte aussi à la topologie NUMA (deux CPU du même socket/CCD coûtent moins cher).
- `while (!q.try_push(i)) {}` : le producteur tourne à vide jusqu'à ce qu'une place se libère (**busy-wait**, backpressure) : il consomme 100 % de son cœur et garde le message prêt. En production, choisis entre attendre, abandonner ou alerter ; ici, l'attente garantit zéro perte et l'ordre vérifiable. Si le consommateur est trop lent, le producteur relit `tail_` en boucle : la mesure est limitée par le consommateur, comportement voulu pour un débit soutenu.
- `if (q.try_pop(v)) { if (v != recu) ordre_ok = false; recu++; }` : le consommateur vérifie l'ordre 0, 1, 2, … jusqu'à `total`. En cas d'erreur, cherche d'abord une barrière (`release`/`acquire`), puis une course ou un dépassement de capacité.
- `std::chrono::steady_clock::now()` encadre les threads : le débit affiché inclut leur création et leur destruction (négligeable sur 20 millions de messages, mais fausserait de petits volumes). Ce chronomètre ne mesure pas la latence par message.
- `printf("messages=... ordre=%s")` : lis d'abord `ordre=ok`, puis le débit. Un débit très élevé avec `ordre=ERREUR` ne signifie rien : c'est un bug de synchronisation. Une forte variation entre deux runs identiques signale du bruit (migrations, fréquence, co-tenants, SMT) ou une contention.

**Les commandes.**

| Commande | Rôle | Ce qu'il faut observer |
|---|---|---|
| `g++ -O2 -std=c++20 -pthread ...` | compile avec threads et atomiques | `-pthread` nécessaire ; `-O2` n'élimine pas les accès atomiques ; corriger tout avertissement avant de mesurer |
| `/tmp/spsc_bench 4 6` (deux fois) | mesure le débit et vérifie l'ordre | stabilité du débit, `ordre=ok` ; fais 5 à 10 runs et note médiane et étendue |
| `perf c2c record -F 1000 -- taskset -c 4,6 ...` | échantillonne les accès cache à 1000 Hz | `HITM` normaux sur `head_`/`tail_` (points de synchronisation) ; `HITM` massifs sur `buf_` = partage involontaire |
| `perf c2c report --stdio` | rapporte les lignes cache chaudes | rechercher les transferts de ligne inattendus |

**Dépannage.**

| Symptôme | Cause probable | Correction |
|---|---|---|
| Messages perdus ou dupliqués | indices mal ordonnés, course, file pleine non gérée | revoir `acquire`/`release`, vérifier la capacité, compter les pertes |
| Latence très élevée ou variable | cœurs distants NUMA, SMT, IRQ, thread préempté | même socket, pas SMT, isoler, épingler, priorité |
| `perf c2c` montre des `HITM` sur un index | `head`/`tail` sur la même ligne, écritures fréquentes | aligner sur 64 octets, séparer les deux indices |
| Le compilateur supprime des accès | `volatile` ou absence d'atomics | `std::atomic`, ordres corrects, `asm volatile` pour les benchmarks |
| Débit plafonné par les branches | trop de tests par message, pas de batch | grouper, prévoir un chemin rapide, réduire les branches |
| Latence d'aller-retour incohérente | TSC non synchronisé, migrations, mesures non appariées | synchroniser/valider le TSC, épingler, mesurer des distributions |

> 💡 **Pour ajouter la latence** : horodate chaque message avec `rdtscp` ou `clock_gettime` avant `try_push` et après `try_pop`, stocke les échantillons dans un tableau pré-alloué ou un histogramme, puis calcule p50/p99/p99.9. Attention au coût de l'horodatage (**~20-30 cycles**) et à la synchronisation des TSC entre cœurs ; pour un aller simple, préfère un ping-pong ou des timestamps matériels. Sépare la boucle de débit et la boucle de latence pour que l'instrumentation ne modifie pas le phénomène mesuré.

---

## 8.6 Les pièges du module 8

| Piège | Réalité |
|---|---|
| « Ça marche sur x86, donc `relaxed` suffit » | le compilateur peut réordonner et ARM/PowerPC exposent le problème ; raisonne selon C++11 |
| « `volatile` protège mon drapeau » | ni atomicité, ni ordre entre threads ; utilise `std::atomic` |
| « Un `std::atomic` rend toute la structure atomique » | il ne protège que l'objet atomique et les accès reliés par *happens-before* |
| « Un compteur atomique global est scalable » | tous les cœurs écrivent la même ligne : invalidations et transferts en série |
| « `head` et `tail` peuvent partager une ligne » | false sharing : chaque publication invalide l'autre côté ; `alignas(64)` obligatoire |
| « Un aller simple se mesure par TSC entre sockets » | décalage et dérive possibles ; préfère un aller-retour ou valide la synchronisation |
| « Un gros batch améliore tout » | il amortit la cohérence mais ajoute jusqu'à 7 périodes de production à la latence du premier message |
| « Un débit énorme prouve que l'anneau est bon » | vérifie d'abord `ordre=ok` et la distribution de latence |

---

## 🧠 Vérifie ta compréhension

1. Pourquoi un `release`/`acquire` est-il nécessaire entre l'écriture des données et la publication d'un index ?

<details><summary>Voir la réponse</summary>

Sans relation *happens-before*, le consommateur pourrait voir l'index avant que les données soient visibles, ou le compilateur/CPU réordonner les accès. `release` publie les écritures précédentes, `acquire` garantit que le consommateur les voit après avoir lu l'index. La synchronisation porte sur la paire `release`/`acquire`, pas sur les données elles-mêmes.

</details>

2. Pourquoi `volatile` ne suffit-il pas pour un drapeau partagé entre threads ?

<details><summary>Voir la réponse</summary>

Parce que `volatile` ne garantit ni atomicité, ni ordonnancement entre threads, ni synchronisation : il empêche seulement certaines optimisations du compilateur (accès matériel, signaux). Il faut `std::atomic` (ou le C équivalent) avec des ordres adaptés.

</details>

3. Pourquoi un anneau MPSC est-il plus difficile qu'un SPSC, et comment éviter cette complexité en HFT ?

<details><summary>Voir la réponse</summary>

Parce que plusieurs producteurs doivent se coordonner pour réserver des emplacements sans se marcher dessus : CAS, ABA, mémoire réutilisée, contention et complexité augmentent. En HFT, on préfère des files SPSC par paire de threads, du sharding ou un unique propriétaire de l'état qui reçoit des messages.

</details>

4. Pourquoi un compteur atomique global peut-il devenir un goulot d'étranglement, et quelle est l'alternative ?

<details><summary>Voir la réponse</summary>

Parce que tous les cœurs écrivent la même ligne de cache, ce qui provoque des invalidations et des transferts à chaque incrément ; le débit s'effondre quand la contention augmente. L'alternative est un compteur par cœur (shardé), agrégé hors du hot path.

</details>

5. Pourquoi `head` et `tail` doivent-ils être sur des lignes différentes ?

<details><summary>Voir la réponse</summary>

Parce que le producteur écrit `head` et le consommateur écrit `tail`. Sur la même ligne, chaque écriture invalide la ligne chez l'autre, créant du false sharing : les deux côtés se disputent la propriété de la ligne au lieu de travailler chacun sur la leur. `alignas(64)` sur chaque index règle le problème.

</details>

6. Que mesure un ping-pong entre cœurs, et que ne mesure-t-il pas ?

<details><summary>Voir la réponse</summary>

Il mesure le coût d'un aller-retour de communication et de cohérence entre deux cœurs (typiquement 100 à 200 ns même socket, 200 à 400 ns ou plus entre sockets). Il ne mesure ni la latence applicative de bout en bout, ni le débit, ni le coût du traitement des messages, ni le réveil d'un thread endormi.

</details>

---

## ✅ Synthèse

- **Cohérence ≠ modèle mémoire** : MESI garantit une valeur cohérente par ligne, mais le compilateur et le CPU peuvent réordonner des accès de lignes différentes ; le contrat C++11 dit ce que tu peux observer.
- **MESI et RFO** : une écriture sur une ligne partagée doit d'abord en obtenir la propriété exclusive et invalider les autres copies ; le **store buffer** explique le réordonnancement store → load de x86-TSO.
- **`release`/`acquire`** pour publier et consommer ; `relaxed` pour les indices internes quand les barrières sont correctement placées ; `seq_cst` seulement quand l'ordre total global est nécessaire. `volatile` n'est pas une primitive de concurrence.
- **Un écrivain par donnée**, et des messages plutôt qu'un état partagé mutable : SPSC par paire de threads, compteurs shardés, agrégation hors hot path.
- **Anneau SPSC** : capacité puissance de deux, indices monotones, `head` et `tail` sur des lignes `alignas(64)` distinctes, `T` trivialement copiable, convention de capacité documentée, backpressure explicite.
- **Communication entre cœurs** : quelques dizaines à quelques centaines de nanosecondes ; ping-pong 100-200 ns même socket, 200-400 ns entre sockets ; même socket/CCD, pas SMT, buffers `mlock` et placés sur le bon nœud.
- **Batch** : 8 messages de 64 octets = 512 octets par publication d'index ; arbitre entre débit de cohérence et latence du premier message. Mesure séparément débit et latence (p50/p99).
- **Preuve** : `ordre=ok` d'abord, puis stabilité sur plusieurs runs, puis `perf c2c` pour les `HITM`. Un débit élevé sur un anneau faux ne vaut rien.

> ✅ **À retenir** : en HFT, la communication inter-cœurs se conçoit comme un **protocole** : qui possède quoi, qui publie quand, avec quel ordre mémoire, et comment on prouve que rien n'a été perdu ni réordonné.
