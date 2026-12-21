# Module 7 — Infrastructure, cloud et IaC : la sécurité par la configuration

> **Objectifs**
>
> - Traiter l'IaC comme du code de production : revue, état protégé, analyse statique, politiques, dérive.
> - Écrire des garde-fous exécutables avec OPA/Conftest, Checkov ou Trivy et les intégrer à la CI.
> - Appliquer un socle cloud : landing zone, refus des clés longue durée, journalisation, segmentation, posture continue.
> - Comprendre zero trust, mTLS, SPIFFE/SPIRE et les appliquer là où ils ont du sens.
> - Préparer la migration post-quantique : inventaire cryptographique (CBOM), agilité, plan 2027-2035.

**Durée** : 2 h 45 · **Prérequis** : Modules 4-6 · **TP associé** : TP 7.

## 7.1 L'IaC est une surface d'attaque

Terraform/OpenTofu, Pulumi, Helm, Kustomize, Argo CD/Flux : toute l'infrastructure est décrite par du code qui finit par être exécuté avec des privilèges élevés. Les risques :

- **État IaC** : le fichier d'état contient l'inventaire complet et parfois des secrets (mots de passe générés, clés, sorties). Il doit être stocké dans un backend distant **chiffré, verrouillé, à accès restreint et journalisé**, jamais dans Git. Sauvegardes et restauration testées.
- **Modules et providers** : dépendances tierces exécutées avec les droits du pipeline. Épinglez les versions, préférez les sources vérifiées, méfiez-vous des modules communautaires et des *dependency confusion* (namespaces).
- **Plan = revue** : le plan doit être produit dans un contexte de confiance, stocké comme artefact, relu, puis **appliqué sans être régénéré** (sinon ce n'est pas le plan relu qui est appliqué). Les sorties de plan peuvent contenir des données sensibles : protégez-les.
- **Drift** : une modification manuelle en console crée un écart entre code et réalité. Détectez-le, alertez, réconciliez ou importez le changement dans le code.
- **Secrets dans l'IaC** : références à un coffre (Vault, secret manager) et identités de workload, pas de valeurs en dur, pas de `terraform.tfvars` secret versionné.
- **Pipelines d'apply** : environnements protégés, approbation, OIDC à privilège minimal, séparation plan/apply, pas de droit d'apply depuis une PR.

```hcl
terraform {
  required_version = ">= 1.8"
  backend "s3" {
    bucket       = "acme-tfstate-prod"
    key          = "app/prod/terraform.tfstate"
    region       = "eu-west-1"
    encrypt      = true
    kms_key_id   = "arn:aws:kms:eu-west-1:123456789012:key/<uuid>"
    use_lockfile = true # Terraform >= 1.10 ; sinon verrouillage équivalent
  }
}
```

### Analyse et politiques

Les scanners IaC (Checkov, Trivy config, KICS) attrapent les mauvaises configurations connues. Les politiques OPA/Conftest ou Sentinel/CEL expriment les règles **de votre organisation**. Utilisez les deux : le scanner pour la couverture, la politique pour les décisions internes (régions autorisées, chiffrement avec votre KMS, tags obligatoires, tailles maximales, exposition publique interdite).

```bash
# Analyse statique
checkov -d . --framework terraform --output sarif --output-file checkov.sarif
trivy config --severity HIGH,CRITICAL --format sarif --output trivy-config.sarif .

# Politiques maison sur le plan Terraform/OpenTofu
terraform plan -out=tfplan
terraform show -json tfplan > plan.json
conftest test plan.json --policy policy/
```

**Exemple de politique Rego (Rego v1).**

```rego
package terraform.authz

deny contains msg if {
  some rc in input.resource_changes
  rc.type == "aws_s3_bucket"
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
```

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

**Détection des privilèges** : activez les analyseurs d'accès (IAM Access Analyzer, Policy Analyzer GCP, Entra Permissions Management si applicable), cherchez les chemins vers `AdministratorAccess`, les rôles de service surexposés, les clés non utilisées depuis 90 jours, les confiances inter-comptes inconnues. Le CIEM complète le CSPM : il ne s'agit pas seulement de « la ressource est-elle publique ? » mais de « qui peut atteindre quoi, par quel chemin ? ».

### Zero trust, mTLS et identité de charge de travail

Le zero trust opérationnel repose sur : identité forte pour chaque utilisateur et workload, autorisation par requête/ressource, segmentation, chiffrement, journalisation continue. En pratique :

- **Accès humains aux services internes** : identity-aware proxy (IAP, Teleport, Boundary, ZTNA) plutôt que VPN plan-plan ; MFA au niveau du proxy ; sessions enregistrées pour les accès privilégiés.
- **Service à service** : mTLS avec identités X.509 ou JWT à courte durée de vie, via SPIFFE/SPIRE ou un maillage (Istio ambient, Linkerd, Cilium). L'autorisation se fait sur l'identité de la charge de travail, pas sur l'IP.
- **Sortie** : filtrage DNS et egress (passerelle, proxy, allowlist par domaine), inspection TLS lorsque c'est justifié et légal, détection des exfiltrations (volume, destinations rares, DNS tunneling).
- **Attestation** : l'identité d'un workload est liée à ce qu'il exécute (image, service account, nœud), pas à un secret statique.

## 7.3 Post-quantique : ce qu'un senior DevOps doit préparer maintenant

Un ordinateur quantique cryptographiquement pertinent (CRQC) menacerait RSA, ECDSA, EdDSA et les échanges de clés classiques. La menace **« harvest now, decrypt later »** justifie de protéger dès maintenant les données à longue durée de vie (santé, secrets d'État, propriété intellectuelle, journaux, sauvegardes). Les dates directrices :

| Jalon | Source / portée | Ce que cela implique |
|---|---|---|
| **2030** | NIST IR 8547 : dépréciation des algorithmes asymétriques classiques ; CNSA 2.0 exclusif pour la signature logicielle/matériel et le réseau traditionnel (systèmes de sécurité nationale US) | Ne pas lancer de nouveaux systèmes dépendant uniquement de RSA/ECC au-delà de cette échéance |
| **2035** | NIST IR 8547 : interdiction des classiques ; objectif global US et UK | Migration complète attendue |
| **2028 / 2031 / 2035** | NCSC (UK) : découverte et plan / premières migrations prioritaires / migration complète | Jalons de planification utiles pour toute organisation |
| **2026-2027** | OMB M-26-15 (juin 2026) : plan de migration fédéral américain, objectif 2030 pour les systèmes prioritaires ; éléments minimaux CBOM attendus de CISA/NIST (EO 14412, mars 2027) | Les appels d'offres publics et grands comptes vont exiger plans et inventaires cryptographiques |
| **2027** | ANSSI : objectif d'exigences PQC pour l'entrée en qualification de produits ; pas d'achat de produits sans PQC raisonnable après 2030 selon l'agence | Anticiper dans les feuilles de route produits et achats |
| **2024** | FIPS 203 (ML-KEM), FIPS 204 (ML-DSA), FIPS 205 (SLH-DSA) | Algorithmes standardisés prêts à être déployés |

**Plan de migration en cinq étapes** :

1. **Inventorier** : cartographier les usages cryptographiques (TLS, signatures, certificats, coffres, disques, sauvegardes, code, firmware, tokens). Produire un **CBOM** (CycloneDX 1.7, complété par les champs de migration PQC à venir en 2.0) et le maintenir dans le temps. Outils : inventaire des certificats, scanners réseau, analyse de code, SCA, cdxgen/CBOMkit selon la maturité.
2. **Prioriser** : données à longue durée de vie et secrets d'affaires d'abord ; matériel et firmware avec cycle de vie long ; dépendances externes (fournisseurs, HSM, PKI, CDN).
3. **Agilité crypto** : abstraire les algorithmes dans la configuration, éviter les tailles et algorithmes codés en dur, s'assurer que bibliothèques et terminaux supportent la mise à jour, préférer TLS 1.3 et les modes hybrides pour les échanges de clés.
4. **Migrer par vagues** : échanges de clés hybrides (par exemple X25519 + ML-KEM-768) là où c'est supporté ; signatures PQC pour la signature de code et de firmware (ML-DSA, LMS/XMSS selon les contraintes) ; PKI et certificats prêts pour les nouveaux algorithmes.
5. **Vérifier et documenter** : tests de performance, compatibilité, plan de repli, preuves pour les clients et régulateurs.

> **Piège**
> Penser que « c'est pour 2035 ». Les échéances de migration des signatures et des systèmes à longue durée de vie sont déjà là (2027-2030 pour les marchés publics et certains secteurs), et un inventaire crypto complet prend souvent 12 à 18 mois dans une grande organisation. Commencez par le CBOM et l'agilité.

## 7.4 TP 7 — Garde-fous IaC et inventaire crypto

**Objectif** : écrire, tester et intégrer des politiques d'infrastructure, puis amorcer un inventaire cryptographique.

**Étapes** :

1. Créez un dépôt Terraform/OpenTofu minimal avec un bucket S3 public, un volume EBS non chiffré et une base accessible publiquement (valeurs de test, aucun apply réel nécessaire). Générez le plan JSON.
2. Exécutez Checkov et Trivy config ; exportez en SARIF. Listez les 5 constats les plus graves.
3. Écrivez les règles Rego de la section 7.1 (et au moins une règle supplémentaire : région autorisée ou chiffrement d'une base). Testez-les avec `conftest test` sur le plan initial (échec attendu) puis sur un plan corrigé (succès attendu).
4. Corrigez l'IaC pour obtenir un plan conforme : `block_public_access`, chiffrement KMS, base non publique. Relancez plan + politiques.
5. Ajoutez un job CI (permissions lecture seule) qui exécute plan + Conftest et échoue si une règle est violée. Ajoutez un test négatif pour vérifier que la gate fonctionne.
6. **Inventaire crypto** : listez 10 systèmes ou flux utilisant TLS/certificats/signatures dans un scénario fictif. Classez-les par durée de vie des données et par criticité. Rédigez les 5 premières lignes d'un plan de migration PQC (système, usage, algorithme actuel, cible, échéance, propriétaire). Si vous avez un outil CBOM disponible, générez un fichier CycloneDX de démonstration et vérifiez qu'il contient les actifs crypto.

**Critères de réussite** : politiques Rego testées positivement et négativement ; gate CI efficace ; plan corrigé conforme ; état Terraform distant chiffré et verrouillé ; inventaire crypto priorisé avec échéances.

> **À retenir**
> - L'IaC concentre des privilèges : **état protégé, plan relu, apply isolé, dérive surveillée**.
> - **Scanners pour la couverture, politiques maison pour vos règles**, avec tests et messages actionnables.
> - Le socle cloud tient en peu de principes : **identités fortes et éphémères, refus de l'exposition publique, chiffrement, journalisation, segmentation, sauvegardes testées**.
> - Le post-quantique est un programme de gouvernance et d'ingénierie : **inventaire (CBOM), agilité, migration par vagues, preuves**.
