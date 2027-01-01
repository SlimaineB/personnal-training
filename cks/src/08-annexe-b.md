# Annexe B : Checklists et modèles YAML

<!-- ESSENTIEL:DEBUT -->
## En bref

- [ ] Contexte kubeconfig correct (`kubectl config current-context`) et droits vérifiés.
- [ ] Sauvegarde des manifestes statiques (`/etc/kubernetes/manifests`), de la politique d'audit et des kubeconfigs.
- [ ] Snapshot etcd récent et testé (ou sauvegarde du cluster de lab).
- [ ] Modification testée dans un lab ou avec `--dry-run=server`.
- [ ] Plan de retour arrière : fichiers restaurés, Pods système surveillés.
- [ ] Fenêtre de maintenance et impact sur `kube-system` évalués. **Cluster**

## Parcours du chapitre

- B.1 Checklist avant de modifier un cluster
- B.2 Checklist de durcissement
- B.3 Modèle : Namespace et Pod durcis
- B.4 Modèle : RBAC minimal
- B.5 Modèle : NetworkPolicy deny par défaut et DNS
- B.6 Modèle : Politique d'audit
- B.7 Modèle : Kyverno : digest, registre, signature
- B.8 Modèle : Falco : règle personnalisée
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## B.1 Checklist avant de modifier un cluster

- [ ] Contexte kubeconfig correct (`kubectl config current-context`) et droits vérifiés.
- [ ] Sauvegarde des manifestes statiques (`/etc/kubernetes/manifests`), de la politique d'audit et des kubeconfigs.
- [ ] Snapshot etcd récent et testé (ou sauvegarde du cluster de lab).
- [ ] Modification testée dans un lab ou avec `--dry-run=server`.
- [ ] Plan de retour arrière : fichiers restaurés, Pods système surveillés.
- [ ] Fenêtre de maintenance et impact sur `kube-system` évalués.

## B.2 Checklist de durcissement

**Cluster**

- [ ] Accès API restreint (pare-feu, réseaux autorisés), certificats valides, pas de `--insecure-port`.
- [ ] Chiffrement etcd au repos activé et testé ; sauvegardes etcd protégées.
- [ ] Audit activé, politique relue, rétention et rotation configurées.
- [ ] RBAC : `cluster-admin` limité, rôles nommés, pas d'utilisateur `system:anonymous` utile.
- [ ] Admission : PSS, politiques d'images/digests/registres ; webhooks HA.
- [ ] NetworkPolicy deny par défaut, DNS autorisé, egress contrôlé.
- [ ] Runtime sandbox pour charges non fiables ; chiffrement Pod-à-Pod selon le besoin.

**Nœuds**

- [ ] Image de nœud minimale, mises à jour de sécurité, services inutiles désactivés.
- [ ] SSH par clé, comptes restreints, `sudo` journalisé, accès management segmenté.
- [ ] Ports kubelet/etcd/API protégés ; `readOnlyPort: 0` ; accès anonyme désactivé.
- [ ] kube-bench exécuté et écarts justifiés.
- [ ] Socket de runtime non exposé aux Pods ; `hostPath` interdit.
- [ ] Métadonnées cloud : IMDSv2 + hop limit 1 et/ou blocage réseau.

**Charges**

- [ ] `runAsNonRoot`, `allowPrivilegeEscalation: false`, capabilities drop ALL, seccomp `RuntimeDefault`.
- [ ] Racine en lecture seule ou volumes explicites ; pas de `privileged`, `hostNetwork/PID/IPC`.
- [ ] Image par digest, minimale, non-root, signée ; SBOM archivée.
- [ ] Ressources requests/limits, ServiceAccount dédié, token non monté si inutile.
- [ ] Secrets montés en fichiers, mode restreint, rotation et accès RBAC minimal.

## B.3 Modèle : Namespace et Pod durcis

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: secure
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: latest
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/audit-version: latest
    pod-security.kubernetes.io/warn: restricted
    pod-security.kubernetes.io/warn-version: latest
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: api
  namespace: secure
automountServiceAccountToken: false
---
apiVersion: v1
kind: Pod
metadata:
  name: api
  namespace: secure
spec:
  serviceAccountName: api
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    fsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: registry.example/api@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    resources:
      requests: { cpu: "50m", memory: "64Mi" }
      limits: { cpu: "500m", memory: "256Mi" }
    volumeMounts:
    - name: tmp
      mountPath: /tmp
  volumes:
  - name: tmp
    emptyDir: {}
```

## B.4 Modèle : RBAC minimal

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: reader
  namespace: secure
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: secure
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list"]
- apiGroups: [""]
  resources: ["secrets"]
  resourceNames: ["app-secret"]
  verbs: ["get"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: reader-binding
  namespace: secure
subjects:
- kind: ServiceAccount
  name: reader
  namespace: secure
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: pod-reader
```

## B.5 Modèle : NetworkPolicy deny par défaut et DNS

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: secure
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: secure
spec:
  podSelector: {}
  policyTypes: ["Egress"]
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: api-from-secure
  namespace: secure
spec:
  podSelector:
    matchLabels:
      app: api
  policyTypes: ["Ingress"]
  ingress:
  - from:
    - podSelector: {}
    ports:
    - protocol: TCP
      port: 8080
```

## B.6 Modèle : Politique d'audit

```yaml
apiVersion: audit.k8s.io/v1
kind: Policy
omitStages: ["RequestReceived"]
rules:
- level: Metadata
  verbs: ["get", "list", "watch"]
  resources:
  - group: ""
    resources: ["secrets", "configmaps"]
- level: Request
  verbs: ["create", "update", "patch", "delete", "deletecollection"]
  resources:
  - group: ""
    resources: ["pods", "pods/exec", "pods/portforward", "serviceaccounts"]
  - group: "rbac.authorization.k8s.io"
    resources: ["roles", "rolebindings", "clusterroles", "clusterrolebindings"]
- level: Metadata
```

## B.7 Modèle : Kyverno : digest, registre, signature

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: supply-chain-baseline
spec:
  validationFailureAction: Audit
  background: false
  rules:
  - name: digest-and-registry
    match:
      any:
      - resources:
          kinds: ["Pod"]
    validate:
      message: "Image depuis registry.example, référencée par digest sha256."
      pattern:
        spec:
          containers:
          - image: "registry.example/*@sha256:*"
  - name: verify-signature
    match:
      any:
      - resources:
          kinds: ["Pod"]
    verifyImages:
    - imageReferences: ["registry.example/*"]
      attestors:
      - entries:
        - keyless:
            subject: "https://github.com/org/repo/.github/workflows/release.yml@refs/heads/main"
            issuer: "https://token.actions.githubusercontent.com"
```

## B.8 Modèle : Falco : règle personnalisée

```yaml
- rule: Ecriture dans etc par un conteneur
  desc: Un processus de conteneur ecrit dans /etc
  condition: >
    open_write and container and fd.name startswith /etc
  output: >
    Ecriture dans /etc (container=%container.name image=%container.image.repository
    file=%fd.name cmd=%proc.cmdline pod=%k8s.pod.name ns=%k8s.ns.name)
  priority: WARNING
  tags: [container, filesystem, mitre_persistence]
```
<!-- DETAIL:FIN -->
