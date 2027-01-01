# Annexe D : Aide-mémoire des commandes

<!-- ESSENTIEL:DEBUT -->
## En bref

Cet aide-mémoire regroupe les commandes employées dans les modules et les TP, avec les options utiles au diagnostic. Les sorties, les noms de champs et les options varient selon les versions : vérifiez le contexte, la version du noyau et les versions des outils avant de conclure. Sauf mention contraire, les commandes eBPF supposent `root` ou `sudo` dans un laboratoire dédié. **Lecture rapide** : `/sys/kernel/btf/vmlinux` absent bloque CO-RE, `fentry`/`fexit` et la sonde `modern_ebpf` ; `unprivileged_bpf_disabled=2` est le réglage durci attendu ; `lsm` doit contenir `bpf` pour BPF LSM ; `cgroup2fs` confirme cgroup v2.

## Parcours du chapitre

- D.1 Diagnostic du noyau, BTF et des capacités
- D.2 `bpftool`
- D.3 `bpftrace`
- D.4 `kubectl`
- D.5 Résolution PID / cgroup / conteneur / pod
- D.6 Cilium et Hubble
- D.7 Falco
- D.8 Tetragon
- D.9 Collecte de preuves
- D.10 Vérification des événements
- D.11 Dépannage eBPF, BTF et agents
- D.12 Nettoyage et vérification de sortie
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Cet aide-mémoire regroupe les commandes employées dans les modules et les TP, avec les options utiles au diagnostic. Les sorties, les noms de champs et les options varient selon les versions : vérifiez le contexte, la version du noyau et les versions des outils avant de conclure. Sauf mention contraire, les commandes eBPF supposent `root` ou `sudo` dans un laboratoire dédié.

> **Règles de prudence**
> Ne supprimez jamais un programme ou une map eBPF que vous n'avez pas créés : `bpftool` affiche aussi ceux de Cilium, Falco, Tetragon, kube-proxy ou du réseau de l'hôte. Ne détruisez pas un pod ou un namespace avant d'avoir collecté et hashé les preuves utiles. Les commandes `kubectl delete`, `helm uninstall`, `kind delete` et les politiques d'enforcement sont destructives ou bloquantes : vérifiez le contexte et le périmètre.

## D.1 Diagnostic du noyau, BTF et des capacités

```bash
uname -r
uname -m
cat /etc/os-release

# BTF et configuration noyau
test -r /sys/kernel/btf/vmlinux && ls -lh /sys/kernel/btf/vmlinux
cat /sys/kernel/security/lsm 2>/dev/null || true
stat -fc %T /sys/fs/cgroup

# Paramètres et capacités
cat /proc/sys/kernel/unprivileged_bpf_disabled
ulimit -l
capsh --print 2>/dev/null | head -20 || grep Cap /proc/self/status

# Options noyau (selon disponibilité)
grep -E 'CONFIG_(DEBUG_INFO_BTF|BPF_SYSCALL|BPF_JIT|BPF_EVENTS|BPF_LSM|BPF_KPROBE_OVERRIDE|NET_CLS_BPF|NET_ACT_BPF)' /boot/config-$(uname -r) 2>/dev/null || true
zgrep -E 'CONFIG_(DEBUG_INFO_BTF|BPF_SYSCALL|BPF_LSM)' /proc/config.gz 2>/dev/null || true

# Points de montage utiles
mount | grep -E 'bpf|tracefs' || true
ls -l /sys/fs/bpf 2>/dev/null || true
```

**Lecture rapide** : `/sys/kernel/btf/vmlinux` absent bloque CO-RE, `fentry`/`fexit` et la sonde `modern_ebpf` ; `unprivileged_bpf_disabled=2` est le réglage durci attendu ; `lsm` doit contenir `bpf` pour BPF LSM ; `cgroup2fs` confirme cgroup v2.

## D.2 `bpftool`

```bash
sudo bpftool version

# Programmes
sudo bpftool prog list
sudo bpftool prog show id <ID>
sudo bpftool prog dump xlated id <ID>
sudo bpftool prog dump jited id <ID>
sudo bpftool prog tracelog 2>/dev/null | head

# Maps et liens
sudo bpftool map list
sudo bpftool map show id <ID>
sudo bpftool map dump id <ID>
sudo bpftool link list

# BTF
sudo bpftool btf dump file /sys/kernel/btf/vmlinux format c | head -20
sudo bpftool btf dump file /sys/kernel/btf/vmlinux format raw | grep -m1 "STRUCT 'task_struct'"

# Capacités eBPF du noyau
sudo bpftool feature probe kernel 2>/dev/null | head -80

# Réseau, cgroup
sudo bpftool net show
sudo bpftool cgroup tree 2>/dev/null | head -40

# Épinglage dans bpffs (lecture)
sudo bpftool prog list 2>/dev/null | head
ls -l /sys/fs/bpf 2>/dev/null || true
```

**Pièges** : `bpftool prog list` est en lecture seule et sans risque ; ne lancez pas `bpftool prog delete` ni `bpftool map delete` sur un identifiant inconnu. `prog dump xlated` montre le bytecode vérifié ; `jited` peut être vide si le JIT est désactivé ou masqué. `feature probe` liste les helpers et types disponibles sur ce noyau : utilisez-le avant d'accuser votre programme.

## D.3 `bpftrace`

```bash
bpftrace --version
sudo bpftrace -l 'tracepoint:syscalls:*open*'
sudo bpftrace -l 'tracepoint:sched:*'
sudo bpftrace -l 'kprobe:tcp_*' | head

# Exécutions de processus
sudo bpftrace -e '
tracepoint:syscalls:sys_enter_execve
{
  printf("%-6d %-16s %s\n", pid, comm, str(args->filename));
}'

# Ouvertures de fichiers filtrées dans le noyau
sudo bpftrace -e '
tracepoint:syscalls:sys_enter_openat /comm == "cat"/
{
  printf("%d %s flags=%d\n", pid, str(args->filename), args->flags);
}'

# Comptage agrégé (pas de printf par événement)
sudo bpftrace -e '
tracepoint:syscalls:sys_enter_openat /comm == "lab-openbench"/
{
  @opens = count();
}'

# Histogramme et agrégation par processus
sudo bpftrace -e '
tracepoint:syscalls:sys_enter_openat
{
  @[comm] = count();
}'
sudo bpftrace -e '
kprobe:tcp_connect
{
  @[comm] = count();
}'

# Capturer le temps d'une commande et afficher les maps à la fin
sudo bpftrace -c 'python3 /tmp/lab-open.py' -e '
tracepoint:syscalls:sys_enter_openat /str(args->filename) == "/dev/null"/
{
  @opens = count();
}'

# Test positif/négatif de chargement
sudo bpftrace -e 'BEGIN { printf("bpftrace ok\n"); }'
sudo -u nobody bpftrace -e 'BEGIN { printf("test\n"); }' 2>&1 || true
```

**Pièges** : au moment de `sys_enter_execve`, `comm` est souvent encore le shell parent ; filtrez sur le chemin (`args->filename`) ou le PID/cgroup. Selon la libc et la version, l'ouverture peut passer par `open`, `openat` ou `openat2` : vérifiez avec `bpftrace -l`. Un `printf` par événement sur un appel chaud sature le ring buffer et mesure surtout le transport ; préférez `count()`/`hist()`. Syntaxe et variables intégrées dépendent de la version de `bpftrace`.

## D.4 `kubectl`

```bash
kubectl config current-context
kubectl cluster-info
kubectl get nodes -o wide
kubectl get pods -A -o wide
kubectl get ns --show-labels

# Pods, labels, UID, conteneurs
kubectl -n <ns> get pods --show-labels
kubectl -n <ns> get pod <pod> -o wide
kubectl -n <ns> get pod <pod> -o yaml
kubectl -n <ns> get pod <pod> -o jsonpath='{.metadata.uid}{"\n"}'
kubectl -n <ns> get pod <pod> -o jsonpath='{.status.containerStatuses[*].containerID}{"\n"}'
kubectl -n <ns> describe pod <pod>

# Journaux et exécution
kubectl -n <ns> logs <pod> --all-containers --timestamps --tail=200
kubectl -n <ns> logs -f <pod> -c <conteneur>
kubectl -n <ns> logs <pod> --previous --tail=200 2>/dev/null || true
kubectl -n <ns> exec <pod> -- sh -c 'id; cat /etc/hostname'

# Événements
kubectl -n <ns> get events --sort-by=.metadata.creationTimestamp

# Déploiements, rollouts et DaemonSets
kubectl -n <ns> rollout status deployment/<nom> --timeout=120s
kubectl -n <ns> rollout history deployment/<nom>
kubectl -n <ns> get ds -o wide
kubectl -n <ns> describe ds <nom>

# CRD et politiques
kubectl get crd | grep -iE 'tracingpolicy|cilium'
kubectl get tracingpolicy
kubectl get tracingpolicynamespaced -A
kubectl -n <ns> get tracingpolicynamespaced
kubectl describe tracingpolicy <nom>
kubectl get cnp -A
kubectl get ccnp 2>/dev/null || true
kubectl get networkpolicy -A

# Identités et droits
kubectl -n <ns> get sa
kubectl -n <ns> describe sa <sa>
kubectl auth can-i --list --as=system:serviceaccount:<ns>:<sa>

# Vérification des politiques avant application
kubectl apply --dry-run=server -f <manifest.yaml>
kubectl diff -f <manifest.yaml> || true
```

**Pièges** : un pod `Running` ne prouve pas que le CNI, Hubble ou l'agent de sécurité fonctionnent ; vérifiez les DaemonSets, les endpoints Cilium, les logs et un test positif. `kubectl exec` passe par l'API et kubelet et peut rester disponible même si le réseau du pod est confiné. Un nom de pod est recyclé lors d'une recréation : utilisez le pod UID pour corréler.

## D.5 Résolution PID / cgroup / conteneur / pod

```bash
# PID hôte et cgroup
PID=<pid_hote>
cat /proc/$PID/cgroup
awk '{print $22}' /proc/$PID/stat
tr '\0' ' ' < /proc/$PID/cmdline; echo
ls -l /proc/$PID/ns

# Depuis un nœud kind (ou un nœud avec crictl configuré)
docker exec <nom-noeud-kind> crictl ps -a
docker exec <nom-noeud-kind> crictl pods
CID=$(docker exec <nom-noeud-kind> crictl ps -a --name <conteneur> -q | head -1)
docker exec <nom-noeud-kind> crictl inspect "$CID" | jq -r '.info.pid, .info.runtimeSpec.metadata.name' 2>/dev/null
docker exec <nom-noeud-kind> crictl logs --tail=100 "$CID"

# ctr (containerd, namespace k8s.io)
sudo ctr -n k8s.io containers list
sudo ctr -n k8s.io tasks list
sudo ctr -n k8s.io images ls
sudo ctr -n k8s.io containers info <id> | head -40

# crictl sur l'hôte si le runtime est configuré
sudo crictl --runtime-endpoint unix:///run/containerd/containerd.sock ps -a
sudo crictl ps -a
sudo crictl inspect <id> | jq '.info.pid' 2>/dev/null
sudo crictl inspecti <image> | jq '.status.repoTags' 2>/dev/null
sudo crictl logs --tail=100 <id>
```

**Pièges** : le PID dans un namespace de conteneur n'est pas le PID hôte ; `crictl` et `ctr` ne montrent pas la même chose (pods Kubernetes d'un côté, conteneurs containerd de l'autre). Le `containerID` de Kubernetes est préfixé (`containerd://...`) : retirez le préfixe avant de le passer à `crictl`. Pour un pod kind, les commandes `crictl` s'exécutent dans le nœud (souvent via `docker exec`).

## D.6 Cilium et Hubble

```bash
# État et configuration
cilium status
cilium status --wait
cilium config view | grep -Ei 'kube-proxy|tunnel|encryption|hubble|identity|identity'
cilium endpoint list
cilium endpoint get <id>
cilium service list
cilium policy get
cilium connectivity test 2>/dev/null || true

# Hubble : relay et observation
cilium hubble port-forward >/dev/null 2>&1 &
sleep 1
hubble status
hubble observe --namespace <ns> --last 20
hubble observe --namespace <ns> --verdict DROPPED --last 50
hubble observe --namespace <ns> --protocol DNS --last 30
hubble observe --namespace <ns> --type l7 --last 30
hubble observe --namespace <ns> --follow
hubble observe --namespace <ns> -o json --last 20 | jq .
hubble observe --help

# Chiffrement
cilium status | grep -iE 'encryption|wireguard|ipsec' || true
docker exec <nom-noeud-kind-worker> ip -d link show cilium_wg0 2>/dev/null || true
ip xfrm state 2>/dev/null | head -20 || true

# Dépannage
kubectl -n kube-system get pods -l k8s-app=cilium -o wide
kubectl -n kube-system logs ds/cilium -c cilium-agent --tail=100
kubectl get ciliumendpoints -A -o wide
```

**Pièges** : sans port-forward ou relay joignable, `hubble observe` peut ne voir qu'un nœud ou rien ; vérifiez d'abord `hubble status`. `--protocol DNS` et `--type l7` ne montrent du détail que si la visibilité correspondante est active. Les politiques Cilium se cumulent (union) : une politique plus ancienne peut autoriser ce que vous croyez bloquer. `cilium policy get` aide à relire l'état effectif ; vérifiez aussi les `NetworkPolicy` Kubernetes.

## D.7 Falco

```bash
# Installation et cycle de vie (adapter la version de la chart)
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm show values falcosecurity/falco | head -80
helm install falco falcosecurity/falco -n falco --create-namespace -f values.yaml
helm upgrade falco falcosecurity/falco -n falco -f values.yaml
helm history falco -n falco
helm rollback falco <revision> -n falco
helm uninstall falco -n falco

# État et journaux
kubectl -n falco get pods -o wide
kubectl -n falco rollout status ds/falco --timeout=180s
kubectl -n falco logs ds/falco -c falco --tail=120
kubectl -n falco logs -f -l app.kubernetes.io/name=falco -c falco
kubectl -n falco logs ds/falco -c falco --tail=300 | grep -iE 'driver|modern|loading rules|lab-rules|error|drop' || true

# Validation d'un fichier de règles (selon version et chemin dans l'image)
kubectl -n falco exec ds/falco -c falco -- falco --validate /etc/falco/rules.d/lab-rules.yaml 2>&1 || true

# Métriques internes (si le webserver Falco est activé ; port à vérifier)
POD=$(kubectl -n falco get pod -l app.kubernetes.io/name=falco -o jsonpath='{.items[0].metadata.name}')
kubectl -n falco port-forward pod/$POD 8765:8765 >/dev/null 2>&1 &
sleep 1
curl -s http://127.0.0.1:8765/metrics | grep -iE 'falco|event|drop|rule' | head -40 || true
kill %1 2>/dev/null || true

# Alertes JSON et test
kubectl -n falco logs ds/falco -c falco --tail=200 | grep -iE 'Lab Read|Sensitive|Shell|WARNING|CRITICAL' || true
```

**Pièges** : `driver.kind=modern_ebpf` exige BTF et un noyau récent ; `kmod` est un repli documenté. `falco.priority` filtre les règles chargées, pas seulement l'affichage. Une exception trop large masque le test positif ; vérifiez le test voisin. Les noms de métriques et le chemin des règles varient selon la chart. Un faible CPU de Falco n'exclut pas des drops si l'export ou stdout est bloqué.

## D.8 Tetragon

```bash
# Installation et état
helm repo add cilium https://helm.cilium.io/
helm repo update
helm install tetragon cilium/tetragon -n kube-system
helm history tetragon -n kube-system
kubectl -n kube-system rollout status ds/tetragon --timeout=180s
kubectl -n kube-system get pods -l app.kubernetes.io/name=tetragon -o wide
kubectl -n kube-system logs ds/tetragon -c tetragon --tail=120
kubectl -n kube-system logs ds/tetragon -c export-stdout --tail=120
kubectl -n kube-system logs ds/tetragon -c export-stdout --follow
kubectl get crd | grep -i tracingpolicy

# Politiques
kubectl get tracingpolicy
kubectl get tracingpolicynamespaced -A
kubectl describe tracingpolicy <nom>
kubectl -n <ns> describe tracingpolicynamespaced <nom>
kubectl apply --dry-run=server -f <politique.yaml>
kubectl delete tracingpolicy <nom>
kubectl -n <ns> delete tracingpolicynamespaced <nom>

# Événements
kubectl exec -n kube-system ds/tetragon -c tetragon -- tetra getevents -o compact --pods <pod>
kubectl exec -n kube-system ds/tetragon -c tetragon -- tetra getevents -o json --pods <pod> | head -c 2000
kubectl -n kube-system logs ds/tetragon -c export-stdout --tail=200 | grep -iE 'process_exec|process_kprobe|process_lsm|error|drop' || true
kubectl exec -n kube-system ds/tetragon -c tetragon -- tetra getevents --help | head -40
```

**Pièges** : `TracingPolicy` est cluster-scoped ; `TracingPolicyNamespaced` exige un namespace et ne couvre pas l'hôte. Un sélecteur sans filtre matche tout. `tetra getevents` lit un flux, pas un historique. `Sigkill` tue le processus courant, pas forcément toute l'arborescence ; `Override` dépend du hook et de la configuration noyau. Vérifiez `kubectl get pods -n kube-system` et les logs `tetragon` si une politique ne se charge pas.

## D.9 Collecte de preuves

```bash
EVID=/tmp/ir-evidence
mkdir -p "$EVID"
date -u +%Y-%m-%dT%H:%M:%SZ | tee "$EVID/collecte_utc.txt"
printf 'operateur=%s\nhost=%s\ncontexte=%s\n' "$(id -un)" "$(hostname)" "$(kubectl config current-context 2>/dev/null || true)" >> "$EVID/collecte_utc.txt"

# Pod et identité
kubectl -n <ns> get pod <pod> -o yaml > "$EVID/pod.yaml"
kubectl -n <ns> get pod <pod> -o jsonpath='{.metadata.uid}{"\n"}' > "$EVID/pod-uid.txt"
kubectl -n <ns> get pod <pod> -o jsonpath='{.status.containerStatuses[*].containerID}{"\n"}' > "$EVID/container-ids.txt"
kubectl -n <ns> describe pod <pod> > "$EVID/pod-describe.txt"

# Journaux et événements
kubectl -n <ns> logs <pod> --all-containers --timestamps --tail=1000 > "$EVID/pod-logs.txt" 2>&1 || true
kubectl -n <ns> get events --sort-by=.metadata.creationTimestamp > "$EVID/events.txt" 2>&1 || true
kubectl -n falco logs ds/falco -c falco --timestamps --tail=1000 > "$EVID/falco.log" 2>&1 || true
kubectl -n kube-system logs ds/tetragon -c export-stdout --timestamps --tail=1000 > "$EVID/tetragon.log" 2>&1 || true

# Hubble (port-forward au préalable si nécessaire)
hubble observe --namespace <ns> -o json --last 1000 > "$EVID/hubble.json" 2>&1 || true

# Fichiers locaux du collecteur OTel / audit K8s (adapter les chemins)
# Copier les fichiers de file locale avant rotation ; ne pas les modifier
# sudo cp /var/lib/otel/queue/<fichier>.jsonl "$EVID/otel-queue.jsonl" 2>/dev/null || true

# Manifeste et hashes
kubectl -n <ns> get deploy,rs,pod,svc,sa,networkpolicy,cnp -o yaml > "$EVID/ressources.yaml" 2>&1 || true
kubectl -n <ns> get pod <pod> -o json > "$EVID/pod.json"

# Hashs et vérification
( cd "$EVID" && sha256sum * > SHA256SUMS )
( cd "$EVID" && sha256sum -c SHA256SUMS )
wc -c "$EVID"/* >> "$EVID/collecte_utc.txt"
```

**Pièges** : collectez avant de supprimer un pod ; copiez d'abord la file locale OTel si l'export échoue ; n'incluez jamais de jeton ou de secret en clair dans le rapport (redigez, conservez l'original sous accès restreint). Indiquez la source, la commande, l'opérateur, l'heure UTC et le hash pour chaque artefact. `--timestamps` de `kubectl logs` ajoute un horodatage de collecte, pas nécessairement l'heure d'événement d'origine.

## D.10 Vérification des événements

```bash
# Test rapide de chargement eBPF
sudo bpftrace -e 'BEGIN { printf("ok\n"); }'

# Vérifier le hook execve et un cas négatif
sudo bpftrace -e '
tracepoint:syscalls:sys_enter_execve /comm == "bash"/
{
  @execs = count();
}'
# Dans un autre terminal : ls -l /etc/hostname ; true

# Vérifier une alerte Falco après un déclenchement contrôlé
kubectl -n falco logs ds/falco -c falco --tail=200 | grep -iE '<nom-de-regle>|WARNING|CRITICAL' || true
kubectl -n falco logs ds/falco -c falco --tail=200 | grep -iE 'drop|error' || true

# Vérifier un événement Tetragon
kubectl exec -n kube-system ds/tetragon -c tetragon -- \
  tetra getevents -o compact --pods <pod>

# Vérifier un flux ou un refus Hubble
hubble status
hubble observe --namespace <ns> --last 20
hubble observe --namespace <ns> --verdict DROPPED --last 20

# Vérifier la santé des capteurs et la couverture
kubectl get ds -A -o wide
kubectl get pods -A -o wide | grep -iE 'falco|tetragon|cilium|hubble|otel' || true
```

**Pièges** : un test positif peut échouer parce que le filtre ne correspond pas (chemin, TTY, nom de processus, syscall), parce que le niveau `priority` de Falco a exclu la règle, ou parce que l'événement a été perdu. Un test négatif doit être réalisé avec un cas vraiment voisin, pas seulement avec une commande qui ne ressemble à rien.

## D.11 Dépannage eBPF, BTF et agents

```bash
# Erreurs du verifier et du noyau
sudo dmesg | grep -iE 'bpf|verifier|btf' | tail -50
sudo journalctl -k --since '15 min ago' | grep -iE 'bpf|verifier|btf' | tail -50

# Programmes chargés et agents
sudo bpftool prog list | head -40
sudo bpftool prog list | grep -iE 'falco|tetragon|cilium' || true
sudo bpftool map list | head -30
sudo bpftool link list | head -30

# Falco
kubectl -n falco describe pod -l app.kubernetes.io/name=falco | tail -60
kubectl -n falco logs ds/falco -c falco --tail=200 | grep -iE 'error|fail|drop|driver' || true

# Tetragon
kubectl -n kube-system describe pods -l app.kubernetes.io/name=tetragon | tail -80
kubectl -n kube-system logs ds/tetragon -c tetragon --tail=200 | grep -iE 'error|fail|btf|symbol|drop|ring' || true
kubectl -n kube-system logs ds/tetragon -c export-stdout --tail=100 | grep -iE 'error|fail|drop' || true

# Cilium / Hubble
kubectl -n kube-system logs ds/cilium -c cilium-agent --tail=200 | grep -iE 'error|fail|drop|btf' || true
hubble status
kubectl -n kube-system get pods -l k8s-app=cilium -o wide

# Vérifier un cgroup v2 et un chemin de pod
stat -fc %T /sys/fs/cgroup
cat /proc/<pid>/cgroup
```

**Causes fréquentes** : BTF absent (`CONFIG_DEBUG_INFO_BTF` manquant ou noyau trop ancien) ; capacités insuffisantes ou `unprivileged_bpf_disabled` ; symbole kprobe absent ou renommé (`sys_execve` vs `__x64_sys_execve`/`__arm64_sys_execve`) ; helper non autorisé pour le type de programme ; buffer saturé (drops) ; conflit de port ou service `k8sServiceHost`/`k8sServicePort` incorrect après activation de `kubeProxyReplacement` ; collecteur OTel ou stdout bloqué ; RSS/pod en `CrashLoopBackOff` par manque de mémoire ou quota.

## D.12 Nettoyage et vérification de sortie

```bash
# Arrêt des outils interactifs et processus de charge
pgrep -a bpftrace || echo "aucun bpftrace"
pgrep -a yes || echo "aucun yes"
# Si des processus de votre lab traînent (vérifier qu'ils sont bien les vôtres)
pkill -f '^yes$' 2>/dev/null || true

# Kill des port-forwards en arrière-plan (noter les PID lancés)
jobs
# kill %1 2>/dev/null || true   # à utiliser dans le shell qui a lancé le job
pkill -f 'kubectl.*port-forward' 2>/dev/null || true   # uniquement si aucun autre port-forward utile
pgrep -af 'hubble observe|port-forward' || true

# Politiques et workloads du lab
kubectl delete tracingpolicy <nom> --ignore-not-found
kubectl -n <ns> delete tracingpolicynamespaced <nom> --ignore-not-found
kubectl -n <ns> delete cnp <nom> --ignore-not-found
kubectl -n <ns> delete networkpolicy <nom> --ignore-not-found
kubectl -n <ns> delete pod <pod> --ignore-not-found
kubectl delete namespace <ns> --ignore-not-found

# Charts
helm uninstall falco -n falco 2>/dev/null || true
helm uninstall tetragon -n kube-system 2>/dev/null || true
helm uninstall cilium -n kube-system 2>/dev/null || true
kubectl delete namespace falco --ignore-not-found

# Clusters kind et fichiers temporaires
kind get clusters
kind delete cluster --name <nom-cluster>
rm -f /tmp/lab-*.yaml /tmp/lab-*.out /tmp/lab-*.log /tmp/lab-*.py /tmp/lab-*.c
rm -rf /tmp/ir-evidence

# Vérifier qu'il ne reste rien de vos sondes (ne supprimez pas celles des agents)
sudo bpftool prog list | grep -iE 'bpftrace|lab' || true
kubectl get tracingpolicy 2>/dev/null || true
kubectl get cnp -A 2>/dev/null || true
```

**Pièges** : ne supprimez jamais un programme eBPF inconnu pour « nettoyer » ; vérifiez que les DaemonSets d'agents ne sont pas partagés avec un autre TP ; supprimez les politiques cluster-scoped avant de supprimer un cluster partagé ; conservez les preuves d'incident selon la rétention avant de supprimer le namespace ou le cluster ; vérifiez qu'aucun port-forward ni `hubble observe --follow` ne reste actif.
<!-- DETAIL:FIN -->
