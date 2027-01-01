# Annexe A : Glossaire

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce chapitre (Annexe A : Glossaire) complète le cours : il précise le cadre, les règles ou les ressources utiles.

## Parcours du chapitre

- Lisez le détail ci-dessous pour les exemples, les tableaux et les références.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
<!-- DETAIL:FIN -->
