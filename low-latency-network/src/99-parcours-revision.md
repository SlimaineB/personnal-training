# Parcours de révision : low-latency-network

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. **La latence est une distribution**, pas une moyenne : raisonnez en p50, p99, p999, avec l'effectif et la fenêtre, et posez un budget par étage avec une marge.
2. **Séparez temps de service et temps d'attente** : la somme des files fabrique le p99 ; mesurez la profondeur de chaque file avant d'optimiser le code.
3. **Mesurez en charge ouverte** avec des échéances planifiées pour corriger l'omission coordonnée, et vérifiez que le générateur n'est pas le goulot.
4. **La NIC écrit en mémoire avant de réveiller le CPU** : rings, RSS, IRQ, NAPI, coalescing, NUMA et PCIe forment une chaîne où chaque réglage échange latence contre CPU ou débit.
5. **Le transport est un contrat** : TCP pour l'ordre et la fiabilité, UDP pour la fraîcheur ; dimensionnez avec le BDP, activez `TCP_NODELAY` quand il faut, bornez les files avec TSQ et le pacing.
6. **Le kernel bypass échange des interruptions contre la perte des services du noyau** : choisissez la famille selon le besoin et n'oubliez jamais hugepages, localité NUMA, mempool et plan de repli.
7. **Sans horloges fiables, pas de mesure fiable** : déclarez le domaine de chaque timestamp, utilisez le timestamping matériel quand c'est possible et surveillez offset, dérive et holdover.
8. **Diagnostiquez du symptôme vers la mesure** : compteurs en deltas, traces et captures déclenchées et bornées ; distinguez drop, perte, retard et attente applicative, et vérifiez que l'observation ne crée pas le problème.
9. **Concevez le chemin critique de bout en bout** : chemin court et déterministe, redondance par domaines de panne réellement indépendants, contrôles de sécurité hors du chemin, décisions tracées en ADR et remédiations priorisées.
10. **Un système n'est prêt que s'il est exploitable et réversible** : dossier vérifiable, runbook testé par un tiers, SLI/SLO avec budget d'erreur et burn rate, kill switch indépendant, et preuve de rollback réussie.

## 4. Le mécanisme réel

Pour consolider ce parcours en quelques sessions, alternez lecture active, calculs et mise en pratique. **Session 1 : Mesure et temps** (chap. 1, 5) : refaire le calcul de budget de latence, convertir des ppm en millisecondes par heure, analyser la série d'offsets du TP 5 et rédiger la règle de domaine temporel qui s'appliquera à tous vos rapports. **Session 2 : Pipeline matériel et transport** (chap. 2, 3) : relire les tableaux de symptômes NIC/IRQ et les formules de BDP, vérifier sur une machine les rings, RSS, IRQ, coalescing, puis calculer les fenêtres nécessaires pour un lien rapide et long. **Session 3 : Bypass et architecture** (chap. 4, 7) : comparer AF_XDP, DPDK, RDMA, Onload et XDP sur un cas concret, puis dérouler la revue en cinq questions sur un flux d'ordres et rédiger deux ADR. **Session 4 : Sécurité et capture** (chap. 6, 8) : transformer le modèle de menace en matrice de contrôles avec preuves, dimensionner une capture bornée à partir d'un débit et d'un snaplen, et vérifier qu'un audit de configuration distingue root, IOMMU, secrets et kill switch. **Session 5 : Capacité et exploitation** (chap. 9, 10) : refaire les calculs M/M/1 et M/M/1/K, corriger une série touchée par l'omission coordonnée, puis jouer un incident à blanc avec un runbook et calculer le burn rate. Terminez par les quiz et les TP du cours complet pour les modules dont les réponses ne vous viennent pas spontanément, et conservez vos calculs et vos décisions dans un dossier versionné.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **La latence est une distribution**.
- [ ] Je peux expliquer sans notes : **Séparez temps de service et temps d'attente**.
- [ ] Je peux expliquer sans notes : **Mesurez en charge ouverte**.
- [ ] Je peux expliquer sans notes : **La NIC écrit en mémoire avant de réveiller le CPU**.
- [ ] Je peux expliquer sans notes : **Le transport est un contrat**.
- [ ] Je peux expliquer sans notes : **Le kernel bypass échange des interruptions contre la perte des services du noyau**.
- [ ] Je peux expliquer sans notes : **Sans horloges fiables, pas de mesure fiable**.
- [ ] Je peux expliquer sans notes : **Diagnostiquez du symptôme vers la mesure**.
- [ ] Je peux expliquer sans notes : **Concevez le chemin critique de bout en bout**.
- [ ] Je peux expliquer sans notes : **Un système n'est prêt que s'il est exploitable et réversible**.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->

<!-- DETAIL:FIN -->
