# Module 4 — Panorama des outils du marché

> **Objectifs**
>
> - Situer les outils par fonction : métriques, logs, traces, profils, synthétique, RUM, APM, infrastructure, incident.
> - Comparer les familles open source, managées et SaaS sur les fonctionnalités, l'exploitation, le coût et le verrouillage.
> - Construire une grille de sélection reproductible et éviter les décisions fondées sur une démo commerciale.
> - Estimer un TCO sur plusieurs années et prévoir une stratégie de migration ou de coexistence.
> - Réaliser le TP 4 : matrice de choix et calcul de TCO sur un scénario réaliste.

**Durée** : 4 h · **Prérequis** : modules 1 à 3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

Le marché de l'observabilité n'est pas un produit unique mais une **pile de fonctions** : collecte et stockage de métriques, gestion de logs, tracing distribué, profilage continu, surveillance synthétique, monitoring réel utilisateur (RUM), application performance monitoring (APM), supervision d'infrastructure et de réseau, gestion des incidents et des astreintes, dashboards et alerting. Un outil peut couvrir plusieurs fonctions, mais il faut évaluer chaque fonction séparément : une excellente plateforme de métriques peut avoir des logs coûteux ou un tracing peu mature.

Les trois modes d'achat ont des économies différentes. L'**open source auto-hébergé** offre le contrôle, la portabilité et un coût logiciel nul, mais transfère à l'équipe l'exploitation, la montée de version, la sécurité, la haute disponibilité et l'astreinte de la plateforme. Le **SaaS** transfère une grande partie de l'exploitation et scale facilement, au prix d'un coût à l'usage, d'une dépendance réseau et de questions de confidentialité et de sortie. Le **cloud natif** est intégré à l'environnement cloud et souvent simple à démarrer, mais peut devenir coûteux à volume élevé et complique le multi-cloud.

Le **TCO** (*Total Cost of Ownership*) ne se limite pas à la facture : il inclut le stockage et l'ingestion, les licences, les ressources de calcul, le personnel d'exploitation, la formation, les intégrations, le temps de migration et le coût d'un incident causé par un outil mal configuré. Une démo montre les fonctionnalités ; un pilote mesure la cardinalité réelle, la latence de requête, la qualité des alertes, le support et la facilité de sortie. C'est cette différence que le module enseigne à évaluer.

## 4.1 Les grandes familles d'outils

| Fonction | Outils représentatifs | Ce qu'il faut regarder |
|---|---|---|
| **Métriques et TSDB** | Prometheus, VictoriaMetrics, Grafana Mimir, Thanos, InfluxDB, TimescaleDB, Graphite | Modèle de données, PromQL, cardinalité, rétention, HA, remote write |
| **Dashboards et alerting** | Grafana, Alertmanager, Kibana, outils natifs des SaaS | Sources de données, gestion des règles, RBAC, as-code, tests |
| **Logs** | Grafana Loki, Elasticsearch/OpenSearch, Splunk, Graylog, Datadog Logs, CloudWatch Logs | Coût d'ingestion, indexation, recherche, rétention, parsing, PII |
| **Traces et APM** | Jaeger, Grafana Tempo, OpenTelemetry, Datadog APM, Dynatrace, New Relic, Honeycomb | Contexte distribué, échantillonnage, coût par trace, corrélation métriques/logs |
| **Profils continus** | Grafana Pyroscope, Parca, Polar Signals, profilers des SaaS | Overhead CPU, langages supportés, rétention, corrélation aux traces |
| **Synthétique et RUM** | Blackbox exporter, checks SaaS, ThousandEyes, Catchpoint, RUM des SaaS | Localisation des sondes, SLA, Web Vitals, coût par check |
| **Infrastructure et réseau** | Zabbix, Checkmk, Nagios/Icinga, Netdata, LibreNMS, SNMP exporters | Découverte, agents, modèles, carte réseau, règles prêtes à l'emploi |
| **Incident et astreinte** | PagerDuty, Opsgenie, Grafana OnCall/Incident, outils ITSM | Routage, escalade, téléphonie, postmortem, intégrations |
| **Cloud natif** | AWS CloudWatch, Azure Monitor/Application Insights, Google Cloud Monitoring | Intégration IAM, coût des métriques custom, rétention, requêtes |
| **Corrélation et AIOps** | Fonctions d'assistance des éditeurs (Dynatrace, Datadog, New Relic, etc.) | Explicabilité, faux positifs, souveraineté, coût, dépendance |

Les frontières bougent : Grafana Labs couvre métriques, logs, traces, profils et incident ; Datadog, Dynatrace et New Relic proposent des suites intégrées ; Elastic et Splunk étendent leurs plateformes vers l'observabilité ; les fournisseurs cloud intègrent OpenTelemetry. Cette convergence est pratique pour réduire le nombre d'outils, mais elle augmente le risque de dépendance et rend la comparaison de prix plus difficile (offres groupées, remises, unités de facturation différentes).

### Choisir entre Prometheus, Mimir, Thanos et VictoriaMetrics

Prometheus reste la référence pour la collecte et l'alerting locaux, avec l'écosystème d'exporters et PromQL le plus large. Pour conserver les métriques longtemps et interroger plusieurs clusters, Thanos s'appuie sur des sidecars et de l'object storage ; Mimir est conçu comme un service multi-tenant horizontal ; VictoriaMetrics met en avant la simplicité et la compression. Le bon choix dépend de la taille, de l'équipe, des exigences de multi-tenant et de la tolérance à exploiter plusieurs composants. Faites un pilote avec vos propres requêtes et votre cardinalité, pas avec le jeu de démonstration du fournisseur.

## 4.2 Construire une grille de sélection

Une grille utile combine des critères **éliminatoires** et des critères **pondérés**. Les critères éliminatoires sont souvent : conformité et localisation des données, intégration avec l'identité (SSO/SAML/OIDC) et le contrôle d'accès, support de la stack technique, capacité de rétention demandée, existence d'une API et d'une infrastructure-as-code, et possibilité d'exporter ses données. Les critères pondérés couvrent la couverture fonctionnelle, la facilité d'exploitation, la performance à votre cardinalité, la qualité du support, le coût à 3 ans, la courbe d'apprentissage et la stratégie de sortie.

| Critère | Poids indicatif | Question à poser |
|---|---|---|
| Couverture des signaux | 15 % | Métriques, logs, traces, profils, RUM, synthétique sont-ils intégrés ou à assembler ? |
| Coût à 3 ans | 20 % | Quel est le prix à votre volume réel, avec rétention et requêtes ? Que se passe-t-il en cas de pic ? |
| Exploitation | 15 % | Qui met à jour, sauvegarde, scale et surveille la plateforme ? Quel est le modèle de support ? |
| Performance et limites | 15 % | Combien de séries actives, de GB/jour, de requêtes simultanées ? Quelles limites contractuelles ? |
| Sécurité et conformité | 15 % | Chiffrement, RBAC, audit, résidence des données, sous-traitants, gestion des secrets ? |
| Portabilité et sortie | 10 % | OTLP, PromQL, export des données, formats ouverts, effort de migration ? |
| Expérience utilisateur | 10 % | Rapidité de recherche, qualité des dashboards, alerting, mobile, accessibilité ? |

Méthode recommandée : partir d'un **cas d'usage prioritaire** (par exemple réduire le MTTR d'une application critique), définir des critères mesurables, faire un pilote de 4 à 6 semaines sur des données réelles anonymisées, mesurer le coût et la charge d'exploitation, puis décider. Impliquez les équipes qui seront d'astreinte : un outil que les développeurs n'utilisent pas ne réduira pas le MTTR. Documentez la décision et la date de réexamen.

## 4.3 Coût, licences, verrouillage et migration

Les modèles de prix varient : par hôte, par série active, par GB ingéré, par GB stocké, par requête, par utilisateur, par trace, ou combinés. Un prix par hôte semble simple mais devient défavorable avec les conteneurs et les microservices ; un prix à l'ingestion encourage à jeter des données utiles ; un prix par siège peut limiter l'accès des développeurs. Demandez toujours un devis sur votre volume, vos pics, votre rétention et vos besoins de requêtes, et vérifiez les clauses de dépassement.

Le **verrouillage** peut être technique (format propriétaire, API spécifique), opérationnel (runbooks et compétences) ou commercial (contrat, remise). OpenTelemetry, PromQL, OTLP et les formats ouverts réduisent le risque mais ne l'éliminent pas : les dashboards, règles d'alerte et intégrations restent souvent spécifiques. Prévoyez une stratégie de sortie : export périodique des données, documentation des schémas, tests de restauration et de migration. Pour un changement d'outil, procédez par coexistence : double collecte, comparaison des coûts et des alertes, migration progressive des dashboards, puis coupure.

> **Piège — comparer des prix qui ne mesurent pas la même chose**
> Un SaaS « tout inclus » peut sembler moins cher qu'une pile open source si l'on oublie le temps d'exploitation, ou plus cher si l'on oublie les remises et l'optimisation de la cardinalité. Comparez toujours le **coût total par service et par mois**, à volume et rétention égaux, avec une hypothèse explicite sur le temps d'astreinte et d'administration.

## 4.4 TP 4 — Matrice de choix et TCO

**Objectif** : construire une matrice de décision et calculer un TCO simplifié sur 36 mois pour deux scénarios.

Le script compare une plateforme open source auto-hébergée et une offre SaaS à partir d'hypothèses explicites. Les prix sont illustratifs et servent à raisonner, pas à établir un devis.

```python
MONTHS = 36
ACTIVE_SERIES = 200_000
LOGS_GB_DAY = 40
TRACES_GB_DAY = 10

# Auto-hébergé : machines, stockage objet, temps d'exploitation
self_fixed_month = 1500.0
self_storage_per_gb_month = 0.08
self_fte = 0.25
fte_month = 9000.0
self_storage_gb = (LOGS_GB_DAY + TRACES_GB_DAY) * 30 * 3  # 3 mois de rétention chaude
self_month = (
    self_fixed_month
    + self_storage_gb * self_storage_per_gb_month
    + self_fte * fte_month
)

# SaaS : abonnement, ingestion, rétention, temps d'exploitation résiduel
saas_platform_month = 500.0
saas_metrics = ACTIVE_SERIES / 100 * 0.10
saas_logs = LOGS_GB_DAY * 30 * 0.30
saas_traces = TRACES_GB_DAY * 30 * 0.20
saas_fte = 0.05 * fte_month
saas_month = saas_platform_month + saas_metrics + saas_logs + saas_traces + saas_fte

print(f"self_hosted_mensuel={self_month:.0f} USD")
print(f"saas_mensuel={saas_month:.0f} USD")
print(f"self_hosted_36m={self_month * MONTHS:.0f} USD")
print(f"saas_36m={saas_month * MONTHS:.0f} USD")
print(f"ecart_36m={(saas_month - self_month) * MONTHS:.0f} USD")
print("decision=saaS" if saas_month < self_month else "decision=self_hosted")
```

**Travail demandé** :

1. Construisez une matrice pondérée avec au moins six critères et deux options (par exemple Prometheus/Grafana self-hosted+Mimir contre une suite SaaS). Justifiez chaque note.
2. Faites varier la cardinalité (100 000, 500 000, 2 000 000 de séries) et le volume de logs. Dans quels cas le SaaS reste-t-il moins cher ? Dans quels cas l'auto-hébergé devient-il intéressant ?
3. Ajoutez le coût d'un incident évité ou d'une migration (par exemple 60 jours-homme à 600 USD/jour) et discutez de l'impact sur la décision.
4. Rédigez une recommandation d'une page : contexte, critères éliminatoires, résultat du pilote, coût, risques, décision et date de réexamen.

**Résultat attendu** (hypothèses ci-dessus) : `self_hosted_mensuel=4110 USD`, `saas_mensuel=1570 USD`, `self_hosted_36m=147960 USD`, `saas_36m=56520 USD`, `ecart_36m=-91440 USD`, `decision=saaS`. L'écart de 91 440 USD sur 36 mois est ici largement favorable au SaaS grâce à l'hypothèse de 25 % d'ETP d'exploitation pour l'auto-hébergé ; avec une équipe déjà dédiée, des coûts d'infrastructure plus faibles ou un volume très différent, l'équation peut s'inverser. Le but est de rendre les hypothèses visibles et contestables.

## 4.5 Quiz

1. Pourquoi faut-il évaluer les fonctions d'une suite séparément ?
2. Quels coûts sont souvent oubliés dans un TCO d'observabilité ?
3. Citez deux critères éliminatoires fréquents dans un appel d'offres.
4. Comment réduire le risque de verrouillage lors d'un choix d'outil ?
5. Pourquoi un pilote avec ses propres données est-il plus utile qu'une démonstration commerciale ?

> **À retenir**
> Il n'existe pas de « meilleur outil » universel : il existe un **meilleur compromis** pour une taille, une équipe, un budget, une stack et des exigences de conformité. Décidez avec des critères explicites, des données réelles et une stratégie de sortie, pas avec la longueur d'une liste de fonctionnalités.
