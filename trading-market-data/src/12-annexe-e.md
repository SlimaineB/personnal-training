# Annexe E : Corrigés des TP, ateliers et examen

<!-- ESSENTIEL:DEBUT -->
## En bref

Le dimensionnement doit inclure un facteur de pic, les réplicas, les index, les snapshots et la compression.
- Le tick-to-trade n'inclut ni la latence venue, ni l'exécution, ni l'accusé.
- Pour rejouer une décision, stockez les ticks, les données de référence, la version du code et de la configuration, ainsi que les timestamps de venue et de réception. Le checksum dépend du séparateur et de l'encodage
- Il doit être calculé sur le message complet jusqu'au champ `10`.
- Un champ ajouté change la longueur et le checksum.
- Une séquence inattendue doit déclencher une demande de resend ou une reconnexion selon la politique, avec journalisation des deux côtés.
- FIX est lisible et interopérable
- SBE est compact mais impose un schéma strict et versionné.

## Parcours du chapitre

- E.1 TP 1 : Modèle de flux et budget
- E.2 TP 2 : Message FIX
- E.3 TP 3 : Carnet
- E.4 TP 4 : Contrôles pré-trade
- E.5 TP 5 : Ticks Parquet
- E.6 TP 6 : Latence tick-to-trade
- E.7 Ateliers
- E.8 Corrigé de l'examen
- E.9 Cas supplémentaires : corrigés détaillés
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## E.1 TP 1 : Modèle de flux et budget

```text
XNAS: pps=90,000 mbps=57.6 stockage_go_jour=168.48 maj_par_symbole=112.5
XEUR: pps=45,000 mbps=23.0 stockage_go_jour=67.39 maj_par_symbole=150.0
total_pps=135,000 debit_mbps=80.64
budget_us=190 marge_us=10
verdict=OK
```

Le dimensionnement doit inclure un facteur de pic, les réplicas, les index, les snapshots et la compression.
- Le tick-to-trade n'inclut ni la latence venue, ni l'exécution, ni l'accusé.
- Pour rejouer une décision, stockez les ticks, les données de référence, la version du code et de la configuration, ainsi que les timestamps de venue et de réception.


## E.2 TP 2 : Message FIX

```text
type=D id=ORD-0001 symbole=AAPL
side=1 qty=100 prix=150.25
checksum=102 valide=True manquants=[]
statut=OK
```

Le checksum dépend du séparateur et de l'encodage
- Il doit être calculé sur le message complet jusqu'au champ `10`.
- Un champ ajouté change la longueur et le checksum.
- Une séquence inattendue doit déclencher une demande de resend ou une reconnexion selon la politique, avec journalisation des deux côtés.
- FIX est lisible et interopérable
- SBE est compact mais impose un schéma strict et versionné.


## E.3 TP 3 : Carnet

```text
best_bid=10010 best_ask=10050 spread_cents=40
niveaux_bid=[(10010, 150), (10000, 200)]
niveaux_ask=[(10050, 90)]
gap=(7, 7) etat=INCOMPLET
```

Le gap est détecté avant l'application de l'événement 8
- Le carnet doit être marqué incomplet et ne pas être utilisé pour décider.
- Une récupération par snapshot ou replay est nécessaire.
- Les prix doivent être des entiers en ticks ou des décimales exactes, pas des flottants approximatifs.


## E.4 TP 4 : Contrôles pré-trade

```text
O1: ACCEPTE position=1400 notionnel=3005000
O2: REJET motif=position
O3: ACCEPTE position=1000 notionnel=6008000
O4: REJET motif=quantite
O5: ACCEPTE position=1100 notionnel=1500000
O6: REJET motif=debit
position_finale=1100 acceptes=3
```

La position projetée inclut l'ordre courant et les ordres ouverts non exécutés.
- Un retry doit utiliser le même `ClOrdID` et un cache persistant.
- Le contrôle de prix aberrant compare au meilleur bid/ask et à un seuil de ticks
- Le tick size et le lot size sont spécifiques à la venue.
- Le kill switch doit laisser passer les annulations et la réconciliation.


## E.5 TP 5 : Ticks Parquet

```text
lignes=5 partitions=['date=2026-12-24']
colonnes=['symbol', 'price_cents', 'qty', 'notional_cents', 'date']
AAPL: ticks=3 qty=350 vwap=100.1429
MSFT: ticks=2 qty=30 vwap=200.0667
```

Le VWAP est calculé sur les ticks de trade, pas sur les quotes.
- Le partitionnement par date limite le nombre de fichiers
- Un partitionnement par symbole peut créer des milliers de petits fichiers.
- Kafka doit choisir explicitement at-least-once ou exactly-once, avec un identifiant d'événement et une déduplication.


## E.6 TP 6 : Latence tick-to-trade

```text
E1: ingestion=12 carnet=13 decision=15 sortie=18 tick_to_trade=58
E2: ingestion=15 carnet=15 decision=15 sortie=20 tick_to_trade=65
E3: ingestion=10 carnet=18 decision=20 sortie=14 tick_to_trade=62
E4: ingestion=30 carnet=30 decision=30 sortie=30 tick_to_trade=120
E5: ingestion=15 carnet=15 decision=20 sortie=20 tick_to_trade=70
ingestion_p50=15 tick_to_trade_p50=65 tick_to_trade_p99=120 tick_to_ack_p99=500
```

Le p99 du tick-to-trade et celui du tick-to-ack ne s'additionnent pas : ce sont des distributions différentes.
- Le p99 du tick-to-ack inclut l'attente de l'accusé et la latence venue.
- Une mesure en charge fermée peut sous-estimer la queue
- Utilisez une charge ouverte et des timestamps planifiés.


## E.7 Ateliers

### Atelier 7 : Plan de déploiement

```text
configuration=OK
secrets=OK
artefact=OK
rollback=OK
connectivite=OK
horloge=OK
risk=OK
kill_switch=OK
supervision=OK
reconciliation=OK
fenetre=KO
verdict=BLOQUE
```

La fenêtre non approuvée bloque le déploiement. Avant l'ouverture, vérifiez les séquences, le carnet initial, l'horloge, les limites et le kill switch. Un changement de schéma doit être compatible ou déployé en expand/contract.

### Atelier 8 : Incident

```text
score=12 severite=SEV1
- activer le kill switch pour les nouveaux ordres
- verifier la session, les sequences et les ordres ouverts
- demander un snapshot et marquer le carnet incomplet
- lancer la reconciliation positions/ordres/executions
- ouvrir un journal d'incident horodate et nommer un commandant
```

À retenir :
- Le kill switch bloque les nouveaux ordres mais doit laisser passer les annulations et la réconciliation.
- Conservez les messages bruts, les IDs, les timestamps, les logs, la configuration et les captures.
- La réconciliation doit être signée et documentée.

### Atelier 9 : Audit sécurité

```text
[haute] MFA absente pour les operateurs
[haute] secrets hors coffre
[haute] service market data autorise a envoyer des ordres
[moyenne] artefacts non signes
total=4
```

Priorisez la séparation market data / ordres, les secrets et la MFA. Un accès d'urgence doit être temporaire, tracé et révoqué. Les artefacts doivent être signés et vérifiés au déploiement.

### Atelier 10 : Preuves finales

```text
latence=OK
gaps=OK
reconciliation=OK
risk=OK
kill_switch=OK
audit=OK
securite=OK
rollback=OK
runbook=OK
verdict=PRET
```

Un verdict automatique ne remplace pas une revue humaine, un plan de communication et une fenêtre approuvée. Le rejeu doit être reproductible avec les versions de schéma, de code et de configuration.

## E.8 Corrigé de l'examen

### Partie 1 : Éléments de réponse

1. Sans séquence, impossible de détecter un gap, un doublon ou un désordre :
    - Le carnet peut être faux sans erreur visible.
    - La séquence et la récupération sont indispensables.

2. Un snapshot est une image complète :
    - Un incrément est une mise à jour.
    - Un gap se récupère par snapshot, replay ou resynchronisation, et le carnet est marqué incomplet entre-temps.

3. Un ordre idempotent ne crée pas de doublon si le retry est répété.
    - Sans idempotence, un timeout suivi d'un retry peut envoyer deux ordres identiques.

4. Quantité, notionnel, position projetée, prix/tick, compte/instrument, session, débit, kill switch.
    - Priorité aux limites qui peuvent causer une perte immédiate.

5. Le VWAP dépend de la fenêtre, des filtres (trades/quotes), de la source et de l'unité de prix.
    - Un VWAP sur trades et un VWAP sur quotes divergent.

6. Tick-to-trade = tick → envoi :
    - Tick-to-ack = tick → accusé
    - Round-trip = aller-retour venue.
    - Ils ne s'additionnent pas car ce sont des distributions et des périmètres différents.

7. Un redémarrage peut renvoyer des ordres non réconciliés, créer des doublons ou aggraver une position incohérente.
    - Il doit être contrôlé et idempotent.

8. Messages bruts, `ClOrdID`, `OrderID`, séquences, timestamps, logs de session, accusés, exécutions, configuration et captures.

9. Le market data ne doit pas pouvoir envoyer d'ordres : séparation des rôles, identités, réseau et permissions.
    - Une compromission de flux ne doit pas devenir une compromission d'ordres.

10. Un rejeu est reproductible avec les ticks, le schéma versionné, la configuration, le code, les données de référence et les horloges documentées.


### Partie 2 : Calculs

**2.1** XA : `60 000 × 90 = 5 400 000` o/s = 43,2 Mbit/s ; XB : `25 000 × 70 = 1 750 000` o/s = 14 Mbit/s. Total : 85 000 msg/s et 57,2 Mbit/s. Stockage moyen : XA `5,4e6 × 23 400 / 1e9 = 126,36 Go` ; XB `1,75e6 × 23 400 / 1e9 = 40,95 Go` ; total 167,31 Go/jour. Avec pic ×4 : 669,24 Go/jour. Avec 3 copies et compression 2,5 : `167,31 × 3 / 2,5 = 200,77 Go/jour` en moyenne, ou `669,24 × 3 / 2,5 = 803,09 Go/jour` si l'on applique le pic. Documentez le choix.

**2.2** Best bid 100,10 ; best ask 100,30 ; spread 0,20. Position projetée `1 000 + 100 = 1 100`, donc acceptable à la limite. L'ordre limite à 100,40 exécute `60` unités à `100,30` puis `40` unités à `100,40` : position finale 1 100, reliquat 0 ; toute quantité supplémentaire doit être bloquée. Contrôles : notionnel, prix/tick, lot, session, instrument, débit, kill switch, pouvoir d'achat.

**2.3** Latences : `[60, 70, 65, 130, 80]` µs ; moyenne `405/5 = 81` µs. Tri : `[60, 65, 70, 80, 130]` ; p50 = 70 µs (index 2), p99 = 130 µs (index 4). Un timestamp venue supérieur au local peut venir d'un offset d'horloge, d'une unité/timezone erronée, d'un timestamp futur ou d'un domaine différent. Vérifiez PTP/NTP, l'unité, la timezone et le point de capture ; ne traitez pas une latence négative comme réelle.

### Partie 3 : Études de cas

**Cas 1**

- Causes possibles : perte multicast, buffer, filtre, désynchronisation, switch, redémarrage.
- Contrôles : séquence, gap, fraîcheur, état du carnet, compteurs NIC/switch.
- Réponse : marquer le carnet incomplet, bloquer les décisions, demander un snapshot, alerter le risk, envisager le kill switch, communiquer.
- Corrections : surveillance des gaps, récupération automatique bornée, tests de perte, runbook, preuves.


**Cas 2**

- Sans idempotence, le retry crée un deuxième ordre.
- Actions : activer le kill switch pour les nouveaux ordres, conserver les annulations et la réconciliation, identifier les deux ordres, interroger la venue, corriger la position avec validation et trace.
- Prévention : `ClOrdID` stable, cache persistant, tests de reconnexion, réconciliation automatique, runbook et revue.


## E.9 Cas supplémentaires : corrigés détaillés

Ces cas peuvent être utilisés en entraînement, en examen blanc ou en exercice d'équipe.
- Ils ne modifient ni la durée de 2 h ni le format de 100 points de l'examen principal.
- Pour chaque cas, la correction valorise le raisonnement, l'ordre des actions, la préservation des preuves et la prévention
- Les points indiqués sont une proposition de barème.


### Cas 3 : Le risk indisponible en pleine séance (20 points)

**Énoncé**

- À 11:40, le heartbeat du service de risk disparaît.
- Les stratégies continuent d'envoyer des ordres
- La passerelle accepte car le cache de limites local est encore présent.
- Douze secondes plus tard, l'astreinte constate que le risk principal est arrêté et que le risk de secours n'a jamais été testé.
- Le book est calme mais une annonce macroéconomique est prévue dans dix minutes.


**Corrigé attendu** :

1. **Qualification et containment (6 pts)** : identifier l'impact (aucun contrôle dynamique de position/notionnel), l'heure de perte, les stratégies concernées, les ordres envoyés depuis la panne et les positions projetées.
    - Utiliser le kill switch pour bloquer les nouveaux ordres, tout en laissant annulations, statuts et réconciliation.
    - Ne pas s'appuyer sur le cache local comme preuve de contrôle si sa fraîcheur ou sa version n'est pas vérifiée (2 pts pour le kill switch et les opérations conservées, 2 pts pour l'identification du périmètre, 2 pts pour la préservation des logs et de l'état).

2. **Décision risk (7 pts)** : choisir entre attendre la reprise, basculer sur un risk de secours testé, ou utiliser des limites statiques bornées avec validation humaine.
    - Justifier selon l'impact, la durée et la proximité de l'annonce.
    - Réduire le périmètre (symboles/stratégies) et les limites si la reprise n'est pas immédiate.
    - Vérifier la version de configuration, l'horloge et les positions avant toute reprise.
    - Ranger explicitement l'option « continuer avec le cache sans contrôle » comme inacceptable sans analyse et plafond (3 pts décision argumentée, 2 pts limites/périmètre, 2 pts vérifications avant reprise).

3. **Reprise et preuves (7 pts)** : ne rouvrir qu'après heartbeat stable, réconciliation des ordres envoyés pendant la panne, contrôle des positions et test du risk.
    - Conserver la chronologie, les messages, les logs, l'état du cache, la configuration et la décision signée.
    - Post-mortem : pourquoi le risk de secours n'était pas testé, pourquoi la bascule n'est pas automatique ou encadrée, comment détecter plus vite.
    - Actions : redondance testée, watchdog avec alerte, mode fail-closed ou limites statiques documentées, exercice de bascule (3 pts reprise contrôlée, 2 pts preuves, 2 pts actions préventives).


### Cas 4 : La clé de session dans les logs (20 points)

**Énoncé**

- Un développeur découvre qu'un champ `RawMessage` contenant la clé de session FIX apparaît dans les logs de debug d'un service de supervision.
- Les logs sont conservés 30 jours sur un serveur accessible à l'équipe d'exploitation.
- Aucune alerte n'a été déclenchée.


**Corrigé attendu** :

1. **Évaluation (5 pts)** : qualifier l'exposition (secret, durée, nombre de lecteurs, accès externes éventuels, utilisation de la clé), considérer la clé comme compromise, identifier les sessions et comptes concernés, vérifier si des ordres ont été envoyés pendant la période (2 pts qualification, 2 pts périmètre, 1 pt horodatage/domaine).

2. **Confinement (5 pts)** : révoquer et rotationner la clé avec la procédure de double secret ou une fenêtre de bascule :
    - Invalider les sessions concernées si nécessaire
    - Examiner les journaux de session et d'ordres
    - Activer le kill switch si activité suspecte
    - Restreindre l'accès au serveur de logs et préserver les preuves (2 pts révocation/rotation, 2 pts examen des ordres, 1 pt preuves).

3. **Correction et prévention (7 pts)** : supprimer le log du champ sensible, activer la masquage par défaut, revoir les niveaux de log en production, réduire la rétention des logs de debug, restreindre l'accès et chiffrer, ajouter un scan de secrets dans le code et les logs, tester la détection d'accès au coffre et d'exfiltration, ajouter une alerte sur l'usage anormal de la clé.
    - Documenter la leçon : les logs de debug sont un actif sensible (3 pts correction immédiate, 2 pts contrôles de prévention, 2 pts détection/test).

4. **Preuves et notification (3 pts)** : dossier d'incident, chronologie, décisions, hashes des logs, accès au serveur, notification conformité/sécurité selon la politique, actions avec propriétaires et échéances.


### Barème indicatif des cas supplémentaires

Chaque cas est noté sur 20 points avec la même logique que l'examen : 40 % pour le diagnostic et la qualification, 35 % pour la décision et les actions immédiates, 25 % pour les preuves et la prévention.
- Un cas supplémentaire réussi exige au moins un mécanisme correct, une action ordonnée, une preuve conservée et une mesure préventive testable.
- Une réponse qui propose de désactiver le risk, le kill switch ou les annulations sans analyse de risque documentée perd les points de sécurité et de décision.
<!-- DETAIL:FIN -->
