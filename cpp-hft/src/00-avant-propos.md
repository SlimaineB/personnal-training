# Avant-propos : mode d'emploi

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce cours est un tutoriel complet de **C et C++ orienté performance et trading haute fréquence (HFT)**. Il part de zéro pour les deux langages, puis construit progressivement les compétences d'ingénierie nécessaires à un chemin critique déterministe : maîtrise du modèle mémoire, cache et allocations, concurrence sans verrou, réseau et I/O, décodage binaire, carnet d'ordres, mesure de latence, build reproductible, CI/CD, benchmark, déploiement et exploitation. Le fil rouge est un **moteur de trading didactique** : un flux de market data binaire est décodé sans allocation, mis à jour dans un carnet compact, confronté à des règles de risque, transformé en décision et transmis dans un budget de latence mesuré. Chaque module ajoute une couche au moteur ou à son outillage. Le code présenté est volontairement autonome et compilable avec GCC ou Clang récents, sans dépendre d'un framework propriétaire.

## Parcours du chapitre

- Comment utiliser ce support
- Parcours et travaux pratiques
- Les principes directeurs
- Ce que ce cours n'est pas
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce cours est un tutoriel complet de **C et C++ orienté performance et trading haute fréquence (HFT)**. Il part de zéro pour les deux langages, puis construit progressivement les compétences d'ingénierie nécessaires à un chemin critique déterministe : maîtrise du modèle mémoire, cache et allocations, concurrence sans verrou, réseau et I/O, décodage binaire, carnet d'ordres, mesure de latence, build reproductible, CI/CD, benchmark, déploiement et exploitation.

Le fil rouge est un **moteur de trading didactique** : un flux de market data binaire est décodé sans allocation, mis à jour dans un carnet compact, confronté à des règles de risque, transformé en décision et transmis dans un budget de latence mesuré. Chaque module ajoute une couche au moteur ou à son outillage. Le code présenté est volontairement autonome et compilable avec GCC ou Clang récents, sans dépendre d'un framework propriétaire.

> **Avertissement**
> Les exemples réseau, mémoire, `mmap`, `mlock`, affinité CPU, ordonnancement temps réel, `io_uring`, AF_XDP, DPDK, options de compilation et déploiement modifient le comportement d'une machine. Testez-les dans un environnement de formation ou une machine dédiée. Ne désactivez jamais des protections de sécurité, ne copiez pas de code `unsafe` ou bas niveau sans comprendre ses invariants, et ne mettez jamais une clé de trading réelle dans un exercice. Les ordres de grandeur de latence et de débit dépendent du matériel, du noyau, du réseau et de la charge : mesurez votre propre baseline.

**Durée** : environ 45 heures de contenu structuré, TP inclus, plus 14 à 18 heures pour les préliminaires si vous débutez en C/C++ (chapitre de lecture du code et deux chapitres de bases), plus 2 heures d'examen blanc. **Niveau** : débutant à avancé. **Prérequis** : aucune connaissance préalable de C ou C++ si vous suivez le chapitre de lecture du code et les deux chapitres de bases ; Linux, ligne de commande, Git et notions de mémoire ou de réseau facilitent la suite. Le chapitre **Lire du code C/C++ : méthode et syntaxe** est recommandé avant les bases ou en parallèle : il donne la grammaire de lecture et la méthode pour ne pas décrocher devant les exemples denses des modules 2 à 7.

## Comment utiliser ce support

- Si vous débutez en C ou C++ : lisez d'abord **Lire du code C/C++ : méthode et syntaxe** (ou parcourez-le en parallèle des bases) pour apprendre à décoder includes, types, pointeurs, références, classes, templates et messages d'erreur, puis suivez **Les bases de C : premiers pas** et **Les bases de C++ : passage au C++ moderne** en compilant chaque exemple avant le module 1.
- Si vous débutez en C : le chapitre de lecture du code sert de dictionnaire de syntaxe ; lisez **Les bases de C : premiers pas**, compilez chaque exemple et faites les exercices avant le module 1.
- Si vous venez de C ou d'un autre langage : lisez **Lire du code C/C++ : méthode et syntaxe** en diagonale pour le vocabulaire C++ et le débogage, puis **Les bases de C++ : passage au C++ moderne** en entier, et relisez les pièges de propriété, d'exceptions et de move semantics.
- Si vous êtes déjà à l'aise avec C et C++ : parcourez les trois chapitres préliminaires en diagonale, puis attaquez le module 1. Les modules 2 à 10 supposent que vous savez compiler, lire un message d'erreur, naviguer dans un débogueur et expliquer qui possède chaque ressource.
- Les TP sont progressifs : chacun produit un composant réutilisé dans le TP suivant et dans le projet final. Les corrigés sont en annexe E.

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **Préliminaire : Lire du code C/C++** | Structure d'un programme, préprocesseur et includes, types et littéraux, déclarations/affectations, opérateurs et priorité, portée et durée de vie, fonctions et passages par valeur/pointeur/référence/const, tableaux et décroissance, structures/classes et opérateurs `.`, `->`, `::`, casts, `auto`, namespaces, templates, lambdas, itérateurs/STL, erreurs de compilation et d'édition de liens, méthode de lecture en 7 étapes, vérification au compilateur et au débogueur | Lecture guidée d'exemples complets |
| **Préliminaires C : Les bases de C** | Compilation, types et représentation mémoire, littéraux et bitwise, entrées/sorties, conditions, boucles, fonctions, tableaux, pointeurs, chaînes, structures, alignement, pile/tas, compilation séparée et linkage, allocation dynamique, fichiers et appels système, erreurs, pièges, exercices corrigés | Exercices guidés |
| **Préliminaires C++ : passage au C++ moderne** | Références, `const`, RAII, classes, constructeurs/destructeurs, smart pointers, STL, conteneurs, itérateurs, algorithmes, lambdas, move semantics, templates, exceptions, codes d'erreur, threads/atomics, pièges, exercices corrigés | Exercices guidés |
| **1 : Outillage, build reproductible et DevOps C/C++** | Chaîne de compilation, flags, CMake/Ninja, dépendances, ABI, symboles, sanitizers, analyse statique, CI/CD, cache, artefacts, SBOM, signatures | TP 1 : projet CMake, CI locale et chaîne de qualité |
| **2 : Types, layout et zéro allocation** | Types de largeur fixe, endianness, padding, alignement, AoS/SoA, hot/cold, arènes, pools, `std::array`, `std::span`, `bit_cast`, objets en place | TP 2 : structures compactes et arène d'ordres |
| **3 : Optimisation, compilateur et microarchitecture** | `-O3`, LTO, PGO, aliasing, branches, prédiction, dispatch, inlining, SIMD, intrinsics, désassemblage, pièges UB | TP 3 : microbenchmark d'un parseur et d'un matching |
| **4 : Mémoire, caches, TLB et NUMA** | Hiérarchie cache, fausse répartition, alignement, huge pages, `mlock`, first-touch, NUMA, allocateurs, défauts de page | TP 4 : fausse répartition, arène et placement NUMA |
| **5 : Concurrence, atomics et lock-free** | Modèle mémoire C++11+, `atomic`, acquire/release, fences, spinlocks, SPSC ring buffer, busy polling, affinité, TSAN | TP 5 : file SPSC sans verrou et test de stress |
| **6 : Réseau, sockets et I/O faible latence** | UDP multicast, TCP, options, non-bloquant, epoll, busy polling, `io_uring`, AF_XDP/DPDK, horodatage, zéro-copie | — |
| **7 : Décodage binaire, carnet et risque** | SBE/ITCH/FIX minimal, parseur zéro-copie, gaps de séquence, carnet compact, tables plates, risque pré-trade, kill switch, réconciliation | TP 6 : parseur, carnet et portail de risque |
| **8 : Mesure, benchmark et performance en CI** | `rdtsc`/`clock_gettime`, histogrammes, coordinated omission, warm-up, perf/PMU, flamegraphs, Google Benchmark, gates de régression | — |
| **9 : Architecture HFT et exploitation DevOps** | Topologie single-writer, handoff lock-free, événements, rejeu, observabilité, CI/CD, déploiement, rollback, runbook, sécurité | — |
| **10 : Projet final guidé** | Assemblage du moteur tick-to-trade, budget de latence, tests de défaillance, rejeu déterministe, audit et dossier d'exploitation | Projet intégrateur |

Les annexes contiennent un glossaire (A), des checklists de revue et de production (B), des sources primaires (C), un formulaire et un aide-mémoire de commandes (D), et les corrigés des TP et de l'examen (E).

## Les principes directeurs

1. **La correction d'abord, la performance ensuite.** Un benchmark rapide sur du code avec comportement indéfini, fuite mémoire ou data race ne prouve rien.
2. **Mesurer avant d'optimiser.** Définissez le point de mesure, la charge, le percentile et le coût de l'instrumentation. Un gain non reproductible n'est pas un gain.
3. **Le chemin critique ne doit pas allouer.** Pré-allouer, pré-toucher, verrouiller les pages et supprimer les appels système évitent des queues imprévisibles.
4. **La localité domine.** Layout compact, accès séquentiels, thread et buffer sur le même nœud NUMA, pas de partage inutile de lignes de cache.
5. **La simplicité est une optimisation.** Moins de couches, moins d'indirections, moins de synchronisation, moins de travail non borné.
6. **Chaque optimisation a un coût.** Lisibilité, portabilité, sécurité, maintenance et temps de build doivent être arbitrés explicitement.
7. **Le build fait partie du produit.** Un binaire reproductible, testé, analysé, signé et déployable est la seule unité de livraison crédible.
8. **Les benchmarks sont des tests.** Ils doivent tourner en CI avec une baseline, des seuils, un environnement contrôlé et une procédure claire en cas de régression.
9. **La production se prépare.** Kill switch, rejeu, réconciliation, métriques, logs bornés, rollback et runbook sont conçus avant l'incident.
10. **La sécurité n'est pas optionnelle.** Entrées non fiables, chaîne d'outils, dépendances, secrets et artefacts sont des surfaces d'attaque.

## Ce que ce cours n'est pas

Ce n'est pas un cours de finance quantitative ni une garantie de rentabilité : les stratégies, signaux et règles de risque sont simplifiés pour se concentrer sur l'ingénierie. Ce n'est pas non plus une introduction à un fournisseur de marché ou à une API propriétaire : les exemples utilisent des formats binaires génériques inspirés de SBE/ITCH/FIX et des sockets POSIX. Enfin, ce n'est pas un manuel de « micro-optimisation magique » : les gains durables viennent de la suppression des allocations, défauts de page, copies, verrous, appels système, branches imprévisibles et mesures biaisées.
<!-- DETAIL:FIN -->
