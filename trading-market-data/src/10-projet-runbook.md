# Module 10 : Projet réel et runbook

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir** : Un système de trading se livre avec son dossier de conception, ses contrats et ADR, ses exigences chiffrées et ses preuves traçables. Un critère d'acceptation est observable et reproductible ; une preuve est liée à une version de code, de configuration et de données. Le rejeu n'est déterministe que si toutes les entrées (ticks, carnets, référentiels, versions) sont figées. Le runbook se construit par symptôme, se teste par un tiers et se versionne ; cutover, migration et décommissionnement sont réversibles, avec un seul émetteur d'ordres par compte. Le TCO et l'exploitabilité font partie de la conception, pas de l'après-coup.

## 3. La construction mentale

![Cycle de vie d'un ordre et runbook](assets/diagrams/cycle-vie-ordre.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **10.1 Dossier de conception, contrats et décisions d'architecture**
- **10.2 Critères d'acceptation, traçabilité et preuves**
- **10.3 Rejeu déterministe et données de référence**
- **10.4 Runbook, cutover et décommissionnement**
- **10.5 Coût, exploitabilité et pièges du projet**
- **Pièges fréquents du projet**

## 4. Le mécanisme réel

### 10.1 Dossier de conception, contrats et décisions d'architecture

Le projet final relie toutes les briques : ingestion du market data, reconstruction du carnet, décision, contrôles pré-trade, envoi d'ordres, gestion des accusés et exécutions, stockage des ticks, supervision, sécurité et conformité. Le livrable n'est pas seulement du code : c'est un **système exploitable**, avec une architecture, des contrats, des preuves et des procédures. Le **dossier de conception** versionné décrit les venues, symboles, sessions, flux, schémas de messages, séquences, files, budgets de latence, limites de risque, dépendances, modes de défaillance et choix. Il inclut un schéma de topologie, les identités, les secrets (par référence), les environnements et les procédures de déploiement. Un ingénieur qui n'a pas participé au projet doit pouvoir comprendre et exploiter le système à sa lecture.

Les **contrats** sont aussi explicites entre composants internes qu'avec la venue : schémas de messages avec version, unités (prix en ticks ou centimes, quantités entières, timestamps en nanosecondes avec domaine), contraintes (champs obligatoires, bornes, cardinalités), garanties de livraison (au plus une fois, au moins une fois, exactly-once avec idempotence), ordres de séquence, règles de compatibilité et exemples valides et invalides. Un contrat sans test de validation n'est pas un contrat. C'est souvent à l'interface entre le carnet, la décision et le risque que naissent les incohérences.

Les **ADR** (*Architecture Decision Records*, décisions d'architecture) consignent le problème, les options, les critères, la décision, les conséquences et les conditions de révision : choix d'un bus de messages, d'un format binaire, d'un modèle de stockage, d'une topologie active/passive ou active/active, d'un mécanisme d'idempotence, d'une stratégie de partitionnement. Une décision réversible se reprend à faible coût ; une décision irréversible (format de données historique, protocole de session, modèle d'identité) mérite davantage de preuves. La revue d'architecture associe exploitation, sécurité et risque, pas seulement des développeurs.

Les **exigences non fonctionnelles** sont chiffrées : budget de latence par étage, débit soutenu et en rafale, disponibilité attendue, RTO/RPO, rétention, capacité de stockage, nombre de symboles, limites de la venue, coût mensuel cible, niveau de sécurité, observabilité et maintenabilité. « Rapide », « fiable » ou « scalable » ne sont pas des exigences. Reliez chaque exigence à un test d'acceptation et à une preuve ; si une exigence n'est pas mesurable en recette, indiquez la méthode de mesure en production et le risque résiduel assumé.

### 10.2 Critères d'acceptation, traçabilité et preuves

Un **critère d'acceptation** est observable, reproductible et défini avant l'exécution : condition initiale, action, résultat attendu, tolérance, preuve. « Le carnet est correct » n'en est pas un ; « après un snapshot et le rejeu de 10 000 incréments avec 3 gaps injectés, le carnet reconstruit est identique au carnet de référence sur tous les niveaux et la séquence finale est 20 007 » en est un. Les tests couvrent chemins nominaux, erreurs, limites, pannes et transitions : démarrage à froid, warm-up, gap, reconnexion, doublon, timeout, rejet, exécution partielle, saturation, rotation de secret, rollback et rejeu.

La **matrice de traçabilité** relie besoin, exigence, test, résultat, preuve et responsable. Une exigence sans test est un risque non couvert ; un test sans exigence peut être exploratoire mais ne prouve pas l'acceptation. Pour chaque preuve, indiquez emplacement, format, horodatage, version du code et de la configuration, et environnement. Un rapport sans version d'artefact ni jeu de données n'est pas une preuve exploitable.

| Domaine | Preuve attendue | Tolérance exemple | Piège |
| --- | --- | --- | --- |
| Latence | histogrammes avec charge, `n`, fenêtre | p99 <= budget à charge cible | moyenne seule, charge fermée |
| Intégrité carnet | replay + comparaison de référence | 0 écart sur séquences | ignorer les gaps injectés |
| Risk | scénarios limites et rejets | 100 % des limites testées | cas nominal seulement |
| Reconnexion | coupure + ordres en vol | 0 doublon, 0 ordre inconnu non résolu | ne pas tester l'accusé perdu |
| Sécurité | scan, SBOM, signature, audit | 0 constat bloquant | preuve non liée à l'artefact |
| Rollback | exercice chronométré | RTO respecté, réconciliation OK | procédure jamais exécutée |

### 10.3 Rejeu déterministe et données de référence

Le projet doit démontrer sa **rejouabilité** : à partir des ticks stockés, on doit pouvoir reconstruire un carnet et rejouer une décision dans les mêmes conditions. Un rejeu reproductible fige toutes les entrées : ticks avec timestamps de venue et de réception, carnets initiaux, **données de référence** (symboles, `tick_size`, `lot_size`, calendriers, limites), versions de schéma, code et artefacts, configuration, graine de génération, paramètres de stratégie, fuseau et domaine d'horloge. Rendez explicites ou éliminez les facteurs non déterministes : heure courante, aléatoire non seedé, cache partagé, ordre d'itération d'un dictionnaire ou d'une file concurrente.

Organisez le rejeu en trois niveaux : **rejeu brut** (relire les événements, vérifier décodage et séquences), **rejeu de carnet** (reconstruire les carnets et comparer aux snapshots de référence), **rejeu de décision** (exécuter la stratégie et comparer les ordres émis, contrôles pré-trade inclus). Pour chaque niveau, définissez le critère de comparaison : égalité exacte des champs, tolérance sur les timestamps, ensemble des ordres ou métriques agrégées. Une comparaison qui ignore les timestamps peut manquer un changement de latence ; une égalité exacte des identifiants peut échouer à cause d'un compteur non réinitialisé. Le stockage préserve l'ordre et les versions (Parquet partitionné, colonnes typées, schéma compatible, provenance) ; les données historiques ne sont pas modifiées en place. Pour les données sensibles ou personnelles, appliquez minimisation, chiffrement et rétention, et anonymisez tout rejeu de production en environnement de développement.

### 10.4 Runbook, cutover et décommissionnement

Un **runbook** utile est organisé par **symptôme**, pas seulement par composant : pas de ticks, latence élevée, gap, session down, accusé manquant, position divergente, rejets en masse, kill switch actif, stockage saturé, alerte sécurité. Pour chaque symptôme, donnez signaux observables, questions de qualification, actions immédiates ordonnées, actions interdites, critères d'escalade, propriétaire, commandes paramétrées et preuves à collecter. Les commandes ne contiennent ni identifiants en dur ni secrets : les variables viennent de l'environnement ou d'un outil qui résout les identifiants via le coffre.

Le diagnostic procède par élimination : cohérence temporelle et fraîcheur, connectivité et authentification, séquences et carnet, files et capacité, risque et limites, stockage. Ne redémarrez jamais un composant avant d'avoir conservé journaux et état, et vérifiez si le redémarrage peut réémettre des ordres ou perdre un carnet en cours de rattrapage. Incluez des **arbres de décision** simples : par exemple, si un gap est récupérable par snapshot en moins de `X` ms, resynchroniser et reprendre ; sinon geler la stratégie et escalader. Fixez `X` selon le risque et la volatilité, pas au hasard, et testez le runbook avec une personne qui n'a pas écrit le système : les ambiguïtés et connaissances tacites apparaissent immédiatement. Datez et versionnez-le ; un runbook périmé est dangereux.

Une **migration** (nouvelle passerelle, nouveau format, nouveau stockage, nouvelle venue) se fait par étapes réversibles : préparer les deux chemins, exécuter en parallèle ou en ombre, comparer, basculer un périmètre limité, étendre, puis décommissionner. Le **cutover** prévoit fenêtre, gel des changements, communication, plan de retour arrière et réconciliation post-bascule. Si deux systèmes peuvent envoyer des ordres, un seul doit y être autorisé pour chaque compte à tout instant, avec un fencing vérifiable. La migration de données suit **expand/contract** : ajouter le nouveau schéma sans casser les lecteurs, écrire dans les deux formats pendant une période, migrer par lots avec reprise et contrôle de comptage, basculer la lecture, puis retirer l'ancien format après vérification. Le décommissionnement révoque les identifiants, archive ou supprime les données selon la rétention, et met à jour inventaire, runbooks, alertes et tests : un ancien système oublié avec une connexion active est une porte dérobée.

### 10.5 Coût, exploitabilité et pièges du projet

Le **TCO** (coût total de possession) dépasse la facture de calcul : stockage des ticks et des journaux, réplication, bande passante et multicast, licences, environnements de recette, observabilité, coffre et HSM, audits, astreinte et coût des incidents. Modélisez le coût unitaire (par gigaoctet ingéré, par million de messages, par symbole, par ordre) et vérifiez qu'il reste compatible avec la valeur de la stratégie. Une rétention trop longue sans compression ni archivage coûte plus que la valeur des données ; trop courte, elle empêche rejeu et conformité. La **capacité** se dimensionne avec les pics, les réplicas, les snapshots, les compactions, les rejeux et la marge d'exploitation ; n'oubliez pas les rafales (réindexation, rattrapage après panne, rejeu de plusieurs jours). Pour chaque composant, sachez quel est le premier goulot d'étranglement et quelle action le soulage : horizontal, vertical, archivage ou réduction de périmètre.

L'**exploitabilité** se conçoit dès l'architecture : journaux structurés, métriques, traces, sondes de santé, commandes de diagnostic, sauvegarde et restauration, drainage, moyen de désactiver proprement un composant. Un système sans mode lecture seule ni moyen de geler une stratégie individuellement oblige à des arrêts brutaux. Un **Operational Readiness Review** avant mise en production vérifie : runbook testé, astreinte formée, alertes acquittées, accès contrôlés, sauvegardes restaurées, rollback exercé. Le go/no-go est une décision nommée, horodatée et documentée, fondée sur les preuves et les risques résiduels, pas sur une démonstration.

### Pièges fréquents du projet

- **Livrer seulement du code** : ni dossier de conception, ni contrats versionnés, ni runbook exécutable.
- **Confondre démonstration et preuve** : un « ça marche » verbal sans version d'artefact ni données de test.
- **Rejeu dépendant de l'heure courante, d'un fichier modifié à la main ou d'un ordre non déterministe**.
- **Runbook jamais exécuté** par quelqu'un d'autre que son auteur, ou procédure de rollback non chronométrée.
- **Cutover sans fencing** : deux systèmes autorisés à envoyer sur le même compte.
- **Ancien système encore connecté** après décommissionnement, credentials non révoqués.

## 5. L'application

**Objectifs du chapitre**

- Assembler les briques du cours dans une plateforme de market data et de passerelle d'ordres.
- Produire un dossier de conception, un runbook et des preuves d'acceptation.
- Définir les critères de mise en production, de basculement et de rollback.
- Réaliser l'atelier final : valider les preuves et rendre un verdict.

**Mise en pratique guidée**

- **10.2 Atelier : Valider les preuves finales** — vérifier les preuves minimales et rendre un verdict de mise en production.
  - Étapes : Extension de l'atelier : preuves pondérées, hypothèses et coût · Post-mortem de projet et préparation de l'exploitation · Pièges fréquents du projet

## 6. La vérification

1. Quels éléments composer le dossier de conception ?
2. Quelles preuves sont nécessaires avant la production ?
3. Pourquoi le rejeu doit-il être reproductible ?
4. Que doit contenir le runbook de reconnexion ?
5. Pourquoi un verdict automatique ne suffit-il pas ?

> **À retenir**
> Le livrable d'une plateforme de trading est un **système prouvé et réversible** : architecture, contrats, runbook, preuves d'acceptation, sécurité et rollback. La mise en production est une décision humaine fondée sur des preuves, pas sur un feu vert automatique.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Assembler les briques du cours dans une plateforme de market data et de passerelle d'ordres.
> - Produire un dossier de conception, un runbook et des preuves d'acceptation.
> - Définir les critères de mise en production, de basculement et de rollback.
> - Réaliser l'atelier final : valider les preuves et rendre un verdict.

**Durée** : 5 h · **Prérequis** : modules 1 à 9 · **Atelier associé** : projet final.

## 10.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 9, savoir lire un dossier d'architecture, un tableau de métriques et une procédure d'exploitation ; les notions de preuve et de cutover sont définies ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Dossier de conception | Document versionné : flux, schémas, sessions, budgets, risques, modes de panne, décisions | Permet de relire et défendre le système sans dépendre d'une personne |
| ADR | Décision d'architecture avec contexte, options, choix et conséquences | Trace pourquoi on a choisi tel protocole, telle colocation ou tel stockage |
| Contrat / schéma | Définition explicite des messages, champs, unités et versions | Une incompatibilité de contrat peut produire un ordre ou un tick faux |
| Rejeu déterministe | Rejouer les mêmes données et la même version de code donne le même résultat | Prouve qu'un incident peut être analysé et qu'un backtest est reproductible |
| Données de référence | Référentiels des instruments, venues, horaires, ticks sizes, calendars | Un référentiel périmé rejette ou transforme mal les ordres |
| Preuve d'acceptation | Test ou mesure reproductible qui autorise le go-live | Un « ça marche » verbal ne survit pas à une revue ou un incident |
| Traçabilité | Lien entre exigence, conception, test, preuve et version | Permet de savoir quelle preuve couvre quel risque |
| Runbook | Procédure de démarrage, diagnostic, reconnexion, réconciliation, bascule, rollback | Le système doit rester exploitable quand l'auteur n'est pas disponible |
| Migration / cutover | Passage contrôlé de l'ancien au nouveau système, avec bascule et retour | Un cutover non testé peut bloquer les ordres ou perdre des exécutions |
| Rollback / roll-forward | Retour arrière / correction en avançant | Exige des preuves et une procédure testée, pas une intuition |
| Go/no-go | Revue formelle des preuves et risques résiduels avant mise en production | Décision nommée, horodatée et documentée |
| TCO | Coût total : matériel, réseau, baie, licences, exploitation, support | Un gain de latence doit être justifié par sa valeur et son coût durable |
| Post-mortem | Analyse sans blâme et plan d'actions après incident | Ferme la boucle entre exploitation et conception |

### Schéma : du marché à la preuve opérationnelle

```text
market data -> carnet -> décision -> contrôles risk -> order entry -> venue -> exécution
                                                                    |
stockage ticks + journaux d'audit + réconciliation <----------------+
         |
         v
rejeu déterministe -> preuves (p99, gaps, rejeu, rollback, sécurité)
         |
         v
revue go/no-go -> cutover/canary -> exploitation -> runbook -> post-mortem
```

> **En production / hedge fund** : Le dossier de conception et le runbook sont des livrables de première classe, versionnés avec le code. Chaque preuve est liée à une version de code, de configuration et de données ; les exercices de panne (perte de session, gap, position divergente, rollback) sont chronométrés. En revue finale, on demande moins « combien de tests passent ? » que « quelle preuve couvre ce risque et comment le sait-on ? ».
>
> **Erreur de débutant** : Livrer seulement du code, considérer qu'une démo vaut une preuve d'acceptation, ou rédiger un runbook que personne n'a exécuté. Un rejeu qui dépend d'un fichier modifié à la main ou d'une horloge locale n'est pas déterministe.
>
> **À savoir expliquer** : Ce qui rend un rejeu déterministe, comment une exigence se relie à une preuve et à une version, ce que contient un runbook utile en incident, et comment se décide un go/no-go. Expliquez aussi pourquoi un cutover exige un plan de rollback et comment le TCO influence les choix de latence.

Le projet final relie les flux : ingestion de market data, reconstruction de carnet, décision, contrôles pré-trade, envoi d'ordres, gestion des accusés et exécutions, stockage des ticks, supervision, sécurité et conformité. Le livrable n'est pas seulement du code : c'est un **système exploitable** avec une architecture, des contrats, des preuves et des procédures.

Le **dossier de conception** décrit les venues, les symboles, les sessions, les flux, les schémas de messages, les séquences, les files, les budgets de latence, les limites de risque, les dépendances, les modes de défaillance et les choix. Il inclut un schéma de topologie, les identités, les secrets, les environnements et les procédures de déploiement.

Le **runbook** contient : vérifications avant ouverture, ordre de démarrage, contrôles de santé, diagnostic par symptôme, gestion des gaps, reconnexion, réconciliation, kill switch, basculement, rollback, contacts et escalade. Les commandes et les identifiants de configuration doivent être paramétrés, pas mémorisés.

Les **preuves d'acceptation** sont mesurables : latence tick-to-trade sous budget à la charge cible, taux de gaps récupérés, zéro écart de réconciliation sur la fenêtre de test, contrôles pré-trade testés, kill switch testé, audit complet, sécurité sans constat bloquant, et rollback réussi. Une preuve non mesurée n'existe pas.

### Architecture, contrats et décisions

Le dossier d'architecture doit permettre à un ingénieur qui n'a pas participé au projet de comprendre le système et de l'exploiter. Commencez par le contexte et les flux : sources de market data, protocoles, venues, frontières de confiance, composants de décision, de risque, de passerelle d'ordres, de stockage, de supervision et de reporting. Décrivez chaque composant par sa responsabilité, son état, ses entrées/sorties, ses contrats, ses dépendances, son budget de latence et son mode de défaillance. Un schéma unique trop détaillé devient illisible ; préférez un schéma de contexte, un schéma de conteneurs et des séquences pour les flux critiques (ingestion, décision, ordre, accusé, exécution, gap, reconnexion, réconciliation).

Les **contrats** incluent les schémas de messages avec version, les unités (prix en ticks ou en centimes, quantités entières, timestamps en nanosecondes avec domaine), les contraintes (champs obligatoires, bornes, cardinalités), les garanties de livraison (au plus une fois, au moins une fois, exactly-once avec idempotence), les ordres de séquence, les règles de compatibilité et les exemples valides et invalides. Un contrat sans test de validation n'est pas un contrat. Les contrats entre composants internes doivent être aussi explicites que ceux avec la venue : c'est souvent à l'interface entre le carnet, la décision et le risk que naissent les incohérences.

Les **décisions d'architecture** (ADR) consignent le problème, les options, les critères, la décision, les conséquences et les conditions de révision. Exemples : choix d'un bus de messages, d'un format binaire, d'un modèle de stockage, d'une topologie active/passive ou active/active, d'un mécanisme d'idempotence, d'une stratégie de partitionnement. Une décision réversible a un coût de retour arrière ; une décision irréversible (format de données historique, protocole de session, modèle d'identité) mérite plus de preuves. La revue d'architecture doit inclure un représentant exploitation, un représentant sécurité et un représentant risk, pas seulement des développeurs.

Les **exigences non fonctionnelles** sont chiffrées : budget de latence par étage, débit soutenu et en rafale, disponibilité attendue, RTO/RPO, rétention, capacité de stockage, nombre de symboles, limites de la venue, coût mensuel cible, niveau de sécurité, observabilité et maintenabilité. « Rapide », « fiable » ou « scalable » ne sont pas des exigences. Reliez chaque exigence à un test d'acceptation et à une preuve. Si une exigence ne peut pas être mesurée dans l'environnement de recette, indiquez la méthode de mesure en production et le risque résiduel.

### Critères d'acceptation et traçabilité

Un critère d'acceptation doit être **observable**, **reproductible** et **défini avant l'exécution** : condition initiale, action, résultat attendu, tolérance, preuve. « Le carnet est correct » n'est pas un critère ; « après un snapshot et le replay de 10 000 incréments avec 3 gaps injectés, le carnet reconstruit est identique au carnet de référence sur tous les niveaux et la séquence finale est 20 007 » en est un. Les tests d'acceptation couvrent les chemins nominaux, les erreurs, les limites, les pannes et les transitions : démarrage à froid, warm-up, gap, reconnexion, doublon, timeout, rejet, exécution partielle, saturation, rotation de secret, rollback, rejeu.

Construisez une **matrice de traçabilité** reliant besoin, exigence, test, résultat, preuve et responsable. Une exigence sans test est un risque non couvert ; un test sans exigence peut être un test exploratoire utile mais ne prouve pas l'acceptation. Pour chaque preuve, indiquez l'emplacement, le format, l'horodatage, la version du code et de la configuration, et l'environnement. Les résultats de tests doivent être reproductibles : un rapport sans version d'artefact ni jeu de données n'est pas une preuve exploitable.

| Domaine | Preuve attendue | Tolérance exemple | Piège |
|---|---|---|---|
| Latence | histogrammes avec charge, n, fenêtre | p99 <= budget à charge cible | moyenne seule, charge fermée |
| Intégrité carnet | replay + comparaison de référence | 0 écart sur séquences | ignorer les gaps injectés |
| Risk | scénarios limites et rejets | 100 % des limites testées | tester seulement le cas nominal |
| Reconnexion | scénario coupure + ordres en vol | 0 doublon, 0 ordre inconnu | ne pas tester l'accusé perdu |
| Sécurité | scan, SBOM, signature, audit | 0 constat bloquant | preuve non liée à l'artefact |
| Rollback | exercice chronométré | RTO défini, réconciliation OK | procédure jamais exécutée |

### Coût, capacité et exploitation

Le **coût total** d'une plateforme de trading dépasse la facture de calcul : stockage des ticks et des journaux, réplication, bande passante et multicast, licences, environnements de recette, outils d'observabilité, coffre et HSM, audits, temps d'astreinte et coût des incidents. Modélisez le coût unitaire (par gigaoctet ingéré, par million de messages, par symbole, par ordre) et vérifiez qu'il reste compatible avec la valeur de la stratégie. Une rétention trop longue sans compression ni archivage peut coûter plus que la valeur des données ; une rétention trop courte peut empêcher le rejeu et la conformité.

La **capacité** se dimensionne avec les pics, les réplicas, les snapshots, les compactions, les rejeux et la marge d'exploitation. N'oubliez pas les coûts de rafale : une réindexation, un rattrapage après panne ou un rejeu de plusieurs jours consomment beaucoup plus que le régime nominal. Documentez les profils de charge, les limites de la venue, les quotas et les procédures de montée en charge. Pour chaque composant, sachez quel est le goulot d'étranglement en premier et quelle action le soulage (horizontal, vertical, archivage, réduction de périmètre).

L'**exploitabilité** se conçoit dès l'architecture : journaux structurés, métriques, traces, sondes de santé, commandes de diagnostic, procédures de sauvegarde et restauration, mécanisme de drainage, moyens de désactiver proprement un composant. Un système sans mode « lecture seule » ou sans moyen de geler une stratégie individuellement oblige à des arrêts brutaux. Prévoyez des points de contrôle d'exploitation dans les revues de conception et un **Operational Readiness Review** avant la mise en production : runbook testé, astreinte formée, alertes acquittées, accès vérifiés, sauvegardes restaurées, rollback exercé.

## 10.1 Rejeu, preuves et runbook

Le **projet** doit aussi démontrer la **rejouabilité** : à partir des ticks stockés, on doit pouvoir reconstruire un carnet et rejouer une décision dans les mêmes conditions. Sans version de schéma, de configuration et de code, le rejeu n'est pas reproductible.

### Rejeu déterministe et données de référence

Un rejeu reproductible exige de figer toutes les entrées : ticks avec timestamps de venue et de réception, carnets initiaux, données de référence (symboles, tick size, lot size, calendriers, limites), versions de schéma, code et artefacts, configuration, graine de génération, paramètres de stratégie, et fuseau ou domaine d'horloge. Le rejeu doit être **déterministe** : mêmes entrées, mêmes sorties décisionnelles, mêmes messages d'ordre, aux timestamps près si l'horloge est exclue. Si le système utilise l'heure courante, l'aléatoire, un cache partagé, un ordre non déterministe de dictionnaire ou une file concurrente, rendez ces facteurs explicites ou corrigez-les avant de conclure que le rejeu est fiable.

Organisez le rejeu en trois niveaux : **rejeu brut** (relire les événements et vérifier le décodage et les séquences), **rejeu de carnet** (reconstruire les carnets et comparer aux snapshots de référence), **rejeu de décision** (exécuter la stratégie et comparer les ordres émis, avec les contrôles pré-trade). Pour chaque niveau, définissez un critère de comparaison : égalité exacte des champs, tolérance sur les timestamps, ensemble des ordres, ou métriques agrégées. Une comparaison qui ignore les timestamps peut manquer un changement de latence ; une comparaison exacte des IDs peut échouer à cause d'un compteur non réinitialisé. Documentez le critère.

Le **stockage** doit préserver l'ordre et la version : Parquet partitionné par date et par venue, colonnes typées, schéma versionné et compatible, métadonnées de provenance. Évitez de modifier les données historiques en place ; créez des versions ou des vues. Pour les données personnelles ou sensibles, appliquez la minimisation, le chiffrement et la rétention ; un rejeu de production en environnement de développement doit être anonymisé ou limité à des données synthétiques. Conservez les fichiers de référence et les snapshots nécessaires ; sans eux, le rejeu ne peut pas reconstruire l'état initial.

### Runbook : structure, diagnostic et commandes

Un runbook utile est organisé par **symptôme**, pas par composant seul. Pour chaque symptôme (pas de ticks, latence élevée, gap, session down, accuse manquant, position divergente, rejet en masse, kill switch actif, stockage saturé, alerte sécurité), donnez : signaux observables, questions de qualification, actions immédiates ordonnées, actions interdites, critères d'escalade, propriétaire, commandes paramétrées et preuves à collecter. Les commandes ne doivent pas contenir d'identifiants en dur ni de secrets ; utilisez des variables d'environnement ou un outil d'exploitation qui résout les identifiants via le coffre.

Le diagnostic procède par élimination : vérifier d'abord la cohérence temporelle et la fraîcheur, puis la connectivité et l'authentification, puis les séquences et le carnet, puis les files et la capacité, puis le risk et les limites, puis le stockage. Ne redémarrez jamais un composant avant d'avoir conservé les journaux et l'état, et vérifiez si le redémarrage peut réémettre des ordres ou perdre un carnet en cours de rattrapage. Un runbook doit inclure des **arbres de décision** simples : par exemple, si le gap est récupérable par snapshot en moins de X ms, resynchroniser et reprendre ; sinon, geler la stratégie et escalader. Définissez X en fonction du risque et de la volatilité, pas au hasard.

Les procédures de **basculement** et de **rollback** doivent préciser l'ordre exact : geler les nouveaux ordres, drainer ou annuler selon la politique, attendre les accusés, réconcilier, basculer la session ou le leader, vérifier l'identité et le fencing, reconstruire le carnet, vérifier les positions, reprendre progressivement. Chaque étape a un critère de succès et un point de non-retour. Testez le runbook avec une personne qui n'a pas écrit le système : les ambiguïtés et les connaissances tacites apparaissent immédiatement. Datez et versionnez le runbook ; un runbook périmé est dangereux.

### Migration, cutover et décommissionnement

Une migration (nouvelle passerelle, nouveau format, nouveau stockage, nouvelle venue) se fait par étapes réversibles : préparer les deux chemins, exécuter en parallèle ou en ombre, comparer, basculer un périmètre limité, étendre, puis décommissionner. Le **cutover** doit prévoir une fenêtre, un gel des changements, une communication, un plan de retour arrière et une réconciliation post-bascule. Si les deux systèmes peuvent envoyer des ordres, assurez-vous qu'un seul est autorisé à le faire pour chaque compte à tout instant, avec un fencing vérifiable.

La **migration de données** respecte expand/contract : ajouter le nouveau schéma ou champ sans casser les lecteurs, écrire dans les deux formats pendant une période, migrer par lots avec reprise et contrôle de comptage, basculer la lecture, puis retirer l'ancien format après vérification. Conservez les données sources jusqu'à validation et prévoyez un moyen de rejouer ou de restaurer. Le décommissionnement inclut la révocation des identifiants, la suppression ou l'archivage des données selon la rétention, la mise à jour de l'inventaire, des runbooks, des alertes et des tests. Un ancien système oublié avec une connexion active est une porte dérobée opérationnelle et un risque de sécurité.

## 10.2 Atelier : Valider les preuves finales

**Objectif** : vérifier les preuves minimales et rendre un verdict de mise en production.

```python
from __future__ import annotations


evidence = {
    "tick_to_trade_p99_us": 95,
    "budget_us": 120,
    "gap_recovery_rate_pct": 100,
    "reconciliation_breaks": 0,
    "risk_checks_tested": True,
    "kill_switch_tested": True,
    "audit_complete": True,
    "security_blocking_findings": 0,
    "rollback_tested": True,
    "runbook_complete": True,
}
checks = {
    "latence": evidence["tick_to_trade_p99_us"] <= evidence["budget_us"],
    "gaps": evidence["gap_recovery_rate_pct"] >= 99,
    "reconciliation": evidence["reconciliation_breaks"] == 0,
    "risk": evidence["risk_checks_tested"],
    "kill_switch": evidence["kill_switch_tested"],
    "audit": evidence["audit_complete"],
    "securite": evidence["security_blocking_findings"] == 0,
    "rollback": evidence["rollback_tested"],
    "runbook": evidence["runbook_complete"],
}
for name, ok in checks.items():
    print(f"{name}={'OK' if ok else 'KO'}")
print(f"verdict={'PRET' if all(checks.values()) else 'NON PRET'}")
```

**Travail demandé** :

1. Pourquoi un taux de gaps récupérés de 100 % sur une fenêtre de test ne garantit-il pas la production ? Quelles conditions supplémentaires ?
2. Rédigez la procédure de reconnexion : détection, décision, resynchronisation, vérification des ordres ouverts, réconciliation.
3. Un écart de réconciliation de 1 action apparaît. Est-ce bloquant ? Comment l'investiguer et le documenter ?
4. Le rollback échoue en recette. Que faites-vous avant la mise en production ?
5. Proposez trois indicateurs de santé et trois alertes pour la première semaine d'exploitation.

**Résultat attendu** : neuf `OK` et `verdict=PRET` pour le jeu de preuves fourni. En réalité, le verdict doit être confirmé par une revue humaine, un plan de communication et une fenêtre approuvée.

### Extension de l'atelier : preuves pondérées, hypothèses et coût

Le verdict binaire `PRET/NON PRET` du code principal masque la qualité des preuves : une preuve déclarée « OK » sans mesure, sans fichier source ni sans version n'a pas la même valeur qu'une preuve chiffrée et reproductible. Le bloc suivant associe à chaque preuve un poids, une source et un statut, calcule le score d'acceptation, distingue les preuves manquantes des preuves insuffisantes, et estime le coût de stockage avec les hypothèses retenues.

```python
from __future__ import annotations


evidence = {
    "latence": {"weight": 3, "status": "OK", "source": "histogrammes/run-42.json", "mandatory": True},
    "gaps": {"weight": 2, "status": "OK", "source": "tests/gaps-report.txt", "mandatory": True},
    "reconciliation": {"weight": 3, "status": "OK", "source": "recon/signoff-2026-12-24.pdf", "mandatory": True},
    "rollback": {"weight": 3, "status": "OK", "source": "drills/rollback-17.log", "mandatory": True},
    "securite": {"weight": 3, "status": "KO", "source": "audit/open-findings.md", "mandatory": True},
    "runbook": {"weight": 1, "status": "OK", "source": "runbook/v1.4.md", "mandatory": False},
}
total = sum(item["weight"] for item in evidence.values())
earned = sum(item["weight"] for item in evidence.values() if item["status"] == "OK")
mandatory_ko = [name for name, item in evidence.items() if item["mandatory"] and item["status"] != "OK"]
missing_source = [name for name, item in evidence.items() if item["status"] == "OK" and not item["source"]]
print(f"score_acceptation={earned}/{total}={earned / total:.1%}")
print(f"mandatory_ko={sorted(mandatory_ko)}")
print(f"missing_source={sorted(missing_source)}")
print(f"verdict={'PRET' if not mandatory_ko and not missing_source and earned / total >= 0.8 else 'NON PRET'}")

budget_go = 803.09
replicas = 3
compression = 2.5
retention_days = 30
raw_go_day = budget_go * compression / replicas
archived_go = raw_go_day * retention_days
print(f"stockage_moyen_estime_go_jour={raw_go_day:.2f} taille_30j={archived_go:.1f} Go")
print(f"hypotheses=pic_x4,replicas={replicas},compression={compression},retention={retention_days}j")
```

Notez que ce calcul réutilise une hypothèse de stockage avec pic : en acceptation, documentez si le chiffre retenu est une moyenne, un pic ou une enveloppe de capacité. Un verdict `NON PRET` avec un score de 83 % illustre le principe des **contrôles obligatoires** : une preuve de sécurité manquante ne se compense pas par la qualité des autres. Le score ne remplace ni la revue humaine ni la décision d'exploitation.

### Post-mortem de projet et préparation de l'exploitation

Avant la mise en production, faites un post-mortem de la phase de projet : quels tests ont révélé des défauts tard, quelles hypothèses de latence ou de capacité se sont révélées fausses, quels incidents de recette ont eu lieu, quelles actions restent ouvertes. Le post-mortem n'est pas un rapport de faute : il identifie les contrôles qui manquaient et les connaissances à transférer. Inventoriez aussi les **risques résiduels** acceptés : un fournisseur non audité, une dépendance non patchée, un scénario de panne non testé, une charge de pointe estimée mais non mesurée. Chaque risque accepté a un propriétaire, une justification et une date de réexamen.

Préparez la première semaine d'exploitation avec un plan de surveillance renforcée : revue quotidienne des métriques, des gaps, des rejets, des positions et des alertes ; astreinte identifiée ; critères de sortie de la période de stabilisation ; et procédure de retour arrière toujours disponible. Définissez les indicateurs et alertes de la semaine 1 : par exemple, taux de gaps récupérés, p99 tick-to-trade à la charge réelle, écarts de réconciliation, nombre d'ordres rejetés, latence de reconnexion, dérive d'horloge. Fixez un seuil d'escalade et une revue de fin de semaine pour décider si le périmètre peut être étendu.

Le **rejeu de production** doit être rester possible après la mise en production : conservez les ticks, les décisions, les ordres et les configurations avec leur version. Un rejeu qui ne fonctionne que sur les données de test ne prouve rien sur la production. Testez périodiquement un rejeu d'une journée récente et comparez les résultats à la trace de production ; un écart devient une opportunité de détecter une dérive de configuration, de code ou de données de référence.

### Pièges fréquents du projet

- **Preuve auto-déclarée** : un tableau de « OK » sans fichier, sans date et sans version n'est pas une preuve.
- **Recette trop propre** : pas de gaps, pas de doublons, pas de rafales, pas de coupures ; le système semble prêt mais échoue au premier incident.
- **Rejeu non déterministe** : horloge, aléatoire, concurrence ou ordre de dictionnaire non maîtrisés.
- **Runbook théorique** : jamais exécuté par une personne différente de l'auteur, commandes non testées.
- **Rollback non testé** : documenté mais jamais chronométré avec des ordres en vol et un schéma migré.
- **Coût oublié** : réplicas, snapshots, rejeux, observabilité, recette et astreinte absents du budget.
- **Transition d'exploitation** : pas de propriétaire, pas d'astreinte, pas de canal ni de procédure de passation.

### Lecture pas à pas de l'atelier 10 et du verdict final

| Étape / preuve | Ce qu'elle vérifie | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Preuves fonctionnelles | Cycle ordre, carnet, risk, stockage et rejeu | Neuf `OK` sur le jeu fourni | Une démo manuelle ne remplace pas un test reproductible |
| Rejeu déterministe | Même code, même schéma, mêmes données donnent le même résultat | Résultat identique, version tracée | Dépendre d'un fichier modifié, d'une horloge locale ou d'un ordre non déterministe |
| Performance | p99 tick-to-trade et tick-to-ack sous budget | Mesures dans les seuils et la marge | Comparer des percentiles de régimes de marché différents |
| Résilience | Perte de session, gap, ordre inconnu, rollback | Procédures exécutées avec temps borné | Scénario de panne non testé ou rollback jamais rejoué |
| Sécurité / conformité | Séparation des rôles, secrets, audit et preuves conservées | Aucun constat bloquant | Considérer un contrôle déclaré sans preuve d'exécution |
| Coût et capacité | Capacité sûre, stockage, marge et TCO | Décision argumentée | Retenir le maximum mesuré sans réserve pour panne ou pic |
| Runbook et exploitation | Commandes, diagnostic, contacts, bascule, kill switch | Mode d'emploi testé par une autre personne | Runbook non relu ou chemins non paramétrés |
| Extension pondérée | Preuves critiques pondérées, hypothèses et incertitudes | Verdict robuste, pas seulement une moyenne | Un score global élevé peut masquer une preuve critique manquante |
| Verdict | Synthèse et décision humaine | `verdict=PRET` pour le jeu fourni, avec revue humaine | Confondre « prêt techniquement » et « autorisé à ouvrir » |

La méthode attendue est moins « le script affiche PRET » que « voici la preuve, sa version, son résultat, ce qu'elle ne couvre pas et qui l'a revue ». Classez les preuves par criticité (intégrité des ordres, sécurité, capacité, reprise) et refusez un go-live si une preuve bloquante est manquante, même si la moyenne pondérée est bonne.

### Dépannage

- **Preuves incomplètes** : tests non exécutés, logs manquants, horodatage incohérent ou environnement non représentatif.
- **Rejeu non reproductible** : version de schéma, de code ou de configuration absente.
- **Rollback non testé** : procédure théorique, données non sauvegardées ou sessions non réconciliées.

## 10.3 Quiz

1. Quels éléments composer le dossier de conception ?
2. Quelles preuves sont nécessaires avant la production ?
3. Pourquoi le rejeu doit-il être reproductible ?
4. Que doit contenir le runbook de reconnexion ?
5. Pourquoi un verdict automatique ne suffit-il pas ?

> **À retenir**
> Le livrable d'une plateforme de trading est un **système prouvé et réversible** : architecture, contrats, runbook, preuves d'acceptation, sécurité et rollback. La mise en production est une décision humaine fondée sur des preuves, pas sur un feu vert automatique.
<!-- DETAIL:FIN -->
