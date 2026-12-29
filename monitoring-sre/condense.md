# Version condensée — Monitoring & SRE en pratique

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante.

## L'essentiel en 7 idées

### 1. La fiabilité vue par l'utilisateur

Un monitoring répond à des questions connues ; l'observabilité corrèle métriques, logs, traces et changements pour expliquer l'inattendu, car des graphiques connus seuls ne suffisent pas. Un SLI (Service Level Indicator, indicateur de niveau de service) mesure l'expérience, un SLO (objectif interne) fixe une cible sur une fenêtre et un SLA (contrat externe) prévoit des pénalités. On définit les objectifs du point de vue de l'utilisateur.

[Approfondir : SLI, SLO, SLA →](cours-complet.html#12-sli-slo-sla-ecrire-des-objectifs-utiles)

### 2. Budget d'erreur et politique écrite

Le budget d'erreur est la marge d'échec autorisée par le SLO, et le burn rate sa vitesse de consommation. Sur 30 jours, un SLO de 99,9 % laisse environ 43 minutes d'erreur, et une alerte de burn rate à fenêtres multiples prévient avant l'épuisement. Une politique écrite dit ce qui se passe quand le budget est presque vide : ralentir les livraisons ou prioriser la fiabilité, surtout quand les changements s'accélèrent.

[Approfondir : budget d'erreur et politique →](cours-complet.html#13-budget-derreur-et-politique-derreur)

### 3. Alerter sur les symptômes

Les golden signals sont latence, trafic, erreurs et saturation ; RED (Rate, Errors, Duration) décline les requêtes et USE (Utilization, Saturation, Errors) les ressources. On alerte sur les symptômes utilisateur et le burn rate, puis on diagnostique avec les ressources. Le CPU élevé n'est pas toujours un incident visible par le client : les ressources servent au diagnostic et à la capacité, pas à la page d'astreinte.

[Approfondir : golden signals, USE et RED →](cours-complet.html#14-choisir-les-signaux-golden-signals-use-et-red)

### 4. Métriques, PromQL et cardinalité

Un compteur ne fait qu'augmenter, une jauge monte et descend, un histogramme compte par bornes pour calculer des quantiles. PromQL agrège ces séries avec `rate()` et `histogram_quantile()`. La cardinalité est le nombre de combinaisons de labels : un `user_id` crée des millions de séries, donc on réduit les labels à la source, on surveille mémoire et coût des requêtes, et on garde des requêtes simples.

[Approfondir : PromQL, sélection et agrégation →](cours-complet.html#22-promql-selectionner-agreger-correler)

### 5. Logs, traces et corrélation

Un log structuré encode un événement en champs JSON ; une trace est l'arbre des spans d'une requête, relié par un identifiant de contexte comme `traceparent`, qui propage les identifiants entre services. L'échantillonnage et les exemplars relient métriques et traces sans tout conserver. Sans corrélation, chaque signal reste une énigme.

[Approfondir : traces, spans et contexte →](cours-complet.html#52-traces-spans-contexte-et-echantillonnage)

### 6. Alertes actionnables et astreinte

Une alerte utile a un propriétaire, une sévérité, un runbook (procédure), un tableau de bord et un critère de résolution. Alertmanager groupe, route, inhibe et gère des silences bornés et tracés. La fatigue d'alerte se mesure, car trop de pages non actionnables épuisent l'équipe, et l'astreinte avec postmortems sans blâme transforme chaque incident en amélioration suivie.

[Approfondir : alerting, symptômes et Alertmanager →](cours-complet.html#62-alerting-symptomes-slo-et-alertmanager)

### 7. Sécurité et coût de la plateforme

La plateforme contient des données sensibles (PII) : authentification, RBAC (contrôle d'accès par rôles), TLS/mTLS, isolation multi-tenant, rédaction et audit sont obligatoires. Le FinOps pilote le coût par la valeur, avec rétention par palier, downsampling et échantillonnage ; le TCO (coût total de possession) inclut licences, infrastructure et migration. On échantillonne les traces, on downsampling les vieilles métriques et on rédige les logs : assez de détails pour diagnostiquer, pas tout conserver pour toujours.

[Approfondir : FinOps de l'observabilité →](cours-complet.html#93-finops-de-lobservabilite)

## Les 5 pièges à éviter

- Alerter sur toutes les ressources et noyer le vrai incident.
- Mettre un identifiant ou une URL brute dans un label.
- Poser un silence permanent sans auteur ni expiration.
- Diviser deux taux avant de les agréger sur les mêmes labels.
- Conserver 100 % des logs et traces indéfiniment, jusqu'à saturer stockage et budget.

## Si vous ne retenez que cinq choses

- SLI, SLO et alertes actionnables d'abord.
- On alerte sur les symptômes et le burn rate, pas chaque ressource.
- Cardinalité et volume se maîtrisent à la source.
- Métriques, logs et traces se corrèlent pour diagnostiquer.
- La fiabilité est une boucle : runbooks, astreinte soutenable, postmortems suivis.
