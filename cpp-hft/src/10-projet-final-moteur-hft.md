# Module 10 : Projet final guidé : mini moteur HFT

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le projet final n'est pas un moteur de trading complet : c'est un système didactique crédible qui prouve que vous savez relier décodage, carnet, décision, risque, exécution simulée, mesure, tests et exploitation. Le périmètre est volontairement réduit pour que chaque exigence soit démontrable et évaluable. Un moteur réel ajoute des dizaines de contraintes (venues, protocoles, conformité, colocation, haute disponibilité) ; les principes, eux, sont les mêmes. Le moteur tourne en **paper trading** uniquement : aucune connexion à une bourse réelle, aucun ordre réel.

## 2. L'intuition

> **À retenir** : le projet final prouve la chaîne complète, flux binaire validé, carnet cohérent, décision traçable, risque borné, exécution simulée, files SPSC, mesure, CI et runbook. Chaque exigence s'appuie sur un test ou un artefact observable. Restez dans le périmètre, documentez les limites, et préférez un système modeste qui se démontre à une architecture impressionnante qui ne se vérifie pas.

## 3. La construction mentale

![Carte du chapitre : Module 10 : Projet final guidé : mini moteur HFT](assets/parcours/10-projet-final-moteur-hft.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **Périmètre fonctionnel et invariants**
- **Architecture attendue et organisation du dépôt**
- **Étapes conseillées et budget de temps**
- **Critères d'acceptation, barème et démonstration**

## 4. Le mécanisme réel

### Périmètre fonctionnel et invariants

Le moteur reçoit un flux binaire synthétique de market data au format du chapitre 10, met à jour un carnet pour au moins deux instruments, calcule une décision simple (par exemple un signal de déséquilibre entre quantités bid et ask par rapport à un seuil), passe la décision au portail de risque, puis émet un ordre simulé vers un exécuteur en mémoire. Il expose un état de santé, un kill switch et un journal de décisions borné. Les exigences minimales se lisent comme une liste de contrats :

1. **Market data** : parseur zéro-allocation, validation des bornes, big-endian, gestion des séquences, gaps, doublons, messages tronqués et types inconnus.
2. **Carnet** : top-of-book et au moins 5 niveaux par instrument, mise à jour sans allocation après démarrage, indicateur `complete`/`incomplete`, détection de croisement.
3. **Stratégie** : règle déterministe et documentée, paramètres dans une configuration validée, aucune allocation dans la décision.
4. **Risque** : limites de quantité, position, notionnel et débit, kill switch, mode dégradé si carnet incomplet, décisions idempotentes.
5. **Exécution simulée** : file d'ordres en mémoire, identifiants monotones, accusés et positions, aucun ordre réel.
6. **Concurrence** : au moins deux états à propriétaire unique reliés par une file SPSC bornée (par exemple market data → stratégie → risque/exécution), pas de verrou dans le hot path.
7. **Observabilité** : métriques par étage (p50/p99/p99.9/max), occupations de files, rejets, gaps, kills, version et hash de configuration, logs structurés hors hot path.
8. **Exploitation** : arrêt propre, redémarrage avec snapshot ou rejeu, procédure de kill switch et de reprise, runbook d'incident.

Hors périmètre : connexion réelle à une bourse, DPDK ou AF_XDP obligatoire, apprentissage automatique, ordres réels, haute disponibilité multi-machines. Ces sujets peuvent être mentionnés comme extensions, à condition de ne pas masquer le cœur du livrable. Les **invariants** du système sont explicites et testés : `bid < ask` ou croisement signalé ; quantité et prix strictement positifs ; position dans les limites ; séquence traitée au plus une fois ; ordre émis seulement après acceptation du risque ; aucune allocation après le démarrage. Un invariant violé doit être détectable, journalisé et, si possible, conduire à un mode dégradé plutôt qu'à une continuation silencieuse.

Le **budget de latence** par étage fait partie du périmètre : par exemple un décodage sous 20 µs au p99, une décision sous 10 µs, un risque sous 5 µs, une latence de bout en bout mesurée et publiée avec le débit. Ces valeurs sont des cibles à justifier et à mesurer, pas des constantes magiques. Le projet doit aussi documenter ce qui n'est pas mesuré ou testé : une limite honnête vaut mieux qu'une affirmation invérifiable.

### Architecture attendue et organisation du dépôt

L'architecture reprend la topologie single-writer du chapitre 12, en version réduite : un générateur de flux alimente une gateway qui publie par file SPSC vers le thread market data et son carnet ; celui-ci publie des décisions vers la stratégie, qui passe par le risque et le kill switch avant d'atteindre l'exécuteur simulé. Un canal séparé mène au journal et aux compteurs, hors hot path. Les commandes d'administration (kill switch, snapshot, rechargement de configuration) arrivent par une file dédiée et sont appliquées par le thread propriétaire de l'état.

```text
[Générateur] -> [Gateway] --SPSC--> [MarketData/Carnet] --SPSC--> [Stratégie]
                                                                    |
                                                                    v
[Exécuteur simulé] <--SPSC-- [Risque + Kill switch] <--SPSC-- [Décision]
       |
       +--> [Journal / Compteurs] (hors hot path)
[Admin] -> commandes validées -> kill switch, snapshot, rechargement config
```

Le document d'architecture doit justifier six points : pourquoi chaque état a un seul propriétaire ; pourquoi chaque file est bornée et quelle est sa politique quand elle est pleine ; quelles allocations existent au démarrage et pourquoi il n'y en a plus dans le hot path ; comment séquences, snapshots et redémarrages préservent la cohérence ; quel est le budget de latence par étage et comment il est mesuré ; quelles défaillances sont testées et quel mode dégradé est attendu. Un **ADR** (*Architecture Decision Record*) court par décision importante (par exemple les frontières de threads et les files) suffit pour tracer le « pourquoi » et les alternatives écartées.

L'organisation du dépôt sépare le cœur testable du point d'entrée :

```text
projet/
├── CMakeLists.txt, CMakePresets.json
├── include/hft/...
├── src/  feed.cpp book.cpp strategy.cpp risk.cpp executor.cpp main.cpp
├── tests/ test_parser.cpp test_book.cpp test_risk.cpp test_pipeline.cpp
├── bench/ bench_pipeline.cpp
├── config/paper.toml
└── docs/ architecture.md adr-001-boucles-et-threads.md runbook.md
```

`hft_core` est une bibliothèque statique qui contient feed, book, strategy, risk et executor ; `main.cpp` ne fait que câbler les composants et gérer l'arrêt propre. Les tests lient `hft_core` et vérifient chaque composant puis l'intégration ; `bench/` est un binaire séparé pour ne pas polluer les tests ; la configuration est versionnée et validée au démarrage. Le `CMakeLists.txt` minimal déclare C++20, `hft_core` avec ses includes `PUBLIC`, l'exécutable de démonstration, un exécutable de tests et l'option ASan propagée en `PUBLIC` pour la compilation et la liaison. Les presets `release`, `asan` et `tsan` utilisent des répertoires de build distincts. Un build propre depuis un clone doit fonctionner avec les commandes documentées, sans téléchargement non maîtrisé.

### Étapes conseillées et budget de temps

Le projet se mène en six étapes, avec un budget indicatif de 8 à 12 heures :

1. **Cadrage et configuration (1 h)** : rédiger une page de périmètre, le format binaire, les paramètres de stratégie et de risque, les invariants. Valider la configuration au démarrage (types, bornes, cohérence, hash) et refuser de démarrer si elle est invalide.
2. **Flux, parseur et carnet (2 à 3 h)** : réutiliser ou améliorer les briques des TP 2, 4 et 6. Écrire des tests unitaires et un test de robustesse avec messages tronqués, longueurs incohérentes, prix négatifs, séquences dupliquées et gaps. Exécuter sous ASan/UBSan.
3. **Décision, risque et exécution simulée (2 h)** : implémenter une stratégie déterministe (par exemple acheter si `bid_qty / (bid_qty + ask_qty) > seuil`, vendre si inférieur à `1 - seuil`, sinon ne rien faire). Chaque décision porte un identifiant, une séquence, un horodatage et la version de configuration. Le risque vérifie chaque ordre ; l'exécuteur simulé tient position et ordres ouverts.
4. **Concurrence, files et arrêt propre (1 à 2 h)** : relier les étages par des files SPSC bornées avec politiques explicites. Les commandes d'administration sont traitées par le propriétaire de l'état. L'arrêt propre gère un signal, draine les files, arrête les threads, vide les compteurs et sort avec le code 0.
5. **Mesure, tests et CI (2 h)** : ajouter un harnais qui mesure chaque étage et la latence de bout en bout sur un flux représentatif, avec warm-up, nombre d'échantillons et percentiles. Ajouter une CI : format et lint, build Release, tests, ASan/UBSan, TSan, et un job de benchmark avec comparaison à une baseline ou au moins publication des résultats.
6. **Documentation et démonstration (1 h)** : rédiger README, architecture, ADR et runbook. Préparer une démonstration reproductible : lancement du flux, état nominal, perte de flux ou gap, kill switch, reprise après snapshot ou rejeu, arrêt propre. La démonstration affiche métriques et décisions, sans jamais envoyer d'ordre réel.

Chaque étape produit un artefact et un test observable : étape 1, configuration validée et ADR ; étape 2, `feed.cpp`/`book.cpp` et tests de messages tronqués, prix invalides, gaps et doublons ; étape 3, `strategy.cpp`/`risk.cpp`/`executor.cpp` et tests de limites et d'idempotence ; étape 4, files SPSC et `main.cpp` avec test sous TSan et arrêt propre ; étape 5, `bench/` et CI avec sanitizers et rapport de percentiles ; étape 6, README, architecture, runbook et démonstration d'incident. Si une étape ne produit pas un artefact ou un test observable, elle n'est pas terminée. Lors de la relecture, suivez l'ordre du chapitre 3 : flux de données et propriétaires, puis invariants, puis erreurs, puis tests.

### Critères d'acceptation, barème et démonstration

Le rendu est accepté si : un build propre depuis un clone fonctionne avec les commandes documentées et sans téléchargement non maîtrisé ; les tests unitaires et d'intégration passent, y compris sous ASan/UBSan et TSan pour la concurrence ; le parseur rejette proprement les entrées malformées sans crash ni lecture hors bornes ; le carnet reste cohérent après doublons, gaps et snapshots ; le risque rejette les ordres hors limites et le kill switch bloque les nouveaux ordres tout en permettant les annulations ; le hot path ne contient aucune allocation après démarrage, vérifié par revue de code et, si possible, par un compteur d'allocations ou un hook ; les métriques, logs et décisions permettent de reconstruire un incident ; la démonstration d'incident et de reprise est reproductible ; l'artefact est reproductible et son hash est publié avec la version et la configuration ; le rapport de benchmark documente CPU, compilateur, flags, charge, nombre d'échantillons, p50/p99/p99.9/max et limites.

Le barème indicatif sur 100 points donne le poids relatif des dimensions : fonctionnel (parseur, carnet, stratégie, risque, exécution simulée) 25 points ; concurrence (propriété des états, SPSC bornées, absence de data race, arrêt propre) 15 ; performance (zéro allocation hot path, choix de structures, mesure et analyse) 15 ; tests (unitaires, intégration, entrées malformées, ASan/UBSan/TSan) 15 ; DevOps (build reproductible, CI, configuration, artefact, secrets, SBOM/signature si applicable) 15 ; exploitation (observabilité, kill switch, runbook, démonstration d'incident et reprise) 10 ; documentation (architecture, ADR, README, limites et extensions) 5. Une implémentation simple mais correcte, mesurée et bien testée vaut mieux qu'une architecture ambitieuse non vérifiée.

La démonstration orale suit quelques questions clés. Pourquoi le projet sépare-t-il stratégie, risque et exécution ? Parce que chaque état a un propriétaire et que les responsabilités se testent isolément ; le risque peut refuser une décision sans que la stratégie connaisse les limites. Quelles preuves fournir pour affirmer que le hot path n'alloue pas ? Revue de code, compteur d'allocations ou hook sur `operator new`, et absence de conteneur allouant dans les chemins chauds. Pourquoi un snapshot et un rejeu sont-ils tous deux utiles ? Le snapshot restaure vite un état complet ; le rejeu reconstruit depuis les entrées et prouve le déterminisme ; l'un vérifie l'autre. Que doit démontrer la scène de kill switch ? Le blocage des nouveaux ordres, la possibilité d'annuler les ordres en vol, la réconciliation et une reprise explicite. Pourquoi ne jamais se connecter à une bourse réelle ? Parce que le projet est didactique : un bug d'implémentation ne doit jamais pouvoir engager de l'argent réel.

## 5. L'application

**Objectifs du chapitre**

- Assembler les briques des modules précédents dans un moteur didactique complet.
- Justifier l'architecture, les frontières de threads, les files et le budget de latence.
- Livrer un binaire reproductible, testé, mesuré, documenté et exploitable.
- Présenter une démonstration reproductible avec incidents simulés et reprise.

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Pourquoi le projet sépare-t-il la stratégie du risque et de l'exécution ?
2. Quelles preuves devez-vous fournir pour affirmer que le hot path n'alloue pas ?
3. Pourquoi un snapshot et un rejeu sont-ils tous deux nécessaires dans la stratégie de reprise ?
4. Que doit démontrer la scène de kill switch dans votre démonstration ?
5. Pourquoi un projet didactique ne doit-il jamais se connecter à une bourse réelle ?

<details>
<summary>Réponses</summary>

1. Pour isoler les responsabilités et les propriétaires d'état, limiter le rayon d'action d'un bug et rendre le risque et l'exécution testables indépendamment de la stratégie.
2. Revue de code, compteur d'allocations ou surcharge de l'allocateur en test, analyse de désassemblage ou de `perf`, et benchmark montrant l'absence de pics liés à l'allocateur ; la simple absence de `new` visible ne suffit pas si des bibliothèques allouent.
3. Le snapshot fournit un état de départ borné et rapide ; le rejeu restaure la cohérence exacte et permet de vérifier que l'état reconstruit correspond au snapshot et de traiter les événements manquants.
4. Que les nouveaux ordres sont refusés, que les annulations et la réconciliation restent possibles, que l'état est visible/alerté, et que la reprise exige une action explicite.
5. Pour éviter tout risque financier, toute obligation réglementaire et toute ambiguïté sur la sécurité ; le projet doit rester en simulation et être clairement étiqueté comme pédagogique.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Assembler les briques des modules précédents dans un moteur didactique complet.
> - Justifier l'architecture, les frontières de threads, les files et le budget de latence.
> - Livrer un binaire reproductible, testé, mesuré, documenté et exploitable.
> - Présenter une démonstration reproductible avec incidents simulés et reprise.

**Durée** : 8 à 12 h · **Prérequis** : modules 1 à 9 et TP 1 à 6.

## 10.0 Comprendre les concepts

**Prérequis et vocabulaire.** Ce projet intégrateur suppose les modules 1 à 9 et les TP 1 à 6 : vous devez savoir créer une cible CMake, écrire un parseur sans allocation, concevoir une file SPSC, mesurer des percentiles et rédiger un runbook. Vocabulaire de pilotage : *périmètre* (ce qui est inclus et exclu), *invariant* (propriété vraie à chaque instant, par exemple bid < ask ou position dans les limites), *ADR* (*Architecture Decision Record*, courte note qui explique une décision et ses alternatives), *budget de latence* (répartition du temps total par étage), *snapshot* et *rejeu*, *paper trading* (simulation sans ordre réel), *critère d'acceptation* (test vérifiable de réussite), *mode dégradé* et *reprise*. Lisez le projet comme un ensemble de **contrats** : chaque fonction a une précondition (ce qu'elle attend), une postcondition (ce qu'elle garantit) et un propriétaire de données.

Le projet final n'est pas « un moteur de trading complet » : c'est un **système didactique crédible** qui prouve que vous savez relier décodage, carnet, décision, risque, exécution simulée, mesure, tests et exploitation. Le périmètre est volontairement réduit pour que chaque exigence soit démontrable et évaluable. Un moteur réel ajoute des dizaines de contraintes (venues, protocoles, conformité, colocation, haute disponibilité) ; les principes, eux, sont les mêmes.

Le livrable est un dépôt ou un sous-répertoire `projet/` contenant : du code C++20, un build CMake reproductible, des tests, un harnais de benchmark, un flux de test synthétique, une configuration validée, un court document d'architecture (ADR), un runbook et un rapport de mesures. Le moteur doit tourner en **paper trading** uniquement : aucune connexion à une bourse réelle, aucun ordre réel.

## 10.1 Périmètre fonctionnel obligatoire

Le moteur reçoit un flux binaire synthétique de market data (format du module 7), met à jour un carnet pour au moins deux instruments, calcule une décision simple (par exemple un signal de déséquilibre bid/ask avec seuil), passe la décision au portail de risque, puis émet un ordre simulé vers un exécuteur en mémoire. Il expose un état de santé, un kill switch et un journal de décisions borné.

**Exigences minimales** :

1. **Market data** : parseur zéro-allocation, validation des bornes, big-endian, gestion des séquences, gaps, doublons, messages tronqués et types inconnus.
2. **Carnet** : top-of-book et au moins 5 niveaux par instrument, mise à jour sans allocation après démarrage, indicateur `complete/incomplete`, détection de croisement.
3. **Stratégie** : règle déterministe et documentée, paramètres dans une configuration validée ; aucune allocation dans la décision.
4. **Risque** : limites quantité/position/notionnel/débit, kill switch, mode dégradé si carnet incomplet, décisions idempotentes.
5. **Exécution simulée** : file d'ordres en mémoire, identifiants monotones, accusés et positions, aucun ordre réel.
6. **Concurrence** : au moins deux états à propriétaire unique reliés par une file SPSC bornée (par exemple market data → stratégie → risque/exécution) ; pas de verrou dans le hot path.
7. **Observabilité** : métriques par étage (p50/p99/p99.9/max), occupations de files, rejets, gaps, kills, version et hash de configuration ; logs structurés hors hot path.
8. **Exploitation** : arrêt propre, redémarrage avec snapshot ou rejeu, procédure de kill switch et de reprise, runbook d'incident.

**Hors périmètre** : connexion réelle à une bourse, DPDK/AF_XDP obligatoire, machine learning, ordres réels, haute disponibilité multi-machines. Ces sujets peuvent être mentionnés comme extensions.

## 10.2 Architecture attendue et justification

```text
[Générateur de flux] → [Gateway] → SPSC → [MarketData/Carnet] → SPSC → [Stratégie]
                                                                         │
                                                                         ▼
[Exécuteur simulé] ← SPSC ← [Risque + Kill switch] ← SPSC ← [Décision]
        │
        └──→ [Journal/Compteurs] (hors hot path)

[Admin] → commandes validées → kill switch, snapshot, rechargement config
```

**Lecture guidée du schéma.** Chaque flèche `SPSC` est une file bornée à producteur et consommateur uniques : `[Générateur de flux] → [Gateway] → SPSC → [MarketData/Carnet]` signifie que la gateway lit le flux binaire et publie des messages décodés ou bruts, que le thread MarketData consomme pour mettre à jour le carnet qu'il possède seul. La flèche suivante transmet une **décision** (pas le carnet entier) au thread Stratégie, puis au couple Risque + Kill switch, puis à l'Exécuteur simulé : chaque thread possède son propre état mutable et n'accède jamais à l'état d'un autre. La branche `[Journal/Compteurs]` part de l'exécuteur et des étages mais reste **hors hot path** : elle reçoit des copies ou des échantillons via une file dédiée, de sorte qu'un disque lent ne bloque jamais le traitement d'un message. La boîte `[Admin] → commandes validées` rappelle que le kill switch, le snapshot et le rechargement de configuration sont des commandes envoyées au thread propriétaire, pas des écritures directes dans sa mémoire.

Votre document d'architecture doit expliquer :

- pourquoi chaque état a un seul propriétaire ;
- pourquoi chaque file est bornée et quelle est sa politique quand elle est pleine ;
- quelles allocations existent au démarrage et pourquoi il n'y en a plus dans le hot path ;
- comment les séquences, snapshots et redémarrages préservent la cohérence ;
- quel est le budget de latence par étage et comment il est mesuré ;
- quelles défaillances sont testées et quel est le mode dégradé attendu.

## 10.3 Organisation du rendu

```text
projet/
├── CMakeLists.txt
├── CMakePresets.json
├── README.md
├── docs/
│   ├── architecture.md
│   ├── adr-001-boucles-et-threads.md
│   └── runbook.md
├── include/hft/...
├── src/
│   ├── main.cpp
│   ├── feed.cpp
│   ├── book.cpp
│   ├── strategy.cpp
│   ├── risk.cpp
│   └── executor.cpp
├── tests/
│   ├── test_parser.cpp
│   ├── test_book.cpp
│   ├── test_risk.cpp
│   └── test_pipeline.cpp
├── bench/
│   └── bench_pipeline.cpp
├── config/
│   └── paper.toml
└── scripts/
    ├── build.sh
    └── run_demo.sh
```

**Lecture de l'arborescence.** `CMakeLists.txt` et `CMakePresets.json` à la racine rendent le build reproductible ; `docs/architecture.md` et `adr-001-boucles-et-threads.md` documentent les décisions (pourquoi tel propriétaire, telle file, tel budget) ; `include/hft/...` contient les en-têtes publics (types et interfaces) et `src/` les définitions séparées par domaine (`feed.cpp` parsing, `book.cpp` carnet, `strategy.cpp` décision, `risk.cpp` portail, `executor.cpp` simulation). `main.cpp` ne fait que câbler les composants et gérer les signaux/arrêt propre : gardez-le mince pour que la logique soit testable. `tests/` sépare les tests par composant et `tests/test_pipeline.cpp` vérifie l'intégration ; `bench/bench_pipeline.cpp` est un binaire séparé pour ne pas polluer les tests ; `config/paper.toml` est la configuration versionnée et validée au démarrage ; `scripts/` contient les commandes de build/démo. Cette séparation permet de compiler une bibliothèque `hft_core` sans `main` et de lier les tests et les benchmarks contre elle.

Squelette minimal de `CMakeLists.txt` cohérent avec cette arborescence :

```cmake
cmake_minimum_required(VERSION 3.24)
project(hft_engine LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

option(HFT_ENABLE_ASAN "Build with ASan/UBSan" OFF)

add_library(hft_core STATIC
    src/feed.cpp
    src/book.cpp
    src/strategy.cpp
    src/risk.cpp
    src/executor.cpp
)
target_include_directories(hft_core PUBLIC include)
target_compile_options(hft_core PRIVATE
    -Wall -Wextra -Wpedantic -Wconversion -Wshadow
)
if(HFT_ENABLE_ASAN)
    target_compile_options(hft_core PUBLIC -O1 -g -fno-omit-frame-pointer -fsanitize=address,undefined)
    target_link_options(hft_core PUBLIC -fsanitize=address,undefined)
endif()

add_executable(hft_demo src/main.cpp)
target_link_libraries(hft_demo PRIVATE hft_core)

enable_testing()
add_executable(hft_tests
    tests/test_parser.cpp
    tests/test_book.cpp
    tests/test_risk.cpp
    tests/test_pipeline.cpp
)
target_link_libraries(hft_tests PRIVATE hft_core)
add_test(NAME hft_tests COMMAND hft_tests)
```

**Lecture guidée du CMake.** `add_library(hft_core STATIC ...)` regroupe le cœur métier en bibliothèque statique testable indépendamment du `main`. `target_include_directories(hft_core PUBLIC include)` expose le dossier `include/` aux cibles qui lient `hft_core` (`hft_demo`, `hft_tests`), ce qui évite de répéter les chemins. `target_compile_options(... PRIVATE ...)` applique les avertissements au code du projet ; les options `PUBLIC` d'ASan se propagent aux consommateurs pour qu'ils soient compilés et liés avec le même runtime, sous peine de symboles non résolus ou d'incohérence. `add_executable(hft_demo src/main.cpp)` + `target_link_libraries` construit le binaire de démonstration ; `enable_testing()` + `add_test` enregistre le test auprès de `ctest`. Ce squelette ne compile pas les benchmarks (`bench/bench_pipeline.cpp`) : ajoutez une cible séparée pour ne pas alourdir le build principal. Les presets `CMakePresets.json` définissent `release`, `asan` et `tsan` avec des répertoires de build séparés.

Le build doit produire une cible Release et une cible de tests ; utilisez les presets ou des options explicites. Les avertissements `-Wall -Wextra -Wpedantic` doivent être propres sur votre code (les dépendances tierces peuvent être isolées). Ajoutez ASan/UBSan et TSan dans des configurations CI séparées.

## 10.4 Étapes conseillées

### Étape 1 : Cadrage et configuration (1 h)

Rédigez une page de périmètre, le format binaire, les paramètres de stratégie et de risque, et les invariants. Validez la configuration au démarrage : types, bornes, cohérence, hash. Refusez de démarrer si la configuration est invalide.

### Étape 2 : Flux, parseur et carnet (2 à 3 h)

Réutilisez ou améliorez les briques des TP 2, 4 et 6. Écrivez des tests unitaires et un test de robustesse avec des messages tronqués, des longueurs incohérentes, des prix négatifs, des séquences dupliquées et des gaps. Exécutez sous ASan/UBSan.

### Étape 3 : Décision, risque et exécution simulée (2 h)

Implémentez une stratégie déterministe (par exemple : si `bid_qty / (bid_qty + ask_qty) > seuil`, acheter ; si `< 1 - seuil`, vendre ; sinon ne rien faire). Toute décision porte un identifiant, une séquence, un horodatage et la version de configuration. Le risque vérifie chaque ordre ; l'exécuteur simulé tient position et ordres ouverts.

### Étape 4 : Concurrence, files et arrêt propre (1 à 2 h)

Reliez les étages par des files SPSC bornées avec des politiques explicites. Le kill switch et les commandes admin doivent être traités par le propriétaire de l'état concerné. Assurez un arrêt propre : signal, drainage des files, arrêt des threads, flush des compteurs et sortie avec code 0.

### Étape 5 : Mesure, tests et CI (2 h)

Ajoutez un harnais de benchmark qui mesure chaque étage et la latence de bout en bout sur un flux représentatif, avec warm-up, nombre d'échantillons et percentiles. Ajoutez une CI : format/lint, build Release, tests, ASan/UBSan, TSan, et un job de benchmark avec comparaison à une baseline ou au moins publication des résultats.

### Étape 6 : Documentation et démonstration (1 h)

Rédigez le README, l'architecture, l'ADR et le runbook. Préparez une démonstration reproductible : lancement du flux, état nominal, perte de flux/gap, kill switch, reprise après snapshot ou rejeu, arrêt propre. La démonstration doit afficher les métriques et les décisions, sans jamais envoyer d'ordre réel.

**Lecture des étapes comme une checklist de lecture de code.** Pour chaque étape, demandez-vous quel fichier est produit et quel test le vérifie : Étape 1 → configuration validée et ADR (aucun code chaud) ; Étape 2 → `feed.cpp`/`book.cpp` + tests de messages tronqués, prix invalides, gaps et doublons ; Étape 3 → `strategy.cpp`/`risk.cpp`/`executor.cpp` + tests de limites et d'idempotence ; Étape 4 → files SPSC et `main.cpp` + test de concurrence sous TSan et arrêt propre ; Étape 5 → `bench/` + CI avec ASan/UBSan/TSan et rapport de percentiles ; Étape 6 → README, architecture, runbook et démonstration d'incident. Si une étape ne produit pas un artefact ou un test observable, elle n'est pas terminée. Lors de la relecture, vérifiez d'abord le flux de données et les propriétaires (module 9), puis les invariants (quantités/prix), puis les erreurs (codes ou exceptions), puis les tests : c'est la méthode de lecture en 7 étapes appliquée à un projet entier.

## 10.5 Exigences DevOps et critères d'acceptation

Le rendu est accepté si :

- un build propre depuis un clone fonctionne avec les commandes documentées et sans téléchargement non maîtrisé ;
- les tests unitaires et d'intégration passent, y compris sous ASan/UBSan et TSan (au moins pour les tests de concurrence) ;
- le parseur rejette proprement les entrées malformées, sans crash ni lecture hors bornes ;
- le carnet reste cohérent après doublons, gaps et snapshots ;
- le risque rejette les ordres hors limites et le kill switch bloque les nouveaux ordres tout en permettant les annulations ;
- le hot path ne contient aucune allocation après démarrage (vérifiée par revue de code et, si possible, par un compteur d'allocations ou un hook) ;
- les métriques, logs et décisions permettent de reconstruire un incident ;
- la démonstration d'incident et de reprise est reproductible ;
- l'artefact est reproductible et son hash est publié avec la version et la configuration ;
- le rapport de benchmark documente CPU, compilateur, flags, charge, nombre d'échantillons, p50/p99/p99.9/max et limites.

## 10.6 Barème indicatif (100 points)

| Critère | Points |
|---|---:|
| Fonctionnel : parseur, carnet, stratégie, risque, exécution simulée | 25 |
| Concurrence : propriété des états, SPSC bornées, absence de data race, arrêt propre | 15 |
| Performance : zéro allocation hot path, choix de structures, mesure et analyse | 15 |
| Tests : unitaires, intégration, entrées malformées, ASan/UBSan/TSan | 15 |
| DevOps : build reproductible, CI, configuration, artefact, secrets, SBOM/signature si applicable | 15 |
| Exploitation : observabilité, kill switch, runbook, démonstration d'incident et reprise | 10 |
| Documentation : architecture, ADR, README, limites et extensions | 5 |

Une implémentation simple mais correcte, mesurée et bien testée vaut mieux qu'une architecture ambitieuse non vérifiée. Documentez honnêtement ce qui n'a pas été mesuré ou testé.

## 10.7 Vérifiez votre compréhension

1. Pourquoi le projet sépare-t-il la stratégie du risque et de l'exécution ?
2. Quelles preuves devez-vous fournir pour affirmer que le hot path n'alloue pas ?
3. Pourquoi un snapshot et un rejeu sont-ils tous deux nécessaires dans la stratégie de reprise ?
4. Que doit démontrer la scène de kill switch dans votre démonstration ?
5. Pourquoi un projet didactique ne doit-il jamais se connecter à une bourse réelle ?

**Éléments de réponse**

1. Pour isoler les responsabilités et les propriétaires d'état, limiter le rayon d'action d'un bug et rendre le risque et l'exécution testables indépendamment de la stratégie.
2. Revue de code, compteur d'allocations ou surcharge de l'allocateur en test, analyse de désassemblage ou de `perf`, et benchmark montrant l'absence de pics liés à l'allocateur ; la simple absence de `new` visible ne suffit pas si des bibliothèques allouent.
3. Le snapshot fournit un état de départ borné et rapide ; le rejeu restaure la cohérence exacte et permet de vérifier que l'état reconstruit correspond au snapshot et de traiter les événements manquants.
4. Que les nouveaux ordres sont refusés, que les annulations et la réconciliation restent possibles, que l'état est visible/alerté, et que la reprise exige une action explicite.
5. Pour éviter tout risque financier, toute obligation réglementaire et toute ambiguïté sur la sécurité ; le projet doit rester en simulation et être clairement étiqueté comme pédagogique.
<!-- DETAIL:FIN -->
