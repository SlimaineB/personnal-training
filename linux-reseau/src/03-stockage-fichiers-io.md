# Module 3 : Stockage, systèmes de fichiers et I/O

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Le stockage est le lieu où les performances et la durabilité se jouent en même temps. Un système peut manquer d'inodes sans manquer d'espace, un fichier supprimé peut continuer d'occuper un disque, et un `write()` réussi ne garantit pas qu'une panne de courant ne perdra pas les données. Ce chapitre suit le chemin d'une écriture du périphérique bloc jusqu'au disque et montre comment diagnostiquer espace, latence et saturation sans se tromper d'indicateur.

## 2. L'intuition

> **À retenir** : `df` et `du` ne parlent pas du même objet, et les inodes peuvent s'épuiser avant les blocs. Un fichier supprimé encore ouvert occupe toujours l'espace. `write()` copie dans le page cache, seul `fsync()` garantit la durabilité, et `iostat` se lit avec le débit, la latence et la profondeur de file ensemble.

## 3. La construction mentale

![Carte du chapitre : Module 3 : Stockage, systèmes de fichiers et I/O](assets/parcours/03-stockage-fichiers-io.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **3.1 Du périphérique bloc au système de fichiers**
- **3.2 Espace, inodes, fichiers supprimés et fichiers creux**
- **3.3 Le chemin d'une écriture : page cache, writeback et fsync**
- **3.4 Monter proprement et mesurer les I/O**
- **3.5 Méthode et pièges du stockage**

## 4. Le mécanisme réel

### 3.1 Du périphérique bloc au système de fichiers

Un disque est exposé comme un **périphérique bloc** (`/dev/sda`, `/dev/nvme0n1`, `/dev/vda`), éventuellement découpé en partitions, assemblé par LVM (`/dev/mapper/vg-lv`), chiffré ou transformé en volume RAID. Le noyau adresse des secteurs logiques, souvent 512 octets annoncés ou 4096 octets physiques ; le système de fichiers raisonne en blocs et en inodes. Un point de montage attache ce système de fichiers à l'arbre des noms, et les options de montage modifient son comportement.

Avant toute opération, établissez la topologie : `lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS,MODEL`, `blkid`, `findmnt --real` et `cat /proc/partitions`. `lsblk` montre l'empilement disque, partition, LVM, montage ; `blkid` donne types et UUID. Dans `/etc/fstab`, référencez les volumes par UUID ou label, jamais par `/dev/sdX` dont l'ordre peut changer au redémarrage. Les systèmes de fichiers ont des profils différents : ext4 est stable et journalisé, XFS performant sur gros volumes mais ne se réduit pas, Btrfs et ZFS apportent snapshots et checksums, tmpfs vit en mémoire, overlayfs compose des couches pour les conteneurs.

Un disque annonce `512` ou `4096` octets par secteur, et une écriture de 100 octets déclenche souvent une lecture-modification-écriture d'un bloc complet, plus la mise à jour de l'inode et du journal. `blockdev --getss` et `dumpe2fs -h` montrent ces tailles. Formater détruit les données : vérifiez toujours le périphérique et son point de montage avant un `mkfs`, et méfiez-vous des montages cachés sous un répertoire déjà rempli.

### 3.2 Espace, inodes, fichiers supprimés et fichiers creux

`df -h` compte les blocs du système de fichiers, tandis que `du` additionne la taille des fichiers visibles. Un écart important s'explique par plusieurs causes : fichiers supprimés encore ouverts (`lsof +L1`), montages cachés sous un répertoire non vide, inodes épuisés alors qu'il reste des blocs (`df -i`), blocs réservés à root (souvent 5 % sur ext4), ou fichiers creux dont la taille logique dépasse les blocs réellement alloués. Diagnostiquez toujours l'espace et les inodes ensemble : des millions de petits fichiers vides peuvent saturer `df -i` sans faire bouger `df -h`.

Un **fichier sparse** (creux) a une grande taille apparente mais peu de blocs réels : `truncate -s 10G fichier` fixe la taille logique sans écrire les blocs, alors que `fallocate -l 10G fichier` réserve réellement l'espace. Comparez `ls -l` ou `du --apparent-size` avec `du -h` : l'écart mesure les blocs non alloués. Pour un ext4 de 100 Gio formaté avec environ un inode par 16 Kio, on obtient à peu près 6,5 millions d'inodes, soit une capacité qui peut être épuisée par une prolifération de fichiers minuscules.

L'analogie du casier est utile : `df` regarde le volume total du local, `du` la taille des cartons visibles, et un carton déjà jeté mais encore tenu par quelqu'un continue d'encombrer. Un montage caché, lui, revient à poser une étagère devant une porte : les fichiers d'origine existent toujours derrière, mais ne sont plus visibles tant que le montage est en place. Utilisez `du -xhd1 /var` pour ne pas traverser d'autres systèmes de fichiers, `find /var -xdev -type f -size +500M` pour localiser les gros fichiers, et `lsof +L1` pour traquer les fichiers supprimés encore ouverts.

### 3.3 Le chemin d'une écriture : page cache, writeback et fsync

Par défaut, `write()` ne copie pas directement sur le disque : il dépose les données dans le **page cache**, la copie mémoire des fichiers tenue par le noyau, et rend la main rapidement. Les pages modifiées deviennent **dirty** ; le **writeback** les écrit plus tard vers le stockage, selon des seuils comme `vm.dirty_background_ratio`, `vm.dirty_ratio` et `vm.dirty_expire_centisecs`. Un crash entre `write()` et le writeback peut donc perdre des données que l'application croyait écrites. Seul `fsync()` (ou `fdatasync()` selon les métadonnées nécessaires) force l'écriture sur le support et attend le résultat.

L'analogie est celle de la lettre déposée dans un bac de sortie : `write()` la met dans le bac et vous rend la main ; le facteur passera plus tard. `fsync()` correspond à attendre que le facteur ait pris la lettre et confirmé. `sync` vide les caches du noyau mais n'ordonne pas une transaction applicative et ne remplace pas `fsync` dans un journal d'écriture (WAL), où il faut synchroniser données et journal dans le bon ordre. `O_DIRECT` contourne le page cache, mais exige des tailles et des offsets alignés et ne dispense pas de raisonner la durabilité.

Les calculs aident à voir l'ordre de grandeur : sur une machine à 8 Gio de RAM, `dirty_background_ratio=10` déclenche le writeback de fond vers 800 Mio de pages sales, et `dirty_ratio=20` freine les écrivains vers 1,6 Gio. Une panne dans cette fenêtre peut perdre jusqu'à ces volumes. En diagnostic, lisez `Dirty` et `Writeback` dans `/proc/meminfo` et ne videz jamais `drop_caches` en production : cela dégrade les performances sans simuler correctement une panne.

### 3.4 Monter proprement et mesurer les I/O

Une entrée `/etc/fstab` fiable utilise un UUID et des options explicites : `defaults,noatime,nofail` pour un volume de données, avec `nosuid`, `nodev` et `noexec` quand le volume ne porte ni binaires ni fichiers spéciaux. `noatime` évite de mettre à jour l'heure d'accès à chaque lecture ; `nofail` évite qu'un disque absent bloque le démarrage, mais doit être réservé aux volumes non critiques. Testez toujours avec `mount -a` et `findmnt` avant de redémarrer, et contrôlez les unités `.mount` si le volume est géré par systemd.

Les I/O se lisent avec plusieurs dimensions : débit (Mio/s), IOPS, taille des requêtes, latence moyenne (`await`), profondeur de file (`aqu-sz`) et taux d'occupation (`%util`). `iostat -xz 1` montre `r/s`, `w/s`, `rkB/s`, `wkB/s`, `await` et `aqu-sz`. Un exemple chiffré : 800 lectures et 1 200 écritures de 4 Kio par seconde donnent 2 000 IOPS et 8 Mio/s ; avec un `await` de 5 ms, la loi de Little donne `aqu-sz = débit × latence = 2000 × 0,005 = 10` requêtes en moyenne. Au même débit avec `await` de 20 ms, la file moyenne monte à 40 : la latence vient surtout de l'attente, pas du temps de service.

`vmstat`, `iotop`, `/proc/pressure/io` et `fio` complètent le tableau. Un `%util` à 100 % sur un disque virtuel ou NVMe ne signifie pas forcément saturation, car plusieurs requêtes peuvent être traitées en parallèle ; croisez-le avec `await`, `aqu-sz` et la latence applicative. Un test `fio` en `--bs=4k --rw=randread --iodepth=32` mesure les IOPS aléatoires, tandis qu'un `--bs=1M --rw=write --iodepth=16` mesure le débit séquentiel ; `--direct=1` évite le cache. Un fichier qui tient dans le page cache fausse toute mesure, et `dd` sans `conv=fdatasync` mesure surtout la vitesse d'écriture en mémoire.

### 3.5 Méthode et pièges du stockage

La séquence de diagnostic est stable : topologie (`lsblk`, `findmnt`), espace et inodes (`df -h`, `df -i`), consommation visible (`du -xhd1`), fichiers supprimés ou tenus ouverts (`lsof +L1`), puis mesures (`iostat -xz`, `vmstat`, pression E/S). Ce n'est qu'après avoir identifié la cause qu'on envisage `logrotate`, une rétention, un quota, une extension de volume ou un changement de système de fichiers. Une augmentation de taille de disque sans correction de la cause (logs non bornés, snapshots accumulés) ne fait que repousser l'incident.

Les pièges classiques : comparer `df` et `du` sans penser aux fichiers supprimés ouverts ; oublier `df -i` ; confondre taille logique et blocs alloués d'un fichier creux ; monter un volume sur un répertoire non vide et croire les données perdues ; croire qu'un `write()` réussi est durable ; ou interpréter un `%util` élevé comme une saturation certaine. Utilisez toujours les UUID dans `fstab`, gardez une sauvegarde avant toute manipulation de partition ou de système de fichiers, et vérifiez l'intégrité physique (`smartctl`, `dmesg`) quand les erreurs précèdent la lenteur.

## 5. L'application

**Objectifs du chapitre**

- Relire les périphériques bloc, partitions, LVM, systèmes de fichiers et points de montage.
- Distinguer espace utilisé, espace réservé, inodes, fichiers supprimés ouverts et sparse files.
- Comprendre le chemin d'une écriture : page cache, writeback, `fsync`, `O_DIRECT`, files d'attente.
- Montrer un disque de façon persistante et propre avec `fstab` ou une unité `systemd.mount`.
- Mesurer les I/O avec `iostat`, `vmstat`, `iotop`, `fio` et diagnostiquer un disque saturé.

**Mise en pratique guidée**

- **3.5 TP 2 : Loop device, filesystem, montage persistant et I/O** — créer un disque de test, le formater, le monter de façon persistante et observer les performances et l'espace.

## 6. La vérification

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
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

## 3.5 TP 2 : Loop device, filesystem, montage persistant et I/O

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
,,L' | sudo sfdisk "$LOOP"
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

4. Rendez le montage persistant dans `/etc/fstab` avec `nofail` et l'UUID, puis testez `sudo mount -a` et `findmnt`. Attention : au redémarrage, le loop device créé à la main disparaît ; pour un TP persistant, créez une unité `systemd` ou documentez que ce montage est volontairement temporaire. Expliquez pourquoi `nofail` est utile sur un serveur mais peut masquer une panne. Retirez l'entrée `/etc/fstab` à l'étape 7 avant le démontage.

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
sudo sed -i '\| /srv/labdata |d' /etc/fstab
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
<!-- DETAIL:FIN -->
