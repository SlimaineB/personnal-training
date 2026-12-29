# Version condensée — Linux & réseau en pratique

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante.

## L'essentiel en 7 idées

### 1. Le nom n'est pas le fichier, et un fichier supprimé peut vivre encore

Un fichier est un inode (métadonnées et blocs) désigné par un nom ; un processus y accède via un descripteur de fichier ouvert par `open()`. Supprimer le nom avec `rm` ne libère l'inode que si aucun descripteur ne le tient encore. `lsof +L1` révèle ainsi un gros fichier de log supprimé qui remplit toujours le disque, et un système peut manquer d'inodes avant de manquer de blocs.

[Approfondir : inode, liens et descripteurs →](cours-complet.html#11-le-fichier-nest-pas-le-nom-inode-liens-et-descripteurs)

### 2. Root n'est plus un booléen

Les capabilities, comme `CAP_NET_BIND_SERVICE`, découpent les privilèges en clés par porte ; les namespaces isolent ce qu'un processus voit, seccomp filtre ses appels système et les LSM (Linux Security Modules, tels SELinux ou AppArmor) appliquent des politiques obligatoires. Un `sudo` ciblé et des unités durcies remplacent un SUID (Set User ID) permanent. En cas de compromission, chaque privilège retiré limite la casse.

[Approfondir : capabilities, UID et LSM →](cours-complet.html#21-root-nest-plus-un-booleen-uid-capabilities-et-lsm)

### 3. Systemd orchestre les signaux d'arrêt et les journaux

À l'arrêt d'un service, systemd envoie `SIGTERM` (demande d'arrêt propre), laisse le processus fermer ses sockets jusqu'à `TimeoutStopSec`, puis envoie `SIGKILL` (arrêt forcé) en dernier recours. `journalctl -u` relie l'unité à ses journaux. Un `kill -9` ou un redémarrage réflexe masque donc la cause de la panne et peut couper des fichiers non vidés.

[Approfondir : unités systemd et journalisation →](cours-complet.html#14-unites-systemd-et-journalisation)

### 4. `write()` n'est pas encore une écriture sur disque

`write()` dépose les données dans le page cache, la copie mémoire des fichiers, et rend la main avant le stockage ; le writeback les écrit ensuite de façon asynchrone. Seul `fsync()` force l'écriture du fichier et de ses métadonnées sur disque. Analogie : poser une lettre dans un bac de sortie n'est pas la remettre au facteur.

[Approfondir : page cache, writeback et sync →](cours-complet.html#33-le-chemin-dune-ecriture-page-cache-writeback-sync)

### 5. Le réseau se lit de la couche L2 vers la couche L3

La couche L2 (liaison de données) résout une adresse IP en adresse matérielle via ARP (Address Resolution Protocol) pour IPv4 et ND (Neighbor Discovery) pour IPv6 ; le bridge commute les trames et un veth (virtual Ethernet) est un câble virtuel entre namespaces. La couche L3 (réseau) choisit une route, et `rp_filter` rejette un paquet entrant arrivé par une autre interface que la route retour. Un veth doit être `UP` des deux côtés et `ip route get` vérifie le chemin dans chaque sens.

[Approfondir : bridges, forwarding et routage →](cours-complet.html#43-bridges-forwarding-et-tables-de-routage)

### 6. TCP se lit par états, files et MTU

TCP (Transmission Control Protocol) traverse des états : `LISTEN` écoute, `SYN-SENT`/`SYN-RECV` établissent, `ESTABLISHED` discute, `CLOSE-WAIT` révèle une application qui n'appelle pas `close()`, et `TIME-WAIT` est normal côté fermeture active. La MTU (Maximum Transmission Unit) est la taille maximale d'une trame IP, et le MSS (Maximum Segment Size) celle des données TCP : un tunnel réduit la MTU utile et, si l'ICMP `fragmentation needed` est filtré, les gros paquets disparaissent sans message.

[Approfondir : buffers, congestion, MTU et retransmissions →](cours-complet.html#53-buffers-congestion-mtu-et-retransmissions)

### 7. Diagnostiquer DNS, TLS puis HTTP dans l'ordre

On vérifie d'abord la résolution avec `getent` ou `dig` (DNS, Domain Name System), puis l'établissement TCP, puis TLS (Transport Layer Security : chaîne de certificats, SAN, dates, SNI, ALPN), puis HTTP (HyperText Transfer Protocol) et ses timeouts. `NXDOMAIN` signifie un nom inexistant, `SERVFAIL` un échec serveur ou DNSSEC, un timeout un serveur injoignable. `curl -w` mesure le temps de chaque étape et évite d'accuser TLS à tort.

[Approfondir : diagnostiquer DNS, TLS et HTTP dans l'ordre →](cours-complet.html#64-atelier-diagnostiquer-dns-tls-et-http-dans-lordre)

## Les 5 pièges à éviter

- Chercher de l'espace avec `du` seul sans vérifier `df -i` et les fichiers supprimés encore ouverts (`lsof +L1`).
- Faire `kill -9` ou relancer un service avant de lire ses journaux et de comprendre le signal reçu.
- Modifier une route sans tester `ip route get`, le trajet retour et `rp_filter`.
- Supprimer `TIME-WAIT` par `sysctl` ou augmenter `somaxconn` sans corriger l'application et `accept()`.
- Lancer un `flush ruleset` nftables en production ou désactiver TLS/LSM pour faire taire une erreur.

## Si vous ne retenez que cinq choses

- Le noyau est la source de vérité : `ip`, `ss`, `nft`, `/proc` et les compteurs priment sur la configuration.
- Un fichier supprimé ouvert occupe encore le disque, et les inodes peuvent manquer avant les blocs.
- TCP se lit par états et par files : `Recv-Q`, `SYN-RECV`, `CLOSE-WAIT` et `TIME-WAIT` désignent des causes différentes.
- Diagnostiquez DNS, TCP, TLS, HTTP et MTU dans l'ordre, avec une commande qui prouve chaque étape.
- En incident, observez, changez une seule chose, notez la commande exacte et gardez une preuve horodatée.
