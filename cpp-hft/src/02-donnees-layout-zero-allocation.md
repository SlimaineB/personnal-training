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

**Prérequis et vocabulaire.** Il faut savoir lire les types de largeur fixe (`std::uint32_t`), un pointeur, un tableau, une `struct` et une ligne de compilation (`g++ -std=c++20`). Vocabulaire du module : *layout* (disposition des octets d'un objet), *alignement* (contrainte d'adresse multiple d'une puissance de deux), *padding* (octets inutilisés insérés entre ou après les champs), *endianness* (ordre des octets d'un entier en mémoire), *représentation filaire* (*wire format*, format documenté échangé sur le réseau), *AoS*/*SoA* (tableau de structures / structure de tableaux), *arène* (grand bloc pré-alloué dont on découpe des objets), *pool* (réserve de blocs de taille fixe), *placement new* (construction d'un objet dans une zone mémoire déjà allouée), `std::span`/`std::string_view` (vues non propriétaires), *trivially copyable* (type qu'on peut copier octet par octet et relire après `memcpy`), `std::bit_cast` (réinterprétation sûre entre types de même taille) et *alias strict* (*strict aliasing*, règle interdisant de lire un objet via un pointeur d'un type incompatible). Le module 1 a installé le build ; ce module installe la **lecture de la mémoire**.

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

**Lecture guidée du bloc.** `#include <type_traits>` fournit `std::is_trivially_copyable_v<T>` : un type est trivialement copiable s'il n'a ni constructeur/destructeur virtuel ni membre non trivial, et qu'on peut le copier avec `memcpy` puis le relire sans risque. Les quatre `static_assert` sont évalués **à la compilation** : si l'ABI change, le build échoue immédiatement au lieu de corrompre un protocole. Dans `MarketUpdate`, les offsets attendus sur une ABI 64 bits classique sont `sequence=0`, `instrument_id=8`, `quantity=12`, `price_cents=16`, `timestamp_ns=24`, sans padding caché, soit 32 octets : les champs sont déjà rangés du plus aligné au moins aligné. `offsetof(Type, membre)` exige un type standard-layout et rend un `std::size_t` en octets. `std::printf("sizeof=%zu\n", ...)` affiche la taille ; le programme rend `sizeof=32`, sans dépendre du moment d'exécution pour les assertions.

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

**Lecture guidée.** `lire_u32_be(const std::uint8_t* p)` lit un entier 32 bits **big-endian** : `p[0]` est l'octet de poids fort. Chaque `p[i]` a le type `std::uint8_t` (8 bits) ; on le convertit en `std::uint32_t` avant de le décaler, sinon la promotion et le décalage se feraient sur un type trop étroit. `(... << 24) | (... << 16) | (... << 8) | ...` recompose l'entier dans l'ordre réseau. Pour le buffer `{0x00, 0x01, 0xE2, 0x40}`, la valeur est `0x0001E240 = 123456`. `std::endian::native == std::endian::little` est une constante de compilation : le programme affiche `little` sur x86-64. `std::printf` reçoit `lire_u32_be(buf)` (un `uint32_t`, affiché avec `%u`) et la chaîne `little` avec `%s`.

**Résultat attendu sur x86-64.**

```text
valeur=123456 endian_native=little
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

**Lecture guidée.** Dans `Mauvais`, `side` est à l'offset 0, puis 7 octets de padding placent `id` (aligné sur 8) à l'offset 8 ; `venue` est à l'offset 16, puis 3 octets de padding placent `qty` (aligné sur 4) à l'offset 20 ; la structure est complétée à 24 octets pour que sa taille soit un multiple de son alignement (8). Dans `Bon`, `id` est à 0, `qty` à 8, `side` à 12, `venue` à 13, et 2 octets de padding final donnent 16 octets. Le programme affiche donc :

```text
mauvais=24 bon=16
```

Sur une ABI 64 bits classique, `Mauvais` occupe 24 octets et `Bon` 16 (et non 32 : le padding est celui calculé ci-dessus). Pour un tableau de millions d'ordres, cela divise par deux la mémoire et les lignes de cache touchées. Utilisez `alignas(64)` sur une structure qui doit occuper une ligne de cache complète (par exemple un compteur par cœur) et vérifiez la taille avec `sizeof` et `static_assert`. Attention : ajouter `alignas(64)` à un type aligne chaque instance sur 64 octets et arrondit sa taille à un multiple de 64 ; ne l'appliquez pas à un élément de tableau chaud sans mesurer le gaspillage mémoire.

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

**Lecture guidée.** `TickAoS` contient les trois champs d'un tick côte à côte : `ts` (offset 0, 8 octets), `price` (offset 8, 8 octets), `qty` (offset 16, 4 octets), puis 4 octets de padding final, soit 24 octets par tick. `std::array<TickAoS, 4>` en stocke 4 contigus : `sizeof(TickAoS) * 4 = 96`. `TicksSoA` n'a que des `std::array` de taille 4 : `ts` occupe 32 octets, `price` 32, `qty` 16, soit 80 octets au total, et chaque tableau est contigu séparément. `aos[0] = {1, 10010, 50};` affecte un agrégat complet ; `soa.ts[0] = 1;` n'écrit qu'un champ, sans toucher les tableaux `price` ou `qty` voisins. Le programme affiche :

```text
AoS=96 SoA~=80
```

Le `~` rappelle que SoA n'est pas toujours plus petit : ici il évite le padding de `qty` et permet à une boucle qui ne lit que les prix de ne parcourir que 32 octets contigus. En revanche, mettre à jour un tick complet demande d'accéder à trois tableaux distincts, donc à trois flux mémoire si les tableaux sont grands ; choisissez selon le motif d'accès dominant.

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

**Lecture guidée.** Le constructeur `Arena(std::size_t taille)` réserve un bloc de `taille` octets avec `std::malloc` et stocke le pointeur sous forme `std::byte*` : `std::byte` est le type C++17 d'un octet brut, sur lequel on peut faire de l'arithmétique sans ambiguïté de type. Si l'allocation rend `nullptr`, il lance `std::bad_alloc` ; le destructeur appelle `std::free`. `Arena(const Arena&) = delete;` et `operator=` supprimé interdisent la copie : deux arènes ne doivent pas posséder le même bloc et le libérer deux fois. `emplace<T>(Args&&... args)` est un template variadic : `Args&&...` reçoit les arguments à transmettre au constructeur de `T`, et `std::forward<Args>(args)...` préserve leur catégorie (lvalue/rvalue) pour éviter des copies inutiles. L'alignement se calcule par `(position_ + align - 1) & ~(align - 1)` : `align` est une puissance de deux (`alignof(T)`), donc on arrondit `position_` au multiple supérieur ou égal ; le contrôle `offset + sizeof(T) > taille_` refuse proprement au lieu d'écrire hors du bloc. `new (buffer_ + offset) T(...)` est un **placement new** : il construit un objet `T` à l'adresse exacte déjà réservée, sans appeler `malloc`. Enfin `position_ = offset + sizeof(T)` avance le curseur. `Order` contient deux `std::uint64_t`/`std::int64_t`, soit 16 octets sans padding ; 10 objets occupent 160 octets alignés. `arena.reset()` ramène `position_` à 0 sans détruire individuellement : c'est licite seulement parce que `Order` est trivialement destructible. Si `T` avait un destructeur non trivial (par exemple `std::string`), il faudrait appeler explicitement `objet->~T()` avant de réutiliser la zone.

**Résultat attendu.**

```text
utilise=160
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

**Lecture guidée.** `struct Message` regroupe un en-tête (`type`, `length`) et une charge utile de 32 octets `std::array<std::byte, 32> payload{}` : le tableau est **dans** l'objet, aucune allocation séparée. `m.type = 7;` écrit l'en-tête, `m.payload[0] = std::byte{7};` écrit le premier octet de la charge. `std::span<const std::byte>{m.payload.data(), 4}` construit une vue non propriétaire sur les 4 premiers octets du tableau : le pointeur vient de `data()` et la taille est explicite. `lire_type` vérifie d'abord `octets.size() < 4`, puis recompose un `uint32_t` little-endian (`octets[0]` en poids faible, `octets[3] << 24` en poids fort) ; chaque `octets[i]` est converti explicitement en `std::uint32_t` pour que le décalage soit défini. Comme seul `payload[0]` vaut 7 et que les autres octets sont nuls, le résultat est 7. La vue ne possède rien : si `m` était détruit avant la fin de l'appel, `octets` deviendrait pendante.

**Résultat attendu.**

```text
type=7
```

Pour convertir entre représentations binaires de même taille, `std::bit_cast<T>` (C++20) est plus sûr que `memcpy`/`reinterpret_cast` quand le type est trivially copyable et de même taille. Vérifiez `sizeof` à la compilation.

```cpp
#include <bit>
#include <cstdint>
#include <iostream>

int main() {
    constexpr std::uint32_t bits = 0x3F800000u; // encodage IEEE-754 de 1.0f
    static_assert(sizeof(float) == sizeof(std::uint32_t));
    const float valeur = std::bit_cast<float>(bits);
    std::cout << valeur << " " << std::bit_cast<std::uint32_t>(valeur) << "\n";
    return 0;
}
```

**Lecture guidée.** `0x3F800000u` est le motif binaire du flottant `1.0f` en IEEE-754 simple précision. `std::bit_cast<float>(bits)` copie les 32 bits tels quels dans un `float` ; le `static_assert` garantit à la compilation que les deux types ont la même taille. `std::bit_cast<std::uint32_t>(valeur)` fait l'opération inverse et rend `1065353216` en décimal. Contrairement à un `reinterpret_cast` sur un pointeur, `bit_cast` produit une **valeur** (pas de pointeur aliasant) et exige des types trivially copyable : c'est la façon lisible et sans comportement indéfini de lire un motif de bits. Utilisez-la pour des encodages documentés (IEEE-754, registres matériels), jamais pour violer les règles d'un type non trivial.

**Résultat attendu.**

```text
1 1065353216
```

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
