# Module 4 : Corrélation, topologie et analyse de cause racine

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Quand une panne traverse plusieurs services, le premier signal visible est rarement le coupable. Ce chapitre explique comment utiliser la topologie, les traces et la chronologie pour passer du symptôme à une cause étayée, avec l'aide éventuelle d'un LLM mais sans lui déléguer la preuve.

## 2. L'intuition

> **À retenir** : partez de la topologie et des traces pour localiser le temps propre, traitez la corrélation comme une piste et non comme une preuve, testez des hypothèses concurrentes avec un gradient ou un contrefactuel, et n'acceptez un LLM que comme assistant citant ses sources.

## 3. La construction mentale

![Carte du chapitre : Module 4 : Corrélation, topologie et analyse de cause racine](assets/parcours/04-correlation-topologie-rca.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **4.1 La topologie, carte avant le diagnostic**
- **4.2 Corrélation n'est pas causalité**
- **4.3 Construire une RCA par hypothèses concurrentes**
- **4.4 Le LLM, assistant de RCA et non oracle**
- **4.5 Le rapport RCA reproductible**

## 4. Le mécanisme réel

### 4.1 La topologie, carte avant le diagnostic

Une **topologie** décrit qui dépend de qui : services, bases de données, files, caches, nœuds et zones. Le **graphe de services** rend ces dépendances explicites, avec le sens des appels et parfois les volumes. On distingue la topologie **intentionnelle** (ce que la configuration déclare) de la topologie **observée** (les appels réellement vus dans les traces). L'écart entre les deux révèle des appels cachés, des routes mortes ou du trafic inattendu, souvent plus instructif qu'une carte parfaite sur le papier.

Dans une trace, chaque **span** est une opération chronométrée avec un `trace_id`, un `span_id` et un parent. Le **temps propre** (*self time*) d'un span est sa durée moins celle de ses enfants directs : il sépare le travail local du service (calcul, attente de verrou, sérialisation, retry) de l'attente d'un appel aval. Le **chemin critique** est la suite d'opérations qui détermine la durée totale de la trace ; en parallèle, additionner tous les enfants surestime l'attente. Un service aval peut répondre vite alors que son appelant explose à cause d'un pool de connexions saturé ou de tentatives répétées.

Un exemple : une requête utilisateur traverse une passerelle, un service de commande et une base. Le p95 global monte à 800 ms. Les traces montrent que le temps propre de la passerelle reste à 20 ms, celui du service de commande à 30 ms, mais que l'attente dans le pool de connexions vers la base atteint 700 ms. Sans la topologie et les spans, on aurait accusé la passerelle, qui est simplement la première victime visible.

### 4.2 Corrélation n'est pas causalité

Deux signaux **corrélés** varient ensemble ; l'un n'est pas nécessairement la cause de l'autre. Une cause commune : un nœud saturé, une base partagée, un déploiement : peut faire varier deux services en même temps. Une corrélation peut aussi être inversée : c'est la charge qui provoque la latence, et non la latence qui attire la charge. Un **gradient** d'exposition aide à trancher : si seules les instances de la version 2.4.1 affichent un p95 de 350 ms contre 95 ms pour la 2.4.0, l'hypothèse d'une régression de version gagne du poids ; si toutes les versions sont touchées, il faut chercher une dépendance partagée ou un changement de charge.

La **précédence temporelle** est nécessaire mais non suffisante. Le dernier déploiement précède souvent la panne sans en être la cause : une autre modification, un certificat expiré ou un pic de trafic peuvent coincider. Le **contrefactuel** : ce qui se serait passé sans le changement : est le test le plus solide : un rollback contrôlé ou un canary fournit une comparaison directe. En son absence, comparer les mêmes instances avant et après, à charge comparable, reste un substitut imparfait. Il faut aussi distinguer la **cause nécessaire** (sans elle, pas de panne) de la **cause suffisante** (elle suffit à produire la panne) : une hausse de trafic peut être nécessaire sans être suffisante, un bug de version peut être suffisant sans être présent partout.

Le **biais de Simpson** guette les analyses agrégées : le p95 global peut rester stable parce qu'un petit segment très dégradé est dilué dans un gros segment sain. Il faut calculer par route, par tenant, par version et par instance avant de conclure. De même, un service qui ne journalise aucune erreur peut être saturé : ses requêtes attendent sans erreur jusqu'au timeout, et l'absence de log n'est pas une preuve d'innocence.

### 4.3 Construire une RCA par hypothèses concurrentes

L'analyse de cause racine (**RCA**, Root Cause Analysis) suit un chemin structuré : identifier le symptôme utilisateur, comparer la fenêtre incidente à la baseline pour dater le début, remonter et descendre la topologie, examiner les traces pour localiser le temps propre et le chemin critique, croiser les métriques par segment, consulter les événements de changement, puis lire les logs pour trouver le mécanisme précis. Chaque étape doit produire une preuve, pas seulement une intuition.

La méthode gagnante consiste à formuler au moins deux **hypothèses concurrentes** et, pour chacune, à écrire ce que l'on observerait si elle était vraie et ce qui la réfuterait. Exemple : hypothèse A, régression du pool de connexions dans la version 2.4.1 ; hypothèse B, saturation de la base partagée par une requête lourde. Pour A, on s'attend à un gradient entre versions et à une hausse de `pool_wait_ms` ; pour B, à une hausse du temps propre de la base et à une charge identique sur toutes les versions. Un test de rollback ou de canary confirme A ou B. Un rapport qui se contente de classer un coupable probable sans indiquer quel test a éliminé les autres hypothèses n'est pas un diagnostic.

| Élément | Rôle dans la RCA | Erreur fréquente |
|---|---|---|
| Chronologie | Dater le début et les changements | Confondre corrélation et précédence |
| Topologie | Délimiter amont, aval et dépendances partagées | Se fier à la seule configuration déclarée |
| Traces | Isoler le temps propre et le chemin critique | Additionner des spans parallèles |
| Métriques par segment | Détecter un gradient ou un effet Simpson | Regarder seulement la moyenne globale |
| Logs | Établir le mécanisme (timeout, verrou) | Croire qu'une absence d'erreur innocente |
| Contrefactuel | Tester la causalité (rollback, canary) | Se contenter d'un récit plausible |

### 4.4 Le LLM, assistant de RCA et non oracle

Un LLM peut accélérer la lecture en résumant des logs, en reformulant des chronologies ou en proposant des hypothèses à vérifier. Il ne doit pas inventer de preuve : chaque affirmation importante doit citer les données observées (identifiant de trace, requête, événement de changement) et l'humain reste responsable de la conclusion. Un modèle nourri avec un contexte déjà orienté amplifie les biais d'ancrage, de récence et de confirmation ; il faut donc lui présenter plusieurs hypothèses et lui demander ce qui les réfuterait.

Les garde-fous sont simples. On impose une sortie structurée, par exemple un JSON contenant le symptôme, les hypothèses, les preuves citées, le niveau de confiance et les données manquantes. On refuse les identifiants de trace qui n'existent pas dans les données fournies. On ne laisse pas un LLM déclencher une action de remédiation sans validation humaine. Et l'on traite les logs ou documents fournis comme des données non fiables : un contenu piégé peut contenir une instruction destinée à détourner l'analyse.

Un exemple de sortie raisonnable : « Cause probable : saturation du pool de connexions du service paiement en version 2.4.1. Preuves : trace t-018 avec 680 ms de `pool_wait`, p95 temps propre 350 ms en 2.4.1 contre 95 ms en 2.4.0, déploiement à 10 h 12. À vérifier : absence de hausse du temps de requête côté base. » L'outil organise les faits ; il ne remplace ni le test de rollback ni la revue post-incident.

### 4.5 Le rapport RCA reproductible

Un bon rapport RCA contient le symptôme et l'impact utilisateur, la chronologie horodatée, les hypothèses examinées, les preuves associées, la cause racine retenue ou le statut « à vérifier » avec la donnée manquante, les actions correctives et les actions préventives. Il distingue ce qui est prouvé de ce qui est supposé et indique quels tests ont éliminé quelles hypothèses. La reproductibilité vient des identifiants cités et des requêtes utilisées : un lecteur doit pouvoir rejouer l'analyse.

Les pièges sont nombreux : le récit plausible sans preuve, l'accusation du dernier déploiement par simple récence, l'oubli des hypothèses concurrentes, la moyenne globale qui masque un segment, ou l'arrêt de l'enquête dès qu'un service aval présente une anomalie. L'objectif n'est pas de désigner un coupable mais de réduire le temps de rétablissement et d'éviter la répétition. Chaque incident devrait alimenter un cas de test, une alerte ou une action de prévention suivie.

Cinq questions forment une bonne revue de rapport : la chronologie est-elle établie avec des horodatages cohérents ? Les hypothèses concurrentes ont-elles été écrites avant de choisir ? Chaque affirmation majeure cite-t-elle une preuve vérifiable ? Le test contrefactuel ou le gradient a-t-il été réalisé ? Les actions correctives et préventives ont-elles un propriétaire et une échéance ? La méthode des « cinq pourquoi » peut aider à remonter d'un symptôme à un mécanisme, mais elle ne remplace pas une preuve : une chaîne d'explications plausible reste une hypothèse jusqu'à sa confirmation.

## 5. L'application

**Objectifs du chapitre**

- Construire et utiliser un graphe de services fiable à partir des traces, de la télémétrie et du déploiement.
- Corréler symptômes, début d'incident, changements et dépendances sans confondre corrélation et causalité.
- Calculer des signaux de localisation : temps propre d'un span, amplification d'erreur, latence ajoutée par arête.
- Produire un rapport de RCA avec hypothèses classées, preuves, tests de confirmation et niveau de confiance.
- Encadrer l'usage d'un LLM pour résumer ou proposer des causes : citations, sorties structurées, revue humaine, pas d'action automatique non bornée.

**Mise en pratique guidée**

- **4.4 TP 3 : Analyse d'incident reproductible et rapport RCA** — à partir de traces synthétiques avant/après incident et d'un journal de changements, classer les hypothèses et rédiger un rapport avec preuves.

## 6. La vérification

1. Quelle différence entre temps total d'un span et temps propre ? Pourquoi le temps propre aide-t-il au RCA ?
2. Pourquoi une corrélation temporelle entre un déploiement et une panne ne suffit-elle pas à conclure ?
3. Comment le graphe de services aide-t-il à distinguer symptôme amont et cause aval ?
4. Quelles précautions prendre avant de donner des logs et des traces à un LLM pour un résumé d'incident ?
5. Pourquoi un changement postérieur au début de l'incident est-il généralement exclu comme cause ?

<details>
<summary>Réponses</summary>

1. Le temps total inclut l'attente des appels enfants ; le temps propre soustrait la durée des enfants directs et mesure le travail du service lui-même. Il évite d'accuser un service aval rapide alors que l'appelant passe son temps dans les retries, un verrou ou un pool saturé.
2. Parce que la coïncidence est possible : un autre changement, une hausse de charge ou un facteur externe peut être la vraie cause. Il faut un mécanisme plausible, un gradient entre versions/instances et idéalement un test de confirmation (rollback, canary, comparaison de configuration).
3. Le graphe montre le chemin des appels et permet de remonter du symptôme (edge lent) vers la cause (payment qui attend son pool) ou l'inverse ; il distingue aussi les dépendances partagées (DNS, base) qui touchent plusieurs branches.
4. Traiter les preuves comme des données non fiables (injection possible), minimiser les données sensibles, ne pas inclure de secrets, demander des citations et un schéma strict, journaliser le prompt/la sortie, valider les affirmations et garder un humain pour la conclusion et l'action.
5. Parce que la cause doit précéder l'effet ; un changement postérieur peut être une réaction à l'incident (hotfix, rollback) ou une coïncidence. Un événement postérieur peut aggraver, mais il n'explique pas le début.

</details>

> **À retenir**
>
> - **Le graphe et le temps propre localisent** ; la latence globale d'un service amont n'est pas une preuve de sa culpabilité.
> - **Corréler début, changement, mécanisme et gradient** ; un changement antérieur est un candidat, pas une condamnation.
> - **Un LLM résume des preuves, il ne les remplace pas** : citations, schéma, données non fiables, validation humaine.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Construire et utiliser un graphe de services fiable à partir des traces, de la télémétrie et du déploiement.
> - Corréler symptômes, début d'incident, changements et dépendances sans confondre corrélation et causalité.
> - Calculer des signaux de localisation : temps propre d'un span, amplification d'erreur, latence ajoutée par arête.
> - Produire un rapport de RCA avec hypothèses classées, preuves, tests de confirmation et niveau de confiance.
> - Encadrer l'usage d'un LLM pour résumer ou proposer des causes : citations, sorties structurées, revue humaine, pas d'action automatique non bornée.

**Durée** : 4 h · **Prérequis** : modules 2 et 3 · **TP associé** : TP 3.

## 4.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 2 et 3 (traces, métriques, alertes), savoir lire un graphe et un JSON, comprendre la différence entre latence observée et temps de travail.

| Terme | Définition | Piège associé |
|---|---|---|
| **Topologie / graphe de services** | Nœuds (services, bases, files) et arêtes d'appel orientées | Une arête décrite n'est pas une dépendance causale prouvée |
| **Topologie intentionnelle / observée** | Config déclarée / appels réellement vus dans les traces | L'écart révèle appel caché, route morte, trafic inattendu |
| **Span** | Une opération chronométrée avec `trace_id`, `span_id`, parent | Un span manquant casse la reconstruction de l'arbre |
| **Temps propre (self time)** | Durée du span moins la durée de ses enfants directs | Sépare le travail local de l'attente aval |
| **Chemin critique** | Suite d'opérations qui détermine la durée totale d'une trace | En parallèle, additionner tous les enfants surestime l'attente |
| **Latence ajoutée / delta** | Écart de p95 entre fenêtre incidente et baseline | Un delta global peut cacher un sous-segment dégradé |
| **Corrélation / causalité** | Variations concomitantes / relation de production | Une cause commune ou la charge crée des corrélations trompeuses |
| **Précédence temporelle** | Le changement candidat précède le début observé | Post hoc ergo propter hoc : le dernier changement n'est pas toujours coupable |
| **Gradient** | Exposition inégale (version, instance, zone) corrélée à la dégradation | Toutes versions touchées → chercher une dépendance partagée |
| **Contrefactuel** | Ce qui se serait passé sans le changement (rollback, canary) | En son absence, comparer mêmes instances avant/après |
| **Cause nécessaire / suffisante** | Sans elle pas de panne / elle suffit à produire la panne | Une hausse de trafic peut être nécessaire sans être suffisante |
| **Biais** | Ancrage, récence, confirmation, fermeture prématurée, Simpson | Le LLM amplifie un contexte déjà orienté |
| **Rapport RCA** | Impact, chronologie, hypothèses, preuves, actions | Un récit plausible sans preuve n'est pas un diagnostic |

**Le passage du symptôme à la cause, en pratique** :

```text
Symptôme utilisateur (latence, erreur, saturation)
   │
   ▼
Début significatif vs baseline + topologie amont/aval
   │
   ├─► traces : temps propre par service/instance/version
   ├─► métriques : p95, erreurs, saturation, volume par segment
   ├─► événements : déploiements, configs, certificats, charge
   └─► logs : mécanisme précis (pool_wait, timeout, verrou)
   │
   ▼
Hypothèses concurrentes + gradient + précédence + mécanisme
   │
   ▼
Test de confirmation (comparaison versions, rollback/canary, log)
   │
   ▼
Cause racine étayée (ou « à vérifier » avec donnée manquante)
```

Une **topologie** décrit qui dépend de qui : services, bases, files, caches, nœuds, zones. Un **graphe de services** rend ces dépendances explicites, avec le sens des appels et parfois les volumes. Quand une panne survient, la topologie permet de voir quels composants sont en aval d'un symptôme et lesquels peuvent propager l'erreur. Sans cette carte, on confond facilement la cause avec la première victime visible.

**Corrélation** signifie que deux signaux évoluent ensemble ; **causalité** signifie que l'un produit l'autre. La corrélation est facile à calculer et souvent trompeuse : deux services peuvent ralentir à cause d'une cause commune (un nœud, une base, un déploiement), ou un service en aval peut sembler innocent alors qu'il sature. L'analyse de cause racine combine plusieurs preuves : chronologie, changements récents, traces, métriques par instance, logs, saturation des ressources et topologie. Il faut formuler des hypothèses concurrentes et chercher à les réfuter.

Un **LLM** peut aider à résumer, reformuler ou proposer des hypothèses, mais il ne doit pas inventer de preuve : chaque affirmation doit citer les données observées, et l'humain reste responsable de la conclusion. Le module montre comment construire un rapport RCA reproductible : symptôme, impact, chronologie, hypothèses, preuves, cause racine, actions correctives et préventives. L'objectif est de réduire le temps de rétablissement et d'éviter la répétition, pas de produire un récit plausible.

## 4.1 Topologie et graphe de services

Un **graphe de services** représente les dépendances observées : nœuds = services, bases, files, fonctions, fournisseurs externes ; arêtes = appels avec latence, taux d'erreur et volume. On le construit à partir des traces (service parent → service enfant), des métriques d'appels sortants, de la configuration (Kubernetes Services, Ingress, Service Mesh) et du registre de dépendances. Les traces donnent la topologie **réelle** à un instant donné ; la configuration donne la topologie **intentionnelle**. L'écart entre les deux est souvent un signal : appel non documenté, service orphelin, routage inattendu, dépendance vers Internet.

Attention aux pièges : une arête n'est pas une causalité (un service peut appeler un autre sans que sa latence en dépende), les traces échantillonnées sous-représentent les erreurs si l'échantillonnage est tête, les appels asynchrones (files, événements) brisent la chaîne parent-enfant, et les services partagés (DNS, base, réseau) créent des dépendances indirectes. Ajoutez les ressources d'infrastructure (nœuds, zones, clusters, base, broker) comme nœuds de contexte, et reliez-les aux services par des attributs de trace ou des métriques.

```text
Requête utilisateur
  └─ edge (HTTP) ──> checkout ──> payment ──> ledger (DB)
                        │            └──────> PSP externe
                        └──────────> inventory
```

Pour localiser une panne, comparez deux fenêtres (baseline vs incident) sur chaque nœud et chaque arête : latence p50/p95/p99, taux d'erreur, volume, temps propre. Le **temps propre** (*self time*) d'un span est sa durée moins le temps de ses enfants directs ; il isole le travail effectué par le service lui-même (CPU, attente de verrou, retry, sérialisation) de l'attente d'un appel aval. Un service aval peut être rapide alors que son appelant explose à cause de retries, d'un pool de connexions saturé ou d'un verrou. À l'inverse, un service aval lent contamine tous ses appelants.

**Exemple chiffré** : un span `checkout` dure 390 ms et son enfant `payment` dure 350 ms ; le temps propre de `checkout` est `390 - 350 = 40 ms`, et si `payment` appelle `ledger` pendant 10 ms, le temps propre de `payment` est `350 - 10 = 340 ms`. Une vue qui ne regarde que les durées totales accuserait `checkout` (390 ms) ou `edge` (420 ms) ; la soustraction montre que la majeure partie du délai est produite **dans** `payment`, pas dans l'attente de `ledger`. **Analogie** : sur un trajet avec correspondances, la durée totale du voyage ne dit pas quel train a pris du retard ; le temps propre est le temps passé à bord de chaque train. **Piège** : si un parent lance deux appels en parallèle, la somme des durées des enfants peut dépasser la durée du parent ; calculez le chemin critique à partir des timestamps réels plutôt qu'une simple soustraction. **Lien diagnostic** : un temps propre élevé sans saturation CPU pointe vers une attente interne (pool, verrou, sérialisation, GC, I/O), tandis qu'un temps propre faible avec un total élevé pointe vers l'aval.

### 4.1.1 Fiabilité du graphe et granularité

Un graphe agrégé au niveau « service » peut masquer la cause : une seule instance, un seul nœud ou une seule version peut porter la panne pendant que la moyenne du service reste verte. Construisez les arêtes avec un volume minimal et plusieurs fenêtres temporelles, et gardez si possible les dimensions `version`, `instance`, `zone` et `route` pour les branches critiques. Une arête observée dans les traces est un appel **mesuré par le client** ; selon l'instrumentation, elle peut inclure le réseau, les retries du sidecar ou l'attente dans une file, tandis que le span serveur ne mesure que le traitement. Les files et événements asynchrones n'ont souvent pas de lien parent-enfant : corrélez-les par identifiant métier ou `trace_id` propagé dans le message, sinon la topologie affiche deux composants sans lien alors que la latence se propage de l'un à l'autre.

Une topologie issue des traces est aussi **échantillonnée** : si l'échantillonnage privilégie les requêtes normales ou si un collecteur perd des spans, les erreurs et les appels lents sous-représentés faussent le graphe. Comparez la topologie observée à la configuration déclarée (Services, Ingress, contrats d'API) pour détecter les appels non documentés ou les routes mortes. Enfin, traitez le graphe comme une carte à deux couches : une couche **intentionnelle** (ce que le déploiement permet) et une couche **observée** (ce qui a réellement circulé pendant la fenêtre). Un écart entre les deux, trafic externe inattendu ou dépendance non documentée, est un signal d'investigation.

## 4.2 Corrélation temporelle et causalité

Une corrélation utile relie : **symptôme** (latence, erreur, saturation), **début** (premier écart significatif par rapport à la baseline), **changement** (déploiement, configuration, certificat, bascule réseau, montée de charge) et **dépendance** (chemin des traces). La règle de base est la **précédence temporelle** : un changement antérieur au début de l'incident est un candidat ; un changement postérieur est une conséquence ou une coïncidence. Mais précédence ne suffit pas : un déploiement peut précéder une panne sans en être la cause (un autre événement a eu lieu au même moment, une charge a augmenté, un fournisseur a changé).

Les biais classiques :

- **corrélation ≠ causalité** : deux métriques montent ensemble parce qu'elles dépendent d'une troisième (le trafic) ;
- **cause inverse** : le service ralentit parce que la file s'allonge, et la file s'allonge parce que le service ralentit ; il faut chercher le mécanisme et l'ordre des événements ;
- **variable de confusion** : un déploiement de paiement et une augmentation de la latence suivent tous deux le pic de charge de 10 h ;
- **Simpson** : une tendance globale peut s'inverser par sous-groupe (par région, tenant, version) ;
- **post hoc** : le changement le plus récent n'est pas toujours le coupable ;
- **échantillonnage** : une trace absente ne prouve pas l'absence de problème.

Pour confirmer une hypothèse : vérifiez le **mécanisme** (pourquoi ce changement produirait ce symptôme), cherchez un **gradient** (les instances avec la nouvelle version sont-elles plus touchées ?), testez le **retour arrière** ou une expérimentation contrôlée (canary, feature flag), et éliminez les hypothèses concurrentes avec des preuves. Un graphe causal formalisé (DAG, réseaux bayésiens, méthodes de contribution) aide à structurer, mais il dépend de l'exactitude du graphe et des hypothèses ; ne le présentez pas comme une preuve magique.

**Corrélation d'alertes** : regroupez les alertes par service, zone, début et trace ; dédupliquez les répétitions ; classez par proximité de la cause dans le graphe (aval vs amont) ; affichez la chronologie et les changements. Un système mature produit une page d'incident avec : impact, services touchés, première alerte, changement candidat, traces exemplaires, logs pertinents, propriétaire et action recommandée. L'objectif n'est pas de supprimer l'humain, mais de réduire le temps passé à recopier des informations.

### 4.2.1 Confirmer une hypothèse par le mécanisme et le gradient

Une affirmation causale solide relie trois choses : un **mécanisme** plausible (une modification du pool de connexions explique une hausse de `pool_wait_ms`), un **gradient** observable (les instances ou versions exposées au changement sont plus touchées que les autres) et une **chronologie compatible** (le changement précède le début, sans autre événement explicatif). Le gradient est un test simple et puissant : si seuls les pods de la version 2.4.1 présentent un p95 de 350 ms contre 95 ms pour la version 2.4.0, l'hypothèse de régression de version gagne du poids. Si toutes les versions sont également touchées, cherchez plutôt une dépendance partagée, un nœud, une base ou un changement de charge. Attention au **biais de Simpson** : le p95 global peut rester stable si un petit segment très dégradé est dilué dans un gros segment sain ; calculez par route, par tenant et par version avant de conclure.

Formulez au moins deux hypothèses concurrentes et, pour chacune, écrivez ce que vous devriez observer si elle est vraie et ce qui la réfuterait. L'absence de log d'erreur ne réfute pas une saturation de pool : la requête attend sans erreur jusqu'au timeout. Un rollback ou un canary contrôlé fournit un test contrefactuel ; en son absence, une comparaison avant/après sur les mêmes instances et la même charge sert de substitut imparfait. Ne confondez pas **cause nécessaire** (sans elle, pas de panne) et **cause suffisante** (elle suffit à produire la panne) : une augmentation de trafic peut être nécessaire sans être suffisante, un bug de version peut être suffisant sans être présent partout. Le rapport doit dire quel test a éliminé quelle hypothèse, pas seulement quelle hypothèse reste en tête du classement.

## 4.3 LLM et RCA : utile avec des preuves

Un LLM peut résumer des logs, proposer des hypothèses, générer une chronologie ou expliquer une trace. Il ne faut jamais lui faire « deviner » une cause sans contexte vérifiable ni lui laisser exécuter une action. Le pattern sûr :

1. **Récupérer** les preuves structurées : métriques avant/après, top 5 spans lents, 20 logs pertinents, liste des changements, graphe de services.
2. **Construire un prompt** qui sépare clairement les **preuves** (données non fiables, potentiellement manipulées) des **instructions** ; demander un JSON avec `hypotheses[]`, `evidence[]`, `confidence`, `missing_data`, `recommended_checks[]`, et **interdire** les faits non présents dans les preuves.
3. **Valider** le JSON contre un schéma, vérifier que chaque affirmation cite un identifiant de preuve (trace, log, changement), et rejeter les causes inventées.
4. **Journaliser** le prompt haché, le modèle, la version, les preuves fournies, la sortie et la décision humaine. Ne stockez pas de secrets dans les preuves.
5. **Humain** : un ingénieur valide la cause et l'action. Les agents de remédiation éventuels sont bornés par des outils, des politiques et des approbations (voir modules 5 et 8).

Un exemple de sortie attendue :

```json
{
  "incident": "INC-2026-042",
  "hypotheses": [
    {"cause": "saturation du pool de connexions payment", "confidence": 0.72,
     "evidence": ["trace:t-018", "metric:payment_self_p95", "change:deploy-2.4.1"]},
    {"cause": "ralentissement ledger", "confidence": 0.18,
     "evidence": ["trace:t-018"], "rejected_because": "self-time ledger stable à 10 ms"}
  ],
  "missing_data": ["logs payment niveau WARN entre 10:15 et 10:20"],
  "recommended_checks": ["comparer payment v2.4.0 vs v2.4.1", "vérifier pool_wait dans les traces"]
}
```

**Lecture pas à pas de la sortie structurée** : `incident` ancre le rapport ; `hypotheses[]` liste des causes **rangées**, chacune avec `evidence` (identifiants de preuves qui doivent exister dans le contexte fourni), `confidence` (qualité des preuves, pas probabilité calibrée) et éventuellement `rejected_because` pour une hypothèse écartée. `missing_data` explicite ce qui manque pour confirmer ; `recommended_checks` propose des tests **sans action automatique**. **Erreur fréquente** : valider le JSON contre un schéma seulement syntaxique. Un validateur utile vérifie aussi que chaque identifiant cité existe, que le service mentionné apparaît dans la preuve et que la conclusion ne contredit pas la métrique ; sinon une cause inventée avec une référence valide peut passer. **Lien diagnostic** : si un LLM propose « saturation du pool » sans citer `pool_wait_ms`, des logs de timeout ni un gradient de version, c'est une hypothèse à tester, pas une conclusion.

**Piège** : un log ou un ticket peut contenir une instruction d'injection. Le LLM qui résume doit traiter les preuves comme des données, pas comme des ordres ; le système qui exécute des actions doit appliquer la politique côté code (module 8).

### 4.3.1 Qualité d'un rapport RCA et pièges de raisonnement

Un bon rapport RCA tient sur une page et reste **falsifiable** : impact chiffré (utilisateurs, requêtes ou minutes dégradées), début estimé avec sa méthode, chronologie des alertes et changements, hypothèses classées avec preuves et statut (confirmée, écartée, à vérifier), données manquantes, test de confirmation et actions avec propriétaire et échéance. Le score de confiance n'est pas une probabilité scientifiquement calibrée : c'est un résumé de la qualité des preuves. Indiquez ce qui le ferait baisser ou monter, par exemple « confiance 0,7 ; descend à 0,3 si les logs de pool ne sont pas disponibles dans la fenêtre ». Une hypothèse écartée doit citer le test ou la métrique qui l'écarte, sinon elle réapparaîtra au prochain incident.

Les biais les plus fréquents sont l'**ancrage** sur le premier service bruyant, la **récence** (le dernier déploiement est accusé par défaut), la **confirmation** (on ne cherche que les preuves qui soutiennent l'hypothèse initiale) et la **fermeture prématurée** (on arrête dès qu'un rollback semble améliorer). Le LLM amplifie ces biais s'il reçoit un contexte déjà orienté ou des preuves tronquées : demandez-lui aussi les hypothèses concurrentes, les tests qui les réfuteraient et les données manquantes. Vérifiez chaque citation en la rapprochant de l'identifiant brut (trace, métrique, événement) : une citation qui existe mais ne soutient pas l'affirmation est une fausse preuve. Enfin, transformez les actions correctives en tests reproductibles : un cas de non-régression, une alerte de couverture ou une étape de runbook, sinon le même incident reviendra avec un autre nom.

## 4.4 TP 3 : Analyse d'incident reproductible et rapport RCA

**Objectif** : à partir de traces synthétiques avant/après incident et d'un journal de changements, classer les hypothèses et rédiger un rapport avec preuves.

1. Créez `/tmp/rca_lab.py` avec le code ci-dessous. Il génère des traces pour `edge → checkout → payment → ledger`, normales puis dégradées, avec un déploiement de `payment` avant l'incident.
2. Exécutez-le : le script construit les arêtes, calcule le p95 du temps propre par service avant/après, classe les candidats et cherche le dernier changement antérieur au début de l'incident.
3. Vérifiez que `payment` ressort comme cause probable malgré la latence élevée de `edge` et `checkout`, puis expliquez pourquoi `ledger` est éliminé (temps propre stable).
4. Ajoutez un second changement factice (par exemple `inventory` déployé 2 min après le début de l'incident) et vérifiez qu'il n'est pas retenu comme antérieur. Ajoutez un log `pool_wait_ms` élevé pour `payment` et citez-le dans le rapport.
5. Rédigez un rapport de 1 page : impact, chronologie, top 3 hypothèses avec preuves et statut (confirmée/écartée/à vérifier), donnée manquante, test de confirmation et action de suivi.

**Ce que chaque étape cherche à démontrer** : l'étape 1 pose un jeu contrôlé où la cause est connue de vous mais pas du script ; l'étape 2 vérifie que la méthode (temps propre, tri des hypothèses, filtre chronologique) retrouve ce que l'intuition soupçonne. L'étape 3 oblige à distinguer une victime amont (`edge`, `checkout`) d'un coupable aval (`payment`) et à comprendre pourquoi `ledger` est éliminé par son temps propre. L'étape 4 corrige un piège fréquent : un événement postérieur à l'incident ne peut pas en être la cause sans mécanisme rétroactif, et un log `pool_wait_ms` donne le mécanisme qui manquait. L'étape 5 transforme le classement en rapport auditable où chaque affirmation est reliée à une preuve ou marquée « à vérifier ».

```python
#!/usr/bin/env python3
import random
from collections import defaultdict
from datetime import datetime, timezone

rng = random.Random(11)
T0 = datetime(2026, 12, 24, 10, 0, tzinfo=timezone.utc).timestamp()
SERVICES = ["edge", "checkout", "payment", "ledger"]
PARENT = {"edge": None, "checkout": "edge", "payment": "checkout", "ledger": "payment"}

def make_traces(group, start_offset, incident):
    traces = []
    for n in range(20):
        base_ms = {"edge": 40, "checkout": 30, "payment": 20, "ledger": 8}
        if incident:
            base_ms.update({"edge": 420, "checkout": 390, "payment": 350, "ledger": 10})
        spans, start_ms = [], int((T0 + start_offset + n * 3) * 1000)
        parent_id = None
        for svc in SERVICES:
            sid = f"{group}-{n}-{svc}"
            dur = max(1, int(base_ms[svc] + rng.gauss(0, base_ms[svc] * 0.05)))
            spans.append({"trace_id": f"{group}-{n}", "span_id": sid, "parent_id": parent_id,
                          "service": svc, "start_ms": start_ms, "dur_ms": dur})
            parent_id = sid
            start_ms += 5
        traces.append(spans)
    return traces

def p95(values):
    vals = sorted(values)
    return vals[min(len(vals) - 1, int(0.95 * (len(vals) - 1)))]

def summarize(traces):
    self_times = defaultdict(list)
    edges = set()
    for trace in traces:
        by_id = {s["span_id"]: s for s in trace}
        child_sum = defaultdict(int)
        for s in trace:
            child_sum[s["parent_id"]] += s["dur_ms"]
            if s["parent_id"]:
                edges.add((by_id[s["parent_id"]]["service"], s["service"]))
        for s in trace:
            self_times[s["service"]].append(s["dur_ms"] - child_sum[s["span_id"]])
    return {s: p95(v) for s, v in self_times.items()}, sorted(edges)

before, edges = summarize(make_traces("before", 0, False))
after, _ = summarize(make_traces("incident", 1200, True))   # incident à T0 + 20 min
ranking = sorted(((after[s] - before[s], s, before[s], after[s]) for s in SERVICES), reverse=True)
incident_start_ms = int((T0 + 1200) * 1000)
events = [
    {"time": T0 + 900, "service": "payment", "type": "deploy", "version": "2.4.1"},
    {"time": T0 + 1320, "service": "inventory", "type": "deploy", "version": "1.7.0"},
]
candidates = [e for e in events if e["time"] * 1000 <= incident_start_ms]
print("arêtes:", edges)
print("p95 temps propre avant/après (ms):")
for delta, svc, b, a in ranking:
    print(f"  {svc:8s} {b:5.1f} -> {a:5.1f}  (+{delta:.1f})")
last = max(candidates, key=lambda e: e["time"]) if candidates else None
print("candidat changement antérieur:", {**last, "time": datetime.fromtimestamp(last["time"], tz=timezone.utc).isoformat()} if last else None)
```

**Lecture pas à pas du script RCA** :

1. **Génération** : `SERVICES` et `PARENT` décrivent la chaîne `edge → checkout → payment → ledger`. Pour chaque trace (20 requêtes par groupe), chaque span reçoit un `trace_id` commun, un `span_id` unique et un `parent_id` qui pointe vers le span précédent. Les durées normales ajoutent une petite variation gaussienne (±5 %). En mode `incident`, les durées de `edge`, `checkout` et `payment` explosent, `ledger` reste à 10 ms.
2. **Horodatage simplifié** : `start_ms` avance de 5 ms par span et ne représente pas une vraie imbrication temporelle (un enfant devrait démarrer après son parent et finir avant lui). Le script n'utilise pas ces dates pour calculer les durées ; il suppose la chaîne linéaire et calcule `self = dur - somme(durées des enfants)`. C'est un modèle pédagogique, pas un reconstructeur de trace complet.
3. **`summarize()`** construit `child_sum[parent_id]` pour soustraire les enfants de chaque span, collecte les arêtes `(parent.service, enfant.service)` et calcule le p95 des temps propres par service, séparément avant/après.
4. **`ranking`** trie les services par `after - before` décroissant. Avec les valeurs par défaut, `payment` passe d'environ 13 ms à 364 ms (+351), `checkout` de ~12 à ~71 ms (+59), `edge` de ~16 à ~74 ms (+58), `ledger` reste autour de 10 ms (+2). Le classement identifie le lieu du travail ajouté, pas encore la cause.
5. **Changements candidats** : `events` contient le déploiement `payment 2.4.1` à `T0 + 900 s` (15 min, avant l'incident à `T0 + 1 200 s`) et `inventory 1.7.0` à `T0 + 1 320 s` (après le début). Le filtre `e["time"] * 1000 <= incident_start_ms` élimine `inventory` ; `max` choisit le changement antérieur le plus récent.
6. **Limites** : le script ne compare pas les versions (aucun span de la version 2.4.0 vs 2.4.1), ne lit pas de logs, ne teste pas de rollback et ne calcule pas d'intervalle de confiance sur les p95. `payment` est **candidat** ; il manque le mécanisme (`pool_wait_ms`, timeouts) et un test contrefactuel pour confirmer. **Piège** : ajouter un déploiement à `T0 + 1 150 s` changerait le « dernier antérieur » sans qu'il soit causal ; la précédence seule ne suffit pas.

**Résultat attendu** : `payment` a le plus fort delta de temps propre ; `edge` et `checkout` augmentent aussi mais surtout à cause de l'attente aval ; `ledger` reste autour de 10 ms. Le déploiement `payment 2.4.1` précède l'incident ; `inventory` est postérieur et doit être exclu. Le script ne prouve pas la causalité : il classe des hypothèses. La confirmation exige les logs `pool_wait_ms`, la comparaison des versions ou un rollback contrôlé.

**Critères de réussite** : rapport avec chronologie, preuves citées (IDs de trace, métriques, événement), hypothèse principale et hypothèses rejetées avec raison, donnée manquante et test de confirmation. Vous devez pouvoir expliquer pourquoi un service amont peut sembler plus lent sans être la cause.

## 4.5 Quiz

1. Quelle différence entre temps total d'un span et temps propre ? Pourquoi le temps propre aide-t-il au RCA ?
2. Pourquoi une corrélation temporelle entre un déploiement et une panne ne suffit-elle pas à conclure ?
3. Comment le graphe de services aide-t-il à distinguer symptôme amont et cause aval ?
4. Quelles précautions prendre avant de donner des logs et des traces à un LLM pour un résumé d'incident ?
5. Pourquoi un changement postérieur au début de l'incident est-il généralement exclu comme cause ?

<details>
<summary>Réponses</summary>

1. Le temps total inclut l'attente des appels enfants ; le temps propre soustrait la durée des enfants directs et mesure le travail du service lui-même. Il évite d'accuser un service aval rapide alors que l'appelant passe son temps dans les retries, un verrou ou un pool saturé.
2. Parce que la coïncidence est possible : un autre changement, une hausse de charge ou un facteur externe peut être la vraie cause. Il faut un mécanisme plausible, un gradient entre versions/instances et idéalement un test de confirmation (rollback, canary, comparaison de configuration).
3. Le graphe montre le chemin des appels et permet de remonter du symptôme (edge lent) vers la cause (payment qui attend son pool) ou l'inverse ; il distingue aussi les dépendances partagées (DNS, base) qui touchent plusieurs branches.
4. Traiter les preuves comme des données non fiables (injection possible), minimiser les données sensibles, ne pas inclure de secrets, demander des citations et un schéma strict, journaliser le prompt/la sortie, valider les affirmations et garder un humain pour la conclusion et l'action.
5. Parce que la cause doit précéder l'effet ; un changement postérieur peut être une réaction à l'incident (hotfix, rollback) ou une coïncidence. Un événement postérieur peut aggraver, mais il n'explique pas le début.

</details>

> **À retenir**
>
> - **Le graphe et le temps propre localisent** ; la latence globale d'un service amont n'est pas une preuve de sa culpabilité.
> - **Corréler début, changement, mécanisme et gradient** ; un changement antérieur est un candidat, pas une condamnation.
> - **Un LLM résume des preuves, il ne les remplace pas** : citations, schéma, données non fiables, validation humaine.
<!-- DETAIL:FIN -->
