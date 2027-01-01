# Module 7 — Conteneurs, Kubernetes et isolation mémoire

> [← Module 6](07-module-6-partage-secrets.md) · [Index](README.md) · [Module 8 →](09-module-8-dimensionner-auditer.md)

## 📖 Leçon du jour

Tu vas relier Kubernetes aux mécanismes des modules 4 et 5 : comment un `limits.memory: 512Mi` devient un `memory.max` dans un cgroup, pourquoi un pod peut mourir alors qu'il n'a pas atteint sa limite, et comment distinguer un **`OOMKilled`** d'une **éviction** ou d'un **`Pending`**. Tu sauras diagnostiquer et dimensionner avec méthode.

**Durée** : 4 h · **Prérequis** : modules 1 à 6 · **Exercice** : reproduire un `OOMKilled`, observer `/dev/shm`, comparer QoS, dimensionner.

---

## ☸️ L'analogie du prof : l'immeuble et le bureau de logement

Un pod est un **appartement** dans un quartier (le **nœud**).

- Le **scheduler** est le **bureau de logement** : il accepte un locataire si la somme des **requests** tient dans la capacité restante. Il ne vérifie **pas** les limites : un locataire peut demander 64 Mio et avoir le droit d'utiliser jusqu'à 256 Mio.
- Le **kubelet** est le **gestionnaire de l'immeuble** : il crée les compteurs (cgroups), fait appliquer les limites par le runtime, et surveille la pression du quartier pour **expulser** (éviction) des locataires.
- Le **runtime** (containerd, CRI-O) est le **déménageur** qui place réellement les processus dans les cgroups.
- Le **noyau** est le **règlement intérieur** : il facture chaque page au cgroup, déclenche le reclaim, puis l'**OOM** si un appartement dépasse sa limite.
- Le **bureau de logement** peut refuser un pod (`Pending`) alors que le quartier a de la place physique, parce que les requests des autres réservent déjà cette place.

| Décideur | Décision | Signal observable | Ce qu'il ne fait pas |
|---|---|---|---|
| **Scheduler** | place le pod selon requests / capacité | `Pending`, `FailedScheduling` | ne regarde ni les pics réels ni les limites |
| **Kubelet / CRI** | crée les cgroups, écrit `memory.max` (et `min/low/high` selon config) | fichiers cgroup, statut du pod | ne remplace pas l'OOM killer du noyau |
| **Kubelet (éviction)** | expulse un pod si le nœud manque de `memory.available` | `Evicted`, `MemoryPressure`, événements | ce n'est pas un OOM de cgroup |
| **Noyau (memcg OOM)** | tue un processus (ou tout le cgroup avec `oom.group`) au-delà de `memory.max` | `OOMKilled`, `memory.events`, `dmesg` | ne connaît ni les requests ni la QoS |
| **Noyau (OOM global)** | tue une victime sur le nœud sans mémoire récupérable | `CONSTRAINT_NODE`, `oom_score_adj` | ne raisonne pas en pods |

---

## 7.1 De la requête Kubernetes au cgroup

### Exemple chiffré : un pod Burstable

Un conteneur demande `requests.memory: 512Mi` et `limits.memory: 1Gi`.

1. **Admission / valeurs par défaut** : si vous n'avez déclaré qu'une limite, Kubernetes recopie souvent la limite dans la request ; sans aucune des deux, le conteneur est **BestEffort**. Ici 512 Mi < 1 Gi : la QoS est **Burstable**.
2. **Planification** : le scheduler cherche un nœud dont l'`allocatable` restant couvre **512 Mi** (la request). S'il n'en trouve pas : `Pending` (`FailedScheduling`). S'il en trouve un, il place le pod même si la somme des **limites** des pods du nœud dépasse la RAM : les limites sont des plafonds, pas des réservations.
3. **Création des cgroups** : le kubelet transmet la spécification au CRI ; containerd/CRI-O crée les cgroups (souvent sous `/kubepods.slice/...`) et écrit `memory.max = 1 Gi` sur le cgroup du **conteneur**. Le cgroup du **pod** sert à la comptabilité et, selon la version/configuration, à une limite de pod (`PodLevelResources`). Selon `MemoryQoS`, le kubelet peut aussi écrire `memory.min`/`low` (à partir de la request) et `memory.high`.
4. **Exécution et comptabilité** : les pages sont facturées au cgroup du conteneur, puis remontent au pod et à ses ancêtres. Le page cache des fichiers lus est inclus (récupérable), `/dev/shm` et `emptyDir: {medium: Memory}` sont du shmem, la mémoire noyau attribuée compte aussi. Le **working set** affiché par `kubectl top` retire le cache inactif : il peut être bien plus bas que `memory.current`.
5. **Dépassement** : si le conteneur touche assez d'anonyme pour dépasser 1 Gi, le contrôleur mémoire tente d'abord de récupérer du cache dans le cgroup. Si l'anonyme non swappable ne peut pas être récupéré, l'OOM de cgroup tue un processus (ou tout le cgroup si `memory.oom.group=1`). Le conteneur se termine avec le motif **`OOMKilled`** et le code **137** ; le kubelet le redémarre selon `restartPolicy` (avec backoff) ou le laisse en échec.
6. **Autres fins de vie** : si le nœud manque de mémoire avant que le conteneur n'atteigne sa limite, le kubelet peut **évincer** le pod (`Evicted`, `MemoryPressure`) ou le noyau déclencher un OOM global (`CONSTRAINT_NODE`). Un `SIGKILL` d'une sonde, d'un `kubectl delete` ou d'une préemption donne aussi 137 sans OOM.

📐 **[Schéma : du manifeste au cgroup et aux quatre fins de vie](diagrams/kubernetes-memoire.svg)**

```mermaid
flowchart TD
    M["Manifeste<br/>requests 512Mi<br/>limits 1Gi"] --> S["Scheduler<br/>vérifie les REQUESTS<br/>et l'allocatable"]
    S -- "pas assez de place" --> P["Pending<br/>FailedScheduling"]
    S -- "place trouvée" --> K["Kubelet + CRI<br/>crée les cgroups"]
    K --> C["Cgroup conteneur<br/>memory.max = 1Gi<br/>memory.min/low selon config"]
    C --> R["Exécution<br/>anon + file + shmem + kernel"]
    R -- "dépasse 1Gi,<br/>reclaim insuffisant" --> O["OOM de cgroup<br/>OOMKilled, exit 137"]
    R -- "nœud sous pression" --> E["Éviction kubelet<br/>Evicted, MemoryPressure"]
    R -- "nœud sans mémoire<br/>récupérable" --> G["OOM global<br/>CONSTRAINT_NODE"]
    R -- "SIGKILL externe,<br/>sonde, delete, préemption" --> X["exit 137<br/>sans OOM"]
    style M fill:#e8f1fb,stroke:#1d4ed8
    style C fill:#e8f7f1,stroke:#047857
    style O fill:#fdecec,stroke:#b91c1c
    style E fill:#fff7e8,stroke:#9a5b06
    style G fill:#fdecec,stroke:#b91c1c
    style P fill:#f1f5f9,stroke:#475569
```

### Pourquoi 512 Mi de request et 1 Gi de limite ne protègent pas du nœud

Nœud avec 2 Gi d'`allocatable`, 4 pods identiques (request 512 Mi, limite 1 Gi). Les requests totalisent exactement 2 Gi : le scheduler accepte les 4 pods. Si les 4 montent en même temps à 800 Mi (sous leur limite), la consommation atteint 3,2 Gi > 2 Gi : le nœud entre en pression, le kubelet évince des pods ou le noyau déclenche un OOM global, **alors qu'aucun conteneur n'a atteint sa limite**.

C'est toute la différence entre **planification sur requests** et **protection réelle sur limites**.

### Requests, limits et QoS

| Notion | Ce que c'est | Ce que ce n'est pas |
|---|---|---|
| **Request** | mémoire demandée au scheduler ; sert aussi de base à la QoS et, selon config (`MemoryQoS`), à `memory.min`/`low` | pas une limite dure : le conteneur peut consommer plus si le nœud a de la place |
| **Limit** | plafond traduit en `memory.max` (ou `high` avec `MemoryQoS`) | pas une réservation : le scheduler ne la prend pas en compte |
| **Limite de pod** | historiquement absente ; les `memory.max` sont sur les cgroups de conteneurs. `PodLevelResources` (versions récentes, feature gate) ajoute une limite agrégée | ne pas supposer qu'elle existe partout |
| **`allocatable` du nœud** | capacité moins `system-reserved`, `kube-reserved`, `evictionHard` | pas la RAM totale |

| QoS | Condition | Protection / éviction |
|---|---|---|
| **Guaranteed** | requests = limits pour **mémoire et CPU**, sur **tous** les conteneurs | prioritaire ; le kubelet peut protéger (`memory.min` = request) ; moins susceptible d'être évincé |
| **Burstable** | au moins une request/limite, mais pas Guaranteed | élastique jusqu'à la limite ; éviction possible en cas de pression du nœud |
| **BestEffort** | aucune request/limite | premier évincé ; premier soumis à l'OOM du nœud |

> ⚠️ **Piège QoS** : `requests.memory = limits.memory` **ne suffit pas** pour être `Guaranteed` ; il faut aussi des requests et limites **CPU** égales, sur **tous** les conteneurs du pod (sidecars compris). Sinon le pod reste `Burstable`.

### Working set, usage et cache : lire les métriques

- `container_memory_usage_bytes` / `memory.current` agrègent anonyme, page cache (dont shmem selon noyau) et noyau attribué, **hors swap**.
- **Working set** ≈ `usage - inactive_file` (le cache froid récupérable). C'est la métrique utilisée par `kubectl top`, l'éviction kubelet et le dimensionnement.

| Situation | `usage` | `working_set` | Lecture |
|---|---:|---:|---|
| 500 Mio d'usage pour une limite de 512, dont 350 de cache propre inactif | 500 | 150 | sain : le cache partira sans douleur sous pression |
| 470 Mio dont 430 d'anonyme, 20 de shmem, 20 de noyau, peu d'`inactive_file` | 470 | ≈ 460 (92 % de 512) | le prochain pic peut tuer |

**Exemple** : `memory.current` collé à `max` avec beaucoup de `inactive_file` peut être sain ; `working_set` à 92 % avec de l'anonyme dominant est un risque d'OOM. Vérifie toujours `inactive_file`, `file_dirty` et `file_writeback`.

> ⚠️ `kubectl top pod` est **échantillonné, arrondi et agrège les conteneurs** sans montrer limite ni composition : utilise-le pour une tendance. Dans Prometheus/cAdvisor, exclue le conteneur pause (`POD`) et n'additionne pas des champs déjà inclus.

### Trois fins de vie + un faux ami

| Mécanisme | Déclencheur | Trace typique | Mitigation |
|---|---|---|---|
| **OOM de cgroup** | `memory.max` d'un conteneur, pod ou parent atteint, reclaim insuffisant | `OOMKilled`, exit 137, `memory.events oom_kill`, `dmesg CONSTRAINT_MEMCG` | limite au-dessus du pic, réduire shmem/fuite, `oom.group` |
| **Éviction kubelet** | pression du nœud (`memory.available`, `MemoryPressure`) | `status.reason: Evicted`, événements `Evicted` | réservations/seuils, requests réalistes, priorité, capacité |
| **OOM global du nœud** | nœud sans mémoire récupérable | `dmesg CONSTRAINT_NODE`, `oom_score_adj` | réservations, overcommit maîtrisé, surveiller noyau/DaemonSets |
| **Faux ami : `Pending`** | scheduler sans nœud où la request tient | `FailedScheduling` | augmenter la capacité/requests réalistes ; **aucune limite atteinte** |
| **Faux ami : exit 137** | sonde, `delete`, préemption | pas de ligne OOM | le code 137 seul ne prouve **pas** l'OOM : corréler avec `reason` |

---

## 7.2 Diagnostiquer un `OOMKilled`

### La méthode en cinq étapes

1. **Confirmer l'OOM** : `kubectl describe pod` (`Reason: OOMKilled`, `Exit Code: 137`), événements, `journalctl -u kubelet`, `dmesg` du nœud. Vérifier que ce n'est pas un `SIGKILL` de sonde, de delete ou de préemption.
2. **Identifier le niveau** : conteneur, pod (limite agrégée), nœud (éviction ou OOM global), ou parent. Lire `kubectl get pod -o yaml` (limits/requests/QoS), `kubectl describe node` (`Allocated resources`, conditions `MemoryPressure`), `memory.events` du cgroup si accessible.
3. **Regarder la courbe** : `container_memory_working_set_bytes`, `container_memory_usage_bytes`, `container_memory_rss`, `container_memory_cache`, `container_memory_swap`, `container_spec_memory_limit_bytes` ; dériver sur la durée, corréler avec la charge et les déploiements. Le pic précède-t-il l'OOM ? Quelle est la part anon / cache / shmem ?
4. **Expliquer** : fuite, pic de trafic, traitement de gros fichier, `/dev/shm`, sidecar, init container, volume mémoire, limite trop basse, fragmentation/THP, page cache compté, nœud en pression.
5. **Corriger** : dimensionner la limite avec marge, réduire le working set (streaming, pagination, libérer les buffers), corriger la fuite, séparer les charges, ajuster `/dev/shm`/`emptyDir`, protéger les charges critiques (`Guaranteed`, `priorityClass`), configurer l'éviction du nœud, alerter sur working set/PSI.

### Exemple guidé : un `OOMKilled` pas à pas

Un pod redémarre en boucle ; `kubectl describe pod` indique `OOMKilled`, `Exit Code: 137`, limite `512Mi`.

**Étape 1 — confirmer la source.** `journalctl -k` / `dmesg` montre une ligne `CONSTRAINT_MEMCG` avec `oom_memcg=.../pod...`, `task_memcg=.../conteneur`, `Killed process ... anon-rss:500000kB, file-rss:20480kB, shmem-rss:8192kB, pgtables:4096kB`. C'est un OOM de cgroup, pas une éviction ni une sonde.

**Étape 2 — lire la composition.** `anon-rss ≈ 488 Mio` sur 512, `file-rss ≈ 20`, `shmem ≈ 8`, tables ≈ 4. L'anonyme domine et approche la limite : ce n'est pas un pic de cache récupérable, c'est une mémoire vivante non évincable sans swap. `working_set ≈ 500 Mio / 512` (≈ 98 %) : le moindre pic tue.

**Étape 3 — vérifier le niveau et l'historique.** `task_memcg` = le conteneur, `oom_memcg` = peut être le pod ou un parent. Vérifier `requests`/`limits`, `qosClass`, `restartCount`, `lastState`. Si request 128 Mi et limite 512 Mi : Burstable. Si `restartCount` augmente depuis des jours avec la même pente → fuite ou working set sous-dimensionné plutôt que pic ponctuel.

**Étape 4 — relier à la charge et aux volumes.** Corréler l'heure avec un déploiement, un batch, une requête lourde, un sidecar, un volume. `shmem-rss` élevé → tmpfs ; `file-rss` élevé + `file_dirty` → écritures/stockage lent ; `anon-rss` linéaire → fuite ou cache applicatif non borné.

**Étape 5 — choisir la correction.** Si le working set de régime est 450 Mio et le pic 500, une limite de 512 Mi est trop proche : passer à une limite avec marge (ex. 700 Mi) **après** avoir vérifié la capacité du nœud et des requests ; corriger le pic ou la fuite ; tester avec un pod de charge. Si le pic est réel et non fuitif, ajuster aussi la request et la QoS.

> ⚠️ **Erreur fréquente** : voir `OOMKilled` et passer immédiatement la limite de 512 Mi à 2 Gi sans regarder la courbe. Si la cause est une fuite, tu ne gagnes que quelques heures ; si la cause est un cache compté, tu gaspilles la capacité et tu déplaces le problème vers l'éviction.

### Exemple de dimensionnement chiffré

Service : 300 Mio de working set anonyme en régime, pic à 450, 40 de shmem, 200 de cache utile, 30 de noyau attribué, sidecar (request 50, limite 80), marge 20 %.

| Poste | Calcul | Valeur |
|---|---|---:|
| Pic conteneur principal (avec cache) | 450 + 40 + 200 + 30 | 720 Mio |
| Limite conteneur principal | 720 × 1,20 | ≈ 864 → **900 Mio** |
| Request conteneur principal | (300 + 40 + 200 + 30) × 1,10 | ≈ 627 → **650 Mio** |
| Request pod (avec sidecar) | 650 + 50 | 700 Mio |
| Limite pod (avec sidecar) | 900 + 80 | 980 Mio |
| `memory.high` | entre pic soutenu et `max` | 800–850 Mio |

Le cache utile est inclus dans la request et la limite : il est récupérable, mais si la performance en dépend, le retirer sous-dimensionne la mémoire nécessaire au débit.

**Capacité du nœud** : 8 Gio d'`allocatable` (≈ 7 168 Mio). Dix pods demandent 6 500 Mio de requests (91 %, sans DaemonSets) et 9 800 Mio de limites (137 %). Un pic simultané à 800 Mio dépasse l'allocatable et déclenche reclaim/éviction. L'overcommit des limites est normal ; le risque, ce sont les **pics corrélés**.

**Formule de capacité** :

```text
allocatable ≈ capacity - system-reserved - kube-reserved - evictionHard
```

Exemple : 16 Gio (16 384 Mio) − 1 024 `system-reserved` − 1 024 `kube-reserved` − 200 `evictionHard` ≈ **14 136 Mio**. Après 1 200 Mio de DaemonSets et 15 % de marge, il reste ≈ 10 996 Mio de requests applicatives. Avec des pods à 650/980 Mio, on en place 16 par les requests (10 400 Mio), mais leurs limites totalisent 15 680 Mio : un pic corrélé (16 × 800 + 1 200 = 14 000 Mio) frôle l'allocatable → `MemoryPressure` et évictions.

### Preuves à conserver avant de supprimer le pod

`kubectl describe pod`, `kubectl logs` (ou `--previous` si le conteneur a redémarré), `kubectl get pod -o yaml`, événements, ligne `dmesg`, et si possible une capture des courbes `working_set`, `usage`, `cache`, `rss`, `shmem`. **Après recréation, l'UID et les compteurs cgroup repartent à zéro** : sans preuve, l'incident devient impossible à reconstituer. Un `kubectl logs` vide ne prouve rien : `SIGKILL` ne vide pas les buffers.

---

## 7.3 Isolation multi-tenant et pièges

- **Nœuds partagés** : la somme des limites peut dépasser la capacité (overcommit normal), mais en cas de saturation les pods sont évincés ou tués. Surveille l'usage réel et la PSI du nœud.
- **Sidecars et DaemonSets** : les DaemonSets (CNI, logs, monitoring) consomment sur **chaque** nœud, souvent hors du budget des pods applicatifs ; compte-les dans la capacité et donne-leur des limites.
- **Sidecar et init containers** : chaque conteneur a son cgroup et sa limite ; un sidecar `BestEffort` peut être tué sans affecter le principal, mais peut consommer la mémoire du nœud. Un init container peut réserver plus que le régime au démarrage ; les pages qu'il écrit dans un volume mémoire **persistent** après sa mort.
- **Mémoire noyau** : slab, sockets, conntrack, buffers réseau ne sont pas toujours attribués aux pods ; le nœud peut manquer de mémoire sans qu'aucun pod n'atteigne sa limite.
- **`/dev/shm` et volumes mémoire** : `/dev/shm` par défaut est souvent un `emptyDir` mémoire de 64 Mio (variable selon runtime) ; `emptyDir: {medium: Memory, sizeLimit: ...}` compte dans le cgroup. Un `hostPath` vers `/dev/shm` de l'hôte expose la mémoire de l'hôte et casse l'isolation.
- **`emptyDir` disque** : sans `medium: Memory`, il écrit sur le disque du nœud et peut déclencher l'éviction `ephemeral-storage`, pas un OOM.
- **Huge pages** : `resources.limits.hugepages-2Mi` consomme le pool pré-réservé du nœud ; le pod doit être planifié sur un nœud qui en a, et le pool est dimensionné en amont.
- **`MemoryQoS` / `oom.group`** : selon la version de Kubernetes et les feature gates, le kubelet configure `memory.min`/`low`/`high` et `oom.group=1`. Vérifie la version et la configuration ; ne suppose pas que les requests protègent automatiquement.
- **Driver de cgroup** : `systemd` est recommandé sur cgroup v2 ; `cgroupfs` complique la délégation. Vérifie `kubelet --cgroup-driver` et `stat -fc %T /sys/fs/cgroup`.
- **Sécurité** : un conteneur privilégié ou avec des capabilities peut modifier les cgroups de l'hôte, monter des systèmes de fichiers, lire la mémoire d'autres processus. Exige `runAsNonRoot`, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`, seccomp/AppArmor/SELinux, `cgroupns` privé ; vérifie-le dans les manifestes et dans le cluster.

### Diagnostic d'un nœud en pression, pas à pas

Quand plusieurs pods sont tués ou évincés en même temps, commence par le **nœud**, pas par le pod.

1. **Conditions et réservations** : `kubectl describe node` → conditions (`MemoryPressure`), `Allocated resources` (requests et limits), `Capacity`/`Allocatable`, réservations `kube-reserved`/`system-reserved`. Vérifie les `evictionHard`/`evictionSoft` et `--enforce-node-allocatable`.
2. **Somme des requests et des limites** : requests proches de 100 % de l'`allocatable` → nœud planifié plein ; le moindre pic imprévu crée de la pression. Limites très supérieures à l'allocatable → overcommit assumé, risque de pics simultanés.
3. **Usage réel par pod** : additionne les working sets (hors cache inactif) et les `container_memory_usage_bytes` par conteneur, en incluant DaemonSets, sidecars et conteneurs d'infrastructure.
4. **Mémoire non attribuée** : mémoire noyau (slab, sockets, conntrack), volumes tmpfs, processus hors Kubernetes.
5. **Qui a été tué et comment** : distingue `Evicted` (kubelet), `OOMKilled` (noyau/memcg) et OOM global (`CONSTRAINT_NODE`). Regarde les priorités (`priorityClassName`), la QoS et l'ordre temporel.
6. **Corriger à la bonne échelle** : requests (réserver la vraie capacité), limites (plafonner les pics), réservations/eviction (préserver le nœud), répartition (anti-affinité, DaemonSets limités), volumes mémoire. Ajoute une marge N+1 et teste une saturation contrôlée.

**Exemple chiffré** : nœud de 8 Gio d'`allocatable`, requests totales 7,2 Gio (90 %), working sets réels 8,4 Gio (105 %) car plusieurs Burstable dépassent leurs requests. Un batch lance 2 Gio de lecture en cache et un pod monte à 1 Gio : `memory.available` passe sous `evictionHard`, le kubelet passe le nœud en `MemoryPressure` et évince des pods BestEffort/Burstable ; si la pression continue, le noyau peut déclencher un OOM global. **Aucun conteneur n'a forcément dépassé son `memory.max`** : le problème est la somme des working sets par rapport à la capacité.

> ⚠️ **Piège** : `kubectl top nodes` est échantillonné et incomplet ; la somme des `limits` ne dit pas si le nœud est surchargé (ce sont les requests, les working sets réels et les réservations qui comptent). Une éviction sans `OOMKilled` n'est **pas** un OOM de cgroup.

### Ce que les cgroups ne protègent pas

L'isolation mémoire n'est pas une isolation complète : les conteneurs partagent le noyau, les canaux auxiliaires (KSM, THP, cache), et un conteneur privilégié, `hostPID`/`hostIPC` ou un `hostPath` vers `/dev/shm`/`/proc` peut lire la mémoire d'autrui. Les cgroups bornent la **consommation**, pas la **confidentialité** ni le noyau.

---

## 7.4 Exercice de dimensionnement et de saturation

### Étape 1 — Reproduire un `OOMKilled`

Manifeste prêt à copier (`mem-oom-demo.yaml`) : le conteneur alloue 64 blocs de 8 Mio (512 Mio) alors que sa limite est de 256 Mio. Il doit être tué par l'OOM du cgroup et finir en `OOMKilled`.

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

```bash
kubectl apply -f mem-oom-demo.yaml
kubectl get pod mem-oom-demo -w
# dans un autre terminal, pendant ou après :
kubectl describe pod mem-oom-demo
kubectl get pod mem-oom-demo -o jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}{"\n"}'
kubectl get pod mem-oom-demo -o jsonpath='{.status.qosClass}{"\n"}'
kubectl logs mem-oom-demo
kubectl delete pod mem-oom-demo
```

**Lecture du manifeste** :

- `restartPolicy: Never` fige l'état terminal pour observer `lastState.terminated.reason` (avec `Always`, le kubelet redémarre en boucle et l'état défile).
- Le script garde une référence à chaque bloc (`blocks.append`) pour empêcher le ramasse-miettes ; `bytearray(8 * 1024 * 1024)` écrit réellement 8 Mio (pas seulement virtuels) ; `flush=True` rend la progression visible ; `sleep(0.05)` ralentit la croissance pour laisser le temps d'observer.
- `requests 64Mi` / `limits 256Mi` → QoS **Burstable**, car request ≠ limit (et pas de CPU déclaré).
- Attendu : `OOMKilled`, exit `137`, QoS `Burstable` ; la progression s'arrête vers le 32ᵉ bloc ; `dmesg` sur le nœud montre `CONSTRAINT_MEMCG`, `anon-rss` élevé.

**Pour obtenir un `Guaranteed`** : remplace `requests.memory` par `"256Mi"` et ajoute `requests.cpu: "100m"` **et** `limits.cpu: "100m"` (mêmes valeurs). Sans la partie CPU, le pod reste `Burstable`. Pour un `BestEffort`, retire complètement `resources`.

**Pour le volume mémoire** (`emptyDir` avec `medium: Memory`) :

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

Ajoute un `sleep` pour que le conteneur reste vivant, puis :

```bash
kubectl exec mem-oom-demo -- dd if=/dev/zero of=/data/fill bs=1M count=200
```

Attendu : `No space left on device` (`ENOSPC`) vers 64 Mio **sans OOM** si le conteneur a encore de la marge ; si le conteneur a déjà consommé l'essentiel de sa limite en anonyme, l'écriture peut déclencher un OOM **avant** `ENOSPC`. `df -h /data` et `memory.current` ne mesurent pas la même chose.

### Étape 2 — Tableau d'observations à consigner

| Observation | Pod Burstable (64Mi/256Mi) | Pod Guaranteed (256Mi/256Mi) | Volume `emptyDir` Memory (64Mi) | Ce qu'il faut savoir expliquer |
|---|---|---|---|---|
| `status.qosClass` | `Burstable` | `Guaranteed` (CPU **et** mémoire égaux) | dépend du pod hôte | `Guaranteed` exige l'égalité mémoire **et** CPU pour tous les conteneurs |
| Raison de fin | `OOMKilled` | `OOMKilled` si dépassement de 256 Mio | pas d'OOM si le volume est borné à 64 Mio | un volume plein peut donner `ENOSPC` sans tuer le processus |
| Code de sortie | `137` | `137` (ou autre si sonde/delete) | 0 ou processus vivant | `137` seul ne prouve pas l'OOM : corréler avec `reason` |
| `restartCount` | augmente (si `Always`/`OnFailure`) ; 0 avec `Never` | idem | 0 tant que le pod ne meurt pas | `Never` fige l'état pour l'observation |
| `describe` / événements | `OOMKilled`, éventuel `BackOff` | `OOMKilled`, pas d'`Evicted` si le nœud va bien | événements de volume/écriture | les événements donnent la chronologie et la raison |
| `dmesg` nœud | `CONSTRAINT_MEMCG`, `oom_memcg` | idem ; la protection `min` peut changer le comportement | pas de ligne OOM si `ENOSPC` | `oom_memcg` et `task_memcg` peuvent différer |
| Mémoire du pod | working set ≈ 250 Mio au pic, usage ≈ limite | working set ≈ 250 Mio, `min` ≈ request | `memory.current` monte avec les écritures tmpfs | `working_set` exclut le cache inactif, **pas** le shmem |
| Occupation du volume | n/a | n/a | `df` ≈ 64 Mio pleins ; `ENOSPC` au-delà | `sizeLimit` borne le tmpfs, `memory.max` borne le cgroup |

### Étape 3 — Comparer les QoS sous pression du nœud

Avec un cluster de test (kind/minikube), compare un pod `Guaranteed` et un pod `Burstable` sous pression du nœud : ce n'est pas la limite qui change (chacun est tué s'il dépasse la sienne), c'est la **protection et l'ordre d'éviction**. Un pod `Guaranteed` avec `requests = limits` n'est pas immunisé contre un OOM de **nœud** si la capacité totale est insuffisante.

### Étape 4 — Rédiger un dimensionnement

Service : 250 Mio de working set anonyme en régime, pics à 400 Mio, 150 Mio de page cache utile, sidecar 60 Mio, traitement batch qui lit un CSV de 2 Gio **en streaming**. Justifie chaque valeur : request, limite du conteneur principal, limite du pod, `memory.high`, `/dev/shm`, marge du nœud. (Un corrigé détaillé est proposé dans l'annexe E et au module 8.)

---

## 🧠 Vérifiez votre compréhension

1. Pourquoi un pod peut-il être tué par OOM alors que son conteneur n'a pas atteint sa limite ?
2. Quelles métriques regarder pour un `OOMKilled`, et pourquoi `container_memory_usage_bytes` seul peut tromper ?
3. Pourquoi `/dev/shm` ou un `emptyDir` mémoire peuvent-ils provoquer un `OOMKilled` ?
4. Pourquoi les DaemonSets et la mémoire noyau compliquent-ils le dimensionnement d'un nœud ?
5. Pourquoi les requests ne protègent-elles pas toujours contre l'éviction ou l'OOM ?

<details><summary>Réponses</summary>

1. Parce que la limite du **pod** (agrégée), celle du **nœud**, l'OOM global ou l'éviction du kubelet peuvent survenir avant la limite de son conteneur. Un sidecar ou un autre conteneur du pod peut aussi consommer le budget, et `oom_memcg` peut désigner un parent.
2. `container_memory_working_set_bytes` (working set), `container_memory_usage_bytes`, `container_memory_rss`, `container_memory_cache`, `container_spec_memory_limit_bytes`, `container_memory_swap`, les événements et `dmesg`. L'usage inclut le page cache récupérable : un usage proche de la limite peut être sain si le working set est bas ; à l'inverse un working set élevé peut cacher la pression.
3. Parce que les fichiers tmpfs/shmem sont stockés en RAM et comptés dans la mémoire du conteneur/pod : écrire dans `/dev/shm` ou un volume `emptyDir` mémoire consomme le budget `memory.max` et peut déclencher reclaim/OOM.
4. Parce que les DaemonSets s'exécutent sur chaque nœud et consomment hors des pods applicatifs ; la mémoire noyau (slab, sockets, conntrack) peut être importante et n'est pas entièrement attribuée aux pods. Il faut réserver (`kube-reserved`/`system-reserved`) et surveiller.
5. Parce que les requests servent à la planification et à certaines protections (`memory.min/low`) mais pas à plafonner l'usage. En cas de pression du nœud, les pods Burstable/BestEffort peuvent être évincés, et les OOM de pod/nœud ou les dépassements de limites peuvent tuer des processus. Les requests ne sont pas des garanties absolues de mémoire physique.
</details>

---

## ⚠️ Les pièges du module 7

| Piège | Réalité |
|---|---|
| « `limits = requests` garantit l'absence d'OOM » | non : la capacité du nœud, les pics corrélés et les réservations comptent |
| « Le scheduler vérifie les limites » | il ne regarde que les requests et l'allocatable |
| « `OOMKilled` = limite du conteneur dépassée » | pas toujours : pod, parent, nœud, ou éviction ; lire `oom_memcg`/`task_memcg` |
| « exit 137 = OOM » | 137 = SIGKILL ; une sonde, un delete ou une préemption le donnent aussi |
| « `Evicted` = OOM » | non : décision du kubelet sous `MemoryPressure` |
| « `Pending` = mémoire insuffisante sur le nœud » | souvent : le scheduler ne trouve pas de nœud où la **request** tient |
| « `kubectl top` montre tout » | échantillonné, arrondi, agrégé, sans limite ni composition |
| « `/dev/shm` plein = OOM » | `ENOSPC` si le tmpfs est borné ; l'OOM vient du cgroup |
| « Un sidecar BestEffort est inoffensif » | il peut consommer le nœud et être évincé sans prévenir |
| « Les cgroups isolent tout » | ils bornent la consommation, pas la confidentialité ni le noyau |

---

## ✅ Ce que tu sais faire à la fin du module 7

- [x] Expliquer le trajet manifeste → scheduler → kubelet/CRI → cgroup → noyau.
- [x] Distinguer requests, limits, QoS, working set et usage.
- [x] Différencier `OOMKilled` de cgroup, OOM global, `Evicted`, `Pending` et exit 137.
- [x] Diagnostiquer un `OOMKilled` en cinq étapes et collecter les preuves.
- [x] Dimensionner un service et vérifier la capacité d'un nœud.
- [x] Reproduire et expliquer un OOM de cgroup et un volume mémoire en `ENOSPC`.

> **À retenir** : **requests = planification/protection, limits = plafond dur** ; le pod et le nœud ont aussi leurs limites. `OOMKilled` se diagnostique à **trois niveaux** (conteneur, pod, nœud), et le page cache, le shmem, les sidecars et le noyau comptent dans le budget.

---

> [← Module 6](07-module-6-partage-secrets.md) · [Index](README.md) · [Module 8 →](09-module-8-dimensionner-auditer.md)
