# Avant-propos : mode d'emploi

Ce cours s'adresse aux ingénieurs systèmes, SRE/DevOps, platform engineers et développeurs d'un hedge fund ou d'une société de trading à haute fréquence qui veulent comprendre et maîtriser le **chemin réseau de bout en bout**. Il part du kernel Linux et des cartes réseau, puis descend vers le polling, le kernel bypass, l'horodatage et la conception d'une infrastructure à faible latence. L'objectif n'est pas de collectionner des options `sysctl`, mais de savoir **où naît la latence**, comment la mesurer, quel compromis coûteux est justifié et comment exploiter le système sans perdre l'observabilité ni la sécurité.

Le fil rouge est une plateforme de trading colocalisée : flux de market data multicast, passerelle d'ordres, NIC multi-queues, CPU isolés, horodatage matériel et supervision. Chaque module ajoute une couche : budget de latence, configuration NIC/IRQ, tuning TCP/UDP, kernel bypass, PTP, capture et diagnostic, architecture, sécurité, capacité et runbook. Les exemples sont exécutables avec Python 3.10 ; les commandes `ethtool`, `tc`, `perf`, `tcpdump`, `ptp4l` et `dpdk` sont présentées dans des blocs non exécutés et doivent être testées dans un laboratoire dédié.

> **Avertissement**
> Les manipulations réseau, les changements de pilote, le kernel bypass, le VFIO et les optimisations bas niveau peuvent couper l'accès au serveur ou exposer des paquets à des composants non fiables. Travaillez sur une machine de laboratoire, avec accès console, sauvegarde de configuration et fenêtre de rollback. Ne désactivez jamais les mécanismes de sécurité d'un poste de production sans analyse de risque.

**Durée** : environ 40 heures, TP inclus, plus 2 heures d'examen blanc, dont un chapitre de préliminaires de 1 h 30 à 2 h. **Niveau** : intermédiaire à avancé, avec une passerelle pour les profils non spécialistes du matériel. **Prérequis** : Linux, TCP/IP, ligne de commande, notions de CPU/caches et de programmation Python. Aucune connaissance préalable de DMA, de rings, de RSS, de NAPI, de PTP ou de DPDK n'est supposée : le chapitre **0 : Préliminaires** explique ces notions avec des schémas et des mots simples.

**Si vous n'êtes pas spécialiste du matériel réseau**, commencez par le chapitre 0 en entier, puis gardez-le ouvert comme référence. Si vous connaissez déjà NIC, DMA, IRQ et kernel bypass, parcourez son auto-évaluation (P.11) et passez directement au Module 1.

## Parcours et travaux pratiques

| Module | Contenu | TP / atelier |
|---|---|---|
| **0 : Préliminaires : les bases réseau et kernel indispensables** | Trajet d'un paquet, vocabulaire, unités et pps, NIC/DMA/PCIe, rings, RSS et IRQ, NAPI, kernel et copies, pages/TLB/hugepages, NUMA, IOMMU, idée du kernel bypass, outils | 30 min de manipulations guidées (P.10) |
| **1 : Fondations et budget de latence** | Latence, débit, jitter, queues, tail latency, mesure, décomposition du chemin | TP 1 : budget et percentiles |
| **2 : NIC, PCIe, DMA, queues et IRQ** | Rings, RSS, RPS/RFS/XPS, affinity, NUMA, IOMMU, coalescing, NAPI, busy poll | TP 2 : audit RSS/IRQ |
| **3 : TCP/UDP et tuning socket** | `TCP_NODELAY`, buffers, BDP, `SO_BUSY_POLL`, timestamping, pacing, zerocopy, GRO/GSO | TP 3 : dimensionnement BDP |
| **4 : Kernel bypass et frameworks** | DPDK, AF_XDP, RDMA/RoCE, Onload, io_uring, eBPF/XDP, VFIO, hugepages | TP 4 : capacité poll-mode |
| **5 : Horodatage et PTP** | TSC, PHC, hardware timestamping, PTP/NTP, drift, leap seconds, smearing | TP 5 : offsets et dérive |
| **6 : Capture et diagnostic** | tcpdump, tshark, AF_PACKET, eBPF, perf, ftrace, drops, RTT, histogrammes | Atelier : analyse de traces |
| **7 : Architecture du chemin critique** | Topologie, queues, CPU pinning, NUMA, redondance, multicast, colocation, switch | Atelier : conception |
| **8 : Sécurité et isolation** | IOMMU/VFIO, capabilities, eBPF, segmentation, DDoS, firmware, fail-open/closed | Atelier : menace et durcissement |
| **9 : Capacité et benchmarks** | pps, bande passante, PCIe, mémoire, tail latency, charge reproductible, capacity model | TP 6 : capacité réseau |
| **10 : Projet réel et runbook** | Migration, validation, observabilité, incident, rollback, revue | Atelier final |

Les corrigés des TP, ateliers et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie (C) et un aide-mémoire de commandes et de code (D).

> **Comment lire les modules**
> Chaque module commence par un encadré « Vue d'ensemble » : une image et un schéma pour comprendre l'idée avant le vocabulaire. Vient ensuite le tableau « Prérequis et vocabulaire », puis le mécanisme détaillé, les chiffres, le TP et le quiz. Si un paragraphe vous perd, revenez à l'encadré « En clair » et au schéma : le reste du module n'est qu'une précision de cette image.

## Les principes directeurs

1. **La latence se mesure de bout en bout.** Une optimisation locale peut déplacer le goulot sans améliorer le p99 ; mesurez au point d'entrée et au point de sortie, avec la même horloge ou une horloge synchronisée.
2. **Le kernel n'est pas l'ennemi : c'est un coût à comprendre.** Copies, interruptions, ordonnancement et verrous ont un prix ; le kernel bypass a lui aussi un prix en complexité, sécurité et observabilité.
3. **Une queue, un cœur, une NUMA.** Le placement des IRQ, des threads et de la mémoire détermine souvent plus que le réglage d'un buffer.
4. **Le débit n'est pas la latence.** Un lien sature en débit peut avoir une latence correcte ; un lien peu chargé peut avoir une queue et un jitter catastrophiques.
5. **Mesurez la queue, pas seulement le service.** Le temps d'attente dans les buffers, les drops et les retransmissions racontent ce que la moyenne cache.
6. **Le kernel bypass est un choix d'architecture.** Il isole des cœurs, complique la supervision et la sécurité, et doit être justifié par un budget de latence.
7. **Le temps est une donnée de sécurité et de conformité.** Une horloge fausse fausse les mesures, les audits et les décisions de trading.
8. **La redondance se teste.** Deux liens, deux NIC et deux chemins ne valent que si le basculement est mesuré et documenté.
9. **La sécurité reste une propriété du système.** Le polling et le VFIO ne doivent pas contourner l'isolation, les permissions ou la traçabilité.
10. **Un runbook vaut mieux qu'un héros.** Documentez les diagnostics, les seuils, le rollback et les contacts avant l'incident.

À la fin du cours, vous devez être capable de décomposer une latence réseau, dimensionner des queues et des buffers, choisir un modèle kernel/bypass, vérifier une synchronisation PTP, concevoir un chemin critique redondé et sécurisé, et préparer un runbook de production.

# Préliminaires : Les bases réseau et kernel indispensables

Ce chapitre est une **passerelle** entre ce que vous connaissez déjà (Linux, les processus, les sockets, TCP/IP, le code) et le vocabulaire matériel du reste du cours : NIC, DMA, ring, MSI-X, RSS, NAPI, NUMA, IOMMU, poll mode, AF_XDP, DPDK, RDMA. Il ne suppose aucune connaissance de microarchitecture réseau. Il ne répète pas non plus les bases : chaque notion est reliée à ce que vous faites déjà au quotidien, puis expliquée par un schéma, un ordre de grandeur et une erreur fréquente.

**Durée conseillée : 1 h 30 à 2 h**, plus 30 min pour les manipulations de la section P.10. Lisez-le une première fois sans chercher à tout retenir, puis revenez-y dès qu'un sigle du cours vous échappe. Les chiffres sont des ordres de grandeur : votre matériel, votre noyau et votre trafic les déplacent.

> **Comment lire ce chapitre**
> - Une notion suit toujours le même ordre : ce que vous connaissez déjà, ce qui se passe réellement, un schéma, un exemple chiffré, l'erreur fréquente et le lien avec le trading.
> - Les schémas sont volontairement simplifiés : ils montrent le trajet et les files d'attente, pas un plan à l'échelle.
> - Les commandes sont à exécuter sur une machine de test. Lisez la sortie avant de conclure.

## P.1 Le trajet d'un paquet, vu de l'extérieur

### Ce que vous connaissez déjà

Côté programme, tout paraît simple : vous avez un socket, vous appelez `recv()` et vous recevez des octets. Côté réseau, vous savez qu'un paquet traverse des routeurs et des switches. Entre les deux, il y a une zone que beaucoup d'ingénieurs traitent comme une boîte noire : la carte réseau, le bus PCIe, la mémoire, les interruptions et le noyau.

### Ce qui se passe réellement

Suivons **un seul paquet** depuis la fibre jusqu'à votre variable C ou Python.

![Vue d'ensemble du trajet d'un paquet, en réception et en émission, avec les files d'attente possibles](assets/01-trajet-paquet.svg)

```text
 CÔTÉ MATÉRIEL                                                   CÔTÉ LOGICIEL
 ─────────────                                                   ────────────
 fibre
   │  signal optique / électrique
   ▼
 [PHY] désérialise les bits, corrige les erreurs (FEC)
   │
   ▼
 [MAC] reconnaît la trame, vérifie le CRC, applique les filtres
   │   calcule un hash (RSS) et choisit une file de réception
   ▼
 [moteur DMA] écrit la trame dans un buffer en RAM
   │   puis met à jour un descripteur dans le ring Rx
   ▼
 ┌─────────────────────────────────────────────┐
 │ RAM : ring Rx + buffers (créés par le pilote)│
 └──────────────────────┬──────────────────────┘
                        │ la NIC signale « travail disponible »
                        │ soit par MSI-X (interruption), soit par polling
                        ▼
                [pilote + NAPI] (softirq)
                        │  dépile les descripteurs, construit un sk_buff
                        ▼
                [pile IP / UDP ou TCP]
                        │  vérifie en-têtes, routage, éventuellement ACK/retransmission
                        ▼
                [socket buffer de votre socket]
                        │  votre processus est réveillé (ou déjà en train de poller)
                        ▼
                [ votre application : recv() ]

 Émission : le chemin inverse.
 app -> send() -> socket -> pile TCP/IP -> qdisc -> ring Tx -> DMA -> NIC -> fibre
```

### Ce que le schéma raconte

Trois idées à retenir, et elles reviennent dans tous les modules :

1. **Le paquet est en mémoire avant que le CPU ne le sache.** La NIC écrit par DMA, sans passer par le processeur. Tout ce qui se passe avant l'interruption ou la découverte par polling fait déjà partie de la latence.
2. **Chaque flèche est un endroit où le paquet peut attendre.** Un ring plein, un softirq qui ne suit pas, un socket buffer gonflé, un processus pas réveillé : autant de files d'attente. Le p99 raconte souvent ces attentes, pas le temps de calcul.
3. **Le chemin n'est pas symétrique.** À l'émission, vous contrôlez le moment où vous appelez `send()` ; à la réception, c'est le matériel et le noyau qui décident quand votre application voit le paquet.

| Étape | Qui travaille | Ce qui peut y attendre | Ordre de grandeur |
|---|---|---|---|
| Traversée de la fibre / du switch | matériel réseau | files de sortie du switch, contention | centaines de ns à qq µs (colocation) |
| PHY + MAC + filtres | NIC | rien de contrôlable, sauf débit | dizaines à centaines de ns |
| DMA + écriture du descripteur | NIC + PCIe | saturation PCIe, crédits | centaines de ns à qq µs |
| Signalement (IRQ ou poll) | NIC → CPU | coalescing, IRQ sur un mauvais cœur | ns si poll, µs si IRQ |
| Pilote + NAPI + pile IP/TCP | kernel | `time_squeeze`, budget NAPI, copies | qq µs à dizaines de µs |
| Réveil de l'application | ordonnanceur | migration, réveil tardif, priorité | µs à ms |
| Traitement applicatif | votre code | vos propres files, allocations | dépend du code |

> **Le réflexe à acquérir**
> Avant de dire « le réseau est lent », demandez-vous : **où** le paquet attend, **qui** le retient, et **combien de copies** il subit. Le reste du cours est une méthode pour répondre à ces trois questions avec des mesures.

## P.2 Le vocabulaire, expliqué comme en cours

Vous n'avez pas besoin de connaître tous ces termes avant de commencer. Servez-vous de ce tableau comme d'un dictionnaire, sans le lire d'un bloc.

### Réseau et mesures

| Terme | Image simple | Définition précise | Piège fréquent |
|---|---|---|---|
| **Débit** | nombre de voitures par heure | événements ou octets traités par seconde | croire que débit élevé = latence faible |
| **Latence** | durée d'un trajet | temps entre un événement et son effet | ne pas dire *quelle* latence on mesure |
| **Jitter** | irrégularité du trajet | variation rapide de la latence | une moyenne stable peut cacher un gros jitter |
| **p99 / p99.9** | « le pire 1 % / 0,1 % » | seuil sous lequel tombent 99 % / 99,9 % des mesures | calculer un p99.9 sur 500 échantillons |
| **Trame** | le colis vu par Ethernet | unité de niveau 2 (L2), avec MAC, EtherType, FCS | confondre trame et paquet |
| **Paquet** | le colis vu par IP | unité de niveau 3 (L3) | oublier l'en-tête Ethernet dans les calculs |
| **MTU** | taille maximale du colis | taille maximale d'une unité de transmission | MTU 1 500 donne des trames de 1 518 octets (1 538 sur le fil avec préambule et IFG) |
| **socket** | la boîte aux lettres de l'application | couple d'adresses et de ports identifiant une extrémité | croire qu'un socket est un objet matériel |
| **TCP** | recommandé avec accusé de réception | flux fiable, ordonné, avec congestion et retransmission | croire que TCP est « gratuit » ou toujours adapté |
| **UDP** | carte postale | datagramme sans garantie ni ordre | oublier que l'application doit gérer pertes et séquences |
| **BDP** | nombre de colis à faire tenir sur la route | `débit × RTT` | dimensionner un buffer sans regarder le BDP |

### Matériel et noyau

| Terme | Image simple | Définition précise | Piège fréquent |
|---|---|---|---|
| **NIC** | le quai de déchargement | carte réseau : PHY, MAC, DMA, queues, filtres, horloge | croire qu'une NIC est un simple convertisseur électrique |
| **PHY / MAC** | l'émetteur / le contrôleur de colis | PHY : signaux ; MAC : trames, CRC, filtres | confondre les deux couches |
| **DMA** | chariot autonome vers la RAM | accès mémoire direct sans le CPU | oublier que le CPU ne voit pas l'écriture sans synchronisation |
| **Descripteur** | fiche de dépôt | petite structure (16–32 octets) décrivant un buffer | « buffer » et « descripteur » sont deux mémoires distinctes |
| **Ring** | tapis roulant circulaire | tableau circulaire de descripteurs avec producteur et consommateur | croire que sa taille = sa latence |
| **IRQ / MSI-X** | sonnette associée à une file | signal matériel qui réveille un cœur, vecteur par queue avec MSI-X | toutes les IRQ sur le CPU 0 |
| **NAPI** | agent qui vide le tapis en boucle | après la première IRQ, le pilote désactive l'IRQ et vide le ring par polling borné | ignorer `time_squeeze` |
| **Coalescing** | attendre quelques colis avant d'appeler | la NIC diffère son interruption pour en regrouper plusieurs | activer le coalescing sur un flux critique |
| **RSS** | répartiteur par hash | la NIC choisit la file d'un flux via un hash des en-têtes | croire qu'un flux unique utilise plusieurs cœurs |
| **RETA** | tableau d'affectation | table hash → numéro de file, configurée dans la NIC | une table biaisée concentre les flux |
| **poll mode** | guetter le tapis en continu | le thread regarde les descripteurs sans attendre d'IRQ | oublier dédier le cœur et prévoir la supervision |
| **NUMA** | deux entrepôts séparés | mémoire locale à un socket ou distante via l'interconnexion | placer la NIC et les buffers sur des nœuds différents |
| **IOMMU** | gardien des accès DMA | traduit et protège les adresses utilisées par la DMA | le désactiver « pour gagner » sans analyse de sécurité |
| **Hugepages** | pages de cahier plus grandes | pages mémoire de 2 Mo ou 1 Go au lieu de 4 Ko | oublier de réserver au démarrage et de vérifier la NUMA |
| **Kernel bypass** | livrer en direct sans passer par le centre de tri | traiter les paquets en espace utilisateur sans traverser la pile réseau | oublier la perte de routage, pare-feu et observabilité |

### Ce que vous savez déjà, traduit en bas niveau

| Ce que vous faites | Ce qui se passe en réalité |
|---|---|
| `recv()` dans votre programme | lecture dans un buffer de socket que le noyau a déjà rempli ; réveil du processus s'il dormait |
| `send()` | copie dans le buffer du socket, file `qdisc`, pilote, descripteur Tx, porte (*doorbell*), puis DMA par la NIC |
| « le paquet est arrivé » | la NIC a écrit la trame en RAM et mis à jour un descripteur ; le noyau ne le sait pas encore |
| « une interruption réseau » | un signal MSI-X envoyé au cœur associé à la file ; il déclenche le pilote et un softirq |
| « mon processus a été réveillé » | l'ordonnanceur a choisi un CPU et changé de contexte : cette décision coûte du temps et pollue caches et TLB |
| `malloc()` | allocation dans une page mémoire ; si la page n'a jamais été touchée, un défaut de page s'ajoute au chemin |
| « j'ai lu les données » | elles étaient peut-être dans le cache du CPU, dans la LLC, dans une autre tuile du socket, ou en DRAM locale ou distante |
| « le flux est réparti sur 8 cœurs » | vrai pour 8 flux ; un flux unique reste sur une seule file RSS, donc un seul cœur |

## P.3 Compter comme un réseau : débits, tailles, pps et latence

### Les unités qui piègent tout le monde

En réseau, on compte en **bits** ; en mémoire, en **octets** (1 octet = 8 bits). Un lien « 10 Gbit/s » transporte `10 / 8 = 1,25 Go/s` utiles au maximum. Un lien 25 Gbit/s : `3,125 Go/s`. Un lien 100 Gbit/s : `12,5 Go/s`. Quand un benchmark affiche « 14 Mpps », c'est **des paquets par seconde**, pas des bits : sans la taille moyenne, ce chiffre ne dit rien.

Le coût d'un paquet sur le fil ne se résume pas à sa charge utile :

```text
trame Ethernet = en-tête L2 (14) + charge utile (46 à 1500) + FCS (4)
sur le fil     = préambule/SFD (8) + trame + IFG (12)
               = trame + 20 octets de surcoût « fil »

petit paquet : charge utile 46 (trame 64)  -> 84 octets sur le fil
MTU 1500     : charge utile 1500 (trame 1518) -> 1538 octets sur le fil
```

D'où la formule de débit en paquets, avec la **taille de trame** (en-tête L2 + charge utile + FCS) :

```text
pps ≈ débit_en_bits_par_seconde / (8 × (taille_trame + 20))
```

| Lien | Trame 64 octets (Mpps) | Trame 256 octets (Mpps) | Trame 1 500 octets (Mpps) |
|---|---:|---:|---:|
| 10 Gbit/s | 14,88 | 4,53 | 0,81 |
| 25 Gbit/s | 37,20 | 11,33 | 2,03 |
| 100 Gbit/s | 148,81 | 45,32 | 8,13 |

**Exercice mental :** 14 Mpps de trames de 1 500 octets (soit 1 482 octets de charge utile), ce n'est pas « 14 Mpps sur un lien 10 G ». C'est environ `14 × 10^6 × 1520 × 8 ≈ 170 Gbit/s` sur le fil, soit un peu moins de 170 Gbit/s de charge utile. En revanche, 100 Gbit/s en petits paquets de 64 octets demande près de 149 Mpps : le **débit en paquets** est souvent le vrai plafond, pas le « 100 G » du marketing.

### Le BDP : tenir la route

Sur un jeu de construction, le débit n'est pas la vitesse d'un colis mais le nombre de colis qui peuvent être « en vol » en même temps. Cette quantité s'appelle le **BDP** (*Bandwidth-Delay Product*) :

```text
BDP = débit × aller-retour (RTT)
exemple : 10 Gbit/s × 80 µs = 100 000 octets ≈ 70 segments de 1 448 octets
```

Si la fenêtre TCP est plus petite que le BDP, le débit plafonne même si le lien est libre. Si les buffers sont beaucoup plus grands que le BDP, les paquets s'accumulent et la latence monte : c'est le *bufferbloat*. Le Module 3 revient sur le réglage des buffers avec ce calcul.

### L'échelle des temps, du nanomètre au millième

Ces ordres de grandeur reviennent dans tout le cours. Ils servent à **comparer** un budget, pas à prédire votre machine.

| Événement | Ordre de grandeur |
|---|---|
| Un cycle CPU à 3 GHz | 0,33 ns |
| Temps d'un paquet de 64 octets sur 10 Gbit/s | ~67 ns |
| Traversée d'un switch en colocation | centaines de ns à qq µs |
| DMA d'un paquet + écriture du descripteur | centaines de ns à qq µs |
| Appel système `recv()`/`send()` | ~0,1 à 1 µs |
| IRQ + softirq + pile réseau | qq µs à dizaines de µs |
| Réveil d'un processus + changement de contexte | qq µs à ms selon la charge |
| Retransmission TCP sur timeout | au moins ~200 ms sous Linux (RTO min) |
| Nagle + ACK différé mal combinés | jusqu'à ~40 ms |
| Précision d'une synchronisation PTP matérielle | dizaines de ns à qq µs |

> **À retenir**
> Un budget en microsecondes se compare toujours à des **nanosecondes matérielles**. Une optimisation de code qui gagne 1 µs peut être annulée par une seule retransmission TCP, un réveil tardif ou une page mémoire non touchée.

## P.4 La carte réseau, le DMA et le bus PCIe

### La NIC n'est pas une prise : c'est un pipeline

Imaginez un entrepôt. Le **PHY** est le quai qui transforme le camion en colis ; le **MAC** est le contrôleur qui vérifie l'étiquette et la marchandise (CRC, adresse MAC, filtres) ; le **moteur RSS** est le répartiteur qui décide vers quel tapis envoyer chaque colis ; le **DMA** est un chariot autonome qui range le colis directement dans l'entrepôt (la RAM) sans que l'employé (le CPU) porte quoi que ce soit ; le **ring** est le tapis où chaque emplacement porte une fiche de dépôt (le descripteur) qui dit « le colis est là, il fait tant d'octets, il est prêt ».

```text
 ring Rx (créé par le pilote, en RAM)
 index « tête » (NIC)                               index « queue » (CPU/pilote)
        │                                                    │
        ▼                                                    ▼
 ┌────────┬────────┬────────┬────────┬────────┬────────┐
 │ desc 0 │ desc 1 │ desc 2 │ desc 3 │  ...   │ desc N │
 └───┬────┴───┬────┴───┬────┴───┬────┴────────┴────────┘
     │        │        │        │
     ▼        ▼        ▼        ▼
  buffer   buffer   buffer   buffer     chaque buffer ≈ 2 Ko (une page)
```

![Ring de descripteurs, buffers et DMA : la NIC écrit les trames, le pilote les consomme](assets/02-ring-dma.svg)

**Comment lire ce schéma :**

1. Le pilote a préparé des buffers vides et rempli les descripteurs ; il a donné ces buffers à la NIC.
2. La NIC, à la réception d'une trame, l'écrit par DMA dans le prochain buffer disponible, puis met à jour le descripteur (longueur, statut) et avance l'index « tête ».
3. Le CPU, après une IRQ ou en polling, lit les descripteurs jusqu'à l'index « tête », traite les paquets et rend les descripteurs au côté NIC (*refill*).
4. Si le CPU ne rend pas les descripteurs assez vite, le ring se remplit et la NIC **jette** les paquets suivants : c'est un drop matériel, souvent invisible pour l'application.

**Deux tailles différentes, deux rôles différents :**

- le **ring de descripteurs** contient N fiches de 16–32 octets, soit par exemple 64–128 Ko pour 4 096 entrées ;
- les **buffers** contiennent les données, par exemple 4 096 × 2 Ko = 8 Mo. Un ring « de 4 096 » ne veut pas dire 4 096 octets : demandez toujours de quoi on parle.

**Le compromis du dimensionnement :** un petit ring (512–1 024) garde peu de paquets en attente et favorise la latence, mais supporte mal les rafales ; un grand ring (4 096) absorbe les rafales mais transforme un drop visible en plusieurs millisecondes de latence cachée. Le Module 2 chiffre ce compromis.

### PCIe : le couloir entre la NIC et la RAM

La NIC n'est pas collée au CPU : elle est branchée sur un bus **PCIe** (*Peripheral Component Interconnect Express*). Ce bus est un ensemble de « voies » (*lanes*) série, chacune transporte des bits dans les deux sens. Le débit utile dépend de la génération et du nombre de voies :

| Lien PCIe | Débit utile approximatif par direction |
|---|---|
| Gen3 x8 | ~7,9 Go/s |
| Gen4 x8 | ~15,8 Go/s |
| Gen4 x16 | ~31,5 Go/s |
| Gen5 x4 | ~15,8 Go/s |

Un lien 100 Gbit/s demande 12,5 Go/s par direction : il faut donc au moins du Gen4 x8 ou du Gen5 x4, et le trafic des descripteurs, des *writebacks* et des autres périphériques s'ajoute. Vérifiez la vitesse **réellement négociée** (`LnkSta` dans `lspci -vv`), pas la capacité théorique du connecteur. Un GPU ou un stockage bavard partageant le même contrôleur PCIe peut ajouter du jitter.

### NUMA : la NIC est attachée à un côté du serveur

Sur un serveur à deux sockets, chaque socket a ses propres canaux mémoire. La NIC est branchée sur un contrôleur PCIe rattaché à **un** socket : elle est donc plus proche de la mémoire de ce nœud. Pour connaître ce nœud :

```bash
cat /sys/class/net/eth0/device/numa_node
numactl -H
lstopo --of console
```

Si la NIC est sur le nœud 0 et que votre application ou ses buffers sont sur le nœud 1, chaque accès mémoire traverse l'interconnexion entre sockets : quelques dizaines de nanosecondes de plus par accès, et surtout de la bande passante consommée pour rien. Le Module 7 en fait une règle de conception : **une file, un cœur, un nœud**.

### IOMMU : le gardien des accès DMA

La DMA écrit en mémoire sans passer par le CPU. Sans protection, un pilote ou un processus malveillant pourrait faire écrire la NIC n'importe où. L'**IOMMU** (*Input-Output Memory Management Unit*) joue le rôle de la MMU pour les périphériques : il traduit les adresses fournies par la NIC vers les vraies adresses physiques et vérifie les droits. Il apporte deux choses :

- de la **sécurité** : un périphérique ne peut pas lire ou écrire hors de la zone autorisée ;
- la possibilité de donner un périphérique à un processus utilisateur (**VFIO**), ce qui est la base du kernel bypass.

Le prix est une traduction supplémentaire (cache **IOTLB**) et parfois un surcoût mesurable. Le mode `iommu=pt` réduit ce coût mais retire une partie de la protection : ce n'est pas un réglage anodin. Une faute IOMMU dans `dmesg` est un bug de mapping ou une attaque, jamais « un détail de performance ».

## P.5 Queues, RSS et IRQ : pourquoi votre flux atterrit sur un seul cœur

### L'image du supermarché

Une NIC moderne a plusieurs **queues** de réception (parfois 64, 128…). Chaque queue a sa propre sonnette : une **IRQ MSI-X**. Le système d'exploitation associe chaque IRQ à un cœur. Pour répartir les flux, la NIC calcule un **hash** sur les en-têtes du paquet : typiquement le quadruplet source/destination IP et source/destination port : et utilise une table, la **RETA**, pour transformer ce hash en numéro de file.

```text
 paquet entrant
      │
      ▼
 [ hash(IP src, IP dst, port src, port dst, protocole) ]
      │   même résultat pour tous les paquets d'un même flux
      ▼
 [ RETA : hash → numéro de file ]   (table dans la NIC, lisible avec ethtool -x)
      │
      ├──► file 0 ──► IRQ 37 ──► cœur 0
      ├──► file 1 ──► IRQ 38 ──► cœur 1
      ├──► file 2 ──► IRQ 39 ──► cœur 2
      └──► file 3 ──► IRQ 40 ──► cœur 3
```

![RSS, RETA, files et IRQ : un flux atterrit sur une file et un cœur, pas sur tous les cœurs](assets/03-rss-irq.svg)

**Conséquence capitale, souvent mal comprise :** RSS répartit des **flux**, pas des paquets d'un même flux. Un flux TCP ou UDP unique (même quadruplet) reste sur la même file tant que la RETA ne change pas, donc sur le même cœur. Huit queues ne donnent pas huit cœurs à un flux : elles donnent huit cœurs à huit flux. Pour aller plus vite sur un flux unique, il faut augmenter la capacité d'un cœur, réduire le travail par paquet, ou changer d'architecture (plusieurs flux, traitement spécialisé, etc.).

### Les rôles des sigles voisins

| Mécanisme | Où il agit | En une phrase | Quand s'en servir |
|---|---|---|---|
| **RSS** | NIC, matériel | hash matériel et table RETA vers les files | par défaut sur NIC multi-queues |
| **RPS** | noyau, logiciel | répartit les paquets d'une file vers d'autres cœurs | quand la NIC a trop peu de queues ; coûte un passage entre cœurs |
| **RFS** | noyau | envoie le flux vers le cœur qui l'a traité récemment | localité cache pour beaucoup de flux |
| **XPS** | émission | choisit la file Tx et le cœur selon le socket émetteur | aligner émission et nœud NUMA |
| **aRFS** | NIC + noyau | version matérielle de RFS | si la NIC et le pilote le supportent |
| **NAPI** | pilote/noyau | après la première IRQ, vide le ring par polling borné | toujours, pour éviter la tempête d'IRQ |
| **coalescing** | NIC | attend un délai ou N paquets avant l'IRQ | débit bulk ; à réduire sur un flux critique |
| **busy poll** | socket/noyau | le thread attend les paquets sans dormir | cœur dédié, latence critique |

### Lire la répartition des IRQ

```text
$ grep eth0 /proc/interrupts
           CPU0       CPU1       CPU2       CPU3
 37:  1 200 000          0          0          0   PCI-MSI-edge  eth0-TxRx-0
 38:          0    150 000          0          0   PCI-MSI-edge  eth0-TxRx-1
 39:          0          0    120 000          0   PCI-MSI-edge  eth0-TxRx-2
 40:          0          0          0    110 000   PCI-MSI-edge  eth0-TxRx-3
```

Ici, la file 0 concentre 1,2 million de paquets sur le CPU 0 alors que les autres files sont presque vides. La NIC a bien quatre files, mais le **répartiteur amont** (RSS/RETA ou le switch qui envoie tout sur un seul flux) et l'**affinité des IRQ** font que le travail s'accumule sur un cœur. Le Module 2 apprend à diagnostiquer et corriger cela.

> **Piège classique** : `irqbalance` déplace périodiquement les IRQ pour équilibrer la charge. Sur un cœur critique, il peut défaire un placement soigneux au milieu d'une session. Désactivez-le pour les IRQ concernées ou exilez-les explicitement.

### NAPI, coalescing et busy polling, expliqués en trois images

- **Sans NAPI**, chaque paquet sonne à la porte : beaucoup d'IRQ, beaucoup de réveils, un CPU saturé pour rien.
- **Avec NAPI**, la première sonnette fait entrer l'agent ; il coupe la sonnette et vide le tapis en boucle jusqu'à un budget (`net.core.netdev_budget`, ~300 paquets par passage) puis rend la sonnette. Si le tapis n'est pas vide quand le budget est épuisé, le compteur `time_squeeze` augmente : c'est le signe que le CPU ne suit pas.
- **Le coalescing** fait attendre la NIC avant de sonner : « je sonne quand j'ai 8 paquets ou après 50 µs ». Le débit et le CPU y gagnent, mais le premier paquet attend.
- **Le busy polling** supprime la sonnette : le thread regarde lui-même le tapis en boucle pendant un temps borné. Latence excellente, mais un cœur est occupé même sans trafic.

## P.6 Le noyau : la douane et le centre de tri

### Ce que le noyau fait pour vous

Quand vous utilisez un socket classique, le noyau enchaîne pour chaque paquet une série d'opérations : valider les en-têtes, chercher la route, appliquer les règles de pare-feu, tenir la connexion TCP (numéros de séquence, ACK, fenêtre, retransmission), copier les données dans le bon buffer, réveiller le processus. C'est un service énorme, et c'est précisément ce que le kernel bypass retire.

```text
 chemin classique : plusieurs copies et plusieurs réveils

 NIC ──DMA──► buffer Rx ──copie──► sk_buff ──traitement IP/TCP──► socket buffer
                                                                        │
                                                                        │ copie
                                                                        ▼
                                                                buffer applicatif
```

Chaque copie coûte de la bande passante mémoire et du temps CPU ; chaque changement de contexte coûte des caches froids et un TLB à recharger. Sur un paquet de 64 octets, le coût du chemin noyau peut dépasser plusieurs fois le temps passé sur le fil.

### Les appels système et les réveils

- `recv()` sur un socket bloquant : si aucune donnée n'est prête, le processus s'endort ; quand un paquet arrive, le noyau le réveille. Ce réveil passe par l'ordonnanceur : il peut être retardé par une autre tâche, une IRQ ou une migration.
- `recv()` avec `SO_BUSY_POLL` : le processus tourne dans le noyau en interrogeant la file pendant un temps borné, sans s'endormir.
- `send()` : copie dans le buffer du socket, passage par la discipline de file (`qdisc`) et le pilote, puis DMA. Sur un flux TCP, le noyau peut aussi attendre un ACK, segmenter selon MSS, ou retarder l'envoi à cause de Nagle.

### TCP et UDP, sans mythologie

- **TCP** est un contrat de fiabilité : ordre, accusés de réception, retransmission en cas de perte, contrôle de congestion et de flux. Ce confort se paie en état par connexion, en ACK, en fenêtres et en délais de récupération. Pour un ordre de trading, on le garde souvent, mais on prépare les connexions à l'avance et on désactive Nagle (`TCP_NODELAY`).
- **UDP** est une carte postale : pas de connexion, pas de garantie, pas d'ordre. C'est parfait pour un flux de market data multicast où l'application sait détecter un trou de séquence et récupérer un snapshot. Ce n'est pas « plus rapide » par magie : c'est **moins de travail garanti par le transport**.

### Pourquoi le kernel bypass existe

Si le noyau coûte cher, pourquoi ne pas s'en passer ? Parce qu'il rend aussi des services : routage, pare-feu, TCP, sockets, comptabilité, sécurité, outils de diagnostic. Le kernel bypass est donc un **choix d'architecture** : on gagne des microsecondes en échange de la responsabilité de ces services. Le Module 4 détaille ce compromis ; la section P.8 donne l'intuition avant les outils.

## P.7 Mémoire : pages, TLB, hugepages et NUMA

Vos buffers, vos rings et les paquets eux-mêmes vivent dans une mémoire virtuelle traduite en mémoire physique. Cette traduction a un coût, et ce coût se voit quand le chemin critique alloue ou touche de nouvelles pages.

```text
 adresse virtuelle                      table de pages                     adresse physique
 0x7f3a...  ──► [MMU] ──► PML4 → PUD → PMD → PTE ──►  DRAM (nœud 0 ou 1)
                  ▲
                  │
               [ TLB : cache des traductions récentes ]
```

![TLB, hugepages et NUMA : la couverture mémoire d'une entrée de TLB et le coût d'un accès distant](assets/06-hugepages-tlb.svg)

- Une **page** standard fait 4 Ko. Une **page géante** (*hugepage*) fait 2 Mo ou 1 Go.
- Le **TLB** est un petit cache de traductions. Avec 512 entrées de 4 Ko, il couvre 2 Mo ; avec 512 entrées de 2 Mo, il couvre 1 Go ; avec 512 entrées de 1 Go, il couvre 512 Go. Un pool de plusieurs centaines de Mo en pages de 4 Ko provoque donc des milliers de traductions manquées (*page walks*).
- **First-touch** : une page physique est attribuée au nœud NUMA du cœur qui la touche **la première fois**. Un buffer alloué par le thread principal sur le nœud 0 puis utilisé par un thread du nœud 1 sera distant. Allouez et touchez les buffers depuis le thread qui les utilisera.
- `mlock` / `mlockall` empêchent le swap et le reclaim, mais ne choisissent pas le nœud NUMA.
- **Hugepages** : à réserver tôt (au démarrage ou avec `vm.nr_hugepages`), puis vérifier `/proc/meminfo` (`HugePages_Total`, `HugePages_Free`) et la répartition par nœud. Une réservation tardive échoue souvent à cause de la fragmentation.

> **Lien avec le reste du cours** : un défaut de page ou un *page walk* sur le chemin critique coûte des centaines à des milliers de cycles. C'est la raison des hugepages, de la préallocation et du first-touch dans les Modules 2 et 4.

## P.8 Le kernel bypass en une page

### L'image de départ

Le chemin classique ressemble à un colis qui passe par un centre de tri national : il est sûr, suivi, assuré, mais il traverse des quais, des camions et des formulaires. Le kernel bypass ressemble à un coursier dédié qui récupère le colis directement sur le quai et le livre à votre porte, sans passer par le centre. C'est plus rapide, mais vous devez organiser vous-même la sécurité, le suivi et les imprévus.

```text
 chemin kernel (simple, observable, sécurisé)     chemin bypass (rapide, à construire)
 ───────────────────────────────────────────     ──────────────────────────────────
 NIC ─► DMA ─► ring ─► IRQ/NAPI                   NIC ─► DMA ─► ring ─► polling
   ─► softirq ─► IP/UDP/TCP ─► socket               ─► application (votre boucle)
   ─► réveil ─► application                         (pas de routage, pas de pare-feu,
   (routage, pare-feu, TCP, outils inclus)           pas de TCP : à vous de le gérer)
```

![Comparaison des chemins kernel et kernel bypass : étapes supprimées et responsabilités déplacées](assets/04-kernel-vs-bypass.svg)

### Ce qu'on supprime, ce qu'on perd

On supprime : les interruptions par paquet, les changements de contexte, plusieurs copies mémoire, une partie de l'ordonnancement. On perd : la pile TCP toute prête, le routage et le pare-feu du noyau, `tcpdump` et les compteurs `ip`/`ss` sur le trafic concerné, l'isolation fournie par les sockets et parfois la facilité de mise à jour des pilotes. Un bypass sans plan d'observabilité et de sécurité crée une **boîte noire rapide** : redoutable en incident.

### Les familles d'outils, expliquées simplement

| Approche | Image | Reste-t-il dans le kernel ? | TCP fourni ? | Effort | Quand y penser |
|---|---|---|---|---|---|
| **AF_XDP** | un guichet spécial du kernel avec des rings partagés | oui, via un socket et un programme XDP | non (UDP/IP ou à vous) | moyen | compromis performance/intégration |
| **DPDK** | vous devenez le chauffeur : pilote poll-mode en espace utilisateur | non | non (pile à écrire) | très fort | débit et latence maximaux, équipe dédiée |
| **RDMA / RoCE** | écrire directement dans la mémoire d'une autre machine | non (matériel dédié) | non (verbs) | très fort | cluster maîtrisé, réseau dédié |
| **Onload** | une bibliothèque qui imite les sockets et court-circuite le kernel | partiellement | oui (API socket) | moyen | application déjà en sockets |
| **eBPF / XDP** | un videur programmable à l'entrée | oui, très tôt dans le chemin | non | moyen | filtrage, politique, redirection, observabilité |
| **io_uring** | un guichet plus rapide, mais toujours dans le kernel | oui | oui | faible à moyen | I/O et requêtes, rarement un paquet critique |
| **VFIO** | donner les clés de la NIC à un processus, sous la garde de l'IOMMU | non | non | fort | base technique de DPDK ou d'une VM passthrough |

**Le poll mode**, commun à DPDK et à certaines configurations AF_XDP, consiste à ne plus attendre d'interruption : un cœur dédié vérifie en boucle les descripteurs. On gagne la latence de réveil, on paie un cœur consommé en permanence et de la chaleur. Le nombre de cœurs, la fréquence et les cycles par paquet déterminent la capacité ; le Module 4 donne les calculs.

> **Ce qu'un ingénieur expérimenté doit retenir ici**
> Le kernel bypass n'est pas « le réseau sans le noyau » : c'est un **déplacement de responsabilités** vers votre application. La bonne question n'est jamais « quel framework est le plus rapide ? » mais « quel budget de latence je dois tenir, avec quelles compétences, quelle observabilité et quel plan de secours ? ».

## P.9 Lire les outils sans être expert

Voici les commandes qui reviennent tout au long du cours, avec la question à laquelle chacune répond. Aucune n'est à lancer en production sans comprendre son effet.

| Commande | Question à laquelle elle répond | Ce qu'il faut regarder |
|---|---|---|
| `ip -br link` | quelles interfaces, quel état ? | UP/DOWN, vitesse |
| `ip -s link` | combien d'erreurs et de drops ? | deltas de `RX/TX errors`, `dropped` |
| `ethtool eth0` | vitesse, duplex, état du lien ? | `Speed`, `Duplex`, `Link detected` |
| `ethtool -i eth0` | quel pilote et quel firmware ? | version à archiver |
| `ethtool -l eth0` | combien de queues ? | `Combined` actuel vs max |
| `ethtool -x eth0` | comment le hash est-il réparti ? | RETA, taille des files |
| `ethtool -g eth0` | quelle taille de ring ? | actuel vs max |
| `ethtool -c eth0` | quel coalescing ? | `rx-usecs`, `adaptive-rx` |
| `ethtool -S eth0` | compteurs du pilote | **deltas** de drops, misses, erreurs |
| `grep eth0 /proc/interrupts` | quelle file sur quel cœur ? | déséquilibre évident |
| `cat /proc/net/softnet_stat` | le noyau suit-il le débit ? | colonne `dropped`, `time_squeeze` (hexadécimal) |
| `ss -tin` | état des sockets TCP | `cwnd`, `rtt`, `retrans`, `unacked` |
| `numactl -H` | topologie NUMA | nœuds, distances, mémoire libre |
| `cat /sys/class/net/eth0/device/numa_node` | nœud de la NIC | doit correspondre à vos buffers |
| `perf stat -e cycles,instructions,cache-misses` | où passe le CPU ? | ratios (IPC, misses), pas valeurs brutes |
| `tcpdump -i eth0 -c 100` | quels paquets circulent ? | aveugle sur un chemin bypass : il ne voit pas les paquets qui contournent le noyau |

Deux réflexes de lecture :

1. **Lisez des deltas, pas des valeurs absolues.** Un compteur de drops qui vaut 12 depuis le démarrage est bénin ; un compteur qui passe de 12 à 12 500 en une minute est un incident.
2. **Corrélez toujours un compteur avec le débit et le CPU au même instant.** Un drop sans débit ne dit rien ; un `time_squeeze` qui augmente pendant une rafale désigne un CPU qui ne vide pas le ring assez vite.

## P.10 Manipulation guidée (30 minutes)

Sur une machine Linux de test (VM ou machine dédiée, pas votre poste de production), exécutez ces commandes et notez les réponses. Si une commande n'est pas disponible, notez-le : c'est déjà une information sur l'environnement.

```bash
IF=eth0   # remplacez par le nom de votre interface (voir `ip -br link`)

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

**Questions à vous poser après la manipulation :**

1. Combien de queues la NIC expose-t-elle, et combien de cœurs ?
2. Sur quel cœur tombent les IRQ de l'interface ? Y a-t-il un déséquilibre ?
3. La NIC est-elle sur le même nœud NUMA que la mémoire que vous comptez utiliser ?
4. Le ring actuel est-il loin du maximum ? Le coalescing est-il activé ?
5. Les hugepages sont-elles réservées ? Combien, et sur quel nœud ?
6. Si vous deviez isoler un flux critique, quels cœurs réserveriez-vous à l'IRQ, au polling, à l'application et au système ?

## P.11 Auto-évaluation

Répondez sans regarder, puis vérifiez les éléments de réponse en P.12.

1. Pourquoi un paquet est-il déjà en mémoire avant que le noyau ne le sache ?
2. Quelle est la différence entre un descripteur et un buffer dans un ring ?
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

## P.12 Éléments de réponse

1. La NIC écrit la trame dans un buffer par **DMA**, puis met à jour un descripteur et avance l'index ; le noyau ne l'apprend qu'à l'IRQ suivante ou lors de son polling.
2. Le **descripteur** est une petite fiche (16–32 octets) qui décrit le buffer ; le **buffer** est la zone mémoire où la trame est réellement écrite (souvent 2 Ko).
3. Le ring se remplit ; la NIC n'a plus de buffer libre et **jette** les paquets suivants (drops matériels : `rx_missed_errors`, `rx_no_buffer_count`, etc.).
4. Le hash RSS se calcule sur le quadruplet du flux ; tous les paquets d'un même flux ont le même hash, donc la même file et le même cœur tant que la RETA ne change pas.
5. Le pilote a atteint son budget de polling (`netdev_budget`) sans vider le ring : le CPU n'absorbe pas le débit ou les rafales.
6. Le coalescing regroupe les interruptions (débit et CPU), mais il retarde la notification du **premier** paquet du groupe, ce qui augmente la latence et le p99 sur un flux peu dense.
7. `25 / 8 = 3,125 Go/s`, soit 3 125 000 000 octets utiles par seconde au maximum.
8. `10^10 / (8 × 84) ≈ 14,88 Mpps` (84 = 64 octets de trame + 20 octets de surcoût sur le fil).
9. Le BDP = débit × RTT, la quantité d'octets « en vol » nécessaire pour remplir le lien. Si la fenêtre est plus petite que le BDP, l'émetteur attend les ACK et le débit est plafonné.
10. La première écriture dans une page virtuelle déclenche l'attribution d'une page physique sur le nœud NUMA du cœur qui fait ce premier accès ; les accès suivants héritent de ce placement.
11. Il supprime interruptions, changements de contexte et copies mémoire ; il fait perdre la pile TCP du noyau, le routage, le pare-feu, `tcpdump` et les compteurs standards, et déplace l'exploitation et la sécurité vers l'application.
12. Parce que sans traduction IOMMU, un processus utilisateur qui pilote la NIC par DMA peut lire et écrire n'importe quelle adresse physique : ce serait un accès équivalent à root.

> **À retenir**
> - Un paquet est écrit en RAM par la NIC **avant** toute intervention du CPU ; le trajet est une succession de files, et le p99 est souvent la somme de leurs attentes.
> - RSS répartit des **flux** entre des files et des cœurs ; un flux unique reste sur un cœur, avec une IRQ, un ring et un nœud NUMA.
> - Le noyau fournit des services coûteux (copies, réveils, TCP, routage, sécurité) ; le kernel bypass les échange contre de la latence, à condition de les reconstruire et de les superviser.
> - Au-delà du vocabulaire, retenez trois questions : **où le paquet attend-il, qui le retient, et combien de fois est-il copié ?**

# Module 1 : Fondations et budget de latence

> **Objectifs**
>
> - Décomposer la latence d'un message en étapes mesurables et distinguer latence, débit, jitter et tail latency.
> - Comprendre l'effet des files d'attente, de la charge et des chemins chauds sur le p99/p999.
> - Construire un budget de latence par composant et savoir quelle mesure instrumenter.
> - Réaliser le TP 1 : calculer des percentiles et vérifier un budget de bout en bout.

**Durée** : 4 h · **Prérequis** : Linux, TCP/IP, notions de CPU et de statistiques · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

### Vue d'ensemble

Vous savez déjà mesurer un temps d'exécution : vous lancez un chronomètre et vous regardez une moyenne. En réseau à faible latence, ce réflexe devient trompeur pour une raison simple : **un paquet ne subit pas seulement un temps de traitement, il passe aussi du temps dans des files d'attente**. Imaginez un service de livraison : préparer un colis prend cinq minutes, mais si deux cents colis attendent devant l'ouvrier, le client attendra des heures. La « moyenne de préparation » ne dit rien de ce que vit le client.

Deux images à garder en tête :

- **Le service** : le temps où l'on travaille réellement sur votre paquet (décoder, mettre à jour un carnet, décider).
- **L'attente** : le temps où le paquet est assis dans une file (ring, socket, buffer applicatif) en attendant son tour.

La latence totale est la somme des services **et** des attentes tout au long du chemin. C'est pour cela que le **p99** compte plus que la moyenne : il décrit les moments où une file s'est formée.

```text
   service        attente        service        attente        service
 [ traitement ] [ dans le ring ] [ décodage ] [ file applicative ] [ décision ]
      ↑               ↑               ↑                 ↑              ↑
   quelques ns     µs à ms          qq µs           µs à ms          qq µs
   l'addition de plusieurs petites attentes domine souvent le total
```

Retenez enfin qu'un système est un ensemble de **files en cascade** : ring de la NIC, file du noyau, socket buffer, file applicative. Le p99 final reflète souvent **la première file qui sature**, pas le code que vous avez optimisé.

![Charge ouverte et charge fermée : en boucle ouverte, les envois continuent pendant un gel et la latence mesurée reste honnête](assets/07-charge-ouverte-fermee.svg)

### Prérequis et vocabulaire

**Prérequis** : Linux de base (processus, fichiers, `top`), notions TCP/IP (paquet, port, RTT), savoir lire une moyenne et un pourcentage. Aucun calcul de files d'attente n'est supposé connu : les formules utiles sont rappelées ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Latence | Temps entre un événement (tick reçu, ordre émis) et son effet observable | C'est la grandeur achetée par la colocation et le matériel dédié |
| Débit | Nombre d'événements ou d'octets traités par seconde | Un système peut tenir le débit et rater la latence (ou l'inverse) |
| Jitter | Variation rapide de la latence autour de sa tendance | Perturbe les seuils, les timeouts et la régularité d'exécution |
| Tail latency | Latence des percentiles élevés (p99, p999), pas la moyenne | Un p99 à 10 ms décide souvent de la perte d'une opportunité |
| Service vs attente | Temps de traitement effectif vs temps passé dans une file | Optimiser le code ne sert à rien si la file domine |
| Loi de Little | `L = λ × W` : éléments en système = débit × temps moyen | Contrôle de cohérence entre compteurs et temps mesuré |
| Charge ouverte | Requêtes envoyées à cadence imposée, indépendamment des réponses | Seule façon de révéler la vraie queue sous débit cible |
| Coordinated omission | Biais qui oublie les requêtes qui auraient dû partir pendant un gel | Sous-estime la queue de plusieurs ordres de grandeur |
| Budget de latence | Répartition chiffrée et versionnée par étage (NIC, kernel, app, réseau) | Sert à arbitrer et localiser un dépassement, pas à communiquer un chiffre marketing |

### Schéma : le chemin d'un événement de marché

```text
tick exchange
  | propagation + switch + NIC       (budget réseau/physique)
  v
DMA -> ring NIC -> IRQ/NAPI -> pile kernel -> socket
  |                                          (budget kernel)
  v
décodage -> carnet -> décision -> risk -> sérialisation
  |                                          (budget application)
  v
socket -> TCP/UDP -> qdisc -> NIC Tx -> switch -> exchange
  ^
  | temps d'attente dans CHAQUE file : c'est la somme des queues
  | qui fabrique le p99, pas la seule moyenne des temps de service
```

> **En production / hedge fund** : Le budget de latence est un document d'ingénierie revu comme un contrat : chaque étage a un propriétaire, un instrument de mesure et une marge. En entretien ou en revue d'architecture, on attend que vous sachiez dire *où* vous mesurez et *quelle horloge* vous utilisez, pas seulement « on est à 200 µs ».
>
> **Erreur de débutant** : Comparer deux p99 pris sur des fenêtres, des charges ou des points de capture différents, ou moyenner des percentiles entre machines. Un percentile ne s'additionne pas et ne se moyenne pas.
>
> **À savoir expliquer** : Pourquoi un système à 100 µs de moyenne et 10 ms au p99 n'est pas un système à 100 µs : la latence est une distribution, et le p99 est la somme des temps de service *plus* les attentes dans les files.

La **latence** est le temps entre un événement et son effet observable : réception d'un paquet de market data, envoi d'un ordre, accusé de réception. Le **débit** est le nombre d'événements par seconde. Le **jitter** est la variation de latence ; la **tail latency** décrit les percentiles élevés (p99, p999), souvent ceux qui font perdre une opportunité ou déclenchent un comportement anormal. Une moyenne basse peut cacher une queue catastrophique : un système à 100 µs en moyenne et 10 ms au p99 n'est pas un système à 100 µs pour un trader.

Le chemin d'un paquet traverse plusieurs domaines : le **média et le switch** (série, propagation, files de sortie, QoS), la **NIC** (réception, DMA, ring, coalescing), le **PCIe** (transfert vers la mémoire), le **kernel** (IRQ, NAPI, pile réseau, copies, socket, ordonnanceur), puis l'**application** (parsing, logique, sérialisation, envoi). Chaque étape a un coût nominal et une variance. La latence totale est la somme des temps de service **plus les temps d'attente** dans les files. C'est pourquoi un composant rapide mais saturé peut dominer le p99.

La **loi de Little** relie le nombre moyen d'éléments dans un système `L`, le débit `λ` et le temps moyen `W` : `L = λ × W`. Si une file contient 1 000 messages et que le débit est de 100 000 messages/s, le temps moyen d'attente est de 10 ms, même si le service ne prend que quelques microsecondes. La **théorie des files** montre que l'attente explose quand l'utilisation approche 100 % : à 90 % de charge, la queue est déjà plusieurs fois le temps de service. Pour la latence, il faut donc dimensionner avec de la marge et mesurer la **profondeur de file**, pas seulement le CPU.

La **mesure** doit être définie : quel timestamp, quelle horloge, quel point de capture, quel échantillon, quelle fenêtre. Un p99 calculé sur 100 messages n'a pas la même signification que sur 10 millions. Utilisez des histogrammes (HDR, Prometheus, eBPF) et conservez les unités. Séparez les mesures **matérielles** (NIC/PHC), **kernel** (socket, drops), **applicatives** et **externes** (réponse exchange). Comparez toujours une distribution avant/après sur la même charge et la même topologie.

### 1.0.1 Théorie des files : M/M/1, M/D/1 et intuition réseau

La notation de Kendall `A/S/c/K` décrit un système : arrivées (`A`), temps de service (`S`), nombre de serveurs (`c`), capacité (`K`). Les modèles servent à **raisonner les ordres de grandeur**, pas à prédire un p99 de production : le trafic de marché est corrélé, en rafale, et les temps de service ne sont pas exponentiels.

Pour un serveur unique avec arrivées de Poisson et service exponentiel (M/M/1), d'utilisation `ρ = λ/μ` (λ = débit, μ = capacité de service), les formules classiques donnent :

- `L = ρ / (1 − ρ)` éléments en moyenne dans le système ;
- `W = 1 / (μ − λ)` temps de séjour moyen ;
- `Wq = ρ / (1 − ρ) × 1/μ` attente moyenne en file ;
- `Lq = ρ² / (1 − ρ)` éléments en file.

Le modèle **M/D/1** (service déterministe) divise l'attente par deux environ : `Wq = ρ / (2(1 − ρ)) × 1/μ`. C'est déjà une leçon d'ingénierie : réduire la **variance** du temps de service (batching, préallocation, chemin sans allocation) vaut souvent plus qu'augmenter le débit nominal. Le modèle général **M/G/1** (Pollaczek–Khinchine) montre que l'attente dépend du second moment du service : `Wq = λ·E[S²] / (2(1 − ρ))`. Un composant avec un temps de service moyen de 10 µs mais des pics à 100 µs coûte bien plus cher à 80 % de charge qu'un composant régulier à 12 µs.

Ordre de grandeur pour un service `1/μ = 10 µs` :

| Utilisation ρ | Wq M/M/1 | Wq M/D/1 | Lecture |
|---|---|---|---|
| 0,50 | 10 µs | 5 µs | marge confortable |
| 0,80 | 40 µs | 20 µs | début de sensibilité aux rafales |
| 0,90 | 90 µs | 45 µs | queue ×9 le service |
| 0,95 | 190 µs | 95 µs | toute variation amplifiée |
| 0,99 | 990 µs | 495 µs | inacceptable sans priorité |

Au-delà de 90 %, chaque point d'utilisation supplémentaire multiplie l'attente : un dimensionnement à 70 % en pointe n'est pas du gaspillage. Les files réelles sont en cascade (ring NIC → NAPI → socket → file applicative) et le p99 final reflète le **premier étage saturé** : mesurer la profondeur de chaque file explique souvent la queue plus vite qu'un profilage CPU.

### 1.0.2 Loi de Little et application aux systèmes réels

La loi de Little `L = λ × W` est une identité de conservation valable pour tout système stable en régime permanent, sans hypothèse sur les distributions. Elle relie trois observables faciles à mesurer séparément : le nombre moyen d'éléments en attente, le débit moyen et le temps moyen passé. Elle permet des **contrôles de cohérence** : si `ss -ti` indique 4 Mo en file de réception, un débit de 10 Gbit/s (1,25 Go/s) implique un temps de vidange moyen de `4 Mo / 1,25 Go/s ≈ 3,2 ms`. Si l'application annonce 300 µs de traitement, il y a contradiction : soit le débit réel diffère, soit la file n'est pas vidée assez vite, soit la mesure de temps ne couvre pas le même système.

Applications concrètes : un ring NIC de 4 096 descripteurs × 2 Ko (8 Mo) rempli à 50 % à 1,3 Go/s implique ~3 ms d'attente ; 200 messages en file à 50 000 msg/s impliquent 4 ms, même si la logique prend 5 µs ; la même loi donne `BDP = débit × RTT` pour les bits en vol (module 3). `L` doit être mesuré dans le **même périmètre** que `λ` et `W`, en régime stable : c'est un test de cohérence, jamais une preuve unique.

### 1.0.3 Percentiles, taille d'échantillon et coordinated omission

Un percentile est une statistique d'ordre. Conséquences quantitatives : avec 1 000 échantillons, le p99 est à 10 points du maximum et très instable ; pour un p999, viser `n ≥ 1000 / (1 − q)` observations dans la queue, soit ~1 000 000 échantillons pour une garantie sérieuse (10 000 à 100 000 donnent déjà un ordre de grandeur). Un p99 « par minute » sur 6 000 messages est bruité, un p99 horaire lisse un incident de 30 s : conservez les deux.

Le **coordinated omission** est l'erreur de mesure la plus fréquente. Un générateur en boucle fermée envoie une requête, attend la réponse, puis envoie la suivante. Si le système gèle 100 ms, aucune requête n'est planifiée pendant ce temps : les requêtes qui **auraient dû** partir ne sont jamais comptées, et la queue est sous-estimée de plusieurs ordres de grandeur. Exemple : 1 requête/ms pendant 1 s (1 000 requêtes), 900 réponses en 1 ms puis gel de 100 ms suivi de 100 requêtes en 1 ms. Mesure naïve : p99 = p999 = 1 ms. Corrigée (date d'émission prévue) : les requêtes touchées s'étagent jusqu'à ~100 ms, p99 ≈ 10 ms et p999 ≈ 90–100 ms. Remède : boucle **ouverte** à débit imposé, timestamp d'émission prévu conservé, et vérification que le générateur tient lui-même la charge.

### 1.0.4 Domaines d'horloge et protocole de mesure

Quatre domaines cohabitent : le **TSC** (cycles CPU, à vérifier `constant_tsc`/`nonstop_tsc` et la synchronisation inter-sockets), `CLOCK_MONOTONIC` (monotone, fréquence asservie par adjtimex), `CLOCK_REALTIME` (peut sauter sur `settimeofday` ou pas PTP, à ne jamais utiliser pour une durée locale) et le **PHC** de la NIC, à convertir vers l'application via `phc2sys` ou les paires de conversion de `SO_TIMESTAMPING`. Entre deux machines, l'erreur résiduelle de synchronisation fait partie du résultat : ±2 µs sur une mesure de 10 µs, c'est 20 % d'incertitude ; sur 500 ns, la mesure n'a pas de sens.

**Protocole de mesure minimal** : 1) définir la latence exacte (service, ingestion, aller-retour) et ses bornes ; 2) nommer chaque point de capture (timestamp NIC, entrée kernel, entrée/sortie application, exchange) ; 3) documenter la charge (débit, profil de rafale, tailles, mix, perte, durée de palier) ; 4) documenter les horloges (source, offset, dérive, holdover) ; 5) fixer boucle ouverte, fréquence, durée, warm-up et répétitions ; 6) archiver kernel, firmware, driver, version, CPU, Turbo, NUMA, IRQ, switch, MTU ; 7) publier percentiles, histogramme, dépassements, distribution par cœur/queue/flux et incertitude. **Caractériser la charge** : un débit moyen ne suffit pas ; documentez inter-arrivées (régulier, Poisson, rafales), taille de rafale, mix et saisonnalité. Injecter le même débit moyen en trois profils (régulier, Poisson, rafales de 1 ms) révèle la vraie sensibilité de la queue.

### 1.0.5 Pièges statistiques et erreurs classiques de benchmark

- **Moyenne de percentiles** : le p99 moyen de 10 machines n'est pas le p99 global ; seuls des histogrammes fusionnables (HDR, DDSketch, t-digest, buckets identiques) le donnent correctement.
- **Bimodalité** : deux populations (cache chaud/froid, cœur rapide/lent) rendent moyenne et p50 trompeurs ; tracez l'histogramme.
- **Biais de survie** : n'inclure que les requêtes qui ont répondu exclut les timeouts, donc les pires cas ; comptez aussi les échecs.
- **Sélection et fenêtre** : un p99 sur 2 000 messages n'est pas comparable à un p99 sur 2 000 000 ; indiquez toujours `n`, la fenêtre et l'unité (stockage en ns).
- **Warm-up et observateur** : séparez cold start et régime établi ; `strace`, logs synchrones, pcap et eBPF coûteux changent la latence, mesurez leur overhead.
- **Auto-corrélation** : 10 mesures dans la même minute ne sont pas indépendantes (température, Turbo, voisins) ; répétez sur des fenêtres espacées.
- **Mauvais étage** : gagner 5 µs sur le kernel quand la file applicative ajoute 2 ms est inutile ; attribuez la queue avant d'optimiser.
- **Référence omise** : un A/B valide ne change qu'une variable et conserve charge, topologie et graine de trafic.

## 1.1 Décomposer le chemin et poser un budget

Un budget de latence est un contrat par composant : par exemple 250 µs de NIC/PCIe, 400 µs de kernel/socket, 300 µs d'application, 120 µs de switch et 250 µs de marge pour un total de 1 320 µs. Le budget doit être **mesuré** et **versionné** ; il sert à arbitrer un achat, un kernel bypass ou une optimisation. Si le p99 dépasse le budget, identifiez le composant qui contribue à la queue avant de changer un réglage.

Sources fréquentes de latence et de jitter :

| Source | Symptôme | Première vérification |
|---|---|---|
| File de sortie switch | p99 corrélé au débit, drops | Compteurs QoS, pause frames, buffer |
| Coalescing NIC | latence ajoutée par paquets | `ethtool -c`, IRQ, ring |
| IRQ sur un mauvais cœur | jitter, CPU saturé | `/proc/interrupts`, affinity, `irqbalance` |
| NUMA distant | accès mémoire lents | `numactl`, `lstopo`, topologie |
| Copies kernel/user | CPU et cache pressure | `perf`, `strace`, `MSG_ZEROCOPY` |
| Buffer trop petit | retransmissions, pertes | `ss -ti`, `ethtool -S`, drops |
| Ordonnanceur | réveils tardifs | `isolcpus`, priorité, `SCHED_FIFO` |
| Horloge non synchronisée | mesures incohérentes | `chronyc tracking`, `pmc` |

### 1.1.1 Construire un budget par étage, pas une moyenne globale

Un budget utile est une **table d'allocation** où chaque ligne a un propriétaire, une mesure et une marge, obtenue en mesurant chaque segment sur une charge de référence. Exemple pour un flux d'ordres (application → NIC) :

| Étage | p50 | p99 mesuré | Budget p99 | Instrument |
|---|---|---|---|---|
| Application (sérialisation, risk) | 18 µs | 75 µs | 90 µs | horloge monotone, spans |
| Syscall + socket send | 6 µs | 30 µs | 40 µs | eBPF/tracepoint |
| Pile TCP + qdisc | 12 µs | 60 µs | 80 µs | `SO_TIMESTAMPING`, `tcp_probe` |
| DMA + NIC Tx | 8 µs | 25 µs | 40 µs | timestamp NIC émission |
| Switch + propagation | 35 µs | 55 µs | 70 µs | timestamp switch/exchange |
| Marge globale | — | — | 80 µs | réserve rafale/incident |
| **Total** | ~79 µs | ~245 µs | **400 µs** | bout en bout |

Deux règles : les p99 **ne s'additionnent pas naïvement** (indépendants, le total est sous la somme ; corrélés par une même rafale ou pause CPU, il peut la dépasser) et la marge absorbe l'écart test/production. Chaque ligne doit avoir des timestamps distincts, sinon l'attribution sera fausse. Le budget se **versionne** (date, kernel, firmware, switch, charge, résultat, décision) et se distingue du **SLO** externe : le budget interne localise la responsabilité, le SLO se mesure côté client/exchange.

### 1.1.2 Arbitrer un dépassement : méthode d'attribution

Face à un p99 qui dépasse le budget : 1) **vérifier la mesure** (horloges, points de capture, coordinated omission, échantillon, charge comparable) ; 2) **localiser l'étage** dont le p99 croît avec le débit ou la profondeur de file ; 3) **séparer service et attente** : si l'attente domine, le problème est le dimensionnement ou la rafale, pas le code ; 4) **chercher la corrélation** avec un cœur (IRQ/NUMA), le débit (file), un flux ou une heure ; 5) **expérimenter une variable à la fois** avec rollback ; 6) **décider** entre optimiser le service, réduire sa variance (préallocation, batch, sans verrou) ou déplacer la charge (RSS, partitionnement, instances).

## 1.2 Mesurer des percentiles sans se tromper

Un percentile est une **estimation** : selon la méthode (nearest-rank, interpolation linéaire), les valeurs diffèrent légèrement. Pour comparer des systèmes, fixez la méthode et la fenêtre. Pour une SLA, documentez le percentile, la fenêtre et le seuil. Pour un incident, regardez la distribution complète et les événements extrêmes, pas seulement la moyenne. Les histogrammes à buckets fixes sont agrégables ; les moyennes de percentiles ne le sont pas.

Le TP suivant utilise une méthode **nearest-rank** : pour `q` pour cent, on trie les valeurs et on prend l'indice `ceil(q/100 × n) - 1`. C'est simple, reproductible et suffisant pour un budget. En production, préférez un histogramme natif ou un outil qui conserve les buckets et permet d'agréger plusieurs instances.

### 1.2.1 Comparer les méthodes : nearest-rank, interpolation, histogrammes

- **Nearest-rank** : retourne une valeur observée. Défini pour tout `n`, robuste, facile à expliquer. Il est enclin à sauter à la valeur suivante quand un seul point entre ou sort de l'échantillon, surtout dans les queues.
- **Interpolation linéaire** (type numpy/Excel) : interpole entre deux observations voisines ; donne une valeur plus lisse mais qui n'a jamais été observée, et dépend de la convention exacte (inclusive/exclusive). Ne mélangez jamais deux implémentations dans une même série.
- **Histogramme à buckets fixes** : stocke des compteurs par intervalle. Fusionnable par addition (`sum` des buckets) si les frontières sont identiques. La précision est bornée par la largeur du bucket ; les frontières doivent être choisies autour du budget (pas de bucket 1 ms quand le budget est 80 µs).
- **Histogrammes log-linéaires (HDR)** : précision relative constante sur une plage dynamique ; adapté à la latence (sub-µs à secondes) et à la fusion entre instances. Attention à la précision près de zéro et au coût mémoire.
- **DDSketch / t-digest** : résumés fusionnables avec garantie d'erreur relative ; utiles pour les flux à très forte cardinalité, mais le résultat reste une estimation avec une erreur bornée à documenter.

Règle de choix : si le résultat sert à une **décision d'ingénierie**, utilisez un histogramme fusionnable et gardez les buckets ; si le résultat sert à illustrer un échantillon unique, nearest-rank suffit. Dans tous les cas, stockez la méthode, le nombre de valeurs, la fenêtre et l'unité avec le chiffre.

### 1.2.2 Vérifier un modèle de file avec du calcul

Le script suivant met en regard M/M/1 et M/D/1 pour un temps de service donné et vérifie la loi de Little. Il est exécutable en Python 3.10 avec la bibliothèque standard.

```python
from __future__ import annotations


service_us = 10.0
print(f"service_us={service_us:.1f}")
print("rho   Wq_MM1_us  Wq_MD1_us  Lq_MM1  Lq_MD1  Little_ok")
for rho in (0.50, 0.80, 0.90, 0.95, 0.99):
    wq_mm1 = rho / (1 - rho) * service_us
    wq_md1 = rho / (2 * (1 - rho)) * service_us
    lq_mm1 = rho * rho / (1 - rho)
    lq_md1 = rho * rho / (2 * (1 - rho))
    lam = rho / service_us
    w_mm1 = 1 / (1 / service_us - lam)
    little_ok = abs(lq_mm1 - lam * (w_mm1 - service_us)) < 1e-9
    print(
        f"{rho:4.2f}  {wq_mm1:10.1f}  {wq_md1:10.1f}  "
        f"{lq_mm1:6.2f}  {lq_md1:6.2f}  {little_ok}"
    )
```

Lecture attendue : à `rho=0.90`, l'attente M/M/1 vaut 90 µs contre 45 µs en M/D/1 ; le fait de supprimer la variance du service divise la file par deux. Le contrôle de Little vérifie la cohérence interne du modèle (`Lq = λ·Wq`). Sur un système réel, remplacez `service_us` par le temps de service mesuré et comparez la prédiction à la profondeur de file observée : un écart important signale des rafales (non-Poisson) ou des temps de service non exponentielles (souvent pires que M/M/1 à cause des queues de service).

## 1.3 TP 1 : Budget et percentiles

**Objectif** : calculer p50/p95/p99, comparer au budget et produire un verdict.

```python
from __future__ import annotations

import math


samples_us = [820, 790, 805, 810, 795, 1200, 800, 830, 900, 780, 810, 1000]
budget_us = 1500
budget_parts = {
    "nic_pcie": 250,
    "kernel": 400,
    "application": 300,
    "switch": 120,
    "marge": 430,
}


def percentile(values: list[int], q: float) -> int:
    if not values or not 0 < q <= 100:
        raise ValueError("valeurs ou quantile invalide")
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]


p50 = percentile(samples_us, 50)
p95 = percentile(samples_us, 95)
p99 = percentile(samples_us, 99)
reste = budget_us - p99
marge_pct = round(reste / budget_us * 100, 1)
print(f"n={len(samples_us)} p50={p50} p95={p95} p99={p99} max={max(samples_us)}")
print(f"budget_us={sum(budget_parts.values())} reste_us={reste} marge_pct={marge_pct}")
print(f"verdict={'OK' if p99 <= budget_us else 'DEPASSEMENT'}")
```

**Travail demandé** :

1. Pourquoi le p99 est-il plus utile qu'une moyenne pour un chemin de trading ? Donnez un exemple où la moyenne cache une queue.
2. Ajoutez un p999 et un compteur de dépassements du budget. Que se passe-t-il si l'échantillon est trop petit ?
3. Modifiez le script pour lire un CSV de mesures et calculer les percentiles par symbole ou par gateway. Quels contrôles de qualité ajoutez-vous ?
4. Le budget est respecté au p99 mais pas au p999. Que concluez-vous ? Quelles mesures complémentaires demandez-vous ?
5. Proposez un budget pour un flux de market data et un flux d'ordres. Pourquoi les budgets diffèrent-ils ?

**Résultat attendu** : `n=12 p50=810 p95=1200 p99=1200 max=1200`, `budget_us=1500 reste_us=300 marge_pct=20.0`, `verdict=OK`. Le budget est un outil de décision : il ne remplace pas la distribution complète.

### 1.3.1 Lecture critique du TP : petits échantillons et queue cachée

Le jeu de 12 mesures du TP est délibérément petit et « propre » : p50 = 810 µs, puis deux valeurs à 1 200 µs qui déterminent p95 et p99. Trois enseignements :

- **Un seul point déplace la queue.** Retirez la valeur 1 200 : p95 tombe à 1 000 et p99 à 1 200 selon la méthode ; ajoutez un point à 5 000 et p99 reste 1 200 (nearest-rank) alors que le maximum explose. C'est pour cela qu'il faut toujours publier max, nombre de dépassements et histogramme, pas seulement p99.
- **Le p99 ne décrit pas la régularité.** Deux systèmes avec le même p50 et le même p99 peuvent avoir des distributions très différentes : l'un avec 1 % de valeurs à 1 200 µs, l'autre avec 0,1 % à 12 000 µs et 0,9 % à 1 200 µs. Le second est bien pire pour le trading.
- **Le budget est une enveloppe, pas une prévision.** Ici `reste_us = 300` et `marge_pct = 20 %`, ce qui est raisonnable pour un budget de démonstration, mais insuffisant pour un système réel soumis à rafales si aucune marge n'est réservée au-delà du p99.

Pour un test de charge réaliste, calculez aussi le **taux de dépassement** `count(x > budget) / n` et le comparez au taux cible (par exemple moins de 0,1 %). Un p99 sous budget avec 5 % de dépassements est incohérent (problème de méthode ou de mélange de populations). Ajoutez un test de stabilité : découpez la fenêtre en 10 sous-fenêtres et vérifiez que le p99 ne dérive pas de plus de 20 % ; une dérive temporelle indique une fuite, un échauffement, un voisin bruyant ou une file qui se remplit lentement.

Cas d'échec fréquent en entreprise : le rapport présente `moyenne = 850 µs, p99 = 1 150 µs, budget OK`, mais la comparaison avant/après porte sur deux semaines différentes avec des volumes différents, sans horloge commune, et le générateur était en boucle fermée. Le chiffre est peut-être juste, la conclusion ne l'est pas. Avant de signer un gain, exigez : même charge (débit, mix, rafales), même topologie, même point de capture, même fenêtre, échantillon suffisant, et une mesure de l'incertitude (répétitions, intervalles de confiance bootstrap ou au minimum min/max des répétitions).

### Lecture pas à pas du TP 1 et usage en incident réel

| Étape / ligne | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `percentile(values, q)` | Trie l'échantillon puis prend l'indice `ceil(q/100 × n) - 1` | Pour `n=12`, p95 et p99 tombent tous deux sur `1200` | Avec moins de 100 points, p99 est juste le maximum ; le comparer à un p999 n'a aucun sens |
| `reste = budget_us - p99` | Calcule la marge par rapport au budget total | `300 µs`, soit `20 %` | Un budget « respecté » au p99 mais dépassé au p999 signale une queue non maîtrisée |
| `sum(budget_parts.values())` | Vérifie que les étages couvrent bien le budget | `1500 µs` | Les budgets mal additionnés ou non versionnés ne prouvent rien |
| `samples_us` | Douze mesures « propres » avec deux pics à 1200 | p50 = 810 µs | Taille d'échantillon trop faible pour comparer avant/après |

En incident réel : si un trader signale « les ordres partent tard », commencez par extraire la distribution sur la même fenêtre et par étage (NIC, kernel, application, exchange). Utilisez le budget comme grille de lecture : l'étage dont le p99 croît avec le débit ou la profondeur de file est le premier suspect. Le TP vous entraîne à distinguer **un p99 calculé sur 12 points** d'un p99 exploitable (des millions de points, histogramme fusionnable, charge ouverte).

### Dépannage

- **Percentiles instables** : échantillon trop petit ou fenêtre trop courte ; agrégez plusieurs instances et utilisez un histogramme.
- **Mesures incohérentes entre machines** : horloges non synchronisées ou timestamps pris à des endroits différents ; vérifiez PTP/NTP et le point de capture.
- **p99 bon mais plaintes utilisateurs** : regardez p999, le jitter, les drops et les événements de queue, pas seulement le serveur.

## 1.4 Quiz

1. Quelle différence entre latence, débit et jitter ?
2. Pourquoi la latence augmente-t-elle fortement quand l'utilisation approche 100 % ?
3. Que dit la loi de Little sur une file d'attente ?
4. Pourquoi une moyenne de percentiles n'est-elle pas un percentile ?
5. Quels éléments doivent accompagner un budget de latence pour être utile ?

> **À retenir**
> La latence est une **distribution** dominée par les files et les chemins chauds. Décomposez-la par composant, mesurez les queues et les percentiles, et utilisez un budget versionné pour arbitrer les optimisations.

# Module 2 : NIC, PCIe, DMA, queues et interruptions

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

# Module 3 : TCP/UDP et tuning socket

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

# Module 4 : Kernel bypass et frameworks

> **Objectifs**
>
> - Comprendre les coûts du chemin kernel et les modèles de contournement : polling, AF_XDP, DPDK, RDMA, Onload, io_uring.
> - Choisir un framework selon la latence, le débit, la sécurité, l'observabilité et les compétences de l'équipe.
> - Dimensionner les cœurs, la mémoire hugepages et les queues d'un chemin poll-mode.
> - Réaliser le TP 4 : comparer la capacité de plusieurs profils kernel/bypass.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 3, Linux bas niveau · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

### Vue d'ensemble

Le noyau est un excellent chef d'orchestre : il route, filtre, garantit TCP, surveille et protège. Mais ce service a un prix : pour chaque paquet, il faut une interruption ou un polling, des copies, un réveil et un passage dans plusieurs couches. À l'échelle d'un budget en microsecondes, ce prix est énorme.

Le kernel bypass consiste à **ne plus passer par le chef d'orchestre pour les paquets critiques** : votre programme (ou une bibliothèque) pilote directement la carte réseau et traite les paquets en espace utilisateur. L'image du courrier :

```text
 chemin classique : votre lettre -> boîte -> centre de tri -> camion -> facteur -> destinataire
                     (sûr, tracé, mais beaucoup d'étapes)

 kernel bypass    : un coursier dédié récupère la lettre au quai et la remet en main propre
                     (rapide, mais vous organisez la sécurité, le suivi et les imprévus)
```

![Chemin kernel et kernel bypass : ce qui disparaît du chemin critique et ce qui reste à votre charge](assets/04-kernel-vs-bypass.svg)

Ce qu'on gagne : moins d'interruptions, moins de copies, moins de changements de contexte. Ce qu'on perd : le routage, le pare-feu, la pile TCP prête à l'emploi, les compteurs `ip`/`ss`, `tcpdump`, et une partie de l'isolation. C'est pour cela qu'un bypass se justifie **par un budget de latence chiffré**, jamais par la mode.

Avant de choisir un outil, retenez les trois questions du module :

1. **De combien de budget ai-je besoin ?** (nanosecondes, microsecondes ?)
2. **Qui fournit TCP, le routage, la sécurité et l'observabilité après le bypass ?**
3. **Que se passe-t-il en cas de panne ou de mise à jour ?** (plan de repli vers le chemin kernel)

Les sections suivantes détaillent chaque famille : AF_XDP, DPDK, RDMA, Onload, io_uring, eBPF/XDP et VFIO. Lisez d'abord le tableau de vocabulaire et les trois questions ci-dessus ; le détail technique de chaque framework vient après.

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 3, savoir lire un débit en Mpps ou Gbit/s et distinguer une interruption d'une boucle de polling ; aucune connaissance de DPDK n'est supposée.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Kernel bypass | Traiter les paquets en espace utilisateur sans traverser la pile réseau du kernel | Supprime interruptions, copies et réveils qui dominent le p99 |
| Poll mode | Le cœur demande en boucle « un paquet est-il prêt ? » au lieu d'attendre une IRQ | Latence plus prévisible, mais un cœur est dédié et consomme en permanence |
| DPDK | Bibliothèque de pilotes et de gestion mémoire en espace utilisateur | Très haut débit par cœur, mais l'application gère tout le cycle de vie |
| AF_XDP | Socket kernel exposant des rings de paquets à l'utilisateur, avec un pilote compatible | Bon compromis performance/intégration, à condition de vérifier le support |
| XDP | Point d'exécution eBPF très tôt dans la réception, avant la pile TCP/IP | Filtre ou redirige à coût minimal sans quitter le kernel |
| RDMA / RoCE | Accès direct à la mémoire d'une autre machine via la carte réseau | Latence et CPU très faibles, mais configuration PFC/ECN et exploitation complexes |
| Onload | Pile TCP/IP en espace utilisateur compatible avec les sockets standard | Accélère une application existante, mais ajoute une couche propriétaire à diagnostiquer |
| Hugepages | Pages mémoire de 2 Mo ou 1 Go au lieu de 4 Ko | Moins de défauts de page et de TLB misses pour les rings et mempools |
| VFIO / IOMMU | Accès utilisateur contrôlé à un périphérique PCIe, traductions DMA isolées | Indispensable pour la sécurité ; une mauvaise configuration ajoute latence ou panne |
| Mempool / batch | Réserve de paquets préalloués et traitement par lots de N paquets | Évite les allocations en chemin chaud ; un lot trop grand ajoute de la latence |
| Backpressure | Le producteur ralentit ou perd des paquets quand le consommateur ne suit plus | Un bypass sans politique de perte peut échouer silencieusement |

### Schéma : deux chemins pour le même paquet

```text
chemin kernel (contrôle, simplicité)          chemin bypass (latence, débit)
NIC -> DMA -> ring -> IRQ/NAPI                NIC -> DMA -> ring -> application
  -> softirq -> IP/UDP/TCP -> socket            -> poll -> batch -> décision
  -> réveil -> application                    (aucun routage/pare-feu kernel)
        |                                             |
        +---- copies, ordonnanceur, files ----+      +--- cœurs isolés, hugepages, NUMA
```

> **En production / hedge fund** : Le bypass se justifie par un budget de latence chiffré, pas par la mode. En pratique, on garde un plan de management et de supervision sur le kernel, on consacre des cœurs isolés au poll mode, on épingle la NIC et la mémoire sur le même nœud NUMA, et on versionne pilotes, firmwares, hugepages et paramètres de ring. Toute modification se valide sous charge avec mesure des drops et du p99.
>
> **Erreur de débutant** : Croire que DPDK ou AF_XDP est « automatiquement plus rapide », puis oublier le ring trop petit, les hugepages non montées, le CPU sur un mauvais nœud NUMA ou l'absence de compteurs applicatifs. On obtient un système rapide en moyenne et aveugle en cas d'incident.
>
> **À savoir expliquer** : La différence entre **AF_XDP** (reste intégré au kernel via un socket et des rings), **DPDK** (pilote poll-mode entièrement en espace utilisateur), **RDMA** (accès mémoire distant) et **Onload** (compatibilité sockets). Expliquez aussi pourquoi le bypass complique le pare-feu, le routage, l'observabilité et l'isolation : ces services ne doivent pas disparaître sans compensation.

Le **kernel bypass** consiste à faire traiter les paquets par une application ou un pilote en espace utilisateur, sans traverser la pile réseau du kernel. On supprime des interruptions, des copies et des changements de contexte, mais on perd les services du kernel : routage, pare-feu, TCP, socket API, outils de diagnostic et isolation. C'est un choix d'architecture, pas un réglage. Un bypass mal isolé peut aussi contourner des politiques de sécurité et rendre l'observabilité difficile.

Les grandes familles, en une phrase chacune :

- **AF_XDP** : un « guichet spécial » du noyau qui partage des rings de paquets avec votre processus ; bon compromis entre performance et intégration kernel, mais le support du pilote et le mode zero-copy/copy sont à vérifier.
- **DPDK** : vous devenez le chauffeur de la carte réseau, pilotes poll-mode, mémoire et cycle de vie des paquets entièrement en espace utilisateur ; très performant, mais tout est à construire.
- **RDMA/RoCE** : la carte réseau d'une machine écrit directement dans la mémoire d'une autre ; latence et CPU très faibles, mais réseau dédié, configuration PFC/ECN et exploitation exigeante.
- **Onload/Solarflare** : une bibliothèque qui imite l'API socket et accélère TCP en espace utilisateur ; peu intrusif pour une application existante, dépend du matériel et d'une licence.
- **io_uring** : un guichet plus rapide pour les entrées-sorties asynchrones ; utile pour le disque et certains chemins réseau, mais **ne contourne pas** la pile TCP.
- **eBPF/XDP** : un programme vérifié qui s'exécute très tôt dans la réception pour filtrer, compter ou rediriger ; excellent pour la politique et l'observabilité, pas pour remplacer une application TCP complète.
- **VFIO** : donner à un processus utilisateur l'accès direct à un périphérique PCIe, sous la garde de l'IOMMU ; puissant et dangereux sans isolation.
- **AF_PACKET / PACKET_MMAP** : socket brute du noyau pour recevoir ou émettre des trames ; `PACKET_MMAP` partage un anneau de trames entre kernel et espace utilisateur pour réduire copies et appels système. Ce n'est **pas** un bypass complet (la pile et les IRQ restent), mais c'est la base de `tcpdump`/`tshark` et de certains moteurs de capture ou de market data à très haut débit.
- **PF_RING** : module noyau et bibliothèque qui exposent un anneau partagé (polling, zéro copie) entre la NIC et l'application, avec des variantes matérielles selon les pilotes. Puissant mais dépendant du noyau/pilote et du support commercial ou hors arbre ; à comparer à AF_XDP et DPDK avant adoption.

Le **poll-mode** dédie un ou plusieurs cœurs à la vérification continue des descripteurs. Il supprime la latence de réveil mais consomme du CPU même sans trafic. Le nombre de cœurs, la fréquence, les cycles par paquet et la taille des batches déterminent la capacité. Les **hugepages** réduisent les défauts de page et la pression TLB ; réservez-les au démarrage et vérifiez la NUMA. Le **CPU isolation** (`isolcpus`, `nohz_full`, `rcu_nocbs`) évite que l'ordonnanceur ou les interruptions perturbent le polling.

Les compromis à documenter : performance mesurée, complexité de build et de déploiement, support des pilotes/firmwares, observabilité (compteurs, captures), sécurité (IOMMU, capabilities, root), compétences, coût matériel et capacité de rollback. Un bypass qui gagne 20 µs mais empêche de diagnostiquer une panne ou de patcher un pilote n'est pas un bon investissement.

### 4.0.1 Anatomie technique des frameworks

Maintenant que l'image d'ensemble est posée, voici le fonctionnement réel de chaque outil, avec les mots exacts que vous rencontrerez dans la documentation, les pilotes et les revues d'architecture.

- **AF_XDP** : socket kernel exposant des rings en espace utilisateur : RX, TX, FILL (buffers fournis au kernel) et COMPLETION (buffers rendus). L'utilisateur enregistre une zone mémoire `UMEM` découpée en frames (souvent 2 Ko ou 4 Ko), attache un programme XDP qui redirige (`XDP_REDIRECT`) les paquets vers la socket, et poll les rings. En mode **zero-copy**, la NIC DMA directement dans l'UMEM ; en mode **copy**, le kernel copie depuis le `sk_buff`, ce qui reste souvent plus rapide qu'un socket classique mais garde le coût du chemin. Le pilote doit supporter `XDP_ZEROCOPY` (souvent exposé via `xdp_attachment`/features) ; vérifiez le mode réellement actif, car un fallback silencieux en copy change la latence. AF_XDP ne fournit pas TCP : l'application gère le protocole ou s'en tient à UDP/IP brut. `XDP_PASS` conserve un chemin kernel pour le contrôle.
- **DPDK** : pilotes poll-mode en espace utilisateur avec EAL (lcores, mémoire, PCI), PMD par NIC, mempool de `mbuf`, `rx_burst`/`tx_burst`, `rte_flow` et chemin d'exception pour le management. Les NIC de datacenter (mlx5, i40e/ice) ont des pilotes matures ; les pilotes « bifurcated » gardent le contrôle dans le kernel avec des contraintes de version firmware/driver. DPDK n'est pas clé en main : vous fournissez parsing, buffers, ordonnancement, télémétrie et cycle de vie.
- **RDMA/RoCE** : *verbs* exposent *queue pairs* (QP) et *completion queues* (CQ) ; l'application enregistre des régions mémoire (`MR`, `rkey`) puis poste `RDMA_SEND/RECV/WRITE/READ`, les opérations one-sided n'utilisant pas le CPU cible. Latence très faible et CPU libéré, mais le tissu exige PFC, ECN/DCQCN, MTU et isolation des QP ; RoCEv2 sans perte ou congestion mal réglée peut geler un lien par boucle PFC. InfiniBand est plus déterministe mais impose son écosystème.
- **Onload** : accélération de la pile TCP sur NIC Solarflare/XtremeScale via une bibliothèque qui intercepte l'API socket (`LD_PRELOAD` ou liaison directe), avec chemins partagés et repli kernel. L'application garde TCP, les sockets et une grande partie de l'outillage ; le gain vient du chemin utilisateur et de l'affinité. Dépendance matérielle, licence, versions de kernel, et observabilité spécifique (`onload_stackdump`, compteurs dédiés, captures via le driver). C'est souvent le compromis le moins invasif quand l'application est déjà en sockets et que la latence TCP doit baisser.
- **io_uring** : files de soumission et de complétion en mémoire partagée, opérations `IORING_OP_SEND/RECV`, `SEND_ZC`, buffers et fichiers enregistrés, `SQPOLL`. Réduit les coûts d'appel système et de copies, mais **ne contourne pas la pile réseau** : TCP/UDP restent dans le kernel, avec les mêmes files et la même congestion. Utile pour un serveur à haut débit de requêtes ou pour préparer des I/O, rarement pour gagner des microsecondes sur un paquet critique. Un `SQPOLL` mal configuré consomme un cœur et peut ajouter de la latence de réveil.
- **eBPF/XDP** : programme vérifié attaché tôt (driver, generic ou offload), qui décide `XDP_PASS`, `DROP`, `TX`, `REDIRECT` (vers un autre port, une `cpumap`, une socket AF_XDP) ou `ABORTED`. Types de programmes : XDP ingress, TC/BPF ingress/egress, sockmap/sk_msg (redirection au niveau socket), cgroup. XDP ne remplace pas une pile TCP complète ; c'est un plan de politique, de filtrage, de load-balancing et d'observabilité avec un coût très bas. Le vérificateur, les limites d'instructions, les helpers, l'absence de flottants et la gestion des cartes (maps) imposent une discipline de développement ; les modes d'attachement ont des performances et des fonctionnalités différentes (le mode generic copie plus et arrive plus tard).
- **VFIO** : interface user-space pour un périphérique PCI, avec groups, containers, régions DMA mappées via IOMMU et interruptions via `eventfd`. C'est la base du contrôle d'un NIC par DPDK ou d'une VM passthrough. Sans IOMMU ou sans isolation correcte des groupes, un accès utilisateur au périphérique peut lire/écrire la mémoire arbitraire : à traiter comme un accès root.

### 4.0.2 Mémoire, hugepages, NUMA et premier contact

Le chemin poll-mode est sensible aux défauts de page, à la TLB et à la localité. Points clés :

- **Hugepages** : pages de 2 Mo ou 1 Go. Pour donner l'ordre de grandeur, 512 entrées TLB de 4 Ko couvrent 2 Mo, contre 1 Go avec des pages de 2 Mo (et 512 Go avec 1 Go). Un buffer pool de plusieurs centaines de Mo en 4 Ko provoque des milliers de *page walks* ; en hugepages, la TLB et la pagination disparaissent presque.
- **Réservation au démarrage** : `default_hugepagesz=1G hugepagesz=1G hugepages=8` ou `vm.nr_hugepages` (2 Mo) au boot. Réserver après démarrage fonctionne si la mémoire est peu fragmentée ; sinon `HugePages_Free` reste bas et l'allocation échoue. Vérifiez `/proc/meminfo` (`HugePages_Total`, `Free`, `Resv`) et `/sys/kernel/mm/hugepages/`. Un montage `hugetlbfs` et des permissions correctes sont nécessaires. DPDK accepte `--socket-mem`/`--huge-dir` ; `--huge-unlink` accélère le redémarrage mais empêche le partage entre processus.
- **Dimensionner le mempool** : par file, additionnez ring Rx/Tx, bursts en cours, buffers applicatifs en vol et caches par cœur. Quatre files × 2 048 descripteurs = 8 192 mbufs, plus les bursts et l'inflight (par exemple 4 × 4 096) : on dépasse 30 000 mbufs (~60 Mo à 2 Ko hors en-têtes). Un mempool trop petit donne des drops silencieux (`rte_eth_stats.rx_nombuf`) à CPU bas.
- **NUMA et premier contact** : allouez pools, rings et buffers sur le nœud de la NIC (`rte_socket_id`, `numactl --membind`) et touchez les pages depuis le lcore qui les utilisera. Vérifiez `lstopo`, `numactl -H`, `/sys/bus/pci/devices/.../numa_node` et la bande passante mémoire : 100 Gbit/s peut être limité par les canaux mémoire avant le CPU.
- **Alignement et verrouillage** : structures chaudes par lcore sur des lignes de cache séparées (64 octets), compteurs par cœur agrégés en lecture, data-room des `mbuf` choisi pour limiter fragmentation et copies. `mlockall`/`MAP_LOCKED` évitent le swap mais butent sur `RLIMIT_MEMLOCK` et les limites `hugetlb` des conteneurs ; réserver plusieurs Go de hugepages peut affamer les autres services.

### 4.0.3 Polling, batch, flow steering et placement CPU

Un cœur poll-mode boucle sur `rx_burst` : il récupère jusqu'à `B` paquets, les traite, puis `tx_burst`. Le **batch** amortit le coût par paquet (fetch de descripteurs, prefetch, écritures PCIe groupées, TLB) mais ajoute une latence d'attente : si `B = 32` et que le débit par file est de 10 Mpps, le dernier paquet d'un lot peut attendre en moyenne `(B−1)/(2λ) ≈ 1,55 µs` avant même le traitement. À l'inverse, `B = 1` minimise l'attente mais fait chuter le débit par le coût des boucles et des accès mémoire. En pratique, on choisit `B` selon la charge (par exemple 8–32 en latence critique, 32–64 en débit) et on mesure le p99 **et** le pps ; un batch adaptatif (gros lot en charge, petit lot à vide) est souvent le meilleur compromis.

Le **polling pur** consomme 100 % d'un cœur, chauffe, et masque des problèmes de dimensionnement. Activez `isolcpus`, `nohz_full`, `rcu_nocbs` et l'affinité IRQ pour que le lcore ne soit pas dérangé par les timer ticks, les RCU callbacks ou les IRQ. Attention aux données du noyau : `nohz_full` exige un CPU éligible, `rcu_nocbs` déporte les callbacks, et un lcore sur un hyperthread voisin d'un cœur chargé subit des perturbations ; désactivez SMT sur les cœurs critiques ou isolez les deux siblings. Le **governor** et les états C/P influencent la fréquence et le réveil : pour un poll-mode, `performance` et la désactivation des C-states profonds réduisent le jitter, au prix de la consommation. Mesurez les cycles par paquet (`perf stat`/`rte_eth_xstats`) en régime établi, pas au premier paquet après démarrage.

Le **flow steering** choisit la file d'un flux : RSS/RETA, `rte_flow` (priorité, match MAC/IP/port/VLAN, action queue/drop), ntuple, `tc flower` offloadé. Épinglez le flux critique sur une file et un lcore dédiés, gardez une file par défaut ou kernel pour le contrôle. Vérifiez les limites matérielles (règles, champs, TCAM), les collisions de priorité et la cohérence des deux directions d'une session TCP. Un changement de RETA déplace des flux en vol : évitez-le en session. Rechargez et versionnez les règles après redémarrage ou reset du firmware.

### 4.0.4 Observabilité et sécurité d'un chemin bypass

**Observabilité** : un paquet qui contourne le kernel n'apparaît ni dans `tcpdump` ni dans les compteurs `ip`/`ss`. Prévoyez dès la conception :

- compteurs matériels et par file via `ethtool -S`, `rte_eth_xstats`, télémétrie DPDK (`dpdk-telemetry.py`, `rte_telemetry`) ; distinguez drops NIC, drops mempool (`rx_nombuf`), drops applicatifs et dépassements de capacité ;
- métriques applicatives par cœur : pps, Gbps, cycles/paquet, distribution des tailles de batch, profondeur des files, latence p50/p99/p999, erreurs de parsing ;
- liveness et watchdog : un lcore bloqué dans une boucle ou un deadlock ne génère plus de paquets ; surveillez le heartbeat par cœur et prévoyez un redémarrage contrôlé ;
- capture : miroir de port (SPAN) ou capture matérielle vers un port dédié, éventuellement échantillonnage ; pour les flux critiques, un timestamp matériel et un enregistrement applicatif sont souvent plus utiles qu'un pcap complet ;
- profilage : `perf` sur les lcores (attention à l'overhead), `bpftrace` sur les événements kernel et le chemin d'exception, statistiques de cache (`LLC-misses`) et mémoire ;
- télémétrie de contrôle : configuration des règles, version du firmware/driver, fréquence, température, état des liens, erreurs PCIe/AER.

**Sécurité** : exigez IOMMU activé et groupes VFIO isolés, moindre privilège (comptes dédiés, capacités limitées, systemd durci), firmware signé à jour, règles de flow contrôlées, séparation contrôle/données et chemin d'exception auditable. Un pare-feu kernel ne voit pas les paquets bypass : reproduisez les ACL dans le matériel ou l'application et testez-les. Les secrets (clés, TLS) résident dans le processus et parfois dans des buffers DMA : nettoyez à la libération et limitez les droits. En multi-tenant, pas de bypass partagé sans SR-IOV/VF, IOMMU et files séparées. Prévoyez la mise à jour (PMD/firmware/kernel incompatibles) et un plan de bascule vers le kernel ou une instance de secours.

## 4.1 Capacité et dimensionnement

Pour estimer la capacité d'un cœur poll-mode : `capacité_pps ≈ fréquence_Hz / cycles_par_paquet`. Si un cœur à 3,2 GHz traite un paquet en 180 cycles, sa capacité théorique est d'environ 17,8 Mpps. Les cycles réels incluent le parsing, les accès mémoire, les batches et les pauses ; mesurez avec le trafic réel. La capacité totale est la somme des cœurs dédiés, moins la marge pour les rafales, les tâches de contrôle et les pics.

Le **budget de cœurs** doit inclure : cœurs de polling, cœurs applicatifs, cœurs pour l'administration et l'observabilité, et un ou deux cœurs de réserve pour le basculement. Ne saturez pas tous les cœurs : un incident sur un cœur ne doit pas supprimer la capacité de diagnostic. Vérifiez aussi les limites PCIe, la bande passante mémoire et les accès NUMA ; un CPU rapide peut être bloqué par la mémoire.

### 4.1.1 Line rate, taille de paquet et limite mono-flux

La capacité se raisonne en **pps** et en **Gbit/s**, et les deux ne sont pas interchangeables. Sur Ethernet, le débit de trames pour une taille `S` octets vaut `rate / (8 × (S + 20))` (20 octets de préambule/SFD/IFG) :

| Lien | 64 B (Mpps) | 256 B (Mpps) | 1 500 B (Mpps) | IMIX ~420 B (Mpps) |
|---|---|---|---|---|
| 10 Gbit/s | 14,88 | 4,53 | 0,82 | 2,80 |
| 25 Gbit/s | 37,20 | 11,33 | 2,06 | 7,01 |
| 100 Gbit/s | 148,81 | 45,32 | 8,23 | 28,05 |

Un profil « 14 Mpps » avec des paquets de 1 500 octets correspond à environ `14 × 10^6 × (1 500 + 20) × 8 ≈ 170 Gbit/s`, pas à 10 Gbit/s : documentez toujours la taille moyenne, la distribution et le sens du trafic. À l'inverse, 100 Gbit/s de petits paquets demande ~149 Mpps, ce qui exige une capacité CPU et PCIe très supérieure au chiffre « 100 G » marketing.

Autre limite souvent oubliée : **un flux TCP ou UDP atterrit sur une seule file RSS**, donc sur un seul lcore. Même si 8 cœurs offrent 8 × 17,78 = 142 Mpps théoriques, un flux unique ne peut pas dépasser la capacité d'un cœur (~11–17 Mpps selon le profil). Pour aller au-delà, il faut plusieurs flux, un hash plus fin (si disponible), ou un découpage applicatif. Le script du TP donne une utilisation « flotte » de 9,8 % pour DPDK (8 cœurs), mais le cœur réellement utilisé par le flux est à 14 / 17,78 ≈ 79 % : avec une marge de 30 %, il faut 2 cœurs et une file dédiée, pas un seul. Ce genre d'écart entre moyenne globale et saturation d'un cœur est la cause classique d'une sous-estimation de capacité.

### 4.1.2 Matrice de sélection

| Framework | Latence | Débit | Stack TCP/socket | Changement applicatif | Observabilité | Risque / exploitation |
|---|---|---|---|---|---|---|
| AF_XDP | Très basse | Élevé | Non (UDP/IP ou app) | Moyen à fort | Moyenne (compteurs, xdp) | Support pilote, fallback copy |
| DPDK | Très basse | Très élevé | Non (stack à écrire) | Très fort | À construire | Élevé (PMD, firmware, cœurs dédiés) |
| RDMA/RoCE | La plus basse | Très élevé | Non (verbs) | Très fort | Moyenne (compteurs matériels) | Élevé (PFC/ECN, sécurité, réseau dédié) |
| Onload | Basse | Élevé | Oui (API socket) | Faible | Bonne (outils dédiés) | Moyen (matériel, licence) |
| io_uring | Proche kernel | Élevé (requêtes) | Oui | Moyen | Bonne (kernel) | Faible à moyen |
| eBPF/XDP | Basse (politique) | Très élevé (filtrage) | Non | Moyen | Bonne (maps, trace) | Moyen (vérificateur, limites) |

Critères de décision non fonctionnels : compétences de l'équipe, support du matériel et du firmware, capacité à observer et à déboguer en production, modèle de sécurité et d'isolation, coût des cœurs dédiés (y compris le coût énergétique), plan de rollback, et dette de maintenance sur 3–5 ans. Un POC qui gagne 20 µs mais exige une équipe dédiée et bloque les mises à jour de sécurité n'est pas un bon choix.

### 4.1.3 Concevoir un benchmark qui tient

1. **Séparer générateur et cible** : le générateur ne doit pas être le goulot ; vérifiez sa capacité maximale à vide, utilisez du matériel dédié ou un générateur matériel, et mesurez les deux extrémités avec des horloges synchronisées.
2. **Profil réaliste** : distribution de tailles (pas seulement 64 B ou 1 500 B), nombre de flux, incast, rafales, taille de batch, taux de perte autorisé, durée et répétitions.
3. **Mesurer les trois axes** : pps/Gbit/s **et** latence (p50/p99/p999, histogramme), **et** CPU (cycles/paquet, cœurs, fréquence, température). Un chiffre de débit sans latence ni CPU n'est pas exploitable.
4. **Éviter les artefacts** : boucle locale, TSO/GRO non documentés, turbo, hyperthreading, cache chaud, échantillon trop petit, coordinated omission, warm-up non séparé. Comparez toujours au chemin kernel sur le **même matériel** avec le même trafic.
5. **Tester les pannes** : perte de paquet, flux inattendu, saturation du mempool, carte plein, règles de flow en limite, surcharge d'un lcore, bascule de lien, redémarrage du processus. Un benchmark qui ne teste que le cas nominal ne dimensionne pas l'exploitation.
6. **Automatiser et archiver** : version du code, commit, firmware, kernel, config, graine, résultat. Rendez la mesure reproductible ; un résultat non reproductible n'est pas une preuve.

### 4.1.4 Erreurs classiques de migration

- **Oublier les cœurs administratifs** : garder 0 cœur pour l'OS, l'observabilité et le secours. Prévoir au moins un cœur hors polling et 30–40 % de marge.
- **Sous-dimensionner la mémoire** : mempool, hugepages réservées trop tard, buffers applicatifs. Le symptôme est un drop à CPU bas.
- **Négliger la NUMA** : pools sur un nœud, lcore sur l'autre, page faults au premier paquet ; vérifiez `numa_node` de la NIC et des buffers.
- **Mesurer le débit sans la queue** : un batch de 64 améliore le pps mais dégrade le p99 ; `testpmd` ne dit rien de la latence applicative.
- **Perdre le filet** : pas de repli kernel, règles non versionnées, drops non surveillés ; le bypass devient une boîte noire.
- **Ignorer la sécurité** : VFIO sans IOMMU, processus root, firmware non suivi, ACL absentes du plan de données, secrets en mémoire partagée.

## 4.2 TP 4 : Comparer des profils de capacité

**Objectif** : calculer la capacité et le nombre de cœurs nécessaires pour un trafic cible selon trois profils.

```python
from __future__ import annotations

import math


target_pps = 14_000_000
freq_hz = 3_200_000_000
available_cores = 8
profiles = {
    "kernel": 1_200,
    "af_xdp": 350,
    "dpdk": 180,
}
for name, cycles_per_packet in profiles.items():
    capacity_per_core = freq_hz / cycles_per_packet
    total_capacity = capacity_per_core * available_cores
    cores_needed = math.ceil(target_pps / capacity_per_core)
    utilization = target_pps / total_capacity
    print(
        f"{name}: pps_par_coeur={capacity_per_core / 1_000_000:.2f}M "
        f"coeurs_necessaires={cores_needed} utilisation={utilization:.1%}"
    )
```

**Travail demandé** :

1. Pourquoi les cycles par paquet du profil kernel sont-ils beaucoup plus élevés ? Citez trois coûts supprimés par le bypass.
2. Le trafic cible est 14 Mpps et le profil DPDK utilise 180 cycles. Combien de cœurs faut-il, et quelle marge gardez-vous ?
3. Ajoutez un profil `af_xdp` avec 350 cycles et un batch de 32 paquets. Comment le batch influence-t-il la latence et la capacité ?
4. Quels risques de sécurité crée le VFIO, et quelles protections conservez-vous ?
5. Pourquoi un benchmark DPDK en laboratoire peut-il ne pas se reproduire en production ? Listez trois différences.

**Résultat attendu** : `kernel: pps_par_coeur=2.67M coeurs_necessaires=6 utilisation=65.6%`, `af_xdp: pps_par_coeur=9.14M coeurs_necessaires=2 utilisation=19.1%`, `dpdk: pps_par_coeur=17.78M coeurs_necessaires=1 utilisation=9.8%`. Ces chiffres sont théoriques ; la capacité réelle dépend du paquet, du batch, de la mémoire et de la NIC.

### Lecture pas à pas du TP 4 et des calculs de capacité

| Étape / calcul | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Taille réelle du paquet | Additionne en-têtes L1/L2/L3/L4, charge utile et éventuel overhead d'encapsulation | Base du calcul en octets, pas en « taille de message » | Oublier l'overhead Ethernet/VLAN/VXLAN ou compter deux fois le FCS |
| `pps_par_coeur` | Divise la fréquence par le nombre de cycles par paquet (capacité maximale d'un cœur) | Profil kernel : `2.67M` pps/cœur | Capacité mesurée sur un CPU différent ou avec un batch irréaliste |
| `coeurs_necessaires` | Arrondit au supérieur le débit total divisé par la capacité par cœur | Kernel : `6`, AF_XDP : `2`, DPDK : `1` | Ne pas compter les cœurs de management, IRQ et supervision |
| `utilisation` | Compare le débit demandé à la capacité installée | Kernel : `65.6 %`, AF_XDP : `19.1 %`, DPDK : `9.8 %` | 100 % d'utilisation n'est jamais une capacité sûre : pas de marge pour un pic |
| Lecture du résultat | Identifie le profil qui respecte le budget avec marge | Les trois profils sont théoriquement possibles ici ; le coût et la complexité départagent | Un modèle linéaire ignore les drops, le PCIe, la mémoire et la variance |

Dans le TP 4, chaque chiffre doit être accompagné de son hypothèse (`Mpps/cœur`, taille de paquet, nombre de cœurs, batch). Refaites le calcul avec une taille de paquet plus petite et un taux de rafale plus élevé : si le nombre de cœurs nécessaire bondit, la conclusion « DPDK suffit avec un cœur » n'est vraie que pour le scénario testé. Un profil sans marge de cœurs ou sans plan de supervision n'est pas prêt pour la production.

### Dépannage

- **Capacité théorique non atteinte** : vérifiez la taille des batches, les accès NUMA, les hugepages et les limites PCIe.
- **Latence qui augmente avec le batch** : le batch améliore le débit mais retarde le premier paquet ; mesurez le p99, pas seulement le pps.
- **Bypass impossible à observer** : prévoyez des compteurs, des captures et un chemin de contrôle avant de le déployer.

## 4.3 Quiz

1. Quels services du kernel perd-on avec un bypass complet ?
2. Quelle différence entre AF_XDP, DPDK et RDMA ?
3. Pourquoi le poll-mode consomme-t-il du CPU même sans trafic ?
4. Quel est le rôle des hugepages et de l'isolation CPU ?
5. Quels critères non fonctionnels doivent accompagner le choix d'un framework ?

> **À retenir**
> Le kernel bypass supprime des coûts mais déplace la complexité vers l'application et l'exploitation. Choisissez-le avec un **budget de latence**, une **capacité mesurée**, une **isolation** et un plan d'observabilité, pas par mode.

# Module 5 : Horodatage, PTP et synchronisation

> **Objectifs**
>
> - Comprendre les sources de temps (TSC, horloge système, PHC, timestamping NIC) et leurs domaines.
> - Distinguer offset, dérive, jitter et erreur de mesure, et interpréter PTP/NTP correctement.
> - Configurer et vérifier l'horodatage matériel sans casser la mesure.
> - Réaliser le TP 5 : analyser des offsets, calculer une dérive et décider d'une action.

**Durée** : 4 h · **Prérequis** : modules 1 à 4, notions d'horloges · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

### Vue d'ensemble

Synchroniser des horloges, c'est faire en sorte que deux personnes qui comptent les secondes dans deux pièces différentes comptent **le même chiffre au même moment**. Trois problèmes distincts se cachent derrière :

- **l'offset** : votre montre est en retard de deux secondes (écart constant) ;
- **la dérive** (*drift*) : elle retarde de plus en plus (écart qui grandit, exprimé en ppm) ;
- **le jitter** : elle tremble autour de l'heure (variation rapide).

Le **PTP** (*Precision Time Protocol*) résout ces problèmes en échangeant des messages horodatés entre une horloge de référence (*Grandmaster*) et les machines. L'idée est simple : je vous envoie l'heure de départ, vous notez l'heure d'arrivée, puis vous m'envoyez l'heure de retour et je note la réception.

```text
  A (référence)                                   B (votre serveur)
  t1 : envoi ──────────────────────────────────► t2 : réception
  t4 : réception ◄────────────────────────────── t3 : envoi

  décalage des horloges = ((t2 - t1) - (t4 - t3)) / 2
  délai aller-retour    = ((t2 - t1) + (t4 - t3)) / 2
```

![Échange PTP entre un Grandmaster et un serveur : timestamps t1 à t4, offset et délai aller-retour](assets/05-ptp.svg)

La formule suppose que le chemin aller et le chemin retour sont symétriques : d'où l'importance des switches compatibles PTP et de l'asymétrie du réseau. Ce module distingue aussi **horodatage logiciel** (dans le noyau ou l'application, qui inclut réveil et copies) et **horodatage matériel** (dans la NIC, au plus près du fil). Sans conversion entre l'horloge de la NIC (PHC) et celle de l'application, les timestamps des deux domaines ne se comparent pas.

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 4, savoir convertir µs/ns et ppm, lire une date UTC et comprendre qu'une horloge peut dériver ; les messages PTP sont expliqués ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| TSC | Compteur de cycles du CPU, monotone mais propre à chaque cœur/socket | Base de timestamps très fins, à condition de maîtriser son domaine |
| CLOCK_REALTIME / MONOTONIC | Horloge murale UTC / horloge qui ne recule pas depuis le boot | Réaltime pour corréler les logs, monotonic pour mesurer une durée |
| PHC | Horloge matérielle de la carte réseau, ajustable par PTP | Point de référence précis pour horodater les paquets au plus près du fil |
| PTP (IEEE 1588) | Protocole de synchronisation d'horloges sur réseau local, précision µs à ns | Permet de comparer des timestamps de bout en bout entre serveurs |
| NTP | Synchronisation générale via Internet ou LAN, précision typiquement ms | Suffit pour les logs, insuffisant pour mesurer une latence de trading |
| Grandmaster (GM) | Source de temps de référence élue dans un domaine PTP | Si le GM ou son réseau dérive, tous les participants dérivent |
| BMCA | Algorithme qui élit le meilleur GM et construit l'arbre PTP | Détermine la topologie et les chemins de temps de secours |
| Boundary / transparent clock | Switch qui retransmet PTP ou corrige le temps passé dans le switch | Les switches non compatibles ajoutent résidence et asymétrie |
| Sync / Follow_Up / Delay_Req / Delay_Resp | Les quatre messages qui échangent les timestamps t1 à t4 | De leur exactitude dépend le calcul d'offset et de délai |
| Offset / dérive (ppm) | Écart à la référence / variation lente de cet écart | Un offset constant se compense, une dérive ou un saut est un incident |
| Jitter | Variation rapide de l'offset ou de la latence | Une moyenne stable peut cacher un jitter incompatible avec le budget |
| Holdover | Capacité à garder le temps quand la référence disparaît | Détermine combien de temps le trading reste sûr sans PTP |
| Timestamping HW / SW | Horodatage dans la NIC / dans le kernel ou l'application | Le timestamp logiciel inclut réveil, ordonnanceur et copies |

### Schéma : l'échange PTP et le calcul

```text
Master (GM)                                   Esclave (serveur)
    | t1 : Sync (ou timestamp matériel) ------------->
    |     Follow_Up(t1) ---------------------------->
    | <----------------------------- Delay_Req (t3)
    | t4 : Delay_Resp(t4) --------------------------->
    |                                               t2 = réception de Sync

offset ≈ ((t2 - t1) - (t4 - t3)) / 2
délai  ≈ ((t2 - t1) + (t4 - t3)) / 2
```

> **En production / hedge fund** : Chaque timestamp publié est accompagné de son domaine et de sa source (`PHC`, `HW`, `REALTIME`). Les serveurs de trading ont généralement un GM redondant, des switches PTP-compatibles, un suivi d'offset et de dérive en alerte, et une procédure de holdover. En revue d'incident, la première question est : « les deux horloges comparées venaient-elles du même domaine, synchronisées comment ? »
>
> **Erreur de débutant** : Comparer directement un timestamp NIC et un timestamp applicatif sans conversion, ou conclure qu'un PTP est mauvais parce qu'un offset dépasse le seuil pendant une seconde lors d'un ajustement. Un offset isolé n'est pas une dérive ; regardez la tendance, le jitter et le domaine.
>
> **À savoir expliquer** : Pourquoi le timestamping matériel réduit l'incertitude sans supprimer la synchronisation, comment on calcule un offset à partir de t1–t4, la différence entre offset, dérive en ppm et jitter, et pourquoi un switch transparent/boundary clock change la précision. Expliquez aussi le risque de comparer des mesures prises pendant un saut NTP/PTP.

Le **temps** d'un système n'est pas unique : le TSC compte des cycles CPU, l'horloge système (`CLOCK_REALTIME`) suit NTP/PTP, la NIC possède une horloge matérielle (PHC), et l'exchange a la sienne. Comparer des timestamps de domaines différents sans conversion produit des latences négatives ou des distributions absurdes. La première question d'une mesure de latence est donc : **quel timestamp, pris où, dans quel domaine, synchronisé comment ?**

Le **timestamping matériel** date un paquet au plus près de la NIC, à la réception ou à l'émission. Il réduit l'incertitude liée au réveil, à l'ordonnanceur et aux copies. Le timestamping logiciel du kernel est plus disponible mais inclut davantage de chemin. `SO_TIMESTAMPING` expose plusieurs modes ; vérifiez le support avec `ethtool -T` et testez la précision réelle. Un timestamp matériel non converti vers l'horloge applicative reste inutilisable pour une latence de bout en bout.

**PTP** (*Precision Time Protocol*, IEEE 1588) synchronise des horloges sur un réseau local avec une précision de l'ordre de la sous-microseconde à la nanoseconde selon le matériel et la configuration. **NTP** est plus simple et convient à la synchronisation générale, mais sa précision est généralement de l'ordre de la milliseconde. PTP dépend de la topologie, des switches transparents, du grandmaster et de la qualité des timestamps ; un switch non compatible peut dégrader la précision.

**Offset** : écart entre l'horloge locale et la référence. **Dérive** (*drift*) : variation de cet écart dans le temps, souvent exprimée en ppm. **Jitter** : variation rapide de l'offset. Une dérive lente peut être corrigée par l'asservissement ; un saut brutal doit alerter. **Leap seconds** et **smearing** compliquent les comparaisons : deux systèmes peuvent être « à l'heure » avec des conventions différentes. Documentez la convention et évitez les comparaisons naïves autour d'un saut.

### 5.0.1 La pile PTP : messages, transports et calcul

PTP (IEEE 1588 / IEC 61588) échange des messages horodatés entre un maître (ou grandmaster) et des esclaves :

- **Sync** : le maître annonce son temps d'émission ; en mode *two-step*, le timestamp exact d'émission part dans un **Follow_Up** (le matériel ne peut souvent pas insérer le timestamp dans le paquet en cours). En mode *one-step*, le timestamp est inséré à la volée.
- **Delay_Req / Delay_Resp** : l'esclave mesure son temps d'envoi `t3` et de réception `t4` de la réponse ; avec `t1` (Sync) et `t2` (réception du Sync), il obtient l'offset et le délai moyen.
- **Pdelay_Req / Pdelay_Resp / Pdelay_Resp_Follow_Up** : variante *peer-to-peer* qui mesure le délai du lien entre deux ports voisins, plutôt que de bout en bout.
- **Announce** : transporte la qualité et l'identité de l'horloge pour le BMCA.
- **Signaling** et **Management** : négociation (unicast, taux), interrogation par `pmc`.

Le calcul classique, en supposant le chemin symétrique, est :

`offset = ((t2 − t1) − (t4 − t3)) / 2` et `delay = ((t2 − t1) + (t4 − t3)) / 2`.

Le terme `correctionField` transporte les corrections des transparent clocks et des one-step ; ignorez-le et vous introduisez jusqu'à des microsecondes d'erreur. Les transports sont Ethernet L2 (EtherType `0x88F7`), UDP/IPv4 (`319` pour les événements, `320` pour le général) ou IPv6 ; le multicast standard est `224.0.1.129` avec TTL 1, ce qui limite le domaine au lien local. Les **domain numbers** isolent plusieurs instances PTP sur le même réseau : un mauvais domaine est une cause fréquente de « pas de synchronisation ». Les profils imposent des contraintes : IEEE 1588 default, telecom G.8275.1 (P2P, L2, transparent clocks), G.8275.2 (UDP unicast), 802.1AS/gPTP (bridges et audio/vidéo). Un profil mal aligné entre l'esclave et le réseau produit des messages ignorés ou des corrections incohérentes.

### 5.0.2 BMCA : élection du grandmaster et topologie

Le **BMCA** (*Best Master Clock Algorithm*) compare les `Announce` reçus selon une hiérarchie d'attributs : `priority1`, `clockClass`, `clockAccuracy`, `offsetScaledLogVariance`, `priority2`, puis `clockIdentity` (départage). Chaque port décide s'il est maître, esclave ou passif ; dans un réseau correct, tous convergent vers le même grandmaster, et un changement de GM se traduit par une courte période de reconfiguration, potentiellement un pas ou une dérive temporaire. En pratique :

- `priority1` et `priority2` servent à forcer un GM préféré (par exemple un récepteur GNSS) ; `clockClass` encode la qualité (par exemple 6 pour une horloge verrouillée GNSS, valeurs dégradées en holdover).
- Un réseau plat sans frontière de domaine peut élire un GM inattendu (un switch, une VM, un équipement non désiré) : filtrez les `Announce` indésirables et contrôlez les interfaces.
- Les boucles ou les topologies redondantes exigent des boundary clocks/transparent clocks bien configurés ; un mauvais port peut créer des oscillations de rôle.
- Les événements normaux (bascule GM, perte d'`Announce`, changement de qualité) doivent être alertés : la synchro peut rester « verte » en offset courant alors que la traceabilité (`timeTraceable`, `frequencyTraceable`) a chuté.

### 5.0.3 Transparent clocks, boundary clocks et switches

Un **transparent clock** (TC) mesure le temps de résidence d'un message PTP dans le switch et ajoute cette valeur au `correctionField`. En **E2E**, il corrige les messages entre maître et esclaves ; en **P2P**, il fournit aussi la mesure du délai de chaque lien. Sans TC, la résidence dans les files du switch (souvent des dizaines de µs à quelques ms sous charge) se retrouve intégralement dans l'erreur de synchronisation. Une **boundary clock** (BC) termine PTP sur chaque port et régénère le temps, ce qui segmente les domaines et isole les délais ; c'est plus précis mais plus complexe à opérer.

Points de vigilance : la précision du timestamping du switch (souvent au niveau MAC/PCS, avec un point de référence différent de celui de la NIC), l'**asymétrie** des chemins (fibres, queues, VLAN, nombres de sauts), la prise en charge matérielle réelle (un switch « PTP aware » peut n'être qu'un TC logiciel limité), la priorité/QoS des messages PTP (VLAN avec PCP élevé), et la stabilité sous charge : un `correctionField` précis ne sert à rien si le switch émet parfois des résidences erratiques ou perd des paquets PTP. Vérifiez la configuration du switch (TC/BC, profil, domain, VLAN, PTP priority) et mesurez l'offset **à travers** le switch, pas seulement sur la liaison directe.

### 5.0.4 Timestamping matériel, PHC et servomécanisme

Une NIC compatible expose une **PHC** (*PTP Hardware Clock*), visible sous `/dev/ptpN` et souvent liée à `CLOCK_REALTIME` par le kernel ; `ethtool -T <if>` indique le `PHC index` et les capacités (`hardware-transmit`, `hardware-receive`, `hardware-raw-clock`). Pour dater un paquet au plus près de la ligne, activez le timestamping matériel côté socket (`SO_TIMESTAMPING` avec `RAW_HARDWARE`/`SYS_HARDWARE`) et côté driver (`SIOCSHWTSTAMP` ou outillage `ptp4l`). Le point de timestamp est important : MAC, PHY ou SerDes ; deux NICs de constructeurs différents n'ont pas le même point de référence, donc une latence « matérielle » peut inclure un délai fixe d'interface.

L'asservissement (servo) ne se contente pas de lire l'offset : il pilote la fréquence de l'horloge locale (et parfois la phase) pour converger sans sauts permanents. `ptp4l` implémente un PI (voire `linreg`) avec un pas initial ou un slew ; `phc2sys` asservit `CLOCK_REALTIME` (ou `CLOCK_MONOTONIC`) à la PHC, ou inverse ; `ts2phc` cale la PHC sur une source externe (GNSS 1PPS). Réglez les gains et les taux de poll avec prudence : trop agressif, le servo amplifie le bruit de mesure et la charge ; trop lent, il ne suit pas la dérive thermique. Après un démarrage, un step initial est normal ; un step en pleine session est un incident à journaliser et à corréler avec les mesures. Surveillez `offset`, `freq` (en ppb/ppm selon l'outil), `path delay`, et l'état du servo. Vérifiez la convention d'échelle : TAI vs UTC et le nombre de secondes intercalaires ; mélanger les deux fausse toute comparaison temporelle.

### 5.0.5 Offset, dérive, jitter et PTP face à NTP

Les unités doivent être explicites : `1 ppm = 1 µs/s = 3,6 ms/h = 86,4 ms/jour`. Une dérive résiduelle de 1 ppm sur une heure décale les horloges de 3,6 ms, bien au-delà de tout budget de latence de trading ; c'est pourquoi la synchronisation doit être continue, pas ponctuelle. L'**offset** est l'écart instantané ; la **dérive** (fréquence) est la pente de l'offset ; le **jitter** est la dispersion rapide autour de la tendance (important pour la reproductibilité des mesures et pour la stabilité du servo). Sur une mesure de latence, l'erreur d'horloge s'ajoute directement : un offset de ±10 µs sur deux machines peut créer ±20 µs d'erreur sur un aller-retour, et une latence négative est le signe d'un offset ou d'une conversion de domaine erronée.

| Critère | PTP | NTP |
|---|---|---|
| Précision typique | Sous-µs à ns avec matériel et TC/BC | Milliseconde (LAN) à quelques ms (WAN) |
| Horodatage | Matériel NIC/switch, PHC | Logiciel (parfois HW timestamp en kernel) |
| Infrastructure | Switches PTP-aware, GM, domaines, profils | Serveurs NTP/chrony, routeurs, Internet |
| Intervalle de sync | Souvent 1 s ou 125 ms (profils telecom) | 64 s et plus, adaptatif |
| Robustesse WAN | Plus sensible à la topologie et aux files | Éprouvé, tolérant à la latence et aux pertes |
| Usage trading | Référence commune pour mesures et logs | Synchronisation générale, journaux, secours |

PTP n'est pas « NTP en mieux » dans tous les contextes : sans switches transparents, sans matériel compatible et sans surveillance, PTP peut être moins fiable que NTP. Souvent, on exploite les deux : PTP pour la précision et les timestamps matériels, NTP/chrony pour la supervision, le fallback et les machines non équipées, avec une détection claire du domaine utilisé par chaque mesure.

### 5.0.6 Architecture, modes de défaillance, sécurité et holdover

**Architecture de référence** : une ou deux sources GNSS (redondées) alimentent un grandmaster ; des boundary clocks ou transparent clocks distribuent le temps ; chaque NIC de trading possède sa PHC synchronisée, et `phc2sys`/`ts2phc` aligne l'horloge système ; les applications comparent des timestamps convertis dans un domaine documenté. Prévoyez la redondance (deux GMs, deux chemins, deux récepteurs GNSS) et une supervision qui compare les sources, pas seulement l'offset local.

**Modes de défaillance** : perte du GM ou de l'`Announce` (bascule BMCA, holdover) ; dérive de l'oscillateur en holdover ; asymétrie de chemin ou erreur de `correctionField` ; switch non PTP ou mal configuré (résidence non corrigée) ; VLAN/PCP qui perd les messages PTP ; mauvais domaine ou profil ; perte de messages par congestion ou CPU saturé ; `tx_timestamp_timeout` dépassé (timestamp matériel non récupéré) ; dérive entre PHC et horloge système si `phc2sys` s'arrête ; step inattendu ; seconde intercalaire ; virtualisation (horloge PTP émulée, `/dev/ptp` absent) ; NTP activé sur la même machine qui « corrige » l'horloge en parallèle de PTP. Chaque mode doit avoir un symptôme mesurable (`master offset` qui grandit, `freq` qui sature, `gmPresent=0`, `timeTraceable=0`) et une action associée dans le runbook.

**Sécurité** : PTP est un protocole de confiance par défaut ; un équipement malveillant ou mal configuré peut annoncer un meilleur GM et décaler toute la salle. Mesures : ACL et filtrage des messages PTP sur les ports, désactivation des ports non utilisés, VLAN de management séparé, authentification (TLV d'intégrité, 802.1AS), contrôle des `Announce` et surveillance des changements de GM, accès privilégié restreint aux équipements réseau et aux fichiers de configuration, journalisation des commandes de management, protection physique des récepteurs GNSS (attaque par brouillage ou spoofing), mises à jour de firmware. Le temps est une dépendance de sécurité : une horloge compromise peut fausser les logs, les signatures et les décisions de trading.

**Holdover** : à la perte de la référence, l'oscillateur local continue sur sa dernière fréquence connue. La qualité de l'oscillateur (TCXO, OCXO, rubidium) et la stabilité thermique déterminent la dérive pendant cette période. Exemple : un résidu de 0,3 ppm accumule 1,08 ms par heure ; un oscillateur à 0,01 ppm n'accumule que 36 µs par heure. Définissez une durée maximale de holdover, surveillez l'offset prévu par rapport au budget, et dégradez explicitement le comportement (avertir, élargir l'incertitude, suspendre les décisions basées sur la latence) au lieu de continuer silencieusement. Un step de rattrapage après holdover doit être identifiable dans les mesures : sinon une latence apparente devient ininterprétable.

## 5.1 Mesurer et vérifier

Vérifications de base :

```bash
timedatectl
chronyc tracking
chronyc sources -v
pmc -u -b 0 'GET TIME_STATUS_NP'
ethtool -T eth0
ptp4l -i eth0 -m -s
phc2sys -s eth0 -c CLOCK_REALTIME -m
```

Ne comparez pas des timestamps pris sur des machines non synchronisées. Pour une latence de bout en bout, utilisez une source de temps commune (PTP) ou mesurez des segments séparés avec leurs propres horloges. Pour un flux de market data, distinguez le timestamp exchange, le timestamp NIC à la réception et le timestamp applicatif ; la différence entre les deux derniers est votre latence d'ingestion, pas la latence exchange.

Une bonne pratique est de **journaliser l'offset et la qualité de synchronisation** avec les mesures. Une latence p99 de 50 µs n'a pas la même valeur si l'horloge dérive de 100 µs. Ajoutez des alertes sur l'offset maximal, la perte de grandmaster et la qualité des sources.

## 5.2 TP 5 : Offsets, dérive et décision

**Objectif** : analyser une série d'offsets, calculer la dérive et appliquer un seuil d'alerte.

```python
from __future__ import annotations

import statistics


offsets_us = [12, 9, 7, 4, 2, -1, -3, -6]
elapsed_s = 60
threshold_ppm = 1.0
mean_us = statistics.mean(offsets_us)
max_abs_us = max(abs(value) for value in offsets_us)
delta_us = offsets_us[-1] - offsets_us[0]
drift_ppm = delta_us / elapsed_s
status = "OK" if abs(drift_ppm) <= threshold_ppm and max_abs_us <= 50 else "ALERTE"
print(
    f"n={len(offsets_us)} mean_us={mean_us:.1f} max_abs_us={max_abs_us} "
    f"derive_ppm={drift_ppm:.2f} statut={status}"
)
```

**Travail demandé** :

1. Pourquoi une dérive de quelques ppm peut-elle fausser une mesure de latence sur une heure ? Faites le calcul.
2. Ajoutez un timestamp exchange et un timestamp NIC ; comment calculer la latence d'ingestion sans mélanger les horloges ?
3. Le grandmaster PTP disparaît. Que doivent faire l'application et l'alerting ? Quel comportement par défaut choisissez-vous ?
4. Pourquoi `chronyc tracking` et `pmc` peuvent-ils afficher des informations différentes ? Laquelle utilisez-vous pour une mesure de trading ?
5. Un saut d'offset de 2 ms est observé. Est-ce un problème de dérive ou un saut d'horloge ? Quelles vérifications ?

**Résultat attendu** : `n=8 mean_us=3.0 max_abs_us=12 derive_ppm=-0.30 statut=OK`. Le seuil de 50 µs est un exemple ; adaptez-le à votre budget et à votre matériel.

### Lecture pas à pas du TP 5 et des commandes

| Étape / commande | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `timedatectl` | Montre l'heure, le fuseau et le service de synchronisation actif | `NTP service: active`, horloge synchronisée | Une horloge « synchronisée » ne dit pas si c'est PTP ou NTP |
| `chronyc tracking` | Lit l'offset, la fréquence et la référence NTP | Offset faible et stable, référence joignable | Un offset négatif n'est pas une erreur de signe : lisez le sens |
| `ethtool -T <if>` | Liste les capacités de timestamping de la NIC | `hardware-transmit`, `hardware-receive`, `hardware-raw-clock` | Support déclaré ≠ précision réelle mesurée |
| `ptp4l -m` / `pmc` | Supervise l'esclave PTP et interroge le GM | `master offset` proche de zéro, pas de saut brutal | Un GM non redondant ou un switch non PTP dégrade tout |
| `phc2sys` | Recale l'horloge système sur la PHC (ou l'inverse) | Convergence douce, pas de saut en production | Inverser le sens de synchronisation crée une boucle |
| Calcul d'offset par échantillon | Compare timestamp local et référence | `mean_us=3.0`, `max_abs_us=12` | Un offset moyen faible peut cacher un jitter ou un saut |
| Dérive en ppm | Estime la pente de l'offset dans le temps | `derive_ppm=-0.30` | Un échantillon trop court ou un saut NTP fausse la pente |
| Verdict | Compare offset, dérive et jitter aux seuils | `statut=OK` pour le jeu de données fourni | Le seuil de 50 µs est un exemple : adaptez-le au budget et au matériel |

Dans le TP 5, séparez toujours l'analyse en trois questions : l'offset est-il dans le budget, dérive-t-il lentement, ou saute-t-il ? Une dérive lente se corrige par l'asservissement ; un saut brutal déclenche une alerte et doit être corrélé aux événements PTP/NTP. Ne comparez jamais des timestamps de domaines différents avant conversion.

### Dépannage

- **Latences négatives** : timestamps de domaines différents ou ordre de capture inversé.
- **Offset instable** : congestion du réseau PTP, switch non transparent, source de temps mauvaise, ou charge CPU excessive.
- **Timestamp matériel absent** : pilote/NIC non compatible, ou option non activée dans l'application.

## 5.3 Quiz

1. Quelles sont les différences entre TSC, horloge système et PHC ?
2. Pourquoi le timestamping matériel réduit-il l'incertitude ?
3. Quelle différence entre offset, dérive et jitter ?
4. Pourquoi PTP est-il plus adapté que NTP à la mesure de latence locale ?
5. Que faire si la synchronisation est perdue pendant une session de trading ?

> **À retenir**
> Une mesure de latence n'est fiable que si les **horloges** le sont. Utilisez le timestamping matériel quand c'est possible, surveillez offset et dérive, et documentez la convention de temps avant de comparer des événements.

# Module 6 : Capture, observabilité et diagnostic

> **Objectifs**
>
> - Choisir le bon niveau de capture et de métriques sans perturber le chemin critique.
> - Utiliser `tcpdump`, `tshark`, `perf`, `ftrace`, eBPF et les compteurs NIC pour localiser une latence.
> - Distinguer perte, retransmission, drop, coalescing et attente applicative.
> - Réaliser l'atelier : analyser une trace synthétique et produire un diagnostic.

**Durée** : 4 h · **Prérequis** : modules 1 à 5 · **Atelier associé** : analyse de traces.

## 6.0 Comprendre les concepts

### Vue d'ensemble

Diagnostiquer une latence, c'est un travail de **détective** : on a un symptôme (« le p99 monte »), plusieurs suspects (ring, IRQ, pile TCP, application, switch, horloge) et des instruments qui, chacun, éclairent un étage différent sans voir les autres.

Deux principes simples avant tout outil :

1. **Le symptôme n'est pas la cause.** Un `drop` compté sur la NIC, une latence applicative et un retard de timestamp peuvent décrire le même incident à trois endroits différents. Il faut relier les mesures par une **horloge commune** et un même instant.
2. **Observer change le système.** `tcpdump`, `perf` et eBPF consomment du CPU, des buffers et de la bande passante. Une capture complète pendant un pic peut créer la latence que vous cherchez. Préférez des fenêtres courtes, des filtres, des compteurs et des captures déclenchées.

```text
 symptôme (p99, drop, retransmission, latence applicative)
      │
      ▼
 [ compteurs NIC ]  →  drop matériel, erreur physique, ring plein ?
      │
      ▼
 [ noyau ]          →  softirq en retard, time_squeeze, retransmissions, socket bloqué ?
      │
      ▼
 [ application ]    →  file applicative, allocation, GC, verrou, réveil tardif ?
      │
      ▼
 [ réseau/externe ] →  switch, bourse, PTP, perte de lien ?
```

![Du symptôme à la preuve : les quatre étages à interroger et la règle de l'horloge commune](assets/10-diagnostic.svg)

Ce module fournit les outils de chaque étage (compteurs, `ss`, eBPF, `perf`, captures) et un playbook pour partir du symptôme sans se perdre.

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 5, savoir lire un en-tête UDP/TCP (ports, séquence, ACK), utiliser `tcpdump` et `ss` de base, et interpréter un percentile.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Observabilité multi-niveaux | Combiner compteurs matériels, métriques kernel, traces et captures | Chaque outil seul est soit trop coûteux, soit trop aveugle |
| Compteur NIC (`ethtool -S`) | Compteurs internes de la carte : drops, erreurs, pause, ring | Révèle une perte avant le kernel ou un ring saturé |
| Compteur kernel (`ss`, `nstat`) | Retransmissions, pertes, erreurs, files et RTT par socket | Distingue un problème réseau d'un problème applicatif |
| BPF / filtre de capture | Programme ou filtre qui ne copie que les paquets utiles | Un filtre trop tardif sature le CPU et le disque |
| AF_PACKET / raw socket | Accès kernel aux trames pour une capture ou un outil spécialisé | Puissant mais coûteux et sensible : à borner et protéger |
| Ring buffer de capture | File mémoire entre la NIC/kernel et l'outil de capture | Trop petite = drops de capture silencieux |
| `snaplen` | Nombre d'octets conservés par paquet | Garder 64 octets suffit pour les en-têtes, mais pas pour un FIX complet |
| Source de timestamp | Horloge système, NIC ou horodatage de capture | Deux captures avec des sources différentes ne se comparent pas |
| Gap de séquence | Numéro manquant dans un flux ordonné | Signature d'une perte, d'un filtre ou d'un décalage de capture |
| Attente / file | Temps passé entre réception et traitement applicatif | Un paquet arrivé à l'heure peut être traité trop tard |
| `perf` / `ftrace` / eBPF | Traces des fonctions, réveils et chemins chauds | Localise le kernel et les réveils quand les captures ne suffisent pas |
| Échantillonnage | Ne tracer qu'une fraction des événements | Réduit le coût, mais peut rater l'événement rare qui cause l'incident |
| Artefact de capture | Fichier borné, horodaté, avec version de config et source | Sans métadonnées, une trace n'est pas reproductible |

### Schéma : du symptôme à la preuve

```text
symptôme (p99, perte, ordre en retard)
   |
   +-> compteurs NIC : drops ? erreurs ? pause ? ring ?
   +-> compteurs kernel/socket : retrans ? rcvbuf ? rtt ?
   +-> métriques app : file, temps de décodage, attente risk
   +-> capture ciblée : le paquet est-il arrivé, quand, dans quel ordre ?
   +-> trace kernel/eBPF : réveil, ordonnanceur, fonction chaude
   |
   v
corréler MÊME fenêtre + MÊME source de temps -> hypothèse -> test borné
```

> **En production / hedge fund** : Les compteurs tournent en permanence car ils coûtent peu ; la capture est déclenchée par un seuil ou une erreur et limitée en durée, taille et filtre. Sur des flux d'ordres, la charge utile est chiffrée, l'accès aux captures est restreint et les artefacts sont conservés avec la version de configuration. On ne laisse jamais `tcpdump -w` sans limite sur un serveur critique.
>
> **Erreur de débutant** : Lancer une capture complète pendant un pic, lire des compteurs absolus sans delta, ou comparer un timestamp d'application avec un timestamp de capture sans vérifier leur source. La capture elle-même peut créer la latence que l'on cherche.
>
> **À savoir expliquer** : La question à laquelle répond chaque niveau : le paquet est-il arrivé (capture/compteur NIC), a-t-il été dropé (compteur), combien de temps a-t-il attendu (files/traces), quand l'application l'a-t-elle traité (métrique applicative). Expliquez aussi pourquoi une capture timée par le kernel ne prouve pas un timestamp matériel.

Observer un système à faible latence est un compromis : une capture complète peut saturer le disque, le CPU et la NIC ; un échantillonnage trop agressif rate l'événement rare. La bonne stratégie est **multi-niveaux** : compteurs matériels peu coûteux en permanence, métriques kernel agrégées, traces applicatives échantillonnées, captures déclenchées sur seuil ou sur erreur. Le diagnostic doit pouvoir répondre à : le paquet est-il arrivé ? quand ? a-t-il été dropé ? combien de temps est-il resté dans chaque file ? où l'application l'a-t-elle traité ?

Les **compteurs NIC** (`ethtool -S`) révèlent les drops, erreurs, pause frames et événements de ring. Les compteurs kernel (`ss -ti`, `nstat`, `netstat -s`) montrent retransmissions, pertes, erreurs de socket et files. Les **traces** (`perf`, `ftrace`, eBPF) montrent les fonctions, les réveils et les chemins chauds. Les **captures** (`tcpdump`, `tshark`, AF_PACKET) donnent le contenu et les timestamps, mais ajoutent du coût et peuvent exposer des données sensibles.

La **capture** doit être filtrée au plus tôt (BPF), bornée en taille et en durée, et si possible écrite sur un disque dédié. Pour un flux de marché, capturez les en-têtes ou un échantillon, pas nécessairement la charge utile complète. Pour un ordre, la traçabilité peut exiger la capture complète, mais avec chiffrement et contrôle d'accès. Ne laissez pas une capture `tcpdump -w` illimitée sur un serveur de production.

Les **timestamps** de capture ont leur propre précision : `tcpdump` peut utiliser l'horloge système ou un timestamp matériel selon l'option et la plateforme. Vérifiez la source avant de conclure. Une différence de 50 µs entre deux captures peut être une différence d'horloge, pas de réseau.

### Niveaux d'observabilité et budget d'instrumentation

Un système de trading se surveille par **couches découplées**, chacune répondant à une question différente avec un coût différent. La règle de conception est de rendre l'observation permanente quasi gratuite et l'observation profonde déclenchable à distance, sans jamais dépendre d'une capture pour savoir si le système est sain.

| Couche | Ce qu'elle prouve | Coût typique | Fréquence | Rétention |
|---|---|---|---|---|
| Physique/NIC | Trame reçue, CRC, pause, negotiation, lien | Quasi nul (registres) | 1 s à 10 s | Semaines |
| Ring/pilote | Débit accepté, drops, coalescing, NAPI | Faible | 1 s à 10 s | Semaines |
| Kernel/socket | Files, retransmissions, erreurs, wakeups | Faible à moyen | 1 s à 10 s | Jours à semaines |
| Application | Latence par étage, gaps, profondeur de traitement | Moyen (compteurs/percpu) | 100 ms à 1 s | Jours |
| Trace ponctuelle | Chemin exact d'un paquet ou d'un échec | Moyen à élevé | Déclenchée (minutes) | Heures à jours |
| Capture paquet | Contenu, séquence, acquittement, timing fin | Élevé (CPU, disque, I/O) | Déclenchée et bornée | Minutes à heures |

Le **budget d'instrumentation** se chiffre : sur un cœur à 3,2 GHz, viser moins de 0,5 % de CPU pour les compteurs permanents, moins de 2 % pour un échantillonnage `perf` à 99 Hz pendant un diagnostic, et accepter ponctuellement 5 à 15 % pour une capture complète déclenchée sur un serveur dédié au diagnostic. Ces valeurs se mesurent en comparant le débit et le p99 avec et sans instrumentation, à charge identique, sur une machine de référence. Une instrumentation non mesurée est une hypothèse, pas une garantie.

Trois principes évitent la dérive : **borner** chaque source (taille, durée, cardinalité des labels), **séparer** le chemin de collecte du chemin critique (buffer asynchrone, disque dédié, collecte hors bande) et **corréler** par un identifiant commun (session, séquence, timestamp matériel). Les métriques agrégées disent « quelque chose se dégrade » ; seules des traces ou une capture bornée disent « ce paquet-là, à cet étage-là ».

### Compteurs NIC et lecture cohérente

`ethtool -S eth0` expose des compteurs qui n'ont pas tous la même sémantique. Distinguez les compteurs **de reception** (`rx_packets`, `rx_bytes`, `rx_discards`, `rx_errors`, `rx_missed_errors`, `rx_out_of_buffer`, `rx_no_buffer_count` selon le pilote), les compteurs **de transmission** (`tx_discards`, `tx_errors`, `tx_timeout`), les compteurs **de pause et de contrôle** (`rx_pause`, `tx_pause`, `rx_prio*_pause`), et les compteurs **par queue** quand le pilote les expose. Un `rx_missed_errors` qui augmente indique généralement un ring plein ou un CPU incapable de vider les descripteurs, pas une erreur physique ; un compteur CRC/FCS qui augmente indique un problème de câble, d'optique ou de transceiver. Un `tx_discards` peut venir d'un ring TX plein ou d'une politique de queue.

Les compteurs matériels sont souvent des entiers 32 bits qui **débordent** (wrap) et ne sont pas lus atomiquement. Collectez par delta sur une fenêtre courte, avec un compteur 64 bits ou une gestion explicite du wrap, et évitez de comparer des instantanés pris à des moments différents sur deux machines sans tenir compte du décalage. `ethtool -S --json` (si votre version le supporte) facilite l'export vers le collecteur ; sinon normalisez la sortie texte. Complétez par `ethtool -g` (tailles de rings), `ethtool -c` (coalescing), `ethtool -l` (queues), `ethtool -T` (timestamping) et `ethtool -i` (pilote, firmware, bus).

Côté kernel, `/proc/net/softnet_stat` expose par cœur les paquets traités, les drops de backlog (`dropped`), les `time_squeeze` (budget NAPI épuisé) et les `cpu_collision`. Un `time_squeeze` élevé signifie que le polling NAPI n'a pas vidé le ring dans son budget : augmentez `net.core.netdev_budget` ou `net.core.netdev_budget_usecs` avec prudence, ou réduisez la charge par queue. `/proc/net/snmp` et `/proc/net/netstat` donnent les compteurs TCP/UDP/IP (retransmissions, `RcvbufErrors`, `InErrors`, `ListenDrops`), `nstat -az` fournit les deltas et les compteurs désactivés, et `ss -ti` montre pour chaque socket la fenêtre, le RTT, la cwnd, les retransmissions, le `bytes_acked` et l'état des files. `/proc/net/sockstat` et `ss -tm` complètent la vue mémoire (`mem` en pages, bloc `skmem`: `r/rb/t/tb/w/bl/d`) : une file pleine ou une allocation qui grimpe sans hausse de sockets désigne une application lente. Attention : `ss` échantillonne un instant, il ne remplace pas une série temporelle.

| Indice observé | Première hypothèse | Contre-mesure de diagnostic |
|---|---|---|
| `rx_out_of_buffer` en hausse | Ring RX trop petit ou cœur trop lent | Baisser la charge par queue, augmenter le ring, vérifier IRQ/NAPI |
| `time_squeeze` en hausse | Budget NAPI insuffisant ou rafale | Mesurer le débit par cœur, ajuster budget, répartir les flux |
| `RcvbufErrors` / drops socket | Buffer applicatif plein, lecture trop lente | `ss -ti`, temps de traitement, taille de file, ralentir l'amont |
| Retransmissions TCP en hausse | Perte, congestion, ou RTT mal estimé | `ss -ti`, compteurs NIC/switch, capture TCP ciblée |
| CRC/FCS en hausse | Physique, optique, transceiver | Remplacer câble/optique, vérifier température et FEC |
| Pause frames en hausse | Congestion aval, buffer switch | Vérifier queues, PFC/ECN, débits et priorités |

### eBPF, perf et ftrace : portée, coût et sécurité

Les trois outils n'observent pas au même endroit. **ftrace** trace des fonctions du noyau et des événements prédéfinis ; `function_graph` donne un graphe d'appels très riche mais très coûteux, à réserver à un appel ciblé et à une durée courte. **perf** échantillonne des cycles, des cache-misses, des branches ou des événements logiciels et produit des profils statistiques ; `perf stat -a -- sleep 5` donne les compteurs matériels, `perf record -F 99 -g` un profil à 99 Hz, `perf top` une vue live. Un échantillonnage à 1 000 Hz sur tous les cœurs peut déjà dégrader un système déjà tendu ; commencez bas et augmentez seulement si le phénomène est rare. **eBPF** attache des programmes à des tracepoints, kprobes, uprobes, sockets, XDP ou cgroups, avec des maps par cœur et un ring buffer vers l'espace utilisateur. C'est l'outil le plus précis pour corréler un événement noyau et un PID, mais chaque sonde ajoute un coût et chaque map a une cardinalité.

Les pièges de l'eBPF sont classiques : une sonde sur une fonction appelée par paquet coûte par paquet ; une map avec une clé par flux explose en mémoire ; une sonde `kprobe` sur une fonction inline ou changée de nom casse silencieusement au changement de noyau ; un programme qui écrit trop dans un ring buffer perd des événements et fausse l'analyse. Préférez les **tracepoints stables** aux kprobes quand ils existent, agrègez dans le noyau avec des maps `percpu`, échantillonnez avec `bpf_get_prandom_u32()` ou un compteur, et mesurez toujours le surcoût par une comparaison A/B. Les programmes eBPF doivent être chargés avec des privilèges contrôlés (`CAP_BPF`, `CAP_PERFMON` selon la version du noyau) et le vérificateur impose des limites de complexité ; une erreur de vérification est un signal de sécurité, pas un obstacle à contourner.

`perf` et ftrace lisent aussi des adresses et des symboles : `kptr_restrict`, `perf_event_paranoid` et le verrouillage du noyau (`lockdown`) encadrent cet accès. Sur un serveur de production, ouvrez ces droits à un compte dédié, pendant une fenêtre définie, avec journalisation. Pour un problème de réveil ou d'ordonnancement, `perf sched` et les tracepoints `sched:sched_switch`, `sched:sched_wakeup`, `irq:softirq_*` sont plus adaptés qu'un flame graph global. Pour un problème d'allocation ou de verrou dans l'application, `perf record -g` avec symboles et un filtre de PID, ou des uprobes ciblées, sont préférables à une trace système complète. Enfin, un **flame graph** agrège des échantillons sur une durée : il montre où le CPU passe, pas quand ni pourquoi un paquet précis a été retardé. Un pic de latence invisible sur la moyenne CPU peut venir d'un réveil, d'un verrou ou d'une IRQ, que le flame graph ne met pas en évidence sans événements dédiés.

### Captures bornées et maîtrise du risque

Une capture se dimensionne avant d'être lancée. Le débit écrit vaut approximativement `paquets/s × (snaplen + en-têtes de capture) × 8` bits/s. À 250 000 paquets/s avec un snaplen de 128 octets et 64 octets d'en-tête de capture, on écrit environ 48 Mo/s, soit 2,9 Go/min : une capture « de quelques minutes » peut remplir un disque et perturber l'écriture des journaux. Avec un snaplen de 64 octets et un filtre limité à un port, le volume peut chuter d'un ordre de grandeur. Il faut donc choisir : le filtre **au plus tôt** (expression `pcap-filter` compilée en BPF dans le noyau, ou filtre XDP/eBPF avant la pile), le **snaplen** (en-têtes seuls pour le diagnostic, charge utile seulement si l'audit l'exige), la **durée**, la **taille** et la **rotation**.

```text
# Capture bornée : filtre strict, ring buffer, rotation, arrêt automatique
tcpdump -i eth0 -nn -tttt -s 128 -B 131072 -C 200 -W 5 -G 60 \
  -w /data/captures/flow_%Y%m%d_%H%M%S.pcap 'udp port 12345 and host 10.20.0.5'
```

Les options ci-dessus sont illustratives et dépendent de la version : `-B` fixe le buffer kernel en KiB, `-C` la taille de rotation en Mo, `-W` le nombre de fichiers, `-G` la durée par fichier. Vérifiez toujours la sémantique exacte de votre `tcpdump` avant de l'utiliser en production et testez la commande sur une machine de référence. `dumpcap` (Wireshark) gère nativement des anneaux de fichiers et des limites ; `tshark` permet d'écrire des champs ciblés plutôt que des paquets complets, ce qui réduit souvent le volume et l'exposition. Pour un flux de marché, capturer les en-têtes et les numéros de séquence suffit à diagnostiquer les gaps ; pour un ordre, la conservation de la charge utile peut être une obligation réglementaire, à traiter alors avec chiffrement au repos, contrôle d'accès, durée de rétention et journal d'accès.

La capture ne doit pas être un composant critique : disque dédié ou partition réservée, écriture asynchrone, surveillance de l'espace libre et arrêt automatique si le disque se remplit. Évitez de capturer sur le même disque que les journaux d'audit et le binaire ; évitez `-w -` vers un tube lent. En conteneur, vérifiez le namespace réseau et les permissions (`CAP_NET_RAW` ou `CAP_NET_ADMIN` selon l'outil), sinon la capture est vide ou voit le mauvais trafic. Enfin, une capture contient des données sensibles : chiffrez les fichiers au repos, limitez les accès par rôle, notez qui a capturé quoi et pourquoi, et supprimez selon la politique de rétention. Une capture oubliée est à la fois un risque de sécurité et une source de bruit de mesure.

### Diagnostic de bout en bout : drops, retards, pertes

Le vocabulaire doit être précis, car les remédiations diffèrent. Un **drop** est un rejet explicite (ring plein, buffer socket plein, limite de débit, ACL) ; une **perte** est un paquet qui n'arrive jamais à l'application (physique, switch, route, filtre, mauvaise session) ; un **retard** est un paquet livré mais plus tard que prévu (queue, coalescing, ordonnanceur, réveil, verrou) ; une **attente applicative** est un paquet arrivé à temps mais traité tard (backlog, parsing, GC, journal synchrone). Un même symptôme « p99 élevé » peut venir de chacune de ces quatre familles, et une capture qui montre un paquet tardif ne prouve pas que le réseau est coupable.

Procédez dans l'ordre du chemin : (1) la trame est-elle arrivée ? compteurs PHY/CRC/FEC et compteurs de réception ; (2) la NIC l'a-t-elle acceptée ? `rx_out_of_buffer`, ring, pauses ; (3) le kernel l'a-t-il traitée ? `softnet_stat`, `time_squeeze`, IRQ, RPS/NAPI ; (4) la socket l'a-t-elle reçue ? `ss -ti`, `RcvbufErrors`, retransmissions, fenêtre ; (5) l'application l'a-t-elle lue et traitée ? temps de file applicative, timestamps d'entrée/sortie, CPU, verrous, logs ; (6) le chemin retour ou la sortie est-il en cause ? queues TX, pacing, sessions, acquittement. À chaque étape, notez la métrique qui **infirme** ou **confirme** l'hypothèse. Ne changez qu'un paramètre à la fois et comparez la distribution complète, pas seulement la moyenne.

| Signature observée | Où regarder d'abord | Ce que cela élimine |
|---|---|---|
| Gaps de séquence sans drop NIC | Switch, multicast, filtre, buffer app | Ring NIC et CPU local si compteurs propres |
| Drops NIC avec CPU bas | Ring, rafale, pause, NAPI | Application et parsing |
| CPU à 100 % sur un cœur, IRQ concentrées | Affinité IRQ, RSS, isolation | Réseau et horloge |
| p99 élevé, p50 stable, pas de drop | Queue, coalescing, réveil, verrou | Perte de paquets |
| Timestamps incohérents entre deux points | Source d'horloge, dérive, offset | Latence réseau réelle |
| Retransmissions TCP et RTT stable | Perte amont, congestion, buffer | Application seule |

### Analyse de trace et décomposition de la latence

Une trace utile relie des événements dans un **même domaine temporel**. Le timestamp matériel de la NIC (`SO_TIMESTAMPING` avec `SOF_TIMESTAMPING_RX_HARDWARE`) date la réception au plus près de la PHY ; le timestamp logiciel date la remise à la pile ou à la socket ; le timestamp applicatif date la lecture ou la décision. Si vous mélangez une horloge PTP et une horloge murale non synchronisée, vous mesurez l'écart entre horloges, pas la latence. Deux méthodes saines : convertir tous les timestamps vers un domaine commun avec un offset mesuré et une incertitude, ou comparer des intervalles dans un même domaine (latence NIC-à-NIC, ou application-à-application) et documenter la partie non couverte.

Décomposez ensuite la latence en **segments additifs** : `t_phy → t_ring → t_kernel → t_socket → t_app_read → t_decision → t_tx_queue → t_wire`. Chaque segment doit être mesurable ou borné par une hypothèse explicite. La somme des segments doit retrouver la latence totale à quelques microsecondes près ; un écart important révèle une horloge décalée, un segment manquant (par exemple le temps passé dans un proxy ou un switch) ou une erreur de définition. Pour les flux UDP de marché, la séquence permet de détecter les pertes que la NIC ne voit pas ; pour TCP, les numéros de séquence et d'acquittement permettent de distinguer retransmission, déséquencement et attente de fenêtre.

Le **coût de l'observation** doit être mesuré comme une variable de performance : une capture `tcpdump` sur un flux à fort débit peut ajouter des copies, des réveils et de la pression disque ; un `perf record` à fréquence élevée peut masquer ou créer des pics ; un `bpftrace` avec une sortie par paquet peut saturer le ring buffer. La méthode est simple : mesurer le p99 et le débit sans instrumentation, puis avec, sur la même charge et la même durée. Si l'écart est du même ordre que le phénomène étudié, l'outil fait partie du problème. Dans ce cas, réduisez la granularité (agrégation dans le noyau, échantillonnage, filtre plus strict), déportez la collecte ou utilisez un port miroir sur un switch vers une machine d'analyse.

## 6.1 Du symptôme à la mesure

| Symptôme | Première mesure | Piège |
|---|---|---|
| p99 élevé, moyenne correcte | histogramme, queue, drops | Regarder seulement la moyenne |
| Perte de messages | séquences, compteurs NIC/kernel | Confondre perte et retard |
| Jitter | inter-arrivée, réveils, IRQ | Capture trop lente |
| Débit plafonné | BDP, fenêtre, retransmissions | Buffer trop grand |
| Latence applicative | traces, timestamps, profilage | Mélanger les horloges |
| CPU saturé | `perf top`, flame graph, IRQ | Optimiser sans profil |

Commandes utiles (à adapter, certaines sont coûteuses) :

```bash
tcpdump -i eth0 -nn -tttt -c 1000 'udp port 12345'
tshark -i eth0 -f 'tcp port 4001' -T fields -e frame.time_epoch -e tcp.seq -e tcp.ack
ss -ti
ss -tm
cat /proc/net/sockstat
cat /proc/net/softnet_stat
nstat -az
perf top
perf record -g -p <pid> -- sleep 10
perf script | stackcollapse-perf.pl | flamegraph.pl > flame.svg
bpftrace -e 'tracepoint:syscalls:sys_enter_recvfrom { @[pid] = count(); }'
```

### Matrice de métriques par couche

Une métrique utile est **actionnable**, **peu coûteuse** et **attribuable** à une couche. Le tableau ci-dessous sert de point de départ pour un tableau de bord et pour un runbook. Les seuils doivent être dérivés du budget de latence et de la baseline, pas copiés d'un autre système.

| Couche | Métriques minimales | Seuil d'alerte typique | Piège |
|---|---|---|---|
| Lien/NIC | Débit RX/TX, erreurs, CRC, pause, drops, rings | Drops > 0, CRC > 0, pause soutenue | Compteurs cumulés non remis à zéro |
| Files kernel | `softnet_stat` drops, `time_squeeze`, backlog | Toute hausse de drop ou de squeeze | Confondre avec des drops NIC |
| TCP/socket | Retransmissions, RTT, cwnd, `RcvbufErrors`, bytes ack | Retrans > baseline ou RTT soutenu | RTT moyen masque les pics |
| Application | Latence par étage, profondeur de file, gaps, taux d'erreur | p99 > budget, gap > 0, file > borne | Mesurer seulement la moyenne |
| Horloge | Offset PTP, dérive, état de verrouillage, source active | Offset > seuil, holdover prolongé | Comparer deux horloges non alignées |
| Sécurité | Échecs d'authentification, accès aux secrets, audit | Anomalie ou pic d'échecs | Journal synchrone sur le chemin chaud |

### Playbooks d'incident ciblés

**Playbook 1 : p99 en hausse, débit stable, aucun drop.** Qualifier la fenêtre et le flux touché, vérifier si le p50 a bougé (dégradation globale) ou seulement la queue (phénomène transitoire). Regarder la profondeur de file applicative, les réveils (`perf sched`), le coalescing, les IRQ et l'offset PTP. Une capture bornée de 10 secondes sur un port ciblé permet de chercher un motif périodique (GC, snapshot, timer, rotation de log, collecte de métriques). Comparer avec la même heure la veille pour distinguer une charge récurrente d'un changement de configuration. Ne redémarrez pas avant d'avoir conservé les compteurs et les journaux.

**Playbook 2 : gaps de séquence sans drop NIC.** Vérifier d'abord si le flux est multicast : un switch peut dropper discrètement sur une queue congestionnée, ou le flux peut être filtré par une ACL ou un IGMP mal rejoint. Côté hôte, vérifier `ethtool -S`, `softnet_stat`, les filtres matériels et les compteurs par queue. Côté application, vérifier la détection de gap, la politique de récupération (snapshot, replay) et les journaux. Si les gaps sont corrélés à une charge CPU ou à une capture, le problème est local ; s'ils sont corrélés à un switch ou à un autre abonné, le problème est réseau ou émetteur.

**Playbook 3 : jitter et réveils.** Mesurer les inter-arrivées à la NIC et à l'application, puis comparer à la périodicité attendue. Vérifier `isolcpus`/`nohz_full`, l'affinité des IRQ, `irqbalance`, les C-states, la fréquence, les migrations de threads et les verrous de l'application. Un jitter qui augmente avec la charge sans perte est souvent un problème d'ordonnanceur ou de mémoire (NUMA, TLB, allocation) plutôt que de réseau. `perf sched latency` et les tracepoints de réveil donnent la distribution des attentes ; l'objectif est de savoir si le retard naît avant ou après la lecture de la socket.

**Playbook 4 : capture suspectée de dégrader le service.** Comparer la latence et le CPU avec et sans capture sur une fenêtre courte, réduire le snaplen et le filtre, déplacer l'écriture sur un disque dédié, vérifier que le ring buffer de capture ne déborde pas (`-B`) et que le disque n'est pas saturé. Si le service est déjà en incident, arrêter la capture permanente, conserver les fichiers utiles et passer à une capture déclenchée. Une capture ne doit jamais être la seule source de vérité : les compteurs doivent rester disponibles.

**Playbook 5 : saut d'horloge ou offset PTP.** Vérifier la source active, l'état de verrouillage, la bascule grandmaster, l'historique de l'offset et la présence d'un holdover. Un saut de plusieurs dizaines de microsecondes invalide les mesures de latence de la fenêtre : marquez les données concernées, ne comparez pas des runs avant/après sans recalibrer, et vérifiez si l'application utilise une horloge monotone ou l'heure réelle. Un offset stable mais faux décale toutes les mesures de la même quantité ; une dérive lente fausse les tendances longues.

**Playbook 6 : saturation d'un cœur ou IRQ storm.** Identifier le cœur chaud (`mpstat -P ALL`, `/proc/interrupts`, `softnet_stat`), la source (IRQ NIC, softirq, timer, processus), et si les flux sont correctement répartis. Vérifier RSS/RPS/RFS, le nombre de queues, l'affinité des IRQ et la présence d'un processus de capture ou de supervision sur le même cœur. Une IRQ storm peut venir d'un pilote, d'un firmware, d'un lien instable ou d'un flux mal filtré ; ne masquez pas l'IRQ sans comprendre la source. Toute correction doit être suivie d'une mesure de p99 et de drops sur une durée représentative.

### Analyse de trace : méthode reproductible

1. **Geler le périmètre** : noter l'heure, le flux, le nombre de messages, la version du binaire et de la configuration, les changements récents.
2. **Préserver** : copier les compteurs NIC, `ss -ti`, `nstat`, `/proc/interrupts`, les journaux applicatifs et l'offset PTP avant toute modification.
3. **Échantillonner** : choisir une fenêtre courte et représentative, avec un filtre strict et un débit d'écriture borné.
4. **Aligner** : convertir les timestamps vers un domaine commun documenté ; conserver l'incertitude de conversion.
5. **Décomposer** : calculer les segments de latence et les gaps ; rechercher périodicité, corrélation avec la charge et avec les IRQ.
6. **Tester** : une hypothèse, un changement, une mesure ; comparer p50, p99, p999, drops et erreurs.
7. **Tracer** : consigner la commande exacte, l'heure, le résultat, la limite de l'expérience et la décision.

Le piège classique est de **conclure trop vite** : un paquet vu tardivement dans une capture peut être un artefact de la capture, un paquet manquant dans une trace peut être un filtre trop strict, et un p99 calculé sur peu d'échantillons peut être dominé par un seul événement. Pour un flux à 10 000 messages/s, une fenêtre de 60 secondes donne 600 000 échantillons, ce qui rend un p999 interprétable ; pour un flux à 10 messages/s, un p99 sur une minute ne repose que sur quelques observations. Indiquez toujours le nombre d'échantillons et l'intervalle de confiance approximatif.

## 6.2 Atelier : Analyser une trace synthétique

**Objectif** : calculer les inter-arrivées, le jitter, les gaps de séquence et proposer un diagnostic.

```python
from __future__ import annotations

import statistics


arrivals_us = [0, 12, 23, 35, 50, 70, 95, 130, 180, 250]
sequences = [1001, 1002, 1003, 1004, 1005, 1006, 1008, 1009, 1010, 1011]
expected_interval_us = 12.0
gaps = [b - a for a, b in zip(arrivals_us, arrivals_us[1:])]
late = [gap for gap in gaps if gap > expected_interval_us * 1.5]
missing = [
    (a + 1, b - 1)
    for a, b in zip(sequences, sequences[1:])
    if b != a + 1
]
jitter_us = statistics.pstdev(gaps)
print(f"paquets={len(arrivals_us)} gaps={gaps}")
print(f"gap_max_us={max(gaps)} jitter_us={jitter_us:.2f} retards={late}")
print(f"sequences_manquantes={missing}")
print(f"diagnostic={'gap de sequence' if missing else 'latence'}")
```

**Travail demandé** :

1. Pourquoi un gap de séquence est-il plus grave qu'une arrivée tardive pour un flux de market data ? Que doit faire l'application ?
2. Ajoutez un timestamp matériel et un timestamp applicatif ; comment calculer la latence d'ingestion et la latence de traitement ?
3. Le jitter augmente mais les gaps sont stables. Quelles causes privilégiez-vous : réseau, IRQ, ordonnanceur, application ?
4. Proposez une politique de capture pour un flux d'ordres et un flux de market data. Quelles données masquez-vous ?
5. Comment vérifier que la capture elle-même ne crée pas la latence observée ?

**Résultat attendu** : `paquets=10 gaps=[12, 11, 12, 15, 20, 25, 35, 50, 70]`, `gap_max_us=70 jitter_us=19.26 retards=[20, 25, 35, 50, 70]`, `sequences_manquantes=[(1007, 1007)]`, `diagnostic=gap de sequence`. Le jitter et les retards indiquent une perturbation à partir du paquet 6 ; le gap de séquence confirme une perte.

### Décomposition de la latence et dimensionnement de capture

Le script ci-dessous reprend une trace horodatée dans un même domaine PTP et calcule les segments de latence, le p99 de bout en bout et le coût de capture correspondant. Il illustre deux règles : un percentile par étage ne s'additionne pas pour donner le percentile de bout en bout (les pires paquets diffèrent souvent selon l'étage), et le débit d'écriture d'une capture se calcule avant de lancer l'outil.

```python
from __future__ import annotations

import math


hw_rx = [0, 12, 23, 35, 50, 70, 95, 130, 180, 250]
app_rx = [9, 21, 33, 46, 62, 83, 109, 145, 196, 267]
decision = [24, 37, 49, 63, 80, 102, 129, 166, 218, 290]
wire_tx = [31, 45, 57, 72, 89, 112, 140, 178, 231, 304]


def pct(values: list[float], q: float) -> float:
    ordered = sorted(values)
    index = max(0, math.ceil(q / 100 * len(ordered)) - 1)
    return ordered[index]


wire_to_app = [a - h for h, a in zip(hw_rx, app_rx)]
processing = [d - a for a, d in zip(app_rx, decision)]
tx_path = [w - d for d, w in zip(decision, wire_tx)]
total = [w - h for h, w in zip(hw_rx, wire_tx)]
print(
    f"n={len(total)} total_p99_us={pct(total, 99)} total_max_us={max(total)}"
)
print(
    f"wire_to_app_p99_us={pct(wire_to_app, 99)} "
    f"processing_p99_us={pct(processing, 99)} tx_p99_us={pct(tx_path, 99)}"
)
dominant = "wire_to_app" if pct(wire_to_app, 99) >= pct(processing, 99) else "traitement"
print(f"etage_dominant={dominant}")

pps = 250_000
snaplen = 128
overhead = 64
mb_per_s = pps * (snaplen + overhead) / 1_000_000
print(f"capture_mb_par_s={mb_per_s:.1f} capture_60s_go={mb_per_s * 60 / 1000:.2f}")
```

Sortie attendue :

```text
n=10 total_p99_us=54 total_max_us=54
wire_to_app_p99_us=17 processing_p99_us=23 tx_p99_us=14
etage_dominant=traitement
capture_mb_par_s=48.0 capture_60s_go=2.88
```

Ici le p99 de bout en bout (54 µs) est égal à la somme des p99 par étage (17 + 23 + 14 = 54) par coïncidence sur cet échantillon ; en général la somme des p99 par étage surestime le p99 global car les paquets lents ne sont pas les mêmes à chaque étage. Pour interpréter, calculez toujours le percentile sur la latence totale **par paquet**, puis regardez la contribution des étages sur les paquets du dernier centile. La capture coûte 48 Mo/s, soit 2,88 Go en une minute : sans rotation ni disque dédié, elle peut saturer le stockage et fausser l'incident.

### Lecture pas à pas des commandes de capture et du diagnostic

| Étape / commande | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `tcpdump -i <if> -nn -tt -s <snaplen> -c <N>` | Capture bornée, sans résolution DNS, avec date et taille limitée | N paquets, horodatage, ports visibles | Sans `-c`/`-G`, la capture tourne indéfiniment ; `-s 0` copie tout |
| Filtre BPF (`host`, `port`, `tcp[tcpflags]`) | Ne copie que le flux utile | Volume réduit et ciblé | Un filtre trop restrictif masque le paquet d'erreur (ICMP, RST) |
| `tshark -r ... -T fields` | Extrait les champs et l'horodatage d'un pcap | Séquences, ACK, délais, retransmissions | Les timestamps restent ceux de la capture, pas ceux de la NIC |
| `ss -tin` | Lit les files, RTT, `cwnd`, `retrans`, `unacked` | Une socket avec file anormalement remplie | Un instantané unique ne montre pas l'évolution |
| `nstat -az` / `ethtool -S` | Compteurs cumulés kernel et NIC | `TcpRetransSegs`, drops, `time_squeeze` en delta | Lire des valeurs absolues au lieu de deltas corrélés au débit |
| `perf` / `ftrace` / eBPF | Trace les réveils, fonctions chaudes et chemins kernel | Latence entre réception et réveil applicatif | Coût de la trace lui-même ; échantillonner et borner |
| Script du TP 6 | Trie les arrivées, calcule gaps, jitter et retards | `paquets=10`, `gap_max_us=70`, `sequences_manquantes=[(1007, 1007)]` | Confondre jitter réseau et attente applicative dans la même mesure |
| Verdict | Croise gap de séquence et retards | `diagnostic=gap de sequence` | Un gap de capture peut venir de la capture elle-même : vérifiez ses drops |

En diagnostic réel, commencez par les compteurs (peu coûteux), puis capturez sur un seuil et sur une fenêtre courte. Pour chaque anomalie, notez la source du timestamp et l'endroit exact où il est pris. Un `gap` de séquence prouve une perte dans le flux observé, pas nécessairement dans le réseau : il peut venir de la capture, d'un filtre ou d'un buffer applicatif.

### Dépannage

- **Capture vide** : filtre trop restrictif, interface incorrecte ou trafic sur un autre namespace.
- **Timestamps incohérents** : source d'horloge différente entre capture et application.
- **Capture qui sature le CPU** : filtre BPF plus strict, snaplen réduit, écriture disque dédiée, échantillonnage.

## 6.3 Quiz

1. Pourquoi faut-il plusieurs niveaux d'observation ?
2. Quels compteurs distinguent un drop NIC d'une perte applicative ?
3. Pourquoi les timestamps de capture peuvent-ils induire en erreur ?
4. Quand une capture complète est-elle justifiée, et comment la protéger ?
5. Que révèle un flame graph qu'un compteur global ne montre pas ?
6. Pourquoi la somme des p99 par étage ne donne-t-elle pas le p99 de bout en bout ?
7. Comment dimensionner une capture pour un flux à 500 000 paquets/s sans saturer le disque ?
8. Quels compteurs permettent de distinguer un drop de ring NIC d'un drop de backlog kernel et d'un drop de buffer socket ?
9. Quels sont les risques d'une sonde eBPF attachée à chaque paquet sur le chemin critique ?
10. Pourquoi un offset PTP stable mais faux ne se voit-il pas dans une mesure d'intervalle local ?

> **À retenir**
> Diagnostiquez du **symptôme vers la mesure** : compteurs, queues, traces, captures. Filtrez tôt, bornez le coût, vérifiez les horloges et ne confondez jamais perte, retard et attente applicative.

# Module 7 : Architecture du chemin critique

> **Objectifs**
>
> - Concevoir une topologie réseau à faible latence : NIC, queues, CPU, NUMA, switches et redondance.
> - Comprendre les compromis entre colocation, cloud, bare metal et virtualisation.
> - Organiser le multicast, le failover, la supervision et les chemins de secours.
> - Réaliser l'atelier : auditer une conception et identifier les points de rupture.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 6 · **Atelier associé** : conception.

## 7.0 Comprendre les concepts

### Vue d'ensemble

Concevoir un chemin critique, c'est tracer **un itinéraire** sur une carte : entre l'endroit où naît le signal et l'endroit où arrive votre ordre, chaque composant est un carrefour avec sa propre latence, ses files et ses pannes possibles. Un bon itinéraire n'est pas seulement le plus court ; il doit aussi rester praticable si un pont est fermé.

```text
  bourse ──► fibre ──► switch A ──► NIC A ──► ring ──► cœur isolé ──► application
                          │                                  │
                          │ (domaine de panne distinct)      ├──► contrôle de risque
                          ▼                                  │
                        switch B (secours)                   └──► émission ordre
```

![Architecture redondée : deux chemins distincts, un ring, un cœur isolé et un plan de management séparé](assets/08-architecture.svg)

Trois idées à garder en tête :

- **Un maillon partagé est un point de panne commun.** Deux liens qui passent par le même switch ne sont pas deux chemins indépendants.
- **Chaque étage ajoute une file.** Ajouter un proxy, un sidecar ou une encapsulation VXLAN ajoute de la latence, du jitter et une surface d'attaque.
- **La redondance se teste.** Deux chemins ne valent que si le basculement est mesuré, documenté et répété.

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 6, bases de routage/commutation, savoir ce qu'est une adresse IP, un port, un VLAN et un flux TCP/UDP ; multicast, BGP et VXLAN sont définis ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Chemin critique | Suite d'étapes qu'un tick ou un ordre doit traverser pour produire l'effet attendu | Chaque saut, file ou chiffrement s'additionne au budget de latence |
| Saut / hop | Passage par un composant supplémentaire (switch, proxy, firewall, sidecar) | Ajoute latence, jitter, point de panne et surface d'attaque |
| Colocation | Hébergement physique près de l'exchange ou du lieu d'exécution | Réduit la propagation ; impose baie, énergie, froid et accès |
| Cloud / bare metal | Infrastructure virtualisée partagée / serveur dédié maîtrisé | Le cloud apporte élasticité mais variabilité et overlay ; le bare metal donne le contrôle |
| Overlay / VXLAN | Encapsulation L2 dans UDP/IP, port 4789, environ 50 octets d'overhead | Ajoute de l'encapsulation/décapsulation et un MTU à gérer ; peu adapté au chemin le plus critique |
| BGP | Protocole d'échange de routes entre systèmes autonomes | Utilisé pour anycast/redondance WAN ; la convergence se compte en ms à s, pas en µs |
| ASM / SSM (multicast) | Arbre multicast partagé / abonnement à une source précise | Le market data multicast exige adhésion, gestion des gaps et filtrage |
| IGMP / PIM | Signal d'adhésion d'un hôte / protocoles de construction d'arbre multicast | Un mauvais PIM ou IGMP crée des pertes ou des flux inutiles |
| Bonding LACP | Agrégation de liens avec répartition par hash | Un hash inadapté envoie tout un flux sur un lien saturé |
| Actif/passif, actif/actif | Secours qui ne traite rien / deux chemins qui traitent en parallèle | Détermine le temps de bascule et l'état des sessions TCP/FIX |
| RTO / RPO | Temps de reprise cible / perte de données acceptable | Cadre le choix de redondance, de réplication et de stockage |
| Domaine de panne | Ensemble de composants qui peuvent tomber ensemble | Deux liens qui partagent le même switch ne sont pas deux domaines |
| SLA / SLO | Engagement contractuel / objectif interne mesurable | Un budget de latence n'a de sens que rattaché à un SLO mesuré |
| Frontière de confiance | Coupe entre zones de niveaux de sécurité différents | Le chemin critique doit traverser le moins de frontières possible, mais les traverser proprement |

**VXLAN et BGP en clair** : VXLAN encapsule une trame Ethernet dans un paquet UDP/IP pour étendre un réseau L2 sur un underlay L3. Pratique pour le cloud et la segmentation, il ajoute un en-tête (environ 50 octets, donc un MTU à ajuster), un point d'encapsulation/décapsulation et de la variabilité : sur un chemin de trading ultra-critique, on préfère souvent un underlay L3 explicite ou un réseau dédié. BGP, lui, échange des routes entre AS ; il sert à la redondance et à l'anycast, mais sa convergence n'est pas instantanée et doit être testée en cas de panne de lien ou de session.

### Schéma : traversée complète et domaines de panne

```text
exchange
  |  lien physique / cross-connect           [domaine A]
  v
switch A (cut-through) ══ switch B (secours)  [domaine B distinct]
  |  VLAN/underlay dédié (pas d'overlay ici)
  v
NIC A / NIC B -> ring -> cœur isolé -> app
  |                                      |
  |                                      +-> risk gateway -> sortie ordre
  v
capture/PTP <-- plan de management séparé (kernel, firewall, logs)

chaque boîte = latence de séjour + file + point de panne + frontière de confiance
```

> **En production / hedge fund** : Une architecture se juge sur son pire chemin et ses domaines de panne : deux alimentations, deux switches, deux NIC, deux chemins de temps, deux liens, mais surtout des chemins réellement indépendants. Le plan de management, les logs et les sauvegardes ne passent pas par le chemin critique. Les bascules sont testées à froid puis à chaud, avec un objectif de perte de session borné et une mesure du temps de convergence.
>
> **Erreur de débutant** : Additionner des redondances qui partagent le même switch, le même rack ou le même PTP, ou mettre un proxy/overlay « pour la sécurité » sur le chemin le plus sensible sans mesurer son coût. Un basculement non testé est une hypothèse, pas une garantie.
>
> **À savoir expliquer** : Pourquoi le chemin le plus court n'est pas toujours le meilleur si la sécurité ou le contrôle exigent un saut, où placer chaque composant (switch, NIC, bypass, risk gateway), et comment VXLAN/BGP/multicast/bonding changent le MTU, la convergence, la perte et l'observabilité. Sachez aussi justifier colocation vs cloud et actif/passif vs actif/actif avec RTO/RPO et budget de latence.

Une architecture de trading à faible latence se conçoit **de bout en bout**, pas composant par composant. Le chemin critique relie l'exchange, le réseau, la NIC, le kernel/bypass, l'application, la risk gateway, l'ordre de sortie et l'accusé. Chaque ajout (firewall, proxy, load balancer, sidecar, encryption) ajoute des sauts, des files et des points de panne. La question n'est pas « quel est le composant le plus rapide ? » mais « quel est le chemin le plus court et le plus déterministe qui satisfait les exigences de sécurité et de contrôle ? ».

La **colocation** place les serveurs près de l'exchange pour réduire la propagation ; elle impose des contraintes de baie, d'alimentation, de refroidissement, de câblage et d'accès. Le **cloud** offre l'élasticité mais ajoute de la virtualisation, du réseau overlay et une variabilité de performance souvent incompatible avec les budgets les plus stricts. Une architecture hybride est fréquente : recherche/backtest dans le cloud, exécution colocalisée sur bare metal.

Le **multicast** est courant pour le market data : un émetteur, plusieurs abonnés, un arbre de distribution. Il faut gérer l'adhésion (IGMP/PIM), la perte, les gaps de séquence, la récupération (snapshot, replay), le filtrage et la sécurité. Le **unicast** simplifie la sécurité et le contrôle de flux mais multiplie les flux et la charge. Le choix dépend de la venue, du nombre de consommateurs et du besoin de scalabilité.

La **redondance** doit être testée : deux NIC, deux switches, deux liens, deux alimentations, deux chemins de temps. Un basculement non testé est une hypothèse. Définissez le mode (actif/passif, actif/actif, anycast, bonding LACP), le temps de détection, le temps de convergence et le comportement des sessions TCP/FIX pendant le basculement. Un `bonding` mal configuré peut hasher les flux sur un lien saturé ; un `failover` peut perdre les sessions.

La **supervision** doit être sur le chemin ou à côté sans le perturber : compteurs NIC, drops, offsets PTP, latence par segment, profondeur de file, taux de messages, gaps de séquence, état des sessions, erreurs applicatives. Les captures et traces lourdes doivent être déclenchées, pas permanentes.

### Architectures de référence et compromis

Trois familles couvrent la plupart des besoins, avec des variantes intermédiaires (VM dédiée, conteneur sur bare metal, SmartNIC, cross-connect physique, cloud dédié avec placement affinity). Le choix se fait par **exigence dominante** : latence de propagation, maîtrise du jitter, contrôle de la configuration, coût total ou élasticité.

| Architecture | Force | Faiblesse | Usage typique |
|---|---|---|---|
| Colocation bare metal | Propagation minimale, accès matériel, PTP maîtrisé | Coût fixe, capacité limitée, opérations sur site | Exécution d'ordres, market data critique |
| Colocation VM/nuage privé | Mutualisation, industrialisation | Hyperviseur, virtio, bruit voisin, IOMMU | Services moins critiques, préproduction |
| Cloud public | Élasticité, déploiement rapide, services managés | Jitter, réseau overlay, contrôle limité, sortie coûteuse | Recherche, backtest, analytics, débordement |
| Hybride | Recherche/backtest dans le cloud, exécution colocalisée | Complexité de synchronisation et de gouvernance | Cas le plus fréquent en trading |
| SmartNIC/DPU | Déport du contrôle, virtio accéléré, isolation | Complexité, dépendance fournisseur, observabilité | Séparation contrôle/données à grande échelle |

Une architecture hybride doit définir explicitement la **frontière de confiance** entre le cloud et la colocation : quels flux traversent Internet ou un lien privé, quelles données sont répliquées, quel chemin de secours est utilisable pendant une panne du cloud, et quelle est la latence de reprise. Le cloud peut être un excellent plan de secours **dégradé** (capacité réduite, modes limités, pas de trading haute fréquence), à condition d'être testé et de ne pas partager les mêmes dépendances (DNS, identity provider, message bus, region) que le chemin primaire.

### Redondance, domaines de panne et temps de convergence

La redondance utile se raisonne en **domaines de panne**, pas en nombre de composants. Deux NIC dans le même serveur, reliées au même switch, ne protègent pas d'une panne de switch ; deux switches dans la même baie ne protègent pas d'une panne d'alimentation ou de refroidissement ; deux chemins qui partagent le même grandmaster PTP ou le même routeur de bordure ne protègent pas de leur défaillance. Identifiez pour chaque composant ce qui tombe avec lui : alimentation, baie, ToR, spine, transceiver, firmware, configuration poussée par le même outil, opération humaine.

| Domaine de panne | Composants affectés | Contrôle de prévention | Temps de reprise attendu |
|---|---|---|---|
| Cœur/CPU | Thread applicatif, IRQ, polling | Isolation, redondance de serveur, N+1 | Secondes à minutes (bascule) |
| Carte NIC/PCIe | Queue, timestamping, lien | Deux NIC, deux slots, deux pilotes testés | Secondes (failover) |
| Switch/ToR | Tous les liens du rack | Deux ToR, MLAG ou routage redondé, deux alimentations | Millisecondes à secondes |
| Lien/optique | Flux traversant le lien | Deux liens, deux chemins, BFD | Millisecondes à secondes |
| Alimentation/refroidissement | Baie entière | Deux arrivées, onduleur, baie distincte | Minutes à heures |
| Horloge | Timestamps, ordonnancement | Deux grands maîtres, holdover, GNSS | Microsecondes (bascule PTP) |
| Configuration | Tous les serveurs | Versionnement, déploiement progressif, rollback | Minutes |
| Dépendance externe | Session, DNS, authentification | Cache, chemin de secours, suppression du chemin critique | Variable, à borner |

Le **mode de redondance** change le comportement pendant la panne. En actif/passif, le standby doit être chaud (configuration chargée, sessions établies ou rétablies rapidement) et la détection doit être indépendante du composant fautif. En actif/actif, il faut vérifier la symétrie des chemins, le retour par le même équipement (sinon TCP souffre du déséquencement) et la capacité restante après perte d'un membre. En bonding, le mode 802.3ad (LACP) répartit par hash : un flux unique reste sur un seul lien, donc la perte de ce lien coupe le flux même si l'agrégat existe ; le mode actif/passif bascule tout le trafic mais peut nécessiter des timeouts ARP ou des annonces gratuites. En anycast, la convergence BGP peut être plus lente que le temps de détection local et peut déplacer le trafic sans prévenir.

Mesurez toujours trois temps distincts : **détection** (combien de temps avant de savoir que le composant est mort), **convergence** (combien de temps avant que le trafic arrive ailleurs) et **rétablissement applicatif** (combien de temps avant que la session FIX soit de nouveau exploitable et qu'aucun ordre ne soit dupliqué). Le budget de bout en bout doit inclure le pire cas de ces trois temps, pas seulement le temps nominal.

### Multicast de production

Le multicast de marché repose sur un arbre de distribution et sur la capacité de chaque abonné à détecter et récupérer les pertes. Le choix entre ASM (IGMPv2/v3 avec rendez-vous) et SSM (IGMPv3, source spécifiée) détermine la complexité : SSM simplifie l'arbre et la sécurité, ASM ajoute un RP et des états. En production, vérifiez le TTL, les frontières de domaine, le filtrage par source et par groupe, le contrôle de tempête, la prise en charge PIM sur chaque switch, la capacité des tables multicast et le comportement en cas de lien redondant (asserts PIM, IGMP snooping, querier).

La perte multicast est **silencieuse** côté UDP : aucun accusé de réception, aucun retransmission automatique. L'application doit donc gérer un numéro de séquence par canal, détecter les gaps, distinguer une perte d'un déséquencement ou d'un doublon, et déclencher une récupération : snapshot cohérent, canal de replay, ou abandon du flux jusqu'à resynchronisation. Un flux de marché peut tolérer une perte si la décision n'est pas prise sur l'état incomplet ; un flux d'ordres ne le tolère pas. Documentez le SLA de récupération et testez-le en injectant des pertes contrôlées (filtre, tc netem, coupure de lien).

Les pièges de capacité sont fréquents : un switch dont le buffer est partagé peut dropper un flux multicast prioritaire au profit d'une rafale unicast ; la réplication d'un même flux vers de nombreux abonnés multiplie la charge de sortie ; un abonné qui rejoint un groupe en cours de session reçoit le flux à partir du prochain paquet et doit attendre un snapshot. Le **conflation** (ne conserver que le dernier état par instrument) réduit la charge applicative mais introduit une latence de traitement et perd la séquence ; il faut le distinguer d'une perte. Enfin, le chiffrement ou l'authentification au niveau du flux (par exemple MACsec) peut être pertinent sur un réseau partagé, mais ajoute du coût et de la complexité de clés.

### BGP, anycast et chemins de secours

BGP et anycast ne sont pas la réponse par défaut à un besoin de faible latence : ils servent surtout à distribuer un service à plusieurs sites, à absorber un DDoS ou à fournir un plan de secours géographique. Le temps de convergence BGP dépend des timers, de la détection de lien (BFD), de la capacité de calcul des routeurs et du nombre de préfixes ; un basculement BGP peut prendre de quelques centaines de millisecondes à plusieurs dizaines de secondes, et le chemin de secours peut avoir une latence très différente. Pour un flux de trading, préférez une topologie explicite et déterministe, avec des routes statiques ou des politiques locales, et réservez BGP à la bordure ou au plan de secours.

Si anycast est utilisé, vérifiez la **symétrie** et la **persistance** : un même client peut voir sa route changer en cours de session, ce qui casse les sessions TCP longues ou déplace le traitement. Utilisez des mécanismes de drainage (retrait des annonces, réduction du local-pref, BFD) plutôt qu'une coupure brutale, et testez la convergence avec des sessions réelles. Ne placez jamais DNS, authentification, métadonnées ou collecteur de logs sur le chemin critique : ces dépendances ajoutent des sauts, des timeouts et des modes de panne hors du contrôle du réseau de trading.

### Firewall et contrôle hors du chemin

Un firewall stateful qui inspecte chaque paquet sur le chemin critique ajoute de la latence, de la mémoire et un point de panne. La bonne approche consiste à **séparer la politique du chemin des données**. Options, par ordre croissant de couplage : ACL stateless sur le switch (filtrage L3/L4, comptage, aucune session), miroir/SPAN ou tap vers une sonde IDS hors ligne, broker de paquets qui reçoit tout le trafic et le réémet avec filtrage, firewall en mode bypass avec fail-open physique, ou proxy applicatif pour les flux qui exigent une inspection de contenu. Chaque option doit être évaluée sur le temps ajouté, le comportement en panne, la visibilité et la conformité.

| Option | Latence ajoutée | Sécurité | Comportement en panne | Piège |
|---|---|---|---|---|
| ACL switch stateless | Négligeable | Filtrante L3/L4, pas d'inspection | Le switch reste forwardant selon la règle | Pas de journal applicatif riche |
| Tap/SPAN + IDS | Nulle sur le flux | Détection, pas de blocage | La sonde peut tomber sans impact | Miroir peut saturer le switch |
| Broker de paquets | Faible à moyenne | Filtrage centralisé, journalisation | Dépend du mode bypass | Latence de queue si buffer |
| Firewall bypass fail-open | Faible en nominal | Stateful, inspection | Fail-open = perte de contrôle | Risque de dérive de politique |
| Proxy applicatif | Élevée | Contenu, authentification, audit | Point de panne unique | Handshake, mémoire, sessions |

La politique de management (SSH, collecte, déploiement) doit être sur un réseau hors bande ou un VLAN dédié, avec authentification forte, journalisation et accès limité. Le plan de données doit avoir une politique **par défaut refus** sur les flux non nécessaires, mais cette politique doit être appliquée au plus près du matériel et testée pour ne pas bloquer la récupération. Pour un flux FIX, l'authentification et l'intégrité sont souvent assurées par TLS/mTLS ou par un réseau physiquement dédié ; dans les deux cas, le handshake doit être mesuré et les sessions réutilisées.

### Temps, capacité et supervision intégrés

Le temps est un composant d'architecture : deux sources PTP, un grandmaster redondant, une ou plusieurs interfaces PTP, un plan de holdover et une surveillance de l'offset et de la dérive. Séparez les domaines PTP si plusieurs populations ont des besoins différents, et ne mélangez pas des équipements non synchronisés dans une même mesure sans conversion documentée. Le budget de latence doit indiquer la part allouée à chaque étage et la marge restante ; la supervision doit mesurer les mêmes points que ceux du budget, sinon la comparaison est impossible.

La **capacité** se dimensionne avec une marge sur le débit soutenable et sur la charge par cœur : gardez au moins un cœur de réserve pour les IRQ, la supervision et les pics, et vérifiez que la perte d'un serveur ou d'un lien laisse une capacité suffisante pour le mode dégradé. Un système à 90 % d'utilisation nominale n'a pas de marge pour absorber la panne d'un pair. Définissez le mode dégradé : quels flux sont abandonnés, quels ordres sont bloqués, quelles fonctions sont désactivées, et comment le retour à la normale est décidé.

## 7.1 Modèle de conception

Un modèle simple par flux :

1. **Entrée** : NIC dédiée, queue RSS, IRQ sur un cœur dédié, ring dimensionné, timestamp matériel.
2. **Traitement** : cœur isolé, mémoire NUMA locale, zéro copie si possible, parsing borné, pas d'allocation dans le chemin chaud.
3. **Sortie** : socket/queue dédiée, `TCP_NODELAY`, pacing, buffer dimensionné, horodatage, acquittement.
4. **Contrôle** : risk gateway, limites, kill switch, journal d'audit, métriques.
5. **Secours** : deuxième NIC/switch, chemin de secours, basculement testé, rollback documenté.

Les **points de rupture** typiques : un seul switch, une seule NIC, un seul cœur pour toutes les IRQ, un firewall stateful sur le chemin critique, un DNS ou un annuaire sur le chemin, un collecteur de logs synchrone, un disque partagé lent, ou une dépendance de configuration non versionnée.

### Méthode de revue de conception

Une revue de conception efficace vérifie des **propriétés**, pas des goûts. Avant la réunion, l'auteur fournit : le schéma de topologie avec plans de management et de données, la liste des flux avec source/destination/port/protocole/débit/budget, le tableau des composants et de leur redondance, les ADR des choix majeurs, le budget de latence par étage, les modes de défaillance et les procédures de basculement/rollback. Pendant la revue, on parcourt chaque flux de bout en bout et on pose cinq questions : où peut-il être perdu, où peut-il être retardé, où peut-il être altéré, comment le sait-on, et comment revient-on à un état sain ?

La revue doit produire des **constats classés** avec un propriétaire, une échéance et un critère de vérification. Un constat « il faudrait plus de supervision » n'est pas actionnable ; « ajouter un compteur de drops par queue et une alerte à 0 sur les flux de marché, vérifié par injection de perte » l'est. Les critères de sortie typiques : aucun composant unique sur le chemin critique sans mode dégradé documenté, aucun contrôle de sécurité bloquant non compensé, budget de latence inférieur au seuil avec marge, basculement et rollback testés en préproduction, et runbook validé par une personne différente de l'auteur.

### ADR et traçabilité des décisions

Un **ADR** (*Architecture Decision Record*) capture le contexte, la décision, les options écartées, les conséquences et le statut. Elle évite les débats récurrents et permet de savoir pourquoi une contrainte apparemment arbitraire existe. Modèle minimal : titre, date, statut (`proposé`, `accepté`, `remplacé`), contexte et forces en présence, décision, alternatives et raisons du rejet, conséquences positives et négatives, risques et plan de vérification. Les ADR se versionnent avec le code et se lient aux tickets et aux runbooks.

Exemples de décisions qui méritent une ADR : colocation bare metal contre cloud ; kernel contre AF_XDP contre DPDK ; multicast contre unicast ; PTP sur NIC dédiée contre horloge système ; firewall stateful hors chemin avec ACL switch ; deux NIC actif/passif contre bonding ; politique de capture et de rétention. Un ADR n'est pas un document figé : si la décision change, marquez l'ancienne comme `remplacée` et liez la nouvelle. Relisez les ADR lors de chaque revue de conception et lors des post-mortems.

### Matrices de décision

Les matrices ci-dessous ne remplacent pas l'analyse, mais elles rendent les arbitrages explicites et évitent de redécouvrir les mêmes compromis à chaque projet.

| Contrainte dominante | Option à privilégier | Option à éviter | Raison |
|---|---|---|---|
| Latence minimale sur un site | Colocation bare metal, kernel bypass maîtrisé | Cloud public avec overlay | Propagation et jitter |
| Élasticité et coût variable | Cloud pour recherche/backtest | Cloud pour ordres critiques | Jitter et contrôle |
| Nombreux abonnés market data | Multicast SSM avec récupération | Unicast dupliqué | Charge réseau et fanout |
| Contrôle de sécurité fort | ACL switch, tap, broker, mTLS | Firewall stateful sur le chemin | Latence et point de panne |
| Facilité d'exploitation | Kernel standard, outils connus | Bypass sans observabilité | Compétences et diagnostic |
| Budget serré | Une NIC, un switch, surveillance | Redondance partout sans priorisation | Coût et complexité |

| Besoin de redondance | Mode | Vérifications clés |
|---|---|---|
| Continuité simple sans session | Actif/passif, DNS/route | Détection, bascule, retour |
| Sessions TCP/FIX longues | Deux serveurs, deux NIC, deux switches | État des sessions, timeouts, reprise |
| Débit soutenu et symétrie | Actif/actif avec hash maîtrisé | Flux uniques, déséquencement, capacité résiduelle |
| Présence multi-site | Anycast ou GSLB | Convergence, persistance, drainage |
| Horloge critique | Deux grandmasters, holdover | Offset, dérive, bascule |

### Budget de latence par étage

Un budget de latence se construit de haut en bas puis se vérifie de bas en haut. Exemple pour un flux d'ordre de bout en bout avec une enveloppe de 400 µs : propagation et switches 30 µs, NIC et PCIe 20 µs, pile kernel et socket 40 µs, parsing et décision 120 µs, risk check 50 µs, sérialisation et émission 60 µs, marge 80 µs. Chaque étage reçoit une cible et un seuil d'alerte, et chaque point de mesure doit être défini sans ambiguïté. Si la mesure de bout en bout dépasse la somme, cherchez un étage non instrumenté (proxy, switch, attente de verrou, ordonnanceur) ou une différence d'horloge.

Un budget n'est pas une prévision : c'est un **contrat de mesure**. Il faut préciser la charge, la taille des messages, la définition du p99, la fenêtre, le nombre d'échantillons et la précision des horloges. Sans cela, deux équipes peuvent mesurer le même flux et obtenir des chiffres incompatibles sans qu'aucune ne soit fautive. Lors d'un changement (nouveau pilote, nouvelle version, nouveau switch), comparez chaque étage au budget et pas seulement le total.

## 7.2 Atelier : Auditer une conception

**Objectif** : évaluer une description de plateforme et produire des constats priorisés.

```python
from __future__ import annotations


design = {
    "nic_numa": 0,
    "app_numa": 1,
    "critical_cores": [2, 3],
    "irq_on_critical_cores": True,
    "redundant_nics": 1,
    "redundant_switches": 1,
    "ptp_sources": 1,
    "capture_permanent": True,
    "stateful_firewall_on_path": True,
    "buffer_bytes": 8_000_000,
    "rtt_us": 80,
    "bandwidth_gbps": 10,
}
findings: list[str] = []
if design["nic_numa"] != design["app_numa"]:
    findings.append("NUMA: NIC et application sur des noeuds differents")
if design["irq_on_critical_cores"]:
    findings.append("IRQ: interruption sur un coeur applicatif critique")
if design["redundant_nics"] < 2 or design["redundant_switches"] < 2:
    findings.append("Redondance: NIC ou switch unique")
if design["ptp_sources"] < 2:
    findings.append("Temps: source PTP unique")
if design["capture_permanent"]:
    findings.append("Observabilite: capture permanente couteuse")
if design["stateful_firewall_on_path"]:
    findings.append("Securite: firewall stateful sur le chemin critique")
bdp = int(design["bandwidth_gbps"] * 1e9 / 8 * design["rtt_us"] / 1e6)
if design["buffer_bytes"] > bdp * 4:
    findings.append("Buffer: surdimensionne par rapport au BDP")
print(f"constats={len(findings)} bdp_bytes={bdp}")
for finding in findings:
    print(f"- {finding}")
```

**Travail demandé** :

1. Pourquoi l'application et la NIC doivent-elles être sur la même NUMA ? Que mesure-t-on si ce n'est pas le cas ?
2. Proposez une topologie redondée pour une passerelle d'ordres : NIC, switches, PTP, alimentation, sessions.
3. Un firewall stateful est exigé par la sécurité. Quelles options permettent de le sortir du chemin critique tout en gardant le contrôle ?
4. Comment tester un basculement sans perturber la production ? Décrivez le plan et les métriques.
5. Quelles métriques placeriez-vous sur un dashboard de chemin critique, et à quelle fréquence ?

**Résultat attendu** : `constats=7 bdp_bytes=100000`, puis les sept constats : NUMA, IRQ, redondance, PTP, capture, firewall et buffer. Tous ne sont pas également graves ; priorisez selon le budget de latence et le risque.

### Priorisation et plan de remédiation

Classez chaque constat selon deux axes : **impact** (probabilité × gravité sur le flux, la sécurité ou la conformité) et **effort** (changement matériel, logiciel, processus, risque de régression). Les constats à fort impact et faible effort se traitent immédiatement (affinité IRQ, réduction de capture, buffer dimensionné, documentation). Les constats à fort impact et fort effort (redondance NIC/switch, second grandmaster) nécessitent un plan daté et un mode dégradé documenté en attendant. Les constats à faible impact attendent ou sont acceptés explicitement comme risque résiduel avec un propriétaire.

Chaque action doit avoir un test de vérification : « IRQ réparties » se vérifie par `/proc/interrupts` et un test de charge ; « capture maîtrisée » se vérifie par le débit d'écriture et le p99 avec/sans capture ; « redondance testée » se vérifie par une coupure contrôlée et la mesure du temps de bascule et de la perte de session. Un plan sans test de vérification est une intention, pas une remédiation.

### Plan de basculement type

Un basculement contrôlé suit une séquence reproductible : (1) vérifier que le standby est sain (compteurs, horloge, configuration, capacité) ; (2) annoncer et geler les changements ; (3) détecter ou déclencher la bascule selon un seuil documenté ; (4) basculer le trafic et observer les métriques de perte, de latence et de session ; (5) vérifier que les ordres ne sont ni perdus ni dupliqués et que les acquittements arrivent ; (6) décider de poursuivre ou de revenir arrière dans une fenêtre définie ; (7) mettre à jour le runbook et consigner l'événement. Le temps de décision doit être borné : au-delà d'un seuil, on revient à l'état connu plutôt que d'improviser.

Les pièges de convergence à vérifier avant de considérer la redondance comme acquise : le hash de bonding envoie un flux sur un seul lien ; ARP ou ND non mis à jour laisse le trafic partir sur l'ancien chemin ; une session FIX survit au niveau TCP mais reste bloquée faute de réponse applicative ; une route de secours existe mais pointe vers un composant saturé ; le standby n'a pas la même version de configuration ou le même état de session ; le grandmaster PTP de secours n'est pas verrouillé à la bonne phase. Testez aussi le retour à la normale, car une bascule réussie suivie d'un retour raté reste un incident.

### Injections de défaillance et métriques de validation

Avant la production, simulez au moins : coupure d'un lien, coupure d'un switch, arrêt d'une NIC, redémarrage d'un pilote, perte du grandmaster PTP, saturation d'une file, perte de 0,1 % des paquets multicast, et arrêt du collecteur de journaux. Pour chaque scénario, notez le temps de détection, le temps de bascule, la perte de messages, la latence p99 après bascule, l'état des sessions et le temps de retour à la normale. Les injections doivent se faire sur une réplique de production ou en fenêtre de maintenance, avec un plan de rollback et un critère d'arrêt. Une architecture qui ne tolère pas l'arrêt du collecteur de métriques est fragile même si elle est rapide.

### Lecture pas à pas de l'atelier 7 et des arbitrages

| Étape / contrôle | Ce qu'il vérifie | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Lecture de la topologie | Chemin de bout en bout, nombre de sauts, zones et plan de management | Schéma unique et à jour | Une topologie dessinée à la main oublie les chemins de secours réels |
| Audit NUMA / IRQ | NIC, queues et cœurs chauds sur le même nœud, IRQ réparties | Pas de constat NUMA/IRQ critique | Un contrôle vert ne prouve pas la tenue sous charge |
| Redondance | Liens, switches, NIC, alimentations et PTP dans des domaines distincts | Constats sur les domaines partagés | Deux composants redondants sur le même switch = un seul domaine |
| Horloge | GM, switches PTP, holdover et supervision de dérive | Chemin de temps redondant | Une redondance PTP qui partage le même GM n'en est pas une |
| Capture / observabilité | Points de mesure, coût et accès aux captures | Capture déclenchable sans saturer le critique | Capturer tout en permanence sur le chemin critique |
| Firewall / overlay | Sauts ajoutés, VXLAN, MTU, règles traversant le chemin | Chaque saut justifié par un besoin de sécurité/contrôle | Ajouter un proxy ou un overlay « par principe » sans mesurer |
| Buffer / BDP | Adéquation buffers, RTT et débit | BDP cohérent avec le lien | Surdimensionner le buffer masque la perte et ajoute de la file |
| Priorisation | Classement par budget de latence et risque | `constats=7`, `bdp_bytes=100000`, puis actions ordonnées | Traiter tous les constats au même niveau sans chiffrer l'impact |

L'atelier 7 ne consiste pas à cocher une checklist : chaque constat doit être relié à un scénario de panne (perte de NIC, de switch, de PTP, de capture, d'un flux multicast) et à un temps de détection/rétablissement. Pour VXLAN et BGP, demandez toujours : où se trouve l'encapsulation, quel est le MTU effectif, et combien de temps prend la convergence en cas de panne ? Si la réponse n'est pas dans le dossier, le constat est ouvert.

### Dépannage

- **Basculement qui perd les sessions** : vérifiez le mode de bonding, le hash, les timeouts TCP et l'état des sessions FIX.
- **Multicast qui ne converge pas** : vérifiez IGMP/PIM, le TTL, les ACL et le rendu de l'arbre.
- **Latence qui varie selon le jour** : charge du switch, PTP, voisinage, ou captures permanentes.

## 7.3 Quiz

1. Pourquoi le chemin le plus court n'est-il pas toujours le meilleur ?
2. Quels sont les risques du multicast pour le market data ?
3. Pourquoi un basculement non testé est-il une fausse redondance ?
4. Quels composants doivent être hors du chemin critique ?
5. Comment concilier sécurité et latence pour un firewall ?
6. Quels sont les domaines de panne à considérer au-delà des NIC et des switches ?
7. Quelle différence entre temps de détection, de convergence et de rétablissement applicatif ?
8. Quelles décisions méritent une ADR et comment la reliez-vous au runbook ?
9. Pourquoi anycast peut-il dégrader une session TCP longue ?
10. Comment vérifier qu'un plan de secours cloud ne partage pas les dépendances du chemin primaire ?

> **À retenir**
> Une architecture faible latence est un **chemin court, déterministe et observable**, avec une redondance testée et des contrôles de sécurité placés intelligemment. Chaque saut doit être justifié par un besoin et mesuré.

# Module 8 : Sécurité, isolation et durcissement

> **Objectifs**
>
> - Construire un modèle de menace pour un chemin de trading à faible latence.
> - Isoler les composants sans ajouter de sauts inutiles : namespaces, capabilities, seccomp, IOMMU, réseaux dédiés.
> - Protéger les sessions, les secrets, les journaux et la chaîne de build.
> - Réaliser l'atelier : auditer une configuration et produire un plan de remédiation.

**Durée** : 4 h · **Prérequis** : modules 1 à 7, bases sécurité Linux · **Atelier associé** : durcissement.

## 8.0 Comprendre les concepts

### Vue d'ensemble

La sécurité d'un système de trading se pense comme un **château fort** : des zones (le réseau public, la DMZ, la zone d'exécution, le management), des portes contrôlées, et surtout une règle : **personne ne doit pouvoir faire plus que ce que son rôle exige**. Le kernel bypass renforce ce besoin, parce qu'une application qui pilote une carte réseau en espace utilisateur contourne précisément les garde-fous du noyau.

```text
  extérieur / bourse
        │  mTLS, filtres, rate limit
        ▼
  DMZ (passerelles, market data)
        │  firewall / VLAN
        ▼
  zone d'exécution : NIC/VF + IOMMU, processus non-root
                     + seccomp/LSM, kill switch, secrets dans un coffre
        ▲
        │  accès restreint et journalisé
  zone de management (bastion, coffre, journaux)
```

![Zones, frontières et contrôles : extérieur, DMZ, zone d'exécution et plan de management séparé](assets/11-securite.svg)

Quatre questions structurent le module :

1. **Quels actifs protège-t-on ?** (ordres, clés, positions, journaux, disponibilité)
2. **Qui peut les approcher, par où ?** (réseau, fichiers, mémoire, périphériques, humains)
3. **Quel contrôle s'applique à cette frontière ?** (authentification, autorisation, audit)
4. **Que se passe-t-il si le contrôle tombe ?** (*fail-closed* pour les ordres, mode dégradé documenté pour le reste)

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 7, bases Linux (utilisateurs, droits, processus, réseau), et savoir ce qu'est un certificat TLS ; les mécanismes de durcissement sont expliqués ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Modèle de menace | Inventaire des actifs, attaquants, accès et scénarios redoutés | Sans lui, on durcit au hasard et on oublie l'insider ou la baie |
| Actif / surface d'attaque | Ce qu'on protège / tous les points d'entrée exploitables | Un port de management oublié annule le durcissement du chemin critique |
| Frontière de confiance | Séparation entre zones de niveaux de sécurité différents | Détermine où authentifier, journaliser et filtrer |
| Moindre privilège | Chaque processus n'a que les droits strictement nécessaires | Un service compromis ne doit pas devenir root sur tout l'hôte |
| Capabilities | Droits Linux granulaires (au lieu d'être root) | Permet d'ouvrir un port ou une NIC sans donner tous les pouvoirs |
| seccomp | Filtre des appels système autorisés | Réduit la surface d'exploitation du kernel par l'application |
| AppArmor / SELinux | Contrôle d'accès obligatoire par profil | Limite ce qu'un processus peut lire/écrire même s'il est compromis |
| Namespaces / cgroups | Isolation des vues système (réseau, PID) / limites CPU et mémoire | Sépare les environnements et empêche un processus d'écraser le chemin critique |
| IOMMU / VFIO | Traduction DMA et accès utilisateur contrôlé au périphérique | Indispensable quand une application pilote la NIC en espace utilisateur |
| mTLS | TLS où client et serveur présentent chacun un certificat | Authentifie les sessions de trading et empêche l'usurpation d'un pair |
| Coffre / rotation | Stockage chiffré des secrets / changement périodique des clés | Un secret en variable d'environnement ou dans une image est un incident |
| Kill switch | Arrêt contrôlé et indépendant des ordres | Limite la perte quand l'application ou le risque dysfonctionne |
| SBOM / provenance | Inventaire des composants et preuve de leur origine | Un pilote, une dépendance ou une image non tracée est une zone d'ombre |
| Fail-closed | En cas de doute, refuser l'opération plutôt que l'autoriser | Pour les ordres, le mode par défaut d'un contrôle de risque est le refus |

### Schéma : zones, actifs et contrôles

```text
Internet / exchange
   |  mTLS, filtres, rate limit
   v
zone DMZ (passerelles, market data)  --[firewall/VLAN]-->  zone exécution (coeur critique)
                                                             |- NIC/VF + IOMMU
                                                             |- app non-root + seccomp + LSM
                                                             |- risk gateway + kill switch
                                                             +- journaux signés/chiffrés
zone management (accès restreint, bastion, coffre de secrets)
   ^
   |  aucun accès direct depuis la zone exécution ; flux contrôlés et journalisés
```

> **En production / hedge fund** : La sécurité d'une salle de marché se prouve par le contrôle des accès physiques, la séparation des réseaux, des identités par session et des secrets tournants dans un coffre. Les journaux d'audit sont horodatés, intégrés en clair dans une source de temps commune et protégés contre la modification. Le kill switch et la procédure d'arrêt doivent fonctionner même si l'application principale ou le plan de management est indisponible.
>
> **Erreur de débutant** : Lancer l'application en root avec accès à la NIC « parce que DPDK l'exige », stocker les mots de passe FIX en variable d'environnement, ou désactiver le pare-feu et l'IOMMU pour gagner quelques microsecondes sans compensation. Un bypass qui contourne les contrôles est une régression de sécurité, pas une optimisation.
>
> **À savoir expliquer** : Comment construire un modèle de menace pour un flux tick-to-trade, pourquoi le moindre privilège et l'IOMMU restent nécessaires avec le bypass, comment mTLS et la rotation protègent les sessions, et pourquoi le kill switch doit être indépendant. Expliquez aussi quelles traces conserver pour enquêter après un incident sans exposer les secrets.

La sécurité d'un système de trading ne se résume pas à un firewall. Le modèle de menace inclut l'accès physique à la baie, le vol de credentials, l'altération du code, l'injection d'ordres, la fuite de market data, le déni de service, l'erreur de configuration et l'insider. Chaque actif a une valeur et chaque chemin a un coût. L'objectif est de réduire le risque **sans créer un chemin critique plus lent ou plus fragile**.

L'**isolation** repose sur plusieurs couches : machines ou VMs dédiées, namespaces réseau, utilisateurs non privilégiés, capabilities minimales, seccomp/AppArmor/SELinux, IOMMU pour le VFIO, réseaux et VLAN dédiés, ACL, mTLS. Le kernel bypass ne doit pas contourner ces contrôles : une application DPDK qui accède à la NIC en root et ignore le firewall est un risque majeur. Documentez les exceptions et compensez par une isolation réseau et un contrôle d'accès strict.

Les **sessions** FIX/TCP doivent être authentifiées, chiffrées si le réseau n'est pas physiquement dédié, et protégées contre le rejeu. Utilisez des identifiants par session, des secrets stockés dans un coffre (Vault, KMS, secret manager), une rotation, et des journaux d'audit. Ne mettez jamais de credentials dans un dépôt, une image ou une variable d'environnement lisible par tous. Les logs peuvent contenir des ordres et des données sensibles : chiffrez, contrôlez l'accès, fixez la rétention.

La **chaîne d'approvisionnement** est une cible : dépendances, images de conteneurs, firmwares, pilotes, binaires DPDK. Épinglez les versions, vérifiez les signatures, scannez les vulnérabilités, construisez de façon reproductible et testez les mises à jour hors production. Un bypass performant avec un pilote non patché est une dette de sécurité.

Le **déni de service** peut venir d'une rafale de market data, d'un flux malformé, d'une boucle de retransmission ou d'un composant saturé. Prévoyez des limites de débit, des tailles maximales de message, des timeouts, des files bornées et un **kill switch** applicatif. Le kill switch doit être testé et ne doit pas dépendre du composant défaillant.

### Modèle de menace et frontières de confiance

Un modèle de menace utile part des **actifs** et des **flux**, pas des outils. Les actifs sont les ordres et leur intégrité, les positions et limites de risque, les données de marché, les credentials de session et les clés, le code et la configuration, les journaux d'audit, la disponibilité du service et la réputation réglementaire. Les acteurs incluent l'attaquant externe (Internet, réseau de l'exchange, fournisseur), l'insider malveillant ou négligent, la chaîne d'approvisionnement (dépendance, firmware, image, prestataire), et les défaillances de configuration ou de processus. Le risque se lit comme probabilité × impact, avec une tolérance explicite pour chaque actif.

| Actif | Menace principale | Impact | Contrôle prioritaire |
|---|---|---|---|
| Ordres et positions | Injection, altération, rejeu | Perte financière, conformité | Authentification, intégrité, limites, kill switch |
| Market data | Écoute, altération, spam, perte | Décision erronée, arrêt | Réseau dédié ou mTLS, validation, gaps, débit |
| Credentials et clés | Vol, fuite dans logs/dépôt, usage abusif | Compromission de session | Coffre, rotation, portée minimale, pas d'env |
| Code et configuration | Altération de build, dépendance piégée | Exécution arbitraire | Build reproductible, signatures, revue, SBOM |
| Journal d'audit | Effacement, altération, fuite | Non-conformité, perte de preuve | Append-only, horodatage, accès restreint |
| Disponibilité | DDoS, saturation, boucle | Perte d'opportunité, incident | Bornes, backpressure, mode dégradé, redondance |

Les **frontières de confiance** doivent être dessinées sur le schéma : Internet ou réseau de l'exchange vers la bordure, bordure vers le réseau de données, réseau de données vers le serveur, serveur vers la NIC/VF, serveur vers le réseau de management, et pipeline de build vers la production. Chaque franchissement doit avoir un contrôle identifié : filtrage, authentification, chiffrement, journalisation, ou absence physique de route. La méthode STRIDE aide à couvrir les catégories (usurpation, altération, répudiation, divulgation, déni de service, élévation de privilèges) ; elle ne remplace pas une analyse des chemins réels et des modes de défaillance.

### Isolation en profondeur : du matériel à l'application

L'isolation commence au matériel et descend jusqu'au processus. Au niveau physique, une baie fermée, un accès contrôlé et journalisé, un réseau de management séparé et des équipements sans accès Internet non maîtrisé réduisent la surface. Au niveau CPU et mémoire, l'isolation des cœurs (`isolcpus`, `nohz_full`), la cohérence NUMA, les hugepages et `mlock` protègent la performance mais ne remplacent pas une isolation de sécurité ; l'IOMMU protège la mémoire des accès DMA d'un périphérique compromis ou mal configuré. Sans IOMMU, un pilote ou un périphérique en VFIO peut lire et écrire la mémoire de l'hôte : c'est un risque majeur, pas un simple réglage de performance.

| Niveau | Mécanismes | Ce que cela protège | Piège fréquent |
|---|---|---|---|
| Physique | Baie, accès, alimentation, console | Vol, coupure, altération | Accès console partagé sans traçabilité |
| CPU/mémoire | Isolation, NUMA, mlock, hugepages | Bruit, fuite de pages, performance | SMT non maîtrisé, pages non verrouillées |
| Périphérique | IOMMU, VFIO, IOMMU groups, ACS | DMA arbitraire, accès NIC | IOMMU désactivé pour gagner des µs |
| Noyau | Namespaces, cgroups v2, capabilities, seccomp, LSM | Élévation, accès ressources | Profil trop large ou non testé |
| Réseau | Netns, VRF, VLAN, ACL, eBPF cgroup | Mouvement latéral, fuite | Management sur le même VLAN |
| Application | Utilisateur dédié, allowlist, validation, limites | Injection, crash, abus | Secrets en variable d'environnement |

Pour un composant **kernel bypass**, l'isolation doit être repensée : DPDK accède souvent à des périphériques via VFIO, des hugepages et des opérations privilégiées ; AF_XDP charge des programmes eBPF et ouvre des sockets spécifiques. Un processus root qui contourne la pile kernel contourne aussi une partie des contrôles réseau traditionnels (netfilter, iptables, certaines ACL locales). Compensez par un filtrage au niveau du switch ou du VF, un network namespace dédié, des capabilities minimales, un profil seccomp autorisant uniquement les appels nécessaires, et une surveillance externe du trafic. Si le fournisseur ou le pilote impose root, isolez le composant sur une machine ou une VM dédiée et documentez l'exception comme risque résiduel.

Le **moindre privilège** se vérifie par les capacités effectives et les appels système, pas par le fichier de service. Un service `systemd` peut être durci avec `User=`, `Group=`, `NoNewPrivileges=yes`, `PrivateTmp=yes`, `ProtectSystem=strict`, `ProtectHome=yes`, `RestrictAddressFamilies=`, `SystemCallFilter=`, `MemoryDenyWriteExecute=`, `LockPersonality=`, `CapabilityBoundingSet=`. Testez le démarrage, le chargement des pilotes, les hugepages, le timestamping et la latence après durcissement : une politique qui casse le chemin chaud ne sera pas maintenue. Pour les conteneurs, évitez `--privileged`, `hostPID`, `hostNetwork` non nécessaires et les montages importants ; un conteneur de trading n'a pas besoin de voir toute l'API Docker ni les secrets des autres services.

### Segmentation réseau et plan de management

Le plan de données (market data, ordres, PTP) et le plan de management (SSH, métriques, journaux, déploiement) doivent être séparés physiquement ou par VLAN/VRF avec filtrage. Le plan de management ne doit pas être joignable depuis le plan de données, sauf pour des flux explicitement autorisés et journalisés. Le plan de données doit être en **deny par défaut** : seuls les couples source/destination/port nécessaires sont ouverts, et le trafic sortant est filtré lui aussi (un serveur compromis ne doit pas pouvoir exfiltrer vers Internet). Pour les flux critiques, préférez des ACL stateless sur switch ou des filtres matériels aux règles dynamiques d'un hôte qui pourraient être modifiées par une compromission locale.

| Zone | Contenu | Accès autorisé | Contrôle |
|---|---|---|---|
| Management | SSH, Ansible, collecte, sauvegardes | Bastion, comptes nominatifs | MFA, journalisation, VLAN dédié |
| Data ingest | Market data multicast/unicast | Flux exchange uniquement | ACL, IGMP/SSM, débit, capture déclenchée |
| Order egress | Sessions FIX/TCP vers exchange | Destinations et ports précis | mTLS ou lien dédié, limites, kill switch |
| Time | PTP grandmaster et switches | Équipements PTP | Domaine PTP, ACL, surveillance offset |
| Build/artefacts | Registry, dépôt, CI | Production en pull-only | Signature, scan, RBAC |
| Out-of-band | Console, alimentation | Astreinte | Accès physique + journal |

La segmentation ne doit pas créer de dépendance critique : un annuaire ou un contrôleur d'accès sur le chemin de données est un point de panne et une cible. Préférez des ACL statiques, des certificats à durée longue mais renouvelables hors ligne, et des caches locaux bornés. Vérifiez enfin la **fuite de métadonnées** : journaux de connexion, DNS, NTP, mises à jour automatiques ou télémétrie peuvent révéler l'activité ou créer du trafic non désiré. Désactivez ou cloisonnez ce qui n'est pas nécessaire.

### Secrets, sessions et journalisation

Les secrets (clés privées, mots de passe de session, jetons d'API) doivent être stockés dans un coffre ou un KMS, distribués avec une portée minimale et une durée de vie courte, et jamais dans un dépôt, une image de conteneur, une variable d'environnement lisible par tous, un fichier de configuration en clair ou un argument de ligne de commande (visible dans `ps`). Le processus doit lire le secret au démarrage ou à la rotation, le garder en mémoire verrouillée (`mlock`), éviter les core dumps, et l'effacer après usage. La rotation doit être testée : un secret expiré doit produire une alerte claire et une procédure de renouvellement, pas une panne silencieuse.

| Étape du secret | Bonne pratique | Piège |
|---|---|---|
| Création | Généré par un CSPRNG, portée par service | Réutilisation entre environnements |
| Stockage | Coffre/KMS, chiffrement au repos | Fichier `.env`, dépôt Git, image |
| Distribution | Identité de charge de travail, mTLS, jeton court | Copie manuelle, partage par chat |
| Utilisation | Mémoire verrouillée, pas de log | Argument CLI, trace d'exception |
| Rotation | Automatique, double période, testée | Rotation jamais répétée |
| Révocation | Liste de révocation, alerte, audit | Ancien secret encore valide |

Les sessions FIX/TCP doivent être authentifiées, protégées contre le rejeu et, si le réseau n'est pas physiquement dédié, chiffrées. mTLS apporte l'authentification mutuelle et l'intégrité, mais ajoute un handshake, de la CPU et une gestion de certificats ; mesurez son coût et réutilisez les sessions. Les journaux d'audit doivent être **asynchrones** sur le chemin critique : l'application écrit dans un buffer borné ou un ring buffer local, un collecteur fiable exporte vers un stockage append-only ou WORM. Si le buffer est plein, choisissez explicitement entre bloquer (sécurité forte, latence impactée) et abandonner l'événement (latence préservée, preuve incomplète) ; cette décision doit être documentée par type d'événement. Un journal d'audit doit inclure l'horodatage synchronisé, l'identité, l'action, la cible, le résultat et un identifiant de corrélation, et être protégé en lecture comme en écriture.

### Chaîne d'approvisionnement, DDoS et réponse à incident

La **chaîne d'approvisionnement** inclut les dépendances logicielles, les images de conteneurs, les pilotes, les firmwares NIC/BIOS, les switches et les outils de build. Épinglez les versions et les empreintes, générez un SBOM, scannez les vulnérabilités, signez les artefacts et vérifiez les signatures avant déploiement, construisez de façon reproductible et isolez le CI (pas de secret de production accessible à une PR non revue). Un pilote ou un firmware à jour mais non testé sur la plateforme de référence est un risque de régression ; un firmware ancien est un risque de sécurité. Le bon processus combine veille, tests en préproduction, fenêtre de déploiement et rollback.

Le **DDoS** peut viser le débit (volumétrique), les ressources (connexions, CPU, mémoire), ou l'application (messages malformés, ordres en boucle, market data corrompue). Les défenses sont graduées : filtrage amont et capacité, limites de débit et de rafale par source et par session, validation stricte des longueurs et des champs, files bornées avec backpressure, timeouts, quotas par client, et dégradation contrôlée (conflation, réduction de fonctionnalités). Un flux de market data saturé ne doit pas affamer le flux d'ordres : séparez les queues, les cœurs et les budgets. Le **kill switch** doit être actionnable par une personne autorisée ou automatiquement sur seuil, indépendant du composant en cause, testé régulièrement, et son déclenchement doit être journalisé et réversible selon une procédure claire.

La **réponse à incident** suit un cycle : détecter (alerte, métrique, utilisateur), qualifier (sévérité, périmètre, impact), contenir (kill switch, isolation réseau, révocation de secret), préserver les preuves (logs, mémoire, images, compteurs), éradiquer (correction, mise à jour, rotation), rétablir (retour contrôlé, vérification), et tirer les leçons (post-mortem sans blâme, actions datées). Les exercices de tabletop et les simulations de compromission ou de perte de secret valent plus qu'un document de politique non testé. Une réponse à incident qui dépend d'un accès Internet ou d'un outil indisponible pendant l'incident doit être doublée d'une procédure hors bande.

## 8.1 Principes de durcissement

| Contrôle | Objectif | Piège latence |
|---|---|---|
| Utilisateur non root | Réduire l'impact d'une compromission | Capacités à accorder finement |
| `CAP_NET_RAW`/`CAP_BPF` | Limiter les privilèges | Ne pas donner `CAP_SYS_ADMIN` par confort |
| seccomp/AppArmor | Réduire la surface système | Profil trop large ou non testé |
| IOMMU/VFIO | Isoler la DMA | Coût et complexité de configuration |
| mTLS | Authentifier et chiffrer | Handshake et CPU ; sessions persistantes |
| Réseau dédié/VLAN | Segmentation | Ne remplace pas l'authentification |
| Coffre de secrets | Protéger les credentials | Dépendance disponible hors chemin critique |
| Journal d'audit | Traçabilité | Écriture synchrone sur le chemin chaud |
| Limites de ressources | Éviter l'épuisement | Files trop petites = pertes |

Le **moindre privilège** s'applique aussi aux outils d'observation : une capture réseau peut lire des données sensibles ; un accès `perf` peut exposer la mémoire. Accordez ces droits à des comptes dédiés, avec justification et expiration.

### Matrice de contrôle et preuves

Un contrôle de sécurité sans test ni preuve est une déclaration d'intention. Pour chaque contrôle, définissez le mécanisme, la menace couverte, le coût en latence, la méthode de test et la preuve conservée. Cette matrice sert de base à la revue de sécurité et au dossier d'acceptation.

| Contrôle | Menace couverte | Coût nominal | Test / preuve |
|---|---|---|---|
| Utilisateur dédié + capabilities | Élévation, compromission | Faible | `getpcaps`, `systemd-analyze security` |
| seccomp/AppArmor | Exécution de code et syscalls non requis | Faible sauf erreur de profil | Démarrage + charge + audit des refus |
| IOMMU/VFIO | DMA malveillant, accès périphérique | Faible à moyen | `dmesg`, groupes IOMMU, test de bind |
| mTLS | Écoute, usurpation, rejeu | Handshake + CPU | Handshake mesuré, rotation, révocation |
| Réseau dédié/VLAN/VRF | Mouvement latéral | Négligeable | Test de connectivité croisée refusée |
| Coffre de secrets | Vol de credentials | Distribution au démarrage | Rotation testée, absence en env/log |
| Audit asynchrone | Non-répudiation, investigation | Buffer + disque | Test de saturation, intégrité, rétention |
| Limites et files bornées | Épuisement, DDoS | Risque de perte si trop petit | Injection de rafale, métriques de drop |
| Kill switch | Ordres incontrôlés | Nul hors incident | Test hors production, délai, journal |
| Build reproductible | Altération de chaîne | Temps CI | Comparaison d'empreintes, signature |

### Pièges transverses du durcissement

Le premier piège est de **durcir sans mesurer** : un profil seccomp qui bloque un syscall utilisé par le pilote peut provoquer un repli silencieux, une latence dégradée ou un crash au bout de plusieurs heures. Testez toujours avec la charge réelle et une durée suffisante, et surveillez les refus (`journalctl -k`, audit). Le deuxième est de **donner root pour éviter les capabilities** : c'est plus simple à court terme et beaucoup plus dangereux ; identifiez précisément les capacités et les fichiers nécessaires, et isolez le composant si le besoin est irréductible. Le troisième est de **désactiver IOMMU** pour gratter quelques microsecondes sans analyse : mesurez le gain, évaluez le risque DMA, et envisagez une machine dédiée ou un pilote sans VFIO si l'IOMMU est impossible.

Le quatrième est de **confondre isolation et performance** : épingler l'application et les IRQ sur le même cœur peut améliorer un test court et créer une famine en charge réelle ; l'isolation CPU doit laisser des cœurs pour les IRQ, les timers et la supervision. Le cinquième est de **journaliser trop** : un log par message sur le chemin critique ajoute des copies, des verrous et du disque ; préférez des compteurs agrégés et un échantillonnage. Le sixième est de **faire confiance à la configuration** : vérifiez l'état effectif (`/proc`, `ss`, `ethtool`, `getpcaps`, `sysctl`) et non le fichier de déploiement. Enfin, un contrôle de sécurité doit avoir un **propriétaire** et une revue périodique : sans cela, une exception temporaire devient permanente.

## 8.2 Atelier : Auditer une configuration

**Objectif** : détecter les écarts majeurs et proposer une remédiation priorisée.

```python
from __future__ import annotations


config = {
    "runs_as_root": True,
    "iommu_enabled": False,
    "seccomp_enabled": False,
    "network_dedicated": True,
    "mtls_enabled": False,
    "secrets_in_env": True,
    "audit_log_enabled": True,
    "audit_log_sync": True,
    "dependency_pinned": False,
    "kill_switch_tested": False,
}
findings: list[tuple[str, str]] = []
if config["runs_as_root"]:
    findings.append(("haute", "application en root"))
if not config["iommu_enabled"]:
    findings.append(("haute", "IOMMU desactive avec acces direct au peripherique"))
if not config["seccomp_enabled"]:
    findings.append(("moyenne", "seccomp absent"))
if not config["mtls_enabled"] and not config["network_dedicated"]:
    findings.append(("haute", "session non chiffree sur reseau non dedie"))
if config["secrets_in_env"]:
    findings.append(("haute", "secrets dans l'environnement"))
if config["audit_log_sync"]:
    findings.append(("moyenne", "journal d'audit synchrone sur le chemin critique"))
if not config["dependency_pinned"]:
    findings.append(("moyenne", "dependances non epinglees"))
if not config["kill_switch_tested"]:
    findings.append(("haute", "kill switch non teste"))
for severity, message in sorted(findings):
    print(f"[{severity}] {message}")
print(f"total={len(findings)}")
```

**Travail demandé** :

1. Pourquoi `runs_as_root` est-il un constat de sévérité haute même sur un réseau dédié ? Quelles capacités sont réellement nécessaires ?
2. Proposez une remédiation pour les secrets et pour le journal d'audit synchrone, sans ajouter de latence au chemin critique.
3. IOMMU est désactivé pour gagner quelques microsecondes. Quels risques et quelles alternatives ?
4. Comment tester un kill switch sans envoyer d'ordres réels ? Quelles métriques et quels garde-fous ?
5. Classez les constats par risque et effort. Quel plan en trois vagues proposez-vous ?

**Résultat attendu** : sept constats triés par sévérité, dont root, IOMMU, secrets et kill switch en haute. Le script est un point de départ : adaptez les contrôles à votre modèle de menace et à vos obligations réglementaires.

### Plan de remédiation en trois vagues

La remédiation se planifie par vagues pour ne pas tout casser en même temps. La **vague 1** traite les constats à impact élevé et effort faible ou moyen : sortir du root avec un compte dédié et des capabilities minimales, tester le kill switch hors production, déplacer les secrets vers un coffre, vérifier ou activer l'IOMMU après mesure. La **vague 2** traite les contrôles structurels : profil seccomp/AppArmor testé sous charge, dépendances épinglées et SBOM, journal d'audit asynchrone borné, rotation des secrets. La **vague 3** consolide : exercices d'incident, revue des exceptions, automatisation des preuves, tests de restauration et de révocation. Chaque vague se termine par une vérification mesurée et un rollback documenté.

Le scoring ci-dessous illustre une priorisation simple : probabilité (1 à 5) × impact (1 à 5), puis réduction attendue par vague. Les facteurs de réduction sont des hypothèses à valider par les tests, pas des garanties.

```python
from __future__ import annotations

findings = [
    ("application en root", 5, 4, "v1"),
    ("IOMMU desactive", 4, 5, "v1"),
    ("kill switch non teste", 5, 3, "v1"),
    ("secrets dans l'environnement", 4, 4, "v1"),
    ("seccomp absent", 3, 3, "v2"),
    ("dependances non epinglees", 3, 4, "v2"),
    ("journal d'audit synchrone", 2, 3, "v2"),
]
reduce_factor = {"v1": 0.20, "v2": 0.50}
initial = sum(likelihood * impact for _, likelihood, impact, _ in findings)
residual = sum(
    likelihood * impact * reduce_factor.get(wave, 1.0)
    for _, likelihood, impact, wave in findings
)
for wave in ["v1", "v2"]:
    items = [
        f"{name}={likelihood * impact}"
        for name, likelihood, impact, w in findings
        if w == wave
    ]
    print(f"{wave}: {'; '.join(items)}")
print(f"risque_initial={initial} residuel_estime={residual:.1f}")
print(
    f"reduction_pct={(1 - residual / initial) * 100:.1f} "
    f"constats_haut={sum(1 for _, l, i, _ in findings if l * i >= 15)}"
)
```

Sortie attendue :

```text
v1: application en root=20; IOMMU desactive=20; kill switch non teste=15; secrets dans l'environnement=16
v2: seccomp absent=9; dependances non epinglees=12; journal d'audit synchrone=6
risque_initial=98 residuel_estime=27.7
reduction_pct=71.7 constats_haut=4
```

Le chiffre `residuel_estime=27.7` n'est pas une mesure de sécurité : il sert à comparer des scénarios et à justifier l'ordre des travaux. Un constat « haute » ne doit pas être accepté sans compensation documentée et date de réexamen. Le kill switch, en particulier, doit être testé avec des ordres simulés, des limites bloquantes et une observation du délai entre déclenchement, arrêt effectif et confirmation ; un kill switch qui dépend de la même application défaillante n'en est pas un.

### Vérification après durcissement

Après chaque vague, rejouez le TP de latence et le test de charge : vérifiez que le p99 n'a pas dérivé, que les drops sont restés nuls, que le timestamping fonctionne, que les sessions se rétablissent et que les journaux arrivent. Contrôlez aussi que les contrôles sont réellement actifs : `getpcaps` sur le processus, `systemd-analyze security`, lecture des politiques seccomp/AppArmor, `ls` des secrets absents de l'environnement (`/proc/<pid>/environ`), test de connexion interdite entre zones, vérification de l'IOMMU et des groupes VFIO. Conservez les preuves avec la version du binaire et de la configuration.

### Lecture pas à pas de l'atelier 8

| Étape / contrôle | Ce qu'il vérifie | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Identité et privilèges | Utilisateur du service, capabilities, accès root | Constat si root ou capabilities excessives | Un service « non-root » qui peut `sudo` ou ouvrir `/dev/mem` reste privilégié |
| Isolation kernel | Namespaces, seccomp, LSM, cgroups | Profils actifs et limites cohérentes | Vérifier la configuration déclarée sans vérifier le processus réellement lancé |
| IOMMU / VFIO | Groupes IOMMU, accès périphérique, DMA | IOMMU actif et liaison correcte | Désactiver IOMMU pour gagner quelques µs sans mesure ni compensation |
| Réseau et frontières | VLAN, ACL, ports de management, plan séparé | Aucun management exposé sur le réseau critique | Un firewall sur le management ne protège pas le bypass s'il contourne la pile kernel |
| Secrets | Emplacement, chiffrement, rotation, accès | Secrets dans un coffre, durée de vie bornée | Secrets dans l'image, le dépôt, l'environnement lisible ou les logs |
| Sessions et journaux | mTLS, identité par session, audit, rétention | Traçabilité et accès restreint | Journaliser la charge utile des ordres sans chiffrement |
| Kill switch | Indépendance, test réel, procédure | Arrêt contrôlé même si l'app principale est HS | Kill switch qui dépend du même processus ou des mêmes credentials |
| Script d'audit | Agrège et trie les constats | `sept constats`, dont root, IOMMU, secrets et kill switch en haute | Le script est un point de départ, pas une certification |

Après l'atelier, transformez chaque constat en action : responsable, échéance, test de vérification et impact sur le budget de latence. Un durcissement qui ajoute un saut doit être mesuré ; un contrôle qui ne peut pas être testé en panne ne peut pas être considéré comme acquis.

### Dépannage

- **Application qui ne démarre plus après durcissement** : vérifiez les capabilities, les chemins autorisés par seccomp/AppArmor et les accès réseau.
- **Latence dégradée par le chiffrement** : mesurez le handshake, réutilisez les sessions, vérifiez l'accélération matérielle.
- **Audit incomplet** : les logs asynchrones peuvent perdre des événements en cas de crash ; compensez par un journal local borné et une collecte fiable.

## 8.3 Quiz

1. Pourquoi un bypass kernel peut-il affaiblir la sécurité ?
2. Quels contrôles remplacent un firewall stateful sur le chemin critique ?
3. Comment protéger les secrets sans les mettre dans l'environnement ?
4. Pourquoi le kill switch doit-il être testé et indépendant ?
5. Quels risques crée une dépendance non épinglée ?
6. Quelles frontières de confiance devez-vous identifier sur un schéma de trading ?
7. Pourquoi un processus DPDK root contourne-t-il une partie des contrôles réseau et comment compensez-vous ?
8. Comment concilier audit asynchrone et preuve d'intégrité en cas de crash ?
9. Quels tests prouvent qu'un kill switch est réellement indépendant de l'application ?
10. Quels éléments d'un SBOM et d'un build reproductible réduisent le risque de chaîne d'approvisionnement ?

> **À retenir**
> La sécurité à faible latence est une **isolation par couches** avec un chemin de contrôle testé. Moindre privilège, sessions authentifiées, secrets protégés, journalisation asynchrone et kill switch sont des exigences, pas des options.

# Module 9 : Capacité, benchmarks et validation

> **Objectifs**
>
> - Concevoir un benchmark représentatif : charge ouverte, warmup, durée, percentiles, erreurs et ressources.
> - Éviter les pièges classiques : coordinated omission, système fermé, mesure locale, trafic irréaliste.
> - Déterminer une capacité sûre et un point de rupture, puis définir des seuils d'alerte.
> - Réaliser le TP 6 : modéliser la latence de queue selon la charge et choisir une capacité cible.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 8 · **TP associé** : TP 6.

## 9.0 Comprendre les concepts

### Vue d'ensemble

Un chiffre de capacité sans protocole est un slogan. Pour qu'un benchmark prouve quelque chose, il faut savoir **combien on envoie**, **comment on l'envoie**, **sur quelle topologie**, **pendant combien de temps** et **quel percentile on regarde**.

L'image du restaurant aide : la capacité d'une cuisine n'est pas « 500 clients » si les clients arrivent tous à 20 h. Il faut distinguer :

- la **charge moyenne** (clients par heure) ;
- le **pic** (clients simultanés) ;
- la **file** (temps d'attente avant d'être servi) ;
- la **marge** (capacité gardée libre pour un imprévu).

```text
  charge ouverte :  | | | | | | | | | |   arrivent à cadence fixe
                    même si le service ralentit → la file se voit

  charge fermée :   | -> réponse -> | -> réponse -> |   le client attend
                    quand le service ralentit, les envois ralentissent
                    → la latence mesurée reste artificiellement basse
```

![Charge ouverte et charge fermée : le gel du service crée un trou de mesure si le générateur attend la réponse](assets/07-charge-ouverte-fermee.svg)

Deux notions à retenir : la **capacité sûre** est la charge maximale qui respecte le budget avec une marge, pas le débit maximal observé ; et un **point de rupture** doit être connu avant la panne pour que la saturation se traduise par un rejet contrôlé et tracé, pas par un effondrement.

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 8, savoir calculer une moyenne, un percentile et un ratio ; les notions de file d'attente et de charge sont introduites ici.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Charge ouverte | Le générateur envoie à cadence imposée même si le système ralentit | Révèle la vraie latence de queue sous le débit cible |
| Charge fermée | Chaque client attend sa réponse avant d'envoyer la suivante | Sous-estime la latence quand le système sature, car le débit chute |
| Warmup | Période de montée en charge avant de mesurer | JIT, caches, connexions et tables se stabilisent ; sinon le début fausse les stats |
| Soak / durée | Maintien de la charge pendant minutes ou heures | Révèle fuites, dérives, saturation de rings ou de disque |
| Run-to-run | Écart entre plusieurs exécutions identiques | Un gain de 5 µs est du bruit si la variance entre runs est de 20 µs |
| Queue / rho (ρ) | Utilisation moyenne du serveur (`λ × service`) | À ρ proche de 1, l'attente explose de façon non linéaire |
| M/M/1 | Modèle file d'attente simple pour estimer l'ordre de grandeur | Donne une intuition de la marge, pas une preuve sur votre trafic |
| Coordinated omission | Oublier les requêtes qui auraient dû partir pendant une pause | Fausse le p99 en supprimant précisément les pires latences |
| Histogramme / HdrHistogram | Distribution compressée avec percentiles précis | Une moyenne cache la queue ; le p99/p999 décide du risque |
| Saturation | Le système n'arrive plus à absorber la charge | Le comportement doit être connu avant la panne : rejet contrôlé, pas effondrement |
| Point de rupture | Charge où la latence ou les erreurs deviennent inacceptables | Sert à fixer une limite d'exploitation et des alertes |
| Capacité sûre | Charge maximale respectant le budget avec une marge | C'est la valeur à publier et à réserver, pas le maximum mesuré |
| Marge | Écart entre charge normale, capacité sûre et point de rupture | Absorbe pics, pertes de redondance et dérives de trafic |
| CI / intervalle de confiance | Fourchette d'incertitude sur une mesure | Évite de conclure sur une différence non significative |

### Schéma : charge ouverte, charge fermée et coordinated omission

```text
charge ouverte :  émissions planifiées t=0, 1, 2, 3 ms  (même si t=1 ms répond à 5 ms)
                  latence = réponse - émission planifiée  <-- inclut l'attente

charge fermée :   t=0 -> requête -> réponse à 5 ms -> requête suivante à 5 ms
                  le débit baisse quand la latence monte : biais optimiste

coordinated omission : pause de 100 ms
   planifié : | | | | | | | | ... (requêtes non envoyées)
   mesuré   : |               |   <- on ne compte que la requête réellement partie
```

> **En production / hedge fund** : Un chiffre de capacité n'est publiable qu'avec son protocole : charge ouverte, mélange de messages, durée, warmup, version du code/kernel/firmware, topologie, ressources et intervalle de confiance. On réserve une marge pour absorber une panne de redondance ou un pic de volatilité, et on teste la saturation pour vérifier que les rejets sont propres et tracés.
>
> **Erreur de débutant** : Faire tourner un générateur en boucle fermée, mesurer 30 secondes sans warmup, ne regarder que la moyenne, ou comparer deux runs sans contrôle de variance. Le générateur peut lui-même être le goulot d'étranglement : mesurez son CPU et ses drops.
>
> **À savoir expliquer** : Pourquoi la charge ouverte est nécessaire pour mesurer la latence sous débit imposé, comment le coordinated omission déforme le p99, pourquoi le point de rupture n'est pas la capacité sûre, et comment une marge se justifie par le risque et les incidents. Sachez dire ce que ρ représente et pourquoi l'attente diverge quand ρ approche 1.

Un benchmark de latence répond à une question précise : « à quelle charge, avec quel trafic, sur quelle topologie, quel p99 et quel taux d'erreur ? ». Sans ces paramètres, un chiffre est un slogan. La **charge ouverte** envoie des requêtes à un rythme indépendant du temps de réponse ; la **charge fermée** attend la réponse avant d'envoyer la suivante. La charge fermée sous-estime la latence quand le système ralentit, car elle réduit naturellement le débit. Utilisez une charge ouverte pour mesurer la latence sous débit imposé.

Le **coordinated omission** est le biais qui consiste à ne pas mesurer les requêtes qui auraient dû être envoyées pendant une pause. Si le générateur attend, il rate les pires latences. Corrigez avec des timestamps d'émission planifiés et un histogramme qui inclut l'attente. Les benchmarks doivent aussi inclure le **warmup** (JIT, caches, connexions), une **durée suffisante** (minutes à heures), des **périodes de repos**, et une mesure des ressources (CPU, mémoire, réseau, drops).

La **capacité sûre** est la charge maximale qui respecte le budget de latence et le taux d'erreur avec une marge. Le **point de rupture** est la charge où la queue explose ou les erreurs deviennent inacceptables. Entre les deux, il y a une zone de risque. Définissez des seuils d'alerte sur le p99, le taux d'erreur, la profondeur de file et les drops, et testez le comportement en **saturation** : le système doit échouer proprement, pas s'effondrer silencieusement.

Un benchmark doit être **reproductible** : version du code, du kernel, du firmware, de la NIC, de la configuration, du générateur, de la topologie et de la charge. Conservez les résultats et comparez à configuration égale. Un gain de 5 µs peut être du bruit si la variance run-to-run est de 20 µs. Utilisez plusieurs runs, des intervalles de confiance et des histogrammes, pas seulement une moyenne.

### Charge ouverte, charge fermée et générateur

En **charge ouverte**, le générateur planifie les envois à des instants indépendants de la réponse : `t_i = t_0 + i / λ`. Si le service ralentit, les requêtes continuent d'arriver et la file grandit, ce qui révèle la vraie dégradation. En **charge fermée**, chaque client attend la réponse avant d'envoyer la suivante ; si le service ralentit, le débit baisse automatiquement, et la latence mesurée reste artificiellement contenue. La charge fermée est utile pour mesurer avec `N` clients simultanés (saturation, concurrence) mais elle ne doit pas servir à affirmer un SLO de latence à débit imposé. En charge ouverte, le débit est une variable de contrôle et la latence est la réponse ; en charge fermée, la concurrence est la variable de contrôle.

Un générateur doit être **indépendant du système mesuré** : processus ou machine séparés, CPU et réseau dimensionnés, horloge synchronisée, pas de collecte lourde sur le générateur. Vérifiez qu'il n'est pas lui-même le goulot : envoyez à vide vers une cible de référence, mesurez sa dérive d'émission et sa file interne. Pour un trafic réaliste, reproduisez la distribution des tailles de messages, les rafales (par exemple une rafale de marché à l'ouverture ou après une annonce), la proportion de messages de contrôle, les sessions multiples, et les erreurs ou reprises. Un générateur qui envoie des messages de taille fixe à débit constant ne représente pas un flux de marché et peut surestimer fortement la capacité.

| Type de charge | Variable contrôlée | Ce qu'elle révèle | Piège |
|---|---|---|---|
| Ouverte à débit constant | Débit d'émission | Latence et file sous débit imposé | Générateur en retard, coordinated omission |
| Ouverte en rafales | Profil temporel | Absorption des pics, drops | Rafale non reproductible |
| Fermée à N clients | Concurrence | Débit maximal, saturation | Latence flatteuse si le système ralentit |
| Fermée à durée fixe | Pensée/cycles | Débit et coût par requête | Ne teste pas un débit cible |
| Mixte | Plusieurs classes | Priorités, head-of-line | Complexité d'interprétation |

### Coordinated omission et mesure corrigée

Le **coordinated omission** apparaît quand le générateur attend la réponse ou décale son émission après une pause du système. Exemple : un générateur doit envoyer toutes les 1 ms ; le système se bloque 100 ms ; le générateur, en charge fermée ou bloqué sur une écriture, n'envoie que 1 requête au lieu de 100. Les 99 requêtes « manquées » ne sont jamais mesurées, alors qu'elles auraient subi la pause. Le p99 observé peut rester faible alors que l'expérience utilisateur ou le marché a subi une latence de 100 ms.

La correction consiste à mesurer la latence depuis l'instant **planifié** et non depuis l'instant réel d'envoi : `latence_corrigée = fin - t_planifié`, ou à enregistrer, pour chaque requête, `latence_observée + retard_d_émission`. Avec un histogramme, on enregistre `recordValueWithExpectedInterval` (ou l'équivalent) pour imputer les requêtes manquées entre deux échantillons. La méthode conserve la distribution complète et n'invente pas de valeurs arbitraires : elle ajoute les latences que les requêtes omises auraient eues si elles avaient été envoyées à leur cadence prévue. Documentez toujours si vos chiffres sont corrigés ou non, et ne comparez pas un p99 corrigé à un p99 brut.

### HdrHistogram et lecture des percentiles

Un **HdrHistogram** stocke les valeurs dans des buckets logarithmiques à précision configurable (par exemple 3 chiffres significatifs), ce qui permet de couvrir une large plage (microsecondes à secondes) avec une mémoire bornée, de fusionner des histogrammes de plusieurs threads ou machines, et de calculer p50, p99, p999, max et moyennes sans conserver chaque échantillon. Pour des latences en microsecondes, choisissez l'unité et la précision avant la mesure, et vérifiez l'erreur d'arrondi maximale. Un histogramme brut sans correction de coordinated omission reste biaisé ; un histogramme corrigé sans indication de la cadence attendue n'est pas reproductible.

Interprétez les percentiles avec le nombre d'échantillons. Pour affirmer qu'un p99 est sous un seuil avec une confiance de 95 %, il faut avoir observé suffisamment d'événements : si la probabilité de dépassement est 1 %, la probabilité de n'en voir aucun sur `n` requêtes est `0,99^n` ; il faut environ 299 requêtes pour avoir 95 % de chances d'observer au moins un dépassement du p99, et environ 2 996 pour le p999. Avec 12 échantillons, un p999 n'a aucun sens. Pour un flux à faible taux (quelques messages par seconde), mesurez sur des heures ou utilisez des compteurs d'événements rares et des seuils explicites plutôt que des percentiles instables.

### Modèle de file : au-delà de M/M/1

M/M/1 suppose des arrivées de Poisson, des temps de service exponentiels, un serveur unique et une file infinie. En réalité, les files sont bornées, les services ont une variabilité propre et les arrivées sont corrélées (rafales). Pour raisonner, retenez la **formule de Kingman** : le temps d'attente moyen croît avec `ρ/(1-ρ)` et avec la somme des carrés des coefficients de variation des arrivées et des services. Deux systèmes au même `ρ` peuvent avoir des queues très différentes si l'un a des services très variables ou des rafales. Réduire la variabilité (lissage, pacing, tailles bornées) peut être plus efficace que réduire la charge moyenne.

| Modèle | Hypothèse | Attente moyenne indicative | Enseignement |
|---|---|---|---|
| M/M/1 | Poisson, service exponentiel, file infinie | `ρ / (μ - λ)` | La queue diverge quand `ρ → 1` |
| M/D/1 | Service déterministe | `ρ / (2(μ - λ))` | Réduire la variabilité divise l'attente |
| M/M/c | `c` serveurs parallèles | Formule d'Erlang C | Le pooling aide, mais chaque serveur reste saturé à `ρ → 1` |
| M/M/1/K | File finie à `K` places | Blocage dès que pleine | La perte remplace l'attente ; dimensionner le compromis |
| G/G/1 (Kingman) | Variabilité générale | `≈ ρ/(1-ρ) × (Ca²+Cs²)/2 × 1/μ` | La variabilité et les rafales dominent |

Pour une file finie M/M/1/K, la probabilité de blocage vaut `P_K = (1-ρ)ρ^K / (1-ρ^(K+1))` pour `ρ ≠ 1` (et `1/(K+1)` si `ρ = 1`). Le débit effectif est `λ(1-P_K)` : augmenter la charge au-delà d'un certain point n'augmente plus le débit utile et ne fait que croître la perte. C'est le fondement du dimensionnement par la **capacité sûre** : on choisit une charge et une taille de file telles que le p99 d'attente reste sous budget et que la perte reste sous le seuil, avec une marge pour les rafales.

### Soak, chaos et validité statistique

Un test de **soak** dure des heures ou des jours à charge réaliste : il révèle les fuites mémoire, les descripteurs non libérés, la fragmentation, les dérives de fréquence ou de température, les logs qui remplissent le disque, les tables de sessions qui s'accumulent et les horloges qui dérivent. Un test de **chaos** injecte des pannes contrôlées : perte de paquets, latence et jitter réseau (`tc netem` sur un environnement de test), coupure de lien, saturation CPU, disque plein, saut d'horloge, arrêt d'un processus, redémarrage d'un switch. Chaque expérience a une hypothèse, un périmètre (blast radius), une durée, un critère d'arrêt et un plan de rollback. Le chaos n'est pas aléatoire : il cible une propriété du système et vérifie qu'elle tient.

La **validité statistique** exige de distinguer le signal du bruit. Mesurez la variance run-to-run sur au moins 5 à 10 exécutions, calculez un intervalle de confiance (bootstrap sur les échantillons ou sur les runs), et comparez des distributions plutôt que des moyennes. Un gain de 10 µs avec une dispersion de 30 µs n'est pas démontré ; un p99 qui varie de 20 % entre runs ne permet pas de conclure sur un réglage mineur. Attention aux comparaisons multiples : tester dix réglages et retenir le meilleur produit un biais de sélection. Pré-enregistrez les hypothèses et les critères d'acceptation, alternez les variantes (A/B/A/B) pour annuler la dérive temporelle, et conservez les données brutes.

### Critères d'acceptation d'un benchmark

Un résultat n'est acceptable que s'il est **comparable, complet et reproductible**. Un critère d'acceptation typique pour un flux de marché : à `λ` messages/s pendant 1 heure, p99 de bout en bout ≤ budget, p999 ≤ budget × 1,5, zéro drop NIC et zéro gap non récupéré, taux d'erreur applicatif ≤ 10⁻⁶, CPU par cœur ≤ 70 %, mémoire stable, offset PTP dans le seuil, et rollback testé. Pour un flux d'ordres, ajoutez : aucune perte d'ordre, aucune duplication, latence de session FIX dans le budget, et comportement vérifié en saturation (blocage des nouveaux ordres plutôt qu'effondrement silencieux).

Définissez aussi le **mode d'échec accepté** : en saturation, le système doit ralentir l'amont, borner les files, rejeter explicitement avec un code d'erreur ou déclencher le kill switch, préserver l'audit et rester diagnosticable. Un système qui « tient » jusqu'à 100 % puis perd des messages sans le signaler échoue au critère, même si la moyenne est bonne. Le rapport de benchmark doit contenir la configuration complète, les conditions de charge, les résultats par étage, les drops et erreurs, la variance, les limites connues et la décision.

## 9.1 Modèle de queue et capacité

Pour une file M/M/1 de taux d'arrivée `λ` et de taux de service `μ`, l'utilisation est `ρ = λ/μ`. Le temps d'attente moyen est `W = ρ / (μ - λ)`, et le quantile de temps d'attente peut être estimé par `t_q = ln(1/(1-q) / ρ) / (μ - λ)` lorsque `ρ < 1`. Ces formules sont simplificatrices mais montrent l'essentiel : quand `ρ` approche 1, la queue croît fortement et le p99 devient très sensible à la charge. Un système à 95 % d'utilisation n'a presque plus de marge pour les rafales.

En pratique, mesurez la distribution complète, pas seulement le modèle. Le trafic de marché est bursty, les services ne sont pas exponentiels et les files sont finies. Le modèle sert à **raisonner** et à choisir des ordres de grandeur ; le benchmark sert à **décider**.

### Marge, saturations locales et files finies

La capacité sûre ne se déduit pas seulement de la moyenne : elle doit laisser une marge pour la variabilité, la perte d'un pair, les pics de marché, les opérations de maintenance et la dérive de configuration. Une règle courante est de viser au plus 60 à 70 % de la capacité mesurée pour le trafic nominal, avec un test explicite du mode dégradé à capacité réduite. Cette marge n'est pas perdue : elle diminue la probabilité d'entrer dans la zone où le p99 s'envole et elle laisse le temps de réagir avant la saturation. Elle doit être justifiée par des mesures de rafales et non choisie arbitrairement.

En pratique, la saturation apparaît souvent **localement** avant d'apparaître globalement : un cœur traite les IRQ, une queue RSS concentre un flux, un ring est trop petit, une file applicative par session se remplit, ou un switch a un buffer partagé. Un test de capacité doit donc mesurer par cœur, par queue, par flux et par étage, pas seulement le total du serveur. Le **head-of-line blocking** est un cas fréquent : un message lent ou un traitement bloquant dans une file unique retarde tous les messages derrière lui, y compris ceux qui ont un budget plus serré. Séparez les classes de trafic (market data, ordres, contrôle) par file, cœur ou priorité, et vérifiez que la priorisation ne crée pas de famine.

Les files finies introduisent un compromis explicite entre **attente** et **perte** : une file plus grande absorbe les rafales mais augmente la latence des messages qui attendent ; une file plus petite protège la latence mais augmente les drops. Le bon réglage dépend du coût d'un message perdu et du budget de latence. Pour un flux de marché, un message périmé a souvent moins de valeur qu'un message récent : la **conflation** ou l'abandon des messages anciens peut être préférable à l'accumulation. Pour un flux d'ordres, la perte n'est pas acceptable : mieux vaut ralentir l'amont ou refuser explicitement que traiter un ordre en retard sans le savoir. Dans tous les cas, le comportement en saturation doit être **observable** : compteur de drops, code d'erreur, alerte, journal.

| Phénomène | Signature | Remède |
|---|---|---|
| Saturation d'un cœur | CPU 100 % sur un cœur, autres faibles | Répartir IRQ/queues, isoler, réduire le travail par paquet |
| Ring NIC plein | `rx_out_of_buffer`, drops NIC | Augmenter le ring ou réduire la rafale/le débit par queue |
| Backlog kernel plein | drops `softnet_stat`, `time_squeeze` | Ajuster NAPI/RPS, répartir, augmenter budget avec mesure |
| File applicative pleine | drops app, latence stable puis refus | Backpressure, borner, conflation, séparer les classes |
| Buffer TCP trop grand | p99 et RTT en hausse, débit stable | Réduire buffer, vérifier BDP et congestion |
| Bufferbloat switch | latence qui monte avec la charge | QoS, ECN/PFC, dimensionner, surveiller les files |

### Dimensionnement par la concurrence et la loi de Little

La **loi de Little** `L = λW` relie le nombre moyen d'éléments dans le système (`L`), le débit (`λ`) et le temps moyen passé (`W`). Elle permet de convertir un budget de latence en nombre de messages en vol : à 100 000 messages/s et 200 µs de budget, il y a en moyenne 20 messages dans le système ; si chaque message occupe 2 Ko, cela représente 40 Ko de données en traitement, hors buffers de transport. Elle permet aussi de dimensionner le nombre de workers : si un worker traite 5 000 messages/s et que la latence cible impose au plus 4 messages en vol par worker, il faut au moins `100000 / 5000 = 20` workers en débit, et vérifier que la concurrence par worker reste bornée.

Attention aux unités et aux moyennes : la loi de Little s'applique aux moyennes en régime stable. Un système en rafale ou en saturation n'est pas en régime stable ; utilisez-la pour un ordre de grandeur et pour vérifier la cohérence de vos mesures (par exemple, un `L` mesuré très supérieur à `λW` suggère une file cachée ou une mesure incomplète). Le nombre de messages en vol dans le kernel, dans le NIC et dans l'application doit être suivi séparément : un budget de latence qui ne compte que le traitement applicatif ignore les queues en amont.

## 9.2 TP 6 : Capacité et latence de queue

**Objectif** : calculer le p99 d'attente pour plusieurs taux de charge et identifier la charge qui respecte un budget.

```python
from __future__ import annotations

import math


service_us = 6.0
budget_p99_us = 250.0
mu = 1_000_000 / service_us
for rho in [0.50, 0.70, 0.80, 0.90, 0.95]:
    lam = rho * mu
    wait_p99_us = math.log(100 * rho) / (mu - lam) * 1_000_000
    status = "OK" if wait_p99_us <= budget_p99_us else "DEPASSEMENT"
    print(
        f"rho={rho:.2f} lambda_pps={lam:,.0f} "
        f"attente_p99_us={wait_p99_us:.1f} statut={status}"
    )
```

**Travail demandé** :

1. Pourquoi le p99 d'attente augmente-t-il fortement entre 0,80 et 0,95 ? Que signifie « garder de la marge » en capacité ?
2. Le budget est 250 µs. Quelle charge maximale retenez-vous, et quelle marge appliquez-vous pour les rafales ?
3. Ajoutez une file finie et un taux de drop. Comment le résultat change-t-il quand la file est pleine ?
4. Pourquoi un benchmark en charge fermée peut-il afficher un p99 flatteur ? Comment le corriger ?
5. Proposez un plan de test de saturation : étapes, métriques, critères d'arrêt et rollback.

**Résultat attendu** : `rho=0.50 ... attente_p99_us=46.9 statut=OK`, `rho=0.70 ... 85.0 OK`, `rho=0.80 ... 131.5 OK`, `rho=0.90 ... 270.0 DEPASSEMENT`, `rho=0.95 ... 546.5 DEPASSEMENT`. Retenez la tendance et la nécessité d'une marge. Le modèle M/M/1 est une approximation : validez avec votre trafic réel.

### Extension : file finie et coordinated omission

Le premier script étend le modèle à une file finie de `K=10` places : au lieu d'une attente infinie, une partie des messages est bloquée. Le second montre l'effet du coordinated omission sur une même série : la latence brute reste à 500 µs alors que la latence corrigée par rapport à l'échéance planifiée atteint 100 ms.

```python
from __future__ import annotations

import math


service_us = 6.0
mu = 1_000_000 / service_us
K = 10
for rho in [0.50, 0.70, 0.80, 0.90, 0.95]:
    lam = rho * mu
    p_block = (1 - rho) * rho ** K / (1 - rho ** (K + 1))
    eff = lam * (1 - p_block)
    mean_in_sys = rho / (1 - rho) - (K + 1) * rho ** (K + 1) / (
        1 - rho ** (K + 1)
    )
    wait_us = mean_in_sys / eff * 1_000_000
    print(
        f"rho={rho:.2f} p_block={p_block:.4f} "
        f"debit_eff_pps={eff:,.0f} sejour_moy_us={wait_us:.1f}"
    )

scheduled = [i * 1000 for i in range(10)]
raw_latency: list[int] = []
corrected_latency: list[int] = []
for i, planned in enumerate(scheduled):
    if planned < 2500:
        send = planned
    else:
        send = 102_500 + (i - 3) * 500
    end = send + 500
    raw_latency.append(end - send)
    corrected_latency.append(end - planned)


def pct(values: list[int], q: float) -> int:
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q / 100 * len(ordered)) - 1)]


print(
    f"n={len(scheduled)} raw_p99_us={pct(raw_latency, 99)} "
    f"corrected_p99_us={pct(corrected_latency, 99)} "
    f"corrected_max_us={max(corrected_latency)}"
)
```

Sortie attendue :

```text
rho=0.50 p_block=0.0005 debit_eff_pps=83,293 sejour_moy_us=11.9
rho=0.70 p_block=0.0086 debit_eff_pps=115,658 sejour_moy_us=18.3
rho=0.80 p_block=0.0235 debit_eff_pps=130,201 sejour_moy_us=22.8
rho=0.90 p_block=0.0508 debit_eff_pps=142,378 sejour_moy_us=27.9
rho=0.95 p_block=0.0694 debit_eff_pps=147,341 sejour_moy_us=30.5
n=10 raw_p99_us=500 corrected_p99_us=100000 corrected_max_us=100000
```

Avec une file finie, le séjour moyen reste borné mais la perte augmente avec la charge : à `ρ=0,95`, environ 6,9 % des messages sont rejetés. Le choix de `K` est donc un arbitrage explicite entre latence et perte. Le second résultat rappelle qu'un générateur bloqué pendant la pause mesure 500 µs partout alors que les requêtes ont subi jusqu'à 100 ms de retard par rapport à leur échéance. Si votre outil ne permet pas la correction, mesurez au minimum le retard d'émission (`send_time - planned_time`) et publiez-le avec les percentiles.

### Plan de test de saturation

1. **Préparer** : baseline à charge nominale, configuration figée, métriques par cœur/queue/étage, seuils d'arrêt, rollback et fenêtre.
2. **Palier** : augmenter la charge par paliers (par exemple 50 %, 70 %, 80 %, 90 %, 100 %, 110 % de la capacité cible), chaque palier durant assez longtemps pour dépasser les transitoires (5 à 15 minutes), avec un retour à vide entre paliers si nécessaire.
3. **Observer** : p50/p99/p999, débit effectif, drops NIC/kernel/socket/app, profondeur de file, CPU/fréquence, retransmissions, gaps, latence de session et offset PTP.
4. **Décider** : arrêter le palier si le p99 dépasse le seuil critique, si les drops dépassent le seuil, si une file reste saturée, ou si le système ne revient pas à la baseline après diminution de charge.
5. **Tester le mode dégradé** : couper un pair ou un lien, vérifier que la capacité restante et les priorités tiennent, que les ordres sont refusés proprement et que l'audit continue.
6. **Restaurer et conclure** : revenir à la configuration nominale, vérifier la baseline, consigner les courbes, la capacité sûre retenue, la marge et les limites.

Le critère d'arrêt doit être **automatique** ou déclenché par un opérateur désigné, pas laissé à l'appréciation en temps réel. Un test de saturation qui se termine par un effondrement non maîtrisé n'est pas un test réussi : c'est un incident. Le bon résultat est une courbe de dégradation connue, avec un point de rupture identifié et un comportement prévisible avant et après.

### Lecture pas à pas du TP 6 et du protocole de benchmark

| Étape / calcul | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `lambda` et `mu` | Convertit la charge et le temps de service en événements par seconde | Débit cible et capacité de service cohérents | Mélanger µs et s, ou oublier que `mu` dépend de la charge |
| `rho = lambda / mu` | Calcule le taux d'utilisation | `rho=0.50` à `0.95` dans le jeu fourni | Un ρ proche de 1 n'est pas tenable sans file et sans perte |
| `Wq` / p99 | Estime l'attente de queue et son percentile | p99 de `46.9 µs` à `546.5 µs` selon ρ | Le modèle M/M/1 suppose des arrivées et services exponentielles |
| Seuil / verdict | Compare au budget | `OK` jusqu'à `0.80`, `DEPASSEMENT` à `0.90` et `0.95` | Le verdict du modèle ne remplace pas une mesure sur le trafic réel |
| Warmup | Monte en charge avant de collecter | Caches/JIT stabilisés, pas de biais de démarrage | Commencer à mesurer dès la première requête |
| Charge ouverte | Émet selon un calendrier planifié | Latence calculée depuis l'heure d'émission prévue | Générer la requête suivante après la réponse (boucle fermée) |
| Collecte des ressources | CPU, mémoire, drops NIC, files, erreurs | Le générateur n'est pas le goulot d'étranglement | Oublier de mesurer le générateur lui-même |
| Répétition / CI | Plusieurs runs avec variance et intervalle de confiance | Décision robuste au bruit | Conclure sur un seul run ou sur une différence de 5 µs sans variance |

Pour le TP 6, retrouvez le point de rupture en augmentant ρ puis en vérifiant que la tendance du modèle est confirmée par une mesure réelle. La capacité sûre se choisit avec une marge : si `rho=0.80` est `OK` dans le modèle, votre limite d'exploitation doit encore tenir compte d'un pic de volatilité, d'une perte de redondance et de la variance entre runs. Documentez le protocole complet avec chaque résultat.

### Dépannage

- **Résultats instables** : warmup insuffisant, charge non contrôlée, bruit système, voisinage, ou durée trop courte.
- **Latence locale bonne, latence externe mauvaise** : le générateur ou la mesure ne représentent pas le chemin réel.
- **Débit qui s'effondre en saturation** : files non bornées, retransmissions, thrashing, ou absence de backpressure.

## 9.3 Quiz

1. Quelle différence entre charge ouverte et charge fermée ?
2. Qu'est-ce que le coordinated omission ?
3. Pourquoi une capacité sûre doit-elle inclure une marge ?
4. Quels paramètres doivent être versionnés pour un benchmark reproductible ?
5. Que doit faire un système en saturation pour « échouer proprement » ?
6. Pourquoi un test en charge fermée ne prouve-t-il pas un SLO de latence à débit imposé ?
7. Combien de requêtes faut-il observer pour avoir 95 % de chances de voir un dépassement du p999 ?
8. Comment une file finie transforme-t-elle une partie de l'attente en perte, et comment choisir sa taille ?
9. Quelles signatures distinguent une saturation de ring NIC, de backlog kernel et de file applicative ?
10. Quels éléments rendent un test de saturation réussi plutôt qu'incidentel ?

> **À retenir**
> Un benchmark est une **expérience contrôlée**, pas une capture de chiffres. Mesurez en charge ouverte, incluez les queues, versionnez la configuration et choisissez une capacité avec marge et un comportement de saturation testé.

# Module 10 : Projet réel et runbook

> **Objectifs**
>
> - Assembler les briques du cours dans une conception complète et justifiée.
> - Produire un runbook exploitable : démarrage, supervision, incident, basculement, rollback.
> - Définir les preuves d'acceptation et les critères de mise en production.
> - Réaliser l'atelier final : valider un dossier de conception et un runbook.

**Durée** : 5 h · **Prérequis** : modules 1 à 9 · **Atelier associé** : projet final.

## 10.0 Comprendre les concepts

### Vue d'ensemble

Un système à faible latence n'est pas livré quand le benchmark est vert : il est livré quand une personne de garde, réveillée à 3 h du matin, peut comprendre ce qui se passe, diagnostiquer, décider et revenir à un état sain. Le runbook est la **checklist de l'équipage d'avion** : on l'écrit à froid, on la teste à blanc, et on la suit sous stress.

```text
  conception -> preuves techniques (p99, drops, PTP, bascule, sécurité, rollback)
        │
        ▼
  revue go/no-go ──► mise en production progressive (canary / shadow)
        │
        ▼
  exploitation : métriques SLI -> SLO -> alertes
        │
        ├── situation normale : capacité, revues, mises à jour
        └── incident : détecter -> décider (bascule, rollback, kill switch)
                       -> post-mortem sans blâme -> actions datées
```

Trois distinctions à maîtriser : **rollback** (revenir à l'état précédent, testé) et **roll-forward** (corriger en avançant) ; **RTO** (temps de reprise acceptable) et **RPO** (données que l'on accepte de perdre) ; **SLI** (ce qu'on mesure) et **SLO** (ce qu'on se promet).

### Prérequis et vocabulaire

**Prérequis** : modules 1 à 9, savoir rédiger une procédure vérifiable et lire un tableau de bord ; les notions d'exploitation et d'incident sont définies ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Dossier de conception | Document versionné décrivant chemin critique, flux, budgets, dépendances et modes de panne | Permet de challenger et de maintenir le système sans dépendre d'une personne |
| ADR | Courte décision d'architecture avec contexte, options, choix et conséquences | Garde la trace des arbitrages (bypass, colocation, PTP) et de leur date |
| Runbook | Procédure exploitable : prérequis, démarrage, diagnostic, bascule, rollback, escalade | Transforme la connaissance en geste exécutable sous stress |
| SLI / SLO / SLA | Indicateur mesuré / objectif interne / engagement externe | Un budget de latence sans SLI mesuré est une opinion |
| Budget d'erreur | Part d'indisponibilité ou de dépassement tolérée sur une période | Arbitre la vitesse de changement et déclenche les gels de déploiement |
| Burn rate | Vitesse de consommation du budget d'erreur | Alerte avant que le SLO soit durablement violé |
| Sévérité / incident commander | Niveau d'impact / personne qui coordonne la réponse | Évite la panique et les actions contradictoires en salle de marché |
| RTO / RPO | Temps de reprise cible / perte de données acceptée | Fixe les attentes vis-à-vis de la redondance et des sauvegardes |
| Rollback / roll-forward | Revenir à l'état précédent / corriger en avançant | Le rollback doit être testé ; le roll-forward suppose une migration maîtrisée |
| Canary / shadow | Déployer sur une petite fraction / recevoir le trafic sans agir | Réduit le risque de changement sans mettre tout le chemin critique en danger |
| Cutover / go-no-go | Moment de bascule vers la nouvelle version / revue formelle d'autorisation | Point irréversible : exige preuves, critères et responsable nommé |
| Post-mortem | Analyse sans blâme des causes, de la détection et des actions | Améliore le système ; doit produire des actions datées et vérifiables |
| TCO | Coût total : matériel, baie, énergie, licences, réseau, exploitation | Un gain de 2 µs peut coûter très cher en exploitation et en complexité |
| Preuve d'acceptation | Mesure ou test reproductible qui autorise la mise en production | Un projet sans preuve de rollback n'est pas prêt pour la production |

### Schéma : preuves, mise en production et incident

```text
conception -> preuves (p99, drops, PTP, bascule, sécurité, rollback)
      |                         |
      +-------> revue go/no-go -+--> cutover/canary --> exploitation
                                                       |
                                             alerte SLO / burn rate
                                                       |
                                             incident -> diagnostic
                                             -> bascule/rollback/kill switch
                                                       |
                                                post-mortem -> actions
```

> **En production / hedge fund** : Le runbook est un artefact testé : on organise des exercices de panne (perte de PTP, de NIC, de switch, d'un flux multicast, d'un risque), on chronomètre la détection et la décision, et on met à jour les commandes et les contacts. En salle de marché, la communication vers le desk et la direction fait partie de l'incident ; chaque action est horodatée dans une chronologie commune.
>
> **Erreur de débutant** : Écrire un runbook une fois et ne jamais le relire, ou valider un go-live sur un seul p99 sans test de rollback ni de bascule. Un script « vert » ne remplace ni une revue humaine, ni une preuve de restauration.
>
> **À savoir expliquer** : Comment un SLI alimente un SLO, ce que signifie brûler son budget d'erreur, pourquoi on distingue rollback et roll-forward, et ce que contient un dossier de conception exploitable. Expliquez aussi le rôle de l'incident commander, du RTO/RPO et du post-mortem sans blâme.

Un projet de réseau à faible latence ne se termine pas avec un benchmark. Il se termine avec un **système exploitable** : une architecture documentée, des métriques, des alertes, des procédures de basculement, un plan de capacité, une revue de sécurité et une preuve de rollback. Le runbook est le contrat opérationnel : il doit permettre à une personne de garde de comprendre l'état du système, de diagnostiquer un incident et de revenir à un état sain sans improviser.

Le **dossier de conception** décrit le chemin critique, les flux, les composants, les budgets, les dépendances, les modes de défaillance et les choix. Il inclut un schéma de topologie, les adresses/ports, les VLAN, les sessions, les horloges, les files, les cœurs, la NUMA, les limites et les procédures. Il doit être versionné avec le code et mis à jour à chaque changement.

Le **runbook** contient au minimum : prérequis et vérifications avant démarrage, ordre de démarrage, vérifications de santé, métriques et seuils, diagnostic par symptôme, procédure de basculement, procédure de rollback, contacts et escalade, et un journal des changements. Les commandes doivent être copiables et testées ; les chemins et noms d'interface doivent être paramétrés, pas codés en dur dans la tête de l'opérateur.

Les **preuves d'acceptation** sont mesurables : p99 sous budget à la charge cible, zéro drop sur une durée définie, offset PTP sous seuil, basculement réussi avec perte de session bornée, capture/diagnostic fonctionnel, revue de sécurité sans constat bloquant, et test de rollback réussi. Un projet sans preuve de rollback n'est pas prêt pour la production.

### Livrables, rôles et gouvernance

Le dossier de conception et le runbook sont des **artefacts versionnés**, revus et approuvés, pas des documents personnels. Chaque livrable a un propriétaire, une version, une date de revue et un lien vers les preuves de test. Les changements de configuration passent par le même circuit que le code : revue, test en préproduction, fenêtre de déploiement, rollback et mise à jour du runbook. Une configuration modifiée à la main sans trace est un incident en attente.

| Livrable | Contenu | Propriétaire | Preuve associée |
|---|---|---|---|
| Dossier de conception | Topologie, flux, budgets, composants, modes de défaillance | Architecte | Revue de conception signée, ADR |
| Inventaire et CMDB | Machines, NIC, firmware, switches, adresses, VLAN, versions | Ops | Export automatisé comparé à la référence |
| Configuration | Fichiers versionnés, paramètres noyau, IRQ, NIC, PTP, sessions | Ops/Dev | Diff, déploiement reproductible |
| Runbook | Démarrage, santé, diagnostic, basculement, rollback, contacts | Ops | Simulation par une personne non auteur |
| Plan de capacité | Charge cible, marge, courbes, mode dégradé | Performance | Rapport de benchmark et saturation |
| Dossier sécurité | Modèle de menace, contrôles, risques résiduels, exceptions | Sécurité | Revue, tests, matrice de contrôle |
| Plan de test | Scénarios, critères, données, rollback | QA/Dev | Résultats horodatés et versions |
| Post-mortem | Chronologie, causes, actions, prévention | Incident commander | Actions suivies et closes |

Définissez les **rôles** avant l'incident : un responsable technique (incident commander) qui décide et communique, un opérateur qui exécute, un scribe qui horodate les actions et les observations, et un point de contact métier ou conformité. En petite équipe, une personne peut cumuler des rôles, mais la décision de rollback ou de kill switch doit être tracée avec son auteur et son motif. Le pouvoir d'arrêter le système doit être clair et ne pas attendre une réunion.

### SLO, SLI et budget d'erreur

Un **SLI** est une mesure précise d'un comportement observable ; un **SLO** est la cible associée sur une fenêtre ; un **budget d'erreur** est la quantité de dégradation tolérée avant de considérer le SLO comme menacé. Pour un flux de trading, les SLI pertinents sont le taux de messages traités dans le budget de latence, la latence p99 par étage, le taux de gaps non récupérés, le taux d'ordres rejetés pour cause technique, la disponibilité des sessions et l'offset PTP. Un SLO exprimé en « p99 < 250 µs pendant 99,9 % des fenêtres de 5 minutes » est plus actionnable qu'une moyenne mensuelle.

| SLI | Définition | SLO indicatif | Alerte |
|---|---|---|---|
| Latence d'ingestion | p99 hardware-to-app sur 5 min | < budget, 99,9 % du temps | Burn rate rapide, p99 > 80 % budget |
| Latence de bout en bout | p99 décision + émission | < budget | Dépassement sur 2 fenêtres |
| Intégrité market data | Gaps non récupérés / messages | 0 gap non récupéré | Tout gap non récupéré |
| Disponibilité session | Temps session opérationnelle | 99,95 % par mois | Perte de session ou heartbeat |
| Précision horaire | Offset PTP absolu | < seuil, 100 % du temps | Offset > 50 % du seuil |
| Taux d'erreur technique | Rejets techniques / requêtes | < 10⁻⁶ | Toute erreur sur flux d'ordres |
| Capacité | Charge / capacité sûre | < 70 % nominal | > 80 % ou marge < 15 % |

Le **burn rate** compare la consommation du budget d'erreur à la vitesse tolérée. Si un SLO de 99,9 % autorise 43 minutes d'indisponibilité par mois, consommer 5 % du budget en une heure correspond à un burn rate élevé (environ 36× sur une fenêtre mensuelle) et doit alerter avant que le SLO ne soit épuisé. Les alertes de burn rate évitent les faux positifs d'un seuil instantané tout en détectant une dégradation soutenue. Pour les flux critiques, ajoutez des alertes **préventives** sur la marge de capacité, la profondeur de file et la dérive de latence avant le dépassement du budget.

### Runbook exploitable : structure et rédaction

Un runbook se juge à son usage sous stress. Il commence par une **fiche d'identité** : service, propriétaire, astreinte, dépendances, adresses et ports paramétrés, horizons d'impact, liens vers les dashboards et les ADR. Puis viennent les prérequis et vérifications avant démarrage, l'ordre exact de démarrage, les vérifications de santé (commandes et sorties attendues), les métriques et seuils, les procédures de diagnostic par symptôme, de basculement, de rollback, de maintenance et de réponse à incident. Chaque commande doit être copiable, paramétrée par des variables, et accompagnée de la sortie attendue et des précautions.

Un bon runbook dit aussi ce qu'il ne faut **pas** faire : ne pas lancer de capture illimitée, ne pas redémarrer le service avant d'avoir conservé les compteurs, ne pas modifier l'horloge pendant une mesure, ne pas désactiver le kill switch sans autorisation, ne pas appliquer deux changements à la fois. Les procédures doivent être testées par une personne qui ne connaît pas le projet : chaque hésitation ou question devient une amélioration du document. Les contacts et l'escalade doivent être à jour, avec un canal de secours hors bande lorsque l'outil habituel est indisponible.

### Gestion d'incident

Qualifiez la **sévérité** selon l'impact : S1, perte d'ordres, exposition incontrôlée ou arrêt total ; S2, dégradation forte d'un flux critique ou perte de redondance ; S3, dégradation partielle sans perte financière ; S4, anomalie de supervision ou risque potentiel. La sévérité déclenche un mode de fonctionnement : qui décide, qui communique, à quelle cadence, quelles actions sont autorisées et quand arrêter. Pendant l'incident, séparez la **stabilisation** (kill switch, bascule, rollback, réduction de charge) de l'**investigation** (cause racine), et ne laissez pas l'enquête retarder la protection du système.

La chronologie est un livrable : heure de détection, première alerte, décisions, actions, changements d'état, communications, retour à la normale. Conservez les preuves avant qu'elles ne disparaissent (logs, compteurs, captures bornées, état des files, versions). Les communications doivent être factuelles et régulières, même sans nouveauté : « incident confirmé, périmètre X, mesure Y en cours, prochaine mise à jour à Z ». À la clôture, vérifiez que le système est revenu à un état sain, que les données sont cohérentes, que les sessions sont rétablies, que les ordres en vol sont rapprochés et que la surveillance fonctionne.

### Rollback, migration et réversibilité

La réversibilité se conçoit **avant** le changement. Distinguez le rollback de code (version précédente), de configuration (paramètres noyau, IRQ, NIC, PTP), de données (schéma, fichiers, état de session) et d'infrastructure (DNS, routes, switch, pare-feu). Un rollback n'est valide que s'il est testé, borné dans le temps et compatible avec les données écrites par la nouvelle version. Une migration de format ou de protocole sans procédure de compatibilité descendante peut rendre le retour impossible.

| Stratégie | Principe | Avantage | Risque / précaution |
|---|---|---|---|
| Canary | Une petite fraction du trafic sur la nouvelle version | Détection précoce, blast radius réduit | Biais d'échantillon, sessions non représentatives |
| Shadow | Nouvelle version reçoit une copie, n'émet pas | Comparaison sans impact | Coût, confidentialité, charge doublée |
| Blue/green | Deux environnements, bascule du trafic | Rollback rapide | Coût, état de session, données partagées |
| Feature flag | Activation progressive par fonction | Contrôle granulaire | Dérive de configuration, flags oubliés |
| Migration par étapes | Déplacement progressif des flux | Maîtrise de l'impact | Complexité, coexistence, tests croisés |

Le **plan de migration** précise les phases, les critères de passage, les métriques observées, le rollback par phase et la durée maximale d'une phase. Les critères de rollback sont définis à l'avance : p99 au-delà du budget, drops non nuls, erreurs de session, offset PTP hors seuil, écart de réconciliation, ou toute anomalie de sécurité. Une migration qui dure indéfiniment en mode mixte cumule les risques ; fixez une date de fin et un plan de sortie. Testez le rollback avec des données réelles ou représentatives, y compris le cas où la nouvelle version a déjà écrit des données.

### Coût total et arbitrages

Le **coût total de possession** d'une plateforme faible latence dépasse le prix des serveurs : colocation et énergie, liens et cross-connects, matériel et remplacement, licences éventuelles, cloud et sortie de données, stockage des logs, supervision, sécurité, astreinte, ingénierie de maintenance, tests et formation. Un composant qui économise 10 µs mais ajoute une expertise rare, une complexité d'exploitation ou un risque de sécurité peut coûter plus cher qu'il ne rapporte. Comparez les options sur le coût par transaction ou par million de messages, à niveau de service et de risque équivalent, et documentez les hypothèses.

| Poste | Coût direct | Coût caché | Question à poser |
|---|---|---|---|
| Matériel/NIC | Achat, remplacement | Validation firmware, spares | Combien de variantes supportées ? |
| Colocation | Baie, énergie, cross-connect | Déplacements, interventions | Que se passe-t-il en cas de panne de site ? |
| Réseau | Liens, ports switch | Ingénierie, convergence, redondance | Quel est le temps de bascule réel ? |
| Cloud | Instances, egress, stockage | Jitter, dépendances, sortie | Le SLO est-il tenable sans bare metal ? |
| Observabilité | Métriques, logs, captures | CPU, disque, rétention, accès | Le coût est-il borné par flux ? |
| Sécurité | Outils, revue, coffre | Friction, rotation, incidents | Le contrôle est-il testé et maintenu ? |
| Astreinte | Personnel, heures | Fatigue, documentation | Le runbook est-il utilisable à 3 h du matin ? |

### Post-mortem et amélioration continue

Un post-mortem **sans blâme** cherche les causes systémiques : conditions, décisions, signaux ignorés, procédures ambiguës, outils inadaptés, dette de configuration. Structurez-le : résumé, impact chiffré, chronologie, détection, réponse, cause racine et facteurs contributifs, ce qui a bien fonctionné, ce qui a manqué, actions avec propriétaire et échéance, et suivi. Distinguez la cause déclenchante (un lien qui tombe) des causes profondes (absence de test de bascule, supervision incomplète, runbook obsolète).

Les actions doivent être **vérifiables** et priorisées : ajouter un test de perte, corriger une affinité IRQ, réduire la rétention d'une capture, mettre à jour un seuil, former l'astreinte. Mesurez l'efficacité des actions lors des exercices suivants. Un post-mortem sans action suivie est un document mort ; un incident sans post-mortem est une occasion perdue de réduire le risque. Reliez chaque action à un ticket, un test et une mise à jour du runbook ou de la conception.

## 10.1 Structure du projet final

Le projet demandé consiste à concevoir une **passerelle de market data et d'ordres** à faible latence, avec :

1. **Topologie** : deux NIC, deux switches, deux sources de temps, cœurs isolés, NUMA cohérente, réseau de management séparé.
2. **Chemin d'entrée** : multicast ou TCP, queues RSS, IRQ dédiées, timestamping matériel, gestion des gaps et snapshot.
3. **Traitement** : parsing borné, order book, filtres, risk checks, pas d'allocation dans le chemin chaud.
4. **Chemin de sortie** : session FIX/TCP, `TCP_NODELAY`, pacing, buffers dimensionnés, acquittement et journal.
5. **Exploitation** : métriques, alertes, captures déclenchées, runbook, basculement et rollback.
6. **Sécurité** : moindre privilège, secrets, mTLS ou réseau dédié, audit, kill switch testé.
7. **Validation** : benchmark en charge ouverte, test de saturation, test de basculement, test de reprise.

Livrables : schéma, tableau des flux et budgets, configuration versionnée, runbook, résultats de benchmark, rapport d'incident simulé, et liste des risques résiduels.

### Matrice des livrables et critères de complétude

Un dossier de conception est « complet » lorsqu'un tiers peut le relire et vérifier chaque affirmation. Utilisez la matrice ci-dessous comme grille d'auto-évaluation avant la revue finale.

| Section | Contenu attendu | Critère de complétude |
|---|---|---|
| Contexte et exigences | Charges, latences cibles, sécurité, contraintes réglementaires | Chiffré, versionné, validé par le métier |
| Topologie | Schéma data/management/temps, redondance, domaines de panne | Chaque composant a un mode de secours ou un risque accepté |
| Flux et budgets | Tableau source/destination/port/débit/latence par étage | Somme des budgets + marge ≤ enveloppe |
| Composants | Machines, NIC, firmware, pilotes, cœurs, NUMA, switches | Versions et références précises, écart à la référence documenté |
| Sécurité | Modèle de menace, frontières, contrôles, secrets, audit | Risques résiduels explicites, preuves de test |
| Exploitation | Métriques, alertes, captures, runbook, astreinte | Runbook testé par un tiers, seuils justifiés |
| Réversibilité | Rollback code/config/données, migration, durée | Test de rollback réussi et critères de déclenchement |
| Validation | Benchmarks, saturation, basculement, sécurité, soak | Résultats reproductibles, versions et limites consignées |
| Coût | TCO, capacité, coût par transaction, hypothèses | Comparaison à une alternative documentée |

### Modèle d'ADR et exemple

```text
Titre : Déporter le firewall stateful hors du chemin critique
Statut : accepté (remplace ADR-004)
Contexte : la politique de sécurité exige un filtrage et un audit des flux ;
un firewall stateful ajoute 35 µs et un point de panne sur le chemin des ordres.
Options :
A. Firewall stateful en ligne — contrôle maximal, latence et panne inacceptables.
B. ACL stateless switch + tap vers IDS et broker asynchrone — latence faible,
   audit complet en différé, pas d'inspection de contenu en temps réel.
C. Proxy applicatif — inspection forte, handshake et point de panne uniques.
Décision : option B pour les flux d'ordres ; option C réservée aux flux
de management et d'administration.
Conséquences : le filtrage L4 est délégué au switch ; l'audit temps réel
est dégradé (différé) ; il faut tester la couverture des règles et l'accès
aux preuves. Risque résiduel : contenu non inspecté en temps réel.
Vérification : test de connectivité croisée refusée, injection de paquet
hors politique, mesure du p99 avant/après, revue trimestrielle des ACL.
```

### Exemple de SLO, alertes et fiches de décision

Pour le flux d'ordres, un SLO exploitable pourrait être : 99,9 % des ordres traités en moins de 350 µs de bout en bout sur des fenêtres de 5 minutes, zéro perte d'ordre et zéro duplication, session disponible 99,95 % du mois, offset PTP inférieur à 20 µs en permanence. Les alertes se déclenchent sur le burn rate (par exemple 14,4× sur 1 heure, 6× sur 6 heures), sur les signaux précurseurs (file applicative > 60 %, p99 > 80 % du budget, marge de capacité < 25 %) et sur les événements binaires (gap non récupéré, perte de session, drop NIC). Chaque alerte renvoie vers une fiche de décision : symptôme, vérifications, action immédiate, action de rollback, escalade, et critère de sortie.

Les fiches de décision évitent l'improvisation : « si p99 > budget pendant 2 fenêtres consécutives et que le CPU d'un cœur est > 90 %, réduire d'abord la charge ou basculer sur le standby, ne pas redémarrer avant d'avoir conservé les compteurs ». Elles doivent être courtes, testées et cohérentes avec le runbook. Une alerte sans action associée crée de la fatigue ; une action sans critère de retour crée de l'incertitude.

## 10.2 Atelier : Valider un dossier et un runbook

**Objectif** : vérifier les preuves minimales et rendre un verdict de mise en production.

```python
from __future__ import annotations


evidence = {
    "p99_us": 210,
    "budget_us": 250,
    "drop_rate": 0.0,
    "ptp_offset_us": 8,
    "ptp_threshold_us": 50,
    "failover_tested": True,
    "rollback_tested": True,
    "security_blocking_findings": 0,
    "runbook_complete": True,
    "capacity_margin_pct": 25,
}
checks = {
    "latence": evidence["p99_us"] <= evidence["budget_us"],
    "drops": evidence["drop_rate"] == 0,
    "horloge": evidence["ptp_offset_us"] <= evidence["ptp_threshold_us"],
    "basculement": evidence["failover_tested"],
    "rollback": evidence["rollback_tested"],
    "securite": evidence["security_blocking_findings"] == 0,
    "runbook": evidence["runbook_complete"],
    "marge": evidence["capacity_margin_pct"] >= 20,
}
for name, ok in checks.items():
    print(f"{name}={'OK' if ok else 'KO'}")
print(f"verdict={'PRET' if all(checks.values()) else 'NON PRET'}")
```

**Travail demandé** :

1. Pourquoi un p99 sous budget ne suffit-il pas à valider la mise en production ? Citez trois preuves supplémentaires.
2. Rédigez la procédure de basculement : détection, décision, action, vérification, retour arrière.
3. Un incident provoque une hausse du p99 mais aucun drop. Quelles hypothèses et quelles mesures ?
4. Le rollback échoue en préproduction. Que faites-vous avant la mise en production ?
5. Proposez trois alertes qui détectent un début de dégradation avant que le p99 ne dépasse le budget.

**Résultat attendu** : huit `OK` et `verdict=PRET` pour le jeu de preuves fourni. En réalité, le verdict doit être accompagné d'une revue humaine et d'un plan de communication.

### Calcul du budget d'erreur et décision de rollback

Le script ci-dessous traduit un SLO en budget d'erreur et en décision opérationnelle. Il illustre la différence entre une dégradation qui consomme le budget et un incident qui impose un rollback ou un basculement. Adaptez les seuils de burn rate à votre politique (par exemple 14,4× sur 1 heure pour une alerte critique et 6× sur 6 heures pour une alerte de ticket).

```python
from __future__ import annotations

slo = 0.999
requests_per_day = 50_000_000
allowed_errors_per_day = requests_per_day * (1 - slo)
requests_per_hour = requests_per_day / 24
for label, errors in [("nominal", 500), ("degrade", 15_000), ("incident", 80_000)]:
    error_rate = errors / requests_per_hour
    burn_rate = error_rate / (1 - slo)
    if burn_rate >= 14.4:
        action = "ROLLBACK"
    elif burn_rate >= 6.0:
        action = "ALERTE"
    else:
        action = "OK"
    print(f"{label}: erreurs_h={errors} burn_rate={burn_rate:.1f} action={action}")
consumed_pct = 80_000 / allowed_errors_per_day * 100
print(
    f"budget_journalier_autorise={allowed_errors_per_day:,.0f} "
    f"consomme_par_incident_pct={consumed_pct:.1f}"
)
```

Sortie attendue :

```text
nominal: erreurs_h=500 burn_rate=0.2 action=OK
degrade: erreurs_h=15000 burn_rate=7.2 action=ALERTE
incident: erreurs_h=80000 burn_rate=38.4 action=ROLLBACK
budget_journalier_autorise=50,000 consomme_par_incident_pct=160.0
```

Un incident d'une heure à 80 000 erreurs consomme 160 % du budget journalier autorisé : même si le service reste techniquement disponible, le SLO est déjà épuisé et la décision doit être prise avant la fin de la fenêtre. Le calcul ne remplace pas le jugement : un incident de sécurité, une perte d'ordre ou une exposition non maîtrisée déclenche le kill switch ou le rollback indépendamment du budget d'erreur. À l'inverse, une dérive lente du p99 peut consommer le budget sans erreur applicative et doit être détectée par les alertes de latence.

### Simulation d'incident et critères de sortie

Une validation de runbook se fait par **simulation** : un binôme joue l'incident, un autre observe sans aider. Scénarios recommandés : perte du grandmaster PTP, saturation d'un cœur par les IRQ, rafale de market data avec drops, perte de session FIX, basculement de switch, disque de capture plein, secret expiré, et compromission suspectée d'un hôte. Pour chaque scénario, mesurez le temps de détection, le temps de qualification, le temps d'action, le temps de retour à la normale et le nombre d'étapes non documentées ou ambiguës. Le critère de sortie n'est pas « l'incident est résolu » mais « l'opérateur a trouvé la procédure, l'a exécutée sans improvisation dangereuse, a vérifié le résultat et a mis à jour le runbook ».

Après la simulation, mettez à jour les fiches de décision, les seuils, les commandes et les contacts. Consignez les écarts entre la procédure et la réalité : ce sont les meilleurs indicateurs de fragilité. Si un scénario échoue, ne déployez pas la fonctionnalité concernée sans plan de compensation testé. La simulation doit être répétée après tout changement majeur de topologie, de version ou d'organisation d'astreinte.

### Lecture pas à pas de l'atelier 10 et des décisions

| Étape / calcul | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| Revue des livrables | Vérifie la présence du dossier, des budgets, du runbook, des preuves et de l'ADR | Un dossier complet et versionné | Un document sans date, sans propriétaire ou sans schéma à jour |
| Script d'acceptation | Évalue les huit preuves (latence, drops, PTP, bascule, rollback, sécurité...) | Huit `OK` et `verdict=PRET` sur le jeu fourni | Un script vert ne remplace pas une revue humaine ni une preuve réelle |
| `burn_rate` | Compare la consommation du budget d'erreur au rythme attendu | Burn rate > 1 : dégradation plus vite que prévu | Calculer sur une fenêtre trop courte ou sans tenir compte de la saisonnalité |
| Budget restant / décision | Projette la fin de période et décide de geler ou poursuivre | Décision argumentée et horodatée | Décider sans responsable ni critère de reprise |
| Simulation d'incident | Déroule alerte, diagnostic, bascule/rollback, communication | Chronologie, décision, temps de rétablissement | Improviser un chemin ou un ordre de commandes non testé |
| Calcul du rollback | Vérifie que le retour arrière tient dans le RTO et sans perte inacceptable | Procédure et durée mesurées | Rollback jamais exécuté ou dépendant d'un composant déployé par la nouvelle version |
| Critères de sortie | Définit ce qui autorise l'arrêt de l'incident | Métriques revenues dans le SLO, files stables, données réconciliées | Déclarer la fin dès que la métrique remonte, sans vérifier les données |
| Go/no-go | Synthèse des preuves et des risques résiduels | Décision tracée avec conditions | Lancer sur pression commerciale sans preuve de rollback |

L'atelier final doit produire un dossier relisible dans six mois : schéma, flux, hypothèses, métriques, seuils, procédures et résultats. Pour chaque décision, demandez « quelle preuve nous ferait changer d'avis ? ». Si la réponse manque, l'ADR n'est pas terminé.

### Dépannage

- **Runbook incomplet** : simulez un incident avec une personne qui ne connaît pas le projet ; notez chaque blocage.
- **Basculement non concluant** : vérifiez les timeouts, l'état des sessions, le hash de bonding et la convergence du réseau.
- **Métriques absentes** : ajoutez-les avant la production ; une preuve non mesurée n'existe pas.

## 10.3 Quiz

1. Quels éléments sont indispensables dans un runbook ?
2. Pourquoi le rollback doit-il être testé avant la production ?
3. Quelles preuves d'acceptation sont mesurables ?
4. Comment documenter les risques résiduels ?
5. Que faire si une preuve est manquante mais la pression de mise en production est forte ?
6. Quels rôles faut-il définir avant un incident et qui décide du rollback ?
7. Quelle différence entre SLI, SLO, budget d'erreur et burn rate ?
8. Pourquoi un rollback de code peut-il échouer après une migration de données ?
9. Que doit contenir un post-mortem sans blâme et comment suivre les actions ?
10. Quels postes de coût caché négligez-vous habituellement dans un projet faible latence ?

> **À retenir**
> Un système faible latence est **conçu, mesuré, exploité et réversible**. Le dossier de conception, le runbook, les preuves d'acceptation et le rollback font partie du livrable, pas de la décoration.

# Examen final : Low-Latency Networking & Kernel Bypass

**Durée conseillée** : 2 h · **Sans documents** pour la partie 1, **avec documents et calculatrice** pour les parties 2 et 3. Les corrigés détaillés sont en **annexe E**.

**Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif est de démontrer un raisonnement rigoureux : hypothèse, mesure, interprétation, décision, limites.

## Barème détaillé et gestion du temps

La durée de 2 heures et le total de 100 points sont inchangés. Répartissez le temps ainsi : partie 1 environ 30 minutes (3 minutes par question), partie 2 environ 35 minutes, partie 3 environ 50 minutes, relecture 5 minutes. Une réponse de partie 1 doit tenir en 3 à 6 lignes : le correcteur évalue la précision des mécanismes et la mention des limites, pas la longueur.

| Partie | Question | Points | Attendu principal | Temps indicatif |
|---|---|---|---|---|
| 1 | Q1–Q5 | 15 | Queue, RSS/RPS/RFS/XPS, coalescing, buffer, bypass | 15 min |
| 1 | Q6–Q10 | 15 | Timestamping, horloge, capture, gaps, redondance | 15 min |
| 2 | 2.1.1 | 4 | BDP, paquets en vol, buffer initial | 4 min |
| 2 | 2.1.2 | 4 | Marge relative, insuffisance en rafale | 3 min |
| 2 | 2.1.3 | 4 | Bufferbloat, expérience A/B | 4 min |
| 2 | 2.2.1 | 3 | Capacité théorique par cœur | 2 min |
| 2 | 2.2.2 | 4 | Nombre de cœurs et marge | 3 min |
| 2 | 2.2.3 | 3 | Écarts capacité réelle | 3 min |
| 2 | 2.3.1 | 3 | Moyenne, max absolu, dérive ppm | 4 min |
| 2 | 2.3.2 | 3 | Statut et justification | 2 min |
| 2 | 2.3.3 | 2 | Holdover et décision | 3 min |
| 3 | Cas 1 (3 questions) | 20 | Diagnostic, investigation, correction/rollback | 25 min |
| 3 | Cas 2 (4 questions) | 20 | Médiane vs p99, non-fonctionnel, retour, recommandations | 25 min |

## Indications de correction

**Partie 1.** Chaque réponse vaut 3 points : 1 point pour le mécanisme correct, 1 point pour l'application au contexte faible latence, 1 point pour la limite ou le piège. Une réponse qui cite un outil sans expliquer ce qu'il mesure obtient au mieux 2 points. Pour Q5 (AF_XDP/DPDK/RDMA), attendre un tableau comparatif implicite : intégration, observabilité, complexité, sécurité, cas d'usage. Pour Q7, exiger la distinction offset instantané, dérive lente en ppm, jitter rapide. Pour Q9, attendre plusieurs causes hiérarchisées (switch, filtre, buffer, déséquencement, capture) et les vérifications associées, pas une cause unique.

**Partie 2.** Les calculs sont évalués avec une tolérance d'arrondi raisonnable, mais les unités doivent être explicites. Accepter un buffer initial entre 2 × BDP et 4 × BDP si la justification est donnée ; refuser un buffer de 10 × BDP sans analyse. Pour 2.2, accepter 5 cœurs kernel et 1 cœur DPDK comme minimum théorique, mais exiger une marge (au moins un cœur de réserve) et la mention du mode dégradé. Pour 2.3, vérifier la formule de dérive `(offset_final - offset_initial) / durée` en ppm et la conclusion sur le holdover. Une erreur d'unité (µs vs ms, Mpps vs Gbps) coûte 1 point sur la sous-question.

**Partie 3.** Les études de cas sont évaluées sur la démarche, pas sur une réponse unique. Cas 1 : 6 points pour cinq causes plausibles classées avec mécanisme, 7 points pour un plan d'investigation ordonné avec commandes, précautions et mesures, 7 points pour une correction à court et moyen terme avec risque, test et rollback. Cas 2 : 5 points pour l'explication médiane/p99, 5 points pour les facteurs non fonctionnels classés, 5 points pour un plan de retour testé, 5 points pour des recommandations concrètes. Une réponse qui propose de désactiver une protection de sécurité sans analyse de risque documentée ne peut pas obtenir la note maximale du critère sécurité.

## Questions de synthèse (entraînement)

Ces questions ne modifient ni le format ni le barème ; elles servent à préparer les études de cas et peuvent être traitées oralement ou en 10 minutes écrites.

1. Un flux multicast montre 2 % de gaps corrélés aux heures de pointe, sans drop NIC. Rédigez un arbre de diagnostic en trois niveaux et indiquez la métrique qui permet de trancher entre switch, hôte et application.
2. Vous devez migrer une passerelle d'ordres vers un bypass kernel. Proposez trois étapes de validation, deux critères d'arrêt et un plan de rollback.
3. Un p99 se dégrade après activation de mTLS. Quelles mesures distinguez un coût de handshake d'un coût de chiffrement par paquet ou d'un problème de session ?
4. Comment prouverez-vous qu'une capture réseau n'a pas faussé le diagnostic de latence ? Décrivez l'expérience témoin et les résultats attendus.
5. Un comité demande de supprimer la redondance PTP pour réduire les coûts. Quels arguments chiffrés et quelles alternatives présentez-vous ?
6. Un incident a duré 40 minutes : l'alerte s'est déclenchée à la 30e minute, le runbook ne couvrait pas le cas, le rollback a échoué. Proposez un post-mortem en cinq actions vérifiables.

## Cas supplémentaires

Des variantes d'étude de cas (perte de secrets, capture qui sature le disque, panne de grandmaster PTP, saturation d'un switch) sont proposées en annexe E avec des éléments de corrigé. Elles sont destinées à l'entraînement et ne changent pas le barème de l'examen.

## Partie 1 : Questions de compréhension (30 points)

Répondez en 3 à 6 lignes par question, en justifiant.

1. **(3 pts)** Pourquoi un système à 50 µs de moyenne et 5 ms au p99 est-il inadapté à un flux d'ordres ? Quelles métriques complémentaires suivez-vous ?
2. **(3 pts)** Expliquez la différence entre RSS, RPS, RFS et XPS. Dans quel cas chacun est-il utile ?
3. **(3 pts)** Pourquoi le coalescing NIC peut-il améliorer le débit et dégrader le p99 ? Comment mesurez-vous le compromis ?
4. **(3 pts)** Un buffer socket est augmenté et le p99 se dégrade. Expliquez le mécanisme et proposez deux mesures de diagnostic.
5. **(3 pts)** Comparez AF_XDP, DPDK et RDMA sur la latence, la complexité et l'observabilité.
6. **(3 pts)** Pourquoi le timestamping matériel est-il préférable au timestamping logiciel pour mesurer une latence d'ingestion ? Quelles conditions doivent être remplies ?
7. **(3 pts)** Quelle différence entre offset, dérive et jitter d'horloge ? Comment chacune se manifeste-t-elle dans les mesures ?
8. **(3 pts)** Pourquoi une capture `tcpdump` permanente est-elle dangereuse sur un serveur de trading ? Proposez une alternative.
9. **(3 pts)** Un flux multicast saute des numéros de séquence sans drop NIC visible. Quelles causes possibles et quelles vérifications ?
10. **(3 pts)** Pourquoi un basculement actif/passif non testé ne constitue-t-il pas une redondance fiable ? Citez trois éléments à vérifier.

## Partie 2 : Analyse et calcul (30 points)

### Exercice 2.1 : Budget et BDP (12 points)

Un flux traverse un lien 10 Gbit/s avec un RTT de 120 µs. Le budget de bout en bout est de 1 500 µs. Les mesures donnent un p50 de 780 µs et un p99 de 1 420 µs.

1. **(4 pts)** Calculez le BDP en octets et le nombre de paquets de 1 500 octets en vol. Quel buffer socket de départ proposez-vous ?
2. **(4 pts)** Le p99 est sous le budget de 80 µs. Quelle marge relative cela représente-t-il ? Pourquoi cette marge peut-elle être insuffisante en cas de rafale ?
3. **(4 pts)** Le buffer est porté à 10 × BDP et le p99 passe à 2 ms. Proposez une explication et une expérience pour la vérifier.

### Exercice 2.2 : Capacité poll-mode (10 points)

Un serveur dispose de 8 cœurs à 3,2 GHz. Un profil DPDK consomme 180 cycles par paquet ; un profil kernel en consomme 1 200. Le trafic cible est de 12 Mpps.

1. **(3 pts)** Calculez la capacité théorique par cœur pour chaque profil.
2. **(4 pts)** Combien de cœurs faut-il pour le trafic cible dans chaque cas ? Quelle marge gardez-vous ?
3. **(3 pts)** Citez trois raisons pour lesquelles la capacité réelle peut être inférieure au calcul.

### Exercice 2.3 : Horloges (8 points)

Une série d'offsets PTP (en µs) est relevée sur 60 s : `[10, 8, 6, 4, 2, 0, -2, -4]`. Le seuil d'alerte est de 1 ppm et l'offset maximal admissible est de 50 µs.

1. **(3 pts)** Calculez l'offset moyen, l'offset absolu maximal et la dérive en ppm.
2. **(3 pts)** Le statut doit-il être OK ou ALERTE ? Justifiez.
3. **(2 pts)** Que se passe-t-il si le grandmaster disparaît pendant 10 minutes ? Quel comportement recommandez-vous ?

## Partie 3 : Études de cas (40 points)

### Cas 1 : La passerelle qui « perd des ticks » (20 points)

Une passerelle de market data reçoit un flux multicast. Les compteurs NIC ne montrent aucun drop, mais l'application détecte des gaps de séquence de plus en plus fréquents aux heures de pointe. Le CPU total est à 55 %, mais un cœur est à 100 % et les IRQ de la NIC sont concentrées sur ce cœur. Le p99 de traitement passe de 80 µs à 1,8 ms. Une capture permanente tourne sur le serveur. Le buffer socket a été augmenté récemment.

**Questions** :

1. **(6 pts)** Identifiez au moins cinq causes plausibles et classez-les.
2. **(7 pts)** Proposez un plan d'investigation avec les commandes et les précautions.
3. **(7 pts)** Proposez un plan de correction à court et moyen terme, avec les risques et le rollback.

### Cas 2 : Le bypass qui coûte plus qu'il ne rapporte (20 points)

Une équipe migre un service de market data vers DPDK pour gagner 30 µs. Après migration, la latence médiane baisse, mais le p99 se dégrade, l'observabilité devient difficile, l'équipe ne peut plus utiliser `tcpdump`, et une faille de sécurité est détectée dans un pilote. La direction demande de revenir en arrière mais le rollback n'a jamais été testé.

**Questions** :

1. **(5 pts)** Pourquoi la médiane peut-elle s'améliorer alors que le p99 se dégrade ?
2. **(5 pts)** Quels facteurs non fonctionnels ont été négligés ? Classez-les par impact.
3. **(5 pts)** Proposez un plan de retour arrière et de validation.
4. **(5 pts)** Rédigez cinq recommandations pour un futur projet de bypass.

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Diagnostic | Affirmations sans mécanisme | Mécanismes corrects, hypothèses claires | Hiérarchise, relie les couches, identifie les limites |
| Mesure | Aucune métrique ou métrique inadaptée | Métriques pertinentes, protocole simple | Protocole contrôlé, queues, biais, coût de l'outil |
| Correction | Solution unique non justifiée | Plusieurs options, arbitrages | Décision argumentée, risque, réversibilité, prévention |
| Sécurité | Ignorée | Mentionnée | Intégrée aux arbitrages, pas de raccourci dangereux |
| Communication | Confus | Claire | Synthétique, priorisée, actionnable |

> **Consigne de correction** : toute réponse qui propose une optimisation sans mesure, ou qui désactive une protection de sécurité sans analyse de risque documentée, ne peut pas obtenir la note maximale sur le critère concerné.

# Annexe A : Glossaire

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

# Annexe B : Checklists et modèles

## B.1 Audit d'un serveur réseau à faible latence

**Matériel et firmware**

- [ ] Modèle CPU, sockets, cœurs/threads, SMT, microcode, topologie NUMA.
- [ ] NIC : modèle, firmware, pilote, génération PCIe, slot, nœud NUMA.
- [ ] Mémoire : canaux peuplés, vitesse, ECC, quantité, alignement.
- [ ] BIOS/UEFI : profil performance, C-states, turbo, VT-d/IOMMU, Secure Boot.
- [ ] Switches : modèle, firmware, buffers, QoS, PTP transparent clock.
- [ ] Alimentation et refroidissement : redondance, température, throttling.

**Noyau et réseau**

- [ ] `/proc/cmdline` : `isolcpus`, `nohz_full`, `rcu_nocbs`, `irqaffinity`, `intel_pstate`.
- [ ] Governor, EPP, fréquence observée sous charge, C-states.
- [ ] Affinité des IRQ NIC, stockage, timers ; `irqbalance` maîtrisé.
- [ ] Rings RX/TX, drops, erreurs, pause frames, coalescing.
- [ ] RSS/RPS/RFS/XPS, nombre de queues, répartition par cœur.
- [ ] `tcp_rmem`/`tcp_wmem`, `rmem_max`, `wmem_max`, BDP, retransmissions.
- [ ] Hugepages, THP, `mlock`, swap, `numa_balancing`.
- [ ] Horloge : PTP/NTP, sources, offset, dérive, timestamping NIC.

**Application**

- [ ] Threads épinglés, priorités, ordonnancement, mémoire verrouillée.
- [ ] Buffers pré-alloués, placement NUMA, absence d'allocation dans le hot path.
- [ ] Files bornées, backpressure, gestion des gaps et des erreurs.
- [ ] Options socket critiques, horodatage, pacing, journalisation asynchrone.
- [ ] Métriques exposées, seuils, captures déclenchées, kill switch.
- [ ] Version du binaire et de la configuration, procédure de rollback.

## B.2 Checklist de déploiement

- [ ] Binaire reproductible, empreinte publiée, dépendances vérifiées.
- [ ] Configuration versionnée et validée sur un environnement de référence.
- [ ] Firmware et BIOS identiques à la référence testée, ou écart documenté.
- [ ] NIC, queues, IRQ, NUMA, hugepages et horloge vérifiés après démarrage.
- [ ] Supervision branchée : latence, drops, offsets, files, sessions, erreurs.
- [ ] Test de charge courte et test de basculement avant ouverture.
- [ ] Rollback prêt et testé : version précédente, configuration, données.
- [ ] Fenêtre, communication, responsabilités et critères d'arrêt définis.

## B.3 Runbook d'incident « latence réseau »

1. **Qualifier** : depuis quand, quel flux, quel percentile, quel impact, quels changements récents.
2. **Sécuriser** : kill switch si nécessaire, préserver les journaux, éviter les captures lourdes non bornées.
3. **Collecter** : compteurs NIC/kernel, `ss -ti`, `/proc/interrupts`, `perf stat` court, offset PTP, état des switches.
4. **Localiser** : réseau, NIC/PCIe, IRQ/ordonnanceur, mémoire/NUMA, application, horloge, mesure biaisée.
5. **Tester une hypothèse** : un changement à la fois, comparer à une baseline, mesurer le p99 et les drops.
6. **Corriger ou mitiger** : rollback, ajustement de configuration, redémarrage contrôlé, routage de secours.
7. **Clore** : cause racine, chronologie, impact, actions, prévention, mise à jour du runbook.

## B.4 Modèle de rapport de mesure

```text
Titre :
Date / auteur / commit :
Question :
Hypothèse :

Environnement
- CPU, microcode, BIOS, noyau, NIC, firmware, pilote
- Topologie NUMA, SMT, PCIe, switches
- Configuration : isolcpus, nohz_full, IRQ, rings, coalescing, PTP

Charge
- Type de trafic, taille des messages, débit moyen/pointe, rafales
- Durée, warm-up, nombre de runs, générateur

Protocole
- Points de mesure, horloge, timestamping, ordre des variantes
- Outils et surcoût estimé

Résultats
- p50, p95, p99, p999, max par étage et de bout en bout
- Débit, drops, retransmissions, occupation des files
- CPU, fréquence, température, offsets PTP

Interprétation
- Gain/perte, variance run-to-run, limites, risques
- Décision et prochaine expérience
```

## B.5 Checklist sécurité et isolation

- [ ] Modèle de menace à jour : actifs, acteurs, frontières, risques résiduels acceptés.
- [ ] Comptes dédiés, capabilities minimales, `NoNewPrivileges`, `ProtectSystem`, `ProtectHome`.
- [ ] Profil seccomp/AppArmor testé au démarrage, sous charge et pendant la rotation des logs.
- [ ] IOMMU activé et vérifié, groupes VFIO cohérents, accès DMA documenté.
- [ ] Plan data et management séparés (VLAN/VRF ou physique), deny par défaut, trafic sortant filtré.
- [ ] Secrets dans un coffre/KMS, jamais dans l'environnement, les arguments ou les logs ; rotation testée.
- [ ] Sessions authentifiées, mTLS ou réseau dédié, certificats renouvelables, révocation testée.
- [ ] Journal d'audit asynchrone borné, horodaté, protégé en écriture, rétention définie.
- [ ] Dépendances et firmware épinglés, SBOM, signatures, build reproductible, CI isolé.
- [ ] Kill switch indépendant, testé hors production, délai de déclenchement mesuré et documenté.
- [ ] Limites de débit, tailles maximales de message, timeouts, files bornées, mode dégradé.
- [ ] Procédure d'incident sécurité : contenir, préserver les preuves, révoquer, rétablir, post-mortem.

## B.6 Checklist capacité et benchmark

- [ ] Question et critères d'acceptation écrits avant le test.
- [ ] Charge ouverte ou fermée choisie et justifiée ; coordinated omission corrigée si la charge est ouverte.
- [ ] Générateur dimensionné, épinglé, horloge synchronisée, débit d'émission vérifié.
- [ ] Warmup, durée, nombre de runs, ordre des variantes et périodes de repos définis.
- [ ] Config complète versionnée : code, kernel, firmware, BIOS, NIC, pilotes, sysctl, topology.
- [ ] Mesures par étage et par cœur/queue, pas seulement de bout en bout.
- [ ] Percentiles p50/p95/p99/p999, max, taux de dépassement, nombre d'échantillons publiés.
- [ ] Drops NIC/kernel/socket/app, retransmissions, files, CPU, fréquence, mémoire, offset PTP.
- [ ] Validation statistique : variance run-to-run, intervalle de confiance, outliers expliqués.
- [ ] Test de saturation avec paliers, critères d'arrêt automatiques, retour à la baseline vérifié.
- [ ] Soak test de durée suffisante : fuites, descripteurs, logs, température, dérive d'horloge.
- [ ] Mode dégradé testé (perte d'un pair/lien) et capacité restante mesurée.
- [ ] Rapport archivé avec limites, risques et décision de capacité sûre.

## B.7 Checklist capture et diagnostic

- [ ] Question de diagnostic formulée et hypothèse à tester écrite.
- [ ] Capture déclenchée, filtrée au plus tôt, snaplen adapté, durée et taille bornées.
- [ ] Disque dédié, espace libre surveillé, arrêt automatique en cas de saturation.
- [ ] Source de timestamp vérifiée (`ethtool -T`, options de capture, domaine PTP).
- [ ] Données sensibles identifiées : chiffrement, accès, rétention, suppression planifiée.
- [ ] Compteurs NIC/kernel/socket collectés avant et pendant la capture.
- [ ] Expérience témoin avec et sans instrumentation pour mesurer le surcoût.
- [ ] Analyse séparée des drops, retards, pertes et attentes applicatives.
- [ ] Chronologie et conclusion consignées avec les commandes exactes.

## B.8 Checklist go-live et migration

- [ ] Dossier de conception et ADR à jour, revue de conception signée.
- [ ] Preuves d'acceptation complètes : p99, drops, PTP, basculement, rollback, sécurité, runbook.
- [ ] Runbook testé par une personne non auteur ; contacts et escalade à jour.
- [ ] Plan de migration par phases avec critères de passage et de rollback par phase.
- [ ] Capacité de la phase suivante vérifiée ; mode dégradé et capacité restante connus.
- [ ] Fenêtre de changement, communication, rôles et critères d'arrêt définis.
- [ ] Sauvegarde/export de la configuration précédente et procédure de restauration testée.
- [ ] Supervision et alertes actives avant l'ouverture du trafic.
- [ ] Réconciliation des ordres et des positions prévue pendant et après la bascule.
- [ ] Revue post-mise en production planifiée (J+1, J+7) avec métriques de stabilité.

## B.9 Matrice de diagnostic rapide

| Symptôme | Hypothèses prioritaires | Vérifications immédiates | Action de stabilisation |
|---|---|---|---|
| p99 ↑, p50 stable | Queue, coalescing, réveil, verrou, GC | Profondeur de file, `perf sched`, coalescing, logs | Réduire charge ou basculer, ne pas redémarrer |
| Gaps de séquence | Perte switch/multicast, filtre, buffer app | `ethtool -S`, compteurs switch, séquences, `ss` | Activer récupération/snapshot, isoler le flux |
| Drops NIC | Ring trop petit, rafale, pause, NAPI | `ethtool -g`, `softnet_stat`, IRQ, pause | Répartir les flux, ajuster ring/budget, vérifier switch |
| CPU 100 % sur un cœur | IRQ concentrées, RSS, capture, supervision | `/proc/interrupts`, `mpstat -P ALL`, `ps` | Déplacer IRQ/capture, isoler les cœurs |
| Retards périodiques | Timer, GC, log, collecte, snapshot | Périodicité, traces, `perf`, journaux | Désactiver la tâche périodique ou la déporter |
| Offset PTP élevé | Grandmaster, holdover, réseau, charge | `pmc`, `chronyc`, logs PTP | Basculer source, passer en holdover, suspendre décisions |
| Session FIX interrompue | Réseau, timeout, mTLS, exchange | `ss -ti`, logs session, handshake | Rétablir session, vérifier ordres en vol |
| Latence qui monte avec la charge | Bufferbloat, file non bornée | Buffers, queue, BDP, RTT | Réduire buffer, activer backpressure |

## B.10 Modèle de post-mortem

```text
Titre / date / sévérité / incident commander :
Résumé en 5 lignes :
Impact : durée, flux, ordres, données, conformité, clients :
Détection : quand, par quel signal, délai de qualification :
Chronologie horodatée (détection, décisions, actions, communications, retour) :
Cause déclenchante :
Facteurs contributifs (technique, processus, organisation, outillage) :
Ce qui a fonctionné :
Ce qui a manqué :
Actions : description, propriétaire, échéance, test de vérification :
Risques résiduels et suivi :
```

Un post-mortem doit être relu par les participants et par une personne extérieure au projet. Les actions sont suivies dans un registre unique avec un statut ; une action non testée n'est pas close. Liez chaque action à une modification du runbook, de la conception, des tests ou de la supervision.

# Annexe C : Bibliographie et sources

## Documents techniques

- Documentation du noyau Linux, section networking : `https://docs.kernel.org/networking/`.
- AF_XDP : `https://docs.kernel.org/networking/af_xdp.html`.
- DPDK, documentation et guides : `https://doc.dpdk.org/`.
- `linuxptp` et PTP : `https://linuxptp.sourceforge.net/`.
- eBPF et XDP : `https://docs.ebpf.io/` et `https://www.iovisor.org/technology/xdp`.
- `ethtool`, `iproute2`, `perf` : pages de manuel et documentation des projets.
- FIX Trading Community : `https://www.fixtrading.org/`.
- IEEE 1588 (PTP) : norme et documentation IEEE.
- Prometheus et OpenTelemetry : `https://prometheus.io/docs/` et `https://opentelemetry.io/docs/`.
- Cloudflare, « The quantum of latency » et articles sur la queue ; Netflix Tech Blog sur la tail latency.
- *Linux Network Performance Ultimate Guide* : `https://ntk148v.github.io/posts/linux-network-performance-ultimate-guide/` (synthèse des paramètres réseau Linux, reprise de `https://github.com/leandromoreira/linux-network-performance-parameters/`).
- PackageCloud, « Monitoring and Tuning the Linux Networking Stack: Receiving/Sending Data ».
- Cloudflare, « How to achieve low latency with 10Gbps Ethernet » et « How to receive a million packets per second ».

## Livres

- Brendan Gregg, *Systems Performance: Enterprise and the Cloud*, 2e édition.
- Brendan Gregg, *BPF Performance Tools*.
- W. Richard Stevens, *UNIX Network Programming, Volume 1*.
- Andrew S. Tanenbaum et David J. Wetherall, *Computer Networks*.
- Raj Jain, *The Art of Computer Systems Performance Analysis*.
- Gil Tene, travaux et conférences sur la mesure de latence et la coordinated omission.
- Martin Thompson, articles sur la faible latence et les files concurrentes.

## Outils à installer dans un laboratoire

```bash
sudo apt install ethtool iproute2 tcpdump tshark linux-tools-common \
  linux-tools-generic bpftrace trace-cmd numactl hwloc linuxptp
```

Pour DPDK, AF_XDP et RDMA, suivez les guides officiels et vérifiez la compatibilité de la NIC, du firmware et du noyau. Ne testez jamais un bypass ou un changement de pilote sur une machine de production sans console et rollback.

## Pour aller plus loin

- Lire les compteurs et les traces avant d'optimiser.
- Reproduire les benchmarks avec le même matériel, le même noyau et la même charge.
- Étudier les post-mortems publics d'incidents réseau et de trading.
- Comparer les architectures kernel, AF_XDP, DPDK et RDMA sur un cas réel, avec un budget de latence et des critères de sécurité.

## Normes, RFC et référentiels

- IEEE 1588 (PTP), IEEE 802.1Q (VLAN, PFC/TSN selon amendements), IEEE 802.3 (Ethernet, pause, ECN).
- RFC 791/2460 (IP), RFC 768/9293 (UDP/TCP), RFC 2018 (SACK), RFC 3168 (ECN), RFC 8200 (IPv6).
- RFC 2328/4271 (OSPF/BGP), RFC 3376/4607/7761 (IGMPv3, SSM, PIM), RFC 5880 (BFD).
- FIX Trading Community : spécifications FIX, FIXT, sessions et règles de test.
- NIST SP 800-207 (zero trust), NIST SP 800-53/800-171 (contrôles), CIS Benchmarks Linux, OWASP ASVS pour les services exposés.
- Bonnes pratiques SBOM et supply chain : SP 800-218 (SSDF), SLSA, signatures d'artefacts et vérification au déploiement.

## Sources opérationnelles à consulter

- Post-mortems publics d'incidents réseau, cloud et places de marché : analyser la chronologie, la détection et les actions correctives, pas seulement la cause.
- Documentation des constructeurs NIC et switches pour les compteurs, le timestamping, les rings, le PFC/ECN et les limites de tables.
- Guides de benchmarking et de statistiques : intervalles de confiance, bootstrap, taille d'échantillon pour les queues de distribution.
- Référentiels internes : catalogue de services, fiches de décision, ADR, runbooks et registre des risques résiduels.

# Annexe D : Aide-mémoire commandes et code

## D.1 Inventaire réseau

```bash
ip -br link
ip -br addr
ip -s link show eth0
ethtool -i eth0
ethtool -g eth0
ethtool -c eth0
ethtool -l eth0
ethtool -S eth0
ethtool -T eth0
cat /sys/class/net/eth0/device/numa_node
cat /proc/interrupts | grep eth0
ls /sys/class/net/eth0/queues/
cat /proc/net/softnet_stat
cat /proc/net/sockstat
ss -tm
tc qdisc show dev eth0
tc -s qdisc show dev eth0
```

## D.2 Diagnostic et performance

```bash
ss -ti
nstat -az
tcpdump -i eth0 -nn -tttt -c 500 'udp port 12345'
tshark -i eth0 -f 'tcp port 4001' -T fields -e frame.time_epoch -e tcp.seq
perf stat -a -- sleep 5
perf top
perf record -g -p <pid> -- sleep 10
bpftrace -e 'tracepoint:syscalls:sys_enter_recvfrom { @[pid] = count(); }'
trace-cmd record -p function_graph -l tcp_recvmsg -- sleep 5
```

## D.3 Horloge et PTP

```bash
timedatectl
chronyc tracking
chronyc sources -v
pmc -u -b 0 'GET TIME_STATUS_NP'
ptp4l -i eth0 -m -s
phc2sys -s eth0 -c CLOCK_REALTIME -m
```

## D.4 Calculs utiles en Python

```python
from __future__ import annotations

import math


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]


def bdp_bytes(bandwidth_gbps: float, rtt_us: float) -> int:
    return int(bandwidth_gbps * 1_000_000_000 / 8 * rtt_us / 1_000_000)


def wait_p99_us(service_us: float, rho: float) -> float:
    mu = 1_000_000 / service_us
    return math.log(100 * rho) / (mu - rho * mu) * 1_000_000


print(percentile([10, 20, 30, 40], 95))
print(bdp_bytes(10, 80))
print(round(wait_p99_us(6, 0.8), 1))
```

## D.5 Réglages à vérifier avant de changer

- `net.core.rmem_max`, `net.core.wmem_max`, `net.ipv4.tcp_rmem`, `net.ipv4.tcp_wmem`, `tcp_moderate_rcvbuf`.
- `net.core.netdev_max_backlog`, `net.core.netdev_budget`, `net.core.netdev_budget_usecs`, `net.core.dev_weight`.
- `net.ipv4.tcp_congestion_control`, `net.ipv4.tcp_no_metrics_save`, `net.ipv4.tcp_slow_start_after_idle`.
- `net.core.default_qdisc`, `txqueuelen`, qdisc racine et ingress de chaque interface.
- `net.core.rps_sock_flow_entries`, `rps_flow_cnt`, `rps_cpus`, `xps_cpus`.
- Affinité des IRQ, `irqbalance`, `isolcpus`, `nohz_full`, `rcu_nocbs`.
- Rings NIC, coalescing, RSS, RPS/RFS/XPS.
- Hugepages, THP, `mlock`, `swappiness`, `numa_balancing`.

## D.6 Squelette d'un audit reproductible

```text
1. Relever la configuration (uname, ethtool, sysctl, /proc/cmdline, firmware).
2. Mesurer une baseline pendant une durée définie, sans capture lourde.
3. Formuler une hypothèse unique et la tester sur une machine de référence.
4. Comparer p50/p99/p999, drops, CPU, fréquence, horloge, variance.
5. Documenter le changement, le résultat, les limites et le rollback.
6. Mettre à jour le runbook et les seuils d'alerte.
```

## D.7 Cœurs, IRQ, NUMA et ordonnancement

```bash
lscpu -e
lscpu | grep -E 'NUMA|Thread|Core|Socket'
numactl --hardware
cat /proc/cmdline
grep -E 'isolcpus|nohz_full|rcu_nocbs|intel_pstate' /proc/cmdline
cat /sys/devices/system/cpu/isolated
cat /sys/devices/system/cpu/nohz_full
ps -eLo pid,tid,psr,cls,rtprio,comm | grep -E '<app>|<irq>'
mpstat -P ALL 1
watch -n 1 cat /proc/interrupts
ethtool -l eth0
ethtool -x eth0
ethtool -X eth0 equal 4
ethtool -L eth0 combined 4
taskset -pc <pid>
chrt -p <pid>
numactl --cpunodebind=0 --membind=0 <commande>
```

Vérifiez la topologie avant de fixer les affinités : un cœur logique SMT ne doit pas être utilisé comme cœur dédié si le sibling travaille. Après changement d'affinité, mesurez les IRQ par cœur (`/proc/interrupts`), les drops et le p99 à charge égale. Ne modifiez pas `isolcpus`/`nohz_full` à chaud : planifiez un redémarrage et vérifiez que le système reste joignable et supervisé.

## D.8 Capture bornée et diagnostic approfondi

```bash
tcpdump -D
ip -s link show eth0
ethtool -S eth0 | grep -E 'drop|err|buffer|pause|discard'
ethtool -g eth0
ethtool -c eth0
ethtool -T eth0
ss -tin
cat /proc/net/softnet_stat
cat /proc/net/snmp
perf stat -e cycles,instructions,cache-misses,context-switches,cpu-migrations -p <pid> -- sleep 5
perf record -F 99 -g -p <pid> -- sleep 10
perf sched latency
bpftrace -e 'tracepoint:irq:softirq_entry { @[args->vec] = count(); }'
bpftrace -e 'kprobe:tcp_rcv_established { @[comm] = count(); }'
trace-cmd record -p function -l tcp_recvmsg -- sleep 5
```

Capture bornée avec filtre et rotation (adapter le débit et le disque) :

```text
tcpdump -i eth0 -nn -tttt -s 128 -B 131072 -C 100 -W 3 -G 60 \
  -w /data/captures/diag_%Y%m%d_%H%M%S.pcap \
  'host 10.20.0.5 and (udp port 12345 or tcp port 4001)'
```

Avant de lancer : vérifier l'espace libre, le disque dédié, le filtre, la durée, la source de timestamp et l'habilitation. Pendant : surveiller le taux d'écriture, les drops de capture et le CPU. Après : arrêter, chiffrer/limiter l'accès, analyser avec `tshark` sur des champs ciblés, puis supprimer selon la rétention. Pour un diagnostic de gaps, extraire les numéros de séquence et les timestamps plutôt que la charge utile complète.

## D.9 Vérifier le durcissement et l'isolation

```bash
getpcaps <pid>
cat /proc/<pid>/status | grep -E 'Uid|Gid|Cap|Seccomp|NoNewPrivs'
cat /proc/<pid>/attr/current
ls -l /proc/<pid>/fd
tr '\0' '\n' < /proc/<pid>/environ
systemd-analyze security <service>
dmesg | grep -i -E 'iommu|vfio|dmar'
ls /sys/kernel/iommu_groups/
findmnt -t tmpfs,devpts,sysfs,proc
ss -lntup
ip rule show
ip route show table all
nft list ruleset
auditctl -l
ausearch -m avc -ts recent
```

`systemd-analyze security` donne une vue indicative, pas une certification. Vérifiez manuellement que le processus n'a pas accès aux secrets des autres services, qu'il ne peut pas ouvrir de connexions sortantes non prévues, que les refus seccomp/AppArmor sont journalisés et que les volumes montés sont minimaux. Pour un composant VFIO/DPDK, vérifiez le groupe IOMMU, les hugepages, `memlock`, le pilote lié (`vfio-pci`) et l'absence de repli silencieux vers un chemin non isolé.

## D.10 Calculs complémentaires

```python
from __future__ import annotations


def blocking_probability(rho: float, k: int) -> float:
    if abs(rho - 1.0) < 1e-12:
        return 1 / (k + 1)
    return (1 - rho) * rho**k / (1 - rho ** (k + 1))


def drift_ppm(offset_start_us: float, offset_end_us: float, seconds: float) -> float:
    return (offset_end_us - offset_start_us) / seconds


def capture_gbps(pps: float, snaplen: int, overhead: int = 64) -> float:
    return pps * (snaplen + overhead) * 8 / 1_000_000_000


print(f"p_block_r095_k10={blocking_probability(0.95, 10):.4f}")
print(f"drift_ppm={drift_ppm(10.0, -4.0, 60.0):.3f}")
print(f"capture_gbps={capture_gbps(250_000, 128):.3f}")
```

Sortie attendue :

```text
p_block_r095_k10=0.0694
drift_ppm=-0.233
capture_gbps=0.384
```

Les formules sont des ordres de grandeur : la probabilité de blocage suppose Poisson et un service exponentiel ; la dérive en ppm se calcule sur l'évolution de l'offset, pas sur sa valeur absolue ; le débit de capture inclut un en-tête de capture forfaitaire à ajuster selon l'outil et le snaplen.

## D.11 Tuning Linux réseau : lire, régler, vérifier

Cette annexe est un aide-mémoire inspiré des guides de référence sur les paramètres réseau de Linux (voir annexe C). Elle complète les modules 2, 3 et 6 : l'ordre de lecture d'un problème, les paramètres les plus utiles, les commandes pour les appliquer et les pièges qui font perdre du temps.

### D.11.1 Lire l'état avant de régler

| Fichier / outil | Ce qu'il montre | Signature utile |
|---|---|---|
| `/proc/net/softnet_stat` | Une ligne par CPU, colonnes en **hexadécimal** : paquets traités, `dropped` (backlog plein), `time_squeeze` (budget NAPI épuisé), `cpu_collision`, `received_rps`, `flow_limit_count` | `dropped` ou `time_squeeze` qui croissent pendant une rafale |
| `/proc/net/sockstat` | Sockets et mémoire par protocole : `inuse`, `orphan`, `tw`, `alloc`, `mem` (en pages, somme des `sk_buff->truesize`) | `mem` qui grimpe sans hausse de sockets, `orphan`/`tw` anormaux |
| `ss -tm` (`-t` TCP, `-m` mémoire) | Par socket : `skmem:(r,rb,t,tb,f,w,o,bl,d)`, alloué/plafond réception et émission, `w` en attente d'émission, `bl` backlog socket, `d` drops avant démultiplexage | `Recv-Q` qui ne redescend pas, `w` élevé, `d` > 0 |
| `/proc/softirqs` | Compteurs `NET_RX` / `NET_TX` par CPU | Déséquilibre entre cœurs, croissance d'un seul cœur |
| `/proc/interrupts` | IRQ par vecteur MSI-X et par CPU | Toutes les IRQ sur CPU 0, une file qui absorbe tout |
| `ethtool -S <if>` | Compteurs du pilote : ring, drops, pauses, erreurs | `rx_out_of_buffer`, `rx_missed_errors`, `rx_no_buffer_count`, `tx_timeout` |
| `tc -s qdisc show dev <if>` | Discipline, backlogs, drops, overlimits, requeues | `backlog` et `dropped` qui augmentent côté émission |
| `ip -s link show <if>` | Compteurs agrégés RX/TX, erreurs, drops | Écart entre compteurs NIC et compteurs kernel |
| `nstat -az`, `netstat -s` | Compteurs TCP/UDP/IP du noyau | `RcvbufErrors`, `ListenDrops`, `RetransSegs`, `TCPTimeouts` |

Deux réflexes : (1) ce sont des **compteurs croissants**, comparez des deltas sur une durée et corrélés au débit ; (2) un drop peut naître à quatre endroits différents (ring NIC, backlog softnet, file d'émission/qdisc, buffer socket) et les remédiations n'ont rien à voir. Suivez le chemin dans l'ordre : NIC (`ethtool -S`) → NAPI/softnet (`softnet_stat`, `softirqs`) → socket (`sockstat`, `ss -tm`, `nstat`) → application (temps de lecture, files internes).

### D.11.2 Paramètres noyau de réception et de transmission

| Paramètre (`sysctl -n`) | Rôle | Défaut indicatif | Quand y toucher / piège |
|---|---|---|---|
| `net.core.netdev_budget` | Paquets max traités par cycle NAPI/softirq (tous devices) | 300 | À augmenter seulement si `time_squeeze` croît ; un budget trop haut retarde les tâches normales |
| `net.core.netdev_budget_usecs` | Temps max (µs) d'un cycle NAPI | Variable selon noyau/distribution (souvent 2 000 à 8 000) | Même logique que `netdev_budget` ; lire la valeur réelle avec `sysctl -n` |
| `net.core.dev_weight` | Paquets max par appel du poll NAPI, **par CPU** (un paquet GRO compte pour 1) | 64 | Augmenter pour un flux de petits paquets ; plus de temps en softirq par passage |
| `net.core.netdev_max_backlog` | Taille du backlog d'entrée **par CPU** | 1 000 en amont, souvent relevé par la distribution | Drops = colonne 2 de `softnet_stat` ; files plus longues = latence de queue |
| `net.core.rps_sock_flow_entries` | Taille globale de la table RFS (flux → CPU applicatif) | 0 | Nécessite RPS ; dimensionner au nombre de flux actifs (souvent 32 768) |
| `net.core.default_qdisc` | Discipline par défaut des **nouveaux** périphériques | `pfifo_fast` en amont, `fq_codel` sur beaucoup de distributions | Ne remplace pas le qdisc d'une interface déjà en service : utiliser `tc qdisc replace` |
| `net.core.rmem_max` / `wmem_max` | Plafond des buffers socket (hors autotuning TCP) | ~208–256 Ko selon distribution | Nécessaire pour un gros BDP ; trop haut favorise le bufferbloat |
| `net.ipv4.tcp_rmem` / `tcp_wmem` | Triple `min default max` des buffers TCP, autotunés | `tcp_rmem` ~4 Ko / 128 Ko / 6 Mo ; `tcp_wmem` ~4 Ko / 16 Ko / 4 Mo | Cohérent avec le BDP ; `SO_RCVBUF`/`SO_SNDBUF` désactivent l'autotuning de la socket |
| `net.ipv4.tcp_moderate_rcvbuf` | Autotuning de la fenêtre de réception | 1 | Laisser à 1 sauf profil fixe explicitement testé |
| `net.ipv4.tcp_congestion_control` | Algorithme de congestion par défaut | `cubic` (souvent) | `bbr` pour un WAN avec pertes, à valider sous charge ; vérifier aussi `tcp_available_congestion_control` |
| `net.ipv4.tcp_limit_output_bytes` | TSQ : octets d'un socket en attente dans qdisc + driver | ~1 Mo | Baisser pour la latence d'émission (dizaines de Ko), surveiller le débit mono-flux |
| `net.ipv4.tcp_notsent_lowat` / `TCP_NOTSENT_LOWAT` | Octets non envoyés gardés dans la socket | Défaut élevé | Borne la file applicative ; peut bloquer `send()` plus tôt |
| `net.ipv4.tcp_slow_start_after_idle` | Remet `cwnd` à l'état initial après inactivité | 1 | Mettre à 0 pour un flux d'ordres intermittent, après mesure |
| `net.ipv4.tcp_no_metrics_save` | Ne pas réutiliser les métriques des anciennes connexions | 0 | Évite un `cwnd` hérité d'un incident ; coût : réapprentissage |
| `net.core.somaxconn` / `net.ipv4.tcp_max_syn_backlog` | Files d'écoute `accept` / `SYN` | 4096 / 1024 selon noyau | À coupler avec un `accept()` rapide ; `ListenOverflows` dans `nstat -az` |

Appliquez les changements **de façon persistante et versionnée** : un fichier dans `/etc/sysctl.d/99-reseau.conf`, puis `sysctl --system` (ou `sysctl -p fichier`). `sysctl -w` est temporaire et disparaît au redémarrage ; les paramètres par namespace réseau doivent être vérifiés depuis le namespace concerné. Vérifiez toujours la valeur **effective** (`sysctl -n`) et pas seulement le fichier de configuration.

### D.11.3 Réglages par interface : rings, coalescing, IRQ, RPS/RFS/XPS

```bash
# Rings : lire les maxima et l'état courant, puis agrandir (persistance via udev/systemd/networkd)
ethtool -g eth0
ethtool -G eth0 rx 4096 tx 4096

# Interrupt coalescence : lire, désactiver l'adaptatif, réduire la latence
ethtool -c eth0
ethtool -C eth0 adaptive-rx off rx-usecs 0 rx-frames 0

# Canaux et table RSS
ethtool -l eth0
ethtool -L eth0 combined 8
ethtool -x eth0
ethtool -X eth0 equal 8

# Affinité des IRQ (liste décimale de CPU ; smp_affinity est un masque hexadécimal)
grep -E 'eth0|mlx|ixgbe|ice' /proc/interrupts
cat /proc/irq/<N>/smp_affinity_list
echo 8 > /proc/irq/<N>/smp_affinity_list
# irqbalance peut défaire ce placement : l'arrêter ou bannir les IRQ concernées

# RPS (masque de CPU en hexadécimal : 4 = CPU 2), RFS, XPS
echo 4 > /sys/class/net/eth0/queues/rx-0/rps_cpus
echo 1024 > /sys/class/net/eth0/queues/rx-0/rps_flow_cnt
sysctl -w net.core.rps_sock_flow_entries=32768
echo 2 > /sys/class/net/eth0/queues/tx-0/xps_cpus
```

- **Rings** : agrandir surtout si des drops surviennent en rafale alors que le CPU suit ; un ring plus grand absorbe les bursts mais ajoute de la latence de queue.
- **Coalescing** : `rx-usecs 0`/`rx-frames 0` donne la latence minimale mais un maximum d'IRQ ; certains pilotes imposent un minimum ou ignorent certaines valeurs, relisez `ethtool -c` après écriture. Le réglage n'est pas forcément persistant après redémarrage ou rechargement du pilote.
- **IRQ** : une IRQ par file sur un cœur dédié du même nœud NUMA que la NIC ; au-delà de 32 cœurs, `smp_affinity` s'écrit en groupes de 32 bits séparés par des virgules, tandis que `smp_affinity_list` accepte une liste de CPU.
- **RPS/RFS** : RPS est un répartiteur logiciel qui coûte une IPI et un passage de `sk_buff` ; pour la latence, préférez RSS + affinité. RFS ne s'active qu'avec RPS et une table `rps_sock_flow_entries` non nulle ; le total des `rps_flow_cnt` par file doit rester cohérent avec cette table. XPS choisit la file Tx selon le cœur émetteur.

### D.11.4 Files d'attente d'entrée et de sortie : ingress qdisc, txqueuelen, qdisc

```bash
# Ingress : point d'accroche filtrage/policing avant la pile IP (pas une file d'attente)
tc qdisc add dev eth0 handle ffff: ingress
tc filter add dev eth0 parent ffff: protocol ip u32 match u32 0 0 \
  police rate 10gbit burst 100k drop flowid :1
tc -s qdisc show dev eth0 ingress

# Egress : longueur de file et discipline
ip link set dev eth0 txqueuelen 1000
tc qdisc replace dev eth0 root fq_codel
tc -s qdisc show dev eth0
sysctl net.core.default_qdisc
```

- L'**ingress qdisc** ne bufferise pas : elle sert à compter, filtrer, rediriger ou policer tôt. Un dépassement du policeur est un drop volontaire, pas une congestion.
- **`txqueuelen`** borne la file de l'interface ; un qdisc comme `fq_codel` ou `fq` peut avoir ses propres paramètres. Baisser `txqueuelen` réduit la latence de queue mais peut augmenter les drops si l'émetteur n'est pas cadencé (pacing, TSQ).
- **`default_qdisc`** n'agit qu'à la création des périphériques ; pour agir à chaud, `tc qdisc replace`. Vérifiez ce qui est réellement en place avec `tc qdisc show`.
- Pour la latence d'émission, `fq`/`fq_codel` avec pacing ou `etf`/`taprio` (TSN, `SO_TXTIME`) sont plus utiles qu'un gros `pfifo` : ils évitent d'empiler les rafales.

### D.11.5 Du socket à la carte : le spectre du traitement de paquets

| Chemin | Où le paquet est traité | Copie / coût | Dépendances et limites | Usage typique |
|---|---|---|---|---|
| Socket TCP/UDP | Pile noyau complète | Copies et changements de contexte | Rien de particulier | Applications standard, contrôle, management |
| `AF_PACKET` | Socket brute noyau (hooks avant la pile) | Copie par trame | `CAP_NET_RAW`, trafic visible par le noyau | Capture, filtrage, petits moteurs spécialisés |
| `PACKET_MMAP` | Anneau de trames partagé kernel/user | Réduit copies et appels système, mais reste dans le noyau | `AF_PACKET` v3, support pilote, taille de ring | Capture haut débit, `tcpdump`, flux market data |
| XDP | Très tôt dans le pilote (ou generic/offload) | Sans `sk_buff` en mode natif | Programme vérifié, pilote compatible, pas de TCP complet | Filtrage, DDoS, redirection, comptage |
| `AF_XDP` | Socket XDP + `UMEM` | Zero-copy si le pilote le supporte, sinon copie | Support pilote, gestion de l'UMEM, UDP/IP brut | Traitement user-space intégré au kernel |
| PF_RING | Module noyau + anneau partagé, variantes matérielles | Faible copie, polling | Module hors arbre selon version, support pilote/commercial | Capture et moteurs réseau historiques |
| DPDK | Pilote poll-mode entièrement user-space | Aucune copie kernel, CPU dédié à 100 % | NIC supportée, VFIO/IOMMU, tout à réécrire | Traitement à ultra-faible latence et très haut débit |
| RDMA/RoCE | Carte réseau écrit dans la mémoire distante | Contourne la pile des deux côtés | Réseau dédié, PFC/ECN, verbs, exploitation spécifique | Interconnexion HPC/trading à très faible latence |

Ce tableau est un **spectre**, pas un classement : plus on descend, plus on gagne en latence et en débit, plus on perd en simplicité, en observabilité et en sécurité. Le choix se fait par budget de latence et contraintes d'exploitation (module 4).

### D.11.6 Les pièges qui coûtent une session de tuning

- **Régler avant de mesurer** : sans baseline (p99, drops, CPU, débit), aucun changement n'est évaluable. Un `sysctl` appliqué pendant une session de trading n'a pas sa place.
- **Confondre les drops** : ring NIC (`ethtool -S`), backlog softnet (`softnet_stat` colonne 2), qdisc (`tc -s qdisc`), buffer socket (`sockstat`/`ss -tm`, `RcvbufErrors`) sont quatre problèmes distincts.
- **Lire des compteurs non normalisés** : `softnet_stat` est en hexadécimal, `sockstat mem` en pages, `skmem` en octets ; comparez des deltas au débit, pas une photo isolée.
- **Oublier la persistance** : `sysctl -w`, `ethtool -C/-G/-L`, `ip link set txqueuelen` et les réglages sysfs sont perdus au reboot ou au rechargement du pilote s'ils ne sont pas gérés par systemd/networkd/udev/init.
- **Empiler RPS/RFS par-dessus RSS** : coût d'IPI et de migration de `sk_buff` ; utile pour le débit multi-flux, souvent nuisible pour la latence d'un flux critique.
- **Désactiver `irqbalance` sans mapper les IRQ** : on concentre tout sur un cœur au lieu de répartir. Vérifiez le placement effectif dans `/proc/interrupts`.
- **Augmenter tous les buffers** : le bufferbloat déplace la perte en retard et fait exploser le p99 sous charge ; à l'inverse, un buffer trop petit plafonne le débit (BDP, fenêtre).
- **Ignorer NUMA et SMT** : une IRQ ou un buffer sur le mauvais nœud, ou un thread sur le sibling SMT d'un cœur chargé, annule le gain d'un réglage.
- **Modifier `default_qdisc` sans vérifier le qdisc actif** : la valeur ne s'applique qu'aux nouveaux devices ; contrôlez avec `tc qdisc show` et remplacez à chaud si nécessaire.
- **Croire qu'un bypass résout tout** : il déplace le coût vers l'application, l'isolation, l'observabilité et le cycle de vie des pilotes. Il se justifie par un budget chiffré, pas par un benchmark isolé.

# Annexe E : Corrigés des TP, ateliers et examen

## E.1 TP 1 : Budget et percentiles

Sortie attendue :

```text
n=12 p50=810 p95=1200 p99=1200 max=1200
budget_us=1500 reste_us=300 marge_pct=20.0
verdict=OK
```

Le p99 est plus utile qu'une moyenne car il décrit la queue.
- Une moyenne de 810 µs peut cacher 1 % de messages à 1 200 µs.
- Un p999 et un compteur de dépassements complètent l'analyse
- Avec 12 échantillons, le p999 n'a pas de sens statistique.
- Un budget doit être versionné et accompagné de la méthode de percentile, de la fenêtre et du point de mesure.


## E.2 TP 2 : Audit RSS, IRQ

Sortie attendue :

```text
total_paquets=2580000 cpus_utilises=3/8
par_cpu={0: 2350000, 2: 120000, 3: 110000}
cpu_chaud=0 desequilibre_pct=95.3
cible_par_cpu=322500
affinite_proposee={'eth0-TxRx-0': 0, 'eth0-TxRx-1': 1, 'eth0-TxRx-2': 2, 'eth0-TxRx-3': 3}
```

Deux queues sur le même CPU créent un déséquilibre même si la NIC a quatre queues : RSS choisit la queue, mais l'affinité des IRQ décide du CPU.
- Une politique raisonnable réserve des cœurs aux IRQ, un ou deux au polling, et place l'application sur des cœurs isolés, avec une NUMA cohérente.
- Les drops avec CPU à 40 % peuvent venir d'un ring trop petit, d'une rafale, de pause frames ou d'un NAPI mal réglé.


## E.3 TP 3 : BDP et buffers

Sortie attendue :

```text
colo: bdp_bytes=100000 buffer_bytes=200000 paquets_en_vol=67
wan: bdp_bytes=3125000 buffer_bytes=6250000 paquets_en_vol=2084
```

Le buffer de 2 × BDP est un point de départ, pas une règle : il doit être partagé entre flux, cohérent avec la fenêtre TCP et les rings, et ne pas créer de bufferbloat.
- Un buffer trop grand ajoute de la latence de queue et masque la congestion.
- Pour un ordre de 200 octets, `TCP_NODELAY` et un buffer borné sont pertinents
- L'horodatage doit être vérifié avec `ethtool -T`.


## E.4 TP 4 : Capacité poll-mode

Sortie attendue :

```text
kernel: pps_par_coeur=2.67M coeurs_necessaires=6 utilisation=65.6%
af_xdp: pps_par_coeur=9.14M coeurs_necessaires=2 utilisation=19.1%
dpdk: pps_par_coeur=17.78M coeurs_necessaires=1 utilisation=9.8%
```

Le profil kernel inclut interruptions, copies, pile réseau et changements de contexte.
- Le bypass supprime une partie de ces coûts mais déplace la complexité vers l'application.
- La capacité réelle peut être inférieure à cause des accès mémoire, du PCIe, des batches, du parsing, des drops et de la NUMA.
- Gardez toujours des cœurs de réserve et un plan d'observabilité.


## E.5 TP 5 : Offsets et dérive

Sortie attendue :

```text
n=8 mean_us=3.0 max_abs_us=12 derive_ppm=-0.30 statut=OK
```

Une dérive de 1 ppm vaut 1 µs/s, soit 3,6 ms/h
- Quelques ppm suffisent à fausser une mesure horaire.
- Pour une latence d'ingestion, comparez des timestamps du même domaine ou convertissez-les explicitement.
- Si le grandmaster disparaît, passez en holdover, alertez, surveillez la dérive et suspendez les décisions si l'offset dépasse le seuil métier.


## E.6 TP 6 : Capacité et latence de queue

Sortie attendue :

```text
rho=0.50 lambda_pps=83,333 attente_p99_us=46.9 statut=OK
rho=0.70 lambda_pps=116,667 attente_p99_us=85.0 statut=OK
rho=0.80 lambda_pps=133,333 attente_p99_us=131.5 statut=OK
rho=0.90 lambda_pps=150,000 attente_p99_us=270.0 statut=DEPASSEMENT
rho=0.95 lambda_pps=158,333 attente_p99_us=546.5 statut=DEPASSEMENT
```

Avec un budget de 250 µs, la charge de 0,80 est la dernière à passer dans ce modèle.
- Il faut encore retirer une marge pour les rafales et les erreurs.
- Une file finie introduit des drops quand elle est pleine
- Un benchmark en charge fermée peut sous-estimer la latence.
- En saturation, le système doit ralentir l'amont, borner les files et alerter, pas s'effondrer.


## E.7 Ateliers

### Atelier 6 : Trace synthétique

```text
paquets=10 gaps=[12, 11, 12, 15, 20, 25, 35, 50, 70]
gap_max_us=70 jitter_us=19.26 retards=[20, 25, 35, 50, 70]
sequences_manquantes=[(1007, 1007)]
diagnostic=gap de sequence
```

Un gap de séquence indique une perte ou un saut de traitement
- L'application doit détecter, journaliser et récupérer via snapshot/replay.
- Une arrivée tardive peut être tolérable si la décision n'est pas prise sur une donnée périmée.
- Vérifiez les timestamps matériels, les drops NIC, les IRQ et la charge du cœur avant d'accuser le réseau.


### Atelier 7 : Audit de conception

```text
constats=7 bdp_bytes=100000
- NUMA: NIC et application sur des noeuds differents
- IRQ: interruption sur un coeur applicatif critique
- Redondance: NIC ou switch unique
- Temps: source PTP unique
- Observabilite: capture permanente couteuse
- Securite: firewall stateful sur le chemin critique
- Buffer: surdimensionne par rapport au BDP
```

À retenir :
- Priorisez la redondance, le temps et l'isolation ; un firewall stateful peut être déporté hors du chemin critique avec une politique adaptée.
- Testez le basculement et le rollback avant de considérer la conception comme validée.

### Atelier 8 : Durcissement

```text
[haute] IOMMU desactive avec acces direct au peripherique
[haute] application en root
[haute] kill switch non teste
[haute] secrets dans l'environnement
[moyenne] dependances non epinglees
[moyenne] journal d'audit synchrone sur le chemin critique
[moyenne] seccomp absent
total=7
```

Remédiations : utilisateur dédié et capabilities minimales, IOMMU si VFIO, secrets dans un coffre, journalisation asynchrone bornée, dépendances épinglées et kill switch testé hors production.
- Le chiffrement et le durcissement doivent être mesurés, pas supposés gratuits.


### Atelier 10 : Validation finale

```text
latence=OK
drops=OK
horloge=OK
basculement=OK
rollback=OK
securite=OK
runbook=OK
marge=OK
verdict=PRET
```

Un p99 sous budget ne suffit pas :
- Zéro drop sur la durée définie.
- Offset PTP sous seuil.
- Basculement et rollback testés.
- Revue sécurité sans constat bloquant.
- Runbook complet.

Le verdict doit être confirmé par une revue humaine.


## E.8 Corrigé de l'examen

### Partie 1 : Éléments de réponse

1. Une moyenne basse cache une queue :
    - Un p99 de 5 ms signifie que 1 % des ordres sont très lents.
    - Suivez p99/p999, le taux de dépassement, les drops, le jitter et la latence par étage.

2. RSS distribue côté NIC :
    - RPS le fait en software
    - RFS ajoute la localité applicative
    - XPS choisit le CPU d'émission.
    - Utilisez-les selon le matériel et le profil de flux.

3. Le coalescing regroupe les paquets et réduit les IRQ, mais retarde le premier paquet.
    - Mesurez p50/p99 avec et sans, à charge égale, et vérifiez les drops et le CPU.

4. Un buffer trop grand crée de la latence de queue et peut masquer la congestion.
    - Mesurez l'occupation, les drops, `ss -ti`, et comparez plusieurs tailles à charge contrôlée.

5. AF_XDP : bon compromis, intégration kernel :
    - DPDK : très performant mais complexe et moins observable
    - RDMA : latence très faible, configuration et sécurité plus délicates.

6. Le timestamp matériel date au plus près de la NIC et évite le réveil, les copies et l'ordonnanceur.
    - Il faut une NIC/pilote compatible, `SO_TIMESTAMPING`, une conversion vers l'horloge applicative et une synchronisation PTP.

7. Offset = écart instantané :
    - Dérive = variation lente
    - Jitter = variation rapide.
    - Un offset constant est facile à corriger
    - Une dérive fausse les mesures longues
    - Un jitter élevé crée des pics.

8. Une capture permanente coûte du CPU, du disque et expose des données.
    - Préférez des compteurs, des traces déclenchées, un snaplen réduit et une capture bornée avec accès contrôlé.

9. Causes : perte dans le switch, gap de séquence, filtrage, buffer applicatif, déséquencement, ou capture incomplète.
    - Vérifiez les compteurs NIC/switch, les séquences, les logs et la charge.

10. Un basculement non testé peut perdre les sessions, hasher sur le mauvais lien ou ne pas converger.
    - Vérifiez les timeouts, l'état des sessions, le hash de bonding, les routes et le temps de convergence.


### Partie 2 : Calculs

**2.1** BDP = `10e9/8 × 120e-6 = 150 000` octets ; `150 000/1500 = 100` paquets. Buffer de départ : 300 000 octets (2 × BDP). Marge : `(1500-1420)/1500 = 5,33 %`, insuffisante pour une rafale ou un changement de charge. Un buffer à 10 × BDP peut créer du bufferbloat ; testez 2 × BDP, mesurez la queue et vérifiez le switch et le qdisc.

**2.2** DPDK : `3,2e9/180 = 17,78 Mpps` par cœur ; kernel : `3,2e9/1200 = 2,67 Mpps`. Pour 12 Mpps : DPDK 1 cœur, kernel 5 cœurs. Gardez au moins un cœur de réserve et testez la capacité réelle. Les écarts viennent de la mémoire, du PCIe, des batches, du parsing, des drops et de la NUMA.

**2.3** Moyenne = `(10+8+6+4+2+0-2-4)/8 = 3 µs` ; max absolu = 10 µs ; dérive = `(-4-10)/60 = -0,233 ppm`. Statut OK car `0,233 < 1` et `10 < 50`. Si le grandmaster disparaît 10 minutes, passez en holdover, alertez, surveillez la dérive et suspendez les décisions si l'offset dépasse le seuil.

### Partie 3 : Études de cas

**Cas 1**

- Causes probables : IRQ concentrées sur un cœur déjà chargé, ring/queue mal réglé, buffer socket trop grand, capture permanente, coalescing, NUMA, switch saturé, gap multicast.
- Plan : vérifier `/proc/interrupts`, `ethtool -S`, `ss -ti`, les compteurs du switch, l'offset PTP, la charge par cœur, puis tester un changement à la fois.
- Corrections : répartir les IRQ, isoler les cœurs, réduire la capture, ajuster les buffers/rings, ajouter une récupération de gap, tester le rollback.


**Cas 2**

- La médiane peut baisser car le chemin moyen est plus court, tandis que le p99 se dégrade à cause des batches, de la mémoire, des drops, des queues ou d'un cœur saturé.
- Les facteurs négligés sont l'observabilité, la sécurité, la maintenance, la compatibilité, le rollback et les compétences.
- Plan de retour : geler les changements, restaurer la version précédente, vérifier les sessions et les flux, comparer les métriques, documenter l'incident.
- Recommandations : budget de latence, benchmark réaliste, observabilité dès la conception, revue sécurité, rollback testé et formation.


## E.9 Corrigés des questions de synthèse

1. **Gaps multicast à 2 % aux heures de pointe.** Niveau réseau : vérifier les compteurs des switches (drops par queue, PFC/ECN, saturation des liens, table multicast), la congruence de l'arbre et les micro-rafales.
    - Niveau hôte : `ethtool -S`, `softnet_stat`, drops de ring/backlog, affinité IRQ, CPU par cœur, coalescing.
    - Niveau application : détection des gaps, profondeur de file, temps de traitement, politique de récupération.
    - La métrique qui tranche : corrélation temporelle entre les gaps et les compteurs de drop du switch d'une part, et entre les gaps et les drops/CPU de l'hôte d'autre part.
    - Si les gaps sont vus par plusieurs abonnés au même instant, suspecter switch ou émetteur
    - Si un seul abonné est touché, regarder son hôte et sa session.

2. **Migration vers un bypass kernel.** Étape 1 : benchmark en environnement de référence avec le trafic réel, en charge ouverte, en comparant p50/p99, drops, CPU, mémoire et capacité.
    - Étape 2 : validation de l'observabilité (compteurs, traces, captures déclenchées) et de la sécurité (isolation, VFIO/IOMMU, capabilities, mises à jour).
    - Étape 3 : déploiement canari ou shadow avec comparaison de métriques et réconciliation.
    - Critères d'arrêt : p99 au-delà du budget, drops non nuls, perte d'observabilité critique, échec de test de basculement ou de rollback.
    - Rollback : version kernel précédente conservée, configuration figée, sessions drainées, vérification des flux et des ordres en vol.

3. **Dégradation après activation de mTLS.** Mesurer séparément le handshake (nouvelles connexions par seconde, durée de handshake, CPU) et le coût par paquet (taille des records, chiffrement, latence d'émission).
    - Vérifier si les sessions sont réutilisées ou si le taux de renégociation explose, si le handshake se fait sur un cœur déjà chargé, et si le certificat ou la vérification de chaîne ajoute une dépendance.
    - Une dégradation du p99 avec un handshake coûteux mais rare évoque un problème de nouvelle connexion ou de renégociation
    - Une dégradation proportionnelle au débit évoque le coût de chiffrement par paquet ou une copie supplémentaire.

4. **Preuve que la capture n'a pas faussé le diagnostic.** Expérience témoin : mesurez p99, drops et CPU sans capture, puis avec la même charge et la même durée, avec un filtre et un snaplen identiques à ceux du diagnostic.
    - Si l'écart est négligeable devant l'effet étudié, la capture n'explique pas le phénomène.
    - Complétez par un test sur machine de référence, vérifiez que le disque de capture ne sature pas, que le ring buffer de capture ne perd pas d'événements et que la capture ne partage pas les cœurs critiques.
    - Consignez les deux séries et la variance.

5. **Suppression de la redondance PTP.** Argumenter en trois temps : le coût direct évité :
    - Le risque d'offset, de holdover et de décisions prises sur une horloge non fiable
    - Le coût d'un incident (ordres erronés, mesures invalides, perte de confiance).
    - Proposer des alternatives chiffrées : second grandmaster mutualisé, surveillance de l'offset, séparation des domaines, horloge locale de secours avec seuil de suspension des décisions.
    - Une décision d'acceptation du risque doit être écrite, datée et limitée dans le temps.

6. **Post-mortem de 40 minutes.** Actions vérifiables : (a) réduire le délai de détection par une alerte sur le précurseur mesuré (p99, file, offset) testée en injection
    - (b) ajouter au runbook la procédure manquante et la faire tester par un tiers
    - (c) corriger et tester le rollback avec données réelles
    - (d) ajouter un exercice de basculement trimestriel avec mesure du temps de retour
    - (e) revoir la cause racine technique et la supervision associée.
    - Chaque action a un propriétaire, une échéance et un test.


## E.10 Cas supplémentaires : éléments de corrigé

**Cas A : Fuite de secret et rotation en échec.** L'audit révèle un secret dans l'environnement d'un processus et une rotation qui ne s'applique pas. Éléments attendus : contenir (révoquer le secret, isoler l'hôte si nécessaire, préserver les preuves), comprendre pourquoi la rotation n'a pas été prise en compte (cache, variable d'environnement, configuration statique, dépendance), corriger en déplaçant le secret vers un coffre et en rechargeant à chaud, ajouter une alerte sur l'échec de rotation et un test régulier. Vérifier l'absence du secret dans les journaux, les images, les dépôts et les sauvegardes, et documenter l'impact (fenêtre d'exposition, actions effectuées avec le secret).

**Cas B : Capture qui remplit le disque.** La capture permanente a rempli le disque ; les journaux ne s'écrivent plus et le p99 augmente. Éléments : arrêter la capture, préserver les fichiers utiles, libérer de l'espace, vérifier l'intégrité des journaux et la continuité d'audit, identifier le débit d'écriture et la politique de rotation manquante. Correction : capture déclenchée uniquement, filtre et snaplen, disque dédié, seuil d'espace libre, arrêt automatique, chiffrement et rétention. Prévention : test de saturation du disque de capture et alerte sur l'espace libre, sans dépendance au même disque que les journaux.

**Cas C : Perte du grandmaster PTP.** L'offset reste stable puis dérive ; le grandmaster de secours n'est pas verrouillé. Éléments : détecter la perte, passer en holdover, alerter, surveiller l'offset et la dérive, vérifier le second grandmaster et la convergence, suspendre les décisions sensibles si le seuil métier est dépassé, documenter la fenêtre de données non fiables. Correction : tester la bascule de grandmaster, configurer deux sources et un holdover borné, surveiller l'état de verrouillage, former l'astreinte au comportement attendu. Ne jamais « corriger » une dérive en modifiant l'heure sans procédure.

**Cas D : Micro-rafales et saturation d'un switch.** Les compteurs NIC et applicatifs sont propres mais des gaps multicast apparaissent lors des annonces. Éléments : rechercher des drops de queue sur le switch, des micro-rafales (débit moyen faible mais pics à l'échelle de la microseconde), un buffer partagé insuffisant, une priorisation absente ou du trafic non prioritaire qui consomme le buffer. Vérifier les compteurs de queues, la configuration ECN/PFC, le dimensionnement des buffers et le fanout multicast. Correction : QoS/priorisation, séparation des classes, adaptation du buffer et de la charge, surveillance des pics à granularité fine, test d'injection de rafale. Éviter de conclure « pas de drop NIC donc pas de perte » : un switch peut perdre avant l'hôte.

# Parcours de révision : low-latency-network

## 1. Le problème

Comment consolider tout le cours en une lecture active, sans relire chaque page, tout en sachant retrouver la preuve ou le mécanisme précis ?

## 2. L'intuition

Relisez d'abord les dix idées, puis revenez sur les mécanismes et les mesures qui les justifient.

## 3. La construction mentale

1. **La latence est une distribution**, pas une moyenne : raisonnez en p50, p99, p999, avec l'effectif et la fenêtre, et posez un budget par étage avec une marge.
2. **Séparez temps de service et temps d'attente** : la somme des files fabrique le p99 ; mesurez la profondeur de chaque file avant d'optimiser le code.
3. **Mesurez en charge ouverte** avec des échéances planifiées pour corriger l'omission coordonnée, et vérifiez que le générateur n'est pas le goulot.
4. **La NIC écrit en mémoire avant de réveiller le CPU** : rings, RSS, IRQ, NAPI, coalescing, NUMA et PCIe forment une chaîne où chaque réglage échange latence contre CPU ou débit.
5. **Le transport est un contrat** : TCP pour l'ordre et la fiabilité, UDP pour la fraîcheur ; dimensionnez avec le BDP, activez `TCP_NODELAY` quand il faut, bornez les files avec TSQ et le pacing.
6. **Le kernel bypass échange des interruptions contre la perte des services du noyau** : choisissez la famille selon le besoin et n'oubliez jamais hugepages, localité NUMA, mempool et plan de repli.
7. **Sans horloges fiables, pas de mesure fiable** : déclarez le domaine de chaque timestamp, utilisez le timestamping matériel quand c'est possible et surveillez offset, dérive et holdover.
8. **Diagnostiquez du symptôme vers la mesure** : compteurs en deltas, traces et captures déclenchées et bornées ; distinguez drop, perte, retard et attente applicative, et vérifiez que l'observation ne crée pas le problème.
9. **Concevez le chemin critique de bout en bout** : chemin court et déterministe, redondance par domaines de panne réellement indépendants, contrôles de sécurité hors du chemin, décisions tracées en ADR et remédiations priorisées.
10. **Un système n'est prêt que s'il est exploitable et réversible** : dossier vérifiable, runbook testé par un tiers, SLI/SLO avec budget d'erreur et burn rate, kill switch indépendant, et preuve de rollback réussie.

## 4. Le mécanisme réel

Pour consolider ce parcours en quelques sessions, alternez lecture active, calculs et mise en pratique. **Session 1 : Mesure et temps** (chap. 1, 5) : refaire le calcul de budget de latence, convertir des ppm en millisecondes par heure, analyser la série d'offsets du TP 5 et rédiger la règle de domaine temporel qui s'appliquera à tous vos rapports. **Session 2 : Pipeline matériel et transport** (chap. 2, 3) : relire les tableaux de symptômes NIC/IRQ et les formules de BDP, vérifier sur une machine les rings, RSS, IRQ, coalescing, puis calculer les fenêtres nécessaires pour un lien rapide et long. **Session 3 : Bypass et architecture** (chap. 4, 7) : comparer AF_XDP, DPDK, RDMA, Onload et XDP sur un cas concret, puis dérouler la revue en cinq questions sur un flux d'ordres et rédiger deux ADR. **Session 4 : Sécurité et capture** (chap. 6, 8) : transformer le modèle de menace en matrice de contrôles avec preuves, dimensionner une capture bornée à partir d'un débit et d'un snaplen, et vérifier qu'un audit de configuration distingue root, IOMMU, secrets et kill switch. **Session 5 : Capacité et exploitation** (chap. 9, 10) : refaire les calculs M/M/1 et M/M/1/K, corriger une série touchée par l'omission coordonnée, puis jouer un incident à blanc avec un runbook et calculer le burn rate. Terminez par les quiz et les TP du cours complet pour les modules dont les réponses ne vous viennent pas spontanément, et conservez vos calculs et vos décisions dans un dossier versionné.

## 5. L'application

- Refaire les TP et les ateliers du cours en cachant les corrigés.
- Produire une fiche d'une page : définitions, ordres de grandeur, commandes réflexes et pièges.
- Répondre aux quiz des chapitres puis à l'examen final sans relire.

## 6. La vérification

- [ ] Je peux expliquer sans notes : **La latence est une distribution**.
- [ ] Je peux expliquer sans notes : **Séparez temps de service et temps d'attente**.
- [ ] Je peux expliquer sans notes : **Mesurez en charge ouverte**.
- [ ] Je peux expliquer sans notes : **La NIC écrit en mémoire avant de réveiller le CPU**.
- [ ] Je peux expliquer sans notes : **Le transport est un contrat**.
- [ ] Je peux expliquer sans notes : **Le kernel bypass échange des interruptions contre la perte des services du noyau**.
- [ ] Je peux expliquer sans notes : **Sans horloges fiables, pas de mesure fiable**.
- [ ] Je peux expliquer sans notes : **Diagnostiquez du symptôme vers la mesure**.
- [ ] Je peux expliquer sans notes : **Concevez le chemin critique de bout en bout**.
- [ ] Je peux expliquer sans notes : **Un système n'est prêt que s'il est exploitable et réversible**.
