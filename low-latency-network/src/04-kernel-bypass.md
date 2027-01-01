# Module 4 : Kernel bypass et frameworks

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

Le noyau est un excellent chef d'orchestre : il route, filtre, protège, garantit TCP et fournit des outils de diagnostic. Mais chaque paquet y subit des interruptions, des copies et des réveils. Le **kernel bypass** consiste à confier les paquets critiques à votre application, qui pilote directement la carte réseau.

- **Ce qu'on gagne** : moins d'interruptions, moins de copies, moins de changements de contexte, donc une latence plus basse et plus régulière.
- **Ce qu'on perd** : routage, pare-feu, TCP prêt à l'emploi, `tcpdump` et compteurs habituels, une partie de l'isolation.
- **Les familles** : **AF_XDP** garde un pied dans le noyau via des rings partagés ; **DPDK** pilote tout en espace utilisateur ; **RDMA** écrit directement dans la mémoire d'une autre machine ; **Onload** imite les sockets ; **eBPF/XDP** filtre très tôt dans le chemin.

![Chemin kernel et kernel bypass : ce qui disparaît du chemin critique et ce qui reste à votre charge](assets/04-kernel-vs-bypass.svg)

## 3. La construction mentale

![Chemin du noyau et kernel bypass](assets/diagrams/chemin-bypass.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **4.1 Ce que l'on gagne et ce que l'on perd**
- **4.2 Les grandes familles, de AF_XDP à Onload**
- **4.3 Mémoire, hugepages, NUMA et premier contact**
- **4.4 Capacité, dimensionnement et profils**
- **4.5 Pièges fréquents et validation**

## 4. Le mécanisme réel

<!-- CONCEPT:kernel-bypass -->

### 4.1 Ce que l'on gagne et ce que l'on perd

Le **kernel bypass** consiste à traiter les paquets dans une application ou un pilote en espace utilisateur, sans traverser la pile réseau du noyau. Le motif est clair : supprimer les interruptions, les copies mémoire, les changements de contexte et les réveils qui dominent le p99. Dans le même mouvement, on perd les services du noyau : routage, pare-feu, pile TCP, API de sockets, outils de diagnostic et une partie de l'isolation. C'est un choix d'architecture, pas un réglage de performance. Un bypass mal isolé peut contourner des politiques de sécurité et rendre l'observation difficile.

Le **poll mode** est le mécanisme central : au lieu d'attendre une interruption, un cœur demande en boucle si un descripteur est prêt. La latence de réveil disparaît, mais un cœur est dédié et consomme en permanence, même sans trafic. La capacité se raisonne en cycles par paquet, en nombre de cœurs et en taille de lots. Le **batch** (traiter plusieurs paquets à la fois) amortit les coûts de boucle et de cache, mais un lot trop grand ajoute de la latence au premier paquet arrivé. La **backpressure** (contre-pression) est la politique qui dit quoi faire quand le consommateur ne suit plus : ralentir le producteur, jeter des paquets de façon contrôlée, ou laisser la file grandir. Un bypass sans politique de perte explicite peut échouer silencieusement.

Le vocabulaire minimal pour lire la suite : **DPDK** (Data Plane Development Kit) est une bibliothèque de pilotes poll-mode et de gestion mémoire en espace utilisateur ; **AF_XDP** est un socket du noyau qui expose des rings de paquets à l'utilisateur ; **XDP** (eXpress Data Path) est un point d'exécution eBPF très tôt dans la réception ; **RDMA** (Remote Direct Memory Access) permet d'accéder à la mémoire d'une autre machine via la carte réseau, avec **RoCE** (RDMA over Converged Ethernet) comme variante sur Ethernet ; **Onload** accélère TCP en espace utilisateur tout en gardant l'API socket ; **io_uring** est une file de soumission et de complétion asynchrone pour les entrées-sorties, mais ce n'est pas un contournement de la pile TCP.

### 4.2 Les grandes familles, de AF_XDP à Onload

**AF_XDP** expose quatre rings : RX et TX pour les paquets, FILL pour les buffers fournis au noyau et COMPLETION pour les buffers rendus. L'utilisateur enregistre une zone mémoire appelée **UMEM**, découpée en trames de 2 ou 4 Ko, attache un programme XDP qui redirige les paquets vers la socket via `XDP_REDIRECT`, puis interroge les rings. En mode **zero-copy**, la NIC écrit directement dans l'UMEM par DMA ; en mode **copy**, le noyau copie depuis `sk_buff`, ce qui reste souvent plus rapide qu'un socket classique mais conserve une partie du coût. Vérifiez le mode réellement actif, car un repli silencieux en mode copie change la latence. AF_XDP ne fournit pas TCP : l'application gère le protocole ou s'en tient à UDP/IP brut, et un chemin `XDP_PASS` peut conserver l'accès au noyau pour le contrôle et le management.

**DPDK** fournit des pilotes poll-mode (PMD), un environnement d'abstraction EAL pour les cœurs, la mémoire et le PCI, des **mempools** de tampons `mbuf`, des fonctions de réception et d'émission par lots (`rx_burst`/`tx_burst`), des règles `rte_flow` et un chemin d'exception pour le management. Il donne un très haut débit par cœur mais l'application doit tout prendre en charge : analyse des en-têtes, buffers, ordonnancement, télémétrie et cycle de vie. Certains pilotes sont dits *bifurcated* : le contrôle reste dans le noyau avec des contraintes de version de pilote et de firmware. Prévoyez la montée en compétence et l'outillage avant de choisir DPDK.

**RDMA/RoCE** repose sur les *verbs* : paires de files (**QP**, Queue Pair) et files de complétion (**CQ**, Completion Queue). L'application enregistre des régions mémoire (**MR**, Memory Region) et une clé d'accès (`rkey`), puis poste des opérations `SEND`, `RECV`, `WRITE` ou `READ` ; les opérations *one-sided* comme `READ` et `WRITE` n'utilisent pas le processeur de la cible. La latence est très faible et le CPU libéré, mais le réseau doit être configuré avec soin : **PFC** (Priority Flow Control) pour éviter les pertes, **ECN** et **DCQCN** pour la congestion, MTU et isolation des QP. Un RoCEv2 sans perte ou avec une congestion mal réglée peut geler un lien par boucle de PFC. InfiniBand est plus déterministe mais impose son écosystème.

**Onload** accélère TCP sur les NIC Solarflare/XtremeScale via une bibliothèque qui intercepte l'API socket (`LD_PRELOAD` ou liaison directe), avec des chemins partagés et un repli vers le noyau. L'application garde TCP, les sockets et une grande partie de l'outillage ; le gain vient du chemin utilisateur et de l'affinité. Le coût est une dépendance matérielle, une licence, des versions de noyau à suivre et une observabilité spécifique (`onload_stackdump`, compteurs dédiés). C'est souvent le compromis le moins invasif quand l'application est déjà en sockets et que la latence TCP doit baisser.

**eBPF/XDP** attache un programme vérifié tôt dans la réception (mode pilote, générique ou déchargé dans la carte) et décide `XDP_PASS`, `XDP_DROP`, `XDP_TX`, `XDP_REDIRECT` (vers un autre port, une `cpumap` ou une socket AF_XDP) ou `XDP_ABORTED`. Le mode générique copie davantage et arrive plus tard que le mode pilote. XDP ne remplace pas une pile TCP complète : c'est un outil de filtrage, de politique, d'équilibrage et d'observabilité à coût très bas. Le vérificateur, les limites d'instructions, l'absence de nombres flottants et la gestion des *maps* imposent une discipline de développement. Enfin, **io_uring** réduit les coûts d'appels système et de copies avec des files partagées et des opérations `SEND`/`RECV`/`SEND_ZC`, mais TCP et UDP restent dans le noyau avec les mêmes files et la même congestion. Un `SQPOLL` mal configuré consomme un cœur et peut ajouter de la latence de réveil.

### 4.3 Mémoire, hugepages, NUMA et premier contact

Le chemin poll-mode est très sensible aux défauts de page, à la TLB et à la localité mémoire. Les **hugepages** sont des pages de 2 Mo ou 1 Go au lieu des pages usuelles de 4 Ko. L'ordre de grandeur est frappant : 512 entrées de TLB couvrent 2 Mo avec des pages de 4 Ko, mais 1 Go avec des pages de 2 Mo, et 512 Go avec des pages de 1 Go. Un pool de plusieurs centaines de mégaoctets en pages de 4 Ko provoque des milliers de parcours de tables de pages ; en hugepages, ces coûts disparaissent presque.

La réservation se fait idéalement au démarrage, par exemple avec les paramètres noyau `default_hugepagesz=1G hugepagesz=1G hugepages=8`, ou après démarrage via `vm.nr_hugepages` pour les pages de 2 Mo. Réserver après coup fonctionne si la mémoire est peu fragmentée ; sinon `HugePages_Free` reste bas et l'allocation échoue. Vérifiez `/proc/meminfo` (`HugePages_Total`, `HugePages_Free`, `HugePages_Resv`) et `/sys/kernel/mm/hugepages/`. Un montage `hugetlbfs` avec des permissions correctes est nécessaire. DPDK accepte `--socket-mem` et `--huge-dir` ; `--huge-unlink` accélère le redémarrage mais empêche le partage entre processus.

Le **mempool** doit être dimensionné par file : additionnez les descripteurs des rings RX et TX, les lots en cours, les buffers applicatifs en vol et les caches par cœur. Quatre files avec 2 048 descripteurs représentent déjà 8 192 mbufs ; ajoutez par exemple 4 × 4 096 buffers en vol et vous dépassez 30 000 mbufs, soit environ 60 Mo à 2 Ko hors en-têtes. Les buffers doivent être préalloués et recyclés, jamais alloués dans le chemin chaud. Côté processeur, l'isolation (`isolcpus`, `nohz_full`, `rcu_nocbs`) évite que l'ordonnanceur, les timers ou les interruptions perturbent le polling ; l'affinité et la localité NUMA entre NIC, cœurs et mémoire restent aussi critiques qu'au chapitre 2.

```text
NIC -> DMA -> ring RX -> poll (cœur isolé) -> lot -> décision -> ring TX -> DMA -> NIC
                 ^                                   |
                 +---- buffers préalloués (mempool) ----+
```

### 4.4 Capacité, dimensionnement et profils

La capacité d'un chemin bypass se calcule rarement à partir du seul débit brut. Il faut des **cycles par paquet** (parfois appelés cycles/pkt), la fréquence du cœur, la taille des lots et le taux d'utilisation que l'on accepte. Un cœur à 3 GHz qui traite un paquet en 100 cycles peut théoriquement en traiter 30 millions par seconde, soit 120 Gbit/s pour des paquets de 64 octets, en supposant aucun autre coût, aucune contention mémoire et un lot parfait. En pratique, les accès mémoire, les défauts de cache, les écritures PCIe et les files d'attente réduisent fortement ce chiffre. Mesurez la capacité par profil : paquets de 64 octets, tailles réalistes de messages, lots de 1, 8, 32, 64.

Le **dimensionnement** doit couvrir trois régimes : la charge nominale avec marge, la rafale (burst) qui remplit temporairement les rings, et la saturation avec politique de rejet. Pour chaque régime, vérifiez le p99, les drops, l'occupation des rings et le CPU par cœur. Un système qui tient le débit mais dont un cœur sature dès la rafale n'a pas de capacité sûre. Un système qui jette proprement les paquets au-delà d'un seuil et le journalise est souvent préférable à un système qui s'effondre silencieusement.

```bash
cat /proc/meminfo | grep -i huge
numactl -H
ethtool -l eth0
```

Les compromis à documenter avant d'adopter un bypass sont : le gain mesuré, la complexité de build et de déploiement, le support des pilotes et firmwares, l'observabilité (compteurs, captures), la sécurité (IOMMU, privilèges, root), les compétences nécessaires, le coût matériel et la capacité de retour arrière. Un bypass qui gagne 20 µs mais empêche de diagnostiquer une panne ou de patcher un pilote n'est pas un bon investissement. Un bon dossier prévoit les compteurs applicatifs, les métriques de ring et de drops, un chemin de management sur le noyau, et un **plan de repli** testé, par exemple un retour à la pile kernel ou à une NIC secondaire.

### 4.5 Pièges fréquents et validation

Le piège numéro un est de croire que DPDK ou AF_XDP est « automatiquement plus rapide ». Sans hugepages montées, sans placement NUMA, avec un ring trop petit ou un CPU sur un mauvais nœud, on obtient un système rapide en moyenne et aveugle en cas d'incident. Le deuxième piège est de croire au mode zero-copy sans vérifier le mode réellement actif : un repli silencieux en copie ou en mode générique change à la fois la latence et la consommation CPU. Le troisième est d'oublier le **cycle de vie** : buffers non libérés, memory leaks dans un mempool, descripteurs non rendus, logs dans le chemin chaud.

Un autre piège est de traiter le bypass comme une optimisation locale alors qu'il change l'architecture. Les paquets qui ne passent plus par le noyau échappent au pare-feu, aux règles de routage, à la comptabilité réseau et à une partie des sondes. Il faut donc compenser : filtrage au niveau du switch ou de la machine virtuelle, compteurs applicatifs, télémétrie dédiée, chemins de management séparés. Enfin, les versions de pilote, de firmware et de bibliothèque font partie de la définition du système : un `rte_flow` qui fonctionne avec une version échoue silencieusement avec une autre.

> **À retenir** : Le kernel bypass échange des interruptions et des copies contre la perte des services du noyau. Choisissez la famille selon le besoin réel : AF_XDP pour rester intégré, DPDK pour la performance extrême, RDMA pour la mémoire distante, Onload pour accélérer TCP sans réécrire l'application, XDP pour filtrer tôt. Poll mode, hugepages, NUMA et mempool sont indissociables, et un bypass sans observabilité, isolation et retour arrière n'est pas prêt pour la production.

## 5. L'application

**Objectifs du chapitre**

- Comprendre les coûts du chemin kernel et les modèles de contournement : polling, AF_XDP, DPDK, RDMA, Onload, io_uring.
- Choisir un framework selon la latence, le débit, la sécurité, l'observabilité et les compétences de l'équipe.
- Dimensionner les cœurs, la mémoire hugepages et les queues d'un chemin poll-mode.
- Réaliser le TP 4 : comparer la capacité de plusieurs profils kernel/bypass.

**Mise en pratique guidée**

- **4.2 TP 4 : Comparer des profils de capacité** — calculer la capacité et le nombre de cœurs nécessaires pour un trafic cible selon trois profils.

## 6. La vérification

1. Quels services du kernel perd-on avec un bypass complet ?
2. Quelle différence entre AF_XDP, DPDK et RDMA ?
3. Pourquoi le poll-mode consomme-t-il du CPU même sans trafic ?
4. Quel est le rôle des hugepages et de l'isolation CPU ?
5. Quels critères non fonctionnels doivent accompagner le choix d'un framework ?

> **À retenir**
> Le kernel bypass supprime des coûts mais déplace la complexité vers l'application et l'exploitation. Choisissez-le avec un **budget de latence**, une **capacité mesurée**, une **isolation** et un plan d'observabilité, pas par mode.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
<!-- DETAIL:FIN -->
