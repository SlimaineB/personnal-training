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
