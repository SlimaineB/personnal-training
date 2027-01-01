# Annexe B : Checklists et modèles

<!-- ESSENTIEL:DEBUT -->
## En bref

- [ ] Périmètre, modes (`paper`, `live` interdit), limites et responsabilités écrits.
- [ ] Compilateur, version de libstdc++/libc, architecture cible et flags documentés.
- [ ] `CMakeLists.txt` avec cibles séparées (`lib`, `app`, `tests`, `bench`), warnings activés.
- [ ] Presets `debug`, `release`, `asan`, `tsan` et options explicites.
- [ ] Dépendances verrouillées et licences vérifiées.
- [ ] Configuration versionnée, schéma, bornes, validation au démarrage et hash loggé.
- [ ] Aucun secret dans le dépôt ; chargement par coffre/agent et permissions minimales.
- [ ] Arborescence claire (`include`, `src`, `tests`, `bench`, `config`, `scripts`, `docs`).
- [ ] CI qui construit, teste et exécute les sanitizers.
- [ ] Runbook, kill switch et procédure de reprise définis avant toute connexion réelle. - [ ] Le hot path alloue-t-il ? Vérifier `new`, conteneurs dynamiques, `std::string`, exceptions, `std::function`, appels de bibliothèques.
- [ ] Les structures sont-elles contiguës et alignées ? Le padding est-il compris et mesuré ?
- [ ] Y a-t-il des copies inutiles ou des passages par valeur d'objets lourds ?
- [ ] Les branches du hot path sont-elles prévisibles et testées ?
- [ ] Les appels système ou verrous sont-ils hors du hot path ?
- [ ] Les accès atomiques ont-ils l'ordre mémoire minimal nécessaire et correct ?
- [ ] Les buffers ont-ils des bornes vérifiées avant lecture/écriture ?
- [ ] Les erreurs sont-elles traitées sans exception non maîtrisée dans le hot path ?
- [ ] Le code est-il portable ou les extensions (intrinsics, `__attribute__`) sont-elles isolées et testées ?
- [ ] Les performances sont-elles mesurées sur la cible, avec fréquence et charge documentées ?

## Parcours du chapitre

- B.1 Nouveau projet C/C++ HFT
- B.2 Revue de code performance C++
- B.3 Checklist réseau et I/O
- B.4 Checklist concurrence et lock-free
- B.5 Checklist build et CI/CD
- B.6 Checklist benchmark et mesure
- B.7 Checklist incident et runbook
- B.8 Modèle d'ADR
- B.9 Modèle de rapport de benchmark
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## B.1 Nouveau projet C/C++ HFT

- [ ] Périmètre, modes (`paper`, `live` interdit), limites et responsabilités écrits.
- [ ] Compilateur, version de libstdc++/libc, architecture cible et flags documentés.
- [ ] `CMakeLists.txt` avec cibles séparées (`lib`, `app`, `tests`, `bench`), warnings activés.
- [ ] Presets `debug`, `release`, `asan`, `tsan` et options explicites.
- [ ] Dépendances verrouillées et licences vérifiées.
- [ ] Configuration versionnée, schéma, bornes, validation au démarrage et hash loggé.
- [ ] Aucun secret dans le dépôt ; chargement par coffre/agent et permissions minimales.
- [ ] Arborescence claire (`include`, `src`, `tests`, `bench`, `config`, `scripts`, `docs`).
- [ ] CI qui construit, teste et exécute les sanitizers.
- [ ] Runbook, kill switch et procédure de reprise définis avant toute connexion réelle.

## B.2 Revue de code performance C++

- [ ] Le hot path alloue-t-il ? Vérifier `new`, conteneurs dynamiques, `std::string`, exceptions, `std::function`, appels de bibliothèques.
- [ ] Les structures sont-elles contiguës et alignées ? Le padding est-il compris et mesuré ?
- [ ] Y a-t-il des copies inutiles ou des passages par valeur d'objets lourds ?
- [ ] Les branches du hot path sont-elles prévisibles et testées ?
- [ ] Les appels système ou verrous sont-ils hors du hot path ?
- [ ] Les accès atomiques ont-ils l'ordre mémoire minimal nécessaire et correct ?
- [ ] Les buffers ont-ils des bornes vérifiées avant lecture/écriture ?
- [ ] Les erreurs sont-elles traitées sans exception non maîtrisée dans le hot path ?
- [ ] Le code est-il portable ou les extensions (intrinsics, `__attribute__`) sont-elles isolées et testées ?
- [ ] Les performances sont-elles mesurées sur la cible, avec fréquence et charge documentées ?

## B.3 Checklist réseau et I/O

- [ ] Taille maximale des datagrammes connue et buffer au moins égale à cette taille.
- [ ] Chaque message est validé avant interprétation (longueur, bornes, champs).
- [ ] `recvfrom`/`recv` gère `EINTR`, `EAGAIN`, troncature et erreurs.
- [ ] Socket configuré explicitement (`SO_REUSEADDR`, buffers, `TCP_NODELAY` si TCP, multicast si applicable).
- [ ] Le thread réseau a une affinité CPU et des files dédiées ; les IRQ sont examinées.
- [ ] Horodatage à l'arrivée et source d'horloge documentés (noyau, NIC, PTP).
- [ ] Gaps, doublons, hors-ordre et pertes ont des tests et une politique.
- [ ] Aucun log bloquant ni allocation dans le callback de réception.
- [ ] Les descripteurs sont fermés sur tous les chemins d'erreur.
- [ ] Un plan de capacité (débit, rafale, buffer, CPU) est écrit.

## B.4 Checklist concurrence et lock-free

- [ ] Chaque état mutable a un propriétaire unique documenté.
- [ ] Les files sont bornées, avec politique de rejet/backpressure/arrêt.
- [ ] Les accès partagés sont atomiques ou synchronisés ; TSan est exécuté.
- [ ] Les ordres mémoire sont justifiés (`acquire`/`release` pour SPSC, `seq_cst` seulement si nécessaire).
- [ ] Les indices de file gèrent les débordements d'entiers (`size_t` modulo, masque puissance de 2).
- [ ] Les structures partagées sont alignées pour éviter le false sharing.
- [ ] L'arrêt des threads est propre, sans attente infinie ni destruction concurrente.
- [ ] Les scénarios de saturation, producteur arrêté, consommateur arrêté et exception sont testés.
- [ ] Le code évite les boucles d'attente sans `pause`/`yield` approprié et sans condition de sortie.

## B.5 Checklist build et CI/CD

- [ ] Build depuis un clone propre en une commande documentée.
- [ ] Versions de compilateur, CMake et dépendances épinglées.
- [ ] Warnings traités (`-Wall -Wextra -Wpedantic`, éventuellement `-Werror` sur le code projet).
- [ ] Jobs : format/lint, Release, tests, ASan/UBSan, TSan, fuzzing court, benchmark dédié.
- [ ] Tests reproductibles et indépendants de l'ordre/réseau ; temps d'exécution raisonnable.
- [ ] Artefact nommé avec version/commit, hash publié, binaire signé si production.
- [ ] SBOM généré et archivé avec l'artefact.
- [ ] Politique de licence et scan de vulnérabilités des dépendances.
- [ ] Séparation des secrets et des droits entre PR et environnement de production.
- [ ] Benchmark sur runner dédié, baseline versionnée, seuils explicables et revus.
- [ ] Rollback documenté et testé ; conservation des symboles de debug.

## B.6 Checklist benchmark et mesure

- [ ] Objectif mesuré clairement défini (latence, débit, coût CPU, queue).
- [ ] Environnement documenté : CPU, mère, BIOS, fréquence, OS, noyau, compilateur, flags.
- [ ] Warm-up et nombre d'échantillons suffisants pour les percentiles publiés.
- [ ] Travail non éliminé par le compilateur (`DoNotOptimize`, résultats consommés).
- [ ] Mesure en lots ou horloge adaptée ; coût de l'instrumentation évalué.
- [ ] Search de coordinated omission : boucle ouverte et boucle fermée comparées si latence.
- [ ] Variabilité inter-runs publiée (médiane, min/max ou écart-type).
- [ ] A/B alterné pour réduire les effets de dérive thermique.
- [ ] Aucun build Debug/ASan comparé à Release.
- [ ] Résultats et configuration conservés pour audit.

## B.7 Checklist incident et runbook

- [ ] Qualifier : impact trading, instruments, ordres ouverts, positions, depuis quand.
- [ ] Contenir : kill switch si risque, préserver logs/snapshots, éviter les actions destructrices.
- [ ] Vérifier l'état : flux market data, gaps, horloge, files, CPU, mémoire, réseau, configuration.
- [ ] Identifier la couche responsable et formuler une hypothèse à la fois.
- [ ] Corriger ou rollback selon le runbook ; ne jamais improviser de connexion de production.
- [ ] Vérifier la réconciliation (ordres, positions, séquences) avant reprise.
- [ ] Reprendre explicitement en mode contrôlé ; surveiller les métriques clés.
- [ ] Clore par un post-mortem sans recherche de faute avec actions datées et responsables.
- [ ] Mettre à jour tests, alertes et runbook à partir des leçons apprises.

## B.8 Modèle d'ADR

```text
Titre : ADR-00X — <decision courte>
Statut : propose | accepte | remplace | abandonne
Date : AAAA-MM-JJ
Contexte
- Contraintes, charge, matériel, équipe, risques, alternatives déjà envisagées.
Décision
- Ce qui est choisi, à quel périmètre, avec quelles interfaces.
Conséquences
- Positives, négatives, dettes techniques, impacts performance/exploitation/sécurité.
Mesure
- Comment vérifier que la décision tient (benchmark, SLO, tests, métriques).
Alternatives
- Options rejetées et raison du rejet.
```

## B.9 Modèle de rapport de benchmark

```text
Objectif :
Version / commit / hash artefact :
CPU, fréquence, OS, noyau, compilateur, flags :
Charge et méthode (warm-up, n, boucle ouverte/fermée) :
Résultats : p50 / p99 / p99.9 / max, débit, CPU, misses, migrations :
Variabilité inter-runs :
Comparaison baseline :
Limites et menaces sur la validité :
Conclusion et décision :
```
<!-- DETAIL:FIN -->
