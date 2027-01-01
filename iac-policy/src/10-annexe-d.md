# Annexe D : Aide-mémoire des commandes

<!-- ESSENTIEL:DEBUT -->
## En bref

Commandes utiles pour les TP et le projet. Remplacez les espaces réservés (`<...>`) par vos valeurs ; vérifiez les options dans `--help` et la documentation de votre version. Les commandes qui détruisent des ressources ou modifient un cluster sont signalées. **Chiffrement OpenTofu** : la configuration `terraform { encryption { ... } }` et la variable `TF_VAR_state_passphrase` sont démontrées dans les modules 3, 4 et leur TP. Ne jamais commiter la phrase ou la clé. En cas de perte de clé, l'état chiffré est irrécupérable : testez la restauration de la clé avant toute migration.

## Parcours du chapitre

- D.1 OpenTofu / Terraform
- D.2 OPA, Rego et Conftest
- D.3 Gatekeeper
- D.4 Kyverno 1.20+
- D.5 Kubernetes, Git et audit
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Commandes utiles pour les TP et le projet. Remplacez les espaces réservés (`<...>`) par vos valeurs ; vérifiez les options dans `--help` et la documentation de votre version. Les commandes qui détruisent des ressources ou modifient un cluster sont signalées.

## D.1 OpenTofu / Terraform

```bash
# Versions et format
tofu version
tofu fmt -recursive
tofu fmt -check -recursive

# Initialisation et validation
tofu init
tofu init -upgrade
tofu init -lockfile=readonly
tofu validate

# Plan et application
tofu plan -out=tfplan
tofu show tfplan
tofu show -json tfplan > plan.json
tofu apply tfplan
tofu apply -auto-approve
tofu destroy                 # détruit les ressources de l'état courant

# État et inspection
tofu state list
tofu state show <adresse>
tofu state mv <ancienne> <nouvelle>
tofu state rm <adresse>
tofu providers
tofu providers lock -platform=linux_amd64 -platform=darwin_arm64
tofu output -json

# Dérive et rafraîchissement
tofu plan -detailed-exitcode  # 0 = aucun changement, 2 = changements, 1 = erreur
tofu apply -refresh-only

# Tests et import
tofu test -verbose
tofu import <adresse> <id>
```

**Chiffrement OpenTofu** : la configuration `terraform { encryption { ... } }` et la variable `TF_VAR_state_passphrase` sont démontrées dans les modules 3, 4 et leur TP. Ne jamais commiter la phrase ou la clé. En cas de perte de clé, l'état chiffré est irrécupérable : testez la restauration de la clé avant toute migration.

**Backend distant** : le bloc `backend "s3"` se configure dans un `.tf` ou via `-backend-config=...`. `encrypt = true` chiffre côté serveur ; `dynamodb_table` fournit le verrouillage (ou `use_lockfile` selon la version). Après un changement de backend : `tofu init -migrate-state` (déplacement) ou `tofu init -reconfigure` (reconfiguration volontaire).

## D.2 OPA, Rego et Conftest

```bash
# Format, vérification statique, tests
opa fmt -w policy/
opa fmt --fail policy/
opa check --strict policy/
opa test -v policy/
opa test -v -c policy/         # couverture si supportée par la version

# Évaluation et inspection
opa eval --format pretty --data policy/policy.rego \
  --input fixtures/plan.json 'data.main.deny'
opa eval --format pretty --data policy/policy.rego \
  --input fixtures/plan.json 'data.main.allow'
opa eval --format pretty --data policy/policy.rego --input plan.json \
  'data.main.deny'
opa eval --format json --data policy/ --input manifest.yaml \
  'data.main.deny'
opa inspect policy/policy.rego

# Conftest
conftest test --policy policy fixtures/plan.json
conftest test --policy policy fixtures/manifest.yaml
conftest test --policy policy --namespace main fixtures/manifest.yaml
conftest verify --policy policy
conftest parse --parser hcl2 infra/main.tf
```

- Pour HCL, Conftest doit parser avec `--parser hcl2` ; un plan JSON Terraform se lit directement en JSON. La structure de `input` diffère : testez vos chemins sur une fixture réelle.
- `opa test` attend les fichiers `*_test.rego` et le paquet `<paquet>_test` (ex. `package main_test`).
- En CI, un code de sortie non nul signifie échec. Pour un test de fixture invalide attendu, encapsulez la commande et vérifiez explicitement le code de sortie.

## D.3 Gatekeeper

```bash
# Installation (adapter la version)
helm repo add gatekeeper https://open-policy-agent.github.io/gatekeeper/charts
helm repo update
helm search repo gatekeeper/gatekeeper --versions
helm install gatekeeper gatekeeper/gatekeeper \
  -n gatekeeper-system --create-namespace \
  --version <VERSION_VERIFIEE> --wait

# Statut et webhooks
kubectl -n gatekeeper-system get pods
kubectl get crd | grep gatekeeper.sh
kubectl get validatingwebhookconfigurations
kubectl -n gatekeeper-system logs deploy/gatekeeper-audit

# Templates, contraintes et audit
kubectl apply -f policies/templates.yaml
kubectl apply -f policies/constraints.yaml
kubectl get constrainttemplates
kubectl get k8srequiredlabels k8sallowedrepos
kubectl get k8srequiredlabels require-deployment-labels -o yaml
kubectl get k8sallowedrepos require-allowed-repos \
  -o jsonpath='{.status.totalViolations}{"\n"}'
kubectl get k8sallowedrepos require-allowed-repos \
  -o jsonpath='{.status.violations}{"\n"}'

# Test serveur sans création
kubectl apply --dry-run=server -f manifest.yaml

# Gator (selon version) : vérifier les options disponibles
gator --help
gator test --filename=manifest.yaml
gator verify --help

# Nettoyage
kubectl delete -f policies/constraints.yaml
kubectl delete -f policies/templates.yaml
helm uninstall gatekeeper -n gatekeeper-system
kubectl delete namespace gatekeeper-system
```

**Rappels** : Gatekeeper v3.24+ pour `targets[].code[].engine: Rego` avec `source.version: v1`. L'audit est périodique et en lecture seule. `status.violations` est tronqué par la limite de violations (20 par défaut) ; `status.totalViolations` donne le total. `enforcementAction: dryrun` observe, `warn` avertit, `deny` refuse.

## D.4 Kyverno 1.20+

```bash
# Installation (adapter la version du chart)
helm repo add kyverno https://kyverno.github.io/kyverno/
helm repo update
helm search repo kyverno/kyverno --versions
helm install kyverno kyverno/kyverno -n kyverno --create-namespace \
  --version <VERSION_CHART> \
  --set features.policyExceptions.enabled=true \
  --set features.policyExceptions.namespace=policy-exceptions \
  --wait

# Vérifier les CRD et les politiques
kubectl get crd | grep -E 'policies\.kyverno\.io|kyverno\.io'
kubectl get validatingpolicies,mutatingpolicies,generatingpolicies,imagevalidatingpolicies -A
kubectl get policyexceptions -A
kubectl get policyreports -A
kubectl get clusterpolicyreports 2>/dev/null || true
kubectl get validatingwebhookconfigurations | grep kyverno
kubectl -n kyverno get pods

# Appliquer et tester
kubectl apply -f policies/
kubectl apply -f manifests/
kubectl apply --dry-run=server -f manifest.yaml
kubectl explain validatingpolicy.spec
kubectl describe validatingpolicy <nom>

# CLI Kyverno
kyverno apply policies/ --resource manifests/
kyverno apply policies/ --resource manifests/ --exception exception.yaml
kyverno test tests/
```

**Rappels** : en 1.20, les types legacy `ClusterPolicy`/`Policy` ne s'exécutent plus. Les exceptions CEL sont `policies.kyverno.io/v1` et nécessitent l'activation Helm et un namespace dédié. Les résultats d'exception apparaissent comme `skip` dans les rapports.

## D.5 Kubernetes, Git et audit

```bash
# Contexte et inspection
kubectl config current-context
kubectl get ns
kubectl get all -n <namespace>
kubectl describe <ressource> <nom> -n <namespace>
kubectl logs deploy/<nom> -n <namespace>
kubectl auth can-i <verbe> <ressource> -n <namespace>

# kind (nettoyage destructif du cluster de lab)
kind get clusters
kind delete cluster --name <nom>

# Git
git status
git diff
git diff --check
git log --oneline -10
git show --stat HEAD
git rev-parse --short HEAD

# Intégrité et préparation des preuves
sha256sum artifacts/tfplan
(cd artifacts && sha256sum -c SHA256SUMS)
jq '.' plan.json
jq '.resource_changes[] | {address, type, actions: .change.actions}' plan.json
```

**Bonnes pratiques** : ne publiez jamais un plan JSON ou un état sans vérifier qu'il ne contient pas de secrets ; en cas de doute, chiffrez l'artifact et limitez l'accès au stockage. Les commandes de suppression (`destroy`, `delete cluster`, `helm uninstall`, `state rm`) sont destructives : vérifiez le contexte avant exécution.
<!-- DETAIL:FIN -->
