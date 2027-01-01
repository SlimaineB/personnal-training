# Examen final : IaC & Policy as Code

<!-- ESSENTIEL:DEBUT -->
## En bref

Consignes : répondez de manière concise mais précise ; pour les exercices, écrivez le code demandé et justifiez brièvement les choix. Indiquez les versions d'outils lorsque le comportement en dépend. Ne recopiez pas de secrets dans vos réponses. **A1 (4 pts).** Expliquez pourquoi `sensitive = true` sur une variable Terraform ne protège pas un secret à lui seul. Citez trois endroits où la valeur peut subsister et deux contrôles complémentaires.

## Parcours du chapitre

- Partie A : Connaissances (20 points)
- Partie B : Analyse Terraform (20 points)
- Partie C : Politique Rego et tests (20 points)
- Partie D : Politiques Kubernetes (20 points)
- Partie E : Cas d'incident (20 points)
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
**Durée** : 2 h · **Barème** : 100 points · **Documents autorisés** : notes personnelles et documentation officielle hors ligne ; pas de compte cloud, pas d'assistant de code en ligne. Les réponses détaillées et le barème commenté se trouvent dans l'**Annexe E**.

Consignes : répondez de manière concise mais précise ; pour les exercices, écrivez le code demandé et justifiez brièvement les choix. Indiquez les versions d'outils lorsque le comportement en dépend. Ne recopiez pas de secrets dans vos réponses.

## Partie A : Connaissances (20 points)

**A1 (4 pts).** Expliquez pourquoi `sensitive = true` sur une variable Terraform ne protège pas un secret à lui seul. Citez trois endroits où la valeur peut subsister et deux contrôles complémentaires.

**A2 (4 pts).** Comparez le chiffrement d'état SSE-KMS côté backend et le chiffrement client OpenTofu. Dans quel scénario le second apporte-t-il une protection supplémentaire ? Que se passe-t-il en cas de perte de clé ?

**A3 (4 pts).** Un collègue propose un workspace par environnement (`dev`, `staging`, `prod`) dans un seul backend et avec un seul rôle apply. Donnez trois risques et une architecture alternative.

**A4 (4 pts).** Pourquoi la séparation plan/apply est-elle utile, et pourquoi faut-il lier l'approbation au hash du plan ? Que se passe-t-il si l'on replanifie dans le job d'apply ?

**A5 (4 pts).** Expliquez la différence entre `ConstraintTemplate` et `Constraint` dans Gatekeeper, et entre `ValidatingPolicy`, `MutatingPolicy`, `GeneratingPolicy` et `ImageValidatingPolicy` dans Kyverno 1.20. Pourquoi l'ancien `ClusterPolicy` ne doit-il plus être utilisé ?

## Partie B : Analyse Terraform (20 points)

### B1 : Lecture de plan (12 points)

On vous présente le résumé de plan suivant (les valeurs sensibles sont remplacées par `***`) :

```text
Plan: 4 to add, 1 to change, 1 to destroy.

# module.bundle.local_file.manifest_v2 will be updated in-place
~ resource "local_file" "manifest_v2" {
    ~ content = "environment=dev\nreplicas=1" -> "environment=prod\nreplicas=3"
  }

# aws_ebs_volume.ledger must be replaced
-/+ resource "aws_ebs_volume" "ledger" {
    ~ availability_zone = "eu-west-3a" -> "us-east-1a"
    ~ encrypted         = true -> false
    ~ tags              = { "env" = "prod", "owner" = "trading" } -> { "env" = "prod", "owner" = "trading" }
  }

# aws_s3_bucket.audit will be created
+ resource "aws_s3_bucket" "audit" {
    + bucket = "hf-audit-logs-prod"
    + acl    = "public-read"
    + tags   = { "env" = "prod", "owner" = "compliance" }
  }

# aws_db_instance.positions must be replaced
-/+ resource "aws_db_instance" "positions" {
    ~ storage_encrypted = true -> false
  }

# random_password.deploy_token must be replaced
-/+ resource "random_password" "deploy_token" { }

# module.bundle.local_sensitive_file.token must be replaced
-/+ resource "local_sensitive_file" "token" { content = (sensitive value) }
```

**B1.1 (4 pts)** Identifiez les changements à risque de sécurité et de disponibilité. Classez-les par gravité et expliquez la conséquence concrète de chacun.

**B1.2 (4 pts)** Quels contrôles de politique (tags, chiffrement, région, exposition) auraient dû bloquer ce plan ? Rédigez pour chacun une condition Rego ou CEL en une ligne, sans écrire la politique complète.

**B1.3 (4 pts)** Le plan remplace `random_password` et le fichier de jeton, alors qu'aucune clé n'a été modifiée dans le code. Proposez deux causes possibles dans les entrées du module et expliquez comment les détecter avant le plan.

### B2 : Correction de configuration (8 points)

```hcl
provider "aws" {
  region = "eu-west-3"
}

variable "db_password" {
  default = "MotDePasseTrading123!"
}

resource "aws_db_instance" "positions" {
  engine              = "postgres"
  instance_class      = "db.t3.medium"
  username            = "positions"
  password            = var.db_password
  allocated_storage   = 100
  skip_final_snapshot = true
}

terraform {
  backend "local" {}
}
```

**B2.1 (4 pts)** Relevez quatre problèmes de sécurité ou de fiabilité et leur correction.

**B2.2 (4 pts)** Réécrivez les extraits nécessaires : version du provider, gestion du mot de passe (sans secret en dur), configuration de backend distant avec verrouillage et chiffrement, marquage sensible de la sortie éventuelle. Précisez les versions ou options qui dépendent de l'outil (OpenTofu/Terraform).

## Partie C : Politique Rego et tests (20 points)

Écrivez une politique Rego v1 `package main` pour un plan Terraform JSON (`input.resource_changes`) et des manifestes Kubernetes (`Deployment`), avec les règles suivantes :

1. Tout volume `aws_ebs_volume` en création ou mise à jour doit avoir `encrypted == true`.
2. Tout volume `aws_ebs_volume` en création ou mise à jour doit avoir des tags `env` et `owner` non vides.
3. La zone de disponibilité d'un volume `aws_ebs_volume` doit commencer par `eu-west-3` ou `eu-west-1`.
4. Tout conteneur d'un `Deployment` doit utiliser une image préfixée par `registry.hf.internal/` et ne doit pas se terminer par `:latest`.
5. Définir `allow` vrai si et seulement si `deny` est vide.

**C1 (12 pts)** Écrivez la politique complète, avec des helpers pour les tags et les images. Justifiez le traitement des champs absents et des actions `delete`.

**C2 (8 pts)** Écrivez au moins quatre tests `package main_test` avec `with input as ...` : un cas valide sans violation, un volume non chiffré, un volume sans tag, une image interdite et un cas `:latest`. Utilisez des messages déterministes pour pouvoir asserter sur les ensembles exacts.

## Partie D : Politiques Kubernetes (20 points)

### D1 : Gatekeeper (10 points)

On vous donne ce template :

```yaml
apiVersion: templates.gatekeeper.sh/v1
kind: ConstraintTemplate
metadata:
  name: k8srequiredlabels
spec:
  crd:
    spec:
      names:
        kind: K8sRequiredLabels
  targets:
    - target: admission.k8s.gatekeeper.sh
      rego: |
        package k8srequiredlabels
        violation[{"msg": msg}] {
          some label in input.parameters.labels
          not input.review.object.metadata.labels[label]
          msg := sprintf("missing label %v", [label])
        }
```

**D1.1 (4 pts)** Ce template utilise-t-il Rego v1 ? Expliquez et réécrivez-le pour utiliser Rego v1 avec un schéma de paramètres `labels` (tableau de chaînes).

**D1.2 (3 pts)** Écrivez une `Constraint` qui applique `K8sRequiredLabels` aux Deployments, exige `owner` et `cost-center`, exclut `kube-system`, `gatekeeper-system` et `dev-sandbox`, et refuse l'admission.

**D1.3 (3 pts)** Comment vérifier que l'audit a détecté un Deployment non conforme préexistant ? Quelles sont les limites de `status.violations` et que signifie `failurePolicy: Ignore` ?

### D2 : Kyverno 1.20 (10 points)

**D2.1 (5 pts)** Réécrivez l'ancienne règle `ClusterPolicy` suivante en `ValidatingPolicy` CEL pour Kyverno 1.20 : tous les Deployments doivent avoir un label `team` non vide et toutes leurs images doivent provenir de `registry.hf.internal/` sans tag `:latest`.

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: check-team
spec:
  validationFailureAction: Enforce
  rules:
    - name: check-team
      match:
        resources:
          kinds: ["Deployment"]
      validate:
        message: "label team requis"
        pattern:
          metadata:
            labels:
              team: "?*"
```

**D2.2 (5 pts)** Rédigez une `PolicyException` `policies.kyverno.io/v1` qui exempte le Deployment `legacy-batch` du namespace `default` de la politique `require-team-label`, à condition qu'il porte l'annotation `security.company.com/ticket-id`. Quelles valeurs Helm faut-il pour activer les exceptions et pourquoi limiter leur namespace ?

## Partie E : Cas d'incident (20 points)

**Contexte** : lundi 08:15, le job de drift de production signale `2`. Le plan montre qu'un security group de base de données accepte désormais `0.0.0.0/0` sur le port 5432, alors que le code IaC n'a pas changé. Les journaux cloud montrent un appel console effectué dimanche à 23:40 avec un rôle humain `platform-admin`, dont les identifiants étaient stockés dans le gestionnaire de secrets d'une équipe. Par ailleurs, un artifact de plan du vendredi, contenant une valeur de mot de passe en clair, a été téléchargé depuis le stockage CI par un compte de service qui n'est pas celui du pipeline habituel. La production de trading tourne ; le risk owner demande un point de situation à 09:00.

**E1 (5 pts)** Qualifiez l'incident : quels sont les deux problèmes distincts, quels actifs sont concernés et quelles hypothèses de compromission devez-vous vérifier en priorité ?

**E2 (5 pts)** Quelles actions de confinement et de remédiation immédiates proposez-vous, dans quel ordre, en tenant compte de la continuité de l'activité de trading et de la traçabilité ?

**E3 (5 pts)** Comment corrigez-vous la dérive et rétablissez-vous la confiance dans l'état et les secrets ? Quelles vérifications faites-vous avant de déclarer l'incident clos ?

**E4 (5 pts)** Proposez trois améliorations durables (identités, pipeline/artifacts, politiques/détection) et les preuves d'audit à conserver pour le post-mortem et les auditeurs.
<!-- DETAIL:FIN -->
