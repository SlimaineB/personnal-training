# Module 2 : Métriques et PromQL

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> Un compteur se lit avec `rate()`, une jauge avec `delta()`, un histogramme avec `histogram_quantile()` après agrégation des buckets. La cardinalité se maîtrise à la source ; les ratios s'agrègent avant division ; les règles se testent comme du code. Une requête ou une alerte posée sur une plage trop large coûte cher sans rien apporter.

## 3. La construction mentale

![Carte du chapitre : Module 2 : Métriques et PromQL](assets/parcours/02-metriques-promql.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **2.1 Types de métriques et bonnes pratiques d'exposition**
- **2.2 PromQL : sélectionner, agréger, corréler**
- **2.3 Recording rules, alerting rules et tests**
- **2.4 Utiliser PromQL et éviter les pièges**

## 4. Le mécanisme réel

### 2.1 Types de métriques et bonnes pratiques d'exposition

Une **série temporelle** Prometheus est identifiée par un nom de métrique et un ensemble de labels, par exemple `http_requests_total{service="api",method="GET",code="200"}`. Chaque échantillon associe un horodatage à une valeur. Les labels servent à filtrer et agréger ; ils ne doivent jamais contenir de valeur à forte cardinalité comme un identifiant utilisateur, un identifiant de trace, une URL brute ou un message d'erreur, car chaque combinaison distincte crée une série en mémoire et sur disque. La **cardinalité** est le nombre de séries actives ; c'est le principal facteur de coût et de fragilité d'une plateforme.

Quatre types couvrent la majorité des besoins. Un **counter** (compteur) ne fait qu'augmenter, ou repart de zéro au redémarrage : il compte des requêtes, des erreurs, des octets, et se lit avec `rate()` ou `increase()`. Un **gauge** (jauge) monte et descend : température, mémoire utilisée, taille de file, nombre de connexions ; il se lit directement ou avec `delta()` et les fonctions `*_over_time`. Un **histogram** compte les observations dans des intervalles cumulatifs bornés par le label `le`, plus `_sum` et `_count` ; il permet de calculer des quantiles agrégés avec `histogram_quantile()`, au prix d'une série par borne et par combinaison de labels. Un **summary** calcule des quantiles côté client : moins de séries, mais des quantiles non agrégeables entre instances.

Le choix entre histogramme et summary est un compromis entre agrégation, précision et coût. Pour une latence qu'on veut agréger par service et par route, l'histogramme s'impose ; pour un quantile strictement local à une instance, le summary peut suffire. Un histogramme à `N` bornes expose `N + 1` séries de buckets (le `+Inf` inclus) plus `_sum` et `_count`, soit `N + 3` séries par combinaison de labels. Passer de 14 à 7 bornes fait passer 17 séries à 10, soit environ 41 % de séries en moins ; attention, changer les bornes modifie les quantiles calculés pendant la période de transition. Choisissez les bornes autour des seuils du SLO (par exemple 100 ms, 250 ms, 500 ms, 1 s, 2 s, 5 s), gardez le bucket `+Inf` et documentez la convention.

Les bonnes pratiques d'exposition sont simples mais souvent négligées. Une métrique doit avoir un nom stable et un sens unique ; les unités font partie du nom (`_seconds`, `_bytes`, `_total` pour un compteur). Le nombre de labels doit rester borné et leur valeur normalisée : `route="/product/:id"` plutôt que l'URL complète, `status="5xx"` plutôt que chaque code si le détail n'est pas utile. Les métriques dérivées redondantes (`bytes_total`, `KB_total`, `MB_total`) sont inutiles : la conversion se fait à la requête. Enfin, une métrique non lue par un tableau de bord, une alerte ou une analyse de capacité coûte sans créer de valeur ; sa suppression relève de la gouvernance, pas seulement de la performance.

### 2.2 PromQL : sélectionner, agréger, corréler

PromQL est un langage d'interrogation, pas un langage de programmation généraliste. Une requête sélectionne des séries par nom et labels, applique des fonctions temporelles sur des vecteurs de plage, puis des opérations vectorielles (filtres, agrégations, jointures). La distinction entre **vecteur instantané** (une valeur par série à l'instant présent) et **vecteur de plage** (une série d'échantillons sur une durée comme `[5m]`) explique la plupart des erreurs de débutant : `rate(http_requests_total)` échoue car `rate()` exige une plage, et `rate(http_requests_total[5m])` calcule un débit par seconde sur cinq minutes.

Quelques fonctions structurent la pratique. `rate()` et `increase()` transforment un compteur en débit ou en variation totale et gèrent les remises à zéro ; `delta()` s'utilise sur une jauge. Les agrégateurs `sum`, `avg`, `min`, `max`, `count` se combinent avec `by (labels)` ou `without (labels)` pour choisir les dimensions conservées. Les opérateurs de comparaison et les filtres booléens (`>`, `==`, `and`, `unless`, `on`, `ignoring`) permettent de corréler deux vecteurs ; une jointure `on(instance) group_left(team)` échoue silencieusement si le label d'appariement manque d'un côté. Les fonctions `histogram_quantile(0.95, sum by (le) (rate(..._bucket[5m])))` exigent d'agréger d'abord les buckets par `le`, puis de calculer le quantile.

Le **lookback** de 5 minutes par défaut explique un comportement parfois déroutant : une requête instantanée ne lit pas seulement l'échantillon exact à l'instant `t`, elle cherche la dernière valeur dans cette fenêtre. Une cible arrêtée continue donc de répondre quelques minutes avant que sa série ne devienne « stale ». Un échantillon manquant crée un trou, pas un zéro ; une alerte `sum(rate(...)) == 0` ne se déclenche pas si la série a disparu, car elle ne voit rien plutôt qu'un zéro. D'où l'importance des alertes basées sur `absent()` ou sur un volume minimal pour les signaux critiques.

Trois règles de calcul évitent les erreurs classiques. Premièrement, pour un ratio, agrège séparément le numérateur et le dénominateur avant de diviser : `sum(rate(erreurs[5m])) / sum(rate(total[5m]))` n'est pas équivalent à une moyenne des ratios par instance. Deuxièmement, pour un quantile d'histogramme, agrège les buckets par `le` avant `histogram_quantile`, sinon le résultat n'a pas de sens. Troisièmement, adapte la plage à l'intervalle de scrape : une fenêtre de `rate` doit contenir au moins quatre points, sinon un scrape manqué crée des variations artificielles. Dans Grafana, `$__rate_interval` ajuste automatiquement la fenêtre au pas du graphique.

La sélection doit être **précoce et précise**. Filtrer sur des labels indexés (`env="prod"`, `service="api"`) avant d'appliquer les fonctions coûteuses réduit le nombre de séries balayées. Éviter les regex non ancrées comme `path=~".*"` et les plages de trente jours sur des panneaux rafraîchis toutes les cinq secondes. Une requête sur 1 000 séries en `[5m]` avec un scrape de 15 secondes lit environ 20 000 échantillons ; la même requête en `[30d]` en lit 172,8 millions, soit 8 640 fois plus, sans qu'aucune métrique n'ait augmenté. Comprendre ce coût fait partie du métier.

### 2.3 Recording rules, alerting rules et tests

Les **recording rules** pré-calculent une requête et stockent le résultat comme une nouvelle série. Elles déplacent le coût hors des requêtes interactives et permettent à plusieurs panneaux ou alertes de partager le même calcul. Par exemple, une règle `service:http_errors:ratio5m` calcule le ratio d'erreurs par service toutes les 30 secondes ; le tableau de bord lit ensuite une série agrégée au lieu de recalculer le ratio sur toutes les instances. Le prix est une latence d'évaluation (jusqu'à l'intervalle de la règle), une série supplémentaire par label et un risque de cardinalité si le `by (...)` est trop fin. N'enregistrez pas une règle que personne ne lit, et surveillez les évaluations échouées et leur durée.

Les **alerting rules** associent une expression PromQL, une durée `for`, des labels et des annotations. La durée `for` filtre les pics isolés : une alerte qui exige deux minutes de condition vraie laisse passer une erreur transitoire mais retarde la détection d'une vraie panne de deux minutes. Le compromis se règle selon le bruit du signal et la criticité du parcours. Les labels (`severity`, `service`, `team`) servent au routage et au groupement dans Alertmanager ; les annotations (`summary`, `description`, `runbook_url`, `dashboard_url`) donnent à l'humain réveillé le contexte et l'action. Une alerte sans runbook ni critère de résolution est une notification, pas une alerte exploitable.

Les règles doivent être du **code** : versionnées, revues et testées. L'outil `promtool` vérifie la syntaxe des fichiers et permet d'écrire des tests unitaires de règles avec des séries d'entrée et des résultats attendus à des instants donnés. Un test typique vérifie qu'une alerte ne se déclenche pas sur un pic court, qu'elle se déclenche après la durée `for` lorsque le seuil est franchi, et qu'elle se résout quand le signal revient. Testez aussi les cas limites : absence de données, volume très faible, label manquant, division par zéro. Une règle YAML valide n'est pas une règle qui notifie la bonne personne au bon moment.

Quelques pièges reviennent souvent. Utiliser `for: 0` sur un signal bruité provoque des tempêtes. Oublier de convertir les unités (fraction vs pourcentage) décale les seuils d'un facteur 100. Écrire une expression qui scanne trente jours d'historique toutes les minutes sature le moteur pendant un incident. Mettre un identifiant unique dans un label d'alerte empêche le groupement et multiplie les notifications. Enfin, considérer qu'une règle silencieuse est une règle saine : une alerte qui ne s'est jamais déclenchée depuis six mois mérite une revue, car elle est peut-être cassée, ou inutile.

### 2.4 Utiliser PromQL et éviter les pièges

Le TP du module propose de calculer des débits, des ratios et des quantiles d'histogramme sur des données de production synthétiques. L'ordre de travail recommandé est toujours le même : formuler la question en français, identifier la métrique et les labels, choisir la fenêtre, agréger au bon niveau, puis vérifier le résultat sur un cas connu. Par exemple, pour « quel est le taux d'erreur 5xx du service de paiement sur cinq minutes ? », on écrit `sum(rate(http_requests_total{service="pay",code=~"5.."}[5m])) / sum(rate(http_requests_total{service="pay"}[5m]))`. Le dénominateur inclut tous les codes, y compris les 2xx et 3xx, et les timeouts si une métrique dédiée existe.

Un **quantile d'histogramme** se calcule et s'interprète avec prudence. `histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket{service="api"}[5m])))` donne une estimation du 95e centile, interpolée à l'intérieur du bucket concerné. Le résultat est approximatif : des buckets trop larges lissent la distribution, et des buckets mal choisis autour du SLO rendent la mesure inutile. Vérifiez que le dénominateur (`_count`) est cohérent et que le volume est suffisant ; un p95 calculé sur cinq requêtes n'a pas de valeur statistique. Comparez aussi la moyenne et le p50 : sur 1 000 requêtes dont 950 à 100 ms et 50 à 3 s, la moyenne vaut 245 ms, le p50 vaut 100 ms et le p95 vaut 3 s. Un p50 rassurant peut masquer une queue lente.

Le dépannage PromQL suit une démarche simple. Si une requête ne renvoie rien, vérifiez le nom de la métrique, les labels et la plage : un label mal orthographié ou une série expirée donne un résultat vide. Si les valeurs semblent trop basses, vérifiez l'unité et la fenêtre. Si le résultat contient trop de séries, ajoutez une agrégation et réduisez les labels. Si le moteur ralentit, raccourcissez la plage, filtrez plus tôt, évitez les regex larges et pré-calculez avec une recording rule. Enfin, n'oubliez pas que la qualité d'un tableau de bord dépend de la qualité des métriques exposées : PromQL ne peut pas inventer un label qui n'existe pas.

## 5. L'application

**Objectifs du chapitre**

- Choisir le bon type de métrique (counter, gauge, histogram, summary) et nommer correctement une métrique.
- Maîtriser les sélecteurs, les fenêtres, `rate`, `increase`, les agrégations et les jointures PromQL.
- Calculer des quantiles avec `histogram_quantile` et expliquer les limites d'un histogramme.
- Écrire des recording rules et des alerting rules testables avec `promtool`.
- Réaliser le TP 2 : calculer un taux d'erreur, un p95 et un burn rate à partir de séries synthétiques.

**Mise en pratique guidée**

- **2.4 TP 2 : Requêtes PromQL et quantiles d'histogramme** — écrire les requêtes PromQL d'un service et vérifier le calcul d'un p95 à partir de buckets cumulatifs.

## 6. La vérification

1. Pourquoi `rate()` est-il préférable à `delta()` pour un counter ?
2. Quelle est la différence de coût et d'agrégation entre histogram et summary ?
3. Pourquoi une moyenne de ratios par instance peut-elle être trompeuse ?
4. À quoi sert `for` dans une règle d'alerte, et quel est son inconvénient ?
5. Comment tester une règle d'alerte Prometheus avant de la déployer ?

> **À retenir**
> PromQL récompense la **cohérence des labels** et la **maîtrise des fenêtres**. Une bonne métrique est peu cardinale, correctement typée et mesurée au bon endroit ; une bonne alerte est une requête lisible, testée, associée à un seuil justifié et à une action.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Choisir le bon type de métrique (counter, gauge, histogram, summary) et nommer correctement une métrique.
> - Maîtriser les sélecteurs, les fenêtres, `rate`, `increase`, les agrégations et les jointures PromQL.
> - Calculer des quantiles avec `histogram_quantile` et expliquer les limites d'un histogramme.
> - Écrire des recording rules et des alerting rules testables avec `promtool`.
> - Réaliser le TP 2 : calculer un taux d'erreur, un p95 et un burn rate à partir de séries synthétiques.

**Durée** : 4 h · **Prérequis** : module 1, HTTP, notions de séries temporelles · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : module 1, savoir lire une expression mathématique simple (ratio, somme) et un format clé-valeur. Aucune expérience de PromQL n'est nécessaire.

| Terme | Définition | Point d'attention |
|---|---|---|
| **Série temporelle** | Nom de métrique + labels + suite de couples (temps, valeur) | Chaque combinaison de labels est une série distincte |
| **Échantillon** | Une valeur à un instant donné | Un échantillon manquant crée un trou, pas un zéro |
| **Label** | Dimension d'indexation (`service`, `status`, `route`) | Doit être borné et stable ; jamais d'identifiant unique |
| **Cardinalité** | Nombre de séries actives | Produit des valeurs possibles des labels ; moteur du coût |
| **Counter** | Compteur qui ne fait qu'augmenter, remis à zéro au redémarrage | Se lit avec `rate()` / `increase()`, pas avec `delta()` |
| **Gauge** | Valeur instantanée qui monte et descend | Se lit directement ou avec `delta()` / `*_over_time` |
| **Histogram** | Compteurs cumulatifs par borne `le` + `_sum` + `_count` | Quantiles approximatifs, coût d'une série par bucket |
| **Summary** | Quantiles calculés par le client | Quantiles non agrégeables entre instances |
| **Vecteur instantané / de plage** | Valeur à `t` / série d'échantillons sur `[5m]` | `rate()` exige un vecteur de plage |
| **Lookback** | Fenêtre pendant laquelle Prometheus réutilise le dernier échantillon (5 min par défaut) | Explique les valeurs « encore présentes » après arrêt |
| **Staleness** | Marqueur indiquant qu'une série a disparu | Évite de prolonger indéfiniment une série arrêtée |
| **Recording rule** | Requête pré-calculée et stockée comme nouvelle métrique | Ajoute latence et cardinalité |
| **Alerting rule** | Expression PromQL + durée `for` + labels/annotations | `for` filtre les pics ; sans runbook, alerte inactionnable |
| **Agrégation `by` / `without`** | Regroupe ou conserve/retire des labels | À faire avant les jointures pour maîtriser les labels |
| **`on` / `ignoring`** | Clés utilisées pour apparier deux vecteurs | Un label divergent peut donner un résultat vide |

**Choisir le type de métrique** :

```text
La valeur peut-elle seulement augmenter (et repartir de zéro au redémarrage) ?
  ├─ oui → Counter  → rate() / increase() pour le débit ou le total
  └─ non → Gauge    → valeur, delta(), min/max_over_time()
Cas particulier : je veux une distribution (latence, taille)
  ├─ besoin d'agréger entre instances → Histogram + histogram_quantile()
  └─ quantiles par instance seulement → Summary (non agrégeable)
```

Une **série temporelle** Prometheus est identifiée par un nom de métrique et un ensemble de labels : `http_requests_total{service="api",method="GET",code="200"}`. Chaque échantillon associe un horodatage et une valeur flottante. Les labels servent à filtrer et à agréger ; ils ne doivent pas contenir de valeurs à forte cardinalité (identifiant utilisateur, trace, URL brute), car chaque combinaison crée une série distincte en mémoire et sur disque. La **cardinalité** est le nombre de séries actives ; c'est le principal facteur de coût et de fragilité d'une plateforme Prometheus.

Les types de métriques expriment des choses différentes. Un **counter** ne fait qu'augmenter (ou être réinitialisé au redémarrage) : on l'utilise pour compter des requêtes, des erreurs, des octets, et on calcule un débit avec `rate()` ou `increase()`. Un **gauge** peut monter et descendre : température, mémoire utilisée, nombre de connexions, taille d'une file. Un **histogram** compte les observations dans des buckets cumulatifs (`le`), ce qui permet de calculer des quantiles agrégés côté serveur avec `histogram_quantile()` ; il consomme une série par bucket et par jeu de labels. Un **summary** calcule des quantiles côté client, ce qui coûte moins de séries mais ne permet pas d'agréger des quantiles entre instances. Le choix entre histogram et summary est donc un compromis entre agrégation, précision et coût.

PromQL est un langage d'**interrogation** et non un langage de programmation généraliste. Une requête sélectionne des séries, applique des transformations temporelles (`rate`, `increase`, `avg_over_time`) et des opérations vectorielles (filtres, agrégations, jointures). Le résultat peut être instantané (une valeur par série à l'instant présent) ou une plage (`[5m]`) utilisée par les fonctions. Comprendre la différence entre une valeur instantanée et un vecteur de plage évite la plupart des erreurs de débutant, notamment `rate(metric)` sans intervalle.

Derrière PromQL, le serveur stocke les échantillons dans un **head block** en mémoire alimenté par le **WAL**, puis les scelle en blocs immuables de 2 heures compactés et éventuellement supprimés par la rétention. Une requête instantanée ne lit pas seulement l'échantillon exact à l'instant `t` : Prometheus cherche la dernière valeur dans une fenêtre de **lookback** de 5 minutes par défaut, ce qui explique qu'une série arrêtée continue de répondre quelques minutes avant de devenir « stale ». Un échantillon manquant crée un trou ; une cible qui disparaît émet un marqueur de staleness après le dernier scrape. Comprendre ce cycle aide à interpréter les fins de série, les trous après redémarrage et la latence entre ingestion et disponibilité en requête.

## 2.1 Types de métriques et bonnes pratiques d'exposition

| Type | Usage | Exemple | Piège |
|---|---|---|---|
| **Counter** | Événements cumulatifs monotones | `http_requests_total`, `bytes_sent_total` | Ne jamais utiliser `delta()` pour un débit ; `rate()` gère les réinitialisations |
| **Gauge** | Valeur instantanée | `node_memory_MemAvailable_bytes`, `queue_size` | Ne pas mettre d'horodatage dans un label ; éviter les valeurs dérivées redondantes |
| **Histogram** | Distribution d'observations | `http_request_duration_seconds_bucket` | Choisir des buckets adaptés ; trop de buckets = cardinalité ; `le` doit être croissant |
| **Summary** | Quantiles côté client | `request_duration_seconds{quantile="0.95"}` | Les quantiles ne s'additionnent pas entre instances |

Les conventions de nommage et d'unités comptent : suffixe `_total` pour les counters, `_seconds` pour les durées, `_bytes` pour les tailles, pas d'unité cachée dans le nom sans le préciser. Une métrique doit être **instrumentée au plus près de la source** : le serveur HTTP mesure ses propres requêtes, l'exportateur mesure la ressource, le collecteur ne fabrique pas une métrique métier qu'il ne peut pas connaître. Les labels doivent être stables et de faible cardinalité : `service`, `method`, `code`, `instance`, `region`, `route` normalisée. Un code HTTP `200` est utile ; un `user_id` ou un `url` complet ne l'est pas dans une métrique.

L'exposition Prometheus se fait en texte ou en protobuf sur un endpoint `/metrics`. Le format texte contient des lignes `# HELP`, `# TYPE` et des échantillons `nom{labels} valeur`. Les histogrammes exposent des buckets cumulatifs `le="..."`, un `_count` et un `_sum`. Il faut vérifier que les labels sont échappés correctement, que les valeurs ne sont pas `NaN` par accident et que l'endpoint ne dépend pas d'une base de données lente : un exportateur qui met 30 secondes à répondre fait échouer le scrape et crée des trous dans les séries.

Un histogramme stocke des **buckets cumulatifs** : `le="0.5"` compte toutes les observations `≤ 0,5 s`, pas seulement celles de la classe. `_count` donne le total et `_sum` la somme, ce qui permet de calculer une moyenne, mais les quantiles restent approximatifs. `histogram_quantile` localise la classe contenant le rang demandé puis interpole linéairement entre la borne basse et la borne haute ; si 950 observations sont sous 1 s et 980 sous 2 s, le p95 (rang 950) tombe exactement au bord du bucket et sa valeur dépend fortement du découpage. Choisissez donc des bornes autour des seuils du SLO (par exemple 100 ms, 250 ms, 500 ms, 1 s, 2 s, 5 s) plutôt que les buckets par défaut. Chaque bucket étant une série, un histogramme à 14 buckets multiplie par 14 la cardinalité de chaque combinaison de labels ; les buckets natifs, qui n'émettent pas une série par borne, réduisent ce coût mais nécessitent un serveur et des clients compatibles.

## 2.2 PromQL : sélectionner, agréger, corréler

Les sélecteurs de base :

```promql
# Toutes les séries d'une métrique
http_requests_total

# Filtre exact, négatif et regex
http_requests_total{service="api",code=~"5..",method!="OPTIONS"}

# Vecteur de plage : les échantillons des 5 dernières minutes
http_requests_total{service="api"}[5m]

# Débit par série (gère les resets de counter)
rate(http_requests_total{service="api"}[5m])

# Erreurs par service et code sur 5 minutes
sum by (service, code) (rate(http_requests_total{code=~"5.."}[5m]))
```

**Lecture pas à pas des sélecteurs** :

- Une requête sans sélecteur de plage comme `http_requests_total` renvoie **une valeur par série** au dernier instant (vecteur instantané), pas une courbe. Pour dessiner une courbe, l'interface applique un pas de temps et évalue la même expression à chaque point.
- `{service="api",code=~"5..",method!="OPTIONS"}` : `=` est exact, `=~` est une regex **ancrée implicitement** (équivalent de `^5..$`), `!=` exclut. Les regex coûteuses ou mal ancrées augmentent le coût de sélection.
- `[5m]` ne renvoie jamais une valeur unique utilisable telle quelle dans un graphe : c'est une matrice d'échantillons destinée à une fonction. Taper `metric[5m]` dans la barre PromQL affiche une erreur ou une liste d'échantillons, ce qui est normal.
- `rate(http_requests_total{service="api"}[5m])` transforme chaque counter en débit moyen par seconde sur 5 min, par série restante. Si `rate` renvoie un trou, cherchez un scrape de 60 s avec une fenêtre `[1m]` (moins de deux points).
- `sum by (service, code) (...)` agrège les débits par service et code ; le résultat est un débit (requêtes/s), pas un nombre de requêtes dans les 5 minutes. Pour un volume, utilisez `increase(...)`.
- **Pièges** : `rate()` sur un gauge n'a pas de sens ; additionner des débits de services qui ne reçoivent pas le même trafic est utile, mais comparer un ratio de ratios ne l'est pas ; `rate` extrapole aux bords, donc une fenêtre trop courte peut produire des zéros ou des pics.

Les fonctions temporelles essentielles : `rate()` calcule la pente par seconde sur un counter ; `increase()` estime l'augmentation sur la fenêtre ; `irate()` utilise les deux derniers points (réactif mais bruité) ; `delta()` s'utilise pour un gauge ; `avg_over_time()`, `max_over_time()`, `min_over_time()` résument un gauge. Choisissez la fenêtre en fonction de la résolution de scrape et de la rapidité de l'événement : une fenêtre trop courte produit des zéros et du bruit, une fenêtre trop longue masque les pics.

Les agrégations `sum`, `avg`, `min`, `max`, `count`, `quantile` s'appliquent avec `by` ou `without`. Attention aux **moyennes de ratios** : il faut d'abord calculer le ratio par série, puis moyenner les ratios pondérés par le trafic, ou agréger numérateur et dénominateur séparément. Une moyenne de pourcentages n'a souvent pas de sens.

```promql
# Ratio d'erreurs global sur 5 minutes (agrégation des compteurs avant division)
sum(rate(http_requests_total{code=~"5.."}[5m]))
/
sum(rate(http_requests_total[5m]))

# Top 5 des services par erreurs
topk(5, sum by (service) (rate(http_requests_total{code=~"5.."}[5m])))

# Absence de série attendue
absent(up{job="api"} == 1)
```

**Lecture pas à pas du ratio et des cas limites** :

- `sum(rate(http_requests_total{code=~"5.."}[5m]))` somme d'abord les débits d'erreur de toutes les séries ; `sum(rate(http_requests_total[5m]))` fait de même pour tout le trafic. La division porte sur deux scalaires obtenus après agrégation : elle est **pondérée par le trafic**, contrairement à une moyenne de ratios par instance.
- **Exemple chiffré** : instance A fait 100 req/s dont 1 % d'erreurs, instance B 1 req/s dont 50 % d'erreurs. Le ratio global vaut `(1 + 0,5) / (100 + 1) ≈ 1,49 %`. La moyenne naïve des ratios donnerait `25,5 %`, très loin de l'expérience utilisateur.
- `topk(5, sum by (service) (...))` calcule d'abord un vecteur par service, puis garde les cinq plus grandes valeurs. `topk` ne trie pas les séries dans le temps et peut changer d'ensemble à chaque évaluation : utile pour explorer, dangereux pour une alerte ou un enregistrement stable.
- `absent(up{job="api"} == 1)` renvoie une valeur seulement si **aucune** série `up{job="api"}` n'est égale à 1. C'est une alerte de disparition de cible, à utiliser avec une durée `for` pour ne pas alerter sur un instant de scrape manqué.
- **Pièges** : `up == 1` vaut booléen après comparaison ; sans `== 1`, `up{job="api"}` renvoie aussi la valeur 0 d'une cible down, ce qui n'est pas une absence. Pour une absence relative à un trafic, préférez un ratio qui déclenche quand le dénominateur chute, ou une métrique de requêtes attendues.

Les jointures (`on`, `ignoring`, `group_left`, `group_right`) servent à enrichir ou comparer des séries. Elles sont puissantes mais fragiles : si les labels ne correspondent pas exactement, le résultat est vide. Préférez des labels cohérents et testez avec `promtool` ou l'API Prometheus. Pour les histogrammes, `histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))` calcule un p95 approximatif. Les buckets doivent couvrir la plage utile ; un p95 calculé sur des buckets grossiers est une estimation, pas une mesure exacte.

Comprendre **comment Prometheus évalue une requête** évite trois erreurs classiques. Pour un compteur, `rate()` exige au moins deux échantillons dans la fenêtre, extrapole aux bornes de la fenêtre et gère les remises à zéro ; avec un scrape de 60 s, une fenêtre `[1m]` ne contient souvent qu'un seul point et renvoie un trou. Pour un ratio, agrégez numérateur et dénominateur séparément (`sum(rate(...5xx)) / sum(rate(...))`) plutôt que de moyenner des ratios calculés par instance, car une instance à fort trafic doit peser davantage. Enfin, les opérations entre vecteurs utilisent par défaut **tous les labels** : `a / b` sans `on` ni `ignoring` échoue en « many-to-many » ou ne renvoie rien si un label diffère (par exemple `instance`). Les agrégations `by`/`without` réduisent les labels avant l'opération ; `offset` décale la fenêtre pour comparer à la veille, et les sous-requêtes `[1h:5m]` calculent une expression temporelle sur une plage. Réservez ces formes à des cas justifiés : elles augmentent le coût de requête et compliquent la lecture.

## 2.3 Recording rules, alerting rules et tests

Les **recording rules** pré-calculent des requêtes coûteuses ou fréquemment utilisées : ratios par service, p95, saturation, indicateurs SLO. Elles réduisent la charge de requête mais ajoutent de la latence (intervalle d'évaluation) et de la cardinalité (la métrique enregistrée). Nommez-les clairement (`job:http_errors:ratio5m`, `slo:availability:ratio30d`) et évitez d'enregistrer des séries à forte cardinalité ou des requêtes qui peuvent être calculées à la volée sans coût.

Une **alerting rule** associe une expression PromQL, une durée `for`, des labels et des annotations. La durée `for` évite les alertes sur un pic instantané ; `keep_firing_for` (selon version) évite le clignotement. Les annotations doivent contenir le contexte utile : valeur observée, seuil, lien vers le runbook, tableau de bord, service, propriétaire. L'alerte doit être **actionnable** : si personne ne sait quoi faire, elle ne doit pas réveiller l'astreinte.

```yaml
groups:
- name: api-slo
  rules:
  - record: job:http_error_ratio:rate5m
    expr: |
      sum by (service) (rate(http_requests_total{code=~"5.."}[5m]))
      /
      sum by (service) (rate(http_requests_total[5m]))
  - alert: APIHighErrorRate
    expr: job:http_error_ratio:rate5m{service="api"} > 0.02
    for: 2m
    labels:
      severity: page
      team: payments
    annotations:
      summary: "Taux d'erreur API au-dessus de 2 %"
      description: "Ratio actuel {{ $value | humanizePercentage }} sur 5 min."
      runbook_url: "https://runbooks.example/api/high-error-rate"
```

**Lecture pas à pas de la règle** :

- `groups` contient un groupe nommé `api-slo`, évalué à intervalle fixe. La **recording rule** `job:http_error_ratio:rate5m` calcule un ratio par `service` : chaque branche agrège d'abord séparément numérateur et dénominateur, puis le `group` produit une série nommée `job:http_error_ratio:rate5m{service="..."}`. Le nom de la règle conserve le préfixe `job:` par convention, mais le label effectivement exporté est `service`. La convention de nommage `niveau:nom:fenêtre` n'est pas obligatoire mais facilite la lecture.
- L'**alerting rule** réutilise cette série : `job:http_error_ratio:rate5m{service="api"} > 0.02` compare chaque valeur au seuil de 2 %. Sans `for`, elle entrerait en `firing` au premier échantillon au-dessus du seuil ; `for: 2m` exige que la condition reste vraie à chaque évaluation du groupe pendant 2 minutes.
- `labels` porte des informations de routage (`severity: page`, `team: payments`) ; `annotations` porte du texte pour l'humain. `{{ $value | humanizePercentage }}` est un template d'annotation évalué au moment de la notification : il produit par exemple `3.2 %`.
- **Pièges** : le seuil 2 % est très au-dessus du SLO 99,9 % (qui autorise 0,1 %) ; une règle page sur 2 % peut laisser consumer tout le budget avant de réveiller quelqu'un. Vérifiez aussi `has()`/les labels disponibles dans `$labels` : un label absent produit une annotation vide. Une recording rule et une alerte du même groupe partagent le même cycle d'évaluation, mais l'alerte peut voir la valeur enregistrée du cycle courant ou précédent selon l'ordre et la version ; en cas de doute, calculez l'expression directement dans l'alerte ou séparez les groupes.

`promtool check rules` vérifie la syntaxe, et `promtool test rules` permet d'écrire des tests avec des séries d'entrée et des résultats attendus. Toute règle d'alerte ou d'enregistrement critique devrait passer par ces tests en CI. Les règles qui dépendent d'une source de métriques non instrumentée doivent être revues régulièrement : une alerte qui ne se déclenche jamais peut être cassée, pas seulement calme.

Une alerte traverse un cycle de vie : l'expression devient vraie, l'alerte passe en `pending`, puis en `firing` si la condition reste vraie pendant `for`, et enfin en `resolved` quand l'expression redevient fausse (ou `inactive` si elle n'a jamais été firing). L'évaluation se fait à l'intervalle du groupe de règles, avec les données déjà ingérées, d'où un délai cumulé entre l'événement réel et la notification : scrape (15 s par exemple) + évaluation (30 s) + `for` (2 min) + `group_wait` Alertmanager (30 s) donnent un pire cas de l'ordre de 3 à 4 minutes. Un `for` trop court produit des allers-retours sur une métrique bruitée ; trop long, il retarde une panne franche. `keep_firing_for`, lorsqu'il est disponible, maintient l'état firing quelques minutes après la disparition de la condition pour éviter que l'alerte se referme et se rouvre pendant un incident instable. Enfin, la règle ne doit pas joindre Alertmanager par magie : vérifiez `alert_relabel_configs`, les labels de sévérité et de service, et le routage ; une alerte firing sans route ou avec un mauvais label est invisible.

## 2.4 TP 2 : Requêtes PromQL et quantiles d'histogramme

**Objectif** : écrire les requêtes PromQL d'un service et vérifier le calcul d'un p95 à partir de buckets cumulatifs.

Le script suivant reproduit le calcul de `histogram_quantile` sur un histogramme cumulatif synthétique, puis calcule un taux d'erreur et un burn rate. Il permet de comprendre pourquoi le choix des buckets change la précision.

```python
from math import inf

# Buckets cumulatifs : le = borne supérieure de la durée en secondes
buckets = {
    "0.1": 100,
    "0.25": 300,
    "0.5": 600,
    "1.0": 900,
    "2.0": 980,
    "5.0": 995,
    "+Inf": 1000,
}

def histogram_quantile(q, buckets):
    total = buckets["+Inf"]
    rank = q * total
    prev_bound = 0.0
    prev_count = 0
    for label, cumulative in buckets.items():
        bound = inf if label == "+Inf" else float(label)
        if cumulative >= rank and label != "+Inf":
            lower = prev_bound
            upper = bound
            count_in_bucket = cumulative - prev_count
            if count_in_bucket == 0:
                return upper
            return lower + (upper - lower) * (rank - prev_count) / count_in_bucket
        if label == "+Inf":
            return prev_bound
        prev_bound = bound
        prev_count = cumulative
    return prev_bound

p95 = histogram_quantile(0.95, buckets)
p50 = histogram_quantile(0.50, buckets)

total_requests = 10000
errors_5xx = 240
timeout_errors = 80
slo_target = 0.999
window_hours = 1
slo_window_hours = 30 * 24

error_ratio = (errors_5xx + timeout_errors) / total_requests
burn = error_ratio / (1 - slo_target)
budget_consumed = burn * window_hours / slo_window_hours

print(f"p50={p50:.3f}s p95={p95:.3f}s")
print(f"error_ratio={error_ratio:.4f} burn={burn:.2f} budget_1h={budget_consumed * 100:.2f}%")
print("promql_p95=histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))")
```

**Lecture pas à pas du calcul** :

- `buckets` est un dictionnaire ordonné de bornes `le` vers le **compteur cumulatif** d'observations `≤ le`. `+Inf` doit valoir le total, ici 1 000.
- Pour un quantile `q`, le rang visé est `q × total`. Pour `q=0,95`, le rang est 950 : on cherche le premier bucket dont le compteur cumulatif atteint 950. Ici `2.0 s` a 980 observations cumulées, le bucket précédent `1.0 s` en avait 900 : les 950 observations se situent dans l'intervalle `]1,0 ; 2,0]`.
- L'interpolation linéaire est `1,0 + (2,0 - 1,0) × (950 - 900) / (980 - 900) = 1,625 s`. Pour le p50, rang 500, l'intervalle est `]0,25 ; 0,5]` avec 300 observations : `0,25 + 0,25 × 200/300 ≈ 0,417 s`.
- `error_ratio = (240 + 80) / 10 000 = 0,032`. Le budget autorisé sur 1 h pour un SLO 99,9 % est `0,001` ; `burn = 0,032 / 0,001 = 32`. La part du budget mensuel consommée en 1 h au rythme courant est `32 × 1 / 720 ≈ 4,44 %`.
- **Limites** : l'interpolation suppose une répartition uniforme dans chaque bucket ; c'est faux pour une latence multimodale. Si le p95 tombe dans `+Inf`, le code retourne la dernière borne finie, signe qu'il faut ajouter des buckets couvrant la queue. **Piège** : un `summary` calcule ce quantile par instance ; faire la moyenne de p95 par instance ne donne pas le p95 global et ne se corrige pas par une simple somme.

**Travail demandé** :

1. Écrire les requêtes PromQL correspondantes : p95 par service, taux d'erreur 5xx par service, taux d'erreur global, top 3 des services par latence, burn rate sur 1 h et sur 6 h.
2. Modifier les buckets pour que le p95 se situe dans un bucket plus fin (par exemple 1,5 s) et comparer le résultat.
3. Écrire une recording rule pour le ratio d'erreur par service et une alerte sur un burn rate élevé, avec `for`, `severity`, `team` et annotations.
4. Expliquer pourquoi `histogram_quantile` ne peut pas produire un résultat exact si les buckets sont trop larges, et pourquoi un summary ne permet pas d'agréger les p95 de plusieurs instances.

**Ce que chaque question cherche à démontrer** : la question 1 vérifie que vous savez choisir le type de requête (`histogram_quantile` + `sum by (le)` pour le p95 par service, ratio de débits pour les erreurs) et distinguer « par service » de « global ». La question 2 montre que la précision d'un quantile dépend du découpage des buckets et pas seulement de la formule. La question 3 exige une règle testable (`for`, `severity`, `team`, annotation avec runbook) et un seuil cohérent avec le budget d'erreur, pas un `> 0` arbitraire. La question 4 relie le choix histogram/summary à l'agrégation entre instances et à la cardinalité.

**Pistes de lecture pour les requêtes demandées** : pour le p95 par service, agrégez les buckets `sum by (service, le) (rate(...[5m]))` puis appliquez `histogram_quantile(0.95, ...)` ; pour le top 3 de latence, calculez le p95 par service avant `topk(3, ...)` ; pour le burn rate sur 6 h, divisez le ratio d'erreur sur 6 h par `(1 - SLO)`. Vérifiez toujours que le label de service existe des deux côtés d'une jointure et que `sum by (le)` conserve `le`.

**Résultat attendu** : `p50=0.417s p95=1.625s`, `error_ratio=0.0320 burn=32.00 budget_1h=4.44%`. Le ratio d'erreurs de 3,2 % pour un SLO de 99,9 % donne un burn rate de 32 : au rythme actuel, le budget mensuel serait consommé en moins d'un jour. Une alerte doit se déclencher bien avant ce niveau si la fenêtre et le seuil sont correctement choisis.

### Dépannage

- Si les valeurs de `histogram_quantile` vous surprennent, vérifiez que les buckets sont bien **cumulatifs** et que `le` est croissant.
- `rate()` a besoin d'au moins deux échantillons dans la fenêtre ; avec un scrape de 30 s, une fenêtre de 1 m peut être trop courte.
- Ne mélangez pas `rate()` et `irate()` dans une même alerte sans raison : `irate()` est plus réactif mais plus bruité.

## 2.5 Quiz

1. Pourquoi `rate()` est-il préférable à `delta()` pour un counter ?
2. Quelle est la différence de coût et d'agrégation entre histogram et summary ?
3. Pourquoi une moyenne de ratios par instance peut-elle être trompeuse ?
4. À quoi sert `for` dans une règle d'alerte, et quel est son inconvénient ?
5. Comment tester une règle d'alerte Prometheus avant de la déployer ?

> **À retenir**
> PromQL récompense la **cohérence des labels** et la **maîtrise des fenêtres**. Une bonne métrique est peu cardinale, correctement typée et mesurée au bon endroit ; une bonne alerte est une requête lisible, testée, associée à un seuil justifié et à une action.
<!-- DETAIL:FIN -->
