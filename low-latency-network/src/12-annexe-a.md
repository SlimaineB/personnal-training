# Annexe A — Glossaire

| Terme | Définition opérationnelle |
|---|---|
| **AF_XDP** | Socket Linux exposant des rings de paquets à l'espace utilisateur via un pilote compatible, avec un compromis performance/intégration. |
| **BDP** | *Bandwidth-Delay Product* : bande passante × RTT ; quantité de données en vol pour remplir un lien. |
| **Busy polling** | Attente active d'un événement sans dormir, pour supprimer le coût de réveil et d'ordonnancement. |
| **Coalescing** | Regroupement de plusieurs paquets avant interruption ou traitement ; réduit les IRQ mais ajoute de la latence. |
| **Colocation** | Placement physique d'un serveur près de l'infrastructure de l'exchange pour réduire la propagation. |
| **Coordinated omission** | Biais de mesure où les requêtes retardées ou non envoyées ne sont pas comptées, ce qui flatte la distribution. |
| **CPU isolation** | Retrait de cœurs de l'ordonnanceur général (`isolcpus`, `nohz_full`) pour dédier du CPU au polling ou à l'application. |
| **DMA** | *Direct Memory Access* : transfert mémoire par la NIC sans intervention du CPU. |
| **DPDK** | *Data Plane Development Kit* : pilotes poll-mode et bibliothèques en espace utilisateur pour un traitement réseau très rapide. |
| **Dérive (drift)** | Variation lente de l'offset d'une horloge, souvent exprimée en ppm. |
| **eBPF** | Mécanisme kernel programmable pour l'observation, le filtrage et la politique réseau, avec vérification de sûreté. |
| **FIX** | Protocole texte standardisé pour les sessions d'ordres et d'exécution. |
| **GRO / GSO / TSO** | Mécanismes d'agrégation de segments réseau ; réduisent le coût par paquet mais peuvent modifier la visibilité et la latence. |
| **Huge page** | Page mémoire de grande taille (2 Mo ou 1 Go) réduisant la pression TLB. |
| **IOMMU** | Unité de traduction des adresses DMA ; isole les périphériques et permet le VFIO. |
| **IRQ** | Interruption matérielle ; son affinité détermine le CPU qui traite l'événement. |
| **Jitter** | Variation de la latence ou de l'offset autour de sa valeur attendue. |
| **Kernel bypass** | Traitement réseau en espace utilisateur contournant tout ou partie de la pile kernel. |
| **Kill switch** | Mécanisme applicatif qui arrête ou limite les ordres en cas d'incident. |
| **Loi de Little** | `L = λ × W` : nombre moyen d'éléments = débit × temps moyen dans le système. |
| **Multicast** | Diffusion d'un flux à plusieurs abonnés via un arbre de distribution. |
| **NAPI** | Mécanisme kernel alternant interruptions et polling pour traiter les paquets efficacement. |
| **NIC** | Carte réseau ; ses rings, queues, pilote et timestamping déterminent la latence d'ingestion. |
| **NUMA** | Architecture mémoire non uniforme ; les accès distants sont plus lents. |
| **Offset** | Écart entre une horloge locale et une référence. |
| **PCIe** | Bus reliant la NIC au CPU et à la mémoire ; sa génération et son placement comptent. |
| **Percentile** | Valeur sous laquelle se trouve un pourcentage donné des observations ; p99, p999 décrivent la queue. |
| **PHC** | *PTP Hardware Clock* : horloge matérielle de la NIC, utilisée pour l'horodatage précis. |
| **Poll-mode** | Mode où un cœur vérifie continuellement les descripteurs au lieu d'attendre une interruption. |
| **PTP** | *Precision Time Protocol* (IEEE 1588) : synchronisation fine des horloges sur un réseau local. |
| **RSS** | *Receive Side Scaling* : distribution matérielle des flux vers plusieurs queues via un hash. |
| **RPS / RFS / XPS** | Répartition software des paquets, localité applicative et sélection du CPU d'émission. |
| **RDMA** | Accès mémoire direct entre machines, faible latence et faible CPU ; RoCE est une variante Ethernet. |
| **Ring** | Buffer circulaire de descripteurs entre la NIC et le pilote. |
| **RTT** | *Round-Trip Time* : temps aller-retour d'un paquet. |
| **SO_BUSY_POLL** | Option socket de polling kernel borné pour réduire la latence de réveil. |
| **SO_TIMESTAMPING** | Option socket demandant des timestamps kernel ou matériels. |
| **Tail latency** | Latence des percentiles élevés (p99, p999), souvent déterminante pour l'expérience et le trading. |
| **TCP_NODELAY** | Option désactivant Nagle pour envoyer immédiatement les petits messages. |
| **TSC** | *Time Stamp Counter* : compteur de cycles CPU, utile pour mesurer avec précautions. |
| **VFIO** | Cadre Linux d'accès direct à un périphérique depuis l'espace utilisateur, protégé par l'IOMMU. |
| **XDP** | Point de traitement eBPF très tôt dans la réception, avant la pile réseau. |
| **Zerocopy** | Techniques évitant certaines copies user/kernel, avec des compromis de complexité et de gain. |
