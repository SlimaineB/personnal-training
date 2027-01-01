# Annexe A : Glossaire

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce chapitre (Annexe A : Glossaire) complète le cours : il précise le cadre, les règles ou les ressources utiles.

## Parcours du chapitre

- Lisez le détail ci-dessous pour les exemples, les tableaux et les références.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
| **Anycast** | Annonce d'une même adresse depuis plusieurs sites ; le routage choisit un site, avec des risques de convergence et de persistance de session. |
| **Bufferbloat** | Accumulation de paquets dans des buffers surdimensionnés, qui augmente la latence de queue sans augmenter le débit utile. |
| **Burn rate** | Vitesse de consommation du budget d'erreur par rapport au rythme toléré par le SLO ; déclenche les alertes avant épuisement. |
| **Cgroup v2** | Contrôle hiérarchique des ressources et des accès (CPU, mémoire, périphériques) pour isoler les processus. |
| **Conflation** | Remplacement de plusieurs messages par le dernier état disponible ; réduit la charge mais introduit latence et perte de séquence. |
| **DDoS** | Déni de service distribué ; peut viser le débit, les ressources ou la logique applicative. |
| **ECN** | *Explicit Congestion Notification* : marquage des paquets pour signaler la congestion sans les perdre. |
| **Error budget** | Marge d'erreur ou de dégradation autorisée par un SLO sur une fenêtre donnée. |
| **HdrHistogram** | Histogramme à buckets logarithmiques borné en mémoire, fusionnable, adapté aux percentiles de latence. |
| **Head-of-line blocking** | Blocage des messages suivants par un message lent ou bloquant dans une file partagée. |
| **Holdover** | Maintien de l'horloge sur sa dernière référence stable lorsque la source PTP ou GNSS disparaît. |
| **IGMP / PIM / SSM** | Protocoles de gestion des groupes multicast : adhésion des récepteurs, construction d'arbre, sélection de source. |
| **IOMMU groups** | Groupes de périphériques partageant une unité de traduction ; un groupe ne peut être assigné à VFIO que si tous ses membres sont isolables. |
| **Jumbo frame** | Trame Ethernet de MTU supérieure à 1500 octets ; réduit le coût par octet mais augmente la latence de sérialisation et les risques d'interopérabilité. |
| **mTLS** | TLS mutuel : le client et le serveur s'authentifient par certificat ; ajoute un handshake et une gestion de certificats. |
| **Netem** | Module `tc` permettant d'injecter latence, jitter, perte, duplication et réordonnancement dans un environnement de test. |
| **PFC** | *Priority Flow Control* : contrôle de flux par priorité sur Ethernet ; peut éviter les pertes mais créer des blocages en cascade. |
| **PTP domain** | Domaine logique PTP regroupant des horloges et un grandmaster ; évite de mélanger des populations non liées. |
| **Seccomp** | Filtre de syscalls Linux restreignant la surface d'appel d'un processus ; nécessite un profil testé avec la charge réelle. |
| **SLI / SLO** | Indicateur de niveau de service mesurable et cible associée sur une fenêtre ; base du budget d'erreur et des alertes. |
| **Snapshot / replay** | Mécanisme de récupération d'un flux de marché par image complète de l'état puis rejeu des messages manquants. |
| **Soak test** | Test de longue durée à charge réaliste pour révéler fuites, dérives, fragmentation et instabilités lentes. |
| **SR-IOV** | Virtualisation matérielle d'une NIC en fonctions virtuelles ; réduit le coût de l'hyperviseur mais complexifie l'isolation et le filtrage. |
| **TSN** | *Time-Sensitive Networking* : ensemble de normes Ethernet pour le déterminisme temporel, la priorisation et la synchronisation. |
| **VRF** | *Virtual Routing and Forwarding* : tables de routage isolées sur un même équipement, utiles pour séparer data et management. |
<!-- DETAIL:FIN -->
