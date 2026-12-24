# Annexe E — Corrigés des TP, ateliers et examen

## E.1 TP 1 — Modèle de flux et budget

```text
XNAS: pps=90,000 mbps=57.6 stockage_go_jour=168.48 maj_par_symbole=112.5
XEUR: pps=45,000 mbps=23.0 stockage_go_jour=67.39 maj_par_symbole=150.0
total_pps=135,000 debit_mbps=80.64
budget_us=190 marge_us=10
verdict=OK
```

Le dimensionnement doit inclure un facteur de pic, les réplicas, les index, les snapshots et la compression. Le tick-to-trade n'inclut ni la latence venue, ni l'exécution, ni l'accusé. Pour rejouer une décision, stockez les ticks, les données de référence, la version du code et de la configuration, ainsi que les timestamps de venue et de réception.

## E.2 TP 2 — Message FIX

```text
type=D id=ORD-0001 symbole=AAPL
side=1 qty=100 prix=150.25
checksum=102 valide=True manquants=[]
statut=OK
```

Le checksum dépend du séparateur et de l'encodage ; il doit être calculé sur le message complet jusqu'au champ `10`. Un champ ajouté change la longueur et le checksum. Une séquence inattendue doit déclencher une demande de resend ou une reconnexion selon la politique, avec journalisation des deux côtés. FIX est lisible et interopérable ; SBE est compact mais impose un schéma strict et versionné.

## E.3 TP 3 — Carnet

```text
best_bid=10010 best_ask=10050 spread_cents=40
niveaux_bid=[(10010, 150), (10000, 200)]
niveaux_ask=[(10050, 90)]
gap=(7, 7) etat=INCOMPLET
```

Le gap est détecté avant l'application de l'événement 8 ; le carnet doit être marqué incomplet et ne pas être utilisé pour décider. Une récupération par snapshot ou replay est nécessaire. Les prix doivent être des entiers en ticks ou des décimales exactes, pas des flottants approximatifs.

## E.4 TP 4 — Contrôles pré-trade

```text
O1: ACCEPTE position=1400 notionnel=3005000
O2: REJET motif=position
O3: ACCEPTE position=1000 notionnel=6008000
O4: REJET motif=quantite
O5: ACCEPTE position=1100 notionnel=1500000
O6: REJET motif=debit
position_finale=1100 acceptes=3
```

La position projetée inclut l'ordre courant et les ordres ouverts non exécutés. Un retry doit utiliser le même `ClOrdID` et un cache persistant. Le contrôle de prix aberrant compare au meilleur bid/ask et à un seuil de ticks ; le tick size et le lot size sont spécifiques à la venue. Le kill switch doit laisser passer les annulations et la réconciliation.

## E.5 TP 5 — Ticks Parquet

```text
lignes=5 partitions=['date=2026-12-24']
colonnes=['symbol', 'price_cents', 'qty', 'notional_cents', 'date']
AAPL: ticks=3 qty=350 vwap=100.1429
MSFT: ticks=2 qty=30 vwap=200.0667
```

Le VWAP est calculé sur les ticks de trade, pas sur les quotes. Le partitionnement par date limite le nombre de fichiers ; un partitionnement par symbole peut créer des milliers de petits fichiers. Kafka doit choisir explicitement at-least-once ou exactly-once, avec un identifiant d'événement et une déduplication.

## E.6 TP 6 — Latence tick-to-trade

```text
E1: ingestion=12 carnet=13 decision=15 sortie=18 tick_to_trade=58
E2: ingestion=15 carnet=15 decision=15 sortie=20 tick_to_trade=65
E3: ingestion=10 carnet=18 decision=20 sortie=14 tick_to_trade=62
E4: ingestion=30 carnet=30 decision=30 sortie=30 tick_to_trade=120
E5: ingestion=15 carnet=15 decision=20 sortie=20 tick_to_trade=70
ingestion_p50=15 tick_to_trade_p50=65 tick_to_trade_p99=120 tick_to_ack_p99=500
```

Le p99 du tick-to-trade et celui du tick-to-ack ne s'additionnent pas : ce sont des distributions différentes. Le p99 du tick-to-ack inclut l'attente de l'accusé et la latence venue. Une mesure en charge fermée peut sous-estimer la queue ; utilisez une charge ouverte et des timestamps planifiés.

## E.7 Ateliers

### Atelier 7 — Plan de déploiement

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

### Atelier 8 — Incident

```text
score=12 severite=SEV1
- activer le kill switch pour les nouveaux ordres
- verifier la session, les sequences et les ordres ouverts
- demander un snapshot et marquer le carnet incomplet
- lancer la reconciliation positions/ordres/executions
- ouvrir un journal d'incident horodate et nommer un commandant
```

Le kill switch bloque les nouveaux ordres mais doit laisser passer les annulations et la réconciliation. Conservez les messages bruts, les IDs, les timestamps, les logs, la configuration et les captures. La réconciliation doit être signée et documentée.

### Atelier 9 — Audit sécurité

```text
[haute] MFA absente pour les operateurs
[haute] secrets hors coffre
[haute] service market data autorise a envoyer des ordres
[moyenne] artefacts non signes
total=4
```

Priorisez la séparation market data / ordres, les secrets et la MFA. Un accès d'urgence doit être temporaire, tracé et révoqué. Les artefacts doivent être signés et vérifiés au déploiement.

### Atelier 10 — Preuves finales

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

### Partie 1 — Éléments de réponse

1. Sans séquence, impossible de détecter un gap, un doublon ou un désordre ; le carnet peut être faux sans erreur visible. La séquence et la récupération sont indispensables.
2. Un snapshot est une image complète ; un incrément est une mise à jour. Un gap se récupère par snapshot, replay ou resynchronisation, et le carnet est marqué incomplet entre-temps.
3. Un ordre idempotent ne crée pas de doublon si le retry est répété. Sans idempotence, un timeout suivi d'un retry peut envoyer deux ordres identiques.
4. Quantité, notionnel, position projetée, prix/tick, compte/instrument, session, débit, kill switch. Priorité aux limites qui peuvent causer une perte immédiate.
5. Le VWAP dépend de la fenêtre, des filtres (trades/quotes), de la source et de l'unité de prix. Un VWAP sur trades et un VWAP sur quotes divergent.
6. Tick-to-trade = tick → envoi ; tick-to-ack = tick → accusé ; round-trip = aller-retour venue. Ils ne s'additionnent pas car ce sont des distributions et des périmètres différents.
7. Un redémarrage peut renvoyer des ordres non réconciliés, créer des doublons ou aggraver une position incohérente. Il doit être contrôlé et idempotent.
8. Messages bruts, `ClOrdID`, `OrderID`, séquences, timestamps, logs de session, accusés, exécutions, configuration et captures.
9. Le market data ne doit pas pouvoir envoyer d'ordres : séparation des rôles, identités, réseau et permissions. Une compromission de flux ne doit pas devenir une compromission d'ordres.
10. Un rejeu est reproductible avec les ticks, le schéma versionné, la configuration, le code, les données de référence et les horloges documentées.

### Partie 2 — Calculs

**2.1** XA : `60 000 × 90 = 5 400 000` o/s = 43,2 Mbit/s ; XB : `25 000 × 70 = 1 750 000` o/s = 14 Mbit/s. Total : 85 000 msg/s et 57,2 Mbit/s. Stockage moyen : XA `5,4e6 × 23 400 / 1e9 = 126,36 Go` ; XB `1,75e6 × 23 400 / 1e9 = 40,95 Go` ; total 167,31 Go/jour. Avec pic ×4 : 669,24 Go/jour. Avec 3 copies et compression 2,5 : `167,31 × 3 / 2,5 = 200,77 Go/jour` en moyenne, ou `669,24 × 3 / 2,5 = 803,09 Go/jour` si l'on applique le pic. Documentez le choix.

**2.2** Best bid 100,10 ; best ask 100,30 ; spread 0,20. Position projetée `1 000 + 100 = 1 100`, donc acceptable à la limite. Une exécution partielle à 100,30 puis 100,40 porte la position à 1 100 si la quantité totale est 100 ; toute quantité supplémentaire doit être bloquée. Contrôles : notionnel, prix/tick, lot, session, instrument, débit, kill switch, pouvoir d'achat.

**2.3** Latences : `[60, 70, 65, 130, 80]` µs ; moyenne `405/5 = 81` µs. Tri : `[60, 65, 70, 80, 130]` ; p50 = 70 µs (index 2), p99 = 130 µs (index 4). Un timestamp venue supérieur au local peut venir d'un offset d'horloge, d'une unité/timezone erronée, d'un timestamp futur ou d'un domaine différent. Vérifiez PTP/NTP, l'unité, la timezone et le point de capture ; ne traitez pas une latence négative comme réelle.

### Partie 3 — Études de cas

**Cas 1** : causes possibles : perte multicast, buffer, filtre, désynchronisation, switch, redémarrage. Contrôles : séquence, gap, fraîcheur, état du carnet, compteurs NIC/switch. Réponse : marquer le carnet incomplet, bloquer les décisions, demander un snapshot, alerter le risk, envisager le kill switch, communiquer. Corrections : surveillance des gaps, récupération automatique bornée, tests de perte, runbook, preuves.

**Cas 2** : sans idempotence, le retry crée un deuxième ordre. Actions : activer le kill switch pour les nouveaux ordres, conserver les annulations et la réconciliation, identifier les deux ordres, interroger la venue, corriger la position avec validation et trace. Prévention : `ClOrdID` stable, cache persistant, tests de reconnexion, réconciliation automatique, runbook et revue.
