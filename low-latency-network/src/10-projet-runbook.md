# Module 10 : Projet réel et runbook

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

Un système n'est pas livré quand le benchmark est vert, mais quand une personne de garde, réveillée à 3 h du matin, peut comprendre ce qui se passe, décider et revenir à un état sain. Le runbook est la **checklist de l'équipage d'avion** : on l'écrit à froid, on le teste à blanc, on le suit sous stress.

- **Preuves** : p99, drops, PTP, bascule, sécurité, rollback testé.
- **Exploitation** : SLI (ce qu'on mesure) → SLO (ce qu'on promet) → alertes sur le budget d'erreur.
- **Incident** : détecter → décider (bascule, rollback, kill switch) → post-mortem sans blâme → actions datées.
- **Trois distinctions** : rollback (revenir) vs roll-forward (corriger en avançant) ; RTO (temps de reprise) vs RPO (données perdues) ; SLI vs SLO.

## 3. La construction mentale

![Runbook et architecture exploitable](assets/diagrams/architecture.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **10.1 Le dossier de conception : un livrable vérifiable**
- **10.2 Runbook, rôles et gestion d'incident**
- **10.3 SLI, SLO, budget d'erreur et décision opérationnelle**
- **10.4 Réversibilité, migration, coût et apprentissage**

## 4. Le mécanisme réel

### 10.1 Le dossier de conception : un livrable vérifiable

Un projet de réseau à faible latence ne se termine pas avec un benchmark. Il se termine avec un **système exploitable** : une architecture documentée, des métriques, des alertes, des procédures de basculement, un plan de capacité, une revue de sécurité et une preuve de rollback. Le **dossier de conception** décrit le chemin critique, les flux, les composants, les budgets, les dépendances, les modes de défaillance et les choix. Il contient un schéma de topologie (données, management, temps), les adresses et ports, les VLAN, les sessions, les horloges, les files, les cœurs, la NUMA, les limites et les procédures. Il est versionné avec le code et mis à jour à chaque changement ; une configuration modifiée à la main sans trace est un incident en attente.

Le projet final est une **passerelle de market data et d'ordres** qui assemble le cours : deux NIC, deux switches, deux sources de temps, cœurs isolés, NUMA cohérente ; entrée multicast ou TCP avec RSS, IRQ dédiées, timestamping matériel et gestion des gaps ; traitement à parsing borné, carnet et contrôles de risque sans allocation dans le chemin chaud ; sortie FIX/TCP avec `TCP_NODELAY`, pacing, buffers dimensionnés et acquittement ; exploitation avec métriques, alertes, captures déclenchées et runbook ; sécurité par moindre privilège, secrets protégés, mTLS ou réseau dédié, audit et kill switch testé ; validation par benchmark en charge ouverte, saturation, basculement et reprise.

| Section du dossier | Contenu attendu | Critère de complétude |
|---|---|---|
| Contexte et exigences | Charges, latences cibles, sécurité, contraintes réglementaires | Chiffré, versionné, validé par le métier |
| Topologie | Schéma données/management/temps, redondance, domaines de panne | Chaque composant a un secours ou un risque accepté |
| Flux et budgets | Source, destination, port, débit et latence par étage | Somme des budgets plus marge sous l'enveloppe |
| Composants | Machines, NIC, firmware, pilotes, cœurs, NUMA, switches | Versions précises, écart à la référence documenté |
| Sécurité | Modèle de menace, frontières, contrôles, secrets, audit | Risques résiduels explicites, preuves de test |
| Exploitation | Métriques, alertes, captures, runbook, astreinte | Runbook testé par un tiers, seuils justifiés |
| Réversibilité | Rollback code, configuration, données, durée | Test de rollback réussi et critères de déclenchement |
| Validation | Benchmarks, saturation, basculement, sécurité, soak | Résultats reproductibles, versions et limites consignées |
| Coût | TCO, capacité, coût par transaction, hypothèses | Comparaison documentée à une alternative |

La complétude se juge à la capacité d'un **tiers** à relire le dossier et vérifier chaque affirmation. Chaque livrable a un propriétaire, une version, une date de revue et un lien vers ses preuves : dossier de conception, inventaire et **CMDB** (*Configuration Management Database*), configuration versionnée, runbook, plan de capacité, dossier de sécurité, plan de test, post-mortem. Les changements de configuration suivent le même circuit que le code : revue, test en préproduction, fenêtre de déploiement, rollback et mise à jour du runbook.

### 10.2 Runbook, rôles et gestion d'incident

Le **runbook** est le contrat opérationnel : il permet à une personne de garde de comprendre l'état du système, de diagnostiquer et de revenir à un état sain sans improviser. Il commence par une **fiche d'identité** (service, propriétaire, astreinte, dépendances, adresses et ports paramétrés, liens vers dashboards et ADR), puis donne prérequis et vérifications avant démarrage, ordre de démarrage, contrôles de santé et sorties attendues, métriques et seuils, diagnostic par symptôme, basculement, rollback, maintenance et réponse à incident. Les commandes sont copiables, paramétrées et accompagnées de leur sortie attendue et de leurs précautions. Un bon runbook dit aussi ce qu'il ne faut **pas** faire : capture illimitée, redémarrage avant conservation des compteurs, modification d'horloge pendant une mesure, désactivation du kill switch sans autorisation, deux changements à la fois. Testez-le avec une personne qui ne connaît pas le projet : chaque hésitation devient une amélioration.

Les **rôles** se définissent avant l'incident : un responsable technique ou **incident commander** qui décide et communique, un opérateur qui exécute, un **scribe** qui horodate actions et observations, et un contact métier ou conformité. La décision de rollback ou de kill switch reste tracée avec son auteur et son motif. La **sévérité** déclenche un mode de fonctionnement : S1 (perte d'ordres, exposition incontrôlée, arrêt total), S2 (dégradation forte ou perte de redondance), S3 (dégradation partielle sans perte financière), S4 (anomalie de supervision). Séparez la **stabilisation** (kill switch, bascule, rollback, réduction de charge) de l'**investigation** de la cause racine : l'enquête ne doit pas retarder la protection du système. La **chronologie** (détection, alerte, décisions, actions, communications, retour à la normale) est un livrable, et les preuves sont conservées avant de disparaître. Les communications restent factuelles et régulières : « incident confirmé, périmètre X, mesure Y en cours, prochaine mise à jour à Z ». À la clôture, vérifiez l'état sain, la cohérence des données et sessions, le rapprochement des ordres en vol et le fonctionnement de la surveillance.

### 10.3 SLI, SLO, budget d'erreur et décision opérationnelle

Un **SLI** (*Service Level Indicator*) est une mesure précise d'un comportement observable ; un **SLO** (*Service Level Objective*) est la cible associée sur une fenêtre ; un **budget d'erreur** est la quantité de dégradation tolérée avant que le SLO soit menacé. Pour un flux de trading, les SLI pertinents sont le taux de messages traités dans le budget de latence, le p99 par étage, le taux de gaps non récupérés, le taux d'ordres rejetés pour cause technique, la disponibilité des sessions et l'offset PTP. Un SLO comme « 99,9 % des ordres traités en moins de 350 µs de bout en bout sur des fenêtres de 5 minutes, zéro perte, zéro duplication, session disponible 99,95 % du mois, offset PTP inférieur à 20 µs » est plus actionnable qu'une moyenne mensuelle. Un SLO de 99,9 % autorise environ **43 minutes** d'indisponibilité par mois, soit un budget d'erreur qu'il faut suivre activement.

Le **burn rate** compare la consommation du budget d'erreur à la vitesse tolérée. Avec un SLO de 99,9 % et 50 millions de requêtes par jour, le budget vaut `50 000 000 × 0,001 = 50 000` erreurs par jour, soit environ 2 083 par heure. Le script du module 10 montre qu'avec 500 erreurs dans l'heure le burn rate est de 0,2 (`OK`) ; avec 15 000, il monte à 7,2 (`ALERTE`) ; avec 80 000, il atteint 38,4 (`ROLLBACK`) et consomme **160 %** du budget journalier en une heure. Le SLO est épuisé même si le service reste disponible : décidez avant la fin de la fenêtre. Seuils usuels : 14,4× sur une heure en alerte critique, 6× sur six heures pour un ticket. Ajoutez des alertes **préventives** sur les précurseurs : file applicative au-delà de 60 %, p99 au-delà de 80 % du budget, marge de capacité sous 25 %, offset PTP au-delà de la moitié du seuil. Chaque alerte renvoie vers une **fiche de décision** testée : symptôme, vérifications, action immédiate, rollback, escalade, critère de sortie.

### 10.4 Réversibilité, migration, coût et apprentissage

La **réversibilité** se conçoit avant le changement. Distinguez le rollback de code, de configuration (paramètres noyau, IRQ, NIC, PTP), de données (schéma, fichiers, état de session) et d'infrastructure (DNS, routes, switch, pare-feu). Un rollback n'est valide que s'il est **testé**, borné dans le temps et compatible avec les données écrites par la nouvelle version ; une migration de format sans compatibilité descendante peut rendre le retour impossible. Les stratégies classiques sont le **canary** (petite fraction du trafic sur la nouvelle version, attention au biais d'échantillon et aux sessions non représentatives), le **shadow** (la nouvelle version reçoit une copie mais n'émet pas, coût et confidentialité en plus), le **blue/green** (deux environnements, bascule du trafic, rollback rapide mais état de session et données partagées à gérer), le **feature flag** (activation progressive par fonction, risque de dérive et de flags oubliés) et la **migration par étapes** (déplacement progressif des flux, complexité de coexistence). Le plan de migration précise phases, critères de passage, métriques, rollback par phase et durée maximale ; les critères de rollback sont définis à l'avance (p99 hors budget, drops non nuls, erreurs de session, offset PTP hors seuil, écart de réconciliation). Une migration qui dure indéfiniment en mode mixte cumule les risques : fixez une date de fin et un plan de sortie.

Le **coût total de possession** (*TCO*, *Total Cost of Ownership*) dépasse le prix des serveurs : colocation et énergie, liens, matériel, licences, cloud et sortie de données, stockage des logs, supervision, sécurité, astreinte, ingénierie et formation. Un composant qui économise 10 µs mais ajoute une expertise rare, une complexité ou un risque peut coûter plus cher qu'il ne rapporte : comparez au coût par transaction ou par million de messages, à service et risque équivalents. Un post-mortem **sans blâme** cherche les causes systémiques : conditions, décisions, signaux ignorés, procédures ambiguës, dette de configuration. Structurez-le en résumé, impact chiffré, chronologie, détection, réponse, cause racine, facteurs contributifs, ce qui a fonctionné ou manqué, actions avec propriétaire et échéance. Distinguez la cause déclenchante des causes profondes (absence de test de bascule, supervision incomplète, runbook obsolète) et suivez chaque action dans un ticket.

L'atelier final valide un dossier à partir de huit preuves : p99 210 µs pour un budget de 250 µs, taux de drop nul, offset PTP 8 µs pour un seuil de 50 µs, basculement testé, rollback testé, aucun constat de sécurité bloquant, runbook complet et marge de capacité de 25 % (seuil minimal 20 %). Le script affiche huit `OK` et `verdict=PRET`, mais ce verdict ne remplace ni une revue humaine ni un plan de communication. La validation d'un runbook se fait par **simulation** : un binôme joue l'incident (perte du grandmaster PTP, IRQ storm, rafale avec drops, perte de session FIX, bascule de switch, disque de capture plein, secret expiré, compromission suspectée) tandis qu'un observateur note les temps de détection, de qualification, d'action et de rétablissement, ainsi que les étapes non documentées. Le critère de sortie n'est pas « l'incident est résolu » mais « l'opérateur a trouvé la procédure, l'a exécutée sans improvisation dangereuse, a vérifié le résultat et a mis à jour le runbook ». Un incident de sécurité, une perte d'ordre ou une exposition non maîtrisée déclenche le kill switch ou le rollback indépendamment du budget d'erreur. Un système faible latence est **conçu, mesuré, exploité et réversible** : sans preuve de rollback, il n'est pas prêt pour la production.

> **À retenir** : Un système faible latence se juge à son dossier de conception vérifiable, son runbook testé, ses SLO mesurés et sa capacité à revenir en arrière. Définissez rôles, sévérités, preuves d'acceptation et critères de rollback avant l'incident ; suivez le burn rate et les signaux précurseurs ; et n'oubliez pas que la sécurité, la perte d'ordre ou une exposition non maîtrisée priment sur le budget d'erreur.

## 5. L'application

**Objectifs du chapitre**

- Assembler les briques du cours dans une conception complète et justifiée.
- Produire un runbook exploitable : démarrage, supervision, incident, basculement, rollback.
- Définir les preuves d'acceptation et les critères de mise en production.
- Réaliser l'atelier final : valider un dossier de conception et un runbook.

**Mise en pratique guidée**

- **10.1 Structure du projet final** — Assembler les briques du cours dans une conception complète et justifiée.
  - Étapes : Matrice des livrables et critères de complétude · Modèle d'ADR et exemple · Exemple de SLO, alertes et fiches de décision
- **10.2 Atelier : Valider un dossier et un runbook** — vérifier les preuves minimales et rendre un verdict de mise en production.
  - Étapes : Calcul du budget d'erreur et décision de rollback · Simulation d'incident et critères de sortie

## 6. La vérification

1. Quels éléments sont indispensables dans un runbook ?
2. Pourquoi le rollback doit-il être testé avant la production ?
3. Quelles preuves d'acceptation sont mesurables ?
4. Comment documenter les risques résiduels ?
5. Que faire si une preuve est manquante mais la pression de mise en production est forte ?
6. Quels rôles faut-il définir avant un incident et qui décide du rollback ?
7. Quelle différence entre SLI, SLO, budget d'erreur et burn rate ?
8. Pourquoi un rollback de code peut-il échouer après une migration de données ?
9. Que doit contenir un post-mortem sans blâme et comment suivre les actions ?
10. Quels postes de coût caché négligez-vous habituellement dans un projet faible latence ?

> **À retenir**
> Un système faible latence est **conçu, mesuré, exploité et réversible**. Le dossier de conception, le runbook, les preuves d'acceptation et le rollback font partie du livrable, pas de la décoration.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Assembler les briques du cours dans une conception complète et justifiée.
> - Produire un runbook exploitable : démarrage, supervision, incident, basculement, rollback.
> - Définir les preuves d'acceptation et les critères de mise en production.
> - Réaliser l'atelier final : valider un dossier de conception et un runbook.

**Durée** : 5 h · **Prérequis** : modules 1 à 9 · **Atelier associé** : projet final.

## 10.0 Comprendre les concepts

### Vue d'ensemble

Un système à faible latence n'est pas livré quand le benchmark est vert : il est livré quand une personne de garde, réveillée à 3 h du matin, peut comprendre ce qui se passe, diagnostiquer, décider et revenir à un état sain. Le runbook est la **checklist de l'équipage d'avion** : on l'écrit à froid, on la teste à blanc, et on la suit sous stress.

```text
  conception -> preuves techniques (p99, drops, PTP, bascule, sécurité, rollback)
        │
        ▼
  revue go/no-go ──► mise en production progressive (canary / shadow)
        │
        ▼
  exploitation : métriques SLI -> SLO -> alertes
        │
        ├── situation normale : capacité, revues, mises à jour
        └── incident : détecter -> décider (bascule, rollback, kill switch)
                       -> post-mortem sans blâme -> actions datées
```

Trois distinctions à maîtriser : **rollback** (revenir à l'état précédent, testé) et **roll-forward** (corriger en avançant) ; **RTO** (temps de reprise acceptable) et **RPO** (données que l'on accepte de perdre) ; **SLI** (ce qu'on mesure) et **SLO** (ce qu'on se promet).

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 9, savoir rédiger une procédure vérifiable et lire un tableau de bord ; les notions d'exploitation et d'incident sont définies ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Dossier de conception | Document versionné décrivant chemin critique, flux, budgets, dépendances et modes de panne | Permet de challenger et de maintenir le système sans dépendre d'une personne |
| ADR | Courte décision d'architecture avec contexte, options, choix et conséquences | Garde la trace des arbitrages (bypass, colocation, PTP) et de leur date |
| Runbook | Procédure exploitable : prérequis, démarrage, diagnostic, bascule, rollback, escalade | Transforme la connaissance en geste exécutable sous stress |
| SLI / SLO / SLA | Indicateur mesuré / objectif interne / engagement externe | Un budget de latence sans SLI mesuré est une opinion |
| Budget d'erreur | Part d'indisponibilité ou de dépassement tolérée sur une période | Arbitre la vitesse de changement et déclenche les gels de déploiement |
| Burn rate | Vitesse de consommation du budget d'erreur | Alerte avant que le SLO soit durablement violé |
| Sévérité / incident commander | Niveau d'impact / personne qui coordonne la réponse | Évite la panique et les actions contradictoires en salle de marché |
| RTO / RPO | Temps de reprise cible / perte de données acceptée | Fixe les attentes vis-à-vis de la redondance et des sauvegardes |
| Rollback / roll-forward | Revenir à l'état précédent / corriger en avançant | Le rollback doit être testé ; le roll-forward suppose une migration maîtrisée |
| Canary / shadow | Déployer sur une petite fraction / recevoir le trafic sans agir | Réduit le risque de changement sans mettre tout le chemin critique en danger |
| Cutover / go-no-go | Moment de bascule vers la nouvelle version / revue formelle d'autorisation | Point irréversible : exige preuves, critères et responsable nommé |
| Post-mortem | Analyse sans blâme des causes, de la détection et des actions | Améliore le système ; doit produire des actions datées et vérifiables |
| TCO | Coût total : matériel, baie, énergie, licences, réseau, exploitation | Un gain de 2 µs peut coûter très cher en exploitation et en complexité |
| Preuve d'acceptation | Mesure ou test reproductible qui autorise la mise en production | Un projet sans preuve de rollback n'est pas prêt pour la production |

### Schéma : preuves, mise en production et incident

```text
conception -> preuves (p99, drops, PTP, bascule, sécurité, rollback)
      |                         |
      +-------> revue go/no-go -+--> cutover/canary --> exploitation
                                                       |
                                             alerte SLO / burn rate
                                                       |
                                             incident -> diagnostic
                                             -> bascule/rollback/kill switch
                                                       |
                                                post-mortem -> actions
```

> **En production / hedge fund** : Le runbook est un artefact testé : on organise des exercices de panne (perte de PTP, de NIC, de switch, d'un flux multicast, d'un risque), on chronomètre la détection et la décision, et on met à jour les commandes et les contacts. En salle de marché, la communication vers le desk et la direction fait partie de l'incident ; chaque action est horodatée dans une chronologie commune.
>
> **Erreur de débutant** : Écrire un runbook une fois et ne jamais le relire, ou valider un go-live sur un seul p99 sans test de rollback ni de bascule. Un script « vert » ne remplace ni une revue humaine, ni une preuve de restauration.
>
> **À savoir expliquer** : Comment un SLI alimente un SLO, ce que signifie brûler son budget d'erreur, pourquoi on distingue rollback et roll-forward, et ce que contient un dossier de conception exploitable. Expliquez aussi le rôle de l'incident commander, du RTO/RPO et du post-mortem sans blâme.

Un projet de réseau à faible latence ne se termine pas avec un benchmark. Il se termine avec un **système exploitable** : une architecture documentée, des métriques, des alertes, des procédures de basculement, un plan de capacité, une revue de sécurité et une preuve de rollback. Le runbook est le contrat opérationnel : il doit permettre à une personne de garde de comprendre l'état du système, de diagnostiquer un incident et de revenir à un état sain sans improviser.

Le **dossier de conception** décrit le chemin critique, les flux, les composants, les budgets, les dépendances, les modes de défaillance et les choix. Il inclut un schéma de topologie, les adresses/ports, les VLAN, les sessions, les horloges, les files, les cœurs, la NUMA, les limites et les procédures. Il doit être versionné avec le code et mis à jour à chaque changement.

Le **runbook** contient au minimum : prérequis et vérifications avant démarrage, ordre de démarrage, vérifications de santé, métriques et seuils, diagnostic par symptôme, procédure de basculement, procédure de rollback, contacts et escalade, et un journal des changements. Les commandes doivent être copiables et testées ; les chemins et noms d'interface doivent être paramétrés, pas codés en dur dans la tête de l'opérateur.

Les **preuves d'acceptation** sont mesurables : p99 sous budget à la charge cible, zéro drop sur une durée définie, offset PTP sous seuil, basculement réussi avec perte de session bornée, capture/diagnostic fonctionnel, revue de sécurité sans constat bloquant, et test de rollback réussi. Un projet sans preuve de rollback n'est pas prêt pour la production.

### Livrables, rôles et gouvernance

Le dossier de conception et le runbook sont des **artefacts versionnés**, revus et approuvés, pas des documents personnels. Chaque livrable a un propriétaire, une version, une date de revue et un lien vers les preuves de test. Les changements de configuration passent par le même circuit que le code : revue, test en préproduction, fenêtre de déploiement, rollback et mise à jour du runbook. Une configuration modifiée à la main sans trace est un incident en attente.

| Livrable | Contenu | Propriétaire | Preuve associée |
|---|---|---|---|
| Dossier de conception | Topologie, flux, budgets, composants, modes de défaillance | Architecte | Revue de conception signée, ADR |
| Inventaire et CMDB | Machines, NIC, firmware, switches, adresses, VLAN, versions | Ops | Export automatisé comparé à la référence |
| Configuration | Fichiers versionnés, paramètres noyau, IRQ, NIC, PTP, sessions | Ops/Dev | Diff, déploiement reproductible |
| Runbook | Démarrage, santé, diagnostic, basculement, rollback, contacts | Ops | Simulation par une personne non auteur |
| Plan de capacité | Charge cible, marge, courbes, mode dégradé | Performance | Rapport de benchmark et saturation |
| Dossier sécurité | Modèle de menace, contrôles, risques résiduels, exceptions | Sécurité | Revue, tests, matrice de contrôle |
| Plan de test | Scénarios, critères, données, rollback | QA/Dev | Résultats horodatés et versions |
| Post-mortem | Chronologie, causes, actions, prévention | Incident commander | Actions suivies et closes |

Définissez les **rôles** avant l'incident : un responsable technique (incident commander) qui décide et communique, un opérateur qui exécute, un scribe qui horodate les actions et les observations, et un point de contact métier ou conformité. En petite équipe, une personne peut cumuler des rôles, mais la décision de rollback ou de kill switch doit être tracée avec son auteur et son motif. Le pouvoir d'arrêter le système doit être clair et ne pas attendre une réunion.

### SLO, SLI et budget d'erreur

Un **SLI** est une mesure précise d'un comportement observable ; un **SLO** est la cible associée sur une fenêtre ; un **budget d'erreur** est la quantité de dégradation tolérée avant de considérer le SLO comme menacé. Pour un flux de trading, les SLI pertinents sont le taux de messages traités dans le budget de latence, la latence p99 par étage, le taux de gaps non récupérés, le taux d'ordres rejetés pour cause technique, la disponibilité des sessions et l'offset PTP. Un SLO exprimé en « p99 < 250 µs pendant 99,9 % des fenêtres de 5 minutes » est plus actionnable qu'une moyenne mensuelle.

| SLI | Définition | SLO indicatif | Alerte |
|---|---|---|---|
| Latence d'ingestion | p99 hardware-to-app sur 5 min | < budget, 99,9 % du temps | Burn rate rapide, p99 > 80 % budget |
| Latence de bout en bout | p99 décision + émission | < budget | Dépassement sur 2 fenêtres |
| Intégrité market data | Gaps non récupérés / messages | 0 gap non récupéré | Tout gap non récupéré |
| Disponibilité session | Temps session opérationnelle | 99,95 % par mois | Perte de session ou heartbeat |
| Précision horaire | Offset PTP absolu | < seuil, 100 % du temps | Offset > 50 % du seuil |
| Taux d'erreur technique | Rejets techniques / requêtes | < 10⁻⁶ | Toute erreur sur flux d'ordres |
| Capacité | Charge / capacité sûre | < 70 % nominal | > 80 % ou marge < 15 % |

Le **burn rate** compare la consommation du budget d'erreur à la vitesse tolérée. Si un SLO de 99,9 % autorise 43 minutes d'indisponibilité par mois, consommer 5 % du budget en une heure correspond à un burn rate élevé (environ 36× sur une fenêtre mensuelle) et doit alerter avant que le SLO ne soit épuisé. Les alertes de burn rate évitent les faux positifs d'un seuil instantané tout en détectant une dégradation soutenue. Pour les flux critiques, ajoutez des alertes **préventives** sur la marge de capacité, la profondeur de file et la dérive de latence avant le dépassement du budget.

### Runbook exploitable : structure et rédaction

Un runbook se juge à son usage sous stress. Il commence par une **fiche d'identité** : service, propriétaire, astreinte, dépendances, adresses et ports paramétrés, horizons d'impact, liens vers les dashboards et les ADR. Puis viennent les prérequis et vérifications avant démarrage, l'ordre exact de démarrage, les vérifications de santé (commandes et sorties attendues), les métriques et seuils, les procédures de diagnostic par symptôme, de basculement, de rollback, de maintenance et de réponse à incident. Chaque commande doit être copiable, paramétrée par des variables, et accompagnée de la sortie attendue et des précautions.

Un bon runbook dit aussi ce qu'il ne faut **pas** faire : ne pas lancer de capture illimitée, ne pas redémarrer le service avant d'avoir conservé les compteurs, ne pas modifier l'horloge pendant une mesure, ne pas désactiver le kill switch sans autorisation, ne pas appliquer deux changements à la fois. Les procédures doivent être testées par une personne qui ne connaît pas le projet : chaque hésitation ou question devient une amélioration du document. Les contacts et l'escalade doivent être à jour, avec un canal de secours hors bande lorsque l'outil habituel est indisponible.

### Gestion d'incident

Qualifiez la **sévérité** selon l'impact : S1, perte d'ordres, exposition incontrôlée ou arrêt total ; S2, dégradation forte d'un flux critique ou perte de redondance ; S3, dégradation partielle sans perte financière ; S4, anomalie de supervision ou risque potentiel. La sévérité déclenche un mode de fonctionnement : qui décide, qui communique, à quelle cadence, quelles actions sont autorisées et quand arrêter. Pendant l'incident, séparez la **stabilisation** (kill switch, bascule, rollback, réduction de charge) de l'**investigation** (cause racine), et ne laissez pas l'enquête retarder la protection du système.

La chronologie est un livrable : heure de détection, première alerte, décisions, actions, changements d'état, communications, retour à la normale. Conservez les preuves avant qu'elles ne disparaissent (logs, compteurs, captures bornées, état des files, versions). Les communications doivent être factuelles et régulières, même sans nouveauté : « incident confirmé, périmètre X, mesure Y en cours, prochaine mise à jour à Z ». À la clôture, vérifiez que le système est revenu à un état sain, que les données sont cohérentes, que les sessions sont rétablies, que les ordres en vol sont rapprochés et que la surveillance fonctionne.

### Rollback, migration et réversibilité

La réversibilité se conçoit **avant** le changement. Distinguez le rollback de code (version précédente), de configuration (paramètres noyau, IRQ, NIC, PTP), de données (schéma, fichiers, état de session) et d'infrastructure (DNS, routes, switch, pare-feu). Un rollback n'est valide que s'il est testé, borné dans le temps et compatible avec les données écrites par la nouvelle version. Une migration de format ou de protocole sans procédure de compatibilité descendante peut rendre le retour impossible.

| Stratégie | Principe | Avantage | Risque / précaution |
|---|---|---|---|
| Canary | Une petite fraction du trafic sur la nouvelle version | Détection précoce, blast radius réduit | Biais d'échantillon, sessions non représentatives |
| Shadow | Nouvelle version reçoit une copie, n'émet pas | Comparaison sans impact | Coût, confidentialité, charge doublée |
| Blue/green | Deux environnements, bascule du trafic | Rollback rapide | Coût, état de session, données partagées |
| Feature flag | Activation progressive par fonction | Contrôle granulaire | Dérive de configuration, flags oubliés |
| Migration par étapes | Déplacement progressif des flux | Maîtrise de l'impact | Complexité, coexistence, tests croisés |

Le **plan de migration** précise les phases, les critères de passage, les métriques observées, le rollback par phase et la durée maximale d'une phase. Les critères de rollback sont définis à l'avance : p99 au-delà du budget, drops non nuls, erreurs de session, offset PTP hors seuil, écart de réconciliation, ou toute anomalie de sécurité. Une migration qui dure indéfiniment en mode mixte cumule les risques ; fixez une date de fin et un plan de sortie. Testez le rollback avec des données réelles ou représentatives, y compris le cas où la nouvelle version a déjà écrit des données.

### Coût total et arbitrages

Le **coût total de possession** d'une plateforme faible latence dépasse le prix des serveurs : colocation et énergie, liens et cross-connects, matériel et remplacement, licences éventuelles, cloud et sortie de données, stockage des logs, supervision, sécurité, astreinte, ingénierie de maintenance, tests et formation. Un composant qui économise 10 µs mais ajoute une expertise rare, une complexité d'exploitation ou un risque de sécurité peut coûter plus cher qu'il ne rapporte. Comparez les options sur le coût par transaction ou par million de messages, à niveau de service et de risque équivalent, et documentez les hypothèses.

| Poste | Coût direct | Coût caché | Question à poser |
|---|---|---|---|
| Matériel/NIC | Achat, remplacement | Validation firmware, spares | Combien de variantes supportées ? |
| Colocation | Baie, énergie, cross-connect | Déplacements, interventions | Que se passe-t-il en cas de panne de site ? |
| Réseau | Liens, ports switch | Ingénierie, convergence, redondance | Quel est le temps de bascule réel ? |
| Cloud | Instances, egress, stockage | Jitter, dépendances, sortie | Le SLO est-il tenable sans bare metal ? |
| Observabilité | Métriques, logs, captures | CPU, disque, rétention, accès | Le coût est-il borné par flux ? |
| Sécurité | Outils, revue, coffre | Friction, rotation, incidents | Le contrôle est-il testé et maintenu ? |
| Astreinte | Personnel, heures | Fatigue, documentation | Le runbook est-il utilisable à 3 h du matin ? |

### Post-mortem et amélioration continue

Un post-mortem **sans blâme** cherche les causes systémiques : conditions, décisions, signaux ignorés, procédures ambiguës, outils inadaptés, dette de configuration. Structurez-le : résumé, impact chiffré, chronologie, détection, réponse, cause racine et facteurs contributifs, ce qui a bien fonctionné, ce qui a manqué, actions avec propriétaire et échéance, et suivi. Distinguez la cause déclenchante (un lien qui tombe) des causes profondes (absence de test de bascule, supervision incomplète, runbook obsolète).

Les actions doivent être **vérifiables** et priorisées : ajouter un test de perte, corriger une affinité IRQ, réduire la rétention d'une capture, mettre à jour un seuil, former l'astreinte. Mesurez l'efficacité des actions lors des exercices suivants. Un post-mortem sans action suivie est un document mort ; un incident sans post-mortem est une occasion perdue de réduire le risque. Reliez chaque action à un ticket, un test et une mise à jour du runbook ou de la conception.

## 10.1 Structure du projet final

Le projet demandé consiste à concevoir une **passerelle de market data et d'ordres** à faible latence, avec :

1. **Topologie** : deux NIC, deux switches, deux sources de temps, cœurs isolés, NUMA cohérente, réseau de management séparé.
2. **Chemin d'entrée** : multicast ou TCP, queues RSS, IRQ dédiées, timestamping matériel, gestion des gaps et snapshot.
3. **Traitement** : parsing borné, order book, filtres, risk checks, pas d'allocation dans le chemin chaud.
4. **Chemin de sortie** : session FIX/TCP, `TCP_NODELAY`, pacing, buffers dimensionnés, acquittement et journal.
5. **Exploitation** : métriques, alertes, captures déclenchées, runbook, basculement et rollback.
6. **Sécurité** : moindre privilège, secrets, mTLS ou réseau dédié, audit, kill switch testé.
7. **Validation** : benchmark en charge ouverte, test de saturation, test de basculement, test de reprise.

Livrables : schéma, tableau des flux et budgets, configuration versionnée, runbook, résultats de benchmark, rapport d'incident simulé, et liste des risques résiduels.

### Matrice des livrables et critères de complétude

Un dossier de conception est « complet » lorsqu'un tiers peut le relire et vérifier chaque affirmation. Utilisez la matrice ci-dessous comme grille d'auto-évaluation avant la revue finale.

| Section | Contenu attendu | Critère de complétude |
|---|---|---|
| Contexte et exigences | Charges, latences cibles, sécurité, contraintes réglementaires | Chiffré, versionné, validé par le métier |
| Topologie | Schéma data/management/temps, redondance, domaines de panne | Chaque composant a un mode de secours ou un risque accepté |
| Flux et budgets | Tableau source/destination/port/débit/latence par étage | Somme des budgets + marge ≤ enveloppe |
| Composants | Machines, NIC, firmware, pilotes, cœurs, NUMA, switches | Versions et références précises, écart à la référence documenté |
| Sécurité | Modèle de menace, frontières, contrôles, secrets, audit | Risques résiduels explicites, preuves de test |
| Exploitation | Métriques, alertes, captures, runbook, astreinte | Runbook testé par un tiers, seuils justifiés |
| Réversibilité | Rollback code/config/données, migration, durée | Test de rollback réussi et critères de déclenchement |
| Validation | Benchmarks, saturation, basculement, sécurité, soak | Résultats reproductibles, versions et limites consignées |
| Coût | TCO, capacité, coût par transaction, hypothèses | Comparaison à une alternative documentée |

### Modèle d'ADR et exemple

```text
Titre : Déporter le firewall stateful hors du chemin critique
Statut : accepté (remplace ADR-004)
Contexte : la politique de sécurité exige un filtrage et un audit des flux ;
un firewall stateful ajoute 35 µs et un point de panne sur le chemin des ordres.
Options :
A. Firewall stateful en ligne — contrôle maximal, latence et panne inacceptables.
B. ACL stateless switch + tap vers IDS et broker asynchrone — latence faible,
   audit complet en différé, pas d'inspection de contenu en temps réel.
C. Proxy applicatif — inspection forte, handshake et point de panne uniques.
Décision : option B pour les flux d'ordres ; option C réservée aux flux
de management et d'administration.
Conséquences : le filtrage L4 est délégué au switch ; l'audit temps réel
est dégradé (différé) ; il faut tester la couverture des règles et l'accès
aux preuves. Risque résiduel : contenu non inspecté en temps réel.
Vérification : test de connectivité croisée refusée, injection de paquet
hors politique, mesure du p99 avant/après, revue trimestrielle des ACL.
```

### Exemple de SLO, alertes et fiches de décision

Pour le flux d'ordres, un SLO exploitable pourrait être : 99,9 % des ordres traités en moins de 350 µs de bout en bout sur des fenêtres de 5 minutes, zéro perte d'ordre et zéro duplication, session disponible 99,95 % du mois, offset PTP inférieur à 20 µs en permanence. Les alertes se déclenchent sur le burn rate (par exemple 14,4× sur 1 heure, 6× sur 6 heures), sur les signaux précurseurs (file applicative > 60 %, p99 > 80 % du budget, marge de capacité < 25 %) et sur les événements binaires (gap non récupéré, perte de session, drop NIC). Chaque alerte renvoie vers une fiche de décision : symptôme, vérifications, action immédiate, action de rollback, escalade, et critère de sortie.

Les fiches de décision évitent l'improvisation : « si p99 > budget pendant 2 fenêtres consécutives et que le CPU d'un cœur est > 90 %, réduire d'abord la charge ou basculer sur le standby, ne pas redémarrer avant d'avoir conservé les compteurs ». Elles doivent être courtes, testées et cohérentes avec le runbook. Une alerte sans action associée crée de la fatigue ; une action sans critère de retour crée de l'incertitude.

## 10.2 Atelier : Valider un dossier et un runbook

**Objectif** : vérifier les preuves minimales et rendre un verdict de mise en production.

```python
from __future__ import annotations


evidence = {
    "p99_us": 210,
    "budget_us": 250,
    "drop_rate": 0.0,
    "ptp_offset_us": 8,
    "ptp_threshold_us": 50,
    "failover_tested": True,
    "rollback_tested": True,
    "security_blocking_findings": 0,
    "runbook_complete": True,
    "capacity_margin_pct": 25,
}
checks = {
    "latence": evidence["p99_us"] <= evidence["budget_us"],
    "drops": evidence["drop_rate"] == 0,
    "horloge": evidence["ptp_offset_us"] <= evidence["ptp_threshold_us"],
    "basculement": evidence["failover_tested"],
    "rollback": evidence["rollback_tested"],
    "securite": evidence["security_blocking_findings"] == 0,
    "runbook": evidence["runbook_complete"],
    "marge": evidence["capacity_margin_pct"] >= 20,
}
for name, ok in checks.items():
    print(f"{name}={'OK' if ok else 'KO'}")
print(f"verdict={'PRET' if all(checks.values()) else 'NON PRET'}")
```

**Travail demandé** :

1. Pourquoi un p99 sous budget ne suffit-il pas à valider la mise en production ? Citez trois preuves supplémentaires.
2. Rédigez la procédure de basculement : détection, décision, action, vérification, retour arrière.
3. Un incident provoque une hausse du p99 mais aucun drop. Quelles hypothèses et quelles mesures ?
4. Le rollback échoue en préproduction. Que faites-vous avant la mise en production ?
5. Proposez trois alertes qui détectent un début de dégradation avant que le p99 ne dépasse le budget.

**Résultat attendu** : huit `OK` et `verdict=PRET` pour le jeu de preuves fourni. En réalité, le verdict doit être accompagné d'une revue humaine et d'un plan de communication.

### Calcul du budget d'erreur et décision de rollback

Le script ci-dessous traduit un SLO en budget d'erreur et en décision opérationnelle. Il illustre la différence entre une dégradation qui consomme le budget et un incident qui impose un rollback ou un basculement. Adaptez les seuils de burn rate à votre politique (par exemple 14,4× sur 1 heure pour une alerte critique et 6× sur 6 heures pour une alerte de ticket).

```python
from __future__ import annotations

slo = 0.999
requests_per_day = 50_000_000
allowed_errors_per_day = requests_per_day * (1 - slo)
requests_per_hour = requests_per_day / 24
for label, errors in [("nominal", 500), ("degrade", 15_000), ("incident", 80_000)]:
    error_rate = errors / requests_per_hour
    burn_rate = error_rate / (1 - slo)
    if burn_rate >= 14.4:
        action = "ROLLBACK"
    elif burn_rate >= 6.0:
        action = "ALERTE"
    else:
        action = "OK"
    print(f"{label}: erreurs_h={errors} burn_rate={burn_rate:.1f} action={action}")
consumed_pct = 80_000 / allowed_errors_per_day * 100
print(
    f"budget_journalier_autorise={allowed_errors_per_day:,.0f} "
    f"consomme_par_incident_pct={consumed_pct:.1f}"
)
```

Sortie attendue :

```text
nominal: erreurs_h=500 burn_rate=0.2 action=OK
degrade: erreurs_h=15000 burn_rate=7.2 action=ALERTE
incident: erreurs_h=80000 burn_rate=38.4 action=ROLLBACK
budget_journalier_autorise=50,000 consomme_par_incident_pct=160.0
```

Un incident d'une heure à 80 000 erreurs consomme 160 % du budget journalier autorisé : même si le service reste techniquement disponible, le SLO est déjà épuisé et la décision doit être prise avant la fin de la fenêtre. Le calcul ne remplace pas le jugement : un incident de sécurité, une perte d'ordre ou une exposition non maîtrisée déclenche le kill switch ou le rollback indépendamment du budget d'erreur. À l'inverse, une dérive lente du p99 peut consommer le budget sans erreur applicative et doit être détectée par les alertes de latence.

### Simulation d'incident et critères de sortie

Une validation de runbook se fait par **simulation** : un binôme joue l'incident, un autre observe sans aider. Scénarios recommandés : perte du grandmaster PTP, saturation d'un cœur par les IRQ, rafale de market data avec drops, perte de session FIX, basculement de switch, disque de capture plein, secret expiré, et compromission suspectée d'un hôte. Pour chaque scénario, mesurez le temps de détection, le temps de qualification, le temps d'action, le temps de retour à la normale et le nombre d'étapes non documentées ou ambiguës. Le critère de sortie n'est pas « l'incident est résolu » mais « l'opérateur a trouvé la procédure, l'a exécutée sans improvisation dangereuse, a vérifié le résultat et a mis à jour le runbook ».

Après la simulation, mettez à jour les fiches de décision, les seuils, les commandes et les contacts. Consignez les écarts entre la procédure et la réalité : ce sont les meilleurs indicateurs de fragilité. Si un scénario échoue, ne déployez pas la fonctionnalité concernée sans plan de compensation testé. La simulation doit être répétée après tout changement majeur de topologie, de version ou d'organisation d'astreinte.

### Lecture pas à pas de l'atelier 10 et des décisions

| Étape / calcul | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Revue des livrables | Vérifie la présence du dossier, des budgets, du runbook, des preuves et de l'ADR | Un dossier complet et versionné | Un document sans date, sans propriétaire ou sans schéma à jour |
| Script d'acceptation | Évalue les huit preuves (latence, drops, PTP, bascule, rollback, sécurité...) | Huit `OK` et `verdict=PRET` sur le jeu fourni | Un script vert ne remplace pas une revue humaine ni une preuve réelle |
| `burn_rate` | Compare la consommation du budget d'erreur au rythme attendu | Burn rate > 1 : dégradation plus vite que prévu | Calculer sur une fenêtre trop courte ou sans tenir compte de la saisonnalité |
| Budget restant / décision | Projette la fin de période et décide de geler ou poursuivre | Décision argumentée et horodatée | Décider sans responsable ni critère de reprise |
| Simulation d'incident | Déroule alerte, diagnostic, bascule/rollback, communication | Chronologie, décision, temps de rétablissement | Improviser un chemin ou un ordre de commandes non testé |
| Calcul du rollback | Vérifie que le retour arrière tient dans le RTO et sans perte inacceptable | Procédure et durée mesurées | Rollback jamais exécuté ou dépendant d'un composant déployé par la nouvelle version |
| Critères de sortie | Définit ce qui autorise l'arrêt de l'incident | Métriques revenues dans le SLO, files stables, données réconciliées | Déclarer la fin dès que la métrique remonte, sans vérifier les données |
| Go/no-go | Synthèse des preuves et des risques résiduels | Décision tracée avec conditions | Lancer sur pression commerciale sans preuve de rollback |

L'atelier final doit produire un dossier relisible dans six mois : schéma, flux, hypothèses, métriques, seuils, procédures et résultats. Pour chaque décision, demandez « quelle preuve nous ferait changer d'avis ? ». Si la réponse manque, l'ADR n'est pas terminé.

### Dépannage

- **Runbook incomplet** : simulez un incident avec une personne qui ne connaît pas le projet ; notez chaque blocage.
- **Basculement non concluant** : vérifiez les timeouts, l'état des sessions, le hash de bonding et la convergence du réseau.
- **Métriques absentes** : ajoutez-les avant la production ; une preuve non mesurée n'existe pas.

## 10.3 Quiz

1. Quels éléments sont indispensables dans un runbook ?
2. Pourquoi le rollback doit-il être testé avant la production ?
3. Quelles preuves d'acceptation sont mesurables ?
4. Comment documenter les risques résiduels ?
5. Que faire si une preuve est manquante mais la pression de mise en production est forte ?
6. Quels rôles faut-il définir avant un incident et qui décide du rollback ?
7. Quelle différence entre SLI, SLO, budget d'erreur et burn rate ?
8. Pourquoi un rollback de code peut-il échouer après une migration de données ?
9. Que doit contenir un post-mortem sans blâme et comment suivre les actions ?
10. Quels postes de coût caché négligez-vous habituellement dans un projet faible latence ?

> **À retenir**
> Un système faible latence est **conçu, mesuré, exploité et réversible**. Le dossier de conception, le runbook, les preuves d'acceptation et le rollback font partie du livrable, pas de la décoration.
<!-- DETAIL:FIN -->
