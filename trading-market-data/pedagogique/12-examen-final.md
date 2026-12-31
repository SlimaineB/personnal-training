# Examen final — Trading & Market Data Infrastructure

> [← Module 10](11-module-10-projet-runbook.md) · [Index](README.md) · [Annexes →](13-annexes.md)

## 🎓 Mode d'emploi

Cet examen couvre tout le cours : microstructure, FIX/SBE/ITCH/OUCH, market data et carnets, order entry et risque, ticks et stockage, temps et latence, déploiement et exploitation, résilience et conformité, sécurité, projet et runbook. L'objectif est de montrer un **raisonnement rigoureux** : hypothèse, mesure, interprétation, décision, limites — pas de réciter des définitions.

| Élément | Détail |
|---|---|
| **Durée conseillée** | 2 heures |
| **Partie 1** | **Sans documents** — 10 questions, 3 points chacune, 30 points, 25 min |
| **Partie 2** | **Avec documents et calculatrice** — 3 exercices, 30 points, 35 min |
| **Partie 3** | **Avec documents** — 2 études de cas, 40 points, 50 min |
| **Total** | 100 points, **seuil de réussite suggéré : 70/100** |
| **Conditions** | Aucun ordre réel, aucun secret réel, aucune donnée de production ; les exemples numériques sont des exercices |
| **Corrigés** | [Annexe E — corrigés de l'examen](13-annexes.md#annexe-e--corrigés-des-tp-ateliers-et-de-lexamen) |

```mermaid
flowchart TD
    L["Lire la question<br/>et le verbe"] --> M["Identifier le mécanisme<br/>carnet, ordre, séquence, horloge, risque"]
    M --> H["Poser les hypothèses<br/>et unités"]
    H --> C["Calculer ou argumenter<br/>avec ordres de grandeur"]
    C --> D["Décider<br/>et nommer les limites"]
    D --> R["Rédiger<br/>clair, concis, priorisé"]
    style L fill:#e8f1fb,stroke:#1d4ed8
    style M fill:#e8f7f1,stroke:#047857
    style H fill:#fff7e8,stroke:#9a5b06
    style C fill:#f3e8ff,stroke:#6b21a8
    style D fill:#fdecec,stroke:#b91c1c
    style R fill:#e8f7f1,stroke:#047857
```

---

## Partie 1 — Questions de compréhension (30 points)

**Consigne** : chaque question vaut **3 points**. Réponds en **3 à 6 lignes**, en justifiant. Une réponse sans mécanisme ni conséquence n'est pas créditée.

1. **(3 pts)** Pourquoi un tick de market data sans séquence est-il difficile à exploiter ? Quels risques pour le carnet ?
   > 💡 Pense au saut, au doublon et au désordre, puis à l'état faux mais silencieux.

2. **(3 pts)** Explique la différence entre un snapshot et un incrément. Comment récupérer un gap ?
   > 💡 S'abonner d'abord, bufferiser, écarter `≤ S_snap`, appliquer à partir de `S_snap + 1`, marquer incomplet.

3. **(3 pts)** Pourquoi un ordre doit-il être idempotent ? Donne un scénario de retry qui crée un doublon sans idempotence.
   > 💡 Pense à l'accusé inconnu, au timeout, et au `ClOrdID` changé sur le retry.

4. **(3 pts)** Quels contrôles pré-trade sont indispensables avant d'envoyer un ordre ? Classe-les par priorité.
   > 💡 Syntaxe, tick/lot, instrument/session, quantité, prix/bandes, notionnel, position projetée, débit, crédit/marge, kill switch.

5. **(3 pts)** Pourquoi le VWAP doit-il être documenté avec sa fenêtre et ses filtres ? Donne un exemple de divergence.
   > 💡 Trades vs quotes, `exchange_ts` vs `receive_ts`, corrections et trades tardifs.

6. **(3 pts)** Quelle différence entre tick-to-trade, tick-to-ack et round-trip ? Pourquoi ne pas les additionner ?
   > 💡 Trois périmètres ; les distributions ne s'additionnent pas ; la venue est incluse dans ack et round-trip.

7. **(3 pts)** Pourquoi un redémarrage automatique d'une passerelle peut-il aggraver un incident ?
   > 💡 Ordres non réconciliés rejoués, doublons, état de carnet ou de session perdu.

8. **(3 pts)** Quelles preuves conserver pour réconcilier un ordre inconnu après une reconnexion ?
   > 💡 Messages bruts, identifiants, séquences, timestamps, accusés, exécutions, logs, configuration, chaîne de conservation.

9. **(3 pts)** Pourquoi un service de market data ne doit-il pas pouvoir envoyer des ordres ?
   > 💡 Séparation des privilèges, identités, réseau, permissions ; compromission du flux ≠ compromission de l'ordre.

10. **(3 pts)** Quels critères rendent un rejeu de ticks reproductible ?
    > 💡 Journal brut, schéma versionné, code/artefact figé, référentiel, horloges, déterminisme, isolation.

---

## Partie 2 — Analyse et calcul (30 points)

**Consigne** : avec documents et calculatrice. Exige les **unités** à chaque étape et documente tes hypothèses. Une erreur d'unité unique coûte au plus 1 point si le raisonnement reste cohérent.

### Exercice 2.1 — Capacité et stockage (12 points)

Deux venues diffusent :

| Venue | Symboles | Mises à jour/s | Taille moyenne |
|---|---:|---:|---:|
| XA | 500 | 60 000 | 90 octets |
| XB | 200 | 25 000 | 70 octets |

La session dure **6,5 h** (23 400 s). Un **facteur de pic de 4** est appliqué pour le dimensionnement.

1. **(4 pts)** Calcule le débit total en **messages/s** et en **Mbit/s** (moyenne).
2. **(4 pts)** Calcule le stockage quotidien moyen en **Go**, puis avec le facteur de pic de 4.
3. **(4 pts)** Ajoute **deux réplicas** (soit trois copies au total) et une **compression de 2,5**. Quel stockage quotidien retiens-tu ? Quelles hypothèses documentes-tu ?

### Exercice 2.2 — Carnet et risque (10 points)

Un carnet contient les niveaux suivants : bids `100,10 × 200`, `100,00 × 300` ; asks `100,30 × 60`, `100,40 × 250`. Un ordre d'achat **limite de 100 unités à 100,40** arrive. La position actuelle est de **1 000** et la limite de position est de **1 100**.

1. **(3 pts)** Quel est le best bid, le best ask et le spread ?
2. **(4 pts)** L'ordre est-il acceptable du point de vue de la **position projetée** ? Que se passe-t-il s'il est exécuté en deux temps : 60 unités à 100,30 puis 40 unités à 100,40 ?
3. **(3 pts)** Quels **autres contrôles pré-trade** appliquer avant l'envoi ?

### Exercice 2.3 — Latence et horloges (8 points)

Cinq ticks ont les timestamps suivants (µs) : réception `[1000, 2000, 3000, 4000, 5000]`, envoi d'ordre `[1060, 2070, 3065, 4130, 5080]`.

1. **(3 pts)** Calcule les latences tick-to-trade et leur moyenne.
2. **(3 pts)** Calcule le p50 et le p99 avec la méthode **nearest-rank** (explicite la méthode).
3. **(2 pts)** Un tick a un timestamp de venue supérieur au timestamp local de réception. Quelles explications et quelles vérifications ?

---

## Partie 3 — Études de cas (40 points)

### Cas 1 — Le gap qui fausse le carnet (20 points)

Une plateforme de market data reçoit un flux multicast. À 10:15, elle détecte un saut de séquence de 50 messages. Le carnet continue d'être mis à jour avec les messages suivants. Les stratégies voient un best bid qui semble trop haut et envoient des ordres. Le snapshot de secours est disponible mais prend 800 ms. Le risk n'a pas été alerté.

1. **(6 pts)** Quelles causes plausibles du gap, et quels contrôles auraient dû se déclencher ?
2. **(7 pts)** Décris la réponse immédiate : carnet, stratégies, risk, kill switch, communication.
3. **(7 pts)** Propose des corrections structurelles et des preuves pour éviter la récidive.

### Cas 2 — L'ordre fantôme (20 points)

Après une reconnexion, une passerelle renvoie un ordre dont l'accusé n'avait pas été reçu. La venue exécute les deux ordres. La position diverge de **200 unités**. Le kill switch est disponible mais l'opérateur hésite car il craint de bloquer les annulations.

1. **(5 pts)** Explique comment l'absence d'idempotence a créé le doublon.
2. **(5 pts)** Quelles actions immédiates, et quelles opérations doivent rester autorisées malgré le kill switch ?
3. **(5 pts)** Comment réconcilier les deux ordres et prouver l'état final ?
4. **(5 pts)** Rédige cinq mesures préventives pour la passerelle et le runbook.

---

## 🧭 Gestion du temps et méthode

| Séquence | Durée | Conseil |
|---|---:|---|
| Partie 1 | 25 min | 2 à 3 min par question ; mécanisme, conséquence, contrôle ou limite |
| Partie 2 | 35 min | Poser la formule, les unités, les hypothèses avant de calculer ; vérifier les ordres de grandeur |
| Partie 3 | 50 min | Hiérarchiser les actions, distinguer mitigation et cause racine, préserver les preuves |
| Relecture | 10 min | Unités, timezones, verbes (« expliquer », « proposer », « prouver »), chiffres cohérents |

**Conseils de rédaction** :

- En partie 1, une réponse de 3 à 6 lignes suffit : pénalise la paraphrase sans mécanisme, pas la concision.
- En partie 2, écris les formules avant les résultats ; une erreur reportée dans un calcul ultérieur n'est pas pénalisée deux fois si la formule reste juste. Accepte les arrondis mineurs si la méthode est correcte.
- En partie 3, valorise les réponses qui ordonnent les actions, distinguent mitigation et cause racine, conservent les preuves et proposent une prévention testable.
- Ne désactive jamais le risk, le kill switch ou la réconciliation sans analyse de risque documentée : perte de points sur le critère sécurité.
- N'invente pas de chiffre sans hypothèse ni de mesure non reproductible.

---

## 📊 Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| **Diagnostic** | Affirmations sans mécanisme | Mécanismes corrects, hypothèses claires | Hiérarchise, relie les couches, identifie les limites |
| **Mesure** | Aucune métrique ou métrique inadaptée | Métriques pertinentes, protocole simple | Protocole contrôlé, queues, biais, coût de l'outil |
| **Correction** | Solution unique non justifiée | Plusieurs options, arbitrages | Décision argumentée, risque, réversibilité, prévention |
| **Sécurité** | Ignorée | Mentionnée | Intégrée aux arbitrages, pas de raccourci dangereux |
| **Communication** | Confus | Claire | Synthétique, priorisée, actionnable |

> **Consigne de correction** : toute réponse qui propose une optimisation sans mesure, ou qui désactive une protection de sécurité sans analyse de risque documentée, ne peut pas obtenir la note maximale sur le critère concerné.

---

## 📝 Barème détaillé

### Partie 1 — 30 points

Chaque question vaut 3 points : environ **1,5 pt** pour le mécanisme correct, **1 pt** pour le risque ou la conséquence, **0,5 pt** pour le contrôle, la mesure ou la limite.

| Question | Attendu principal | Erreur fréquente |
|---|---|---|
| 1 | Saut, doublon et désordre indétectables ; carnet faux sans erreur visible | Répondre « il manque des données » sans lien avec le carnet |
| 2 | Snapshot = état complet ; incrément = delta ; gap récupéré par snapshot + replay/tampon | Appliquer un snapshot sans gérer les incréments intermédiaires |
| 3 | `ClOrdID` stable, cache/registre, retry sans second effet | Proposer un nouvel ID à chaque retry |
| 4 | Quantité, notionnel, position projetée, prix/tick, instrument/session, débit, kill switch | Lister seulement la validation de schéma |
| 5 | Fenêtre, source, filtres trades/quotes, unité, volume ; divergence documentée | Croire que le VWAP est unique sans convention |
| 6 | Trois périmètres distincts ; distributions non additives ; venue incluse dans ack/round-trip | Additionner p99 tick-to-trade et p99 réseau |
| 7 | Redémarrage rejoue des ordres non réconciliés, crée des doublons, perd l'état | Répondre « ça crée du downtime » sans risque de position |
| 8 | Messages bruts, IDs, séquences, timestamps, accusés, exécutions, logs, config | Oublier les timestamps ou la configuration active |
| 9 | Séparation des privilèges, identités, réseau, permissions ; market data ≠ ordre | Se limiter à « c'est plus propre » ou à un pare-feu unique |
| 10 | Ticks, schéma versionné, config, code/artefact, référentiel, horloges, déterminisme | Citer seulement les ticks |

### Partie 2 — 30 points

**Exercice 2.1 (12 pts)** :

1. Débit : 1,5 pt par calcul de venue, 1 pt pour le total messages/s, 1,5 pt pour la conversion Mbit/s (`octets × 8 / 1e6`). Une erreur d'unité unique (facteur 8 ou 10⁶) coûte au plus 1 pt si le raisonnement reste cohérent.
2. Stockage moyen : 2 pts pour la formule par venue (`débit_octets × secondes / 1e9`), 1 pt pour le total, 1 pt pour le facteur de pic ×4. La durée de 6,5 h = 23 400 s doit être explicite.
3. Réplicas et compression : 1,5 pt pour l'application des deux facteurs, 1 pt pour le choix moyen/pic, 1,5 pt pour les hypothèses documentées (réplicas, compression, rétention, index, snapshots, marge). Tout choix différent est accepté s'il est justifié et cohérent.

**Exercice 2.2 (10 pts)** :

1. Best bid 100,10 ; best ask 100,30 ; spread 0,20 : 1 pt par valeur avec unité.
2. Position projetée 1 100, donc **à la limite** : 2 pts. L'ordre limite à 100,40 peut balayer le premier niveau (`60 × 100,30`) puis le second (`40 × 100,40`) : 2 pts pour la nouvelle position 1 100 et le contrôle du reliquat (0) ; bloquer toute quantité au-delà de la limite de position.
3. Autres contrôles : au moins quatre pertinents parmi notionnel, prix/tick, lot, session, instrument, compte, débit, kill switch, pouvoir d'achat, auto-trader : 3 pts.

**Exercice 2.3 (8 pts)** :

1. Latences `[60, 70, 65, 130, 80]` : 2 pts ; moyenne **81 µs** : 1 pt.
2. Tri, **p50 = 70 µs**, **p99 = 130 µs** avec méthode nearest-rank explicitée : 1 pt tri, 1 pt p50, 1 pt p99. Une interpolation différente est acceptée si elle est nommée et cohérente.
3. Explications (offset d'horloge, unité/timezone, domaine différent, timestamp futur, point de capture, latence négative non réelle) : 1 pt pour au moins deux ; vérifications (PTP/NTP, unité, source, ne pas interpréter la différence comme une latence) : 1 pt.

### Partie 3 — 40 points

**Cas 1 — Le gap qui fausse le carnet (20 pts)** :

1. **Causes et contrôles (6 pts)** : 3 pts pour au moins trois causes plausibles (perte multicast, buffer, filtre, désynchronisation, switch, saturation, redémarrage) ; 3 pts pour les contrôles attendus (séquence, gap, fraîcheur, état du carnet, compteurs NIC/switch, alerte). « Redémarrer » seul n'obtient pas les points de contrôle.
2. **Réponse immédiate (7 pts)** : 2 pts marquer le carnet incomplet et geler les décisions ; 2 pts snapshot/replay sans utiliser le carnet faux ; 1,5 pt alerter le risk et envisager le kill switch ; 1,5 pt communication, chronologie et conservation des preuves. Les actions doivent être ordonnées et ne pas aggraver l'exposition.
3. **Corrections et preuves (7 pts)** : 3 pts corrections (récupération automatique bornée, détection précoce, tests de perte, runbook, surveillance) ; 2 pts preuves (logs, compteurs, horodatage, configuration, post-mortem) ; 2 pts prévention et vérification (test de non-régression, exercice, suivi des actions).

**Cas 2 — L'ordre fantôme (20 pts)** :

1. **Mécanisme du doublon (5 pts)** : 2 pts absence d'idempotence et identifiant instable ; 2 pts scénario timeout/retry ; 1 pt conséquence (deux ordres, position +200).
2. **Actions immédiates et opérations autorisées (5 pts)** : 2 pts kill switch des nouveaux ordres ; 2 pts maintien des **annulations, statuts et réconciliation** ; 1 pt identification et préservation des preuves. Bloquer les annulations est une erreur éliminant au moins 2 pts.
3. **Réconciliation et preuve (5 pts)** : 2 pts interrogation de la venue et comparaison ordres/exécutions/positions ; 2 pts correction tracée et validée ; 1 pt sign-off et preuves conservées.
4. **Mesures préventives (5 pts)** : 1 pt par mesure solide et actionnable parmi `ClOrdID` stable, cache persistant, interrogation avant retry, tests de reconnexion, réconciliation automatique, runbook, alerte sur ordres inconnus, *fencing*. Éviter les mesures vagues.

---

## ✅ Synthèse — ce que l'examen évalue

- **Mécanismes avant slogans** : savoir expliquer *pourquoi* un carnet devient faux, *pourquoi* un retry duplique, *pourquoi* un redémarrage aggrave, *pourquoi* un tick-to-trade n'est pas un round-trip.
- **Chiffres et unités** : capacité, stockage, réplicas, compression, carnet, spread, latences, percentiles — formules posées avant résultats, hypothèses explicites.
- **Décision et réversibilité** : ordonner les actions, préserver les preuves, distinguer mitigation et cause racine, proposer des préventions **testables**.
- **Sécurité intégrée** : ne jamais désactiver risk, kill switch ou réconciliation sans analyse documentée ; maintenir les annulations même sous kill switch.
- **Limites** : nommer ce que l'outil ne voit pas, ce que la mesure ne prouve pas, ce que le chiffre suppose.

> **À retenir :** un bon ingénieur trading ne récite pas la théorie : il **prouve** ce qu'il avance, chiffre ses hypothèses, hiérarchise ses actions et laisse un système plus sûr après l'incident qu'avant.

> [← Module 10](11-module-10-projet-runbook.md) · [Index](README.md) · [Annexes →](13-annexes.md)
