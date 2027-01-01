# Avant-propos : mode d'emploi

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce cours s'adresse aux **SRE, DevOps, platform engineers, ingénieurs production et responsables d'astreinte** qui veulent construire une plateforme de monitoring et d'observabilité utile, fiable et économiquement tenable. Il ne se limite pas à installer Prometheus et Grafana : il explique les concepts SRE (SLI, SLO, budget d'erreur, temps de détection, temps de rétablissement, toil), compare les outils du marché, détaille le tuning des collecteurs et du stockage, et propose des pratiques d'alerte, d'astreinte et de gestion d'incident réellement applicables en production. Le fil rouge est simple : **un monitoring n'existe que s'il aide à prendre une décision**. Une métrique qui n'est jamais consultée, une alerte que personne ne traite, un tableau de bord que personne ne comprend ou une facture d'observabilité qui dépasse le budget ne sont pas des signaux de maturité. À chaque étape, on se demandera : quelle question opérationnelle cette donnée permet-elle de trancher, qui doit agir, à partir de quel seuil, avec quelle preuve et pour quel coût ?

## Parcours du chapitre

- Parcours et travaux pratiques
- Les principes directeurs
- Outils et périmètre
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce cours s'adresse aux **SRE, DevOps, platform engineers, ingénieurs production et responsables d'astreinte** qui veulent construire une plateforme de monitoring et d'observabilité utile, fiable et économiquement tenable. Il ne se limite pas à installer Prometheus et Grafana : il explique les concepts SRE (SLI, SLO, budget d'erreur, temps de détection, temps de rétablissement, toil), compare les outils du marché, détaille le tuning des collecteurs et du stockage, et propose des pratiques d'alerte, d'astreinte et de gestion d'incident réellement applicables en production.

Le fil rouge est simple : **un monitoring n'existe que s'il aide à prendre une décision**. Une métrique qui n'est jamais consultée, une alerte que personne ne traite, un tableau de bord que personne ne comprend ou une facture d'observabilité qui dépasse le budget ne sont pas des signaux de maturité. À chaque étape, on se demandera : quelle question opérationnelle cette donnée permet-elle de trancher, qui doit agir, à partir de quel seuil, avec quelle preuve et pour quel coût ?

> **Avertissement**
> Les commandes et configurations de ce cours modifient des systèmes de supervision, des collecteurs, des pare-feu, des clusters et parfois des agents installés sur des nœuds de production. Travaillez dans un lab ou un environnement de test, sauvegardez les configurations, appliquez les changements progressivement et mesurez l'impact. Les versions des outils, des CRD, des chart Helm et des API cloud évoluent : vérifiez la documentation de votre version et testez avant de généraliser.

**Durée** : environ 40 heures de contenu structuré, TP inclus (5 jours selon le rythme), plus 2 heures d'examen blanc. **Niveau** : intermédiaire à avancé. **Prérequis** : Linux, réseau de base (DNS, HTTP, TCP), notions de conteneurs et de Kubernetes, un peu de programmation (Python ou shell) et de statistiques descriptives.

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **1 : Fondations SRE et monitoring** | Fiabilité, SLI/SLO/SLA, budget d'erreur, golden signals, USE, RED, coût de l'observabilité, anti-patterns | TP 1 : définir SLI, SLO et politique d'erreur |
| **2 : Métriques et PromQL** | Types de métriques, labels et cardinalité, exposition, scrape, PromQL, histogrammes, recording rules, alerting rules | TP 2 : requêtes PromQL et quantiles d'histogramme |
| **3 : Architecture de collecte et stockage** | Pull/push, exporters, OpenTelemetry Collector, Prometheus HA, Thanos/Mimir/VictoriaMetrics, rétention, sizing et tuning | TP 3 : dimensionner un pipeline et écrire un collecteur |
| **4 : Outils du marché** | Prometheus/Grafana, VictoriaMetrics, Mimir, Thanos, Loki, Tempo, Jaeger, Datadog, Dynatrace, New Relic, Splunk, Elastic, Zabbix, Checkmk, cloud natif | TP 4 : matrice de choix et TCO |
| **5 : Logs, traces et profiling** | Logs structurés, Loki/ELK, tracing distribué, OpenTelemetry, échantillonnage, profils continus, corrélation | TP 5 : analyser une trace et corréler des logs |
| **6 : Dashboards, alerting et on-call** | Design de dashboards, Alertmanager, routage, groupement, silences, alertes SLO, runbooks, astreinte, incident | TP 6 : règles d'alerte et simulation d'astreinte |
| **7 : Synthétique, RUM et SLO** | Blackbox, checks synthétiques, RUM/Web Vitals, SLO par parcours, budgets, dépendances et capacité | Atelier : parcours utilisateur et SLO de bout en bout |
| **8 : Tuning et performance** | Scrape, relabeling, cardinalité, TSDB, WAL, compaction, remote write, requêtes, Loki/Tempo/Collector, coût | Atelier : réduire cardinalité et latence de requête |
| **9 : Sécurité, gouvernance et coût** | RBAC/OIDC, TLS/mTLS, multi-tenant, PII, rétention, audit, FinOps de l'observabilité, chargeback | Atelier : pipeline sécurisé et maîtrise des coûts |
| **10 : Opérations SRE et maturité** | Incident, game days, chaos, capacité, changements, budget d'erreur, toil, automatisation, migration, feuille de route | Atelier : retour d'incident et plan de maturité |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie de sources primaires (C) et un aide-mémoire de commandes et de PromQL (D).

## Les principes directeurs

1. **Mesurer ce qui compte pour l'utilisateur.** Un SLO qui ne reflète pas l'expérience réelle (disponibilité, latence, fraîcheur, succès métier) produit des alertes vertes pendant que les clients souffrent.
2. **Alerter sur les symptômes, pas sur toutes les causes.** Les ressources (CPU, mémoire, disque) servent au diagnostic et à la capacité ; l'alerte primaire doit décrire une dégradation de service, sauf pour les signaux qui annoncent une panne imminente.
3. **Chaque alerte a un propriétaire, une action et un runbook.** Une alerte sans action est du bruit ; une alerte qui se déclenche trop souvent finit ignorée.
4. **Réduire la cardinalité à la source.** Les labels à forte cardinalité (utilisateur, trace, URL brute) coûtent cher en mémoire, en stockage et en latence de requête ; ils appartiennent aux logs ou aux traces.
5. **Séparer le diagnostic de la facture.** On conserve assez de détails pour comprendre une panne, pas tous les détails pour toujours. Échantillonnage, agrégation, rétention par palier et enregistrement de règles sont des outils de conception.
6. **Automatiser et versionner.** Configurations, règles d'alerte, dashboards et politiques SLO sont du code : revus, testés, déployés par pipeline et rollbackables.
7. **Une plateforme observable est une plateforme sûre.** Les collecteurs ont accès aux métadonnées, aux logs et parfois aux secrets ; ils doivent être authentifiés, limités, mis à jour et surveillés.
8. **L'astreinte est un système.** Rotations, escalade, charge d'alertes, qualité des runbooks et temps de récupération se mesurent et s'améliorent ; on ne compense pas une mauvaise alerte par de l'héroïsme.
9. **Un incident est une source d'apprentissage.** Le postmortem sans blâme produit des actions vérifiables ; le suivi de ces actions fait partie de la fiabilité.
10. **Le coût fait partie du SLO.** Une facture d'observabilité non maîtrisée pousse à couper les données critiques ; le FinOps de l'observabilité se pilote par la valeur, la rétention et la cardinalité.

## Outils et périmètre

Le cours est **indépendant d'un éditeur** : il utilise Prometheus, Grafana, Alertmanager, OpenTelemetry, Loki, Tempo/Jaeger et des outils courants pour les exercices, puis compare les offres SaaS et cloud (Datadog, Dynatrace, New Relic, Splunk, Elastic, AWS CloudWatch, Azure Monitor, Google Cloud Monitoring) et les solutions open source ou commerciales (VictoriaMetrics, Grafana Mimir, Thanos, Zabbix, Checkmk, Nagios/Icinga, Netdata, Uptime Kuma, Honeycomb, etc.). Les prix et fonctionnalités évoluent : les ordres de grandeur servent à raisonner, pas à contracter.

Ce cours ne remplace pas la documentation officielle de chaque outil ni une formation certifiante. Il fournit les modèles mentaux, les critères de choix, les configurations de référence et les méthodes d'exploitation pour construire une plateforme crédible, la tuner et la défendre en revue de production.
<!-- DETAIL:FIN -->
