# Module 10 — Projet réel et runbook

> [← Module 9](10-module-9-capacite.md) · [Index](README.md) · [Examen et annexes →](12-examen-annexes.md)

## 📖 Leçon du jour

Un système à faible latence n'est pas livré quand le benchmark est vert. Il est livré quand une personne de garde, réveillée à **3 h du matin**, peut comprendre ce qui se passe, diagnostiquer, décider et revenir à un état sain **sans improviser**. Ce module transforme toutes les briques du cours en un système exploitable : dossier de conception, SLO, runbook, bascule, rollback, post-mortem.

**Durée** : 5 h · **Atelier associé** : validation d'un dossier de conception et d'un runbook.

---

## ✈️ 1. Le problème : un beau système que personne ne sait exploiter

Imagine un avion de course. Il va vite. Mais si le pilote n'a pas de checklist, pas de procédure d'urgence, pas de plan de retour, et que le moindre voyant rouge déclenche une réunion, il ne décollera pas — ou il s'écrasera au premier incident.

> **L'analogie de la checklist de l'équipage :** on l'écrit **à froid**, on la teste **à blanc**, on la suit **sous stress**. En exploitation, on ne réfléchit pas à la procédure : on l'exécute.

Trois distinctions à maîtriser :

| Paire | Définition |
|-------|------------|
| **Rollback / roll-forward** | revenir à l'état précédent / corriger en avançant |
| **RTO / RPO** | temps de reprise cible / perte de données acceptée |
| **SLI / SLO** | ce qu'on mesure / ce qu'on se promet |

---

## 📦 2. Le dossier de conception et ses livrables

Un projet ne se termine pas avec un benchmark. Il se termine avec des **artefacts versionnés**, revus, avec un propriétaire et des preuves.

| Livrable | Contenu | Propriétaire | Preuve associée |
|----------|---------|--------------|-----------------|
| **Dossier de conception** | topologie, flux, budgets, composants, modes de défaillance | architecte | revue signée, ADR |
| **Inventaire / CMDB** | machines, NIC, firmware, switches, adresses, VLAN, versions | ops | export automatisé comparé à la référence |
| **Configuration** | fichiers versionnés, sysctls, IRQ, NIC, PTP, sessions | ops/dev | diff, déploiement reproductible |
| **Runbook** | démarrage, santé, diagnostic, bascule, rollback, contacts | ops | simulation par une personne non auteur |
| **Plan de capacité** | charge cible, marge, courbes, mode dégradé | performance | rapport de benchmark et saturation |
| **Dossier sécurité** | modèle de menace, contrôles, risques résiduels, exceptions | sécurité | revue, tests, matrice de contrôle |
| **Plan de test** | scénarios, critères, données, rollback | QA/dev | résultats horodatés et versions |
| **Post-mortem** | chronologie, causes, actions, prévention | incident commander | actions suivies et closes |

### ADR : garder la trace des décisions

Une **ADR** (*Architecture Decision Record*) est une courte fiche : contexte, options, décision, conséquences. Exemple :

```text
ADR-004 — Chemin de réception market data
Statut : accepté     Date : 2026-03-12
Contexte : flux multicast 250 k msg/s, budget d'ingestion 80 µs p99.
Options : (A) socket UDP + tuning kernel, (B) AF_XDP zero-copy, (C) DPDK.
Décision : (B) AF_XDP, avec chemin kernel de repli pour le contrôle.
Conséquences : pilote compatible requis, UMEM en hugepages, apprentissage
de l'outillage AF_XDP, observabilité spécifique à construire.
```

Une décision sans date, sans alternative et sans conséquence est un slogan.

---

## 🎯 3. SLI, SLO, budget d'erreur et burn rate

### Définitions

- **SLI** (*Service Level Indicator*) : une mesure précise d'un comportement observable.
- **SLO** (*Service Level Objective*) : la cible associée sur une fenêtre.
- **Budget d'erreur** : la quantité de dégradation tolérée avant de considérer le SLO menacé.
- **Burn rate** : la vitesse à laquelle tu consommes ce budget par rapport au rythme toléré.

### Exemples de SLI/SLO pour un flux de trading

| SLI | Définition | SLO indicatif | Alerte |
|-----|------------|---------------|--------|
| Latence d'ingestion | p99 matériel → application sur 5 min | < budget, 99,9 % du temps | burn rate rapide, p99 > 80 % du budget |
| Latence de bout en bout | p99 décision + émission | < budget | dépassement sur 2 fenêtres |
| Intégrité market data | gaps non récupérés / messages | 0 gap non récupéré | tout gap non récupéré |
| Disponibilité session | temps session opérationnelle | 99,95 % par mois | perte de session ou heartbeat |
| Précision horaire | offset PTP absolu | < seuil, 100 % du temps | offset > 50 % du seuil |
| Taux d'erreur technique | rejets techniques / requêtes | < 10⁻⁶ | toute erreur sur flux d'ordres |
| Capacité | charge / capacité sûre | < 70 % nominal | > 80 % ou marge < 15 % |

Un SLO comme « p99 < 250 µs pendant 99,9 % des fenêtres de 5 minutes » est **actionnable**. Une moyenne mensuelle ne l'est pas.

### Le budget d'erreur, chiffré

Un SLO de 99,9 % autorise environ **43 minutes de dépassement par mois** (sur 30 jours). Si tu consommes 5 % de ce budget en une heure, tu vas 36 fois plus vite que le rythme toléré : c'est un **burn rate élevé**, qui doit alerter **avant** l'épuisement du budget.

```text
budget mensuel = (1 − 0,999) × 30 × 24 × 60 ≈ 43,2 minutes
burn rate sur 1 h = (temps dégradé dans l'heure) / (1 h × 0,001)
```

**Ce que le budget d'erreur permet de décider :**

- s'il reste du budget : on peut continuer à déployer et innover ;
- s'il est presque épuisé : gel des changements non critiques, priorité à la fiabilité ;
- s'il est dépassé : revue, plan d'action, éventuellement rollback de la dernière modification.

### Les alertes utiles

- **Alertes de burn rate** multi-fenêtres (rapide sur 5 min, lente sur 6 h) : détectent une dégradation soutenue sans crier sur un pic isolé.
- **Alertes préventives** : marge de capacité, profondeur de file, dérive de latence, offset PTP, avant le dépassement du budget.
- **Alertes d'action** : pas « CPU à 70 % » mais « le p99 de ce flux dépasse 80 % du budget depuis 2 fenêtres ».

---

## 📘 4. Le runbook exploitable

### Structure minimale

1. **Fiche d'identité** : service, propriétaire, astreinte, dépendances, adresses/ports (paramétrés par variables), dashboards, ADR.
2. **Prérequis et vérifications avant démarrage** : liens, horloge, hugepages, IRQ, fichiers de config.
3. **Ordre de démarrage exact** et sortie attendue à chaque étape.
4. **Vérifications de santé** : commandes + sorties attendues.
5. **Métriques et seuils** : SLI, SLO, alertes, valeurs de baseline.
6. **Diagnostic par symptôme** : renvoi vers les playbooks du module 6.
7. **Basculement** : conditions de déclenchement, commandes, durée attendue, retour arrière.
8. **Rollback** : procédure exacte, préconditions, vérifications.
9. **Contacts et escalade**, y compris un canal **hors bande**.
10. **Journal des changements** : date, auteur, motif, résultat.

### Les commandes doivent être copiables

```bash
# Variables en tête de runbook
IF=eth0
APP_PIDFILE=/run/trading/app.pid
CAPTURE_DIR=/data/captures

# Vérifications de santé (lecture seule)
ip -br link show "$IF"
ethtool "$IF" | grep -E 'Speed|Duplex|Link detected'
ethtool -S "$IF" | grep -Ei 'drop|miss|err|pause' | head
grep "$IF" /proc/interrupts
cat /proc/net/softnet_stat
ss -tin state established | head -20
chronyc tracking 2>/dev/null | grep -E 'System time|Last offset'
```

Chaque commande est accompagnée de : ce qu'elle montre, la sortie attendue, le piège. Un runbook qui suppose que l'opérateur connaît les commandes par cœur n'est pas un runbook.

### Ce que le runbook doit dire de **ne pas** faire

- ne pas lancer de capture illimitée ;
- ne pas redémarrer avant d'avoir conservé compteurs et journaux ;
- ne pas modifier l'horloge pendant une mesure ;
- ne pas désactiver le kill switch sans autorisation ;
- ne pas appliquer deux changements à la fois ;
- ne pas désactiver l'IOMMU ou un pare-feu « pour tester ».

> **Test du runbook :** fais-le exécuter par une personne qui ne connaît pas le projet. Chaque hésitation ou question devient une amélioration du document.

---

## 🚨 5. Gestion d'incident

### Sévérités

| Niveau | Définition | Exemple |
|--------|------------|---------|
| **S1** | perte d'ordres, exposition incontrôlée, arrêt total | ordres dupliqués, session primaire morte sans bascule |
| **S2** | dégradation forte d'un flux critique ou perte de redondance | p99 × 5, switch secondaire indisponible |
| **S3** | dégradation partielle sans perte financière | latence d'un flux non critique |
| **S4** | anomalie de supervision ou risque potentiel | alerte de capacité, certificat bientôt expiré |

### Rôles

- **Incident commander** : décide, coordonne, communique. Ne debug pas lui-même.
- **Opérateur** : exécute les actions (bascule, rollback, kill switch).
- **Scribe** : horodate les observations, décisions et actions.
- **Contact métier / conformité** : tient le desk et la direction informés.

En petite équipe, une personne peut cumuler des rôles, mais **la décision de rollback ou de kill switch doit être tracée avec son auteur et son motif**.

### Pendant l'incident : stabiliser d'abord, investiguer ensuite

1. **Stabiliser** : kill switch, bascule, rollback, réduction de charge. Protéger avant de comprendre.
2. **Préserver** : logs, compteurs, captures bornées, état des files, versions.
3. **Investiguer** : cause racine, sans retarder la protection.
4. **Communiquer** : factuel et régulier, même sans nouveauté — « incident confirmé, périmètre X, mesure Y en cours, prochaine mise à jour à Z ».

### Chronologie

La chronologie est un **livrable** : heure de détection, première alerte, décisions, actions, changements d'état, communications, retour à la normale.

---

## 🔄 6. Rollback, migration et réversibilité

### La réversibilité se conçoit avant le changement

Distingue les types de rollback :

- **code** : version précédente du binaire ;
- **configuration** : sysctls, IRQ, NIC, PTP, ACL ;
- **données** : schéma, fichiers, état de session ;
- **infrastructure** : DNS, routes, switch, pare-feu.

Un rollback n'est valide que s'il est **testé**, **borné dans le temps** et **compatible avec les données** écrites par la nouvelle version. Une migration de format sans compatibilité descendante peut rendre le retour impossible.

### Stratégies de déploiement

| Stratégie | Principe | Avantage | Risque / précaution |
|-----------|----------|----------|---------------------|
| **Canary** | une petite fraction du trafic sur la nouvelle version | détection précoce, blast radius réduit | biais d'échantillon, sessions non représentatives |
| **Shadow** | la nouvelle version reçoit une copie, n'émet pas | comparaison sans impact | coût, confidentialité, charge doublée |
| **Blue/green** | deux environnements, bascule du trafic | rollback rapide | coût, état de session, données partagées |
| **Feature flag** | activation progressive par fonction | contrôle granulaire | dérive de configuration, flags oubliés |
| **Migration par étapes** | déplacement progressif des flux | maîtrise de l'impact | coexistence, tests croisés |

### Critères de rollback définis à l'avance

- p99 au-delà du budget sur N fenêtres ;
- drops non nuls ou `time_squeeze` en hausse ;
- erreurs de session ou réconciliation incomplète ;
- offset PTP hors seuil ;
- anomalie de sécurité ;
- écart entre le comportement observé et le comportement attendu.

Une migration qui dure indéfiniment en mode mixte cumule les risques : fixe une **date de fin** et un plan de sortie.

---

## 💰 7. Coût total et arbitrages

Le **TCO** dépasse le prix des serveurs :

| Poste | Coût direct | Coût caché | Question à poser |
|-------|-------------|------------|------------------|
| Matériel / NIC | achat, remplacement | validation firmware, spares | combien de variantes supportées ? |
| Colocation | baie, énergie, cross-connect | déplacements, interventions | que se passe-t-il en cas de panne de site ? |
| Réseau | liens, ports switch | ingénierie, convergence, redondance | quel est le temps de bascule réel ? |
| Cloud | instances, egress, stockage | jitter, dépendances, sortie | le SLO est-il tenable sans bare metal ? |
| Observabilité | métriques, logs, captures | CPU, disque, rétention, accès | le coût est-il borné par flux ? |
| Sécurité | outils, revue, coffre | friction, rotation, incidents | le contrôle est-il testé et maintenu ? |
| Astreinte | personnel, heures | fatigue, documentation | le runbook est-il utilisable à 3 h du matin ? |

> Un composant qui économise 10 µs mais ajoute une expertise rare, une complexité d'exploitation ou un risque de sécurité peut coûter plus cher qu'il ne rapporte. Compare le **coût par transaction** ou par million de messages, à niveau de service et de risque équivalent.

---

## 📝 8. Post-mortem et amélioration continue

Un post-mortem **sans blâme** cherche les causes systémiques, pas un coupable.

### Structure

1. **Résumé** en 3 phrases.
2. **Impact chiffré** : durée, messages perdus, ordres affectés, perte financière, clients.
3. **Chronologie** détaillée (détection, alerte, décisions, actions, retour).
4. **Détection et réponse** : qu'est-ce qui a fonctionné, qu'est-ce qui a manqué ?
5. **Cause racine et facteurs contributifs** : distingue la **cause déclenchante** (un lien qui tombe) des **causes profondes** (absence de test de bascule, runbook obsolète, supervision incomplète).
6. **Ce qui a bien fonctionné**.
7. **Actions** avec propriétaire, échéance et preuve de clôture.
8. **Suivi** : revue à 30 jours.

Les actions doivent être **vérifiables** : ajouter un test de perte, corriger une affinité IRQ, réduire une rétention de capture, mettre à jour un seuil, former l'astreinte. Un post-mortem sans action suivie est un document mort.

---

## 🧪 9. Atelier — valider un dossier et un runbook

### Le dossier à auditer

Un service de market data et d'ordres a :

- un benchmark annonçant « 12 Mpps, p50 80 µs » **sans p99, sans protocole, sans version** ;
- un runbook qui dit « redémarrer le service si ça va mal » ;
- une bascule actif/passif jamais testée ;
- un rollback « on remet l'ancienne image » sans préciser la version ni l'état des sessions ;
- aucun SLO écrit, seulement « p99 < 500 µs » dans un slide ;
- un certificat de session qui expire dans 3 jours ;
- un kill switch dont personne ne sait qui peut l'actionner.

### Questions

1. Quelles preuves manquent pour un **go/no-go** ?
2. Écris un SLO actionnable pour l'ingestion, avec SLI, cible, fenêtre et alerte.
3. Rédige les 8 sections minimales du runbook.
4. Quels critères de rollback proposes-tu ?
5. Quel est le risque du certificat ? Quelle action immédiate ?
6. Comment corriger le problème du kill switch ?

<details>
<summary>Voir une correction raisonnable</summary>

**1. Preuves manquantes.** Benchmark reproductible (protocole, charge ouverte, warm-up, durée, p99/p999, variance, versions), test de bascule avec mesure des trois temps, test de rollback avec données réelles, revue de sécurité, test du kill switch, runbook testé par un tiers, SLO et alertes en place, plan de capacité et mode dégradé.

**2. SLO.** « Sur 99,9 % des fenêtres de 5 minutes, le p99 de la latence d'ingestion matériel→application reste < 80 µs, sous charge nominale. Alerte burn rate multi-fenêtres + alerte p99 > 64 µs (80 % du budget) sur 2 fenêtres consécutives. » Ajouter l'effectif minimal par fenêtre.

**3. Runbook.** Fiche d'identité et contacts ; prérequis et vérifications ; ordre de démarrage et santé ; métriques/seuils ; diagnostic par symptôme ; bascule ; rollback ; journal des changements (plus escalade hors bande).

**4. Critères de rollback.** p99 hors budget sur 2 fenêtres ; drops NIC > 0 ; `time_squeeze` en hausse ; erreurs de session ou réconciliation incomplète ; offset PTP hors seuil ; anomalie de sécurité ; comportement non conforme aux tests.

**5. Certificat.** Expiration dans 3 jours = risque de perte de session / d'authentification. Action immédiate : inventaire des sessions concernées, renouvellement et déploiement hors heures critiques, test de connexion, surveillance de l'expiration, alerte à 30/14/7 jours, documentation de la procédure de rotation.

**6. Kill switch.** Désigner les rôles autorisés, documenter le bouton et son indépendance, le tester, journaliser qui peut l'actionner et comment, vérifier qu'il fonctionne même si l'application principale ou le management est indisponible.

</details>

---

## ⚠️ 10. Pièges classiques

- **Écrire le runbook une fois et ne plus le relire.**
- **Valider un go-live sur un seul p99**, sans rollback ni test de bascule.
- **Confondre SLI et SLO** : « p99 » est un SLI, « p99 < 500 µs 99,9 % du temps » est un SLO.
- **Croire qu'un budget d'erreur est une autorisation de casser.**
- **Rollback non testé** ou incompatible avec les données écrites depuis.
- **Migration sans date de fin** ni plan de sortie.
- **Kill switch qui dépend de l'application qu'il doit arrêter.**
- **Post-mortem qui désigne un coupable** : les causes systémiques restent.
- **Négliger le TCO** : le composant le plus rapide n'est pas toujours le moins cher.

---

## 🧠 Quiz de sortie

1. Quelle différence entre SLI et SLO ? Donne un exemple.
2. Que signifie un burn rate de 10 sur une fenêtre ? Pourquoi alerter ?
3. Pourquoi le rollback doit-il être testé avec des données réelles ?
4. Quels sont les trois temps d'une bascule à mesurer ?
5. Pourquoi un post-mortem doit-il être sans blâme ?
6. Pourquoi le kill switch doit-il être indépendant de l'application ?
7. Que contient une ADR ?
8. Pourquoi une migration sans date de fin est-elle risquée ?

<details>
<summary>Voir les réponses</summary>

1. Le SLI est la mesure (par exemple le p99 de latence d'ingestion sur 5 min) ; le SLO est la cible sur une fenêtre (par exemple p99 < 80 µs pendant 99,9 % des fenêtres de 5 min).
2. Tu consommes le budget d'erreur 10 fois plus vite que le rythme toléré. Si le budget mensuel est de 43 min, tu le brûles en quelques heures ; il faut alerter et agir avant l'épuisement, pas après.
3. Parce que de nouvelles données ou un nouveau format peuvent rendre l'ancienne version incapable de reprendre l'état. Un rollback « théorique » qui corrompt les données n'est pas un rollback.
4. Détection, convergence du trafic, rétablissement applicatif (session exploitable, aucun ordre dupliqué).
5. Parce qu'il cherche les causes systémiques (procédures, outils, supervision, formation) plutôt que de punir une personne, ce qui améliore réellement la fiabilité.
6. Parce que si l'application est bloquée, saturée ou compromise, un kill switch qui en dépend ne peut pas s'actionner. Il doit fonctionner depuis un autre chemin.
7. Contexte, options envisagées, décision, conséquences. Elle est datée et versionnée.
8. Parce que la coexistence de deux versions (configuration, format, sessions) cumule les risques, la complexité et les coûts. Il faut des critères de sortie et un plan de fin.

</details>

---

## ✅ Ce que tu sais faire maintenant

- Constituer un dossier de conception avec livrables, propriétaires et preuves.
- Définir SLI, SLO, budget d'erreur et alertes de burn rate.
- Rédiger un runbook utilisable sous stress, avec commandes copiables et pièges.
- Organiser la réponse à incident : sévérités, rôles, stabilisation, chronologie.
- Concevoir un rollback testé et une migration avec critères de sortie.
- Mener un post-mortem sans blâme avec actions vérifiables.

> **À retenir :** un système faible latence est livré quand il est **exploitable** : on sait mesurer sa promesse (SLO), diagnostiquer sa dégradation (runbook), revenir en arrière (rollback testé) et apprendre de ses incidents (post-mortem). Le reste n'est qu'un benchmark.

---

[← Module 9](10-module-9-capacite.md) · [Index](README.md) · [Examen et annexes →](12-examen-annexes.md)
