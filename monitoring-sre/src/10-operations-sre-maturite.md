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
