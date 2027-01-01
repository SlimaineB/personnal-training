# Examen final : Trading & Market Data Infrastructure

<!-- ESSENTIEL:DEBUT -->
## En bref

**Durée conseillée** : 2 h · **Sans documents** pour la partie 1, **avec documents et calculatrice** pour les parties 2 et 3. Les corrigés détaillés sont en **annexe E**. **Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif est de démontrer un raisonnement rigoureux : hypothèse, mesure, interprétation, décision, limites.

## Parcours du chapitre

- Partie 1 : Questions de compréhension (30 points)
- Partie 2 : Analyse et calcul (30 points)
- Partie 3 : Études de cas (40 points)
- Grille d'évaluation
- Barème détaillé : Partie 1 (30 points)
- Barème détaillé : Partie 2 (30 points)
- Barème détaillé : Partie 3 (40 points)
- Indications de correction et gestion du temps
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée conseillée** : 2 h · **Sans documents** pour la partie 1, **avec documents et calculatrice** pour les parties 2 et 3. Les corrigés détaillés sont en **annexe E**.

**Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif est de démontrer un raisonnement rigoureux : hypothèse, mesure, interprétation, décision, limites.

## Partie 1 : Questions de compréhension (30 points)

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

## Partie 2 : Analyse et calcul (30 points)

### Exercice 2.1 : Capacité et stockage (12 points)

Deux venues diffusent :

| Venue | Symboles | Mises à jour/s | Taille moyenne |
|---|---:|---:|---:|
| XA | 500 | 60 000 | 90 octets |
| XB | 200 | 25 000 | 70 octets |

La session dure 6,5 h. Un facteur de pic de 4 est appliqué pour le dimensionnement.

1. **(4 pts)** Calculez le débit total en messages/s et en Mbit/s (moyenne).
2. **(4 pts)** Calculez le stockage quotidien moyen en Go, puis avec le facteur de pic de 4.
3. **(4 pts)** Ajoutez deux réplicas (soit trois copies au total) et une compression de 2,5. Quel stockage quotidien retenez-vous ? Quelles hypothèses documentez-vous ?

### Exercice 2.2 : Carnet et risk (10 points)

Un carnet contient les niveaux suivants : bids `100,10 × 200`, `100,00 × 300` ; asks `100,30 × 60`, `100,40 × 250`. Un ordre d'achat limite de 100 unités à 100,40 arrive. La position actuelle est de 1 000 et la limite de position est de 1 100.

1. **(3 pts)** Quel est le best bid, le best ask et le spread ?
2. **(4 pts)** L'ordre est-il acceptable du point de vue de la position projetée ? Que se passe-t-il s'il est exécuté en deux temps, 60 unités à 100,30 puis 40 unités à 100,40 ?
3. **(3 pts)** Quels autres contrôles pré-trade devez-vous appliquer avant l'envoi ?

### Exercice 2.3 : Latence et horloges (8 points)

Cinq ticks ont les timestamps suivants (µs) : réception `[1000, 2000, 3000, 4000, 5000]`, envoi d'ordre `[1060, 2070, 3065, 4130, 5080]`.

1. **(3 pts)** Calculez les latences tick-to-trade et leur moyenne.
2. **(3 pts)** Calculez le p50 et le p99 avec la méthode nearest-rank.
3. **(2 pts)** Un tick a un timestamp de venue supérieur au timestamp local de réception. Quelles explications et quelles vérifications ?

## Partie 3 : Études de cas (40 points)

### Cas 1 : Le gap qui fausse le carnet (20 points)

Une plateforme de market data reçoit un flux multicast. À 10:15, elle détecte un saut de séquence de 50 messages. Le carnet continue d'être mis à jour avec les messages suivants. Les stratégies voient un best bid qui semble trop haut et envoient des ordres. Le snapshot de secours est disponible mais prend 800 ms. Le risk n'a pas été alerté.

**Questions** :

1. **(6 pts)** Quelles causes plausibles du gap et quels contrôles auraient dû se déclencher ?
2. **(7 pts)** Décrivez la réponse immédiate : carnet, stratégies, risk, kill switch, communication.
3. **(7 pts)** Proposez des corrections structurelles et des preuves pour éviter la récidive.

### Cas 2 : L'ordre fantôme (20 points)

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

## Barème détaillé : Partie 1 (30 points)

Chaque question vaut 3 points. La correction attend un mécanisme, une conséquence et, lorsque c'est pertinent, un contrôle ou une preuve. Les points se répartissent généralement ainsi : 1,5 point pour le mécanisme correct, 1 point pour le risque ou la conséquence, 0,5 point pour le contrôle, la mesure ou la limite.

| Question | Attendu principal | Points partiels | Erreur fréquente |
|---|---|---|---|
| 1 | Saut, doublon et désordre indétectables ; carnet faux sans erreur visible. | 1,5 mécanisme ; 1 risque ; 0,5 séquence/reprise. | Répondre « il manque des données » sans lien avec le carnet. |
| 2 | Snapshot = état complet ; incrément = delta ; gap récupéré par snapshot + replay/tampon. | 1 distinction ; 1,5 procédure ; 0,5 carnet marqué incomplet. | Appliquer un snapshot sans gérer les incréments intermédiaires. |
| 3 | `ClOrdID` stable, cache/registre, retry ne crée pas de second effet. | 1,5 définition ; 1,5 scénario timeout + retry. | Proposer un nouvel ID à chaque retry. |
| 4 | Quantité, notionnel, position projetée, prix/tick, instrument/session, débit, kill switch. | 2 contrôles priorisés ; 1 justification. | Lister seulement la validation de schéma. |
| 5 | Fenêtre, source, filtres trades/quotes, unité, volume ; divergence documentée. | 1,5 définition ; 1,5 exemple chiffré ou concret. | Croire que le VWAP est unique sans convention. |
| 6 | Trois périmètres distincts ; distributions non additives ; venue incluse dans ack/round-trip. | 2 définitions ; 1 non-additivité. | Additionner p99 tick-to-trade et p99 réseau. |
| 7 | Redémarrage rejoue ordres non réconciliés, crée doublons, perd l'état de carnet ou de session. | 1,5 mécanisme ; 1,5 garde-fou (idempotence, réconciliation). | Répondre « ça crée du downtime » sans risque de position. |
| 8 | Messages bruts, IDs, séquences, timestamps, accusés, exécutions, logs, config, captures. | 2 liste ; 1 intégrité/chaîne de conservation. | Oublier les timestamps ou la configuration active. |
| 9 | Séparation des privilèges, identités, réseau, permissions ; compromission market data ne doit pas devenir ordre. | 2 contrôle ; 1 scénario d'attaque. | Se limiter à « c'est plus propre » ou à un pare-feu unique. |
| 10 | Ticks, schéma versionné, config, code/artefact, données de référence, horloges, déterminisme. | 2 liste ; 1 déterminisme/version. | Citer seulement les ticks. |

## Barème détaillé : Partie 2 (30 points)

### Exercice 2.1 : Capacité et stockage (12 points)

1. Débit : 4 points, dont 1,5 pour le calcul par venue, 1 pour le total messages/s, 1,5 pour la conversion en Mbit/s avec unités (`octets × 8 / 1e6`). Une erreur d'unité unique (facteur 8 ou 1e6) coûte au maximum 1 point si le raisonnement et les autres calculs sont cohérents.
2. Stockage moyen : 4 points, dont 2 pour la formule par venue (`débit_octets × secondes / 1e9`), 1 pour le total, 1 pour l'application du facteur de pic ×4. La durée de 6,5 h = 23 400 s doit être explicite.
3. Réplicas et compression : 4 points, dont 1,5 pour l'application des deux facteurs, 1 pour le choix moyen/pic, 1,5 pour les hypothèses documentées (réplicas, compression, rétention, index, snapshots, marge). Accepter un choix différent s'il est justifié et cohérent.

### Exercice 2.2 : Carnet et risk (10 points)

1. Best bid 100,10 ; best ask 100,30 ; spread 0,20 : 3 points (1 par valeur, avec unité).
2. Position projetée 1 100, donc à la limite : 2 points. L'ordre limite à 100,40 peut balayer le premier niveau (`60 × 100,30`) puis le second (`40 × 100,40`) : 2 points pour la nouvelle position 1 100 et le contrôle du reliquat (0) ; bloquer toute quantité supplémentaire au-delà de la limite de position.
3. Autres contrôles : 3 points, au moins quatre contrôles pertinents parmi notionnel, prix/tick, lot, session, instrument, compte, débit, kill switch, pouvoir d'achat, auto-trader.

### Exercice 2.3 : Latence et horloges (8 points)

1. Latences `[60, 70, 65, 130, 80]` : 2 points ; moyenne 81 µs : 1 point.
2. Tri, p50 = 70 µs, p99 = 130 µs avec méthode nearest-rank explicitée : 3 points (1 tri, 1 p50, 1 p99). Une méthode d'interpolation différente est acceptée si elle est nommée et cohérente.
3. Explications : offset d'horloge, unité/timezone, domaine différent, timestamp futur, point de capture, latence négative non réelle : 1 point pour au moins deux explications ; 1 point pour les vérifications (PTP/NTP, unité, source, ne pas interpréter la différence comme une latence).

## Barème détaillé : Partie 3 (40 points)

### Cas 1 : Le gap qui fausse le carnet (20 points)

1. Causes et contrôles (6 pts) : 3 points pour au moins trois causes plausibles (perte multicast, buffer, filtre, désynchronisation, switch, saturation, redémarrage) ; 3 points pour les contrôles attendus (séquence, gap, fraîcheur, état du carnet, compteurs NIC/switch, alerte). Une réponse qui propose seulement « redémarrer » n'obtient pas les points de contrôle.
2. Réponse immédiate (7 pts) : 2 points pour marquer le carnet incomplet et geler les décisions ; 2 points pour snapshot/replay sans utiliser le carnet faux ; 1,5 point pour alerter le risk et envisager le kill switch ; 1,5 point pour communication, chronologie et conservation des preuves. Les actions doivent être ordonnées et ne pas aggraver l'exposition.
3. Corrections structurelles et preuves (7 pts) : 3 points pour les corrections (récupération automatique bornée, détection précoce, tests de perte, runbook, surveillance) ; 2 points pour les preuves (logs, compteurs, horodatage, configuration, post-mortem) ; 2 points pour la prévention et la vérification (test de non-régression, exercice, suivi des actions).

### Cas 2 : L'ordre fantôme (20 points)

1. Mécanisme du doublon (5 pts) : 2 points pour l'absence d'idempotence et l'identifiant instable ; 2 points pour le scénario timeout/retry ; 1 point pour la conséquence (deux ordres, position +200).
2. Actions immédiates et opérations autorisées (5 pts) : 2 points pour kill switch des nouveaux ordres ; 2 points pour maintien des annulations, statuts et réconciliation ; 1 point pour l'identification et la préservation des preuves. Bloquer les annulations est une erreur éliminant au moins 2 points.
3. Réconciliation et preuve (5 pts) : 2 points pour l'interrogation de la venue et la comparaison ordres/exécutions/positions ; 2 points pour la correction tracée et validée ; 1 point pour le sign-off et les preuves conservées.
4. Mesures préventives (5 pts) : 1 point par mesure solide et actionnable parmi `ClOrdID` stable, cache persistant, interrogation avant retry, tests de reconnexion, réconciliation automatique, runbook, alerte sur ordres inconnus, fencing. Éviter les mesures vagues.

## Indications de correction et gestion du temps

La note finale est sur 100 points, seuil suggéré 70/100. La durée conseillée reste de 2 h, sans changement de format. Répartition indicative : 25 minutes pour la partie 1, 35 minutes pour la partie 2, 50 minutes pour la partie 3, 10 minutes pour la relecture. En partie 1, une réponse de 3 à 6 lignes suffit : pénaliser la paraphrase sans mécanisme, pas la concision. En partie 2, exiger les unités et accepter les erreurs d'arrondi mineures si la méthode est correcte ; une erreur reportée dans un calcul ultérieur ne doit pas être pénalisée deux fois si la formule reste juste. En partie 3, valoriser les réponses qui hiérarchisent les actions, distinguent mitigation et cause racine, préservent les preuves et proposent une prévention testable. Retirer des points sur le critère sécurité si la réponse désactive le risk, le kill switch ou la réconciliation sans analyse de risque. Ne pas exiger un contenu hors programme ; en revanche, une réponse qui invente une mesure non reproductible ou un chiffre sans hypothèse ne peut pas obtenir la note maximale sur le critère mesure.
<!-- DETAIL:FIN -->
