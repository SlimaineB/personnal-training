# Module 7 — Décodage binaire, carnet et risque

> **Objectifs**
>
> - Décoder un flux binaire de marché sans allocation, avec vérification des bornes et de l'endianness.
> - Détecter et traiter gaps, doublons et messages hors ordre.
> - Concevoir un carnet d'ordres compact et prévisible en mémoire.
> - Implémenter un portail de risque pré-trade et un kill switch testable.
> - Garantir la réconciliation et l'idempotence des décisions.

**Durée** : 5 h · **Prérequis** : modules 2, 4 et 5 · **TP associé** : TP 6.

## 7.0 Comprendre les concepts

**Prérequis et vocabulaire.** Il faut savoir lire les types de largeur fixe, les opérateurs bitwise, un buffer d'octets, `std::span`, les structures et les classes (modules 2, 3 et 5). Vocabulaire : *message filaire* (suite d'octets échangée sur le réseau, décrite par un format), *endianness* (ordre des octets), *parseur* (fonction qui transforme des octets en structure validée), *zéro-copie* (lire les champs sans recopier tout le message), *validation* (vérifier bornes, longueurs, valeurs avant usage), *séquence* (numéro croissant attribué par la source), *gap* (trou dans les séquences reçues), *doublon* (même séquence reçue deux fois), *réordonnancement* (buffer temporaire pour remettre dans l'ordre), *snapshot* (état complet à un instant), *carnet d'ordres* (*order book*), *niveau* (prix et quantité agrégée), *top-of-book* (meilleur bid et meilleur ask), *croisement* (bid ≥ ask), *risque pré-trade* (contrôles avant l'envoi d'un ordre), *kill switch* (interrupteur d'arrêt d'urgence) et *réconciliation* (comparer l'état local à l'état réel). Le module 6 a fourni les octets ; ce module les transforme en **état métier** : carnet, décisions et risque.

Un message de marché est une structure binaire envoyée par la bourse ou un fournisseur : en-tête (type, longueur, séquence), identifiant d'instrument, prix, quantité, côté, horodatage. Les formats réels (SBE, ITCH, OUCH, FIX binaire, protocoles propriétaires) varient, mais les principes sont stables : **ne pas faire confiance à l'entrée**, lire champ par champ, valider la longueur et les plages, et traiter le message dans un budget constant.

Le carnet d'ordres est l'état dérivé du flux : pour chaque instrument, les niveaux d'achat et de vente triés par prix, avec les quantités agrégées. Les opérations sont nombreuses et doivent être rapides : mise à jour d'un niveau, ajout/suppression d'un ordre, calcul du meilleur bid/ask, détection de croisement. Une structure de données mal choisie (par exemple `std::map` avec allocation par niveau) introduit des allocations, des pointeurs et des sauts mémoire incompatibles avec un hot path déterministe.

Le **risque pré-trade** vérifie chaque ordre avant émission : limites de position, notionnel, débit, prix, kill switch, instrument autorisé. Un contrôle de risque doit être local, borné et testé, et ne doit jamais dépendre d'une allocation ou d'un verrou non borné. Enfin, la **réconciliation** compare l'état local (positions, ordres ouverts, séquences) à l'état de la bourse ou du broker ; elle doit être idempotente et reproductible après incident.

## 7.1 Décodage zéro-copie et validation

Définissez un format filaire explicite. Exemple pédagogique : chaque message commence par `[type:u8][flags:u8][len:u16 BE][seq:u64 BE]`, suivi d'une charge utile de `len` octets. Pour un message de marché, la charge contient `symbol:u32 BE`, `bid:int64 BE`, `bid_qty:u32 BE`, `ask:int64 BE`, `ask_qty:u32 BE`. Les prix sont en centimes, les quantités en unités entières.

```cpp
#include <array>
#include <cstdint>
#include <iostream>
#include <span>
#include <string_view>

enum class ParseError { Ok, TooShort, BadLength, UnknownType, InvalidValue };

struct MarketUpdate {
    std::uint32_t symbol;
    std::int64_t bid;
    std::uint32_t bid_qty;
    std::int64_t ask;
    std::uint32_t ask_qty;
    std::uint64_t seq;
};

static std::uint16_t u16be(const std::uint8_t* p) {
    return static_cast<std::uint16_t>((static_cast<std::uint16_t>(p[0]) << 8) | p[1]);
}
static std::uint32_t u32be(const std::uint8_t* p) {
    return (static_cast<std::uint32_t>(p[0]) << 24) | (static_cast<std::uint32_t>(p[1]) << 16) |
           (static_cast<std::uint32_t>(p[2]) << 8) | p[3];
}
static std::uint64_t u64be(const std::uint8_t* p) {
    std::uint64_t v = 0;
    for (int i = 0; i < 8; ++i) v = (v << 8) | p[i];
    return v;
}
static std::int64_t i64be(const std::uint8_t* p) {
    return static_cast<std::int64_t>(u64be(p));
}

static ParseError parse_update(std::span<const std::uint8_t> bytes, MarketUpdate& out) {
    if (bytes.size() < 12) return ParseError::TooShort;
    const std::uint8_t type = bytes[0];
    const std::uint16_t len = u16be(bytes.data() + 2);
    if (bytes.size() < 12 + static_cast<std::size_t>(len)) return ParseError::BadLength;
    if (type != 1 || len != 28) return ParseError::UnknownType;
    const std::uint8_t* p = bytes.data() + 12;
    out.seq = u64be(bytes.data() + 4);
    out.symbol = u32be(p);
    out.bid = i64be(p + 4);
    out.bid_qty = u32be(p + 12);
    out.ask = i64be(p + 16);
    out.ask_qty = u32be(p + 24);
    if (out.bid <= 0 || out.ask <= 0 || out.bid >= out.ask) return ParseError::InvalidValue;
    return ParseError::Ok;
}

int main() {
    const std::array<std::uint8_t, 40> buffer{
        1, 0, 0, 28, 0, 0, 0, 0, 0, 0, 0, 7,
        0, 0, 0, 42, 0, 0, 0, 0, 0, 0, 0x27, 0x10,
        0, 0, 0, 100, 0, 0, 0, 0, 0, 0, 0x27, 0x11,
        0, 0, 0, 200};
    MarketUpdate u{};
    auto err = parse_update(buffer, u);
    std::cout << static_cast<int>(err) << " seq=" << u.seq
              << " bid=" << u.bid << " ask=" << u.ask << "\n";
    return 0;
}
```

Attention : l'exemple ci-dessus ne lit que 28 octets de charge utile alors que le buffer contient 40 octets et que la structure de charge décrite fait 4 + 8 + 4 + 8 + 4 = 28 ; vérifiez les tailles et les offsets avec des tests. En production, un parseur doit vérifier `len` avant chaque lecture, gérer les versions de protocole et rejeter proprement les messages inconnus. N'utilisez pas de cast direct sur le buffer sans garantie d'alignement.

**Lecture guidée du parseur.** Les includes sont explicites : `<array>` pour le buffer de test, `<cstdint>` pour les largeurs fixes, `<span>` pour la vue d'octets, `<string_view>` et `<iostream>` pour l'affichage. `enum class ParseError { Ok, TooShort, BadLength, UnknownType, InvalidValue };` est une énumération **fortement typée** : ses valeurs ne se convertissent pas implicitement en entier, et on compare `err == ParseError::Ok`. `struct MarketUpdate` regroupe la sortie décodée ; `parse_update` la remplit par référence (`MarketUpdate& out`) et rend un `ParseError`, ce qui évite toute allocation. Les fonctions `u16be`, `u32be`, `u64be` lisent un entier **big-endian** octet par octet : `p[0]` est le poids fort, chaque `p[i]` est promu en entier non signé assez large avant décalage, puis recomposé par `|`. `i64be` convertit le motif 64 bits non signé en signé ; sur deux-complémentaire (x86-64) c'est le comportement attendu pour les prix signés, mais la conversion d'un `uint64_t` hors plage signée est en pratique la réinterprétation du motif. `parse_update` vérifie d'abord qu'il y a au moins 12 octets d'en-tête (`if (bytes.size() < 12) return TooShort`), lit `type = bytes[0]` et `len = u16be(bytes.data() + 2)`, puis vérifie que la charge utile annoncée tient dans la vue (`bytes.size() < 12 + len`) **avant** de lire le moindre octet de charge : c'est la règle d'or d'un parseur contre un flux hostile. Il vérifie ensuite `type == 1 && len == 28` : `type` inconnu ou longueur inattendue sont des erreurs distinctes ; en production on accepterait peut-être d'autres types/versions. `const std::uint8_t* p = bytes.data() + 12;` place un pointeur sur le début de la charge ; `out.seq = u64be(bytes.data() + 4)` lit la séquence dans l'en-tête, puis `out.symbol = u32be(p)`, `out.bid = i64be(p + 4)`, `out.bid_qty = u32be(p + 12)`, `out.ask = i64be(p + 16)`, `out.ask_qty = u32be(p + 24)` lisent les offsets 0, 4, 12, 16, 24 de la charge ; le commentaire sur les tailles est essentiel : les offsets sont en **octets**, pas en champs. Enfin la validation métier `bid <= 0 || ask <= 0 || bid >= ask` rejette les prix non positifs et un carnet croisé (bid ≥ ask). Dans `main`, le buffer de 40 octets contient l'en-tête (`1, 0, len=28`, séquence `7`) puis la charge (`symbol=42`, `bid=0x2710=10000`, `bid_qty=100`, `ask=0x2711=10001`, `ask_qty=200`). L'analyse réussit (`ParseError::Ok` vaut `0`), le programme affiche :

```text
0 seq=7 bid=10000 ask=10001
```

Un parseur réel doit aussi rejeter les tailles non conformes, vérifier la cohérence de la longueur avec la taille du datagramme, gérer la version et les drapeaux, refuser les messages tronqués et ne jamais lire hors de `span` (ASan/UBSan en test). Utilisez un `span<const std::uint8_t>` plutôt qu'un `const uint8_t*` + taille : vous ne pouvez pas vous tromper de longueur, et les sous-vues (`bytes.subspan(...)`) rendent les bornes visibles.

## 7.2 Séquences, gaps et réordonnancement

Chaque flux possède un numéro de séquence attendu. Les cas à tester :

- **doublon** : séquence déjà traitée ; ignorer sans réappliquer l'effet.
- **gap** : séquence reçue supérieure à l'attendue ; mettre de côté un buffer borné, demander la retransmission ou un snapshot, marquer le carnet incomplet.
- **hors ordre** : séquence inférieure mais nouvelle ; décider si on ignore (souvent) ou si on bufferise selon le protocole.
- **saut de session** : reset de séquence ; réinitialiser l'état et recharger un snapshot.
- **perte prolongée** : ne jamais bloquer indéfiniment ; passer en état dégradé et alerter.

Le buffer de réordonnancement doit avoir une taille maximale et une politique claire quand il est plein : rejeter le plus ancien, marquer l'instrument incomplet ou déclencher une resynchronisation. Ne laissez jamais une structure grandir sans borne dans un flux externe.

## 7.3 Carnet compact et tables plates

Pour un instrument, un carnet peut être représenté par un tableau de niveaux de prix triés ou par un index par prix. Pour les meilleurs bid/ask et les quelques niveaux proches, un tableau contigu de `Level { int64_t price; uint32_t qty; uint32_t orders; }` est simple et local. Pour un carnet complet avec des milliers d'ordres, une table ouverte (open addressing) de `Order` indexée par identifiant et un arbre/segment de niveaux de prix évitent les allocations par ordre.

```cpp
#include <algorithm>
#include <array>
#include <cstdint>
#include <iostream>

struct Level {
    std::int64_t price{0};
    std::uint32_t qty{0};
};

class TopBook {
public:
    void set_bid(std::int64_t price, std::uint32_t qty) {
        if (price <= 0) return;
        best_bid_ = {price, qty};
    }
    void set_ask(std::int64_t price, std::uint32_t qty) {
        if (price <= 0) return;
        best_ask_ = {price, qty};
    }
    bool crossed() const {
        return best_bid_.price > 0 && best_ask_.price > 0 && best_bid_.price >= best_ask_.price;
    }
    const Level& bid() const noexcept { return best_bid_; }
    const Level& ask() const noexcept { return best_ask_; }
private:
    Level best_bid_{};
    Level best_ask_{};
};

int main() {
    TopBook book;
    book.set_bid(10025, 300);
    book.set_ask(10050, 200);
    std::cout << "bid=" << book.bid().price << " ask=" << book.ask().price
              << " croise=" << book.crossed() << "\n";
    return 0;
}
```

**Lecture guidée du carnet compact.** `struct Level` ne contient que deux champs utiles (`price` signé 64 bits, `qty` non signé 32 bits), initialisés à zéro par `{}` ; sa taille est 16 octets (8 + 4 + 4 padding final pour aligner sur 8). `class TopBook` cache `best_bid_` et `best_ask_`, deux `Level` (pas d'allocation, tout sur la pile de l'objet). `set_bid` et `set_ask` vérifient `price <= 0` et ignorent silencieusement une mise à jour invalide ; en production, il faut plutôt retourner une erreur ou compter les rejets pour ne pas masquer un flux corrompu. `best_bid_ = {price, qty};` utilise l'affectation d'un agrégat `Level` ; le second `{...}` est une liste d'initialisation. `crossed() const` vérifie que les deux côtés sont présents (`price > 0`) et que `best_bid_.price >= best_ask_.price` ; un carnet croisé est normalement impossible sur un marché sain et doit déclencher une alerte ou un mode dégradé. `const Level& bid() const noexcept` rend une référence const au niveau, sans copie ; `noexcept` garantit qu'un diagnostic ne lance pas d'exception. Dans `main`, `set_bid(10025, 300)` puis `set_ask(10050, 200)` ; `10025 < 10050`, donc `crossed()` rend `false` (`0`). Le programme affiche :

```text
bid=10025 ask=10050 croise=0
```

Ce `TopBook` est volontairement minimum : il n'y a ni profondeur, ni suppression de niveau, ni contrôle de quantité nulle, ni plusieurs instruments. Un carnet réel doit gérer les mises à jour de quantité, les suppressions, les ajouts d'ordres au même prix, les niveaux vides et les snapshots. Pour un haut débit, évitez les `std::map` et les allocations par mise à jour ; pré-allouez les niveaux et utilisez des indices/identifiants plutôt que des pointeurs. Testez toujours le croisement du carnet et les invariants (quantités non négatives, prix strictement positifs, bid < ask ou carnet croisé intentionnel).

## 7.4 Risque pré-trade, kill switch et réconciliation

Un portail de risque minimal vérifie :

- instrument autorisé et côté valide ;
- quantité > 0 et <= limite par ordre ;
- prix dans une plage plausible (limite de variation) ;
- position courante + ordre <= limite de position ;
- notionnel <= limite de notionnel ;
- débit d'ordres <= limite par seconde ;
- kill switch inactif ;
- version du carnet/état valide (pas de gap non résolu).

```cpp
#include <cstdint>
#include <iostream>

enum class RiskDecision { Accept, Reject };

struct RiskLimits {
    std::int64_t max_position = 10000;
    std::int64_t max_notional_cents = 1'000'000'000;
    std::uint32_t max_order_qty = 5000;
};

struct RiskState {
    bool kill_switch = false;
    std::int64_t position = 0;
};

static RiskDecision check_order(const RiskLimits& limits, const RiskState& state,
                                std::uint32_t qty, std::int64_t price_cents) {
    if (state.kill_switch) return RiskDecision::Reject;
    if (qty == 0 || qty > limits.max_order_qty) return RiskDecision::Reject;
    if (price_cents <= 0) return RiskDecision::Reject;
    const std::int64_t notionnel = static_cast<std::int64_t>(qty) * price_cents;
    if (notionnel > limits.max_notional_cents) return RiskDecision::Reject;
    if (state.position + static_cast<std::int64_t>(qty) > limits.max_position) {
        return RiskDecision::Reject;
    }
    return RiskDecision::Accept;
}

int main() {
    RiskLimits limits{};
    RiskState state{};
    std::cout << (check_order(limits, state, 100, 15025) == RiskDecision::Accept)
              << (check_order(limits, state, 0, 15025) == RiskDecision::Reject) << "\n";
    return 0;
}
```

**Lecture guidée du portail de risque.** `enum class RiskDecision { Accept, Reject };` rend la décision explicite et typée. `struct RiskLimits` contient les limites avec des initialiseurs par défaut ; `RiskLimits limits{};` en `main` active ces valeurs (`max_position = 10000`, `max_notional_cents = 1'000'000'000`, `max_order_qty = 5000`) au lieu de les laisser indéfinies. `RiskState` porte l'état mutable (`kill_switch` faux, `position` nulle). `check_order(const RiskLimits& limits, const RiskState& state, std::uint32_t qty, std::int64_t price_cents)` reçoit les limites et l'état en **références const** (pas de copie, pas de modification), la quantité et le prix par valeur. Les contrôles s'enchaînent du plus simple au plus coûteux : d'abord `state.kill_switch` (priorité absolue), puis `qty == 0 || qty > limits.max_order_qty`, puis `price_cents <= 0`, puis le calcul du notionnel `static_cast<std::int64_t>(qty) * price_cents`. Le cast de `qty` en `int64_t` **avant** la multiplication est indispensable : sinon `qty * price_cents` mélangerait non signé 32 bits et signé 64 bits et pourrait déborder ou convertir de façon surprenante. Le contrôle de position `state.position + qty > max_position` suppose une position acheteuse positive ; un vrai portail traite les deux côtés, les positions négatives et les ordres de vente qui réduisent la position. Le code ne vérifie pas explicitement un dépassement de `position + qty`, ce qu'il faudrait garantir par des limites cohérentes ou une détection. Dans `main`, le premier appel `(qty=100, prix=15025)` donne un notionnel de `1 502 500` inférieur à `1 000 000 000`, une position résultante de `100 <= 10000`, et rend `Accept` (`true`) ; le second avec `qty=0` rend `Reject` (`false`). Comme `std::cout` affiche les `bool` sans `std::boolalpha`, la sortie est :

```text
10
```

Le kill switch doit être testé périodiquement et en conditions réelles : il doit bloquer les nouveaux ordres tout en permettant les annulations et la réconciliation. Un ordre déjà envoyé peut être en vol : le risque doit être idempotent et l'état réconcilié auprès de la bourse. Les erreurs de risque doivent être journalisées de manière bornée (compteurs, échantillonnage) sans jamais bloquer le hot path.

## 7.5 TP 6 — Parseur, carnet et portail de risque

**Objectif** : construire un pipeline complet, sans allocation pendant le traitement, qui lit un flux binaire synthétique, met à jour un carnet et vérifie les ordres.

1. Définissez un format binaire documenté pour deux types de messages : mise à jour de carnet (`type=1`) et fin de session (`type=2`). Utilisez des entiers big-endian et des longueurs explicites.
2. Écrivez un parseur qui prend `std::span<const std::uint8_t>`, valide la taille et les champs, retourne une erreur typée et ne fait aucune allocation.
3. Générez un flux de test de 100 000 messages contenant des doublons, des gaps, un message tronqué et des prix invalides ; vérifiez que le parseur ne lit jamais hors bornes (ASan/UBSan).
4. Implémentez un carnet compact pour un instrument (top-of-book et au moins 5 niveaux), gérez les mises à jour et les gaps ; exposez l'état `incomplete` si nécessaire.
5. Ajoutez un portail de risque avec limites de quantité, position, notionnel et kill switch. Testez chaque rejet et vérifiez que le kill switch laisse passer les annulations.
6. Écrivez un test de rejeu déterministe : même flux + même snapshot => même état final et mêmes décisions. Mesurez le temps par message et la queue de latence.

**Critères de réussite** : parseur sans allocation, aucune lecture hors bornes, séquences/gaps correctement traités, carnet cohérent après chaque message, décisions de risque reproductibles, rapport de mesures avec nombre de messages, p50/p99/max et limites.

## 7.6 Vérifiez votre compréhension

1. Pourquoi faut-il valider la longueur avant de lire un champ d'un message binaire ?
2. Pourquoi un doublon de séquence ne doit-il pas être réappliqué au carnet ?
3. Quelle est la différence entre un gap comblé par un buffer et un carnet déclaré incomplet ?
4. Pourquoi une allocation dans le parseur peut-elle créer un pic de latence ?
5. Pourquoi le kill switch doit-il autoriser les annulations et la réconciliation ?

**Éléments de réponse**

1. Le message vient d'un flux externe potentiellement corrompu ou malveillant ; lire au-delà de la longueur déclarée provoque un accès hors borne ou un comportement indéfini.
2. Le message a déjà modifié l'état ; le réappliquer doublerait la quantité ou corromprait les niveaux. Il faut mémoriser les séquences traitées.
3. Un buffer de réordonnancement comble un petit écart dans l'ordre d'arrivée ; au-delà de sa capacité ou après une perte, l'état peut être incomplet et nécessite un snapshot/resynchronisation.
4. L'allocateur peut prendre un verrou, provoquer un défaut de page ou une compaction ; son coût est variable et non borné, donc incompatible avec un budget de latence déterministe.
5. Bloquer les annulations empêcherait de réduire le risque et laisserait des ordres ouverts ; la réconciliation est nécessaire pour connaître l'état réel après incident.
