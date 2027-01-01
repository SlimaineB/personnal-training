# Module 6 : Dashboards, alerting et astreinte

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> Un dashboard répond à une question pour un public ; une alerte déclenche une action précise avec un propriétaire, un runbook et un critère de fin. On page sur les symptômes et le burn rate, Alertmanager regroupe, route, inhibe et trace les silences, et l'astreinte reste soutenable grâce à des revues régulières et des postmortems dont les actions sont réellement suivies.

## 3. La construction mentale

![Carte du chapitre : Module 6 : Dashboards, alerting et astreinte](assets/parcours/06-dashboards-alerting-oncall.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **6.1 Concevoir un dashboard de décision**
- **6.2 Alertes actionnables et Alertmanager**
- **6.3 Astreinte soutenable, incident et postmortem**
- **6.4 Revue d'une alerte et pièges de l'astreinte**

## 4. Le mécanisme réel

### 6.1 Concevoir un dashboard de décision

Un **dashboard** est un outil de décision, pas une collection de graphiques. Il répond à une question précise pour un public précis : « le service est-il sain ? », « où est la latence ? », « ce déploiement a-t-il dégradé les erreurs ? ». La hiérarchie habituelle comporte trois niveaux : une vue synthétique (SLO, budget d'erreur, golden signals, incidents en cours), une vue de diagnostic par service ou parcours, et une vue détaillée (instances, ressources, files, bases de données). Mélanger les trois niveaux dans un même mur oblige l'œil à chercher l'information pendant un incident.

La première rangée doit tenir sur un écran et répondre en quelques secondes : disponibilité et budget d'erreur, débit, erreurs, latence, saturation, alertes actives, déploiements récents. Les liens de drilldown doivent conserver la variable de service et la plage temporelle ; perdre le filtre au clic oblige à refaire le tri. Les variables de tableau de bord (service, environnement, région) réduisent le nombre de dashboards à maintenir. Les dashboards sont du **code** : JSON ou configuration versionnée dans Git, revue et déployée par pipeline. Les modifications manuelles non tracées divergent entre environnements et disparaissent à la reconstruction.

Les distributions comptent plus que les moyennes. Sur 1 000 requêtes dont 950 à 100 ms et 50 à 3 s, la moyenne vaut `(950 × 0,1 + 50 × 3) / 1000 = 245 ms`, le p50 vaut 100 ms et le p95 vaut 3 s. Un p50 rassurant masque une queue lente, et une moyenne mélange deux populations. Un **heatmap** des buckets d'histogramme montre si la distribution est bimodale, si une route précise dérive ou si la latence a changé de mode après un déploiement. Pour limiter le nombre de séries affichées, agrège par `service`, `route` ou `code` plutôt que d'exposer des milliers de pods.

Le coût de lecture est réel. Trente panneaux rafraîchis toutes les cinq secondes sur vingt-quatre heures interrogent le moteur en continu. Un rafraîchissement à 30 ou 60 secondes et une plage par défaut d'une à six heures suffisent le plus souvent. Limitez `max_data_points`, pré-calculez les ratios avec des recording rules, affichez la fraîcheur des données et vérifiez qu'un panneau sans données affiche « pas de données » plutôt qu'un zéro trompeur. Un dashboard entièrement vert peut mentir par filtre : mauvaise variable d'environnement, division par un dénominateur vide, métrique absente. Testez le dashboard sur un incident connu en recette.

### 6.2 Alertes actionnables et Alertmanager

Une **alerte** est une demande d'action adressée à un humain. Chaque alerte doit avoir un **propriétaire**, une **sévérité**, un **runbook**, un lien vers un **dashboard filtré** et un **critère de résolution**. Une alerte qui ne conduit à aucune action doit être supprimée, transformée en ticket ou déplacée vers un tableau de bord de capacité. La **fatigue d'alerte** se mesure : nombre de pages par astreinte, proportion d'alertes sans action, temps d'acquittement, taux de faux positifs, pages nocturnes. Une astreinte réveillée plusieurs fois par nuit pour des causes non actionnables perd sa vigilance et rate les vraies alertes.

Les alertes primaires reposent sur des **symptômes** : taux d'erreur élevé, latence dégradée, parcours indisponible, budget d'erreur consommé trop vite, ou absence de données quand un heartbeat est attendu. Les alertes de **cause** (CPU, mémoire, redémarrage, disque) servent au diagnostic, à la capacité ou à l'avertissement ; elles ne réveillent que si elles annoncent une panne imminente et actionnable. Un disque à 85 % peut être un ticket ; un disque qui sera plein dans une heure est une page. Une règle de burn rate multi-fenêtres combine un seuil élevé sur une fenêtre courte et un seuil modéré sur une fenêtre longue, avec un ET logique et un garde-fou de volume. Pour un SLO de 99,9 %, un burn de 14,4 sur 5 minutes et 1 heure consomme environ 2 % du budget mensuel ; un seuil plus bas sur 6 heures et 24 heures attrape les dérives lentes. Les seuils se calculent à partir du budget et de la fenêtre, puis se testent sur l'historique.

**Alertmanager** reçoit les alertes de Prometheus et gère le **groupement**, le **routage**, l'**inhibition** et les **silences**. Le groupement (`group_by`) regroupe les alertes partageant des labels, par exemple `alertname` et `service`, pour qu'une panne multi-instances produise une notification plutôt que cinquante. Le routage est un arbre : la première route dont les matchers sont vrais l'emporte, sauf si elle porte `continue: true`. Une route large placée en premier avale donc les routes spécifiques ; les regex sont ancrées, donc `service=~"api"` ne correspond pas à `api-v2`. L'inhibition masque une alerte cible quand une source plus grave est active pour le même service, par exemple `ServiceDown` qui masque `HighLatency` et `HighErrorRate`. Les labels listés dans `equal` doivent exister des deux côtés et avoir la même valeur, sinon l'inhibition ne s'applique pas.

Les réglages temporels contrôlent le bruit et le rappel. `group_wait` retarde le premier envoi d'un nouveau groupe pour laisser d'autres alertes le rejoindre ; `group_interval` s'applique entre deux lots d'un groupe déjà notifié ; `repeat_interval` rappelle une alerte toujours active. Un `repeat_interval` court transforme une panne de deux heures en dizaines de rappels ; trop long, il laisse une panne sans rappel. Les **silences** doivent avoir une durée, un auteur, un motif et une date de fin : un silence permanent est une alerte supprimée que personne n'assume. En haute disponibilité, plusieurs instances Alertmanager partagent silences et journal de notifications par gossip ; un cluster mal appairé peut produire des doublons ou perdre un silence. Testez la chaîne complète avec `amtool check-config`, `amtool config routes test` et un webhook de test, y compris les cas limites (label manquant, silence expiré, source qui se résout avant la cible).

> **Piège : alerter sur la cause et oublier le volume.** Un CPU à 90 % sans impact utilisateur ne justifie pas une page ; une seule erreur sur dix requêtes crée un ratio énorme mais non significatif. Ajoutez un volume minimal et un garde-fou sur le dénominateur. Vérifiez aussi que le dénominateur inclut les timeouts et exclut les mêmes sondes de santé que le SLO.

### 6.3 Astreinte soutenable, incident et postmortem

Une **astreinte** est une organisation : rotation primaire et secondaire, passation, escalade, accès aux outils, documentation, budget de temps et reconnaissance. Une astreinte soutenable se pilote avec quelques ratios. Pour une équipe de six ingénieurs et quinze pages par semaine, cela fait 2,5 pages par personne et par semaine ; si 30 % tombent hors heures ouvrées, environ 4,5 pages nocturnes ou de week-end pour l'équipe. Si la moitié de ces pages ne conduit à aucune action, le bruit devient un risque : les gens coupent les notifications ou acquittent machinalement. Suivez le nombre de pages par rotation, la part d'alertes actionnables, le délai d'acquittement, le taux d'escalade et le temps passé sur incident. Fixez une cible de qualité, par exemple moins de cinq pages par semaine et plus de 80 % d'alertes actionnables, et corrigez les alertes qui la ratent lors de la revue d'astreinte.

La **passation** est un artefact court et daté : incidents ouverts, silences actifs avec leur expiration, risques connus, changements planifiés, actions de postmortem en retard et liens utiles. « Regarde Slack » n'est pas une passation. Pendant un incident majeur, définissez les rôles : un **commandant d'incident** qui coordonne, décide, timeboxe les hypothèses et protège l'équipe de la pression externe ; un **responsable communication** qui informe les parties prenantes ; des **opérations techniques** qui investiguent et agissent ; un **scribe** qui note la chronologie, les décisions et les pistes écartées. Un canal unique et des mises à jour factuelles à intervalle régulier (impact, services touchés, début, mesures en cours, prochaine mise à jour) évitent les promesses intenables et les doublons d'effort.

Le **postmortem sans blâme** analyse le système. Il contient un résumé, l'impact (utilisateurs, revenus, conformité), la chronologie, les causes contributives, ce qui a bien fonctionné, ce qui a manqué et des actions préventives avec propriétaire et échéance. Les causes contributives sont multiples : un déploiement, une configuration, une alerte manquante, une procédure ambiguë, une dépendance, une charge. Remplacez « X a oublié » par « aucun garde-fou n'a détecté que la nouvelle route n'émettait pas de métrique d'erreur ». Le postmortem sans blâme n'exonère pas de la responsabilité de corriger : la confiance permet de déclarer une erreur tôt, la rigueur impose que les correctifs soient livrés.

Le suivi se mesure : délai médian de clôture des actions, taux d'actions en retard, taux de récidive. Un postmortem dont les actions dorment six mois est un document décoratif. Les actions doivent être vérifiables (ajouter un test de règle d'alerte, publier un runbook testé, activer une analyse canari) et non des intentions. Un incident sans action est un incident qui se reproduira.

### 6.4 Revue d'une alerte et pièges de l'astreinte

La revue d'une alerte se fait avec une grille simple. Quel est le symptôme observé et quel impact utilisateur annonce-t-il ? Qui est propriétaire et qui est réveillé ? Existe-t-il un runbook avec des commandes testées, un dashboard filtré et un critère de résolution ? L'action attendue est-elle claire en moins d'une minute de lecture ? L'alerte s'est-elle déjà déclenchée sans action ? Les seuils et les fenêtres sont-ils justifiés par le budget d'erreur ou par l'historique ? Une alerte qui échoue à plusieurs de ces questions doit être corrigée, déclassée en ticket ou supprimée.

Les pièges de configuration sont fréquents. Un `repeat_interval` trop court noie l'astreinte ; trop long, il laisse une panne sans rappel. Une route trop large placée avant les autres masque les alertes spécifiques. Une inhibition fondée sur un label absent ne s'applique jamais. Un silence sans date de fin reste actif des mois. Un `group_by` trop fin empêche de regrouper les instances d'un même service. Un `group_by` trop large mélange des alertes sans rapport. Un receiver par défaut qui pointe vers une boîte non lue transforme l'alerting en théâtre. Testez les routes et les inhibitions avec des exemples réels avant de déployer.

La culture compte autant que la configuration. Une astreinte qui épuise les équipes produit des erreurs, des départs et une culture de silence. Le droit de dire « cette alerte est mauvaise » doit être explicite, et la revue d'astreinte doit déboucher sur des suppressions ou des corrections. Les pages nocturnes doivent être rares et justifiées par un impact réel. Les alertes de capacité et les tickets se traitent en heures ouvrées, pas à trois heures du matin. Enfin, les runbooks doivent être testés pendant les périodes calmes, pas découverts pendant l'incident.

## 5. L'application

**Objectifs du chapitre**

- Concevoir des dashboards hiérarchisés qui répondent à une question en quelques secondes.
- Écrire des alertes actionnables et configurer Alertmanager : routage, groupement, inhibition, silences et modèles.
- Mettre en place des alertes basées sur les SLO et le burn rate, avec une sévérité justifiée.
- Organiser l'astreinte, l'escalade, la gestion d'incident, les runbooks et les postmortems.
- Réaliser le TP 6 : simuler groupement, inhibition, routage et priorisation d'alertes.

**Mise en pratique guidée**

- **6.4 TP 6 : Règles d'alerte et simulation d'astreinte** — simuler le groupement, l'inhibition et le routage d'alertes, puis calculer une priorisation par burn rate.

## 6. La vérification

1. Quels éléments sont obligatoires dans une alerte actionnable ?
2. Quelle différence entre une alerte de symptôme et une alerte de cause ? Donnez un exemple de chaque.
3. À quoi servent `group_wait`, `group_interval`, `repeat_interval` et l'inhibition ?
4. Quels indicateurs utilisez-vous pour mesurer la fatigue d'alerte ?
5. Pourquoi un postmortem sans blâme est-il plus efficace qu'une recherche de responsable ?

> **À retenir**
> **Alerter, c'est décider d'interrompre quelqu'un.** Chaque page doit être rare, fiable, actionnable et documentée. Les dashboards servent à comprendre, les alertes à agir, les runbooks à agir vite, et les postmortems à ne pas répéter l'incident.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

> **En production : hedge fund** : pendant les heures de marché, une page doit indiquer le parcours touché, la stratégie ou le desk concerné et l'action de repli. Préparez des runbooks spécifiques (flux de prix, passerelle d'ordres, risque, règlement), testez les silences de maintenance avant l'ouverture et interdissez les déploiements non planifiés pendant les fenêtres critiques. Le postmortem doit inclure le coût de l'incident (perte, exposition, opportunité manquée) et pas seulement la durée.

## 6.4 TP 6 : Règles d'alerte et simulation d'astreinte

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
<!-- DETAIL:FIN -->
