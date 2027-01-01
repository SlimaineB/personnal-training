# Module 7 : Conteneurs, Kubernetes et isolation mémoire

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> - Le scheduler planifie sur les requests ; les limites deviennent `memory.max` et ne réservent rien. La QoS (Guaranteed, Burstable, BestEffort) pilote la protection et l'éviction.
> - Le working set (`usage - inactive_file`) est la métrique de dimensionnement ; `usage` inclut le cache, `kubectl top` est échantillonné.
> - `OOMKilled` = OOM de cgroup ou de nœud ; `Evicted` = décision du kubelet ; `Pending` = problème de planification ; tous peuvent partager le code 137 avec un `SIGKILL`.
> - Diagnostiquer un `OOMKilled` : confirmer, identifier le niveau, lire la courbe et la composition, corréler avec la charge, corriger la cause, conserver les preuves.
> - Nœud sous pression : vérifiez réservations, requests, somme des working sets, DaemonSets, mémoire noyau et volumes ; isolez privilèges et namespaces.

## 3. La construction mentale

![Mémoire des conteneurs et Kubernetes](assets/diagrams/kubernetes-memoire.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **8.1 De la requête Kubernetes au cgroup**
- **8.2 QoS, working set et métriques**
- **8.3 Diagnostiquer un OOMKilled**
- **8.4 Isolation multi-tenant et nœud sous pression**

## 4. Le mécanisme réel

### 8.1 De la requête Kubernetes au cgroup

Un **conteneur** n'est pas une petite VM : c'est un processus Linux isolé par des **namespaces** (ce qu'il voit) et limité par des **cgroups** (ce qu'il peut consommer). Tous les conteneurs d'un nœud partagent le même noyau, donc une fuite, un OOM ou une faille noyau ne restent pas forcément confinés. Un **pod** regroupe un ou plusieurs conteneurs partageant réseau, IPC et éventuellement volumes, avec un cgroup de pod agrégé et un cgroup par conteneur. Le **scheduler** place les pods selon les **requests** ; le **kubelet** et le **CRI** (containerd/CRI-O) créent les cgroups et écrivent les limites ; le **noyau** facture les pages et déclenche le reclaim ou l'OOM.

**Pas à pas d'un manifeste à la mort d'un conteneur.** Pod Burstable avec `requests.memory: 512Mi` et `limits.memory: 1Gi`. (1) Admission : si seule une limite est déclarée, l'API recopie souvent la limite dans la request ; sans request ni limite, le pod est BestEffort. (2) Planification : le scheduler cherche un nœud dont l'`allocatable` restant couvre 512 Mi ; sinon `Pending` (`FailedScheduling`). Il peut placer le pod même si la somme des limites dépasse la RAM : les limites sont des plafonds, pas des réservations. (3) Création : kubelet et CRI créent les cgroups (`/kubepods.slice/...`) et écrivent `memory.max=1Gi` sur le conteneur ; selon `MemoryQoS`, le kubelet peut aussi écrire `memory.min`/`low` depuis la request et `memory.high`. (4) Exécution : les pages sont facturées au conteneur puis remontent au pod et aux ancêtres ; page cache, shmem (`/dev/shm`, `emptyDir{medium: Memory}`) et mémoire noyau attribuée comptent. (5) Dépassement : si l'anonyme non swappable dépasse 1 Gi, l'OOM tue un processus ou tout le cgroup avec `oom.group=1` ; le conteneur finit en `OOMKilled` (137) et redémarre selon `restartPolicy`. (6) Autres fins : si le nœud manque de mémoire, kubelet peut l'**évincer** (`Evicted`, `MemoryPressure`) ou le noyau déclencher un OOM global (`CONSTRAINT_NODE`) ; sonde, `kubectl delete` ou préemption donnent aussi 137.

**Exemple chiffré : requests ≠ protection.** Nœud avec 2 Gi d'`allocatable` et quatre pods (request 512 Mi, limite 1 Gi). Les requests totalisent 2 Gi : le scheduler accepte les quatre. Si les quatre montent à 800 Mi, la consommation atteint 3,2 Gi > 2 Gi : le nœud entre en pression, kubelet évince ou le noyau déclenche un OOM global, alors qu'aucun conteneur n'a atteint 1 Gi. Un seul pod pourrait monter à 1 Gi sans OOM de cgroup, mais évincerait les autres.

**Ce que les requests et limites deviennent.** `requests` sert au scheduler, à la QoS et, selon `MemoryQoS`, aux protections `memory.min`/`low` ; ce n'est pas un plafond. `limits` devient `memory.max` du conteneur ; il n'existe historiquement pas de limite de pod (le cgroup du pod sert au regroupement et à la comptabilité), mais les versions récentes peuvent introduire `PodLevelResources` ; vérifiez les deux niveaux. Le nœud a aussi des réservations `kube-reserved`/`system-reserved` et des seuils `evictionHard`/`evictionSoft` (par exemple `memory.available<100Mi`) : ils déterminent la capacité réellement planifiable.

**Piège** : croire qu'une request garantit la mémoire ; elle réserve de la capacité de planification, pas de la RAM au moment du pic. **Piège** : déclarer une limite sans request, ou l'inverse, sans comprendre ce que l'API recopie. **Piège** : oublier que le scheduler peut refuser un pod (`Pending`) alors que le nœud a de la RAM libre, parce que les requests des autres pods réservent déjà cette RAM.

### 8.2 QoS, working set et métriques

La **QoS** (`qosClass`) classe les pods selon leurs requests et limites. **Guaranteed** : tous les conteneurs ont des requests égales à leurs limites pour la mémoire et le CPU ; le pod est prioritaire pour la protection (le kubelet peut écrire `memory.min` = request) et moins susceptible d'être évincé. **Burstable** : au moins une request ou limite est définie sans être Guaranteed ; l'usage est élastique jusqu'à la limite, l'éviction est possible sous pression. **BestEffort** : aucune request ni limite ; le pod peut utiliser la mémoire disponible mais est le premier évincé et le premier soumis à l'OOM du nœud. La QoS influence l'éviction et la protection, pas la limite elle-même.

Le **working set** est la métrique clé : `working_set ≈ usage - inactive_file`. `memory.current` et `container_memory_usage_bytes` agrègent anonyme, page cache (dont shmem selon le noyau) et noyau attribué, hors swap. Un usage de 500 Mio pour une limite de 512 Mio peut n'être que 150 Mio de working set si 350 Mio sont du cache propre inactif ; à l'inverse, 470 Mio dont 430 Mio d'anonyme placent le working set à 92 %. `kubectl top pod` est échantillonné, arrondi et agrège les conteneurs sans montrer la limite ni la composition : utilisez-le pour une tendance. Dans Prometheus/cAdvisor, excluez le conteneur `pause` (`POD`) et ne doublez pas les postes déjà inclus dans `usage`.

**Tableau des fins de vie.**

| Mécanisme | Déclencheur | Trace typique | Mitigation |
|---|---|---|---|
| OOM de cgroup | `memory.max` conteneur, pod ou parent atteint, reclaim insuffisant | `OOMKilled`, `memory.events oom_kill`, `dmesg CONSTRAINT_MEMCG` | Limite au-dessus du pic, réduire shmem/fuite, `oom.group` |
| Éviction kubelet | Pression du nœud (`memory.available`, `MemoryPressure`) | `status.reason: Evicted`, événements kubelet | Réservations, seuils, requests réalistes, priorité |
| OOM global du nœud | Nœud sans mémoire récupérable | `dmesg CONSTRAINT_NODE`, `oom_score_adj` | Réservations, overcommit maîtrisé, surveiller noyau/DaemonSets |

**Volumes mémoire et sidecars.** `/dev/shm` (Docker `--shm-size`, défaut 64 Mio) et `emptyDir{medium: Memory}` sont du tmpfs compté dans le pod et soumis à `memory.max` ; `sizeLimit` borne le volume mais son usage entre aussi dans la limite. Un `emptyDir` par défaut écrit sur le disque et peut déclencher une éviction `ephemeral-storage`. Les volumes `secret` sont montés en tmpfs. Chaque sidecar a son cgroup et sa limite ; un sidecar BestEffort est évincé en premier mais consomme la mémoire du nœud. Les init containers s'exécutent séquentiellement et leur pic compte dans le pod.

**Piège** : confondre `container_memory_usage_bytes` (cache inclus) et `container_memory_working_set_bytes` (cache inactif retiré) ; écrivez la formule utilisée dans vos dashboards. **Piège** : croire que `Guaranteed` protège d'un OOM de nœud si la capacité totale est insuffisante ; `requests = limits` aide à l'éviction et à la planification, pas à créer de la RAM. **Piège** : oublier les sidecars, DaemonSets et volumes mémoire dans le budget du pod ou du nœud.

### 8.3 Diagnostiquer un OOMKilled

**Méthode en six étapes.** (1) **Confirmer l'OOM** : `kubectl describe pod` (`OOMKilled`, 137), événements, logs kubelet, `dmesg`/`journalctl -k` ; écarter un `SIGKILL` de sonde, de `delete` ou de préemption. (2) **Identifier le niveau** : conteneur, pod, nœud (éviction) ou OOM global ; `kubectl get pod -o yaml` pour requests, limites et QoS ; `kubectl describe node` pour `Allocated resources`, `Capacity`/`Allocatable` et `MemoryPressure` ; `memory.events` si accessible. (3) **Regarder la courbe** : `container_memory_working_set_bytes`, `usage_bytes`, `rss`, `cache`, `swap`, `spec_memory_limit_bytes` ; pic, durée, part cache/anon/shmem, corrélation avec charge et déploiements. (4) **Expliquer** : fuite, pic de trafic, gros fichier, `/dev/shm`, sidecar, init container, volume mémoire, limite trop basse, fragmentation/THP, nœud en pression. (5) **Corriger** : dimensionner avec marge, réduire le working set, corriger la fuite, séparer les charges, ajuster `/dev/shm`/`emptyDir`, protéger les charges critiques, configurer l'éviction et alerter sur le working set et la PSI. (6) **Conserver les preuves** avant suppression : `kubectl describe`, `logs --previous`, YAML, événements, ligne `dmesg`, courbes.

**Exemple guidé.** Pod en boucle de redémarrage : `Reason: OOMKilled`, `Exit Code: 137`, limite `512Mi`. `dmesg` contient `constraint=CONSTRAINT_MEMCG`, `oom_memcg=.../pod...`, `task_memcg=.../conteneur`, `anon-rss≈488 Mio`, `file-rss≈20 Mio`, `shmem-rss≈8 Mio`, `pgtables≈4 Mio`. L'anonyme domine : working set ≈ 500 Mio sur 512 (98 %), pas du cache récupérable. Si `requests.memory=128Mi` et `limits.memory=512Mi`, le pod est Burstable. Une pente qui grimpe depuis des jours oriente vers une fuite ou un sous-dimensionnement plutôt qu'un pic ponctuel. Corrélez l'heure avec un déploiement, un batch, un sidecar ou un volume; si le pic est réel, augmentez la limite avec marge (700 Mi), la request et vérifiez le nœud ; sinon corrigez la cause.

**Erreur fréquente** : passer la limite de 512 Mi à 2 Gi sans lire la courbe. **Piège** : un `kubectl logs --previous` vide ne prouve rien, `SIGKILL` ne vide pas les buffers. **Piège** : après recréation, les compteurs cgroup repartent à zéro : sans capture préalable, l'incident est impossible à reconstituer. **Piège** : `oom_memcg` (limite franchie) diffère de `task_memcg` (emplacement de la victime).

### 8.4 Isolation multi-tenant et nœud sous pression

Quand plusieurs pods sont tués ou évincés, commencez par le nœud. (1) `kubectl describe node` : `MemoryPressure`, `Allocated resources`, `Capacity`/`Allocatable`, `kube-reserved`/`system-reserved`, `evictionHard`/`evictionSoft`. (2) Comparez requests et limites à l'`allocatable` ; des requests à 90 % laissent peu de marge. (3) Additionnez les working sets réels, DaemonSets, sidecars et conteneurs d'infrastructure inclus. (4) Regardez la mémoire non attribuée : slab, sockets, conntrack, buffers réseau, tmpfs, processus hors Kubernetes. (5) Distinguez `Evicted` (kubelet), `OOMKilled` (memcg) et `CONSTRAINT_NODE` (OOM global), avec QoS, `priorityClassName` et ordre temporel. (6) Corrigez à la bonne échelle : requests, limites, réservations, éviction, répartition, volumes mémoire, marge N+1.

**Exemple chiffré.** Nœud de 16 384 Mio avec 1 024 Mio de `system-reserved`, 1 024 Mio de `kube-reserved` et 200 Mio d'`evictionHard` : `allocatable ≈ 14 136 Mio`. Après 1 200 Mio de DaemonSets et 15 % de marge, il reste ≈ 10 996 Mio de requests applicatives. Avec des pods à 650 Mio de request et 980 Mio de limite, 16 tiennent par les requests (10 400 Mio), mais leurs limites totalisent 15 680 Mio et un pic corrélé (16 × 800 + 1 200 = 14 000 Mio) frôle l'allocatable : `MemoryPressure` et évictions, sans qu'aucun conteneur ait forcément dépassé son `memory.max`.

**Pièges d'isolation.** Les pics corrélés (lot à la même heure, déploiement qui recharge les caches, DaemonSet qui grossit) sont le vrai risque. Les **sidecars** et **DaemonSets** consomment souvent hors budget ; limitez-les et comptez-les. Une partie de la **mémoire noyau** n'est pas attribuée aux pods. Les **volumes partagés** (`/dev/shm`, `hostPath`, `hostIPC`, `hostPID`) cassent l'isolation. Les **huge pages** (`hugepages-2Mi`) consomment un pool réservé du nœud. Vérifiez le driver `systemd` (`kubelet --cgroup-driver`, `stat -fc %T /sys/fs/cgroup`). Un conteneur privilégié peut modifier les cgroups de l'hôte : exigez non-root, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`, seccomp/AppArmor/SELinux et `cgroupns` privé.

**Piège** : se fier à `kubectl top nodes` (échantillonné et incomplet) ou à la somme des `limits` pour conclure que le nœud est surchargé, alors que ce sont les requests, les réservations ou la mémoire noyau qui manquent. **Piège** : augmenter une limite de pod sans vérifier la capacité restante du nœud ; vous déplacez le problème vers l'éviction des voisins. **Piège** : croire que les cgroups protègent du noyau partagé ou des canaux auxiliaires (KSM, cache, THP).

## 5. L'application

**Objectifs du chapitre**

- Comprendre comment Docker/containerd et Kubernetes traduisent les demandes de mémoire en cgroups, limites et protections.
- Maîtriser requests/limits, QoS (Guaranteed/Burstable/BestEffort), working set, éviction kubelet, `OOMKilled` et redémarrages.
- Comprendre les pièges spécifiques : page cache compté, `/dev/shm`, `emptyDir` mémoire, sidecars, pods `Guaranteed`, limites du nœud.
- Diagnostiquer un `OOMKilled` ou une éviction et dimensionner des workloads avec méthode.
- Réaliser un audit de dimensionnement et un exercice de saturation.

**Mise en pratique guidée**

- **7.4 TP associé / exercice de dimensionnement** — Comprendre comment Docker/containerd et Kubernetes traduisent les demandes de mémoire en cgroups, limites et protections.
  - Étapes : Manifeste prêt à copier

## 6. La vérification

1. Pourquoi un pod peut-il être tué par OOM alors que son conteneur n'a pas atteint sa limite ?
2. Quelles métriques regarder pour un `OOMKilled` et pourquoi `container_memory_usage_bytes` seul peut-il tromper ?
3. Pourquoi `/dev/shm` ou un `emptyDir` mémoire peuvent-ils provoquer un `OOMKilled` ?
4. Pourquoi les DaemonSets et la mémoire noyau compliquent-ils le dimensionnement d'un nœud ?
5. Pourquoi les requests ne protègent-elles pas toujours contre l'éviction ou l'OOM ?

<details>
<summary>Réponses</summary>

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

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre comment Docker/containerd et Kubernetes traduisent les demandes de mémoire en cgroups, limites et protections.
> - Maîtriser requests/limits, QoS (Guaranteed/Burstable/BestEffort), working set, éviction kubelet, `OOMKilled` et redémarrages.
> - Comprendre les pièges spécifiques : page cache compté, `/dev/shm`, `emptyDir` mémoire, sidecars, pods `Guaranteed`, limites du nœud.
> - Diagnostiquer un `OOMKilled` ou une éviction et dimensionner des workloads avec méthode.
> - Réaliser un audit de dimensionnement et un exercice de saturation.

**Durée** : 4 h · **Prérequis** : Modules 1-6.

## 7.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module relie Kubernetes aux mécanismes cgroups du module 4 et à l'OOM du module 5. Il suppose connus les compteurs `memory.current`, `memory.max`, `memory.high`, `memory.events`, `memory.stat`, `memory.pressure`, le page cache et les notions de reclaim/OOM. Voici les termes Kubernetes et runtime à maîtriser avant de continuer :

- **Nœud** : machine (ou VM) qui exécute des pods, avec une capacité mémoire physique/`allocatable` et des réservations système (module 5 et 4). Plusieurs pods partagent le noyau et la mémoire du nœud.
- **Pod** : unité de déploiement partageant un réseau, un IPC et éventuellement des volumes ; il contient un ou plusieurs conteneurs et possède un cgroup de pod agrégé (avec `PodLevelResources` selon version) et un cgroup par conteneur.
- **Conteneur** : processus (et ses enfants) isolé par namespaces et limité par cgroups ; dans Kubernetes, chaque conteneur a son cgroup et son propre `memory.max` si une limite est définie.
- **Requests** : mémoire demandée au scheduler pour placer le pod ; sert aussi de base à la QoS et, selon la configuration (`MemoryQoS`), à `memory.min`/`low`. Ce n'est pas un plafond.
- **Limits** : plafond d'usage mémoire traduit en `memory.max` (ou `memory.high` avec `MemoryQoS`), appliqué par le cgroup ; si l'usage insiste, OOM de cgroup.
- **QoS (`qosClass`)** : classe `Guaranteed` (requests = limits pour mémoire et CPU sur tous les conteneurs), `Burstable` (au moins une request ou limite, non Guaranteed) ou `BestEffort` (aucune request/limite). Elle influence l'éviction et la protection.
- **Working set** : usage mémoire moins le cache de fichiers inactif (`inactive_file`) ; c'est la métrique utilisée par `kubectl top` et le dimensionnement, à ne pas confondre avec `container_memory_usage_bytes` qui inclut tout le cache.
- **`OOMKilled`** : motif de terminaison (`Reason`) quand un processus est tué par l'OOM killer (souvent code 137 = SIGKILL) ; peut venir du cgroup conteneur, du pod, du parent ou du nœud.
- **`Evicted`** : décision du kubelet de supprimer un pod sous pression du nœud (`MemoryPressure`), distincte d'un OOM de cgroup. Le pod passe en `Failed`/`Evicted` avec un événement kubelet.
- **`Pending`** : le pod n'a pas encore été planifié (`FailedScheduling`) ou n'a pas démarré ; une mémoire insuffisante au scheduler produit `Pending`, pas `OOMKilled`.
- **`MemoryPressure`** : condition du nœud signalant une mémoire disponible sous les seuils d'éviction ; elle déclenche l'éviction des pods, généralement BestEffort puis Burstable.
- **`emptyDir` Memory / `/dev/shm`** : volumes tmpfs dont les pages sont comptées dans la mémoire du cgroup (shmem) et donc dans `memory.max` et le working set.
- **Kubelet / CRI / runtime** : le kubelet surveille les pods et le nœud, transmet la spécification au runtime via le CRI (containerd/CRI-O), qui crée les cgroups et applique les limites ; le driver `systemd` est recommandé.
- **Eviction (`evictionHard`, `evictionSoft`)** : seuils du kubelet sur la mémoire disponible du nœud (par exemple `memory.available<100Mi`) qui déclenchent l'éviction ; à distinguer de l'OOM killer du noyau.

Un conteneur n'est pas une petite VM : c'est un processus Linux isolé par des **namespaces** (ce qu'il voit) et limité par des **cgroups** (ce qu'il peut consommer). Tous les conteneurs d'un nœud partagent le même noyau, donc une fuite mémoire, un OOM ou une faille noyau ne restent pas forcément confinés. Kubernetes ajoute une couche de politique : `requests` sert au dimensionnement et à la QoS, `limits` est traduit en limite de cgroup, et la **QoS** (Guaranteed, Burstable, BestEffort) influence les décisions d'éviction en cas de pression sur le nœud.

Il faut distinguer plusieurs fins de vie. Un conteneur peut être tué par l'**OOM killer du cgroup** parce qu'il dépasse sa limite mémoire (`OOMKilled`), ou être **évincé** par le kubelet parce que le nœud manque de mémoire (`Evicted`). Un pod peut aussi être en `Pending` parce que le scheduler ne trouve pas de nœud avec assez de ressources *request*. Le page cache, les volumes `emptyDir` en mémoire (`medium: Memory`) et les buffers du runtime compliquent la lecture de `kubectl top`, qui ne montre qu'une partie de la comptabilité.

Enfin, les limites ne sont pas une allocation garantie : un `limit` élevé autorise le pic, mais ne protège pas du voisin bruyant si le nœud est surchargé. Le module propose de raisonner en **classe de charge** (latence critique, batch, cache), en marge de sécurité et en métriques de pression (PSI, `memory.events`, `oom_kill`), plutôt qu'à partir d'un seul chiffre de RSS. Il montre aussi comment auditer les réglages du runtime et du kubelet qui déterminent la réalité des limites.

**Qui décide quoi : le modèle mental en une image.** Un pod est un **immeuble** dans un quartier (le nœud). Le **scheduler** est le bureau de logement : il accepte un locataire si la somme des **requests** tient dans la capacité restante, sans vérifier les limites (un locataire peut demander 64 Mio et avoir le droit d'utiliser jusqu'à 256 Mio). Le **kubelet** est le gestionnaire de l'immeuble : il crée les compteurs (cgroups), applique les limites et surveille la pression du quartier pour **expulser** (éviction) des locataires. Le **runtime** (containerd/CRI-O) est le déménageur qui place réellement les processus dans les cgroups. Le **noyau** est le règlement intérieur : il facture chaque page au cgroup, déclenche le reclaim puis l'**OOM** si un appartement dépasse sa limite. Enfin, le **scheduler** peut refuser un pod (`Pending`) alors que le nœud a de la RAM libre, parce que les requests des autres pods réservent déjà cette RAM.

| Décideur | Décision | Signal observable | Ce qu'il ne fait pas |
|---|---|---|---|
| Scheduler | Place le pod sur un nœud selon requests/capacité | `Pending`, `FailedScheduling` | Ne regarde pas les pics réels ni les limites |
| Kubelet / CRI | Crée les cgroups et écrit `memory.max` (et `memory.min`/`low`/`high` selon config) | Fichiers cgroup, statut du pod | Ne remplace pas l'OOM killer du noyau |
| Kubelet (éviction) | Expulse un pod si le nœud manque de `memory.available` | `Evicted`, `MemoryPressure`, événements | N'est pas un OOM de cgroup |
| Noyau (memcg OOM) | Tue un processus (ou tout le cgroup avec `oom.group`) au-delà de `memory.max` | `OOMKilled`, `memory.events`, `dmesg` | Ne connaît pas les requests ni la QoS |
| Noyau (OOM global) | Tue une victime sur le nœud sans mémoire récupérable | `CONSTRAINT_NODE`, `oom_score_adj` | Ne tient pas compte des pods comme unités |

## 7.1 De la requête Kubernetes au cgroup

Dans Kubernetes, chaque pod est un ensemble de conteneurs partageant un cgroup de pod (et un namespace réseau, IPC, etc.). Le kubelet, via le CRI (containerd/CRI-O), crée :

- un **cgroup de pod** (souvent `/kubepods.slice/kubepods-<qos>.slice/kubepods-<qos>-<poduid>.slice`) qui contient les cgroups des conteneurs ;
- un **cgroup par conteneur**, avec les limites mémoire.

**Pas à pas : d'un manifeste à la mort d'un conteneur.** Prenons un pod Burstable avec un conteneur demandant `requests.memory: 512Mi` et `limits.memory: 1Gi` :

1. **Admission et valeurs par défaut.** L'API server/les webhooks appliquent les valeurs par défaut. Si vous n'avez déclaré qu'une limite, Kubernetes recopie souvent la limite dans la request ; si vous n'avez déclaré ni l'une ni l'autre, le conteneur est BestEffort. Ici, 512 Mi < 1 Gi : la QoS est **Burstable**. Le scheduler ne regarde que la request (512 Mi), pas la limite.
2. **Planification.** Le scheduler cherche un nœud dont l'`allocatable` restant (après réservations et requests des autres pods) couvre 512 Mi ; s'il n'en trouve pas, le pod reste `Pending` (`FailedScheduling`). S'il en trouve un, il y place le pod même si la somme des limites des pods du nœud dépasse la RAM : les limites sont des plafonds, pas des réservations.
3. **Création des cgroups.** Le kubelet transmet la spécification au CRI ; containerd/CRI-O crée les cgroups (souvent sous `/kubepods.slice/...`) et écrit `memory.max = 1 Gi` sur le cgroup du conteneur. Le cgroup du pod sert à la comptabilité et, selon la version/configuration, à une limite de pod (`PodLevelResources`). Selon `MemoryQoS`, le kubelet peut aussi écrire `memory.min`/`memory.low` (à partir de la request) et `memory.high`.
4. **Exécution et comptabilité.** Les pages du processus sont facturées au cgroup du conteneur, puis remontent au cgroup du pod et à ses ancêtres. Le page cache des fichiers lus est inclus (récupérable), `/dev/shm` et `emptyDir: {medium: Memory}` sont du shmem (compté, swappable seulement si le swap est autorisé), et la mémoire noyau attribuée (slab, sockets, tables) compte aussi. Le **working set** affiché par `kubectl top` retire le cache inactif : il peut donc être bien plus bas que `memory.current`.
5. **Dépassement de la limite.** Si le conteneur touche assez d'anonyme pour dépasser 1 Gi, le contrôleur mémoire tente d'abord de récupérer du cache dans le cgroup. Si l'anonyme non swappable ne peut pas être récupéré, l'OOM de cgroup tue un processus (ou tout le cgroup si `memory.oom.group=1`). Le conteneur se termine avec le motif `OOMKilled` et le code 137 ; le kubelet le redémarre selon `restartPolicy` (avec backoff) ou le laisse en échec.
6. **Autres fins de vie.** Si le nœud manque de mémoire avant que le conteneur n'atteigne 1 Gi, le kubelet peut **évincer** le pod (`Evicted`, `MemoryPressure`) ou le noyau déclencher un OOM global (`CONSTRAINT_NODE`). Un `SIGKILL` d'une sonde, d'un `kubectl delete` ou d'une préemption peut aussi donner 137 sans OOM : vérifiez toujours la raison et le niveau avant de conclure (voir 7.1.1).

**Exemple chiffré : pourquoi 512 Mi de request et 1 Gi de limite ne protègent pas du nœud.** Supposons un nœud avec 2 Gi d'`allocatable` et 4 pods identiques (request 512 Mi, limite 1 Gi). Les requests totalisent exactement 2 Gi : le scheduler accepte les 4 pods et le nœud est « plein » au sens des requests. Si les 4 pods montent en même temps à 800 Mi (sous leur limite), la consommation réelle atteint 3,2 Gi > 2 Gi : le nœud entre en pression, le kubelet évince des pods ou le noyau déclenche un OOM global, alors qu'aucun conteneur n'a atteint sa limite de 1 Gi. Inversement, un seul pod pourrait monter à 1 Gi sans OOM de cgroup, mais il laisserait les trois autres à 333 Mi en moyenne... ou provoquerait l'éviction des autres s'il est seul à consommer. C'est la différence entre **planification sur requests** et **protection réelle sur limites**.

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

**Exemple guidé : diagnostiquer un `OOMKilled` pas à pas.** Un pod redémarre en boucle ; `kubectl describe pod` indique `Last State: Terminated`, `Reason: OOMKilled`, `Exit Code: 137`, et la limite du conteneur est `512Mi`. Voici la lecture ordonnée :

1. **Confirmer la source.** `kubectl describe pod` et les événements donnent `OOMKilled` ; `journalctl -k` ou `dmesg` sur le nœud montre une ligne `CONSTRAINT_MEMCG` avec `oom_memcg=.../pod...` et `task_memcg=.../conteneur`, `Memory cgroup out of memory: Killed process ... anon-rss:500000kB, file-rss:20480kB, shmem-rss:8192kB, pgtables:4096kB`. La présence de `CONSTRAINT_MEMCG` et d'un `oom_kill` dans le cgroup confirme l'OOM de cgroup, pas une éviction ni une sonde.
2. **Lire la composition.** Ici `anon-rss ≈ 488 Mio` sur une limite de 512 Mio, `file-rss ≈ 20 Mio`, `shmem-rss ≈ 8 Mio`, tables ≈ 4 Mio. L'anonyme domine et approche la limite : ce n'est pas un pic de page cache récupérable, c'est une mémoire vivante qui ne peut pas être évincée sans swap. `working set ≈ 500 Mio` sur 512 (≈ 98 %) : le moindre pic tue.
3. **Vérifier le niveau et l'historique.** `task_memcg` est le conteneur, `oom_memcg` peut être le pod ou un parent. Regardez `kubectl get pod -o yaml` pour `requests`/`limits`, `qosClass`, le `restartCount` et les `lastState` précédents. Si `requests.memory` vaut 128 Mi et `limits.memory` 512 Mi, le pod est Burstable ; si un parent pod a une limite agrégée plus basse, l'OOM peut venir de lui. Si `restartCount` augmente depuis des jours avec la même pente, penchez pour une fuite ou un working set sous-dimensionné plutôt qu'un pic ponctuel.
4. **Relier à la charge et aux volumes.** Corrélez l'heure de l'OOM avec un déploiement, un batch, une requête lourde, un sidecar (logs, proxy) ou un volume `emptyDir`/`/dev/shm`. Un `shmem-rss` élevé pointe vers tmpfs ; un `file-rss` élevé avec `file_dirty` pointe vers des écritures ou un stockage lent ; un `anon-rss` qui monte linéairement pointe vers une fuite ou un cache applicatif non borné.
5. **Choisir la correction.** Si le working set de régime est 450 Mio et le pic 500 Mio, une limite de 512 Mi est trop proche : passez à une limite avec marge (par exemple 700 Mi), vérifiez la capacité du nœud et des requests, corrigez le pic ou la fuite, et testez avec un pod de charge. Si le pic est réel et non fuitif, ajustez aussi la request et la QoS pour que le scheduler réserve la bonne capacité. Ne vous contentez pas d'augmenter la limite : sans corriger la cause (fuite, volume mémoire, sidecar), le pod continuera à monter.
6. **Conserver les preuves.** Avant de supprimer le pod : `kubectl describe`, `kubectl logs` (ou `--previous` si le conteneur a redémarré), `kubectl get pod -o yaml`, événements, ligne `dmesg`, et si possible une capture des courbes `working_set`, `usage`, `cache`, `rss` et de la fenêtre d'événement. Après recréation, l'UID et les compteurs cgroup repartent à zéro : sans preuve, l'incident devient impossible à reconstituer.

**Erreur fréquente** : voir `OOMKilled` et augmenter immédiatement la limite de 512 Mi à 2 Gi sans regarder la courbe. Si la cause est une fuite, vous ne gagnez que quelques heures ; si la cause est un working set mal mesuré (par exemple cache inclus), vous gaspillez la capacité du nœud et déplacez le problème vers l'éviction. **Lien avec le diagnostic réel** : un `OOMKilled` avec `anon-rss` proche de la limite et une pente régulière n'a pas la même correction qu'un `OOMKilled` avec `file-rss` élevé et des `file_dirty` qui stagnent (stockage/writeback) ou qu'une éviction avec `MemoryPressure` sur le nœud (reservations et capacité).

**Exemple de dimensionnement** : un service présente 300 Mio de working set anonyme en régime, un pic à 450, 40 de shmem, 200 de cache utile, 30 de noyau attribué et un sidecar (request 50, limite 80), avec 20 % de marge. Pic principal : 450 + 40 + 200 + 30 = 720 Mio ; limite : 720 × 1,20 = 864, arrondie à 900. Request : 300 + 40 + 200 + 30 = 570, soit 600 (inclure le cache utile ; l'exclure est un choix de performance). Le pod demande 650 Mio et plafonne à 980. Placez `memory.high` au-dessus du pic soutenu et sous `max` (ici 800-850 Mio). Sur 8 Gio (allocatable ≈ 7 168 Mio), dix pods demandent 6 500 Mio de requests (91 %, sans DaemonSets) et 9 800 Mio de limites (137 %) ; un pic simultané à 800 Mio dépasse l'allocatable et déclenche reclaim/éviction.

**Preuves à conserver** : avant de redémarrer le pod, notez `restartCount`, `lastState.terminated`, les événements, `memory.events` et les métriques de la fenêtre précédente. Un `kubectl logs` (ou `--previous` si le conteneur a redémarré) vide ne prouve rien : `SIGKILL` ne vide pas les buffers. Un pod recréé a un nouvel UID et des compteurs à zéro ; corrélez avec `dmesg`.

## 7.3 Isolation multi-tenant et pièges

- **Nœuds partagés** : la somme des limites des pods peut dépasser la capacité du nœud (overcommit) ; c'est normal (requests pour la planification, limites pour le plafond), mais en cas de saturation les pods peuvent être évincés/OOM. Dimensionnez la capacité et les réservations système, surveillez l'usage réel et le PSI du nœud.
- **Sidecars et daemonsets** : les DaemonSets (CNI, logs, monitoring) consomment sur chaque nœud, souvent hors budget des pods applicatifs ; comptez-les dans la capacité et donnez-leur des limites.
- **Mémoire noyau et comptabilité** : une partie de la mémoire noyau (slab, sockets, conntrack, buffers réseau) n'est pas toujours attribuée aux pods ; le nœud peut manquer de mémoire sans qu'un pod n'atteigne sa limite. Surveillez la mémoire noyau et les réservations.
- **Shmem et IPC** : volumes `/dev/shm` partagés, `hostIPC`, `hostPID`, sockets Unix entre pods ; un pod qui lit `/dev/shm` d'un autre peut voir ses données ; isolez les namespaces et les volumes.
- **Huge pages** : les pods qui demandent des huge pages (`resources.limits.hugepages-2Mi`) consomment des pages réservées du nœud ; le pool doit être dimensionné et les pods planifiés sur les nœuds appropriés. Les fautes et la fragmentation peuvent différer de la VM.
- **`MemoryQoS`/cgroup v2** : selon la version de Kubernetes et les fonctionnalités activées, le kubelet peut configurer `memory.min`/`low` et `memory.high` pour les pods (par exemple `MemoryQoS` alpha/beta), et `memory.oom.group=1` pour les pods. Vérifiez la version, les feature gates et la configuration de votre cluster ; ne supposez pas que les requests protègent automatiquement.
- **Runtime et cgroup driver** : `systemd` est le driver recommandé ; un driver `cgroupfs` avec cgroups v2 peut fonctionner mais complique la délégation et la coexistence avec systemd. Vérifiez `kubelet --cgroup-driver` et `stat -fc %T /sys/fs/cgroup`.
- **Rootless/root** : un conteneur privilégié ou avec des capabilities peut modifier les cgroups de l'hôte, monter des systèmes de fichiers, lire la mémoire d'autres processus ; limitez les privilèges, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `seccomp`, `AppArmor`/SELinux, `capabilities.drop: ["ALL"]`. La sécurité mémoire n'est pas qu'une question de limites.

**Diagnostic d'un nœud en pression, pas à pas.** Quand plusieurs pods sont tués ou évincés en même temps, ne commencez pas par le pod : commencez par le nœud.

1. **Conditions et réservations.** `kubectl describe node` : lisez les conditions (`MemoryPressure`), les `Allocated resources` (requests et limits), `Capacity`/`Allocatable` et les réservations `kube-reserved`/`system-reserved`. Vérifiez que les `evictionHard`/`evictionSoft` sont adaptés et que `--enforce-node-allocatable` inclut bien les réservations attendues.
2. **Somme des requests et des limites.** Comparez les requests à l'`allocatable` : si elles sont proches de 100 %, le nœud est planifié plein et le moindre pic imprévu (pods au-delà de leur request) crée de la pression. Comparez les limites à l'`allocatable` : si elles dépassent largement, l'overcommit est assumé et les pics simultanés sont le risque principal.
3. **Usage réel par pod.** Additionnez les working sets réels (hors cache inactif) et les `container_memory_usage_bytes` par conteneur, en incluant les DaemonSets, les sidecars et les conteneurs d'infrastructure. Un pod peut être sous sa request mais l'ensemble des pods au-dessus de leurs requests peut suffire à saturer le nœud.
4. **Mémoire non attribuée.** Regardez la mémoire noyau (slab, sockets, conntrack, buffers), les volumes tmpfs et les processus hors Kubernetes. Une partie de la mémoire noyau n'est pas toujours imputée aux pods : le nœud peut manquer de mémoire sans qu'aucun pod n'atteigne sa limite.
5. **Qui a été tué et comment.** Distinguez les événements `Evicted` (kubelet) des `OOMKilled` (noyau/memcg) et des OOM globaux (`CONSTRAINT_NODE` dans `dmesg`). Regardez les priorités (`priorityClassName`), la QoS et l'ordre temporel : le kubelet évince généralement BestEffort, puis Burstable au-delà de leurs requests, et protège les Guaranteed.
6. **Corriger à la bonne échelle.** Ajustez les requests (pour que le scheduler réserve la vraie capacité), les limites (pour plafonner les pics), les réservations/eviction (pour préserver le nœud), la répartition des charges (anti-affinité, DaemonSets limités) et les volumes mémoire. Ajoutez une marge N+1 et testez une saturation contrôlée avant la production.

**Exemple chiffré.** Un nœud de 8 Gio d'`allocatable` héberge des pods dont les requests totalisent 7,2 Gio (90 %) et dont les working sets réels totalisent 8,4 Gio (105 %) parce que plusieurs Burstable dépassent leurs requests. Un batch lance 2 Gio de lecture en cache et un pod memory-hungry monte à 1 Gio : `memory.available` passe sous `evictionHard`, le kubelet passe le nœud en `MemoryPressure` et évince des pods BestEffort/Burstable ; si la pression continue, le noyau peut déclencher un OOM global. Aucun conteneur n'a forcément dépassé son `memory.max` : le problème est la somme des working sets par rapport à la capacité, pas un seul pod. **Erreur fréquente** : se fier uniquement à `kubectl top nodes` (échantillonné et incomplet) ou à la somme des `limits` pour conclure que le nœud est surchargé alors que ce sont les requests/réservations ou la mémoire noyau qui manquent. **Lien avec le diagnostic réel** : corrélez `MemoryPressure`, `Evicted`, `OOMKilled`, `dmesg`, les requests et les working sets réels ; une éviction sans `OOMKilled` n'est pas un OOM de cgroup.

### 7.3.1 Capacité du nœud, sidecars et limites de l'isolation

La capacité planifiable d'un nœud vaut approximativement `allocatable ≈ capacity - system-reserved - kube-reserved - evictionHard`. Sur 16 Gio (16 384 Mio) avec 1 024 de `system-reserved`, 1 024 de `kube-reserved` et 200 de `evictionHard`, allocatable ≈ 14 136 Mio. Après 1 200 Mio de DaemonSets et 15 % de marge, il reste environ 10 996 Mio de requests applicatives. Avec des pods à 650/980 Mio, on en place 16 par les requests (10 400 Mio), mais leurs limites totalisent 15 680 Mio et un pic corrélé (16 × 800 + 1 200 = 14 000 Mio) frôle l'allocatable : `MemoryPressure` et évictions. Vérifiez l'application des réservations (`--enforce-node-allocatable`) et prévoyez N+1, drain et `maxSurge`.

Un sidecar a son cgroup et sa limite propres ; un init container peut réserver plus que le régime normal au démarrage, et les pages qu'il écrit dans un volume mémoire persistent après sa mort. Un sidecar `BestEffort` est évincé en premier ; overhead de runtime et conteneurs de debug s'ajoutent aussi. Enfin, les cgroups ne protègent ni du noyau partagé, ni des canaux auxiliaires (KSM, THP, cache), ni d'un conteneur privilégié, de `hostPID`/`hostIPC`, d'un `hostPath` vers `/dev/shm` ou `/proc`, ni d'un `/sys/fs/cgroup` accessible en écriture : exigez non-root, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`, seccomp/LSM et `cgroupns` privé, et vérifiez-le dans les manifestes et le cluster.

## 7.4 TP associé / exercice de dimensionnement

Le TP 6 (Module 8) propose un audit mémoire et un dimensionnement multi-tenant complet. Pour ce module, réalisez l'exercice suivant sur un cluster de test ou un nœud local (kind/minikube) :

**But de chaque étape :**

- **Étape 1** : reproduire un `OOMKilled` de cgroup et apprendre à lire la chaîne complète (manifeste → QoS → cgroup → OOM → `restartPolicy`). Vous devez expliquer pourquoi le pod est Burstable et pourquoi le processus meurt vers 256 Mio et non à 512 Mio.
- **Étape 2** : montrer que `/dev/shm` ou `emptyDir: {medium: Memory}` est de la mémoire comptée dans le cgroup ; comparer `df`, `memory.current` et le working set, et distinguer `ENOSPC` (volume plein) d'un `OOMKilled` (cgroup plein).
- **Étape 3** : comparer `Guaranteed` et `Burstable` sous pression du nœud : ce n'est pas la limite qui change, c'est la protection et l'ordre d'éviction. Vous devez savoir dire pourquoi `requests = limits` ne garantit pas l'absence d'OOM de nœud si la capacité totale est insuffisante.
- **Étape 4** : transformer les mesures en dimensionnement (requests, limits, marge, sidecar, volumes) et justifier chaque valeur par un working set, un pic et un test, pas par une intuition.

1. Déployez un pod avec un conteneur qui alloue progressivement de la mémoire anonyme, une limite de 256 Mo, et un sidecar léger. Provoquez un dépassement et observez `OOMKilled`, les événements, les métriques et les logs du nœud.
2. Ajoutez un volume `emptyDir` `medium: Memory` et écrivez-y 100 Mo ; observez la mémoire du pod et la limite.
3. Passez le pod en `Guaranteed` (requests = limits) et comparez le comportement à la pression du nœud (avec précaution).
4. Rédigez un dimensionnement (requests, limits, sidecar, `/dev/shm`, marge) pour un service décrit : 250 Mo de working set anon en régime, pics à 400 Mo, 150 Mo de page cache utile, sidecar 60 Mo, un traitement batch qui lit un CSV de 2 Go en streaming.

**Grille de résultats à consigner.** Notez les valeurs et l'explication attendue pour chaque scénario :

| Observation | Pod Burstable (`64Mi`/`256Mi`) | Pod Guaranteed (`256Mi`/`256Mi`) | Volume `emptyDir` Memory (`64Mi`) | Ce qu'il faut savoir expliquer |
|---|---|---|---|---|
| `status.qosClass` | `Burstable` | `Guaranteed` (`requests.cpu` et `limits.cpu` égaux aussi) | dépend du pod hôte | `Guaranteed` exige l'égalité mémoire **et** CPU pour tous les conteneurs |
| Raison de fin (`lastState.terminated.reason`) | `OOMKilled` | `OOMKilled` si dépassement de 256 Mio | pas d'OOM si volume borné à 64 Mio, pod vivant | Un volume plein peut donner `ENOSPC` sans tuer le processus |
| Code de sortie | `137` | `137` (ou autre si sonde/delete) | 0 ou processus vivant | `137` seul ne prouve pas l'OOM : corréler avec `reason` |
| `restartCount` | augmente (si `restartPolicy: Always`/`OnFailure`) ; 0 avec `Never` | idem | 0 tant que le pod ne meurt pas | `restartPolicy: Never` fige l'état pour l'observation |
| `kubectl describe pod` / événements | `OOMKilled`, éventuel `BackOff` | `OOMKilled`, pas d'`Evicted` si le nœud va bien | événements de volume ou d'écriture | Les événements donnent la chronologie et la raison |
| `dmesg` sur le nœud | `CONSTRAINT_MEMCG`, `oom_memcg` = pod/conteneur | idem, mais la protection `min` peut changer le comportement | pas de ligne OOM si `ENOSPC` | `oom_memcg` et `task_memcg` peuvent différer |
| Mémoire du pod (`kubectl top`, cAdvisor) | working set ≈ 250 Mio au pic, usage ≈ limite | working set ≈ 250 Mio, `min` ≈ request | `memory.current` monte avec les écritures tmpfs | `working_set` exclut le cache inactif, pas le shmem |
| Occupation du volume | n/a | n/a | `df` ≈ 64 Mio pleins ; `ENOSPC` au-delà | `sizeLimit` borne le tmpfs, `memory.max` borne le cgroup |
| Capacité du nœud | somme des requests ≤ allocatable ; somme des limites peut la dépasser | protection à l'éviction, pas une garantie absolue | le shmem grignote la capacité du nœud | Dimensionner avec les working sets et les réservations, pas les seuls `limits` |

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
kubectl logs mem-oom-demo
kubectl delete pod mem-oom-demo
```

La sortie attendue contient `OOMKilled`, un code de sortie `137` et une QoS `Burstable` (request `64Mi` différente de la limite `256Mi`). Pour observer un pod `Guaranteed`, remplacez `requests.memory` par `"256Mi"` et ajoutez `requests.cpu` et `limits.cpu` à la même valeur (par exemple `100m`), puis recréez-le : la QoS n'est `Guaranteed` que si les requêtes et limites CPU et mémoire sont définies et égales pour tous les conteneurs.

**Lecture pas à pas du manifeste et des commandes.** Chaque ligne du manifeste sert une démonstration précise :

1. `apiVersion: v1`, `kind: Pod`, `metadata.name: mem-oom-demo` : un pod nu, sans contrôleur (Deployment/ReplicaSet). `restartPolicy: Never` est essentiel : avec `Always`, le kubelet redémarrerait le conteneur en boucle et vous ne verriez pas facilement l'état `OOMKilled` stabilisé. Avec `Never`, le conteneur reste terminé et `lastState.terminated.reason` est lisible.
2. `image: python:3.12-alpine` et `command: [python, -c, ...]` : l'image fournit Python ; `command` remplace l'entrypoint/CMD de l'image. Le script s'exécute comme processus principal du conteneur (PID 1 dans le namespace PID du conteneur).
3. Le script : `blocks = []` garde une référence à chaque bloc pour empêcher le ramasse-miettes de les libérer ; la boucle `for i in range(64)` crée `bytearray(8 * 1024 * 1024)`, soit 8 Mio **initialisés et touchés** (pas seulement réservés virtuellement) ; `blocks.append(...)` les conserve ; `print(..., flush=True)` rend la progression visible dans les logs, et `time.sleep(0.05)` ralentit la croissance (environ 160 Mio/s) pour laisser le temps d'observer les métriques. Au total, le script veut 64 × 8 = 512 Mio, soit le double de la limite de 256 Mio : l'OOM doit survenir vers le 32e bloc, avant la fin de la boucle.
4. `resources.requests.memory: "64Mi"` et `resources.limits.memory: "256Mi"` : la request sert au scheduler et à la QoS ; la limite est écrite dans `memory.max` du cgroup du conteneur. Avec 64 Mi de request et 256 Mi de limite, la QoS est `Burstable` (et non `Guaranteed`, qui exigerait requests = limits pour la mémoire **et** le CPU sur tous les conteneurs). Notez que `Mi` est binaire (1 Mi = 1 048 576 octets) : 256 Mi valent 268 435 456 octets.
5. `kubectl apply -f mem-oom-demo.yaml` crée le pod ; `kubectl get pod mem-oom-demo -w` suit ses phases (`Pending` → `Running` → `CrashLoopBackOff` ou `Error`/terminé selon le redémarrage). `Pending` signalerait un problème de planification (requests/capacité, image), pas un OOM.
6. `kubectl describe pod mem-oom-demo` affiche `State`/`Last State`, `Reason: OOMKilled`, `Exit Code: 137`, les événements (`Created`, `Started`, `BackOff` éventuel) et la limite. La commande `jsonpath` sur `lastState.terminated.reason` extrait la raison ; si le conteneur n'a pas encore terminé ou si `restartPolicy: Always` l'a déjà redémarré, vérifiez aussi `state.terminated` et l'historique. `kubectl logs mem-oom-demo` montre les dernières lignes avant la mort (utile car `flush=True` a vidé le tampon) : vous devez voir la progression s'arrêter autour de 32 × 8 Mio. Avec `restartPolicy: Never`, le conteneur ne redémarre pas : n'utilisez pas `--previous`, qui chercherait une instance précédente inexistante.
7. `kubectl get pod ... qosClass` doit afficher `Burstable`. `kubectl delete pod mem-oom-demo` nettoie le pod et son cgroup ; avant de supprimer, notez `restartCount`, `lastState`, les événements et, si possible, la ligne OOM de `dmesg` sur le nœud (`CONSTRAINT_MEMCG`, `oom_memcg`, `task_memcg`, `anon-rss`).
8. Pour observer un `Guaranteed` à la place, remplacez `requests.memory` par `256Mi` et ajoutez `requests.cpu: "100m"` et `limits.cpu: "100m"` (même valeur). Sans la partie CPU, le pod resterait `Burstable` malgré l'égalité mémoire. Pour obtenir un `BestEffort`, retirez complètement le bloc `resources`.
9. Pour le volume mémoire : le snippet `volumeMounts`/`volumes` doit être fusionné au bon niveau (`volumeMounts` sous le conteneur, `volumes` sous `spec`). Le volume `emptyDir` avec `medium: Memory` est un tmpfs ; `sizeLimit: 64Mi` borne le système de fichiers, tandis que les pages écrites sont aussi comptées dans `memory.max` du conteneur/pod. `dd if=/dev/zero of=/data/fill bs=1M count=200` doit échouer vers 64 Mio avec `No space left on device` (`ENOSPC`) sans nécessairement déclencher d'OOM ; si le conteneur a déjà consommé l'essentiel de sa limite en anonyme, l'écriture peut déclencher un OOM avant le `ENOSPC`. Après coup, `df -h /data` et `cat /sys/fs/cgroup/.../memory.current` ne mesurent pas la même chose : le premier mesure le tmpfs, le second tout le cgroup.
10. Si vous voyez `Pending`, `Evicted` ou `137` sans `OOMKilled`, référez-vous au tableau 7.1.1 : le diagnostic change complètement (capacité du nœud, pression kubelet ou signal externe).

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
<!-- DETAIL:FIN -->
