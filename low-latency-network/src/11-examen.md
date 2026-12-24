# Examen final — Low-Latency Networking & Kernel Bypass

**Durée conseillée** : 2 h · **Sans documents** pour la partie 1, **avec documents et calculatrice** pour les parties 2 et 3. Les corrigés détaillés sont en **annexe E**.

**Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif est de démontrer un raisonnement rigoureux : hypothèse, mesure, interprétation, décision, limites.

## Partie 1 — Questions de compréhension (30 points)

Répondez en 3 à 6 lignes par question, en justifiant.

1. **(3 pts)** Pourquoi un système à 50 µs de moyenne et 5 ms au p99 est-il inadapté à un flux d'ordres ? Quelles métriques complémentaires suivez-vous ?
2. **(3 pts)** Expliquez la différence entre RSS, RPS, RFS et XPS. Dans quel cas chacun est-il utile ?
3. **(3 pts)** Pourquoi le coalescing NIC peut-il améliorer le débit et dégrader le p99 ? Comment mesurez-vous le compromis ?
4. **(3 pts)** Un buffer socket est augmenté et le p99 se dégrade. Expliquez le mécanisme et proposez deux mesures de diagnostic.
5. **(3 pts)** Comparez AF_XDP, DPDK et RDMA sur la latence, la complexité et l'observabilité.
6. **(3 pts)** Pourquoi le timestamping matériel est-il préférable au timestamping logiciel pour mesurer une latence d'ingestion ? Quelles conditions doivent être remplies ?
7. **(3 pts)** Quelle différence entre offset, dérive et jitter d'horloge ? Comment chacune se manifeste-t-elle dans les mesures ?
8. **(3 pts)** Pourquoi une capture `tcpdump` permanente est-elle dangereuse sur un serveur de trading ? Proposez une alternative.
9. **(3 pts)** Un flux multicast saute des numéros de séquence sans drop NIC visible. Quelles causes possibles et quelles vérifications ?
10. **(3 pts)** Pourquoi un basculement actif/passif non testé ne constitue-t-il pas une redondance fiable ? Citez trois éléments à vérifier.

## Partie 2 — Analyse et calcul (30 points)

### Exercice 2.1 — Budget et BDP (12 points)

Un flux traverse un lien 10 Gbit/s avec un RTT de 120 µs. Le budget de bout en bout est de 1 500 µs. Les mesures donnent un p50 de 780 µs et un p99 de 1 420 µs.

1. **(4 pts)** Calculez le BDP en octets et le nombre de paquets de 1 500 octets en vol. Quel buffer socket de départ proposez-vous ?
2. **(4 pts)** Le p99 est sous le budget de 80 µs. Quelle marge relative cela représente-t-il ? Pourquoi cette marge peut-elle être insuffisante en cas de rafale ?
3. **(4 pts)** Le buffer est porté à 10 × BDP et le p99 passe à 2 ms. Proposez une explication et une expérience pour la vérifier.

### Exercice 2.2 — Capacité poll-mode (10 points)

Un serveur dispose de 8 cœurs à 3,2 GHz. Un profil DPDK consomme 180 cycles par paquet ; un profil kernel en consomme 1 200. Le trafic cible est de 12 Mpps.

1. **(3 pts)** Calculez la capacité théorique par cœur pour chaque profil.
2. **(4 pts)** Combien de cœurs faut-il pour le trafic cible dans chaque cas ? Quelle marge gardez-vous ?
3. **(3 pts)** Citez trois raisons pour lesquelles la capacité réelle peut être inférieure au calcul.

### Exercice 2.3 — Horloges (8 points)

Une série d'offsets PTP (en µs) est relevée sur 60 s : `[10, 8, 6, 4, 2, 0, -2, -4]`. Le seuil d'alerte est de 1 ppm et l'offset maximal admissible est de 50 µs.

1. **(3 pts)** Calculez l'offset moyen, l'offset absolu maximal et la dérive en ppm.
2. **(3 pts)** Le statut doit-il être OK ou ALERTE ? Justifiez.
3. **(2 pts)** Que se passe-t-il si le grandmaster disparaît pendant 10 minutes ? Quel comportement recommandez-vous ?

## Partie 3 — Études de cas (40 points)

### Cas 1 — La passerelle qui « perd des ticks » (20 points)

Une passerelle de market data reçoit un flux multicast. Les compteurs NIC ne montrent aucun drop, mais l'application détecte des gaps de séquence de plus en plus fréquents aux heures de pointe. Le CPU total est à 55 %, mais un cœur est à 100 % et les IRQ de la NIC sont concentrées sur ce cœur. Le p99 de traitement passe de 80 µs à 1,8 ms. Une capture permanente tourne sur le serveur. Le buffer socket a été augmenté récemment.

**Questions** :

1. **(6 pts)** Identifiez au moins cinq causes plausibles et classez-les.
2. **(7 pts)** Proposez un plan d'investigation avec les commandes et les précautions.
3. **(7 pts)** Proposez un plan de correction à court et moyen terme, avec les risques et le rollback.

### Cas 2 — Le bypass qui coûte plus qu'il ne rapporte (20 points)

Une équipe migre un service de market data vers DPDK pour gagner 30 µs. Après migration, la latence médiane baisse, mais le p99 se dégrade, l'observabilité devient difficile, l'équipe ne peut plus utiliser `tcpdump`, et une faille de sécurité est détectée dans un pilote. La direction demande de revenir en arrière mais le rollback n'a jamais été testé.

**Questions** :

1. **(5 pts)** Pourquoi la médiane peut-elle s'améliorer alors que le p99 se dégrade ?
2. **(5 pts)** Quels facteurs non fonctionnels ont été négligés ? Classez-les par impact.
3. **(5 pts)** Proposez un plan de retour arrière et de validation.
4. **(5 pts)** Rédigez cinq recommandations pour un futur projet de bypass.

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Diagnostic | Affirmations sans mécanisme | Mécanismes corrects, hypothèses claires | Hiérarchise, relie les couches, identifie les limites |
| Mesure | Aucune métrique ou métrique inadaptée | Métriques pertinentes, protocole simple | Protocole contrôlé, queues, biais, coût de l'outil |
| Correction | Solution unique non justifiée | Plusieurs options, arbitrages | Décision argumentée, risque, réversibilité, prévention |
| Sécurité | Ignorée | Mentionnée | Intégrée aux arbitrages, pas de raccourci dangereux |
| Communication | Confus | Claire | Synthétique, priorisée, actionnable |

> **Consigne de correction** : toute réponse qui propose une optimisation sans mesure, ou qui désactive une protection de sécurité sans analyse de risque documentée, ne peut pas obtenir la note maximale sur le critère concerné.
