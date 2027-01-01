# Annexe B : Checklists et modèles

<!-- ESSENTIEL:DEBUT -->
## En bref

Cette annexe fournit des listes de contrôle opérationnelles et des modèles YAML prêts à adapter. Elle complète les modules 1 à 9 : **Falco alerte sans bloquer par défaut**, **Tetragon peut enforcement dans le noyau**, **Cilium porte le CNI et les politiques réseau**. Les noms de champs, de ports, de métriques et d'options varient selon les versions : vérifiez-les dans votre environnement et documentez la version utilisée. À valider avant tout TP ou déploiement de capteur eBPF.

## Parcours du chapitre

- B.1 Checklist de prérequis eBPF
- B.2 Checklist de déploiement Falco
- B.3 Checklist de déploiement Tetragon
- B.4 Checklist de déploiement Cilium et Hubble
- B.5 Checklist de durcissement des sondes
- B.6 Checklist de détection et de réponse
- B.7 Checklist de preuves d'audit
- B.8 Modèles YAML
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Cette annexe fournit des listes de contrôle opérationnelles et des modèles YAML prêts à adapter. Elle complète les modules 1 à 9 : **Falco alerte sans bloquer par défaut**, **Tetragon peut enforcement dans le noyau**, **Cilium porte le CNI et les politiques réseau**. Les noms de champs, de ports, de métriques et d'options varient selon les versions : vérifiez-les dans votre environnement et documentez la version utilisée.

> **Avertissement**
> Tous les modèles sont destinés à un laboratoire ou à une revue préalable. Ne déployez jamais une politique d'enforcement, une politique réseau en allow-list ou une règle de blocage sans test positif, test négatif, test de non-régression, mesure de coût et plan de retour arrière. Les noms d'objets et les chemins doivent être adaptés à votre périmètre.

## B.1 Checklist de prérequis eBPF

À valider avant tout TP ou déploiement de capteur eBPF.

### Hôte et noyau

- [ ] Noyau et architecture notés (`uname -r`, `uname -m`) ; version minimale vérifiée pour chaque outil (BPF LSM, ring buffer, `modern_ebpf`, `fentry`).
- [ ] BTF disponible et lisible : `test -r /sys/kernel/btf/vmlinux` ; taille cohérente (`ls -lh`).
- [ ] Options noyau utiles connues : `CONFIG_DEBUG_INFO_BTF`, `CONFIG_BPF_SYSCALL`, `CONFIG_BPF_JIT`, `CONFIG_BPF_EVENTS`, `CONFIG_BPF_LSM` si LSM, `CONFIG_NET_CLS_BPF`/`CONFIG_NET_ACT_BPF` si tc, `CONFIG_BPF_KPROBE_OVERRIDE` si `Override` sur kprobe.
- [ ] `lsm=` et `/sys/kernel/security/lsm` vérifiés pour BPF LSM ; ne pas supposer que `CONFIG_BPF_LSM` suffit.
- [ ] `unprivileged_bpf_disabled` lu : `2` attendu sur un hôte durci ; tout `0` est documenté et accepté par une revue sécurité.
- [ ] `bpffs` monté si épinglage : `mount | grep bpf`, sinon `mount -t bpf bpf /sys/fs/bpf` dans le lab.
- [ ] Groupe `bpf`/`perf` ou capacités adaptées disponibles ; limitation `memlock` vérifiée sur les noyaux anciens (`ulimit -l`).
- [ ] Espace disque, RAM et nombre de vCPU suffisants pour le cluster de lab (kind, Falco, Tetragon, Cilium).

### Outils et versions

- [ ] `bpftool version`, `bpftrace --version`, `kubectl version`, `helm version`, `kind --version`, `jq --version` notés.
- [ ] CLI `cilium`, `hubble`, `tetra` disponibles ou chemins d'installation documentés ; versions alignées sur les composants du cluster.
- [ ] Distribution et paquets connus (`bpftool`, `bpftrace`, `bcc-tools`, `linux-tools-$(uname -r)`, en-têtes noyau si `kmod`).
- [ ] Driver Falco cible choisi (`modern_ebpf`, `auto`, `kmod`) et compatibilité testée sur le noyau cible.
- [ ] Versions des charts Helm et des images épinglées ; notes de version lues pour les changements de CRD et de format d'événement.
- [ ] Runtime de conteneurs identifié (`containerd`, `cri-o`, `docker`) et endpoint CRI connu pour `crictl`.

### Privilèges et sécurité

- [ ] Un compte non privilégié ne peut pas charger de programme eBPF (`rôle` et `unprivileged_bpf_disabled` testés).
- [ ] Accès aux DaemonSets privilégiés (Falco, Tetragon, Cilium) restreint par RBAC ; aucun namespace applicatif ne peut modifier les politiques globales.
- [ ] Namespaces et étiquettes de tenant prêts ; `Pod Security` évalué (`restricted` pour les charges applicatives).
- [ ] Clés, jetons et secrets absents des dépôts, des valeurs Helm et des journaux de test.
- [ ] Périmètre de test jetable ou cluster kind dédié ; aucun test sur un poste partagé ou un serveur de production.
- [ ] Plan de nettoyage connu : arrêt des outils propres, suppression des politiques, des namespaces et des clusters.

### Commandes de vérification

```bash
uname -r
uname -m
test -r /sys/kernel/btf/vmlinux && ls -lh /sys/kernel/btf/vmlinux
cat /proc/sys/kernel/unprivileged_bpf_disabled
cat /sys/kernel/security/lsm 2>/dev/null || true
mount | grep -E 'bpf|tracefs' || true
command -v bpftool bpftrace kubectl helm kind jq cilium hubble tetra gcc
bpftool version
bpftrace --version
grep -E 'CONFIG_(DEBUG_INFO_BTF|BPF_LSM|BPF_KPROBE_OVERRIDE|BPF_JIT)' /boot/config-$(uname -r) 2>/dev/null || true
```

## B.2 Checklist de déploiement Falco

### Avant déploiement

- [ ] Driver choisi et testé : `modern_ebpf` recommandé sur noyau récent avec BTF ; `auto` en repli ; `kmod` seulement si nécessaire et documenté.
- [ ] Namespace, release Helm, version chart et image Falco épinglées.
- [ ] `falco.priority` défini consciemment (en lab `debug` pour tout charger ; en production, seuil choisi et documenté).
- [ ] Sortie choisie : stdout JSON ou gRPC/HTTP vers Falcosidekick/SIEM ; pas de stdout bloqué par un collecteur lent.
- [ ] Règles personnalisées relues : noms uniques, pas de doublon avec le ruleset par défaut, macros et listes définies.
- [ ] Exceptions relues : étroites, nommées, avec propriétaire, date de revue/expiration et test voisin.
- [ ] Collecteur Kubernetes (`k8s-metacollector`/plugin `k8smeta`) ou champs disponibles vérifiés ; champs manquants connus.
- [ ] Rétention et redaction des journaux décidées ; pas de jetons en clair dans les sorties.
- [ ] Ressources CPU/mémoire demandées et limites définies ; nœuds de trading éventuellement dédiés.

### Déploiement et vérification

- [ ] `helm install` ou `helm upgrade` avec `-f values.yaml` versionné ; `helm history` disponible pour rollback.
- [ ] DaemonSet en `Running` sur tous les nœuds attendus ; nombre de pods prêts = nombre de nœuds attendus.
- [ ] Journaux de démarrage : driver effectif, règles chargées, aucune erreur de syntaxe ou de chargement.
- [ ] Test positif : alerte attendue émise avec les bons champs (pod, conteneur, proc, fichier, priorité).
- [ ] Test négatif : cas légitime non alerte ou exception étroite efficacité prouvée.
- [ ] Test voisin : un processus proche non excepté déclenche toujours.
- [ ] Preuve de non-blocage : la commande détectée s'exécute et son code de retour est cohérent.
- [ ] Drops vérifiés dans les journaux/métriques ; cause documentée si non nul.
- [ ] Rollback testé (révision Helm précédente ou valeurs sans la règle).

### Commandes de vérification

```bash
kubectl -n falco rollout status ds/falco --timeout=180s
kubectl -n falco get pods -o wide
kubectl -n falco logs ds/falco -c falco --tail=100 | grep -iE 'driver|modern|loading rules|error|drop' || true
helm history falco -n falco
# Vérification des règles chargées (adapter le conteneur et le chemin à la chart)
kubectl -n falco exec ds/falco -c falco -- sh -c 'ls /etc/falco/rules.d/ 2>/dev/null || true'
# Métriques internes si le webserver Falco est activé (port et noms à vérifier)
FALCO_POD=$(kubectl -n falco get pod -l app.kubernetes.io/name=falco \
  -o jsonpath='{.items[0].metadata.name}')
kubectl -n falco port-forward pod/"$FALCO_POD" 8765:8765 >/dev/null 2>&1 &
PF_PID=$!
sleep 1
curl -s http://127.0.0.1:8765/metrics | grep -iE 'falco|event|drop' | head -30 || true
kill "$PF_PID" 2>/dev/null || true
```

## B.3 Checklist de déploiement Tetragon

### Avant déploiement

- [ ] Noyau ≥ 5.3 (5.15+ recommandé), BTF disponible, CRD Tetragon compatibles avec la version du chart.
- [ ] Version du chart et de l'image épinglées ; notes de version lues (CRD, actions, format d'événement).
- [ ] Politiques rédigées en `Post` d'abord ; aucune action `Sigkill`, `Signal` ou `Override` sans revue.
- [ ] Portée choisie : `TracingPolicyNamespaced` ou `TracingPolicy` avec `podSelector`/`matchWorkloads`/`matchNamespaces`.
- [ ] Sélecteurs étroits : chemin exact, argument typé correctement, index vérifié ; pas de sélecteur vide sur un hook chaud.
- [ ] Pods de test identifiés et jetables ; binaire de test dans un chemin unique (`/tmp/...`).
- [ ] RBAC restreint pour créer/modifier/supprimer les `TracingPolicy` ; accès à `kube-system` et aux DaemonSets protégé.
- [ ] Export des événements (`export-stdout`, gRPC, OTel) dimensionné ; rétention et redaction définies.
- [ ] Plan de rollback : suppression ou modification de la politique, retour en `Post`, preuve de test.

### Déploiement et vérification

- [ ] CRD présentes : `tracingpolicies.cilium.io`, `tracingpoliciesnamespaced.cilium.io`.
- [ ] DaemonSet `tetragon` prêt sur tous les nœuds ; conteneurs `tetragon` et `export-stdout` sains.
- [ ] Politique acceptée : `kubectl get tracingpolicy` / `kubectl get tracingpolicynamespaced -n <ns>` ; pas d'erreur de chargement dans les journaux de l'agent.
- [ ] Test positif : événement observé avec le bon pod, le bon processus, le bon argument et l'action attendue.
- [ ] Test négatif : un binaire ou un chemin voisin ne produit pas d'événement.
- [ ] Pour l'enforcement : code de sortie attendu (`137` pour `SIGKILL`, `143` pour `SIGTERM`), processus légitime intact, shell/pod toujours vivant.
- [ ] Rollback testé : suppression de la politique, exécution redevenue possible, preuve conservée.
- [ ] Drops `ringbuf` et volume d'événements surveillés ; agent non saturé.
- [ ] Coût mesuré sur les hooks chauds (`sys_execve`, `tcp_connect`, `security_file_permission`).

### Commandes de vérification

```bash
kubectl get crd | grep -i tracingpolicy
kubectl -n kube-system rollout status ds/tetragon --timeout=180s
kubectl -n kube-system get pods -l app.kubernetes.io/name=tetragon -o wide
kubectl -n kube-system logs ds/tetragon -c tetragon --tail=100
kubectl -n kube-system logs ds/tetragon -c export-stdout --tail=50
kubectl get tracingpolicy
kubectl get tracingpolicynamespaced -A
kubectl describe tracingpolicy <nom-politique>
```

## B.4 Checklist de déploiement Cilium et Hubble

### Avant déploiement

- [ ] Mode d'installation choisi : CNI principal ou complément ; si Cilium est CNI, le CNI par défaut est désactivé (`disableDefaultCNI`) et `kubeProxyReplacement` est décidé.
- [ ] Paramètres réseau validés : `podSubnet`, MTU, tunnel ou routage natif, chiffrement éventuel, `ipam.mode`.
- [ ] `k8sServiceHost` et `k8sServicePort` connus si `kubeProxyReplacement=true` ; adresse de l'API joignable depuis les pods.
- [ ] Versions chart/images épinglées ; compatibilité Kubernetes/Cilium/Hubble vérifiée ; CRD lues avant mise à jour.
- [ ] Hubble activé (relay, UI selon besoin) ; port-forward ou exposition maîtrisée ; accès à l'API Hubble restreint.
- [ ] Politiques existantes (Cilium et Kubernetes) inventoriées ; labels des pods et namespaces vérifiés.
- [ ] Règles DNS et sorties métier recensées avant toute allow-list ; plan de test positif/négatif.
- [ ] Chiffrement (WireGuard/IPsec) évalué : MTU, CPU, conformité, clés, test de latence.
- [ ] Rétention et export Hubble décidés ; pas de collecte de payloads sensibles par défaut.

### Déploiement et vérification

- [ ] `cilium status --wait` : Cilium, Operator et Hubble `OK` ; encryption affichée si activée.
- [ ] Tous les nœuds couverts ; `kubectl get ciliumendpoints -A` montre des endpoints prêts.
- [ ] Connectivité initiale prouvée avant toute politique (`curl` vers chaque service concerné).
- [ ] Politique appliquée : test autorisé réussi, test refusé échoue, verdict `DROPPED` visible dans Hubble.
- [ ] DNS interne autorisé, nom externe non autorisé refusé ; cache vidé ou nom jamais résolu utilisé pour le test négatif.
- [ ] L7 ciblé (si activé) : méthode et chemin autorisés/refusés, codes HTTP attendus ; TLS non terminé documenté comme angle mort.
- [ ] Portée vérifiée : politique limitée au namespace ou aux labels prévus ; pas de CCNP non revue.
- [ ] Rollback testé : suppression des politiques, retour au comportement antérieur, preuve conservée.
- [ ] Drops/pertes Hubble et saturation des agents surveillés.

### Commandes de vérification

```bash
cilium status --wait
cilium config view | grep -Ei 'kube-proxy|tunnel|encryption|hubble|identity'
kubectl get ciliumendpoints -A -o wide
kubectl get cnp -A
kubectl get ccnp 2>/dev/null || true
kubectl get networkpolicy -A
cilium hubble port-forward >/dev/null 2>&1 &
sleep 1
hubble status
hubble observe --namespace <ns> --last 20
hubble observe --namespace <ns> --verdict DROPPED --last 20
```

## B.5 Checklist de durcissement des sondes

- [ ] Choisir le hook le plus stable et le moins fréquent qui répond au besoin ; éviter les kprobes sur des fonctions très chaudes sans filtre.
- [ ] Filtrer au plus près de l'événement : cgroup, PID, chemin, argument, binaire, namespace, label ; ne pas compter sur `grep` aval.
- [ ] Préférer compteurs, histogrammes et maps per-CPU pour les événements fréquents ; remonter l'événement individuel seulement si nécessaire.
- [ ] Événements individuels : ring buffer dimensionné, consommateur rapide, sortie non bloquante, batch raisonnable ; pas de `printf` par événement en production.
- [ ] Surveiller les pertes (`drops`) et la santé de l'agent ; alerter sur toute perte des sources critiques.
- [ ] Éviter `bpf_trace_printk` en production ; éviter les chaînes et opérations coûteuses dans le noyau.
- [ ] Maps bornées (`max_entries`), préférer `LRU_HASH` pour les flux ; vérifier `bpftool map list` et la mémoire noyau.
- [ ] Aucune donnée sensible inutile dans les événements (jetons, mots de passe, arguments complets) ou redaction ciblée avant export.
- [ ] Politiques et règles versionnées, testées positivement, négativement et en non-régression.
- [ ] Portée minimale : namespace, sélecteur de pod, labels ; pas de politique cluster-wide sans revue et canari.
- [ ] Enforcement uniquement après observation, avec rollback testé et journal de décision.
- [ ] Respecter les capacités minimales ; ne jamais exposer un DaemonSet privilégié à un utilisateur non fiable.
- [ ] Coût mesuré sur charge représentative : CPU agent, latence p99, drops, volume SIEM ; documenter le budget.
- [ ] Compatibilité testée sur chaque noyau cible ; prévoir un test de chargement avant rollout.

```bash
# Inventaire en lecture seule
bpftool prog list
bpftool map list
bpftool link list
# Vérifier la présence de programmes des agents (lecture seule)
bpftool prog list | grep -iE 'falco|tetragon|cilium' || true
# Vérifier les maps les plus grosses (adapter le parsing à votre version)
bpftool map list | head -50
```

## B.6 Checklist de détection et de réponse

### Détection

- [ ] Les sources critiques sont déployées et prêtes sur tous les nœuds attendus (couverture vérifiée).
- [ ] Règles et politiques chargées sans erreur ; un test positif récent prouve que la chaîne alerte.
- [ ] Un test négatif récent prouve qu'un cas légitime ne déclenche pas ; exception étroite revue.
- [ ] Les pertes sont nulles sur les sources critiques ; toute perte est expliquée et suivie.
- [ ] Les horloges sont synchronisées (NTP/chrony) et les exports normalisés en UTC.
- [ ] Les alertes sont routées avec sévérité, propriétaire et canal ; une alerte critique atteint une astreinte.
- [ ] La déduplication et la corrélation sont testées : une même action vue par deux sources ne compte pas deux fois.
- [ ] Les journaux sont protégés : accès restreint, redaction des secrets, rétention définie.

### Réponse

- [ ] Triage : vrai/faux positif, gravité, périmètre, actifs et identités concernés ; décision consignée.
- [ ] Collecte avant destruction : processus, fichiers, journaux, specs, flux, audit, file locale OTel, hashes SHA-256, heure UTC.
- [ ] Confinement gradué : observation, quarantaine réseau, révocation d'identité, neutralisation ciblée, coupure du workload.
- [ ] Le confinement est limité (label/namespace/pod) et testé ; il ne supprime pas les preuves sans décision.
- [ ] Révocation des jetons/ServiceAccounts et rotation des secrets exposés ; vérification des accès API.
- [ ] Journal de décision : qui, quand (UTC), quoi, pourquoi, preuve, rollback.
- [ ] Communication : incident commander, SOC, plateforme, trading/risque, juridique/conformité selon classification.
- [ ] Post-mortem : chronologie UTC, causes, angles morts, actions correctives avec propriétaire et indicateur.
- [ ] Leçons intégrées : règle ou exception mise à jour, test ajouté, pipeline corrigé, runbook rejoué.

## B.7 Checklist de preuves d'audit

- [ ] Périmètre et période définis : clusters, nœuds, tenants, namespaces, contrôles.
- [ ] Inventaire des actifs et couverture des agents : nœuds prêts / nœuds attendus, écarts justifiés.
- [ ] Politiques et règles versionnées : commit, date, auteur, approbation, tests positif/négatif.
- [ ] Preuves de détection : alertes ou événements réels, règles déclenchées, taux de faux positifs, tests récents.
- [ ] Preuves réseau : politiques Cilium, tests positif/négatif, verdicts Hubble `DROPPED`.
- [ ] Preuves d'incident : cas, chronologie UTC, décisions, confinement, communication, post-mortem.
- [ ] Maîtrise des changements : PR approuvées, CI, historique GitOps/Helm, canari, rollback testé.
- [ ] Intégrité des journaux : hashes SHA-256, stockage immuable/versionné, accès restreint, test de restauration.
- [ ] SLO et pertes : disponibilité de collecte, perte d'événements critiques, latence de détection, files et drops.
- [ ] Gestion des accès : revue RBAC, MFA, comptes de service, accès break-glass journalisés.
- [ ] Exceptions : propriétaire, justification, étendue, date d'expiration, revue ; aucune exception permanente.
- [ ] Formation et exercices : participants, scénarios, résultats, actions correctives.

### Manifeste de preuve minimal

```yaml
evidence_id: EV-2026-001
incident_id: INC-2026-014
tenant: trading-a
period_utc: "2026-06-15T07:30:00Z/2026-06-15T10:00:00Z"
items:
  - id: falco-alerts
    source: falco
    path: evidence/falco-alerts.jsonl
    collected_at_utc: "2026-06-15T09:45:00Z"
    collected_by: soc-oncall
    sha256: "remplacer-par-le-hash-calcule"
    size_bytes: 0
    access: restricted-security
    retention: "politique-preuve-incident"
  - id: hubble-flows
    source: hubble
    path: evidence/hubble-flows.json
    collected_at_utc: "2026-06-15T09:46:00Z"
    collected_by: platform-oncall
    sha256: "remplacer-par-le-hash-calcule"
    size_bytes: 0
    access: restricted-security
    retention: "politique-preuve-incident"
```

```bash
mkdir -p evidence
date -u +%Y-%m-%dT%H:%M:%SZ > evidence/collecte_utc.txt
sha256sum evidence/* 2>/dev/null | grep -v 'SHA256SUMS' > evidence/SHA256SUMS || true
sha256sum -c evidence/SHA256SUMS
wc -c evidence/* >> evidence/collecte_utc.txt
```

## B.8 Modèles YAML

Les modèles ci-dessous sont volontairement minimaux et commentés. Remplacez les noms, namespaces, labels et chemins par ceux de votre laboratoire ; vérifiez les champs avec `kubectl apply --dry-run=server` et les tests positif/négatif.

### B.8.1 Tetragon : observer une exécution (`Post`)

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicyNamespaced
metadata:
  name: lab-exec-observe
  namespace: lab-tetragon
spec:
  kprobes:
    - call: "sys_execve"
      syscall: true
      args:
        - index: 0
          type: "string"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/tmp/lab-exec"]
          matchActions:
            - action: Post
```

Vérifications :

```bash
kubectl -n lab-tetragon get tracingpolicynamespaced
kubectl -n lab-tetragon describe tracingpolicynamespaced lab-exec-observe
kubectl -n kube-system logs ds/tetragon -c tetragon --tail=100 | grep -iE 'lab-exec-observe|error|fail' || true
kubectl exec -n lab-tetragon <pod> -- sh -c 'printf "#!/bin/sh\necho ok\n" > /tmp/lab-exec; chmod +x /tmp/lab-exec; /tmp/lab-exec'
```

### B.8.2 Tetragon : enforcement ciblé (`Sigkill`)

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicyNamespaced
metadata:
  name: lab-exec-enforce
  namespace: lab-tetragon
spec:
  kprobes:
    - call: "sys_execve"
      syscall: true
      args:
        - index: 0
          type: "string"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/tmp/lab-deny"]
          matchActions:
            - action: Sigkill
```

Vérifications :

```bash
kubectl exec -n lab-tetragon <pod> -- /tmp/lab-deny; echo "deny_exit=$?"
# Attendu : code 137 (128 + SIGKILL), aucun effet sur /tmp/lab-ok ni sur le shell
kubectl exec -n lab-tetragon <pod> -- /tmp/lab-ok; echo "ok_exit=$?"
kubectl -n lab-tetragon delete tracingpolicynamespaced lab-exec-enforce
kubectl exec -n lab-tetragon <pod> -- /tmp/lab-deny; echo "after_rollback_exit=$?"
```

### B.8.3 Tetragon : LSM avec `Override` (option avancée)

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-lsm-exec
spec:
  lsmhooks:
    - hook: "bprm_check_security"
      args:
        - index: 0
          type: "linux_binprm"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Postfix"
              values: ["/tmp/lab-deny"]
          matchActions:
            - action: Override
              argError: -1
```

> **Piège**
> Ce modèle exige `CONFIG_BPF_LSM`, `lsm=...,bpf` et un nom de hook vérifié dans votre version. Sur kprobe, `Override` dépend de `CONFIG_BPF_KPROBE_OVERRIDE` et des fonctions injectables. Testez sur un pod jetable et prévoyez le rollback.

### B.8.4 Falco : règle, exception, macro et liste

```yaml
- list: lab_shell_binaries
  items: [bash, sh, dash, zsh, ksh]

- macro: lab_container_shell
  condition: >
    container and spawned_process
    and proc.name in (lab_shell_binaries)
    and proc.tty != 0

- rule: Lab Shell in Container
  desc: Shell interactif dans un conteneur de laboratoire
  condition: lab_container_shell
  output: >
    Shell in container (user=%user.name process=%proc.name
    cmdline=%proc.cmdline container=%container.name
    image=%container.image.repository)
  priority: NOTICE
  tags: [container, shell, mitre_execution]

- rule: Lab Read Sensitive File
  desc: Lecture de /etc/shadow dans un conteneur de laboratoire
  condition: >
    evt.type in (open, openat, openat2)
    and evt.is_open_read=true
    and fd.name=/etc/shadow
    and container
  output: >
    Sensitive file read (user=%user.name process=%proc.name
    cmdline=%proc.cmdline file=%fd.name
    container=%container.name image=%container.image.repository)
  priority: WARNING
  tags: [filesystem, mitre_credential_access]
  exceptions:
    - name: lab_trusted_reader
      fields: [proc.name, container.name]
      comps: [=, =]
      values:
        - [legit-cat, lab-falco]
```

Valeurs Helm associées (adapter la version de la chart) :

```yaml
driver:
  kind: modern_ebpf
tty: true
falco:
  json_output: true
  priority: debug
customRules:
  lab-rules.yaml: |-
    - rule: Lab Read Sensitive File
      desc: Lecture de /etc/shadow dans un conteneur de laboratoire
      condition: >
        evt.type in (open, openat, openat2)
        and evt.is_open_read=true
        and fd.name=/etc/shadow
        and container
      output: >
        Sensitive file read (user=%user.name process=%proc.name
        cmdline=%proc.cmdline file=%fd.name
        container=%container.name image=%container.image.repository)
      priority: WARNING
      tags: [filesystem, mitre_credential_access]
      exceptions:
        - name: lab_trusted_reader
          fields: [proc.name, container.name]
          comps: [=, =]
          values:
            - [legit-cat, lab-falco]
```

Vérifications :

```bash
kubectl -n falco logs ds/falco -c falco --tail=100 | grep -iE 'lab-rules|loading rules|error' || true
kubectl exec -n lab-falco <pod> -- cat /etc/shadow >/dev/null; echo "exit=$?"
# Attendu : alerte Lab Read Sensitive File, exit=0 (non-blocage)
```

### B.8.5 Cilium : politique L3/L4 en allow-list

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: lab-api-allow-client
  namespace: lab
spec:
  endpointSelector:
    matchLabels:
      app: api
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: client
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
```

Vérifications :

```bash
kubectl -n lab get cnp lab-api-allow-client -o yaml
cilium endpoint list | grep -i api || true
kubectl -n lab exec client -- curl -s -o /dev/null -w 'client=%{http_code}\n' http://api/
kubectl -n lab exec intruder -- curl -s -m 5 http://api/ || echo "refuse"
hubble observe --namespace lab --verdict DROPPED --last 20
```

### B.8.6 Cilium : L7 HTTP et DNS ciblés

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: lab-api-allow-get-root
  namespace: lab
spec:
  endpointSelector:
    matchLabels:
      app: api
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: client
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
          rules:
            http:
              - method: GET
                path: "/"
---
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: lab-client-egress
  namespace: lab
spec:
  endpointSelector:
    matchLabels:
      app: client
  egress:
    - toEndpoints:
        - matchLabels:
            "k8s:io.kubernetes.pod.namespace": kube-system
            "k8s-app": kube-dns
      toPorts:
        - ports:
            - port: "53"
              protocol: UDP
          rules:
            dns:
              - matchPattern: "*.lab.svc.cluster.local."
    - toEndpoints:
        - matchLabels:
            app: api
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
```

Vérifications :

```bash
kubectl -n lab exec client -- curl -s -o /dev/null -w 'GET_root=%{http_code}\n' http://api/
kubectl -n lab exec client -- curl -s -o /dev/null -w 'GET_admin=%{http_code}\n' http://api/admin
kubectl -n lab exec client -- curl -s -o /dev/null -w 'POST_root=%{http_code}\n' -X POST http://api/
kubectl -n lab exec client -- nslookup api.lab.svc.cluster.local
kubectl -n lab exec client -- nslookup example.com || echo "DNS_externe_refuse"
hubble observe --namespace lab --type l7 --last 20
hubble observe --namespace lab --protocol DNS --last 20
hubble observe --namespace lab --verdict DROPPED --last 30
```

### B.8.7 Kubernetes : `NetworkPolicy` standard (si Cilium n'est pas le CNI ou pour un portage)

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: lab-api-allow-client-l3l4
  namespace: lab
spec:
  podSelector:
    matchLabels:
      app: api
  policyTypes:
    - Ingress
  ingress:
    - from:
        - podSelector:
            matchLabels:
              app: client
      ports:
        - protocol: TCP
          port: 80
```

> **Piège**
> `NetworkPolicy` est une allow-list L3/L4 pour le trafic sélectionné ; elle n'offre ni identité Cilium, ni L7, ni DNS par nom. Vérifiez que votre CNI l'implémente réellement et testez avec un flux autorisé et un flux refusé. Une politique `Ingress` seule ne restreint pas l'egress.

### B.8.8 Quarantaine réseau d'un pod (sans suppression)

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: quarantine-attacker
  namespace: ir-lab
spec:
  endpointSelector:
    matchLabels:
      quarantine: "true"
  ingress: []
  egress: []
```

```bash
kubectl -n ir-lab label pod attacker quarantine=true --overwrite
kubectl -n ir-lab apply -f quarantine.yaml
kubectl -n ir-lab get pod attacker -o wide
kubectl -n ir-lab exec attacker -- curl -s -m 3 http://c2/ || echo "egress_bloque=$?"
hubble observe --namespace ir-lab --verdict DROPPED --last 30
# Retrait du confinement
kubectl -n ir-lab delete cnp quarantine-attacker
kubectl -n ir-lab label pod attacker quarantine-
```

> **Piège**
> Vérifiez que le label `quarantine=true` n'est pas partagé par d'autres pods avant d'appliquer la politique ; sinon, la quarantaine couperait des flux légitimes. Le pod reste `Running` : la couche inscriptible et la mémoire sont préservées pour l'investigation.

### B.8.9 Tetragon : règle d'observation d'accès fichier et réseau

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-file-observe
spec:
  kprobes:
    - call: "security_file_permission"
      syscall: false
      return: true
      args:
        - index: 0
          type: "file"
        - index: 1
          type: "int"
      returnArg:
        index: 0
        type: "int"
      selectors:
        - matchArgs:
            - index: 0
              operator: "Equal"
              values: ["/etc/shadow"]
            - index: 1
              operator: "Equal"
              values: ["4"]
          matchActions:
            - action: Post
```

> **Piège**
> `MAY_READ` vaut `4` sur les noyaux Linux courants ; le chemin résolu peut différer dans une image overlay. Plusieurs événements peuvent être émis pour une même lecture (lectures partielles). Vérifiez le volume avant d'activer en production.
<!-- DETAIL:FIN -->
