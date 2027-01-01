# Module 10 — Projet réel et runbook

> [← Module 9](10-module-9-securite-trading.md) · [Index](README.md) · [Examen final →](12-examen-final.md)

## 📖 Leçon du jour

**Durée** : 5 h · **Prérequis** : modules 1 à 9 · **Atelier** : projet final.

Ce module ne t'apprend pas une brique de plus : il te demande de les assembler en une **plateforme exploitable**. Tu vas relier l'ingestion de market data, la reconstruction du carnet, la décision, les contrôles pré-trade, la passerelle d'ordres, le stockage des ticks, la supervision, la sécurité et la conformité. À la fin, tu dois pouvoir produire un dossier de conception, un runbook, des preuves d'acceptation et un **verdict de mise en production** défendable.

> 💡 **Idée clé** : le livrable n'est pas « du code qui marche en démo », c'est un **système exploitable, prouvé et réversible** : architecture, contrats, runbook, preuves d'acceptation, sécurité et rollback.

## 🏭 L'analogie du prof : l'avion et son dossier de navigabilité

Un avion ne vole pas parce que quelqu'un l'a vu décoller une fois. Il vole parce qu'il existe un dossier de conception, un manuel de vol, des checklists de décollage et d'urgence, des essais de panne, un journal de maintenance, et un pilote qui n'a pas construit l'appareil. Le runbook, c'est la checklist ; les preuves d'acceptation, le carnet de vol ; le go/no-go, l'autorisation de vol signée ; le cutover, un changement de moteur avec procédure de retour arrière. Si seul l'ingénieur qui a construit l'avion sait le faire décoller, l'appareil reste au sol : c'est exactement ce que tu dois éviter.

## 10.1 Architecture, contrats et décisions

Le **dossier de conception** est versionné. Il décrit les venues, symboles, sessions, flux, schémas de messages, séquences, files, budgets de latence, limites de risque, dépendances, modes de défaillance et choix, ainsi que la topologie, les identités, les secrets, les environnements et les procédures de déploiement. Commence par le contexte et les flux : sources, protocoles, venues, frontières de confiance, composants de décision, de risque, de passerelle, de stockage, de supervision et de reporting. Pour chaque composant, décris la responsabilité, l'état, les entrées/sorties, les contrats, les dépendances, le budget de latence et le mode de défaillance. Un schéma unique trop détaillé devient illisible : préfère un schéma de contexte, un schéma de conteneurs et des séquences pour les flux critiques (ingestion, décision, ordre, accusé, exécution, gap, reconnexion, réconciliation).

📐 **[Schéma : cycle de vie d'un ordre, de la décision à l'exécution et à la réconciliation](diagrams/cycle-vie-ordre.svg)**

Un **contrat** précise les schémas de messages versionnés, les unités (prix en ticks ou centimes, quantités entières, timestamps en nanosecondes avec domaine), les contraintes (champs obligatoires, bornes, cardinalités), les garanties de livraison (au plus une fois, au moins une fois, exactly-once avec idempotence), les ordres de séquence, les règles de compatibilité et des exemples valides et invalides. Un contrat sans test de validation n'est pas un contrat. Les contrats internes sont aussi explicites qu'avec la venue : c'est souvent à l'interface carnet → décision → risk que naissent les incohérences.

Une **décision d'architecture** (ADR) consigne le problème, les options, les critères, la décision, les conséquences et les conditions de révision. Exemples : choix d'un bus de messages, d'un format binaire, d'un modèle de stockage, d'une topologie active/passive ou active/active, d'un mécanisme d'idempotence, d'une stratégie de partitionnement. Distingue le réversible de l'irréversible : un format de données historique, un protocole de session ou un modèle d'identité coûtent cher à défaire et méritent plus de preuves. La revue d'architecture doit inclure un représentant exploitation, un représentant sécurité et un représentant risk, pas seulement des développeurs.

Les **exigences non fonctionnelles** sont chiffrées : budget de latence par étage, débits soutenu et en rafale, disponibilité, RTO/RPO, rétention, capacité, nombre de symboles, limites de la venue, coût mensuel cible, sécurité, observabilité et maintenabilité. « Rapide », « fiable » ou « scalable » ne sont pas des exigences. Relie chacune à un test d'acceptation et à une preuve ; si elle n'est pas mesurable en recette, documente la méthode de mesure en production et le risque résiduel.

## 10.2 Critères d'acceptation et traçabilité

Un critère d'acceptation est **observable**, **reproductible** et **défini avant l'exécution** : condition initiale, action, résultat attendu, tolérance, preuve. « Le carnet est correct » n'en est pas un. En revanche, « après un snapshot et le replay de 10 000 incréments avec 3 gaps injectés, le carnet reconstruit est identique au carnet de référence sur tous les niveaux et la séquence finale est 20 007 » en est un. Les tests d'acceptation couvrent les chemins nominaux, les erreurs, les limites, les pannes et les transitions : démarrage à froid, warm-up, gap, reconnexion, doublon, timeout, rejet, exécution partielle, saturation, rotation de secret, rollback, rejeu.

Construis une **matrice de traçabilité** qui relie besoin, exigence, test, résultat, preuve et responsable. Une exigence sans test est un risque non couvert ; un test sans exigence peut être exploratoire, mais ne prouve pas l'acceptation. Pour chaque preuve, indique l'emplacement, le format, l'horodatage, la version du code et de la configuration, et l'environnement. Un rapport sans version d'artefact ni jeu de données n'est pas une preuve exploitable.

| Domaine | Preuve attendue | Tolérance exemple | Piège |
|---|---|---|---|
| Latence | histogrammes avec charge, n, fenêtre | p99 ≤ budget à charge cible | moyenne seule, charge fermée |
| Intégrité carnet | replay + comparaison de référence | 0 écart sur séquences | ignorer les gaps injectés |
| Risk | scénarios limites et rejets | 100 % des limites testées | tester seulement le cas nominal |
| Reconnexion | scénario coupure + ordres en vol | 0 doublon, 0 ordre inconnu | ne pas tester l'accusé perdu |
| Sécurité | scan, SBOM, signature, audit | 0 constat bloquant | preuve non liée à l'artefact |
| Rollback | exercice chronométré | RTO défini, réconciliation OK | procédure jamais exécutée |

> ⚠️ **Piège** : une preuve non mesurée n'existe pas. Un tableau de « OK » sans fichier, sans date et sans version est une déclaration, pas une preuve.

## 10.3 Coût, capacité et exploitation

Le **coût total** dépasse la facture de calcul : stockage des ticks et journaux, réplication, bande passante et multicast, licences, recette, observabilité, coffre et HSM, audits, astreinte et incidents. Modélise le **coût unitaire** (par Go ingéré, million de messages, symbole, ordre) et vérifie qu'il reste compatible avec la valeur de la stratégie. Une rétention trop longue sans compression ni archivage coûte plus que les données ; trop courte, elle empêche le rejeu et la conformité.

La **capacité** se dimensionne avec les pics, réplicas, snapshots, compactions, rejeux et une marge d'exploitation. N'oublie pas les rafales : réindexation, rattrapage après panne ou rejeu de plusieurs jours consomment bien plus que le régime nominal. Documente profils de charge, limites de la venue, quotas et montée en charge. Pour chaque composant, sache quel est le goulot d'étranglement et quelle action le soulage : horizontal, vertical, archivage ou réduction de périmètre.

L'**exploitabilité** se conçoit dès l'architecture : journaux structurés, métriques, traces, sondes de santé, diagnostic, sauvegarde et restauration, drainage, désactivation propre. Un système sans mode « lecture seule » ni moyen de geler une stratégie individuellement impose des arrêts brutaux. Prévois un **Operational Readiness Review** avant la production : runbook testé, astreinte formée, alertes acquittées, accès vérifiés, sauvegardes restaurées, rollback exercé.

## 10.4 Rejeu déterministe et données de référence

Le projet doit démontrer la **rejouabilité** : à partir des ticks stockés, on doit pouvoir reconstruire un carnet et rejouer une décision dans les mêmes conditions. Sans version de schéma, de configuration et de code, le rejeu n'est pas reproductible. Un rejeu fiable fige toutes les entrées : ticks avec timestamps de venue et de réception, carnets initiaux, données de référence (symboles, tick size, lot size, calendriers, limites), versions de schéma, code et artefacts, configuration, graine de génération, paramètres de stratégie, fuseau ou domaine d'horloge.

```mermaid
flowchart TD
    MD["Market data"] --> BOOK["Carnet"]
    BOOK --> DEC["Décision"]
    DEC --> RISK["Contrôles risk"]
    RISK --> OE["Order entry"]
    OE --> VENUE["Venue"]
    VENUE --> EXEC["Exécution"]
    OE --> STORE["Stockage : ticks, journaux d'audit, réconciliation"]
    VENUE --> STORE
    STORE --> REPLAY["Rejeu déterministe"]
    REPLAY --> PROOF["Preuves : p99, gaps, rejeu, rollback, sécurité"]
    PROOF --> REVIEW["Revue go/no-go"]
    REVIEW --> CUT["Cutover / canary"]
    CUT --> OPS["Exploitation et runbook"]
    OPS --> PM["Post-mortem"]
```

Le rejeu doit être **déterministe** : mêmes entrées, mêmes sorties décisionnelles, mêmes messages d'ordre, aux timestamps près si l'horloge est exclue. Si ton système utilise l'heure courante, l'aléatoire, un cache partagé, un ordre non déterministe de dictionnaire ou une file concurrente, rends ces facteurs explicites ou corrige-les avant de conclure que le rejeu est fiable. Organise-le en trois niveaux : **brut** (relire les événements, vérifier décodage et séquences), **carnet** (reconstruire et comparer aux snapshots de référence), **décision** (exécuter la stratégie, comparer les ordres émis avec les contrôles pré-trade).

Pour chaque niveau, choisis un critère de comparaison : égalité exacte des champs, tolérance sur les timestamps, ensemble des ordres ou métriques agrégées. Une comparaison qui ignore les timestamps peut manquer un changement de latence ; une comparaison exacte des IDs peut échouer sur un compteur non réinitialisé. Documente le critère. Le stockage préserve l'ordre et la version : Parquet partitionné par date et par venue, colonnes typées, schéma versionné et compatible, provenance. Ne modifie pas l'historique en place : crée des versions ou des vues. Pour les données personnelles ou sensibles, applique minimisation, chiffrement et rétention ; un rejeu de production en développement doit être anonymisé ou synthétique. Conserve snapshots et fichiers de référence, sinon tu ne peux pas reconstruire l'état initial.

## 10.5 Runbook : structure, diagnostic et commandes

Un runbook utile est organisé par **symptôme**, pas par composant. Pour chaque symptôme — pas de ticks, latence élevée, gap, session down, accusé manquant, position divergente, rejet en masse, kill switch actif, stockage saturé, alerte sécurité — donne : signaux observables, questions de qualification, actions immédiates **ordonnées**, actions interdites, critères d'escalade, propriétaire, commandes paramétrées et preuves à collecter. Les commandes ne contiennent ni identifiant en dur ni secret : utilise des variables d'environnement ou un outil qui résout les identifiants via le coffre (`VENUE="${VENUE:?}"`, jamais de secret dans la ligne de commande).

Le diagnostic procède par **élimination** : d'abord cohérence temporelle et fraîcheur, puis connectivité et authentification, puis séquences et carnet, puis files et capacité, puis risk et limites, puis stockage. Ne redémarre jamais un composant avant d'avoir conservé les journaux et l'état, et vérifie si le redémarrage peut réémettre des ordres ou perdre un carnet en cours de rattrapage.

| Symptôme | Premiers signaux à qualifier | Ordre de priorité |
|---|---|---|
| Pas de ticks / gap | séquences, fraîcheur, compteurs NIC/switch | marquer le carnet, geler, resynchroniser |
| Latence élevée | histogrammes par étage, files, charge | localiser l'étage avant de toucher au code |
| Accusé manquant | ordres ouverts, `ClOrdID`, session | réconcilier avant tout retry |
| Position divergente | ordres, exécutions, positions | geler, réconcilier, corriger avec trace |
| Stockage saturé | rétention, compression, réplicas | soulager sans casser le rejeu |

Le runbook inclut des **arbres de décision** simples : si le gap est récupérable par snapshot en moins de X ms, resynchronise et reprends ; sinon, gèle la stratégie et escalade. Définis X selon le risque et la volatilité, pas au hasard. Les procédures de **basculement** et de **rollback** précisent l'ordre exact : geler les nouveaux ordres, drainer ou annuler, attendre les accusés, réconcilier, basculer session ou leader, vérifier identité et fencing, reconstruire le carnet, vérifier les positions, reprendre progressivement. Chaque étape a un critère de succès et un point de non-retour. Teste le runbook avec une personne qui n'a pas écrit le système : les ambiguïtés et connaissances tacites apparaissent vite. Date et versionne-le ; un runbook périmé est dangereux.

## 10.6 Migration, cutover et décommissionnement

Une migration (nouvelle passerelle, nouveau format, nouveau stockage, nouvelle venue) se fait par étapes **réversibles** : préparer les deux chemins, exécuter en parallèle ou en ombre, comparer, basculer un périmètre limité, étendre, puis décommissionner. Le **cutover** prévoit une fenêtre, un gel des changements, une communication, un plan de retour arrière et une réconciliation post-bascule. Si les deux systèmes peuvent envoyer des ordres, assure-toi qu'un seul est autorisé à le faire pour chaque compte à tout instant, avec un **fencing vérifiable**.

La **migration de données** suit le modèle expand/contract : ajouter le schéma ou champ sans casser les lecteurs, écrire dans les deux formats, migrer par lots avec reprise et contrôle de comptage, basculer la lecture, puis retirer l'ancien format après vérification. Conserve les données sources jusqu'à validation et prévois de rejouer ou restaurer. Le **décommissionnement** inclut la révocation des identifiants, la suppression ou l'archivage selon la rétention, la mise à jour de l'inventaire, des runbooks, des alertes et des tests. Un ancien système oublié avec une connexion active est une porte dérobée opérationnelle et un risque de sécurité.

📐 **[Schéma : frontières de confiance, identités et contrôles du runbook](diagrams/securite-trading.svg)**

```mermaid
flowchart TD
    A["Fenêtre de cutover ouverte"] --> B{"Preuves obligatoires OK ?"}
    B -->|"Non"| N["Reporter : pas de go"]
    B -->|"Oui"| C["Geler les nouveaux ordres"]
    C --> D["Drainer ou annuler, attendre les accusés"]
    D --> E["Réconcilier ordres et positions"]
    E --> F{"Écart de réconciliation ?"}
    F -->|"Oui"| R["Rollback : revenir à l'ancien chemin, réconcilier"]
    F -->|"Non"| G["Basculer session ou leader, vérifier identité et fencing"]
    G --> H{"Carnet reconstruit et positions justes ?"}
    H -->|"Non"| R
    H -->|"Oui"| I["Reprendre progressivement, canary"]
    I --> J{"Surveillance OK sur la fenêtre ?"}
    J -->|"Non"| R
    J -->|"Oui"| K["Étendre, puis décommissionner l'ancien"]
    R --> L["Post-mortem et nouvelle fenêtre"]
```

## 10.7 Atelier 10 — valider les preuves finales

**Objectif** : vérifier les preuves minimales et rendre un verdict de mise en production. Le script principal croise dix mesures et neuf contrôles : latence (`tick_to_trade_p99_us` 95 µs contre un budget de 120 µs), gaps (`gap_recovery_rate_pct` 100 ≥ 99), réconciliation (0 écart), risk, kill switch, audit, sécurité (0 constat bloquant), rollback et runbook. Pour ce jeu, les neuf contrôles sortent `OK` et le verdict est `PRET`.

**Travail demandé** : pourquoi 100 % de gaps récupérés sur une fenêtre de test ne garantit-il pas la production ? Rédige la procédure de reconnexion (détection, décision, resynchronisation, ordres ouverts, réconciliation). Un écart d'une action apparaît : bloquant ? comment l'investiguer ? Le rollback échoue en recette : que fais-tu ? Propose trois indicateurs et trois alertes pour la semaine 1.

> 🏦 **En production** : le verdict `PRET` du jeu fourni doit être confirmé par une revue humaine, un plan de communication et une fenêtre approuvée. « Prêt techniquement » n'est pas « autorisé à ouvrir ».

### Preuves pondérées, hypothèses et coût

Le verdict binaire masque la qualité des preuves : un « OK » sans mesure, source ni version ne vaut pas une preuve chiffrée et reproductible. L'extension associe à chaque preuve un **poids**, une **source**, un **statut** et un caractère **obligatoire**. Dans l'exemple du cours, latence, réconciliation, rollback et sécurité pèsent 3, gaps 2, runbook 1 (`mandatory: False`), soit 15 points. La sécurité étant `KO`, le score est 12/15 et le verdict **NON PRET** : les preuves obligatoires `KO` et les preuves `OK` sans source sont listées séparément, et le seuil de score (0,8) ne compense jamais une preuve critique manquante.

Le calcul de coût réutilise les hypothèses du cours : budget de pointe `803,09 Go/j`, `3` réplicas, compression `2,5`, rétention `30` jours. Le script reconstruit le débit quotidien au pic (`803,09 × 2,5 / 3 = 669,24 Go/j`), puis la taille archivée sur 30 jours (`669,24 × 30 = 20 077,2 Go`, soit environ 20 To). En acceptation, documente si le chiffre retenu est une **moyenne**, un **pic** ou une **enveloppe de capacité** : ici les hypothèses sont `pic_x4`, `replicas=3`, `compression=2.5`, `retention=30j`. Le score ne remplace ni la revue humaine ni la décision d'exploitation.

### Post-mortem de projet et préparation de l'exploitation

Avant la mise en production, fais un **post-mortem de la phase de projet** : quels tests ont révélé des défauts trop tard, quelles hypothèses de latence ou de capacité se sont révélées fausses, quels incidents de recette ont eu lieu, quelles actions restent ouvertes. Ce n'est pas un rapport de faute : il identifie les contrôles manquants et les connaissances à transférer. Inventorie les **risques résiduels acceptés** (fournisseur non audité, dépendance non patchée, scénario non testé, pic estimé mais non mesuré) ; chacun a un propriétaire, une justification et une date de réexamen.

Prépare la **première semaine** avec une surveillance renforcée : revue quotidienne des métriques, gaps, rejets, positions et alertes ; astreinte identifiée ; critères de sortie de la période de stabilisation ; retour arrière disponible. Indicateurs et alertes : gaps récupérés, p99 tick-to-trade à charge réelle, écarts de réconciliation, ordres rejetés, latence de reconnexion, dérive d'horloge. Fixe un seuil d'escalade et une revue de fin de semaine avant d'étendre le périmètre. Le **rejeu de production** doit rester possible : conserve ticks, décisions, ordres et configurations versionnés, teste périodiquement une journée récente et compare à la trace de production pour détecter une dérive.

### Pièges fréquents du projet

- **Preuve auto-déclarée** : un tableau de « OK » sans fichier, date ni version n'est pas une preuve.
- **Recette trop propre** : pas de gaps, doublons, rafales ni coupures ; le système semble prêt mais échoue au premier incident.
- **Rejeu non déterministe** : horloge, aléatoire, concurrence ou ordre de dictionnaire non maîtrisés.
- **Runbook théorique** : jamais exécuté par quelqu'un d'autre que l'auteur, commandes non testées.
- **Rollback non testé** : documenté mais jamais chronométré avec des ordres en vol et un schéma migré.
- **Coût oublié** : réplicas, snapshots, rejeux, observabilité, recette et astreinte hors budget.
- **Transition d'exploitation** : pas de propriétaire, d'astreinte, de canal ni de passation.

### Lecture pas à pas de l'atelier 10 et du verdict final

| Étape / preuve | Ce qu'elle vérifie | Sortie attendue | Piège |
|---|---|---|---|
| Preuves fonctionnelles | cycle ordre, carnet, risk, stockage, rejeu | neuf `OK` sur le jeu fourni | une démo manuelle ne remplace pas un test reproductible |
| Rejeu déterministe | même code, schéma, données → même résultat | résultat identique, version tracée | dépendre d'un fichier modifié, d'une horloge locale |
| Performance | p99 tick-to-trade et tick-to-ack sous budget | mesures dans les seuils et la marge | comparer des percentiles de régimes différents |
| Résilience | perte de session, gap, ordre inconnu, rollback | procédures exécutées, temps borné | scénario non testé, rollback jamais rejoué |
| Sécurité / conformité | rôles, secrets, audit, preuves conservées | aucun constat bloquant | contrôle déclaré sans preuve d'exécution |
| Coût et capacité | capacité sûre, stockage, marge, TCO | décision argumentée | retenir le maximum mesuré sans réserve |
| Runbook et exploitation | commandes, diagnostic, contacts, bascule | mode d'emploi testé par une autre personne | runbook non relu, chemins non paramétrés |
| Extension pondérée | poids, sources, hypothèses, incertitudes | verdict robuste, pas une moyenne | un score élevé masque une preuve critique manquante |
| Verdict | synthèse et décision humaine | `PRET` pour le jeu fourni, avec revue humaine | confondre « prêt techniquement » et « autorisé à ouvrir » |

La méthode attendue est moins « le script affiche PRET » que « voici la preuve, sa version, son résultat, ce qu'elle ne couvre pas et qui l'a revue ». Classe les preuves par criticité (intégrité des ordres, sécurité, capacité, reprise) et refuse le go-live si une preuve bloquante manque, même si la moyenne pondérée est bonne.

### Dépannage

- **Preuves incomplètes** : tests non exécutés, logs manquants, horodatage incohérent, environnement non représentatif.
- **Rejeu non reproductible** : version de schéma, de code ou de configuration absente.
- **Rollback non testé** : procédure théorique, données non sauvegardées ou sessions non réconciliées.

## 🧠 Vérifie ta compréhension

1. Quels éléments composent le dossier de conception ?

<details><summary>Voir la réponse</summary>

Venues, symboles, sessions, flux, schémas de messages, séquences, files, budgets de latence, limites de risque, dépendances, modes de défaillance et choix, plus topologie, identités, secrets, environnements et procédures de déploiement. Chaque composant est décrit par sa responsabilité, son état, ses entrées/sorties, ses contrats, ses dépendances, son budget de latence et son mode de défaillance.

</details>

2. Quelles preuves sont nécessaires avant la production ?

<details><summary>Voir la réponse</summary>

Une latence tick-to-trade p99 sous budget à la charge cible, un taux de gaps récupérés mesuré (le script accepte ≥ 99 %), zéro écart de réconciliation sur la fenêtre de test, les contrôles pré-trade testés, le kill switch testé, un audit complet, zéro constat de sécurité bloquant et un rollback réussi, chaque preuve étant liée à une version de code, de configuration et de données.

</details>

3. Pourquoi le rejeu doit-il être reproductible ?

<details><summary>Voir la réponse</summary>

Parce qu'il prouve qu'un incident peut être analysé, qu'un backtest est reproductible et qu'une dérive de configuration, de code ou de données de référence peut être détectée. Sans versions figées du schéma, du code, de la configuration et des données de référence, le même jeu de ticks ne redonne pas les mêmes décisions.

</details>

4. Que doit contenir le runbook de reconnexion ?

<details><summary>Voir la réponse</summary>

La détection (heartbeat, séquences, session), la décision (resynchroniser par snapshot et replay du tampon, ou geler et escalader selon un seuil X borné), la resynchronisation, la vérification des ordres ouverts et des accusés perdus, puis la réconciliation avant reprise. Vérifie que le redémarrage ne réémet pas d'ordres et ne perd pas le carnet en cours de rattrapage.

</details>

5. Pourquoi un verdict automatique ne suffit-il pas ?

<details><summary>Voir la réponse</summary>

Parce que le script ne mesure pas la qualité des preuves : un « OK » sans source, sans date ni version n'a pas la même valeur qu'une preuve chiffrée et reproductible. Le verdict binaire masque aussi les preuves critiques manquantes, qu'un score pondéré ne compense pas. La mise en production reste une décision humaine, avec revue, plan de communication et fenêtre approuvée.

</details>

## ✅ Synthèse

- Le livrable est un **système exploitable** : dossier de conception, contrats, runbook, preuves, sécurité et rollback, pas seulement du code.
- Un contrat sans test de validation n'est pas un contrat ; les interfaces internes (carnet → décision → risk) sont les plus exposées.
- Un critère d'acceptation est observable, reproductible, défini avant l'exécution, avec tolérance et preuve ; un verdict automatique ne remplace pas la revue humaine.
- Le rejeu se décline en trois niveaux (brut, carnet, décision) et exige des entrées figées : ticks, référentiels, versions, configuration, horloge.
- Le runbook est organisé par symptôme, testé par quelqu'un qui n'a pas écrit le système, daté et versionné.
- La séquence de cutover/rollback est ordonnée : geler, drainer, réconcilier, basculer, vérifier fencing et positions, reprendre progressivement.
- Le TCO et la capacité incluent rafales, réplicas, snapshots, rejeux et exploitation ; les preuves de coût explicitent pic ou moyenne.
- Le script de l'atelier donne neuf `OK` et `PRET` sur le jeu fourni ; l'extension pondérée montre qu'une preuve obligatoire manquante bloque malgré un score élevé.

> **À retenir** : la mise en production est une décision humaine fondée sur des preuves liées à des versions, pas sur un feu vert automatique.

> [← Module 9](10-module-9-securite-trading.md) · [Index](README.md) · [Examen final →](12-examen-final.md)
