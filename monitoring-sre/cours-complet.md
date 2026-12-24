# Avant-propos — mode d'emploi

Ce cours s'adresse aux **SRE, DevOps, platform engineers, ingénieurs production et responsables d'astreinte** qui veulent construire une plateforme de monitoring et d'observabilité utile, fiable et économiquement tenable. Il ne se limite pas à installer Prometheus et Grafana : il explique les concepts SRE (SLI, SLO, budget d'erreur, temps de détection, temps de rétablissement, toil), compare les outils du marché, détaille le tuning des collecteurs et du stockage, et propose des pratiques d'alerte, d'astreinte et de gestion d'incident réellement applicables en production.

Le fil rouge est simple : **un monitoring n'existe que s'il aide à prendre une décision**. Une métrique qui n'est jamais consultée, une alerte que personne ne traite, un tableau de bord que personne ne comprend ou une facture d'observabilité qui dépasse le budget ne sont pas des signaux de maturité. À chaque étape, on se demandera : quelle question opérationnelle cette donnée permet-elle de trancher, qui doit agir, à partir de quel seuil, avec quelle preuve et pour quel coût ?

> **Avertissement**
> Les commandes et configurations de ce cours modifient des systèmes de supervision, des collecteurs, des pare-feu, des clusters et parfois des agents installés sur des nœuds de production. Travaillez dans un lab ou un environnement de test, sauvegardez les configurations, appliquez les changements progressivement et mesurez l'impact. Les versions des outils, des CRD, des chart Helm et des API cloud évoluent : vérifiez la documentation de votre version et testez avant de généraliser.

**Durée** : environ 40 heures de contenu structuré, TP inclus (5 jours selon le rythme), plus 2 heures d'examen blanc. **Niveau** : intermédiaire à avancé. **Prérequis** : Linux, réseau de base (DNS, HTTP, TCP), notions de conteneurs et de Kubernetes, un peu de programmation (Python ou shell) et de statistiques descriptives.

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **1 — Fondations SRE et monitoring** | Fiabilité, SLI/SLO/SLA, budget d'erreur, golden signals, USE, RED, coût de l'observabilité, anti-patterns | TP 1 : définir SLI, SLO et politique d'erreur |
| **2 — Métriques et PromQL** | Types de métriques, labels et cardinalité, exposition, scrape, PromQL, histogrammes, recording rules, alerting rules | TP 2 : requêtes PromQL et quantiles d'histogramme |
| **3 — Architecture de collecte et stockage** | Pull/push, exporters, OpenTelemetry Collector, Prometheus HA, Thanos/Mimir/VictoriaMetrics, rétention, sizing et tuning | TP 3 : dimensionner un pipeline et écrire un collecteur |
| **4 — Outils du marché** | Prometheus/Grafana, VictoriaMetrics, Mimir, Thanos, Loki, Tempo, Jaeger, Datadog, Dynatrace, New Relic, Splunk, Elastic, Zabbix, Checkmk, cloud natif | TP 4 : matrice de choix et TCO |
| **5 — Logs, traces et profiling** | Logs structurés, Loki/ELK, tracing distribué, OpenTelemetry, échantillonnage, profils continus, corrélation | TP 5 : analyser une trace et corréler des logs |
| **6 — Dashboards, alerting et on-call** | Design de dashboards, Alertmanager, routage, groupement, silences, alertes SLO, runbooks, astreinte, incident | TP 6 : règles d'alerte et simulation d'astreinte |
| **7 — Synthétique, RUM et SLO** | Blackbox, checks synthétiques, RUM/Web Vitals, SLO par parcours, budgets, dépendances et capacité | Atelier : parcours utilisateur et SLO de bout en bout |
| **8 — Tuning et performance** | Scrape, relabeling, cardinalité, TSDB, WAL, compaction, remote write, requêtes, Loki/Tempo/Collector, coût | Atelier : réduire cardinalité et latence de requête |
| **9 — Sécurité, gouvernance et coût** | RBAC/OIDC, TLS/mTLS, multi-tenant, PII, rétention, audit, FinOps de l'observabilité, chargeback | Atelier : pipeline sécurisé et maîtrise des coûts |
| **10 — Opérations SRE et maturité** | Incident, game days, chaos, capacité, changements, budget d'erreur, toil, automatisation, migration, feuille de route | Atelier : retour d'incident et plan de maturité |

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

# Module 1 — Fondations SRE et monitoring

> **Objectifs**
>
> - Définir la fiabilité du point de vue de l'utilisateur et distinguer disponibilité, latence, fraîcheur et qualité métier.
> - Écrire des SLI mesurables, des SLO réalistes et une politique de budget d'erreur applicable.
> - Relier MTTD, MTTR, toil, capacité et gestion des changements à la fiabilité opérationnelle.
> - Choisir les signaux utiles : golden signals, méthode USE, méthode RED, événements et métriques métier.
> - Réaliser le TP 1 : calculer des SLI, un budget d'erreur et un burn rate sur des données de production synthétiques.

**Durée** : 4 h · **Prérequis** : Linux, HTTP, notions de statistiques · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

Le **monitoring** répond à des questions connues à l'avance : le service répond-il, le disque est-il plein, le certificat expire-t-il bientôt ? L'**observabilité** est la capacité à répondre à des questions non prévues à partir de données suffisamment riches (métriques, logs, traces, profils, événements). Les deux sont nécessaires : on surveille les signaux critiques et on explore les données pour comprendre l'inconnu. Un tableau de bord ne rend pas un système observable s'il ne contient que des moyennes agrégées et que les logs utiles sont absents au moment de l'incident.

Un **SLI** (*Service Level Indicator*) est une mesure quantitative de l'expérience ou de la santé d'un service : proportion de requêtes réussies, latence au p99, fraîcheur d'une donnée, taux de tickets traités correctement. Un **SLO** (*Service Level Objective*) est la cible interne que l'équipe s'engage à tenir sur une fenêtre (par exemple 99,9 % de disponibilité sur 30 jours glissants). Un **SLA** (*Service Level Agreement*) est un contrat externe avec des conséquences commerciales ; il doit être moins strict que le SLO interne pour laisser une marge de manœuvre. Le **budget d'erreur** est le complément du SLO : à 99,9 %, on peut échouer 0,1 % du temps. Il transforme la fiabilité en une ressource que l'on dépense, que l'on surveille et que l'on arbitre face à la vitesse de livraison.

Les signaux se choisissent selon la question : les **golden signals** (latence, trafic, erreurs, saturation) décrivent un service ; la méthode **USE** (utilisation, saturation, erreurs) décrit une ressource ; la méthode **RED** (rate, errors, duration) décrit une requête ou une API. Le piège fréquent est d'alerter sur la cause (CPU à 90 %) sans savoir si l'utilisateur souffre, ou d'alerter sur un symptôme sans avoir les signaux de la ressource pour diagnostiquer. Le module construit ce vocabulaire avant d'aborder les métriques et les outils.

## 1.1 La fiabilité se définit du point de vue de l'utilisateur

Un service est **fiable** lorsqu'il rend le service attendu, avec la qualité attendue, au moment où l'utilisateur en a besoin. Cette définition est plus large que « le processus tourne » : une API qui répond 200 avec des données périmées de trois heures n'est pas fiable ; un paiement qui aboutit en 30 secondes alors que le parcours en attend 2 n'est pas fiable ; un tableau de bord qui affiche les métriques avec 15 minutes de retard peut être inutilisable pendant un incident. Il faut donc choisir des indicateurs qui reflètent le parcours réel, pas seulement l'état des machines.

Quelques notions structurent le raisonnement :

| Notion | Définition | Usage |
|---|---|---|
| **Disponibilité** | Proportion de temps ou de requêtes où le service rend la réponse attendue | SLO de base, mais insuffisant pour la latence et la qualité |
| **MTTD** | Temps moyen entre le début de la panne et sa détection | Mesure l'efficacité du monitoring et des alertes |
| **MTTA** | Temps moyen avant acquittement de l'alerte | Mesure la réaction de l'astreinte |
| **MTTR** | Temps moyen de rétablissement (parfois « temps de réparation ») | Mesure la capacité à revenir à un état sain |
| **Toil** | Travail opérationnel manuel, répétitif, sans valeur durable | À réduire par l'automatisation et l'élimination |
| **Budget d'erreur** | Marge d'échec autorisée par le SLO | Arbitre entre fiabilité et vitesse de changement |

La disponibilité se décline souvent en « nines » : 99 % autorise environ 7 h 18 de panne par mois, 99,9 % environ 43 min, 99,99 % environ 4 min 22, 99,999 % environ 26 s. Ces chiffres ne sont pas une promesse marketing : ils doivent être calculés par service, par fenêtre et par parcours. Un service critique peut avoir plusieurs SLO (disponibilité, latence, fraîcheur) et des dépendances qui rendent ces cibles plus difficiles à tenir qu'elles n'en ont l'air.

## 1.2 SLI, SLO, SLA : écrire des objectifs utiles

Un bon SLI est **défini précisément** : quel événement est « bon », sur quel ensemble d'événements, sur quelle fenêtre, avec quelle source de données. Par exemple : « proportion de requêtes HTTP `POST /orders` répondant en moins de 500 ms avec un code 2xx ou 3xx, mesurée par le proxy d'entrée sur 5 minutes ». Ce n'est pas « le service est disponible ». L'ensemble des requêtes doit inclure les échecs de connexion, les timeouts et les erreurs applicatives ; exclure les requêtes des sondes synthétiques fausse la mesure si elles masquent une panne réelle.

Un **SLO** doit être atteignable et significatif. On commence par observer la fiabilité actuelle, on identifie les attentes métier et des utilisateurs, puis on fixe une cible légèrement ambitieuse mais pas fictive. Un SLO de 99,999 % pour un service sans redondance, sans astreinte et sans sauvegarde testée crée une dette de crédibilité. À l'inverse, un SLO de 95 % peut être trop laxiste pour un service critique. Le SLO doit aussi préciser la **fenêtre** : glissante sur 30 jours, calendaire, ou par semaine ; une fenêtre calendaire réinitialise le budget brutalement, une fenêtre glissante lisse les incidents.

Un **SLA** est un contrat externe : il définit les engagements, les exclusions, les mesures et les pénalités. Il ne doit jamais être plus ambitieux que le SLO interne, car l'équipe a besoin d'une marge pour absorber les incidents et les imprévus. Un SLA sans mesure partagée ni historique fiable est un risque juridique et opérationnel.

> **Piège — le SLO qui ment**
> Un SLO calculé sur les seules requêtes reçues par l'application ignore les utilisateurs qui n'arrivent jamais à se connecter (DNS, TLS, load balancer, réseau). Un SLO qui exclut les timeouts, les erreurs 5xx ou les réponses lentes transforme le tableau de bord en illusion. Mesurez au point où l'utilisateur rencontre le service, ou combinez plusieurs points de mesure.

## 1.3 Budget d'erreur et politique d'erreur

Le budget d'erreur se calcule simplement : pour un SLO de 99,9 % sur une fenêtre donnée, 0,1 % des événements (ou du temps) peut échouer. Si un service traite 10 millions de requêtes par mois, le budget est de 10 000 requêtes échouées. Si le SLO porte sur le temps, 30 jours représentent 43 200 minutes, et 0,1 % correspond à 43,2 minutes d'indisponibilité. Le budget doit être suivi par service et par SLI ; un service peut avoir consommé tout son budget de latence sans avoir perdu en disponibilité.

Le **burn rate** mesure la vitesse de consommation du budget : un burn rate de 1 consomme exactement le budget sur la fenêtre du SLO ; un burn rate de 10 le consomme en un dixième de la fenêtre. Les alertes multi-fenêtres (par exemple 2 % du budget en 1 heure et 5 % en 6 heures) détectent à la fois les pannes aiguës et les dégradations lentes, avec moins de bruit qu'un seuil fixe. Pour un SLO de 99,9 % sur 30 jours, un burn rate de 14,4 sur 1 heure consomme un peu plus de 2 % du budget mensuel ; les multiplicateurs dépendent de la fenêtre et du niveau de confiance choisi.

La **politique d'erreur** est ce qui rend le budget utile : quand le budget est épuisé ou qu'un burn rate critique est atteint, on ralentit les changements non urgents, on priorise la fiabilité, on revoit les alertes et on planifie un postmortem. Cette politique doit être écrite, approuvée par la direction et connue des équipes ; sinon le budget reste un chiffre décoratif. Elle doit aussi prévoir des exceptions (incident de sécurité, obligation légale, correction critique) et la manière de les documenter.

## 1.4 Choisir les signaux : golden signals, USE et RED

Les **golden signals** (issus des pratiques SRE) donnent une première grille pour tout service :

| Signal | Question | Exemple de SLI |
|---|---|---|
| **Latence** | Combien de temps pour servir une requête ? | p95/p99 de la durée, temps jusqu'au premier octet |
| **Trafic** | Combien de demandes reçoit le service ? | requêtes par seconde, messages par minute |
| **Erreurs** | Quelle proportion de demandes échoue ? | 5xx, timeouts, réponses métier invalides |
| **Saturation** | Quelle ressource est la plus proche de sa limite ? | CPU, mémoire, file, connexions, quota |

La méthode **USE** complète la vision ressource : pour chaque ressource (CPU, mémoire, disque, réseau, pool de connexions, table de routage), on regarde **utilisation**, **saturation** et **erreurs**. La méthode **RED** complète la vision requête : pour chaque endpoint ou parcours, on regarde **rate**, **errors**, **duration**. Les trois grilles ne s'opposent pas : le SLO et les alertes primaires s'appuient sur les symptômes (latence, erreurs, succès métier), tandis que les tableaux de bord de diagnostic et les alertes de capacité s'appuient sur USE et sur les signaux internes.

Il faut aussi mesurer les **événements de changement** : déploiements, migrations, changements de configuration, bascule de trafic. Ils expliquent une grande partie des incidents et doivent être visibles sur les tableaux de bord et corrélés avec les alertes. Les métriques métier (commandes, paiements, tickets, fichiers traités) sont souvent les meilleurs signaux de bout en bout, car elles détectent les pannes silencieuses que les métriques techniques ne voient pas.

## 1.5 TP 1 — Définir SLI, SLO et politique d'erreur

**Objectif** : calculer des SLI, un budget d'erreur et un burn rate sur des données de production synthétiques, puis proposer une politique d'erreur.

Le script suivant simule 30 jours de requêtes par minute (43 200 points), avec un trafic variable, un taux d'erreur de base, un incident de 3 heures au jour 12 et quelques ralentissements. Il calcule la disponibilité, la latence sous 500 ms, le budget d'erreur et le burn rate sur les dernières 6 heures.

```python
import random

random.seed(42)
MINUTES = 30 * 24 * 60
REQUESTS_BASE = 1200
SLO_AVAILABILITY = 0.999
SLO_LATENCY = 0.99
LATENCY_LIMIT_MS = 500

minutes = []
for m in range(MINUTES):
    hour = (m // 60) % 24
    day = m // 1440
    requests = REQUESTS_BASE + random.randint(-80, 80)
    if 8 <= hour <= 19:
        requests = int(requests * 1.4)
    failure_rate = 0.0008
    slow_rate = 0.004
    if day == 12 and 10 <= hour <= 12:
        failure_rate = 0.04
        slow_rate = 0.25
    elif day == 20 and 15 <= hour <= 16:
        slow_rate = 0.12
    failures = round(requests * failure_rate)
    slow = round(requests * slow_rate)
    minutes.append((requests, failures, slow))

total = sum(r for r, _, _ in minutes)
failed = sum(f for _, f, _ in minutes)
slow = sum(s for _, _, s in minutes)
good = total - failed - slow

availability = (total - failed) / total
latency_ok = (total - slow) / total
budget_requests = total * (1 - SLO_AVAILABILITY)
used_budget = failed
remaining_budget = budget_requests - used_budget


window = minutes[-360:]
w_total = sum(r for r, _, _ in window)
w_failed = sum(f for _, f, _ in window)
burn = (w_failed / w_total) / (1 - SLO_AVAILABILITY) if w_total else 0

print(f"requetes={total} echecs={failed} lentes={slow}")
print(f"availability={availability:.6f} latency_ok={latency_ok:.6f}")
print(f"budget_requetes={budget_requests:.1f} utilise={used_budget} reste={remaining_budget:.1f}")
print(f"burn_6h={burn:.2f} consomme_budget_6h={burn * 6 / (30 * 24) * 100:.2f}%")
print(f"decision={'GEL' if remaining_budget <= 0.05 * budget_requests or burn >= 6 else 'OK'}")
```

Exécutez le script, puis répondez par écrit :

1. Quels SLI sont réellement mesurés ici, et quels SLI manquent pour couvrir le parcours utilisateur ?
2. Le SLO de disponibilité est-il tenu sur 30 jours ? Sur les 6 dernières heures ?
3. Le burn rate justifie-t-il un gel des changements ? Quelle politique d'erreur proposez-vous ?
4. Quelles données faudrait-il collecter pour distinguer une erreur applicative d'un timeout réseau ou d'une panne de base ?

**Résultat attendu** : `requetes=62198283 echecs=55071 lentes=350080`, `availability=0.999115 latency_ok=0.994372`, `budget_requetes=62198.3 utilise=55071 reste=7127.3`, `burn_6h=0.73 consomme_budget_6h=0.61%`, `decision=OK`. Le SLO de disponibilité est tenu sur 30 jours, mais **88,5 % du budget a été consommé** et il ne reste que 11,5 % de marge : une politique plus prudente pourrait geler les changements dès 10 % restants. Le burn rate des 6 dernières heures (0,73) ne déclenche pas de page, ce qui illustre la différence entre un incident passé absorbé par la moyenne mensuelle et une alerte temps réel. Avec `seed(42)`, les valeurs sont déterministes.

### Dépannage

- Si le script est lent, réduisez `MINUTES` ou remplacez les boucles par une loi binomiale (`random.binomialvariate` sur les versions récentes) ; le code ci-dessus reste volontairement lisible.
- Vérifiez que `total` inclut les requêtes échouées et lentes ; sinon les ratios sont faux.
- Un burn rate élevé sur une petite fenêtre peut venir d'un trafic faible : affichez toujours le nombre de requêtes de la fenêtre à côté du ratio.

## 1.6 Quiz

1. Quelle différence entre monitoring et observabilité ?
2. Pourquoi un SLA doit-il être moins strict qu'un SLO interne ?
3. Que mesure le burn rate, et pourquoi une alerte multi-fenêtres est-elle préférable à un seuil fixe ?
4. Donnez un exemple de golden signal, de signal USE et de signal RED.
5. Pourquoi une métrique métier peut-elle détecter une panne que la disponibilité HTTP ne voit pas ?

> **À retenir**
> Un SLO utile est **mesuré au bon endroit**, **atteignable**, **associé à une fenêtre** et **relié à une décision**. Le budget d'erreur n'est pas une excuse pour être laxiste : c'est un outil de priorisation qui permet de dire non aux changements quand la fiabilité est en danger, et oui aux expérimentations quand la marge existe.

# Module 2 — Métriques et PromQL

> **Objectifs**
>
> - Choisir le bon type de métrique (counter, gauge, histogram, summary) et nommer correctement une métrique.
> - Maîtriser les sélecteurs, les fenêtres, `rate`, `increase`, les agrégations et les jointures PromQL.
> - Calculer des quantiles avec `histogram_quantile` et expliquer les limites d'un histogramme.
> - Écrire des recording rules et des alerting rules testables avec `promtool`.
> - Réaliser le TP 2 : calculer un taux d'erreur, un p95 et un burn rate à partir de séries synthétiques.

**Durée** : 4 h · **Prérequis** : module 1, HTTP, notions de séries temporelles · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

Une **série temporelle** Prometheus est identifiée par un nom de métrique et un ensemble de labels : `http_requests_total{service="api",method="GET",code="200"}`. Chaque échantillon associe un horodatage et une valeur flottante. Les labels servent à filtrer et à agréger ; ils ne doivent pas contenir de valeurs à forte cardinalité (identifiant utilisateur, trace, URL brute), car chaque combinaison crée une série distincte en mémoire et sur disque. La **cardinalité** est le nombre de séries actives ; c'est le principal facteur de coût et de fragilité d'une plateforme Prometheus.

Les types de métriques expriment des choses différentes. Un **counter** ne fait qu'augmenter (ou être réinitialisé au redémarrage) : on l'utilise pour compter des requêtes, des erreurs, des octets, et on calcule un débit avec `rate()` ou `increase()`. Un **gauge** peut monter et descendre : température, mémoire utilisée, nombre de connexions, taille d'une file. Un **histogram** compte les observations dans des buckets cumulatifs (`le`), ce qui permet de calculer des quantiles agrégés côté serveur avec `histogram_quantile()` ; il consomme une série par bucket et par jeu de labels. Un **summary** calcule des quantiles côté client, ce qui coûte moins de séries mais ne permet pas d'agréger des quantiles entre instances. Le choix entre histogram et summary est donc un compromis entre agrégation, précision et coût.

PromQL est un langage d'**interrogation** et non un langage de programmation généraliste. Une requête sélectionne des séries, applique des transformations temporelles (`rate`, `increase`, `avg_over_time`) et des opérations vectorielles (filtres, agrégations, jointures). Le résultat peut être instantané (une valeur par série à l'instant présent) ou une plage (`[5m]`) utilisée par les fonctions. Comprendre la différence entre une valeur instantanée et un vecteur de plage évite la plupart des erreurs de débutant, notamment `rate(metric)` sans intervalle.

## 2.1 Types de métriques et bonnes pratiques d'exposition

| Type | Usage | Exemple | Piège |
|---|---|---|---|
| **Counter** | Événements cumulatifs monotones | `http_requests_total`, `bytes_sent_total` | Ne jamais utiliser `delta()` pour un débit ; `rate()` gère les réinitialisations |
| **Gauge** | Valeur instantanée | `node_memory_MemAvailable_bytes`, `queue_size` | Ne pas mettre d'horodatage dans un label ; éviter les valeurs dérivées redondantes |
| **Histogram** | Distribution d'observations | `http_request_duration_seconds_bucket` | Choisir des buckets adaptés ; trop de buckets = cardinalité ; `le` doit être croissant |
| **Summary** | Quantiles côté client | `request_duration_seconds{quantile="0.95"}` | Les quantiles ne s'additionnent pas entre instances |

Les conventions de nommage et d'unités comptent : suffixe `_total` pour les counters, `_seconds` pour les durées, `_bytes` pour les tailles, pas d'unité cachée dans le nom sans le préciser. Une métrique doit être **instrumentée au plus près de la source** : le serveur HTTP mesure ses propres requêtes, l'exportateur mesure la ressource, le collecteur ne fabrique pas une métrique métier qu'il ne peut pas connaître. Les labels doivent être stables et de faible cardinalité : `service`, `method`, `code`, `instance`, `region`, `route` normalisée. Un code HTTP `200` est utile ; un `user_id` ou un `url` complet ne l'est pas dans une métrique.

L'exposition Prometheus se fait en texte ou en protobuf sur un endpoint `/metrics`. Le format texte contient des lignes `# HELP`, `# TYPE` et des échantillons `nom{labels} valeur`. Les histogrammes exposent des buckets cumulatifs `le="..."`, un `_count` et un `_sum`. Il faut vérifier que les labels sont échappés correctement, que les valeurs ne sont pas `NaN` par accident et que l'endpoint ne dépend pas d'une base de données lente : un exportateur qui met 30 secondes à répondre fait échouer le scrape et crée des trous dans les séries.

## 2.2 PromQL : sélectionner, agréger, corréler

Les sélecteurs de base :

```promql
# Toutes les séries d'une métrique
http_requests_total

# Filtre exact, négatif et regex
http_requests_total{service="api",code=~"5..",method!="OPTIONS"}

# Vecteur de plage : les échantillons des 5 dernières minutes
http_requests_total{service="api"}[5m]

# Débit par série (gère les resets de counter)
rate(http_requests_total{service="api"}[5m])

# Erreurs par service et code sur 5 minutes
sum by (service, code) (rate(http_requests_total{code=~"5.."}[5m]))
```

Les fonctions temporelles essentielles : `rate()` calcule la pente par seconde sur un counter ; `increase()` estime l'augmentation sur la fenêtre ; `irate()` utilise les deux derniers points (réactif mais bruité) ; `delta()` s'utilise pour un gauge ; `avg_over_time()`, `max_over_time()`, `min_over_time()` résument un gauge. Choisissez la fenêtre en fonction de la résolution de scrape et de la rapidité de l'événement : une fenêtre trop courte produit des zéros et du bruit, une fenêtre trop longue masque les pics.

Les agrégations `sum`, `avg`, `min`, `max`, `count`, `quantile` s'appliquent avec `by` ou `without`. Attention aux **moyennes de ratios** : il faut d'abord calculer le ratio par série, puis moyenner les ratios pondérés par le trafic, ou agréger numérateur et dénominateur séparément. Une moyenne de pourcentages n'a souvent pas de sens.

```promql
# Ratio d'erreurs global sur 5 minutes (agrégation des compteurs avant division)
sum(rate(http_requests_total{code=~"5.."}[5m]))
/
sum(rate(http_requests_total[5m]))

# Top 5 des services par erreurs
topk(5, sum by (service) (rate(http_requests_total{code=~"5.."}[5m])))

# Absence de série attendue
absent(up{job="api"} == 1)
```

Les jointures (`on`, `ignoring`, `group_left`, `group_right`) servent à enrichir ou comparer des séries. Elles sont puissantes mais fragiles : si les labels ne correspondent pas exactement, le résultat est vide. Préférez des labels cohérents et testez avec `promtool` ou l'API Prometheus. Pour les histogrammes, `histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))` calcule un p95 approximatif. Les buckets doivent couvrir la plage utile ; un p95 calculé sur des buckets grossiers est une estimation, pas une mesure exacte.

## 2.3 Recording rules, alerting rules et tests

Les **recording rules** pré-calculent des requêtes coûteuses ou fréquemment utilisées : ratios par service, p95, saturation, indicateurs SLO. Elles réduisent la charge de requête mais ajoutent de la latence (intervalle d'évaluation) et de la cardinalité (la métrique enregistrée). Nommez-les clairement (`job:http_errors:ratio5m`, `slo:availability:ratio30d`) et évitez d'enregistrer des séries à forte cardinalité ou des requêtes qui peuvent être calculées à la volée sans coût.

Une **alerting rule** associe une expression PromQL, une durée `for`, des labels et des annotations. La durée `for` évite les alertes sur un pic instantané ; `keep_firing_for` (selon version) évite le clignotement. Les annotations doivent contenir le contexte utile : valeur observée, seuil, lien vers le runbook, tableau de bord, service, propriétaire. L'alerte doit être **actionnable** : si personne ne sait quoi faire, elle ne doit pas réveiller l'astreinte.

```yaml
groups:
- name: api-slo
  rules:
  - record: job:http_error_ratio:rate5m
    expr: |
      sum by (job) (rate(http_requests_total{code=~"5.."}[5m]))
      /
      sum by (job) (rate(http_requests_total[5m]))
  - alert: APIHighErrorRate
    expr: job:http_error_ratio:rate5m{job="api"} > 0.02
    for: 2m
    labels:
      severity: page
      team: payments
    annotations:
      summary: "Taux d'erreur API au-dessus de 2 %"
      description: "Ratio actuel {{ $value | humanizePercentage }} sur 5 min."
      runbook_url: "https://runbooks.example/api/high-error-rate"
```

`promtool check rules` vérifie la syntaxe, et `promtool test rules` permet d'écrire des tests avec des séries d'entrée et des résultats attendus. Toute règle d'alerte ou d'enregistrement critique devrait passer par ces tests en CI. Les règles qui dépendent d'une source de métriques non instrumentée doivent être revues régulièrement : une alerte qui ne se déclenche jamais peut être cassée, pas seulement calme.

## 2.4 TP 2 — Requêtes PromQL et quantiles d'histogramme

**Objectif** : écrire les requêtes PromQL d'un service et vérifier le calcul d'un p95 à partir de buckets cumulatifs.

Le script suivant reproduit le calcul de `histogram_quantile` sur un histogramme cumulatif synthétique, puis calcule un taux d'erreur et un burn rate. Il permet de comprendre pourquoi le choix des buckets change la précision.

```python
from math import inf

# Buckets cumulatifs : le = borne supérieure de la durée en secondes
buckets = {
    "0.1": 100,
    "0.25": 300,
    "0.5": 600,
    "1.0": 900,
    "2.0": 980,
    "5.0": 995,
    "+Inf": 1000,
}

def histogram_quantile(q, buckets):
    total = buckets["+Inf"]
    rank = q * total
    prev_bound = 0.0
    prev_count = 0
    for label, cumulative in buckets.items():
        bound = inf if label == "+Inf" else float(label)
        if cumulative >= rank and label != "+Inf":
            lower = prev_bound
            upper = bound
            count_in_bucket = cumulative - prev_count
            if count_in_bucket == 0:
                return upper
            return lower + (upper - lower) * (rank - prev_count) / count_in_bucket
        if label == "+Inf":
            return prev_bound
        prev_bound = bound
        prev_count = cumulative
    return prev_bound

p95 = histogram_quantile(0.95, buckets)
p50 = histogram_quantile(0.50, buckets)

total_requests = 10000
errors_5xx = 240
timeout_errors = 80
slo_target = 0.999
window_hours = 1
slo_window_hours = 30 * 24

error_ratio = (errors_5xx + timeout_errors) / total_requests
burn = error_ratio / (1 - slo_target)
budget_consumed = burn * window_hours / slo_window_hours

print(f"p50={p50:.3f}s p95={p95:.3f}s")
print(f"error_ratio={error_ratio:.4f} burn={burn:.2f} budget_1h={budget_consumed * 100:.2f}%")
print("promql_p95=histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))")
```

**Travail demandé** :

1. Écrire les requêtes PromQL correspondantes : p95 par service, taux d'erreur 5xx par service, taux d'erreur global, top 3 des services par latence, burn rate sur 1 h et sur 6 h.
2. Modifier les buckets pour que le p95 se situe dans un bucket plus fin (par exemple 1,5 s) et comparer le résultat.
3. Écrire une recording rule pour le ratio d'erreur par service et une alerte sur un burn rate élevé, avec `for`, `severity`, `team` et annotations.
4. Expliquer pourquoi `histogram_quantile` ne peut pas produire un résultat exact si les buckets sont trop larges, et pourquoi un summary ne permet pas d'agréger les p95 de plusieurs instances.

**Résultat attendu** : `p50=0.417s p95=1.625s`, `error_ratio=0.0320 burn=32.00 budget_1h=4.44%`. Le ratio d'erreurs de 3,2 % pour un SLO de 99,9 % donne un burn rate de 32 : au rythme actuel, le budget mensuel serait consommé en moins d'un jour. Une alerte doit se déclencher bien avant ce niveau si la fenêtre et le seuil sont correctement choisis.

### Dépannage

- Si les valeurs de `histogram_quantile` vous surprennent, vérifiez que les buckets sont bien **cumulatifs** et que `le` est croissant.
- `rate()` a besoin d'au moins deux échantillons dans la fenêtre ; avec un scrape de 30 s, une fenêtre de 1 m peut être trop courte.
- Ne mélangez pas `rate()` et `irate()` dans une même alerte sans raison : `irate()` est plus réactif mais plus bruité.

## 2.5 Quiz

1. Pourquoi `rate()` est-il préférable à `delta()` pour un counter ?
2. Quelle est la différence de coût et d'agrégation entre histogram et summary ?
3. Pourquoi une moyenne de ratios par instance peut-elle être trompeuse ?
4. À quoi sert `for` dans une règle d'alerte, et quel est son inconvénient ?
5. Comment tester une règle d'alerte Prometheus avant de la déployer ?

> **À retenir**
> PromQL récompense la **cohérence des labels** et la **maîtrise des fenêtres**. Une bonne métrique est peu cardinale, correctement typée et mesurée au bon endroit ; une bonne alerte est une requête lisible, testée, associée à un seuil justifié et à une action.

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

## 3.3 Tuning, capacité et fiabilité du pipeline

Les leviers de tuning les plus efficaces sont, dans l'ordre : **réduire la cardinalité**, **réduire la fréquence de scrape inutile**, **filtrer à la source**, **enrichir sans exploser les labels**, puis **augmenter les ressources**. Ajouter du CPU ou de la RAM masque temporairement un problème de conception ; cela ne rend pas une requête `sum by (user_id)` soutenable.

- **Scrape** : 15–60 s selon le besoin ; ne scrapez pas toutes les 5 s des métriques de capacité qui changent lentement. Utilisez `metric_relabel_configs` pour supprimer les métriques inutiles ou les labels trop cardinaux **avant** l'ingestion.
- **Collecteur** : activez `memory_limiter` en premier, puis `batch` ; configurez les files (`sending_queue`) et les retries avec des limites ; évitez les processeurs qui multiplient les labels.
- **Prometheus** : surveillez le nombre de séries, la taille du WAL, la durée de compaction, les requêtes lentes, les scrapes échoués et le taux de samples rejetés. Un `scrape_samples_scraped` élevé par cible est un signal d'alerte de cardinalité.
- **Stockage** : prévoyez la croissance, l'IOPS, la latence et la politique de rétention ; testez la restauration et le compactage. Un disque à 80 % de remplissage doit déclencher une alerte de capacité.
- **Requêtes** : limitez les plages, utilisez des recording rules pour les dashboards fréquents, activez le cache si disponible, évitez les regex non ancrées et les jointures inutiles.

**Surveiller le monitoring** : chaque composant (Prometheus, Alertmanager, collecteur, Grafana, stockage long terme) doit exposer ses propres métriques et avoir des alertes de santé. Une plateforme d'observabilité silencieuse est souvent une plateforme en panne que personne ne voit.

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

# Module 5 — Logs, traces et profiling

> **Objectifs**
>
> - Concevoir des logs structurés, corrélables et économiquement maîtrisés.
> - Comprendre le modèle de spans, le contexte distribué et les stratégies d'échantillonnage.
> - Lire une trace, identifier le chemin critique et corréler logs, métriques et traces.
> - Utiliser le profilage continu pour expliquer les coûts CPU, mémoire et verrous.
> - Réaliser le TP 5 : analyser une trace distribuée et corréler des logs à un incident.

**Durée** : 4 h · **Prérequis** : modules 1 à 3, HTTP, JSON · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

Les métriques sont agrégées et peu coûteuses, mais elles ne disent pas **pourquoi** une requête est lente ni **quelle** instance a échoué. Les logs racontent des événements discrets avec un contexte riche, mais leur volume et leur indexation coûtent cher. Les traces relient les opérations d'une même requête à travers plusieurs services et permettent de voir le chemin critique et les goulots. Les **profils** montrent où le temps CPU ou la mémoire est consommé à l'intérieur d'un processus. Les **événements** (déploiements, changements, incidents) expliquent les corrélations temporelles.

La clé de l'observabilité n'est pas d'accumuler les signaux, mais de les **corréler**. Un identifiant de trace dans une ligne de log, un `trace_id` dans une erreur, un exemplaire de trace attaché à une métrique d'histogramme, un profil lié à un span : ces liens transforment une enquête de plusieurs heures en quelques requêtes. La corrélation se prépare **avant** l'incident : choisissez les identifiants, propagez-les dans les appels, normalisez les noms de service et les niveaux, et documentez où trouver quoi.

Le compromis central est **fidélité contre coût**. Conserver tous les logs de debug et toutes les traces pendant un an est rarement soutenable ; ne conserver que des moyennes agrégées rend le diagnostic impossible. La bonne approche est de combiner : rétention courte pour les données détaillées, rétention longue pour les agrégats et les événements importants, échantillonnage intelligent pour les traces (garder toutes les erreurs et les requêtes lentes), et redaction des données sensibles à la source.

## 5.1 Logs : structure, rétention et coût

Un log exploitable est **structuré** (JSON ou key=value), écrit sur stdout/stderr pour les applications conteneurisées, avec un horodatage UTC, un niveau, un service, un environnement, un identifiant de requête et, si possible, `trace_id` et `span_id`. Évitez les messages multi-lignes non structurés et les empilements d'exceptions concaténés : les parseurs et les recherches en souffrent. Utilisez des niveaux cohérents (`DEBUG`, `INFO`, `WARN`, `ERROR`, `FATAL`) et ne journalisez pas de secrets, jetons, numéros de carte ou données personnelles inutiles.

Pour Loki, les **labels** indexent les flux : ils doivent être peu cardinaux (`namespace`, `app`, `level`, `env`). Ne mettez jamais `trace_id`, `user_id`, `request_id` ou une URL complète dans les labels : cela crée un flux par identifiant et explose l'index. Ces valeurs restent dans le corps du log et se cherchent avec des filtres. Pour Elasticsearch/OpenSearch, le mapping, les index et la rétention par cycle de vie (ILM/ISM) déterminent le coût ; attention aux champs dynamiques non maîtrisés.

```json
{
  "ts": "2026-12-24T10:15:03.412Z",
  "level": "ERROR",
  "service": "orders-api",
  "env": "prod",
  "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736",
  "span_id": "00f067aa0ba902b7",
  "msg": "payment authorization failed",
  "order_id": "ord-7842",
  "duration_ms": 1840,
  "error.type": "timeout",
  "error.upstream": "payments"
}
```

Politiques utiles : échantillonner les logs `DEBUG` par service et par période ; agréger les logs répétitifs (par exemple ne pas écrire une ligne par requête réussie si les métriques suffisent) ; appliquer une rétention courte (7 à 30 jours) pour le brut et archiver les logs d'audit selon les obligations légales ; chiffrer au repos et en transit ; restreindre l'accès par tenant ou par équipe. Mesurez le coût par GB ingéré et par service, car le log est souvent le poste le plus cher de la facture.

## 5.2 Traces : spans, contexte et échantillonnage

Une **trace** est un arbre de **spans**. Chaque span décrit une opération : nom, service, début, durée, statut, attributs (par exemple `http.method`, `db.statement` expurgé, `http.status_code`) et événements. Un span enfant représente un appel ou un traitement déclenché par le parent ; le **span racine** couvre la requête entière. La propagation du contexte se fait via les en-têtes W3C Trace Context (`traceparent`, `tracestate`), et l'instrumentation automatique d'OpenTelemetry couvre de nombreux frameworks HTTP, gRPC, SQL et clients de files.

Le **chemin critique** d'une trace est la chaîne de spans qui détermine la durée totale. Un service peut passer 20 ms dans son propre code et 1 800 ms en attente d'un appel aval : la trace le montre immédiatement. Cherchez les spans lents, les appels séquentiels qui pourraient être parallélisés, les boucles N+1, les retries et les attentes de verrou. Vérifiez le statut et les événements d'erreur, mais aussi les **attributs manquants** : un span sans code HTTP ni erreur est souvent un span non instrumenté.

L'**échantillonnage** réduit le volume. L'échantillonnage en tête décide au début de la trace (par exemple 1 à 10 %) et peut rater des erreurs rares ; l'échantillonnage en queue décide après avoir vu la trace complète et permet de conserver toutes les traces en erreur ou lentes, au prix d'un buffer. Combinez les deux : un taux de base faible en tête, puis une politique en queue pour les erreurs, les durations élevées et un échantillon de requêtes normales. Ne sacrifiez pas la représentativité des SLO : les métriques restent la source de vérité pour les taux, les traces servent au diagnostic.

L'**exemplar** relie un bucket d'histogramme à une trace : quand un p95 dépasse le seuil, on ouvre directement une trace représentative. OpenTelemetry et Prometheus supportent ce lien. Pour les logs, le `trace_id` permet de passer d'un span à ses lignes, et inversement. Ces liens doivent être testés en recette : un identifiant présent mais non indexé ou non propagé ne sert à rien.

## 5.3 Profiling continu et événements

Le **profilage continu** échantillonne périodiquement la pile d'appels d'un processus pour produire des **flame graphs** et des profils agrégés : CPU, temps réel, allocations mémoire, contention de verrous, I/O. Il répond à la question « où le code passe-t-il son temps ? » que ni les métriques ni les traces ne résolvent parfaitement. Pyroscope, Parca, Polar Signals et les profilers des suites SaaS couvrent plusieurs langages ; l'overhead dépend de la fréquence d'échantillonnage et de l'agent.

Un flame graph se lit de bas en haut : la largeur représente la proportion du temps ou des allocations, pas la durée absolue d'un appel. Une large barre en bas signifie une fonction consommée souvent ; une barre profonde indique une chaîne d'appels. Comparez les profils avant/après un déploiement, corrélez-les avec les traces et les métriques, et conservez-les assez longtemps pour analyser les régressions. Attention aux symboles manquants (binaires strippés, JIT) et aux coûts de stockage des profils.

Les **événements** complètent le tableau : déploiements, changements de configuration, bascules de trafic, expirations de certificats, migrations. Un flux d'événements horodaté et corrélé aux traces et aux métriques transforme un tableau de bord en chronologie d'incident. Les **logs d'audit** (qui a fait quoi, quand, sur quelle ressource) sont un cas particulier : ils ne servent pas au débogage applicatif mais à la sécurité et à la conformité, avec une rétention et un contrôle d'accès distincts.

## 5.4 TP 5 — Analyser une trace et corréler des logs

**Objectif** : reconstruire un arbre de spans, identifier le chemin critique, localiser l'erreur et relier une ligne de log à un span.

Le script suivant analyse une trace synthétique de commande. Les durées sont en millisecondes et les relations parent/enfant sont explicites.

```python
from collections import defaultdict

spans = [
    {"id": "root", "parent": None, "service": "frontend", "op": "POST /orders", "start": 0, "dur": 1900, "status": "OK"},
    {"id": "auth", "parent": "root", "service": "auth", "op": "POST /verify", "start": 20, "dur": 120, "status": "OK"},
    {"id": "order", "parent": "root", "service": "orders-api", "op": "create_order", "start": 150, "dur": 1720, "status": "ERROR"},
    {"id": "pay", "parent": "order", "service": "payments", "op": "POST /authorize", "start": 200, "dur": 1600, "status": "ERROR"},
    {"id": "db_pay", "parent": "pay", "service": "payments-db", "op": "INSERT payment", "start": 230, "dur": 300, "status": "OK"},
    {"id": "retry", "parent": "pay", "service": "payments", "op": "POST /authorize retry", "start": 850, "dur": 900, "status": "ERROR"},
    {"id": "db_order", "parent": "order", "service": "orders-db", "op": "INSERT order", "start": 1780, "dur": 60, "status": "OK"},
]

by_parent = defaultdict(list)
by_id = {}
for s in spans:
    by_parent[s["parent"]].append(s)
    by_id[s["id"]] = s

def children_of(node):
    return sorted(by_parent.get(node, []), key=lambda x: x["start"])

def critical_path(span):
    kids = children_of(span["id"])
    if not kids:
        return [span]
    slowest_kid = max(kids, key=lambda s: s["dur"])
    return [span] + critical_path(slowest_kid)

root = by_id["root"]
path = critical_path(root)
total = root["dur"]
errors = [s for s in spans if s["status"] != "OK"]
slowest_non_root = max((s for s in spans if s["parent"]), key=lambda s: s["dur"])
log_line = {
    "ts": "2026-12-24T10:15:03.412Z",
    "level": "ERROR",
    "service": "payments",
    "trace_id": "T-7842",
    "span_id": "retry",
    "msg": "upstream timeout after retry",
}

print(f"trace_duree={total}ms spans={len(spans)} erreurs={len(errors)}")
print("chemin_critique=" + " -> ".join(f"{s['service']}/{s['op']}" for s in path))
print(f"span_le_plus_lent={slowest_non_root['op']} ({slowest_non_root['dur']}ms)")
print(f"log_correle={log_line['trace_id']}:{log_line['span_id']} sur {by_id[log_line['span_id']]['service']}")
```

**Travail demandé** :

1. Reconstruisez l'arbre et vérifiez le chemin critique. Pourquoi la durée du span `order` (1 720 ms) est-elle presque égale à celle du span `pay` (1 600 ms) ?
2. Identifiez la cause probable de l'erreur et les deux spans qui montrent une séquence de retry.
3. Proposez une requête de recherche de logs dans Loki et une requête dans Elasticsearch pour retrouver toutes les lignes de cette trace. Quels champs doivent exister dans les logs ?
4. Ajoutez un exemplaire de trace sur un histogramme Prometheus : quel est l'intérêt et quelle est la limite de cette approche ?
5. Rédigez une politique d'échantillonnage : 100 % des erreurs et des requêtes > 2 s, 5 % des requêtes normales, rétention 14 jours pour les traces et 30 jours pour les logs d'erreur.

**Résultat attendu** : `trace_duree=1900ms spans=7 erreurs=3`, `chemin_critique=frontend/POST /orders -> orders-api/create_order -> payments/POST /authorize -> payments/POST /authorize retry`, `span_le_plus_lent=create_order (1720ms)`, `log_correle=T-7842:retry sur payments`. Les trois spans en erreur sont `create_order`, `POST /authorize` et son retry. Le diagnostic est beaucoup plus rapide qu'avec des moyennes agrégées : `create_order` (1 720 ms) englobe l'autorisation de paiement (1 600 ms) puis son retry, qui dominent la latence et portent l'erreur.

### Dépannage

- Si un span n'apparaît pas dans l'arbre, son `parent` est inconnu ou la trace a été échantillonnée partiellement : vérifiez la propagation du contexte et la politique d'échantillonnage.
- Des horloges désynchronisées entre nœuds faussent start/durée : synchronisez NTP et préférez les durées mesurées localement.
- Un `trace_id` dans les logs mais absent des traces signifie souvent que l'échantillonnage en tête a éliminé la trace : utilisez l'échantillonnage en queue pour les erreurs.

## 5.5 Quiz

1. Pourquoi les `trace_id` ne doivent-ils pas être des labels Loki ?
2. Quelle différence entre échantillonnage en tête et en queue ?
3. Comment lit-on un flame graph, et que représente la largeur d'une barre ?
4. Quels champs minimaux rendre obligatoires dans un log structuré ?
5. Pourquoi les métriques restent-elles la source de vérité des SLO même avec les traces ?

> **À retenir**
> Les logs, traces et profils sont complémentaires : **les métriques détectent, les traces localisent, les logs expliquent, les profils optimisent**. Leur valeur vient de leurs liens (`trace_id`, `span_id`, exemplaires, événements) et de la discipline de rétention qui les rend abordables.

# Module 6 — Dashboards, alerting et astreinte

> **Objectifs**
>
> - Concevoir des dashboards hiérarchisés qui répondent à une question en quelques secondes.
> - Écrire des alertes actionnables et configurer Alertmanager : routage, groupement, inhibition, silences et modèles.
> - Mettre en place des alertes basées sur les SLO et le burn rate, avec une sévérité justifiée.
> - Organiser l'astreinte, l'escalade, la gestion d'incident, les runbooks et les postmortems.
> - Réaliser le TP 6 : simuler groupement, inhibition, routage et priorisation d'alertes.

**Durée** : 4 h · **Prérequis** : modules 1 à 3 · **TP associé** : TP 6.

## 6.0 Comprendre les concepts

Un **dashboard** est un outil de **décision**, pas une collection de graphiques. Il doit répondre à une question précise pour un public précis : « le service est-il sain ? », « où est la latence ? », « le déploiement a-t-il dégradé les erreurs ? ». La hiérarchie habituelle comporte trois niveaux : une vue synthétique (SLO, golden signals, incidents en cours), une vue de diagnostic par service ou par parcours, et une vue détaillée (ressources, instances, files, base de données). Un dashboard qui affiche tout au même niveau force l'œil à chercher l'information pendant l'incident.

Une **alerte** est une demande d'action adressée à un humain. Chaque alerte doit avoir un **propriétaire**, un **niveau de sévérité**, un **runbook**, un **lien vers le dashboard** et un **critère de résolution**. Toute alerte qui ne conduit pas à une action devrait être supprimée, transformée en ticket ou déplacée dans un dashboard de capacité. La **fatigue d'alerte** est mesurable : nombre de pages par astreinte, proportion d'alertes sans action, temps d'acquittement, taux de faux positifs. Une astreinte réveillée plusieurs fois par nuit pour des causes non actionnables perd sa vigilance et rate les vraies alertes.

**Alertmanager** reçoit les alertes de Prometheus, les **groupe** (par service, par type d'alerte), les **route** vers des receveurs (email, chat, téléphonie, ticketing), les **inhibe** quand une alerte plus grave rend une autre redondante, et gère les **silences** temporaires. La configuration doit être testée et versionnée. Une inhibition typique : si `ServiceDown` est actif pour un service, ne pas notifier `HighLatency` et `HighErrorRate` pour le même service, car la cause racine suffit.

L'**astreinte** est une organisation : rotation, passation, escalade, accès aux outils, documentation, budget de temps. La gestion d'incident définit les rôles (commandant d'incident, communication, opérations techniques), un canal unique, une chronologie et des points de situation réguliers. Le **postmortem sans blâme** analyse les causes contributives, les détections et les actions correctives ; il se juge à la qualité des actions et à leur suivi, pas à la longueur du document.

## 6.1 Concevoir un dashboard utile

Les principes de conception les plus utiles :

- **Une question par rangée** : la première rangée répond à « est-ce sain ? » avec les SLO et les golden signals ; les suivantes répondent à « pourquoi ? ».
- **Ordre de lecture** : de haut en bas et de gauche à droite ; les signaux les plus importants en haut, les ressources en bas.
- **Unités et échelles explicites** : millisecondes ou secondes, pourcentage, débit ; des axes cohérents et des seuils visibles. Évitez les échelles qui changent entre panneaux.
- **Contexte** : ligne de déploiement, changements de configuration, incidents, périodes de charge ; sans contexte, un pic est difficile à interpréter.
- **Comparaisons** : période précédente, autre région, autre version, ou objectif SLO. Un chiffre seul ne dit pas s'il est bon.
- **Regroupements** : `sum by (service)` plutôt qu'une forêt de courbes ; permettez le filtrage par variable (service, environnement, instance).
- **Performance** : limitez le nombre de séries par panneau, la plage par défaut, les requêtes coûteuses ; utilisez des recording rules pour les vues fréquentes.
- **Accessibilité** : ne codez pas l'information uniquement par la couleur, ajoutez les unités, les descriptions et les liens vers les runbooks.

Un dashboard de service typique contient : disponibilité et budget d'erreur, taux de requêtes, taux d'erreur, latence p50/p95/p99, saturation des ressources critiques, déploiements, dépendances, et un panneau « alertes actives ». Un dashboard d'infrastructure contient plutôt USE par nœud et par ressource : CPU, mémoire, disque, réseau, pools, files. Un dashboard de parcours utilisateur contient les étapes du parcours (connexion, recherche, panier, paiement) avec taux de succès et latence de bout en bout.

Les dashboards doivent être **du code** : JSON ou configuration versionnée dans Git, revue, générée ou déployée par un pipeline. Évitez les modifications manuelles non tracées, qui divergent entre environnements et disparaissent à la reconstruction. Les variables de tableau de bord (service, env, région) réduisent le nombre de dashboards à maintenir.

## 6.2 Alerting : symptômes, SLO et Alertmanager

Une bonne alerte primaire est généralement **basée sur un symptôme** : erreurs élevées, latence dégradée, indisponibilité d'un parcours, budget d'erreur consommé trop vite, ou absence de données quand on attend un heartbeat. Les alertes basées sur les causes (CPU, mémoire, redémarrage) sont utiles en **capacité** ou en **avertissement**, mais ne doivent pas réveiller l'astreinte sauf si elles annoncent une panne imminente et actionnable. Un disque à 85 % peut être un ticket ; un disque qui sera plein dans une heure est une page.

Les alertes SLO multi-fenêtres combinent un **burn rate** élevé sur une fenêtre courte (détection rapide d'une panne aiguë) et un burn rate modéré sur une fenêtre longue (détection d'une dégradation lente). Les seuils doivent être calculés à partir du budget et de la vitesse de consommation, puis testés sur l'historique. Exemple de logique : page si le burn rate dépasse un seuil élevé sur 5 min et 1 h ; ticket si le burn rate dépasse un seuil plus bas sur 6 h et 24 h. Les valeurs exactes dépendent du SLO et de la politique ; l'important est d'éviter les alertes qui se déclenchent sur un pic unique.

```yaml
route:
  receiver: default
  group_by: [alertname, service]
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
  routes:
    - matchers: [severity="page"]
      receiver: pager
      continue: false
    - matchers: [severity="ticket"]
      receiver: ticket
inhibit_rules:
  - source_matchers: [alertname="ServiceDown"]
    target_matchers: [severity=~"page|ticket"]
    equal: [service]
```

Les champs `group_wait`, `group_interval` et `repeat_interval` contrôlent le bruit et le rappel. Un `repeat_interval` court fatigue ; trop long, il laisse une panne sans rappel. Les **silences** doivent avoir une durée, un auteur, un motif et une date de fin ; un silence permanent est une alerte supprimée que personne n'a assumée. Les **inhibitions** évitent les tempêtes d'alertes en aval ; attention à ne pas masquer une panne réelle avec une règle trop large.

Les **[runbooks]** contiennent : symptôme, impact utilisateur, métriques et logs à consulter, hypothèses fréquentes, étapes de diagnostic, actions de remédiation, rollback, escalade, et critères de résolution. Un runbook sans commandes testées est une checklist inutile. Les alertes peuvent inclure un lien direct vers le runbook et le dashboard filtré sur le service concerné.

## 6.3 Astreinte, incident et postmortem

Une astreinte soutenable repose sur : une rotation claire (primaire/secondaire), un budget de pages par équipe, des alertes réellement actionnables, un accès fiable aux outils, une passation écrite, et un droit à l'erreur. Les métriques d'astreinte à suivre : pages par nuit et par semaine, ratio d'alertes acquittées sans action, temps d'acquittement, temps passé sur incident, incidents répétés. Si une alerte se déclenche plus de quelques fois par semaine sans action, elle doit être corrigée ou supprimée.

Pendant un incident, adoptez une structure simple : un **commandant d'incident** qui coordonne et décide, un **responsable communication** qui informe les parties prenantes, des **opérations techniques** qui investiguent et agissent. Ouvrez un canal dédié, notez la chronologie, annoncez les changements et les hypothèses, et évitez que tout le monde parle en même temps. La communication doit être factuelle : impact, services touchés, début, mesures en cours, prochaine mise à jour. Ne promettez pas de délai de résolution que vous ne pouvez pas tenir.

Après l'incident, rédigez un **postmortem sans blâme** : résumé, impact (utilisateurs, revenus, conformité), chronologie, causes contributives, ce qui a bien fonctionné, ce qui a manqué, actions préventives avec propriétaire et échéance. Les causes contributives sont multiples : un déploiement, une configuration, une alerte manquante, une procédure ambiguë, une dépendance, une charge. Le postmortem doit être partagé, pas enterré, et les actions doivent être suivies dans un outil visible. Un incident sans action est un incident qui se reproduira.

## 6.4 TP 6 — Règles d'alerte et simulation d'astreinte

**Objectif** : simuler le groupement, l'inhibition et le routage d'alertes, puis calculer une priorisation par burn rate.

Le script suivant reçoit des alertes brutes, déduplique et groupe par `(alertname, service)`, applique une inhibition `ServiceDown` -> autres alertes du même service, route les pages vers l'astreinte et les tickets vers la file, puis calcule les burn rates.

```python
from collections import defaultdict

alerts = [
    {"name": "HighErrorRate", "service": "api", "instance": "api-1", "severity": "page"},
    {"name": "HighErrorRate", "service": "api", "instance": "api-2", "severity": "page"},
    {"name": "HighErrorRate", "service": "api", "instance": "api-3", "severity": "page"},
    {"name": "HighLatency", "service": "api", "instance": "api-1", "severity": "page"},
    {"name": "ServiceDown", "service": "api", "instance": "api-1", "severity": "page"},
    {"name": "HighLatency", "service": "search", "instance": "search-1", "severity": "page"},
    {"name": "DiskWillFillIn4Hours", "service": "node", "instance": "node-7", "severity": "ticket"},
]

down_services = {a["service"] for a in alerts if a["name"] == "ServiceDown"}

active = []
inhibited = []
for a in alerts:
    if a["name"] != "ServiceDown" and a["service"] in down_services:
        inhibited.append(a)
    else:
        active.append(a)

groups = defaultdict(list)
for a in active:
    groups[(a["name"], a["service"])].append(a)

notifications = []
for (name, service), members in groups.items():
    severity = "page" if any(m["severity"] == "page" for m in members) else "ticket"
    channel = "#oncall-pages" if severity == "page" else "#ops-tickets"
    notifications.append((channel, name, service, len(members)))

slo_target = 0.999
windows = {"5m": 0.032, "1h": 0.021, "6h": 0.0042, "24h": 0.0021}
print("groupes=" + str(sorted((k[0], k[1], len(v)) for k, v in groups.items())))
print(f"inhibees={len(inhibited)} actives={len(active)}")
for ch, name, service, n in sorted(notifications):
    print(f"notification={ch} {name}/{service} instances={n}")
for w, ratio in windows.items():
    burn = ratio / (1 - slo_target)
    action = "page" if burn >= 14.4 else ("ticket" if burn >= 6 else "none")
    print(f"fenetre={w} ratio={ratio:.4f} burn={burn:.1f} action={action}")
```

**Travail demandé** :

1. Expliquez pourquoi trois instances de `HighErrorRate` pour `api` produisent une seule notification, et pourquoi `HighLatency`/`api` est inhibée.
2. Modifiez la règle d'inhibition pour qu'un `ServiceDown` n'inhibe que les alertes `page` du même service, sans masquer les tickets d'un autre service. Quelles précautions prenez-vous ?
3. Ajoutez un receveur `ticket` pour les alertes de capacité et un `repeat_interval` adapté. Justifiez vos durées.
4. Écrivez un runbook d'une page pour `HighErrorRate` : symptôme, diagnostic, actions, rollback, escalade.
5. Calculez les seuils de page et de ticket pour un SLO de 99,95 % sur 30 jours et discutez du compromis entre détection rapide et faux positifs.

**Résultat attendu** : `groupes=[('DiskWillFillIn4Hours', 'node', 1), ('HighLatency', 'search', 1), ('ServiceDown', 'api', 1)]`, `inhibees=4 actives=3`, notifications : `#oncall-pages HighLatency/search instances=1`, `#oncall-pages ServiceDown/api instances=1`, `#ops-tickets DiskWillFillIn4Hours/node instances=1`. Les trois alertes `HighErrorRate` et l'alerte `HighLatency` du service `api` sont inhibées par `ServiceDown` ; seule la cause racine est notifiée. Burn rates : `5m=32.0 action=page`, `1h=21.0 action=page`, `6h=4.2 action=none`, `24h=2.1 action=none` (selon les seuils de l'exemple). Cet exercice montre qu'une fenêtre courte déclenche la page tandis qu'une fenêtre longue ne suffit pas à elle seule.

### Dépannage

- Si une alerte n'arrive jamais, vérifiez `route`, les matchers, le receveur, les logs d'Alertmanager et le silence éventuel.
- Des notifications en double viennent souvent de labels différents (instance, pod) non regroupés : ajustez `group_by`, pas le nombre d'alertes.
- Une inhibition trop large masque des alertes indépendantes : utilisez `equal` sur un label stable et testez avec `amtool` ou l'interface Alertmanager.

## 6.5 Quiz

1. Quels éléments sont obligatoires dans une alerte actionnable ?
2. Quelle différence entre une alerte de symptôme et une alerte de cause ? Donnez un exemple de chaque.
3. À quoi servent `group_wait`, `group_interval`, `repeat_interval` et l'inhibition ?
4. Quels indicateurs utilisez-vous pour mesurer la fatigue d'alerte ?
5. Pourquoi un postmortem sans blâme est-il plus efficace qu'une recherche de responsable ?

> **À retenir**
> **Alerter, c'est décider d'interrompre quelqu'un.** Chaque page doit être rare, fiable, actionnable et documentée. Les dashboards servent à comprendre, les alertes à agir, les runbooks à agir vite, et les postmortems à ne pas répéter l'incident.

# Module 7 — Synthétique, RUM et SLO de bout en bout

> **Objectifs**
>
> - Choisir entre surveillance synthétique, RUM, métriques serveur et traces selon la question posée.
> - Configurer des sondes Blackbox et interpréter les résultats par localisation et par parcours.
> - Mesurer l'expérience réelle avec les Web Vitals et corréler RUM et backend.
> - Définir des SLO par parcours utilisateur et raisonner sur les dépendances et la capacité.
> - Réaliser l'atelier : construire un SLO de bout en bout pour un parcours d'achat.

**Durée** : 3 h 30 · **Prérequis** : modules 1, 2 et 5 · **Atelier associé** : atelier « parcours utilisateur et SLO de bout en bout ».

## 7.0 Comprendre les concepts

Les métriques serveur mesurent ce que le système **reçoit** et traite ; l'expérience utilisateur dépend aussi de ce qui se passe **avant** et **après** : DNS, TLS, CDN, réseau mobile, navigateur, rendu, appels tiers. La surveillance **synthétique** envoie des requêtes automatisées depuis des localisations contrôlées : elle détecte les pannes de disponibilité et les régressions de performance indépendamment du trafic réel, mais elle ne voit pas les cas utilisateurs réels. Le **RUM** (*Real User Monitoring*) collecte des mesures depuis les navigateurs ou applications réels : latence de chargement, erreurs JavaScript, Core Web Vitals, type d'appareil, pays, version. Il reflète l'expérience réelle mais dépend du consentement, de l'échantillonnage et de la qualité des agents.

La combinaison est puissante : le synthétique donne une **sonde de référence** (disponibilité depuis l'extérieur, parcours critiques), le RUM donne la **distribution réelle** (p95 des utilisateurs, mobile vs desktop), les métriques et traces donnent le **diagnostic interne**. Un SLO de bout en bout se définit sur un **parcours** : par exemple « un utilisateur peut rechercher un produit et ajouter au panier en moins de 3 secondes, dans 99 % des cas ». Il doit préciser l'événement de succès, la population, la fenêtre, la source de mesure et les exclusions.

Le raisonnement sur les **dépendances** est délicat : si un parcours dépend de cinq services à 99,95 %, le produit naïf donne 99,75 % de disponibilité, mais l'hypothèse d'indépendance est souvent fausse (les dépendances partagent des réseaux, des zones, des déploiements). Utilisez ce calcul comme ordre de grandeur pour fixer des objectifs par dépendance, pas comme prédiction exacte. La **capacité** complète le tableau : un SLO tenu à charge normale peut s'effondrer au pic ; on suit la marge (headroom), le temps de saturation et les tendances pour anticiper.

## 7.1 Surveillance synthétique : Blackbox et sondes externes

`blackbox_exporter` Prometheus sonde des endpoints HTTP/HTTPS, TCP, ICMP, DNS et gRPC. Il expose des métriques comme `probe_success`, `probe_duration_seconds`, `probe_http_status_code`, `probe_http_duration_seconds{phase="resolve|connect|tls|processing|transfer"}` et `probe_ssl_earliest_cert_expiry`. On l'utilise avec une configuration de modules et un job Prometheus qui passe la cible en paramètre `target`.

```yaml
modules:
  http_2xx:
    prober: http
    timeout: 5s
    http:
      preferred_ip_protocol: ip4
      valid_status_codes: [200, 204]
      follow_redirects: true
      fail_if_header_not_matches:
        - header: Content-Type
          regexp: "application/json"
```

```yaml
scrape_configs:
  - job_name: blackbox-http
    metrics_path: /probe
    params:
      module: [http_2xx]
    static_configs:
      - targets:
          - https://shop.example/health
          - https://shop.example/checkout
        labels:
          env: prod
          journey: checkout
    relabel_configs:
      - source_labels: [__address__]
        target_label: __param_target
      - source_labels: [__param_target]
        target_label: instance
      - target_label: __address__
        replacement: blackbox-exporter:9115
```

Bonnes pratiques : sonder depuis plusieurs localisations ou zones pour distinguer un problème réseau local d'une panne mondiale ; espacer les sondes pour ne pas créer de charge artificielle ; utiliser des parcours représentatifs (page d'accueil, recherche, panier, paiement) avec des comptes de test dédiés et des données nettoyées ; ignorer les fenêtres de maintenance avec des silences documentés ; éviter les sondes qui échouent à cause d'un CAPTCHA ou d'une protection anti-bot, et prévoir une sonde de contrôle. Les outils SaaS (ThousandEyes, Catchpoint, Uptime Kuma, etc.) apportent des agents distribués et des scénarios navigateur, au prix d'une dépendance externe et d'un coût par check.

Un piège classique : une sonde HTTP 200 sur `/health` peut rester verte alors que la base de données est en panne et que les vraies requêtes échouent. Sondez les **parcours métier** et vérifiez le contenu de la réponse, pas seulement le code. Inversement, une sonde qui teste une écriture réelle doit nettoyer ses données et ne pas fausser les métriques métier.

## 7.2 RUM et Core Web Vitals

Le RUM collecte des événements côté client : chargements de page, navigations SPA, requêtes fetch/XHR, erreurs JavaScript, interactions. Les **Core Web Vitals** mesurent l'expérience perçue :

| Métrique | Ce qu'elle mesure | Bon | À améliorer | Mauvais |
|---|---|---|---|---|
| **LCP** | Délai d'affichage du plus grand élément visible | ≤ 2,5 s | 2,5–4 s | > 4 s |
| **INP** | Latence des interactions (remplace FID) | ≤ 200 ms | 200–500 ms | > 500 ms |
| **CLS** | Stabilité visuelle (décalages inattendus) | ≤ 0,1 | 0,1–0,25 | > 0,25 |
| **TTFB** | Temps jusqu'au premier octet | ≤ 800 ms | 800 ms–1,8 s | > 1,8 s |

Ces seuils sont des repères : mesurez au p75 des visites réelles, segmentez par appareil, réseau, pays et version. Un LCP moyen peut cacher un p75 catastrophique sur mobile. Le RUM doit respecter la vie privée : pas de données personnelles dans les URLs ou les attributs, anonymisation des IP, consentement selon le cadre légal, échantillonnage configurable, rétention courte. Les bloqueurs de publicité réduisent la couverture ; comparez le RUM au trafic serveur pour estimer le biais.

Pour corréler RUM et backend, propagez le contexte de trace : le navigateur génère un `traceparent` W3C, l'API le reçoit et l'injecte dans ses spans. Vous pouvez alors relier une interaction lente côté utilisateur à une requête backend lente, un appel tiers ou une erreur JavaScript. Attention au volume : ne conservez pas toutes les sessions détaillées ; agrégez et échantillonnez, mais gardez les sessions en erreur ou au-delà d'un seuil de lenteur.

## 7.3 SLO de bout en bout, dépendances et capacité

Pour définir un SLO de parcours, partez du **parcours utilisateur** et non de l'architecture :

1. **Nommer le parcours** : « recherche produit », « ajout au panier », « paiement ». Chaque parcours a un début, une fin et un critère de succès.
2. **Choisir le SLI** : taux de succès (toutes les étapes franchies sans erreur), latence de bout en bout (p95 ou p99), ou score composite. Un SLI de succès doit inclure les abandons techniques (timeouts, erreurs) et pas seulement les réponses HTTP.
3. **Choisir la source** : RUM pour la perception réelle, synthétique pour une référence externe, métriques serveur pour l'infrastructure. Documentez les différences entre sources : elles ne mesurent pas la même chose.
4. **Fixer la fenêtre et la cible** : 30 jours glissants, 99 % ou 99,5 % ; vérifiez la faisabilité avec l'historique et les dépendances.
5. **Définir la politique d'erreur** : seuils de burn rate, actions (gel des changements, renfort, postmortem), responsables.
6. **Mesurer et revoir** : le SLO est un contrat vivant ; revoyez-le chaque trimestre et après chaque incident majeur.

Les dépendances doivent avoir leurs propres SLO alignés sur le parcours. Une base de données critique pour le paiement ne peut pas avoir un SLO de 99 % si le parcours exige 99,5 %. Le calcul de disponibilité composée aide à fixer les cibles, mais mesurez le parcours réel : une dépendance peut être dégradée sans faire échouer tout le parcours (cache, repli, mode lecture seule). Documentez ces mécanismes de dégradation et testez-les.

La **capacité** consiste à prévoir la charge et la marge : tendance de trafic, pics saisonniers, campagnes, lancements, temps de saturation, délai de provisionnement. Utilisez des indicateurs comme l'utilisation par ressource, la saturation des files, le headroom avant le SLO, et simulez les pics (tests de charge, game days). Un SLO sans prévision de capacité est fragile : il tient jusqu'au prochain pic.

## 7.4 Atelier — Parcours utilisateur et SLO de bout en bout

**Objectif** : construire un SLO crédible pour le parcours « ajout au panier » d'un site e-commerce et définir les signaux associés.

**Contexte** : le parcours comporte cinq étapes : chargement de la page produit (frontend + CDN), appel `GET /product/:id` (catalogue), appel `POST /cart/items` (panier), écriture en base, confirmation affichée. Les équipes disposent de Prometheus/Grafana, d'un RUM, d'une sonde synthétique navigateur et de traces OpenTelemetry.

**Travail demandé** :

1. Rédigez la fiche du parcours : acteurs, étapes, critère de succès, source de mesure, fenêtre, exclusions, propriétaire.
2. Proposez deux SLI : un SLI de succès et un SLI de latence. Précisez la formule exacte et l'événement « bon ».
3. Dessinez l'arbre de dépendances et assignez un budget indicatif à chaque dépendance critique. Où placez-vous le cache, la base et le CDN ?
4. Écrivez les requêtes PromQL (ou la logique RUM) pour calculer le taux de succès et le p95 de bout en bout. Quelles données manquent pour mesurer la perception réelle ?
5. Définissez les alertes : une page pour une panne aiguë, un ticket pour une dégradation lente. Donnez les fenêtres, les seuils de burn rate et les runbooks associés.
6. Décrivez un scénario de dégradation partielle (par exemple la base en lecture seule) et comment le SLO et les messages utilisateurs devraient réagir.

**Livrable** : une page de synthèse avec la fiche SLO, les requêtes, l'arbre de dépendances, les alertes et les risques. **Critères de réussite** : le SLI est mesurable avec les sources disponibles, la cible est cohérente avec l'historique, les alertes sont actionnables, et la politique d'erreur dit explicitement quoi faire quand le budget est consommé.

## 7.5 Quiz

1. Quelle question le synthétique permet-il de trancher mieux que le RUM, et inversement ?
2. Pourquoi un `/health` à 200 ne garantit-il pas la disponibilité du parcours ?
3. Quelle différence entre LCP, INP et CLS ? Pourquoi mesurer au p75 ?
4. Pourquoi la multiplication des disponibilités des dépendances est-elle souvent trop pessimiste ?
5. Quels éléments rendent un SLO de parcours réellement exploitable en incident ?

> **À retenir**
> Un SLO de bout en bout relie **l'expérience réelle**, **la référence synthétique** et **le diagnostic interne**. Le synthétique détecte ce que l'utilisateur ne signale pas encore, le RUM montre ce qu'il vit vraiment, et les traces expliquent pourquoi. Un SLO sans parcours, sans source ni politique d'erreur n'est qu'un chiffre.

# Module 8 — Tuning et performance de la plateforme

> **Objectifs**
>
> - Diagnostiquer les goulots d'une plateforme d'observabilité avec les bonnes métriques.
> - Réduire la cardinalité et le volume avant d'ajouter des ressources.
> - Tuner Prometheus/TSDB, le remote write, les collecteurs OpenTelemetry, Loki et Tempo.
> - Optimiser les requêtes, les recording rules, les dashboards et le stockage.
> - Réaliser l'atelier : auditer la cardinalité et réduire le coût d'une plateforme.

**Durée** : 4 h 30 · **Prérequis** : modules 2 à 6 · **Atelier associé** : audit de cardinalité et plan de tuning.

## 8.0 Comprendre les concepts

Le tuning d'une plateforme d'observabilité suit une règle simple : **réduire ce qui est collecté et stocké avant d'augmenter ce qui le traite**. Les ressources (CPU, RAM, IOPS, réseau) sont coûteuses et finies ; la cardinalité, les scrape trop fréquents, les logs verbeux et les traces non échantillonnées créent une demande qui croît plus vite que le trafic applicatif. Un plan de tuning commence donc par mesurer : nombre de séries actives, échantillons ingérés par seconde, taille des blocs, latence de requête, profondeur de file, taux d'erreur des exports, coût par service.

La **cardinalité** est le nombre de combinaisons de labels distinctes. Elle explose quand un label contient une valeur unique par requête ou par utilisateur (`user_id`, `trace_id`, `url`, `order_id`, adresse IP, message d'erreur). Chaque valeur crée une nouvelle série, qui consomme de la mémoire dans l'index et la tête TSDB, du disque, du CPU de compaction et du temps de requête. La bonne réponse n'est pas de supprimer l'information, mais de la déplacer : mettre les identifiants dans les logs structurés ou les traces, garder dans la métrique des labels agrégés (`route`, `service`, `status_class`).

Le tuning est un compromis entre **fraîcheur**, **précision**, **rétention** et **coût**. Un scrape de 15 s n'est pas nécessaire pour toutes les métriques ; une rétention de 12 mois à la seconde n'est pas nécessaire pour des dashboards de capacité ; un échantillonnage de traces à 100 % n'est pas nécessaire pour des requêtes normales. Fixez des objectifs par type de signal et mesurez l'impact de chaque changement. Toute modification de configuration doit être testée, déployée progressivement et réversible.

## 8.1 Diagnostiquer avant de tuner

Commencez par un inventaire des signaux de la plateforme elle-même :

| Composant | Métriques clés | Question |
|---|---|---|
| **Prometheus** | `prometheus_tsdb_head_series`, `prometheus_tsdb_head_samples_appended_total`, `prometheus_tsdb_blocks_loaded`, `prometheus_tsdb_compaction_duration_seconds`, `prometheus_target_scrapes_exceeded_sample_limit_total` | Combien de séries, samples, blocs, échecs ? |
| **Scrapes** | `up`, `scrape_duration_seconds`, `scrape_samples_scraped`, `scrape_series_added`, `prometheus_target_scrape_pool_sync_total` | Quelles cibles coûtent cher ou échouent ? |
| **Requêtes** | `prometheus_http_request_duration_seconds`, `prometheus_engine_query_duration_seconds`, `prometheus_rule_evaluation_duration_seconds` | Quelles requêtes/règles sont lentes ? |
| **Remote write** | `prometheus_remote_storage_queue_highest_sent_timestamp_seconds`, `prometheus_remote_storage_samples_pending`, `prometheus_remote_storage_failed_samples_total` | La file retarde-t-elle ou perd-elle des données ? |
| **OTel Collector** | `otelcol_process_runtime_heap_alloc_bytes`, `otelcol_exporter_queue_size`, `otelcol_exporter_send_failed_*`, `otelcol_processor_refused_*` | Le collecteur sature-t-il ? |
| **Loki/Tempo** | ingestion rate, chunk flush, querier latency, cache hit, discards | Le stockage et les requêtes tiennent-ils ? |

Les outils d'audit complètent : `/api/v1/status/tsdb` (Prometheus), `promtool tsdb analyze`, `promtool query`, les dashboards de coût par namespace/tenant, et l'analyse des séries par métrique. Cherchez d'abord les **top contributeurs** : souvent quelques métriques (histogrammes, métriques d'infrastructure avec des labels de pod) représentent la majorité des séries. Une baisse de 30 % des séries peut améliorer la mémoire, la compaction et les requêtes simultanément.

## 8.2 Réduire la cardinalité et le volume

Les leviers, par ordre d'efficacité :

1. **Supprimer les labels à forte cardinalité** des métriques : `user_id`, `trace_id`, `request_id`, `url` brute, `message`, `pod_ip`, `container_id` (si non nécessaire). Remplacez par des labels à faible cardinalité (`route`, `status_class`, `region`, `service`).
2. **Supprimer les métriques inutiles** à l'ingestion avec `metric_relabel_configs` : métriques de debug, métriques dupliquées par un middleware, métriques d'infrastructure non utilisées. Vérifiez dans les dashboards, alertes et règles avant de supprimer.
3. **Réduire les buckets d'histogrammes** : choisissez des buckets utiles pour les SLO (par exemple 100 ms, 250 ms, 500 ms, 1 s, 2 s, 5 s) au lieu de 30 buckets par défaut. Envisagez les histograms natifs si votre version et votre stockage les supportent.
4. **Réduire la fréquence de scrape** pour les métriques lentes et les environnements de test ; utilisez des jobs dédiés et des `scrape_interval` par cible.
5. **Filtrer les labels inutiles** avec `labeldrop`/`labelkeep` ; attention aux collisions et aux jointures PromQL qui dépendent de labels stables.
6. **Agréger à la source** pour les métriques très cardinales : l'application peut exposer des compteurs par route normalisée plutôt que par URL complète ; un collector peut agréger certains signaux.
7. **Éviter les métriques dérivées redondantes** : pas besoin d'exporter `bytes_total`, `KB_total` et `MB_total` ; la conversion se fait à la requête.
8. **Échantillonner logs et traces** selon la valeur : conserver toutes les erreurs et les traces lentes, échantillonner les succès.

```yaml
metric_relabel_configs:
  - source_labels: [__name__]
    regex: "go_gc_duration_seconds|go_memstats_.*"
    action: drop
  - regex: "user_id|request_id|trace_id|url"
    action: labeldrop
```

Attention : supprimer un label utilisé par une alerte ou une jointure casse silencieusement une règle ; ajoutez des tests PromQL et vérifiez les erreurs d'évaluation. `metric_relabel_configs` s'applique après le scrape, donc le coût de collecte et de transfert existe encore ; pour les exporters qui produisent énormément de données, filtrez aussi à la source ou via `params`/configuration de l'exportateur.

## 8.3 Tuner Prometheus, le stockage et les collecteurs

**Prometheus/TSDB** : dimensionnez le disque pour la rétention et la compaction, pas seulement pour les données brutes ; gardez de l'espace libre (souvent 20–30 %), surveillez la latence de compaction et le WAL. Activez la compression WAL si disponible, ajustez `--storage.tsdb.retention.time` et/ou `size`, et limitez les séries par cible (`sample_limit`) pour éviter qu'un exportateur défaillant ne fasse exploser la mémoire. Ne placez pas le TSDB sur un partage réseau lent ; privilégiez un disque local SSD/NVMe. Évitez le swap pour les processus Prometheus.

Pour un **remote write** soutenu, augmentez progressivement le nombre de shards et la taille de file, mais mesurez la latence et la mémoire : une file trop grande retarde la détection de perte et consomme de la RAM. Vérifiez la compression, le batching, les timeouts, la capacité du backend et les limites de débit. Un backend qui répond 429 ou 5xx en rafale doit être protégé par un retry avec backoff et une alarme sur la profondeur de file. Ne masquez pas une incapacité durable du backend en augmentant indéfiniment la file.

**OpenTelemetry Collector** : l'ordre des processeurs compte. `memory_limiter` doit être placé au début du pipeline pour refuser ou mettre en pause avant la saturation mémoire ; `batch` regroupe les données avant l'export ; `tail_sampling` doit être sur une passerelle qui voit la trace complète, pas sur un agent qui ne voit qu'une partie. Configurez `sending_queue` et `retry` avec des limites, activez la file persistante si vous devez survivre à un redémarrage, et surveillez les métriques internes du collecteur.

```yaml
processors:
  memory_limiter:
    check_interval: 1s
    limit_mib: 1024
    spike_limit_mib: 256
  batch:
    send_batch_size: 8192
    timeout: 5s
exporters:
  prometheusremotewrite:
    endpoint: https://metrics.example/api/v1/write
    tls:
      insecure: false
    headers:
      Authorization: "Bearer ${env:METRICS_TOKEN}"
    sending_queue:
      enabled: true
      queue_size: 5000
    retry_on_failure:
      enabled: true
      max_elapsed_time: 300s
service:
  pipelines:
    metrics:
      receivers: [otlp, prometheus]
      processors: [memory_limiter, batch]
      exporters: [prometheusremotewrite]
```

**Loki** : les labels doivent rester très peu cardinaux ; utilisez les métadonnées structurées ou le corps du log pour les identifiants. Ajustez la taille des chunks, le compactor, la rétention et les caches ; limitez les requêtes parallèles et les plages par utilisateur. **Tempo/Jaeger** : réduisez la taille des traces (attributs inutiles), échantillonnez, ajustez la rétention et la compaction ; attention aux traces géantes qui coûtent cher à ingérer et à requêter.

**Système** : vérifiez le DNS et la résolution des cibles, la bande passante, le MTU, les limites de fichiers ouverts, les IOPS et la contention CPU. Un collecteur qui partage son nœud avec une charge applicative saturée peut perdre des données même avec une configuration correcte : isolez-le ou donnez-lui des limites de ressources adaptées.

## 8.4 Optimiser les requêtes et les dashboards

Les requêtes coûteuses sont souvent dues à des plages trop larges, des regex non ancrées, des jointures inutiles, des agrégations après filtrage tardif ou des dashboards qui interrogent trop de séries. Optimisez dans cet ordre : **réduire la plage**, **filtrer tôt avec des labels indexés**, **agréger tôt**, **pré-calculer avec des recording rules**, **mettre en cache** au niveau de Grafana ou du moteur de requête.

```promql
# Moins efficace : regex large sur une métrique cardinale, puis agrégation
sum by (service) (rate(http_requests_total{path=~".*"}[30d]))

# Plus efficace : filtre précis, agrégation par label maîtrisé, fenêtre adaptée
sum by (service) (rate(http_requests_total{env="prod",code=~"5.."}[5m]))
```

Pour les dashboards : limitez les `max_data_points`, utilisez la résolution la plus grossière acceptable, évitez les panneaux qui recalculent la même requête, mutualisez les variables et préférez des `recording rules` pour les ratios et p95 stables. Pour les règles d'alerte, évitez les expressions qui scannent des jours d'historique toutes les minutes ; pré-calculez l'indicateur et évaluez sur une fenêtre courte.

Testez la performance avec un jeu de requêtes réaliste et une charge simultanée ; mesurez la latence p95/p99 et le coût CPU/mémoire par requête. Un dashboard qui met 30 secondes à s'afficher pendant un incident est un dashboard qui ne sera pas utilisé. Documentez les requêtes de référence et révisez-les lors des migrations de version.

## 8.5 Atelier — Auditer la cardinalité et réduire le coût

**Objectif** : identifier les métriques qui explosent la cardinalité et proposer un plan de réduction mesurable.

Le script suivant modélise le nombre de séries produites par quelques métriques à partir du produit des cardinalités de leurs labels. Il n'utilise pas de données réelles : remplacez les listes par vos valeurs ou par les résultats de `count by (__name__)` sur votre Prometheus.

```python
metrics = {
    "http_requests_total": {
        "service": ["api", "web", "search"],
        "method": ["GET", "POST"],
        "code": ["200", "404", "500"],
        "user_id": [f"u{i}" for i in range(2000)],
    },
    "http_request_duration_seconds_bucket": {
        "service": ["api", "web", "search"],
        "le": ["0.1", "0.25", "0.5", "1", "2", "5", "+Inf"],
        "route": ["/", "/search", "/product", "/cart"],
    },
    "container_cpu_usage_seconds_total": {
        "namespace": ["prod", "staging"],
        "pod": [f"pod-{i}" for i in range(400)],
        "container": ["app", "sidecar"],
    },
}

from math import prod

def series_count(labels):
    return prod(len(v) for v in labels.values())

total = 0
rows = []
for name, labels in metrics.items():
    n = series_count(labels)
    total += n
    biggest = max(((k, len(v)) for k, v in labels.items()), key=lambda item: item[1])
    rows.append((n, name, biggest[0], biggest[1]))

print(f"series_totales={total}")
for n, name, label, card in sorted(rows, reverse=True):
    print(f"{name}: {n} series (label dominant {label}={card})")

fixed = dict(metrics["http_requests_total"])
fixed.pop("user_id")
new_total = total - series_count(metrics["http_requests_total"]) + series_count(fixed)
print(f"series_apres_suppression_user_id={new_total}")
print(f"reduction={(1 - new_total / total) * 100:.1f}%")
```

**Travail demandé** :

1. Identifiez la métrique dominante et le label responsable. Que se passe-t-il si `user_id` a 1 million de valeurs ?
2. Proposez une refonte : quel label garder, où déplacer l'identifiant utilisateur, comment conserver la capacité de diagnostic ?
3. Écrivez les requêtes PromQL d'audit : top 10 des métriques par nombre de séries, top 10 des labels cardinaux, séries ajoutées par cible sur 1 heure.
4. Choisissez trois réglages de tuning (scrape, buckets, rétention, file remote write, batch OTel) et estimez leur impact sur le disque, la mémoire et la latence. Comment vérifiez-vous l'impact après déploiement ?
5. Rédigez un plan de migration en trois étapes avec rollback et métriques de succès.

**Résultat attendu** (modèle ci-dessus) : `series_totales=37684` ; `http_requests_total` domine avec 36 000 séries à cause de `user_id` (2 000 × 3 × 2 × 3), devant `container_cpu_usage_seconds_total` (1 600 séries) et `http_request_duration_seconds_bucket` (84 séries) ; après suppression de `user_id`, `series_apres_suppression_user_id=1702` et `reduction=95.5%`. Remplacez ces valeurs par vos données réelles : l'ordre de grandeur et la méthode priment.

### Dépannage

- Une baisse de cardinalité qui ne se voit pas dans `head_series` peut venir de séries « stale » qui mettent du temps à expirer ; vérifiez aussi `scrape_series_added`.
- Un collecteur qui perd des données malgré une file vide peut être limité par le CPU, le disque ou l'exportateur ; regardez `otelcol_exporter_send_failed_*` et les refus de `memory_limiter`.
- Après une suppression de label, vérifiez les alertes et dashboards : une règle qui référence un label supprimé renvoie un résultat vide sans erreur explicite.

## 8.6 Quiz

1. Pourquoi la cardinalité est-elle le premier levier de tuning ?
2. Quelle différence entre `labeldrop` dans `metric_relabel_configs` et ne pas exposer le label à la source ?
3. Pourquoi `memory_limiter` doit-il être placé avant `batch` dans un collecteur ?
4. Quels risques présente une file remote write très grande ?
5. Comment vérifier qu'une suppression de métrique n'a pas cassé une alerte ?

> **À retenir**
> Tuner, c'est **mesurer, réduire, puis dimensionner**. La meilleure optimisation est souvent de supprimer un label inutile ou un scrape trop fréquent, pas d'acheter du CPU. Chaque changement de configuration doit être versionné, testé sur des données réalistes et accompagné d'un indicateur de succès et d'un rollback.

# Module 9 — Sécurité, gouvernance et coût de l'observabilité

> **Objectifs**
>
> - Identifier les menaces propres aux pipelines d'observabilité et appliquer les contrôles adaptés.
> - Concevoir l'authentification, l'autorisation, l'isolation multi-tenant et la protection des données sensibles.
> - Mettre en place une gouvernance des données, des accès et des changements conforme aux exigences légales.
> - Piloter le coût de l'observabilité avec des indicateurs d'unit economics, du showback/chargeback et des budgets.
> - Réaliser l'atelier : sécuriser un pipeline et construire un tableau de bord de coût par équipe.

**Durée** : 4 h · **Prérequis** : modules 3, 4 et 8 · **Atelier associé** : pipeline sécurisé et maîtrise des coûts.

## 9.0 Comprendre les concepts

Une plateforme d'observabilité voit **tout** : identités, secrets parfois, données métier, traces de paiement, journaux d'audit, topologie réseau, versions de bibliothèques. C'est une cible de choix pour un attaquant et une source de risque de conformité. Les menaces incluent l'accès non autorisé aux logs contenant des données personnelles, l'injection de métriques falsifiées, l'exfiltration via un exportateur compromis, le déni de service par explosion de cardinalité, la fuite de secrets dans des attributs de trace, ou l'utilisation d'un collecteur comme rebond réseau. La sécurité doit être conçue dans le pipeline, pas ajoutée après l'incident.

La **gouvernance** répond à : qui possède chaque signal, quelle est sa classification, combien de temps le conserver, qui peut le consulter, comment les changements sont approuvés et comment les accès sont revus. Le **coût** est une dimension de gouvernance : sans allocation par équipe ou par service, les producteurs n'ont aucune incitation à réduire la cardinalité ou les logs verbeux, et la facture devient un sujet politique au lieu d'un sujet d'ingénierie.

Le **FinOps de l'observabilité** applique les principes FinOps : visibilité, allocation, optimisation, prévision. On mesure le coût par service, par équipe, par tenant et par type de signal ; on compare ce coût à la valeur (MTTR réduit, incidents évités, conformité) ; on optimise par la conception (cardinalité, rétention, échantillonnage, tiering) ; on prévoit les pics et les lancements. Le fournisseur, le contrat et les remises font partie du levier, mais l'architecture détermine l'essentiel.

## 9.1 Sécuriser le pipeline

**Authentification et autorisation** : n'exposez jamais Prometheus, Alertmanager, Grafana, Loki, Tempo ou un collecteur sans authentification sur Internet. Utilisez OIDC/SSO pour les humains, des rôles RBAC par équipe, par environnement et par type de données, et des comptes de service à privilèges minimaux pour les machines. Séparez les rôles de lecture, d'écriture de règles, d'administration et d'exploration de logs sensibles. Activez l'authentification mutuelle TLS (mTLS) entre collecteurs et backend, ou au minimum TLS avec jetons à rotation courte stockés dans un gestionnaire de secrets, jamais dans un fichier YAML versionné.

**Surface d'attaque** : les exportateurs et les endpoints `/metrics` peuvent fuiter des informations (versions, noms internes, chemins, variables d'environnement). Restreignez l'accès réseau, utilisez des NetworkPolicies, des principes de moindre privilège Kubernetes (service accounts dédiés, pas de `cluster-admin` pour un collecteur), et n'exposez pas les ports d'administration du collecteur. Un collecteur qui reçoit des données OTLP doit être authentifié, limité en taille de message et en débit, et protégé contre les attributs malformés. Mettez à jour les composants : les collecteurs, Grafana, Prometheus et les bibliothèques d'instrumentation ont des CVE régulières ; intégrez-les à votre gestion de vulnérabilités et produisez un SBOM si nécessaire.

**Protection des données** : classez les données avant de les collecter. Les logs et traces ne doivent pas contenir de mots de passe, jetons, numéros de carte, données de santé ou identifiants personnels inutiles. Appliquez une **redaction** à la source (filtres de logs, processeurs OTel `attributes`/`redaction`, masquage dans les bibliothèques), puis une défense en profondeur côté backend. Chiffrez au repos et en transit, gérez les clés (KMS/HSM), et limitez la rétention des données sensibles. Les **exemplaires** et les **profils** peuvent révéler des noms de fonctions, des chemins ou des requêtes : traitez-les avec la même rigueur.

**Multi-tenant** : isolez les données par tenant ou par équipe avec des labels et des politiques d'accès, mais vérifiez que l'isolation est réellement appliquée côté requêtes et côté stockage. Les limites par tenant (séries, ingestion, requêtes, rétention) protègent la plateforme contre un voisin bruyant et contre une facture incontrôlée. Auditez les accès et les exportations de données ; journalisez les changements de règles, de dashboards et de silences.

## 9.2 Gouvernance, conformité et cycle de vie

Un **catalogue de signaux** (data catalog) documente pour chaque métrique, log ou trace : propriétaire, description, classification, source, rétention, consommateurs, SLO associés. Il réduit les doublons, facilite les revues de coût et permet de savoir quoi supprimer sans casser un dashboard. Les labels de coût et d'ownership doivent être cohérents : `team`, `service`, `env`, `cost_center` si nécessaire, sans créer une cardinalité inutile.

La **politique de rétention** découle des obligations légales, des besoins d'investigation et du coût. Distinguez les données opérationnelles (courtes), les données d'audit (souvent longues et immuables), les données de sécurité (rétention spécifique) et les agrégats de capacité (longue durée). Documentez les durées, les mécanismes de suppression et les procédures d'export. Vérifiez la conformité au RGPD et aux autres régimes applicables : base légale, minimisation, droits des personnes, contrats de sous-traitance, transferts hors UE, résidence des données, journaux d'accès. Pour un SaaS, vérifiez les sous-traitants, les certifications, les clauses de sortie et la localisation des sauvegardes.

Les **revues d'accès** périodiques, la séparation des environnements, la revue des changements de règles d'alerte et de silences, et la gestion des secrets font partie du contrôle interne. Les silences Alertmanager doivent être tracés (auteur, motif, expiration) ; les règles d'alerte et les dashboards doivent être versionnés et revus comme du code. Prévoyez un processus de réponse à incident de sécurité pour la plateforme elle-même : que faire si un jeton de collecteur fuit, si un tableau de bord expose des données, si un exportateur est compromis ?

## 9.3 FinOps de l'observabilité

Les principaux postes de coût sont l'ingestion, le stockage, les requêtes, les licences par siège ou par hôte et le temps d'exploitation. Les leviers techniques : réduire la cardinalité, ajuster la rétention, échantillonner logs et traces, utiliser des paliers de stockage (chaud/froid), compresser, dédupliquer, supprimer les données non consultées, choisir des résolutions adaptées et éviter les dashboards qui interrogent des plages inutiles. Les leviers organisationnels : facturation interne (chargeback) ou refacturation (showback), budgets par équipe, revue mensuelle des coûts, critères d'acceptation des nouvelles métriques et logs, formation des développeurs.

Définissez des **indicateurs** : coût par service, coût par requête ou par transaction, coût par utilisateur, coût par GB ingéré, coût par série active, pourcentage du budget, prévision à 3 mois. Comparez ces indicateurs à la valeur : réduction du MTTR, incidents évités, satisfaction des équipes, conformité. Un coût qui augmente avec le trafic peut être sain si le coût par transaction diminue ; un coût qui augmente plus vite que le trafic signale une dérive de cardinalité, de rétention ou de mauvaise configuration.

Le **budget** doit être un garde-fou, pas une surprise. Alertes de dépassement (50 %, 80 %, 100 %), revue des pics, contrôle des environnements de test (souvent oubliés), expiration des données de debug, et négociation des engagements si le volume est prévisible. Attention aux effets de bord : couper la rétention des logs d'audit peut créer un risque de conformité ; réduire l'échantillonnage des traces peut augmenter le MTTR. Arbitrez explicitement avec les parties prenantes.

## 9.4 Atelier — Sécuriser un pipeline et maîtriser les coûts

**Contexte** : une entreprise de 400 personnes exploite Prometheus et Grafana auto-hébergés, Loki pour les logs et un SaaS de traces. Trois équipes produit, une équipe plateforme, un environnement de test, des données de paiement dans les logs et une facture d'observabilité en hausse de 60 % en six mois.

**Travail demandé** :

1. Réalisez une analyse de menaces simple : actifs, menaces, vulnérabilités, contrôles existants, contrôles manquants. Priorisez trois risques majeurs.
2. Proposez une architecture cible : OIDC pour les humains, mTLS/jetons pour les collecteurs, RBAC par équipe, redaction des logs à la source, séparation des données d'audit, isolation des environnements. Quels composants restent auto-hébergés et lesquels passent en SaaS ?
3. Définissez une politique de rétention par type de données et justifiez-la (opérationnel, audit, sécurité, capacité).
4. Construisez un tableau de coût par équipe : ingestion, stockage, licences, temps d'exploitation. Quels labels utilisez-vous pour l'allocation ? Quelles données manquent ?
5. Choisissez cinq actions de réduction de coût avec un gain estimé, un effort et un risque. Par exemple : supprimer `user_id` des métriques, échantillonner les traces à 10 % hors erreurs, passer les logs de debug en rétention 7 jours, migrer les métriques anciennes vers un stockage froid, renégocier le contrat SaaS.
6. Rédigez une alerte de budget et un processus de revue mensuelle : qui regarde quoi, quelles décisions, comment éviter que la réduction du coût ne dégrade la fiabilité.

**Livrable** : un dossier de deux pages (risques, architecture, rétention, coûts, plan d'action) et un tableau de bord de suivi. **Critères de réussite** : les contrôles sont proportionnés aux risques, les données sensibles sont protégées, les coûts sont attribués et les actions de réduction ont un plan de vérification.

## 9.5 Quiz

1. Pourquoi un collecteur d'observabilité doit-il être traité comme un composant de sécurité critique ?
2. Quelle différence entre authentification et autorisation dans une plateforme multi-équipe ?
3. Quelles données ne doivent jamais apparaître dans des logs ou des traces, et comment les protéger en profondeur ?
4. Quels indicateurs de coût utilisez-vous pour piloter l'observabilité ?
5. Pourquoi une réduction de coût peut-elle augmenter le risque opérationnel ou de conformité ?

> **À retenir**
> Une plateforme d'observabilité est à la fois un **actif critique** et un **centre de coûts**. Protégez les données et les accès dès la conception, documentez la propriété et la rétention, et pilotez le coût par la valeur et la conception plutôt que par des coupes budgétaires aveugles.

# Module 10 — Opérations SRE et maturité

> **Objectifs**
>
> - Organiser la réponse à incident, les rôles, la communication et les postmortems.
> - Planifier la fiabilité proactive : game days, chaos engineering, capacité, gestion des changements.
> - Réduire le toil, automatiser les runbooks et intégrer les budgets d'erreur aux décisions produit.
> - Évaluer la maturité SRE avec un modèle concret et construire une feuille de route réaliste.
> - Réaliser l'atelier : retour d'incident et plan de maturité sur six mois.

**Durée** : 3 h 30 · **Prérequis** : modules 1 à 9 · **Atelier associé** : retour d'incident et plan de maturité.

## 10.0 Comprendre les concepts

Le SRE n'est pas seulement un ensemble d'outils : c'est une **pratique d'ingénierie** qui applique les principes du génie logiciel à l'exploitation. Elle repose sur quelques engagements : des SLO explicites, un budget d'erreur qui arbitre la vitesse de livraison, une réduction mesurée du toil, une automatisation des tâches répétitives, une gestion d'incident structurée et une culture d'apprentissage sans blâme. Une équipe peut installer Prometheus sans faire du SRE ; elle fait du SRE quand elle utilise les signaux pour décider, apprendre et améliorer le système.

La **maturité** n'est pas un concours de tools : elle se mesure à la capacité à détecter et rétablir vite, à la qualité des alertes, à la clarté des responsabilités, à la fiabilité des déploiements et à la réduction durable du toil. Une organisation peut avoir une plateforme sophistiquée et une culture d'astreinte chaotique, ou des outils simples et des pratiques excellentes. Le modèle de maturité sert à identifier les prochains pas utiles, pas à classifier les équipes.

La fiabilité est un **système socio-technique** : elle dépend du code, de l'infrastructure, des processus, des incentives et des rôles. Un budget d'erreur ignoré par le produit, une astreinte sans relève, un postmortem sans suivi, un runbook qui n'a jamais été testé : ce sont des problèmes de système, pas de personnes. Les pratiques de ce module visent à rendre ces défaillances visibles et corrigeables.

## 10.1 Incidents, astreinte et apprentissage

Un **incident** se déclare dès qu'un service ne remplit plus son SLO ou qu'un risque significatif apparaît. Définissez une échelle de gravité simple : par exemple SEV1 (impact majeur sur les utilisateurs ou la sécurité, communication direction), SEV2 (dégradation significative d'un service critique), SEV3 (impact limité ou contournement disponible), SEV4 (pas d'impact utilisateur, risque ou dette). Chaque niveau a un délai de prise en charge, un canal, des rôles et une obligation de communication ou de postmortem.

Les rôles pendant un incident : **commandant d'incident** (coordonne, décide, ne débogue pas nécessairement), **opérations** (investiguent et agissent), **communication** (informe les parties prenantes et les clients), **scribe** (chronologie et décisions). Pour un petit incident, une personne peut cumuler plusieurs rôles, mais la confusion des rôles dans un incident majeur ralentit tout le monde. Utilisez un canal unique, un document partagé et des mises à jour à intervalle régulier, même sans changement.

Le **postmortem sans blâme** décrit les faits, les causes contributives, les mécanismes de détection et de réponse, les ce-qui-a-bien-marché et les actions. Formulez les causes au niveau système : « l'alerte de latence n'a pas été configurée pour le nouveau service » plutôt que « X a oublié ». Chaque action a un propriétaire, une échéance et un critère de vérification ; les actions sans suivi sont la principale cause de répétition des incidents. Mesurez le temps entre l'incident et la clôture des actions, pas seulement le nombre de postmortems.

L'**astreinte** doit être soutenable : rotation, relève, escalade, accès, documentation, compensation ou reconnaissance, et limite du nombre de pages. Une astreinte qui épuise les équipes produit des erreurs, des départs et une culture de silence. Le droit de dire « l'alerte est mauvaise » doit être explicite : toute alerte non actionnable doit être corrigée ou supprimée lors de la revue d'astreinte.

## 10.2 Fiabilité proactive : game days, chaos, capacité, changements

La fiabilité ne s'améliore pas seulement en réagissant. Les **game days** font pratiquer la réponse à incident dans un cadre contrôlé : panne simulée, rôle de commandant, communication, utilisation des runbooks, chronologie. Ils révèlent les runbooks obsolètes, les alertes manquantes, les dépendances cachées et les problèmes de coordination. Commencez petit : un scénario, un environnement de test ou de préproduction, un objectif clair, un debrief.

Le **chaos engineering** introduit volontairement des perturbations contrôlées (latence réseau, perte de paquets, arrêt d'une instance, saturation CPU, erreur d'une dépendance) pour vérifier la résilience. Il exige un périmètre, une hypothèse, des garde-fous, une capacité d'arrêt, des métriques de succès et une analyse. Ne lancez pas de chaos en production sans maturité d'observabilité, sans budget d'erreur disponible et sans plan de rollback. Les outils (Chaos Mesh, Litmus, AWS Fault Injection Simulator, etc.) ne remplacent pas l'expérience de conception.

La **capacité** se planifie avec les tendances de trafic, les pics saisonniers, les lancements produit et les délais de provisionnement. Calculez la marge avant saturation, le temps de réponse à une hausse, les limites des dépendances (base, file, quota cloud, licences) et les modes de dégradation. Testez la montée en charge et documentez le comportement au-delà de la capacité prévue. Un système qui tient à 2× la charge nominale n'est pas forcément prêt pour un lancement à 5×.

La **gestion des changements** réduit les incidents : déploiements progressifs (canary, blue/green), feature flags, tests automatisés, rollback rapide, fenêtres de changement, séparation des changements d'infrastructure et de code, et observabilité immédiate après déploiement. Les déploiements sont une source majeure d'incidents : intégrer les événements de déploiement aux dashboards et comparer les SLO avant/après permet de détecter et d'annuler vite. Le changement n'est pas l'ennemi : l'ennemi est le changement non observé et non réversible.

## 10.3 Maturité, toil et feuille de route

Un modèle de maturité utile comporte quelques niveaux, par exemple :

| Niveau | Caractéristiques | Prochains pas typiques |
|---|---|---|
| **0 — Réactif** | Alertes sur les ressources, pas de SLO, astreinte non structurée, logs dispersés | Définir les services critiques, un premier SLO, centraliser les logs et les alertes |
| **1 — Établi** | SLO de base, runbooks, astreinte formalisée, dashboards par service | Réduire la cardinalité, alertes SLO, postmortems systématiques |
| **2 — Proactif** | Budgets d'erreur utilisés, tests de charge, game days, automatisation des runbooks | Capacité prévisionnelle, chaos contrôlé, FinOps, SLO par parcours |
| **3 — Optimisé** | Fiabilité intégrée au produit, toil faible, décisions pilotées par la fiabilité | Amélioration continue, innovation fiable, benchmark interne |
| **4 — Apprenant** | Culture d'apprentissage, anticipation des risques, résilience organisationnelle | Maintien, transfert de connaissances, adaptation aux nouveaux risques |

Le **toil** se mesure : temps passé sur des tâches manuelles répétitives, fréquence, nombre de personnes, automatisable ou non. Classez les tâches et attaquez d'abord celles à fort volume et faible risque. Un runbook automatisable peut devenir un script testé, un job d'auto-remédiation ou une alerte enrichie. Automatisez avec prudence : une automatisation qui redémarre des services en boucle peut aggraver une panne ; prévoyez des limites, des kill switches et des logs d'audit.

Les **indicateurs** combinent SRE et livraison : disponibilité et budgets d'erreur, MTTD/MTTR, pages par astreinte, ratio d'alertes actionnables, incidents récurrents, temps de rétablissement des déploiements, fréquence et délai de déploiement, taux d'échec des changements, temps de cycle, temps de restauration, coût par transaction. Choisissez peu d'indicateurs, reliés à une décision. Un tableau de bord de maturité sans action est du théâtre.

La **migration** d'un monitoring legacy (Zabbix, Nagios, scripts maison) vers une plateforme moderne se fait par coexistence : inventaire des cas d'usage et des alertes, cartographie des propriétaires, migration des signaux critiques d'abord, comparaison des alertes, double collecte, formation, puis décommissionnement. Ne migrez pas pour la mode : identifiez les problèmes concrets (bruit, coût, couverture, MTTR) et mesurez l'amélioration.

## 10.4 Atelier — Retour d'incident et plan de maturité

**Contexte** : un incident de 45 minutes a touché le paiement d'un site e-commerce. Un déploiement a introduit une régression dans le calcul des frais de port, les erreurs 500 ont augmenté avec 12 minutes de retard à la détection, l'astreinte a reçu 60 alertes dont beaucoup de doublons, le runbook de rollback était obsolète et le postmortem précédent sur un sujet similaire n'avait pas eu d'actions suivies.

**Travail demandé** :

1. Reconstruisez la chronologie de l'incident (détection, diagnostic, rétablissement, communication) et identifiez les causes contributives à tous les niveaux : code, déploiement, alerting, astreinte, documentation, organisation.
2. Classez l'incident (SEV1 à SEV4) et justifiez. Quels rôles auraient dû être activés ? Quelles communications et à quels moments ?
3. Rédigez un postmortem sans blâme d'une page : résumé, impact, chronologie, causes, ce qui a fonctionné, actions avec propriétaire et échéance.
4. Proposez cinq améliorations mesurables : par exemple alerte sur le burn rate, canary avec analyse automatique, réduction des alertes redondantes, test du runbook, revue mensuelle des actions. Pour chacune, donnez un indicateur et une cible à 3 mois.
5. Évaluez le niveau de maturité de l'équipe sur l'échelle proposée et construisez une feuille de route de six mois avec trois priorités, des jalons et des risques.
6. Comment intégrez-vous le budget d'erreur dans la décision de déployer la semaine suivante ? Quel processus et quel arbitrage proposez-vous ?

**Livrable** : postmortem, plan d'action et feuille de route sur une page chacun. **Critères de réussite** : les actions sont spécifiques, attribuées et vérifiables ; les causes ne se limitent pas à « erreur humaine » ; la feuille de route est réaliste et priorisée par impact.

## 10.5 Quiz

1. Quels rôles sont utiles dans un incident majeur, et pourquoi séparer la coordination du débogage ?
2. Qu'est-ce qu'un game day et que révèle-t-il qu'un tableau de bord ne montre pas ?
3. Quels garde-fous avant un exercice de chaos en production ?
4. Comment mesurez-vous le toil et quelles tâches automatiser en premier ?
5. Pourquoi les actions de postmortem sans propriétaire ni échéance sont-elles presque toujours inutiles ?

> **À retenir**
> La maturité SRE se reconnaît à la capacité à **détecter vite, rétablir vite, apprendre et réduire le toil**. Les outils comptent, mais ce sont les boucles de décision — SLO, budget d'erreur, postmortem, revue d'astreinte, capacité, changement progressif — qui transforment une plateforme de monitoring en pratique de fiabilité durable.

# Examen final — Monitoring & SRE en pratique

**Durée** : 2 heures · **Matériel autorisé** : calculatrice, notes personnelles d'une page, documentation officielle en ligne en cas d'examen ouvert · **Total** : 100 points.

**Consignes** : répondez de manière concise mais justifiée. Pour les calculs, indiquez la formule et l'unité. Pour les requêtes PromQL et les configurations, la lisibilité et la justesse priment sur la longueur. Les corrigés se trouvent en **annexe E**.

## Partie 1 — QCM (20 questions, 1 point chacune)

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

## Partie 2 — Exercices (4 exercices, 20 points chacun)

### Exercice 1 — SLO, budget d'erreur et politique (20 points)

Un service de paiement traite 20 millions de requêtes sur 30 jours glissants. Son SLO de disponibilité est de 99,9 %. Sur la fenêtre, 4 000 requêtes ont échoué (erreurs applicatives et timeouts).

1. Calculez le budget d'erreur en nombre de requêtes, le taux d'erreur observé, le budget consommé en pourcentage et le budget restant. (6 pts)
2. Le taux d'erreur des 30 dernières minutes est de 8 %. Calculez le burn rate sur cette fenêtre et expliquez ce que signifie un burn rate de 80 pour la fenêtre de 30 jours. (4 pts)
3. Proposez une alerte multi-fenêtres : seuils indicatifs pour une page et pour un ticket, sur quelles fenêtres, et pourquoi. (4 pts)
4. Rédigez les trois premières actions de la politique d'erreur si le budget est épuisé. (3 pts)
5. Proposez un second SLI (latence) : formule, seuil, fenêtre, et source de mesure. (3 pts)

### Exercice 2 — PromQL et règles (20 points)

On dispose des métriques suivantes : `http_requests_total{service,method,code}`, `http_request_duration_seconds_bucket{service,le}` et `up{job,instance}`.

1. Écrivez la requête du taux d'erreur 5xx par service sur 5 minutes. (4 pts)
2. Écrivez la requête du p95 de latence par service sur 5 minutes avec des histogrammes. (4 pts)
3. Écrivez une requête d'audit qui affiche les 10 métriques ayant le plus de séries actives. (4 pts)
4. Transformez l'expression d'erreur en recording rule `job:http_error_ratio:rate5m`, puis écrivez une alerte `APIHighErrorRate` à 2 % pendant 2 minutes avec labels `severity: page`, `team: payments`, et annotations utiles. (5 pts)
5. Identifiez l'erreur dans cette expression et corrigez-la : `avg(rate(http_requests_total{code=~"5.."}[5m]) / rate(http_requests_total[5m]))`. Expliquez pourquoi le calcul est trompeur. (3 pts)

### Exercice 3 — Architecture, cardinalité et coût (20 points)

Une plateforme scrape 800 cibles, avec en moyenne 150 séries par cible, 20 000 séries supplémentaires, un intervalle de 15 s et 60 jours de rétention dans Prometheus local. Elle ingère aussi 80 GB/jour de logs et 20 GB/jour de traces.

1. Estimez les séries actives et le débit d'échantillons par seconde. Proposez un dimensionnement de disque avec une compression supposée de 1,7 octet par échantillon et 25 % de marge WAL/index. (6 pts)
2. Deux métriques dominent : `http_requests_total` avec le label `user_id` et `http_request_duration_seconds_bucket` avec 25 buckets et `route` non normalisée. Proposez trois actions de réduction de cardinalité et leur impact attendu. (5 pts)
3. Choisissez une architecture de longue durée (Prometheus + Thanos, Mimir, VictoriaMetrics ou SaaS) et justifiez en trois critères. Quels composants surveillez-vous ? (5 pts)
4. Rédigez un plan de rétention par signal (métriques, logs, traces) et deux garde-fous de coût. (4 pts)

### Exercice 4 — Incident, astreinte et maturité (20 points)

Vendredi 18 h, un déploiement du service `checkout` introduit une erreur de calcul de taxe. Les erreurs 500 augmentent à 18 h 05. L'alerte `HighErrorRate` se déclenche à 18 h 17. L'astreinte reçoit 45 notifications pour 6 alertes réelles, dont des doublons par pod. Le runbook de rollback date de deux ans et référence un ancien pipeline. Le rollback est effectué à 18 h 38. La direction est informée à 18 h 55 par un message du support client.

1. Classez l'incident (SEV1 à SEV4) et justifiez. Quels rôles auraient dû être actifs ? (4 pts)
2. Relevez au moins cinq causes contributives à différents niveaux (déploiement, alerting, astreinte, documentation, communication, organisation). (5 pts)
3. Rédigez un plan de six actions correctives avec propriétaire, échéance indicative et indicateur de succès. (6 pts)
4. Expliquez comment le budget d'erreur aurait pu modifier la décision de déployer le vendredi soir, et quel arbitrage vous proposez pour les trois prochains déploiements. (3 pts)
5. Proposez deux améliorations d'astreinte mesurables et un exercice de game day pour tester le nouveau runbook. (2 pts)

# Annexe A — Glossaire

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

# Annexe B — Checklists et modèles

## B.1 Fiche de SLO

```text
Service / parcours :
Propriétaire (équipe, canal) :
SLI : [événement bon] / [événement total]
Source de mesure (RUM, synthétique, métrique serveur, logs) :
Fenêtre : [30 jours glissants / calendaire / 7 jours]
SLO cible : [99,9 %]
Justification de la cible (historique, attente utilisateur, dépendances) :
Budget d'erreur : [valeur en requêtes, minutes ou événements]
Seuil de page : burn rate [x] sur [fenêtre] et [y] sur [fenêtre]
Seuil de ticket : burn rate [z] sur [fenêtre]
Exclusions documentées :
Politique d'erreur : [actions si budget épuisé ou burn rate critique]
Dashboard : [lien]
Runbooks : [liens]
Dernière revue / prochaine revue :
```

## B.2 Revue d'un dashboard

- [ ] La première rangée répond à « le service est-il sain ? » (SLO, golden signals).
- [ ] Chaque panneau répond à une question précise et possède un titre explicite.
- [ ] Unités, échelles et seuils sont cohérents ; les couleurs ne sont pas le seul codage.
- [ ] Les événements de déploiement et de changement sont visibles.
- [ ] Les séries sont agrégées et filtrables par service, environnement et région.
- [ ] Le nombre de séries par panneau et la plage par défaut sont maîtrisés.
- [ ] Les requêtes coûteuses sont pré-calculées ou mises en cache.
- [ ] Les liens vers traces, logs et runbooks sont présents.
- [ ] Le dashboard est versionné et déployé par pipeline.
- [ ] Un nouvel arrivant comprend le dashboard en moins de deux minutes.

## B.3 Revue d'une alerte

- [ ] L'alerte est liée à un SLO, à un symptôme utilisateur ou à un risque imminent actionnable.
- [ ] Elle possède un propriétaire, une sévérité et un runbook.
- [ ] Le seuil et la fenêtre sont justifiés par des données historiques.
- [ ] La durée `for` évite les faux positifs sans retarder excessivement la détection.
- [ ] Les annotations contiennent la valeur observée, le seuil, le service et les liens utiles.
- [ ] La règle est testée (`promtool test rules` ou équivalent) et passée en revue.
- [ ] Une revue d'astreinte a confirmé qu'elle conduit à une action ou à un ticket.
- [ ] Les doublons et alertes dérivées sont gérés par groupement ou inhibition.
- [ ] Les silences éventuels ont une durée, un motif et un auteur.

## B.4 Modèle de runbook

```text
Titre de l'alerte :
Service et propriétaire :
Impact utilisateur attendu :

Symptômes et confirmations :
  1.
  2.

Diagnostic :
  - Dashboard :
  - Requêtes PromQL / logs / traces :
  - Commandes de vérification :

Actions de remédiation :
  1. [action] — commande ou procédure — résultat attendu
  2. ...

Rollback :
  - Condition de déclenchement :
  - Procédure :
  - Vérification après rollback :

Escalade :
  - Après [durée] sans progrès, contacter [équipe / personne] via [canal].

Critères de résolution :
  - SLO revenu à [cible] pendant [durée].
  - Alertes éteintes.
  - Communication de fin effectuée.

Dernier test du runbook :
```

## B.5 Modèle de postmortem

```text
Titre :
Date / durée / sévérité :
Commandant d'incident / participants :

Résumé (3 phrases) :
Impact (utilisateurs, revenus, conformité, réputation) :
Détection (heure, moyen, délai) :
Rétablissement (heure, action, durée) :

Chronologie (UTC) :
  HH:MM — événement / décision

Causes contributives (système, processus, technique) :
  1.
  2.

Ce qui a bien fonctionné :
Ce qui a manqué ou a été difficile :

Actions :
  | Action | Propriétaire | Échéance | Critère de vérification |
  |---|---|---|---|

Décisions / arbitrages :
Partage et suivi :
```

## B.6 Passation d'astreinte

- [ ] État des incidents en cours et des alertes silencées (avec expiration).
- [ ] Changements récents ou prévus pendant la période.
- [ ] Risques connus : dépendances, capacité, certificats, migrations.
- [ ] Actions de postmortem en attente et échéances.
- [ ] Alertes connues comme bruyantes ou cassées, avec contournement.
- [ ] Accès vérifiés : VPN, SSO, outils, téléphonie, runbooks.
- [ ] Canal de communication et personne à escalader en cas de doute.
- [ ] Confirmation écrite de la passation.

## B.7 Checklist sécurité d'un pipeline d'observabilité

- [ ] Authentification forte pour les humains (OIDC/SSO, MFA).
- [ ] RBAC par équipe, environnement et type de données ; principe du moindre privilège.
- [ ] TLS/mTLS ou jetons courts entre collecteurs et backend ; secrets hors du code.
- [ ] Endpoints de collecte non exposés à Internet ; NetworkPolicies et filtrage.
- [ ] Redaction des données sensibles à la source et contrôle des attributs de trace/log.
- [ ] Chiffrement au repos et en transit ; gestion des clés documentée.
- [ ] Politique de rétention par type de données et procédure de suppression.
- [ ] Journal d'audit des changements de règles, dashboards, silences et accès.
- [ ] Gestion des vulnérabilités et des CVE des composants d'observabilité.
- [ ] Limites par tenant (séries, débit, requêtes) et protection contre l'explosion de cardinalité.
- [ ] Procédure de réponse à incident si un jeton ou un collecteur est compromis.

## B.8 Checklist FinOps de l'observabilité

- [ ] Coût par service, équipe et type de signal visible chaque mois.
- [ ] Labels d'allocation cohérents et documentés.
- [ ] Budgets et alertes de dépassement définis.
- [ ] Top contributeurs de cardinalité, volume de logs et traces identifiés.
- [ ] Envs de test et de développement limités en rétention et en volume.
- [ ] Politique de rétention par palier appliquée et vérifiée.
- [ ] Échantillonnage des traces et logs revu.
- [ ] Requêtes et dashboards coûteux revus.
- [ ] Coût comparé à la valeur (MTTR, incidents évités, conformité).
- [ ] Décisions de réduction avec propriétaire, gain estimé et risque documenté.

# Annexe C — Bibliographie et sources primaires

Les sources ci-dessous sont les documentations officielles et ouvrages de référence à privilégier. Les fonctionnalités, les prix et les versions évoluent : vérifiez toujours la documentation de la version déployée.

## C.1 SRE et fiabilité

- Google, *Site Reliability Engineering* : <https://sre.google/sre-book/table-of-contents/>
- Google, *The Site Reliability Workbook* : <https://sre.google/workbook/table-of-contents/>
- Google, *Building Secure and Reliable Systems* : <https://sre.google/books/building-secure-and-reliable-systems/>
- NIST, *Guide to Cloud Computing Security and Privacy* : <https://csrc.nist.gov/pubs/sp/800/144/final>
- FinOps Foundation, *FinOps Framework* : <https://www.finops.org/framework/>

## C.2 Métriques, Prometheus et OpenTelemetry

- Prometheus, documentation officielle : <https://prometheus.io/docs/>
- Prometheus, *Querying basics* et *Query functions* : <https://prometheus.io/docs/prometheus/latest/querying/basics/>
- Prometheus, *Alerting rules* : <https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/>
- Prometheus, *Storage* et *TSDB* : <https://prometheus.io/docs/prometheus/latest/storage/>
- Alertmanager, documentation : <https://prometheus.io/docs/alerting/latest/alertmanager/>
- OpenTelemetry, documentation : <https://opentelemetry.io/docs/>
- OpenTelemetry, spécification OTLP : <https://opentelemetry.io/docs/specs/otlp/>
- W3C, *Trace Context* : <https://www.w3.org/TR/trace-context/>

## C.3 Logs, traces, profils et visualisation

- Grafana, documentation : <https://grafana.com/docs/>
- Grafana Loki : <https://grafana.com/docs/loki/latest/>
- Grafana Tempo : <https://grafana.com/docs/tempo/latest/>
- Grafana Pyroscope : <https://grafana.com/docs/pyroscope/latest/>
- Jaeger, documentation : <https://www.jaegertracing.io/docs/>
- Elastic, documentation Elasticsearch : <https://www.elastic.co/guide/index.html>
- OpenSearch, documentation : <https://docs.opensearch.org/latest/>
- web.dev, *Core Web Vitals* : <https://web.dev/articles/vitals>
- Prometheus Blackbox exporter : <https://github.com/prometheus/blackbox_exporter>

## C.4 Outils du marché

- Grafana Mimir : <https://grafana.com/docs/mimir/latest/>
- Thanos : <https://thanos.io/tip/thanos/getting-started.md/>
- VictoriaMetrics : <https://docs.victoriametrics.com/>
- Datadog, documentation : <https://docs.datadoghq.com/>
- Dynatrace, documentation : <https://docs.dynatrace.com/>
- New Relic, documentation : <https://docs.newrelic.com/>
- Splunk, documentation : <https://docs.splunk.com/>
- Zabbix, documentation : <https://www.zabbix.com/documentation/current/en/manual>
- Checkmk, documentation : <https://docs.checkmk.com/latest/en/>
- Icinga, documentation : <https://icinga.com/docs/icinga2/latest/doc/1-about/>
- Netdata, documentation : <https://learn.netdata.cloud/>
- AWS CloudWatch : <https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/WhatIsCloudWatch.html>
- Azure Monitor : <https://learn.microsoft.com/en-us/azure/azure-monitor/>
- Google Cloud Monitoring : <https://cloud.google.com/monitoring/docs>

## C.5 Sécurité, conformité et coût

- CNCF, *Cloud Native Security Whitepaper* : <https://github.com/cncf/tag-security/tree/main/community-resources/cloud-native-security-whitepaper>
- OWASP, *Logging Cheat Sheet* : <https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html>
- OWASP, *Secrets Management Cheat Sheet* : <https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html>
- CNIL, guides RGPD et sécurité : <https://www.cnil.fr/fr/reglement-europeen-protection-donnees>
- CIS, *Controls* : <https://www.cisecurity.org/controls>
- OpenTelemetry, *Security* et bonnes pratiques des collecteurs : <https://opentelemetry.io/docs/security/>
- Grafana, *Manage metrics cost and cardinality* : <https://grafana.com/docs/grafana-cloud/billing-and-usage/>

# Annexe D — Aide-mémoire commandes, PromQL et configuration

## D.1 PromQL essentiel

```promql
# Débit par seconde d'un counter (gère les resets)
rate(metric_total[5m])
increase(metric_total[1h])
irate(metric_total[5m])
delta(gauge_metric[10m])

# Agrégations
sum by (service) (rate(http_requests_total[5m]))
avg without (instance) (node_load1)
topk(5, sum by (service) (rate(http_requests_total[5m])))

# Ratio d'erreurs correct (agrégation des compteurs avant division)
sum(rate(http_requests_total{code=~"5.."}[5m]))
/
sum(rate(http_requests_total[5m]))

# p95 d'un histogramme
histogram_quantile(0.95,
  sum by (le) (rate(http_request_duration_seconds_bucket[5m])))

# Absence de données / cible en panne
absent(up{job="api"} == 1)
up{job="api"} == 0

# Audit de cardinalité
count by (__name__) ({__name__=~".+"})
topk(10, count by (__name__) ({__name__=~".+"}))
topk(10, count by (user_id) (http_requests_total))

# Filtre temporel et décalage
http_requests_total @ 1700000000
http_requests_total offset 1h

# Comparaison avec seuil, en conservant les valeurs
http_request_duration_seconds_bucket > 0.5
```

Règles de fenêtre : avec un scrape de 15 s, utilisez au moins `[1m]` pour un `rate`, souvent `[5m]` pour des alertes stables. Pour un SLO de 30 jours, une fenêtre brute `[30d]` coûte cher : préférez des recording rules agrégées.

## D.2 Relabeling et filtrage

```yaml
relabel_configs:
  - source_labels: [__meta_kubernetes_pod_label_app]
    target_label: service
  - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
    action: keep
    regex: "true"
  - source_labels: [__address__]
    regex: "(.+):(.+)"
    target_label: __address__
    replacement: "${1}:9100"

metric_relabel_configs:
  - source_labels: [__name__]
    regex: "go_.*|process_.*|promhttp_.*"
    action: drop
  - regex: "user_id|request_id|trace_id|url|pod_ip"
    action: labeldrop
```

`relabel_configs` modifie les cibles avant le scrape ; `metric_relabel_configs` filtre ou modifie les métriques après le scrape, avant ingestion.

## D.3 Configuration Prometheus minimale

```yaml
global:
  scrape_interval: 15s
  evaluation_interval: 15s
  external_labels:
    cluster: prod-eu
    replica: "1"

rule_files:
  - /etc/prometheus/rules/*.yml

alerting:
  alertmanagers:
    - static_configs:
        - targets: ["alertmanager:9093"]

scrape_configs:
  - job_name: prometheus
    static_configs:
      - targets: ["localhost:9090"]
  - job_name: node
    static_configs:
      - targets: ["node-1:9100", "node-2:9100"]
```

Options utiles (à adapter à la version) : `--storage.tsdb.path`, `--storage.tsdb.retention.time`, `--storage.tsdb.retention.size`, `--web.enable-lifecycle`, `--enable-feature=exemplar-storage`, `--web.config.file` pour TLS/authentification.

## D.4 Alertmanager

```bash
amtool alert query
amtool silence query
amtool silence add --alertmanager.url=http://alertmanager:9093 \
  --author="sre" --comment="maintenance" --duration=2h \
  alertname=~"Disk.*" service="node"
amtool config routes test --config.file=alertmanager.yml \
  --verify.receivers=pager severity=page service=api
amtool check-config alertmanager.yml
```

```yaml
receivers:
  - name: pager
    webhook_configs:
      - url: https://pager.example/webhook
        send_resolved: true
  - name: ticket
    webhook_configs:
      - url: https://tickets.example/webhook
route:
  receiver: ticket
  group_by: [alertname, service]
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
  routes:
    - matchers: [severity="page"]
      receiver: pager
```

## D.5 OpenTelemetry Collector

```yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318
  prometheus:
    config:
      scrape_configs:
        - job_name: api
          scrape_interval: 15s
          static_configs:
            - targets: ["api:8080"]
processors:
  memory_limiter:
    check_interval: 1s
    limit_mib: 1024
    spike_limit_mib: 256
  batch:
    send_batch_size: 8192
    timeout: 5s
exporters:
  prometheusremotewrite:
    endpoint: https://metrics.example/api/v1/write
    tls:
      insecure: false
    headers:
      Authorization: "Bearer ${env:METRICS_TOKEN}"
    sending_queue:
      enabled: true
      queue_size: 5000
    retry_on_failure:
      enabled: true
      max_elapsed_time: 300s
service:
  pipelines:
    metrics:
      receivers: [otlp, prometheus]
      processors: [memory_limiter, batch]
      exporters: [prometheusremotewrite]
```

## D.6 Outils en ligne de commande

```bash
# Vérifier et tester des règles Prometheus
promtool check rules rules.yml
promtool test rules tests.yml
promtool tsdb analyze /var/lib/prometheus/data

# Interroger l'API Prometheus
curl -s 'http://localhost:9090/api/v1/query?query=up'
curl -s 'http://localhost:9090/api/v1/status/tsdb' | jq
curl -s 'http://localhost:9090/api/v1/label/__name__/values' | jq '.data | length'

# Loki (logcli)
logcli --addr=http://loki:3100 labels
logcli --addr=http://loki:3100 query '{app="orders-api"} |= "timeout"' --since=1h

# TraceQL (Tempo) : spans en erreur d'un service
# { resource.service.name = "orders-api" && status = error }
```

## D.7 Formules utiles

- **Budget d'erreur en requêtes** : `total_requetes × (1 − SLO)`.
- **Burn rate** : `taux_erreur_observe / (1 − SLO)`.
- **Budget consommé sur une fenêtre** : `burn_rate × duree_fenetre / duree_slo`.
- **Séries actives** : `Σ (produit des cardinalités des labels)` pour chaque métrique.
- **Échantillons par jour** : `series_actives × 86400 / scrape_interval_secondes`.
- **Disque estimé** : `echantillons × retention × octets_par_echantillon × (1 + marge_WAL_index)`.
- **Mémoire Prometheus (ordre de grandeur)** : `series_actives × quelques Ko`, à mesurer sur votre version et votre charge.
- **Disponibilité composée (indicative)** : `Π disponibilité_dépendances` ; hypothèse d'indépendance souvent fausse, à utiliser avec prudence.

## D.8 Sources de métriques internes à surveiller

- Prometheus : `prometheus_tsdb_head_series`, `prometheus_tsdb_head_samples_appended_total`, `prometheus_tsdb_compaction_duration_seconds`, `prometheus_remote_storage_samples_pending`, `prometheus_remote_storage_failed_samples_total`, `prometheus_rule_evaluation_duration_seconds`.
- Scrapes : `up`, `scrape_duration_seconds`, `scrape_samples_scraped`, `scrape_series_added`.
- OTel Collector : `otelcol_process_runtime_heap_alloc_bytes`, `otelcol_exporter_queue_size`, `otelcol_exporter_send_failed_*`, `otelcol_processor_refused_*`.
- Alertmanager : `alertmanager_notifications_total`, `alertmanager_notifications_failed_total`, `alertmanager_alerts`, `alertmanager_silences`.
- Grafana : erreurs de requête, latence des datasources, nombre d'utilisateurs actifs.

# Annexe E — Corrigés des TP, ateliers et examen

Les corrigés donnent les résultats attendus et les points clés d'analyse. Pour les exercices ouverts, plusieurs réponses sont acceptables si elles sont justifiées, cohérentes avec les définitions et mesurables.

## E.1 TP 1 — SLI, SLO et politique d'erreur

**Résultats du script** :

```text
requetes=62198283 echecs=55071 lentes=350080
availability=0.999115 latency_ok=0.994372
budget_requetes=62198.3 utilise=55071 reste=7127.3
burn_6h=0.73 consomme_budget_6h=0.61%
decision=OK
```

**Analyse attendue** :

1. SLI mesurés : disponibilité HTTP (1 − échecs/total) et proportion de requêtes sous 500 ms. Il manque au minimum un SLI de latence au p95/p99, un SLI de succès métier (commande payée, réponse valide), et une mesure au point d'entrée utilisateur (DNS, TLS, load balancer). Les timeouts doivent être comptés comme échecs.
2. Le SLO de 99,9 % est tenu sur 30 jours (0,999115 > 0,999), avec 88,5 % du budget consommé. Le SLO de latence implicite de 99 % est tenu (99,44 %), mais avec une marge plus faible.
3. Le burn rate des 6 dernières heures est de 0,73 : il ne justifie pas une page à lui seul. En revanche, il ne reste que 11,5 % du budget mensuel ; une politique prudentielle (gel à 10 % restants) ou un incident ayant consommé 88 % du budget doit déclencher une revue de fiabilité. Le script applique un seuil de gel à 5 % restants, d'où `decision=OK` ; il faut discuter ce seuil.
4. Données nécessaires : logs d'accès et d'erreurs corrélés, traces des timeouts, métriques de la base et du réseau, statut des dépendances, taux d'erreur métier, et mesure synthétique externe. Un taux d'erreur applicatif de 0,08 % ne dit pas si les échecs sont des 500, des timeouts ou des réponses métier invalides.

## E.2 TP 2 — PromQL et histogramme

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

Le p95 est une **estimation par interpolation linéaire** dans le bucket qui contient le rang 0,95 × total. Si le bucket est large, l'erreur augmente. Un summary calcule des quantiles côté client, mais les quantiles de plusieurs instances ne peuvent pas être agrégés correctement : il faut les moyenner ou les agréger approximativement, ce qui n'a pas le sens d'un quantile global. L'histogramme permet `sum by (le)` avant `histogram_quantile`, au prix d'une série par bucket.

## E.3 TP 3 — Dimensionnement et collecteur

**Résultats** : `series_actives=48200`, `echantillons_par_jour=277632000`, `disque_30j=17.7 GB`, `memoire_estimee=168.7 MB`, `scrape_samples_par_seconde=3213`, `alerte=ok`.

**Points clés** :

- Le disque estimé inclut 25 % de marge WAL/index et suppose 1,7 octet par échantillon compressé. En pratique, prévoyez 50 % de marge et mesurez sur vos données.
- Un pipeline OTel doit contenir au minimum `memory_limiter`, `batch`, une file bornée et des retries avec limites. L'exportateur ne doit jamais contenir de jeton en clair : utilisez `${env:...}` ou un gestionnaire de secrets.
- Le collecteur doit s'auto-surveiller : mémoire heap, taille de file, échecs d'envoi, refus du `memory_limiter`, latence d'export.
- Rétention proposée : métriques fines 15 jours dans Prometheus, agrégats 180 jours dans un stockage long terme ; logs 30 jours (audit selon obligation) ; traces 14 jours avec échantillonnage. Les paliers doivent être documentés et testés.

## E.4 TP 4 — Matrice de choix et TCO

**Résultats** : `self_hosted_mensuel=4110 USD`, `saas_mensuel=1570 USD`, `self_hosted_36m=147960 USD`, `saas_36m=56520 USD`, `ecart_36m=-91440 USD`, `decision=saaS`.

**Analyse** : l'écart vient principalement des 0,25 ETP d'exploitation (2 250 USD/mois) et du stockage. Si l'équipe est déjà dédiée, si le volume est plus faible, ou si le SaaS augmente ses prix à l'ingestion, la conclusion peut changer. Une matrice de choix doit inclure des critères éliminatoires (conformité, SSO, résidence des données), des critères pondérés, un pilote sur données réelles et une stratégie de sortie. Les prix sont illustratifs : ne les utilisez pas comme devis.

## E.5 TP 5 — Trace et corrélation de logs

**Résultats** : `trace_duree=1900ms spans=7 erreurs=3`, `chemin_critique=frontend/POST /orders -> orders-api/create_order -> payments/POST /authorize -> payments/POST /authorize retry`, `span_le_plus_lent=create_order (1720ms)`, `log_correle=T-7842:retry sur payments`.

**Analyse** :

1. Le span `order` dure 1 720 ms et contient le span `pay` de 1 600 ms : l'essentiel du temps est passé dans l'appel de paiement, pas dans le code de `orders-api`.
2. L'erreur se situe dans `POST /authorize` et son retry ; le span `retry` (900 ms) suit un premier échec et porte le statut ERROR. Le span `INSERT payment` (300 ms) est un indice sur la base, mais la trace montre que le retry domine.
3. Loki : `{app="payments"} |= "T-7842"` ou filtre structuré sur `trace_id` ; Elasticsearch : `trace_id: "T-7842"` et `span_id: "retry"`. Les champs `trace_id`, `span_id`, `service`, `level`, `ts` doivent être indexés ou extractibles.
4. Un exemplaire relie un bucket d'histogramme à une trace ; il permet d'ouvrir directement une trace représentative d'un p95 élevé. Limite : tous les buckets ne portent pas d'exemplaire, et l'échantillonnage doit préserver les traces d'erreur.
5. Politique : 100 % des erreurs et des requêtes > 2 s, 5 % des succès ; conservation 14 jours pour les traces et 30 jours pour les logs d'erreur ; redaction des données sensibles ; vérification du taux de traces conservées.

## E.6 TP 6 — Alertes et astreinte

**Résultats** : `groupes=[('DiskWillFillIn4Hours', 'node', 1), ('HighLatency', 'search', 1), ('ServiceDown', 'api', 1)]`, `inhibees=4 actives=3`, notifications : `HighLatency/search`, `ServiceDown/api`, `DiskWillFillIn4Hours/node`. Burn rates : `5m=32.0 action=page`, `1h=21.0 action=page`, `6h=4.2 action=none`, `24h=2.1 action=none`.

**Analyse** :

1. Les trois instances de `HighErrorRate`/`api` sont regroupées par `(alertname, service)` ; comme `ServiceDown` est actif pour `api`, elles sont inhibées, ainsi que `HighLatency`/`api`. Seule la cause racine est notifiée.
2. Pour limiter l'inhibition aux alertes de même sévérité, utilisez des règles distinctes ou des matchers plus précis (`severity="page"`), et vérifiez avec `amtool config routes test`. Testez toujours qu'une panne indépendante n'est pas masquée.
3. Un `repeat_interval` de 4 h pour les pages et 24 h pour les tickets est un point de départ ; à ajuster selon la durée des incidents et la fatigue. Les tickets de capacité peuvent être groupés par équipe.
4. Runbook attendu : vérifier le taux d'erreur par service et par code, consulter les logs/traces, vérifier les déploiements récents, tester la dépendance suspecte, rollback si le déploiement est corrélé, escalader après 15 min sans progrès, communiquer.
5. Pour un SLO de 99,95 % sur 30 jours, le budget est de 0,05 % ; les seuils de burn rate doivent être recalibrés (par exemple page à 14,4× sur 1 h, ticket à 6× sur 6 h) et testés sur l'historique. Un seuil trop bas génère des faux positifs ; trop haut, il laisse le budget se consumer.

## E.7 Atelier 7 — SLO de parcours « ajout au panier »

**Exemple de fiche** : parcours « ajouter un produit au panier », propriétaire équipe produit checkout, source RUM + sonde synthétique navigateur + traces backend. SLI de succès : sessions où l'API `POST /cart/items` répond 2xx/3xx et la confirmation s'affiche / sessions commençant l'ajout. SLI de latence : sessions dont le p95 de bout en bout est < 2,5 s. SLO indicatif : 99,5 % de succès et 99 % de latence sous 2,5 s sur 30 jours glissants. Exclusions : maintenance planifiée annoncée, comptes de test. Politique : page si burn rate > 14,4× sur 1 h, ticket si > 6× sur 6 h, revue de capacité si la tendance de latence augmente.

**Points de correction** : le SLI doit inclure les échecs de chargement de page et les erreurs JavaScript, pas seulement le code HTTP de l'API. Les dépendances (CDN, catalogue, panier, base) ont des budgets indicatifs ; le calcul de disponibilité composée n'est qu'un ordre de grandeur. Le scénario de base en lecture seule doit être testé : le panier peut-il fonctionner en mode dégradé ? Les messages utilisateur et le SLO doivent refléter ce mode.

## E.8 Atelier 8 — Audit de cardinalité

**Résultats** : `series_totales=37684`, `http_requests_total` domine avec 36 000 séries (`user_id` = 2 000), `container_cpu_usage_seconds_total` = 1 600 séries, `http_request_duration_seconds_bucket` = 84 séries ; après suppression de `user_id`, 1 702 séries et réduction de 95,5 %.

**Réponse attendue** : déplacer `user_id` dans les logs/traces ou l'agréger (par exemple par cohorte ou type d'utilisateur) ; normaliser `route` ; réduire les buckets à ceux utiles aux SLO ; supprimer les métriques non consommées ; ajuster les scrape intervals. Vérifier les alertes, dashboards et jointures avant suppression, tester avec `promtool` et comparer `prometheus_tsdb_head_series` avant/après. Le tuning des ressources (CPU, RAM) ne doit venir qu'après ces réductions.

## E.9 Atelier 9 — Sécurité, gouvernance et coût

**Réponse attendue** : analyse de menaces priorisée (fuite de données de paiement dans les logs, accès trop large à Grafana, collecteur compromis) ; architecture avec OIDC, RBAC, mTLS, redaction à la source, séparation des logs d'audit, quotas par tenant ; rétention opérationnelle courte, audit longue et immuable, agrégats de capacité longs ; allocation des coûts par labels `team`, `service`, `env` et revue mensuelle. Cinq actions de réduction : supprimer `user_id` des métriques, échantillonner les traces hors erreurs, réduire la rétention des logs de debug, migrer les métriques anciennes vers un stockage froid, renégocier ou revoir l'architecture SaaS. Chaque action doit avoir un gain estimé, un risque et une vérification.

## E.10 Atelier 10 — Incident et maturité

**Corrigé indicatif** :

1. **Sévérité** : SEV1 si le paiement est bloqué pour une large part des clients avec impact financier direct ; sinon SEV2 (dégradation significative d'un service critique). Dans le scénario, l'absence de contournement et le parcours critique justifient au minimum SEV2 avec communication direction, et SEV1 si les indicateurs confirment un blocage large. Rôles : commandant d'incident, opérations, communication, scribe ; support client et direction informés.
2. **Causes contributives** : déploiement sans canary ni test de calcul de taxe ; alerte trop lente (seuil/fenêtre inadaptés) ; alertes dupliquées par pod et absence de groupement ; runbook de rollback obsolète et non testé ; déploiement le vendredi soir sans garde-fou ; communication réactive (support informé par un client) ; actions du postmortem précédent non suivies ; absence d'annotation de déploiement sur les dashboards.
3. **Six actions** : (a) canary + rollback automatique sur burn rate — équipe plateforme — 30 jours — 100 % des déploiements critiques ; (b) tests de calcul de taxe et sonde synthétique checkout — équipe checkout — 14 jours — sonde couvre 5 scénarios ; (c) alerte SLO multi-fenêtres et groupement Alertmanager — SRE — 14 jours — MTTD < 3 min, < 10 notifications par incident ; (d) mise à jour et test du runbook de rollback — équipe checkout — 7 jours — game day réussi ; (e) politique de changement le vendredi et budget d'erreur — management + SRE — 30 jours — aucune modification non urgente sans canary ; (f) suivi des actions de postmortem — SRE — immédiat — 100 % des actions avec propriétaire et échéance.
4. **Budget d'erreur** : si le budget est sain, le déploiement peut être autorisé avec canary et rollback ; s'il est épuisé ou si le burn rate est critique, les changements non urgents sont gelés. Pour les trois prochains déploiements : canary 5 % → 25 % → 100 %, analyse automatique des erreurs/latence entre les paliers, rollback automatique si le burn rate dépasse le seuil, pas de déploiement majeur le vendredi sans astreinte renforcée.
5. **Astreinte** : mesurer le nombre de pages par garde, le taux d'alertes actionnables, le MTTA et le nombre de doublons par incident. Game day : simuler une régression de taxe en préproduction, déclencher le runbook, mesurer MTTD/MTTR, vérifier la communication et le rollback, puis débriefer et mettre à jour les actions.

## E.11 Corrigé de l'examen — Partie 1 (QCM)

1. B — 99,9 % de 30 jours = 0,1 % × 43 200 min = 43,2 min.
2. B — vitesse de consommation du budget d'erreur.
3. C — counter.
4. A — `rate` renvoie un débit par seconde et gère les resets.
5. C — `user_id`.
6. B — éviter de compter deux fois les mêmes séries.
7. B — jobs batch de courte durée.
8. B — chaîne de spans qui détermine la durée totale.
9. B — un flux par trace explose l'index et le coût.
10. B — conservation des traces en erreur/lentes après observation complète.
11. A — regroupement des alertes similaires.
12. B — masquage des alertes cibles par une source plus grave.
13. B — taux d'échec ou latence du parcours dépassant le SLO.
14. A — LCP, INP, CLS.
15. B — détection externe indépendante du trafic réel.
16. B — au début du pipeline, avant les processeurs coûteux.
17. B — retarde la détection des pertes, consomme de la mémoire et masque une panne durable.
18. B — OIDC/SSO avec RBAC par équipe et environnement.
19. A — travail manuel répétitif sans valeur durable.
20. B — actions avec propriétaire, échéance et critère de vérification.

## E.12 Corrigé de l'examen — Partie 2

### Exercice 1

1. Budget = 20 000 000 × (1 − 0,999) = 20 000 requêtes. Taux observé = 4 000 / 20 000 000 = 0,0002 = 0,02 %. Budget consommé = 4 000 / 20 000 = 20 %. Reste = 16 000 requêtes (80 %).
2. Burn rate = 0,08 / 0,001 = 80. À ce rythme, le budget mensuel serait consommé en 30 jours / 80 = 0,375 jour ≈ 9 heures. Il faut alerter immédiatement (page) et agir.
3. Exemple pour 99,9 % sur 30 jours : page si burn rate > 14,4 sur 1 h et > 14,4 sur 5 min (environ 2 % du budget en 1 h) ; ticket si burn rate > 6 sur 6 h et sur 24 h (environ 5 % en 6 h). Les seuils exacts se calent sur l'historique et la politique ; les fenêtres courtes détectent les pannes aiguës, les longues les dérives lentes.
4. Actions : geler les changements non urgents ; ouvrir un incident et un postmortem ; prioriser les correctifs de fiabilité et revoir les alertes/SLO ; communiquer la décision et documenter les exceptions.
5. Exemple : SLI = proportion de requêtes `POST /payments` dont la durée < 800 ms ; SLO = 99 % sur 30 jours glissants ; source = proxy d'entrée/APM, avec mesure RUM en complément. Vérifier que les timeouts et erreurs sont comptés comme mauvais.

### Exercice 2

1. `sum by (service) (rate(http_requests_total{code=~"5.."}[5m])) / sum by (service) (rate(http_requests_total[5m]))`. Protéger contre la division par zéro si nécessaire (`and` sur le dénominateur > 0).
2. `histogram_quantile(0.95, sum by (le, service) (rate(http_request_duration_seconds_bucket[5m])))`.
3. `topk(10, count by (__name__) ({__name__=~".+"}))` ; en production, préférer `/api/v1/status/tsdb` ou `promtool tsdb analyze` pour éviter une requête coûteuse.
4. Recording rule et alerte :

```yaml
groups:
- name: api-slo
  rules:
  - record: job:http_error_ratio:rate5m
    expr: |
      sum by (job) (rate(http_requests_total{code=~"5.."}[5m]))
      /
      sum by (job) (rate(http_requests_total[5m]))
  - alert: APIHighErrorRate
    expr: job:http_error_ratio:rate5m{job="api"} > 0.02
    for: 2m
    labels:
      severity: page
      team: payments
    annotations:
      summary: "Taux d'erreur API supérieur à 2 %"
      description: "Ratio actuel {{ $value | humanizePercentage }} sur 5 min."
      runbook_url: "https://runbooks.example/api/high-error-rate"
```

5. Erreur : `avg` moyenne des ratios par série sans pondération par le trafic ; une instance à faible trafic pèse autant qu'une instance à fort trafic. Calculer d'abord `sum(rate(errors)) / sum(rate(total))`, éventuellement `by (service)`, puis agréger si nécessaire.

### Exercice 3

1. Séries actives = 800 × 150 + 20 000 = 140 000. Débit = 140 000 / 15 = 9 333 échantillons/s. Échantillons/jour = 140 000 × 5 760 = 806 400 000. Disque pour 60 jours = 806 400 000 × 60 × 1,7 × 1,25 ≈ 102,8 milliards d'octets ≈ 103 GB (décimal), soit environ 96 GiB. Prévoir au moins 150 GB avec marge opérationnelle et mesurer la compression réelle.
2. Actions : supprimer `user_id` des métriques (le déplacer dans logs/traces ou l'agréger) ; normaliser `route` (gabarit `/product/:id`) ; réduire les buckets de 25 à 8–12 adaptés aux SLO ; supprimer les métriques non consommées ; éventuellement augmenter le scrape interval des cibles peu critiques. Impact : la métrique dominante peut passer de plusieurs centaines de milliers de séries à quelques dizaines, avec baisse de la mémoire, du disque et de la latence de requête.
3. Exemple : Prometheus local pour la collecte + VictoriaMetrics ou Mimir pour la longue durée et le multi-tenant. Critères : simplicité d'exploitation, coût de stockage/compression, support PromQL et multi-tenant, HA, compétences de l'équipe. Surveiller Prometheus (séries, WAL, compaction, remote write), le stockage long terme (ingestion, requêtes, cache, espace), les collecteurs (mémoire, files, erreurs), Alertmanager et Grafana.
4. Rétention : métriques fines 15–30 jours, agrégats 6–12 mois ; logs applicatifs 7–30 jours, audit selon obligation ; traces 7–14 jours avec échantillonnage en queue. Garde-fous : limites de cardinalité et de débit par tenant, alertes de budget, rétention par palier, échantillonnage, suppression des données non consultées.

### Exercice 4

1. Voir E.10 : SEV1 si paiement largement bloqué avec impact financier majeur, sinon SEV2 ; rôles commandant d'incident, opérations, communication, scribe ; direction et support informés dès la confirmation d'un impact client significatif.
2. Causes : absence de canary et de test de taxe ; alerte trop lente ; 45 notifications pour 6 alertes (doublons par pod, pas de groupement) ; runbook de rollback obsolète ; changement le vendredi soir ; communication tardive et réactive ; actions du postmortem précédent non suivies ; absence d'annotation de déploiement.
3. Voir les six actions de E.10, avec propriétaire, échéance et indicateur.
4. Si le budget d'erreur est épuisé ou faible, appliquer la politique d'erreur : geler les changements non urgents, renforcer les tests et le canary. Pour les trois prochains déploiements : canary progressif, analyse automatique des SLO entre paliers, rollback automatique si le burn rate dépasse le seuil, éviter les déploiements majeurs le vendredi sans astreinte et plan de rollback testé.
5. Améliorations mesurables : réduire les pages par garde et le taux de doublons ; augmenter le taux d'alertes actionnables et réduire le MTTA. Game day : simuler une régression de taxe en préproduction, dérouler le runbook, mesurer MTTD/MTTR, vérifier la communication et le rollback, débriefer et mettre à jour les actions.
