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
