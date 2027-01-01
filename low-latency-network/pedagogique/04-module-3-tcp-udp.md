# Module 3 — TCP/UDP et tuning socket

> [← Module 2](03-module-2-nic-pcie-irq.md) · [Index](README.md) · [Module 4 →](05-module-4-kernel-bypass.md)

## 📖 Leçon du jour

Un ordre de **30 octets** peut-il arriver avec **40 ms de retard** sur un réseau local ? Oui. Ce n'est pas une légende : c'est ce qui arrive quand **Nagle** et l'**ACK différé** se combinent mal. Dans ce module, tu vas apprendre à voir TCP et UDP non pas comme des sigles, mais comme des **contrats** avec un coût, et à régler les sockets sans créer de bufferbloat.

**Durée** : 4 h · **TP associé** : TP 3 (BDP et buffers).

---

## 🧩 1. Le problème : pourquoi TCP peut retarder un message minuscule

Imagine une application de trading qui envoie un ordre de 30 octets, puis attend la réponse du serveur pour continuer.

- **TCP** veut éviter d'envoyer des paquets minuscules : chaque paquet paie un en-tête IP/TCP de 40 octets et du travail CPU. C'est le rôle de **Nagle** : « j'attends d'avoir assez de données, ou un ACK de l'envoi précédent, avant d'envoyer ».
- De son côté, le receveur utilise souvent l'**ACK différé** : « je vais attendre un peu avant d'acquitter, ça peut me permettre d'acquitter deux segments d'un coup ».
- Résultat : l'émetteur attend un ACK pour envoyer son petit message, et le receveur attend un second segment pour envoyer l'ACK. Chacun attend l'autre → jusqu'à **~40 ms** sur certains stacks.

```mermaid
sequenceDiagram
    participant A as Émetteur (ordre 30 o)
    participant B as Receveur
    Note over A,B: connexion déjà établie
    A->>B: segment 1 (petit)
    Note over B: ACK différé : "j'attends le prochain segment"
    A->>A: Nagle : "j'ai un petit message,<br/>mais un ACK est en attente"
    Note over A: le message 2 reste dans le buffer
    Note over B: le timer d'ACK différé expire (~40 ms)
    B-->>A: ACK
    A->>B: segment 2 (part enfin !)
```

**La solution pour ce flux :** `TCP_NODELAY` désactive Nagle sur cette socket. Le petit message part immédiatement.

**Le compromis :** tu envoies plus de petits paquets, donc plus de travail réseau et CPU. Pour un flux bulk (gros transferts), Nagle est utile ; pour un ordre ou un acquittement applicatif, il est généralement nuisible.

> **Idée clé :** TCP n'est pas « lent » ou « rapide ». TCP fait un métier : fiabilité, ordre, congestion. Chaque option règle un compromis. `TCP_NODELAY` ne remplace ni le dimensionnement du BDP ni la correction du bufferbloat.

---

## 📜 2. TCP vs UDP : deux contrats, pas deux vitesses

| Critère | **TCP** — le recommandé avec accusé | **UDP** — la carte postale |
|---------|-------------------------------------|----------------------------|
| Connexion | handshake en 1 aller-retour, état par connexion | aucune |
| Fiabilité / ordre | garantis par le protocole | à la charge de l'application |
| Perte | retransmission automatique → **head-of-line blocking** | perte immédiate, détectée par numéro de séquence |
| Congestion | intégrée (CUBIC, BBR…) | absente par défaut : à toi de limiter |
| Diffusion | point-à-point, fan-out coûteux | **multicast** naturel |
| Complexité appli | faible | plus élevée : séquence, gaps, snapshot, A/B |
| Usage trading typique | **ordres** (fiabilité contractuelle) | **market data multicast** |

### Ce que « head-of-line blocking » veut dire

Une perte TCP bloque **tous les messages suivants** jusqu'à la retransmission, même s'ils sont déjà arrivés, parce que TCP doit livrer un flux **strictement ordonné**. Pour un flux de prix, cela veut dire qu'un paquet perdu peut retarder des prix plus récents déjà reçus.

En UDP multicast, le paquet perdu crée un **trou de séquence** : les messages suivants sont traités, l'application détecte le gap et récupère un snapshot ou un replay. On préfère alors perdre un prix que bloquer tous les suivants.

> **À retenir :** UDP n'est pas « plus rapide par magie ». Il est plus rapide parce qu'il **ne fournit pas** les garanties de TCP. Ce qu'il ne fait pas, ton application doit le faire.

![TCP et UDP : deux contrats de transport](diagrams/tcp-udp.svg)

---

## 🤝 3. Le coût caché du handshake et des connexions

### Établissement : un aller-retour avant le premier octet utile

```text
client                                   serveur
  | SYN (seq=x) ------------------------> |
  | <--------------------- SYN-ACK       |
  | ACK (seq=x+1) ----------------------> |
  | données ----------------------------> |  ← le premier message utile part ici
```

Sur un RTT de 80 µs, le handshake coûte **80 µs** avant de pouvoir envoyer quoi que ce soit. Sur un WAN à 25 ms, c'est 25 ms. Pour un flux d'ordres, on ne crée donc **jamais** une connexion au moment critique : on maintient une **pool de connexions déjà établies**, testées par heartbeat.

### Fermeture et `TIME_WAIT`

À la fermeture, `FIN` demande un aller-retour par direction et `TIME_WAIT` dure `2 × MSL` (souvent 60 s sous Linux). Un taux élevé de connexions courtes épuise les ports et remplit les tables. `tcp_tw_reuse` peut aider dans certains contextes, mais ce n'est pas une solution pour un flux de trading : **la persistance des sessions** est la vraie réponse.

### Files d'écoute

```bash
ss -lnt
```

Regarde `Recv-Q` (demandes en attente d'`accept`) et `Send-Q` (taille max de la file). Un `Recv-Q` proche de `Send-Q` signifie que l'application n'accepte pas assez vite ; les `SYN` suivants peuvent être perdus. Regarde aussi :

```bash
nstat -az | grep -E 'ListenOverflows|ListenDrops'
```

### Les états TCP à connaître

`LISTEN`, `SYN_SENT`, `SYN_RECV`, `ESTABLISHED`, puis à la fermeture `FIN_WAIT_1`, `FIN_WAIT_2`, `CLOSE_WAIT`, `LAST_ACK`, `CLOSING`, `TIME_WAIT`. `ss -tan` te montre l'état de chaque session. Un `CLOSE_WAIT` qui s'accumule signale souvent une application qui n'a pas appelé `close()`.

---

## 🚚 4. BDP, fenêtres et congestion : pourquoi « le lien est rapide mais le débit est bas »

### Le BDP, expliqué avec une route

```text
BDP = débit × RTT
```

C'est la quantité d'octets qu'il faut garder **en vol** pour remplir le lien. Si la fenêtre TCP est plus petite que le BDP, l'émetteur doit attendre un ACK avant d'envoyer la suite : le lien n'est jamais rempli.

| Chemin | Débit | RTT | BDP | Paquets de 1 448 o en vol |
|--------|------:|----:|----:|---------------------------:|
| Colocation | 10 Gbit/s | 80 µs | 100 000 o | ~70 |
| WAN | 1 Gbit/s | 25 ms | 3 125 000 o | ~2 160 |

### Le plafond des 64 Ko

Sans **window scaling** (RFC 7323), le champ fenêtre de TCP est limité à 65 535 octets. À 80 µs de RTT :

```text
débit max ≈ 65 535 × 8 / 80 µs ≈ 6,5 Gbit/s
```

Même avec un lien 10 G, tu ne dépasseras pas ~6,5 Gbit/s. Sur un WAN 1 Gbit/s à 25 ms, un `tcp_rmem` bloqué à 128 Ko plafonne à :

```text
128 000 × 8 / 0,025 s ≈ 41 Mbit/s
```

C'est le grand classique du « lien rapide, débit pourri ». Avant d'accuser le CPU, regarde `rwnd` et `cwnd`.

### Les deux fenêtres

| Fenêtre | Qui la fixe | Ce qu'elle limite |
|---------|-------------|-------------------|
| `cwnd` | l'émetteur (algorithme de congestion) | combien il accepte d'envoyer sans ACK |
| `rwnd` | le receveur (buffer socket) | combien il accepte de recevoir sans lire |

Débit utile ≈ `min(cwnd, rwnd) / RTT`, plafonné par le lien. Un `rwnd` fermé est un problème **côté receveur** ; un `cwnd` qui ne monte pas est un problème de **perte ou de congestion**.

### Les algorithmes de congestion

- **Loss-based (CUBIC, défaut Linux)** : augmente `cwnd` jusqu'à une perte, puis la réduit. Simple et éprouvé, mais il remplit les buffers pour sonder la capacité → bufferbloat et latence.
- **Model-based (BBR)** : estime le débit et le RTT minimal pour viser la bande passante sans remplir les files. Suppose un `minrtt` propre ; peut être agressif face à d'autres flux.
- **ECN / DCTCP** : signalent la congestion par marquage plutôt que par perte ; efficaces en datacenter si tout le chemin les supporte.

```bash
ss -tin
```

Dans la sortie, repère `cwnd`, `rwnd`, `rtt`, `minrtt`, `retrans`, `unacked`, `bytes_retrans`. Un `unacked` persistant et un `retrans` qui monte = perte ou fenêtre fermée.

### Bufferbloat : quand agrandir aggrave

Un buffer trop petit **ferme** `rwnd` et plafonne le débit. Un buffer trop grand **accumule** les paquets et ajoute de la latence de queue. Pour un flux de marché local, quelques dizaines de Ko suffisent souvent ; pour un WAN, il faut 2 × BDP ou plus, en gardant en tête que le buffer est **partagé** entre flux.

> `SO_RCVBUF` / `SO_SNDBUF` **désactivent l'autotuning** pour cette socket. À réserver aux flux dont le profil est parfaitement connu.

---

## ⚙️ 5. Les options socket qui changent la latence

| Option | Ce qu'elle fait | Coût / risque | Quand l'utiliser |
|--------|-----------------|---------------|------------------|
| `TCP_NODELAY` | désactive Nagle : envoi immédiat des petits messages | plus de paquets, plus de CPU | ordres, acquittements applicatifs |
| `TCP_QUICKACK` | ACK immédiat au lieu d'attendre | **transitoire** : à réarmer après certains événements | flux où l'ACK différé est suspecté |
| `SO_RCVBUF` / `SO_SNDBUF` | tailles de buffers socket | désactive l'autotuning ; trop grand = bufferbloat | flux au BDP connu et stable |
| `SO_BUSY_POLL` | polling kernel borné pour la réception | CPU, chaleur | cœur dédié, latence critique |
| `SO_TIMESTAMPING` | timestamps kernel ou matériels | support NIC, complexité | mesurer la latence réelle |
| `TCP_USER_TIMEOUT` | abandonne une connexion bloquée après un délai | peut couper une session lente mais valide | borner les sessions zombies |
| `SO_KEEPALIVE` | détecte une connexion morte | délais par défaut très longs (heures) | complément, pas remplacement d'un heartbeat |
| `MSG_ZEROCOPY` | évite une copie user→kernel à l'émission | gestion des buffers complexe | gros transferts, pas un ordre de 200 o |
| `SO_REUSEPORT` | plusieurs sockets sur le même port | sécurité et ordre à surveiller | plusieurs workers |
| `TCP_CONGESTION` | choisit l'algorithme par socket | comportement à valider sous charge | CUBIC vs BBR sur un profil connu |
| `TCP_NOTSENT_LOWAT` | borne les octets non envoyés | peut bloquer `send()` plus tôt | producteur rapide, latence d'émission |

### Trois options de plus, souvent utiles sur un flux d'ordres

- **`TCP_NODELAY`** : indispensable si tu envoies de petits messages et attends une réponse.
- **`TCP_NOTSENT_LOWAT`** : empêche qu'un producteur rapide ne remplisse `SO_SNDBUF` de messages périmés. Tu préfères bloquer plus tôt que d'envoyer avec 10 ms de retard.
- **`TCP_USER_TIMEOUT`** : évite qu'une session bloquée reste zombie pendant des minutes. À coupler avec un heartbeat applicatif.

---

## 🧱 6. Pacing, TSQ, zerocopy et offloads

### Pacing et TSQ : éviter les rafales

Quand TCP reçoit un ACK qui libère 200 Ko de fenêtre, il peut envoyer 200 Ko **d'un coup**. Cette rafale remplit le qdisc, le ring NIC et les buffers du switch, créant une file devant ton propre flux.

- **Pacing** : espace les envois pour reproduire le débit réel du lien. Linux le fait via BBR, `fq`/`fq_codel`, ou `SO_TXTIME` avec un qdisc approprié.
- **TSQ** (*TCP Small Queues*, `net.ipv4.tcp_limit_output_bytes`) : limite les octets d'une socket dans qdisc + driver. La contre-pression revient à l'application au lieu de s'accumuler dans le noyau.

### Zerocopy : utile pour le bulk, rarement pour l'ordre

Un `send()` classique copie les données de l'espace utilisateur vers le noyau. `MSG_ZEROCOPY` évite cette copie en épinglant les pages utilisateur jusqu'à la transmission. Mais :

- il faut recevoir les complétions via `MSG_ERRQUEUE` avant de réutiliser le buffer ;
- le coût de gestion dépasse souvent le gain pour un message de quelques centaines d'octets ;
- `sendfile` / `splice` évitent des copies pour des données déjà en page cache, pas pour un buffer utilisateur quelconque.

> **Règle pratique :** pour un ordre de 100–500 octets, oublie le zerocopy. Pour un snapshot de plusieurs Mo ou un replay, mesure le gain CPU et la latence de complétion.

### TSO / GSO / GRO / LRO : l'agrégation

| Mécanisme | Où | Ce qu'il fait |
|-----------|----|---------------|
| **TSO** | NIC (émission) | découpe un gros `skb` en segments MSS |
| **GSO** | noyau (émission) | segmentation logicielle ou préparation pour la NIC |
| **GRO** | noyau (réception) | agrège des segments reçus avant la pile |
| **LRO** | NIC (réception) | agrège dans le matériel, souvent réservé au trafic local |
| **Checksum offload** | NIC | calcule/vérifie le checksum |

Impact latence : **GRO** peut attendre qu'un lot soit prêt ou qu'un timer expire avant de livrer un petit paquet. Sur un flux de marché peu dense, ça se voit. Sur un flux bulk, désactiver les offloads coûte cher en CPU. Vérifie l'état réel :

```bash
ethtool -k eth0 | grep -E 'generic-receive-offload|tcp-segmentation-offload|generic-segmentation-offload'
```

Et n'oublie pas : **une capture `tcpdump` peut montrer des checksums faux** alors que la NIC les a validés. Ce n'est pas une corruption réseau.

### MTU et jumbo frames

Un MTU de 9 000 réduit le nombre de paquets et le CPU, mais :

- il doit être aligné **de bout en bout** (NIC, switch, route, VM) ;
- un paquet trop gros est fragmenté ou jeté ;
- la sérialisation d'une grosse trame ajoute de la latence en store-and-forward.

Teste le PMTU avec :

```bash
ping -M do -s 1472 <destination>   # 1472 + 28 = 1500, ne pas fragmenter
tracepath <destination>
```

---

## 📡 7. Timestamping : mesurer sans se mentir

`SO_TIMESTAMPING` permet de demander des timestamps :

- **logiciels** : réception/émission dans le noyau ;
- **matériels** : `SOF_TIMESTAMPING_RX_HARDWARE`, `TX_HARDWARE`, `RAW_HARDWARE` ;
- **conversion système** : `SYS_HARDWARE`.

Deux pièges majeurs :

1. **Les timestamps d'émission matériels arrivent asynchronement** via la file d'erreurs du socket (`recvmsg` avec `MSG_ERRQUEUE`). Si l'application ne la lit pas, elle perd les timestamps ou sature la file.
2. **Les domaines d'horloge diffèrent** : un timestamp matériel est dans l'horloge de la NIC (PHC), pas dans `CLOCK_MONOTONIC`. Sans conversion, tu obtiens des latences négatives ou absurdes.

```bash
ethtool -T eth0     # capacités hardware-transmit/receive, PHC index
```

Sans timestamp matériel, ton « temps de traitement » inclut le réveil, l'ordonnanceur et les copies. Tu mesures le noyau et l'application, pas le réseau.

---

## 🩺 8. Diagnostiquer un flux TCP qui déçoit

### Les commandes de lecture

```bash
ss -tin                            # cwnd, rwnd, rtt, retrans, unacked par socket
nstat -az                          # compteurs TCP détaillés (deltas)
ss -lnt                            # files d'écoute
tc -s qdisc show dev eth0          # files d'émission, drops, backlog
ethtool -S eth0 | grep -Ei 'drop|err|pause'   # côté NIC
ethtool -T eth0                    # timestamping
```

### Arbre de diagnostic

| Symptôme | Première hypothèse | Vérification |
|----------|--------------------|--------------|
| Débit plafonné, RTT stable | `rwnd` ou `cwnd` trop petit | `ss -tin` : `rwnd`, `cwnd` ; `rmem_max` |
| Débit plafonné, `retrans` élevé | perte, congestion, MTU | `ss -ti`, compteurs NIC, capture TCP ciblée |
| Petit message retardé ~40 ms | Nagle + ACK différé | activer `TCP_NODELAY`, vérifier `TCP_QUICKACK` |
| Latence qui monte après avoir augmenté les buffers | bufferbloat | `tc -s qdisc`, RTT sous charge |
| Reprise lente après inactivité | `tcp_slow_start_after_idle` remet `cwnd` à zéro | tester à `0` avec mesure |
| Timestamp absent ou incohérent | support matériel ou conversion | `ethtool -T`, lecture `MSG_ERRQUEUE`, domaine d'horloge |
| Capture montre des checksums faux | checksum offload | normal côté NIC, vérifier sur le receiver |

### Les paramètres globaux, avec prudence

| Paramètre | Effet | Précaution |
|-----------|-------|------------|
| `net.ipv4.tcp_slow_start_after_idle=0` | évite de repasser en slow start après inactivité | utile pour un flux intermittent ; à mesurer |
| `net.ipv4.tcp_no_metrics_save=1` | ne réutilise pas les métriques d'anciennes connexions | évite un `cwnd` hérité d'un incident ; coût : réapprentissage |
| `net.ipv4.tcp_autocorking=0` | évite de regrouper des envois déjà en queue | peut retarder un petit message ; à mesurer |
| `net.ipv4.tcp_limit_output_bytes` | TSQ : borne les octets en qdisc/driver | trop bas limite le débit mono-flux |
| `net.core.rmem_max` / `wmem_max` | plafond des buffers socket | nécessaire pour les grands BDP ; trop haut = bufferbloat |
| `net.ipv4.tcp_window_scaling=1` | fenêtre > 65 535 o | requis pour tout BDP > 64 Ko |
| `net.ipv4.tcp_sack=1` | acquittements sélectifs | laisse activé en général |
| `net.ipv4.tcp_ecn` | marquage ECN | uniquement si le chemin le supporte |

Tout changement global se fait via `/etc/sysctl.d/`, versionné, avec valeur avant/après et test A/B. Pas de `sysctl -w` perdu dans un terminal de production.

---

## 🧮 9. TP 3 — Calculer le BDP et dimensionner les buffers

### Deux chemins

| Chemin | Débit | RTT |
|--------|------:|----:|
| Colocation | 10 Gbit/s | 80 µs |
| WAN | 1 Gbit/s | 25 ms |

Calcul :

```text
colo : BDP = 10e9/8 × 80e-6 = 100 000 octets
       buffer de départ (2×) = 200 000 octets
       paquets de 1 448 o en vol ≈ 70

wan  : BDP = 1e9/8 × 25e-3 = 3 125 000 octets
       buffer de départ (2×) = 6 250 000 octets
       paquets de 1 448 o en vol ≈ 2 160
```

### Interprétation

- Un buffer de **2 × BDP** est un point de départ, pas une loi. Il doit être cohérent avec la fenêtre TCP et partagé entre les flux.
- Le buffer n'est qu'un étage : rings NIC, `net.core.rmem_max`, `tcp_rmem`, `tcp_wmem` et la fenêtre annoncée doivent être cohérents.
- Sur la colocation, un BDP de 100 000 octets dépasse déjà les 64 Ko : **window scaling obligatoire**.
- Pour un ordre de 200 octets, le BDP n'est pas la limite : le handshake, Nagle, le réveil et la queue d'émission le sont.

### À tester sur une machine de labo

```bash
# État actuel (lecture seule)
sysctl net.ipv4.tcp_rmem net.ipv4.tcp_wmem net.core.rmem_max net.core.wmem_max
sysctl net.ipv4.tcp_window_scaling net.ipv4.tcp_slow_start_after_idle
ss -tin

# Sous charge, comparer avec et sans TCP_NODELAY, puis avec un buffer borné.
# Une seule variable à la fois, même charge, même topologie, même durée.
```

---

## ⚠️ 10. Pièges classiques

- **« UDP est toujours plus rapide que TCP. »** UDP supprime des garanties ; si tu les réimplémentes mal, tu perds en latence **et** en fiabilité. Le bon choix dépend du contrat.
- **« J'augmente tous les buffers pour la latence. »** Tu crées du bufferbloat et tu masques la congestion.
- **« TCP_NODELAY règle tout. »** Il règle Nagle, pas le BDP, pas les pertes, pas le réveil.
- **« Un ACK par paquet est toujours meilleur. »** `TCP_QUICKACK` est transitoire et consomme du CPU ; mesure avant de généraliser.
- **« Mes timestamps sont dans la même horloge. »** Les timestamps matériels sont dans le domaine PHC : convertis-les vers `CLOCK_REALTIME` ou `CLOCK_MONOTONIC`.
- **« Le checksum est faux dans tcpdump. »** Vérifie le checksum offload avant de crier à la corruption.
- **« J'active GRO pour réduire le CPU. »** Sur un flux de petits messages peu denses, GRO peut retarder la livraison. Mesure le p99, pas seulement le CPU.

---

## 🧠 Quiz de sortie

1. Pourquoi un ordre de 30 octets peut-il attendre ~40 ms ? Quelle option le corrige, et quel est son coût ?
2. Pourquoi une perte TCP peut-elle retarder des messages déjà reçus ? Comment le multicast UDP traite-t-il ce problème ?
3. Un lien 10 Gbit/s a un RTT de 100 µs. Quel est le BDP ? Combien de segments de 1 448 octets ?
4. Pourquoi window scaling est-il nécessaire même en colocation ?
5. Quelle différence entre `cwnd` et `rwnd` ? Lequel regarder si le receveur est le goulot ?
6. Pourquoi `MSG_ZEROCOPY` est-il rarement utile pour un ordre de 200 octets ?
7. Que fait `TCP_NOTSENT_LOWAT` et quel est son risque ?
8. Pourquoi un timestamp matériel d'émission n'arrive-t-il pas dans le retour de `send()` ?

<details>
<summary>Voir les réponses</summary>

1. Nagle retient un petit message tant qu'un ACK est en attente ; l'ACK différé retarde cet ACK. `TCP_NODELAY` envoie immédiatement, au prix de plus de petits paquets et de plus de CPU.
2. TCP garantit un flux ordonné : un segment manquant bloque la livraison des suivants (head-of-line blocking). En UDP multicast, l'application détecte le numéro de séquence manquant, continue à traiter les suivants et récupère via snapshot/replay.
3. `BDP = 10e9/8 × 100e-6 = 125 000 octets`, soit environ 87 segments de 1 448 octets.
4. Parce qu'à 10 Gbit/s et 80–100 µs de RTT, le BDP dépasse 65 535 octets. Sans window scaling, la fenêtre plafonne le débit autour de 5–6,5 Gbit/s.
5. `cwnd` est la fenêtre de congestion de l'émetteur ; `rwnd` est la fenêtre annoncée par le receveur. Si le goulot est le receveur, regarde `rwnd` (et le buffer de réception).
6. Parce que le gain d'une copie est négligeable sur 200 octets, alors que la gestion des complétions, de l'épinglage et de la durée de vie des buffers ajoute du coût et de la latence.
7. Il limite le nombre d'octets non encore envoyés. Il borne la file d'émission et évite d'envoyer des messages périmés, mais peut bloquer `send()` plus tôt.
8. Parce que le matériel date le paquet au moment où il sort réellement ; le timestamp de complétion revient asynchronement via la file d'erreurs du socket (`MSG_ERRQUEUE`).

</details>

---

## ✅ Ce que tu sais faire maintenant

- Expliquer Nagle, l'ACK différé et `TCP_NODELAY` avec un exemple chiffré.
- Choisir entre TCP et UDP selon le contrat (ordres vs market data) et assumer les conséquences.
- Calculer un BDP, détecter un plafond de fenêtre et dimensionner un buffer sans bufferbloat.
- Choisir les bonnes options socket et les bons paramètres, avec leurs pièges.
- Lire `ss -tin`, `nstat`, `tc -s qdisc` et `ethtool -T` pour diagnostiquer un flux.

> **À retenir :** TCP et UDP sont deux **contrats**. Le tuning socket ne compense jamais une architecture inadaptée. Règle d'abord le BDP, le bufferbloat, Nagle et les pertes ; ensuite seulement, optimise les microsecondes.

---

[← Module 2](03-module-2-nic-pcie-irq.md) · [Index](README.md) · [Module 4 →](05-module-4-kernel-bypass.md)
