# TLB, pagination et pages géantes

## Comprendre

Un programme manipule des adresses virtuelles ; la MMU les traduit en adresses physiques grâce aux tables de pages. Le **TLB** est le cache de ces traductions. S'il manque une entrée, le processeur parcourt les tables (**page walk**), ce qui peut coûter des dizaines à des centaines de cycles.

Les **pages géantes** (2 Mio ou 1 Gio) couvrent beaucoup plus d'espace par entrée TLB. Elles aident surtout les accès aléatoires sur de grands buffers, pas forcément les balayages séquentiels.

## Maîtriser

- Sur x86-64 à quatre niveaux, une adresse se découpe en indices PML4, PUD, PMD, PTE (9 bits chacun) et un offset de page de 12 bits.
- Un TLB miss s'ajoute au cache miss : il faut d'abord obtenir la traduction, ensuite la donnée.
- Un défaut de page mineur évite la DRAM pour les données ; un défaut majeur lit le stockage.
- Les pages géantes réduisent la pression TLB mais peuvent gaspiller de la mémoire et augmenter le coût des défauts ou de la compaction.
- Mesurer avec `perf stat -e dTLB-load-misses,page-faults` et observer `/proc/meminfo`, `smaps`, THP et `hugetlbfs`.

## Approfondir

Un changement de mapping partagé (`munmap`, `mprotect`) provoque des **TLB shootdowns** par IPI sur les autres cœurs : sur un chemin critique, pré-mapper et pré-toucher les buffers avant la phase chaude. THP est pratique mais son comportement dépend du noyau (`madvise`, `always`, `never`) ; `hugetlbfs` réserve des pages explicitement. Les politiques NUMA et les pages géantes se combinent : une page géante distante reste distante.
