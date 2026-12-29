# Version condensée — C/C++ pour le HFT

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante.

## L'essentiel en 7 idées

### 1. La correction et un build reproductible passent avant la performance

L'UB (Undefined Behavior, comportement indéfini) regroupe les opérations laissées imprévisibles par le standard C/C++, comme un débordement signé ou une lecture hors bornes. Les sanitizers détectent ces fautes à l'exécution : ASan (AddressSanitizer) pour la mémoire, UBSan (UndefinedBehaviorSanitizer) pour l'UB et TSan (ThreadSanitizer) pour les courses de données. Un benchmark sur du code UB, avec fuite ou data race, ne prouve rien.

[Approfondir : qualité automatique et tests →](cours-complet.html#14-qualite-automatique-warnings-sanitizers-analyse-statique-et-tests)

### 2. Le hot path ne doit ni allouer, ni attendre, ni journaliser

Le hot path est le chemin exécuté à chaque message ou ordre : `malloc`, un verrou non borné, une socket bloquante ou un log synchrone y créent des latences imprévisibles. On préalloue des arènes (zones mémoire réservées une fois pour toutes), on pré-touche les pages et on déplace logs et reconnexion vers des threads froids. Un conteneur qui alloue par message provoque des défauts de page dans la boucle.

[Approfondir : arènes, pools et allocation déterministe →](cours-complet.html#24-arenes-pools-et-allocation-deterministe)

### 3. La disposition mémoire est une décision de performance

La largeur d'un type, l'endianness (ordre des octets), le padding d'alignement et l'ordre des champs décident des octets réellement occupés : `sizeof` n'est pas la somme des champs, et `offsetof`/`static_assert` vérifient ce layout. On choisit entre AoS (Array of Structures, objets complets contigus) et SoA (Structure of Arrays, un tableau par champ) selon les accès. Un champ mal placé double l'empreinte et fait toucher plus de lignes de cache.

[Approfondir : padding, alignement et ordre des champs →](cours-complet.html#22-padding-alignement-et-ordre-des-champs)

### 4. Cache, false sharing et NUMA dominent les accès mémoire

Un accès au cache L1 coûte quelques cycles, la DRAM distante plusieurs centaines, et des pages de 4 Ko multiplient les défauts de TLB (Translation Lookaside Buffer, cache des traductions d'adresses). Deux variables indépendantes sur la même ligne de cache de 64 octets, écrites par deux cœurs, déclenchent un ping-pong d'invalidations : c'est le false sharing. On aligne chaque compteur par cœur avec `alignas(64)` et on pré-touche les pages sur le bon nœud NUMA (Non-Uniform Memory Access).

[Approfondir : alignement, padding et false sharing →](cours-complet.html#42-alignement-padding-et-false-sharing)

### 5. Concurrence : propriété unique, SPSC et ordres mémoire

En single-writer, chaque état appartient à un seul thread, et une file SPSC (Single-Producer Single-Consumer) bornée transmet des messages sans verrou. Pour `std::atomic`, `relaxed` garantit l'atomicité sans ordonner les données, `release` publie ce qui précède une écriture, `acquire` rend ces écritures visibles à la lecture correspondante, et `seq_cst` ajoute un ordre total coûteux. On écrit le buffer puis on publie l'indice avec `release`, que le consommateur lit avec `acquire`.

[Approfondir : atomics et ordres mémoire →](cours-complet.html#51-atomics-et-ordres-memoire)

### 6. Du paquet au carnet : zéro copie et validation stricte

Le market data arrive souvent en UDP (User Datagram Protocol) multicast avec séquences et snapshots, tandis que l'order entry passe en TCP sur des sockets non bloquantes. Un message se lit comme une vue `std::span` sur le tampon reçu, sans copie ni allocation, en validant longueur et offsets avant toute lecture, puis en décodant les champs en big-endian (octet de poids fort en premier). Le carnet gère doublons ignorés, gaps avec buffer borné ou snapshot, et peut passer en état `incomplete`.

[Approfondir : décodage zéro-copie et validation →](cours-complet.html#71-decodage-zero-copie-et-validation)

### 7. La latence se juge sur une distribution, pas sur une moyenne

La latence se rapporte en percentiles (p50, p99, p99.9, max) après warm-up, et non en moyenne qui masque les pauses. La charge ouverte et l'attention au coordinated omission évitent de sous-estimer la queue quand le système ralentit. `perf` et les PMU (Performance Monitoring Unit) expliquent branches et cache misses, et une baseline en CI (Continuous Integration) détecte les régressions.

[Approfondir : histogrammes et percentiles →](cours-complet.html#82-histogrammes-et-percentiles)

## Les 5 pièges à éviter

- Optimiser ou lancer un benchmark avant d'avoir corrigé l'UB, les fuites et les data races.
- Allouer, journaliser ou prendre un verrou non borné dans la boucle chaude.
- Utiliser `volatile` comme synchronisation ou `relaxed` pour publier des données partagées.
- Faire confiance à une longueur réseau ou réappliquer un doublon sans validation ni fuzzing.
- Concevoir un risque pré-trade ou un kill switch qui alloue, oublie les ordres en vol ou n'autorise pas les annulations.

## Si vous ne retenez que cinq choses

- Un build reproductible, des tests et des sanitizers passent avant toute optimisation.
- Le hot path se gagne en supprimant allocations, copies, verrous et logs, pas par un flag magique.
- Layout compact, lignes de cache alignées, false sharing éliminé et placement NUMA maîtrisé font la vitesse.
- Single-writer et files SPSC bornées avec `release`/`acquire` donnent une concurrence prévisible, prouvée avec TSan.
- Un parseur ne fait jamais confiance à l'entrée, et une latence se juge sur p99/p99.9 reproductible.
