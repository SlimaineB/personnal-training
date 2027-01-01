# Kernel bypass

## Comprendre

Dans le chemin réseau classique, un paquet traverse le pilote, les files, les interruptions, la pile TCP/IP du noyau, puis un appel système copie les données vers l'application. Le **kernel bypass** (DPDK, AF_XDP, RDMA, Onload) supprime une partie de ces étapes pour réduire la latence et le coût par paquet.

Le prix à payer : l'application ou une bibliothèque reprend des responsabilités du noyau (ring, buffers, polling, ARP/ICMP, routage, sécurité, gestion des erreurs). On gagne en déterminisme ce qu'on perd en services gratuits.

## Maîtriser

- DPDK : accès au périphérique via `vfio-pci` ou `uio`, poll mode driver, mempool, hugepages, cœurs dédiés.
- AF_XDP : chemin noyau avec zéro-copie possible, bon compromis lorsque le contrôle du noyau reste nécessaire.
- RDMA : transfert direct entre mémoires d'hôtes, très faible latence mais contraintes de réseau et de configuration.
- Toujours prévoir : localité NUMA, mempool pré-alloué, plan de repli, supervision hors chemin critique.

## Approfondir

Le kernel bypass déplace la frontière de panne : une IRQ mal routée, un buffer non pré-touché, une allocation dans le hot path ou un hugepage manquant peuvent annuler le gain. Vérifiez IOMMU, limites `memlock`, `isolcpus`, `nohz_full`, affinité et fréquence. Mesurez en charge ouverte avec des percentiles, pas seulement en débit brut. Les fonctions de sécurité (filtrage, identité, kill switch) doivent être réintroduites explicitement autour du chemin bypass, souvent dans le plan de management.
