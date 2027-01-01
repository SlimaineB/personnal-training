# Module 9 : Performance réseau, tuning et exploitation

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Optimiser le réseau ne consiste pas à recopier une liste de `sysctl`. Le débit et la latence dépendent d'une chaîne où chaque étage a une capacité et une file : application, socket, TCP, IP, qdisc, pilote, anneau de la carte, IRQ, PCIe et réseau. Ce chapitre apprend à lire les compteurs en deltas, à comprendre le rôle des offloads et des files, à calculer un BDP ou un bufferbloat, et à mesurer proprement avant/après.

## 2. L'intuition

> **À retenir** : lisez les compteurs en deltas et reliez chaque symptôme à un étage du chemin. Un buffer plus grand augmente le débit mais peut créer du bufferbloat et de la latence. Le BDP fixe la fenêtre nécessaire, les offloads et les IRQ déterminent le coût CPU, et le keep-alive TLS réduit souvent la latence plus sûrement qu'un réglage de socket. Mesurez une variable à la fois, sur une charge représentative.

## 3. La construction mentale

![Carte du chapitre : Module 9 : Performance réseau, tuning et exploitation](assets/parcours/09-performance-tuning.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **9.1 Où passe le temps d'un paquet**
- **9.2 Offloads, ring buffers, IRQ et multi-queue**
- **9.3 Files d'attente, TCP et buffers**
- **9.4 DNS, TLS et couche applicative**
- **9.5 Mesurer un profil de performance reproductible**

## 4. Le mécanisme réel

### 9.1 Où passe le temps d'un paquet

Le chemin entrant simplifié est : carte réseau, DMA dans le **ring buffer**, interruption ou polling NAPI, softirq `NET_RX`, pile IP/TCP, file de la socket, réveil de l'application. Le chemin sortant est : application, socket, TCP/IP, qdisc, pilote, carte, DMA. Chaque étape peut être le goulot : anneau trop petit qui perd des paquets, un seul cœur qui traite toutes les interruptions, qdisc qui déborde, fenêtre TCP trop petite, table conntrack pleine, application qui ne lit pas assez vite.

Les compteurs se lisent en **deltas** sur une fenêtre, jamais en valeur absolue. `ethtool -S eth0` expose les compteurs du pilote (`rx_dropped`, `rx_fifo_errors`, `rx_missed_errors`, `tx_dropped`, noms variables selon le matériel), `ip -s link` donne la vue noyau, `tc -s qdisc` montre les paquets envoyés, perdus et le backlog, `/proc/interrupts` indique sur quel CPU arrivent les interruptions, et `/proc/softirqs` montre l'activité `NET_RX`. `nstat -az` agrège les compteurs TCP/IP et permet de repérer `TcpExtListenOverflows` ou `TcpRetransSegs`.

Un calcul de débit de paquets illustre le coût CPU. Une trame Ethernet minimale de 64 octets occupe 84 octets sur le fil avec le préambule, l'entête et l'intervalle inter-trames : à 1 Gb/s, cela fait `1e9 / (84 × 8) ≈ 1,49` million de trames par seconde ; à 10 Gb/s, environ 14,9 millions. À 3 GHz, cela laisse environ 2 microsecondes de CPU par paquet à 1 Gb/s et 0,2 microseconde à 10 Gb/s. Un seul cœur ne peut donc pas traiter toute la pile complète à 10 Gb/s, d'où l'importance de RSS, des offloads, des files multiples et d'une affinité correcte.

L'analogie de l'autoroute aide : le débit en octets est le nombre de voitures, mais le coût CPU dépend du nombre de véhicules, pas de leur chargement. Un flux de petites requêtes DNS ou HTTP sature beaucoup plus tôt en paquets qu'un transfert massif en gros segments. `iperf3` en gros segments peut atteindre 10 Gb/s avec peu de paquets, tandis qu'une charge de millions de petites requêtes sature les softirqs et les files bien avant.

### 9.2 Offloads, ring buffers, IRQ et multi-queue

Les **offloads** déléguent au matériel des opérations coûteuses : calcul de checksum (`rx`/`tx`), segmentation (`TSO`/`GSO` à l'envoi, `GRO` à la réception), agrégation (`LRO`, souvent à éviter car elle peut casser le forwarding), et répartition des flux (`RSS`). `ethtool -k eth0` montre l'état après négociation, `ethtool -K` le modifie. Désactiver un offload pour « voir les paquets » peut saturer le CPU et créer la panne que l'on cherche ; en virtualisation, certains offloads sont émulés ou limités par l'hyperviseur.

Les **ring buffers** absorbent les rafales entre la carte et le noyau. Leur taille se règle avec `ethtool -g` et `ethtool -G`. Un calcul simple : un anneau de 256 descripteurs avec des trames de 1 500 octets représente environ 384 Ko, soit à peu près 307 microsecondes de trafic à 10 Gb/s ou 3,1 millisecondes à 1 Gb/s. Passer à 4 096 descripteurs porte le tampon à environ 6,1 Mo, soit 4,9 millisecondes à 10 Gb/s, mais chaque descripteur pointe un buffer mémoire : à 4 096 entrées, on peut approcher 8 Mio par anneau RX, à multiplier par le nombre de files. Un anneau trop petit perd en rafale ; un anneau trop grand masque un CPU lent, ajoute de la latence et retarde la détection du goulot.

Les **interruptions** peuvent être réparties par `irqbalance` ou manuellement via `/proc/irq/<n>/smp_affinity_list`. Les cartes multi-queues créent plusieurs couples file/IRQ (`ethtool -l`, `ethtool -L combined N`). Sur un serveur NUMA, placez les IRQ et les files près du socket de la carte (`/sys/class/net/eth0/device/numa_node`). La **coalescence** (`ethtool -c`) regroupe les paquets pour réduire les interruptions au prix de la latence : un gain CPU peut coûter des dizaines de microsecondes sur le premier paquet. `RPS` (Receive Packet Steering) répartit la réception au niveau logiciel si la carte n'a qu'une file, `RFS` oriente vers le CPU de l'application qui lit la socket, et `XPS` choisit la file d'émission. Ces réglages sont puissants mais fragiles : mesurez `%soft` et `%irq` avec `mpstat -P ALL`, vérifiez `ethtool -S` et comparez débit et latence.

Un piège classique est de vouloir « équilibrer » les IRQ sans mesurer : déplacer une file sur un autre cœur peut éloigner la mémoire NUMA et dégrader la latence. Un autre est de modifier le nombre de files pendant un pic de trafic. Procédez par étapes, une variable à la fois, et conservez les valeurs initiales pour revenir en arrière.

### 9.3 Files d'attente, TCP et buffers

Le **qdisc** est la file de sortie du noyau. Le défaut courant est `fq_codel`, qui combine équité et faible latence ; `fq` est souvent utilisé avec BBR ; `cake` gère bien le shaping ; `pfifo_fast` est simple mais moins protecteur. Un qdisc ne crée pas de bande passante, mais un buffer trop profond crée du **bufferbloat** : la latence explose sous charge. Exemple chiffré : un qdisc qui retient 1 000 paquets de 1 500 octets stocke 1,5 Mo ; sur un lien limité à 10 Mb/s (1,25 Mo/s), cela ajoute jusqu'à 1,2 seconde de latence au dernier paquet. `tc -s qdisc show dev eth0` montre les paquets envoyés, perdus, le backlog et les dépassements.

Les buffers TCP sont réglés par `net.ipv4.tcp_rmem` et `tcp_wmem` (minimum, défaut, maximum) et par `net.core.rmem_max`/`wmem_max` pour les applications qui appellent `setsockopt()`. La relation `débit ≤ fenêtre / RTT` permet de calculer le besoin : à 1 Gb/s et 20 ms de RTT, le BDP est de 2,5 Mo ; à 10 Gb/s et 10 ms, 12,5 Mo ; à 10 Gb/s et 100 ms, 125 Mo. Un buffer par défaut de quelques mégaoctets plafonne donc un flux unique sur un lien à grand BDP. Attention au coût mémoire : 1 000 flux qui poussent chacun leur buffer à 6 Mo consomment 6 Go de mémoire noyau, arbitrés par `net.ipv4.tcp_mem` ; augmenter les maxima n'est pas gratuit.

Le choix de l'algorithme de congestion compte : CUBIC réagit aux pertes en adaptant `cwnd` au temps écoulé, BBR estime le débit et le RTT minimal du goulot pour éviter de remplir les files. BBR peut aider sur les liens à forte perte ou grand BDP, mais il peut être plus agressif ; changez-le après mesure, avec une charge représentative. `sysctl net.ipv4.tcp_congestion_control` et `tcp_available_congestion_control` montrent l'état et les options. Côté tunnel, la MTU utile baisse : VXLAN consomme environ 50 octets, WireGuard environ 60 en IPv4 et 80 en IPv6, IPsec 50 à 73 selon le mode, ce qui amène la MTU interne vers 1450, 1420 ou 1400 et le MSS vers 1410 ou moins. Un MSS incohérent ou un ICMP `fragmentation needed` filtré produit le trou noir PMTU.

conntrack et netfilter ont aussi un coût par paquet et par flux : des millions de connexions courtes peuvent saturer les softirqs ou la table conntrack. Réduire le NAT, utiliser `notrack` pour les flux sans état et dimensionner `nf_conntrack_max` font partie des optimisations possibles, mais la première question reste : le goulot est-il le CPU, la file, la fenêtre ou l'application ?

### 9.4 DNS, TLS et couche applicative

Une grande partie de la latence perçue vient du DNS, des handshakes TLS et des connexions répétées. Chaque nouvelle connexion coûte au moins un aller-retour TCP, plus un aller-retour TLS 1.3 (deux ou plus en TLS 1.2), avant le premier octet applicatif. Avec un RTT de 20 ms, une API qui répond en 150 ms perçoit environ 190 ms si la connexion n'est pas réutilisée ; à 100 requêtes par seconde, cela impose de maintenir un pool de connexions et de limiter les handshakes. La loi de Little s'applique : `concurrence = débit × latence`.

Le coût CPU des handshakes n'est pas négligeable. Une signature RSA-2048 coûte de l'ordre de la milliseconde de CPU par handshake, contre un ordre de grandeur moins pour ECDSA P-256 ; AES-GCM avec AES-NI atteint plusieurs gigaoctets par seconde par cœur, mais sans accélération matérielle on retombe à quelques centaines de mégaoctets par seconde. À 5 000 connexions par seconde, les handshakes peuvent consommer plusieurs cœurs avant même de traiter une requête. La reprise de session, les certificats ECDSA courts et un keep-alive bien réglé changent davantage le coût qu'un réglage fin de buffer TCP.

`curl -w` décompose les phases et `ss -ti` donne `rtt`, `cwnd`, `bytes_acked` et parfois `delivery_rate`. Un `time_namelookup` élevé oriente vers le cache DNS, `ndots`, les suffixes de recherche ou un résolveur lent ; un `time_appconnect` élevé oriente vers TLS (version, reprise, chaîne, algorithme). Si IPv6 est mal routé, Happy Eyeballs attend souvent environ 250 ms avant de basculer en IPv4 : testez `curl -4` et `curl -6` séparément. Les proxys et équilibreurs ajoutent des sauts, des timeouts et du buffering ; vérifiez que les tickets de session TLS sont partagés ou que la reprise n'est pas cassée par une rotation trop fréquente, sinon le taux de reprise tombe à zéro et la facture CPU monte.

### 9.5 Mesurer un profil de performance reproductible

La méthode compte plus que les réglages. Établissez une **baseline** documentée : version du noyau, pilote et firmware, modèle de carte, nombre de CPU, gouverneur de fréquence, affinité des IRQ, qdisc, buffers, MTU, nombre de flux et charge. Mesurez ensuite débit, latence médiane et p99, pertes, CPU (`%soft`, `%irq`, `%user`, `%sys`), retransmissions et erreurs. Changez **une seule variable**, mesurez le delta, puis décidez de conserver ou de revenir en arrière. Les moyennes sur un seul essai sont trompeuses : la queue de latence et la variance racontent souvent plus que la moyenne.

Les tests de charge doivent être représentatifs : `iperf3` pour le débit TCP, `wrk` ou un générateur HTTP pour les requêtes, `fio` pour le stockage, `netem` pour simuler latence, gigue et perte. Attention aux limites : un test sur `lo` ou `veth` mesure la pile TCP et l'application, pas la carte, les IRQ matérielles ni le PCIe. Un test loopback peut donner 40 Gb/s sans rien dire de la performance réseau réelle. Avec `netem`, précisez le sens et la distribution : appliquer 50 ms de latence des deux côtés donne 100 ms de RTT. `tc qdisc replace` doit être testé avec un plan de retour et des compteurs avant/après.

Les optimisations typiques se classent par goulot : CPU saturé sur un cœur pour les softirqs → RSS, files multiples, affinité, coalescence mesurée ; pertes dans l'anneau → ring buffer et vitesse de recouvrement ; débit plafonné sur un flux → BDP, buffers, algorithme de congestion ; latence sous charge → qdisc, bufferbloat, shaping ; handshakes coûteux → keep-alive, reprise TLS, HTTP/2 ou HTTP/3 ; table conntrack pleine → dimensionnement ou réduction du NAT. Aucune de ces actions n'est bonne dans l'absolu : chacune déplace un coût.

## 5. L'application

**Objectifs du chapitre**

- Cartographier le chemin de performance : NIC, IRQ, NAPI, qdisc, pile IP/TCP, socket, application.
- Lire les compteurs avant/après : `ethtool`, `ip -s link`, `/proc/interrupts`, `ss -ti`, `nstat`, `tc -s`.
- Connaître les réglages utiles (ring buffers, offloads, RPS/RFS/XPS, qdisc, buffers TCP, IRQ) et leurs risques.
- Mener un test de charge reproductible et distinguer bande passante, latence, pertes et CPU.

**Mise en pratique guidée**

- **9.5 Atelier : Profil de performance et test de charge reproductible** — comparer un débit et une latence avant/après un délai réseau et un réglage, avec des preuves.
  - Étapes : 9.5.1 Interpréter les mesures et éviter les faux positifs

## 6. La vérification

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
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

> **En production / hedge fund** : On part toujours d'une baseline documentée (kernel, driver, firmware, CPU, gouverneur, IRQ, qdisc, buffers) puis on change une seule variable en mesurant débit, p99, pertes et CPU. Les réglages sont versionnés avec un plan de rollback ; les buffers ne sont pas « poussés au maximum » et les offloads critiques ne sont pas désactivés sans mesurer le coût CPU. Les tests loopback servent à la logique, pas à conclure sur la performance NIC.
>
> **Erreur de débutant** : Copier une liste de `sysctl`, augmenter tous les buffers (bufferbloat), tester uniquement sur `lo`/`veth`, ou comparer des moyennes sur un seul essai. Désactiver un offload pour « voir les paquets » peut sature le CPU et créer la panne que l'on cherchait.
>
> **À savoir expliquer** : Comment on identifie un goulot (CPU, IRQ, ring, fenêtre, qdisc, disque, application), pourquoi un buffer plus grand n'est pas toujours meilleur, ce que sont RSS/RPS/XPS et les offloads, et comment le BDP et le congestion control déterminent le débit. Expliquez aussi les limites d'un test loopback ou `veth`.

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

## 9.5 Atelier : Profil de performance et test de charge reproductible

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
<!-- DETAIL:FIN -->
