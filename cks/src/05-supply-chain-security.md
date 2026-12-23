# Module 5 — Sécurité de la chaîne d'approvisionnement

**Durée** : 6 h · **Objectif** : réduire la surface des images, comprendre et sécuriser la chaîne CI/CD → registre → cluster, signer/vérifier les artefacts et bloquer les charges non conformes.
**Prérequis** : modules 1 à 4, Docker/OCI, notions CI/CD, TLS.

## 5.1 Le modèle de menace de la chaîne logistique

Une image qui arrive dans le cluster a traversé : le dépôt de code, les dépendances, le build, le registre, le cache CI, le scanner, le pipeline de déploiement. Chaque étape peut être compromise ou mal configurée.

| Maillon | Menaces | Contrôles |
|---|---|---|
| **Code/dépendances** | Dépendance malveillante, typosquatting, secret commité | Revue, SCA, lockfiles, signatures de paquets |
| **Build** | Runner compromis, empoisonnement de cache, injection | Runner isolé et éphémère, permissions minimales, cache non partagé, provenance |
| **Image** | Image de base vulnérable, binaire ajouté, tag mutable | Image minimale, digest, scan, signature |
| **Registre** | Accès en écriture, image remplacée, tag réécrit | AuthN/AuthZ, immutabilité des tags, réplication, signature |
| **Déploiement** | Manifeste modifié, image non signée, `:latest` | GitOps revu, admission verifyImages, digests |
| **Runtime** | Charge compromise, latéralisation | PSS, NetworkPolicy, Falco, immutabilité |

## 5.2 Images minimales

Objectif : moins de paquets, moins de CVE, moins de binaires utiles à l'attaquant, moins de surface.

```dockerfile
# syntax=docker/dockerfile:1
FROM golang:1.24-bookworm AS build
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

- **Multi-stage** : ne conservez dans l'image finale que le binaire et les fichiers nécessaires.
- **Distroless/scratch** : pas de shell, pas de gestionnaire de paquets. Attention : le débogage devient difficile ; prévoyez un conteneur éphémère (`kubectl debug`) ou une image de debug séparée.
- **Utilisateur non-root** : `USER` non nul, `runAsNonRoot: true` et UID explicite dans le Pod.
- **Versions épinglées** : base par digest, dépendances verrouillées, pas de `latest`.
- **Pas de secrets dans les couches** : les secrets de build ne doivent jamais être copiés dans l'image ; utilisez BuildKit secrets ou l'injection au runtime.
- **Métadonnées** : labels OCI, `SOURCE_DATE_EPOCH` pour la reproductibilité si nécessaire.
- **Fichiers sensibles** : pas de clés SSH, kubeconfig, `.env`, certificats dans l'image.

```bash
# Taille et couches
docker image inspect registry.example/app:1.0.0 --format '{{.Size}}'
docker history registry.example/app:1.0.0
# Vérifier l'utilisateur et l'absence de shell
docker run --rm --entrypoint id registry.example/app:1.0.0
docker run --rm --entrypoint sh registry.example/app:1.0.0 -c 'echo shell-present' || echo "pas de shell"
```

## 5.3 Comprendre et produire la chaîne : SBOM et provenance

Une **SBOM** (Software Bill of Materials) liste les composants, versions, licences et relations d'un artefact. Formats courants : SPDX, CycloneDX. Elle permet de répondre vite à « suis-je affecté par la CVE X ? ».

```bash
# Syft : SBOM d'une image
syft registry.example/app:1.0.0 -o cyclonedx-json > sbom.cdx.json
syft registry.example/app:1.0.0 -o spdx-json > sbom.spdx.json
# Trivy : SBOM et vulnérabilités
trivy image --format cyclonedx --output sbom.cdx.json registry.example/app:1.0.0
trivy sbom sbom.cdx.json
# Grype sur une SBOM
grype sbom:sbom.cdx.json
```

La **provenance** décrit comment l'artefact a été construit : dépôt, commit, workflow, builder, paramètres. SLSA définit des niveaux de provenance ; en pratique, on génère une attestation de provenance (par exemple avec GitHub Actions et `slsa-github-generator` ou `cosign attest`), on la signe et on la vérifie au déploiement.

```bash
# Exemple d'attestation de provenance avec cosign
cosign attest --predicate provenance.json --type slsaprovenance registry.example/app@sha256:...
cosign verify-attestation --type slsaprovenance registry.example/app@sha256:...
```

La SBOM et la provenance ne bloquent pas une attaque en elles-mêmes ; elles permettent l'inventaire, la réponse à incident et la vérification de l'origine. Elles doivent être stockées, versionnées et associées au digest de l'image.

## 5.4 Signer et vérifier les artefacts

Le principe : le build signe l'image (ou l'artefact) avec une identité vérifiable ; l'admission ou le déploiement vérifie la signature et le digest avant d'autoriser l'exécution.

```bash
# Signature keyless avec Sigstore/cosign (identité OIDC)
cosign sign registry.example/app@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
# Vérification avec identité et émetteur attendus
cosign verify \
  --certificate-identity=https://github.com/org/repo/.github/workflows/release.yml@refs/heads/main \
  --certificate-oidc-issuer=https://token.actions.githubusercontent.com \
  registry.example/app@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
# Vérifier une signature de manifeste multi-arch
cosign verify --certificate-identity=... --certificate-oidc-issuer=... registry.example/app:1.0.0
```

Avec une clé, protégez la clé privée (KMS, HSM, coffre), ne la mettez jamais dans le pipeline en clair, et publiez la clé publique pour la vérification.

### Admission : refuser les images non fiables

**Kyverno** :

```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: verify-and-digest
spec:
  validationFailureAction: Enforce
  background: false
  rules:
  - name: verify-signature
    match:
      any:
      - resources:
          kinds: [Pod]
    verifyImages:
    - imageReferences: ["registry.example/*"]
      attestors:
      - entries:
        - keyless:
            subject: "https://github.com/org/repo/.github/workflows/release.yml@refs/heads/main"
            issuer: "https://token.actions.githubusercontent.com"
  - name: require-digest
    match:
      any:
      - resources:
          kinds: [Pod]
    validate:
      message: "L'image doit être référencée par digest."
      pattern:
        spec:
          containers:
          - image: "*@sha256:*"
```

**OPA Gatekeeper** : `ConstraintTemplate` + `Constraint` Rego ; utilisez `cosign` ou un `imagePolicyWebhook`. **ValidatingAdmissionPolicy** (Kubernetes) permet des règles CEL sans webhook pour les contrôles simples (digest, registre, labels). Avant `Enforce`, testez en `Audit`/`Warn` et excluez les namespaces système avec parcimonie.

```bash
kubectl get clusterpolicies
kubectl get validatingadmissionpolicies,validatingadmissionpolicybindings 2>/dev/null
kubectl apply --dry-run=server -f pod.yaml
kubectl get events -A --sort-by=.lastTimestamp | tail -20
```

> **Piège**
> Une politique qui exige une signature échoue si le webhook de vérification ou le registre est indisponible (selon `failurePolicy`). En production, rendez le contrôle hautement disponible, mettez en cache les décisions, et prévoyez une procédure de secours. Ne cassez pas le déploiement des composants système : excluez explicitement les namespaces de contrôle avec une revue.

### Registre de confiance

- Un registre interne (Harbor, Artifact Registry, ECR, ACR, GCR) avec contrôle d'accès, rétention, scan et immutabilité des tags.
- Les clusters ne tirent que depuis des registres autorisés ; les politiques d'admission refusent les autres.
- `imagePullSecrets` dédiés par namespace/tenant, rotation, jamais en clair dans Git.
- Ne faites pas confiance aux images publiques sans miroir/scannage/signature ; un miroir interne doit préserver les digests et les signatures.

## 5.5 Analyse statique des charges et des manifestes

| Outil | Cible | Exemple |
|---|---|---|
| **Kubesec** | Score de sécurité d'un Pod | `kubesec scan pod.yaml` |
| **KubeLinter** | Bonnes pratiques et sécurité | `kube-linter lint manifests/` |
| **Trivy** | Vulnérabilités images, IaC, config | `trivy image --severity HIGH,CRITICAL image` |
| **Grype** | Vulnérabilités via SBOM | `grype sbom:sbom.cdx.json` |
| **Checkov** | IaC (Kubernetes, Terraform) | `checkov -d manifests/` |
| **Conftest/OPA** | Politiques personnalisées sur YAML | `conftest test pod.yaml` |
| **kube-score** | Bonnes pratiques Kubernetes | `kube-score score pod.yaml` |

```bash
kube-linter lint manifests/ || true
kubesec scan pod.yaml | jq '.[0].score, .[0].advice'
trivy image --severity HIGH,CRITICAL --ignore-unfixed registry.example/app:1.0.0
trivy config --severity HIGH,CRITICAL manifests/
```

Ils ne remplacent pas une politique d'admission à l'exécution, ni une revue humaine : ils détectent des motifs connus. Intégrez-les en CI avec des seuils explicites (par exemple échec sur `HIGH`/`CRITICAL` exploitables, secrets, privilèges), produisez un rapport archivé et liez-le à la SBOM.

## 5.6 TP 5 — Chaîne logistique de bout en bout

**Objectif** : construire, scanner, signer, vérifier et bloquer.
**Durée** : 2 h 30. **Lab** : cluster kind, registre local, Kyverno, outils `kubectl`, `docker`, `cosign`, `trivy`, `syft` ou `grype`, `kube-linter`, `kubesec`, `helm` et `jq`.

### Préparation — cluster, registre local et Kyverno

Le TP utilise un registre local pour pouvoir pousser puis signer une image sans compte cloud. Créez un cluster kind dédié avec un miroir containerd pour `kind-registry:5000` :

```bash
kind create cluster --name cks-supply --config - <<'EOF'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
containerdConfigPatches:
- |-
  [plugins."io.containerd.grpc.v1.cri".registry.mirrors."kind-registry:5000"]
    endpoint = ["http://kind-registry:5000"]
nodes:
- role: control-plane
EOF
kubectl cluster-info
kubectl get nodes
```

Démarrez le registre sur le réseau Docker `kind`, récupérez son IP et ajoutez son nom dans le DNS de l'hôte et des Pods. Le port `5001` côté hôte évite de modifier la configuration Docker pour un registre HTTP :

```bash
docker run -d --name kind-registry --network kind --restart=always \
  -p 127.0.0.1:5001:5000 registry:2
REG_IP=$(docker inspect -f '{{range .NetworkSettings.Networks}}{{.IPAddress}}{{end}}' kind-registry)
echo "REG_IP=$REG_IP"
echo "$REG_IP kind-registry" | sudo tee -a /etc/hosts
curl -sS http://127.0.0.1:5001/v2/_catalog; echo
```

Autorisez `kind-registry` dans CoreDNS pour que les Pods (Kyverno) résolvent le registre. Sauvegardez la ConfigMap, ajoutez le bloc `hosts` puis redémarrez CoreDNS :

```bash
kubectl -n kube-system get cm coredns -o yaml > /tmp/coredns-orig.yaml
kubectl -n kube-system get cm coredns -o json | jq --arg ip "$REG_IP" '
  .data.Corefile |= sub("    forward \\. /etc/resolv.conf";
    "    hosts {\n      " + $ip + " kind-registry\n      fallthrough\n    }\n    forward . /etc/resolv.conf")' \
  | kubectl apply -f -
kubectl -n kube-system get cm coredns -o yaml | grep -A4 'hosts {'
kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system rollout status deployment/coredns --timeout=120s
```

Si le bloc `hosts` n'apparaît pas, éditez `kubectl -n kube-system edit cm coredns` et ajoutez manuellement :

```text
    hosts {
      172.18.0.x kind-registry
      fallthrough
    }
```

(remplacez l'IP par `$REG_IP`). Créez le namespace et vérifiez la résolution depuis un Pod :

```bash
kubectl create ns supply-lab
kubectl -n supply-lab run nettest --image=busybox:1.36 --restart=Never --rm \
  --command -- nslookup kind-registry
```

Installez Kyverno (Helm) et vérifiez les Pods du contrôleur :

```bash
helm repo add kyverno https://kyverno.github.io/kyverno/
helm repo update
helm install kyverno kyverno/kyverno -n kyverno --create-namespace --wait
kubectl -n kyverno get pods
kubectl get crd | grep kyverno | head
```

Préparez une image non-root dans le registre local (adaptez la version si besoin) :

```bash
docker pull nginxinc/nginx-unprivileged:1.27-alpine
docker tag nginxinc/nginx-unprivileged:1.27-alpine localhost:5001/app:1.0.0
docker push localhost:5001/app:1.0.0
DIGEST=$(docker inspect --format='{{index .RepoDigests 0}}' localhost:5001/app:1.0.0 | sed 's/.*@//')
echo "DIGEST=$DIGEST"
curl -sS http://127.0.0.1:5001/v2/app/tags/list; echo
```

Vérifiez les outils : `cosign version`, `trivy --version`, `kube-linter version`, `kubesec version` (ou installez-les avant le TP).

### Étape 1 — Analyser un mauvais manifeste

Créez un Pod volontairement dangereux et passez-le aux analyseurs :

```bash
cat > /tmp/bad-pod.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: bad
  namespace: supply-lab
spec:
  hostNetwork: true
  hostPID: true
  containers:
  - name: app
    image: nginx:latest
    securityContext:
      privileged: true
      runAsUser: 0
      allowPrivilegeEscalation: true
    volumeMounts:
    - name: host
      mountPath: /host
  volumes:
  - name: host
    hostPath:
      path: /
      type: Directory
EOF
kube-linter lint /tmp/bad-pod.yaml || true
kubesec scan /tmp/bad-pod.yaml || true
trivy config /tmp/bad-pod.yaml || true
kubectl -n supply-lab apply --dry-run=server -f /tmp/bad-pod.yaml || true
```

Notez les problèmes : tag mutable `:latest`, `privileged`, `hostNetwork`, `hostPID`, `hostPath`, UID 0, `allowPrivilegeEscalation: true`, absence de limites et de seccomp. Conservez les sorties dans `/tmp/rapport-avant.txt` si vous rédigez un rapport :

```bash
(kube-linter lint /tmp/bad-pod.yaml; kubesec scan /tmp/bad-pod.yaml; trivy config /tmp/bad-pod.yaml) > /tmp/rapport-avant.txt 2>&1 || true
```

### Étape 2 — Réécrire un manifeste durci

Créez un Pod conforme avec l'image du registre local, un digest (récupérez le digest réel, ne recopiez pas un exemple), des limites et un `securityContext` restrictif. Écrivez le manifeste dans `/tmp/good-pod.yaml` pour pouvoir le passer aux analyseurs :

```bash
cat > /tmp/good-pod.yaml <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: good
  namespace: supply-lab
spec:
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 101
    runAsGroup: 101
    fsGroup: 101
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: kind-registry:5000/app@${DIGEST}
    ports:
    - containerPort: 8080
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    resources:
      requests: { cpu: "50m", memory: "64Mi" }
      limits: { cpu: "250m", memory: "128Mi" }
    volumeMounts:
    - name: tmp
      mountPath: /tmp
    - name: cache
      mountPath: /var/cache/nginx
    - name: run
      mountPath: /var/run
  volumes:
  - name: tmp
    emptyDir: {}
  - name: cache
    emptyDir: {}
  - name: run
    emptyDir: {}
EOF
kubectl apply -f /tmp/good-pod.yaml
kubectl -n supply-lab get pod good -o wide
kubectl -n supply-lab describe pod good | tail -30
```

Si le Pod ne démarre pas, vérifiez que l'image se tire bien depuis le cluster :

```bash
kubectl -n supply-lab describe pod good | grep -A5 -E 'Events|Failed|ErrImage'
kubectl -n supply-lab get events --sort-by=.lastTimestamp | tail -20
```

Relancez les scanners sur le manifeste corrigé et comparez au mauvais manifeste :

```bash
kube-linter lint /tmp/good-pod.yaml || true
kubesec scan /tmp/good-pod.yaml || true
trivy config /tmp/good-pod.yaml || true
(kube-linter lint /tmp/good-pod.yaml; kubesec scan /tmp/good-pod.yaml; trivy config /tmp/good-pod.yaml) \
  > /tmp/rapport-apres.txt 2>&1 || true
diff -u /tmp/rapport-avant.txt /tmp/rapport-apres.txt | head -80 || true
```

Pour comparer avec un tag mutable, testez plus tard, une fois la politique Kyverno en place, un Pod avec `image: kind-registry:5000/app:1.0.0` : il doit être refusé par la règle de digest. Ne modifiez pas `/tmp/good-pod.yaml` pour cela, gardez-le comme référence durcie.

### Étape 3 — SBOM et scan de vulnérabilités

Générez une SBOM de l'image locale avec Trivy (ou Syft), puis analysez-la :

```bash
trivy image --insecure --format cyclonedx --output /tmp/sbom.cdx.json localhost:5001/app:1.0.0
python3 -m json.tool /tmp/sbom.cdx.json >/dev/null && echo "SBOM JSON valide"
trivy sbom /tmp/sbom.cdx.json --severity HIGH,CRITICAL | tee /tmp/trivy-sbom.txt
# Alternative Syft si installé :
# syft localhost:5001/app:1.0.0 -o spdx-json > /tmp/sbom.spdx.json
# grype sbom:/tmp/sbom.cdx.json | tee /tmp/grype.txt
```

Relevez au moins un composant et sa version dans la SBOM (`jq '.components[] | {name, version}' /tmp/sbom.cdx.json | head -40`) et explain either a HIGH/CRITICAL finding or why none is present. Utilisez `trivy image --insecure --severity HIGH,CRITICAL --ignore-unfixed localhost:5001/app:1.0.0` pour comparer. Une vulnérabilité sans correctif ne disparaît pas avec `--ignore-unfixed` : elle doit être documentée et atténuée.

### Étape 4 — Signer et vérifier avec cosign

Générez une paire de clés de lab hors du dépôt Git (mot de passe non interactif via `COSIGN_PASSWORD`) et signez l'image par digest :

```bash
mkdir -p /tmp/cosign-lab
export COSIGN_PASSWORD='lab-only-password'
(cd /tmp/cosign-lab && cosign generate-key-pair)
ls -l /tmp/cosign-lab/cosign.key /tmp/cosign-lab/cosign.pub
cosign sign --yes --key /tmp/cosign-lab/cosign.key --allow-insecure-registry --tlog-upload=false \
  "localhost:5001/app@${DIGEST}"
cosign verify --key /tmp/cosign-lab/cosign.pub --allow-insecure-registry --insecure-ignore-tlog=true \
  "localhost:5001/app@${DIGEST}"
```

Depuis cosign v2, `--tlog-upload=false` évite d'écrire dans Rekor, ce qui impose `--insecure-ignore-tlog=true` à la vérification (la signature elle-même reste pleinement vérifiée). Avec cosign v3, vérifiez `cosign sign --help` / `cosign verify --help` : selon la version, ajoutez `--use-signing-config=false --new-bundle-format=false` pour conserver ce format de signature hors ligne, et adaptez les noms de flags.

La vérification doit afficher les claims et le digest. Vérifiez qu'une image non signée ou un mauvais digest échoue :

```bash
# Exemple d'un autre digest (invalide pour le registre) : la vérification doit échouer
FAKE_DIGEST=sha256:0000000000000000000000000000000000000000000000000000000000000000
cosign verify --key /tmp/cosign-lab/cosign.pub --allow-insecure-registry --insecure-ignore-tlog=true \
  "localhost:5001/app@${FAKE_DIGEST}" || echo "vérification échouée (attendu)"
# Vérifier que la signature est stockée dans le registre
curl -sS http://127.0.0.1:5001/v2/app/tags/list; echo
```

Pour tester une identité différente, générez une seconde paire, signez une autre image dans le registre local, puis vérifiez-la avec la première clé publique : la vérification doit échouer.

```bash
mkdir -p /tmp/cosign-lab2
(cd /tmp/cosign-lab2 && cosign generate-key-pair)
docker tag nginxinc/nginx-unprivileged:1.27-alpine localhost:5001/other:1.0.0
docker push localhost:5001/other:1.0.0
OTHER=$(docker inspect --format='{{index .RepoDigests 0}}' localhost:5001/other:1.0.0 | sed 's/.*@//')
echo "OTHER=$OTHER"
cosign sign --yes --key /tmp/cosign-lab2/cosign.key --allow-insecure-registry --tlog-upload=false \
  "localhost:5001/other@${OTHER}"
cosign verify --key /tmp/cosign-lab/cosign.pub --allow-insecure-registry --insecure-ignore-tlog=true \
  "localhost:5001/other@${OTHER}" || echo "identité différente rejetée (attendu)"
```

En production, ne stockez jamais la clé privée dans Git ; utilisez KMS/HSM ou keyless avec une identité OIDC et des contraintes strictes (`--certificate-identity`, `--certificate-oidc-issuer`).

### Étape 5 — Politique Kyverno : digest, registre et signature

Créez une politique limitée au namespace `supply-lab` (ne l'appliquez pas à `kube-system`). Le mode initial est `Audit`, pour observer avant de bloquer :

```bash
kubectl apply -f - <<EOF
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: supply-chain-baseline
spec:
  background: false
  rules:
  - name: allowed-registry-and-digest
    match:
      any:
      - resources:
          kinds: ["Pod"]
          namespaces: ["supply-lab"]
    validate:
      failureAction: Audit
      message: "Image depuis kind-registry:5000, référencée par digest sha256."
      pattern:
        spec:
          containers:
          - image: "kind-registry:5000/*@sha256:*"
  - name: verify-signature
    match:
      any:
      - resources:
          kinds: ["Pod"]
          namespaces: ["supply-lab"]
    verifyImages:
    - imageReferences: ["kind-registry:5000/*"]
      failureAction: Audit
      imageRegistryCredentials:
        allowInsecureRegistry: true
      attestors:
      - entries:
        - keys:
            publicKeys: |-
$(sed 's/^/              /' /tmp/cosign-lab/cosign.pub)
            rekor:
              ignoreTlog: true
EOF
kubectl get clusterpolicy supply-chain-baseline -o yaml | head -80
```

Cette syntaxe `failureAction` par règle est la forme actuelle (Kyverno ≥ 1.13) ; sur une version plus ancienne, remplacez-la par `spec.validationFailureAction: Audit`. Si l'API refuse la politique, lisez le message (le schéma `verifyImages` et `imageRegistryCredentials` varie selon la version de Kyverno) et adaptez les champs selon le CRD installé. `rekor.ignoreTlog: true` est nécessaire ici car la signature a été produite avec `--tlog-upload=false`. À partir de Kyverno 1.19, `ClusterPolicy` (`kyverno.io/v1`) est déprécié au profit des politiques CEL (`ValidatingPolicy`, `ImageValidatingPolicy`) : vérifiez la version du chart et adaptez le schéma si `ClusterPolicy` n'est plus accepté. Vérifiez que la politique est `Ready` :

```bash
kubectl get clusterpolicy
kubectl -n kyverno logs deploy/kyverno-admission-controller --tail=40 2>/dev/null || kubectl -n kyverno logs deploy/kyverno-admission-controller -c kyverno --tail=40
```

Testez un Pod avec une image non signée **par digest** : en `Audit`, il doit être créé et un rapport doit signaler l'échec de vérification. Récupérez le digest non signé avant signature (ou créez une seconde image non signée dans un autre dépôt) :

```bash
docker tag nginxinc/nginx-unprivileged:1.27-alpine localhost:5001/unsigned:1.0.0
docker push localhost:5001/unsigned:1.0.0
UNSIGNED=$(docker inspect --format='{{index .RepoDigests 0}}' localhost:5001/unsigned:1.0.0 | sed 's/.*@//')
kubectl -n supply-lab run unsigned --image="kind-registry:5000/unsigned@${UNSIGNED}" --restart=Never || true
kubectl -n supply-lab get policyreport,clusterpolicyreport -A 2>/dev/null | head -20
kubectl -n supply-lab describe policyreport 2>/dev/null | head -60
```

Passez la politique en `Enforce` et testez les trois cas : image non signée, image par tag, registre non autorisé :

```bash
kubectl patch clusterpolicy supply-chain-baseline --type=json -p='[
  {"op":"replace","path":"/spec/rules/0/validate/failureAction","value":"Enforce"},
  {"op":"replace","path":"/spec/rules/1/verifyImages/0/failureAction","value":"Enforce"}
]'
kubectl get clusterpolicy supply-chain-baseline \
  -o jsonpath='{.spec.rules[0].validate.failureAction}{" / "}{.spec.rules[1].verifyImages[0].failureAction}{"\n"}'
kubectl -n supply-lab delete pod unsigned --ignore-not-found
kubectl -n supply-lab run unsigned --image="kind-registry:5000/unsigned@${UNSIGNED}" --restart=Never || echo "refusé (attendu : non signé)"
kubectl -n supply-lab run latest-tag --image=kind-registry:5000/app:1.0.0 --restart=Never || echo "refusé (attendu : pas de digest)"
kubectl -n supply-lab run wrong-registry --image=docker.io/library/nginx:latest --restart=Never || echo "refusé (attendu : registre non autorisé)"
```

Enfin, testez l'image signée par digest avec le manifeste durci. Remplacez `good` par un nom neuf pour qu'il soit admis par la politique :

```bash
kubectl apply -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: signed-good
  namespace: supply-lab
spec:
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 101
    runAsGroup: 101
    fsGroup: 101
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: kind-registry:5000/app@${DIGEST}
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    resources:
      requests: { cpu: "50m", memory: "64Mi" }
      limits: { cpu: "250m", memory: "128Mi" }
    volumeMounts:
    - name: tmp
      mountPath: /tmp
    - name: cache
      mountPath: /var/cache/nginx
    - name: run
      mountPath: /var/run
  volumes:
  - name: tmp
    emptyDir: {}
  - name: cache
    emptyDir: {}
  - name: run
    emptyDir: {}
EOF
kubectl -n supply-lab get pod signed-good
kubectl -n supply-lab describe pod signed-good | tail -20
```

Si l'image signée est refusée, vérifiez que Kyverno résout `kind-registry:5000` (CoreDNS), que le registre est joignable depuis le Pod Kyverno et que `allowInsecureRegistry` est accepté par votre version. Testez la résolution depuis un Pod :

```bash
kubectl -n supply-lab run nettest2 --rm --restart=Never --image=busybox:1.36 \
  --command -- sh -c 'nslookup kind-registry; wget -qO- http://kind-registry:5000/v2/ || true'
```

### Étape 6 — Refuser les registres non autorisés

La règle `allowed-registry-and-digest` couvre déjà le registre autorisé. Pour isoler le contrôle de registre, créez un namespace `registry-lab` (hors de la première politique) et une politique séparée en `Audit` puis en `Enforce` :

```bash
kubectl create ns registry-lab
kubectl apply -f - <<'EOF'
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: allowed-registries
spec:
  background: false
  rules:
  - name: only-kind-registry
    match:
      any:
      - resources:
          kinds: ["Pod"]
          namespaces: ["registry-lab"]
    validate:
      failureAction: Audit
      message: "Seul kind-registry:5000 est autorisé."
      pattern:
        spec:
          containers:
          - image: "kind-registry:5000/*"
EOF
kubectl -n registry-lab run wrong-registry-2 --image=docker.io/library/nginx:latest --restart=Never || true
kubectl patch clusterpolicy allowed-registries --type=json \
  -p='[{"op":"replace","path":"/spec/rules/0/validate/failureAction","value":"Enforce"}]'
kubectl -n registry-lab run wrong-registry-3 --image=docker.io/library/nginx:latest --restart=Never || echo "refusé (attendu)"
kubectl -n registry-lab run allowed-registry --image="kind-registry:5000/app@${DIGEST}" --restart=Never || true
```

Le Pod `allowed-registry` peut échouer au pull ou au scheduling pour d'autres raisons (image non signée, ressources, etc.) : l'important est que l'admission ne le refuse pas pour cause de registre. Pour éviter toute ambiguïté, supprimez la première politique le temps de ce test si elle s'applique encore à ce namespace, ou utilisez un namespace distinct comme ci-dessus. Nettoyez le Pod de test s'il a été créé : `kubectl -n registry-lab delete pod allowed-registry --ignore-not-found`.

### Étape 7 — Rapport et limites

Rédigez un rapport court (une page) avec :

- ce que chaque contrôle prouve : SBOM (inventaire, pas intégrité), signature (intégrité et identité du signataire), provenance (origine du build), admission (application de la politique) ;
- ce qu'il ne prouve pas : une image signée peut contenir du code malveillant si le build est compromis ; une SBOM non signée peut être falsifiée ; une clé volée permet de signer ; un webhook indisponible peut bloquer les créations ;
- les mesures : provenance SLSA, isolation du runner, KMS/HSM ou keyless, politique en `Audit` avant `Enforce`, exemptions limitées, HA du webhook, journalisation des décisions ;
- ce qui reste à faire en CI : scanner avant push, refuser les secrets, générer et signer la SBOM, signer l'image par digest, épingler les digests dans GitOps.

### Nettoyage

```bash
# Si vous conservez le cluster, restaurer CoreDNS après avoir retiré le bloc hosts :
# kubectl -n kube-system get cm coredns -o yaml > /tmp/coredns-with-hosts.yaml
# (éditez le fichier pour retirer le bloc hosts, puis)
# kubectl -n kube-system replace -f /tmp/coredns-with-hosts.yaml
# kubectl -n kube-system rollout restart deployment/coredns
kubectl -n kube-system get cm coredns -o yaml | grep -A4 'hosts {' || true
# Supprimer les politiques et le namespace
kubectl delete clusterpolicy supply-chain-baseline allowed-registries --ignore-not-found
kubectl delete ns supply-lab registry-lab --ignore-not-found
# Registre local et cluster
docker rm -f kind-registry || true
kind delete cluster --name cks-supply || true
# Pensez à retirer la ligne kind-registry ajoutée à /etc/hosts
```

### Critères de réussite

- [ ] Une image minimale non-root est produite ou identifiée, avec digest.
- [ ] Une SBOM est générée et exploitée pour rechercher des vulnérabilités.
- [ ] La signature est vérifiée avec une identité attendue, et une image modifiée est rejetée.
- [ ] Une politique d'admission bloque une image non signée ou non conforme.
- [ ] Vous savez expliquer les limites de ces contrôles.

## 5.7 Quiz

1. Pourquoi un tag `:latest` est-il dangereux dans un manifeste, et que proposez-vous à la place ?
2. À quoi sert une SBOM et pourquoi ne bloque-t-elle pas une attaque ?
3. Quelle différence entre signature et provenance ?
4. Pourquoi le mode keyless de cosign repose-t-il sur OIDC et quelles vérifications faut-il faire ?
5. Pourquoi une politique d'admission qui vérifie les signatures peut-elle bloquer le cluster en cas de panne du contrôleur ?
6. Quels contrôles empêchent une image d'un registre public non approuvé d'être exécutée ?
7. Pourquoi `kubesec` ou `kube-linter` ne suffisent-ils pas à sécuriser le cluster ?

<details>
<summary>Réponses</summary>

1. Un tag est mutable : le registre peut pointer vers une image différente à tout moment, sans changement de manifeste. Utilisez un digest `image@sha256:...` verrouillé, mis à jour par un pipeline contrôlé et signé.
2. La SBOM inventorie composants et versions pour l'inventaire, la réponse à incident et le scan de vulnérabilités. Elle ne prouve pas l'absence de code malveillant ni l'intégrité de l'image ; elle doit être signée/associée au digest et complétée par la signature et les contrôles d'admission.
3. La signature prouve que l'artefact a été signé par une identité (et que le digest n'a pas changé). La provenance décrit l'origine et le processus de build (dépôt, commit, workflow, builder) ; elle peut être signée et liée au niveau SLSA.
4. Keyless s'appuie sur une identité OIDC obturée par Sigstore (Fulcio/Rekor) pour signer à la place d'une clé statique. À la vérification, il faut exiger l'identité (`--certificate-identity`) et l'émetteur (`--certificate-oidc-issuer`) attendus, sinon n'importe quelle identité valide pourrait signer.
5. Si le webhook de vérification est indisponible et que `failurePolicy: Fail`, l'admission refuse les créations (souvent les Pods système aussi). Il faut HA, timeouts, mise en cache, et exemptions très contrôlées pour les composants système.
6. Une politique d'admission qui whitelist les registres (préfixe ou domaine), exigeant un digest et/ou une signature ; un miroir interne des images approuvées ; un pare-feu sortant des nœuds limité au registre ; la revue des manifestes.
7. Ce sont des analyses statiques de motifs : elles ne voient pas les vulnérabilités de l'image à l'exécution, les secrets dynamiques, les comportements runtime, les politiques réseau effectives, ni les erreurs d'admission. Elles doivent être combinées à l'admission, au scan d'images, à la signature, aux politiques réseau et au runtime security.
</details>
