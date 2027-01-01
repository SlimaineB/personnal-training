# Module 7 : Kyverno : politiques Kubernetes natives

> **Objectifs**
>
> - Comprendre le modèle Kyverno et le tournant CEL : `ValidatingPolicy`, `MutatingPolicy`, `GeneratingPolicy`, `ImageValidatingPolicy`.
> - Écrire des politiques avec les types `policies.kyverno.io/v1` et savoir ce qui a changé avec la suppression de `ClusterPolicy` en 1.20.
> - Maîtriser `PolicyException`, les contrôles compensatoires, `PolicyReport`, les actions d'échec et les limites.
> - Tester avec le CLI Kyverno et intégrer les politiques dans un pipeline.
> - Réaliser le TP 6 : validation, mutation, génération, exception, rapports et comparaison avec Gatekeeper.

**Durée** : 4 h · **Prérequis** : modules 5 et 6, Kubernetes, CEL de base ou curiosité · **TP associé** : TP 6.

## 7.0 Comprendre les concepts

> **Prérequis et vocabulaire**
>
> Vous savez créer un Deployment, un Namespace et lire un `PolicyReport` ou un événement d'admission. Le module utilise Kyverno 1.20 ou plus récent : les anciens `ClusterPolicy` et `Policy` ne sont plus exécutés et le CLI les rejette. Vérifiez `kyverno version` et les CRD installées. Les exemples CEL supposent le moteur Kyverno, pas seulement Kubernetes ValidatingAdmissionPolicy.

| Terme | Définition précise | Piège ou confusion fréquente |
|---|---|---|
| **Kyverno** | Moteur de politiques Kubernetes natif, avec admission, mutation, génération, vérification d'images et rapports | Le réduire à un « clone de Gatekeeper » : il fait aussi de la mutation et de la génération |
| **`ValidatingPolicy`** | Type `policies.kyverno.io/v1` qui valide des ressources ou des payloads JSON avec CEL | Utiliser l'ancien `ClusterPolicy` en 1.20 : il n'est plus exécuté |
| **`MutatingPolicy`** | Type qui modifie les ressources (labels, securityContext, patches) | Croire que la mutation est visible dans Git : elle se produit à l'admission |
| **`GeneratingPolicy`** | Type qui crée des ressources dérivées (ConfigMap, Secret, NetworkPolicy) sur événement | Oublier `synchronize` ou la gestion de suppression des ressources générées |
| **`ImageValidatingPolicy`** | Type dédié à la vérification de signatures et d'attestations d'images | Le confondre avec une simple validation de préfixe d'image : il vérifie des signatures |
| **`validationActions`** | `Deny`, `Audit`, `Warn` : comportement à l'admission | Croire que `Audit` bloque : il enregistre sans refuser |
| **`matchConstraints`** | Sélection des ressources par règles d'admission (groupes, versions, opérations, ressources) | Oublier les ressources cluster-scoped ou les pods gérés par un contrôleur |
| **`autogen`** | Génération automatique de variantes pour les contrôleurs de pods (`Deployment`, `Job`, etc.) | Croire que la politique sur `Pod` couvre les `Deployment` sans `autogen` |
| **`PolicyException`** | Ressource `policies.kyverno.io` qui exempte des ressources d'une politique précise | La créer dans un namespace non autorisé ou sans activer la fonctionnalité : elle est ignorée |
| **Contrôle compensatoire** | Validation CEL dans une exception (`spec.validations`) que la ressource doit satisfaire pour être exemptée | Offrir une exception sans contrepartie : contournement permanent |
| **`PolicyReport`** | CRD `wgpolicyk8s.io/v1alpha2` qui résume les résultats par ressource | Le confondre avec un journal d'audit complet : il est limité à la dernière évaluation |
| **`failurePolicy`** | Comportement du webhook si Kyverno est indisponible (`Fail` ou `Ignore`) | Laisser `Ignore` sur une politique critique sans alerte |
| **CEL** | Common Expression Language : expressions `object`, `has`, `all`, `exists`, `matches` | Écrire du Rego ou du JMESPath dans une politique CEL |

**Analogie** : Kyverno est un portier qui peut à la fois contrôler une entrée (`ValidatingPolicy`), compléter un formulaire manquant (`MutatingPolicy`), créer un badge ou une fiche par défaut (`GeneratingPolicy`) et vérifier les scellés d'un colis (`ImageValidatingPolicy`). Le `PolicyReport` est le registre affiché à l'entrée, et la `PolicyException` est un laissez-passer nominatif qui, idéalement, exige une contrepartie (ticket, isolation réseau). Gatekeeper, lui, est un contrôleur OPA : il contrôle et audite, mais ne complète ni ne crée rien lui-même.

**Enjeu hedge fund** : Kyverno permet de standardiser sans imposer aux équipes de réécrire chaque manifeste : les labels d'équipe et de coût peuvent être ajoutés par mutation, les garde-fous critiques bloqués par validation, les ConfigMaps de référence générés dans chaque namespace. Mais mutation et génération créent des ressources et des comportements « invisibles » dans Git : il faut les tracer, les tester, et éviter que les équipes ne perdent la maîtrise de l'état désiré. Les exceptions doivent rester rares et contrôlées, car une exception trop facile annule la politique.

## 7.1 Architecture et types de politiques

```text
kubectl apply / GitOps / API server
        │
        ├── AdmissionReview ──► [Kyverno admission webhook]
        │        │                  │
        │        │                  ├─ MutatingPolicy   → patch l'objet
        │        │                  ├─ ValidatingPolicy → Deny / Warn / Audit
        │        │                  ├─ ImageValidatingPolicy → signature/attestation
        │        │                  └─ PolicyException → skip contrôlé
        │        │
        │        └── persistance
        │
        ├── [Background controller] ──► GeneratingPolicy, scans, PolicyReports
        └── [Reports controller]   ──► PolicyReport / ClusterPolicyReport
```

**Lecture pas à pas** : à l'admission, l'objet traverse les webhooks de mutation (Kyverno `MutatingPolicy`) puis les webhooks de validation (`ValidatingPolicy`, `ImageValidatingPolicy`). Les politiques en `Deny` refusent l'objet ; en `Warn`, elles l'admettent avec un avertissement ; en `Audit`, elles l'admettent et laissent le rapport signaler l'écart. Les politiques de génération créent des ressources en réaction à un événement, souvent via le contrôleur de fond, et les rapports sont remplis en admission et en arrière-plan. `PolicyException` est évaluée au même moment que la politique référencée pour décider si l'objet est sauté.

### 7.1.1 Le tournant CEL et la fin de `ClusterPolicy`

Kyverno 1.19 a officiellement déprécié les types historiques `ClusterPolicy` et `Policy` (`kyverno.io/v1`) et l'ancienne `PolicyException` (`kyverno.io`). **Kyverno 1.20 les a retirés du moteur** : ils ne s'exécutent plus, dans le contrôleur comme dans le CLI. Les types CEL stables sont :

| Type | Rôle | Variante namespacée |
|---|---|---|
| `ValidatingPolicy` | Valider des ressources Kubernetes ou des payloads JSON | `NamespacedValidatingPolicy` |
| `MutatingPolicy` | Muter des ressources existantes ou nouvelles | `NamespacedMutatingPolicy` |
| `GeneratingPolicy` | Générer/cloner des ressources en réaction à un événement | `NamespacedGeneratingPolicy` |
| `ImageValidatingPolicy` | Vérifier signatures et attestations d'images | `NamespacedImageValidatingPolicy` |
| `DeletingPolicy` | Supprimer des ressources selon un planning ou des critères | `NamespacedDeletingPolicy` |

**Lecture pas à pas** : pour migrer une ancienne politique, utilisez le guide de migration et le CLI (`kyverno migrate` selon votre version) pour convertir les règles, puis testez chaque type CEL séparément. Ne mélangez pas `ClusterPolicy` et types CEL dans un même déploiement en espérant une transition progressive : en 1.20, les anciennes règles sont silencieusement inertes, ce qui donne l'illusion d'une politique active alors qu'elle ne bloque plus rien. Vérifiez les CRD présentes et supprimez les anciens objets après migration.

### 7.1.2 `ValidatingPolicy` : labels et images

```yaml
apiVersion: policies.kyverno.io/v1
kind: ValidatingPolicy
metadata:
  name: require-team-label
spec:
  validationActions:
    - Deny
  matchConstraints:
    resourceRules:
      - apiGroups: ["apps"]
        apiVersions: ["v1"]
        operations: ["CREATE", "UPDATE"]
        resources: ["deployments"]
  validations:
    - expression: >-
        has(object.metadata.labels) &&
        'team' in object.metadata.labels &&
        object.metadata.labels['team'] != ''
      message: "Le Deployment doit porter un label team non vide."
```

```yaml
apiVersion: policies.kyverno.io/v1
kind: ValidatingPolicy
metadata:
  name: require-trusted-images
spec:
  validationActions:
    - Deny
  matchConstraints:
    resourceRules:
      - apiGroups: ["apps"]
        apiVersions: ["v1"]
        operations: ["CREATE", "UPDATE"]
        resources: ["deployments"]
  validations:
    - expression: >-
        object.spec.template.spec.containers.all(c,
          c.image.startsWith('registry.hf.internal/') &&
          !c.image.endsWith(':latest'))
      messageExpression: >-
        "Image non autorisée dans le Deployment " + object.metadata.name
```

**Lecture pas à pas** : `matchConstraints.resourceRules` sélectionne les Deployments créés ou mis à jour. `validations[].expression` doit être vraie pour que l'objet soit accepté ; `has()` évite l'erreur si les labels sont absents, `in` vérifie la présence de la clé et la comparaison refuse la chaîne vide. La seconde politique utilise la macro `all` pour parcourir les conteneurs ; `startsWith`/`endsWith` sont des méthodes CEL sur les chaînes. `messageExpression` produit un message dynamique, plus utile pour l'équipe que le message statique. Pensez à couvrir `initContainers`, `ephemeralContainers`, les `CronJob` et les pods nus : une politique limitée aux Deployments laisse des angles morts.

### 7.1.3 `MutatingPolicy` : compléter plutôt que bloquer

```yaml
apiVersion: policies.kyverno.io/v1
kind: MutatingPolicy
metadata:
  name: add-managed-label
spec:
  matchConstraints:
    resourceRules:
      - apiGroups: ["apps"]
        apiVersions: ["v1"]
        operations: ["CREATE"]
        resources: ["deployments"]
  mutations:
    - patchType: ApplyConfiguration
      applyConfiguration:
        expression: >-
          Object{
            metadata: Object.metadata{
              labels: Object.metadata.labels{
                managed: "kyverno"
              }
            }
          }
```

**Lecture pas à pas** : `ApplyConfiguration` fusionne un objet partiel dans la ressource ; le label `managed: "kyverno"` est ajouté à la création. `JSONPatch` est l'autre mode (RFC 6902), utile pour des chemins précis ou conditionnels. La mutation s'exécute avant la validation dans le webhook ; si une `ValidatingPolicy` exige ce label, elle le verra. Attention aux boucles et aux conflits avec GitOps : Argo CD ou Flux peut voir un écart entre Git et le cluster et tenter de le corriger ; configurez le diff ou ignorez uniquement les champs mutés de façon étroite. Évitez de muter des champs de sécurité critiques sans revue (par exemple ajouter `privileged: true` serait catastrophique).

### 7.1.4 `GeneratingPolicy` : ressources dérivées

```yaml
apiVersion: policies.kyverno.io/v1
kind: GeneratingPolicy
metadata:
  name: generate-default-config
spec:
  evaluation:
    synchronize:
      enabled: true
  matchConstraints:
    resourceRules:
      - apiGroups: [""]
        apiVersions: ["v1"]
        operations: ["CREATE"]
        resources: ["namespaces"]
  variables:
    - name: nsName
      expression: "object.metadata.name"
  generate:
    - template:
        interpolate: cel
        value: |
          apiVersion: v1
          kind: ConfigMap
          metadata:
            name: kyverno-defaults
            namespace: (( variables.nsName ))
          data:
            managed_by: kyverno
```

**Lecture pas à pas** : la politique se déclenche à la création d'un Namespace ; `variables.nsName` capture son nom ; le template YAML (beta) est rendu avec l'interpolation CEL `(( ... ))` ; `generator.Apply` est implicite ici, ou peut être appelé explicitement en mode expression. `synchronize.enabled: true` lie la ressource générée au déclencheur : si le Namespace est supprimé, le ConfigMap l'est aussi ; si le template change, la ressource est mise à jour. Sans synchronisation, la ressource générée vit sa vie. `generateExisting.enabled: true` permettrait de rattraper les Namespaces déjà présents ; utilisez-le avec prudence pour ne pas écraser des ressources existantes.

### 7.1.5 `ImageValidatingPolicy` : signatures et attestations

```yaml
apiVersion: policies.kyverno.io/v1
kind: ImageValidatingPolicy
metadata:
  name: verify-signed-images
spec:
  validationActions: [Deny]
  matchConstraints:
    resourceRules:
      - apiGroups: [""]
        apiVersions: ["v1"]
        operations: ["CREATE", "UPDATE"]
        resources: ["pods"]
  matchImageReferences:
    - glob: "registry.hf.internal/*"
  attestors:
    - name: cosign
      cosign:
        key:
          data: |
            -----BEGIN PUBLIC KEY-----
            ...
            -----END PUBLIC KEY-----
  validationConfigurations:
    mutateDigest: true
    required: true
    verifyDigest: true
  validations:
    - expression: >-
        images.containers.map(image,
          verifyImageSignatures(image, [attestors.cosign])).all(e, e > 0)
      message: "Image non signée par la clé de la plateforme."
```

**Lecture pas à pas** : `matchImageReferences` cible les images du registre interne ; `attestors` déclare la clé publique Cosign (ou une identité keyless et un journal de transparence) ; `validationConfigurations` demande la mutation des tags vers les digests, l'exigence de vérification et la vérification par digest ; `validations` appelle `verifyImageSignatures` sur toutes les images extraites. Pour les attestations (SBOM, provenance), ajoutez `attestations` et `verifyAttestationSignatures`/`extractPayload`. En production, remplacez la clé inline par une référence à un ConfigMap/Secret, épinglez le registre et testez avec une image réellement signée dans un cluster de test ; ne déployez pas ce type sans accès au registre et aux racines de confiance.

## 7.2 Exceptions, rapports et exploitation

### 7.2.1 `PolicyException` et contrôles compensatoires

```yaml
apiVersion: policies.kyverno.io/v1
kind: PolicyException
metadata:
  name: allow-legacy-batch
  namespace: policy-exceptions
spec:
  policyRefs:
    - name: require-team-label
      kind: ValidatingPolicy
  matchConditions:
    - name: match-legacy-batch
      expression: "object.metadata.name == 'legacy-batch' && object.metadata.namespace == 'default'"
  validations:
    - expression: "has(object.metadata.annotations) && 'security.company.com/ticket-id' in object.metadata.annotations"
      message: "L'exception exige une annotation de ticket."
```

**Lecture pas à pas** : l'exception vit dans le namespace autorisé (`policy-exceptions`) ; `policyRefs` désigne la politique CEL et son kind ; `matchConditions` sélectionne les ressources exemptées ; `validations` ajoute des contrôles compensatoires : si l'annotation de ticket manque, l'exception n'est pas accordée et la politique reprend son refus. Les exceptions et contrôles compensatoires sont **désactivés par défaut** dans le chart Helm : activez `features.policyExceptions.enabled=true` et fixez `features.policyExceptions.namespace` à un namespace dédié (ou `*`, à éviter). Le namespace des exceptions ne doit être modifiable que par l'équipe sécurité ; auditez chaque création et fixez une durée de vie. Une exception sans contrôle compensatoire doit être justifiée par un ticket et une date de revue.

### 7.2.2 `PolicyReport` et résultats

Les politiques CEL produisent des résultats dans des `PolicyReport` (namespacés) ou `ClusterPolicyReport` (cluster-scoped), au format `wgpolicyk8s.io/v1alpha2` :

```yaml
apiVersion: wgpolicyk8s.io/v1alpha2
kind: PolicyReport
metadata:
  namespace: default
  name: ...
results:
  - policy: require-team-label
    result: fail
    message: "Le Deployment doit porter un label team non vide."
    source: KyvernoValidatingPolicy
summary:
  pass: 1
  fail: 0
  skip: 1
  warn: 0
  error: 0
```

**Lecture pas à pas** : `result` vaut `pass`, `fail`, `warn`, `error` ou `skip` ; un `skip` peut venir d'une `PolicyException` et indique dans les propriétés l'exception appliquée. `source` identifie le type de politique ; les noms de champs peuvent varier selon la version et le type. Interrogez les rapports avec `kubectl get policyreport -A -o wide` et exportez-les vers votre SIEM ou tableau de bord. Un rapport n'est pas une preuve d'audit immuable : il est écrasé à chaque évaluation ; pour l'archivage, collectez les événements Kubernetes, les métriques et les exports périodiques.

### 7.2.3 `failurePolicy`, haute disponibilité et limites

- **Disponibilité** : Kyverno est un webhook d'admission ; si tous ses pods tombent, la `failurePolicy` décide si les objets critiques passent (`Ignore`) ou sont bloqués (`Fail`). Vérifiez la valeur effective dans les `ValidatingWebhookConfiguration`/`MutatingWebhookConfiguration` générées (`kubectl get validatingwebhookconfigurations | grep kyverno`). Pour les politiques critiques, préférez `Fail` avec une haute disponibilité, des sondes, un PodDisruptionBudget et une alerte ; pour les politiques de confort, `Ignore` peut être acceptable.
- **Timeout** : `webhookConfiguration.timeoutSeconds` (10 s par défaut, 1 à 30 s selon la documentation) borne l'attente d'admission ; un timeout peut déclencher la `failurePolicy`.
- **Mutation non visible dans Git** : documentez les mutations, limitez-les aux champs non critiques et configurez GitOps en conséquence.
- **Génération** : surveillez les ressources générées, les échecs de synchronisation et les suppressions ; une `GeneratingPolicy` peut créer des Secrets ou des ressources en boucle si elle est mal ciblée.
- **Couverture** : `matchConstraints` ne sélectionne que ce que vous déclarez ; les contrôleurs de pods nécessitent `autogen` ou des règles sur les ressources contrôleurs ; les objets créés hors admission (static pods, écritures etcd, sous-ressources) échappent au webhook.
- **Performance** : chaque requête traverse les webhooks ; limitez les politiques coûteuses, utilisez `autogen` pour générer des `ValidatingAdmissionPolicy` exécutées par l'API server quand c'est possible, et mesurez la latence.
- **Pas de politique pour le cloud** : Kyverno peut évaluer des payloads JSON (`evaluation.mode: JSON`), y compris des plans Terraform, mais vos politiques Terraform restent mieux placées dans OPA/Conftest ou dans le pipeline IaC, avec les mêmes tests.

> **En production / hedge fund**
> Activez les exceptions uniquement dans un namespace sécurité dédié, avec RBAC strict, contrôles compensatoires et revue datée. Testez chaque politique CEL avec le CLI Kyverno et un cluster de test avant de la passer en `Deny` ; commencez en `Audit` pour observer les impacts. Surveillez les webhooks (latence, erreurs, disponibilité), les rapports et les événements d'exception. Documentez la matrice politique / type / action / propriétaire : une politique sans propriétaire ni test devient une boîte noire que personne n'ose modifier.

## 7.3 TP 6 : Kyverno : valider, muter, générer, exempter et observer

**Objectif** : dans un cluster kind, déployer Kyverno 1.20+, appliquer une politique de validation, une mutation, une génération et une exception avec contrôle compensatoire, vérifier les refus et les `PolicyReport`, puis comparer avec Gatekeeper.

**Prérequis** : `kind`, `kubectl`, `helm`, accès Internet pour les images ; le CLI `kyverno` optionnel. Le TP utilise les types CEL ; n'utilisez pas d'anciens manifestes `ClusterPolicy`.

### Étape 1 : Cluster, namespaces et installation

```bash
kind create cluster --name tp6
kubectl create namespace policy-exceptions
helm repo add kyverno https://kyverno.github.io/kyverno/
helm repo update
helm search repo kyverno/kyverno --versions | head -5
# Vérifiez la version du chart associée à Kyverno 1.20+ ; exemple ci-dessous avec le chart 3.10.0
helm install kyverno kyverno/kyverno -n kyverno --create-namespace \
  --version 3.10.0 \
  --set features.policyExceptions.enabled=true \
  --set features.policyExceptions.namespace=policy-exceptions \
  --wait
kubectl -n kyverno get pods
kubectl get crd | grep policies.kyverno.io
```

**Lecture pas à pas** : `helm search` affiche les versions disponibles ; adaptez `--version` à la version que vous avez vérifiée (le chart 3.10.0 correspond à Kyverno 1.20.0 au moment de la rédaction). Les valeurs `features.policyExceptions.*` activent les exceptions et limitent leur création au namespace `policy-exceptions`. Vérifiez que les CRD `validatingpolicies`, `mutatingpolicies`, `generatingpolicies`, `imagevalidatingpolicies` et `policyexceptions` du groupe `policies.kyverno.io` sont présentes ; si `kubectl get validatingpolicies` échoue, l'installation ou la version n'est pas la bonne.

### Étape 2 : Appliquer validation, mutation, génération

Créez `policies/` avec les trois politiques des sections 7.1.2, 7.1.3 et 7.1.4 :

```bash
mkdir -p policies manifests
# Copiez require-team-label, require-trusted-images, add-managed-label, generate-default-config
kubectl apply -f policies/
kubectl get validatingpolicies,mutatingpolicies,generatingpolicies
```

**Résultat attendu** : les politiques sont acceptées. Si l'API server signale un schéma inconnu, lisez `kubectl explain validatingpolicy.spec` pour votre version ; les noms de champs exacts peuvent évoluer entre versions mineures, et les exemples utilisent `policies.kyverno.io/v1`.

### Étape 3 : Tester validation, mutation, génération et exception

```bash
# 1) Deployment sans label team : doit être refusé par require-team-label
kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: bad-team
  namespace: default
spec:
  replicas: 1
  selector:
    matchLabels: {app: bad-team}
  template:
    metadata:
      labels: {app: bad-team}
    spec:
      containers:
        - name: app
          image: registry.hf.internal/risk-api:1.4.2
EOF

# 2) Deployment avec team mais image non autorisée : doit être refusé
kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: bad-image
  namespace: default
  labels: {team: trading-platform}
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

# 3) Deployment conforme : accepté, et label managed ajouté par mutation
kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: good-app
  namespace: default
  labels: {team: trading-platform}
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
kubectl get deployment good-app -o jsonpath='{.metadata.labels}'; echo

# 4) Génération : créer un namespace et vérifier le ConfigMap
kubectl create namespace team-alpha
sleep 5
kubectl -n team-alpha get configmap kyverno-defaults -o yaml

# 5) Exception avec contrôle compensatoire : sans team, avec ticket -> admis
kubectl apply -f - <<'EOF'
apiVersion: policies.kyverno.io/v1
kind: PolicyException
metadata:
  name: allow-legacy-batch
  namespace: policy-exceptions
spec:
  policyRefs:
    - name: require-team-label
      kind: ValidatingPolicy
  matchConditions:
    - name: match-legacy-batch
      expression: "object.metadata.name == 'legacy-batch' && object.metadata.namespace == 'default'"
  validations:
    - expression: "has(object.metadata.annotations) && 'security.company.com/ticket-id' in object.metadata.annotations"
      message: "L'exception exige une annotation de ticket."
EOF

kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata:
  name: legacy-batch
  namespace: default
  annotations:
    security.company.com/ticket-id: "SEC-1234"
spec:
  replicas: 1
  selector:
    matchLabels: {app: legacy-batch}
  template:
    metadata:
      labels: {app: legacy-batch}
    spec:
      containers:
        - name: app
          image: registry.hf.internal/risk-api:1.4.2
EOF
```

**Résultat attendu** : les deux premiers Deployments sont refusés avec un message Kyverno ; le troisième est créé et porte `managed=kyverno` en plus de `team` ; le namespace `team-alpha` contient le ConfigMap généré ; `legacy-batch` est admis grâce à l'exception et à l'annotation de ticket. Refaites le test avec un Deployment nommé `other-legacy` sans ticket ou avec `legacy-batch` sans annotation : le refus doit revenir, et le message doit mentionner le contrôle compensatoire.

### Étape 4 : PolicyReport et observabilité

```bash
sleep 10
kubectl get policyreport -A
kubectl get policyreport -n default -o yaml
kubectl get clusterpolicyreport -o yaml 2>/dev/null || true
kubectl get validatingwebhookconfigurations | grep kyverno
```

**Lecture pas à pas** : `PolicyReport` agrège les résultats des politiques pour chaque ressource ; cherchez les `fail` pour `bad-team`/`bad-image` (qui n'ont pas été admis, mais leur tentative peut apparaître selon la configuration) et les `skip` pour l'exception. Les objets refusés à l'admission ne sont pas persistés : selon les versions et les politiques, le rapport peut porter sur des ressources existantes ou sur des tentatives ; ne déduisez pas d'un rapport vide qu'aucune tentative n'a eu lieu. Inspectez les webhooks Kyverno pour relever la `failurePolicy` effective et vérifiez que le webhook de validation pointe vers le service Kyverno.

### Étape 5 : Option image, CLI et comparaison

Si vous disposez d'une image signée et de sa clé publique, ajoutez une `ImageValidatingPolicy` de 7.1.5 et testez un Pod avec l'image signée puis une image non signée ; sinon, lisez la politique, vérifiez `kubectl explain imagevalidatingpolicy.spec` et documentez le prérequis (clé, registre, racines de confiance). Avec le CLI Kyverno, testez hors cluster :

```bash
kyverno apply policies/ --resource manifests/ 2>/dev/null || true
kyverno test tests/ 2>/dev/null || true
```

**Lecture pas à pas** : `kyverno apply` évalue des manifestes contre des politiques sans cluster ; `kyverno test` exécute des cas de test déclaratifs (voir la documentation CLI pour le schéma `cli.kyverno.io/v1alpha1` de votre version). Utilisez le CLI dans la CI avant le déploiement, et le cluster pour tester l'admission réelle, les exceptions et les rapports.

### Étape 6 : Comparaison Gatekeeper et nettoyage

Rédigez un tableau comparatif à partir de vos observations : langage (Rego/OPA vs CEL), validation, mutation, génération, vérification d'images, exceptions, rapports, facilité de migration, dépendance à l'écosystème. Discutez le cas d'un fonds qui utilise déjà OPA/Conftest pour Terraform : Gatekeeper réutilise Rego et OPA, Kyverno excelle pour la mutation et la génération Kubernetes. Les deux peuvent coexister, mais imposez un ordre clair, des tests et une matrice de responsabilités pour éviter les conflits et les doubles refus.

```bash
kubectl delete -f policies/ --ignore-not-found
kubectl delete policyexception allow-legacy-batch -n policy-exceptions --ignore-not-found
kubectl delete namespace team-alpha --ignore-not-found
helm uninstall kyverno -n kyverno
kubectl delete namespace kyverno policy-exceptions --ignore-not-found
kind delete cluster --name tp6
```

**Checklist de réussite**

- [ ] Kyverno 1.20+ est installé et les CRD `policies.kyverno.io/v1` sont présentes.
- [ ] Aucune politique `ClusterPolicy` ou `Policy` legacy n'est utilisée.
- [ ] Validation : refus d'un Deployment sans `team` et d'une image non autorisée.
- [ ] Mutation : le Deployment conforme reçoit le label `managed`.
- [ ] Génération : le ConfigMap est créé dans le nouveau namespace.
- [ ] Exception : `legacy-batch` avec ticket est admis, sans ticket il est refusé.
- [ ] Les `PolicyReport` sont consultés et les webhooks inspectés.
- [ ] Les limites et la comparaison avec Gatekeeper sont documentées.

## 7.4 Quiz

1. Pourquoi une ancienne `ClusterPolicy` peut-elle donner l'impression de fonctionner après une mise à jour vers Kyverno 1.20 ? Que vérifier immédiatement ?
2. Quelle est la différence entre `validationActions: [Deny]`, `Warn` et `Audit` ? Dans quel ordre les déployer ?
3. Comment une `PolicyException` peut-elle être limitée pour ne pas devenir un contournement permanent ? Quels mécanismes d'installation faut-il activer ?
4. Pourquoi une mutation Kyverno peut-elle créer un conflit avec Argo CD ou Flux ? Comment le gérer ?
5. Citez trois différences structurantes entre Gatekeeper et Kyverno et un critère de choix pour un hedge fund.

<details><summary>Réponses</summary>

1. Parce que les CRD legacy peuvent encore être présentes et accepter des objets, mais le moteur Kyverno 1.20 ne les exécute plus et le CLI les rejette : la politique semble déployée mais ne bloque rien. Vérifiez immédiatement les types de politiques utilisés (`kubectl get clusterpolicies,validatingpolicies,mutatingpolicies,generatingpolicies -A`), les CRD installées, les logs/statuts et le résultat d'un test d'admission sur une ressource non conforme. Migrez vers les types `policies.kyverno.io/v1` et supprimez les anciens objets.
2. `Deny` refuse l'objet à l'admission ; `Warn` l'admet en renvoyant un avertissement ; `Audit` l'admet et laisse le résultat dans les rapports. Pour un déploiement progressif, commencez par `Audit` pour observer l'existant et les tentatives, passez à `Warn` pour communiquer, puis à `Deny` pour les contrôles critiques après correction des ressources et tests. Les exceptions et la `failurePolicy` doivent être alignées avec cette progressivité.
3. En activant `features.policyExceptions.enabled=true` et en limitant `features.policyExceptions.namespace` à un namespace sécurité dédié ; en exigeant des `matchConditions` étroites, des contrôles compensatoires (`spec.validations` : ticket, isolation réseau, etc.), une revue datée, un propriétaire et une expiration. Auditez les créations/modifications d'exceptions et vérifiez les résultats `skip` dans les rapports. Sans l'activation, les exceptions sont ignorées.
4. Parce que la mutation modifie l'objet à l'admission alors que Git contient l'objet non muté : GitOps voit une différence et peut tenter de la corriger à chaque réconciliation. Configurez le diff côté Argo CD/Flux (Server-Side Diff ou `ignoreDifferences` étroites), ou limitez les mutations aux champs que GitOps sait ignorer ; évitez les mutations qui changent en boucle un champ géré par Git. Documentez la mutation et testez le comportement de reconciliation.
5. (1) Langage et écosystème : Gatekeeper s'appuie sur OPA/Rego, réutilisable hors Kubernetes avec Conftest ; Kyverno s'appuie sur CEL et vise Kubernetes. (2) Capacités : Gatekeeper valide et audite (pas de mutation native), Kyverno valide, mute, génère, vérifie les images et gère la suppression. (3) Exceptions et rapports : Gatekeeper utilise `Constraint`/`status.violations`, `excludedNamespaces` et `Config` ; Kyverno utilise `PolicyException` avec contrôles compensatoires et `PolicyReport`. Critère : un fonds déjà investi dans OPA pour Terraform peut choisir Gatekeeper pour l'admission Kubernetes ; s'il a besoin de mutation, de génération ou de vérification d'images, Kyverno est plus adapté, à condition de maîtriser les effets de bord et la migration CEL.

</details>
