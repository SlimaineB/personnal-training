# Parcours de révision : hft-cpu

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

> **À retenir** : le déterminisme s'obtient en comprenant chaque couche (du bit au plateau) puis en mesurant chaque hypothèse ; le raisonnement et la mesure comptent plus que les recettes.

## 3. La construction mentale

1. **Un cycle à 3 GHz dure un tiers de nanoseconde** : convertissez toujours les cycles en temps avec la fréquence réelle, pas la fréquence du TSC ni celle affichée par le governor.
2. **Le chemin de dépendances et la localité priment sur le nombre d'instructions** : un code court mais dépendant ou dispersé en mémoire peut être dix fois plus lent qu'un code plus long et local.
3. **La mémoire est une hiérarchie** : L1 à quelques cycles, DRAM à plusieurs centaines ; une ligne de cache de 64 octets se charge en entier ; le false sharing se corrige par l'alignement et la séparation des données écrites par des cœurs différents.
4. **Le TLB est le cache des traductions** : un TLB miss sur des tables froides s'ajoute au cache miss ; les pages géantes aident les accès aléatoires sur de grands buffers, pas les balayages séquentiels ; pré-toucher et pré-mapper évite les défauts et les shootdowns.
5. **Le NUMA se décide au premier toucher** : allouez et initialisez depuis le thread et le nœud qui utiliseront les données ; `mlock` ne choisit pas le nœud ; vérifiez avec `numastat` et `numa_map`.
6. **Chaque cœur a un propriétaire** : épinglez, isolez (`isolcpus`, `nohz_full`, `rcu_nocbs`), routez les IRQ et les kthreads hors du cœur critique, et mesurez le bruit avec `cyclictest` et des traces.
7. **La fréquence réelle et la stabilité comptent plus que le turbo théorique** : surveillez P-states, C-states, throttling thermique, limites de puissance et fréquence uncore avec `turbostat` et `cycles/ref-cycles`.
8. **Cohérence matérielle et modèle mémoire sont distincts** : utilisez `release`/`acquire` sur les indices d'un anneau SPSC, `relaxed` pour ses propres accès, un écrivain par donnée, des indices alignés sur des lignes séparées et une politique de saturation explicite.
9. **La queue de la distribution décide** : publiez p50, p99, p99.9, p99.99 et max avec le nombre d'événements ; corrigez la coordinated omission, chauffent les caches, alternez A/B/B/A et mesurez l'impact de l'instrumentation.
10. **Un système rapide est un système maîtrisé** : budget d'étages mesurés, pré-allocation, zéro allocation et zéro I/O dans le hot path, observabilité hors chemin, reprise et réconciliation, et revalidation après chaque changement de BIOS, de microcode ou de noyau.

## 4. Le mécanisme réel

Pour réviser efficacement, suivez quatre passes. **Première passe, les mécanismes** : relisez les chapitres 1 à 5 en gardant en tête la question « où va le temps ? » : cycles, dépendances, caches, TLB, DRAM locale ou distante. **Deuxième passe, le système** : chapitres 6 à 8, placement NUMA, ordonnancement et isolation, fréquence et BIOS ; à chaque notion, associez une commande de lecture (`lscpu -e`, `numactl -H`, `/proc/interrupts`, `turbostat`) et un ordre de grandeur. **Troisième passe, la concurrence et la mesure** : chapitres 9 et 10, modèle mémoire, anneaux SPSC, compteurs et traces ; vérifiez que vous savez expliquer pourquoi `relaxed` seul ne suffit pas et pourquoi un compteur global sature. **Quatrième passe, l'architecture** : chapitre 11, budget tick-to-trade, séparation chaud/froid, audit et exploitation. Terminez par les TP et les checklists du cours complet, puis par l'examen final : refaire les calculs de budget, lire une sortie `lscpu`, `perf stat` et `numactl` sans hésiter, et justifier chaque réglage par une mesure et un risque.

Une fiche de révision utile tient sur une page par thème : définitions (µop, ROB, IPC, MESI, RFO, TLB, page walk, THP, NUMA, first-touch, P-state, C-state, release/acquire, SPSC, coordinated omission), ordres de grandeur (cycle à 3 GHz, L1/L2/LLC/DRAM, page walk, ping-pong intra-socket, coût d'un page fault, latence C6), commandes réflexes et pièges. Entraînez-vous à convertir cycles et nanosecondes, à décoder une adresse virtuelle en indices de tables de pages, et à calculer l'effet d'un gain de fréquence ou d'un défaut de localité sur un chemin de 1 000 cycles.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **Un cycle à 3 GHz dure un tiers de nanoseconde**.
- [ ] Je peux expliquer sans notes : **Le chemin de dépendances et la localité priment sur le nombre d'instructions**.
- [ ] Je peux expliquer sans notes : **La mémoire est une hiérarchie**.
- [ ] Je peux expliquer sans notes : **Le TLB est le cache des traductions**.
- [ ] Je peux expliquer sans notes : **Le NUMA se décide au premier toucher**.
- [ ] Je peux expliquer sans notes : **Chaque cœur a un propriétaire**.
- [ ] Je peux expliquer sans notes : **La fréquence réelle et la stabilité comptent plus que le turbo théorique**.
- [ ] Je peux expliquer sans notes : **Cohérence matérielle et modèle mémoire sont distincts**.
- [ ] Je peux expliquer sans notes : **La queue de la distribution décide**.
- [ ] Je peux expliquer sans notes : **Un système rapide est un système maîtrisé**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
