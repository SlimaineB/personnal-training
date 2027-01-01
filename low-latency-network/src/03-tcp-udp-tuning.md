# Module 3 : TCP/UDP et tuning socket

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

TCP et UDP sont deux contrats de livraison :

- **TCP** = recommandé avec accusé de réception : fiable et ordonné, mais une perte bloque les messages suivants (*head-of-line blocking*).
- **UDP** = carte postale : pas de garantie, mais pas d'attente ; l'application gère les trous de séquence. C'est la norme du market data multicast.

Deux mécanismes expliquent la plupart des lenteurs « inexpliquées » :

- **Nagle + ACK différé** peuvent ajouter jusqu'à ~40 ms à un petit message → activez `TCP_NODELAY` sur un flux d'ordres.
- **BDP = débit × RTT** : la quantité d'octets à garder « en vol ». Sur 10 Gbit/s avec 80 µs de RTT, il faut 100 000 octets de fenêtre ; en dessous, le débit plafonne même si le lien est rapide.

![BDP : le débit multiplié par le RTT donne la quantité de données à garder en vol](assets/09-bdp.svg)

## 3. La construction mentale

![TCP, UDP, fenêtre et BDP](assets/diagrams/tcp-udp.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **3.1 Deux contrats différents : fiabilité contre fraîcheur**
- **3.2 BDP, fenêtres et contrôle de congestion**
- **3.3 Options socket : Nagle, ACK, pacing, TSQ et zerocopy**
- **3.4 Agrégation, segmentation et MTU : ce qui retarde les petits paquets**
- **3.5 Diagnostic et pièges fréquents**

## 4. Le mécanisme réel

<!-- CONCEPT:tcp-congestion -->

### 3.1 Deux contrats différents : fiabilité contre fraîcheur

**TCP** (Transmission Control Protocol) garantit un flux fiable et ordonné : établissement en trois messages (`SYN`, `SYN-ACK`, `ACK`), numéros de séquence, accusés de réception cumulatifs, retransmission en cas de perte, contrôle de congestion et de flux. Ce confort a un prix : une perte déclenche une retransmission après un délai qui se compte en millisecondes, et tant que le segment manquant n'est pas reçu, les suivants restent bloqués dans les buffers de réception même s'ils sont arrivés. C'est le **head-of-line blocking** (blocage en tête de file). Pour un flux d'ordres, ce comportement est généralement souhaitable : un ordre doit arriver, être acquitté et rester idempotent. **UDP** (User Datagram Protocol) supprime la connexion, les accusés et le contrôle de congestion : chaque datagramme est indépendant. Pour le market data multicast, c'est la norme, car la fraîcheur prime sur la complétude : mieux vaut détecter un **gap** (trou de séquence) et récupérer par snapshot ou rejeu que bloquer tout le flux derrière un paquet perdu.

Le choix dépend donc du **contrat** applicatif, pas d'une préférence technique. Un flux de prix peut accepter une perte visible mais bornée, à condition que l'application gère numéros de séquence, détection de trou, duplication et récupération. Un flux d'ordres préfère la fiabilité, mais celle-ci ne dispense pas de concevoir des messages idempotents et de prévoir les doublons en cas de retransmission applicative. Un transport fiable ne garantit pas non plus la **fraîcheur** : un message livré fidèlement peut arriver trop tard pour être exploitable.

La machine à états TCP a des conséquences directes sur la latence. Le handshake coûte un aller-retour, ce qui est inacceptable au moment critique : on maintient donc un **pool de connexions** déjà établies, dont on teste la santé en continu. `TCP_FASTOPEN` permet d'envoyer des données dans le `SYN`, mais le support des équipements intermédiaires est incertain. À la fermeture, `TIME_WAIT` dure traditionnellement `2 × MSL` (Maximum Segment Lifetime, durée de vie maximale d'un segment), souvent 60 secondes sous Linux, pour éviter qu'un ancien segment contamine une nouvelle connexion. Multiplier les connexions courtes épuise les ports et remplit les tables ; pour un flux de trading, la persistance est la bonne réponse.

Les files d'écoute méritent aussi un contrôle. `ss -lnt` affiche `Recv-Q` (demandes en attente d'acceptation) et `Send-Q` (taille maximale). Un `Recv-Q` proche de `Send-Q` signifie que l'application n'accepte pas assez vite, et les `SYN` suivants peuvent être perdus ; les compteurs `ListenOverflows` et `ListenDrops` de `nstat -az` le confirment. Réglez `net.core.somaxconn` et `net.ipv4.tcp_max_syn_backlog` de façon cohérente, mais surtout acceptez vite. Sur les sockets établies, `ss -tin` donne `cwnd`, `ssthresh`, `rtt`, `rttvar`, `minrtt`, `bytes_retrans`, `unacked` et `rwnd` ; ces chiffres permettent de distinguer une perte, un récepteur saturé et un délai réseau.

### 3.2 BDP, fenêtres et contrôle de congestion

Le **BDP** (Bandwidth-Delay Product, produit bande passante × délai) est la quantité de données qu'il faut avoir « en vol » pour remplir un lien : `BDP = débit × RTT`. Le **RTT** (Round-Trip Time, temps d'aller-retour) est mesuré par TCP et visible dans `ss -ti`. Le débit utile d'une connexion est borné par `min(cwnd, rwnd) / RTT`, où `cwnd` est la fenêtre de congestion gérée par l'émetteur et `rwnd` la fenêtre de réception annoncée par le destinataire. La capacité du lien plafonne le tout. Sur un lien 10 Gbit/s avec 80 µs de RTT, le BDP vaut 100 000 octets, soit environ 70 segments de 1 448 octets (la taille MSS, Maximum Segment Size, usuelle avec Ethernet). Sans **window scaling** (RFC 7323), la fenêtre TCP maximale est de 65 535 octets, ce qui plafonne le débit à `65 535 × 8 / 80 µs ≈ 6,5 Gbit/s` même avec un lien 10 Gbit/s.

Le piège se multiplie sur les longues distances. Pour un WAN à 1 Gbit/s et 25 ms de RTT, le BDP est de 3 125 000 octets, soit environ 2 160 segments de 1 448 octets. Si `tcp_rmem` laisse la fenêtre à 128 Ko, le débit plafonne à `128 000 × 8 / 25 ms ≈ 41 Mbit/s`. Le réflexe « le lien est rapide mais le débit est bas » commence donc par la vérification de `rwnd` et `cwnd`, pas par le CPU. Un buffer trop petit limite le débit ; un buffer trop grand ajoute de la latence de file et masque la congestion. Les réglages doivent être cohérents à tous les niveaux : rings NIC, `net.core.rmem_max`, `net.core.wmem_max`, `net.ipv4.tcp_rmem`, `net.ipv4.tcp_wmem`, `net.ipv4.tcp_mem`, et par socket `SO_RCVBUF`/`SO_SNDBUF`. Attention, le noyau double la valeur demandée par socket et impose un minimum, et positionner `SO_RCVBUF` désactive l'autotuning pour cette socket.

Les algorithmes de congestion changent le comportement sous charge. Les algorithmes **loss-based** comme CUBIC, défaut de nombreux systèmes Linux, augmentent `cwnd` jusqu'à une perte puis la réduisent : simples et éprouvés, ils remplissent les buffers pour sonder la capacité et ajoutent donc de la latence sur un réseau local sans perte. **BBR** (Bottleneck Bandwidth and Round-trip propagation time) estime le débit et le RTT minimal pour viser la bande passante sans maintenir de file ; il suppose un `minrtt` propre et peut se montrer agressif face à d'autres flux. **ECN** (Explicit Congestion Notification) et **DCTCP** (Data Center TCP) réagissent à un marquage plutôt qu'à une perte, mais exigent un support de bout en bout et des équipements compatibles. Enfin, on peut choisir l'algorithme par socket avec `TCP_CONGESTION` et limiter les octets non envoyés avec `TCP_NOTSENT_LOWAT` ; toute modification se valide sous charge réelle en regardant `rtt`, `retrans` et le p99, pas seulement le débit.

### 3.3 Options socket : Nagle, ACK, pacing, TSQ et zerocopy

L'algorithme de **Nagle** regroupe les petits envois tant qu'un accusé de réception n'est pas revenu ; le **delayed ACK** retarde l'accusé de réception de l'autre côté. Leur combinaison peut ajouter jusqu'à environ 40 ms à un petit message : c'est le piège classique du trader qui envoie un ordre minuscule et attend. `TCP_NODELAY` désactive Nagle : les petits messages partent immédiatement, au prix d'un plus grand nombre de paquets. C'est généralement le bon réglage pour un flux d'ordres et un acquittement, mais pas nécessairement pour un flux en gros volume où Nagle améliore l'efficacité. `TCP_QUICKACK` réduit l'attente d'acquittement, mais son effet est transitoire et doit être réarmé. `TCP_USER_TIMEOUT` borne le temps avant d'abandonner une connexion bloquée, retransmissions comprises, tandis que `SO_KEEPALIVE` détecte une connexion morte avec des délais par défaut de l'ordre de plusieurs heures et ne remplace pas un heartbeat applicatif.

Le **pacing** consiste à espacer les envois pour ne pas déverser d'un coup une fenêtre entière. Une rafale remplit le qdisc (file d'attente de discipline de sortie), le ring d'émission et les buffers des switches, créant une file pour son propre flux et pour les autres. Linux propose le pacing via BBR, les qdisc `fq` et `fq_codel`, ou `SO_TXTIME` avec un qdisc de type ETF ou taprio (Time-Sensitive Networking). Le piège est symétrique : un pacing trop lent ajoute de la latence, un pacing mal aligné sur le débit du lien crée des micro-rafales. Mesurez le p99 et la gigue, pas seulement le débit moyen.

**TSQ** (TCP Small Queues) limite les octets d'un socket en attente dans le qdisc et le pilote, via `net.ipv4.tcp_limit_output_bytes` (typiquement 1 Mo, valeurs plus basses sur un chemin de latence). Le noyau n'empile plus des mégaoctets au nom d'un seul flux : la contre-pression revient à l'application et la latence d'émission reste bornée. Pour un flux d'ordres, quelques dizaines de Ko sont souvent pertinents. Conséquence pratique : `send()` peut bloquer plus tôt, ce qui impose un mode non bloquant, `epoll` et un tampon applicatif dimensionné. `TCP_NOTSENT_LOWAT` applique la même idée au niveau socket en limitant les octets non encore envoyés.

Le **zerocopy** évite certaines copies entre espace utilisateur et espace noyau : `MSG_ZEROCOPY`, `sendfile` ou `splice` selon les cas. C'est utile pour de gros volumes, mais la gestion des buffers et des complétions est coûteuse et le gain est souvent nul ou négatif pour un ordre de 200 octets. De même, l'horodatage par `SO_TIMESTAMPING` permet de dater les paquets au plus près de la NIC (mode matériel) ou du noyau (mode logiciel). Sans lui, la mesure inclut le réveil, l'ordonnanceur et les copies, et on ne peut pas distinguer le réseau de l'application.

### 3.4 Agrégation, segmentation et MTU : ce qui retarde les petits paquets

**TSO** (TCP Segmentation Offload), **GSO** (Generic Segmentation Offload) et **GRO** (Generic Receive Offload) regroupent ou découpent des segments pour réduire le coût par paquet. **LRO** (Large Receive Offload) fait la même agrégation au niveau matériel. Le bénéfice est réel pour le débit CPU, mais l'effet secondaire est important sur un chemin de trading : un petit paquet peut être retardé par l'agrégation, et une capture peut montrer des paquets fusionnés qui ne ressemblent plus à ce qui circule sur le fil. Mesurez avec et sans, et désactivez sélectivement si le profil est composé de petits messages ou si l'horodatage matériel est utilisé.

Les **jumbo frames** (trames de plus grande taille, MTU 9 000 au lieu de 1 500) réduisent le nombre de paquets et le coût par octet. Elles exigent un MTU cohérent de bout en bout, y compris sur les switches, les VLAN et les overlays. Un MTU mal aligné provoque de la fragmentation, des paquets jetés ou des pertes silencieuses, notamment lorsqu'un en-tête d'encapsulation s'ajoute. Choisissez le MTU en fonction du plus petit paquet critique et de l'infrastructure réellement traversée, pas de la valeur maximale supportée par la NIC.

Enfin, les buffers de socket et les ring NIC ne sont pas indépendants. Un `rwnd` généreux sur un ring étroit, ou un ring large avec un `rwnd` fermé, déplace le goulot sans le supprimer. Dimensionnez l'ensemble à partir du BDP et du profil de trafic, puis vérifiez par la mesure : occupation des files, `unacked`, `rtt`, retransmissions et p99. Les valeurs par défaut sont un point de départ, pas une configuration.

### 3.5 Diagnostic et pièges fréquents

Les outils de diagnostic TCP se lisent par session et par delta. `ss -tin` montre l'état d'une socket : fenêtres, RTT, retransmissions et files. `nstat -az` expose les compteurs agrégés comme `TcpRetransSegs`, `TcpExtTCPTimeouts`, `TcpExtListenOverflows` ou `TcpExtTCPAbortOnTimeout`. `ss -tan` donne les états de la machine à états, utile pour repérer une accumulation de `TIME_WAIT` ou de `CLOSE_WAIT`. Un `cwnd` qui ne croît pas, des `unacked` persistants ou un `rwnd` proche de zéro orientent immédiatement le diagnostic. Attention : `ss` est un instantané, il ne remplace pas une série temporelle.

```bash
ss -tin
nstat -az | grep -E 'TcpRetrans|Listen|Abort'
sysctl net.ipv4.tcp_rmem net.ipv4.tcp_wmem net.core.rmem_max
```

Les pièges les plus fréquents : augmenter tous les buffers « pour la latence » et créer du bufferbloat ; oublier le window scaling ou laisser un `rwnd` trop petit sur un lien rapide et long ; croire que `TCP_NODELAY` remplace le dimensionnement du BDP ; activer `tcp_tw_reuse` comme solution à un flux de trading alors que la persistance des connexions est la vraie réponse ; confondre débit et fraîcheur ; ou mesurer sans vérifier que les rings NIC et les buffers de socket sont cohérents. Un dernier piège est de régler un paramètre noyau sans redémarrer l'application ou sans vérifier que la socket a bien hérité du réglage.

> **À retenir** : TCP échange fiabilité et ordre contre retransmission et blocage en tête de file ; UDP échange garantie contre fraîcheur et récupération applicative. Le BDP fixe les octets en vol et donc les fenêtres et buffers, tandis que `TCP_NODELAY`, le pacing, TSQ et l'horodatage matériel agissent sur des coûts différents. Dimensionnez avec le BDP, lisez `ss -tin` et `nstat`, et validez chaque réglage sous charge réelle.

## 5. L'application

**Objectifs du chapitre**

- Comprendre les coûts du stack TCP/UDP et les options qui influencent la latence.
- Dimensionner les buffers avec le produit bande passante × délai (BDP) et éviter les pièges de l'autotuning.
- Utiliser `TCP_NODELAY`, `SO_BUSY_POLL`, l'horodatage, le pacing et le zerocopy à bon escient.
- Réaliser le TP 3 : calculer le BDP et les buffers recommandés pour plusieurs chemins.

**Mise en pratique guidée**

- **3.2 TP 3 : Dimensionner le BDP et les buffers** — calculer le BDP, le buffer socket recommandé et le nombre de paquets en vol pour deux chemins.

## 6. La vérification

1. Pourquoi `TCP_NODELAY` est-il souvent activé pour les ordres ?
2. Qu'est-ce que le BDP, et comment dimensionne-t-il un buffer ?
3. Quel est le compromis du busy polling ?
4. Pourquoi le zerocopy n'est-il pas toujours plus rapide ?
5. Comment vérifier que l'horodatage matériel est réellement utilisé ?

> **À retenir**
> Le tuning socket est un compromis entre **latence, débit, mémoire et CPU**. Partez du BDP et du profil de messages, activez les options par socket, et validez chaque changement avec des mesures de queue et de tail latency.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre les coûts du stack TCP/UDP et les options qui influencent la latence.
> - Dimensionner les buffers avec le produit bande passante × délai (BDP) et éviter les pièges de l'autotuning.
> - Utiliser `TCP_NODELAY`, `SO_BUSY_POLL`, l'horodatage, le pacing et le zerocopy à bon escient.
> - Réaliser le TP 3 : calculer le BDP et les buffers recommandés pour plusieurs chemins.

**Durée** : 4 h · **Prérequis** : modules 1 et 2, TCP/IP · **TP associé** : TP 3.

## 3.0 Comprendre les concepts

### Vue d'ensemble

Vous connaissez TCP et UDP comme des protocoles abstraits. Ici, regardez-les comme des **contrats de transport**, chacun avec un coût de service :

- **TCP** = recommandé avec accusé de réception. L'émetteur garde une copie jusqu'au `ACK`, réémet si nécessaire et adapte son débit. Pour un ordre, cette fiabilité est souvent indispensable ; pour un flux de prix, une retransmission bloque les messages suivants (*head-of-line blocking*).
- **UDP** = carte postale. Pas d'`ACK`, pas de retransmission, pas d'ordre. Pour le market data multicast, c'est la norme : l'application détecte les trous de séquence et récupère un snapshot.

Trois mécanismes sont responsables de la plupart des « lenteurs inexpliquées » :

```text
  Nagle        : « j'attends que le camion soit plein » (regroupe les petits envois)
  ACK différé  : « je réponds quand j'ai le temps » (attend un second segment ou ~40 ms)
  ensemble     : petit message + ACK différé = jusqu'à ~40 ms d'attente

  BDP          : la route doit contenir assez de colis en vol
  débit × RTT  = 10 Gbit/s × 80 µs = 100 000 octets à garder « en transit »
```

![BDP : le débit multiplié par le RTT donne la quantité de données à garder en vol](assets/09-bdp.svg)

Le **BDP** explique pourquoi « le lien est 10 G mais le débit plafonne » : si la fenêtre TCP (`cwnd`/`rwnd`) est plus petite que le BDP, l'émetteur attend un `ACK` avant d'envoyer la suite. Ce module apprend à dimensionner cette fenêtre et à distinguer un problème de fenêtre, de perte, de Nagle ou de buffer.

### Prérequis et vocabulaire

**Prérequis** : modules 1 et 2, savoir lire `ss -tin`, un en-tête TCP (ports, séquence, ACK, flags) et un débit en Gbit/s.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| TCP | Flux fiable, ordonné, avec handshake, ACK et retransmission | Convient aux ordres, mais une perte bloque les messages suivants |
| UDP | Datagramme sans connexion ni garantie | Convient au market data multicast ; l'application gère pertes et séquence |
| `cwnd` / `rwnd` | Fenêtre de congestion (émetteur) / fenêtre de réception annoncée | Débit ≈ `min(cwnd, rwnd) / RTT` ; un petit `rwnd` plafonne le lien |
| BDP | `bande passante × RTT` : octets nécessaires « en vol » | Dimensionne buffers et fenêtres ; sans window scaling, plafond à 65 535 octets |
| Nagle / delayed ACK | Regroupe les petits envois / retarde l'ACK | Leur combinaison ajoute jusqu'à ~40 ms à un petit message |
| Pacing / TSQ | Espace les envois / borne les octets en attente dans qdisc+driver | Réduit les rafales et la latence de queue |
| Zerocopy | Évite une copie user/kernel pour certains envois | Utile pour les gros volumes, coûteux en gestion pour un ordre de 200 octets |
| TSO / GSO / GRO / LRO | Segmentation ou agrégation déléguée au matériel ou au logiciel | Améliore le débit CPU mais peut retarder un petit paquet ou fausser une capture |
| `SO_TIMESTAMPING` | Horodatage kernel ou matériel d'un paquet | Sans lui, on mesure le réveil et les copies, pas la ligne |

### Schéma : établissement puis données

```text
client                                       serveur
  | SYN  (seq=x) ----------------------------> |
  | <--------------------------- SYN-ACK      |
  | ACK  (seq=x+1) --------------------------> |
  |                                            |
  | données (seq, len) ----------------------> |  appliquées à une file
  | <--------------------------- ACK (cumul)   |
  | perte détectée par 3 dup ACK ou timeout    |
  | retransmission ---------------------------> |  head-of-line si non reçue
  |                                            |
  | FIN --------------------------------------> |
  | <--------------------------- ACK + FIN      |
  | ACK -> TIME_WAIT (2 x MSL)                 |
```

> **En production / hedge fund** : Pour les ordres, on garde TCP mais on prépare les connexions à l'avance (pool maintenue), on active `TCP_NODELAY`, on borne les files applicatives et on surveille `retrans`, `unacked` et `rtt` par session. Pour le market data, UDP multicast est la norme : la détection de gap et la récupération par snapshot/replay sont des exigences de contrat, pas des options.
>
> **Erreur de débutant** : Augmenter tous les buffers « pour la latence » sans mesurer : on crée du bufferbloat et on masque la congestion. À l'inverse, un buffer trop petit ferme `rwnd` et plafonne le débit.
>
> **À savoir expliquer** : Pourquoi un BDP de 100 000 octets à 10 Gbit/s et 80 µs ne suffit pas avec une fenêtre TCP de 64 Ko, et pourquoi `TCP_NODELAY` ne remplace pas le dimensionnement du BDP.

TCP garantit l'ordre et la fiabilité au prix de l'acquittement, de la retransmission, de la fenêtre et de la congestion. Pour un flux d'ordres, une retransmission peut coûter des millisecondes ; pour un flux de market data, une perte non détectée est pire qu'une perte détectée. UDP supprime la connexion et les acquittements, mais laisse à l'application la gestion des séquences, de la perte, de la duplication et de la sécurité. Le choix dépend du contrat : un ordre doit souvent être fiable et idempotent ; un flux de prix peut préférer l'UDP multicast avec récupération de gap.

Le **BDP** (*Bandwidth-Delay Product*) est la quantité de données « en vol » pour remplir un lien : `BDP = bande passante × RTT`. Sur un lien 10 Gbit/s avec 80 µs de RTT, le BDP est de 100 000 octets. Un buffer trop petit limite le débit ; un buffer trop grand ajoute de la latence de queue et masque la congestion. Le buffer socket n'est qu'une partie du chemin : rings NIC, `net.core.rmem_max`, `tcp_rmem`, `tcp_wmem` et la fenêtre TCP doivent être cohérents.

`TCP_NODELAY` désactive l'algorithme de Nagle : les petits messages partent immédiatement, au prix d'un plus grand nombre de paquets. Pour un ordre ou un acquittement, c'est généralement souhaitable ; pour un flux bulk, Nagle peut améliorer l'efficacité. `TCP_QUICKACK` réduit l'attente d'acquittement, mais son effet est transitoire. `TCP_USER_TIMEOUT` borne le temps avant abandon d'une connexion bloquée ; `SO_KEEPALIVE` détecte une connexion morte mais avec des délais longs.

Les options de **busy polling** (`SO_BUSY_POLL`) font attendre le kernel en polling sur le socket pendant un temps borné, ce qui réduit la latence de réveil au prix du CPU. Le **pacing** (`SO_TXTIME`, `tc`) espace les paquets pour éviter les rafales et la pression sur les files du switch. Le **zerocopy** (`MSG_ZEROCOPY`, `sendfile`, `splice`) évite certaines copies user/kernel, mais complique la gestion des buffers et n'est pas toujours plus rapide pour de petits messages.

L'**horodatage** (`SO_TIMESTAMPING`) permet de dater les paquets au plus près de la NIC (hardware) ou du kernel (software). Sans horodatage matériel, la mesure de latence inclut le réveil, l'ordonnanceur et les copies ; elle ne permet pas de distinguer le réseau de l'application. Activez-le sur les flux critiques et vérifiez que la NIC et le pilote le supportent.

**GRO/GSO/TSO** agrègent des segments pour réduire le coût par paquet ; ils peuvent ajouter de la latence et fausser la visibilité des petits messages. Sur un chemin de trading, mesurez avec et sans, et désactivez sélectivement si le profil de trafic est composé de petits messages. **Jumbo frames** réduisent le nombre de paquets mais exigent un MTU de bout en bout ; un MTU mal aligné provoque des fragmentations ou des drops silencieux.

### 3.0.1 Machine à états TCP et coûts de connexion

TCP est une machine à états par connexion (`ss -tan` affiche l'état) : `LISTEN`, `SYN_SENT`, `SYN_RECV`, `ESTABLISHED`, puis à la fermeture `FIN_WAIT_1`, `FIN_WAIT_2`, `CLOSE_WAIT`, `LAST_ACK`, `CLOSING`, `TIME_WAIT`. Conséquences pour la latence :

- **Établissement** : le handshake coûte un aller-retour (`SYN`, `SYN-ACK`, `ACK`). Avec `TCP_FASTOPEN`, les données peuvent partir dans le `SYN`, mais le support des middleboxes et de l'application est incertain. Pour un flux d'ordres, ne créez pas de connexion au moment critique : maintenez une pool de connexions déjà établies et testez leur santé en continu.
- **Fermeture** : `FIN` demande un aller-retour par direction ; `TIME_WAIT` dure `2×MSL` (souvent 60 s sous Linux) pour éviter qu'un ancien segment contamine une nouvelle connexion. Un taux élevé de connexions courtes épuise les ports et remplit les tables ; `tcp_tw_reuse` aide sous conditions mais n'est pas une solution pour un flux trading (préférez la persistance).
- **Files d'écoute** : `ss -lnt` montre `Recv-Q` (demandes en attente d'`accept`) et `Send-Q` (taille max). Un `Recv-Q` proche de `Send-Q` signifie que l'application n'accepte pas assez vite ; les `SYN` suivants peuvent être perdus (`ListenOverflows`/`ListenDrops` dans `nstat -az`). Réglez `net.core.somaxconn` et `net.ipv4.tcp_max_syn_backlog` en cohérence, mais surtout acceptez vite.
- **Défauts qui coûtent des RTT** : Nagle + delayed ACK se combinent mal (jusqu'à ~40 ms de retard sur un petit message si l'ACK précédent est retardé) ; `TCP_QUICKACK` est transitoire et doit être réarmé ; `TCP_USER_TIMEOUT` borne la durée d'une connexion bloquée (retransmissions comprises) ; `SO_KEEPALIVE` a des délais par défaut très longs (heures) et ne remplace pas un heartbeat applicatif.
- **Diagnostic** : `ss -tin` donne `cwnd`, `ssthresh`, `rtt`, `rttvar`, `minrtt`, `bytes_retrans`, `unacked`, `rwnd` ; `nstat -az` expose `TcpRetransSegs`, `TcpExtTCPTimeouts`, `TcpExtListenOverflows`, `TcpExtTCPAbortOnTimeout`. Un `cwnd` qui ne croît pas ou des `unacked` persistants indiquent une perte ou un `rwnd` fermé.

### 3.0.2 Congestion control, BDP et fenêtres

TCP ajuste `cwnd` et `rwnd` (fenêtre de réception annoncée par le pair). Le débit utile est borné par `min(cwnd, rwnd) / RTT`, plafonné par la capacité du lien : `BDP = débit × RTT`. Sur un lien 10 Gbit/s et 80 µs de RTT, `BDP = 100 000 octets` ; en MSS 1 448 octets, cela fait ~70 segments en vol. Sans **window scaling** (RFC 7323), la fenêtre maximale de 65 535 octets plafonne le débit à `65 535 × 8 / 80 µs ≈ 6,5 Gbit/s` même avec un lien 10 G. Pour un WAN 1 Gbit/s et 25 ms, `BDP = 3 125 000 octets`, soit ~2 160 segments de 1 448 octets ; laisser `tcp_rmem` à 128 Ko plafonne à `128 000 × 8 / 25 ms ≈ 41 Mbit/s`. C'est le piège classique : « le lien est rapide mais le débit est bas » se vérifie d'abord par `rwnd` et `cwnd`, pas par le CPU.

Les algorithmes de congestion diffèrent :

- **Loss-based** (CUBIC, défaut Linux) : augmente `cwnd` jusqu'à une perte, puis la réduit ; simple, éprouvé, mais remplit les buffers et dépend d'une perte pour sonder la capacité. Sur un réseau local sans perte, il monte jusqu'à saturer un buffer (bufferbloat) et ajoute de la latence.
- **Delay/model-based** (BBR, Vegas) : estime le débit et le RTT minimal pour viser la bande passante disponible sans remplir les files ; BBR suppose un `minrtt` propre et un réseau sans BDP incohérent, et peut être agressif en présence d'autres flux.
- **ECN/DCTCP** : utilise le marquage plutôt que la perte pour réagir ; utile en datacenter, mais dépend du support de bout en bout et des middleboxes.
- **Réglage par socket** : `TCP_CONGESTION` (par exemple `bbr` ou `cubic`), `TCP_NOTSENT_LOWAT`. Changez l'algorithme avec une charge réelle et regardez `rtt`, `retrans` et le p99, pas seulement le débit.

Buffers : `net.core.rmem_max`, `wmem_max`, `net.ipv4.tcp_rmem` (`min default max`), `tcp_wmem`, `tcp_mem` (pages, par moyenne/pression/max), et par socket `SO_RCVBUF`/`SO_SNDBUF` (le kernel double la valeur demandée et impose un minimum). Un buffer trop petit limite le débit (`rwnd` fermé) ; trop grand ajoute de la latence de file et masque la congestion. Pour un flux de marché, un buffer de quelques dizaines de Ko peut suffire si le débit et le taux d'arrivée sont maîtrisés ; pour un WAN, il faut 2×BDP ou plus, avec conscience du partage entre flux. `SO_RCVBUF`/`SO_SNDBUF` désactivent l'autotuning pour cette socket : à réserver aux flux dont le profil est connu.

### 3.0.3 Pacing, TSQ et tail latency

Le **pacing** espace les émissions pour ne pas envoyer une rafale de fenêtre entière d'un coup. Une rafale remplit le qdisc, le ring NIC et les buffers du switch, créant une queue pour le propre flux et pour les autres. Linux propose le pacing via BBR, `fq`/`fq_codel` (`tc qdisc`), `SO_TXTIME` avec un qdisc ETF/taprio (TSN). Contrepartie : un débit de pacing trop bas ajoute de la latence ; un pacing mal aligné sur le débit du lien crée des micro-rafales. Mesurez le p99 et la gigue, pas seulement le débit moyen.

**TSQ** (*TCP Small Queues*, `net.ipv4.tcp_limit_output_bytes`, typiquement 1 Mo, valeurs plus basses en latence) limite les octets d'un socket en attente dans qdisc + driver. Effet : le noyau n'empile pas des mégaoctets dans le qdisc au nom d'un seul flux ; la contre-pression revient à l'application et la latence d'émission reste bornée. Pour un flux d'ordres, une valeur plus basse (quelques dizaines de Ko) est souvent pertinente ; un `send()` peut alors bloquer plus tôt, ce qui doit être géré (non-bloquant, `epoll`, tampon applicatif). `TCP_NOTSENT_LOWAT` fait la même chose au niveau socket : il limite les octets non envoyés et évite qu'un producteur rapide ne remplisse `SO_SNDBUF`.

### 3.0.4 Zerocopy, sendfile, splice : où sont les copies

Un `send()` classique copie les données de l'espace utilisateur vers un `sk_buff`/page du kernel ; la NIC les lit ensuite par DMA. Pour de gros messages, ce coût mémoire est significatif. **`MSG_ZEROCOPY`** (avec `SO_ZEROCOPY`) évite la copie en épinglant les pages utilisateur (ou en les référençant) jusqu'à la transmission ; le noyau signale la libération via la file d'erreurs (`MSG_ERRQUEUE`, origine `SO_EE_ORIGIN_ZEROCOPY`, avec l'identifiant de complétion). Points d'attention : les buffers ne doivent pas être modifiés tant que la complétion n'est pas reçue ; le coût de gestion (file d'erreurs, épinglage) dépasse le gain pour de petits messages ; un début de socket peut échouer en `EAGAIN`/`ENOBUFS`. `sendfile`/`splice` évitent des copies pour des données déjà en cache/page cache (fichiers, pipes), pas pour un buffer utilisateur arbitraire. `TCP_ZEROCOPY_RECEIVE` permet une réception zéro-copie avec des contraintes d'alignement et de taille ; l'application doit gérer la durée de vie des pages.

Règle pratique : pour un ordre de quelques centaines d'octets, le zerocopy n'apporte rien et ajoute de la latence de gestion ; pour un flux bulk (replay, snapshot, gros fichiers), mesurez le gain CPU et la latence de complétion. Ne mélangez pas zerocopy et une modification immédiate du buffer, sous peine de corruption silencieuse.

### 3.0.5 Timestamping : logiciel, matériel, et pièges

`SO_TIMESTAMPING` expose plusieurs sources : réception logicielle (`SOF_TIMESTAMPING_RX_SOFTWARE`), émission logicielle (`TX_SOFTWARE`), matériel brut (`RX_HARDWARE`/`TX_HARDWARE` avec `SOF_TIMESTAMPING_RAW_HARDWARE`), et la conversion système (`SOF_TIMESTAMPING_SYS_HARDWARE`). Les timestamps d'émission matériels arrivent de manière asynchrone via la file d'erreurs du socket (`recvmsg` avec `MSG_ERRQUEUE` et `SCM_TIMESTAMPING`), pas dans le retour de `send()` : l'application doit lire cette file, sinon elle perd les timestamps ou sature une queue. Les timestamps de réception arrivent dans les `cmsg` du `recvmsg` (ou `recvmsg` avec `MSG_ERRQUEUE` selon la configuration). `SOF_TIMESTAMPING_OPT_ID` fournit un identifiant par paquet pour corréler émission et complétion ; `OPT_TSONLY` ne renvoie que le timestamp (moins de copies).

Vérifiez le support avec `ethtool -T <if>` : les capacités `hardware-transmit`, `hardware-receive`, `hardware-raw-clock` doivent être présentes, et le driver peut exiger `SIOCSHWTSTAMP`/`ethtool -T` pour activer le mode. Sans horloge matérielle, le timestamp logiciel inclut le réveil, la pile et les copies ; il mesure le chemin kernel/application, pas la ligne. Les timestamps matériels sont dans le domaine du PHC : convertissez-les vers `CLOCK_REALTIME` ou `CLOCK_MONOTONIC` avec les paires de conversion fournies par le kernel (`SO_TIMESTAMPING` avec `SYS_HARDWARE` ou `phc2sys`), et documentez le domaine. Un timestamp brut comparé à un `CLOCK_MONOTONIC` sans conversion produit des latences négatives ou des distributions absurdes. Surveillez aussi les compteurs de timestamps manqués (`tx_hwtstamp_skipped` ou équivalent selon le pilote) : un timestamp absent n'est pas un zéro, c'est une mesure perdue.

### 3.0.6 Offloads : TSO, GSO, GRO, LRO et checksums

- **TSO** : la NIC segmente un gros `skb` en segments de taille MSS, réduisant le coût CPU par octet. **GSO** fait la segmentation logicielle (ou la prépare) quand le matériel ne la fait pas ; **GRO** agrège les segments reçus avant la pile ; **LRO** agrège dans la NIC elle-même (souvent réservé au trafic local, car il casse le forwarding et la visibilité par paquet).
- Pour la **latence** : GRO retarde le paquet jusqu'à ce qu'un lot soit prêt ou qu'un timer expire ; un paquet de marché isolé peut attendre. Désactivez sélectivement GRO/TSO sur les queues critiques (`ethtool -K <if> gro off gso off tso off`), ou utilisez les réglages par queue si le pilote le permet. Vérifiez l'état réel avec `ethtool -k <if>` : les options peuvent être `[fixed]` ou refusées.
- Pour le **débit** : gardez les offloads actifs sur les flux bulk ; l'impact CPU est majeur.
- **Checksums** : le checksum offload décharge le CPU ; en capture (`tcpdump`), les checksums peuvent apparaître faux alors que la NIC les a validés. Ne concluez pas à une corruption réseau depuis une capture locale.
- **Jumbo/MTU** : un MTU 9 000 exige que tout le chemin (NIC, switch, route, VM) soit aligné ; un paquet trop gros est fragmenté ou jeté. `tracepath`/`ping -M do -s` testent le PMTU. Un MTU mal aligné produit des latences et pertes difficiles à diagnostiquer.
- **Test** : un benchmark loopback ou avec TSO/GRO actifs ne mesure pas la même chose qu'un chemin désactivé. Documentez l'état des offloads avec chaque résultat.

## 3.1 Options et pièges

| Option | Effet | Coût / risque |
|---|---|---|
| `TCP_NODELAY` | Envoi immédiat des petits messages | Plus de paquets, moins d'agrégation |
| `SO_RCVBUF` / `SO_SNDBUF` | Taille des buffers socket | Latence de queue si trop grand |
| `SO_BUSY_POLL` | Polling kernel borné | CPU, consommation, configuration |
| `SO_TIMESTAMPING` | Timestamps kernel/NIC | Support matériel, complexité |
| `TCP_USER_TIMEOUT` | Abandon plus rapide d'une connexion | Peut couper une connexion lente mais valide |
| `MSG_ZEROCOPY` | Réduit les copies d'émission | Gestion des buffers, gains variables |
| `SO_REUSEPORT` | Plusieurs sockets sur le même port | Répartition, sécurité, ordre |

Ne réglez pas `net.ipv4.tcp_low_latency` ou des paramètres obscurs sans mesure : beaucoup sont obsolètes ou ont des effets de bord. Préférez les options par socket pour les flux critiques et gardez les réglages globaux documentés. Testez chaque changement avec un profil de charge réaliste, pas avec un `ping`.

### 3.1.1 Sysctls et options, avec précautions

| Paramètre | Effet | Pourquoi / précaution |
|---|---|---|
| `tcp_slow_start_after_idle` | Remet `cwnd` à l'état initial après inactivité | À mettre à 0 pour un flux d'ordres intermittent, sinon chaque reprise repasse en slow start |
| `tcp_no_metrics_save` | Ne réutilise pas les métriques d'anciennes connexions | Évite un `cwnd`/`ssthresh` hérité d'un incident ; coût : réapprentissage de chaque connexion |
| `tcp_autocorking` | Regroupe les envois si des paquets sont déjà en queue | Peut retarder un petit message ; à mesurer, souvent à désactiver sur un flux critique |
| `tcp_nodelay` (socket `TCP_NODELAY`) | Désactive Nagle | Indispensable pour ordres/acquittements ; augmente le nombre de paquets |
| `tcp_notsent_lowat` / `TCP_NOTSENT_LOWAT` | Limite les octets non envoyés | Borne la file d'émission applicative ; peut bloquer `send()` plus tôt |
| `tcp_limit_output_bytes` (TSQ) | Limite les octets socket dans qdisc/driver | Réduit la latence de queue ; trop bas peut limiter le débit mono-flux |
| `tcp_sack`, `tcp_timestamps` | Sélection de blocs, RTT/PAWS | Laissez activés en général ; vérifiez la compatibilité avec les middleboxes |
| `tcp_ecn` | Marque/prend en compte ECN | Utile si le chemin le supporte ; un `tcp_ecn=2` mal maîtrisé peut créer des incompatibilités |
| `tcp_window_scaling` | Fenêtre > 65 535 octets | Requis au-delà de ~6 Gbit/s à faible RTT et pour tout BDP > 64 Ko |
| `tcp_fin_timeout`, `tcp_tw_reuse` | Fermeture et réutilisation `TIME_WAIT` | `tcp_tw_reuse` est contextuel (pas pour des connexions critiques) ; comprendre le risque de collision |
| `tcp_user_timeout` (socket) | Abandon d'une connexion après le temps écoulé | À coupler avec le heartbeat applicatif ; évite une connexion zombie |
| `netdev_max_backlog` | File d'entrée par CPU | Trop bas : drops en rafale ; trop haut : latence de file |
| `net.core.rmem_max` / `wmem_max` | Plafond des buffers socket | Nécessaire pour les gros BDP ; à élargir sans excès pour éviter le bufferbloat |
| `tcp_moderate_rcvbuf` | Autotuning de la fenêtre de réception | Laissez activé par défaut ; `SO_RCVBUF` le désactive pour la socket |
| `net.core.somaxconn` / `tcp_max_syn_backlog` | Files d'écoute `accept` / `SYN` | À dimensionner avec le rythme d'`accept()` ; un `Recv-Q` plein sur `ss -lnt` est le vrai symptôme |
| `tcp_congestion_control` | Algorithme de congestion par défaut | `cubic` ou `bbr` selon le chemin et le profil ; tester sous charge réelle, pas au ping |
| `net.core.default_qdisc` / `txqueuelen` | Discipline et longueur de la file d'émission | `fq_codel`/`fq` pour la latence ; un `txqueuelen` court baisse la latence de queue mais peut dropper les rafales |

Modifiez via `/etc/sysctl.d/` versionné (pas de `sysctl -w` perdu au reboot), documentez la valeur, et testez en dehors de la session de trading. Certains paramètres sont par namespace réseau : vérifiez dans le bon namespace (`sysctl -n` depuis le conteneur concerné).

Avant d'accuser le réseau, regardez le **coût mémoire des sockets** : `/proc/net/sockstat` donne par protocole le nombre de sockets `inuse`, les sockets `orphan`/`tw` et `mem` (en pages, somme des `sk_buff->truesize` de toutes les sockets). `ss -tm` détaille par socket le bloc `skmem:(r…,rb…,t…,tb…,f…,w…,o…,bl…,d…)` : `r`/`t` mémoire réellement allouée en réception/émission, `rb`/`tb` plafonds, `w` octets en attente dans la file d'émission, `bl` backlog de la socket, `d` drops avant démultiplexage. Une croissance de `mem` sans augmentation du nombre de sockets, ou un `Recv-Q` qui ne redescend pas, oriente vers une application qui lit trop lentement plutôt que vers une perte réseau.

### 3.1.2 Méthodologie de test et cas d'échec

**Méthode** : définir la métrique (débit utile, RTT, p99 applicatif, retransmissions) ; comparer avant/après sur une même topologie (MTU, offloads, kernel, charge, nombre de flux) ; trafic réaliste (tailles, intervalles, mix) ; mesurer aux deux extrémités avec `ss -tin`, `nstat -az`, `tc -s qdisc`, `ethtool -S` ; vérifier que la machine de test n'est pas le goulot ; répéter et comparer des distributions. Distinguez **débit**, **goodput** (hors retransmissions), **RTT** et **latence applicative**.

**Cas d'échec fréquents** :

- **Débit plafonné malgré un lien rapide** : `rwnd` trop petit (`rmem_max`/autotuning), `cwnd` limité par perte ou RTT, window scaling absent, CPU mono-cœur saturé ou MSS réduit par le MTU. `ss -tin` montre `rwnd`, `cwnd`, `bytes_retrans`.
- **Latence après augmentation des buffers** : bufferbloat dans qdisc, switch ou socket ; regardez `tc -s qdisc`, le switch et le RTT sous charge ; ajoutez pacing/AQM ou réduisez le buffer.
- **Petit message retardé de ~40 ms** : Nagle + delayed ACK ; activez `TCP_NODELAY`, vérifiez `TCP_QUICKACK`.
- **Reprise après inactivité lente** : `tcp_slow_start_after_idle` remet `cwnd` à zéro ; envisagez `0` et `tcp_no_metrics_save` (mesuré).
- **Timestamp absent ou incohérent** : vérifiez `ethtool -T`, la lecture de `MSG_ERRQUEUE`, la conversion PHC et les compteurs de timestamps manqués.
- **PMTU/blackhole ou drops en rafale avec CPU bas** : `tcp_mtu_probing`/MSS, mais écartez d'abord ring, backlog, coalescing et switch.

### 3.1.3 TCP ou UDP pour ordres et market data

| Critère | TCP | UDP / multicast |
|---|---|---|
| Fiabilité et ordre | Garantis par le protocole | À assurer par l'application (séquence, ACK/NACK, gap fill) |
| Perte | Retransmission automatique, mais head-of-line blocking | Perte immédiate, détection par numéro de séquence ; récupération maîtrisée |
| Établissement | Handshake 1 RTT, état, pool conseillée | Sans connexion ; adhésion multicast (`IP_ADD_MEMBERSHIP`, `SO_REUSEADDR`) |
| Diffusion multi-clients | Point-à-point, fan-out coûteux | Multicast naturel, fan-in à dimensionner |
| Latence en cas de perte | Une perte peut bloquer les messages suivants | Un gap peut être comblé par un flux de récupération/TCP sans bloquer les autres |
| Contrôle de congestion | Intégré (CUBIC/BBR) | Absent par défaut : à vous de limiter le débit d'émission |
| Complexité applicative | Faible | Plus élevée : séquence, arbitrage A/B, snapshot, récupération |
| Sécurité/pare-feu | Traversée NAT plus simple | Multicast souvent filtré, IGMP, TTL/TTL-scope, pas de chiffrement natif |

**Ordres** : TCP est le choix par défaut (fiabilité et ordre contractuels), avec idempotence et identifiant client pour gérer les doublons après retransmission : un ordre perdu ou réordonné coûte plus qu'une retransmission de quelques centaines de µs en local. Activez `TCP_NODELAY`, une pool de connexions, un TSO/GRO mesuré et un `TCP_USER_TIMEOUT` aligné sur le risque.

**Market data** : UDP multicast avec numéros de séquence et canal de récupération (snapshot + replay) est la norme pour la diffusion : pas de head-of-line blocking, fan-out natif. Prévoyez détection de gap, arbitrage A/B, récupération bornée et journalisation des gaps. Pour un flux point-à-point à faible volume et forte criticité, un TCP bien réglé ou un UDP avec acquittement applicatif peut être préférable. Ne supposez jamais que UDP n'a pas de perte : vérifiez drops et gaps applicatifs.

## 3.2 TP 3 : Dimensionner le BDP et les buffers

**Objectif** : calculer le BDP, le buffer socket recommandé et le nombre de paquets en vol pour deux chemins.

```python
from __future__ import annotations


paths = [
    {"name": "colo", "rtt_us": 80, "bandwidth_gbps": 10.0, "mtu": 1500},
    {"name": "wan", "rtt_us": 25_000, "bandwidth_gbps": 1.0, "mtu": 1500},
]
for path in paths:
    bdp_bytes = int(path["bandwidth_gbps"] * 1_000_000_000 / 8 * path["rtt_us"] / 1_000_000)
    buffer_bytes = bdp_bytes * 2
    packets = (bdp_bytes + path["mtu"] - 1) // path["mtu"]
    print(
        f"{path['name']}: bdp_bytes={bdp_bytes} buffer_bytes={buffer_bytes} "
        f"paquets_en_vol={packets}"
    )
```

**Travail demandé** :

1. Pourquoi un buffer de 2 × BDP est-il un point de départ et pas une règle absolue ? Que se passe-t-il si le buffer est partagé par plusieurs flux ?
2. Calculez le BDP pour un lien 25 Gbit/s avec 40 µs de RTT. Combien de paquets de 1500 octets sont en vol ?
3. Le débit est bon mais le p99 se dégrade après augmentation du buffer. Expliquez et proposez une mesure de queue.
4. Pour un flux d'ordres de 200 octets, quelles options activez-vous ? Justifiez `TCP_NODELAY`, le buffer et l'horodatage.
5. Pourquoi GRO/TSO peut-il fausser une mesure de latence applicative ? Comment le détecter ?

**Résultat attendu** : `colo: bdp_bytes=100000 buffer_bytes=200000 paquets_en_vol=67`, `wan: bdp_bytes=3125000 buffer_bytes=6250000 paquets_en_vol=2084`. Ces valeurs sont des ordres de grandeur ; vérifiez la configuration réelle du kernel et de la NIC.

### Lecture pas à pas du TP 3 et des réglages

| Étape / calcul | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `bdp_bytes = débit × RTT` | Convertit Gbit/s et µs en octets en vol | Colo : `100 000` octets ; WAN : `3 125 000` octets | Vérifiez les unités (bits vs octets, µs vs s) |
| `buffer_bytes = 2 × BDP` | Marge pour absorber rafale et mesures | Colo : `200 000` ; WAN : `6 250 000` | Un buffer partagé entre N flux divise la marge réelle |
| `packets = ceil(BDP / MTU)` | Estime les segments en vol | Colo : `67` ; WAN : `2084` | Un MSS inférieur au MTU (options TCP) augmente le nombre réel |
| `ss -tin` | Lit `rwnd`, `cwnd`, `retrans`, `unacked`, `rtt` | `cwnd` et `rwnd` compatibles avec le BDP | Un seul instantané ne prouve pas une tendance |
| `ethtool -T eth0` | Vérifie les capacités de timestamping | `hardware-transmit`/`receive` présents | Un timestamp logiciel n'est pas une mesure de ligne |
| `ethtool -K` / `ethtool -k` | Active ou relit TSO/GRO/GSO | État relu après écriture | Certains offloads sont `[fixed]` ou refusés |
| `nstat -az` | Compteurs TCP agrégés | `TcpRetransSegs` stable sous charge | Un compteur cumulé ne dit rien sans delta |

En incident réel : un « lien rapide mais débit faible » se diagnostique d'abord avec `ss -tin` (fenêtres, `rtt`, `retrans`) puis `ethtool -S` et `tc -s qdisc`. Si le p99 se dégrade après augmentation d'un buffer, comparez la profondeur de file et le RTT sous charge avant d'accuser le réseau. Les options par socket (`TCP_NODELAY`, `TCP_USER_TIMEOUT`, `SO_BUSY_POLL`) se testent sur un flux représentatif, jamais sur la production pendant une session.

### Dépannage

- **Débit plafonné malgré un lien rapide** : buffer trop petit, fenêtre TCP, pertes, ou RTT sous-estimé.
- **Latence qui explose après tuning** : buffer trop grand, queue dans le switch ou coalescing.
- **Horodatage absent** : la NIC ou le pilote ne supporte pas le timestamping matériel ; vérifiez `ethtool -T`.

## 3.3 Quiz

1. Pourquoi `TCP_NODELAY` est-il souvent activé pour les ordres ?
2. Qu'est-ce que le BDP, et comment dimensionne-t-il un buffer ?
3. Quel est le compromis du busy polling ?
4. Pourquoi le zerocopy n'est-il pas toujours plus rapide ?
5. Comment vérifier que l'horodatage matériel est réellement utilisé ?

> **À retenir**
> Le tuning socket est un compromis entre **latence, débit, mémoire et CPU**. Partez du BDP et du profil de messages, activez les options par socket, et validez chaque changement avec des mesures de queue et de tail latency.
<!-- DETAIL:FIN -->
