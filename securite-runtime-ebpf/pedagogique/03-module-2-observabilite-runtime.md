# Module 2 — Observabilité runtime sans agent lourd

> [← Module 1](02-module-1-fondations-ebpf.md) · [Index](README.md) · [Module 3 →](04-module-3-falco.md)

## 📖 Leçon du jour

Collecter métriques, logs et traces **depuis le noyau** avec eBPF, sans agent lourd : choisir ses hooks, tenir un budget de performance, corréler un événement jusqu'au pod et le prouver sur une charge contrôlée.

**Durée estimée** : 4 h · **TP associé** : TP 2 · **Prérequis** : module 1, VM root avec BTF, `bpftrace`, BCC (`/usr/share/bcc/tools`), `python3`, `curl`, `gcc`, `strace`, 2 vCPU.

---

## 🏠 L'analogie du prof : les portes et les caméras

L'observabilité classique installe un **mouchard sur chaque employé**. eBPF installe des **compteurs et des caméras dans les portes et les couloirs** : la porte compte les passages (**métrique**), la caméra ne déclenche que sur une scène anormale (**log**), le récit d'une commande est la **trace**, et le **badge** (PID, cgroup, conteneur, pod) relie chaque observation à une identité.

---

## 2.1 Les trois piliers vus depuis le noyau

| Pilier | Question posée | Signal eBPF typique | Limite |
|---|---|---|---|
| **Métriques** | Combien, quelle distribution ? | Compteurs et histogrammes en maps per-CPU | Pas de contexte individuel ; cardinalité |
| **Logs** | Que s'est-il passé, avec quels arguments ? | Ring buffer d'événements enrichis | Volume, données sensibles, perte, rétention |
| **Traces** | Quel chemin, où est le temps ? | Début/fin (latence, runqueue, I/O) corrélés | Contexte applicatif non propagé seul ; corrélation PID/conteneur/temps |

Le noyau voit ce que l'application n'émet pas : attente en file d'ordonnancement, latence d'ouverture de fichier, connexion refusée, appels système échoués. eBPF les collecte **au plus près de la source** et les agrège avant export. L'application seule sait ce qu'est une commande client ; eBPF ne voit que `read`, `write`, `sendmsg` et sockets. Combine les deux par des **clés communes** : conteneur, PID, pod, service, trace ID.

📐 **[Schéma : pipeline d'observabilité eBPF, des hooks noyau aux exports](diagrams/pipeline-observabilite.svg)**

```mermaid
flowchart LR
    P["Processus applicatif<br/>openat, execve, connect"] --> H["Hooks eBPF<br/>tracepoints, kprobes, cgroup, LSM, tc"]
    H --> M["Maps per-CPU<br/>compteurs, histogrammes"]
    H --> R["Ring buffer<br/>événements enrichis"]
    M --> A["Agent / collecteur<br/>bpftrace, BCC, Falco, Tetragon, Hubble"]
    R --> A
    A --> PR["Prometheus<br/>métriques agrégées"]
    A --> SI["SIEM / logs<br/>audit"]
    A --> TR["Traces / APM<br/>corrélation"]
    style H fill:#eef8f8,stroke:#0e7c86
```

> 💡 **Idée clé** : un événement n'est ni une alerte ni une métrique, mais une **observation brute** à filtrer et corréler. Un label à forte cardinalité (`pid`, `fd.name`, IP) fait exploser stockage et requêtes ; un flux de logs d'audit peut contenir des données sensibles.

---

## 2.2 Ce qu'eBPF apporte face à un agent lourd

Les équipes de trading tolèrent mal les agents qui ajoutent latence ou variance ; celles du risque veulent une preuve exploitable : d'où une observabilité **sélective**.

| Approche | Mécanisme | Coût / risque | Angle mort |
|---|---|---|---|
| **Instrumentation applicative** (SDK, agent, `LD_PRELOAD`) | L'application émet métriques, logs, spans | Redéploiement, dépendance au langage, surcoût dans le processus | Ne voit pas ce qui précède l'application |
| **`strace` / ptrace** | Arrête le processus à chaque appel système, notifie le traceur, reprend | Très coûteux sur une boucle d'appels système ; pas pour la production | Un seul processus suivi ; pas d'agrégation |
| **eBPF** | Hook noyau, agrégation en maps, résumé ou événements | Coût par occurrence + transport + traitement utilisateur ; privilèges requis | Pas de sémantique métier ; buffer fini, pertes possibles |

Le point décisif est **où s'exécute le travail** : `strace` arrête le processus suivi à chaque appel système (stop/reprise via `ptrace`), tandis qu'un compteur eBPF s'exécute **dans le noyau sans arrêter le processus** et n'envoie qu'un résumé.

> ⚠️ **Piège** : `opensnoop` sans filtre sur un serveur de build, puis conclure « eBPF coûte trop cher » parce que le terminal défile. Le coût dominant est la **mise en forme et l'écriture de dizaines de milliers d'événements par seconde vers l'espace utilisateur** ; un compteur par processus change tout.

---

## 2.3 Boîte à outils : bpftrace, BCC et bpftool

`bpftrace` est un langage de scripts à sondes, idéal pour l'exploration ponctuelle. BCC fournit des outils prêts à l'emploi (souvent dans `/usr/share/bcc/tools`). `bpftool` ne collecte rien : il **inspecte** ce qui est chargé.

| Outil | Ce qu'il observe | Commande type |
|---|---|---|
| `execsnoop` | Exécutions de processus | `execsnoop -t` |
| `opensnoop` | Ouvertures de fichiers | `opensnoop -t` |
| `runqlat` | Latence dans la file d'ordonnancement | `runqlat -m 5 1` |
| `biolatency` | Latence des I/O bloc | `biolatency -m 5 1` |
| `tcpconnect` | Connexions TCP sortantes initiées | `tcpconnect -t` |
| `syscount` | Comptage d'appels système par processus | `syscount -P` |
| `bpftrace` | Sonde sur mesure, compteurs, histogrammes | script `-e` ou `.bt` |
| `bpftool` | Programmes, maps, BTF, attaches cgroup | `bpftool prog list`, `map list` |
| Falco / Tetragon / Hubble | Détection ou visibilité spécialisée | modules 3, 4, 5 |

Attention : `execsnoop`/`opensnoop` sont bavards (filtre PID, conteneur, chemin) ; `runqlat` mesure la pression CPU ; `tcpconnect` voit l'appelant sans contenu.

- `sudo bpftool prog list` : programmes chargés (type, nom, id, tag) ; vérifie qu'aucun agent oublié ne double le tien.
- `sudo bpftool map list`, `sudo bpftool cgroup tree /sys/fs/cgroup` ou `bpftool btf dump file /sys/kernel/btf/vmlinux format c | head` : maps, attaches cgroup et BTF (prérequis CO-RE).

**Bonnes pratiques** :

1. Commence par un **comptage** ou un **histogramme** (`@[comm] = count()`, `hist()`), puis descends à l'événement individuel.
2. Filtre **dans le noyau** (`/comm == .../`, `pid == ...`, `str(args->filename) == ...`) plutôt qu'avec un `grep` après coup ; `-c 'commande'` capture juste le temps d'une commande.

---

## 2.4 Hubble et Cilium : la visibilité réseau par le datapath

Cilium remplace ou complète le réseau Kubernetes avec un datapath eBPF. Hubble expose ce que voit ce datapath : identités de pods et services, flux L3/L4 (IP, ports, protocole, verdict), DNS et, si la visibilité L7 est activée, HTTP/gRPC. Ce n'est **pas** un traceur de syscalls : il ne voit ni `openat`, ni `execve`, ni les fichiers. Il répond à « quel pod a parlé à quel service, sur quel port, avec quel verdict ? ».

```bash
cilium status --wait
hubble status
hubble observe --namespace payments --last 20
hubble observe --protocol http --namespace payments --last 50
hubble observe --verdict DROPPED --last 20
```

- `cilium status` vérifie l'agent et le datapath ; `hubble status`, le relay et les pairs : un flux vide peut venir d'un problème de connexion, pas d'une absence de trafic.
- `hubble observe` filtre par namespace, protocole, verdict, pod, IP ou identité ; `--last` limite le volume.
- `--verdict DROPPED` montre les refus de politique réseau : la **preuve négative** attendue quand une `NetworkPolicy`/`CiliumNetworkPolicy` est appliquée.

> ⚠️ **Piège** : la visibilité L7 (DNS, HTTP) exige que Cilium traite le trafic en L7 (proxy/enforcement). Un flux purement L3/L4 ne fournit pas le contenu HTTP, et la visibilité L7 a un coût qui peut modifier le chemin des paquets.

Hubble expose aussi des métriques (flux, paquets TCP, DNS/HTTP, drops) et la service map de Hubble UI. Limites : dépendance à Cilium comme CNI, pas de vision fichiers/processus, pas de payload par défaut, buffer de flux fini avec pertes possibles en rafale. Superpose Hubble (réseau, DNS) à Falco ou Tetragon (processus, fichiers, enforcement) et à tes métriques applicatives.

---

## 2.5 Choisir ses hooks et tenir un budget de performance

Le coût se décompose en **quatre étages** :

1. **Hook** : exécuté à chaque occurrence ; tracepoint/fentry souvent quelques centaines de nanosecondes à environ 1 µs, kprobe souvent quelques microsecondes (à remesurer). La **fréquence** fait la charge CPU.
2. **Traitement noyau** : instructions, accès mémoire, hachages, contention. Maps **per-CPU**, pas de chaînes coûteuses.
3. **Transport** : copie vers le ring buffer, réveil du consommateur ; nombre et taille des événements priment.
4. **Traitement utilisateur** : parsing, enrichissement Kubernetes, JSON, disque, réseau ; 10 000 alertes/s coûtent plus cher dans l'agent que dans le noyau.

**Ordre de grandeur** : 1 µs × 100 000 événements/s = 0,1 s de CPU par seconde, soit 10 % d'un cœur ; à 10 µs, un cœur complet. Réduis d'abord la **fréquence** (filtre, comptage, échantillonnage des événements fréquents).

| Situation | Hook à privilégier | À éviter |
|---|---|---|
| Exécution de processus | `sched_process_exec`/`exit` ou LSM `bprm_check_security` | Kprobe `execve` sans filtre |
| Fichier sensible | LSM `file_open` ou `openat` filtré | Tous les `vfs_read` |
| Connexions sortantes | `tcp_connect`, cgroup `connect`, Hubble | `printf` par paquet |
| Ordonnancement | `runqlat` (tracepoints `sched_*`) | Un processus unique pour conclure |
| Blocage d'une action | LSM, XDP/tc, `Override`/`Sigkill` Tetragon | Croire qu'une alerte Falco bloque |

**Mesure minimale** : charge reproductible (par exemple 200 000 `openat`), durée et latence mesurées plusieurs fois (**médiane et p99**), puis avec l'instrumentation active ; compare à nombre d'événements constant et vérifie les pertes. Si tu imprimes chaque événement, tu mesures ton terminal. L'échantillonnage peut rater un événement rare de sécurité : réserve-le aux événements fréquents.

**Perte d'événements** : un ring buffer de taille fixe peut saturer. Surveille les messages de `bpftrace`/BCC et les drops de Falco (`syscall_event_drops`) et de Hubble. Si l'agent tombe, rien n'est **rejoué** : dimensionne le buffer, filtre, et ne dépends pas du runtime seul.


---

## 2.6 Corrélation : du PID au pod et au service

Une observation utile répond à : « quel processus, dans quel conteneur, quel pod, quel service, à quel moment ? ».

- **PID/TID** : `bpf_get_current_pid_tgid()` retourne TGID et TID. Le PID d'un namespace de conteneur diffère du PID hôte ; `bpf_get_ns_current_pid_tgid()` traduit sous conditions.
- **Comm et binaire** : `comm` est limité à **15 caractères**, usurpable et tronquable ; le chemin de l'exécutable et son empreinte sont plus fiables mais plus coûteux.
- **Cgroup** : `bpf_get_current_cgroup_id()` donne l'inode du cgroup v2 ; sur Kubernetes, le chemin contient souvent l'identifiant de conteneur, qui mène au pod et au service. Un cgroup recréé change d'ID.
- **Namespaces** : PID, réseau, montage, utilisateur ; `/proc/<pid>/ns/*` aide à lire une frontière de conteneur.
- **Temps** : `bpf_ktime_get_ns()` est monotone depuis le démarrage ; convertis en horloge murale pour joindre les logs. Dérive NTP et latence imposent une **fenêtre de corrélation**.
- **Contexte applicatif** : un `traceparent` W3C n'est pas visible dans un tracepoint générique ; lis-le via uprobe/socket ou corrèle par PID, conteneur et fenêtre.

**Exemple** : pour un PID `4242` vu par `opensnoop`, `cat /proc/4242/cgroup` montre `0::/kubepods.slice/.../cri-containerd-<id>.scope`. En extrayant `<id>` et en interrogeant le runtime ou l'API Kubernetes, tu obtiens pod, namespace et service. Agrège **par service**, pas par PID.

```mermaid
flowchart TD
    E["Événement noyau<br/>PID hôte 4242, comm, horodatage"] --> PID["PID hôte<br/>+ start_time, champ 22"]
    PID --> NS["Namespace PID<br/>PID conteneur différent"]
    PID --> CG["/proc/4242/cgroup<br/>0::/kubepods.slice/.../cri-containerd-ID.scope"]
    CG --> CID["Identifiant de conteneur"]
    CID --> POD["Pod et namespace<br/>via runtime ou API Kubernetes"]
    POD --> SVC["Service / workload<br/>agrégation Prometheus"]
    E --> T["Horloge monotone<br/>bpf_ktime_get_ns"]
    T --> W["Fenêtre de corrélation<br/>tolérance de latence"]
    W --> SVC
    SVC --> EV["Événement de log<br/>PID conservé en pièce jointe"]
    style CG fill:#eef8f8,stroke:#0e7c86
```

> ⚠️ **Piège** : un PID peut être réutilisé ; ne le stocke pas comme clé durable sans `start_time` (`/proc/<pid>/stat`, champ 22) ou `exec_id` (Tetragon). Corréler par timestamp seul est fragile : horloges divergentes et latence de collecte.

---

## 2.7 TP 2 — Observabilité latence, appels système et flux réseau

**Objectif** : collecter trois familles de signaux avec des outils légers, prouver que les événements correspondent à une charge contrôlée, comparer eBPF à `strace`, mesurer l'impact et vérifier un cas négatif. Sans BCC, remplace chaque outil par un script `bpftrace` équivalent et note la différence.

### Étape 1 — Préparer la charge et le serveur local

```bash
cat > /tmp/lab-open.py <<'PY'
import os, time
for _ in range(1000):
    fd = os.open("/dev/null", os.O_RDONLY)
    os.close(fd)
time.sleep(2)
PY
python3 -m http.server 8080 --bind 127.0.0.1 >/tmp/lab-http.log 2>&1 &
HTTP_PID=$!
echo "http_pid=$HTTP_PID"
```

Le script produit exactement **1 000 ouvertures** de `/dev/null` puis attend 2 secondes, le temps de lire son cgroup ; le serveur HTTP local évite Internet (si le port 8080 est occupé, change de port).

### Étape 2 — Prouver le comptage des appels système et comparer à `strace`

```bash
for run in 1 2 3; do
  start=$(date +%s%N)
  python3 /tmp/lab-open.py
  end=$(date +%s%N)
  echo "python baseline $(( (end - start) / 1000000 )) ms"
done

strace -f -e trace=openat -o /tmp/lab-strace.log python3 /tmp/lab-open.py
grep -c '"/dev/null"' /tmp/lab-strace.log

sudo bpftrace -c 'python3 /tmp/lab-open.py' -e '
tracepoint:syscalls:sys_enter_openat
/str(args->filename) == "/dev/null"/
{
  @opens = count();
}'
```

- `strace -f` suit les threads et écrit chaque `openat` ; `grep -c` compte les lignes `"/dev/null"`. `bpftrace -c` imprime les maps à la sortie ; le filtre porte sur le **chemin**, pas sur `comm`.
- Attendu : environ **1 000 des deux côtés** (à quelques unités près si un autre processus ouvre `/dev/null`) : c'est ta **preuve de couverture**.
- Compare les durées (`date +%s%N`, médiane sur plusieurs essais) : `strace` ralentit fortement la boucle car il arrête le processus à chaque événement ; `bpftrace` avec un compteur noyau reste bien plus léger. Ne compare pas un `bpftrace` qui `printf` chaque événement.
- Si les comptes diffèrent, vérifie `sudo bpftrace -l 'tracepoint:syscalls:*open*'` : la libc utilise peut-être `openat2`.

### Étape 3 — Corréler un PID avec son cgroup

```bash
python3 /tmp/lab-open.py &
PY_PID=$!
sleep 0.3
cat /proc/$PY_PID/cgroup
wait $PY_PID
```

Le PID affiché est le PID hôte ; dans un conteneur, le PID applicatif diffère. La chaîne `0::/...` est le cgroup v2 : pour un pod, cherche `kubepods` et l'ID de conteneur ; pour un service systemd, le nom du scope. Ne stocke pas un PID comme clé durable sans son `start_time` ou son `exec_id` (Tetragon).

### Étape 4 — Observer les connexions réseau

```bash
sudo timeout 10 /usr/share/bcc/tools/tcpconnect -t > /tmp/lab-tcp.out 2>&1 &
TCP_PID=$!
sleep 1
curl -s -o /dev/null -w 'http_code=%{http_code} time=%{time_total}s\n' http://127.0.0.1:8080/
sleep 1
kill "$TCP_PID" 2>/dev/null || true
cat /tmp/lab-tcp.out
```

- `tcpconnect -t` horodate chaque appel à `tcp_connect` ; attends une ligne avec le PID de `curl`, `curl`, `127.0.0.1` et le port `8080`.
- Si BCC ignore le loopback, cible `http://example.com` ou utilise le fallback :

```bash
sudo bpftrace -c 'curl -s -o /dev/null http://127.0.0.1:8080/' -e '
kprobe:tcp_connect
{
  @[comm] = count();
}'
```

Le fallback attend `@[curl]: 1` : la preuve que le hook réseau voit la connexion.

- **Preuve négative** : arrête le serveur (`kill $HTTP_PID`), relance `tcpconnect -t`, attends 3 secondes sans `curl` : aucune nouvelle ligne. Un `curl` vers un port fermé déclenche encore un `connect` même si la connexion échoue : l'événement prouve la **tentative**, pas le succès.

### Étape 5 — Mesurer la latence d'ordonnancement avant/après charge CPU

```bash
sudo /usr/share/bcc/tools/runqlat -m 5 1 > /tmp/lab-runqlat-idle.txt 2>&1
for i in $(seq 1 "$(nproc)"); do yes > /dev/null & done
YES_PIDS=$(jobs -p)
sudo /usr/share/bcc/tools/runqlat -m 5 1 > /tmp/lab-runqlat-stress.txt 2>&1
kill $YES_PIDS 2>/dev/null || true
echo "--- IDLE ---"; cat /tmp/lab-runqlat-idle.txt
echo "--- STRESS ---"; cat /tmp/lab-runqlat-stress.txt
```

`runqlat -m 5 1` échantillonne 5 secondes et affiche un histogramme en millisecondes de l'attente dans la file d'ordonnancement. Attendu : médiane et queue (p99) augmentent sous charge (`yes` occupe tous les CPU) et l'histogramme se décale à droite ; au repos, il reste près de zéro. `runqlat` mesure la **pression d'ordonnancement**, pas la latence réseau ni disque. Dans une VM à nombreux vCPU, vérifie `nproc` et adapte le nombre de `yes`.

### Étape 6 — Nettoyage et critères de réussite

```bash
kill "$HTTP_PID" 2>/dev/null || true
pkill -f '^yes$' 2>/dev/null || true
pgrep -a bpftrace || echo "aucun bpftrace restant"
rm -f /tmp/lab-open.py /tmp/lab-http.log /tmp/lab-strace.log /tmp/lab-tcp.out \
      /tmp/lab-runqlat-idle.txt /tmp/lab-runqlat-stress.txt
```

**Critères de réussite** : comptes cohérents autour de 1 000, durée comparée, PID corrélé à un cgroup, `curl` observé avec destination, preuve négative, histogrammes `runqlat` idle/stress comparés, aucun processus ni outil résiduel.

| Erreur | Cause probable | Correction |
|---|---|---|
| Compte `bpftrace` très inférieur à 1 000 | Libc passe par `openat2` ou `open`, filtre trop strict | Lister via `bpftrace -l 'tracepoint:syscalls:*open*'` |
| `tcpconnect` muet sur le loopback | Certaines versions BCC l'ignorent | Cibler une IP non loopback ou utiliser le fallback |

> ⚠️ **Piège** : si `tcpconnect` ou `curl` échoue à cause du port occupé, **documente l'écart**. Nettoie les processus de charge : `pkill -f '^yes$'`, puis `pgrep -a yes`.

---

## 🧠 Vérifie ta compréhension

1. Pourquoi une métrique eBPF ne doit-elle pas utiliser `pid` comme label principal ?
2. Dans quel cas Hubble est-il plus pertinent que `opensnoop`, et quand ne voit-il rien d'utile ?
3. Un événement `tcp_connect` apparaît serveur arrêté. Que prouve-t-il exactement ?
4. Pourquoi `strace` est-il plus coûteux qu'un compteur eBPF sur une boucle d'appels système ?
5. Quelles précautions prends-tu pour corréler une alerte runtime avec un pod et une requête applicative ?
6. Pourquoi `runqlat` ne mesure-t-il pas la latence applicative, et comment l'interpréter sous charge ?
7. Quel hook privilégier pour détecter l'exécution d'un processus, et comment surveiller la perte d'événements ?

<details><summary>Voir la réponse</summary>

`pid` est à très forte cardinalité et change à chaque exécution : les séries explosent et le stockage coûte cher. On agrège par service, conteneur, image ou code de retour, en gardant le PID comme champ d'événement.

</details>

<details><summary>Voir la réponse</summary>

Hubble voit les flux réseau du datapath Cilium : identités des pods, ports, verdicts de politique, DNS et L7 selon configuration. Il ne voit ni appels système, ni fichiers, ni processus : pour cela, `opensnoop`/`execsnoop`, Falco ou Tetragon.

</details>

<details><summary>Voir la réponse</summary>

Il prouve qu'un processus a appelé `tcp_connect`, donc qu'une **tentative** a eu lieu vers la destination observée. Pas que le serveur a répondu ni que la connexion a réussi : corrèle avec le code retour de `connect` (`sys_exit_connect`) ou les événements applicatifs.

</details>

<details><summary>Voir la réponse</summary>

`strace` repose sur `ptrace` : à chaque entrée/sortie d'appel système, le processus suivi est arrêté, le noyau notifie le traceur, qui le reprend. Ce stop/reprise coûte cher. Le compteur eBPF s'exécute dans le noyau sans arrêter le processus et n'envoie qu'un résumé.

</details>

<details><summary>Voir la réponse</summary>

On utilise le PID hôte et le cgroup v2 pour retrouver l'identifiant de conteneur, puis le pod et le service, en tenant compte du namespace PID et du risque de réutilisation (`start_time`, `exec_id`). On corrèle par fenêtre temporelle, avec une source de temps comparable ou un identifiant applicatif lu par uprobe, sans supposer que le `traceparent` soit visible dans un tracepoint. On documente pertes et rétention.

</details>

<details><summary>Voir la réponse</summary>

`runqlat` échantillonne les tracepoints `sched_*` et agrège le temps passé par une tâche prête mais non élue : c'est la **pression CPU**, pas le temps applicatif ni les latences réseau ou disque. Sous charge, médiane et queue s'élèvent et l'histogramme se décale à droite ; un résultat faible peut venir d'une VM à nombreux vCPU ou d'une charge insuffisante.

</details>

<details><summary>Voir la réponse</summary>

Privilégie `sched_process_exec` (ou `sched_process_exit`) ou le LSM `bprm_check_security` : stable, peu coûteux, événement rare, contrairement à un kprobe sur chaque `execve`. Pour les pertes, surveille les messages de `bpftrace`/BCC et les drops de Falco (`syscall_event_drops`) et de Hubble ; dimensionne le buffer, sachant que rien n'est rejoué si l'agent tombe.

</details>

---

## ✅ Synthèse

- **Piliers** : métriques (maps per-CPU), logs (ring buffer enrichi), traces (début/fin corrélés) ; `strace` arrête le processus via `ptrace`, eBPF agrège dans le noyau sans l'arrêter, mais ignore la sémantique applicative.
- **Cardinalité** : jamais `pid` ou `fd.name` comme label ; garde-les dans les événements, agrège par service, conteneur, image ou code de retour.
- **Outils** : `bpftrace` pour l'exploration, BCC (`execsnoop`, `opensnoop`, `runqlat`, `tcpconnect`, `biolatency`, `syscount`) pour les sondes prêtes, `bpftool` pour programmes, maps, attaches cgroup et BTF.
- **Hubble/Cilium** : réseau L3/L4, DNS et L7 selon configuration, `--verdict DROPPED` en preuve négative ; pas de fichiers ni de processus, buffer fini.
- **Budget** : quatre étages (hook, noyau, transport, utilisateur) ; tracepoint/fentry souvent de quelques centaines de ns à ~1 µs, kprobe souvent quelques µs ; la fréquence prime (1 µs × 100 000 événements/s ≈ 10 % d'un cœur).
- **Mesure et pertes** : charge reproductible, médiane et p99, drops (`syscall_event_drops`, Hubble) ; rien n'est rejoué si l'agent tombe.
- **Corrélation** : PID hôte + cgroup v2 + runtime/API Kubernetes ; attention aux namespaces PID, à `comm` (15 caractères), à la réutilisation de PID et aux fenêtres temporelles.
- **TP 2** : 1 000 `openat` comptés par `strace` et `bpftrace`, PID corrélé à `/proc/<pid>/cgroup`, `curl` vu par `tcpconnect`, preuve négative, `runqlat -m 5 1` avant/après `yes`, nettoyage.

> **À retenir** : la bonne question n'est pas « peut-on tout tracer ? » mais « quels signaux conserver, à quelle fréquence, avec quelle perte acceptable et quel budget CPU ? ».

---

> [← Module 1](02-module-1-fondations-ebpf.md) · [Index](README.md) · [Module 3 →](04-module-3-falco.md)
