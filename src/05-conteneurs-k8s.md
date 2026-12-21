# Module 6 — Conteneurs et Kubernetes : de l'image à l'exécution

> **Objectifs**
>
> - Construire et maintenir des images minimales, non-root, reproductibles et signées, référencées par digest.
> - Appliquer les Pod Security Standards, un RBAC minimal, le chiffrement des secrets et des politiques réseau par défaut.
> - Mettre en œuvre l'admission : politiques de configuration, vérification des signatures et de la provenance, absence de tags mobiles.
> - Sécuriser la chaîne GitOps (Argo CD/Flux) et la posture du plan de contrôle.
> - Détecter les comportements anormaux à l'exécution (Falco/Tetragon) et savoir quoi faire.

**Durée** : 3 h · **Prérequis** : Modules 4-5 · **TP associé** : TP 6.

## 6.1 Image : réduire la surface et prouver l'intégrité

Une image conteneur est un artefact logiciel complet : système de base, paquets, bibliothèques, binaire applicatif, configuration. Chaque couche ajoute des CVE potentielles. Les principes :

- **Multi-stage** : compiler dans une image de build, copier uniquement le binaire et ses dépendances d'exécution dans une image finale minimale.
- **Bases minimales** : `distroless`, images Chainguard, UBI micro, ou une base scratch pour un binaire statique. Alpine n'est pas magique : musl peut poser des problèmes de compatibilité, et l'image reste plus fournie qu'une distroless.
- **Non-root** : utilisateur numérique dédié (UID fixe, pas de dépendance à `/etc/passwd`), `USER 10001:10001`, pas de `sudo`, pas de shell si inutile.
- **Système de fichiers en lecture seule** au runtime, avec des volumes éphémères ciblés pour `/tmp` et les caches.
- **Pas de secrets dans les couches** : ni `ARG`/`ENV` sensibles, ni `.env`, ni clé SSH. Utilisez des montages de secrets au runtime ou des identités de workload.
- **Pas de gestionnaire de paquets ni d'outils de compilation** dans l'image finale.
- **Métadonnées OCI** : labels de provenance (`org.opencontainers.image.source`, révision, version), et SBOM attaché par attestation.
- **Digest, pas de tag mobile** en production : `image: ghcr.io/acme/app@sha256:...`.
- **Reconstruction régulière** : même sans changement de code, la base et les dépendances doivent être reconstruites pour absorber les correctifs (souvent automatisé par un bot ou une planification).

**Exemple de Dockerfile (Go, multi-stage, distroless non-root).**

```dockerfile
# syntax=docker/dockerfile:1
FROM golang:1.25-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download && go mod verify
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w -buildid=" -o /out/app ./cmd/app

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/app /app
USER 65532:65532
EXPOSE 8080
ENTRYPOINT ["/app"]
```

> **Piège**
> `COPY . .` sans `.dockerignore` copie `.git`, `.env`, clés et fichiers de build dans l'image. Ajoutez un `.dockerignore` agressif, vérifiez avec `docker history`/`type=image` et scannez les secrets de l'image (`trivy image --scanners secret`). Un secret dans une couche reste dans l'historique de l'image même s'il est supprimé par une couche ultérieure.

## 6.2 Kubernetes : le socle de sécurité

### Pod Security Standards (PSS)

Kubernetes propose trois profils intégrés : `privileged`, `baseline`, `restricted`. Le profil `restricted` exige notamment : `runAsNonRoot`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, `seccompProfile: RuntimeDefault`, pas de `hostPath`, `hostNetwork`, ni `hostPID`. Appliquez-le via les labels du namespace :

```yaml
apiVersion: v1
kind: Namespace
metadata:
  name: app
  labels:
    pod-security.kubernetes.io/enforce: restricted
    pod-security.kubernetes.io/enforce-version: latest
    pod-security.kubernetes.io/audit: restricted
    pod-security.kubernetes.io/warn: restricted
```

**Exemple de Pod conforme `restricted`.**

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app
  namespace: app
spec:
  serviceAccountName: app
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
      image: ghcr.io/acme/app@sha256:<digest>
      securityContext:
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
        capabilities:
          drop: ["ALL"]
      resources:
        requests: {cpu: 50m, memory: 64Mi}
        limits: {cpu: 500m, memory: 256Mi}
      volumeMounts:
        - name: tmp
          mountPath: /tmp
  volumes:
    - name: tmp
      emptyDir: {}
```

### Identités et RBAC

- **ServiceAccount dédié par workload**, `automountServiceAccountToken: false` par défaut ; montez un jeton projeté à audience et durée courtes uniquement si l'application doit appeler l'API Kubernetes ou s'authentifier auprès d'un cloud (auquel cas préférez l'identité de charge de travail cloud ou SPIFFE).
- **RBAC minimal** : pas de `cluster-admin` pour les applications ni pour les pipelines ; rôles namespace-scoped, `resourceNames` quand c'est possible, pas de wildcard sur les verbes et ressources. Auditez régulièrement les sujets ayant `create pods`, `get secrets`, `impersonate`, `escalate`, `bind`, `create rolebindings`, ou l'accès aux `nodes/proxy`.
- **Comptes humains** : fédération SSO/OIDC vers l'API server, groupes, pas de certificats clients de longue durée, `system:masters` réservé au bris de glace.
- **Chiffrement au repos** : activer le chiffrement des `Secret` dans etcd avec un fournisseur KMS (`encryptionConfiguration`, KMS v2) ; limiter l'accès à etcd et à ses sauvegardes.

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: app-deployer
  namespace: app
rules:
  - apiGroups: ["apps"]
    resources: ["deployments"]
    verbs: ["get", "list", "watch", "update", "patch"]
  - apiGroups: [""]
    resources: ["pods", "pods/log"]
    verbs: ["get", "list", "watch"]
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: app
  namespace: app
automountServiceAccountToken: false
```

### Réseau : refus par défaut

Sans politique réseau, tous les Pods communiquent entre eux et vers Internet. En production, commencez par un **deny all** ingress/egress par namespace, puis autorisez explicitement DNS, dépendances nécessaires et flux d'ingress.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: app
spec:
  podSelector: {}
  policyTypes: [Ingress, Egress]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
  namespace: app
spec:
  podSelector: {}
  policyTypes: [Egress]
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
```

Cilium (avec ou sans service mesh) apporte des politiques de couche 7 (HTTP, DNS, identité), l'observabilité réseau et le mTLS via SPIFFE. Un maillage de services (Istio, Linkerd, Cilium) apporte le mTLS, l'autorisation par identité de charge de travail, et des politiques d'accès entre services. Ce sont des investissements justifiés par le besoin de **zero trust** interne ; ne les déployez pas sans compétence d'exploitation.

## 6.3 Admission : exécuter les politiques

Les politiques d'admission sont le point d'application qui transforme « nous avons des règles » en « le cluster refuse ce qui ne respecte pas les règles ». Options en 2026 :

- **Pod Security Admission** : intégré, simple, couvre le socle `restricted`. À activer partout où c'est possible.
- **Kyverno** : politiques YAML natives de Kubernetes, validation, mutation, génération, suppression de ressources, et **vérification d'images signées** (`verifyImages`).
- **OPA Gatekeeper** : politiques Rego, très expressif, adapté aux organisations qui maîtrisent déjà OPA/Conftest.
- **ValidatingAdmissionPolicy / CEL** : politiques déclaratives intégrées à Kubernetes, sans contrôleur tiers, utiles pour des règles simples à coût d'exploitation nul.

**Exemple Kyverno : exiger un digest et une signature keyless.**

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: supply-chain-app
spec:
  validationFailureAction: Enforce
  background: true
  rules:
    - name: exiger-digest
      match:
        any:
          - resources:
              kinds: [Pod]
      validate:
        message: "L'image doit être référencée par un digest sha256."
        pattern:
          spec:
            containers:
              - image: "*@sha256:*"

    - name: verifier-signature
      match:
        any:
          - resources:
              kinds: [Pod]
      verifyImages:
        - imageReferences:
            - "ghcr.io/acme/*"
          attestors:
            - entries:
                - keyless:
                    subject: "https://github.com/acme/app/.github/workflows/release.yml@refs/tags/v*"
                    issuer: "https://token.actions.githubusercontent.com"
```

> **Piège**
> Les politiques `verifyImages` en mode `Audit` ne bloquent rien : vérifiez que `validationFailureAction` (ou l'équivalent selon la version de Kyverno) est en `Enforce`, testez avec une image non signée, et contrôlez que la politique ne s'applique pas par erreur aux namespaces système (`kube-system`, opérateurs) au risque de casser le cluster. Les CRD et la syntaxe évoluent : validez la politique contre la version installée (`kubectl explain`, `kyverno test`).

**Autres garde-fous d'admission utiles** : interdiction des `hostPath`, `hostNetwork`, `hostPID`, conteneurs privilégiés, montée du socket Docker, ajout de capacités, images provenant de registres non autorisés, absence de `limits`/`requests`, namespaces réservés, Ingress wildcard, `LoadBalancer` non approuvé, création de ClusterRoleBinding par des tenants. Pour les charges par lot, appliquez aussi des quotas (ResourceQuota, LimitRange) pour éviter l'épuisement de ressources.

## 6.4 GitOps : sécuriser la chaîne de déploiement

Argo CD et Flux appliquent l'état déclaré du dépôt Git dans le cluster. Ils deviennent donc une cible de premier ordre : qui contrôle le dépôt (ou la clé du cluster) contrôle la production.

- **Séparer les dépôts** : dépôt applicatif ≠ dépôt de configuration/manifests ≠ dépôt de politiques. Credentials et accès distincts par environnement.
- **Argo CD** : SSO et RBAC granulaires, `admin.enabled: false`, suppression des comptes par défaut, `AppProject` avec sources, destinations et namespaces autorisés, restriction des `clusterResourceWhitelist`, désactivation des ressources `ApplicationsSet`/`ApplicationSet` non contrôlées, mises à jour régulières (les versions d'Argo CD ont eu des CVE critiques, notamment des contournements de permissions).
- **Flux** : `Kustomization` et `HelmRelease` limités en sources et namespaces, `decryption` SOPS avec clés bien gérées, contrôle RBAC du contrôleur.
- **Signature de Git** : commits signés et revue obligatoire ; à terme, vérification cryptographique des sources (par exemple avec gittuf ou des politiques de vérification de signatures) avant réconciliation.
- **Secrets** : pas de secret en clair dans Git. Utilisez SOPS+age, Sealed Secrets ou External Secrets avec le coffre central.
- **Dérive** : activez la détection de dérive et alertez, ou l'auto-réparation si votre modèle opérationnel le permet ; une dérive non détectée est souvent le signe d'une action manuelle non tracée.
- **Images** : les manifests référencent des **digests** signés ; un contrôleur d'admission vérifie la signature au moment de la création du Pod. Un tag `latest` ou un tag mutable dans Git annule de fait la politique.

## 6.5 Posture du plan de contrôle et du nœud

- **API server** : exposition restreinte (pas d'IP publique, ou réseau autorisé et authentification forte), audit logs envoyés hors du cluster, chiffrement des secrets avec KMS, désactivation des anonymes, admission plugins à jour.
- **CIS Benchmarks** : `kube-bench` pour le plan de contrôle et les nœuds ; `kubescape` ou `trivy k8s` pour une vue posture et des risques.
- **Nœuds** : systèmes d'exploitation immuables et minimaux si possible (Talos, Bottlerocket, Flatcar), mises à jour planifiées, SSH restreint ou désactivé, kubelet configuré avec rotation des certificats et autorisation RBAC (`--authorization-mode=Webhook`), conteneur runtime durci.
- **etcd** : accès client TLS, sauvegardes chiffrées et testées, pas d'exposition réseau.
- **Secrets** : chiffrés au repos, RBAC restreint, jamais dans les ConfigMaps, rotation, ballast des identités de charge de travail.
- **Multi-tenancy** : namespaces par équipe, quotas, politiques réseau, admission, pas de clusters partagés entre tenants de confiance très différente sans isolation forte (nœuds dédiés, politiques strictes, RuntimeClass, sandboxes).

## 6.6 Détection à l'exécution : Falco, Tetragon, eBPF

Les contrôles de configuration et l'admission ne suffisent pas : une image conforme peut exécuter un binaire inattendu ou faire une connexion sortante malveillante. La sécurité runtime observe les comportements (appels système, réseau, processus) via eBPF ou modules noyau et produit des événements exploitables.

- **Falco** : règles comportementales (shell dans un conteneur, écriture dans `/etc`, lecture de `/proc/*/environ`, connexion vers une IP non autorisée, montage, `setuid`, etc.). Déployez-le en DaemonSet, routez les alertes vers le SIEM, ajustez les règles pour réduire le bruit, écrivez des règles par application.
- **Tetragon** (Cilium) : observation et application de politiques eBPF, blocage en ligne de kill de processus ou d'accès réseau, traçabilité des accès fichiers/réseau, adapté aux environnements à haute exigence.
- **Intégration** : les événements runtime ont une valeur maximale quand ils sont corrélés aux métadonnées Kubernetes (namespace, workload, image, digest, identité). Sans contexte, une alerte « shell détecté » est inexploitable.

> **Risque 2026 — un scanneur dans le cluster**
> Les charges malveillantes modernes ciblent la CI (vol de jetons, exfiltration de secrets) et les développeurs (scripts d'installation). Côté Kubernetes, les événements à surveiller en priorité sont : processus inattendus dans un conteneur, accès aux secrets et aux variables d'environnement, appels à l'API server depuis un Pod applicatif, résolution DNS anormale, connexions sortantes vers des destinations inconnues, montages de volumes sensibles, création de Pods depuis un ServiceAccount applicatif.

## 6.7 TP 6 — Cluster durci de bout en bout

**Objectif** : appliquer les contrôles de bout en bout sur un cluster local et vérifier chaque refus.

**Étapes** :

1. Créez un cluster `kind` (ou `k3d`) et un namespace `app` avec les labels PSS `restricted` en `enforce`. Déployez un Pod « mauvais » (image `:latest`, root, capabilities par défaut) et constatez le refus. Déployez le Pod conforme de la section 6.2 et constatez l'admission.
2. Installez Kyverno (version épinglée). Appliquez la politique `supply-chain-app` adaptée à votre registre et à votre identité de signature. Vérifiez qu'une image signée par votre workflow de test passe et qu'une image non signée ou un tag `:latest` est refusé. Testez avec `kyverno test` ou en créant des Pods de test.
3. Appliquez `default-deny` + autorisation DNS dans `app`. Déployez deux Pods et montrez que la communication entre eux échoue sans politique autorisant explicitement le flux.
4. Créez un ServiceAccount applicatif sans montage automatique de jeton. Vérifiez avec `kubectl exec` que le jeton n'est pas présent. Ajoutez un volume projeté à expiration courte si nécessaire et comparez.
5. Exécutez un job `kube-bench` et listez 5 écarts. Lancez `trivy k8s --report summary cluster` ou `kubescape scan` et priorisez 3 corrections.
6. Déployez Falco (ou Tetragon en mode observation) et déclenchez une règle avec un Pod de test (`kubectl exec ... -- sh`). Routez l'alerte vers un fichier ou un webhook. Rédigez la première étape de réponse pour cette alerte.
7. Optionnel : installez Argo CD, créez un `AppProject` limité au namespace `app`, désactivez l'admin local, configurez SSO ou un compte RBAC en lecture seule, et vérifiez qu'un manifeste hors périmètre est refusé.

**Critères de réussite** : les refus sont observables (admission, réseau, RBAC, jeton) ; la politique de signature est en `Enforce` et testée positivement et négativement ; les images de production sont par digest ; un événement runtime est corrélé à un workload précis ; aucune correction n'a cassé les namespaces système.

> **À retenir**
> - **Image minimale, non-root, en lecture seule, par digest, signée** : le socle.
> - **Admission = application** : PSS `restricted` + politiques (Kyverno/OPA/CEL) + vérification des signatures, testées en négatif.
> - **Réseau refusé par défaut**, identités de workload explicites, secrets chiffrés et minimisés.
> - **Runtime** : surveillez les comportements, pas seulement les configurations, et corréliez au contexte Kubernetes.
