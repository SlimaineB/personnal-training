# Module 8 : Projet : plateforme IaC et politiques en production

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le dernier module rassemble tout dans une architecture cible et un projet fil rouge, « Helios », pour un fonds de taille moyenne. L'objectif n'est pas d'ajouter un outil, mais de concevoir une plateforme qui tienne trois promesses simultanées : rapidité pour les équipes, sécurité pour les actifs et preuve pour les auditeurs. Une plateforme IaC inclut le dépôt, les modules, les environnements, l'état, les identités, le pipeline, les politiques, les runbooks et les preuves.

## 2. L'intuition

> **À retenir** : Une plateforme IaC est un système socio-technique : dépôt, modules, environnements séparés, identités courtes, pipeline prouvable, politiques gouvernées et runbooks testés. Le cycle de vie d'une politique va de la proposition au retrait, en passant par l'observation et le blocage progressif. Les exceptions sont rares, datées et compensées. Les opérations se mesurent par la dérive, la disponibilité des webhooks, les violations, les exceptions et le temps de résolution. La maturité se construit par étapes, en commençant par l'état protégé et le plan relu.

## 3. La construction mentale

![Carte du chapitre : Module 8 : Projet : plateforme IaC et politiques en production](assets/parcours/08-projet-operations.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **8.1 Architecture cible : dépôts, environnements, pipeline et défense en profondeur**
- **8.2 Cycle de vie des politiques et des exceptions**
- **8.3 Le projet « Helios » : livrables et évaluation**
- **8.4 Opérations, incidents, métriques et maturité**

## 4. Le mécanisme réel

### 8.1 Architecture cible : dépôts, environnements, pipeline et défense en profondeur

La structure du dépôt reflète les frontières. Un dépôt principal `platform-iac` contient des `modules/` (réseau, stockage, socle Kubernetes, observabilité), des `envs/` avec un module de racine par environnement, des `policies/` pour Terraform et Kubernetes avec tests et fixtures, des `pipelines/` épinglés, des `tests/` et des `docs/` (ADR, runbooks, modèle de menace, preuves). Les modules sont la seule bibliothèque partagée ; les environnements sont des racines minces qui choisissent les versions et les paramètres. Un changement de module est revu par ses propriétaires et par la sécurité ; un changement de paramètre de production est revu par la plateforme et, si critique, par le propriétaire du risque.

Chaque environnement possède son identité propre. En `dev`, on expérimente avec un état local chiffré ou un backend dédié, un rôle limité et des politiques en `Audit` ou `Warn` pour les nouveautés. En `staging`, on valide l'intégration et la charge avec un backend et une clé dédiés, une revue d'équipe et des politiques en `Deny` sur la sécurité. En `prod`, on exploite le trading, le risque et les données avec un compte séparé, un backend verrouillé et versionné, un rôle d'application à session courte dans un environnement protégé, une approbation liée au hash du plan et des exceptions datées. Aucun rôle ne cumule l'application en production et l'administration IAM globale. Les politiques d'organisation cloud constituent une seconde barrière si le pipeline est contourné.

Le pipeline de bout en bout enchaîne les contrôles. Sur une pull request : formatage et validation HCL, tests de modules et tests de politiques, plan avec un rôle en lecture seule, politiques sur le plan JSON en échec bloquant, revue humaine avec commentaire du plan. Après fusion sur `main` : plan de release avec le même code et le même lock file, artefact chiffré avec hash et métadonnées. Puis l'approbation (identité, ticket, hash) autorise l'application du plan exact avec le rôle d'écriture. Après application : vérifications de santé, politiques Kubernetes et rapports, journal d'audit contenant commit, exécution, rôle, hash, approbateur et résultat. Enfin, un job de dérive planifié avec un rôle en lecture alerte et crée un ticket ; il n'applique jamais automatiquement. La CI n'utilise aucune clé statique longue durée.

En défense en profondeur Kubernetes, on choisit un moteur principal d'admission, ou une matrice claire si Gatekeeper et Kyverno coexistent. On déploie d'abord en observation, on mesure les violations, on corrige les manifestes, puis on passe en refus. On sépare les politiques critiques des conventions, on limite les exemptions, on exporte les rapports et on alerte sur les échecs de webhook. Le backend de production combine chiffrement côté stockage, chiffrement client OpenTofu si retenu, versionnement, verrouillage et accès journalisé. Une sauvegarde jamais restaurée n'est pas une sauvegarde : testez la restauration et la perte de clé.

### 8.2 Cycle de vie des politiques et des exceptions

Une politique naît d'une exigence interne, réglementaire ou d'un incident. Le cycle comporte six étapes. **Proposition** : traduire l'exigence en politique avec un propriétaire, un objectif, un périmètre et un mode d'échec souhaité. **Implémentation** : écrire le Rego ou le CEL, avec des tests positifs et négatifs et des fixtures réalistes anonymisées ; faire relire par la sécurité et par l'équipe qui devra l'appliquer. **Observation** : déployer en mode non bloquant (`dryrun`, `Audit`, `Warn`) et mesurer les faux positifs, l'impact et le temps de réponse. **Application** : passer en bloquant avec une date, une communication et une procédure d'exception ; les contrôles critiques bloquent, les contrôles de style restent en avertissement. **Exploitation** : revoir trimestriellement les violations, les exceptions et les politiques obsolètes. **Retrait** : retirer une politique devenue inutile avec son historique, plutôt que de la laisser par prudence.

Les exceptions suivent une discipline stricte : rares, visibles et temporaires. Chaque exception porte un ticket, un propriétaire, une justification et une date d'expiration. Un rapport mensuel liste les exceptions actives et expirées, et un test CI échoue si une exception n'a pas de ticket ou dépasse sa date. Une exception permanente sans date équivaut à supprimer la politique par un autre moyen. Dans Kyverno, on ajoute un namespace dédié et des contrôles compensatoires ; dans Gatekeeper, on préfère un périmètre nominatif à un label d'auto-exemption ; dans OPA/Conftest, l'exception vit dans des données versionnées et relues.

Un exemple de gouvernance : une exception pour un traitement batch legacy est accordée pour 30 jours, avec un ticket, un propriétaire et l'obligation de porter une annotation de ticket. Le batch doit aussi rester dans un namespace isolé par une NetworkPolicy. Trente jours plus tard, le CI signale l'expiration ; soit l'exception est renouvelée avec justification, soit le batch est migré vers une image signée et un manifeste conforme. Cette boucle transforme une dérogation en travail planifié plutôt qu'en dette invisible.

### 8.3 Le projet « Helios » : livrables et évaluation

Le projet Helios place le lecteur dans la situation d'un fonds qui gère deux environnements cloud (recherche et production de trading), un cluster Kubernetes de production et des clusters de développement. Les équipes déploient avec des scripts et des modifications manuelles ; les auditeurs demandent une piste d'audit par changement ; les propriétaires de risque veulent empêcher les ressources non chiffrées et les images non maîtrisées ; la direction veut réduire le temps de mise en production. Le budget cloud est nul : la démonstration tourne localement, avec des exemples cloud comme modèles.

Neuf livrables structurent le travail. D1 cartographie les menaces, actifs, flux et risques avec probabilité, impact et mitigation. D2 fournit le dépôt IaC avec modules, deux environnements, états séparés, backend chiffré et verrouillé, versions épinglées et tests. D3 contient les politiques Terraform pour tags, chiffrement, régions et exposition, avec tests et fixtures. D4 contient les politiques Kubernetes (validation, mutation ou génération, audit, exception justifiée) et le choix du moteur justifié. D5 fournit le pipeline sécurisé OIDC avec rôles séparés, artefact hashé, approbation liée au hash et journal d'audit. D6 documente la stratégie d'état, de secrets, de rotation, de sauvegarde, de restauration et de perte de clé. D7 fournit des runbooks testés (dérive, plan bloqué, secret exposé, pipeline compromis, incident Kubernetes, rollback, break-glass) et une matrice RACI. D8 rassemble les preuves, journaux, KPI/SLO et la feuille de route de maturité. D9 est la soutenance et la démonstration locale.

Le déroulé conseillé sur quatre semaines est réaliste : semaine 1, cadrage, menaces, squelette du dépôt, choix d'outils et ADR, modules et environnements ; semaine 2, politiques Terraform et tests, pipeline plan/apply/dérive, stratégie état et secrets ; semaine 3, politiques Kubernetes et rapports, runbooks, tests de scénarios d'incident ; semaine 4, dossier d'audit, métriques, répétition de la démonstration et soutenance. La grille d'évaluation sur 100 points répartit 20 points pour l'architecture et la justification des choix, 20 pour la sécurité de la chaîne, 20 pour la qualité des politiques et des tests, 15 pour la dérive, les runbooks et la réponse à incident, 15 pour les risques, la conformité et les preuves, et 10 pour la soutenance et la clarté des compromis. Le seuil de réussite est 70 sur 100, avec au moins 60 % dans chacun des trois premiers critères. Un pipeline qui applique sans approbation liée au plan, ou une politique jamais testée négativement, plafonne la note de sécurité.

Un exemple de décision d'architecture à défendre : choisir OpenTofu pour le chiffrement natif de l'état et du plan, ou Terraform pour l'écosystème et le support. Choisir OPA/Conftest pour les plans, parce que les politiques sont testables et réutilisent Rego. Choisir Kyverno pour Kubernetes si la mutation et la génération sont nécessaires, ou Gatekeeper si l'organisation veut un seul langage de politique. Chaque choix doit être accompagné d'un compromis et d'une limite : c'est la qualité de l'argumentation qui compte, pas la mode de l'outil.

### 8.4 Opérations, incidents, métriques et maturité

La dérive se traite en cinq temps. **Détecter** : le job de dérive renvoie `2` et l'alerte contient l'environnement, le hash du plan et un résumé sans secrets. **Qualifier** : s'agit-il d'une urgence légitime, d'une action manuelle non autorisée, d'un bug de fournisseur ou d'un changement externe ? Créer un ticket et identifier la source via les journaux d'audit cloud. **Contenir** : si la dérive est malveillante ou dangereuse, révoquer les identités concernées, isoler la ressource et appliquer la procédure d'incident. **Réconcilier** : reporter le changement dans le code (pull request, plan, approbation, application) ou restaurer l'état désiré par le chemin normal ; ne jamais lancer un apply correctif sans revue, sauf procédure d'urgence documentée. **Apprendre** : mettre à jour les contrôles, l'IAM, les alertes et le registre des incidents, puis vérifier que la dérive ne réapparaît pas.

Six scénarios d'incident doivent avoir un runbook. Un secret dans l'état ou un artefact : révoquer et tourner le secret, restreindre l'accès au stockage, identifier la fuite via les journaux et nettoyer les versions si possible. Un pipeline compromis : désactiver les workflows, révoquer les rôles et sessions OIDC, examiner les exécutions et artefacts, faire tourner les secrets. Un état corrompu ou perdu : stopper les applications, restaurer depuis une version ou une sauvegarde, vérifier la cohérence avec les ressources réelles et réconcilier. Un webhook d'admission indisponible : vérifier les pods, la politique d'échec et les métriques, basculer en procédure d'urgence si nécessaire, rétablir la haute disponibilité. Une politique qui bloque la production à tort : accorder une exception temporaire contrôlée ou retirer la règle, ouvrir un ticket, corriger la politique et ajouter un test de non-régression. Une dérive détectée : qualifier, contenir, réconcilier et mettre à jour les détections. Chaque runbook contient déclencheur, rôles, commandes exactes, critères de sortie, communication et révocation des accès temporaires ; testez au moins la dérive et la perte d'état dans un lab.

Les métriques et SLO rendent la plateforme mesurable : délai de plan et taux d'échec, délai entre plan et application, nombre d'environnements avec dérive et ancienneté de celle-ci, violations par règle et par environnement, exceptions actives et expirées, disponibilité et latence des webhooks, pods prêts et taux d'erreur, lectures inhabituelles de l'état, temps de résolution des incidents et des tickets de politique, couverture des tests. On publie un tableau de bord unique plateforme/sécurité, on revoit les exceptions chaque mois et les politiques et rôles chaque trimestre. On relie chaque changement à un ticket et chaque incident à un post-mortem sans blâme. La conformité DORA, NIS2 ou CRA n'est pas un document séparé : elle se démontre par les journaux, les revues, les tests de restauration et les procédures d'urgence produits en fonctionnement normal.

La maturité se lit en quatre niveaux : manuel, répétable, gouverné, optimisé. Le niveau 1 vit dans la console et les scripts locaux, avec une dérive permanente et des secrets exposés. Le niveau 2 a un IaC versionné, un état distant et un plan/apply de base, mais des identités larges et des politiques absentes ou non testées. Le niveau 3 ajoute OIDC, la séparation plan/apply, des politiques testées, l'audit et la dérive, avec encore des exceptions non maîtrisées et une résilience limitée. Le niveau 4 ajoute des SLO, une automatisation contrôlée, des tests de chaos et de restauration et une amélioration continue, au prix d'une complexité à documenter. Une feuille de route de 90 jours typique : jours 1 à 30, état distant chiffré, verrouillage, modules, OIDC et pipeline plan/apply ; jours 31 à 60, politiques Terraform et Kubernetes en observation, tests et journal d'audit ; jours 61 à 90, passage en bloquant sur les contrôles critiques, dérive planifiée, runbooks testés, tableau de bord et revue des exceptions.

## 5. L'application

**Objectifs du chapitre**

- Concevoir une plateforme IaC complète pour un fonds : dépôts, environnements, états, identités, pipeline et politiques.
- Justifier les choix d'architecture (OpenTofu/Terraform, OPA/Conftest, Gatekeeper/Kyverno) et leurs compromis.
- Définir le cycle de vie des politiques, les exceptions, la détection de dérive et la réponse à incident.
- Produire les livrables du projet final : architecture, politiques, pipeline, runbooks, registre des risques et preuves d'audit.
- Évaluer la maturité de la plateforme et proposer une feuille de route réaliste.

**Mise en pratique guidée**

- **8.3 Projet final : « Helios » : plateforme IaC et politiques pour un fonds** — Concevoir une plateforme IaC complète pour un fonds : dépôts, environnements, états, identités, pipeline et politiques.
  - Étapes : 8.3.1 Contexte et contraintes · 8.3.2 Livrables attendus · 8.3.3 Déroulé conseillé (4 semaines) · 8.3.4 Grille d'évaluation (100 points)

## 6. La vérification

1. Pourquoi un seul rôle apply pour dev et prod est-il un anti-pattern ? Quelles alternatives proposez-vous ?
2. Un auditeur demande la preuve qu'un changement prod a été revu. Quels éléments devez-vous pouvoir fournir et comment sont-ils reliés ?
3. Une nouvelle politique de chiffrement génère 40 % de faux positifs en production. Quelle démarche suivez-vous avant de la rendre bloquante ?
4. Comment répondez-vous à une dérive détectée en production sans casser l'activité de trading ?
5. Quelle différence faites-vous entre sauvegarde de l'état et capacité de restauration ? Comment testez-vous cette dernière ?

<details><summary>Réponses</summary>

1. Parce qu'une erreur, un bug de pipeline ou une compromission du rôle donne un accès en écriture aux deux environnements, et qu'aucune séparation de comptes, d'états ou d'approbations n'arrête le blast radius. Il faut des identités distinctes par environnement, idéalement des comptes cloud séparés, des rôles OIDC `plan`/`apply`/`drift` par environnement, des environnements CI protégés et des approbations liées au hash du plan pour la production.
2. Le commit et le diff revus, le ticket de changement, le plan exact (ou son hash et l'artifact chiffré), l'identité du job et le rôle utilisé (session OIDC), l'identité de l'approbateur et l'horodatage, le résultat de l'apply et les journaux cloud, ainsi que les résultats des politiques. Ces éléments sont reliés par le hash du plan, l'identifiant du run et le numéro de ticket ; ils sont conservés dans un stockage d'audit inaccessible en écriture aux équipes et sans secrets.
3. On la déploie en `dryrun`/`Audit`, on analyse les violations et les faux positifs avec les équipes concernées, on corrige les politiques, les templates, les fixtures ou les ressources légitimes, on ajoute des exceptions temporaires et contrôlées si nécessaire, puis on passe en `Warn`/observation, et enfin en `Deny` après communication et tests de non-régression. On garde une trace des décisions et on mesure l'impact avant et après.
4. On qualifie la dérive (légitime, erreur ou malveillante), on crée un ticket, on vérifie les journaux d'audit, on contenant si nécessaire (révocation d'identités, isolement de la ressource), puis on réconcilie par le code avec un plan revu et approuvé, ou par la procédure d'urgence documentée si l'activité est menacée. On ne corrige pas à la main en boucle et on ne lance pas un apply automatique non revu ; on met à jour détection et politique pour éviter la récidive, et on documente l'incident.
5. La sauvegarde est la copie de l'état (versionnée, chiffrée, hors site) ; la restauration est la capacité prouvée à retrouver un état cohérent, avec la bonne clé, dans un délai acceptable, et à réconcilier les ressources réelles. On la teste en lab ou en exercice : simuler une perte d'état, restaurer une version antérieure, vérifier le déchiffrement et exécuter un plan de contrôle sans apply. Le test doit être répété et documenté ; une sauvegarde jamais restaurée peut être inutilisable.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Concevoir une plateforme IaC complète pour un fonds : dépôts, environnements, états, identités, pipeline et politiques.
> - Justifier les choix d'architecture (OpenTofu/Terraform, OPA/Conftest, Gatekeeper/Kyverno) et leurs compromis.
> - Définir le cycle de vie des politiques, les exceptions, la détection de dérive et la réponse à incident.
> - Produire les livrables du projet final : architecture, politiques, pipeline, runbooks, registre des risques et preuves d'audit.
> - Évaluer la maturité de la plateforme et proposer une feuille de route réaliste.

**Durée** : 6 h de projet encadré + travail personnel · **Prérequis** : modules 1 à 7 · **Livrable** : dossier d'architecture et dépôt de démonstration.

## 8.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> Vous avez réalisé les six TP ou savez les refaire sans guide. Le projet ne nécessite aucun compte cloud payant : la démonstration s'exécute localement (OpenTofu/Terraform avec backend local chiffré ou backend de lab, OPA/Conftest, kind pour Kubernetes). Les exemples AWS sont des modèles ; adaptez-les à votre fournisseur réel. Vérifiez les versions de tous les outils et épinglez-les dans le dépôt.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| **Plateforme IaC** | Capacité socio-technique qui permet de décrire, valider, approuver et appliquer l'infrastructure de façon reproductible et auditée | La réduire à un dépôt Terraform ; elle inclut identités, pipeline, politiques, runbooks et preuves |
| **Blast radius** | Périmètre maximal d'impact d'une erreur ou compromission | Mettre tous les environnements dans un seul état ou un seul rôle apply |
| **Promotion** | Faire passer un changement validé d'un environnement à l'autre par version/artefact | Copier manuellement des fichiers ou réappliquer un plan d'un environnement à l'autre |
| **Séparation plan/apply** | Plan en lecture, revue et politiques, puis apply du plan exact dans un environnement protégé | Replanifier pendant l'apply ou approuver une branche sans lier le hash du plan |
| **Politique bloquante** | Règle dont l'échec empêche le déploiement | Déployer directement en `Deny` sans phase d'observation |
| **Exception** | Dérogation nominative, motivée, datée et revue | Liste d'exemptions sans expiration ni propriétaire |
| **Dérive** | Écart entre code/état et réalité | Corriger à la main sans ticket ni mise à jour du code |
| **Runbook** | Procédure opérationnelle testée pour un scénario donné | Document théorique jamais répété, sans commandes ni critères de sortie |
| **Break-glass** | Procédure d'urgence exceptionnelle, tracée et révoquée après usage | Compte administrateur permanent partagé |
| **Preuve d'audit** | Élément vérifiable reliant un changement à une identité, une approbation, un plan et un résultat | Capture d'écran non horodatée ou log contenant des secrets |
| **SLO de plateforme** | Objectif mesurable : délai de plan, disponibilité du webhook, délai de résolution de dérive | Mesurer seulement le nombre de commits ou de politiques |
| **Maturité** | Niveau de maîtrise : manuel, répétable, gouverné, optimisé | Sauter des étapes en achetant un outil sans processus |

**Analogie** : une plateforme IaC est une chambre de compensation. Le dépôt est le registre des ordres, le pipeline est le circuit de validation et d'exécution, les politiques sont les limites de risque, les identités OIDC sont les badges temporaires, et les preuves d'audit sont les confirmations conservées. Une limite de risque mal réglée bloque des ordres légitimes ; une limite absente laisse passer une position non autorisée. La qualité vient de la séparation des rôles et de la répétition contrôlée, pas de la vitesse d'exécution.

**Enjeu hedge fund** : la plateforme doit tenir trois promesses simultanées : **rapidité** pour les équipes de recherche et de trading, **sécurité** pour les actifs et les données, **preuve** pour la conformité et les auditeurs. Un fonds ne peut pas se permettre qu'une modification manuelle en console échappe au contrôle, ni qu'un pipeline bloqué empêche une correction de risque pendant un incident. L'architecture doit donc prévoir le chemin normal, les exceptions contrôlées, la détection de dérive et les procédures d'urgence testées.

## 8.1 Architecture cible

### 8.1.1 Dépôts et frontières

```text
platform-iac/                       (dépôt principal, revu par CODEOWNERS)
├── modules/                        modules réutilisables et testés
│   ├── network/  storage/  k8s-baseline/  observability/
├── envs/
│   ├── dev/                        root module + backend de lab + encryption.tf
│   ├── staging/                    root module, état séparé
│   └── prod/                       root module, compte et état séparés, approbation renforcée
├── policies/
│   ├── terraform/                  Rego pour plans JSON + tests + fixtures
│   └── kubernetes/                 Gatekeeper et/ou Kyverno + tests + exceptions
├── pipelines/                      workflows CI/CD épinglés par SHA/digest
├── tests/                          tests de modules, tests de politiques, tests d'intégration
└── docs/
    ├── adr/                        décisions d'architecture
    ├── runbooks/                   runbooks testés
    ├── threat-model.md             menaces et contrôles
    └── evidence/                   modèles de preuves et rapports d'audit
```

**Lecture pas à pas** : les modules sont la seule bibliothèque partagée ; les environnements sont des racines minces qui choisissent les versions et les paramètres. Un changement de module est revu par les propriétaires du module et de la sécurité ; un changement de paramètre de production est revu par l'équipe plateforme et, si critique, par le risk owner. Les politiques Terraform vivent à côté du code qu'elles contrôlent ; les politiques Kubernetes peuvent vivre dans un dépôt séparé si une équipe sécurité les administre, mais leur version déployée doit être tracée.

### 8.1.2 Environnements, états et identités

| Environnement | Usage | État | Identité apply | Approbation | Politiques |
|---|---|---|---|---|---|
| **dev** | expérimentation, tests de modules | état local chiffré ou backend dédié | rôle dev limité | automatique possible | `Audit`/`Warn` pour les nouvelles règles |
| **staging** | pré-production, tests d'intégration et de charge | backend dédié, clé KMS dédiée | rôle staging | revue équipe | `Deny` sur sécurité, `Audit` sur nouveautés |
| **prod** | trading, risque, données de production | backend prod, compte séparé, verrouillage, versioning, sauvegarde | rôle apply prod, session courte, environnement protégé | revue + approbation liée au hash du plan | `Deny` sur contrôles critiques, exceptions datées |

**Lecture pas à pas** : chaque environnement possède une clé d'état, un bucket, un rôle et un chemin de plan distincts. Les rôles sont fédérés par OIDC : `plan` lit l'état et les ressources, `apply` écrit dans le périmètre de l'environnement, `drift` lit uniquement. Aucun rôle ne doit cumuler apply prod et administration IAM globale. Les comptes cloud de production sont séparés de la CI et des environnements de développement ; les politiques d'organisation (SCP, Azure Policy, etc.) constituent une seconde barrière si le pipeline est contourné.

Le backend de production combine chiffrement côté stockage (SSE-KMS), versionnement et verrouillage (DynamoDB ou verrouillage natif selon la version), accès journalisé. Si vous utilisez OpenTofu, ajoutez le chiffrement client d'état et de plan pour que même un lecteur du bucket ne voie pas les secrets. Testez la restauration d'un état sauvegardé et la perte de clé : une sauvegarde jamais restaurée n'est pas une sauvegarde.

### 8.1.3 Pipeline de bout en bout

```text
PR
 ├─ lint / fmt / validate (HCL)
 ├─ tests modules (tofu test) et tests politiques (opa test, conftest verify)
 ├─ plan (rôle lecture, sans apply)
 ├─ politiques sur plan JSON (Conftest/OPA) → bloquant
 └─ revue humaine + commentaire du plan
        │ merge sur main
        ▼
plan de release (même code, même lock) → artifact chiffré + hash + métadonnées
        │
        ▼
approbation (identité, ticket, hash du plan) ──► apply du plan exact (rôle apply)
        │
        ├─ vérifications post-apply (santé, politiques K8s, rapports)
        └─ journal d'audit (commit, run, rôle, hash, approbateur, résultat)
        │
        ▼
drift planifié (rôle lecture) ──► alerte / ticket ──► revue ──► correction par le chemin normal
```

**Lecture pas à pas** : la CI ne doit jamais utiliser de clé statique longue durée. Le job de plan s'exécute avec une identité de lecture et sans droit d'écriture sur l'infrastructure ; le job d'apply s'exécute dans un environnement protégé, après approbation, avec une identité distincte. Les politiques s'exécutent avant l'approbation et sur l'artifact de plan qui sera appliqué ; si le plan change, le hash change et l'approbation est invalide. Le drift est un job séparé, planifié, qui n'applique rien automatiquement : il alerte et crée un ticket.

### 8.1.4 Défense en profondeur Kubernetes

Choisissez **un moteur principal** d'admission pour éviter les conflits, ou définissez une matrice claire si vous combinez Gatekeeper et Kyverno. Gatekeeper est naturel si votre organisation investit dans OPA/Rego et veut réutiliser les mêmes politiques pour Terraform et Kubernetes ; Kyverno est plus adapté si vous avez besoin de mutation, de génération, de vérification d'images ou de politiques CEL proches de Kubernetes. Dans les deux cas :

- déployez en `Audit`/`dryrun` d'abord, mesurez les violations, corrigez les manifestes, puis passez en `Deny` ;
- séparez les politiques critiques (images, privilèges, exposition) des politiques de convention (labels, annotations) ;
- limitez les exemptions et exigez des contrôles compensatoires ou des dates de revue ;
- exportez les rapports/statuts vers un stockage d'audit et alertez sur les échecs de webhook ;
- testez les politiques hors cluster (CLI, `gator`, `opa test`) et dans un cluster de test avant la production.

## 8.2 Cycle de vie des politiques et des exceptions

1. **Proposition** : une exigence (interne, réglementaire, incident) est traduite en politique avec un propriétaire, un objectif, un périmètre et un mode d'échec souhaité.
2. **Implémentation** : politique Rego ou CEL + tests positifs et négatifs + fixtures réalistes anonymisées. Revue par sécurité et par l'équipe qui devra l'appliquer.
3. **Observation** : déploiement en mode non bloquant (`dryrun`, `Audit`, `Warn`). Mesure des faux positifs, des impacts et du temps de réponse.
4. **Application** : passage en bloquant avec une date, une communication et une procédure d'exception. Les contrôles critiques sont bloquants ; les contrôles de style restent en avertissement.
5. **Exploitation** : revue trimestrielle des violations, des exceptions et des politiques devenues obsolètes. Toute exception a un ticket, un propriétaire, une justification et une date d'expiration.
6. **Retrait** : une politique qui ne correspond plus à une exigence est retirée avec son historique, pas laissée en place « au cas où ».

Les exceptions doivent être **rares, visibles et temporaires**. Une exception permanente sans date est une politique supprimée par un autre moyen. Prévoyez un rapport mensuel des exceptions actives et expirées, et un test CI qui échoue si une exception n'a pas de ticket ou a dépassé sa date.

## 8.3 Projet final : « Helios » : plateforme IaC et politiques pour un fonds

### 8.3.1 Contexte et contraintes

Un fonds de taille moyenne gère deux environnements cloud (recherche et production de trading), un cluster Kubernetes de production et des clusters de développement. Les équipes déploient aujourd'hui avec des scripts et des modifications manuelles en console ; les auditeurs demandent une piste d'audit par changement, les risk owners veulent empêcher les ressources non chiffrées et les images non maîtrisées, et la direction veut réduire le temps de mise en production sans augmenter le risque. Le budget cloud du projet est nul : la démonstration doit tourner localement.

**Hypothèses** : vous pouvez choisir OpenTofu ou Terraform (justifiez), OPA/Conftest pour les plans, et Gatekeeper ou Kyverno pour Kubernetes (justifiez et indiquez les limites). Le rapport final est un dossier Markdown et un dépôt de démonstration ; aucune donnée réelle, aucun secret réel.

### 8.3.2 Livrables attendus

| Livrable | Contenu attendu | Critères d'évaluation |
|---|---|---|
| **D1 : Menaces et risques** | Cartographie des actifs, flux, acteurs, menaces (état, CI, identités, politiques, K8s), registre des risques avec probabilité/impact/mitigation | Couverture complète, scénarios réalistes, contrôles reliés aux menaces |
| **D2 : Dépôt IaC** | Modules réutilisables, deux environnements (dev/prod), état séparé, backend modèle chiffré/verrouillé, versionnement des providers/modules | Reproductibilité, absence de secrets, séparation des environnements, tests de modules |
| **D3 : Politiques Terraform** | Politiques Rego pour tags, chiffrement, régions, et au moins une politique d'approbation/exposition ; tests `opa test`/`conftest verify` ; fixtures | Couverture positif/négatif, messages actionnables, intégration au plan |
| **D4 : Politiques Kubernetes** | Validation (labels, images), mutation ou génération, `PolicyReport`/audit, exception justifiée et contrôlée | Choix du moteur justifié, refus effectif, audit de l'existant, limites documentées |
| **D5 : Pipeline sécurisé** | Workflow OIDC plan/apply/drift, rôles séparés, artifact hashé, approbation liée au hash, journal d'audit | Moindre privilège, séparation des devoirs, preuve du hash, absence de clé statique |
| **D6 : État, secrets et résilience** | Stratégie de chiffrement, rotation, sauvegarde/restauration, accès et journalisation, procédure de perte de clé | Procédures testables, chiffrement de bout en bout, restauration documentée |
| **D7 : Runbooks et RACI** | Runbooks : dérive, plan bloqué, secret exposé, pipeline compromis, Incident K8s, rollback, break-glass ; matrice RACI | Commandes exactes, critères de sortie, rôles clairs, procédure d'urgence testée |
| **D8 : Preuves et métriques** | Modèle de dossier d'audit, journaux, KPI/SLO, tableau de bord, feuille de route de maturité 90 jours | Traçabilité, métriques pertinentes, plan réaliste et priorisé |
| **D9 : Soutenance et démo** | 20 min de présentation + démo locale du pipeline et des politiques, réponses aux questions | Clarté, cohérence, capacité à défendre les compromis |

### 8.3.3 Déroulé conseillé (4 semaines)

- **Semaine 1** : cadrage, D1, squelette du dépôt, choix d'outils et ADR, modules et environnements (D2).
- **Semaine 2** : politiques Terraform et tests (D3), pipeline plan/apply/drift et preuves (D5), stratégie état/secrets (D6).
- **Semaine 3** : politiques Kubernetes et rapports (D4), runbooks et RACI (D7), tests de scénarios d'incident.
- **Semaine 4** : dossier d'audit et métriques (D8), répétition de la démo, soutenance (D9), corrections.

### 8.3.4 Grille d'évaluation (100 points)

| Critère | Points |
|---|---:|
| Architecture, séparation des environnements et justification des choix (D2, ADR) | 20 |
| Sécurité de la chaîne : OIDC, état, secrets, plan/apply, preuves (D5, D6) | 20 |
| Qualité des politiques Terraform et K8s, tests et couverture (D3, D4) | 20 |
| Détection de dérive, runbooks, réponse à incident et RACI (D7) | 15 |
| Risques, conformité et preuves d'audit (D1, D8) | 15 |
| Soutenance, démo et clarté des compromis (D9) | 10 |

**Seuil de réussite** : 70/100, avec au moins 60 % dans chacun des trois premiers critères. Un pipeline qui applique sans approbation liée au plan, ou une politique qui n'est jamais testée négativement, plafonne la note de sécurité à 10/20.

## 8.4 Opérations : dérive, incidents et amélioration continue

### 8.4.1 Répondre à une dérive

1. **Détecter** : le job de drift renvoie `2` ; l'alerte contient l'environnement, le hash du plan et le résumé des changements (sans secrets).
2. **Qualifier** : changement d'urgence légitime, action manuelle non autorisée, bug de provider ou changement externe ? Créer un ticket et identifier l'auteur ou la source via les logs d'audit cloud.
3. **Contenir** : si la dérive est malveillante ou dangereuse, révoquer les identités concernées, isoler la ressource et appliquer la procédure d'incident.
4. **Réconcilier** : soit reporter le changement dans le code (PR, plan, approbation, apply), soit restaurer l'état désiré par le chemin normal. Ne jamais lancer un apply de correction sans revue, sauf procédure d'urgence documentée.
5. **Apprendre** : mettre à jour les contrôles (politique, IAM, alerte), documenter dans le registre des incidents et vérifier que la dérive ne réapparaît pas.

### 8.4.2 Scénarios d'incident à préparer

| Scénario | Premiers gestes | Preuve / sortie |
|---|---|---|
| **Secret dans l'état ou un artifact** | Révoquer et tourner le secret, restreindre l'accès au stockage, identifier la fuite via logs, nettoyer les versions si possible | Rapport d'incident, secret tourné, accès corrigés |
| **Pipeline compromis** | Désactiver les workflows, révoquer les rôles OIDC/sessions, examiner les runs et artifacts, faire tourner les secrets | Chronologie, portée, corrections de permissions |
| **État corrompu ou perdu** | Stopper les applies, restaurer depuis une version/sauvegarde, vérifier la cohérence avec les ressources réelles, réconcilier | Restauration testée, écart documenté |
| **Webhook d'admission indisponible** | Vérifier pods, `failurePolicy`, métriques, basculer en procédure d'urgence si nécessaire, rétablir la haute disponibilité | Post-mortem, SLO, plan de capacité |
| **Politique qui bloque la production à tort** | Exception temporaire contrôlée ou retrait de la règle, ticket, correction de la politique, test de non-régression | Exception tracée, politique corrigée et testée |
| **Dérive détectée** | Qualifier, contenir, réconcilier par le code, mettre à jour les détections | Ticket, plan/apply approuvé, drift revenu à 0 |

**Lecture pas à pas** : chaque runbook doit contenir le déclencheur, les rôles, les commandes exactes (avec les noms de rôles/espaces réservés), les critères de sortie, les communications et la révocation des accès temporaires. Testez au moins le runbook de dérive et celui de perte d'état dans un environnement de lab ; un runbook non testé est une hypothèse.

### 8.4.3 Métriques et SLO

- **Délai de plan** et taux d'échec de plan ; **délai entre plan et apply**.
- **Taux de dérive** : nombre d'environnements avec drift > 0, ancienneté de la dérive.
- **Violations de politiques** par règle et par environnement ; **exceptions actives** et **exceptions expirées**.
- **Disponibilité et latence** des webhooks Gatekeeper/Kyverno ; **pods prêts**, taux d'erreur.
- **Accès à l'état** : lectures inhabituelles, échecs d'autorisation, accès hors pipeline.
- **Temps de résolution** des incidents et des tickets de politique ; **couverture des tests** des modules et politiques.

> **En production / hedge fund**
> Publiez un tableau de bord unique plateforme/sécurité avec les SLO et les alertes. Revoyez chaque mois les exceptions et chaque trimestre les politiques et les rôles. Liez chaque changement à un ticket et chaque incident à un post-mortem sans blâme. La conformité DORA/NIS2/CRA n'est pas un document séparé : elle se démontre par les journaux, les revues, les tests de restauration et les procédures d'urgence que la plateforme produit en fonctionnement normal.

## 8.5 Maturité et feuille de route

| Niveau | Caractéristiques | Risque typique |
|---|---|---|
| **1 : Manuel** | Console, scripts locaux, pas d'état partagé fiable | Dérive permanente, secrets exposés |
| **2 : Répétable** | IaC versionné, état distant, plan/apply de base | Identités larges, politiques absentes ou non testées |
| **3 : Gouverné** | OIDC, plan/apply séparés, politiques testées, audit, drift | Exceptions non maîtrisées, résilience limitée |
| **4 : Optimisé** | SLO, automatisation contrôlée, tests de chaos/restauration, amélioration continue | Complexité à documenter et à maintenir |

**Feuille de route 90 jours type** : jours 1–30, état distant chiffré, lock, modules, OIDC et pipeline plan/apply ; jours 31–60, politiques Terraform et Kubernetes en mode observation, tests, journal d'audit ; jours 61–90, passage en bloquant sur les contrôles critiques, drift planifié, runbooks testés, tableau de bord et revue des exceptions.

## 8.6 Quiz

1. Pourquoi un seul rôle apply pour dev et prod est-il un anti-pattern ? Quelles alternatives proposez-vous ?
2. Un auditeur demande la preuve qu'un changement prod a été revu. Quels éléments devez-vous pouvoir fournir et comment sont-ils reliés ?
3. Une nouvelle politique de chiffrement génère 40 % de faux positifs en production. Quelle démarche suivez-vous avant de la rendre bloquante ?
4. Comment répondez-vous à une dérive détectée en production sans casser l'activité de trading ?
5. Quelle différence faites-vous entre sauvegarde de l'état et capacité de restauration ? Comment testez-vous cette dernière ?

<details><summary>Réponses</summary>

1. Parce qu'une erreur, un bug de pipeline ou une compromission du rôle donne un accès en écriture aux deux environnements, et qu'aucune séparation de comptes, d'états ou d'approbations n'arrête le blast radius. Il faut des identités distinctes par environnement, idéalement des comptes cloud séparés, des rôles OIDC `plan`/`apply`/`drift` par environnement, des environnements CI protégés et des approbations liées au hash du plan pour la production.
2. Le commit et le diff revus, le ticket de changement, le plan exact (ou son hash et l'artifact chiffré), l'identité du job et le rôle utilisé (session OIDC), l'identité de l'approbateur et l'horodatage, le résultat de l'apply et les journaux cloud, ainsi que les résultats des politiques. Ces éléments sont reliés par le hash du plan, l'identifiant du run et le numéro de ticket ; ils sont conservés dans un stockage d'audit inaccessible en écriture aux équipes et sans secrets.
3. On la déploie en `dryrun`/`Audit`, on analyse les violations et les faux positifs avec les équipes concernées, on corrige les politiques, les templates, les fixtures ou les ressources légitimes, on ajoute des exceptions temporaires et contrôlées si nécessaire, puis on passe en `Warn`/observation, et enfin en `Deny` après communication et tests de non-régression. On garde une trace des décisions et on mesure l'impact avant et après.
4. On qualifie la dérive (légitime, erreur ou malveillante), on crée un ticket, on vérifie les journaux d'audit, on contenant si nécessaire (révocation d'identités, isolement de la ressource), puis on réconcilie par le code avec un plan revu et approuvé, ou par la procédure d'urgence documentée si l'activité est menacée. On ne corrige pas à la main en boucle et on ne lance pas un apply automatique non revu ; on met à jour détection et politique pour éviter la récidive, et on documente l'incident.
5. La sauvegarde est la copie de l'état (versionnée, chiffrée, hors site) ; la restauration est la capacité prouvée à retrouver un état cohérent, avec la bonne clé, dans un délai acceptable, et à réconcilier les ressources réelles. On la teste en lab ou en exercice : simuler une perte d'état, restaurer une version antérieure, vérifier le déchiffrement et exécuter un plan de contrôle sans apply. Le test doit être répété et documenté ; une sauvegarde jamais restaurée peut être inutilisable.

</details>
<!-- DETAIL:FIN -->
