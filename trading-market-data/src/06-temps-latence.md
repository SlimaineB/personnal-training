# Module 6 — Temps et latence de bout en bout

> **Objectifs**
>
> - Décomposer une latence tick-to-trade et round-trip avec des timestamps cohérents.
> - Éviter les pièges de mesure : horloges différentes, coordinated omission, warm-up, queue.
> - Définir des SLI/SLO de latence et des alertes utiles pour le trading.
> - Réaliser le TP 6 : calculer les latences par étage et les percentiles.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 5 · **TP associé** : TP 6.

## 6.0 Comprendre les concepts

La **latence tick-to-trade** est le temps entre la réception d'un tick de marché et l'envoi de l'ordre. Elle se décompose en : réception, décodage, mise à jour du carnet, décision, contrôles de risque, sérialisation et envoi. Le **round-trip** ajoute l'aller-retour vers la venue et l'accusé. Le **tick-to-ack** inclut l'attente de l'accusé. Ces métriques ne sont pas interchangeables : un tick-to-trade de 50 µs avec un round-trip de 2 ms ne signifie pas que l'ordre est exécuté en 50 µs.

Les **horloges** doivent être cohérentes. Utilisez PTP/NTP, un timestamp matériel à la réception et un timestamp applicatif au moment de la décision. Si les timestamps viennent de machines différentes, convertissez-les ou mesurez des segments séparés. Un timestamp de venue et un timestamp local ne sont pas dans le même domaine ; leur différence inclut l'offset d'horloge, pas seulement la latence.

La **mesure** doit inclure les files et les attentes. Un générateur qui attend la réponse avant d'envoyer la suivante sous-estime la latence (charge fermée). Le **coordinated omission** se produit quand les événements qui auraient dû être émis pendant une pause ne sont pas comptés. Utilisez des timestamps d'émission planifiés, une charge ouverte et des histogrammes.

Le **warm-up** (caches, JIT, connexions, carnets) doit être séparé de la mesure. Les premiers messages sont souvent plus lents ; les inclure dans le p99 peut être trompeur, mais les ignorer peut masquer un problème de démarrage. Mesurez les deux : démarrage et régime stable. Définissez la fenêtre, le percentile, la charge et la topologie.

## 6.1 Définir les métriques et les SLO

Les **SLO** de latence doivent être liés à une décision métier : par exemple, 99 % des ticks traités en moins de 100 µs à la charge de référence, avec un taux d'erreur et une fraîcheur maximale. Une alerte sur le p99 sans contexte de charge produit du bruit. Ajoutez la profondeur de file, les drops, l'offset d'horloge et le taux de messages.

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
