# Module 3 — Détection d'anomalies et alerting intelligent

> **Objectifs**
>
> - Choisir entre seuil déterministe, score statistique, détection multivariée et apprentissage selon le problème.
> - Construire une baseline robuste et gérer saisonnalité, tendance, trous et valeurs extrêmes.
> - Évaluer un détecteur avec précision, rappel, délai de détection, taux d'alertes et coût, pas avec une impression visuelle.
> - Réduire la fatigue d'alerte : multi-fenêtres, hystérésis, regroupement, déduplication, gravité et retour utilisateur.
> - Comprendre les limites de l'anomalie statistique : corrélation n'est pas causalité, dérive et faux positifs coûtent.

**Durée** : 4 h · **Prérequis** : modules 1 et 2 · **TP associé** : TP 2.

## 3.0 Comprendre les concepts

Une **anomalie** n'est pas définie par un algorithme : c'est un écart par rapport à un comportement attendu qui a une conséquence pour un utilisateur ou pour le système. Une valeur extrême peut être normale (un pic de trafic planifié), et une valeur ordinaire peut être dangereuse (une latence stable mais trop élevée). Avant de choisir une méthode, il faut définir la **baseline**, la saisonnalité, la fenêtre d'observation et le coût d'une fausse alerte versus d'une alerte manquée.

Les méthodes statistiques robustes (médiane, **MAD**, z-score, quantiles, lissage exponentiel, CUSUM, changepoint) sont souvent suffisantes et faciles à expliquer. Un modèle plus complexe (isolation forest, autoencodeur, clustering) n'est utile que s'il apporte un gain mesurable sur des données réelles et reste interprétable par l'équipe qui doit réagir. On évalue un détecteur avec **précision** (part des alertes vraies), **rappel** (part des incidents détectés), le délai de détection, le taux de faux positifs par jour et le coût opérationnel, pas avec une accuracy globale.

Enfin, l'alerte est un produit : elle doit être actionnable, avoir un propriétaire, un seuil justifié, un contexte et un runbook. Trop d'alertes créent de la fatigue et poussent à ignorer les vraies. Le module montre comment transformer une détection en alerte fiable : évaluer hors ligne, backtester sur l'historique, déployer progressivement, mesurer le taux de faux positifs et réviser les seuils avec les données d'incident.

## 3.1 Définir l'anomalie avant de choisir l'algorithme

Une **anomalie** est un écart par rapport à un comportement attendu qui justifie une action ou une investigation. Elle est donc **contextuelle** : un pic de trafic à 15 h peut être normal, le même pic à 3 h peut être une attaque ; une latence de 200 ms peut être normale pour une recherche, anormale pour un cache local. Précisez :

- **l'unité** : point de métrique, fenêtre de 5 min, requête, service, incident ;
- **le contexte** : heure/jour, version déployée, saison, charge, tenant, route ;
- **le type** : pic ponctuel (*point anomaly*), anomalie contextuelle (même valeur mais mauvais moment), anomalie collective (séquence anormale), dérive lente (*concept drift*), rupture de niveau (*change point*) ;
- **l'action attendue** : alerte P1, ticket, simple marqueur sur un graphique, aucune action automatique.

Un seuil fixe est la baseline à battre : `latence_p99 > 500 ms pendant 5 min`, `taux_erreur > 1 %`, `espace_disque < 10 %`. Pour des phénomènes saisonniers ou multi-dimensionnels, un seuil unique génère soit des faux positifs le week-end, soit des faux négatifs en charge. Mais un détecteur sophistiqué qui ne bat pas la règle sur un jeu historique n'est pas justifié.

## 3.2 Méthodes statistiques robustes

**Z-score classique** : `z = (x - moyenne) / écart-type`. Il est simple mais très sensible aux valeurs extrêmes et à la saisonnalité : un pic augmente la moyenne et l'écart-type, masquant les anomalies suivantes. Sur une série journalière, la moyenne globale est inutile : à 3 h et 15 h, le comportement normal diffère.

**Z-score robuste** : utilise médiane et MAD (`MAD = median(|x - median(x)|)`), avec `z_robuste = 0,6745 × (x - médiane) / MAD`. Le facteur 0,6745 rend le MAD comparable à l'écart-type pour une loi normale. Le score robuste résiste aux outliers ; prévoyez un plancher (`MAD = 0` pour une série constante) et une fenêtre d'apprentissage glissante. Le **score IQR** (`Q3 - Q1`, seuils `Q1 - 1,5×IQR` / `Q3 + 1,5×IQR`) est une alternative simple, surtout pour des distributions asymétriques.

**Lissage exponentiel (EWMA)** : `m_t = α·x_t + (1-α)·m_{t-1}`, avec une variance lissée pour obtenir un score. Il s'adapte progressivement aux changements et détecte les pics ; il faut choisir `α` (petit = stable, grand = réactif) et une période d'amorçage. Un pic isolé peut créer une réaction en cloche après l'anomalie (faux positifs) : utilisez une hystérésis ou une fenêtre de confirmation.

**Saisonnalité** : comparez `x_t` à la même période d'un cycle précédent (`x_{t-24h}`, `x_{t-7j}`) ou retirez une tendance saisonnière (moyenne mobile, STL, régression). Pour une métrique de trafic avec des cycles hebdomadaires, une **baseline saisonnière naïve** est robuste et explicable : `résidu_t = x_t - x_{t-7j}`. Les résidus alimentent un z-score robuste ou un seuil. Attention aux jours fériés, aux déploiements et aux cycles irréguliers.

**Détection multivariée et changements** : la **forêt d'isolement** (*isolation forest*), les auto-encodeurs ou les modèles de densité détectent des combinaisons inhabituelles (CPU normal, latence élevée, débit réduit). Ils demandent des données normalisées, un entraînement propre et une explication des features contributrices. **CUSUM** et les méthodes de *change point* détectent une rupture de niveau (déploiement, fuite mémoire, changement de configuration) que les détecteurs point par point manquent. Ne déployez un modèle complexe que si les features, les coûts et le cycle de réentraînement sont maîtrisés.

## 3.3 Évaluer et exploiter un détecteur

Sans étiquettes, on ne peut pas calculer la précision ; on peut mesurer la stabilité, le taux d'alertes, la distribution des scores et faire une revue humaine d'un échantillon. Construisez des étiquettes à partir des incidents, tickets, déploiements et retours d'astreinte, en documentant le **délai d'étiquetage** et les **incidents manqués**. Un jeu historique doit respecter l'ordre temporel : entraînez sur le passé, évaluez sur le futur (**backtesting**), pas de mélange aléatoire.

Métriques utiles :

- **précision** : part des alertes qui correspondent à un événement réel ; **rappel** : part des événements détectés ;
- **délai de détection** : temps entre le début de l'anomalie et la première alerte ;
- **taux d'alertes** par service/jour et **charge d'astreinte** ;
- **coût** : `coût = c_fp × FP + c_fn × FN + c_action × alertes` ; à définir avec les équipes ;
- **stabilité** : variation de la précision selon le jour, le tenant, la version, la charge ;
- **couverture** : services et métriques surveillés, trous de télémétrie, données absentes.

Le **groupement** change l'interprétation : un incident de 30 minutes peut produire 30 alertes point par point. Comptez les **épisodes** (alertes consécutives fusionnées) et évaluez la précision au niveau épisode (alerte pertinente) et la sensibilité au niveau point. Utilisez une fenêtre de confirmation (par exemple 2 points consécutifs), une hystérésis (`seuil_haut` pour ouvrir, `seuil_bas` pour fermer) et un délai de récupération pour éviter le battement.

Pour l'**alerting**, préférez des alertes sur **SLO** (taux de brûlage du budget d'erreur), des règles multi-fenêtres (`5 min` et `1 h`), des regroupements par service et cause probable, et un lien vers un runbook. Toute alerte doit avoir un propriétaire, une sévérité, un canal et une action. L'IA peut classer, corréler, résumer ou proposer une cause, mais elle ne doit pas supprimer ni rétrograder automatiquement une alerte critique sans règle déterministe et journal.

## 3.4 TP 2 — Détecteur d'anomalies sur métriques synthétiques

**Objectif** : comparer une baseline, un z-score global et un détecteur saisonnier robuste sur une série horaire de 18 jours, puis discuter le compromis précision/rappel/charge.

1. Créez `/tmp/anomaly_lab.py` avec le code ci-dessous. Il simule une latence avec cycle journalier, bruit, un pic, une baisse et une rupture de niveau de 30 heures.
2. Exécutez-le. Le script calcule les métriques point par point à partir du jour 6 (après 5 jours d'historique nécessaires à la baseline et 1 jour d'apprentissage du seuil) et produit aussi une évaluation par **épisode**.
3. Modifiez le seuil (`K` de 3 à 20) et l'historique de la baseline (`history=1` pour J-1 seulement, `history=5` pour la médiane de 5 jours). Comparez précision, rappel, nombre d'alertes et épisodes. Utilisez la période `train` pour choisir le seuil et évaluez sur la suite sans le retoucher.
4. Ajoutez une règle d'hystérésis ou de confirmation sur 2 points ; observez l'effet sur les faux positifs et le délai de détection de la rupture.
5. **Question** : que se passe-t-il si l'on calcule le z-score global avec moyenne/écart-type sur toute la série ? Pourquoi cette méthode est-elle mauvaise pour ce signal ?

```python
#!/usr/bin/env python3
import math
import random
from statistics import median

rng = random.Random(7)
N, PERIOD = 24 * 18, 24
series, truth = [], []
for t in range(N):
    base = 100 + 25 * math.sin(2 * math.pi * t / PERIOD)
    value = base + rng.gauss(0, 6)
    anomaly = False
    if t == 200:                       # pic ponctuel
        value += 180
        anomaly = True
    if 300 <= t < 330:                 # rupture de niveau
        value += 70
        anomaly = True
    if t == 400:                       # baisse ponctuelle
        value -= 120
        anomaly = True
    series.append(value)
    truth.append(anomaly)

# Baseline saisonnière robuste : médiane des mêmes heures de J-1 à J-5.
WARMUP = 5 * PERIOD
HISTORY = 5
def baseline(t):
    return median(series[t - PERIOD * k] for k in range(1, HISTORY + 1))

# Seuil robuste appris sur 24 heures propres, avant toute anomalie.
train = range(WARMUP, WARMUP + PERIOD)
residuals = [series[t] - baseline(t) for t in train]
center = median(residuals)
mad = median(abs(r - center) for r in residuals)
sigma = 1.4826 * mad
K = 6.0
alerts, predicted = [], []
for t in range(WARMUP + PERIOD, N):
    r = series[t] - baseline(t)
    score = abs(r - center) / sigma if sigma else 0.0
    hit = score > K
    predicted.append(hit)
    if hit:
        alerts.append((t, round(score, 1)))
actual = truth[WARMUP + PERIOD:]

def scores(y, p):
    tp = sum(a and b for a, b in zip(y, p))
    fp = sum(not a and b for a, b in zip(y, p))
    fn = sum(a and not b for a, b in zip(y, p))
    return {"tp": tp, "fp": fp, "fn": fn,
            "precision": round(tp / (tp + fp), 3) if tp + fp else 0.0,
            "recall": round(tp / (tp + fn), 3) if tp + fn else 0.0}

def episodes(flags):
    out, start = [], None
    for i, f in enumerate(list(flags) + [False]):
        if f and start is None:
            start = i
        elif not f and start is not None:
            out.append((start, i - 1))
            start = None
    return out

pred_ep, true_ep = episodes(predicted), episodes(actual)
hit_ep = sum(any(s <= ts <= e for ts, te in true_ep) for s, e in pred_ep)
print("MAD:", round(mad, 2), "seuil résidu:", round(K * sigma, 1))
print("point:", scores(actual, predicted), "alertes:", len(alerts))
print("épisodes prédits:", len(pred_ep), "épisodes vrais:", len(true_ep),
      "épisodes pertinents:", hit_ep,
      "précision épisode:", round(hit_ep / len(pred_ep), 3) if pred_ep else 0.0)
print("première alerte:", alerts[:3], "...")
```

**Résultat attendu** : avec `HISTORY=5`, `MAD=3.31`, le seuil vaut environ 29,4 ms (soit 6 × sigma) et le score est exprimé en nombre de sigma : `point: tp=32, fp=0, fn=0`, `precision=1.0`, `recall=1.0`, 32 alertes regroupées en 3 épisodes, tous pertinents. Avec `HISTORY=1`, le pic de t=200 revient comme résidu négatif le lendemain (t=224) et la rupture produit des résidus après son retour à la normale : environ 26 FP, 6 FN et 6 épisodes. Avec `K=20`, la rupture de +70 ms (environ 15 sigma) est ratée : seuls le pic et la baisse restent détectés. Avec `K=4`, un faux positif isolé apparaît ; avec `K=3`, il y en a 15. Un z-score global sur toute la série est dominé par le cycle et les anomalies, avec une moyenne et un écart-type gonflés : il rate des anomalies ou alerte sur des heures normales.

**Critères de réussite** : vous savez expliquer pourquoi on apprend le seuil sur une période sans anomalie, pourquoi on évalue par épisode, et pourquoi un détecteur doit être surveillé (taux d'alertes, précision estimée, trous de données, dérive).

## 3.5 Quiz

1. Pourquoi un z-score classique est-il sensible aux valeurs extrêmes et à la saisonnalité ?
2. Quelle différence entre une anomalie ponctuelle, contextuelle et une rupture de niveau ?
3. Pourquoi la précision point par point pénalise-t-elle un incident long, et quelle métrique complémentaire utiliser ?
4. Pourquoi un seuil appris sur tout le jeu de données est-il optimiste ?
5. Pourquoi une alerte doit-elle avoir un propriétaire, une sévérité et un runbook ?

<details>
<summary>Réponses</summary>

1. La moyenne et l'écart-type sont tirés par les valeurs extrêmes (un pic augmente l'écart-type et masque les autres anomalies) et la moyenne globale mélange des comportements différents selon l'heure/le jour.
2. Ponctuelle : un point isolé hors norme. Contextuelle : une valeur anormale pour un contexte donné (heure, charge, route). Rupture : un changement durable du niveau moyen ou de la variance (déploiement, fuite, changement de configuration).
3. Parce qu'un incident de 30 minutes produit des dizaines d'alertes vraies ; la précision point par point peut paraître basse alors que l'incident est bien détecté. On évalue aussi les épisodes (alertes consécutives fusionnées), le délai et la couverture des incidents.
4. Parce que le seuil a vu les anomalies et le futur : il est ajusté pour bien tomber sur les points de test. Il faut apprendre sur une période passée propre, puis évaluer sur une période future (backtesting).
5. Parce qu'une alerte sans propriétaire ni action est du bruit ; la sévérité priorise la réponse et le runbook réduit le temps de diagnostic. Sans ces éléments, l'astreinte finit par ignorer les alertes.

</details>

> **À retenir**
>
> - **Une anomalie est un écart contextuel qui justifie une action** ; commencez par un seuil/SLO et battez-le avec des preuves.
> - **Robuste et saisonnier** : médiane/MAD, résidus par rapport au même cycle, seuil appris sur le passé, évaluation sur le futur.
> - **Évaluez par point et par épisode** : précision, rappel, délai, charge d'alertes et coût ; groupez et documentez chaque alerte.
