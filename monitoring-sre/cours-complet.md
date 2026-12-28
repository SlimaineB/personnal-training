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

### Prérequis et vocabulaire

**Prérequis** : savoir lire un log ou une réponse HTTP, comprendre ce qu'est un pourcentage, une moyenne et un ratio. Les notions de files et de ressources sont rappelées au module 3.

| Terme | Définition | Exemple concret |
|---|---|---|
| **Monitoring** | Surveillance de questions connues à l'avance | « La sonde `/health` répond-elle ? » |
| **Observabilité** | Capacité à répondre à des questions non prévues avec des données riches | « Pourquoi seules les commandes mobiles sont lentes ? » |
| **SLI** (*Service Level Indicator*) | Mesure quantitative de l'expérience ou de la santé | Proportion de requêtes `POST /orders` réussies en < 500 ms |
| **SLO** (*Service Level Objective*) | Cible interne sur une fenêtre | 99,9 % de succès sur 30 jours glissants |
| **SLA** (*Service Level Agreement*) | Contrat externe avec pénalités | 99,5 % avec remise de 5 % si non atteint |
| **Budget d'erreur** | Part d'échec autorisée par le SLO (`1 - SLO`) | 0,1 % des requêtes, ou 43,2 min par mois |
| **Burn rate** | Vitesse de consommation du budget par rapport au rythme normal | Burn 10 = budget mensuel consommé en 3 jours |
| **Fenêtre glissante / calendaire** | Mesure sur les N derniers jours / mois civil | Glissante lisse les incidents ; calendaire remet le budget à zéro |
| **Golden signals** | Latence, trafic, erreurs, saturation | Vue synthétique d'un service |
| **USE** | Utilisation, saturation, erreurs d'une ressource | CPU, mémoire, disque, pool de connexions |
| **RED** | Rate, errors, duration d'une requête ou API | Débit, erreurs, durée d'un endpoint |
| **MTTD / MTTA / MTTR** | Détection / acquittement / rétablissement moyens | MTTD court = monitoring utile ; MTTR court = capacité de rétablissement |
| **Toil** | Travail manuel, répétitif, sans valeur durable | Redémarrer à la main un pod chaque matin |
| **Alerte symptôme / cause** | Impact utilisateur / ressource qui explique l'impact | Page sur taux d'échec ; ticket sur disque à 80 % |

Le reste de cette section applique ces termes ; gardez le tableau à portée de main quand un ratio vous paraît abstrait.

Le **monitoring** répond à des questions connues à l'avance : le service répond-il, le disque est-il plein, le certificat expire-t-il bientôt ? L'**observabilité** est la capacité à répondre à des questions non prévues à partir de données suffisamment riches (métriques, logs, traces, profils, événements). Les deux sont nécessaires : on surveille les signaux critiques et on explore les données pour comprendre l'inconnu. Un tableau de bord ne rend pas un système observable s'il ne contient que des moyennes agrégées et que les logs utiles sont absents au moment de l'incident.

Un **SLI** (*Service Level Indicator*) est une mesure quantitative de l'expérience ou de la santé d'un service : proportion de requêtes réussies, latence au p99, fraîcheur d'une donnée, taux de tickets traités correctement. Un **SLO** (*Service Level Objective*) est la cible interne que l'équipe s'engage à tenir sur une fenêtre (par exemple 99,9 % de disponibilité sur 30 jours glissants). Un **SLA** (*Service Level Agreement*) est un contrat externe avec des conséquences commerciales ; il doit être moins strict que le SLO interne pour laisser une marge de manœuvre. Le **budget d'erreur** est le complément du SLO : à 99,9 %, on peut échouer 0,1 % du temps. Il transforme la fiabilité en une ressource que l'on dépense, que l'on surveille et que l'on arbitre face à la vitesse de livraison.

Les signaux se choisissent selon la question : les **golden signals** (latence, trafic, erreurs, saturation) décrivent un service ; la méthode **USE** (utilisation, saturation, erreurs) décrit une ressource ; la méthode **RED** (rate, errors, duration) décrit une requête ou une API. Le piège fréquent est d'alerter sur la cause (CPU à 90 %) sans savoir si l'utilisateur souffre, ou d'alerter sur un symptôme sans avoir les signaux de la ressource pour diagnostiquer. L'exploitation enchaîne **détecter**, **diagnostiquer**, **rétablir** et **apprendre**. Le monitoring raccourcit la détection, les logs, traces et corrélations le diagnostic, les runbooks le rétablissement, les postmortems suivis la récidive. Ajouter des dashboards n'améliore donc pas le MTTR si personne ne sait quelle décision prendre.

```text
  ┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
  │  Détecter    │──►│  Diagnostiquer│──►│  Rétablir    │──►│  Apprendre   │
  │ (alertes SLO)│   │ (métriques,  │   │ (runbook,    │   │ (postmortem, │
  │              │   │  logs, traces│   │  rollback)   │   │  tests)      │
  └──────────────┘   └──────────────┘   └──────────────┘   └──────┬───────┘
        ▲                                                          │
        └────────────── amélioration du système et des alertes ─────┘
```

Chaque maillon a sa propre métrique : MTTD pour la détection, temps de diagnostic pour l'investigation, MTTR pour le rétablissement, taux de récidive et actions closes pour l'apprentissage.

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

La cible dépend de l'unité et de la fenêtre : 99,9 % sur 30 jours (720 heures) autorise 43,2 minutes d'indisponibilité, contre 129,6 minutes sur 90 jours ; sur 10 millions de requêtes mensuelles, cela autorise 10 000 échecs. Une panne brève à fort trafic pèse sur le budget « requêtes », une panne nocturne à faible trafic sur le budget « temps » : choisissez l'unité qui reflète l'expérience réelle. De même, le MTTD mesure le délai entre début d'impact et détection, tandis que le temps de rétablissement court jusqu'à la fin de l'impact : sur un incident de 45 minutes détecté en 12 minutes et corrigé à 40 minutes, le MTTD vaut 12 minutes et l'impact total 45 minutes.

### 1.1.1 Du temps mesuré au parcours perçu

Un SLI mesuré côté serveur ignore les utilisateurs bloqués avant l'application (DNS, certificat, équilibreur) ou ceux qui reçoivent une réponse incomplète. Les compensations brouillent la mesure : un client qui réessaie transforme deux échecs en succès perçu, un cache CDN qui sert une donnée vieille de dix minutes renvoie 200 alors que la base est en panne. Le SLI doit préciser le code, la **fraîcheur** et le contenu attendus. On croise donc un SLI temporel (part du temps où le service est sain) et un SLI événementiel (part de requêtes ou parcours réussis), le second reflétant mieux l'impact par utilisateur.

## 1.2 SLI, SLO, SLA : écrire des objectifs utiles

Un bon SLI est **défini précisément** : quel événement est « bon », sur quel ensemble d'événements, sur quelle fenêtre, avec quelle source de données. Par exemple : « proportion de requêtes HTTP `POST /orders` répondant en moins de 500 ms avec un code 2xx ou 3xx, mesurée par le proxy d'entrée sur 5 minutes ». Ce n'est pas « le service est disponible ». L'ensemble des requêtes doit inclure les échecs de connexion, les timeouts et les erreurs applicatives ; exclure les requêtes des sondes synthétiques fausse la mesure si elles masquent une panne réelle.

Un **SLO** doit être atteignable et significatif. On commence par observer la fiabilité actuelle, on identifie les attentes métier et des utilisateurs, puis on fixe une cible légèrement ambitieuse mais pas fictive. Un SLO de 99,999 % pour un service sans redondance, sans astreinte et sans sauvegarde testée crée une dette de crédibilité. À l'inverse, un SLO de 95 % peut être trop laxiste pour un service critique. Le SLO doit aussi préciser la **fenêtre** : glissante sur 30 jours, calendaire, ou par semaine ; une fenêtre calendaire réinitialise le budget brutalement, une fenêtre glissante lisse les incidents.

Un **SLA** est un contrat externe : il définit les engagements, les exclusions, les mesures et les pénalités. Il ne doit jamais être plus ambitieux que le SLO interne, car l'équipe a besoin d'une marge pour absorber les incidents et les imprévus. Un SLA sans mesure partagée ni historique fiable est un risque juridique et opérationnel.

> **Piège — le SLO qui ment**
> Un SLO calculé sur les seules requêtes reçues par l'application ignore les utilisateurs qui n'arrivent jamais à se connecter (DNS, TLS, load balancer, réseau). Un SLO qui exclut les timeouts, les erreurs 5xx ou les réponses lentes transforme le tableau de bord en illusion. Mesurez au point où l'utilisateur rencontre le service, ou combinez plusieurs points de mesure.

### 1.2.1 Dérouler un SLI jusqu'à la formule

Un SLI se rédige comme une formule : **événement bon**, **population**, **source**, **fenêtre**. Exemple : « parmi les `POST /orders` reçues par le proxy (population), celles qui répondent en 2xx/3xx en moins de 800 ms (événement bon), sur 28 jours glissants, hors sondes de santé et trafic de test ». On calcule `SLI = bons_événements / événements_valides` sur des compteurs ou histogrammes, jamais sur une moyenne de moyennes. Exclure les timeouts du dénominateur est une erreur : une requête sans réponse est un échec. Définissez l'unité logique (une commande avec deux tentatives compte une fois) pour que les retries ne masquent pas la dégradation. Pour fixer la cible, mesurez la fiabilité sur 30 à 90 jours, puis retenez une valeur légèrement plus exigeante mais atteignable avec l'architecture et l'astreinte actuelles.

## 1.3 Budget d'erreur et politique d'erreur

Le budget d'erreur se calcule simplement : pour un SLO de 99,9 % sur une fenêtre donnée, 0,1 % des événements (ou du temps) peut échouer. Si un service traite 10 millions de requêtes par mois, le budget est de 10 000 requêtes échouées. Si le SLO porte sur le temps, 30 jours représentent 43 200 minutes, et 0,1 % correspond à 43,2 minutes d'indisponibilité. Le budget doit être suivi par service et par SLI ; un service peut avoir consommé tout son budget de latence sans avoir perdu en disponibilité.

Le **burn rate** mesure la vitesse de consommation du budget : un burn rate de 1 consomme exactement le budget sur la fenêtre du SLO ; un burn rate de 10 le consomme en un dixième de la fenêtre. Les alertes multi-fenêtres (par exemple 2 % du budget en 1 heure et 5 % en 6 heures) détectent à la fois les pannes aiguës et les dégradations lentes, avec moins de bruit qu'un seuil fixe. Pour un SLO de 99,9 % sur 30 jours, un burn rate de 14,4 sur 1 heure consomme un peu plus de 2 % du budget mensuel ; les multiplicateurs dépendent de la fenêtre et du niveau de confiance choisi.

La **politique d'erreur** est ce qui rend le budget utile : quand le budget est épuisé ou qu'un burn rate critique est atteint, on ralentit les changements non urgents, on priorise la fiabilité, on revoit les alertes et on planifie un postmortem. Cette politique doit être écrite, approuvée par la direction et connue des équipes ; sinon le budget reste un chiffre décoratif. Elle doit aussi prévoir des exceptions (incident de sécurité, obligation légale, correction critique) et la manière de les documenter.

### 1.3.1 Relier burn rate, fenêtre et nombre d'erreurs

Le burn rate se convertit en échecs : pour 10 millions de requêtes mensuelles à 99,9 %, le budget est de 10 000 échecs sur 720 heures, soit 13,9 par heure à burn rate 1. Un burn rate de 14,4 pendant 1 heure produit ~200 échecs (2 % du budget) ; un burn rate de 6 pendant 6 heures en produit 500 (5 %). Le seuil se déduit du budget accepté : `burn_rate = part_du_budget × (fenêtre_SLO / fenêtre_alerte)`. On combine deux fenêtres par ET (5 min et 1 h) pour ignorer les pics isolés sans retarder une vraie panne. Affichez le nombre d'échecs et le volume près du ratio : deux erreurs sur dix requêtes donnent un ratio énorme mais non significatif sur un trafic faible. La politique d'erreur associe enfin des actions aux paliers de budget restant (gel des changements non critiques, puis gel hors fiabilité et sécurité), avec exceptions documentées et recalcul après incident.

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

### 1.4.1 Symptôme, cause et capacité : qui réveille qui

Un **signal de symptôme** (latence, erreurs, échec de parcours, budget) décrit l'impact et justifie une page. Un **signal de cause** (CPU, mémoire, pool, disque, dépendance) explique le pourquoi et ne réveille que s'il annonce une panne imminente et actionnable. Un **signal de capacité** (tendance, temps avant saturation, quota) se traite en ticket. Dans une file, profondeur et temps d'attente augmentent avant le p99 : ce sont des signaux avancés ; erreurs et p99 sont retardés et confirment l'impact. Une chute de 30 % des commandes par rapport à la même heure la semaine précédente révèle enfin un paiement cassé alors que les codes HTTP restent verts. Le diagnostic remonte cette chaîne sans quitter le tableau de bord : quel signal a dérivé d'abord, quelle ressource s'est saturée, quel changement coïncide.

## 1.5 TP 1 — Définir SLI, SLO et politique d'erreur

**Objectif** : calculer des SLI, un budget d'erreur et un burn rate sur des données de production synthétiques, puis proposer une politique d'erreur.

Le script suivant simule 30 jours de requêtes par minute (43 200 points), avec un trafic variable, un taux d'erreur de base, un incident de 3 heures au jour 12 et quelques ralentissements. Il calcule la disponibilité, la latence sous 500 ms, le budget d'erreur et le burn rate sur les dernières 6 heures.

Lecture : le budget est calculé sur le volume (`total × 0,001`), et le burn rate de la fenêtre est rapporté à la fenêtre de 30 jours : `burn = 0,73` signifie un rythme inférieur au rythme d'épuisement, pas un pourcentage du budget. `consomme_budget_6h` fait la conversion en fraction du budget mensuel.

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

**Lecture pas à pas du script** :

- La boucle génère un point par minute pendant 30 jours (`MINUTES = 43 200`). `requests` varie aléatoirement de ±80 puis est multiplié par 1,4 entre 8 h et 19 h pour simuler la pointe.
- `failure_rate` et `slow_rate` décrivent deux échecs distincts : erreur technique et lenteur. Le jour 12 entre 10 h et 12 h, un incident porte les erreurs à 4 % et les lenteurs à 25 % ; un ralentissement plus doux existe jour 20.
- `total`, `failed` et `slow` agrègent les trois colonnes. `availability = (total - failed) / total` mesure le SLI de disponibilité sur tout le mois ; `latency_ok = (total - slow) / total` mesure le SLI de latence.
- `budget_requests = total * 0,001` est le nombre d'échecs autorisés par le SLO 99,9 % sur le volume réel ; `remaining_budget` compare ce budget à ce qui a été consommé.
- `window = minutes[-360:]` prend les 6 dernières heures ; `burn = taux_échec_fenêtre / 0,001` rapporte ce taux au taux autorisé. Ici `0,73` signifie « moins vite que le budget », ce n'est pas un pourcentage.
- La décision gèle les changements si le budget restant est sous 5 % ou si le burn atteint 6 ; c'est un exemple de politique, pas une règle universelle.
- **Pièges d'interprétation** : `slow` et `failed` sont simulés séparément et peuvent conceptuellement se recouvrir ; `latency_ok` traite une requête en échec comme « non lente », ce qui ne serait pas acceptable dans un vrai SLI où une erreur est aussi un échec. Le calcul `good` n'est pas utilisé, ce qui rappelle qu'il faut définir la conjonction des critères avant de coder.
- **Lien diagnostic** : un mois peut afficher 99,91 % de disponibilité (SLO tenu) tout en ayant brûlé 88,5 % du budget à cause d'un incident localisé ; un tableau de bord mensuel ne doit pas masquer une alerte temps réel sur les 6 dernières heures.

Exécutez le script, puis répondez par écrit :

1. Quels SLI sont réellement mesurés ici, et quels SLI manquent pour couvrir le parcours utilisateur ?
2. Le SLO de disponibilité est-il tenu sur 30 jours ? Sur les 6 dernières heures ?
3. Le burn rate justifie-t-il un gel des changements ? Quelle politique d'erreur proposez-vous ?
4. Quelles données faudrait-il collecter pour distinguer une erreur applicative d'un timeout réseau ou d'une panne de base ?

**Ce que l'exercice cherche à démontrer** : la question 1 sépare ce que le script mesure (disponibilité et latence agrégées) de ce qu'il ignore (parcours réel, DNS/TLS, qualité métier) ; la question 2 montre qu'un SLO peut être tenu sur 30 jours tout en étant presque épuisé ; la question 3 relie le budget à une décision concrète et distingue moyenne mensuelle et alerte temps réel ; la question 4 exige de choisir des signaux de diagnostic (codes, phases de requête, erreurs de base) plutôt que de regarder un seul ratio.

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

### Prérequis et vocabulaire

**Prérequis** : module 1, savoir lire une expression mathématique simple (ratio, somme) et un format clé-valeur. Aucune expérience de PromQL n'est nécessaire.

| Terme | Définition | Point d'attention |
|---|---|---|
| **Série temporelle** | Nom de métrique + labels + suite de couples (temps, valeur) | Chaque combinaison de labels est une série distincte |
| **Échantillon** | Une valeur à un instant donné | Un échantillon manquant crée un trou, pas un zéro |
| **Label** | Dimension d'indexation (`service`, `status`, `route`) | Doit être borné et stable ; jamais d'identifiant unique |
| **Cardinalité** | Nombre de séries actives | Produit des valeurs possibles des labels ; moteur du coût |
| **Counter** | Compteur qui ne fait qu'augmenter, remis à zéro au redémarrage | Se lit avec `rate()` / `increase()`, pas avec `delta()` |
| **Gauge** | Valeur instantanée qui monte et descend | Se lit directement ou avec `delta()` / `*_over_time` |
| **Histogram** | Compteurs cumulatifs par borne `le` + `_sum` + `_count` | Quantiles approximatifs, coût d'une série par bucket |
| **Summary** | Quantiles calculés par le client | Quantiles non agrégeables entre instances |
| **Vecteur instantané / de plage** | Valeur à `t` / série d'échantillons sur `[5m]` | `rate()` exige un vecteur de plage |
| **Lookback** | Fenêtre pendant laquelle Prometheus réutilise le dernier échantillon (5 min par défaut) | Explique les valeurs « encore présentes » après arrêt |
| **Staleness** | Marqueur indiquant qu'une série a disparu | Évite de prolonger indéfiniment une série arrêtée |
| **Recording rule** | Requête pré-calculée et stockée comme nouvelle métrique | Ajoute latence et cardinalité |
| **Alerting rule** | Expression PromQL + durée `for` + labels/annotations | `for` filtre les pics ; sans runbook, alerte inactionnable |
| **Agrégation `by` / `without`** | Regroupe ou conserve/retire des labels | À faire avant les jointures pour maîtriser les labels |
| **`on` / `ignoring`** | Clés utilisées pour apparier deux vecteurs | Un label divergent peut donner un résultat vide |

**Choisir le type de métrique** :

```text
La valeur peut-elle seulement augmenter (et repartir de zéro au redémarrage) ?
  ├─ oui → Counter  → rate() / increase() pour le débit ou le total
  └─ non → Gauge    → valeur, delta(), min/max_over_time()
Cas particulier : je veux une distribution (latence, taille)
  ├─ besoin d'agréger entre instances → Histogram + histogram_quantile()
  └─ quantiles par instance seulement → Summary (non agrégeable)
```

Une **série temporelle** Prometheus est identifiée par un nom de métrique et un ensemble de labels : `http_requests_total{service="api",method="GET",code="200"}`. Chaque échantillon associe un horodatage et une valeur flottante. Les labels servent à filtrer et à agréger ; ils ne doivent pas contenir de valeurs à forte cardinalité (identifiant utilisateur, trace, URL brute), car chaque combinaison crée une série distincte en mémoire et sur disque. La **cardinalité** est le nombre de séries actives ; c'est le principal facteur de coût et de fragilité d'une plateforme Prometheus.

Les types de métriques expriment des choses différentes. Un **counter** ne fait qu'augmenter (ou être réinitialisé au redémarrage) : on l'utilise pour compter des requêtes, des erreurs, des octets, et on calcule un débit avec `rate()` ou `increase()`. Un **gauge** peut monter et descendre : température, mémoire utilisée, nombre de connexions, taille d'une file. Un **histogram** compte les observations dans des buckets cumulatifs (`le`), ce qui permet de calculer des quantiles agrégés côté serveur avec `histogram_quantile()` ; il consomme une série par bucket et par jeu de labels. Un **summary** calcule des quantiles côté client, ce qui coûte moins de séries mais ne permet pas d'agréger des quantiles entre instances. Le choix entre histogram et summary est donc un compromis entre agrégation, précision et coût.

PromQL est un langage d'**interrogation** et non un langage de programmation généraliste. Une requête sélectionne des séries, applique des transformations temporelles (`rate`, `increase`, `avg_over_time`) et des opérations vectorielles (filtres, agrégations, jointures). Le résultat peut être instantané (une valeur par série à l'instant présent) ou une plage (`[5m]`) utilisée par les fonctions. Comprendre la différence entre une valeur instantanée et un vecteur de plage évite la plupart des erreurs de débutant, notamment `rate(metric)` sans intervalle.

Derrière PromQL, le serveur stocke les échantillons dans un **head block** en mémoire alimenté par le **WAL**, puis les scelle en blocs immuables de 2 heures compactés et éventuellement supprimés par la rétention. Une requête instantanée ne lit pas seulement l'échantillon exact à l'instant `t` : Prometheus cherche la dernière valeur dans une fenêtre de **lookback** de 5 minutes par défaut, ce qui explique qu'une série arrêtée continue de répondre quelques minutes avant de devenir « stale ». Un échantillon manquant crée un trou ; une cible qui disparaît émet un marqueur de staleness après le dernier scrape. Comprendre ce cycle aide à interpréter les fins de série, les trous après redémarrage et la latence entre ingestion et disponibilité en requête.

## 2.1 Types de métriques et bonnes pratiques d'exposition

| Type | Usage | Exemple | Piège |
|---|---|---|---|
| **Counter** | Événements cumulatifs monotones | `http_requests_total`, `bytes_sent_total` | Ne jamais utiliser `delta()` pour un débit ; `rate()` gère les réinitialisations |
| **Gauge** | Valeur instantanée | `node_memory_MemAvailable_bytes`, `queue_size` | Ne pas mettre d'horodatage dans un label ; éviter les valeurs dérivées redondantes |
| **Histogram** | Distribution d'observations | `http_request_duration_seconds_bucket` | Choisir des buckets adaptés ; trop de buckets = cardinalité ; `le` doit être croissant |
| **Summary** | Quantiles côté client | `request_duration_seconds{quantile="0.95"}` | Les quantiles ne s'additionnent pas entre instances |

Les conventions de nommage et d'unités comptent : suffixe `_total` pour les counters, `_seconds` pour les durées, `_bytes` pour les tailles, pas d'unité cachée dans le nom sans le préciser. Une métrique doit être **instrumentée au plus près de la source** : le serveur HTTP mesure ses propres requêtes, l'exportateur mesure la ressource, le collecteur ne fabrique pas une métrique métier qu'il ne peut pas connaître. Les labels doivent être stables et de faible cardinalité : `service`, `method`, `code`, `instance`, `region`, `route` normalisée. Un code HTTP `200` est utile ; un `user_id` ou un `url` complet ne l'est pas dans une métrique.

L'exposition Prometheus se fait en texte ou en protobuf sur un endpoint `/metrics`. Le format texte contient des lignes `# HELP`, `# TYPE` et des échantillons `nom{labels} valeur`. Les histogrammes exposent des buckets cumulatifs `le="..."`, un `_count` et un `_sum`. Il faut vérifier que les labels sont échappés correctement, que les valeurs ne sont pas `NaN` par accident et que l'endpoint ne dépend pas d'une base de données lente : un exportateur qui met 30 secondes à répondre fait échouer le scrape et crée des trous dans les séries.

Un histogramme stocke des **buckets cumulatifs** : `le="0.5"` compte toutes les observations `≤ 0,5 s`, pas seulement celles de la classe. `_count` donne le total et `_sum` la somme, ce qui permet de calculer une moyenne, mais les quantiles restent approximatifs. `histogram_quantile` localise la classe contenant le rang demandé puis interpole linéairement entre la borne basse et la borne haute ; si 950 observations sont sous 1 s et 980 sous 2 s, le p95 (rang 950) tombe exactement au bord du bucket et sa valeur dépend fortement du découpage. Choisissez donc des bornes autour des seuils du SLO (par exemple 100 ms, 250 ms, 500 ms, 1 s, 2 s, 5 s) plutôt que les buckets par défaut. Chaque bucket étant une série, un histogramme à 14 buckets multiplie par 14 la cardinalité de chaque combinaison de labels ; les buckets natifs, qui n'émettent pas une série par borne, réduisent ce coût mais nécessitent un serveur et des clients compatibles.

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

**Lecture pas à pas des sélecteurs** :

- Une requête sans sélecteur de plage comme `http_requests_total` renvoie **une valeur par série** au dernier instant (vecteur instantané), pas une courbe. Pour dessiner une courbe, l'interface applique un pas de temps et évalue la même expression à chaque point.
- `{service="api",code=~"5..",method!="OPTIONS"}` : `=` est exact, `=~` est une regex **ancrée implicitement** (équivalent de `^5..$`), `!=` exclut. Les regex coûteuses ou mal ancrées augmentent le coût de sélection.
- `[5m]` ne renvoie jamais une valeur unique utilisable telle quelle dans un graphe : c'est une matrice d'échantillons destinée à une fonction. Taper `metric[5m]` dans la barre PromQL affiche une erreur ou une liste d'échantillons, ce qui est normal.
- `rate(http_requests_total{service="api"}[5m])` transforme chaque counter en débit moyen par seconde sur 5 min, par série restante. Si `rate` renvoie un trou, cherchez un scrape de 60 s avec une fenêtre `[1m]` (moins de deux points).
- `sum by (service, code) (...)` agrège les débits par service et code ; le résultat est un débit (requêtes/s), pas un nombre de requêtes dans les 5 minutes. Pour un volume, utilisez `increase(...)`.
- **Pièges** : `rate()` sur un gauge n'a pas de sens ; additionner des débits de services qui ne reçoivent pas le même trafic est utile, mais comparer un ratio de ratios ne l'est pas ; `rate` extrapole aux bords, donc une fenêtre trop courte peut produire des zéros ou des pics.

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

**Lecture pas à pas du ratio et des cas limites** :

- `sum(rate(http_requests_total{code=~"5.."}[5m]))` somme d'abord les débits d'erreur de toutes les séries ; `sum(rate(http_requests_total[5m]))` fait de même pour tout le trafic. La division porte sur deux scalaires obtenus après agrégation : elle est **pondérée par le trafic**, contrairement à une moyenne de ratios par instance.
- **Exemple chiffré** : instance A fait 100 req/s dont 1 % d'erreurs, instance B 1 req/s dont 50 % d'erreurs. Le ratio global vaut `(1 + 0,5) / (100 + 1) ≈ 1,49 %`. La moyenne naïve des ratios donnerait `25,5 %`, très loin de l'expérience utilisateur.
- `topk(5, sum by (service) (...))` calcule d'abord un vecteur par service, puis garde les cinq plus grandes valeurs. `topk` ne trie pas les séries dans le temps et peut changer d'ensemble à chaque évaluation : utile pour explorer, dangereux pour une alerte ou un enregistrement stable.
- `absent(up{job="api"} == 1)` renvoie une valeur seulement si **aucune** série `up{job="api"}` n'est égale à 1. C'est une alerte de disparition de cible, à utiliser avec une durée `for` pour ne pas alerter sur un instant de scrape manqué.
- **Pièges** : `up == 1` vaut booléen après comparaison ; sans `== 1`, `up{job="api"}` renvoie aussi la valeur 0 d'une cible down, ce qui n'est pas une absence. Pour une absence relative à un trafic, préférez un ratio qui déclenche quand le dénominateur chute, ou une métrique de requêtes attendues.

Les jointures (`on`, `ignoring`, `group_left`, `group_right`) servent à enrichir ou comparer des séries. Elles sont puissantes mais fragiles : si les labels ne correspondent pas exactement, le résultat est vide. Préférez des labels cohérents et testez avec `promtool` ou l'API Prometheus. Pour les histogrammes, `histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))` calcule un p95 approximatif. Les buckets doivent couvrir la plage utile ; un p95 calculé sur des buckets grossiers est une estimation, pas une mesure exacte.

Comprendre **comment Prometheus évalue une requête** évite trois erreurs classiques. Pour un compteur, `rate()` exige au moins deux échantillons dans la fenêtre, extrapole aux bornes de la fenêtre et gère les remises à zéro ; avec un scrape de 60 s, une fenêtre `[1m]` ne contient souvent qu'un seul point et renvoie un trou. Pour un ratio, agrégez numérateur et dénominateur séparément (`sum(rate(...5xx)) / sum(rate(...))`) plutôt que de moyenner des ratios calculés par instance, car une instance à fort trafic doit peser davantage. Enfin, les opérations entre vecteurs utilisent par défaut **tous les labels** : `a / b` sans `on` ni `ignoring` échoue en « many-to-many » ou ne renvoie rien si un label diffère (par exemple `instance`). Les agrégations `by`/`without` réduisent les labels avant l'opération ; `offset` décale la fenêtre pour comparer à la veille, et les sous-requêtes `[1h:5m]` calculent une expression temporelle sur une plage. Réservez ces formes à des cas justifiés : elles augmentent le coût de requête et compliquent la lecture.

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

**Lecture pas à pas de la règle** :

- `groups` contient un groupe nommé `api-slo`, évalué à intervalle fixe. La **recording rule** `job:http_error_ratio:rate5m` calcule un ratio par `job` : chaque branche agrège d'abord séparément numérateur et dénominateur, puis le `group` produit une série nommée `job:http_error_ratio:rate5m{job="..."}`. La convention de nommage `niveau:nom:fenêtre` n'est pas obligatoire mais facilite la lecture.
- L'**alerting rule** réutilise cette série : `job:http_error_ratio:rate5m{job="api"} > 0.02` compare chaque valeur au seuil de 2 %. Sans `for`, elle entrerait en `firing` au premier échantillon au-dessus du seuil ; `for: 2m` exige que la condition reste vraie à chaque évaluation du groupe pendant 2 minutes.
- `labels` porte des informations de routage (`severity: page`, `team: payments`) ; `annotations` porte du texte pour l'humain. `{{ $value | humanizePercentage }}` est un template d'annotation évalué au moment de la notification : il produit par exemple `3.2 %`.
- **Pièges** : le seuil 2 % est très au-dessus du SLO 99,9 % (qui autorise 0,1 %) ; une règle page sur 2 % peut laisser consumer tout le budget avant de réveiller quelqu'un. Vérifiez aussi `has()`/les labels disponibles dans `$labels` : un label absent produit une annotation vide. Une recording rule et une alerte du même groupe partagent le même cycle d'évaluation, mais l'alerte peut voir la valeur enregistrée du cycle courant ou précédent selon l'ordre et la version ; en cas de doute, calculez l'expression directement dans l'alerte ou séparez les groupes.

`promtool check rules` vérifie la syntaxe, et `promtool test rules` permet d'écrire des tests avec des séries d'entrée et des résultats attendus. Toute règle d'alerte ou d'enregistrement critique devrait passer par ces tests en CI. Les règles qui dépendent d'une source de métriques non instrumentée doivent être revues régulièrement : une alerte qui ne se déclenche jamais peut être cassée, pas seulement calme.

Une alerte traverse un cycle de vie : l'expression devient vraie, l'alerte passe en `pending`, puis en `firing` si la condition reste vraie pendant `for`, et enfin en `resolved` quand l'expression redevient fausse (ou `inactive` si elle n'a jamais été firing). L'évaluation se fait à l'intervalle du groupe de règles, avec les données déjà ingérées, d'où un délai cumulé entre l'événement réel et la notification : scrape (15 s par exemple) + évaluation (30 s) + `for` (2 min) + `group_wait` Alertmanager (30 s) donnent un pire cas de l'ordre de 3 à 4 minutes. Un `for` trop court produit des allers-retours sur une métrique bruitée ; trop long, il retarde une panne franche. `keep_firing_for`, lorsqu'il est disponible, maintient l'état firing quelques minutes après la disparition de la condition pour éviter que l'alerte se referme et se rouvre pendant un incident instable. Enfin, la règle ne doit pas joindre Alertmanager par magie : vérifiez `alert_relabel_configs`, les labels de sévérité et de service, et le routage ; une alerte firing sans route ou avec un mauvais label est invisible.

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

**Lecture pas à pas du calcul** :

- `buckets` est un dictionnaire ordonné de bornes `le` vers le **compteur cumulatif** d'observations `≤ le`. `+Inf` doit valoir le total, ici 1 000.
- Pour un quantile `q`, le rang visé est `q × total`. Pour `q=0,95`, le rang est 950 : on cherche le premier bucket dont le compteur cumulatif atteint 950. Ici `2.0 s` a 980 observations cumulées, le bucket précédent `1.0 s` en avait 900 : les 950 observations se situent dans l'intervalle `]1,0 ; 2,0]`.
- L'interpolation linéaire est `1,0 + (2,0 - 1,0) × (950 - 900) / (980 - 900) = 1,625 s`. Pour le p50, rang 500, l'intervalle est `]0,25 ; 0,5]` avec 300 observations : `0,25 + 0,25 × 200/300 ≈ 0,417 s`.
- `error_ratio = (240 + 80) / 10 000 = 0,032`. Le budget autorisé sur 1 h pour un SLO 99,9 % est `0,001` ; `burn = 0,032 / 0,001 = 32`. La part du budget mensuel consommée en 1 h au rythme courant est `32 × 1 / 720 ≈ 4,44 %`.
- **Limites** : l'interpolation suppose une répartition uniforme dans chaque bucket ; c'est faux pour une latence multimodale. Si le p95 tombe dans `+Inf`, le code retourne la dernière borne finie, signe qu'il faut ajouter des buckets couvrant la queue. **Piège** : un `summary` calcule ce quantile par instance ; faire la moyenne de p95 par instance ne donne pas le p95 global et ne se corrige pas par une simple somme.

**Travail demandé** :

1. Écrire les requêtes PromQL correspondantes : p95 par service, taux d'erreur 5xx par service, taux d'erreur global, top 3 des services par latence, burn rate sur 1 h et sur 6 h.
2. Modifier les buckets pour que le p95 se situe dans un bucket plus fin (par exemple 1,5 s) et comparer le résultat.
3. Écrire une recording rule pour le ratio d'erreur par service et une alerte sur un burn rate élevé, avec `for`, `severity`, `team` et annotations.
4. Expliquer pourquoi `histogram_quantile` ne peut pas produire un résultat exact si les buckets sont trop larges, et pourquoi un summary ne permet pas d'agréger les p95 de plusieurs instances.

**Ce que chaque question cherche à démontrer** : la question 1 vérifie que vous savez choisir le type de requête (`histogram_quantile` + `sum by (le)` pour le p95 par service, ratio de débits pour les erreurs) et distinguer « par service » de « global ». La question 2 montre que la précision d'un quantile dépend du découpage des buckets et pas seulement de la formule. La question 3 exige une règle testable (`for`, `severity`, `team`, annotation avec runbook) et un seuil cohérent avec le budget d'erreur, pas un `> 0` arbitraire. La question 4 relie le choix histogram/summary à l'agrégation entre instances et à la cardinalité.

**Pistes de lecture pour les requêtes demandées** : pour le p95 par service, agrégez les buckets `sum by (service, le) (rate(...[5m]))` puis appliquez `histogram_quantile(0.95, ...)` ; pour le top 3 de latence, calculez le p95 par service avant `topk(3, ...)` ; pour le burn rate sur 6 h, divisez le ratio d'erreur sur 6 h par `(1 - SLO)`. Vérifiez toujours que le label de service existe des deux côtés d'une jointure et que `sum by (le)` conserve `le`.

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

> **En production — hedge fund** : un incident de marché ne tolère pas un tableau de bord qui met 30 secondes à répondre ni une alerte qui arrive après la séance. Exigez du pilote des mesures de latence de requête à votre cardinalité, un test de bascule vers l'outil de secours, et une estimation explicite du coût d'une minute d'indisponibilité avant de choisir une plateforme managée ou auto-hébergée.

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

La corrélation se prépare comme un schéma d'identifiants : le serveur génère ou reçoit un `trace_id` à l'entrée, le propage dans chaque appel (en-tête `traceparent`), crée un `span_id` par opération, et journalise ces deux valeurs dans les logs structurés. Les métriques d'histogramme peuvent porter un **exemplaire** contenant un `trace_id` et un `span_id` échantillonnés, ce qui relie un pic de latence à une trace réelle. Cette chaîne n'est fiable que si chaque étage respecte le même format et si l'horloge est synchronisée (NTP) : une trace dont les spans ont des horodatages incohérents produit un chemin critique faux, et un `trace_id` présent dans les logs mais tronqué ou reformaté ne permet plus la jointure. Testez la corrélation de bout en bout en recette, pas seulement l'instrumentation de chaque service isolément.

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 3, savoir lire du JSON et une requête HTTP, comprendre ce qu'est un service et un appel réseau. Aucun backend Loki, Tempo ou Elastic n'est nécessaire : le TP analyse une trace fournie.

| Terme | Définition simple | Pourquoi il compte en exploitation |
|---|---|---|
| **Log structuré** | Ligne JSON ou key=value avec champs stables et horodatage UTC | Permet recherche, agrégation et corrélation fiables |
| **Flux (stream) / label** | Ensemble indexé de lignes partageant les mêmes labels dans Loki | Un label à forte cardinalité crée un flux par identifiant et explose l'index |
| **Index vs corps** | Champs indexés pour trouver vite / texte recherché par filtre | Mettez `trace_id` dans le corps, pas dans un label |
| **Rétention / ILM** | Durée de conservation et cycle de vie des index | Détermine le coût et les obligations légales ou d'audit |
| **Trace** | Arbre de spans d'une même requête | Montre le chemin complet à travers les services |
| **Span** | Une opération avec durée, statut, attributs et événements | Un span sans attribut clé ou en erreur est souvent non instrumenté |
| **Contexte de trace** | `trace_id`, `span_id`, `parent_span_id` propagés en en-têtes W3C | Sans propagation, les spans ne forment pas un arbre |
| **Chemin critique** | Chaîne de spans qui détermine la durée totale | Localise le goulot plus vite qu'une moyenne agrégée |
| **Échantillonnage tête / queue** | Décision au début / après avoir vu la trace complète | Le queue permet de garder toutes les erreurs et traces lentes |
| **Exemplar** | Lien d'un bucket d'histogramme vers une trace échantillonnée | Relie un pic de latence à une trace représentative |
| **Profil / flame graph** | Agrégat d'échantillons de piles d'appels | Montre où le CPU ou la mémoire est réellement consommé |
| **Symboles** | Noms de fonctions associés aux adresses du binaire | Sans symboles, un profil est difficile à exploiter |
| **Événement** | Déploiement, changement, expiration, bascule horodatée | Transforme une courbe en chronologie d'incident |
| **Redaction** | Suppression ou masquage des secrets et données personnelles | À faire dès le SDK, pas seulement dans le backend |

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

Le pipeline de logs transforme des flux en données consultables : un agent (Fluent Bit, Vector, filelog OTel) lit stdout/stderr ou des fichiers, ajoute des métadonnées (namespace, pod, service), parse éventuellement JSON, filtre et redacte, met en tampon, puis expédie vers le backend. Pour Loki, le **flux** (stream) est défini par l'ensemble des labels indexés ; une ligne de log reste dans le corps, compressée dans des chunks, et une requête LogQL choisit d'abord les flux par leurs labels puis filtre les lignes. C'est pour cela qu'un label à forte cardinalité comme `user_id` ou `request_id` explose le nombre de flux et l'index, alors qu'une recherche dans le corps reste possible sans label. Les metadata structurées ou les champs extraits à la requête permettent de filtrer par identifiant sans payer l'indexation.

Le dimensionnement se calcule facilement à partir du débit et de la taille moyenne. Un service à 500 requêtes par seconde qui écrit une ligne de 400 octets par requête produit `500 × 400 = 200 Ko/s`, soit environ 17,3 Go par jour avant compression ; avec un facteur de compression de 4 sur du texte structuré et redondant, cela fait environ 4,3 Go par jour, soit 60 Go sur 14 jours. Diviser la verbosité par deux ou passer les logs de debug en échantillonnage réduit la facture proportionnellement. Attention au coût caché du parsing et de l'indexation : un champ extrait dynamiquement à chaque requête consomme du CPU au moment de la recherche, et un log multi-lignes non structuré oblige à des expressions coûteuses. Préférez un format JSON stable avec des clés courtes et un niveau normalisé, et testez le temps de réponse sur une plage de 24 heures avant de promettre que les logs seront utilisables en incident.

> **En production — hedge fund** : séparez les logs d'audit (qui a consulté une position, modifié un ordre, exporté une donnée) des logs opérationnels. Les premiers exigent intégrité, accès restreint et rétention conforme ; les seconds peuvent être échantillonnés et purgés plus vite. Un identifiant client ou un ordre dans un label Loki coûte cher et expose une donnée sensible dans l'index.

## 5.2 Traces : spans, contexte et échantillonnage

Une **trace** est un arbre de **spans**. Chaque span décrit une opération : nom, service, début, durée, statut, attributs (par exemple `http.method`, `db.statement` expurgé, `http.status_code`) et événements. Un span enfant représente un appel ou un traitement déclenché par le parent ; le **span racine** couvre la requête entière. La propagation du contexte se fait via les en-têtes W3C Trace Context (`traceparent`, `tracestate`), et l'instrumentation automatique d'OpenTelemetry couvre de nombreux frameworks HTTP, gRPC, SQL et clients de files.

Le **chemin critique** d'une trace est la chaîne de spans qui détermine la durée totale. Un service peut passer 20 ms dans son propre code et 1 800 ms en attente d'un appel aval : la trace le montre immédiatement. Cherchez les spans lents, les appels séquentiels qui pourraient être parallélisés, les boucles N+1, les retries et les attentes de verrou. Vérifiez le statut et les événements d'erreur, mais aussi les **attributs manquants** : un span sans code HTTP ni erreur est souvent un span non instrumenté.

```text
trace_id = T-7842
frontend / POST /orders ........ 1 900 ms  [root]
├── auth / POST /verify ............ 120 ms
└── orders-api / create_order .... 1 720 ms  [ERROR]
    ├── payments / authorize ..... 1 600 ms  [ERROR]  ← chemin critique
    │   ├── payments-db / INSERT .... 300 ms
    │   └── payments / retry ........ 900 ms  [ERROR]
    └── orders-db / INSERT ............ 60 ms

Durée propre ≈ durée du span − temps des enfants
Chemin critique = suite d'enfants qui cumule la plus grande durée
```

Un span racine peut afficher un statut OK alors qu'un enfant est en erreur : l'erreur doit remonter ou être agrégée par le code appelant. Lisez toujours le statut des enfants le long du chemin critique, pas seulement le span racine.

L'**échantillonnage** réduit le volume. L'échantillonnage en tête décide au début de la trace (par exemple 1 à 10 %) et peut rater des erreurs rares ; l'échantillonnage en queue décide après avoir vu la trace complète et permet de conserver toutes les traces en erreur ou lentes, au prix d'un buffer. Combinez les deux : un taux de base faible en tête, puis une politique en queue pour les erreurs, les durations élevées et un échantillon de requêtes normales. Ne sacrifiez pas la représentativité des SLO : les métriques restent la source de vérité pour les taux, les traces servent au diagnostic.

Chaque span porte un `trace_id` (souvent 128 bits), un `span_id` (64 bits), un `parent_span_id` et un statut ; la durée propre d'un span se calcule en retranchant les enfants exécutés dans sa fenêtre, sans compter deux fois des enfants qui se chevauchent (parallélisation). Chiffrons l'échantillonnage : 20 spans de 500 octets pèsent 10 Ko par trace, soit 10 Go par jour pour un million de requêtes à 100 % et 500 Mo à 5 %. L'échantillonnage en queue exige de garder la trace complète pendant la fenêtre de décision : à 5 000 traces par seconde pendant 30 s, cela représente 1,5 Go de tampon par passerelle. La décision doit rester cohérente par trace, pas par span, pour que l'arbre reconstitué soit lisible.

L'**exemplar** relie un bucket d'histogramme à une trace : quand un p95 dépasse le seuil, on ouvre directement une trace représentative. OpenTelemetry et Prometheus supportent ce lien. Pour les logs, le `trace_id` permet de passer d'un span à ses lignes, et inversement. Ces liens doivent être testés en recette : un identifiant présent mais non indexé ou non propagé ne sert à rien.

## 5.3 Profiling continu et événements

Le **profilage continu** échantillonne périodiquement la pile d'appels d'un processus pour produire des **flame graphs** et des profils agrégés : CPU, temps réel, allocations mémoire, contention de verrous, I/O. Il répond à la question « où le code passe-t-il son temps ? » que ni les métriques ni les traces ne résolvent parfaitement. Pyroscope, Parca, Polar Signals et les profilers des suites SaaS couvrent plusieurs langages ; l'overhead dépend de la fréquence d'échantillonnage et de l'agent.

Un flame graph se lit de bas en haut : la largeur représente la proportion du temps ou des allocations, pas la durée absolue d'un appel. Une large barre en bas signifie une fonction consommée souvent ; une barre profonde indique une chaîne d'appels. Comparez les profils avant/après un déploiement, corrélez-les avec les traces et les métriques, et conservez-les assez longtemps pour analyser les régressions. Attention aux symboles manquants (binaires strippés, JIT) et aux coûts de stockage des profils.

Un profileur statistique échantillonne la pile d'appels à intervalle régulier (par exemple 99 Hz) : chaque échantillon attribue le temps CPU aux fonctions présentes dans la pile, ce qui donne une estimation proportionnelle avec un overhead typiquement de 1 à 2 % selon la fréquence et l'agent. Sur un flame graph, l'axe horizontal est trié par ordre alphabétique et fusionné, pas chronologique : la largeur exprime une proportion du temps total, et un profil différentiel avant/après déploiement met en évidence les fonctions qui gagnent ou perdent des échantillons. Sans symboles (binaire strippé, code généré à la volée), le profil reste inexploitable au niveau des fonctions ; prévoyez la conservation des symboles ou l'accès aux sources. Pour les événements, horodatez aussi les changements de configuration et les expirations de certificats dans le même référentiel temporel que les traces et les métriques, sinon la corrélation reste manuelle.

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

**Lecture pas à pas du script** : `spans` est une liste plate avec `id`, `parent`, `start`, `dur` et `status` ; `by_parent` reconstruit les enfants et `by_id` permet de retrouver un span par identifiant ; `children_of` trie les enfants par heure de début ; `critical_path` descend récursivement dans l'enfant le plus long, ce qui suppose que la durée d'un parent couvre celle de ses enfants. Le script compte les statuts non OK et relie une ligne de log au span `retry` via `span_id`. Il ne calcule pas les chevauchements ni les enfants parallèles : sur une trace réelle, vérifiez que le chemin critique n'additionne pas des branches concurrentes.

**Travail demandé** :

1. Reconstruisez l'arbre et vérifiez le chemin critique. Pourquoi la durée du span `order` (1 720 ms) est-elle presque égale à celle du span `pay` (1 600 ms) ?
2. Identifiez la cause probable de l'erreur et les deux spans qui montrent une séquence de retry.
3. Proposez une requête de recherche de logs dans Loki et une requête dans Elasticsearch pour retrouver toutes les lignes de cette trace. Quels champs doivent exister dans les logs ?
4. Ajoutez un exemplaire de trace sur un histogramme Prometheus : quel est l'intérêt et quelle est la limite de cette approche ?
5. Rédigez une politique d'échantillonnage : 100 % des erreurs et des requêtes > 2 s, 5 % des requêtes normales, rétention 14 jours pour les traces et 30 jours pour les logs d'erreur.

**Résultat attendu** : `trace_duree=1900ms spans=7 erreurs=3`, `chemin_critique=frontend/POST /orders -> orders-api/create_order -> payments/POST /authorize -> payments/POST /authorize retry`, `span_le_plus_lent=create_order (1720ms)`, `log_correle=T-7842:retry sur payments`. Les trois spans en erreur sont `create_order`, `POST /authorize` et son retry. Le diagnostic est beaucoup plus rapide qu'avec des moyennes agrégées : `create_order` (1 720 ms) englobe l'autorisation de paiement (1 600 ms) puis son retry, qui dominent la latence et portent l'erreur.

> **Erreur de débutant** : tracer tous les spans sans échantillonner, ou échantillonner en tête et perdre précisément les traces en erreur. Combinez un taux de base faible avec un échantillonnage en queue qui conserve les erreurs, les requêtes lentes et un échantillon normal ; testez qu'un `trace_id` de log retrouve bien une trace.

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

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 3, savoir lire un YAML et une requête PromQL, comprendre ce qu'est un service et un SLO. Le TP simule Alertmanager en Python ; savoir lire une boucle et un dictionnaire suffit.

| Terme | Définition simple | Pourquoi il compte en exploitation |
|---|---|---|
| **Dashboard de décision** | Vue qui répond à une question précise pour un public précis | Un mur de graphiques ralentit l'enquête pendant l'incident |
| **Alerte actionnable** | Alerte avec propriétaire, sévérité, runbook, dashboard et critère de résolution | Sans action ni critère de fin, elle réveille pour rien |
| **Symptôme / cause** | Impact utilisateur observé / ressource ou mécanisme qui l'explique | On page sur le symptôme ; la cause sert au diagnostic et à la capacité |
| **Fatigue d'alerte** | Désensibilisation causée par trop d'alertes non actionnables | Fait manquer les vraies pages et pousse à couper les notifications |
| **Groupement** | Regrouper les alertes partageant les mêmes labels (`group_by`) | Une panne multi-instances produit une notification, pas cinquante |
| **Routage** | Envoi des groupes vers le bon receveur selon des matchers | Une route trop large ou mal ordonnée avale les alertes spécifiques |
| **Inhibition** | Masquer une alerte cible quand une source plus grave est active | Évite les alertes en aval quand la cause racine est déjà notifiée |
| **Silence** | Suppression temporaire, tracée, avec auteur, motif et expiration | Un silence permanent est une alerte supprimée que personne n'assume |
| **`group_wait` / `group_interval` / `repeat_interval`** | Attente avant premier envoi / entre lots / rappel d'une alerte active | Réglages direct du bruit et du rappel ; à tester sur l'historique |
| **Runbook** | Procédure de diagnostic, remédiation, rollback et escalade | Un runbook sans commandes testées est une checklist inutile |
| **Astreinte / escalade** | Rotation de garde / passage au secondaire ou au responsable | Doit être soutenable, documentée et limitée en nombre de pages |
| **Commandant d'incident** | Coordonne, décide et protège l'équipe ; ne débogue pas lui-même | Évite le tunnel sur une seule hypothèse en incident majeur |
| **Scribe** | Note chronologie, décisions et pistes écartées | Fournit la matière du postmortem et évite la reconstruction romancée |
| **Postmortem sans blâme** | Analyse système des causes contributives et actions | Sans blâme ne veut pas dire sans responsabilité de corriger |
| **Burn rate** | Vitesse de consommation du budget d'erreur | Relie une alerte à l'impact et au temps disponible avant épuisement |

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

### 6.1.1 Densité, distributions et coût de lecture

Un dashboard se juge à la vitesse avec laquelle un ingénieur réveillé à 3 h trouve la réponse, pas au nombre de panneaux. La première rangée doit tenir en un écran : disponibilité et budget d'erreur, débit, erreurs, latence, saturation, alertes actives et déploiements récents. Les panneaux suivants servent au diagnostic et doivent conserver la variable de service et la plage temporelle quand on clique : un lien de drilldown qui perd le filtre force à refaire le tri pendant l'incident.

Les moyennes et les seuls p50/p95/p99 cachent parfois la forme de la distribution. Sur 1 000 requêtes dont 950 à 100 ms et 50 à 3 s, la moyenne vaut `(950 × 0,1 + 50 × 3) / 1000 = 245 ms`, le p50 vaut 100 ms et le p95 tombe à 3 s : un p50 rassurant masque une queue lente. Un heatmap des buckets d'histogramme montre si la distribution est bimodale, si une route précise dérive ou si la latence a changé de mode après un déploiement ; le quantile indique l'impact, le heatmap indique où creuser. De même, un panneau qui agrège `sum by (service, code)` évite de tracer 20 000 séries de pods et de rendre la requête lente au moment où l'on en a le plus besoin.

Le coût de lecture est réel : 30 panneaux rafraîchis toutes les 5 secondes sur 24 heures interrogent le moteur en continu, alors qu'un rafraîchissement à 30 ou 60 secondes et une plage par défaut de 1 h ou 6 h suffisent. Limitez `max_data_points`, pré-calculez les ratios avec des recording rules et affichez un panneau de fraîcheur des données. Un dashboard entièrement vert peut aussi mentir par filtre : mauvaise variable `env`, division par un dénominateur vide, métrique absente ; vérifiez que les panneaux affichent « pas de données » plutôt qu'un zéro trompeur, et testez le dashboard sur un incident connu en recette.

## 6.2 Alerting : symptômes, SLO et Alertmanager

Une bonne alerte primaire est généralement **basée sur un symptôme** : erreurs élevées, latence dégradée, indisponibilité d'un parcours, budget d'erreur consommé trop vite, ou absence de données quand on attend un heartbeat. Les alertes basées sur les causes (CPU, mémoire, redémarrage) sont utiles en **capacité** ou en **avertissement**, mais ne doivent pas réveiller l'astreinte sauf si elles annoncent une panne imminente et actionnable. Un disque à 85 % peut être un ticket ; un disque qui sera plein dans une heure est une page.

Les alertes SLO multi-fenêtres combinent un **burn rate** élevé sur une fenêtre courte (détection rapide d'une panne aiguë) et un burn rate modéré sur une fenêtre longue (détection d'une dégradation lente). Les seuils doivent être calculés à partir du budget et de la vitesse de consommation, puis testés sur l'historique. Exemple de logique : page si le burn rate dépasse un seuil élevé sur 5 min et 1 h ; ticket si le burn rate dépasse un seuil plus bas sur 6 h et 24 h. Les valeurs exactes dépendent du SLO et de la politique ; l'important est d'éviter les alertes qui se déclenchent sur un pic unique.

```text
Métriques / logs
   │ scrape + évaluation (interval + for)
   ▼
Règle Prometheus : burn court ET burn long ET volume minimal
   │ alerte active avec labels (service, severity, runbook_url)
   ▼
Alertmanager
   ├─ group_by : regrouper par (alertname, service)
   ├─ inhibit  : ServiceDown masque les symptômes du même service
   ├─ silence  : dérogation tracée, bornée dans le temps
   └─ route    : severity=page → astreinte ; ticket → file opérationnelle
   │
   ▼
Humain réveillé → runbook + dashboard filtré → action → résolution
```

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

**Lecture pas à pas de la configuration** : la route racine pose un receveur par défaut et un groupement par `alertname` et `service` ; `group_wait: 30s` laisse le temps à une alarme voisine de rejoindre le lot ; `group_interval: 5m` régit les lots suivants ; `repeat_interval: 4h` rappelle une alerte toujours active. Les routes enfants testent d'abord `severity="page"` puis `severity="ticket"` ; `continue: false` arrête l'évaluation dès qu'une route correspond. L'inhibition masque toute cible `page` ou `ticket` lorsque `ServiceDown` est active pour le même `service` : le label doit exister des deux côtés, sinon la règle ne s'applique pas. Testez cette configuration avec `amtool` et un webhook avant de la déployer.

Les champs `group_wait`, `group_interval` et `repeat_interval` contrôlent le bruit et le rappel. Un `repeat_interval` court fatigue ; trop long, il laisse une panne sans rappel. Les **silences** doivent avoir une durée, un auteur, un motif et une date de fin ; un silence permanent est une alerte supprimée que personne n'a assumée. Les **inhibitions** évitent les tempêtes d'alertes en aval ; attention à ne pas masquer une panne réelle avec une règle trop large.

Les **[runbooks]** contiennent : symptôme, impact utilisateur, métriques et logs à consulter, hypothèses fréquentes, étapes de diagnostic, actions de remédiation, rollback, escalade, et critères de résolution. Un runbook sans commandes testées est une checklist inutile. Les alertes peuvent inclure un lien direct vers le runbook et le dashboard filtré sur le service concerné.

### 6.2.1 Burn rate : calculer les seuils au lieu de les deviner

Pour un SLO de 99,9 % sur 30 jours, le budget est de 0,1 % de 720 heures, soit 43,2 minutes. Le burn rate est le rapport entre le taux d'échec observé et le taux d'échec autorisé : à 1 % d'erreurs il vaut `1 % / 0,1 % = 10`, à 100 % d'erreurs il vaut 1 000. La part du budget consommée par une fenêtre est `burn_rate × durée_fenêtre / durée_SLO`. Un burn de 14,4 pendant 1 heure consomme `14,4 × 1 / 720 = 2 %` du budget mensuel ; un burn de 6 pendant 6 heures en consomme `6 × 6 / 720 = 5 %` ; un burn de 1 pendant 3 jours en consomme 10 %. Les seuils usuels ne sont donc pas arbitraires : ils transforment une vitesse d'épuisement en délai de réaction. Pour un SLO de 99,95 %, le budget tombe à 21,6 minutes et un burn de 14,4 correspond à `14,4 × 0,0005 = 0,72 %` d'erreurs observées, pas 1,44 %.

```yaml
groups:
  - name: checkout-slo
    rules:
      - alert: CheckoutHighErrorBurn
        expr: |
          (
            sum(rate(http_requests_total{service="checkout",code=~"5.."}[5m]))
            /
            sum(rate(http_requests_total{service="checkout"}[5m]))
          ) > (14.4 * 0.001)
          and on()
          (
            sum(rate(http_requests_total{service="checkout",code=~"5.."}[1h]))
            /
            sum(rate(http_requests_total{service="checkout"}[1h]))
          ) > (14.4 * 0.001)
          and on()
          (
            sum(rate(http_requests_total{service="checkout"}[5m])) > 10
          )
        for: 2m
        labels:
          severity: page
          service: checkout
        annotations:
          summary: "Burn rate eleve sur checkout"
          runbook_url: "https://runbooks.example/checkout-high-errors"
          dashboard_url: "https://grafana.example/d/checkout?var-service=checkout"
```

Trois détails changent le comportement de cette règle. Le ratio est calculé en agrégeant d'abord numérateur et dénominateur, sinon une instance à faible trafic pèse autant qu'une instance à fort trafic. Les deux fenêtres sont combinées par ET : une erreur isolée crée une condition vraie quelques secondes sans satisfaire la fenêtre longue, et `for: 2m` ajoute une confirmation. Enfin, le garde-fou de volume évite de réveiller pour une seule erreur sur dix requêtes ; à 10 requêtes par seconde sur 5 minutes, on a 3 000 événements et un taux de 1,44 % représente environ 43 erreurs, ce qui est significatif, alors qu'à 0,1 requête par seconde une erreur suffit à franchir le ratio. Le dénominateur doit inclure tous les événements valides, y compris les timeouts, et exclure les mêmes sondes de santé que le SLO.

Une alerte basée sur un SLO n'est utile que si son propriétaire sait quoi faire. Pour chaque palier, écrivez l'action attendue : vérifier le changement récent, basculer le trafic, désactiver une fonctionnalité, ouvrir un incident. Un `severity: page` pour un burn lent use l'astreinte sans urgence ; inversement, un ticket pour une panne aiguë retarde la réponse. Testez les seuils sur l'historique de production : rejouez les incidents passés et vérifiez combien de pages ils auraient produites et combien de faux positifs ils auraient générés.

### 6.2.2 Lire et tester une configuration Alertmanager

Le routage est un arbre : la première route dont les matchers sont vrais l'emporte, sauf si elle porte `continue: true`, qui poursuit l'évaluation des routes suivantes. Une route large placée en premier avale donc les routes spécifiques ; une route sans receveur ni `continue` peut aussi masquer une alerte. Les matchers d'une même route se combinent par ET, et les regex sont ancrées : `service=~"api"` ne correspond pas à `api-v2`. Utilisez un receveur vide dédié pour les alertes volontairement ignorées plutôt qu'un faux receveur, et gardez un receveur par défaut qui aboutit à une boîte surveillée.

`group_wait` retarde le premier envoi d'un nouveau groupe pour laisser d'autres alertes le rejoindre ; `group_interval` s'applique entre deux lots d'un groupe déjà notifié ; `repeat_interval` rappelle une alerte toujours active. Augmenter `repeat_interval` réduit le bruit mais peut faire oublier une panne prolongée ; un `repeat_interval` trop court transforme une panne de 2 heures en dizaines de rappels. Dans une inhibition, les labels listés dans `equal` doivent exister des deux côtés et avoir la même valeur : si `service` manque sur la cible, l'inhibition ne s'applique pas. Vérifiez donc les labels ajoutés par les règles et par `alert_relabel_configs`.

En haute disponibilité, plusieurs Alertmanager partagent silences et journal de notifications par gossip : un cluster mal appairé peut produire des doublons ou perdre un silence créé sur un autre réplica. Contrôlez `alertmanager_cluster_peers_*`, `alertmanager_notifications_failed_total` et testez la chaîne complète avec `amtool check-config`, `amtool config routes test --config.file=... severity=page service=api` et un webhook de test. Testez aussi les cas limites : alerte sans label `service`, silence expiré, inhibition source qui se résout avant la cible. Une règle YAML valide n'est pas une règle qui notifie la bonne personne.

## 6.3 Astreinte, incident et postmortem

Une astreinte soutenable repose sur : une rotation claire (primaire/secondaire), un budget de pages par équipe, des alertes réellement actionnables, un accès fiable aux outils, une passation écrite, et un droit à l'erreur. Les métriques d'astreinte à suivre : pages par nuit et par semaine, ratio d'alertes acquittées sans action, temps d'acquittement, temps passé sur incident, incidents répétés. Si une alerte se déclenche plus de quelques fois par semaine sans action, elle doit être corrigée ou supprimée.

Pendant un incident, adoptez une structure simple : un **commandant d'incident** qui coordonne et décide, un **responsable communication** qui informe les parties prenantes, des **opérations techniques** qui investiguent et agissent. Ouvrez un canal dédié, notez la chronologie, annoncez les changements et les hypothèses, et évitez que tout le monde parle en même temps. La communication doit être factuelle : impact, services touchés, début, mesures en cours, prochaine mise à jour. Ne promettez pas de délai de résolution que vous ne pouvez pas tenir.

Après l'incident, rédigez un **postmortem sans blâme** : résumé, impact (utilisateurs, revenus, conformité), chronologie, causes contributives, ce qui a bien fonctionné, ce qui a manqué, actions préventives avec propriétaire et échéance. Les causes contributives sont multiples : un déploiement, une configuration, une alerte manquante, une procédure ambiguë, une dépendance, une charge. Le postmortem doit être partagé, pas enterré, et les actions doivent être suivies dans un outil visible. Un incident sans action est un incident qui se reproduira.

### 6.3.1 Mesurer l'astreinte, structurer la passation et juger un postmortem

Une astreinte soutenable se pilote avec quelques ratios, pas avec une impression. Pour une équipe de 6 ingénieurs à 15 pages par semaine, cela fait 2,5 pages par personne et par semaine ; si 30 % tombent hors heures ouvrées, environ 4,5 pages nocturnes ou de week-end pour l'équipe. Si la moitié de ces pages ne conduit à aucune action, le bruit devient un risque : les gens coupent les notifications ou acquittent machinalement. Suivez le nombre de pages par rotation, la proportion actionnable, le délai d'acquittement, le taux d'escalade et le temps passé sur incident. Fixez une cible de qualité (par exemple moins de 5 pages par semaine et plus de 80 % actionnables) et corrigez les alertes qui la ratent lors de la revue d'astreinte.

La passation est un artefact court et daté : incidents ouverts, silences actifs avec leur date d'expiration, risques connus, changements planifiés, actions de postmortem en retard et liens vers les tableaux de bord. « Regarde Slack » n'est pas une passation. Faites-la à l'écrit avant la relève et prévoyez une escalade vers un secondaire joignable ; en cas d'incident majeur, le commandant d'incident coordonne et décide sans déboguer lui-même, ce qui l'empêche de tomber dans le tunnel d'une seule hypothèse. Un scribe horodate les décisions et les changements de piste, y compris les hypothèses écartées, car elles manquent souvent au postmortem.

Un bon postmortem raconte une chaîne causale système : par exemple « la nouvelle route n'émettait pas de métrique d'erreur », « l'alerte portait sur le CPU et non sur le taux d'échec », « le canary n'était pas activé sur ce parcours », « le runbook de rollback référençait un ancien nom de service ». Les actions doivent être vérifiables : ajouter un test de règle d'alerte, publier le runbook testé, activer une analyse canary, pas « être plus attentif ». Suivez le délai médian de clôture des actions, le taux d'actions en retard et la récidive des incidents ; un postmortem dont les actions dorment six mois est un document décoratif. Sans blâme ne veut pas dire sans responsabilité : la responsabilité porte sur la correction du système et le suivi des engagements, pas sur la personne qui a cliqué.

> **En production — hedge fund** : pendant les heures de marché, une page doit indiquer le parcours touché, la stratégie ou le desk concerné et l'action de repli. Préparez des runbooks spécifiques (flux de prix, passerelle d'ordres, risque, règlement), testez les silences de maintenance avant l'ouverture et interdissez les déploiements non planifiés pendant les fenêtres critiques. Le postmortem doit inclure le coût de l'incident (perte, exposition, opportunité manquée) et pas seulement la durée.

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

**Lecture pas à pas du script** : la liste `alerts` contient les alertes brutes, avec plusieurs instances pour le même service ; `down_services` identifie les services en panne ; la boucle retire les alertes symptomatiques de ces services et les place dans `inhibited` ; `groups` regroupe les alertes restantes par `(name, service)` ; la notification choisit le canal selon la sévérité maximale du groupe. La seconde partie calcule `burn = ratio / (1 - slo_target)` et compare des fenêtres de tailles différentes : un ratio faible sur 24 h ne déclenche pas de page même s'il paraît alarmant. Modifiez le `group_by` ou la règle d'inhibition et observez le nombre de notifications.

**Travail demandé** :

1. Expliquez pourquoi trois instances de `HighErrorRate` pour `api` produisent une seule notification, et pourquoi `HighLatency`/`api` est inhibée.
2. Modifiez la règle d'inhibition pour qu'un `ServiceDown` n'inhibe que les alertes `page` du même service, sans masquer les tickets d'un autre service. Quelles précautions prenez-vous ?
3. Ajoutez un receveur `ticket` pour les alertes de capacité et un `repeat_interval` adapté. Justifiez vos durées.
4. Écrivez un runbook d'une page pour `HighErrorRate` : symptôme, diagnostic, actions, rollback, escalade.
5. Calculez les seuils de page et de ticket pour un SLO de 99,95 % sur 30 jours et discutez du compromis entre détection rapide et faux positifs.

**Résultat attendu** : `groupes=[('DiskWillFillIn4Hours', 'node', 1), ('HighLatency', 'search', 1), ('ServiceDown', 'api', 1)]`, `inhibees=4 actives=3`, notifications : `#oncall-pages HighLatency/search instances=1`, `#oncall-pages ServiceDown/api instances=1`, `#ops-tickets DiskWillFillIn4Hours/node instances=1`. Les trois alertes `HighErrorRate` et l'alerte `HighLatency` du service `api` sont inhibées par `ServiceDown` ; seule la cause racine est notifiée. Burn rates : `5m=32.0 action=page`, `1h=21.0 action=page`, `6h=4.2 action=none`, `24h=2.1 action=none` (selon les seuils de l'exemple). Cet exercice montre qu'une fenêtre courte déclenche la page tandis qu'une fenêtre longue ne suffit pas à elle seule.

> **Erreur de débutant** : croire qu'une alerte est bonne parce qu'elle se déclenche souvent, ou qu'un dashboard est bon parce qu'il contient beaucoup de panneaux. Mesurez la part d'alertes actionnables, le nombre de pages par astreinte et le temps pour répondre à la question « quel parcours est touché ? » sur le dashboard.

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

### Prérequis et vocabulaire

**Prérequis** : modules 1, 2 et 5, savoir lire une requête PromQL et un schéma de dépendances, comprendre la différence entre moyenne, médiane et percentile. L'atelier se fait sur papier ou dans un tableur.

| Terme | Définition simple | Pourquoi il compte en exploitation |
|---|---|---|
| **Surveillance synthétique** | Requêtes automatisées depuis des points d'émission contrôlés | Détecte une panne externe avant qu'un utilisateur ne la signale |
| **Sonde (probe)** | Un check périodique d'un endpoint ou d'un parcours | Vérifie le contenu et les phases, pas seulement un code HTTP |
| **Blackbox exporter** | Exporter Prometheus qui sonde HTTP, TCP, ICMP, DNS et gRPC | Expose `probe_success` et la durée par phase |
| **Phases d'une sonde** | `resolve`, `connect`, `tls`, `processing`, `transfer` | Isole réseau, TLS, application et transfert dans une latence |
| **RUM** | Collecte de mesures depuis les navigateurs ou applications réels | Reflète l'expérience réelle, avec les biais de consentement et d'échantillonnage |
| **Core Web Vitals** | LCP, INP, CLS et TTFB | Mesurent rendu, interaction, stabilité et premier octet |
| **p75 / p95** | 75e / 95e percentile de la distribution | Le p75 suit la majorité ; le p95 révèle la queue dégradée |
| **Laboratoire / terrain** | Scénario fixe sur machine de test / mesures d'utilisateurs réels | Un bon score laboratoire ne prouve pas une bonne expérience terrain |
| **SLO de parcours** | Cible sur un parcours utilisateur de bout en bout | Relie les équipes à une expérience, pas à une somme de composants |
| **Source de vérité** | Source désignée pour calculer le budget d'erreur | Évite deux tableaux de bord contradictoires pendant l'incident |
| **Dépendance en série** | Étapes dont la disponibilité se multiplie | Un parcours à cinq étapes à 99,95 % tombe à 99,75 % si elles sont indépendantes |
| **Indépendance** | Hypothèse que deux pannes n'arrivent pas ensemble | Souvent fausse : un même déploiement ou DNS touche plusieurs services |
| **Headroom / marge** | Écart entre charge actuelle et saturation | Un SLO tenu aujourd'hui peut échouer au prochain pic |
| **Loi de Little** | `concurrence = débit × latence` | Explique pourquoi une hausse de latence sature un pool de connexions |
| **Budget d'erreur** | Part d'échec autorisée par le SLO | Se répartit entre dépendances et code, avec une réserve pour l'inconnu |

### 7.0.1 Ce que chaque source peut prouver, et son biais

Le synthétique prouve qu'un parcours fixe, depuis des points d'émission contrôlés, est joignable et répond dans le délai attendu. Il ne voit ni la répartition réelle des utilisateurs, ni les navigateurs lents, ni les réponses servies par un cache CDN, ni les erreurs JavaScript après chargement. Le RUM prouve ce que des navigateurs réels ont vécu, mais il est biaisé par le consentement, les bloqueurs de scripts, l'échantillonnage et les appareils qui n'envoient pas leur télémétrie. Les métriques serveur couvrent tout le trafic reçu, mais ignorent ce qui se passe avant l'entrée (DNS, TLS, réseau) et après la réponse (rendu, JavaScript). Les traces expliquent le chemin interne d'une requête échantillonnée, pas le volume global. Les métriques métier (commandes confirmées, paiements réussis) sont souvent la meilleure vérité de bout en bout, à condition d'être instrumentées et comparées à une référence.

Un exemple concret montre pourquoi il faut croiser les sources : trois sondes synthétiques sont vertes, le p99 backend est à 200 ms, mais le RUM mobile mesure un LCP p75 à 4,2 s à cause d'un bundle JavaScript de 1,8 Mo et d'un script tiers qui bloque le thread principal. Le backend n'a rien à corriger ; le problème est le chargement frontend et la mise en cache. Inversement, un parcours peut sembler sain sur desktop alors qu'un fournisseur de paiement échoue pour une catégorie de cartes précise : seule la métrique de succès métier ou une sonde avec un jeu de cartes représentatif le révèle. Un SLO de parcours peut donc déclarer plusieurs sources pour le diagnostic, mais il doit désigner une source de vérité pour le calcul du budget, sinon deux tableaux de bord donneront deux vérités pendant l'incident.

```text
                    ┌─────────────────────────────┐
                    │  Expérience utilisateur     │
                    └──────────────┬──────────────┘
        ┌──────────────────────────┼──────────────────────────┐
        ▼                          ▼                          ▼
  RUM navigateur/app        Synthétique externe        Métriques serveur
  (réel, biaisé par         (référence contrôlée,      (tout le trafic,
   consentement,              voit DNS/TLS/CDN,          ignore avant/après)
   bloqueurs, mobile)         ne voit pas les cas réels)         │
        └──────────────────────────┼──────────────────────────┘
                                   ▼
                             Traces + logs
                    (diagnostic d'une requête échantillonnée)
                                   │
                                   ▼
                     SLO de parcours + source de vérité unique
```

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

### 7.1.1 Lire une sonde : phases, budget de checks et angles morts

`blackbox_exporter` décompose une sonde HTTP en phases : `resolve` (DNS), `connect` (TCP), `tls` (poignée de main), `processing` (attente de la réponse backend) et `transfer` (corps). Une latence qui passe de 400 ms à 4 s avec `processing` stable à 200 ms mais `tls` à 3,6 s oriente vers le certificat, le SNI ou un load balancer, pas vers la base de données. À l'inverse, `processing` qui grimpe signale l'application ou ses dépendances. En cas d'échec, `probe_success=0` et `probe_http_status_code=0` indiquent souvent une absence de réponse HTTP (timeout, connexion refusée, TLS), tandis qu'un code 502 ou 503 montre qu'un composant a répondu. Comparez toujours `probe_duration_seconds` au timeout configuré : une valeur proche de 5 s signifie que la sonde a expiré, pas que le service a répondu vite.

Le volume de sondes se chiffre : une sonde toutes les 60 secondes depuis 3 régions sur 30 jours produit `43 200 × 3 = 129 600` checks. Un SLO de 99,9 % autorise environ 130 checks en échec. Si les trois régions tombent ensemble, cela représente environ 43 minutes de panne ; si une seule région échoue, le même budget global autorise 130 minutes de dégradation dans cette région, alors que les utilisateurs de cette région subissent 100 % d'échec pendant ce temps. D'où l'importance de décider si le SLO est global (moyenne pondérée par le trafic) ou par région, et de pondérer les sondes si les régions n'ont pas le même trafic. Les requêtes utiles sont simples :

```promql
# Taux de succès par parcours sur 5 minutes (moyenne des sondes)
avg by (journey) (avg_over_time(probe_success{job="blackbox-http"}[5m]))

# Expiration de certificat la plus proche, en secondes
min by (journey) (probe_ssl_earliest_cert_expiry{job="blackbox-http"} - time()) < 14 * 86400
```

**Lecture pas à pas des requêtes** : la première agrège d'abord par parcours (`avg by (journey)`) puis calcule une moyenne temporelle sur 5 minutes ; `avg_over_time(probe_success[5m])` donne la proportion de checks réussis, pas le nombre de checks. La seconde soustrait l'heure courante à la date d'expiration du certificat le plus proche et compare à 14 jours ; le résultat est un booléen filtrant, pas une durée lisible. Pour diagnostiquer, décomposez plutôt par `phase` avec `probe_http_duration_seconds` et vérifiez `probe_success` et `up` de l'exporter, sinon une panne de la sonde ressemble à une panne du service.

Deux angles morts fréquents : si le `blackbox_exporter` lui-même tombe, `probe_success` disparaît au lieu de valoir 0, ce qui peut rendre une alerte silencieuse ; alertez aussi sur `up{job="blackbox-http"} == 0` et sur `absent(probe_success)`. Ensuite, une sonde peut être conforme techniquement et inutile fonctionnellement : un 200 sur une page de maintenance, un CAPTCHA, un contenu vide, un certificat expiré mais toléré par le client, ou une sonde IPv4 qui masque une panne IPv6. Vérifiez le corps ou un en-tête attendu, testez les deux protocoles si votre trafic l'exige, et prévoyez une sonde de contrôle pour distinguer une panne de votre infrastructure d'émission d'une panne du service. Les sondes qui écrivent des données doivent utiliser des comptes de test identifiables et nettoyer derrière elles ; sinon elles faussent les métriques métier et déclenchent des alertes de fraude.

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

### 7.2.1 Distribution, diagnostic et biais de mesure

Les Core Web Vitals sont évalués au p75 pour représenter la majorité des visites tout en évitant les outliers individuels, mais le p75 peut cacher la queue. Sur 1 000 visites dont 900 à 1 s et 100 à 9 s, la moyenne vaut `(900 × 1 + 100 × 9) / 1000 = 1,8 s`, le p75 reste à 1 s et le p95 vaut 9 s : un p75 « bon » coexiste avec 10 % d'utilisateurs très dégradés. Suivez donc le p75 pour la conformité aux seuils, mais aussi le p95, le taux de sessions catastrophiques et la répartition par appareil, pays, version et type de réseau. Un p75 global peut masquer un p75 mobile mauvais si le trafic desktop est majoritaire.

Le diagnostic se fait par décomposition : un LCP élevé avec un TTFB faible pointe vers les ressources bloquantes (image héros, police, JavaScript) ; un TTFB élevé pointe vers le serveur, le CDN ou le réseau ; un INP élevé avec un backend rapide pointe vers le thread principal du navigateur (traitement JavaScript, scripts tiers) ; un CLS élevé vient d'éléments insérés sans dimensions réservées ou de polices qui changent le rendu. Les données de laboratoire (Lighthouse) mesurent un scénario fixe sur une machine et un réseau de test ; les données de terrain (RUM) mesurent vos utilisateurs réels. Optimiser le score de laboratoire tout en dégradant le terrain n'est pas une amélioration.

Le RUM est aussi un échantillon : requêtes `sendBeacon` perdues si la page se ferme mal, scripts bloqués, consentement refusé, navigateurs anciens. Comparez le nombre de sessions RUM au nombre de requêtes serveur pour estimer la couverture, et documentez le biais plutôt que de supposer que le RUM représente tout le monde. Pour relier une interaction lente à une trace backend, le navigateur doit envoyer `traceparent` et le serveur doit l'accepter (CORS, proxy, frameworks) ; dans une SPA, instrumentez aussi les navigations et les appels fetch/XHR, pas seulement le chargement initial. Enfin, expurgez les URL et attributs avant l'envoi : un identifiant de commande, un jeton ou une adresse e-mail dans une query string se retrouve sinon dans le backend RUM, souvent avec une rétention plus longue que prévu.

> **En production — hedge fund** : le RUM d'un portail client ou d'une application de trading doit être traité comme une source de données potentiellement sensible. N'envoyez ni identifiant de compte, ni ordre, ni position dans les URL ou attributs ; segmentez par région et appareil ; et ne laissez pas un script tiers bloquer le thread principal au moment d'une décision de marché.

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

### 7.3.1 Calculer les budgets, les dépendances et la marge

Un SLO de 99,9 % sur 30 jours laisse 43,2 minutes de budget. Si le parcours traverse cinq dépendances en série dont chacune tient 99,95 %, le produit `0,9995^5 ≈ 0,9975`, soit 99,75 %, consomme environ 108 minutes : la cible de 99,9 % est intenable sans redondance, repli ou dégradation contrôlée. À l'inverse, pour viser 99,9 % avec cinq composants en série supposés indépendants, il faut environ `99,98 %` par composant (43,2 / 5 ≈ 8,6 minutes de budget chacun). Ces calculs supposent l'indépendance ; or un même déploiement, une même zone ou un même DNS peuvent faire échouer plusieurs composants ensemble. Le budget n'est donc pas une somme exacte de pannes, mais une enveloppe d'arbitrage : réservez par exemple 20 à 30 % du budget au code et aux aléas inconnus, puis allouez le reste aux dépendances critiques. Un cache ou un mode lecture seule change la disponibilité effective : mesurez le parcours, pas la somme des composants.

Les timeouts et les retries se paient aussi en budget. Quatre appels séquentiels avec un timeout de 800 ms peuvent cumuler 3,2 secondes avant toute réponse d'erreur ; si le SLO de latence est de 3 secondes, il faut paralléliser, réduire un timeout ou abandonner une étape non critique. Deux retries sur un service disponible à 99,9 % donnent un échec en `0,001^3` seulement si les pannes sont indépendantes et si le retry est vraiment retenté sur une autre instance ; quand le backend entier est tombé, les retries multiplient la charge et aggravent l'incident. Utilisez un budget de retries, un backoff avec jitter, un disjoncteur et un test de charge pour vérifier le comportement en surcharge.

La capacité se raisonne avec la loi de Little : `concurrence = débit × latence`. À 1 000 requêtes par seconde et 200 ms de latence, il faut 200 requêtes en cours ; si la base ralentit à 1 seconde, le même débit exige 1 000 requêtes concurrentes. Si le pool de connexions ou de threads est limité à 200, les files s'allongent, la latence augmente et le système s'effondre même si le CPU n'est pas à 100 %. Mesurez la capacité au p99 du SLO, pas au débit maximal d'un test vide, et gardez une marge de 30 à 50 % au-dessus du pic. Une capacité de 1 500 rps pour un pic de 1 000 rps offre un facteur 1,5 ; avec une croissance de 10 % par mois, la saturation est à `ln(1,5) / ln(1,10) ≈ 4,3` mois. Si le provisionnement prend six semaines, le travail doit commencer avant que la marge soit nulle, et un lancement à 3× le trafic courant exige un test à 3× ou un plan de dégradation.

> **Erreur de débutant** : additionner les disponibilités comme si les dépendances étaient indépendantes, ou calculer un SLO de parcours à partir d'une source technique qui ne voit pas l'expérience utilisateur. Vérifiez l'hypothèse d'indépendance, mesurez les pannes corrélées et désignez une source de vérité.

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

### Prérequis et vocabulaire

**Prérequis** : modules 2 à 6, savoir lire une requête PromQL, un YAML Prometheus/OTel et un script Python, comprendre ce qu'est une série temporelle et un label. Le TP modélise la cardinalité sans données réelles.

| Terme | Définition simple | Pourquoi il compte en exploitation |
|---|---|---|
| **Série active** | Combinaison de métrique et de labels ayant reçu un échantillon récemment | Unité de base de la mémoire du head et du nombre de séries facturées |
| **Cardinalité** | Nombre de combinaisons de labels distinctes | Explose avec un identifiant unique par requête, utilisateur ou pod |
| **Head block** | Partie récente et mutable du TSDB en mémoire | Consomme environ 3 à 4 Ko par série active avant buffers |
| **WAL** | Journal d'écriture anticipée des échantillons récents | Rejoué au redémarrage ; un disque lent rallonge la reprise |
| **Bloc / compaction** | Bloc immuable de 2 h puis fusion des blocs | Détermine l'espace disque, l'IOPS et la latence des requêtes |
| **Intervalle de scrape** | Fréquence à laquelle Prometheus lit une cible | Diviser la fréquence par 4 divise les échantillons, pas la mémoire du head |
| **Relabeling** | Filtrage/réécriture avant ou après le scrape | `metric_relabel_configs` agit après le coût réseau et parsing |
| **Recording rule** | Requête pré-calculée et enregistrée comme série | Accélère dashboards et alertes, au prix de séries supplémentaires |
| **File remote write** | Tampon local des échantillons à envoyer | Une file géante retarde la détection de perte et consomme la RAM |
| **`memory_limiter` / `batch`** | Limite mémoire et regroupement avant export OTel | À placer dans le bon ordre, avec marge sous la limite du conteneur |
| **Échantillonnage en queue** | Décision après avoir vu la trace complète | Doit être sur une passerelle qui voit toute la trace |
| **Downsampling** | Agrégats moins fins pour l'historique long | Perd le détail ancien mais réduit stockage et coût |
| **`sample_limit`** | Plafond d'échantillons par scrape | Protège contre un exportateur qui explose la cardinalité |
| **Coût d'une requête** | Séries balayées × points dans la plage | Une plage de 30 jours multiplie le travail par des milliers |
| **Rétention** | Durée de conservation des données | À distinguer de l'ingestion et de la résolution |

### 8.0.1 Le coût d'une série, d'un échantillon et d'une requête

Trois grandeurs suffisent à prévoir le coût d'une plateforme de métriques : le nombre de **séries actives** `S`, l'**intervalle de scrape** `Δ` et la **rétention** `R`. Le débit d'échantillons vaut `S / Δ`, le disque approximatif `S × (86 400 / Δ) × 1,7 octet × R`, et la mémoire du head block environ `S × 3 à 4 Ko`. Avec 500 000 séries scrapées toutes les 15 secondes, on ingère `500 000 / 15 ≈ 33 333` échantillons par seconde, soit 2,88 milliards par jour ; à 1,7 octet compressé, cela fait environ 4,9 Go par jour et 147 Go sur 30 jours, avec un head de l'ordre de 1,75 Go. Passer à un scrape de 60 secondes divise le disque et le CPU par quatre (1,22 Go par jour, 37 Go sur 30 jours), mais ne réduit pas le nombre de séries actives ni la mémoire du head. Réduire la cardinalité agit sur les trois à la fois ; allonger l'intervalle n'agit que sur les échantillons.

Une requête coûte proportionnellement au nombre de séries balayées et au nombre de points dans la plage. Une requête sur 1 000 séries en `[5m]` avec un scrape de 15 s lit environ `1 000 × 20 = 20 000` échantillons ; la même requête en `[30d]` en lit `1 000 × 172 800 = 172,8 millions`, soit 8 640 fois plus. C'est pourquoi une plage de 30 jours sur un panneau de dashboard ou dans une règle évaluée chaque minute peut saturer le moteur sans qu'aucune métrique n'ait augmenté. Avant de tuner, écrivez la formule et mesurez la ligne de base ; après, mesurez le même indicateur.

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

### 8.1.1 Lire les signaux internes sans se tromper de cause

Une hausse régulière de `prometheus_tsdb_head_series` sans hausse proportionnelle du trafic signale une fuite de cardinalité : un label contient un identifiant, un pod est recréé avec un nouveau nom à chaque déploiement, ou une route non normalisée génère une valeur par URL. À l'inverse, un `scrape_samples_scraped` élevé sur une seule cible désigne un exportateur bavard ; vérifiez `scrape_series_added` : une cible qui ajoute des milliers de séries à chaque scrape est souvent le vrai coupable. Une cible qui dépasse une limite de taille ou échoue fait passer `up` à 0 et augmente `scrape_duration_seconds` ; regardez aussi `prometheus_target_scrapes_exceeded_sample_limit_total` et les erreurs de scrape, car une scrape échouée vaut mieux que des trous silencieux.

Pour une lenteur de requête, distinguez le coût du moteur (`prometheus_engine_query_duration_seconds`), le nombre de requêtes concurrentes, la charge des règles (`prometheus_rule_evaluation_duration_seconds`) et la contention d'écriture ou de compaction (`prometheus_tsdb_compaction_duration_seconds`, latence du WAL sur disque). Un disque lent ne fait pas seulement ralentir les requêtes : au redémarrage, le rejeu du WAL peut prendre minutes, et pendant une panne de remote write, le WAL s'accumule même si la rétention supprime les vieux blocs. Surveillez l'espace disque et la profondeur de file autant que le CPU.

Côté collecteur OTel, `otelcol_processor_refused_*` et les refus du `memory_limiter` indiquent une protection qui fonctionne mais qui perd du signal ; `otelcol_exporter_queue_size` et `otelcol_exporter_send_failed_*` indiquent que l'aval ne suit pas. Un conteneur collecteur limité en mémoire peut être tué par l'OOM avant que le `memory_limiter` n'agisse si ses seuils sont mal alignés sur la limite du conteneur. Un collecteur qui redémarre vide les files en mémoire : préférez une file persistante ou acceptez explicitement la perte, et corrigez d'abord la cause. Le bon ordre de diagnostic est toujours : symptôme, cible, collecteur, stockage et I/O, requête ; ajouter du CPU en premier masque souvent le problème sans le résoudre.

```text
Symptôme (lenteur, OOM, coût, perte de données)
   │
   ├─ head_series monte sans trafic ──► label identifiant / pod recréé / URL brute
   ├─ une seule cible scrape beaucoup ──► exportateur bavard, sample_limit, filtre source
   ├─ requête lente ──► plage, regex, cardinalité, règles concurrentes, disque WAL
   ├─ remote write en retard ──► backend, file, débit, retries ; ne pas agrandir sans borne
   └─ collecteur OTel saturé ──► memory_limiter, file, CPU, fichiers persistants
                                   │
                                   ▼
                     corriger la source avant d'ajouter du CPU/RAM
```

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

### 8.2.1 Ce que coûte vraiment une suppression de label ou de métrique

La différence entre filtrer à la source et filtrer avec `metric_relabel_configs` est une différence de moment. À la source, l'exportateur n'émet pas la métrique ou le label : le réseau, le parsing, la mémoire de scrape et l'ingestion baissent tous ensemble. Dans `metric_relabel_configs`, Prometheus a déjà reçu et parsé le texte Prometheus, puis supprime l'échantillon avant de l'écrire ; on économise le stockage et la cardinalité en mémoire, pas la bande passante ni le coût de parsing. Pour un exportateur qui expose 20 000 séries dont 18 000 inutiles, le relabeling central est rapide à déployer et à faire évoluer, mais il ne dispense pas de réduire la source quand le scrape lui-même devient trop lourd.

La suppression d'un label peut casser une jointure sans produire d'erreur visible. Par exemple, une règle qui fait `rate(http_requests_total[5m]) * on(instance) group_left(team) service_info` renvoie un résultat vide si `instance` a été supprimé, et une alerte `sum(rate(...)) == 0` ne se déclenche pas si la série a disparu : elle ne voit pas un zéro, elle ne voit rien. Les dashboards affichent « No data » au lieu d'une erreur, ce qui peut passer pour une absence de trafic. Ajoutez des alertes sur `absent()` pour les signaux critiques, testez les règles avec `promtool test rules`, et vérifiez les dashboard et alertes qui référencent le label avant de le retirer. Rappelez-vous aussi que les anciennes séries restent en mémoire et sur disque jusqu'à leur expiration ou la rétention : une suppression à l'ingestion soulage immédiatement les nouveaux échantillons, mais met des heures ou des jours à libérer la mémoire et le disque.

Le calcul de cardinalité se fait par produit, pas par intuition. Une métrique avec 3 services, 2 méthodes, 3 codes et 2 000 valeurs de `user_id` produit `3 × 2 × 3 × 2 000 = 36 000` séries ; à 3,5 Ko par série active, cela représente environ 126 Mo pour une seule métrique. Avec un million de valeurs de `user_id`, on atteint `3 × 2 × 3 × 1 000 000 = 18 millions` de séries théoriques, soit environ 63 Go de head avant même les buckets et les autres métriques : le processus meurt bien avant d'avoir tout stocké. Pour les histogrammes, un histogramme à `N` bornes expose `N + 1` séries de bucket (le `+Inf` inclus) plus `_sum` et `_count`, soit `N + 3` séries par combinaison de labels ; passer de 14 à 7 bornes fait passer 17 séries à 10, soit environ 41 % de séries en moins. Attention toutefois : modifier les bornes change les quantiles calculés et peut créer une transition visible sur les périodes qui chevauchent l'ancien et le nouveau découpage. Choisissez les bornes autour des seuils du SLO, gardez le bucket `+Inf`, et ne retirez jamais un label sans avoir vérifié ses consommateurs dans les règles, les jointures et les dashboards.

> **En production — hedge fund** : une explosion de cardinalité pendant l'ouverture des marchés peut saturer le TSDB au moment où les dashboards de risque sont consultés. Plafonnez les séries par équipe et par métrique, testez les nouveaux labels en préproduction avec un volume réaliste, et gardez une alerte sur `head_series` et sur la profondeur de file remote write. Ne supprimez jamais un label de jointure sans avoir testé les règles et alertes qui l'utilisent.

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

### 8.3.1 Dimensionner la mémoire, les files et les passerelles OTel

Pour Prometheus, la mémoire du head block est le poste le plus sensible : 1 million de séries à 3,5 Ko pèsent environ 3,5 Go, avant les buffers de requête, la compaction et le surcoût du runtime. Un nœud conçu pour 2 millions de séries doit donc prévoir bien plus que 7 Go de limite conteneur, et un OOMKill pendant une requête lourde coûte un redémarrage et un rejeu de WAL. Le disque a un piège analogue avec le remote write : quand le backend ralentit, les échantillons restent dans le WAL et la file d'envoi même si les vieux blocs sont supprimés par la rétention. Avec 1 million de séries scrapées toutes les 15 s, le débit est de 66 667 échantillons par seconde ; si le backend n'accepte que 20 000 échantillons par seconde, l'arriéré augmente de 46 667 par seconde. Une file de 5 millions d'échantillons se remplit en 107 secondes, et la métrique `queue_highest_sent_timestamp_seconds` retarde alors de plusieurs minutes. Augmenter la file sans bornes ne résout rien : cela retarde la détection de la perte et consomme la mémoire.

Pour l'OpenTelemetry Collector, `memory_limiter` avec `limit_mib: 1024` et `spike_limit_mib: 256` fixe une limite souple autour de 768 Mio et une limite dure à 1 024 Mio ; la limite du conteneur doit rester au-dessus de 1 024 Mio pour laisser de la marge au runtime et éviter l'OOMKill avant le déclenchement du limiteur. Le processeur `batch` garde les données en mémoire jusqu'à 8 192 éléments ou 5 secondes, et une file de 5 000 lots peut retenir beaucoup de données en cas de panne aval ; `max_elapsed_time: 300s` plafonne les retries puis abandonne les données, ce qui est préférable à une croissance infinie mais doit être alerté. Vérifiez les métriques de refus et de perte, et activez une file persistante si la survie à un redémarrage est exigée.

Le `tail_sampling` a une contrainte d'architecture : il doit voir tous les spans d'une trace pour décider. Sur une passerelle OTel unique, cela se dimensionne facilement ; sur plusieurs réplicas derrière un load balancer naïf, les spans d'une même trace sont dispersés et chaque réplica décide sur un fragment, ce qui produit des traces incomplètes ou des décisions incohérentes. Utilisez un exportateur de type load balancing qui route par `trace_id`, ou une seule passerelle avec suffisamment de mémoire. Le tampon de décision se chiffre : à 5 000 traces par seconde, 20 spans de 500 octets et 30 secondes d'attente, il faut environ `5 000 × 30 × 20 × 500 = 1,5 Go` avant même le surcoût Go. Pour Loki et Tempo, les limites d'ingestion, la taille des chunks et la longueur maximale des requêtes protègent le backend ; un tenant qui interroge 30 jours de logs sans filtre peut monopoliser les queriers même si son volume ingéré est faible.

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

### 8.4.1 Coût d'une requête, recording rules et méthode de test

Une fenêtre `rate(...[5m])` avec un scrape de 15 s contient environ 20 points par série ; une fenêtre `[1m]` n'en contient que 4 et peut produire des trous ou des variations si un scrape est manqué, tandis que `[1h]` en contient 240 et multiplie le travail par 12. La règle pratique est de choisir une fenêtre d'au moins quatre intervalles de scrape, et d'utiliser `$__rate_interval` côté Grafana pour que la fenêtre s'adapte au pas du graphique. Pour les quantiles, agrégez toujours les buckets par `le` avant `histogram_quantile` ; pour les ratios, agrégez numérateur et dénominateur séparément. Un panneau qui renvoie 5 000 séries au navigateur coûte aussi cher à rendre qu'à interroger : agrégation par service, route ou code, et `max_data_points` bornent la charge.

Les recording rules déplacent ce calcul hors des requêtes interactives. Par exemple :

```yaml
groups:
  - name: http
    interval: 30s
    rules:
      - record: service:http_errors:ratio5m
        expr: |
          sum by (service) (rate(http_requests_total{code=~"5.."}[5m]))
          /
          sum by (service) (rate(http_requests_total[5m]))
```

Le dashboard lit alors une série agrégée par service au lieu de recalculer le ratio sur toutes les instances, et plusieurs panneaux ou alertes partagent le même résultat. Le prix est une latence d'évaluation (ici jusqu'à 30 s) et une série enregistrée supplémentaire par label : n'enregistrez pas une règle dont personne ne lit le résultat, et vérifiez qu'elle n'explose pas la cardinalité par un `by (...)` trop fin. Une règle en échec rend la série absente ou obsolète sans casser le dashboard ; surveillez les évaluations échouées et le temps d'évaluation.

Testez avec le corpus de requêtes réel des dashboards, pas avec trois requêtes de démonstration : rejouez les panneaux, les règles et les alertes sur une copie de données ou un environnement de charge, mesurez latence p95/p99, CPU, mémoire et séries scannées, puis comparez avant/après. Vérifiez aussi l'équivalence fonctionnelle (mêmes valeurs à la tolérance près pour les quantiles), déployez la recording rule avant de basculer les dashboards, et prévoyez un retour arrière. Une optimisation qui change discrètement un calcul de SLO ou de seuil d'alerte est un incident en préparation.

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

**Lecture pas à pas du script** : chaque métrique est décrite par les valeurs possibles de ses labels ; `series_count` multiplie les cardinalités, car chaque combinaison crée une série ; `total` additionne les trois métriques et `rows` identifie le label dominant. `fixed` copie la définition de `http_requests_total` puis retire `user_id` : la comparaison montre le poids d'un seul label à forte cardinalité. Le script suppose que les labels sont indépendants et ne modèle pas les buckets d'histogramme ni les séries désactivées ; remplacez les listes par vos valeurs réelles ou par les résultats de `count by (__name__)`.

**Travail demandé** :

1. Identifiez la métrique dominante et le label responsable. Que se passe-t-il si `user_id` a 1 million de valeurs ?
2. Proposez une refonte : quel label garder, où déplacer l'identifiant utilisateur, comment conserver la capacité de diagnostic ?
3. Écrivez les requêtes PromQL d'audit : top 10 des métriques par nombre de séries, top 10 des labels cardinaux, séries ajoutées par cible sur 1 heure.
4. Choisissez trois réglages de tuning (scrape, buckets, rétention, file remote write, batch OTel) et estimez leur impact sur le disque, la mémoire et la latence. Comment vérifiez-vous l'impact après déploiement ?
5. Rédigez un plan de migration en trois étapes avec rollback et métriques de succès.

**Résultat attendu** (modèle ci-dessus) : `series_totales=37684` ; `http_requests_total` domine avec 36 000 séries à cause de `user_id` (2 000 × 3 × 2 × 3), devant `container_cpu_usage_seconds_total` (1 600 séries) et `http_request_duration_seconds_bucket` (84 séries) ; après suppression de `user_id`, `series_apres_suppression_user_id=1702` et `reduction=95.5%`. Remplacez ces valeurs par vos données réelles : l'ordre de grandeur et la méthode priment.

> **Erreur de débutant** : supprimer un label ou une métrique sans vérifier ses consommateurs, puis interpréter un « No data » comme une absence de trafic. Ajoutez des alertes `absent()`, testez les règles avec `promtool`, et comparez les indicateurs avant/après sur une période de référence.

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

### Prérequis et vocabulaire

**Prérequis** : modules 3, 4 et 8, notions d'authentification, d'autorisation, de TLS et de chiffrement, savoir lire un script Python simple. Le vocabulaire juridique est présenté comme un repère d'ingénierie, pas comme un avis légal.

| Terme | Définition simple | Pourquoi il compte en exploitation |
|---|---|---|
| **Actif d'observabilité** | Données, secrets, règles, silences, identités et topologie | La plateforme lit et écrit dans le système : c'est une cible critique |
| **Authentification / autorisation** | Prouver l'identité / décider ce qu'elle peut faire | Un collecteur compromis peut injecter des métriques ou lire des logs |
| **RBAC** | Rôles et permissions par équipe, environnement et type de donnée | Sépare lecture, écriture de règles, administration et logs sensibles |
| **mTLS** | TLS mutuel entre collecteurs et backend | Protège la chaîne de collecte et limite l'usurpation de service |
| **Multi-tenant** | Isolation logique ou physique entre équipes ou clients | Une requête mal filtrée peut lire les données d'un autre tenant |
| **`X-Scope-OrgID`** | En-tête de tenant utilisé par Loki/Mimir et similaires | Doit être imposé par un proxy authentifié, jamais par le client |
| **Redaction / DLP** | Suppression ou masquage des secrets et données personnelles | À appliquer dans le SDK, le collecteur et le backend |
| **Donnée personnelle / PII** | Information relative à une personne identifiable | Les logs, traces et profils sont souvent des copies non maîtrisées |
| **Catalogue de signaux** | Inventaire des signaux avec propriétaire, classification, rétention et consommateurs | Permet de supprimer sans casser et de répondre en audit |
| **Rétention / gel légal** | Durée de conservation / obligation de conserver certaines preuves | La rétention est un arbitrage entre coût, conformité et investigation |
| **Journal d'audit** | Trace durable de qui a fait quoi, quand et sur quelle ressource | Doit être séparé, protégé et testé, pas noyé dans les logs applicatifs |
| **Showback / chargeback** | Informer ou refacturer les coûts par équipe | Crée l'incitation à réduire le gaspillage sans cacher la télémétrie |
| **Coût unitaire** | Coût par transaction, requête, utilisateur ou service | Relie la facture à la valeur et détecte les dérives de cardinalité |
| **Budget / quota** | Plafond financier ou limite d'ingestion par équipe ou tenant | Protège d'un voisin bruyant et d'un jeton compromis |
| **SBOM / CVE** | Inventaire des composants / vulnérabilités connues | Collecteurs, exporters, Grafana et plugins ont leurs propres failles |

### 9.0.1 Menaces, actifs et chaîne de confiance

Une plateforme d'observabilité cumule deux pouvoirs : elle **lit** une grande partie du système (logs applicatifs, traces, topologie, identités, parfois secrets) et elle **écrit** dans le système de décision (métriques, règles, routage, silences). Un attaquant qui obtient un jeton de collecteur peut injecter des métriques falsifiées, faire exploser la cardinalité pour saturer la plateforme, ou ajouter des logs contenant des données sensibles ; un attaquant qui atteint Grafana ou Loki peut lire les données de plusieurs équipes, voire exfiltrer les identifiants de sources de données. Un attaquant qui obtient Alertmanager peut créer un silence pour masquer une attaque, et un accès en écriture aux règles peut supprimer l'alerte qui l'aurait détectée. La plateforme doit donc être dans le modèle de menaces et dans le plan de réponse à incident, pas considérée comme un simple outillage interne.

Les actifs à protéger sont les données brutes (messages de logs, attributs de traces, profils), les secrets et jetons, les configurations de règles et de routage, les silences, les identifiants et rôles, les journaux d'audit et la topologie. Les menaces combinent des acteurs externes (interface ou API exposée, CVE d'un composant, SSRF via une fonction de récupération d'URL), des acteurs internes (accès trop large, comptes partagés, exports non contrôlés), des charges compromises (application avec jeton de push), la chaîne d'approvisionnement (plugins de dashboard, collecteurs, exportateurs) et des erreurs ordinaires (log de debug avec un jeton, attribut `Authorization` dans une trace, bucket de stockage public). La chaîne de confiance va du SDK dans l'application au stockage et aux utilisateurs ; chaque maillon doit authentifier, limiter et journaliser, sinon le maillon le plus faible définit le risque global.

```text
Application / SDK ──► Agent / collecteur ──► Passerelle ──► Stockage ──► Requêtes / alertes
      │                     │                    │              │              │
  redaction             mTLS, jeton          mTLS, quotas   chiffrement     RBAC, OIDC
  pas de secret         limites, file       tenant validé   rétention       audit des accès
      │                     │                    │              │              │
      └─────────────────────┴────────────────────┴──────────────┴──────────────┘
                  un seul maillon sans contrôle suffit à exposer tout le pipeline
```

Les flux humains (Grafana, API, Alertmanager) et les flux machines (collecteurs, remote write, requête fédérée) doivent avoir des identités distinctes et des permissions minimales.

## 9.1 Sécuriser le pipeline

**Authentification et autorisation** : n'exposez jamais Prometheus, Alertmanager, Grafana, Loki, Tempo ou un collecteur sans authentification sur Internet. Utilisez OIDC/SSO pour les humains, des rôles RBAC par équipe, par environnement et par type de données, et des comptes de service à privilèges minimaux pour les machines. Séparez les rôles de lecture, d'écriture de règles, d'administration et d'exploration de logs sensibles. Activez l'authentification mutuelle TLS (mTLS) entre collecteurs et backend, ou au minimum TLS avec jetons à rotation courte stockés dans un gestionnaire de secrets, jamais dans un fichier YAML versionné.

**Surface d'attaque** : les exportateurs et les endpoints `/metrics` peuvent fuiter des informations (versions, noms internes, chemins, variables d'environnement). Restreignez l'accès réseau, utilisez des NetworkPolicies, des principes de moindre privilège Kubernetes (service accounts dédiés, pas de `cluster-admin` pour un collecteur), et n'exposez pas les ports d'administration du collecteur. Un collecteur qui reçoit des données OTLP doit être authentifié, limité en taille de message et en débit, et protégé contre les attributs malformés. Mettez à jour les composants : les collecteurs, Grafana, Prometheus et les bibliothèques d'instrumentation ont des CVE régulières ; intégrez-les à votre gestion de vulnérabilités et produisez un SBOM si nécessaire.

**Protection des données** : classez les données avant de les collecter. Les logs et traces ne doivent pas contenir de mots de passe, jetons, numéros de carte, données de santé ou identifiants personnels inutiles. Appliquez une **redaction** à la source (filtres de logs, processeurs OTel `attributes`/`redaction`, masquage dans les bibliothèques), puis une défense en profondeur côté backend. Chiffrez au repos et en transit, gérez les clés (KMS/HSM), et limitez la rétention des données sensibles. Les **exemplaires** et les **profils** peuvent révéler des noms de fonctions, des chemins ou des requêtes : traitez-les avec la même rigueur.

**Multi-tenant** : isolez les données par tenant ou par équipe avec des labels et des politiques d'accès, mais vérifiez que l'isolation est réellement appliquée côté requêtes et côté stockage. Les limites par tenant (séries, ingestion, requêtes, rétention) protègent la plateforme contre un voisin bruyant et contre une facture incontrôlée. Auditez les accès et les exportations de données ; journalisez les changements de règles, de dashboards et de silences.

### 9.1.1 Où la redaction et l'isolation échouent en pratique

La redaction par expression régulière sur un message brut donne un faux sentiment de sécurité. Un filtre qui masque `password=...` rate le JSON `"password": "..."`, les valeurs encodées en URL ou en base64, les majuscules, les cookies, les en-têtes `Authorization`, les jetons dans un paramètre de requête et les littéraux dans `db.statement`. Les erreurs et traces de pile recopient parfois la requête complète ou le corps de la réponse. La bonne approche est d'abord structurelle : ne journalisez pas les corps sensibles, utilisez une liste blanche de champs autorisés, masquez ou hachez les identifiants, tronquez les chaînes longues, et appliquez la redaction dans le SDK, dans le collecteur et dans le backend. Ajoutez des tests avec des faux secrets canaris en intégration et vérifiez qu'ils n'apparaissent ni dans le stockage ni dans les dashboards ; un test qui ne couvre que le format JSON standard ne suffit pas. Côté RUM, l'URL est collectée avant le backend : retirez jetons et paramètres personnels dans le navigateur et évitez de vous reposer sur une rétention courte.

L'isolation multi-tenant se joue sur les en-têtes et les requêtes. Dans Loki ou Mimir, l'en-tête de tenant (`X-Scope-OrgID` ou équivalent) doit être imposé par un proxy authentifié et jamais accepté tel quel depuis le client, sinon un utilisateur choisit le tenant qu'il veut lire. Prometheus mono-instance n'offre pas de multi-tenant natif : des équipes qui partagent la même instance peuvent lire toutes les séries, et les règles d'alerte d'une équipe peuvent viser les séries d'une autre. Séparez les instances, utilisez un backend multi-tenant avec authentification par tenant, ou isolez au moins les environnements. Les limites par tenant ne sont pas seulement une question de coût : elles protègent les voisins d'une explosion de cardinalité et bornent l'impact d'un jeton compromis. Testez l'isolation avec deux comptes de deux équipes : une requête de l'un ne doit pas voir les données de l'autre, même en connaissant l'URL ou un nom de service.

Une fuite de jeton de collecteur se traite comme un incident de sécurité : révoquer et faire tourner le jeton, identifier la fenêtre d'exposition, chercher les anomalies d'ingestion (nouvelles métriques, labels inattendus, pic de séries, volume de logs anormal), vérifier les accès et les exports, puis conserver les preuves. Ne stockez pas ces jetons dans un ConfigMap ou un fichier YAML versionné, même avec une variable d'environnement en apparence ; utilisez un gestionnaire de secrets, des identités de charge de travail et des rotations courtes. Pour les humains, évitez les comptes d'administration partagés : le MFA, le SSO et les rôles distincts (lecture, écriture de règles, administration, exploration de logs sensibles) permettent de savoir qui a fait quoi. Restreignez aussi l'interface Grafana (accès anonyme, mode développement, plugins non maîtrisés) et le réseau des collecteurs : une route ouverte vers le endpoint de métadonnées cloud suffit à transformer un outil d'observabilité en rebond.

> **En production — hedge fund** : les logs de trading, les identifiants de contrepartie et les traces de décision peuvent révéler des positions ou des stratégies. Classez ces signaux comme restreints, masquez-les à la source, isolez les environnements de production et de recherche, et testez la révocation d'un jeton de collecteur comme un incident de sécurité. Un accès en lecture au mauvais tableau de bord peut être une fuite de données réglementée.

## 9.2 Gouvernance, conformité et cycle de vie

Un **catalogue de signaux** (data catalog) documente pour chaque métrique, log ou trace : propriétaire, description, classification, source, rétention, consommateurs, SLO associés. Il réduit les doublons, facilite les revues de coût et permet de savoir quoi supprimer sans casser un dashboard. Les labels de coût et d'ownership doivent être cohérents : `team`, `service`, `env`, `cost_center` si nécessaire, sans créer une cardinalité inutile.

La **politique de rétention** découle des obligations légales, des besoins d'investigation et du coût. Distinguez les données opérationnelles (courtes), les données d'audit (souvent longues et immuables), les données de sécurité (rétention spécifique) et les agrégats de capacité (longue durée). Documentez les durées, les mécanismes de suppression et les procédures d'export. Vérifiez la conformité au RGPD et aux autres régimes applicables : base légale, minimisation, droits des personnes, contrats de sous-traitance, transferts hors UE, résidence des données, journaux d'accès. Pour un SaaS, vérifiez les sous-traitants, les certifications, les clauses de sortie et la localisation des sauvegardes.

Les **revues d'accès** périodiques, la séparation des environnements, la revue des changements de règles d'alerte et de silences, et la gestion des secrets font partie du contrôle interne. Les silences Alertmanager doivent être tracés (auteur, motif, expiration) ; les règles d'alerte et les dashboards doivent être versionnés et revus comme du code. Prévoyez un processus de réponse à incident de sécurité pour la plateforme elle-même : que faire si un jeton de collecteur fuit, si un tableau de bord expose des données, si un exportateur est compromis ?

### 9.2.1 Catalogue, rétention et preuves : rendre la politique exécutable

Un catalogue de signaux utile n'est pas un inventaire exhaustif de toutes les métriques, c'est un contrat vivant : propriétaire, classification, source, pipeline, consommateurs, rétention, SLO associés, date de dernière revue. Il permet de répondre en quelques minutes à « qui reçoit ces données ? », « que puis-je supprimer sans casser une alerte ? » et « où sont-elles stockées ? ». La classification doit être concrète et testée sur les pipelines : une donnée classée « restreinte » ne doit pas atterrir dans le même index que les logs de debug de tous les tenants. Voici une matrice indicative à adapter aux obligations applicables, en distinguant les données opérationnelles, de sécurité et d'audit :

| Type de donnée | Exemple | Contrôle principal | Rétention indicative |
|---|---|---|---|
| Logs opérationnels | erreurs applicatives, requêtes HTTP | accès par équipe, redaction à la source | 14 à 30 jours |
| Logs d'audit | qui a modifié une règle, un rôle, un silence | stockage séparé, immuable, accès restreint | selon obligation légale ou contractuelle |
| Traces et attributs | spans, paramètres expurgés | échantillonnage, redaction, rétention courte | 7 à 14 jours |
| Métriques agrégées | compteurs par service et route | labels peu cardinaux, pas de PII | 13 mois ou selon capacité |
| Profils | piles d'appels, symboles | accès restreint, agrégation | quelques jours à quelques semaines |

Les durées ci-dessus sont des ordres de grandeur d'ingénierie, pas une décision juridique : le RGPD et les régimes sectoriels imposent base légale, minimisation, finalité, information des personnes et parfois une analyse d'impact lorsque la surveillance est systématique. Les droits des personnes (accès, effacement) peuvent concerner des identifiants présents dans des logs ou des traces, y compris chez des sous-traitants et dans des sauvegardes ; prévoyez une procédure de recherche et de suppression, ou mieux, minimisez les identifiants à la source pour ne pas avoir à les chercher partout. Vérifiez aussi les contrats de sous-traitance, la localisation des données et la sortie de contrat.

La conformité se prouve par des traces durables : revues d'accès datées, journaux de changements de règles et de silences, preuves que la rétention est réellement appliquée (une requête sur une période ancienne ne renvoie plus rien), tests de restauration, procédure de gestion des exceptions et de gel légal. Un journal d'audit stocké dans le même espace que les logs applicatifs, avec une rétention de sept jours et un accès administrateur, ne prouve rien face à un incident. Séparez les journaux d'audit, contrôlez leur immutabilité et testez l'accès de moindre privilège ; incluez dans la revue les silences prolongés, les règles désactivées et les comptes de secours.

## 9.3 FinOps de l'observabilité

Les principaux postes de coût sont l'ingestion, le stockage, les requêtes, les licences par siège ou par hôte et le temps d'exploitation. Les leviers techniques : réduire la cardinalité, ajuster la rétention, échantillonner logs et traces, utiliser des paliers de stockage (chaud/froid), compresser, dédupliquer, supprimer les données non consultées, choisir des résolutions adaptées et éviter les dashboards qui interrogent des plages inutiles. Les leviers organisationnels : facturation interne (chargeback) ou refacturation (showback), budgets par équipe, revue mensuelle des coûts, critères d'acceptation des nouvelles métriques et logs, formation des développeurs.

Définissez des **indicateurs** : coût par service, coût par requête ou par transaction, coût par utilisateur, coût par GB ingéré, coût par série active, pourcentage du budget, prévision à 3 mois. Comparez ces indicateurs à la valeur : réduction du MTTR, incidents évités, satisfaction des équipes, conformité. Un coût qui augmente avec le trafic peut être sain si le coût par transaction diminue ; un coût qui augmente plus vite que le trafic signale une dérive de cardinalité, de rétention ou de mauvaise configuration.

Le **budget** doit être un garde-fou, pas une surprise. Alertes de dépassement (50 %, 80 %, 100 %), revue des pics, contrôle des environnements de test (souvent oubliés), expiration des données de debug, et négociation des engagements si le volume est prévisible. Attention aux effets de bord : couper la rétention des logs d'audit peut créer un risque de conformité ; réduire l'échantillonnage des traces peut augmenter le MTTR. Arbitrez explicitement avec les parties prenantes.

### 9.3.1 Calculer, allouer et prévoir le coût sans casser la fiabilité

Un modèle de coût lisible sépare l'ingestion, le stockage, les requêtes, les licences ou sièges et le temps d'exploitation. Illustrons avec une facture mensuelle de 12 000 USD répartie en ingestion 6 600, stockage 1 440, traces 2 160, licences 1 200 et exploitation 600, pour 20 millions de transactions par mois. Le coût par transaction vaut `12 000 / 20 000 000 = 0,0006` USD, soit 0,60 USD pour 1 000 transactions. Si le trafic augmente de 30 % et la facture de 60 %, le coût par transaction devient `0,0006 × 1,60 / 1,30 = 0,000738` USD, soit environ +23 % : la hausse n'est pas seulement due au volume. De même, des logs à 500 Go par mois qui croissent de 15 % par mois atteignent `500 × 1,15^6 ≈ 1 157` Go au sixième mois, plus du double : une prévision à trois mois doit intégrer cette pente, pas seulement le mois courant.

```python
budgets = {
    "ingestion": 6600,
    "stockage": 1440,
    "traces": 2160,
    "licences": 1200,
    "exploitation": 600,
}
total = sum(budgets.values())
transactions = 20_000_000
print(f"total_mensuel={total} USD")
print(f"cout_par_transaction={total / transactions:.6f} USD")
for poste, montant in budgets.items():
    print(f"{poste}: {montant / total * 100:.1f}%")
logs_gb = 500
for _ in range(6):
    logs_gb *= 1.15
print(f"logs_mois_6={logs_gb:.0f} GB")
```

**Lecture pas à pas du script** : `budgets` ventile la facture mensuelle par poste ; `total` et `transactions` donnent le coût unitaire par transaction ; la boucle affiche la part de chaque poste ; `logs_gb` compose une croissance de 15 % par mois sur six mois. Le script ne modélise ni paliers de remise ni changement de rétention : c'est une base de discussion, pas une prévision. Remplacez les montants par votre facture et vérifiez que l'ingestion, le stockage et les requêtes sont bien séparés.

Pour allouer, utilisez des labels stables (`team`, `service`, `env`) et une règle de répartition documentée pour les coûts partagés (par exemple, la plateforme centrale répartie au prorata de l'ingestion ou des séries actives). Le **showback** informe les équipes sans les punir ; le **chargeback** impute réellement le coût et peut créer une incitation perverse à couper la télémétrie utile ou à cacher des données dans un autre compte. Quel que soit le mode, mesurez la part non attribuée : au-delà de 5 ou 10 %, les décisions d'optimisation deviennent difficiles. Rendez visible, pour chaque équipe, son top 5 des métriques par séries, des services par Go de logs et des traces par volume, avec le propriétaire et la dernière utilisation.

Attention aux leviers qui ne réduisent pas ce qu'on croit. Diminuer la rétention de 30 à 7 jours ne réduit pas la facture d'ingestion, seulement la part de stockage des logs concernés ; déplacer vers le stockage froid réduit le stockage mais rallonge les requêtes d'incident. Réduire uniformément l'échantillonnage des traces économise le volume mais peut supprimer précisément les traces d'erreur : préférez un échantillonnage en queue qui conserve les erreurs et les requêtes lentes. Un double agent de collecte, un dashboard qui interroge 30 jours toutes les 10 secondes ou des index de logs non consultés coûtent sans créer de valeur ; inversement, supprimer les journaux d'audit ou les traces d'incident pour tenir un budget transfère le coût vers le risque et la conformité. Fixez des budgets prévisionnels avec alertes à 50, 80 et 100 %, des quotas pour les environnements de test, un processus d'approbation pour les nouveaux signaux à forte cardinalité, et une revue mensuelle qui vérifie à la fois la facture et les indicateurs de fiabilité (MTTR, couverture des alertes, incidents liés à un manque de visibilité).

> **Erreur de débutant** : couper la rétention ou l'échantillonnage uniformément pour tenir un budget, sans vérifier ce qui disparaît. Réduisez d'abord les signaux jamais consultés et la cardinalité inutile ; puis échantillonnez les succès, jamais les erreurs, et mesurez l'effet sur le MTTR et la conformité.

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

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 9, notions de SLO, de budget d'erreur et de postmortem, savoir lire un tableau d'indicateurs. L'atelier est un exercice de rédaction et de priorisation, sans code.

| Terme | Définition simple | Pourquoi il compte en exploitation |
|---|---|---|
| **Incident** | Situation où le service ne remplit plus son SLO ou qu'un risque significatif apparaît | Se déclare selon l'impact, pas selon le nombre d'alertes |
| **Sévérité (SEV1–SEV4)** | Échelle d'impact et d'urgence | Déclenche les rôles, la communication et le postmortem requis |
| **MTTD / MTTA / MTTR** | Temps de détection / de prise en charge / de rétablissement | Mesures séparées pour savoir où le processus perd du temps |
| **Commandant d'incident** | Coordonne, décide, protège l'équipe ; ne débogue pas forcément | Évite le tunnel et les décisions contradictoires |
| **Scribe / communication** | Note chronologie et décisions / informe les parties prenantes | Garde une trace fiable et évite les promesses intenables |
| **Postmortem sans blâme** | Analyse système des causes contributives et actions | Sans blâme ne signifie pas sans responsabilité de corriger |
| **Cause contributive** | Condition système qui a rendu l'incident possible ou plus grave | Remplacer « X a oublié » par le garde-fou qui manquait |
| **Action corrective** | Changement avec propriétaire, échéance et test de vérification | Une action sans suivi est la première cause de récidive |
| **Game day** | Exercice de réponse à incident dans un cadre contrôlé | Révèle runbooks obsolètes, alertes manquantes et dépendances cachées |
| **Chaos engineering** | Perturbation contrôlée pour tester une hypothèse de résilience | Exige périmètre, garde-fous, bouton d'arrêt et indicateurs |
| **Canari** | Déploiement progressif sur une petite part du trafic | Doit avoir un volume minimal et une comparaison contemporaine |
| **Capacité / headroom** | Marge avant saturation et délai de provisionnement | Un système sain à charge nominale peut échouer à 3× |
| **Toil** | Travail manuel, répétitif, automatisable, sans valeur durable | Se mesure en heures et se réduit par automatisation bornée |
| **Maturité** | Capacité à détecter, rétablir, apprendre et réduire le toil | Sert à choisir le prochain maillon faible, pas à classer les équipes |
| **Récidive** | Retour d'un incident de même cause | Meilleur indicateur de l'efficacité réelle des actions |

### 10.0.1 Boucles de décision, incentives et limites des indicateurs

Le SRE fonctionne par boucles : définir un SLO, mesurer, alerter, agir, apprendre d'un incident, modifier le système, puis vérifier que le changement a amélioré la fiabilité. Une équipe qui installe Prometheus mais ne relie jamais une alerte à une action, un budget à une décision de livraison ou un postmortem à une correction reste dans le monitoring descriptif. Le budget d'erreur n'a de valeur que si la politique est connue et appliquée par le produit et la direction : sans engagement, il devient un chiffre que l'on affiche jusqu'à ce qu'une échéance commerciale le contourne. Écrivez la politique avant d'en avoir besoin, avec les exceptions (sécurité, obligation légale, correction critique) et la façon de les documenter.

Les incentives comptent autant que les outils. Si seuls les lancements sont valorisés et que la fiabilité n'apparaît pas dans les objectifs, les équipes optimiseront le lancement. À l'inverse, un indicateur cible peut être détourné : viser zéro page pousse à supprimer les alertes plutôt qu'à améliorer le service, viser un MTTR court peut conduire à requalifier les incidents ou à clore les tickets trop vite. Mesurez donc les résultats système (SLO, taux d'alertes actionnables, récidive) et non les individus, et acceptez qu'un bon système produise des signaux désagréables. Un modèle de maturité devient du théâtre s'il sert à classer les équipes ou à justifier un achat ; il est utile quand il révèle le prochain maillon faible et les preuves qui manquent.

## 10.1 Incidents, astreinte et apprentissage

Un **incident** se déclare dès qu'un service ne remplit plus son SLO ou qu'un risque significatif apparaît. Définissez une échelle de gravité simple : par exemple SEV1 (impact majeur sur les utilisateurs ou la sécurité, communication direction), SEV2 (dégradation significative d'un service critique), SEV3 (impact limité ou contournement disponible), SEV4 (pas d'impact utilisateur, risque ou dette). Chaque niveau a un délai de prise en charge, un canal, des rôles et une obligation de communication ou de postmortem.

Les rôles pendant un incident : **commandant d'incident** (coordonne, décide, ne débogue pas nécessairement), **opérations** (investiguent et agissent), **communication** (informe les parties prenantes et les clients), **scribe** (chronologie et décisions). Pour un petit incident, une personne peut cumuler plusieurs rôles, mais la confusion des rôles dans un incident majeur ralentit tout le monde. Utilisez un canal unique, un document partagé et des mises à jour à intervalle régulier, même sans changement.

Le **postmortem sans blâme** décrit les faits, les causes contributives, les mécanismes de détection et de réponse, les ce-qui-a-bien-marché et les actions. Formulez les causes au niveau système : « l'alerte de latence n'a pas été configurée pour le nouveau service » plutôt que « X a oublié ». Chaque action a un propriétaire, une échéance et un critère de vérification ; les actions sans suivi sont la principale cause de répétition des incidents. Mesurez le temps entre l'incident et la clôture des actions, pas seulement le nombre de postmortems.

L'**astreinte** doit être soutenable : rotation, relève, escalade, accès, documentation, compensation ou reconnaissance, et limite du nombre de pages. Une astreinte qui épuise les équipes produit des erreurs, des départs et une culture de silence. Le droit de dire « l'alerte est mauvaise » doit être explicite : toute alerte non actionnable doit être corrigée ou supprimée lors de la revue d'astreinte.

```text
Détection (MTTD) ──► Prise en charge (MTTA) ──► Rétablissement (MTTR)
      │                      │                         │
 alerte / client        rôles activés             rollback / bascule
      │                      │                         │
      └──────────────────────┴─────────────────────────┘
                             │
                             ▼
              Postmortem : chronologie + causes contributives
                             │
                             ▼
              Actions datées, propriétaires, preuves de clôture
                             │
                             ▼
              Vérification en game day / test de non-régression
```

`MTTR` total = `MTTD + MTTA + temps de rétablissement` ; optimiser un seul terme sans mesurer les autres déplace souvent le problème. Un incident peut être clos techniquement avant la fin de la communication et du suivi des actions.

### 10.1.1 Chronologie, sévérité et qualité du postmortem

Chiffrons l'incident du contexte de l'atelier. Le déploiement a lieu à 13 h 55, les erreurs de paiement commencent à 14 h 00, la première alerte est vue à 14 h 12 (MTTD de 12 minutes), le commandant est désigné et le canal unique ouvert à 14 h 20, la décision de rollback est prise à 14 h 25 et le service revient à 14 h 45. L'impact total est de 45 minutes ; le temps de rétablissement après détection est de 33 minutes. Communications factuelles à 14 h 20, 14 h 35 et 14 h 45, avec impact, services touchés, mesures en cours et prochaine mise à jour, sans promesse de délai non tenable. Si le SLO porte sur le parcours paiement à 99,9 %, le budget mensuel est de 43,2 minutes : une panne totale de 45 minutes consomme `45 / 43,2 ≈ 104 %` du budget, avec un burn rate de 1 000 pendant la panne (`100 % / 0,1 %`). Si le SLO porte sur l'ensemble du site, l'impact est pondéré par la part des requêtes de paiement ; d'où l'importance de définir le périmètre du SLI avant de déclarer le budget épuisé.

La sévérité se déduit de l'impact et de l'urgence, pas du nombre d'alertes : un paiement indisponible pour tous les clients est SEV1 même s'il dure peu, avec rôles de commandant, opérations, communication et scribe ; une dégradation limitée avec contournement est SEV2 ou SEV3. Le commandant ne débogue pas : il déclare les hypothèses, timeboxe les pistes, décide du rollback et protège l'équipe de la pression externe. Le scribe note les horaires et les décisions, y compris les pistes abandonnées, car le postmortem a besoin de la chronologie réelle, pas d'une reconstruction romancée. Un incident sans canal unique ni rôle explicite produit des doublons d'effort et une communication contradictoire.

Le postmortem doit relier chaque cause contributive à une correction système : « la nouvelle route n'émettait pas de métrique d'erreur », « l'alerte surveillait le CPU et pas le taux d'échec », « le canary n'était pas activé », « le runbook de rollback utilisait l'ancien nom du service », « les actions du postmortem précédent n'ont jamais été suivies ». Une cause « X a oublié » est un arrêt de l'analyse : demandez quel garde-fou a manqué pour que l'oubli soit détecté ou impossible. Les actions doivent être peu nombreuses, priorisées, avec propriétaire, échéance et test de vérification ; suivez le taux d'actions clôturées dans les délais et la récidive, pas le nombre de documents. Un postmortem sans blâme n'exonère pas de la responsabilité de corriger le système : la confiance permet de déclarer une erreur tôt, la rigueur impose que les correctifs soient livrés.

## 10.2 Fiabilité proactive : game days, chaos, capacité, changements

La fiabilité ne s'améliore pas seulement en réagissant. Les **game days** font pratiquer la réponse à incident dans un cadre contrôlé : panne simulée, rôle de commandant, communication, utilisation des runbooks, chronologie. Ils révèlent les runbooks obsolètes, les alertes manquantes, les dépendances cachées et les problèmes de coordination. Commencez petit : un scénario, un environnement de test ou de préproduction, un objectif clair, un debrief.

Le **chaos engineering** introduit volontairement des perturbations contrôlées (latence réseau, perte de paquets, arrêt d'une instance, saturation CPU, erreur d'une dépendance) pour vérifier la résilience. Il exige un périmètre, une hypothèse, des garde-fous, une capacité d'arrêt, des métriques de succès et une analyse. Ne lancez pas de chaos en production sans maturité d'observabilité, sans budget d'erreur disponible et sans plan de rollback. Les outils (Chaos Mesh, Litmus, AWS Fault Injection Simulator, etc.) ne remplacent pas l'expérience de conception.

La **capacité** se planifie avec les tendances de trafic, les pics saisonniers, les lancements produit et les délais de provisionnement. Calculez la marge avant saturation, le temps de réponse à une hausse, les limites des dépendances (base, file, quota cloud, licences) et les modes de dégradation. Testez la montée en charge et documentez le comportement au-delà de la capacité prévue. Un système qui tient à 2× la charge nominale n'est pas forcément prêt pour un lancement à 5×.

La **gestion des changements** réduit les incidents : déploiements progressifs (canary, blue/green), feature flags, tests automatisés, rollback rapide, fenêtres de changement, séparation des changements d'infrastructure et de code, et observabilité immédiate après déploiement. Les déploiements sont une source majeure d'incidents : intégrer les événements de déploiement aux dashboards et comparer les SLO avant/après permet de détecter et d'annuler vite. Le changement n'est pas l'ennemi : l'ennemi est le changement non observé et non réversible.

### 10.2.1 Capacité, chaos et canaris : chiffrer les garde-fous

La planification de capacité se mène par goulot et pas par moyenne. À 1 000 requêtes par seconde et 200 ms de latence, 200 requêtes sont en cours ; lors d'une campagne à 3× (3 000 rps), il en faut 600. Huit instances avec 50 connexions chacune en offrent 400 : la base ou le pool sature avant le CPU, les files s'allongent et la latence dépasse le SLO alors que les dashboards CPU restent verts. Un test de charge doit monter jusqu'à 2 ou 3× le pic attendu, mesurer le p99, les erreurs, les files et la première ressource saturée, puis identifier le temps de provisionnement de cette ressource. À 60 % d'utilisation et une croissance de 10 % par mois, le seuil de 100 % arrive en `ln(100 / 60) / ln(1,10) ≈ 5,4` mois : si commander un nœud ou une base prend six semaines, il faut commencer maintenant. Une alerte de capacité doit donner le temps avant saturation, pas seulement un pourcentage : un disque à 80 % qui baisse ou reste stable est un ticket ; un disque qui se remplit en quatre heures est une page.

Un exercice de chaos se définit comme une expérience falsifiable : hypothèse (« si une zone tombe, le parcours paiement reste au-dessus de 99,5 % avec un p99 inférieur à 2 secondes »), périmètre (5 % du trafic, une zone, un fournisseur), indicateurs de l'état stationnaire, durée, conditions d'arrêt et retour arrière. Les garde-fous sont concrets : budget d'erreur disponible, absence de pic commercial, astreinte prévenue, bouton d'arrêt manuel testé, limite de dégâts (par exemple un seul service ou une seule zone), et surveillance du SLO du parcours. Commencez en préproduction ou sur un canari à faible trafic, puis augmentez. Un chaos mal borné peut provoquer une panne réelle : tuer des pods en boucle déclenche des retries en cascade, couper le DNS affecte le plan de contrôle, ou tester pendant une migration sature les connexions. Le chaos ne remplace pas la conception de la redondance ; il vérifie que les hypothèses de bascule et les procédures tiennent sous stress.

Le canari a lui aussi une taille d'échantillon. À 100 requêtes par seconde dont 5 % envoyées au canari, soit 5 rps pendant 15 minutes, on obtient `5 × 900 = 4 500` requêtes. Avec un taux d'erreur de base de 0,1 %, on attend 4,5 erreurs ; une régression à 1 % en produit 45, détectable ; une régression à 0,2 % en produit 9, difficile à distinguer de la variance. Pour détecter une fausse route subtile, allongez la durée, augmentez la part de trafic, ou testez par paliers avec des critères de burn rate plutôt qu'un simple seuil sur un compteur. Attention à comparer le canari à une base contemporaine (même heure, même mélange de clients) et non au trafic d'hier : une panne générale ou une charge saisonnière trompe la comparaison. Un rollback automatique sur un seuil de burn rate et un nombre minimal de requêtes protège la majorité des utilisateurs ; une durée de canari qui expose 5 % du trafic à une régression coûteuse doit être un choix explicite, arbitré avec le budget d'erreur.

> **En production — hedge fund** : les fenêtres de marché imposent des contraintes plus strictes que la moyenne : change freeze pendant l'ouverture, capacité testée pour les pics de volatilité, bascule vers un mode dégradé qui préserve l'exécution et le risque avant le confort. Un incident de place ou un fournisseur de données indisponible doit avoir un runbook testé, un propriétaire de la décision et un critère explicite d'arrêt des stratégies concernées.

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

### 10.3.1 Toil, indicateurs et feuille de route : éviter le théâtre de maturité

Le toil se chiffre avant de s'attaquer à l'automatisation. Quarante redémarrages manuels par semaine à 15 minutes valent 10 heures par semaine ; pour une équipe de six personnes à 40 heures, cela représente `10 / 240 ≈ 4,2 %` de la capacité, avant les autres tâches répétitives (relances, demandes d'accès, création de dashboards, renouvellement de certificats, recharges de données). Un script qui élimine ces 10 heures demande par exemple 40 heures de construction : le retour sur investissement est de 4 semaines (`40 / 10`), sans compter la maintenance. Mais une automatisation de redémarrage qui boucle sans limite peut aggraver une panne ou masquer une fuite mémoire : bornez le nombre de tentatives, ajoutez un backoff, un disjoncteur, une journalisation d'audit, une alerte en cas de répétition et un mode manuel. Automatisez d'abord les tâches à volume élevé, faible risque et résultat vérifiable ; gardez le jugement humain pour les actions irréversibles.

Choisissez peu d'indicateurs, avec une définition stable et une cible reliée à une décision. Un tableau de bord de maturité peut suivre le MTTD et le MTTR par sévérité, le nombre de pages par astreinte et la part d'alertes actionnables, le taux d'échec des changements, les actions de postmortem clôturées dans les délais, la récurrence des incidents et les heures de toil par équipe. Par exemple, passer de 12 à 3 minutes de MTTD, de 15 à 5 pages par semaine, de 55 à 85 % d'alertes actionnables et de 30 à 80 % d'actions clôturées à temps constitue un programme vérifiable. Évitez de fixer ces cibles par personne ou de les utiliser pour comparer des équipes aux périmètres différents ; faites évoluer les définitions quand la mesure change, et vérifiez que l'amélioration d'un chiffre ne dégrade pas un autre (supprimer des alertes peut faire baisser les pages et augmenter le MTTD).

Une feuille de route de six mois se construit à partir des preuves, pas des envies d'outils. Évaluez chaque domaine (observabilité, gestion d'incident, changements, capacité, sécurité et coût, apprentissage) avec des preuves concrètes : les SLO existent-ils et sont-ils utilisés ? les runbooks sont-ils testés ? les postmortems ont-ils des actions suivies ? les déploiements sont-ils réversibles ? les coûts sont-ils attribués ? Le niveau de maturité n'est pas un score à maximiser ; c'est un diagnostic pour choisir trois priorités à fort impact. Par exemple : 1) fiabiliser les SLO et les alertes actionnables, 2) déployer canari et rollback automatique sur les parcours critiques, 3) instaurer le suivi des actions de postmortem et réduire le toil de restauration. Chaque priorité a un propriétaire, un jalon à 1, 3 et 6 mois, un indicateur et un risque (charge de l'astreinte, migration en cours, pression produit, dette technique). Pour un monitoring legacy, migrez par coexistence et comparez les alertes avant de couper l'ancien ; un big-bang « lift and shift » transporte souvent les mauvaises alertes dans un outil plus cher. Mesurez l'issue (bruit, couverture, MTTR, coût, charge d'astreinte), pas le pourcentage de migration.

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

> **Erreur de débutant** : transformer le modèle de maturité en score à maximiser, ou automatiser une tâche avant de mesurer son volume et son risque. Un niveau supérieur qui supprime des alertes utiles, qui ignore les actions de postmortem ou qui augmente le toil de maintenance n'est pas une amélioration.

## 10.5 Quiz

1. Quels rôles sont utiles dans un incident majeur, et pourquoi séparer la coordination du débogage ?
2. Qu'est-ce qu'un game day et que révèle-t-il qu'un tableau de bord ne montre pas ?
3. Quels garde-fous avant un exercice de chaos en production ?
4. Comment mesurez-vous le toil et quelles tâches automatiser en premier ?
5. Pourquoi les actions de postmortem sans propriétaire ni échéance sont-elles presque toujours inutiles ?

> **À retenir**
> La maturité SRE se reconnaît à la capacité à **détecter vite, rétablir vite, apprendre et réduire le toil**. Les outils comptent, mais ce sont les boucles de décision — SLO, budget d'erreur, postmortem, revue d'astreinte, capacité, changement progressif — qui transforment une plateforme de monitoring en pratique de fiabilité durable.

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

Le p95 est une **estimation par interpolation linéaire** dans le bucket qui contient le rang 0,95 × total.
- Si le bucket est large, l'erreur augmente.
- Un summary calcule des quantiles côté client, mais les quantiles de plusieurs instances ne peuvent pas être agrégés correctement : il faut les moyenner ou les agréger approximativement, ce qui n'a pas le sens d'un quantile global.
- L'histogramme permet `sum by (le)` avant `histogram_quantile`, au prix d'une série par bucket.


## E.3 TP 3 — Dimensionnement et collecteur

**Résultats** : `series_actives=48200`, `echantillons_par_jour=277632000`, `disque_30j=17.7 GB`, `memoire_estimee=168.7 MB`, `scrape_samples_par_seconde=3213`, `alerte=ok`.

**Points clés** :

- Le disque estimé inclut 25 % de marge WAL/index et suppose 1,7 octet par échantillon compressé. En pratique, prévoyez 50 % de marge et mesurez sur vos données.
- Un pipeline OTel doit contenir au minimum `memory_limiter`, `batch`, une file bornée et des retries avec limites. L'exportateur ne doit jamais contenir de jeton en clair : utilisez `${env:...}` ou un gestionnaire de secrets.
- Le collecteur doit s'auto-surveiller : mémoire heap, taille de file, échecs d'envoi, refus du `memory_limiter`, latence d'export.
- Rétention proposée : métriques fines 15 jours dans Prometheus, agrégats 180 jours dans un stockage long terme ; logs 30 jours (audit selon obligation) ; traces 14 jours avec échantillonnage. Les paliers doivent être documentés et testés.

## E.4 TP 4 — Matrice de choix et TCO

**Résultats** : `self_hosted_mensuel=4110 USD`, `saas_mensuel=1570 USD`, `self_hosted_36m=147960 USD`, `saas_36m=56520 USD`, `ecart_36m=-91440 USD`, `decision=saaS`.

**Analyse**

- L'écart vient principalement des 0,25 ETP d'exploitation (2 250 USD/mois) et du stockage.
- Si l'équipe est déjà dédiée, si le volume est plus faible, ou si le SaaS augmente ses prix à l'ingestion, la conclusion peut changer.
- Une matrice de choix doit inclure des critères éliminatoires (conformité, SSO, résidence des données), des critères pondérés, un pilote sur données réelles et une stratégie de sortie.
- Les prix sont illustratifs : ne les utilisez pas comme devis.


## E.5 TP 5 — Trace et corrélation de logs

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


## E.6 TP 6 — Alertes et astreinte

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


## E.7 Atelier 7 — SLO de parcours « ajout au panier »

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


## E.8 Atelier 8 — Audit de cardinalité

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


## E.9 Atelier 9 — Sécurité, gouvernance et coût

**Réponse attendue**

- Analyse de menaces priorisée (fuite de données de paiement dans les logs, accès trop large à Grafana, collecteur compromis)
- Architecture avec OIDC, RBAC, mTLS, redaction à la source, séparation des logs d'audit, quotas par tenant
- Rétention opérationnelle courte, audit longue et immuable, agrégats de capacité longs
- Allocation des coûts par labels `team`, `service`, `env` et revue mensuelle.
- Cinq actions de réduction : supprimer `user_id` des métriques, échantillonner les traces hors erreurs, réduire la rétention des logs de debug, migrer les métriques anciennes vers un stockage froid, renégocier ou revoir l'architecture SaaS.
- Chaque action doit avoir un gain estimé, un risque et une vérification.


## E.10 Atelier 10 — Incident et maturité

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

3. **Six actions** : (a) canary + rollback automatique sur burn rate — équipe plateforme — 30 jours — 100 % des déploiements critiques :
    - (b) tests de calcul de taxe et sonde synthétique checkout — équipe checkout — 14 jours — sonde couvre 5 scénarios
    - (c) alerte SLO multi-fenêtres et groupement Alertmanager — SRE — 14 jours — MTTD < 3 min, < 10 notifications par incident
    - (d) mise à jour et test du runbook de rollback — équipe checkout — 7 jours — game day réussi
    - (e) politique de changement le vendredi et budget d'erreur — management + SRE — 30 jours — aucune modification non urgente sans canary
    - (f) suivi des actions de postmortem — SRE — immédiat — 100 % des actions avec propriétaire et échéance.

4. **Budget d'erreur** : si le budget est sain, le déploiement peut être autorisé avec canary et rollback :
    - S'il est épuisé ou si le burn rate est critique, les changements non urgents sont gelés.
    - Pour les trois prochains déploiements : canary 5 % → 25 % → 100 %, analyse automatique des erreurs/latence entre les paliers, rollback automatique si le burn rate dépasse le seuil, pas de déploiement majeur le vendredi sans astreinte renforcée.

5. **Astreinte** : mesurer le nombre de pages par garde, le taux d'alertes actionnables, le MTTA et le nombre de doublons par incident.
    - Game day : simuler une régression de taxe en préproduction, déclencher le runbook, mesurer MTTD/MTTR, vérifier la communication et le rollback, puis débriefer et mettre à jour les actions.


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

5. Erreur : `avg` moyenne des ratios par série sans pondération par le trafic :
    - Une instance à faible trafic pèse autant qu'une instance à fort trafic.
    - Calculer d'abord `sum(rate(errors)) / sum(rate(total))`, éventuellement `by (service)`, puis agréger si nécessaire.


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
