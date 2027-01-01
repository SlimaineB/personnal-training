# Annexe E : Corrigés des TP, ateliers et examen

<!-- ESSENTIEL:DEBUT -->
## En bref

Les corrigés donnent les résultats attendus et les points clés d'analyse. Pour les exercices ouverts, plusieurs réponses sont acceptables si elles sont justifiées, cohérentes avec les définitions et mesurables. **Résultats du script** :

## Parcours du chapitre

- E.1 TP 1 : SLI, SLO et politique d'erreur
- E.2 TP 2 : PromQL et histogramme
- E.3 TP 3 : Dimensionnement et collecteur
- E.4 TP 4 : Matrice de choix et TCO
- E.5 TP 5 : Trace et corrélation de logs
- E.6 TP 6 : Alertes et astreinte
- E.7 Atelier 7 : SLO de parcours « ajout au panier »
- E.8 Atelier 8 : Audit de cardinalité
- E.9 Atelier 9 : Sécurité, gouvernance et coût
- E.10 Atelier 10 : Incident et maturité
- E.11 Corrigé de l'examen : Partie 1 (QCM)
- E.12 Corrigé de l'examen : Partie 2
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Les corrigés donnent les résultats attendus et les points clés d'analyse. Pour les exercices ouverts, plusieurs réponses sont acceptables si elles sont justifiées, cohérentes avec les définitions et mesurables.

## E.1 TP 1 : SLI, SLO et politique d'erreur

**Résultats du script** :

```text
requetes=62198283 echecs=55071 lentes=350080
availability=0.999115 latency_ok=0.994372
budget_requetes=62198.3 utilise=55071 reste=7127.3
burn_6h=0.73 consomme_budget_6h=0.61%
decision=OK
```

**Analyse attendue** :

1. SLI mesurés : disponibilité HTTP (1 − échecs/total) et proportion de requêtes sous 500 ms.
    - Il manque au minimum un SLI de latence au p95/p99, un SLI de succès métier (commande payée, réponse valide), et une mesure au point d'entrée utilisateur (DNS, TLS, load balancer).
    - Les timeouts doivent être comptés comme échecs.

2. Le SLO de 99,9 % est tenu sur 30 jours (0,999115 > 0,999), avec 88,5 % du budget consommé.
    - Le SLO de latence implicite de 99 % est tenu (99,44 %), mais avec une marge plus faible.

3. Le burn rate des 6 dernières heures est de 0,73 : il ne justifie pas une page à lui seul.
    - En revanche, il ne reste que 11,5 % du budget mensuel
    - Une politique prudentielle (gel à 10 % restants) ou un incident ayant consommé 88 % du budget doit déclencher une revue de fiabilité.
    - Le script applique un seuil de gel à 5 % restants, d'où `decision=OK`
    - Il faut discuter ce seuil.

4. Données nécessaires : logs d'accès et d'erreurs corrélés, traces des timeouts, métriques de la base et du réseau, statut des dépendances, taux d'erreur métier, et mesure synthétique externe.
    - Un taux d'erreur applicatif de 0,08 % ne dit pas si les échecs sont des 500, des timeouts ou des réponses métier invalides.


## E.2 TP 2 : PromQL et histogramme

**Résultats** : `p50=0.417s p95=1.625s`, `error_ratio=0.0320 burn=32.00 budget_1h=4.44%`.

**Requêtes attendues** :

```promql
# p95 par service
histogram_quantile(0.95,
  sum by (le, service) (rate(http_request_duration_seconds_bucket[5m])))

# Taux d'erreur 5xx par service
sum by (service) (rate(http_requests_total{code=~"5.."}[5m]))
/
sum by (service) (rate(http_requests_total[5m]))

# Top 3 des services par p95
topk(3, histogram_quantile(0.95,
  sum by (le, service) (rate(http_request_duration_seconds_bucket[5m]))))

# Burn rate sur 1 h (SLO 99,9 %)
(
  sum(rate(http_requests_total{code=~"5.."}[1h]))
  /
  sum(rate(http_requests_total[1h]))
) / 0.001
```

Le p95 est une **estimation par interpolation linéaire** dans le bucket qui contient le rang 0,95 × total.
- Si le bucket est large, l'erreur augmente.
- Un summary calcule des quantiles côté client, mais les quantiles de plusieurs instances ne peuvent pas être agrégés correctement : il faut les moyenner ou les agréger approximativement, ce qui n'a pas le sens d'un quantile global.
- L'histogramme permet `sum by (le)` avant `histogram_quantile`, au prix d'une série par bucket.


## E.3 TP 3 : Dimensionnement et collecteur

**Résultats** : `series_actives=48200`, `echantillons_par_jour=277632000`, `disque_30j=17.7 GB`, `memoire_estimee=168.7 MB`, `scrape_samples_par_seconde=3213`, `alerte=ok`.

**Points clés** :

- Le disque estimé inclut 25 % de marge WAL/index et suppose 1,7 octet par échantillon compressé. En pratique, prévoyez 50 % de marge et mesurez sur vos données.
- Un pipeline OTel doit contenir au minimum `memory_limiter`, `batch`, une file bornée et des retries avec limites. L'exportateur ne doit jamais contenir de jeton en clair : utilisez `${env:...}` ou un gestionnaire de secrets.
- Le collecteur doit s'auto-surveiller : mémoire heap, taille de file, échecs d'envoi, refus du `memory_limiter`, latence d'export.
- Rétention proposée : métriques fines 15 jours dans Prometheus, agrégats 180 jours dans un stockage long terme ; logs 30 jours (audit selon obligation) ; traces 14 jours avec échantillonnage. Les paliers doivent être documentés et testés.

## E.4 TP 4 : Matrice de choix et TCO

**Résultats** : `self_hosted_mensuel=4110 USD`, `saas_mensuel=1570 USD`, `self_hosted_36m=147960 USD`, `saas_36m=56520 USD`, `ecart_36m=-91440 USD`, `decision=saaS`.

**Analyse**

- L'écart vient principalement des 0,25 ETP d'exploitation (2 250 USD/mois) et du stockage.
- Si l'équipe est déjà dédiée, si le volume est plus faible, ou si le SaaS augmente ses prix à l'ingestion, la conclusion peut changer.
- Une matrice de choix doit inclure des critères éliminatoires (conformité, SSO, résidence des données), des critères pondérés, un pilote sur données réelles et une stratégie de sortie.
- Les prix sont illustratifs : ne les utilisez pas comme devis.


## E.5 TP 5 : Trace et corrélation de logs

**Résultats**

- `trace_duree=1900ms spans=7 erreurs=3`, `chemin_critique=frontend/POST /orders -> orders-api/create_order -> payments/POST /authorize -> payments/POST /authorize retry`, `span_le_plus_lent=create_order (1720ms)`, `log_correle=T-7842:retry sur payments`.


**Analyse** :

1. Le span `order` dure 1 720 ms et contient le span `pay` de 1 600 ms : l'essentiel du temps est passé dans l'appel de paiement, pas dans le code de `orders-api`.

2. L'erreur se situe dans `POST /authorize` et son retry :
    - Le span `retry` (900 ms) suit un premier échec et porte le statut ERROR.
    - Le span `INSERT payment` (300 ms) est un indice sur la base, mais la trace montre que le retry domine.

3. Loki : `{app="payments"} |= "T-7842"` ou filtre structuré sur `trace_id` :
    - Elasticsearch : `trace_id: "T-7842"` et `span_id: "retry"`.
    - Les champs `trace_id`, `span_id`, `service`, `level`, `ts` doivent être indexés ou extractibles.

4. Un exemplaire relie un bucket d'histogramme à une trace :
    - Il permet d'ouvrir directement une trace représentative d'un p95 élevé.
    - Limite : tous les buckets ne portent pas d'exemplaire, et l'échantillonnage doit préserver les traces d'erreur.

5. Politique : 100 % des erreurs et des requêtes > 2 s, 5 % des succès :
    - Conservation 14 jours pour les traces et 30 jours pour les logs d'erreur
    - Redaction des données sensibles
    - Vérification du taux de traces conservées.


## E.6 TP 6 : Alertes et astreinte

**Résultats**

- `groupes=[('DiskWillFillIn4Hours', 'node', 1), ('HighLatency', 'search', 1), ('ServiceDown', 'api', 1)]`, `inhibees=4 actives=3`, notifications : `HighLatency/search`, `ServiceDown/api`, `DiskWillFillIn4Hours/node`.
- Burn rates : `5m=32.0 action=page`, `1h=21.0 action=page`, `6h=4.2 action=none`, `24h=2.1 action=none`.


**Analyse** :

1. Les trois instances de `HighErrorRate`/`api` sont regroupées par `(alertname, service)` :
    - Comme `ServiceDown` est actif pour `api`, elles sont inhibées, ainsi que `HighLatency`/`api`.
    - Seule la cause racine est notifiée.

2. Pour limiter l'inhibition aux alertes de même sévérité, utilisez des règles distinctes ou des matchers plus précis (`severity="page"`), et vérifiez avec `amtool config routes test`.
    - Testez toujours qu'une panne indépendante n'est pas masquée.

3. Un `repeat_interval` de 4 h pour les pages et 24 h pour les tickets est un point de départ :
    - À ajuster selon la durée des incidents et la fatigue.
    - Les tickets de capacité peuvent être groupés par équipe.

4. Runbook attendu : vérifier le taux d'erreur par service et par code, consulter les logs/traces, vérifier les déploiements récents, tester la dépendance suspecte, rollback si le déploiement est corrélé, escalader après 15 min sans progrès, communiquer.

5. Pour un SLO de 99,95 % sur 30 jours, le budget est de 0,05 % :
    - Les seuils de burn rate doivent être recalibrés (par exemple page à 14,4× sur 1 h, ticket à 6× sur 6 h) et testés sur l'historique.
    - Un seuil trop bas génère des faux positifs
    - Trop haut, il laisse le budget se consumer.


## E.7 Atelier 7 : SLO de parcours « ajout au panier »

**Exemple de fiche**

- Parcours « ajouter un produit au panier », propriétaire équipe produit checkout, source RUM + sonde synthétique navigateur + traces backend.
- SLI de succès : sessions où l'API `POST /cart/items` répond 2xx/3xx et la confirmation s'affiche / sessions commençant l'ajout.
- SLI de latence : sessions dont le p95 de bout en bout est < 2,5 s.
- SLO indicatif : 99,5 % de succès et 99 % de latence sous 2,5 s sur 30 jours glissants.
- Exclusions : maintenance planifiée annoncée, comptes de test.
- Politique : page si burn rate > 14,4× sur 1 h, ticket si > 6× sur 6 h, revue de capacité si la tendance de latence augmente.


**Points de correction**

- Le SLI doit inclure les échecs de chargement de page et les erreurs JavaScript, pas seulement le code HTTP de l'API.
- Les dépendances (CDN, catalogue, panier, base) ont des budgets indicatifs
- Le calcul de disponibilité composée n'est qu'un ordre de grandeur.
- Le scénario de base en lecture seule doit être testé : le panier peut-il fonctionner en mode dégradé ?
- Les messages utilisateur et le SLO doivent refléter ce mode.


## E.8 Atelier 8 : Audit de cardinalité

**Résultats**

- `series_totales=37684`, `http_requests_total` domine avec 36 000 séries (`user_id` = 2 000), `container_cpu_usage_seconds_total` = 1 600 séries, `http_request_duration_seconds_bucket` = 84 séries
- Après suppression de `user_id`, 1 702 séries et réduction de 95,5 %.


**Réponse attendue**

- Déplacer `user_id` dans les logs/traces ou l'agréger (par exemple par cohorte ou type d'utilisateur)
- Normaliser `route`
- Réduire les buckets à ceux utiles aux SLO
- Supprimer les métriques non consommées
- Ajuster les scrape intervals.
- Vérifier les alertes, dashboards et jointures avant suppression, tester avec `promtool` et comparer `prometheus_tsdb_head_series` avant/après.
- Le tuning des ressources (CPU, RAM) ne doit venir qu'après ces réductions.


## E.9 Atelier 9 : Sécurité, gouvernance et coût

**Réponse attendue**

- Analyse de menaces priorisée (fuite de données de paiement dans les logs, accès trop large à Grafana, collecteur compromis)
- Architecture avec OIDC, RBAC, mTLS, redaction à la source, séparation des logs d'audit, quotas par tenant
- Rétention opérationnelle courte, audit longue et immuable, agrégats de capacité longs
- Allocation des coûts par labels `team`, `service`, `env` et revue mensuelle.
- Cinq actions de réduction : supprimer `user_id` des métriques, échantillonner les traces hors erreurs, réduire la rétention des logs de debug, migrer les métriques anciennes vers un stockage froid, renégocier ou revoir l'architecture SaaS.
- Chaque action doit avoir un gain estimé, un risque et une vérification.


## E.10 Atelier 10 : Incident et maturité

**Corrigé indicatif** :

1. **Sévérité** : SEV1 si le paiement est bloqué pour une large part des clients avec impact financier direct :
    - Sinon SEV2 (dégradation significative d'un service critique).
    - Dans le scénario, l'absence de contournement et le parcours critique justifient au minimum SEV2 avec communication direction, et SEV1 si les indicateurs confirment un blocage large.
    - Rôles : commandant d'incident, opérations, communication, scribe
    - Support client et direction informés.

2. **Causes contributives** : déploiement sans canary ni test de calcul de taxe :
    - Alerte trop lente (seuil/fenêtre inadaptés)
    - Alertes dupliquées par pod et absence de groupement
    - Runbook de rollback obsolète et non testé
    - Déploiement le vendredi soir sans garde-fou
    - Communication réactive (support informé par un client)
    - Actions du postmortem précédent non suivies
    - Absence d'annotation de déploiement sur les dashboards.

3. **Six actions** : (a) canary + rollback automatique sur burn rate (équipe plateforme) 30 jours : 100 % des déploiements critiques :
    - (b) tests de calcul de taxe et sonde synthétique checkout (équipe checkout) 14 jours, sonde couvre 5 scénarios
    - (c) alerte SLO multi-fenêtres et groupement Alertmanager (SRE) 14 jours : MTTD < 3 min, < 10 notifications par incident
    - (d) mise à jour et test du runbook de rollback (équipe checkout) 7 jours, game day réussi
    - (e) politique de changement le vendredi et budget d'erreur (management + SRE) 30 jours, aucune modification non urgente sans canary
    - (f) suivi des actions de postmortem (SRE) immédiat : 100 % des actions avec propriétaire et échéance.

4. **Budget d'erreur** : si le budget est sain, le déploiement peut être autorisé avec canary et rollback :
    - S'il est épuisé ou si le burn rate est critique, les changements non urgents sont gelés.
    - Pour les trois prochains déploiements : canary 5 % → 25 % → 100 %, analyse automatique des erreurs/latence entre les paliers, rollback automatique si le burn rate dépasse le seuil, pas de déploiement majeur le vendredi sans astreinte renforcée.

5. **Astreinte** : mesurer le nombre de pages par garde, le taux d'alertes actionnables, le MTTA et le nombre de doublons par incident.
    - Game day : simuler une régression de taxe en préproduction, déclencher le runbook, mesurer MTTD/MTTR, vérifier la communication et le rollback, puis débriefer et mettre à jour les actions.


## E.11 Corrigé de l'examen : Partie 1 (QCM)

1. B : 99,9 % de 30 jours = 0,1 % × 43 200 min = 43,2 min.

2. B, vitesse de consommation du budget d'erreur.

3. C, counter.

4. A, `rate` renvoie un débit par seconde et gère les resets.

5. C, `user_id`.

6. B, éviter de compter deux fois les mêmes séries.

7. B, jobs batch de courte durée.

8. B, chaîne de spans qui détermine la durée totale.

9. B, un flux par trace explose l'index et le coût.

10. B, conservation des traces en erreur/lentes après observation complète.

11. A, regroupement des alertes similaires.

12. B, masquage des alertes cibles par une source plus grave.

13. B, taux d'échec ou latence du parcours dépassant le SLO.

14. A : LCP, INP, CLS.

15. B, détection externe indépendante du trafic réel.

16. B, au début du pipeline, avant les processeurs coûteux.

17. B, retarde la détection des pertes, consomme de la mémoire et masque une panne durable.

18. B : OIDC/SSO avec RBAC par équipe et environnement.

19. A, travail manuel répétitif sans valeur durable.

20. B, actions avec propriétaire, échéance et critère de vérification.


## E.12 Corrigé de l'examen : Partie 2

### Exercice 1

1. Budget = 20 000 000 × (1 − 0,999) = 20 000 requêtes.
    - Taux observé = 4 000 / 20 000 000 = 0,0002 = 0,02 %.
    - Budget consommé = 4 000 / 20 000 = 20 %.
    - Reste = 16 000 requêtes (80 %).

2. Burn rate = 0,08 / 0,001 = 80.
    - À ce rythme, le budget mensuel serait consommé en 30 jours / 80 = 0,375 jour ≈ 9 heures.
    - Il faut alerter immédiatement (page) et agir.

3. Exemple pour 99,9 % sur 30 jours : page si burn rate > 14,4 sur 1 h et > 14,4 sur 5 min (environ 2 % du budget en 1 h) :
    - Ticket si burn rate > 6 sur 6 h et sur 24 h (environ 5 % en 6 h).
    - Les seuils exacts se calent sur l'historique et la politique
    - Les fenêtres courtes détectent les pannes aiguës, les longues les dérives lentes.

4. Actions : geler les changements non urgents :
    - Ouvrir un incident et un postmortem
    - Prioriser les correctifs de fiabilité et revoir les alertes/SLO
    - Communiquer la décision et documenter les exceptions.

5. Exemple : SLI = proportion de requêtes `POST /payments` dont la durée < 800 ms :
    - SLO = 99 % sur 30 jours glissants
    - Source = proxy d'entrée/APM, avec mesure RUM en complément.
    - Vérifier que les timeouts et erreurs sont comptés comme mauvais.


### Exercice 2

1. `sum by (service) (rate(http_requests_total{code=~"5.."}[5m])) / sum by (service) (rate(http_requests_total[5m]))`.
    - Protéger contre la division par zéro si nécessaire (`and` sur le dénominateur > 0).

2. `histogram_quantile(0.95, sum by (le, service) (rate(http_request_duration_seconds_bucket[5m])))`.

3. `topk(10, count by (__name__) ({__name__=~".+"}))` :
    - En production, préférer `/api/v1/status/tsdb` ou `promtool tsdb analyze` pour éviter une requête coûteuse.

4. Recording rule et alerte :


```yaml
groups:
- name: api-slo
  rules:
  - record: job:http_error_ratio:rate5m
    expr: |
      sum by (service) (rate(http_requests_total{code=~"5.."}[5m]))
      /
      sum by (service) (rate(http_requests_total[5m]))
  - alert: APIHighErrorRate
    expr: job:http_error_ratio:rate5m{service="api"} > 0.02
    for: 2m
    labels:
      severity: page
      team: payments
    annotations:
      summary: "Taux d'erreur API supérieur à 2 %"
      description: "Ratio actuel {{ $value | humanizePercentage }} sur 5 min."
      runbook_url: "https://runbooks.example/api/high-error-rate"
```

5. Erreur : sans agrégation ni `ignoring(code)`, le numérateur et le dénominateur matchent les mêmes séries (même `service`, `method` et `code`), donc le ratio vaut `1` pour chaque série 5xx et la moyenne vaut `1` : l'expression ne mesure pas du tout le taux d'erreur.
    - Corriger en agrégeant séparément numérateur et dénominateur : `sum(rate(http_requests_total{code=~"5.."}[5m])) / sum(rate(http_requests_total[5m]))`, éventuellement `by (service)`, puis agréger si nécessaire.
    - Attention aussi à la moyenne non pondérée : une instance à faible trafic ne doit pas peser autant qu'une instance à fort trafic.


### Exercice 3

1. Séries actives = 800 × 150 + 20 000 = 140 000.
    - Débit = 140 000 / 15 = 9 333 échantillons/s.
    - Échantillons/jour = 140 000 × 5 760 = 806 400 000.
    - Disque pour 60 jours = 806 400 000 × 60 × 1,7 × 1,25 ≈ 102,8 milliards d'octets ≈ 103 GB (décimal), soit environ 96 GiB.
    - Prévoir au moins 150 GB avec marge opérationnelle et mesurer la compression réelle.

2. Actions : supprimer `user_id` des métriques (le déplacer dans logs/traces ou l'agréger) :
    - Normaliser `route` (gabarit `/product/:id`)
    - Réduire les buckets de 25 à 8–12 adaptés aux SLO
    - Supprimer les métriques non consommées
    - Éventuellement augmenter le scrape interval des cibles peu critiques.
    - Impact : la métrique dominante peut passer de plusieurs centaines de milliers de séries à quelques dizaines, avec baisse de la mémoire, du disque et de la latence de requête.

3. Exemple : Prometheus local pour la collecte + VictoriaMetrics ou Mimir pour la longue durée et le multi-tenant.
    - Critères : simplicité d'exploitation, coût de stockage/compression, support PromQL et multi-tenant, HA, compétences de l'équipe.
    - Surveiller Prometheus (séries, WAL, compaction, remote write), le stockage long terme (ingestion, requêtes, cache, espace), les collecteurs (mémoire, files, erreurs), Alertmanager et Grafana.

4. Rétention : métriques fines 15–30 jours, agrégats 6–12 mois :
    - Logs applicatifs 7–30 jours, audit selon obligation
    - Traces 7–14 jours avec échantillonnage en queue.
    - Garde-fous : limites de cardinalité et de débit par tenant, alertes de budget, rétention par palier, échantillonnage, suppression des données non consultées.


### Exercice 4

1. Voir E.10 : SEV1 si paiement largement bloqué avec impact financier majeur, sinon SEV2 :
    - Rôles commandant d'incident, opérations, communication, scribe
    - Direction et support informés dès la confirmation d'un impact client significatif.

2. Causes : absence de canary et de test de taxe :
    - Alerte trop lente
    - 45 notifications pour 6 alertes (doublons par pod, pas de groupement)
    - Runbook de rollback obsolète
    - Changement le vendredi soir
    - Communication tardive et réactive
    - Actions du postmortem précédent non suivies
    - Absence d'annotation de déploiement.

3. Voir les six actions de E.10, avec propriétaire, échéance et indicateur.

4. Si le budget d'erreur est épuisé ou faible, appliquer la politique d'erreur : geler les changements non urgents, renforcer les tests et le canary.
    - Pour les trois prochains déploiements : canary progressif, analyse automatique des SLO entre paliers, rollback automatique si le burn rate dépasse le seuil, éviter les déploiements majeurs le vendredi sans astreinte et plan de rollback testé.

5. Améliorations mesurables : réduire les pages par garde et le taux de doublons :
    - Augmenter le taux d'alertes actionnables et réduire le MTTA.
    - Game day : simuler une régression de taxe en préproduction, dérouler le runbook, mesurer MTTD/MTTR, vérifier la communication et le rollback, débriefer et mettre à jour les actions.
<!-- DETAIL:FIN -->
