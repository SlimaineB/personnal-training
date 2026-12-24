# Module 8 — Tuning et performance de la plateforme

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

## 8.5 Atelier — Auditer la cardinalité et réduire le coût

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

**Travail demandé** :

1. Identifiez la métrique dominante et le label responsable. Que se passe-t-il si `user_id` a 1 million de valeurs ?
2. Proposez une refonte : quel label garder, où déplacer l'identifiant utilisateur, comment conserver la capacité de diagnostic ?
3. Écrivez les requêtes PromQL d'audit : top 10 des métriques par nombre de séries, top 10 des labels cardinaux, séries ajoutées par cible sur 1 heure.
4. Choisissez trois réglages de tuning (scrape, buckets, rétention, file remote write, batch OTel) et estimez leur impact sur le disque, la mémoire et la latence. Comment vérifiez-vous l'impact après déploiement ?
5. Rédigez un plan de migration en trois étapes avec rollback et métriques de succès.

**Résultat attendu** (modèle ci-dessus) : `series_totales=37684` ; `http_requests_total` domine avec 36 000 séries à cause de `user_id` (2 000 × 3 × 2 × 3), devant `container_cpu_usage_seconds_total` (1 600 séries) et `http_request_duration_seconds_bucket` (84 séries) ; après suppression de `user_id`, `series_apres_suppression_user_id=1702` et `reduction=95.5%`. Remplacez ces valeurs par vos données réelles : l'ordre de grandeur et la méthode priment.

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
