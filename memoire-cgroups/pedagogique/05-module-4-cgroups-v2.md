# Module 4 — cgroups v2 : architecture, délégation et contrôleurs

> [← Module 3](04-module-3-allocateurs-fragmentation.md) · [Index](README.md) · [Module 5 →](06-module-5-limites-reclaim-oom.md)

## 📖 Leçon du jour

Un cgroup v2 n'est ni un namespace ni un conteneur : c'est un **groupe de processus** auquel le noyau applique des **contrôleurs** (mémoire, CPU, I/O, PIDs…) et dont il tient la comptabilité. Tu vas apprendre à lire la hiérarchie, vérifier quel contrôleur s'applique, créer et déléguer un cgroup proprement, et comprendre pourquoi une limite « ne fonctionne pas » neuf fois sur dix parce qu'on regarde le mauvais cgroup.

**Durée** : 4 h · **TP associé** : TP 4 (créer, déléguer et limiter un cgroup v2).

---

## 🏢 L'analogie du prof : l'entreprise et ses budgets

Imagine une **entreprise** (le système) :

- La **direction générale** (la racine `/`) détient le budget total et le répartit entre les **départements** (`system.slice`, `user.slice`).
- Chaque département peut fixer un **plafond** à ses **services** (`nginx.service`, `kubepods.slice`).
- Un service peut être découpé en **équipes** (cgroups enfants). Une équipe ne peut jamais dépenser plus que **le plus contraignant des plafonds** sur son chemin.
- Quand un département « distribue » un contrôleur (mémoire, CPU) à ses équipes, il **ne dépense pas lui-même** ce budget : il le répartit. C'est la règle **no internal processes** : si le chef de département gardait ses propres dépenses en plus de celles des équipes, on ne saurait pas à qui les imputer.
- La **délégation**, c'est donner au responsable d'un service une carte bancaire limitée à son sous-budget : il peut créer des sous-budgets et les gérer, sans toucher à ceux des autres.

---

## 4.1 Hiérarchie et contrôleurs

cgroup v2 organise les processus en une **arborescence unique** montée sur `/sys/fs/cgroup`. Chaque cgroup est un répertoire ; ses processus sont listés dans `cgroup.procs` (threads dans `cgroup.threads`), ses enfants dans les sous-répertoires.

### Contrôleurs : disponibles vs distribués

| Fichier | Ce qu'il contient | Exemple |
|---|---|---|
| `cgroup.controllers` | contrôleurs **disponibles** dans ce cgroup (hérités du parent) | `cpuset cpu io memory pids` |
| `cgroup.subtree_control` | contrôleurs que ce cgroup **active pour ses enfants** | `+cpu +memory +pids` |
| `cgroup.procs` | PID des processus de ce cgroup | `1`, `4242`… |
| `cgroup.threads` | TID des threads | |
| `cgroup.kill` | écrire `1` tue tout le cgroup et ses descendants | noyau 5.14+ |
| `cgroup.freeze` | geler/dégeler les tâches | |
| `cgroup.type` | `domain` ou `threaded` | |

⚠️ **Activer `memory` dans `subtree_control` d'un parent ne signifie pas que le parent a une limite mémoire** : cela signifie qu'il **expose** le contrôleur `memory` à ses enfants. Pour que `memory.max` existe dans un cgroup, il faut que `memory` soit disponible **et** distribué par le parent à chaque niveau.

```mermaid
flowchart TD
    R["/ (racine)<br/>controllers: cpuset cpu io memory pids"] --> SYS["/system.slice<br/>subtree_control: +cpu +memory +pids"]
    R --> USR["/user.slice"]
    SYS --> NGX["/system.slice/nginx.service<br/>cgroup.procs = PID nginx<br/>memory.max = 1G"]
    SYS --> KUBE["/system.slice/kubepods.slice<br/>subtree_control: +memory +pids"]
    KUBE --> BURST["/kubepods-burstable.slice"]
    BURST --> POD["/kubepods-burstable-podUID.slice"]
    POD --> C1["/cri-containerd-ID1.scope<br/>memory.max = 512M"]
    POD --> C2["/cri-containerd-ID2.scope<br/>memory.max = 256M"]
    style R fill:#e8f1fb,stroke:#1d4ed8
    style NGX fill:#e8f7f1,stroke:#047857
    style C1 fill:#fff7e8,stroke:#9a5b06
    style C2 fill:#fff7e8,stroke:#9a5b06
```

📐 **[Schéma : hiérarchie cgroups v2, distribution et fichiers mémoire](diagrams/cgroups-v2.svg)**

### Les cinq règles à connaître

1. **Un contrôleur doit être distribué par le parent** (`cgroup.subtree_control`) avant d'être disponible dans l'enfant.
2. **No internal processes** : un cgroup non racine qui distribue un contrôleur de domaine (`memory`, `cpu`, `io`, `pids`…) ne peut pas contenir de processus directs. Le noyau renvoie `EBUSY` à l'écriture dans `cgroup.procs`. Les processus doivent vivre dans une **feuille** (ou dans un enfant qui ne distribue rien).
3. **Le cgroup racine** contient les processus du système et les contrôleurs ; on n'y met généralement pas de limites directes.
4. **Mode threaded** : sous-arbre où les threads d'un même processus peuvent appartenir à des cgroups différents. Seuls les contrôleurs compatibles threads (`cpu`, `pids` typiquement) y sont autorisés. `memory` est un contrôleur de **domaine** : pas de threaded pour la mémoire.
5. **Délégation** : donner à un service non-root le droit de gérer son sous-arbre (créer des enfants, écrire leurs limites, y déplacer ses processus) sans accès au reste de la hiérarchie.

**Pourquoi la règle no internal processes existe** : si un parent distribuait la mémoire à ses enfants **et** gardait ses propres processus, la part de chacun serait ambiguë. Le parent n'a pas de « budget à lui » : il est un pur répartiteur. En pratique, systemd règle cela avec `DelegateSubgroup=` : le processus principal du service est placé dans un sous-cgroup `group`, et le service peut distribuer les contrôleurs aux enfants de `group` sans violer la règle.

### Sous le capot : kernfs, `css_set`

Les répertoires de `/sys/fs/cgroup` sont des nœuds **kernfs** générés par le noyau, pas des répertoires sur disque. Chaque cgroup est un `struct cgroup` ; chaque tâche est rattachée via un `css_set` qui contient un état par contrôleur actif. Déplacer un processus dans `cgroup.procs` modifie son `css_set`. Conséquence pour la mémoire : **les pages déjà chargées ne sont pas rétroactivement déplacées** vers le nouveau cgroup dans le cas général ; ce sont les allocations suivantes qui sont facturées au nouveau groupe. Pour le CPU ou l'I/O, les attributs sont mis à jour à la migration.

### Vérifier le terrain

```bash
stat -fc %T /sys/fs/cgroup        # attendu : cgroup2fs
mount | grep cgroup                # attendu : cgroup2 on /sys/fs/cgroup type cgroup2
cat /sys/fs/cgroup/cgroup.controllers
cat /sys/fs/cgroup/cgroup.subtree_control
cat /proc/self/cgroup              # 0::/chemin
systemd-cgls
systemd-cgtop
```

### `systemd` : le gestionnaire quotidien

Chaque unité systemd a son cgroup (`/sys/fs/cgroup/system.slice/<unité>` ou `user.slice`). Les directives `MemoryMax=`, `MemoryHigh=`, `MemoryLow=`, `MemoryMin=`, `MemorySwapMax=`, `Delegate=`, `KillMode=` configurent les limites.

```bash
# lancer un scope de test avec des limites
systemd-run --scope -p MemoryMax=256M -p MemoryHigh=200M -p MemorySwapMax=0 -- bash
# modifier un service (persistant)
sudo systemctl set-property nginx.service MemoryMax=1G MemoryHigh=800M
# retour arrière
sudo systemctl set-property nginx.service MemoryMax=infinity MemoryHigh=infinity
```

> ⚠️ **Piège** : `systemctl set-property` écrit une limite qui **persiste** dans `/etc/systemd/system.control`. Pour un test, préfère `systemd-run --scope`, ou note la valeur d'origine avant de modifier.

---

## 4.2 Le contrôleur mémoire : fichiers et sémantique

| Fichier | Rôle | Piège |
|---|---|---|
| `memory.current` | consommation actuelle facturée (anon, file, shmem, slab attribué…), **hors swap** | ce n'est pas la somme des RSS |
| `memory.peak` | pic depuis la création (remise à zéro par écriture si supportée) | cumulatif : à remettre à zéro après un test |
| `memory.max` | limite dure : à l'atteinte, reclaim puis OOM de cgroup | un pic peut dépasser brièvement avant reclaim |
| `memory.high` | seuil de throttling : au-delà, reclaim agressif et ralentissement des allocations | pas d'OOM direct ; peut dégrader la latence sans tuer |
| `memory.low` | protection **best-effort** contre le reclaim des parents/frères | cède si la pression est trop forte |
| `memory.min` | protection **dure** : le reclaim ne descend pas sous `min` | ne protège pas de son propre `memory.max` |
| `memory.swap.max` | plafond de swap du cgroup | `0` ne supprime pas le risque d'OOM, il le rapproche |
| `memory.swap.current` / `.peak` | usage/pic de swap | |
| `memory.events` | compteurs cumulatifs : `low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill` | agrège les descendants ; à lire en delta |
| `memory.events.local` | mêmes compteurs, **sans** les descendants | utile pour isoler un enfant |
| `memory.stat` | détail par poste (voir ci-dessous) | beaucoup de champs, lire ceux qui comptent |
| `memory.numa_stat` | répartition par nœud NUMA | utile en multi-socket |
| `memory.oom.group` | `1` = tuer tout le cgroup en cas d'OOM de cgroup | recommandé pour les conteneurs/pods |
| `memory.reclaim` | écrire un volume pour demander un reclaim proactif (noyau 6.1+) | best-effort ; pas dans une boucle chaude |
| `memory.pressure` | PSI du cgroup (`some`, `full`, `avg10/60/300`, `total`) | `avg` en %, `total` en µs cumulées |

### `memory.stat` : les champs qui comptent

| Champ | Signification | Lecture |
|---|---|---|
| `anon` | anonyme privée (tas, piles, anon mmap) | non récupérable sans swap |
| `file` | page cache fichier **incluant `shmem`** | récupérable si propre |
| `shmem` | tmpfs, `/dev/shm`, POSIX shm, `memfd` | **sous-ensemble de `file`** ; swappable si autorisé |
| `file_dirty` / `file_writeback` | pages de fichier sales / en cours d'écriture | peuvent bloquer le reclaim |
| `inactive_file` / `active_file` | files LRU fichier | `inactive_file` = cache froid, évincable |
| `inactive_anon` / `active_anon` | files LRU anonyme | `anon` swappable si swap |
| `unevictable` | pages non évincibles (`mlock`, hugetlb…) | plus il est haut, moins il reste de marge |
| `slab` (`slab_reclaimable`, `slab_unreclaimable`) | mémoire noyau attribuée | `slab_unreclaimable` = non récupérable |
| `sock` | sockets attribués | réseaux bavards |
| `pagetables` / `kernel_stack` | tables de pages / piles noyau | inclus dans `kernel` |
| `kernel` | mémoire noyau attribuée | inclus dans `memory.current` |
| `workingset_refault_file` / `_anon` | pages évincées puis rechargées | working set > mémoire disponible |
| `pgscan`, `pgsteal` | pages scannées / volées par le reclaim | activité de reclaim |
| `thp_fault_alloc`, `thp_fault_fallback` | THP réussies / repli | efficace ou fragmenté |
| `hugetlb` | pages hugetlb du cgroup | non récupérable |

**Formule mentale** : `memory.current ≈ anon + file + kernel` (où `file` inclut `shmem`, et `kernel` inclut `slab`, `sock`, `pagetables`, `kernel_stack`). `memory.current` **n'inclut pas le swap** (`memory.swap.current` est à part).

---

## 4.3 Délégation, runtimes et conteneurs

### Délégation

Pour qu'un service non-root puisse créer des cgroups enfants :

1. Le parent doit activer les contrôleurs à déléguer dans son `cgroup.subtree_control`.
2. Le répertoire du cgroup et les fichiers de contrôle (`cgroup.procs`, `cgroup.threads`, `cgroup.subtree_control`, `cgroup.controllers`, et les fichiers `memory.*` des enfants après création) doivent appartenir à l'utilisateur ou au groupe cible.
3. Avec systemd : `Delegate=yes` (ou `Delegate=memory pids` pour restreindre). Sur les versions récentes, `DelegateSubgroup=group` place le processus principal dans un sous-cgroup pour que l'unité puisse distribuer les contrôleurs sans violer *no internal processes*.

**Portée exacte** : un service délégué peut créer des enfants **sous son propre cgroup**, écrire leurs limites et y déplacer ses processus. Il **ne peut pas** élargir `cgroup.controllers` au-delà de ce que son parent a activé, ni remonter ses tâches, ni toucher aux cgroups frères. Un `chown` incomplet produit des `EACCES` trompeurs : vérifie toujours par un test d'écriture réel.

**Délégation manuelle (laboratoire)** :

```bash
# Préparer un cgroup racine de test et activer memory pour ses enfants
sudo mkdir -p /sys/fs/cgroup/demo
echo "+memory" | sudo tee /sys/fs/cgroup/cgroup.subtree_control >/dev/null
# Déléguer à l'utilisateur slim (adapter)
sudo chown -R slim:slim /sys/fs/cgroup/demo
# L'utilisateur crée un enfant et y écrit des limites
mkdir /sys/fs/cgroup/demo/app1
echo "+memory" > /sys/fs/cgroup/demo/cgroup.subtree_control
echo 256M > /sys/fs/cgroup/demo/app1/memory.max
echo 200M > /sys/fs/cgroup/demo/app1/memory.high
echo 0    > /sys/fs/cgroup/demo/app1/memory.swap.max
# Rollback : tuer les processus, vider, retirer le contrôleur
echo 1 | sudo tee /sys/fs/cgroup/demo/cgroup.kill
sudo rmdir /sys/fs/cgroup/demo/app1 /sys/fs/cgroup/demo
echo "-memory" | sudo tee /sys/fs/cgroup/cgroup.subtree_control >/dev/null
```

### Runtimes de conteneurs

Les runtimes (Docker, containerd, CRI-O) s'appuient sur ce contrat :

- **Driver systemd** (recommandé sur cgroup v2) : les cgroups sont créés comme unités/scopes transitoires (`kubepods.slice`, `kubepods-burstable.slice`, scope par pod, scope par conteneur). systemd et le runtime ne se marchent pas dessus ; les limites survivent aux redémarrages du runtime.
- **Driver cgroupfs** : le runtime crée directement les répertoires sous le cgroup du pod. Cela fonctionne mais se combine mal avec systemd et complique la délégation.
- **Rootless** : l'utilisateur doit avoir reçu une délégation systemd (`systemd-run --user`, scope délégué) et un namespace utilisateur pour que `UID 0` dans le conteneur puisse écrire les fichiers de contrôle sans être root sur l'hôte.
- **`cgroupns`** : un namespace de cgroup privé donne au conteneur la vue de **son** sous-arbre comme `/sys/fs/cgroup` et `0::/` dans `/proc/self/cgroup`. Avec `--cgroupns=host` (ou un montage `/sys/fs/cgroup` de l'hôte), le conteneur voit la hiérarchie réelle et, s'il a les droits, peut écrire dans les cgroups de l'hôte : **brèche d'isolation**.

```bash
# Vérifier ce que voit un processus
cat /proc/<pid>/cgroup
cat /proc/<pid>/mountinfo | grep cgroup2
systemctl show -p ControlGroup <unité>
```

---

## 4.4 TP 4 — Créer, déléguer et limiter un cgroup v2

**Objectif** : créer un cgroup, distribuer le contrôleur mémoire, lancer un processus dedans, appliquer `high` puis `max`, observer `events`/`pressure`, et nettoyer.

### Ce que tu dois observer

| Observation | Étape 2 (`memory.high=200M`, `max=256M`) | Étape 3 (demande 300M, `oom.group=1`) | Ce qu'il faut savoir expliquer |
|---|---|---|---|
| `systemctl show -p ControlGroup` | chemin réel du scope | même type de chemin | pourquoi `/proc/self/cgroup` dans un conteneur peut différer |
| `memory.current` vs `memory.max` | reste sous 256M, oscille | atteint 256M avant l'OOM | un usage proche de `max` avec du cache n'est pas forcément une alerte |
| `memory.high` / `max` effectifs | 209 715 200 / 268 435 456 octets | inchangés | les suffixes `M` sont binaires (1 024²) |
| `memory.events` (`high`, `max`, `oom`, `oom_kill`) | `high` augmente le premier | `max` puis `oom`/`oom_kill` | `high` n'est pas une erreur ; `oom` est local à la contrainte |
| `memory.pressure` | `some` monte dès le throttling | `full` peut apparaître avant l'OOM | PSI mesure l'attente réelle, pas l'occupation |
| `memory.stat` (`anon`, `file`, `inactive_file`) | `anon` domine | `anon` ≈ la limite, `file` résiduel | l'anonyme sans swap n'est pas récupérable |
| code de sortie / statut | service encore vivant | `137`/`KILL`, événement OOM | `137 = 128 + 9` (SIGKILL) ; corréler avec les événements |
| nettoyage | `cgroup.procs` vide, `rmdir` OK | cgroup vide après arrêt | un cgroup non vide ne peut pas être supprimé |

### Programme d'allocation contrôlée

```c
/* alloue et touche 1 Mio toutes les 100 ms jusqu'à N Mio */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
int main(int argc, char **argv) {
    int n = argc > 1 ? atoi(argv[1]) : 300;      /* Mio visés */
    char **blocks = calloc(n, sizeof(char *));
    for (int i = 0; i < n; i++) {
        blocks[i] = malloc(1UL << 20);
        if (!blocks[i]) { perror("malloc"); return 1; }
        memset(blocks[i], i & 0xff, 1UL << 20);  /* touch = résident */
        printf("%d Mio\n", i + 1); fflush(stdout);
        usleep(100000);
    }
    sleep(30);
    return 0;
}
```

Compile : `gcc -O2 -Wall -o /tmp/alloc_mem /tmp/alloc_mem.c`.

```bash
# Étape 1 : cgroup + contrôleur
sudo mkdir -p /sys/fs/cgroup/demo-tp4
echo "+memory" | sudo tee /sys/fs/cgroup/cgroup.subtree_control >/dev/null
# Étape 2 : high + max
echo 256M | sudo tee /sys/fs/cgroup/demo-tp4/memory.max
echo 200M | sudo tee /sys/fs/cgroup/demo-tp4/memory.high
echo 0    | sudo tee /sys/fs/cgroup/demo-tp4/memory.swap.max
# Étape 3 : y placer le processus
sudo bash -c 'echo $$ > /sys/fs/cgroup/demo-tp4/cgroup.procs; exec /tmp/alloc_mem 300'
# Dans un autre terminal : surveiller
watch -n 1 'cat /sys/fs/cgroup/demo-tp4/memory.current; tail -n +1 /sys/fs/cgroup/demo-tp4/memory.events'
cat /sys/fs/cgroup/demo-tp4/memory.pressure
grep -E "^(anon|file|shmem|inactive_file|slab) " /sys/fs/cgroup/demo-tp4/memory.stat
```

**Nettoyage** :

```bash
echo 1 | sudo tee /sys/fs/cgroup/demo-tp4/cgroup.kill
sudo rmdir /sys/fs/cgroup/demo-tp4
echo "-memory" | sudo tee /sys/fs/cgroup/cgroup.subtree_control >/dev/null
```

> ⚠️ **Piège** : si `echo '+memory'` échoue, c'est que le contrôleur n'est pas disponible ou que le cgroup contient des processus. Vérifie `cgroup.controllers` et `cgroup.procs`. Si `mkdir` échoue, vérifie que `/sys/fs/cgroup` est bien `cgroup2fs` et monté en lecture-écriture.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `echo '+memory' > cgroup.subtree_control` échoue | contrôleur non disponible ou processus dans le cgroup | lire `cgroup.controllers`, déplacer les processus, vérifier le parent |
| `EBUSY` en écrivant `cgroup.procs` | règle *no internal processes* | déplacer les processus dans un enfant ou retirer le contrôleur du `subtree_control` |
| Impossible de créer un cgroup | cgroup v1/hybride, FS en lecture seule | vérifier `mount`, `stat -fc %T` |
| `memory.high` ne déclenche pas d'OOM | c'est un seuil de throttling, pas une limite dure | utiliser `memory.max` pour une limite dure ; surveiller `events`/`pressure` |
| `memory.max` impossible à écrire | contrôleur absent, processus interne, valeur invalide | vérifier `cgroup.controllers`, le niveau, la syntaxe |
| Limites sans effet dans un conteneur | mauvais cgroup, `cgroupns=host`, limite écrite au mauvais niveau | lire `/proc/self/cgroup`, `systemd-cgls`, vérifier le chemin réel |

---

## 🧠 Vérifiez votre compréhension

1. Pourquoi un cgroup qui distribue `memory` à ses enfants ne peut-il pas contenir de processus directs ?
2. `memory.max` est écrit sur le cgroup du service, mais le processus est dans un enfant : la limite s'applique-t-elle ? Et si le parent a une limite plus basse ?
3. Que voit un conteneur avec `cgroupns=host` ? Pourquoi est-ce dangereux ?
4. Pourquoi `memory.events` d'un service peut-il rester à zéro alors que ses enfants ont subi des OOM ? Quel fichier lire ?
5. Quelle est la différence entre `Delegate=yes` et donner `chown` au hasard sur `/sys/fs/cgroup` ?

<details><summary>Réponses</summary>

1. Parce que le parent est un répartiteur : s'il avait aussi ses propres processus, la part de mémoire/CPU à imputer entre le parent et ses enfants serait ambiguë. Le noyau refuse l'écriture dans `cgroup.procs` (`EBUSY`).
2. Oui : les limites s'appliquent à chaque niveau et se cumulent le long du chemin. Si le parent a une limite plus basse que celle de l'enfant, c'est le parent qui peut déclencher l'OOM (ou un throttling) avant que l'enfant n'atteigne la sienne.
3. Il voit la hiérarchie réelle de l'hôte et, s'il a des droits d'écriture, peut modifier les cgroups de l'hôte (voire tuer/limiter d'autres charges). C'est une brèche d'isolation ; préférer un `cgroupns` privé et des droits minimaux.
4. Parce que `memory.events` agrège les descendants : si un enfant subit un OOM, le compteur du parent augmente normalement… mais si tu lis un cgroup qui n'est pas un ancêtre du processus fautif, ou si tu lis `memory.events.local`, tu peux ne rien voir. Lis `memory.events` sur la chaîne des ancêtres et `memory.events.local` pour isoler un niveau.
5. `Delegate=yes` donne à l'unité systemd les droits sur **son** sous-arbre (et les contrôleurs que son parent a activés), avec `chown` des fichiers nécessaires et souvent un sous-groupe dédié. Un `chown` sauvage sur la racine ou sur des cgroups non délégués casse l'isolation et peut permettre à un service de contourner ses propres limites ou d'affecter les autres.
</details>

---

## ⚠️ Les pièges du module 4

| Piège | Réalité |
|---|---|
| « Activer `+memory` dans le parent limite le parent » | cela rend `memory` disponible pour ses enfants ; la limite se met sur le cgroup cible |
| « `memory.max` sur le parent ne s'applique pas aux enfants » | si : les limites se cumulent sur le chemin |
| « `/proc/self/cgroup` dans le conteneur donne le chemin hôte » | avec `cgroupns` privé, il affiche `0::/` ; il faut lire depuis l'hôte ou via `systemd-cgls` |
| « `memory.current` est la somme des RSS » | non : il inclut cache et noyau attribué, et facture le shmem une fois |
| « `memory.events` est un instantané » | compteurs cumulatifs depuis la création : lire en delta |
| « `cgroup.kill` est un `rmdir` » | `cgroup.kill` tue les processus ; il faut encore supprimer le répertoire vide |

---

## ✅ Ce que tu sais faire à la fin du module 4

- [x] Lire une hiérarchie cgroups v2 et vérifier quel contrôleur s'applique.
- [x] Expliquer et appliquer la règle *no internal processes*.
- [x] Créer, limiter, déléguer et nettoyer un cgroup proprement.
- [x] Utiliser systemd (`systemd-run`, `set-property`, `Delegate=`) à bon escient.
- [x] Lire `memory.current`, `memory.stat`, `memory.events`, `memory.pressure`, `memory.peak`.
- [x] Comprendre `cgroupns` et le driver `systemd` des runtimes.

> **À retenir** : un cgroup v2 est un **arbre de budgets**. Avant de conclure qu'une limite ne fonctionne pas, vérifie **quel cgroup** contient réellement le processus, **quels contrôleurs** sont distribués à chaque niveau, et **quel ancêtre** porte la limite contraignante.

---

> [← Module 3](04-module-3-allocateurs-fragmentation.md) · [Index](README.md) · [Module 5 →](06-module-5-limites-reclaim-oom.md)
