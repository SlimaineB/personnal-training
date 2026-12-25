# Module 2 — Types, layout et zéro allocation

> **Objectifs**
>
> - Choisir des types de largeur fixe et un layout mémoire explicite pour les messages et structures chaudes.
> - Comprendre padding, alignement, `offsetof`, `static_assert`, endianness et représentations binaires.
> - Concevoir des structures compactes (AoS/SoA, hot/cold) qui tiennent dans les caches.
> - Remplacer les allocations dynamiques du hot path par des arènes, pools et buffers pré-alloués.
> - Maîtriser `std::array`, `std::span`, `std::bit_cast`, `placement new` et les règles de durée de vie.

**Durée** : 4 h · **Prérequis** : bases C/C++ · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

En HFT, le coût d'un accès mémoire dépasse souvent celui de l'instruction elle-même : un accès L1 coûte quelques cycles, un accès DRAM des centaines de cycles, un défaut de page ou un appel à l'allocateur des milliers de cycles avec une queue imprévisible. Le layout des données et la politique d'allocation déterminent donc directement la latence et le déterminisme.

Le **zéro allocation** ne signifie pas « ne jamais allouer » : il signifie **aucune allocation dynamique non bornée pendant le traitement d'un événement critique**. On alloue au démarrage ou lors d'une phase de préparation : buffers réseau, carnets, tables d'ordres, arènes de décodage. Pendant la session, les événements réutilisent ces zones et ne dépendent ni de `malloc` ni du ramasse-miettes (C/C++ n'en a pas, mais `new` et les conteneurs peuvent allouer).

Un autre principe est la **séparation chaud/froid** : les champs lus à chaque message (prix, quantité, identifiant, side) doivent être proches et compacts ; les champs rarement utilisés (commentaire, identifiant de session, timestamp de debug) vont dans une structure annexe ou un tableau séparé. On évite ainsi de charger des lignes de cache inutiles et de gaspiller de la bande passante mémoire.

## 2.1 Types, endianness et contrats binaires

Pour les données du marché et les messages réseau, n'utilisez pas `int`, `long` ou `unsigned` sans certitude sur leur taille. Utilisez `<cstdint>` : `std::uint8_t`, `std::uint16_t`, `std::uint32_t`, `std::uint64_t`, `std::int64_t`. Définissez des unités explicites : centimes, nanosecondes, quantités entières, identifiants d'instrument.

```cpp
#include <cstddef>
#include <cstdint>
#include <cstdio>
#include <type_traits>

struct MarketUpdate {
    std::uint64_t sequence;
    std::uint32_t instrument_id;
    std::uint32_t quantity;
    std::int64_t price_cents;
    std::uint64_t timestamp_ns;
};

static_assert(std::is_trivially_copyable_v<MarketUpdate>);
static_assert(sizeof(MarketUpdate) == 32, "layout attendu: 32 octets");
static_assert(offsetof(MarketUpdate, price_cents) == 16);
static_assert(offsetof(MarketUpdate, timestamp_ns) == 24);

int main() {
    std::printf("sizeof=%zu\n", sizeof(MarketUpdate));
    return 0;
}
```

Le layout dépend de l'ABI et de la plateforme. Si un format réseau impose un ordonnancement ou un endianness précis, définissez un format filaire (`wire format`) documenté et convertissez explicitement. Sur x86-64, les entiers sont généralement little-endian, mais le code portable utilise `std::endian` et des fonctions de conversion ou une sérialisation octet par octet.

```cpp
#include <bit>
#include <cstdint>
#include <cstdio>

static std::uint32_t lire_u32_be(const std::uint8_t* p) {
    return (static_cast<std::uint32_t>(p[0]) << 24) |
           (static_cast<std::uint32_t>(p[1]) << 16) |
           (static_cast<std::uint32_t>(p[2]) << 8) |
           static_cast<std::uint32_t>(p[3]);
}

int main() {
    std::uint8_t buf[4] = {0x00, 0x01, 0xE2, 0x40};
    std::printf("valeur=%u endian_native=%s\n",
                lire_u32_be(buf), std::endian::native == std::endian::little ? "little" : "big");
    return 0;
}
```

N'utilisez pas `reinterpret_cast` d'un buffer `char*` vers une structure si l'alignement n'est pas garanti ou si le compilateur peut supposer l'aliasing strict. Lisez champ par champ avec `std::memcpy` ou découpez les octets, puis validez les bornes avant d'accéder.

## 2.2 Padding, alignement et ordre des champs

Le compilateur insère du padding pour que chaque champ soit aligné sur sa taille naturelle. L'ordre des champs change la taille totale. Placez les champs les plus alignés en premier, ou regroupez-les par taille, puis vérifiez avec `static_assert`.

```cpp
#include <cstdint>
#include <cstdio>

struct Mauvais {
    std::uint8_t side;
    std::uint64_t id;
    std::uint8_t venue;
    std::uint32_t qty;
};

struct Bon {
    std::uint64_t id;
    std::uint32_t qty;
    std::uint8_t side;
    std::uint8_t venue;
};

int main() {
    std::printf("mauvais=%zu bon=%zu\n", sizeof(Mauvais), sizeof(Bon));
    return 0;
}
```

Sur une ABI 64 bits classique, `Mauvais` occupe souvent 32 octets et `Bon` 16. Pour un tableau de millions d'ordres, cela divise par deux la mémoire et les lignes de cache touchées. Utilisez `alignas(64)` sur une structure qui doit occuper une ligne de cache complète (par exemple un compteur par cœur) et vérifiez la taille avec `sizeof`.

## 2.3 AoS, SoA et structures chaudes

En **AoS** (*array of structures*), chaque élément contient tous ses champs. En **SoA** (*structure of arrays*), chaque champ a son propre tableau. AoS est pratique pour traiter un objet complet ; SoA est souvent meilleur quand un traitement ne lit qu'un sous-ensemble de champs ou quand on veut vectoriser.

```cpp
#include <array>
#include <cstdint>
#include <iostream>

struct TickAoS {
    std::uint64_t ts;
    std::int64_t price;
    std::uint32_t qty;
};

struct TicksSoA {
    std::array<std::uint64_t, 4> ts{};
    std::array<std::int64_t, 4> price{};
    std::array<std::uint32_t, 4> qty{};
};

int main() {
    std::array<TickAoS, 4> aos{};
    TicksSoA soa{};
    aos[0] = {1, 10010, 50};
    soa.ts[0] = 1;
    soa.price[0] = 10010;
    soa.qty[0] = 50;
    std::cout << "AoS=" << sizeof(TickAoS) * aos.size()
              << " SoA~=" << sizeof(soa) << "\n";
    return 0;
}
```

Pour un carnet d'ordres, on peut garder un tableau compact de niveaux de prix (prix, quantité, nombre d'ordres) et une structure séparée pour les métadonnées rares. Pour les journaux ou l'audit, stockez les événements dans un ring buffer AoS compact ; pour les calculs vectorisés, préférez SoA.

## 2.4 Arènes, pools et allocation déterministe

Une **arène** est un grand bloc alloué une fois ; chaque allocation incrémente un pointeur et retourne une zone alignée. On ne libère pas individuellement : on réinitialise toute l'arène à la fin d'une phase ou d'un événement. Un **pool** gère des blocs de taille fixe avec une liste libre, utile pour des objets de même taille.

```cpp
#include <cstddef>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <new>
#include <utility>

class Arena {
public:
    explicit Arena(std::size_t taille) : buffer_(static_cast<std::byte*>(std::malloc(taille))), taille_(taille) {
        if (!buffer_) throw std::bad_alloc();
    }
    ~Arena() { std::free(buffer_); }
    Arena(const Arena&) = delete;
    Arena& operator=(const Arena&) = delete;

    template <typename T, typename... Args>
    T* emplace(Args&&... args) {
        const std::size_t align = alignof(T);
        const std::size_t offset = (position_ + align - 1) & ~(align - 1);
        if (offset + sizeof(T) > taille_) {
            throw std::bad_alloc();
        }
        T* objet = new (buffer_ + offset) T(std::forward<Args>(args)...);
        position_ = offset + sizeof(T);
        return objet;
    }

    void reset() noexcept { position_ = 0; }
    std::size_t utilise() const noexcept { return position_; }

private:
    std::byte* buffer_;
    std::size_t taille_;
    std::size_t position_{0};
};

struct Order {
    std::uint64_t id;
    std::int64_t prix;
};

int main() {
    Arena arena(1024);
    for (std::uint64_t i = 0; i < 10; ++i) {
        arena.emplace<Order>(i, static_cast<std::int64_t>(10000 + i));
    }
    std::cout << "utilise=" << arena.utilise() << "\n";
    arena.reset();
    return 0;
}
```

`emplace` utilise le *placement new* et aligne le pointeur. Les objets construits doivent être détruits avant de réutiliser la mémoire s'ils ont un destructeur non trivial (ce n'est pas le cas de `Order`). Dans une arène réelle, stockez aussi une liste de destructeurs ou limitez l'arène à des types triviaux. Pour les performances, pré-allouez avec `mmap`/`mlock`, pré-touchez les pages et surveillez les défauts de page (module 4).

## 2.5 Vues, buffers et objets en place

`std::array` stocke ses éléments directement (pas d'allocation), `std::span` est une vue non propriétaire sur une zone contiguë, `std::string_view` est une vue sur des caractères. Utilisez-les pour les API qui ne possèdent pas les données. Attention à la durée de vie : une vue ne prolonge pas la vie du buffer sous-jacent.

```cpp
#include <array>
#include <cstdint>
#include <iostream>
#include <span>

struct Message {
    std::uint32_t type;
    std::uint32_t length;
    std::array<std::byte, 32> payload{};
};

static std::uint32_t lire_type(std::span<const std::byte> octets) {
    if (octets.size() < 4) return 0;
    return static_cast<std::uint32_t>(octets[0]) |
           (static_cast<std::uint32_t>(octets[1]) << 8) |
           (static_cast<std::uint32_t>(octets[2]) << 16) |
           (static_cast<std::uint32_t>(octets[3]) << 24);
}

int main() {
    Message m{};
    m.type = 7;
    m.length = 4;
    m.payload[0] = std::byte{7};
    std::cout << "type=" << lire_type(std::span<const std::byte>{m.payload.data(), 4}) << "\n";
    return 0;
}
```

Pour convertir entre représentations binaires de même taille, `std::bit_cast<T>` (C++20) est plus sûr que `memcpy`/`reinterpret_cast` quand le type est trivially copyable et de même taille. Vérifiez `sizeof` à la compilation.

## 2.6 TP 2 — Structures compactes et arène d'ordres

**Objectif** : concevoir un modèle d'ordre compact et une arène capable de stocker un million d'ordres sans allocation pendant le traitement.

**Étapes** :

1. Définissez `Order` avec identifiant 64 bits, prix 64 bits signé (centimes), quantité 32 bits, side 8 bits et venue 8 bits. Réordonnez les champs pour obtenir la taille minimale et ajoutez des `static_assert`.
2. Ajoutez un `static_assert(sizeof(Order) == 24)` ou expliquez pourquoi la taille diffère sur votre ABI.
3. Implémentez `Arena::allocate<T>()` avec alignement, compteur d'occupation et calcul du gaspillage ; refusez une allocation qui dépasse la capacité sans lancer d'exception dans le hot path (retournez `nullptr`).
4. Créez un tableau de 1 000 000 d'ordres via l'arène et mesurez le temps d'initialisation, puis le temps d'insertion de 100 000 ordres par un pool fixe.
5. Comparez avec `std::vector<Order>` qui grandit dynamiquement : nombre d'allocations, temps, taille mémoire, nombre de défauts de page (`/usr/bin/time -v`).
6. Ajoutez un test qui vérifie l'alignement (`reinterpret_cast<std::uintptr_t>(ptr) % alignof(T) == 0`) et les bornes.

**Critères de réussite** : aucune allocation dynamique après l'initialisation de l'arène ; assertions de layout documentées ; rapport avec mesures avant/après et limites (CPU, cache chaud, charge).

## 2.7 Vérifiez votre compréhension

1. Pourquoi `reinterpret_cast` d'un buffer réseau vers une `struct` peut-il être un comportement indéfini ?
2. Quels sont les avantages et inconvénients d'un tableau SoA pour un carnet d'ordres ?
3. Pourquoi une arène n'a-t-elle pas besoin de libérer chaque objet ?
4. Quand un `std::span` devient-il dangereux ?
5. Pourquoi `static_assert` est-il préférable à un commentaire pour un layout binaire ?

**Éléments de réponse**

1. Alignement insuffisant, aliasing strict, accès à des champs non initialisés ou représentation invalide (booléen, pointeur) : le comportement n'est pas garanti. Lisez avec `memcpy` ou découpez les octets.
2. SoA améliore la localité et la vectorisation des traitements par champ, mais complique les accès par objet complet et le code générique. AoS est plus simple pour un événement traité en bloc.
3. Les objets alloués dans l'arène ont une durée de vie liée à la phase ; on détruit ou réinitialise en bloc. C'est valable pour des types triviaux ou avec destruction explicite.
4. Quand le buffer sous-jacent est détruit, réalloué ou réutilisé avant la fin de vie de la vue ; `span` ne possède pas la mémoire.
5. Une assertion de compilation échoue immédiatement si le layout change, tandis qu'un commentaire peut devenir faux sans alerte.
