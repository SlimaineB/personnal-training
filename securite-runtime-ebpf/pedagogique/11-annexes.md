# Annexes — Glossaire, checklists, aide-mémoire et corrigés

> [← Examen final](10-examen-final.md) · [Index](README.md)

## 📖 Comment utiliser ces annexes

- **A** : glossaire par thème, définition et piège.
- **B** : checklists et trois modèles YAML.
- **C** : sources primaires classées.
- **D** : commandes annotées et précautions.
- **E** : corrigés des TP 1 à 6, questions, exercices A à E et incident Meridian Quant.

> ⚠️ **Rappel** : options, chemins et métriques varient selon les versions. Note `uname -r` et les versions ; les corrigés donnent la **démarche** et la **preuve attendue**, pas un résultat au chiffre près.

---

## Annexe A — Glossaire

### A.1 Fondations eBPF et noyau

| Terme | Définition précise | Piège |
|---|---|---|
| **eBPF / verifier** | Programme 64 bits vérifié et JIT-compilé, attaché à un hook ; helpers et maps. | Sûreté ≠ justesse ni coût ; coût selon le hook et sa fréquence. |
| **BTF / CO-RE** | Types du noyau décrits par BTF ; offsets résolus au chargement par CO-RE. | BTF absent bloque CO-RE, `fentry`, `modern_ebpf` ; CO-RE n'adapte ni symboles ni signatures. |
| **Map / ring buffer** | État partagé ; `RINGBUF` (5.8+) multi-producteurs, taille puissance de 2. | Pas de persistance ; pertes silencieuses si débit > consommation ; per-CPU à agréger ; `LRU_HASH` évince sans trace. |
| **Cgroup / capacités / LSM** | Cgroup ID ; `CAP_BPF`/`PERFMON`/`NET_ADMIN` (ancien `CAP_SYS_ADMIN`) ; pile 512 o ; BPF LSM (`CONFIG_BPF_LSM`, `lsm=bpf`). | Kprobe voit tout l'hôte ; ID ≠ pod ; `unprivileged_bpf_disabled=2` ; conteneur eBPF = confiance hôte. |

### A.2 Hooks et outils d'observation

| Terme | Définition précise | Piège |
|---|---|---|
| **Hook / tracepoint / kprobe** | Point d'insertion ; tracepoint noyau stable ; kprobe dynamique ; `fentry`/`fexit` (5.5+) via BTF. | Hook chaud coûte même si le filtre rejette ; kprobe fragile (symbole privé, inliné, renommé) et plus coûteux ; tracepoint limité aux champs exposés. |
| **Uprobe / XDP / TC** | Sonde utilisateur ; XDP avant le `skb` ; TC ingress/egress ; hooks cgroup pour sockets. | Uprobe fragile (symboles, statique) ; XDP aveugle aux fichiers ; TC exige `CAP_NET_ADMIN`. |
| **`bpftrace` / BCC / coût** | Scripts à sondes et outils prêts (`execsnoop`, `tcpconnect`, `runqlat`). | Syntaxe selon version ; `printf` par événement mesure le transport ; `pid`/IP/`fd.name` en label explose ; sampling rate l'événement rare ; moyenne cache p99. |

### A.3 Falco

| Terme | Définition précise | Piège |
|---|---|---|
| **Falco / `modern_ebpf` / `kmod`** | Détection runtime : sonde, enrichissement, règles, alertes ; `modern_ebpf` CO-RE (BTF, ≥ 5.8) ; `kmod` compilé. | **Alerte, ne bloque pas** par défaut ; `kmod` intrusif, cassant après mise à jour ; vérifier le driver dans les logs. |
| **Règle / `falco.priority` / exception** | YAML `rule`, `condition`, `output`, `priority` ; seuil = règles chargées ; exception = `and not (...)`. | Condition trop large ; baisser le seuil supprime des règles ; exception = trou de détection (champs étroits, propriétaire, revue, test voisin). |
| **Falcosidekick / Talon / drops** | Routeur d'alertes ; réponse automatisée ; `syscall_event_drops`. | Ni détecteur ni bloqueur par défaut ; webhook non authentifié = exfiltration ; zéro local ≠ zéro global. |

### A.4 Tetragon et enforcement

| Terme | Définition précise | Piège |
|---|---|---|
| **Tetragon / TracingPolicy / sélecteur** | Agent eBPF d'observation et d'enforcement ; CRD `cilium.io/v1alpha1` cluster-scoped ou `Namespaced` ; `matchArgs`, `matchBinaries`, `podSelector`, etc. | Pas un moteur de règles textuel ; sans sélecteur, tout l'hôte ; sélecteurs d'un hook = OR, filtres internes = AND ; vide = tout. |
| **`Post` / `NoPost`** | Émettre sans modifier ; filtrer sans émettre. | `Post` observe ; `NoPost` ne bloque pas et ne prouve rien pour l'audit. |
| **`Sigkill` / `Signal` / `Override` / `exec_id`** | SIGKILL (137), signal (`argSig` 15 → 143), `Override` (`argError`) ; `exec_id` ; CLI `tetra`. | Tue le processus courant, pas l'arborescence, possible après effet partiel ; `Override` exige `CONFIG_BPF_KPROBE_OVERRIDE` ou LSM `fmod_ret` ; `exec_id` local, `getevents` = flux. |

### A.5 Cilium, Hubble et réseau

| Terme | Définition précise | Piège |
|---|---|---|
| **Cilium / identité / CNP** | CNI eBPF ; identité dérivée des labels ; `CiliumNetworkPolicy` namespacée ou cluster-wide. | Pas une IP (label modifié = nouvelle identité) ; direction sélectionnée = allow-list ; politiques cumulées (union). |
| **`NetworkPolicy` / L7 / DNS** | Filtrage K8s L3/L4 ; HTTP/gRPC/DNS via proxy et cache (`toFQDNs`, `matchPattern`). | Pas d'identité Cilium ni L7/DNS natif ; Ingress seule ne restreint pas l'egress ; TLS non terminé : SNI seul ; DNS n'autorise pas le TCP vers l'IP ; cache masque un refus. |
| **`kubeProxyReplacement` / chiffrement / Hubble** | Services en eBPF ; WireGuard (`cilium_wg0`) ou IPsec ; Hubble : flux, `ALLOWED`/`DROPPED`, DNS/L7 via relay. | `k8sServiceHost`/`Port` obligatoires ; chiffrement ni intra-nœud ni à la place de TLS, MTU/CPU ; Hubble ne voit ni fichiers, ni processus, ni syscalls, ni trafic hors datapath ; `ALLOWED` ≠ réponse applicative. |

### A.6 Conteneurs, Kubernetes et identité

| Terme | Définition précise | Piège |
|---|---|---|
| **OCI / runtime / CRI** | Spécifications image/runtime ; containerd, CRI-O ; `crictl`. | Image ≠ politique runtime ; `ctr` ne voit pas les pods comme `crictl` ; retirer `containerd://`. |
| **Cgroup / pod UID / SA / RBAC** | Chemin `kubepods.slice/...` ; UID immuable ; jeton projeté ; Roles et bindings. | Nom de pod recyclé et absent du cgroup ; UID + container ID + UTC ; jeton volé = droits du SA, jamais en clair ; vérifier les bindings effectifs. |
| **Admission / PSS / seccomp / audit / SVID** | Contrôleurs avant enregistrement ; profils `privileged`/`baseline`/`restricted` ; filtre de syscalls ; journal API et `Event` ; SVID/SPIFFE. | Ne bloque pas une compromission après démarrage ; `privileged` donne presque tout ; `Event` ≠ audit complet ; SVID légitime utilisable par un pod compromis. |

### A.7 Détection, incident et exploitation

| Terme | Définition précise | Piège |
|---|---|---|
| **ATT&CK / TTP / IoC / IoA / triage** | Techniques adversariales ; artefact observable ; comportement suspect ; qualification (gravité, périmètre, décision). | Technique ≠ règle ni preuve ; IoC périme et rate un binaire renommé ; IoA exige ligne de base ; « alerte reçue » ≠ « incident confirmé ». |
| **Preuve / confinement / runbook / UTC** | Artefact sourcé, UTC, SHA-256, accès restreint ; quarantaine/révocation ciblée ; procédure versionnée ; NTP. | Log sans source/UTC/hash contestable ; capture d'écran ≠ preuve ; supprimer le pod détruit la preuve et recrée ; runbook non rejoué inutilisable ; locales + UTC cassent la corrélation. |
| **Corrélation / multi-tenant / SLO-RPO-RTO-WORM** | Clés stables et fenêtre courte ; isolation identités/réseaux/données ; SLI, SLO, budget d'erreur ; perte/reprise max ; stockage immuable. | « Même pod, même minute » = faux rapprochements ; deux capteurs sur la même action ≠ deux faits ; namespace ≠ frontière complète ; SLO de perte ≠ SLO de dispo ; WORM non restauré = hypothèse. |

---

## Annexe B — Checklists et modèles

> ⚠️ **Avertissement** : modèles destinés au labo ou à une revue. Aucune politique d'enforcement, allow-list ou quarantaine sans test positif, test négatif, test voisin, mesure de coût et rollback testé.

### B.1 Prérequis eBPF

- [ ] `uname -r/-m`, versions et BTF (`/sys/kernel/btf/vmlinux`) ; options `CONFIG_DEBUG_INFO_BTF`, `BPF_LSM`/`lsm=bpf`, `BPF_KPROBE_OVERRIDE` ; `cgroup2fs` ; `unprivileged_bpf_disabled=2` (tout `0` documenté) ; driver Falco, charts/images, runtime/CRI, RBAC, secrets, cluster jetable.

### B.2 Déploiement Falco

- [ ] `driver.kind: modern_ebpf` (repli documenté), `falco.priority` choisi, sortie non bloquante, CPU/mémoire, rétention, redaction ; `helm history`, DaemonSet `Running`, logs driver/règles/erreurs ; positif, négatif, voisin, non-blocage, drops, rollback.

### B.3 Déploiement Tetragon

- [ ] Noyau ≥ 5.3 (5.15+ recommandé), BTF, CRD compatibles, versions épinglées ; `Post` d'abord, revue avant enforcement, portée namespacée/sélecteur étroit, pod jetable, RBAC, rollback ; CRD `tracingpolicies.cilium.io`/`tracingpoliciesnamespaced.cilium.io`, DaemonSet prêt, politique acceptée, positif/négatif/voisin, `137`/`143`, voisin intact, drops/coût.

### B.4 Déploiement Cilium et Hubble

- [ ] CNI principal/complément, `kubeProxyReplacement` + `k8sServiceHost`/`k8sServicePort`, MTU/IPAM/tunnel, Hubble/relay, accès restreint, politiques/labels/flux/DNS inventoriés, chiffrement évalué ; `cilium status --wait`, connectivité initiale, autorisé/refus `DROPPED`, DNS interne/externe (nom jamais résolu), L7, TLS documenté, rollback nouvelle connexion, pertes Hubble.

### B.5 Durcissement des sondes

- [ ] Hook stable/peu fréquent, filtre au plus près (cgroup, PID, chemin, argument, namespace, label), pas de `grep` aval ; fréquents en compteurs/histogrammes/per-CPU, ring buffer dimensionné, sortie non bloquante ; ni `printf` par événement ni `bpf_trace_printk`, maps bornées, redaction, règles versionnées/testées, enforcement après observation et rollback, coût mesuré (CPU, p99, drops, volume).

### B.6 Détection et réponse

- [ ] Sources prêtes, règles chargées, positif/négatif récents, exception revue, pertes expliquées, horloges synchronisées, exports UTC ; alertes routées (sévérité, propriétaire, canal), critique jusqu'à l'astreinte, dédup/corrélation testées ; triage consigné, collecte avant destruction (processus, fichiers, logs, specs, flux, audit, file OTel, SHA-256, UTC), confinement gradué sans perte de preuve, révocation/rotation, journal de décision, communication, post-mortem.

### B.7 Preuves d'audit

- [ ] Périmètre/période, inventaire, couverture des agents (écarts justifiés) ; politiques/règles versionnées (commit, auteur, approbation, tests), changements maîtrisés (PR, CI, GitOps/Helm, canari, rollback) ; preuves de détection/réseau (`DROPPED`)/incident (UTC, décisions, confinement, post-mortem) ; intégrité SHA-256, stockage immuable, accès restreint, restauration testée, SLO/pertes ; revue RBAC/MFA/break-glass, exceptions avec propriétaire/justification/étendue/expiration/revue, exercices et actions.

### B.8 Trois modèles YAML incontournables

**1) Tetragon — observer (`Post`) puis tuer (`Sigkill`)**

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicyNamespaced
metadata: {name: lab-exec-observe, namespace: lab-tetragon}
spec:
  kprobes:
    - call: sys_execve
      syscall: true
      args: [{index: 0, type: string}]
      selectors:
        - matchArgs: [{index: 0, operator: Equal, values: ["/tmp/lab-exec"]}]
          matchActions: [{action: Post}]
---
apiVersion: cilium.io/v1alpha1
kind: TracingPolicyNamespaced
metadata: {name: lab-exec-enforce, namespace: lab-tetragon}
spec:
  kprobes:
    - call: sys_execve
      syscall: true
      args: [{index: 0, type: string}]
      selectors:
        - matchArgs: [{index: 0, operator: Equal, values: ["/tmp/lab-deny"]}]
          matchActions: [{action: Sigkill}]
```

Teste `/tmp/lab-exec`, le négatif `/tmp/lab-ok`, le code `137` sur `/tmp/lab-deny`, puis retire l'enforcement et prouve que le binaire s'exécute de nouveau.

**2) Falco — règle et exception étroite (alerte sans bloquer)**

```yaml
- rule: Lab Read Shadow
  desc: Lecture de /etc/shadow dans un conteneur de laboratoire
  condition: >
    evt.type in (open, openat, openat2)
    and evt.is_open_read=true
    and fd.name=/etc/shadow
    and container
  output: "shadow read (pod=%k8s.pod.name proc=%proc.name file=%fd.name)"
  priority: WARNING
  tags: [filesystem, mitre_credential_access]
  exceptions:
    - name: lab_trusted_reader
      fields: [proc.name, container.name]
      comps: [=, =]
      values:
        - [legit-cat, lab-falco]
```

`cat /etc/shadow` alerte (code de sortie inchangé) ; `legit-cat` non ; le `cat` standard redéclenche (voisin). Vérifie les drops.

**3) Cilium — allow-list L3/L4 et quarantaine de pod**

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata: {name: lab-api-allow-client, namespace: lab}
spec:
  endpointSelector: {matchLabels: {app: api}}
  ingress:
    - fromEndpoints:
        - matchLabels: {app: client}
      toPorts:
        - ports: [{port: "80", protocol: TCP}]
---
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata: {name: quarantine-attacker, namespace: ir-lab}
spec:
  endpointSelector: {matchLabels: {quarantine: "true"}}
  ingress: []
  egress: []
```

```bash
kubectl -n ir-lab label pod attacker quarantine=true --overwrite   # vérifier qu'aucun autre pod ne porte ce label
kubectl -n ir-lab apply -f quarantine.yaml
hubble observe --namespace ir-lab --verdict DROPPED --last 30
# Retrait : kubectl -n ir-lab delete cnp quarantine-attacker; kubectl -n ir-lab label pod attacker quarantine-
```

---

## Annexe C — Sources primaires

Vérifie la **version**, la **date de consultation** et, si possible, le commit ou le tag : une URL valide ne garantit pas le comportement de ta version. Pour les règlements, cite le texte officiel et fais valider ta lecture par le juridique.

- **Noyau et eBPF** : `docs.kernel.org/bpf/` (verifier, btf, libbpf, `prog_lsm`), `ebpf.io/`, `man bpf(2)`, `kernel.org`, `github.com/torvalds/linux`.
- **Outils bas niveau** : `github.com/libbpf/bpftool`, `github.com/libbpf/libbpf`, `libbpf.readthedocs.io`, `bpftrace.org/docs`, `github.com/bpftrace/bpftrace`, `github.com/iovisor/bcc`.
- **Cilium, Tetragon, Hubble** : `docs.cilium.io` (guide BPF, Hubble), `github.com/cilium/cilium`, `github.com/cilium/hubble`, `tetragon.io/docs` (tracing-policy, selectors, enforcement), `github.com/cilium/tetragon`.
- **Falco** : `falco.org/docs` (sources noyau, règles, exceptions), `github.com/falcosecurity/falco`, `github.com/falcosecurity/charts`, Falcosidekick, Falco Talon (`github.com/falcosecurity`).
- **Kubernetes, sécurité, conformité** : `kubernetes.io/docs` (Pod Security Standards, NetworkPolicy, Security Context, RBAC), `kind.sigs.k8s.io`, `helm.sh/docs`, `opencontainers.org`, `github.com/containerd/containerd`, `github.com/kubernetes-sigs/cri-tools`, pages `man7.org` `seccomp(2)`, `capabilities(7)`, `namespaces(7)`, `cgroups(7)` ; `spiffe.io`, `github.com/spiffe/spire`, `opentelemetry.io/docs`, `prometheus.io/docs`, `attack.mitre.org` ; NIST SP 800-61 Rev. 3 et SP 800-190 (`csrc.nist.gov`) ; DORA `eur-lex.europa.eu/eli/reg/2022/2554/oj` ; NIS2 `eur-lex.europa.eu/eli/dir/2022/2555/oj`.

> ⚠️ Blogs et comparatifs commerciaux ne remplacent ni la documentation officielle, ni le code de la version installée, ni le texte réglementaire.

---

## Annexe D — Aide-mémoire des commandes

Sauf mention contraire : `root` ou `sudo` dans un labo dédié. Les sorties et options varient selon les versions.

📐 **[Schéma : aide au diagnostic eBPF](diagrams/aide-diagnostic-ebpf.svg)**

> ⚠️ **Prudence** : ne supprime jamais un programme ou une map que tu n'as pas créés. Ne détruis pas un pod ou un namespace avant d'avoir collecté et hashé les preuves. `kubectl delete`, `helm uninstall`, `kind delete` et les politiques d'enforcement sont destructifs ou bloquants : vérifie le contexte et le périmètre.

### D.1 Noyau, BTF et capacités

```bash
uname -r; uname -m
test -r /sys/kernel/btf/vmlinux && ls -lh /sys/kernel/btf/vmlinux   # absent : CO-RE/fentry/modern_ebpf bloqués
cat /sys/kernel/security/lsm; stat -fc %T /sys/fs/cgroup           # bpf ; cgroup2fs
cat /proc/sys/kernel/unprivileged_bpf_disabled                     # 2 sur hôte durci
grep -E 'CONFIG_(DEBUG_INFO_BTF|BPF_SYSCALL|BPF_JIT|BPF_LSM|BPF_KPROBE_OVERRIDE)' /boot/config-$(uname -r)
```

### D.2 `bpftool` (lecture seule)

```bash
sudo bpftool prog list; sudo bpftool prog show id <ID>
sudo bpftool prog dump xlated id <ID>        # jited vide si JIT désactivé
sudo bpftool map list; sudo bpftool link list
sudo bpftool btf dump file /sys/kernel/btf/vmlinux format c | head -20
sudo bpftool feature probe kernel | head -60   # helpers/types du noyau courant
```

**Piège** : `list`, `show`, `dump`, `feature probe` sont en lecture seule ; `prog delete` et `map delete` sont dangereux sur un ID inconnu.

### D.3 `bpftrace`

```bash
sudo bpftrace -l 'tracepoint:syscalls:*open*'   # open, openat, openat2
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_execve { printf("%d %s %s\n", pid, comm, str(args->filename)); }'
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat /comm == "cat"/ { @[str(args->filename)] = count(); }'
sudo -u nobody bpftrace -e 'BEGIN { printf("test\n"); }' 2>&1 || true   # doit échouer (EPERM/CAP_BPF)
```

**Pièges** : à `sys_enter_execve`, `comm` est le shell parent ; filtre sur `args->filename`. Préfère `count()`/`hist()` au `printf` par événement ; `timeout -s INT` imprime les maps.

### D.4 `kubectl`

```bash
kubectl config current-context; kubectl get nodes -o wide
kubectl -n <ns> get pods -o wide --show-labels
kubectl -n <ns> get pod <pod> -o jsonpath='{.metadata.uid}{"\n"}'
kubectl -n <ns> get pod <pod> -o jsonpath='{.status.containerStatuses[*].containerID}{"\n"}'
kubectl -n <ns> logs <pod> --all-containers --timestamps --tail=200
kubectl apply --dry-run=server -f <manifest.yaml>; kubectl diff -f <manifest.yaml> || true
```

**Pièges** : un pod `Running` ne prouve pas que le CNI ou l'agent fonctionnent ; `kubectl exec` reste disponible en quarantaine réseau ; un nom de pod est recyclé.

### D.5 Résolution PID → cgroup → conteneur → pod

```bash
PID=<pid_hote>; cat /proc/$PID/cgroup; awk '{print $22}' /proc/$PID/stat   # cgroup v2 ; start_time
CID=$(docker exec <nœud-kind> crictl ps -a --name <conteneur> -q | head -1)
docker exec <nœud-kind> crictl inspect "$CID" | jq -r '.info.pid, .info.runtimeSpec.metadata.name'
sudo ctr -n k8s.io containers list; sudo crictl ps -a
```

**Pièges** : PID conteneur ≠ PID hôte ; retirer `containerd://` avant `crictl` ; `crictl` et `ctr -n k8s.io` diffèrent. Clé : pod UID + container ID + PID hôte + `start_time`.

### D.6 Cilium et Hubble

```bash
cilium status --wait; cilium policy get
cilium hubble port-forward >/dev/null 2>&1 & sleep 1; hubble status
hubble observe --namespace <ns> --last 20
hubble observe --namespace <ns> --verdict DROPPED --last 30
hubble observe --namespace <ns> --protocol DNS --last 20
hubble observe --namespace <ns> --type l7 --last 20
```

**Pièges** : sans relay joignable, `hubble observe` peut ne voir qu'un nœud ou rien ; DNS/L7 ne détaillent que si la visibilité est active ; politiques cumulées.

### D.7 Falco

```bash
kubectl -n falco rollout status ds/falco --timeout=180s
kubectl -n falco logs ds/falco -c falco --tail=150 | grep -iE 'driver|modern|loading rules|error|drop' || true
helm history falco -n falco; helm rollback falco <revision> -n falco
POD=$(kubectl -n falco get pod -l app.kubernetes.io/name=falco -o jsonpath='{.items[0].metadata.name}')
kubectl -n falco port-forward pod/$POD 8765:8765 >/dev/null 2>&1 & sleep 1
curl -s http://127.0.0.1:8765/metrics | grep -iE 'falco|event|drop' | head -30; kill %1
```

**Pièges** : `falco.priority` filtre les règles chargées ; un faible CPU n'exclut pas des drops si l'export ou stdout bloque ; chemins et métriques selon la chart.

### D.8 Tetragon

```bash
kubectl get crd | grep -i tracingpolicy
kubectl get tracingpolicy; kubectl get tracingpolicynamespaced -A
kubectl exec -n kube-system ds/tetragon -c tetragon -- tetra getevents -o compact --pods <pod>
kubectl -n kube-system logs ds/tetragon -c export-stdout --tail=150 | grep -iE 'process_|error|drop'
```

**Pièges** : `TracingPolicy` cluster-scoped, sélecteur vide = tout ; `tetra getevents` est un flux ; `Sigkill` tue le processus courant.

### D.9 Collecte de preuves

```bash
EVID=/tmp/ir-evidence; mkdir -p "$EVID"
date -u +%Y-%m-%dT%H:%M:%SZ | tee "$EVID/collecte_utc.txt"
kubectl -n <ns> get pod <pod> -o yaml > "$EVID/pod.yaml"
kubectl -n <ns> logs <pod> --all-containers --timestamps --tail=1000 > "$EVID/pod-logs.txt" 2>&1 || true
kubectl -n falco logs ds/falco -c falco --timestamps --tail=1000 > "$EVID/falco.log" 2>&1 || true
kubectl -n kube-system logs ds/tetragon -c export-stdout --timestamps --tail=1000 > "$EVID/tetragon.log" 2>&1 || true
hubble observe --namespace <ns> -o json --last 1000 > "$EVID/hubble.json" 2>&1 || true
( cd "$EVID" && sha256sum * > SHA256SUMS && sha256sum -c SHA256SUMS )
```

**Pièges** : copie la file OTel avant rotation ; jamais de jeton en clair (hash ou canari) ; `--timestamps` date la collecte, pas l'événement.

### D.10 Dépannage et nettoyage

| Symptôme | Cause probable | Vérification |
|---|---|---|
| Programme refusé | Verifier, helper, pile > 512 o | `dmesg \| grep -iE 'bpf\|verifier'`, `bpftool feature probe` |
| `modern_ebpf`/`fentry` absent | BTF manquant, noyau ancien | `test -r /sys/kernel/btf/vmlinux`, `uname -r` |
| Kprobe introuvable | Symbole renommé/inliné | `/proc/kallsyms` ; `__x64_sys_execve` / `__arm64_sys_execve` |
| Alertes manquantes | Filtre, `falco.priority`, drops, agent | Logs, métriques, test positif |
| Pods sans réseau après Cilium | `k8sServiceHost`/`Port`, double CNI | `cilium status`, logs `ds/cilium` |
| File OTel qui gonfle | Export bloqué | Métriques d'export, profondeur, disque |

```bash
pgrep -a bpftrace || true; pgrep -af 'hubble observe|port-forward' || true
kubectl delete tracingpolicy <nom> --ignore-not-found
kubectl -n <ns> delete tracingpolicynamespaced <nom> --ignore-not-found
kubectl -n <ns> delete cnp <nom> --ignore-not-found
helm uninstall falco -n falco; helm uninstall tetragon -n kube-system; helm uninstall cilium -n kube-system
kind delete cluster --name <cluster>; rm -rf /tmp/ir-evidence
sudo bpftool prog list | grep -iE 'bpftrace|lab' || true   # ne supprimez jamais les programmes des agents
```

**Pièges** : supprime les politiques cluster-scoped avant un cluster partagé ; conserve les preuves selon la rétention ; arrête port-forwards et `--follow`.

---

## Annexe E — Corrigés des TP et de l'examen

### E.1 Conventions et barème

- **Barème** : questions 10 × 2 = 20 ; exercices 5 × 12 = 60 ; incident 20 ; total 100, seuil **67**.
- **Attendu** : preuve reproductible (commande, sortie, test négatif, interprétation) ; versions et `uname -r` notés. Sans sortie, test négatif, `rapport.md` ou nettoyage, des points sont perdus.

### E.2 TP 1 — BTF, `bpftool`, `bpftrace`, coût, nettoyage

- **Démarche et attendus** : versions, BTF, `bpftool` en lecture seule ; `sys_enter_execve` (`pid`, `comm` souvent `bash`, `str(args->filename)`) ; `openat` filtré `/comm == "cat"/` sur `cat /etc/hostname`. Benchmark 200 000 `openat("/dev/null")` : `@opens = count()` ≈ 200 000, durée supérieure à la référence, `printf` par événement plus coûteux. Négatifs : filtre `comm == "jamais-ce-processus"` muet ; `sudo -u nobody` → `EPERM`/`CAP_BPF` ; `pgrep` vide.
- **Pièges et critères** : filtrer `comm == "ls"` à l'entrée d'`execve` ne matche pas, oublier `str()`, croire qu'un compteur garantit zéro perte, toucher un programme inconnu. Critères : versions/BTF, observations, compteur, delta interprété, négatifs, nettoyage.

### E.3 TP 2 — Appels système, cgroup, réseau, ordonnancement

- **Démarche et attendus** : 1 000 `open("/dev/null")` en Python : `strace -f -e trace=openat` et `bpftrace -c` avec `@opens = count()` donnent ≈ **1 000** (`strace` via `ptrace`, `bpftrace` agrège dans le noyau). `cat /proc/$PY_PID/cgroup` → `0::/...` ; sur K8s, `kubepods` et ID conteneur ; ajouter `start_time` (champ 22 de `stat`).
- **Réseau et ordonnancement** : `tcpconnect -t` montre PID, `curl`, `127.0.0.1:8080` ; fallback `kprobe:tcp_connect { @[comm] = count(); }` ; tentative prouvée même port fermé (corréler `sys_exit_connect` ou HTTP). `runqlat -m 5 1` idle puis sous charge (`yes` × `nproc`) : distribution à droite, p99 en hausse (attente d'ordonnancement, pas latence applicative).
- **Pièges et critères** : `openat2` non tracé, attachement tardif, PID en label, `yes` oubliés. Critères : comptes ≈ 1 000, durées comparées, PID→cgroup, connexion avec destination, négatif, histogrammes, aucun résidu.

### E.4 TP 3 — Falco : `modern_ebpf`, règle, exception, non-blocage

- **Démarche et attendus** : `driver.kind: modern_ebpf`, `tty: true`, `priority: debug` en lab, `customRules` ; logs : driver effectif, règle chargée, aucune erreur. `kubectl exec -it … -- /bin/sh` → alerte `Notice` (TTY) ; sans `-t`, rien. Règle `open/openat/openat2` + `evt.is_open_read=true` + `fd.name=/etc/shadow` + `container` : `cat /etc/shadow` → alerte `WARNING`, code **0** en root : Falco ne bloque pas ; ne pas mettre `evt.arg.res=0`. Exception `[proc.name, container.name]` = `[legit-cat, lab-falco]` : `/tmp/legit-cat` muet, `cat` alerte encore ; documenter propriétaire et revue.
- **Pièges et critères** : exception trop large, règle par défaut confondue avec custom, croire que Falco bloque, ignorer les drops. Critères : driver, alerte shell + négatif sans TTY, alerte custom, code inchangé, exception étroite + voisin, autre fichier négatif, drops, nettoyage.

### E.5 TP 4 — Tetragon : observation et enforcement

- **Observation** : CRD `tracingpolicies.cilium.io` et `tracingpoliciesnamespaced.cilium.io` ; `TracingPolicyNamespaced` `sys_execve` + `matchArgs` `/tmp/lab-exec` + `Post` → `process_kprobe` (pod, processus, parent) ; `/tmp/lab-ok` muet (si besoin `__x64_sys_execve`/`__arm64_sys_execve`, `syscall: false`).
- **Fichier et enforcement** : `security_file_permission` (`return: true`, `MAY_READ` = 4) sur `/etc/shadow` → `cat`, rien pour `/etc/hostname` (overlay, lectures partielles). `tcp_connect` + `Post` sur `/dev/tcp/1.1.1.1/80` → `bash` vers `1.1.1.1:80`. `Sigkill` sur `/tmp/lab-deny` → `deny_exit=137`, `should-not-run` jamais affiché ; `/tmp/lab-ok` et `true` à 0 ; retrait → `after_rollback=0`.
- **Pièges et critères** : politique globale sans sélecteur ; `Sigkill` sur `write` n'annule pas les octets écrits (hook antérieur ou `Override` testé) ; cluster-scoped oubliée. Critères : événements conformes, négatifs absents, code 137, voisin intact, rollback, nettoyage.

### E.6 TP 5 — Cilium, Hubble, L3/L4, L7/DNS, WireGuard

- **Bases et L3/L4** : kind `disableDefaultCNI: true`, `kubeProxyMode: none`, `kubeProxyReplacement=true` + `k8sServiceHost`/`k8sServicePort` ; Hubble et relay ; `cilium status --wait` OK ; `avant=200`. CNP ingress `app=api` autorisant `app=client` TCP/80 : `client=200`, intrus en échec, Hubble `DROPPED` (`POLICY_DENIED`) ; ingress seule ne restreint pas l'egress.
- **L7, DNS, WireGuard** : L7 `GET /` → `GET_root=200`, `GET_admin=403`, `POST_root=403` ; **404** = nginx a répondu (règle L7 inactive). DNS : egress `kube-dns` UDP/53 avec `matchPattern: "*.lab.svc.cluster.local."`, plus TCP/80 vers `api` ; nom interne résout, `example.com` refusé (nom jamais résolu). `encryption.enabled=true`, `type=wireguard` → `Encryption: Wireguard`, `cilium_wg0`, trafic 200 ; mesurer CPU/MTU.
- **Rollback et critères** : supprimer les politiques, tester une nouvelle connexion (conntrack), `cilium policy get`. Pièges : double CNI, `404` pris pour un blocage, port-forward oublié, politiques cumulées. Critères : client autorisé, intrus `DROPPED`, L7 200/403/403, DNS, WireGuard, cluster supprimé.

### E.7 TP 6 — Chaîne d'attaque, corrélation, confinement, rapport

- **Scénario et sources** : `attacker` avec `attacker-sa` ; lecture du jeton (préfixe haché, **jamais publié**), `curl` vers `c2/leak?d=CANARI` ; nginx journalise. Falco `IR token read` (`CRITICAL`) prouve l'ouverture, pas le contenu ; Tetragon `sys_execve` `/usr/bin/curl` prouve l'exécution, pas le succès HTTP ; Hubble `attacker -> c2:80` `ALLOWED` prouve la décision datapath, pas le payload ; nginx confirme la réception ; négatif `sleep 1`.
- **Confinement et rapport** : collecter avant action (pod YAML, UID, container ID, logs, Hubble JSON, nginx), UTC, SHA-256. CNP `ingress: []`/`egress: []` sur `app=attacker` : `curl` échoue, `DROPPED`, pod `Running` ; vérifier les autres pods. Révoquer SA/jetons, vérifier RBAC ; rapport UTC (périmètre, chronologie, ATT&CK, détections, confinement, hashes, limites, remédiations) ; aucun jeton en clair ; nettoyage.
- **Pièges et critères** : supprimer avant collecte, publier un jeton, confondre `ALLOWED` et exfiltration, quarantaine trop large, oublier la révocation. Critères : trois sources corrélées pod + UTC, preuves hashées, `DROPPED`, pod `Running`, rapport complet, aucun secret.

### E.8 Examen — 10 questions courtes

#### Q1 — Kprobe `vfs_write`, tracepoint ou hook LSM ?

<details><summary>Voir la réponse</summary>

Kprobe : voit fichier et buffer, mais symbole instable et coût élevé ; tracepoint `sys_enter_write` : stable, moins cher, mais descripteur seul, sans chemin. Hook LSM : au point de décision, voit la permission et peut refuser (BPF LSM, `CONFIG_BPF_LSM`, `lsm=bpf`). Pour une écriture sensible, privilégie le LSM ; sinon kprobe filtré par cgroup, fragilité documentée, écritures partielles testées.

</details>

#### Q2 — Maps, ring buffer et pertes

<details><summary>Voir la réponse</summary>

Maps : agrégation d'état noyau (idéalement per-CPU). Ring buffer : transport vers l'utilisateur (réservation, copie, notification, traitement). Un buffer plus grand absorbe les rafales ; si le producteur dépasse durablement le consommateur, `bpf_ringbuf_reserve` échoue ou des événements sont perdus, sans backpressure. Surveille drops, file et retard ; `drops=0` local ne couvre pas collecteur ni SIEM.

</details>

#### Q3 — `modern_ebpf` contre `kmod`, exception Falco

<details><summary>Voir la réponse</summary>

`modern_ebpf` embarque des programmes CO-RE utilisant le BTF du noyau : pas d'en-têtes à compiler, simple sur noyaux récents (généralement ≥ 5.8 avec BTF). `kmod` compile un module contre les en-têtes du noyau cible : repli intrusif, cassant après mise à jour. Une exception cible des champs étroits (binaire, namespace, conteneur, arguments), avec justification, propriétaire, date de revue et test voisin.

</details>

#### Q4 — `Post`, `Sigkill`, `Override`

<details><summary>Voir la réponse</summary>

`Post` laisse l'opération se dérouler et émet un événement. `Sigkill` envoie SIGKILL au processus courant (137), enforcement brutal ; un sélecteur large tue un processus légitime. `Override` force la valeur de retour (`argError: -1`) sur un hook compatible (`CONFIG_BPF_KPROBE_OVERRIDE`, LSM `fmod_ret`). Un `Sigkill` sur `write` n'annule pas les octets déjà écrits : hook de décision antérieur (LSM, `security_file_permission`) ou `Override` testé.

</details>

#### Q5 — CiliumNetworkPolicy et identités

<details><summary>Voir la réponse</summary>

Cilium dérive une identité de sécurité des labels d'un endpoint et l'utilise dans le datapath ; la CNP sélectionne par labels et autorise selon identités, ports, protocoles. Une direction sélectionnée devient allow-list : seuls les flux autorisés par l'union des politiques passent, d'où prévoir DNS, sondes et flux légitimes. L'identité n'est pas une IP (IP recréées, NAT). Vérifie avec `cilium policy get` et Hubble.

</details>

#### Q6 — Ce que Hubble voit et ne voit pas

<details><summary>Voir la réponse</summary>

Hubble voit les flux du datapath : labels/identités, namespaces, IP, ports, protocoles, `ALLOWED`/`DROPPED`, raison de politique, et selon configuration DNS et L7. Preuve : `DROPPED` d'un intrus vers `api:80` (`POLICY_DENIED`) ou `GET /` autorisé et `GET /admin` refusé. Il ne voit ni fichiers, ni processus, ni syscalls, ni logs applicatifs, ni payload TLS sans visibilité TLS, ni flux hors datapath (`hostNetwork`). `ALLOWED` ne prouve pas que le serveur a traité la requête.

</details>

#### Q7 — Clés de corrélation et fenêtre temporelle

<details><summary>Voir la réponse</summary>

Clés stables : cluster/tenant, namespace + pod UID (pas le nom), container ID, nœud, cgroup, ServiceAccount, PID hôte + `start_time`, `exec_id`, `requestID` d'audit, IP du pod au moment du flux et destination. Relie Falco, Tetragon et Hubble par pod UID/container ID et ordre causal (lecture → exécution → connexion), dans une fenêtre courte définie par la latence max observée, pas « même minute ». Normalise en UTC, documente la dérive NTP ; déduplique le même fait (source/empreinte) ; en cas de doute, « corrélation probable ».

</details>

#### Q8 — Chaîne de preuve après lecture d'un jeton

<details><summary>Voir la réponse</summary>

Collecte l'événement brut et son contexte : source, UTC, règle, pod UID, container ID, image digest, nœud, processus (PID, `start_time`, parent, cmdline), fichier, utilisateur, résultat. Préserve l'état volatil avant suppression : spec et statut du pod, logs, `crictl inspect`, audit API du SA, flux et logs du collecteur. Chaque artefact est hashé SHA-256, horodaté, stocké en WORM à accès restreint, avec qui a collecté quoi, quand et pourquoi. Jamais de jeton en clair ; une preuve défendable établit origine, intégrité, complétude et chaîne de custody.

</details>

#### Q9 — Volume et maîtrise des coûts

<details><summary>Voir la réponse</summary>

`4 000 × 900 × 86 400 = 311 040 000 000` octets/jour, soit ≈ **311 Go/jour** (≈ 290 GiB/jour, ≈ 8,5 TiB/mois) avant en-têtes, index, réplication et normalisation. Levier 1 : rétention et routage par valeur (chaud court, froid/WORM pour les preuves, agrégats pour le bruit), compression. Levier 2 : réduire à la source sans perdre les signaux critiques (filtrage/agrégation, déduplication avant SIEM, échantillonnage des télémétries non critiques, jamais les sources critiques) et mesurer avant/après.

</details>

#### Q10 — Limites d'une plateforme multi-tenant à DaemonSets eBPF partagés

<details><summary>Voir la réponse</summary>

Agents privilégiés sur chaque nœud, voyant tous les tenants : un bug, une politique trop large ou une compromission affecte tout le nœud, d'où isolement des tenants sensibles sur nœuds/clusters dédiés et RBAC strict. Un pipeline partagé peut mélanger les événements et une politique cluster-wide impacter plusieurs tenants : politiques namespacées, sélecteurs explicites, séparation des flux et tests inter-tenants. Un tenant peut saturer buffer, CPU ou collecteur et faire perdre des événements aux autres : budgets, quotas, filtrage à la source, surveillance des pertes par tenant. Une mise à jour d'agent ou de CRD touche tous les tenants : canari, versions épinglées, tests, rollback.

</details>

📐 **[Schéma : plateforme multi-tenant](diagrams/plateforme-multi-tenant.svg)**

### E.9 Examen — exercices A à E (5 × 12 points)

- **A — eBPF et observabilité runtime.** Pod `lab-obs` (`exam-obs`), boucle 20 s (`/bin/true`, `cat /etc/hostname`, `sleep 0.2`) ; filtre **cgroup** (`cgroupid`), pas PID du shell. Attendu : 80–100 itérations, **240–300 `execve`**, 80–100 ouvertures de `/etc/hostname` plus le chargeur dynamique. Mesurer volume, CPU, pertes ; comparer sans filtre ; négatif autre pod ; `pgrep` vide ; limites (charge synthétique, agrégation, cgroup, attachement tardif, comptage ≠ latence). Barème : filtrage/portée 4, volume 3, coût/pertes 3, limites 2.
- **B — Falco.** Driver `modern_ebpf`, règle `Exam Read Shadow in Container` (`open/openat/openat2`, `evt.is_open_read=true`, `fd.name=/etc/shadow`, `container`), sans `evt.arg.res=0` ; exception `[proc.name, k8s.ns.name, container.name]` = `[legit-reader, exam-falco, lab-falco]` ; `cat` déclenche encore, code inchangé ; barème : driver 3, règle 3, exception/test 3, non-blocage/pertes 3.
- **C — Tetragon.** `/tmp/exam-deny` et `/tmp/exam-ok` ; `Post` namespacé sur `sys_execve` : événement pour `exam-deny`, rien pour `exam-ok`, `should-not-run` s'affiche ; `Sigkill` : `deny_exit=137`, `ok_exit=0`, `alive_exit=0`, pod `Running` ; suppression → `after_rollback=0` ; risque analysé. Barème : observation 3, positif/négatif 3, enforcement 3, rollback/risque 3.
- **D — Cilium/Hubble.** Connectivité initiale A↔B ; allow-list dans les deux sens (`app-b` accepte `app-a:80`, `app-a` sort vers `app-b:80` + DNS) ; `b_vers_a` et sortie externe échouent, Hubble `DROPPED` ; option L7 200/403/403 ; DNS interne OK/externe refusé sur nom jamais résolu ; retrait et test sur nouvelle connexion. Barème : connectivité 2, allow-list 4, refus/négatif 3, rollback/risque 3.
- **E — Détection, corrélation, confinement, preuves.** `attacker` porte le même SA `victim-sa` (un pod ne lit pas le FS d'un autre sans accès supplémentaire), préfixe de jeton haché, `curl` avec canari, réception `sink`. Tableau UTC avec pod UID/container ID/`exec_id`, faits distincts (lecture, exécution, flux, requête) vs doublons (alerte SIEM dérivée) ; alerte avec `correlation_id` ; quarantaine `ingress: []`/`egress: []` (pod `Running`, `DROPPED`) ; preuves hashées et journal de décision. Barème : scénario 2, corrélation 3, alerte/dédup 2, confinement 3, collecte/chronologie 2.

### E.10 Examen — cas d'incident Meridian Quant (20 points)

- **Q1 — Triage et chronologie (6 pts).** `prod-node-2` avance de **+3 s** (retrancher 3 s) ; exports en **UTC+02** avec suffixe `Z` contradictoire. Deux lectures : locale +02 puis −3 s (Falco `07:30:59Z`, Tetragon `07:31:00Z`, Hubble `07:31:02Z`) ou champ déjà UTC puis −3 s (`09:30:59Z`, `09:31:00Z`, `09:31:02Z`). Avec la première, l'audit `get secrets` à `09:32:10Z` arrive ~2 h après ; avec la seconde, ~1 min 8 s. Signaler l'ambiguïté sans trancher sans logs bruts, epoch et config des agents. Lecture du jeton (`T1552.001`/`T1528`), `execve curl` (`T1059.004`, puis `T1071.001`/`T1041` selon usage), flux `ALLOWED` vers `10.244.4.17:443` (IP privée ; `telemetry-sync.example.net` ne prouve pas une exfiltration), `get secrets` par le SA (fait API distinct, `responseStatus` manquant), rollback et suppression (réponse opérationnelle, pas action ATT&CK). `ALLOWED` ne prouve ni payload ni exfiltration.
- **Q2 — Collecte, confinement, décision (6 pts).** **Ne pas supprimer le pod** : geler les actions destructrices ; quarantaine réseau ciblant uniquement l'ancien pod (vérifier que `risk-worker-8d2` n'est pas touché) ; collecter et hasher avant suppression ; révoquer/rotationner SA et secrets ; délimiter le périmètre ; tuer un processus seulement si dommage actif incontrôlable ; journaliser chaque décision en UTC. Ne pas supprimer namespace/nœud, ne pas se fier au seul rollback, ne pas lancer de commandes arbitraires, ne pas supprimer le SA avant d'avoir capturé les métadonnées RBAC. Faits manquants : pod UID, container ID, image digest, `exec_id`, IP du pod, arbre de processus, RBAC réel, audit complet (`requestID`, `user`, `sourceIPs`, `responseStatus`), identité de `10.244.4.17`, contenu du flux, file OTel, détail des drops, preuves avant suppression, sort du nouveau pod.
- **Q3 — Détection, corrélation, limites (4 pts).** File OTel de **312 Mo**, exports en échec depuis `09:20Z`, **14 drops Tetragon** depuis `09:00Z` (pas forcément sur l'incident), `Falco drops=0` ne couvre que Falco, pod supprimé à `09:36:20Z`, pas de `correlation_id`, pas de visibilité L7/TLS. Détection **réelle mais incomplète**, chronologie **probable**, impact **potentiel non confirmé**. Corréler par pod UID, container ID, `exec_id`, UTC et destination ; dédupliquer par source/empreinte ; compléter par audit API et filtrage réseau.
- **Q4 — Audit, communication, amélioration (4 pts).** Dossier de preuves indexé (source, UTC, hash, custody, décisions), plan de communication (garde, SOC, CISO/risque/juridique, exploitation), un seul porte-parole, pas d'attribution prématurée, validation juridique DORA/NIS2 (pas de conformité automatique). Correctifs : UTC forcé + NTP (cible inférieure à 100 ms), suppression des fuseaux ambigus, surveillance des exports et de la file (alerte en moins de 5 min, file sous 80 %), légal hold/collecte auto/WORM. Barème : Q1 6, Q2 6, Q3 4, Q4 4.

### E.11 Barème et pièges de notation

| Partie | Attendu | Points |
|---|---|---|
| Questions 1–10 | 10 × 2 : fond, compromis et exemple concret | 20 |
| Exercices A–E | 5 × 12 : preuves, positif/négatif, rollback, limites | 60 |
| Incident | Triage 6, collecte/confinement 6, corrélation 4, audit 4 | 20 |
| **Total** | **Seuil de réussite : 67/100** | **100** |

**Pièges** : additionner heures locales et UTC ou appliquer la dérive de 3 s à l'audit/SIEM sans justification ; présenter une conversion unique comme certaine ; compter alerte SIEM et événement brut comme deux faits ; conclure à une exfiltration parce que Hubble affiche `ALLOWED` ; supprimer immédiatement le pod ou réinitialiser le nœud ; oublier la révocation/rotation du jeton ; ignorer les pertes Tetragon/OTel ou l'absence de `correlation_id` ; promettre une conformité DORA/NIS2 automatique ; publier un jeton.

---

## 🧾 Formulaire de poche

| Notion | Formule ou règle | Piège |
|---|---|---|
| **Coût d'une sonde** | Hook + programme + filtrage + transport + traitement utilisateur ; croît avec la fréquence du hook. | Filtrer réduit le volume remonté, **pas** le coût du hook ; regarder le p99, pas la moyenne. |
| **Pile et ring buffer** | Pile 512 o ; ring buffer en puissance de 2, absorbe les rafales. | Dépasser la pile fait rejeter ; pas de débit garanti ni de backpressure ; pertes silencieuses sans rejeu. |
| **Débit d'événements** | `N events/s × Taille × 86 400 s` ; `4 000 × 900 × 86 400 = 311 040 000 000 o/j` ≈ **311 Go/j** ≈ **290 GiB/j** ≈ **8,5 TiB/mois**. | Ordre de grandeur avant en-têtes, index, réplication, normalisation. |
| **Cardinalité / sampling** | Agréger par service, conteneur, code retour, chemin normalisé. | Jamais `pid`, `fd.name` ou IP en label Prometheus ; sampling rate un événement rare de sécurité. |
| **Budget CPU / SLO** | Mesurer avant/après sur charge représentative (CPU agent, p99, drops, volume) ; SLI mesure, SLO objectif sur fenêtre, budget d'erreur = marge. | Un SLO de disponibilité ne remplace pas un SLO de perte d'événements ; pas de SLO sans source, propriétaire ni action. |
| **RPO / RTO** | Perte maximale / durée de reprise maximale. | RPO de 5 min exige une réplication testée ; RTO non chronométré ≠ preuve. |
| **Rétention / preuve** | Par classe ; source, UTC, SHA-256, accès restreint, restauration testée. | Trop courte, elle détruit la preuve ; illimitée, elle coûte ; WORM non restauré = hypothèse. |
| **Codes de sortie** | `Sigkill` → **137** ; `SIGTERM` → **143**. | `Sigkill` peut suivre un effet partiel ; n'empêche pas une écriture déjà commencée. |
| **Versions et capacités** | Boucles bornées 5.3+ ; `fentry` 5.5+ ; ring buffer et `CAP_BPF` 5.8+ ; BPF token 6.9+ ; `CAP_SYS_ADMIN` ancien régime. | `modern_ebpf` : BTF + noyau généralement ≥ 5.8 ; capacités non interchangeables ; conteneur eBPF = confiance hôte. |
| **Horloges / corrélation** | UTC, NTP, cible inférieure à 100 ms ; fenêtre = latence max observée. | Nœud en avance de 3 s → retrancher 3 s ; `Z` contredit `node-local+02` ; pas de jointure « même minute ». |
| **Clés / faits** | Pod UID + container ID + `exec_id` + `start_time` ; dédup `(source, source_event_id)`. | Nom de pod recyclé ; deux sources sur la même action ≠ deux faits ; `ALLOWED` ≠ exfiltration. |
| **Modes d'action** | Falco alerte ; Tetragon `Post` observe, `Sigkill` tue, `Override` refuse ; Cilium allow-list par identité. | Alerte absente ≠ rien si drops/agent en échec ; namespace ≠ frontière complète. |
