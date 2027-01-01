# Examen final : Low-Latency Networking & Kernel Bypass

<!-- ESSENTIEL:DEBUT -->
## En bref

**Durée conseillée** : 2 h · **Sans documents** pour la partie 1, **avec documents et calculatrice** pour les parties 2 et 3. Les corrigés détaillés sont en **annexe E**. **Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif est de démontrer un raisonnement rigoureux : hypothèse, mesure, interprétation, décision, limites.

## Parcours du chapitre

- Barème détaillé et gestion du temps
- Indications de correction
- Questions de synthèse (entraînement)
- Cas supplémentaires
- Partie 1 : Questions de compréhension (30 points)
- Partie 2 : Analyse et calcul (30 points)
- Partie 3 : Études de cas (40 points)
- Grille d'évaluation
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée conseillée** : 2 h · **Sans documents** pour la partie 1, **avec documents et calculatrice** pour les parties 2 et 3. Les corrigés détaillés sont en **annexe E**.

**Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif est de démontrer un raisonnement rigoureux : hypothèse, mesure, interprétation, décision, limites.

## Barème détaillé et gestion du temps

La durée de 2 heures et le total de 100 points sont inchangés. Répartissez le temps ainsi : partie 1 environ 30 minutes (3 minutes par question), partie 2 environ 35 minutes, partie 3 environ 50 minutes, relecture 5 minutes. Une réponse de partie 1 doit tenir en 3 à 6 lignes : le correcteur évalue la précision des mécanismes et la mention des limites, pas la longueur.

| Partie | Question | Points | Attendu principal | Temps indicatif |
|---|---|---|---|---|
| 1 | Q1–Q5 | 15 | Queue, RSS/RPS/RFS/XPS, coalescing, buffer, bypass | 15 min |
| 1 | Q6–Q10 | 15 | Timestamping, horloge, capture, gaps, redondance | 15 min |
| 2 | 2.1.1 | 4 | BDP, paquets en vol, buffer initial | 4 min |
| 2 | 2.1.2 | 4 | Marge relative, insuffisance en rafale | 3 min |
| 2 | 2.1.3 | 4 | Bufferbloat, expérience A/B | 4 min |
| 2 | 2.2.1 | 3 | Capacité théorique par cœur | 2 min |
| 2 | 2.2.2 | 4 | Nombre de cœurs et marge | 3 min |
| 2 | 2.2.3 | 3 | Écarts capacité réelle | 3 min |
| 2 | 2.3.1 | 3 | Moyenne, max absolu, dérive ppm | 4 min |
| 2 | 2.3.2 | 3 | Statut et justification | 2 min |
| 2 | 2.3.3 | 2 | Holdover et décision | 3 min |
| 3 | Cas 1 (3 questions) | 20 | Diagnostic, investigation, correction/rollback | 25 min |
| 3 | Cas 2 (4 questions) | 20 | Médiane vs p99, non-fonctionnel, retour, recommandations | 25 min |

## Indications de correction

**Partie 1.** Chaque réponse vaut 3 points : 1 point pour le mécanisme correct, 1 point pour l'application au contexte faible latence, 1 point pour la limite ou le piège. Une réponse qui cite un outil sans expliquer ce qu'il mesure obtient au mieux 2 points. Pour Q5 (AF_XDP/DPDK/RDMA), attendre un tableau comparatif implicite : intégration, observabilité, complexité, sécurité, cas d'usage. Pour Q7, exiger la distinction offset instantané, dérive lente en ppm, jitter rapide. Pour Q9, attendre plusieurs causes hiérarchisées (switch, filtre, buffer, déséquencement, capture) et les vérifications associées, pas une cause unique.

**Partie 2.** Les calculs sont évalués avec une tolérance d'arrondi raisonnable, mais les unités doivent être explicites. Accepter un buffer initial entre 2 × BDP et 4 × BDP si la justification est donnée ; refuser un buffer de 10 × BDP sans analyse. Pour 2.2, accepter 5 cœurs kernel et 1 cœur DPDK comme minimum théorique, mais exiger une marge (au moins un cœur de réserve) et la mention du mode dégradé. Pour 2.3, vérifier la formule de dérive `(offset_final - offset_initial) / durée` en ppm et la conclusion sur le holdover. Une erreur d'unité (µs vs ms, Mpps vs Gbps) coûte 1 point sur la sous-question.

**Partie 3.** Les études de cas sont évaluées sur la démarche, pas sur une réponse unique. Cas 1 : 6 points pour cinq causes plausibles classées avec mécanisme, 7 points pour un plan d'investigation ordonné avec commandes, précautions et mesures, 7 points pour une correction à court et moyen terme avec risque, test et rollback. Cas 2 : 5 points pour l'explication médiane/p99, 5 points pour les facteurs non fonctionnels classés, 5 points pour un plan de retour testé, 5 points pour des recommandations concrètes. Une réponse qui propose de désactiver une protection de sécurité sans analyse de risque documentée ne peut pas obtenir la note maximale du critère sécurité.

## Questions de synthèse (entraînement)

Ces questions ne modifient ni le format ni le barème ; elles servent à préparer les études de cas et peuvent être traitées oralement ou en 10 minutes écrites.

1. Un flux multicast montre 2 % de gaps corrélés aux heures de pointe, sans drop NIC. Rédigez un arbre de diagnostic en trois niveaux et indiquez la métrique qui permet de trancher entre switch, hôte et application.
2. Vous devez migrer une passerelle d'ordres vers un bypass kernel. Proposez trois étapes de validation, deux critères d'arrêt et un plan de rollback.
3. Un p99 se dégrade après activation de mTLS. Quelles mesures distinguez un coût de handshake d'un coût de chiffrement par paquet ou d'un problème de session ?
4. Comment prouverez-vous qu'une capture réseau n'a pas faussé le diagnostic de latence ? Décrivez l'expérience témoin et les résultats attendus.
5. Un comité demande de supprimer la redondance PTP pour réduire les coûts. Quels arguments chiffrés et quelles alternatives présentez-vous ?
6. Un incident a duré 40 minutes : l'alerte s'est déclenchée à la 30e minute, le runbook ne couvrait pas le cas, le rollback a échoué. Proposez un post-mortem en cinq actions vérifiables.

## Cas supplémentaires

Des variantes d'étude de cas (perte de secrets, capture qui sature le disque, panne de grandmaster PTP, saturation d'un switch) sont proposées en annexe E avec des éléments de corrigé. Elles sont destinées à l'entraînement et ne changent pas le barème de l'examen.

## Partie 1 : Questions de compréhension (30 points)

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

## Partie 2 : Analyse et calcul (30 points)

### Exercice 2.1 : Budget et BDP (12 points)

Un flux traverse un lien 10 Gbit/s avec un RTT de 120 µs. Le budget de bout en bout est de 1 500 µs. Les mesures donnent un p50 de 780 µs et un p99 de 1 420 µs.

1. **(4 pts)** Calculez le BDP en octets et le nombre de paquets de 1 500 octets en vol. Quel buffer socket de départ proposez-vous ?
2. **(4 pts)** Le p99 est sous le budget de 80 µs. Quelle marge relative cela représente-t-il ? Pourquoi cette marge peut-elle être insuffisante en cas de rafale ?
3. **(4 pts)** Le buffer est porté à 10 × BDP et le p99 passe à 2 ms. Proposez une explication et une expérience pour la vérifier.

### Exercice 2.2 : Capacité poll-mode (10 points)

Un serveur dispose de 8 cœurs à 3,2 GHz. Un profil DPDK consomme 180 cycles par paquet ; un profil kernel en consomme 1 200. Le trafic cible est de 12 Mpps.

1. **(3 pts)** Calculez la capacité théorique par cœur pour chaque profil.
2. **(4 pts)** Combien de cœurs faut-il pour le trafic cible dans chaque cas ? Quelle marge gardez-vous ?
3. **(3 pts)** Citez trois raisons pour lesquelles la capacité réelle peut être inférieure au calcul.

### Exercice 2.3 : Horloges (8 points)

Une série d'offsets PTP (en µs) est relevée sur 60 s : `[10, 8, 6, 4, 2, 0, -2, -4]`. Le seuil d'alerte est de 1 ppm et l'offset maximal admissible est de 50 µs.

1. **(3 pts)** Calculez l'offset moyen, l'offset absolu maximal et la dérive en ppm.
2. **(3 pts)** Le statut doit-il être OK ou ALERTE ? Justifiez.
3. **(2 pts)** Que se passe-t-il si le grandmaster disparaît pendant 10 minutes ? Quel comportement recommandez-vous ?

## Partie 3 : Études de cas (40 points)

### Cas 1 : La passerelle qui « perd des ticks » (20 points)

Une passerelle de market data reçoit un flux multicast. Les compteurs NIC ne montrent aucun drop, mais l'application détecte des gaps de séquence de plus en plus fréquents aux heures de pointe. Le CPU total est à 55 %, mais un cœur est à 100 % et les IRQ de la NIC sont concentrées sur ce cœur. Le p99 de traitement passe de 80 µs à 1,8 ms. Une capture permanente tourne sur le serveur. Le buffer socket a été augmenté récemment.

**Questions** :

1. **(6 pts)** Identifiez au moins cinq causes plausibles et classez-les.
2. **(7 pts)** Proposez un plan d'investigation avec les commandes et les précautions.
3. **(7 pts)** Proposez un plan de correction à court et moyen terme, avec les risques et le rollback.

### Cas 2 : Le bypass qui coûte plus qu'il ne rapporte (20 points)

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
<!-- DETAIL:FIN -->
