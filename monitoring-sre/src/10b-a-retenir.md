# À retenir — Monitoring & SRE en pratique

Cette fiche condense les notions à savoir expliquer avant un entretien ou une revue de fiabilité sur une plateforme de monitoring et de SRE (Site Reliability Engineering, ingénierie de fiabilité). Elle se lit seule et définit chaque terme, mais ne remplace pas les travaux pratiques (TP). Utilisez-la comme carte de révision.

## Les notions expliquées simplement

**1. Monitoring et observabilité.** Le monitoring surveille des questions connues : le service répond-il, quel taux d'erreur ? L'observabilité répond à des questions imprévues en corrélant métriques, logs, traces et changements. C'est le compteur de vitesse face aux capteurs d'un avion : le second explique une panne inédite. Des graphiques connus seuls ne diagnostiquent pas l'imprévu.

**2. SLI, SLO, SLA et budget d'erreur.** Un SLI (Service Level Indicator, indicateur de niveau de service) mesure l'expérience : succès, latence, fraîcheur. Un SLO (Service Level Objective, objectif de niveau de service) fixe une cible interne sur une fenêtre, par exemple 99,9 % sur 30 jours ; un SLA (Service Level Agreement) est un contrat externe avec pénalités. Le budget d'erreur est la marge autorisée (≈43 minutes sur 30 jours à 99,9 %), le burn rate sa vitesse de consommation. C'est le réservoir restant : une politique d'erreur écrite dit quoi faire quand il est vide.

**3. Golden signals, RED et USE.** Les golden signals sont latence, trafic, erreurs et saturation. RED (Rate, Errors, Duration) décline côté requêtes : débit, erreurs, durée. USE (Utilization, Saturation, Errors) décline côté ressources : utilisation, saturation, erreurs. Exemple : RED demande « le client souffre-t-il ? », USE « quelle ressource va lâcher ? ». On alerte sur les symptômes, on garde les ressources pour le diagnostic et la capacité.

**4. Métriques, PromQL et cardinalité.** Une métrique est une série temporelle nommée et étiquetée par des labels (dimensions clé-valeur) : counter (compteur monotone), gauge (valeur instantanée), histogram (bornes `le` pour quantiles agrégés), summary (quantiles côté client). PromQL est le langage de Prometheus (`rate()`, `histogram_quantile()`). La cardinalité est le nombre de combinaisons de labels : un `user_id` crée des millions de séries et coûte cher. Comme un classeur par visiteur : le meuble explose. On garde des labels agrégés et on déplace les identifiants vers logs et traces.

**5. Collecte, stockage et rétention.** Prometheus lit périodiquement `/metrics` sur chaque cible : c'est le scrape (pull). Un exporter expose les métriques d'un tiers ; le Pushgateway stocke la dernière valeur d'un job batch. OpenTelemetry (OTel) est un standard : son collecteur enchaîne receivers, processors (filtrage, confidentialité) et exporters. Les métriques vivent dans une TSDB (Time Series Database, base de séries temporelles) avec un WAL (Write-Ahead Log, journal d'écriture anticipée) ; remote write et haute disponibilité (HA) complètent. La rétention est la durée ou le volume conservé : le WAL est le brouillon, la rétention décide combien de cahiers restent au grenier. Un mauvais dimensionnement sature disque et mémoire.

**6. Logs, traces, profils et externe.** Un log structuré encode un événement en champs (souvent JSON). Une trace est l'arbre des spans d'une requête ; un span a durée, statut, attributs et parent, et le contexte W3C (`traceparent`) propage les identifiants. L'échantillonnage garde certaines traces en tête (avant le début) ou en queue (après la complète) ; un exemplar relie une métrique à une trace. Le profiling continu produit un flame graph du temps CPU. La surveillance synthétique (Blackbox) simule un utilisateur externe ; le RUM (Real User Monitoring) mesure les vrais utilisateurs via les Core Web Vitals (LCP affichage, INP réactivité, CLS stabilité). Une trace montre où la requête ralentit, les logs la requête SQL : sans corrélation, on perd du temps.

**7. Dashboards, alerting et astreinte.** Un dashboard répond à une question précise : synthèse (SLO, golden signals), diagnostic, ressources. Une alerte actionnable a propriétaire, sévérité, runbook (procédure), lien dashboard et critère de résolution. On alerte sur les symptômes avec durée `for` et fenêtres multiples. Alertmanager groupe par labels, route vers page ou ticket, inhibe les symptômes dérivés d'une cause plus grave et gère des silences tracés. La fatigue d'alerte se mesure : trop de pages non actionnables épuisent l'astreinte. Le postmortem sans blâme produit des actions suivies.

**8. Tuning, sécurité, coût et maturité.** Le tuning commence par diagnostiquer : cardinalité, intervalle de scrape, relabeling (`relabel_configs` avant scrape, `metric_relabel_configs` après), recording rules, downsampling et `sample_limit`. Le head block est la partie récente mutable de la TSDB ; une requête coûte selon les séries balayées et les points de la plage. La plateforme contient des données sensibles (PII) : RBAC (contrôle d'accès par rôles), TLS/mTLS, isolation multi-tenant, rédaction et audit. Le FinOps pilote le coût par la valeur via showback ou chargeback ; le TCO (Total Cost of Ownership) inclut licences, infrastructure et migration. Le toil (travail manuel répétitif) s'automatise ; MTTD, MTTA et MTTR mesurent détection, acquittement et rétablissement, testés par game days et chaos engineering.

## L'essentiel en 10 idées

1. **Un monitoring n'existe que s'il aide à décider.** Chaque métrique, dashboard ou alerte répond à une question et désigne un acteur.
2. **La fiabilité se définit du point de vue de l'utilisateur.** Un SLO d'expérience vaut mieux qu'un SLO machine.
3. **Le budget d'erreur arbitre livraison et fiabilité.** Écrit, il devient une politique ; sinon, il reste un chiffre ignoré.
4. **Alerter sur les symptômes, diagnostiquer avec les causes.** Les ressources servent au diagnostic et à la capacité.
5. **Chaque alerte a un propriétaire et une action.** Sans runbook ni critère, elle fatigue et finit silencée.
6. **La cardinalité se réduit à la source.** On déplace les identifiants vers logs et traces sans perdre l'observabilité.
7. **Métriques, logs et traces se corrèlent.** Un exemplar relie un pic à une opération ; sinon chaque signal reste une énigme.
8. **Séparer la facture du diagnostic.** Assez de détails pour comprendre, pas tous pour toujours : échantillonnage et rétention par palier.
9. **La plateforme est un système à sécuriser.** Authentification, RBAC, TLS, isolation, rédaction PII et audit font partie du service.
10. **L'astreinte et les incidents s'améliorent par la boucle.** Runbooks testés, game days et postmortems sans blâme produisent des actions suivies.

## Le modèle mental en une page

```text
Cibles (services, nœuds, bases, jobs batch, navigateurs, sondes externes)
        │  expose /metrics, logs, traces, profils
        ▼
Collecte : Prometheus (pull / scrape), exporters, Pushgateway,
           OTel Collector (receivers → processors → exporters)
        │
        ▼
Stockage : TSDB (head block, WAL, blocs), remote write,
           rétention, downsampling, Loki/Tempo
        │
        ├──► Requêtes PromQL / LogQL / TraceQL ──► dashboards de décision
        │
        └──► Règles d'alerte (seuil, multi-fenêtres, burn rate)
                    │
                    ▼
              Alertmanager : groupement, routage, inhibition, silence
                    │
                    ▼
              Astreinte : page ou ticket ──► runbook + dashboard
                    │
                    ▼
              Diagnostic : métriques, logs, traces, changements
                    │
                    ▼
              Résolution, postmortem, actions ──► retour aux SLO
```

Les données naissent chez la cible, traversent un pipeline qui peut les filtrer ou les perdre, puis servent à observer ou agir. Chaque flèche est un point de panne et de coût ; on remonte depuis le symptôme.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Service dégradé | Dashboard de service et calcul du taux d'erreur | SLO, golden signals, déploiements récents | Regarder le CPU avant l'impact utilisateur |
| Cible injoignable | `up{job="api"} == 0` et `absent(up{job="api"} == 1)` | Cibles manquantes distinctes des cibles en échec | Oublier que `absent()` couvre l'absence totale de série |
| Nouvelle règle d'alerte | `promtool check rules rules.yml` et `promtool test rules tests.yml` | Syntaxe, seuils, durée `for`, labels | Déployer une règle non testée sur des cas historiques |
| Alerte trop bruyante | `amtool alert query` puis revoir `group_by`, inhibition et routes | Groupement, alertes redondantes, `repeat_interval` | Poser un silence permanent sans auteur ni expiration |
| Audit de cardinalité | `topk(10, count by (__name__) ({__name__=~".+"}))` | Métriques et labels qui créent le plus de séries | Supprimer la métrique entière au lieu du mauvais label |
| Latence p95 élevée | `histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))` | Buckets, agrégation par `le`, plage temporelle | Calculer une moyenne de quantiles ou oublier le `rate` |
| Trace lente | Suivre l'exemplar ou le `trace_id` vers la trace complète | Chemin critique, temps propre des spans, dépendance lente | Désigner le premier span ou le service le plus bruyant |
| Accès ou données sensibles | Vérifier RBAC, TLS/mTLS, rédaction PII et journaux d'audit | Qui lit quoi, champs masqués, secrets exposés | Exporter des métriques ou logs en clair vers un tiers |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Alerter sur toutes les ressources | Fatigue d'alerte et vrai incident manqué | Page sur symptômes et burn rate, ressources en diagnostic ou ticket |
| Mettre `user_id` ou l'URL brute dans un label | Cardinalité et coût explosifs, requêtes lentes | Labels agrégés, identifiants déplacés vers logs ou traces |
| Diviser deux taux avant de les agréger | Ratio faux quand les séries ne s'apparient pas | Agréger numérateur et dénominateur avec le même `by`, puis diviser |
| Seuil unique sans `for` ni hystérésis | Alertes qui clignotent et bruitent | Durée `for`, fenêtres multiples, hystérésis et tests historiques |
| Silence manuel oublié | Alerte désactivée sans que personne ne le sache | Silence borné, tracé avec auteur, motif et expiration |
| Tout conserver à 100 % pour toujours | Facture insoutenable et stockage saturé | Rétention par palier, échantillonnage, downsampling et recording rules |

## Ce qu'il faut savoir expliquer à l'oral

**Quelle différence entre SLI, SLO et SLA ?** Le SLI mesure, le SLO fixe une cible interne, le SLA est un contrat externe avec pénalités.

**À quoi sert le budget d'erreur ?** C'est la marge d'échec du SLO ; il arbitre livraison et fiabilité et déclenche une politique écrite quand il se consume trop vite.

**Pourquoi réduire la cardinalité plutôt qu'ajouter des serveurs ?** La cardinalité augmente mémoire, disque et coût des requêtes ; ajouter du CPU masque une conception inefficace.

**Quelle différence entre counter, gauge et histogramme ?** Le counter ne fait qu'augmenter (débit via `rate`), le gauge monte et descend, l'histogramme compte par bucket pour calculer des quantiles.

**Pull ou push, et quand utiliser Pushgateway ?** Prometheus fait surtout du pull ; Pushgateway sert aux jobs batch non scrapables, pas aux services longs.

**Pourquoi alerter sur les symptômes ?** L'utilisateur subit la latence ou les erreurs, pas le CPU ; les causes servent au diagnostic, sauf panne imminente.

## Mini-scénario

1. **14 h 02 — Page d'astreinte.** Le burn rate du SLO du parcours « ajout au panier » dépasse le seuil sur deux fenêtres ; l'astreinte reçoit dashboard et runbook.
2. **14 h 04 — Confirmation.** Le dashboard montre des erreurs 5xx et une latence p95 en hausse sur le service panier, avec un déploiement à 13 h 58.
3. **14 h 07 — Diagnostic aval.** Les traces désignent le service de stock ; les logs corrélés par `trace_id` révèlent des timeouts vers une base, et `up` confirme que les cibles sont scrapées.
4. **14 h 10 — Remédiation.** Seules les instances de la nouvelle version souffrent et le pool sature ; le pipeline déclenche le rollback et les erreurs baissent.
5. **14 h 18 — Vérification et apprentissage.** Le burn rate repasse sous le seuil ; le postmortem identifie le pool mal réglé et ajoute un test de charge et une alerte précoce.

## Si vous ne retenez que cinq choses

1. **Un monitoring n'existe que s'il aide à décider : SLI, SLO et alertes actionnables d'abord.**
2. **On alerte sur les symptômes utilisateur et le burn rate, pas sur chaque ressource.**
3. **La cardinalité et le volume se maîtrisent à la source : labels agrégés, identifiants dans logs et traces.**
4. **Métriques, logs et traces se corrèlent pour diagnostiquer ; sans contexte, chaque signal ment à moitié.**
5. **La fiabilité est une boucle : runbooks, astreinte soutenable, postmortems sans blâme et actions vérifiées.**
