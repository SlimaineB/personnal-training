# Examen final — Trading & Market Data Infrastructure

**Durée conseillée** : 2 h · **Sans documents** pour la partie 1, **avec documents et calculatrice** pour les parties 2 et 3. Les corrigés détaillés sont en **annexe E**.

**Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif est de démontrer un raisonnement rigoureux : hypothèse, mesure, interprétation, décision, limites.

## Partie 1 — Questions de compréhension (30 points)

Répondez en 3 à 6 lignes par question, en justifiant.

1. **(3 pts)** Pourquoi un tick de market data sans séquence est-il difficile à exploiter ? Quels risques pour le carnet ?
2. **(3 pts)** Expliquez la différence entre un snapshot et un incrément. Comment récupérez-vous un gap ?
3. **(3 pts)** Pourquoi un ordre doit-il être idempotent ? Donnez un scénario de retry qui crée un doublon sans idempotence.
4. **(3 pts)** Quels contrôles pré-trade sont indispensables avant d'envoyer un ordre ? Classez-les par priorité.
5. **(3 pts)** Pourquoi le VWAP doit-il être documenté avec sa fenêtre et ses filtres ? Donnez un exemple de divergence.
6. **(3 pts)** Quelle différence entre tick-to-trade, tick-to-ack et round-trip ? Pourquoi ne pas les additionner ?
7. **(3 pts)** Pourquoi un redémarrage automatique d'une passerelle peut-il aggraver un incident ?
8. **(3 pts)** Quelles preuves conserver pour réconcilier un ordre inconnu après une reconnexion ?
9. **(3 pts)** Pourquoi un service de market data ne doit-il pas pouvoir envoyer des ordres ?
10. **(3 pts)** Quels critères rendent un rejeu de ticks reproductible ?

## Partie 2 — Analyse et calcul (30 points)

### Exercice 2.1 — Capacité et stockage (12 points)

Deux venues diffusent :

| Venue | Symboles | Mises à jour/s | Taille moyenne |
|---|---:|---:|---:|
| XA | 500 | 60 000 | 90 octets |
| XB | 200 | 25 000 | 70 octets |

La session dure 6,5 h. Un facteur de pic de 4 est appliqué pour le dimensionnement.

1. **(4 pts)** Calculez le débit total en messages/s et en Mbit/s (moyenne).
2. **(4 pts)** Calculez le stockage quotidien moyen en Go, puis avec le facteur de pic de 4.
3. **(4 pts)** Ajoutez deux réplicas et une compression de 2,5. Quel stockage quotidien retenez-vous ? Quelles hypothèses documentez-vous ?

### Exercice 2.2 — Carnet et risk (10 points)

Un carnet contient les niveaux suivants : bids `100,10 × 200`, `100,00 × 300` ; asks `100,30 × 150`, `100,40 × 250`. Un ordre d'achat limite de 100 unités à 100,30 arrive. La position actuelle est de 1 000 et la limite de position est de 1 100.

1. **(3 pts)** Quel est le best bid, le best ask et le spread ?
2. **(4 pts)** L'ordre est-il acceptable du point de vue de la position projetée ? Que se passe-t-il s'il est exécuté partiellement à 100,30 puis à 100,40 ?
3. **(3 pts)** Quels autres contrôles pré-trade devez-vous appliquer avant l'envoi ?

### Exercice 2.3 — Latence et horloges (8 points)

Cinq ticks ont les timestamps suivants (µs) : réception `[1000, 2000, 3000, 4000, 5000]`, envoi d'ordre `[1060, 2070, 3065, 4130, 5080]`.

1. **(3 pts)** Calculez les latences tick-to-trade et leur moyenne.
2. **(3 pts)** Calculez le p50 et le p99 avec la méthode nearest-rank.
3. **(2 pts)** Un tick a un timestamp de venue supérieur au timestamp local de réception. Quelles explications et quelles vérifications ?

## Partie 3 — Études de cas (40 points)

### Cas 1 — Le gap qui fausse le carnet (20 points)

Une plateforme de market data reçoit un flux multicast. À 10:15, elle détecte un saut de séquence de 50 messages. Le carnet continue d'être mis à jour avec les messages suivants. Les stratégies voient un best bid qui semble trop haut et envoient des ordres. Le snapshot de secours est disponible mais prend 800 ms. Le risk n'a pas été alerté.

**Questions** :

1. **(6 pts)** Quelles causes plausibles du gap et quels contrôles auraient dû se déclencher ?
2. **(7 pts)** Décrivez la réponse immédiate : carnet, stratégies, risk, kill switch, communication.
3. **(7 pts)** Proposez des corrections structurelles et des preuves pour éviter la récidive.

### Cas 2 — L'ordre fantôme (20 points)

Après une reconnexion, une passerelle renvoie un ordre dont l'accusé n'avait pas été reçu. La venue exécute les deux ordres. La position diverge de 200 unités. Le kill switch est disponible mais l'opérateur hésite car il craint de bloquer les annulations.

**Questions** :

1. **(5 pts)** Expliquez comment l'absence d'idempotence a créé le doublon.
2. **(5 pts)** Quelles actions immédiates et quelles opérations doivent rester autorisées malgré le kill switch ?
3. **(5 pts)** Comment réconcilier les deux ordres et prouver l'état final ?
4. **(5 pts)** Rédigez cinq mesures préventives pour la passerelle et le runbook.

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Diagnostic | Affirmations sans mécanisme | Mécanismes corrects, hypothèses claires | Hiérarchise, relie les couches, identifie les limites |
| Mesure | Aucune métrique ou métrique inadaptée | Métriques pertinentes, protocole simple | Protocole contrôlé, queues, biais, coût de l'outil |
| Correction | Solution unique non justifiée | Plusieurs options, arbitrages | Décision argumentée, risque, réversibilité, prévention |
| Sécurité | Ignorée | Mentionnée | Intégrée aux arbitrages, pas de raccourci dangereux |
| Communication | Confus | Claire | Synthétique, priorisée, actionnable |

> **Consigne de correction** : toute réponse qui propose une optimisation sans mesure, ou qui désactive une protection de sécurité sans analyse de risque documentée, ne peut pas obtenir la note maximale sur le critère concerné.
