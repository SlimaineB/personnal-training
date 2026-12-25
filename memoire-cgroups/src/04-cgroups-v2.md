# Module 4 — cgroups v2 : architecture, délégation et contrôleurs

> **Objectifs**
>
> - Comprendre la hiérarchie cgroups v2, les contrôleurs, les règles d'activation (`cgroup.subtree_control`, `cgroup.controllers`, no internal process, threaded).
> - Créer, déléguer et nettoyer des cgroups manuellement et via systemd, et connaître les pièges (processus internes, contrôleurs hérités, `cgroup.kill`).
> - Lire les compteurs du contrôleur mémoire : `memory.current`, `memory.max/high/low/min`, `memory.stat`, `memory.events`, `memory.pressure`, `memory.peak`, `memory.numa_stat`.
> - Comprendre la délégation aux conteneurs et runtimes (Docker, containerd, Kubernetes) et les modes `cgroupns`.
> - Réaliser le TP 4 : créer un cgroup v2, déléguer et appliquer des limites mémoire.

**Durée** : 4 h · **Prérequis** : Modules 1-3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

Un **cgroup** n'est ni un namespace ni un conteneur : c'est un groupe de processus auquel le noyau applique des **contrôleurs** (mémoire, CPU, I/O, pids, etc.) et dont il tient la comptabilité. En cgroup v2, les groupes forment une hiérarchie unique : chaque processus appartient à une feuille, les limites et les poids se combinent le long du chemin, et un contrôleur doit être activé dans les parents avant de pouvoir être utilisé dans les enfants. La **délégation** permet de laisser un gestionnaire (systemd, runtime de conteneurs, orchestrateur) créer et piloter ses propres sous-groupes sans donner accès à toute la hiérarchie.

Le contrôleur mémoire expose des fichiers qui n'ont pas tous le même rôle : `memory.current` est l'usage courant, `memory.min`/`low` protègent une quantité en cas de pression, `memory.high` déclenche un throttling avant la limite, `memory.max` est la limite dure qui peut mener à l'OOM, et `memory.stat` détaille anon, file, shmem, slab, etc. Comprendre cette différence évite de confondre « protéger » et « plafonner » : `low` influence le reclaim, `max` tue ou refuse l'allocation.

La comptabilité mémoire d'un cgroup inclut des pages de fichier et de la mémoire noyau selon les versions et les réglages ; elle ne se résume pas à la somme des RSS des processus. Un conteneur peut donc voir `memory.current` augmenter à cause du page cache d'un fichier qu'il lit, sans fuite applicative. Le module montre comment lire la hiérarchie, vérifier quel contrôleur s'applique, déléguer proprement et diagnostiquer un dépassement avec `memory.events` plutôt qu'avec le seul `dmesg`.

## 4.1 Hiérarchie et contrôleurs

cgroups v2 organise les processus en une **arborescence unique** montée sur `/sys/fs/cgroup`. Chaque cgroup est un répertoire ; ses processus sont listés dans `cgroup.procs` (threads : `cgroup.threads`), et ses enfants dans les sous-répertoires. Les **contrôleurs** (cpu, memory, io, pids, cpuset, hugetlb, freezer, devices via eBPF, etc.) sont listés dans `cgroup.controllers` (disponibles) et activés dans les enfants via `cgroup.subtree_control`.

Règles fondamentales :

- Un contrôleur doit être activé dans `cgroup.subtree_control` d'un parent pour être disponible dans ses enfants ; l'activer dans un parent le rend disponible, pas automatiquement actif pour le parent.
- **No internal processes** (règle par défaut) : un cgroup qui a des contrôleurs activés dans `subtree_control` ne peut pas avoir de processus (hors root) dans `cgroup.procs` ; les processus doivent être dans les feuilles ou dans des cgroups sans contrôleurs distribués. Sinon l'écriture échoue (`EBUSY`) ou les processus sont répartis selon les règles.
- Le **cgroup racine** contient les processus du système et les contrôleurs ; on n'y met généralement pas de limites directes.
- **Threaded mode** : permet des sous-arbres « threaded » où les threads d'un même processus peuvent appartenir à des cgroups différents (utile pour certains runtimes/thread pools) ; les contrôleurs de domaine (memory, cpu, pids, etc.) ne peuvent pas être utilisés dans la partie threaded, seuls les contrôleurs thread (cpu, pids) selon les cas. En pratique, pour la mémoire, on reste en mode domaine.
- **Délégation** : donner à un utilisateur/service le droit de gérer un sous-arbre (chown des fichiers `cgroup.procs`, `cgroup.subtree_control`, `cgroup.controllers` et des fichiers de contrôle aux enfants, ou via systemd `Delegate=`). systemd utilise les cgroups pour chaque service (slice) ; les conteneurs créent leurs propres sous-arbres sous la délégation.

**systemd** : chaque unité a un cgroup `/sys/fs/cgroup/system.slice/<unit>` (ou `user.slice`, etc.) ; les directives `MemoryMax=`, `MemoryHigh=`, `MemoryLow=`, `MemoryMin=`, `MemorySwapMax=`, `CPUQuota=`, `TasksMax=`, `Delegate=`, `KillMode=`, `ManagedOOM*=` configurent les limites. `systemctl set-property <unit> MemoryMax=1G` applique à chaud (et persiste dans `/etc/systemd/system.control`). Les slices permettent de regrouper (par exemple `system.slice/kubepods.slice`). Les runtimes de conteneurs créent des cgroups enfants (souvent via systemd) pour chaque conteneur et chaque pod.

**Sous le capot : kernfs, cgroup et css_set.** Les répertoires de `/sys/fs/cgroup` ne sont pas des répertoires sur disque : ce sont des nœuds **kernfs** générés par le noyau. Chaque cgroup est représenté par un `struct cgroup` ; les tâches sont rattachées via un `css_set` qui contient un `cgroup_subsys_state` par contrôleur actif (mémoire, CPU, io, etc.). Déplacer un processus dans `cgroup.procs` ne change pas son identité : le noyau modifie son `css_set`, puis attache les threads au nouveau cgroup pour chaque contrôleur. Pour un contrôleur comme `memory`, cela a un effet immédiat sur la comptabilité : les pages déjà chargées ne sont pas rétroactivement déplacées vers le nouveau cgroup dans le cas général, mais les allocations suivantes le sont. Pour le CPU ou l'io, les attributs de tâche sont mis à jour au moment de la migration.

La règle **no internal processes** découle du modèle de distribution : un parent qui active `memory` dans `cgroup.subtree_control` ne fait pas de gestion mémoire directe, il répartit la ressource entre ses enfants. Si des processus vivaient à la fois dans le parent et dans un enfant, la part du parent serait ambiguë (le parent et l'enfant se disputeraient la même enveloppe) et les limites hiérarchiques perdraient leur sens. Le noyau refuse donc d'écrire un PID dans le `cgroup.procs` d'un cgroup non racine qui distribue déjà un contrôleur de domaine, avec `EBUSY` ; il faut créer un enfant feuille et y déplacer le processus. Inversement, `memory` (contrôleur de domaine) ne peut pas être activé dans un sous-arbre `threaded` ; seuls des contrôleurs compatibles threads (typiquement `cpu` et `pids`) y fonctionnent.

Voici une hiérarchie minimale et sa lecture :

```text
/ (racine, cgroup.controllers: cpuset cpu io memory pids)
  /system.slice (controllers: cpuset cpu io memory pids)
     subtree_control: +cpu +memory +pids
    /system.slice/nginx.service (contrôleurs actifs : cpu, memory, pids)
       cgroup.procs contient les PID de nginx
    /system.slice/kubepods.slice
       subtree_control: +memory +pids
       /system.slice/kubepods.slice/kubepods-burstable.slice
          /.../kubepods-burstable-pod<uid>.slice
             /.../cri-containerd-<id>.scope  (memory.max écrit ici)
```

Les contrôleurs listés dans `cgroup.controllers` d'un cgroup sont **disponibles** parce que son parent les a activés dans son propre `cgroup.subtree_control` ; ceux que ce cgroup active ensuite dans son `cgroup.subtree_control` deviennent disponibles pour ses enfants. Activer `memory` dans `subtree_control` ne signifie pas que le parent est lui-même soumis à une limite : ça signifie qu'il expose le contrôleur à ses enfants. C'est une source fréquente de confusion quand on cherche où lire `memory.max` : la limite se trouve sur le cgroup cible, pas sur le parent qui a distribué le contrôleur.

**Namespaces de cgroup.** Un namespace de cgroup (`cgroupns`) virtuaise la racine visible : un processus dans un namespace privé voit son cgroup de délégation comme `/sys/fs/cgroup` et lit `0::/` dans `/proc/self/cgroup`. Le montage `cgroup2` avec `nsdelegate` empêche un processus dans un namespace de remonter ou de modifier des cgroups situés hors de sa racine visible. Un conteneur qui tourne avec le namespace de l'hôte (`--cgroupns=host`) voit la vraie hiérarchie et, s'il a les droits, peut écrire dans les fichiers de contrôle de l'hôte : c'est une brèche d'isolation, pas un raccourci de diagnostic. Pour vérifier ce que voit un processus, comparez `cat /proc/<pid>/cgroup` et `cat /proc/<pid>/mountinfo | grep cgroup2` sur l'hôte et dans le conteneur.

**Commandes de base** :

```bash
mount | grep cgroup
ls /sys/fs/cgroup
cat /sys/fs/cgroup/cgroup.controllers
cat /sys/fs/cgroup/cgroup.subtree_control
cat /proc/self/cgroup
systemd-cgls
systemd-cgtop
```

## 4.2 Le contrôleur mémoire : fichiers et sémantique

Dans un cgroup v2 avec le contrôleur `memory` activé :

| Fichier | Rôle |
|---|---|
| `memory.current` | Consommation actuelle (anon, file, shmem, slab comptabilisé, etc., selon les postes de `memory.stat`) |
| `memory.peak` | Pic observé depuis la création (utile pour dimensionner, à remettre à zéro par écriture si supporté) |
| `memory.max` | Limite dure : au-delà, reclaim puis OOM dans le cgroup |
| `memory.high` | Seuil de throttling : au-delà, reclaim plus agressif et ralentissement des allocations (pas d'OOM direct) |
| `memory.low` | Protection « best-effort » contre le reclaim des parents, tant que la pression reste sous le seuil |
| `memory.min` | Protection dure : la mémoire du cgroup n'est pas récupérée tant que cette quantité est disponible |
| `memory.swap.max` | Limite de swap pour le cgroup (défaut hérité/illimité selon parent) |
| `memory.swap.current` / `memory.swap.peak` | Usage et pic de swap |
| `memory.events` | Compteurs d'événements : `low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill` |
| `memory.events.local` | Événements du cgroup seul (sans les descendants) |
| `memory.stat` | Détail : `anon`, `file`, `kernel`, `kernel_stack`, `pagetables`, `slab`, `slab_reclaimable`, `slab_unreclaimable`, `sock`, `shmem`, `zswap`, `zswapped`, `file_mapped`, `file_dirty`, `file_writeback`, `anon_thp`, `shmem_thp`, `inactive_anon`, `active_anon`, `inactive_file`, `active_file`, `unevictable`, `workingset_*`, `pgfault`, `pgmajfault`, `pgrefill`, `pgscan`, `pgsteal`, `pgactivate`, `pgdeactivate`, `pglazyfree`, `pglazyfreed`, `thp_fault_alloc`, `thp_collapse_alloc`, `hugetlb`, etc. |
| `memory.numa_stat` | Répartition par nœud (`anon`, `file`, `kernel`, `shmem`, `unevictable`, `slab`, etc.) |
| `memory.oom.group` | Si `1`, le noyau tue tout le cgroup plutôt qu'un seul processus lors d'un OOM cgroup (utile pour pods) |
| `memory.reclaim` | Fichier d'écriture : demander un reclaim proactif d'un nombre d'octets (noyau 6.1+) |
| `memory.pressure` | PSI du cgroup (`some`, `full`) |
| `memory.zswap.*` / `memory.swap.high` | Selon version : gestion zswap et throttling swap |
| `memory.oom_control` (v1) | N'existe pas en v2 ; utiliser `memory.events`, `memory.oom.group`, `cgroup.freeze`/`cgroup.kill` |

**Comptabilité** : `memory.current` inclut la mémoire des processus (anon, file mappé, shmem, piles, tables de pages, slab associés, sockets, etc.) selon les règles du noyau. Le page cache est compté dans le cgroup qui a amené la page (ou celui qui l'a allouée), avec des subtilités : un fichier lu par un conteneur peut être compté dans son cgroup puis réattribué/changé lors de l'éviction ou du chargement par un autre. Les pages `shmem` sont comptées dans le cgroup créateur ; c'est pourquoi un volume `/dev/shm` partagé ou des `tmpfs` peuvent créer des surprises entre conteneurs. Le slab et les structures noyau sont partiellement comptés (`kernel`, `slab`, `sock`, `pagetables`) ; `memory.stat` détaille.

**Lire `memory.stat` sans additionner n'importe quoi.** Un relevé réel ressemble à ceci (octets) :

```text
anon                 314572800   # 300 Mio anonymes (tas, piles, mmap privés)
file                 209715200   # 200 Mio de page cache fichier, shmem inclus
kernel                83886080   # 80 Mio de mémoire noyau comptabilisée
kernel_stack           2097152   # 2 Mio de piles noyau des threads
pagetables              4194304   # 4 Mio de tables de pages
slab                   5242880   # 5 Mio de slab attribué à ce cgroup
sock                    131072   # 128 Kio de structures/buffers de sockets
shmem                 104857600   # 100 Mio de tmpfs/shmem, déjà compris dans `file`
file_mapped             1048576   # 1 Mio de page cache réellement mappé
file_dirty              262144   # 256 Kio sales à écrire
file_writeback               0
inactive_anon        104857600
active_anon          209715200
inactive_file        104857600   # candidat idéal au reclaim (propre, froid)
active_file           52428800
unevictable                  0
thp_fault_alloc              0
```

Trois règles de lecture évitent 90 % des erreurs. D'abord, `shmem` est un **sous-ensemble** de `file` : additionner `anon + file + shmem` double les pages tmpfs. Ensuite, `slab`, `sock`, `pagetables` et `kernel_stack` sont déjà compris dans `kernel` (et `memory.current` agrège anon + file + kernel, aux arrondis et postes près) ; additionner le détail et le total double une partie du noyau. Enfin, `memory.current` ne contient pas le swap : l'usage total d'un cgroup pour l'anonyme est borné par `memory.max` en RAM et par `memory.swap.max` pour la partie swappée ; le swap courant se lit dans `memory.swap.current`. Un cgroup avec `memory.max=200M` et `memory.swap.max=0` ne peut donc pas conserver plus de 200 Mio d'anonyme vivant et tuera un processus dès que l'anonyme approche la limite, alors qu'un `memory.swap.max=200M` lui permet de conserver jusqu'à 200 Mio d'anonyme en RAM et 200 Mio en swap, soit 400 Mio d'anonyme vivant au total, au prix d'I/O de swap.

Le reclaim décide à partir des listes `inactive_file`/`active_file` et `inactive_anon`/`active_anon` ; `workingset_refault_file` et `workingset_refault_anon` comptent les pages récupérées puis rechargées, signe que le working set dépasse la limite ou que le reclaim a évincé des pages encore utiles. `file_dirty` et `file_writeback` exposent le cache en attente d'écriture : s'ils persistent près de la limite, le cgroup peut être bloqué en reclaim et déclencher du PSI ou un OOM alors que la majorité du compteur est classée `file` récupérable. Les compteurs `pgscan`, `pgsteal`, `pgfault`, `pgmajfault` sont cumulatifs depuis la création du cgroup ; lisez-les en delta.

**Événements et propagation hiérarchique.** `memory.events` agrège les événements du cgroup **et de ses descendants** ; `memory.events.local` ne compte que ceux du cgroup lui-même. Si un pod contient plusieurs conteneurs, l'OOM d'un conteneur incrémente `oom`/`oom_kill` dans le cgroup du conteneur, puis remonte dans le pod et dans les ancêtres. C'est souvent la seule trace après redémarrage : un conteneur tué et recréé peut avoir disparu avant votre enquête, mais le cgroup parent et `dmesg` gardent la trace. `memory.peak` suit le maximum atteint depuis la création ; il faut le remettre à zéro (par écriture `0`, si supporté) après une mise en service ou un changement de charge pour éviter qu'un ancien pic ne fausse indéfiniment l'analyse. `memory.events high` comptabilise les épisodes de throttling par `memory.high` : un compteur qui ne cesse d'augmenter en heures creuses signale un seuil mal placé ou une fuite.

**Hiérarchie** : les limites d'un enfant s'appliquent en plus de celles du parent ; un parent avec `memory.max` bas peut déclencher un OOM de ses descendants même si l'enfant a de la marge. `memory.low`/`min` protègent contre le reclaim exercé par les **ancêtres** ; ils ne protègent pas contre le dépassement de sa propre `memory.max`. `memory.high` est souvent plus utile qu'un `max` dur pour lisser la pression sans tuer, mais il peut throttler fortement.

**Exemple de création manuelle** (machine de test, root) :

```bash
cd /sys/fs/cgroup
echo '+memory' > cgroup.subtree_control
mkdir demo
echo '200M' > demo/memory.high
echo '256M' > demo/memory.max
echo '0' > demo/memory.swap.max
echo $$ > demo/cgroup.procs
# vérifier :
cat /proc/self/cgroup
cat demo/memory.current demo/memory.stat | head
```

**Attention** : écrire `$$` dans `cgroup.procs` déplace le shell courant (et ses futurs enfants) dans `demo` ; pour un test, utilisez un sous-shell ou `systemd-run --scope -p MemoryMax=256M` et nettoyez ensuite (`rmdir demo` après avoir déplacé les processus). `systemd-run --user` ou `--scope` simplifie la création et la suppression.

**Nettoyage et `cgroup.kill`** : supprimer un cgroup vide (`rmdir`), ou écrire `1` dans `cgroup.kill` pour tuer tous les processus du sous-arbre (noyau 5.14+) — utile pour un runtime, mais brutal. `cgroup.freeze` (1/0) gèle les tâches du cgroup (utilisé pour le checkpoint/restore et la gestion d'incidents).

## 4.3 Délégation, runtimes et conteneurs

**Délégation** : pour qu'un service non-root puisse créer des cgroups enfants (par exemple un runtime de conteneurs rootless), le parent doit déléguer : `chown` du répertoire et des fichiers de contrôle à l'utilisateur, et l'utilisateur peut alors écrire `cgroup.subtree_control` et créer des sous-cgroupes. systemd `Delegate=yes` configure cela pour une unité ; le service doit avoir les droits sur les fichiers (`cgroup.procs`, `cgroup.threads`, `cgroup.subtree_control`, `cgroup.controllers` et les fichiers de contrôle des enfants). Les contrôleurs disponibles dans le sous-arbre dépendent de ce que le parent a activé ; la délégation ne donne pas accès à des contrôleurs non activés.

**Portée exacte de la délégation.** Donner les droits sur le répertoire délégué ne donne pas les droits sur le parent ni sur la racine : un service délégaté peut créer des enfants sous son propre cgroup, écrire leurs limites (`memory.max`, `memory.high`, etc.), y déplacer ses processus et utiliser `cgroup.kill` ou `cgroup.freeze` dans ce sous-arbre, mais ne peut pas élargir `cgroup.controllers` au-delà de ce que son parent a activé ni remonter ses tâches. Avec systemd, `Delegate=yes` (ou `Delegate=memory pids` pour restreindre) chown le répertoire de l'unité et les fichiers nécessaires ; sur les versions récentes, `DelegateSubgroup=group` place le processus principal dans un sous-cgroup `group` pour que l'unité elle-même puisse distribuer les contrôleurs sans violer la règle *no internal processes*. Un service qui utilise ce mode doit donc créer ses sous-cgroupes sous `group`, pas directement dans le cgroup de l'unité. Les étapes manuelles équivalentes consistent à créer un cgroup parent, activer les contrôleurs dans son `subtree_control`, puis `chown` récursivement la propriété du répertoire et des fichiers de contrôle à l'utilisateur cible ; vérifiez toujours avec `ls -l` et un test d'écriture réel, car un `chown` incomplet produit des `EACCES` trompeurs.

Les runtimes de conteneurs s'appuient sur ce contrat. Avec le driver systemd de kubelet/containerd, les cgroups sont créés sous forme d'unités/scopes transitoires gérés par systemd (`kubepods.slice`, puis `kubepods-burstable.slice`, puis un scope par pod), ce qui garantit que systemd et le runtime ne se marchent pas dessus et que les limites survivent aux redémarrages du runtime. Avec le driver `cgroupfs`, le runtime crée directement les répertoires sous le cgroup du pod ; cela fonctionne mais se combine mal avec la gestion systemd et complique la délégation, d'où la recommandation d'utiliser `systemd` sur cgroup v2. Dans les deux cas, le runtime écrit les limites dans le cgroup du conteneur, déplace le processus dans `cgroup.procs`, puis un namespace de cgroup permet au processus de voir ce sous-arbre comme sa racine. En rootless, l'utilisateur doit avoir reçu une délégation systemd (`systemd-run --user` ou un scope délégué) et un namespace utilisateur pour que `UID 0` dans le conteneur puisse écrire les fichiers de contrôle sans être root sur l'hôte.

**Docker/containerd** : chaque conteneur a son cgroup (souvent `/sys/fs/cgroup/system.slice/docker-<id>.scope` ou `kubepods.slice/...`), avec les limites passées (`--memory`, `--memory-swap`, `--memory-reservation`, `--oom-kill-disable` déconseillé). Le runtime écrit les limites, place le processus dans le cgroup et monte un namespace de cgroup (`cgroupns`) pour que le conteneur voie son propre sous-arbre. **Attention** : si vous montez `/sys/fs/cgroup` dans le conteneur avec `cgroupns=host`, le conteneur voit la hiérarchie de l'hôte et peut tenter de la modifier ; privilégiez les namespaces privés et les droits minimaux.

**Kubernetes** : le kubelet crée des cgroups pour les pods et les conteneurs, configure `memory.min/low` selon les requests (selon les fonctionnalités et la QoS), `memory.max` selon les limites, et utilise `memory.oom.group=1` pour les pods (selon configuration). Le détail est au Module 7.

**Pourquoi cgroups v2** : hiérarchie unique, règles cohérentes, contrôleurs modernes (PSI, `memory.high`, `memory.reclaim`, PSI par cgroup, Zoom), meilleure délégation, `cgroup.kill`, `memory.oom.group`. Les distributions modernes utilisent v2 par défaut ; en mode hybride, certaines fonctions manquent. Vérifiez `stat -fc %T /sys/fs/cgroup` (`cgroup2fs`) et `mount`.

## 4.4 TP 4 — Créer, déléguer et limiter un cgroup v2

**Objectif** : manipuler un cgroup v2 en toute sécurité sur une machine de test, lire ses compteurs et comprendre la délégation.

**Étape 1 — Inspection**. Relevez `cat /proc/self/cgroup`, `systemd-cgls`, `cat /sys/fs/cgroup/cgroup.controllers`, `cat /sys/fs/cgroup/cgroup.subtree_control`, `cat /sys/fs/cgroup/cgroup.type`. Vérifiez que c'est bien cgroup v2 (`stat -fc %T /sys/fs/cgroup`).

**Étape 2 — Création simple avec systemd-run** (plus sûr que manipuler le cgroup racine) :

```bash
systemd-run --scope --unit=memdemo -p MemoryMax=256M -p MemoryHigh=200M -p MemorySwapMax=0 \
  bash -c 'cat /proc/self/cgroup; sleep 60'
systemctl show memdemo -p ControlGroup -p MemoryMax -p MemoryHigh -p MemorySwapMax
```

Pendant le `sleep`, trouvez le cgroup (`systemd-cgls` ou `systemctl show -p ControlGroup`) et lisez `memory.current`, `memory.stat`, `memory.events`, `memory.pressure`. Créez un sous-cgroup si vous le souhaitez (avec `Delegate=yes` ou en root) et activez `+memory` dans `subtree_control`.

**Étape 3 — Limites en action**. Dans un sous-cgroup avec `memory.max=256M`, lancez un programme qui alloue 128 Mo puis 256 Mo, observez `memory.current`, `memory.events` (`high`/`max`), `memory.pressure`, `memory.peak`. Testez `memory.high` plus bas que `max` pour voir le throttling. Testez `memory.oom.group=1` et plusieurs processus dans le cgroup.

**Étape 4 — Délégation**. Créez un utilisateur de test ou utilisez un utilisateur non privilégié, configurez un cgroup parent avec `Delegate=yes` (ou `chown` manuel), vérifiez que l'utilisateur peut créer un enfant et écrire `memory.max` dans cet enfant, mais pas dans le parent non délégué. Notez les erreurs (`EACCES`, `EBUSY` si processus internes).

**Étape 5 — Nettoyage**. Quittez le scope, vérifiez que le cgroup est vide, supprimez-le (`rmdir` ou `systemctl stop memdemo`). Ne laissez pas de limites ou de processus orphelins.

**Critères de réussite** : vous savez créer un cgroup, activer un contrôleur pour ses enfants, déléguer, lire les compteurs et expliquer `memory.high` vs `memory.max`.

### Programme et commandes prêts à copier

Ce programme alloue et touche un nombre configurable de MiB, puis attend. Il sert à peupler un cgroup et à lire ses compteurs pendant qu'il est vivant.

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    size_t mb = argc > 1 ? strtoul(argv[1], NULL, 10) : 128;
    int hold = argc > 2 ? atoi(argv[2]) : 30;
    char **chunks = calloc(mb, sizeof(*chunks));
    if (!chunks) { perror("calloc"); return 1; }
    for (size_t i = 0; i < mb; i++) {
        chunks[i] = malloc(1UL << 20);
        if (!chunks[i]) { perror("malloc"); return 1; }
        memset(chunks[i], 1, 1UL << 20);
        if ((i + 1) % 32 == 0) printf("%zu MiB touchés\n", i + 1);
    }
    printf("pid=%d maintenu %d s\n", getpid(), hold);
    fflush(stdout);
    sleep(hold);
    return 0;
}
```

Compilez, créez un scope systemd limité, puis inspectez le cgroup :

```bash
gcc -O2 -Wall -Wextra -o /tmp/cgalloc /tmp/cgalloc.c
sudo systemd-run --unit=cgdemo --collect \
  -p MemoryHigh=180M -p MemoryMax=256M -p MemorySwapMax=0 \
  /tmp/cgalloc 220 60
CG=$(systemctl show -p ControlGroup --value cgdemo.service | sed 's#^/##')
echo "/sys/fs/cgroup/$CG"
for f in memory.current memory.peak memory.high memory.max memory.events memory.pressure; do
  echo "== $f =="
  cat "/sys/fs/cgroup/$CG/$f"
done
grep -E 'anon |file |shmem |slab |inactive_file |active_file' "/sys/fs/cgroup/$CG/memory.stat"
sudo systemctl stop cgdemo.service
```

`memory.max=256M` est la limite dure ; `memory.high=180M` déclenche le reclaim et le throttling avant d'atteindre `max`. Le programme demande 220 MiB : il doit ralentir autour de `high`, mais peut encore progresser jusqu'à `max`. Regardez `memory.events` (`high`, `max`) augmenter. Pour tester `memory.oom.group=1`, ajoutez `-p MemoryOOMGroup=yes` et une demande supérieure à `max` (par exemple `300`) : le noyau tue alors tout le cgroup plutôt qu'un seul processus.

Si `systemd-run` n'est pas disponible (conteneur sans systemd), créez le cgroup à la main sur une machine de test :

```bash
sudo mkdir -p /sys/fs/cgroup/cgdemo
echo '+memory' | sudo tee /sys/fs/cgroup/cgroup.subtree_control
echo 256M | sudo tee /sys/fs/cgroup/cgdemo/memory.max
echo 180M | sudo tee /sys/fs/cgroup/cgdemo/memory.high
echo 0 | sudo tee /sys/fs/cgroup/cgdemo/memory.swap.max
sudo sh -c 'echo $$ > /sys/fs/cgroup/cgdemo/cgroup.procs; exec /tmp/cgalloc 220 60'
```

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `echo '+memory' > cgroup.subtree_control` échoue | Contrôleur non disponible ou processus dans le cgroup | Lire `cgroup.controllers`, déplacer les processus, vérifier le parent |
| `EBUSY` en écrivant `cgroup.procs` | No internal process : contrôleurs distribués dans le parent | Déplacer les processus dans un enfant ou retirer le contrôleur du `subtree_control` |
| Imposible de créer un cgroup | cgroup v1/hybride, système de fichiers en lecture seule | Vérifier `mount`, `stat -fc %T`, options de montage |
| `memory.high` ne déclenche pas d'OOM | C'est un seuil de throttling, pas une limite dure | Utiliser `memory.max` pour une limite dure, surveiller `events`/`pressure` |
| `memory.max` impossible à écrire | Contrôleur absent, processus interne, valeur invalide | Vérifier `cgroup.controllers`, le type de cgroup et la syntaxe |
| Limites sans effet dans un conteneur | cgroupns host/privé, limites écrites au mauvais niveau | Lire `/proc/self/cgroup`, `systemd-cgls`, vérifier le chemin réel |

## 4.5 Vérifiez votre compréhension

1. Pourquoi ne peut-on pas mettre de processus dans un cgroup qui distribue des contrôleurs à ses enfants ?
2. Quelle différence entre `cgroup.controllers` et `cgroup.subtree_control` ?
3. Pourquoi `memory.high` est-il parfois préférable à `memory.max` pour un service ?
4. Comment un processus non-root peut-il gérer ses propres cgroups ?
5. Pourquoi `memory.current` peut-il différer de la somme des RSS des processus du cgroup ?

**Éléments de réponse**

1. Parce que la règle « no internal processes » garantit que les ressources d'un cgroup sont réparties uniquement entre ses enfants lorsque des contrôleurs y sont distribués
    - Sinon la sémantique de répartition serait ambiguë.

2. `cgroup.controllers` liste les contrôleurs disponibles pour ce cgroup (hérités du parent) :
    - `cgroup.subtree_control` liste ceux que ce cgroup a activés pour ses enfants (et qui deviennent disponibles pour eux).

3. Parce qu'il permet de throttler et de déclencher du reclaim avant d'atteindre une limite dure, lissant la pression sans tuer de processus :
    - Mais il peut réduire fortement les performances, donc il se choisit avec des mesures et des marges.

4. Par délégation : le parent active les contrôleurs et donne les droits sur les fichiers de contrôle et `cgroup.procs`/`subtree_control` de son sous-arbre (ou via systemd `Delegate=yes`).

5. Parce que `memory.current` inclut aussi la comptabilité du noyau (slab, piles, tables de pages, sockets), le page cache, shmem, et applique des règles de comptabilité différentes du RSS
    - Certains pages partagées sont comptées une seule fois ou dans un autre cgroup.


> **À retenir**
> - **Hiérarchie unique, contrôleurs distribués** : comprendre `controllers`/`subtree_control` et la règle des processus internes.
> - **`memory.current/stat/events/peak/pressure`** sont les yeux du contrôleur mémoire.
> - **`high` throttlé, `max` tue, `low/min` protègent, `swap.max` borne le swap, `oom.group` tue le groupe.**
> - **Déléguez proprement** ; ne donnez pas accès à la hiérarchie de l'hôte depuis un conteneur non privilégié.
