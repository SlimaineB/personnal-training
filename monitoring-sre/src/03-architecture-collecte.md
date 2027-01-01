# Module 3 : Architecture de collecte et stockage

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> Le pull simplifie la découverte et le débogage ; le push répond aux contraintes réseau et aux jobs batch, mais transfère la responsabilité de la livraison. Prometheus stocke en blocs immuables après un WAL en mémoire ; le dimensionnement part des séries actives, de l'intervalle et de la rétention. Réduire le volume à la source avant d'ajouter des ressources, et toujours connaître le budget de latence entre une panne et sa notification.

## 3. La construction mentale

![Carte du chapitre : Module 3 : Architecture de collecte et stockage](assets/parcours/03-architecture-collecte.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **3.1 Pull, push, exporters et OpenTelemetry**
- **3.2 Stockage, haute disponibilité et longue durée**
- **3.3 Tuning, capacité et fiabilité du pipeline**

## 4. Le mécanisme réel

### 3.1 Pull, push, exporters et OpenTelemetry

Une plateforme d'observabilité est une **chaîne de traitement** : les sources produisent des signaux, des exporters ou agents les exposent, des collecteurs les récupèrent ou les reçoivent, des processeurs les filtrent, les enrichissent ou les échantillonnent, un stockage les conserve, un moteur de requête les interroge, et des consommateurs (dashboards, alertes, API) les utilisent. Chaque étage a un coût, une latence et un mode de panne. Un collecteur saturé peut perdre des données sans que l'application soit en panne ; un stockage plein peut bloquer les écritures ; une requête trop large peut faire tomber le serveur de métriques au pire moment.

Le choix **pull** ou **push** structure l'architecture. En pull, Prometheus découvre les cibles via un fichier, DNS ou l'API Kubernetes, puis vient lire leur endpoint `/metrics` à intervalle régulier. Le serveur maîtrise le rythme et le timeout, détecte naturellement les cibles absentes (`up == 0`) et simplifie le débogage avec un simple appel HTTP. En push, l'application ou un agent envoie ses données vers une passerelle : c'est nécessaire pour les jobs batch, les réseaux sortants uniquement, les environnements où les cibles ne sont pas joignables, ou certaines données d'événements. Le push transfère au client la responsabilité de la livraison et du contrôle de cardinalité : il faut prévoir authentification, limite de débit, file d'attente et idempotence.

Le **Pushgateway** mérite une mise en garde. Il stocke la dernière valeur poussée par un job batch et la sert aux scrapes suivants, mais il ne convient pas à un service permanent : les valeurs restent visibles après l'arrêt du job et peuvent induire en erreur. Pour un job périodique, poussez à la fin du job avec un timestamp ou un label de run, et nettoyez les anciennes séries. Pour les métriques applicatives, préférez l'exposition pull ou un agent local.

Un **exporter** traduit les métriques d'un système tiers (base de données, serveur web, équipement réseau, système d'exploitation) au format Prometheus. Sa santé compte autant que celle de la cible : un exporter lent ou bloqué fait échouer le scrape et crée des trous. Surveillez `up`, la durée de scrape et les erreurs. Le **service discovery** fournit les cibles dynamiques et des labels temporaires (`__meta_*`) que le **relabeling** transforme ou filtre avant le scrape. Distinguez le relabeling de découverte (`relabel_configs`, avant le scrape) du **metric relabeling** (`metric_relabel_configs`, après le scrape et le parsing) : le second économise le stockage et la cardinalité, pas la bande passante ni le coût de parsing à la source.

**OpenTelemetry** standardise la collecte avec un pipeline `receivers → processors → exporters`. Un collecteur déployé en agent par nœud ou en passerelle centrale reçoit OTLP, filtre, enrichit, échantillonne et exporte vers un backend de métriques, de traces ou de logs. L'ordre des processeurs est critique : `memory_limiter` se place au début pour protéger la mémoire, `batch` regroupe avant l'export, et `tail_sampling` doit tourner sur une passerelle qui voit la trace complète, pas sur un agent qui n'en voit qu'un fragment. Un collecteur qui redémarre vide ses files en mémoire ; une file persistante ou une perte explicitement acceptée doit être un choix documenté.

### 3.2 Stockage, haute disponibilité et longue durée

Prometheus n'est pas une base relationnelle. Il stocke les échantillons récents dans un **head block** en mémoire alimenté par un **WAL** (journal d'écriture anticipée), puis les scelle en blocs immuables de deux heures qui sont compactés et supprimés selon la rétention. Le WAL est rejoué au redémarrage : un disque lent rallonge la reprise. Le compactage fusionne les blocs, réduit l'espace et consomme de l'IOPS. La rétention peut être exprimée en temps ou en taille ; dans tous les cas, il faut garder de l'espace libre pour la compaction et les pics.

La **haute disponibilité** de Prometheus repose souvent sur deux instances identiques qui scrapent les mêmes cibles. Elles produisent des séries en double, avec un label `replica` ; la **déduplication** se fait à la requête ou dans une couche de stockage de longue durée. Pour conserver les métriques au-delà de la rétention locale et interroger plusieurs clusters, on ajoute du **remote write** vers Thanos, Grafana Mimir ou VictoriaMetrics. Ces systèmes s'appuient sur du stockage objet, du sharding, de la compression et du **downsampling** (agrégats moins fins pour l'historique ancien). Le remote write introduit une file locale, des retries et un risque de perte ou de retard si le backend ne suit pas.

Le **dimensionnement** se calcule à partir du nombre de séries actives `S`, de l'intervalle de scrape `Δ` et de la rétention `R`. Le débit d'échantillons vaut `S / Δ` ; le disque approximatif `S × (86 400 / Δ) × 1,7 octet × R` ; la mémoire du head block environ `3 à 4 Ko` par série active. Avec 500 000 séries scrapées toutes les 15 secondes, on ingère environ 33 333 échantillons par seconde, soit 2,88 milliards par jour ; à 1,7 octet compressé, cela fait environ 4,9 Go par jour et 147 Go sur trente jours, avec un head de l'ordre de 1,75 Go. Passer à un scrape de 60 secondes divise le disque et le CPU par quatre (1,22 Go par jour, 37 Go sur trente jours), mais ne réduit ni le nombre de séries actives ni la mémoire du head. Réduire la cardinalité agit sur les trois à la fois.

La **latence de bout en bout** de la chaîne s'additionne. Une panne survenue à l'instant `t` n'est visible dans Prometheus qu'après le prochain scrape (jusqu'à 15 secondes), n'est évaluée par la règle qu'à l'intervalle du groupe (par exemple 30 secondes), puis doit rester active pendant `for` (par exemple deux minutes) avant qu'Alertmanager ne groupe et n'envoie la notification (`group_wait` 30 secondes). Le pire cas dépasse trois minutes. On choisit où gagner du temps : `for` plus court sur un signal peu bruité, règle plus fréquente pour les signaux critiques, `group_wait` réduit pour les pages. Ce budget de latence doit être connu avant de promettre un délai de détection à la direction.

### 3.3 Tuning, capacité et fiabilité du pipeline

Le tuning d'un pipeline suit une règle simple : réduire ce qui est collecté et stocké avant d'augmenter ce qui le traite. Les ressources sont finies et coûteuses ; une cardinalité mal maîtrisée, des scrapes trop fréquents, des logs verbeux et des traces non échantillonnées créent une demande qui croît plus vite que le trafic applicatif. Un plan de tuning commence par mesurer : nombre de séries actives, échantillons ingérés par seconde, taille et durée des blocs, latence de requête, profondeur des files, taux d'erreur des exports, coût par service. Sans ligne de base, on ne sait pas si une action a amélioré ou dégradé la situation.

Les **leviers de conception** sont connus. Supprimer les labels à forte cardinalité (`user_id`, `trace_id`, `request_id`, URL brute, `pod_ip`, `container_id` quand il n'est pas nécessaire) et les remplacer par des labels agrégés (`route`, `service`, `status_class`, `region`). Flitre les métriques inutiles avec `metric_relabel_configs`, en vérifiant d'abord qu'aucun tableau de bord, aucune alerte et aucune jointure ne les utilise. Réduire les buckets d'histogrammes aux seuils utiles du SLO. Allonger l'intervalle de scrape pour les métriques lentes ou les environnements de test. Agréger à la source pour les compteurs très cardinalux. Échantillonner logs et traces selon leur valeur, en conservant toutes les erreurs et les requêtes lentes.

Le **dimensionnement des files et des collecteurs** est un point de panne fréquent. Pour Prometheus, un million de séries à 3,5 Ko pèsent environ 3,5 Go de head, avant les buffers de requête et le runtime : un nœud prévu pour deux millions de séries doit être dimensionné bien au-delà de 7 Go. Côté remote write, si les nouvelles données arrivent à 66 667 échantillons par seconde et que le backend n'en accepte que 20 000, l'arriéré croît de 46 667 par seconde ; une file de 5 millions se remplit en 107 secondes. Augmenter la file sans borne retarde seulement la détection de la perte et consomme la mémoire. Surveillez la profondeur de file, le timestamp du dernier envoi et les erreurs du backend.

Pour OpenTelemetry Collector, `memory_limiter` fixe une limite souple et une limite dure qui doivent rester sous la limite du conteneur, avec une marge pour le runtime ; `batch` garde des données en mémoire jusqu'à un seuil de taille ou de temps ; `sending_queue` et `retry_on_failure` bornent les tentatives. Un collecteur tué par OOM avant que le limiteur n'agisse perd ses données ; un `max_elapsed_time` trop long retarde la détection d'une panne aval. Le `tail_sampling` exige une décision cohérente par trace : derrière un équilibreur naïf qui répartit les spans d'une même trace entre plusieurs réplicas, les décisions deviennent incohérentes et les traces incomplètes. Utilisez un exportateur qui route par `trace_id` ou une passerelle unique correctement dimensionnée.

Pour Loki et Tempo, les labels de flux doivent rester très peu cardinalux ; les identifiants vont dans le corps ou les métadonnées structurées. Limitez la taille des chunks, la rétention, le parallélisme des requêtes et les plages maximales par utilisateur. Pour tous les composants, isolez les collecteurs des charges applicatives saturées, surveillez disque, IOPS, DNS et fichiers ouverts, et testez les montées en charge. Un collecteur qui partage un nœud saturé peut perdre des données même avec une configuration correcte.

> **Piège : agrandir la file au lieu de corriger la cause.** Une file remote write ou OTel qui grossit signale un aval trop lent, une cardinalité excessive ou une panne réseau. Doubler la file achète du temps mais masque le problème et retarde l'alerte. Corrigez d'abord la source ou le backend, puis dimensionnez la file avec une borne et une alerte sur son remplissage.

## 5. L'application

**Objectifs du chapitre**

- Décrire le pipeline complet : collecte, traitement, stockage, requête, visualisation et alerting.
- Choisir entre pull, push, agent et passerelle selon le contexte réseau et de sécurité.
- Concevoir une haute disponibilité Prometheus et une conservation longue durée avec Thanos, Mimir ou VictoriaMetrics.
- Dimensionner stockage, mémoire et bande passante, puis tuner les collecteurs et le TSDB.
- Réaliser le TP 3 : estimer les séries actives, le disque et la mémoire, puis écrire une configuration OpenTelemetry Collector.

**Mise en pratique guidée**

- **3.4 TP 3 : Dimensionner un pipeline et écrire un collecteur** — estimer les séries actives, le stockage et la mémoire, puis rédiger un pipeline OpenTelemetry Collector avec garde-fous.

## 6. La vérification

1. Pourquoi le pull simplifie-t-il la détection d'une cible absente ?
2. Dans quels cas le Pushgateway est-il approprié, et quels sont ses risques ?
3. Quelle est la différence entre un agent et une passerelle OpenTelemetry Collector ?
4. Pourquoi la déduplication est-elle nécessaire avec deux Prometheus qui scrapent les mêmes cibles ?
5. Quels indicateurs surveillez-vous pour le monitoring lui-même ?

> **À retenir**
> Un pipeline fiable est **simple, limité et observable**. Réduisez la cardinalité et le volume avant d'ajouter des machines ; prévoyez la haute disponibilité à chaque étage critique ; et surveillez les collecteurs, le stockage et les files d'attente comme n'importe quel service de production.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Décrire le pipeline complet : collecte, traitement, stockage, requête, visualisation et alerting.
> - Choisir entre pull, push, agent et passerelle selon le contexte réseau et de sécurité.
> - Concevoir une haute disponibilité Prometheus et une conservation longue durée avec Thanos, Mimir ou VictoriaMetrics.
> - Dimensionner stockage, mémoire et bande passante, puis tuner les collecteurs et le TSDB.
> - Réaliser le TP 3 : estimer les séries actives, le disque et la mémoire, puis écrire une configuration OpenTelemetry Collector.

**Durée** : 4 h · **Prérequis** : modules 1 et 2, réseau, fichiers YAML · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 et 2 (types de métriques, PromQL), savoir lire un YAML et comprendre ce qu'est un conteneur, une adresse IP et un port.

| Terme | Définition | Piège associé |
|---|---|---|
| **Pull / push** | Le serveur va lire `/metrics` / le client envoie vers une passerelle | Push = responsabilité de livraison et de cardinalité côté client |
| **Scrape** | Requête HTTP périodique d'une cible par Prometheus | `scrape_timeout` doit être < `scrape_interval` |
| **Exporter** | Composant qui expose des métriques d'un système tiers | Un exporter lent fait échouer le scrape et crée des trous |
| **Service discovery** | Découverte dynamique des cibles (Kubernetes, DNS, fichiers) | Labels `__meta_*` temporaires à transformer |
| **Relabeling** | Réécriture/sélection des labels avant le scrape (`relabel_configs`) | `__address__`, `__metrics_path__` sont spéciaux |
| **Metric relabeling** | Filtrage après scrape (`metric_relabel_configs`) | Paie déjà réseau, parsing et `sample_limit` |
| **Pushgateway** | Stocke la dernière valeur poussée par un job batch | Ne convient pas à un service permanent ; valeurs périmées |
| **WAL** | Journal d'écriture anticipée des échantillons récents | Rejoué au redémarrage ; disque lent = démarrage lent |
| **Bloc TSDB** | Bloc immuable de 2 h compacté ensuite | La rétention et le compactage pilotent l'espace disque |
| **Remote write** | Envoi des échantillons vers un stockage long terme | File locale, retries et perte possible à surveiller |
| **Déduplication** | Fusion de deux copies d'une même série (`replica`) | Se fait souvent à la requête ou chez Mimir/Thanos |
| **Downsampling** | Agrégats moins fins pour l'historique long | Perd la résolution fine ancienne |
| **Collecteur OTel** | Pipeline `receivers → processors → exporters` | `memory_limiter` avant les processeurs coûteux |
| **Agent / passerelle** | Collecteur par nœud / collecteur central mutualisé | La passerelle peut devenir un point unique de panne |
| **Séries actives** | Séries ayant reçu un échantillon récemment | Unités de base du calcul de mémoire et de disque |
| **Budget de latence** | Somme scrape + évaluation + `for` + `group_wait` | À additionner avant de promettre un délai de page |

**Comparaison pull / push** :

```text
PULL (Prometheus scrape)                 PUSH (passerelle / OTLP / Pushgateway)
  Prometheus ──HTTP GET /metrics──► cible   application ──envoi──► passerelle ──► stockage
  + rythme et timeout maîtrisés             + fonctionne pour batch/NAT/egress-only
  + `up == 0` détecte la cible absente      + événements et données hors réseau
  + débogage simple (curl endpoint)         - authenticité, débit, idempotence à gérer
  - cible doit être joignable                - pas de `up` naturel ; file et doublons
```

Une plateforme d'observabilité est une **chaîne de traitement** : les sources produisent des signaux, des agents ou des exportateurs les exposent, des collecteurs les récupèrent ou les reçoivent, des processeurs les filtrent, les enrichissent ou les échantillonnent, un stockage les conserve, un moteur de requête les interroge, et des consommateurs (dashboards, alertes, API) les utilisent. Chaque étage a un coût, une latence et un mode de panne. Un collecteur saturé peut perdre des données sans que l'application soit en panne ; un stockage plein peut bloquer les écritures ; une requête trop large peut faire tomber le serveur de métriques au pire moment.

Le choix **pull** ou **push** est structurant. En pull, le serveur Prometheus découvre les cibles et vient lire leur endpoint `/metrics` ; il contrôle le rythme, détecte naturellement les cibles absentes (`up == 0`) et simplifie le débogage. En push, l'application ou un agent envoie ses données vers une passerelle ; c'est nécessaire pour les jobs batch, les réseaux sortants uniquement, les environnements où les cibles ne sont pas joignables, ou les données d'événements. Le push transfère la responsabilité de la livraison et du contrôle de cardinalité au client : il faut prévoir authentification, limite de débit, files d'attente et idempotence.

Un stockage de métriques n'est pas une base relationnelle. Prometheus stocke des séries temporelles dans des **blocs** immuables, avec un **WAL** pour les écritures récentes, puis compacte et nettoie selon la rétention. Les moteurs de longue durée (Thanos, Grafana Mimir, VictoriaMetrics) ajoutent l'object storage, la déduplication, le sharding ou la compression. Le **dimensionnement** se fait toujours à partir du nombre de séries actives, de la fréquence d'échantillonnage, de la rétention et des requêtes, pas seulement du nombre de machines.

La chaîne de collecte a un **budget de latence** qu'il faut savoir additionner. Une panne survenue à `t` n'est visible dans Prometheus qu'après le prochain scrape (jusqu'à 15 s), n'est évaluée par une règle d'alerte qu'à l'intervalle du groupe (30 s), puis doit rester active pendant `for` (2 min) avant qu'Alertmanager ne groupe et n'envoie la notification (`group_wait` 30 s) : le pire cas dépasse 3 minutes. On choisit donc où gagner ce temps : `for` court sur un signal peu bruité, règle plus fréquente pour les signaux critiques, `group_wait` plus bas pour les pages.

```text
Cibles (pods, hôtes, batch, sondes)
   │  pull : scrape /metrics                │ push : OTLP / remote write
   ▼                                         ▼
Prometheus local ── remote write ──► file + object storage (Mimir/Thanos/VM)
   │  WAL, head block, blocs 2 h             │  déduplication, downsampling, rétention
   ├──► règles d'alerte ──► Alertmanager     └──► requêtes globales multi-clusters
   └──► Grafana / API

Agents OTel (par nœud) ──► passerelle OTel ──► backends métriques/traces/logs
```

Chaque flèche a son propre tableau de bord : `up` et durée de scrape, file et erreurs remote write, mémoire/CPU du collecteur, espace et compaction TSDB, latence des requêtes.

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

**Lecture pas à pas de la configuration de scrape** :

- `job_name: api` est le nom logique du job ; il devient le label `job` des séries collectées. `scrape_interval` et `scrape_timeout` s'appliquent à ce job et remplacent les valeurs globales ; laisser `timeout` inférieur ou égal à l'intervalle (ici 10 s pour 15 s).
- `kubernetes_sd_configs.role: pod` demande à Prometheus de découvrir les pods et de fabriquer des labels temporaires `__meta_kubernetes_pod_*` (adresse, nom, annotations, namespace). Tant qu'ils commencent par `__`, ils sont supprimés avant stockage.
- `relabel_configs` s'exécute sur ces labels de **cible**, avant tout scrape. La première règle ne traite que les pods portant l'annotation `prometheus.io/scrape: "true"` : `action: keep` supprime toutes les cibles dont la regex ne correspond pas. La regex est ancrée implicitement : `True`, `1` ou `true ` ne matchent pas.
- La seconde règle lit l'annotation `prometheus.io/path` et, si elle matche `(.+)`, l'écrit dans `__metrics_path__`, le chemin HTTP que Prometheus va interroger. Sans annotation, la valeur par défaut `metrics` (ou `/metrics` selon la configuration) reste utilisée.
- **Ce que l'exemple ne montre pas** : la transformation de l'adresse/port du pod, les annotations de port, et la gestion des labels `__meta_*` ; un exemple réel combine souvent plusieurs règles, dont une pour définir `__address__` à partir de l'IP du pod et du port de l'annotation. **Piège** : le `keep` et le remplacement de chemin portent sur les cibles, pas sur les métriques ; si une cible est gardée, toutes ses séries passent ensuite le filtre de `metric_relabel_configs` éventuel. Testez avec l'API `/-/targets` et `/-/config` avant de conclure qu'une cible absente est un problème réseau.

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

## 3.4 TP 3 : Dimensionner un pipeline et écrire un collecteur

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

**Lecture pas à pas du dimensionnement** :

- `active_series = 300 × (80 + 14) + 20 000 = 48 200`. Les 14 buckets d'histogramme comptent comme 14 séries par cible en plus des 80 métriques simples ; les `EXTRA_SERIES` représentent kube-state-metrics, exporters et métriques de la plateforme. Ce nombre pilote ensuite tout le reste.
- `samples_per_day = 48 200 × (86 400 / 15) = 277 632 000` : 5 760 échantillons par série et par jour. Passer l'intervalle à 30 s divise ce chiffre par deux.
- `raw_bytes = échantillons/jour × 30 jours × 1,7 octet compressé` ≈ 14,16 milliards d'octets ; `disk_bytes` ajoute 25 % de marge WAL/index et donne ≈ 17,7 GB. **Limite** : les 1,7 octet et le taux de compression sont des ordres de grandeur ; des labels très variés ou des séries mortes augmentent l'index et l'espace réel.
- `memory_bytes = 48 200 × 3 500` ≈ 168,7 MB pour le head block estime. En pratique, ajoutez le cache de requêtes, les buffers, les règles et la réplication ; « 168,7 MB » n'est pas une limite de conteneur à provisionner telle quelle.
- `human()` divise par 1 000 (unités décimales) et affiche B/KB/MB/GB/TB. `scrape_samples_par_seconde` vaut le débit moyen d'échantillons à ingérer, utile pour comparer au débit mesuré chez Prometheus.
- Le seuil `active_series > 1 000 000` est un garde-fou pédagogique, pas une limite universelle : la vraie alerte doit venir de `prometheus_tsdb_head_series` et de la tendance.
- **Lien diagnostic** : si le disque réel dépasse l'estimation de 50 %, cherchez d'abord des séries inattendues (`scrape_samples_scraped` par cible), un intervalle de scrape effectif plus court, une rétention plus longue ou un index volumineux, avant d'augmenter le disque.

**Travail demandé** :

1. Modifiez les paramètres pour simuler 1 000 cibles et 250 séries par cible ; quel est l'impact sur le disque et la mémoire ?
2. Écrivez un fichier `otel-collector.yaml` avec un receiver `prometheus` ou `otlp`, les processeurs `memory_limiter` et `batch`, et un exporter `prometheusremotewrite` (ou `otlp`) avec TLS et authentification par en-tête.
3. Ajoutez une configuration Prometheus qui scrape le collecteur lui-même et alerte si `otelcol_process_runtime_heap_alloc_bytes` dépasse 80 % de la limite mémoire.
4. Proposez une stratégie de rétention : métriques fines 15 jours, agrégats 180 jours, logs 30 jours. Où stockez-vous chaque palier ?

**Ce que chaque étape cherche à démontrer** : la question 1 montre que disque, mémoire et débit évoluent ensemble, et qu'un facteur sur les cibles ne se compense pas par un réglage de rétention seul. La question 2 exige un pipeline cohérent où chaque receiver/processeur/exporter est réellement branché dans `service.pipelines`, avec garde-fous (`memory_limiter`, files, TLS, authentification). La question 3 relie la santé du collecteur à sa propre métrique interne : un collecteur qui perd ses données ne doit pas rester silencieux. La question 4 oblige à séparer résolution fine (disque rapide, requêtes d'investigation) et agrégats (stockage objet moins cher), au lieu de tout garder au même grain.

**Grille de lecture attendue pour le collecteur** : vérifiez la présence d'un receiver (`otlp` ou `prometheus`), d'un processeur `memory_limiter` configuré sous la limite du conteneur et placé avant `batch`, d'un exporteur avec TLS et en-tête d'authentification (secret injecté par variable d'environnement, pas en clair dans le YAML), de files/retries bornés, et du branchement exact de chaque processeur dans le pipeline concerné. Un processeur `attributes` qui retire le mauvais attribut ou un pipeline qui oublie `metrics` est un défaut silencieux : `otelcol validate` et un test de bout en bout sont obligatoires.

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
<!-- DETAIL:FIN -->
