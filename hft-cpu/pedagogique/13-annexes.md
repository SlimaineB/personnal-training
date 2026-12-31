# Annexes — Glossaire, checklists, formulaire et corrigés

> [← Examen final](12-examen-final.md) · [Index](README.md)

## 📖 Comment utiliser ces annexes

- **Annexe A** : le dictionnaire de poche de la latence et du déterminisme. Si un terme te bloque en relisant un module, reviens ici.
- **Annexe B** : les checklists et modèles à copier avant un audit serveur, un audit de chemin critique, un dimensionnement ou un post-mortem d'incident.
- **Annexe C** : les sources primaires (manuels constructeurs, documentation noyau, livres, articles) pour vérifier un comportement selon ta génération de CPU et ta version de noyau.
- **Annexe D** : le formulaire, les ordres de grandeur, l'aide-mémoire des commandes par thème et les règles de décision à relire la veille de l'examen.
- **Annexe E** : les corrigés des six TP, des trois parties de l'examen final et des deux études de cas.

> ⚠️ **Avertissement** : les valeurs chiffrées (cycles, ns, µs, tailles de cache, portée du TLB, fréquences) sont des **ordres de grandeur** qui dépendent du CPU, du microcode, du BIOS, du noyau, de la charge et de la configuration. Les commandes et réglages (`isolcpus`, `nohz_full`, `rcu_nocbs`, IRQ, governor, THP, MSR, BIOS) se manipulent **sur un serveur de test dédié**, jamais à l'aveugle sur une machine de production ou mutualisée. Les corrigés donnent la **démarche** et le **raisonnement** ; adapte toujours au matériel que tu mesures.

---

## Annexe A — Glossaire

| Terme | Définition |
|---|---|
| **Acquire / Release** | Ordres mémoire C++ : `release` publie les écritures précédentes ; `acquire` garantit que les écritures publiées sont visibles avant les accès suivants. |
| **Affinité (CPU)** | Contrainte imposant qu'un thread s'exécute sur un ensemble de CPU donnés (`sched_setaffinity`, `taskset`). |
| **Anneau (ring buffer)** | File circulaire de taille fixe ; en version SPSC, un seul producteur et un seul consommateur évitent les verrous. |
| **Backpressure** | Politique appliquée quand une file est pleine : bloquer, abandonner des messages, ralentir l'amont ou alerter. |
| **Bandwidth (bande passante mémoire)** | Débit de transfert entre mémoire et CPU ; à ne pas confondre avec la latence. |
| **Batch** | Regroupement de plusieurs messages ou opérations pour amortir un coût fixe (publication, syscall, branche). |
| **Bimodal** | Distribution de latence présentant deux modes (par exemple rapide et lent), souvent révélatrice d'un chemin alternatif ou d'un événement périodique. |
| **Branche imprévisible** | Branche dont le résultat ne peut être prédit par le prédicteur matériel, provoquant un vidage partiel du pipeline. |
| **Busy-poll** | Attente active d'un événement (paquet, message) sans dormir, pour supprimer le coût de réveil et d'ordonnancement. |
| **Cache line (ligne de cache)** | Unité de transfert des caches, généralement 64 octets sur x86 ; deux variables sur la même ligne peuvent se partager involontairement. |
| **Carnet d'ordres (order book)** | Structure de données maintenant les ordres d'achat et de vente par prix ; sa mise à jour est souvent le cœur du hot path HFT. |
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
| **IPC (instructions par cycle)** | Rapport instructions/cycles ; utile mais ambigu (dépend de la charge, des dépendances et de la fréquence). |
| **Jitter** | Variation de la latence autour de sa valeur attendue ; la queue et le jitter comptent plus que la moyenne. |
| **Kernel bypass** | Voir DPDK / kernel bypass. |
| **KPTI** | *Kernel Page Table Isolation* : séparation des tables de pages noyau/utilisateur contre Meltdown ; coût sur les transitions et appels système. |
| **LLC** | *Last-level cache*, souvent L3, partagé par plusieurs cœurs ; sa portée et son inclusivité varient selon le CPU. |
| **`MADV_HUGEPAGE` / `MADV_COLLAPSE`** | Conseils THP : promotion d'une plage en pages de 2 Mo, et repliement synchrone explicite (coûteux) via `madvise(2)`. |
| **`mbind` / `set_mempolicy`** | Appels Linux fixant la politique NUMA d'une plage ou du thread (`MPOL_BIND`, `MPOL_PREFERRED`, `MPOL_INTERLEAVE`, etc.). |
| **MESI / MOESI** | Protocoles d'états de lignes de cache (Modified, Exclusive, Shared, Invalid, Owned). |
| **Mitigations** | Correctifs matériels/logiciels contre les attaques de type Spectre/Meltdown (KPTI, IBRS, retpoline, etc.) ; coût variable sur les transitions. |
| **`mlock` / `mlockall`** | Verrouillage de pages en RAM pour empêcher le swap et l'expulsion ; ne fixe pas le placement NUMA. |
| **mmap** | Projection d'un fichier ou de mémoire anonyme dans l'espace virtuel ; défauts de page et page cache possibles. |
| **NIC** | Carte réseau ; son placement PCIe, son pilote, ses files et son mode de polling/IRQ déterminent la latence d'ingestion. |
| **NMI** | *Non-maskable interrupt* : interruption matérielle que le CPU ne peut pas masquer (watchdog, profiling, erreurs) ; source de bruit difficile à éliminer. |
| **`nohz_full`** | Mode sans tick pour des CPU isolés exécutant un seul thread ; réduit les interruptions de timer. |
| **NPS / SNC** | Modes de découpage NUMA d'un socket (AMD NPS, Intel SNC) qui changent la granularité et les distances mémoire. |
| **NUMA** | Architecture mémoire non uniforme : chaque socket a ses contrôleurs et banques ; les accès distants sont plus lents. |
| **Page fault** | Exception déclenchée lors d'un accès à une page non mappée ou non résidente ; mineur (résidence à établir) ou majeur (I/O disque). |
| **Page walk** | Parcours des tables de pages par le matériel pour traduire une adresse virtuelle en l'absence d'entrée TLB. |
| **Percentile (p99, p99.9)** | Valeur en dessous de laquelle se situent 99 % / 99,9 % des observations ; mesure de la queue d'une distribution. |
| **PMU / PEBS** | Compteurs matériels de performance du CPU / échantillonnage précis des événements (mémoire, branches) exploité par `perf`. |
| **Prefetch** | Chargement anticipé d'une ligne de cache, par le matériel (motifs réguliers) ou par instruction logicielle. |
| **P-state / HWP** | État fréquence/tension ; HWP (Intel Speed Shift) permet au matériel de gérer les transitions plus finement. |
| **`rcu_nocbs`** | Déport des callbacks RCU hors des CPU listés, pour éviter des réveils sur les cœurs isolés. |
| **RFO** | *Read For Ownership* : lecture d'une ligne en vue de l'écrire exclusivement, déclenchant l'invalidation des autres copies. |
| **RPS / XPS** | Répartition logicielle des paquets reçus (RPS) et des émissions (XPS) entre files/cœurs, configurables par `sysfs`. |
| **SCHED_DEADLINE** | Classe d'ordonnancement Linux basée sur un budget d'exécution et une échéance par période. |
| **SCHED_FIFO** | Ordonnancement temps réel POSIX : un thread de priorité donnée s'exécute jusqu'à ce qu'il bloque ou cède à une priorité supérieure. |
| **SMT** | Simultaneous multithreading : deux threads logiques partagent les ressources d'un cœur physique. |
| **SPSC / MPMC** | Single-producer single-consumer / multi-producer multi-consumer : modèles de files concurrentes de complexités très différentes. |
| **Steal time** | Temps CPU volé à une machine virtuelle par l'hyperviseur ; explique une partie du jitter en VM/cloud. |
| **Swap** | Espace d'échange sur disque ; indésirable pour un système à faible latence (défauts majeurs, latence imprévisible). |
| **TMA (top-down)** | Méthode d'analyse des compteurs CPU classant le temps en frontend, backend, bad speculation, retiring. |
| **THP** | *Transparent Huge Pages* : allocation automatique par le noyau de pages de 2 Mo lorsque c'est possible. |
| **Tick** | Interruption périodique de l'ordonnanceur ; `nohz`/`nohz_full` la suppriment sur les CPU inactifs ou isolés. |
| **Tick-to-trade** | Latence entre la réception d'un signal marché et l'envoi effectif de l'ordre ; la métrique de bout en bout du cours. |
| **TLB** | Cache matériel des traductions d'adresses ; sa portée est limitée, d'où l'intérêt des huge pages. |
| **TLB shootdown** | Invalidation des traductions TLB sur plusieurs cœurs via IPI après modification des tables de pages. |
| **TSC** | *Time Stamp Counter* x86, compteur de cycles ; utile pour mesurer, à condition de vérifier stabilité et synchronisation. |
| **Turbo / throttling** | Augmentation opportuniste de fréquence puis réduction sous contraintes thermiques/électriques ; source d'incertitude. |
| **`turbostat`** | Outil Intel mesurant fréquences réelles, C-states, consommation et températures. |
| **TX ring / RX ring** | Anneaux de descripteurs de la NIC pour l'émission et la réception ; leur taille et leur état expliquent attentes et drops. |
| **Uncore** | Partie du CPU hors cœurs (LLC, contrôleurs mémoire, interconnexions) ; sa fréquence influe aussi sur la latence. |
| **Volatile** | Qualificatif C/C++ empêchant certaines optimisations d'accès, mais sans garantie d'atomicité ni de synchronisation inter-threads. |
| **Warm-up** | Phase d'échauffement des caches, du TLB, du code et des files avant de mesurer ou de trader. |

---

## Annexe B — Checklists et modèles

### B.1 Checklist d'audit d'un serveur de latence

**Matériel et firmware**

- [ ] Modèle CPU exact, nombre de cœurs/threads, SMT actif ou non, microcode, révision.
- [ ] Nombre de sockets, topologie NUMA (`numactl -H`), mode NPS/SNC, distances.
- [ ] Fréquence de base, fréquence maximale, enveloppe thermique, refroidissement.
- [ ] Mémoire : quantité, canaux peuplés, vitesse, erreurs ECC, alignement des barrettes.
- [ ] Cartes réseau : modèle, firmware, pilote, interface PCIe (socket/CCD), SR-IOV/VF.
- [ ] BIOS/UEFI : version, profil d'alimentation, turbo, C-states, SMT, VT-d/IOMMU, Secure Boot, ventilation.
- [ ] Accès BMC/IPMI : réseau dédié, authentification forte, journalisation, firmware à jour.

**Noyau et système**

- [ ] Version du noyau, paramètres de boot (`/proc/cmdline`), `isolcpus`, `nohz_full`, `rcu_nocbs`, `irqaffinity`, C-states.
- [ ] Governor, `intel_pstate`/`amd-pstate`, EPP, turbo, fréquence observée sous charge.
- [ ] THP (mode, defrag), `khugepaged`, HugePages (pool total/libre/par nœud), overcommit.
- [ ] Swap activé ? `swappiness`, limites `mlock` (`RLIMIT_MEMLOCK`, systemd), `numa_balancing`.
- [ ] `irqbalance` actif ou configuré ; affinité des IRQ de la NIC, du stockage, des timers.
- [ ] Tâches système et kthreads susceptibles de s'exécuter sur les cœurs critiques.
- [ ] Profils `tuned`, limites systemd, services non essentiels désactivés.
- [ ] Journalisation, sauvegardes, supervision : coût et placement.
- [ ] État des mitigations CPU, politique de sécurité, mises à jour.

**Application**

- [ ] Affinité des threads, priorités, politique d'ordonnancement, `mlock`.
- [ ] Placement NUMA des buffers, first-touch, pools pré-alloués, absence d'allocation dynamique dans le hot path.
- [ ] Taille et alignement des structures chaudes, absence de false sharing, files SPSC bornées.
- [ ] Appels système sur le hot path, E/S, logs, exceptions, verrous.
- [ ] Horodatage, mesure bout en bout, coordinated omission, warm-up, gestion des pics.
- [ ] Mécanisme de backpressure, reprise, réconciliation, limites de risque.
- [ ] Plan de déploiement/rollback, version du binaire et de la configuration, tests post-démarrage.

### B.2 Checklist d'audit d'un chemin critique

**De la NIC au thread**

- [ ] Modèle/firmware/pilote NIC, emplacement PCIe et proximité socket/CCD, SR-IOV/VF documentés.
- [ ] Taille des RX/TX rings, coalescence/interrupt moderation, mode polling ou IRQ, RSS/RPS/XPS.
- [ ] IRQ de la NIC, du stockage et des timers routées hors des cœurs critiques (`/proc/interrupts`) ; `irqbalance` maîtrisé.
- [ ] Threads épinglés sur les bons cœurs, SMT maîtrisé, priorités et politique d'ordonnancement explicites, `mlock` effectif.
- [ ] Démarrage : pages pré-touchées, buffers pré-alloués, warm-up terminé, aucune allocation ni défaut de page ensuite.

**Chemin mémoire et données**

- [ ] Placement NUMA des buffers et des files vérifié (`numa_maps`), first-touch local ou politique `mbind` explicite.
- [ ] Structures chaudes compactes, alignées, sans false sharing ; compteurs par cœur ou par shard.
- [ ] Files SPSC bornées, politique de backpressure explicite, pas de verrou dans le hot path.
- [ ] Stratégie TLB : pages de 4 Ko, THP ou hugetlbfs, pré-touche, répartition par nœud, pic de compaction testé.
- [ ] Appels système, logs, I/O, exceptions et libérations mémoire absents du hot path.

**Temps et mesure**

- [ ] TSC stable (`constant_tsc`, `nonstop_tsc`) ou horloge monotone ; coût de l'horodatage mesuré.
- [ ] Synchronisation des horloges (PTP/NTP) et définition des points de mesure (timestamp NIC matériel vs logiciel).
- [ ] Latence bout en bout mesurée, pas seulement par étage ; coordinated omission exclue (générateur ouvert) ; histogrammes et queue.

**Exploitation**

- [ ] Supervision et logs sur des cœurs dédiés ; alertes p99.9, files, pertes, fréquence, température.
- [ ] Runbook d'incident, procédure de mode sûr et rollback testés ; version binaire/configuration tracée.

### B.3 Checklist de dimensionnement et de validation

- [ ] Définir le SLO : p50, p99, p99.9, p99.99 et max, par étage **et** bout en bout, avec la définition exacte des points de mesure.
- [ ] Identifier le plancher physique (propagation, réseau, colocation) avant de fixer la marge logicielle.
- [ ] Établir une baseline reproductible : même CPU/microcode/BIOS/noyau, même governor/fréquence, même charge, même warm-up.
- [ ] Répartir un budget par étage avec une marge explicite pour les rafales, les événements système et la variabilité matérielle ; ne jamais sommer des percentiles par étage.
- [ ] Dimensionner files et rings sur le pic, pas sur la moyenne : débit × temps de séjour (Little), taux d'occupation, backpressure.
- [ ] Tester par paliers (×2, ×4) jusqu'à saturation ; mesurer latence, débit, pertes, occupation des files et stabilité.
- [ ] Répéter les runs, comparer les histogrammes et les compteurs (`IPC`, `LLC-load-misses`, `dTLB-load-misses`, `page-faults`, migrations, context switches), vérifier fréquence et température.
- [ ] Ne changer qu'un facteur à la fois, valider en pré-production, documenter le gain, le coût, le risque et le rollback.
- [ ] Vérifier la dérive sur 24 h (fuite, fragmentation, thermique) et intégrer la sécurité (mitigations, BIOS, BMC, IOMMU) à l'audit.

### B.4 Runbook d'incident « pics de latence »

1. **Qualifier** : depuis quand, à quelle fréquence, quelle métrique, quel impact (ordres retardés/rejetés, perte, dégradation), corréler avec les changements récents.
2. **Sécuriser** : si un risque de trading existe, appliquer la politique de mode sûr et préserver les journaux et les traces minimales.
3. **Collecter sans aggraver** : métriques agrégées par cœur, `turbostat`, `perf stat` court, `trace-cmd`/`bpftrace` ciblé, `dmesg`, état réseau, sans lancer de profileur lourd sur le hot path.
4. **Identifier la couche** : réseau/venue, IRQ/ordonnanceur, fréquence/thermique, mémoire/TLB/THP, allocation, verrou, code applicatif, mesure biaisée.
5. **Hypothèse et test** : un seul changement à la fois si possible, comparer avec une baseline, répéter.
6. **Corriger/mitiger** : appliquer le correctif ou la mitigation (routage IRQ, rollback, redémarrage contrôlé, ajustement de configuration), avec validation.
7. **Clore** : cause racine, chronologie, impact, actions, prévention, mise à jour des runbooks et des tests.

### B.5 Modèle de rapport d'incident de latence

```text
Titre / date / auteur / sévérité / service / machine / version :

1. Symptôme et impact
   - Depuis quand, fréquence, métrique (p50/p99/p99.9/max), ordres retardés/rejetés, perte.
   - Chronologie et corrélation avec les changements récents, déploiements, sauvegardes, charge.

2. Question et hypothèse
   - Ce que l'on cherche à prouver ; hypothèses retenues et écartées.

3. Environnement
   - Machine / VM, CPU, microcode, BIOS, noyau, versions des bibliothèques.
   - Topologie NUMA, SMT, NIC, pilotes, PCIe.
   - Configuration : governor, turbo, C-states, isolcpus/nohz_full/rcu_nocbs, THP, IRQ, tuned.

4. Charge et protocole
   - Type, taille des messages, débit moyen/pointe, durée, warm-up, données.
   - Points de mesure, horloge, ordonnancement des variantes, répétitions.
   - Outils et surcoût estimé de l'instrumentation.

5. Résultats
   - Tableaux : p50, p99, p99.9, p99.99, max par étage et de bout en bout.
   - Débit, pertes, occupation des files.
   - Compteurs CPU/mémoire/IRQ/ordonnanceur significatifs (IPC, LLC, dTLB, page-faults, migrations).

6. Analyse
   - Où est la queue ? Causes identifiées, preuves, hypothèses restantes.
   - Limites de la mesure, facteurs non contrôlés.

7. Décision et suites
   - Action, gain observé, coût, risque, réversibilité, rollback.
   - Prévention, mise à jour des runbooks et des tests, prochaine expérience.
```

### B.6 Modèle de budget tick-to-trade

| Étage | p50 cible | p99 cible | p99.9 cible | Mesuré p50 | Mesuré p99 | Mesuré p99.9 | Écart / cause |
|---|---:|---:|---:|---:|---:|---:|---|
| Propagation + switch | | | | | | | |
| Réception NIC | | | | | | | |
| Décodage | | | | | | | |
| Carnet / état | | | | | | | |
| Décision / risque | | | | | | | |
| Encodage + émission | | | | | | | |
| **Bout en bout** | | | | | | | |

**Règles** : les cibles par étage ne s'additionnent pas arithmétiquement pour donner un percentile global ; mesure toujours le total de bout en bout. Laisse une marge explicite pour les rafales, les événements système et la variabilité matérielle. Documente la définition exacte des points de mesure (timestamp matériel NIC, timestamp logiciel, etc.).

---

## Annexe C — Bibliographie et sources primaires

Les sources primaires (manuels constructeurs, documentation du noyau, spécifications) priment sur les articles de blog, souvent datés ou simplifiés. Vérifie toujours la version et la date.

### Manuels et documentation constructeur

- **Intel 64 and IA-32 Architectures Software Developer's Manual** (SDM), volumes 3A/3B/3C : pagination, caches, cohérence, MSR, performances. Publication et mises à jour régulières sur le site Intel Developer.
- **Intel Intrinsics Guide** : référence des instructions SIMD et des intrinsics ; utile pour le prefetch, les stores non temporels, `rdtscp`.
- **AMD64 Architecture Programmer's Manual**, volumes 1-3 : architecture, pagination, caches, `MONITOR`/`MWAIT`, MSR ; les modes NPS et la topologie EPYC sont aussi documentés dans les guides de tuning AMD (EPYC Tuning Guide, selon génération).
- **ARM Architecture Reference Manual** et *Arm Neoverse* tuning guides, pour les architectures ARM et le modèle mémoire faible.
- **Documentation des cartes réseau** (Mellanox/NVIDIA ConnectX, Intel E810, Solarflare/Xilinx Onload) : timestamps matériels, RSS/RFS, SR-IOV, VFIO, modes de polling ; les manuels et release notes du pilote sont la référence.

### Livres

- **Brendan Gregg**, *Systems Performance: Enterprise and the Cloud*, 2e édition, Pearson, 2020. Méthodologie USE, CPU, mémoire, réseau, outils Linux, traces.
- **Brendan Gregg**, *BPF Performance Tools*, Addison-Wesley, 2019. `bpftrace`, eBPF, traçage en production.
- **Ulrich Drepper**, *What Every Programmer Should Know About Memory*, 2007. Référence classique sur la hiérarchie mémoire, caches, cohérence, prefetch ; certaines parties (matériel, coûts) ont évolué depuis, mais les mécanismes restent utiles.
- **Agner Fog**, manuels de microarchitecture, optimisation C++ et instruction tables (agner.org/optimize). Très détaillés sur les caches, le pipeline et les latences d'instructions.
- **Denis Bakhvalov**, *Performance Analysis and Tuning on Modern CPUs*, 2020 (édition en ligne). Méthodes top-down, compteurs, étude de cas.
- **Anthony Williams**, *C++ Concurrency in Action*, 2e édition, Manning, 2019. Modèle mémoire, atomics, files, conception concurrente.
- **Maurice Herlihy, Nir Shavit**, *The Art of Multiprocessor Programming* : verrous, files concurrentes, consensus, algorithmes sans verrou.
- **Paul McKenney**, *Is Parallel Programming Hard, And, If So, What Can You Do About It?* : RCU, mémoire, concurrence, gratuit en ligne.
- **Daniel P. Bovet, Marco Cesati**, *Understanding the Linux Kernel* (éditions anciennes) : pour les mécanismes de pagination et d'ordonnancement, à compléter par la documentation récente du noyau.
- **Martin Kleppmann**, *Designing Data-Intensive Applications* : pour le contexte système distribué, la cohérence et les compromis, en complément.

### Documentation du noyau Linux et outils

- **Documentation du noyau** (`docs.kernel.org`) : `admin-guide/`, `scheduler/`, `vm/`, `trace/`, `RCU/`, `cputopology`, `isolcpus`, `nohz_full`, `cgroup-v2`, `damon`, `mm/`.
- **Pages de manuel** (man7.org) : `perf`, `numactl`, `numastat`, `taskset`, `chrt`, `sched(7)`, `membarrier(2)`, `mbind(2)`, `set_mempolicy(2)`, `mlock(2)`, `madvise(2)`, `mmap(2)`, `perf_event_open(2)`, `io_uring(7)`.
- **perf wiki** : tutoriels, événements, exemples `perf stat`, `perf record`, `perf c2c`, `perf mem`.
- **`trace-cmd` et `ftrace`** : documentation du noyau et pages de manuel ; `Documentation/trace/`.
- **`bpftrace`** : repository et documentation officielle (bpftrace), exemples de one-liners.
- **`iptraf-ng`/`ethtool`/`iproute2`/`ss`** : pages de manuel et documentation des distributions.
- **systemd** : `systemd.resource-control(7)`, `systemd.exec(7)` pour `LimitMEMLOCK`, `CPUAffinity`, `AllowedCPUs`, cgroups.

### Modèle mémoire et langages

- **ISO/IEC 14882 (C++)**, chapitre *Multi-threaded executions and data races* et `atomics` ; brouillons publics sur `eel.is/c++draft`.
- **cppreference.com** : `std::memory_order`, `std::atomic`, `std::atomic_thread_fence`, `std::jthread`, `std::barrier`, `std::latch` ; références pratiques mais vérifier le standard applicable.
- **Programmation Linux** : `man 7 pthreads`, `pthread_setaffinity_np`, `pthread_attr_setinheritsched`, `sched_setattr`, `sched(7)` ; `seccomp`, capabilities, `prctl`, pour les aspects sécurité et privilèges.
- **Go, Java, Rust** : les modèles mémoire de ces langages (Rust `std::sync::atomic`, `Ordering` ; Java JMM ; Go memory model) ne se transposent pas directement au C++ ; lisez les spécifications du langage utilisé.

### Articles et conférences

- **Gil Tene**, *How NOT to Measure Latency* (talk et articles associés) : coordinated omission, percentiles, mesure de la queue.
- **Paul E. McKenney**, articles et talks sur RCU, `nohz_full`, le déterminisme Linux et *real-time*.
- **Andreia Oportot / équipes performance Intel et AMD**, *tuning guides* Serveur, publications sur les topologies NPS, le cache et les interconnexions.
- **Brendan Gregg**, site et blog (brendangregg.com) : méthodologie, outils, études de cas.
- **LWN.net** : articles de fond sur l'ordonnancement (EEVDF), la mémoire, les cgroups, les noyaux temps réel ; bonne source pour comprendre les évolutions.
- **Papers de microarchitecture** : actes ISCA/MICRO/HPCA sur les caches, le prefetch, les TLB et les interconnexions ; pour aller au-delà des manuels constructeurs.
- **Blogs de places de marché et de fournisseurs HFT** : à lire avec prudence (contexte commercial, versions, matériel) ; utiles pour des ordres de grandeur et des retours d'expérience.

### Normes, sécurité et conformité

- **NIST SP 800-53 / 800-190** (sécurité des systèmes et des conteneurs) pour le vocabulaire de conformité ; **CIS Benchmarks** pour Linux et Kubernetes.
- **Documentation des vulnérabilités CPU** : `/sys/devices/system/cpu/vulnerabilities/`, notes constructeurs et noyau (Spectre/Meltdown, MDS, L1TF, Retbleed, etc.) ; les pages `Documentation/admin-guide/hw-vuln/` du noyau sont la référence d'exploitation.
- **PTP/IEEE 1588**, **NTP** : pour la synchronisation d'horloges et la mesure de bout en bout ; les documents de la NIC et du switch précisent les capacités de timestamping matériel.

> **Méthode de lecture** : quand un article et un manuel constructeur se contredisent, le manuel et la mesure sur le matériel cible priment. Note la date, la version du CPU, du microcode, du noyau et des bibliothèques : une optimisation valable sur une génération peut être contre-productive sur la suivante.

---

## Annexe D — Formulaire et aide-mémoire

### D.1 Formules et ordres de grandeur

**Ordres de grandeur matériels (à vérifier sur ton matériel)**

| Élément | Ordre de grandeur | Remarque |
|---|---|---|
| Cycle CPU à 3 GHz | ≈ 0,33 ns | 1 µs ≈ 3 000 cycles |
| L1 data | 4-6 cycles | taille typique 32-64 Ko |
| L2 | 12-18 cycles | 0,5-2 Mo |
| L3 / LLC | 40-80 cycles | 16-128 Mo, partagée |
| DRAM locale | 80-130 ns | ≈ 200-400 cycles |
| DRAM distante (NUMA) | 130-250 ns | selon interconnect |
| Ligne de cache x86 | 64 octets | parfois secteurs de 32 |
| Page standard | 4 Ko | 64 lignes de cache |
| Huge page | 2 Mo / 1 Go | TLB et pagination |
| Portée TLB 4 Ko | quelques Mo | ~1 500-2 000 entrées STLB |
| Portée TLB 2 Mo | plusieurs Go | ~2 000 × 2 Mo |
| TLB miss + page walk | dizaines à centaines de cycles | selon localité des tables |
| Propagation fibre | ≈ 5 µs/km | aller simple, indice ~1,47 ; v ≈ 204 000 km/s |
| Changement de contexte | ~1-5 µs | variable, mitigations comprises |
| Appel système simple | ~0,1-1 µs | variable, KPTI/Spectre |
| Ping-pong entre cœurs | dizaines à centaines de ns | intra-socket vs inter-socket |

**Formules et repères de calcul**

| Notion | Formule / repère | Piège / usage |
|---|---|---|
| **Cycles et temps** | `T = 1/f` ; `C = t × f` ; `t = C / f` | 3 GHz → 1 cycle ≈ 0,333 ns ; 1 µs ≈ 3 000 cycles. Utiliser la fréquence **réelle** au moment de la mesure (turbo variable). |
| **TSC** | `ΔTSC = TSC_fin − TSC_début` ; `t = ΔTSC / f_TSC` | Vérifier `constant_tsc`/`nonstop_tsc` ; la fréquence TSC n'est pas la fréquence du cœur. Utiliser `rdtscp`, mesurer le coût de la paire d'horodatages. |
| **IPC / CPI** | `IPC = instructions / cycles` ; `CPI = 1 / IPC` ; `t_cpu ≈ instructions / (IPC × f)` | Moyenne dépendante de la charge, des dépendances et de la fréquence ; comparer à charge égale, sinon compléter par le top-down. |
| **Perte de fréquence** | À IPC égal : `t_new / t_old = f_old / f_new` | 3,8 → 3,1 GHz ≈ +22,6 % de temps ; 3,6 → 3,0 GHz = +20 %. Un throttling invisible dans les moyennes frappe la queue. |
| **Latence d'un étage** | `Δt = t_sortie − t_entrée` | Même horloge ou horloges synchronisées (PTP/NTP) ; documenter le point de mesure et l'incertitude. |
| **Débit** | `D = N / ΔT` ; pipeline strictement séquentiel : `D ≤ 1 / (t_prod + t_cons)` | Le parallélisme augmente le débit ; ne pas confondre débit et latence d'un message. |
| **Little** | `L = λ W` (nombre moyen dans le système = débit × temps de séjour) | Exemple : 1 M msg/s × 10 µs = 10 messages en vol. Dimensionner files et rings sur le pic, pas sur la moyenne. |
| **Occupation d'une file** | `ρ = λ / μ` (arrivée / service) | Quand λ → μ, la file s'allonge et la latence explose ; prévoir backpressure et taille de ring. |
| **Messages perdus** | `(N_émis − N_reçus) / N_émis` | À surveiller en rafale, avec drops NIC, drops de ring et timeouts. |
| **Percentile** | Plus petite valeur telle que `p %` des observations soient ≤ (ou interpolation : préciser la définition) | La moyenne est dominée par le cas courant ; suivre p99.9/p99.99/max et l'histogramme. **Ne jamais sommer des percentiles par étage** : le p99.9 du total n'est pas la somme des p99.9. |
| **Borne de Boole** | `P(au moins un étage dépasse son p99.9) ≤ Σ P(étage dépasse)` ; 6 étages → borne ≤ 0,6 % | Borne pessimiste seulement : les dépassements peuvent être corrélés ; mesure toujours le total bout en bout. |
| **Budget tick-to-trade** | `T_total = Σ temps des étages` pour un même événement ; cible par étage + marge rafales/système | Commencer par le plancher physique (propagation, réseau). Exemple : SLO 100 µs avec 40 µs de propagation → 60 µs de marge logicielle. |
| **Propagation** | `t = d / v`, `v = c / n ≈ 204 000 km/s` dans la fibre (n ≈ 1,47) | ≈ 4,9-5 µs/km aller simple ; l'aller-retour double. |
| **Coordinated omission** | Générateur ouvert à cadence fixe ; comparer `t_heure prévue` et `t_fin réelle` | Un générateur fermé ralentit avec le système et n'envoie pas les requêtes qui auraient dû s'accumuler : la queue mesurée est flatteuse. Compter les requêtes en retard/abandonnées. |
| **Cache** | Ligne = 64 o ; page 4 Kio = 64 lignes ; THP 2 Mio = 512 pages ; 1 Gio = 512 THP = 262 144 pages de 4 Kio | Le working set qui tient dans L1/L2/L3 est rapide ; au-delà, paliers et misses. `M`/`Mi` binaires (1 024²). |
| **Portée TLB** | `entrées TLB × taille de page` | ~1 500-2 000 entrées STLB : quelques Mo en 4 Kio, plusieurs Go en 2 Mio. Un TLB miss coûte un page walk (dizaines à centaines de cycles). |
| **Huge pages** | 2 Mio = 512 × 4 Kio ; 1 Gio = 512 × 2 Mio | Réduit les TLB misses, pas les cache misses. THP soumis à compaction/`khugepaged` ; hugetlbfs pré-réservé et déterministe. |
| **NUMA** | Local 80-130 ns ; distant 130-250 ns (et bande passante réduite) | Le first-touch décide du placement ; `numa_hit`/`numa_miss` ne mesurent pas les lectures distantes. |
| **Anneau (ring)** | Indices monotones : `utilisés = head − tail` ; `libres = N − (head − tail)` | Attention au modulo 2^64 (théorique) ; publier les données avec `release`/`acquire`, pas `relaxed`. |
| **Batch** | `coût par message ≈ coût_fixe / taille_lot + coût_variable` | Amortit les coûts fixes mais ajoute de la latence et retarde la visibilité. |
| **Fréquence et débit** | `cycles = temps × fréquence` ; à IPC constant, `t ∝ 1/f` | Turbo et throttling créent de la variance ; mesurer la fréquence soutenue sous charge. |

### D.2 Aide-mémoire des commandes par thème

**Topologie et matériel**

```bash
lscpu; lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE; lscpu -C
lstopo-no-graphics 2>/dev/null || lstopo
numactl -H; numastat; numastat -m; numastat -p <pid>
lspci -vvv | grep -i -E 'ethernet|network|infiniband' -A3
ethtool -i <if>; ethtool -k <if>; ethtool -l <if>; ethtool -x <if>
dmidecode -t bios -t system -t memory   # root, lecture seule
cat /proc/cmdline; uname -a
grep -m1 'model name' /proc/cpuinfo; grep -m1 microcode /proc/cpuinfo
```

**Affinité, ordonnancement et isolation**

```bash
taskset -pc <pid>; taskset -c 4-7 ./app
chrt -f -p 80 <pid>; chrt -f 80 ./app
sched_setaffinity(pid, ...); pthread_setaffinity_np(...)
ps -eo pid,psr,cls,rtprio,pcpu,comm --sort=-rtprio
cat /sys/devices/system/cpu/cpu4/topology/thread_siblings_list
cat /sys/devices/system/cpu/isolated; cat /sys/devices/system/cpu/nohz_full
```

**Fréquence, énergie et thermique**

```bash
cpupower frequency-info; cpupower frequency-set -g performance
cpupower idle-info; cpupower monitor
cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | sort | uniq -c
cat /sys/devices/system/cpu/intel_pstate/no_turbo
cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference
turbostat --interval 1
cat /sys/class/thermal/thermal_zone*/temp
cat /sys/devices/system/cpu/cpu*/thermal_throttle/*_throttle_count
```

**Mémoire, NUMA et huge pages**

```bash
grep -i -E 'mem|huge|swap' /proc/meminfo
cat /proc/sys/vm/overcommit_memory; cat /proc/sys/vm/swappiness
cat /proc/sys/kernel/numa_balancing
cat /sys/kernel/mm/transparent_hugepage/enabled; cat /sys/kernel/mm/transparent_hugepage/defrag
cat /proc/sys/vm/nr_hugepages; cat /proc/sys/vm/nr_overcommit_hugepages
grep -i huge /sys/devices/system/node/node*/meminfo
grep -E 'Vm|Hugetlb|AnonHuge|Rss' /proc/<pid>/smaps_rollup
cat /proc/<pid>/numa_maps
grep -E 'thp_|compact|numa_|pgfault|pgmajfault' /proc/vmstat
```

**Interruptions, bruit et ordonnancement**

```bash
cat /proc/interrupts; cat /proc/softirqs
cat /proc/irq/<n>/smp_affinity_list
systemctl status irqbalance
cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 60
trace-cmd record -e sched_switch -e sched_wakeup -e irq_handler_entry -e softirq_entry -- sleep 10
trace-cmd report
perf sched latency; perf sched timehist
```

**Mesure, profilage et PMU**

```bash
perf stat -e cycles,instructions,branches,branch-misses,cache-misses,LLC-load-misses,dTLB-load-misses,context-switches,cpu-migrations,page-faults -- taskset -c 4 ./app
perf record -F 999 -g --call-graph dwarf -- ./app; perf report --stdio
perf annotate --symbol=fn --stdio
perf c2c record -- ./app; perf c2c report --stdio
perf mem record -- ./app; perf mem report --stdio
strace -c -f ./app
```

**eBPF / bpftrace (échantillonnage léger et ciblé)**

```bash
bpftrace -l 'tracepoint:sched:*'
bpftrace -e 'tracepoint:sched:sched_switch { @[comm] = count(); }'
bpftrace -e 'profile:hz:99 { @[comm] = count(); }'   # profil 99 Hz, pas de rafale d'échantillons
```

**Réseau et files**

```bash
ip -s link show <if>; ss -s; ss -tinp
ethtool -S <if> | head -50
cat /sys/class/net/<if>/queues/rx-*/rps_cpus; cat /sys/class/net/<if>/queues/tx-*/xps_cpus
sysctl net.core.busy_poll net.core.busy_read net.core.rmem_max net.core.wmem_max
```

**sysctl et MSR (à manier avec précaution)**

```bash
sysctl net.core.busy_poll net.core.busy_read        # lecture
sysctl -w net.core.busy_poll=50                     # écriture à chaud : noter l'ancienne valeur !
# persistant : /etc/sysctl.d/99-hft.conf puis sysctl --system (relire le fichier avant redémarrage)
rdmsr -p 4 0x198                                    # IA32_PERF_STATUS, lecture (root, module msr)
wrmsr -p 4 0x199 0x...                              # ÉCRITURE MSR : très risquée, valeur spécifique au modèle
```

**Sécurité et intégrité**

```bash
cat /sys/devices/system/cpu/vulnerabilities/*
dmesg -T | tail -50
journalctl -k --since '1 hour ago'
```

### D.3 Fichiers et paramètres clés

| Fichier / paramètre | Rôle |
|---|---|
| `/sys/devices/system/cpu/isolated` | CPU retirés de l'ordonnanceur général (`isolcpus`) |
| `/sys/devices/system/cpu/nohz_full` | CPU en mode sans tick |
| `/sys/devices/system/cpu/cpu*/cpufreq/scaling_governor` | Governor de fréquence |
| `/sys/devices/system/cpu/intel_pstate/no_turbo` | Désactivation turbo Intel |
| `/sys/devices/system/cpu/cpu*/cpufreq/energy_performance_preference` | EPP (préférence performance/énergie) |
| `/sys/devices/system/cpu/cpu*/cpuidle/state*/` | États C et statistiques |
| `/sys/devices/system/cpu/cpu*/topology/thread_siblings_list` | Frère SMT du CPU |
| `/sys/devices/system/cpu/cpu*/thermal_throttle/` | Compteurs de throttling thermique |
| `/sys/devices/system/cpu/vulnerabilities/` | Mitigations actives |
| `/sys/kernel/mm/transparent_hugepage/enabled`, `defrag` | Mode THP global et compaction |
| `/proc/sys/vm/nr_hugepages`, `nr_overcommit_hugepages` | Pool de huge pages (ou par nœud) |
| `/sys/devices/system/node/node*/meminfo` | Huge pages et mémoire par nœud |
| `/sys/kernel/mm/hugepages/` | Pools hugetlb par taille de page |
| `/proc/sys/kernel/numa_balancing` | Migration automatique NUMA |
| `/proc/sys/vm/swappiness`, `overcommit_memory` | Politique mémoire |
| `/proc/<pid>/smaps_rollup` | Résumé mémoire par processus (RSS, huge pages) |
| `/proc/<pid>/numa_maps` | Placement NUMA détaillé, mapping par mapping |
| `/proc/interrupts`, `/proc/softirqs` | Compteurs d'IRQ et de softirqs par CPU |
| `/proc/irq/<n>/smp_affinity_list` | Affinité d'une IRQ |
| `/proc/vmstat` | Compteurs mémoire, THP, compaction, NUMA |
| `/proc/pressure/cpu` | PSI CPU (selon noyau) : `some`/`full` |
| `/sys/class/net/<if>/queues/rx-*/rps_cpus`, `tx-*/xps_cpus` | RPS/XPS par file |
| `/sys/kernel/tracing/` (ou `/sys/kernel/debug/tracing/`) | Événements `ftrace`/`trace-cmd` |
| `/proc/cmdline` | Paramètres de boot effectifs |

### D.4 Règles de décision rapides

| Observation | Interprétation | Première action / vérification |
|---|---|---|
| **Latence moyenne bonne, queue mauvaise** | événements rares ou périodiques cachés par la moyenne | chercher tick, IRQ, migrations, fréquence, mémoire/TLB, coordinated omission ; histogramme et p99.9 |
| **CPU bas mais latence haute** | attente (verrou, I/O, réveil, réseau) ou mesure fausse | corréler scheduling/block/net ; `perf sched`, `strace -c`, horodatage des étages |
| **Cache misses élevés** | localité, taille des structures, partage ou prefetch insuffisant | `perf c2c` (false sharing), alignement, compactage, prefetch, THP/TLB |
| **TLB misses élevés** | portée du TLB dépassée ou accès aléatoire | huge pages (THP/hugetlbfs), pré-touche, placement NUMA, vérifier `dTLB-load-misses` |
| **Pics après démarrage** | défauts de page, allocations, compaction/`khugepaged`, warm-up incomplet | pré-allouer, pré-toucher, `mlock`, warm-up ; surveiller `page-faults` et `compact_stall` |
| **Dégradation progressive** | fuite, fragmentation, thermique, file qui grossit, logs | surveiller 24 h : mémoire, `numa_maps`, `turbostat`, occupation des files, débit |
| **Résultats instables** | bruit, ordre des essais, charge de fond, hyperviseur | randomiser l'ordre, répéter, isoler la charge, vérifier `steal` et fréquence ; comparer les distributions |
| **Fréquence qui baisse sous charge** | throttling thermique/électrique, PL1/PL2, BIOS, turbo | `turbostat`, `core_throttle_count`, ventilation/BIOS, governor ; documenter la fréquence soutenue |

### D.5 Commandes risquées et rollback

| Commande / réglage | Risque | Rollback / précaution |
|---|---|---|
| `wrmsr`, `rdmsr` | écriture MSR spécifique au modèle : mauvais registre/valeur = plantage, gel ou comportement imprévisible ; nécessite `root` et le module `msr` | lire et **noter** la valeur d'origine avant toute écriture ; tester sur machine de test avec accès console/BMC ; à défaut, redémarrage complet pour retrouver l'état BIOS ; ne jamais copier une valeur d'un autre modèle |
| `sysctl -w` | modification à chaud ; si la valeur est fausse, régression réseau/performance | sauvegarder l'ancienne valeur (`sysctl <clé>`), appliquer, valider, restaurer ; pour le persistant, versionner `/etc/sysctl.d/*.conf` et tester avant redémarrage |
| `cpupower frequency-set -g performance`, `no_turbo`, EPP | fréquence bloquée haute → chauffe, throttling, consommation ; sur machine partagée, impact sur les voisins | noter governor/EPP/turbo initiaux ; rollback `cpupower frequency-set -g <ancien>` ou écriture de la valeur d'origine ; redémarrage réinitialise |
| Paramètres de boot (`isolcpus`, `nohz_full`, `rcu_nocbs`, `irqaffinity`, `iommu=pt`) | modification GRUB : erreur de syntaxe = boot dégradé ou impossible ; isolation mal configurée = cœurs inutilisables ou bruit persistant | sauvegarder la configuration GRUB, conserver l'entrée précédente, accès console/BMC ; tester une modification à la fois ; rollback par l'entrée précédente ou restauration du fichier |
| `echo N > nr_hugepages` (ou par nœud) | mémoire réservée non récupérable ; pool surdimensionné = pression mémoire ; échec possible si fragmenté | noter la valeur initiale ; restaurer l'ancienne valeur (peut échouer si des pages sont utilisées) ; libérer les applications ; redémarrage contrôlé en dernier recours |
| `chrt -f <prio>`, `SCHED_FIFO`/`DEADLINE` | thread temps réel qui boucle sans bloquer peut affamer le système (y compris SSH) | réserver à des threads bornés et testés ; surveiller depuis un autre cœur ; prévoir watchdog ; rollback `chrt -o -p 0 <pid>` ou arrêt du processus |
| `taskset -pc` sur processus existant | déplacer un thread en cours peut le rendre distant du NUMA ou le priver de son cœur chaud | noter l'affinité initiale (`taskset -pc <pid>`) ; vérifier `numa_maps` et latence après ; restaurer l'ancien masque |
| Arrêt/désactivation d'`irqbalance` | répartition manuelle des IRQ peut en concentrer trop sur un cœur | noter la configuration et les affinités d'origine ; conserver la possibilité de réactiver `irqbalance` |
| `perf record`, `strace`, `bpftrace` en production | surcoût, buffer plein, échantillonnage trop agressif, perturbation du hot path | durée courte, fréquence faible, filtres ciblés, agrégats ; ne pas lancer `perf record` lourd ni `strace` continu sur le hot path ; arrêter dès la fenêtre de collecte |
| `echo 1 > /sys/devices/system/cpu/.../no_turbo` ou écriture sysfs | perte de performance ou effet contraire selon la politique | relire la valeur avant, restaurer après ; valider sur banc, pas en production |

---

## Annexe E — Corrigés des TP et de l'examen

> **Avertissement sur les corrigés de TP** : les valeurs numériques exactes dépendent du CPU, du microcode, du noyau, de la charge et de la configuration. Les corrigés donnent la **démarche**, les **ordres de grandeur attendus** et les **pièges** ; un TP est réussi si la mesure est reproductible et l'explication cohérente, pas si le chiffre correspond à un exemple.

### E.1 TP 1 — Banc de mesure de latence et histogramme

**Démarche attendue**

- Horodatage par `rdtscp` ou `clock_gettime(CLOCK_MONOTONIC_RAW)` ; jamais `gettimeofday` pour mesurer des durées.
- Stockage des échantillons dans un tableau pré-alloué (pas de `vector::push_back` non réservé pendant la mesure) ou histogramme à buckets logarithmiques pour limiter la mémoire.
- Suppression des optimisations par `asm volatile` sur le résultat ou impression d'une somme de contrôle.
- Calcul des percentiles exacts sur les échantillons ou à partir de l'histogramme, avec une définition précise (plus petite valeur telle que p % des observations soient ≤, ou interpolation — le dire).
- Échauffement (warm-up), affinité fixe, nombre d'itérations suffisant (par exemple 10⁶ à 10⁷), plusieurs runs.

**Résultats attendus**

- Latence faible et étroite si l'opération tient en cache.
- Accès aléatoire sur 256 Mo : la distribution s'élargit (cache/TLB misses, DRAM).
- Un histogramme logarithmique révèle la queue que la moyenne masque : comparer moyenne et p99.9.
- Ordres de grandeur : accès L1 en quelques cycles, DRAM locale ≈ 80-130 ns, DRAM distante ≈ 130-250 ns ; un accès aléatoire sur 256 Mo dépasse largement la LLC et le TLB 4 Ko.

**Coordinated omission**

- Un générateur qui attend la fin du traitement avant d'envoyer l'événement suivant (boucle fermée) ne mesure que les événements traités à temps.
- Pour la mettre en évidence, ajouter un générateur qui envoie à intervalle fixe (boucle ouverte) et comparer les distributions.
- Corriger en horodatant l'heure d'arrivée prévue et l'heure de fin réelle, en incluant les événements en retard ou abandonnés.

**Pièges**

- Résolution du TSC et fréquence variable (vérifier `constant_tsc`/`nonstop_tsc`).
- Migration de thread (épingler).
- Coût de l'horodatage inclus dans la mesure (mesurer le coût d'une paire d'horodatages sur un banc).
- Boucle supprimée par le compilateur.
- Cache chaud faussant une mesure « à froid ».

### E.2 TP 2 — Cache, alignement et false sharing

**False sharing**

- Par construction, `Counters { atomic<uint64_t> a, b; }` place `a` et `b` sur la même ligne de 64 octets (deux `atomic<uint64_t>` = 16 octets, objet généralement aligné sur 8 ou 16).
- Deux threads sur deux cœurs physiques écrivent dans la même ligne : chaque `fetch_add` doit obtenir la propriété exclusive, invalide la ligne chez l'autre et provoque des transferts en ping-pong.
- Le facteur de ralentissement dépend du CPU et de la fréquence des écritures ; écrire à chaque itération maximise l'effet.

**Correction**

```cpp
struct alignas(64) Pad { std::atomic<uint64_t> v{0}; };
struct Fixed { Pad a, b; };   // vérifier sizeof(Fixed) % 64 == 0, sinon ajouter du padding
```

- La version alignée supprime le partage : le temps par incrément se rapproche du coût d'un `lock xadd` local.
- Avec `perf c2c`, la version non alignée montre des `HITM` sur la ligne concernée ; la version alignée non.

**Localité**

- Pour un tableau d'`Entry` de 64 octets, chaque accès touche une ligne distincte.
- Pour des tailles de quelques Ko à quelques Mo, les accès tiennent dans L1/L2/L3.
- Au-delà de la LLC, les latences augmentent fortement (DRAM).
- Les paliers correspondent aux tailles de cache données par `lscpu -C` ; ils sont flous à cause de l'associativité, du prefetch et des TLB.

**Accès aléatoire**

- Les LLC misses augmentent (chaque accès est un miss si la région dépasse largement la LLC), et les TLB misses aussi.
- Le prefetch matériel ne détecte pas une permutation aléatoire.
- Un prefetch logiciel sur l'indice suivant (connu à l'avance dans le cycle) peut réduire la latence si la distance est bien choisie : trop tôt, la ligne est évincée ; trop tard, elle n'est pas prête.
- Il ne réduit pas le nombre de misses : il en cache la latence derrière du travail.

**Pièges**

- Threads sur le même cœur physique (SMT) → pas de cohérence entre cœurs, faux négatif.
- Compteurs suffisamment utilisés (sinon le coût de `thread::join` domine).
- Mesure dominée par le coût du `thread::join` si trop peu d'itérations.
- Compilateur qui vectorise ou supprime.

### E.3 TP 3 — TLB : 4 Ko, 2 Mo et 1 Go

**Démarche attendue**

- Parcours de cycle aléatoire sur des entrées de 64 octets (une par ligne), avec un nombre d'accès suffisant (plusieurs millions) pour dominer le surcoût de construction.
- En 4 Ko, quand la région dépasse la portée du TLB (quelques Mo à dizaines de Mo pour les pages de 4 Ko), les `dTLB-load-misses` augmentent et la latence par accès aussi.
- En 2 Mo (THP ou hugetlbfs), le nombre d'entrées TLB nécessaires chute d'un facteur ≈ 512 : latence plus basse et plus stable sur les grandes régions.
- En 1 Go, pour les très gros buffers, la pagination disparaît pratiquement.

**Vérifications**

```bash
grep -E 'AnonHugePages|HugetlbPages' /proc/<pid>/smaps_rollup
grep -i huge /proc/meminfo; ls /sys/kernel/mm/hugepages/
```

- Compteurs `dTLB-load-misses` et `dtlb_load_misses.walk_completed` (noms variables selon le CPU).
- Pour THP, vérifier `enabled` et `defrag` ; une région non alignée ou trop fragmentée peut ne pas obtenir de huge page.
- Pour hugetlbfs, le `mmap` échoue si le pool est vide ou si la taille n'est pas un multiple de 2 Mo ; mapper avec `MAP_HUGETLB | MAP_HUGE_2MB`, pré-toucher/populate.
- NUMA : `numactl --cpunodebind=0 --membind=1` force un accès distant ; la latence et les compteurs montrent la pénalité ; vérifier la répartition des huge pages par nœud (`/sys/devices/system/node/node*/meminfo`). Une page géante allouée sur le nœud distant ne réduit pas la latence NUMA.

**Pièges**

- Mesure sur une région trop petite (tout tient dans le TLB).
- THP non appliqué (compaction, alignement, mode `never`).
- Pool hugetlb insuffisant.
- Pré-toucher sans vérifier le placement.
- Confondre réduction des TLB misses et réduction des cache misses (les deux se cumulent).

### E.4 TP 4 — NUMA, first-touch et politiques

**First-touch naïf**

- Le thread principal sur le nœud 0 alloue et initialise → toutes les pages sont sur le nœud 0.
- Le thread du nœud 1 lit des pages distantes : latence plus élevée, bande passante réduite.
- `numastat -p <pid>` confirme que les pages du processus sont sur le nœud 0 ; `/proc/<pid>/numa_maps` affiche par exemple `N0=65536 N1=0`.
- Les compteurs `numa_hit`/`numa_miss` ne mesurent pas les lectures distantes : `numa_miss` signale seulement qu'une allocation contrainte vers un nœud n'a pas pu être satisfaite sur ce nœud.

**Correction par first-touch local**

- Chaque thread alloue, initialise et utilise ses propres buffers : ses pages sont sur son nœud. Solution la plus simple et robuste pour des buffers par thread.
- Pour des buffers partagés, appliquer `mbind`/`set_mempolicy` **avant** le premier toucher, ou une politique par défaut (`MPOL_BIND`) sur le thread allocateur.
- `MPOL_BIND` avec `MPOL_MF_STRICT` échoue si la mémoire ne peut être placée sur le nœud demandé : comportement souhaitable pour ne pas obtenir silencieusement une page distante, mais il faut gérer l'échec.
- `MPOL_PREFERRED` tolère le repli sur un autre nœud : pratique si le nœud préféré peut être saturé, mais la localité n'est pas garantie.
- `MPOL_INTERLEAVE` : bande passante agrégée, latence et placement variables ; rarement pour un buffer critique unique.

**Vérifications** : `numastat -p`, `/proc/<pid>/numa_maps` (nœud et nombre de pages par mapping, le plus direct), `numastat -m`, `smaps_rollup` pour les huge pages. Attention : les compteurs peuvent être agrégés et évoluer.

**Pièges** : pages déjà touchées avant `mbind` (effet partiel sans `MPOL_MF_MOVE`) ; `numa_balancing` qui remigre ; cgroup cpuset qui restreint les nœuds ; pool hugetlb global non réparti ; mémoire du nœud cible insuffisante.

### E.5 TP 5 — Isolation, bruit et IRQ

**Sans isolation**

- `cyclictest` montre des pics plus élevés et plus fréquents, surtout en VM.
- L'ordonnanceur, les IRQ, les timers et les kthreads peuvent s'exécuter sur le cœur choisi.

**Avec isolation**

- `isolcpus=2-7`, `nohz_full=2-7`, `rcu_nocbs=2-7`, `irqaffinity=0-1` et C-states limités réduisent généralement les pics et la latence maximale.
- Vérifier dans `/proc/cmdline` que les paramètres sont actifs ; dans `/sys/devices/system/cpu/isolated` et `nohz_full` que les CPU sont bien listés ; dans `/proc/interrupts` que les IRQ ne tombent plus sur le cœur critique.
- `ps -eo pid,psr,cls,rtprio,comm` vérifie les kthreads.

**Busy-poll vs réveil**

- Un thread qui poll supprime la latence de réveil et de scheduling, mais occupe le cœur.
- `cyclictest` avec `-m -n` dort entre les échéances : il mesure la latence de réveil, pas le busy-poll.
- Pour comparer, écrire un petit programme qui échange des messages entre deux cœurs (module 8) et mesure l'aller-retour et la latence de bout en bout.

**Sources de bruit à identifier** : tick résiduel, IRQ mal routée, `irqbalance` qui déplace, kthreads (`rcu*`, `ksoftirqd`, `watchdog`, `migration`), timers, SMT (thread frère actif), hyperviseur (steal), fréquence/C-states, thermique, mémoire (`khugepaged`, compaction), TLB shootdowns. Utiliser `ftrace`/`trace-cmd` ou `perf sched` pour corréler les pics avec les événements.

**Pièges** : VM/cloud (l'hyperviseur domine, l'isolation est partielle) ; modifications GRUB non appliquées ; `irqbalance` réactivé au redémarrage ; `nohz_full` sans `rcu_nocbs` ; `isolcpus` sans affinité explicite des threads ; attentes irréalistes (Linux n'est pas un RTOS dur sans préparation spécifique).

### E.6 TP 6 — Audit et budget tick-to-trade

**Attendu** : un rapport structuré, reproductible, comprenant :

- l'inventaire matériel/firmware (CPU, microcode, BIOS, topologie NUMA, NIC, pilotes, PCIe, IOMMU, SMT, NPS/SNC) ;
- la configuration système cible vs réelle (governor, turbo, C-states, THP/huge pages, swap, `numa_balancing`, isolation, IRQ, mitigations) ;
- les mesures de bruit (`cyclictest`) et de placement (IRQ, kthreads, affinité, NUMA) ;
- le budget par étage (réception, décodage, carnet, décision, émission) avec p50/p99/p99.9/p99.99/max, durées, charges, coordinated omission ;
- l'analyse : causes probables des queues, limites de la mesure, risques (thermique, IRQ, fragmentation, dépendances) ;
- des recommandations priorisées et vérifiables, avec rollback.

**Points de correction**

- Un budget qui **somme des percentiles par étage** pour obtenir un percentile global est faux : le total doit être mesuré de bout en bout.
- Un rapport sans charge/durée/version n'est pas reproductible.
- Un audit qui ne mentionne pas la sécurité (mitigations, BIOS, BMC, IOMMU, accès) est incomplet.
- Les mesures doivent indiquer l'incertitude et les facteurs non contrôlés (VM, trafic de fond, fréquence).

---

### E.7 Corrigé de l'examen — Partie 1

**1. Moyenne 20 µs et p99.9 à 5 ms.** La moyenne est dominée par le cas courant et masque les événements rares : un p99.9 de 5 ms signifie qu'environ un événement sur mille subit un retard de 5 ms, ce qui peut faire manquer une opportunité, déclencher un rejet ou créer un risque. En HFT, la queue et le jitter déterminent la performance et le risque. Métriques complémentaires : p50, p99, p99.9, p99.99, max, histogramme, taux d'événements en retard/perdus, latence par étage, nombre de pics par heure, stabilité dans le temps.

**2. Coordinated omission.** Dans une boucle fermée, le générateur attend la réponse avant d'envoyer la requête suivante : si le système ralentit, le générateur ralentit aussi et n'envoie pas les requêtes qui auraient dû s'accumuler. La distribution mesurée exclut donc les retards subis par les requêtes « manquées ». Exemple : un service qui traite normalement en 100 µs mais bloque 100 ms une fois par seconde ; un générateur qui attend chaque réponse ne verra qu'une latence de 100 µs pour les requêtes traitées (ou très peu d'échantillons lents) et sous-estimera fortement la latence subie par un flux à débit constant. Correction : générateur à cadence fixe (boucle ouverte), horodatage de l'échéance prévue et de la fin réelle, comptage des requêtes en retard ou abandonnées.

**3. Compteur global avec 8 threads.** Tous les threads écrivent la même ligne : chaque `fetch_add` est un RMW (lecture-modification-écriture) qui exige la propriété exclusive, invalide la ligne chez les autres cœurs et provoque des transferts de cohérence ; le débit s'effondre. Corrections : (a) compteurs par cœur/shard dans des lignes séparées (`alignas(64)`), agrégés périodiquement hors du hot path ; (b) réduire la fréquence de mise à jour (batch) ou remplacer le compteur partagé par des messages vers un thread propriétaire.

**4. `relaxed` dans un anneau SPSC.** `head` et `tail` sont des indices de synchronisation : le producteur écrit les données puis fait `head.store(n, release)` ; le consommateur fait `head.load(acquire)` avant de lire les données. Le producteur lit `tail` en `acquire` pour vérifier l'espace (ou `relaxed` si la seule conséquence est un faux « plein » temporaire, sans danger) et le consommateur met à jour `tail` avec `release` pour que le producteur ne réutilise pas un emplacement avant que la lecture soit terminée. Les données elles-mêmes ne doivent jamais être publiées par un simple `relaxed` : sinon le CPU ou le compilateur peut réordonner l'index avant l'écriture des données. En résumé : `release` sur la publication de `head` et sur la libération de `tail`, `acquire` en face, `relaxed` uniquement pour les lectures d'indices dont la course est bénigne et les opérations internes.

**5. Accès aléatoire sur 256 Mo.** Ordre des leviers : (1) réduire l'empreinte et améliorer la localité (structures compactes, pré-calcul, tri par adresse, batch) ; (2) huge pages (THP `MADV_HUGEPAGE` ou hugetlbfs) pour réduire les TLB misses, avec pré-touche et vérification ; (3) prefetch logiciel si les indices suivants sont connus à l'avance (par exemple un parcours de cycle avec `next`) ; (4) vérifier le placement NUMA (mémoire locale) et l'isolation ; (5) éventuellement paralléliser sur plusieurs cœurs pour la bande passante, si le débit le permet. Vérifier chaque étape avec `perf stat` (`LLC-load-misses`, `dTLB-load-misses`), `smaps_rollup` et la latence par accès. Attention : les huge pages réduisent les TLB misses mais pas les cache misses ; le prefetch réduit la latence apparente mais pas le nombre de misses.

**6. `isolcpus=4-7` et IRQ.** `isolcpus` retire les CPU de l'ordonnanceur général mais ne déplace pas les IRQ, les timers, les kthreads ni les IPI. Mécanismes et parades : (a) IRQ de la NIC routée sur un cœur isolé → `irqaffinity`, `smp_affinity_list` des IRQ, `irqbalance` configuré/désactivé, RSS/XPS, polling ; (b) tick/timers → `nohz_full` et vérification des tâches résiduelles ; (c) kthreads RCU/migration/watchdog → `rcu_nocbs`, affinité, `irqaffinity`, `nohz_full` ; (d) IPI de TLB shootdown et `membarrier` → éviter les modifications de mapping, `fork`, `munmap` sur les cœurs critiques ; (e) NMI/watchdog → paramètres noyau si approprié, en gardant une supervision externe.

**7. `nohz_full` et `rcu_nocbs`.** `nohz_full` arrête le tick sur les CPU listés quand un seul thread y tourne, supprimant les interruptions de timer périodiques. Mais RCU peut encore réveiller ces CPU pour exécuter des callbacks ; `rcu_nocbs` déporte ces callbacks sur des kthreads dédiés, permettant au CPU isolé de rester sans tick. Une configuration partielle (`nohz_full` sans `rcu_nocbs`) laisse des réveils RCU et des ticks reprendre ; à l'inverse, `rcu_nocbs` seul ne supprime pas le tick. Vérifier la cohérence avec la version du noyau et `rcu_nocb_poll` selon les cas.

**8. Fréquence 3,8 → 3,1 GHz et `core_throttle_count` qui augmente.** Causes possibles : limite de puissance (PL1/PL2, PPT), throttling thermique (ventilation, pâte, température ambiante), profil BIOS/énergie, governor ou HWP qui ajuste, turbo désactivé ou limité par le nombre de cœurs actifs, limite de courant, bug/erreur de capteur. Décisions : mesurer `turbostat` (fréquence, PkgWatt, Temp, throttle counts), vérifier BIOS et refroidissement, fixer le governor `performance`, plafonner/désactiver le turbo pour la stabilité si nécessaire, vérifier les limites de puissance, documenter la fréquence soutenue et refaire les tests à chaud. Si la charge réelle exige plus de performance, envisager un refroidissement supérieur ou un matériel plus adapté. Ne pas se contenter de désactiver les alertes. Calcul : 3,8/3,1 ≈ 1,23, soit environ 23 % de temps en plus à IPC égal.

**9. TLB shootdown sur un cœur isolé.** Invalidation des traductions sur d'autres cœurs via IPI : même un cœur isolé reçoit l'IPI s'il a le `mm` actif. Opérations applicatives : `munmap`/libération de gros blocs (retour au système ou à l'allocateur), `mprotect` (changement de droits), `mremap`, `fork`/`clone` de processus, `madvise` qui modifie le placement ou le repliement (`MADV_DONTNEED`, `MADV_FREE`, `MADV_COLLAPSE`), chargement/déchargement de bibliothèques (`dlopen`), croissance de pile. En HFT : pré-allouer, éviter les mappings dynamiques, séparer les threads qui modifient les mappings.

**10. Désactiver les mitigations pour gagner 5 %.** (1) Le serveur est multi-clients : les données et le code d'autres clients peuvent être exposés ; une attaque Spectre/Meltdown exploitant un cœur partagé peut lire des données sensibles, et le risque juridique/sécuritaire dépasse un gain de 5 %. (2) Une telle décision doit être une exception documentée, limitée à un serveur strictement dédié et isolé, après analyse de risque, test des performances réelles (le gain de 5 % est souvent une estimation) et validation sécurité. (3) L'alternative est de réduire les transitions (moins d'appels système, polling, batching) et d'optimiser le hot path, ce qui peut apporter un gain supérieur sans exposer les données. Conclusion : refuser la désactivation globale en production multi-clients.

### E.8 Corrigé de l'examen — Partie 2

#### Exercice 2.1 — Budget de latence

| Étage | p50 | p99 | p99.9 | Commentaire |
|---|---:|---:|---:|---|
| Propagation + switch | 40 µs | 45 µs | 60 µs | fixe par la physique et le réseau |
| Réception NIC (polling) | 2 µs | 3 µs | 5 µs | aucun IRQ sur le cœur critique |
| Décodage | 1 µs | 2 µs | 12 µs | 3 % de messages avec attributs optionnels |
| Mise à jour carnet | 2 µs | 4 µs | 9 µs | structures contiguës |
| Décision | 3 µs | 6 µs | 15 µs | quelques branches et calculs |
| Émission | 2 µs | 3 µs | 20 µs | parfois attend une entrée de TX ring |
| **Total mesuré** | **50 µs** | **63 µs** | **121 µs** | **mesure de bout en bout** |

**1. Somme des percentiles par étage vs percentile du total.**

- Calcul posé : somme des p50 = 40+2+1+2+3+2 = **50 µs** ; somme des p99 = 45+3+2+4+6+3 = **63 µs** ; somme des p99.9 = 60+5+12+9+15+20 = **121 µs**.
- Dans cet exemple, les sommes coïncident avec le total mesuré, mais **ce n'est pas une règle** : le p99.9 du total n'est pas la somme des p99.9 de chaque étage, car les événements qui atteignent la queue de plusieurs étages ne sont pas les mêmes.
- La somme des p99 donne une borne pessimiste (inégalité de Boole) : la probabilité qu'un étage au moins dépasse son p99.9 est au plus la somme des probabilités (ici 6 × 0,1 % = 0,6 %), mais les dépassements peuvent être corrélés (un pic réseau peut aussi ralentir l'émission).
- Le total mesuré (121 µs) est supérieur à la somme des p99 (63 µs) et égal à la somme des p99.9 (121 µs) ici : cela illustre qu'il faut **toujours mesurer le total de bout en bout**, pas additionner des percentiles.

**2. Hypothèse sur l'émission à 20 µs de p99.9.** L'émission attend une entrée dans le TX ring ou une complétion, ce qui dépend de la congestion réseau, du débit d'émission, de la taille du ring ou d'un backpressure du venue. Expérience : instrumenter le temps d'attente d'une entrée dans le TX ring, la taille et l'occupation du ring, le nombre de complétions en attente, le débit d'émission, et corréler avec les pics ; vérifier `ethtool -S`, `ip -s link`, les drops, la latence de la NIC, la charge du cœur et les IRQ. Tester aussi si le p99.9 augmente avec le taux d'émission (paliers) et si agrandir le TX ring ou changer la politique de backpressure réduit la queue (au prix de la mémoire et du risque de rafale).

**3. Deux actions prioritaires pour viser un p99.9 ≤ 100 µs.** (a) Traiter l'émission (p99.9 20 µs, le plus élevé) : ring plus grand, backpressure explicite, éviter l'attente synchrone, vérifier débit et drops. (b) Traiter le décodage (p99.9 12 µs pour 3 % de messages optionnels) : chemin rapide pour les messages courants, chemin lent hors critique, ou pré-traitement de ces attributs. On peut aussi vérifier la décision (15 µs : branches imprévisibles, calculs ou allocations cachées). Estimation : réduire l'émission de 20 à 10 µs et le décodage de 12 à 4 µs pourrait ramener le p99.9 total autour de **90-100 µs**, mais c'est à mesurer ; ne pas promettre sans expérience contrôlée. Le p50 (50 µs) est dominé par la propagation (40 µs) : le plancher physique est déjà à 40 µs, donc la marge logicielle est limitée (60 µs pour tenir 100 µs bout en bout).

#### Exercice 2.2 — Cache et cohérence

**1. Les deux sources de contention.**

- `counters[2]` : deux `uint64_t` contigus (16 octets) sur la même ligne de cache ; chaque thread écrit le sien → **false sharing**, invalidations mutuelles et transferts de ligne.
- `total` atomique partagé : tous les 1 000 messages, les deux threads font un `fetch_add` sur la même ligne → **true sharing** et RMW (`lock`), coût de cohérence à chaque mise à jour, même avec `relaxed`.

**2. Structure et stratégie de mise à jour.**

```cpp
struct alignas(64) PaddedCounter {   // un par thread, sur des lignes séparées
    uint64_t messages = 0;           // incrément local non atomique (un seul écrivain)
    uint64_t pending  = 0;           // cumul avant publication
};
// À chaque message : ++local.messages; ++local.pending;
// Quand pending atteint un seuil (ex. 1000) :
// total.fetch_add(local.pending, std::memory_order_relaxed);
// local.pending = 0;
```

- Chaque thread incrémente son compteur local (non atomique, un seul écrivain) et accumule ses mises à jour dans `pending`.
- À seuil atteint, il publie vers `total` avec `fetch_add(pending, relaxed)`, puis remet `pending` à 0 : `total` reflète exactement le nombre de mises à jour (chaque message contribue une fois, par lots).
- `counters[i]` n'a qu'un seul écrivain : pas besoin d'atomic. Un lecteur externe doit lire avec précaution (snapshot/synchronisation) ; si chaque thread doit être lu sans synchronisation, utiliser un `std::atomic<uint64_t>` local en `relaxed` dans la ligne du thread (`alignas(64)`), ce qui reste sans contention.

**3. Vérification et réserves.** Mesurer débit et latence avant/après, `perf stat` (cycles, instructions, cache misses), `perf c2c` (HITM sur `counters` et `total`). Réserves : le gain dépend du taux de publication (tous les 1 000 messages) et du nombre de threads ; un seuil trop élevé retarde la visibilité de `total` (si un lecteur temps réel en a besoin) et peut sous-compter en cas de crash (accepter ou journaliser les `pending` non publiés) ; le benchmark ne représente pas forcément la charge réelle ; l'alignement augmente l'empreinte mémoire.

#### Exercice 2.3 — First-touch et NUMA

**1. Mécanisme et corrections.** Le buffer est alloué et initialisé par le thread du nœud 0 → toutes les pages sont sur le nœud 0 (first-touch). Les threads du nœud 1 font des accès distants, plus lents et en bande passante réduite.

| Correction | Principe | Avantages | Inconvénients |
|---|---|---|---|
| **First-touch local** | chaque thread alloue et initialise sa portion (ou ses propres buffers) | simple, robuste, pas de privilège | exige un découpage clair et un buffer par thread ou des plages disjointes |
| **Politique explicite** | `mbind`/`set_mempolicy` `MPOL_BIND` sur le nœud cible **avant** le toucher | garantit le placement | échoue si la mémoire du nœud est insuffisante (gérer `ENOMEM`) ; `MPOL_PREFERRED` tolère le repli mais ne garantit rien |
| **Interleave** | `MPOL_INTERLEAVE` entre nœuds, ou répartition manuelle avec deux buffers | bande passante agrégée | latence et placement variables ; rarement idéal pour un flux critique unique |
| **Déplacer les threads** | exécuter les threads de traitement sur le nœud 0, près du buffer unique | aucune refonte mémoire | seulement si le nœud 0 a la capacité CPU et que la topologie le permet |
| **Pools par thread** | allocateur NUMA-aware, pools pré-alloués par nœud | maîtrise fine et robuste | complexité de gestion et dimensionnement |

**2. Vérifications.** `numastat -p <pid>` (pages par nœud, hit/miss), `/proc/<pid>/numa_maps` (nœud et nombre de pages par mapping, **le plus fiable** pour un buffer donné), `numastat -m` (vue globale), `smaps_rollup` pour les huge pages, `move_pages`/`get_mempolicy` dans un test. Comparer avant/après correction et vérifier que `numa_balancing` n'a pas remigré les pages.

### E.9 Corrigé de l'examen — Partie 3

#### Cas 1 — Le carnet qui « rame le vendredi soir »

**1. Facteurs plausibles, par ordre décroissant de plausibilité** (une justification cohérente est acceptée) :

| Rang | Facteur | Indice dans l'énoncé | Mécanisme |
|---|---|---|---|
| 1 | **Charge et files** | débit ×4, pics le vendredi soir | files qui s'allongent, backpressure, latence d'attente ; un étage peut saturer même si le CPU n'est pas à 100 % |
| 2 | **IRQ NIC sur le cœur 6** | IRQ réseau sur les cœurs de traitement, cœur 6 partagé avec un thread de carnet | interruptions, softirqs et contention de cache sur le hot path |
| 3 | **Migrations et context switches** | migrations et context switches relevés | threads non épinglés ou mal isolés ; le scheduler déplace, les caches refroidissent |
| 4 | **Allocations dynamiques** | `std::vector` qui grandit, `page-faults` en hausse | réallocations, copies, défauts de page, `mmap`/`munmap`, fragmentation |
| 5 | **Pression mémoire et THP/TLB** | `LLC-load-misses` et `dTLB-load-misses` élevés | structures qui grossissent, fragmentation, THP qui se replie (`khugepaged`/compaction), TLB shootdowns |
| 6 | **Fréquence et throttling** | 3,6 → 3,0 GHz sous charge | à IPC égal, +20 % de temps par opération ; thermique, limite de puissance ou configuration |
| 7 | **Bruit système** | pics lors des fortes activités | `kswapd`, `kcompactd`, `khugepaged`, RCU, logs, sauvegardes, autres services, co-tenants |
| 8 | **Mesure biaisée** | problème métier réel mais à vérifier | coordinated omission ou instrumentation qui fausse la queue |

**2. Plan d'investigation sans perturber la production.**

- (a) **Qualifier** la métrique et vérifier la coordinated omission et les logs (p99.9 80 µs → 2 ms, fréquence des pics, impact).
- (b) **Collecter hors hot path** : latence par étage sur 30 min, CPU par cœur, `perf stat` court, `turbostat`, `/proc/interrupts`, `/proc/softirqs`, `numastat`, `/proc/vmstat`, `smaps_rollup`, `/proc/pressure/*`.
- (c) **Vérifier affinité/IRQ en lecture seule** : `taskset -pc`, `/proc/irq/*/smp_affinity_list`, `ps -eo pid,psr,cls,comm`, `systemctl status irqbalance`.
- (d) **Corréler** les horodatages des pics avec les événements (IRQ, page faults, THP, throttling, sauvegardes) via `trace-cmd`/`bpftrace` ciblé à faible échantillonnage, ou les logs.
- (e) **Analyser le code** : où `std::vector` grandit, où existent verrous, allocations, I/O, branchements.
- (f) **Formuler des hypothèses** et les tester sur un banc reproduisant la charge ×4 (pas en production), une modification à la fois.
- (g) **Documenter** et mesurer l'effet.
- Précautions : ne pas lancer `perf record` lourd ni `strace` en continu sur le hot path en production ; limiter la fréquence ; utiliser des agrégats ; préserver les journaux ; prévoir une fenêtre et un rollback.

**3. Plan d'action priorisé.**

- **Court terme** : router l'IRQ NIC hors du cœur 6 (ou déplacer le thread), épingler les threads et vérifier l'affinité, pré-allouer/réserver les buffers du carnet, supprimer les allocations dynamiques du hot path, vérifier governor/fréquence/refroidissement (et traiter le 3,6 → 3,0 GHz).
- **Structurel** : pools par cœur, buffers pré-dimensionnés et réutilisés à la place de `std::vector`, découpage du carnet par instrument/shard avec un écrivain par donnée, files SPSC, placement NUMA et huge pages pré-touchées, isolation des cœurs et des IRQ, logging et supervision sur des cœurs dédiés, monitoring des files et backpressure.
- **Prévention** : tests de charge ×4 en pré-production, budget de latence par étage, alertes sur p99.9, revue des allocations dans le hot path, checklist de déploiement, suivi thermique/fréquence.
- Pour chaque action : gain attendu (qualitatif ou estimation mesurée), coût (dev/ops/matériel), risque (complexité, régression, sécurité) ; prioriser les actions à fort impact et faible risque (IRQ, affinité, pré-allocation) avant les refontes.

#### Cas 2 — Le passage à 2 Mo qui ne tient pas ses promesses

**1. Pourquoi les pages géantes améliorent la moyenne tout en dégradant la queue.** Les pages géantes réduisent le nombre d'entrées TLB et donc les TLB misses en moyenne, d'où l'amélioration moyenne. Mais THP peut nécessiter une **compaction** ou un repliement par `khugepaged` au moment où la mémoire est fragmentée ou sous pression : ces opérations bloquent ou consomment du CPU et créent des pics. De plus, une page géante peut être scindée (`mprotect`, `munmap` partiel) puis reformée, générant des TLB shootdowns et de la variabilité. Les `compact_stall` et `thp_fault_alloc` élevés confirment ce mécanisme. Enfin, la répartition inégale des HugePages entre nœuds peut créer des accès distants.

**2. Effet du conteneur et de la fragmentation.** Le conteneur impose une limite mémoire : le noyau ne peut pas compacter au-delà de la limite, le reclaim et la fragmentation sont plus fréquents, et les pages THP de 2 Mo contigus sont difficiles à obtenir dans un cgroup sous pression. `khugepaged` et `kcompactd` peuvent intervenir plus souvent, et les défauts de page / l'OOM sont plus proches. La fragmentation par d'autres services sur le même nœud NUMA rend l'obtention de blocs contigus de 2 Mo plus difficile et variable. `MADV_HUGEPAGE` ne garantit pas l'allocation immédiate en 2 Mo ; le comportement dépend du mode THP, de `defrag`, de l'alignement, de la politique NUMA et de la pression.

**3. Comparaison THP + `MADV_HUGEPAGE` vs hugetlbfs.**

| Critère | (a) THP + `MADV_HUGEPAGE` + pré-touche | (b) Pool hugetlbfs explicite |
|---|---|---|
| **Mécanisme** | allocation transparente de 2 Mo par le noyau, compaction/`khugepaged` à la demande | pages pré-réservées, mappées explicitement (`MAP_HUGETLB`) |
| **Avantages** | simple, transparent, pas de pool à dimensionner | pas de compaction à la demande, placement NUMA contrôlable, latence plus prévisible |
| **Inconvénients** | soumis à compaction/`khugepaged`, fragmentation, limites du cgroup, variabilité | dimensionnement statique/overcommit, épuisement du pool, gestion par nœud, échec si pool vide, moins flexible en conteneur |
| **Prérequis** | mode `madvise`, alignement, pré-touche au démarrage, surveillance `compact_stall`/`thp_*`, accepter un risque de pics ou utiliser `MADV_COLLAPSE` au démarrage | réserver au boot, répartir par nœud, mapper/toucher localement, surveiller `HugePages_Free`, documenter la procédure (pool global/par nœud, privilèges hôte) |

Pour un système HFT dédié, (b) est souvent préféré pour la prévisibilité ; pour une plateforme conteneurisée mutualisée, (a) avec précautions ou des buffers plus petits peut être plus pragmatique, à condition de mesurer la queue.

**4. Recommandation opérationnelle en cinq points.**

1. **Mesurer** la queue et les événements (`compact_stall`, `thp_fault_alloc`, `khugepaged`, `numastat`, `smaps_rollup`) sur 24 h et par nœud.
2. **Pré-toucher et `MADV_COLLAPSE`** les buffers au démarrage ; éviter les cycles d'allocation/libération et les modifications de mapping.
3. Si la queue reste inacceptable, **passer à un pool hugetlbfs dédié**, réservé par nœud, avec pré-touche et vérification au démarrage — ou réduire la taille des buffers pour limiter la pression.
4. **Ajuster les limites du cgroup** et la marge mémoire ; surveiller `/proc/pressure/memory` et les OOM.
5. **Documenter le rollback** (retour au mode THP précédent, voire `never`, libération du pool, redémarrage contrôlé) et valider sur une charge représentative avant généralisation.

> **À retenir de l'annexe E** : un bon diagnostic commence par **nommer la couche et le mécanisme**, puis par une **preuve mesurée** (compteur, histogramme, ligne `dmesg`), avant de proposer une valeur. C'est cette démarche qui distingue une analyse d'une devinette.

---

> [← Examen final](12-examen-final.md) · [Index](README.md)
