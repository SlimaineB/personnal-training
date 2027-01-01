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
| **Acquire / Release** | Ordres mémoire C++ : `release` publie les écritures précédentes, `acquire` garantit que les écritures publiées sont visibles avant les accès suivants. |
| **Affinité (CPU)** | Contrainte imposant qu'un thread s'exécute sur un ensemble de CPU donnés (`sched_setaffinity`, `taskset`). |
| **Anneau (ring buffer)** | File circulaire de taille fixe ; en version SPSC, un seul producteur et un seul consommateur évitent les verrous. |
| **Backpressure** | Politique appliquée quand une file est pleine : bloquer, abandonner des messages, ralentir l'amont ou alerter. |
| **Bandwidth (bande passante mémoire)** | Débit de transfert entre mémoire et CPU ; à ne pas confondre avec la latence. |
| **Batch** | Regroupement de plusieurs messages ou opérations pour amortir un coût fixe (publication, syscall, branche). |
| **Bimodal** | Distribution de latence présentant deux modes (par exemple rapide et lent), souvent révélatrice d'un chemin alternatif ou d'un événement périodique. |
| **Branche imprévisible** | Branche dont le résultat ne peut être prédit par le prédicteur matériel, provoquant un vidage partiel du pipeline. |
| **Busy-poll** | Attente active d'un événement (paquet, message) sans dormir, pour supprimer le coût de réveil et d'ordonnancement. |
| **Cache line (ligne de cache)** | Unité de transfert des caches, généralement 64 octets sur x86 ; deux variables sur la même ligne peuvent se partager involontairement. |
| **C-state** | État de veille d'un cœur (C0 actif, C1 halt, C6 profond) ; plus l'état est profond, plus le réveil est lent. |
| **CCD / CCX** | Bloc de cœurs partageant notamment la LLC chez AMD ; la localité intra-CCD est meilleure. |
| **CFS / EEVDF** | Ordonnanceur Linux pour les tâches normales (`SCHED_OTHER`) ; EEVDF a succédé à CFS dans les noyaux récents. |
| **Cache cohérence** | Ensemble de protocoles (MESI, MOESI, etc.) garantissant une vue cohérente de la mémoire malgré les caches privés. |
| **Colocation** | Placement d'un serveur à proximité physique de l'infrastructure de marché (même centre de données, même cage). |
| **Compaction mémoire** | Réorganisation des pages pour former des blocs contigus (utile pour les huge pages) ; peut bloquer et créer des pics. |
| **Coordinated omission** | Biais de mesure où les événements retardés ou manqués ne sont pas comptés dans la distribution, ce qui flatte la queue. |
| **COW (copy-on-write)** | Copie paresseuse d'une page mémoire lors d'une écriture après `fork` ; provoque des défauts de page au premier accès. |
| **Déterminisme** | Propriété d'un système dont la latence reste bornée et reproductible malgré les perturbations ; jamais absolue sur un OS généraliste. |
| **DPDK / kernel bypass** | Bibliothèques ou modes permettant de piloter la NIC depuis l'espace utilisateur en contournant une partie de la pile noyau. |
| **False sharing** | Accès concurrents à des variables *différentes* situées sur la même ligne de cache, provoquant des invalidations mutuelles. |
| **First-touch** | Allocation physique d'une page au premier accès, sur le nœud NUMA du CPU qui écrit ; détermine le placement réel. |
| **Fréquence de base / boost** | Fréquence nominale garantie et fréquence maximale dynamique (turbo/boost), dépendante de la charge, de la température et des limites de puissance. |
| **Huge page (2 Mo / 1 Go)** | Page mémoire de grande taille qui réduit le nombre d'entrées TLB nécessaires et donc les TLB misses. |
| **HugeTLB / hugetlbfs** | Pool de pages géantes pré-réservées et mappées explicitement, plus déterministe que THP. |
| **Interrupt (IRQ)** | Signal matériel provoquant l'exécution d'un gestionnaire d'interruption sur un CPU ; déplaçable via l'affinité d'IRQ. |
| **IOMMU** | Unité de traduction des adresses DMA ; `iommu=pt` permet un mode passthrough pour certains périphériques. |
| **IPC (instructions par cycle)** | Rapport instructions/cycles ; utile mais ambigu (un IPC élevé peut refléter des cycles d'attente). |
| **Jitter** | Variation de la latence autour de sa valeur attendue ; la queue et le jitter comptent plus que la moyenne. |
| **Kernel bypass** | Voir DPDK / kernel bypass. |
| **LLC** | *Last-level cache*, souvent L3, partagé par plusieurs cœurs ; sa portée et son inclusivité varient selon le CPU. |
| **`mbind` / `set_mempolicy`** | Appels Linux fixant la politique NUMA d'une plage ou du thread (`MPOL_BIND`, `MPOL_PREFERRED`, `MPOL_INTERLEAVE`, etc.). |
| **MESI / MOESI** | Protocoles d'états de lignes de cache (Modified, Exclusive, Shared, Invalid, Owned). |
| **Mitigations** | Correctifs matériels/logiciels contre les attaques de type Spectre/Meltdown (KPTI, IBRS, retpoline, etc.) ; coût variable sur les transitions. |
| **`mlock` / `mlockall`** | Verrouillage de pages en RAM pour empêcher le swap et l'expulsion ; ne fixe pas le placement NUMA. |
| **mmap** | Projection d'un fichier ou de mémoire anonyme dans l'espace virtuel ; défauts de page et page cache possibles. |
| **NIC** | Carte réseau ; son placement PCIe, son pilote, ses files et son mode de polling/IRQ déterminent la latence d'ingestion. |
| **`nohz_full`** | Mode sans tick pour des CPU isolés exécutant un seul thread ; réduit les interruptions de timer. |
| **NPS / SNC** | Modes de découpage NUMA d'un socket (AMD NPS, Intel SNC) qui changent la granularité et les distances mémoire. |
| **NUMA** | Architecture mémoire non uniforme : chaque socket a ses contrôleurs et banques ; les accès distants sont plus lents. |
| **Page fault** | Exception déclenchée lors d'un accès à une page non mappée ou non résidente ; mineur (résidence à établir) ou majeur (I/O disque). |
| **Page walk** | Parcours des tables de pages par le matériel pour traduire une adresse virtuelle en l'absence d'entrée TLB. |
| **P-state / HWP** | État fréquence/tension ; HWP (Intel Speed Shift) permet au matériel de gérer les transitions plus finement. |
| **Percentile (p99, p99.9)** | Valeur en dessous de laquelle se situent 99 % / 99,9 % des observations ; mesure de la queue d'une distribution. |
| **Prefetch** | Chargement anticipé d'une ligne de cache, par le matériel (motifs réguliers) ou par instruction logicielle. |
| **`rcu_nocbs`** | Déport des callbacks RCU hors des CPU listés, pour éviter des réveils sur les cœurs isolés. |
| **RFO** | *Read For Ownership* : lecture d'une ligne en vue de l'écrire exclusivement, déclenchant l'invalidation des autres copies. |
| **SCHED_DEADLINE** | Classe d'ordonnancement Linux basée sur un budget d'exécution et une échéance par période. |
| **SCHED_FIFO** | Ordonnancement temps réel POSIX : un thread de priorité donnée s'exécute jusqu'à ce qu'il bloque ou cède à une priorité supérieure. |
| **SMT** | Simultaneous multithreading : deux threads logiques partagent les ressources d'un cœur physique. |
| **SPSC / MPMC** | Single-producer single-consumer / multi-producer multi-consumer : modèles de files concurrentes de complexités très différentes. |
| **Swap** | Espace d'échange sur disque ; indésirable pour un système à faible latence (défauts majeurs, latence imprévisible). |
| **TMA (top-down)** | Méthode d'analyse des compteurs CPU classant le temps en frontend, backend, bad speculation, retiring. |
| **THP** | *Transparent Huge Pages* : allocation automatique par le noyau de pages de 2 Mo lorsque c'est possible. |
| **Tick** | Interruption périodique de l'ordonnanceur ; `nohz`/`nohz_full` la suppriment sur les CPU inactifs ou isolés. |
| **TLB** | Cache matériel des traductions d'adresses ; sa portée est limitée, d'où l'intérêt des huge pages. |
| **TLB shootdown** | Invalidation des traductions TLB sur plusieurs cœurs via IPI après modification des tables de pages. |
| **TSC** | *Time Stamp Counter* x86, compteur de cycles ; utile pour mesurer, à condition de vérifier stabilité et synchronisation. |
| **Turbo / throttling** | Augmentation opportuniste de fréquence puis réduction sous contraintes thermiques/électriques ; source d'incertitude. |
| **`turbostat`** | Outil Intel mesurant fréquences réelles, C-states, consommation et températures. |
| **Uncore** | Partie du CPU hors cœurs (LLC, contrôleurs mémoire, interconnexions) ; sa fréquence influe aussi sur la latence. |
| **Volatile** | Qualificatif C/C++ empêchant certaines optimisations d'accès, mais sans garantie d'atomicité ni de synchronisation inter-threads. |
| **Warm-up** | Phase d'échauffement des caches, du TLB, du code et des files avant de mesurer ou de trader. |
<!-- DETAIL:FIN -->
