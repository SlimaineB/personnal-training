# Module 3 : Détection d'anomalies et alerting intelligent

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Détecter une anomalie est facile ; produire une alerte utile l'est beaucoup moins. Ce chapitre part de la définition métier de l'anomalie, présente les méthodes statistiques robustes, puis montre comment régler, évaluer et exploiter un détecteur sans générer de fatigue d'alerte.

## 2. L'intuition

> **À retenir** : définissez l'anomalie par sa conséquence, travaillez sur le résidu contextualisé, préférez médiane, MAD, EWMA et CUSUM, regroupez en épisodes et évaluez en backtest sur précision, rappel, délai et charge d'astreinte.

## 3. La construction mentale

![Carte du chapitre : Module 3 : Détection d'anomalies et alerting intelligent](assets/parcours/03-detection-anomalies-alerting.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **3.1 Une anomalie est un écart qui mérite une action**
- **3.2 Statistiques robustes : médiane, MAD, EWMA et CUSUM**
- **3.3 Du score à l'alerte actionnable**
- **3.4 Évaluer un détecteur sans se mentir**
- **3.5 Complexité : quand un modèle plus riche se justifie**

## 4. Le mécanisme réel

### 3.1 Une anomalie est un écart qui mérite une action

Une **anomalie** n'est pas définie par un algorithme : c'est un écart par rapport à un comportement attendu qui a une conséquence pour un utilisateur ou pour le système. Une valeur extrême peut être parfaitement normale, comme un pic de trafic planifié le lundi matin, et une valeur ordinaire peut être dangereuse, comme une latence stable mais durablement trop élevée. Avant de choisir une méthode, il faut donc définir la **baseline** attendue dans le contexte, la **saisonnalité** (motifs horaires, quotidiens, hebdomadaires), la fenêtre d'observation et le coût respectif d'une fausse alerte et d'une alerte manquée.

La démarche la plus lisible consiste à raisonner sur le **résidu**, c'est-à-dire l'écart entre la valeur observée et la valeur attendue compte tenu de l'heure, du jour, de la charge et de la version déployée. Comparer une latence à 3 h du matin avec une moyenne qui mélange les heures de pointe produit des alertes absurdes. De même, un déploiement peut changer le niveau normal d'une métrique sans qu'il y ait panne : l'événement de changement doit entrer dans le calcul du contexte.

Les coûts guident le réglage. Sur un service critique, on accepte parfois plus de faux positifs pour gagner du rappel ; sur un service secondaire bruyant, on exige une confirmation avant de réveiller quelqu'un. Un exemple simple : si un faux positif coûte 10 minutes d'astreinte et qu'un incident manqué coûte une heure de panne pour 1 000 utilisateurs, le seuil doit être plus sensible pour les incidents à fort impact. Ce calcul doit être écrit et révisé avec les données d'astreinte, pas choisi pour faire taire un tableau de bord.

### 3.2 Statistiques robustes : médiane, MAD, EWMA et CUSUM

La **médiane** et le **MAD** (Median Absolute Deviation, écart absolu médian) résistent aux valeurs extrêmes, contrairement à la moyenne et à l'écart-type. Le MAD se calcule comme la médiane des écarts absolus à la médiane. Le **z-score robuste** s'écrit `0,6745 × (x − médiane) / MAD` ; le facteur 0,6745 rend le MAD comparable à un écart-type pour une distribution normale. Exemple : une série de latences a pour médiane 100 ms et pour MAD 2 ms ; une valeur à 112 ms donne un score robuste d'environ 4,05, donc un écart très marqué. Il faut prévoir un plancher lorsque le MAD vaut zéro, cas fréquent d'une métrique plate.

Le **score IQR** (`Q3 − Q1`, seuils `Q1 − 1,5×IQR` et `Q3 + 1,5×IQR`) est une alternative simple, utile pour les distributions asymétriques. Les **quantiles** (p95, p99) décrivent la queue de distribution mais ne détectent pas seuls un changement lent. La **moyenne mobile exponentiellement pondérée** (EWMA) donne plus de poids au passé récent : elle lisse le bruit et détecte les dérives progressives, mais réagit avec retard à un pic brutal. Le **CUSUM** accumule les petits écarts par rapport à une cible et se déclenche quand la somme dépasse un seuil ; il complète bien EWMA pour les paliers durables qu'un seuil ponctuel rate. Les méthodes de **détection de point de rupture** (changepoint) cherchent une date où la moyenne ou la variance change durablement.

| Méthode | Force | Limite | Usage typique |
|---|---|---|---|
| Médiane + MAD | Robuste aux pics | Suppose une baseline stable | Seuil sur résidu |
| IQR | Simple, distributions asymétriques | Peu sensible aux dérives lentes | Contrôle exploratoire |
| EWMA | Lisse le bruit, suit les dérives | Retard sur les pics | Lissage de série |
| CUSUM | Détecte les petits paliers | Nécessite un seuil et une dérive de référence | Changement durable |
| Changepoint | Localise une rupture | Plus coûteux, sensible au bruit | Analyse post-incident |

Un détecteur doit rester compréhensible par l'équipe qui reçoit l'alerte. Une méthode sophistiquée dont personne ne peut expliquer le déclenchement sera ignorée ou désactivée en pleine crise.

### 3.3 Du score à l'alerte actionnable

Un score élevé ne doit pas devenir immédiatement une page. Trois mécanismes simples réduisent le bruit. La **confirmation** exige N points consécutifs au-dessus du seuil, ce qui élimine les pics isolés au prix d'un délai. L'**hystérésis** utilise un seuil haut pour ouvrir l'alerte et un seuil plus bas pour la fermer, évitant le clignotement autour d'une valeur unique. Le **regroupement en épisodes** fusionne les alertes consécutives d'un même détecteur en un seul événement : un incident de 30 minutes à un point par minute produit 30 alertes ponctuelles mais un seul épisode, ce qui mesure la charge réelle d'astreinte.

Une alerte est un produit : elle doit avoir un **propriétaire**, une **sévérité**, un **contexte** lisible (service, instance, valeur observée, baseline, fenêtre) et un **runbook** décrivant quoi vérifier et quoi faire. Sans propriétaire, elle est orpheline ; sans runbook, elle arrache l'ingénieur à son sommeil pour qu'il recommence l'enquête depuis zéro. Les alertes sur une conséquence utilisateur (latence, erreurs, saturation d'une ressource critique) sont plus utiles que les alertes sur une cause interne isolée.

L'**évaluation** distingue deux niveaux. La précision par épisode répond à « avons-nous dérangé quelqu'un pour un vrai problème ? ». La sensibilité par point répond à « avons-nous vu toutes les fenêtres de l'incident ? ». Il faut conserver l'horodatage de la première alerte pour mesurer le délai de détection, même si l'équipe ne reçoit qu'une page groupée. Un tableau de bord qui n'affiche que le nombre d'alertes encourage à masquer les seuils plutôt qu'à améliorer la détection.

### 3.4 Évaluer un détecteur sans se mentir

L'évaluation d'un détecteur suit les règles du machine learning, avec une contrainte temporelle forte. Le **backtesting** consiste à apprendre ou calibrer sur une période passée puis à évaluer chronologiquement sur la période suivante. Un découpage aléatoire triche avec le temps : il place des points du futur dans l'apprentissage et donne des scores irréalistes. Il faut aussi comptabiliser les **épisodes** et non seulement les points, mesurer le **délai** de détection, le **taux de faux positifs par jour** et le temps passé à traiter les alertes.

La **multiplicité** est un piège majeur. Un seuil à trois écarts-types sur une seule série produit environ 0,27 % de fausses alarmes par point ; appliqué à 200 séries pendant une heure à un point par minute, cela fait 12 000 tests et une trentaine de fausses alertes par heure si les séries sont indépendantes. Il faut donc corriger les seuils pour le nombre de séries, regrouper les alertes ou exiger une confirmation. Sur des métriques corrélées, les fausses alertes arrivent en grappes, ce qui aggrave l'effet.

| Indicateur | Question à laquelle il répond | Piège |
|---|---|---|
| Précision (épisode) | Les pages correspondent-elles à un incident ? | Ignorer le volume d'alertes |
| Rappel (point) | Avons-nous vu toutes les fenêtres anormales ? | Se féliciter d'un rappel élevé avec bruit massif |
| Délai de détection | Combien de temps avant la première alerte ? | Seuil trop haut qui arrive après l'impact |
| Faux positifs / jour | Quelle charge pour l'astreinte ? | Ne compter que les incidents |
| Coût opérationnel | Combien coûte la détection ? | Oublier le temps humain |

### 3.5 Complexité : quand un modèle plus riche se justifie

Les modèles non supervisés (**isolation forest**, **autoencodeur**, clustering) peuvent capturer des relations multivariées qu'un seuil unidimensionnel rate. Ils ne se justifient que s'ils apportent un gain mesurable sur des données réelles, s'ils restent interprétables par l'équipe d'astreinte et si leur coût d'exploitation est maîtrisé. Un autoencodeur qui signale une anomalie sans indiquer quelle métrique a dévié oblige l'ingénieur à refaire toute l'enquête ; un seuil robuste sur trois métriques bien choisies est souvent plus rapide à diagnostiquer.

Les pièges classiques sont l'évaluation sur des données de laboratoire trop propres, l'oubli des trous de télémétrie, la fuite d'information par des features calculées après l'événement et le réglage du seuil sur les mêmes incidents que ceux utilisés pour évaluer. Le TP 2 montre qu'un détecteur saisonnier simple, comparé à une baseline naïve, suffit à illustrer précision, rappel et délai. La progression recommandée est toujours la même : baseline robuste, mesure honnête, puis complexité seulement si le gain est démontré.

Le réglage opérationnel ne s'arrête pas au déploiement. Organisez une revue périodique des seuils à partir des incidents et des faux positifs observés : quelles alertes ont été ignorées, lesquelles ont conduit à une action, combien de temps a été perdu ? Pour chaque détecteur, écrivez une fiche avec la métrique suivie, la baseline, la saisonnalité, le seuil, la confirmation, l'hystérésis, le propriétaire et le runbook. Cette fiche évite qu'un réglage soit modifié sans trace et permet de comparer les versions. Un détecteur qui produit beaucoup d'alertes non actionnables détruit la confiance plus vite qu'il ne protège : mieux vaut une alerte rare, précise et accompagnée d'une action qu'un flux continu que l'astreinte finit par filtrer à l'œil.

## 5. L'application

**Objectifs du chapitre**

- Choisir entre seuil déterministe, score statistique, détection multivariée et apprentissage selon le problème.
- Construire une baseline robuste et gérer saisonnalité, tendance, trous et valeurs extrêmes.
- Évaluer un détecteur avec précision, rappel, délai de détection, taux d'alertes et coût, pas avec une impression visuelle.
- Réduire la fatigue d'alerte : multi-fenêtres, hystérésis, regroupement, déduplication, gravité et retour utilisateur.
- Comprendre les limites de l'anomalie statistique : corrélation n'est pas causalité, dérive et faux positifs coûtent.

**Mise en pratique guidée**

- **3.4 TP 2 : Détecteur d'anomalies sur métriques synthétiques** — comparer une baseline, un z-score global et un détecteur saisonnier robuste sur une série horaire de 18 jours, puis discuter le compromis précision/rappel/charge.

## 6. La vérification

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
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Choisir entre seuil déterministe, score statistique, détection multivariée et apprentissage selon le problème.
> - Construire une baseline robuste et gérer saisonnalité, tendance, trous et valeurs extrêmes.
> - Évaluer un détecteur avec précision, rappel, délai de détection, taux d'alertes et coût, pas avec une impression visuelle.
> - Réduire la fatigue d'alerte : multi-fenêtres, hystérésis, regroupement, déduplication, gravité et retour utilisateur.
> - Comprendre les limites de l'anomalie statistique : corrélation n'est pas causalité, dérive et faux positifs coûtent.

**Durée** : 4 h · **Prérequis** : modules 1 et 2 · **TP associé** : TP 2.

## 3.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : module 2 (télémétrie propre, timestamps, labels), notions de médiane, moyenne, écart-type et percentile. Le script du TP utilise `math`, `random` et `statistics` sans bibliothèque externe.

| Terme | Définition | Pourquoi c'est central |
|---|---|---|
| **Anomalie** | Écart par rapport au comportement attendu qui mérite une action | Sans conséquence, un écart n'est pas une alerte |
| **Baseline** | Ce que la métrique devrait valoir dans ce contexte | Dépend de l'heure, du jour, de la charge, de la version |
| **Résidu** | Écart entre la valeur observée et la baseline/prédiction | C'est le résidu qu'on note, pas la valeur brute |
| **Saisonnalité** | Motif répétitif (24 h, 7 j) | Comparer à une valeur brute mélange matin et nuit |
| **MAD** | Médiane des écarts absolus à la médiane | Mesure de dispersion robuste aux pics |
| **Z-score robuste** | `0,6745 × (x - médiane) / MAD` | Exprime l'écart en unités comparables à sigma |
| **EWMA** | Moyenne pondérée où le passé récent domine | Détecte les dérives lentes mais réagit en cloche après un pic |
| **CUSUM / change point** | Détection d'une accumulation d'écarts / d'une rupture de niveau | Adapté aux paliers durables qu'un seuil ponctuel rate |
| **Faux positif / faux négatif** | Alerte inutile / anomalie manquée | Coûts asymétriques qu'il faut chiffrer avant de régler K |
| **Épisode** | Suite d'alertes consécutives fusionnées en un événement | Mesure la charge réelle d'astreinte ; un incident ≠ 30 alertes |
| **Hystérésis** | Seuil haut pour ouvrir, seuil bas pour fermer | Empêche le clignotement autour d'un seuil unique |
| **Confirmation** | Exiger N points consécutifs au-dessus du seuil | Réduit les faux positifs au prix d'un délai |
| **Backtesting** | Entraîner sur le passé, évaluer chronologiquement sur le futur | Un découpage aléatoire triche avec le temps |
| **Multiplicité** | Nombre de points/séries testés | Un seuil à 3 sigma sur un parc produit beaucoup d'alertes |

**Flux complet, de la mesure à l'astreinte** :

```text
Métriques horodatées
   │
   ▼
Contexte : heure/jour, charge, version, déploiement, trou de télémétrie
   │
   ▼
Baseline attendue  ──►  Résidu = observé - attendu
   │
   ▼
Score robuste (MAD/EWMA/CUSUM) + seuil K
   │
   ▼
Confirmation / hystérésis / regroupement en épisodes
   │
   ▼
Alerte actionnable (propriétaire, sévérité, runbook)  ──►  retour d'expérience
   ▲
   └── évaluation : précision, rappel, délai, épisodes, coût, dérive
```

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

### 3.2.1 Seuil statistique, multiplicité et confirmation

Un seuil exprimé en nombre d'écarts-types a un taux de fausse alerte prévisible si les résidus sont approximativement gaussiens. Pour un seuil bilatéral `K = 3`, la queue normale vaut environ 0,27 % par point ; sur 1 000 séries échantillonnées toutes les 5 minutes (288 points par série et par jour), cela représente environ 778 alertes par jour **même sans aucune anomalie**. Les séries réelles sont corrélées et saisonnières, donc ce chiffre n'est pas une prédiction exacte, mais il explique pourquoi « z > 3 » mis à l'échelle d'un parc de métriques sature l'astreinte. Deux leviers changent l'économie : un seuil plus haut (`K = 5` divise la queue par environ 50) et une **confirmation** sur plusieurs points consécutifs, qui élève le taux de fausse alerte à la puissance du nombre de points mais ajoute un délai d'une fenêtre par point supplémentaire.

```python
import math

def two_sided_tail(z):
    return math.erfc(z / math.sqrt(2))

points_per_day = 1000 * 288
p_hit = two_sided_tail(3.0)
print(round(p_hit, 5), round(points_per_day * p_hit, 1),
      round(points_per_day * p_hit * p_hit, 1))
```

**Lecture pas à pas** : `math.erfc(z / sqrt(2))` calcule la probabilité qu'une loi normale centrée réduite dépasse `|z|` en valeur absolue ; pour `z=3`, elle vaut environ `0,0027`. `points_per_day = 1 000 × 288` (1 000 séries évaluées toutes les 5 min) donne environ `777,5` alertes théoriques par jour. Multiplier encore par `p_hit` correspond à l'hypothèse (fausse en général) de deux points indépendants : environ `2,1` alertes par jour. **Interprétation** : ce calcul n'est pas une prédiction, c'est un ordre de grandeur qui montre que le seuil et la multiplicité dominent la charge d'astreinte. **Pièges** : les points consécutifs d'une métrique sont corrélés, donc la vraie probabilité de confirmation est supérieure au produit ; une distribution à queue lourde (latence) a beaucoup plus de dépassements qu'une gaussienne ; un résidu mal centré rend le seuil bilatéral asymétrique dans les faits. **Lien diagnostic** : avant de baisser `K` ou d'ajouter un modèle, mesurez le taux d'alertes par service et la part de confirmations.

Avec confirmation sur 2 points, le calcul naïf ramène 778 alertes à environ 2 par jour, au prix d'un retard possible de 5 minutes. Ce calcul suppose l'indépendance ; l'autocorrélation d'une métrique lente, une saisonnalité mal retirée ou un changement de niveau non modélisé cassent l'hypothèse et produisent des rafales. Un détecteur doit donc publier son taux d'alertes réel par service et par jour, pas seulement son seuil théorique. Pour une métrique qui change lentement, préférez une confirmation temporelle ou un CUSUM ; pour une métrique de trafic très bruitée, une fenêtre longue et un seuil appris sur des résidus saisonniers.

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

### 3.3.1 Fenêtres, délai de détection et arbitrage

Un détecteur se juge aussi sur son **délai de détection** : le temps entre le début réel de l'anomalie et la première alerte utile. Les trois réglages qui le gouvernent sont la fenêtre de calcul, le nombre de points de confirmation et le seuil. Une fenêtre courte suit vite un pic mais amplifie le bruit ; une fenêtre longue stabilise mais dilue une anomalie brève et retarde l'alerte. Une confirmation sur 2 ou 3 points réduit mécaniquement les faux positifs, au prix d'un ou deux intervalles d'attente ; pour une latence mesurée toutes les minutes, cela ajoute 1 à 2 minutes au temps de détection. L'**hystérésis** répond à un autre problème : avec un seuil unique, une métrique qui oscille autour de la valeur déclenche et se résout en boucle. Ouvrez l'alerte au-dessus d'un seuil haut, fermez-la seulement sous un seuil bas, et attendez une période de récupération avant de réarmer.

Le regroupement modifie les métriques : un incident de 30 minutes à un point par minute produit 30 alertes ponctuelles, mais un seul **épisode**. La précision par épisode répond à « avons-nous dérangé quelqu'un pour un vrai problème ? », la sensibilité par point répond à « avons-nous vu toutes les fenêtres de l'incident ? ». Il faut conserver l'horodatage de la première alerte pour mesurer le délai, même si l'équipe ne reçoit qu'une page groupée. Sur un service critique, on accepte parfois plus de faux positifs pour gagner du rappel ; sur un service bruyant, on exige une confirmation ou un burn rate élevé sur deux fenêtres. La décision doit être écrite et révisée avec les données d'astreinte, pas choisie pour faire taire un tableau de bord.

### 3.3.2 Diagnostic : détecteur trop bruyant ou aveugle

Un détecteur qui alerte trop a souvent un problème de données avant un problème de modèle. Vérifiez dans l'ordre l'unité et le fuseau, les valeurs manquantes remplacées par zéro (un exportateur qui tombe crée une chute parfaite puis un retour brutal), une baseline entraînée sur une période déjà anormale, une saisonnalité mal modélisée et un seuil choisi sur les données de test. Regardez aussi la multiplicité : dix séries corrélées peuvent produire dix alertes pour une seule cause ; regroupez par service, déploiement ou zone avant de conclure à dix incidents. Un changement de version ou de configuration déplace la baseline légitime : sans événement de changement, le détecteur attribue la nouvelle normale à une anomalie.

Un détecteur aveugle se diagnostique symétriquement : trous de couverture, métrique supprimée par la cardinalité ou l'échantillonnage, label renommé qui éclate une série en deux, seuil trop haut, moyenne globale qui masque une dérive locale, ou alerte étouffée par une règle de suppression sans trace. Rejouez le détecteur sur des épisodes historiques étiquetés en faisant varier un seul paramètre à la fois et comparez précision, rappel, délai et nombre d'alertes. Si vous ne pouvez pas expliquer une baisse soudaine du nombre d'alertes, considérez-la comme une panne de détection, pas comme une amélioration.

## 3.4 TP 2 : Détecteur d'anomalies sur métriques synthétiques

**Objectif** : comparer une baseline, un z-score global et un détecteur saisonnier robuste sur une série horaire de 18 jours, puis discuter le compromis précision/rappel/charge.

1. Créez `/tmp/anomaly_lab.py` avec le code ci-dessous. Il simule une latence avec cycle journalier, bruit, un pic, une baisse et une rupture de niveau de 30 heures.
2. Exécutez-le. Le script calcule les métriques point par point à partir du jour 6 (après 5 jours d'historique nécessaires à la baseline et 1 jour d'apprentissage du seuil) et produit aussi une évaluation par **épisode**.
3. Modifiez le seuil (`K` de 3 à 20) et l'historique de la baseline (`history=1` pour J-1 seulement, `history=5` pour la médiane de 5 jours). Comparez précision, rappel, nombre d'alertes et épisodes. Utilisez la période `train` pour choisir le seuil et évaluez sur la suite sans le retoucher.
4. Ajoutez une règle d'hystérésis ou de confirmation sur 2 points ; observez l'effet sur les faux positifs et le délai de détection de la rupture.
5. **Question** : que se passe-t-il si l'on calcule le z-score global avec moyenne/écart-type sur toute la série ? Pourquoi cette méthode est-elle mauvaise pour ce signal ?

**Ce que chaque étape cherche à démontrer** : l'étape 1 montre qu'une série réaliste combine saisonnalité, bruit et plusieurs formes d'anomalies (pic, baisse, rupture) qu'un seul seuil traite inégalement. L'étape 2 sépare l'apprentissage de la baseline, le réglage du seuil sur une période propre et l'évaluation chronologique sur la suite : toucher au seuil après avoir vu le futur invaliderait la mesure. L'étape 3 fait varier un seul facteur à la fois et relie `K` au compromis précision/rappel, tandis que `HISTORY` montre l'effet de la mémoire de la baseline. L'étape 4 ajoute la dimension opérationnelle : moins d'alertes et un délai plus long. La question 5 fait toucher du doigt que moyenne et écart-type globaux sont contaminés par le cycle et les anomalies eux-mêmes.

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

**Lecture pas à pas du détecteur** :

1. **Simulation** : `N = 24 × 18 = 432` heures. `base` est une sinusoïde de période 24 h autour de 100 ms (±25 ms), à laquelle s'ajoute un bruit gaussien d'écart-type 6. Un pic est ajouté à `t=200`, une rupture de +70 ms sur 30 heures à `t=300..329`, et une baisse de 120 ms à `t=400`. `truth` marque ces 32 points comme anormaux.
2. **Baseline** : pour chaque heure `t`, on prend la médiane des valeurs à la **même heure** les 1 à 5 jours précédents (`t - 24k`). C'est une baseline saisonnière naïve : elle absorbe le cycle journalier et résiste à un outlier isolé si `HISTORY` ≥ 3. Avec `HISTORY=1`, une anomalie d'hier devient la « normale » d'aujourd'hui et crée un résidu inverse le lendemain.
3. **Apprentissage du seuil** : `WARMUP = 120` heures (5 jours) ; `train` couvre 24 heures propres juste après, de `t=120` à `t=143`, avant la première anomalie à `t=200`. On calcule le résidu par rapport à la baseline, sa médiane `center`, son MAD, puis `sigma = 1,4826 × MAD` (facteur qui aligne MAD sur l'écart-type d'une gaussienne). Le seuil est `K × sigma`, soit environ `6 × 4,9 = 29,4 ms`.
4. **Scoring et évaluation** : à partir de `t=144`, chaque résidu est centré puis divisé par `sigma`. `score > 6` déclenche une alerte. `actual` et `predicted` sont alignés sur la même plage temporelle. `scores()` calcule TP/FP/FN ; `episodes()` fusionne les alertes consécutives en intervalles, et `hit_ep` compte les épisodes prédits qui chevauchent un épisode vrai.
5. **Pourquoi 32 alertes pour 3 événements** : les 30 points de la rupture sont tous détectés individuellement, plus le pic et la baisse : `1 + 30 + 1 = 32`. En regroupant, on obtient 3 épisodes, tous pertinents. **Piège** : un épisode prédit peut chevaucher plusieurs épisodes vrais ou un seul point ; la définition du chevauchement doit être fixée avant de comparer. Un pic manqué suivi d'une alerte sur un point normal crée un épisode faux positif et un faux négatif.
6. **Variations attendues** : avec `HISTORY=1`, l'écho du pic à `t=224` et l'écho de la rupture après `t=330` créent de faux positifs ; avec `K=20`, la rupture (+70 ms ≈ 14 sigma) passe sous le seuil ; avec `K=3`, la queue gaussienne produit des alertes isolées. **Lien diagnostic** : ces variations ne disent pas quel `K` est « vrai », elles montrent qu'un réglage se choisit sur une période d'apprentissage et se valide sur une période de test avec un objectif d'astreinte explicite.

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
<!-- DETAIL:FIN -->
