# Module 10 — Projet réel et runbook

> **Objectifs**
>
> - Assembler les briques du cours dans une plateforme de market data et de passerelle d'ordres.
> - Produire un dossier de conception, un runbook et des preuves d'acceptation.
> - Définir les critères de mise en production, de basculement et de rollback.
> - Réaliser l'atelier final : valider les preuves et rendre un verdict.

**Durée** : 5 h · **Prérequis** : modules 1 à 9 · **Atelier associé** : projet final.

## 10.0 Comprendre les concepts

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

## 10.2 Atelier — Valider les preuves finales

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

### Extension de l'atelier — preuves pondérées, hypothèses et coût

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
