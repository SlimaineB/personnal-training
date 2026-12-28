# Avant-propos — mode d'emploi

Ce cours s'adresse aux **administrateurs Linux, SRE, DevOps, platform engineers, ingénieurs réseau et sécurité** qui veulent comprendre et exploiter un serveur Linux de bout en bout : système de fichiers, processus et `systemd`, privilèges et isolation, stockage et I/O, réseau du noyau, TCP/IP, DNS, TLS, filtrage, capture de paquets, performance et réponse à incident.

Le fil rouge : **un serveur est un système de ressources et de flux**. Un fichier est un inode et des pages ; un service est un processus, un cgroup et des descripteurs ; une connexion est une socket, des files et des états noyau ; un paquet traverse des interfaces, des tables de routage, des règles de filtrage et des files d'attente. Diagnostiquer, c'est observer chaque couche et relier une preuve à une hypothèse, pas empiler des commandes.

> **Avertissement**
> Les commandes de ce cours modifient des interfaces, des routes, des règles `nftables`, des montages, des services et des paramètres noyau. Travaillez sur une machine virtuelle ou un serveur de test jetable. Ne désactivez jamais un pare-feu, SELinux/AppArmor ou une politique d'audit sur une machine partagée sans autorisation. Vérifiez les versions de distribution, de noyau, de `systemd`, de `nftables`, d'OpenSSL et les noms d'interfaces avant d'adapter une commande.

**Durée** : environ 38 heures de contenu structuré, TP inclus (5 jours selon le rythme), plus 2 h d'examen blanc. **Niveau** : intermédiaire à avancé. **Prérequis** : ligne de commande Linux, notions d'adressage IP, goût pour l'investigation et la lecture des logs.

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **1 — Fichiers, permissions, processus et systemd** | Inodes, liens, descripteurs, permissions POSIX, ACL, umask, processus, signaux, `/proc`, unités systemd, journald | TP 1 : service durci, permissions et diagnostic d'un processus |
| **2 — Privilèges, capabilities, namespaces et isolation** | UID/GID, sudoers, capabilities, seccomp, LSM, namespaces mnt/pid/net/user, `unshare`, `nsenter`, cgroups v2 | Atelier : isoler un processus et cartographier ses privilèges |
| **3 — Stockage, systèmes de fichiers et I/O** | Périphériques bloc, partitions, LVM, ext4/XFS, `fstab`/systemd mount, `df`/`du`, inodes, swap/zram, page cache, `iostat`, `fio` | TP 2 : loop device, filesystem, montage persistant et I/O |
| **4 — Réseau Linux : interfaces, namespaces, veth, bridges et routes** | `ip`, netns, veth, bridge, IP forwarding, ARP/neigh, tables de routage, `rp_filter`, policy routing | TP 3 : construire un réseau virtuel avec namespaces et bridge |
| **5 — TCP/IP, sockets et diagnostic de flux** | Ethernet/IP/TCP, poignée de main, états `ss`, backlog, `TIME_WAIT`, buffers, congestion, MTU/MSS, `conntrack`, UDP/QUIC | TP 4 : serveur TCP, saturation contrôlée et capture |
| **6 — DNS, TLS et HTTP de bout en bout** | Résolveur, `resolv.conf`, `systemd-resolved`, `dig`, TTL, DNSSEC, TLS 1.3, chaîne de certification, SNI/ALPN, `curl`, HTTP/2 et HTTP/3 | Atelier : diagnostiquer une panne DNS, TLS et HTTP |
| **7 — Pare-feu, NAT, conntrack et nftables** | Modèle netfilter, hooks, tables et chaînes, `nftables`, NAT source/destination, port forwarding, zones, Docker/Kubernetes, logs et compteurs | TP 5 : filtrer et NATer un réseau de namespaces |
| **8 — Capture, traçage et analyse réseau** | `tcpdump`, filtres BPF, `tshark`, `mtr`, `tracepath`, `socat`, `ss`, `perf`/`bpftrace`, analyse de perte, latence et retransmissions | Atelier : réduire une panne réseau à une preuve |
| **9 — Performance réseau, tuning et exploitation** | NIC, offloads, ring buffers, IRQ/RPS/RFS, qdisc, buffers socket, sysctl, DNS cache, TLS, `NetworkManager`/`systemd-networkd`, métriques | Atelier : profil de performance et test de charge |
| **10 — Audit, observabilité et réponse à incident** | Collecte de preuves, journald, logs structurés, métriques, alertes, runbooks, durcissement, gestion des changements, postmortem | TP 6 : audit Linux/réseau et incident simulé |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie de sources primaires (C), un aide-mémoire de commandes (D) et les corrigés (E).

## Les principes directeurs

1. **Observer avant d'agir.** `ip -s link`, `ss -ti`, `nft list ruleset`, `journalctl` et une capture bornée valent mieux qu'une modification à l'aveugle. Notez l'état initial et la commande exacte.
2. **Une modification à la fois.** Changez une route, une règle ou un paramètre, testez, puis comparez. Sans point de retour, vous ne saurez jamais quelle action a produit l'effet.
3. **Le noyau est la source de vérité.** `ip`, `ss`, `nft`, `/proc` et `sysctl` décrivent l'état réel ; une interface graphique ou un fichier de configuration peut mentir jusqu'au prochain rechargement.
4. **Le moindre privilège est mesurable.** Comparsez les capabilities, les droits de fichiers, les namespaces et les règles de filtrage avec ce que le service utilise réellement.
5. **Les paquets se suivent de bout en bout.** Une panne peut venir de la résolution DNS, de la route, de `conntrack`, de la MTU, du pare-feu, du socket ou de l'application. Séparez chaque couche.
6. **La stabilité prime sur le réglage magique.** Un `sysctl` ou un buffer plus grand ne corrige pas une fuite, une boucle de routage ou une retransmission. Mesurez avant/après, documentez et prévoyez le retour arrière.
7. **La sécurité fait partie du diagnostic.** Un port fermé peut être normal ; un port ouvert peut être une compromission. Vérifiez les privilèges, les journaux, les règles et les accès avant de conclure.

# Module 1 — Fichiers, permissions, processus et systemd

> **Objectifs**
>
> - Relier chemins, inodes, descripteurs, permissions et espaces de noms de montage.
> - Lire et durcir les permissions POSIX, ACL, `umask`, bits spéciaux et attributs étendus.
> - Comprendre processus, signaux, sessions, `/proc`, limites et états `systemd`.
> - Écrire une unité `systemd` robuste, journaliser et diagnostiquer un service qui échoue.

**Durée** : 4 h · **Prérequis** : savoir se déplacer en shell et utiliser `grep`, `less`, `ps` · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : savoir naviguer dans l'arborescence, lire une sortie de `ls -l`, créer un utilisateur et observer un service avec `systemctl status` dans une VM de test.

| Terme | Définition | Piège fréquent |
|---|---|---|
| Inode | Métadonnées d'un fichier et pointeurs vers ses blocs ; l'inode ne contient pas le nom. | Un lien physique supplémentaire ne prend presque pas d'espace, mais empêche la libération des blocs. |
| Descripteur de fichier (`fd`) | Entrée de la table du processus désignant un objet ouvert (fichier, socket, tube). | Un fichier supprimé reste occupé tant qu'un `fd` le référence. |
| `umask` | Masque soustrait aux permissions demandées à la création. | Il ne peut pas ajouter le bit `x` à un fichier ordinaire. |
| ACL | Permissions supplémentaires par utilisateur ou groupe, plafonnées par un masque. | Le groupe propriétaire de base et les entrées nommées ne s'additionnent pas librement. |
| Namespace de montage | Vue privée de l'arbre des points de montage. | Votre shell et un service isolé par `systemd` ne voient pas forcément le même chemin. |
| Unité `systemd` | Objet déclaratif décrivant un service, son lancement, ses limites et son redémarrage. | `Restart=always` sans `RestartSec` peut créer une boucle agressive. |

### Schéma : du nom au processus qui tient le fichier

```text
nom de fichier + repertoire
        |
        v
entree de repertoire (dentry) --> inode --> blocs de donnees
                                      ^
                                      |
processus --> table des fd --> struct file --> descripteur ouvert
   fd 0/1/2 = stdin / stdout / stderr

systemd --> unite .service --> cgroup --> processus enfants
```

### Lecture pas à pas : observer avant de modifier

1. Comparez `stat /tmp/a`, `ls -li` et le compteur `Links` avant et après `ln /tmp/a /tmp/b` : les deux noms doivent afficher le même numéro d'inode.
2. Supprimez un nom pendant qu'un processus garde le descripteur ouvert, puis cherchez le fichier avec `lsof +L1` : reliez le lien affiché au processus propriétaire.
3. Tracez un chemin complet avec `namei -l /chemin/fichier` : lisez les droits de chaque répertoire parent avant d'accuser le fichier final.
4. Interprétez `ps -eo pid,ppid,stat,wchan:24,comm` puis `/proc/<pid>/fd` : un état `D` signale une attente d'I/O, pas un processus tuable immédiatement.
5. Pour un service, enchaînez `systemctl status`, `journalctl -u <unite> -n 50` et `systemctl show -p ExecMainStatus,Restart,RestartSec <unite>` avant de changer l'unité.

**Point de contrôle** : vous devez pouvoir expliquer pourquoi supprimer un nom ne libère pas toujours l'espace, pourquoi un répertoire sans `x` bloque un fichier pourtant lisible, et pourquoi un service voit parfois un autre chemin que votre shell.

Un fichier n'est pas son nom : le nom est une entrée dans un répertoire qui pointe vers un **inode**, et l'inode contient les métadonnées, les permissions et les pointeurs vers les blocs de données. Un **lien physique** est un second nom vers le même inode ; un **lien symbolique** est un fichier qui contient un chemin, donc une indirection qui peut devenir pendante. Un processus ouvert possède des **descripteurs de fichiers** qui désignent des objets (fichier, socket, pipe) indépendamment du nom : supprimer un fichier encore ouvert libère l'inode seulement quand le dernier descripteur est fermé. Ces distinctions expliquent les énigmes classiques de disque plein, de fichiers « disparus » et de permissions.

Les permissions POSIX combinent utilisateur, groupe et autres, avec des bits spéciaux (`setuid`, `setgid`, sticky). Les **ACL** ajoutent des permissions fines pour des utilisateurs ou groupes supplémentaires, et l'**umask** détermine les permissions par défaut des fichiers créés. Un processus hérite de l'identité et des descripteurs de son parent ; les **signaux** sont des notifications asynchrones, et les **sessions**/groupes de processus organisent le contrôle du terminal et des jobs.

**systemd** modélise les services comme des unités avec des dépendances, des redémarrages, des limites et des journaux. Comprendre le cycle de vie d'un service (unités, `ExecStart`, `Restart`, cgroup, `journal`) permet de diagnostiquer un service mort, un redémarrage en boucle ou un processus orphelin. Le module relie ces mécanismes aux commandes d'observation et aux pièges de permissions, de descripteurs et de signaux.

## 1.1 Le fichier n'est pas le nom : inode, liens et descripteurs

Un nom de fichier pointe vers une entrée de répertoire qui référence un **inode**. L'inode contient les métadonnées (type, propriétaire, groupe, permissions, taille, dates, blocs) et les pointeurs vers les données ; le nom n'est qu'un chemin d'accès. Deux noms peuvent pointer vers le même inode (lien physique), alors qu'un lien symbolique est un fichier distinct contenant un chemin texte.

```bash
stat /etc/passwd
ls -li /etc/passwd /etc/hosts
df -i /var
```

Le nombre de liens (`Links`) d'un répertoire vaut au moins 2 (`.` et le nom du parent), et chaque sous-répertoire en ajoute un. Supprimer un fichier ouvert ne libère pas ses blocs tant qu'un processus garde un descripteur vers l'inode : c'est la cause classique d'un disque « plein » alors que `df` ne montre rien de bizarre et que `lsof +L1` révèle un fichier supprimé encore ouvert.

```bash
lsof +L1
ls -l /proc/$$/fd | head
```

Un descripteur de fichier (`fd`) est un entier par processus qui désigne un objet ouvert : fichier, socket, pipe, terminal, timer, éventuellement inotify. Les entrées standard sont `0` (stdin), `1` (stdout), `2` (stderr). Rediriger `2>&1` relie stderr au même objet que stdout ; `exec 3>fichier` ouvre un descripteur explicite utilisable plus loin. En diagnostic, `ls -l /proc/<pid>/fd` et `cat /proc/<pid>/fdinfo/<n>` montrent ce que le processus tient réellement.

Les montages forment un arbre de noms par **namespace de montage**. `findmnt --target /chemin` indique le système de fichiers et les options effectives. Un service lancé avec `ProtectSystem=strict` ou `PrivateTmp=yes` peut voir une arborescence différente de la vôtre : ne concluez pas d'un `ls` dans votre shell à ce que voit le service.

### 1.1.1 Résolution d'un chemin et cycle de vie d'un inode

Quand une application ouvre `/var/lib/app/etat.txt`, le noyau avance composant par composant depuis la racine, vérifie le bit `x` sur chaque répertoire traversé et consulte les caches de dentries puis d'inodes. Un parent non traversable renvoie `EACCES` même si le fichier final est en `0666` ; `namei -l /var/lib/app/etat.txt` montre cette chaîne de contrôles. À l'ouverture, le noyau alloue un `struct file` et un numéro dans la table de descripteurs.

Un lien physique ajoute une entrée de répertoire vers le même inode et incrémente son compteur de liens ; le noyau libère l'inode et ses blocs seulement lorsque ce compteur est nul **et** qu'aucun descripteur ne le référence, d'où les inodes orphelins comptés par `df`. Un lien symbolique possède son propre inode et stocke le chemin cible : sa résolution peut échouer en `ENOENT` ou en boucle (`ELOOP`, 40 traversées usuelles). Un inode ext4 occupe environ 256 octets : un million de fichiers vides épuise surtout les inodes.

```bash
touch /tmp/a
stat -c 'inode=%i liens=%h nom=%n' /tmp/a
ln /tmp/a /tmp/b
stat -c 'inode=%i liens=%h nom=%n' /tmp/a /tmp/b
rm /tmp/a && stat -c 'inode=%i liens=%h nom=%n' /tmp/b
```

## 1.2 Permissions POSIX, ACL, umask et bits spéciaux

Les neuf bits `rwx` s'appliquent à l'utilisateur propriétaire (`u`), au groupe propriétaire (`g`) et aux autres (`o`). Un répertoire a besoin de `x` pour être traversé, de `r` pour lister les noms et de `w` pour créer/supprimer des entrées — supprimer un fichier dépend des droits sur le répertoire, pas du fichier lui-même.

```bash
umask 027
touch /tmp/demo && ls -l /tmp/demo
chmod 640 /tmp/demo
setfacl -m u:nobody:r-- /tmp/demo
getfacl /tmp/demo
```

Le masque `umask` retire des bits des permissions demandées à la création ; les ACL permettent d'ajouter des utilisateurs ou groupes sans écraser les bits POSIX. Les bits spéciaux sont :

- **setuid** (`4000`) : un exécutable s'exécute avec l'UID du propriétaire (exemple `passwd`) ; dangereux sur un binaire modifiable ;
- **setgid** (`2000`) : sur un exécutable, GID du fichier ; sur un répertoire, les nouveaux fichiers héritent du groupe du répertoire ;
- **sticky** (`1000`) : sur un répertoire, seul le propriétaire du fichier (ou du répertoire) peut le supprimer, comme `/tmp`.

```bash
find / -xdev -perm -4000 -type f 2>/dev/null
find / -xdev -perm -2000 -type f 2>/dev/null
getcap -r / 2>/dev/null | head
```

Les **capabilities** découpent les pouvoirs de root ; un binaire setuid-root qui n'a besoin que de `CAP_NET_BIND_SERVICE` ou `CAP_NET_RAW` devrait utiliser une capability plutôt que setuid. Les attributs étendus (`chattr`, `getfattr`) ajoutent des comportements comme `immutable` (`+i`) ou `append-only` (`+a`) ; ils peuvent bloquer une écriture même pour root.

**Pièges** : un répertoire en `777` permet à n'importe qui de remplacer un fichier exécuté par un service ; un script setuid est ignoré sur la plupart des noyaux (le bit est sans effet pour les interpréteurs) ; `chmod -R` sur un mauvais chemin peut casser les permissions de tout un système. Testez avec `namei -l /chemin/complet` pour voir chaque composant et ses droits.

### 1.2.1 Ordre d'évaluation, umask et masque ACL

Le noyau n'évalue pas les trois classes simultanément : si l'UID effectif est le propriétaire, seuls les bits `u` s'appliquent, même si le groupe ou « autres » accorde davantage ; sinon il teste l'appartenance au groupe (groupes supplémentaires compris), puis les bits `o`. Root outrepasse lecture et écriture, mais l'exécution d'un fichier exige encore un bit `x`. `namei -l` reproduit cette logique et montre les ACL : une entrée nommée s'intercale avant le groupe de base et un **mask** plafonne ses droits effectifs.

À la création, le noyau part de `0666` (fichier) ou `0777` (répertoire) et applique `mode & ~umask` : avec `027`, on obtient `0640` et `0750`. Aucun umask n'ajoute `x` à un fichier ordinaire. Une ACL par défaut (`setfacl -d -m g:ops:rw- /srv/data`) est recopiée avec son masque dans chaque nouvel enfant. Enfin, le setuid n'est honoré que hors montage `nosuid`, et `chattr +i` bloque les écritures root mais reste retirable avec `CAP_LINUX_IMMUTABLE` : c'est une protection contre l'erreur, pas contre un attaquant root.

## 1.3 Processus, signaux, sessions et limites

Un processus est un espace d'adressage, des descripteurs, un contexte de sécurité et un parent. Le noyau expose son état dans `/proc/<pid>` : `status` (UID, GID, threads, limites), `cmdline`, `environ`, `fd`, `maps`, `cgroup`, `limits`. `ps` et `top` agrègent ces informations ; `pidstat` et `perf` ajoutent le temps et les événements.

```bash
ps -eo pid,ppid,user,stat,wchan:24,comm,args | head -30
cat /proc/$$/limits
pgrep -a -u "$USER" ssh
pstree -ap | head -40
```

Les **signaux** sont des notifications : `SIGTERM` (15) demande un arrêt propre, `SIGKILL` (9) tue sans permettre de nettoyage, `SIGHUP` (1) est souvent utilisé pour recharger une configuration, `SIGUSR1/2` sont libres. Un processus peut ignorer `SIGTERM` ou être bloqué en `D` (attente I/O non interruptible) ; `kill -9` ne libère pas un processus en `D` et peut laisser des fichiers temporaires ou des verrous. Préférez toujours `SIGTERM`, attendez, puis escaladez.

Les **limites** (`ulimit`, `prlimit`, `/etc/security/limits.conf`, unités systemd) encadrent descripteurs, mémoire verrouillée, processus, taille de fichier. Un service qui échoue avec `Too many open files` a une limite `nofile` trop basse ou une fuite de descripteurs ; ne l'augmentez qu'après avoir confirmé la fuite.

Les **sessions** et terminaux expliquent la propagation du signal : fermer un terminal envoie `SIGHUP` aux tâches non détachées, d'où l'usage de `nohup`, `setsid` ou, mieux, de `systemd`. `systemd` place chaque service dans un cgroup, suit son processus principal, collecte ses logs et peut le redémarrer.

### 1.3.1 États d'un processus, threads et récupération des enfants

La colonne `STAT` de `ps` encode l'état réel : `R` runnable, `S` sommeil interruptible (réseau, minuteur), `D` attente d'I/O non interruptible, `Z` zombie, `T` arrêté, `I` thread noyau oisif. Un processus en `D` ne traite aucun signal tant que l'appel I/O n'a pas rendu la main : `kill -9` semble alors sans effet, et un stockage bloqué fige tous les processus qui l'attendent. Un zombie a libéré sa mémoire mais garde son `task_struct` et son PID jusqu'au `wait()` du parent ; un orphelin est réparenté vers PID 1, qui doit le récolter sinon la table des PIDs s'épuise.

Un thread partage espace d'adressage et descripteurs (`clone()` avec `CLONE_VM`, `CLONE_FS`, `CLONE_FILES`) mais possède son propre `task_struct`, son TID et sa pile noyau, visibles dans `/proc/<pid>/task/<tid>` ; le `pid` de `ps` est le TGID. Côté signaux, chaque tâche tient un ensemble bloqué, un ensemble en attente et une disposition (`SIG_DFL`, `SIG_IGN`, handler). `SIGKILL` et `SIGSTOP` ne sont pas interceptables ; `SIGHUP`, `SIGINT` et `SIGTERM` le sont. `fork()` hérite des dispositions, `execve()` remet les handlers au défaut sauf les signaux ignorés.

## 1.4 Unités systemd et journalisation

Une unité de service décrit comment lancer un programme, ses dépendances, son utilisateur, ses limites et son isolation. Le mode le plus sûr est un processus **au premier plan** qui écrit sur stdout/stderr : `systemd` capture ces flux dans `journald`, redémarre selon `Restart=` et arrête avec `SIGTERM`.

```ini
[Unit]
Description=Exemple de service durci
After=network-online.target
Wants=network-online.target

[Service]
Type=exec
User=app
Group=app
ExecStart=/usr/local/bin/mon-app --config /etc/mon-app/config.toml
Restart=on-failure
RestartSec=2s
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
ReadWritePaths=/var/lib/mon-app
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
RestrictNamespaces=yes
LockPersonality=yes
MemoryDenyWriteExecute=yes
CapabilityBoundingSet=
AmbientCapabilities=

[Install]
WantedBy=multi-user.target
```

Ce service s'exécute avec un utilisateur non privilégié, un `/tmp` privé, un système de fichiers en lecture seule sauf `/var/lib/mon-app`, sans possibilité de charger des modules ou de créer des namespaces. `ProtectSystem=strict` rend `/usr`, `/boot` et `/etc` en lecture seule ; toute écriture nécessaire doit être déclarée dans `ReadWritePaths=`. `Type=exec` vérifie que l'exécutable existe avant de réussir le démarrage ; `Type=simple` convient aussi pour un processus au premier plan, `Type=notify` si l'application implémente `sd_notify`.

```bash
systemd-analyze verify /etc/systemd/system/mon-app.service
sudo systemctl daemon-reload
sudo systemctl enable --now mon-app.service
systemctl status mon-app.service --no-pager
journalctl -u mon-app.service -b --no-pager -n 100
journalctl -u mon-app.service -f
```

**Méthode de diagnostic d'un service** :

1. `systemctl status` : état, code de sortie, dernier signal, extrait de logs.
2. `journalctl -u <unité> -b` : logs de ce boot ; `-p warning` filtre par sévérité ; `-o json-pretty` pour les champs structurés.
3. `systemd-analyze verify` et `systemctl cat` : erreurs de syntaxe, chemins, dépendances, overrides.
4. `systemd-analyze security <unité>` : score et directives manquantes.
5. `ps -o pid,user,stat,wchan,args -p $(systemctl show -p MainPID --value <unité>)`, `ls /proc/<pid>/fd`, `strace -p <pid>` si nécessaire.
6. `systemctl show <unité> -p ExecMainStatus -p Result -p ExecMainCode` : résultat normalisé.

Pour un override local, utilisez `systemctl edit <unité>` qui crée `/etc/systemd/system/<unité>.d/override.conf` ; ne modifiez pas les fichiers fournis par le paquet. Après modification, `daemon-reload` puis `restart`.

### 1.4.1 Démarrage, redémarrage et lecture du journal

`Type=simple` considère le service démarré dès `fork()`/`exec()` ; `Type=exec` attend le chargement de l'exécutable et détecte un chemin invalide ; `Type=notify` attend `READY=1` via `sd_notify` et distingue démarrage et disponibilité. Avec `Type=simple`, un service qui meurt 50 ms après le lancement peut sembler actif le temps d'un cycle.

`Restart=on-failure` redémarre sur code non nul, signal ou timeout, pas sur un arrêt propre ; `Restart=always` redémarre même après `systemctl stop`. `StartLimitIntervalSec=` et `StartLimitBurst=` (5 départs en 10 s par défaut selon la version) amortissent les boucles : au-delà, l'unité passe en `failed` avec `Result=start-limit-hit`. `systemctl show` expose `ExecMainStatus`, `ExecMainCode` et `Result` : un code 1 est une erreur applicative, 137 (`128+9`) un `SIGKILL`, 143 (`128+15`) un `SIGTERM`. `RestartSec=2s` évite de saturer CPU et journaux pendant un crash en boucle.

Journald indexe les entrées par champs (`_PID`, `_COMM`, `_SYSTEMD_UNIT`, `_BOOT_ID`, `PRIORITY`, `SYSLOG_IDENTIFIER`) : `_PID=1234` retrouve un processus même après redémarrage de l'unité, `-b` filtre le boot courant. Sans `Storage=persistent`, le journal volatil dans `/run/log/journal` disparaît au reboot. Les directives de durcissement ont des effets précis : `PrivateTmp=yes` monte un `/tmp` privé par namespace, `ProtectSystem=strict` remonte le système en lecture seule, `NoNewPrivileges=yes` pose `PR_SET_NO_NEW_PRIVS`, `MemoryDenyWriteExecute=yes` interdit via seccomp les pages écrites et exécutées.

## 1.5 TP 1 — Service durci, permissions et diagnostic d'un processus

**Objectif** : créer un service non privilégié, lui donner juste les droits nécessaires, le lancer avec `systemd`, puis diagnostiquer un échec volontaire.

1. Créez l'utilisateur système et l'arborescence :

```bash
sudo useradd --system --no-create-home --shell /usr/sbin/nologin app
sudo install -d -o app -g app -m 0750 /var/lib/mon-app /etc/mon-app
sudo install -d -o root -g root -m 0755 /usr/local/lib/mon-app
```

2. Écrivez un petit service Python qui écrit un fichier dans son répertoire de données et répond à `SIGTERM` :

```python
#!/usr/bin/env python3
import os
import signal
import time
from pathlib import Path

stop = False

def handler(signum, frame):
    global stop
    stop = True

signal.signal(signal.SIGTERM, handler)
path = Path("/var/lib/mon-app/etat.txt")
i = 0
while not stop:
    path.write_text(f"ticks={i}\n")
    i += 1
    time.sleep(1)
```

Installez-le avec `sudo install -o root -g root -m 0755 script.py /usr/local/lib/mon-app/app.py`, puis créez `/etc/systemd/system/mon-app.service` avec la configuration de la section 1.4 adaptée à `ExecStart=/usr/bin/python3 /usr/local/lib/mon-app/app.py`. Vérifiez avec `systemd-analyze verify`, démarrez, consultez `status` et `journalctl`. Prouvez que le processus tourne en `app`, que `/var/lib/mon-app/etat.txt` est mis à jour et que `kill -TERM <MainPID>` arrête proprement le service.

3. **Panne 1 — permissions**. Retirez le droit d'écriture sur `/var/lib/mon-app` (`sudo chmod 0550 /var/lib/mon-app`) et redémarrez. Relevez le message dans `journalctl`, corrigez avec `chmod 0750`, redémarrez. Expliquez pourquoi le service a échoué côté application et non côté systemd.

4. **Panne 2 — chemin protégé**. Ajoutez `ProtectSystem=strict` et essayez d'écrire dans `/etc/mon-app/etat.txt` ; observez `Read-only file system`. Déplacez la donnée dans `/var/lib/mon-app` ou ajoutez `ReadWritePaths=/etc/mon-app` en justifiant le risque. Comparez `systemd-analyze security mon-app.service` avant/après.

5. **Panne 3 — descripteurs**. Ajoutez temporairement un `ulimit -n 16` via `LimitNOFILE=16` et faites ouvrir 32 fichiers au service ; observez l'erreur. Revenez à une valeur raisonnable et expliquez pourquoi augmenter la limite sans corriger la fuite est une mauvaise réponse.

6. **Observation**. Pendant que le service tourne, relevez son cgroup, ses descripteurs, ses limites et ses threads :

```bash
PID=$(systemctl show -p MainPID --value mon-app.service)
cat /proc/$PID/cgroup
ls -l /proc/$PID/fd
cat /proc/$PID/limits
ps -T -p $PID -o pid,tid,stat,wchan:24,comm
```

**Critères de réussite** : le service démarre sans root, écrit uniquement dans son répertoire autorisé, s'arrête proprement sur `SIGTERM`, et vous savez expliquer chaque échec avec une preuve issue de `journalctl` ou `/proc`. Vous avez identifié au moins une directive d'isolation qui réduit la surface d'attaque sans casser le service.

## 1.6 Quiz

1. Pourquoi supprimer un gros fichier peut-il ne pas libérer d'espace disque ? Quelle commande le montre ?
2. Quelle différence entre un lien physique et un lien symbolique vis-à-vis des inodes et des permissions ?
3. Pourquoi `chmod 777` sur un répertoire de données est-il dangereux même si les fichiers ont des permissions restrictives ?
4. Que faire avant `kill -9` et pourquoi `SIGKILL` peut-il aggraver un incident ?
5. Pourquoi `ProtectSystem=strict` nécessite-t-il souvent `ReadWritePaths=` ?
6. Quelles commandes utiliseriez-vous pour comprendre pourquoi un service `systemd` redémarre en boucle ?

<details>
<summary>Réponses</summary>

1. Parce qu'un processus garde un descripteur ouvert vers l'inode : les blocs restent alloués jusqu'à la fermeture. `lsof +L1` liste ces fichiers supprimés encore ouverts.
2. Un lien physique partage le même inode et les mêmes métadonnées ; un lien symbolique est un fichier séparé qui contient un chemin et possède ses propres permissions. Supprimer la cible d'un lien symbolique le casse.
3. Parce que supprimer ou renommer une entrée dépend des droits sur le répertoire : un utilisateur peut remplacer un fichier légitime par un autre et perturber le service.
4. Envoyer d'abord `SIGTERM`, attendre un délai raisonnable, vérifier les logs et l'état du processus. `SIGKILL` empêche le nettoyage des fichiers temporaires, verrous, connexions et tampons ; le processus peut de plus rester bloqué en `D` et ignorer le signal.
5. Parce que `ProtectSystem=strict` monte `/usr`, `/boot`, `/etc` et le reste en lecture seule ; `ReadWritePaths=` rouvre explicitement uniquement les chemins nécessaires, ce qui limite les dégâts en cas de compromission.
6. `systemctl status`, `journalctl -u <unité> -b`, `systemctl cat`, `systemd-analyze verify`, `systemctl show -p Result -p ExecMainStatus`, puis lecture de `/proc/<MainPID>` et `strace` si le processus meurt trop vite.

</details>

> **À retenir**
>
> - **Nom ≠ inode ≠ descripteur** : un fichier supprimé peut rester ouvert ; un répertoire `777` permet de substituer des entrées.
> - **Les privilèges se réduisent** avec `systemd`, utilisateur dédié, capabilities et chemins en lecture seule ; testez avec `systemd-analyze security`.
> - **`systemd` + `journald`** donnent l'état, le code de sortie et les logs ; diagnostiquez avant de redémarrer en boucle.

# Module 2 — Privilèges, capabilities, namespaces et isolation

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

# Module 3 — Stockage, systèmes de fichiers et I/O

> **Objectifs**
>
> - Relire les périphériques bloc, partitions, LVM, systèmes de fichiers et points de montage.
> - Distinguer espace utilisé, espace réservé, inodes, fichiers supprimés ouverts et sparse files.
> - Comprendre le chemin d'une écriture : page cache, writeback, `fsync`, `O_DIRECT`, files d'attente.
> - Montrer un disque de façon persistante et propre avec `fstab` ou une unité `systemd.mount`.
> - Mesurer les I/O avec `iostat`, `vmstat`, `iotop`, `fio` et diagnostiquer un disque saturé.

**Durée** : 3 h 30 · **Prérequis** : module 1 · **TP associé** : TP 2.

## 3.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : module 1, commandes `df`, `du`, `mount` et notions de fichiers et de processus.

| Terme | Définition | Piège fréquent |
|---|---|---|
| Périphérique bloc | Objet `/dev/...` exposant des blocs adressables. | Un disque peut être utilisé par LVM, RAID, chiffrement ou loop avant le système de fichiers. |
| Système de fichiers | Structure qui organise les blocs en fichiers, répertoires, inodes et métadonnées. | Formater détruit les données ; vérifiez toujours `lsblk` et `findmnt`. |
| Page cache | Mémoire noyau contenant les pages de fichiers récemment lues ou écrites. | `write()` réussi ne signifie pas que les données sont durables sur disque. |
| Writeback | Écriture différée des pages sales vers le stockage. | Un crash avant le writeback perd les données non synchronisées. |
| `fsync` / `fdatasync` | Barrière qui force l'écriture des données et, selon l'appel, des métadonnées. | `sync` n'ordonne pas une transaction applicative et ne remplace pas `fsync`. |
| Fichier sparse | Fichier de grande taille logique dont les blocs non écrits ne sont pas alloués. | `ls -l` montre la taille logique, `du` montre les blocs réels. |
| IOPS / profondeur de file | Débit de requêtes et nombre de requêtes simultanées dans le dispositif. | Comparer des IOPS sans taille de requête ni latence donne une vision fausse. |

### Schéma : chemin d'une écriture et points de durabilité

```text
application
    |
    | write()  -> copie dans le page cache, retour rapide
    v
page cache (pages dirty) --writeback--> filesystem --> bloc device --> disque
    |
    | fsync()/fdatasync() : attend les donnees et metadonnees requises
    v
durabilite pour ce fichier (si le cache materiel est conforme)

fsync != sauvegarde != replication != transaction applicative
```

### Lecture pas à pas : diagnostiquer espace, I/O et durabilité

1. Établissez la topologie avec `lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL`, `blkid` et `findmnt --real` avant toute opération de montage.
2. Comparez `df -h`, `df -i` et `du -xhd1 /var` : cherchez d'abord les inodes épuisés, les montages cachés et les fichiers supprimés avec `lsof +L1`.
3. Interprétez un fichier creux avec `du -h` et `du -h --apparent-size` : l'écart mesure les blocs réellement alloués, pas une erreur de comptabilité.
4. Suivez une écriture dans `/proc/meminfo` (`Dirty`, `Writeback`) puis testez le coût de `fsync` sur un petit fichier en laboratoire : ne videz jamais `drop_caches` en production.
5. Mesurez les I/O avec `iostat -x 1`, `vmstat 1` et, si disponible, `fio` : lisez latence, `%util`, taille de file et débit ensemble avant de conclure à un disque saturé.
6. Pour le TP, contrôlez l'entrée `fstab` par UUID, testez `mount -a` et vérifiez que les options (`noatime`, `nosuid`, `nodev`, `noexec`) correspondent au besoin.

**Point de contrôle** : vous devez pouvoir distinguer un disque plein d'un épuisement d'inodes, expliquer pourquoi un fichier supprimé occupe encore de l'espace, et dire à quel moment une écriture devient durable.

Un **périphérique bloc** expose des blocs adressables ; un **système de fichiers** organise ces blocs en fichiers, répertoires, inodes et métadonnées. Entre les deux, il peut y avoir du RAID, du LVM, du chiffrement, du cache ou un loop device. **Monter** un système de fichiers consiste à l'attacher à un point de montage de l'arborescence ; les options de montage (`ro`, `noatime`, `nosuid`, `nodev`, `noexec`, tailles de journal) changent le comportement et la sécurité. Un système de fichiers monté « sale » ou non démonté proprement peut nécessiter une vérification avant d'être utilisé.

Le chemin d'une écriture passe par le **page cache**, puis par le **writeback** vers le stockage. `fsync`/`fdatasync` forcent la durabilité ; `sync` vide les tampons ; un crash avant le writeback peut perdre des données si l'application n'a pas synchronisé ce qu'elle considérait comme durable. Les fichiers **sparse** réservent de l'espace logique sans allouer tous les blocs physiques ; les **inodes** peuvent manquer avant l'espace disque, et un fichier supprimé mais encore ouvert continue d'occuper de l'espace.

Les I/O se mesurent avec la latence, le débit, les IOPS, la taille des requêtes, la profondeur de file et l'utilisation du stockage. `iostat`, `vmstat`, `iotop`, `/proc/diskstats` et `blktrace`/`bpftrace` donnent des vues complémentaires. Le module apprend à distinguer un problème de capacité, de fragmentation, de saturation, de journalisation ou de latence applicative, et à choisir les options de montage et de système de fichiers en fonction du besoin réel.

## 3.1 Du périphérique bloc au système de fichiers

Un disque est exposé comme un périphérique bloc (`/dev/sda`, `/dev/nvme0n1`, `/dev/vda`), découpé éventuellement en partitions ou utilisé via LVM (`/dev/mapper/vg-lv`). Le noyau voit des **secteurs** ; le système de fichiers organise des blocs et des inodes. Un point de montage attache ce système de fichiers à l'arbre des noms.

```bash
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL
blkid
findmnt --real
cat /proc/partitions
ls -l /dev/disk/by-uuid/ /dev/disk/by-id/ | head -20
```

`lsblk` montre l'empilement (disque → partition → LVM → montage) ; `lsblk -f` affiche les UUID et types de systèmes de fichiers. Utilisez les **UUID** ou les labels dans `/etc/fstab`, jamais `/dev/sdX` qui peut changer d'ordre au redémarrage. `findmnt --real` masque les montages virtuels (`proc`, `sysfs`, `cgroup2`).

On distingue les **systèmes de fichiers** : ext4 (stable, journalisation, réservation de blocs pour root, `fsck` après crash), XFS (journalisation, bon pour gros volumes, `xfs_repair`, pas de réduction), Btrfs/ZFS (snapshots, checksums, sous-volumes), tmpfs (RAM), overlay (conteneurs). Le choix dépend des besoins de snapshot, de croissance, de réparation et de performances ; ne formatez jamais un périphérique sans avoir vérifié `lsblk` et le point de montage.

### 3.1.1 Du disque aux blocs : secteurs, partitions et mapping

Un disque est adressé en unités logiques (`LBA`), souvent 512 octets annoncés ou 4096 octets physiques (512e/4Kn). Une table de partitions (MBR limitée à 2 TiB, GPT au-delà) découpe cette plage, alignée en général sur 1 MiB. Le système de fichiers raisonne en blocs, typiquement 4096 octets : une écriture de 100 octets provoque une lecture-modification-écriture d'un bloc complet, plus l'inode et le journal. `blockdev --getss /dev/sda` et `dumpe2fs -h` montrent ces tailles effectives.

Au-dessus, LVM crée un périphérique virtuel via `device-mapper` : les extents physiques (`PE`, souvent 4 MiB) sont assemblés en extents logiques et chaque bio est traduit vers le disque réel. `lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS` montre l'empilement : identifiez le niveau où se situe la limite avant d'agrandir.

## 3.2 Espace, inodes, fichiers supprimés et sparse files

`df -h` compte les blocs du système de fichiers ; `du` additionne la taille des fichiers visibles. Un écart important s'explique par :

- des fichiers supprimés encore ouverts (`lsof +L1`) ;
- des montages cachés sous un répertoire non vide ;
- des inodes épuisés alors qu'il reste de l'espace (`df -i`) ;
- des blocs réservés à root (`tune2fs -m`, défaut 5 % sur ext4) ;
- des sparse files, qui ont une taille apparente grande mais peu de blocs réels (`du` vs `ls -s`).

```bash
df -h; df -i
du -xhd1 /var 2>/dev/null | sort -h | tail -15
find /var -xdev -type f -size +500M -printf '%s %p\n' 2>/dev/null | sort -n | tail
lsof +L1
du -h --apparent-size /tmp/sparse; du -h /tmp/sparse
```

`fallocate -l 10G /tmp/fichier` alloue réellement les blocs ; `truncate -s 10G` crée un fichier creux sans écrire les données. Les journaux applicatifs et snapshots sont des sources classiques de croissance ; `logrotate`, la rétention et les quotas (`quota`, `xfs_quota`, `systemd` `RuntimeMaxUse`) bornent l'espace.

**Piège du montage caché** : si `/mnt/data` contient déjà des fichiers et qu'on monte un disque par-dessus, `du /mnt/data` après montage ne voit plus les fichiers d'origine. Démontez ou vérifiez avec `mount --bind` avant de conclure à une disparition.

### 3.2.1 Chiffrer les écarts et l'épuisement des inodes

Un ext4 de 100 GiB avec la réservation root par défaut à 5 % réserve 5 GiB : `df` affiche environ 95 GiB utilisables et calcule le taux non-root sur cette base. La réservation protège les écritures système et la fragmentation ; `tune2fs -m 1` la réduit consciemment sur un volume de données. Un écart `df`/`du` sans fichier supprimé ouvert peut venir du journal ext4, de snapshots ou de fichiers alloués invisibles.

L'épuisement des **inodes** est indépendant de l'espace : ext4 répartit environ un inode par 16 Kio au formatage, soit pour 100 GiB environ 6,5 millions d'inodes occupant ~1,6 Gio à 256 octets. Des millions de fichiers de 0 octet laissent `df -h` calme mais `df -i` à 100 % ; XFS alloue les inodes dynamiquement mais consomme alors de l'espace. Pour un fichier creux, `du -h` mesure les blocs réels tandis que `du --apparent-size` et `ls -l` montrent la taille logique : `truncate -s 10G` n'alloue rien jusqu'à l'écriture.

## 3.3 Le chemin d'une écriture : page cache, writeback, sync

Par défaut, `write()` copie les données dans le **page cache** et rend la main avant que les données soient sur le disque. Le noyau écrit ensuite les pages sales (`dirty`) vers le périphérique via le **writeback** (`pdflush` historique, aujourd'hui `kworker`), selon `vm.dirty_background_ratio`, `vm.dirty_ratio` et `vm.dirty_expire_centisecs`. Un crash entre `write()` et le writeback perd les données non synchronisées ; un `fsync(fd)` force l'écriture des données et des métadonnées du fichier.

```bash
grep -E 'Dirty|Writeback|Cached' /proc/meminfo
sysctl vm.dirty_background_ratio vm.dirty_ratio vm.dirty_expire_centisecs
sync
df -h /var; du -sh /var
```

`O_DIRECT` contourne le page cache pour les accès alignés (bases de données, certains stockages) ; il n'est pas magique : il peut être plus lent sans alignement et ne remplace pas `fsync`. `mmap` d'un fichier partage le page cache ; `msync` n'est pas une garantie complète sans `fsync` selon les cas. Pour un diagnostic, ne faites pas `echo 3 > /proc/sys/vm/drop_caches` en production : cela dégrade les performances et ne mesure pas ce que vous croyez.

Les files d'attente et schedulers (mq-deadline, kyber, bfq, none) influencent la latence sous charge ; les disques NVMe et virtuels ont souvent `none` ou `mq-deadline`. Vérifiez :

```bash
for d in /sys/block/*/queue/scheduler; do echo -n "$d: "; cat "$d"; done
cat /sys/block/nvme0n1/queue/nr_requests 2>/dev/null
```

### 3.3.1 Dimensionner le writeback et raisonner durabilité

Sur une machine à 8 Gio de RAM, `vm.dirty_background_ratio=10` déclenche le writeback de fond vers 800 Mio de pages sales et `vm.dirty_ratio=20` freine les écrivains vers 1,6 Gio ; `dirty_expire_centisecs=3000` borne l'âge d'une page sale. Entre `write()` et `fsync()`, une panne peut donc perdre jusqu'à la fenêtre de writeback même si `write()` a réussi. Un WAL impose l'ordre : données, `fsync()`, journal, `fsync()` ; `fdatasync()` évite les métadonnées inutiles à la récupération. `sync` vide les caches du noyau mais n'ordonne pas une transaction applicative et ne remplace pas `fsync` ni le cache matériel.

`O_DIRECT` contourne le page cache mais exige des tailles, offsets et adresses alignés sur le bloc logique (512 ou 4096 octets) ; un accès non aligné échoue ou retombe sur le cache, et la latence du dispositif devient directement visible. `fallocate` réserve des blocs (parfois non écrits) tandis que `truncate` n'étend que la taille logique. Pour diagnostiquer, observez `Dirty` dans `/proc/meminfo` plutôt que de vider globalement les caches.

## 3.4 Monter proprement et mesurer les I/O

Une entrée `/etc/fstab` typique utilise UUID et options explicites :

```text
UUID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx /srv/data ext4 defaults,noatime,nofail 0 2
```

`noatime` évite de mettre à jour l'heure d'accès à chaque lecture ; `nofail` évite qu'une absence de disque bloque le boot (à utiliser avec discernement). Testez toujours avec `sudo mount -a` et `findmnt` avant de redémarrer. Pour un volume géré par systemd, une unité `data.mount` dans `/etc/systemd/system/` décrit `Where=`, `What=`, `Type=`, `Options=` et ses dépendances ; `systemctl daemon-reload` puis `systemctl start data.mount`. Les montages gérés par systemd sont visibles par `systemd-analyze verify` et journalisés.

Mesurez les I/O avec :

```bash
iostat -xz 1 5
vmstat 1 5
iotop -o -P  # si installé, nécessite souvent root
cat /proc/pressure/io
```

`iostat -x` montre `r/s`, `w/s`, `rkB/s`, `wkB/s`, `await` (latence moyenne), `aqu-sz` (profondeur de file) et `%util`. Un `%util` proche de 100 % sur un disque virtuel ne signifie pas toujours qu'il est saturé, mais un `await` élevé avec `aqu-sz` qui monte indique une contention. `vmstat` montre `bi/bo` et `wa` (temps d'attente I/O des CPU). `fio` permet un test reproductible :

```bash
fio --name=seqwrite --filename=/srv/data/test.bin --size=1G --bs=1M --rw=write --direct=1 --ioengine=libaio --iodepth=16 --group_reporting
fio --name=randread --filename=/srv/data/test.bin --size=1G --bs=4k --rw=randread --direct=1 --ioengine=libaio --iodepth=32 --group_reporting
rm -f /srv/data/test.bin
```

**Pièges** : tester sur un fichier qui tient dans le page cache fausse les résultats ; `dd` avec `conv=fdatasync` est un test simple mais limité ; les quotas et snapshots peuvent remplir un système de fichiers malgré `du` ; un disque en erreur (`dmesg`, `smartctl -a`) peut ralentir tout le système avant de tomber.

### 3.4.1 Interpréter `iostat` : débit, IOPS et loi de Little

Si le disque traite 800 lectures et 1 200 écritures de 4 Kio par seconde, il fournit 2 000 IOPS et `2000 × 4 Kio = 8 Mio/s`. Avec un `await` moyen de 5 ms, la **loi de Little** donne `aqu-sz = débit × latence = 2000 × 0,005 = 10` requêtes en moyenne. Un `await` de 20 ms au même débit implique 40 requêtes en attente : la latence vient surtout de la file, pas du temps de service. Un test séquentiel en blocs de 1 Mio peut saturer la bande passante avec peu d'IOPS : un disque peut être saturé en IOPS sans l'être en débit, ou l'inverse.

`%util` mesure le temps où la file est non vide ; sur un NVMe ou un disque virtuel, il peut afficher 100 % avec plusieurs requêtes parallèles et du débit encore disponible. Croisez donc `r/s`, `w/s`, `rkB/s`, `wkB/s`, `await`, `aqu-sz` et la latence applicative. Dans `fio`, `--bs=4k --rw=randread --iodepth=32` teste les IOPS aléatoires, `--bs=1M --rw=write --iodepth=16` le débit séquentiel, et `--direct=1` rend la mesure reproductible.

## 3.5 TP 2 — Loop device, filesystem, montage persistant et I/O

**Objectif** : créer un disque de test, le formater, le monter de façon persistante et observer les performances et l'espace.

1. Créez une image disque de 2 GiB et attachez-la à un loop device :

```bash
truncate -s 2G /tmp/linux-lab.img
LOOP=$(sudo losetup --find --show /tmp/linux-lab.img)
echo "$LOOP"
lsblk "$LOOP"
```

2. Créez une table de partitions et une partition ext4. Avec `parted` (non interactif) ou `sfdisk` :

```bash
echo 'label: dos
,1,L' | sudo sfdisk "$LOOP"
sudo partprobe "$LOOP" 2>/dev/null || true
sudo mkfs.ext4 -L labdata "${LOOP}p1"
```

Si le noyau n'expose pas `${LOOP}p1`, utilisez `sudo kpartx -av "$LOOP"` puis `/dev/mapper/loop0p1`, ou formatez directement le loop device sans partition. Vérifiez avec `lsblk -f`.

3. Montez-le et testez les métadonnées :

```bash
sudo mkdir -p /srv/labdata
UUID=$(sudo blkid -s UUID -o value "${LOOP}p1" 2>/dev/null || sudo blkid -s UUID -o value "$LOOP")
echo "$UUID"
sudo mount -o noatime "UUID=$UUID" /srv/labdata
findmnt /srv/labdata
sudo touch /srv/labdata/hello && df -h /srv/labdata && df -i /srv/labdata
```

4. Rendez le montage persistant dans `/etc/fstab` avec `nofail` et l'UUID, puis testez `sudo mount -a` et `findmnt`. Attention : au redémarrage, le loop device créé à la main disparaît ; pour un TP persistant, créez une unité `systemd` ou documentez que ce montage est volontairement temporaire. Expliquez pourquoi `nofail` est utile sur un serveur mais peut masquer une panne.

5. Testez l'espace, les inodes et les sparse files :

```bash
sudo fallocate -l 1G /srv/labdata/alloc.img
sudo truncate -s 1G /srv/labdata/sparse.img
du -h /srv/labdata/*.img; df -h /srv/labdata
sudo rm -f /srv/labdata/alloc.img /srv/labdata/sparse.img
```

6. Comparez une écriture tamponnée et une écriture synchronisée avec `dd` :

```bash
sudo dd if=/dev/zero of=/srv/labdata/test.bin bs=1M count=512 conv=fsync status=progress
sudo dd if=/srv/labdata/test.bin of=/dev/null bs=1M status=progress
sudo rm -f /srv/labdata/test.bin
```

7. Démontez et nettoyez proprement :

```bash
sudo umount /srv/labdata
sudo losetup -d "$LOOP"
rm -f /tmp/linux-lab.img
```

**Critères de réussite** : vous savez créer et monter un système de fichiers sans réutiliser un mauvais périphérique, lire UUID et options effectives, distinguer `df` et `du`, et expliquer pourquoi un montage temporaire ne survit pas au reboot.

## 3.6 Quiz

1. Pourquoi utilise-t-on UUID ou label dans `fstab` plutôt que `/dev/sdb1` ?
2. Un serveur affiche `No space left on device` alors que `df -h` montre 20 % libres. Citez trois causes.
3. Quelle différence entre `write()` et `fsync()` ? Pourquoi `sync` seul ne suffit-il pas toujours à garantir une transaction applicative ?
4. Pourquoi `iostat` peut-il montrer `%util` élevé sans que le disque soit réellement saturé ?
5. Pourquoi `truncate -s 10G` ne réserve-t-il pas 10 Gio sur le disque ?

<details>
<summary>Réponses</summary>

1. Parce que l'ordre des lettres `/dev/sdX` peut changer après ajout de disque ou redémarrage ; l'UUID/label identifie le système de fichiers de façon stable.
2. Inodes épuisés (`df -i`), fichiers supprimés encore ouverts (`lsof +L1`), blocs réservés (`tune2fs -m`), quota, montage caché ou snapshot.
3. `write()` place les données dans le page cache ; `fsync()` force l'écriture des données et métadonnées du fichier sur le stockage. `sync` agit sur le système global sans garantie de durabilité transactionnelle ; une application doit écrire, `fsync` et ordonner ses journaux selon son protocole.
4. Sur les périphériques rapides ou virtuels, `%util` est une approximation du temps où la file est non vide, pas de la bande passante ; il faut lire `await`, `aqu-sz`, le débit et la latence applicative.
5. Parce que `truncate` crée un fichier creux : seule la taille logique est modifiée, les blocs sont alloués à l'écriture.

</details>

> **À retenir**
>
> - **`df` pour les blocs, `du` pour les fichiers, `lsof +L1` pour les inodes retenus, `df -i` pour les inodes.**
> - **UUID/label + `fstab`/systemd mount** : testez avec `mount -a` et `findmnt`, prévoyez le retour arrière.
> - **Mesurez l'I/O** avec `iostat -xz`, `vmstat` et un test `fio` sur un volume dédié, pas sur un fichier en cache.

# Module 4 — Réseau Linux : interfaces, namespaces, veth, bridges et routes

> **Objectifs**
>
> - Lire et configurer interfaces, adresses, voisinage ARP/ND et tables de routage avec `ip`.
> - Créer des namespaces réseau, des paires `veth`, des bridges et des routes statiques.
> - Comprendre le forwarding, `rp_filter`, les tables de routage et le routage par politique.
> - Diagnostiquer un paquet qui ne sort pas ou qui ne revient pas, couche par couche.

**Durée** : 4 h · **Prérequis** : modules 1 et 2, notions d'adressage IP · **TP associé** : TP 3.

## 4.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 et 2, savoir lire une adresse IPv4/IPv6, un préfixe CIDR et une adresse MAC.

| Terme | Définition | Piège fréquent |
|---|---|---|
| Interface | Objet noyau portant des adresses, des routes et des compteurs (`eth0`, `veth`, `br0`). | `UP` ne signifie pas que le câble ou le pair est présent (`LOWER_UP`). |
| Table de routage | Ensemble de préfixes et de next hops consultés par plus long préfixe. | Une route par défaut ne gagne jamais contre une route plus spécifique. |
| Voisin (ARP/ND) | Correspondance entre adresse IP et adresse MAC sur un lien local. | On ne résout que le MAC du prochain saut, pas celui de la destination finale. |
| Namespace réseau | Pile réseau isolée avec ses interfaces, routes, voisins et sockets. | Un namespace neuf a `lo` désactivée par défaut. |
| `veth` | Paire d'interfaces virtuelles formant un câble point à point. | Il faut vérifier l'état et le carrier des deux extrémités. |
| Bridge | Commutateur logiciel L2 qui apprend les MAC et commute ou inonde les trames. | Sans adresse IP et forwarding, il ne route pas vers d'autres réseaux. |
| `rp_filter` | Filtrage par chemin inverse qui rejette les sources incohérentes. | Le mode strict casse le trafic asymétrique et multi-homed. |
| MTU / MSS | Taille maximale d'une unité de transmission et d'un segment TCP utile. | Une MTU incohérente peut bloquer les gros paquets sans couper le handshake. |

### Schéma : deux namespaces reliés par un pont

```text
namespace lab-a                    hote                         namespace lab-b
+------------------+        +----------------------+        +------------------+
| lo               |        | br0 10.10.0.1/24     |        | lo               |
| veth-a 10.10.0.2 |<------>|  |                   |        | veth-b 10.10.0.3 |
| route defaut     |  veth  |  +-- veth-a-br       |  veth  | route defaut     |
+------------------+        |  +-- veth-b-br       |<------>|                  |
                            +----------------------+        +------------------+

paquet -> route (plus long prefixe) -> voisin ARP/ND -> bridge/FDB -> interface
```

### Lecture pas à pas : suivre un paquet couche par couche

1. Relevez l'état avec `ip -br link`, `ip -br addr`, `ip route show table main` et `ip neigh show` : séparez un problème d'adresse, de route et de résolution L2.
2. Demandez la décision réelle du noyau avec `ip route get <destination>` : lisez interface, source, passerelle et éventuel `via`.
3. Créez deux namespaces, une paire `veth` et un bridge, puis vérifiez `ip -s link` aux deux extrémités : `TX` d'un côté doit correspondre à `RX` de l'autre.
4. Activez le forwarding dans le laboratoire seulement, puis testez `ping` et une capture ciblée avec `tcpdump -i <interface> -nn icmp` pour voir où le paquet s'arrête.
5. Vérifiez la MTU de bout en bout avec `ping -M do -s <taille>` et observez les compteurs `ip -s link` et `bridge fdb show` : un bridge sans port actif ne commute rien.
6. Pour le TP, notez pour chaque panne la couche fautive (interface, route, voisin, forwarding, MTU, filtrage) et la commande qui l'a prouvée.

**Point de contrôle** : vous devez pouvoir expliquer pourquoi un conteneur ne joint pas Internet alors que son `veth` est `UP`, pourquoi un ping échoue avec `INCOMPLETE`, et comment distinguer une route absente d'un forwarding désactivé.

Le réseau Linux s'organise en couches : une **interface** porte une adresse et des routes ; le voisinage (ARP en IPv4, NDP en IPv6) associe une adresse IP à une adresse MAC ; la table de routage choisit le prochain saut ; le forwarding transmet les paquets entre interfaces. Une route par défaut ne s'applique que si aucune route plus spécifique ne correspond ; les métriques, les tables multiples et les règles de politique permettent de router selon la source, le type de service ou l'interface.

Un **namespace réseau** isole interfaces, routes, voisinage, sockets et règles ; une paire **veth** est un câble virtuel entre deux namespaces ; un **bridge** relie plusieurs ports en L2 et apprend les MAC. Un conteneur ou une VM repose souvent sur ces primitives : l'interface du conteneur est une extrémité du veth, l'autre est rattachée au bridge ou au datapath du CNI. Comprendre ce montage permet de lire `ip addr`, `ip route`, `ip neigh`, `bridge fdb` et `conntrack` sans mélanger les couches.

Le diagnostic doit suivre le paquet : quelle interface, quelle source, quelle destination, quelle route, quelle passerelle, quel voisin, quel NAT, quel filtrage ? Une route absente, un `rp_filter` strict, un forwarding désactivé, un MTU trop grand ou un bridge sans adresse de passerelle expliquent la plupart des pannes. Le module construit un laboratoire avec network namespaces et montre comment reproduire, observer et corriger un chemin réseau de bout en bout.

## 4.1 Interfaces, adresses et voisinage

Le noyau Linux représente chaque interface par un objet `net_device` : `lo`, `eth0`, `ens3`, `veth...`, `br...`, `vxlan...`, `tun...`. Une interface peut être `UP` (administrativement activée) et `LOWER_UP` (support/carrier présent). Elle peut porter plusieurs adresses, IPv4 et IPv6, des routes, des règles de filtrage et des files d'attente.

```bash
ip -br link
ip -br addr
ip route show table main
ip -6 route show
ip neigh show
ip -s link show dev eth0
```

`ip -br` donne une vue compacte. `ip -s link` sépare les compteurs `RX`/`TX` : paquets, erreurs, drops, collisions. Des `dropped` qui augmentent avec `RX`/`TX` normaux orientent vers des ring buffers saturés, des règles de filtrage ou une file qdisc ; des `errors`/`crc` vers la couche physique ou virtuelle. `ip neigh` montre les entrées ARP (IPv4) et NDP (IPv6) : un voisin en `FAILED` ou `INCOMPLETE` signifie qu'une résolution L2 manque, souvent à cause d'un VLAN, d'un sous-réseau différent ou d'un filtrage.

Chaque interface a une **MTU**. Ethernet standard : 1500 ; VXLAN : 1450 ou moins selon la surcharge ; WireGuard : 1420 typique ; loopback : 65536. Une MTU incohérente entre deux extrémités provoque des paquets perdus silencieusement ou des fragments. Vérifiez avec `ip link show dev eth0`, `ping -M do -s 1472` (1500 moins 20 IP et 8 ICMP) et `tracepath` (qui tente de découvrir la PMTU). Le champ `MSS` négocié en TCP vaut généralement MTU - 40.

### 4.1.1 Route, voisinage et cycle de vie d'une entrée ARP

La table de routage est consultée par **plus long préfixe** : pour `10.10.0.5`, une route `10.10.0.0/24 dev veth-a` l'emporte sur `10.0.0.0/8`, elle-même avant le défaut `0.0.0.0/0`. À préfixe égal, la métrique la plus basse gagne ; une route `link` indique que la destination est attachée directement à l'interface, sinon il faut une passerelle `via`. `ip route get 10.10.0.5` affiche la décision complète (interface, source, passerelle), ce qui évite de deviner en lisant `ip route` à plat.

Quand la route pointe vers un voisin du même L2, le noyau consulte le cache ARP/ND : une entrée `REACHABLE` est utilisée directement, `STALE` déclenche une vérification, `DELAY`/`PROBE` envoie des sollicitations et `FAILED` signifie que la résolution n'a pas abouti. Une requête ARP est un broadcast limité au domaine de diffusion : un hôte ne résout jamais l'adresse MAC d'une machine située derrière un routeur, seulement celle de sa passerelle. Un voisin qui ne répond pas génère une file de paquets en attente puis un `FAILED` ; les entrées expirent et sont purgées par le ramasse-miettes du voisinage (`gc_stale_time`). Les compteurs `ip -s link` complètent la lecture : `RX dropped` peut venir d'un ring saturé ou d'un filtrage, tandis qu'une erreur CRC oriente vers le média ou la virtualisation.

## 4.2 Namespaces réseau et paires veth

Un namespace réseau possède sa propre pile : interfaces, adresses, routes, règles `netfilter`, ports d'écoute, compteurs. Un processus dans un namespace ne voit que ses interfaces ; un processus hôte ne voit pas `lo` du namespace. C'est la base des conteneurs et de tout lab réseau isolé.

```bash
sudo ip netns add lab-a
sudo ip netns list
sudo ip netns exec lab-a ip -br link
sudo ip netns exec lab-a ip link set lo up
```

Une paire **veth** est un câble virtuel : chaque extrémité est une interface, et un paquet envoyé sur une extrémité arrive sur l'autre. Pour relier un namespace à l'hôte :

```bash
sudo ip link add veth-a type veth peer name veth-a-br
sudo ip link set veth-a netns lab-a
sudo ip link set veth-a-br up
sudo ip netns exec lab-a ip link set veth-a up
sudo ip netns exec lab-a ip addr add 10.10.0.1/24 dev veth-a
```

Les extrémités doivent être dans le même sous-réseau ou reliées par des routes. Si vous déplacez une interface dans un namespace, elle disparaît de la vue de l'hôte ; c'est normal. Pour entrer dans le namespace avec un shell, `sudo nsenter -t <pid> -n -m -u -i -p bash` ou `sudo ip netns exec lab-a bash`.

### 4.2.1 Ce que transporte réellement un veth

Une paire `veth` relie deux `net_device` par leur fonction de transmission : une trame déposée sur une extrémité est remise à l'autre comme si elle arrivait d'un câble, avec les mêmes règles L2 (adresse destination, VLAN, MTU). Les deux extrémités doivent être `UP` **et** avoir un carrier ; une extrémité `DOWN` coupe le lien même si l'autre est configurée. Les compteurs `ip -s link` sont indépendants à chaque bout : un paquet émis sur `veth-a` incrémente `TX` côté `veth-a` et `RX` côté `veth-a-br`, ce qui permet de localiser une perte avant ou après le pont. Un `veth` peut fonctionner en point à point sans bridge, ou être rattaché à un bridge par `master br0` ; le nom de l'interface n'a aucune incidence sur le routage.

Le namespace réseau isole aussi les sockets : un serveur qui écoute sur `0.0.0.0:8080` dans `ns-a` n'est pas joignable depuis l'hôte sans route ni adresse sur le lien correspondant. Un processus peut rester dans le namespace de montage de l'hôte tout en étant dans un namespace réseau différent ; l'identité se lit par l'inode de `/proc/<pid>/ns/net`, que `nsenter -n` utilise pour rattacher un shell à un conteneur.

## 4.3 Bridges, forwarding et tables de routage

Un **bridge Linux** est un commutateur logiciel de niveau 2 : il apprend les adresses MAC et commute les trames entre ses ports. Il peut aussi porter une adresse IP pour que l'hôte communique avec les namespaces qui y sont attachés. Les noms de ports et leurs états sont visibles dans `bridge link`, `bridge fdb show` et `ip -d link show br0`.

Le **forwarding** est désactivé par défaut par interface et globalement pour IPv4 (`net.ipv4.ip_forward=0`). Pour router entre deux interfaces, il faut l'activer, sur la machine de lab uniquement :

```bash
sudo sysctl -w net.ipv4.ip_forward=1
sudo sysctl -w net.ipv6.conf.all.forwarding=1
sudo sysctl -w net.ipv4.conf.all.rp_filter=2
```

`rp_filter` (reverse path filtering) vérifie que le paquet arrive par l'interface par laquelle la route de retour sortirait. En mode strict (`1`), un trafic asymétrique ou multi-homed est rejeté ; en mode lâche (`2`), la vérification porte sur l'existence d'une route de retour. Ne le désactivez pas sans comprendre pourquoi : il protège contre l'usurpation d'adresse.

La table `main` contient les routes ordinaires. `ip route get 10.10.0.5` demande au noyau quelle décision il prendrait pour cette destination, avec l'interface, la passerelle et l'adresse source. C'est la première commande à lancer quand une route semble mauvaise. Les **règles** (`ip rule`) choisissent une table selon la source, la destination, le marquage (`fwmark`) ou l'interface d'entrée ; `ip route show table all` montre toutes les tables. Ce mécanisme sert au multi-homing, aux VPN et au routage par politique.

```bash
ip route get 8.8.8.8
ip route show table all
ip rule show
ip -6 route get 2001:4860:4860::8888
```

**Pièges classiques** : une route par défaut vers une passerelle qui n'est pas dans le même sous-réseau est ignorée (`Nexthop has invalid gateway`) ; deux interfaces dans le même sous-réseau créent des routes ambiguës ; le forwarding activé sans NAT n'offre pas Internet aux namespaces ; un bridge sans port `UP` ne commute rien ; il faut vérifier les deux extrémités d'un `veth` (une extrémité `DOWN` suffit à tout bloquer).

### 4.3.1 Apprentissage du bridge, forwarding et règles de routage

Un bridge Linux apprend en observant les trames : à chaque trame reçue, il enregistre le couple adresse source/port dans sa **FDB** (`bridge fdb show`) avec un temps de vieillissement. Si la MAC destination est connue, la trame est envoyée sur le seul port concerné ; sinon elle est **inondée** vers tous les autres ports (unknown unicast flooding), de même que les diffusions. Le STP n'est pas actif par défaut sur un bridge Linux (`stp_state 0`) : une boucle de câbles peut donc créer une tempête de trames. Le bridge commute au L2 ; pour qu'il serve de passerelle, il porte une adresse IP et le noyau route les paquets qui lui sont destinés, ou qui traversent ses ports si `ip_forward` est actif.

Le chemin d'un paquet routé se décompose ainsi : décision de routage d'entrée, livraison locale si la destination est une adresse locale (table `local`, priorité 0), sinon transmission si `net.ipv4.ip_forward=1` et si la route de sortie existe, avec décrément du TTL. Les règles `ip rule` s'appliquent avant les tables : la règle 0 consulte `local`, la 32766 consulte `main`, la 32767 consulte `default` ; une règle `from 10.20.0.0/24 lookup 100` peut imposer une autre table pour une source donnée. `rp_filter=1` (strict) exige que la route de retour vers la source sorte par l'interface d'arrivée, `2` (lâche) vérifie seulement qu'une route de retour existe dans n'importe quelle interface, `0` désactive le contrôle. Sur un hôte multi-homed avec deux liens dans le même sous-réseau, le trafic retour peut emprunter le mauvais lien (asymétrie) : la strict reverse path le rejette et le client voit des réponses manquantes, alors que le `ping` sortant fonctionne.

## 4.4 TP 3 — Construire un réseau virtuel avec namespaces, veth et bridge

**Objectif** : créer deux conteneurs-namespaces reliés par un bridge, leur donner des adresses, tester le L2 et le routage, puis observer les ralentissements et les pannes.

1. Créez deux namespaces et le bridge :

```bash
sudo ip netns add ns-a
sudo ip netns add ns-b
sudo ip link add br-lab type bridge
sudo ip link set br-lab up
sudo ip addr add 10.10.0.254/24 dev br-lab
```

2. Créez deux paires `veth`, placez une extrémité dans chaque namespace, l'autre dans le bridge :

```bash
sudo ip link add veth-a type veth peer name veth-a-br
sudo ip link add veth-b type veth peer name veth-b-br
sudo ip link set veth-a netns ns-a
sudo ip link set veth-b netns ns-b
sudo ip link set veth-a-br master br-lab
sudo ip link set veth-b-br master br-lab
sudo ip link set veth-a-br up
sudo ip link set veth-b-br up
```

3. Configurez les interfaces internes, les adresses et les routes par défaut :

```bash
for ns in ns-a ns-b; do
  sudo ip netns exec "$ns" ip link set lo up
done
sudo ip netns exec ns-a ip addr add 10.10.0.1/24 dev veth-a
sudo ip netns exec ns-b ip addr add 10.10.0.2/24 dev veth-b
sudo ip netns exec ns-a ip link set veth-a up
sudo ip netns exec ns-b ip link set veth-b up
sudo ip netns exec ns-a ip route add default via 10.10.0.254
sudo ip netns exec ns-b ip route add default via 10.10.0.254
```

4. Vérifiez la connectivité et le chemin :

```bash
ip -br link
ip -br addr
bridge link
bridge fdb show br br-lab
sudo ip netns exec ns-a ip -br addr
sudo ip netns exec ns-a ip route get 10.10.0.2
sudo ip netns exec ns-a ping -c 3 10.10.0.2
sudo ip netns exec ns-a ping -c 3 10.10.0.254
sudo ip netns exec ns-a ping -c 3 -M do -s 1472 10.10.0.2
sudo ip netns exec ns-a ip neigh
```

5. **Observer une panne de forwarding et une panne de route**. Coupez une extrémité (`sudo ip link set veth-b-br down`) et observez `ping`/`ip neigh` ; remettez-la. Supprimez la route par défaut de `ns-a` (`sudo ip netns exec ns-a ip route del default`) et vérifiez que `ns-a` joint toujours `10.10.0.2` mais plus la passerelle ; remettez la route. Expliquez chaque symptôme avec `ip route get` et `ip neigh`.

6. **Routage entre deux sous-réseaux**. Ajoutez un troisième namespace `ns-r` avec deux paires `veth` : l'une dans un bridge `br-a` avec `ns-a` (par exemple `10.20.0.0/24`), l'autre dans un bridge `br-b` avec `ns-b` (`10.30.0.0/24`). Activez `ip_forward` dans `ns-r`, ajoutez les routes dans `ns-a`/`ns-b` et testez. Dessinez le chemin des paquets et indiquez où placer un pare-feu et un NAT (module 7).

7. Nettoyez dans l'ordre :

```bash
sudo ip netns del ns-a || true
sudo ip netns del ns-b || true
sudo ip netns del ns-r || true
sudo ip link del br-lab || true
sudo ip link del br-a || true
sudo ip link del br-b || true
```

**Critères de réussite** : les namespaces se joignent en L2 et via la passerelle ; vous savez expliquer pourquoi `ping` échoue quand un `veth` est `DOWN`, quand la route par défaut manque, quand la MTU est trop grande ou quand le forwarding est désactivé. Vous savez lire `bridge fdb`, `ip neigh`, `ip route get` et `ip -s link`.

## 4.5 Quiz

1. Pourquoi `ip -br link` peut-il afficher `DOWN` sur une interface alors qu'elle a une adresse IP ?
2. Quelle différence entre une route ajoutée par `ip route add` et le forwarding activé par `sysctl` ?
3. Un hôte a deux interfaces dans le même sous-réseau ; pourquoi cela peut-il créer des réponses asymétriques ?
4. Que signifie un voisin ARP `FAILED` ? Citez trois causes.
5. Pourquoi un bridge Linux a-t-il besoin d'une adresse IP pour être une passerelle, alors qu'un switch physique n'en a pas besoin pour commuter ?

<details>
<summary>Réponses</summary>

1. Une interface `DOWN` peut conserver ses adresses mais ne transmet pas de paquets. L'adresse IP est une configuration, pas une preuve d'état opérationnel ; il faut vérifier `UP` et `LOWER_UP`.
2. Une route indique où envoyer un paquet pour une destination ; le forwarding autorise le noyau à **recevoir** un paquet destiné à une autre machine et à le retransmettre. Les deux sont nécessaires pour router.
3. Les réponses peuvent sortir par une interface différente de celle où la requête est arrivée ; le client ou `rp_filter` peut rejeter la réponse, et les tables ARP peuvent se mélanger.
4. Que la résolution d'adresse L2 n'a pas abouti : mauvais sous-réseau, VLAN absent, interface opposée `DOWN`, filtrage ARP/ND, ou voisin inexistant.
5. Un switch physique commute des trames sans les router ; le bridge Linux peut commuter **et** router. Pour router, il lui faut une adresse IP dans le sous-réseau et des routes ; pour commuter seulement, aucun IP n'est requis.

</details>

> **À retenir**
>
> - **`ip route get`** dit exactement ce que le noyau va faire ; vérifiez les deux extrémités d'un `veth` et l'état `UP`/`LOWER_UP`.
> - **Namespaces + veth + bridge** reproduisent un réseau de conteneurs sur une seule machine ; le forwarding et les routes par défaut sont deux réglages distincts.
> - **MTU, ARP/ND et `rp_filter`** sont les causes fréquentes de pannes « invisibles » ; mesurez avant de changer une route.

# Module 5 — TCP/IP, sockets et diagnostic de flux

> **Objectifs**
>
> - Suivre un paquet de l'application à la carte réseau : socket, TCP, IP, ARP/ND, interface.
> - Lire les états TCP avec `ss`, comprendre `LISTEN`, `SYN-SENT`, `TIME_WAIT`, backlog et files.
> - Comprendre buffers, fenêtre, congestion, MTU/MSS, retransmissions et `conntrack`.
> - Diagnostiquer un service qui écoute mais ne répond pas, ou qui répond lentement.

**Durée** : 4 h 30 · **Prérequis** : module 4 · **TP associé** : TP 4.

## 5.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : module 4, savoir lire `ss`, une capture `tcpdump` simple et notions de ports et de routes.

| Terme | Définition | Piège fréquent |
|---|---|---|
| Socket | Interface entre l'application et la pile réseau, avec files d'envoi et de réception. | `send()` réussi signifie « copié dans le noyau », pas « reçu » ni « acquitté ». |
| Fenêtre de réception (`rwnd`) | Octets que le receiver accepte encore dans son buffer. | Un `Recv-Q` plein peut venir d'une application qui ne lit pas assez vite. |
| Fenêtre de congestion (`cwnd`) | Limite de vol calculée par TCP selon l'algorithme de congestion. | Un petit `cwnd` après pertes n'est pas forcément un problème de buffer. |
| Backlog | File de connexions établies en attente d'`accept()` (et file SYN associée). | Augmenter `somaxconn` ne corrige pas un serveur lent à accepter. |
| `TIME_WAIT` | État de fermeture active maintenu environ `2 × MSL`. | Il est normal côté client actif ; le supprimer agressivement casse la fiabilité. |
| MSS / MTU | Taille maximale d'un segment TCP utile et d'un paquet IP. | Un ICMP `Fragmentation Needed` filtré crée un trou noir PMTU. |
| Retransmission | Réémission d'un segment perdu détecté par `dup ACK` ou timeout. | Elle peut venir d'une perte réelle, d'une congestion ou d'un autre goulot. |
| `conntrack` | Table noyau qui suit l'état des flux pour le NAT et le filtrage stateful. | Un flux asymétrique ou une table pleine peut casser des connexions valides. |

### Schéma : d'un appel applicatif au paquet

```text
application
   | send()
   v
socket -> file send (non acquitte) -> TCP (sequence, cwnd, rwnd) -> IP -> route
   ^                                                              |
   | recv()                                                       v
socket <- file receive (non lu) <- TCP <- IP <- NIC <- qdisc / voisin ARP/ND
   ^
   | etats lus par ss -tin : Recv-Q, Send-Q, rtt, cwnd, retrans, unacked

etablissement : SYN -> SYN-ACK -> ACK
fermeture active : FIN -> FIN-ACK -> ACK puis TIME_WAIT
```

### Lecture pas à pas : du symptôme au mécanisme

1. Identifiez le service avec `ss -lntp` puis le flux avec `ss -tnp 'dport = 8080'` ou `ss -tnp '( dport = :8080 or sport = :8080 )'` : distinguez écoute, connexion établie et file en attente.
2. Approfondissez une socket avec `ss -tin` : lisez `Recv-Q`, `Send-Q`, `rtt`, `cwnd`, `unacked`, `retrans` et `bytes_acked` avant de modifier un `sysctl`.
3. Rejouez le handshake dans une capture `tcpdump -nn 'tcp port 8080'` : repérez `SYN`, `SYN-ACK`, `ACK` et la fermeture ; un `SYN-RECV` massif oriente vers backlog, SYN flood ou filtrage.
4. Vérifiez les compteurs agrégés avec `nstat -az` et `/proc/net/netstat` : `ListenOverflows`, `ListenDrops` et `TCPBacklogDrop` désignent des files saturées, pas une perte réseau.
5. Calculez un BDP simple (`débit × RTT`) avant de dimensionner `tcp_rmem`/`tcp_wmem` : un grand buffer augmente le débit mais aussi la latence de file.
6. Pour le TP 4, lancez le serveur lent, observez `Recv-Q`/`Send-Q`, puis réduisez la vitesse de lecture ou la taille du buffer et corrélez avec `ss -ti` et la capture.

**Point de contrôle** : vous devez pouvoir distinguer une application lente (`Recv-Q` plein, `CLOSE-WAIT` qui s'accumule), un backlog saturé (`SYN-RECV`, `ListenOverflows`) et une perte réseau (`retrans` en hausse, `cwnd` qui s'effondre).

Un **socket** est l'interface entre un processus et la pile réseau : il abstrait un flux ou un datagramme et permet au noyau de gérer la fiabilité, l'ordre, le contrôle de flux et la congestion. **TCP** établit une connexion par un triple handshake, numérote les octets, acquitte les réceptions, retransmet les segments perdus et adapte son débit via le contrôle de congestion. **UDP** ne fournit ni connexion ni fiabilité : il est léger et adapté aux usages qui gèrent eux-mêmes pertes et latence (DNS, streaming, QUIC).

Le comportement de TCP dépend de nombreux états et paramètres : fenêtre de réception, fenêtre de congestion, buffers, **MTU/MSS**, algorithme de congestion (CUBIC, BBR), retransmissions, SACK, keepalive, backlog d'écoute, `TIME_WAIT`. Un serveur qui accepte trop lentement remplit son backlog ; une application qui ne lit pas assez vite remplit le buffer de réception et finit par faire baisser la fenêtre ; un MTU mal découvert provoque des paquets perdus ou fragmentés ; un `TIME_WAIT` massif peut épuiser les ports éphémères.

Les outils `ss`, `nstat`, `/proc/net/snmp`, `tcpdump` et `perf` permettent de relier les symptômes (latence, retransmissions, connexions refusées, débits faibles) à un mécanisme. Il faut distinguer une perte réseau d'une lenteur applicative, et une saturation de débit d'une latence de file. Le module propose une démarche : identifier le flux, lire les états et compteurs, capturer un échantillon, puis modifier un paramètre à la fois en mesurant l'effet.

## 5.1 Du `socket()` au paquet : le chemin complet

Une application crée une socket (`socket()`), l'attache à une adresse et un port (`bind()`), écoute (`listen()`) ou se connecte (`connect()`). Le noyau gère deux files par socket TCP : la **receive queue** (données reçues, non encore lues par l'application) et la **send queue** (données écrites, non encore acquittées ou non encore envoyées). Un `send()` peut donc réussir alors que l'application distante n'a rien lu : les octets sont dans le socket buffer et la fenêtre TCP.

```bash
ss -lntp
ss -tnp
ss -tin
ss -s
cat /proc/net/sockstat
```

`ss -lntp` liste les écoutes TCP (`-l`), sans résolution de noms (`-n`), avec processus (`-p`). `ss -tin` affiche les états et les paramètres internes : `rtt`, `cwnd`, `snd_wnd`, `rcv_space`, `retrans`, `unacked`, `bytes_sent`, `bytes_acked`, `rcv_rtt`, `lastsnd`, `lastrcv`. Ces champs sont souvent plus utiles que la simple liste des ports.

Le chemin d'un paquet sortant est : application → socket TCP → IP (choix de route, TTL, fragmentation interdite si DF) → voisin ARP/ND → interface → qdisc → driver/NIC. En entrée, l'ordre s'inverse : NIC → IRQ/softirq → pile IP → TCP → socket → application. Chaque étape a des compteurs et des points de chute : ring buffer, `netdev_max_backlog`, `somaxconn`, `tcp_max_syn_backlog`, `nf_conntrack`, règles `nftables`, `rp_filter`.

### 5.1.1 Ce que mesurent réellement `send()` et les colonnes de `ss`

Un appel `send()` copie les octets vers des buffers noyau (`sk_buff`) de la socket ; un retour positif signifie qu'ils sont acceptés localement, pas transmis ni acquittés. Si le buffer d'envoi est plein, l'appel bloque ou renvoie `EAGAIN` avec `MSG_DONTWAIT`. Le noyau émet des segments limités par la fenêtre de congestion et la fenêtre de réception du pair, puis libère les `sk_buff` au rythme des `ACK`. À l'arrivée, les octets sont mis en file dans l'ordre des numéros de séquence ; `recv()` les copie vers l'application et rouvre la fenêtre.

Dans `ss -tn`, `Recv-Q` et `Send-Q` comptent les octets dans les files noyau ; sur une socket `LISTEN`, ils donnent le nombre de connexions en attente de `accept()` et la taille du backlog. La mémoire est comptée dans `/proc/net/sockstat` (`TCP: mem`) et bornée par les buffers (`SO_RCVBUF`/`SO_SNDBUF`, autotunés via `tcp_rmem`/`tcp_wmem`). Les ports éphémères viennent de `/proc/sys/net/ipv4/ip_local_port_range` (souvent 32768–60999, soit 28 232 ports) et dépendent du tuple complet : épuiser ports ou conntrack échoue les connexions même si le serveur est disponible.

## 5.2 Établissement, états et fermeture

TCP établit une connexion par un **three-way handshake** : le client envoie `SYN`, le serveur répond `SYN-ACK`, le client renvoie `ACK`. Les nombres de séquence sont choisis aléatoirement. Ensuite les données sont découpées en segments, acquittées (`ACK`), retransmises si nécessaire, et la fenêtre de réception limite le débit.

États utiles de `ss` :

- `LISTEN` : socket en écoute ; le backlog limite les connexions en attente de `accept()` ;
- `SYN-SENT` : client a envoyé `SYN`, attend `SYN-ACK` ;
- `SYN-RECV` : serveur a reçu `SYN`, a répondu, attend `ACK` ;
- `ESTABLISHED` : connexion établie, données possibles dans les deux sens ;
- `FIN-WAIT-1/2`, `CLOSE-WAIT`, `LAST-ACK`, `TIME-WAIT`, `CLOSED` : fermeture.

**`SYN-RECV` qui s'accumule** signale souvent un serveur surchargé, un backlog trop petit, un `SYN` flood ou un filtrage qui laisse passer `SYN` mais pas `ACK`. **`CLOSE-WAIT` qui s'accumule** signifie que le pair a fermé et que l'application locale n'a pas appelé `close()` : c'est presque toujours un bug applicatif, pas un problème réseau. **`TIME_WAIT`** est normal côté client qui ferme activement ; il dure 2 × MSL et libère le tuple. Ne le supprimez pas avec `tcp_tw_recycle` (disparu) ou des réglages agressifs ; vérifiez plutôt la réutilisation des connexions et le rôle client/serveur.

Le **backlog** d'écoute est limité par le paramètre passé à `listen()` et par `net.core.somaxconn`. Un backlog saturé fait chuter ou rejeter les nouvelles connexions. Vérifiez `ss -lnt` et les compteurs `ListenOverflows`/`ListenDrops` dans `/proc/net/netstat` :

```bash
grep -E 'ListenOverflows|ListenDrops|TCPBacklogDrop|TCPRetransFail' /proc/net/netstat
sysctl net.core.somaxconn net.ipv4.tcp_max_syn_backlog
```

### 5.2.1 Files d'établissement, backlog et arithmétique de `TIME_WAIT`

Le serveur distingue la **file SYN** des connexions semi-ouvertes (`SYN-RECV`), bornée par `tcp_max_syn_backlog` et les SYN cookies, et la **file d'acceptation** des connexions établies en attente de `accept()`, bornée par le `backlog` de `listen()` et plafonnée par `somaxconn`. Un serveur lent à accepter laisse `ss -lnt` montrer un `Recv-Q` proche de `Send-Q`, puis `ListenOverflows` augmente et les clients voient des connexions retardées ou réinitialisées ; augmenter le backlog ne remplace pas des `accept()` rapides.

Le handshake échange les numéros de séquence initiaux (`SYN x`, `SYN-ACK y, ack x+1`, `ACK x+1,y+1`) et l'option `MSS` ; chaque octet de données consomme un numéro de séquence. En fermeture, le côté qui envoie le premier `FIN` reste `TIME_WAIT` pendant `2 × MSL` (60 s en pratique) pour absorber les segments retardés ; le côté passif passe par `CLOSE-WAIT` puis `LAST-ACK`. Avec 28 232 ports éphémères et 60 s de maintien, un client qui ferme activement chaque connexion vers une même destination plafonne à environ `28232 / 60 ≈ 470` connexions par seconde : réutilisez les connexions (`keep-alive`, pool) ou vérifiez qui ferme réellement.

## 5.3 Buffers, congestion, MTU et retransmissions

La fenêtre de réception (`rwnd`) est bornée par le buffer de réception de la socket ; la fenêtre de congestion (`cwnd`) est adaptée par l'algorithme TCP (CUBIC par défaut sur Linux, BBR possible). Un débit qui plafonne alors que le réseau est libre peut venir d'un buffer trop petit, d'une latence élevée (bande passante × délai) ou de pertes. Les buffers sont réglés par `net.core.rmem_max`, `net.core.wmem_max` et les options de socket ; les valeurs par défaut sont souvent suffisantes sur un réseau local, mais un lien à haut débit et longue latence exige un dimensionnement.

```bash
sysctl net.ipv4.tcp_congestion_control net.core.default_qdisc
cat /proc/sys/net/ipv4/tcp_available_congestion_control
sysctl net.ipv4.tcp_mtu_probing net.ipv4.tcp_retries2
```

`tc`/`ip` permettent de voir les queues, mais le diagnostic TCP de base reste `ss -ti` : `retrans` qui augmente, `unacked` qui reste élevé, `cwnd` qui s'effondre. Un `tcpdump` montre les `retransmissions` et les `dup ACK`. La **MTU** intervient lorsque les paquets sont trop grands et que `DF` est positionné : le routeur renvoie `ICMP Fragmentation Needed`, et le client doit réduire le MSS. Si l'ICMP est filtré, la connexion se bloque après le handshake sur les gros paquets : c'est le classique « SSH se connecte mais se fige après l'authentification ».

**UDP et QUIC** : UDP n'a ni handshake ni retransmission intégrée ; la fiabilité est déplacée dans l'application (QUIC, HTTP/3). `ss -lunp` liste les écoutes UDP, `nstat` et `tcpdump` les paquets. Pour QUIC, le port est souvent 443/UDP et le chiffrement masque les en-têtes ; utilisez `ss -u`, `tcpdump` sur le port et les logs applicatifs.

### 5.3.1 BDP, fenêtre de congestion et choix de l'algorithme

La quantité de données « en vol » maximale est le **produit bande passante × délai** (BDP). Pour 1 Gb/s (125 Mo/s) et 20 ms de RTT, `125 × 10⁶ × 0,020 = 2,5 Mo` : une fenêtre inférieure plafonne le débit à `fenêtre / RTT`, même sans perte. TCP négocie *window scale* pour dépasser les 64 Kio initiaux ; `rwnd` suit la mémoire disponible et l'autotuning, tandis que `cwnd` démarre vers 10 MSS (~14,6 Kio), double à chaque RTT en *slow start*, puis croît après `ssthresh`. Une perte est détectée par 3 `dup ACK` (retransmission rapide) ou par expiration du `RTO` (souvent ≥ 200 ms), et réduit `cwnd`.

CUBIC adapte `cwnd` au temps écoulé depuis la dernière perte ; BBR estime débit et RTT minimal du goulot pour éviter de remplir les files. BBR aide sur les liens à forte perte ou grand BDP mais peut être plus agressif ; changez-le après mesure. Dans `ss -ti`, un `retrans` qui monte avec un `cwnd` qui s'effondre indique des pertes ; un `cwnd` élevé avec un débit faible oriente vers un `rwnd`/application lent ou une file saturée. Si `ICMP Fragmentation Needed` est filtré, le PMTUD échoue et les gros segments disparaissent (trou noir PMTU), d'où `tcp_mtu_probing`.

## 5.4 TP 4 — Serveur TCP, saturation contrôlée et capture

**Objectif** : observer les états TCP, les files et les retransmissions sur une boucle locale ou deux namespaces.

1. Créez un serveur Python volontairement lent à lire ses données :

```python
#!/usr/bin/env python3
import socket
import time

s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(("0.0.0.0", 9000))
s.listen(2)
print("listen 9000", flush=True)
while True:
    c, addr = s.accept()
    print("accept", addr, flush=True)
    time.sleep(3)
    total = 0
    while True:
        data = c.recv(4096)
        if not data:
            break
        total += len(data)
        print("lu", total, flush=True)
    c.close()
```

Lancez-le en arrière-plan (`python3 /tmp/tcp_server.py &`) et repérez le PID. Dans un autre terminal :

```bash
ss -lntp 'sport = :9000'
python3 - <<'PY'
import socket
s = socket.create_connection(("127.0.0.1", 9000))
s.sendall(b"x" * (8 * 1024 * 1024))
print("envoyé", s.getsockname(), s.getpeername())
s.close()
PY
ss -tanp 'sport = :9000 or dport = :9000'
ss -tinp 'sport = :9000'
```

Pendant le `sleep(3)` du serveur, les 8 MiB sont dans la file de réception ou le buffer ; observez `Recv-Q`, `Send-Q`, `rwnd`, `bytes_acked`, `unacked`. Faites la capture :

```bash
sudo tcpdump -ni lo 'tcp port 9000' -c 40
sudo tcpdump -ni lo -w /tmp/tcp-9000.pcap 'tcp port 9000'
```

2. **Backlog**. Modifiez `listen(0)` ou réduisez `net.core.somaxconn`, ouvrez plusieurs connexions sans les accepter et observez `SYN-RECV`, `LISTEN`/`Recv-Q`, `ListenOverflows`. Remettez les valeurs d'origine.

3. **Fermeture**. Faites fermer le client pendant que le serveur dort, puis regardez les états `CLOSE-WAIT`/`FIN-WAIT` ; terminez brutalement le serveur (`kill -9`) et observez les `RST` dans `tcpdump`. Expliquez pourquoi un `CLOSE-WAIT` persistant est un bug applicatif.

4. **Perte et retransmission**. Dans deux namespaces du module 4, ajoutez une perte artificielle avec `tc` si le module `netem` est disponible (`sudo tc qdisc add dev veth-a root netem loss 5%`), lancez un transfert TCP et relevez `retrans`, `cwnd` et les retransmissions dans `tcpdump`. Supprimez la qdisc (`tc qdisc del dev veth-a root`). Sur une machine sans `netem`, utilisez un tunnel ou documentez la commande.

5. **MTU**. Testez `ping -M do -s 1472` vers une cible distante, puis `tracepath` pour découvrir la PMTU. Si les gros paquets échouent alors que les petits passent, vérifiez la MTU de chaque interface et la présence d'ICMP `fragmentation needed`.

**Critères de réussite** : vous savez lire `ss -tinp` et relier `Recv-Q`/`Send-Q` à l'application ; vous avez observé un `SYN-RECV`, un `CLOSE-WAIT` ou une retransmission ; vous savez expliquer le rôle du backlog, du buffer de réception et de la MTU.

## 5.5 Quiz

1. Pourquoi `send()` peut-il réussir alors que le serveur n'a pas encore lu les données ?
2. Que signifie un grand nombre de sockets en `CLOSE-WAIT` ? Pourquoi `ss` ne suffit-il pas à corriger ?
3. Pourquoi `TIME_WAIT` est-il concentré sur le côté qui ferme activement ?
4. Pourquoi un ping de 1472 octets de données peut-il échouer alors qu'un ping de 56 octets passe ?
5. Quelle différence entre `ss -lntp` et `ss -tnp` ? Pourquoi `-i` est-il utile ?

<details>
<summary>Réponses</summary>

1. Parce que `send()` copie dans le buffer d'envoi du noyau ; TCP transmet et acquitte en arrière-plan. Le succès de `send()` ne prouve pas la réception applicative, seulement l'acceptation par la pile locale.
2. Le pair a envoyé un `FIN` et l'application locale n'a pas fermé sa socket ; elle doit lire jusqu'à `EOF` puis `close()`. `ss` montre le symptôme ; il faut corriger le code (ou un gestionnaire de signaux) et redéployer.
3. Parce que le pair qui envoie le premier `FIN` (fermeture active) passe par `TIME_WAIT` pour absorber les retransmissions et segments retardés ; le côté passif passe par `CLOSE-WAIT` puis `LAST-ACK`.
4. Parce que 1472 + 20 (IP) + 8 (ICMP) = 1500 octets, la MTU Ethernet ; si la MTU réelle est plus basse (tunnel, VXLAN, WireGuard) ou si `DF` interdit la fragmentation et que l'ICMP est filtré, le paquet est perdu.
5. `-l` filtre les sockets en écoute ; `-t` affiche les connexions TCP établies ou en cours. `-i` ajoute les paramètres internes (RTT, cwnd, retrans, files), indispensables pour distinguer un problème réseau d'un problème de lecture applicative.

</details>

> **À retenir**
>
> - **`ss -tinp`** relie une socket à une application et à ses files ; `LISTEN`/`SYN-RECV`/`CLOSE-WAIT`/`TIME_WAIT` racontent une histoire précise.
> - **Un `send()` réussi n'est pas une livraison** : buffers, fenêtre, retransmissions et `fsync` applicatif comptent.
> - **MTU, backlog, `rwnd` et `cwnd`** sont les réglages à vérifier avant de toucher aux `sysctl` globaux.

# Module 6 — DNS, TLS et HTTP de bout en bout

> **Objectifs**
>
> - Comprendre la résolution de noms Linux : `nsswitch.conf`, `resolv.conf`, `systemd-resolved`, cache et TTL.
> - Lire les enregistrements DNS et diagnostiquer NXDOMAIN, SERVFAIL, timeouts et boucles de résolution.
> - Expliquer TLS 1.3, chaîne de certification, SNI, ALPN, mTLS et vérification d'un certificat.
> - Diagnostiquer une requête HTTP avec `curl`, `openssl s_client`, `tcpdump` et les logs du serveur.

**Durée** : 4 h · **Prérequis** : module 5 · **Atelier inclus**.

## 6.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : module 5, savoir lire une adresse IP et un port, et utiliser `curl` ou `dig` au moins une fois ; le handshake TLS et HTTP sont expliqués étape par étape.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| DNS / résolveur | Annuaire distribué nom → adresse / serveur qui interroge la hiérarchie et met en cache | Une résolution lente ou un cache périmé ajoute de la latence ou envoie vers la mauvaise adresse |
| Résolveur récursif / faisant autorité | Interroge racine, TLD et zones / détient la réponse officielle d'une zone | Un `SERVFAIL` ou timeout ne dit pas si le client, le récursif ou l'autorité est fautif |
| TTL | Durée de vie d'une réponse en cache | Après un changement, le trafic peut rester sur l'ancienne adresse jusqu'à expiration |
| A / AAAA / CNAME | Enregistrement IPv4 / IPv6 / alias vers un autre nom | Une réponse multiple ou un alias mal ciblé change la latence et la disponibilité |
| NXDOMAIN / SERVFAIL | Le nom n'existe pas / le résolveur n'a pas pu répondre | Deux causes différentes : ne pas conclure à un problème réseau unique |
| TLS | Protocole qui chiffre, intègre et authentifie une connexion | Protège l'ordre ou la requête, mais ne remplace pas l'autorisation applicative |
| Chaîne de certification | Certificat serveur → intermédiaires → CA racine de confiance | Une chaîne incomplète fait échouer le client même si le certificat est valide |
| SAN / SNI | Noms autorisés dans le certificat / nom envoyé en clair pour choisir le certificat | Un certificat bon pour `www` ne couvre pas `api`, même sur la même IP |
| ALPN | Négociation du protocole applicatif pendant TLS (h2, http/1.1) | Détermine si la connexion utilise HTTP/2 ou HTTP/1.1 |
| mTLS | TLS mutuel avec certificat client et serveur | Authentifie les sessions de trading dans les deux sens |
| HTTP/1.1, HTTP/2, HTTP/3 | Protocoles de requête/réponse, multiplexés ou sur QUIC/UDP | Les files HOL, la réutilisation de connexion et le proxy changent la latence |
| keep-alive / proxy | Réutilisation d'une connexion TCP / intermédiaire qui retransmet la requête | Réduit le coût des handshakes mais ajoute des timeouts et du buffering |
| `curl -w` | Expose les temps par phase : DNS, TCP, TLS, premier octet, total | Localise la couche lente sans deviner |

### Schéma : diagnostic dans l'ordre des couches

```text
nom -> getent/dig -> résolveur -> racine -> TLD -> autorité -> cache (TTL)
                                   | échec : NXDOMAIN, SERVFAIL, timeout
                                   v
IP -> route -> TCP (SYN/SYN-ACK/ACK) -> TLS (ClientHello/SNI/ALPN/certificat)
                                         | échec : chaîne, SAN, date, mTLS
                                         v
HTTP requête -> proxy/serveur -> réponse -> TTFB -> total
coût total ≈ DNS + TCP + TLS + attente serveur (+ réseau/proxy)
```

> **En production / hedge fund** — Sur le chemin critique, on évite une résolution DNS à chaque requête : les IP sont résolues et renouvelées de façon contrôlée, le TTL est surveillé, et les clients réutilisent les connexions TCP/TLS. Les certificats, leur expiration, leur chaîne et les SAN sont supervisés ; les sessions vers la venue sont en mTLS. Un proxy ou un load balancer doit être inclus dans le budget de latence et ses timeouts documentés.
>
> **Erreur de débutant** — Désactiver la vérification TLS « pour que ça marche », oublier le cache négatif/positif après un changement DNS, ou conclure « DNS cassé » alors que `curl` échoue au TCP ou au TLS. Un nom résolu vers une IP ne garantit pas que le port, le certificat et le serveur HTTP répondent.
>
> **À savoir expliquer** — L'ordre de diagnostic DNS → TCP → TLS → HTTP, la différence entre NXDOMAIN, SERVFAIL et timeout, le rôle de SNI, SAN, ALPN et mTLS, et pourquoi HTTP/2 peut souffrir du HOL sur une perte. Expliquez aussi pourquoi le DNS et les handshakes coûtent de la latence en production.

Le **DNS** est une base distribuée hiérarchique : les résolveurs récursifs interrogent les serveurs racine, les TLD et les serveurs faisant autorité, puis mettent en cache les réponses pendant leur **TTL**. Sur Linux, `/etc/resolv.conf`, `nsswitch.conf` et des résolveurs locaux (systemd-resolved, dnsmasq) déterminent l'ordre de résolution ; `ndots`, les domaines de recherche et les timeouts expliquent des résolutions lentes ou inattendues. Un cache DNS peut masquer un changement ou prolonger une panne : après une migration, le TTL compte autant que l'enregistrement.

**TLS** fournit confidentialité, intégrité et authentification du serveur via un certificat et une chaîne de confiance (CA racine, intermédiaires, nom, dates, usages). Le handshake négocie version, suites cryptographiques et clés de session ; **mTLS** ajoute l'authentification du client. Les erreurs classiques viennent d'une chaîne incomplète, d'un nom différent (SNI, SAN), d'une horloge décalée ou d'une révocation non vérifiée. TLS ne protège que le transport : il ne remplace pas l'autorisation applicative.

**HTTP** ajoute méthodes, en-têtes, statuts, corps, keep-alive, compression et versions (HTTP/1.1, HTTP/2, HTTP/3/QUIC). Un proxy ou un load balancer peut modifier les timeouts, la taille des en-têtes, le buffering et la réutilisation de connexions. Le diagnostic doit suivre l'ordre : résolution DNS, connectivité TCP, handshake TLS, requête HTTP, réponse et temps par étape. Le module montre comment utiliser `dig`, `curl`, `openssl` et les journaux pour localiser précisément la couche fautive.

## 6.1 La résolution de noms sur Linux

Une application appelle `getaddrinfo()`. La glibc consulte `nsswitch.conf` (`hosts: files dns myhostname` selon la distribution), puis `/etc/hosts`, puis les résolveurs de `/etc/resolv.conf`. Avec `systemd-resolved`, `resolv.conf` pointe souvent vers `127.0.0.53` et le résolveur gère cache, DNS par lien et `resolvectl`. Un conteneur ou un service peut avoir un `resolv.conf` différent : vérifiez toujours celui du processus (`/proc/<pid>/root/etc/resolv.conf`) et pas seulement celui de votre shell.

```bash
cat /etc/nsswitch.conf | grep '^hosts'
cat /etc/resolv.conf
resolvectl status 2>/dev/null | head -40
getent hosts example.com
```

Les options de `resolv.conf` comptent : `ndots:5` force l'essai des suffixes de recherche avant le nom absolu, ce qui génère des requêtes inutiles pour un FQDN sans point final ; `timeout` et `attempts` déterminent le temps avant échec ; `rotate` répartit les requêtes entre serveurs. Pour un nom externe, préférez un FQDN terminé par un point dans les scripts (`example.com.`) ou réglez `ndots` avec discernement.

Les enregistrements utiles sont `A`/`AAAA` (adresse), `CNAME` (alias), `MX` (mail), `TXT` (SPF/DKIM/vérification), `SRV` (service/port/cible), `NS` (serveurs autoritaires), `SOA` (série, TTL négatif), `CAA` (autorités de certification autorisées). Le TTL indique combien de temps un cache peut conserver la réponse ; il est ignoré par les caches négatifs selon le `SOA` minimum.

```bash
dig example.com A +noall +answer
dig example.com AAAA +short
dig example.com MX +short
dig +trace example.com 2>/dev/null | head -30
dig @1.1.1.1 example.com A
dig +norecurse @a.iana-servers.net example.com A
```

`SERVFAIL` indique que le résolveur a échoué (DNSSEC invalide, upstream injoignable, boucle) ; `NXDOMAIN` est une réponse autoritaire « le nom n'existe pas » ; un timeout n'est pas la même chose qu'un NXDOMAIN. `dig +trace` suit la délégation depuis la racine. `resolvectl query` peut montrer quel serveur a répondu.

**Pièges** : un cache local (systemd-resolved, navigateur, résolveur applicatif) peut masquer un changement DNS ; `dig` interroge un serveur précis et ne prouve pas ce que voit l'application ; un `search` multiple et `ndots` élevé peuvent transformer un nom court en plusieurs requêtes ; les conteneurs Kubernetes ont un `ndots:5` et des suffixes `svc.cluster.local` qui expliquent des résolutions lentes.

### 6.1.1 Anatomie d'une résolution récursive et rôle du cache

Un résolveur **récursif** fait le travail pour le client : il demande au serveur racine la délégation du TLD (`NS`, parfois avec des enregistrements « glue »), interroge le serveur du TLD qui délègue le domaine, puis le serveur faisant autorité qui répond `A`/`AAAA`. Le client est un simple **stub** : une requête récursive, une réponse finale. Les serveurs racine sont répliqués par anycast sous une même adresse.

Chaque réponse porte un **TTL** que le résolveur décrémente en cache ; une réponse négative (`NXDOMAIN`/`NODATA`) suit le `minimum` du `SOA` pour éviter de marteler les autorités. Les requêtes voyagent en UDP ; si la réponse est trop grande, le bit `TC` force un nouvel essai en TCP, et EDNS0 annonce une taille de buffer (souvent 1232 octets contre la fragmentation). `resolv.conf` essaie les résolveurs séquentiellement avec `timeout`/`attempts`, et `systemd-resolved` gère un DNS par lien avec des domaines de routage (`~corp.example`). Avec `ndots:5`, un nom sans point final déclenche d'abord les suffixes de `search`, ce qui multiplie les requêtes avant le FQDN absolu.

## 6.2 TLS : identité, chiffrement et vérification

TLS protège l'intégrité et la confidentialité d'une connexion et authentifie le serveur par un certificat. Le client vérifie que le certificat est signé par une autorité de confiance (`/etc/ssl/certs`), que le nom demandé figure dans le `subjectAltName` (SAN) et que la date de validité est bonne. Le **SNI** permet à un serveur d'héberger plusieurs noms sur une même IP ; l'**ALPN** négocie le protocole applicatif (`h2`, `http/1.1`). TLS 1.3 réduit le handshake à un aller-retour (0-RTT possible mais avec des risques de rejeu).

```bash
openssl s_client -connect example.com:443 -servername example.com -alpn h2 </dev/null
openssl s_client -connect example.com:443 -servername example.com -showcerts </dev/null | head -60
openssl x509 -in /etc/ssl/certs/ca-certificates.crt -noout -subject -issuer 2>/dev/null | head
```

Dans la sortie de `s_client`, vérifiez `Verify return code: 0 (ok)`, `protocol`, `cipher`, `ALPN protocol` et la chaîne de certificats. Un certificat auto-signé échoue à la vérification sauf si sa CA est ajoutée explicitement (`--cacert` ou `SSL_CERT_FILE`). Ne désactivez pas la vérification en production (`curl -k`, `verify=False`) : cela masque une attaque par homme du milieu et empêche de détecter une expiration.

**mTLS** ajoute un certificat client : le serveur demande et vérifie un certificat côté client. C'est utile pour les communications entre services et zéro confiance, mais il faut gérer la distribution, la rotation et la révocation (CRL/OCSP, ou certificats courts avec SPIFFE/SPIRE). Le nom du serveur peut différer de l'hôte contacté : vérifiez le SAN et utilisez `--resolve` ou un fichier `--connect-to` pour tester sans modifier `/etc/hosts`.

### 6.2.1 TLS 1.3, chaîne de confiance et modes d'échec

En TLS 1.3, le client envoie un `ClientHello` avec versions, part de clé éphémère (`key_share`), SNI et ALPN ; le serveur répond `ServerHello` avec sa part, puis certificat, preuve de possession de la clé et fin de handshake voyagent chiffrés. Le handshake tient en un aller-retour ; l'option 0-RTT autorise des données rejouables, donc à réserver aux requêtes idempotentes. Les clés de session dérivent d'un Diffie-Hellman éphémère (confidentialité persistante) et le chiffrement utilise AEAD (AES-GCM ou ChaCha20-Poly1305).

La validation d'un certificat cumule quatre contrôles : chaîne signée jusqu'à une racine du magasin de confiance, nom présent dans le `subjectAltName`, dates `notBefore`/`notAfter` valides, et `extendedKeyUsage` autorisant `serverAuth`. Un certificat peut être cryptographiquement sain mais refusé si l'hôte omet l'intermédiaire : `openssl s_client -showcerts` montre la chaîne et `openssl verify -CAfile` la vérifie hors ligne. Une horloge décalée donne un faux « expiré », et un SAN `www.example.com` ne couvre pas `api.example.com` malgré un `CN` court. La révocation CRL/OCSP est souvent en échec ouvert : certificats courts et rotation automatisée limitent le risque.

## 6.3 HTTP en pratique : versions, proxy et timeouts

`curl -v` montre la résolution, la connexion TCP, le handshake TLS, la requête et les en-têtes de réponse. Pour une URL HTTPS, `curl` utilise le proxy (`http_proxy`, `https_proxy`, `no_proxy`, `ALL_PROXY`) ou la configuration système ; un proxy mal configuré produit des erreurs `Failed to connect to ... port ...` ou des `407 Proxy Authentication Required`. Vérifiez le proxy effectif et la résolution séparément.

```bash
curl -v --max-time 10 https://example.com/ 2>&1 | head -60
curl -sS -D - -o /dev/null https://example.com/
curl --http1.1 -sS -o /dev/null -w '%{http_version} %{http_code} %{time_total}s\n' https://example.com/
curl --http2 -sS -o /dev/null -w '%{http_version} %{http_code} %{time_total}s\n' https://example.com/
curl --resolve example.com:443:93.184.216.34 https://example.com/ -o /dev/null
```

HTTP/1.1 utilise des connexions keep-alive ou une requête par connexion ; HTTP/2 multiplexe plusieurs flux sur une connexion TCP avec HPACK, mais peut souffrir du **head-of-line blocking TCP** ; HTTP/3 repose sur QUIC/UDP et réduit cette dépendance. Les timeouts (`--connect-timeout`, `--max-time`), la taille maximale de réponse et la gestion des redirections (`-L`) évitent des diagnostics interminables.

Codes et symptômes : `401/403` (authentification/autorisation), `404` (ressource), `429` (rate limit), `502/503/504` (proxy/upstream), `timeout` (réseau, DNS, firewall ou application bloquée), `SSL certificate problem` (chaîne, SAN, date, magasin de confiance). Ne concluez jamais « c'est le réseau » avant d'avoir isolé : `getent hosts <nom>`, `nc -vz <ip> <port>`, `curl`, puis capture des paquets.

### 6.3.1 Décomposer latence, proxy et multiplexage

`curl -w` découpe le temps : `time_namelookup` (DNS), `time_connect` (TCP), `time_appconnect` (TLS), `time_pretransfer` et `time_starttransfer` (premier octet applicatif). Si `time_connect` domine, cherchez routage, SYN perdu ou pare-feu ; si `time_appconnect` domine, inspectez TLS et certificats ; si `time_starttransfer` domine, l'application ou une base en amont est lente. Un proxy HTTPS établit un tunnel `CONNECT hôte:443` : il voit la cible et le SNI, mais TLS reste de bout en bout ; vérifiez `https_proxy` et `no_proxy` séparément du DNS.

HTTP/1.1 réutilise une connexion keep-alive mais traite une requête à la fois. HTTP/2 multiplexe des flux, compresse les en-têtes avec HPACK et applique un contrôle de flux par flux ; une perte TCP bloque tous les flux (head-of-line). HTTP/3 déplace ce multiplexage dans QUIC sur UDP, avec des flux indépendants et des handshakes plus courts. `--resolve` force une IP sans modifier DNS pour isoler un cache ou une répartition ; `--connect-timeout` et `--max-time` bornent les phases bloquantes.

## 6.4 Atelier — diagnostiquer DNS, TLS et HTTP dans l'ordre

**Objectif** : suivre une panne de bout en bout avec des preuves.

1. Vérifiez la résolution et la route indépendamment de l'application :

```bash
dig +short app.example.com
getent ahosts app.example.com
ip route get 198.51.100.20
curl -v --connect-timeout 3 https://app.example.com/ 2>&1 | head -40
```

2. Générez un certificat auto-signé avec SAN et lancez un serveur TLS local pour comprendre la vérification :

```bash
openssl req -x509 -newkey rsa:2048 -nodes -days 1 \
  -keyout /tmp/lab.key -out /tmp/lab.crt \
  -subj '/CN=lab.local' -addext 'subjectAltName=DNS:lab.local'
openssl s_server -accept 8443 -cert /tmp/lab.crt -key /tmp/lab.key -www &
SPID=$!
sleep 1
curl -v --resolve lab.local:8443:127.0.0.1 https://lab.local:8443/ --max-time 5 2>&1 | head -40
curl -v --cacert /tmp/lab.crt --resolve lab.local:8443:127.0.0.1 https://lab.local:8443/ --max-time 5 2>&1 | head -20
kill $SPID
```

Sans `--cacert`, `curl` doit refuser le certificat (auto-signé). Avec `--cacert`, il doit réussir si le SAN est `lab.local`. Regardez aussi `openssl s_client -connect 127.0.0.1:8443 -servername lab.local </dev/null` avant de tuer le serveur, ou relancez-le dans un autre terminal.

3. Testez HTTP/1.1 et HTTP/2 sur un site public, puis comparez les temps de connexion, TLS et premier octet avec `curl -w` :

```bash
curl -sS -o /dev/null -w 'dns=%{time_namelookup} tcp=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total}\n' https://example.com/
```

4. **Scénario de panne** : un client reçoit `curl: (6) Could not resolve host`. Vérifiez `resolv.conf`, `getent`, `dig` vers le résolveur, puis `dig` directement vers un serveur public. Si `dig` public fonctionne mais pas le résolveur local, suspectez DNS local/policy/conteneur ; si rien ne fonctionne, vérifiez route, pare-feu UDP/TCP 53 et le proxy. Rédigez la séquence de commandes qui prouve chaque hypothèse.

**Critères de réussite** : vous savez distinguer un échec DNS, un échec TCP (port fermé/filtré), un échec TLS (chaîne/SAN/date) et un échec HTTP applicatif, avec une commande et une preuve pour chaque couche.

### Lecture pas à pas de l'atelier 6 et des commandes de diagnostic

| Étape / commande | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `dig +short` / `getent ahosts` | Interroge le résolveur et suit l'ordre de `nsswitch.conf` | Une ou plusieurs adresses, ou un échec explicite | `dig` et `getent` peuvent utiliser des résolveurs ou caches différents |
| `ip route get <ip>` | Montre la route réellement choisie et l'interface de sortie | Route cohérente avec l'IP résolue | Une route absente ou via une interface `down` échoue avant TCP |
| `curl -v --connect-timeout 3` | Déroule la séquence DNS, TCP, TLS et HTTP | Messages `Connected to`, `TLS handshake`, en-tête HTTP | Un timeout global masque la phase fautive : lisez les lignes intermédiaires |
| `openssl req ... -addext SAN` | Crée un certificat auto-signé pour `lab.local` | Fichiers `lab.crt` et `lab.key` | Sans SAN correct, le client refuse même avec le bon CN |
| `openssl s_server` + `curl --resolve` | Sert TLS localement et force la résolution vers `127.0.0.1` | `curl --cacert lab.crt` réussit ; sans `--cacert`, il refuse | Tester sur `127.0.0.1` sans `--resolve` casse le nom vérifié |
| `curl -w 'dns=... tcp=... tls=... ttfb=...'` | Mesure le coût de chaque phase | Les temps montrent quelle phase domine | Un TTFB élevé peut venir du serveur ou d'un proxy, pas du réseau |
| Scénario `Could not resolve host` | Compare `resolv.conf`, `getent`, `dig` local/public et la route | Isole cache, résolveur, zone ou pare-feu 53 | Le nom peut être en cache négatif ou bloqué par une politique DNS |
| Critère de réussite | Produit une preuve par couche | Commande + sortie distinguant DNS, TCP, TLS et HTTP | Ne pas conclure « réseau » sans avoir éliminé les couches suivantes |

Dans l'atelier, commencez par vérifier que l'horloge est correcte avant d'incriminer TLS : un certificat peut être refusé pour une date invalide. Pour un échec HTTP derrière proxy, vérifiez aussi les variables `HTTP_PROXY`/`HTTPS_PROXY` et les timeouts du proxy.

## 6.5 Quiz

1. Pourquoi `getent hosts` et `dig` peuvent-ils donner des résultats différents ?
2. Quelle différence entre `NXDOMAIN`, `SERVFAIL` et un timeout DNS ?
3. Pourquoi un certificat valide pour `www.example.com` est-il refusé pour `api.example.com` ? Quel champ le contrôle ?
4. À quoi servent SNI et ALPN lors d'un handshake TLS ?
5. Pourquoi HTTP/2 peut-il être plus lent qu'HTTP/3 sur un réseau avec perte de paquets ?

<details>
<summary>Réponses</summary>

1. `getent` suit `nsswitch.conf` (`/etc/hosts`, DNS, résolveur système) tandis que `dig` interroge directement un serveur DNS et ne consulte pas `/etc/hosts` par défaut ; leurs caches et options diffèrent.
2. `NXDOMAIN` est une réponse autoritaire indiquant que le nom n'existe pas ; `SERVFAIL` indique un échec de résolution (DNSSEC, upstream, boucle) ; un timeout signifie qu'aucune réponse n'est revenue dans le délai.
3. Parce que le nom demandé n'est pas dans le `subjectAltName` du certificat. `CN` seul n'est plus suffisant pour les navigateurs modernes ; il faut un SAN `DNS:api.example.com`.
4. SNI indique au serveur quel nom de site le client cherche à joindre avant de présenter le certificat ; ALPN négocie le protocole applicatif (`h2`, `http/1.1`, `h3`) pendant le handshake.
5. Parce que HTTP/2 multiplexe sur une seule connexion TCP : une perte de paquet bloque la livraison de tous les flux (head-of-line TCP), alors que QUIC/HTTP/3 gère chaque flux indépendamment au-dessus d'UDP.

</details>

> **À retenir**
>
> - **Séparez DNS, TCP, TLS et HTTP** : à chaque couche sa commande et sa preuve (`dig`/`getent`, `nc`/`ss`, `openssl s_client`, `curl -v`).
> - **TLS vérifie une chaîne, un SAN et une date** ; `-k` ou `verify=False` masquent le problème au lieu de le résoudre.
> - **`resolv.conf` et `nsswitch.conf`** varient selon le processus et le conteneur ; vérifiez ceux du service concerné.

# Module 7 — Pare-feu, NAT, conntrack et nftables

> **Objectifs**
>
> - Comprendre le chemin d'un paquet dans netfilter : hooks, priorités, tables et chaînes.
> - Écrire un ensemble de règles `nftables` lisible, atomique et filtrable (`inet`), avec compteurs.
> - Maîtriser `ct state` (`established`, `new`, `related`, `invalid`) et le NAT source/destination.
> - Diagnostiquer un flux bloqué sans vider le ruleset de production.

**Durée** : 4 h 30 · **Prérequis** : modules 4 et 5 · **TP associé** : TP 5.

## 7.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 4 et 5, savoir lire une adresse IP, un port, une route et l'état d'une socket ; les hooks netfilter et conntrack sont introduits ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Netfilter / hook | Points d'accrochage du noyau sur le chemin d'un paquet (prerouting, input, forward, output, postrouting) | Détermine à quel moment et sur quel trafic une règle s'applique |
| nftables | Langage et outil pour programmer tables, chaînes et règles | Permet un ruleset atomique, lisible et sans chevauchement de plusieurs outils |
| Table / chaîne / règle | Groupe de chaînes / suite ordonnée de règles rattachée à un hook et une priorité / condition + verdict | Une règle dans la mauvaise chaîne ou trop tôt dans l'ordre ne protège rien |
| Verdict | Décision finale ou intermédiaire : `accept`, `drop`, `reject`, `jump`, `return` | `drop` silencieux vs `reject` (RST/ICMP) change le diagnostic et le ressenti client |
| Priorité | Ordre d'exécution des chaînes sur un même hook | Une chaîne `drop` traitée avant une chaîne d'acceptation gagne |
| Conntrack / `ct state` | Table des connexions suivi par le noyau : `new`, `established`, `related`, `invalid` | Autoriser `established,related` couvre le retour ; le trafic `new` doit être explicitement permis |
| NAT source / `masquerade` | Réécrit l'adresse source à la sortie | Permet à un réseau privé de sortir ; `masquerade` suit l'adresse dynamique de l'interface |
| DNAT / port forwarding | Réécrit la destination vers un service interne | Ne suffit pas si le retour, la route ou le forwarding ne sont pas autorisés |
| Ensemble (`set`) / map | Liste ou table de correspondance évaluée efficacement | Utile pour de grandes listes d'adresses/ports ; à maintenir et versionner |
| Flush atomique | Remplacement complet du ruleset en une transaction | Évite une fenêtre où le serveur n'a plus aucune règle ou se coupe de l'admin |
| `rp_filter` / routage asymétrique | Filtre de chemin inverse / retour par un autre chemin que l'aller | Peut rejeter du trafic légitime multi-homed ou NATé |
| Politique par défaut | Verdict appliqué quand aucune règle ne correspond | Une politique `drop` est la base d'un filtrage sûr |

### Schéma : hooks et traversée d'un paquet routé

```text
entrée réseau -> prerouting -> [routage] -> input -> processus local
                                |
                                +-> forward -> postrouting -> sortie réseau
processus local -> output -> [routage] -> postrouting -> sortie réseau

NAT source (masquerade) : postrouting
NAT destination           : prerouting / output
conntrack                 : suit le flux avant les règles ; le retour est "established"
```

> **En production / hedge fund** — Le ruleset est versionné et appliqué atomiquement, avec une politique par défaut `drop`, des règles explicites pour les flux métier et un accès de management protégé par une règle et une source précises. Les compteurs et logs limités (rate limit) servent au diagnostic sans saturer le disque ou noyer les journaux. Conntrack est dimensionné et surveillé : une table pleine fait perdre des paquets valides et peut couper les sessions de trading.
>
> **Erreur de débutant** — Faire `flush ruleset` sur une session SSH de production, croire qu'un `accept` dans `input` empêche une autre chaîne de `drop` sur le même hook, ou oublier `established,related` pour le retour. Ajouter un `log` sans limite ou un `reject` sur un flux sensible complique aussi l'incident.
>
> **À savoir expliquer** — L'ordre des hooks et des chaînes, pourquoi `ct state established,related` est indispensable mais ne remplace pas une règle `new`, la différence entre `masquerade`, `snat` et `dnat`, et comment diagnostiquer un flux bloqué sans vider le ruleset. Expliquez aussi l'effet d'un paquet asymétrique et de `rp_filter`.

**Netfilter** est le cadre du noyau qui place des points d'accrochage (hooks) sur le chemin d'un paquet : entrée, forwarding, sortie, pré et post-routage. **nftables** est le langage et l'outil qui programment ces hooks sous forme de tables, chaînes et règles. Une table regroupe des chaînes ; une chaîne a un type (filter, nat, route), un hook et une priorité ; les règles sont évaluées dans l'ordre et peuvent accepter, rejeter, abandonner ou sauter vers une autre chaîne. Un paquet peut traverser plusieurs hooks et plusieurs chaînes.

Le suivi de connexion (**conntrack**) enregistre l'état des flux (nouveau, établi, lié, invalide) et permet des règles stateful : autoriser les réponses d'une connexion sortante sans ouvrir tous les ports. **NAT** source réécrit l'adresse de sortie (masquerade), NAT destination redirige vers un service interne, et le port forwarding combine les deux. Le NAT dépend de conntrack et de l'ordre des hooks : une règle mal placée ou un paquet asymétrique peut casser une connexion.

Un pare-feu utile combine une politique par défaut restrictive, des règles explicites pour les services nécessaires, du rate limiting, de la journalisation et une procédure de test. Les tables et ensembles nftables permettent de traiter de grands ensembles d'adresses ou de ports efficacement, mais la lisibilité et la réversibilité comptent : une règle appliquée à chaud peut couper l'accès d'administration. Le module montre comment lire les règles réellement chargées, suivre conntrack et diagnostiquer un paquet bloqué sans désactiver tout le filtrage.

## 7.1 Netfilter et nftables : le modèle

Netfilter est le cadre du noyau qui place des points d'accroche (**hooks**) sur le chemin des paquets :

| Hook | Moment | Cas typique |
|---|---|---|
| `prerouting` | après réception, avant la décision de routage | DNAT, marquage, filtrage d'entrée brut |
| `input` | paquet destiné à la machine locale | filtrer les services exposés |
| `forward` | paquet routé vers une autre machine | filtrer le transit entre zones |
| `output` | paquet produit par la machine | filtrer le trafic sortant |
| `postrouting` | après routage, avant émission | SNAT/masquerade, QoS |

`nftables` remplace `iptables`/`ip6tables`/`arptables`/`ebtables` par une unique syntaxe. Il utilise des **tables** (famille `ip`, `ip6`, `inet` pour IPv4+IPv6, `bridge`, `netdev`), des **chaînes** avec un hook et une priorité (`priority filter`, `mangle`, `srcnat`, `dstnat` ou un entier), et des **expressions** déclaratives. Un paquet traverse toutes les chaînes du même hook dans l'ordre de priorité. Un `accept` dans une chaîne n'arrête pas les autres chaînes du même hook ; seule la politique ou un verdict final décide.

```bash
sudo nft list ruleset
sudo nft list tables
sudo nft -a list chain inet filter input
```

Écrire un fichier `.nft` et l'appliquer avec `nft -f` est **atomique** : soit toutes les commandes passent, soit aucune. Utilisez `flush ruleset` uniquement dans un namespace ou une machine de lab ; en production, créez ou remplacez une table dédiée (`table inet mon_filtre`) et évitez de mélanger des règles `iptables-nft` et `nftables` sans inventaire. Les tables créées par Docker, Kubernetes/Cilium, libvirt ou fail2ban doivent être identifiées avant toute modification.

Un ensemble `nft` de base :

```nft
table inet filter {
  set admin_nets { type ipv4_addr; flags interval; elements = { 10.0.0.0/8, 192.168.10.0/24 } }
  chain input {
    type filter hook input priority filter; policy drop;
    iifname "lo" accept
    ct state established,related accept
    ct state invalid drop
    ip saddr @admin_nets tcp dport 22 accept
    meta l4proto icmp accept
    counter comment "drops input"
  }
}
```

Les **sets** (listes, intervalles, adresses) sont indexés en O(1) ou logarithmique et se mettent à jour sans réécrire tout le ruleset (`nft add element ...`). Les **maps** et **verdict maps** associent une clé à une valeur ou à une décision (`accept`, `drop`, `jump`), utiles pour les listes noires ou les tables de routage par source. Les **compteurs** et le logging avec `limit rate` évitent de saturer les journaux. `nft monitor trace` et `meta nftrace set 1` dans une règle permettent de tracer un paquet.

### 7.1.1 Ordre réel des hooks, verdicts et atomicité

Les priorités numériques fixent l'ordre dans un même hook : `raw` (-300), `conntrack` (-200), `mangle` (-150), `dstnat` (-100), `filter` (0), `security` (50), `srcnat` (100). Un paquet entrant traverse ainsi `prerouting` (où conntrack le suit et où le DNAT peut réécrire la destination), puis la décision de routage choisit `input` s'il est local ou `forward` s'il transite, avant de finir en `postrouting` pour un éventuel SNAT. Un paquet généré localement passe par `output` puis `postrouting` ; conntrack voit aussi ce flux dans `output`. Comprendre cet ordre explique pourquoi une règle de filtrage placée avant le DNAT voit l'adresse d'origine, tandis qu'une règle placée après voit l'adresse traduite selon la chaîne concernée.

Un verdict `accept` termine la chaîne courante mais ne stoppe pas le parcours des autres chaînes du même hook ni des hooks suivants : seule une politique `drop` en fin de chaîne ou un `drop` explicite rejette définitivement. `nft -f` charge un fichier comme une transaction unique identifiée par une génération : si une ligne échoue, l'ancien ruleset reste actif, ce qui évite un état intermédiaire ; à l'inverse, `flush ruleset` dans la même transaction peut tout effacer si le fichier est incomplet. En production, créez une table dédiée et remplacez-la (`add table` puis `delete table` dans un fichier atomique) plutôt que de vider l'ensemble. La famille `inet` compile les règles pour IPv4 et IPv6, mais un `ip saddr` reste spécifique à IPv4 ; utilisez `meta nfproto ipv4` ou des expressions adaptées pour un filtrage réellement bi-stack.

## 7.2 Conntrack et états

`conntrack` suit les connexions et permet à `ct state` d'être efficace : une règle qui n'autorise que `established,related` laisse revenir les réponses sans ouvrir de port. Les états :

- `new` : premier paquet d'une connexion (SYN TCP, premier UDP/ICMP) ;
- `established` : connexion vue dans les deux sens ;
- `related` : connexion associée (ICMP d'erreur, FTP, etc.) ;
- `invalid` : paquet qui ne correspond à aucune entrée valide (souvent malformé ou hors fenêtre) ;
- `untracked` : paquet explicitement non suivi (`raw`/`notrack`).

La table de conntrack a une taille (`nf_conntrack_max`) et expire les entrées (`nf_conntrack_tcp_timeout_*`). Une table pleine fait chuter des paquets **avant** vos règles de filtrage : surveillez `conntrack -S` et `dmesg`. Les règles NAT créent des entrées conntrack ; un `drop` dans `forward` pour les paquets `invalid` évite de propager des paquets incohérents.

```bash
sudo conntrack -L 2>/dev/null | head
sudo conntrack -S 2>/dev/null | head
sysctl net.netfilter.nf_conntrack_max 2>/dev/null
```

**Asymétrie** : si la réponse ne repasse pas par la machine qui a vu la connexion, conntrack ne peut pas rétablir le NAT et le `forward` peut la rejeter. En multi-homing, utilisez des marques (`ct mark`, `meta mark`), des règles de routage ou évitez le NAT asymétrique.

### 7.2.1 Taille, timeouts et coût mémoire de conntrack

Une entrée conntrack est indexée par le tuple de la connexion (adresses, protocoles, ports, zone) et stockée dans une table de hachage ; elle contient les tuples original et traduit, l'état, les compteurs et des marqueurs. Les timeouts par défaut sont généreux : `nf_conntrack_tcp_timeout_established` vaut souvent 432 000 s (5 jours), `close` 10 s, `syn_sent` 120 s, `udp` 30 s (120 s pour un flux UDP bidirectionnel), `icmp` 30 s. Un serveur qui voit beaucoup de connexions courtes ou de scans garde donc des entrées longtemps alors que l'application a fini ; dimensionnez ces timeouts selon le trafic réel.

La table a une capacité `nf_conntrack_max` (souvent 262 144 sur une machine récente) et un nombre de buckets (`hashsize`) ; quand elle est pleine, le noyau **drop** les paquets nouveaux avant même d'atteindre vos règles nftables et journalise `table full, dropping packet`. `conntrack -S` expose `insert_failed`, `early_drop` et `drop` : ces compteurs qui montent sont une alerte plus fiable que le débit. Chaque entrée coûte quelques centaines d'octets : un million d'entrées représente plusieurs centaines de Mio, à arbitrer avec la RAM. Pour les flux sans état (DNS récursif interne, load balancer en mode transparent), `notrack` évite le coût ; pour les flux à NAT, conntrack reste indispensable.

## 7.3 NAT source, destination et port forwarding

Le **SNAT** réécrit l'adresse source à la sortie (`postrouting` ou `output`) ; `masquerade` choisit dynamiquement l'adresse de l'interface de sortie, utile quand l'IP publique change. Le **DNAT** réécrit la destination à l'entrée (`prerouting`), typiquement pour publier un service ou faire du port forwarding. Le suivi conntrack inverse automatiquement la réécriture dans l'autre sens.

```nft
table inet nat {
  chain postrouting {
    type nat hook postrouting priority srcnat; policy accept;
    oifname "eth0" ip saddr 10.10.0.0/24 masquerade
  }
  chain prerouting {
    type nat hook prerouting priority dstnat; policy accept;
    iifname "eth0" tcp dport 2222 dnat ip to 10.10.0.10:22
    iifname "eth0" tcp dport 8080 dnat ip to 10.10.0.20:80
  }
}
```

Le DNAT seul ne suffit pas : il faut que la machine route vers la destination réelle, que le `forward` l'autorise et que le retour soit routé correctement. Le **hairpin NAT** (un client interne qui accède au service via l'IP publique) exige souvent une règle supplémentaire de SNAT. Les règles de NAT s'appliquent une seule fois par flux, à la création de l'entrée conntrack ; modifier une règle ne casse pas forcément les flux existants (voir `conntrack -D` avec prudence).

### 7.3.1 Réécriture, ports et cas limites du NAT

Quand une règle NAT s'applique, le noyau réécrit l'adresse et parfois le port, ajuste les sommes de contrôle IP/TCP/UDP de façon incrémentale et mémorise la correspondance dans l'entrée conntrack ; au retour, il applique la traduction inverse avant que le paquet n'atteigne le routage ou le filtrage local. Le premier paquet d'un flux crée la correspondance : c'est pourquoi une règle `ct state new` dans une chaîne NAT ne voit ensuite plus les paquets `established`, et pourquoi modifier le ruleset laisse les flux existants sur leur ancienne traduction. `conntrack -D` casse donc les flux actifs ; préférez une purge ciblée et planifiée.

`masquerade` choisit l'adresse de l'interface de sortie et alloue un port source dans la plage des ports éphémères ; en cas de collision de tuple, le noyau essaie un autre port. `snat to <ip>` fige l'adresse, utile quand la sortie doit être stable (allowlist distante), mais échoue si l'interface ou l'adresse change. Un retour mal routé est le piège principal : avec un DNAT vers un serveur interne, le serveur doit renvoyer sa réponse via le routeur NAT, sinon conntrack ne voit jamais le paquet retour et la connexion reste bloquée. Le hairpin ajoute un SNAT pour forcer ce retour par le routeur et éviter que le serveur réponde directement au client interne. En IPv6, le NAT est généralement évité au profit de préfixes routés et de NPTv6 pour la traduction de préfixe ; en IPv4, gardez la table NAT dans une chaîne `prerouting`/`postrouting` distincte du filtrage pour la lisibilité.

## 7.4 TP 5 — Filtrer et NATer un réseau de namespaces

**Objectif** : router deux réseaux de namespaces, n'autoriser que le nécessaire et vérifier le NAT.

1. Créez trois namespaces et deux paires `veth` :

```bash
sudo ip netns add ns-client
sudo ip netns add ns-router
sudo ip netns add ns-server
sudo ip link add veth-c type veth peer name veth-c-r
sudo ip link add veth-s type veth peer name veth-s-r
sudo ip link set veth-c netns ns-client
sudo ip link set veth-c-r netns ns-router
sudo ip link set veth-s netns ns-server
sudo ip link set veth-s-r netns ns-router
```

2. Configurez les adresses, les routes et le forwarding dans le routeur uniquement :

```bash
sudo ip netns exec ns-client ip link set lo up
sudo ip netns exec ns-client ip addr add 10.10.1.2/24 dev veth-c
sudo ip netns exec ns-client ip link set veth-c up
sudo ip netns exec ns-client ip route add default via 10.10.1.1

sudo ip netns exec ns-server ip link set lo up
sudo ip netns exec ns-server ip addr add 10.10.2.2/24 dev veth-s
sudo ip netns exec ns-server ip link set veth-s up
sudo ip netns exec ns-server ip route add default via 10.10.2.1

sudo ip netns exec ns-router ip link set lo up
sudo ip netns exec ns-router ip addr add 10.10.1.1/24 dev veth-c-r
sudo ip netns exec ns-router ip addr add 10.10.2.1/24 dev veth-s-r
sudo ip netns exec ns-router ip link set veth-c-r up
sudo ip netns exec ns-router ip link set veth-s-r up
sudo ip netns exec ns-router sysctl -w net.ipv4.ip_forward=1
sudo ip netns exec ns-router sysctl -w net.ipv4.conf.all.rp_filter=2
```

3. Lancez un serveur HTTP dans `ns-server` :

```bash
sudo ip netns exec ns-server python3 -m http.server 8080 --bind 0.0.0.0 >/tmp/http-lab.log 2>&1 &
SERVER_PID=$!
sleep 1
```

4. Écrivez le ruleset suivant dans `/tmp/lab.nft` et chargez-le **dans `ns-router`** :

```nft
flush ruleset

table inet lab {
  chain input {
    type filter hook input priority filter; policy drop;
    iifname "lo" accept
    ct state established,related accept
    ip protocol icmp accept
  }

  chain forward {
    type filter hook forward priority filter; policy drop;
    ct state established,related accept
    ip saddr 10.10.1.2 ip daddr 10.10.2.2 tcp dport 8080 ct state new accept
    ip protocol icmp accept
    counter comment "forward drops"
  }

  chain output {
    type filter hook output priority filter; policy accept;
  }

  chain postrouting {
    type nat hook postrouting priority srcnat; policy accept;
    ip saddr 10.10.1.0/24 oifname "veth-s-r" masquerade
  }
}
```

```bash
sudo ip netns exec ns-router nft -f /tmp/lab.nft
sudo ip netns exec ns-router nft list ruleset
```

5. Testez depuis `ns-client` :

```bash
sudo ip netns exec ns-client ping -c 2 10.10.2.2
sudo ip netns exec ns-client curl -sS --max-time 5 http://10.10.2.2:8080/ | head -5
sudo ip netns exec ns-client curl -sS --max-time 3 http://10.10.2.2:9999/ || echo "port 9999 bloqué"
```

Le ping et HTTP/8080 doivent fonctionner sans NAT visible côté client ; HTTP/9999 doit être bloqué par la politique `forward`. Dans `/tmp/http-lab.log`, l'adresse source vue par le serveur doit être `10.10.2.1` (le routeur), preuve du masquerade. Vérifiez les compteurs :

```bash
sudo ip netns exec ns-router nft -a list chain inet lab forward
sudo ip netns exec ns-router nft list chain inet lab postrouting
sudo ip netns exec ns-router wc -l /proc/net/nf_conntrack
```

6. **Exercice de panne** : remettez `forward` en `policy accept` et retirez la règle `ct state established,related accept`. Pourquoi le retour HTTP échoue-t-il malgré une règle qui accepte le trafic sortant du client ? Remettez les règles correctes. Ajoutez une règle de log limitée (`limit rate 5/second`) avant le `drop` et lisez `journalctl -k`.

7. Nettoyez :

```bash
sudo ip netns pids ns-server | xargs -r sudo kill
sudo ip netns pids ns-client | xargs -r sudo kill
sudo ip netns pids ns-router | xargs -r sudo kill
sudo ip netns del ns-client || true
sudo ip netns del ns-router || true
sudo ip netns del ns-server || true
rm -f /tmp/http-lab.log /tmp/lab.nft
```

**Critères de réussite** : le client joint le serveur uniquement sur le port autorisé, le serveur voit l'adresse NATée, et vous savez expliquer le rôle de `conntrack`, de `postrouting` et de la politique `forward`.

### Lecture pas à pas du TP 5 et du ruleset nftables

| Étape / commande | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `ip netns add` / `ip link add ... type veth` | Crée les trois namespaces et les deux câbles virtuels | `ns-client`, `ns-router`, `ns-server` existent | Oublier d'activer `lo` ou de placer la bonne extrémité dans le bon namespace |
| `ip addr add` / `ip route add default via` | Configure les adresses et routes de chaque côté | Client et serveur joignent le routeur 10.10.1.1 / 10.10.2.1 | Une route manquante fait échouer avant le pare-feu |
| `ip_forward=1` / `rp_filter=2` | Autorise le routage et tolère un retour asymétrique en lab | Le routeur peut transmettre entre les deux réseaux | Sur un hôte de production, `rp_filter=2` affaiblit la protection anti-spoofing |
| `python3 -m http.server` | Lance un serveur de test dans `ns-server` | Écoute sur le port 8080 | Le serveur doit être lancé **dans** `ns-server`, pas dans le namespace hôte |
| `nft -f /tmp/lab.nft` | Charge atomiquement le ruleset dans `ns-router` | Table `inet lab` chargée, politiques `drop` | Charger la table dans le mauvais namespace ne filtre rien |
| `nft list ruleset` / `nft -a list chain` | Relit les règles réellement chargées et leurs handles | Règles et compteurs présents dans l'ordre attendu | Ne pas vérifier la relecture après chargement |
| `ping` / `curl :8080` / `curl :9999` | Teste ICMP, le port autorisé et le port interdit | 8080 réussit, 9999 est bloqué | Un `reject` renvoie un RST/ICMP ; un `drop` laisse un timeout |
| `/tmp/http-lab.log` | Montre l'adresse source vue par le serveur | Source = `10.10.2.1` (routeur), preuve du masquerade | Lire l'IP privée du client signifie que le NAT ne s'applique pas |
| `wc -l /proc/net/nf_conntrack` | Vérifie que le flux est suivi | Entrées de conntrack pour le flux de test | Une table conntrack pleine casse des flux valides en production |
| Exercice de panne | Retire `ct state established,related` sur `forward` | Le retour HTTP échoue malgré l'aller autorisé | Autoriser un seul sens sans le retour `established` est l'erreur classique |

Documentez chaque verdict par une preuve : règle relue, compteur, log ou capture. En production, testez un ruleset dans un namespace ou une table séparée avant de l'appliquer, et gardez une règle d'administration explicite pour ne pas vous couper l'accès.

## 7.5 Quiz

1. Pourquoi une règle `accept` dans une chaîne `input` n'empêche-t-elle pas une autre chaîne du même hook de bloquer le paquet ?
2. À quoi sert `ct state established,related accept` ? Pourquoi ne dispense-t-il pas d'une règle pour le trafic `new` ?
3. Pourquoi le DNAT seul ne rend-il pas un service accessible depuis une autre machine ?
4. Quelle différence entre `masquerade` et `snat to <ip>` ?
5. Pourquoi `conntrack -L` peut-il montrer des flux qui ne correspondent plus à des connexions applicatives actives ?

<details>
<summary>Réponses</summary>

1. Parce que les chaînes d'un même hook s'exécutent toutes dans l'ordre de priorité ; `accept` termine la chaîne courante mais continue le parcours, sauf verdict final ou politique. Pour arrêter immédiatement, on utilise un verdict adapté ou on structure les chaînes pour que le `drop` ne s'applique pas.
2. Il autorise les paquets de retour d'une connexion déjà vue et les erreurs associées, ce qui est indispensable pour un pare-feu à politique `drop`. Il ne couvre pas le premier paquet d'une nouvelle connexion, qui doit être explicitement autorisé sinon elle ne sera jamais créée.
3. Parce que le paquet réécrit doit être routé vers la destination réelle, traverser `forward` et que le retour doit être routé et filtré ; sans ces étapes, le service reste injoignable. Le DNAT ne fait que réécrire la destination à l'entrée.
4. `snat to <ip>` fixe l'adresse source à une IP précise ; `masquerade` utilise l'adresse de l'interface de sortie et convient aux IP dynamiques (PPP, DHCP), avec un peu plus de surcoût.
5. Parce que conntrack conserve des entrées selon des timeouts (TCP `TIME_WAIT`, UDP, ICMP) même après la fin de l'application, et peut garder des flux expirés ou orphelins jusqu'à leur purge.

</details>

> **À retenir**
>
> - **Politique `drop` + `established,related` + règles `new` explicites** : la base d'un filtrage lisible.
> - **NAT = conntrack** : vérifiez `prerouting`/`postrouting`, le routage et le retour ; `masquerade` pour les IP dynamiques.
> - **Ne videz jamais le ruleset en production** : isolez vos tables, appliquez de façon atomique et lisez les compteurs.

# Module 8 — Capture, traçage et analyse réseau

> **Objectifs**
>
> - Capturer le minimum utile avec `tcpdump` et des filtres BPF précis, sans saturer le système.
> - Lire une capture : handshake TCP, options, retransmissions, `RST`, ICMP, ARP/ND, DNS, TLS.
> - Croiser capture, `ss`, `mtr`/`tracepath`, `strace` et `bpftrace` pour isoler la couche fautive.
> - Appliquer les règles de sécurité et de preuve : portée, durée, taille, conservation.

**Durée** : 3 h 30 · **Prérequis** : modules 4, 5 et 6 · **Atelier inclus**.

## 8.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 4, 5 et 6, connaître le handshake TCP, lire une adresse IP/un port et utiliser `tcpdump` ou `ping` de base ; les flags et anomalies TCP sont expliqués ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Point d'observation | Interface, namespace, hook ou pont où la capture est prise | Un paquet vu dans un namespace peut ne pas être le même que côté hôte |
| Mode promiscuité | La carte remonte aussi les trames qui ne lui sont pas destinées | Utile sur un segment partagé, inutile dans un réseau commuté pour voir tout le trafic |
| Filtre BPF | Programme qui sélectionne les paquets avant copie | Réduit le volume et le coût ; un filtre trop étroit peut cacher la cause |
| `snaplen` | Octets conservés par paquet | 96 octets suffisent pour les en-têtes, pas pour une charge utile complète |
| Fichier pcap / rotation | Fichier de capture / découpage et borne de taille | Une capture illimitée remplit le disque et dégrade le système observé |
| Horodatage de capture | Horloge système ou matérielle associée au paquet | Deux captures de sources différentes ne se comparent pas directement |
| Flags TCP / SEQ / ACK | `SYN`, `ACK`, `FIN`, `RST`, numéros de séquence et d'acquittement | Permettent de suivre handshake, perte, retransmission et fermeture |
| Retransmission / dup ACK | Réémission d'un segment / accusé répété du même numéro | Signature possible d'une perte, mais aussi d'un réseau qui réordonne ou d'une capture incomplète |
| Zero window | Fenêtre de réception annoncée à zéro par le receiver | L'émetteur attend que l'application consomme ses données |
| `RST` | Réinitialisation brusque d'une connexion | Immédiat après `SYN` = port fermé (ou refus) ; son absence avec SYN répétés = filtrage/drop possible |
| ICMP unreachable / fragmentation needed | Message d'erreur réseau / MTU trop petit sur le chemin | Un ICMP filtré crée un trou noir PMTU où les petits paquets passent et les gros bloquent |
| Encapsulation / tunnel | En-tête supplémentaire (VLAN, VXLAN, GRE) qui change ce que l'on voit | Sur un bridge ou un tunnel, la capture montre une trame différente de l'original |
| Preuve / chaîne de conservation | Capture, compteurs, logs et métadonnées horodatées et protégés | Une capture sans contexte ni accès contrôlé n'est pas une preuve exploitable |

### Schéma : lire une panne TCP dans la capture

```text
port ouvert        : SYN -> SYN-ACK -> ACK -> requête -> réponse -> FIN/RST
port fermé         : SYN -> RST (immédiat, aucun écouteur)
port filtré (drop) : SYN -> ... SYN -> ... (aucune réponse ; timeouts)
perte / congestion : réémissions, dup ACK, fenêtre réduite
zero window        : fenêtre annoncée 0, l'émetteur attend le réveil applicatif
MTU blackhole      : handshake et petits paquets OK ; gros paquets bloqués, ICMP absent
```

> **En production / hedge fund** — Une capture est déclenchée pour une durée et un filtre bornés, sur l'interface et le namespace réellement traversés, avec `-s` maîtrisé et un stockage chiffré à accès restreint. On croise la capture avec `ss`, les compteurs NIC/kernel et les journaux applicatifs dans la même fenêtre temporelle. Les captures peuvent contenir des données sensibles ou réglementées : rétention et effacement sont définis à l'avance.
>
> **Erreur de débutant** — Capturer tout sur toutes les interfaces sans borne, lire la charge utile sans regarder les flags, ou conclure à une perte réseau alors que la capture elle-même a droppé des paquets. Comparer deux captures avec des horloges différentes fabrique aussi de fausses latences.
>
> **À savoir expliquer** — Pourquoi le point d'observation change ce que l'on voit, comment distinguer port fermé (`RST`), port filtré (silence) et application lente (zero window), et comment un MTU incohérent crée un trou noir. Expliquez aussi ce qu'un fichier pcap prouve — et ce qu'il ne prouve pas.

Capturer des paquets, c'est choisir un **point d'observation** : quelle interface, quel namespace, quel hook, avec quel filtre et quel horodatage. Un paquet vu sur `eth0` côté hôte n'est pas forcément le même que celui vu dans le namespace du conteneur, et une capture sur un bridge ou un tunnel montre une encapsulation différente. La **promiscuité** permet de voir le trafic qui ne vous est pas destiné sur un segment, mais elle ne garantit pas de voir tout le trafic dans un réseau commuté ou encapsulé.

Une capture est une chronologie de paquets, pas une explication. Il faut lire les couches : Ethernet, IP, TCP/UDP, DNS, TLS (sans déchiffrer le contenu), et reconnaître les symptômes (retransmissions, dup ACK, zero window, RST, ICMP unreachable, fragmentation, MTU). Les filtres de capture BPF réduisent le volume, mais un filtre trop étroit peut masquer la cause ; les fichiers **pcap** avec rotation et taille bornée évitent de remplir le disque, et les horodatages doivent être comparés avec la même base de temps.

La capture se combine avec d'autres preuves : sockets (`ss`), conntrack, routes, voisinage, journaux applicatifs, traces et compteurs noyau. L'analyse doit respecter la confidentialité et le cadre légal : une capture peut contenir des données personnelles ou des secrets ; chiffrez-la, limitez sa rétention et contrôlez l'accès. Le module entraîne à formuler une hypothèse, capturer au bon endroit, lire la preuve et distinguer un problème réseau d'un problème applicatif.

## 8.1 Capturer proprement avec tcpdump

`tcpdump` utilise libpcap et un filtre BPF compilé dans le noyau pour ne remonter que les paquets utiles. Les options essentielles :

- `-i <iface>` : interface (`any` capture toutes les interfaces, mais pas les paquets de loopback sur toutes les versions) ;
- `-nn` : pas de résolution DNS/port, sortie stable et rapide ;
- `-s 0` : capture entière (par défaut depuis longtemps), `-s 96` suffit pour les en-têtes et limite le volume ;
- `-c <n>` : nombre de paquets puis arrêt ;
- `-w fichier.pcap` : écriture binaire, `-r` relecture, `-tttt` horodatage lisible ;
- `-B <Kio>` : buffer de capture, `-Z <user>` : baisse de privilèges après ouverture.

```bash
sudo tcpdump -D
sudo tcpdump -i eth0 -nn -c 20 'tcp port 443'
sudo tcpdump -i any -nn -s 96 -w /tmp/cap.pcap 'host 10.10.0.10 and (tcp port 8080 or icmp)'
sudo tcpdump -nn -tttt -r /tmp/cap.pcap
```

Les filtres BPF se combinent avec `and`, `or`, `not`, parenthèses : `src host`, `dst net 10.10.0.0/16`, `portrange 8000-8100`, `ip[6:2] & 0x1fff != 0` (fragments), `tcp[tcpflags] & (tcp-syn|tcp-ack) == tcp-syn` (SYN seuls), `icmp[icmptype] == icmp-unreach`, `arp`. Écrivez le filtre entre guillemets simples pour que le shell ne l'interprète pas. Un filtre trop large (`tcpdump -i any`) sur un serveur chargé remplit le disque et ajoute de la latence ; bornez toujours par `-c`, `-w` avec `-C`/`-W` en rotation, ou un timeout (`timeout 30 tcpdump ...`).

**Privilèges** : la capture exige `CAP_NET_RAW` (et souvent `CAP_NET_ADMIN`). Plutôt que `sudo` pour tout, accordez la capability au binaire (`setcap cap_net_raw,cap_net_admin=eip /usr/bin/tcpdump`) ou utilisez un groupe dédié avec `dumpcap` (Wireshark). Une capture contient des données sensibles (Session cookies, identifiants en clair, télémetrie) : stockez-la dans un répertoire `0700`, chiffrez-la si elle quitte la machine, et supprimez-la après analyse.

### 8.1.1 Ce que libpcap fait entre la carte et le fichier

`tcpdump` ouvre une socket `AF_PACKET`, attache le filtre BPF compilé côté noyau, puis lit un tampon circulaire de paquets copiés depuis le ring de la NIC. Le filtre s'exécute **avant** la copie vers l'espace utilisateur : `tcp port 443` évite de remonter le reste, mais ne voit que les paquets arrivés jusqu'à la socket. `-s 96` tronque chaque paquet à 96 octets, assez pour IP/TCP et bien moins coûteux ; `-B` dimensionne le tampon. Si l'analyse ne suit pas le débit, libpcap compte des paquets perdus (`pcap_stats`) : ce n'est pas une preuve que le réseau les a perdus.

Le mode promiscuous active `IFF_PROMISC` pour recevoir les trames non destinées sur un segment partagé ; sur un réseau commuté, le switch n'envoie que diffusions et trames pour votre MAC, sauf miroir/VLAN. Une même trame n'a ni la même forme ni le même horodatage sur `eth0` et sur le `veth` d'un conteneur. Les filtres se composent : `ip[6:2] & 0x1fff != 0` cible les fragments et `tcp[tcpflags] & (tcp-syn|tcp-ack) == tcp-syn` les `SYN` purs. `-Z` abandonne les privilèges après l'ouverture.

## 8.2 Lire une capture : TCP, ICMP, DNS, TLS

Ouvrez la capture dans Wireshark/`tshark` pour les protocoles, mais sachez lire les lignes brutes :

```bash
sudo tshark -r /tmp/cap.pcap -q -z io,stat,0
sudo tshark -r /tmp/cap.pcap -Y 'tcp.flags.syn == 1 and tcp.flags.ack == 0'
sudo tshark -r /tmp/cap.pcap -Y 'tcp.analysis.retransmission' -T fields -e frame.time_relative -e ip.src -e ip.dst -e tcp.seq -e tcp.len
sudo tshark -r /tmp/cap.pcap -Y 'dns' -T fields -e frame.time_relative -e dns.qry.name -e dns.flags.rcode
```

Un flux TCP sain montre `SYN`, `SYN-ACK`, `ACK`, puis des segments de données acquittés, puis `FIN`/`FIN-ACK`/`ACK` (ou `RST`). Repérez :

- **retransmissions** (`tcp.analysis.retransmission`) : pertes, latence ou congestion ; corrélez avec `ss -ti` (`retrans`) ;
- **dup ACK / fast retransmit** : perte isolée récupérée sans attendre le timeout ;
- **zero window / window full** : l'application ne lit pas assez vite (voir module 5) ;
- **RST** : port fermé, rejet par un pare-feu stateful ou application qui coupe ;
- **`SYN` sans réponse** : route absente, pare-feu `drop`, MTU/fragmentation, serveur saturé ;
- **ICMP `fragmentation needed`** : PMTU à ajuster ;
- **DNS `SERVFAIL`/timeout** : résolveur, DNSSEC, pare-feu UDP 53.

`tshark` applique des **display filters** (`-Y`) différents des filtres de capture (`-f`) : par exemple `tcp.port == 443 && tls.handshake.extensions_server_name == "example.com"`. Il peut déchiffrer TLS uniquement si vous fournissez la clé de session (`keylog_filename`, `SSLKEYLOGFILE` côté client) ; ne l'activez pas en production sans contrôle d'accès.

### 8.2.1 Numéros de séquence, ACK et diagnostic des pertes

TCP numérote les **octets**, pas les paquets : après un `SYN` de séquence initiale `x`, le premier octet de données porte `x+1` ; un segment de 1 448 octets `SEQ=x+1` est acquitté par `ACK=x+1+1448`. `SYN` et `FIN` consomment aussi un numéro. Wireshark affiche des numéros relatifs à partir de 0, mais `ACK = SEG.SEQ + SEG.LEN` reste la clé pour vérifier qu'aucun octet ne manque.

Une **retransmission** réémet le même numéro de séquence avec les mêmes données, souvent après un `RTO` ou trois `dup ACK` ; un segment **hors séquence** porte un numéro plus élevé et est tamponné avant réassemblage, sans être forcément une perte définitive. Trois `dup ACK` (même `ACK` répété) déclenchent la retransmission rapide et les blocs SACK indiquent les plages reçues. `win=0` signifie que l'application réceptrice ne lit plus ; le pair sonde la fenêtre. Un `RST` peut venir d'un port fermé, d'un `reject` ou d'une application qui coupe ; des `SYN` répétés sans réponse signalent un `drop`, une route absente ou une MTU impossible. La *window scaling* négociée au handshake change la lecture de `win`.

## 8.3 Outils complémentaires : chemins, sockets, syscalls, noyau

`mtr` combine `traceroute` et `ping` par saut ; `tracepath` découvre la PMTU ; `socat` relie des flux pour isoler un problème ; `strace` montre les appels réseau d'un processus ; `perf`/`bpftrace` attrapent des événements noyau sans capturer tout le trafic.

```bash
mtr -rwzc 20 198.51.100.10
tracepath -n 198.51.100.10
socat -v TCP-LISTEN:9001,reuseaddr,fork TCP:127.0.0.1:9000
strace -f -e trace=network -p "$PID" 2>&1 | head -40
sudo bpftrace -e 'kprobe:tcp_retransmit_skb { @[comm] = count(); }'
sudo ss -tinp state established '( sport = :9000 or dport = :9000 )'
```

`mtr` distingue une perte locale d'une perte sur un saut intermédiaire (attention : les routeurs dépriorisent souvent ICMP). `strace` montre les `connect()`, `sendto()`, `recvfrom()`, `setsockopt()` et leurs codes d'erreur (`EAGAIN`, `ECONNREFUSED`, `ETIMEDOUT`). `bpftrace` exige le noyau avec BTF et des privilèges ; utilisez des scripts bornés et lisez la version de `bpftrace`. Ne laissez pas une sonde `kprobe` en production sans test de charge.

### 8.3.1 Croiser les preuves sans se tromper de couche

`strace` relie un appel système à son résultat : `ECONNREFUSED` correspond à un `RST` (port fermé ou `reject`), `ETIMEDOUT` à des `SYN` sans réponse (drop, route, MTU), et un `EAGAIN` sur `recvfrom()` à une socket non bloquante vide. Il ne voit ni les paquets perdus après émission ni le routage : corrélez avec `ss`, `tcpdump` et `ip route get`. Attention au coût de `ptrace` et à `CAP_SYS_PTRACE`/`yama.ptrace_scope`.

`mtr` mesure la latence par saut ; une perte sur un routeur intermédiaire peut venir de son rate limiting ICMP alors que le trafic applicatif passe. La preuve reste la perte sur la destination et la retransmission dans la capture. `bpftrace`/`perf` observent le noyau sans copier les paquets, mais les kprobes varient selon la version et l'instrumentation coûte du CPU ; bornez les scripts et comparez à `ethtool -S` et `nstat`. Comparer deux machines exige des horloges synchronisées (NTP/chrony) ou une trace monotone locale.

## 8.4 Atelier — Réduire une panne réseau à une preuve

**Objectif** : produire une capture courte et une conclusion chiffrée pour trois symptômes : port fermé, perte, MTU trop faible.

1. Préparez un serveur local et un client, puis capturez le handshake et la requête :

```bash
python3 -m http.server 8080 --bind 127.0.0.1 >/tmp/http.log 2>&1 &
HPID=$!
sudo timeout 8 tcpdump -i lo -nn -tttt -s 96 -w /tmp/http.pcap 'tcp port 8080' &
TPID=$!
sleep 1
curl -sS -o /dev/null -w 'code=%{http_code} total=%{time_total}\n' http://127.0.0.1:8080/
wait $TPID || true
kill $HPID
```

Analysez la capture et remplissez un tableau : heure relative, direction, flags, numéro de séquence, taille, acquittement. Identifiez les trois paquets du handshake, la requête HTTP et le `FIN` ou `RST`.

```bash
sudo tcpdump -nn -tttt -r /tmp/http.pcap
command -v tshark >/dev/null && tshark -r /tmp/http.pcap -Y 'tcp.flags.syn == 1' || true
```

2. **Port fermé vs port filtré**. Lancez `curl http://127.0.0.1:9999/` sous capture : un `RST` immédiat signifie port fermé (aucun écouteur) ; un silence avec `SYN` répétés et aucun `RST` évoque un `drop` de pare-feu. Comparez avec `ss -lntp 'sport = :9999'` et, dans un namespace avec `nft`, une règle `drop` vs `reject`.

3. **Perte contrôlée**. Si `netem` est disponible, appliquez une perte de 10 % sur une interface de lab, transférez un fichier et relevez le nombre de retransmissions et le débit. Sinon, documentez la commande et utilisez une capture sur un lien Wi-Fi ou un namespace avec `tc`.

```bash
sudo tc qdisc add dev lo root netem loss 10% 2>/dev/null || echo "netem indisponible"
timeout 6 sudo tcpdump -i lo -nn -w /tmp/loss.pcap 'tcp port 8080' &
sleep 1
curl -sS --max-time 5 -o /dev/null http://127.0.0.1:8080/ || true
sleep 6
sudo tc qdisc del dev lo root 2>/dev/null || true
```

4. **MTU**. Testez `ping -M do -s 1472` puis `ping -M do -s 1400` vers une cible de lab, et lisez `ip link`. Si seul le grand paquet échoue, vérifiez si ICMP `fragmentation needed` est filtré et quelle valeur de MTU/MSS règle le problème.

5. **Restitution**. Rédigez un mini-rapport : symptôme observé, hypothèses testées, commande et preuve (fichier pcap, compteur, ligne de log), conclusion, action corrective, risque de l'action. Supprimez les captures et arrêtez les processus de test.

**Critères de réussite** : vous savez capturer sans capturer tout, distinguer `RST` et `drop`, lire les flags TCP et les retransmissions, et produire une preuve reproductible plutôt qu'une intuition.

### Lecture pas à pas de l'atelier 8 et des captures

| Étape / commande | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `python3 -m http.server 8080` | Lance un serveur local pour générer un flux connu | Serveur prêt avant le `curl` | Un port déjà occupé fait échouer le test sans que la capture le montre |
| `timeout 8 tcpdump -i lo -nn -tttt -s 96 -w /tmp/http.pcap 'tcp port 8080'` | Capture bornée en durée, sans DNS, avec timestamp et `snaplen` réduit | Fichier pcap contenant uniquement le flux 8080 | Sans `timeout`/`-c`, la capture reste active ; un `snaplen` trop petit coupe la charge utile |
| `curl -w 'code=... total=...'` | Génère un échange HTTP et donne le code et la durée | `code=200`, temps total mesuré | En cas de proxy, le flux observé sur `lo` peut ne pas être celui attendu |
| `tcpdump -r /tmp/http.pcap` | Relit la capture et montre les paquets horodatés | Handshake SYN/SYN-ACK/ACK, requête, réponse, FIN/RST | Le timestamp est celui de la capture, pas celui de l'application |
| `tshark ... -Y 'tcp.flags.syn == 1'` | Isole les paquets SYN pour repérer tentatives et réponses | SYN sans SYN-ACK = filtrage/perte ; SYN puis RST = refus | Tshark peut manquer si le filtre d'affichage est mal écrit |
| `ss -lntp 'sport = :9999'` | Vérifie qu'aucun service n'écoute sur le port test | Aucune socket en écoute | `ss` montre l'état local, pas ce que le pare-feu distant laisse passer |
| `tc qdisc add ... netem loss 10%` | Injecte une perte contrôlée pour observer les retransmissions | Augmentation des retransmissions et baisse du débit | Appliquer `netem` sur la mauvaise interface ou oublier de le retirer |
| `ping -M do -s 1472` puis `1400` | Teste la fragmentation et la MTU du chemin | Grand paquet échoue, petit passe → suspecter MTU/ICMP filtré | `ping` local ne teste pas la MTU d'un chemin distant |
| Rapport final | Relie symptôme, hypothèse, commande, preuve et action | Conclusion reproductible avec le pcap et les compteurs | Livrer une capture sans horodatage, filtre ni conclusion n'est pas une preuve |

Dans l'atelier, distinguez toujours une perte réelle d'une perte de capture : vérifiez si le buffer de capture a dropé, si le filtre est trop étroit et si le point d'observation voit bien les deux sens. Une capture réussie ne prouve que ce qui passe à cet endroit précis.

## 8.5 Quiz

1. Pourquoi le filtre BPF est-il préférable à un `grep` sur la sortie de `tcpdump` ?
2. Que signifient un `SYN` répété sans réponse et un `RST` immédiat après un `SYN` ?
3. Pourquoi `tcpdump -i any` peut-il manquer du trafic loopback ou afficher des paquets en double selon la version ?
4. Pourquoi une capture pcap doit-elle être protégée même sur un réseau interne ?
5. Quelle différence entre `mtr` et `tcpdump` pour diagnostiquer une perte ?

<details>
<summary>Réponses</summary>

1. Parce que BPF filtre dans le noyau avant de copier les paquets vers l'espace utilisateur : moins de CPU, moins de volume, moins de paquets perdus par la capture, et la sortie reste lisible.
2. `SYN` répété sans réponse : paquets perdus ou filtrés en `drop` (route, pare-feu, MTU, serveur saturé). `RST` immédiat : port fermé ou rejet explicite (`reject`) par un pare-feu/une application.
3. Selon la version et les interfaces, `any` utilise une capture agrégée qui peut ne pas voir tout le loopback ou dupliquer les paquets sur ingress/egress ; capturez sur `lo` ou l'interface précise pour un diagnostic ciblé.
4. Parce qu'un pcap peut contenir des identifiants, cookies, noms internes et données personnelles ; il doit être stocké avec des droits restrictifs, chiffré hors machine et supprimé après usage.
5. `mtr` mesure la perte et la latence par saut via ICMP/UDP/TCP mais ne montre pas le contenu ni les flags ; `tcpdump` montre les paquets exacts et permet de corréler une perte avec une retransmission ou un `RST`.

</details>

> **À retenir**
>
> - **Filtrez dans le noyau, bornez la capture et lisez les flags** : un pcap court et ciblé vaut mieux qu'un fichier de plusieurs gigaoctets.
> - **`RST` ≠ `drop`**, **retransmission ≠ perte définitive** : corrélez capture, `ss -ti` et compteurs.
> - **Une capture est une donnée sensible** : portée, durée, stockage et suppression sont partie du diagnostic.

# Module 9 — Performance réseau, tuning et exploitation

> **Objectifs**
>
> - Cartographier le chemin de performance : NIC, IRQ, NAPI, qdisc, pile IP/TCP, socket, application.
> - Lire les compteurs avant/après : `ethtool`, `ip -s link`, `/proc/interrupts`, `ss -ti`, `nstat`, `tc -s`.
> - Connaître les réglages utiles (ring buffers, offloads, RPS/RFS/XPS, qdisc, buffers TCP, IRQ) et leurs risques.
> - Mener un test de charge reproductible et distinguer bande passante, latence, pertes et CPU.

**Durée** : 4 h · **Prérequis** : modules 5, 8 et notions de performance Linux · **Atelier inclus**.

## 9.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 5 et 8, notions de performance Linux (CPU, mémoire, compteurs) et de TCP ; les paramètres de performance réseau sont définis ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Chemin de performance | Application → socket → TCP/IP → qdisc → driver → NIC → PCIe → réseau | Le goulot est souvent un étage unique ; optimiser ailleurs ne change rien |
| Ring buffer | Anneau de descripteurs entre la NIC et le kernel | Trop petit = drops ; trop grand = latence de file et mémoire gaspillée |
| IRQ / NAPI / coalescence | Signal de la NIC / alternance interruption-polling / regroupement de paquets | Coalescence réduit le CPU mais ajoute de la latence au premier paquet |
| Affinité IRQ / RSS / RPS / RFS / XPS | Choix du cœur pour les interruptions, la réception et l'émission | Un flux critique sur un cœur saturé ou NUMA distant dégrade le p99 |
| Offloads | Déchargement au matériel : checksum, TSO/GSO, GRO/LRO | Réduit le CPU mais peut masquer la segmentation réelle dans une capture |
| qdisc | File d'attente et politique d'émission (fq, fq_codel, pfifo_fast) | Un buffer trop grand crée du bufferbloat ; fq peut améliorer l'équité |
| BDP | `débit × RTT` : octets en vol nécessaires pour remplir le tuyau | Un buffer ou une fenêtre inférieure au BDP plafonne le débit |
| `rwnd` / `cwnd` | Fenêtre de réception annoncée / fenêtre de congestion calculée par TCP | Une petite fenêtre ou des pertes effondrent le débit d'un flux |
| Congestion control | Algorithme qui ajuste `cwnd` (CUBIC, BBR, etc.) | Détermine la réaction aux pertes et la latence sous charge |
| Bufferbloat | Latence anormale due à des files trop profondes | Un buffer plus grand améliore le débit mais peut ruiner la latence |
| Compteurs avant/après | `ip -s link`, `ethtool -S`, `ss -ti`, `nstat`, `tc -s` en deltas | Seule façon fiable de relier un changement à un effet mesurable |
| Gouverneur CPU / fréquence | Politique de fréquence des cœurs | Une fréquence variable et un CPU occupé faussent les mesures |
| `netem` | Module de latence, gigue et perte artificielles sur une qdisc | Utile en lab, mais précisez le sens et la distribution ; deux côtés = RTT |
| Loopback / `veth` | Interface locale / paire virtuelle sans matériel | Mesure la pile TCP et l'application, pas la NIC, les IRQ matérielles ni le PCIe |

### Schéma : chemin réseau et boucle de mesure

```text
application -> socket (send/recv) -> TCP (cwnd/rwnd) -> IP -> qdisc (file)
   -> driver -> ring -> NIC -> PCIe -> switch -> réseau
   ^                                      |
   +--- IRQ/NAPI/RSS/XPS <-- NIC <--------+
Coût CPU : softirq, copies, checksum, offloads
Mesure : baseline -> changer UNE variable -> delta compteurs + p50/p99 -> rollback
```

> **En production / hedge fund** — On part toujours d'une baseline documentée (kernel, driver, firmware, CPU, gouverneur, IRQ, qdisc, buffers) puis on change une seule variable en mesurant débit, p99, pertes et CPU. Les réglages sont versionnés avec un plan de rollback ; les buffers ne sont pas « poussés au maximum » et les offloads critiques ne sont pas désactivés sans mesurer le coût CPU. Les tests loopback servent à la logique, pas à conclure sur la performance NIC.
>
> **Erreur de débutant** — Copier une liste de `sysctl`, augmenter tous les buffers (bufferbloat), tester uniquement sur `lo`/`veth`, ou comparer des moyennes sur un seul essai. Désactiver un offload pour « voir les paquets » peut sature le CPU et créer la panne que l'on cherchait.
>
> **À savoir expliquer** — Comment on identifie un goulot (CPU, IRQ, ring, fenêtre, qdisc, disque, application), pourquoi un buffer plus grand n'est pas toujours meilleur, ce que sont RSS/RPS/XPS et les offloads, et comment le BDP et le congestion control déterminent le débit. Expliquez aussi les limites d'un test loopback ou `veth`.

La performance réseau se raisonne comme un **chemin** : application, socket, pile TCP/IP, qdisc, driver, NIC, PCIe, switch et réseau. Chaque étage a une capacité, une latence et des files. Un débit faible peut venir d'un CPU saturé, d'une seule file d'interruption, d'un offload mal réglé, d'un petit buffer, d'une fenêtre TCP trop petite, d'une perte ou d'une application qui traite lentement. Augmenter un paramètre sans identifier le goulot déplace souvent le problème.

Les **interruptions** et le **polling** déterminent comment les paquets rejoignent le CPU : coalescence, RSS/RPS/RFS/XPS, affinité des IRQ, `napi`, `busy polling` et `SO_BUSY_POLL` échangent du CPU contre de la latence de réveil. Les **offloads** (checksum, TSO/GSO, GRO) réduisent le coût CPU mais peuvent fausser une capture ou compliquer le diagnostic. Les files `qdisc` (fq, fq_codel, pfifo_fast), les buffers `tcp_rmem`/`tcp_wmem`, la taille des rings et les paramètres de congestion ont des effets différents sur le débit et sur la queue de latence.

La méthode compte plus que les réglages : définir la charge, mesurer avant/après avec des outils fiables (`iperf3`, `wrk`, `perf`, `ss`, `nstat`, `ethtool -S`), changer une variable, vérifier la stabilité et documenter. Le tuning n'est pas une liste de `sysctl` à copier : c'est un arbitrage entre sécurité, stabilité, débit, latence et coût CPU. Le module montre comment construire un profil de performance reproductible et reconnaître les réglages qui aident réellement.

## 9.1 Où passe le temps d'un paquet

Le chemin simplifié d'un paquet entrant est : NIC → DMA dans le **ring buffer** → interruption (ou polling NAPI) → softirq `NET_RX` → pile IP/TCP → file de la socket → réveil de l'application. En sortie : application → socket → TCP/IP → qdisc → driver → NIC (DMA). Chaque étape peut devenir le goulot :

- **NIC/ring** : paquets perdus (`rx_dropped`, `rx_missed_errors`), buffer trop petit ou trop grand (latence) ;
- **IRQ/CPU** : un seul cœur traite toutes les interruptions, `%soft` élevé, `ksoftirqd` saturé ;
- **qdisc** : file d'attente qui déborde (`drops`, `backlog`), bufferbloat ;
- **pile TCP** : fenêtres, retransmissions, `conntrack` plein ;
- **socket/application** : `Recv-Q` plein, application lente, copies mémoire, TLS coûteux.

```bash
ethtool -g eth0
ethtool -k eth0 | grep -E 'tcp-segmentation|generic-receive|generic-segmentation|rx-checksum|tx-checksum'
ethtool -S eth0 | grep -E 'drop|err|miss|fifo|reset'
ip -s link show dev eth0
tc -s qdisc show dev eth0
grep -E 'eth0|enp|ens' /proc/interrupts
mpstat -P ALL 1 5 2>/dev/null | tail -20
```

`ethtool -S` expose les compteurs du driver (noms variables selon le matériel) : `rx_dropped`, `rx_fifo_errors`, `rx_missed_errors`, `tx_dropped`, `tx_timeout`. `ip -s link` donne la vue noyau. `tc -s qdisc` montre les paquets envoyés, perdus et la file `backlog`. `/proc/interrupts` indique sur quel CPU arrivent les IRQ de la NIC ; un `%soft` élevé sur un cœur unique alors que les autres sont idle est un signe classique.

### 9.1.1 Lire les compteurs en deltas et relier le débit au coût CPU

Un compteur absolu ne dit rien : ce qui compte est son **delta par seconde** sur une fenêtre et sa corrélation avec la charge. Prenez deux instantanés espacés de 10 à 60 s, ou utilisez `watch -d -n1`, et distinguez les étages. `rx_missed_errors` et `rx_fifo_errors` (noms selon le pilote) signalent que le ring n'a pas été vidé assez vite : le recouvrement arrive trop tard ou le CPU/PCIe ne suit pas. `rx_dropped` est plus ambigu : il peut venir du ring, mais aussi de la pile (filtrage, protocole inconnu, `netdev_max_backlog` dépassé) ; recoupez avec `nstat -az` (`IpInDiscards`, `IpOutDiscards`, `TcpExtListenOverflows`, `TcpRetransSegs`) et `/proc/softirqs` colonne `NET_RX`. `ethtool -S` est propre au pilote et change de noms après mise à jour : figez la version du pilote dans le rapport.

Le débit de paquets, pas seulement les octets, dimensionne le CPU. Sur Ethernet, une trame minimale de 64 octets occupe 84 octets sur le fil (préambule 8 octets, trame 64, IFG 12) : à 1 Gb/s, cela fait `1e9 / (84*8) ≈ 1,49` million de trames par seconde, et à 10 Gb/s `≈ 14,9` Mpps. À 3 GHz, le budget est d'environ 2 µs par paquet à 1 Gb/s et 0,2 µs à 10 Gb/s : un seul cœur ne peut pas traiter la pile complète à 10 Gb/s, d'où l'importance de RSS, des offloads et du dimensionnement des queues. Un test `iperf3` en gros segments peut saturer 10 Gb/s avec peu de paquets ; un flux de petites requêtes DNS ou HTTP sature beaucoup plus tôt en paquets et en softirq.

Pour le diagnostic, isolez deux mesures : `ethtool -S` et `ip -s link` côté NIC/ring, `nstat` et `/proc/softirqs` côté pile. Si `rx_missed_errors` monte mais que `NET_RX` est faible, cherchez la vitesse de recouvrement (IRQ, PCIe, ring) ; si `NET_RX` sature un cœur, cherchez la répartition (RSS/RPS, affinité, nombre de flux) ; si les compteurs restent propres mais que `ss -ti` montre des retransmissions, le problème est plus loin (qdisc, lien, pair).

## 9.2 Offloads, ring buffers, IRQ et multi-queue

Les **offloads** déléguent au matériel des opérations coûteuses : checksum (`rx`/`tx`), segmentation (`TSO`/`GSO` pour l'envoi, `GRO` pour la réception), `LRO` (à éviter souvent car il peut casser le forwarding), `RSS` (répartition des flux sur plusieurs files). `ethtool -k` montre l'état après négociation ; `ethtool -K` le modifie. En virtualisation, certains offloads sont émulés ou limités par l'hyperviseur ; désactiver `GRO`/`LRO` est parfois nécessaire pour un routeur ou un bridge, au prix du CPU.

```bash
ethtool -l eth0            # canaux disponibles/actifs
ethtool -L eth0 combined 4 # si supporté
ethtool -G eth0 rx 4096 tx 4096
```

Augmenter les **ring buffers** absorbe des rafales mais ajoute de la latence et de la mémoire ; vérifiez `ethtool -g` (maximum et courant) et les drops avant/après. Les **IRQ** peuvent être réparties par `irqbalance` ou manuellement via `/proc/irq/<n>/smp_affinity` et `smp_affinity_list` ; sur les NIC multi-queues, associez chaque file RX/TX à un CPU proche de sa mémoire NUMA. **RPS** (Receive Packet Steering) répartit les paquets au niveau logiciel si la NIC n'a qu'une file ; **RFS** oriente vers le CPU de l'application qui lit la socket ; **XPS** choisit la file TX. Réglages dans `/sys/class/net/eth0/queues/` :

```bash
ls /sys/class/net/eth0/queues/
cat /sys/class/net/eth0/queues/rx-0/rps_cpus
echo f > /sys/class/net/eth0/queues/rx-0/rps_cpus   # exemple : CPU 0-3
```

Ces réglages sont puissants mais fragiles : mesurez `%soft`, le débit et la latence ; ne désactivez pas `irqbalance` sans plan d'affinité. Pour les charges virtuelles, vérifiez aussi `ethtool -k` sur l'interface et les limites de l'hyperviseur (virtio-net, vhost-net, SR-IOV) avant d'accuser Linux invité.

### 9.2.1 Dimensionner rings, canaux et affinité IRQ

Un ring de `N` descripteurs absorbe une rafale de `N` trames avant de perdre : avec 256 descripteurs et des trames de 1500 octets, cela représente 384 Ko, soit environ 307 µs de trafic à 10 Gb/s ou 3,1 ms à 1 Gb/s. Passer à 4096 descripteurs porte le tampon à 6,1 Mo, soit environ 4,9 ms à 10 Gb/s ; mais chaque descripteur pointe un buffer (souvent 2 Kio à une page) et le coût mémoire est de l'ordre de 8 Mio par anneau RX à 4096 entrées, à multiplier par le nombre de queues. Un ring trop petit perd en rafale ; un ring trop grand masque un CPU lent, ajoute de la latence et retarde la détection du goulot. `ethtool -g` montre le courant et le maximum ; `ethtool -G` applique, souvent avec une brève réinitialisation de la queue.

Les **canaux** (`ethtool -l`/`-L`, mot-clé `combined` ou `rx`/`tx` séparés) créent plusieurs couples queue/IRQ. Le nombre de files utiles est borné par le pilote, la version de virtio-net et le nombre de CPU/vecteurs exposés par l'hyperviseur : demander `combined 8` sur une VM à 4 vCPU n'apporte que contention. Pour l'affinité, `/proc/irq/<n>/smp_affinity_list` accepte une liste de CPU (`1-3`, plus lisible que le masque hexadécimal de `smp_affinity`) ; vérifiez la correspondance IRQ/queue dans `/proc/interrupts` et `ethtool -S` (`rx_queue_N_*`). Sur un serveur NUMA, placez une queue et les IRQ associées sur le socket de la NIC (`cat /sys/class/net/eth0/device/numa_node`) et des processeurs proches.

**RPS/RFS/XPS** complètent le matériel. Pour RPS, `rps_cpus` s'écrit en masque hexadécimal par file (`f` = CPU 0 à 3) ; RFS va plus loin en orientant les paquets vers le CPU où tourne l'application, mais exige `net.core.rps_sock_flow_entries` et un `rps_flow_cnt` non nul par file, avec une somme cohérente. XPS choisit la file TX selon le CPU émetteur (`xps_cpus`). Cas d'échec classiques : désactiver `irqbalance` sans distribuer les IRQ à la main, laisser toutes les files sur le CPU 0, ou changer le nombre de queues pendant un pic. Diagnostiquez avec `mpstat -P ALL 1` (colonnes `%soft` et `%irq`), `/proc/softirqs`, `perf top` sur `net_rx_action`/`napi_poll`, et `ethtool -S | grep -E 'queue|drop'`. Un `%soft` élevé sur un seul CPU alors que `NET_RX` y est concentré valide l'hypothèse ; avant/après, mesurez débit et latence, pas seulement l'équilibrage visuel.

## 9.3 Files d'attente, TCP et buffers

Le **qdisc** est la file de sortie du noyau. Le défaut courant est `fq_codel` (équité et faible latence) ; `fq` est utilisé avec BBR, `cake` gère bien le shaping domestique, `pfifo_fast` est simple. Un qdisc sans limite de débit ne crée pas de bande passante, mais un mauvais réglage de buffer ou un shaping mal placé crée du **bufferbloat** : latence qui explose sous charge.

```bash
tc qdisc show dev eth0
tc -s qdisc show dev eth0
sysctl net.core.default_qdisc
sysctl net.ipv4.tcp_congestion_control
sysctl net.ipv4.tcp_rmem net.ipv4.tcp_wmem net.core.rmem_max net.core.wmem_max
```

Les buffers TCP utiles sont `net.ipv4.tcp_rmem` / `tcp_wmem` (min, défaut, max) et `rmem_max`/`wmem_max` pour les applications qui appellent `setsockopt(SO_RCVBUF/SO_SNDBUF)`. La bande passante maximale par flux est limitée par `fenêtre × 8 / RTT` ; sur un lien 10 Gb/s et 10 ms de RTT, il faut environ 12,5 Mo de fenêtre en vol. `tcp_moderate_rcvbuf` et l'autoscaling aident, mais une application qui ne lit pas assez vite reste le goulot (voir `Recv-Q`). `tcp_congestion_control` (CUBIC, BBR) se change avec `sysctl -w` et s'écrit dans `/etc/sysctl.d/` pour persister ; testez sur une charge représentative, BBR n'est pas toujours meilleur pour tous les flux.

**Conntrack** et **netfilter** coûtent du CPU par paquet et par flux : des millions de connexions courtes peuvent saturer `softirq` ou la table conntrack. `nft` avec `notrack` et sets, ou une architecture sans NAT, réduisent ce coût. Les **gros MTU** (jumbo frames, 9000 octets) améliorent le débit CPU par octet mais exigent un chemin de bout en bout cohérent ; les tunnels réduisent la MTU utile (VXLAN, WireGuard, IPsec).

### 9.3.1 BDP, buffers et file d'attente : chiffrer avant de régler

La relation `débit ≤ fenêtre / RTT` se vérifie en unités cohérentes. Voici un calcul reproductible pour comparer un lien local et un lien longue distance :

```python
def bdp(rate_gbit: float, rtt_ms: float) -> float:
    """Produit bande passante × délai en octets (débit en Gb/s, RTT en ms)."""
    return rate_gbit * 1e9 / 8 * (rtt_ms / 1000)

for rate, rtt in [(1, 20), (10, 10), (10, 100)]:
    bytes_in_flight = bdp(rate, rtt)
    print(f"{rate:>2} Gb/s, {rtt:>3} ms -> BDP = {bytes_in_flight/1e6:6.2f} Mo")

# Une file de 1,5 Mo sur un lien bridé à 10 Mb/s (1,25 Mo/s)
print(f"file 1,5 Mo à 10 Mb/s -> {1.5e6 / (10e6 / 8):.1f} s de latence ajoutée")
```

Les sorties attendues sont 2,50 Mo, 12,50 Mo, 125,00 Mo et 1,2 s. Un flux sur un lien 10 Gb/s à 100 ms de RTT a besoin de 125 Mo en vol pour atteindre le débit : `tcp_rmem`/`tcp_wmem` par défaut (souvent quelques Mo au maximum) plafonnent alors un flux unique à quelques centaines de Mb/s, et `SO_RCVBUF`/`SO_SNDBUF` sont bornés par `rmem_max`/`wmem_max`. Attention au coût mémoire : 1 000 flux qui poussent chacun leur buffer à 6 Mo représentent 6 Go de mémoire noyau, arbitrés par `net.ipv4.tcp_mem` (en pages) ; augmenter les maxima globaux n'est pas gratuit et peut provoquer des pressions mémoire ou des drops.

Côté file, un **qdisc** qui retient 1 000 paquets de 1 500 octets stocke 1,5 Mo ; sur un lien limité à 10 Mb/s (1,25 Mo/s), cela ajoute jusqu'à 1,2 s de latence au dernier paquet. C'est le **bufferbloat** : une file profonde (ring, qdisc, buffer de switch) transforme une rafale en délai. `fq_codel` combat cela par un quantum d'équité et un marquage/drop précoce (`target` proche de 5 ms, `interval` proche de 100 ms) ; `fq` sert souvent de pacing à BBR ; `tbf`/`netem rate` imposent un débit mais leur `burst`/`latency` doit être borné. Pour ordonner un flux sans le casser : `tc qdisc replace dev eth0 root tbf rate 100mbit burst 32kbit latency 400ms`, puis comparez `tc -s qdisc` (drops, backlog, `maxpacket`) et la latence applicative. `tc -s` montre aussi les `overlimits` : des drops dans le qdisc sont parfois voulus par un shaping, alors que des drops dans le ring (`ethtool -S`) sont un défaut d'absorption.

Côté MTU, un tunnel réduit la taille utile : VXLAN consomme environ 50 octets (IP externe, UDP, VXLAN, Ethernet interne), WireGuard environ 60 octets en IPv4 et 80 en IPv6, IPsec tunnel 50 à 73 octets selon le mode d'authentification. Pour 1500 octets d'interface externe, la MTU interne tombe autour de 1450, 1420 ou 1400, et le MSS TCP suit (`MSS = MTU - 40` sans options) : 1460 en natif, 1410 en VXLAN. Un MSS incohérent ou un ICMP « Fragmentation Needed » filtré produit un trou noir PMTU : les petits paquets passent, les gros disparaissent après le handshake ; `ping -M do -s <MTU-28>` et `tcp_mtu_probing=1` aident à le confirmer et à le contourner.

## 9.4 DNS, TLS et couche applicative

Une part importante de la latence perçue vient du DNS, du TLS et des connexions répétées : cache DNS, connexions persistantes (`keep-alive`, HTTP/2), session TLS, `happy eyeballs` IPv4/IPv6, répartition géographique. Mesurez les phases avec `curl -w` (module 6) et `ss` (`rtt`), pas seulement le débit. Côté serveur, TLS ajoute du CPU (handshakes, chiffrement symétrique) ; `kTLS` ou les accélérateurs matériels peuvent aider, mais vérifiez la compatibilité. Les proxys et load balancers ajoutent des sauts, des timeouts et des files qu'il faut mesurer séparément (`X-Forwarded-For`, logs d'accès, `upstream_response_time`).

### 9.4.1 Décomposer la latence perçue et le coût des connexions

Pour une API qui répond en 150 ms côté serveur et dont chaque requête ouvre une connexion avec 20 ms de RTT, le handshake TCP coûte 1 RTT, le handshake TLS 1.3 1 RTT, soit 40 ms de plus par requête avant le premier octet ; avec TLS 1.2 ou une chaîne de certificats lourde, le coût monte facilement à 2 RTT TLS. À 100 requêtes/s, cela impose au moins 10 à 20 connexions en cours (loi de Little : `concurrence = débit × latence`) et autant de handshakes par seconde ; avec un pool keep-alive, on supprime TCP et souvent TLS (reprise de session) et on conserve la même concurrence pour le seul temps applicatif. Attention au dimensionnement du pool : si le proxy ferme les connexions inactives au bout de 60 s (`keepalive_timeout`) alors que le client les garde plus longtemps, la réutilisation échoue en `RST` et les requêtes non idempotentes ne doivent pas être rejouées à l'aveugle.

Le coût CPU du handshake est loin d'être nul : un RSA-2048 signé coûte de l'ordre de la milliseconde de CPU par handshake, un ECDSA P-256 environ un ordre de grandeur moins, et le chiffrement symétrique AES-GCM avec AES-NI atteint plusieurs Go/s par cœur (sans accélération matérielle, on retombe à quelques centaines de Mo/s). À 5 000 connexions/s, les handshakes peuvent donc consommer plusieurs cœurs avant même de traiter une requête ; la reprise de session, les certificats courts ECDSA et un keep-alive bien réglé changent davantage le coût que le réglage fin d'un buffer TCP. `kTLS` déporte le chiffrement symétrique vers la carte quand le pilote et la pile le supportent, mais le handshake reste dans le noyau ou l'application.

Mesurez par phase plutôt que globalement : `curl -w '%{time_namelookup} %{time_connect} %{time_appconnect} %{time_starttransfer}'` sépare DNS, TCP, TLS et premier octet ; `ss -ti` donne `rtt`, `cwnd`, `bytes_acked` et parfois `delivery_rate`. Un `time_namelookup` élevé avec un cache vide ou un `ndots` important se corrige côté résolution (cache, `resolv.conf`, résolveur local) ; un `time_appconnect` élevé se diagnostique avec `openssl s_client -msg -state` (version, reprise, chaîne) et non en augmentant les buffers. Si IPv6 est mal routé, Happy Eyeballs attend souvent 250 ms avant de basculer en IPv4 : testez `curl -6` et `curl -4` séparément pour voir si la latence vient de là. Enfin, sur un load balancer, vérifiez que les tickets de session TLS sont partagés ou que la reprise n'est pas cassée par une rotation trop fréquente des clés : un taux de reprise nul peut expliquer une facture CPU et une latence inattendues.

## 9.5 Atelier — Profil de performance et test de charge reproductible

**Objectif** : comparer un débit et une latence avant/après un délai réseau et un réglage, avec des preuves.

1. Créez deux namespaces reliés par un `veth` et un serveur HTTP :

```bash
sudo ip netns add perf-c
sudo ip netns add perf-s
sudo ip link add veth-s type veth peer name veth-c
sudo ip link set veth-s netns perf-s
sudo ip link set veth-c netns perf-c
sudo ip netns exec perf-s ip link set lo up
sudo ip netns exec perf-c ip link set lo up
sudo ip netns exec perf-s ip addr add 10.40.0.1/24 dev veth-s
sudo ip netns exec perf-s ip link set veth-s up
sudo ip netns exec perf-c ip addr add 10.40.0.2/24 dev veth-c
sudo ip netns exec perf-c ip link set veth-c up
mkdir -p /tmp/perf-www && dd if=/dev/zero of=/tmp/perf-www/blob bs=1M count=256 status=none
sudo ip netns exec perf-s python3 -m http.server 8080 --directory /tmp/perf-www >/tmp/perf-http.log 2>&1 &
HPID=$!
sleep 1
```

2. **Baseline** : relevez les compteurs, puis téléchargez le fichier plusieurs fois et notez les métriques TCP :

```bash
sudo ip netns exec perf-c ip -s link show dev veth-c
sudo ip netns exec perf-c tc -s qdisc show dev veth-c
for i in 1 2 3; do
  sudo ip netns exec perf-c curl -sS -o /dev/null \
    -w 'run='"$i"' time=%{time_total} speed=%{speed_download}\n' \
    http://10.40.0.1:8080/blob
done
sudo ip netns exec perf-c ss -tin state established 'dport = :8080' || true
```

3. **Ajoutez une latence contrôlée** sur l'egress du client et du serveur (pour affecter les deux sens), refaites les mesures, puis retirez le `netem` :

```bash
sudo ip netns exec perf-c tc qdisc add dev veth-c root netem delay 10ms
sudo ip netns exec perf-s tc qdisc add dev veth-s root netem delay 10ms
# relancez les mesures
sudo ip netns exec perf-c tc qdisc del dev veth-c root
sudo ip netns exec perf-s tc qdisc del dev veth-s root
```

Avec 20 ms de RTT aller-retour, le débit d'un seul flux dépend de la fenêtre TCP ; augmentez `tcp_rmem`/`tcp_wmem` dans les namespaces **uniquement pour l'expérience** et comparez. Documentez la valeur avant/après et revenez aux réglages initiaux. Si `iperf3` est installé, refaites la mesure avec `iperf3 -s -B 10.40.0.1 -D` dans `perf-s` et `iperf3 -c 10.40.0.1 -t 10 -P 4` dans `perf-c`, puis arrêtez le démon (`pkill -f 'iperf3 -s'`).

4. **Charge CPU** : pendant un transfert, lancez `mpstat -P ALL 1 5`, `pidstat -r 1 3` (si installé) et `ss -ti` pour voir si le goulot est CPU, socket ou réseau. Sur une vraie NIC, relevez `ethtool -S` et `/proc/interrupts` avant/après ; sur un `veth`, les offloads matériels n'existent pas, expliquez-le dans le rapport.

5. **Nettoyage** :

```bash
kill $HPID 2>/dev/null || true
sudo ip netns del perf-c || true
sudo ip netns del perf-s || true
rm -rf /tmp/perf-www /tmp/perf-http.log
```

### 9.5.1 Interpréter les mesures et éviter les faux positifs

Un seul essai ne prouve rien : faites un échauffement, puis au moins cinq mesures et rapportez médiane, p95 et p99 plutôt qu'une moyenne. Vérifiez que la machine est stable (gouverneur CPU, processus de fond, fréquence, autres namespaces), que le serveur et le client ne partagent pas le même cœur (`taskset` peut fixer les processus pour réduire le bruit), et ne changez qu'une variable à la fois. `iperf3 -P 4` teste l'agrégat de plusieurs flux ; un flux unique (`-P 1`) teste le BDP et la fenêtre ; `-R` inverse le sens et révèle une asymétrie ou un shaping côté serveur ; `wrk -t4 -c100 -d30s --latency` teste une application HTTP avec concurrence et donne les percentiles. Un test sur `lo` ou entre deux namespaces de la même machine mesure la pile TCP/IP et l'application, pas la NIC : il n'y a ni DMA, ni IRQ, ni offloads matériels, ni contention PCIe, et la MTU de `lo` (souvent 65536) change la segmentation. Sur `veth`, les offloads sont logiciels et les compteurs `ethtool -S` n'existent pas ou sont limités : ne concluez pas sur RSS/IRQ à partir de ce montage.

Avec `netem`, précisez la distribution et le sens du délai : ajouter 10 ms sur l'egress du client et 10 ms sur celui du serveur crée 20 ms de RTT, mais un seul côté ne suffit pas à simuler un aller-retour. Les pertes (`loss 1%`) sont beaucoup plus destructrices pour TCP que 1 % de latence en plus, car elles effondrent `cwnd` et déclenchent des retransmissions ; testez séparément latence, gigue (`delay 10ms 2ms`) et perte. Enfin, un fichier servi depuis le page cache ou des requêtes HTTP sur un même hôte surestiment le débit applicatif : pour isoler le réseau, préférez `iperf3` en mémoire ou un générateur qui ne disque pas ; pour tester le stockage, faites un test séparé avec `fio --direct=1`.

**Critères de réussite** : vous avez une mesure avant/après avec RTT, débit, compteurs et CPU ; vous savez expliquer pourquoi un test loopback surestime les performances et pourquoi un buffer plus grand n'améliore pas toujours la latence.

### Lecture pas à pas de l'atelier 9 et du test de charge

| Étape / commande | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Création de `perf-c` / `perf-s` | Monte deux namespaces reliés par un `veth` et un serveur HTTP | Client et serveur se joignent sur `10.40.0.1:8080` | Ce montage logiciel ne teste ni la NIC, ni les IRQ matérielles, ni le PCIe |
| `ip -s link show dev veth-c` | Relève les compteurs d'octets, paquets et erreurs avant/après | Deltas cohérents avec le volume transféré | Lire des compteurs cumulés sans baseline |
| `tc -s qdisc show dev veth-c` | Montre la file d'émission, les drops et le débit | File et compteurs cohérents avec la charge | Oublier que la qdisc par défaut ou `netem` ajoute une file |
| `curl -w 'time=... speed=...'` (3 runs) | Mesure le temps et le débit de téléchargement | Temps et débit stables entre runs | Le fichier peut être servi depuis le page cache ; faire un warmup et répéter |
| `ss -tin state established 'dport = :8080'` | Lit `cwnd`, `rwnd`, `rtt`, `retrans` et les files | Fenêtres compatibles avec le BDP et la latence | Un seul instantané ne prouve pas une tendance |
| `tc qdisc add dev ... root netem delay 10ms` sur les deux côtés | Ajoute 10 ms à l'égress client et 10 ms à l'égress serveur | RTT d'environ 20 ms ; le débit peut chuter si la fenêtre est trop petite | N'ajouter qu'un côté ne simule pas un aller-retour ; oublier de supprimer `netem` |
| Ajustement `tcp_rmem` / `tcp_wmem` | Teste l'effet de la fenêtre sur le débit avec 20 ms de RTT | Débit augmenté jusqu'à la limite du BDP/CPU | Modification permanente non documentée ; revenir aux valeurs initiales |
| `iperf3 -c ... -P 1` vs `-P 4` vs `-R` | Compare un flux, plusieurs flux et le sens inverse | Un flux peut révéler le BDP ; `-P 4` teste l'agrégat ; `-R` l'asymétrie | Croire que 4 flux prouvent la performance d'un seul flux critique |
| `mpstat -P ALL 1 5` / `pidstat` / `top` | Vérifie si un cœur, `%soft` ou la mémoire est saturé | Un cœur à 100 % ou `%soft` élevé localise le goulot | Une machine à plusieurs cœurs peut saturer un seul cœur réseau |
| `ethtool -S` sur NIC réelle | Relève drops, erreurs, pause et ring | Compteurs stables ou drop expliqué | Sur `veth`, les compteurs matériels n'existent pas ou sont limités |

Un test de performance se conclut toujours par : charge et nombre de flux, RTT mesuré, débit, p50/p95/p99, pertes/retransmissions, CPU par cœur et réglage modifié. Sur `lo` ou `veth`, concluez sur la pile TCP et l'application, pas sur la performance réseau physique.

## 9.6 Quiz

1. Pourquoi `%soft` élevé sur un cœur unique alors que les autres sont idle est-il suspect ?
2. Quelle différence entre `RPS` et `RSS` ? Quand `XPS` intervient-il ?
3. Pourquoi augmenter les ring buffers peut-il dégrader la latence ?
4. Quelle est la relation entre fenêtre TCP, RTT et débit maximal d'un flux ?
5. Pourquoi un test de débit sur `lo` ne représente-t-il pas le chemin d'une NIC réelle ?

<details>
<summary>Réponses</summary>

1. Parce que la NIC ou une seule file RX envoie toutes les interruptions/softirqs à un seul CPU ; la charge réseau ne scale pas avec les cœurs et peut saturer ce CPU (`ksoftirqd`), malgré des cœurs idle.
2. `RSS` répartit les flux dans le matériel de la NIC sur plusieurs files ; `RPS` fait la répartition logicielle dans le noyau si la NIC a peu de files. `XPS` sélectionne la file TX en sortie selon le CPU émetteur.
3. Parce que les paquets s'accumulent plus longtemps dans le ring avant d'être traités, ce qui augmente la latence et peut créer du bufferbloat ; en plus, les drops peuvent simplement se déplacer.
4. `débit ≤ fenêtre / RTT` (en octets/seconde) ; pour un débit et un RTT donnés, il faut une fenêtre en vol au moins égale à `débit × RTT`. Les pertes et le contrôle de congestion réduisent en plus le débit effectif.
5. Parce que `lo` évite la NIC, le DMA, les IRQ, les offloads et les qdisc matériels ; il mesure surtout la pile TCP/IP et l'application, avec un RTT quasi nul et sans contention réelle.

</details>

> **À retenir**
>
> - **Profilez avant de tuner** : compteurs NIC, IRQ/%soft, qdisc, `ss -ti`, CPU ; un changement à la fois.
> - **Le débit d'un flux dépend de la fenêtre et du RTT** ; buffers et qdisc échangent souvent latence contre absorption des rafales.
> - **Testez sur une topologie représentative** (namespaces pour la logique, matériel réel pour les offloads/IRQ) et documentez le retour arrière.

# Module 10 — Audit, observabilité et réponse à incident

> **Objectifs**
>
> - Collecter des preuves reproductibles sans détruire l'état (journald, auditd, `/proc`, réseau, fichiers).
> - Construire une chronologie d'incident à partir de logs, métriques, processus, sockets et règles.
> - Distinguer confinement, éradication, rétablissement et postmortem.
> - Mettre en place une hygiène d'audit durable : journal persistant, rétention, alertes, changements tracés.

**Durée** : 4 h · **Prérequis** : modules 1 à 9 · **TP associé** : TP 6.

## 10.0 Comprendre les concepts

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 9, savoir lire des journaux `systemd`, utiliser `ss`, `ip` et `ps` ; les notions d'auditd et de preuve sont introduites ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Audit / observabilité | Enregistrer les événements de sécurité / mesurer l'état du système | L'audit prouve qui a fait quoi ; les métriques montrent quand le système dérive |
| `auditd` | Service noyau qui trace appels système, fichiers, exécutions et authentifications | Une règle bien ciblée détecte une modification sensible ; trop large, il perd des événements |
| Règle d'audit (`-w`, `-p`, `-k`) | Surveille un fichier, des permissions et associe une clé | Une règle mal écrite peut être surchargée par une autre ou manquer une exécution |
| `journald` | Collecte des journaux système et applicatifs | Un journal seulement volatile disparaît au redémarrage |
| Persistance / export distant | Journal écrit sur disque et copié hors de la machine | Une machine compromise peut modifier ou effacer ses journaux locaux |
| Horodatage UTC / temps réel / monotone | Date absolue / heure murale / compteur depuis le boot | Sans base de temps commune, la chronologie d'incident devient incohérente |
| Ordre de volatilité | Collecter d'abord ce qui disparaît le plus vite (mémoire, sockets, processus, disque) | Un redémarrage détruit des preuves irremplaçables |
| Chaîne de conservation | Traçabilité des détenteurs et manipulations d'une preuve | Prouve qu'un élément n'a pas été altéré avant l'analyse |
| Confinement | Empêcher la propagation ou l'action malveillante | Contenir ne veut pas dire supprimer : on préserve les preuves |
| Éradication / rétablissement | Supprimer la cause et restaurer un état sain | Nettoyer avant de comprendre peut permettre une réinfection |
| Preuve / hash | Élément collecté et empreinte d'intégrité | Permet de vérifier qu'un fichier ou une capture n'a pas changé |
| SLI / SLO / budget d'erreur | Indicateur / objectif / marge de dégradation | Déclenche une alerte utile et arbitre les changements |
| Postmortem / action corrective | Analyse sans blâme et mesures datées | Transforme l'incident en amélioration vérifiable |
| Break-glass / moindre privilège | Accès exceptionnel tracé / droits minimaux | Protège les comptes et permet de révoquer un accès d'urgence |

### Schéma : cycle d'incident et ordre de collecte

```text
préparation (journaux persistants, horloge, accès, procédures)
   -> détection (auditd, métriques, alerte SLO, plainte)
   -> qualification (impact, actifs, gravité)
   -> confinement (isolement réseau, kill switch, suspension)
   -> collecte de preuves (ordre de volatilité : mémoire/processus/sockets
      -> journaux -> disque -> configuration), hash + chaîne de conservation
   -> éradication (corriger la cause)
   -> rétablissement (restaurer, vérifier, surveiller)
   -> postmortem (chronologie, causes systémiques, actions)
```

> **En production / hedge fund** — Les journaux d'audit et de trading sont envoyés hors de l'hôte vers un stockage à écriture protégée, avec une horloge synchronisée et une rétention conforme. Les preuves sont copiées, hashées et consignées avant tout redémarrage ou nettoyage. Le confinement est réversible et documenté ; une intervention d'urgence utilise un compte break-glass dont l'usage est alerté et revu. Les exercices d'incident sont répétés pour mesurer le temps de détection et de collecte.
>
> **Erreur de débutant** — Redémarrer ou « nettoyer » avant de collecter, se fier uniquement à un journal local volatile, ou oublier de noter le fuseau et la source de temps. Activer une règle `auditd` sur tout le système sature le journal et masque l'événement utile ; confondre confinement et suppression fait disparaître la preuve.
>
> **À savoir expliquer** — L'ordre de volatilité des preuves, la différence entre confinement, éradication et rétablissement, comment construire une chronologie fiable avec des horloges cohérentes, et comment une piste d'audit reste intègre. Expliquez aussi pourquoi les journaux doivent être exportés et pourquoi un postmortem sans blâme produit de meilleures actions.

**Auditer** consiste à enregistrer des événements de sécurité de façon fiable et exploitable ; **observer** consiste à mesurer l'état du système ; **répondre à un incident** consiste à détecter, qualifier, contenir, éradiquer, récupérer et apprendre. Les trois se complètent : `auditd` peut tracer les appels système et les accès aux fichiers, `journald` collecte les journaux, les métriques montrent les anomalies, et les journaux réseau/application donnent le contexte. Il faut savoir quel événement est enregistré, où, avec quel horodatage et quelle rétention.

Une piste d'audit utile est **intègre** : les journaux sont exportés hors de la machine compromise, protégés en écriture, horodatés et corrélés par un identifiant de requête ou de session. `auditd` a un coût et peut manquer des événements si les règles sont trop larges ; il faut cibler les fichiers sensibles, les exécutions, les changements de privilèges et les appels réseau pertinents. Une alerte sans procédure est du bruit : chaque règle doit avoir un propriétaire, un seuil et une action.

Un incident suit un cycle : préparation, détection, confinement, collecte de preuves, éradication, restauration, postmortem. Les preuves doivent être collectées avant de redémarrer ou de nettoyer (mémoire, disque, processus, connexions, journaux), avec une chaîne de conservation. Le postmortem sans blâme identifie les causes systémiques et les actions correctives, pas seulement le coupable. Le module entraîne à un exercice complet : détecter une compromission simulée, préserver les preuves, contenir et rédiger un rapport exploitable.

## 10.1 Que collecter et dans quel ordre

En réponse à incident, l'ordre de volatilité guide la collecte : registres CPU, mémoire, état réseau, processus, fichiers temporaires, disque, logs, sauvegardes. Un redémarrage ou un `kill -9` prématuré détruit des preuves ; un `nft flush ruleset` peut rouvrir une porte ou effacer des compteurs. **Isolez d'abord** (réseau, compte, conteneur), **capturez ensuite** ce qui risque de disparaître, puis **analysez**.

Les sources Linux les plus utiles :

- `journalctl` : journaux systemd, services, noyau (`-k`), avec filtre unité, priorité, période, PID ;
- `/var/log/` : logs applicatifs, `auth.log`/`secure`, `audit/audit.log`, rotation `logrotate` ;
- `auditd` : syscalls, écritures de fichiers, `execve`, changements d'identité ;
- `/proc/<pid>/` : `cmdline`, `exe`, `cwd`, `environ`, `fd`, `maps`, `status`, `cgroup` ;
- `ss`, `ip`, `nft`, `lsof` : sockets, adresses, règles, fichiers ouverts ;
- `systemd` : unités, timers, cgroups, `systemctl status`, `systemd-cgls` ;
- métriques : Prometheus/node_exporter, `sar`, `iostat`, latence applicative.

```bash
journalctl -b -p err --no-pager | tail -50
journalctl -u ssh --since '2026-12-24 08:00' --no-pager
journalctl _PID=1234 -o json-pretty | head -40
journalctl --disk-usage
ls -l /var/log/journal 2>/dev/null || echo "journal volatile"
```

Par défaut, le journal peut être **volatile** (RAM) et disparaître au reboot. Pour un serveur, activez la persistance dans `/etc/systemd/journald.conf` (`Storage=persistent`) et bornez `SystemMaxUse`/`MaxRetentionSec`. Le journal n'est pas infalsifiable : un attaquant root peut le modifier ; pour un audit sérieux, exportez en continu vers un collecteur distant et activez `auditd`.

### 10.1.1 Horloges, corrélation et ordre de volatilité en pratique

Une chronologie fiable repose sur des horloges synchronisées. Notez le fuseau et l'heure exacte au début de la collecte (`date --iso-8601=seconds`, `timedatectl`, `chronyc tracking`), et travaillez en UTC dans le rapport. `journalctl -o short-precise` ajoute les microsecondes ; `journalctl -o json` expose `__REALTIME_TIMESTAMP` (horloge murale) et `_MONOTONIC_TIMESTAMP` (monotone depuis le boot), tandis que `_BOOT_ID`, `_PID`, `_UID`, `_SYSTEMD_UNIT` permettent de recoller les entrées. À l'intérieur d'un même boot, l'horloge monotone ordonne les événements même si NTP ajuste l'heure murale ; entre machines, seule la synchronisation NTP/chrony (idéalement à quelques millisecondes) permet de comparer, et un décalage d'horloge ou un redémarrage décale la chronologie. Si l'heure a sauté pendant l'incident, documentez l'ampleur du saut (`chronyc tracking`, `journalctl -t systemd-timesyncd`) avant de conclure qu'un événement a précédé un autre.

L'ordre de volatilité se traduit en collecte : d'abord l'état qui disparaît au reboot ou à la mort du processus (table de connexions `ss -tinp`, voisinage `ip neigh`, conntrack `conntrack -L`, processus et `/proc/<pid>`), puis les journaux et fichiers, enfin les sauvegardes et l'image disque. Créez un répertoire de preuves `0700` avec `umask 077`, et pour chaque fichier notez la commande, l'heure et une empreinte : `sha256sum /tmp/evidence/* > manifest.sha256`. Copiez les journaux avant qu'ils ne tournent (`logrotate`) et vérifiez les angles morts : journal volatile dans `/run/log/journal`, limitation de débit de `journald` (`RateLimitBurst`, messages « Suppressed … »), `auditd` arrêté ou disque plein, horloge non synchronisée. Un fichier `~/.bash_history` est une preuve faible (l'attaquant l'efface, le shell n'est pas forcément bash) ; `auditd` et les journaux distants sont plus robustes. Enfin, un hash calculé sur la machine compromise ne prouve que la copie : refaites le calcul sur une machine de confiance et conservez la chaîne de conservation (qui a manipulé quoi, quand, où).

## 10.2 Auditd et durcissement vérifiable

`auditd` applique des règles noyau qui tracent des événements `execve`, des accès fichiers et des changements d'attributs. Les règles sont chargées par `augenrules` depuis `/etc/audit/rules.d/*.rules` ou à chaud avec `auditctl`. Un jeu minimal trace l'identité, `sudoers`, les clés SSH et les binaires privilégiés :

```text
-w /etc/passwd -p wa -k identity
-w /etc/shadow -p wa -k identity
-w /etc/sudoers -p wa -k privilege
-w /etc/sudoers.d/ -p wa -k privilege
-w /root/.ssh/authorized_keys -p wa -k sshkeys
-a always,exit -F arch=b64 -S execve -F euid=0 -k root_exec
```

```bash
sudo auditctl -s
sudo auditctl -l | head
sudo ausearch -k identity --start today | tail -40
sudo aureport --auth --summary
```

**Surveillez le volume** : `execve` sur tous les processus génère beaucoup d'événements ; ciblez `euid=0`, des chemins sensibles ou des règles `-F key`. `auditd` peut perdre des événements si le buffer est saturé (`-b`, `-f 1`/`2`) ; testez la charge. Les LSM (SELinux/AppArmor) et `auditd` sont complémentaires : l'un contrôle, l'autre trace. Vérifiez aussi `getcap -r /`, les fichiers SUID (`find / -perm -4000`), les tâches cron, les timers systemd et les clés `authorized_keys` : ce sont les persistances classiques.

### 10.2.1 Concevoir les règles et dimensionner le journal d'audit

Une règle `-w /chemin -p wa -k clé` surveille l'inode ou le répertoire indiqué : sur un répertoire, elle voit les créations, suppressions et renommages d'entrées, mais pas le contenu de chaque fichier enfant ; pour le contenu, ciblez les fichiers ou utilisez une règle d'appel système avec `-F path=`. Les règles d'exécution (`-a always,exit -F arch=b64 -S execve,execveat -F euid=0 -k root_exec`) sont plus riches mais plus coûteuses : sans filtre, chaque processus du système génère un événement. Filtrez par `euid`, `auid` (l'UID de connexion réel, souvent `>=1000` et `!=unset` pour ignorer les démons), par chemin ou par clé, et testez le volume avant de généraliser. Attention à `arch=b64` : sur un système mixte, ajoutez `arch=b32` pour ne pas rater les binaires 32 bits, et pensez à `execveat`. Placez `-e 2` en dernière ligne pour rendre les règles immuables jusqu'au reboot ; sinon il suffit d'un `auditctl -d` pour effacer une preuve. Les règles doivent être écrites dans `/etc/audit/rules.d/*.rules` puis chargées par `augenrules --load` pour survivre au redémarrage : un `auditctl -w` tapé à la main est perdu au reboot.

Le journal d'audit a ses propres limites : `auditctl -s` affiche `backlog_limit`, `lost`, `backlog` et `enabled` ; un `lost` non nul signifie que le buffer noyau a débordé et que des événements manquent, pas que le système est sain. Ordre de grandeur : 500 événements/s de 500 octets produisent 250 Ko/s, soit environ 21,6 Go par jour ; un `execve` non filtré sur un serveur occupé atteint facilement ce volume. Dans `auditd.conf`, bornez `max_log_file`, `num_logs`, `max_log_file_action`, et choisissez `space_left_action`/`disk_full_action` : arrêter l'audit, basculer en mode dégradé ou arrêter la machine sont des arbitrages de disponibilité contre preuve. Exportez vers un collecteur distant (`audispd`/plugin, syslog, SIEM) plutôt que de compter sur le seul disque local, qu'un root compromis peut modifier. Pour analyser, `ausearch -k identity -i --start today` interprète les UID et l'heure, `aureport --summary` et `aureport --failed` donnent une vue synthétique, et `ausearch -m EXECVE -i` reconstruit les arguments — mais un attaquant root peut avoir altéré le journal local : c'est encore un argument pour la copie hors machine.

## 10.3 Observabilité et réponse à incident

Une bonne alerte est **actionnable**, liée à un service et à un symptôme utilisateur : taux d'erreur HTTP, latence p95, saturation mémoire/CPU, disque plein, échec de certificat, perte de paquets, redémarrages de service. Les métriques système seules ne suffisent pas ; corrélez avec les logs et les traces. Définissez des **SLI/SLO** simples (disponibilité, latence, taux d'erreur) et des budgets d'erreur ; une alerte qui ne déclenche jamais d'action est du bruit.

Les étapes d'une réponse :

1. **Détecter et qualifier** : impact, périmètre, début, gravité, services touchés.
2. **Contenir** : isoler la machine ou le compte (règles réseau, suspension, snapshot), sans détruire les preuves ; préserver les logs avant rotation.
3. **Analyser** : chronologie, processus, sockets, fichiers modifiés, comptes, règles pare-feu, journaux d'authentification, artefact initial.
4. **Éradiquer** : corriger la cause (mise à jour, clé révoquée, image reconstruite), supprimer la persistance.
5. **Rétablir** : redéployer depuis une source saine, vérifier, surveiller de près.
6. **Apprendre** : postmortem sans blâme, actions datées et responsables, mise à jour des runbooks et des règles de détection.

Pour la collecte de preuves, horodatez et calculez l’empreinte des fichiers exportés (`sha256sum`), notez l'heure système et le fuseau, copiez les journaux avant qu'ils ne tournent (`logrotate`), et conservez la chaîne de conservation. Ne publiez pas de secrets ou de données personnelles dans le rapport ; minimisez.

### 10.3.1 Confinement, préservation des preuves et arbitrages d'éradication

Le confinement doit être **réversible et tracé**, pas destructeur. Sur le réseau, préférez une table `nft` dédiée qui autorise votre IP de gestion et les flux de télémétrie, puis bloque le reste, plutôt qu'un `ip link set down` qui coupe aussi l'accès à distance et la collecte ; notez que bloquer les nouvelles connexions ne coupe pas une session déjà établie (`ct state established`), et que `conntrack -D` ciblé peut être nécessaire pour forcer la coupure d'un flux précis. Ne faites pas `nft flush ruleset` : vous ouvririez des ports et effaceriez des compteurs. Sur un hôte ou une VM, un snapshot de la mémoire/disque avant arrêt préserve l'état ; sur un processus, `kill -STOP` le gèle en conservant sa mémoire et ses sockets, alors que `kill -9` détruit l'espace d'adressage, ferme les connexions et peut révéler à l'attaquant la détection ; `systemctl stop` équivaut souvent à un arrêt destructif. Un `docker restart` recrée le processus et peut effacer des fichiers temporaires ou des preuves dans la couche éphémère ; préférez `crictl inspect`, la copie de l'overlay ou `docker pause` selon le runtime, et conservez l'image et son digest. Un compte compromis ne se limite pas au mot de passe : verrouillez l'accès (`passwd -l`, `usermod -L`), tuez les sessions (`pkill -u`), retirez les clés `authorized_keys`, révoquez les jetons et sessions côté IdP/OIDC, et vérifiez les groupes et règles `sudoers`.

La préservation de l'état mémoire et des connexions précède souvent l'éradication : `ss -tinp`, `lsof -nP`, `cp /proc/<pid>/exe` (si le binaire est `(deleted)`, `readlink /proc/<pid>/exe` le montre), copie des fichiers ouverts supprimés via `/proc/<pid>/fd`, `gcore` si le dumping mémoire est autorisé, et copie des journaux dans un répertoire `0700` avec hash. Comparez aussi `ps` et `/proc` (un rootkit peut masquer des PID), les ports en écoute, les unités et timers `systemd`, les crontabs, les clés SSH, les binaires SUID et les capabilities : ce sont les points de persistance classiques. Un fichier `touch -d` peut falsifier le `mtime`, mais le `ctime` (changement d'inode) est plus difficile à masquer sans outil bas niveau ; un `find / -xdev -newer ...` sur `/`, `/etc`, `/var` et les répertoires de l'application reste un bon point de départ, en excluant `/proc`, `/sys` et `/run`.

Plusieurs arbitrages se posent : reconstruire la machine depuis une image saine plutôt que la nettoyer (plus sûr en cas de compromission root, mais coûteux en données et en temps), invalider toutes les sessions et clés (plus sûr, mais casse les intégrations), ou étendre l'isolement (plus sûr, mais maintient le service indisponible). Dans le rapport, distinguez clairement les faits observés, les hypothèses et les actions ; une chronologie en UTC, les preuves avec commande et sortie, les décisions de confinement et leurs effets, les actions correctives avec responsable et échéance. Le postmortem doit aussi mettre à jour les détections et les runbooks, pas seulement corriger le bug initial.

### 10.3.2 SLI, SLO, budget d'erreur et alertes qui réveillent

Un SLO se traduit en budget d'erreur chiffré : 99,9 % de disponibilité sur 30 jours laisse `30 × 24 × 60 × 0,001 = 43,2` minutes d'indisponibilité, ou 0,1 % des requêtes en erreur. Une panne complète de 5 minutes consomme 11,6 % du budget mensuel ; deux telles pannes ne suffisent pas encore à le brûler, mais une dégradation à 1 % d'erreurs pendant 24 heures consomme `0,01 × 24 × 60 / 43,2 = 33 %` du budget. Les alertes de **burn rate** détectent les deux régimes : un seuil élevé sur une fenêtre courte (par exemple burn rate > 14,4 sur 1 h, soit 2 % du budget en une heure) attrape les pannes aiguës, un seuil plus bas sur une fenêtre longue (6 sur 6 h, soit 5 % du budget) attrape les dégradations lentes. Vérifiez les calculs avec les fenêtres réelles de votre outil, qui peut lisser les compteurs.

Une alerte « CPU à 90 % » n'est pas actionnable : elle ne dit ni quel service souffre, ni depuis quand, ni quoi faire. Préférez un symptôme lié au SLO (taux d'erreur 5xx, latence p95, échec de certificat, saturation disque imminente) accompagné d'un runbook : quel tableau de bord ouvrir, quelle requête lancer, quel rollback ou bascule appliquer, qui appeler. Reliez chaque alerte à un propriétaire et testez-la en la déclenchant volontairement (jeu d'essai ou mode test) pour vérifier qu'elle arrive et qu'elle est comprise. Après un incident, ajoutez la détection qui aurait réduit le temps de détection, mais supprimez aussi l'alerte qui a généré du bruit sans action : le budget de temps de l'astreinte est une ressource aussi limitée que le budget d'erreur.

## 10.4 TP 6 — Audit Linux/réseau et incident simulé

**Objectif** : réaliser un audit de base, simuler un service suspect, collecter des preuves, contenir puis nettoyer.

1. **Photographie de l'état initial** dans un fichier :

```bash
umask 077
OUT="/tmp/audit-$(date +%Y%m%d-%H%M%S).txt"
{
  date --iso-8601=seconds
  uname -a
  id
  systemctl --failed --no-pager
  ss -lntup
  ps -eo pid,user,lstart,cmd --sort=start_time | tail -30
  sudo nft list ruleset 2>/dev/null || true
  sudo ip -s link
  last -a | head -15
  getcap -r / 2>/dev/null | head -30
  sudo find /etc/cron.d /etc/cron.daily /etc/systemd/system -maxdepth 2 -type f -newermt '-7 days' 2>/dev/null
} >"$OUT"
echo "Rapport initial : $OUT"
```

2. **Simulez un service suspect** avec une unité transitoire (aucun fichier persistant) :

```bash
sudo systemd-run --unit=lab-listener --description="TP incident listener" \
  --property=MemoryMax=64M /usr/bin/python3 -m http.server 4444 --bind 127.0.0.1
sudo systemctl status lab-listener --no-pager
sudo ss -ltnp 'sport = :4444'
curl -sS -o /dev/null -w 'http=%{http_code}\n' http://127.0.0.1:4444/
```

3. **Collectez les preuves** sans arrêter le service :

```bash
PID=$(systemctl show -p MainPID --value lab-listener)
echo "PID=$PID"
tr '\0' ' ' <"/proc/$PID/cmdline"; echo
sudo readlink -f "/proc/$PID/exe" "/proc/$PID/cwd"
sudo ls -l "/proc/$PID/fd" | head
sudo cat "/proc/$PID/cgroup"
sudo systemctl show lab-listener -p MainPID -p ControlGroup -p ExecMainStartTimestamp -p FragmentPath
journalctl _PID="$PID" --no-pager | tail -20
journalctl -u lab-listener --no-pager | tail -20
```

4. **Confinez le port** avec une table `nftables` dédiée, sans toucher au ruleset existant :

```bash
sudo nft 'add table inet lab_incident'
sudo nft 'add chain inet lab_incident input { type filter hook input priority -10; policy accept; }'
sudo nft 'add rule inet lab_incident input tcp dport 4444 drop'
sudo nft list table inet lab_incident
curl -sS --max-time 2 -o /dev/null http://127.0.0.1:4444/ || echo "port contenu"
```

5. **Auditez avec auditd si disponible**, sur un fichier de test :

```bash
command -v auditctl >/dev/null || echo "auditd absent"
sudo auditctl -w /tmp/audit-lab -p wa -k lab 2>/dev/null || true
echo test > /tmp/audit-lab
sudo ausearch -k lab --start recent 2>/dev/null | tail -20 || true
sudo auditctl -W /tmp/audit-lab -p wa -k lab 2>/dev/null || true
```

6. **Éradiquez et nettoyez** :

```bash
sudo systemctl stop lab-listener
sudo nft delete table inet lab_incident
rm -f /tmp/audit-lab
```

7. **Rédigez le rapport** : chronologie en UTC/heure locale, service suspect (sinon un service légitime de votre choix), preuves (commande + sortie), décision de confinement, impact, actions correctives, ce que vous auriez dû collecter plus tôt. Ajoutez une checklist de vérification post-incident : comptes, clés SSH, crontabs, timers, unités, paquets, ports, règles nft, certificats, images de conteneurs.

**Critères de réussite** : vous avez produit une chronologie avec preuves, contenu le port sans casser l'existant, supprimé uniquement ce que vous avez créé, et identifié au moins trois angles morts d'audit (journal volatile, absence de collecte distante, règles `auditd` manquantes, etc.).

### Lecture pas à pas du TP 6 et de la collecte de preuves

| Étape / commande | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Bloc de photographie initiale | Enregistre date, noyau, identité, services en échec, sockets, processus, ruleset, liens, `last`, capabilities et fichiers récents | Rapport horodaté dans `$OUT` | Écraser un fichier existant ou ne pas noter la source de temps et l'identité |
| `systemd-run --unit=lab-listener ...` | Lance un service transitoire isolé (limite mémoire) qui écoute sur 4444 | Unité active, processus visible | Utiliser un service persistant brouille le nettoyage et l'audit |
| `systemctl status`, `ss -ltnp`, `curl :4444` | Confirme le service suspect et son port avant collecte | PID, port 4444 en écoute, code HTTP | Supprimer le service avant d'avoir collecté ses preuves |
| `/proc/$PID/cmdline`, `exe`, `cwd`, `fd`, `cgroup` | Relève le binaire, l'environnement d'exécution, les fichiers ouverts et le cgroup | Preuves d'exécution cohérentes avec l'unité | Certains liens `/proc` sont sensibles : à collecter et protéger, pas à afficher partout |
| `journalctl _PID=...` / `-u lab-listener` | Extrait les journaux corrélés au processus et à l'unité | Lignes horodatées, filtre correct | Un PID réutilisé peut mélanger des événements : inclure l'heure |
| Table `lab_incident` dédiée | Ajoute un filtrage `drop tcp dport 4444` sans modifier les tables existantes | `curl` échoue par timeout, ruleset existant intact | Utiliser `flush ruleset` ou une priorité mal choisie casse d'autres flux |
| `auditctl -w /tmp/audit-lab -p wa -k lab` puis `ausearch -k lab` | Surveille un fichier de test et relit les événements d'audit | Événements `open`/`write`/`attr` avec la clé `lab` | `auditd` absent ou règle non chargée : le test ne prouve rien ; surveiller tout `/` sature le journal |
| `systemctl stop lab-listener`, `nft delete table inet lab_incident`, `rm` | Nettoie uniquement les ressources créées par l'atelier | Service arrêté, table supprimée, fichier de test effacé | Supprimer une table ou un fichier préexistant par erreur |
| Rapport d'incident | Rédige chronologie UTC/locale, preuves (commande + sortie), confinement, impact, actions, angles morts | Rapport exploitable et vérifiable | Oublier les preuves non collectées à temps ou mélanger les fuseaux |

Dans le TP 6, la collecte doit précéder le nettoyage. Le confinement prouve qu'on peut arrêter un service suspect sans casser le reste du système ; l'éradication et le nettoyage viennent après la préservation des preuves. Notez aussi ce que vous n'avez pas pu voir (journal volatile, absence d'export distant, règles `auditd` manquantes) : ces angles morts sont des actions correctives.

## 10.5 Quiz

1. Pourquoi faut-il contenir avant de supprimer un processus suspect ?
2. Pourquoi `journalctl -b` ne suffit-il pas pour un audit après redémarrage ?
3. Quelle différence entre `auditd` et les LSM SELinux/AppArmor ?
4. Pourquoi calculer l'empreinte des preuves exportées et noter l'heure système ?
5. Pourquoi une alerte « CPU à 90 % » est-elle souvent moins utile qu'une alerte sur un SLO ?

<details>
<summary>Réponses</summary>

1. Parce qu'arrêter ou supprimer le processus détruit l'état mémoire, les fichiers ouverts, les connexions et parfois les preuves nécessaires pour comprendre la compromission et trouver la persistance ; on isole d'abord pour préserver l'état et limiter l'impact.
2. Parce que `-b` ne montre que le boot courant et que le journal peut être volatile (en RAM) sans persistance configurée ; un redémarrage efface les entrées. Il faut activer `Storage=persistent` et/ou exporter les journaux vers un collecteur distant.
3. `auditd` observe et enregistre des événements pour l'audit ; SELinux/AppArmor appliquent une politique de contrôle d'accès obligatoire qui peut bloquer ou restreindre les actions. Ils peuvent se compléter mais ne remplacent pas l'autre.
4. Pour prouver l'intégrité et l'absence de modification des preuves, et pour établir une chronologie cohérente (fuseau, décalage d'horloge, corrélation entre machines). Sans hash ni horodatage fiable, une preuve est contestable.
5. Parce qu'un CPU élevé peut être normal ou sans impact utilisateur ; un SLO mesure l'effet réel (latence, taux d'erreur, disponibilité) et oriente l'action. Le CPU est un symptôme à corréler, pas une finalité.

</details>

> **À retenir**
>
> - **Préservez avant de supprimer** : ordre de volatilité, confinement réseau, copie et hash des journaux.
> - **Auditez ce qui compte** : identité, privilèges, persistance, réseau ; activez le journal persistant et exportez hors machine.
> - **Un incident se termine par un postmortem** : chronologie, causes, actions datées, mise à jour des détections et des runbooks.

# À retenir — Linux & réseau en pratique

Cette fiche résume les réflexes d'administration et de réseau à relire avant un entretien ou une garde. Elle donne une méthode et des commandes qui prouvent une hypothèse, sans remplacer les TP.

## Les notions expliquées simplement

1. **Inode, descripteur et fichier supprimé ouvert.** Un fichier est un inode (métadonnées et blocs) désigné par un nom, et un processus y accède via un descripteur de fichier (un numéro ouvert par `open()`). Supprimer le nom avec `rm` ne libère l'inode que si aucun descripteur ne le tient encore ouvert. Exemple : `lsof +L1` révèle un gros fichier de log supprimé qui remplit toujours le disque. Pourquoi ça compte en production : chercher de l'espace avec `du` seul ne montre pas ce fichier invisible, et un serveur peut saturer ses inodes avant ses blocs avec des millions de petits fichiers.

2. **Capabilities, namespaces et LSM.** Root n'est plus un booléen : les capabilities (par exemple `CAP_NET_BIND_SERVICE`) découpent les privilèges, les namespaces isolent ce qu'un processus voit, seccomp filtre les appels système et les LSM (Linux Security Modules, comme SELinux ou AppArmor) appliquent des politiques obligatoires. SUID (Set User ID), qui exécute un binaire avec les droits du propriétaire, laisse place à un `sudo` ciblé ou à une unité durcie. Analogie : au lieu de donner le passe-partout, on remet une clé par porte. Pourquoi ça compte en production : réduire le privilège limite la casse en cas de compromission et évite de désactiver un LSM au premier refus d'accès.

3. **Systemd et signaux d'arrêt.** Systemd est le gestionnaire de services de l'hôte : à l'arrêt, il envoie `SIGTERM` (demande d'arrêt propre), attend que le processus ferme ses sockets jusqu'à `TimeoutStopSec`, puis envoie `SIGKILL` (arrêt forcé) en dernier recours. `journalctl -u` relie l'unité à ses journaux. Pourquoi ça compte en production : un `kill -9` ou un redémarrage réflexe masque la cause de la panne et coupe les fichiers non vidés, alors qu'un arrêt propre préserve les preuves et les données.

4. **Page cache, writeback et `fsync`.** `write()` dépose les données dans le page cache (la copie mémoire des fichiers) et rend la main avant le stockage ; le writeback les écrit ensuite de façon asynchrone, et seul `fsync()` force l'écriture du fichier et de ses métadonnées sur disque. Analogie : poser une lettre dans un bac de sortie n'est pas la remettre au facteur. Pourquoi ça compte en production : un crash avant writeback peut perdre des écritures récentes, et un pic de pages sales crée latence ou blocages ; un `sync` global ne remplace pas un protocole applicatif.

5. **L2/L3 : ARP/ND, veth, bridge, route et `rp_filter`.** La couche L2 (liaison de données) résout une adresse IP en adresse matérielle via ARP (Address Resolution Protocol) pour IPv4 et ND (Neighbor Discovery) pour IPv6, et le bridge commute les trames entre ports ; un veth (virtual Ethernet) est un câble virtuel entre deux namespaces. La couche L3 (réseau) choisit une route, et `rp_filter` (reverse path filter) rejette un paquet entrant s'il arrive par une interface différente de celle de la route retour. Exemple : un veth doit être `UP` des deux côtés et `ip route get` vérifie le chemin dans chaque sens. Pourquoi ça compte en production : un trafic asymétrique ou un forwarding oublié produit des pannes intermittentes que la config routière seule ne montre pas.

6. **MTU, MSS et trou noir PMTU.** La MTU (Maximum Transmission Unit) est la taille maximale d'une trame IP sur un lien, et le MSS (Maximum Segment Size) la taille maximale des données d'un segment TCP (Transmission Control Protocol). Quand un tunnel encapsule le trafic, la MTU utile baisse : si l'ICMP `fragmentation needed` est filtré, les gros paquets disparaissent sans message et la connexion se fige après le handshake. Exemple : `ping -M do -s 1472` teste la route sans fragmentation et `tracepath` signale la MTU réelle. Pourquoi ça compte en production : un SSH qui se connecte puis se fige est souvent un trou noir PMTU (Path MTU), qu'on corrige par une MTU de tunnel plus basse ou un MSS clamp.

7. **États TCP et files de sockets.** TCP est un protocole avec états : `LISTEN` écoute, `SYN-SENT`/`SYN-RECV` établissent la connexion, `ESTABLISHED` discute, `CLOSE-WAIT` indique une application qui n'appelle pas `close()`, et `TIME-WAIT` est normal côté fermeture active. `ss -tinp` affiche les files `Recv-Q`/`Send-Q`, les retransmissions et le propriétaire. Analogie : `CLOSE-WAIT` accumulé, c'est le téléphone raccroché par un seul bout. Pourquoi ça compte en production : supprimer `TIME-WAIT` par `sysctl` ou augmenter `somaxconn` sans corriger `accept()` traite le symptôme et laisse les clients rejetés ou les sockets fuir.

8. **DNS, TLS et HTTP en séquence.** On vérifie la résolution avec `getent`/`dig` (DNS, Domain Name System), puis l'établissement TCP, puis TLS (Transport Layer Security : chaîne de certificats, SAN (Subject Alternative Name), dates, SNI (Server Name Indication) et ALPN (Application-Layer Protocol Negotiation)), puis HTTP (HyperText Transfer Protocol) et ses timeouts. `curl -w` mesure le temps de chaque étape. Exemple : `NXDOMAIN` signifie un nom inexistant, `SERVFAIL` un échec serveur ou DNSSEC (DNS Security Extensions), un timeout un serveur injoignable. Pourquoi ça compte en production : incriminer TLS alors que le DNS échoue ou qu'un proxy intercepte la connexion envoie l'équipe sur la mauvaise piste.

9. **Netfilter, conntrack et NAT.** Netfilter traverse des hooks ordonnés (`prerouting`, `input`/`forward`, `postrouting`) et `conntrack` (connection tracking) mémorise les flux pour un filtrage stateful et le NAT (Network Address Translation). `DNAT` (traduction de destination) se place en `prerouting` et `SNAT` (traduction de source) en `postrouting`. Analogie : conntrack tient un registre des conversations pour reconnaître les réponses et faire la traduction inverse. Pourquoi ça compte en production : un table `conntrack` pleine ou un flux asymétrique casse le suivi, et un `flush ruleset` mal placé coupe Docker, Kubernetes ou l'accès administrateur.

10. **Méthode d'incident : observer, changer une chose, garder une preuve.** On établit d'abord une baseline avec `ss`, `nft list ruleset`, `tcpdump` borné, `mtr` et `journalctl`, puis on modifie une seule variable à la fois en notant la commande exacte et l'état sauvegardé. Exemple : capturer `host ... and tcp port 443` pendant 20 s avec `timeout` plutôt qu'un `tcpdump` sans filtre. Pourquoi ça compte en production : cette discipline permet de relier une preuve horodatée à une hypothèse, de revenir en arrière et d'éviter d'accumuler des changements dont personne ne connaît l'effet.

## L'essentiel en 10 idées

1. **Un serveur est un ensemble de ressources et de flux.** Fichier = inode + pages, service = processus + cgroup, connexion = socket + files, paquet = chemin à travers interfaces, routes et filtres. Diagnostiquer, c'est relier une preuve à une hypothèse, pas empiler des commandes à l'aveugle.

2. **Le nom n'est pas le fichier, et un fichier supprimé vit encore s'il est ouvert.** Un descripteur ouvert garde l'inode après `rm`, et un système peut manquer d'inodes avant de manquer de blocs. Vérifiez `df -h`, `df -i`, `lsof +L1` et `du` ; le piège est de chercher de l'espace alors qu'un fichier supprimé reste ouvert.

3. **Les privilèges se réduisent par capacités, namespaces et politiques.** Root n'est plus un booléen : capabilities, seccomp, LSM, namespaces et cgroups limitent ce qu'un processus voit et fait. `sudo` ciblé et unités durcies remplacent SUID et root permanent ; le piège est de désactiver SELinux/AppArmor au lieu de comprendre le privilège manquant.

4. **Systemd gère le cycle de vie, les signaux et les journaux.** Un arrêt propre envoie `SIGTERM`, laisse le service fermer ses sockets jusqu'à `TimeoutStopSec`, puis envoie `SIGKILL` en dernier recours. `journalctl -u` relie l'unité à ses logs ; le piège est de faire `kill -9` ou `restart` immédiatement, ce qui masque la cause.

5. **Le stockage est une chaîne du bloc au writeback.** `write()` écrit dans le page cache ; `fsync()` et le writeback écrivent vers le stockage, et un pic de pages sales crée latence ou blocage. `findmnt`, `iostat -xz` et `Dirty`/`Writeback` couvrent chaque étage ; le piège est de croire qu'un `sync` global remplace un protocole applicatif.

6. **Le réseau se lit de L2 à L7 dans l'ordre.** Interfaces, voisins ARP/ND, bridge, routes et `rp_filter` d'abord ; forwarding et routage par politique ensuite ; MTU/MSS enfin. Un `veth` doit être `UP` des deux côtés, le piège est de modifier une route sans vérifier `ip route get`, le retour et le `rp_filter`.

7. **TCP est un protocole à états, et chaque état oriente le diagnostic.** `LISTEN`, `SYN-SENT`, `SYN-RECV`, `ESTABLISHED`, `CLOSE-WAIT` et `TIME-WAIT` racontent une histoire précise ; `ss -tinp` montre files, fenêtre, retransmissions et propriétaire. Le piège est de supprimer `TIME-WAIT` par `sysctl` alors qu'il est normal côté fermeture active.

8. **DNS, TLS et HTTP se diagnostiquent en séquence.** On vérifie la résolution (`getent`, `dig`), l'établissement TCP, la validation TLS (chaîne, SAN, dates, SNI, ALPN), puis l'application et ses timeouts. `curl -w` localise l'étape lente ; le piège est d'incriminer TLS alors que le DNS renvoie `SERVFAIL` ou qu'un proxy intercepte la connexion.

9. **Le pare-feu est un ordre de hooks, pas une liste de règles.** Netfilter traverse `prerouting`, `input`/`forward` et `postrouting` par priorité, et `conntrack` suit les flux pour le stateful et le NAT. `DNAT` se place en `prerouting`, `SNAT` en `postrouting`, et le piège est de faire `flush ruleset` en production ou d'oublier une règle `new`.

10. **Observer d'abord, changer une seule chose, conserver une preuve.** `tcpdump` borné, `mtr`, `ss`, `nft list ruleset` et `journalctl` valent mieux qu'une modification à l'aveugle. En incident, on horodate, on note la commande exacte, on sauvegarde l'état et on prépare un retour arrière ; le piège est d'accumuler les changements sans baseline.

## Le modèle mental en une page

```text
Application
   │ socket() / send() / recv()
   ▼
[Sockets TCP/UDP]  files send/receive  ── ss -tinp, Recv-Q/Send-Q
   │
   ▼
[IP : route, rp_filter]  tables locale/main/policy  ── ip route get, ip rule
   │
   ▼
[Voisinage ARP/ND] ──► [Netfilter : prerouting / input / forward / output / postrouting]
   │                         │
   ▼                         ├─ filtre & NAT : nftables, conntrack
[MTU / qdisc] ──► [NIC / ring buffer / IRQ] ──► fil câble
   ▲
   └── retour : NIC → IRQ/softirq → IP → TCP → socket → application
```

Un DNS résolu ne dit rien de la route, une route valide ne dit rien du pare-feu, et un handshake TCP réussi ne garantit pas que les gros paquets passent. On avance donc dans le sens du flux, avec une capture ou un état de socket comme preuve.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Service en échec | `systemctl status svc; journalctl -u svc --since '1 hour ago'` | Code de sortie, logs, redémarrages | Relancer avant de lire l'erreur |
| Disque ou écriture en échec | `df -h; df -i; lsof +L1; du -xhd1 /var` | Blocs, inodes, fichiers supprimés ouverts | Oublier `df -i` |
| Permissions douteuses | `namei -l /chemin; getfacl; getcap -r /; sudo -l -U user` | Bits, ACL, capabilities, délégation | Ajouter SUID au lieu d'une capability |
| Paquet qui ne sort pas | `ip route get <dst>; ip rule show; ip neigh; bridge fdb show` | Route, passerelle, voisin, port bridge | Oublier `rp_filter` ou forwarding |
| Gros paquets bloqués | `ping -M do -s 1472 <dst>; tracepath -n <dst>` | MTU réelle, ICMP `fragmentation needed` | Croire que le handshake garantit le débit |
| Connexion ou backlog anormal | `ss -lntp; ss -tinp; ss -tn state close-wait; grep ListenOverflows /proc/net/netstat` | États, `Recv-Q`, retrans, overflows | Supprimer `TIME-WAIT` sans analyser qui ferme |
| Panne de nom ou TLS | `getent ahosts; dig +trace; openssl s_client -servername ...; curl -w` | DNS, chaîne, SAN, ALPN, temps par étape | Désactiver la vérification TLS (`curl -k`) |
| Flux bloqué ou conntrack | `nft list ruleset; nft -a list chain ...; conntrack -S` | Hook, ordre, compteurs, `insert_failed` | `flush ruleset` sur un hôte multi-tables |
| Preuve réseau | `timeout 20 tcpdump -nn -s 96 -w /tmp/cap.pcap 'host ... and tcp port 443'` | SYN/ACK, retrans, RST, ICMP, MSS | Capturer sans filtre ni borne |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| `kill -9` ou redémarrage réflexe | Perte de preuve, fichiers non vidés | Lire les logs, `SIGTERM`, attendre, puis `SIGKILL` |
| `flush ruleset` en production | Coupure de Docker, Kubernetes, VPN ou accès admin | Inventorier les tables, modifier une table dédiée |
| Désactiver pare-feu ou SELinux | Brèche de sécurité et perte de traçabilité | Diagnostiquer via logs, ouvrir une règle étroite |
| SSH se connecte puis se fige | Tunnel noir PMTU ou ICMP filtré | Tester `ping -M do`, vérifier MTU/MSS et `tracepath` |
| Augmenter `somaxconn` seul | Backlog toujours plein, clients rejetés | Accélérer `accept()`, dimensionner les workers |
| Route ajoutée sans test retour | Trafic asymétrique rejeté par `rp_filter` | `ip route get` dans les deux sens, vérifier le retour |

## Ce qu'il faut savoir expliquer à l'oral

**Pourquoi diagnostiquer dans l'ordre DNS, TCP, TLS puis HTTP ?** Chaque couche a un mode de panne distinct : inutile d'inspecter le certificat si le nom ne se résout pas, ni le code HTTP si le SYN n'aboutit pas. `curl -w` et `openssl s_client` localisent l'étape fautive.

**Quelle différence entre NXDOMAIN, SERVFAIL et timeout DNS ?** `NXDOMAIN` signifie un nom inexistant ou une réponse négative de zone ; `SERVFAIL` un échec serveur ou DNSSEC ; un timeout un serveur injoignable, une route ou un pare-feu. Les causes diffèrent.

**Que racontent `Recv-Q`, `CLOSE-WAIT` et `TIME-WAIT` ?** Sur une écoute, `Recv-Q` compte les connexions en attente d'`accept()`, et un `CLOSE-WAIT` accumulé révèle une application qui n'appelle pas `close()`. `TIME-WAIT` est normal côté fermeture active pendant `2 × MSL`.

**Comment fonctionne un pare-feu stateful avec conntrack ?** Le premier paquet crée une entrée ; les suivants sont reconnus `ESTABLISHED` ou `RELATED`, et le NAT applique la traduction inverse au retour. Une table pleine ou un flux asymétrique casse ce suivi : surveillez `conntrack -S`.

**À quoi servent un namespace réseau, un veth et un bridge ?** Le namespace isole interfaces, routes et sockets ; le veth est un câble virtuel entre deux namespaces ; le bridge commute les trames L2 entre ses ports. C'est la base des conteneurs et des CNI.

**Pourquoi le page cache ne garantit-il pas la durabilité ?** `write()` place les données en mémoire et rend la main avant le stockage ; seul `fsync()` force l'écriture du fichier et de ses métadonnées. Un crash avant writeback peut donc perdre des écritures récentes.

## Mini-scénario

1. **Symptôme** : après le déploiement d'un tunnel entre deux sites, SSH se connecte puis se fige dès qu'une commande renvoie beaucoup de texte. Les petits `ping` répondent.
2. **Qualifier** : `getent ahosts` et `curl -w` montrent que DNS et handshake TCP/TLS vont vite, mais que le transfert explose sur les grosses réponses. La panne touche les gros paquets.
3. **Observer** : `ss -tinp` montre des connexions `ESTABLISHED` avec retransmissions en hausse ; une capture bornée côté client montre des paquets de 1500 octets dans le tunnel sans réponse aux suivants.
4. **Tester la MTU** : `ping -M do -s 1472` passe sur le LAN mais échoue vers le site distant, et `tracepath` signale une MTU plus basse. Le tunnel encapsule et l'ICMP `fragmentation needed` est filtré : trou noir PMTU.
5. **Corriger** : réduire la MTU du tunnel ou activer un MSS clamp, en notant la valeur précédente. Vérifier que `ping -M do` à la nouvelle taille passe et qu'une grosse réponse `curl` aboutit, puis surveiller retransmissions et drops NIC.

## Si vous ne retenez que cinq choses

Le noyau est la source de vérité : `ip`, `ss`, `nft`, `/proc` et les compteurs priment sur la configuration.

Un fichier supprimé ouvert occupe encore le disque, et un système peut manquer d'inodes avant de manquer de blocs.

TCP se lit par états et par files : `Recv-Q`, `SYN-RECV`, `CLOSE-WAIT` et `TIME-WAIT` désignent chacun une cause différente.

Diagnostiquez DNS, TCP, TLS, HTTP et MTU dans l'ordre, avec une commande qui prouve chaque étape.

En incident, observez, changez une seule chose, notez vos actions et gardez une preuve horodatée pour pouvoir revenir en arrière.

# Examen final — Linux & réseau en pratique

**Durée conseillée** : 2 h · Partie 1 sans documents ; parties 2 et 3 avec l'accès à une machine de test ou la documentation des commandes si possible. **Corrigés détaillés en annexe E.** **Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. On évalue la rigueur du diagnostic, la justification des commandes et la capacité à préserver l'existant, pas la mémorisation de options exotiques.

## Partie 1 — Questions de compréhension (30 points)

Répondez en 3 à 6 lignes par question, avec une commande ou un mécanisme à l'appui.

1. **(3 pts)** Pourquoi un processus peut-il continuer à écrire dans un fichier supprimé, et comment retrouver l'espace perdu ?
2. **(3 pts)** Expliquez la différence entre `CAP_NET_BIND_SERVICE`, un binaire `setuid root` et `sudo`, en termes de surface d'attaque.
3. **(3 pts)** Pourquoi `write()` suivi d'un crash peut-il perdre des données ? Décrivez le rôle de `fsync()` et du writeback.
4. **(3 pts)** Un serveur a un namespace réseau avec `lo` seul. Pourquoi ne peut-il pas joindre Internet même avec `CAP_NET_ADMIN` ? Que faut-il ajouter au minimum ?
5. **(3 pts)** Quelle différence entre une route par défaut et `net.ipv4.ip_forward=1` ? Pourquoi les deux sont-ils nécessaires pour router entre deux namespaces ?
6. **(3 pts)** Un client voit des sockets en `CLOSE-WAIT` qui s'accumulent. Expliquez la cause probable, la couche responsable et une action correcte.
7. **(3 pts)** Pourquoi un certificat valide pour `www.example.com` échoue-t-il pour `api.example.com` ? Quel champ vérifier et comment le tester avec `curl` sans modifier `/etc/hosts` ?
8. **(3 pts)** Expliquez le rôle de `ct state established,related accept` dans un pare-feu `nftables` à politique `drop`, et pourquoi cela ne suffit pas pour une nouvelle connexion entrante.
9. **(3 pts)** Un `tcpdump` montre un `SYN` unique sans réponse ; un autre montre un `RST` immédiat après le `SYN`. Que concluez-vous dans chaque cas ?
10. **(3 pts)** Pourquoi `journalctl -b` ne suffit-il pas pour analyser un incident après redémarrage, et comment rendre les journaux persistants ?

## Partie 2 — Analyse et exercices pratiques (30 points)

### Exercice 2.1 — Service systemd durci et diagnostic d'un processus (12 points)

Un service `metrics-agent` tourne comme `root`, écoute sur `0.0.0.0:9100`, écrit dans `/var/lib/metrics-agent/state.db` et lit sa configuration dans `/etc/metrics-agent/config.yaml`. Le service n'est pas compromis mais expose trop de privilèges.

1. **(4 pts)** Donnez les directives systemd minimales pour le faire tourner avec un utilisateur dédié, un système de fichiers en lecture seule (sauf `/var/lib/metrics-agent`), sans nouvelles capacités, avec un filtre d'appels système et un cgroup mémoire borné. Justifiez chaque directive.
2. **(4 pts)** Comment vérifieriez-vous les privilèges effectifs du processus et ses descripteurs ouverts ? Citez les commandes et les fichiers `/proc` à consulter.
3. **(4 pts)** Le service échoue au démarrage avec `status=226/NAMESPACE`. Proposez une démarche de diagnostic et trois causes probables liées aux directives de durcissement.

### Exercice 2.2 — Routage, nftables et NAT (8 points)

Soit un routeur Linux qui relie `10.20.0.0/24` (interface `eth1`) à `10.30.0.0/24` (interface `eth0`) et doit masquer le premier réseau vers le second.

```nft
table inet lab {
  chain forward {
    type filter hook forward priority filter; policy drop;
    ip saddr 10.20.0.0/24 ip daddr 10.30.0.0/24 ct state new accept
    counter comment "forward drops"
  }
  chain postrouting {
    type nat hook postrouting priority srcnat; policy accept;
    ip saddr 10.20.0.0/24 oifname "eth0" masquerade
  }
}
```

1. **(3 pts)** Pourquoi les réponses du serveur `10.30.0.10` vers le client `10.20.0.20` risquent-elles d'être bloquées malgré la règle `new` ? Quelle règle manque-t-il et à quel endroit ?
2. **(2 pts)** Quelles conditions de routage et de `sysctl` sont indispensables pour que ce schéma fonctionne ?
3. **(3 pts)** Un client interne veut joindre le service via son adresse publique ; expliquez le problème du hairpin NAT et une règle `nftables` possible pour le corriger.

### Exercice 2.3 — Enquête sur une panne de bout en bout (10 points)

Un utilisateur signale que `https://api.exemple.local/health` renvoie parfois `504` après 30 secondes, alors que le service applicatif semble « OK ». On dispose d'un accès SSH au client, au reverse proxy et au backend.

1. **(4 pts)** Proposez une séquence ordonnée de commandes et d'observations pour distinguer DNS, routage, pare-feu, TCP, TLS et application. Précisez pour chaque étape la preuve attendue.
2. **(3 pts)** Sur le reverse proxy, `ss -tn` montre de nombreux états `SYN-SENT` vers le backend et `ss -lnt` montre une file `Recv-Q` saturée sur le port d'écoute. Interprétez et proposez deux actions.
3. **(3 pts)** Le client reçoit `504` alors que le backend répond en 100 ms en local. Citez deux causes réseau et une cause applicative possibles, et la commande qui permet de trancher.

## Partie 3 — Études de cas (40 points)

### Cas 1 — « Le serveur est lent depuis la mise à jour TLS » (20 points)

Depuis le renouvellement d'un certificat et une mise à jour de configuration de reverse proxy, un site interne présente des ralentissements intermittents. Les symptômes :

- `curl -v` montre parfois un handshake TLS très long, parfois immédiat ;
- les logs du proxy montrent des `upstream timed out` ;
- `ip -s link` sur le serveur montre des `dropped` qui augmentent sur l'interface de sortie ;
- `ss -ti` sur les connexions établies affiche `retrans` et `unacked` élevés ;
- `nft list ruleset` contient une règle `tcp dport 443 ct state new accept` dans `input`, mais aucune règle `established` ;
- le certificat contient un seul SAN `internal.exemple.local`, alors que certains clients appellent `api.internal.exemple.local` ;
- le DNS a un TTL de 300 s et le renouvellement des entrées se fait toutes les 10 min.

**Questions** :

1. **(6 pts)** Classez les symptômes en causes plausibles et distinguez ce qui relève de la configuration TLS, du pare-feu, du DNS, du réseau et de la capacité. Expliquez chaque lien de causalité.
2. **(7 pts)** Proposez un plan d'action ordonné, avec les commandes de vérification, les modifications exactes à apporter et les précautions pour ne pas interrompre les flux existants.
3. **(7 pts)** Définissez les indicateurs et tests à mettre en place pour éviter une régression : vérification de certificat, tests de handshake, surveillance `ss`/`nft`/`ip`, test de charge, canary et retour arrière.

### Cas 2 — Concevoir un bastion d'accès durci et observable (20 points)

Une équipe doit donner accès à des serveurs de production à plusieurs prestataires. Le bastion actuel est une machine unique avec un compte `admin` partagé, SSH ouvert à tous, pas de journal persistant et un script manuel de sauvegarde des logs. On demande une conception Linux/réseau réaliste pour 50 administrateurs, sans réécrire les applications.

**Questions** :

1. **(6 pts)** Proposez une architecture réseau et d'isolation : segmentation, namespaces ou sous-réseaux, flux autorisés, point d'entrée, rebond, séparation des plans d'administration et de supervision. Justifiez les choix par les menaces.
2. **(7 pts)** Définissez l'authentification, les privilèges et le durcissement : comptes nominatifs, clés SSH, MFA si possible, `sudoers`, capabilities, `nftables`, journalisation `auditd`/`journald` persistante, rotation et export distant. Expliquez le moindre privilège pour deux rôles (lecture seule et exploitation).
3. **(7 pts)** Décrivez l'observabilité et la réponse à incident : métriques, alertes actionnables, conservation des logs, procédure de confinement, gestion des clés, revue des accès et postmortem. Quels angles morts du bastion actuel votre conception corrige-t-elle ?

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Diagnostic | Modifie au hasard, ignore l'existant | Hypothèses ordonnées, commandes justes | Preuves par couche, préserve les flux et les preuves |
| Privilèges et isolation | Compte partagé, root partout | Utilisateur dédié, règles de base | Moindre privilège mesuré, namespaces/cgroups, audit |
| Réseau et filtrage | Confond route, forwarding et NAT | Règles correctes, politique `drop` réfléchie | Conntrack, asymétrie, tests et retour arrière |
| Exploitation | Pas de métriques ni de rétablissement | Logs, alertes, sauvegardes | SLO, runbooks, postmortem, exercices |
| Communication | Confus | Structuré | Priorisé, daté, actionnable et vérifiable |

> **Consigne** : toute réponse qui recommande `flush ruleset` en production, `curl -k`, `chmod 777`, de désactiver SELinux/AppArmor ou de supprimer les journaux pour « aller plus vite » ne peut pas obtenir la note maximale.

# Annexe A — Glossaire

| Terme | Définition opérationnelle |
|---|---|
| **ACL** | Liste de contrôle d'accès étendant les permissions POSIX classiques à des utilisateurs/groupes nommés (`getfacl`/`setfacl`). Les ACL sont évaluées après les bits de base et avant les masks. |
| **ARP / NDP** | Protocoles de résolution d'adresse L2 : ARP pour IPv4, Neighbor Discovery Protocol (ICMPv6) pour IPv6. `ip neigh` montre les entrées apprises, vieillissantes ou en échec (`FAILED`). |
| **Backlog (socket)** | File des connexions acceptées par le noyau mais pas encore prises par `accept()`, bornée par `listen()` et `net.core.somaxconn`. Un `Recv-Q` d'écoute élevé ou `ListenOverflows` signale une application trop lente à accepter. |
| **Bridge Linux** | Commutateur logiciel L2 (`br0`) qui apprend les MAC et commute les trames entre ports (`veth`, interfaces physiques, VLAN). Peut porter une IP pour router/terminer des flux. |
| **Capability** | Privilège fin découpé dans root (`CAP_NET_ADMIN`, `CAP_NET_RAW`, `CAP_SETUID`…). Stockée sur le processus (effective/permitted/inheritable) ou sur un fichier (`getcap`/`setcap`). Réduit la surface par rapport à `setuid root`. |
| **Cgroup v2** | Hiérarchie unique de contrôle des ressources processus (CPU, mémoire, I/O, pids) et de comptabilité. Comprend `memory.max`, `cpu.max`, `io.max`, compteurs et pression PSI ; base de systemd et Kubernetes. |
| **Conntrack** | Suivi des connexions dans netfilter (`nf_conntrack`) qui mémorise les tuples et états (`NEW`, `ESTABLISHED`, `RELATED`, `INVALID`) pour le filtrage stateful et le NAT. Table bornée par `nf_conntrack_max`. |
| **DNAT / SNAT** | Réécriture de l'adresse de destination (souvent en `prerouting`, pour publier un service) ou de source (en `postrouting`/`output`, pour masquer un réseau). `masquerade` est un SNAT dynamique vers l'IP de l'interface de sortie. |
| **Descripteur de fichier (fd)** | Entier du processus désignant une entrée de la table des fichiers ouverts (`/proc/<pid>/fd`). Un fichier supprimé reste accessible tant qu'un fd l'ouvre. |
| **DNS (enregistrements)** | `A`/`AAAA` (adresses), `CNAME` (alias), `MX` (mail), `TXT` (SPF/DKIM/vérification), `SRV` (service/port/cible), `NS` (autorité), `SOA` (série/TTL négatif), `CAA` (autorités autorisées). |
| **`fstab`** | Table des systèmes de fichiers montés au démarrage (`/etc/fstab`). Préférer UUID/label, tester avec `mount -a` et `findmnt` ; `nofail` évite un blocage si le volume manque mais masque une panne. |
| **`fsync()`** | Appel système forçant l'écriture sur stockage des données et métadonnées du fichier. Nécessaire à la durabilité transactionnelle ; `sync` global ne remplace pas un protocole applicatif. |
| **Hairpin NAT** | Cas où un client interne accède à un service via l'adresse publique du routeur ; le retour doit être routé/NATé correctement, souvent avec une règle supplémentaire de SNAT. |
| **Inode** | Métadonnées d'un fichier (type, permissions, propriétaire, tailles, blocs, timestamps, pointeurs de données), hors nom. Un système de fichiers peut être plein d'inodes avant d'être plein de blocs (`df -i`). |
| **`ip rule` / table de routage** | Mécanisme de routage par politique : les règles choisissent une table selon source, destination, `fwmark`, interface ; `ip route get` montre la décision effective. |
| **Journald** | Collecteur de journaux de systemd, indexé par unité, PID, priorité, temps. Peut être volatile (RAM) ou persistant (`/var/log/journal`) ; exportable en JSON. |
| **LSM (SELinux/AppArmor)** | Linux Security Modules : contrôle d'accès obligatoire au-delà des permissions discrétionnaires. Bloque ou journalise selon une politique ; complémentaire d'`auditd`. |
| **MTU / MSS** | MTU : taille maximale d'une unité de transmission IP sur un lien (1500 Ethernet, réduite par tunnels). MSS : taille max de données TCP, généralement MTU − 40. Une incohérence provoque pertes ou blocages après le handshake. |
| **Namespace Linux** | Isolation d'une ressource système par processus : `mnt`, `pid`, `net`, `user`, `uts`, `ipc`, `cgroup`, `time`. `unshare`/`nsenter` créent ou rejoignent un namespace ; base des conteneurs. |
| **Netfilter / nftables** | Cadre noyau de filtrage, NAT et suivi ; hooks `prerouting`/`input`/`forward`/`output`/`postrouting`. `nftables` unifie IPv4/IPv6/ARP/bridge avec tables, chaînes, sets et maps ; application atomique via `nft -f`. |
| **Page cache** | Mémoire des pages de fichiers en RAM, gérée par le noyau. `write()` y écrit d'abord ; le writeback écrit ensuite vers le disque. Utile pour la lecture, mais ne garantit pas la durabilité avant `fsync()`. |
| **qdisc** | File d'attente de sortie du noyau (`fq_codel`, `fq`, `netem`, `cake`). Gère l'ordonnancement, le shaping et la latence ; `tc -s qdisc` montre drops et backlog. |
| **Ring buffer NIC** | Tampon circulaire entre la carte réseau et le driver (`ethtool -g`). Trop petit → drops ; trop grand → latence et mémoire supplémentaires. |
| **RPS / RFS / XPS** | Répartition logicielle des paquets reçus par CPU (RPS), orientation vers le CPU de l'application (RFS), choix de la file TX par CPU émetteur (XPS). Utiles quand la NIC a peu de files ou en virtualisation. |
| **Seccomp** | Filtre de syscalls par processus (BPF) autorisant ou refusant des appels ou des arguments ; renforce l'isolation, difficile à maintenir sans générateur adapté. |
| **Socket** | Point de communication noyau (`socket()`), identifié par famille, protocole, adresses et ports. TCP a des files send/receive et des états ; `ss -tinp` les expose. |
| **Sparse file** | Fichier dont certains blocs ne sont pas alloués (trous), créé par `truncate`/`seek` ; la taille apparente (`ls -s`, `du --apparent-size`) diffère de l'espace réel (`du`). |
| **SUID** | Bit `setuid` : le processus s'exécute avec l'UID du propriétaire du binaire. Banque d'attaque classique ; préférez capabilities ou `sudo` ciblé. `find / -perm -4000` pour l'inventaire. |
| **Systemd unit** | Objet déclaratif `.service`, `.socket`, `.mount`, `.timer`, etc. Contient `ExecStart`, `User`, durcissement (`ProtectSystem`, `NoNewPrivileges`, `PrivateTmp`, `RestrictAddressFamilies`), dépendances et cgroup. |
| **TCP (états)** | `LISTEN`, `SYN-SENT`, `SYN-RECV`, `ESTABLISHED`, `FIN-WAIT-1/2`, `CLOSE-WAIT`, `LAST-ACK`, `TIME-WAIT`, `CLOSED`. Chaque état oriente vers une cause précise (application, réseau, backlog). |
| **`TIME_WAIT`** | État du côté qui ferme activement, durant 2 × MSL, pour absorber les segments retardés et fiabiliser la fermeture. Normal en grand nombre côté client ; ne pas le « régler » avec des paramètres obsolètes. |
| **`veth`** | Paire d'interfaces virtuelles reliées : ce qui sort d'une extrémité entre sur l'autre. Base des namespaces réseau, des bridges et des CNI Kubernetes. |
| **Writeback** | Processus noyau qui écrit périodiquement les pages sales du page cache vers le stockage (`vm.dirty_*`, `sync`, `fsync`). Un pic de writeback peut créer de la latence et des blocages. |
| **XFS / ext4 / Btrfs / ZFS** | Systèmes de fichiers : ext4 (stable, réservation root, `fsck`), XFS (gros volumes, `xfs_repair`, pas de shrink), Btrfs/ZFS (snapshots, checksums, sous-volumes). Le choix impacte réparation, snapshots et performances. |
| **Auditd** | Démon d'audit noyau traçant les événements (`execve`, accès fichiers, identités) via des règles `auditctl`/`augenrules` ; consultable avec `ausearch`/`aureport`. Ne remplace ni LSM ni collecte distante. |
| **Chaîne de custody** | Ensemble des preuves et métadonnées (heure, source, empreinte SHA-256, personne, transferts) prouvant qu'un artefact d'incident n'a pas été modifié. |

# Annexe B — Checklists et modèles

## B.1 Durcissement d'un serveur Linux

**Identités et accès**

- [ ] Comptes nominatifs, pas de compte générique partagé ; comptes de service sans shell ni mot de passe (`nologin`), UID dédiés.
- [ ] SSH : `PermitRootLogin no`, `PasswordAuthentication no` si clés seulement, groupe d'accès restreint (`AllowUsers`/`AllowGroups`), `MaxAuthTries`, bannière ou logs d'accès, `AuthorizedKeysFile` protégé.
- [ ] MFA ou bastion pour les accès administrateur exposés ; clés avec passphrase ; révocation des départs et rotation.
- [ ] `sudoers` : règles par commande et par rôle (`visudo`, fichiers dans `/etc/sudoers.d`), pas de `NOPASSWD: ALL` large, `Defaults use_pty`, journalisation des commandes.

**Moindre privilège et isolation**

- [ ] Services non root si possible, utilisateur système dédié par service, `User=`/`Group=` dans l'unité systemd.
- [ ] Capabilities explicites (`AmbientCapabilities`, `CapabilityBoundingSet`) pour les seuls besoin (ex. `CAP_NET_BIND_SERVICE`, `CAP_NET_RAW`), jamais root complet par défaut.
- [ ] Durcissement systemd : `NoNewPrivileges=yes`, `ProtectSystem=strict`, `ProtectHome=yes`, `PrivateTmp=yes`, `ProtectKernelTunables=yes`, `ProtectControlGroups=yes`, `RestrictAddressFamilies=`, `RestrictNamespaces=yes`, `LockPersonality=yes`, `MemoryDenyWriteExecute=yes`, `SystemCallFilter=@system-service`.
- [ ] `ReadWritePaths=` limité aux états nécessaires ; répertoires de données en `0750`/`0700`.
- [ ] LSM en mode enforcing (SELinux `getenforce`/`sestatus`, AppArmor `aa-status`) ; pas de désactivation pour « faire passer » un service.
- [ ] Fichiers SUID inventoriés (`find / -perm -4000 2>/dev/null`), capabilities (`getcap -r / 2>/dev/null`), crontabs et timers revus.

**Mise à jour et surface**

- [ ] Paquets minimaux, services inutiles désactivés, ports en écoute inventoriés (`ss -lntup`).
- [ ] Mises à jour de sécurité planifiées, redémarrages/correctifs noyau suivis, versions de bibliothèques TLS et de pare-feu documentées.
- [ ] Pare-feu local à politique `drop` avec flux `new` explicitement autorisés (`nftables`), règle `established,related` et compteurs.
- [ ] Journal persistant (`Storage=persistent`) avec rétention bornée ; `auditd` pour l'identité, les privilèges et les persistance ; export distant si critique.
- [ ] Sauvegardes testées par restauration ; secrets hors code et journaux ; gestion des clés et certificats avec rappel d'expiration.

## B.2 Réseau, routage et nftables

- [ ] Interfaces nommées et documentées (`ip -br link`), adresses et MTU cohérentes de bout en bout (tunnels, VLAN, overlay).
- [ ] Routes par défaut et routes spécifiques vérifiées avec `ip route get` ; forwarding activé uniquement sur les routeurs (`net.ipv4.ip_forward`).
- [ ] `rp_filter` adapté (strict si routage symétrique, lâche si multi-homing) ; `conntrack` dimensionné et surveillé.
- [ ] Pas de `flush ruleset` en production ; tables dédiées (`table inet <service>`), application atomique `nft -f`, sauvegarde du ruleset avant modification (`nft list ruleset > fichier`).
- [ ] Politique `drop` sur `input` et `forward` ; `iifname "lo" accept` ; `ct state established,related accept` ; `ct state invalid drop` ; règles `new` explicites par service et source.
- [ ] NAT : `masquerade` en `postrouting` avec `oifname` précis ; DNAT en `prerouting` ; retour routé ; hairpin documenté.
- [ ] Logs de drop avec `limit rate` ; compteurs sur les règles critiques ; surveillance des `ListenOverflows`/`SYN` et de la table conntrack.
- [ ] Tests après modification : connectivité autorisée, port non autorisé bloqué, NAT vérifié côté serveur, `nft list ruleset` relu, retour arrière prêt.

## B.3 Diagnostic d'incident réseau

**Avant de toucher**

- [ ] Heure précise, fuseau, changement récent (déploiement, certificat, DNS, règle nft, route, montée de version) notés.
- [ ] Périmètre : un client, un site, un service ou tout ? IPv4 et IPv6 concernés ? Depuis quand ?
- [ ] État initial capturé : `ip -br addr`, `ip route get <dst>`, `ss -lntup`, `nft list ruleset`, `journalctl -p err --since`, `ip -s link`.

**Par couche**

- [ ] **Nom** : `getent ahosts <nom>`, `dig <nom>`, `/etc/resolv.conf` du processus, cache/TTL, `ndots`/suffixe de recherche.
- [ ] **Route** : `ip route get <ip>`, source choisie, interface, passerelle ; forwarding si transit ; MTU.
- [ ] **L2** : `ip neigh`, `bridge fdb`, VLAN, état `UP`/`LOWER_UP` des deux extrémités `veth`/lien.
- [ ] **Filtrage/NAT** : `nft list ruleset`, compteurs des règles, `conntrack -L` ciblé, `rp_filter`, asymétrie ; port `drop` vs `reject`/`RST`.
- [ ] **Transport** : `ss -tanp`, `ss -tinp`, `Recv-Q`/`Send-Q`, `SYN-SENT`/`SYN-RECV`/`CLOSE-WAIT`/`TIME_WAIT`, retransmissions, backlog.
- [ ] **TLS/HTTP** : `openssl s_client -servername ...`, SAN/date/chaîne, ALPN, `curl -v -w` (DNS/TCP/TLS/TTFB/total), logs du proxy et du backend.
- [ ] **Application** : logs corrélés, timeouts, pool de connexions, saturation CPU/mémoire, erreurs de lecture/écriture, files applicatives.
- [ ] **Capture** : `timeout` + `tcpdump -nn -s 96 -w` avec filtre précis, analyse des `SYN`, `RST`, retransmissions, ICMP ; supprimer la capture après usage.

## B.4 Modèle de rapport d'audit ou d'incident

| Champ | Contenu attendu |
|---|---|
| **ID / titre** | `INC-2026-001` — « 504 intermittents sur api.exemple.local » ; titre factuel, sans conclusion hâtive. |
| **Sévérité / statut** | Critique/élevée/moyenne/faible ; ouvert, contenu, éradiqué, rétabli, clôturé. |
| **Dates** | Début, détection, confinement, rétablissement, clôture (avec fuseau). |
| **Périmètre** | Services, machines, réseaux, utilisateurs, données touchés ; ce qui n'est **pas** touché. |
| **Impact** | Disponibilité, latence, intégrité, confidentialité, conformité ; symptôme vu par l'utilisateur. |
| **Chronologie** | Heure, acteur, action, commande, résultat, source de vérité (journal, capture, métrique). |
| **Hypothèses / preuves** | Hypothèse testée, commande, sortie ou fichier horodaté ; ce qui a été éliminé et pourquoi. |
| **Cause racine** | Mécanisme technique (pas seulement « erreur humaine »), conditions favorisantes. |
| **Actions immédiates** | Confinement, préservation des preuves, contournement, communication. |
| **Remédiation** | Correctif, propriétaire, échéance, test de non-régression, risque de retour arrière. |
| **Prévention** | Détection, alerte, runbook, formation, revue d'architecture, exercice. |
| **Annexes** | Empreintes SHA-256 des preuves, extraits de logs sans secrets, captures expurgées. |

## B.5 Runbook « service HTTP inaccessible »

1. **Qualifier** : `curl -v --max-time 5 https://service/health` depuis un client ; noter le code/erreur et l'heure. Vérifier si d'autres clients sont touchés.
2. **DNS** : `getent ahosts service`, `dig service` (serveur local et public), TTL, réponse NXDOMAIN/SERVFAIL/timeout.
3. **TCP** : `nc -vz -w 3 <ip> 443` ou `ss` côté serveur ; `RST` = port fermé/rejet, timeout = route/filtre/MTU.
4. **TLS** : `openssl s_client -connect <ip>:443 -servername service -alpn h2 </dev/null` ; vérifier code 0, dates, SAN, chaîne.
5. **Proxy/backend** : logs du proxy (`upstream timed out`, `502`, `504`), `ss -tn` vers l'upstream, santé du backend, saturation CPU/mémoire/pool.
6. **Réseau local serveur** : `ip -br link`, `ip -s link`, `ip route get <client>`, `nft list ruleset`, compteurs de `drop`, `conntrack -S`, MTU.
7. **Capture ciblée** : si nécessaire, `timeout 15 tcpdump -nn -s 96 -w /tmp/inc.pcap 'host <ip> and tcp port 443'`, puis analyse et suppression.
8. **Décision** : si un changement récent est identifié, revenir à l'état précédent (certificat, règle, route, version) plutôt que d'empiler les correctifs ; journaliser l'heure et la commande.
9. **Clôture** : confirmer le rétablissement par plusieurs clients et 5 minutes de métriques ; rédiger le rapport et les actions de prévention.

## B.6 Checklist de TP (à joindre au rendu)

- [ ] Objectif, environnement (VM/namespaces, versions noyau/distribution), heure et périmètre.
- [ ] Commandes exécutées et sorties significatives (pas de copié-collé illisible de centaines de lignes).
- [ ] Preuve du fonctionnement attendu et du cas d'échec contrôlé.
- [ ] Nettoyage effectué (`ip netns del`, `nft delete table`, `umount`, suppression des fichiers temporaires), état initial restauré.
- [ ] Risques identifiés et ce qui aurait été différent en production.
- [ ] Trois enseignements ou erreurs rencontrées, avec la commande qui a permis de trancher.

# Annexe C — Bibliographie et sources primaires

Les sources primaires (documentation du noyau, manuels, RFC, publications des éditeurs) priment sur les tutoriels et articles de blog, souvent datés ou simplifiés. Vérifiez la version et la date de chaque source.

## Noyau Linux et système

- **Documentation du noyau Linux** (`kernel.org/doc/html/latest/`) : `admin-guide/`, `networking/`, `filesystems/`, `cgroup-v2.rst`, `mm/`, `trace/`, `bpf/`. En particulier `networking/nf_conntrack-sysctl.rst`, `networking/ip-sysctl.rst`, `networking/nftables.rst` et `admin-guide/cgroup-v2`.
- **Pages de manuel Linux** (`man7.org/linux/man-pages/`) : `ip(8)`, `ss(8)`, `ip-netns(8)`, `bridge(8)`, `tc(8)`, `nft(8)`, `iptables(8)`, `auditctl(8)`, `ausearch(8)`, `journalctl(1)`, `systemd.exec(5)`, `systemd.resource-control(5)`, `systemd.mount(5)`, `capabilities(7)`, `namespaces(7)`, `cgroups(7)`, `seccomp(2)`, `fsync(2)`, `write(2)`, `socket(7)`, `tcp(7)`, `proc(5)`.
- **LWN.net** et **Linux Weekly News** pour les changements noyau (cgroups, netfilter, io_uring, scheduling) ; toujours vérifier la version concernée.
- **nftables** : site `nftables.org`, wiki `wiki.nftables.org`, exemples de la distribution (`/usr/share/doc/nftables/examples/`), manuel `nft(8)`.
- **systemd** : manuels `systemd.exec`, `systemd.service`, `systemd-networkd`, `systemd-resolved`, `journald.conf`, `systemd-analyze` (`freedesktop.org/software/systemd/man/`).
- **auditd** : documentation `linux-audit.com` (projet), manuels `audit.rules(7)`, `augenrules(8)`, `aureport(8)`.

## Réseau et protocoles

- **RFC éditeur** (`rfc-editor.org`) : RFC 791 (IPv4), RFC 8200 (IPv6), RFC 826 (ARP), RFC 4861 (NDP), RFC 9293 (TCP, 2022), RFC 768 (UDP), RFC 1034/1035 (DNS), RFC 6891 (EDNS0), RFC 8446 (TLS 1.3), RFC 9110/9111/9112/9113/9114 (HTTP/1.1, HTTP/2, HTTP/3), RFC 9000/9001/9002 (QUIC), RFC 7230 (HTTP/1.1 historique).
- **W. Richard Stevens**, *TCP/IP Illustrated, Volume 1* (2e éd.) : référence sur la pile TCP/IP, à compléter par les RFC récentes (TCP 2022, QUIC).
- **Brendan Gregg**, *Systems Performance* (2e éd., 2020) et *BPF Performance Tools* (2019) : méthodologie, `perf`, `bpftrace`, systèmes d'exploitation et réseaux.
- **Documentation des outils** : `tcpdump.org` et manuel `pcap-filter(7)` ; `wireshark.org` et `tshark(1)` ; `mtr`, `tracepath`, `socat`, `fio`, `iperf3` ; documentation de `ethtool(8)` et du driver de votre NIC (compteurs `ethtool -S`).
- **Kubernetes Networking / CNI** : documentation Kubernetes (Services, NetworkPolicy, DNS pour Services et Pods), spécification CNI (`containernetworking/cni`), Cilium/Calico selon le déploiement ; utile pour relier Linux réseau aux conteneurs.
- **TLS/PKI** : documentation OpenSSL (`openssl s_client`, `openssl x509`, `openssl verify`), **Mozilla SSL Configuration Generator**, recommandations ANSSI/NIST sur TLS et la gestion des certificats ; RFC 5280 (X.509) pour les noms et la validation.

## Stockage, systèmes de fichiers et I/O

- **Documentation noyau** : `admin-guide/mm/`, `filesystems/ext4/`, `filesystems/xfs/`, `filesystems/btrfs/`, `block/` ; `vm.dirty_*` dans `admin-guide/sysctl/vm.rst`.
- **Manuels** : `fstab(5)`, `mount(8)`, `findmnt(8)`, `lsblk(8)`, `blkid(8)`, `mkfs.ext4(8)`, `tune2fs(8)`, `xfs_repair(8)`, `fio(1)`, `iostat(1)`, `vmstat(8)`, `iotop(8)`.
- **XFS.org**, **ext4 wiki** et **OpenZFS/Btrfs documentation** pour les spécificités de réparation, snapshots, quotas et checksums.

## Sécurité, audit et réponse à incident

- **NIST** : SP 800-61 (réponse à incident), SP 800-123 (sécurité des serveurs), SP 800-190 (conteneurs), SP 800-53 (contrôles), SP 800-207 (zéro confiance) ; **NIST Cybersecurity Framework**.
- **ANSSI** : guides d'hygiène informatique, recommandations Linux, journalisation, durcissement et crise cyber ; **CIS Benchmarks** pour Linux et Kubernetes (vérifier la version et les écarts assumés).
- **OWASP** : Top 10, ASVS, Cheat Sheet Series (TLS, logging, secrets, authentification) ; utile pour les applications exposées derrière le bastion.
- **MITRE ATT\&CK** (persistance, exécution, découverte, mouvement latéral) et **CISA/NSA Kubernetes Hardening Guide** pour structurer les contrôles et détections.
- **Ross Anderson**, *Security Engineering* (3e éd.) : modèles de menace, conception, sécurité des systèmes ; **Bruce Schneier**, *Secrets and Lies* (culture, à compléter par les recommandations récentes).
- **SRE** : *Site Reliability Engineering* et *The Site Reliability Workbook* (Google) pour SLI/SLO, alerting, postmortem sans blâme et gestion de crise.

## Outils à connaître

- **Système** : `systemd`, `journalctl`, `systemd-analyze`, `auditd`/`ausearch`/`aureport`, `strace`, `ltrace`, `lsof`, `ps`, `top`, `htop`, `procps`, `util-linux` (`lsblk`, `findmnt`, `nsenter`, `unshare`), `iproute2` (`ip`, `ss`, `bridge`, `tc`, `nstat`), `nftables`.
- **Réseau** : `tcpdump`, `tshark`/Wireshark, `mtr`, `tracepath`, `socat`, `curl`, `openssl`, `dig`/`kdig`, `nc`, `iperf3`, `ethtool`, `conntrack`, `dropwatch`, `perf`, `bpftrace`.
- **Stockage/I/O** : `fio`, `iostat`, `vmstat`, `iotop`, `smartctl`, `df`, `du`, `fsck`/`xfs_repair`, `blkid`, `lsblk`.
- **Conteneurs/CI** : `containerd`/`crictl`, `runc`, `docker`/`podman`, `kubectl`, `kind`/`k3s` pour les labs ; outils de scan d'images et de configuration selon la chaîne d'outils de l'organisation.

> **Conseil de lecture** : pour chaque outil, lisez la documentation de la version installée (`--help`, changelog) et testez sur une VM jetable avant d'appliquer en production. Les commandes et options évoluent plus vite que les principes.

# Annexe D — Formulaire et aide-mémoire

## D.1 Aide-mémoire des commandes

**Fichiers, montages, I/O**

```bash
df -h; df -i                       # espace par système de fichiers / inodes
du -xhd1 /var | sort -h            # tailles sans traverser les montages
lsof +L1                           # fichiers supprimés encore ouverts
findmnt --real                     # montages réels
lsblk -f; blkid                    # périphériques, UUID, filesystems
mount -a; findmnt /chemin          # tester fstab et vérifier
fallocate -l 1G f; truncate -s 1G g # alloué réellement / sparse
grep -E 'Dirty|Writeback' /proc/meminfo
iostat -xz 1 5; vmstat 1 5         # débit/latence disque, attente I/O
sysctl vm.dirty_ratio vm.dirty_background_ratio
```

**Processus, services, privilèges**

```bash
ps -eo pid,ppid,user,stat,etime,cmd --sort=start_time
systemctl status svc; systemctl show svc -p MainPID -p ControlGroup
journalctl -u svc --since '1 hour ago' --no-pager
journalctl -p err -b --no-pager
systemd-analyze verify /etc/systemd/system/svc.service
systemd-run --unit=lab --property=MemoryMax=64M /usr/bin/sleep 60
getent passwd user; id user; sudo -l -U user
getcap -r / 2>/dev/null; find / -xdev -perm -4000 2>/dev/null
cat /proc/PID/{cmdline,status,cgroup}; tr '\0' ' ' </proc/PID/cmdline
```

**Namespaces, réseau, routage**

```bash
ip -br link; ip -br addr; ip -s link
ip route show table all; ip route get 10.10.0.5; ip rule show
ip neigh; bridge link; bridge fdb show
ip netns add ns; ip netns exec ns ip -br addr; ip netns pids ns
ip link add veth-a type veth peer name veth-b
ip link set veth-a netns ns-a
ip link add br0 type bridge; ip link set veth-b master br0
sysctl net.ipv4.ip_forward net.ipv4.conf.all.rp_filter
ethtool -k eth0; ethtool -g eth0; ethtool -S eth0 | grep -E 'drop|err|miss'
grep -E 'eth0|ens|enp' /proc/interrupts
```

**TCP, DNS, TLS, HTTP**

```bash
ss -lntp; ss -tanp; ss -tinp; ss -s
ss -tn state time-wait; ss -tn state close-wait
sysctl net.core.somaxconn net.ipv4.tcp_max_syn_backlog
grep -E 'ListenOverflows|ListenDrops|TCPBacklogDrop' /proc/net/netstat
getent ahosts example.com; dig example.com A +noall +answer
dig +trace example.com; dig @1.1.1.1 example.com A
openssl s_client -connect example.com:443 -servername example.com -alpn h2 </dev/null
curl -v --max-time 10 https://example.com/ 2>&1 | head -60
curl -sS -o /dev/null -w 'dns=%{time_namelookup} tcp=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total}\n' https://example.com/
```

**Pare-feu, capture, performance**

```bash
nft list ruleset; nft -a list chain inet lab forward
nft -f /tmp/lab.nft; nft list table inet lab
conntrack -L 2>/dev/null | head; conntrack -S 2>/dev/null | head
timeout 20 tcpdump -i eth0 -nn -s 96 -w /tmp/cap.pcap 'host 10.0.0.5 and tcp port 443'
tcpdump -nn -tttt -r /tmp/cap.pcap
tshark -r /tmp/cap.pcap -Y 'tcp.analysis.retransmission'
mtr -rwzc 20 198.51.100.10; tracepath -n 198.51.100.10
tc -s qdisc show dev eth0; tc qdisc show dev eth0
strace -f -e trace=network -p PID 2>&1 | head -40
```

**Audit et incident**

```bash
auditctl -s; auditctl -l; ausearch -k identity --start today | tail -40
aureport --auth --summary
journalctl --disk-usage; journalctl -o json-pretty _PID=1234 | head
ls -l /var/log/journal 2>/dev/null || echo "journal volatile"
systemctl --failed --no-pager; last -a | head
ss -lntup; ps -eo pid,user,lstart,cmd --sort=start_time | tail -30
sha256sum preuve.log; date --iso-8601=seconds
```

## D.2 Tableau des états TCP

| État | Côté typique | Signification | Signal d'alerte |
|---|---|---|---|
| `LISTEN` | serveur | socket en écoute | `Recv-Q` proche du backlog, `ListenOverflows` |
| `SYN-SENT` | client | `SYN` envoyé, attend `SYN-ACK` | accumulation vers un backend = perte/route/filtre |
| `SYN-RECV` | serveur | `SYN` reçu, `SYN-ACK` envoyé | accumulation = backlog/saturation/flood |
| `ESTABLISHED` | client/serveur | connexion ouverte | `Recv-Q` plein = application lente ; `retrans` élevé |
| `FIN-WAIT-1/2` | actif | fermeture initiée, attend `FIN`/`ACK` | accumulation = pair ne ferme pas |
| `CLOSE-WAIT` | passif | pair a fermé, application n'a pas fermé | bug applicatif (pas de `close()`) |
| `LAST-ACK` | passif | `FIN` envoyé, attend `ACK` final | rare, temporaire |
| `TIME-WAIT` | actif | attente 2 × MSL | normal côté client ; volume élevé = connexions courtes |
| `CLOSED` | — | plus de socket | — |

## D.3 Signaux et arrêt des processus

| Signal | Effet | Usage |
|---|---|---|
| `SIGTERM` (15) | demande d'arrêt propre | défaut de `systemctl stop`, `kill` ; le service doit nettoyer et quitter |
| `SIGINT` (2) | interruption (Ctrl-C) | arrêt interactif ; souvent traité comme `SIGTERM` |
| `SIGHUP` (1) | terminal fermé / rechargement | selon le programme : recharger config ou terminer |
| `SIGKILL` (9) | arrêt immédiat, non interceptable | dernier recours ; pas de nettoyage, pas de flush |
| `SIGSTOP`/`SIGCONT` | suspendre/reprendre | debug, pas de confinement de sécurité |
| `SIGSEGV`/`SIGBUS` | faute mémoire | crash ; analyser core dump et logs |

Un service systemd correct gère `SIGTERM`, termine ses acceptations, vide ses files dans un délai (`TimeoutStopSec`), puis quitte avec un code 0 ou non nul selon la politique. Un `KillMode=` mal réglé ou un processus qui ignore `SIGTERM` mène à un `SIGKILL` après timeout : à éviter pour les bases de données et files persistantes.

## D.4 Modèle de ruleset nftables

```nft
table inet mon_service {
  set mes_reseaux { type ipv4_addr; flags interval; elements = { 10.0.0.0/8 } }

  chain input {
    type filter hook input priority filter; policy drop;
    iifname "lo" accept
    ct state established,related accept
    ct state invalid drop
    ip saddr @mes_reseaux tcp dport { 22, 443 } ct state new accept
    meta l4proto icmp accept
    counter comment "drops input"
  }

  chain forward {
    type filter hook forward priority filter; policy drop;
    counter comment "forward interdit par defaut"
  }

  chain output {
    type filter hook output priority filter; policy accept;
  }
}
```

Appliquer avec `nft -f fichier.nft`, vérifier `nft list ruleset`, conserver une sauvegarde et un retour arrière. En production, ne jamais charger un fichier contenant `flush ruleset` sans avoir identifié toutes les tables (Docker, Kubernetes, libvirt, fail2ban).

## D.5 Arbre de diagnostic rapide

```text
Le nom se résout-il ? (getent ahosts / dig)
├─ non → resolv.conf, nsswitch, DNS, cache, TTL, proxy
└─ oui
   Le paquet sort-il et revient-il ? (ip route get, tcpdump)
   ├─ non → route, forwarding, ARP/ND, rp_filter, MTU, nft drop, conntrack
   └─ oui
      La connexion TCP s'établit-elle ? (ss -tanp, tcpdump)
      ├─ non → SYN-SENT/SYN-RECV, backlog, RST vs drop, port, pare-feu
      └─ oui
         TLS est-il valide ? (openssl s_client, curl -v)
         ├─ non → SAN, chaîne, date, SNI, ALPN, magasin de confiance
         └─ oui
            HTTP répond-il correctement ? (curl -w, logs proxy/backend)
            ├─ non → code 4xx/5xx, timeouts, pool, application
            └─ oui → latence/charge : ss -ti, mpstat, iostat, nft compteurs
```

## D.6 Ordres de grandeur (à vérifier sur votre matériel)

| Élément | Ordre de grandeur | Remarque |
|---|---|---|
| RTT loopback | < 0,05 ms | ne représente pas une NIC réelle |
| RTT LAN | 0,1-1 ms | selon switch, virtualisation, charge |
| RTT inter-datacenter | 20-150 ms | dépend de la distance et du routage |
| Fenêtre TCP nécessaire (10 Gb/s, 10 ms) | ~12,5 Mo | `débit × RTT` |
| Table conntrack | 64 k-1 M entrées | selon RAM/`nf_conntrack_max` ; chaque entrée a un coût |
| MTU Ethernet | 1500 | jumbo 9000 si tout le chemin suit ; VXLAN ~1450 |
| `TIME_WAIT` | 60 s typique | 2 × MSL sur Linux ; normal côté client |
| Backlog par défaut | 4096 (`somaxconn`) | vérifier la valeur effective et la file applicative |
| MTU loopback | 65536 | pas de segmentation matérielle |

# Annexe E — Corrigés des TP, ateliers et examen

> **Avertissement** : les corrigés donnent la démarche, les invariants, les preuves attendues et les pièges. Une solution qui atteint le résultat sans nettoyage, sans preuve ni explication du risque n'est pas complète. Adaptez toujours les noms d'interfaces, versions et chemins à votre environnement de test.

## E.1 TP 1 — Service durci, permissions et diagnostic

**Unité de référence** (`/etc/systemd/system/mon-app.service`) :

```ini
[Unit]
Description=Application de démonstration durcie
After=network.target

[Service]
Type=simple
User=app
Group=app
ExecStart=/usr/bin/python3 /usr/local/lib/mon-app/app.py
Restart=on-failure
RestartSec=2
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictNamespaces=yes
LockPersonality=yes
MemoryDenyWriteExecute=yes
SystemCallArchitectures=native
SystemCallFilter=@system-service
CapabilityBoundingSet=
AmbientCapabilities=
ReadWritePaths=/var/lib/mon-app
MemoryMax=128M
TimeoutStopSec=10
KillSignal=SIGTERM

[Install]
WantedBy=multi-user.target
```

**Points clés** :

- `User=app`/`Group=app` suppriment le besoin de root ; `NoNewPrivileges` empêche l'escalade par SUID/capabilities ; `ProtectSystem=strict` rend `/usr`, `/etc`, `/boot` en lecture seule, donc `ReadWritePaths=/var/lib/mon-app` est indispensable pour l'état.
- `SystemCallFilter=@system-service` peut bloquer des appels utilisés par un interpréteur ou une bibliothèque : testez, lisez `journalctl -u mon-app`, ajoutez seulement les exceptions nécessaires (`SystemCallFilter=~@...` ou liste). Ne désactivez pas tout le filtre pour un seul appel.
- `CapabilityBoundingSet=` vide les capabilities ; si le service écoute sur un port < 1024, ajoutez uniquement `CAP_NET_BIND_SERVICE` via `AmbientCapabilities=CAP_NET_BIND_SERVICE` et `CapabilityBoundingSet=CAP_NET_BIND_SERVICE`, ou préférez un port > 1024 et un proxy.
- **Panne 1** : `chmod 0550` supprime l'écriture pour le groupe `app` ; Python échoue à `write_text` (`PermissionError: [Errno 13]`), le service sort en erreur — systemd l'a bien lancé, c'est l'application qui échoue. `journalctl -u mon-app -p err` montre l'exception ; `namei -l /var/lib/mon-app/etat.txt` vérifie chaque composant du chemin.
- **Panne 2** : `ProtectSystem=strict` donne `Read-only file system` pour `/etc/mon-app/etat.txt` ; la bonne réponse est de déplacer l'état dans `/var/lib/mon-app` (ou `StateDirectory=mon-app`) plutôt que d'ouvrir `/etc` en écriture. `ReadWritePaths=/etc/mon-app` serait un choix de dernier recours, à documenter et restreindre.
- **Panne 3** : avec `LimitNOFILE=16`, l'ouverture du 17e fd échoue (`Too many open files`) ; `ls -l /proc/$PID/fd` montre les fd ouverts. Augmenter la limite sans corriger la fuite (fichiers non fermés, sockets oubliées) ne fait que retarder l'échec.
- **Vérifications** : `systemd-analyze verify`, `systemd-analyze security mon-app.service`, `systemctl status`, `cat /proc/$PID/cgroup` (le PID est dans le cgroup du service), `ls -l /proc/$PID/fd`, `kill -TERM "$PID"` (arrêt propre, pas de `SIGKILL`), puis `systemctl stop` et suppression de l'unité. Le cgroup doit borner `memory.max` et `pids.max` selon la configuration.

## E.2 TP 2 — Loop device, filesystem, montage persistant et I/O

**Attendu** :

- `truncate -s 2G /tmp/linux-lab.img` crée un fichier creux ; `losetup --find --show` expose `/dev/loopN` ; `sfdisk` écrit une table DOS et une partition Linux ; `partprobe`/`kpartx` rend `${LOOP}p1` visible ; `mkfs.ext4 -L labdata` crée le système de fichiers.
- `blkid -s UUID -o value` récupère l'UUID ; `mount -o noatime "UUID=..." /srv/labdata` monte le volume ; `findmnt` montre la source, le type et les options effectives (`noatime`).
- L'entrée `/etc/fstab` doit utiliser l'UUID et `nofail` (pour un volume non critique) ; `mount -a` teste sans redémarrer. **Piège** : le loop device créé manuellement n'est pas recréé au boot ; pour un montage persistant réel, il faut une unité `systemd` avec `ExecStart=/sbin/losetup ...` ou un fichier de configuration systemd, ou accepter que le TP soit temporaire. `nofail` évite un boot bloqué si le volume manque mais peut masquer une panne : à réserver aux volumes non critiques et à surveiller.
- `fallocate -l 1G` alloue des blocs réels ; `truncate -s 1G` crée un fichier creux : `ls -ls` et `du` montrent l'écart. Les **inodes** peuvent être épuisés même avec de l'espace libre (`df -i`), et `lsof +L1` révèle les fichiers supprimés encore ouverts.
- `dd ... conv=fsync` compare écriture tamponnée et synchronisée ; sur un loop device, les performances sont celles du fichier sous-jacent et du page cache, pas d'un disque réel. `iostat -xz` et `vmstat` relèvent `await`, `aqu-sz`, `wa` ; `fio --direct=1` évite le cache.
- Nettoyage : `umount`, `losetup -d`, suppression de l'image et de l'entrée `fstab` ; vérifier `findmnt` et `losetup -a` pour l'absence de résidus.

**Preuves** : sortie de `lsblk -f`, `findmnt`, `df -h`/`df -i` avant et après les fichiers, et une phrase expliquant pourquoi le montage manuel ne survit pas au reboot.

## E.3 TP 3 — Réseau virtuel namespaces, veth, bridge

**Attendu** :

- Le bridge `br-lab` est `UP`, porte `10.10.0.254/24` ; `ns-a` et `ns-b` ont chacun un `veth` avec `10.10.0.1/24` et `10.10.0.2/24`, `lo` et `veth` `UP`, route par défaut via `10.10.0.254`.
- `bridge link` montre les ports `veth-a-br`/`veth-b-br` attachés à `br-lab` ; `bridge fdb show br br-lab` contient les MAC des namespaces après le premier ping. `ip neigh` dans `ns-a` montre `10.10.0.2` en `REACHABLE` ou `STALE`.
- `ping` entre `ns-a` et `ns-b` fonctionne en L2 ; `ping 10.10.0.254` fonctionne si le bridge a une IP et que `input`/`output` ne filtrent pas ; `ping -M do -s 1472` passe car la MTU des veth/bridge est 1500 (réduisez la MTU pour observer l'échec).
- **Pannes** : `veth-b-br down` coupe le carrier de `veth-b` et le ping échoue ; `ip route del default` dans `ns-a` empêche d'atteindre la passerelle mais pas `10.10.0.2` (même sous-réseau, route connectée). `ip route get <dst>` montre la décision ; `ip neigh` passe en `FAILED`/`INCOMPLETE` si le L2 manque.
- **Routage entre sous-réseaux** : `ns-r` avec deux veth dans deux bridges, `net.ipv4.ip_forward=1` dans `ns-r`, routes de retour dans `ns-a`/`ns-b` (ou routes par défaut vers `ns-r`), et vérification avec `ip route get` des deux côtés. Un ping qui marche dans un sens échoue souvent au retour si la route manque.
- Nettoyage : supprimer d'abord les namespaces (`ip netns del`), puis les bridges ; vérifier `ip -br link` et `bridge link`.

**Preuves** : table des adresses, sortie de `ip route get`, `bridge link`, `ip neigh`, et explication de chaque panne provoquée.

## E.4 TP 4 — TCP, files, backlog et capture

**Attendu** :

- `ss -lntp 'sport = :9000'` montre `LISTEN` et le PID du serveur ; après le lancement du client, `ss -tanp` montre `ESTABLISHED` et `ss -tinp` montre `Recv-Q`/`Send-Q`, `rtt`, `unacked`, `bytes_acked`. Pendant le `sleep(3)`, le client a déjà remis 8 MiB ; le serveur n'a pas lu, donc les octets sont dans le buffer de réception/la fenêtre : le débit est limité par le réseau et la fenêtre, pas par la taille du `write()`.
- `listen(0)`/`somaxconn` bas + connexions non acceptées produisent des `SYN-RECV` et/ou des `ListenOverflows` ; `ss -lnt` montre `Recv-Q` proche du backlog. Remettre les valeurs d'origine et vérifier `/proc/net/netstat`.
- Fermeture : le client qui ferme pendant le `sleep` laisse le serveur en `CLOSE-WAIT` s'il ne lit pas jusqu'à `EOF` et ne ferme pas ; un `RST` dans `tcpdump` apparaît en cas de fermeture brutale ou de données non lues. Un `CLOSE-WAIT` permanent est un bug applicatif (pas un problème réseau) ; corriger la boucle de lecture et la fermeture.
- `netem loss 5%` produit des retransmissions visibles dans `tcpdump` et `ss -ti` (`retrans` qui monte, `cwnd` qui diminue). Sans `netem`, documenter la commande et expliquer le mécanisme.
- `ping -M do -s 1472` échoue si un saut a une MTU < 1500 et que `DF` est positionné ; `tracepath`/ICMP `fragmentation needed` indique la PMTU. Un `ping` de 56 octets passe car le paquet est petit.

**Pièges de capture** : `-i lo` pour le loopback, `-nn` pour éviter la résolution, `-c`/`timeout` pour borner, supprimer le pcap après usage.

## E.5 TP 5 — Filtrer et NATer un réseau de namespaces

**Attendu** :

- `ns-client` (`10.10.1.2`) a une route par défaut via `10.10.1.1` ; `ns-server` (`10.10.2.2`) via `10.10.2.1` ; `ns-router` a les deux interfaces, `ip_forward=1`, et `rp_filter=2` (ou `0` selon le lab, à justifier).
- Le `forward` en `policy drop` doit contenir `ct state established,related accept` **avant** de n'autoriser que le trafic `new` voulu (`ip saddr 10.10.1.2 ip daddr 10.10.2.2 tcp dport 8080`). Sans la règle `established,related`, les paquets de retour sont supprimés et le client ne reçoit jamais la réponse HTTP. Le ping fonctionne grâce à la règle ICMP ; le port 9999 est bloqué par la politique.
- `postrouting` avec `oifname "veth-s-r" masquerade` réécrit la source du client en `10.10.2.1` ; le log du serveur (`/tmp/http-lab.log`) montre `10.10.2.1` comme client. `conntrack -L` dans `ns-router` montre l'entrée NAT et l'état ; `nft -a list chain` permet de lire les compteurs.
- **Exercice de panne** : sans `established,related`, le retour de la connexion HTTP est bloqué car il ne correspond pas à une nouvelle connexion sortante autorisée ; la politique `drop` s'applique. Une règle de log limitée (`limit rate 5/second`) avant le `drop` aide à confirmer, sans noyer `journalctl -k`.
- Nettoyage : tuer les serveurs dans les namespaces (`ip netns pids | xargs kill`), supprimer les namespaces, vérifier `ip netns list`, `ip -br link`, `nft list ruleset` dans les namespaces restants.

**Preuves** : sortie HTTP 200 sur 8080, échec/timeout sur 9999, ligne du log avec l'adresse NATée, compteurs avant/après.

## E.6 TP 6 — Audit et incident simulé

**Attendu** : un rapport structuré (modèle B.4) contenant :

- l'état initial et l'empreinte de l'unité suspecte (`systemd-run ... lab-listener`), son PID, son cgroup, son `cmdline`, ses fichiers ouverts, ses logs et l'adresse d'écoute (`ss -ltnp`);
- la chronologie exacte : création de l'unité, premier `curl`, collecte, règle `nftables` de confinement, arrêt, suppression ;
- la preuve du confinement : `curl` en échec après la règle `tcp dport 4444 drop` dans la table `inet lab_incident` de priorité `-10`, sans modifier les autres tables ; puis suppression de la table ;
- les limites de l'audit : journal volatile par défaut, absence de collecte distante, règles `auditd` non configurées, absence de hash des preuves, compte partagé, etc. ;
- les actions préventives : `Storage=persistent`, export `journald`/`auditd`, règles ciblées, rétention, alertes, revue des unités/timers/crons/clés, procédure de confinement documentée.

**Pièges**

- Supprimer le service avant d'avoir collecté
- `nft flush ruleset` en production
- Laisser la table `inet lab_incident` ou le fichier `/tmp/audit-lab`
- Oublier de remettre le journal ou les réglages modifiés.
- Un bon rendu cite au moins une commande de preuve par affirmation.


## E.7 Corrigés des ateliers des modules 2, 6, 8 et 9

- **Module 2 (privilèges/namespaces)** : `unshare --user --map-root-user --mount --pid --fork --net` crée un environnement isolé ; `lsns`, `nsenter -t PID -m -n -u -i -p`, `/proc/PID/status` (`CapEff`, `NoNewPrivs`, `Seccomp`), `cat /proc/PID/cgroup`. Un processus dans un user namespace peut sembler root **dans** le namespace sans l'être sur l'hôte ; les capabilities sont limitées au namespace et aux fichiers possédés par l'UID mappé. Vérifiez `CapBnd`/`CapEff`, les LSM (`getenforce`/`aa-status`) et les cgroups v2 (`memory.max`, `pids.max`, `cpu.max`). Réduire les privilèges : supprimer les capabilities inutiles, utiliser `NoNewPrivileges`, un utilisateur dédié, des namespaces et des limites ; tester que le service fonctionne toujours.
- **Module 6 (DNS/TLS/HTTP)** : `openssl req -x509 ... -addext 'subjectAltName=DNS:lab.local'` génère un certificat auto-signé ; `curl --resolve lab.local:8443:127.0.0.1` sans `--cacert` doit échouer (`self-signed certificate`), avec `--cacert /tmp/lab.crt` doit réussir. `openssl s_client -connect 127.0.0.1:8443 -servername lab.local` montre `Verify return code` et le SAN. Le scénario `Could not resolve host` se diagnostique dans l'ordre : `resolv.conf` du processus, `getent`, `dig` vers le résolveur local, `dig @1.1.1.1`, route/pare-feu UDP 53, proxy. `curl -w` sépare `time_namelookup`, `time_connect`, `time_appconnect`, `time_starttransfer`, `time_total`.
- **Module 8 (capture)** : la capture doit montrer `SYN`, `SYN-ACK`, `ACK`, requête HTTP, réponse, puis `FIN`/`ACK` (ou `RST`). Un port fermé renvoie `RST` ; un `drop` laisse des `SYN` répétés sans réponse. Les retransmissions (`tcp.analysis.retransmission`) et `ss -ti` (`retrans`) se confirment mutuellement. Une MTU trop faible fait échouer `ping -M do -s 1472` et produit un ICMP `fragmentation needed` ; si cet ICMP est filtré, la connexion se bloque après le handshake. Le rapport doit citer le fichier pcap, les numéros de paquets/heures et la conclusion, puis supprimer la capture.
- **Module 9 (performance)** : le test `veth` + `netem delay` montre la relation `débit ≤ fenêtre / RTT` ; un RTT plus élevé réduit le débit d'un flux si la fenêtre ne change pas. Les buffers TCP ont un effet mesurable mais peuvent augmenter la latence ; les ring buffers trop grands ajoutent du bufferbloat. Sur un `veth`, les offloads/IRQ matériels ne s'appliquent pas : le test valide la pile et l'application, pas la NIC. Un rapport complet donne débit, RTT, `ss -ti`, CPU (`mpstat`), compteurs avant/après et les limites du test.

## E.8 Corrigé de l'examen — Partie 1

1. **Fichier supprimé encore ouvert** : le nom est retiré du répertoire et le lien est décrémenté, mais l'inode et ses blocs restent alloués tant qu'un processus détient un descripteur ouvert (`/proc/PID/fd`).
    - `lsof +L1` (ou `lsof | grep deleted`) montre ces fichiers
    - Libérer l'espace exige de fermer le fd ou d'arrêter/recharger le processus (sans le tuer en production sans précaution).
    - Vérifier aussi les montages cachés, inodes épuisés et snapshots.

2. **`CAP_NET_BIND_SERVICE`** : capability accordée à un processus/binaire pour écouter sur un port privilégié (< 1024), sans devenir root :
    - Le reste du processus reste non privilégié.
    - **`setuid root`** : le binaire s'exécute avec l'UID 0 complet, surface d'attaque maximale (toute faille = root).
    - **`sudo`** : élévation contrôlée, journalisée, par utilisateur et par commande, avec politique `sudoers`
    - Préférable pour l'administration interactive, mais à restreindre et auditer.
    - Pour un service, préférez utilisateur dédié + capability minimale, ou port > 1024 derrière un proxy.

3. **`write()`** copie dans le page cache et rend la main :
    - Un crash avant le **writeback** perd les pages sales.
    - `fsync(fd)` force l'écriture des données et métadonnées du fichier sur le stockage
    - Pour une transaction, l'application doit écrire les données, les synchroniser et respecter un ordre (journal/WAL, `fsync` du répertoire pour les créations/renommages).
    - `sync` global n'est pas une barrière transactionnelle par fichier et peut être coûteux.

4. **Namespace avec `lo` seul** : il n'a ni interface de sortie, ni route vers un réseau externe, ni voisin/ passerelle :
    - `CAP_NET_ADMIN` dans ce namespace ne crée pas de connectivité.
    - Il faut au minimum une paire `veth` (une extrémité dans le namespace, l'autre dans un bridge/hôte), une adresse IP, une route par défaut via la passerelle, et côté hôte le forwarding + NAT/route de retour
    - Vérifier `ip route get` et `ip neigh`.

5. **Route par défaut** : indique où envoyer un paquet dont la destination n'est pas dans une route plus spécifique :
    - Elle ne fait pas traverser un paquet par la machine.
    - **`ip_forward=1`** autorise le noyau à recevoir et retransmettre un paquet qui ne lui est pas destiné.
    - Router entre deux namespaces exige les deux : les routes des extrémités (ou du routeur) et le forwarding sur la machine qui fait le transit, plus le retour.

6. **`CLOSE-WAIT`** : le pair a envoyé `FIN`, le noyau local a acquitté, mais l'application n'a pas appelé `close()` (souvent elle ne lit pas jusqu'à `EOF` ou fuit la socket).
    - C'est un problème applicatif, pas réseau
    - `ss -tnp state close-wait` identifie le PID, les logs/code révèlent la boucle non fermée
    - Corriger la lecture/fermeture et redéployer.
    - Ne pas régler par un timeout noyau.

7. **Certificat** : le nom demandé doit figurer dans le `subjectAltName` (SAN) :
    - `www.example.com` seul ne couvre pas `api.example.com` (les navigateurs ne se fient plus au `CN`).
    - Tester avec `curl --resolve api.example.com:443:<ip> https://api.example.com/` (sans modifier `/etc/hosts`) ou `openssl s_client -servername api.example.com` et vérifier `Verify return code` + SAN.
    - Un SAN d'API ou un certificat wildcard correct (`*.example.com`) résout le problème.

8. **`ct state established,related accept`** : dans un `input`/`forward` à politique `drop`, il laisse revenir les réponses des connexions déjà vues par conntrack et les erreurs associées (ICMP), sans ouvrir de nouveaux flux.
    - Il ne suffit pas pour une nouvelle connexion entrante car le premier paquet est `new` et doit être autorisé explicitement (port, source, protocole)
    - Sinon il est supprimé et la connexion ne s'établit jamais.

9. **`SYN` sans réponse** : perte ou filtrage en `drop` (route absente, pare-feu, MTU/ICMP, serveur saturé, ARP) :
    - À corréler avec `ip route get`, `nft` compteurs, `tcpdump` aux deux extrémités.
    - **`RST` immédiat** : port fermé (aucun écouteur) ou rejet explicite (`reject`) par un pare-feu/une application
    - Vérifier `ss -lntp` et les règles.
    - `RST` indique une réponse active, pas un silence réseau.

10. **`journalctl -b`** ne montre que le boot courant :
    - Si le journal est volatile (`Storage=auto` sans `/var/log/journal`), les entrées disparaissent au reboot.
    - Rendre persistant : créer `/var/log/journal` (ou `Storage=persistent` dans `/etc/systemd/journald.conf`), `systemctl restart systemd-journald`, vérifier `journalctl --disk-usage`, borner `SystemMaxUse`/`MaxRetentionSec`, et exporter vers un collecteur distant pour résister à une compromission locale.


## E.9 Corrigé de l'examen — Partie 2

### Exercice 2.1 — Service systemd durci (12 points)

```ini
[Unit]
Description=Agent de métriques
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=metrics-agent
Group=metrics-agent
ExecStart=/usr/local/bin/metrics-agent
Restart=on-failure
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectControlGroups=yes
RestrictNamespaces=yes
LockPersonality=yes
MemoryDenyWriteExecute=yes
RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX
CapabilityBoundingSet=
AmbientCapabilities=
SystemCallFilter=@system-service
ReadWritePaths=/var/lib/metrics-agent
MemoryMax=128M
TimeoutStopSec=15

[Install]
WantedBy=multi-user.target
```

- **Justification** : utilisateur dédié et `NoNewPrivileges` réduisent l'escalade ; `ProtectSystem=strict` rend `/usr`, `/etc`, `/boot` non modifiables ; `ReadWritePaths` autorise uniquement l'état ; `PrivateTmp`/`PrivateDevices` isolent `/tmp` et les périphériques ; `SystemCallFilter` restreint les appels ; `CapabilityBoundingSet=` retire toutes les capabilities, suffisant pour un port > 1024 ; `MemoryMax` borne le cgroup ; `RestrictAddressFamilies` limite les sockets réseau (retirez `AF_UNIX` si non nécessaire, ajoutez le besoin exact).
- **Vérification des privilèges** : `systemctl show metrics-agent -p MainPID -p ControlGroup -p User` ; `cat /proc/$PID/status` (`Uid`, `Gid`, `CapEff`, `CapPrm`, `NoNewPrivs`, `Seccomp`) ; `ls -l /proc/$PID/fd` ; `ss -lntp 'sport = :9100'` ; `cat /proc/$PID/limits` ; `systemd-cgls` ; `getcap /usr/local/bin/metrics-agent` ; `systemd-analyze security metrics-agent`.
- **`status=226/NAMESPACE`** : systemd n'a pas pu créer un namespace (`ProtectHome`, `PrivateTmp`, `PrivateDevices`, `ProtectKernelModules`, `RestrictNamespaces`, etc.) ou un chemin `ReadWritePaths` n'existe pas. Vérifier `systemctl status`, `journalctl -u metrics-agent`, `systemd-analyze verify`, l'existence des chemins (`/var/lib/metrics-agent` propriété de `metrics-agent`), les limites du noyau/conteneur (`unshare`, `mount`), SELinux/AppArmor, et les options incompatibles. Retirer une directive à la fois pour isoler, puis documenter le compromis ; ne pas désactiver globalement les protections.
- **Échecs typiques** : `User=metrics-agent` inexistant (`217/USER`), `ReadWritePaths` pointant vers un chemin absent (`226/NAMESPACE`), filtre seccomp trop strict (service qui meurt sur un syscall), port 9100 correct (> 1024) sans capability nécessaire. Tester avec `systemd-analyze verify` et un démarrage manuel sous l'utilisateur.

### Exercice 2.2 — Routage, nftables et NAT (8 points)

1. La règle `new` n'autorise que le premier paquet client → serveur :
    - Les paquets de retour serveur → client sont `established` et ne correspondent pas à `ip saddr 10.20.0.0/24 ...`, donc la politique `drop` les supprime.
    - Ajouter dans `forward`, **avant** la règle `new` : `ct state established,related accept`.
    - On peut aussi restreindre la règle `new` à `ct state new` et garder un `counter`.

2. `net.ipv4.ip_forward=1` sur le routeur :
    - Le client doit avoir une route vers `10.30.0.0/24` via `10.20.0.1` (ou une route par défaut) et le serveur une route vers `10.20.0.0/24` via `10.30.0.1`
    - Vérifier `ip route get` des deux côtés, `rp_filter` compatible et l'absence d'un autre pare-feu.
    - Les deux réseaux sont directement connectés sur le routeur.

3. **Hairpin NAT** : un client interne qui accède au service par l'IP publique du routeur voit le paquet DNATé vers le serveur :
    - Si le serveur répond directement au client (même sous-réseau ou route directe), la réponse ne repasse pas par le routeur et conntrack ne peut pas inverser le NAT.
    - Ajouter un SNAT/masquerade pour le flux hairpin (par exemple dans `postrouting`, `ip saddr 10.20.0.0/24 ip daddr 10.30.0.0/24 ct status dnat masquerade`, ou une règle spécifique après DNAT) pour forcer le retour par le routeur
    - Tester avec `conntrack -L` et une capture.
    - Documenter le coût et l'asymétrie.


### Exercice 2.3 — Enquête sur 504 (10 points)

1. Séquence : **client** `getent hosts api.exemple.local` + `dig` (DNS, TTL) :
    - `ip route get <ip>` (route/interface)
    - `nc -vz`/`curl -v --max-time` (TCP/TLS/HTTP)
    - **proxy** `ss -tn` vers backend, `ss -lnt`, logs (`upstream timed out`, temps), `journalctl -u proxy`
    - **backend** `ss -lntp`, logs, `curl -v http://127.0.0.1:<port>/health` local
    - `tcpdump` ciblé client↔proxy et proxy↔backend si nécessaire.
    - Preuves : réponse DNS + TTL, `ip route get` cohérent, port ouvert (`ss`), handshake TLS valide (`openssl`), code HTTP et temps par phase (`curl -w`), logs corrélés par heure.

2. `SYN-SENT` nombreux vers le backend : le proxy tente d'ouvrir des connexions qui n'aboutissent pas (backend saturé, port fermé/filtré, backlog plein, mauvais DNS/route)
    - `Recv-Q` saturé sur le port d'écoute du proxy indique que le proxy n'accepte pas assez vite (surcharge CPU/I/O, blocage, backlog trop petit).
    - Actions : vérifier `ss -lntp`/logs backend, `ListenOverflows`, saturation CPU/mémoire, augmenter le backlog de l'application (`somaxconn` + `listen()`), ajouter des workers, timeouts et circuit breaker, redémarrer/recycler si nécessaire.

3. Backend rapide en local mais 504 : côté réseau, un pare-feu `drop`/asymétrie/MTU ou une perte entre proxy et backend, ou un DNS qui résout vers une autre instance
    - Côté applicatif, pool de connexions épuisé, timeout trop court, verrou/queue dans le proxy, réponse lente uniquement sous charge.
    - Trancher : `curl -v` local puis via l'IP du backend depuis le proxy, `ss -tn`/`ss -ti`, `tcpdump` sur le lien proxy↔backend, logs du proxy avec temps `upstream_connect`/`upstream_response`, métriques de pool.


## E.10 Corrigé de l'examen — Partie 3

### Cas 1 — « Le serveur est lent depuis la mise à jour TLS » (20 points)

**Classement des symptômes** :

- **Certificat/SAN** : les clients qui appellent `api.internal.exemple.local` échouent au handshake (SAN absent), pas forcément avec lenteur ; ils peuvent déclencher des retries et de la charge. Vérifier avec `openssl s_client -servername api...` et `curl --resolve`. Corriger en réémettant le certificat avec les deux SAN (ou wildcard adapté) et en mettant à jour la chaîne complète.
- **Pare-feu** : l'absence de `established,related` dans `input` bloque les réponses aux connexions initiées par le serveur (DNS, OCSP, mises à jour, éventuellement health checks) et peut provoquer des timeouts applicatifs. Ajouter la règle avant les règles `new` ; vérifier les compteurs de drop et `conntrack`.
- **Réseau/capacité** : `dropped` sur l'interface de sortie + `retrans`/`unacked` élevés évoquent une saturation de la NIC/ring buffer, un qdisc qui perd, une MTU/tunnel ou des pertes réseau ; les handshakes TLS lents et `upstream timed out` peuvent être des retransmissions. Corréler `ss -ti`, `ethtool -S`, `ip -s link`, `tc -s qdisc`, `mpstat`/`%soft`, une capture et un test de débit ; vérifier les changements de MTU/tunnel et la charge depuis la mise à jour (plus de CPU TLS ? plus de connexions ?).
- **DNS** : TTL 300 s et renouvellement toutes les 10 min peuvent laisser des clients sur une ancienne IP (ou un cache local) ; les timeouts intermittents peuvent venir d'un mélange ancien/nouveau serveur. Vérifier les réponses `dig` depuis plusieurs clients, `resolvectl`, et la cohérence des enregistrements. Réduire le TTL avant migration (planifié) et vérifier la propagation.
- **TLS/configuration** : renouvellement du certificat et changement de configuration peuvent modifier les protocoles/ciphers, les session tickets, OCSP, le timeout de handshake, la taille de chaîne ou les ALPN ; comparer la configuration avant/après, vérifier `s_client` (protocole, cipher, OCSP, chaîne), les logs du proxy et `curl -w` (TLS vs TTFB).

**Plan ordonné** :

1. Capturer l'état : date des changements, `openssl s_client` pour les deux noms, `curl -v`/`-w` depuis client, `nft list ruleset` + compteurs, `ss -tn`/`-tin` sur proxy et backend, `ip -s link`, `ethtool -S`, `tc -s qdisc`, `mpstat`.

2. Vérifier DNS : `dig` depuis client et résolveur, TTL, cohérence des IP, `getent ahosts`.

3. Corriger d'abord les évidences sûres et réversibles : ajouter `ct state established,related accept` en `input` (sauvegarde du ruleset, `nft -f` atomique), réémettre le certificat avec SAN complet et tester `s_client`.

4. Traiter ensuite la capacité : si `dropped`/ring/qdisc/NIC sont confirmés, ajuster ring buffers/qdisc après mesure, ajouter des connexions keep-alive, répartir la charge, vérifier MTU/tunnels
    - Ne pas empiler les `sysctl` sans preuve.

5. Valider : tests depuis plusieurs clients, les deux noms, handshake et HTTP, compteurs de drop/retrans en baisse, charge stable, logs sans `upstream timed out`, puis canary/monitoring et retour arrière documenté (ancien certificat/config, règles `nft` sauvegardées).


**Indicateurs/tests**

- Sonde TLS (`openssl s_client`/blackbox exporter) pour chaque SAN avec date d'expiration et alerte J-30
- Tests synthétiques HTTP par nom et par région
- Tableau de bord `retrans`, `unacked`, drops NIC/qdisc, `conntrack`, `%soft`, latence p95/p99
- Test de charge représentatif après changement
- Canary sur une instance
- Runbook de renouvellement de certificat et de retour arrière
- Revue de configuration avant déploiement.


### Cas 2 — Bastion d'accès durci et observable (20 points)

**Architecture attendue** :

- Séparer le plan d'administration (bastion) du plan de production et du plan de supervision ; aucun SSH direct des postes vers la production. Les prestataires se connectent via VPN ou passerelle d'accès (MFA) vers un bastion en zone DMZ administrée, puis rebondissent vers des sous-réseaux segmentés (VLAN/VRF/namespaces) selon les environnements.
- Deux niveaux si possible : bastion d'accès (authentification, MFA, proxy SSH) et hôtes cibles n'acceptant que les connexions depuis les IP du bastion (règles `nftables` par source et port), avec sortie contrôlée. Le bastion lui-même n'a pas de route directe vers les bases de données ou les réseaux non nécessaires.
- Flux autorisés explicitement : SSH/SSO vers le bastion, bastion → cibles sur 22 (ou protocole d'administration), DNS/NTP/OCSP nécessaires, métriques/logs vers la supervision ; tout le reste `drop` sur `input`/`forward`. Supervision sur un réseau séparé avec comptes de lecture seule.
- Haute disponibilité/rebond : deux bastions derrière un load balancer ou un DNS avec bascule testée, pas de point unique ; sauvegarde de configuration et procédure de reconstruction d'image.

**Authentification, privilèges, durcissement** :

- Comptes nominatifs par prestataire/administrateur, clés SSH par utilisateur (pas de clé partagée), MFA (TOTP/WebAuthn ou certificats SSH à courte durée émis par un IdP/CA), révocation immédiate à la fin de mission ; `AuthorizedPrincipalsFile`/CA SSH si certificats à courte durée. Compte `admin` partagé supprimé.
- `sudoers` minimal : rôle **lecture seule** (`less`, `journalctl`, `ss`, `systemctl status` via commandes autorisées) et rôle **exploitation** (redémarrage de services, lectures de logs, pas de shell root libre) ; `Defaults use_pty`, `log_input/output`, `requiretty` si adapté ; commandes argumentées, pas de wildcard dangereux. Préférer un outil d'accès privilégié (PAM, session recording) si disponible.
- Durcissement hôte : `NoNewPrivileges`, `ProtectSystem=strict` pour les services, capabilities minimales, SELinux/AppArmor enforcing, `nftables` politique `drop` + `established,related` + règles `new` par source, `fail2ban` ou limitation de tentatives, SSH `PermitRootLogin no`, `PasswordAuthentication no`, `AllowGroups`, `MaxAuthTries`, bannière, timeouts.
- Journalisation : `journald` persistant (`Storage=persistent`, rétention bornée) et export immédiat vers un collecteur distant ou un SIEM ; `auditd` pour l'identité, `sudoers`, clés SSH, `execve` des commandes privilégiées ; logs SSH et sessions ; horloge NTP synchronisée et fuseau documenté. Le collecteur distant est en lecture seule pour le bastion (un attaquant sur le bastion ne doit pas pouvoir effacer les journaux distants).

**Observabilité, réponse à incident et angles morts** :

- Métriques : disponibilité SSH, latence d'authentification, échecs de connexion, nombre de sessions, commandes sudo, saturation CPU/mémoire/disque/conntrack, certificats, sauvegardes ; alertes actionnables sur échecs répétés, pic d'échecs, compte inattendu, saturation, journal arrêté, expirations.
- Réponse : runbook de confinement (bloquer une session/compte via `nft`, révoquer clé/certificat, isoler le bastion du réseau de production, préserver journaux/snapshot), procédure de crise, rétablissement depuis image saine, revue des accès trimestrielle et à chaque départ, postmortem après exercice.
- Angles morts corrigés : fin du compte partagé (traçabilité nominative), suppression de l'exposition SSH directe (réduction de surface et segmentation), journal persistant + export distant (pas de perte au reboot ou compromission), rôles `sudo` explicites (moindre privilège mesurable), métriques/alertes et runbook (détection et réponse), revue des clés et MFA (cycle de vie des identités), sauvegarde/rebond testés (continuité). Les limites restantes (confiance dans l'IdP, poste du prestataire, SIEM) doivent être nommées avec un plan de vérification.
