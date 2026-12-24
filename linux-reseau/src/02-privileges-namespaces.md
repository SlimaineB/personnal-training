# Module 2 — Privilèges, capabilities, namespaces et isolation

> **Objectifs**
>
> - Comprendre le modèle de privilèges Linux : UID/GID, `sudo`, capabilities, LSM et seccomp.
> - Créer et inspecter des namespaces de montage, PID, réseau, utilisateur et cgroup.
> - Expliquer comment `systemd`, Docker, containerd et Kubernetes composent ces briques.
> - Réduire les privilèges d'un processus et vérifier ce qu'il peut réellement faire.

**Durée** : 4 h · **Prérequis** : module 1, droits `sudo` sur une VM de test.

## 2.0 Comprendre les concepts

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

## 2.2 `sudo` et délégation : donner juste ce qu'il faut

`/etc/sudoers` et `/etc/sudoers.d/*` définissent qui peut exécuter quoi, en tant que qui. Une règle `user ALL=(ALL) NOPASSWD: ALL` est une clé root permanente. Préférez des commandes précises, sans édition de shell, et vérifiez toujours la syntaxe avec `visudo -c`.

```bash
sudo visudo -c
sudo -l -U deploy
sudo -u app id
```

Une règle `deploy ALL=(root) /usr/bin/systemctl restart mon-app.service` autorise uniquement ce redémarrage. Attention aux commandes qui lancent un shell ou un éditeur (`vim`, `less`, `find -exec`) : elles permettent souvent de s'échapper. Pour donner un droit réseau ciblé, une capability sur un binaire dédié peut être plus sûre qu'une règle sudo large.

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

## 2.4 Cgroups v2 : compter et limiter les ressources

Les **cgroups** organisent les processus en hiérarchie et appliquent des contrôleurs : CPU, mémoire, I/O, PID, hugetlb, devices. Pour l'isolation, un namespace décrit *ce que le processus voit* ; un cgroup décrit *ce qu'il peut consommer*. `systemd` place chaque service dans un cgroup (`/sys/fs/cgroup/system.slice/<unité>.service`), ce qui permet `MemoryMax=`, `CPUQuota=`, `TasksMax=`, `IOWeight=`.

```bash
stat -fc %T /sys/fs/cgroup
systemd-cgls --no-pager | head -40
systemctl status mon-app.service --no-pager | head -20
cat /sys/fs/cgroup/system.slice/mon-app.service/memory.current
```

Les contrôleurs ne sont disponibles pour les enfants que si le parent les a activés dans `cgroup.subtree_control`. Un cgroup ne peut pas contenir de processus internes et être en même temps parent d'enfants avec contrôleurs : c'est la règle « no internal processes ». En cas de doute, vérifiez `cgroup.controllers` et `cgroup.subtree_control` avant de créer des sous-cgroupes. Le module Mémoire & cgroups du portail approfondit le contrôleur mémoire, PSI et l'OOM ; ici, retenez que l'isolation réelle combine namespaces, cgroups, capabilities, seccomp et LSM.

## 2.5 Atelier pratique — cartographier et réduire les privilèges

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
