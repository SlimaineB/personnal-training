# Module 2 — NIC, PCIe, DMA, queues et interruptions

> [← Module 1](02-module-1-budget-latence.md) · [Index](README.md) · [Module 3 →](04-module-3-tcp-udp.md)

## 📖 Leçon du jour

Dans le module 1, tu as appris à **découper** une latence. Maintenant, on ouvre le premier étage : comment un paquet passe de la fibre à ton application, et pourquoi un serveur peut perdre des paquets **alors que son CPU est presque vide**.

**Durée** : 4 h · **TP associé** : TP 2 (audit RSS, IRQ et équilibrage).

---

## ❓ Le problème de départ : où va le paquet avant que ton code le voie ?

Tu écris une application qui attend un message de marché. Tu penses que le chemin est :

```text
message → socket → ton code
```

En réalité, il y a une **usine** entre les deux :

```text
fibre → PHY → MAC → DMA → RAM → ring → IRQ/polling → pilote → pile IP/TCP/UDP → socket → ton code
```

Et cette usine travaille en grande partie **sans le CPU**. C'est exactement ce qui la rend rapide… et ce qui rend les pannes difficiles à voir : quand un paquet est perdu dans l'usine, ton `recv()` ne reçoit **aucune erreur**. Il attend simplement.

> **L'analogie de l'entrepôt :** la NIC est un quai de déchargement automatisé. Le DMA est un chariot qui range les colis directement dans les rayonnages (la RAM), sans que l'employé (le CPU) porte quoi que ce soit. Le ring est un tapis roulant avec des fiches de dépôt (descripteurs). L'IRQ est la sonnette qui prévient l'employé. Et NAPI est l'agent qui, après la première sonnette, coupe la sonnette et vide le tapis par lots.

**La question à poser devant chaque réglage de ce module :** qui traite ce flux, sur quel cœur, via quelle file, sur quel nœud NUMA, et comment le saurai-je si ça dérape ?

---

## 🔧 1. La NIC est un pipeline, pas une prise

### Étape par étape

| Étape | Ce qui se passe | Ce que ça change pour toi |
|-------|-----------------|---------------------------|
| **Fibre / câble** | signal optique ou électrique | délai de propagation incompressible |
| **PHY** | désérialise, corrige les erreurs (FEC), reconstruit les bits | sur 25 Gbit/s, une trame de 64 o dure ~27 ns sur le fil |
| **MAC** | vérifie CRC, filtre MAC/VLAN, découpe les trames | une trame corrompue est jetée **avant** le CPU |
| **Parser + RSS** | lit les en-têtes, calcule un hash, choisit une file | un flux reste collé à une file, donc à un cœur |
| **DMA** | écrit la trame dans un buffer en RAM | le CPU ne voit rien tant que le descripteur n'est pas signalé |
| **Ring Rx** | descripteur mis à jour : longueur, statut, paquet prêt | si le ring est plein → drop matériel silencieux |
| **IRQ MSI-X ou polling** | réveille un cœur, ou le polling découvre le paquet | une IRQ mal placée = un cœur saturé |
| **NAPI + pile** | `sk_buff`, IP, TCP/UDP, socket buffer | copies, validation, routage, acquires |
| **`recv()`** | ton application lit enfin les octets | le réveil de ton thread peut ajouter des µs à des ms |

### Le détail qui compte : deux étapes distinctes

1. **Le DMA écrit la trame** dans un buffer et **met à jour le descripteur**.
2. **Plus tard**, la NIC envoie l'IRQ (ou le CPU découvre le descripteur en polling).

Entre ces deux moments, le paquet est **déjà en RAM** mais le CPU ne le sait pas encore. C'est pour ça qu'on dit que « le paquet arrive avant le CPU ».

```mermaid
flowchart LR
    F["Fibre"] --> PHY["PHY<br/>bits + FEC"]
    PHY --> MAC["MAC<br/>CRC + filtres"]
    MAC --> P["Parser RSS<br/>hash 4-tuple"]
    P --> Q["File Rx choisie<br/>via RETA"]
    Q --> D["DMA<br/>écrit la trame en RAM"]
    D --> B["Buffer 2 Ko<br/>+ descripteur"]
    B --> N{"IRQ ou polling ?"}
    N -->|"MSI-X"| I["Cœur dédié<br/>NAPI softirq"]
    N -->|"poll mode"| PO["Thread applicatif<br/>lit le descripteur"]
    I --> S["Pile IP / TCP-UDP<br/>socket buffer"]
    PO --> A["Application"]
    S --> A
    style D fill:#e8f1fb,stroke:#14375f
    style B fill:#e8f1fb,stroke:#14375f
    style A fill:#e6f7f7,stroke:#0e7c86
```

---

## 🎯 2. Descripteurs, rings et buffers : ne pas confondre

### Les deux objets

| Objet | Taille typique | Rôle | Analogie |
|--------|---------------:|------|----------|
| **Descripteur** | 16 à 32 octets | dit *où* est le paquet, *combien* d'octets, *quel statut* | la fiche de dépôt |
| **Buffer** | 2 Ko (parfois 4 Ko) | contient réellement les octets de la trame | le casier de stockage |
| **Ring** | 512 à 4 096 entrées | tableau circulaire de descripteurs | le tapis roulant |

Un ring de 4 096 entrées ne fait donc pas 4 096 octets : c'est **4 096 fiches**, soit ~64 à 128 Ko, plus les buffers associés (≈ 8 Mo pour 4 096 × 2 Ko).

### La mécanique producteur / consommateur

```text
        queue (ce que le CPU a rendu)        tête (ce que la NIC a écrit)
                 │                                      │
                 ▼                                      ▼
   ┌──────┬──────┬──────┬──────┬──────┬──────┬──────┬──────┐
   │ desc │ desc │ desc │ desc │ desc │ desc │ desc │ desc │  ring circulaire
   └──────┴──────┴──────┴──────┴──────┴──────┴──────┴──────┘
      libre  libre  prêt   prêt   prêt   prêt   libre  libre
```

1. Le pilote remplit des descripteurs avec des buffers **vides** et les donne à la NIC.
2. La NIC écrit la trame par DMA dans le prochain buffer, met à jour le descripteur et avance la **tête**.
3. Le CPU (IRQ ou polling) consomme les descripteurs jusqu'à la tête, traite les paquets, puis rend les descripteurs à la NIC : c'est le **refill**.
4. Si le CPU ne rend pas les fiches assez vite, la NIC n'a plus de buffer : elle **jette** les paquets suivants.

![Ring Rx : descripteurs, tête, queue et buffers](diagrams/ring-rx.svg)

### Calcul de dimensionnement : la marge avant le drop

Prenons un ring de 4 096 buffers de 2 Ko = **8 Mo**. La NIC reçoit 1,25 Go/s (10 Gbit/s) et ton application n'absorbe que 1,0 Go/s.

```text
vitesse de remplissage du ring = 1,25 − 1,0 = 0,25 Go/s
temps avant saturation          = 8 Mo / 0,25 Go/s ≈ 32 ms
```

Tu as donc **32 ms de marge** avant le premier drop. Sur un lien 25 Gbit/s (3,125 Go/s) avec le même traitement :

```text
(3,125 − 1,0) Go/s → 8 Mo / 2,125 Go/s ≈ 3,8 ms de marge seulement
```

Avec un ring de 512 entrées (1 Mo), la marge est **8 fois plus faible**. C'est pour ça qu'un ring trop petit provoque des drops en rafale, même si le débit moyen semble tenu.

### Le compromis du ring

| Taille du ring | Avantage | Inconvénient |
|----------------|----------|--------------|
| Petit (512–1 024) | les paquets attendent peu → latence faible | supporte mal les rafales → drops |
| Grand (2 048–4 096) | absorbe les rafales | transforme un drop en **millisecondes de latence cachée** |

> **Idée clé :** un grand ring n'est pas « plus rapide ». C'est un **réservoir** : il échange des drops contre de l'attente. La bonne taille est celle qui absorbe la rafale sans stocker des paquets déjà périmés.

---

## 🧭 3. RSS, RPS, RFS, XPS : qui choisit la file et le cœur ?

### RSS : le répartiteur matériel

La NIC calcule un **hash** sur les en-têtes (souvent le quadruplet IP source/destination + port source/destination, parfois complété par le protocole). Ce hash indexe une table, la **RETA** (*RSS Redirection Table*), qui donne le numéro de file.

```mermaid
flowchart TD
    P["Paquets entrants"] --> H["Hash Toeplitz<br/>(IP src, IP dst, port src, port dst)"]
    H --> R["RETA : hash → numéro de file"]
    R --> F0["File 0 → IRQ 37 → cœur 0"]
    R --> F1["File 1 → IRQ 38 → cœur 1"]
    R --> F2["File 2 → IRQ 39 → cœur 2"]
    R --> F3["File 3 → IRQ 40 → cœur 3"]
    F0 --> C["Un même flux<br/>garde toujours le même hash"]
```

**Conséquence capitale, souvent mal comprise :** RSS répartit des **flux**, pas les paquets d'un même flux. Un flux TCP ou UDP unique reste sur la même file (donc le même cœur) tant que la RETA ne change pas.

> Huit queues ne donnent pas huit cœurs à un flux : elles donnent huit cœurs à huit flux.

### Les sigles voisins, sans confusion

| Mécanisme | Où il agit | En une phrase | Quand l'utiliser |
|-----------|------------|---------------|------------------|
| **RSS** | matériel, dans la NIC | hash + RETA → file matérielle | par défaut sur NIC multi-queues |
| **RPS** | logiciel, dans le noyau | répartit les paquets d'une file vers d'autres cœurs | NIC avec trop peu de queues ; coûte une IPI |
| **RFS** | logiciel, dans le noyau | envoie le flux vers le cœur qui l'a traité récemment | beaucoup de flux, localité cache |
| **XPS** | émission | choisit la file Tx et le cœur selon le socket émetteur | aligner émission et nœud NUMA |
| **aRFS** | matériel + noyau | version matérielle de RFS | si NIC, pilote et firmware le supportent |
| **NAPI** | pilote + noyau | après la 1re IRQ, vide le ring en polling borné | toujours, pour éviter la tempête d'IRQ |
| **Coalescing** | NIC | attend un délai ou N paquets avant l'IRQ | débit bulk ; à réduire sur flux critique |
| **Busy poll** | socket / noyau | le thread attend sans dormir pendant un temps borné | cœur dédié, latence critique |

> **Piège :** RPS et RFS peuvent **améliorer** le débit agrégé tout en **dégradant** la latence d'un flux critique, parce qu'ils déplacent un `sk_buff` d'un cœur à l'autre. Sur un flux critique, règle d'abord RSS et l'affinité des IRQ.

### Vérifier la répartition

```bash
ethtool -l eth0        # nombre de queues actives et maximales
ethtool -x eth0        # table RETA : comment les hashes sont répartis
grep eth0 /proc/interrupts
```

Exemple de sortie :

```text
           CPU0       CPU1       CPU2       CPU3
 37:  1 200 000          0          0          0   PCI-MSI-edge      eth0-TxRx-0
 38:          0    150 000          0          0   PCI-MSI-edge      eth0-TxRx-1
 39:          0          0    120 000          0   PCI-MSI-edge      eth0-TxRx-2
 40:          0          0          0    110 000   PCI-MSI-edge      eth0-TxRx-3
```

Ici, la file 0 concentre 1,2 million de paquets sur le CPU 0, alors que la NIC a 4 files. Cause possible : un affinité IRQ qui colle les files 0 et 1 au même cœur. Vérifie :

```bash
cat /proc/irq/37/smp_affinity_list
cat /proc/irq/38/smp_affinity_list
```

> **Attention à `irqbalance` :** il déplace périodiquement les IRQ pour équilibrer la charge. Sur un cœur critique, il peut défaire un placement soigneux en pleine séance. Désactive-le pour les IRQ concernées (ou bannis-les) et pose ton affinité explicitement.

---

## 🔔 4. IRQ, MSI-X, NAPI, coalescing et busy polling

### MSI-X : une sonnette par file

Une NIC moderne utilise **MSI-X** (*Message Signaled Interrupts – Extended*) : chaque file dispose de son propre vecteur d'interruption, visible dans `/proc/interrupts` sous des noms comme `eth0-TxRx-0` ou `mlx5_comp0@pci:...`. Cela permet d'associer **une file → une IRQ → un cœur**.

### NAPI : couper la sonnette après le premier coup

Sans NAPI, chaque paquet sonnerait à la porte : beaucoup d'IRQ, beaucoup de réveils, un CPU saturé pour rien. Avec NAPI :

1. La première IRQ réveille le pilote et **désactive** cette IRQ.
2. Le pilote vide le ring en boucle, dans la limite d'un budget (`net.core.netdev_budget`, souvent 300 paquets par passage, et `net.core.netdev_budget_usecs`, souvent 2 ms).
3. Si le ring est vide, il réactive l'IRQ.
4. Si le budget est épuisé **avant** d'avoir vidé le ring, le compteur `time_squeeze` augmente : c'est le signal qu'un cœur ne suit pas.

```bash
cat /proc/net/softnet_stat
```

Chaque ligne correspond à un CPU ; les colonnes sont en **hexadécimal**. Les premières colonnes sont : paquets traités, drops de backlog, `time_squeeze`, collisions CPU, paquets reçus par RPS. Lis toujours les **deltas** :

```text
# avant
000a1f2c 00000000 00000000 ...
# 60 s plus tard
000b3d10 00000000 00000012 ...   ← 0x12 = 18 time_squeeze sur ce cœur
```

### Coalescing : moins de sonnettes, plus d'attente

Le **coalescing** (ou *interrupt moderation*) regroupe plusieurs paquets avant de déclencher l'IRQ : « je sonne quand j'ai 8 paquets ou après 50 µs ». Deux leviers : un **délai** (`rx-usecs`) et un **nombre de paquets** (`rx-frames`), éventuellement adaptatifs (`adaptive-rx`).

| Réglage | Ce qui gagne | Ce qui perd |
|---------|--------------|-------------|
| Coalescing élevé | moins d'IRQ, moins de CPU, meilleur débit bulk | le **premier** paquet du groupe attend → p99 en hausse |
| Coalescing faible ou nul | notification rapide, p99 plus bas | plus d'IRQ, plus de CPU, risque de `time_squeeze` |

```bash
ethtool -c eth0     # état actuel (lecture seule)
```

Sur un flux critique, commence par `rx-usecs 0` et `adaptive-rx off`, puis remonte progressivement si le CPU sature. Vérifie toujours avec `ethtool -c` que le pilote a **réellement** appliqué la valeur : certains pilotes bornent ou ignorent le réglage.

### Busy polling : regarder le tapis au lieu d'attendre la sonnette

Avec `SO_BUSY_POLL`, le thread ou le noyau **interroge activement** la file pendant un temps borné, sans s'endormir. Bénéfice : suppression de la latence de réveil (souvent plusieurs µs à dizaines de µs). Prix : un cœur occupé même à vide, de la chaleur, et une interaction à régler avec le coalescing.

À retenir : busy polling et coalescing se configurent **ensemble**. Si l'IRQ est retardée par le coalescing mais que le thread ne poll pas (socket non configurée), le paquet attend le délai complet. S'il poll, il peut traiter le paquet avant l'IRQ.

---

## 🏭 5. PCIe, NUMA et IOMMU : le matériel autour de la NIC

### PCIe : le couloir entre la carte et la mémoire

| Lien | Débit utile approximatif par direction |
|------|----------------------------------------:|
| Gen3 x8 | ~7,9 Go/s |
| Gen4 x8 | ~15,8 Go/s |
| Gen4 x16 | ~31,5 Go/s |
| Gen5 x4 | ~15,8 Go/s |

Un lien 100 Gbit/s plein duplex demande **12,5 Go/s par direction** : il faut donc au moins Gen4 x8 ou Gen5 x4. Vérifie la vitesse **réellement négociée**, pas le maximum du slot :

```bash
lspci -vv -s "$(basename "$(readlink -f /sys/class/net/eth0/device)")" | grep -E 'LnkCap|LnkSta'
```

Un GPU ou du stockage bavard sur la même racine PCIe ajoute du jitter. Un lien négocié en Gen1/Gen2 à cause d'un câble ou d'un slot bridé est une cause classique de plafond inexpliqué.

### NUMA : la NIC est attachée à un côté du serveur

Sur un serveur bi-socket, chaque socket a ses propres canaux mémoire. La NIC est branchée sur le contrôleur PCIe d'**un seul** socket. Si la NIC est sur le nœud 0 et ton application sur le nœud 1, **chaque accès mémoire traverse l'interconnexion** : quelques dizaines de nanosecondes de plus par accès, et de la bande passante consommée pour rien.

```bash
cat /sys/class/net/eth0/device/numa_node
numactl -H
lstopo --of console 2>/dev/null
```

![Bon et mauvais placement NUMA](diagrams/architecture-numa.svg)

> **Règle de conception :** une file, une IRQ, un cœur, un nœud NUMA. Si la NIC est sur le nœud 0, tes buffers, rings, IRQ et threads critiques doivent être sur le nœud 0.

### IOMMU : le gardien des accès DMA

L'IOMMU traduit les adresses fournies par la NIC vers les vraies adresses physiques et vérifie les droits. Trois conséquences :

- **Sécurité** : un périphérique ne peut pas lire ou écrire hors de la zone autorisée.
- **VFIO** : il permet de donner une NIC à un processus utilisateur (base du kernel bypass) sans donner accès à toute la RAM.
- **Coût** : une traduction supplémentaire (cache IOTLB). Le mode `iommu=pt` réduit ce coût pour les périphériques en passthrough mais **retire une partie de la protection** : décision de sécurité, pas de performance.

> Une faute IOMMU dans `dmesg` est un bug de mapping ou une attaque. Ce n'est jamais « un détail de performance ».

---

## 🩺 6. Diagnostiquer : les commandes et leur lecture

| Commande | Question à laquelle elle répond | Ce que tu regardes |
|----------|----------------------------------|--------------------|
| `ethtool -i eth0` | quel pilote, quel firmware, quel bus ? | versions à archiver avec toute mesure |
| `ethtool -g eth0` | quelle taille de ring ? | actuel vs max ; un ring minuscule explique les drops |
| `ethtool -l eth0` | combien de queues ? | `Combined` actif vs max |
| `ethtool -x eth0` | comment le hash est-il réparti ? | RETA, tailles des files |
| `ethtool -c eth0` | quel coalescing ? | `rx-usecs`, `adaptive-rx` |
| `ethtool -S eth0 \| grep -Ei 'drop\|miss\|err\|pause\|fifo'` | quels compteurs du pilote bougent ? | **deltas** de `rx_missed_errors`, `rx_no_buffer_count`, `rx_out_of_buffer`, `rx_crc_errors`, `tx_dropped` |
| `grep eth0 /proc/interrupts` | quelle file sur quel cœur ? | un cœur qui absorbe tout |
| `cat /proc/net/softnet_stat` | le noyau suit-il ? | colonnes `dropped` et `time_squeeze` (hex) |
| `ss -ti` | où en sont les sockets TCP ? | `rtt`, `cwnd`, `retrans`, `unacked` |
| `mpstat -P ALL 1` | quel cœur souffre ? | `%soft` élevé = IRQ/softirq |

### Les compteurs de drops, sans se tromper

| Compteur | Où | Signification | Première action |
|----------|----|---------------|-----------------|
| `rx_missed_errors` | `ethtool -S`, `ip -s link` | FIFO/ring Rx plein, paquet non écrit | agrandir le ring, vérifier le CPU et l'affinité |
| `rx_no_buffer_count` / `rx_out_of_buffer` | `ethtool -S` (nom variable) | plus de buffer libre à l'arrivée | refill, page pool, ring, affinité |
| `rx_dropped` | `/sys/class/net/eth0/statistics/` | drop dans la pile noyau | vérifier `ss`, `nstat`, mémoire, buffers |
| `rx_crc_errors` | `ethtool -S` | erreur physique | câble, optique, transceiver, MTU |
| `tx_dropped` / `tx_timeout` | `ethtool -S`, `dmesg` | file Tx saturée ou bloquée | ring Tx, qdisc, driver |
| `time_squeeze` | `/proc/net/softnet_stat` | budget NAPI épuisé avant ring vide | plus de CPU/queues, réduire coalescing |
| `dropped` (softnet) | `/proc/net/softnet_stat` | backlog plein, CPU en retard | affinité, charge, RPS |

> **Règle de lecture :** un drop isolé au démarrage ou lors d'un flap est souvent bénin. Un drop qui **croît pendant la session**, surtout accompagné de `time_squeeze`, est un incident.

---

## 🧪 7. TP 2 — Auditer la répartition des queues et des IRQ

### Situation

Quatre files, huit cœurs, mais les files 0 et 1 tombent sur le CPU 0 :

| File | Cœur | Paquets |
|------|-----:|--------:|
| `eth0-TxRx-0` | 0 | 1 200 000 |
| `eth0-TxRx-1` | 0 | 1 150 000 |
| `eth0-TxRx-2` | 2 | 120 000 |
| `eth0-TxRx-3` | 3 | 110 000 |

### Calculs

```text
total = 2 580 000 paquets
CPU 0 = 1 200 000 + 1 150 000 = 2 350 000 paquets  → 91 % du trafic
CPU 2 = 120 000
CPU 3 = 110 000
cible par cœur (sur 8) = 322 500 paquets

déséquilibre = (max − min) / max = (2 350 000 − 110 000) / 2 350 000 ≈ 95,3 %
```

### Interprétation

- La NIC a bien **4 queues**, mais **2 seulement** sont utilisées sur des cœurs distincts : RSS ne sert à rien si l'affinité des IRQ les recolle.
- Le CPU 0 est le **cœur chaud**. Il ne sature peut-être pas encore, mais c'est lui qui limitera le p99 en premier.
- Avec 8 cœurs, on peut répartir les 4 IRQ sur 4 cœurs distincts, et réserver les 4 autres au polling, à l'application et au système.

### Politique d'affinité proposée

| Cœur | Usage |
|------|-------|
| 0 | IRQ `eth0-TxRx-0` |
| 1 | IRQ `eth0-TxRx-1` |
| 2 | IRQ `eth0-TxRx-2` |
| 3 | IRQ `eth0-TxRx-3` |
| 4–5 | application / polling critique |
| 6 | système, supervision |
| 7 | réserve pour basculement |

### À faire en laboratoire (lecture puis écriture séparées)

```bash
# Lecture seule
grep eth0 /proc/interrupts
for irq in 37 38 39 40; do echo "$irq: $(cat /proc/irq/$irq/smp_affinity_list)"; done
systemctl status irqbalance --no-pager 2>/dev/null

# Écriture (laboratoire uniquement, une IRQ à la fois, avec rollback noté)
echo 0 > /proc/irq/37/smp_affinity_list
echo 1 > /proc/irq/38/smp_affinity_list
echo 2 > /proc/irq/39/smp_affinity_list
echo 3 > /proc/irq/40/smp_affinity_list
```

> **Rollback :** note les valeurs d'origine avant de modifier. En production, passe par un outil versionné (systemd, udev, Ansible), jamais par un `echo` perdu dans un terminal.

### Questions du TP

1. Pourquoi quatre queues ne donnent-elles pas quatre cœurs à un **seul** flux ?
2. Un CPU est à 100 % mais le total de la machine à 55 % : pourquoi les alertes « CPU total » sont-elles trompeuses ?
3. Le ring reçoit des drops en rafale alors que le CPU est à 40 %. Cite trois causes possibles.
4. Pourquoi `time_squeeze` peut-il augmenter alors que le débit moyen est stable ?
5. Pourquoi le coalescing peut-il améliorer le débit et dégrader le p99 ?

<details>
<summary>Voir les réponses</summary>

1. RSS hache le **quadruplet** du flux. Tous les paquets d'un même flux obtiennent le même hash, donc la même file et le même cœur tant que la RETA ne change pas.
2. Une file, une IRQ et un flux ne peuvent pas être parallélisés sur plusieurs cœurs par RSS. Un cœur à 100 % limite déjà le flux, même si les autres cœurs sont libres.
3. Ring trop petit pour la rafale ; refill trop lent ; pause frames ou perte physique ; coalescing/NAPI mal réglé ; IRQ concentrées sur un cœur.
4. Le budget NAPI (`netdev_budget` / `netdev_budget_usecs`) est épuisé avant que le ring soit vide. Le débit moyen peut tenir, mais la rafale laisse une queue qui revient à chaque passe.
5. Le coalescing regroupe les interruptions (moins de CPU, meilleur débit), mais retarde la notification du **premier** paquet du groupe : la queue de distribution s'allonge.

</details>

---

## ⚠️ Pièges classiques

- **« La NIC a 8 queues, donc j'ai 8 cœurs. »** Non : un flux unique reste sur une file. Il faut plusieurs flux, ou du poll mode avec plusieurs files si le découpage le permet.
- **« J'agrandis le ring pour supprimer les drops. »** Tu peux éliminer un drop en créant 10 ms de latence de queue. Vérifie toujours le p99 après.
- **« Je désactive `irqbalance`, c'est réglé. »** Si tu ne distribues pas les IRQ à la main, tu reviens au cas « tout sur CPU 0 ».
- **« Le CPU total est à 55 %, donc je suis tranquille. »** Un cœur à 100 % suffit à saturer le flux qui l'utilise.
- **« J'active RPS pour répartir. »** RPS déplace des `sk_buff` entre cœurs : utile pour le débit, souvent nuisible pour la latence.
- **« Je désactive l'IOMMU pour gagner quelques µs. »** Sur une machine exposée ou multi-tenant, c'est une régression de sécurité. Mesure le coût réel avant, et documente la décision.

---

## 🧠 Quiz de sortie

1. Quelle est la différence entre un descripteur et un buffer ?
2. Que se passe-t-il concrètement quand `rx_no_buffer_count` augmente ?
3. Pourquoi un flux TCP unique ne profite-t-il pas de 8 queues RSS ?
4. Que mesure `time_squeeze`, et dans quel fichier le lit-on ?
5. Pourquoi le busy polling doit-il être configuré avec le coalescing ?
6. Pourquoi la NIC et les buffers doivent-ils être sur le même nœud NUMA ?
7. Pourquoi l'IOMMU est-il indispensable au VFIO ?

<details>
<summary>Voir les réponses</summary>

1. Le descripteur est une petite fiche (16–32 o) qui décrit le paquet (adresse, longueur, statut) ; le buffer est la zone mémoire (souvent 2 Ko) qui contient réellement les octets.
2. La NIC n'a plus de descripteur/buffer libre pour écrire la trame suivante : le paquet est jeté côté matériel, sans erreur visible par l'application.
3. Le hash RSS est calculé sur le quadruplet du flux : tous ses paquets ont le même hash, donc la même file et le même cœur. Seule une modification de la RETA ou un autre mode de répartition (flow steering, plusieurs flux) change cela.
4. Il mesure le nombre de fois où le budget de polling NAPI a été épuisé avant que le ring soit vide. On le lit dans `/proc/net/softnet_stat`, en hexadécimal.
5. Parce que le coalescing retarde l'IRQ. Si le thread ne poll pas pendant ce délai, le paquet attend inutilement ; s'il poll, il peut le traiter avant l'IRQ. Les deux réglages interagissent.
6. Parce que la mémoire d'un autre nœud est accessible via l'interconnexion inter-socket : latence plus élevée et bande passante consommée. Pour une file donnée, buffers, rings et thread doivent être locaux.
7. Parce que sans traduction IOMMU, un processus utilisateur qui pilote la NIC par DMA pourrait lire et écrire n'importe quelle adresse physique : ce serait un accès équivalent à root.

</details>

---

## ✅ Ce que tu sais faire maintenant

- Décrire le pipeline NIC de la fibre au `recv()`, avec le rôle du DMA, des descripteurs, des buffers et du ring.
- Expliquer la différence entre RSS, RPS, RFS, XPS et NAPI.
- Calculer la marge d'un ring avant drop et choisir un compromis taille/latence.
- Lire `ethtool`, `/proc/interrupts`, `/proc/net/softnet_stat` et repérer un déséquilibre.
- Justifier le placement NUMA et le rôle de l'IOMMU.

> **À retenir :** le chemin NIC est un pipeline de **rings, DMA, IRQ et queues**. Le bon réglage est un placement cohérent : **une file, une IRQ, un cœur, un nœud NUMA**, avec des compteurs de drops et une mesure de tail latency.

---

[← Module 1](02-module-1-budget-latence.md) · [Index](README.md) · [Module 3 →](04-module-3-tcp-udp.md)
