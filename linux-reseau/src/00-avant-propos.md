# Avant-propos : mode d'emploi

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce cours s'adresse aux **administrateurs Linux, SRE, DevOps, platform engineers, ingénieurs réseau et sécurité** qui veulent comprendre et exploiter un serveur Linux de bout en bout : système de fichiers, processus et `systemd`, privilèges et isolation, stockage et I/O, réseau du noyau, TCP/IP, DNS, TLS, filtrage, capture de paquets, performance et réponse à incident. Le fil rouge : **un serveur est un système de ressources et de flux**. Un fichier est un inode et des pages ; un service est un processus, un cgroup et des descripteurs ; une connexion est une socket, des files et des états noyau ; un paquet traverse des interfaces, des tables de routage, des règles de filtrage et des files d'attente. Diagnostiquer, c'est observer chaque couche et relier une preuve à une hypothèse, pas empiler des commandes.

## Parcours du chapitre

- Parcours et travaux pratiques
- Les principes directeurs
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce cours s'adresse aux **administrateurs Linux, SRE, DevOps, platform engineers, ingénieurs réseau et sécurité** qui veulent comprendre et exploiter un serveur Linux de bout en bout : système de fichiers, processus et `systemd`, privilèges et isolation, stockage et I/O, réseau du noyau, TCP/IP, DNS, TLS, filtrage, capture de paquets, performance et réponse à incident.

Le fil rouge : **un serveur est un système de ressources et de flux**. Un fichier est un inode et des pages ; un service est un processus, un cgroup et des descripteurs ; une connexion est une socket, des files et des états noyau ; un paquet traverse des interfaces, des tables de routage, des règles de filtrage et des files d'attente. Diagnostiquer, c'est observer chaque couche et relier une preuve à une hypothèse, pas empiler des commandes.

> **Avertissement**
> Les commandes de ce cours modifient des interfaces, des routes, des règles `nftables`, des montages, des services et des paramètres noyau. Travaillez sur une machine virtuelle ou un serveur de test jetable. Ne désactivez jamais un pare-feu, SELinux/AppArmor ou une politique d'audit sur une machine partagée sans autorisation. Vérifiez les versions de distribution, de noyau, de `systemd`, de `nftables`, d'OpenSSL et les noms d'interfaces avant d'adapter une commande.

**Durée** : environ 38 heures de contenu structuré, TP inclus (5 jours selon le rythme), plus 2 h d'examen blanc. **Niveau** : intermédiaire à avancé. **Prérequis** : ligne de commande Linux, notions d'adressage IP, goût pour l'investigation et la lecture des logs.

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **1 : Fichiers, permissions, processus et systemd** | Inodes, liens, descripteurs, permissions POSIX, ACL, umask, processus, signaux, `/proc`, unités systemd, journald | TP 1 : service durci, permissions et diagnostic d'un processus |
| **2 : Privilèges, capabilities, namespaces et isolation** | UID/GID, sudoers, capabilities, seccomp, LSM, namespaces mnt/pid/net/user, `unshare`, `nsenter`, cgroups v2 | Atelier : isoler un processus et cartographier ses privilèges |
| **3 : Stockage, systèmes de fichiers et I/O** | Périphériques bloc, partitions, LVM, ext4/XFS, `fstab`/systemd mount, `df`/`du`, inodes, swap/zram, page cache, `iostat`, `fio` | TP 2 : loop device, filesystem, montage persistant et I/O |
| **4 : Réseau Linux : interfaces, namespaces, veth, bridges et routes** | `ip`, netns, veth, bridge, IP forwarding, ARP/neigh, tables de routage, `rp_filter`, policy routing | TP 3 : construire un réseau virtuel avec namespaces et bridge |
| **5 : TCP/IP, sockets et diagnostic de flux** | Ethernet/IP/TCP, poignée de main, états `ss`, backlog, `TIME_WAIT`, buffers, congestion, MTU/MSS, `conntrack`, UDP/QUIC | TP 4 : serveur TCP, saturation contrôlée et capture |
| **6 : DNS, TLS et HTTP de bout en bout** | Résolveur, `resolv.conf`, `systemd-resolved`, `dig`, TTL, DNSSEC, TLS 1.3, chaîne de certification, SNI/ALPN, `curl`, HTTP/2 et HTTP/3 | Atelier : diagnostiquer une panne DNS, TLS et HTTP |
| **7 : Pare-feu, NAT, conntrack et nftables** | Modèle netfilter, hooks, tables et chaînes, `nftables`, NAT source/destination, port forwarding, zones, Docker/Kubernetes, logs et compteurs | TP 5 : filtrer et NATer un réseau de namespaces |
| **8 : Capture, traçage et analyse réseau** | `tcpdump`, filtres BPF, `tshark`, `mtr`, `tracepath`, `socat`, `ss`, `perf`/`bpftrace`, analyse de perte, latence et retransmissions | Atelier : réduire une panne réseau à une preuve |
| **9 : Performance réseau, tuning et exploitation** | NIC, offloads, ring buffers, IRQ/RPS/RFS, qdisc, buffers socket, sysctl, DNS cache, TLS, `NetworkManager`/`systemd-networkd`, métriques | Atelier : profil de performance et test de charge |
| **10 : Audit, observabilité et réponse à incident** | Collecte de preuves, journald, logs structurés, métriques, alertes, runbooks, durcissement, gestion des changements, postmortem | TP 6 : audit Linux/réseau et incident simulé |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie de sources primaires (C), un aide-mémoire de commandes (D) et les corrigés (E).

## Les principes directeurs

1. **Observer avant d'agir.** `ip -s link`, `ss -ti`, `nft list ruleset`, `journalctl` et une capture bornée valent mieux qu'une modification à l'aveugle. Notez l'état initial et la commande exacte.
2. **Une modification à la fois.** Changez une route, une règle ou un paramètre, testez, puis comparez. Sans point de retour, vous ne saurez jamais quelle action a produit l'effet.
3. **Le noyau est la source de vérité.** `ip`, `ss`, `nft`, `/proc` et `sysctl` décrivent l'état réel ; une interface graphique ou un fichier de configuration peut mentir jusqu'au prochain rechargement.
4. **Le moindre privilège est mesurable.** Comparsez les capabilities, les droits de fichiers, les namespaces et les règles de filtrage avec ce que le service utilise réellement.
5. **Les paquets se suivent de bout en bout.** Une panne peut venir de la résolution DNS, de la route, de `conntrack`, de la MTU, du pare-feu, du socket ou de l'application. Séparez chaque couche.
6. **La stabilité prime sur le réglage magique.** Un `sysctl` ou un buffer plus grand ne corrige pas une fuite, une boucle de routage ou une retransmission. Mesurez avant/après, documentez et prévoyez le retour arrière.
7. **La sécurité fait partie du diagnostic.** Un port fermé peut être normal ; un port ouvert peut être une compromission. Vérifiez les privilèges, les journaux, les règles et les accès avant de conclure.
<!-- DETAIL:FIN -->
