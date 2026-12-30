# Avant-propos — mode d'emploi

Ce cours s'adresse aux ingénieurs systèmes, SRE/DevOps, platform engineers et développeurs d'un hedge fund ou d'une société de trading à haute fréquence qui veulent comprendre et maîtriser le **chemin réseau de bout en bout**. Il part du kernel Linux et des cartes réseau, puis descend vers le polling, le kernel bypass, l'horodatage et la conception d'une infrastructure à faible latence. L'objectif n'est pas de collectionner des options `sysctl`, mais de savoir **où naît la latence**, comment la mesurer, quel compromis coûteux est justifié et comment exploiter le système sans perdre l'observabilité ni la sécurité.

Le fil rouge est une plateforme de trading colocalisée : flux de market data multicast, passerelle d'ordres, NIC multi-queues, CPU isolés, horodatage matériel et supervision. Chaque module ajoute une couche : budget de latence, configuration NIC/IRQ, tuning TCP/UDP, kernel bypass, PTP, capture et diagnostic, architecture, sécurité, capacité et runbook. Les exemples sont exécutables avec Python 3.10 ; les commandes `ethtool`, `tc`, `perf`, `tcpdump`, `ptp4l` et `dpdk` sont présentées dans des blocs non exécutés et doivent être testées dans un laboratoire dédié.

> **Avertissement**
> Les manipulations réseau, les changements de pilote, le kernel bypass, le VFIO et les optimisations bas niveau peuvent couper l'accès au serveur ou exposer des paquets à des composants non fiables. Travaillez sur une machine de laboratoire, avec accès console, sauvegarde de configuration et fenêtre de rollback. Ne désactivez jamais les mécanismes de sécurité d'un poste de production sans analyse de risque.

**Durée** : environ 40 heures, TP inclus, plus 2 heures d'examen blanc, dont un chapitre de préliminaires de 1 h 30 à 2 h. **Niveau** : intermédiaire à avancé, avec une passerelle pour les profils non spécialistes du matériel. **Prérequis** : Linux, TCP/IP, ligne de commande, notions de CPU/caches et de programmation Python. Aucune connaissance préalable de DMA, de rings, de RSS, de NAPI, de PTP ou de DPDK n'est supposée : le chapitre **0 — Préliminaires** explique ces notions avec des schémas et des mots simples.

**Si vous n'êtes pas spécialiste du matériel réseau**, commencez par le chapitre 0 en entier, puis gardez-le ouvert comme référence. Si vous connaissez déjà NIC, DMA, IRQ et kernel bypass, parcourez son auto-évaluation (P.11) et passez directement au Module 1.

## Parcours et travaux pratiques

| Module | Contenu | TP / atelier |
|---|---|---|
| **0 — Préliminaires : les bases réseau et kernel indispensables** | Trajet d'un paquet, vocabulaire, unités et pps, NIC/DMA/PCIe, rings, RSS et IRQ, NAPI, kernel et copies, pages/TLB/hugepages, NUMA, IOMMU, idée du kernel bypass, outils | 30 min de manipulations guidées (P.10) |
| **1 — Fondations et budget de latence** | Latence, débit, jitter, queues, tail latency, mesure, décomposition du chemin | TP 1 : budget et percentiles |
| **2 — NIC, PCIe, DMA, queues et IRQ** | Rings, RSS, RPS/RFS/XPS, affinity, NUMA, IOMMU, coalescing, NAPI, busy poll | TP 2 : audit RSS/IRQ |
| **3 — TCP/UDP et tuning socket** | `TCP_NODELAY`, buffers, BDP, `SO_BUSY_POLL`, timestamping, pacing, zerocopy, GRO/GSO | TP 3 : dimensionnement BDP |
| **4 — Kernel bypass et frameworks** | DPDK, AF_XDP, RDMA/RoCE, Onload, io_uring, eBPF/XDP, VFIO, hugepages | TP 4 : capacité poll-mode |
| **5 — Horodatage et PTP** | TSC, PHC, hardware timestamping, PTP/NTP, drift, leap seconds, smearing | TP 5 : offsets et dérive |
| **6 — Capture et diagnostic** | tcpdump, tshark, AF_PACKET, eBPF, perf, ftrace, drops, RTT, histogrammes | Atelier : analyse de traces |
| **7 — Architecture du chemin critique** | Topologie, queues, CPU pinning, NUMA, redondance, multicast, colocation, switch | Atelier : conception |
| **8 — Sécurité et isolation** | IOMMU/VFIO, capabilities, eBPF, segmentation, DDoS, firmware, fail-open/closed | Atelier : menace et durcissement |
| **9 — Capacité et benchmarks** | pps, bande passante, PCIe, mémoire, tail latency, charge reproductible, capacity model | TP 6 : capacité réseau |
| **10 — Projet réel et runbook** | Migration, validation, observabilité, incident, rollback, revue | Atelier final |

Les corrigés des TP, ateliers et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie (C) et un aide-mémoire de commandes et de code (D).

> **Comment lire les modules**
> Chaque module commence par un encadré « En clair, avant les détails » : une image et un schéma pour comprendre l'idée avant le vocabulaire. Vient ensuite le tableau « Prérequis et vocabulaire », puis le mécanisme détaillé, les chiffres, le TP et le quiz. Si un paragraphe vous perd, revenez à l'encadré « En clair » et au schéma : le reste du module n'est qu'une précision de cette image.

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
