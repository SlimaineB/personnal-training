# Module 2 — Cluster Hardening

**Durée** : 5 h · **Objectif** : maîtriser RBAC, les ServiceAccounts, les accès à l'API et le cycle de mise à niveau.
**Prérequis** : module 1, notions d'authentification et d'autorisation, TLS.

## 2.1 Le modèle d'accès à l'API

Toute requête vers le kube-apiserver suit trois étapes :

1. **Authentification** : qui est l'appelant ? Certificat client X.509, jeton de ServiceAccount, OIDC, jeton static, webhook.
2. **Autorisation** : a-t-il le droit ? Les modes courants sont `Node`, `RBAC` et `Webhook` ; `AlwaysAllow` ne doit pas être utilisé.
3. **Admission** : la requête est-elle valide et conforme aux politiques ? Mutating puis validating admission controllers (y compris les webhooks et les ValidatingAdmissionPolicies).

L'identité d'un utilisateur humain est un ensemble `username`, `uid`, `groups`. Un utilisateur n'est **pas** un objet Kubernetes : il vit dans les certificats ou l'IdP. Un ServiceAccount est un objet dans un namespace, et son jeton est monté dans le Pod (sauf si désactivé).

```bash
kubectl config view --minify
kubectl auth whoami
kubectl auth can-i --list
kubectl auth can-i --list --as=system:serviceaccount:app:default -n app
kubectl get clusterroles,roles -A | head
```

## 2.2 RBAC : principes et pièges

RBAC associe des **règles** (`apiGroups`, `resources`, `verbs`, `resourceNames`) à des **rôles** (`Role` limité au namespace, `ClusterRole` global/pour ressources cluster) via des **bindings** (`RoleBinding`, `ClusterRoleBinding`).

### Moindre privilège

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: app
rules:
- apiGroups: [""]
  resources: ["pods", "pods/log"]
  verbs: ["get", "list", "watch"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: app-pod-reader
  namespace: app
subjects:
- kind: ServiceAccount
  name: app
  namespace: app
roleRef:
  kind: Role
  name: pod-reader
  apiGroup: rbac.authorization.k8s.io
```

Points d'examen :

- Les noms de ressources sont **plural** (`pods`, `secrets`, `networkpolicies`) et les sous-ressources s'écrivent `pods/log`, `pods/exec`, `deployments/scale`.
- `*` dans `verbs`, `resources` ou `apiGroups` élargit beaucoup trop ; évitez-le.
- `get secrets` permet de lire **tous** les secrets du namespace ; `list secrets` aussi, et permet de découvrir les noms. Un accès à `secrets` doit être très restreint.
- `create pods` peut permettre de monter n'importe quel volume ou ServiceAccount, voire d'obtenir des privilèges : ce n'est pas un droit anodin. De même `create pods/exec`, `create pods/portforward`, `create serviceaccounts/token`, `impersonate`, `escalate`, `bind`.
- `RoleBinding` peut référencer un `ClusterRole` : les règles sont alors limitées au namespace du binding. `ClusterRoleBinding` est global.
- Les sujets peuvent être `User`, `Group` ou `ServiceAccount`. Un compte système `system:serviceaccount:<ns>:<name>` apparaît comme utilisateur pour l'audit.
- Les rôles agrégés (`aggregationRule`) combinent des rules ; vérifiez les contrôleurs qui modifient les rôles.
- Les groupes `system:authenticated`, `system:unauthenticated`, `system:serviceaccounts`, `system:masters` sont sensibles. Ne donnez jamais `system:masters` à une charge ou à un utilisateur applicatif.
- `kubectl auth can-i` sans `--as` teste l'identité courante ; avec `--as` et `--as-group`, il simule un utilisateur. Pour un ServiceAccount, utilisez `--as=system:serviceaccount:<ns>:<sa>`.

### Tester et auditer RBAC

```bash
# Tester des droits précis
kubectl auth can-i get secrets -n app --as=system:serviceaccount:app:app
kubectl auth can-i create pods/exec -n app --as=system:serviceaccount:app:app
# Lister les sujets d'un binding
kubectl get clusterrolebinding cluster-admin -o yaml
# Chercher des rights dangereux dans les ClusterRoleBindings
kubectl get clusterrolebindings -o json | jq -r '.items[] | select(.roleRef.name=="cluster-admin") | .subjects[]? | [.kind,.namespace,.name] | @tsv'
# Voir les règles d'un rôle
kubectl get clusterrole system:node-proxier -o yaml
kubectl explain role.rules
```

Pour un audit rapide, recherchez : `cluster-admin` lié à des utilisateurs ou à des ServiceAccounts applicatifs, `verbs: ["*"]` ou `resources: ["*"]`, accès `secrets`, `pods/exec`, `serviceaccounts/token`, `escalate`, `bind`, `impersonate`, `nodes/proxy`, `nodes` en écriture, `namespaces` en suppression. Réduisez ces droits ou justifiez-les.

> **À l'examen**
> Une tâche type : « le ServiceAccount X peut lire les secrets du namespace Y ; retirez-lui ce droit tout en lui laissant lire les Pods ». Modifiez le Role/RoleBinding, ne supprimez pas le ServiceAccount. Vérifiez avec `kubectl auth can-i --as=system:serviceaccount:...` et lisez les erreurs.

## 2.3 ServiceAccounts

Un ServiceAccount (SA) donne une identité aux Pods. Par défaut, le SA `default` existe dans chaque namespace et le jeton est monté automatiquement dans les Pods qui ne spécifient pas `serviceAccountName`.

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: app
  namespace: app
automountServiceAccountToken: false
---
apiVersion: v1
kind: Pod
metadata:
  name: web
  namespace: app
spec:
  serviceAccountName: app
  automountServiceAccountToken: false
  containers:
  - name: web
    image: registry.example/web:1.0.0
```

Bonnes pratiques :

- Créez un ServiceAccount dédié par charge et désactivez l'automount si l'application n'a pas besoin de l'API.
- Ne donnez aucun rôle au SA `default` ; utilisez-le uniquement comme identité sans droits si nécessaire.
- Utilisez des jetons projetés à audience et durée de vie courtes (`serviceAccountToken` volume, `audience`, `expirationSeconds`) ou l'authentification OIDC de charge pour les services externes.
- Ne partagez pas le même SA entre plusieurs applications de privilèges différents ; ne stockez pas de jeton de SA dans un Secret durable ou dans Git.
- `imagePullSecrets` est un Secret d'un autre type ; ne le confondez pas avec le jeton du SA.
- Auditez les SA avec `kubectl get serviceaccounts -A` et les rôles qui les lient.

```bash
kubectl -n app get sa
kubectl -n app get pod web -o jsonpath='{.spec.serviceAccountName} {.spec.automountServiceAccountToken}{"\n"}'
kubectl -n app exec web -- ls -l /var/run/secrets/kubernetes.io/serviceaccount 2>/dev/null
kubectl -n app get rolebindings,clusterrolebindings -o json | jq -r '.items[] | select(.subjects[]? | .kind=="ServiceAccount") | .metadata.name'
```

> **Piège**
> `automountServiceAccountToken: true` au niveau du Pod écrase `false` au niveau du SA. `automountServiceAccountToken: false` au niveau du Pod l'emporte sur le SA. Vérifiez les deux. Le jeton monté peut être utilisé pour appeler l'API si le RBAC ou le réseau le permet.

## 2.4 Restreindre l'accès à l'API

### Flags de l'apiserver

Dans `/etc/kubernetes/manifests/kube-apiserver.yaml` (kubeadm) ou le manifeste de votre distribution :

```text
--authorization-mode=Node,RBAC
--anonymous-auth=false
--tls-cert-file=...
--tls-private-key-file=...
--tls-min-version=VersionTLS12
--client-ca-file=...
--service-account-issuer=...
--service-account-signing-key-file=...
--service-account-key-file=...
--audit-policy-file=...
--audit-log-path=...
--enable-admission-plugins=NodeRestriction,...
```

Selon la version, certains flags changent. Vérifiez la commande réelle et les logs du composant. `--insecure-port` n'a plus lieu d'être dans les versions récentes : assurez-vous qu'aucun port HTTP en clair n'écoute.

```bash
sudo grep -n -- '--' /etc/kubernetes/manifests/kube-apiserver.yaml | head -40
sudo ss -lntp | grep -E '6443|8080|10250|2379|2380'
curl -sk https://127.0.0.1:6443/api
curl -sk https://127.0.0.1:6443/api -H "Authorization: Bearer <token>"
```

### Kubelet et contrôle de réseau

Le kubelet expose l'API sur 10250 (HTTPS) et éventuellement 10255 (HTTP read-only obsolète). Assurez :

- `authentication.x509.clientCAFile` configuré et `anonymous.enabled: false` ;
- `authorization.mode: Webhook` (et non `AlwaysAllow`) ;
- `readOnlyPort: 0` ;
- accès réseau limité au plan de contrôle et aux nœuds : filtrage pare-feu, NetworkPolicy ne s'applique pas aux ports de l'hôte.

```yaml
# /var/lib/kubelet/config.yaml (extrait)
authentication:
  anonymous:
    enabled: false
  x509:
    clientCAFile: /etc/kubernetes/pki/ca.crt
authorization:
  mode: Webhook
readOnlyPort: 0
```

Vérifiez aussi que l'apiserver n'est pas exposé à Internet : load balancer ou IP publique uniquement avec pare-feu, listes d'autorisation et authentification forte. Un accès direct au port 6443 depuis l'extérieur est un risque majeur.

### Kubeconfigs et identités humaines

- Ne partagez pas `admin.conf` ; utilisez des utilisateurs nominatifs via OIDC ou des certificats par personne.
- Les groupes dans les certificats (`O=...`) déterminent les droits : ne mettez pas un utilisateur dans `system:masters` par facilité.
- Utilisez `--kubeconfig` explicite ou des contextes séparés ; vérifiez `kubectl config current-context`.
- Les webhooks d'authentification et d'admission doivent être hautement disponibles ; un webhook en panne peut bloquer l'API ou les créations de Pods (selon `failurePolicy`). Sécurisez-les avec TLS et des timeouts adaptés.

## 2.5 Mises à niveau et vulnérabilités

Le CKS attend que vous sachiez planifier et exécuter une mise à niveau sans casser le cluster.

### Règles de version

- kubelet ne doit pas être plus récent que kube-apiserver ; les composants suivent une fenêtre de version (skew) documentée.
- Mettez à jour **un minor à la fois** : apiserver/contrôleurs d'abord, puis kubelet et kube-proxy sur les nœuds, puis les charges.
- Lisez les notes de version et les changements d'API dépréciées avant la montée ; sauvegardez etcd.
- Après mise à jour, vérifiez les composants, les Pods système, les certificats et les charges critiques.

```bash
# Versions
kubectl version --output=yaml
kubeadm version
kubelet --version
kubectl get nodes -o wide
# Plan de montée kubeadm (à vérifier avant d'exécuter)
sudo kubeadm upgrade plan
sudo kubeadm upgrade apply v1.37.x
# Sur chaque nœud de travail : drain, upgrade kubelet/kube-proxy, uncordon
kubectl drain node1 --ignore-daemonsets --delete-emptydir-data
sudo apt-get update && sudo apt-get install -y kubelet=1.37.x-1.1 kubeadm=1.37.x-1.1 kubectl=1.37.x-1.1
sudo kubeadm upgrade node
sudo systemctl daemon-reload && sudo systemctl restart kubelet
kubectl uncordon node1
```

Les commandes de paquets varient selon la distribution ; ne recopiez pas une version sans vérifier la disponibilité. Sauvegardez etcd avant toute montée (`etcdctl snapshot save`), testez la restauration sur un lab.

### Vulnérabilités et réponse

- Surveillez les avis de sécurité Kubernetes/CNCF et les CVE des composants (CNI, ingress, runtime, images).
- Utilisez des versions supportées, appliquez les correctifs, retirez les fonctionnalités dépréciées.
- Scannez les images et les configurations (`trivy`, `kube-bench`, `kubectl auth can-i`), priorisez les vulnérabilités exploitables et les privilèges.
- Désactivez les fonctionnalités dangereuses inutiles : API dépréciées, `hostPath`, `hostNetwork`, `hostPID`, `privileged`, admission controllers non nécessaires, anonymous auth.
- En cas de compromission : isolez le nœud/Pod (cordon, drain, NetworkPolicy, quarantine), révoquez les identités (jetons, certificats, secrets), conservez les preuves (logs, audit, images, processus), puis remédiez et reconstruisez.

## 2.6 TP 2 — Durcir les identités et l'API

**Objectif** : réduire les droits et vérifier les accès.
**Durée** : 2 h. **Lab** : cluster kind/k3s avec accès admin, `kubectl`, `jq`, `curl`, `openssl`, `docker` (pour les nœuds kind). Réutilisez le cluster du TP 1 ou créez-en un nouveau avec Calico.

### Préparation

Vérifiez le contexte et créez le namespace de travail :

```bash
kubectl config current-context
kubectl get nodes -o wide
kubectl create ns rbac-lab
```

Créez le ServiceAccount `reader` et le Role initial. Le Role sépare les droits sur les Pods et sur leurs logs :

```bash
kubectl -n rbac-lab create sa reader
kubectl apply -f - <<'EOF'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: pod-reader
  namespace: rbac-lab
rules:
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list", "watch"]
- apiGroups: [""]
  resources: ["pods/log"]
  verbs: ["get"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: reader-pod-reader
  namespace: rbac-lab
subjects:
- kind: ServiceAccount
  name: reader
  namespace: rbac-lab
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: pod-reader
EOF
kubectl -n rbac-lab get sa,role,rolebinding
```

### Étape 1 — Vérifier les droits avec `auth can-i`

Testez les permissions autorisées, les permissions refusées et l'absence de portée hors namespace :

```bash
AS=system:serviceaccount:rbac-lab:reader
for verb_res in \
  "list pods" \
  "get pods" \
  "get pods/log" \
  "create pods" \
  "delete pods" \
  "get secrets" \
  "list secrets" \
  "get configmaps"; do
  printf '%-18s -> ' "$verb_res"
  kubectl auth can-i $verb_res -n rbac-lab --as="$AS"
done
kubectl auth can-i list pods -n default --as="$AS"
kubectl auth can-i list pods --all-namespaces --as="$AS"
```

Attendu : `yes` pour `list/get pods` et `get pods/log`, `no` pour les autres, et `no` hors de `rbac-lab` (sauf réponse spécifique liée aux droits cluster-scoped). Vérifiez aussi que le SA n'a aucun droit par défaut hors du namespace :

```bash
kubectl auth can-i --list -n rbac-lab --as="$AS"
```

### Étape 2 — Prouver l'accès réel à un Secret, puis le retirer

Créez un Secret et un Pod client qui utilise `serviceAccountName: reader` et son jeton monté :

```bash
kubectl -n rbac-lab create secret generic db --from-literal=password='lab-only-password'
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: api-client
  namespace: rbac-lab
spec:
  serviceAccountName: reader
  containers:
  - name: curl
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
EOF
kubectl -n rbac-lab wait --for=condition=Ready pod/api-client --timeout=90s
```

Définissez une commande de test réutilisable qui appelle l'API avec le jeton du Pod :

```bash
API_TEST='TOKEN=$(cat /var/run/secrets/kubernetes.io/serviceaccount/token); \
CA=/var/run/secrets/kubernetes.io/serviceaccount/ca.crt; \
curl -sS --cacert "$CA" -o /tmp/out -w "HTTP %{http_code}\n" \
  -H "Authorization: Bearer $TOKEN" \
  https://kubernetes.default.svc/api/v1/namespaces/rbac-lab/secrets/db; \
head -c 300 /tmp/out; echo'
```

Avant d'ajouter le droit, la lecture doit être refusée :

```bash
kubectl -n rbac-lab exec api-client -- sh -c "$API_TEST"
```

Attendu : `HTTP 403`. Ajoutez un Role et un RoleBinding limités au Secret `db` :

```bash
kubectl -n rbac-lab create role secret-reader --verb=get --resource=secrets --resource-name=db
kubectl -n rbac-lab create rolebinding reader-secret-reader \
  --role=secret-reader --serviceaccount=rbac-lab:reader
kubectl auth can-i get secret/db -n rbac-lab --as="$AS"
kubectl auth can-i list secrets -n rbac-lab --as="$AS"
kubectl -n rbac-lab exec api-client -- sh -c "$API_TEST"
```

Attendu : `yes` pour `get secret/db`, `no` pour `list secrets`, et `HTTP 200` avec le JSON du Secret (`data.password` en base64). Retirez maintenant la liaison et le rôle :

```bash
kubectl -n rbac-lab delete rolebinding reader-secret-reader
kubectl -n rbac-lab delete role secret-reader
kubectl auth can-i get secret/db -n rbac-lab --as="$AS"
kubectl -n rbac-lab exec api-client -- sh -c "$API_TEST"
```

Attendu : `no` et `HTTP 403` immédiatement, sans recréer le jeton : RBAC est évalué à chaque requête. Expliquez pourquoi `list secrets` est plus dangereux que `get` sur un nom précis : lister renvoie tous les Secrets du namespace (donc tous leurs contenus), et `resourceNames` ne restreint pas `list`/`watch` de la même manière.

### Étape 3 — Automount des jetons et précédence

Créez un Pod avec `automountServiceAccountToken: false` :

```bash
cat > /tmp/no-token.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: no-token
  namespace: rbac-lab
spec:
  serviceAccountName: reader
  automountServiceAccountToken: false
  containers:
  - name: app
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
EOF
kubectl apply -f /tmp/no-token.yaml
kubectl -n rbac-lab wait --for=condition=Ready pod/no-token --timeout=90s
kubectl -n rbac-lab exec no-token -- sh -c \
  'test -f /var/run/secrets/kubernetes.io/serviceaccount/token && echo TOKEN_PRESENT || echo NO_TOKEN'
```

Attendu : `NO_TOKEN`. Désactivez maintenant l'automount au niveau du ServiceAccount, puis créez deux Pods pour démontrer la précédence :

```bash
kubectl -n rbac-lab patch sa reader -p '{"automountServiceAccountToken": false}'
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: auto-from-sa
  namespace: rbac-lab
spec:
  serviceAccountName: reader
  containers:
  - name: app
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
---
apiVersion: v1
kind: Pod
metadata:
  name: override-pod
  namespace: rbac-lab
spec:
  serviceAccountName: reader
  automountServiceAccountToken: true
  containers:
  - name: app
    image: curlimages/curl:8.10.1
    command: ["sh", "-c", "sleep 3600"]
EOF
kubectl -n rbac-lab wait --for=condition=Ready pod/auto-from-sa pod/override-pod --timeout=90s
for p in auto-from-sa override-pod; do
  printf '%s: ' "$p"
  kubectl -n rbac-lab exec "$p" -- sh -c \
    'test -f /var/run/secrets/kubernetes.io/serviceaccount/token && echo TOKEN_PRESENT || echo NO_TOKEN'
done
```

Attendu : `NO_TOKEN` pour `auto-from-sa` (le SA désactive), `TOKEN_PRESENT` pour `override-pod` (le Pod active explicitement, sa valeur est prioritaire). Rétablissez le SA à la fin de l'étape :

```bash
kubectl -n rbac-lab patch sa reader --type=json -p='[{"op":"remove","path":"/automountServiceAccountToken"}]'
```

### Étape 4 — Inventorier les `cluster-admin`

Recherchez toutes les liaisons `cluster-admin`, puis isolez celles qui ne concernent pas les composants système :

```bash
kubectl get clusterrolebindings -o json | jq -r '
  .items[] | select(.roleRef.name=="cluster-admin") |
  [.metadata.name,
   ((.subjects // []) | map(.kind + ":" + (.namespace // "-") + ":" + .name) | join(","))]
  | @tsv' | tee /tmp/cluster-admin-bindings.tsv
```

Inspectez les liaisons non système et leurs sujets :

```bash
kubectl get clusterrolebindings -o yaml | grep -B3 -A8 'name: cluster-admin' | head -80
kubectl describe clusterrolebinding <nom-de-liaison>
```

Notez trois sujets non indispensables (utilisateurs, groupes ou ServiceAccounts) et proposez pour chacun un rôle plus étroit. Exemple de Role de déploiement limité à un namespace, à créer uniquement si un tel besoin existe :

```bash
kubectl apply -f - <<'EOF'
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: ci-deployer
  namespace: rbac-lab
rules:
- apiGroups: ["apps"]
  resources: ["deployments"]
  verbs: ["get", "list", "watch", "create", "update", "patch"]
- apiGroups: [""]
  resources: ["pods"]
  verbs: ["get", "list", "watch"]
EOF
```

Ne supprimez pas les liaisons système tant que vous n'avez pas identifié leur rôle (elles peuvent maintenir le cluster opérationnel). Ne modifiez jamais la liaison `cluster-admin` du compte avec lequel vous travaillez sans avoir un compte de secours.

### Étape 5 — Flags de l'apiserver, kubelet et accès anonyme

Inspectez les flags de l'apiserver (cluster kind ; sur kubeadm, remplacez `docker exec` par `sudo` sur le nœud) :

```bash
NODE_CP=cks-control-plane
docker exec "$NODE_CP" grep -nE 'anonymous-auth|authorization-mode|profiling|secure-port' \
  /etc/kubernetes/manifests/kube-apiserver.yaml
kubectl -n kube-system get pod -l component=kube-apiserver -o wide
```

Inspectez la configuration du kubelet sur un nœud :

```bash
NODE=cks-worker
NODE_IP=$(kubectl get node "$NODE" -o jsonpath='{.status.addresses[?(@.type=="InternalIP")].address}')
echo "NODE_IP=$NODE_IP"
docker exec "$NODE" sh -c "grep -nE 'readOnlyPort|anonymous|authorization|mode:' /var/lib/kubelet/config.yaml; \
  grep -nE 'read-only-port|anonymous-auth|authorization-mode' /var/lib/kubelet/kubeadm-flags.env 2>/dev/null || true"
kubectl -n kube-system get cm kubelet-config -o yaml | grep -nE 'readOnlyPort|anonymous|mode:' | head -30
```

Testez l'accès non authentifié à l'API et les ports du kubelet :

```bash
API_SERVER=$(kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}')
echo "API_SERVER=$API_SERVER"
curl -sk -o /dev/null -w 'API sans jeton: HTTP %{http_code}\n' "$API_SERVER/api"
curl -sk -o /dev/null -w 'API /version sans jeton: HTTP %{http_code}\n' "$API_SERVER/version"
curl -sS --max-time 3 -o /tmp/k10255.out -w '10255: HTTP %{http_code}\n' "http://$NODE_IP:10255/pods" \
  || echo "10255 fermé (attendu)"
curl -sk --max-time 3 -o /tmp/k10250.out -w '10250: HTTP %{http_code}\n' "https://$NODE_IP:10250/pods" \
  || echo "10250 injoignable"
head -c 200 /tmp/k10250.out; echo
```

Attendu : `401`/`403` sur `/api` sans jeton, port `10255` fermé ou refusé, port `10250` en `401`/`403` sans jeton. Selon la version et la configuration, `/version` peut rester public : vérifiez surtout qu'aucune ressource n'est lisible anonymement (`kubectl auth can-i list pods --as=system:anonymous -n default` → `no`). Un `200` sur `/api` ou sur `10255` est une anomalie.

Si une anomalie est confirmée, corrigez-la avec sauvegarde. Pour l'apiserver, éditez le manifeste statique après copie :

```bash
docker exec "$NODE_CP" cp /etc/kubernetes/manifests/kube-apiserver.yaml /root/kube-apiserver.yaml.bak
# Vérifiez la présence de --anonymous-auth=false et d'un mode d'autorisation incluant RBAC/Node
docker exec "$NODE_CP" grep -nE 'anonymous-auth|authorization-mode' /etc/kubernetes/manifests/kube-apiserver.yaml
# Si nécessaire, éditez le manifeste (vi/nano dans le conteneur, ou docker cp vers l'hôte puis retour)
```

Pour le kubelet, copiez la configuration sur l'hôte, éditez-la, renvoyez-la et redémarrez :

```bash
docker cp "$NODE":/var/lib/kubelet/config.yaml /tmp/kubelet-config.yaml
# Éditez /tmp/kubelet-config.yaml : readOnlyPort: 0, authentication.anonymous.enabled: false, authorization.mode: Webhook
docker cp /tmp/kubelet-config.yaml "$NODE":/var/lib/kubelet/config.yaml
docker exec "$NODE" systemctl restart kubelet
docker exec "$NODE" systemctl is-active kubelet
kubectl wait --for=condition=Ready node/"$NODE" --timeout=120s
kubectl get nodes
```

Extrait attendu dans la configuration kubelet :

```yaml
readOnlyPort: 0
authentication:
  anonymous:
    enabled: false
  webhook:
    enabled: true
authorization:
  mode: Webhook
```

Après redémarrage, refaites les tests `curl` ci-dessus. Si l'apiserver ne revient pas, restaurez le manifeste depuis `/root/kube-apiserver.yaml.bak` ; si le nœud ne revient pas `Ready`, inspectez `docker exec "$NODE" journalctl -u kubelet --no-pager | tail -80`.

### Étape 6 — Simulation de montée de version et sauvegarde etcd

Sauvegardez etcd avant toute manipulation. Localisez le Pod etcd, puis exécutez le snapshot dans le conteneur etcd :

```bash
ETCD_POD=$(kubectl -n kube-system get pods -l component=etcd -o jsonpath='{.items[0].metadata.name}')
echo "$ETCD_POD"
kubectl -n kube-system exec "$ETCD_POD" -- sh -c 'export ETCDCTL_API=3; \
  etcdctl --endpoints=https://127.0.0.1:2379 \
    --cacert=/etc/kubernetes/pki/etcd/ca.crt \
    --cert=/etc/kubernetes/pki/etcd/server.crt \
    --key=/etc/kubernetes/pki/etcd/server.key \
    snapshot save /var/lib/etcd/cks-snapshot.db && \
  etcdctl --endpoints=https://127.0.0.1:2379 \
    --cacert=/etc/kubernetes/pki/etcd/ca.crt \
    --cert=/etc/kubernetes/pki/etcd/server.crt \
    --key=/etc/kubernetes/pki/etcd/server.key \
    snapshot status /var/lib/etcd/cks-snapshot.db --write-out=table'
kubectl -n kube-system exec "$ETCD_POD" -- ls -lh /var/lib/etcd/cks-snapshot.db
docker exec "$NODE_CP" df -h /var/lib/etcd
```

Attendu : snapshot sauvegardé et statut `db size`, `keys`, `revision` affiché. Copiez-le hors du nœud pour un vrai laboratoire : `docker cp "$NODE_CP":/var/lib/etcd/cks-snapshot.db /tmp/cks-snapshot.db` (ou `kubectl cp` si le chemin est accessible).

Lisez le plan de montée de version (ne l'appliquez pas sur kind) :

```bash
docker exec "$NODE_CP" kubeadm upgrade plan 2>&1 | tee /tmp/upgrade-plan.txt | head -80
```

Simulez l'évacuation d'un nœud worker (vérifiez d'abord qu'il ne porte pas de charge critique) :

```bash
kubectl get pods -A -o wide --field-selector spec.nodeName="$NODE"
kubectl drain "$NODE" --ignore-daemonsets --delete-emptydir-data --force
kubectl get nodes
kubectl get pods -A -o wide --field-selector spec.nodeName="$NODE"
kubectl uncordon "$NODE"
kubectl get nodes
```

Sur un cluster kubeadm réel, l'ordre est : sauvegarde etcd et manifestes, `kubeadm upgrade plan`, mise à jour du plan de contrôle (`kubeadm upgrade apply v1.37.x`), mise à jour des paquets `kubelet`/`kubectl` et redémarrage du kubelet sur le plan de contrôle, puis pour chaque worker : `drain`, `kubeadm upgrade node`, mise à jour des paquets kubelet, redémarrage du kubelet, `uncordon`. Vérifiez les versions avec `kubectl version --short` (ou `kubectl version`) et `kubeadm version` à chaque étape. N'exécutez pas ces commandes de mise à niveau sur kind ou sur un cluster managé.

### Nettoyage

```bash
kubectl delete ns rbac-lab --ignore-not-found
kubectl delete job kube-bench -n default --ignore-not-found
```

### Critères de réussite

- [ ] Les droits sont testés avec `kubectl auth can-i --as=...`.
- [ ] Un Secret n'est plus lisible après retrait du droit.
- [ ] Le jeton de SA est absent quand l'automount est désactivé et la précédence est expliquée.
- [ ] Les flags dangereux de l'API/kubelet sont identifiés et testés.
- [ ] Vous savez ordonner une montée de version et sauvegarder etcd.

## 2.7 Quiz

1. Pourquoi `create pods` est-il un droit dangereux, même sans accès aux Secrets ?
2. Quelle différence entre `RoleBinding` vers un `ClusterRole` et `ClusterRoleBinding` ?
3. Comment simuler les droits d'un ServiceAccount avec `kubectl` ?
4. Pourquoi le SA `default` ne doit-il pas avoir de rôles ?
5. Quels flags de l'apiserver empêchent l'accès anonyme et l'autorisation trop permissive ?
6. Pourquoi le kubelet en mode `AlwaysAllow` est-il critique ?
7. Que faut-il vérifier avant et après une montée de version Kubernetes ?

<details>
<summary>Réponses</summary>

1. Un Pod peut monter des volumes, utiliser un ServiceAccount, `hostPath`, `hostNetwork`, ou exécuter une image qui appelle l'API avec le jeton monté ; selon les admissions, cela peut mener à l'évasion ou à l'élévation de privilèges. Un droit `create pods` doit être traité comme sensible.
2. Un `RoleBinding` vers un `ClusterRole` accorde les rules du ClusterRole **dans le namespace** du binding. Un `ClusterRoleBinding` accorde les règles au niveau du cluster à tous les namespaces et aux ressources cluster-scoped.
3. `kubectl auth can-i <verbe> <ressource> -n <ns> --as=system:serviceaccount:<ns>:<sa>` ; `--list` pour la liste.
4. Le SA `default` est monté par défaut dans de nombreux Pods ; lui donner des droits élargit la surface à toutes les charges qui ne spécifient pas de SA. Utilisez des SA dédiés et sans droits par défaut.
5. `--anonymous-auth=false` et `--authorization-mode=Node,RBAC` (ou mieux, sans `AlwaysAllow`) ; `--insecure-port` doit être absent/désactivé.
6. Le kubelet peut exécuter des Pods, lire des Secrets montés, exposer des logs ; `AlwaysAllow` permet à quiconque atteint le port 10250 (ou 10255) d'agir sans authentification. Utilisez `Webhook` + TLS, et `readOnlyPort: 0`.
7. Avant : sauvegarde etcd, compatibilité des versions, notes de version, état des composants et charges. Après : versions des composants, Pods système, certificats, santé des nœuds et des charges critiques, et absence de régression d'API.
</details>
