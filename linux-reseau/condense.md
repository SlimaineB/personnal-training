# Version condensée — Linux & réseau en pratique

Ce parcours essentiel se lit en 2 à 4 heures : chaque chapitre condense un module du cours, va à l'essentiel et renvoie vers les sections détaillées pour les démonstrations, les travaux pratiques et les quiz. L'objectif est de construire un modèle mental solide du système et du réseau Linux, puis de savoir le vérifier par des commandes et des mesures plutôt que par des suppositions.

## 1. Fichiers, permissions, processus et systemd

Un serveur Linux se comprend d'abord comme un ensemble d'objets nommés, de droits et de processus qui survivent parfois à leurs noms. Ce chapitre relie trois questions que l'on croit séparées : où vivent réellement les fichiers, qui a le droit d'y accéder, et comment un service est lancé, arrêté et observé. La plupart des incidents « mystérieux » de disque plein, d'accès refusé ou de service qui redémarre en boucle trouvent leur explication dans ces mécanismes de base.

### 1.1 Le nom, l'inode et le descripteur

Un fichier n'est pas son nom. Le nom est une entrée dans un répertoire qui pointe vers un **inode**, structure qui contient les métadonnées (type, propriétaire, groupe, permissions, taille, dates, nombre de liens) et les pointeurs vers les blocs de données. Un **lien physique** est simplement un second nom vers le même inode : les deux noms partagent les mêmes données et le même compteur de liens. Un **lien symbolique**, lui, est un fichier distinct dont le contenu est un chemin textuel ; il peut devenir pendant si la cible disparaît.

Un processus n'accède pas aux fichiers par leur nom mais par des **descripteurs de fichiers** (`fd`), entiers qui désignent une entrée de sa table d'objets ouverts : fichier, socket, tube, terminal. Les descripteurs `0`, `1` et `2` correspondent respectivement à l'entrée standard, la sortie standard et la sortie d'erreur. Supprimer un nom avec `rm` décrémente le compteur de liens de l'inode, mais le noyau ne libère l'inode et ses blocs que lorsque ce compteur est nul **et** qu'aucun descripteur ne le référence encore.

L'analogie utile est celle d'un annuaire téléphonique : effacer une ligne ne coupe pas une communication déjà établie. Un service qui écrit dans un fichier de log supprimé mais gardé ouvert continue donc de remplir le disque sans qu'aucun fichier visible ne corresponde. `lsof +L1` révèle ces fichiers au compteur de liens nul, et `ls -l /proc/<pid>/fd` montre ce que tient réellement un processus. Pour observer la mécanique, comparez `stat -c 'inode=%i liens=%h'` puis `ls -li` avant et après un `ln` : les deux noms affichent le même numéro d'inode. Un million de fichiers vides peuvent aussi épuiser les inodes d'un ext4 avant d'épuiser ses blocs.

[Approfondir : inode, liens et descripteurs →](cours-complet.html#11-le-fichier-nest-pas-le-nom-inode-liens-et-descripteurs)

### 1.2 Permissions, umask, ACL et bits spéciaux

Les permissions **POSIX** s'appliquent à trois classes : le propriétaire (`u`), le groupe propriétaire (`g`) et les autres (`o`), avec les bits lire (`r`), écrire (`w`) et exécuter (`x`). Le noyau évalue ces classes dans l'ordre : si l'UID effectif est le propriétaire, seuls les bits `u` comptent, même si le groupe ou les autres accordent davantage ; sinon il vérifie l'appartenance au groupe, puis les bits `o`. Pour un répertoire, `x` permet de traverser, `r` de lister les noms et `w` de créer ou supprimer des entrées. Supprimer un fichier dépend donc des droits sur le répertoire parent, pas des droits sur le fichier lui-même.

L'**umask** est un masque de bits retirés aux permissions demandées à la création. Un fichier part de `0666` et un répertoire de `0777` ; avec un umask `027`, on obtient `0640` et `0750`. Aucun umask n'ajoute le bit `x` à un fichier ordinaire. Les **ACL** (Access Control Lists) ajoutent des permissions pour des utilisateurs ou groupes nommés sans modifier les bits POSIX ; un **masque** plafonne les droits effectifs de ces entrées. Les bits spéciaux complètent le tableau : `setuid` exécute un binaire avec l'UID de son propriétaire (cas de `passwd`), `setgid` avec son GID ou force l'héritage du groupe dans un répertoire, et le bit **sticky** empêche un utilisateur de supprimer dans `/tmp` le fichier d'un autre.

| Bit ou mécanisme | Effet principal | Risque ou piège |
|---|---|---|
| `setuid` | Exécution avec l'UID du propriétaire | Binaire modifiable = escalade de privilèges |
| `setgid` | GID du fichier, ou héritage de groupe | Partage de groupe trop large |
| Sticky | Suppression réservée au propriétaire | Ne protège pas la lecture du fichier |
| ACL | Droits fins par utilisateur ou groupe | Masque ACL qui réduit les droits annoncés |
| `umask` | Retire des bits à la création | Ne peut pas ajouter `x` à un fichier |

Les répertoires de service en `777` sont un piège classique : n'importe qui peut remplacer un fichier exécuté par le service. `namei -l /chemin/complet` affiche les droits de chaque composant du chemin, et `find / -xdev -perm -4000 -type f` recense les binaires setuid. Les attributs étendus comme `chattr +i` (immuable) ou `+a` (ajout seul) bloquent même root sur un volume compatible, mais restent modifiables par un processus disposant de la capability adaptée.

[Approfondir : permissions POSIX, ACL, umask et bits spéciaux →](cours-complet.html#12-permissions-posix-acl-umask-et-bits-speciaux)

### 1.3 Processus, signaux, sessions et limites

Un processus possède un espace d'adressage, des descripteurs, un contexte de sécurité, un parent et un état visible dans `ps`. Les états importants sont `R` (exécutable), `S` (sommeil interruptible), `D` (attente d'entrée/sortie non interruptible), `T` (arrêté) et `Z` (zombie, terminé mais non récolté par son parent). Un processus en `D` ne traite aucun signal tant que l'appel d'E/S n'a pas rendu la main : `kill -9` semble alors sans effet, et un stockage bloqué fige souvent tous les processus qui l'attendent. Un zombie a libéré sa mémoire mais conserve son entrée dans la table des processus jusqu'au `wait()` du parent.

Les **signaux** sont des notifications asynchrones. `SIGTERM` (15) demande un arrêt propre : le processus peut fermer ses fichiers, vider ses tampons et terminer. `SIGKILL` (9) tue immédiatement sans nettoyage. `SIGHUP` (1) sert souvent à recharger une configuration, et `SIGUSR1`/`SIGUSR2` sont libres selon l'application. `SIGKILL` et `SIGSTOP` ne peuvent pas être interceptés ; les autres peuvent être ignorés ou traités. La bonne pratique est d'envoyer `SIGTERM`, d'attendre un délai raisonnable, puis seulement d'escalader vers `SIGKILL`. Un `kill -9` réflexe masque la cause d'une panne et peut laisser verrous, sockets ou fichiers temporaires incohérents.

Les **limites** (`ulimit`, `prlimit`, `limits.conf`, directives systemd) encadrent le nombre de descripteurs ouverts, les processus, la mémoire verrouillée et la taille des fichiers. Un message `Too many open files` vient souvent d'une fuite de descripteurs ou d'une limite `nofile` trop basse : augmentez la limite seulement après avoir identifié la fuite. Les **sessions** et terminaux expliquent la propagation des signaux : fermer un terminal envoie `SIGHUP` aux tâches non détachées, d'où `nohup`, `setsid` ou, mieux, une unité systemd. `cat /proc/<pid>/limits` et `ps -eo pid,ppid,stat,wchan:24,comm` donnent une vue concrète de l'état d'un processus.

[Approfondir : processus, signaux, sessions et limites →](cours-complet.html#13-processus-signaux-sessions-et-limites)

### 1.4 Unités systemd, journalisation et diagnostic d'un service

systemd modélise un service comme une **unité** déclarative : commande de lancement, utilisateur, dépendances, redémarrage, limites et isolation. Le modèle le plus simple et le plus robuste est un processus **au premier plan** qui écrit sur stdout/stderr : systemd capture ces flux dans **journald** et gère l'arrêt. `Type=exec` attend le chargement effectif de l'exécutable et détecte un chemin invalide ; `Type=simple` considère le service lancé dès `exec()` ; `Type=notify` attend que l'application signale sa disponibilité.

Le redémarrage obéit à `Restart=on-failure` ou `always`, avec `RestartSec=` pour éviter une boucle agressive. `StartLimitIntervalSec` et `StartLimitBurst` font passer l'unité en échec `start-limit-hit` au-delà d'un nombre de départs. Les codes de sortie sont parlants : `143` vaut `128 + 15`, donc un arrêt par `SIGTERM` ; `137` vaut `128 + 9`, donc un `SIGKILL`, souvent après un dépassement de délai ou de mémoire. `systemctl status`, `systemctl show -p ExecMainStatus,Result,Restart` et `journalctl -u <unite> -b` forment la séquence de diagnostic de base. Sans persistance du journal (`Storage=persistent`), les entrées volatiles disparaissent au redémarrage.

Les directives de durcissement réduisent la surface d'attaque sans changer le code : `User=` non privilégié, `NoNewPrivileges=yes`, `PrivateTmp=yes`, `ProtectSystem=strict`, `ProtectHome=yes`, `ReadWritePaths=` pour les seuls chemins modifiables, `ProtectKernelModules=yes`, `RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX`, `CapabilityBoundingSet=` vide. Attention : un service durci peut voir un autre arborescence que votre shell, notamment avec `PrivateTmp` ou `ProtectSystem`. Avant de conclure qu'un fichier « n'existe pas », vérifiez le namespace de montage et le chemin réellement vu par le service. `systemd-analyze verify` valide la syntaxe et `systemd-analyze security <unite>` donne un score et des pistes. Utilisez `systemctl edit` pour créer un override dans `/etc/systemd/system/<unite>.d/`, plutôt que de modifier un fichier livré par un paquet.

[Approfondir : unités systemd et journalisation →](cours-complet.html#14-unites-systemd-et-journalisation)

### 1.5 Méthode de diagnostic et pièges du module

Face à un fichier introuvable, un disque plein ou un service en échec, procédez du plus volatile au plus stable. Pour un service : lisez d'abord `systemctl status` et `journalctl -u` avant de redémarrer ; relevez le code de sortie et le dernier signal ; vérifiez `systemctl cat` et les overrides ; inspectez le processus principal (`ps`, `/proc/<pid>/fd`, `cgroup`) ; seulement ensuite modifiez la configuration et relancez. Pour un problème de fichier : `namei -l` montre les droits de chaque répertoire parent, `stat` montre l'inode et les dates, `lsof` montre qui tient le fichier ouvert, `findmnt --target` montre le montage effectif.

Les pièges fréquents sont de croire qu'un `rm` libère toujours l'espace, de raisonner sur les droits du fichier sans regarder ceux du répertoire, de tuer un service sans lire ses journaux, de considérer `SIGTERM` comme un échec alors qu'il s'agit d'un arrêt normal, et d'oublier que `ProtectSystem` ou `PrivateTmp` change la vue du service. Un autre piège est de modifier `/etc/systemd/system` sans `daemon-reload`, ou de déboguer un service via un shell interactif alors que systemd lance le processus dans un cgroup, avec un environnement et des limites différents.

> **À retenir** : un nom pointe vers un inode, un processus tient un descripteur, et supprimer le nom ne libère les blocs qu'à la fermeture du dernier descripteur. Les droits se lisent sur tout le chemin, pas seulement sur le fichier final. Un signal demande, un `kill -9` impose, et systemd reste la meilleure source de vérité sur le cycle de vie d'un service.

## 2. Privilèges, capabilities, namespaces et cgroups

La sécurité locale sur Linux ne se résume pas à « root ou pas root ». Les privilèges sont découpés en droits fins, les processus peuvent être confinés dans des vues privées du système, et leurs ressources peuvent être comptées et plafonnées. Ce chapitre montre comment cartographier ce qu'un processus voit, ce qu'il peut faire et ce qu'il peut consommer, puis comment réduire chacun de ces trois périmètres sans casser le service.

### 2.1 Root n'est plus un booléen : UID, capabilities, LSM et seccomp

L'UID 0 contourne de nombreuses vérifications de permissions, mais les opérations sensibles sont contrôlées par des **capabilities**, unités de privilège attachées à un processus ou à un binaire. `CAP_NET_BIND_SERVICE` autorise l'écoute sous le port 1024, `CAP_NET_RAW` ouvre les sockets brutes nécessaires à `ping` ou `tcpdump`, `CAP_SYS_PTRACE` permet d'inspecter d'autres processus, et `CAP_SYS_ADMIN` regroupe tant de pouvoirs qu'il équivaut presque à root. Un processus root possède normalement toutes les capabilities de son espace de noms ; un processus non root n'en a aucune par défaut, sauf via `setcap` sur son binaire ou héritage.

Un processus manipule plusieurs ensembles : **permitted** (ce qu'il peut activer), **effective** (ce qui est vérifié à chaque appel), **inheritable** (ce qui traverse `execve`), **bounding** (plafond jamais regagné) et **ambient** (conservé par un exécutable non privilégié). `capsh --print`, `getpcaps $$` et `/proc/<pid>/status` montrent ces ensembles. Donner `CAP_NET_BIND_SERVICE` à un serveur qui écoute sur 443 évite de le lancer en root ou de le marquer setuid. À l'inverse, un binaire setuid-root qui n'a besoin que d'une capability doit être converti.

Les **LSM** (Linux Security Modules), comme SELinux ou AppArmor, ajoutent une politique obligatoire au-dessus des permissions POSIX : un fichier en `rwx` correct peut être refusé si le profil ou le contexte l'interdit. **seccomp** filtre les appels système avant leur exécution : il peut renvoyer `EPERM`, `ENOSYS` ou tuer le processus. Un échec sans message applicatif clair vient parfois d'un filtre seccomp ou d'un LSM ; `dmesg`, les journaux d'audit et `strace` permettent de le confirmer. Vérifiez l'état des LSM (`/sys/kernel/security/lsm`, `getenforce`, `aa-status`) avant d'accuser les permissions.

[Approfondir : root n'est plus un booléen — UID, capabilities et LSM →](cours-complet.html#21-root-nest-plus-un-booleen-uid-capabilities-et-lsm)

### 2.2 sudo et délégation : donner juste ce qu'il faut

`/etc/sudoers` et `/etc/sudoers.d/*` définissent qui peut exécuter quoi, en tant que qui. Une règle `NOPASSWD: ALL` est une clé root permanente ; une règle ciblée comme l'autorisation de redémarrer un service précis est un contrat vérifiable. `visudo -c` contrôle la syntaxe, `sudo -l -U <utilisateur>` affiche les droits effectifs, et `journalctl -u sudo` ou les journaux d'audit montrent les usages. Les fichiers inclus doivent être en mode `0440`, appartenir à root et ne pas contenir de point dans leur nom.

Les pièges de correspondance sont nombreux. sudo retient la première règle qui correspond ; un joker trop large (`/usr/bin/systemctl *`) autorise aussi des sous-commandes qui écrivent des fichiers ou modifient des propriétés, ce qui peut revenir à root. Un éditeur ou un pager autorisé permet souvent de s'échapper vers un shell (`:!sh`), et `find -exec` réexécute une commande arbitraire. `Defaults env_reset` et `secure_path` limitent l'influence d'un `PATH` contrôlé par l'appelant. Pour un droit réseau ciblé, une capability sur un binaire dédié est parfois plus sûre qu'une règle sudo sur un outil polyvalent.

La délégation doit aussi couvrir les comptes de service, les clés SSH et les fichiers de configuration. `authorized_keys` avec `command=` et `from=` restreint l'usage d'une clé ; les comptes sans mot de passe mais avec des clés doivent être inventoriés ; les droits d'écriture sur un fichier lu par un service privilégié sont équivalents à un privilège. Cartographier les privilèges consiste à lister les règles sudo, les binaires setuid, les capabilities, les unités systemd privilégiées, les tâches cron et les timers, puis à demander pour chacun : est-ce nécessaire, et qui peut modifier la cible ?

[Approfondir : sudo et délégation — donner juste ce qu'il faut →](cours-complet.html#22-sudo-et-delegation-donner-juste-ce-quil-faut)

### 2.3 Namespaces : une vue privée du système

Un **namespace** isole une ressource globale : montages (`mnt`), identifiants de processus (`pid`), réseau (`net`), utilisateurs (`user`), IPC, nom d'hôte (`uts`), vue des cgroups ou horloges. Un processus dans un namespace PID voit son premier processus comme PID 1 et ne voit pas les autres ; dans un namespace réseau, il possède ses interfaces, routes, ports et règles. Les commandes `unshare` créent ces vues, `nsenter` entre dans celles d'un processus existant, et `ip netns` gère les namespaces réseau nommés. Un conteneur n'est rien d'autre qu'un ou quelques processus avec des namespaces, des cgroups, des capabilities réduites et un système de fichiers racine.

Le **namespace utilisateur** est particulièrement utile : il permet à un utilisateur non privilégié d'être root à l'intérieur de sa vue, avec une table de correspondance `/proc/<pid>/uid_map` du type `0 1000 1` (UID 0 interne mappé sur UID 1000 hôte). Les capabilities obtenues ne valent que dans ce namespace et ne permettent pas de monter n'importe quoi sur l'hôte. Un namespace réseau neuf n'a qu'une interface `lo` désactivée : sans `ip link set lo up`, même `127.0.0.1` ne répond pas. Un conteneur `--privileged`, `--pid=host` ou `--network=host` supprime une partie de ces barrières et doit être justifié.

Les namespaces isolent **ce que le processus voit**, pas ce qu'il consomme. Deux pièges fréquents : croire qu'un namespace réseau isole aussi les fichiers ou les droits, et oublier que les montages peuvent se propager entre namespaces en mode `shared`. `nsenter -t <pid> -n -m -u -i -p` est l'outil de diagnostic idéal pour entrer dans la vue d'un conteneur ou d'un service et comparer avec l'hôte. `readlink /proc/<pid>/ns/net` et les inodes associés permettent d'identifier deux processus qui partagent le même namespace réseau.

[Approfondir : namespaces — une vue privée du système →](cours-complet.html#23-namespaces-une-vue-privee-du-systeme)

### 2.4 Cgroups v2 : compter et limiter les ressources

Les **cgroups** (control groups) organisent les processus en hiérarchie et appliquent des contrôleurs : CPU, mémoire, E/S, nombre de tâches, hugetlb, périphériques. Là où le namespace décrit une vue, le cgroup décrit un budget. systemd place chaque service dans un cgroup sous `/sys/fs/cgroup/system.slice/`, ce qui rend `MemoryMax=`, `MemoryHigh=`, `CPUQuota=`, `TasksMax=` et `IOWeight=` directement observables. En cgroup v2, `memory.max` et `memory.current` sont en octets, `cpu.max` s'écrit `quota période` (`50000 100000` donne 0,5 cœur), et `memory.events` compte les dépassements et les tués par OOM.

Un cgroup ne peut pas contenir de processus internes tout en servant de parent avec contrôleurs : c'est la règle du « no internal processes ». Vérifiez `cgroup.controllers` et `cgroup.subtree_control` avant de créer des sous-cgroupes. La comptabilité est aussi précieuse que la limite : `systemd-cgls`, `systemd-cgtop`, `memory.current`, `memory.pressure` et `cpu.pressure` montrent la consommation et la contention. Une pression `some` élevée signale qu'un processus attend une ressource, même si la limite n'est pas encore atteinte ; `memory.pressure` expose `some` et `full` sur plusieurs fenêtres.

Les pièges sont de confondre isolation et limitation, de fixer `MemoryMax` trop bas et de provoquer des `OOMKill` avant l'épuisement de l'hôte, ou de croire qu'un processus qui double-forke sort du cgroup. `KillMode=`, les scopes transitoires (`systemd-run --scope`) et la surveillance de `memory.events` permettent de garder le contrôle. Pour dimensionner une limite mémoire, mesurez le RSS sous charge représentative, ajoutez le cache et les tampons, puis laissez une marge ; `MemoryHigh` déclenche la réclamation avant que `MemoryMax` ne tue brutalement.

[Approfondir : cgroups v2 — compter et limiter les ressources →](cours-complet.html#24-cgroups-v2-compter-et-limiter-les-ressources)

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

> **À retenir** : le privilège se mesure sur trois axes complémentaires : ce que le processus peut faire (UID, capabilities, LSM, seccomp), ce qu'il voit (namespaces) et ce qu'il consomme (cgroups). Un conteneur n'est pas une machine virtuelle : c'est un processus isolé, et son isolation vaut ce que valent ses réglages.

## 3. Stockage, systèmes de fichiers et I/O

Le stockage est le lieu où les performances et la durabilité se jouent en même temps. Un système peut manquer d'inodes sans manquer d'espace, un fichier supprimé peut continuer d'occuper un disque, et un `write()` réussi ne garantit pas qu'une panne de courant ne perdra pas les données. Ce chapitre suit le chemin d'une écriture du périphérique bloc jusqu'au disque et montre comment diagnostiquer espace, latence et saturation sans se tromper d'indicateur.

### 3.1 Du périphérique bloc au système de fichiers

Un disque est exposé comme un **périphérique bloc** (`/dev/sda`, `/dev/nvme0n1`, `/dev/vda`), éventuellement découpé en partitions, assemblé par LVM (`/dev/mapper/vg-lv`), chiffré ou transformé en volume RAID. Le noyau adresse des secteurs logiques, souvent 512 octets annoncés ou 4096 octets physiques ; le système de fichiers raisonne en blocs et en inodes. Un point de montage attache ce système de fichiers à l'arbre des noms, et les options de montage modifient son comportement.

Avant toute opération, établissez la topologie : `lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL`, `blkid`, `findmnt --real` et `cat /proc/partitions`. `lsblk` montre l'empilement disque, partition, LVM, montage ; `blkid` donne types et UUID. Dans `/etc/fstab`, référencez les volumes par UUID ou label, jamais par `/dev/sdX` dont l'ordre peut changer au redémarrage. Les systèmes de fichiers ont des profils différents : ext4 est stable et journalisé, XFS performant sur gros volumes mais ne se réduit pas, Btrfs et ZFS apportent snapshots et checksums, tmpfs vit en mémoire, overlayfs compose des couches pour les conteneurs.

Un disque annonce `512` ou `4096` octets par secteur, et une écriture de 100 octets déclenche souvent une lecture-modification-écriture d'un bloc complet, plus la mise à jour de l'inode et du journal. `blockdev --getss` et `dumpe2fs -h` montrent ces tailles. Formater détruit les données : vérifiez toujours le périphérique et son point de montage avant un `mkfs`, et méfiez-vous des montages cachés sous un répertoire déjà rempli.

[Approfondir : du périphérique bloc au système de fichiers →](cours-complet.html#31-du-peripherique-bloc-au-systeme-de-fichiers)

### 3.2 Espace, inodes, fichiers supprimés et fichiers creux

`df -h` compte les blocs du système de fichiers, tandis que `du` additionne la taille des fichiers visibles. Un écart important s'explique par plusieurs causes : fichiers supprimés encore ouverts (`lsof +L1`), montages cachés sous un répertoire non vide, inodes épuisés alors qu'il reste des blocs (`df -i`), blocs réservés à root (souvent 5 % sur ext4), ou fichiers creux dont la taille logique dépasse les blocs réellement alloués. Diagnostiquez toujours l'espace et les inodes ensemble : des millions de petits fichiers vides peuvent saturer `df -i` sans faire bouger `df -h`.

Un **fichier sparse** (creux) a une grande taille apparente mais peu de blocs réels : `truncate -s 10G fichier` fixe la taille logique sans écrire les blocs, alors que `fallocate -l 10G fichier` réserve réellement l'espace. Comparez `ls -l` ou `du --apparent-size` avec `du -h` : l'écart mesure les blocs non alloués. Pour un ext4 de 100 Gio formaté avec environ un inode par 16 Kio, on obtient à peu près 6,5 millions d'inodes, soit une capacité qui peut être épuisée par une prolifération de fichiers minuscules.

L'analogie du casier est utile : `df` regarde le volume total du local, `du` la taille des cartons visibles, et un carton déjà jeté mais encore tenu par quelqu'un continue d'encombrer. Un montage caché, lui, revient à poser une étagère devant une porte : les fichiers d'origine existent toujours derrière, mais ne sont plus visibles tant que le montage est en place. Utilisez `du -xhd1 /var` pour ne pas traverser d'autres systèmes de fichiers, `find /var -xdev -type f -size +500M` pour localiser les gros fichiers, et `lsof +L1` pour traquer les fichiers supprimés encore ouverts.

[Approfondir : espace, inodes, fichiers supprimés et sparse files →](cours-complet.html#32-espace-inodes-fichiers-supprimes-et-sparse-files)

### 3.3 Le chemin d'une écriture : page cache, writeback et fsync

Par défaut, `write()` ne copie pas directement sur le disque : il dépose les données dans le **page cache**, la copie mémoire des fichiers tenue par le noyau, et rend la main rapidement. Les pages modifiées deviennent **dirty** ; le **writeback** les écrit plus tard vers le stockage, selon des seuils comme `vm.dirty_background_ratio`, `vm.dirty_ratio` et `vm.dirty_expire_centisecs`. Un crash entre `write()` et le writeback peut donc perdre des données que l'application croyait écrites. Seul `fsync()` (ou `fdatasync()` selon les métadonnées nécessaires) force l'écriture sur le support et attend le résultat.

L'analogie est celle de la lettre déposée dans un bac de sortie : `write()` la met dans le bac et vous rend la main ; le facteur passera plus tard. `fsync()` correspond à attendre que le facteur ait pris la lettre et confirmé. `sync` vide les caches du noyau mais n'ordonne pas une transaction applicative et ne remplace pas `fsync` dans un journal d'écriture (WAL), où il faut synchroniser données et journal dans le bon ordre. `O_DIRECT` contourne le page cache, mais exige des tailles et des offsets alignés et ne dispense pas de raisonner la durabilité.

Les calculs aident à voir l'ordre de grandeur : sur une machine à 8 Gio de RAM, `dirty_background_ratio=10` déclenche le writeback de fond vers 800 Mio de pages sales, et `dirty_ratio=20` freine les écrivains vers 1,6 Gio. Une panne dans cette fenêtre peut perdre jusqu'à ces volumes. En diagnostic, lisez `Dirty` et `Writeback` dans `/proc/meminfo` et ne videz jamais `drop_caches` en production : cela dégrade les performances sans simuler correctement une panne.

[Approfondir : le chemin d'une écriture — page cache, writeback, sync →](cours-complet.html#33-le-chemin-dune-ecriture-page-cache-writeback-sync)

### 3.4 Monter proprement et mesurer les I/O

Une entrée `/etc/fstab` fiable utilise un UUID et des options explicites : `defaults,noatime,nofail` pour un volume de données, avec `nosuid`, `nodev` et `noexec` quand le volume ne porte ni binaires ni fichiers spéciaux. `noatime` évite de mettre à jour l'heure d'accès à chaque lecture ; `nofail` évite qu'un disque absent bloque le démarrage, mais doit être réservé aux volumes non critiques. Testez toujours avec `mount -a` et `findmnt` avant de redémarrer, et contrôlez les unités `.mount` si le volume est géré par systemd.

Les I/O se lisent avec plusieurs dimensions : débit (Mio/s), IOPS, taille des requêtes, latence moyenne (`await`), profondeur de file (`aqu-sz`) et taux d'occupation (`%util`). `iostat -xz 1` montre `r/s`, `w/s`, `rkB/s`, `wkB/s`, `await` et `aqu-sz`. Un exemple chiffré : 800 lectures et 1 200 écritures de 4 Kio par seconde donnent 2 000 IOPS et 8 Mio/s ; avec un `await` de 5 ms, la loi de Little donne `aqu-sz = débit × latence = 2000 × 0,005 = 10` requêtes en moyenne. Au même débit avec `await` de 20 ms, la file moyenne monte à 40 : la latence vient surtout de l'attente, pas du temps de service.

`vmstat`, `iotop`, `/proc/pressure/io` et `fio` complètent le tableau. Un `%util` à 100 % sur un disque virtuel ou NVMe ne signifie pas forcément saturation, car plusieurs requêtes peuvent être traitées en parallèle ; croisez-le avec `await`, `aqu-sz` et la latence applicative. Un test `fio` en `--bs=4k --rw=randread --iodepth=32` mesure les IOPS aléatoires, tandis qu'un `--bs=1M --rw=write --iodepth=16` mesure le débit séquentiel ; `--direct=1` évite le cache. Un fichier qui tient dans le page cache fausse toute mesure, et `dd` sans `conv=fdatasync` mesure surtout la vitesse d'écriture en mémoire.

[Approfondir : monter proprement et mesurer les I/O →](cours-complet.html#34-monter-proprement-et-mesurer-les-io)

### 3.5 Méthode et pièges du stockage

La séquence de diagnostic est stable : topologie (`lsblk`, `findmnt`), espace et inodes (`df -h`, `df -i`), consommation visible (`du -xhd1`), fichiers supprimés ou tenus ouverts (`lsof +L1`), puis mesures (`iostat -xz`, `vmstat`, pression E/S). Ce n'est qu'après avoir identifié la cause qu'on envisage `logrotate`, une rétention, un quota, une extension de volume ou un changement de système de fichiers. Une augmentation de taille de disque sans correction de la cause (logs non bornés, snapshots accumulés) ne fait que repousser l'incident.

Les pièges classiques : comparer `df` et `du` sans penser aux fichiers supprimés ouverts ; oublier `df -i` ; confondre taille logique et blocs alloués d'un fichier creux ; monter un volume sur un répertoire non vide et croire les données perdues ; croire qu'un `write()` réussi est durable ; ou interpréter un `%util` élevé comme une saturation certaine. Utilisez toujours les UUID dans `fstab`, gardez une sauvegarde avant toute manipulation de partition ou de système de fichiers, et vérifiez l'intégrité physique (`smartctl`, `dmesg`) quand les erreurs précèdent la lenteur.

> **À retenir** : `df` et `du` ne parlent pas du même objet, et les inodes peuvent s'épuiser avant les blocs. Un fichier supprimé encore ouvert occupe toujours l'espace. `write()` copie dans le page cache, seul `fsync()` garantit la durabilité, et `iostat` se lit avec le débit, la latence et la profondeur de file ensemble.

## 4. Le réseau Linux : interfaces, veth, bridges et routes

Le réseau Linux se lit couche par couche : une interface porte des adresses, le voisinage associe une adresse IP à une adresse MAC, la table de routage choisit le prochain saut et le forwarding transmet les paquets entre interfaces. Comprendre cet empilement permet de diagnostiquer un conteneur isolé, un pont qui ne commute pas ou une route qui semble absente sans mélanger les couches. Ce chapitre construit un laboratoire mental avec des namespaces, des paires `veth` et un bridge, puis montre comment suivre un paquet de bout en bout.

### 4.1 Interfaces, adresses, voisinage et MTU

Une **interface** est un objet du noyau (`lo`, `eth0`, `ens3`, `veth...`, `br0`, `vxlan...`) qui porte des adresses IPv4 et IPv6, des routes, des compteurs et des files. Deux indicateurs sont souvent confondus : `UP` signifie que l'interface est activée administrativement, tandis que `LOWER_UP` indique que le support ou le pair est présent. Une interface `UP` sans `LOWER_UP` ne peut pas transmettre, ce qui explique bien des pannes de `veth`. `ip -br link`, `ip -br addr`, `ip -s link` et `ip neigh` donnent respectivement l'état, les adresses, les compteurs et le cache de voisinage.

Le **voisinage** résout l'adresse IP du prochain saut en adresse MAC : **ARP** (Address Resolution Protocol) pour IPv4, **ND** (Neighbor Discovery) pour IPv6. On ne résout jamais la MAC de la destination finale si elle est derrière un routeur : on résout celle de la passerelle. Les états d'une entrée voisine racontent son histoire : `REACHABLE` est utilisée, `STALE` doit être vérifiée, `DELAY` et `PROBE` envoient des sollicitations, et `FAILED` ou `INCOMPLETE` signalent une résolution impossible, souvent à cause d'un mauvais sous-réseau, d'un VLAN ou d'un filtrage.

Une **route** est choisie par le préfixe le plus long : pour `10.10.0.5`, une route `10.10.0.0/24` l'emporte sur `10.0.0.0/8`, elle-même prioritaire sur le défaut `0.0.0.0/0`. À préfixe égal, la métrique la plus basse gagne. `ip route get 10.10.0.5` demande au noyau la décision réelle, avec l'interface, la source et la passerelle : c'est la commande à lancer avant de lire une table de routage à plat. Une route `link` indique une destination directement attachée ; sinon, une passerelle `via` doit être joignable dans le même sous-réseau, faute de quoi le noyau refuse la route avec `Nexthop has invalid gateway`.

La **MTU** (Maximum Transmission Unit) est la taille maximale d'une unité IP sur un lien : 1500 octets sur Ethernet standard, 65536 sur loopback, environ 1450 pour VXLAN, 1420 pour WireGuard. Le **MSS** (Maximum Segment Size) est la taille maximale des données TCP dans un segment, généralement MTU moins 40 octets d'en-têtes IP et TCP. Pour tester une MTU de 1500 sans fragmentation, `ping -M do -s 1472` envoie 1472 octets de charge utile, soit 1500 avec les 28 octets IP et ICMP. Une MTU incohérente entre deux extrémités peut laisser passer les petits paquets et bloquer silencieusement les gros.

[Approfondir : interfaces, adresses et voisinage →](cours-complet.html#41-interfaces-adresses-et-voisinage)

### 4.2 Namespaces réseau et paires veth

Un **namespace réseau** possède sa propre pile : interfaces, adresses, routes, voisinage, règles de filtrage, ports d'écoute et compteurs. Un processus dans ce namespace ne voit que ses interfaces, et l'hôte ne voit pas sa `lo`. C'est la primitive qui isole les conteneurs et qui permet de construire des laboratoires sans toucher au réseau réel. `ip netns add lab-a` crée un namespace nommé, conservé par un montage sous `/var/run/netns/` ; `ip netns exec lab-a <commande>` exécute une commande dedans, et `nsenter -t <pid> -n` entre dans celui d'un processus.

Un namespace neuf n'a qu'une interface `lo`, désactivée. Sans `ip link set lo up`, même `127.0.0.1` ne répond pas, ce qui surprend au premier essai. Une paire **veth** (virtual Ethernet) est un câble virtuel point à point : chaque extrémité est une interface, et une trame envoyée sur l'une arrive sur l'autre avec les mêmes règles de liaison de données (adresse de destination, MTU, VLAN). Déplacer une extrémité dans un namespace la fait disparaître de la vue de l'hôte et change son index ; c'est normal, et `ip -d link` montre le lien entre les deux extrémités.

Le montage typique consiste à créer `veth-a` et `veth-a-br`, à déplacer `veth-a` dans le namespace `lab-a`, puis à attacher `veth-a-br` à un bridge côté hôte. Les deux extrémités doivent être `UP` et avoir un carrier : une seule extrémité `DOWN` coupe le lien. Les compteurs sont indépendants à chaque bout, ce qui est un outil de localisation : un paquet émis sur `veth-a` incrémente `TX` côté `veth-a` et `RX` côté `veth-a-br`. Si `TX` monte d'un côté mais pas `RX` de l'autre, la perte est au niveau de la paire ou du pont.

L'analogie du fil électrique est fidèle : le `veth` transporte, mais ne décide ni de l'adresse ni de la route. Un serveur qui écoute sur `0.0.0.0:8080` dans un namespace n'est joignable depuis l'hôte que si une adresse et une route existent sur le lien, et si le pare-feu l'autorise. `readlink /proc/<pid>/ns/net` identifie le namespace réseau d'un processus, tandis que `nsenter -n -m -u -i -p` permet d'entrer dans la vue d'un conteneur pour comparer avec l'hôte.

[Approfondir : namespaces réseau et paires veth →](cours-complet.html#42-namespaces-reseau-et-paires-veth)

### 4.3 Bridges, forwarding, tables de routage et politique

Un **bridge** Linux est un commutateur logiciel de niveau 2 : il apprend les adresses MAC source et les associe à ses ports dans une **FDB** (Forwarding Database). Si la MAC destination est connue, la trame est envoyée sur le seul port concerné ; sinon elle est inondée vers tous les autres ports, comme une diffusion. `bridge link`, `bridge fdb show` et `ip -d link show br0` montrent les ports et les apprentissages. Un bridge peut aussi porter une adresse IP : il sert alors de passerelle aux machines ou aux namespaces attachés. Sans port actif, il ne commute rien ; sans adresse IP et sans forwarding, il ne route pas vers d'autres réseaux.

Le **forwarding** est désactivé par défaut (`net.ipv4.ip_forward=0`). Pour qu'une machine route entre deux interfaces, il faut l'activer, idéalement seulement sur la machine prévue et de façon persistante dans `/etc/sysctl.d/`. Un point crucial : activer le forwarding ne fournit pas Internet à un réseau privé ; il faut aussi une route de retour et, si les adresses sont privées, du NAT ou un routage explicite. Un bridge Linux n'active pas STP par défaut : une boucle de câbles peut créer une tempête de trames. Le forwarding se vérifie avec `sysctl net.ipv4.ip_forward` et en observant les compteurs des interfaces.

Le **rp_filter** (reverse path filtering) vérifie que le paquet arrive par l'interface par laquelle la route de retour sortirait. En mode strict (`1`), il rejette le trafic asymétrique ou multi-homed ; en mode lâche (`2`), il exige seulement qu'une route de retour existe sur une autre interface ; `0` désactive le contrôle. Sur un hôte avec deux liens dans le même sous-réseau, une réponse peut sortir par le mauvais lien : le `ping` sortant fonctionne, mais les réponses manquent. Ne désactivez pas `rp_filter` sans comprendre l'asymétrie ni documenter la raison.

Les tables et règles de routage vont plus loin que la table `main`. `ip rule` sélectionne une table selon la source, la destination, le marqueur ou l'interface d'entrée, puis `ip route show table all` affiche toutes les tables. Les priorités par défaut consultent d'abord la table `local` (priorité 0), puis `main` (32766), puis `default` (32767). Une règle `from 10.20.0.0/24 lookup 100` permet un routage par politique, utile au multi-homing, aux VPN et aux architectures à plusieurs zones. Le piège est de créer une règle sans route de retour ou de rendre une route asymétrique sans prévoir le `rp_filter`.

Un bridge qui doit servir de routeur cumule donc deux rôles : commutation L2 entre ses ports et routage L3 s'il porte une adresse et que le forwarding est actif. Le paquet traverse d'abord la décision de routage, qui choisit une livraison locale ou une transmission, puis la sortie. En cas de panne, distinguez toujours : le port est-il actif, la MAC est-elle apprise, l'adresse est-elle portée par la bonne interface, la route existe-t-elle, le forwarding est-il actif, et le retour passe-t-il par le même chemin ?

[Approfondir : bridges, forwarding et tables de routage →](cours-complet.html#43-bridges-forwarding-et-tables-de-routage)

### 4.4 Construire et diagnostiquer un réseau virtuel

Le laboratoire de référence relie deux namespaces à un bridge de l'hôte. Le plan d'adressage peut être `10.10.0.0/24` : `br0` en `10.10.0.1`, `lab-a` en `10.10.0.2`, `lab-b` en `10.10.0.3`. Pour chaque namespace, vérifiez `lo` active, l'adresse sur `veth`, l'état du lien et la route par défaut vers `10.10.0.1`. Côté hôte, créez `br0`, attachez les extrémités `veth-a-br` et `veth-b-br`, activez le forwarding si les namespaces doivent sortir du sous-réseau, et vérifiez `bridge fdb show` après un premier `ping`.

La méthode de diagnostic suit le paquet couche par couche :

1. **Lien** : `ip -br link` et `ip -s link` ; les deux extrémités du `veth` sont-elles `UP` et `LOWER_UP` ? Les `TX` d'un côté correspondent-ils aux `RX` de l'autre ?
2. **Adresse** : `ip -br addr` ; l'interface attendue porte-t-elle la bonne adresse et le bon préfixe ?
3. **Route** : `ip route get <destination>` ; l'interface, la source et la passerelle sont-elles celles attendues dans les deux sens ?
4. **Voisin** : `ip neigh` ; une entrée `INCOMPLETE` ou `FAILED` indique un problème L2 ou de sous-réseau.
5. **Pont** : `bridge fdb show` et `bridge link` ; le port est-il actif et la MAC destination apprise ?
6. **Filtrage et MTU** : `ping -M do -s <taille>` et une capture ciblée `tcpdump -i <iface> -nn icmp` pour voir où le paquet s'arrête.

Un exemple chiffré aide à raisonner : un `veth` avec une MTU 1500 dans un tunnel VXLAN de MTU 1450 laisse passer le handshake TCP et les petites requêtes, mais les segments de 1460 octets de données disparaissent si l'ICMP `fragmentation needed` est filtré. Le symptôme « la connexion s'établit mais se fige au premier gros transfert » est donc un problème de MTU, pas de routage. De même, un bridge sans adresse IP peut commuter des trames entre `lab-a` et `lab-b` sans permettre à ces derniers de joindre l'hôte ou Internet.

| Symptôme | Première vérification | Cause fréquente |
|---|---|---|
| `INCOMPLETE` dans `ip neigh` | `ip -br addr`, sous-réseau | Mauvaise adresse ou VLAN |
| `TX` monte, pas `RX` | `ip -s link` des deux bouts | `veth` opposé `DOWN` |
| Ping local OK, extérieur KO | `ip route get`, forwarding | Route absente ou `ip_forward=0` |
| Ping sortant OK, réponses KO | `rp_filter`, routes retour | Asymétrie multi-homed |
| Handshake OK, gros flux bloqué | `ping -M do -s 1472` | MTU tunnel ou PMTU |

[Approfondir : TP 3 — construire un réseau virtuel avec namespaces, veth et bridge →](cours-complet.html#44-tp-3-construire-un-reseau-virtuel-avec-namespaces-veth-et-bridge)

### 4.5 Pièges et modèle mental du réseau Linux

Le premier piège est de confondre les couches : une interface `UP` ne dit rien sur la route, une route correcte ne dit rien sur le voisin, et un voisin résolu ne dit rien sur le forwarding. Le deuxième est de croire qu'une route par défaut gagne toujours : elle ne s'applique qu'en dernier recours, après toutes les routes plus spécifiques. Le troisième est d'activer le forwarding en oubliant le NAT ou la route de retour : dans un laboratoire, un namespace peut joindre l'hôte mais pas le réseau externe. Le quatrième est de modifier une interface ou une route à chaud sans noter l'état initial, ce qui rend toute marche arrière difficile.

Pour progresser, adoptez un rituel : `ip -br link`, `ip -br addr`, `ip route get`, `ip neigh`, puis capture ciblée. À chaque étape, formulez une hypothèse et cherchez la commande qui la réfute. Un `ip route get` montre la décision pour une destination et une source données ; n'oubliez pas de tester le chemin retour depuis la destination. Un namespace ou un conteneur est un processus comme un autre : vérifiez dans quel namespace vous exécutez réellement la commande, car `ip addr` dans votre shell ne voit pas la pile d'un conteneur.

> **À retenir** : le réseau Linux se diagnostique dans l'ordre lien, adresse, route, voisin, pont, forwarding, MTU. Un `veth` est un câble qui exige deux extrémités actives, un bridge commute au niveau 2 et ne route que s'il porte une adresse avec le forwarding actif. La table de routage choisit le préfixe le plus long, et le retour doit être vérifié autant que l'aller.

## 5. TCP, sockets et diagnostic des flux

TCP est souvent accusé de tous les maux alors que le goulot se trouve dans l'application, dans le backlog d'écoute ou dans un buffer de socket. Ce chapitre replace TCP dans la chaîne complète, du `socket()` au paquet, puis montre comment lire ses états, ses files et ses compteurs pour distinguer une application lente, un serveur saturé et une perte réseau. L'objectif est de savoir formuler une hypothèse mécanique avant de toucher au moindre `sysctl`.

### 5.1 Du socket au paquet : files, buffers et chemins

Une **socket** est l'interface entre l'application et la pile réseau. Le programme crée une socket (`socket()`), l'attache à une adresse et un port (`bind()`), écoute (`listen()`) ou se connecte (`connect()`), puis écrit et lit avec `send()`/`recv()` ou leurs variantes. Pour TCP, le noyau maintient deux files par connexion : la **file d'envoi** contient les octets écrits par l'application mais pas encore acquittés, et la **file de réception** contient les octets reçus mais pas encore lus par l'application. Un `send()` réussi signifie seulement que les octets ont été copiés dans le noyau ; ils ne sont ni reçus ni acquittés pour autant.

Le chemin sortant traverse la socket, TCP (numéros de séquence, fenêtres, retransmissions), IP (route, TTL, fragmentation), le voisin ARP/ND, l'interface, la file **qdisc** et la carte réseau. Le chemin entrant fait l'inverse : carte, interruption ou polling, pile IP, TCP, file de réception, puis application. Chaque étage a ses compteurs et ses points de perte : ring buffer de la carte, `netdev_max_backlog`, files d'écoute, table de suivi de connexions, filtrage nftables, `rp_filter`. Un débit faible ou une latence anormale peut donc venir de n'importe lequel de ces étages.

`ss -lntp` liste les sockets en écoute (`-l`), sans résolution de noms (`-n`), avec le processus (`-p`). `ss -tnp` montre les connexions établies, et `ss -tin` ajoute les paramètres internes : `rtt`, `cwnd`, `snd_wnd`, `rcv_space`, `retrans`, `unacked`, `bytes_sent`, `bytes_acked`. Sur une socket en écoute, les colonnes `Recv-Q` et `Send-Q` indiquent plutôt le nombre de connexions en attente d'acceptation et la taille du backlog. Les ports éphémères proviennent de `/proc/sys/net/ipv4/ip_local_port_range`, souvent `32768–60999`, soit 28 232 ports ; l'épuisement est possible même si le serveur est disponible, car le tuple complet inclut adresse et port distants.

L'analogie du comptoir postal aide : `send()` remplit un sac dans le bureau de poste local, TCP découpe le courrier en colis numérotés et attend les accusés de réception, la route choisit le camion, et le `qdisc` est la file d'attente au quai. Un sac plein ne prouve pas que le destinataire a lu, et un accusé de réception ne prouve pas que l'application a traité le message. `ss -tin` montre l'état du bureau de poste, pas celui du destinataire final.

[Approfondir : du socket() au paquet — le chemin complet →](cours-complet.html#51-du-socket-au-paquet-le-chemin-complet)

### 5.2 Établissement, états et fermeture

TCP établit une connexion par un **three-way handshake** : le client envoie `SYN` avec un numéro de séquence initial, le serveur répond `SYN-ACK` avec le sien et acquitte celui du client, puis le client envoie `ACK`. Chaque octet de données consomme ensuite un numéro de séquence ; les acquittements permettent de détecter les pertes et de libérer les buffers d'envoi. Les états observés avec `ss` racontent l'histoire de la connexion : `LISTEN` écoute, `SYN-SENT` attend la réponse à un `SYN`, `SYN-RECV` a reçu un `SYN` et attend le dernier `ACK`, `ESTABLISHED` autorise les données, puis viennent `FIN-WAIT-1/2`, `CLOSE-WAIT`, `LAST-ACK`, `TIME-WAIT` et `CLOSED`.

Deux files d'écoute existent côté serveur : la file des connexions semi-ouvertes (`SYN-RECV`), bornée par `tcp_max_syn_backlog` et protégée par les SYN cookies, et la file d'acceptation des connexions établies en attente de `accept()`, bornée par le `backlog` passé à `listen()` et plafonnée par `net.core.somaxconn`. Un serveur lent à accepter remplit cette seconde file : `ss -lnt` montre un `Recv-Q` proche de `Send-Q`, les compteurs `ListenOverflows` et `ListenDrops` augmentent, et les clients voient des connexions retardées ou réinitialisées. Augmenter `somaxconn` ne corrige pas un `accept()` trop lent ; cela déplace seulement la limite.

`CLOSE-WAIT` qui s'accumule est presque toujours un bug applicatif : le pair a fermé, le noyau a reçu le `FIN`, mais l'application locale n'a pas appelé `close()`. `TIME-WAIT` est au contraire normal du côté qui ferme activement : il dure environ `2 × MSL`, souvent 60 secondes, pour absorber les segments retardés et laisser passer un éventuel `FIN` retransmis. Avec 28 232 ports éphémères et 60 secondes de maintien, un client qui ouvre et ferme activement une connexion vers une même destination plafonne à environ `28232 / 60 ≈ 470` connexions par seconde. La solution est de réutiliser les connexions (pool, keep-alive) ou de vérifier qui ferme réellement.

Le `backlog` et les états se lisent avec `ss -lnt`, `ss -tn state syn-recv` et les compteurs `/proc/net/netstat` : `ListenOverflows`, `ListenDrops`, `TCPBacklogDrop`, `TCPRetransFail`. Un `SYN-RECV` massif peut venir d'une surcharge, d'un backlog insuffisant, d'une attaque SYN ou d'un filtrage qui laisse passer le `SYN` mais pas le `ACK`. Un `RST` immédiat après `SYN` signifie généralement que le port est fermé ou rejeté par un pare-feu stateful ; des `SYN` répétés sans réponse orientent vers un `drop`, une route absente ou un problème de MTU.

[Approfondir : établissement, états et fermeture →](cours-complet.html#52-etablissement-etats-et-fermeture)

### 5.3 Buffers, congestion, MTU et retransmissions

TCP adapte son débit avec deux fenêtres complémentaires. La **fenêtre de réception** (`rwnd`) est annoncée par le récepteur : elle indique combien d'octets il peut encore accepter dans son buffer de socket. La **fenêtre de congestion** (`cwnd`) est calculée par l'émetteur selon l'algorithme de congestion (CUBIC par défaut sur Linux, BBR possible) et l'état du réseau. Le débit utile est borné par `min(rwnd, cwnd)` divisé par le RTT. Le **BDP** (Bandwidth-Delay Product) est la quantité d'octets en vol nécessaire pour remplir un lien : pour 1 Gb/s et 20 ms de RTT, `125 Mo/s × 0,020 s = 2,5 Mo`. Une fenêtre inférieure plafonne le débit même sans perte.

Les buffers TCP sont réglés par `net.ipv4.tcp_rmem` et `tcp_wmem` (minimum, défaut, maximum), avec `net.core.rmem_max` et `wmem_max` pour les applications qui appellent `setsockopt()`. L'autotuning aide, mais un buffer trop petit sur un lien à grand BDP ou une application qui ne lit pas assez vite reste un goulot. Un `cwnd` élevé avec un débit faible oriente vers un `rwnd` limité ou une application lente ; un `retrans` qui augmente avec un `cwnd` qui s'effondre oriente vers des pertes. `ss -ti` affiche ces champs en direct, et `nstat -az` donne les compteurs agrégés.

La **MTU** intervient quand un paquet dépasse la taille autorisée et que le bit `DF` (Don't Fragment) interdit la fragmentation. Le routeur renvoie un ICMP `Fragmentation Needed` ; l'émetteur réduit alors le MSS. Si ce message ICMP est filtré, le PMTU échoue et les gros segments disparaissent : c'est le **trou noir PMTU**, qui se manifeste par un handshake réussi et un transfert qui se fige. `ping -M do -s <taille>` et `tcp_mtu_probing=1` aident à diagnostiquer ou contourner. Pour un MTU de 1500, le MSS est typiquement 1460 ; dans un tunnel VXLAN il descend vers 1410.

TCP fournit fiabilité, ordre et contrôle de congestion ; **UDP** ne fournit ni connexion ni retransmission, laissant ces fonctions à l'application. QUIC et HTTP/3 s'appuient sur UDP pour déplacer le multiplexage et la fiabilité au-dessus, ce qui évite le blocage en tête de file de TCP. `ss -lunp` liste les écoutes UDP, et une capture sur le port 443/UDP montre du QUIC chiffré dont seuls les en-têtes de transport sont lisibles. Ne comparez pas un débit UDP et un débit TCP sans préciser ce qui est mesuré : la perte et le contrôle de congestion n'ont pas le même coût.

[Approfondir : buffers, congestion, MTU et retransmissions →](cours-complet.html#53-buffers-congestion-mtu-et-retransmissions)

### 5.4 Lire `ss`, les compteurs et la capture : méthode

La démarche de diagnostic TCP tient en quatre étapes. D'abord identifier le service et le flux : `ss -lntp` pour l'écoute, puis `ss -tnp '( dport = :8080 or sport = :8080 )'` pour les connexions concernées. Ensuite approfondir une socket avec `ss -tin`, en lisant `Recv-Q`, `Send-Q`, `rtt`, `cwnd`, `unacked`, `retrans` et `bytes_acked`. Puis vérifier les compteurs agrégés avec `nstat -az` et `/proc/net/netstat`, avant de capturer un petit échantillon avec `tcpdump -nn 'tcp port 8080'` pour voir le handshake, les retransmissions et les fenêtres.

Le tableau suivant distingue les trois causes les plus fréquentes :

| Symptôme | Indice dans `ss` | Compteur ou capture | Cause probable |
|---|---|---|---|
| Application lente à lire | `Recv-Q` plein, `rwnd` bas | Pas de perte, capture calme | L'application ne consomme pas |
| Backlog saturé | `Recv-Q ≈ Send-Q` sur `LISTEN` | `ListenOverflows` monte | `accept()` trop lent ou backlog trop petit |
| Perte ou congestion | `retrans` monte, `cwnd` chute | `dup ACK`, retransmissions | Lien, perte, MTU ou congestion |
| Client ferme mal | `CLOSE-WAIT` accumulé | `FIN` reçu, pas de `close()` | Bug applicatif |
| Ports épuisés | Échec de `connect()` | `TIME-WAIT` massif, ports éphémères | Fermeture active trop rapide |

Un exemple concret : un serveur HTTP ralentit sous charge, `ss -lnt` montre `Recv-Q` à 512 et `Send-Q` à 512, `ListenOverflows` augmente, et la capture montre des `SYN` suivis de `SYN-ACK` mais des `ACK` retardés. Le serveur accepte trop lentement ou son backlog est insuffisant ; augmenter `somaxconn` peut absorber un pic, mais la correction durable est d'accepter plus vite ou de répartir la charge. À l'inverse, si `ss -tn` montre `Recv-Q` plein sur des connexions établies et `rwnd` faible, le réseau est sain et l'application est le goulot.

La capture `tcpdump` sert à confirmer, pas à remplacer `ss`. Un `SYN` sans réponse peut être un pare-feu `drop`, une route absente ou un serveur saturé ; un `RST` peut venir d'un port fermé, d'un rejet ou d'une application qui coupe ; des `dup ACK` et des retransmissions indiquent une perte ou un réordonnancement. Les horodatages doivent être comparés avec la même base de temps, et une capture prise dans le mauvais namespace ou sur la mauvaise interface peut montrer un flux différent de celui vu par l'application.

[Approfondir : TP 4 — serveur TCP, saturation contrôlée et capture →](cours-complet.html#54-tp-4-serveur-tcp-saturation-controlee-et-capture)

### 5.5 Pièges et bonnes pratiques TCP

Le piège le plus courant est de régler les `sysctl` avant d'avoir observé : augmenter tous les buffers crée du bufferbloat, et augmenter `somaxconn` sans corriger l'application ne fait que déplacer la file. Un autre piège est de supprimer `TIME-WAIT` par des réglages agressifs : il est normal et protège la fiabilité ; le vrai problème est souvent un client qui ouvre une connexion par requête au lieu de réutiliser un pool. Confondre `Recv-Q` d'une socket en écoute et celui d'une socket établie mène à une mauvaise conclusion. Enfin, lire un `retrans` absolu sans le rapporter au nombre de segments envoyés ou sans regarder `bytes_acked` donne une vision fausse.

Pour progresser, mesurez toujours avant et après un changement unique. Notez le RTT, le nombre de flux, le débit, les retransmissions et l'occupation CPU. Si un flux unique plafonne alors que le lien est libre, calculez le BDP et vérifiez la fenêtre ; si plusieurs flux partagent un goulot, regardez le `qdisc` et la carte. Un test sur loopback ou `veth` valide la logique applicative et la pile TCP, mais pas la performance de la carte, des IRQ ou du PCIe. Gardez cette distinction présente à l'esprit avant de conclure sur une optimisation réseau.

> **À retenir** : un `send()` réussi n'est qu'une copie dans le noyau, et un `Recv-Q` plein peut venir de l'application comme du réseau. `CLOSE-WAIT` accumulé est un bug applicatif, `SYN-RECV` massif un problème de backlog ou de handshake, `TIME-WAIT` une fermeture active normale. Le débit est borné par `min(rwnd, cwnd) / RTT`, et une MTU mal découverte crée un trou noir après le handshake.

## 6. DNS, TLS et HTTP de bout en bout

Une requête web ou API traverse plusieurs couches avant le premier octet utile : résolution de nom, établissement TCP, handshake TLS, requête HTTP, traitement serveur. Confondre ces étapes fait perdre un temps considérable, car un échec DNS, TCP, TLS et HTTP ne se corrige pas au même endroit. Ce chapitre expose le rôle du DNS, les contrôles de TLS, les différences entre versions HTTP et une méthode de diagnostic ordonnée qui s'appuie sur les temps par phase.

### 6.1 La résolution de noms sur Linux

Quand une application appelle `getaddrinfo()`, la glibc consulte `nsswitch.conf` (par exemple `hosts: files dns myhostname`), puis `/etc/hosts`, puis les résolveurs de `/etc/resolv.conf`. Avec systemd-resolved, `resolv.conf` pointe souvent vers `127.0.0.53`, et `resolvectl` montre les serveurs par lien et les domaines de routage. Un conteneur ou un service peut avoir un `resolv.conf` différent de celui de votre shell : vérifiez celui du processus (`/proc/<pid>/root/etc/resolv.conf`) avant de conclure.

Le **DNS** (Domain Name System) est une base distribuée hiérarchique. Un résolveur **récursif** interroge les serveurs racine, puis le serveur du TLD, puis le serveur faisant autorité, et met la réponse en cache pendant le **TTL** (Time To Live). Le client est généralement un simple **stub** qui pose une requête récursive. Les enregistrements principaux sont `A` (IPv4), `AAAA` (IPv6), `CNAME` (alias), `MX` (courrier), `TXT` (textes de vérification ou SPF), `SRV` (service et port), `NS` (serveurs autoritaires), `SOA` (série et TTL négatif) et `CAA` (autorités de certification autorisées). Une réponse négative suit souvent le `minimum` du `SOA`.

Les options de `resolv.conf` ont un effet mesurable : `ndots:5` fait essayer les suffixes de `search` avant un nom absolu, ce qui multiplie les requêtes pour un FQDN sans point final ; `timeout` et `attempts` bornent les essais ; `rotate` répartit la charge. `getent hosts example.com` montre ce que voit la bibliothèque système, tandis que `dig example.com` interroge explicitement un serveur DNS. Les deux peuvent différer à cause d'un cache, d'un `hosts` ou d'un résolveur local. En production, un TTL long ralentit une migration, et un TTL court augmente la charge sur les autorités.

Les codes d'erreur ne sont pas interchangeables : `NXDOMAIN` signifie que le nom n'existe pas selon le serveur autoritaire ; `SERVFAIL` indique que le résolveur n'a pas pu obtenir une réponse valide (DNSSEC invalide, serveur amont injoignable, boucle) ; un **timeout** signifie qu'aucune réponse n'est arrivée à temps, à cause d'un pare-feu, d'un serveur en panne ou d'une perte. `dig +trace` suit la délégation depuis la racine et aide à comprendre une zone mal déléguée. Une réponse UDP trop grande peut porter le bit `TC` (truncated) et forcer un nouvel essai en TCP ; EDNS0 annonce une taille de buffer, souvent autour de 1232 octets pour éviter la fragmentation.

[Approfondir : la résolution de noms sur Linux →](cours-complet.html#61-la-resolution-de-noms-sur-linux)

### 6.2 TLS : identité, chiffrement et vérification

**TLS** (Transport Layer Security) fournit confidentialité, intégrité et authentification du serveur. Le handshake négocie la version, les suites cryptographiques et les clés de session ; TLS 1.3 réduit le handshake à un aller-retour, avec une option 0-RTT réservée aux requêtes idempotentes car elle est exposée au rejeu. Les clés de session dérivent d'un échange Diffie-Hellman éphémère, ce qui apporte la confidentialité persistante, et le chiffrement utilise des modes AEAD comme AES-GCM ou ChaCha20-Poly1305.

Le serveur présente un **certificat** qui contient sa clé publique, son nom et les usages autorisés, signé par une autorité de certification (CA). Le client vérifie quatre choses : la chaîne de certification remonte à une racine de confiance présente dans son magasin (`/etc/ssl/certs`), le nom demandé figure dans le **SAN** (Subject Alternative Name), les dates de validité encadrent l'instant présent, et l'usage étendu autorise l'authentification serveur. Le **SNI** (Server Name Indication) permet au client d'indiquer le nom souhaité avant le certificat, ce qui autorise plusieurs sites sur une même adresse IP ; l'**ALPN** négocie le protocole applicatif (`h2`, `http/1.1`).

L'analogie est celle d'une carte d'identité vérifiée à l'entrée : la signature de l'émetteur, la photo (le nom) et la date de validité comptent autant que le chiffrement de la conversation. Un certificat peut être cryptographiquement valide mais refusé parce qu'un intermédiaire manque dans la chaîne envoyée par le serveur, parce que le SAN ne couvre pas `api.example.com` alors que le CN mentionne `www`, ou parce que l'horloge du client est décalée. `openssl s_client -connect example.com:443 -servername example.com -showcerts` montre la chaîne, la version, la suite et le code `Verify return code: 0 (ok)`.

Le **mTLS** (mutual TLS) ajoute un certificat client : le serveur vérifie aussi l'identité du client, ce qui est courant entre services ou pour des accès sensibles. Il exige une gestion rigoureuse de la distribution, de la rotation et de la révocation. Les listes de révocation (CRL) et le protocole OCSP sont souvent en échec ouvert ; des certificats courts avec renouvellement automatisé réduisent le risque. Ne désactivez jamais la vérification TLS en production (`curl -k`) pour « faire passer » une requête : cela masque une attaque de l'homme du milieu et empêche de détecter une expiration.

[Approfondir : TLS — identité, chiffrement et vérification →](cours-complet.html#62-tls-identite-chiffrement-et-verification)

### 6.3 HTTP en pratique : versions, proxy et timeouts

HTTP est un protocole requête-réponse avec méthodes (`GET`, `POST`, etc.), en-têtes, codes de statut et corps. HTTP/1.1 réutilise une connexion **keep-alive** mais traite une requête à la fois ; HTTP/2 multiplexe plusieurs flux sur une connexion TCP, compresse les en-têtes avec HPACK et applique un contrôle de flux par flux, mais peut souffrir du blocage en tête de file lorsque TCP perd un segment ; HTTP/3 déplace le multiplexage sur QUIC/UDP avec des flux indépendants et des handshakes plus courts. `curl --http2` et le champ `%{http_version}` de `curl -w` montrent la version réellement négociée.

Un **proxy** ou un équilibreur de charge ajoute un saut, des timeouts et parfois du buffering. Un proxy HTTPS établit un tunnel `CONNECT hôte:443` : il voit la cible et le SNI, mais TLS reste de bout en bout. Les variables `http_proxy`, `https_proxy`, `no_proxy` et `ALL_PROXY` changent le chemin ; un proxy mal configuré produit des erreurs de connexion ou un `407 Proxy Authentication Required`. Les codes HTTP orientent le diagnostic : `401`/`403` concernent l'authentification ou l'autorisation, `404` la ressource, `429` une limite de débit, `502`/`503`/`504` un problème de proxy ou d'amont, et un timeout peut venir du réseau, du DNS, d'un pare-feu ou d'une application bloquée.

`curl -w` décompose le temps par phase : `time_namelookup` (DNS), `time_connect` (TCP), `time_appconnect` (TLS), `time_pretransfer` et `time_starttransfer` (premier octet). C'est l'outil le plus direct pour localiser la lenteur. Si `time_connect` domine, cherchez un routage, un SYN perdu ou un pare-feu ; si `time_appconnect` domine, inspectez TLS, la chaîne et les certificats ; si `time_starttransfer` domine, l'application ou une dépendance en amont est lente. Un exemple chiffré : avec un RTT de 20 ms, un handshake TCP coûte un RTT, TLS 1.3 un autre RTT, soit 40 ms avant la requête ; une API qui répond en 150 ms côté serveur perçoit donc environ 190 ms de latence totale si la connexion n'est pas réutilisée.

Les timeouts doivent être bornés explicitement : `--connect-timeout` limite l'établissement, `--max-time` la requête complète. Un client sans timeout peut attendre indéfiniment sur un flux bloqué. `--resolve example.com:443:203.0.113.10` force une adresse IP sans modifier le DNS, ce qui permet d'isoler un cache ou une répartition. `-L` suit les redirections, `-D -` affiche les en-têtes, et `-o /dev/null` ne conserve pas le corps. Pour un diagnostic, activez `-v` ou `--trace-time` et comparez plusieurs résolutions ou plusieurs backends.

[Approfondir : HTTP en pratique — versions, proxy et timeouts →](cours-complet.html#63-http-en-pratique-versions-proxy-et-timeouts)

### 6.4 Diagnostiquer DNS, TLS et HTTP dans l'ordre

La règle est de suivre les couches dans l'ordre : nom, TCP, TLS, HTTP. On vérifie d'abord ce que voit l'application avec `getent hosts <nom>` ou `resolvectl query <nom>`, puis on interroge un serveur précis avec `dig @<serveur> <nom>`. On teste ensuite le port avec `nc -vz <ip> <port>` ou `curl` avec un court `--connect-timeout`, puis TLS avec `openssl s_client`, et seulement ensuite la requête HTTP complète. Sauter une étape fait accuser TLS alors que le port est filtré, ou accuser le DNS alors que le certificat est expiré.

Un scénario chiffré : `curl -w '%{time_namelookup} %{time_connect} %{time_appconnect} %{time_starttransfer} %{time_total}'` retourne `0.002 1.020 1.080 1.090 1.100`. Le DNS est rapide, le TCP prend environ une seconde : le SYN est probablement perdu ou filtré, ou le serveur met du temps à répondre. Si le résultat est plutôt `0.002 0.040 1.060 1.070 1.080`, le TCP est sain et le TLS est lent, ce qui oriente vers une chaîne de certificats, une révocation lente ou un algorithme coûteux. Si `time_starttransfer` domine, le réseau et TLS sont hors de cause et il faut regarder l'application, la base ou le proxy.

Les erreurs typiques se classent par couche. DNS : `NXDOMAIN`, `SERVFAIL`, timeout, cache périmé, `ndots` et suffixes de recherche. TCP : `Connection refused` (port fermé ou `RST`), `No route to host`, timeout (pare-feu `drop`, routage, MTU). TLS : chaîne incomplète, nom absent du SAN, certificat expiré, horloge décalée, `SNI` incorrect, échec mTLS. HTTP : code d'erreur, redirection en boucle, proxy mal configuré, en-tête trop grand, réponse tronquée. Pour chaque couche, préférez une commande qui prouve l'étape suivante : `nc` prouve le port, `openssl s_client` prouve le handshake, `curl` prouve la réponse applicative.

| Étape | Commande de preuve | Échec observé |
|---|---|---|
| Résolution | `getent hosts`, `dig`, `resolvectl query` | `NXDOMAIN`, `SERVFAIL`, timeout |
| Port TCP | `nc -vz`, `ss -tn` | Refus, timeout, route |
| TLS | `openssl s_client -showcerts` | Chaîne, SAN, date, mTLS |
| Requête HTTP | `curl -sS -D - -o /dev/null` | Code, redirection, proxy |
| Temps par phase | `curl -w`, `--trace-time` | Phase dominante |

[Approfondir : atelier — diagnostiquer DNS, TLS et HTTP dans l'ordre →](cours-complet.html#64-atelier-diagnostiquer-dns-tls-et-http-dans-lordre)

### 6.5 Pièges et bonnes pratiques applicatives

Le piège principal est de désactiver la vérification TLS ou de forcer un en-tête `Host` pour masquer une erreur de nom. Un autre est de conclure « DNS cassé » parce que `curl` échoue, sans distinguer les phases ; `dig` peut répondre parfaitement alors que le port est filtré. Les caches sont une source fréquente de confusion : un changement d'enregistrement reste invisible jusqu'à l'expiration du TTL, et un cache négatif peut prolonger une panne après correction. Les proxys ajoutent des variables d'environnement invisibles dans les scripts ; vérifiez le proxy effectif avant de déboguer une connexion directe.

La performance se travaille aussi par couches : réutiliser les connexions et les sessions TLS réduit les RTT, un pool bien dimensionné évite les handshakes inutiles, et un cache DNS local bien configuré réduit les temps de résolution. Attention aux timeouts désynchronisés entre client, proxy et serveur : si le proxy ferme une connexion inactive au bout de 60 secondes alors que le client la garde plus longtemps, la réutilisation échoue en `RST` et les requêtes non idempotentes ne doivent pas être rejouées à l'aveugle.

Enfin, distinguez ce que TLS protège de ce qu'il ne protège pas : il chiffre le transport et authentifie le serveur, mais ne remplace ni l'autorisation applicative, ni la validation des entrées, ni la rotation des secrets. Un certificat valide ne prouve pas que l'application est saine. De même, HTTP/2 et HTTP/3 améliorent le multiplexage mais ne suppriment pas les limites du serveur ni la latence applicative.

> **À retenir** : diagnostiquez toujours DNS, TCP, TLS puis HTTP, avec une commande qui prouve chaque étape. `NXDOMAIN`, `SERVFAIL` et timeout sont trois échecs différents. TLS vérifie chaîne, SAN, dates et usages ; ne désactivez jamais la vérification en production. `curl -w` localise la phase lente mieux que n'importe quelle supposition.

## 7. Pare-feu, conntrack et nftables

Un pare-feu Linux moderne combine trois idées : des points d'accrochage dans le trajet des paquets, un suivi d'état des connexions et un langage déclaratif pour exprimer les décisions. Netfilter fournit le cadre, conntrack mémorise les flux et nftables permet d'écrire des règles lisibles, atomiques et efficaces. Ce chapitre montre comment lire un ruleset réel, comprendre pourquoi une règle ne s'applique pas au bon moment, et diagnostiquer un flux bloqué sans vider toutes les règles.

### 7.1 Netfilter et nftables : hooks, tables, chaînes et verdicts

**Netfilter** est le cadre du noyau qui place des points d'accrochage, les **hooks**, sur le chemin d'un paquet. Cinq hooks structurent tout : `prerouting` après réception et avant la décision de routage, `input` pour un paquet destiné à la machine locale, `forward` pour un paquet routé vers une autre machine, `output` pour un paquet produit localement et `postrouting` après routage avant émission. Un paquet entrant traverse donc `prerouting`, puis `input` ou `forward`, puis éventuellement `postrouting` ; un paquet local traverse `output` puis `postrouting`.

**nftables** remplace les anciens outils `iptables`, `ip6tables`, `arptables` et `ebtables` par une syntaxe unique. Une **table** regroupe des chaînes dans une famille (`ip`, `ip6`, `inet` pour les deux, `bridge`, `netdev`). Une **chaîne** possède un hook et une priorité, ou est appelée par une autre chaîne. Les règles sont évaluées dans l'ordre et se terminent par un **verdict** : `accept`, `drop`, `reject`, `jump`, `return` ou `goto`. Un point essentiel est souvent mal compris : un `accept` termine la chaîne courante mais n'arrête pas le parcours des autres chaînes du même hook ; seule une politique `drop` ou un `drop` explicite rejette définitivement.

Les priorités numériques ordonnent les chaînes d'un même hook : `raw` (-300), `conntrack` (-200), `mangle` (-150), `dstnat` (-100), `filter` (0), `security` (50), `srcnat` (100). C'est pourquoi une règle de filtrage placée avant le DNAT voit l'adresse de destination d'origine, tandis qu'une règle placée après voit l'adresse traduite. `nft list ruleset` montre les règles réellement chargées, `nft list tables` la liste des tables, et `nft -a list chain inet filter input` affiche les handles utiles pour modifier une règle précise.

L'**atomicité** est un atout majeur : `nft -f fichier.nft` charge tout le fichier comme une transaction unique. Si une ligne échoue, l'ancien ruleset reste actif, ce qui évite un état intermédiaire dangereux. En revanche, un `flush ruleset` placé dans le fichier peut tout effacer si la suite est incomplète. En production, préférez une table dédiée que vous remplacez entièrement, ou une transaction qui construit la nouvelle table avant de supprimer l'ancienne. Les **sets** (ensembles d'adresses ou de ports) sont indexés efficacement et se mettent à jour sans réécrire tout le ruleset ; les **maps** associent une clé à une valeur ou à un verdict, utiles pour les listes noires ou les décisions par source. Les compteurs et les journaux avec `limit rate` évitent de saturer les logs, et `meta nftrace set 1` avec `nft monitor trace` permet de suivre un paquet dans les règles.

[Approfondir : Netfilter et nftables — le modèle →](cours-complet.html#71-netfilter-et-nftables-le-modele)

### 7.2 Conntrack : états, timeouts et dimensionnement

**conntrack** est la table du noyau qui suit les connexions : elle associe les paquets à un flux et mémorise les tuples original et traduit, l'état et des compteurs. Les états exposés par `ct state` sont `new` (premier paquet d'un flux), `established` (flux vu dans les deux sens), `related` (flux associé, comme une erreur ICMP ou une connexion de données FTP), `invalid` (paquet incohérent ou hors fenêtre) et `untracked` (paquet explicitement non suivi). Une règle qui autorise `established,related` laisse revenir les réponses d'un flux sortant sans ouvrir de port entrant, mais elle ne remplace pas une règle `new` explicite pour les flux initiés de l'extérieur.

Les timeouts par défaut sont généreux et parfois surprenants : `nf_conntrack_tcp_timeout_established` vaut souvent 432 000 secondes, soit cinq jours, tandis que `close` est à 10 secondes, `syn_sent` à 120 secondes, UDP à 30 secondes (120 pour un flux bidirectionnel) et ICMP à 30 secondes. Un serveur qui reçoit beaucoup de connexions courtes ou de scans conserve donc des entrées longtemps après la fin applicative. La table a une capacité `nf_conntrack_max`, souvent 262 144 sur une machine récente, et chaque entrée coûte quelques centaines d'octets : un million d'entrées représente plusieurs centaines de mégaoctets.

Quand la table est pleine, le noyau **drop** les nouveaux paquets avant même d'évaluer les règles nftables et journalise `table full, dropping packet`. Les compteurs `conntrack -S` (`insert_failed`, `early_drop`, `drop`) qui augmentent sont une alerte plus fiable que le débit. L'asymétrie est l'autre piège : si la réponse ne repasse pas par la machine qui a vu la connexion, conntrack ne peut pas appliquer la traduction inverse et le retour peut être rejeté. En multi-homing, utilisez des marques, des règles de routage cohérentes ou évitez le NAT asymétrique. Pour les flux sans état qui n'ont pas besoin de suivi (DNS récursif interne, load balancer transparent), `notrack` ou la famille `raw` réduisent le coût ; pour tout flux NAT, conntrack reste indispensable.

L'analogie du standard téléphonique est utile : conntrack tient un registre des conversations en cours, avec les numéros d'origine et de sortie. Si un appel arrive par une autre ligne que celle enregistrée au retour, le standard ne reconnaît pas la conversation. `conntrack -L` affiche les entrées, `conntrack -S` les statistiques, et `conntrack -D` supprime des entrées — une opération qui casse les flux concernés et doit rester ciblée et planifiée.

[Approfondir : conntrack et états →](cours-complet.html#72-conntrack-et-etats)

### 7.3 NAT source, destination et port forwarding

Le **NAT** (Network Address Translation) réécrit des adresses, et parfois des ports, en s'appuyant sur conntrack. Le **SNAT** modifie l'adresse source à la sortie, dans `postrouting` ou `output` ; **masquerade** choisit dynamiquement l'adresse de l'interface de sortie, ce qui convient quand l'adresse publique change. Le **DNAT** modifie la destination à l'entrée, dans `prerouting`, et permet de publier un service interne ou de faire du port forwarding. Le suivi de connexion applique automatiquement la traduction inverse dans l'autre sens, si bien que le retour retrouve le client d'origine.

Un exemple courant : un réseau interne en `10.10.0.0/24` sort par `eth0` avec `masquerade`, et un service SSH interne en `10.10.0.10:22` est publié sur le port `2222` de l'hôte. La chaîne `postrouting` traduit la source des paquets sortants, tandis qu'une chaîne `prerouting` traduit la destination `eth0:2222` vers `10.10.0.10:22`. Le DNAT seul ne suffit pas : il faut que la machine route vers la destination réelle, que la chaîne `forward` autorise le flux, et que le retour soit routé correctement. Si le serveur interne renvoie directement au client sans passer par le routeur NAT, conntrack ne voit jamais la réponse et la connexion reste bloquée.

Le **hairpin NAT** concerne un client interne qui accède au service via l'adresse publique : le retour doit aussi passer par le routeur NAT, ce qui demande souvent une règle supplémentaire de SNAT pour forcer le chemin. Les règles de NAT s'appliquent une seule fois par flux, à la création de l'entrée conntrack ; modifier le ruleset ne change donc pas la traduction des flux existants, et `conntrack -D` casse les sessions actives. `masquerade` alloue un port source dans la plage des ports éphémères et peut changer de port en cas de collision de tuple ; `snat to <ip>` fige l'adresse pour satisfaire une allowlist distante, mais échoue si l'adresse ou l'interface change.

En IPv6, le NAT est généralement évité au profit de préfixes routés ; NPTv6 existe pour traduire un préfixe, mais il ne résout pas le problème de routage. En IPv4, gardez les règles NAT dans des chaînes distinctes du filtrage pour la lisibilité et l'audit. Le diagnostic d'un NAT bloqué suit toujours le même ordre : la règle s'applique-t-elle dans le bon hook et avec la bonne priorité ? Le paquet arrive-t-il avec les bonnes adresses source et destination ? Le forwarding est-il actif ? La route de retour existe-t-elle ? conntrack a-t-il bien vu le flux dans les deux sens ?

[Approfondir : NAT source, destination et port forwarding →](cours-complet.html#73-nat-source-destination-et-port-forwarding)

### 7.4 Écrire un ruleset sûr et diagnostiquer un flux bloqué

Un ruleset de base commence par une politique par défaut restrictive et des autorisations explicites. La boucle locale est acceptée, le trafic `established,related` est accepté, l'état `invalid` est rejeté, puis viennent les services nécessaires avec des sources précises et un ensemble d'administration. Un exemple court, à adapter et à tester en laboratoire :

```nft
table inet mon_filtre {
  set admin_nets { type ipv4_addr; flags interval; elements = { 10.0.0.0/8, 192.168.10.0/24 } }
  chain input {
    type filter hook input priority filter; policy drop;
    iifname "lo" accept
    ct state established,related accept
    ct state invalid drop
    ip saddr @admin_nets tcp dport 22 accept
    meta l4proto icmp accept
  }
}
```

Ce ruleset illustre plusieurs bonnes pratiques : une table dédiée, un ensemble pour les sources d'administration, une politique `drop`, et des règles lisibles. Il reste incomplet pour un serveur réel : il faut autoriser les services applicatifs, limiter les ICMP nécessaires (fragmentation, découverte de chemin) et journaliser avec parcimonie. Un `log` sans limite ou un `reject` sur un flux sensible complique le diagnostic ; préférez `drop` sur les flux externes non sollicités et un `reject` sur les flux internes où l'on veut un retour immédiat.

L'application à chaud doit être réversible. Avant de charger un nouveau ruleset, vérifiez-le avec `nft -c -f fichier.nft` si la version le permet, gardez une session de secours ouverte, et n'utilisez jamais `flush ruleset` sur une machine distante sans plan de retour. En cas de doute, créez une table temporaire, testez le flux depuis une autre machine, puis basculez. Les tables créées par Docker, Kubernetes, Cilium, libvirt ou fail2ban doivent être identifiées avant toute modification : un nettoyage global casse l'orchestration.

Pour diagnostiquer un flux bloqué, suivez le paquet : `ss -lntp` confirme l'écoute, `ip route get` confirme la route, `nft list ruleset` montre les règles, `ct state` dans une règle de trace montre l'état, `nft monitor trace` suit la décision, `tcpdump` montre ce qui arrive réellement, et `conntrack -L` montre le flux suivi. Un `SYN` qui arrive mais aucune réponse locale oriente vers un `drop` dans `input` ou un service absent ; un `SYN` qui n'arrive pas oriente vers le routage, le pare-feu amont ou le NAT. Un `RST` immédiat peut venir d'un `reject` ou d'un port fermé.

| Symptôme | Vérification | Cause probable |
|---|---|---|
| `SYN` sans réponse | `tcpdump`, `nft list ruleset` | `drop`, route, NAT |
| `RST` immédiat | `ss`, règle `reject` | Port fermé ou rejet explicite |
| Flux sortant sans retour | `conntrack -L`, `rp_filter` | Asymétrie ou NAT incomplet |
| Connexions qui échouent en masse | `conntrack -S`, `dmesg` | Table conntrack pleine |
| Nouveau service inaccessible | `nft list ruleset`, politique | Règle `new` manquante |

[Approfondir : TP 5 — filtrer et NATer un réseau de namespaces →](cours-complet.html#74-tp-5-filtrer-et-nater-un-reseau-de-namespaces)

### 7.5 Pièges et méthode du pare-feu

Le premier piège est de croire qu'un `accept` dans une chaîne annule un `drop` dans une autre chaîne du même hook : ce n'est pas le cas, seule la politique ou un verdict final décide. Le deuxième est d'oublier `ct state established,related` pour le retour, puis d'ouvrir trop de ports pour compenser. Le troisième est de confondre `masquerade`, `snat` et `dnat` : la première suit l'adresse de l'interface, la deuxième fige une adresse, et la troisième change la destination. Le quatrième est de modifier les règles sans tenir compte des flux déjà établis et des entrées conntrack. Enfin, un `flush ruleset` en production peut couper l'accès d'administration et effacer des compteurs utiles au diagnostic.

Une méthode fiable consiste à partir d'un besoin écrit noir sur blanc : quelles sources, quelles destinations, quels ports, dans quel sens ? On traduit ce besoin en règles dans les bonnes chaînes, on teste avec un flux réel depuis une source autorisée et une source refusée, on vérifie les compteurs et on journalise seulement les rejets utiles. Les règles doivent être versionnées, relues et testées avant application. Un pare-feu n'est pas un objectif en soi : c'est une politique explicite qui doit rester compréhensible par la personne qui répondra à l'incident.

> **À retenir** : Netfilter place des hooks, nftables exprime des tables, chaînes et verdicts, et conntrack suit les flux pour le retour et le NAT. Un `accept` n'arrête pas les autres chaînes, un DNAT exige le forwarding et une route de retour, et une table conntrack pleine bloque avant les règles. Ne videz jamais le ruleset en production : ajoutez, testez et remplacez atomiquement.

## 8. Capture, traçage et analyse réseau

Une capture de paquets est une preuve chronologique, pas une explication. Elle devient utile quand on sait où observer, quel filtre poser, quelle taille conserver et quelles couches lire. Ce chapitre montre comment capturer proprement avec `tcpdump`, comment interpréter un flux TCP, ICMP, DNS ou TLS, et comment croiser la capture avec les sockets, les routes et les journaux pour réduire une panne à une preuve vérifiable.

### 8.1 Capturer proprement avec `tcpdump`

`tcpdump` utilise `libpcap` et un filtre **BPF** (Berkeley Packet Filter) compilé dans le noyau : le filtre s'exécute avant la copie des paquets vers l'espace utilisateur, ce qui réduit fortement le volume. Les options essentielles sont `-i <interface>` pour choisir l'interface, `-nn` pour ne pas résoudre noms et ports, `-c <n>` pour s'arrêter après un nombre de paquets, `-s <octets>` pour tronquer la capture (96 octets suffisent souvent pour les en-têtes), `-w fichier.pcap` pour écrire en binaire et `-r` pour relire. `-B` dimensionne le tampon de capture, et `-Z <utilisateur>` abandonne les privilèges après l'ouverture.

Les filtres BPF se composent avec `and`, `or`, `not` et des parenthèses : `host 10.10.0.10`, `net 10.10.0.0/24`, `port 443`, `portrange 8000-8100`, `tcp`, `udp`, `icmp`, `arp`. Un filtre trop large sur un serveur chargé remplit le disque et ajoute de la latence ; bornez toujours par `-c`, par une durée (`timeout 30`) ou par une rotation (`-C` et `-W`). Le filtre est écrit entre guillemets simples pour que le shell ne l'interprète pas. Au-delà d'un simple `tcp port`, des expressions comme `tcp[tcpflags] & (tcp-syn|tcp-ack) == tcp-syn` ciblent les `SYN` purs, et `icmp[icmptype] == icmp-unreach` les messages d'erreur.

Le **point d'observation** compte autant que le filtre. Une trame vue sur `eth0` côté hôte n'est pas forcément la même que celle vue dans le namespace d'un conteneur, sur un bridge ou à l'intérieur d'un tunnel. La **promiscuité** permet de recevoir les trames qui ne sont pas destinées à la carte sur un segment partagé, mais dans un réseau commuté le switch n'envoie que les diffusions et les trames destinées à votre MAC, sauf miroir de port. Une capture sur un bridge ou un tunnel montre une encapsulation différente de l'original.

Les privilèges nécessaires sont `CAP_NET_RAW`, parfois `CAP_NET_ADMIN`. Plutôt que de donner `sudo` complet, on peut accorder ces capabilities au binaire ou utiliser un groupe dédié avec `dumpcap`. Une capture peut contenir des cookies de session, des identifiants en clair ou des données personnelles : stockez-la dans un répertoire en `0700`, chiffrez-la si elle quitte la machine et définissez une durée de rétention. Si `libpcap` indique des paquets perdus (`pcap_stats`), ce n'est pas la preuve que le réseau les a perdus : c'est peut-être l'analyse qui n'a pas suivi le débit.

[Approfondir : capturer proprement avec tcpdump →](cours-complet.html#81-capturer-proprement-avec-tcpdump)

### 8.2 Lire une capture : TCP, ICMP, DNS et TLS

Dans un flux TCP sain, on lit `SYN`, `SYN-ACK`, `ACK`, puis des segments de données acquittés, et enfin `FIN`/`FIN-ACK`/`ACK` ou `RST`. Les numéros de séquence numérotent les **octets**, pas les paquets : après un `SYN` de séquence initiale `x`, le premier octet de données porte `x+1`, et un segment de 1 448 octets est acquitté par `ACK = x+1+1448`. `SYN` et `FIN` consomment aussi un numéro de séquence. Wireshark affiche souvent des numéros relatifs, mais la relation `ACK = SEG.SEQ + SEG.LEN` reste la clé pour repérer un octet manquant.

Les signatures sont parlantes. Un port fermé répond souvent par un `RST` immédiat après le `SYN`. Un port filtré par un `drop` laisse des `SYN` répétés sans réponse, ce qui produit un timeout côté client. Une **retransmission** réémet le même numéro de séquence avec les mêmes données, souvent après un timeout ou trois `dup ACK` ; les `dup ACK` répètent le même acquittement et déclenchent une retransmission rapide, avec parfois des blocs SACK qui indiquent les plages reçues. Un segment hors séquence porte un numéro plus élevé et est tamponné avant réassemblage : ce n'est pas forcément une perte définitive.

Une fenêtre annoncée à zéro (`win=0`, **zero window**) signifie que l'application réceptrice ne lit plus ; l'émetteur attend et sonde la fenêtre. C'est un symptôme applicatif, pas réseau. Un `RST` peut venir d'un port fermé, d'un `reject` ou d'une application qui coupe. Des `SYN` répétés sans réponse signalent un `drop`, une route absente ou une MTU impossible. Un message ICMP `Fragmentation Needed` indique qu'un routeur a rejeté un paquet trop grand avec `DF` : c'est la piste PMTU. Un ICMP `Destination Unreachable` peut venir d'un routeur ou d'un hôte, et son code précise la cause.

Pour DNS et TLS, la capture montre les requêtes et réponses sans nécessairement le contenu chiffré. DNS apparaît en UDP ou TCP sur le port 53 : on peut lire le nom demandé, le type, le code de réponse (`NXDOMAIN`, `SERVFAIL`, `NOERROR`) et le TTL. Pour TLS, on voit le `ClientHello` avec le **SNI** et l'**ALPN**, puis le `ServerHello` et le certificat si le handshake n'est pas chiffré dans la version considérée ; le reste du trafic est chiffré. `tshark` lit les fichiers pcap avec des filtres d'affichage (`-Y`) différents des filtres de capture (`-f`) : `tcp.analysis.retransmission`, `tcp.flags.syn == 1 and tcp.flags.ack == 0`, `dns.flags.rcode`, `tls.handshake.extensions_server_name`. Le déchiffrement TLS n'est possible qu'avec les clés de session (`SSLKEYLOGFILE`), à manipuler avec un contrôle d'accès strict.

[Approfondir : lire une capture — TCP, ICMP, DNS, TLS →](cours-complet.html#82-lire-une-capture-tcp-icmp-dns-tls)

### 8.3 Outils complémentaires : chemins, sockets, syscalls et noyau

La capture ne dit pas tout : elle montre ce qui passe sur une interface, pas ce que voit l'application ni ce que décide le noyau. `ss -tinp` relie le flux à son processus et à ses files ; `ip route get`, `ip neigh` et `bridge fdb` expliquent le chemin ; `conntrack -L` montre l'état suivi ; `nft list ruleset` montre le filtrage. `mtr` combine `traceroute` et `ping` par saut, et `tracepath` tente de découvrir la PMTU. Attention : un routeur peut déprioriser les réponses ICMP, donc une perte affichée sur un saut intermédiaire n'est pas forcément une perte réelle du trafic applicatif ; la preuve se trouve sur la destination et dans les retransmissions.

`strace -f -e trace=network -p <pid>` montre les appels système réseau d'un processus et leurs codes d'erreur : `ECONNREFUSED` correspond à un `RST` (port fermé ou rejet), `ETIMEDOUT` à des `SYN` sans réponse (drop, route, MTU), `EAGAIN` sur une socket non bloquante à une file vide. `strace` ne voit ni les paquets perdus après émission ni le routage, et le `ptrace` a un coût en performance ; corrélez-le avec `ss`, `tcpdump` et `ip route get`. `socat -v TCP-LISTEN:9001,reuseaddr,fork TCP:127.0.0.1:9000` permet de relayer un flux et d'observer ce qui passe, utile pour isoler un problème applicatif.

`perf` et `bpftrace` observent le noyau sans copier tous les paquets. Par exemple, `bpftrace -e 'kprobe:tcp_retransmit_skb { @[comm] = count(); }'` compte les retransmissions par processus, et des kprobes sur `tcp_connect` ou `napi_poll` éclairent le chemin. Ces outils exigent des privilèges, un noyau avec BTF pour bpftrace, et une instrumentation bornée : une sonde trop large coûte du CPU et peut créer la panne qu'on cherche. Les horloges doivent être synchronisées (NTP/chrony) pour comparer deux machines ou deux captures ; à défaut, utilisez une trace monotone locale et documentez le décalage.

L'analogie du diagnostic médical aide : la capture est une radio, `ss` est l'examen des organes internes, `strace` est une biopsie des appels, et les compteurs sont les analyses de sang. Aucun examen unique ne suffit ; c'est le croisement de plusieurs observations dans la même fenêtre temporelle qui produit une preuve solide.

[Approfondir : outils complémentaires — chemins, sockets, syscalls, noyau →](cours-complet.html#83-outils-complementaires-chemins-sockets-syscalls-noyau)

### 8.4 Réduire une panne réseau à une preuve

La méthode d'atelier consiste à partir d'un symptôme, formuler une hypothèse et choisir l'observation qui la réfute. Exemple : un service HTTP sur le port 8080 est inaccessible depuis un namespace. Première hypothèse, le service n'écoute pas : `ss -lntp` dans le bon namespace montre ou non l'écoute. Deuxième hypothèse, la route manque : `ip route get` depuis le client et depuis le serveur vérifie l'aller et le retour. Troisième hypothèse, un pare-feu bloque : une capture sur l'interface du client montre un `SYN` émis, et une capture côté serveur montre s'il arrive. Si le `SYN` arrive mais rien ne repart, le `drop` est local ; s'il n'arrive pas, le filtrage ou le routage est en amont.

Un scénario classique oppose trois causes au même symptôme « connexion refusée ou bloquée ». Port fermé : `SYN` puis `RST` immédiat dans la capture, `ss` ne montre aucune écoute. Port filtré : `SYN` répétés sans réponse, timeout côté client. Application lente : le handshake aboutit, les données partent, puis la fenêtre tombe à zéro et `Recv-Q` est plein côté serveur. Un quatrième cas est le trou noir PMTU : handshake et petites requêtes réussissent, les gros transferts se figent, et une capture montre des segments de taille maximale sans acquittement tandis que l'ICMP `fragmentation needed` est absent.

Pour transformer une observation en preuve, horodatez, notez l'interface, le namespace et le filtre, conservez le pcap et les sorties de commandes dans un même dossier, et rédigez une chronologie courte : heure, événement, source d'observation, conclusion intermédiaire. Une capture sans métadonnées ni contexte est difficile à exploiter ; une capture avec filtre trop étroit peut avoir caché la cause, par exemple si l'on a filtré sur un port alors que le problème était DNS. Vérifiez aussi que la capture n'a pas elle-même perdu des paquets et que les horloges des deux extrémités sont comparables.

| Observation | Interprétation | Action de vérification |
|---|---|---|
| `SYN` puis `RST` | Port fermé ou rejet | `ss -lntp`, règle `reject` |
| `SYN` répétés, pas de réponse | `drop` ou route | `nft`, `ip route get` |
| Handshake OK, `win=0` | Application lente | `ss -tn`, logs applicatifs |
| Gros paquets bloqués, petits OK | PMTU | `ping -M do`, `tracepath` |
| Retransmissions et `dup ACK` | Perte ou congestion | `ss -ti`, compteurs NIC |

[Approfondir : atelier — réduire une panne réseau à une preuve →](cours-complet.html#84-atelier-reduire-une-panne-reseau-a-une-preuve)

### 8.5 Pièges, confidentialité et bonnes pratiques

Le piège le plus fréquent est de capturer trop large, trop longtemps, sans rotation, puis de conclure à partir d'une capture incomplète. Un filtre trop étroit est l'erreur symétrique : il masque la cause. Lire la charge utile sans regarder les flags mène à des conclusions fausses ; comparer deux captures prises sur des interfaces ou des horloges différentes fabrique de fausses latences. Enfin, croire qu'une capture prise sur l'hôte voit le trafic d'un conteneur est une erreur de point d'observation : le namespace, le bridge et le tunnel changent ce qui est visible.

La confidentialité est une exigence technique et légale : une capture peut contenir des données personnelles, des secrets ou des identifiants. Limitez la durée, tronquez avec `-s`, stockez dans un répertoire `0700`, chiffrez au repos, contrôlez l'accès et effacez selon une politique définie à l'avance. Ne laissez pas un `tcpdump` oublié tourner en production. Pour toute analyse, privilégiez des captures courtes et ciblées, complétées par des compteurs et des journaux.

> **À retenir** : choisissez le bon point d'observation, filtrez avec BPF, bornez la durée et la taille. Lisez d'abord les couches et les flags : `RST` = refus, silence = `drop`, `win=0` = application lente, retransmissions = perte ou congestion. Croisez toujours la capture avec `ss`, les routes, conntrack et les journaux ; une capture seule n'est pas une preuve complète.

## 9. Performance réseau, files et buffers

Optimiser le réseau ne consiste pas à recopier une liste de `sysctl`. Le débit et la latence dépendent d'une chaîne où chaque étage a une capacité et une file : application, socket, TCP, IP, qdisc, pilote, anneau de la carte, IRQ, PCIe et réseau. Ce chapitre apprend à lire les compteurs en deltas, à comprendre le rôle des offloads et des files, à calculer un BDP ou un bufferbloat, et à mesurer proprement avant/après.

### 9.1 Où passe le temps d'un paquet

Le chemin entrant simplifié est : carte réseau, DMA dans le **ring buffer**, interruption ou polling NAPI, softirq `NET_RX`, pile IP/TCP, file de la socket, réveil de l'application. Le chemin sortant est : application, socket, TCP/IP, qdisc, pilote, carte, DMA. Chaque étape peut être le goulot : anneau trop petit qui perd des paquets, un seul cœur qui traite toutes les interruptions, qdisc qui déborde, fenêtre TCP trop petite, table conntrack pleine, application qui ne lit pas assez vite.

Les compteurs se lisent en **deltas** sur une fenêtre, jamais en valeur absolue. `ethtool -S eth0` expose les compteurs du pilote (`rx_dropped`, `rx_fifo_errors`, `rx_missed_errors`, `tx_dropped`, noms variables selon le matériel), `ip -s link` donne la vue noyau, `tc -s qdisc` montre les paquets envoyés, perdus et le backlog, `/proc/interrupts` indique sur quel CPU arrivent les interruptions, et `/proc/softirqs` montre l'activité `NET_RX`. `nstat -az` agrège les compteurs TCP/IP et permet de repérer `TcpExtListenOverflows` ou `TcpRetransSegs`.

Un calcul de débit de paquets illustre le coût CPU. Une trame Ethernet minimale de 64 octets occupe 84 octets sur le fil avec le préambule, l'entête et l'intervalle inter-trames : à 1 Gb/s, cela fait `1e9 / (84 × 8) ≈ 1,49` million de trames par seconde ; à 10 Gb/s, environ 14,9 millions. À 3 GHz, cela laisse environ 2 microsecondes de CPU par paquet à 1 Gb/s et 0,2 microseconde à 10 Gb/s. Un seul cœur ne peut donc pas traiter toute la pile complète à 10 Gb/s, d'où l'importance de RSS, des offloads, des files multiples et d'une affinité correcte.

L'analogie de l'autoroute aide : le débit en octets est le nombre de voitures, mais le coût CPU dépend du nombre de véhicules, pas de leur chargement. Un flux de petites requêtes DNS ou HTTP sature beaucoup plus tôt en paquets qu'un transfert massif en gros segments. `iperf3` en gros segments peut atteindre 10 Gb/s avec peu de paquets, tandis qu'une charge de millions de petites requêtes sature les softirqs et les files bien avant.

[Approfondir : où passe le temps d'un paquet →](cours-complet.html#91-ou-passe-le-temps-dun-paquet)

### 9.2 Offloads, ring buffers, IRQ et multi-queue

Les **offloads** déléguent au matériel des opérations coûteuses : calcul de checksum (`rx`/`tx`), segmentation (`TSO`/`GSO` à l'envoi, `GRO` à la réception), agrégation (`LRO`, souvent à éviter car elle peut casser le forwarding), et répartition des flux (`RSS`). `ethtool -k eth0` montre l'état après négociation, `ethtool -K` le modifie. Désactiver un offload pour « voir les paquets » peut saturer le CPU et créer la panne que l'on cherche ; en virtualisation, certains offloads sont émulés ou limités par l'hyperviseur.

Les **ring buffers** absorbent les rafales entre la carte et le noyau. Leur taille se règle avec `ethtool -g` et `ethtool -G`. Un calcul simple : un anneau de 256 descripteurs avec des trames de 1 500 octets représente environ 384 Ko, soit à peu près 307 microsecondes de trafic à 10 Gb/s ou 3,1 millisecondes à 1 Gb/s. Passer à 4 096 descripteurs porte le tampon à environ 6,1 Mo, soit 4,9 millisecondes à 10 Gb/s, mais chaque descripteur pointe un buffer mémoire : à 4 096 entrées, on peut approcher 8 Mio par anneau RX, à multiplier par le nombre de files. Un anneau trop petit perd en rafale ; un anneau trop grand masque un CPU lent, ajoute de la latence et retarde la détection du goulot.

Les **interruptions** peuvent être réparties par `irqbalance` ou manuellement via `/proc/irq/<n>/smp_affinity_list`. Les cartes multi-queues créent plusieurs couples file/IRQ (`ethtool -l`, `ethtool -L combined N`). Sur un serveur NUMA, placez les IRQ et les files près du socket de la carte (`/sys/class/net/eth0/device/numa_node`). La **coalescence** (`ethtool -c`) regroupe les paquets pour réduire les interruptions au prix de la latence : un gain CPU peut coûter des dizaines de microsecondes sur le premier paquet. `RPS` (Receive Packet Steering) répartit la réception au niveau logiciel si la carte n'a qu'une file, `RFS` oriente vers le CPU de l'application qui lit la socket, et `XPS` choisit la file d'émission. Ces réglages sont puissants mais fragiles : mesurez `%soft` et `%irq` avec `mpstat -P ALL`, vérifiez `ethtool -S` et comparez débit et latence.

Un piège classique est de vouloir « équilibrer » les IRQ sans mesurer : déplacer une file sur un autre cœur peut éloigner la mémoire NUMA et dégrader la latence. Un autre est de modifier le nombre de files pendant un pic de trafic. Procédez par étapes, une variable à la fois, et conservez les valeurs initiales pour revenir en arrière.

[Approfondir : offloads, ring buffers, IRQ et multi-queue →](cours-complet.html#92-offloads-ring-buffers-irq-et-multi-queue)

### 9.3 Files d'attente, TCP et buffers

Le **qdisc** est la file de sortie du noyau. Le défaut courant est `fq_codel`, qui combine équité et faible latence ; `fq` est souvent utilisé avec BBR ; `cake` gère bien le shaping ; `pfifo_fast` est simple mais moins protecteur. Un qdisc ne crée pas de bande passante, mais un buffer trop profond crée du **bufferbloat** : la latence explose sous charge. Exemple chiffré : un qdisc qui retient 1 000 paquets de 1 500 octets stocke 1,5 Mo ; sur un lien limité à 10 Mb/s (1,25 Mo/s), cela ajoute jusqu'à 1,2 seconde de latence au dernier paquet. `tc -s qdisc show dev eth0` montre les paquets envoyés, perdus, le backlog et les dépassements.

Les buffers TCP sont réglés par `net.ipv4.tcp_rmem` et `tcp_wmem` (minimum, défaut, maximum) et par `net.core.rmem_max`/`wmem_max` pour les applications qui appellent `setsockopt()`. La relation `débit ≤ fenêtre / RTT` permet de calculer le besoin : à 1 Gb/s et 20 ms de RTT, le BDP est de 2,5 Mo ; à 10 Gb/s et 10 ms, 12,5 Mo ; à 10 Gb/s et 100 ms, 125 Mo. Un buffer par défaut de quelques mégaoctets plafonne donc un flux unique sur un lien à grand BDP. Attention au coût mémoire : 1 000 flux qui poussent chacun leur buffer à 6 Mo consomment 6 Go de mémoire noyau, arbitrés par `net.ipv4.tcp_mem` ; augmenter les maxima n'est pas gratuit.

Le choix de l'algorithme de congestion compte : CUBIC réagit aux pertes en adaptant `cwnd` au temps écoulé, BBR estime le débit et le RTT minimal du goulot pour éviter de remplir les files. BBR peut aider sur les liens à forte perte ou grand BDP, mais il peut être plus agressif ; changez-le après mesure, avec une charge représentative. `sysctl net.ipv4.tcp_congestion_control` et `tcp_available_congestion_control` montrent l'état et les options. Côté tunnel, la MTU utile baisse : VXLAN consomme environ 50 octets, WireGuard environ 60 en IPv4 et 80 en IPv6, IPsec 50 à 73 selon le mode, ce qui amène la MTU interne vers 1450, 1420 ou 1400 et le MSS vers 1410 ou moins. Un MSS incohérent ou un ICMP `fragmentation needed` filtré produit le trou noir PMTU.

conntrack et netfilter ont aussi un coût par paquet et par flux : des millions de connexions courtes peuvent saturer les softirqs ou la table conntrack. Réduire le NAT, utiliser `notrack` pour les flux sans état et dimensionner `nf_conntrack_max` font partie des optimisations possibles, mais la première question reste : le goulot est-il le CPU, la file, la fenêtre ou l'application ?

[Approfondir : files d'attente, TCP et buffers →](cours-complet.html#93-files-dattente-tcp-et-buffers)

### 9.4 DNS, TLS et couche applicative

Une grande partie de la latence perçue vient du DNS, des handshakes TLS et des connexions répétées. Chaque nouvelle connexion coûte au moins un aller-retour TCP, plus un aller-retour TLS 1.3 (deux ou plus en TLS 1.2), avant le premier octet applicatif. Avec un RTT de 20 ms, une API qui répond en 150 ms perçoit environ 190 ms si la connexion n'est pas réutilisée ; à 100 requêtes par seconde, cela impose de maintenir un pool de connexions et de limiter les handshakes. La loi de Little s'applique : `concurrence = débit × latence`.

Le coût CPU des handshakes n'est pas négligeable. Une signature RSA-2048 coûte de l'ordre de la milliseconde de CPU par handshake, contre un ordre de grandeur moins pour ECDSA P-256 ; AES-GCM avec AES-NI atteint plusieurs gigaoctets par seconde par cœur, mais sans accélération matérielle on retombe à quelques centaines de mégaoctets par seconde. À 5 000 connexions par seconde, les handshakes peuvent consommer plusieurs cœurs avant même de traiter une requête. La reprise de session, les certificats ECDSA courts et un keep-alive bien réglé changent davantage le coût qu'un réglage fin de buffer TCP.

`curl -w` décompose les phases et `ss -ti` donne `rtt`, `cwnd`, `bytes_acked` et parfois `delivery_rate`. Un `time_namelookup` élevé oriente vers le cache DNS, `ndots`, les suffixes de recherche ou un résolveur lent ; un `time_appconnect` élevé oriente vers TLS (version, reprise, chaîne, algorithme). Si IPv6 est mal routé, Happy Eyeballs attend souvent environ 250 ms avant de basculer en IPv4 : testez `curl -4` et `curl -6` séparément. Les proxys et équilibreurs ajoutent des sauts, des timeouts et du buffering ; vérifiez que les tickets de session TLS sont partagés ou que la reprise n'est pas cassée par une rotation trop fréquente, sinon le taux de reprise tombe à zéro et la facture CPU monte.

[Approfondir : DNS, TLS et couche applicative →](cours-complet.html#94-dns-tls-et-couche-applicative)

### 9.5 Mesurer un profil de performance reproductible

La méthode compte plus que les réglages. Établissez une **baseline** documentée : version du noyau, pilote et firmware, modèle de carte, nombre de CPU, gouverneur de fréquence, affinité des IRQ, qdisc, buffers, MTU, nombre de flux et charge. Mesurez ensuite débit, latence médiane et p99, pertes, CPU (`%soft`, `%irq`, `%user`, `%sys`), retransmissions et erreurs. Changez **une seule variable**, mesurez le delta, puis décidez de conserver ou de revenir en arrière. Les moyennes sur un seul essai sont trompeuses : la queue de latence et la variance racontent souvent plus que la moyenne.

Les tests de charge doivent être représentatifs : `iperf3` pour le débit TCP, `wrk` ou un générateur HTTP pour les requêtes, `fio` pour le stockage, `netem` pour simuler latence, gigue et perte. Attention aux limites : un test sur `lo` ou `veth` mesure la pile TCP et l'application, pas la carte, les IRQ matérielles ni le PCIe. Un test loopback peut donner 40 Gb/s sans rien dire de la performance réseau réelle. Avec `netem`, précisez le sens et la distribution : appliquer 50 ms de latence des deux côtés donne 100 ms de RTT. `tc qdisc replace` doit être testé avec un plan de retour et des compteurs avant/après.

Les optimisations typiques se classent par goulot : CPU saturé sur un cœur pour les softirqs → RSS, files multiples, affinité, coalescence mesurée ; pertes dans l'anneau → ring buffer et vitesse de recouvrement ; débit plafonné sur un flux → BDP, buffers, algorithme de congestion ; latence sous charge → qdisc, bufferbloat, shaping ; handshakes coûteux → keep-alive, reprise TLS, HTTP/2 ou HTTP/3 ; table conntrack pleine → dimensionnement ou réduction du NAT. Aucune de ces actions n'est bonne dans l'absolu : chacune déplace un coût.

> **À retenir** : lisez les compteurs en deltas et reliez chaque symptôme à un étage du chemin. Un buffer plus grand augmente le débit mais peut créer du bufferbloat et de la latence. Le BDP fixe la fenêtre nécessaire, les offloads et les IRQ déterminent le coût CPU, et le keep-alive TLS réduit souvent la latence plus sûrement qu'un réglage de socket. Mesurez une variable à la fois, sur une charge représentative.

## 10. Audit, observabilité et réponse à incident

Auditer, observer et répondre à un incident sont trois activités complémentaires : l'audit trace les événements de sécurité, l'observabilité mesure l'état du système, et la réponse à incident organise la détection, le confinement, la préservation des preuves et le retour à la normale. Ce chapitre montre quoi collecter et dans quel ordre, comment configurer `auditd` sans noyer le système, comment construire des alertes actionnables et comment conduire une réponse qui reste exploitable après l'événement.

### 10.1 Que collecter, dans quel ordre et avec quelle horloge

En réponse à incident, l'**ordre de volatilité** guide la collecte : ce qui disparaît le plus vite se collecte en premier. Les registres CPU et la mémoire passent avant les processus, les sockets et les tables de connexions, puis viennent les fichiers temporaires, les journaux, le disque et enfin les sauvegardes. Un redémarrage, un `kill -9` ou un `nft flush ruleset` prématuré détruit des preuves et peut rouvrir une porte. La règle pratique est : **isoler d'abord, capturer ensuite ce qui risque de disparaître, analyser enfin**. Le confinement lui-même doit rester réversible et tracé.

Les sources Linux utiles sont nombreuses. `journalctl` couvre les services, le noyau (`-k`) et les journaux systemd, avec des filtres par unité, priorité, période ou PID. `/var/log/` contient les journaux applicatifs, l'authentification, `audit/audit.log` et les rotations. `auditd` trace les appels système, les écritures de fichiers, les exécutions et les changements d'identité. `/proc/<pid>/` expose `cmdline`, `exe`, `cwd`, `environ`, `fd`, `maps`, `status` et `cgroup`. `ss`, `ip`, `nft`, `lsof` donnent l'état réseau et les fichiers ouverts. systemd fournit les unités, timers, cgroups et résultats de services, et les métriques (Prometheus, `sar`, `iostat`) montrent la dérive dans le temps.

Une chronologie fiable repose sur des horloges synchronisées. Notez le fuseau, l'heure exacte et la source de temps au début de la collecte (`date --iso-8601=seconds`, `timedatectl`, `chronyc tracking`), puis travaillez en UTC dans le rapport. `journalctl -o short-precise` ajoute les microsecondes ; `-o json` expose `__REALTIME_TIMESTAMP` (heure murale) et `_MONOTONIC_TIMESTAMP` (depuis le démarrage), avec `_BOOT_ID`, `_PID`, `_UID` et `_SYSTEMD_UNIT` pour recoller les entrées. À l'intérieur d'un même démarrage, l'horloge monotone ordonne les événements même si NTP ajuste l'heure murale ; entre machines, seule une synchronisation NTP ou chrony permet de comparer. Si l'heure a sauté pendant l'incident, documentez l'ampleur du saut avant de conclure qu'un événement en a précédé un autre.

Le journal systemd peut être **volatile** (en RAM dans `/run/log/journal`) et disparaître au redémarrage. Pour un serveur, activez la persistance (`Storage=persistent`) et bornez `SystemMaxUse` et `MaxRetentionSec`. Un journal local n'est pas infalsifiable : un attaquant root peut le modifier ou l'effacer. Pour un audit sérieux, exportez en continu vers un collecteur distant protégé en écriture. Vérifiez aussi les angles morts : `logrotate` qui fait tourner un fichier pendant la collecte, limitation de débit de journald qui supprime des messages, `auditd` arrêté ou disque plein, horloge non synchronisée. Un fichier `~/.bash_history` est une preuve faible : le shell n'est pas toujours bash et l'attaquant peut l'effacer.

[Approfondir : que collecter et dans quel ordre →](cours-complet.html#101-que-collecter-et-dans-quel-ordre)

### 10.2 `auditd` et durcissement vérifiable

**auditd** applique des règles noyau qui tracent des événements comme `execve`, les accès à des fichiers sensibles, les changements d'attributs ou les authentifications. Les règles sont chargées par `augenrules` depuis `/etc/audit/rules.d/*.rules` ou appliquées à chaud avec `auditctl`. Une règle `-w /etc/shadow -p wa -k identity` surveille les écritures et changements d'attribut sur un fichier avec une clé utilisable dans les recherches. Une règle d'exécution peut cibler les processus root : `-a always,exit -F arch=b64 -S execve -F euid=0 -k root_exec`. `ausearch -k identity`, `aureport --auth --summary` et `aureport --failed` restituent les événements.

Le volume est le premier ennemi. Une règle `execve` non filtrée sur chaque processus génère énormément d'événements : à 500 événements par seconde de 500 octets, on obtient 250 Ko/s, soit environ 21,6 Go par jour. Filtrez par `euid`, `auid`, chemin ou clé, et testez le volume avant de généraliser. Sur un système mixte, ajoutez `arch=b32` pour ne pas manquer les binaires 32 bits, et pensez à `execveat`. Les règles doivent être écrites dans `/etc/audit/rules.d/` puis chargées avec `augenrules --load` pour survivre au redémarrage ; un `auditctl -w` tapé à la main disparaît au reboot. La ligne `-e 2` rend les règles immuables jusqu'au prochain redémarrage, ce qui empêche un attaquant de les effacer à chaud.

Le journal d'audit a ses propres limites. `auditctl -s` affiche `enabled`, `backlog_limit`, `backlog` et `lost` : un compteur `lost` non nul signifie que le buffer noyau a débordé et que des événements manquent. Dans `auditd.conf`, bornez `max_log_file`, `num_logs`, `max_log_file_action` et choisissez `space_left_action` et `disk_full_action` : arrêter l'audit, passer en mode dégradé ou arrêter la machine sont des arbitrages entre disponibilité et preuve. Exportez vers un collecteur distant plutôt que de compter sur le disque local, qu'un root compromis peut altérer.

Le durcissement vérifiable complète l'audit. Recensez les binaires setuid (`find / -xdev -perm -4000 -type f`), les capabilities (`getcap -r /`), les règles sudo (`visudo -c`, `sudo -l -U`), les clés `authorized_keys`, les tâches cron, les timers systemd, les unités chargées et les comptes sans mot de passe. Chaque élément doit avoir une justification et un propriétaire. Une baseline enregistrée permet ensuite de détecter les écarts : un nouveau binaire setuid, une nouvelle clé SSH ou une règle sudo ajoutée sont des signaux forts. Auditer sans comparer à une référence se limite à du journalisme d'événements.

[Approfondir : auditd et durcissement vérifiable →](cours-complet.html#102-auditd-et-durcissement-verifiable)

### 10.3 Observabilité, SLI, SLO et alertes actionnables

Une bonne alerte est **actionnable** : elle indique un service, un symptôme utilisateur et une action possible. « CPU à 90 % » n'est pas une alerte utile ; « taux d'erreur HTTP 5xx supérieur à 1 % pendant 5 minutes » ou « certificat expirant dans moins de 7 jours » le sont. Définissez des **SLI** (Service Level Indicators), des **SLO** (Service Level Objectives) et un **budget d'erreur**. Un SLO de 99,9 % de disponibilité sur 30 jours laisse `30 × 24 × 60 × 0,001 = 43,2` minutes d'indisponibilité, soit 0,1 % des requêtes en erreur.

Le budget d'erreur se consomme à des rythmes différents. Une panne totale de 5 minutes consomme 11,6 % du budget mensuel ; une dégradation à 1 % d'erreurs pendant 24 heures consomme `0,01 × 24 × 60 / 43,2 ≈ 33 %` du budget. Les alertes de **burn rate** détectent les deux régimes : un seuil élevé sur une fenêtre courte (par exemple un burn rate supérieur à 14,4 sur 1 heure, soit 2 % du budget en une heure) attrape les pannes aiguës ; un seuil plus bas sur une fenêtre longue (6 sur 6 heures, soit 5 % du budget) attrape les dégradations lentes. Vérifiez les calculs avec les fenêtres réelles de votre outil, qui peut lisser les compteurs.

Les métriques système ne suffisent pas : corrélez-les avec les journaux et les traces. Une latence p95 qui monte peut venir d'une base, d'un proxy, d'un handshake TLS ou d'un disque ; les journaux applicatifs et les identifiants de requête permettent de relier la cause. Chaque alerte doit avoir un propriétaire, un runbook et un test. Une alerte qui ne déclenche jamais d'action est du bruit qui épuise l'astreinte ; supprimez-la ou transformez-la en tableau de bord. Après un incident, ajoutez la détection qui aurait réduit le temps de détection, mais retirez aussi ce qui a produit des faux positifs.

L'analogie des voyants d'une voiture est utile : un voyant rouge lié à une action précise aide à s'arrêter et à réparer ; une console couverte d'indicateurs sans priorité finit ignorée. Pour un service critique, préférez quelques signaux liés au parcours utilisateur (disponibilité, latence, erreurs, saturation des ressources critiques, expiration des certificats) plutôt qu'une centaine de métriques techniques sans contexte.

[Approfondir : observabilité et réponse à incident →](cours-complet.html#103-observabilite-et-reponse-a-incident)

### 10.4 Conduire une réponse à incident

Le cycle de réponse comporte six étapes. **Détecter et qualifier** : impact, périmètre, début, gravité, services et actifs touchés. **Contenir** : isoler la machine, le compte ou le conteneur sans détruire les preuves. **Collecter et analyser** : établir une chronologie, examiner processus, sockets, fichiers modifiés, comptes, règles et journaux. **Éradiquer** : corriger la cause, révoquer les accès, reconstruire si nécessaire. **Rétablir** : redéployer depuis une source saine, vérifier et surveiller de près. **Apprendre** : postmortem sans blâme, actions datées et responsables, mise à jour des runbooks et des détections.

Le confinement doit être réversible et tracé. Sur le réseau, une table `nft` dédiée qui autorise l'IP de gestion et la télémétrie puis bloque le reste est préférable à un `ip link set down` qui coupe aussi l'accès distant et la collecte. Attention : bloquer les nouvelles connexions ne coupe pas une session déjà établie (`ct state established`) ; un `conntrack -D` ciblé peut être nécessaire pour forcer la coupure d'un flux précis. Ne faites pas `nft flush ruleset`, qui ouvrirait des ports et effacerait des compteurs. Sur un processus, `kill -STOP` le gèle en conservant sa mémoire et ses sockets, alors que `kill -9` détruit l'espace d'adressage et ferme les connexions. `systemctl stop` ou un redémarrage de conteneur peut effacer des fichiers temporaires ou une couche éphémère ; préférez un snapshot ou une pause selon le runtime.

La préservation des preuves précède l'éradication. Collectez `ss -tinp`, `lsof -nP`, `/proc/<pid>/exe` (si le binaire est marqué `(deleted)`), les fichiers ouverts via `/proc/<pid>/fd`, `gcore` si le dump mémoire est autorisé, et les journaux dans un répertoire en `0700` créé avec `umask 077`. Calculez une empreinte `sha256sum` de chaque élément et consignez la **chaîne de conservation** : qui a collecté quoi, quand, sur quelle machine, avec quelle commande. Un hash calculé sur la machine compromise ne prouve que l'intégrité de la copie ; refaites le calcul sur une machine de confiance. Comparez `ps` et `/proc` pour repérer les écarts, vérifiez les ports en écoute, les unités et timers systemd, les crontabs, les clés SSH, les binaires setuid et les capabilities.

La collecte de preuves réseau suit le même ordre : sockets et conntrack d'abord, puis journaux et fichiers, puis image disque ou sauvegarde. Pour un compte compromis, verrouillez l'accès (`passwd -l`, `usermod -L`), tuez les sessions, retirez les clés `authorized_keys`, révoquez les jetons et sessions côté fournisseur d'identité, et vérifiez les groupes et règles sudo. Pour un service web, corrélez les journaux d'accès, les erreurs applicatives, les requêtes anormales et les accès aux fichiers ; pour un poste, examinez les processus, les connexions sortantes et les persistances. Le rapport doit distinguer les faits observés, les hypothèses et les actions, avec une chronologie en UTC, les commandes exécutées et les décisions de confinement et leurs effets.

Le **postmortem** sans blâme transforme l'incident en amélioration. Il identifie les causes systémiques (détection tardive, runbook incomplet, droit trop large, sauvegarde non testée) et produit des actions avec un responsable et une échéance. Une reconstruction depuis une image saine est souvent plus sûre qu'un nettoyage en profondeur après une compromission root, mais elle coûte des données et du temps ; ce choix doit être explicite. Dans tous les cas, mettez à jour les règles de détection et les runbooks, pas seulement le bug initial.

### 10.5 Exercice de synthèse et pièges de l'incident

L'atelier de synthèse simule une compromission ou une panne complexe : détecter, qualifier, contenir, préserver les preuves, analyser, éradiquer et rédiger un rapport. Une démarche efficace consiste à ouvrir un journal de bord dès le début, à noter chaque commande et son résultat, et à séparer les observations des interprétations. Avant toute action destructive, demandez : cette action peut-elle attendre la collecte ? Est-elle réversible ? Qui doit être informé ? Sur un système en production, la rapidité ne doit pas se payer par la perte de la chronologie.

Les pièges sont nombreux : redémarrer avant de collecter, se fier à un journal local volatile, oublier le fuseau et la source de temps, activer une règle d'audit trop large qui sature le journal, confondre confinement et suppression de preuves, ou nettoyer un système avant d'avoir compris la porte d'entrée. Un autre piège est de publier des secrets ou des données personnelles dans le rapport ; minimisez et expurgez. Enfin, ne considérez pas un incident clos tant que la cause n'est pas corrigée, les accès révoqués, les systèmes restaurés vérifiés et les détections mises à jour.

| Étape | Question clé | Livrable |
|---|---|---|
| Détecter | Que voit l'utilisateur, depuis quand ? | Fiche d'incident, gravité |
| Contenir | Comment limiter la propagation sans détruire ? | Décision et heure |
| Préserver | Qu'est-ce qui disparaît si on redémarre ? | Copie, hash, manifeste |
| Analyser | Quelle chronologie et quelle cause initiale ? | Faits, hypothèses, preuves |
| Éradiquer | Quelle porte d'entrée et quelle persistance ? | Mesure corrective |
| Rétablir | Le service est-il sain et surveillé ? | Vérification post-retour |
| Apprendre | Quelle action évite la récidive ? | Postmortem, actions datées |

[Approfondir : TP 6 — audit Linux/réseau et incident simulé →](cours-complet.html#104-tp-6-audit-linuxreseau-et-incident-simule)

> **À retenir** : collectez d'abord ce qui disparaît au redémarrage, avec une horloge synchronisée et une chaîne de conservation. `auditd` doit être ciblé et exporté hors de la machine ; les SLO et alertes doivent être liés à un symptôme et à une action. Confinement, éradication et rétablissement sont des étapes distinctes : ne nettoyez jamais avant d'avoir préservé la preuve.

## Parcours de révision

Pour consolider ce parcours en 2 à 4 heures, alternez lecture active et exercices courts. Chaque séance doit produire une trace écrite : une commande observée, une sortie interprétée, une hypothèse réfutée.

| Séance | Durée indicative | Objectif | Vérification |
|---|---|---|---|
| 1. Système et privilèges | 45 à 60 min | Relier inodes, descripteurs, permissions, signaux, systemd, capabilities et namespaces | Expliquer un disque plein sans gros fichier visible, puis réduire les droits d'un service |
| 2. Stockage et réseau local | 45 à 60 min | Suivre une écriture et un paquet, monter un volume, construire deux namespaces avec `veth` et un bridge | Prouver la durabilité d'un fichier et le chemin aller-retour d'un ping |
| 3. TCP, DNS, TLS, HTTP | 45 à 60 min | Lire `ss`, distinguer les états TCP, diagnostiquer une URL par phases | Produire un `curl -w` commenté et expliquer chaque temps |
| 4. Pare-feu, capture, performance, incident | 60 min | Écrire un ruleset minimal, capturer un flux, lire des compteurs, dérouler un cycle d'incident | Présenter une preuve horodatée et une action corrective |

Questions de contrôle à se poser sans relire : pourquoi `rm` ne libère-t-il pas toujours l'espace ? Pourquoi un `accept` n'arrête-t-il pas une autre chaîne nftables ? Pourquoi `TIME-WAIT` est-il normal ? Que prouve exactement `curl -w` ? Quel est l'ordre de volatilité des preuves ? Si une réponse reste floue, revenez au chapitre correspondant et réécrivez l'explication en trois phrases, avec une commande de vérification.

Pour réviser plus vite, utilisez les liens « Approfondir » de chaque chapitre vers le cours complet, refaites les quiz des modules et rejouez les travaux pratiques dans une machine virtuelle jetable. Ne mémorisez pas des listes de `sysctl` : mémorisez les mécanismes, les états et les commandes qui produisent une preuve.

## Si vous ne retenez que dix choses

1. Un fichier est un inode désigné par un nom ; un processus le tient par un descripteur. Supprimer le nom ne libère l'espace qu'à la fermeture du dernier descripteur, et les inodes peuvent manquer avant les blocs.
2. Les permissions se lisent sur tout le chemin : un répertoire sans `x` bloque un fichier pourtant lisible, et `setuid`, capabilities, LSM et seccomp sont des couches distinctes.
3. Root n'est pas un booléen : les capabilities découpent les pouvoirs, les namespaces limitent ce qu'un processus voit, les cgroups limitent ce qu'il consomme.
4. `SIGTERM` demande un arrêt propre, `SIGKILL` tue sans nettoyage ; un processus en `D` ignore les signaux jusqu'à la fin de son E/S. Lisez les journaux avant de redémarrer.
5. `write()` dépose dans le page cache ; seul `fsync()` garantit la durabilité. `df`, `du` et `lsof +L1` répondent à trois questions différentes.
6. Le réseau se diagnostique dans l'ordre lien, adresse, route, voisin, pont, forwarding et MTU. Un `veth` exige deux extrémités actives ; une route par défaut ne gagne jamais contre un préfixe plus long.
7. TCP se lit par états, files et compteurs : `CLOSE-WAIT` est un bug applicatif, `SYN-RECV` un problème de backlog ou de handshake, `TIME-WAIT` une fermeture active normale. Le débit est borné par `min(rwnd, cwnd) / RTT`.
8. Diagnostiquez DNS, TCP, TLS puis HTTP dans l'ordre : `NXDOMAIN`, `SERVFAIL` et timeout sont trois échecs différents ; TLS vérifie chaîne, SAN, dates et usages ; `curl -w` localise la phase lente.
9. En filtrage, un `accept` n'arrête pas les autres chaînes du même hook, un DNAT exige le forwarding et une route de retour, et une table conntrack pleine bloque avant les règles. Ne videz jamais le ruleset en production.
10. En incident, collectez selon l'ordre de volatilité, avec horloge synchronisée et chaîne de conservation. Confinement, éradication et rétablissement sont distincts : préservez la preuve avant de nettoyer, puis transformez l'incident en détection et en action vérifiable.
