# Module 2 : NIC, PCIe, DMA, queues et interruptions

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

Vous savez déjà qu'un paquet « arrive ». En réalité, la carte réseau est une petite usine :

- le **PHY** transforme le signal électrique ou optique en bits ;
- le **MAC** vérifie la trame, le CRC et les adresses ;
- le **DMA** écrit le paquet directement dans la RAM, sans le CPU ;
- le **ring** est un tableau de fiches (*descripteurs*) qui disent « le paquet est là » ;
- une **IRQ** (ou le polling) prévient le CPU ;
- **RSS** choisit la file (et donc le cœur) selon un hash des adresses et des ports.

Retenez deux choses : **le paquet est déjà en mémoire avant que le CPU soit prévenu**, et **un flux unique reste sur un seul cœur**. Si le CPU ne vide pas le ring assez vite, la carte jette les paquets suivants : c'est un *drop* souvent invisible pour l'application.

![Ring Rx, buffers et DMA : la carte écrit la trame en RAM et met à jour un descripteur](assets/02-ring-dma.svg)

![RSS, RETA, files et IRQ : un flux reste sur une file et un cœur](assets/03-rss-irq.svg)

## 3. La construction mentale

![Ring de réception, DMA et interruptions](assets/diagrams/ring-rx.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **2.1 La carte réseau est un pipeline, pas une prise**
- **2.2 Rings, descripteurs et drops : le bon dimensionnement**
- **2.3 RSS, RPS, RFS, XPS et aRFS : qui traite quel flux**
- **2.4 IRQ, MSI-X, NAPI, coalescing et polling**
- **2.5 NUMA, PCIe et pièges d'audit**

## 4. Le mécanisme réel

<!-- CONCEPT:numa -->

### 2.1 La carte réseau est un pipeline, pas une prise

La **NIC** (Network Interface Card, carte réseau) moderne est un système à part entière : un émetteur physique (**PHY**) qui sérialise et désérialise les signaux, une logique de trame (**MAC**) qui vérifie le CRC et traite les en-têtes, un moteur de **DMA** (Direct Memory Access, accès direct à la mémoire) qui écrit les données sans passer par le processeur, des **rings** de descripteurs, des filtres, un moteur de répartition et une horloge matérielle. Comprendre ce pipeline est indispensable, car un paquet arrive en mémoire **avant** toute interruption : le temps passé dans le DMA et le ring fait partie de la latence, et les drops matériels sont souvent silencieux pour l'application.

La première étape est la réception physique. Sur un lien 25 Gbit/s, une trame de 64 octets, préambule et intervalle inter-trame inclus, occupe le fil pendant environ `84 × 8 / 25 Gbit/s ≈ 27 ns` ; sur 10 Gbit/s, comptez environ 67 ns. En mode *store-and-forward*, la NIC attend la trame complète avant de la présenter au pipeline ; en *cut-through*, elle commence à transmettre après quelques dizaines d'octets, ce qui réduit la latence sur les gros paquets mais expose aux erreurs de trame. Vient ensuite l'analyse des en-têtes : calcul du hash pour la répartition, filtres (MAC, VLAN, règles ntuple), compteurs, priorité, et éventuellement horodatage matériel.

La troisième étape est le **DMA** vers les buffers en mémoire, accompagné de l'écriture d'un descripteur de complétion. Les écritures PCIe sont dites *posted* : le processeur ne les attend pas, mais leur cohérence est garantie par des barrières et le *writeback* du descripteur. La quatrième étape est le signalement : une interruption **MSI-X** (Message Signaled Interrupts Extended) peut réveiller un cœur par file, ou la NIC peut attendre un délai de regroupement. La cinquième étape, à l'émission, voit l'application remplir un buffer, le pilote construire un descripteur, puis sonner une porte (*doorbell*) pour que la NIC lise les données par DMA et les transmette.

Le **PCIe** (Peripheral Component Interconnect Express) qui relie la NIC au processeur est un lien commuté : chaque transaction a un coût et la bande utile dépend de la génération et de la largeur. Un lien Gen3 x8 offre environ 7,9 Go/s utiles, un Gen4 x16 environ 31,5 Go/s. À 100 Gbit/s plein duplex, soit 12,5 Go/s par direction, il faut au moins du Gen4 x8 ou du Gen5 x4, et le trafic de descripteurs et de *writebacks* s'ajoute aux données. Vérifiez la largeur et la vitesse réellement négociées (`LnkSta` dans `lspci -vv`) plutôt que la capacité théorique du slot, et évitez de partager la même racine PCIe avec un GPU ou du stockage bavard.

### 2.2 Rings, descripteurs et drops : le bon dimensionnement

Un **ring** est un tableau circulaire de **descripteurs**, chacun décrivant un buffer où lire ou écrire un paquet. Deux index gèrent le cycle : un producteur (la NIC en réception, le pilote en émission) et un consommateur (le pilote en réception, la NIC en émission). Un bit de propriété et une porte (*doorbell*) synchronisent les deux côtés. Un descripteur courant fait 16 ou 32 octets ; avec 4 096 entrées, le ring pèse 64 à 128 Ko, ce qui commence à compter pour le cache et la TLB (Translation Lookaside Buffer, cache des traductions d'adresses).

Le dimensionnement du ring est un compromis direct entre **drops** et **latence de file**. Trop petit, le ring se remplit dès qu'une rafale arrive et la NIC jette des paquets : les compteurs `rx_no_buffer_count`, `rx_missed_errors` ou `rx_out_of_buffer` augmentent selon le pilote. Trop grand, le ring stocke des paquets pendant que le processeur les traite, ce qui ajoute de l'attente et masque la congestion : c'est le mécanisme du *bufferbloat*, où des files surdimensionnées transforment une perte franche et visible en latence rampante. Un ring de 4 096 descripteurs de 2 Ko représente 8 Mo ; rempli à moitié à 1,3 Go/s, il contient environ 3 ms de paquets, ce qui est énorme face à un budget de quelques centaines de microsecondes.

Côté réception, les buffers sont souvent séparés des descripteurs. Un MTU (Maximum Transmission Unit, taille maximale d'une unité de transmission) de 1 500 octets tient dans une page de 2 Ko, tandis qu'une trame jumbo de 9 000 octets exige environ 16 Ko ou des buffers composés, ce qui complique le chemin et peut perturber l'horodatage ou l'agrégation. Le **refill** (rendre rapidement les descripteurs consommés au pilote) est critique : un refill trop lent vide le ring et provoque des drops, un refill trop agressif consomme du CPU. Les *page pools* et le recyclage de buffers amortissent ce coût. Avec un **IOMMU** (Input-Output Memory Management Unit, unité de gestion mémoire pour les entrées-sorties), des mappings courts et nombreux remplissent l'IOTLB et provoquent des défauts coûteux ; réutiliser des buffers pré-mappés est souvent plus efficace qu'un réglage de coalescing. Enfin, aligner les rings sur les lignes de cache évite le *false sharing* entre producteur et consommateur.

### 2.3 RSS, RPS, RFS, XPS et aRFS : qui traite quel flux

Quand une NIC a plusieurs files, il faut décider quelle file et quel cœur traitent chaque paquet. **RSS** (Receive Side Scaling) est la mécanique matérielle : la NIC calcule un hash (souvent Toeplitz) sur les en-têtes du paquet, par exemple le quadruplet adresse source, adresse destination, port source, port destination, puis choisit une file via une table d'indirection appelée **RETA**. Un flux TCP ou UDP conserve la même file tant que la table ne change pas, ce qui préserve l'ordre de ses paquets. Vérifiez la table avec `ethtool -x <interface>` et le nombre de files avec `ethtool -l <interface>`. Une RETA biaisée ou un nombre de files inférieur au nombre de cœurs concentre les flux sur quelques cœurs.

**RPS** (Receive Packet Steering) fait le même travail en logiciel lorsque la NIC n'a pas assez de files : le pilote répartit les paquets vers les cœurs via les fichiers `rps_cpus`. RPS coûte une **IPI** (Inter-Processor Interrupt, interruption entre processeurs) et un passage de paquet entre cœurs. C'est utile pour le débit, souvent nuisible pour la latence d'un flux critique ; sur ce type de flux, préférez régler RSS et l'affinité des interruptions plutôt que d'empiler RPS. **RFS** (Receive Flow Steering) oriente RPS vers le cœur qui a traité le flux, ce qui améliore la localité du cache applicatif ; c'est pertinent sur un serveur multi-flux, inutile ou contre-productif sur un flux unique. **aRFS** (accelerated RFS) est la variante matérielle de RFS, dépendante du couple NIC/pilote.

À l'émission, **XPS** (Transmit Packet Steering) choisit la file et le cœur en fonction du socket émetteur, via les fichiers `xps_cpus`. Sur un flux d'ordres, XPS évite qu'un thread du nœud NUMA 0 utilise une file d'émission rattachée au nœud 1. Vérifiez que les tables XPS correspondent aux cœurs réels et ne se recouvrent pas. Un dernier piège est le **hash et sa polarisation** : plusieurs flux peuvent tomber sur la même file par collision, ou parce que leurs quadruplets sont identiques après un NAT (Network Address Translation). Mesurez la distribution par file, pas seulement le total. Si le pilote le permet, une règle ntuple ou *flow director* peut épingler un flux critique, avec un plan de repli si la règle ne s'applique pas.

### 2.4 IRQ, MSI-X, NAPI, coalescing et polling

Chaque file de réception peut disposer d'un vecteur **MSI-X** visible dans `/proc/interrupts` sous des noms comme `eth0-TxRx-0` ou `mlx5_comp0@pci:...`. L'**IRQ** (Interrupt Request, demande d'interruption) est le signal matériel qui réveille un processeur. Trois vérifications s'imposent : l'interruption est-elle dirigée vers le bon cœur (`smp_affinity_list` et affinité effective), ce cœur est-il sur le même nœud NUMA que la NIC et la mémoire, et le taux d'interruptions par seconde est-il compatible avec le budget CPU. Attention à `irqbalance` : ce service déplace périodiquement les interruptions pour équilibrer la charge et peut défaire un placement soigneusement construit en pleine session. Sur un chemin critique, on le désactive ou on le maîtrise, puis on épingle les interruptions à la main et on teste sous charge.

Le regroupement, ou **coalescing** (interrupt coalescing), consiste à attendre plusieurs paquets avant de déclencher une interruption. Il réduit le coût CPU et le nombre d'interruptions, mais ajoute de la latence au premier paquet d'un lot. Sur un flux de trading, on le réduit ou on le désactive sur les files critiques, au prix d'un CPU plus sollicité. La commande `ethtool -c <interface>` montre les paramètres, `ethtool -C` permet de les ajuster. Le **busy polling** (`SO_BUSY_POLL` côté socket, ou polling mode côté pilote) fait tourner un thread ou le noyau qui vérifie les descripteurs sans attendre d'interruption : la latence de réveil baisse, mais un cœur est consommé en permanence et la consommation énergétique grimpe.

Le **NAPI** (New API) alterne interruption et interrogation bornée du ring pour éviter les tempêtes d'interruptions. Une fois réveillé, le noyau traite les paquets dans un budget limité (`net.core.netdev_budget` paquets et `net.core.netdev_budget_usecs` microsecondes). Si le budget est épuisé avant que le ring soit vide, le compteur **time_squeeze** de `/proc/net/softnet_stat` augmente : le cœur ne vide pas les files assez vite. On peut ajuster le budget avec prudence, mais la vraie solution est souvent de réduire la charge par file ou de répartir les flux. Les compteurs `dropped` et `cpu_collision` du même fichier indiquent respectivement des paquets perdus faute de budget et des collisions de traitement.

Un tableau de diagnostic simple relie symptôme et première hypothèse. `rx_out_of_buffer` ou `rx_missed_errors` en hausse évoque un ring trop petit ou un cœur trop lent. `time_squeeze` en hausse évoque un budget NAPI insuffisant ou une rafale. Un CPU à 100 % sur un seul cœur avec les autres presque vides évoque une IRQ ou une RETA mal répartie. Des `tx_dropped` ou `tx_timeout` évoquent un ring d'émission plein ou un nettoyage de complétions trop tardif.

### 2.5 NUMA, PCIe et pièges d'audit

La **NUMA** (Non-Uniform Memory Access) désigne une architecture où chaque processeur accède plus vite à la mémoire de son nœud qu'à celle des autres. La NIC est rattachée à un nœud PCIe, et les accès à la mémoire distante coûtent des dizaines de nanosecondes de plus que la mémoire locale. La règle est simple : la NIC, la file, le cœur qui traite l'interruption, le thread applicatif et les buffers doivent rester sur le même nœud. Vérifiez avec `lstopo`, `numactl -H` et la lecture de `/sys/class/net/<interface>/device/numa_node`. Un placement NUMA incorrect ne provoque pas d'erreur visible, seulement une latence et un jitter accrus.

L'**IOMMU** protège la mémoire des accès DMA arbitraires et rend possible **VFIO** (Virtual Function I/O), l'accès contrôlé à un périphérique depuis l'espace utilisateur. Il ajoute parfois de la latence à cause des traductions et des défauts d'IOTLB, mais on ne le désactive jamais sans analyse de sécurité : sans IOMMU, un pilote ou un périphérique peut lire et écrire n'importe quelle mémoire. Ici encore, mesurez avant et après, et documentez l'exception si elle existe.

Les pièges fréquents de ce module se lisent presque tous dans les deltas : désactiver `irqbalance` sans répartir les IRQ, agrandir les rings pour masquer un CPU trop lent, empiler RPS sur un flux critique, laisser le coalescing par défaut sur une file temps réel, ou oublier de vérifier la largeur PCIe réellement négociée. Lisez `ethtool -S`, `/proc/interrupts` et `/proc/net/softnet_stat` **en variation corrélée au débit** : un drop isolé peut être bénin, un `time_squeeze` qui croît pendant chaque rafale est déjà un incident. Un upgrade de pilote ou de firmware peut renommer les files et déplacer les compteurs : revalidez la configuration après chaque changement.

> **À retenir** : La NIC écrit les paquets en mémoire par DMA avant de réveiller le processeur. Rings, RSS, affinité des IRQ, NAPI et coalescing forment une chaîne où chaque réglage échange latence contre CPU ou débit. Dimensionnez les rings sans créer de bufferbloat, placez flux, IRQ, cœurs et mémoire sur le même nœud NUMA, et lisez les compteurs en deltas corrélés à la charge.

## 5. L'application

**Objectifs du chapitre**

- Comprendre le trajet d'un paquet de la NIC à l'application et le rôle des rings, DMA et interruptions.
- Configurer RSS, RPS/RFS/XPS, l'affinité des IRQ et le placement NUMA sans créer de goulot.
- Diagnostiquer les drops, le coalescing excessif et le jitter lié aux interruptions.
- Réaliser le TP 2 : auditer la répartition des queues et des IRQ et proposer une correction.

**Mise en pratique guidée**

- **2.2 TP 2 : Audit RSS, IRQ et équilibrage** — à partir d'un relevé synthétique, calculer la charge par CPU, détecter un déséquilibre et proposer une nouvelle affinité.

## 6. La vérification

1. Quel est le rôle de RSS, et en quoi diffère-t-il de RPS/RFS ?
2. Pourquoi le coalescing est-il un compromis débit/latence ?
3. Quels compteurs regarder pour détecter des drops ?
4. Pourquoi le placement NUMA d'une NIC et d'un thread compte-t-il ?
5. Que risque-t-on en désactivant l'IOMMU pour gagner quelques microsecondes ?

> **À retenir**
> Le chemin NIC est un pipeline de **rings, DMA, IRQ et queues**. Le bon réglage est un placement cohérent : une queue, une IRQ, un cœur et une NUMA, avec des compteurs de drops et une mesure de tail latency.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre le trajet d'un paquet de la NIC à l'application et le rôle des rings, DMA et interruptions.
> - Configurer RSS, RPS/RFS/XPS, l'affinité des IRQ et le placement NUMA sans créer de goulot.
> - Diagnostiquer les drops, le coalescing excessif et le jitter lié aux interruptions.
> - Réaliser le TP 2 : auditer la répartition des queues et des IRQ et proposer une correction.

**Durée** : 4 h · **Prérequis** : module 1, Linux, notions de CPU/caches · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

### Vue d'ensemble

Vous avez déjà lu « le paquet arrive, le noyau le traite ». En réalité, la carte réseau est un **pipeline autonome** qui fait une grande partie du travail avant que le CPU ne soit réveillé. Reprenez l'image de l'entrepôt :

```text
  fibre ──► quai (PHY/MAC) ──► chariots DMA ──► casiers (buffers)
                                                    ▲
                                                    │ fiches de dépôt (descripteurs)
                                                    ▼
  CPU ◄── sonnette (IRQ) ou agent qui surveille ◄── tapis (ring)
  CPU ──► pilote + NAPI ──► pile IP/TCP ──► socket ──► application
```

Chaque terme du module correspond à un objet de cet entrepôt :

- **DMA** : le chariot qui range le paquet directement en mémoire sans l'employé (le CPU).
- **Ring + descripteurs** : le tapis et les fiches qui disent « ce casier contient un paquet prêt ».
- **IRQ MSI-X** : la sonnette d'une file précise ; chaque file peut avoir la sienne.
- **NAPI** : l'agent qui, après la première sonnette, coupe la sonnette et vide le tapis en boucle.
- **Coalescing** : attendre quelques colis avant de sonner ; moins de sonnettes, mais le premier colis attend.
- **Busy polling** : l'agent regarde le tapis en continu, sans attendre la sonnette.
- **RSS** : le répartiteur qui envoie chaque flux vers un tapis selon un hash ; un flux unique reste sur un seul tapis.
- **RPS/RFS/XPS** : des répartiteurs logiciels (ou d'émission) quand le matériel ne suffit pas ou pour coller au cache de l'application.
- **NUMA** : la carte et la mémoire sont sur un même « côté » du serveur ; un accès distant traverse un couloir plus long.
- **IOMMU** : le gardien qui vérifie que le chariot DMA a le droit d'écrire à cette adresse.

![Ring Rx, buffers et DMA : la carte écrit la trame en RAM et met à jour un descripteur](assets/02-ring-dma.svg)

![RSS, RETA, files et IRQ : un flux reste sur une file et un cœur](assets/03-rss-irq.svg)

La question à vous poser devant tout réglage de ce module : **qui doit traiter ce flux, sur quel cœur, avec quelle file, sur quel nœud NUMA, et comment le saurai-je si ça dérape ?**

### Prérequis et vocabulaire

**Prérequis** : module 1, savoir lire `/proc/interrupts`, utiliser `ethtool` et comprendre qu'un CPU exécute du code alors que la NIC déplace des octets par DMA.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| NIC / MAC / PHY | Carte réseau : logique trame (MAC) et émetteur physique (PHY) | Point d'entrée du timestamp matériel et des drops silencieux |
| DMA | La NIC écrit/ lit la mémoire sans passer par le CPU | Le paquet arrive en mémoire avant toute interruption |
| Ring (descripteur) | Anneau de cases décrivant où lire/écrire les paquets | Trop petit = drops en rafale ; trop grand = latence de file |
| IRQ / MSI-X | Signal matériel qui réveille le CPU pour une file | Une IRQ mal placée concentre tout le trafic sur un cœur |
| NAPI | Alternance interruption puis polling borné du ring | `time_squeeze` révèle un CPU qui ne vide pas le ring assez vite |
| RSS / RPS / RFS / XPS | Choix de la file et du cœur par hash matériel ou logiciel | Un flux critique mal dirigé subit contention et NUMA distant |
| Coalescing | Regroupement de plusieurs paquets avant IRQ | Gagne du CPU, ajoute de la latence au premier paquet |
| Busy polling | Le thread/kernel attend les descripteurs sans attendre l'IRQ | Réduit le réveil mais consomme un cœur dédié |
| NUMA / IOMMU | Nœud mémoire proche du CPU / traduction DMA pour l'isolation | Mémoire distante = latence ; IOMMU désactivé = risque de sécurité |
| PCIe | Lien série entre CPU et NIC, mesuré en largeur et génération | Un lien saturé ou partagé avec le stockage crée du jitter |

### Schéma : de la fibre à l'application

```text
fibre -> PHY/MAC -> parser RSS -> DMA dans ring Rx
                                      |
                                 MSI-X ou NAPI poll
                                      v
                         softirq NET_RX -> pile IP/TCP/UDP -> socket
                                      |
                                      v
                                 application (read/recvmsg)

sortie : app -> send() -> qdisc -> ring Tx -> DMA -> MAC/PHY -> fibre
         (chaque étage a une file ; la plus lente fixe le p99)
```

> **En production / hedge fund** : Sur un serveur de trading, on fige volontairement la topologie : NIC sur le nœud NUMA du CPU chaud, une IRQ par queue sur un cœur isolé, coalescing réduit ou désactivé sur la file critique, `irqbalance` maîtrisé. Ces réglages se versionnent et se testent sous charge, car un upgrade de pilote ou de firmware peut changer les noms de queues et les compteurs.
>
> **Erreur de débutant** : Désactiver `irqbalance` sans distribuer les IRQ à la main, ou augmenter les rings pour masquer un CPU trop lent : on transforme un drop visible en latence de plusieurs millisecondes.
>
> **À savoir expliquer** : Pourquoi `ethtool -S` et `/proc/net/softnet_stat` se lisent en **deltas corrélés au débit** : un drop isolé peut être bénin, un `time_squeeze` qui croît pendant une rafale est déjà un incident.

Une carte réseau moderne est un système à part : PHY/MAC, moteur DMA, rings de descripteurs, filtres, moteur RSS, horodatage matériel et files de réception/transmission. Le paquet arrive dans un **ring** (buffer circulaire) ; la NIC écrit les données en mémoire par **DMA** sans passer par le CPU, puis signale un événement. Le kernel récupère les descripteurs, construit les `sk_buff`, traverse la pile réseau et dépose les données dans le socket. Chaque copie, chaque interruption et chaque réveil de thread ajoute de la latence et de la variance.

**RSS** (*Receive Side Scaling*) calcule un hash sur les en-têtes et distribue les flux vers plusieurs queues matérielles. Chaque queue peut être associée à une IRQ et à un cœur. **RPS** fait le même travail en software pour les NIC qui n'ont pas assez de queues ; **RFS** ajoute la localité applicative ; **XPS** choisit le cœur d'émission. Un mauvais mapping envoie tout le trafic sur un cœur, crée des accès NUMA distants ou fait traiter une IRQ sur un cœur occupé par l'application. Le résultat est un p99 dégradé et un CPU à 100 % sur un seul cœur.

Le **coalescing** regroupe plusieurs paquets avant d'interrompre le CPU : il améliore le débit et réduit les interruptions, mais ajoute de la latence. Pour un flux de trading, on le réduit ou on le désactive sur les queues critiques, au prix d'un CPU plus sollicité. Le **busy polling** (`SO_BUSY_POLL`, polling mode driver) fait tourner un thread ou le kernel pour vérifier les descripteurs sans attendre une interruption ; il réduit la latence au prix d'un cœur dédié et d'une consommation énergétique plus élevée. Le **NAPI** alterne interruption et polling pour éviter une tempête d'IRQ ; ses paramètres (`net.core.netdev_budget`, `netdev_budget_usecs`) influencent la queue.

**NUMA** : la NIC est attachée à un nœud PCIe ; la mémoire, les queues et les threads doivent être sur le même nœud pour éviter les accès distants. Vérifiez `lstopo`, `numactl -H`, `cat /sys/class/net/<if>/device/numa_node`. **IOMMU** protège la DMA et permet le VFIO, mais ajoute parfois de la latence ; mesurez avant de le désactiver, et ne le faites jamais sans analyse de sécurité.

### 2.0.1 Pipeline NIC détaillé

Une NIC moderne se lit comme un pipeline :

1. **PHY/MAC** : sérialisation/désérialisation, FEC, engrais de trame (preamble/SFD), contrôle CRC. Pour un paquet de 64 octets sur 25 Gbit/s, la sérialisation dure `84 octets × 8 / 25 Gbit/s ≈ 27 ns` (preamble + IFG inclus) ; sur 10 Gbit/s, ~67 ns. En store-and-forward, la NIC attend la trame complète avant de la présenter au pipeline ; en cut-through, elle commence à transmettre après quelques dizaines d'octets, ce qui réduit la latence de manière significative sur les gros paquets mais expose aux erreurs de trame.
2. **Parser et classification** : extraction des en-têtes, calcul du hash RSS (Toeplitz sur les 4-tuples), filtres (MAC, VLAN, ntuple, flow director, aRFS), compteurs, politiques de priorité/PFC. C'est aussi le point où la NIC peut marquer, échantillonner (sFlow/ERSPAN) ou horodater matériellement.
3. **Fetch des descripteurs et DMA** : la NIC lit les descripteurs d'un ring, effectue les écritures DMA des données dans les buffers, puis écrit des descripteurs de complétion (writeback) avec le statut et la longueur. Les écritures PCIe sont *posted* : le CPU ne les attend pas, mais leur ordre et leur cohérence sont garantis par des barrières et le writeback du descripteur.
4. **Signalement** : MSI-X (message signalled interrupt) déclenche une vectorielle par queue, ou bien la NIC attend un délai de coalescing. Si l'interruption est désactivée (mode NAPI), le polleur découvre les complétions sans attendre.
5. **Transmission** : l'application remplit un buffer, le driver construit un descripteur Tx (souvent avec checksum offload, segmentation TSO), sonne la porte (doorbell MMIO), la NIC lit les données par DMA via PCIe, les segmente, ajoute les en-têtes et transmet. La complétion Tx revient plus tard ; un nettoyage tardif peut saturer les queues d'émission (`tx_timeout`, `tx_dropped`).

Le **PCIe** est un lien commuté : chaque transaction a un coût (TLP, complétion, crédits) et la bande utile dépend de la génération et de la largeur (`Gen3 x8 ≈ 7,9 Go/s`, `Gen4 x16 ≈ 31,5 Go/s` avec l'encodage 128b/130b). À 100 Gbit/s plein duplex (12,5 Go/s par direction), il faut au moins Gen4 x8 ou Gen5 x4, et le trafic mémoire (descripteurs, données, writeback) s'ajoute. Vérifiez `LnkSta` avec `lspci -vv` plutôt que la capacité du slot, et évitez de partager la zone PCIe avec un GPU ou du stockage bavard.

### 2.0.2 Descripteurs, rings et DMA : mécanique et pièges

Un **ring** est un tableau circulaire de descripteurs avec deux index : le producteur (NIC en Rx, driver en Tx) avance et écrit, le consommateur (driver en Rx, NIC en Tx) lit puis rend le descripteur. La communication se fait par un bit de propriété et une porte (doorbell). Un descripteur typique fait 16 ou 32 octets ; pour 4 096 entrées, le ring pèse 64–128 Ko, ce qui impacte le cache et la TLB lorsque le driver le parcourt.

Points d'implémentation et pièges :

- **Buffers Rx séparés des descripteurs** : un MTU 1 500 tient dans 2 Ko (page order-0) ; un jumbo 9 000 exige ~16 Ko ou des buffers composés, ce qui complique le chemin et peut casser timestamping ou GRO. Choisissez le MTU selon le plus petit paquet critique et les switchs traversés.
- **Refill** : rendre rapidement les descripteurs consommés. Un refill en rafale vide le ring et la NIC jette des paquets (`rx_no_buffer_count`, `rx_missed_errors`, `rx_out_of_buffer`) ; un refill trop agressif coûte du CPU. Les page pools et buffers recyclés réduisent ce coût.
- **DMA mapping** : avec IOMMU, des mappings courts et nombreux remplissent l'IOTLB et provoquent des *miss* coûteux. Réutiliser des buffers pré-mappés est souvent plus décisif qu'un réglage de coalescing.
- **Bundles et alignement** : les pilotes récents regroupent plusieurs paquets par descripteur (stride/multi-buffer) pour amortir le fetch, au prix de mémoire et d'un changement de localisation des timestamps. Un ring aligné sur les lignes de cache évite le *false sharing* entre producteur et consommateur.

### 2.0.3 RSS, RPS, RFS, XPS, aRFS : qui décide de la queue et du cœur

- **RSS** (matériel) : la NIC calcule un hash Toeplitz (généralement) et choisit une queue via la **RETA** (indirection table). Un flux TCP ou UDP garde la même queue tant que la table ne change pas ; les paquets d'un même flux restent ordonnés. Vérifiez la table avec `ethtool -x <if>` et la taille avec `ethtool -l <if>`. Un nombre de queues plus petit que les cœurs, ou une RETA biaisée, concentre les flux.
- **RPS** (logiciel) : si la NIC n'a pas assez de queues, le driver/NAPI répartit les paquets vers les cœurs via `/sys/class/net/<if>/queues/rx-*/rps_cpus`. RPS coûte une IPI et un passage de `sk_buff` entre cœurs : utile pour le débit, souvent nuisible pour la latence. Sur un flux critique, préférez régler RSS et l'affinité plutôt que d'empiler RPS.
- **RFS** : oriente RPS vers le cœur qui a traité le flux (table de flux `/proc/sys/net/core/rps_flow_cnt`), ce qui améliore la localité du cache applicatif. Utile sur un serveur multi-flux, inutile ou contre-productif sur un flux unique et critique.
- **aRFS** : variante matérielle de RFS (programmation de règles dans la NIC), supportée par certains couples NIC/kernel ; son activation dépend du pilote et du firmware.
- **XPS** : choisit la queue Tx et le cœur en fonction du socket émetteur (`/sys/class/net/<if>/queues/tx-*/xps_cpus`). Sur un flux d'ordres, XPS évite qu'un thread sur le nœud 0 utilise une queue Tx rattachée au nœud 1. Vérifiez que les tables XPS correspondent aux cœurs réels et ne se recouvrent pas.
- **Hash et polarisation** : plusieurs flux peuvent tomber sur la même queue par hasard (collision) ou parce que leurs 4-tuples sont identiques (NAT, même port source). Mesurez la distribution par queue (`ethtool -S` par queue si disponible, ou compteurs eBPF), pas seulement le total. Un flux critique peut être explicitement épinglé par une règle ntuple/flow director si le pilote le permet, avec un plan de repli.

### 2.0.4 IRQ, MSI-X, NAPI et affinité

Chaque queue dispose d'un vecteur MSI-X ; `/proc/interrupts` montre les lignes `eth0-TxRx-0`, `mlx5_comp0@pci:...` etc. Vérifiez trois choses : l'IRQ est-elle activée sur le bon CPU (`smp_affinity_list` et l'affinité effective), le CPU est-il sur le même nœud NUMA que la NIC et la mémoire, et le taux d'IRQ par seconde est-il compatible avec le budget CPU. `irqbalance` déplace périodiquement les IRQ pour équilibrer la charge ; sur un chemin critique, il peut défaire un placement soigneux au milieu d'une session. Désactivez-le pour les IRQ concernées ou utilisez `IRQBALANCE_BANNED_INTERRUPTS`.

**NAPI** alterne : à la première interruption, le driver désactive l'IRQ de la queue et planifie une *softirq* (`NET_RX_SOFTIRQ`). Le polleur récupère les paquets jusqu'à épuisement du budget (`net.core.netdev_budget`, défaut 300 par passage, et `netdev_budget_usecs` ~2 ms) puis réactive l'IRQ. Si le budget est atteint avant que le ring soit vide, `softnet_stat` incrémente `time_squeeze` : c'est le signe d'un CPU qui ne suit pas, même si le débit moyen semble tenir. Si le travail dépasse le contexte softirq, il bascule sur `ksoftirqd/N`, ce qui ajoute de l'ordonnancement et de la latence. Répartir les IRQ sur des cœurs dédiés évite que le softirq entre en concurrence avec l'application.

`/proc/net/softnet_stat` contient une ligne par CPU avec des colonnes hexadécimales : processed, dropped, time_squeeze, cpu_collision, received_rps, flow_limit_count, puis des compteurs plus récents. Lire `dropped` et `time_squeeze` en premier ; un `dropped` non nul sur un CPU actif est un incident, pas un détail. `cpu_collision` signale une contention sur la réception.

### 2.0.5 Coalescing, busy polling et réglages associés

Le **coalescing** (interrupt moderation) regroupe les complétions avant d'interrompre : `rx-usecs`, `rx-frames`, `rx-usecs-irq`, `tx-usecs`, `adaptive-rx`. Plus les valeurs sont élevées, moins il y a d'IRQ (CPU économisé, débit meilleur) et plus la latence du premier paquet augmente. Sur un flux critique, commencez par `rx-usecs 0` (ou la plus petite valeur supportée) et `adaptive-rx off`, mesurez le CPU et la latence, puis remontez progressivement si le CPU sature. Attention : certains pilotes ignorent ou bornent les valeurs ; vérifiez `ethtool -c` après écriture et `ethtool -C` pour modifier, et testez le comportement au redémarrage (les réglages ne sont pas toujours persistants).

Le **busy polling** (`SO_BUSY_POLL` par socket, `net.core.busy_poll`/`busy_read` globaux, `napi_defer_hard_irqs` et `gro_flush_timeout` côté driver) fait attendre le thread applicatif ou le kernel dans une boucle de poll pendant un temps borné. Effets :

- Latence de réveil réduite (pas d'IRQ ni de migration de tâche à attendre).
- CPU consommé même à vide ; sur un cœur isolé et dédié, c'est acceptable, sur un cœur partagé c'est nuisible.
- Interaction avec le coalescing : si l'IRQ est différée et que le thread poll, le paquet peut être traité avant l'IRQ ; si le thread ne poll pas (socket non configuré), le paquet attend le délai de coalescing. Configurez les deux ensemble.
- `SO_BUSY_POLL` ne s'applique qu'aux réceptions sur le socket ; pour l'émission, le coût est dans le chemin `sendmsg` et le driver, pas dans le busy poll.

### 2.0.6 NUMA, mémoire et IOMMU

La NIC est rattachée à un complexe racine PCIe qui appartient à un nœud NUMA. Vérifiez `cat /sys/class/net/<if>/device/numa_node` (peut valoir -1 si l'information n'est pas exposée) et la topologie via `lstopo`. Les buffers DMA, les rings et les buffers applicatifs doivent être alloués sur ce nœud ; un accès mémoire distant ajoute latence et consomme de la bande passante inter-socket. `numactl --localalloc` ou `mbind`/`set_mempolicy` aident, mais le **first-touch** détermine le placement des pages anonymes : allouez et touchez les buffers depuis le thread qui les utilisera. Les transparent huge pages réduisent les défauts de page et la pression TLB ; vérifiez qu'elles ne créent pas de pauses de compaction (`/proc/vmstat`, `compact_stall`). La bande passante mémoire agrégée peut être un plafond avant le PCIe : un cœur à 3 GHz ne traite pas plus de paquets que la mémoire ne peut en fournir.

L'**IOMMU** (VT-d/AMD-Vi) traduit les adresses DMA : il apporte l'isolation et permet le VFIO, au prix de marches de tables et d'invalidations IOTLB. Mappings persistants et caches IOTLB dimensionnés limitent le surcoût. Le mode `iommu=pt` réduit le coût mais retire la protection : ne l'activez qu'avec une analyse de menace explicite. Une faute DMAR/IOTLB dans `dmesg` est un bug de mapping ou une attaque, jamais un réglage de performance ; ne désactivez pas l'IOMMU sur une machine multi-tenant ou exposée.

### 2.0.7 Files d'attente du noyau : backlog, txqueuelen et qdisc

Entre le ring NIC et la socket, le noyau possède d'autres files qu'il faut savoir lire et borner :

- **Backlog d'entrée par CPU** : après le polling NAPI et le hook TC ingress, les paquets sont empilés sur une file par cœur avant le traitement IP/TCP, bornée par `net.core.netdev_max_backlog` (défaut 1 000). Un dépassement incrémente la colonne 2 (`dropped`) de `/proc/net/softnet_stat` : ce n'est **pas** un drop de ring NIC. `net.core.dev_weight` (défaut 64) fixe le nombre maximal de paquets traités par appel du poll NAPI sur un cœur (un paquet agrégé par GRO compte pour un) ; augmentez-le pour absorber une charge par paquet élevée, mais il allonge le temps passé en softirq.
- **Ingress qdisc** : `tc qdisc add dev eth0 handle ffff: ingress` n'est pas une file d'attente mais un point d'accroche pour des filtres et du policing (drops, comptage, redirection) avant la pile protocolaire. Un paquet retardé ne doit pas l'être ici : l'ingress qdisc ne bufferise pas.
- **Queue d'émission** : `txqueuelen` (défaut 1 000, selon le pilote) borne la file de l'interface, et `net.core.default_qdisc` choisit la discipline appliquée aux **nouveaux** périphériques (souvent `fq_codel` sur les distributions récentes, `pfifo_fast` ailleurs). Pour un périphérique déjà en service, changez la discipline en direct avec `tc qdisc replace dev eth0 root fq_codel` (ou `fq`, `etf`, `taprio`) : modifier le sysctl ne remplace pas le qdisc existant. Une file d'émission plus courte réduit la latence de queue mais augmente les drops si la contre-pression (TSQ, pacing, `SO_TXTIME`) ne suffit pas ; une file plus longue absorbe les rafales au prix du bufferbloat.

```bash
cat /proc/net/softnet_stat        # colonnes hexa : processed, dropped, time_squeeze, ...
cat /proc/softirqs | grep -E 'NET_RX|NET_TX'
sysctl net.core.netdev_budget net.core.netdev_budget_usecs net.core.dev_weight
sysctl net.core.netdev_max_backlog net.core.default_qdisc
ip -s link show eth0
tc qdisc show dev eth0
tc -s qdisc show dev eth0
ip link set dev eth0 txqueuelen 1000
tc qdisc replace dev eth0 root fq_codel
```

Lisez ces compteurs en **deltas** et corrélez-les au débit : un `dropped` softnet qui croît signale que le CPU ne vide pas le backlog (ou que `netdev_max_backlog` est trop bas) ; un `time_squeeze` qui croît signale que NAPI épuise `netdev_budget` (ou `netdev_budget_usecs`) avant d'avoir vidé le ring. Les deux se corrigent d'abord en répartissant les flux et les IRQ, ensuite seulement en augmentant un budget. La table complète des paramètres et de leurs pièges est en **annexe D.11**.

## 2.1 Rings, drops et diagnostic

Un ring trop petit provoque des **drops** au niveau NIC ou kernel (`rx_missed_errors`, `rx_no_buffer_count`, `rx_dropped`, `tx_dropped`). Un ring trop grand augmente la latence de queue et la mémoire. Dimensionnez selon le débit en rafale et le temps de traitement, puis surveillez les compteurs. `ethtool -S <if>` expose les compteurs du pilote ; `ip -s link` et `ss -ti` complètent la vision. Un drop peut être silencieux pour l'application : un flux de market data qui saute un numéro de séquence est déjà un incident.

Commandes de diagnostic (à adapter au pilote et au laboratoire) :

```bash
ethtool -i eth0
ethtool -g eth0
ethtool -c eth0
ethtool -l eth0
ethtool -S eth0 | grep -Ei 'drop|miss|error|pause|fifo'
cat /proc/interrupts | grep -E 'eth0|mlx|ixgbe|ice'
ls /sys/class/net/eth0/queues/
cat /sys/class/net/eth0/device/numa_node
numactl -H
```

Un **IRQ imbalance** se voit dans `/proc/interrupts` : une queue reçoit beaucoup plus que les autres, ou toutes les IRQ tombent sur le CPU 0. Vérifiez que `irqbalance` ne déplace pas les IRQ critiques, ou fixez l'affinité manuellement. Pour les flux critiques, isolez les cœurs (`isolcpus`, `nohz_full`, `rcu_nocbs`) et dédiez un cœur au polling. Ne mélangez pas sur le même cœur l'IRQ, le thread applicatif et les tâches système.

### 2.1.1 Dimensionner un ring avec des chiffres

Un ring de `N` descripteurs de `B` octets absorbe une rafale d'environ `N×B`. Avec `R` le débit de traitement, le temps de vidange est `N×B/R`. Exemple : 4 096 × 2 Ko = 8 Mo, vidés en ~6,2 ms à 1,3 Go/s. Si la NIC reçoit 1,25 Go/s (10 Gbit/s) et que le traitement absorbe 1,0 Go/s, le ring se remplit en `8 Mo / 0,25 Go/s = 32 ms` avant le premier drop : c'est la marge achetée. À 25 Gbit/s (3,125 Go/s) avec le même traitement de 1,0 Go/s, la marge tombe à `8 Mo / 2,125 Go/s ≈ 3,8 ms` ; avec 512 descripteurs (1 Mo), elle est 8 fois plus faible. Pour la latence, préférez 512–2 048 descripteurs avec polling et IRQ dédiée ; pour les rafales, 2 048–4 096 avec un CPU qui suit. Surveillez l'occupation du ring plutôt que sa taille : un ring à moitié plein double l'attente. `ethtool -G` peut être arrondi ou refusé : relisez `ethtool -g` et vérifiez le nombre de queues (`ethtool -l`).

### 2.1.2 Lire les compteurs de drops sans se tromper

| Compteur | Où | Signification | Action |
|---|---|---|---|
| `rx_missed_errors` | `ethtool -S`, `ip -s link` | FIFO/ring Rx plein, paquet non écrit | Agrandir ring, réduire coalescing, vérifier CPU/IRQ |
| `rx_no_buffer_count` / `rx_out_of_buffer` | `ethtool -S` (nom variant) | Pas de buffer/descripteur libre au moment de l'arrivée | Refill, page pool, ring, affinity |
| `rx_dropped` | `/sys/class/net/*/statistics/` | Drop dans la pile kernel (protocole, socket, mémoire) | Vérifier `netstat -s`, `ss`, mémoire, rmem |
| `rx_fifo_errors` | `ethtool -S`/`ip -s link` | Débordement FIFO NIC | Ring, lien, pause frames, débit |
| `rx_crc_errors` / `rx_length_errors` | `ethtool -S` | Erreur physique/trame | Câble, SFP, MTU, pause |
| `tx_dropped` / `tx_timeout` | `ethtool -S`, `dmesg` | Queue Tx saturée ou bloquée | `ethtool -g`, qdisc, complétions Tx, driver |
| `time_squeeze` | `/proc/net/softnet_stat` (colonne 3) | Budget NAPI épuisé avant ring vidé | Plus de CPU/queues, budget, coalescing |
| `dropped` (softnet) | `/proc/net/softnet_stat` (colonne 2) | Backlog plein / CPU en retard | Affinité, charge, RPS, ring |

Règle de lecture : un drop isolé au démarrage ou lors d'un flap est bénin ; un drop qui croît pendant la session ou qui s'accompagne d'un `time_squeeze` croissant est un incident. Corrélez toujours le compteur avec le débit et le CPU au même instant, sinon vous ne distinguez pas une rafale d'une saturation lente.

### 2.1.3 Matrice de réglage par profil

| Profil | Coalescing | Ring | RSS/RPS | IRQ | Busy poll | Isolation | MTU |
|---|---|---|---|---|---|---|---|
| Market data ultra-faible latence | `rx-usecs 0`, adaptive off | 512–1 024 | RSS 1 flux/queue, RPS off | 1 IRQ/queue, cœur dédié | Oui, cœur dédié | `isolcpus`, `nohz_full` | 1 500 (aligné switch) |
| Ordres (latence + fiabilité) | faible ou 0 | 1 024–2 048 | RSS, RFS off, XPS aligné | dédiée, pas d'irqbalance | souvent oui | isolement partiel | 1 500 |
| Market data en rafale | faible, adaptatif | 2 048–4 096 | RSS + 1 queue/CPU | dédiée | selon CPU | oui sur cœurs critiques | 1 500 |
| Débit bulk / replay | modéré/haut | 4 096 | RSS + RPS/RFS | partagée équilibrée | non | non | 1 500 ou jumbo si tout le chemin |
| VM / conteneur | par défaut ou modéré | défaut | RSS dans la VM, RPS si besoin | passthrough/VF | non | selon hyperviseur | aligné |
| Observabilité/diagnostic | modéré | défaut | défaut | non isolée | non | non | 1 500 |

Chaque changement doit être testé seul, avec la même charge et un rollback. Une matrice n'est pas une recette : un pilote peut ignorer une option, et le meilleur réglage dépend du firmware et du switch.

### 2.1.4 Cas de panne typiques et diagnostic

- **IRQ toutes sur le CPU 0** : vérifiez `/proc/interrupts`, `effective_affinity_list` et `irqbalance` ; corrigez par `smp_affinity_list`.
- **Drops NIC à CPU 40 %** : IRQ concentrées, ring trop petit pour une rafale, refill en retard, ou pause frames/pertes physiques. Vérifiez la répartition par cœur, `ethtool -S`, puis `softnet_stat`.
- **Pics réguliers toutes les N ms** : coalescing, watchdog, `irqbalance`, kswapd ou tâche périodique (monitoring, KVM). Corrélez avec `mpstat`, `perf sched` et les logs.
- **Latence croissante avec les flux ou les queues** : collisions RSS, RFS saturé, verrous, accès NUMA distants ou saturation PCIe/mémoire. Comparez cœurs, nœuds et distribution par queue.
- **Paquets manquants silencieux ou `tx_timeout`** : ajoutez une vérification de séquence applicative ; pour Tx, inspectez `dmesg`, `ethtool -S` et `tc -s qdisc show dev <if>`.
- **Bonding/teaming** : au basculement, la queue critique peut suivre un slave mal réglé ; testez le failover et documentez chaque slave.

## 2.2 TP 2 : Audit RSS, IRQ et équilibrage

**Objectif** : à partir d'un relevé synthétique, calculer la charge par CPU, détecter un déséquilibre et proposer une nouvelle affinité.

```python
from __future__ import annotations

from collections import Counter


queues = {
    "eth0-TxRx-0": {"cpu": 0, "packets": 1_200_000},
    "eth0-TxRx-1": {"cpu": 0, "packets": 1_150_000},
    "eth0-TxRx-2": {"cpu": 2, "packets": 120_000},
    "eth0-TxRx-3": {"cpu": 3, "packets": 110_000},
}
cpu_count = 8
by_cpu: Counter[int] = Counter()
for queue in queues.values():
    by_cpu[queue["cpu"]] += queue["packets"]

total = sum(by_cpu.values())
max_cpu, max_packets = by_cpu.most_common(1)[0]
used = [cpu for cpu, packets in by_cpu.items() if packets > 0]
min_packets = min(by_cpu[cpu] for cpu in used)
imbalance_pct = round((max_packets - min_packets) / max_packets * 100, 1)
target = round(total / cpu_count)
rebalance = {
    name: {"from": data["cpu"], "to": i % cpu_count}
    for i, (name, data) in enumerate(sorted(queues.items()))
}
print(f"total_paquets={total} cpus_utilises={len(used)}/{cpu_count}")
print(f"par_cpu={dict(sorted(by_cpu.items()))}")
print(f"cpu_chaud={max_cpu} desequilibre_pct={imbalance_pct}")
print(f"cible_par_cpu={target}")
print(f"affinite_proposee={ {name: v['to'] for name, v in rebalance.items()} }")
```

**Travail demandé** :

1. Pourquoi les queues 0 et 1 sur le même CPU créent-elles un déséquilibre même si la NIC a quatre queues ? Quel rôle joue RSS ?
2. Modifiez le script pour lire un fichier `/proc/interrupts` réel et calculer la répartition par IRQ. Quelles précautions de parsing ?
3. Proposez une politique d'affinité pour 8 cœurs : quels cœurs pour les IRQ, le polling, l'application et les tâches système ? Justifiez.
4. Le ring reçoit des drops en rafale mais le CPU est à 40 %. Quelles causes possibles et quelles mesures ?
5. Pourquoi le coalescing peut-il améliorer le débit et dégrader le p99 ? Comment le vérifier ?

**Résultat attendu** : `total_paquets=2580000 cpus_utilises=3/8`, `par_cpu={0: 2350000, 2: 120000, 3: 110000}`, `cpu_chaud=0 desequilibre_pct=95.3`, `cible_par_cpu=322500`, puis une proposition d'affinité répartie. Le script est un outil d'audit ; la configuration réelle doit être testée avec un rollback.

### Lecture pas à pas des commandes et du TP 2

| Commande / étape | Ce qu'elle montre | Indicateur attendu | Piège |
|---|---|---|---|
| `ethtool -i eth0` | Pilote, firmware, bus PCI | Version connue et versionnée | Un pilote non listé invalide la reproductibilité |
| `ethtool -g eth0` | Taille actuelle et max des rings | Ring suffisant pour la rafale | Un grand ring masque un CPU en retard |
| `ethtool -l eth0` | Queues/ canaux supportés et actifs | Cohérent avec le nombre de cœurs dédiés | Demander plus de queues que de cœurs utiles crée de la contention |
| `ethtool -S eth0 \| grep ...` | Compteurs du pilote | Deltas nuls sur les drops critiques | Noms de compteurs variables selon le pilote/firmware |
| `cat /proc/interrupts \| grep eth0` | Répartition des IRQ par CPU | Charge étalée sur les cœurs prévus | Toutes les IRQ sur CPU 0 = goulot évident |
| `cat /sys/class/net/eth0/device/numa_node` | Nœud NUMA de la NIC | Identique au nœud des buffers applicatifs | Valeur `-1` = information non exposée, ne concluez pas |
| Script du TP : `Counter` par CPU | Somme les paquets par cœur | `cpu_chaud=0`, déséquilibre `95,3 %` | Un CPU chaud n'est pas forcément un drop : croisez `%soft` et `time_squeeze` |
| `affinite_proposee` | Répartit les 4 queues sur 0..3 | Cœurs dédiés, pas de surcharge | Ne changez jamais l'affinité en pleine session sans test ni rollback |

En incident réel, la séquence est : constater le symptôme (drops, p99, latence), localiser le CPU chaud avec `/proc/interrupts` et `mpstat -P ALL`, vérifier le ring (`ethtool -g`) et les compteurs (`ethtool -S`), puis une seule modification à la fois (ring, coalescing, affinité, canal) avec retour arrière. Le TP vous fait pratiquer l'audit de répartition : les quatre queues existent, mais si deux d'entre elles tombent sur le CPU 0, la NIC multi-queue ne sert à rien.

### Dépannage

- **Toutes les IRQ sur le CPU 0** : vérifiez `irqbalance`, l'affinité manuelle et la politique de la NIC.
- **Drops NIC sans CPU saturé** : ring trop petit, rafale, pause frames, ou coalescing/NAPI mal réglé.
- **Latence qui augmente avec le nombre de queues** : accès NUMA distants ou contention sur les locks ; vérifiez le placement mémoire et les cœurs.

## 2.3 Quiz

1. Quel est le rôle de RSS, et en quoi diffère-t-il de RPS/RFS ?
2. Pourquoi le coalescing est-il un compromis débit/latence ?
3. Quels compteurs regarder pour détecter des drops ?
4. Pourquoi le placement NUMA d'une NIC et d'un thread compte-t-il ?
5. Que risque-t-on en désactivant l'IOMMU pour gagner quelques microsecondes ?

> **À retenir**
> Le chemin NIC est un pipeline de **rings, DMA, IRQ et queues**. Le bon réglage est un placement cohérent : une queue, une IRQ, un cœur et une NUMA, avec des compteurs de drops et une mesure de tail latency.
<!-- DETAIL:FIN -->
