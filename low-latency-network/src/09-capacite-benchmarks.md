# Module 9 — Capacité, benchmarks et validation

> **Objectifs**
>
> - Concevoir un benchmark représentatif : charge ouverte, warmup, durée, percentiles, erreurs et ressources.
> - Éviter les pièges classiques : coordinated omission, système fermé, mesure locale, trafic irréaliste.
> - Déterminer une capacité sûre et un point de rupture, puis définir des seuils d'alerte.
> - Réaliser le TP 6 : modéliser la latence de queue selon la charge et choisir une capacité cible.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 8 · **TP associé** : TP 6.

## 9.0 Comprendre les concepts

Un benchmark de latence répond à une question précise : « à quelle charge, avec quel trafic, sur quelle topologie, quel p99 et quel taux d'erreur ? ». Sans ces paramètres, un chiffre est un slogan. La **charge ouverte** envoie des requêtes à un rythme indépendant du temps de réponse ; la **charge fermée** attend la réponse avant d'envoyer la suivante. La charge fermée sous-estime la latence quand le système ralentit, car elle réduit naturellement le débit. Utilisez une charge ouverte pour mesurer la latence sous débit imposé.

Le **coordinated omission** est le biais qui consiste à ne pas mesurer les requêtes qui auraient dû être envoyées pendant une pause. Si le générateur attend, il rate les pires latences. Corrigez avec des timestamps d'émission planifiés et un histogramme qui inclut l'attente. Les benchmarks doivent aussi inclure le **warmup** (JIT, caches, connexions), une **durée suffisante** (minutes à heures), des **périodes de repos**, et une mesure des ressources (CPU, mémoire, réseau, drops).

La **capacité sûre** est la charge maximale qui respecte le budget de latence et le taux d'erreur avec une marge. Le **point de rupture** est la charge où la queue explose ou les erreurs deviennent inacceptables. Entre les deux, il y a une zone de risque. Définissez des seuils d'alerte sur le p99, le taux d'erreur, la profondeur de file et les drops, et testez le comportement en **saturation** : le système doit échouer proprement, pas s'effondrer silencieusement.

Un benchmark doit être **reproductible** : version du code, du kernel, du firmware, de la NIC, de la configuration, du générateur, de la topologie et de la charge. Conservez les résultats et comparez à configuration égale. Un gain de 5 µs peut être du bruit si la variance run-to-run est de 20 µs. Utilisez plusieurs runs, des intervalles de confiance et des histogrammes, pas seulement une moyenne.

## 9.1 Modèle de queue et capacité

Pour une file M/M/1 de taux d'arrivée `λ` et de taux de service `μ`, l'utilisation est `ρ = λ/μ`. Le temps d'attente moyen est `W = ρ / (μ - λ)`, et le quantile de temps d'attente peut être estimé par `t_q = ln(1/(1-q) / ρ) / (μ - λ)` lorsque `ρ < 1`. Ces formules sont simplificatrices mais montrent l'essentiel : quand `ρ` approche 1, la queue croît fortement et le p99 devient très sensible à la charge. Un système à 95 % d'utilisation n'a presque plus de marge pour les rafales.

En pratique, mesurez la distribution complète, pas seulement le modèle. Le trafic de marché est bursty, les services ne sont pas exponentiels et les files sont finies. Le modèle sert à **raisonner** et à choisir des ordres de grandeur ; le benchmark sert à **décider**.

## 9.2 TP 6 — Capacité et latence de queue

**Objectif** : calculer le p99 d'attente pour plusieurs taux de charge et identifier la charge qui respecte un budget.

```python
from __future__ import annotations

import math


service_us = 6.0
budget_p99_us = 250.0
mu = 1_000_000 / service_us
for rho in [0.50, 0.70, 0.80, 0.90, 0.95]:
    lam = rho * mu
    wait_p99_us = math.log(100 * rho) / (mu - lam) * 1_000_000
    status = "OK" if wait_p99_us <= budget_p99_us else "DEPASSEMENT"
    print(
        f"rho={rho:.2f} lambda_pps={lam:,.0f} "
        f"attente_p99_us={wait_p99_us:.1f} statut={status}"
    )
```

**Travail demandé** :

1. Pourquoi le p99 d'attente augmente-t-il fortement entre 0,80 et 0,95 ? Que signifie « garder de la marge » en capacité ?
2. Le budget est 250 µs. Quelle charge maximale retenez-vous, et quelle marge appliquez-vous pour les rafales ?
3. Ajoutez une file finie et un taux de drop. Comment le résultat change-t-il quand la file est pleine ?
4. Pourquoi un benchmark en charge fermée peut-il afficher un p99 flatteur ? Comment le corriger ?
5. Proposez un plan de test de saturation : étapes, métriques, critères d'arrêt et rollback.

**Résultat attendu** : `rho=0.50 ... attente_p99_us=46.9 statut=OK`, `rho=0.70 ... 85.0 OK`, `rho=0.80 ... 131.5 OK`, `rho=0.90 ... 270.0 DEPASSEMENT`, `rho=0.95 ... 546.5 DEPASSEMENT`. Retenez la tendance et la nécessité d'une marge. Le modèle M/M/1 est une approximation : validez avec votre trafic réel.

### Dépannage

- **Résultats instables** : warmup insuffisant, charge non contrôlée, bruit système, voisinage, ou durée trop courte.
- **Latence locale bonne, latence externe mauvaise** : le générateur ou la mesure ne représentent pas le chemin réel.
- **Débit qui s'effondre en saturation** : files non bornées, retransmissions, thrashing, ou absence de backpressure.

## 9.3 Quiz

1. Quelle différence entre charge ouverte et charge fermée ?
2. Qu'est-ce que le coordinated omission ?
3. Pourquoi une capacité sûre doit-elle inclure une marge ?
4. Quels paramètres doivent être versionnés pour un benchmark reproductible ?
5. Que doit faire un système en saturation pour « échouer proprement » ?

> **À retenir**
> Un benchmark est une **expérience contrôlée**, pas une capture de chiffres. Mesurez en charge ouverte, incluez les queues, versionnez la configuration et choisissez une capacité avec marge et un comportement de saturation testé.
