# Annexe A : Glossaire

<!-- ESSENTIEL:DEBUT -->
## En bref

- **Alerte actionnable** : alerte dont le destinataire sait quoi faire, avec un propriétaire, un runbook et un critère de résolution.
- **Astreinte (on-call)** : rotation de personnes responsables de traiter les alertes et incidents en dehors des heures ouvrées.
- **Budget d'erreur** : marge d'échec autorisée par un SLO sur une fenêtre ; complément du SLO (1 − SLO).
- **Burn rate** : vitesse de consommation du budget d'erreur par rapport au rythme soutenable ; un burn rate de 1 consomme exactement le budget sur la fenêtre du SLO.
- **Chaos engineering** : expérimentation contrôlée consistant à injecter des perturbations pour vérifier la résilience d'un système.
- **Error budget policy** : politique écrite décrivant les actions lorsque le budget d'erreur est épuisé ou qu'un burn rate critique est atteint.
- **Golden signals** : latence, trafic, erreurs et saturation, utilisés pour surveiller un service.
- **Game day** : exercice organisé de simulation d'incident pour tester les personnes, les procédures et les outils.
- **Incident** : événement qui dégrade un service au point de menacer un SLO ou la sécurité.
- **MTTD / MTTA / MTTR** : temps moyen de détection, d'acquittement et de rétablissement.
- **Postmortem sans blâme** : analyse d'incident centrée sur les causes système, les actions correctives et l'apprentissage, sans sanction individuelle.
- **RED** : méthode de surveillance des requêtes (rate, errors, duration).
- **Reliability** : capacité d'un système à rendre le service attendu dans les conditions prévues.
- **Runbook** : procédure opérationnelle décrivant diagnostic, actions, rollback et escalade pour une alerte ou un incident.
- **SLA** : contrat externe définissant les engagements de service et leurs conséquences.
- **SLI** : indicateur quantitatif de la qualité de service perçue (succès, latence, fraîcheur, etc.).
- **SLO** : objectif interne de fiabilité sur un SLI et une fenêtre.
- **Toil** : travail manuel, répétitif, sans valeur durable et difficile à automatiser.
- **USE** : méthode de surveillance des ressources (utilisation, saturation, erreurs). - **Cardinalité** : nombre de combinaisons de labels distinctes, donc de séries temporelles actives.
- **Counter** : métrique cumulative monotone, remise à zéro au redémarrage.
- **Exemplar** : lien entre un échantillon de métrique et une trace représentative.
- **Gauge** : métrique instantanée pouvant augmenter ou diminuer.
- **Histogram** : métrique comptant les observations dans des buckets cumulatifs, utilisée pour calculer des quantiles agrégés.
- **Label** : paire clé/valeur identifiant une dimension d'une série.
- **Native histogram** : histogramme à buckets dynamiques stocké dans le TSDB, supporté par les versions récentes de Prometheus et de ses clients.
- **PromQL** : langage de requête de Prometheus.
- **Recording rule** : règle qui pré-calcule une expression PromQL et l'enregistre comme nouvelle série.
- **Série temporelle** : suite d'échantillons `(timestamp, valeur)` identifiée par un nom de métrique et des labels.
- **Summary** : type de métrique calculant des quantiles côté client, non agrégeables entre instances.
- **TSDB** : base de données de séries temporelles.
- **WAL** (*Write-Ahead Log*) : journal d'écriture utilisé par Prometheus pour la durabilité avant compaction.

## Parcours du chapitre

- A.1 Fiabilité et SRE
- A.2 Métriques et PromQL
- A.3 Logs, traces et profils
- A.4 Outils, exploitation et coût
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## A.1 Fiabilité et SRE

- **Alerte actionnable** : alerte dont le destinataire sait quoi faire, avec un propriétaire, un runbook et un critère de résolution.
- **Astreinte (on-call)** : rotation de personnes responsables de traiter les alertes et incidents en dehors des heures ouvrées.
- **Budget d'erreur** : marge d'échec autorisée par un SLO sur une fenêtre ; complément du SLO (1 − SLO).
- **Burn rate** : vitesse de consommation du budget d'erreur par rapport au rythme soutenable ; un burn rate de 1 consomme exactement le budget sur la fenêtre du SLO.
- **Chaos engineering** : expérimentation contrôlée consistant à injecter des perturbations pour vérifier la résilience d'un système.
- **Error budget policy** : politique écrite décrivant les actions lorsque le budget d'erreur est épuisé ou qu'un burn rate critique est atteint.
- **Golden signals** : latence, trafic, erreurs et saturation, utilisés pour surveiller un service.
- **Game day** : exercice organisé de simulation d'incident pour tester les personnes, les procédures et les outils.
- **Incident** : événement qui dégrade un service au point de menacer un SLO ou la sécurité.
- **MTTD / MTTA / MTTR** : temps moyen de détection, d'acquittement et de rétablissement.
- **Postmortem sans blâme** : analyse d'incident centrée sur les causes système, les actions correctives et l'apprentissage, sans sanction individuelle.
- **RED** : méthode de surveillance des requêtes (rate, errors, duration).
- **Reliability** : capacité d'un système à rendre le service attendu dans les conditions prévues.
- **Runbook** : procédure opérationnelle décrivant diagnostic, actions, rollback et escalade pour une alerte ou un incident.
- **SLA** : contrat externe définissant les engagements de service et leurs conséquences.
- **SLI** : indicateur quantitatif de la qualité de service perçue (succès, latence, fraîcheur, etc.).
- **SLO** : objectif interne de fiabilité sur un SLI et une fenêtre.
- **Toil** : travail manuel, répétitif, sans valeur durable et difficile à automatiser.
- **USE** : méthode de surveillance des ressources (utilisation, saturation, erreurs).

## A.2 Métriques et PromQL

- **Cardinalité** : nombre de combinaisons de labels distinctes, donc de séries temporelles actives.
- **Counter** : métrique cumulative monotone, remise à zéro au redémarrage.
- **Exemplar** : lien entre un échantillon de métrique et une trace représentative.
- **Gauge** : métrique instantanée pouvant augmenter ou diminuer.
- **Histogram** : métrique comptant les observations dans des buckets cumulatifs, utilisée pour calculer des quantiles agrégés.
- **Label** : paire clé/valeur identifiant une dimension d'une série.
- **Native histogram** : histogramme à buckets dynamiques stocké dans le TSDB, supporté par les versions récentes de Prometheus et de ses clients.
- **PromQL** : langage de requête de Prometheus.
- **Recording rule** : règle qui pré-calcule une expression PromQL et l'enregistre comme nouvelle série.
- **Série temporelle** : suite d'échantillons `(timestamp, valeur)` identifiée par un nom de métrique et des labels.
- **Summary** : type de métrique calculant des quantiles côté client, non agrégeables entre instances.
- **TSDB** : base de données de séries temporelles.
- **WAL** (*Write-Ahead Log*) : journal d'écriture utilisé par Prometheus pour la durabilité avant compaction.

## A.3 Logs, traces et profils

- **Attribut de span** : paire clé/valeur décrivant une opération (méthode HTTP, code de statut, etc.).
- **Chemin critique** : chaîne de spans qui détermine la durée totale d'une trace.
- **Contexte de trace** : ensemble d'identifiants (`trace_id`, `span_id`, `traceparent`) propagés entre services.
- **Core Web Vitals** : indicateurs d'expérience utilisateur web (LCP, INP, CLS).
- **Échantillonnage en tête / en queue** : décision de conserver une trace avant son début ou après avoir observé la trace complète.
- **Flame graph** : visualisation hiérarchique du temps CPU ou des allocations par pile d'appels.
- **LCP** : *Largest Contentful Paint*, délai d'affichage du plus grand élément visible.
- **Log structuré** : événement encodé en champs (souvent JSON) plutôt qu'en texte libre.
- **Profil continu** : collecte périodique d'échantillons de piles pour analyser la consommation CPU, mémoire ou verrous.
- **RUM** : *Real User Monitoring*, mesure de l'expérience depuis les navigateurs ou applications réels.
- **Span** : unité de travail d'une trace, avec début, durée, statut, attributs et événements.
- **Trace** : arbre de spans décrivant une requête distribuée.
- **W3C Trace Context** : standard de propagation du contexte de trace via les en-têtes HTTP `traceparent` et `tracestate`.

## A.4 Outils, exploitation et coût

- **Alertmanager** : composant de Prometheus qui groupe, route, inhibe et silence les alertes.
- **Blackbox exporter** : exportateur Prometheus qui sonde des endpoints HTTP, TCP, DNS, ICMP ou gRPC.
- **Collector (OpenTelemetry)** : agent ou passerelle qui reçoit, traite et exporte télémétrie.
- **FinOps** : discipline de gestion du coût cloud et technologique par la visibilité, l'allocation et l'optimisation.
- **Haute disponibilité (HA)** : conception permettant de continuer à servir malgré la panne d'un composant.
- **Multi-tenant** : isolation logique de plusieurs organisations ou équipes dans une même plateforme.
- **OTLP** : protocole OpenTelemetry de transport de télémétrie.
- **Pushgateway** : composant permettant à des jobs batch de pousser leurs métriques vers Prometheus.
- **RBAC** : contrôle d'accès basé sur les rôles.
- **Remote write** : mécanisme d'envoi des échantillons Prometheus vers un stockage distant.
- **Rétention** : durée ou volume pendant lequel les données sont conservées.
- **SLO burn-rate alert** : alerte fondée sur la vitesse de consommation du budget d'erreur, généralement multi-fenêtres.
- **Synthétique** : surveillance par sondes automatisées simulant un utilisateur ou un parcours.
- **TCO** : coût total de possession, incluant licences, infrastructure, exploitation, formation et migration.
<!-- DETAIL:FIN -->
