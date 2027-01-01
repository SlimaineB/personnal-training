# Préliminaires : Les bases réseau et kernel indispensables

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Avant de parler budget et tuning, fixons une image commune. Un paquet qui arrive n'est pas « traité par le réseau » : il traverse une chaîne de composants matériels et logiciels, et **chaque flèche est une file d'attente potentielle**.

## 2. L'intuition

Chaque flèche du trajet est une file d'attente potentielle : le temps total est la somme du temps de service et des temps d'attente.

## 3. La construction mentale

![Vue d'ensemble du trajet d'un paquet, en réception et en émission, avec les files d'attente possibles](assets/01-trajet-paquet.svg)

Suivez ce parcours avant d'entrer dans les manipulations :

1. DMA, rings et descripteurs
2. RSS/RETA, files et IRQ MSI-X
3. NAPI, coalescing et busy polling
4. Pages, TLB, hugepages, NUMA et IOMMU
5. Unités, débit, BDP et familles de kernel bypass

## 4. Le mécanisme réel

Le trajet complet se lit de bas en haut : la NIC écrit le paquet en mémoire, le pilote et NAPI le font monter dans la pile réseau, puis la socket le remet à l'application.

```text
 fibre ──► PHY/MAC ──► DMA vers RAM (ring + descripteurs)
                                 │
                     MSI-X (IRQ) ou polling
                                 ▼
                    pilote + NAPI ──► pile IP/TCP ──► socket
                                                        │
                                                        ▼
                                                 votre application
 émission : application -> send() -> qdisc -> ring Tx -> DMA -> NIC -> fibre
```

Le **DMA** (*Direct Memory Access*) permet à la NIC d'écrire le paquet en mémoire sans le CPU : le paquet est en RAM **avant** que le noyau ne le sache. Le **ring** est un tableau circulaire de **descripteurs** ; chaque descripteur pointe vers un buffer (souvent 2 Ko) et indique s'il est prêt. Si le CPU ne rend pas les descripteurs assez vite, le ring se remplit et la NIC jette des paquets. Un **petit ring** favorise la latence mais supporte mal les rafales ; un **grand ring** absorbe les rafales mais transforme un drop en millisecondes d'attente cachée.

Côté répartition, **RSS** calcule un hash sur le quadruplet source/destination et choisit une file via une table, la **RETA**. Chaque file a sa propre **IRQ MSI-X**, associée à un cœur. Conséquence essentielle : **un flux unique reste sur une seule file, donc sur un seul cœur** ; huit queues servent huit flux, pas un. **NAPI** évite la tempête d'IRQ : après la première sonnette, le pilote désactive l'IRQ et vide le ring par polling borné. Le **coalescing** regroupe plusieurs paquets avant de sonner (moins de CPU, plus de latence pour le premier) ; le **busy polling** fait attendre le thread sans sonnette (latence minimale, cœur occupé en permanence).

Côté mémoire, les **pages** de 4 Ko sont traduites par la **MMU** et mises en cache dans le **TLB** ; les **hugepages** (2 Mo ou 1 Go) réduisent les traductions manquées. En **NUMA**, la NIC et la mémoire sont rattachées à un socket : un buffer alloué et touché sur l'autre nœud coûte plus cher à chaque accès (**first-touch**). L'**IOMMU** traduit et protège les accès DMA ; il est indispensable au **VFIO**, qui donne à un processus utilisateur le contrôle d'une NIC pour faire du kernel bypass.

Enfin, les unités : un lien 10 Gbit/s transporte 1,25 Go/s ; un paquet de 64 octets occupe 84 octets sur le fil (20 octets de préambule/SFD/IFG), soit environ 14,88 Mpps à 10 Gbit/s, contre 0,81 Mpps pour des paquets de 1 500 octets. Le **BDP** (`débit × RTT`) donne la quantité d'octets à garder « en vol » : 10 Gbit/s × 80 µs = 100 000 octets.

Le **kernel bypass** consiste à traiter les paquets critiques en espace utilisateur sans traverser la pile du noyau : on supprime interruptions, copies et réveils, mais on perd le routage, le pare-feu, TCP prêt à l'emploi et les outils de capture. **DPDK** pilote la NIC entièrement en espace utilisateur (poll mode) ; **AF_XDP** partage des rings via un socket kernel ; **RDMA** écrit directement dans la mémoire d'une autre machine ; **Onload** imite les sockets ; **eBPF/XDP** filtre tôt dans le chemin ; **io_uring** accélère les I/O mais reste dans le noyau.

## 5. L'application

Redessinez le trajet d'un paquet de la fibre à l'application sans regarder le schéma, puis replacez chaque sigle (DMA, ring, RSS, RETA, NAPI, MSI-X, TLB, NUMA, IOMMU) sur votre schéma. Vérifiez ensuite vos réponses avec le détail du chapitre et les manipulations P.10.

## 6. La vérification

Répondez sans regarder, puis vérifiez les éléments de réponse dans le détail du chapitre (P.12).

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
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
<!-- DETAIL:FIN -->
