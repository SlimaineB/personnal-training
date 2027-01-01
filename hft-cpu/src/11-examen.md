# Examen final : CPU & HFT

<!-- ESSENTIEL:DEBUT -->
## En bref

**Durée conseillée** : 1 h 30 · **Sans documents** pour la partie 1, **avec documents et calculatrice** pour les parties 2 et 3. Les corrigés détaillés sont en **annexe E**. **Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif n'est pas de mémoriser des commandes, mais de démontrer un raisonnement rigoureux : hypothèse, mesure, interprétation, décision, limites.

## Parcours du chapitre

- Partie 1 : Questions de compréhension (30 points)
- Partie 2 : Analyse et calcul (30 points)
- Partie 3 : Études de cas (40 points)
- Grille d'évaluation
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée conseillée** : 1 h 30 · **Sans documents** pour la partie 1, **avec documents et calculatrice** pour les parties 2 et 3. Les corrigés détaillés sont en **annexe E**.

**Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif n'est pas de mémoriser des commandes, mais de démontrer un raisonnement rigoureux : hypothèse, mesure, interprétation, décision, limites.

## Partie 1 : Questions de compréhension (30 points)

Répondez en 3 à 6 lignes par question, en justifiant.

1. **(3 pts)** Pourquoi une moyenne de latence de 20 µs avec un p99.9 de 5 ms est-elle incompatible avec un système HFT censé être déterministe ? Quelles métriques complémentaires suivriez-vous ?
2. **(3 pts)** Expliquez la *coordinated omission* dans un générateur de charge. Donnez un exemple concret où la distribution mesurée est flatteuse à tort.
3. **(3 pts)** Un compteur global est incrémenté par 8 threads sur 8 cœurs. Le débit s'effondre quand on passe de 1 à 8 threads. Expliquez le mécanisme matériel et proposez deux corrections.
4. **(3 pts)** Pourquoi `memory_order_relaxed` peut-il suffire pour `head`/`tail` dans un anneau SPSC, alors qu'il ne suffit pas pour publier les données d'un message ? Où placer les `release`/`acquire` ?
5. **(3 pts)** Un access pattern aléatoire sur 256 Mo a des `LLC-load-misses` élevés et des `dTLB-load-misses` élevés. Quels leviers actionnez-vous, dans quel ordre, et comment vérifiez-vous l'effet de chacun ?
6. **(3 pts)** Pourquoi `isolcpus=4-7` ne garantit-il pas qu'aucune IRQ n'arrive sur le CPU 4 ? Citez trois mécanismes concurrents et leur parade.
7. **(3 pts)** Expliquez le rôle de `nohz_full` et de `rcu_nocbs`. Pourquoi les deux sont-ils souvent configurés ensemble, et quel est le risque d'une configuration partielle ?
8. **(3 pts)** Vous constatez que la fréquence du serveur passe de 3,8 GHz à vide à 3,1 GHz sous charge continue, avec `core_throttle_count` qui augmente. Quelles sont les causes possibles et quelles décisions prenez-vous ?
9. **(3 pts)** Pourquoi un TLB shootdown peut-il provoquer un pic de latence sur un cœur isolé ? Citez deux opérations applicatives qui peuvent en déclencher un sans que le développeur y pense.
10. **(3 pts)** Un collègue propose de désactiver toutes les mitigations CPU pour « gagner 5 % » sur le serveur de production multi-clients. Rédigez une réponse argumentée en trois points.

## Partie 2 : Analyse et calcul (30 points)

### Exercice 2.1 : Budget de latence (12 points)

Vous disposez des mesures suivantes pour un flux unique, sur un serveur à deux sockets, en colocation avec le venue :

| Étage | p50 | p99 | p99.9 | Commentaire |
|---|---|---|---|---|
| Propagation + switch | 40 µs | 45 µs | 60 µs | fixe par la physique et le réseau |
| Réception NIC (polling) | 2 µs | 3 µs | 5 µs | aucun IRQ sur le cœur critique |
| Décodage | 1 µs | 2 µs | 12 µs | 3 % de messages avec attributs optionnels |
| Mise à jour carnet | 2 µs | 4 µs | 9 µs | structures contiguës |
| Décision | 3 µs | 6 µs | 15 µs | quelques branches et calculs |
| Émission | 2 µs | 3 µs | 20 µs | parfois attend une entrée de TX ring |
| **Total mesuré** | **50 µs** | **63 µs** | **121 µs** | - |

1. **(4 pts)** Que pensez-vous de la somme des percentiles par étage par rapport au percentile du total ? Expliquez pourquoi elles diffèrent.
2. **(4 pts)** Le p99.9 de l'émission (20 µs) attire l'attention. Proposez une hypothèse et une expérience pour la vérifier. Quel indicateur système regarderiez-vous ?
3. **(4 pts)** L'exigence métier est un p99.9 de 100 µs pour le tick-to-trade logiciel. Proposez deux actions prioritaires et estimez leur effet attendu, sans promettre de chiffre ferme.

### Exercice 2.2 : Cache et cohérence (10 points)

Deux threads, sur deux cœurs physiques, traitent chacun leurs messages entrants. Chaque thread incrémente un compteur de messages dans un tableau `uint64_t counters[2]`, et tous les 1 000 messages, il met à jour un compteur partagé `std::atomic<uint64_t> total` avec `fetch_add(1, relaxed)`.

1. **(3 pts)** Identifiez les deux sources de contention et expliquez le mécanisme matériel pour chacune.
2. **(4 pts)** Proposez une structure de données et une stratégie de mise à jour qui éliminent ou réduisent fortement ces contentions, sans changer la sémantique globale (`total` doit refléter exactement le nombre de mises à jour, `counters[i]` le nombre de messages du thread i).
3. **(3 pts)** Comment vérifieriez-vous que votre correction a bien eu un effet, et quelles réserves auriez-vous sur la mesure ?

### Exercice 2.3 : First-touch et NUMA (8 points)

Un service démarre, alloue un buffer de 4 Go dans le thread principal épinglé sur le nœud 0, l'initialise, puis crée 4 threads de traitement épinglés sur les nœuds 0 et 1. En production, les threads du nœud 1 ont une latence mémoire plus élevée que les autres.

1. **(4 pts)** Expliquez le mécanisme et proposez trois corrections possibles avec leurs avantages et inconvénients.
2. **(4 pts)** Comment vérifieriez-vous le placement réel des pages avant et après correction ? Quelles commandes utilisez-vous, et quel indicateur vous paraît le plus fiable ?

## Partie 3 : Études de cas (40 points)

### Cas 1 : Le carnet qui « rame le vendredi soir » (20 points)

Un service de tenue de carnet traite les mises à jour d'un instrument très liquide. La latence p99.9 passe de 80 µs en journée à 2 ms lors des pics d'activité du vendredi soir. Le débit de messages est multiplié par 4 pendant ces pics. Le CPU par cœur montre des migrations, des context switches, des IRQ réseau concentrées sur les cœurs de traitement, et `perf stat` indique une hausse des `LLC-load-misses`, des `dTLB-load-misses` et des `page-faults`. `turbostat` montre la fréquence qui passe de 3,6 à 3,0 GHz. `/proc/interrupts` montre que l'IRQ de la NIC tombe sur le cœur 6, qui exécute aussi un des threads de carnet. Les buffers sont alloués dynamiquement avec `std::vector` qui grandit pendant la journée.

**Questions** :

1. **(6 pts)** Identifiez au moins cinq facteurs explicatifs distincts et classez-les par ordre de plausibilité. Justifiez.
2. **(7 pts)** Proposez un plan d'investigation ordonné, avec les commandes et les précautions pour ne pas perturber la production.
3. **(7 pts)** Proposez un plan d'action priorisé (correctifs à court terme, changements structurels, prévention), en précisant pour chaque action le gain attendu, le coût et le risque.

### Cas 2 : Le passage à 2 Mo qui ne tient pas ses promesses (20 points)

Une équipe active `MADV_HUGEPAGE` sur des buffers de 1 Go et observe une amélioration moyenne, mais des pics de latence imprévisibles de plusieurs millisecondes pendant les heures de forte activité. `khugepaged` tourne, `compact_stall` augmente, `/proc/vmstat` montre des `thp_fault_alloc` élevés et `numastat` montre des HugePages réparties inégalement entre les nœuds. Le système tourne dans un conteneur avec une limite mémoire, sur un nœud NUMA dont la mémoire est très fragmentée par d'autres services.

**Questions** :

1. **(5 pts)** Expliquez pourquoi les pages géantes peuvent améliorer la moyenne tout en dégradant la queue.
2. **(5 pts)** Pourquoi le contexte conteneur et la fragmentation rendent-ils le comportement de THP difficile à maîtriser ?
3. **(5 pts)** Comparez deux stratégies : (a) THP avec `MADV_HUGEPAGE` et pré-touche au démarrage, (b) pool hugetlbfs explicite. Avantages, inconvénients, prérequis opérationnels.
4. **(5 pts)** Rédigez une recommandation opérationnelle en cinq points maximum, incluant la mesure et le plan de rollback.

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Diagnostic | Affirmations sans mécanisme | Mécanismes corrects, hypothèses claires | Hiérarchise, relie les couches, identifie les limites |
| Mesure | Aucune métrique ou métrique inadaptée | Métriques pertinentes, protocole simple | Protocole contrôlé, queues, biais, coût de l'outil |
| Correction | Solution unique non justifiée | Plusieurs options, arbitrages | Décision argumentée, risque, réversibilité, prévention |
| Sécurité | Ignorée | Mentionnée | Intégrée aux arbitrages, pas de raccourci dangereux |
| Communication | Confus | Claire | Synthétique, priorisée, actionnable |

> **Consigne de correction** : toute réponse qui propose une optimisation sans mesure, ou qui désactive une protection de sécurité sans analyse de risque documentée, ne peut pas obtenir la note maximale sur le critère concerné.
<!-- DETAIL:FIN -->
