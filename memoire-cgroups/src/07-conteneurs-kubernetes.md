# Module 7 — Conteneurs, Kubernetes et isolation mémoire

> **Objectifs**
>
> - Comprendre comment Docker/containerd et Kubernetes traduisent les demandes de mémoire en cgroups, limites et protections.
> - Maîtriser requests/limits, QoS (Guaranteed/Burstable/BestEffort), working set, éviction kubelet, `OOMKilled` et redémarrages.
> - Comprendre les pièges spécifiques : page cache compté, `/dev/shm`, `emptyDir` mémoire, sidecars, pods `Guaranteed`, limites du nœud.
> - Diagnostiquer un `OOMKilled` ou une éviction et dimensionner des workloads avec méthode.
> - Réaliser un audit de dimensionnement et un exercice de saturation.

**Durée** : 4 h · **Prérequis** : Modules 1-6.

## 7.0 Comprendre les concepts

Un conteneur n'est pas une petite VM : c'est un processus Linux isolé par des **namespaces** (ce qu'il voit) et limité par des **cgroups** (ce qu'il peut consommer). Tous les conteneurs d'un nœud partagent le même noyau, donc une fuite mémoire, un OOM ou une faille noyau ne restent pas forcément confinés. Kubernetes ajoute une couche de politique : `requests` sert au dimensionnement et à la QoS, `limits` est traduit en limite de cgroup, et la **QoS** (Guaranteed, Burstable, BestEffort) influence les décisions d'éviction en cas de pression sur le nœud.

Il faut distinguer plusieurs fins de vie. Un conteneur peut être tué par l'**OOM killer du cgroup** parce qu'il dépasse sa limite mémoire (`OOMKilled`), ou être **évincé** par le kubelet parce que le nœud manque de mémoire (`Evicted`). Un pod peut aussi être en `Pending` parce que le scheduler ne trouve pas de nœud avec assez de ressources *request*. Le page cache, les volumes `emptyDir` en mémoire (`medium: Memory`) et les buffers du runtime compliquent la lecture de `kubectl top`, qui ne montre qu'une partie de la comptabilité.

Enfin, les limites ne sont pas une allocation garantie : un `limit` élevé autorise le pic, mais ne protège pas du voisin bruyant si le nœud est surchargé. Le module propose de raisonner en **classe de charge** (latence critique, batch, cache), en marge de sécurité et en métriques de pression (PSI, `memory.events`, `oom_kill`), plutôt qu'à partir d'un seul chiffre de RSS. Il montre aussi comment auditer les réglages du runtime et du kubelet qui déterminent la réalité des limites.

## 7.1 De la requête Kubernetes au cgroup

Dans Kubernetes, chaque pod est un ensemble de conteneurs partageant un cgroup de pod (et un namespace réseau, IPC, etc.). Le kubelet, via le CRI (containerd/CRI-O), crée :

- un **cgroup de pod** (souvent `/kubepods.slice/kubepods-<qos>.slice/kubepods-<qos>-<poduid>.slice`) qui contient les cgroups des conteneurs ;
- un **cgroup par conteneur**, avec les limites mémoire.

**Requests et limits** :

- **Requests** : mémoire demandée pour la planification (scheduler) et la protection (`memory.min`/`low` selon les fonctionnalités et la QoS ; le kubelet configure `memory.min` à la request pour les pods Guaranteed/Burstable selon les versions et configurations, ou utilise des mécanismes de protection du nœud). Une request n'est pas une limite dure ; le conteneur peut utiliser plus si le nœud a de la place. Si une limite est déclarée sans request, l'API recopie en général la limite dans la request.
- **Limits** : `memory.max` du conteneur (limite dure). Si le conteneur dépasse sa limite et que le reclaim ne suffit pas, l'OOM cgroup tue un processus (souvent le processus principal) → statut `OOMKilled`, redémarrage selon `restartPolicy`.
- **Limite du pod** : historiquement, Kubernetes n'a pas de champ `limits.memory` au niveau du pod ; le kubelet écrit les `memory.max` sur les cgroups de conteneurs, et le cgroup du pod sert au regroupement, à la comptabilité et à l'éviction. Les versions récentes peuvent ajouter une limite de pod (`PodLevelResources`, selon version et feature gates) ; vérifiez les deux niveaux. Les sidecars comptent dans le pod, mais chacun a son propre cgroup et sa propre limite.
- **Limite du nœud** : la capacité du nœud (allocatable) est partagée ; le kubelet réserve de la mémoire pour le système (`kube-reserved`, `system-reserved`, `eviction-hard`), et évince des pods si le nœud manque de mémoire (voir 7.3).

**QoS** :

- **Guaranteed** : tous les conteneurs ont des requests et limites mémoire (et CPU) égales ; pods prioritaires pour la protection et le placement ; le kubelet peut protéger leur mémoire (`memory.min` = request) et ils sont moins susceptibles d'être évincés.
- **Burstable** : au moins une request/limite définie et pas Guaranteed ; usage élastique jusqu'à la limite ; éviction possible en cas de pression du nœud.
- **BestEffort** : aucune request/limite ; peut utiliser la mémoire disponible mais est le premier évincé et le premier soumis à l'OOM du nœud.

**`OOMKilled`** : le processus a été tué par l'OOM killer du cgroup (limite du conteneur) ou du nœud. Vérifiez `kubectl describe pod` (`Last State: Terminated, Reason: OOMKilled, Exit Code: 137`), `kubectl get pod -o yaml`, les événements, les logs du kubelet et `dmesg` du nœud. Attention : un conteneur peut être tué par l'OOM du **pod** (limite agrégée) ou du **nœud** (pression globale/éviction), pas seulement par sa propre limite ; et un `SIGKILL` par `kubectl delete`/liveness probe a aussi le code 137 sans OOM.

**Page cache** : le working set mémoire d'un conteneur (dans `kubectl top pod`/cAdvisor) est calculé à partir de l'usage mémoire moins le page cache inactif (selon les métriques cAdvisor/Kubernetes). Un conteneur qui lit beaucoup de fichiers peut voir `container_memory_usage_bytes` élevé (cache), sans que son working set le soit ; sa limite `memory.max` s'applique néanmoins à l'usage complet (y compris le cache compté), qui peut être récupéré sous pression. Un cache sale (écritures) peut bloquer le reclaim. En cas de dimensionnement, considérez le working set (anon + cache actif + shmem) et le pic, pas seulement la moyenne.

**`/dev/shm`** : dans Docker, `--shm-size` (défaut 64 Mo) crée un tmpfs ; dans Kubernetes, le montage `/dev/shm` par défaut est un `emptyDir` medium Memory avec une taille par défaut (souvent 64 Mo, dépend du runtime/CRI). Pour les bases de données ou les applications qui utilisent beaucoup `/dev/shm`, il faut un volume `emptyDir: {medium: Memory, sizeLimit: ...}` ou un volume dédié ; les pages écrites comptent dans la mémoire du pod et peuvent provoquer un `OOMKilled`. Un volume `hostPath` vers `/dev/shm` de l'hôte est à proscrire (isolation).

**Volumes `emptyDir` mémoire** : `medium: Memory` → tmpfs, compté dans la mémoire du pod ; `sizeLimit` limite la taille du volume, mais l'usage entre aussi dans `memory.max` du conteneur. `emptyDir` par défaut écrit sur le disque du nœud, peut déclencher l'éviction disque (`ephemeral-storage`), pas la mémoire. Les volumes `secret` sont montés en tmpfs (mémoire) mais leur taille est limitée par le pod ; attention aux fuites et aux permissions.

**Sidecars et init containers** : chaque conteneur a son cgroup et sa limite ; les sidecars (proxy, log, metrics) consomment de la mémoire et comptent dans le pod, mais leur limite est distincte de celle du conteneur principal. Un sidecar en `BestEffort` peut être tué sans affecter le principal, mais peut aussi consommer la mémoire du nœud ; en pratique, donnez des requests/limits à tous les conteneurs. Les init containers s'exécutent séquentiellement ; leur pic compte dans le pod, mais une fois terminés leur mémoire est libérée.

**Limites du nœud et eviction** : le kubelet surveille la mémoire du nœud (`memory.available`, working set, etc.) et déclenche des évictions selon `evictionHard`, `evictionSoft`, `evictionPressureTransitionPeriod`, et la priorité des pods (QoS, `priorityClassName`, usage au-delà des requests). Les évictions tuent des pods (souvent BestEffort/Burstable en premier) pour préserver le nœud ; elles peuvent être précédées de `MemoryPressure` et de l'arrêt de nouveaux pods. Les réservations `kube-reserved`/`system-reserved` et `evictionHard` doivent être configurées selon la capacité et la charge ; les valeurs par défaut (par exemple `memory.available<100Mi`) ne conviennent pas à tous les nœuds.

### 7.1.1 Du manifeste au cgroup, et trois fins de vie distinctes

Le scheduler ne planifie que sur les **requests** : il place un pod si la somme des requests tient, même si la somme des limites dépasse le nœud. Le kubelet transmet la spécification au runtime (CRI), qui crée les cgroups et écrit les limites (`systemd` : `/sys/fs/cgroup/kubepods.slice/...`). Selon la version et `MemoryQoS`, le kubelet configure aussi `memory.min`/`low`/`high` ; sinon la request reste une valeur de planification et de classement à l'éviction.

Un même exit code `137` recouvre des décideurs différents ; lisez la raison et le niveau avant de corriger :

| Mécanisme | Déclencheur | Trace typique | Mitigation |
|---|---|---|---|
| OOM de cgroup | `memory.max` d'un conteneur, pod ou parent atteint, reclaim insuffisant | Noyau ; `OOMKilled`, `memory.events oom_kill`, `dmesg CONSTRAINT_MEMCG` | Limite au-dessus du pic, réduire shmem/fuite, `oom.group` |
| Éviction kubelet | Pression du nœud (`memory.available`, `MemoryPressure`) | Kubelet ; `status.reason: Evicted`, événements `Evicted` | Réservations/seuils, requests réalistes, priorité, capacité |
| OOM global du nœud | Nœud sans mémoire récupérable | Noyau ; `dmesg CONSTRAINT_NODE`, `oom_score_adj` | Réservations, overcommit maîtrisé, surveiller noyau/DaemonSets |

Un pod `Pending` (`FailedScheduling`, mémoire insuffisante) n'a atteint aucune limite : le scheduler n'a pas trouvé de nœud dont la request tient. Un exit `137` peut aussi venir d'une sonde, d'un `delete` ou d'une préemption : le code seul ne prouve pas l'OOM.

### 7.1.2 Working set, usage et cache : lire les métriques

`memory.current` et `container_memory_usage_bytes` agrègent anonyme, page cache (dont shmem selon le noyau) et noyau attribué (slab, sockets, tables, piles), hors swap. Le **working set** utilisé par `kubectl top`, l'éviction et le dimensionnement retire le cache inactif : `working_set ≈ usage - inactive_file` (`total_inactive_file` en v1). Un usage de 500 Mio pour une limite de 512 peut n'être que 150 Mio de working set si 350 Mio sont du cache propre inactif, évincé presque gratuitement. À l'inverse, 470 Mio dont 430 d'anonyme, 20 de shmem et 20 de noyau, avec peu d'`inactive_file`, donnent un working set à 92 % : le prochain pic peut tuer. `memory.current` est ramené sous `memory.max` par reclaim ; s'il y reste collé, lisez `memory.events`, `inactive_file`, `file_dirty` et PSI.

`kubectl top pod` est échantillonné, arrondi et agrège les conteneurs sans montrer limite ni composition : utilisez-le pour une tendance. Dans Prometheus/cAdvisor, excluez le conteneur pause (`POD`) et n'additionnez pas working set et champs de `memory.stat` déjà inclus.

## 7.2 Diagnostiquer un OOMKilled

**Méthode** :

1. **Confirmer l'OOM** : `kubectl describe pod` (reason `OOMKilled`, exit 137), événements, logs du kubelet (`journalctl -u kubelet`), `dmesg` du nœud. Vérifier que ce n'est pas un `SIGKILL` d'une probe, d'un delete ou d'un preemption.
2. **Identifier le niveau** : limite du conteneur, limite du pod, mémoire du nœud (éviction), ou OOM global. `kubectl get pod -o yaml` pour limits/requests/QoS ; comparer la somme des limites au nœud ; regarder `kubectl describe node` (`Allocated resources`, conditions `MemoryPressure`), métriques cAdvisor/Prometheus, `memory.events` du cgroup si accessible.
3. **Regarder la courbe** : `container_memory_working_set_bytes`, `container_memory_usage_bytes`, `container_memory_rss`, `container_memory_cache`, `container_memory_swap`, `container_spec_memory_limit_bytes` ; dériver sur la durée, corréler avec la charge et les déploiements. Le pic précède-t-il l'OOM ? Quelle est la part cache vs anon vs shmem ?
4. **Expliquer** : fuite mémoire, pic de trafic, traitement de gros fichier, `/dev/shm`, sidecar, init container, volume mémoire, limite trop basse, fragmentation/THP, page cache compté, ou nœud en pression.
5. **Corriger** : dimensionner la limite (avec marge), réduire le working set (streaming, pagination, libérer les buffers), corriger la fuite, séparer les charges, ajuster `/dev/shm`/`emptyDir`, protéger les charges critiques (`Guaranteed`, `priorityClass`), configurer l'éviction du nœud, alerter sur working set/PSI.

**Attention aux métriques** : `container_memory_usage_bytes` et `container_memory_working_set_bytes` diffèrent ; `kubectl top` peut ne pas refléter exactement la limite ; la limite du pod et la somme des limites des conteneurs ; les métriques peuvent être agrégées ou échantillonnées. Ne basez pas un dimensionnement sur un seul panneau Grafana sans comprendre la définition.

**Exemple de dimensionnement** : un service présente 300 Mio de working set anonyme en régime, un pic à 450, 40 de shmem, 200 de cache utile, 30 de noyau attribué et un sidecar (request 50, limite 80), avec 20 % de marge. Pic principal : 450 + 40 + 200 + 30 = 720 Mio ; limite : 720 × 1,20 = 864, arrondie à 900. Request : 300 + 40 + 200 + 30 = 570, soit 600 (inclure le cache utile ; l'exclure est un choix de performance). Le pod demande 650 Mio et plafonne à 980. Placez `memory.high` au-dessus du pic soutenu et sous `max` (ici 800-850 Mio). Sur 8 Gio (allocatable ≈ 7 168 Mio), dix pods demandent 6 500 Mio de requests (91 %, sans DaemonSets) et 9 800 Mio de limites (137 %) ; un pic simultané à 800 Mio dépasse l'allocatable et déclenche reclaim/éviction.

**Preuves à conserver** : avant de redémarrer le pod, notez `restartCount`, `lastState.terminated`, les événements, `memory.events` et les métriques de la fenêtre précédente. Un `kubectl logs --previous` vide ne prouve rien : `SIGKILL` ne vide pas les buffers. Un pod recréé a un nouvel UID et des compteurs à zéro ; corrélez avec `dmesg`.

## 7.3 Isolation multi-tenant et pièges

- **Nœuds partagés** : la somme des limites des pods peut dépasser la capacité du nœud (overcommit) ; c'est normal (requests pour la planification, limites pour le plafond), mais en cas de saturation les pods peuvent être évincés/OOM. Dimensionnez la capacité et les réservations système, surveillez l'usage réel et le PSI du nœud.
- **Sidecars et daemonsets** : les DaemonSets (CNI, logs, monitoring) consomment sur chaque nœud, souvent hors budget des pods applicatifs ; comptez-les dans la capacité et donnez-leur des limites.
- **Mémoire noyau et comptabilité** : une partie de la mémoire noyau (slab, sockets, conntrack, buffers réseau) n'est pas toujours attribuée aux pods ; le nœud peut manquer de mémoire sans qu'un pod n'atteigne sa limite. Surveillez la mémoire noyau et les réservations.
- **Shmem et IPC** : volumes `/dev/shm` partagés, `hostIPC`, `hostPID`, sockets Unix entre pods ; un pod qui lit `/dev/shm` d'un autre peut voir ses données ; isolez les namespaces et les volumes.
- **Huge pages** : les pods qui demandent des huge pages (`resources.limits.hugepages-2Mi`) consomment des pages réservées du nœud ; le pool doit être dimensionné et les pods planifiés sur les nœuds appropriés. Les fautes et la fragmentation peuvent différer de la VM.
- **`MemoryQoS`/cgroup v2** : selon la version de Kubernetes et les fonctionnalités activées, le kubelet peut configurer `memory.min`/`low` et `memory.high` pour les pods (par exemple `MemoryQoS` alpha/beta), et `memory.oom.group=1` pour les pods. Vérifiez la version, les feature gates et la configuration de votre cluster ; ne supposez pas que les requests protègent automatiquement.
- **Runtime et cgroup driver** : `systemd` est le driver recommandé ; un driver `cgroupfs` avec cgroups v2 peut fonctionner mais complique la délégation et la coexistence avec systemd. Vérifiez `kubelet --cgroup-driver` et `stat -fc %T /sys/fs/cgroup`.
- **Rootless/root** : un conteneur privilégié ou avec des capabilities peut modifier les cgroups de l'hôte, monter des systèmes de fichiers, lire la mémoire d'autres processus ; limitez les privilèges, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `seccomp`, `AppArmor`/SELinux, `capabilities.drop: ["ALL"]`. La sécurité mémoire n'est pas qu'une question de limites.

### 7.3.1 Capacité du nœud, sidecars et limites de l'isolation

La capacité planifiable d'un nœud vaut approximativement `allocatable ≈ capacity - system-reserved - kube-reserved - evictionHard`. Sur 16 Gio (16 384 Mio) avec 1 024 de `system-reserved`, 1 024 de `kube-reserved` et 200 de `evictionHard`, allocatable ≈ 14 136 Mio. Après 1 200 Mio de DaemonSets et 15 % de marge, il reste environ 10 996 Mio de requests applicatives. Avec des pods à 650/980 Mio, on en place 16 par les requests (10 400 Mio), mais leurs limites totalisent 15 680 Mio et un pic corrélé (16 × 800 + 1 200 = 14 000 Mio) frôle l'allocatable : `MemoryPressure` et évictions. Vérifiez l'application des réservations (`--enforce-node-allocatable`) et prévoyez N+1, drain et `maxSurge`.

Un sidecar a son cgroup et sa limite propres ; un init container peut réserver plus que le régime normal au démarrage, et les pages qu'il écrit dans un volume mémoire persistent après sa mort. Un sidecar `BestEffort` est évincé en premier ; overhead de runtime et conteneurs de debug s'ajoutent aussi. Enfin, les cgroups ne protègent ni du noyau partagé, ni des canaux auxiliaires (KSM, THP, cache), ni d'un conteneur privilégié, de `hostPID`/`hostIPC`, d'un `hostPath` vers `/dev/shm` ou `/proc`, ni d'un `/sys/fs/cgroup` accessible en écriture : exigez non-root, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`, seccomp/LSM et `cgroupns` privé, et vérifiez-le dans les manifestes et le cluster.

## 7.4 TP associé / exercice de dimensionnement

Le TP 6 (Module 8) propose un audit mémoire et un dimensionnement multi-tenant complet. Pour ce module, réalisez l'exercice suivant sur un cluster de test ou un nœud local (kind/minikube) :

1. Déployez un pod avec un conteneur qui alloue progressivement de la mémoire anonyme, une limite de 256 Mo, et un sidecar léger. Provoquez un dépassement et observez `OOMKilled`, les événements, les métriques et les logs du nœud.
2. Ajoutez un volume `emptyDir` `medium: Memory` et écrivez-y 100 Mo ; observez la mémoire du pod et la limite.
3. Passez le pod en `Guaranteed` (requests = limits) et comparez le comportement à la pression du nœud (avec précaution).
4. Rédigez un dimensionnement (requests, limits, sidecar, `/dev/shm`, marge) pour un service décrit : 250 Mo de working set anon en régime, pics à 400 Mo, 150 Mo de page cache utile, sidecar 60 Mo, un traitement batch qui lit un CSV de 2 Go en streaming.

**Critères de réussite** : vous savez distinguer OOM conteneur/pod/nœud, lire les métriques pertinentes, et justifier les valeurs avec des marges et des tests.

### Manifeste prêt à copier

Le manifeste suivant crée un pod qui alloue 64 blocs de 8 MiB, soit 512 MiB, alors que sa limite est de 256 MiB. C'est volontaire : le conteneur doit être tué par l'OOM du cgroup et finir en `OOMKilled`.

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: mem-oom-demo
spec:
  restartPolicy: Never
  containers:
  - name: app
    image: python:3.12-alpine
    command:
    - python
    - -c
    - |
      import time
      blocks = []
      for i in range(64):
          blocks.append(bytearray(8 * 1024 * 1024))
          print(f"{i + 1} x 8 MiB alloués", flush=True)
          time.sleep(0.05)
    resources:
      requests:
        memory: "64Mi"
      limits:
        memory: "256Mi"
```

Enregistrez ce contenu dans `mem-oom-demo.yaml`, puis exécutez :

```bash
kubectl apply -f mem-oom-demo.yaml
kubectl get pod mem-oom-demo -w
```

Dans un autre terminal, pendant ou après l'exécution :

```bash
kubectl describe pod mem-oom-demo
kubectl get pod mem-oom-demo -o jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}{"\n"}'
kubectl get pod mem-oom-demo -o jsonpath='{.status.qosClass}{"\n"}'
kubectl logs mem-oom-demo --previous
kubectl delete pod mem-oom-demo
```

La sortie attendue contient `OOMKilled`, un code de sortie `137` et une QoS `Burstable` (request `64Mi` différente de la limite `256Mi`). Pour observer un pod `Guaranteed`, remplacez `requests.memory` par `"256Mi"` et ajoutez `requests.cpu` et `limits.cpu` à la même valeur (par exemple `100m`), puis recréez-le : la QoS n'est `Guaranteed` que si les requêtes et limites CPU et mémoire sont définies et égales pour tous les conteneurs.

Pour un volume mémoire explicitement borné, ajoutez ce volume et ce montage dans le conteneur :

```yaml
    volumeMounts:
    - name: data-memoire
      mountPath: /data
  volumes:
  - name: data-memoire
    emptyDir:
      medium: Memory
      sizeLimit: 64Mi
```

Puis écrivez dedans avec `kubectl exec mem-oom-demo -- dd if=/dev/zero of=/data/fill bs=1M count=200` depuis un conteneur qui reste vivant (ajoutez un `sleep`, sinon il se termine avant). Deux limites se superposent : `sizeLimit: 64Mi` borne le tmpfs (`ENOSPC` vers 64 Mio), mais les pages écrites comptent aussi dans `memory.max` et le working set. Un volume plein n'est donc pas un OOM ; pour un OOM par volume, conteneur, volumes et sidecars doivent dépasser la limite du conteneur ou du pod. `df` et `memory.current` ne mesurent pas la même chose.

## 7.5 Vérifiez votre compréhension

1. Pourquoi un pod peut-il être tué par OOM alors que son conteneur n'a pas atteint sa limite ?
2. Quelles métriques regarder pour un `OOMKilled` et pourquoi `container_memory_usage_bytes` seul peut-il tromper ?
3. Pourquoi `/dev/shm` ou un `emptyDir` mémoire peuvent-ils provoquer un `OOMKilled` ?
4. Pourquoi les DaemonSets et la mémoire noyau compliquent-ils le dimensionnement d'un nœud ?
5. Pourquoi les requests ne protègent-elles pas toujours contre l'éviction ou l'OOM ?

**Éléments de réponse**

1. Parce que la limite du pod (agrégée), celle du nœud, l'OOM global ou l'éviction du kubelet peuvent survenir avant la limite de son conteneur
    - Le sidecar ou un autre conteneur du pod peut aussi consommer le budget.

2. `container_memory_working_set_bytes` (working set), `container_memory_usage_bytes`, `container_memory_rss`, `container_memory_cache`, les limites (`container_spec_memory_limit_bytes`), `container_memory_swap`, et les événements/dmesg.
    - L'usage inclut le page cache récupérable, donc un usage proche de la limite peut être sain si le working set est bas, et inversement un working set sous-estimé peut cacher la pression.

3. Parce que les fichiers tmpfs/shmem sont stockés en RAM et comptés dans la mémoire du conteneur/pod :
    - Écrire dans `/dev/shm` ou un volume `emptyDir` mémoire consomme le budget `memory.max` et peut déclencher le reclaim/l'OOM.

4. Parce que les DaemonSets s'exécutent sur chaque nœud et consomment de la mémoire hors des pods applicatifs :
    - La mémoire noyau (slab, sockets, conntrack, buffers) peut être importante et n'est pas entièrement attribuée aux pods
    - Il faut réserver (`kube-reserved`/`system-reserved`) et surveiller.

5. Parce que les requests servent à la planification et à certaines protections (`memory.min/low`) mais pas à plafonner l'usage :
    - En cas de pression du nœud, les pods Burstable/BestEffort peuvent être évincés, et les OOM de pod/nœud ou les dépassements de limites peuvent tuer des processus.
    - Les requests ne sont pas des garanties absolues de mémoire physique.


> **À retenir**
> - **Requests = planification/protection, limits = plafond dur** ; le pod et le nœud ont aussi leurs limites.
> - **`OOMKilled` se diagnostique à trois niveaux** : conteneur, pod, nœud ; vérifiez les événements et les métriques.
> - **`/dev/shm`, `emptyDir` Memory, sidecars et init containers comptent** dans la mémoire.
> - **Le page cache et la mémoire noyau** ne se lisent pas dans le seul RSS ; dimensionnez avec le working set et les pics.
