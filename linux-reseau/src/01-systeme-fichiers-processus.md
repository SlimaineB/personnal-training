# Module 1 : Fichiers, permissions, processus et systemd

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un serveur Linux se comprend d'abord comme un ensemble d'objets nommés, de droits et de processus qui survivent parfois à leurs noms. Ce chapitre relie trois questions que l'on croit séparées : où vivent réellement les fichiers, qui a le droit d'y accéder, et comment un service est lancé, arrêté et observé. La plupart des incidents « mystérieux » de disque plein, d'accès refusé ou de service qui redémarre en boucle trouvent leur explication dans ces mécanismes de base.

## 2. L'intuition

> **À retenir** : un nom pointe vers un inode, un processus tient un descripteur, et supprimer le nom ne libère les blocs qu'à la fermeture du dernier descripteur. Les droits se lisent sur tout le chemin, pas seulement sur le fichier final. Un signal demande, un `kill -9` impose, et systemd reste la meilleure source de vérité sur le cycle de vie d'un service.

## 3. La construction mentale

![Carte du chapitre : Module 1 : Fichiers, permissions, processus et systemd](assets/parcours/01-systeme-fichiers-processus.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **1.1 Le nom, l'inode et le descripteur**
- **1.2 Permissions, umask, ACL et bits spéciaux**
- **1.3 Processus, signaux, sessions et limites**
- **1.4 Unités systemd, journalisation et diagnostic d'un service**
- **1.5 Méthode de diagnostic et pièges du module**

## 4. Le mécanisme réel

### 1.1 Le nom, l'inode et le descripteur

Un fichier n'est pas son nom. Le nom est une entrée dans un répertoire qui pointe vers un **inode**, structure qui contient les métadonnées (type, propriétaire, groupe, permissions, taille, dates, nombre de liens) et les pointeurs vers les blocs de données. Un **lien physique** est simplement un second nom vers le même inode : les deux noms partagent les mêmes données et le même compteur de liens. Un **lien symbolique**, lui, est un fichier distinct dont le contenu est un chemin textuel ; il peut devenir pendant si la cible disparaît.

Un processus n'accède pas aux fichiers par leur nom mais par des **descripteurs de fichiers** (`fd`), entiers qui désignent une entrée de sa table d'objets ouverts : fichier, socket, tube, terminal. Les descripteurs `0`, `1` et `2` correspondent respectivement à l'entrée standard, la sortie standard et la sortie d'erreur. Supprimer un nom avec `rm` décrémente le compteur de liens de l'inode, mais le noyau ne libère l'inode et ses blocs que lorsque ce compteur est nul **et** qu'aucun descripteur ne le référence encore.

L'analogie utile est celle d'un annuaire téléphonique : effacer une ligne ne coupe pas une communication déjà établie. Un service qui écrit dans un fichier de log supprimé mais gardé ouvert continue donc de remplir le disque sans qu'aucun fichier visible ne corresponde. `lsof +L1` révèle ces fichiers au compteur de liens nul, et `ls -l /proc/<pid>/fd` montre ce que tient réellement un processus. Pour observer la mécanique, comparez `stat -c 'inode=%i liens=%h'` puis `ls -li` avant et après un `ln` : les deux noms affichent le même numéro d'inode. Un million de fichiers vides peuvent aussi épuiser les inodes d'un ext4 avant d'épuiser ses blocs.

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

### 1.3 Processus, signaux, sessions et limites

Un processus possède un espace d'adressage, des descripteurs, un contexte de sécurité, un parent et un état visible dans `ps`. Les états importants sont `R` (exécutable), `S` (sommeil interruptible), `D` (attente d'entrée/sortie non interruptible), `T` (arrêté) et `Z` (zombie, terminé mais non récolté par son parent). Un processus en `D` ne traite aucun signal tant que l'appel d'E/S n'a pas rendu la main : `kill -9` semble alors sans effet, et un stockage bloqué fige souvent tous les processus qui l'attendent. Un zombie a libéré sa mémoire mais conserve son entrée dans la table des processus jusqu'au `wait()` du parent.

Les **signaux** sont des notifications asynchrones. `SIGTERM` (15) demande un arrêt propre : le processus peut fermer ses fichiers, vider ses tampons et terminer. `SIGKILL` (9) tue immédiatement sans nettoyage. `SIGHUP` (1) sert souvent à recharger une configuration, et `SIGUSR1`/`SIGUSR2` sont libres selon l'application. `SIGKILL` et `SIGSTOP` ne peuvent pas être interceptés ; les autres peuvent être ignorés ou traités. La bonne pratique est d'envoyer `SIGTERM`, d'attendre un délai raisonnable, puis seulement d'escalader vers `SIGKILL`. Un `kill -9` réflexe masque la cause d'une panne et peut laisser verrous, sockets ou fichiers temporaires incohérents.

Les **limites** (`ulimit`, `prlimit`, `limits.conf`, directives systemd) encadrent le nombre de descripteurs ouverts, les processus, la mémoire verrouillée et la taille des fichiers. Un message `Too many open files` vient souvent d'une fuite de descripteurs ou d'une limite `nofile` trop basse : augmentez la limite seulement après avoir identifié la fuite. Les **sessions** et terminaux expliquent la propagation des signaux : fermer un terminal envoie `SIGHUP` aux tâches non détachées, d'où `nohup`, `setsid` ou, mieux, une unité systemd. `cat /proc/<pid>/limits` et `ps -eo pid,ppid,stat,wchan:24,comm` donnent une vue concrète de l'état d'un processus.

### 1.4 Unités systemd, journalisation et diagnostic d'un service

systemd modélise un service comme une **unité** déclarative : commande de lancement, utilisateur, dépendances, redémarrage, limites et isolation. Le modèle le plus simple et le plus robuste est un processus **au premier plan** qui écrit sur stdout/stderr : systemd capture ces flux dans **journald** et gère l'arrêt. `Type=exec` attend le chargement effectif de l'exécutable et détecte un chemin invalide ; `Type=simple` considère le service lancé dès `exec()` ; `Type=notify` attend que l'application signale sa disponibilité.

Le redémarrage obéit à `Restart=on-failure` ou `always`, avec `RestartSec=` pour éviter une boucle agressive. `StartLimitIntervalSec` et `StartLimitBurst` font passer l'unité en échec `start-limit-hit` au-delà d'un nombre de départs. Les codes de sortie sont parlants : `143` vaut `128 + 15`, donc un arrêt par `SIGTERM` ; `137` vaut `128 + 9`, donc un `SIGKILL`, souvent après un dépassement de délai ou de mémoire. `systemctl status`, `systemctl show -p ExecMainStatus,Result,Restart` et `journalctl -u <unite> -b` forment la séquence de diagnostic de base. Sans persistance du journal (`Storage=persistent`), les entrées volatiles disparaissent au redémarrage.

Les directives de durcissement réduisent la surface d'attaque sans changer le code : `User=` non privilégié, `NoNewPrivileges=yes`, `PrivateTmp=yes`, `ProtectSystem=strict`, `ProtectHome=yes`, `ReadWritePaths=` pour les seuls chemins modifiables, `ProtectKernelModules=yes`, `RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX`, `CapabilityBoundingSet=` vide. Attention : un service durci peut voir un autre arborescence que votre shell, notamment avec `PrivateTmp` ou `ProtectSystem`. Avant de conclure qu'un fichier « n'existe pas », vérifiez le namespace de montage et le chemin réellement vu par le service. `systemd-analyze verify` valide la syntaxe et `systemd-analyze security <unite>` donne un score et des pistes. Utilisez `systemctl edit` pour créer un override dans `/etc/systemd/system/<unite>.d/`, plutôt que de modifier un fichier livré par un paquet.

### 1.5 Méthode de diagnostic et pièges du module

Face à un fichier introuvable, un disque plein ou un service en échec, procédez du plus volatile au plus stable. Pour un service : lisez d'abord `systemctl status` et `journalctl -u` avant de redémarrer ; relevez le code de sortie et le dernier signal ; vérifiez `systemctl cat` et les overrides ; inspectez le processus principal (`ps`, `/proc/<pid>/fd`, `cgroup`) ; seulement ensuite modifiez la configuration et relancez. Pour un problème de fichier : `namei -l` montre les droits de chaque répertoire parent, `stat` montre l'inode et les dates, `lsof` montre qui tient le fichier ouvert, `findmnt --target` montre le montage effectif.

Les pièges fréquents sont de croire qu'un `rm` libère toujours l'espace, de raisonner sur les droits du fichier sans regarder ceux du répertoire, de tuer un service sans lire ses journaux, de considérer `SIGTERM` comme un échec alors qu'il s'agit d'un arrêt normal, et d'oublier que `ProtectSystem` ou `PrivateTmp` change la vue du service. Un autre piège est de modifier `/etc/systemd/system` sans `daemon-reload`, ou de déboguer un service via un shell interactif alors que systemd lance le processus dans un cgroup, avec un environnement et des limites différents.

## 5. L'application

**Objectifs du chapitre**

- Relier chemins, inodes, descripteurs, permissions et espaces de noms de montage.
- Lire et durcir les permissions POSIX, ACL, `umask`, bits spéciaux et attributs étendus.
- Comprendre processus, signaux, sessions, `/proc`, limites et états `systemd`.
- Écrire une unité `systemd` robuste, journaliser et diagnostiquer un service qui échoue.

**Mise en pratique guidée**

- **1.5 TP 1 : Service durci, permissions et diagnostic d'un processus** — créer un service non privilégié, lui donner juste les droits nécessaires, le lancer avec `systemd`, puis diagnostiquer un échec volontaire.

## 6. La vérification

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
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

Les neuf bits `rwx` s'appliquent à l'utilisateur propriétaire (`u`), au groupe propriétaire (`g`) et aux autres (`o`). Un répertoire a besoin de `x` pour être traversé, de `r` pour lister les noms et de `w` pour créer/supprimer des entrées, supprimer un fichier dépend des droits sur le répertoire, pas du fichier lui-même.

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

## 1.5 TP 1 : Service durci, permissions et diagnostic d'un processus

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

3. **Panne 1 : permissions**. Retirez le droit d'écriture sur `/var/lib/mon-app` (`sudo chmod 0550 /var/lib/mon-app`) et redémarrez. Relevez le message dans `journalctl`, corrigez avec `chmod 0750`, redémarrez. Expliquez pourquoi le service a échoué côté application et non côté systemd.

4. **Panne 2 : chemin protégé**. Ajoutez `ProtectSystem=strict` et essayez d'écrire dans `/etc/mon-app/etat.txt` ; observez `Read-only file system`. Déplacez la donnée dans `/var/lib/mon-app` ou ajoutez `ReadWritePaths=/etc/mon-app` en justifiant le risque. Comparez `systemd-analyze security mon-app.service` avant/après.

5. **Panne 3 : descripteurs**. Ajoutez temporairement un `ulimit -n 16` via `LimitNOFILE=16` et faites ouvrir 32 fichiers au service ; observez l'erreur. Revenez à une valeur raisonnable et expliquez pourquoi augmenter la limite sans corriger la fuite est une mauvaise réponse.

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
<!-- DETAIL:FIN -->
