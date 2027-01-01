# Annexe A : Glossaire

<!-- ESSENTIEL:DEBUT -->
## En bref

- **Allocation** : réservation de mémoire dynamique (`new`, `malloc`, conteneurs) ; dans le hot path, une allocation introduit un coût non borné et un risque de contention.
- **Arène** (*arena*) : zone mémoire pré-allouée dont on distribue des blocs par simple incrément ou liste libre ; la libération est souvent groupée.
- **`alignas`** : spécifie l'alignement requis d'une variable ou d'un type ; `alignas(64)` aligne sur une ligne de cache typique (à vérifier sur l'architecture cible).
- **`auto`** : déduction automatique du type par le compilateur à partir de l'initialiseur ; ne change pas le type à l'exécution.
- **`constexpr`** : expression ou fonction évaluable à la compilation lorsqu'elle satisfait les contraintes ; utile pour les constantes et validations statiques.
- **`consteval`** : fonction obligatoirement évaluée à la compilation (C++20).
- **Dangling pointer / référence** : pointeur ou référence vers un objet détruit ; source classique de comportement indéfini.
- **Déplacement** (*move*) : transfert des ressources d'un objet vers un autre via une rvalue ; l'état de la source après déplacement doit être valide mais non spécifié.
- **Déréférencement** : accès à la valeur pointée ; doit respecter la durée de vie et l'alignement.
- **Durée de vie** : intervalle pendant lequel un objet existe ; dépasser la fin de vie est un comportement indéfini.
- **Exception safety** : garanties qu'une opération laisse le programme dans un état valide quand une exception survient (basique, forte, `noexcept`).
- **Famille `std::atomic`** : types supportant des opérations atomiques et des ordres mémoire ; indispensable pour les fichiers SPSC/MPMC.
- **Faux partage** (*false sharing*) : deux variables sur la même ligne de cache modifiées par des cœurs différents, provoquant des invalidations coûteuses.
- **HOT path** : chemin critique exécuté à chaque événement; opposé au *cold path* (démarrage, erreur, reprise).
- **Ligne de cache** : unité de transfert entre mémoire et cache, généralement 64 octets sur x86_64 (mesurer sur la cible).
- **Memory order** : contrainte d'ordonnancement mémoire pour les atomiques (`relaxed`, `acquire`, `release`, `acq_rel`, `seq_cst`).
- **`noexcept`** : promesse qu'une fonction ne propage pas d'exception ; permet certaines optimisations et garantit l'appel à `std::terminate` sinon.
- **Padding** : octets insérés pour satisfaire l'alignement des membres d'une structure ; il fait partie de la taille et de la disposition.
- **`placement new`** : construction d'un objet dans une zone mémoire déjà allouée, par exemple un emplacement d'arène.
- **RAII** (*Resource Acquisition Is Initialization*) : acquisition d'une ressource dans un constructeur et libération dans le destructeur ; base de `unique_ptr`, `lock_guard`, fichiers, sockets.
- **Rvalue / lvalue** : catégories de valeur ; une lvalue désigne un objet persistant, une rvalue un temporaire ou une valeur déplaçable.
- **`std::span`** : vue non propriétaire sur une séquence contiguë (pointeur + taille), sans allocation.
- **`std::string_view`** : vue non propriétaire sur des caractères ; ne possède pas les données et ne garantit pas la terminaison nulle.
- **Standard-layout** : catégorie de type dont la disposition est compatible avec le C et pour laquelle `offsetof` est utilisable.
- **Strict aliasing** : règle interdisant d'accéder au même objet via des types incompatibles ; les violations sont du comportement indéfini.
- **Trivially copyable** : type dont la copie peut être réalisée octet par octet avec `memcpy` sans violer sa sémantique.
- **UB** (*Undefined Behavior*) : comportement non défini par le standard ; le compilateur peut en supposer l'absence et produire des résultats inattendus.
- **Valeur non spécifiée / valide mais non spécifiée** : état légal après un déplacement ou une opération partielle ; ne pas présumer du contenu.
- **Zone mémoire** : objet alloué dont il faut gérer l'alignement, la taille, la durée de vie et l'accès concurrent. - **Branch misprediction** : prédiction erronée d'une branche, causant un vidage du pipeline ; un `perf stat` permet de la suivre.
- **Cache L1/L2/L3** : niveaux de cache; latences et tailles varient selon le CPU ; les accès contigus et prévisibles sont favorisés.
- **Compteur PMU** : compteur matériel de performance (cycles, instructions, miss, branches) lisible par `perf`.
- **Coordinated omission** : biais où un générateur en boucle fermée omet d'envoyer pendant une pause, masquant la queue de latence.
- **Débit vs latence** : nombre d'opérations par unité de temps vs temps d'une opération ; un système peut avoir un bon débit et une mauvaise queue.
- **Flamegraph** : visualisation agrégée de piles d'appels échantillonnées, utile pour repérer les points chauds.
- **Huge pages** : pages mémoire de grande taille (par exemple 2 Mo ou 1 Go) réduisant la pression sur le TLB.
- **Latence** : temps entre l'événement et sa prise en compte ; en HFT, on raisonne en ns/µs et en distribution.
- **NUMA** : architecture où la mémoire est attachée à des nœuds CPU ; un accès distant est plus lent.
- **Percentile (p50, p99, p99.9)** : valeur sous laquelle se trouve un pourcentage donné des observations ; sensible aux faibles effectifs pour les queues.
- **P50 / médiane** : valeur qui sépare 50 % des observations ; moins sensible aux valeurs extrêmes que la moyenne.
- **Prefetch** : instruction ou indice pour charger une ligne de cache avant son usage ; peut aider ou nuire selon la charge.
- **Skid** : décalage entre la fin de l'événement échantillonné et l'interruption de `perf`/PMU, qui attribue l'échantillon à l'instruction suivante.
- **TLB** : cache de traduction d'adresses virtuelles vers physiques ; ses miss coûtent cher.
- **Turbo / fréquence dynamique** : la fréquence CPU varie selon la charge et la thermique ; les mesures doivent documenter ou stabiliser la fréquence.

## Parcours du chapitre

- A.1 Langage C et C++
- A.2 Performance, microarchitecture et mesure
- A.3 Réseau et HFT
- A.4 Concurrence et architecture
- A.5 DevOps, sécurité et exploitation
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## A.1 Langage C et C++

- **Allocation** : réservation de mémoire dynamique (`new`, `malloc`, conteneurs) ; dans le hot path, une allocation introduit un coût non borné et un risque de contention.
- **Arène** (*arena*) : zone mémoire pré-allouée dont on distribue des blocs par simple incrément ou liste libre ; la libération est souvent groupée.
- **`alignas`** : spécifie l'alignement requis d'une variable ou d'un type ; `alignas(64)` aligne sur une ligne de cache typique (à vérifier sur l'architecture cible).
- **`auto`** : déduction automatique du type par le compilateur à partir de l'initialiseur ; ne change pas le type à l'exécution.
- **`constexpr`** : expression ou fonction évaluable à la compilation lorsqu'elle satisfait les contraintes ; utile pour les constantes et validations statiques.
- **`consteval`** : fonction obligatoirement évaluée à la compilation (C++20).
- **Dangling pointer / référence** : pointeur ou référence vers un objet détruit ; source classique de comportement indéfini.
- **Déplacement** (*move*) : transfert des ressources d'un objet vers un autre via une rvalue ; l'état de la source après déplacement doit être valide mais non spécifié.
- **Déréférencement** : accès à la valeur pointée ; doit respecter la durée de vie et l'alignement.
- **Durée de vie** : intervalle pendant lequel un objet existe ; dépasser la fin de vie est un comportement indéfini.
- **Exception safety** : garanties qu'une opération laisse le programme dans un état valide quand une exception survient (basique, forte, `noexcept`).
- **Famille `std::atomic`** : types supportant des opérations atomiques et des ordres mémoire ; indispensable pour les fichiers SPSC/MPMC.
- **Faux partage** (*false sharing*) : deux variables sur la même ligne de cache modifiées par des cœurs différents, provoquant des invalidations coûteuses.
- **HOT path** : chemin critique exécuté à chaque événement; opposé au *cold path* (démarrage, erreur, reprise).
- **Ligne de cache** : unité de transfert entre mémoire et cache, généralement 64 octets sur x86_64 (mesurer sur la cible).
- **Memory order** : contrainte d'ordonnancement mémoire pour les atomiques (`relaxed`, `acquire`, `release`, `acq_rel`, `seq_cst`).
- **`noexcept`** : promesse qu'une fonction ne propage pas d'exception ; permet certaines optimisations et garantit l'appel à `std::terminate` sinon.
- **Padding** : octets insérés pour satisfaire l'alignement des membres d'une structure ; il fait partie de la taille et de la disposition.
- **`placement new`** : construction d'un objet dans une zone mémoire déjà allouée, par exemple un emplacement d'arène.
- **RAII** (*Resource Acquisition Is Initialization*) : acquisition d'une ressource dans un constructeur et libération dans le destructeur ; base de `unique_ptr`, `lock_guard`, fichiers, sockets.
- **Rvalue / lvalue** : catégories de valeur ; une lvalue désigne un objet persistant, une rvalue un temporaire ou une valeur déplaçable.
- **`std::span`** : vue non propriétaire sur une séquence contiguë (pointeur + taille), sans allocation.
- **`std::string_view`** : vue non propriétaire sur des caractères ; ne possède pas les données et ne garantit pas la terminaison nulle.
- **Standard-layout** : catégorie de type dont la disposition est compatible avec le C et pour laquelle `offsetof` est utilisable.
- **Strict aliasing** : règle interdisant d'accéder au même objet via des types incompatibles ; les violations sont du comportement indéfini.
- **Trivially copyable** : type dont la copie peut être réalisée octet par octet avec `memcpy` sans violer sa sémantique.
- **UB** (*Undefined Behavior*) : comportement non défini par le standard ; le compilateur peut en supposer l'absence et produire des résultats inattendus.
- **Valeur non spécifiée / valide mais non spécifiée** : état légal après un déplacement ou une opération partielle ; ne pas présumer du contenu.
- **Zone mémoire** : objet alloué dont il faut gérer l'alignement, la taille, la durée de vie et l'accès concurrent.

## A.2 Performance, microarchitecture et mesure

- **Branch misprediction** : prédiction erronée d'une branche, causant un vidage du pipeline ; un `perf stat` permet de la suivre.
- **Cache L1/L2/L3** : niveaux de cache; latences et tailles varient selon le CPU ; les accès contigus et prévisibles sont favorisés.
- **Compteur PMU** : compteur matériel de performance (cycles, instructions, miss, branches) lisible par `perf`.
- **Coordinated omission** : biais où un générateur en boucle fermée omet d'envoyer pendant une pause, masquant la queue de latence.
- **Débit vs latence** : nombre d'opérations par unité de temps vs temps d'une opération ; un système peut avoir un bon débit et une mauvaise queue.
- **Flamegraph** : visualisation agrégée de piles d'appels échantillonnées, utile pour repérer les points chauds.
- **Huge pages** : pages mémoire de grande taille (par exemple 2 Mo ou 1 Go) réduisant la pression sur le TLB.
- **Latence** : temps entre l'événement et sa prise en compte ; en HFT, on raisonne en ns/µs et en distribution.
- **NUMA** : architecture où la mémoire est attachée à des nœuds CPU ; un accès distant est plus lent.
- **Percentile (p50, p99, p99.9)** : valeur sous laquelle se trouve un pourcentage donné des observations ; sensible aux faibles effectifs pour les queues.
- **P50 / médiane** : valeur qui sépare 50 % des observations ; moins sensible aux valeurs extrêmes que la moyenne.
- **Prefetch** : instruction ou indice pour charger une ligne de cache avant son usage ; peut aider ou nuire selon la charge.
- **Skid** : décalage entre la fin de l'événement échantillonné et l'interruption de `perf`/PMU, qui attribue l'échantillon à l'instruction suivante.
- **TLB** : cache de traduction d'adresses virtuelles vers physiques ; ses miss coûtent cher.
- **Turbo / fréquence dynamique** : la fréquence CPU varie selon la charge et la thermique ; les mesures doivent documenter ou stabiliser la fréquence.

## A.3 Réseau et HFT

- **AF_XDP** : socket de paquets utilisant XDP pour échanger des paquets entre la NIC et l'espace utilisateur via des anneaux et une UMEM.
- **Busy polling** : attente active sur un socket ou une file pour réduire la latence de réveil, au prix de CPU.
- **Coalescence d'interruptions** : regroupement d'interruptions réseau pour réduire leur coût ; peut augmenter la latence.
- **Datagramme** : unité de message UDP, non fragmentée par la couche applicative ; préserve les frontières de message mais pas la livraison.
- **DPDK** : ensemble de bibliothèques pour piloter des NIC depuis l'espace utilisateur en polling.
- **`epoll`** : mécanisme Linux de surveillance de nombreux descripteurs et notification d'événements.
- **`io_uring`** : interface Linux asynchrone basée sur des anneaux partagés pour les opérations d'I/O.
- **Kernel bypass** : contournement de la pile réseau du noyau par une application ou une bibliothèque dédiée.
- **Multicast** : diffusion d'un flux vers un groupe d'abonnés ; UDP multicast est courant pour le market data.
- **Nagle** : algorithme TCP regroupant les petits envois ; `TCP_NODELAY` le désactive.
- **RSS / RPS / XPS** : mécanismes de répartition des flux et de traitement réseau sur plusieurs cœurs/files.
- **`SO_BUSY_POLL`** : option de polling actif côté noyau pour certains sockets.
- **`SO_TIMESTAMPING`** : option d'horodatage des paquets (noyau ou matériel selon le support).
- **Tick-to-trade** : latence entre la réception d'un événement de marché et l'envoi d'un ordre réactif.
- **vDSO** : zone de code du noyau mappée en espace utilisateur permettant certains appels (dont l'horloge) sans transition complète.

## A.4 Concurrence et architecture

- **Acquire / release** : paire de barrières assurant qu'une écriture `release` est visible avant une lecture `acquire` correspondante.
- **Backpressure** : ralentissement ou rejet en amont lorsque l'aval est saturé ; une file doit définir sa politique.
- **Data race** : accès concurrent à une même donnée dont au moins un est une écriture, sans synchronisation ; comportement indéfini en C++.
- **Idempotence** : propriété d'une opération qui peut être répétée sans changer le résultat au-delà de la première application.
- **Kill switch** : mécanisme d'arrêt d'urgence des nouveaux ordres, tout en permettant les annulations et la réconciliation.
- **Lock-free** : algorithmes dont la progression globale ne dépend pas d'un thread bloqué ou tué ; ne signifie pas sans attente.
- **MPMC / MPSC / SPSC** : files multi-producteurs/multi-consommateurs, multi-producteurs/consommateur unique, producteur unique/consommateur unique.
- **Reconciling** : état où le système compare son état local (carnet, ordres, positions) avec la source de vérité et corrige les écarts.
- **Single-writer** : principe où un seul thread modifie un état donné, ce qui élimine les verrous et simplifie la cohérence.
- **Snapshot** : copie cohérente d'un état à un instant/une séquence donnée, utilisée pour redémarrer ou rattraper un flux.
- **SPSC** : file à un producteur et un consommateur, souvent implémentée avec des indices atomiques et un buffer circulaire.
- **Thread pinning / affinité CPU** : fixation d'un thread à un ou plusieurs cœurs pour réduire migrations et interférences.
- **Wait-free** : progression bornée de chaque opération en un nombre fini d'étapes, quelle que soit la charge.

## A.5 DevOps, sécurité et exploitation

- **ADR** : document court de décision d'architecture (contexte, options, décision, conséquences).
- **Artifact / artefact** : binaire, archive ou paquet produit par le build et promu entre environnements.
- **ASan / UBSan / TSan** : sanitizers Clang/GCC pour mémoire, comportement indéfini et data races ; instrumentent le programme et changent ses performances.
- **Baseline** : résultat de référence versionné auquel on compare un benchmark pour détecter une régression.
- **Build hermétique** : build isolé des ressources externes non déclarées et reproductible.
- **Canary** : déploiement progressif sur un sous-ensemble limité avant généralisation.
- **CI/CD** : intégration continue et livraison/déploiement continu.
- **Configuration as code** : configuration versionnée, revue, validée et déployée par des mécanismes automatisés.
- **Fuzzing** : génération aléatoire ou guidée d'entrées pour trouver des crashs et des comportements incorrects.
- **Kill switch (exploitation)** : procédure d'arrêt d'urgence, ici centrée sur le risque de trading ; à tester régulièrement.
- **Post-mortem** : analyse sans recherche de faute d'un incident, avec chronologie, causes, actions correctives et préventives.
- **Reproductibilité** : capacité à reconstruire un artefact identique ou vérifiable à partir des mêmes sources et outils.
- **Runbook** : procédure opérationnelle pas à pas pour diagnostiquer, contenir, reprendre et escalader un incident.
- **SBOM** (*Software Bill of Materials*) : inventaire des composants logiciels et de leurs versions/relations, utile à la sécurité de la chaîne d'approvisionnement.
- **Secret** : information sensible (clé, jeton, mot de passe) à ne jamais commiter ni journaliser ; à charger depuis un coffre ou un agent d'identité.
- **SLSA** : cadre de niveaux de sécurité pour la chaîne d'approvisionnement logicielle (provenance, isolation du build, revue).
- **Staging** : environnement de préproduction aussi proche que possible de la production.
- **Static analysis** : analyse du code sans exécution (clang-tidy, analyzers, vérificateurs de règles).
<!-- DETAIL:FIN -->
