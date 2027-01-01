# Annexe E : Corrigés des TP, ateliers et examen

<!-- ESSENTIEL:DEBUT -->
## En bref

**Unité de référence** (`/etc/systemd/system/mon-app.service`) : [Service]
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

## Parcours du chapitre

- E.1 TP 1 : Service durci, permissions et diagnostic
- E.2 TP 2 : Loop device, filesystem, montage persistant et I/O
- E.3 TP 3 : Réseau virtuel namespaces, veth, bridge
- E.4 TP 4 : TCP, files, backlog et capture
- E.5 TP 5 : Filtrer et NATer un réseau de namespaces
- E.6 TP 6 : Audit et incident simulé
- E.7 Corrigés des ateliers des modules 2, 6, 8 et 9
- E.8 Corrigé de l'examen : Partie 1
- E.9 Corrigé de l'examen : Partie 2
- E.10 Corrigé de l'examen : Partie 3
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Avertissement** : les corrigés donnent la démarche, les invariants, les preuves attendues et les pièges. Une solution qui atteint le résultat sans nettoyage, sans preuve ni explication du risque n'est pas complète. Adaptez toujours les noms d'interfaces, versions et chemins à votre environnement de test.

## E.1 TP 1 : Service durci, permissions et diagnostic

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
- **Panne 1** : `chmod 0550` supprime l'écriture pour le groupe `app` ; Python échoue à `write_text` (`PermissionError: [Errno 13]`), le service sort en erreur, systemd l'a bien lancé, c'est l'application qui échoue. `journalctl -u mon-app -p err` montre l'exception ; `namei -l /var/lib/mon-app/etat.txt` vérifie chaque composant du chemin.
- **Panne 2** : `ProtectSystem=strict` donne `Read-only file system` pour `/etc/mon-app/etat.txt` ; la bonne réponse est de déplacer l'état dans `/var/lib/mon-app` (ou `StateDirectory=mon-app`) plutôt que d'ouvrir `/etc` en écriture. `ReadWritePaths=/etc/mon-app` serait un choix de dernier recours, à documenter et restreindre.
- **Panne 3** : avec `LimitNOFILE=16`, l'ouverture du 17e fd échoue (`Too many open files`) ; `ls -l /proc/$PID/fd` montre les fd ouverts. Augmenter la limite sans corriger la fuite (fichiers non fermés, sockets oubliées) ne fait que retarder l'échec.
- **Vérifications** : `systemd-analyze verify`, `systemd-analyze security mon-app.service`, `systemctl status`, `cat /proc/$PID/cgroup` (le PID est dans le cgroup du service), `ls -l /proc/$PID/fd`, `kill -TERM "$PID"` (arrêt propre, pas de `SIGKILL`), puis `systemctl stop` et suppression de l'unité. Le cgroup doit borner `memory.max` et `pids.max` selon la configuration.

## E.2 TP 2 : Loop device, filesystem, montage persistant et I/O

**Attendu** :

- `truncate -s 2G /tmp/linux-lab.img` crée un fichier creux ; `losetup --find --show` expose `/dev/loopN` ; `sfdisk` écrit une table DOS et une partition Linux ; `partprobe`/`kpartx` rend `${LOOP}p1` visible ; `mkfs.ext4 -L labdata` crée le système de fichiers.
- `blkid -s UUID -o value` récupère l'UUID ; `mount -o noatime "UUID=..." /srv/labdata` monte le volume ; `findmnt` montre la source, le type et les options effectives (`noatime`).
- L'entrée `/etc/fstab` doit utiliser l'UUID et `nofail` (pour un volume non critique) ; `mount -a` teste sans redémarrer. **Piège** : le loop device créé manuellement n'est pas recréé au boot ; pour un montage persistant réel, il faut une unité `systemd` avec `ExecStart=/sbin/losetup ...` ou un fichier de configuration systemd, ou accepter que le TP soit temporaire. `nofail` évite un boot bloqué si le volume manque mais peut masquer une panne : à réserver aux volumes non critiques et à surveiller.
- `fallocate -l 1G` alloue des blocs réels ; `truncate -s 1G` crée un fichier creux : `ls -ls` et `du` montrent l'écart. Les **inodes** peuvent être épuisés même avec de l'espace libre (`df -i`), et `lsof +L1` révèle les fichiers supprimés encore ouverts.
- `dd ... conv=fsync` compare écriture tamponnée et synchronisée ; sur un loop device, les performances sont celles du fichier sous-jacent et du page cache, pas d'un disque réel. `iostat -xz` et `vmstat` relèvent `await`, `aqu-sz`, `wa` ; `fio --direct=1` évite le cache.
- Nettoyage : `umount`, `losetup -d`, suppression de l'image et de l'entrée `fstab` ; vérifier `findmnt` et `losetup -a` pour l'absence de résidus.

**Preuves** : sortie de `lsblk -f`, `findmnt`, `df -h`/`df -i` avant et après les fichiers, et une phrase expliquant pourquoi le montage manuel ne survit pas au reboot.

## E.3 TP 3 : Réseau virtuel namespaces, veth, bridge

**Attendu** :

- Le bridge `br-lab` est `UP`, porte `10.10.0.254/24` ; `ns-a` et `ns-b` ont chacun un `veth` avec `10.10.0.1/24` et `10.10.0.2/24`, `lo` et `veth` `UP`, route par défaut via `10.10.0.254`.
- `bridge link` montre les ports `veth-a-br`/`veth-b-br` attachés à `br-lab` ; `bridge fdb show br br-lab` contient les MAC des namespaces après le premier ping. `ip neigh` dans `ns-a` montre `10.10.0.2` en `REACHABLE` ou `STALE`.
- `ping` entre `ns-a` et `ns-b` fonctionne en L2 ; `ping 10.10.0.254` fonctionne si le bridge a une IP et que `input`/`output` ne filtrent pas ; `ping -M do -s 1472` passe car la MTU des veth/bridge est 1500 (réduisez la MTU pour observer l'échec).
- **Pannes** : `veth-b-br down` coupe le carrier de `veth-b` et le ping échoue ; `ip route del default` dans `ns-a` empêche d'atteindre la passerelle mais pas `10.10.0.2` (même sous-réseau, route connectée). `ip route get <dst>` montre la décision ; `ip neigh` passe en `FAILED`/`INCOMPLETE` si le L2 manque.
- **Routage entre sous-réseaux** : `ns-r` avec deux veth dans deux bridges, `net.ipv4.ip_forward=1` dans `ns-r`, routes de retour dans `ns-a`/`ns-b` (ou routes par défaut vers `ns-r`), et vérification avec `ip route get` des deux côtés. Un ping qui marche dans un sens échoue souvent au retour si la route manque.
- Nettoyage : supprimer d'abord les namespaces (`ip netns del`), puis les bridges ; vérifier `ip -br link` et `bridge link`.

**Preuves** : table des adresses, sortie de `ip route get`, `bridge link`, `ip neigh`, et explication de chaque panne provoquée.

## E.4 TP 4 : TCP, files, backlog et capture

**Attendu** :

- `ss -lntp 'sport = :9000'` montre `LISTEN` et le PID du serveur ; après le lancement du client, `ss -tanp` montre `ESTABLISHED` et `ss -tinp` montre `Recv-Q`/`Send-Q`, `rtt`, `unacked`, `bytes_acked`. Pendant le `sleep(3)`, le client a déjà remis 8 MiB ; le serveur n'a pas lu, donc les octets sont dans le buffer de réception/la fenêtre : le débit est limité par le réseau et la fenêtre, pas par la taille du `write()`.
- `listen(0)`/`somaxconn` bas + connexions non acceptées produisent des `SYN-RECV` et/ou des `ListenOverflows` ; `ss -lnt` montre `Recv-Q` proche du backlog. Remettre les valeurs d'origine et vérifier `/proc/net/netstat`.
- Fermeture : le client qui ferme pendant le `sleep` laisse le serveur en `CLOSE-WAIT` s'il ne lit pas jusqu'à `EOF` et ne ferme pas ; un `RST` dans `tcpdump` apparaît en cas de fermeture brutale ou de données non lues. Un `CLOSE-WAIT` permanent est un bug applicatif (pas un problème réseau) ; corriger la boucle de lecture et la fermeture.
- `netem loss 5%` produit des retransmissions visibles dans `tcpdump` et `ss -ti` (`retrans` qui monte, `cwnd` qui diminue). Sans `netem`, documenter la commande et expliquer le mécanisme.
- `ping -M do -s 1472` échoue si un saut a une MTU < 1500 et que `DF` est positionné ; `tracepath`/ICMP `fragmentation needed` indique la PMTU. Un `ping` de 56 octets passe car le paquet est petit.

**Pièges de capture** : `-i lo` pour le loopback, `-nn` pour éviter la résolution, `-c`/`timeout` pour borner, supprimer le pcap après usage.

## E.5 TP 5 : Filtrer et NATer un réseau de namespaces

**Attendu** :

- `ns-client` (`10.10.1.2`) a une route par défaut via `10.10.1.1` ; `ns-server` (`10.10.2.2`) via `10.10.2.1` ; `ns-router` a les deux interfaces, `ip_forward=1`, et `rp_filter=2` (ou `0` selon le lab, à justifier).
- Le `forward` en `policy drop` doit contenir `ct state established,related accept` **avant** de n'autoriser que le trafic `new` voulu (`ip saddr 10.10.1.2 ip daddr 10.10.2.2 tcp dport 8080`). Sans la règle `established,related`, les paquets de retour sont supprimés et le client ne reçoit jamais la réponse HTTP. Le ping fonctionne grâce à la règle ICMP ; le port 9999 est bloqué par la politique.
- `postrouting` avec `oifname "veth-s-r" masquerade` réécrit la source du client en `10.10.2.1` ; le log du serveur (`/tmp/http-lab.log`) montre `10.10.2.1` comme client. `conntrack -L` dans `ns-router` montre l'entrée NAT et l'état ; `nft -a list chain` permet de lire les compteurs.
- **Exercice de panne** : sans `established,related`, le retour de la connexion HTTP est bloqué car il ne correspond pas à une nouvelle connexion sortante autorisée ; la politique `drop` s'applique. Une règle de log limitée (`limit rate 5/second`) avant le `drop` aide à confirmer, sans noyer `journalctl -k`.
- Nettoyage : tuer les serveurs dans les namespaces (`ip netns pids | xargs kill`), supprimer les namespaces, vérifier `ip netns list`, `ip -br link`, `nft list ruleset` dans les namespaces restants.

**Preuves** : sortie HTTP 200 sur 8080, échec/timeout sur 9999, ligne du log avec l'adresse NATée, compteurs avant/après.

## E.6 TP 6 : Audit et incident simulé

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

## E.8 Corrigé de l'examen : Partie 1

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


## E.9 Corrigé de l'examen : Partie 2

### Exercice 2.1 : Service systemd durci (12 points)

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

### Exercice 2.2 : Routage, nftables et NAT (8 points)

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


### Exercice 2.3 : Enquête sur 504 (10 points)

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


## E.10 Corrigé de l'examen : Partie 3

### Cas 1 : « Le serveur est lent depuis la mise à jour TLS » (20 points)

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


### Cas 2 : Bastion d'accès durci et observable (20 points)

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
<!-- DETAIL:FIN -->
