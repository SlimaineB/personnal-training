# À retenir — C/C++ pour le HFT

Cette fiche rassemble les principes d'ingénierie attendus sur un chemin critique de trading : correction, déterminisme mémoire, concurrence, réseau, décodage et mesure. Elle sert de révision avant un entretien ou une revue de code, mais ne remplace pas les TP : les invariants se vérifient sur du code compilé, stressé et mesuré.

## Les notions expliquées simplement

1. **UB, sanitizers et build reproductible.** L'UB (Undefined Behavior, comportement indéfini) regroupe les opérations que le standard C/C++ laisse imprévisibles, comme un débordement signé ou une lecture hors bornes ; un build reproductible compile les mêmes sources avec les mêmes options et les mêmes dépendances. Les sanitizers sont des détecteurs d'erreurs à l'exécution : ASan (AddressSanitizer) pour la mémoire, UBSan (UndefinedBehaviorSanitizer) pour l'UB et TSan (ThreadSanitizer) pour les courses de données. Analogie : vérifier les fondations avant de chronométrer la façade. Pourquoi ça compte en production : un benchmark sur du code UB, avec fuite ou data race, ne prouve rien et peut masquer un crash ou un mauvais ordre au pire moment dans un hedge fund.

2. **Hot path sans allocation, attente ni log.** Le hot path est le chemin chaud exécuté à chaque message ou ordre : il ne doit pas appeler `malloc`, acquérir un verrou non borné, bloquer sur une socket ou journaliser de façon synchrone, car ces opérations ont des latences imprévisibles. On préalloue des arènes (zones mémoire réservées une fois pour toutes), on pré-touche les pages et on déplace logs et reconnexion vers des threads froids. Exemple : un conteneur qui alloue par message provoque des défauts de page dans la boucle. Pourquoi ça compte en production : c'est ce qui borne le p99 et évite qu'un pic d'allocation retarde un ordre pendant un mouvement de marché.

3. **Disposition mémoire : largeur, endianness, padding et AoS/SoA.** La largeur d'un type, l'endianness (ordre des octets en mémoire) et le padding d'alignement décident des octets réellement occupés : `sizeof` n'est pas la somme des champs, et `offsetof`/`static_assert` vérifient le layout. On choisit entre AoS (Array of Structures, chaque objet complet contigu) et SoA (Structure of Arrays, un tableau par champ) selon les accès. Analogie : ranger les vêtements par personne ou par type de vêtement selon ce qu'on veut attraper. Pourquoi ça compte en production : un champ mal ordonné ou un `alignas` mal placé double l'empreinte et fait toucher plus de lignes de cache, ce qui coûte des cycles sur chaque tick.

4. **Localité, TLB et NUMA.** Un accès au cache L1 coûte quelques cycles, la DRAM distante plusieurs centaines, et des pages de 4 Ko multiplient les défauts de TLB (Translation Lookaside Buffer, cache des traductions d'adresses). Le first-touch (premier accès qui alloue la page) choisit le nœud NUMA (Non-Uniform Memory Access) propriétaire de la page. Exemple : pré-toucher les pages sur le bon cœur avant de lancer la boucle évite de découvrir un placement distant en production. Pourquoi ça compte en production : une optimisation sans mesure des cache misses et du placement mémoire peut ralentir le chemin critique malgré un code plus « élégant ».

5. **False sharing et alignement des atomiques.** Deux variables indépendantes placées sur la même ligne de cache (64 octets en général) et écrites par deux cœurs déclenchent un ping-pong d'invalidations : c'est le false sharing. On aligne chaque compteur par cœur (`alignas(64)`) ou on agrège des compteurs locaux avant de les fusionner. Analogie : deux personnes qui écrivent sur deux coins de la même feuille se passent sans arrêt la page. Pourquoi ça compte en production : deux `std::atomic` voisins peuvent détruire le débit d'un moteur parallèle et faire varier la latence selon le placement des threads.

6. **Concurrence : propriété, SPSC et ordre mémoire.** En single-writer, chaque état appartient à un seul thread, et une file SPSC (Single-Producer Single-Consumer) bornée à indices monotones transmet des messages sans verrou. Les ordres mémoire de `std::atomic` ont un rôle précis : `relaxed` garantit l'atomicité sans ordonner les données, `release` publie ce qui précède une écriture, `acquire` rend ces écritures visibles à la lecture correspondante, et `seq_cst` ajoute un ordre total coûteux. Exemple : écrire le buffer puis publier l'indice avec `release`, que le consommateur lit avec `acquire`. Pourquoi ça compte en production : un `relaxed` sur les données ou `volatile` comme synchronisation produit une data race et des lectures périmées, à prouver avec TSan.

7. **Réseau basse latence : UDP multicast et TCP.** Le market data arrive souvent en UDP (User Datagram Protocol) multicast avec séquences et snapshots, tandis que l'order entry passe en TCP, tous deux sur des sockets non bloquantes et des mécanismes comme `epoll` ou `io_uring`, avec `TCP_NODELAY` pour désactiver le buffering de Nagle. Les datagrammes doivent être lus dans un buffer assez grand pour ne pas être tronqués, et les timestamps se prennent aux frontières sans logger dans la boucle. Analogie : la radio diffuse en continu (UDP), le téléphone confirme chaque échange (TCP). Pourquoi ça compte en production : un `recv` bloquant ou un datagramme tronqué transforme un flux de marché en trou de séquence et en décisions fausses.

8. **Parseur zéro-copie et carnet d'ordres.** Un message se lit comme une vue `std::span` sur le tampon reçu, sans copie ni allocation, en validant longueur et offsets avant toute lecture ; les champs sont décodés en big-endian (octet de poids fort en premier) à des positions vérifiées. Le carnet d'ordres gère séquences, doublons ignorés, gaps avec buffer borné ou snapshot, et peut passer dans un état `incomplete`. Analogie : lire une lettre en vérifiant qu'elle tient dans l'enveloppe avant d'en croire le contenu. Pourquoi ça compte en production : faire confiance à une longueur annoncée ou réappliquer un doublon ouvre une lecture hors bornes ou un carnet incohérent, et un flux hostile arrive tôt ou tard.

9. **Risque pré-trade et kill switch.** Avant chaque ordre, le risque pré-trade vérifie instrument, quantité, position, notionnel (valeur de l'ordre), débit, prix et cohérence du carnet ; le kill switch bloque les nouveaux ordres tout en autorisant annulations et réconciliation. Ces deux composants doivent être testés, idempotents et sans allocation ni verrou non borné dans le chemin chaud. Analogie : le frein de secours et le disjoncteur d'une machine, qu'on essaie avant l'incident. Pourquoi ça compte en production : un risque qui dépend d'une allocation ou oublie les ordres en vol peut laisser passer un ordre fatigué ou empêcher de tout annuler quand le marché s'emballe.

10. **Mesure de latence : distribution, charge ouverte et baseline.** Une latence se juge sur une distribution (p50, p99, p99.9, max) après warm-up, pas sur une moyenne qui cache les pauses ; la charge ouverte et l'attention au coordinated omission évitent de sous-estimer la queue quand le système ralentit. `perf` et les PMU (Performance Monitoring Unit) expliquent branches et cache misses, et une baseline en CI (Continuous Integration) détecte les régressions. Analogie : regarder le temps du dernier coureur, pas seulement la moyenne du peloton. Pourquoi ça compte dans un hedge fund : une régression invisible sur la moyenne peut dégrader le p99 tick-to-trade et coûter cher avant qu'un dashboard ne la voie.

## L'essentiel en 10 idées

1. **La correction d'abord, la performance ensuite.** Un benchmark sur du code avec UB, fuite ou data race ne prouve rien. Le socle est un build reproductible avec warnings, sanitizers et tests ; le piège est d'optimiser avant de traiter ces erreurs.

2. **Le hot path ne doit ni allouer, ni attendre, ni journaliser.** Allocations, défauts de page, verrous et logs synchrones créent des latences non bornées. Préallouez des arènes, pré-touchez les pages et déplacez logs et reconnexion hors du chemin critique ; le piège est un conteneur qui alloue par message.

3. **La disposition mémoire est une décision de performance.** Largeur fixe, endianness, padding, alignement, compacité et AoS/SoA changent les lignes de cache touchées. Un champ mal ordonné ou un `alignas` mal placé double l'empreinte ; le piège est de croire que `sizeof` est la somme des champs.

4. **Localité, TLB et NUMA dominent les accès mémoire.** L1 coûte quelques cycles, DRAM distante plusieurs centaines, et des pages de 4 Ko multiplient les TLB misses. Le first-touch choisit le nœud des pages ; le piège est d'optimiser sans mesurer cache misses et placement.

5. **False sharing et compteurs partagés tuent la concurrence.** Deux variables sur la même ligne de cache écrites par des cœurs différents provoquent un ping-pong d'invalidations. Alignez les atomiques par cœur (`alignas(64)`) et agrégez des compteurs locaux ; le piège est de croire deux `std::atomic` indépendants.

6. **La concurrence se raisonne en propriété et en publication.** Le single-writer possède chaque état dans un thread, avec des files SPSC bornées à indices monotones. `relaxed` garantit l'atomicité sans ordonner les données ; `release`/`acquire` publient le contenu et TSan valide l'absence de course. Le piège est `relaxed` sur les données ou `volatile` comme synchronisation.

7. **Le réseau faible latence se conçoit autour de la perte et du temps.** UDP multicast porte le market data avec séquences et snapshots ; TCP sert l'order entry avec `TCP_NODELAY`, sockets non bloquantes, `epoll`/`io_uring` ou busy polling. Les timestamps se prennent aux frontières, sans logger dans la boucle ; le piège est de bloquer dans `recv` ou de tronquer un datagramme.

8. **Un parseur et un carnet traitent une entrée hostile.** Un message se lit sans copie, en validant longueur et offsets avant toute lecture. Le carnet gère séquences, doublons, gaps, réordonnancement borné et état `incomplete` ; le piège est de faire confiance à la longueur annoncée ou de réappliquer un doublon.

9. **Risque pré-trade et kill switch sont des composants testés.** Avant chaque ordre, on vérifie instrument, quantité, position, notionnel, débit, prix et cohérence du carnet. Le kill switch bloque les nouveaux ordres mais autorise annulations et réconciliation ; le piège est de dépendre d'une allocation ou d'oublier les ordres en vol.

10. **La mesure est un test, pas une impression.** Une latence se rapporte en distribution (p50, p99, p99.9, max), avec warm-up et attention au coordinated omission. `perf`/PMU expliquent branches et cache misses, et une baseline en CI détecte les régressions ; le piège est la moyenne, un seul run ou l'instrumentation dans le hot path.

## Le modèle mental en une page

```text
Flux marché (UDP multicast / TCP)
        │
        ▼
[Socket non bloquante] ──► tampon / datagramme
        │
        ▼
[Parseur zéro-copie sur std::span] ──► validation longueur, bornes, type
        │                              (aucune allocation, aucune copie)
        ▼
[Séquence] ──► doublon ? ignorer │ gap ? buffer borné / snapshot / incomplete
        │
        ▼
[Carnet compact : tableaux plats] ──► top-of-book, niveaux, état cohérent
        │
        ▼
[Stratégie] ──► [Risque pré-trade] ──► [Kill switch] ──► socket d'envoi
        │
        └── chemins froids : logs bornés, métriques, snapshot, réconciliation
```

Chaque étage du tick-to-trade a un coût borné et une responsabilité claire, et aucun étage chaud ne dépend d'une allocation ou d'un accès disque. Les timestamps à la réception, après décodage, à la décision et à l'émission révèlent où passe le temps ; logs et snapshots sortent du flux principal.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Qualité avant perf | `-Wall -Wextra -Wpedantic`, presets ASan/UBSan et TSan, `ctest` | Warnings, erreurs sanitizers, tests | Combiner ASan et TSan |
| Hot loop suspecte | `perf stat -e cycles,instructions,branch-misses,cache-misses ./app` | Cycles, branches ratées, cache misses | Optimiser sans baseline |
| Appels inattendus | `perf record -g`, `objdump -d -C`, `size` | `malloc`, `memcpy`, `mutex`, divisions | Lire le désassemblage sans profil |
| Layout et allocation | `sizeof`, `offsetof`, `static_assert`, surchargeur de `new`, arène | Padding, taille finale, `malloc` dans le hot path | Croire que `std::string` courte n'alloue pas |
| False sharing et NUMA | `perf c2c`, `alignas(64)`, `numactl -H`, `numastat -p <pid>` | Lignes contestées, pages par nœud | Deux atomiques sur la même ligne |
| Défauts de page | Pré-toucher, `mlock`, huge pages, `/proc/<pid>/status` | `minflt`/`majflt`, `RssAnon`, `AnonHugePages` | Découvrir un défaut majeur dans le hot path |
| File SPSC | Stress test + TSan, indices monotones, `alignas(64)` | Producteur/consommateur uniques, capacité | Réutiliser un slot non consommé |
| Socket réseau | `ss -tinp`, `SO_TIMESTAMPING`, buffers dimensionnés | `Recv-Q`, retrans, horodatage | Bloquer dans `recv`, buffer trop petit |
| Parseur hostile | Fuzzing, messages tronqués/gaps, ASan/UBSan | Bornes, séquences, erreurs | Lire la charge avant de valider sa longueur |
| Benchmark | Histogrammes p50/p99/p99.9, plusieurs runs, charge ouverte | Queue de latence, coordinated omission | Moyenne seule, warm-up absent |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Optimiser avant de corriger | Gain illusoire sur du code UB ou buggé | Tests, sanitizers, baseline, puis profil |
| Allouer dans le hot path | Pics et contention imprévisibles | Arènes/pools préalloués, pré-touch, libération groupée |
| Utiliser `volatile` comme synchronisation | Data race et comportement indéfini | `std::atomic` avec `release`/`acquire` |
| `relaxed` sur la publication des données | Le consommateur lit des données périmées | Écrire les données, `release` sur l'indice, `acquire` à la lecture |
| Faire confiance à la longueur réseau | Lecture hors bornes, crash, faille | Vérifier taille et offsets avant chaque lecture, fuzzer |
| Moyenne de latence seule | Queue et pauses invisibles | Histogrammes, percentiles, charge ouverte |

## Ce qu'il faut savoir expliquer à l'oral

**Pourquoi le hot path ne doit-il pas allouer ?** Une allocation peut prendre un verrou, déclencher un défaut de page ou un appel système, avec un coût variable selon la fragmentation. Préallouer et pré-toucher déplace ce coût au démarrage.

**Quelle différence entre `relaxed`, `acquire` et `release` ?** `relaxed` garantit seulement l'atomicité ; `release` publie ce qui précède l'écriture, et `acquire` rend ces écritures visibles à la lecture correspondante. C'est le minimum pour publier un buffer via un indice, tandis que `seq_cst` ajoute un ordre total coûteux.

**Qu'est-ce que le false sharing et comment le corriger ?** C'est le partage d'une ligne de cache de 64 octets par des variables indépendantes écrites sur deux cœurs. Alignez chaque compteur (`alignas(64)`), ajoutez du padding ou agrégez des compteurs par cœur.

**Comment écrire un parseur zéro-copie et sûr ?** On reçoit une vue `std::span`, on valide l'en-tête et la longueur avant de lire la charge, puis on lit des champs fixes en big-endian à des offsets validés. Un doublon est ignoré ; un gap déclenche buffer borné ou snapshot, et le carnet peut être marqué `incomplete`.

**Comment concevoir un kill switch utile ?** Il bloque les nouveaux ordres tout en laissant passer annulations et réconciliation, et il est idempotent et testé régulièrement. Le risque reste local, borné, sans allocation ni verrou non borné ; les rejets sont comptés sans bloquer le hot path.

**Comment mesurer une latence sans se tromper ?** Horodatez aux frontières avec une horloge monotone, agrégez des histogrammes (p50, p99, p99.9, max) après warm-up, et utilisez une charge ouverte pour éviter le coordinated omission. Comparez à une baseline versionnée et complétez avec `perf`.

## Mini-scénario

1. **Alerte** : après une livraison, le p99 tick-to-trade passe de 25 µs à 300 µs alors que la moyenne reste à 30 µs et que la charge est identique. On vérifie d'abord que le benchmark est comparable (fréquence, affinité).
2. **Localiser** : les timestamps montrent que réception et décodage sont stables, mais que le carnet explose en queue. `perf record` et `perf stat` révèlent cycles, cache misses et branches ratées supplémentaires sur ce segment.
3. **Observer** : le diff a remplacé un tableau plat par une `std::map` et ajouté un `std::string` formaté dans la boucle. Les compteurs d'allocation montrent des `malloc`/`free` dans le hot path et les défauts de page augmentent.
4. **Confirmer** : `perf c2c` et `objdump` montrent les accès dispersés et les appels inattendus ; TSan/ASan ne signalent pas de course, mais les histogrammes confirment une queue liée aux allocations et cache misses : la cause est le layout.
5. **Corriger et valider** : revenir à une table plate préallouée, supprimer la chaîne du hot path et déplacer le log vers un tampon borné consommé par un thread froid. Relancer plusieurs mesures en charge ouverte avec baseline ; le p99 revient sous 30 µs, puis on déploie en canari avec retour arrière préparé.

## Si vous ne retenez que cinq choses

La correction et un build reproductible passent avant toute optimisation : sans tests ni sanitizers, un chiffre rapide ne vaut rien.

Le hot path se gagne en supprimant allocations, défauts de page, copies, verrous et logs, pas par un flag magique.

La localité prime : layout compact, lignes de cache alignées, false sharing éliminé, pages pré-touchées et placement NUMA maîtrisé.

En concurrence, single-writer et files SPSC bornées avec `release`/`acquire` donnent un comportement prévisible, à prouver avec TSan.

Un parseur ne fait jamais confiance à l'entrée, un carnet gère gaps et doublons, et une latence se juge sur p99/p99.9 reproductible.
