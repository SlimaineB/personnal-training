# À retenir — Low-Latency Networking & Kernel Bypass

Cette fiche rassemble les mécanismes et réflexes du chemin réseau d'un système de trading colocalisé. Elle sert à préparer un entretien, une revue d'architecture ou un diagnostic, sans remplacer les TP : les réglages décrits s'appliquent en laboratoire puis sous charge contrôlée. Gardez-la avant de toucher à une NIC, un `sysctl` ou un bypass.

## Les notions expliquées simplement

### 1. Latence de bout en bout
La latence de bout en bout est le temps total entre l'émission et la réception, et elle se décompose en étages : réseau, NIC (Network Interface Card, carte réseau), PCIe, noyau ou bypass, application et sortie. On la résume par des percentiles (p99 = délai respecté par 99 % des messages) et un budget par étage. C'est mesurer un colis de l'expéditeur au destinataire, pas seulement son passage au centre de tri. Pourquoi ça compte : en hedge fund, optimiser un maillon local sans regarder le p99 global déplace le goulot sans améliorer l'exécution.

### 2. Débit, latence et files
Le débit (en Gbit/s ou en pps, paquets par seconde) dit combien de données passent, pas en combien de temps elles arrivent. Quand une file grossit, l'attente et le jitter (variation du délai) augmentent avant que le débit ne s'effondre, comme une autoroute qui absorbe beaucoup de voitures tout en collant chaque automobiliste. Pourquoi ça compte : un lien chargé peut tenir le débit avec une queue catastrophique ; on surveille files, drops (paquets écartés) et queue de distribution, pas seulement le débit.

### 3. Loi de Little et bufferbloat
La loi de Little relie le nombre d'éléments en vol `L`, le débit `λ` et le temps passé `W` par `L = λ × W` ; quand l'utilisation `ρ` approche 1, l'attente explose avant la saturation théorique. Le bufferbloat vient de buffers ou rings surdimensionnés qui stockent les paquets au lieu de les écarter, comme un parking géant qui garde les voitures au lieu de les laisser circuler. Pourquoi ça compte : agrandir un ring « pour absorber » masque la congestion et transforme une rafale en pic de latence de plusieurs millisecondes.

### 4. NIC, DMA, rings et coalescing
La NIC (carte réseau) reçoit les trames, puis le DMA (Direct Memory Access) les écrit dans des rings en mémoire sans passer par le CPU ; PCIe, IRQ/MSI-X (interruptions matérielles), RSS (Receive Side Scaling, répartition des flux sur plusieurs queues), NAPI (traitement différé du noyau) et coalescing (regroupement des interruptions) déterminent quand le paquet devient visible. C'est un tapis roulant à plusieurs caisses dont on regroupe les appels au livreur. Pourquoi ça compte : un ring trop petit droppe en rafale, tandis qu'un ring trop grand ou un coalescing élevé ajoute des millisecondes au p99.

### 5. Un flux, un cœur, un nœud NUMA
RSS, RPS/RFS/XPS (répartition logicielle des paquets, des flux et de l'émission) et l'affinité des IRQ décident quel cœur traite un flux ; sur un serveur NUMA (Non-Uniform Memory Access, mémoire locale ou distante par socket), ce cœur et la NIC doivent être sur le même nœud. `irqbalance` peut défaire ce placement en pleine session, et RPS empile des IPI (Inter-Processor Interrupts, interruptions entre cœurs) coûteuses, comme un cuisinier qui va chercher ses ingrédients dans une autre pièce. Pourquoi ça compte : un flux critique qui change de cœur ou traverse un nœud distant voit son p99 se dégrader même si les réglages semblent corrects.

### 6. TCP, UDP et BDP
TCP garantit ordre et fiabilité mais paie retransmissions et head-of-line blocking (un paquet perdu bloque les suivants) ; UDP multicast laisse l'application gérer pertes, séquence et récupération. Le BDP (Bandwidth-Delay Product, débit × délai) donne les octets en vol nécessaires, bornés par `cwnd` (fenêtre de congestion) et `rwnd` (fenêtre de réception), et `TCP_NODELAY` supprime seulement l'algorithme de Nagle (regroupement des petits paquets). C'est comparer un recommandé avec accusé de réception à une radio diffusée. Pourquoi ça compte : mal dimensionner le BDP bride le débit, et confondre fiabilité de transport avec fraîcheur applicative fait décider sur des données périmées.

### 7. Kernel bypass
Le kernel bypass (contournement du noyau) supprime interruptions, copies et passages dans la pile TCP/IP : DPDK (Data Plane Development Kit) pilote la NIC en espace utilisateur, AF_XDP garde un socket du noyau avec des rings, RDMA/RoCE (Remote Direct Memory Access over Converged Ethernet) lit la mémoire distante, Onload accélère TCP en gardant l'API socket et XDP (eXpress Data Path) filtre tôt dans le noyau. En échange, on perd routage, pare-feu, sockets et une partie de l'observabilité, comme une voie privée sans péage ni feux mais aussi sans secours. Pourquoi ça compte : le bypass n'est pas « automatiquement plus rapide » ; il exige hugepages, placement NUMA, sécurité IOMMU (Input-Output Memory Management Unit) / VFIO (Virtual Function I/O) et un plan de repli.

### 8. Horloges et PTP
TSC (Time Stamp Counter), horloge système, PHC (PTP Hardware Clock, horloge matérielle de la NIC) et timestamping matériel appartiennent à des domaines différents. PTP (Precision Time Protocol) mesure l'offset (écart) et la dérive, avec une marge de holdover quand la référence est perdue, comme deux montres réglées sur des fuseaux différents. Pourquoi ça compte : on ne soustrait jamais deux timestamps sans les convertir dans le même domaine, et un timestamp matériel ne dispense pas de synchroniser les horloges.

### 9. Observer par étages sans casser
On surveille en permanence les compteurs NIC et noyau (`ethtool -S`, `/proc/net/softnet_stat`), et l'on réserve captures et traces à des fenêtres courtes, filtrées, bornées et corrélées sur la même horloge. Lire des compteurs absolus sans delta ni gestion du wrap (retour à zéro d'un compteur 32 bits) mène à de fausses conclusions, comme juger un trajet sur la photo d'un compteur kilométrique sans noter le départ. Pourquoi ça compte : une capture illimitée sur un serveur déjà en souffrance aggrave l'incident ; on observe par étages avec un coût maîtrisé.

### 10. Capacité, charge ouverte et coordinated omission
Un test de capacité sérieux utilise une charge ouverte (émission à cadence imposée), un warm-up (montée en régime), une durée suffisante et publie percentiles, drops et incertitude. En charge fermée, le générateur ralentit avec le système et sous-estime la latence ; le coordinated omission omet les événements qui auraient dû partir pendant une pause, comme un embouteillage testé avec des voitures qui ralentissent dès que ça bouchonne. Pourquoi ça compte : la capacité sûre garde une marge avant le point de rupture, et un chiffre flatteur sans warm-up ni rollback testé ne prouve rien en production.

## L'essentiel en 10 idées

1. **La latence se mesure de bout en bout.** Décomposez réseau, NIC, PCIe, kernel ou bypass, application et sortie, avec un budget par étage. Le piège est d'optimiser un maillon local sans mesurer le p99 global, ou de comparer des percentiles non additifs.

2. **Le débit n'est pas la latence.** Un lien peut tenir le débit avec une queue et un jitter catastrophiques, tandis qu'un lien peu chargé reste correct. Le piège est de dimensionner en Gbit/s ou en pps sans surveiller les files, les drops et la queue de distribution.

3. **Les files transforment le service en attente.** Loi de Little `L = λ × W`, utilisation `ρ` proche de 1 : l'attente explose avant la saturation nominale. Le piège est d'augmenter buffers et rings « pour absorber » et de créer du bufferbloat qui masque la congestion.

4. **La NIC est un pipeline, pas un tuyau.** DMA, rings, PCIe, RSS, IRQ/MSI-X, NAPI et coalescing déterminent quand le paquet devient visible du CPU. Le piège est un ring trop petit qui droppe en rafale, ou trop grand avec un coalescing élevé qui ajoute des millisecondes.

5. **Une queue, un cœur, un nœud NUMA.** RSS, RPS/RFS/XPS, affinité des IRQ et placement mémoire décident qui traite le flux ; le trafic critique reste sur le bon nœud. Le piège est de laisser `irqbalance` défaire le placement en session, ou d'empiler RPS dont les IPI coûtent cher.

6. **TCP et UDP sont deux contrats différents.** TCP garantit ordre et fiabilité mais paie retransmissions et head-of-line blocking ; UDP multicast laisse l'application gérer pertes, séquence et récupération. Le piège est de mal dimensionner le BDP ou `rwnd`, ou de confondre fiabilité de transport et fraîcheur applicative.

7. **Le kernel bypass est un choix d'architecture.** DPDK, AF_XDP, RDMA/RoCE, Onload et XDP suppriment des interruptions et des copies, mais retirent routage, pare-feu, sockets et observabilité. Le piège est de croire que le bypass est « automatiquement plus rapide » sans vérifier hugepages, NUMA, fallback silencieux en mode copie et capacité de diagnostic.

8. **Le temps est une donnée de mesure et de sécurité.** TSC, horloge système, PHC et timestamping matériel appartiennent à des domaines différents ; PTP donne l'offset, la dérive et le holdover. Le piège est de soustraire deux timestamps non convertis et de croire qu'un timestamp matériel dispense de synchroniser les horloges.

9. **Observer coûte cher, donc on observe par étages.** Compteurs NIC et kernel en permanence, traces courtes, captures déclenchées, filtrées, bornées et corrélées sur la même fenêtre et la même horloge. Le piège est de lancer une capture illimitée sur un serveur qui souffre déjà, ou de lire des compteurs absolus sans deltas.

10. **Capacité et exploitation se prouvent.** Un benchmark utile utilise une charge ouverte, un warm-up, une durée suffisante et publie les percentiles avec drops et incertitude ; la capacité sûre garde une marge avant le point de rupture. Le piège est de confondre point de rupture et capacité sûre, ou de livrer sans runbook de bascule et de rollback.

## Le modèle mental en une page

```text
                 chemin kernel                    chemin bypass
fibre/switch -> NIC -> DMA -> ring -> IRQ/NAPI    NIC -> DMA -> ring -> poll
                 -> softirq -> IP/TCP/UDP        -> batch -> application
                 -> socket -> réveil -> app       (pas de pare-feu ni de socket kernel)
                          |                                |
                  copies, ordonnanceur, files     cœurs isolés, hugepages, NUMA
                          +----------+---------------------+
                                     v
                         décision -> TCP/UDP -> qdisc -> NIC Tx -> venue

chaque flèche contient un temps de service et une file
horloges : NIC/PHC (ligne) -> socket (kernel) -> application -> venue (autre domaine)
```

Le p99 réseau naît le plus souvent dans une file, un réveil tardif, un coalescing ou un placement CPU/NUMA, pas dans la bande passante du lien. Le bypass supprime une partie de ces files mais déplace la complexité vers l'application, l'isolation et l'observabilité.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Inventorier la NIC | `ethtool -i`, `-l`, `-x`, `-g`, `-c`, `-T` | pilote, queues, RETA, rings, coalescing, timestamping | supposer que les réglages persistent au reboot |
| Chercher des drops NIC | `ethtool -S <if>` | `rx_missed`, `rx_out_of_buffer`, `tx_discards`, pause | lire des compteurs 32 bits sans delta ni wrap |
| Voir la pression NAPI | `cat /proc/net/softnet_stat` | `dropped`, `time_squeeze`, `cpu_collision` | ignorer un `time_squeeze` qui croît en rafale |
| Vérifier les IRQ | `cat /proc/interrupts`, `smp_affinity_list` | IRQ par cœur, cœur hors nœud NIC | désactiver `irqbalance` sans replacer les IRQ |
| Diagnostiquer un socket | `ss -tin`, `nstat -az` | `rtt`, `cwnd`, `rwnd`, `unacked`, retrans | regarder un instantané unique sans série |
| Dimensionner un lien | calcul BDP = débit × RTT | octets en vol, `window scaling` | augmenter les buffers sans borne |
| Vérifier l'horloge | `pmc`, `ptp4l -m`, `chronyc tracking` | offset, dérive, delay, holdover | comparer des domaines PTP différents |
| Capturer sans casser | `tcpdump` filtré, `-s 128`, `-C`, `-W`, `-G` | drops de capture, disque, CPU | capture `-w` illimitée pendant un pic |
| Auditer l'isolation | `getpcaps`, `systemd-analyze`, `/proc/<pid>/status` | capabilities, seccomp, IOMMU/VFIO | lancer l'application en root avec la NIC |
| Mesurer la capacité | générateur en charge ouverte | p99 par palier, drops, point de rupture | charge fermée qui flatte la latence |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Comparer des gains sans budget de bout en bout | goulot déplacé, p99 inchangé | mesurer chaque étage et le global sur la même charge |
| Mesurer en charge fermée | latence sous-estimée quand le système ralentit | charge ouverte à débit imposé, émission planifiée |
| Oublier le coordinated omission | pires latences absentes de la distribution | corriger par timestamp d'émission prévu et histogrammes |
| Surdimensionner buffers et rings | bufferbloat, latence de queue, mémoire | dimensionner par BDP/rafale, mesurer profondeur et drops |
| Confondre kernel bypass et exemption de sécurité | perte de pare-feu, d'isolation ou d'audit | IOMMU, VFIO, flow rules, moindre privilège, chemin d'exception |
| Mélanger des horloges | latences négatives ou absurdes | documenter domaine et source, convertir PHC/REALTIME/MONOTONIC |
| Benchmark sans warm-up ni soak | chiffres instables, dérive non vue | warm-up, plusieurs runs, durée longue, variance publiée |

## Ce qu'il faut savoir expliquer à l'oral

**Pourquoi la charge ouverte est-elle indispensable ?** Parce qu'elle continue d'envoyer à la cadence prévue quand le système ralentit, révélant la file et la vraie queue. En charge fermée, le générateur ralentit avec le système et sous-estime la latence.

**À quoi sert la loi de Little sur un serveur réseau ?** À relier débit, éléments en vol et temps de séjour : `L = λ × W`. Un ring ou buffer plein implique une attente calculable, utile pour détecter une incohérence de mesure ou une file saturée.

**Que se passe-t-il entre l'arrivée d'une trame et le réveil de l'application ?** DMA dans un ring, MSI-X ou NAPI, softirq, pile kernel, socket, réveil de la tâche et context switch. Chaque étape ajoute service et variance ; le polling en supprime plusieurs.

**Pourquoi `TCP_NODELAY` ne remplace-t-il pas le dimensionnement du BDP ?** Parce qu'il supprime seulement Nagle pour envoyer les petits messages immédiatement. Le débit reste borné par `min(cwnd, rwnd) / RTT`, donc par les fenêtres et le BDP.

**Différence entre DPDK, AF_XDP, RDMA et Onload ?** DPDK pilote la NIC en espace utilisateur ; AF_XDP garde un socket kernel avec des rings ; RDMA accède directement à la mémoire distante ; Onload accélère TCP en conservant l'API socket. Le choix dépend du protocole, de l'observabilité et des compétences.

**Pourquoi un timestamp matériel ne suffit-il pas à mesurer une latence de bout en bout ?** Parce qu'il est dans le domaine de la PHC et doit être converti vers l'horloge applicative ou une référence commune. Sans synchronisation bornée, la différence inclut l'offset d'horloge.

**Pourquoi la redondance réseau ne se suppose-t-elle pas ?** Parce que deux liens partageant le même switch, le même rack ou la même source PTP ne forment pas deux domaines de panne. Le basculement doit être testé avec mesure de la convergence et de l'impact sur les sessions.

## Mini-scénario

À l'ouverture du marché, le p99 de réception d'un flux multicast passe de 80 µs à 4 ms pendant trente secondes, sans saturation apparente du lien.

1. **Qualifier** : identifier le flux, la fenêtre, les changements récents et vérifier la charge ouverte et l'horloge. Seuls certains cœurs sont touchés.
2. **Collecter** : relever `ethtool -S`, `/proc/net/softnet_stat`, `/proc/interrupts`, `ss -tin` et les drops sans capture complète.
3. **Localiser** : les drops NIC et le `time_squeeze` montent sur une queue dont l'IRQ partage le cœur avec l'application ; un ring Rx approche la saturation.
4. **Tester l'hypothèse** : déplacer l'IRQ et la queue sur un cœur isolé du même nœud NUMA, ajuster ring et coalescing sur cette file, puis comparer p99 et drops à charge identique.
5. **Vérifier la cause profonde** : RSS envoyait plusieurs flux critiques sur la même queue après collision de hash ; une règle de flow steering ou une répartition revue corrige le placement.
6. **Consolider** : documenter topologie, réglages, mesure avant/après et rollback, puis alerter sur `rx_missed`, `time_squeeze` et le p99 par queue.

## Si vous ne retenez que cinq choses

La latence réseau se conçoit comme un budget de bout en bout et se prouve en charge ouverte. Une file, un réveil ou un coalescing fabriquent la queue bien plus souvent que la bande passante. Le placement cœur, IRQ, queue et NUMA compte autant que le réglage d'un buffer. Le kernel bypass supprime des coûts mais exige isolation, observabilité et rollback. Et le temps ne se compare qu'entre horloges d'un domaine connu et synchronisé.
