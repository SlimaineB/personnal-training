# Annexe D : Formulaire et aide-mémoire

<!-- ESSENTIEL:DEBUT -->
## En bref

**Fichiers, montages, I/O** **Processus, services, privilèges**

## Parcours du chapitre

- D.1 Aide-mémoire des commandes
- D.2 Tableau des états TCP
- D.3 Signaux et arrêt des processus
- D.4 Modèle de ruleset nftables
- D.5 Arbre de diagnostic rapide
- D.6 Ordres de grandeur (à vérifier sur votre matériel)
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## D.1 Aide-mémoire des commandes

**Fichiers, montages, I/O**

```bash
df -h; df -i                       # espace par système de fichiers / inodes
du -xhd1 /var | sort -h            # tailles sans traverser les montages
lsof +L1                           # fichiers supprimés encore ouverts
findmnt --real                     # montages réels
lsblk -f; blkid                    # périphériques, UUID, filesystems
mount -a; findmnt /chemin          # tester fstab et vérifier
fallocate -l 1G f; truncate -s 1G g # alloué réellement / sparse
grep -E 'Dirty|Writeback' /proc/meminfo
iostat -xz 1 5; vmstat 1 5         # débit/latence disque, attente I/O
sysctl vm.dirty_ratio vm.dirty_background_ratio
```

**Processus, services, privilèges**

```bash
ps -eo pid,ppid,user,stat,etime,cmd --sort=start_time
systemctl status svc; systemctl show svc -p MainPID -p ControlGroup
journalctl -u svc --since '1 hour ago' --no-pager
journalctl -p err -b --no-pager
systemd-analyze verify /etc/systemd/system/svc.service
systemd-run --unit=lab --property=MemoryMax=64M /usr/bin/sleep 60
getent passwd user; id user; sudo -l -U user
getcap -r / 2>/dev/null; find / -xdev -perm -4000 2>/dev/null
cat /proc/PID/{cmdline,status,cgroup}; tr '\0' ' ' </proc/PID/cmdline
```

**Namespaces, réseau, routage**

```bash
ip -br link; ip -br addr; ip -s link
ip route show table all; ip route get 10.10.0.5; ip rule show
ip neigh; bridge link; bridge fdb show
ip netns add ns; ip netns exec ns ip -br addr; ip netns pids ns
ip link add veth-a type veth peer name veth-b
ip link set veth-a netns ns-a
ip link add br0 type bridge; ip link set veth-b master br0
sysctl net.ipv4.ip_forward net.ipv4.conf.all.rp_filter
ethtool -k eth0; ethtool -g eth0; ethtool -S eth0 | grep -E 'drop|err|miss'
grep -E 'eth0|ens|enp' /proc/interrupts
```

**TCP, DNS, TLS, HTTP**

```bash
ss -lntp; ss -tanp; ss -tinp; ss -s
ss -tn state time-wait; ss -tn state close-wait
sysctl net.core.somaxconn net.ipv4.tcp_max_syn_backlog
grep -E 'ListenOverflows|ListenDrops|TCPBacklogDrop' /proc/net/netstat
getent ahosts example.com; dig example.com A +noall +answer
dig +trace example.com; dig @1.1.1.1 example.com A
openssl s_client -connect example.com:443 -servername example.com -alpn h2 </dev/null
curl -v --max-time 10 https://example.com/ 2>&1 | head -60
curl -sS -o /dev/null -w 'dns=%{time_namelookup} tcp=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total}\n' https://example.com/
```

**Pare-feu, capture, performance**

```bash
nft list ruleset; nft -a list chain inet lab forward
nft -f /tmp/lab.nft; nft list table inet lab
conntrack -L 2>/dev/null | head; conntrack -S 2>/dev/null | head
timeout 20 tcpdump -i eth0 -nn -s 96 -w /tmp/cap.pcap 'host 10.0.0.5 and tcp port 443'
tcpdump -nn -tttt -r /tmp/cap.pcap
tshark -r /tmp/cap.pcap -Y 'tcp.analysis.retransmission'
mtr -rwzc 20 198.51.100.10; tracepath -n 198.51.100.10
tc -s qdisc show dev eth0; tc qdisc show dev eth0
strace -f -e trace=network -p PID 2>&1 | head -40
```

**Audit et incident**

```bash
auditctl -s; auditctl -l; ausearch -k identity --start today | tail -40
aureport --auth --summary
journalctl --disk-usage; journalctl -o json-pretty _PID=1234 | head
ls -l /var/log/journal 2>/dev/null || echo "journal volatile"
systemctl --failed --no-pager; last -a | head
ss -lntup; ps -eo pid,user,lstart,cmd --sort=start_time | tail -30
sha256sum preuve.log; date --iso-8601=seconds
```

## D.2 Tableau des états TCP

| État | Côté typique | Signification | Signal d'alerte |
|---|---|---|---|
| `LISTEN` | serveur | socket en écoute | `Recv-Q` proche du backlog, `ListenOverflows` |
| `SYN-SENT` | client | `SYN` envoyé, attend `SYN-ACK` | accumulation vers un backend = perte/route/filtre |
| `SYN-RECV` | serveur | `SYN` reçu, `SYN-ACK` envoyé | accumulation = backlog/saturation/flood |
| `ESTABLISHED` | client/serveur | connexion ouverte | `Recv-Q` plein = application lente ; `retrans` élevé |
| `FIN-WAIT-1/2` | actif | fermeture initiée, attend `FIN`/`ACK` | accumulation = pair ne ferme pas |
| `CLOSE-WAIT` | passif | pair a fermé, application n'a pas fermé | bug applicatif (pas de `close()`) |
| `LAST-ACK` | passif | `FIN` envoyé, attend `ACK` final | rare, temporaire |
| `TIME-WAIT` | actif | attente 2 × MSL | normal côté client ; volume élevé = connexions courtes |
| `CLOSED` | — | plus de socket | — |

## D.3 Signaux et arrêt des processus

| Signal | Effet | Usage |
|---|---|---|
| `SIGTERM` (15) | demande d'arrêt propre | défaut de `systemctl stop`, `kill` ; le service doit nettoyer et quitter |
| `SIGINT` (2) | interruption (Ctrl-C) | arrêt interactif ; souvent traité comme `SIGTERM` |
| `SIGHUP` (1) | terminal fermé / rechargement | selon le programme : recharger config ou terminer |
| `SIGKILL` (9) | arrêt immédiat, non interceptable | dernier recours ; pas de nettoyage, pas de flush |
| `SIGSTOP`/`SIGCONT` | suspendre/reprendre | debug, pas de confinement de sécurité |
| `SIGSEGV`/`SIGBUS` | faute mémoire | crash ; analyser core dump et logs |

Un service systemd correct gère `SIGTERM`, termine ses acceptations, vide ses files dans un délai (`TimeoutStopSec`), puis quitte avec un code 0 ou non nul selon la politique. Un `KillMode=` mal réglé ou un processus qui ignore `SIGTERM` mène à un `SIGKILL` après timeout : à éviter pour les bases de données et files persistantes.

## D.4 Modèle de ruleset nftables

```nft
table inet mon_service {
  set mes_reseaux { type ipv4_addr; flags interval; elements = { 10.0.0.0/8 } }

  chain input {
    type filter hook input priority filter; policy drop;
    iifname "lo" accept
    ct state established,related accept
    ct state invalid drop
    ip saddr @mes_reseaux tcp dport { 22, 443 } ct state new accept
    meta l4proto icmp accept
    counter comment "drops input"
  }

  chain forward {
    type filter hook forward priority filter; policy drop;
    counter comment "forward interdit par defaut"
  }

  chain output {
    type filter hook output priority filter; policy accept;
  }
}
```

Appliquer avec `nft -f fichier.nft`, vérifier `nft list ruleset`, conserver une sauvegarde et un retour arrière. En production, ne jamais charger un fichier contenant `flush ruleset` sans avoir identifié toutes les tables (Docker, Kubernetes, libvirt, fail2ban).

## D.5 Arbre de diagnostic rapide

```text
Le nom se résout-il ? (getent ahosts / dig)
├─ non → resolv.conf, nsswitch, DNS, cache, TTL, proxy
└─ oui
   Le paquet sort-il et revient-il ? (ip route get, tcpdump)
   ├─ non → route, forwarding, ARP/ND, rp_filter, MTU, nft drop, conntrack
   └─ oui
      La connexion TCP s'établit-elle ? (ss -tanp, tcpdump)
      ├─ non → SYN-SENT/SYN-RECV, backlog, RST vs drop, port, pare-feu
      └─ oui
         TLS est-il valide ? (openssl s_client, curl -v)
         ├─ non → SAN, chaîne, date, SNI, ALPN, magasin de confiance
         └─ oui
            HTTP répond-il correctement ? (curl -w, logs proxy/backend)
            ├─ non → code 4xx/5xx, timeouts, pool, application
            └─ oui → latence/charge : ss -ti, mpstat, iostat, nft compteurs
```

## D.6 Ordres de grandeur (à vérifier sur votre matériel)

| Élément | Ordre de grandeur | Remarque |
|---|---|---|
| RTT loopback | < 0,05 ms | ne représente pas une NIC réelle |
| RTT LAN | 0,1-1 ms | selon switch, virtualisation, charge |
| RTT inter-datacenter | 20-150 ms | dépend de la distance et du routage |
| Fenêtre TCP nécessaire (10 Gb/s, 10 ms) | ~12,5 Mo | `débit × RTT` |
| Table conntrack | 64 k-1 M entrées | selon RAM/`nf_conntrack_max` ; chaque entrée a un coût |
| MTU Ethernet | 1500 | jumbo 9000 si tout le chemin suit ; VXLAN ~1450 |
| `TIME_WAIT` | 60 s typique | 2 × MSL sur Linux ; normal côté client |
| Backlog par défaut | 4096 (`somaxconn`) | vérifier la valeur effective et la file applicative |
| MTU loopback | 65536 | pas de segmentation matérielle |
<!-- DETAIL:FIN -->
