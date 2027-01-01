# Annexe D : Aide-mémoire commandes, PromQL et configuration

<!-- ESSENTIEL:DEBUT -->
## En bref

Règles de fenêtre : avec un scrape de 15 s, utilisez au moins `[1m]` pour un `rate`, souvent `[5m]` pour des alertes stables. Pour un SLO de 30 jours, une fenêtre brute `[30d]` coûte cher : préférez des recording rules agrégées. metric_relabel_configs:
  - source_labels: [__name__]
    regex: "go_.*|process_.*|promhttp_.*"
    action: drop
  - regex: "user_id|request_id|trace_id|url|pod_ip"
    action: labeldrop
```

## Parcours du chapitre

- D.1 PromQL essentiel
- D.2 Relabeling et filtrage
- D.3 Configuration Prometheus minimale
- D.4 Alertmanager
- D.5 OpenTelemetry Collector
- D.6 Outils en ligne de commande
- D.7 Formules utiles
- D.8 Sources de métriques internes à surveiller
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## D.1 PromQL essentiel

```promql
# Débit par seconde d'un counter (gère les resets)
rate(metric_total[5m])
increase(metric_total[1h])
irate(metric_total[5m])
delta(gauge_metric[10m])

# Agrégations
sum by (service) (rate(http_requests_total[5m]))
avg without (instance) (node_load1)
topk(5, sum by (service) (rate(http_requests_total[5m])))

# Ratio d'erreurs correct (agrégation des compteurs avant division)
sum(rate(http_requests_total{code=~"5.."}[5m]))
/
sum(rate(http_requests_total[5m]))

# p95 d'un histogramme
histogram_quantile(0.95,
  sum by (le) (rate(http_request_duration_seconds_bucket[5m])))

# Absence de données / cible en panne
absent(up{job="api"} == 1)
up{job="api"} == 0

# Audit de cardinalité
count by (__name__) ({__name__=~".+"})
topk(10, count by (__name__) ({__name__=~".+"}))
topk(10, count by (user_id) (http_requests_total))

# Filtre temporel et décalage
http_requests_total @ 1700000000
http_requests_total offset 1h

# Comparaison avec seuil sur un débit (compteur via rate)
rate(http_requests_total[5m]) > 0.5

# Comparaison d'une durée issue d'un histogramme
histogram_quantile(0.95, sum by (le, service) (rate(http_request_duration_seconds_bucket[5m]))) > 0.5
```

Règles de fenêtre : avec un scrape de 15 s, utilisez au moins `[1m]` pour un `rate`, souvent `[5m]` pour des alertes stables. Pour un SLO de 30 jours, une fenêtre brute `[30d]` coûte cher : préférez des recording rules agrégées.

## D.2 Relabeling et filtrage

```yaml
relabel_configs:
  - source_labels: [__meta_kubernetes_pod_label_app]
    target_label: service
  - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
    action: keep
    regex: "true"
  - source_labels: [__address__]
    regex: "(.+):(.+)"
    target_label: __address__
    replacement: "${1}:9100"

metric_relabel_configs:
  - source_labels: [__name__]
    regex: "go_.*|process_.*|promhttp_.*"
    action: drop
  - regex: "user_id|request_id|trace_id|url|pod_ip"
    action: labeldrop
```

`relabel_configs` modifie les cibles avant le scrape ; `metric_relabel_configs` filtre ou modifie les métriques après le scrape, avant ingestion.

## D.3 Configuration Prometheus minimale

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    cluster: prod-eu
    replica: "1"

rule_files:
  - /etc/prometheus/rules/*.yml

alerting:
  alertmanagers:
    - static_configs:
        - targets: ["alertmanager:9093"]

scrape_configs:
  - job_name: prometheus
    static_configs:
      - targets: ["localhost:9090"]
  - job_name: node
    static_configs:
      - targets: ["node-1:9100", "node-2:9100"]
```

Options utiles (à adapter à la version) : `--storage.tsdb.path`, `--storage.tsdb.retention.time`, `--storage.tsdb.retention.size`, `--web.enable-lifecycle`, `--enable-feature=exemplar-storage`, `--web.config.file` pour TLS/authentification.

## D.4 Alertmanager

```bash
amtool alert query
amtool silence query
amtool silence add --alertmanager.url=http://alertmanager:9093 \
  --author="sre" --comment="maintenance" --duration=2h \
  alertname=~"Disk.*" service="node"
amtool config routes test --config.file=alertmanager.yml \
  --verify.receivers=pager severity=page service=api
amtool check-config alertmanager.yml
```

```yaml
receivers:
  - name: pager
    webhook_configs:
      - url: https://pager.example/webhook
        send_resolved: true
  - name: ticket
    webhook_configs:
      - url: https://tickets.example/webhook
route:
  receiver: ticket
  group_by: [alertname, service]
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
  routes:
    - matchers: [severity="page"]
      receiver: pager
```

## D.5 OpenTelemetry Collector

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318
  prometheus:
    config:
      scrape_configs:
        - job_name: api
          scrape_interval: 15s
          static_configs:
            - targets: ["api:8080"]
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

## D.6 Outils en ligne de commande

```bash
# Vérifier et tester des règles Prometheus
promtool check rules rules.yml
promtool test rules tests.yml
promtool tsdb analyze /var/lib/prometheus/data

# Interroger l'API Prometheus
curl -s 'http://localhost:9090/api/v1/query?query=up'
curl -s 'http://localhost:9090/api/v1/status/tsdb' | jq
curl -s 'http://localhost:9090/api/v1/label/__name__/values' | jq '.data | length'

# Loki (logcli)
logcli --addr=http://loki:3100 labels
logcli --addr=http://loki:3100 query '{app="orders-api"} |= "timeout"' --since=1h

# TraceQL (Tempo) : spans en erreur d'un service
# { resource.service.name = "orders-api" && status = error }
```

## D.7 Formules utiles

- **Budget d'erreur en requêtes** : `total_requetes × (1 − SLO)`.
- **Burn rate** : `taux_erreur_observe / (1 − SLO)`.
- **Budget consommé sur une fenêtre** : `burn_rate × duree_fenetre / duree_slo`.
- **Séries actives** : `Σ (produit des cardinalités des labels)` pour chaque métrique.
- **Échantillons par jour** : `series_actives × 86400 / scrape_interval_secondes`.
- **Disque estimé** : `echantillons × retention × octets_par_echantillon × (1 + marge_WAL_index)`.
- **Mémoire Prometheus (ordre de grandeur)** : `series_actives × quelques Ko`, à mesurer sur votre version et votre charge.
- **Disponibilité composée (indicative)** : `Π disponibilité_dépendances` ; hypothèse d'indépendance souvent fausse, à utiliser avec prudence.

## D.8 Sources de métriques internes à surveiller

- Prometheus : `prometheus_tsdb_head_series`, `prometheus_tsdb_head_samples_appended_total`, `prometheus_tsdb_compaction_duration_seconds`, `prometheus_remote_storage_samples_pending`, `prometheus_remote_storage_failed_samples_total`, `prometheus_rule_evaluation_duration_seconds`.
- Scrapes : `up`, `scrape_duration_seconds`, `scrape_samples_scraped`, `scrape_series_added`.
- OTel Collector : `otelcol_process_runtime_heap_alloc_bytes`, `otelcol_exporter_queue_size`, `otelcol_exporter_send_failed_*`, `otelcol_processor_refused_*`.
- Alertmanager : `alertmanager_notifications_total`, `alertmanager_notifications_failed_total`, `alertmanager_alerts`, `alertmanager_silences`.
- Grafana : erreurs de requête, latence des datasources, nombre d'utilisateurs actifs.
<!-- DETAIL:FIN -->
