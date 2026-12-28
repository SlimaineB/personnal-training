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
