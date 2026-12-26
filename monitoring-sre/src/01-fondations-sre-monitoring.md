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
