# Module 2 : Privilèges, capabilities, namespaces et isolation

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

La sécurité locale sur Linux ne se résume pas à « root ou pas root ». Les privilèges sont découpés en droits fins, les processus peuvent être confinés dans des vues privées du système, et leurs ressources peuvent être comptées et plafonnées. Ce chapitre montre comment cartographier ce qu'un processus voit, ce qu'il peut faire et ce qu'il peut consommer, puis comment réduire chacun de ces trois périmètres sans casser le service.

## 2. L'intuition

> **À retenir** : le privilège se mesure sur trois axes complémentaires : ce que le processus peut faire (UID, capabilities, LSM, seccomp), ce qu'il voit (namespaces) et ce qu'il consomme (cgroups). Un conteneur n'est pas une machine virtuelle : c'est un processus isolé, et son isolation vaut ce que valent ses réglages.

## 3. La construction mentale

![Carte du chapitre : Module 2 : Privilèges, capabilities, namespaces et isolation](assets/parcours/02-privileges-namespaces.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **2.1 Root n'est plus un booléen : UID, capabilities, LSM et seccomp**
- **2.2 sudo et délégation : donner juste ce qu'il faut**
- **2.3 Namespaces : une vue privée du système**
- **2.4 Cgroups v2 : compter et limiter les ressources**
- **2.5 Cartographier puis réduire les privilèges**

## 4. Le mécanisme réel

### 2.1 Root n'est plus un booléen : UID, capabilities, LSM et seccomp

L'UID 0 contourne de nombreuses vérifications de permissions, mais les opérations sensibles sont contrôlées par des **capabilities**, unités de privilège attachées à un processus ou à un binaire. `CAP_NET_BIND_SERVICE` autorise l'écoute sous le port 1024, `CAP_NET_RAW` ouvre les sockets brutes nécessaires à `ping` ou `tcpdump`, `CAP_SYS_PTRACE` permet d'inspecter d'autres processus, et `CAP_SYS_ADMIN` regroupe tant de pouvoirs qu'il équivaut presque à root. Un processus root possède normalement toutes les capabilities de son espace de noms ; un processus non root n'en a aucune par défaut, sauf via `setcap` sur son binaire ou héritage.

Un processus manipule plusieurs ensembles : **permitted** (ce qu'il peut activer), **effective** (ce qui est vérifié à chaque appel), **inheritable** (ce qui traverse `execve`), **bounding** (plafond jamais regagné) et **ambient** (conservé par un exécutable non privilégié). `capsh --print`, `getpcaps $$` et `/proc/<pid>/status` montrent ces ensembles. Donner `CAP_NET_BIND_SERVICE` à un serveur qui écoute sur 443 évite de le lancer en root ou de le marquer setuid. À l'inverse, un binaire setuid-root qui n'a besoin que d'une capability doit être converti.

Les **LSM** (Linux Security Modules), comme SELinux ou AppArmor, ajoutent une politique obligatoire au-dessus des permissions POSIX : un fichier en `rwx` correct peut être refusé si le profil ou le contexte l'interdit. **seccomp** filtre les appels système avant leur exécution : il peut renvoyer `EPERM`, `ENOSYS` ou tuer le processus. Un échec sans message applicatif clair vient parfois d'un filtre seccomp ou d'un LSM ; `dmesg`, les journaux d'audit et `strace` permettent de le confirmer. Vérifiez l'état des LSM (`/sys/kernel/security/lsm`, `getenforce`, `aa-status`) avant d'accuser les permissions.

### 2.2 sudo et délégation : donner juste ce qu'il faut

`/etc/sudoers` et `/etc/sudoers.d/*` définissent qui peut exécuter quoi, en tant que qui. Une règle `NOPASSWD: ALL` est une clé root permanente ; une règle ciblée comme l'autorisation de redémarrer un service précis est un contrat vérifiable. `visudo -c` contrôle la syntaxe, `sudo -l -U <utilisateur>` affiche les droits effectifs, et `journalctl -u sudo` ou les journaux d'audit montrent les usages. Les fichiers inclus doivent être en mode `0440`, appartenir à root et ne pas contenir de point dans leur nom.

Les pièges de correspondance sont nombreux. sudo retient la première règle qui correspond ; un joker trop large (`/usr/bin/systemctl *`) autorise aussi des sous-commandes qui écrivent des fichiers ou modifient des propriétés, ce qui peut revenir à root. Un éditeur ou un pager autorisé permet souvent de s'échapper vers un shell (`:!sh`), et `find -exec` réexécute une commande arbitraire. `Defaults env_reset` et `secure_path` limitent l'influence d'un `PATH` contrôlé par l'appelant. Pour un droit réseau ciblé, une capability sur un binaire dédié est parfois plus sûre qu'une règle sudo sur un outil polyvalent.

La délégation doit aussi couvrir les comptes de service, les clés SSH et les fichiers de configuration. `authorized_keys` avec `command=` et `from=` restreint l'usage d'une clé ; les comptes sans mot de passe mais avec des clés doivent être inventoriés ; les droits d'écriture sur un fichier lu par un service privilégié sont équivalents à un privilège. Cartographier les privilèges consiste à lister les règles sudo, les binaires setuid, les capabilities, les unités systemd privilégiées, les tâches cron et les timers, puis à demander pour chacun : est-ce nécessaire, et qui peut modifier la cible ?

### 2.3 Namespaces : une vue privée du système

Un **namespace** isole une ressource globale : montages (`mnt`), identifiants de processus (`pid`), réseau (`net`), utilisateurs (`user`), IPC, nom d'hôte (`uts`), vue des cgroups ou horloges. Un processus dans un namespace PID voit son premier processus comme PID 1 et ne voit pas les autres ; dans un namespace réseau, il possède ses interfaces, routes, ports et règles. Les commandes `unshare` créent ces vues, `nsenter` entre dans celles d'un processus existant, et `ip netns` gère les namespaces réseau nommés. Un conteneur n'est rien d'autre qu'un ou quelques processus avec des namespaces, des cgroups, des capabilities réduites et un système de fichiers racine.

Le **namespace utilisateur** est particulièrement utile : il permet à un utilisateur non privilégié d'être root à l'intérieur de sa vue, avec une table de correspondance `/proc/<pid>/uid_map` du type `0 1000 1` (UID 0 interne mappé sur UID 1000 hôte). Les capabilities obtenues ne valent que dans ce namespace et ne permettent pas de monter n'importe quoi sur l'hôte. Un namespace réseau neuf n'a qu'une interface `lo` désactivée : sans `ip link set lo up`, même `127.0.0.1` ne répond pas. Un conteneur `--privileged`, `--pid=host` ou `--network=host` supprime une partie de ces barrières et doit être justifié.

Les namespaces isolent **ce que le processus voit**, pas ce qu'il consomme. Deux pièges fréquents : croire qu'un namespace réseau isole aussi les fichiers ou les droits, et oublier que les montages peuvent se propager entre namespaces en mode `shared`. `nsenter -t <pid> -n -m -u -i -p` est l'outil de diagnostic idéal pour entrer dans la vue d'un conteneur ou d'un service et comparer avec l'hôte. `readlink /proc/<pid>/ns/net` et les inodes associés permettent d'identifier deux processus qui partagent le même namespace réseau.

### 2.4 Cgroups v2 : compter et limiter les ressources

Les **cgroups** (control groups) organisent les processus en hiérarchie et appliquent des contrôleurs : CPU, mémoire, E/S, nombre de tâches, hugetlb, périphériques. Là où le namespace décrit une vue, le cgroup décrit un budget. systemd place chaque service dans un cgroup sous `/sys/fs/cgroup/system.slice/`, ce qui rend `MemoryMax=`, `MemoryHigh=`, `CPUQuota=`, `TasksMax=` et `IOWeight=` directement observables. En cgroup v2, `memory.max` et `memory.current` sont en octets, `cpu.max` s'écrit `quota période` (`50000 100000` donne 0,5 cœur), et `memory.events` compte les dépassements et les tués par OOM.

Un cgroup ne peut pas contenir de processus internes tout en servant de parent avec contrôleurs : c'est la règle du « no internal processes ». Vérifiez `cgroup.controllers` et `cgroup.subtree_control` avant de créer des sous-cgroupes. La comptabilité est aussi précieuse que la limite : `systemd-cgls`, `systemd-cgtop`, `memory.current`, `memory.pressure` et `cpu.pressure` montrent la consommation et la contention. Une pression `some` élevée signale qu'un processus attend une ressource, même si la limite n'est pas encore atteinte ; `memory.pressure` expose `some` et `full` sur plusieurs fenêtres.

Les pièges sont de confondre isolation et limitation, de fixer `MemoryMax` trop bas et de provoquer des `OOMKill` avant l'épuisement de l'hôte, ou de croire qu'un processus qui double-forke sort du cgroup. `KillMode=`, les scopes transitoires (`systemd-run --scope`) et la surveillance de `memory.events` permettent de garder le contrôle. Pour dimensionner une limite mémoire, mesurez le RSS sous charge représentative, ajoutez le cache et les tampons, puis laissez une marge ; `MemoryHigh` déclenche la réclamation avant que `MemoryMax` ne tue brutalement.

### 2.5 Cartographier puis réduire les privilèges

La méthode tient en cinq questions pour un processus donné : quels UID et GID voit-il, quelles capabilities exerce-t-il, dans quels namespaces vit-il, à quel cgroup appartient-il, et quels contrôles LSM ou seccomp peuvent encore le bloquer ? Les commandes `id`, `capsh --print`, `getpcaps`, `ls -l /proc/<pid>/ns`, `cat /proc/<pid>/cgroup`, `systemctl status` et les journaux d'audit répondent à ces questions. On découvre souvent qu'un service tourne en root avec des capabilities inutiles, un namespace réseau partagé et aucune limite de mémoire.

Réduire consiste ensuite à appliquer le moindre privilège par étapes : créer un utilisateur dédié, retirer les capabilities, poser `NoNewPrivileges=yes`, restreindre les appels système via seccomp, ajouter un profil AppArmor ou SELinux, isoler les namespaces nécessaires et plafonner les ressources. Chaque changement doit être testé et mesuré, car un filtre trop strict casse le service sans toujours produire un message clair. Gardez une trace de l'état initial et de l'état final pour pouvoir comparer et revenir en arrière.

| Contrôle | Question à laquelle il répond | Exemple concret |
|---|---|---|
| UID/GID | Sous quelle identité le processus agit-il ? | `User=app` dans l'unité |
| Capabilities | Quels pouvoirs noyau garde-t-il ? | `CapabilityBoundingSet=` vide |
| Namespaces | Que voit-il du système ? | `PrivateTmp=yes`, `ProtectHome=yes` |
| Cgroup | Combien peut-il consommer ? | `MemoryMax=512M`, `CPUQuota=50%` |
| LSM/seccomp | Quels appels ou chemins sont refusés ? | `SystemCallFilter=@system-service` |

## 5. L'application

**Objectifs du chapitre**

- Comprendre le modèle de privilèges Linux : UID/GID, `sudo`, capabilities, LSM et seccomp.
- Créer et inspecter des namespaces de montage, PID, réseau, utilisateur et cgroup.
- Expliquer comment `systemd`, Docker, containerd et Kubernetes composent ces briques.
- Réduire les privilèges d'un processus et vérifier ce qu'il peut réellement faire.

**Mise en pratique guidée**

- **2.5 Atelier pratique : cartographier et réduire les privilèges** — lancer un processus isolé, l'inspecter et vérifier ce qu'il peut faire.

## 6. La vérification

1. Pourquoi `CAP_SYS_ADMIN` est-il considéré comme dangereux ? Que peut faire un processus qui la possède ?
2. Quelle différence entre un namespace et un cgroup ?
3. Pourquoi `NoNewPrivileges=yes` complète-t-il `CapabilityBoundingSet=` ?
4. Comment un conteneur peut-il avoir l'air d'avoir un root interne sans être root sur l'hôte ?
5. Quels journaux et commandes utiliseriez-vous si AppArmor ou seccomp bloque silencieusement une opération ?

<details>
<summary>Réponses</summary>

1. Elle couvre l'administration système : montages, namespaces, chargement de modules, réglages noyau, BPF, etc. Un processus qui la possède peut souvent escalader jusqu'à root complet.
2. Le namespace isole la *visibilité* des ressources (montages, processus, réseau, UID) ; le cgroup organise les processus pour *compter et limiter* leur consommation (CPU, mémoire, I/O, PID).
3. Même sans capability, un processus pourrait exécuter un binaire setuid ou file-capability pour regagner des privilèges. `NoNewPrivileges=yes` empêche cette escalade.
4. Un namespace utilisateur mappe un UID non privilégié de l'hôte (par exemple 1000) sur l'UID 0 à l'intérieur du namespace ; les opérations sensibles restent limitées par le noyau et les capacités disponibles dans ce namespace.
5. `dmesg`, `journalctl -k`, les logs d'audit (`ausearch -m avc` pour SELinux), `strace -f -e trace=...` et les événements `seccomp` via `audit`/journal ; vérifiez aussi `SystemCallFilter=` et les profils LSM.

</details>

> **À retenir**
>
> - **UID, capabilities, seccomp et LSM** sont des couches complémentaires : root n'est pas un interrupteur unique.
> - **Namespaces = visibilité**, **cgroups = consommation** ; les conteneurs combinent les deux avec un système de fichiers racine.
> - **Réduire un service**, c'est mesurer ce qu'il utilise puis interdire le reste, avec des preuves avant/après.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre le modèle de privilèges Linux : UID/GID, `sudo`, capabilities, LSM et seccomp.
> - Créer et inspecter des namespaces de montage, PID, réseau, utilisateur et cgroup.
> - Expliquer comment `systemd`, Docker, containerd et Kubernetes composent ces briques.
> - Réduire les privilèges d'un processus et vérifier ce qu'il peut réellement faire.

**Durée** : 4 h · **Prérequis** : module 1, droits `sudo` sur une VM de test.

## 2.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : module 1, accès `sudo` sur une VM jetable et notions de processus et de système de fichiers.

| Terme | Définition | Piège fréquent |
|---|---|---|
| Capability | Droit noyau granulaire attaché à un processus ou à un binaire (`CAP_NET_BIND_SERVICE`, `CAP_SYS_ADMIN`). | Root dans un namespace utilisateur n'a pas les droits root de l'hôte. |
| LSM | Module de sécurité obligatoire (SELinux, AppArmor) qui ajoute une politique après les permissions POSIX. | Un `rwx` correct ne garantit pas l'accès si le LSM refuse. |
| Seccomp | Filtre d'appels système appliqué avant leur exécution. | Un appel interdit peut renvoyer `EPERM`, `ENOSYS` ou tuer le processus. |
| Namespace | Isolation d'une ressource globale : montages, PID, réseau, IPC, UTS, utilisateurs, cgroups. | Un namespace ne limite pas la consommation de ressources. |
| Cgroup v2 | Hiérarchie qui compte et plafonne CPU, mémoire, I/O, tâches. | Un cgroup contrôle le coût, pas ce que le processus voit. |
| `sudoers` | Politique qui autorise des commandes sous une autre identité. | Un joker ou un binaire éditable peut équivaloir à un accès root complet. |

### Schéma : contrôles successifs et isolation

```text
identite (UID/GID) --> capabilities --> LSM --> seccomp --> appel systeme
                         |               |          |
                    permitted/effective  politique  filtre

processus --> namespaces (ce qu'il voit : mnt, pid, net, user, ...)
          --> cgroup (ce qu'il consomme : cpu, memoire, io, pids)
          --> conteneur = processus + racine + isolation + limites
```

### Lecture pas à pas : cartographier puis réduire

1. Lancez `id`, `capsh --print` et `getpcaps $$` : distinguez les capabilities effectives de celles seulement permises.
2. Testez `unshare --user --map-root-user id` puis lisez `/proc/self/uid_map` : le `0` interne doit correspondre à votre UID réel sur l'hôte.
3. Créez un namespace réseau, activez `lo`, puis comparez `ip -br link` sur l'hôte et dans le namespace avec `ip netns exec`.
4. Auditez une règle `sudo` avec `sudo -l -U <utilisateur>` et `visudo -c` : vérifiez qu'aucun argument libre ne permet d'éditer un fichier ou d'ouvrir un shell.
5. Mesurez l'effet d'une limite cgroup avec `systemctl status`, `systemd-cgls` et les fichiers `memory.max`/`cpu.max` : une limite mémoire peut provoquer un `OOMKill` avant l'épuisement de l'hôte.

**Point de contrôle** : vous devez pouvoir dire, pour un processus donné, quels UID il voit, quelles capabilities il exerce, quels namespaces et cgroups il utilise, et quel contrôle LSM ou seccomp peut encore le bloquer.

Sur Linux, root n'est pas un simple booléen : c'est un UID avec des **capabilities** qui découpent ses pouvoirs (administrer le réseau, monter un système de fichiers, tracer un processus, etc.). Un processus peut être root sans posséder toutes les capabilities, et un processus non root peut en recevoir certaines. Les **LSM** (SELinux, AppArmor) ajoutent une politique obligatoire par dessus les permissions classiques. Réduire les privilèges consiste donc à baisser les UID, retirer les capabilities inutiles, restreindre `sudo` à des commandes précises et appliquer un profil LSM.

Un **namespace** isole ce qu'un processus voit : PID, réseau, montages, noms d'hôtes, IPC, utilisateurs. Un **cgroup** contrôle ce qu'il consomme : CPU, mémoire, I/O, nombre de processus. Les deux sont complémentaires et souvent confondus : un conteneur est un processus avec des namespaces, des cgroups, un système de fichiers et des capabilities limitées, pas une machine virtuelle. Les **user namespaces** permettent même de mapper un UID non privilégié de l'hôte vers root à l'intérieur du namespace, ce qui réduit le risque mais ne supprime pas les surfaces d'attaque du noyau.

`sudo` et la délégation doivent être pensés comme des contrats : qui peut lancer quoi, sous quelle identité, avec quelles variables d'environnement et quels fichiers ? Une règle `NOPASSWD: ALL` ou un binaire modifiable par l'utilisateur annulent la protection. Le module montre comment cartographier les privilèges réels d'un processus, d'un conteneur ou d'un utilisateur, puis comment les réduire sans casser le service.

## 2.1 Root n'est plus un booléen : UID, capabilities et LSM

Sur Linux, l'UID 0 contourne de nombreuses vérifications de permissions, mais les opérations sensibles sont découpées en **capabilities**. `CAP_NET_BIND_SERVICE` permet d'écouter sous le port 1024, `CAP_NET_RAW` d'ouvrir une socket brute (ping, tcpdump), `CAP_SYS_ADMIN` ouvre presque tout (montages, namespaces, administration système), `CAP_SYS_PTRACE` permet de lire la mémoire d'autres processus. Un processus root possède toutes les capabilities de son espace de noms ; un processus non root n'en possède aucune par défaut, sauf celles attachées à son binaire (`setcap`) ou héritées.

```bash
id
capsh --print
getpcaps $$
sudo getcap -r /usr/bin /usr/sbin /usr/local/bin 2>/dev/null | head -20
```

Évitez `CAP_SYS_ADMIN` : c'est un fourre-tout qui équivaut presque à root pour le noyau. Préférez des capabilities ciblées ou, mieux, un service qui n'en a pas besoin. `NoNewPrivileges=yes` empêche un processus d'obtenir de nouveaux privilèges via setuid, file capabilities ou `execve` ; c'est une barrière essentielle contre l'escalade.

Les **LSM** (Linux Security Modules) ajoutent un contrôle obligatoire au-delà des permissions POSIX : SELinux (contextes de sécurité, politiques de type `targeted`) et AppArmor (profils par chemin). Ils peuvent refuser une action autorisée par `rwx`. Vérifiez leur état avant de conclure qu'un fichier « devrait » être accessible :

```bash
cat /sys/kernel/security/lsm 2>/dev/null || cat /sys/module/apparmor/parameters/enabled 2>/dev/null
getenforce 2>/dev/null || aa-status 2>/dev/null | head
dmesg | grep -iE 'avc: denied|apparmor="DENIED"' | tail -20
```

`seccomp` filtre les appels système ; un profil peut interdire `mount`, `ptrace`, `bpf`, `kexec_load` ou limiter les arguments. Docker et systemd l'utilisent (`SystemCallFilter=`). Un binaire bloqué par seccomp reçoit souvent `EPERM` ou `SIGSYS` sans message applicatif clair : `strace` et les logs d'audit permettent de le confirmer.

### 2.1.1 Ensembles de capabilities et portée d'un filtre seccomp

Chaque processus manipule cinq ensembles : **permitted** (ce qu'il peut activer), **effective** (ce qui est vérifié à chaque appel), **inheritable** (ce qui traverse un `execve`), **bounding** (plafond jamais regagné) et **ambient** (conservé par un exécutable non privilégié). À l'exécution, le noyau combine ces ensembles avec les file capabilities en attribut étendu. Un serveur sur le port 443 sans root n'a pas besoin de setuid : `setcap cap_net_bind_service=+ep /usr/local/bin/srv` lui donne uniquement ce droit, et `CapabilityBoundingSet=` plafonne le reste. `capsh --decode=0000000000000400` décode les masques de `/proc/<pid>/status`.

Un filtre **seccomp** est un programme BPF attaché au processus, hérité par `fork()` et conservé à travers `execve()` selon l'option. Le mode `filter` renvoie `EPERM`, `ENOSYS` ou tue le processus (`SECCOMP_RET_KILL_PROCESS`), tandis que `strict` n'autorise que quatre appels. Le filtre s'applique avant l'appel système : bloquer `openat` casse une application même avec des permissions POSIX correctes, d'où un durcissement par étapes (`@system-service`, puis exclusion ciblée) testé dans les logs.

## 2.2 `sudo` et délégation : donner juste ce qu'il faut

`/etc/sudoers` et `/etc/sudoers.d/*` définissent qui peut exécuter quoi, en tant que qui. Une règle `user ALL=(ALL) NOPASSWD: ALL` est une clé root permanente. Préférez des commandes précises, sans édition de shell, et vérifiez toujours la syntaxe avec `visudo -c`.

```bash
sudo visudo -c
sudo -l -U deploy
sudo -u app id
```

Une règle `deploy ALL=(root) /usr/bin/systemctl restart mon-app.service` autorise uniquement ce redémarrage. Attention aux commandes qui lancent un shell ou un éditeur (`vim`, `less`, `find -exec`) : elles permettent souvent de s'échapper. Pour donner un droit réseau ciblé, une capability sur un binaire dédié peut être plus sûre qu'une règle sudo large.

### 2.2.1 Mécanique de sudo et pièges de correspondance

`sudo` retient la première règle correspondante ; les fichiers `/etc/sudoers.d/` inclus par `#includedir` doivent être en mode `0440` et sans point dans leur nom. `Defaults env_reset` et `secure_path` empêchent un `PATH` contrôlé par l'appelant de substituer un binaire. Un wildcard (`/usr/bin/systemctl *`) correspond aussi aux arguments : `systemctl edit`, `link` ou `set-property` peuvent écrire un fichier ou modifier des limites, donc équivaloir à root. Un éditeur ou un pager s'échappe par `:!sh`, un `find -exec` réexécute une commande arbitraire. `sudo -l -U <user>` et `journalctl -u sudo` donnent la carte réelle des privilèges ; `-k` invalide le timestamp mémorisé.

## 2.3 Namespaces : une vue privée du système

Un **namespace** isole une ressource globale du noyau. Les plus utilisés :

- `mnt` : points de montage et racine du système de fichiers ;
- `pid` : numérotation des processus (le premier processus du namespace a le PID 1) ;
- `net` : interfaces, routes, ports d'écoute, règles netfilter ;
- `user` : UID/GID vus dans le namespace, avec une table de correspondance vers l'hôte ;
- `ipc`, `uts`, `cgroup`, `time` : IPC System V/POSIX, hostname/domaine, vue des cgroups, horloges.

`unshare` crée des namespaces pour un processus ; `nsenter` entre dans ceux d'un processus existant ; `ip netns` simplifie les namespaces réseau nommés. Un conteneur n'est rien d'autre qu'un processus (ou quelques processus) avec des namespaces, des cgroups, des capabilities réduites et un système de fichiers racine.

```bash
unshare --user --map-root-user id
unshare --mount --pid --fork --mount-proc ps -ef
sudo unshare --net -- ip link
```

`unshare --user --map-root-user` crée un namespace utilisateur où l'appelant est root virtuel ; il faut que `kernel.unprivileged_userns_clone=1` soit actif (ou la politique équivalente de la distribution). Sans namespace utilisateur, il faut les privilèges réels. `nsenter -t <pid> -n -m -u -i -p` entre dans les namespaces d'un conteneur ou d'un processus ; avec `-n`, `ip addr` montre une autre pile réseau que celle de votre shell.

Pour les conteneurs, le runtime crée un espace root (overlayfs, bind mounts), un namespace PID, un namespace réseau avec `veth`, un cgroup et un profil seccomp/AppArmor. `podman unshare` ou `docker run --rm --privileged` modifient ces règles ; en production, refusez `--privileged`, `--pid=host`, `--network=host` sans justification.

### 2.3.1 Ce que voit réellement un processus isolé

`ip netns add` crée un namespace réseau et le conserve par un montage sous `/var/run/netns/<nom>` ; `ip netns exec` et `nsenter -n` le retrouvent ainsi, et `ip netns del` supprime le montage. Un namespace réseau neuf n'a qu'une `lo` `DOWN` : sans `ip link set lo up`, même `127.0.0.1` ne répond pas. Déplacer une extrémité `veth` par `ip link set <nom> netns <cible>` la fait disparaître de la source et change son `ifindex` vu dans la cible.

Dans un namespace utilisateur, `/proc/self/uid_map` s'écrit `ID_interne ID_externe longueur` : `0 1000 1` mappe l'UID 0 interne sur l'UID 1000 de l'hôte. Sans `newuidmap` ni plage subordonnée dans `/etc/subuid`, un utilisateur non privilégié ne mappe que son propre UID, et les capabilities obtenues ne valent que pour ce namespace (pas de montage arbitraire de l'hôte ni de modules noyau). Les montages se propagent en mode `shared`, `slave` ou `private` : un montage dans un namespace `shared` peut fuiter chez ses pairs lors d'un `pivot_root` de conteneur.

## 2.4 Cgroups v2 : compter et limiter les ressources

Les **cgroups** organisent les processus en hiérarchie et appliquent des contrôleurs : CPU, mémoire, I/O, PID, hugetlb, devices. Pour l'isolation, un namespace décrit *ce que le processus voit* ; un cgroup décrit *ce qu'il peut consommer*. `systemd` place chaque service dans un cgroup (`/sys/fs/cgroup/system.slice/<unité>.service`), ce qui permet `MemoryMax=`, `CPUQuota=`, `TasksMax=`, `IOWeight=`.

```bash
stat -fc %T /sys/fs/cgroup
systemd-cgls --no-pager | head -40
systemctl status mon-app.service --no-pager | head -20
cat /sys/fs/cgroup/system.slice/mon-app.service/memory.current
```

Les contrôleurs ne sont disponibles pour les enfants que si le parent les a activés dans `cgroup.subtree_control`. Un cgroup ne peut pas contenir de processus internes et être en même temps parent d'enfants avec contrôleurs : c'est la règle « no internal processes ». En cas de doute, vérifiez `cgroup.controllers` et `cgroup.subtree_control` avant de créer des sous-cgroupes. Le module Mémoire & cgroups du portail approfondit le contrôleur mémoire, PSI et l'OOM ; ici, retenez que l'isolation réelle combine namespaces, cgroups, capabilities, seccomp et LSM.

### 2.4.1 Lire les fichiers cgroup v2 et calculer une limite

En v2, `memory.max` et `memory.current` sont en octets, `memory.events` compte `oom_kill` et `high`, `pids.max` borne les tâches, et `cpu.max` s'écrit `quota période` : `50000 100000` autorise 50 ms de CPU par tranche de 100 ms, soit 0,5 cœur. `cpu.weight` règle le partage relatif et `io.max` le débit/IOPS par périphérique. `memory.pressure` et `cpu.pressure` exposent `some` et `full` sur 10/60/300 s : une pression `some` élevée signale une contention sans limite forcément atteinte.

Un cgroup est aussi une unité de comptabilité : `systemd` construit une hiérarchie `slice → scope/service` (`CPUAccounting=`, `MemoryAccounting=`, `IOAccounting=`). Un processus qui double-forke hors de son cgroup n'est plus compté, d'où `KillMode=` et les scopes transitoires (`systemd-run --scope`). Pour dimensionner `MemoryMax`, prenez le RSS sous charge, ajoutez cache de pages et tampons, puis laissez une marge ; `MemoryHigh` déclenche la réclamation avant que `MemoryMax` ne provoque l'OOM.

## 2.5 Atelier pratique : cartographier et réduire les privilèges

**Objectif** : lancer un processus isolé, l'inspecter et vérifier ce qu'il peut faire.

1. Créez un namespace utilisateur et vérifiez votre identité vue de l'intérieur :

```bash
unshare --user --map-root-user bash -c 'id; cat /proc/self/uid_map; cat /proc/self/gid_map'
```

2. Créez un namespace montage + PID, montez un `proc` privé et observez les processus :

```bash
unshare --user --map-root-user --mount --pid --fork bash -c \
  'mount -t proc proc /proc 2>/dev/null || true; ps -ef; ls /proc | grep -E "^[0-9]+$" | head'
```

Dans ce namespace, votre shell est PID 1 (ou un enfant proche) et ne voit pas les processus de l'hôte. Si `mount` échoue, le namespace montage n'a pas été créé avec les droits nécessaires ou le noyau interdit le montage de `proc` par un utilisateur non privilégié.

3. Créez deux namespaces réseau nommés et reliez-les par un `veth` (les commandes complètes sont dans le TP 3 du module 4) :

```bash
sudo ip netns add lab-a
sudo ip netns add lab-b
sudo ip netns exec lab-a ip link set lo up
sudo ip netns exec lab-b ip link set lo up
```

4. Inspectez les capabilities d'un service systemd et comparez avec le binaire :

```bash
systemctl show mon-app.service -p CapabilityBoundingSet -p NoNewPrivileges -p SystemCallFilter
getpcaps $(systemctl show -p MainPID --value mon-app.service)
```

5. Ajoutez `NoNewPrivileges=yes`, `CapabilityBoundingSet=`, `ProtectKernelTunables=yes`, `ProtectKernelModules=yes`, `RestrictNamespaces=yes`, `LockPersonality=yes`, `MemoryDenyWriteExecute=yes`, `SystemCallFilter=@system-service` dans un override `systemctl edit mon-app.service`, puis redémarrez. Vérifiez que le service fonctionne toujours ; si ce n'est pas le cas, lisez `journalctl` et ajustez uniquement ce qui est nécessaire.

6. Testez l'effet de `NoNewPrivileges` avec un binaire setuid dans un processus non privilégié, ou vérifiez qu'un shell lancé par le service ne peut pas monter un système de fichiers. Documentez les preuves.

**Critères de réussite** : vous savez expliquer la différence entre UID, capability et LSM ; vous avez créé au moins trois types de namespaces ; vous savez lire les capabilities effectives d'un processus et justifier chaque directive d'isolation activée.

## 2.6 Quiz

1. Pourquoi `CAP_SYS_ADMIN` est-il considéré comme dangereux ? Que peut faire un processus qui la possède ?
2. Quelle différence entre un namespace et un cgroup ?
3. Pourquoi `NoNewPrivileges=yes` complète-t-il `CapabilityBoundingSet=` ?
4. Comment un conteneur peut-il avoir l'air d'avoir un root interne sans être root sur l'hôte ?
5. Quels journaux et commandes utiliseriez-vous si AppArmor ou seccomp bloque silencieusement une opération ?

<details>
<summary>Réponses</summary>

1. Elle couvre l'administration système : montages, namespaces, chargement de modules, réglages noyau, BPF, etc. Un processus qui la possède peut souvent escalader jusqu'à root complet.
2. Le namespace isole la *visibilité* des ressources (montages, processus, réseau, UID) ; le cgroup organise les processus pour *compter et limiter* leur consommation (CPU, mémoire, I/O, PID).
3. Même sans capability, un processus pourrait exécuter un binaire setuid ou file-capability pour regagner des privilèges. `NoNewPrivileges=yes` empêche cette escalade.
4. Un namespace utilisateur mappe un UID non privilégié de l'hôte (par exemple 1000) sur l'UID 0 à l'intérieur du namespace ; les opérations sensibles restent limitées par le noyau et les capacités disponibles dans ce namespace.
5. `dmesg`, `journalctl -k`, les logs d'audit (`ausearch -m avc` pour SELinux), `strace -f -e trace=...` et les événements `seccomp` via `audit`/journal ; vérifiez aussi `SystemCallFilter=` et les profils LSM.

</details>

> **À retenir**
>
> - **UID, capabilities, seccomp et LSM** sont des couches complémentaires : root n'est pas un interrupteur unique.
> - **Namespaces = visibilité**, **cgroups = consommation** ; les conteneurs combinent les deux avec un système de fichiers racine.
> - **Réduire un service**, c'est mesurer ce qu'il utilise puis interdire le reste, avec des preuves avant/après.
<!-- DETAIL:FIN -->
