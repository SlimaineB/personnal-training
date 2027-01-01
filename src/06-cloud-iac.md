# Module 7 : Infrastructure, cloud et IaC : la sécurité par la configuration

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Dans le cloud, l'infrastructure n'est plus posée à la main : elle est décrite dans des fichiers versionnés, relue en revue de code, puis appliquée par des API. Cette bascule déplace le risque. La question n'est plus seulement « le serveur est-il patché ? » mais « qui peut modifier ce fichier, avec quelle identité, et quelles ressources le prochain `apply` va-t-il créer ou détruire ? ». Trois lignes modifiées dans un module peuvent ouvrir un bucket au public, élargir une politique IAM ou désactiver la journalisation sans qu'aucun scanner d'image ne bronche. Sécuriser l'IaC consiste donc à traiter le code d'infrastructure comme du code de production : revue, état protégé, politiques exécutables, détection de dérive et preuves.

## 2. L'intuition

> **À retenir**
> - Le state est un secret de production : backend distant chiffré, verrouillé, accès restreint, sauvegarde testée.
> - Le plan est un artefact de sécurité : politiques sur le JSON du plan, apply du plan relu, détection de dérive.
> - Les politiques as code complètent les scanners : tests positifs, négatifs et limites, messages actionnables, exceptions explicites.
> - En cloud, les garde-fous d'organisation, les identités OIDC sans clé et la journalisation dans un compte dédié portent l'essentiel du risque.
> - Le post-quantique commence par un CBOM relié à des propriétaires et des échéances, avec des modes hybrides là où c'est possible.

## 3. La construction mentale

![Carte du chapitre : Module 7 : Infrastructure, cloud et IaC : la sécurité par la configuration](assets/parcours/06-cloud-iac.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **L'IaC est une surface d'attaque : six zones à surveiller**
- **Politiques as code : écrire des garde-fous testés**
- **Socle cloud : organisation, identités et journalisation**
- **Post-quantique : commencer par l'inventaire, pas par la peur**
- **Boucle complète : du plan à la preuve**

## 4. Le mécanisme réel

<!-- CONCEPT:policy-as-code -->

### L'IaC est une surface d'attaque : six zones à surveiller

La première zone est l'**état** (*state*). Ce fichier est la carte de toutes les ressources réelles, de leurs attributs et de leurs dépendances ; il contient parfois des mots de passe générés, des clés privées ou des chaînes de connexion. Un attaquant qui le lit obtient la topologie complète ; s'il peut l'écrire, il peut faire croire au prochain `apply` qu'une ressource a changé, déclencher une destruction ou adopter une ressource qu'il contrôle. Le state doit donc vivre dans un backend distant **chiffré, verrouillé, sauvegardé et journalisé**, idéalement dans un compte séparé où les développeurs n'ont pas d'écriture. Le verrouillage protège de deux pipelines simultanés, pas d'une écriture malveillante directe : seules la politique IAM du bucket, le chiffrement et la journalisation ferment ce chemin. Pensez aussi à la version de Terraform : un état produit par une version récente peut être refusé ou migré de façon irréversible par une version plus ancienne ; sauvegardez avant toute montée de version et testez la restauration en staging.

La deuxième zone regroupe les **modules et providers**. Un provider ou un module tiers s'exécute avec les droits du pipeline. Épinglez les versions, engagez le fichier de verrouillage des providers dans Git, relisez le diff des checksums et préférez un registre privé pour les modules internes. La *dependency confusion* frappe aussi Terraform : un module au nom proche d'un module maison peut être publié sur le registre public. La troisième zone est le couple **plan/apply**. Le plan est le document de revue ; l'apply doit consommer ce plan relu, pas en régénérer un nouveau, sinon un changement de variable ou de module entre les deux crée une fenêtre de type TOCTOU. Un job de plan sans droit d'écriture cloud exporte le plan et son JSON ; les politiques s'évaluent sur ce JSON ; un job d'apply protégé, après approbation, applique cet artefact après vérification d'intégrité et de fraîcheur. Le plan peut contenir des valeurs sensibles : chiffrez-le ou limitez sa rétention.

La quatrième zone est la **dérive** (*drift*) : une correction manuelle en console, un script oublié ou un incident réglé en urgence sépare le code de la réalité. Le prochain apply peut alors écraser la correction ou réintroduire une mauvaise configuration. Planifiez un `plan -detailed-exitcode` et lisez les journaux d'audit cloud pour repérer les changements hors pipeline ; ensuite, choisissez consciemment entre importer, corriger ou accepter. La cinquième zone est celle des **secrets dans l'IaC** : références vers un coffre et identités de charge de travail, jamais de valeur en clair dans un fichier `.tfvars` versionné. Attention, `sensitive = true` masque seulement l'affichage : la valeur reste dans l'état et les sorties. Enfin, la sixième zone est le **pipeline d'apply** : environnements protégés, OIDC à privilège minimal, séparation des rôles plan et apply, aucun droit d'apply depuis une pull request de fork, journalisation de qui approuve. Le rôle de plan n'a pas besoin d'écrire ; le rôle d'apply est limité au périmètre de la stack et n'est jamais un rôle d'administration générale.

| Zone | Question de sécurité | Réflexe |
|---|---|---|
| État | Qui peut lire ou écrire le state ? | Backend distant chiffré, verrouillé, accès restreint, sauvegarde testée |
| Modules et providers | Que s'exécute-t-il avec les droits du pipeline ? | Version épinglée, lockfile versionné, registre privé, revue du diff |
| Plan et apply | Applique-t-on vraiment ce qui a été relu ? | Plan exporté, politiques sur le JSON, apply du plan signé ou protégé |
| Dérive | Le code décrit-il encore la réalité ? | Détection planifiée, audit cloud, réconciliation décidée |
| Secrets | Où sont les valeurs sensibles ? | Références coffre, identités courtes, état protégé, pas de tfvars secret |
| Pipeline | Qui peut appliquer quoi, et depuis où ? | OIDC, rôles séparés, environnements protégés, journalisation des approbations |

### Politiques as code : écrire des garde-fous testés

Les scanners IaC comme Checkov, Trivy config ou KICS couvrent les mauvaises configurations connues. Ils ne connaissent pas vos décisions internes : régions autorisées, KMS d'entreprise obligatoire, tailles maximales, étiquetage, interdiction d'exposition publique. C'est le rôle des **politiques as code** (OPA/Conftest en Rego, Sentinel, Kyverno, CEL). Les deux se complètent : le scanner pour la couverture, la politique pour le contrat propre à l'organisation. Une politique se raisonne en requêtes et en ensembles : une règle `deny contains msg if { ... }` échoue dès que l'ensemble des messages est non vide. Toutes les expressions du corps doivent réussir pour que la règle se déclenche, ce qui explique des comportements subtils quand un attribut manque, lors d'une suppression ou pour une valeur « connue après apply ».

Une politique non testée est dangereuse dans les deux sens : elle peut bloquer en production pour une mauvaise raison, ou laisser passer silencieusement ce qu'elle devait interdire. Écrivez au minimum un cas positif, un cas négatif et un cas limite (attribut absent, création, mise à jour, suppression). Le test s'exécute avec `conftest verify` ou `opa test` et fait partie de la CI. Le message de refus doit être actionnable : ressource concernée, champ, valeur attendue, remède. Prévoyez une voie d'exception explicite (annotation revue, liste avec propriétaire et date d'expiration) plutôt qu'un interrupteur global qui désactive la règle. Chaque règle a un propriétaire et un cas de test ; une politique qui bloque tout sans explication finit contournée par les équipes.

```bash
terraform plan -out=tfplan
terraform show -json tfplan > plan.json
conftest test plan.json --policy policy/
conftest verify --policy policy/
```

> **Piège**
> Une règle qui exige `encrypted == true` sur un champ absent peut refuser une ressource dont le chiffrement vient d'un module ou d'un défaut du provider. Testez vos politiques sur un plan réel, couvrez création, mise à jour et suppression, et vérifiez le comportement avec `null` et les valeurs inconnues au moment du plan.

### Socle cloud : organisation, identités et journalisation

Le socle cloud repose moins sur des outils que sur des frontières. Au niveau de l'**organisation**, les politiques (SCP AWS, Azure Policy, Org Policy GCP) s'appliquent aux comptes membres et priment sur les autorisations locales. Servez-vous-en pour interdire la sortie de l'organisation, empêcher la suppression du journal d'audit, bloquer la création de clés d'accès utilisateur, restreindre les régions ou imposer votre KMS. Comprenez l'ordre d'évaluation : un refus explicite l'emporte toujours ; sinon la requête doit être autorisée à la fois par la frontière d'organisation, par une éventuelle *permission boundary* et par la politique d'identité ou de ressource. Une SCP trop large casse des services légitimes (CloudTrail doit pouvoir écrire dans son bucket) : testez-la dans une unité de sandbox avant de la déployer et documentez les exceptions.

Côté **identités**, le motif de référence est le même que dans le chapitre 1 : pas de clé statique, mais une fédération OIDC ou une identité de charge de travail, avec une politique de confiance qui restreint l'émetteur, l'audience, le sujet et si possible le workflow. Ajoutez des boundaries sur les rôles de pipeline et de service, supprimez les clés utilisateur et cherchez les chemins d'élévation de privilèges avec un outil CIEM : la question n'est pas seulement « cette ressource est-elle publique ? », mais « qui peut atteindre quoi, par quel chemin ? ».

La **journalisation** est le système nerveux du socle : audit d'organisation vers un compte de logs dédié, bucket non modifiable, rétention conforme, accès humain limité. Activez les détections managées (GuardDuty, Security Hub, SCC, Defender for Cloud), vérifiez qu'elles arrivent dans un SIEM avec propriétaire et runbook, et séparez logs et sauvegardes de la production. Pour la **segmentation**, refusez la sortie Internet par défaut, exposez les services via des points d'accès privés, contrôlez le DNS et inspectez l'egress. Le **zero trust** n'est pas un produit : identité forte par utilisateur et par charge, autorisation par requête et par ressource, chiffrement, journalisation continue. Un proxy d'identité remplace le VPN pour les accès humains ; pour le service à service, mTLS avec identités courtes via SPIFFE/SPIRE ou un maillage, et autorisation sur l'identité du workload plutôt que sur l'IP. Déployer un maillage « pour cocher zero trust » sans inventaire des flux ni refus par défaut donne une fausse assurance : le trafic est chiffré, mais n'importe qui parle à n'importe qui.

| Domaine | Contrôle prioritaire | Erreur fréquente |
|---|---|---|
| Organisation | SCP et garde-fous non délégables | Compte unique mêlant production et développement |
| Identités humaines | SSO, MFA résistante au phishing, accès juste-à-temps | Clés d'accès utilisateur longue durée |
| Identités de workload | OIDC, rôles par service et par environnement, boundaries | Rôle unique partagé, confiance OIDC sur `repo:*` |
| Stockage et bases | Chiffrement KMS, refus public, sauvegardes testées | Bucket public, snapshots partagés |
| Réseau | Segmentation, sortie contrôlée, accès privé | `0.0.0.0/0` sur l'administration, base exposée |
| Journalisation | Audit organisationnel vers compte dédié | Journaux par compte, rétention courte, alertes sans propriétaire |
| Posture | CSPM et CIEM avec workflow de remédiation | Tableau de bord sans responsable de correction |

### Post-quantique : commencer par l'inventaire, pas par la peur

Un ordinateur quantique suffisamment puissant casserait RSA, ECDSA, EdDSA et les échanges de clés classiques. La menace **« harvest now, decrypt later »** (capturer aujourd'hui un trafic chiffré pour le déchiffrer plus tard) suffit à justifier de protéger dès maintenant les données à longue durée de vie : santé, propriété intellectuelle, journaux, sauvegardes, secrets d'affaires. Les échéances ne sont pas toutes en 2035 : les standards FIPS 203/204/205 (ML-KEM, ML-DSA, SLH-DSA) sont disponibles depuis 2024 ; des jalons de planification et d'inventaire arrivent dès 2027, notamment pour les marchés publics et certains secteurs ; 2030 marque la dépréciation des algorithmes classiques dans plusieurs cadres ; 2033 et 2035 bornent les migrations complètes. Un inventaire cryptographique complet prend souvent douze à dix-huit mois dans une grande organisation : mieux vaut un CBOM partiel mais automatisé qu'un projet exhaustif reporté.

Le raisonnement diffère selon l'usage. Pour la **confidentialité** en transit, l'échange de clés est le point sensible : la parade immédiate est le mode hybride, par exemple X25519 combiné à ML-KEM-768, qui conserve une protection classique si le nouvel algorithme déçoit. Pour les **signatures** : authenticité, intégrité, signature de code : la menace dépend de la durée de vie des artefacts ; ML-DSA et SLH-DSA se déploient par vagues, avec des contraintes de taille et de compatibilité PKI. Le chiffrement **symétrique** AES-256 reste acceptable face à Grover avec une marge suffisante ; l'urgence porte sur l'asymétrique et la gestion des clés. Activer « TLS 1.3 » ne suffit pas : client, serveur, bibliothèque, terminateur TLS et certificats doivent supporter le mode hybride et aucune politique ne doit forcer une suite classique.

La démarche tient en cinq étapes : **inventorier** les usages (TLS, signatures, certificats, coffres, disques, sauvegardes, firmware, tokens), **prioriser** les données longues et les systèmes à cycle de vie long, rendre la crypto **agile**, **migrer par vagues** en commençant par les flux exposés, puis **vérifier et documenter** compatibilité, performance et repli. Un CBOM utile relie chaque actif à un propriétaire, un usage, une durée de données, un algorithme et une échéance. Même une table de quelques lignes, mise à jour par le pipeline, vaut mieux qu'un fichier oublié.

| Système | Usage | Aujourd'hui | Durée des données | Cible | Échéance |
|---|---|---|---|---|---|
| API paiements | TLS entrant | TLS 1.2, ECDHE-P256, RSA-2048 | 7 ans | TLS 1.3 hybride + ML-DSA | 2028 |
| Signature des binaires | Signature de code | RSA-3072 / SHA-256 | 10 ans | ML-DSA-65 ou hybride | 2027 |
| Sauvegardes clients | Chiffrement au repos | AES-256-GCM, clé KMS | 10 ans et plus | AES conservé, clé KMS PQC-ready | 2030 |

### Boucle complète : du plan à la preuve

Le TP du module boucle la chaîne : dépôt Terraform volontairement mauvais (bucket public, volume non chiffré, base exposée), scanners, règles Rego et tests, correction de l'IaC, preuve que le plan passe les politiques, puis inventaire crypto priorisé. En entreprise, le rythme est le même : une branche modifie l'infrastructure, la CI produit le plan et exécute les politiques, la revue humaine lit le diff, l'apply applique l'artefact approuvé, la détection de dérive et les journaux d'audit ferment la boucle. Deux indicateurs disent si le dispositif tient : la part d'applications passées par la politique sans dérogation manuelle et le délai entre détection d'une dérive et réconciliation.

## 5. L'application

**Objectifs du chapitre**

- Traiter l'IaC comme du code de production : revue, état protégé, analyse statique, politiques exécutables, dérive.
- Écrire des garde-fous Rego (Conftest/OPA) testés positivement et négativement, et les intégrer à la CI.
- Appliquer un socle cloud : landing zone, refus des clés longue durée, journalisation, segmentation, posture continue, bris de glace.
- Comprendre zero trust, mTLS, SPIFFE/SPIRE et les appliquer là où ils ont du sens, sans théâtre d'architecture.
- Préparer la migration post-quantique : inventaire cryptographique (CBOM), agilité, plan 2027-2035.
- Mettre en place dans le TP une chaîne plan → politiques → correction → preuve, et un inventaire crypto priorisé.

**Mise en pratique guidée**

- **7.4 TP 7 : Garde-fous IaC et inventaire crypto** — écrire, tester et intégrer des politiques d'infrastructure sur un plan Terraform, corriger l'IaC, prouver la gate CI, puis amorcer un inventaire cryptographique.
  - Étapes : Étape 1 : Créer un dépôt Terraform volontairement mauvais (20 min) · Étape 2 : Analyse statique et constats (20 min) · Étape 3 : Écrire et tester les politiques Rego (30 min) · Étape 4 : Corriger l'IaC et prouver le plan conforme (25 min)

## 6. La vérification

1. Pourquoi le fichier d'état Terraform doit-il être protégé comme un secret, même s'il ne contient « que » des identifiants de ressources ?
2. Pourquoi faut-il appliquer le plan relu et non régénérer un plan au moment de l'apply ?
3. Quelle est la différence entre un scanner IaC (Checkov/Trivy) et une politique Rego/Conftest ? Pourquoi faut-il les deux ?
4. Pourquoi les SCP/Azure Policy/Org Policy sont-ils plus robustes qu'une politique IAM locale pour protéger le journal d'audit ?
5. Qu'est-ce qu'une permission boundary et quel problème résout-elle ?
6. Expliquez le principe de SPIFFE/SPIRE et un risque d'une attestation mal configurée.
7. Pourquoi la menace « harvest now, decrypt later » concerne-t-elle des données chiffrées aujourd'hui, et quels systèmes prioriser ?
8. Que doit contenir minimalement un CBOM, et pourquoi l'échéance de mars 2027 (EO 14412) est-elle un sujet d'ingénierie et pas seulement de conformité ?

<details>
<summary>Réponses</summary>

1. L'état contient l'inventaire détaillé, les attributs, les sorties et parfois des mots de passe/clés :
    - Une altération ou une fuite permet de cartographier l'infrastructure, d'usurper des ressources ou de perturber les applies.
    - Il doit être chiffré, verrouillé, journalisé, sauvegardé et accessible à un nombre restreint d'identités.

2. Parce qu'un plan régénéré au moment de l'apply peut inclure des changements non relus (nouvelles valeurs, ressources modifiées entre-temps, variables changées).
    - L'artefact de plan relu et évalué par les politiques doit être celui appliqué.

3. Le scanner couvre un large catalogue de mauvaises configurations connues :
    - La politique exprime les règles et exceptions propres à l'organisation.
    - Le scanner apporte la couverture, la politique la décision et la traçabilité.

4. Parce qu'elles s'appliquent au niveau de l'organisation et priment sur les politiques IAM locales : même un administrateur du compte membre ne peut pas les contourner (sous réserve des rôles de service et du compte de gestion).
    - Protéger l'audit par IAM locale ne résiste pas à un admin compromis.

5. Une limite maximale de permissions attachée à une identité : elle plafonne ce que les politiques IAM peuvent accorder, ce qui empêche une escalade accidentelle ou malveillante par ajout de politiques.
    - Elle ne remplace pas le moindre privilège.

6. SPIFFE définit des identités de charge de travail (URI) et SPIRE délivre des certificats de courte durée après attestation du processus/nœud.
    - Risque : un sélecteur trop large (par exemple `unix:uid:0`) permet à tout processus root d'obtenir l'identité d'un autre service et d'accéder à ses ressources
    - L'attestation doit être spécifique et testée.

7. Parce qu'un adversaire peut capturer aujourd'hui du trafic ou des sauvegardes chiffrées et les déchiffrer plus tard avec un ordinateur quantique.
    - Prioriser les données à longue durée de vie (santé, secrets, PI, journaux, sauvegardes) et les systèmes dont le matériel/firmware a un cycle de vie long.

8. Un CBOM minimal contient les actifs cryptographiques (algorithmes, clés, certificats, protocoles), leur emplacement, leur propriétaire, leur usage et des métadonnées de cycle de vie.
    - L'échéance impose de savoir où et comment la cryptographie est utilisée pour migrer, acheter, qualifier et prouver : c'est un travail d'inventaire, d'automatisation et de gouvernance, pas un formulaire.


> **À retenir**
> - L'IaC concentre des privilèges : **état protégé, plan relu, apply isolé, dérive surveillée**.
> - **Scanners pour la couverture, politiques maison pour vos règles**, avec tests et messages actionnables.
> - Le socle cloud tient en peu de principes : **identités fortes et éphémères, refus de l'exposition publique, chiffrement, journalisation, segmentation, sauvegardes testées**.
> - Le post-quantique est un programme de gouvernance et d'ingénierie : **inventaire (CBOM), agilité, migration par vagues, preuves**.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Traiter l'IaC comme du code de production : revue, état protégé, analyse statique, politiques exécutables, dérive.
> - Écrire des garde-fous Rego (Conftest/OPA) testés positivement et négativement, et les intégrer à la CI.
> - Appliquer un socle cloud : landing zone, refus des clés longue durée, journalisation, segmentation, posture continue, bris de glace.
> - Comprendre zero trust, mTLS, SPIFFE/SPIRE et les appliquer là où ils ont du sens, sans théâtre d'architecture.
> - Préparer la migration post-quantique : inventaire cryptographique (CBOM), agilité, plan 2027-2035.
> - Mettre en place dans le TP une chaîne plan → politiques → correction → preuve, et un inventaire crypto priorisé.

**Durée** : 4 h · **Prérequis** : Modules 4-6 · **TP associé** : TP 7.

## 7.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> **Ce qu'il faut déjà maîtriser** : modules 4 à 6, notions de cloud (identités, réseaux, stockage, KMS), Terraform ou un outil IaC équivalent (ressource, variable, état, plan/apply), Git et CI, notions de politique as code.
>
> | Terme | Définition précise | Piège / confusion fréquente |
> |---|---|---|
> | **IaC** | Infrastructure décrite dans des fichiers versionnés et appliquée par des API | Le code décrit l'intention ; l'état réel peut diverger |
> | **État (state)** | Carte des ressources réelles et de leurs attributs, souvent sensible | Le state contient des secrets et des dépendances : stockage verrouillé, chiffré, accès restreint |
> | **Plan / apply** | Calcul du delta puis application | Lire le plan est un contrôle de sécurité : une ressource inattendue peut être créée ou détruite |
> | **Drift** | Écart entre état désiré et état réel (modification manuelle, contrôleur, ressource non gérée) | Un drift peut être légitime ou malveillant : détectez, comprenez, décidez |
> | **Backend distant / verrou d'état** | Stockage partagé de l'état avec concurrence contrôlée | Un état local ou non verrouillé provoque conflits et pertes de ressources |
> | **Module IaC / dépendance** | Bloc réutilisable / source externe (Git, registre) | Un module tiers non épinglé introduit du code dans votre pipeline |
> | **IAM** | Gestion des identités et permissions cloud | Un rôle `*:*` ou une clé statique annule les autres contrôles |
> | **Politique / trust policy** | Règles d'autorisation / conditions qui permettent à une identité d'assumer un rôle | Vérifiez `Principal`, `Action`, `Resource` et `Condition` ; évitez les jokers |
> | **Identité de charge / OIDC** | Identité cloud liée à un Pod/CI sans clé statique | La condition de confiance doit restreindre le sujet, l'audience et l'environnement |
> | **KMS / chiffrement enveloppe** | Gestion de clés / chiffrement d'une clé de données par une clé de chiffrement | Une clé trop partagée ou une politique KMS laxiste expose toutes les données |
> | **Chiffrement au repos / en transit** | Protection des données stockées / des flux réseau | « Chiffré » sans contrôle des clés ni rotation ne dit pas grand-chose |
> | **CSPM / CIEM** | Détection de mauvaises configurations cloud / analyse des droits et chemins d'identité | Une alerte CSPM sans propriétaire ni correction reste du bruit |
> | **Politique as code (OPA/Rego, Conftest, Sentinel, Kyverno)** | Contrôles exécutables appliqués au plan, au code ou à l'admission | Une politique non testée ou non bloquante ne change pas le risque |
> | **Inventaire crypto / crypto-agilité** | Recensement des algorithmes, clés, certificats et dépendances ; capacité à les remplacer | Un inventaire incomplet rend une migration post-quantique incontrôlable |
> | **HNDL / post-quantique** | *Harvest Now, Decrypt Later* : capture aujourd'hui pour déchiffrer plus tard / algorithmes résistants (ML-KEM, ML-DSA…) | La migration commence par la classification des données à longue durée de vie et l'agilité |
>
> **Analogie de départ** : l'IaC est le plan d'architecte ; le state est le registre du chantier ; le plan Terraform est la liste des travaux à faire ; le drift est une modification faite sans l'architecte ; l'IAM est le trousseau de clés ; le KMS est le coffre des clés maîtresses. Une politique as code est l'inspecteur qui refuse le permis avant les travaux.
>
> **Lecture pas à pas d'un changement IaC** : 1) qui propose, sur quelle branche, avec quelle revue ? 2) quelles identités le pipeline assume-t-il et pour combien de temps ? 3) le plan montre-t-il des destructions, des ouvertures réseau, des IAM larges ou des secrets en clair ? 4) les politiques bloquent-elles ces cas ? 5) l'état est-il verrouillé et chiffré ? 6) comment détecte-t-on et corrige-t-on le drift après application ?

Dans le cloud, l'infrastructure est décrite par du **code** (Terraform, CloudFormation, Pulumi, Helm, Kustomize) et pilotée par des API. La sécurité devient donc une propriété de la **configuration** et des **identités** : qui peut créer, modifier ou supprimer quoi, depuis où et avec quelles conditions. Le **moindre privilège IAM** consiste à accorder des actions précises sur des ressources précises, avec des conditions (MFA, réseau, tags), plutôt qu'un rôle administrateur partagé. Les rôles de service et les identités de charge de travail remplacent les clés statiques.

L'**IaC** introduit un décalage entre l'état désiré (le code) et l'état réel (les ressources cloud). Le **drift** peut venir d'une modification manuelle, d'un contrôleur ou d'une ressource non gérée ; il faut le détecter, le comprendre et décider s'il faut importer, corriger ou accepter. Le **state** Terraform contient des données sensibles et des dépendances : il doit être stocké dans un backend verrouillé, chiffré, avec accès restreint et historique. Les secrets ne doivent pas être en clair dans le code ou les variables d'environnement ; utilisez un coffre et des références.

La **politique as code** (OPA/Rego, Conftest, Kyverno, Sentinel) permet de vérifier les plans avant application : chiffrement, réseau, tags, tailles, exposition publique, IAM. Le **CSPM** détecte les dérives et les mauvaises configurations en continu, mais il ne remplace pas la revue des identités et des chemins d'attaque. Le module montre comment intégrer plan, politiques, détection et réponse dans un cycle cloud reproductible.

## 7.1 L'IaC est une surface d'attaque

Terraform/OpenTofu, Pulumi, Helm, Kustomize, Argo CD/Flux : toute l'infrastructure est décrite par du code qui finit par être exécuté avec des privilèges élevés. Un changement de trois lignes dans un module peut ouvrir un bucket au public, créer un rôle d'administration ou désactiver la journalisation. Le modèle de menace couvre six zones.

### 1. L'état (state) est un secret de production

Le fichier d'état contient l'inventaire complet des ressources, leurs attributs, les sorties, et parfois des mots de passe générés, des clés privées, des chaînes de connexion. Il doit être stocké dans un backend distant **chiffré, verrouillé, à accès restreint, sauvegardé et journalisé**, jamais dans Git. Une altération de l'état (ajout d'une ressource, modification d'un attribut hors code) peut conduire à des actions destructrices ou à l'import d'une ressource malveillante lors du prochain apply. Le verrouillage évite deux applies concurrents de corrompre l'état.

```hcl
terraform {
  required_version = ">= 1.10"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
  backend "s3" {
    bucket       = "acme-tfstate-prod"
    key          = "app/prod/terraform.tfstate"
    region       = "eu-west-1"
    encrypt      = true
    kms_key_id   = "arn:aws:kms:eu-west-1:123456789012:key/<uuid>"
    use_lockfile = true   # verrouillage natif S3 depuis Terraform 1.10 ; sinon table DynamoDB
  }
}
```

L'état doit être dans un **compte séparé** ou un chemin auquel le pipeline d'apply a accès mais que les humains et les PR ne peuvent pas modifier. Le bucket d'état : versionnement activé, `block_public_acls`, chiffrement KMS, politique de bucket limitant les rôles autorisés, journalisation des accès, et suppression interdite. Testez la restauration de l'état comme une sauvegarde de production.

Le risque concret autour de l'état mérite d'être déroulé. Si un attaquant obtient un accès en lecture au bucket, il découvre la topologie complète, les noms de ressources, les rôles et parfois des attributs sensibles ; en écriture, il peut modifier l'état pour que le prochain apply croie qu'une ressource a changé, détruise une ressource ou en adopté une autre. Le verrouillage protège de la concurrence entre deux pipelines, pas d'un attaquant qui écrit directement dans le backend : seuls la politique IAM du bucket, le chiffrement et la journalisation limitent ce scénario. En pratique, le pipeline qui exécute `plan` n'a pas besoin d'écrire l'état ; seuls l'`apply` et les opérations de maintenance doivent pouvoir le modifier. Le backend doit aussi être configuré après `terraform init` avec le bon compte et la bonne région, et la version de l'état doit être compatible avec la version de Terraform utilisée : un état produit par une version récente peut être refusé ou migré de façon irréversible par une version plus ancienne. Sauvegardez l'état avant toute montée de version et testez la récupération dans un environnement de staging, pas au moment d'un incident en production.

### 2. Modules et providers : du code tiers privilégié

Un provider ou un module exécute du code avec les droits du pipeline. Réglez `~>` sur une version mineure (pour absorber les correctifs), engagez le fichier `.terraform.lock.hcl` dans Git et vérifiez le diff en revue (checksums `h1:` des providers). Pour les modules internes, utilisez un registre privé avec revue et signature ; pour les modules communautaires, épinglez un commit ou une version, lisez le code, évitez les modules qui créent des rôles larges ou désactivent les garde-fous. Le risque de *dependency confusion* existe sur les registres Terraform comme sur npm : un module au nom proche d'un module interne peut être publié sur le registre public.

### 3. Plan = revue, apply = plan relu

Le plan doit être produit dans un contexte de confiance, stocké comme artefact, relu, puis **appliqué sans être régénéré** : sinon, ce n'est pas le plan relu qui est appliqué (fenêtre de type TOCTOU entre plan et apply). En pratique :

- un job `plan` sur la PR, sans droit d'écriture cloud, exporte `tfplan` et le plan lisible ; les politiques s'exécutent sur le JSON du plan ;
- un job `apply` sur la branche principale ou un environnement protégé, avec approbation, télécharge exactement l'artefact `tfplan`, vérifie son intégrité et ses politiques, puis lance `terraform apply tfplan` ;
- le plan lui-même peut contenir des secrets (valeurs générées, attributs sensibles) : chiffrez-le ou restreignez sa rétention.

Le scénario TOCTOU est simple à illustrer. Le job de plan lit une variable `db_instance_class` ou un module distant à 10 h 00 et produit un plan avec une petite instance. Entre 10 h 00 et 10 h 20, un mainteneur avec les droits d'écriture sur le dépôt ou le registre de modules change la valeur ou la source du module. Si l'apply relance `terraform plan`, il applique la nouvelle valeur sans revue ; s'il applique le fichier `tfplan` relu, il applique l'ancienne valeur, ce qui est le comportement attendu. La contrepartie est que le fichier de plan doit être protégé : son intégrité (hash stocké, artefact signé ou stockage restreint) et sa fraîcheur (le plan ne doit pas être appliqué des semaines plus tard sur un état qui a changé) doivent être vérifiées avant `apply`. Le plan JSON sert aussi de contrat pour les politiques : il contient `resource_changes` avec `address`, `type`, `change.actions` (`create`, `update`, `delete`, `no-op`) et `change.after`. Testez vos règles sur les trois actions : une ressource en cours de suppression n'a pas de `after` exploitable, une ressource marquée `no-op` ne doit pas déclencher de faux positif, et une valeur inconnue au moment du plan (`known after apply`) peut apparaître comme absente. Une politique qui exige `encrypted == true` peut donc refuser à tort une ressource dont le chiffrement est fourni par un module ou un défaut ; c'est pourquoi la règle doit traiter explicitement ces cas et être testée sur un plan réel.

### 4. Dérive : le code n'est pas la réalité

Une modification manuelle en console, un script oublié, un incident de production corrigé « en urgence » crée un écart entre code et réalité. Le prochain apply peut alors écraser la correction ou réintroduire un état dangereux. Activez une détection planifiée (`terraform plan -detailed-exitcode`, `tofu plan -detailed-exitcode`) et alertez sur la dérive, ou lisez les journaux d'audit cloud pour détecter les changements hors pipeline. Réconciliez dans le code ou importez le changement, mais ne laissez pas la dérive s'accumuler.

### 5. Secrets dans l'IaC

Référencez un coffre (Vault, AWS Secrets Manager, GCP Secret Manager, Azure Key Vault) et des identités de workload. Pas de valeurs en dur, pas de `terraform.tfvars` secret versionné, pas de `sensitive = true` comme mécanisme de protection : marquer une variable `sensitive` empêche seulement son affichage, pas son stockage. Les `output` sensibles doivent être traités comme tels, et les fichiers d'état protégés en conséquence.

### 6. Pipelines d'apply

Environnements protégés et approuvés, OIDC à privilège minimal, séparation plan/apply, aucun droit d'apply depuis une PR de fork, restrictions de branches, et journalisation des identités qui approuvent. Le rôle utilisé pour le plan n'a pas besoin d'écrire ; le rôle d'apply est limité au périmètre du stack (pas `OrganizationAccountAccessRole` ni `AdministratorAccess`). Pour les stacks critiques, exigez deux approbations ou une fenêtre de changement.

### Analyse statique et politiques : couverture et décisions

Les scanners IaC (Checkov, Trivy config, KICS) attrapent les mauvaises configurations connues. Les politiques OPA/Conftest, Sentinel ou CEL expriment les règles **de votre organisation**. Utilisez les deux : le scanner pour la couverture, la politique pour les décisions internes (régions autorisées, chiffrement avec votre KMS, tags obligatoires, tailles maximales, exposition publique interdite).

```bash
# Analyse statique
checkov -d . --framework terraform --output sarif --output-file checkov.sarif
trivy config --severity HIGH,CRITICAL --format sarif --output trivy-config.sarif .

# Plan Terraform/OpenTofu : produire, relire, évaluer
terraform plan -out=tfplan
terraform show -json tfplan > plan.json
conftest test plan.json --policy policy/
```

**Exemple de politique Rego (Rego v1).**

```rego
package terraform.authz

deny contains msg if {
  some rc in input.resource_changes
  rc.type == "aws_s3_bucket_acl"
  rc.change.after.acl in {"public-read", "public-read-write", "authenticated-read"}
  msg := sprintf("ACL publique interdite sur %s", [rc.address])
}

deny contains msg if {
  some rc in input.resource_changes
  rc.type == "aws_s3_bucket_public_access_block"
  rc.change.after.block_public_acls != true
  msg := sprintf("block_public_acls doit être true sur %s", [rc.address])
}

deny contains msg if {
  some rc in input.resource_changes
  rc.type == "aws_ebs_volume"
  rc.change.after.encrypted != true
  msg := sprintf("Le volume EBS doit être chiffré : %s", [rc.address])
}

deny contains msg if {
  some rc in input.resource_changes
  rc.type == "aws_db_instance"
  rc.change.after.publicly_accessible == true
  msg := sprintf("La base RDS ne doit pas être publiquement accessible : %s", [rc.address])
}
```

**Tester les politiques** : une politique non testée est une politique qui bloquera en production pour une mauvaise raison, ou acceptera silencieusement. Écrivez au minimum un test positif (ressource conforme acceptée), un test négatif (ressource non conforme refusée) et un test de cas limite (attribut absent, ressource en création ou en mise à jour). Exemple de test Rego exécuté par `conftest verify` ou `opa test` :

```rego
package terraform.authz_test

import data.terraform.authz

test_acl_publique_refusee if {
  count(terraform.authz.deny) == 1 with input as {"resource_changes": [{
    "address": "aws_s3_bucket_acl.public",
    "type": "aws_s3_bucket_acl",
    "change": {"after": {"acl": "public-read"}}
  }]}
}

test_bucket_prive_accepte if {
  count(terraform.authz.deny) == 0 with input as {"resource_changes": [{
    "address": "aws_s3_bucket_acl.private",
    "type": "aws_s3_bucket_acl",
    "change": {"after": {"acl": "private"}}
  }]}
}
```

```bash
conftest verify --policy policy/
# PASS - policy/terraform/authz_test.rego
# 2 tests, 2 passed
```

Une politique Rego se raisonne en termes de **requêtes et d'ensembles**. La règle `deny contains msg if { ... }` produit un ensemble de messages ; Conftest échoue si cet ensemble est non vide. Dans le corps de la règle, toutes les expressions doivent réussir pour que la règle s'applique : si `rc.change.after` est absent (suppression), l'accès peut produire une valeur indéfinie et la règle ne déclenche pas, ce qui est souvent souhaitable mais doit être testé. À l'inverse, `!= true` sur un champ absent peut évaluer vrai selon la structure et bloquer une ressource en cours de création sans attribut ; vérifiez toujours le comportement avec `null` et avec un attribut manquant. Attention aux pièges de nommage : `input.resource_changes` n'existe que pour le JSON d'un plan Terraform, pas pour une configuration brute ; une politique qui attend ce champ et reçoit un autre format échoue ou passe à vide. Enfin, évitez les règles fondées sur des valeurs par défaut d'un provider ou d'un module : le plan peut ne pas les contenir, et une règle qui « ne voit rien » ne bloque rien. Les tests doivent couvrir au minimum création, mise à jour, suppression, attribut absent et ressource d'un autre type.

**Bonnes pratiques de politique** :

- **Message actionnable** : indiquer la ressource, le champ, la valeur attendue et, si possible, le remède.
- **Exception explicite** : un mécanisme d'exception revu (annotation de ressource approuvée en revue, liste d'exceptions avec propriétaire, justification, date d'expiration) plutôt qu'une variable globale qui désactive la règle.
- **Pas de faux positifs silencieux** : les ressources créées par un module ou un `dynamic` block doivent être couvertes ; testez sur le plan réel, pas seulement sur des exemples.
- **Propriétaire par règle** : qui maintient la règle, qui décide de l'exception, qui la retire.

> **Piège**
> Une politique qui bloque tout sans message clair ni test conduit à la contourner. Chaque règle doit avoir un message actionnable, un test positif et un test négatif (`conftest test` sur des fixtures), un propriétaire, et un chemin d'exception explicite (par exemple via une annotation de ressource approuvée en revue, jamais une variable globale qui désactive la règle).

## 7.2 Socle cloud : les contrôles qui comptent

| Domaine | Bonnes pratiques 2026 | Erreurs fréquentes |
|---|---|---|
| **Organisation et comptes** | Multi-comptes/projets par domaine (prod, non-prod, sécurité/logs, réseau, sandbox) ; politiques d'organisation (SCP, Azure Policy, Org Policy) ; facturation et quotas surveillés | Un compte fourre-tout, production et dev mélangés, compte racine utilisé au quotidien |
| **Identités humaines** | Fédération SSO vers les rôles cloud, MFA résistante au phishing, accès JIT, revues d'accès ; suppression des clés d'accès utilisateur | Clés d'accès IAM longue durée, utilisateurs IAM locaux, rôles `Owner`/`Administrator` par défaut |
| **Identités de workload** | Rôles IAM/identités managées/OIDC, permissions par service et par environnement, conditions (`aws:SourceAccount`, `sub` OIDC), *permission boundaries* | Rôle unique partagé par tous les workloads, confiance OIDC sur `repo:*`, clés dans des variables CI |
| **Stockage et bases** | Chiffrement avec clés gérées (KMS), blocage public au niveau compte/ressource, versionnement, sauvegardes chiffrées, accès par identité | Bucket public, chiffrement désactivé, sauvegardes non testées, snapshots partagés publiquement |
| **Réseau** | Segmentation par VPC/VNet et sous-réseaux, points d'accès privés (PrivateLink, Private Service Connect), pas de sortie Internet par défaut, pare-feux et DNS contrôlés, inspection de sortie | `0.0.0.0/0` sur SSH/RDP, bases exposées publiquement, roaming réseau entre prod et dev |
| **Journalisation et détection** | Journal d'audit organisationnel (CloudTrail, Cloud Audit Logs, Activity Logs) vers un compte de logs immuable, GuardDuty/Security Hub, SCC, Defender for Cloud, Config/Azure Policy | Journaux par compte non agrégés, rétention courte, aucun propriétaire des alertes |
| **Posture (CSPM/CIEM)** | Inventaire continu, détection des chemins d'élévation, remédiation automatique sur low-risk, scan des images et des workloads | Tableau de bord sans workflow de remédiation, alertes non triées |
| **Gestion des clés** | KMS/HSM, clés par usage et par environnement, rotation, politiques de clés strictes, accès journalisé, y compris pour les signatures de code | Une clé maîtresse pour tout, accès `kms:*` large, clés exportées dans des fichiers |
| **Résilience** | Sauvegardes immuables/WORM, restauration testée, plans de reprise, isolation du compte de sauvegarde | Sauvegarde dans le même compte compromis, jamais restaurée |
| **Bris de glace** | Compte d'urgence scellé, alertes à chaque usage, procédure à deux personnes, testé | Compte admin partagé, mot de passe dans un gestionnaire sans double contrôle |

### Organisation : les garde-fous qui ne se contournent pas

Les politiques d'organisation (AWS Organizations SCP, Azure Policy, GCP Organization Policy) s'appliquent aux comptes/projets membres et **priment sur les politiques IAM locales**. Utilisez-les pour rendre dangereuses ou impossibles les actions critiques :

- empêcher la sortie de l'organisation (`organizations:LeaveOrganization`) et la suppression du journal d'audit ;
- interdire la création de clés d'accès IAM utilisateur (ou les restreindre à un rôle de bris de glace) ;
- restreindre les régions autorisées et les types de ressources ;
- bloquer la désactivation de la journalisation, de la protection des menaces ou des politiques de garde ;
- imposer le chiffrement et l'usage de clés KMS d'entreprise pour les stockages sensibles.

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyLeaveOrg",
      "Effect": "Deny",
      "Action": ["organizations:LeaveOrganization"],
      "Resource": "*"
    },
    {
      "Sid": "ProtectAudit",
      "Effect": "Deny",
      "Action": [
        "cloudtrail:StopLogging",
        "cloudtrail:DeleteTrail",
        "config:StopConfigurationRecorder",
        "guardduty:DeleteDetector"
      ],
      "Resource": "*"
    }
  ]
}
```

**Limites** : les SCP ne s'appliquent pas au compte de gestion ni aux rôles de service liés, et un refus trop large casse des services (par exemple CloudTrail doit pouvoir écrire dans le bucket de logs). Testez les SCP dans une OU de sandbox avant de les déployer, et documentez les exceptions. Les garde-fous de sécurité ne se délèguent pas aux équipes produit : un refus d'écriture sur le journal d'audit doit être **impossible à lever** par un administrateur de compte membre.

Pour raisonner sur une décision IAM dans AWS, il faut comprendre l'ordre d'évaluation. Une requête est évaluée à travers une chaîne de garde-fous : SCP au niveau organisation (et éventuellement RCP pour les ressources), permission boundary, politiques d'identité, politiques de ressources et éventuelles politiques de session. Une dimension explicite `Deny` l'emporte toujours ; sinon la requête doit être explicitement autorisée à la fois par la frontière de l'organisation, par la permission boundary et par la politique d'identité ou de ressource. Un administrateur de compte membre peut donc accorder une permission, mais pas dépasser ce que la SCP et la boundary autorisent. C'est ce qui rend ces deux mécanismes utiles : la SCP interdit globalement une action à tous les comptes d'une OU, la permission boundary plafonne les droits d'un rôle donné même si quelqu'un lui attache plus tard `AdministratorAccess`. En pratique, commencez par les refus organisationnels à fort effet (quitter l'organisation, supprimer l'audit, créer des clés utilisateur), puis des boundaries sur les rôles de pipeline et de service. Testez chaque garde-fou avec une identité réelle et documentez l'exception : un refus qui casse la production sera retiré en urgence, alors qu'un refus testé et expliqué tient dans le temps.

### Identités de workload : OIDC plutôt que clés

Le pattern de référence : le workload ou le pipeline obtient un jeton court par OIDC du fournisseur cloud, avec une politique de confiance qui vérifie l'émetteur, l'audience, le sujet et, si possible, le workflow. Côté AWS, une politique de confiance typique pour un rôle de release (à adapter au format `sub` immuable vu au Module 4) :

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::123456789012:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
          "token.actions.githubusercontent.com:sub": "repo:acme@123456/app@456789:environment:production"
        }
      }
    }
  ]
}
```

En GCP et Azure, le principe est le même : identité de charge de travail liée à un ServiceAccount/Kubernetes SA, ou fédération OIDC avec conditions sur le dépôt, la branche et l'environnement. Ajoutez des **permission boundaries** ou des rôles prédéfinis à privilège limité, et supprimez les clés longue durée : une clé qui existe est une clé qui fuit tôt ou tard (dépôt, log, variable CI, poste développeur).

### Journalisation et détection

- **Journal d'audit organisationnel** : CloudTrail d'organisation (toutes régions, tous comptes), Cloud Audit Logs, Activity Logs, envoyé vers un compte de logs dédié, avec une politique de bucket qui interdit la suppression/modification, une rétention conforme et un accès en lecture restreint.
- **Détection managée** : GuardDuty, Security Hub, Security Command Center, Defender for Cloud ; activez les régions où vous opérez et vérifiez que les alertes arrivent dans un SIEM ou un canal avec propriétaire et runbook.
- **Configuration** : AWS Config, Azure Policy, GCP Security Health Analytics pour détecter la dérive des ressources et des politiques ; les règles d'audit cloud sont complémentaires de l'IaC.
- **Compte de logs et compte de sauvegarde** : séparés des comptes de production, accès humain limité, alertes sur toute modification.

**Détection des privilèges** : activez les analyseurs d'accès (IAM Access Analyzer, Policy Analyzer GCP, Entra Permissions Management si applicable), cherchez les chemins vers `AdministratorAccess`, les rôles de service surexposés, les clés non utilisées depuis 90 jours, les confiances inter-comptes inconnues. Le CIEM complète le CSPM : il ne s'agit pas seulement de « la ressource est-elle publique ? » mais de « qui peut atteindre quoi, par quel chemin ? ».

### Zero trust, mTLS et identité de charge de travail

Le zero trust opérationnel repose sur : identité forte pour chaque utilisateur et workload, autorisation par requête/ressource, segmentation, chiffrement, journalisation continue. En pratique :

- **Accès humains aux services internes** : identity-aware proxy (IAP, Teleport, Boundary, ZTNA) plutôt que VPN plan-plan ; MFA au niveau du proxy ; sessions enregistrées pour les accès privilégiés.
- **Service à service** : mTLS avec identités X.509 ou JWT à courte durée de vie, via SPIFFE/SPIRE ou un maillage (Istio ambient, Linkerd, Cilium). L'autorisation se fait sur l'identité de la charge de travail, pas sur l'IP.
- **Sortie** : filtrage DNS et egress (passerelle, proxy, allowlist par domaine), inspection TLS lorsque c'est justifié et légal, détection des exfiltrations (volume, destinations rares, DNS tunneling).
- **Attestation** : l'identité d'un workload est liée à ce qu'il exécute (image, service account, nœud), pas à un secret statique.

**SPIFFE/SPIRE en deux minutes** : SPIFFE définit un identifiant URI (`spiffe://acme.internal/ns/prod/sa/payments`) et un format de certificat de charge de travail (SVID). SPIRE est l'implémentation de référence : un agent sur chaque nœud atteste le processus (binaire, conteneur, ServiceAccount Kubernetes, sélecteurs) et délivre un SVID X.509 de courte durée, renouvelé automatiquement. Les services s'authentifient mutuellement avec mTLS et prennent leurs décisions d'autorisation sur l'identité SPIFFE (par exemple « seul `payments` peut appeler `ledger:8443` »). Avantages : plus de secrets statiques entre services, identités liées au workload et non à l'IP. Limites : SPIRE est une infrastructure critique (sécurisez le serveur, les agents, la base de données d'enregistrement, les clés de confiance) ; l'attestation doit être correctement configurée (un sélecteur trop large, comme `unix:uid:0`, attribue l'identité à tout processus root) ; et mTLS ne remplace ni l'autorisation applicative ni la validation des entrées.

> **Piège**
> Déployer un maillage de services ou SPIRE « pour cocher zero trust » sans politique d'autorisation par défaut ni inventaire des flux crée une fausse assurance : le trafic est chiffré, mais tout le monde peut parler à tout le monde. Définissez d'abord les flux légitimes (qui appelle qui, sur quel port, avec quelle identité), puis appliquez une politique de refus par défaut.

## 7.3 Post-quantique : ce qu'un senior DevOps doit préparer maintenant

Un ordinateur quantique cryptographiquement pertinent (CRQC) menacerait RSA, ECDSA, EdDSA et les échanges de clés classiques. La menace **« harvest now, decrypt later »** justifie de protéger dès maintenant les données à longue durée de vie (santé, secrets d'État, propriété intellectuelle, journaux, sauvegardes). Les dates directrices :

| Jalon | Source / portée | Ce que cela implique |
|---|---|---|
| **2024** | FIPS 203 (ML-KEM), FIPS 204 (ML-DSA), FIPS 205 (SLH-DSA) | Algorithmes standardisés prêts à être déployés |
| **2026-2027** | OMB M-26-15 (juin 2026) : plan de migration fédéral américain, objectif 2030 pour les systèmes prioritaires ; éléments minimaux CBOM attendus de CISA/NIST (EO 14412, mars 2027) | Les appels d'offres publics et grands comptes vont exiger plans et inventaires cryptographiques |
| **2027** | ANSSI : objectif d'exigences PQC pour l'entrée en qualification de produits ; CNSA 2.0 : nouveaux logiciels/firmwares (systèmes de sécurité nationale US) | Anticiper dans les feuilles de route produits et achats |
| **2030** | NIST IR 8547 : dépréciation des algorithmes asymétriques classiques ; CNSA 2.0 : systèmes NSS ; ANSSI : pas d'achat de produits sans PQC raisonnable après 2030 | Ne pas lancer de nouveaux systèmes dépendant uniquement de RSA/ECC au-delà de cette échéance |
| **2033** | CNSA 2.0 : exclusivité PQC pour les systèmes NSS | Les systèmes de sécurité nationale américains doivent avoir achevé leur migration |
| **2035** | NIST IR 8547 : interdiction des classiques ; objectif global US et UK | Migration complète attendue |
| **2028 / 2031 / 2035** | NCSC (UK) : découverte et plan / premières migrations prioritaires / migration complète | Jalons de planification utiles pour toute organisation |

Le mécanisme à comprendre pour prioriser n'est pas le même selon l'usage cryptographique. Pour la **confidentialité** des données en transit, un futur ordinateur quantique pourrait casser l'échange de clés RSA/ECDH et déchiffrer un trafic capturé aujourd'hui ; c'est la menace « harvest now, decrypt later ». C'est pourquoi la migration commence par les échanges de clés hybrides (X25519 + ML-KEM), qui combinent un algorithme classique et un algorithme post-quantique : si l'un tombe, l'autre protège encore. Pour les **signatures** (authentification, intégrité, signature de code), l'attaque quantique permettrait de forger des signatures, mais le risque est surtout futur et dépend de la durée de vie des artefacts et des systèmes ; les signatures PQC (ML-DSA, SLH-DSA) se déploient par vagues, avec des contraintes de taille, de performance et de compatibilité de PKI. Le chiffrement **symétrique** (AES-256) n'est pas cassé par Grover au-delà d'une réduction de sécurité qui reste acceptable avec des clés de 256 bits ; l'urgence porte donc sur l'asymétrique et sur la gestion des clés qui l'entoure. Un piège fréquent est de croire qu'il suffit d'activer une option TLS 1.3 : encore faut-il que le serveur, le client, la bibliothèque, le terminateur TLS, le load balancer et les certificats supportent l'algorithme, et que la politique de sécurité ne force pas une suite classique. D'où l'importance d'un inventaire par actif (CBOM) et de tests de compatibilité bout en bout avant de basculer une flotte.

**Plan de migration en cinq étapes** :

1. **Inventorier** : cartographier les usages cryptographiques (TLS, signatures, certificats, coffres, disques, sauvegardes, code, firmware, tokens). Produire un **CBOM** (CycloneDX 1.7, complété par les champs de migration PQC à venir en 2.0) et le maintenir dans le temps. Outils : inventaire des certificats, scanners réseau, analyse de code, SCA, cdxgen/CBOMkit selon la maturité.
2. **Prioriser** : données à longue durée de vie et secrets d'affaires d'abord ; matériel et firmware avec cycle de vie long ; dépendances externes (fournisseurs, HSM, PKI, CDN).
3. **Agilité crypto** : abstraire les algorithmes dans la configuration, éviter les tailles et algorithmes codés en dur, s'assurer que bibliothèques et terminaux supportent la mise à jour, préférer TLS 1.3 et les modes hybrides pour les échanges de clés.
4. **Migrer par vagues** : échanges de clés hybrides (par exemple `X25519MLKEM768`, combinaison X25519 + ML-KEM-768) là où c'est supporté ; signatures PQC pour la signature de code et de firmware (ML-DSA, LMS/XMSS selon les contraintes) ; PKI et certificats prêts pour les nouveaux algorithmes.
5. **Vérifier et documenter** : tests de performance, compatibilité, plan de repli, preuves pour les clients et régulateurs.

**Exemple de ligne d'inventaire crypto (CBOM simplifié)** :

| Système | Usage | Algorithme actuel | Durée des données | Cible | Échéance | Propriétaire |
|---|---|---|---|---|---|---|
| API paiements | TLS entrant | TLS 1.2, ECDHE-P256, RSA-2048 | 7 ans | TLS 1.3 hybride X25519MLKEM768 + ML-DSA | 2028 | Équipe paiements |
| Signature des binaires | Signature de code | RSA-3072 / SHA-256 | 10 ans | ML-DSA-65 (ou hybride) | 2027 | Plateforme |
| Sauvegardes clients | Chiffrement au repos | AES-256-GCM (clé KMS) | 10 ans+ | Conservé (symétrique), clé KMS PQC-ready | 2030 | Infra |
| VPN partenaires | Échange de clés | IKEv2, ECDH P-256 | 5 ans | ML-KEM hybride | 2029 | Réseau |

Le CBOM CycloneDX 1.7 permet de décrire des actifs cryptographiques dans un format lisible par machine. Exemple minimal d'un composant de type `cryptographic-asset` :

```json
{
  "bomFormat": "CycloneDX",
  "specVersion": "1.7",
  "components": [
    {
      "type": "cryptographic-asset",
      "bom-ref": "crypto/tls-legacy",
      "name": "TLS 1.2 - ECDHE-RSA-AES128-GCM-SHA256",
      "cryptoProperties": {
        "assetType": "protocol",
        "protocolProperties": {
          "type": "tls",
          "version": "1.2",
          "cipherSuites": [
            { "name": "TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256" }
          ]
        }
      }
    }
  ]
}
```

Les champs exacts dépendent du profil et de la version ; l'important est de relier chaque actif à un **propriétaire**, un **usage**, une **durée de vie des données**, un **algorithme** et une **échéance**. L'EO 14412 fixe au **19 mars 2027** l'échéance pour les éléments CBOM minimaux ; mieux vaut un inventaire partiel, automatisé et mis à jour qu'un projet exhaustif reporté.

> **Piège**
> Penser que « c'est pour 2035 ». Les échéances de migration des signatures et des systèmes à longue durée de vie sont déjà là (2027-2030 pour les marchés publics et certains secteurs), et un inventaire crypto complet prend souvent 12 à 18 mois dans une grande organisation. Commencez par le CBOM et l'agilité.

## 7.4 TP 7 : Garde-fous IaC et inventaire crypto

**Objectif** : écrire, tester et intégrer des politiques d'infrastructure sur un plan Terraform, corriger l'IaC, prouver la gate CI, puis amorcer un inventaire cryptographique.

**Prérequis** : `terraform` ou `tofu` (OpenTofu), `conftest`, `checkov` et/ou `trivy`, `jq`, `git`. Aucun compte cloud n'est nécessaire : le provider AWS est configuré avec des identifiants factices et des validations désactivées pour permettre le plan hors ligne (après téléchargement du provider par `init`).

### Étape 1 : Créer un dépôt Terraform volontairement mauvais (20 min)

```bash
mkdir -p tp7/policy && cd tp7
cat > versions.tf <<'EOF'
terraform {
  required_version = ">= 1.8"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region                      = "eu-west-1"
  access_key                  = "test"
  secret_key                  = "test"
  skip_credentials_validation = true
  skip_requesting_account_id  = true
  skip_metadata_api_check     = true
  skip_region_validation      = true
}
EOF

cat > main.tf <<'EOF'
resource "aws_s3_bucket" "public" {
  bucket = "acme-tp7-public-12345"
}

resource "aws_s3_bucket_acl" "public" {
  bucket = aws_s3_bucket.public.id
  acl    = "public-read"
}

resource "aws_s3_bucket_public_access_block" "public" {
  bucket                  = aws_s3_bucket.public.id
  block_public_acls       = false
  block_public_policy     = false
  ignore_public_acls      = false
  restrict_public_buckets = false
}

resource "aws_ebs_volume" "data" {
  availability_zone = "eu-west-1a"
  size              = 10
  encrypted         = false
}

resource "aws_db_instance" "main" {
  identifier          = "tp7-db"
  engine              = "postgres"
  instance_class      = "db.t3.micro"
  allocated_storage   = 20
  username            = "app"
  password            = "exemple-non-secret"
  skip_final_snapshot = true
  publicly_accessible = true
}
EOF

git init -b main && git add . && git commit -m "infrastructure initiale (non conforme)"
terraform init -input=false
terraform plan -input=false -out=tfplan
terraform show -json tfplan > plan.json
jq '.resource_changes | length' plan.json
# 5  (les 5 ressources du plan)
```

Si `terraform init` échoue faute de réseau, utilisez un miroir de providers ou un environnement avec accès au registre. Si `plan` échoue sur des données de provider, vérifiez que les options `skip_*` sont présentes et qu'aucune ressource ne dépend d'un data source AWS.

### Étape 2 : Analyse statique et constats (20 min)

```bash
checkov -d . --framework terraform --output sarif --output-file checkov.sarif || true
trivy config --severity HIGH,CRITICAL --format sarif --output trivy-config.sarif . || true

jq -r '.runs[].results[] | "\(.ruleId)\t\(.level // .properties.severity)\t\(.message.text)"' checkov.sarif | head -20
jq -r '.runs[].results[] | "\(.ruleId)\t\(.level)\t\(.message.text)"' trivy-config.sarif | head -20
```

**Résultats attendus (indicatifs)** : Checkov remonte des constats du type `CKV_AWS_20` (bucket S3 avec ACL publique), `CKV_AWS_19`/`CKV_AWS_21` (chiffrement/versionnement du bucket), `CKV_AWS_3` (chiffrement EBS), `CKV_AWS_17` (RDS publiquement accessible), `CKV_AWS_23` (security group) ; Trivy remonte des règles `AVD-AWS-*` équivalentes. Les identifiants exacts évoluent avec les versions : notez pour chaque constat la ressource concernée et le risque. Sélectionnez les 5 plus graves et justifiez.

### Étape 3 : Écrire et tester les politiques Rego (30 min)

Créez `policy/terraform/authz.rego` avec les règles de la section 7.1 (S3 ACL publique, public access block, EBS non chiffré, RDS publique) et `policy/terraform/authz_test.rego` avec au moins deux tests (positif et négatif). Puis :

```bash
conftest test plan.json --policy policy/
```

**Résultat attendu** :

```text
FAIL - plan.json - terraform.authz - ACL publique interdite sur aws_s3_bucket_acl.public
FAIL - plan.json - terraform.authz - block_public_acls doit être true sur aws_s3_bucket_public_access_block.public
FAIL - plan.json - terraform.authz - Le volume EBS doit être chiffré : aws_ebs_volume.data
FAIL - plan.json - terraform.authz - La base RDS ne doit pas être publiquement accessible : aws_db_instance.main

4 tests, 0 passed, 0 warnings, 4 failures, 0 exceptions
```

Testez aussi les fixtures et les tests unitaires :

```bash
conftest verify --policy policy/
# PASS - policy/terraform/authz_test.rego
# 2 tests, 2 passed
```

Ajoutez une règle supplémentaire de votre choix (par exemple interdire les security groups avec ingress `0.0.0.0/0` sur le port 22, ou imposer `storage_encrypted = true` sur RDS). Pour la tester, créez un fichier JSON minimal avec `resource_changes` et vérifiez le refus, puis corrigez la fixture et vérifiez le succès. N'oubliez pas : une règle qui ne s'applique jamais (typologie de ressource mal orthographiée, attribut imbriqué mal lu) ne protège rien.

### Étape 4 : Corriger l'IaC et prouver le plan conforme (25 min)

Corrigez `main.tf` : supprimez l'ACL publique (ou mettez `private`), passez les quatre options du public access block à `true`, `encrypted = true` sur l'EBS, `publicly_accessible = false` et `storage_encrypted = true` sur RDS. Relancez :

```bash
terraform plan -input=false -out=tfplan
terraform show -json tfplan > plan.json
conftest test plan.json --policy policy/
# 4 tests, 4 passed, 0 warnings, 0 failures, 0 exceptions
```

Si un constat Checkov/Trivy subsiste, décidez : corriger, ou documenter une exception (propriétaire, justification, expiration) dans un fichier versionné. Attention : `storage_encrypted = true` et `encrypted = true` suffisent pour les politiques de test, mais en production la politique doit aussi exiger votre **clé KMS** (`kms_key_id`) et l'absence d'exception.

### Étape 5 : Intégrer la gate à la CI (20 min)

Ajoutez `.github/workflows/iac.yml` (permissions en lecture seule, actions épinglées, pas de secret cloud pour le plan hors ligne) :

```yaml
name: iac-policy
on:
  pull_request:
permissions:
  contents: read
jobs:
  plan-policy:
    runs-on: ubuntu-24.04
    steps:
      - uses: actions/checkout@<sha-epingle>
        with:
          persist-credentials: false
      - uses: opentofu/setup-opentofu@<sha-epingle>
        with:
          tofu_version: "1.10.0"       # épinglez la version utilisée en production
      - name: Initialiser et planifier
        run: |
          set -euo pipefail
          tofu init -input=false -backend=false
          tofu plan -input=false -out=tfplan
          tofu show -json tfplan > plan.json
      - name: Installer conftest (version épinglée)
        run: |
          set -euo pipefail
          curl -sSL -o conftest.tgz "https://github.com/open-policy-agent/conftest/releases/download/v0.56.0/conftest_0.56.0_Linux_x86_64.tar.gz"
          echo "<sha256-verifie>  conftest.tgz" | sha256sum -c -
          tar -xzf conftest.tgz conftest
          sudo install -m 0755 conftest /usr/local/bin/conftest
      - name: Politiques
        run: conftest test plan.json --policy policy/
```

**Résultat attendu** : le job échoue sur une PR qui réintroduit une ressource non conforme, avec le message Rego dans les logs. Faites le test négatif : modifiez une valeur (par exemple remettez `publicly_accessible = true`), poussez sur une branche de test et vérifiez que la CI échoue. Puis corrigez et vérifiez que la CI passe. En production, le job d'apply téléchargera l'artefact `tfplan` produit par le job de plan, et non un plan régénéré.

### Étape 6 : Inventaire crypto et plan PQC (25 min)

Créez `cbom-inventaire.md` (ou `.csv`) avec 10 systèmes ou flux utilisant TLS, certificats ou signatures dans un scénario fictif (votre entreprise ou un cas réaliste : API publique, VPN, signature de code, sauvegardes, identité OIDC, messagerie, base de données, CDN, certificats internes, firmware). Pour chacun, renseignez : système, usage, algorithme actuel, durée de vie des données, criticité, cible, échéance, propriétaire.

Puis rédigez les 5 premières lignes du plan de migration (les 5 actifs les plus urgents ou à plus longue durée de vie). Justifiez l'ordre : données à longue durée de vie d'abord, matériel/firmware au cycle de vie long, dépendances externes, puis le reste. Optionnel : générez un fichier CycloneDX 1.7 de démonstration contenant au moins un composant `cryptographic-asset` et validez-le avec `jq '.specVersion, .components[0].type' cbom.json`.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `terraform init` ne télécharge pas le provider | Pas de réseau ou registre bloqué | Utiliser un miroir de providers, ou exécuter dans un environnement avec accès registre |
| `terraform plan` échoue avec des identifiants AWS invalides | Options `skip_*` manquantes ou data source | Ajouter les options dans le provider ; éviter les data sources pour le TP |
| `terraform plan` demande un backend | Backend S3 configuré ou variables d'environnement | Pour le TP, garder le backend local ; pour la production, utiliser le backend distant prévu |
| `conftest test` ne remonte rien | Politique dans un mauvais package ou `plan.json` vide | Vérifier `package terraform.authz`, `jq '.resource_changes | length' plan.json`, chemin `--policy policy/` |
| `conftest verify` échoue | Tests Rego mal formés ou import incorrect | Vérifier `import data.terraform.authz` et la structure `input` attendue ; lancer `opa test policy/` pour le détail |
| La CI échoue à `tofu plan` | Credentials AWS absents ou backend non désactivé | Pour le TP, conserver les identifiants factices et `-backend=false` ; en production, utiliser OIDC et un backend configuré |
| `checkov` ne scanne pas Terraform | Framework non détecté ou chemin incorrect | Préciser `--framework terraform` et `-d .`, vérifier la version |

**Critères de réussite** : politiques Rego testées positivement et négativement ; gate CI efficace (test négatif observé) ; plan corrigé conforme ; état Terraform distant chiffré et verrouillé dans l'architecture cible ; inventaire crypto priorisé avec échéances et propriétaires.

## 7.5 Vérifiez votre compréhension

1. Pourquoi le fichier d'état Terraform doit-il être protégé comme un secret, même s'il ne contient « que » des identifiants de ressources ?
2. Pourquoi faut-il appliquer le plan relu et non régénérer un plan au moment de l'apply ?
3. Quelle est la différence entre un scanner IaC (Checkov/Trivy) et une politique Rego/Conftest ? Pourquoi faut-il les deux ?
4. Pourquoi les SCP/Azure Policy/Org Policy sont-ils plus robustes qu'une politique IAM locale pour protéger le journal d'audit ?
5. Qu'est-ce qu'une permission boundary et quel problème résout-elle ?
6. Expliquez le principe de SPIFFE/SPIRE et un risque d'une attestation mal configurée.
7. Pourquoi la menace « harvest now, decrypt later » concerne-t-elle des données chiffrées aujourd'hui, et quels systèmes prioriser ?
8. Que doit contenir minimalement un CBOM, et pourquoi l'échéance de mars 2027 (EO 14412) est-elle un sujet d'ingénierie et pas seulement de conformité ?

**Éléments de réponse**

1. L'état contient l'inventaire détaillé, les attributs, les sorties et parfois des mots de passe/clés :
    - Une altération ou une fuite permet de cartographier l'infrastructure, d'usurper des ressources ou de perturber les applies.
    - Il doit être chiffré, verrouillé, journalisé, sauvegardé et accessible à un nombre restreint d'identités.

2. Parce qu'un plan régénéré au moment de l'apply peut inclure des changements non relus (nouvelles valeurs, ressources modifiées entre-temps, variables changées).
    - L'artefact de plan relu et évalué par les politiques doit être celui appliqué.

3. Le scanner couvre un large catalogue de mauvaises configurations connues :
    - La politique exprime les règles et exceptions propres à l'organisation.
    - Le scanner apporte la couverture, la politique la décision et la traçabilité.

4. Parce qu'elles s'appliquent au niveau de l'organisation et priment sur les politiques IAM locales : même un administrateur du compte membre ne peut pas les contourner (sous réserve des rôles de service et du compte de gestion).
    - Protéger l'audit par IAM locale ne résiste pas à un admin compromis.

5. Une limite maximale de permissions attachée à une identité : elle plafonne ce que les politiques IAM peuvent accorder, ce qui empêche une escalade accidentelle ou malveillante par ajout de politiques.
    - Elle ne remplace pas le moindre privilège.

6. SPIFFE définit des identités de charge de travail (URI) et SPIRE délivre des certificats de courte durée après attestation du processus/nœud.
    - Risque : un sélecteur trop large (par exemple `unix:uid:0`) permet à tout processus root d'obtenir l'identité d'un autre service et d'accéder à ses ressources
    - L'attestation doit être spécifique et testée.

7. Parce qu'un adversaire peut capturer aujourd'hui du trafic ou des sauvegardes chiffrées et les déchiffrer plus tard avec un ordinateur quantique.
    - Prioriser les données à longue durée de vie (santé, secrets, PI, journaux, sauvegardes) et les systèmes dont le matériel/firmware a un cycle de vie long.

8. Un CBOM minimal contient les actifs cryptographiques (algorithmes, clés, certificats, protocoles), leur emplacement, leur propriétaire, leur usage et des métadonnées de cycle de vie.
    - L'échéance impose de savoir où et comment la cryptographie est utilisée pour migrer, acheter, qualifier et prouver : c'est un travail d'inventaire, d'automatisation et de gouvernance, pas un formulaire.


> **À retenir**
> - L'IaC concentre des privilèges : **état protégé, plan relu, apply isolé, dérive surveillée**.
> - **Scanners pour la couverture, politiques maison pour vos règles**, avec tests et messages actionnables.
> - Le socle cloud tient en peu de principes : **identités fortes et éphémères, refus de l'exposition publique, chiffrement, journalisation, segmentation, sauvegardes testées**.
> - Le post-quantique est un programme de gouvernance et d'ingénierie : **inventaire (CBOM), agilité, migration par vagues, preuves**.
<!-- DETAIL:FIN -->
