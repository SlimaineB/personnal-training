# Module 6 — Temps et latence de bout en bout

> **Objectifs**
>
> - Décomposer une latence tick-to-trade et round-trip avec des timestamps cohérents.
> - Éviter les pièges de mesure : horloges différentes, coordinated omission, warm-up, queue.
> - Définir des SLI/SLO de latence et des alertes utiles pour le trading.
> - Réaliser le TP 6 : calculer les latences par étage et les percentiles.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 5 · **TP associé** : TP 6.

## 6.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 5, savoir calculer une moyenne et un percentile, lire un timestamp et convertir µs/ms. Les notions de charge ouverte et de coordinated omission sont définies ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Tick-to-trade | Temps entre réception d'un tick et envoi d'un ordre | Mesure le chemin de décision complet, pas l'exécution chez la venue |
| Tick-to-ack | Temps entre réception du tick et accusé de l'ordre | Inclut l'aller-retour réseau et l'attente de la venue |
| Round-trip | Temps entre envoi d'un ordre et réception de l'accusé/exécution | Utile pour la session d'ordres, distinct du tick-to-trade |
| Ingestion | Temps entre arrivée réseau et disponibilité dans le système | Localise le coût du kernel, du décodage et du carnet |
| Domaine d'horloge | Ensemble d'horloges synchronisées entre elles (même source/domaine PTP) | Soustraire deux timestamps de domaines différents mesure un offset |
| PTP / NTP | Synchronisation fine (µs–ns) sur LAN / générale (ms) | Conditionne la validité de toute latence de bout en bout |
| Charge ouverte / fermée | Émission à cadence imposée / attente de réponse avant la suivante | La charge fermée sous-estime la latence quand le système ralentit |
| Coordinated omission | Omission des requêtes qui auraient dû partir pendant une pause | Supprime artificiellement les pires latences du p99 |
| Warm-up | Période de montée en charge avant mesure | Évite de mesurer le démarrage des caches, JIT et connexions |
| Histogramme / p50 / p99 / p999 | Distribution des latences et ses percentiles | La moyenne cache les événements rares qui coûtent de l'argent |
| SLI / SLO / budget d'erreur | Indicateur / objectif / marge de dépassement tolérée | Transforme un chiffre en alerte et en décision d'exploitation |
| Saturation / file | Système qui n'absorbe plus la charge / attente avant service | Le p99 explose avant la moyenne quand la file s'allonge |
| Little | `L = λ × W` : éléments en système = débit × temps moyen | Vérifie la cohérence entre débit, concurrence et latence mesurée |

### Schéma : décomposer sans mélanger les horloges

```text
venue t_v --(propagation)--> NIC t_rx -> kernel -> app t_start
                                                   |
                                            décision + carnet + risk
                                                   v
                                             app t_send -> NIC Tx -> venue t_ack
tick-to-trade = t_send - t_rx         (même domaine d'horloge requis)
tick-to-ack   = t_ack  - t_rx         (venue incluse, autre domaine !)
round-trip    = t_ack  - t_send
ingestion     = t_start - t_rx        (kernel + décodage + file)

chaque flèche peut contenir une file ; mesurez le p99 par étage, pas seulement le total
```

> **En production / hedge fund** — Les SLO sont définis par flux et par stratégie : un p99 tick-to-trade, un p99 tick-to-ack et un taux de dépassement avec fenêtre d'évaluation. Les métriques sont collectées en charge ouverte avec des timestamps d'émission planifiés et des histogrammes ; les alertes se déclenchent sur la consommation du budget d'erreur, pas sur un pic isolé. Toute comparaison entre deux machines exige de documenter le domaine d'horloge et la source de timestamp.
>
> **Erreur de débutant** — Comparer le tick-to-trade d'une machine à l'ack d'une autre sans convertir les horloges, ne regarder que la moyenne, ou mesurer avec un client qui attend la réponse avant d'envoyer. Un p99 calculé sur un mélange de charges (ouverture, clôture, volatilité) ne représente aucun régime réel.
>
> **À savoir expliquer** — La différence entre tick-to-trade, tick-to-ack et round-trip, pourquoi un timestamp matériel et un timestamp applicatif ne se soustraient pas sans conversion, et comment une charge ouverte corrige le coordinated omission. Expliquez aussi comment un SLO et un budget d'erreur se traduisent en alerte.

La **latence tick-to-trade** est le temps entre la réception d'un tick de marché et l'envoi de l'ordre. Elle se décompose en : réception, décodage, mise à jour du carnet, décision, contrôles de risque, sérialisation et envoi. Le **round-trip** ajoute l'aller-retour vers la venue et l'accusé. Le **tick-to-ack** inclut l'attente de l'accusé. Ces métriques ne sont pas interchangeables : un tick-to-trade de 50 µs avec un round-trip de 2 ms ne signifie pas que l'ordre est exécuté en 50 µs.

Les **horloges** doivent être cohérentes. Utilisez PTP/NTP, un timestamp matériel à la réception et un timestamp applicatif au moment de la décision. Si les timestamps viennent de machines différentes, convertissez-les ou mesurez des segments séparés. Un timestamp de venue et un timestamp local ne sont pas dans le même domaine ; leur différence inclut l'offset d'horloge, pas seulement la latence.

La **mesure** doit inclure les files et les attentes. Un générateur qui attend la réponse avant d'envoyer la suivante sous-estime la latence (charge fermée). Le **coordinated omission** se produit quand les événements qui auraient dû être émis pendant une pause ne sont pas comptés. Utilisez des timestamps d'émission planifiés, une charge ouverte et des histogrammes.

Le **warm-up** (caches, JIT, connexions, carnets) doit être séparé de la mesure. Les premiers messages sont souvent plus lents ; les inclure dans le p99 peut être trompeur, mais les ignorer peut masquer un problème de démarrage. Mesurez les deux : démarrage et régime stable. Définissez la fenêtre, le percentile, la charge et la topologie.

### Décomposition fine et conventions de mesure

Pour éviter les comparaisons invalides, fixez une convention de mesure et nommez chaque point de capture. Une décomposition exploitable utilise au minimum : `t_venue` (horodatage de la venue ou du flux), `t_nic` (horodatage matériel à la réception, si disponible), `t_rx` (réception applicative), `t_decoded` (message décodé et validé), `t_book` (carnet mis à jour), `t_decision` (stratégie satisfaite), `t_risk` (contrôles pré-trade terminés), `t_sent` (écriture socket réussie), `t_ack` (accusé de la venue) et `t_fill` (exécution). Les latences par étage sont les différences entre points adjacents ; la latence de bout en bout est la différence entre le point de départ et le point final choisis.

| Segment | Formule | Ce qu'il contient | Piège fréquent |
|---|---|---|---|
| Ingestion | `t_rx - t_nic` | démultiplication, copie, réveil de l'application | timestamps noyau désactivés ou horloge non matérielle |
| Décodage | `t_decoded - t_rx` | parsing, validation de schéma, allocation | allocations et GC dans le chemin chaud |
| Carnet | `t_book - t_decoded` | recherche d'instrument, application, tri | copie complète du carnet ou lock global |
| Décision | `t_decision - t_book` | calcul de signal, lecture de référence | rafraîchissement de configuration à chaud |
| Pré-trade | `t_risk - t_decision` | limites, position projetée, débit | appel réseau synchrone ou cache froid |
| Sortie | `t_sent - t_risk` | sérialisation, file, écriture socket | batching, Nagle, contrôle de congestion |
| Aller venue | `t_ack - t_sent` | propagation, moteur, file venue, réponse | comparer un ack FIX à un ack multicast |
| Exécution | `t_fill - t_ack` | mise en attente, matching, publication | confondre accusé et exécution |

Un `tick-to-trade` s'arrête à l'écriture socket ou à la sortie du processus selon la convention ; documentez laquelle. Un `tick-to-ack` inclut l'aller-retour réseau, la file d'entrée de la venue et le temps de traitement de la venue. Un `round-trip` se mesure idéalement avec une sonde de latence vers la venue ou un timestamp matériel de boucle ; il ne se déduit pas d'un `tick-to-trade`. Un `cancel-to-ack` et un `replace-to-ack` sont des SLI distincts : l'annulation est souvent plus critique que l'envoi, car elle limite l'exposition.

Ne sommez jamais des percentiles : `p99(A+B) != p99(A) + p99(B)`. Les queues peuvent être corrélées (un pic de charge ralentit plusieurs étages simultanément) ou décorrélées (la queue d'un étage est absorbée par un tampon en aval). Pour présenter une latence de bout en bout, mesurez directement la distribution complète sur le même échantillon, ou conservez les histogrammes par étage et recomposez la distribution si vous stockez les événements corrélés par identifiant. Présentez toujours le couple `(médiane, p99)` voire `(p50, p99, p99.9, max)` avec le nombre d'événements et la charge. Une moyenne de 60 µs avec un p99.9 de 3 ms peut être inacceptable pour une stratégie sensible à la queue, alors qu'une moyenne de 90 µs avec un p99.9 de 150 µs peut être acceptable.

### Domaines d'horloge, PTP et incertitude

Trois horloges coexistent : l'horloge murale (`CLOCK_REALTIME`, UTC, sujette aux sauts NTP et aux secondes intercalaires), l'horloge monotone (`CLOCK_MONOTONIC`, parfaite pour mesurer des durées sur une même machine) et l'horloge matérielle du NIC (PHC, souvent PTP). Sur une même machine, mesurez les durées avec l'horloge monotone pour éviter les sauts ; pour corréler avec des événements externes, utilisez un timestamp matériel et une source PTP.

Un timestamp de venue et un timestamp local appartiennent à deux domaines. La différence `t_local - t_venue` vaut `latence_vraie + (C_local - C_venue)` ; sans borne sur l'offset, elle n'est pas interprétable. Avec PTP, l'offset résiduel typique est de l'ordre de quelques centaines de nanosecondes à quelques microsecondes selon le réseau, les commutateurs et la charge. Si votre SLO est de 100 µs, un offset non borné de 2 ms rend la mesure inutile. Bornes l'incertitude : si `|offset| <= e` et `|skew| <= s`, la latence vraie appartient à `[mesure - e - s, mesure + e + s]`. Documentez `e`, la qualité de synchronisation et la date de dernière synchronisation.

PTP (IEEE 1588) utilise un grandmaster, des messages `Sync`/`Follow_Up`, `Delay_Req`/`Delay_Resp` et, en mode transparent ou boundary clock, des commutateurs qui compensent le temps de traversée. Les points à contrôler : profil PTP, domaine, priorité du grandmaster, redondance des sources, holdover en cas de perte de grandmaster, dérive de l'oscillateur en ppm, et horodatage matériel à la réception (les piles logicielles ajoutent de la gigue et de la latence de file). Une dérive de 10 ppm produit 36 ms par heure ; une dérive de 100 ppb produit 0,36 ms par heure. Activez la surveillance de l'offset et de la fréquence, et alertez avant que l'incertitude ne dépasse le budget de mesure.

Pour mesurer l'ingestion sans mélanger les domaines, stockez `t_nic` (matériel), `t_rx` (applicatif) et `t_venue` avec leur domaine d'horloge et l'offset mesuré au moment de l'événement. Calculez `t_rx - t_nic` localement (même domaine), puis `t_venue -> t_nic` uniquement si vous avez une borne d'offset ; sinon présentez la latence d'ingestion locale et la latence réseau comme deux segments distincts avec leur incertitude. Marquez les échantillons dont l'offset dépasse le seuil comme invalides plutôt que de les moyenner. En stockage analytique (Parquet, entrepôt), conservez le domaine, la source et la qualité de l'horodatage ; un timestamp sans domaine est une dette de mesure.

### Charge ouverte, coordinated omission et histogrammes

Un générateur en **charge fermée** attend la fin d'une requête avant d'émettre la suivante. Si le système ralentit, le générateur ralentit aussi : le nombre d'événements en attente diminue, et la latence mesurée exclut l'effet d'accumulation. Un générateur en **charge ouverte** émet selon un calendrier indépendant de la réponse, comme le marché réel. La latence correcte d'un événement est `t_completion - t_scheduled`, pas `t_completion - t_actual_start`. Le **coordinated omission** apparaît quand les événements planifiés pendant une pause ne sont jamais comptés ou sont comptés avec un départ décalé. Exemple : un flux planifié toutes les 1 ms subit une pause de 100 ms ; 100 événements sont dus pendant la pause. Un générateur naïf n'en enregistre qu'un ou aucun, et sous-estime massivement le p99.

Les remèdes sont mécaniques : horloge de planification, file d'événements due par timestamp, correction explicite par `t_scheduled`, charge ouverte contrôlée, et histogrammes qui conservent la queue. Un histogramme à buckets fixes ou logarithmiques (HdrHistogram, t-digest) permet de fusionner des fenêtres et des hôtes sans moyenne de percentiles. Choisissez la précision en fonction du SLO : des buckets de 1 µs sous 1 ms, puis logarithmiques au-delà, avec un maximum enregistré et un compteur de dépassements. Ne tronquez pas les queues avec un `reservoir sampling` : un échantillon aléatoire de 1 000 événements perd les rares pauses de 200 ms qui intéressent justement le trading. Pour les mesures exactes sur de petits volumes, triez ; pour les volumes élevés, exportez des histogrammes versionnés et mergez-les.

```python
from __future__ import annotations

import math


def percentile(values: list[int], q: float) -> int:
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]


scheduled = [i * 1_000 for i in range(200)]
completed: list[int] = []
for i, s in enumerate(scheduled):
    if 5 <= i < 15:
        completed.append(105_000 + (i - 5) * 1_000)
    elif i >= 15:
        completed.append(max(s + 1_000, 115_000 + (i - 15) * 100))
    else:
        completed.append(s + 1_000)

corrected = [c - s for s, c in zip(scheduled, completed)]
naive = [completed[i] - completed[i - 1] for i in range(1, len(completed))]
print(f"n={len(corrected)} p50_corrige={percentile(corrected, 50)} p99_corrige={percentile(corrected, 99)}")
print(f"n={len(naive)} p50_naif={percentile(naive, 50)} p99_naif={percentile(naive, 99)}")
print(f"evenements_omettables={sum(1 for v in corrected if v > 10_000)}")
```

Ce bloc montre l'écart entre une mesure corrigée par le temps planifié et une mesure naïve qui ne voit la pause qu'à travers l'espacement des réponses. En production, exportez à la fois le nombre d'événements planifiés, le nombre complétés, le nombre en retard et le maximum de latence : un déficit entre planifiés et complétés est un signal de saturation ou de perte.

### Warm-up, reproductibilité et protocole de test

Le **warm-up** couvre le démarrage du processus, le chargement des bibliothèques, la compilation JIT éventuelle, les fautes de page, l'ouverture des connexions, la réception du snapshot et la reconstruction du carnet. Séparez trois fenêtres : démarrage (les N premiers événements), montée en charge (ramp) et régime stable. Publiez les métriques des deux premières pour détecter les régressions de démarrage, et excluez-les explicitement du SLO de régime stable avec une justification écrite. Un système qui met 40 s à rattraper un carnet après redémarrage n'est pas prêt à trader à la première milliseconde.

Le protocole de test doit spécifier : version du code et de la configuration, taille et distribution des messages, taux et rafales, nombre de connexions, température du système, gouvernance CPU (frequency scaling, C-states, turbo), affinité IRQ et CPU, huge pages, isolation NUMA, présence d'un noyau temps réel ou d'un bypass, et coût de l'outil de mesure. Une mesure qui ajoute 20 µs de log ou de copie n'est pas une mesure du système non instrumenté. Testez avec un générateur sur une machine distincte ou des cœurs isolés, et vérifiez l'impact de la capture (tcpdump, miroir de port) sur la latence.

Répétez les essais pour estimer la variabilité : au moins cinq runs, avec intervalles de confiance ou simple étendue min/max des p99. Un p99 issu de 200 événements n'a pas la même précision qu'un p99 issu de 2 millions ; indiquez toujours `n`. Comparez les versions avec le même matériel, la même charge et la même graine de génération. Un gain de 5 µs sur un bruit de ±15 µs n'est pas démontré.

## 6.1 Définir les métriques et les SLO

Les **SLO** de latence doivent être liés à une décision métier : par exemple, 99 % des ticks traités en moins de 100 µs à la charge de référence, avec un taux d'erreur et une fraîcheur maximale. Une alerte sur le p99 sans contexte de charge produit du bruit. Ajoutez la profondeur de file, les drops, l'offset d'horloge et le taux de messages.

### Décliner les SLI, les SLO et le budget d'erreur

Un **SLI** est une mesure quantitative définie sur des événements valides : proportion de ticks traités sous `T` à la charge `L`, proportion d'accusés reçus sous `T`, fraîcheur maximale du carnet, taux de gaps non récupérés, taux de rejets techniques. Un **SLO** fixe une cible et une fenêtre sur ce SLI. Un **budget d'erreur** est le complément : un SLO de 99 % sur 30 jours autorise environ 7 h 12 min de non-conformité cumulée ; un SLO de 99,9 % autorise environ 43 min. Le budget transforme la latence en décision d'exploitation : quand il est consommé, on gèle les déploiements à risque, on renforce la capacité ou on réduit le périmètre.

| SLI | Définition | Cible exemple | Fenêtre | Signal d'alerte associé |
|---|---|---|---|---|
| Tick-to-trade | % de ticks décidés et envoyés < 100 µs | 99 % | 30 j | p99 glissant 5 min + profondeur de file |
| Tick-to-ack | % d'accusés reçus < 5 ms | 99 % | 30 j | timeout en hausse, RTT venue |
| Fraîcheur | âge du dernier tick < 250 ms en session | 99,9 % | 1 j | compteur de staleness, horloge |
| Intégrité carnet | % de séquences sans gap non résolu | 100 % | session | gap détecté, resync en cours |
| Rejets techniques | % d'ordres rejetés pour raison technique | < 0,01 % | 1 j | pic de rejets par code |
| Incertitude horloge | offset PTP absolu < 1 µs | 99,9 % | 1 j | offset, dérive, holdover |

Utilisez des alertes à **burn rate** multi-fenêtre plutôt qu'un seuil unique sur le p99 : une alerte rapide (fenêtre courte, budget consommé 14 fois plus vite que prévu) réveille l'astreinte, une alerte lente (fenêtre longue, consommation 2 fois plus vite) ouvre un ticket. Complétez par des indicateurs avancés : profondeur de file en événements et en microsecondes, temps d'attente avant décodage, taux de drops NIC, utilisation CPU par cœur, stall de GC ou d'allocation, offset PTP, débit de messages comparé au débit nominal, et nombre de symboles actifs. Un p99 stable mais une file qui croît monotone annonce une dégradation imminente.

Définissez aussi la **politique de disponibilité des données** : un carnet incomplet ne doit pas produire de décision, même si le processus est techniquement vivant. Un SLI de « ticks traités » sans contrôle de fraîcheur et d'intégrité peut rester vert alors que les stratégies tradent sur un carnet faux. Liez le SLO de latence à un SLO de correction : une latence faible sur des données erronées n'a aucune valeur.

### Capacité, saturation et loi de Little

La latence d'un système en file d'attente se dégrade non linéairement à mesure que l'utilisation approche 1. La **loi de Little** `L = λ × W` relie le nombre moyen d'éléments dans le système `L`, le débit `λ` et le temps de séjour moyen `W`. Si une passerelle traite 20 000 messages/s et que la latence moyenne tolérée est 200 µs, le nombre moyen de messages en vol est `20 000 × 0,0002 = 4`. Une file de 10 000 messages avec un débit de 20 000/s implique 500 ms d'attente, incompatible avec un SLO de 100 µs. Dimensionnez les files en fonction de la latence maximale acceptable, pas seulement de la mémoire disponible.

Un test de capacité par paliers (par exemple 25 %, 50 %, 75 %, 100 %, 125 %, 150 % de la charge cible) révèle le **genou** où la latence décolle. Au-delà, choisissez explicitement la politique : backpressure (ralentir la source), drop (jeter les mises à jour et marquer le carnet incomplet), conflation (agréger), ou dégradation du périmètre (moins de symboles). Une file non bornée transforme une surcharge en latence inacceptable et en risque de mémoire ; une file trop courte transforme la surcharge en pertes, ce qui peut être préférable si le carnet est marqué invalide. Documentez le seuil de déclenchement et le mécanisme de retour à la normale.

```python
from __future__ import annotations


def little_in_flight(rate_per_s: float, latency_us: float) -> float:
    return rate_per_s * latency_us / 1_000_000


def headroom(rate_per_s: float, capacity_per_s: float) -> float:
    return (capacity_per_s - rate_per_s) / capacity_per_s


rate = 20_000
capacity = 35_000
latency_us = 200
print(f"in_flight={little_in_flight(rate, latency_us):.2f}")
print(f"headroom={headroom(rate, capacity):.1%}")
print(f"max_backlog_events={rate * 0.0001:.1f} pour 100us")
```

La marge (« headroom ») cible usuellement au moins 30 à 50 % au-dessus du pic prévu, en tenant compte des rafales, des redémarrages et de la perte d'un nœud. La capacité doit être mesurée avec la même topologie, les mêmes règles de risque et la même distribution de messages que la production ; un débit synthétique de messages identiques surestime souvent la capacité réelle.

## 6.2 TP 6 — Latence tick-to-trade

**Objectif** : calculer les latences par étage et les percentiles à partir d'événements synthétiques.

```python
from __future__ import annotations

import math


events = [
    {"arrival": 1_000, "decoded": 1_012, "book": 1_025, "decision": 1_040, "sent": 1_058, "ack": 1_300},
    {"arrival": 2_000, "decoded": 2_015, "book": 2_030, "decision": 2_045, "sent": 2_065, "ack": 2_300},
    {"arrival": 3_000, "decoded": 3_010, "book": 3_028, "decision": 3_048, "sent": 3_062, "ack": 3_300},
    {"arrival": 4_000, "decoded": 4_030, "book": 4_060, "decision": 4_090, "sent": 4_120, "ack": 4_500},
    {"arrival": 5_000, "decoded": 5_015, "book": 5_030, "decision": 5_050, "sent": 5_070, "ack": 5_500},
]


def percentile(values: list[int], q: float) -> int:
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]


tick_to_trade = [event["sent"] - event["arrival"] for event in events]
tick_to_ack = [event["ack"] - event["arrival"] for event in events]
ingest = [event["decoded"] - event["arrival"] for event in events]
for i, event in enumerate(events, 1):
    print(
        f"E{i}: ingestion={event['decoded'] - event['arrival']} "
        f"carnet={event['book'] - event['decoded']} "
        f"decision={event['decision'] - event['book']} "
        f"sortie={event['sent'] - event['decision']} "
        f"tick_to_trade={event['sent'] - event['arrival']}"
    )
print(
    f"ingestion_p50={percentile(ingest, 50)} "
    f"tick_to_trade_p50={percentile(tick_to_trade, 50)} "
    f"tick_to_trade_p99={percentile(tick_to_trade, 99)} "
    f"tick_to_ack_p99={percentile(tick_to_ack, 99)}"
)
```

**Travail demandé** :

1. Pourquoi le p99 du tick-to-trade et le p99 du tick-to-ack ne s'additionnent-ils pas ? Comment présenter les deux ?
2. Ajoutez un timestamp de venue et un timestamp matériel de réception. Comment calculez-vous la latence d'ingestion sans mélanger les horloges ?
3. Le p99 augmente pendant les pics de volatilité. Quelles métriques corréler : débit, profondeur de file, drops, CPU, offset PTP ?
4. Un benchmark en charge fermée affiche un p99 de 80 µs. Pourquoi est-il peut-être faux ? Comment le corriger ?
5. Proposez un SLO de latence et deux alertes qui détectent une dégradation avant le dépassement.

**Résultat attendu** : `E1` tick-to-trade 58 µs, `E2` 65 µs, `E3` 62 µs, `E4` 120 µs, `E5` 70 µs ; `ingestion_p50=15`, `tick_to_trade_p50=65`, `tick_to_trade_p99=120`, `tick_to_ack_p99=500`. Le p99 du tick-to-ack inclut l'attente de l'accusé et ne doit pas être comparé directement au tick-to-trade.

### Extension du TP — horodatage matériel et correction de queue

Pour relier les événements du TP à une mesure réaliste, ajoutez un timestamp matériel `hw` (même domaine que `arrival`) et un timestamp de venue `venue_ts` dans un domaine distinct avec un offset connu. Calculez `rx_to_hw = arrival - hw` comme latence locale d'ingestion (du timestamp matériel à la réception logicielle), et `venue_to_hw = hw - venue_ts - offset` uniquement si l'offset est borné. Ajoutez ensuite des événements planifiés `scheduled` pour corriger le coordinated omission : la latence corrigée est `sent - scheduled`, pas `sent - arrival` quand `arrival` a été retardé par la file.

```python
from __future__ import annotations

import math


def percentile(values: list[int], q: float) -> int:
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]


events = [
    {"scheduled": 0, "arrival": 8, "decoded": 20, "book": 33, "decision": 48, "sent": 66, "hw": 4, "venue_ts": -200, "offset": 0},
    {"scheduled": 1_000, "arrival": 1_012, "decoded": 1_027, "book": 1_042, "decision": 1_057, "sent": 1_077, "hw": 1_008, "venue_ts": 800, "offset": 0},
    {"scheduled": 2_000, "arrival": 2_060, "decoded": 2_090, "book": 2_120, "decision": 2_150, "sent": 2_180, "hw": 2_010, "venue_ts": 1_800, "offset": 0},
    {"scheduled": 3_000, "arrival": 3_010, "decoded": 3_025, "book": 3_040, "decision": 3_055, "sent": 3_075, "hw": 3_006, "venue_ts": 2_800, "offset": 0},
    {"scheduled": 4_000, "arrival": 4_020, "decoded": 4_035, "book": 4_050, "decision": 4_070, "sent": 4_090, "hw": 4_016, "venue_ts": 3_800, "offset": 0},
]
corrected = [e["sent"] - e["scheduled"] for e in events]
local_ingest = [e["arrival"] - e["hw"] for e in events]
venue_to_hw = [e["hw"] - e["venue_ts"] - e["offset"] for e in events]
for i, e in enumerate(events, 1):
    print(f"E{i}: local_ingest={e['arrival'] - e['hw']} venue_to_hw={e['hw'] - e['venue_ts'] - e['offset']} corrige={e['sent'] - e['scheduled']}")
print(
    f"local_ingest_p50={percentile(local_ingest, 50)} "
    f"corrige_p50={percentile(corrected, 50)} "
    f"corrige_p99={percentile(corrected, 99)} "
    f"venue_to_hw_p99={percentile(venue_to_hw, 99)}"
)
```

Le point important n'est pas la valeur exacte de ce jeu synthétique, mais la séparation des domaines : `venue_to_hw` n'est valide que si `offset` est lui-même borné et mesuré. Si l'offset est inconnu, ne l'affichez pas comme une latence ; affichez `local_ingest` et le RTT mesuré par sonde. Pour un TP plus complet, ajoutez un champ `offset_uncertainty_us` et rejetez les échantillons dont l'incertitude dépasse 20 % du SLO.

### Pièges de benchmark

| Piège | Effet | Correction |
|---|---|---|
| Charge fermée | sous-estime la queue et masque l'accumulation | charge ouverte, temps planifié |
| Moyenne de percentiles | lisse les mauvais hôtes | fusion d'histogrammes, pire hôte suivi |
| Échantillon trop petit | p99 = maximum du bruit | indiquer `n`, augmenter la durée, CI |
| Warm-up inclus | fausse le p99 vers le haut | fenêtre de warm-up séparée |
| Outil instrumenté | ajoute de la latence et de la gigue | timestamp matériel, échantillonnage |
| Taille de message fixe | ignore les rafales et gros messages | distribution réaliste, bursts |
| CPU partagé | bruit des voisins et préemptions | isolation, affinité, noyau dédié |
| Turbo/C-states | latence dépendante de la fréquence | gouverneur fixe, tests reproductibles |
| Batching | bon débit, mauvaise latence unitaire | mesurer p99 par événement et débit |
| Comparaison de versions | conditions différentes | même matériel, même charge, même graine |
| Horloge non bornée | latences négatives ou gonflées | PTP, borne d'offset, exclusion |
| Queue non mesurée | latence applicative flatteuse | file d'entrée, temps d'attente, drops |

Un benchmark doit aussi mesurer le **coût de l'outil** : exécutez une campagne avec instrumentation complète et une campagne avec échantillonnage réduit ; l'écart indique la perturbation. Pour les tests réseau, méfiez-vous des offloads, de la segmentation, de la coalescence d'interruptions et de la virtualisation : le timestamp applicatif peut précéder ou suivre la réception réelle selon la pile. Le timestamp matériel du NIC ou d'une sonde externe est la référence pour les segments réseau.

### Incident type — dégradation de latence en pic de volatilité

À 09:31:12, le p99 passe de 80 µs à 1,2 ms : débit ×2,5, file de 5 à 4 000 événements, un cœur à 99 %, drops NIC et offset PTP à 4 µs. Les ordres restent valides mais arrivent après le mouvement. Réponse : constat burn-rate, contrôle horloge/fraîcheur, identification du cœur saturé (décodage et allocations), mode dégradé borné (conflation ou réduction du périmètre), vérification du carnet et des gaps, alerte risk, puis collecte des histogrammes et post-mortem. Causes probables : rafale CPU, allocations, file non bornée, batching aval, perte multicast. Mitigation réversible et corrections structurelles : budget CPU par étage, structures sans allocation, files bornées avec politique de drop, alertes sur file et débit, tests de rafales et replay au runbook.

### Lecture pas à pas du TP 6 et des percentiles

| Étape / calcul | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Décomposition d'un événement | Soustrait le timestamp de tick de chaque étape (ingestion, décision, envoi) | `E1=58 µs`, `E2=65 µs`, `E3=62 µs`, `E4=120 µs`, `E5=70 µs` | Soustraire deux horloges de domaines différents produit une latence négative |
| Ingestion | Mesure le temps entre réception NIC et disponibilité dans l'application | `ingestion_p50=15 µs` | Inclure ou exclure la file applicative sans le dire |
| Tick-to-trade | Additionne décision, risk et sérialisation jusqu'à l'envoi | `tick_to_trade_p50=65 µs`, `p99=120 µs` | Prendre la moyenne ou comparer des fenêtres de trafic différentes |
| Tick-to-ack | Ajoute l'aller-retour venue et l'attente de l'accusé | `tick_to_ack_p99=500 µs` | Le comparer directement au tick-to-trade : il contient un autre chemin |
| Percentiles | Trie les durées et calcule p50/p99 | Le p99 de E4 (`120 µs`) domine le p50 | Un percentile ne s'additionne pas entre étages ni entre machines |
| Correction de queue | Ajoute l'attente entre réception et début de traitement | Latence corrigée supérieure à la latence de service | Oublier le coordinated omission dans un générateur fermé |
| Horodatage matériel / warm-up | Vérifie le point de capture et la stabilité des premiers événements | Mesure reproductible après montée en charge | Mesurer le JIT, les caches froids ou une connexion en cours d'établissement |
| Incident type | Compare le p99 d'avant et pendant un pic de volatilité | Dégradation corrélée au débit, aux files et au CPU | Conclure à un problème réseau sans vérifier la queue applicative |

Dans le TP 6, présentez toujours les latences sous forme de distribution par flux et par régime de marché. Un `tick_to_ack_p99` de 500 µs n'est pas une anomalie du tick-to-trade : il mesure une autre grandeur. Si une latence devient négative, cherchez d'abord l'offset d'horloge, puis l'ordre des timestamps.

### Dépannage

- **Latences négatives** : timestamps de domaines différents ou événements enregistrés dans le désordre.
- **p99 instable** : échantillon trop petit, fenêtre trop courte, charge non contrôlée ou coordinated omission.
- **Mesure qui perturbe** : logs synchrones, captures complètes, instrumentation lourde sur le chemin critique.

## 6.3 Quiz

1. Quelle différence entre tick-to-trade, tick-to-ack et round-trip ?
2. Pourquoi les horloges doivent-elles être synchronisées ?
3. Qu'est-ce que le coordinated omission ?
4. Pourquoi le warm-up doit-il être mesuré séparément ?
5. Quels SLI accompagner votre SLO de latence ?

> **À retenir**
> La latence est une **distribution par étage** mesurée avec des horloges cohérentes. Séparez tick-to-trade, tick-to-ack et round-trip, incluez les files, évitez le biais de charge fermée et liez les SLO à la charge et à la fraîcheur.
