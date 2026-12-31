# 0 — Préliminaires : les bases réseau et kernel indispensables

> [← Index](README.md) · [Module 1 →](02-module-1-budget-latence.md)

## 📖 Leçon du jour

Avant de parler de vitesse, il faut comprendre **ce qui arrive à un paquet réseau** depuis la fibre jusqu'à ton programme. Ce chapitre est ton dictionnaire : pas besoin de tout mémoriser d'un coup, reviens-y quand un sigle te bloque (DMA, RSS, NAPI, NUMA, IOMMU…).

**Durée conseillée** : 1 h 30 à 2 h de lecture, plus 30 min de manipulation.

---

## 🛣️ Le trajet d'un paquet (P.1)

### L'analogie du prof : le colis et l'entrepôt

Imagine que tu commandes un colis sur internet :

- **La fibre / le câble** = le camion de livraison.
- **La carte réseau (NIC)** = le quai de déchargement.
- **Le PHY** = l'ouvrier qui transforme le camion en colis individuel (signaux → bits).
- **Le MAC** = le contrôleur qui vérifie l'étiquette (CRC, adresse MAC, filtres) et décide sur quel tapis envoyer le colis (hash RSS).
- **Le DMA** = un chariot autonome qui range le colis directement dans les rayonnages (la RAM), sans que l'employé (le CPU) porte quoi que ce soit.
- **Le ring** = un tapis roulant circulaire où chaque emplacement a une **fiche de dépôt (descripteur)** : « ici il y a un colis de tant d'octets, il est prêt ».
- **L'interruption (IRQ / MSI-X)** = la sonnette qui dit à l'employé : « hé, il y a du nouveau sur le tapis 3 ! ».
- **NAPI** = l'agent qui, après la première sonnette, **coupe la sonnette** et vide le tapis par lots pour ne pas être dérangé toutes les deux secondes.

**L'idée la plus importante du cours :** le colis est déjà rangé dans les rayonnages **avant** que l'employé ne soit prévenu. En informatique : **le paquet est écrit en RAM par la carte réseau avant que le noyau Linux ne sache qu'il existe.**

### Schéma Mermaid

```mermaid
flowchart TD
    F["Fibre<br/>signal optique / électrique"] --> PHY["PHY<br/>désérialise, corrige les erreurs"]
    PHY --> MAC["MAC<br/>CRC, filtres, hash RSS"]
    MAC --> DMA["Moteur DMA<br/>écrit la trame en RAM, sans le CPU"]
    DMA --> RING["Ring Rx + buffer<br/>descripteur mis à jour : paquet prêt"]
    RING -->|"MSI-X (interruption) ou polling"| NAPI["Pilote + NAPI<br/>softirq, sk_buff"]
    NAPI --> IP["Pile IP / TCP-UDP<br/>en-têtes, routage, ACK"]
    IP --> SOCK["Socket buffer<br/>données prêtes"]
    SOCK --> APP["recv() — application<br/>votre code voit le paquet"]
    style DMA fill:#e8f1fb,stroke:#14375f
    style RING fill:#e8f1fb,stroke:#14375f
    style NAPI fill:#e6f7f7,stroke:#0e7c86
    style IP fill:#e6f7f7,stroke:#0e7c86
```

![Trajet d'un paquet — de la fibre à l'application](diagrams/trajet-paquet.svg)

### 💡 Les 3 idées à retenir

1. **Le paquet est en mémoire avant que le CPU ne le sache.** La NIC écrit par DMA. Tout ce qui se passe avant l'interruption ou le polling fait déjà partie de la latence.
2. **Chaque flèche est une file d'attente potentielle.** Un ring plein, un softirq qui ne suit pas, un socket buffer gonflé : c'est là que se cache le p99 (le pire 1 % des cas).
3. **Le chemin n'est pas symétrique.** À l'émission, tu contrôles le moment (`send()`). À la réception, c'est le matériel et le noyau qui décident quand ton application voit le paquet.

### ⚠️ Piège classique

Croire que « le réseau est lent » sans se demander **où** le paquet attend, **qui** le retient et **combien de copies** il subit. Les 3 questions à poser systématiquement.

---

## 📖 Le vocabulaire en clair (P.2)

Ne lis pas ce tableau d'un bloc : sers-t'en comme d'un dictionnaire.

### Réseau et mesures

| Terme | Image simple | Définition précise | Piège fréquent |
|-------|-------------|-------------------|----------------|
| **Débit** | nombre de voitures par heure | événements ou octets par seconde | croire que débit élevé = latence faible |
| **Latence** | durée d'un trajet | temps entre un événement et son effet | ne pas dire *quelle* latence on mesure |
| **Jitter** | irrégularité du trajet | variation rapide de la latence | une moyenne stable peut cacher un gros jitter |
| **p99 / p99.9** | « le pire 1 % / 0,1 % » | seuil sous lequel tombent 99 % / 99,9 % des mesures | calculer un p99.9 sur 500 échantillons |
| **Trame** | le colis vu par Ethernet | unité de niveau 2 (L2) | confondre trame et paquet |
| **Paquet** | le colis vu par IP | unité de niveau 3 (L3) | oublier l'en-tête Ethernet dans les calculs |
| **MTU** | taille maximale du colis | MTU 1 500 → trames de 1 518 o (1 538 sur le fil) | oublier les 20 o de surcoût « fil » |
| **socket** | la boîte aux lettres de l'appli | couple d'adresses + ports | croire que c'est un objet matériel |
| **TCP** | recommandé avec accusé de réception | flux fiable, ordonné, retransmission | croire que TCP est « gratuit » |
| **UDP** | carte postale | datagramme sans garantie ni ordre | oublier que l'appli gère pertes et séquences |
| **BDP** | nombre de colis à faire tenir sur la route | `débit × RTT` | dimensionner un buffer sans regarder le BDP |

### Matériel et noyau

| Terme | Image simple | Définition précise | Piège fréquent |
|-------|-------------|-------------------|----------------|
| **NIC** | le quai de déchargement | PHY, MAC, DMA, queues, filtres, horloge | croire que c'est un simple convertisseur |
| **DMA** | chariot autonome vers la RAM | accès mémoire direct sans le CPU | oublier que le CPU ne voit rien sans synchronisation |
| **Descripteur** | fiche de dépôt (16–32 o) | décrit un buffer | confondre descripteur et buffer |
| **Ring** | tapis roulant circulaire | tableau circulaire de descripteurs, producteur/consommateur | croire que sa taille = sa latence |
| **IRQ / MSI-X** | sonnette associée à une file | signal matériel qui réveille un cœur | tout laisser sur le CPU 0 |
| **NAPI** | agent qui vide le tapis en boucle | après la 1re IRQ, polling borné du ring | ignorer `time_squeeze` |
| **Coalescing** | attendre quelques colis avant d'appeler | la NIC diffère son interruption pour regrouper | l'activer sur un flux critique |
| **RSS** | répartiteur par hash | la NIC choisit la file via un hash des en-têtes | croire qu'un flux unique utilise plusieurs cœurs |
| **RETA** | tableau d'affectation | table hash → n° de file dans la NIC | une table biaisée concentre les flux |
| **Poll mode** | guetter le tapis en continu | le thread regarde les descripteurs sans IRQ | oublier de dédier le cœur et la supervision |
| **NUMA** | deux entrepôts séparés | mémoire locale à un socket, distante via l'interco | NIC et buffers sur des nœuds différents |
| **IOMMU** | gardien des accès DMA | traduit et protège les adresses DMA | le désactiver « pour gagner » |
| **Hugepages** | pages de cahier plus grandes | 2 Mo ou 1 Go au lieu de 4 Ko | oublier de réserver au démarrage |
| **Kernel bypass** | livrer en direct sans centre de tri | traiter les paquets en espace utilisateur | oublier la perte de routage, pare-feu, observabilité |

---

## 🧮 Compter comme un réseau : débits, tailles, pps et latence (P.3)

### Les unités qui piègent tout le monde

En réseau, on compte en **bits** ; en mémoire, en **octets** (1 octet = 8 bits).

```
10 Gbit/s  ÷ 8  =  1,25 Go/s utiles au maximum
25 Gbit/s  ÷ 8  =  3,125 Go/s
100 Gbit/s ÷ 8  =  12,5 Go/s
```

Ce qui limite souvent, c'est le **nombre de paquets par seconde (pps)**, pas les bits : un petit paquet occupe presque autant de place sur le fil qu'un gros à cause des en-têtes et des espacements.

### Le coût d'un paquet sur le fil

```
trame Ethernet = en-tête L2 (14) + charge utile (46 à 1500) + FCS (4)
sur le fil     = préambule/SFD (8) + trame + IFG (12) = trame + 20 octets

petit paquet : charge utile 46  → trame 64   → 84 octets sur le fil
MTU 1500     : charge utile 1500 → trame 1518 → 1538 octets sur le fil
```

### Formule du débit en paquets

```
pps ≈ débit_en_bits_par_seconde / (8 × (taille_trame + 20))
```

| Lien | Trame 64 o | Trame 256 o | Trame 1 500 o |
|------|-----------:|------------:|--------------:|
| 10 Gbit/s | 14,88 Mpps | 4,53 Mpps | 0,81 Mpps |
| 25 Gbit/s | 37,20 Mpps | 11,33 Mpps | 2,03 Mpps |
| 100 Gbit/s | 148,81 Mpps | 45,32 Mpps | 8,13 Mpps |

**Exercice mental :** « 14 Mpps de trames de 1 500 octets » sur un lien 10 G ? Non : `14 × 10⁶ × 1520 × 8 ≈ 170 Gbit/s` sur le fil. Le « 100 G » du marketing ne tient que ~8 Mpps en gros paquets.

### Le BDP : tenir la route

```
BDP = débit × temps d'aller-retour (RTT)
exemple : 10 Gbit/s × 80 µs = 100 000 octets ≈ 70 segments de 1 448 o
```

- Fenêtre TCP plus petite que le BDP → le débit plafonne même si le lien est libre.
- Buffers beaucoup plus grands que le BDP → les paquets s'accumulent : c'est le **bufferbloat**.

### L'échelle des temps

| Événement | Ordre de grandeur |
|-----------|-------------------|
| Un cycle CPU à 3 GHz | 0,33 ns |
| Paquet de 64 o sur 10 Gbit/s | ~67 ns |
| Traversée d'un switch en colocation | centaines de ns à qq µs |
| DMA + écriture descripteur | centaines de ns à qq µs |
| Appel système `recv()` / `send()` | ~0,1 à 1 µs |
| IRQ + softirq + pile réseau | qq µs à dizaines de µs |
| Réveil d'un processus + changement de contexte | qq µs à ms selon la charge |
| Retransmission TCP (RTO min Linux) | ~200 ms |
| Nagle + ACK différé mal combinés | jusqu'à ~40 ms |
| Précision PTP matérielle | dizaines de ns à qq µs |

> **À retenir :** un budget en microsecondes se compare toujours à des **nanosecondes matérielles**. Une optimisation de code qui gagne 1 µs peut être annulée par une seule retransmission TCP ou une page non touchée.

---

## 🖧 La carte réseau, le DMA et le bus PCIe (P.4)

### La NIC est un pipeline, pas une prise

```mermaid
flowchart LR
    F["Fibre"] --> PHY["PHY<br/>signaux → bits"]
    PHY --> MAC["MAC<br/>trame, CRC, filtres"]
    MAC --> RSS["Moteur RSS<br/>hash → file"]
    RSS --> DMA["DMA<br/>écrit en RAM"]
    DMA --> BUF["Buffers<br/>en RAM"]
    DMA --> DESC["Descripteur<br/>dans le ring Rx"]
    DESC -->|"MSI-X ou polling"| CPU["CPU"]
    style DMA fill:#e8f1fb,stroke:#14375f
    style DESC fill:#e8f1fb,stroke:#14375f
```

**Comment lire le ring :**

1. Le pilote a préparé des buffers vides et rempli les descripteurs.
2. La NIC écrit la trame par DMA dans le prochain buffer, met à jour le descripteur (longueur, statut) et avance l'index « tête ».
3. Le CPU, après une IRQ ou en polling, lit les descripteurs jusqu'à la tête, traite et rend les descripteurs à la NIC (*refill*).
4. Si le CPU ne rend pas assez vite : le ring se remplit et la NIC **jette** les paquets suivants (drops matériels, souvent invisibles pour l'application).

### Deux tailles, deux rôles

- **Ring de descripteurs** : N fiches de 16–32 o → 4 096 entrées ≈ 64–128 Ko.
- **Buffers** : 4 096 × 2 Ko = 8 Mo.

> Un « ring de 4 096 » ne veut pas dire 4 096 octets. Demande toujours de quoi on parle.

**Compromis du dimensionnement :**

| Taille du ring | Avantage | Inconvénient |
|----------------|----------|--------------|
| Petit (512–1 024) | peu de paquets en attente → bonne latence | supporte mal les rafales → drops |
| Grand (4 096+) | absorbe les rafales | transforme un drop en **ms de latence cachée** (bufferbloat) |

### PCIe : le couloir entre la NIC et la RAM

| Lien PCIe | Débit utile approx. par direction |
|-----------|----------------------------------|
| Gen3 x8 | ~7,9 Go/s |
| Gen4 x8 | ~15,8 Go/s |
| Gen4 x16 | ~31,5 Go/s |
| Gen5 x4 | ~15,8 Go/s |

Un lien 100 Gbit/s demande 12,5 Go/s par direction → au moins Gen4 x8 ou Gen5 x4. Vérifie la vitesse **réellement négociée** (`LnkSta` dans `lspci -vv`), pas le maximum du connecteur. Un GPU ou du stockage bavard sur la même racine PCIe ajoute du jitter.

### NUMA : la NIC est attachée à un côté du serveur

Sur un serveur à deux sockets, chaque socket a ses propres canaux mémoire. La NIC est branchée sur le contrôleur PCIe d'**un** socket.

```bash
cat /sys/class/net/eth0/device/numa_node
numactl -H
lstopo --of console
```

Si la NIC est sur le nœud 0 et ton application sur le nœud 1, chaque accès mémoire traverse l'interconnexion : quelques dizaines de ns de plus par accès, et de la bande passante consommée pour rien.

> **Règle de conception :** une file, un cœur, un nœud NUMA.

### IOMMU : le gardien des accès DMA

L'IOMMU joue le rôle de la MMU pour les périphériques : il traduit les adresses fournies par la NIC vers les vraies adresses physiques et vérifie les droits.

- **Sécurité** : un périphérique ne peut pas lire ou écrire hors de la zone autorisée.
- **VFIO** : permet de donner une carte réseau à un processus utilisateur (base du kernel bypass).
- **Prix** : une traduction supplémentaire (cache IOTLB). Le mode `iommu=pt` réduit le coût mais retire une partie de la protection — ce n'est pas anodin.

> Une faute IOMMU dans `dmesg` est un bug de mapping ou une attaque, jamais « un détail de performance ».

---

## 🔀 Queues, RSS et IRQ (P.5)

### L'image du supermarché

Une NIC moderne a plusieurs **queues** (parfois 64, 128…). Chaque queue a sa propre **sonnette MSI-X**, associée à un cœur par le système. Pour répartir, la NIC calcule un **hash** sur les en-têtes (souvent le quadruplet IP source/destination + port source/destination) et utilise une table, la **RETA**, pour transformer ce hash en numéro de file.

```mermaid
flowchart TD
    P["Paquet entrant"] --> H["hash(IP src, IP dst, port src, port dst, protocole)"]
    H -->|"même résultat pour tous les paquets d'un même flux"| R["RETA : hash → numéro de file"]
    R --> F0["file 0 → IRQ 37 → cœur 0"]
    R --> F1["file 1 → IRQ 38 → cœur 1"]
    R --> F2["file 2 → IRQ 39 → cœur 2"]
    R --> F3["file 3 → IRQ 40 → cœur 3"]
```

**Conséquence capitale, souvent mal comprise :** RSS répartit des **flux**, pas des paquets d'un même flux. Un flux TCP/UDP unique reste sur la même file (donc le même cœur) tant que la RETA ne change pas.

> Huit queues ne donnent pas huit cœurs à un flux : elles donnent huit cœurs à huit flux.

### Les rôles des sigles voisins

| Mécanisme | Où il agit | En une phrase | Quand s'en servir |
|-----------|-----------|---------------|-------------------|
| **RSS** | NIC, matériel | hash matériel + RETA vers les files | par défaut sur NIC multi-queues |
| **RPS** | noyau | répartit les paquets d'une file vers d'autres cœurs | quand la NIC a trop peu de queues ; coûte un passage entre cœurs |
| **RFS** | noyau | envoie le flux vers le cœur qui l'a traité récemment | localité cache pour beaucoup de flux |
| **XPS** | émission | choisit la file Tx et le cœur selon le socket émetteur | aligner émission et nœud NUMA |
| **aRFS** | NIC + noyau | version matérielle de RFS | si la NIC et le pilote le supportent |
| **NAPI** | pilote/noyau | après la 1re IRQ, vide le ring par polling borné | toujours, pour éviter la tempête d'IRQ |
| **coalescing** | NIC | attend un délai ou N paquets avant l'IRQ | débit bulk ; à réduire sur un flux critique |
| **busy poll** | socket/noyau | le thread attend les paquets sans dormir | cœur dédié, latence critique |

Vérifie la répartition avec `grep eth0 /proc/interrupts` :

```
           CPU0       CPU1       CPU2       CPU3
 37:  1 200 000          0          0          0   PCI-MSI-edge      eth0-TxRx-0
 38:          0    150 000          0          0   PCI-MSI-edge      eth0-TxRx-1
 39:          0          0    120 000          0   PCI-MSI-edge      eth0-TxRx-2
 40:          0          0          0    110 000   PCI-MSI-edge      eth0-TxRx-3
```

Ici, la file 0 concentre 1,2 million de paquets sur le CPU 0 : la NIC a 4 files, mais le répartiteur amont ou l'affinité des IRQ concentre tout sur un cœur.

> **Piège :** `irqbalance` déplace périodiquement les IRQ pour équilibrer la charge. Sur un cœur critique, il peut défaire un placement soigneux en pleine session. Désactive-le pour les IRQ concernées ou exile-les explicitement.

### NAPI, coalescing et busy polling en trois images

- **Sans NAPI** : chaque paquet sonne à la porte → beaucoup d'IRQ, beaucoup de réveils, un CPU saturé pour rien.
- **Avec NAPI** : la 1re sonnette fait entrer l'agent ; il coupe la sonnette et vide le tapis en boucle jusqu'à un budget (`net.core.netdev_budget`, ~300 paquets) puis rend la sonnette. Si le tapis n'est pas vide quand le budget est épuisé, `time_squeeze` augmente.
- **Coalescing** : « je sonne quand j'ai 8 paquets ou après 50 µs ». Le débit et le CPU y gagnent, mais le premier paquet attend.
- **Busy polling** : le thread regarde lui-même le tapis en boucle pendant un temps borné. Latence excellente, mais un cœur est occupé même sans trafic.

---

## 🏛️ Le noyau : la douane et le centre de tri (P.6)

### Ce que le noyau fait pour toi

Quand tu utilises un socket classique, le noyau enchaîne pour chaque paquet : valider les en-têtes, chercher la route, appliquer les règles de pare-feu, tenir la connexion TCP (séquence, ACK, fenêtre, retransmission), copier les données dans le bon buffer, réveiller le processus.

```
chemin classique : plusieurs copies et plusieurs réveils

 NIC ──DMA──► buffer Rx ──copie──► sk_buff ──IP/TCP──► socket buffer ──copie──► buffer applicatif
```

Chaque copie coûte de la bande passante mémoire et du temps CPU ; chaque changement de contexte coûte des caches froids et un TLB à recharger.

### Les appels système et les réveils

- `recv()` bloquant : si aucune donnée n'est prête, le processus s'endort ; à l'arrivée d'un paquet, le noyau le réveille via l'ordonnanceur (qui peut retarder ou migrer).
- `recv()` avec `SO_BUSY_POLL` : le processus tourne dans le noyau en interrogeant la file pendant un temps borné, sans s'endormir.
- `send()` : copie dans le buffer du socket, passage par la discipline de file (`qdisc`) et le pilote, puis DMA. Sur TCP, le noyau peut attendre un ACK, segmenter selon MSS ou retarder à cause de Nagle.

### TCP et UDP, sans mythologie

- **TCP** = contrat de fiabilité : ordre, ACK, retransmission, contrôle de congestion. Ce confort se paie en état par connexion, en ACK, en fenêtres et en délais de récupération. Pour un ordre de trading, on le garde souvent, mais on prépare les connexions à l'avance et on désactive Nagle (`TCP_NODELAY`).
- **UDP** = carte postale : pas de connexion, pas de garantie, pas d'ordre. Parfait pour le market data multicast où l'application détecte un trou de séquence et récupère un snapshot. Ce n'est pas « plus rapide par magie » : c'est **moins de travail garanti par le transport**.

### Pourquoi le kernel bypass existe

Si le noyau coûte cher, pourquoi ne pas s'en passer ? Parce qu'il rend aussi des services : routage, pare-feu, TCP, sockets, comptabilité, sécurité, diagnostic. Le kernel bypass est donc un **choix d'architecture** : on gagne des microsecondes en échange de la responsabilité de ces services.

---

## 🧠 Mémoire : pages, TLB, hugepages et NUMA (P.7)

```
 adresse virtuelle                      table de pages                     adresse physique
 0x7f3a...  ──► [MMU] ──► PML4 → PUD → PMD → PTE ──►  DRAM (nœud 0 ou 1)
                  ▲
                  │
               [ TLB : cache des traductions récentes ]
```

- **Page** standard = 4 Ko ; **hugepage** = 2 Mo ou 1 Go.
- **TLB** : cache de traductions. Avec 512 entrées de 4 Ko → 2 Mo couverts ; avec 512 entrées de 2 Mo → 1 Go ; avec 512 entrées de 1 Go → 512 Go.
- **First-touch** : une page physique est attribuée au nœud NUMA du cœur qui la touche **la première fois**. Alloue et touche tes buffers depuis le thread qui les utilisera.
- `mlock` / `mlockall` empêchent le swap et le reclaim, mais ne choisissent pas le nœud NUMA.
- **Hugepages** : à réserver tôt (`vm.nr_hugepages` ou paramètres de boot `default_hugepagesz=1G hugepagesz=1G hugepages=8`), puis vérifier `/proc/meminfo` (`HugePages_Total`, `HugePages_Free`).

> Un défaut de page ou un *page walk* sur le chemin critique coûte des centaines à des milliers de cycles.

---

## ⚡ Le kernel bypass en une page (P.8)

| Chemin kernel (simple, observable, sécurisé) | Chemin bypass (rapide, à construire) |
|----------------------------------------------|--------------------------------------|
| NIC → DMA → ring → IRQ/NAPI → softirq → IP/TCP → socket → réveil → appli | NIC → DMA → ring → polling → application (votre boucle) |
| routage, pare-feu, TCP, outils inclus | pas de routage, pas de pare-feu, pas de TCP : à vous |

![Chemin classique vs kernel bypass](diagrams/chemin-bypass.svg)

### Les familles d'outils

| Approche | Image | Reste dans le kernel ? | TCP fourni ? | Effort | Quand y penser |
|----------|-------|------------------------|--------------|--------|----------------|
| **AF_XDP** | guichet spécial avec rings partagés | oui, via socket + XDP | non | moyen | compromis perf/intégration |
| **DPDK** | vous devenez le chauffeur : pilote poll-mode en espace utilisateur | non | non | très fort | débit et latence max, équipe dédiée |
| **RDMA / RoCE** | écrire directement dans la mémoire d'une autre machine | non (matériel dédié) | non (verbs) | très fort | cluster maîtrisé, réseau dédié |
| **Onload** | bibliothèque qui imite les sockets et court-circuite le kernel | partiellement | oui (API socket) | moyen | appli déjà en sockets |
| **eBPF / XDP** | videur programmable à l'entrée | oui, très tôt | non | moyen | filtrage, politique, redirection, observabilité |
| **io_uring** | guichet plus rapide, mais toujours dans le kernel | oui | oui | faible à moyen | I/O et requêtes, rarement un paquet critique |
| **VFIO** | donner les clés de la NIC à un processus, sous garde IOMMU | non | non | fort | base technique de DPDK ou VM passthrough |

**Le poll mode** (commun à DPDK et certaines configs AF_XDP) : plus d'interruption, un cœur dédié vérifie en boucle les descripteurs. On gagne la latence de réveil, on paie un cœur consommé en permanence et de la chaleur.

> **Ce qu'un ingénieur expérimenté retient :** le kernel bypass n'est pas « le réseau sans le noyau » : c'est un **déplacement de responsabilités** vers ton application. La bonne question n'est jamais « quel framework est le plus rapide ? » mais « quel budget de latence je dois tenir, avec quelles compétences, quelle observabilité et quel plan de secours ? ».

---

## 🔧 Lire les outils sans être expert (P.9)

| Commande | Question à laquelle elle répond | Ce qu'il faut regarder |
|----------|----------------------------------|------------------------|
| `ip -br link` | quelles interfaces, quel état ? | UP/DOWN, vitesse |
| `ip -s link` | combien d'erreurs et de drops ? | deltas de `RX/TX errors`, `dropped` |
| `ethtool eth0` | vitesse, duplex, lien ? | `Speed`, `Duplex`, `Link detected` |
| `ethtool -i eth0` | quel pilote, quel firmware ? | version à archiver |
| `ethtool -l eth0` | combien de queues ? | `Combined` actuel vs max |
| `ethtool -x eth0` | comment le hash est-il réparti ? | RETA, taille des files |
| `ethtool -g eth0` | quelle taille de ring ? | actuel vs max |
| `ethtool -c eth0` | quel coalescing ? | `rx-usecs`, `adaptive-rx` |
| `ethtool -S eth0` | compteurs du pilote | **deltas** de drops, misses, erreurs |
| `grep eth0 /proc/interrupts` | quelle file sur quel cœur ? | déséquilibre évident |
| `cat /proc/net/softnet_stat` | le noyau suit-il le débit ? | colonnes `dropped`, `time_squeeze` (hexadécimal) |
| `ss -tin` | état des sockets TCP | `cwnd`, `rtt`, `retrans`, `unacked` |
| `numactl -H` | topologie NUMA | nœuds, distances, mémoire libre |
| `cat /sys/class/net/eth0/device/numa_node` | nœud de la NIC | doit correspondre à tes buffers |
| `perf stat -e cycles,instructions,cache-misses` | où passe le CPU ? | ratios (IPC, misses), pas valeurs brutes |
| `tcpdump -i eth0 -c 100` | quels paquets circulent ? | aveugle sur un chemin bypass |

**Deux réflexes de lecture :**

1. **Lis des deltas, pas des valeurs absolues.** Un drop à 12 depuis le démarrage est bénin ; un drop qui passe de 12 à 12 500 en une minute est un incident.
2. **Corrèle toujours un compteur avec le débit et le CPU au même instant.** Un `time_squeeze` qui augmente pendant une rafale désigne un CPU qui ne vide pas le ring assez vite.

---

## 🛠️ Manipulation guidée — 30 minutes (P.10)

Sur une machine Linux de test (VM ou machine dédiée, **pas** de production) :

```bash
IF=eth0   # remplacez par le nom de votre interface (voir ip -br link)

# 1. Topologie matérielle
lscpu | head -30
lstopo --of console 2>/dev/null || echo "lstopo absent"
numactl -H
cat "/sys/class/net/$IF/device/numa_node" 2>/dev/null

# 2. Interface et pilote
ip -br link
ip -s link
ethtool "$IF" 2>/dev/null | head -20
ethtool -i "$IF" 2>/dev/null
ethtool -l "$IF" 2>/dev/null
ethtool -g "$IF" 2>/dev/null
ethtool -c "$IF" 2>/dev/null
ethtool -x "$IF" 2>/dev/null | head -20

# 3. Interruptions et noyau
grep -E "$IF|eth|mlx|ixgbe|ice" /proc/interrupts
cat /proc/net/softnet_stat
ss -tin state established | head -20

# 4. CPU et mémoire
cat /proc/meminfo | grep -i huge
cat /proc/cpuinfo | grep -m1 -E 'model name|flags' | cut -c1-160
```

**Questions à te poser après :**

1. Combien de queues la NIC expose-t-elle, et combien de cœurs ?
2. Sur quel cœur tombent les IRQ ? Y a-t-il un déséquilibre ?
3. La NIC est-elle sur le même nœud NUMA que ta mémoire ?
4. Le ring actuel est-il loin du maximum ? Le coalescing est-il activé ?
5. Les hugepages sont-elles réservées ? Combien, sur quel nœud ?
6. Si tu devais isoler un flux critique, quels cœurs réserverais-tu à l'IRQ, au polling, à l'appli et au système ?

---

## 🤔 Auto-évaluation (P.11–P.12)

Réponds sans regarder, puis vérifie.

1. Pourquoi un paquet est-il déjà en mémoire avant que le noyau ne le sache ?
2. Quelle est la différence entre un descripteur et un buffer ?
3. Que se passe-t-il si le CPU ne rend pas les descripteurs assez vite ?
4. Pourquoi un flux TCP unique n'utilise-t-il qu'un seul cœur même avec RSS ?
5. Que signifie `time_squeeze` dans `/proc/net/softnet_stat` ?
6. Pourquoi le coalescing peut-il améliorer le débit et dégrader le p99 ?
7. Combien d'octets utiles par seconde transporte un lien 25 Gbit/s ?
8. Combien de paquets par seconde de 64 octets tient un lien 10 Gbit/s ?
9. Que calcule le BDP, et pourquoi un buffer trop petit plafonne-t-il le débit TCP ?
10. Pourquoi le first-touch détermine-t-il le placement NUMA d'une page ?
11. Que supprime et que fait perdre un kernel bypass ?
12. Pourquoi l'IOMMU est-il indispensable au VFIO ?
13. Quel est le piège de `irqbalance` sur un flux critique ?
14. Pourquoi `tcpdump` est-il aveugle sur un chemin kernel bypass ?

<details>
<summary>Voir les réponses</summary>

1. La NIC écrit la trame par **DMA**, puis met à jour un descripteur et avance l'index ; le noyau ne l'apprend qu'à l'IRQ suivante ou lors de son polling.
2. Le **descripteur** est une petite fiche (16–32 o) qui décrit le buffer ; le **buffer** est la zone mémoire où la trame est écrite (souvent 2 Ko).
3. Le ring se remplit ; la NIC n'a plus de buffer libre et **jette** les paquets suivants (drops matériels : `rx_missed_errors`, `rx_no_buffer_count`…).
4. Le hash RSS se calcule sur le quadruplet du flux ; tous les paquets d'un même flux ont le même hash → même file → même cœur tant que la RETA ne change pas.
5. Le pilote a atteint son budget de polling (`netdev_budget`) sans vider le ring : le CPU n'absorbe pas le débit ou les rafales.
6. Le coalescing regroupe les interruptions (débit et CPU), mais retarde la notification du **premier** paquet du groupe → latence et p99 en hausse sur un flux peu dense.
7. `25 / 8 = 3,125 Go/s` = 3 125 000 000 octets utiles/s au maximum.
8. `10¹⁰ / (8 × 84) ≈ 14,88 Mpps` (84 = 64 o de trame + 20 o de surcoût sur le fil).
9. Le BDP = débit × RTT, la quantité d'octets « en vol » nécessaire pour remplir le lien. Si la fenêtre est plus petite, l'émetteur attend les ACK et le débit est plafonné.
10. La première écriture dans une page virtuelle attribue une page physique sur le nœud NUMA du cœur qui fait ce premier accès ; les accès suivants héritent de ce placement.
11. Il supprime interruptions, changements de contexte et copies mémoire ; il fait perdre la pile TCP, le routage, le pare-feu, `tcpdump` et les compteurs standards, et déplace l'exploitation et la sécurité vers l'application.
12. Parce que sans traduction IOMMU, un processus utilisateur qui pilote la NIC par DMA peut lire et écrire n'importe quelle adresse physique : ce serait un accès équivalent à root.
13. Il déplace périodiquement les IRQ pour équilibrer la charge et peut détruire un placement soigneux en pleine session : désactive-le pour les IRQ critiques ou exile-les explicitement.
14. Il capture les paquets qui traversent la pile réseau du noyau ; ceux qui sont traités en espace utilisateur par DPDK/AF_XDP ne passent pas par là.

</details>

---

## ✅ Ce que tu sais faire maintenant

- Décrire le trajet d'un paquet de la fibre jusqu'à `recv()`.
- Expliquer le rôle de la NIC, du DMA, du ring, du descripteur, du buffer, de RSS, des IRQ, de NAPI, de NUMA et de l'IOMMU.
- Calculer un pps théorique et un BDP.
- Lire les commandes de base (`ethtool`, `/proc/interrupts`, `ss`, `numactl`) et savoir quoi regarder.

> **À retenir (P.12) :**
> - Un paquet est écrit en RAM par la NIC **avant** toute intervention du CPU ; le trajet est une succession de files, et le p99 est souvent la somme de leurs attentes.
> - RSS répartit des **flux** entre des files et des cœurs ; un flux unique reste sur un cœur, avec une IRQ, un ring et un nœud NUMA.
> - Le noyau fournit des services coûteux (copies, réveils, TCP, routage, sécurité) ; le kernel bypass les échange contre de la latence, à condition de les reconstruire et de les superviser.
> - Trois questions : **où le paquet attend-il, qui le retient, combien de fois est-il copié ?**

---

[← Index](README.md) · [Module 1 →](02-module-1-budget-latence.md)
