# Module 4 — Tetragon : traçage, politiques et enforcement

> [← Module 3](04-module-3-falco.md) · [Index](README.md) · [Module 5 →](06-module-5-cilium-securite.md)

## 📖 Leçon du jour

Tu as vu Falco **détecter** ; tu vas voir Tetragon **empêcher**. L'objectif : comprendre comment un agent eBPF transforme des `TracingPolicy` Kubernetes en programmes attachés aux hooks du noyau, distinguer ce qui observe (`Post`) de ce qui agit (`Sigkill`, `Signal`, `Override`), puis dérouler le TP 4 sur kind — observation exec, fichier et réseau, enforcement ciblé sur un seul processus de test, preuve de non-impact, rollback.

**Durée** : 4 h · **TP associé** : TP 4 · **Prérequis** : modules 1 et 2, `kubectl`, `helm`, `kind`, noyau Linux ≥ 5.3 (5.15 ou plus recommandé pour les programmes larges et les hooks LSM), BTF, 4 Go de RAM libres.

## 🏠 L'analogie du prof : le poste de contrôle aux serrures intérieures

Falco est une caméra qui regarde la porte et alerte le PC sécurité. Tetragon est le même poste de contrôle, mais avec des **serrures posées à l'intérieur des portes**. Chaque `TracingPolicy` est une consigne : « si ce binaire est exécuté, préviens-moi (`Post`) », « si `/tmp/lab-deny` est exécuté, tue le processus (`Sigkill`) », « si un shell crée ce dossier, renvoie une erreur (`Override`) ».

La différence : le gardien peut **fermer la porte au moment de l'ouverture**. Mais la consigne s'exécute dans le noyau de chaque nœud : une erreur de ciblage ne donne pas seulement un faux positif, elle peut tuer un job de règlement ou un composant `kube-system`.

> ⚠️ **Piège** : Tetragon n'est pas « Falco avec un bouton tuer ». Une `TracingPolicy` est un changement à haut risque, exécuté dans le noyau de chaque nœud, potentiellement sur tous les processus de l'hôte.

## 4.1 Architecture : de la CRD au ring buffer

Tetragon est l'agent eBPF de Cilium pour l'observabilité et l'enforcement runtime. Sa logique de sélection n'est pas un fichier de règles textuel, mais un **objet Kubernetes** (`TracingPolicy`, CRD `cilium.io/v1alpha1`) que l'agent compile, charge dans le noyau et détache à la suppression.

```mermaid
flowchart TD
    API["API Kubernetes : TracingPolicy / TracingPolicyNamespaced"] -->|"watch / reconcile"| AG["Agent tetragon (DaemonSet kube-system)"]
    AG --> PROG["Programmes eBPF : kprobes, tracepoints, LSM, uprobes"]
    PROG --> RB["Ring buffer d'evenements"]
    RB --> ENR["Enrichissement processus / conteneur / pod / labels"]
    ENR --> GRPC["gRPC, metriques, export-stdout JSON"]
    GRPC --> TETRA["CLI tetra getevents"]
    GRPC --> SIEM["SIEM / collecteur / alertes"]
    AG -->|"action noyau"| ACT["Sigkill / Signal / Override"]
```

📐 **[Schéma : le cycle d'une TracingPolicy, de la CRD au hook noyau puis à l'événement](diagrams/cycle-tetragon.svg)**

Les points structurants :

- **Politiques déclaratives** : l'agent surveille `TracingPolicy` et `TracingPolicyNamespaced`. À la création, il charge et attache les programmes aux hooks ; à la suppression, il les détache. La politique est un objet Kubernetes versionnable, soumis à RBAC, revu comme du code.
- **Hooks multiples** : `kprobes` (entrée, retour), `tracepoints`, `lsmhooks`, `uprobes`. Les kprobes observent les fonctions internes et peuvent modifier un retour sur les fonctions injectables ; les hooks LSM refusent une opération dans le cadre du contrôle d'accès noyau.
- **Événements enrichis** : PID, binaire, arguments, parent, `exec_id`, conteneur, et si disponible pod, namespace, labels. `process_exec` / `process_exit` décrivent le cycle de vie des processus ; `process_kprobe` / `process_lsm` portent les événements de tes politiques.
- **Enforcement noyau** : `Sigkill` et `Signal` sont exécutés par le programme eBPF au moment du hook ; `Override` remplace la valeur de retour. L'action ne dépend plus de l'espace utilisateur, mais les événements peuvent être perdus si l'agent ou le buffer sature.
- **Export** : `export-stdout` écrit les événements en JSON sur stdout, collectés par le DaemonSet de logs ou un agent. Métriques Prometheus pour le monitoring, API gRPC pour `tetra`.
- **Sécurité de l'agent** : le DaemonSet est privilégié et peut tuer des processus de l'hôte. Réserve la création/modification des politiques à l'équipe plateforme/sécurité, active TLS pour gRPC exposé, et n'autorise jamais un namespace applicatif à modifier des politiques globales.

> 🛠️ **Commande** : `tetra getevents` lit le flux du démon local. Ce n'est **pas** une base historique : sans collecte en aval, rien n'est conservé.

## 4.2 Écrire une `TracingPolicy`

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-exec-observe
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

**Lecture pas à pas** :

- `kind` : `TracingPolicy` est **cluster-scoped** ; `TracingPolicyNamespaced` limite la politique aux workloads d'un namespace, mais pas à un pod précis sans sélecteur.
- `kprobes[].call` : nom de la fonction. Avec `syscall: true`, Tetragon gère la convention d'appel de l'architecture (`sys_execve` plutôt que `__x64_sys_execve`). En cas d'échec, lis les journaux de l'agent et vérifie le symbole de ton noyau.
- `args` : `index` et `type` (`string`, `int`, `uint32`, `file`, `sock`, `linux_binprm`, `path`, etc.). Un mauvais index ou type donne un filtre qui ne matche jamais, ou une erreur de chargement.
- `selectors` : chaque entrée est un **OR** ; à l'intérieur, tous les filtres sont des **AND**. Un sélecteur sans filtre matche tout.
- `matchArgs` : compare l'argument 0 (`string`) à `/tmp/lab-exec` avec `Equal`. Opérateurs courants : `Equal`, `NotEqual`, `Prefix`, `Postfix`, `Mask`, `FileType`.
- `matchActions` : `Post` émet sans modifier l'opération. Sans action, le défaut est aussi `Post` ; `NoPost` filtre sans émettre.

| Filtre | Ce qu'il compare | Exemple |
|---|---|---|
| `matchBinaries` | Binaire appelant (interpréteur pour un shebang) | Cibler `/usr/bin/curl` |
| `matchParentBinaries` | Binaire parent (map des parents activée) | Détecter `node` qui lance un shell |
| `matchArgs` | Arguments déclarés dans `args` | Chemin, port, drapeaux |
| `matchPIDs` | PID hôte, option `followForks` | Cibler un processus de test |
| `matchNamespaces` | Namespace Linux (PID, montage, réseau) | Détecter un accès depuis l'hôte |
| `matchCapabilities` | Capacités effectives/permises | Gain de `CAP_SYS_ADMIN` |
| `matchWorkloads` | Sélecteurs pod/conteneur/hôte | Restreindre à un namespace ou des labels |
| `podSelector` / `hostSelector` / `containerSelector` | Niveau supérieur de la politique | Limiter toute la politique |

Selon le hook, les arguments changent : **fichier** avec `security_file_permission` (`syscall: false`, `return: true`, args `file` index 0 et `int` index 1, `returnArg` pour l'issue, `MAY_READ` = `4`) ; **réseau** avec `tcp_connect` (argument 0 de type `sock` pour extraire adresses et ports).

> ⚠️ **Piège** : un sélecteur qui matche `sys_execve` sans chemin précis, ou une politique sans sélecteur, transforme `Sigkill` en arme de destruction massive. Pod jetable, chemin unique, `TracingPolicyNamespaced` ou `podSelector` étroit, et événement vérifié en `Post` d'abord.

## 4.3 Actions : observer, tuer, signaler, remplacer

| Action | Effet | Paramètre | Ce qu'elle garantit — et pas |
|---|---|---|---|
| `Post` | Émet l'événement | — | Observation seule ; l'opération continue |
| `NoPost` | N'émet pas | — | Filtre d'exclusion ; ne bloque rien |
| `Sigkill` | `SIGKILL` synchrone au processus courant | — | Termine le processus ; l'opération a pu avoir des effets partiels |
| `Signal` | Signal choisi au processus courant | `argSig` (9, 15) | `9` équivaut à `Sigkill` ; `15` peut être ignoré ; pas de rollback |
| `Override` | Remplace la valeur de retour | `argError` | Évite la suite **si** le hook accepte l'injection d'erreur ; ne tue pas |

Trois nuances :

1. **Tuer n'est pas annuler.** Un `Sigkill` sur `write` ne garantit pas que rien n'a été écrit : copie partielle, verrou pris, page sale peuvent subsister. Pour empêcher, il faut un hook de décision : LSM avec `Override` en `fmod_ret`, ou `Override` sur une fonction injectable.
2. **`Override` est conditionnel.** Sur kprobe, il dépend de `CONFIG_BPF_KPROBE_OVERRIDE` et des fonctions `ALLOW_ERROR_INJECTION`. Sur LSM `fmod_ret`, `argError` doit être **non nul** pour refuser ; sur un `security_*`, le retour `0` signifie « continuer ».
3. **Les signaux se négocient.** `Signal` avec `argSig: 15` laisse une chance d'arrêt propre, mais un attaquant peut l'ignorer ; `argSig: 9` est radical et se traduit souvent par un code `137`.

Exemple LSM (à ne pas appliquer sans `CONFIG_BPF_LSM` et `lsm=...,bpf`) :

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

Le hook LSM s'écrit sans préfixe `security_` dans les exemples Tetragon ; vérifie le nom exact dans ta version. Avec `argError: -1`, tout binaire finissant par `/tmp/lab-deny` est refusé, quel que soit le shell appelant : plus robuste qu'un filtre sur le nom de processus, mais il faut le support LSM BPF et un plan de retour arrière. Un refus LSM peut avoir des effets de bord si le hook est emprunté par d'autres opérations.

```mermaid
flowchart TD
    S["Besoin : detecter ou empecher"] --> Q1{"Comportement deja observe ?"}
    Q1 -->|"Non"| POST["Etape 1 : Post + TracingPolicyNamespaced ou podSelector"]
    Q1 -->|"Oui"| Q2{"Faut-il seulement alerter ?"}
    POST --> OBS["Mesurer volume, faux positifs, cout"]
    OBS --> Q2
    Q2 -->|"Oui"| KEEP["Rester en Post et exporter vers le SIEM"]
    Q2 -->|"Non"| Q3{"Empecher l'operation ou tuer ?"}
    Q3 -->|"Tuer"| SIG["Signal argSig 15 ou Sigkill"]
    Q3 -->|"Empecher"| Q4{"Hook LSM ou fonction injectable ?"}
    Q4 -->|"Oui"| OVR["Override avec argError non nul"]
    Q4 -->|"Non"| TEST["Tester le hook, sinon combiner et documenter"]
```

> 💡 **Idée clé** : `Post` d'abord, toujours. Le passage à l'enforcement se justifie par des événements observés, un périmètre étroit et un test de non-régression réussi.

## 4.4 Kubernetes awareness, limites et coût

Tetragon rattache un événement à un pod grâce au **cgroup** et au runtime conteneur. Les politiques se restreignent par `podSelector` (labels), `hostSelector`, `containerSelector` ou `matchWorkloads`, et les événements contiennent namespace, pod (nom et UID), conteneur et labels. On peut alors dire « `curl` du pod `payments-api` dans `prod` a tenté de lire `/etc/shadow` » plutôt que « PID 4821 a lu un fichier ».

Limites : un processus **hôte** n'a pas de pod ; un pod **recréé** change d'identité (nom, UID) ; les labels sont ceux du moment de l'événement ; une politique globale voit **tout**, y compris `kube-system` et le runtime.

Coût :

- chaque hook s'exécute à **chaque occurrence**, même si le sélecteur rejette ensuite : le filtrage noyau réduit le transport, pas le coût du hook. Mesure sur les fonctions chaudes (`sys_execve`, `tcp_connect`, `security_file_permission`) ;
- `process_exec` / `process_exit` sont très nombreux sur un cluster actif : filtre au collecteur, ne conserve pas tout ;
- le **ring buffer est fini** : surveille les métriques de pertes et de volume de l'agent et de `export-stdout` ;
- plusieurs politiques sur un même hook multiplient programmes et événements : regroupe les sélecteurs ou n'active qu'une politique pendant les tests ;
- `Sigkill` / `Signal` agissent dans le noyau, mais l'agent doit rester disponible pour charger les politiques et exporter les événements : pas d'audit fiable si les journaux sont perdus.

**Tetragon ou Falco ?**

| Critère | Falco | Tetragon |
|---|---|---|
| Logique | Règles YAML, macros, exceptions | Politiques CRD, sélecteurs, actions |
| Détection | Espace utilisateur, ruleset large | Événements eBPF + politiques ciblées |
| Enforcement | Non par défaut (Talon pour la réponse) | `Sigkill`, `Signal`, `Override` noyau |
| Kubernetes | Enrichissement k8s, chart mature | CRD natives, namespaced, sélecteurs pods |
| Coût | Sonde syscall large + règles | Dépend des hooks et politiques |
| Idéal pour | Détection comportementale, SIEM | Traçage précis, prévention ciblée |

> 🏦 **En production** : Falco en filet de détection large, Tetragon pour les contrôles ciblés à haute valeur (shell dans un namespace de trading, lecture de secrets). N'active pas deux fois le même hook sans mesurer. Exige test positif, test négatif, non-régression sur un processus synthétique et désactivation testée.

## 4.5 TP 4 — exec, fichier, réseau et enforcement sur un processus de test

**Objectif** : installer Tetragon sur kind, observer exec, fichier et réseau, appliquer un `Sigkill` ciblé, prouver cas positifs et négatifs, nettoyer. Pod de test : `debian:12-slim` (bash, `cat`, `sleep`).

### Étape 1 — Installation et flux d'événements

```bash
kind create cluster --name lab-tetragon
helm repo add cilium https://helm.cilium.io/
helm repo update
helm install tetragon cilium/tetragon -n kube-system
kubectl -n kube-system rollout status ds/tetragon --timeout=180s
kubectl get crd | grep -i tracingpolicy
kubectl -n kube-system get pods -l app.kubernetes.io/name=tetragon

kubectl run lab-tetragon --image=debian:12-slim --restart=Never --command -- sleep 3600
kubectl wait --for=condition=Ready pod/lab-tetragon --timeout=120s

# Terminal B : flux filtré sur le pod de test
kubectl exec -n kube-system ds/tetragon -c tetragon -- \
  tetra getevents -o compact --pods lab-tetragon
```

CRD attendues : `tracingpolicies.cilium.io` et `tracingpoliciesnamespaced.cilium.io`. `-o json` donne le JSON complet pour `jq`. Si `tetra` manque dans le conteneur selon la version, installe la CLI sur l'hôte et branche-la sur `export-stdout` : `kubectl logs -n kube-system -l app.kubernetes.io/name=tetragon -c export-stdout -f | tetra getevents -o compact --pods lab-tetragon`.

**Erreur** : `CrashLoopBackOff` → `kubectl -n kube-system logs ds/tetragon -c tetragon --tail=100` ; causes fréquentes : BTF absent, noyau trop ancien, programmes BPF trop gros.

### Étape 2 — Observer les exécutions

Applique la politique de 4.2 (`lab-exec-observe`), puis :

```bash
kubectl exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho lab-exec-ok\n" > /tmp/lab-exec; chmod +x /tmp/lab-exec'
kubectl exec lab-tetragon -- /tmp/lab-exec
kubectl exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho lab-ok\n" > /tmp/lab-ok; chmod +x /tmp/lab-ok; /tmp/lab-ok'
```

**Attendu** : un événement kprobe/exec `sys_execve` avec `/tmp/lab-exec` et le processus `sh` (ou `lab-exec`), et `lab-exec-ok` s'affiche. `/tmp/lab-ok` **ne doit pas** produire d'événement : test négatif du sélecteur. **Diagnostic** : `kubectl describe tracingpolicy lab-exec-observe`, `kubectl get tracingpolicy`, journaux. Certains noyaux exigent `__x64_sys_execve` (x86_64) ou `__arm64_sys_execve` (arm64) avec `syscall: false` ; adapte et documente.

### Étape 3 — Observer les accès fichier

`lab-file-observe` : kprobe `security_file_permission`, `syscall: false`, `return: true`, args `file` (0) et `int` (1), `returnArg` index 0 `int`, sélecteur sur `/etc/shadow` **et** masque `4` (`MAY_READ`), action `Post`.

```bash
kubectl apply -f /tmp/lab-file-observe.yaml
kubectl exec lab-tetragon -- cat /etc/shadow >/dev/null; echo "shadow_exit=$?"
kubectl exec lab-tetragon -- cat /etc/hostname >/dev/null
```

**Attendu** : événement pour `cat` sur `/etc/shadow` et `shadow_exit=0` — la lecture réussit, `Post` n'empêche rien ; rien pour `/etc/hostname`. **Pièges** : si `/etc/shadow` manque ou si le chemin résolu diffère (overlay, montage), rien ne matche ; vérifie avec `ls -l /etc/shadow`. `MAY_READ` peut se déclencher plusieurs fois pour une même lecture (lectures partielles) : observe le volume.

### Étape 4 — Observer les connexions réseau

`lab-net-observe` : kprobe `tcp_connect`, `syscall: false`, argument 0 `sock`, sélecteur sans filtre, `Post`.

```bash
kubectl apply -f /tmp/lab-net-observe.yaml
kubectl exec lab-tetragon -- bash -c \
  'timeout 2 bash -c "exec 3<>/dev/tcp/1.1.1.1/80" || true'
```

**Attendu** : événement pod `lab-tetragon`, processus `bash`, destination `1.1.1.1:80`, même si la sortie est refusée (un `connect` en échec appelle quand même `tcp_connect`). Test négatif : `sleep 1` ne produit rien. **Pièges** : la politique est **globale** et capte tout l'hôte ; acceptable sur kind le temps du TP, remplace-la en production par `podSelector`, `TracingPolicyNamespaced`, un filtre de binaire ou une politique Cilium. Sans `/dev/tcp`, utilise `wget -T 2 -O /dev/null http://1.1.1.1/` ou `curl` ; depuis l'hôte, l'événement n'est pas rattaché au pod.

### Étape 5 — Enforcement ciblé et preuve de non-impact

`lab-exec-enforce` : même `sys_execve`, même sélecteur `Equal /tmp/lab-deny`, action `Sigkill`.

```bash
kubectl apply -f /tmp/lab-exec-enforce.yaml
kubectl exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho should-not-run\n" > /tmp/lab-deny; chmod +x /tmp/lab-deny'
kubectl exec lab-tetragon -- /tmp/lab-deny; echo "deny_exit=$?"
kubectl exec lab-tetragon -- /tmp/lab-ok; echo "ok_exit=$?"
kubectl exec lab-tetragon -- true; echo "alive_exit=$?"
```

**Attendu** : `kubectl exec` échoue avec `137` (`128 + 9`) et/ou « command terminated with exit code 137 » ; `should-not-run` ne s'affiche jamais ; le terminal B montre `SIGKILL`. `lab-ok` s'exécute (`ok_exit=0`) et le pod reste vivant (`alive_exit=0`) : **seul** le processus ciblé est mort, c'est la preuve de non-impact. Si `lab-ok` est tué aussi, ton sélecteur est trop large ou une autre politique s'applique : désactive et recommence.

**Variante `Signal`** : `action: Signal`, `argSig: 15` (SIGTERM) ou `9` (SIGKILL) ; code de sortie `143` pour SIGTERM, et un processus peut l'ignorer. **`Override`** n'est pas dans le TP principal : il dépend de `CONFIG_BPF_KPROBE_OVERRIDE` et des fonctions injectables ; pour l'essayer, pars de l'exemple officiel `override-security.yaml` (kprobe `security_inode_mkdir`, `argError: -1`) sur un pod jetable, vérifie la config noyau et attends un refus sans `Sigkill`.

### Étape 6 — Rollback, nettoyage, critères

Rollback : supprimer la politique d'enforcement, ou repasser son action à `Post`.

```bash
kubectl delete tracingpolicy lab-exec-enforce --ignore-not-found
kubectl get tracingpolicies

kubectl delete tracingpolicy lab-exec-observe lab-file-observe lab-net-observe lab-exec-enforce --ignore-not-found
kubectl delete pod lab-tetragon --ignore-not-found
helm uninstall tetragon -n kube-system
kind delete cluster --name lab-tetragon
rm -f /tmp/lab-exec-observe.yaml /tmp/lab-file-observe.yaml /tmp/lab-net-observe.yaml /tmp/lab-exec-enforce.yaml
```

Les politiques sont cluster-scoped : supprime-les explicitement avant le cluster ; sur un cluster partagé, seulement celles que tu as créées.

**Critères de réussite** : CRD présentes ; événement exec pour `/tmp/lab-exec` et absence pour `/tmp/lab-ok` ; événement fichier pour `/etc/shadow` et absence pour `/etc/hostname` ; événement réseau pour la tentative TCP et absence sans connexion ; `/tmp/lab-deny` tué avec code 137, `/tmp/lab-ok` et shell intacts ; variante `Signal` documentée ; nettoyage complet.

## 4.6 Pièges de production

- **Ne tue jamais un PID hôte.** Un `matchPIDs` mal posé ou une politique globale peut viser le PID 1, le runtime ou l'agent lui-même. Cible un chemin unique ou un pod de test, jamais un numéro de PID au hasard.
- **Le scope est ta première barrière.** `TracingPolicy` = tout le cluster et l'hôte ; `TracingPolicyNamespaced` = un namespace ; `podSelector` / `matchWorkloads` = des workloads précis. Sans filtre, `tcp_connect` ou `sys_execve` voient `kube-system` et les processus hôtes.
- **Une politique peut casser le cluster.** Un `Sigkill` sur `sys_execve` sans filtre tue les composants système au démarrage. Teste sur kind ou nœud canari, avec suppression immédiate possible.
- **Un hook coûte même quand il ne matche pas** : filtre pour réduire le transport, mais mesure sur les fonctions chaudes ; un ring buffer saturé perd des événements.

## 🧠 Vérifie ta compréhension

1. Quelle différence entre `TracingPolicy` et `TracingPolicyNamespaced`, et pourquoi cela ne suffit-il pas à cibler un pod ?

<details><summary>Voir la réponse</summary>

`TracingPolicy` est cluster-scoped et s'applique à tous les processus visibles par l'agent ; `TracingPolicyNamespaced` limite la politique aux workloads d'un namespace. Elle ne cible pas un pod unique sans `podSelector` ou `matchWorkloads`, ne couvre pas les processus hôtes, et un pod recréé change de nom et d'UID.

</details>

2. Pourquoi un `Sigkill` sur `write` ne garantit-il pas qu'aucune donnée n'a été écrite ? Que choisir pour empêcher l'opération ?

<details><summary>Voir la réponse</summary>

Parce que `Sigkill` intervient quand le hook est atteint : copie partielle, verrou pris ou page sale peuvent déjà exister, et le signal ne défait pas ces effets. Pour empêcher l'opération, il faut un hook de décision : LSM avec `Override` en `fmod_ret`, ou `Override` sur une fonction compatible avec l'injection d'erreur, en vérifiant la sémantique du hook. Combiner les deux peut être nécessaire.

</details>

3. Explique `Post`, `Sigkill`, `Signal` avec `argSig: 15` et `Override` avec `argError: -1`. Laquelle modifie la valeur de retour ?

<details><summary>Voir la réponse</summary>

`Post` émet un événement sans modifier l'opération. `Sigkill` termine le processus par SIGKILL. `Signal` envoie le signal `argSig` (15 = SIGTERM, 9 = SIGKILL). `Override` avec `argError: -1` force le retour à -1 : c'est la seule des quatre qui modifie le retour. Sur LSM `fmod_ret`, `argError` doit être non nul pour refuser.

</details>

4. Pourquoi une politique sans `podSelector` peut-elle affecter les processus de `kube-system` ou de l'hôte ?

<details><summary>Voir la réponse</summary>

Parce que les politiques cluster-scoped s'attachent aux hooks pour tous les processus de l'hôte et du cluster. Sans `podSelector`, `matchWorkloads`, `matchNamespaces` ou sélecteur de processus, un hook comme `tcp_connect` ou `sys_execve` voit et peut tuer les composants `kube-system`, le runtime et les processus hôtes. `TracingPolicyNamespaced` réduit la portée, mais l'agent reste privilégié.

</details>

5. Comment prouves-tu qu'une politique d'enforcement est sûre avant de l'activer en production ?

<details><summary>Voir la réponse</summary>

D'abord en `Post` sur un pod canari ou un namespace, avec métriques de volume et de pertes : tu vérifies faux positifs, processus voisins et coût sur une charge représentative. Tu écris des tests positifs, négatifs et de non-régression, tu fais revoir la politique (RBAC, sélecteurs étroits, rollback), puis tu actives progressivement (un pod, un namespace, un nœud canari) avec surveillance et suppression rapide possible. Le rollback lui-même doit être testé.

</details>

6. Quels trois résultats du TP prouvent que le `Sigkill` est resté ciblé sur `/tmp/lab-deny` ?

<details><summary>Voir la réponse</summary>

`kubectl exec` sur `/tmp/lab-deny` échoue avec le code `137` et `should-not-run` ne s'affiche jamais ; `/tmp/lab-ok` s'exécute normalement (`ok_exit=0`) ; le shell ou le pod reste vivant (`alive_exit=0`). Si `lab-ok` était tué, le sélecteur serait trop large ou une autre politique s'appliquerait.

</details>

7. Pourquoi `security_file_permission` peut-il produire plusieurs événements pour une seule lecture de `/etc/shadow` ?

<details><summary>Voir la réponse</summary>

Parce que le hook vérifie les permissions à chaque accès et qu'une lecture peut être découpée en plusieurs appels, ou le masque `MAY_READ` (valeur `4`) déclenché plusieurs fois pour la même lecture. C'est à surveiller côté volume : le sélecteur est correct, mais le nombre d'événements surprend.

</details>

## ✅ Synthèse

- Tetragon = agent eBPF privilégié de Cilium, piloté par des CRD `TracingPolicy` / `TracingPolicyNamespaced`, événements enrichis via gRPC, métriques et `export-stdout`.
- Une politique déclare un hook (`kprobes`, `tracepoints`, `lsmhooks`, `uprobes`), des `args` typés, des `selectors` (OR entre sélecteurs, AND à l'intérieur) et des `matchActions`.
- `Post` observe ; `NoPost` filtre ; `Sigkill` et `Signal` (`argSig` 9 ou 15) agissent sur le processus ; `Override` (`argError` non nul) remplace le retour, uniquement sur hooks compatibles (`CONFIG_BPF_KPROBE_OVERRIDE`, `ALLOW_ERROR_INJECTION`, LSM `fmod_ret`).
- `Sigkill` n'annule pas une opération commencée : pour empêcher, vise un hook de décision et vérifie sa sémantique.
- Kubernetes awareness : pod, namespace, conteneur, labels via cgroup et runtime ; un processus hôte n'a pas de pod, un pod recréé change d'identité.
- Le coût se paie à chaque occurrence du hook ; le ring buffer est fini et peut perdre des événements — surveille les pertes et cible les politiques.
- TP 4 : installer Tetragon sur kind, observer exec, fichier et réseau en `Post`, prouver les tests négatifs, obtenir le code `137` sur `/tmp/lab-deny` sans toucher `lab-ok` ni le shell, puis nettoyer politiques, pod, release et cluster.
- Falco pour la détection large, Tetragon pour la prévention ciblée ; jamais deux fois le même hook sans mesurer.

> **À retenir :** Tetragon déplace la sécurité dans le noyau, au moment exact du hook. C'est sa force — et la raison pour laquelle chaque politique est un déploiement à haut risque : `Post` d'abord, périmètre étroit, preuves positif/négatif, rollback testé.

[← Module 3](04-module-3-falco.md) · [Index](README.md) · [Module 5 →](06-module-5-cilium-securite.md)
