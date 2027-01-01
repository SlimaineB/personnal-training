# Module 8 : Tuning et performance de la plateforme

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> Le tuning commence par le diagnostic et la mesure. La cardinalité se calcule par produit des labels et se réduit à la source ; les files et les collecteurs se dimensionnent avec des bornes ; les requêtes se raccourcissent, se filtrent tôt et se pré-calculent. Chaque changement doit être mesuré avant/après et testé pour son équivalence, car une optimisation peut casser une alerte sans erreur visible.

## 3. La construction mentale

![Carte du chapitre : Module 8 : Tuning et performance de la plateforme](assets/parcours/08-tuning-performance.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **8.1 Diagnostiquer avant de tuner**
- **8.2 Réduire la cardinalité et le volume**
- **8.3 Tuner Prometheus, le stockage et les collecteurs**
- **8.4 Optimiser les requêtes, les dashboards et mesurer les gains**

## 4. Le mécanisme réel

### 8.1 Diagnostiquer avant de tuner

Le tuning d'une plateforme d'observabilité suit une règle simple : réduire ce qui est collecté et stocké avant d'augmenter ce qui le traite. Les ressources (processeur, mémoire, IOPS, réseau) sont coûteuses et finies ; la cardinalité, des scrapes trop fréquents, des logs verbeux et des traces non échantillonnées créent une demande qui croît plus vite que le trafic applicatif. Un plan de tuning commence par mesurer une ligne de base : nombre de séries actives, échantillons ingérés par seconde, taille et nombre de blocs, latence de requête, profondeur des files, taux d'erreur des exports, coût par service. Sans mesure avant/après, on ne sait pas si une action a amélioré les choses.

Les signaux internes de Prometheus orientent le diagnostic. Une hausse régulière de `prometheus_tsdb_head_series` sans hausse proportionnelle du trafic signale une fuite de cardinalité : un label contient un identifiant, un pod est recréé avec un nouveau nom à chaque déploiement, ou une route non normalisée génère une valeur par URL. Après un passage à un scrape de 60 secondes, si les séries continuent de croître, la cause n'est pas la fréquence mais la cardinalité. Un `scrape_samples_scraped` élevé sur une seule cible désigne un exportateur bavard ; `scrape_series_added` montre les cibles qui ajoutent des milliers de séries à chaque scrape. Une cible qui échoue fait passer `up` à 0 et augmente la durée de scrape ; surveillez `prometheus_target_scrapes_exceeded_sample_limit_total` et les erreurs de scrape.

Pour une lenteur de requête, distinguez le coût du moteur (`prometheus_engine_query_duration_seconds`), le nombre de requêtes concurrentes, la charge des règles (`prometheus_rule_evaluation_duration_seconds`) et la contention d'écriture ou de compaction (`prometheus_tsdb_compaction_duration_seconds`, latence du WAL sur disque). Un disque lent ne ralentit pas seulement les requêtes : au redémarrage, le rejeu du WAL peut prendre des minutes, et pendant une panne de remote write, le WAL s'accumule même si la rétention supprime les vieux blocs. Surveillez l'espace disque et la profondeur de file autant que le processeur.

Côté OpenTelemetry Collector, `otelcol_processor_refused_*` et les refus du `memory_limiter` indiquent une protection qui fonctionne mais qui perd du signal ; `otelcol_exporter_queue_size` et `otelcol_exporter_send_failed_*` indiquent que l'aval ne suit pas. Un conteneur limité en mémoire peut être tué par OOM avant que le limiteur n'agisse si ses seuils sont mal alignés sur la limite du conteneur. Un collecteur qui redémarre vide ses files en mémoire : préférez une file persistante ou acceptez explicitement la perte, et corrigez d'abord la cause. L'ordre de diagnostic est toujours : symptôme, cible, collecteur, stockage et entrées-sorties, requête. Ajouter du processeur en premier masque souvent le problème sans le résoudre.

Un diagnostic utile distingue aussi les faux coupables : requête de tableau de bord trop large, règle qui scanne trente jours chaque minute, disque saturé, compaction en retard ou exportateur bavard. Documentez la ligne de base et refaites la même mesure après chaque changement ; une optimisation sans mesure est une croyance.

### 8.2 Réduire la cardinalité et le volume

La **cardinalité** est le nombre de combinaisons de labels distinctes. Elle explose quand un label contient une valeur unique par requête ou par utilisateur : `user_id`, `trace_id`, `request_id`, URL brute, `order_id`, adresse IP, message d'erreur. Chaque valeur crée une série qui consomme de la mémoire dans l'index et le head block, du disque, du processeur de compaction et du temps de requête. Le calcul se fait par produit, pas par intuition. Une métrique avec 3 services, 2 méthodes, 3 codes et 2 000 valeurs de `user_id` produit `3 × 2 × 3 × 2 000 = 36 000` séries ; à 3,5 Ko par série active, cela représente environ 126 Mo pour une seule métrique. Avec un million de valeurs de `user_id`, on atteint 18 millions de séries théoriques, soit environ 63 Go de head avant les buckets et les autres métriques : le processus meurt avant d'avoir tout stocké.

Pour les histogrammes, un histogramme à `N` bornes expose `N + 1` séries de buckets (le `+Inf` inclus) plus `_sum` et `_count`, soit `N + 3` séries par combinaison de labels. Passer de 14 à 7 bornes fait passer 17 séries à 10, soit environ 41 % de séries en moins. Attention : modifier les bornes change les quantiles calculés et peut créer une transition visible sur la période qui chevauche l'ancien et le nouveau découpage. Choisissez les bornes autour des seuils du SLO, gardez le bucket `+Inf`, et documentez la convention.

Les leviers, par ordre d'efficacité : supprimer les labels à forte cardinalité et les remplacer par des labels bornés (`route`, `status_class`, `region`, `service`) ; supprimer les métriques inutiles à l'ingestion avec `metric_relabel_configs` après vérification des consommateurs ; réduire les buckets d'histogrammes ; allonger l'intervalle de scrape pour les métriques lentes et les environnements de test ; filtrer les labels avec `labeldrop` ou `labelkeep` ; agréger à la source pour les compteurs très cardinalux ; échantillonner logs et traces selon leur valeur.

Filtrer à la source et filtrer avec `metric_relabel_configs` ne se situent pas au même moment. À la source, l'exportateur n'émet pas la métrique ou le label : réseau, parsing, mémoire de scrape et ingestion baissent ensemble. Dans `metric_relabel_configs`, Prometheus a déjà reçu et parsé le texte, puis supprime l'échantillon avant de l'écrire : on économise le stockage et la cardinalité en mémoire, pas la bande passante ni le parsing. Pour un exportateur qui expose 20 000 séries dont 18 000 inutiles, le relabeling central est rapide à déployer, mais ne dispense pas de réduire la source quand le scrape devient trop lourd.

La suppression d'un label peut casser une jointure sans erreur visible. Une règle `... * on(instance) group_left(team) service_info` renvoie un résultat vide si `instance` disparaît, et une alerte `sum(rate(...)) == 0` ne se déclenche pas si la série a disparu : elle ne voit rien plutôt qu'un zéro. Les tableaux de bord affichent « No data » au lieu d'une erreur. Ajoutez des alertes sur `absent()`, testez avec `promtool test rules` et vérifiez les consommateurs avant de retirer un label. Les anciennes séries restent en mémoire et sur disque jusqu'à leur expiration : la suppression soulage les nouveaux échantillons, mais met du temps à libérer l'espace.

### 8.3 Tuner Prometheus, le stockage et les collecteurs

Pour Prometheus et le TSDB, dimensionnez le disque pour la rétention et la compaction, pas seulement pour les données brutes. Gardez 20 à 30 % d'espace libre, surveillez la latence de compaction et le WAL, ajustez la rétention en temps ou en taille, et limitez les séries par cible avec `sample_limit`. Privilégiez un disque local SSD ou NVMe et évitez le swap. La mémoire du head block est le poste le plus sensible : un million de séries à 3,5 Ko pèsent environ 3,5 Go avant les buffers de requête et le runtime ; un nœud prévu pour deux millions de séries doit être dimensionné bien au-delà de 7 Go.

Le **remote write** ajoute une file et des retries. Augmentez progressivement les shards et la taille de file, mais mesurez la latence et la mémoire : une file trop grande retarde la détection de perte. Vérifiez la compression, le batching, les timeouts et les limites de débit du backend. Si les données arrivent à 66 667 échantillons par seconde et que le backend n'en accepte que 20 000, l'arriéré croît de 46 667 par seconde ; une file de 5 millions se remplit en 107 secondes. Protégez un backend qui répond 429 ou 5xx par un retry avec backoff et une alarme sur la profondeur de file ; n'agrandissez pas indéfiniment la file pour masquer une incapacité durable.

Pour l'**OpenTelemetry Collector**, l'ordre des processeurs compte : `memory_limiter` au début pour refuser ou mettre en pause avant la saturation, `batch` pour regrouper, `tail_sampling` sur une passerelle qui voit la trace complète. Avec `limit_mib: 1024` et `spike_limit_mib: 256`, la limite souple est autour de 768 Mio et la limite dure à 1 024 Mio ; la limite du conteneur doit rester au-dessus pour éviter un OOMKill avant le limiteur. `batch` retient les données jusqu'à 8 192 éléments ou 5 secondes ; une file de 5 000 lots peut retenir beaucoup en cas de panne aval, et `max_elapsed_time: 300s` plafonne les retries puis abandonne les données, ce qui doit être alerté.

Le `tail_sampling` doit voir tous les spans d'une trace. Sur plusieurs réplicas derrière un équilibreur naïf, les spans sont dispersés et chaque réplica décide sur un fragment, produisant des traces incomplètes. Utilisez un exportateur qui route par `trace_id` ou une passerelle unique dimensionnée. Le tampon de décision se chiffre : à 5 000 traces par seconde, 20 spans de 500 octets et 30 secondes d'attente, il faut environ `5 000 × 30 × 20 × 500 = 1,5 Go` avant le surcoût du runtime.

Pour **Loki**, gardez les labels de flux très peu cardinalux et mettez les identifiants dans les métadonnées structurées ou le corps. Ajustez chunks, compactor, rétention et caches ; limitez le parallélisme et les plages par utilisateur. Pour **Tempo** ou Jaeger, réduisez la taille des traces, échantillonnez, ajustez rétention et compaction, et méfiez-vous des traces géantes. Vérifiez aussi DNS, bande passante, fichiers ouverts, IOPS et contention processeur, et isolez les collecteurs des charges applicatives saturées.

### 8.4 Optimiser les requêtes, les dashboards et mesurer les gains

Une requête coûte proportionnellement au nombre de séries balayées et au nombre de points dans la plage. Une requête sur 1 000 séries en `[5m]` avec un scrape de 15 secondes lit environ 20 000 échantillons ; la même requête en `[30d]` en lit 172,8 millions, soit 8 640 fois plus. Une fenêtre `[5m]` contient environ 20 points par série, `[1m]` seulement 4 (ce qui peut créer des trous si un scrape est manqué), et `[1h]` 240. Choisissez une fenêtre d'au moins quatre intervalles de scrape ; dans Grafana, `$__rate_interval` adapte la fenêtre au pas du graphique. Pour les quantiles, agrégez les buckets par `le` avant `histogram_quantile` ; pour les ratios, agrégez numérateur et dénominateur séparément.

Optimisez dans cet ordre : réduire la plage, filtrer tôt avec des labels indexés, agréger tôt, pré-calculer avec des recording rules, mettre en cache au niveau de Grafana ou du moteur. Par exemple, `sum by (service) (rate(http_requests_total{path=~".*"}[30d]))` scanne une regex large sur une longue plage, tandis que `sum by (service) (rate(http_requests_total{env="prod",code=~"5.."}[5m]))` filtre des labels précis sur une fenêtre adaptée. Évitez les panneaux qui recalculent plusieurs fois la même requête, mutualisez les variables et limitez `max_data_points`. Un panneau qui renvoie 5 000 séries coûte cher à interroger et à rendre : agrégez par service, route ou code.

Les **recording rules** déplacent le calcul hors des requêtes interactives : une règle qui calcule toutes les 30 secondes un ratio d'erreurs par service permet à plusieurs panneaux et alertes de lire une série agrégée au lieu de la recalculer sur toutes les instances. Le prix est une latence d'évaluation (jusqu'à 30 secondes), une série supplémentaire par label et un risque de cardinalité si le `by (...)` est trop fin. N'enregistrez pas une règle que personne ne lit et surveillez les évaluations échouées : une règle cassée rend la série absente sans nécessairement casser le tableau de bord.

La méthode de test compte autant que l'optimisation. Utilisez le corpus réel des requêtes des tableaux de bord. Rejouez panneaux, règles et alertes sur une copie de données ou un environnement de charge, mesurez latence p95/p99, processeur, mémoire et séries balayées, puis comparez avant/après. Vérifiez l'équivalence fonctionnelle, déployez la recording rule avant de basculer les tableaux de bord et prévoyez un retour arrière : une optimisation qui change discrètement un calcul de SLO ou un seuil d'alerte est un incident en préparation. Choisissez la résolution la plus grossière acceptable, limitez les rafraîchissements et supprimez les panneaux jamais consultés ; un dashboard qui met trente secondes à s'afficher pendant un incident ne sera pas utilisé.

> **Piège : optimiser sans vérifier les consommateurs.** Supprimer un label ou une métrique peut casser silencieusement une jointure, une alerte ou un panneau. Ajouter une recording rule peut doubler la cardinalité si le `by` est trop fin. Réduire la rétention des logs ne réduit pas la facture d'ingestion. Avant chaque changement, identifiez les consommateurs, mesurez la ligne de base, testez l'équivalence et prévoyez un retour arrière.

## 5. L'application

**Objectifs du chapitre**

- Diagnostiquer les goulots d'une plateforme d'observabilité avec les bonnes métriques.
- Réduire la cardinalité et le volume avant d'ajouter des ressources.
- Tuner Prometheus/TSDB, le remote write, les collecteurs OpenTelemetry, Loki et Tempo.
- Optimiser les requêtes, les recording rules, les dashboards et le stockage.
- Réaliser l'atelier : auditer la cardinalité et réduire le coût d'une plateforme.

**Mise en pratique guidée**

- **8.5 Atelier : Auditer la cardinalité et réduire le coût** — identifier les métriques qui explosent la cardinalité et proposer un plan de réduction mesurable.

## 6. La vérification

1. Pourquoi la cardinalité est-elle le premier levier de tuning ?
2. Quelle différence entre `labeldrop` dans `metric_relabel_configs` et ne pas exposer le label à la source ?
3. Pourquoi `memory_limiter` doit-il être placé avant `batch` dans un collecteur ?
4. Quels risques présente une file remote write très grande ?
5. Comment vérifier qu'une suppression de métrique n'a pas cassé une alerte ?

> **À retenir**
> Tuner, c'est **mesurer, réduire, puis dimensionner**. La meilleure optimisation est souvent de supprimer un label inutile ou un scrape trop fréquent, pas d'acheter du CPU. Chaque changement de configuration doit être versionné, testé sur des données réalistes et accompagné d'un indicateur de succès et d'un rollback.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Diagnostiquer les goulots d'une plateforme d'observabilité avec les bonnes métriques.
> - Réduire la cardinalité et le volume avant d'ajouter des ressources.
> - Tuner Prometheus/TSDB, le remote write, les collecteurs OpenTelemetry, Loki et Tempo.
> - Optimiser les requêtes, les recording rules, les dashboards et le stockage.
> - Réaliser l'atelier : auditer la cardinalité et réduire le coût d'une plateforme.

**Durée** : 4 h 30 · **Prérequis** : modules 2 à 6 · **Atelier associé** : audit de cardinalité et plan de tuning.

## 8.0 Comprendre les concepts

Le tuning d'une plateforme d'observabilité suit une règle simple : **réduire ce qui est collecté et stocké avant d'augmenter ce qui le traite**. Les ressources (CPU, RAM, IOPS, réseau) sont coûteuses et finies ; la cardinalité, les scrape trop fréquents, les logs verbeux et les traces non échantillonnées créent une demande qui croît plus vite que le trafic applicatif. Un plan de tuning commence donc par mesurer : nombre de séries actives, échantillons ingérés par seconde, taille des blocs, latence de requête, profondeur de file, taux d'erreur des exports, coût par service.

La **cardinalité** est le nombre de combinaisons de labels distinctes. Elle explose quand un label contient une valeur unique par requête ou par utilisateur (`user_id`, `trace_id`, `url`, `order_id`, adresse IP, message d'erreur). Chaque valeur crée une nouvelle série, qui consomme de la mémoire dans l'index et la tête TSDB, du disque, du CPU de compaction et du temps de requête. La bonne réponse n'est pas de supprimer l'information, mais de la déplacer : mettre les identifiants dans les logs structurés ou les traces, garder dans la métrique des labels agrégés (`route`, `service`, `status_class`).

Le tuning est un compromis entre **fraîcheur**, **précision**, **rétention** et **coût**. Un scrape de 15 s n'est pas nécessaire pour toutes les métriques ; une rétention de 12 mois à la seconde n'est pas nécessaire pour des dashboards de capacité ; un échantillonnage de traces à 100 % n'est pas nécessaire pour des requêtes normales. Fixez des objectifs par type de signal et mesurez l'impact de chaque changement. Toute modification de configuration doit être testée, déployée progressivement et réversible.

### Prérequis et vocabulaire

**Prérequis** : modules 2 à 6, savoir lire une requête PromQL, un YAML Prometheus/OTel et un script Python, comprendre ce qu'est une série temporelle et un label. Le TP modélise la cardinalité sans données réelles.

| Terme | Définition simple | Pourquoi il compte en exploitation |
|---|---|---|
| **Série active** | Combinaison de métrique et de labels ayant reçu un échantillon récemment | Unité de base de la mémoire du head et du nombre de séries facturées |
| **Cardinalité** | Nombre de combinaisons de labels distinctes | Explose avec un identifiant unique par requête, utilisateur ou pod |
| **Head block** | Partie récente et mutable du TSDB en mémoire | Consomme environ 3 à 4 Ko par série active avant buffers |
| **WAL** | Journal d'écriture anticipée des échantillons récents | Rejoué au redémarrage ; un disque lent rallonge la reprise |
| **Bloc / compaction** | Bloc immuable de 2 h puis fusion des blocs | Détermine l'espace disque, l'IOPS et la latence des requêtes |
| **Intervalle de scrape** | Fréquence à laquelle Prometheus lit une cible | Diviser la fréquence par 4 divise les échantillons, pas la mémoire du head |
| **Relabeling** | Filtrage/réécriture avant ou après le scrape | `metric_relabel_configs` agit après le coût réseau et parsing |
| **Recording rule** | Requête pré-calculée et enregistrée comme série | Accélère dashboards et alertes, au prix de séries supplémentaires |
| **File remote write** | Tampon local des échantillons à envoyer | Une file géante retarde la détection de perte et consomme la RAM |
| **`memory_limiter` / `batch`** | Limite mémoire et regroupement avant export OTel | À placer dans le bon ordre, avec marge sous la limite du conteneur |
| **Échantillonnage en queue** | Décision après avoir vu la trace complète | Doit être sur une passerelle qui voit toute la trace |
| **Downsampling** | Agrégats moins fins pour l'historique long | Perd le détail ancien mais réduit stockage et coût |
| **`sample_limit`** | Plafond d'échantillons par scrape | Protège contre un exportateur qui explose la cardinalité |
| **Coût d'une requête** | Séries balayées × points dans la plage | Une plage de 30 jours multiplie le travail par des milliers |
| **Rétention** | Durée de conservation des données | À distinguer de l'ingestion et de la résolution |

### 8.0.1 Le coût d'une série, d'un échantillon et d'une requête

Trois grandeurs suffisent à prévoir le coût d'une plateforme de métriques : le nombre de **séries actives** `S`, l'**intervalle de scrape** `Δ` et la **rétention** `R`. Le débit d'échantillons vaut `S / Δ`, le disque approximatif `S × (86 400 / Δ) × 1,7 octet × R`, et la mémoire du head block environ `S × 3 à 4 Ko`. Avec 500 000 séries scrapées toutes les 15 secondes, on ingère `500 000 / 15 ≈ 33 333` échantillons par seconde, soit 2,88 milliards par jour ; à 1,7 octet compressé, cela fait environ 4,9 Go par jour et 147 Go sur 30 jours, avec un head de l'ordre de 1,75 Go. Passer à un scrape de 60 secondes divise le disque et le CPU par quatre (1,22 Go par jour, 37 Go sur 30 jours), mais ne réduit pas le nombre de séries actives ni la mémoire du head. Réduire la cardinalité agit sur les trois à la fois ; allonger l'intervalle n'agit que sur les échantillons.

Une requête coûte proportionnellement au nombre de séries balayées et au nombre de points dans la plage. Une requête sur 1 000 séries en `[5m]` avec un scrape de 15 s lit environ `1 000 × 20 = 20 000` échantillons ; la même requête en `[30d]` en lit `1 000 × 172 800 = 172,8 millions`, soit 8 640 fois plus. C'est pourquoi une plage de 30 jours sur un panneau de dashboard ou dans une règle évaluée chaque minute peut saturer le moteur sans qu'aucune métrique n'ait augmenté. Avant de tuner, écrivez la formule et mesurez la ligne de base ; après, mesurez le même indicateur.

## 8.1 Diagnostiquer avant de tuner

Commencez par un inventaire des signaux de la plateforme elle-même :

| Composant | Métriques clés | Question |
|---|---|---|
| **Prometheus** | `prometheus_tsdb_head_series`, `prometheus_tsdb_head_samples_appended_total`, `prometheus_tsdb_blocks_loaded`, `prometheus_tsdb_compaction_duration_seconds`, `prometheus_target_scrapes_exceeded_sample_limit_total` | Combien de séries, samples, blocs, échecs ? |
| **Scrapes** | `up`, `scrape_duration_seconds`, `scrape_samples_scraped`, `scrape_series_added`, `prometheus_target_scrape_pool_sync_total` | Quelles cibles coûtent cher ou échouent ? |
| **Requêtes** | `prometheus_http_request_duration_seconds`, `prometheus_engine_query_duration_seconds`, `prometheus_rule_evaluation_duration_seconds` | Quelles requêtes/règles sont lentes ? |
| **Remote write** | `prometheus_remote_storage_queue_highest_sent_timestamp_seconds`, `prometheus_remote_storage_samples_pending`, `prometheus_remote_storage_failed_samples_total` | La file retarde-t-elle ou perd-elle des données ? |
| **OTel Collector** | `otelcol_process_runtime_heap_alloc_bytes`, `otelcol_exporter_queue_size`, `otelcol_exporter_send_failed_*`, `otelcol_processor_refused_*` | Le collecteur sature-t-il ? |
| **Loki/Tempo** | ingestion rate, chunk flush, querier latency, cache hit, discards | Le stockage et les requêtes tiennent-ils ? |

Les outils d'audit complètent : `/api/v1/status/tsdb` (Prometheus), `promtool tsdb analyze`, `promtool query`, les dashboards de coût par namespace/tenant, et l'analyse des séries par métrique. Cherchez d'abord les **top contributeurs** : souvent quelques métriques (histogrammes, métriques d'infrastructure avec des labels de pod) représentent la majorité des séries. Une baisse de 30 % des séries peut améliorer la mémoire, la compaction et les requêtes simultanément.

### 8.1.1 Lire les signaux internes sans se tromper de cause

Une hausse régulière de `prometheus_tsdb_head_series` sans hausse proportionnelle du trafic signale une fuite de cardinalité : un label contient un identifiant, un pod est recréé avec un nouveau nom à chaque déploiement, ou une route non normalisée génère une valeur par URL. À l'inverse, un `scrape_samples_scraped` élevé sur une seule cible désigne un exportateur bavard ; vérifiez `scrape_series_added` : une cible qui ajoute des milliers de séries à chaque scrape est souvent le vrai coupable. Une cible qui dépasse une limite de taille ou échoue fait passer `up` à 0 et augmente `scrape_duration_seconds` ; regardez aussi `prometheus_target_scrapes_exceeded_sample_limit_total` et les erreurs de scrape, car une scrape échouée vaut mieux que des trous silencieux.

Pour une lenteur de requête, distinguez le coût du moteur (`prometheus_engine_query_duration_seconds`), le nombre de requêtes concurrentes, la charge des règles (`prometheus_rule_evaluation_duration_seconds`) et la contention d'écriture ou de compaction (`prometheus_tsdb_compaction_duration_seconds`, latence du WAL sur disque). Un disque lent ne fait pas seulement ralentir les requêtes : au redémarrage, le rejeu du WAL peut prendre minutes, et pendant une panne de remote write, le WAL s'accumule même si la rétention supprime les vieux blocs. Surveillez l'espace disque et la profondeur de file autant que le CPU.

Côté collecteur OTel, `otelcol_processor_refused_*` et les refus du `memory_limiter` indiquent une protection qui fonctionne mais qui perd du signal ; `otelcol_exporter_queue_size` et `otelcol_exporter_send_failed_*` indiquent que l'aval ne suit pas. Un conteneur collecteur limité en mémoire peut être tué par l'OOM avant que le `memory_limiter` n'agisse si ses seuils sont mal alignés sur la limite du conteneur. Un collecteur qui redémarre vide les files en mémoire : préférez une file persistante ou acceptez explicitement la perte, et corrigez d'abord la cause. Le bon ordre de diagnostic est toujours : symptôme, cible, collecteur, stockage et I/O, requête ; ajouter du CPU en premier masque souvent le problème sans le résoudre.

```text
Symptôme (lenteur, OOM, coût, perte de données)
   │
   ├─ head_series monte sans trafic ──► label identifiant / pod recréé / URL brute
   ├─ une seule cible scrape beaucoup ──► exportateur bavard, sample_limit, filtre source
   ├─ requête lente ──► plage, regex, cardinalité, règles concurrentes, disque WAL
   ├─ remote write en retard ──► backend, file, débit, retries ; ne pas agrandir sans borne
   └─ collecteur OTel saturé ──► memory_limiter, file, CPU, fichiers persistants
                                   │
                                   ▼
                     corriger la source avant d'ajouter du CPU/RAM
```

## 8.2 Réduire la cardinalité et le volume

Les leviers, par ordre d'efficacité :

1. **Supprimer les labels à forte cardinalité** des métriques : `user_id`, `trace_id`, `request_id`, `url` brute, `message`, `pod_ip`, `container_id` (si non nécessaire). Remplacez par des labels à faible cardinalité (`route`, `status_class`, `region`, `service`).
2. **Supprimer les métriques inutiles** à l'ingestion avec `metric_relabel_configs` : métriques de debug, métriques dupliquées par un middleware, métriques d'infrastructure non utilisées. Vérifiez dans les dashboards, alertes et règles avant de supprimer.
3. **Réduire les buckets d'histogrammes** : choisissez des buckets utiles pour les SLO (par exemple 100 ms, 250 ms, 500 ms, 1 s, 2 s, 5 s) au lieu de 30 buckets par défaut. Envisagez les histograms natifs si votre version et votre stockage les supportent.
4. **Réduire la fréquence de scrape** pour les métriques lentes et les environnements de test ; utilisez des jobs dédiés et des `scrape_interval` par cible.
5. **Filtrer les labels inutiles** avec `labeldrop`/`labelkeep` ; attention aux collisions et aux jointures PromQL qui dépendent de labels stables.
6. **Agréger à la source** pour les métriques très cardinales : l'application peut exposer des compteurs par route normalisée plutôt que par URL complète ; un collector peut agréger certains signaux.
7. **Éviter les métriques dérivées redondantes** : pas besoin d'exporter `bytes_total`, `KB_total` et `MB_total` ; la conversion se fait à la requête.
8. **Échantillonner logs et traces** selon la valeur : conserver toutes les erreurs et les traces lentes, échantillonner les succès.

```yaml
metric_relabel_configs:
  - source_labels: [__name__]
    regex: "go_gc_duration_seconds|go_memstats_.*"
    action: drop
  - regex: "user_id|request_id|trace_id|url"
    action: labeldrop
```

Attention : supprimer un label utilisé par une alerte ou une jointure casse silencieusement une règle ; ajoutez des tests PromQL et vérifiez les erreurs d'évaluation. `metric_relabel_configs` s'applique après le scrape, donc le coût de collecte et de transfert existe encore ; pour les exporters qui produisent énormément de données, filtrez aussi à la source ou via `params`/configuration de l'exportateur.

### 8.2.1 Ce que coûte vraiment une suppression de label ou de métrique

La différence entre filtrer à la source et filtrer avec `metric_relabel_configs` est une différence de moment. À la source, l'exportateur n'émet pas la métrique ou le label : le réseau, le parsing, la mémoire de scrape et l'ingestion baissent tous ensemble. Dans `metric_relabel_configs`, Prometheus a déjà reçu et parsé le texte Prometheus, puis supprime l'échantillon avant de l'écrire ; on économise le stockage et la cardinalité en mémoire, pas la bande passante ni le coût de parsing. Pour un exportateur qui expose 20 000 séries dont 18 000 inutiles, le relabeling central est rapide à déployer et à faire évoluer, mais il ne dispense pas de réduire la source quand le scrape lui-même devient trop lourd.

La suppression d'un label peut casser une jointure sans produire d'erreur visible. Par exemple, une règle qui fait `rate(http_requests_total[5m]) * on(instance) group_left(team) service_info` renvoie un résultat vide si `instance` a été supprimé, et une alerte `sum(rate(...)) == 0` ne se déclenche pas si la série a disparu : elle ne voit pas un zéro, elle ne voit rien. Les dashboards affichent « No data » au lieu d'une erreur, ce qui peut passer pour une absence de trafic. Ajoutez des alertes sur `absent()` pour les signaux critiques, testez les règles avec `promtool test rules`, et vérifiez les dashboard et alertes qui référencent le label avant de le retirer. Rappelez-vous aussi que les anciennes séries restent en mémoire et sur disque jusqu'à leur expiration ou la rétention : une suppression à l'ingestion soulage immédiatement les nouveaux échantillons, mais met des heures ou des jours à libérer la mémoire et le disque.

Le calcul de cardinalité se fait par produit, pas par intuition. Une métrique avec 3 services, 2 méthodes, 3 codes et 2 000 valeurs de `user_id` produit `3 × 2 × 3 × 2 000 = 36 000` séries ; à 3,5 Ko par série active, cela représente environ 126 Mo pour une seule métrique. Avec un million de valeurs de `user_id`, on atteint `3 × 2 × 3 × 1 000 000 = 18 millions` de séries théoriques, soit environ 63 Go de head avant même les buckets et les autres métriques : le processus meurt bien avant d'avoir tout stocké. Pour les histogrammes, un histogramme à `N` bornes expose `N + 1` séries de bucket (le `+Inf` inclus) plus `_sum` et `_count`, soit `N + 3` séries par combinaison de labels ; passer de 14 à 7 bornes fait passer 17 séries à 10, soit environ 41 % de séries en moins. Attention toutefois : modifier les bornes change les quantiles calculés et peut créer une transition visible sur les périodes qui chevauchent l'ancien et le nouveau découpage. Choisissez les bornes autour des seuils du SLO, gardez le bucket `+Inf`, et ne retirez jamais un label sans avoir vérifié ses consommateurs dans les règles, les jointures et les dashboards.

> **En production : hedge fund** : une explosion de cardinalité pendant l'ouverture des marchés peut saturer le TSDB au moment où les dashboards de risque sont consultés. Plafonnez les séries par équipe et par métrique, testez les nouveaux labels en préproduction avec un volume réaliste, et gardez une alerte sur `head_series` et sur la profondeur de file remote write. Ne supprimez jamais un label de jointure sans avoir testé les règles et alertes qui l'utilisent.

## 8.3 Tuner Prometheus, le stockage et les collecteurs

**Prometheus/TSDB** : dimensionnez le disque pour la rétention et la compaction, pas seulement pour les données brutes ; gardez de l'espace libre (souvent 20–30 %), surveillez la latence de compaction et le WAL. Activez la compression WAL si disponible, ajustez `--storage.tsdb.retention.time` et/ou `size`, et limitez les séries par cible (`sample_limit`) pour éviter qu'un exportateur défaillant ne fasse exploser la mémoire. Ne placez pas le TSDB sur un partage réseau lent ; privilégiez un disque local SSD/NVMe. Évitez le swap pour les processus Prometheus.

Pour un **remote write** soutenu, augmentez progressivement le nombre de shards et la taille de file, mais mesurez la latence et la mémoire : une file trop grande retarde la détection de perte et consomme de la RAM. Vérifiez la compression, le batching, les timeouts, la capacité du backend et les limites de débit. Un backend qui répond 429 ou 5xx en rafale doit être protégé par un retry avec backoff et une alarme sur la profondeur de file. Ne masquez pas une incapacité durable du backend en augmentant indéfiniment la file.

**OpenTelemetry Collector** : l'ordre des processeurs compte. `memory_limiter` doit être placé au début du pipeline pour refuser ou mettre en pause avant la saturation mémoire ; `batch` regroupe les données avant l'export ; `tail_sampling` doit être sur une passerelle qui voit la trace complète, pas sur un agent qui ne voit qu'une partie. Configurez `sending_queue` et `retry` avec des limites, activez la file persistante si vous devez survivre à un redémarrage, et surveillez les métriques internes du collecteur.

```yaml
processors:
  memory_limiter:
    check_interval: 1s
    limit_mib: 1024
    spike_limit_mib: 256
  batch:
    send_batch_size: 8192
    timeout: 5s
exporters:
  prometheusremotewrite:
    endpoint: https://metrics.example/api/v1/write
    tls:
      insecure: false
    headers:
      Authorization: "Bearer ${env:METRICS_TOKEN}"
    sending_queue:
      enabled: true
      queue_size: 5000
    retry_on_failure:
      enabled: true
      max_elapsed_time: 300s
service:
  pipelines:
    metrics:
      receivers: [otlp, prometheus]
      processors: [memory_limiter, batch]
      exporters: [prometheusremotewrite]
```

**Loki** : les labels doivent rester très peu cardinaux ; utilisez les métadonnées structurées ou le corps du log pour les identifiants. Ajustez la taille des chunks, le compactor, la rétention et les caches ; limitez les requêtes parallèles et les plages par utilisateur. **Tempo/Jaeger** : réduisez la taille des traces (attributs inutiles), échantillonnez, ajustez la rétention et la compaction ; attention aux traces géantes qui coûtent cher à ingérer et à requêter.

**Système** : vérifiez le DNS et la résolution des cibles, la bande passante, le MTU, les limites de fichiers ouverts, les IOPS et la contention CPU. Un collecteur qui partage son nœud avec une charge applicative saturée peut perdre des données même avec une configuration correcte : isolez-le ou donnez-lui des limites de ressources adaptées.

### 8.3.1 Dimensionner la mémoire, les files et les passerelles OTel

Pour Prometheus, la mémoire du head block est le poste le plus sensible : 1 million de séries à 3,5 Ko pèsent environ 3,5 Go, avant les buffers de requête, la compaction et le surcoût du runtime. Un nœud conçu pour 2 millions de séries doit donc prévoir bien plus que 7 Go de limite conteneur, et un OOMKill pendant une requête lourde coûte un redémarrage et un rejeu de WAL. Le disque a un piège analogue avec le remote write : quand le backend ralentit, les échantillons restent dans le WAL et la file d'envoi même si les vieux blocs sont supprimés par la rétention. Avec 1 million de séries scrapées toutes les 15 s, le débit est de 66 667 échantillons par seconde ; si le backend n'accepte que 20 000 échantillons par seconde, l'arriéré augmente de 46 667 par seconde. Une file de 5 millions d'échantillons se remplit en 107 secondes, et la métrique `queue_highest_sent_timestamp_seconds` retarde alors de plusieurs minutes. Augmenter la file sans bornes ne résout rien : cela retarde la détection de la perte et consomme la mémoire.

Pour l'OpenTelemetry Collector, `memory_limiter` avec `limit_mib: 1024` et `spike_limit_mib: 256` fixe une limite souple autour de 768 Mio et une limite dure à 1 024 Mio ; la limite du conteneur doit rester au-dessus de 1 024 Mio pour laisser de la marge au runtime et éviter l'OOMKill avant le déclenchement du limiteur. Le processeur `batch` garde les données en mémoire jusqu'à 8 192 éléments ou 5 secondes, et une file de 5 000 lots peut retenir beaucoup de données en cas de panne aval ; `max_elapsed_time: 300s` plafonne les retries puis abandonne les données, ce qui est préférable à une croissance infinie mais doit être alerté. Vérifiez les métriques de refus et de perte, et activez une file persistante si la survie à un redémarrage est exigée.

Le `tail_sampling` a une contrainte d'architecture : il doit voir tous les spans d'une trace pour décider. Sur une passerelle OTel unique, cela se dimensionne facilement ; sur plusieurs réplicas derrière un load balancer naïf, les spans d'une même trace sont dispersés et chaque réplica décide sur un fragment, ce qui produit des traces incomplètes ou des décisions incohérentes. Utilisez un exportateur de type load balancing qui route par `trace_id`, ou une seule passerelle avec suffisamment de mémoire. Le tampon de décision se chiffre : à 5 000 traces par seconde, 20 spans de 500 octets et 30 secondes d'attente, il faut environ `5 000 × 30 × 20 × 500 = 1,5 Go` avant même le surcoût Go. Pour Loki et Tempo, les limites d'ingestion, la taille des chunks et la longueur maximale des requêtes protègent le backend ; un tenant qui interroge 30 jours de logs sans filtre peut monopoliser les queriers même si son volume ingéré est faible.

## 8.4 Optimiser les requêtes et les dashboards

Les requêtes coûteuses sont souvent dues à des plages trop larges, des regex non ancrées, des jointures inutiles, des agrégations après filtrage tardif ou des dashboards qui interrogent trop de séries. Optimisez dans cet ordre : **réduire la plage**, **filtrer tôt avec des labels indexés**, **agréger tôt**, **pré-calculer avec des recording rules**, **mettre en cache** au niveau de Grafana ou du moteur de requête.

```promql
# Moins efficace : regex large sur une métrique cardinale, puis agrégation
sum by (service) (rate(http_requests_total{path=~".*"}[30d]))

# Plus efficace : filtre précis, agrégation par label maîtrisé, fenêtre adaptée
sum by (service) (rate(http_requests_total{env="prod",code=~"5.."}[5m]))
```

Pour les dashboards : limitez les `max_data_points`, utilisez la résolution la plus grossière acceptable, évitez les panneaux qui recalculent la même requête, mutualisez les variables et préférez des `recording rules` pour les ratios et p95 stables. Pour les règles d'alerte, évitez les expressions qui scannent des jours d'historique toutes les minutes ; pré-calculez l'indicateur et évaluez sur une fenêtre courte.

Testez la performance avec un jeu de requêtes réaliste et une charge simultanée ; mesurez la latence p95/p99 et le coût CPU/mémoire par requête. Un dashboard qui met 30 secondes à s'afficher pendant un incident est un dashboard qui ne sera pas utilisé. Documentez les requêtes de référence et révisez-les lors des migrations de version.

### 8.4.1 Coût d'une requête, recording rules et méthode de test

Une fenêtre `rate(...[5m])` avec un scrape de 15 s contient environ 20 points par série ; une fenêtre `[1m]` n'en contient que 4 et peut produire des trous ou des variations si un scrape est manqué, tandis que `[1h]` en contient 240 et multiplie le travail par 12. La règle pratique est de choisir une fenêtre d'au moins quatre intervalles de scrape, et d'utiliser `$__rate_interval` côté Grafana pour que la fenêtre s'adapte au pas du graphique. Pour les quantiles, agrégez toujours les buckets par `le` avant `histogram_quantile` ; pour les ratios, agrégez numérateur et dénominateur séparément. Un panneau qui renvoie 5 000 séries au navigateur coûte aussi cher à rendre qu'à interroger : agrégation par service, route ou code, et `max_data_points` bornent la charge.

Les recording rules déplacent ce calcul hors des requêtes interactives. Par exemple :

```yaml
groups:
  - name: http
    interval: 30s
    rules:
      - record: service:http_errors:ratio5m
        expr: |
          sum by (service) (rate(http_requests_total{code=~"5.."}[5m]))
          /
          sum by (service) (rate(http_requests_total[5m]))
```

Le dashboard lit alors une série agrégée par service au lieu de recalculer le ratio sur toutes les instances, et plusieurs panneaux ou alertes partagent le même résultat. Le prix est une latence d'évaluation (ici jusqu'à 30 s) et une série enregistrée supplémentaire par label : n'enregistrez pas une règle dont personne ne lit le résultat, et vérifiez qu'elle n'explose pas la cardinalité par un `by (...)` trop fin. Une règle en échec rend la série absente ou obsolète sans casser le dashboard ; surveillez les évaluations échouées et le temps d'évaluation.

Testez avec le corpus de requêtes réel des dashboards, pas avec trois requêtes de démonstration : rejouez les panneaux, les règles et les alertes sur une copie de données ou un environnement de charge, mesurez latence p95/p99, CPU, mémoire et séries scannées, puis comparez avant/après. Vérifiez aussi l'équivalence fonctionnelle (mêmes valeurs à la tolérance près pour les quantiles), déployez la recording rule avant de basculer les dashboards, et prévoyez un retour arrière. Une optimisation qui change discrètement un calcul de SLO ou de seuil d'alerte est un incident en préparation.

## 8.5 Atelier : Auditer la cardinalité et réduire le coût

**Objectif** : identifier les métriques qui explosent la cardinalité et proposer un plan de réduction mesurable.

Le script suivant modélise le nombre de séries produites par quelques métriques à partir du produit des cardinalités de leurs labels. Il n'utilise pas de données réelles : remplacez les listes par vos valeurs ou par les résultats de `count by (__name__)` sur votre Prometheus.

```python
metrics = {
    "http_requests_total": {
        "service": ["api", "web", "search"],
        "method": ["GET", "POST"],
        "code": ["200", "404", "500"],
        "user_id": [f"u{i}" for i in range(2000)],
    },
    "http_request_duration_seconds_bucket": {
        "service": ["api", "web", "search"],
        "le": ["0.1", "0.25", "0.5", "1", "2", "5", "+Inf"],
        "route": ["/", "/search", "/product", "/cart"],
    },
    "container_cpu_usage_seconds_total": {
        "namespace": ["prod", "staging"],
        "pod": [f"pod-{i}" for i in range(400)],
        "container": ["app", "sidecar"],
    },
}

from math import prod

def series_count(labels):
    return prod(len(v) for v in labels.values())

total = 0
rows = []
for name, labels in metrics.items():
    n = series_count(labels)
    total += n
    biggest = max(((k, len(v)) for k, v in labels.items()), key=lambda item: item[1])
    rows.append((n, name, biggest[0], biggest[1]))

print(f"series_totales={total}")
for n, name, label, card in sorted(rows, reverse=True):
    print(f"{name}: {n} series (label dominant {label}={card})")

fixed = dict(metrics["http_requests_total"])
fixed.pop("user_id")
new_total = total - series_count(metrics["http_requests_total"]) + series_count(fixed)
print(f"series_apres_suppression_user_id={new_total}")
print(f"reduction={(1 - new_total / total) * 100:.1f}%")
```

**Lecture pas à pas du script** : chaque métrique est décrite par les valeurs possibles de ses labels ; `series_count` multiplie les cardinalités, car chaque combinaison crée une série ; `total` additionne les trois métriques et `rows` identifie le label dominant. `fixed` copie la définition de `http_requests_total` puis retire `user_id` : la comparaison montre le poids d'un seul label à forte cardinalité. Le script suppose que les labels sont indépendants et ne modèle pas les buckets d'histogramme ni les séries désactivées ; remplacez les listes par vos valeurs réelles ou par les résultats de `count by (__name__)`.

**Travail demandé** :

1. Identifiez la métrique dominante et le label responsable. Que se passe-t-il si `user_id` a 1 million de valeurs ?
2. Proposez une refonte : quel label garder, où déplacer l'identifiant utilisateur, comment conserver la capacité de diagnostic ?
3. Écrivez les requêtes PromQL d'audit : top 10 des métriques par nombre de séries, top 10 des labels cardinaux, séries ajoutées par cible sur 1 heure.
4. Choisissez trois réglages de tuning (scrape, buckets, rétention, file remote write, batch OTel) et estimez leur impact sur le disque, la mémoire et la latence. Comment vérifiez-vous l'impact après déploiement ?
5. Rédigez un plan de migration en trois étapes avec rollback et métriques de succès.

**Résultat attendu** (modèle ci-dessus) : `series_totales=37684` ; `http_requests_total` domine avec 36 000 séries à cause de `user_id` (2 000 × 3 × 2 × 3), devant `container_cpu_usage_seconds_total` (1 600 séries) et `http_request_duration_seconds_bucket` (84 séries) ; après suppression de `user_id`, `series_apres_suppression_user_id=1702` et `reduction=95.5%`. Remplacez ces valeurs par vos données réelles : l'ordre de grandeur et la méthode priment.

> **Erreur de débutant** : supprimer un label ou une métrique sans vérifier ses consommateurs, puis interpréter un « No data » comme une absence de trafic. Ajoutez des alertes `absent()`, testez les règles avec `promtool`, et comparez les indicateurs avant/après sur une période de référence.

### Dépannage

- Une baisse de cardinalité qui ne se voit pas dans `head_series` peut venir de séries « stale » qui mettent du temps à expirer ; vérifiez aussi `scrape_series_added`.
- Un collecteur qui perd des données malgré une file vide peut être limité par le CPU, le disque ou l'exportateur ; regardez `otelcol_exporter_send_failed_*` et les refus de `memory_limiter`.
- Après une suppression de label, vérifiez les alertes et dashboards : une règle qui référence un label supprimé renvoie un résultat vide sans erreur explicite.

## 8.6 Quiz

1. Pourquoi la cardinalité est-elle le premier levier de tuning ?
2. Quelle différence entre `labeldrop` dans `metric_relabel_configs` et ne pas exposer le label à la source ?
3. Pourquoi `memory_limiter` doit-il être placé avant `batch` dans un collecteur ?
4. Quels risques présente une file remote write très grande ?
5. Comment vérifier qu'une suppression de métrique n'a pas cassé une alerte ?

> **À retenir**
> Tuner, c'est **mesurer, réduire, puis dimensionner**. La meilleure optimisation est souvent de supprimer un label inutile ou un scrape trop fréquent, pas d'acheter du CPU. Chaque changement de configuration doit être versionné, testé sur des données réalistes et accompagné d'un indicateur de succès et d'un rollback.
<!-- DETAIL:FIN -->
