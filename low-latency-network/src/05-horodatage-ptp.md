# Module 5 — Horodatage, PTP et synchronisation

> **Objectifs**
>
> - Comprendre les sources de temps (TSC, horloge système, PHC, timestamping NIC) et leurs domaines.
> - Distinguer offset, dérive, jitter et erreur de mesure, et interpréter PTP/NTP correctement.
> - Configurer et vérifier l'horodatage matériel sans casser la mesure.
> - Réaliser le TP 5 : analyser des offsets, calculer une dérive et décider d'une action.

**Durée** : 4 h · **Prérequis** : modules 1 à 4, notions d'horloges · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

Le **temps** d'un système n'est pas unique : le TSC compte des cycles CPU, l'horloge système (`CLOCK_REALTIME`) suit NTP/PTP, la NIC possède une horloge matérielle (PHC), et l'exchange a la sienne. Comparer des timestamps de domaines différents sans conversion produit des latences négatives ou des distributions absurdes. La première question d'une mesure de latence est donc : **quel timestamp, pris où, dans quel domaine, synchronisé comment ?**

Le **timestamping matériel** date un paquet au plus près de la NIC, à la réception ou à l'émission. Il réduit l'incertitude liée au réveil, à l'ordonnanceur et aux copies. Le timestamping logiciel du kernel est plus disponible mais inclut davantage de chemin. `SO_TIMESTAMPING` expose plusieurs modes ; vérifiez le support avec `ethtool -T` et testez la précision réelle. Un timestamp matériel non converti vers l'horloge applicative reste inutilisable pour une latence de bout en bout.

**PTP** (*Precision Time Protocol*, IEEE 1588) synchronise des horloges sur un réseau local avec une précision de l'ordre de la sous-microseconde à la nanoseconde selon le matériel et la configuration. **NTP** est plus simple et convient à la synchronisation générale, mais sa précision est généralement de l'ordre de la milliseconde. PTP dépend de la topologie, des switches transparents, du grandmaster et de la qualité des timestamps ; un switch non compatible peut dégrader la précision.

**Offset** : écart entre l'horloge locale et la référence. **Dérive** (*drift*) : variation de cet écart dans le temps, souvent exprimée en ppm. **Jitter** : variation rapide de l'offset. Une dérive lente peut être corrigée par l'asservissement ; un saut brutal doit alerter. **Leap seconds** et **smearing** compliquent les comparaisons : deux systèmes peuvent être « à l'heure » avec des conventions différentes. Documentez la convention et évitez les comparaisons naïves autour d'un saut.

## 5.1 Mesurer et vérifier

Vérifications de base :

```bash
timedatectl
chronyc tracking
chronyc sources -v
pmc -u -b 0 'GET TIME_STATUS_NP'
ethtool -T eth0
ptp4l -i eth0 -m -s
phc2sys -s eth0 -c CLOCK_REALTIME -m
```

Ne comparez pas des timestamps pris sur des machines non synchronisées. Pour une latence de bout en bout, utilisez une source de temps commune (PTP) ou mesurez des segments séparés avec leurs propres horloges. Pour un flux de market data, distinguez le timestamp exchange, le timestamp NIC à la réception et le timestamp applicatif ; la différence entre les deux derniers est votre latence d'ingestion, pas la latence exchange.

Une bonne pratique est de **journaliser l'offset et la qualité de synchronisation** avec les mesures. Une latence p99 de 50 µs n'a pas la même valeur si l'horloge dérive de 100 µs. Ajoutez des alertes sur l'offset maximal, la perte de grandmaster et la qualité des sources.

## 5.2 TP 5 — Offsets, dérive et décision

**Objectif** : analyser une série d'offsets, calculer la dérive et appliquer un seuil d'alerte.

```python
from __future__ import annotations

import statistics


offsets_us = [12, 9, 7, 4, 2, -1, -3, -6]
elapsed_s = 60
threshold_ppm = 1.0
mean_us = statistics.mean(offsets_us)
max_abs_us = max(abs(value) for value in offsets_us)
delta_us = offsets_us[-1] - offsets_us[0]
drift_ppm = delta_us / elapsed_s
status = "OK" if abs(drift_ppm) <= threshold_ppm and max_abs_us <= 50 else "ALERTE"
print(
    f"n={len(offsets_us)} mean_us={mean_us:.1f} max_abs_us={max_abs_us} "
    f"derive_ppm={drift_ppm:.2f} statut={status}"
)
```

**Travail demandé** :

1. Pourquoi une dérive de quelques ppm peut-elle fausser une mesure de latence sur une heure ? Faites le calcul.
2. Ajoutez un timestamp exchange et un timestamp NIC ; comment calculer la latence d'ingestion sans mélanger les horloges ?
3. Le grandmaster PTP disparaît. Que doivent faire l'application et l'alerting ? Quel comportement par défaut choisissez-vous ?
4. Pourquoi `chronyc tracking` et `pmc` peuvent-ils afficher des informations différentes ? Laquelle utilisez-vous pour une mesure de trading ?
5. Un saut d'offset de 2 ms est observé. Est-ce un problème de dérive ou un saut d'horloge ? Quelles vérifications ?

**Résultat attendu** : `n=8 mean_us=3.0 max_abs_us=12 derive_ppm=-0.30 statut=OK`. Le seuil de 50 µs est un exemple ; adaptez-le à votre budget et à votre matériel.

### Dépannage

- **Latences négatives** : timestamps de domaines différents ou ordre de capture inversé.
- **Offset instable** : congestion du réseau PTP, switch non transparent, source de temps mauvaise, ou charge CPU excessive.
- **Timestamp matériel absent** : pilote/NIC non compatible, ou option non activée dans l'application.

## 5.3 Quiz

1. Quelles sont les différences entre TSC, horloge système et PHC ?
2. Pourquoi le timestamping matériel réduit-il l'incertitude ?
3. Quelle différence entre offset, dérive et jitter ?
4. Pourquoi PTP est-il plus adapté que NTP à la mesure de latence locale ?
5. Que faire si la synchronisation est perdue pendant une session de trading ?

> **À retenir**
> Une mesure de latence n'est fiable que si les **horloges** le sont. Utilisez le timestamping matériel quand c'est possible, surveillez offset et dérive, et documentez la convention de temps avant de comparer des événements.
