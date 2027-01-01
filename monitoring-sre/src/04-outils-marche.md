# Module 4 : Panorama des outils du marché

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> Il n'existe pas de meilleur outil universel, seulement un meilleur compromis pour une taille, une équipe, une stack, un budget et des obligations. Évaluez les fonctions séparément, partez d'un cas d'usage, appliquez d'abord les critères éliminatoires, mesurez pendant un pilote sur vos données réelles, calculez un TCO à trois ans et préparez une sortie testée.

## 3. La construction mentale

![Carte du chapitre : Module 4 : Panorama des outils du marché](assets/parcours/04-outils-marche.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **4.1 Une pile de fonctions, pas un produit**
- **4.2 Trois modes d'achat et un TCO complet**
- **4.3 Construire une grille de sélection et mener un pilote**
- **4.4 Verrouillage, migration et stratégie de sortie**

## 4. Le mécanisme réel

### 4.1 Une pile de fonctions, pas un produit

Le marché de l'observabilité ne se résume pas à un produit unique : c'est une **pile de fonctions** spécialisées. On y trouve la collecte et le stockage de métriques (Prometheus, VictoriaMetrics, Mimir, Thanos, InfluxDB), les tableaux de bord et l'alerting (Grafana, Alertmanager, Kibana), la gestion des logs (Loki, Elasticsearch/OpenSearch, Splunk, Graylog, services cloud), les traces et l'APM (*Application Performance Monitoring* : Jaeger, Tempo, OpenTelemetry, Datadog, Dynatrace, New Relic), le profilage continu (Pyroscope, Parca), la surveillance synthétique et le RUM, la supervision d'infrastructure et de réseau (Zabbix, Checkmk, Nagios/Icinga, Netdata), la gestion d'incident et d'astreinte (PagerDuty, Opsgenie, Grafana OnCall), et les fonctions cloud natives. Une suite peut couvrir plusieurs de ces fonctions, mais il faut les évaluer **une par une** : une excellente plateforme de métriques peut proposer des logs coûteux ou un tracing immature.

Les frontières bougent en permanence. Les éditeurs ajoutent des briques, les fournisseurs cloud intègrent OpenTelemetry, les acteurs du log et du SIEM étendent leur périmètre. Cette convergence simplifie l'intégration et réduit le nombre de fournisseurs, mais elle brouille les comparaisons tarifaires et augmente le risque de dépendance. Une architecture typique sépare le **plan de données** (transport, stockage, indexation des signaux) du **plan d'usage** (requêtes, visualisation, alertes, gestion d'incident). Les applications sont instrumentées avec les SDK OpenTelemetry ou des bibliothèques natives ; des agents collectent et expédient en OTLP ou en remote write ; des interfaces standard réduisent le coût de substitution au niveau de la collecte (OTLP, PromQL, W3C Trace Context). En revanche, les dashboards, les règles, les runbooks et les intégrations restent souvent propres à l'outil : c'est là que se concentre le verrouillage réel.

Les volumes expliquent pourquoi une évaluation par pilier est indispensable. Pour un million de requêtes par jour, un log de 400 octets produit 400 Mo bruts quotidiens, soit environ 12 Go par mois avant compression. Les traces, à 20 spans de 500 octets et 5 % d'échantillonnage, pèsent environ 0,5 Go par jour. Les métriques agrégées restent dans l'ordre de quelques mégaoctets à quelques gigaoctets par jour selon la cardinalité et l'intervalle. Les logs dominent souvent la facture, les traces suivent, les métriques restent modérées lorsqu'elles sont bien conçues : une plateforme peut être très compétitive sur les métriques et ruineuse sur les logs. Comparer les outils sur un seul chiffre agrégé masque ces écarts.

Le choix entre les moteurs de métriques dépend de la taille, de l'équipe et des contraintes. Prometheus reste la référence pour la collecte locale, l'écosystème d'exporters et PromQL. Thanos ajoute le stockage objet et les requêtes multi-clusters via des sidecars ; Mimir se positionne comme un service multi-tenant horizontal ; VictoriaMetrics met en avant la simplicité d'exploitation et la compression. Un pilote avec vos propres requêtes, votre cardinalité et votre rétention vaut mieux qu'un jeu de démonstration. Pour les logs, la question centrale est le modèle d'indexation et le coût d'ingestion ; pour les traces, la qualité de la propagation du contexte et la politique d'échantillonnage ; pour le synthétique et le RUM, la couverture des localisations et la protection des données personnelles.

### 4.2 Trois modes d'achat et un TCO complet

Trois modèles d'achat structurent les arbitrages. L'**open source auto-hébergé** offre le contrôle, la portabilité et une licence logicielle nulle, mais transfère à l'équipe l'exploitation, les montées de version, la sécurité, la haute disponibilité et l'astreinte de la plateforme. Le **SaaS** transfère une partie de l'exploitation, monte en charge facilement, mais ajoute un coût à l'usage, une dépendance réseau et des questions de confidentialité, de localisation et de sortie. Le **cloud natif** est intégré à l'environnement et simple à démarrer, mais devient souvent coûteux à fort volume et complique le multi-cloud.

Le **TCO** (*Total Cost of Ownership*, coût total de possession) dépasse la facture mensuelle. Il additionne l'ingestion, le stockage, les requêtes, les licences ou sièges, le calcul, le personnel d'exploitation, la formation, les intégrations, le temps de migration et le coût d'un incident causé par un outil mal configuré. Un outil gratuit peut coûter cher en temps d'ingénieur ; un SaaS apparemment cher peut économiser une astreinte de plateforme. Le TCO se calcule sur trois ans, avec des hypothèses explicites et contestables. On distingue aussi les coûts fixes (machines, abonnements), les coûts variables (Go ingérés, séries actives, requêtes, rétention) et les coûts humains (exploitation, formation, migration). Plus la plateforme est auto-hébergée, plus la part humaine est visible ; plus elle est managée, plus le coût marginal suit le volume.

Un exemple chiffré du TP illustre la sensibilité. Pour 200 000 séries actives, 40 Go de logs par jour et 10 Go de traces par jour, une hypothèse d'auto-hébergement combine 1 500 USD de machines par mois, un stockage à 0,08 USD par Go et par mois sur trois mois de rétention, et 0,25 équivalent temps plein (ETP) à 9 000 USD par mois, soit environ 4 110 USD mensuels. L'offre SaaS additionne un abonnement de 500 USD, les métriques à 0,10 USD pour 100 séries (200 USD), les logs à 0,30 USD par Go (360 USD), les traces à 0,20 USD par Go (60 USD) et 0,05 ETP résiduel (450 USD), soit environ 1 570 USD mensuels. Sur trente-six mois, l'écart atteint 91 440 USD en faveur du SaaS dans ces hypothèses. Doublez la cardinalité ou les logs et l'arbitrage peut basculer : le but n'est pas de mémoriser un gagnant, mais de rendre les hypothèses visibles.

Les modèles de prix réagissent différemment à la densité. Un tarif par hôte est simple mais défavorable avec les conteneurs et les microservices, où le nombre d'hôtes ne reflète plus le volume. Un tarif par série encourage à maîtriser la cardinalité, mais 200 hôtes à 25 USD coûtent 5 000 USD quel que soit le nombre de conteneurs, tandis que 500 000 séries à 0,10 USD pour 100 séries coûtent 500 USD et 2 millions de séries coûtent 2 000 USD sans hôte supplémentaire. Un tarif par siège ne bouge pas avec le volume mais limite l'accès des développeurs. Demandez toujours un devis sur trois scénarios (nominal, pic, croissance) et vérifiez les dépassements, minimums contractuels et conditions de rétention.

### 4.3 Construire une grille de sélection et mener un pilote

Une grille utile combine des **critères éliminatoires** et des **critères pondérés**. Les éliminatoires s'appliquent avant tout calcul : conformité et localisation des données, intégration avec l'identité (SSO, SAML, OIDC), contrôle d'accès, support de la stack technique, rétention requise, API et infrastructure-as-code, possibilité d'exporter les données. Un seul « non » écarte l'option, car une bonne note de fonctionnalités ne compense pas un risque bloquant. Les critères pondérés couvrent la couverture fonctionnelle, le coût à trois ans, la charge d'exploitation, la performance à votre cardinalité, la sécurité, la portabilité, l'expérience utilisateur et la qualité du support. Des poids indicatifs : coût à trois ans 20 %, couverture 15 %, exploitation 15 %, performance et limites 15 %, sécurité et conformité 15 %, portabilité et sortie 10 %, expérience utilisateur 10 %.

La grille ne vaut que si elle est testée. Faites varier les poids les plus contestés et observez si le classement s'inverse : un choix qui bascule pour cinq points de pondération relève de l'arbitrage politique plus que du calcul. Séparez les critères **mesurés pendant le pilote** des critères **promis par le fournisseur**. Un pilote utile dure quatre à six semaines, sur des données réelles anonymisées et avec les requêtes et alertes de l'équipe. Mesurez le nombre de séries réellement ingérées, la latence p95 des requêtes de diagnostic, le temps nécessaire pour créer et tester une alerte, la précision des alertes, le temps de migration d'un dashboard et le délai de réponse du support. Impliquez les personnes qui seront d'astreinte : un outil que les développeurs n'utilisent pas ne réduira pas le MTTR.

Le cas d'usage prioritaire guide le reste. Si l'objectif est de réduire le MTTR d'un parcours critique, les critères sont la rapidité de recherche, la corrélation entre métriques, logs et traces, la qualité de l'alerting et la facilité de diagnostic à trois heures du matin. Si l'objectif est la conformité, les critères sont la résidence des données, l'audit, la rétention et la sortie. Écrivez une recommandation d'une page : contexte, critères éliminatoires, résultats du pilote, coût à trois ans, risques résiduels, clause de sortie et date de réexamen. Une décision documentée survit aux changements d'équipe et permet de mesurer plus tard si le pari était bon.

> **Piège : confondre démonstration et preuve.** Une démo montre des fonctionnalités sur un jeu de données propre et petit. Votre production a une cardinalité irrégulière, des pics, des logs mal structurés, des identifiants dans les URL et des équipes pressées. Seul un pilote sur vos volumes et vos requêtes révèle les limites réelles. De même, ne comparez pas un prix public par hôte à un prix par Go sans convertir vos volumes dans le même modèle.

### 4.4 Verrouillage, migration et stratégie de sortie

Le **verrouillage** (*lock-in*) peut être technique (format propriétaire, API spécifique), opérationnel (runbooks, compétences, habitudes) ou commercial (contrat, remises, engagement). Les standards ouverts réduisent le risque mais ne l'éliminent pas : OpenTelemetry standardise le transport, PromQL est largement compatible, mais les dashboards, les règles d'alerte, les intégrations d'incident et les modèles de permissions restent souvent spécifiques. Une stratégie de sortie crédible comprend l'export périodique des données, la documentation des schémas, un format de règles lisible, des tests de restauration et une procédure de migration. Sans test de restauration, la stratégie de sortie reste théorique.

La migration se fait par **coexistence**, pas par big-bang. On inventorie les cas d'usage, les alertes et les propriétaires ; on déploie la nouvelle plateforme en double collecte ; on compare les alertes et les coûts ; on migre d'abord les signaux critiques ; on forme les équipes ; puis on décommissionne l'ancien outil. Cette approche permet de comparer les alertes réelles avant de couper, et de revenir en arrière si un parcours régresse. Un « lift and shift » qui recopie les mêmes mauvaises alertes dans un outil plus cher ne résout rien. Mesurez l'issue (bruit, couverture, MTTR, coût, charge d'astreinte) plutôt que le pourcentage de migration.

La migration d'un monitoring legacy (Zabbix, Nagios, scripts maison) suit la même logique. De nombreux inventaires de métriques et d'alertes sont obsolètes : le passage est l'occasion de supprimer les alertes jamais actionnables, de normaliser les noms de services et d'introduire des SLO. En contrepartie, certains contrôles historiques (certificats, sauvegardes, équipements réseau) ne doivent pas disparaître sans successeur. Cartographiez les responsabilités et vérifiez la parité fonctionnelle avant de décommissionner.

En production, le contexte métier impose des contraintes supplémentaires. Pour un acteur de marché, une alerte qui arrive après la séance ou un tableau de bord qui met trente secondes à s'afficher n'est pas exploitable. Exigez du pilote des mesures de latence à votre cardinalité, un test de bascule vers l'outil de secours et une estimation du coût d'une minute d'indisponibilité. Pour une entreprise régulée, la localisation des données, les sous-traitants, les clauses de sortie et la capacité à prouver l' intégrité des journaux d'audit pèsent autant que les fonctionnalités.

## 5. L'application

**Objectifs du chapitre**

- Situer les outils par fonction : métriques, logs, traces, profils, synthétique, RUM, APM, infrastructure, incident.
- Comparer les familles open source, managées et SaaS sur les fonctionnalités, l'exploitation, le coût et le verrouillage.
- Construire une grille de sélection reproductible et éviter les décisions fondées sur une démo commerciale.
- Estimer un TCO sur plusieurs années et prévoir une stratégie de migration ou de coexistence.
- Réaliser le TP 4 : matrice de choix et calcul de TCO sur un scénario réaliste.

**Mise en pratique guidée**

- **4.4 TP 4 : Matrice de choix et TCO** — construire une matrice de décision et calculer un TCO simplifié sur 36 mois pour deux scénarios.

## 6. La vérification

1. Pourquoi faut-il évaluer les fonctions d'une suite séparément ?
2. Quels coûts sont souvent oubliés dans un TCO d'observabilité ?
3. Citez deux critères éliminatoires fréquents dans un appel d'offres.
4. Comment réduire le risque de verrouillage lors d'un choix d'outil ?
5. Pourquoi un pilote avec ses propres données est-il plus utile qu'une démonstration commerciale ?

> **À retenir**
> Il n'existe pas de « meilleur outil » universel : il existe un **meilleur compromis** pour une taille, une équipe, un budget, une stack et des exigences de conformité. Décidez avec des critères explicites, des données réelles et une stratégie de sortie, pas avec la longueur d'une liste de fonctionnalités.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

Un choix d'outil se joue rarement sur une seule fonctionnalité : il combine un **coût variable** lié au volume (ingestion, séries actives, rétention, requêtes), un **coût fixe** d'infrastructure et de licences, et un **coût humain** d'exploitation, de formation et d'intégration. Plus la plateforme est auto-hébergée, plus la part humaine devient visible et plus le coût marginal d'un ingénieur d'astreinte compte ; plus elle est managée, plus le coût marginal est proportionnel aux données et moins l'équipe maîtrise les arbitrages de stockage. Une évaluation utile commence donc par quantifier les volumes réels (séries actives, Go de logs par jour, traces par seconde, nombre d'utilisateurs), puis compare les modèles sur ces chiffres plutôt que sur des tarifs publics abstraits.

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 3, savoir lire un tableau de coûts et un script Python simple, comprendre la différence entre volume ingéré et volume stocké. Aucun compte fournisseur n'est nécessaire pour le TP.

| Terme | Définition simple | Pourquoi il compte en exploitation |
|---|---|---|
| **Monitoring / observabilité** | Surveiller des signaux connus / comprendre des comportements imprévus par corrélation | Un outil peut surveiller sans permettre le diagnostic |
| **APM** | Application Performance Monitoring : traces, erreurs et dépendances applicatives | Souvent intégré à une suite, mais à évaluer fonction par fonction |
| **RUM** | Mesures collectées depuis les navigateurs ou applications réels | Voit l'expérience réelle, avec les biais de consentement et d'échantillonnage |
| **TSDB** | Base de données de séries temporelles | Le modèle de labels et la cardinalité déterminent coût et performance |
| **OTLP** | Protocole standard d'export OpenTelemetry | Réduit le verrouillage à la collecte, pas sur les dashboards et règles |
| **PromQL / LogQL** | Langages de requête pour métriques / logs | Les dashboards et alertes écrits dans ces langages restent à migrer |
| **Auto-hébergé / SaaS / cloud natif** | Vous exploitez / le fournisseur exploite / intégré au cloud | Transfère différemment le coût, le risque et la charge d'astreinte |
| **TCO** | Coût total sur plusieurs années : ingestion, stockage, licences, calcul, personnel, formation, migration | Une facture basse peut cacher un coût d'exploitation ou de sortie élevé |
| **Coût fixe / variable / humain** | Abonnement ou machines / à l'usage (Go, séries, requêtes) / temps d'exploitation | Les modèles de prix réagissent différemment à la cardinalité et aux pics |
| **Verrouillage (lock-in)** | Difficulté technique, opérationnelle ou commerciale à changer d'outil | Se mesure surtout sur les dashboards, règles, runbooks et compétences |
| **Portabilité / sortie** | Capacité à exporter données, règles et configurations dans un format exploitable | Sans test de restauration, la stratégie de sortie reste théorique |
| **Critère éliminatoire** | Exigence non négociable (conformité, SSO, rétention, export) | S'applique avant la notation pondérée pour éviter de masquer un risque bloquant |
| **Pilote / POC** | Essai limité sur des données et requêtes réelles | Mesure la cardinalité, la latence et le travail réel, pas une démo |
| **Showback / chargeback** | Information ou refacturation des coûts aux équipes | Change les incitations à réduire le gaspillage de télémétrie |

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

### 4.1.1 Comment les briques s'articulent réellement

Une pile typique sépare le **plan de données** (transport et stockage des signaux) du **plan d'usage** (requêtes, visualisation, alerting, incident). Les applications sont instrumentées avec les SDK OpenTelemetry ou des bibliothèques natives et exposent des métriques Prometheus ; des agents (collecteurs OTel en DaemonSet, Prometheus en mode agent ou scraper) collectent les signaux et les envoient en OTLP ou en remote write vers un stockage central (Prometheus/Mimir, Loki, Tempo, object storage). Les interfaces standard réduisent le coût de substitution au niveau de la collecte : OTLP pour le transport, PromQL pour les métriques, LogQL ou une API équivalente pour les logs, W3C Trace Context pour la corrélation. En revanche, les dashboards, les règles d'alerte, les runbooks et les workflows d'incident restent souvent spécifiques à l'outil : c'est là que se concentre le verrouillage réel. Une architecture évaluable doit documenter le format d'entrée (brancher une nouvelle source) et le format de sortie (récupérer données et règles).

Les ordres de grandeur guident la comparaison. Pour un million de requêtes par jour, un log de 400 octets produit 400 Mo bruts quotidiens, environ 12 Go par mois avant compression ; les traces, à 20 spans de 500 octets et 5 % d'échantillonnage, environ 0,5 Go par jour ; les métriques agrégées quelques mégaoctets à quelques gigaoctets par jour selon cardinalité et intervalle. Les logs dominent souvent la facture, les traces suivent, les métriques restent modérées si la cardinalité est maîtrisée : une plateforme peut être compétitive sur les métriques et très chère sur les logs, d'où l'évaluation par pilier.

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

```text
Cas d'usage prioritaire (ex. réduire le MTTR du paiement)
        │
        ▼
Critères éliminatoires : conformité, SSO/RBAC, rétention, export, stack
        │  un seul « non » → option écartée
        ▼
Volumes réels : séries actives, Go/jour, traces/s, requêtes simultanées
        │
        ▼
Pilote 4–6 semaines sur données réelles + requêtes et alertes de l'équipe
        │
        ▼
Matrice pondérée + test de sensibilité des poids + TCO à 3 ans
        │
        ▼
Décision documentée : choix, risques résiduels, clause de sortie, date de revue
```

Une matrice pondérée n'est fiable que si ses poids sont explicités **avant** la notation et si l'on teste sa sensibilité. Faites varier les poids les plus contestés (coût, exploitation, performance) et observez si le classement s'inverse : un choix qui bascule pour cinq points de pondération n'est pas une décision robuste, c'est un arbitrage politique déguisé en calcul. Les notes doivent s'appuyer sur des preuves du pilote : nombre de séries réellement ingérées, latence p95 des requêtes de diagnostic, temps pour créer une alerte et la tester, précision des alertes, temps de migration d'un dashboard, délai de réponse du support. Un critère éliminatoire s'applique avant le calcul pondéré, sinon une bonne note de fonctionnalités masque un risque bloquant. Enfin, distinguez les critères **mesurés pendant le pilote** des critères **promis par le fournisseur** : la décision doit indiquer lesquels restent à vérifier contractuellement et quelle est la clause de sortie.

## 4.3 Coût, licences, verrouillage et migration

Les modèles de prix varient : par hôte, par série active, par GB ingéré, par GB stocké, par requête, par utilisateur, par trace, ou combinés. Un prix par hôte semble simple mais devient défavorable avec les conteneurs et les microservices ; un prix à l'ingestion encourage à jeter des données utiles ; un prix par siège peut limiter l'accès des développeurs. Demandez toujours un devis sur votre volume, vos pics, votre rétention et vos besoins de requêtes, et vérifiez les clauses de dépassement.

Les modèles de prix réagissent différemment à la densité et à la cardinalité. À titre d'illustration, 200 hôtes à 25 USD/mois coûtent 5 000 USD quel que soit le nombre de conteneurs ; 500 000 séries actives à 0,10 USD pour 100 séries coûtent 500 USD, mais 2 millions de séries coûtent 2 000 USD sans hôte supplémentaire. Un prix par siège ne bouge pas avec le volume mais limite l'accès des développeurs. Demandez un devis sur trois scénarios (nominal, pic, croissance) et vérifiez dépassement, minimums et rétention. Préparez la sortie : formats ouverts, export, schémas, restauration et coexistence par double collecte.

Le **verrouillage** peut être technique (format propriétaire, API spécifique), opérationnel (runbooks et compétences) ou commercial (contrat, remise). OpenTelemetry, PromQL, OTLP et les formats ouverts réduisent le risque mais ne l'éliminent pas : les dashboards, règles d'alerte et intégrations restent souvent spécifiques. Prévoyez une stratégie de sortie : export périodique des données, documentation des schémas, tests de restauration et de migration. Pour un changement d'outil, procédez par coexistence : double collecte, comparaison des coûts et des alertes, migration progressive des dashboards, puis coupure.

> **En production : hedge fund** : un incident de marché ne tolère pas un tableau de bord qui met 30 secondes à répondre ni une alerte qui arrive après la séance. Exigez du pilote des mesures de latence de requête à votre cardinalité, un test de bascule vers l'outil de secours, et une estimation explicite du coût d'une minute d'indisponibilité avant de choisir une plateforme managée ou auto-hébergée.

> **Piège : comparer des prix qui ne mesurent pas la même chose**
> Un SaaS « tout inclus » peut sembler moins cher qu'une pile open source si l'on oublie le temps d'exploitation, ou plus cher si l'on oublie les remises et l'optimisation de la cardinalité. Comparez toujours le **coût total par service et par mois**, à volume et rétention égaux, avec une hypothèse explicite sur le temps d'astreinte et d'administration.

## 4.4 TP 4 : Matrice de choix et TCO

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

**Lecture pas à pas du script** : `ACTIVE_SERIES`, `LOGS_GB_DAY` et `TRACES_GB_DAY` sont les volumes qui pilotent tout le calcul ; le coût auto-hébergé additionne une infrastructure fixe, le stockage à 3 mois de rétention et `0,25` ETP d'exploitation ; le coût SaaS additionne l'abonnement, les métriques par série, les logs et traces à l'ingestion et `0,05` ETP résiduel. La ligne de décision compare les coûts mensuels, mais le vrai enseignement est la sensibilité : doublez les séries ou les logs et observez où bascule l'arbitrage. Un prix par série ou par Go n'est pas comparable à un prix par hôte sans convertir les volumes.

**Travail demandé** :

1. Construisez une matrice pondérée avec au moins six critères et deux options (par exemple Prometheus/Grafana self-hosted+Mimir contre une suite SaaS). Justifiez chaque note.
2. Faites varier la cardinalité (100 000, 500 000, 2 000 000 de séries) et le volume de logs. Dans quels cas le SaaS reste-t-il moins cher ? Dans quels cas l'auto-hébergé devient-il intéressant ?
3. Ajoutez le coût d'un incident évité ou d'une migration (par exemple 60 jours-homme à 600 USD/jour) et discutez de l'impact sur la décision.
4. Rédigez une recommandation d'une page : contexte, critères éliminatoires, résultat du pilote, coût, risques, décision et date de réexamen.

**Résultat attendu** (hypothèses ci-dessus) : `self_hosted_mensuel=4110 USD`, `saas_mensuel=1570 USD`, `self_hosted_36m=147960 USD`, `saas_36m=56520 USD`, `ecart_36m=-91440 USD`, `decision=saaS`. L'écart de 91 440 USD sur 36 mois est ici largement favorable au SaaS grâce à l'hypothèse de 25 % d'ETP d'exploitation pour l'auto-hébergé ; avec une équipe déjà dédiée, des coûts d'infrastructure plus faibles ou un volume très différent, l'équation peut s'inverser. Le but est de rendre les hypothèses visibles et contestables.

> **À savoir expliquer** : pourquoi un prix par hôte devient défavorable avec les conteneurs, pourquoi l'ingestion domine souvent la facture de logs, et pourquoi la portabilité ne se limite pas à OTLP. Si vous ne pouvez pas expliquer ces trois points, la matrice de choix n'est qu'une préférence d'outil.

## 4.5 Quiz

1. Pourquoi faut-il évaluer les fonctions d'une suite séparément ?
2. Quels coûts sont souvent oubliés dans un TCO d'observabilité ?
3. Citez deux critères éliminatoires fréquents dans un appel d'offres.
4. Comment réduire le risque de verrouillage lors d'un choix d'outil ?
5. Pourquoi un pilote avec ses propres données est-il plus utile qu'une démonstration commerciale ?

> **À retenir**
> Il n'existe pas de « meilleur outil » universel : il existe un **meilleur compromis** pour une taille, une équipe, un budget, une stack et des exigences de conformité. Décidez avec des critères explicites, des données réelles et une stratégie de sortie, pas avec la longueur d'une liste de fonctionnalités.
<!-- DETAIL:FIN -->
