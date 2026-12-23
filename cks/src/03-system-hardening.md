# Module 3 — System Hardening

**Durée** : 4 h · **Objectif** : réduire la surface d'attaque des nœuds et des Pods : hôte minimal, identités, réseau, AppArmor, seccomp et capabilities.
**Prérequis** : modules 1 et 2, Linux (systemd, permissions, noyau).

## 3.1 Réduire l'empreinte de l'hôte

Un nœud Kubernetes est une machine Linux complète : tout service, paquet setuid, port ouvert ou compte privilégié est une surface d'attaque si le conteneur s'échappe ou si un attaquant obtient un accès SSH.

### Inventaire

```bash
# Système et noyau
uname -a
cat /etc/os-release
systemctl list-units --type=service --state=running
ss -lntup
# Paquets et services inutiles (exemples ; ne désinstallez pas sans vérifier)
apt-mark showmanual | head
systemctl list-unit-files --state=enabled
# Comptes et privilèges
getent passwd | awk -F: '$3==0 {print}'
sudo -l -U <user>
find / -perm -4000 -type f 2>/dev/null
# Modules noyau et sécurité
lsmod | head
sysctl kernel.kptr_restrict kernel.dmesg_restrict kernel.unprivileged_userns_clone 2>/dev/null
aa-status 2>/dev/null || true
```

Actions : image de nœud minimale (Talos, Flatcar, Bottlerocket ou distribution durcie), désactivation des services non nécessaires, désinstallation des outils de compilation/débogage sur les nœuds de production, mises à jour de sécurité, pare-feu hôte, SSH par clé uniquement avec accès restreint et audit, désactivation de l'authentification par mot de passe, bannissement des comptes inutiles.

### Identité et moindre privilège sur l'hôte

- Un compte par administrateur, pas de compte partagé ; `sudo` nominatif et journalisé.
- Clés SSH avec phrase de passe et rotation ; `AllowUsers`/`AllowGroups`, `PermitRootLogin no`.
- Protégez les fichiers sensibles : `/etc/kubernetes/pki`, kubeconfigs, clés SSH, configurations de chiffrement, journaux d'audit.
- Restreignez l'accès au socket du runtime (`/run/containerd/containerd.sock`) : il équivaut à un accès root sur le nœud. Ne le montez jamais dans un Pod sauf cas exceptionnel.
- Ne montez pas `/var/run/docker.sock` ou le socket CRI dans un conteneur : c'est une évasion triviale.

### Réseau de l'hôte

- Fermez les ports non nécessaires (SSH restreint, kubelet 10250 réservé au plan de contrôle, etcd 2379/2380 uniquement entre membres).
- Utilisez nftables/iptables avec une politique par défaut `DROP`, puis autorisez explicitement.
- Désactivez les interfaces et services d'administration inutilisés ; segmentez le réseau de management.
- Protégez le service de métadonnées cloud : IMDSv2 obligatoire, hop limit 1, ou blocage depuis les Pods (NetworkPolicy + configuration réseau). Un Pod qui atteint `169.254.169.254` peut obtenir des credentials du nœud.
- Attention à `hostNetwork`, `hostPort`, `NodePort` et aux LoadBalancer : ils exposent le nœud ou les Pods au-delà du cluster.

## 3.2 AppArmor

AppArmor est un module LSM qui restreint les opérations d'un processus (fichiers, capabilities, réseau, montages). Dans Kubernetes, on charge un profil sur le nœud et on le référence dans le `securityContext` du conteneur via `appArmorProfile` (API stable selon version) ou l'ancienne annotation `container.apparmor.security.beta.kubernetes.io/<container>: localhost/<profil>`.

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: app
spec:
  securityContext:
    appArmorProfile:
      type: Localhost
      localhostProfile: k8s-apparmor-example-deny-write
  containers:
  - name: app
    image: registry.example/app:1.0.0
```

Profils : `RuntimeDefault` (profil par défaut du runtime), `Localhost` (profil chargé sur le nœud), `Unconfined` (à éviter). Un profil `Localhost` doit exister sur **chaque** nœud où le Pod peut être schedulé ; sinon le Pod échoue ou est refusé par l'admission. Vérifiez :

```bash
sudo aa-status
sudo cat /etc/apparmor.d/<profil> | head -40
kubectl get pod app -o yaml | grep -A4 appArmor
```

Test de démonstration : un profil qui refuse l'écriture dans `/tmp` fait échouer `touch /tmp/x` dans le conteneur, tandis qu'un pod sans restriction réussit. Lisez les logs du noyau (`dmesg | grep -i apparmor`) pour les refus. En production, chargez les profils via l'image du nœud ou un DaemonSet, et maintenez-les à jour.

## 3.3 seccomp

seccomp filtre les appels système. Kubernetes propose `RuntimeDefault` (profil par défaut du runtime, recommandé), `Unconfined`, ou un profil `Localhost` défini par un fichier JSON sur le nœud (depuis `securityContext.seccompProfile`).

```yaml
securityContext:
  seccompProfile:
    type: RuntimeDefault
```

Un profil personnalisé peut autoriser une liste d'appels système et renvoyer `SCMP_ACT_ERRNO` pour les autres. Exemple minimal :

```json
{
  "defaultAction": "SCMP_ACT_ERRNO",
  "architectures": ["SCMP_ARCH_X86_64"],
  "syscalls": [
    { "names": ["read", "write", "exit", "exit_group", "futex", "brk", "mmap", "munmap", "openat", "close", "clock_gettime", "nanosleep"], "action": "SCMP_ACT_ALLOW" }
  ]
}
```

Un profil trop strict casse l'application : testez avec les journaux et les événements d'audit (`SCMP_ACT_LOG` en lab). Le profil par défaut du runtime bloque déjà de nombreux appels dangereux ; c'est le minimum attendu pour les Pods `restricted`. Vérifiez le profil effectif dans le Pod :

```bash
kubectl get pod app -o jsonpath='{.spec.securityContext.seccompProfile}{"\n"}'
kubectl exec app -- grep Seccomp /proc/self/status
kubectl exec app -- grep Cap /proc/self/status
```

> **À l'examen**
> Si un Pod échoue avec `failed to create task for container: ... seccomp`, le profil `Localhost` est absent ou invalide. Soit vous fournissez le profil sur le nœud, soit vous passez à `RuntimeDefault` si la tâche le permet. Lisez `describe pod` et les événements.

## 3.4 Capabilities et securityContext

Les conteneurs Linux ont par défaut un ensemble de capabilities (CHOWN, NET_RAW, etc.). Le moindre privilège consiste à :

- `runAsNonRoot: true` et `runAsUser` non nul ;
- `allowPrivilegeEscalation: false` ;
- `capabilities.drop: ["ALL"]`, puis `add` uniquement celles nécessaires (exemple : `NET_BIND_SERVICE` pour écouter sur un port < 1024, ou utiliser un port > 1024 pour l'éviter) ;
- `readOnlyRootFilesystem: true` avec des volumes `emptyDir` pour les chemins d'écriture nécessaires ;
- `hostNetwork`, `hostPID`, `hostIPC`, `privileged: true` interdits sauf exception ;
- `procMount: Default` (pas `Unmasked`), pas de volumes `hostPath` arbitraires ;
- `runAsGroup`, `fsGroup`, `supplementalGroups` adaptés.

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: hardened
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    fsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
    appArmorProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: registry.example/app@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    volumeMounts:
    - name: tmp
      mountPath: /tmp
  volumes:
  - name: tmp
    emptyDir: {}
```

Un conteneur `privileged: true` désactive la plupart des isolations (capabilities, seccomp, AppArmor, devices) : il doit être traité comme une compromission potentielle de l'hôte. Les Pods `hostPID` peuvent voir et signaler des processus de l'hôte ; `hostIPC` partage la mémoire inter-processus ; `hostNetwork` expose les sockets de l'hôte.

## 3.5 Outils d'analyse statique

Ils détectent les mauvaises configurations avant déploiement :

```bash
# Kubesec : score de sécurité d'un manifeste
kubesec scan pod.yaml
# KubeLinter : règles de bonnes pratiques
kube-linter lint manifests/
# kubectl-plugin ou kube-score ; trivy config
trivy config --severity HIGH,CRITICAL manifests/
# Vérifier les API dépréciées (pluto, kubent selon disponibilité)
```

Un manifeste doit être refusé s'il cumule : image `:latest` non digestée, `privileged`, `runAsUser: 0`, `allowPrivilegeEscalation` non false, absence de seccomp, capabilities non droppées, `hostPath`, limites manquantes, secrets en clair. Ces contrôles se complètent par Pod Security Standards et des politiques d'admission (module 4).

## 3.6 TP 3 — Durcir les nœuds et les Pods

**Objectif** : appliquer et prouver les contrôles système.
**Durée** : 2 h. **Lab** : cluster kind (nœuds accessibles via `docker`), `kubectl`, `curl`, `openssl`, `kubesec` et `kube-linter` installés, accès root dans les nœuds kind. Utilisez le cluster du TP 1 ou créez-en un.

### Préparation

Créez le namespace du TP et vérifiez le nœud de travail :

```bash
kubectl create ns system-lab
NODE=cks-worker
NODE_CP=cks-control-plane
docker ps --format '{{.Names}}' | grep cks
kubectl get node "$NODE" -o wide
docker exec "$NODE" uname -a
docker exec "$NODE" sh -c 'command -v apparmor_parser || true; command -v aa-status || true; grep -i apparmor /proc/filesystems || true; grep -i seccomp /proc/self/status || true'
```

Le nœud kind est un conteneur : les commandes `docker exec "$NODE" ...` simulent un accès root sur le nœud. Sur un cluster réel, remplacez-les par `sudo` sur le nœud.

### Étape 1 — Inventaire de l'hôte

Exécutez un inventaire complet des services, ports, comptes privilégiés et binaires setuid :

```bash
docker exec -i "$NODE" sh <<'EOF'
cat /etc/os-release
uname -r
systemctl list-units --type=service --state=running --no-pager
echo "--- ports en écoute"
ss -lntup
echo "--- comptes UID 0"
getent passwd | awk -F: '$3==0 {print $1 ":" $6 ":" $7}'
echo "--- fichiers setuid"
find / -xdev -perm -4000 -type f 2>/dev/null
echo "--- unités activées"
systemctl list-unit-files --state=enabled --no-pager | head -60
EOF
```

Notez au moins trois services ou paquets non nécessaires au lab (par exemple cups, avahi, bluetooth, serveurs de démo) **sans toucher** à kubelet, containerd, Calico/Cilium, kube-proxy, SSH, systemd-journald ni aux services de sécurité. Pour un candidat sûr, vérifiez son état avant de le désactiver :

```bash
docker exec "$NODE" systemctl is-active <service> || true
# Exemple de désactivation réversible, uniquement si le service est inutile :
# docker exec "$NODE" systemctl disable --now <service>
# Réactivation :
# docker exec "$NODE" systemctl enable --now <service>
```

Consignez le service, son état, sa justification et le retour arrière. Ne désactivez pas un service dont vous n'êtes pas sûr.

### Étape 2 — Kubelet : port en lecture seule et accès anonyme

Lisez la configuration effective du kubelet et les flags éventuels :

```bash
docker exec "$NODE" sh -c "cat /var/lib/kubelet/config.yaml"
docker exec "$NODE" sh -c "cat /var/lib/kubelet/kubeadm-flags.env 2>/dev/null || true"
docker exec "$NODE" ps -ef | grep '[k]ubelet'
NODE_IP=$(kubectl get node "$NODE" -o jsonpath='{.status.addresses[?(@.type=="InternalIP")].address}')
echo "NODE_IP=$NODE_IP"
```

Testez les ports 10250 (HTTPS, authentifié) et 10255 (HTTP, lecture seule, ne doit plus être exposé) :

```bash
curl -sk --max-time 3 -o /tmp/k10250.out -w '10250 sans jeton: HTTP %{http_code}\n' \
  "https://$NODE_IP:10250/pods" || echo "10250 injoignable"
head -c 250 /tmp/k10250.out; echo
curl -sS --max-time 3 -o /tmp/k10255.out -w '10255: HTTP %{http_code}\n' \
  "http://$NODE_IP:10255/pods" || echo "10255 fermé (attendu)"
head -c 250 /tmp/k10255.out 2>/dev/null; echo
```

Attendu : `401` ou `403` sur 10250 sans jeton, et échec de connexion sur 10255. Si 10255 répond `200`, ou si 10250 répond `200` sans authentification, corrigez la configuration. Cherchez les clés concernées :

```bash
docker exec "$NODE" sh -c "grep -nE 'readOnlyPort|anonymous|authorization' /var/lib/kubelet/config.yaml"
```

Sauvegardez, modifiez sur l'hôte puis renvoyez la configuration, et redémarrez le kubelet :

```bash
docker exec "$NODE" cp /var/lib/kubelet/config.yaml /root/kubelet-config.yaml.bak
docker cp "$NODE":/var/lib/kubelet/config.yaml /tmp/kubelet-config.yaml
# Éditez /tmp/kubelet-config.yaml pour obtenir au minimum :
# readOnlyPort: 0
# authentication:
#   anonymous:
#     enabled: false
#   webhook:
#     enabled: true
# authorization:
#   mode: Webhook
# Puis renvoyez et redémarrez :
docker cp /tmp/kubelet-config.yaml "$NODE":/var/lib/kubelet/config.yaml
docker exec "$NODE" systemctl restart kubelet
docker exec "$NODE" systemctl is-active kubelet
kubectl wait --for=condition=Ready node/"$NODE" --timeout=120s
kubectl get nodes
```

Après le redémarrage, refaites les deux `curl`. Si le nœud reste `NotReady`, lisez `docker exec "$NODE" journalctl -u kubelet --no-pager | tail -80` et restaurez la sauvegarde en cas de besoin :

```bash
docker exec "$NODE" cp /root/kubelet-config.yaml.bak /var/lib/kubelet/config.yaml
docker exec "$NODE" systemctl restart kubelet
```

### Étape 3 — Bloquer les métadonnées cloud depuis un Pod

Déployez un Pod de test avec `curl`, puis vérifiez le DNS et la destination IMDS avant la politique :

```bash
kubectl -n system-lab run probe --image=curlimages/curl:8.10.1 \
  --labels=app=probe --command -- sleep 3600
kubectl -n system-lab wait --for=condition=Ready pod/probe --timeout=90s
kubectl -n system-lab exec probe -- curl -sS --max-time 2 \
  http://169.254.169.254/latest/meta-data/ || echo "IMDS injoignable avant politique"
kubectl -n system-lab exec probe -- curl -skS --max-time 3 -o /dev/null \
  -w 'kubernetes API DNS: HTTP %{http_code}\n' https://kubernetes.default.svc
```

Appliquez une politique egress qui autorise tout sauf l'IP des métadonnées :

```bash
kubectl apply -f - <<'EOF'
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-all-except-imds
  namespace: system-lab
spec:
  podSelector: {}
  policyTypes: ["Egress"]
  egress:
  - to:
    - ipBlock:
        cidr: 0.0.0.0/0
        except:
        - 169.254.169.254/32
EOF
kubectl -n system-lab describe networkpolicy allow-all-except-imds
```

Refaites les tests après politique :

```bash
kubectl -n system-lab exec probe -- curl -sS --max-time 2 \
  http://169.254.169.254/latest/meta-data/ || echo "IMDS bloqué ou absent (attendu)"
kubectl -n system-lab exec probe -- curl -skS --max-time 3 -o /dev/null \
  -w 'kubernetes API DNS: HTTP %{http_code}\n' https://kubernetes.default.svc
```

> **Preuve**
> En lab sans service IMDS, le timeout avant/après ne prouve pas que la politique bloque : il indique seulement que rien ne répond. Pour une preuve réelle, faites le test dans un cluster cloud ou remplacez l'IP exclue par celle d'un serveur HTTP de test joignable depuis le Pod, vérifiez le timeout, puis remettez `169.254.169.254/32`. Expliquez la différence entre « pas de route/service » et « bloqué par politique ».

### Étape 4 — seccomp : comparer sans profil et `RuntimeDefault`

Déployez deux Pods identiques, l'un sans `seccompProfile`, l'autre avec `RuntimeDefault` :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: no-seccomp
  namespace: system-lab
spec:
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
---
apiVersion: v1
kind: Pod
metadata:
  name: seccomp-default
  namespace: system-lab
spec:
  securityContext:
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
EOF
kubectl -n system-lab wait --for=condition=Ready pod/no-seccomp pod/seccomp-default --timeout=90s
for p in no-seccomp seccomp-default; do
  echo "--- $p"
  kubectl -n system-lab exec "$p" -- sh -c 'grep -E "Seccomp|Cap(Eff|Prm|Bnd)" /proc/self/status'
  kubectl -n system-lab get pod "$p" -o jsonpath='{.spec.securityContext.seccompProfile.type}{"\n"}'
done
```

Attendu : `Seccomp: 2` (filtre) pour `seccomp-default`. Pour `no-seccomp`, la valeur dépend du runtime : `0` si `Unconfined`, parfois `2` si le runtime applique son profil par défaut. Expliquez la différence entre le default du runtime et une exigence explicite du manifeste. `CapEff` donne l'ensemble effectif des capabilities (comparaison à l'étape 5).

### Étape 5 — Capabilities et racine en lecture seule

Déployez un Pod sans restriction de capabilities et un Pod avec `drop: [ALL]`. Utilisez volontairement root pour le second afin d'isoler l'effet des capabilities (le test `runAsNonRoot` est traité séparément) :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: caps-default
  namespace: system-lab
spec:
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
---
apiVersion: v1
kind: Pod
metadata:
  name: caps-drop
  namespace: system-lab
spec:
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
    securityContext:
      allowPrivilegeEscalation: false
      capabilities:
        drop: ["ALL"]
EOF
kubectl -n system-lab wait --for=condition=Ready pod/caps-default pod/caps-drop --timeout=90s
TEST_CAPS='grep CapEff /proc/self/status; mkdir -p /tmp/t; touch /tmp/t/f; chown 1000:1000 /tmp/t/f && echo chown-ok || echo chown-denied'
for p in caps-default caps-drop; do
  echo "--- $p"
  kubectl -n system-lab exec "$p" -- sh -c "$TEST_CAPS"
done
```

Attendu : `CapEff` non nul et `chown-ok` pour `caps-default` ; `CapEff: 0000000000000000` (ou capabilities minimales) et `chown-denied` pour `caps-drop`. Un `chown` sur un fichier possédé par root échoue sans `CAP_CHOWN`. Ajoutez maintenant un Pod durci avec `runAsNonRoot`, seccomp, capabilities drop et racine en lecture seule, avec un `emptyDir` pour `/tmp` :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: ro-root
  namespace: system-lab
spec:
  securityContext:
    runAsNonRoot: true
    runAsUser: 10001
    runAsGroup: 10001
    fsGroup: 10001
    seccompProfile:
      type: RuntimeDefault
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
    securityContext:
      allowPrivilegeEscalation: false
      readOnlyRootFilesystem: true
      capabilities:
        drop: ["ALL"]
    volumeMounts:
    - name: tmp
      mountPath: /tmp
  volumes:
  - name: tmp
    emptyDir: {}
EOF
kubectl -n system-lab wait --for=condition=Ready pod/ro-root --timeout=90s
kubectl -n system-lab exec ro-root -- sh -c 'id; touch /tmp/ok && echo tmp-writable; touch /x && echo root-writable || echo root-readonly'
```

Attendu : `uid=10001`, `tmp-writable`, `root-readonly`. Si `/tmp` échoue, vérifiez que le volume est bien monté et que `fsGroup` correspond à l'UID. Testez ensuite un Pod sans le volume `emptyDir` pour constater l'échec d'écriture dans `/tmp`.

### Étape 6 — AppArmor avec profil `Localhost`

Vérifiez d'abord les capacités du nœud (AppArmor peut être indisponible ou non outillé dans kind) :

```bash
docker exec "$NODE" sh -c 'test -f /sys/module/apparmor/parameters/enabled && cat /sys/module/apparmor/parameters/enabled || echo NO_APPARMOR; command -v apparmor_parser; command -v aa-status'
```

Si AppArmor est disponible, créez le profil sur le nœud. Il autorise les accès fichiers généraux mais refuse les écritures dans `/tmp` :

```bash
cat > /tmp/cks-deny-write <<'EOF'
#include <tunables/global>

profile cks-deny-write flags=(attach_disconnected,mediate_deleted) {
  #include <abstractions/base>
  file,
  deny /tmp/** w,
  deny /tmp/** rwk,
}
EOF
docker exec -i "$NODE" tee /etc/apparmor.d/cks-deny-write >/dev/null < /tmp/cks-deny-write
docker exec "$NODE" apparmor_parser -r /etc/apparmor.d/cks-deny-write
docker exec "$NODE" aa-status | grep -E 'cks-deny-write|profiles are loaded' || true
```

Si `apparmor_parser` ou `aa-status` manque, installez les outils (lab jetable) :

```bash
docker exec "$NODE" apt-get update && docker exec "$NODE" apt-get install -y apparmor-utils
docker exec "$NODE" apparmor_parser -r /etc/apparmor.d/cks-deny-write
```

Créez un Pod avec le profil `Localhost` (API stable sur les versions récentes ; sur Kubernetes plus ancien, utilisez l'annotation `container.apparmor.security.beta.kubernetes.io/app: localhost/cks-deny-write`) :

```bash
kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: apparmor-pod
  namespace: system-lab
spec:
  securityContext:
    appArmorProfile:
      type: Localhost
      localhostProfile: cks-deny-write
  containers:
  - name: app
    image: busybox:1.36
    command: ["sh", "-c", "sleep 3600"]
EOF
kubectl -n system-lab wait --for=condition=Ready pod/apparmor-pod --timeout=90s
kubectl -n system-lab get pod apparmor-pod -o jsonpath='{.spec.securityContext.appArmorProfile}{"\n"}'
kubectl -n system-lab exec apparmor-pod -- sh -c 'touch /tmp/blocked && echo tmp-writable || echo tmp-denied; touch /dev/shm/ok && echo shm-writable'
docker exec "$NODE" dmesg | grep -i apparmor | tail -10
```

Attendu : `tmp-denied` et `shm-writable`. Un Pod qui ne démarre pas avec `AppArmor` indique souvent un profil absent sur le nœud : vérifiez `aa-status` et le nom du profil. Si AppArmor n'est pas disponible dans kind, rendez le profil, la commande `apparmor_parser`, l'attente `aa-status`, la référence dans le Pod et la vérification `dmesg` dans votre compte rendu, sans inventer de résultat d'exécution.

### Étape 7 — Analyse statique avec kubesec et kube-linter

Installez les outils si nécessaire (Go requis pour `go install` ; sinon utilisez les binaires de release dans votre `PATH`) :

```bash
kubesec version 2>/dev/null || go install github.com/controlplaneio/kubesec/v2/cmd/kubesec@latest
kube-linter version 2>/dev/null || go install golang.stackrox.io/kube-linter/cmd/kube-linter@latest
export PATH="$PATH:$(go env GOPATH 2>/dev/null)/bin"
```

Écrivez un manifeste volontairement mauvais :

```bash
cat > /tmp/bad-pod.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: bad
  namespace: system-lab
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
kubectl -n system-lab apply --dry-run=server -f /tmp/bad-pod.yaml || true
```

Relevez les problèmes : `:latest`, `privileged`, `hostNetwork`, `hostPID`, `hostPath`, UID 0, absence de limites, `allowPrivilegeEscalation: true`. Réécrivez un manifeste corrigé et relancez les outils :

```bash
cat > /tmp/good-pod.yaml <<'EOF'
apiVersion: v1
kind: Pod
metadata:
  name: good
  namespace: system-lab
  labels:
    app: good
spec:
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
    image: nginxinc/nginx-unprivileged@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef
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
kube-linter lint /tmp/good-pod.yaml || true
kubesec scan /tmp/good-pod.yaml || true
```

> **Digest**
> Le digest du manifeste corrigé est un exemple : remplacez-le par le digest réel de l'image (`docker buildx imagetools inspect nginxinc/nginx-unprivileged:1.27-alpine` ou `skopeo inspect docker://...`). Un manifeste avec un digest factice ne se déploiera pas ; pour un test de lint uniquement, vous pouvez conserver un tag, mais la version finale doit être épinglée par digest.

Le score `kubesec` doit augmenter et `kube-linter` ne doit plus signaler de règle critique. Un outil statique ne remplace ni PSS, ni l'admission, ni la vérification à l'exécution.

### Nettoyage

```bash
kubectl delete ns system-lab --ignore-not-found
# Supprimer le profil AppArmor du nœud si vous l'avez chargé :
# docker exec "$NODE" rm -f /etc/apparmor.d/cks-deny-write
# docker exec "$NODE" apparmor_parser -R /etc/apparmor.d/cks-deny-write
```

### Critères de réussite

- [ ] Les ports sensibles du nœud et du kubelet sont identifiés ou fermés.
- [ ] Un Pod ne peut pas joindre les métadonnées cloud et le DNS fonctionne toujours.
- [ ] Un Pod durci a `runAsNonRoot`, seccomp, capabilities drop et racine read-only.
- [ ] Vous savez expliquer l'effet de `privileged`, `hostPID`, `hostNetwork` et `hostPath`.
- [ ] Un manifeste mauvais est détecté par un outil statique et corrigé.

## 3.7 Quiz

1. Pourquoi monter `containerd.sock` ou `docker.sock` dans un Pod est-il dangereux ?
2. Quels ports du nœud doivent être particulièrement protégés sur un cluster Kubernetes ?
3. Quelle différence entre `seccompProfile: RuntimeDefault` et `Localhost` ?
4. Pourquoi `readOnlyRootFilesystem: true` casse-t-il parfois une application, et comment y remédier ?
5. Pourquoi `privileged: true` annule-t-il une grande partie du durcissement ?
6. Comment un Pod peut-il obtenir des credentials cloud via les métadonnées, et comment l'empêcher ?
7. Pourquoi un profil AppArmor `Localhost` peut-il échouer seulement sur certains nœuds ?

<details>
<summary>Réponses</summary>

1. Le socket du runtime permet de créer des conteneurs, monter des volumes de l'hôte, lancer des conteneurs privilégiés : c'est un accès équivalent à root sur le nœud, donc une évasion triviale.
2. kubelet 10250 (et 10255 s'il est encore ouvert), kube-apiserver 6443, etcd 2379/2380, SSH 22, ports des composants CNI et des LoadBalancer/NodePort, ainsi que tout port `hostNetwork`.
3. `RuntimeDefault` utilise le profil par défaut fourni par le runtime (le plus portable et recommandé). `Localhost` référence un profil JSON/AppArmor chargé sur le nœud, qui doit exister sur chaque nœud susceptible d'accueillir le Pod.
4. L'application tente d'écrire dans ses couches (fichiers temporaires, logs, cache). Il faut monter des volumes `emptyDir` inscriptibles sur les chemins nécessaires et adapter la configuration de l'application.
5. Il désactive les capabilities, le filtrage seccomp/AppArmor et les isolations de devices ; le conteneur peut accéder aux périphériques et aux ressources de l'hôte. À interdire sauf exception documentée.
6. En appelant `http://169.254.169.254` depuis le Pod, il obtient l'identité du nœud (si IMDSv1 ou hop limit non restreint). Contre-mesures : IMDSv2 avec hop limit 1, blocage réseau des métadonnées, NetworkPolicy, ne pas donner ce besoin aux Pods, utiliser IRSA/Workload Identity.
7. Le profil `Localhost` doit être chargé sur le nœud où le Pod est schedulé ; s'il n'existe que sur certains nœuds, le Pod échoue ailleurs. Déployez-le sur tous les nœuds ou utilisez `RuntimeDefault`.
</details>
