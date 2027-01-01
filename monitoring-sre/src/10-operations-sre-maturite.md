# Module 10 : Opérations SRE et maturité

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> La maturité SRE se reconnaît à la capacité à détecter vite, rétablir vite, apprendre et réduire le toil. Les outils comptent, mais ce sont les boucles de décision (SLO, budget d'erreur, postmortem, revue d'astreinte, capacité, changement progressif) qui transforment une plateforme de monitoring en pratique de fiabilité durable.

## 3. La construction mentale

![Carte du chapitre : Module 10 : Opérations SRE et maturité](assets/parcours/10-operations-sre-maturite.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **10.1 Boucles de décision et incentives**
- **10.2 Incidents, astreinte et postmortem**
- **10.3 Fiabilité proactive : game days, chaos, capacité et changements**
- **10.4 Maturité, toil et feuille de route**

## 4. Le mécanisme réel

### 10.1 Boucles de décision et incentives

Le SRE est une pratique d'ingénierie qui applique les principes du génie logiciel à l'exploitation : SLO explicites, budget d'erreur qui arbitre la vitesse de livraison, réduction mesurée du toil, automatisation, gestion d'incident structurée et apprentissage sans blâme. Une équipe peut installer Prometheus sans faire du SRE ; elle en fait quand elle utilise les signaux pour décider, apprendre et améliorer le système.

Le fonctionnement est une **boucle** : définir un SLO, mesurer, alerter, agir, apprendre d'un incident, modifier le système, vérifier l'amélioration. Sans lien entre une alerte et une action, entre un budget et une décision de livraison, ou entre un postmortem et une correction, on reste dans le monitoring descriptif. Le budget d'erreur n'a de valeur que si la politique est appliquée par le produit et la direction ; sinon, une échéance commerciale le contourne. Écrivez-la avant d'en avoir besoin, avec les exceptions (sécurité, obligation légale, correction critique).

Les **incentives** comptent autant que les outils. Si seuls les lancements sont valorisés, les équipes optimiseront les lancements. Un indicateur cible peut être détourné : viser zéro page pousse à supprimer les alertes ; viser un MTTR court conduit à requalifier les incidents ; viser un quota de postmortems produit des documents sans actions. Mesurez les résultats système (SLO, taux d'alertes actionnables, récidive, actions closes dans les délais) et non les individus. Un modèle de maturité devient du théâtre s'il classe les équipes ; il est utile quand il révèle le prochain maillon faible.

La fiabilité est un **système socio-technique** : elle dépend du code, de l'infrastructure, des processus, des incentives et des rôles. Un budget ignoré par le produit, une astreinte sans relève, un postmortem sans suivi, un runbook jamais testé sont des problèmes de système, pas de personnes. La question après un incident n'est pas « qui a cliqué ? » mais « quel garde-fou manquait ? ».

### 10.2 Incidents, astreinte et postmortem

Un **incident** se déclare dès qu'un service ne remplit plus son SLO ou qu'un risque significatif apparaît. Définissez une échelle de gravité simple : **SEV1** pour un impact majeur sur les utilisateurs ou la sécurité, avec communication direction ; **SEV2** pour une dégradation significative d'un service critique ; **SEV3** pour un impact limité ou un contournement disponible ; **SEV4** pour un risque ou une dette sans impact utilisateur. Chaque niveau fixe un délai de prise en charge, un canal, des rôles et une obligation de communication ou de postmortem. La sévérité se déduit de l'impact et de l'urgence, pas du nombre d'alertes : un paiement indisponible pour tous les clients est SEV1 même s'il dure peu.

Les rôles pendant un incident majeur évitent le tunnel et les décisions contradictoires. Le **commandant d'incident** coordonne, déclare les hypothèses, timeboxe les pistes, décide du rollback et protège l'équipe de la pression externe ; il ne débogue pas lui-même. Les **opérations** investiguent et agissent, la **communication** informe les parties prenantes, le **scribe** note chronologie, décisions et pistes écartées. Une personne peut cumuler plusieurs rôles sur un petit incident, mais la confusion ralentit sur un incident majeur. Utilisez un canal unique et des mises à jour factuelles régulières : impact, services touchés, début, mesures en cours, prochaine mise à jour.

Les indicateurs de temps se séparent : `MTTR total = MTTD + MTTA + temps de rétablissement`. Chiffrons un incident : déploiement à 13 h 55, erreurs de paiement à 14 h 00, première alerte vue à 14 h 12 (MTTD de 12 minutes), canal unique ouvert à 14 h 20, rollback décidé à 14 h 25, service rétabli à 14 h 45. L'impact total est de 45 minutes. Si le SLO du parcours paiement est de 99,9 %, le budget mensuel de 43,2 minutes est consommé à `45 / 43,2 ≈ 104 %`, avec un burn de 1 000 pendant la panne. Si le SLO porte sur tout le site, l'impact est pondéré par la part des requêtes de paiement : définissez le périmètre du SLI avant de déclarer le budget épuisé.

Le **postmortem sans blâme** décrit les faits, l'impact, la chronologie, les causes contributives, ce qui a bien fonctionné, ce qui a manqué et les actions. Formulez les causes au niveau système : « la nouvelle route n'émettait pas de métrique d'erreur », « l'alerte surveillait le processeur et pas le taux d'échec », « le runbook de rollback utilisait l'ancien nom du service ». Une cause « X a oublié » arrête l'analyse : demandez quel garde-fou a manqué. Chaque action a un propriétaire, une échéance et un critère de vérification ; les actions sans suivi sont la principale cause de récidive. Mesurez le délai de clôture, le taux de retard et la récidive, pas le nombre de documents. Le postmortem sans blâme n'exonère pas de la responsabilité de corriger le système.

L'**astreinte** doit être soutenable : rotation, relève, escalade, accès, documentation, reconnaissance, limite du nombre de pages. Une astreinte qui épuise les équipes produit des erreurs, des départs et une culture de silence. Le droit de dire « cette alerte est mauvaise » doit être explicite, et toute alerte non actionnable corrigée lors de la revue. La passation est un artefact court et daté, pas un renvoi vers un canal de discussion.

### 10.3 Fiabilité proactive : game days, chaos, capacité et changements

La fiabilité ne s'améliore pas seulement en réagissant. Les **game days** font pratiquer la réponse à incident dans un cadre contrôlé : panne simulée, rôle de commandant, communication, runbooks, chronologie, debrief. Ils révèlent les runbooks obsolètes, les alertes manquantes et les dépendances cachées. Commencez petit : un scénario, un environnement de test, un objectif clair, des actions datées.

Le **chaos engineering** introduit volontairement des perturbations contrôlées (latence réseau, perte de paquets, arrêt d'une instance, saturation processeur, erreur d'une dépendance). Il exige une hypothèse falsifiable (« si une zone tombe, le paiement reste au-dessus de 99,5 % avec un p99 sous deux secondes »), un périmètre, des indicateurs d'état stationnaire, une durée, des conditions d'arrêt et un retour arrière. Les garde-fous sont concrets : budget d'erreur disponible, absence de pic commercial, astreinte prévenue, bouton d'arrêt testé, limite de dégâts et surveillance du SLO. Un chaos mal borné peut provoquer une panne réelle : tuer des pods en boucle déclenche des retries en cascade, couper le DNS affecte le plan de contrôle. Le chaos vérifie les hypothèses de bascule ; il ne remplace pas la conception de la redondance.

La **capacité** se planifie par goulot, pas par moyenne. À 1 000 requêtes par seconde et 200 ms de latence, 200 requêtes sont en cours ; à 3× le trafic, il en faut 600. Huit instances avec 50 connexions chacune en offrent 400 : le pool sature avant le processeur, les files s'allongent et la latence dépasse le SLO alors que les dashboards processeur restent verts. Un test de charge monte jusqu'à deux ou trois fois le pic attendu et mesure le p99, les erreurs, les files et la première ressource saturée. À 60 % d'utilisation et 10 % de croissance par mois, le seuil de 100 % arrive à `ln(100 / 60) / ln(1,10) ≈ 5,4` mois : si le provisionnement prend six semaines, il faut commencer maintenant. Une alerte de capacité donne le temps avant saturation : un disque à 80 % stable est un ticket, un disque qui se remplit en quatre heures est une page.

La **gestion des changements** réduit les incidents : déploiements progressifs (canari, bleu/vert), feature flags, tests automatisés, rollback rapide, fenêtres de changement, séparation infrastructure/code et observabilité immédiate après déploiement. Intégrez les événements de déploiement aux tableaux de bord et comparez les SLO avant/après. Le changement n'est pas l'ennemi ; l'ennemi est le changement non observé et non réversible.

Le canari a une taille d'échantillon. À 100 requêtes par seconde dont 5 % au canari, soit 5 requêtes par seconde pendant quinze minutes, on obtient `5 × 900 = 4 500` requêtes. Avec 0,1 % d'erreur de base, on attend 4,5 erreurs ; une régression à 1 % en produit 45, détectable ; à 0,2 %, elle en produit 9, difficile à distinguer de la variance. Allongez la durée, augmentez la part de trafic ou testez par paliers avec des critères de burn rate. Comparez le canari à une base contemporaine et non au trafic d'hier : une panne générale ou une charge saisonnière trompe la comparaison. Un rollback automatique sur un seuil de burn rate et un volume minimal protège la majorité des utilisateurs.

> **Piège : lancer du chaos ou un canari sans garde-fous.** Un exercice sans hypothèse, sans périmètre, sans budget d'erreur disponible et sans bouton d'arrêt testé n'est pas une expérience, c'est un incident. Un canari trop petit ou trop court ne distingue pas une régression modérée du bruit. Définissez les seuils, la durée, la base de comparaison et le retour arrière avant de commencer.

### 10.4 Maturité, toil et feuille de route

Un modèle de maturité utile sert à diagnostiquer, pas à classer les équipes. Cinq niveaux suffisent : **réactif** (alertes sur les ressources, pas de SLO, astreinte non structurée, logs dispersés), **établi** (SLO de base, runbooks, astreinte formalisée, dashboards par service), **proactif** (budgets d'erreur utilisés, tests de charge, game days, automatisation), **optimisé** (fiabilité intégrée au produit, toil faible, décisions pilotées par la fiabilité) et **apprenant** (culture d'apprentissage, anticipation des risques). Le niveau n'est pas un score à maximiser ; chaque niveau indique les prochains pas utiles. Une plateforme sophistiquée peut coexister avec une astreinte chaotique, et inversement.

Le **toil** se mesure avant d'automatiser. Quarante redémarrages manuels par semaine à quinze minutes valent 10 heures par semaine ; pour une équipe de six personnes à 40 heures, cela représente `10 / 240 ≈ 4,2 %` de la capacité, avant les relances, demandes d'accès, créations de dashboards et renouvellements de certificats. Un script qui élimine ces 10 heures demande par exemple 40 heures de construction : retour sur investissement en quatre semaines (`40 / 10`), sans compter la maintenance. Classez les tâches par volume, risque et vérifiabilité ; bornez les tentatives, ajoutez backoff, disjoncteur, audit, alerte de répétition et mode manuel. Gardez le jugement humain pour les actions irréversibles.

Les **indicateurs** combinent fiabilité et livraison : disponibilité et budgets d'erreur, MTTD et MTTR par sévérité, pages par astreinte, part d'alertes actionnables, incidents récurrents, temps de rétablissement des déploiements, taux d'échec des changements, coût par transaction. Choisissez peu d'indicateurs, avec une définition stable et une cible reliée à une décision. Passer de 12 à 3 minutes de MTTD, de 15 à 5 pages par semaine, de 55 à 85 % d'alertes actionnables et de 30 à 80 % d'actions closes à temps constitue un programme vérifiable. Évitez les cibles par personne et les comparaisons entre équipes aux périmètres différents ; supprimer des alertes fait baisser les pages mais peut augmenter le MTTD.

Une **feuille de route de six mois** se construit à partir de preuves, pas d'envies d'outils. Évaluez chaque domaine (observabilité, incident, changements, capacité, sécurité, coût, apprentissage) : les SLO existent-ils et sont-ils utilisés ? les runbooks sont-ils testés ? les actions de postmortem sont-elles suivies ? les déploiements sont-ils réversibles ? les coûts sont-ils attribués ? Choisissez trois priorités à fort impact, par exemple fiabiliser SLO et alertes actionnables, déployer canari et rollback automatique sur les parcours critiques, suivre les actions de postmortem et réduire le toil de restauration. Chaque priorité a un propriétaire, des jalons à un, trois et six mois, un indicateur et un risque.

La **migration** d'un monitoring historique (Zabbix, Nagios, scripts maison) se fait par coexistence : inventaire des cas d'usage et des alertes, cartographie des propriétaires, migration des signaux critiques, comparaison des alertes, double collecte, formation, puis décommissionnement. Ne migrez pas pour la mode : identifiez les problèmes concrets (bruit, coût, couverture, MTTR) et mesurez l'amélioration. Un grand remplacement transporte souvent les mauvaises alertes dans un outil plus cher. Mesurez l'issue (bruit, couverture, MTTR, coût, charge d'astreinte) pas le pourcentage de migration.

> **Erreur de débutant :** transformer le modèle de maturité en score à maximiser, ou automatiser une tâche avant de mesurer son volume et son risque. Un niveau supérieur qui supprime des alertes utiles, ignore les actions de postmortem ou augmente le toil de maintenance n'est pas une amélioration.

## 5. L'application

**Objectifs du chapitre**

- Organiser la réponse à incident, les rôles, la communication et les postmortems.
- Planifier la fiabilité proactive : game days, chaos engineering, capacité, gestion des changements.
- Réduire le toil, automatiser les runbooks et intégrer les budgets d'erreur aux décisions produit.
- Évaluer la maturité SRE avec un modèle concret et construire une feuille de route réaliste.
- Réaliser l'atelier : retour d'incident et plan de maturité sur six mois.

**Mise en pratique guidée**

- **10.4 Atelier : Retour d'incident et plan de maturité** — Organiser la réponse à incident, les rôles, la communication et les postmortems.

## 6. La vérification

1. Quels rôles sont utiles dans un incident majeur, et pourquoi séparer la coordination du débogage ?
2. Qu'est-ce qu'un game day et que révèle-t-il qu'un tableau de bord ne montre pas ?
3. Quels garde-fous avant un exercice de chaos en production ?
4. Comment mesurez-vous le toil et quelles tâches automatiser en premier ?
5. Pourquoi les actions de postmortem sans propriétaire ni échéance sont-elles presque toujours inutiles ?

> **À retenir**
> La maturité SRE se reconnaît à la capacité à **détecter vite, rétablir vite, apprendre et réduire le toil**. Les outils comptent, mais ce sont les boucles de décision (SLO, budget d'erreur, postmortem, revue d'astreinte, capacité, changement progressif) qui transforment une plateforme de monitoring en pratique de fiabilité durable.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

> **En production : hedge fund** : les fenêtres de marché imposent des contraintes plus strictes que la moyenne : change freeze pendant l'ouverture, capacité testée pour les pics de volatilité, bascule vers un mode dégradé qui préserve l'exécution et le risque avant le confort. Un incident de place ou un fournisseur de données indisponible doit avoir un runbook testé, un propriétaire de la décision et un critère explicite d'arrêt des stratégies concernées.

## 10.3 Maturité, toil et feuille de route

Un modèle de maturité utile comporte quelques niveaux, par exemple :

| Niveau | Caractéristiques | Prochains pas typiques |
|---|---|---|
| **0 : Réactif** | Alertes sur les ressources, pas de SLO, astreinte non structurée, logs dispersés | Définir les services critiques, un premier SLO, centraliser les logs et les alertes |
| **1 : Établi** | SLO de base, runbooks, astreinte formalisée, dashboards par service | Réduire la cardinalité, alertes SLO, postmortems systématiques |
| **2 : Proactif** | Budgets d'erreur utilisés, tests de charge, game days, automatisation des runbooks | Capacité prévisionnelle, chaos contrôlé, FinOps, SLO par parcours |
| **3 : Optimisé** | Fiabilité intégrée au produit, toil faible, décisions pilotées par la fiabilité | Amélioration continue, innovation fiable, benchmark interne |
| **4 : Apprenant** | Culture d'apprentissage, anticipation des risques, résilience organisationnelle | Maintien, transfert de connaissances, adaptation aux nouveaux risques |

Le **toil** se mesure : temps passé sur des tâches manuelles répétitives, fréquence, nombre de personnes, automatisable ou non. Classez les tâches et attaquez d'abord celles à fort volume et faible risque. Un runbook automatisable peut devenir un script testé, un job d'auto-remédiation ou une alerte enrichie. Automatisez avec prudence : une automatisation qui redémarre des services en boucle peut aggraver une panne ; prévoyez des limites, des kill switches et des logs d'audit.

Les **indicateurs** combinent SRE et livraison : disponibilité et budgets d'erreur, MTTD/MTTR, pages par astreinte, ratio d'alertes actionnables, incidents récurrents, temps de rétablissement des déploiements, fréquence et délai de déploiement, taux d'échec des changements, temps de cycle, temps de restauration, coût par transaction. Choisissez peu d'indicateurs, reliés à une décision. Un tableau de bord de maturité sans action est du théâtre.

La **migration** d'un monitoring legacy (Zabbix, Nagios, scripts maison) vers une plateforme moderne se fait par coexistence : inventaire des cas d'usage et des alertes, cartographie des propriétaires, migration des signaux critiques d'abord, comparaison des alertes, double collecte, formation, puis décommissionnement. Ne migrez pas pour la mode : identifiez les problèmes concrets (bruit, coût, couverture, MTTR) et mesurez l'amélioration.

### 10.3.1 Toil, indicateurs et feuille de route : éviter le théâtre de maturité

Le toil se chiffre avant de s'attaquer à l'automatisation. Quarante redémarrages manuels par semaine à 15 minutes valent 10 heures par semaine ; pour une équipe de six personnes à 40 heures, cela représente `10 / 240 ≈ 4,2 %` de la capacité, avant les autres tâches répétitives (relances, demandes d'accès, création de dashboards, renouvellement de certificats, recharges de données). Un script qui élimine ces 10 heures demande par exemple 40 heures de construction : le retour sur investissement est de 4 semaines (`40 / 10`), sans compter la maintenance. Mais une automatisation de redémarrage qui boucle sans limite peut aggraver une panne ou masquer une fuite mémoire : bornez le nombre de tentatives, ajoutez un backoff, un disjoncteur, une journalisation d'audit, une alerte en cas de répétition et un mode manuel. Automatisez d'abord les tâches à volume élevé, faible risque et résultat vérifiable ; gardez le jugement humain pour les actions irréversibles.

Choisissez peu d'indicateurs, avec une définition stable et une cible reliée à une décision. Un tableau de bord de maturité peut suivre le MTTD et le MTTR par sévérité, le nombre de pages par astreinte et la part d'alertes actionnables, le taux d'échec des changements, les actions de postmortem clôturées dans les délais, la récurrence des incidents et les heures de toil par équipe. Par exemple, passer de 12 à 3 minutes de MTTD, de 15 à 5 pages par semaine, de 55 à 85 % d'alertes actionnables et de 30 à 80 % d'actions clôturées à temps constitue un programme vérifiable. Évitez de fixer ces cibles par personne ou de les utiliser pour comparer des équipes aux périmètres différents ; faites évoluer les définitions quand la mesure change, et vérifiez que l'amélioration d'un chiffre ne dégrade pas un autre (supprimer des alertes peut faire baisser les pages et augmenter le MTTD).

Une feuille de route de six mois se construit à partir des preuves, pas des envies d'outils. Évaluez chaque domaine (observabilité, gestion d'incident, changements, capacité, sécurité et coût, apprentissage) avec des preuves concrètes : les SLO existent-ils et sont-ils utilisés ? les runbooks sont-ils testés ? les postmortems ont-ils des actions suivies ? les déploiements sont-ils réversibles ? les coûts sont-ils attribués ? Le niveau de maturité n'est pas un score à maximiser ; c'est un diagnostic pour choisir trois priorités à fort impact. Par exemple : 1) fiabiliser les SLO et les alertes actionnables, 2) déployer canari et rollback automatique sur les parcours critiques, 3) instaurer le suivi des actions de postmortem et réduire le toil de restauration. Chaque priorité a un propriétaire, un jalon à 1, 3 et 6 mois, un indicateur et un risque (charge de l'astreinte, migration en cours, pression produit, dette technique). Pour un monitoring legacy, migrez par coexistence et comparez les alertes avant de couper l'ancien ; un big-bang « lift and shift » transporte souvent les mauvaises alertes dans un outil plus cher. Mesurez l'issue (bruit, couverture, MTTR, coût, charge d'astreinte), pas le pourcentage de migration.

## 10.4 Atelier : Retour d'incident et plan de maturité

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
> La maturité SRE se reconnaît à la capacité à **détecter vite, rétablir vite, apprendre et réduire le toil**. Les outils comptent, mais ce sont les boucles de décision (SLO, budget d'erreur, postmortem, revue d'astreinte, capacité, changement progressif) qui transforment une plateforme de monitoring en pratique de fiabilité durable.
<!-- DETAIL:FIN -->
