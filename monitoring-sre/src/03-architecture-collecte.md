# Module 3 — Architecture de collecte et stockage

> **Objectifs**
>
> - Décrire le pipeline complet : collecte, traitement, stockage, requête, visualisation et alerting.
> - Choisir entre pull, push, agent et passerelle selon le contexte réseau et de sécurité.
> - Concevoir une haute disponibilité Prometheus et une conservation longue durée avec Thanos, Mimir ou VictoriaMetrics.
> - Dimensionner stockage, mémoire et bande passante, puis tuner les collecteurs et le TSDB.
> - Réaliser le TP 3 : estimer les séries actives, le disque et la mémoire, puis écrire une configuration OpenTelemetry Collector.

**Durée** : 4 h · **Prérequis** : modules 1 et 2, réseau, fichiers YAML · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

Une plateforme d'observabilité est une **chaîne de traitement** : les sources produisent des signaux, des agents ou des exportateurs les exposent, des collecteurs les récupèrent ou les reçoivent, des processeurs les filtrent, les enrichissent ou les échantillonnent, un stockage les conserve, un moteur de requête les interroge, et des consommateurs (dashboards, alertes, API) les utilisent. Chaque étage a un coût, une latence et un mode de panne. Un collecteur saturé peut perdre des données sans que l'application soit en panne ; un stockage plein peut bloquer les écritures ; une requête trop large peut faire tomber le serveur de métriques au pire moment.

Le choix **pull** ou **push** est structurant. En pull, le serveur Prometheus découvre les cibles et vient lire leur endpoint `/metrics` ; il contrôle le rythme, détecte naturellement les cibles absentes (`up == 0`) et simplifie le débogage. En push, l'application ou un agent envoie ses données vers une passerelle ; c'est nécessaire pour les jobs batch, les réseaux sortants uniquement, les environnements où les cibles ne sont pas joignables, ou les données d'événements. Le push transfère la responsabilité de la livraison et du contrôle de cardinalité au client : il faut prévoir authentification, limite de débit, files d'attente et idempotence.

Un stockage de métriques n'est pas une base relationnelle. Prometheus stocke des séries temporelles dans des **blocs** immuables, avec un **WAL** pour les écritures récentes, puis compacte et nettoie selon la rétention. Les moteurs de longue durée (Thanos, Grafana Mimir, VictoriaMetrics) ajoutent l'object storage, la déduplication, le sharding ou la compression. Le **dimensionnement** se fait toujours à partir du nombre de séries actives, de la fréquence d'échantillonnage, de la rétention et des requêtes, pas seulement du nombre de machines.

La chaîne de collecte a un **budget de latence** qu'il faut savoir additionner. Une panne survenue à `t` n'est visible dans Prometheus qu'après le prochain scrape (jusqu'à 15 s), n'est évaluée par une règle d'alerte qu'à l'intervalle du groupe (30 s), puis doit rester active pendant `for` (2 min) avant qu'Alertmanager ne groupe et n'envoie la notification (`group_wait` 30 s) : le pire cas dépasse 3 minutes. On choisit donc où gagner ce temps : `for` court sur un signal peu bruité, règle plus fréquente pour les signaux critiques, `group_wait` plus bas pour les pages.

## 3.1 Collecte : pull, push, exporters et OpenTelemetry

Prometheus découvre les cibles via des configurations statiques ou du **service discovery** : Kubernetes (pods, services, endpoints, ingress), fichiers, DNS, Consul, EC2, Azure, GCP. Les **exporters** exposent des métriques d'infrastructure ou d'applications tierces (node_exporter, kube-state-metrics, postgres_exporter, blackbox_exporter). Les bibliothèques d'instrumentation exposent les métriques applicatives. Le serveur scrape chaque cible à intervalle régulier ; `scrape_timeout` doit être inférieur à `scrape_interval` et les endpoints doivent répondre vite.

```yaml
scrape_configs:
  - job_name: api
    scrape_interval: 15s
    scrape_timeout: 10s
    kubernetes_sd_configs:
      - role: pod
    relabel_configs:
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
        action: keep
        regex: "true"
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_path]
        target_label: __metrics_path__
        regex: (.+)
```

Le **Pushgateway** n'est pas un collecteur généraliste : il sert aux jobs batch qui ne vivent pas assez longtemps pour être scrapés, et il conserve la dernière valeur envoyée. Il ne faut pas l'utiliser comme relais pour des services permanents ni comme file d'attente : une valeur obsolète peut rester exposée indéfiniment. Pour les environnements multi-clients, préférez un agent qui pousse vers un endpoint authentifié avec des mécanismes de rétention et de contrôle d'accès.

Le mécanisme de découverte et de relabeling mérite d'être distingué de l'ingestion. Les `relabel_configs` s'appliquent **avant** le scrape : ils transforment les labels de la cible découverte (par exemple ne garder que les pods qui portent une annotation, remplacer l'adresse par un service, extraire un label `team`) et décident quelles cibles sont scrapées. Les `metric_relabel_configs` s'appliquent **après** le scrape, sur les échantillons reçus : ils suppriment des métriques ou des labels, mais seulement après avoir payé le coût réseau, le parsing et le risque de dépassement de `sample_limit`. Pour les exporteurs très bavards, filtrez donc d'abord dans l'exportateur ou par un paramètre, puis utilisez le relabeling en second filet. `honor_labels` contrôle qui gagne lorsqu'une métrique scrape porte déjà un label comme `job` ou `instance` : sans lui, Prometheus renomme le label entrant en `exported_*`, ce qui évite les collisions mais double parfois les séries. Enfin, une cible qui échoue n'est pas supprimée : `up` passe à 0 et `scrape_duration_seconds` augmente. Vérifiez `scrape_samples_scraped` et `scrape_series_added` : une cible qui émet 10 000 séries fait plus de dégâts qu'un scrape manqué.

L'**OpenTelemetry Collector** est un pipeline configurable avec quatre types de composants : `receivers` (réception OTLP, Prometheus, hostmetrics, filelog, etc.), `processors` (batch, memory_limiter, attributes, filter, transform, sampling), `exporters` (Prometheus remote write, OTLP, Loki, fichier, etc.) et `connectors` (relier des pipelines). On distingue l'agent (par nœud, proche des sources) et la passerelle (agrégation, authentification, traitement centralisé, multi-tenant). Le collecteur ne doit pas devenir un point unique de panne : déployez-le en DaemonSet ou en réplicas avec budgets de ressources et surveillance de ses propres métriques internes.

## 3.2 Stockage, haute disponibilité et longue durée

Prometheus local stocke les données dans des blocs de 2 heures par défaut, avec un WAL pour les écritures non compactées. La rétention locale (par temps ou par taille) limite l'espace disque ; le compactage fusionne les blocs et réduit l'index. Un disque lent fait augmenter la latence de scrape, le WAL et les requêtes ; utilisez un disque dédié avec de bonnes IOPS et surveillez `prometheus_tsdb_*`.

Pour la haute disponibilité, on déploie généralement deux Prometheus identiques qui scrapent les mêmes cibles, puis un composant de requête déduplique les séries (`--query.replica-label=replica`). Deux instances ne suffisent pas à garantir la continuité si le stockage est local et perdu : il faut aussi une copie longue durée ou une sauvegarde. Le **remote write** envoie les échantillons vers un stockage distant ; il faut surveiller la file d'attente, les échecs, la latence et la perte éventuelle.

| Solution longue durée | Points forts | Points d'attention |
|---|---|---|
| **Thanos** | Sidecar + object storage, query global, downsampling, déduplication | Plusieurs composants à exploiter (sidecar, store, query, compact, receive) |
| **Grafana Mimir** | Natif multi-tenant, horizontal, object storage, requêtes PromQL | Dimensionnement des ingesters, cache, limites par tenant |
| **VictoriaMetrics** | Compression élevée, simplicité d'exploitation, PromQL compatible | Vérifier les différences de comportement et de fonctions PromQL |
| **Prometheus + remote write managé** | Moins d'exploitation, intégration cloud | Coût, limites, dépendance fournisseur, confidentialité |

La **rétention par palier** consiste à conserver les métriques fines quelques jours ou semaines, puis des agrégats (downsampling) plus longtemps. On perd la capacité à investiguer un incident ancien à la seconde près, mais on garde les tendances de capacité et de SLO. Définissez la rétention par type de signal et par exigence légale ou métier, pas par défaut technique.

Le cycle de vie local aide à dimensionner. Les échantillons arrivent dans le head block en mémoire et sont écrits dans le WAL avant d'être scellés en blocs de 2 heures ; le compacteur fusionne ensuite les blocs anciens et supprime les marqueurs de suppression. Au redémarrage, Prometheus rejoue le WAL : un WAL sur disque lent rallonge donc le démarrage. La **déduplication** se fait au niveau de la requête, pas du stockage : deux Prometheus qui scrapent les mêmes cibles produisent deux séries identiques à un label `replica` près ; le moteur de requête (`--query.replica-label`) fusionne les séries en prenant la valeur la plus récente. Le **remote write** ajoute sa propre file : `prometheus_remote_storage_samples_pending` et l'écart entre `highest_sent_timestamp` et l'heure courante révèlent un backend lent ou un WAL qui se remplit.

Un ordre de grandeur concret : 1 million de séries actives scrapées toutes les 15 s produisent `1 000 000 / 15 ≈ 66 667` échantillons par seconde, soit 5,76 milliards par jour. À 1,7 octet compressé par échantillon, cela représente environ 9,8 Go par jour, près de 294 Go sur 30 jours avant index et marge. En mémoire, à environ 3,5 Ko par série active, le head block pèse plusieurs gigaoctets ; une requête qui agrège un million de séries ou un exportateur qui en ajoute 100 000 dégrade la latence bien avant de saturer le disque. Ces ratios expliquent pourquoi réduire la cardinalité ou allonger l'intervalle de scrape de 15 à 30 s divise le débit par deux sans changer une ligne de code applicatif.

## 3.3 Tuning, capacité et fiabilité du pipeline

Les leviers de tuning les plus efficaces sont, dans l'ordre : **réduire la cardinalité**, **réduire la fréquence de scrape inutile**, **filtrer à la source**, **enrichir sans exploser les labels**, puis **augmenter les ressources**. Ajouter du CPU ou de la RAM masque temporairement un problème de conception ; cela ne rend pas une requête `sum by (user_id)` soutenable.

- **Scrape** : 15–60 s selon le besoin ; ne scrapez pas toutes les 5 s des métriques de capacité qui changent lentement. Utilisez `metric_relabel_configs` pour supprimer les métriques inutiles ou les labels trop cardinaux **avant** l'ingestion.
- **Collecteur** : activez `memory_limiter` en premier, puis `batch` ; configurez les files (`sending_queue`) et les retries avec des limites ; évitez les processeurs qui multiplient les labels.
- **Prometheus** : surveillez le nombre de séries, la taille du WAL, la durée de compaction, les requêtes lentes, les scrapes échoués et le taux de samples rejetés. Un `scrape_samples_scraped` élevé par cible est un signal d'alerte de cardinalité.
- **Stockage** : prévoyez la croissance, l'IOPS, la latence et la politique de rétention ; testez la restauration et le compactage. Un disque à 80 % de remplissage doit déclencher une alerte de capacité.
- **Requêtes** : limitez les plages, utilisez des recording rules pour les dashboards fréquents, activez le cache si disponible, évitez les regex non ancrées et les jointures inutiles.

**Surveiller le monitoring** : chaque composant (Prometheus, Alertmanager, collecteur, Grafana, stockage long terme) doit exposer ses propres métriques et avoir des alertes de santé. Une plateforme d'observabilité silencieuse est souvent une plateforme en panne que personne ne voit. Le diagnostic suit toujours le même ordre : constater le symptôme (trou dans les graphiques, alertes manquantes), vérifier la cible (`up`, `scrape_duration_seconds`), puis le collecteur (CPU, mémoire, refus, files), puis le stockage (WAL, compaction, espace disque, latence d'écriture) et enfin la requête (fenêtre, cardinalité, timeout). Ne redémarrez pas un collecteur en boucle comme premier réflexe : un redémarrage vide la file et peut provoquer une perte définitive de données ; corrigez d'abord la cause (mémoire, disque, cible défaillante).

## 3.4 TP 3 — Dimensionner un pipeline et écrire un collecteur

**Objectif** : estimer les séries actives, le stockage et la mémoire, puis rédiger un pipeline OpenTelemetry Collector avec garde-fous.

Le script suivant calcule un ordre de grandeur à partir de nombres de cibles, de séries par cible, d'histogrammes, d'intervalle de scrape et de rétention. Il inclut une marge WAL/compression et une estimation mémoire.

```python
TARGETS = 300
SERIES_PER_TARGET = 80
HISTOGRAM_BUCKETS_PER_TARGET = 14
EXTRA_SERIES = 20000
SCRAPE_INTERVAL_S = 15
RETENTION_DAYS = 30
BYTES_PER_SAMPLE_COMPRESSED = 1.7
WAL_OVERHEAD = 0.25
BYTES_PER_ACTIVE_SERIES = 3500

active_series = TARGETS * (SERIES_PER_TARGET + HISTOGRAM_BUCKETS_PER_TARGET) + EXTRA_SERIES
samples_per_day = active_series * (86400 / SCRAPE_INTERVAL_S)
raw_bytes = samples_per_day * RETENTION_DAYS * BYTES_PER_SAMPLE_COMPRESSED
disk_bytes = raw_bytes * (1 + WAL_OVERHEAD)
memory_bytes = active_series * BYTES_PER_ACTIVE_SERIES

def human(n):
    for unit in ["B", "KB", "MB", "GB", "TB"]:
        if n < 1000 or unit == "TB":
            return f"{n:.1f} {unit}"
        n /= 1000
    return f"{n:.1f} TB"

print(f"series_actives={active_series}")
print(f"echantillons_par_jour={samples_per_day:.0f}")
print(f"disque_30j={human(disk_bytes)} memoire_estimee={human(memory_bytes)}")
print(f"scrape_samples_par_seconde={active_series / SCRAPE_INTERVAL_S:.0f}")
if active_series > 1_000_000:
    print("alerte=cardinalite_elevee")
else:
    print("alerte=ok")
```

**Travail demandé** :

1. Modifiez les paramètres pour simuler 1 000 cibles et 250 séries par cible ; quel est l'impact sur le disque et la mémoire ?
2. Écrivez un fichier `otel-collector.yaml` avec un receiver `prometheus` ou `otlp`, les processeurs `memory_limiter` et `batch`, et un exporter `prometheusremotewrite` (ou `otlp`) avec TLS et authentification par en-tête.
3. Ajoutez une configuration Prometheus qui scrape le collecteur lui-même et alerte si `otelcol_process_runtime_heap_alloc_bytes` dépasse 80 % de la limite mémoire.
4. Proposez une stratégie de rétention : métriques fines 15 jours, agrégats 180 jours, logs 30 jours. Où stockez-vous chaque palier ?

**Résultat attendu** (pour les paramètres initiaux) : `series_actives=48200`, `echantillons_par_jour=277632000`, `disque_30j=17.7 GB`, `memoire_estimee=168.7 MB`, `scrape_samples_par_seconde=3213`, `alerte=ok`. Ces chiffres sont des ordres de grandeur : la compression réelle, les labels, les index et les requêtes varient selon les données. En pratique, prévoyez au moins 50 % de marge et mesurez sur un environnement représentatif.

### Dépannage

- Si le disque explose, vérifiez d'abord `scrape_samples_scraped` par cible et les labels ajoutés par `metric_relabel_configs`, puis la rétention.
- Un collecteur qui redémarre en boucle est souvent tué par la mémoire : `memory_limiter` doit être placé avant les processeurs coûteux et dimensionné sous la limite du conteneur.
- Un remote write en erreur peut remplir le disque local : surveillez la file d'attente et la taille du WAL.

## 3.5 Quiz

1. Pourquoi le pull simplifie-t-il la détection d'une cible absente ?
2. Dans quels cas le Pushgateway est-il approprié, et quels sont ses risques ?
3. Quelle est la différence entre un agent et une passerelle OpenTelemetry Collector ?
4. Pourquoi la déduplication est-elle nécessaire avec deux Prometheus qui scrapent les mêmes cibles ?
5. Quels indicateurs surveillez-vous pour le monitoring lui-même ?

> **À retenir**
> Un pipeline fiable est **simple, limité et observable**. Réduisez la cardinalité et le volume avant d'ajouter des machines ; prévoyez la haute disponibilité à chaque étage critique ; et surveillez les collecteurs, le stockage et les files d'attente comme n'importe quel service de production.
