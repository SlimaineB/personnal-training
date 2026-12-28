# Module 6 — OPA Gatekeeper pour Kubernetes

> **Objectifs**
>
> - Comprendre le modèle Gatekeeper : webhook d'admission, `ConstraintTemplate`, `Constraint`, audit et statut.
> - Écrire des templates Rego v1 modernes (Gatekeeper ≥ 3.19) et les instancier avec des paramètres et un périmètre.
> - Choisir `deny`, `warn` ou `dryrun`, lire les violations d'audit et gérer les exemptions sans créer de trou durable.
> - Connaître les limites de Gatekeeper et le comparer à Kyverno.
> - Réaliser le TP 5 : cluster kind, politiques de labels et d'images, refus, audit de l'existant, exemption et nettoyage.

**Durée** : 4 h · **Prérequis** : modules 4 et 5 (OPA/Rego, Kubernetes de base), `kubectl`, `kind`, `helm` · **TP associé** : TP 5.

## 6.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> Vous devez savoir créer un Deployment et un Namespace, lire un événement Kubernetes et écrire une règle Rego avec `violation contains`. Le TP utilise Gatekeeper v3.24 ou plus récent et un cluster kind jetable ; vérifiez `kubectl version` et `helm version`. Les politiques de ce module ne remplacent pas celles du plan Terraform : elles contrôlent les objets admis dans l'API Kubernetes.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| **Gatekeeper** | Contrôleur Kubernetes qui évalue des politiques OPA lors de l'admission et en audit | Le confondre avec OPA seul : Gatekeeper ajoute les CRD, le webhook, l'audit et le reporting |
| **Admission webhook** | Appel synchrone de l'API server à Gatekeeper avant persistance d'un objet | Croire qu'il voit les objets déjà présents ou les modifications faites hors API |
| **ConstraintTemplate** | CRD qui définit un type de contrainte, son schéma de paramètres et le code Rego | Modifier le template sans mettre à jour les contraintes ou sans tester le schéma |
| **Constraint** | Instance paramétrée d'un template, avec périmètre `match` et `enforcementAction` | Oublier que le template seul n'applique rien : sans contrainte, aucune évaluation |
| **`match`** | Sélection des objets par `kinds`, `namespaces`, `excludedNamespaces`, labels, opérations | Utiliser un wildcard d'exclusion trop large ou oublier les ressources cluster-scoped |
| **Rego v1 dans Gatekeeper** | Code placé sous `targets[].code[]` avec `engine: Rego` et `source.version: "v1"` | Écrire `if`/`contains` dans le champ legacy `rego` : erreur de syntaxe, le champ legacy attend Rego v0 |
| **`violation`** | Règle partielle qui produit `{"msg": ..., "details": ...}` ; chaque violation est remontée | Dupliquer des messages identiques : Rego déduplique et l'audit peut en afficher moins |
| **`enforcementAction`** | Action d'admission : `deny` (défaut), `warn`, `dryrun`, `scoped` | Croire que `dryrun` empêche l'audit : il enregistre les violations mais laisse passer |
| **Audit** | Boucle périodique qui évalue les objets existants et remplit `status.violations` | Attendre un audit instantané : l'intervalle par défaut est de 60 s |
| **Statut de contrainte** | `status.violations`, `status.totalViolations`, `status.auditTimestamp`, `status.byPod` | Interpréter une liste tronquée (20 violations par défaut) comme le total réel |
| **Exemption** | Dérogation par `excludedNamespaces`, par namespace labellisé ou par configuration globale | Laisser les tenants poser le label d'ignorance ou multiplier les exceptions sans date |
| **`failurePolicy`** | Comportement du webhook si Gatekeeper est indisponible : `Ignore` ou `Fail` | Laisser `Ignore` sur un contrôle critique sans alerte de disponibilité |
| **`gator`** | CLI de Gatekeeper pour tester templates, contraintes et ressources hors cluster | Oublier de tester avant de déployer ; vérifiez les sous-commandes de votre version |

**Analogie** : Gatekeeper est le contrôle d'accès d'une salle de marché. `ConstraintTemplate` est le règlement type (« tout véhicule doit avoir une immatriculation »), `Constraint` est l'application de ce règlement à une porte donnée avec ses paramètres (« immatriculation = owner et cost-center, sauf ces salles »), le webhook est l'agent à la porte qui refuse l'entrée, et l'audit est la ronde qui vérifie les personnes déjà présentes. Le règlement seul ne contrôle rien tant que personne ne l'applique ; et si l'agent est absent, la `failurePolicy` décide si la porte reste ouverte ou fermée.

**Enjeu hedge fund** : les clusters Kubernetes hébergent des services de recherche, des moteurs de risque et parfois des composants de trading. Les politiques d'admission empêchent qu'un manifeste oublié contourne les standards : labels d'équipe et de coût absents, image non épinglée ou tirée d'un registre public, conteneur privilégié. L'audit fournit une preuve continue sur les ressources déjà déployées, utile pour les contrôles internes et les exigences DORA/NIS2. Mais un webhook qui bloque tout le cluster en cas de panne est un risque de disponibilité : la conception doit équilibrer sécurité, résilience et procédure d'urgence.

## 6.1 Architecture et cycle de vie d'une politique

```text
kubectl apply / API server
        │  AdmissionReview (objet proposé)
        ▼
[Gatekeeper webhook] ──► évalue les Constraint applicables
        │                        │
        │ autorisé               │ violation
        ▼                        ▼
  persistance            deny → refus  /  warn → avertissement
        │                        │
        │                        ▼
        │                 status de la Constraint
        │
[Gatekeeper audit] ── périodique, évalue les objets existants
        │
        └──► status.violations, totalViolations, auditTimestamp
```

**Lecture pas à pas** : à chaque création ou mise à jour, l'API server envoie une `AdmissionReview` au webhook de Gatekeeper (si les règles de matching du webhook l'invoquent). Gatekeeper charge les `Constraint` dont le `match` correspond à l'objet, évalue le Rego du `ConstraintTemplate` avec `input.review.object`, `input.review.kind`, `input.parameters` et éventuellement `input.namespace`. Une violation avec `enforcementAction: deny` fait échouer la requête ; `warn` l'autorise en renvoyant un avertissement ; `dryrun` l'autorise et l'enregistre pour l'audit. En parallèle, le contrôleur d'audit parcourt périodiquement les ressources du cluster et remplit le statut des contraintes. L'audit ne bloque personne : il révèle l'écart.

### 6.1.1 Écrire un ConstraintTemplate en Rego v1

Depuis Gatekeeper 3.19, Rego v1 est disponible de façon optionnelle via `code[].source.version: "v1"`. Le champ legacy `rego:` reste en Rego v0 ; ne mélangez pas les deux syntaxes.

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
      validation:
        openAPIV3Schema:
          type: object
          properties:
            labels:
              type: array
              items:
                type: string
  targets:
    - target: admission.k8s.gatekeeper.sh
      code:
        - engine: Rego
          source:
            version: "v1"
            rego: |
              package k8srequiredlabels

              violation contains {"msg": msg} if {
                some label in input.parameters.labels
                not input.review.object.metadata.labels[label]
                msg := sprintf("Le label %v est obligatoire", [label])
              }
```

**Lecture pas à pas** : `spec.crd.spec.names.kind` fixe le futur kind de contrainte (`K8sRequiredLabels`, en CamelCase). Le schéma OpenAPI structure `spec.parameters` et permet à l'API server de rejeter une contrainte mal formée ; `labels` est un tableau de chaînes. `targets[].target` vaut `admission.k8s.gatekeeper.sh` ; `code` sélectionne le moteur `Rego` et la source en version `v1`, sans `import rego.v1` (inutile dans ce bloc selon la documentation Gatekeeper). La règle `violation contains {"msg": msg} if` produit un objet par label manquant. `not input.review.object.metadata.labels[label]` est vrai si le label est absent ou indéfini ; pour exiger une valeur non vide, ajoutez une validation de chaîne comme dans le module 5.

### 6.1.2 Instancier une contrainte

```yaml
apiVersion: constraints.gatekeeper.sh/v1beta1
kind: K8sRequiredLabels
metadata:
  name: require-deployment-labels
spec:
  enforcementAction: deny
  match:
    kinds:
      - apiGroups: ["apps"]
        kinds: ["Deployment"]
    excludedNamespaces: ["kube-system", "gatekeeper-system", "dev-sandbox"]
  parameters:
    labels: ["owner", "cost-center"]
```

**Lecture pas à pas** : le kind de la contrainte est celui déclaré par le template ; le nom doit être un nom DNS valide. `enforcementAction: deny` refuse les objets non conformes. `match.kinds` cible les Deployments du groupe `apps` ; `excludedNamespaces` exempte explicitement les namespaces système et un namespace de test. `parameters.labels` alimente `input.parameters.labels` dans Rego. La contrainte ne couvre que les objets en création ou mise à jour interceptés par le webhook ; les Deployments déjà présents ne sont pas supprimés, mais l'audit les signalera.

### 6.1.3 Un second template : registres d'images autorisés

```yaml
apiVersion: templates.gatekeeper.sh/v1
kind: ConstraintTemplate
metadata:
  name: k8sallowedrepos
spec:
  crd:
    spec:
      names:
        kind: K8sAllowedRepos
      validation:
        openAPIV3Schema:
          type: object
          properties:
            repos:
              type: array
              items:
                type: string
  targets:
    - target: admission.k8s.gatekeeper.sh
      code:
        - engine: Rego
          source:
            version: "v1"
            rego: |
              package k8sallowedrepos

              violation contains {"msg": msg} if {
                some container in input.review.object.spec.template.spec.containers
                image := container.image
                is_string(image)
                not allowed_image(image)
                msg := sprintf("Image non autorisée : %v", [image])
              }

              allowed_image(image) if {
                some repo in input.parameters.repos
                startswith(image, repo)
                not endswith(image, ":latest")
              }
```

**Lecture pas à pas** : le template parcourt les conteneurs du pod template d'un Deployment ; `is_string(image)` évite une règle indéfinie si l'image manque. `allowed_image` vérifie qu'au moins un préfixe autorisé correspond et que l'image n'utilise pas `:latest` ; une image sans tag échappe à cette règle mais peut être refusée par une autre condition si vous l'exigez explicitement (`contains(image, ":")` ou regex de digest). La contrainte associée utilise `parameters.repos: ["registry.hf.internal/", "ghcr.io/acme-hedge/"]`, le même `excludedNamespaces` et `enforcementAction: deny`. Notez que les images des `initContainers` et `ephemeralContainers` ne sont pas couvertes ici : ajoutez-les explicitement pour une politique de production.

## 6.2 Audit, enforcement et exploitation

### 6.2.1 Lire les résultats d'audit

```bash
kubectl get k8srequiredlabels require-deployment-labels -o yaml
kubectl get k8sallowedrepos require-allowed-repos -o jsonpath='{.status.totalViolations}'; echo
kubectl get k8sallowedrepos require-allowed-repos -o jsonpath='{.status.auditTimestamp}'; echo
```

**Lecture pas à pas** : `status.violations` contient les violations de la dernière passe d'audit (`enforcementAction`, `kind`, `name`, `namespace`, `message`). La liste est bornée par `--constraint-violations-limit` (20 par défaut) ; `status.totalViolations` donne le total de la passe. `status.auditTimestamp` indique la dernière exécution, même sans violation. L'intervalle d'audit est `--audit-interval`, 60 secondes par défaut, réglable à l'installation ; un audit plus fréquent coûte du CPU et des appels API. `status.byPod` montre l'état de chaque pod Gatekeeper ; un pod en erreur ou une contrainte non `enforced` doit alerter.

L'audit est une photo périodique, pas une garantie temps réel : une ressource peut être créée sans webhook (par exemple si le webhook est en `Ignore` ou si le namespace est exempté) et n'apparaître qu'à la passe suivante, voire jamais si l'audit est désactivé. Pour les preuves, exportez périodiquement les statuts vers un stockage immuable ou un SIEM, et surveillez les métriques de Gatekeeper (violations, latence du webhook, erreurs d'audit).

### 6.2.2 Déployer sans casser : `dryrun`, `warn`, puis `deny`

Une politique qui passe directement en `deny` en production peut bloquer les déploiements légitimes et pousser les équipes à demander des exemptions larges. Déployez en trois temps :

1. **`dryrun`** : la contrainte existe, l'audit remplit le statut, mais l'admission n'est pas bloquée. Analysez les violations, corrigez les manifestes et les templates, ajustez les paramètres.
2. **`warn`** : l'admission renvoie un avertissement visible dans `kubectl` et les outils CI, sans bloquer. C'est la phase de communication.
3. **`deny`** : le refus devient bloquant pour les objets concernés. Gardez une procédure d'urgence documentée et testée pour les incidents.

`enforcementAction: scoped` permet de choisir des actions différentes par point d'application (admission, audit, gator, VAP) dans les versions récentes ; vérifiez la documentation de votre version avant de l'utiliser. Les contraintes de type `warn` ne doivent pas être comptées comme des contrôles bloquants dans un rapport de conformité.

### 6.2.3 Exemptions et limites

- **`match.excludedNamespaces`** : exempte des namespaces nommés pour une contrainte. Utilisez des noms explicites plutôt que des wildcards larges ; toute exception doit avoir un propriétaire et une date de revue.
- **Label `admission.gatekeeper.sh/ignore`** : un namespace portant ce label peut être ignoré par le webhook, selon la configuration `--exempt-namespace` de votre installation. Limitez fortement qui peut poser ce label (RBAC sur les namespaces) et auditez les changements ; un tenant qui peut s'auto-exempter contourne toute la politique.
- **Config globale** : Gatekeeper permet des exemptions globales via une ressource `Config` (`config.gatekeeper.sh`) pour des namespaces ou processus ; réservez-la aux namespaces système et revoyez-la à chaque montée de version. Vérifiez le schéma exact dans la documentation de votre version.
- **`failurePolicy`** : si Gatekeeper est indisponible, un webhook en `Fail` bloque les créations/mises à jour concernées, ce qui protège le contrôle mais peut bloquer la production ; en `Ignore`, les requêtes passent sans contrôle. Choisissez par criticité, surveillez la disponibilité, prévoyez plusieurs réplicas et des PodDisruptionBudget.
- **Pas de mutation** : Gatekeeper valide et audite ; il ne modifie pas les objets pour ajouter un label ou une image. Pour muter, utilisez Kyverno (module 7) ou un autre contrôleur.
- **Pas de couverture hors API** : les ressources créées directement dans etcd, les static pods ou les objets cloud ne sont pas contrôlés. Complétez avec l'IaC, les politiques cloud et les contrôles d'accès.

> **En production / hedge fund**
> Séparez les politiques de sécurité critiques (exposition, privilèges, images) des politiques de convention (labels, annotations). Testez chaque changement de template avec `gator` et dans un cluster de test avant la production ; versionnez les templates et contraintes dans Git, avec revue par l'équipe sécurité. Surveillez le webhook : latence, taux d'erreur, pods disponibles, et `failurePolicy`. Un cluster dont le webhook d'admission est en panne peut devenir indisponible ou, pire, ouvert selon le réglage.

## 6.3 TP 5 — Gatekeeper : labels, images, audit et exemption

**Objectif** : installer Gatekeeper dans un cluster kind, appliquer deux politiques, vérifier le refus d'admission, auditer un Deployment préexistant non conforme, tester une exemption et nettoyer.

**Prérequis** : `kind`, `kubectl`, `helm` ; Docker ou podman fonctionnel ; accès à Internet pour les images. Adaptez la version du chart à celle que vous avez vérifiée avec `helm search repo gatekeeper/gatekeeper --versions`. Gatekeeper ≥ 3.19 est requis pour `source.version: "v1"` ; le TP utilise v3.24+.

### Étape 1 — Cluster et installation

```bash
kind create cluster --name tp5
helm repo add gatekeeper https://open-policy-agent.github.io/gatekeeper/charts
helm repo update
helm search repo gatekeeper/gatekeeper --versions | head -5
helm install gatekeeper gatekeeper/gatekeeper \
  -n gatekeeper-system --create-namespace \
  --version <VERSION_VERIFIEE> --wait
kubectl -n gatekeeper-system get pods
```

**Lecture pas à pas** : `helm search` affiche les versions disponibles ; remplacez `<VERSION_VERIFIEE>` par une version compatible Gatekeeper ≥ 3.19 (par exemple une 3.24.x si elle est proposée). `--wait` attend que les déploiements soient prêts. Vérifiez que les CRD sont présents (`kubectl get crd | grep gatekeeper.sh`) et que le webhook pointe vers le service (`kubectl get validatingwebhookconfiguration`).

Créez le namespace de test et un Deployment **non conforme** avant d'activer les contraintes, pour tester l'audit de l'existant :

```bash
kubectl create namespace dev-sandbox
kubectl create deployment legacy-bad --image=docker.io/nginx:latest
kubectl -n default get deployment legacy-bad -o jsonpath='{.metadata.labels}'; echo
```

### Étape 2 — Appliquer templates et contraintes

Créez `policies/templates.yaml` avec les deux `ConstraintTemplate` de 6.1.1 et 6.1.3, et `policies/constraints.yaml` avec les deux contraintes :

```yaml
apiVersion: constraints.gatekeeper.sh/v1beta1
kind: K8sRequiredLabels
metadata:
  name: require-deployment-labels
spec:
  enforcementAction: deny
  match:
    kinds:
      - apiGroups: ["apps"]
        kinds: ["Deployment"]
    excludedNamespaces: ["kube-system", "gatekeeper-system", "dev-sandbox"]
  parameters:
    labels: ["owner", "cost-center"]
---
apiVersion: constraints.gatekeeper.sh/v1beta1
kind: K8sAllowedRepos
metadata:
  name: require-allowed-repos
spec:
  enforcementAction: deny
  match:
    kinds:
      - apiGroups: ["apps"]
        kinds: ["Deployment"]
    excludedNamespaces: ["kube-system", "gatekeeper-system", "dev-sandbox"]
  parameters:
    repos: ["registry.hf.internal/", "ghcr.io/acme-hedge/"]
```

```bash
kubectl apply -f policies/templates.yaml
kubectl get constrainttemplates
kubectl apply -f policies/constraints.yaml
kubectl get k8srequiredlabels k8sallowedrepos
```

**Lecture pas à pas** : appliquez d'abord les templates : leurs CRD doivent être établies avant de créer les contraintes. Si `kubectl get constrainttemplates` montre un template en erreur, lisez `status` ou les événements : erreur de schéma, de syntaxe Rego ou de version de moteur. Les contraintes ne s'appliquent pas aux ressources déjà créées, mais l'audit va les évaluer.

### Étape 3 — Audit de l'existant

Attendez au moins une passe d'audit (environ 60 secondes, parfois plus au démarrage), puis :

```bash
sleep 75
kubectl get k8srequiredlabels require-deployment-labels -o yaml
kubectl get k8sallowedrepos require-allowed-repos -o jsonpath='{.status.totalViolations}{"\n"}'
kubectl get k8sallowedrepos require-allowed-repos -o jsonpath='{.status.violations}{"\n"}'
```

**Résultat attendu** : `legacy-bad` apparaît dans les violations des deux contraintes (labels manquants et image `docker.io/nginx:latest`). Si `status.violations` est vide, vérifiez le namespace du Deployment (`default`), l'intervalle d'audit, les logs de Gatekeeper (`kubectl -n gatekeeper-system logs deploy/gatekeeper-audit`) et que les contraintes sont bien installées.

### Étape 4 — Admission, refus, exemption

```bash
# 1) Nouveau Deployment sans labels, image autorisée : doit être refusé (labels)
kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: bad-labels
  namespace: default
spec:
  replicas: 1
  selector:
    matchLabels: {app: bad-labels}
  template:
    metadata:
      labels: {app: bad-labels}
    spec:
      containers:
        - name: app
          image: registry.hf.internal/risk-api:1.4.2
EOF

# 2) Labels présents mais image non autorisée : doit être refusé (repos)
kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: bad-image
  namespace: default
  labels:
    owner: trading-platform
    cost-center: cc-42
spec:
  replicas: 1
  selector:
    matchLabels: {app: bad-image}
  template:
    metadata:
      labels: {app: bad-image}
    spec:
      containers:
        - name: app
          image: docker.io/nginx:latest
EOF

# 3) Deployment conforme : doit être accepté
kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: good-app
  namespace: default
  labels:
    owner: trading-platform
    cost-center: cc-42
spec:
  replicas: 1
  selector:
    matchLabels: {app: good-app}
  template:
    metadata:
      labels: {app: good-app}
    spec:
      containers:
        - name: app
          image: registry.hf.internal/risk-api:1.4.2
EOF

# 4) Même mauvais Deployment dans le namespace exempté : doit être accepté
kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: exempt-bad
  namespace: dev-sandbox
spec:
  replicas: 1
  selector:
    matchLabels: {app: exempt-bad}
  template:
    metadata:
      labels: {app: exempt-bad}
    spec:
      containers:
        - name: app
          image: docker.io/nginx:latest
EOF
```

**Résultat attendu** : les deux premiers `kubectl apply` échouent avec un message d'admission Gatekeeper mentionnant le label manquant ou l'image non autorisée ; le troisième réussit ; le quatrième réussit dans `dev-sandbox` parce que le namespace est listé dans `excludedNamespaces`. Vérifiez que `legacy-bad` n'a pas été supprimé par l'audit : l'audit est en lecture seule. Testez aussi le cas `enforcementAction: warn` en modifiant une contrainte (patch ou ré-apply) : l'objet est créé mais un avertissement apparaît.

### Étape 5 — Tests négatifs de politique et nettoyage

Modifiez temporairement `policies/templates.yaml` pour retirer la condition de registre ou rendre `allowed_image` toujours vrai, réappliquez le template et vérifiez que l'image non autorisée passe : cela montre qu'un template peut être affaibli par erreur. Remettez la version correcte et vérifiez que le refus revient. Conservez les manifestes dans Git et exécutez `kubectl apply --dry-run=server` en CI contre un cluster de test pour détecter les régressions.

```bash
kubectl delete -f policies/constraints.yaml
kubectl delete -f policies/templates.yaml
kubectl delete namespace dev-sandbox
helm uninstall gatekeeper -n gatekeeper-system
kubectl delete namespace gatekeeper-system
kind delete cluster --name tp5
```

**Checklist de réussite**

- [ ] Les templates utilisent `code[].source.version: "v1"` (ou la syntaxe legacy assumée et testée).
- [ ] Les contraintes refusent un Deployment sans labels et un Deployment avec une image non autorisée.
- [ ] Un Deployment conforme est accepté.
- [ ] `legacy-bad` apparaît dans `status.violations` et `status.totalViolations`.
- [ ] Le namespace `dev-sandbox` est exempté et le test le prouve.
- [ ] Les limites sont documentées : audit périodique, pas de mutation, `failurePolicy`, exemptions à contrôler.

## 6.4 Quiz

1. Quelle est la différence entre un `ConstraintTemplate` et une `Constraint` ? Que se passe-t-il si l'on crée une contrainte sans template ?
2. Pourquoi le champ legacy `rego:` ne comprend-il pas `violation contains ... if` ? Comment activer Rego v1 dans un template ?
3. Un auditeur demande la liste complète des violations. Pourquoi `status.violations` peut-il être incomplet et quels champs utiliser ?
4. Quels sont les risques de `failurePolicy: Ignore` et de `enforcementAction: warn` pour un contrôle de sécurité ?
5. Comment un tenant pourrait-il contourner toutes les politiques Gatekeeper via un namespace, et comment réduisez-vous ce risque ?

<details><summary>Réponses</summary>

1. Le `ConstraintTemplate` définit le type de contrainte, le schéma de paramètres et le code Rego ; il crée un CRD. La `Constraint` est une instance de ce type, avec un nom, un périmètre `match` et des paramètres ; c'est elle qui déclenche l'évaluation pour les objets correspondants. Sans template installé, le kind de contrainte n'existe pas et l'API server rejette la création ; un template seul, sans contrainte, n'applique rien.
2. Parce que le champ `rego:` historique charge du Rego v0, où la syntaxe est `violation[{"msg": msg}] { ... }` sans `if` ni `contains`. Pour utiliser Rego v1, placez le code sous `targets[].code[]` avec `engine: Rego` et `source.version: "v1"` (Gatekeeper 3.19+), puis utilisez `violation contains {"msg": msg} if { ... }` sans `import rego.v1`.
3. Parce que la liste `status.violations` est tronquée par `--constraint-violations-limit` (20 par défaut) et ne représente que la dernière passe d'audit. Utilisez `status.totalViolations` pour le total de la passe, `status.auditTimestamp` pour la fraîcheur, et exportez les statuts périodiquement vers un stockage d'audit ; pour une vision temps réel, combinez avec les décisions d'admission et les métriques. Ne prenez pas une liste tronquée pour un inventaire exhaustif.
4. `failurePolicy: Ignore` laisse passer les requêtes si Gatekeeper est indisponible : un incident sur le contrôleur peut ouvrir temporairement l'admission. `enforcementAction: warn` autorise les objets non conformes en émettant seulement un avertissement : les violations ne sont pas bloquées et peuvent s'accumuler. Pour un contrôle critique, utilisez `deny` avec un webhook résilient (plusieurs réplicas, PDB, surveillance) et une procédure d'urgence ; pour le rollout, utilisez `dryrun`/`warn` de façon temporaire et suivie.
5. En posant le label `admission.gatekeeper.sh/ignore` sur son namespace, si celui-ci est autorisé par la configuration (`--exempt-namespace`) et si le tenant a les droits de modifier le namespace ; ou en obtenant une entrée dans `excludedNamespaces` ou dans la `Config` globale. Réduisez le risque par RBAC strict sur les namespaces et les contraintes, revue des exemptions, audit des changements de labels, absence de wildcard, et surveillance des contraintes désactivées ou des namespaces ignorés.

</details>
