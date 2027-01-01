# Avant-propos : mode d'emploi

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce cours s'adresse à des **ingénieurs systèmes, quant developers, SRE et performance engineers de niveau senior** qui veulent comprendre et maîtriser le comportement d'un serveur de trading à très faible latence : du cycle CPU au paquet réseau, du cache L1 au TLB, du page fault à la politique d'ordonnancement. Le fil rouge est **la latence de queue dans un système déterministe**. En HFT, la moyenne ne dit presque rien : ce qui compte est la distribution des temps de traitement, en particulier p99, p99.9, p99.99 et le maximum observé aux pires moments (ouverture, pic de volatilité, rafale de market data, migration de page, interruption). Un système peut avoir une latence médiane excellente et perdre de l'argent parce que 0,1 % de ses ordres partent trop tard. Tout le cours tourne autour d'une question : **comment réduire, mesurer et prouver cette queue de distribution sans introduire de risque système ?**

## Parcours du chapitre

- Comment utiliser ce support
- Parcours et travaux pratiques
- Les principes directeurs
- Édition décembre 2026 : ce qui compte pour ce cours
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce cours s'adresse à des **ingénieurs systèmes, quant developers, SRE et performance engineers de niveau senior** qui veulent comprendre et maîtriser le comportement d'un serveur de trading à très faible latence : du cycle CPU au paquet réseau, du cache L1 au TLB, du page fault à la politique d'ordonnancement.

Le fil rouge est **la latence de queue dans un système déterministe**. En HFT, la moyenne ne dit presque rien : ce qui compte est la distribution des temps de traitement, en particulier p99, p99.9, p99.99 et le maximum observé aux pires moments (ouverture, pic de volatilité, rafale de market data, migration de page, interruption). Un système peut avoir une latence médiane excellente et perdre de l'argent parce que 0,1 % de ses ordres partent trop tard. Tout le cours tourne autour d'une question : **comment réduire, mesurer et prouver cette queue de distribution sans introduire de risque système ?**

> **Avertissement**
> Les réglages présentés (isolation de cœurs, désactivation de C-states, `isolcpus`, `nohz_full`, `mlock`, huge pages, politiques NUMA, fréquence, mitigations) modifient le comportement d'une machine et parfois sa sécurité ou sa stabilité. Ne les appliquez jamais à l'aveugle sur une machine de production ou mutualisée : testez sur une machine dédiée, documentez chaque changement, mesurez avant/après et vérifiez les exigences de sécurité, de conformité et de support de votre plateforme. Les chiffres cités sont des ordres de grandeur : votre matériel, votre noyau et votre charge décident.

**Durée** : environ 43 h de contenu structuré, TP inclus (5 jours intensifs), dont un préliminaire de 1 h 30 à 2 h pour les bases CPU, plus 1 h 30 d'examen. **Niveau** : avancé, avec un chapitre 0 de mise à niveau progressive. **Dernière mise à jour éditoriale** : décembre 2026.

**Prérequis** : Linux en ligne de commande, notions de C/C++ (variables, pointeurs, compilation), idées générales sur le réseau et les processus. Aucune connaissance préalable de microarchitecture, de pagination, de NUMA ou de `perf` n'est supposée : le chapitre **0 : Préliminaires** introduit binaire/hexadécimal et unités, pipeline, caches, TLB, noyau/utilisateur, IRQ, NUMA et la lecture de `lscpu`, `numactl -H` et `perf stat`. Si vous êtes déjà à l'aise avec ces notions, parcourez le P.12 (auto-évaluation) pour vérifier vos acquis et passez directement au Module 1.

## Comment utiliser ce support

Chaque chapitre suit la même structure : objectifs, mécanismes expliqués, chiffres et formules, exemples de configuration ou de code, pièges, travail pratique guidé, questions de compréhension et éléments de réponse. Les modules 2 à 8 commencent par un bloc **Prérequis et vocabulaire** qui redéfinit les termes nécessaires avant de plonger dans le mécanisme, et leurs programmes/commandes sont accompagnés d'une **lecture pas à pas** (ce que fait chaque ligne, comment lire la sortie, ce qu'il faut mesurer). Les TP supposent un **serveur de test dédié** (idéalement deux sockets NUMA, ou au minimum un CPU avec plusieurs cœurs et SMT configurable), un accès `root`, Linux récent (6.x) et la possibilité de redémarrer avec des paramètres de noyau modifiés. Sur une VM cloud, de nombreux réglages (gouverneur, C-states, TLB, BIOS, isolation) sont masqués ou contrôlés par l'hôte : les TP restent utiles pour comprendre et mesurer, mais les résultats ne sont pas représentatifs d'un serveur bare metal.

Suggestion de progression : lisez le chapitre 0 en entier sans chercher à tout mémoriser, puis gardez-le ouvert comme glossaire de poche. Abordez ensuite les modules dans l'ordre ; chaque module réutilise explicitement les notions du précédent. Pour une session intensive de 5 jours, comptez une demi-journée pour le chapitre 0 et les rappels Linux/outils, puis environ une demi-journée par module, TP compris.

Outils utilisés : `gcc`/`clang`/`g++`, `perf`, `cpupower`, `turbostat`, `numactl`, `numastat`, `taskset`, `chrt`, `lstopo`, `lscpu`, `ethtool`, `trace-cmd`, `bpftrace`, `stress-ng`, `sysstat`. Vérifiez versions et provenance avant de les installer.

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **0 : Préliminaires : les bases CPU indispensables** | Binaire/hexadécimal et unités, cœurs/SMT/socket/CCD, registres et instructions, pipeline, exécution dans le désordre, branches, caches, pagination/TLB, noyau/utilisateur et IRQ, NUMA, lecture de `lscpu`/`numactl -H`/`perf stat` | : (manipulations guidées P.11) |
| **1 : Latence, débit et déterminisme** | Tick-to-trade, percentiles, jitter, TSC, méthodologie de mesure | TP 1 : banc de mesure de latence et d'histogramme |
| **2 : Microarchitecture et topologie** | Pipeline, exécution dans le désordre, prédiction de branches, SMT, topologie NUMA/LLC, mitigations | — |
| **3 : Caches et localité** | Hiérarchie, cohérence, false sharing, alignement, structures, prefetch | TP 2 : cache, alignement, false sharing |
| **4 : TLB et pagination** | Traduction d'adresses, TLB, page walks, huge pages, THP, shootdowns | TP 3 : TLB, 4 Ko vs 2 Mo vs 1 Go |
| **5 : NUMA, allocation et politiques mémoire** | First-touch, `mbind`, `set_mempolicy`, huge pages par nœud, allocateurs, `mlock` | TP 4 : NUMA, first-touch et politiques |
| **6 : Ordonnancement, isolation et IRQ** | EEVDF, temps réel, affinité, `isolcpus`, `nohz_full`, `rcu_nocbs`, IRQ, polling | TP 5 : isolation, bruit système et IRQ |
| **7 : Fréquence, énergie, BIOS et politiques** | P-states, C-states, governors, turbo, fréquence uncore, SMT, BIOS, mitigations | — |
| **8 : Cohérence, concurrence et communication** | Modèle mémoire, atomics, ring buffers, contention, false sharing, NIC/DMA | — |
| **9 : Mesure, profilage et chasse aux latences** | `perf`, PMU, top-down, tracing, histogrammes, coordination, études de cas | — |
| **10 : Concevoir un chemin critique HFT** | Architecture de bout en bout, kernel bypass, NIC, horloges, risque, validation | TP 6 : audit serveur et budget tick-to-trade |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent également un glossaire (A), des checklists et modèles de rapport (B), une bibliographie de sources primaires (C) et un formulaire d'ordres de grandeur et d'aide-mémoire (D).

## Les principes directeurs

1. **Mesurer avant de régler.** Un réglage non mesuré est une croyance. Définissez la métrique, le point de mesure, la charge et le percentile avant de toucher à quoi que ce soit.
2. **La queue de distribution est le produit.** Optimisez p99.9 et le jitter, pas la moyenne d'un benchmark propre.
3. **Un seul changement à la fois.** Sans baseline et sans isolement des variables, vous ne saurez pas ce qui a amélioré ou dégradé le système.
4. **Le déterminisme se construit par soustraction.** Moins d'interruptions, moins d'allocations, moins de partage, moins de migrations, moins de travail non borné sur le chemin critique.
5. **La localité est reine.** Données, code, piles, buffers et interruptions doivent être sur le bon nœud NUMA, le bon cache, le bon cœur, au bon moment.
6. **La pagination est un impôt invisible.** Un TLB miss ou un page fault sur le chemin critique coûte des centaines à des milliers de cycles ; préparez, pré-allouez, pré-touchez.
7. **La concurrence coûte cher.** Ce qui est partagé entre cœurs se paie en cohérence de cache, en invalidation et en attente. Préférez le découpage par cœur et le passage de messages.
8. **La politique système fait partie du code.** Governor, C-states, SMT, IRQ, mitigations et BIOS changent la latence autant qu'une optimisation algorithmique.
9. **Sécurité et latence se arbitrent explicitement.** Désactiver une mitigation ou SMT n'est pas anodin : décision documentée, périmètre dédié, compensation.
10. **La preuve avant l'opinion.** Conservez les configurations, les versions, les histogrammes, les compteurs et les conditions de mesure. Un résultat reproductible vaut mieux qu'un ressenti.

## Édition décembre 2026 : ce qui compte pour ce cours

| Sujet | État pratique | Impact |
|---|---|---|
| Noyaux Linux 6.x | EEVDF, `madvise(MADV_COLLAPSE)`, cgroup v2 mature, `io_uring`, sched_ext en progression | Le ordonnanceur et les politiques mémoire évoluent ; vérifiez le comportement sur votre noyau, ne copiez pas des recettes de 2018 |
| CPU serveurs | Multiples CCD/CCX, LLC non inclusive, 5 niveaux de pagination possibles, 1 Go de pages géantes, SMT | La topologie et le partage de LLC déterminent la latence ; mesurez la topologie réelle avec `lscpu -e` et `lstopo` |
| Mitigations | KPTI, Spectre/Meltdown, MDS/TAA, Retbleed, BHI, GDS/RFDS et successeurs | Leur coût dépend de la charge ; les désactiver est une décision de sécurité, pas un réglage de performance anodin |
| Réseau | NIC 100/200/400 GbE, PTP matériel, RSS/flow steering, kernel bypass (DPDK, OpenOnload/ef_vi, RDMA) | Le chemin réseau et PCIe est souvent le premier poste du budget ; sa localité NUMA compte autant que le CPU |
| Mesure | PMU précises, PEBS/IBS, `perf` top-down, eBPF, horodatage NIC | On peut mesurer finement, mais l'instrumentation elle-même perturbe : choisissez le point de mesure et le coût |
| Menaces | Attaques par canaux auxiliaires, microarchitecture et supply chain | Un serveur de trading est une cible de valeur ; sécurité physique, accès, firmware et mises à jour font partie du système |

> **À retenir**
> - Ce cours vous apprend à **expliquer** une latence par ses causes matérielles et système, puis à la **mesurer** et à la **réduire** sans casser le déterminisme.
> - Les gains les plus rentables viennent rarement d'une micro-optimisation isolée : ils viennent de la suppression des pages faults, des migrations, des interruptions, des partages de cache et des blocages sur le chemin critique.
> - Chaque réglage doit être accompagné de sa justification, de son coût (sécurité, énergie, complexité) et de sa mesure.
<!-- DETAIL:FIN -->
