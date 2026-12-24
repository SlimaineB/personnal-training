# Module 9 — Performance réseau, tuning et exploitation

> **Objectifs**
>
> - Cartographier le chemin de performance : NIC, IRQ, NAPI, qdisc, pile IP/TCP, socket, application.
> - Lire les compteurs avant/après : `ethtool`, `ip -s link`, `/proc/interrupts`, `ss -ti`, `nstat`, `tc -s`.
> - Connaître les réglages utiles (ring buffers, offloads, RPS/RFS/XPS, qdisc, buffers TCP, IRQ) et leurs risques.
> - Mener un test de charge reproductible et distinguer bande passante, latence, pertes et CPU.

**Durée** : 4 h · **Prérequis** : modules 5, 8 et notions de performance Linux · **Atelier inclus**.

## 9.0 Comprendre les concepts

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

## 9.2 Offloads, ring buffers, IRQ et multi-queue

Les **offloads** déléguent au matériel des opérations coûteuses : checksum (`rx`/`tx`), segmentation (`TSO`/`GSO` pour l'envoi, `GRO` pour la réception), `LRO` (à éviter souvent car il peut casser le forwarding), `RSS` (répartition des flux sur plusieurs files). `ethtool -k` montre l'état après négociation ; `ethtool -K` le modifie. En virtualisation, certains offloads sont émulés ou limités par le hyperviseur ; désactiver `GRO`/`LRO` est parfois nécessaire pour un routeur ou un bridge, au prix du CPU.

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

Ces réglages sont puissants mais fragiles : mesurez `%soft`, le débit et la latence ; ne désactivez pas `irqbalance` sans plan d'affinité. Pour les charges virtuelles, vérifiez aussi `ethtool -k` sur l'interface et les limites du hyperviseur (virtio-net, vhost-net, SR-IOV) avant d'accuser Linux invité.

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

## 9.4 DNS, TLS et couche applicative

Une part importante de la latence perçue vient du DNS, du TLS et des connexions répétées : cache DNS, connexions persistantes (`keep-alive`, HTTP/2), session TLS, `happy eyeballs` IPv4/IPv6, répartition géographique. Mesurez les phases avec `curl -w` (module 6) et `ss` (`rtt`), pas seulement le débit. Côté serveur, TLS ajoute du CPU (handshakes, chiffrement symétrique) ; `kTLS` ou les accélérateurs matériels peuvent aider, mais vérifiez la compatibilité. Les proxys et load balancers ajoutent des sauts, des timeouts et des files qu'il faut mesurer séparément (`X-Forwarded-For`, logs d'accès, `upstream_response_time`).

## 9.5 Atelier — Profil de performance et test de charge reproductible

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

Avec 20 ms de RTT aller-retour, le débit d'un seul flux dépend de la fenêtre TCP ; augmentez `tcp_rmem`/`tcp_wmem` dans les namespaces **uniquement pour l'expérience** et comparez. Documéntez la valeur avant/après et revenez aux réglages initiaux. Si `iperf3` est installé, refaites la mesure avec `iperf3 -s -B 10.40.0.1 -D` dans `perf-s` et `iperf3 -c 10.40.0.1 -t 10 -P 4` dans `perf-c`, puis arrêtez le démon (`pkill -f 'iperf3 -s'`).

4. **Charge CPU** : pendant un transfert, lancez `mpstat -P ALL 1 5`, `pidstat -r 1 3` (si installé) et `ss -ti` pour voir si le goulot est CPU, socket ou réseau. Sur une vraie NIC, relevez `ethtool -S` et `/proc/interrupts` avant/après ; sur un `veth`, les offloads matériels n'existent pas, expliquez-le dans le rapport.

5. **Nettoyage** :

```bash
kill $HPID 2>/dev/null || true
sudo ip netns del perf-c || true
sudo ip netns del perf-s || true
rm -rf /tmp/perf-www /tmp/perf-http.log
```

**Critères de réussite** : vous avez une mesure avant/après avec RTT, débit, compteurs et CPU ; vous savez expliquer pourquoi un test loopback surestime les performances et pourquoi un buffer plus grand n'améliore pas toujours la latence.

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
