# Version condensée — Low-Latency Networking & Kernel Bypass

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante.

## L'essentiel en 7 idées

### 1. Un budget de bout en bout

La latence réseau se décompose en étages : réseau, NIC (Network Interface Card, carte réseau), PCIe, noyau ou bypass, application, sortie. On la lit par percentiles (p99 = délai respecté par 99 % des messages) et on pose un budget par étage. Comparer deux installations sans budget global déplace le goulot sans améliorer le résultat.

[Approfondir : décomposer le chemin et poser un budget →](cours-complet.html#11-decomposer-le-chemin-et-poser-un-budget)

### 2. Débit, files et bufferbloat

Le débit (Gbit/s ou pps, paquets par seconde) ne dit pas quand les paquets arrivent. La loi de Little relie éléments en vol, débit et temps passé (`L = λ × W`), et l'attente explose quand l'utilisation approche 1. Des rings ou buffers surdimensionnés créent du bufferbloat : ils stockent la congestion au lieu de la signaler.

[Approfondir : modèle de queue et capacité →](cours-complet.html#91-modele-de-queue-et-capacite)

### 3. La NIC est un pipeline

La carte réseau reçoit les trames, puis le DMA (Direct Memory Access) les écrit dans des rings sans passer par le CPU ; RSS (Receive Side Scaling) répartit les flux sur plusieurs queues, MSI-X et NAPI déclenchent le traitement noyau, et le coalescing regroupe les interruptions. Un ring trop petit droppe en rafale, un ring trop grand ou un coalescing élevé ajoute des millisecondes au p99.

[Approfondir : rings, drops et diagnostic →](cours-complet.html#21-rings-drops-et-diagnostic)

### 4. Un flux, un cœur, un nœud NUMA

RSS, RPS/RFS/XPS et l'affinité des IRQ (interruptions matérielles) décident quel cœur traite un flux ; sur un serveur NUMA (Non-Uniform Memory Access), ce cœur, la queue et la mémoire doivent rester sur le même nœud. `irqbalance` peut défaire ce placement en pleine session. Vérifiez IRQ et drops par cœur, et évitez RPS dont les IPI (interruptions entre cœurs) coûtent cher.

[Approfondir : audit RSS, IRQ et équilibrage →](cours-complet.html#22-tp-2-audit-rss-irq-et-equilibrage)

### 5. TCP, UDP et BDP

TCP garantit ordre et fiabilité mais paie retransmissions et head-of-line blocking (un paquet perdu bloque les suivants) ; UDP multicast laisse l'application gérer pertes, séquence et récupération. Le BDP (Bandwidth-Delay Product, débit × délai) borne les octets en vol via `cwnd` et `rwnd` ; `TCP_NODELAY` supprime seulement Nagle et ne remplace pas ce dimensionnement. Un transport fiable ne garantit pas la fraîcheur des données.

[Approfondir : TCP/UDP et tuning socket →](cours-complet.html#30-comprendre-les-concepts)

### 6. Le kernel bypass est un choix d'architecture

Le kernel bypass supprime interruptions et copies : DPDK (Data Plane Development Kit) pilote la NIC en espace utilisateur, AF_XDP garde un socket noyau avec des rings, RDMA/RoCE lit la mémoire distante, Onload accélère TCP, XDP filtre tôt. En échange, on perd routage, pare-feu, sockets et une partie de l'observabilité. Il exige hugepages, placement NUMA, IOMMU/VFIO et un chemin de repli testé.

[Approfondir : kernel bypass et frameworks →](cours-complet.html#40-comprendre-les-concepts)

### 7. Horloges, PTP et observabilité

TSC (Time Stamp Counter), horloge système, PHC (PTP Hardware Clock, horloge de la NIC) et timestamping matériel sont des domaines distincts. PTP (Precision Time Protocol) mesure l'offset, la dérive et le holdover ; on ne soustrait jamais deux temps sans les convertir dans le même domaine. Observez par étages : compteurs NIC et noyau en continu, captures courtes, filtrées et bornées, corrélées sur une même horloge.

[Approfondir : horodatage et synchronisation →](cours-complet.html#50-comprendre-les-concepts)

## Les 5 pièges à éviter

- Mesurer en charge fermée, ou oublier le coordinated omission qui gomme les pires latences.
- Surdimensionner rings et buffers « pour absorber » et créer du bufferbloat.
- Laisser `irqbalance` déplacer les IRQ ou empiler RPS en pleine session.
- Croire que le bypass est automatiquement plus rapide, sans repli ni diagnostic.
- Lancer une capture illimitée sur un serveur déjà en souffrance, ou mélanger les horloges.

## Si vous ne retenez que cinq choses

- La latence est un budget de bout en bout.
- La queue et les files décident plus que la bande passante.
- Placement cœur, IRQ, queue et NUMA compte autant que les buffers.
- Le bypass exige isolation, observabilité et rollback.
- Le temps ne se compare qu'entre horloges d'un domaine connu.
