# Annexe E : Corrigés des TP, ateliers et examen

<!-- ESSENTIEL:DEBUT -->
## En bref

Les corrigés donnent les résultats attendus et les points clés d'analyse. - Pour les exercices ouverts, plusieurs réponses sont acceptables si elles sont justifiées, cohérentes avec les définitions et mesurables.
- Les exemples de code sont des squelettes pédagogiques : complétez les tests, la gestion d'erreurs et la configuration avant tout usage réel.
- Aucun exemple ne doit être connecté à une bourse réelle ni utilisé pour envoyer des ordres réels.

## Parcours du chapitre

- E.1 Repères pour les TP
- E.2 Corrigé du QCM de l'examen
- E.3 Questions courtes
- E.4 Partie 3 : Décodage et validation
- E.5 Partie 4 : Risque et concurrence
- E.6 Partie 5 : DevOps, build et diagnostic
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Les corrigés donnent les résultats attendus et les points clés d'analyse.

- Pour les exercices ouverts, plusieurs réponses sont acceptables si elles sont justifiées, cohérentes avec les définitions et mesurables.
- Les exemples de code sont des squelettes pédagogiques : complétez les tests, la gestion d'erreurs et la configuration avant tout usage réel.
- Aucun exemple ne doit être connecté à une bourse réelle ni utilisé pour envoyer des ordres réels.

## E.1 Repères pour les TP

### TP 1 : Atelier build et DevOps (module 1)

- Un build reproductible fixe les versions du compilateur, de CMake et des dépendances, utilise des options explicites et un répertoire de build propre.
- Le preset Release active `-O2`/`-O3` et `-DNDEBUG` ; le preset ASan/UBSan utilise `-O1 -g -fsanitize=address,undefined -fno-omit-frame-pointer`.
- La CI doit échouer sur warnings du projet, tests en échec, sanitizer en erreur et défaut de format ; le benchmark tourne sur un runner dédié avec baseline.
- Un artefact est identifié par commit, version, hash et SBOM ; les secrets ne sont jamais dans le dépôt ni dans les logs.

### TP 2 : Arène et structures compactes (module 2)

- L'arène pré-alloue une zone (par exemple `std::vector<std::byte>` ou `std::unique_ptr<std::byte[]>`) et distribue l'espace par `allocate<T>` avec alignement correct.
- Vérifiez la taille, l'alignement et le débordement (`n > capacity - used`), et ne construisez que des types triviaux ou gérez explicitement la durée de vie (`std::construct_at`/`std::destroy_at`).
- Comparez avec un `std::vector` classique : allocations, localité, temps de mise à jour, taille mémoire ; testez sous ASan/UBSan.
- Une table plate par identifiant ou par prix évite les pointeurs et les allocations par entrée ; mesurez avant de conclure.

### TP 3 : Optimisation et SIMD (module 3)

- Mesurez d'abord la version scalaire, puis les variantes (cache, alignement, préchargement, SIMD) une à une.
- La version AVX2 doit être isolée derrière une détection de support (`__builtin_cpu_supports("avx2")`) et un fallback portable ; ne compilez pas l'instruction sans cible compatible.
- Vérifiez les résultats numériques contre la version scalaire (tolérance adaptée), testez les longueurs non multiples de la largeur SIMD et les cas vides.
- Un `perf stat` avant/après doit montrer l'effet (instructions, branches, cache) ; un gain non reproductible n'est pas un gain.

### TP 4 : Mémoire, caches et NUMA (module 4)

- Comparez accès contigus, accès aléatoires, structures alignées et non alignées sur une charge représentative.
- Vérifiez la topologie avec `lscpu`/`numactl --hardware`, fixez le thread et la mémoire (`numactl --cpunodebind`, `--membind`) et mesurez les accès locaux et distants.
- Pour le false sharing, faites varier l'espacement entre compteurs (8, 16, 64, 128 octets) et observez le temps et les compteurs `perf c2c`.
- Expliquez les résultats par les lignes de cache, le TLB, la bande passante et les défauts de page ; ne vous limitez pas à un seul chiffre.

### TP 5 : Concurrence et SPSC (module 5)

- La file SPSC correcte utilise `tail`/`head` atomiques, un ordre `release` à l'écriture de l'indice et `acquire` à sa lecture, et une Capacite puissance de 2 pour l'indexation masquée.
- Testez avec un producteur et un consommateur, vérifiez l'ordre et l'absence de perte, exécutez sous TSan et avec des charges variables.
- Comparez mutex, SPSC et file MPMC ; mesurez latence de bout en bout, occupation et politique de saturation.
- Ne concluez pas « lock-free = plus rapide » : sur un flux faible ou très chargé, un mutex bien conçu peut suffire.

### TP 6 : Parseur, carnet et risque (module 7)

- Le parseur valide la taille minimale, la longueur déclarée, les types, les plages et l'endianness avant toute lecture ; il ne fait aucune allocation.
- Le carnet traite doublons, gaps et snapshots ; il expose un indicateur de complétude et vérifie les invariants (prix positifs, quantités non négatives, croisement).
- Le portail de risque est une fonction pure sur des limites/état simples, testée pour chaque rejet ; le kill switch bloque les nouveaux ordres mais autorise annulations et réconciliation.
- Le rejeu déterministe comparerait l'état final et les décisions pour le même flux ; le rapport de mesures indique le nombre de messages, p50/p99/max et les limites.

## E.2 Corrigé du QCM de l'examen

| Question | Réponse | Justification courte |
|---:|---|---|
| 1 | B | `emplace_back` construit sur place et évite le temporaire dans le cas typique. |
| 2 | C | `reserve` change la capacité, pas la taille. |
| 3 | D | `std::move` est un cast en rvalue ; il ne déplace rien par lui-même. |
| 4 | C | `unique_ptr` a une propriété exclusive, déplaçable, non copiable. |
| 5 | A | `acquire` synchronise avec un `release` correspondant. |
| 6 | B | L'alignement sur 64 octets sépare les lignes de cache et limite le false sharing. |
| 7 | C | `dTLB-load-misses` compte les échecs de traduction TLB de données. |
| 8 | A | `offsetof` est une constante de compilation qui respecte le layout du compilateur. |
| 9 | D | `std::map` alloue des nœuds et nuit à la localité. |
| 10 | A | Un gap peut rendre le carnet incomplet ou faux. |
| 11 | D | `TCP_NODELAY` désactive Nagle ; plus de petits paquets possibles. |
| 12 | C | Le datagramme peut être tronqué silencieusement. |
| 13 | A | p99.9 sur 500 points est dominé par quelques observations extrêmes. |
| 14 | D | Le générateur en boucle fermée n'émet pas pendant une pause. |
| 15 | B | Les sanitizers instrumentent le binaire et changent les temps/caches. |
| 16 | C | Une configuration doit être validée, bornée et tracée par version/hash. |
| 17 | B | Une file non bornée consomme la mémoire et cache une panne de saturation. |
| 18 | D | Annulations et réconciliation réduisent le risque et rétablissent l'état réel. |
| 19 | A | La reproductibilité rend l'artefact vérifiable et comparable. |
| 20 | B | Formatage, verrous, disque et allocations ajoutent latence et variance. |

## E.3 Questions courtes

### 21. Latence moyenne et queue de latence

La moyenne agrège toutes les observations et peut masquer des pauses rares. En HFT, les moments où le marché bouge sont aussi ceux où le système est le plus sollicité ; un p99 ou p99.9 élevé signifie que 1 % ou 0,1 % des événements subissent un délai important, ce qui peut correspondre à des opportunités perdues ou à des ordres envoyés trop tard. On publie donc la distribution (p50, p99, p99.9, max), le nombre d'échantillons et la charge. La queue est souvent plus importante que la moyenne car elle reflète les pires cas en conditions réelles et les risques de défaillance.

### 22. Acquire/release dans une file SPSC

Le producteur écrit la donnée puis met à jour l'indice `tail` avec `release` ; le consommateur lit `tail` avec `acquire`, ce qui garantit que la donnée est visible avant de la lire. Inversement, le consommateur libère un emplacement avec `release` sur `head` et le producteur lit `head` avec `acquire`. Un exemple correct figure en annexe D.4 : `push` charge `tail` en `relaxed` (seul le producteur l'écrit), vérifie `next == head acquire`, écrit `slots_[t]`, puis publie `tail` en `release` ; `pop` symétrique. Les indices doivent être mis à jour après la donnée et la capacité doit être correctement bornée.

### 23. `std::map` et allocations dans un parseur

Chaque insertion dans `std::map` alloue un nœud, et les pointeurs entre nœuds rendent les accès dépendants et dispersés en mémoire. Dans un parseur de flux, cela ajoute un coût non borné, de la fragmentation et des pics de latence ; une allocation peut échouer ou prendre un verrou. Alternative : table plate pré-allouée (par exemple open addressing indexée par identifiant ou par prix), buffers et arènes, parseur en lecture seule sur `std::span`, et zéro allocation après démarrage. Justification : accès contigus, coût prévisible, meilleure localité et facilité de mesure.

### 24. Défenses réseaux et dépendances

- Valider toutes les entrées : taille, bornes, types, plages, longueurs internes, cohérence de séquence ; rejeter proprement sans lire hors bornes.
- Fuzzer les parseurs et exécuter ASan/UBSan ; ajouter des tests de messages tronqués, incohérents et aléatoires.
- Verrouiller les dépendances (versions, hashes), vérifier licences et vulnérabilités, générer un SBOM, signer/vérifier les artefacts et limiter les privilèges du processus. Toute combinaison cohérente de ces mesures est acceptée.

### 25. Snapshot et rejeu

Le snapshot donne un état de départ compact à une séquence connue et permet un redémarrage rapide ; le rejeu réapplique les événements après cette séquence pour vérifier la cohérence et compléter les données manquantes. On vérifie en comparant l'état reconstruit par rejeu au snapshot suivant (carnets, positions, ordres, séquences), en testant qu'un même flux produit le même état et en alertant sur toute divergence. Le snapshot seul peut être obsolète ou corrompu ; le rejeu seul peut être long. Les deux se contrôlent mutuellement.

## E.4 Partie 3 : Décodage et validation

### 26. Fonction `parse_update`

```cpp
#include <cstdint>
#include <iostream>
#include <span>

enum class ParseError { Ok, TropCourt, LongueurInvalide, TypeInconnu, ValeurInvalide };

struct Update {
    std::uint32_t seq{0};
    std::uint32_t symbol{0};
    std::int32_t price{0};
    std::uint32_t quantity{0};
};

static std::uint16_t read_u16be(const std::uint8_t* p) {
    return static_cast<std::uint16_t>((static_cast<std::uint16_t>(p[0]) << 8) | p[1]);
}
static std::uint32_t read_u32be(const std::uint8_t* p) {
    return (static_cast<std::uint32_t>(p[0]) << 24) |
           (static_cast<std::uint32_t>(p[1]) << 16) |
           (static_cast<std::uint32_t>(p[2]) << 8) |
           static_cast<std::uint32_t>(p[3]);
}

ParseError parse_update(std::span<const std::uint8_t> bytes, Update& out) {
    if (bytes.size() < 20) return ParseError::TropCourt;
    if (bytes[0] != 1) return ParseError::TypeInconnu;
    if (read_u16be(bytes.data() + 2) != 12) return ParseError::LongueurInvalide;
    out.seq = read_u32be(bytes.data() + 4);
    out.symbol = read_u32be(bytes.data() + 8);
    out.price = static_cast<std::int32_t>(read_u32be(bytes.data() + 12));
    out.quantity = read_u32be(bytes.data() + 16);
    if (out.symbol == 0 || out.price <= 0 || out.quantity == 0) {
        return ParseError::ValeurInvalide;
    }
    return ParseError::Ok;
}

int main() {
    const std::uint8_t ok[20] = {1, 0, 0, 12, 0, 0, 0, 7, 0, 0, 0, 42,
                                 0, 0, 0x27, 0x10, 0, 0, 0, 5};
    Update u{};
    std::cout << static_cast<int>(parse_update(ok, u)) << " " << u.symbol << "\n";
    return 0;
}
```

### 27. Valeurs invalides

- **Type** : différent de 1 → `TypeInconnu` (message non géré).
- **Longueur** : différente de 12 → `LongueurInvalide` (incohérence en-tête/charge : 20 octets au total moins 8 octets d'en-tête).
- **Taille du buffer** : inférieure à 20 → `TropCourt` avant toute lecture.
- **Symbole** : 0 → invalide (identifiant réservé/absent).
- **Prix** : négatif ou nul → invalide (un prix de marché doit être strictement positif ; adapter selon le protocole).
- **Quantité** : nulle → invalide pour une mise à jour de taille ; à adapter selon les messages de suppression.

Justification : ces règles empêchent les accès hors bornes, les divisions ou multiplications absurdes et les mises à jour d'état corrompues. Les bornes doivent être documentées et testées ; un message de suppression peut légitimement avoir une quantité nulle, d'où l'importance de définir le contrat par type.

### 28. Cas de test

1. **Valide** : tableau de 20 octets conforme (type 1, longueur 12, symbole 42, prix 10000, quantité 5) → `Ok`, champs corrects.
2. **Tronqué** : tableau de 19 octets → `TropCourt`, aucune lecture des champs.
3. **Longueur incohérente** : 20 octets avec longueur déclarée 13 → `LongueurInvalide`. On peut ajouter un test type inconnu et un test prix négatif → `TypeInconnu`/`ValeurInvalide`.

## E.5 Partie 4 : Risque et concurrence

### 29. Portail de risque

Un exemple minimal figure au module 7.4 (`check_order`). Points attendus :

- entrées : limites immuables, état de position, quantité, prix, sens, kill switch ;
- rejets : quantité nulle ou > limite, prix <= 0, notionnel > limite, position projetée > limite, kill switch actif ;
- **idempotence** : chaque ordre porte un identifiant unique ; le portail mémorise les identifiants acceptés et ne réserve la position qu'une fois. Un rejeu du même ordre retourne la même décision sans double comptage ;
- **ordres en vol** : la position « projetée » inclut les ordres envoyés non encore exécutés/annulés (réservations). À l'accusé ou à l'annulation, on libère ou matérialise la réservation. Une réconciliation périodique compare ces réservations à l'état de la bourse ;
- **concurrence** : le portail est exécuté par le thread propriétaire de la position, ou protégé par une file/commande ; pas de verrou non borné dans le hot path ;
- **observabilité** : compteurs par motif de rejet, journal borné des décisions, alerte si le kill switch est actif ou si la position dérive.

### 30. Mutex, SPSC, double buffering

| Option | Avantages | Inconvénients |
|---|---|---|
| Mutex | Simple, général, correct facilement | Contention, réveil, priorité inversée, latence variable ; risque de blocage du hot path |
| SPSC lock-free | Producteur/consommateur dédiés, pas de verrou, latence prévisible | Une seule paire, capacité bornée, mémoire order à justifier, politique de saturation à définir |
| Double buffering + publication atomique | Lecture d'un snapshot cohérent sans copie par événement, adapté au partage d'état | Deux buffers et bascule à gérer, cohérence/durée de vie des données, pas adapté à un flux d'événements fin par fin |

Recommandation : **SPSC pour transmettre les événements** entre étages (market data → stratégie → risque), car chaque étage a un propriétaire et le débit est borné ; éventuellement double buffering pour publier un snapshot agrégé (carnet) à un consommateur secondaire. Garanties nécessaires : indices atomiques, `release` à la publication, `acquire` à la lecture, un seul producteur et un seul consommateur, capacité bornée, alignement pour éviter le false sharing, tests TSan et scénarios de saturation. Un mutex peut rester acceptable hors du hot path ou pour des commandes rares.

## E.6 Partie 5 : DevOps, build et diagnostic

### 31. Pipeline CI/CD

Exemple d'organisation :

1. **Qualité** : format, lint, analyse statique (clang-tidy, warnings).
2. **Build Release** : configuration reproductible, compilateur/versions épinglés, artefact temporaire.
3. **Tests** : unitaires, intégration, entrées malformées ; ASan/UBSan et TSan dans des jobs ou matrices séparés ; fuzzing court.
4. **Benchmark** : job dédié sur runner perf, build Release uniquement, baseline versionnée, publication des résultats et gate si régression au-delà du seuil revu.
5. **Sécurité/livraison** : scan dépendances/licences, SBOM, signature, publication de l'artefact avec version/commit/hash.
6. **Déploiement** : staging puis paper/canary, approbation sur environnement protégé, rollback documenté.

Séparer les tests fonctionnels (rapides, bloquants sur chaque PR) du benchmark (long, sensible à l'environnement, runner dédié) évite les faux positifs et garde la CI utile. Les seuils de performance doivent être explicables et révisables via une mise à jour de baseline justifiée.

### 32. Diagnostic d'une dégradation de p99.9

1. **Constater et cadrer** : confirmer la régression sur le même runner/CPU, comparer les commits, vérifier la charge et la fréquence ; mesurer plusieurs runs.
2. **Localiser l'étage** : instrumenter chaque étage (réseau, parseur, carnet, stratégie, risque, exécution) et comparer les distributions avant/après.
3. **Observer le système** : `perf stat`/`perf record`, `perf c2c`, compteurs de migrations, page faults, IRQ, CPU throttling, mémoire/GC éventuel, occupations de files.
4. **Formuler et tester une hypothèse** : par exemple nouvelle allocation dans le hot path, changement de layout/faux partage, branche ou cache miss, contention, configuration ou journalisation ; isoler par bissection.
5. **Corriger et prévenir** : test de non-régression ciblé, benchmark de queue, alerte, revue de code et documentation. Vérifier que p50 reste stable et que la correction améliore bien la queue sans dégrader le débit.

### 33. Build reproductible

Deux pratiques concrètes : épingler l'image/le compilateur et les dépendances avec hashes ; normaliser les chemins et horodatages (`SOURCE_DATE_EPOCH`, flags déterministes) puis comparer les hashes de deux builds dans un environnement identique. On peut aussi isoler le build réseau et archiver la provenance/SBOM. Cela facilite l'incident car on peut reconstruire et vérifier le binaire exact déployé, comparer un artefact suspect à une reconstruction de référence et revenir à une version connue. Limite : la reproductibilité bit-à-bit dépend de l'environnement (compilateur, libc, chemins, horodatage, matériel) et ne garantit ni l'absence de vulnérabilités ni la correction fonctionnelle ; elle repose sur la confiance dans la chaîne de build et la protection des clés de signature.
<!-- DETAIL:FIN -->
