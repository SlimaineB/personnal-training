# Examen final : Monitoring & SRE

<!-- ESSENTIEL:DEBUT -->
## En bref

**Consignes** : répondez de manière concise mais justifiée. Pour les calculs, indiquez la formule et l'unité. Pour les requêtes PromQL et les configurations, la lisibilité et la justesse priment sur la longueur. Les corrigés se trouvent en **annexe E**. Pour chaque question, une seule réponse est correcte.

## Parcours du chapitre

- Partie 1 : QCM (20 questions, 1 point chacune)
- Partie 2 : Exercices (4 exercices, 20 points chacun)
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 2 heures · **Matériel autorisé** : calculatrice, notes personnelles d'une page, documentation officielle en ligne en cas d'examen ouvert · **Total** : 100 points.

**Consignes** : répondez de manière concise mais justifiée. Pour les calculs, indiquez la formule et l'unité. Pour les requêtes PromQL et les configurations, la lisibilité et la justesse priment sur la longueur. Les corrigés se trouvent en **annexe E**.

## Partie 1 : QCM (20 questions, 1 point chacune)

Pour chaque question, une seule réponse est correcte.

1. Un SLO de disponibilité de 99,9 % sur 30 jours autorise environ :
   - A. 4 min 22 d'indisponibilité
   - B. 43 min 12 d'indisponibilité
   - C. 7 h 18 d'indisponibilité
   - D. 10 min d'indisponibilité

2. Le **burn rate** d'un SLO mesure :
   - A. Le nombre de pages reçues par l'astreinte
   - B. La vitesse de consommation du budget d'erreur par rapport au rythme soutenable
   - C. Le ratio entre trafic et capacité CPU
   - D. La durée moyenne d'un incident

3. Quel type de métrique Prometheus est le plus adapté pour compter des requêtes HTTP ?
   - A. Gauge
   - B. Summary
   - C. Counter
   - D. Histogram

4. Pourquoi `rate(metric[5m])` est-il préféré à `delta(metric[5m])` pour un counter ?
   - A. `rate` gère les réinitialisations du counter et renvoie un débit par seconde
   - B. `delta` ne fonctionne pas sur les counters
   - C. `rate` supprime automatiquement les labels
   - D. `delta` est réservé aux histogrammes

5. Le label qui fait le plus exploser la cardinalité parmi les suivants est :
   - A. `service`
   - B. `env`
   - C. `user_id`
   - D. `http_method`

6. Avec deux Prometheus qui scrapent les mêmes cibles, la déduplication sert à :
   - A. Chiffrer les métriques
   - B. Éviter de compter deux fois les mêmes séries lors des requêtes
   - C. Réduire le nombre de labels
   - D. Remplacer Alertmanager

7. Le Pushgateway est principalement adapté :
   - A. Aux services permanents à fort trafic
   - B. Aux jobs batch de courte durée
   - C. À la collecte des logs
   - D. Au stockage longue durée

8. Dans une trace distribuée, le **chemin critique** est :
   - A. La liste de toutes les erreurs de la trace
   - B. La chaîne de spans qui détermine la durée totale de la requête
   - C. Le span le plus ancien uniquement
   - D. Le nombre total de spans

9. Pourquoi un `trace_id` ne doit-il pas être un label Loki ?
   - A. Loki interdit les valeurs hexadécimales
   - B. Il crée un flux par trace, ce qui explose l'index et le coût
   - C. Il empêche la recherche plein texte
   - D. Il est trop court

10. L'échantillonnage **en queue** des traces permet surtout :
    - A. De réduire la latence du frontend
    - B. De conserver toutes les traces en erreur ou lentes après avoir vu la trace complète
    - C. De supprimer les logs
    - D. D'éviter la propagation du contexte

11. Dans Alertmanager, `group_by` sert à :
    - A. Regrouper les alertes similaires en une notification
    - B. Chiffrer les notifications
    - C. Réduire la cardinalité Prometheus
    - D. Remplacer les silences

12. Une règle d'**inhibition** Alertmanager :
    - A. Supprime définitivement l'alerte source
    - B. Masque des alertes cibles quand une alerte source plus grave est active
    - C. Envoie une alerte à tous les canaux
    - D. Modifie le seuil de la règle PromQL

13. Quel signal est le plus adapté comme alerte primaire de symptôme pour un parcours critique ?
    - A. CPU > 70 % sur un nœud
    - B. Taux d'échec ou latence du parcours dépassant le SLO
    - C. Nombre de pods en cours d'exécution
    - D. Taille de l'image Docker

14. Les Core Web Vitals incluent :
    - A. LCP, INP et CLS
    - B. MTTR, MTTD et MTBF
    - C. SUM, AVG et P99
    - D. RED, USE et GOLDEN

15. La surveillance synthétique est particulièrement utile pour :
    - A. Remplacer toutes les traces
    - B. Détecter les pannes de disponibilité et les régressions depuis l'extérieur, indépendamment du trafic réel
    - C. Calculer la cardinalité des métriques
    - D. Stocker les logs d'audit

16. Dans OpenTelemetry Collector, `memory_limiter` doit généralement être placé :
    - A. Après tous les exporters
    - B. Au début du pipeline, avant les processeurs coûteux
    - C. Uniquement sur les agents de logs
    - D. Dans Grafana

17. Une file `sending_queue` de remote write démesurément grande :
    - A. Améliore toujours la latence des requêtes PromQL
    - B. Retarde la détection des pertes, consomme de la mémoire et peut masquer une panne durable du backend
    - C. Supprime le besoin de métriques
    - D. Réduit la cardinalité

18. Quel contrôle protège le mieux l'accès humain à Grafana dans une grande organisation ?
    - A. Un mot de passe partagé dans un fichier YAML
    - B. OIDC/SSO avec RBAC par équipe et environnement
    - C. HTTP en clair sur le réseau interne
    - D. Un seul compte administrateur pour tous les utilisateurs

19. Le **toil** désigne :
    - A. Le temps passé sur des tâches manuelles, répétitives et sans valeur durable
    - B. Les alertes de sécurité
    - C. La latence p99 du stockage
    - D. Le budget d'erreur d'un service

20. Un postmortem sans blâme efficace se reconnaît surtout à :
    - A. Sa longueur
    - B. Des actions correctives avec propriétaire, échéance et critère de vérification
    - C. La désignation d'un responsable à sanctionner
    - D. L'absence de chronologie

## Partie 2 : Exercices (4 exercices, 20 points chacun)

### Exercice 1 : SLO, budget d'erreur et politique (20 points)

Un service de paiement traite 20 millions de requêtes sur 30 jours glissants. Son SLO de disponibilité est de 99,9 %. Sur la fenêtre, 4 000 requêtes ont échoué (erreurs applicatives et timeouts).

1. Calculez le budget d'erreur en nombre de requêtes, le taux d'erreur observé, le budget consommé en pourcentage et le budget restant. (6 pts)
2. Le taux d'erreur des 30 dernières minutes est de 8 %. Calculez le burn rate sur cette fenêtre et expliquez ce que signifie un burn rate de 80 pour la fenêtre de 30 jours. (4 pts)
3. Proposez une alerte multi-fenêtres : seuils indicatifs pour une page et pour un ticket, sur quelles fenêtres, et pourquoi. (4 pts)
4. Rédigez les trois premières actions de la politique d'erreur si le budget est épuisé. (3 pts)
5. Proposez un second SLI (latence) : formule, seuil, fenêtre, et source de mesure. (3 pts)

### Exercice 2 : PromQL et règles (20 points)

On dispose des métriques suivantes : `http_requests_total{service,method,code}`, `http_request_duration_seconds_bucket{service,le}` et `up{job,instance}`.

1. Écrivez la requête du taux d'erreur 5xx par service sur 5 minutes. (4 pts)
2. Écrivez la requête du p95 de latence par service sur 5 minutes avec des histogrammes. (4 pts)
3. Écrivez une requête d'audit qui affiche les 10 métriques ayant le plus de séries actives. (4 pts)
4. Transformez l'expression d'erreur en recording rule `job:http_error_ratio:rate5m`, puis écrivez une alerte `APIHighErrorRate` à 2 % pendant 2 minutes avec labels `severity: page`, `team: payments`, et annotations utiles. (5 pts)
5. Identifiez l'erreur dans cette expression et corrigez-la : `avg(rate(http_requests_total{code=~"5.."}[5m]) / rate(http_requests_total[5m]))`. Expliquez pourquoi le calcul est trompeur. (3 pts)

### Exercice 3 : Architecture, cardinalité et coût (20 points)

Une plateforme scrape 800 cibles, avec en moyenne 150 séries par cible, 20 000 séries supplémentaires, un intervalle de 15 s et 60 jours de rétention dans Prometheus local. Elle ingère aussi 80 GB/jour de logs et 20 GB/jour de traces.

1. Estimez les séries actives et le débit d'échantillons par seconde. Proposez un dimensionnement de disque avec une compression supposée de 1,7 octet par échantillon et 25 % de marge WAL/index. (6 pts)
2. Deux métriques dominent : `http_requests_total` avec le label `user_id` et `http_request_duration_seconds_bucket` avec 25 buckets et `route` non normalisée. Proposez trois actions de réduction de cardinalité et leur impact attendu. (5 pts)
3. Choisissez une architecture de longue durée (Prometheus + Thanos, Mimir, VictoriaMetrics ou SaaS) et justifiez en trois critères. Quels composants surveillez-vous ? (5 pts)
4. Rédigez un plan de rétention par signal (métriques, logs, traces) et deux garde-fous de coût. (4 pts)

### Exercice 4 : Incident, astreinte et maturité (20 points)

Vendredi 18 h, un déploiement du service `checkout` introduit une erreur de calcul de taxe. Les erreurs 500 augmentent à 18 h 05. L'alerte `HighErrorRate` se déclenche à 18 h 17. L'astreinte reçoit 45 notifications pour 6 alertes réelles, dont des doublons par pod. Le runbook de rollback date de deux ans et référence un ancien pipeline. Le rollback est effectué à 18 h 38. La direction est informée à 18 h 55 par un message du support client.

1. Classez l'incident (SEV1 à SEV4) et justifiez. Quels rôles auraient dû être actifs ? (4 pts)
2. Relevez au moins cinq causes contributives à différents niveaux (déploiement, alerting, astreinte, documentation, communication, organisation). (5 pts)
3. Rédigez un plan de six actions correctives avec propriétaire, échéance indicative et indicateur de succès. (6 pts)
4. Expliquez comment le budget d'erreur aurait pu modifier la décision de déployer le vendredi soir, et quel arbitrage vous proposez pour les trois prochains déploiements. (3 pts)
5. Proposez deux améliorations d'astreinte mesurables et un exercice de game day pour tester le nouveau runbook. (2 pts)
<!-- DETAIL:FIN -->
