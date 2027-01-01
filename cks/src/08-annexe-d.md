# Annexe D : Aide-mémoire des commandes

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce chapitre (Annexe D : Aide-mémoire des commandes) complète le cours : il précise le cadre, les règles ou les ressources utiles.

## Parcours du chapitre

- Contexte et diagnostic
- RBAC et ServiceAccounts
- Pod Security et admission
- Réseau et politiques
- Audit de l'apiserver
- Chiffrement secrets et etcd
- Hôte, noyau, runtime
- Supply chain
- Runtime et investigation
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## Contexte et diagnostic

```bash
kubectl config current-context
kubectl auth can-i --list
kubectl auth can-i get secrets -n secure --as=system:serviceaccount:secure:reader
kubectl api-resources | grep -Ei 'policy|admission|kyverno|gatekeeper|runtimeclass'
kubectl -n <ns> get pods,svc,sa,role,rolebinding,netpol -o wide
kubectl -n <ns> describe pod <pod>
kubectl -n <ns> get events --sort-by=.lastTimestamp | tail -30
kubectl -n <ns> get pod <pod> -o yaml
kubectl -n <ns> logs <pod> --tail=100
kubectl get --raw='/readyz?verbose'
```

## RBAC et ServiceAccounts

```bash
kubectl create sa reader -n secure
kubectl create role pod-reader -n secure --verb=get,list --resource=pods
kubectl create rolebinding rb -n secure --role=pod-reader --serviceaccount=secure:reader
kubectl create token reader -n secure --duration=1h
kubectl auth reconcile -f rbac.yaml --dry-run=server
kubectl get role,rolebinding -n secure -o wide
kubectl get clusterrolebindings -o custom-columns=NAME:.metadata.name,ROLE:.roleRef.name,SUBJECTS:.subjects[*].name
kubectl get secrets -A --field-selector type=kubernetes.io/service-account-token
```

## Pod Security et admission

```bash
kubectl label ns secure pod-security.kubernetes.io/enforce=restricted --overwrite
kubectl label ns secure pod-security.kubernetes.io/enforce-version=v1.37 --overwrite
kubectl label ns secure pod-security.kubernetes.io/audit=restricted --overwrite
kubectl label ns secure pod-security.kubernetes.io/warn=restricted --overwrite
kubectl get ns secure --show-labels
kubectl apply --dry-run=server -f pod.yaml
kubectl get validatingwebhookconfigurations,mutatingwebhookconfigurations
kubectl get validatingadmissionpolicies,validatingadmissionpolicybindings 2>/dev/null
kubectl get clusterpolicies,clusterpolicyreports 2>/dev/null
kubectl get constrainttemplates,constraints 2>/dev/null
```

## Réseau et politiques

```bash
kubectl -n secure get networkpolicy -o yaml
kubectl -n secure describe networkpolicy default-deny
kubectl get ns --show-labels | grep kubernetes.io/metadata.name
kubectl -n kube-system get pods -l k8s-app=kube-dns -o wide
kubectl -n secure exec <pod> -- cat /etc/resolv.conf
kubectl -n secure exec <pod> -- getent hosts <svc>
kubectl -n secure exec <pod> -- curl -sS --max-time 3 http://<svc>:<port>/
# Depuis un pod dans un autre namespace pour tester le refus
kubectl -n other exec <client> -- curl -sS --max-time 3 http://<svc>.secure.svc.cluster.local:<port>/
# Trace des refus selon CNI (Cilium)
kubectl -n kube-system exec ds/cilium -- hubble observe --namespace secure --last 50
```

## Audit de l'apiserver

```bash
sudo cat /etc/kubernetes/manifests/kube-apiserver.yaml | grep -A2 audit
sudo ls -l /etc/kubernetes/audit /var/log/kubernetes
sudo tail -f /var/log/kubernetes/audit.log | jq -c '{t:.stageTimestamp,u:.user.username,v:.verb,r:.objectRef.resource,ns:.objectRef.namespace,n:.objectRef.name,code:.responseStatus.code}'
sudo jq -c 'select(.objectRef.resource=="pods/exec") | {u:.user.username,ns:.objectRef.namespace,pod:.objectRef.name,verb:.verb}' /var/log/kubernetes/audit.log | tail
sudo jq -c 'select(.responseStatus.code>=400) | [.user.username,.verb,.objectRef.resource,.responseStatus.code] | @tsv' /var/log/kubernetes/audit.log | tail -30
sudo crictl ps -a | grep kube-apiserver
sudo crictl logs <container-id> 2>&1 | tail -80
kubectl -n kube-system logs kube-apiserver-<node> --tail=80
```

## Chiffrement secrets et etcd

```bash
sudo grep -A8 encryption-config /etc/kubernetes/manifests/kube-apiserver.yaml
sudo cat /etc/kubernetes/encryption-config.yaml 2>/dev/null | sed -E 's/(secret: ).*/\1<redacted>/'
# Vérifier qu'un secret n'est pas en clair dans etcd (outil etcdctl avec les certificats)
sudo ETCDCTL_API=3 etcdctl get /registry/secrets/secure/app-secret \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key | strings | head
sudo ETCDCTL_API=3 etcdctl snapshot save /tmp/etcd-snapshot.db \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key
```

## Hôte, noyau, runtime

```bash
uname -a; cat /etc/os-release
systemctl list-units --type=service --state=running
ss -lntup
getent passwd | awk -F: '$3==0 {print}'
sudo find / -perm -4000 -type f 2>/dev/null
sudo aa-status 2>/dev/null | head -30
sudo dmesg | grep -iE 'apparmor|seccomp|denied' | tail
sudo kube-bench run --targets master,node 2>/dev/null | head -60
sudo cat /var/lib/kubelet/config.yaml | grep -E 'readOnlyPort|anonymous|authorization|authentication'
sudo crictl info | jq '.config.seccompProfile, .config.defaultRuntime'
sudo crictl ps -a
sudo crictl inspect <id> | jq '.info.pid, .status'
sudo crictl logs <id> | tail -50
sudo crictl exec <id> sh -c 'id; grep -E "Seccomp|Cap" /proc/self/status'
```

## Supply chain

```bash
syft <image> -o cyclonedx-json > sbom.cdx.json
trivy image --format cyclonedx --output sbom.cdx.json <image>
trivy sbom sbom.cdx.json
trivy image --severity HIGH,CRITICAL --ignore-unfixed <image>
trivy config --severity HIGH,CRITICAL manifests/
grype sbom:sbom.cdx.json
kubesec scan pod.yaml
kube-linter lint manifests/
kubectl create secret docker-registry regcred -n secure \
  --docker-server=registry.example --docker-username=<user> --docker-password=<pass>
cosign sign <image>@sha256:<digest>
cosign verify --certificate-identity=<identity> --certificate-oidc-issuer=<issuer> <image>@sha256:<digest>
cosign verify-attestation --type slsaprovenance <image>@sha256:<digest>
cosign sign --key cosign.key <image>@sha256:<digest>
cosign verify --key cosign.pub <image>@sha256:<digest>
```

## Runtime et investigation

```bash
kubectl -n falco get pods; kubectl -n falco logs ds/falco --tail=80
kubectl -n falco logs ds/falco --tail=200 | grep -iE 'shell|write|etc|alert'
kubectl -n secure exec suspect -- ps auxf
kubectl -n secure exec suspect -- ss -lntup
kubectl -n secure exec suspect -- find / -xdev -mmin -30 -type f 2>/dev/null | head
kubectl -n secure get pod suspect -o yaml > /tmp/suspect.yaml
kubectl -n secure describe pod suspect > /tmp/suspect.describe
kubectl -n secure get events --sort-by=.lastTimestamp > /tmp/suspect.events
sudo tcpdump -ni any 'host <pod-ip>' -w /tmp/suspect.pcap -c 200
sudo cp /var/log/kubernetes/audit.log /tmp/audit-copy.log
# Quarantaine
kubectl cordon <node>
kubectl -n secure label pod suspect quarantine=true --overwrite
kubectl -n secure apply -f quarantine-netpol.yaml
```
<!-- DETAIL:FIN -->
