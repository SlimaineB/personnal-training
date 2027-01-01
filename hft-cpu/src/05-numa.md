# Module 5 : NUMA, allocation et politiques mémoire

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Sur un serveur multi-sockets, ou sur un processeur découpé en plusieurs nœuds, toute la mémoire n'est pas à la même distance du cœur qui l'utilise. Le **NUMA** (*Non-Uniform Memory Access*) signifie que chaque nœud possède son contrôleur mémoire et que l'accès à la RAM d'un autre nœud traverse une interconnexion (UPI chez Intel, Infinity Fabric chez AMD) avec une latence et une bande passante dégradées. Le piège est que rien dans le code ne signale un mauvais placement : seuls la politique d'allocation, l'affinité des threads et les compteurs le révèlent. Ce chapitre explique le **first-touch**, les politiques Linux, les allocateurs et les outils de vérification, avec l'objectif d'un placement explicite, stable et mesuré.

## 2. L'intuition

> **À retenir** : la distance NUMA est relative mais l'écart de latence est réel à chaque accès raté ; le first-touch décide du nœud ; les politiques `MPOL_*` et les cpusets permettent de figer le placement, mais seulement avant le premier toucher ; les allocateurs et pools pré-alloués évitent appels système, verrous et migrations ; et le placement se vérifie avec `numastat`, `numa_maps` et des mesures locales/distantes, jamais par supposition.

## 3. La construction mentale

![NUMA : mémoire locale, mémoire distante et first-touch](assets/diagrams/numa.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **6.1 Pourquoi NUMA change la latence et le débit**
- **6.2 First-touch : le mécanisme qui décide du placement**
- **6.3 Politiques mémoire Linux**
- **6.4 Allocateurs, pools et fichiers**
- **6.5 Mesurer, diagnostiquer et éviter les pièges**

## 4. Le mécanisme réel

<!-- CONCEPT:numa -->

### 6.1 Pourquoi NUMA change la latence et le débit

Un serveur peut exposer plusieurs nœuds pour plusieurs raisons : un nœud par socket, ou plusieurs nœuds par socket via les modes **NPS** (*NUMA Per Socket*) chez AMD et **SNC** (*Sub-NUMA Clustering*) chez Intel, qui rapprochent des cœurs et une portion du contrôleur mémoire. La commande `numactl -H` affiche les nœuds, les CPU de chaque nœud, la mémoire totale et libre, et une matrice de distances. Les distances sont **relatives** : `10` sur la diagonale signifie local, `21` entre deux sockets signifie environ deux fois plus loin ; ce ne sont pas des nanosecondes. Un nœud peut avoir peu de mémoire libre alors que l'autre en a beaucoup, ce qui explique l'échec d'une politique `MPOL_BIND` ou un repli inattendu.

Traduisons en ordres de grandeur : un accès DRAM local se situe souvent autour de 80 à 130 ns sur les serveurs récents, un accès distant plutôt autour de 130 à 230 ns, davantage en cas de congestion de l'interconnexion ou sur certains sauts. L'écart de 60 à 100 ns s'applique **à chaque accès qui rate les caches**. Un parcours dépendant de 1 000 accès sur un buffer distant peut coûter 60 à 100 µs de plus qu'un parcours local, soit bien plus que le budget complet d'une décision. La bande passante suit la même logique : le lien inter-sockets est partagé, et plusieurs threads qui lisent sur un nœud distant peuvent le saturer, augmentant la latence de tous, y compris des flux jusque-là raisonnables. Un benchmark mono-thread sur un buffer distant peut donc sembler acceptable alors que la charge réelle multi-threads s'effondre.

La règle d'or est simple : **un thread critique, ses buffers, ses piles, ses files réseau et ses interruptions doivent être sur le même nœud NUMA**. Le code, les données froides, les logs et la télémétrie peuvent vivre ailleurs. Il faut aussi penser à la NIC : son IRQ et ses buffers DMA doivent être sur le nœud du thread qui consomme les paquets, sinon chaque paquet traverse l'interconnexion deux fois (écriture DMA distante puis lecture distante) et la latence varie avec la congestion. Vérifiez l'attachement PCIe de la carte réseau (`lspci -vvv`, `lstopo`) et l'affinité des IRQ (`/proc/irq/*/smp_affinity_list`).

### 6.2 First-touch : le mécanisme qui décide du placement

Linux alloue les pages physiques **au premier toucher** (*first-touch*), sur le nœud du CPU qui déclenche le défaut de page. Un `malloc` ou un `mmap` ne réserve souvent que l'espace virtuel : aucune page physique n'est choisie avant le premier accès. Le noyau crée une **VMA** (*Virtual Memory Area*), puis, au premier accès, lève un défaut de page, alloue un cadre physique dans la zone du nœud correspondant à la politique du thread courant, met à jour la table de pages et reprend l'instruction. C'est ce moment qui fixe le nœud, pas l'appel d'allocation.

Le scénario classique : le thread principal, sur le nœud 0, alloue et remplit un buffer de 256 Mio avant de lancer un thread de travail sur le nœud 1. Le buffer contient 65 536 pages de 4 Kio, toutes sur le nœud 0. Le thread du nœud 1 fait ensuite des accès aléatoires dans ce buffer : chaque accès rate les caches et paie environ 160 ns au lieu de 90 ns. Pour 1 000 accès dépendants, cela fait 70 µs de plus. La correction consiste à faire allouer et toucher le buffer par le thread qui l'utilisera, ou à appliquer une politique `MPOL_BIND` **avant** le premier toucher. Vérifiez ensuite avec `numastat -p <pid>` et `/proc/<pid>/numa_maps` que les pages du thread 1 sont bien sur le nœud 1 et que les compteurs de misses distants sont proches de zéro.

Le first-touch a plusieurs subtilités. D'abord, une allocation faite dans un thread puis initialisée dans un autre est placée par le second, pas par le premier : c'est le toucher qui décide. Ensuite, deux threads sur des nœuds différents ne peuvent pas être simultanément locaux sur un même buffer ; il faut dupliquer les données par nœud ou déplacer le thread sur le nœud des données. Enfin, `mlock` ou `mlockall` empêchent le swap et le reclaim mais **ne choisissent pas le nœud** : ils figent les pages là où elles sont déjà. `MAP_POPULATE` pré-fault les pages au `mmap` selon la politique du processus, ce qui évite des défauts ultérieurs mais peut bloquer si la mémoire est sous pression. `MAP_HUGETLB` réserve des pages du pool HugeTLB du nœud courant ou de la politique appliquée ; vérifiez la disponibilité par nœud avant de dimensionner.

**Méthode de placement fiable** : (1) fixer l'affinité NUMA ou CPU des threads avant toute allocation ; (2) appliquer `set_mempolicy` dans chaque thread ou `numactl --membind` au lancement ; (3) allouer puis pré-toucher chaque buffer depuis le thread propriétaire ; (4) utiliser des pools persistants et des pages géantes correctement réparties ; (5) vérifier avec `numastat` et `/proc/<pid>/numa_maps` ; (6) éviter toute allocation, migration ou modification de mapping sur le hot path. Le TP 4 du cours compare un buffer alloué sur le nœud 0 puis utilisé sur le nœud 1 avec la version corrigée par first-touch local ou par `mbind`.

### 6.3 Politiques mémoire Linux

Un processus possède une politique par défaut modifiable via `set_mempolicy`, et chaque région peut recevoir une politique via `mbind`. Les principales politiques :

| Politique | Effet | Usage typique |
|---|---|---|
| `MPOL_DEFAULT` | Politique par défaut, dépend du nœud du CPU et du first-touch | Comportement standard |
| `MPOL_LOCAL` | Allouer sur le nœud du CPU courant | Buffer local au thread |
| `MPOL_BIND` | Allouer uniquement sur la liste de nœuds fournie ; échouer si impossible | Épingler un buffer sur un nœud précis |
| `MPOL_PREFERRED` | Préférer un nœud, se replier ailleurs si indisponible | Préférence souple |
| `MPOL_INTERLEAVE` | Répartir les pages en tourniquet entre les nœuds | Bande passante agrégée, latence variable |
| `MPOL_WEIGHTED_INTERLEAVE` | Interleave pondéré (noyaux récents) | Cas particuliers de bande passante |

L'ordre des opérations est crucial : réserver l'espace virtuel (`mmap`/`malloc`), appliquer la politique (`mbind`/`set_mempolicy`), puis pré-toucher. Appeler `mbind` après initialisation ne déplace rien sans `MPOL_MF_MOVE`, drapeau coûteux qui migre les pages existantes et peut déclencher des shootdowns TLB. Vérifiez toujours la valeur de retour de `mbind` et `set_mempolicy` : un appel hors plage alignée, hors cpuset ou sur des pages déjà peuplées peut échouer. Notez que `set_mempolicy` s'applique au **thread appelant** pour ses allocations futures, pas rétroactivement ni aux autres threads ; `numactl --membind=0` ou `--preferred=0` au lancement fixe la politique pour tout le processus.

Les **cpusets** (cgroup v2 : `cpuset.cpus` et `cpuset.mems`) restreignent les CPU et les nœuds mémoire accessibles par un service. Ils sont utiles pour confiner un service et garantir son placement, mais un accès à un nœud hors cpuset échoue ou se replie selon la politique, ce qui peut produire des surprises. **AutoNUMA** (`/proc/sys/kernel/numa_balancing`, souvent activé par défaut) détecte les accès distants et tente de migrer pages ou threads. Pour un service général il améliore le placement, mais en HFT il introduit des migrations et des protections de pages imprévisibles ; on le désactive souvent sur les cœurs critiques et on préfère un placement explicite. Vérifiez aussi `/proc/sys/vm/zone_reclaim_mode`, le swap et `vm.swappiness` : un swap actif ou un reclaim agressif peut créer des pics.

### 6.4 Allocateurs, pools et fichiers

L'allocateur système (`malloc`) n'est pas conçu pour le hot path : il peut prendre des verrous, faire des appels système pour étendre le tas (`brk`, `mmap`), rendre de grandes zones au noyau (`munmap`), déclencher des shootdowns, et son comportement dépend de la taille et du thread. Pour un chemin critique, on préfère **pré-allouer** toutes les structures au démarrage, les initialiser et les toucher, puis n'utiliser que des pools, des arènes par thread, des anneaux et des indices. Un pool par nœud et par thread évite à la fois les verrous, les migrations de pages et le false sharing. Les bibliothèques comme jemalloc, mimalloc ou tcmalloc réduisent la contention sur les chemins multiples, mais aucune ne remplace une compréhension du first-touch et de la durée de vie des buffers : vérifiez leur placement avec `numastat` et leur comportement sous rafale.

Les **huge pages** et le NUMA se combinent : un pool de pages de 2 Mio doit être réservé par nœud (`vm.nr_hugepages` est global mais la répartition se fait selon les allocations ; `numactl -H` expose `hugepages-2048kB` par nœud), pré-touché et mappé avec la bonne politique. Un pool mal réparti peut échouer à satisfaire `MPOL_BIND` sur un nœud saturé. Pour les fichiers de données de marché, `mmap` permet de lire sans copies, mais le **page cache** est réparti selon le nœud qui a déclenché la lecture et reste sous la pression du reclaim. Préchargez les fichiers (`readahead`, `MADV_WILLNEED`), évitez `MADV_DONTNEED` sur les zones critiques, et méfiez-vous des `msync`/écritures qui peuvent bloquer. Pour les logs et l'audit, un buffer asynchrone vers un thread dédié sur un autre nœud/cœur est préférable à une écriture synchrone dans le thread critique.

L'**OOM killer** et l'overcommit sont des risques opérationnels : un `mlockall` trop généreux ou un pool surdimensionné peut épuiser la mémoire d'un nœud ou d'un cgroup, et le noyau peut tuer un processus critique. Dimensionnez avec marge, surveillez `MemAvailable` par nœud, et testez les comportements sous pression dans un environnement isolé. Un `mlock` sans limite adaptée (`RLIMIT_MEMLOCK`, `LimitMEMLOCK` systemd) échoue silencieusement ou partiellement : vérifiez `VmLck` dans `/proc/<pid>/status` et le retour des appels.

### 6.5 Mesurer, diagnostiquer et éviter les pièges

Les outils de base sont `numactl -H` pour la topologie, `numastat` et `numastat -m` pour les compteurs globaux (`numa_hit`, `numa_miss`, `numa_foreign`, `local_node`, `other_node`), `numastat -p <pid>` pour un processus et `/proc/<pid>/numa_maps` pour le détail par VMA. Un taux élevé de `numa_miss` ou `other_node` dans un processus censé être local signale un mauvais first-touch, une politique mal appliquée ou une migration. `move_pages` et `migrate_pages` permettent de diagnostiquer (et parfois corriger) le placement, mais coûtent cher et ne doivent pas être utilisés comme rustine sur le hot path. `perf stat` avec des événements NUMA (selon CPU) et des benchmarks de latence locaux/distants complètent le tableau.

```bash
numactl -H
numastat -m
numastat -p $(pgrep -f ./service | head -1)
grep -E 'N[0-9]+=' /proc/<pid>/numa_maps | head
```

Pièges classiques de ce chapitre : croire que `malloc` « appartient » au nœud où l'appel a été fait ; croire que `mlock` fixe le placement ; oublier que `MPOL_BIND` échoue ou se replie si le nœud cible est plein ; lancer un benchmark avec `numactl --membind=0` puis conclure sur le NUMA en oubliant que le benchmark a modifié le placement ; laisser `numa_balancing` déplacer les pages sous vos pieds ; partager un buffer entre deux nœuds sans le dupliquer ; oublier les IRQ et les buffers DMA de la NIC sur un autre nœud ; ou évaluer le NUMA sur un accès séquentiel qui ne rate jamais les caches. Enfin, un processus multi-thread qui alloue dans un thread d'initialisation global puis travaille sur plusieurs nœuds reproduit systématiquement le premier piège : chaque thread doit posséder ses buffers ou la politique doit être fixée avant le pré-toucher.

## 5. L'application

**Objectifs du chapitre**

- Lire une topologie NUMA et comprendre les coûts de latence/bande passante entre nœuds.
- Maîtriser le first-touch et les politiques mémoire Linux (`mbind`, `set_mempolicy`, `MPOL_*`, cpusets).
- Choisir et configurer un allocateur adapté au hot path, avec pools, arènes et huge pages par nœud.
- Verrouiller la mémoire (`mlock`, `mlockall`) sans se rendre vulnérable à l'OOM ou à la fragmentation.
- Mesurer le placement réel avec `numastat`, `numa_maps`, `mbind` et les compteurs `perf` NUMA.
- Réaliser le TP 4 : first-touch, politiques mémoire et accès distant.

**Mise en pratique guidée**

- **5.6 TP 4 : NUMA, first-touch et politiques mémoire** — reproduire un problème de first-touch, le corriger avec une politique mémoire, et mesurer l'effet des accès distants.
  - Étapes : Programme complet prêt à copier

## 6. La vérification

1. Pourquoi une allocation `malloc` n'a-t-elle pas de nœud NUMA avant le premier accès ? Comment le garantir ?
2. Quelle est la différence entre `MPOL_BIND` et `MPOL_PREFERRED` en cas de mémoire insuffisante ?
3. Pourquoi `numa_balancing` peut-il dégrader un système HFT ?
4. Pourquoi `mlock` ne remplace-t-il pas une politique NUMA ?
5. Pourquoi `MLOCK_ONFAULT` est-il risqué pour un hot path ?
6. Pourquoi les pages géantes doivent-elles être réservées/réparties par nœud ?

<details>
<summary>Réponses</summary>

1. Parce que Linux alloue les pages physiques au premier toucher, sur le nœud du CPU qui écrit :
    - Pour garantir un placement, allouer/toucher depuis le thread du nœud cible ou appliquer `mbind`/`set_mempolicy` avant le first-touch.

2. `MPOL_BIND` restreint l'allocation aux nœuds listés et peut échouer si elles sont indisponibles :
    - `MPOL_PREFERRED` se rabat sur un autre nœud si le nœud préféré est plein, au prix d'une localité non garantie.

3. Parce qu'il migre pages et threads en réaction à des défauts distants, ce qui introduit des TLB shootdowns, des migrations et de la variabilité au moment où la latence doit être déterministe.

4. Parce que `mlock` empêche le swap/l'expulsion mais ne choisit pas le nœud physique des pages :
    - Un buffer verrouillé peut rester sur un nœud distant.

5. Parce que `MLOCK_ONFAULT` laisse les pages non résidentes jusqu'au premier accès sur le chemin critique, ce qui provoque des défauts de page et des latences imprévisibles.

6. Parce que le pool est global par défaut et que les pages peuvent être allouées sur un nœud différent de celui où tourne le thread :
    - Il faut répartir le pool par nœud et mapper/toucher localement.


> **À retenir**
> - **First-touch** détermine le placement réel : allouez et touchez là où le thread travaille.
> - `MPOL_BIND` garantit la localité (ou échoue), `MPOL_PREFERRED` tolère le repli, `MPOL_INTERLEAVE` privilégie la bande passante au détriment de la latence.
> - **Pré-allouez, pré-touchez, mlockez, pool par cœur** ; pas d'allocation dynamique dans le hot path.
> - **Désactivez `numa_balancing`** pour la latence et vérifiez le placement avec `numastat`/`numa_maps`.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Lire une topologie NUMA et comprendre les coûts de latence/bande passante entre nœuds.
> - Maîtriser le first-touch et les politiques mémoire Linux (`mbind`, `set_mempolicy`, `MPOL_*`, cpusets).
> - Choisir et configurer un allocateur adapté au hot path, avec pools, arènes et huge pages par nœud.
> - Verrouiller la mémoire (`mlock`, `mlockall`) sans se rendre vulnérable à l'OOM ou à la fragmentation.
> - Mesurer le placement réel avec `numastat`, `numa_maps`, `mbind` et les compteurs `perf` NUMA.
> - Réaliser le TP 4 : first-touch, politiques mémoire et accès distant.

**Durée** : 4 h · **Prérequis** : Modules 3-4 · **TP associé** : TP 4.

## 5.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module s'appuie sur les pages, le TLB et le first-touch du Module 4, ainsi que sur la topologie du Module 2. Voici les termes employés ensuite.

| Terme | Définition simple |
|---|---|
| **Nœud NUMA** | groupe de cœurs partageant un contrôleur mémoire et une latence propre vers la RAM ; un socket peut former un ou plusieurs nœuds selon le mode BIOS (NPS/SNC). |
| **Accès local / distant** | accès à une page située sur le contrôleur mémoire du nœud qui exécute le thread / sur un autre nœud. Le distant traverse l'interconnexion inter-sockets ou inter-CCD. |
| **Distance NUMA** | valeur relative affichée par `numactl -H` (10 = local, 21 ≈ deux fois plus loin) ; ce n'est pas une latence en nanosecondes. |
| **First-touch** | règle d'allocation de Linux : la page physique est choisie au premier accès, sur le nœud du CPU qui déclenche le défaut de page. |
| **VMA** (*Virtual Memory Area*) | description d'une région virtuelle d'un processus (`mmap`, tas, pile) conservée par le noyau ; elle ne contient pas encore de pages physiques. |
| **Défaut de page** | exception levée au premier accès à une page non résidente ; le noyau alloue et mappe le cadre physique, sur le nœud déterminé par la politique du thread courant. |
| **`mbind` / `set_mempolicy`** | appels qui appliquent une politique respectivement à une plage mémoire / aux allocations futures d'un thread. `get_mempolicy` relit la politique. |
| **`MPOL_DEFAULT`, `LOCAL`, `BIND`, `PREFERRED`, `INTERLEAVE`** | politiques d'allocation : comportement par défaut, nœud courant, liste strictement autorisée, préférence avec repli, répartition en tourniquet. |
| **`cpuset.cpus` / `cpuset.mems`** | fichiers d'un cgroup cpuset qui restreignent les CPU et les nœuds mémoire accessibles par un service. |
| **AutoNUMA / `numa_balancing`** | mécanisme du noyau qui détecte les accès distants et migre pages ou threads ; utile en général, source de variabilité en HFT. |
| **NPS / SNC** | modes BIOS AMD (*NUMA Per Socket*) / Intel (*Sub-NUMA Clustering*) qui découpent un socket en plusieurs nœuds pour rapprocher cœurs et mémoire. |
| **`numastat` / `numa_maps`** | outils d'observation : compteurs agrégés par nœud / détail par VMA du placement réel des pages d'un processus. |
| **`mlock` / `mlockall`** | verrouillent des pages en RAM pour empêcher swap et reclaim ; ils ne choisissent pas le nœud. |
| **Overcommit / OOM killer** | sursouscription de la mémoire autorisée par le noyau / mécanisme qui tue un processus quand la mémoire ou le cgroup est épuisé. |
| **Swap / reclaim** | écriture des pages anonymes sur disque / récupération de pages (anonymes ou page cache) sous pression mémoire. |

**Pourquoi ce module compte.** Un serveur de trading moderne a presque toujours plusieurs nœuds NUMA, ne serait-ce que par socket ou par CCD. Sur un accès qui rate les caches, la différence entre 90 ns (local) et 160 ns (distant) représente environ 70 ns, soit 210 cycles à 3 GHz, **par accès**. Un parcours dépendant de 1 000 accès paie donc 70 µs de plus, et cette pénalité s'ajoute aux pics quand le lien inter-sockets est congestionné. Le piège est que rien dans le code ne dit « je suis sur le mauvais nœud » : seul le placement réel des pages et l'affinité des threads le révèlent.

Sur un serveur multi-socket, toute la mémoire n'est pas à la même distance du CPU. Chaque socket (ou groupe de cœurs) est un **nœud NUMA** avec son contrôleur mémoire : un accès local reste dans le socket, un accès distant traverse l'interconnexion et paie plus de latence et de bande passante partagée. La topologie n'est pas un détail de configuration : elle détermine où doivent vivre les threads, les buffers, les files de la NIC et les interruptions.

La règle d'or est le **first-touch** : une page physique est allouée sur le nœud du cœur qui la touche en premier. Si un thread d'initialisation sur le nœud 0 remplit un tableau qui sera ensuite utilisé par un thread du nœud 1, le tableau est déjà « du mauvais côté » et chaque accès paiera le coût distant. Les politiques mémoire (`mbind`, `set_mempolicy`) et les interfaces comme `numactl` permettent de contrôler ce placement, mais elles doivent être pensées avec la durée de vie des threads et des buffers.

La bande passante est elle aussi locale : saturer le contrôleur d'un nœud ralentit tous ses cœurs, même si l'autre nœud est libre. Le **NUMA balancing** du noyau tente de corriger les mauvais placements, mais il coûte des migrations et des protections de pages, donc de la variabilité. En HFT, on préfère un placement explicite, stable et mesuré : threads et buffers sur le même nœud, IRQ sur le nœud qui traite les données, pages géantes réparties correctement, et vérification avec `numastat` ou `perf`. L'objectif n'est pas seulement la moyenne, mais l'absence de migrations et de défauts de page sur le chemin critique.

## 5.1 Pourquoi NUMA change la latence

Sur un serveur multi-sockets (ou avec *sub-NUMA clustering*), chaque socket a son propre contrôleur mémoire et ses propres barrettes. Un cœur accède :

- à la **mémoire locale** (même nœud NUMA) via son contrôleur local : latence et bande passante maximales ;
- à la **mémoire distante** (autre nœud) via l'interconnexion inter-sockets : latence souvent multipliée par 1,5 à 2, bande passante réduite et partagée.

```bash
numactl -H
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
```

Exemple de sortie (indicative) :

```text
available: 2 nodes (0-1)
node 0 cpus: 0 1 2 ...
node 0 size: 515000 MB
node 0 free: 12000 MB
node distances:
node   0   1
  0:  10  21
  1:  21  10
```

**Lecture pas à pas de `numactl -H`.** La première ligne (`available: 2 nodes (0-1)`) indique le nombre de nœuds exposés par le noyau ; ce nombre dépend du BIOS (NPS/SNC) et peut être supérieur au nombre de sockets. `node 0 cpus:` et `node 1 cpus:` listent les CPU logiques rattachés à chaque nœud : servez-vous-en pour choisir les cœurs de vos threads critiques et vérifier qu'ils ne sont pas à cheval sur deux nœuds. `size` est la capacité totale de RAM vue pour le nœud, `free` ce qui reste disponible ; un `free` faible sur un nœud alors que l'autre est libre explique un échec de `MPOL_BIND`. La matrice `node distances` donne une distance relative : 10 sur la diagonale (accès local), 21 entre sockets ici. Les valeurs exactes (10, 12, 21, 32, etc.) sont propres à la plateforme ; ne les interprétez pas comme des nanosecondes, mais comme un ordre relatif. `lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE` complète la carte : `CPU` est le numéro logique (SMT inclus), `CORE` le cœur physique, `SOCKET` le paquet, `NODE` le nœud NUMA, `ONLINE` indique si le CPU est actif. Un même `CORE` sur deux lignes = deux threads SMT ; un même `NODE` avec des `CORE` différents = cœurs physiques partageant le contrôleur mémoire du nœud.

Les distances sont relatives (10 = local, 21 = distant environ 2×). La **bande passante** distante n'est pas seulement plus faible : elle est partagée entre les cœurs et les flux. Une application qui consomme beaucoup de bande passante sur un nœud distant peut saturer le lien et créer des pointes de latence pour tous les threads.

Pour traduire cette distance relative en nanosecondes, rappelez-vous qu'un accès local à la DRAM se situe souvent autour de 80 à 120 ns sur les serveurs récents, et un accès distant 1,5 à 2 fois plus lent, soit 130 à 220 ns, parfois davantage sur les sauts entre sockets et selon la congestion de l'interconnexion (UPI, Infinity Fabric). L'écart de quelques dizaines de nanosecondes paraît faible à l'échelle d'une journée, mais il s'applique à chaque accès qui rate les caches. Un parcours de 1 000 accès dépendants sur un buffer distant peut ainsi coûter 100 à 150 µs de plus qu'un parcours local. La bande passante suit la même logique : un socket expose une certaine bande passante agrégée répartie entre ses canaux mémoire, et un cœur qui lit sur un autre socket consomme à la fois la bande passante de son socket émetteur et celle du socket cible via le lien inter-sockets. Si plusieurs threads critiques sur tous les sockets tirent sur le même nœud distant, le lien sature et la latence de tous les accès distants augmente, y compris pour des flux qui étaient jusque-là raisonnables. C'est un mécanisme de congestion partagée, pas une simple constante de latence. C'est aussi pourquoi un benchmark mono-thread sur un buffer distant peut sembler acceptable alors que la charge réelle multi-threads s'effondre : le lien n'était pas partagé pendant la mesure.

**Topologies modernes** : AMD EPYC expose souvent 8, 12 ou 16 canaux mémoire répartis en plusieurs NUMA nodes (NPS1, NPS4, etc.) et des CCD avec leur propre L3 ; Intel Xeon peut exposer 2 nœuds par socket ou des modes SNC (Sub-NUMA Clustering) qui découpent le socket en plusieurs nœuds pour rapprocher cœurs et mémoire. `lstopo` et le BIOS déterminent la topologie réelle ; un réglage NPS/SNC change radicalement les distances. En HFT, on choisit généralement un mode qui aligne les cœurs, la LLC et la mémoire utilisée par le chemin critique (par exemple NPS4 sur EPYC pour plus de localité, au prix d'une gestion NUMA plus fine).

**Règle d'or** : un thread critique, ses buffers, ses piles, ses files réseau et ses interruptions doivent être sur le **même nœud NUMA**. Le code, les données froides et la télémétrie peuvent être ailleurs.

## 5.2 First-touch : le pare-feu de l'allocation

Linux applique une politique mémoire **par processus/thread** et alloue les pages physiques **au premier toucher** (*first-touch*), sur le nœud du CPU qui exécute l'écriture. Une allocation `malloc` ou `mmap` ne réserve souvent que l'espace virtuel : aucune page physique n'est choisie avant le premier accès.

Conséquence : si votre thread principal (sur le nœud 0) alloue et initialise tous les buffers avant de créer les threads de travail (sur le nœud 1), les buffers seront sur le nœud 0 et les threads du nœud 1 feront des accès distants. Inversement, si une fonction d'initialisation tourne sur le nœud 1 par hasard, les buffers peuvent être placés là où vous ne le voulez pas.

Le mécanisme interne est celui du défaut de page. Un `malloc` ou un `mmap` crée une zone virtuelle dans la table de pages du processus (`VMA`), mais aucune page physique n'est choisie ; la zone peut même être satisfaite par un réservoir virtuel. Au premier accès en écriture (ou en lecture pour une page non initialisée), le processeur lève une exception de défaut de page ; le noyau alloue un cadre physique dans la zone du nœud correspondant à la politique mémoire du thread courant, met à jour la table de pages, puis reprend l'instruction fautive. C'est ce moment qui fixe le nœud. Deux threads partageant le même `mm` mais exécutés sur des nœuds différents ont des politiques par défaut différentes si elles n'ont pas été fixées explicitement : le placement dépend donc du thread qui touche la page en premier, pas du thread qui l'a réservée virtuellement. Un appel `malloc` fait dans un thread puis un `memset` fait dans un autre peut donc placer les pages là où le second s'exécute, ce qui surprend les développeurs habitués à raisonner en termes d'allocation logique. Pour rendre le placement déterministe, appliquez la politique avant le toucher ou faites allouer et toucher par le thread qui utilisera le buffer. Vérifiez ensuite avec `/proc/<pid>/numa_maps` qui indique pour chaque VMA la politique et le nombre de pages par nœud, ou avec `numastat -p <pid>` qui agrège les pages résidentes par nœud.

Bonnes pratiques :

1. **Créer/pinner les threads avant d'allouer et de toucher** les buffers qui leur sont destinés ; chaque thread alloue et initialise ses buffers locaux.
2. **Toucher explicitement** chaque page (écrire un octet par page, ou utiliser `MAP_POPULATE`/`MAP_HUGETLB` + pré-toucher) pour matérialiser l'allocation avant la phase critique.
3. **Vérifier** avec `numastat -p <pid>`, `/proc/<pid>/numa_maps`, `move_pages` ou `numastat -m`.
4. **Éviter les allocations paresseuses sur le hot path** : un premier accès à une page non touchée provoque un défaut de page (Module 4), voire une compaction ou une migration.

**Exemple chiffré du piège du first-touch.** Un buffer de 256 MiB représente `256 × 1024 / 4 = 65 536` pages de 4 Kio. Le thread principal, épinglé sur le nœud 0, alloue et remplit le buffer : les 65 536 pages sont allouées sur le nœud 0. On crée ensuite un thread de travail sur le nœud 1 qui parcourt une table de 1 000 entrées pointant aléatoirement dans ce buffer. Si chaque accès rate les caches et vise une page sur le nœud 0, chaque accès paie environ 160 ns au lieu de 90 ns, soit **70 µs de plus** pour 1 000 accès dépendants, un coût qui peut dépasser tout le budget de latence d'une décision. La correction ne consiste pas à migrer les pages après coup avec `move_pages` (coûteux), mais à faire allouer et toucher chaque buffer par le thread qui l'utilisera, ou à appliquer une politique `MPOL_BIND` avant le premier toucher. Après correction, `numastat -p <pid>` doit montrer les pages du thread 1 sur le nœud 1 et les compteurs `Numa_Miss` proches de zéro pour son flux local. Autre subtilité : deux threads partageant le même buffer mais sur des nœuds différents ne peuvent pas tous les deux être locaux ; il faut alors **dupliquer** le buffer par nœud (chacun avec sa copie alimentée localement) ou déplacer le thread sur le nœud des données, pas espérer qu'une seule copie soit locale pour tous.

**Erreur fréquente** : croire que `malloc` ou `mmap` « appartient » au nœud où l'appel a été fait, ou que `mlock` fixe le placement. C'est le **premier accès** qui décide, et `mlock` ne fait que retenir la page là où elle est déjà. Autre erreur : lancer un benchmark avec `numactl --membind=0` puis conclure sur le NUMA en oubliant que le benchmark a modifié le placement qu'il prétend mesurer. **Lien HFT** : le placement se décide à l'initialisation, se vérifie avec `numastat`/`numa_maps`, et se fige avant la phase de trading ; sur le hot path, aucune migration ni défaut de page ne doit avoir lieu.

`MAP_POPULATE` pré-fault les pages au `mmap` en suivant la politique mémoire du processus ; pour les pages anonymes, cela évite des défauts ultérieurs mais peut bloquer à l'appel si la mémoire est sous pression. Pour les mappings de fichiers, `MAP_POPULATE` lit le fichier ; `mlock` empêche l'expulsion ultérieure.

## 5.3 Les politiques mémoire Linux

Un processus a une politique mémoire par défaut (`set_mempolicy`) et peut appliquer une politique à une région (`mbind`).

| Politique | Signification | Usage HFT |
|---|---|---|
| `MPOL_DEFAULT` | Politique locale/nœud du CPU, ou politique d'un bloc mémoire parent | Comportement par défaut ; dépend du first-touch |
| `MPOL_LOCAL` | Allouer sur le nœud du CPU courant | Buffer local au thread |
| `MPOL_BIND` | Allouer uniquement sur une liste de nœuds ; si impossible, échouer | Épingler un buffer sur un nœud précis |
| `MPOL_PREFERRED` | Préférer un nœud, basculer ailleurs si indisponible | Souplesse avec préférence locale |
| `MPOL_INTERLEAVE` | Répartir les pages entre les nœuds en tourniquet | Bande passante agrégée, mais latence variable ; rarement pour le hot path |
| `MPOL_WEIGHTED_INTERLEAVE` | Interleave pondéré (noyaux récents) | Cas spécifiques de bande passante |

Exemples :

```c
#include <numaif.h>
#include <numa.h>

// Placer une région sur le nœud 0 avant de la toucher
unsigned long nodemask = 1UL << 0;
if (mbind(ptr, len, MPOL_BIND, &nodemask, sizeof(nodemask) * 8, MPOL_MF_STRICT | MPOL_MF_MOVE) != 0)
    perror("mbind");

// Politique par défaut du thread : nœud 0 uniquement
if (set_mempolicy(MPOL_BIND, &nodemask, sizeof(nodemask) * 8) != 0)
    perror("set_mempolicy");
```

**Lecture pas à pas du code.**

- `#include <numaif.h>` déclare `mbind`, `set_mempolicy` et les constantes `MPOL_*` ; `#include <numa.h>` fournit les utilitaires libnuma (dont vous pouvez avoir besoin pour `numa_available()` et l'édition de liens `-lnuma`). Vérifiez que la bibliothèque est installée et que l'en-tête correspond à votre noyau.
- `unsigned long nodemask = 1UL << 0;` construit un masque de nœuds : le bit 0 représente le nœud 0. Pour le nœud 1, écrivez `1UL << 1` ; pour les nœuds 0 et 1, `(1UL << 0) | (1UL << 1)`. Le masque a la largeur d'un `unsigned long` sur la plateforme (64 bits sur x86-64).
- `mbind(ptr, len, MPOL_BIND, &nodemask, sizeof(nodemask) * 8, flags)` : `ptr` doit être aligné sur une page et `len` couvre la plage ; le cinquième argument est le nombre de bits valides dans le masque, soit `sizeof(unsigned long) * 8` (et non `sizeof(nodemask)` seul). `MPOL_BIND` impose la liste ; sans `MPOL_MF_MOVE`, seules les pages **pas encore touchées** respecteront la politique. Avec `MPOL_MF_MOVE`, le noyau tente de déplacer les pages existantes, ce qui coûte cher et peut provoquer des shootdowns TLB. Le test `!= 0` puis `perror` est essentiel : un `mbind` sur une plage déjà peuplée ou hors cpuset peut échouer silencieusement si vous ignorez le retour.
- `set_mempolicy(MPOL_BIND, &nodemask, ...)` : fixe la politique par défaut du **thread appelant** pour ses allocations futures ; elle n'est pas rétroactive sur les pages déjà allouées ni sur les autres threads. `MPOL_PREFERRED` remplace `MPOL_BIND` si vous acceptez un repli sur un autre nœud quand le nœud préféré est plein ; `MPOL_LOCAL` utilise le nœud du CPU courant sans liste explicite. Appelez cette fonction dans chaque thread après son épinglage, ou utilisez `numactl` au lancement.
- Erreur classique : allouer avec `malloc` puis appeler `mbind` **après** avoir initialisé le buffer ; les pages sont déjà sur un nœud et ne bougeront pas sans `MPOL_MF_MOVE`. L'ordre correct est : `mmap`/`malloc` (réservation virtuelle) → `mbind`/`set_mempolicy` → pré-touch sur le nœud cible. Vérifiez le placement ensuite avec `/proc/<pid>/numa_maps` (chaque VMA indique `N0=… N1=…`) plutôt que de supposer que l'appel a suffi.

**Lecture pas à pas des options `numactl`.**

- `--cpunodebind=0` restreint l'affinité du processus aux CPU du nœud 0 ; `--membind=0` impose que les allocations soient sur le nœud 0 (équivalent pratique de `MPOL_BIND`). Ensemble, ils forcent le couple thread+mémoire sur le même nœud.
- `--preferred=0` préfère le nœud 0 mais se rabat sur un autre nœud si la mémoire manque : plus tolérant, moins déterministe. `--interleave=all` répartit les pages en tourniquet sur tous les nœuds : utile pour maximiser la bande passante agrégée d'une charge parallèle, défavorable à la latence d'un buffer critique qui sera partiellement distant.
- Attention : `numactl` applique la politique au processus et à ses threads au lancement ; un thread qui change ensuite sa politique ou un cgroup `cpuset` plus restrictif peut modifier le résultat effectif. Vérifiez toujours avec `numactl --show` dans le processus et `numa_maps` sur le mapping.

`MPOL_MF_STRICT` fait échouer ou signale si des pages ne peuvent pas respecter la politique ; `MPOL_MF_MOVE` déplace les pages existantes (coûteux, et déconseillé sur le hot path). Sans `MPOL_MF_MOVE`, `mbind` sur des pages déjà touchées peut ne pas déplacer ou appliquer immédiatement la politique (selon noyau et options) ; appliquez la politique **avant** le first-touch.

Le comportement de `mbind` sur des pages existantes dépend précisément des drapeaux : sans `MPOL_MF_MOVE`, les pages déjà résidentes restent où elles sont et seules les nouvelles allocations respectent la politique ; `MPOL_MF_STRICT` peut alors renvoyer `EFAULT` s'il détecte des pages hors politique. Avec `MPOL_MF_MOVE`, le noyau tente de déplacer les pages, ce qui implique d'allouer de nouvelles pages sur le nœud cible, de copier le contenu, de mettre à jour les tables de pages et de déclencher des TLB shootdowns sur les cœurs qui partagent le `mm`. Sur un buffer de plusieurs centaines de mégaoctets, ce déplacement peut prendre des millisecondes et bloquer le thread appelant ; il ne doit avoir lieu qu'à l'initialisation ou dans une phase de maintenance. Une politique par défaut (`set_mempolicy`) s'applique aux allocations futures du thread et peut être écrasée par une politique de VMA ou par un `mbind`. Attention aux interactions avec `cpuset` : si le cgroup restreint `cpuset.mems` à un sous-ensemble de nœuds, une politique qui référence un nœud extérieur échoue ou est filtrée selon les cas ; vérifiez le fichier `cpuset.mems` du cgroup concerné et `numactl -H` dans le même environnement. Enfin, `set_mempolicy` est une propriété du thread, pas du processus : un nouveau thread hérite de la politique du créateur au moment du `pthread_create`, mais un changement ultérieur dans un thread n'affecte pas les autres. Pour un serveur multi-threads, fixez la politique dans chaque thread après son épinglage, ou utilisez `mbind` sur les régions partagées.

En ligne de commande :

```bash
numactl --cpunodebind=0 --membind=0 ./app
numactl --cpunodebind=0 --preferred=0 ./app
numactl --interleave=all ./app
```

**cpuset et cgroup** : un cgroup cpuset restreint à la fois les CPU (`cpuset.cpus`) et les nœuds mémoire (`cpuset.mems`). C'est la manière propre d'isoler un service dans une partition NUMA ; le processus ne peut pas allouer sur un nœud hors de son `mems` (il peut échouer ou être contraint). En combinaison avec `MemoryMax`/`MemoryHigh`, cela donne une isolation forte.

**`numa_balancing`** : le noyau peut détecter des accès mémoire distants et migrer automatiquement des pages (et des tâches) pour améliorer la localité. C'est utile pour des charges générales, mais pour un système HFT, les migrations, les promotions/démotions de pages et les `numa_migrate` créent de la variabilité et des TLB shootdowns. On le désactive généralement (`numa_balancing=disable` ou `kernel.numa_balancing=0`) et on gère le placement explicitement. Vérifiez `cat /proc/sys/kernel/numa_balancing` et les compteurs `numa_pte_updates`, `numa_hint_faults` dans `/proc/vmstat`.

Le mécanisme d'AutoNUMA repose sur une protection temporaire des pages : lors d'un défaut de page, le noyau peut marquer la PTE comme non présente pour intercepter les accès suivants et compter les fautes par nœud ; si les fautes distantes dépassent un seuil, il planifie une migration de page ou de thread. Chaque interception de PTE provoque un défaut de page et un `numa_pte_updates` du compteur, ce qui est exactement le genre d'événement que l'on cherche à éliminer sur le hot path. Le scanner périodique d'AutoNUMA parcourt aussi les tâches et peut déplacer un thread vers le nœud de ses accès, dégradant l'affinité que vous aviez fixée si elle n'est pas stricte. Sur un serveur HFT, la désactivation évite ces défauts de page « pédagogiques » et rend le placement prévisible ; elle n'empêche pas le noyau de gérer correctement la mémoire, mais elle vous laisse responsable du first-touch et des politiques. Si vous ne pouvez pas redémarrer, le réglage `kernel.numa_balancing` peut être modifié à chaud et persiste via `sysctl` ; vérifiez aussi que `numad` ou un service de gestion de la mémoire n'ajoute pas sa propre politique. Après désactivation, contrôlez `numa_hint_faults` et `numa_pte_updates` : ils doivent rester stables ou nuls pendant la charge nominale.

**`get_mempolicy` et `move_pages`** : `get_mempolicy` permet de lire la politique d'une plage ou d'une adresse ; `move_pages` déplace des pages vers des nœuds (réservé au diagnostic/démarrage, pas au hot path). L'outil `migratepages`/`migrate_pages` existe aussi.

## 5.4 Allocateurs et pools

Dans le hot path, **la meilleure allocation est celle qui n'a pas lieu**. Les allocations dynamiques apportent : verrous ou magasins par thread, recherche de blocs, fragmentation, défauts de page, appels `mmap`/`munmap` (TLB shootdowns), et parfois du travail en arrière-plan. Même les allocateurs modernes (jemalloc, tcmalloc, mimalloc, rpmalloc) sont excellents mais restent plus lents qu'un accès à un pool local.

Regardons ce qui se passe réellement dans un allocateur par défaut comme glibc malloc. Un petit objet vient d'un bac (*bin*) ou du cache par thread (*tcache*) sans verrou dans le cas courant ; un plus gros objet peut venir d'une arène par thread, et une allocation très grande passe par `mmap` directement, tandis qu'une libération rend éventuellement la zone au noyau par `munmap`. Le seuil de `mmap` est dynamique et peut changer après des libérations. Conséquence : une bibliothèque qui crée et détruit des objets de taille moyenne peut basculer entre le tas et des mappings dédiés, provoquer des défauts de page, des changements de tables de pages et des shootdowns, et laisser de la mémoire fragmentée. Les allocations multi-threads peuvent aussi se disputer un verrou d'arène ou un cache global si le cache par thread est saturé ou désactivé. Même avec jemalloc, une libération croisée entre threads (allocation dans un thread, libération dans un autre) peut traverser plusieurs arènes et coûter cher. Un pool par cœur supprime ces chemins : le thread propriétaire prend un bloc dans une liste libre locale, sans verrou, sans défaut de page et sans changement de mapping. Il faut alors dimensionner le pool, décider de la politique quand il est vide (rejet, croissance hors hot path, alerte) et vérifier que les objets recyclés ne conservent pas de pointeurs vers des données libérées. Les destructeurs C++ sont un piège particulier : un `shared_ptr` libéré dans le thread critique peut exécuter un destructeur non trivial, libérer de la mémoire ou prendre un verrou, alors que le comptage de références lui-même est atomique et partagé. Sur le hot path, préférez des indices, des pools et des types triviaux dont la durée de vie est explicite.

**Stratégies** :

1. **Pré-allouer** toutes les structures pendant l'initialisation, avant l'entrée en phase de trading.
2. **Pools par cœur** : chaque thread possède un pool d'objets libres, sans verrou, idéalement sur sa propre mémoire NUMA. Les tailles sont fixes ou en classes.
3. **Arènes / slab** : pour des objets de même taille, une liste libre locale (par exemple un `std::vector` de blocs libres) suffit ; pour des tailles variées, des classes de tailles ou un bump allocator par phase.
4. **Réutiliser** : ring buffers, tableaux de messages, objets d'ordre/carnet recyclés ; éviter `new/delete`, `malloc/free`, `std::string`, `std::vector` qui s'agrandit, `shared_ptr` (comptage atomique partagé) sur le hot path.
5. **Huge pages pour les gros buffers** : pools heap alignés, mappés avec `MAP_HUGETLB` ou THP `MADV_HUGEPAGE` + pré-touch, sur le bon nœud.
6. **Allocateurs alternatifs** : jemalloc (`MALLOC_CONF`, arènes, profils), tcmalloc, mimalloc, rpmalloc. Ils ne remplacent pas un pool par cœur dans le hot path, mais améliorent la fragmentation et la contention des allocations de contrôle. Mesurez `malloc`/`free` avec `perf` et vérifiez que la taille de votre charge ne déclenche pas de `mmap`/`munmap` fréquents.

**Danger des destructeurs et des bibliothèques** : `std::string` peut allouer sur une opération inattendue (SSO dépassé), `std::map` alloue un nœud par insertion, `std::function` peut allouer, les exceptions déroulent la pile, les mutex de bibliothèque peuvent bloquer. Auditez le hot path avec `ltrace`/`perf` ou des wrappers d'allocation personnalisés en debug.

**`mlock` et `mlockall`** : sans verrouillage, les pages peuvent être échangées (swap) ou récupérées sous pression mémoire (pages anonymes -> swap, pages de fichier -> page cache). Pour un HFT :

```c
mlockall(MCL_CURRENT | MCL_FUTURE);
// ou mlock(ptr, len) après pré-touch
```

Vérifiez `ulimit -l` (`RLIMIT_MEMLOCK`) et, avec systemd, `LimitMEMLOCK=infinity`. Attention : `mlockall(MCL_FUTURE)` peut faire échouer les allocations futures si la limite est dépassée ; dimensionnez la mémoire et surveillez. `mlock` ne garantit pas le placement NUMA ; il empêche l'expulsion et le swap. `mlock2` avec `MLOCK_ONFAULT` verrouille paresseusement, ce qui évite un blocage d'initialisation mais laisse des défauts de page au premier accès, souvent inacceptable sur le hot path.

**Swap et overcommit** : pour un serveur HFT, désactivez le swap ou réduisez-le au minimum (`swapoff -a`, `vm.swappiness` faible) et dimensionnez la mémoire avec une marge. `vm.overcommit_memory=1` peut masquer une sursouscription ; `=2` (mode strict) peut faire échouer des allocations volumineuses. Le choix dépend de votre plateforme ; documentez-le et surveillez `CommitLimit`/`Committed_AS`. Les pages `mlock`ées comptent dans le verrouillage et ne doivent pas être laissées sans limite.

**OOM killer** : si la mémoire est épuisée, le noyau choisit un processus (ou un cgroup avec `memory.oom.group`) et le tue. Un processus HFT tué au pire moment est un risque majeur. Stratégies : pools dimensionnés, marges, limites cgroup, `oom_score_adj` (-1000 pour les processus critiques ? attention aux effets de bord et aux OOM cgroup), surveillance PSI, redémarrage contrôlé, et tests de charge mémoire.

## 5.5 Fichiers, `mmap` et page cache

Deux façons de lire un fichier : `read()` (copie dans un buffer utilisateur) ou `mmap()` (projette le page cache dans l'espace virtuel). En HFT :

- **`read`** : simple, le page cache est déjà là si le fichier a été lu récemment ; le coût est la copie. `posix_fadvise(POSIX_FADV_WILLNEED)` et `POSIX_FADV_DONTNEED` peuvent aider.
- **`mmap`** : pas de copie, mais des défauts de page mineurs au premier accès et des TLB misses ; les pages peuvent être récupérées sous pression (page cache) et rechargées (majeur si stockage lent). `MAP_POPULATE` pré-charge ; `mlock` verrouille ; `madvise(MADV_WILLNEED)` donne un indice de prélecture.

Le page cache est une copie des blocs de fichiers en mémoire gérée par le noyau. Avec `read`, le noyau copie les données du page cache vers le buffer utilisateur, ce qui ajoute une copie mais laisse le fichier sous forme de pages 4 Ko ou de folios dans le page cache. Avec `mmap`, les pages du fichier sont projetées dans l'espace virtuel du processus ; le premier accès à une page non résidente déclenche un défaut de page mineur qui mappe la page du page cache (ou un défaut majeur qui lit le disque si elle n'est pas en cache). Le page cache est récupérable : sous pression mémoire, le noyau peut évincer des pages propres sans les écrire, et un accès ultérieur refait un défaut majeur. `mlock` empêche cette éviction pour les pages verrouillées, mais compte dans `RLIMIT_MEMLOCK` et consomme de la mémoire non récupérable ; il faut donc verrouiller des régions dimensionnées et surveiller la pression mémoire. Un fichier de données de marché de plusieurs gigaoctets ne doit pas être mappé puis lu de façon aléatoire sur le hot path sans préchargement et sans contrôle du placement NUMA des pages ; en pratique on lit ou mappe à l'initialisation, on touche les pages utiles, on les verrouille, puis on les indexe dans des structures compactes. Pour l'écriture de journaux, préférez un buffer pré-alloué et un thread d'écriture dédié plutôt qu'un `mmap` partagé que le noyau peut salir ou récupérer.

Pour des fichiers critiques (paramètres, carnets de référence, tables), préchargez, tactilez et `mlock`ez pendant l'initialisation. Évitez d'`mmap`er de gros fichiers de log dans le hot path ; le page cache peut être évincé. `O_DIRECT` évite le page cache mais impose des I/O synchrones et des alignements ; rarement utile pour la latence CPU, utile pour certains accès stockage. Les journaux et logs doivent être écrits hors du chemin critique, sur un cœur et un appareil dédiés, avec des buffers pré-alloués.

## 5.6 TP 4 : NUMA, first-touch et politiques mémoire

**Objectif** : reproduire un problème de first-touch, le corriger avec une politique mémoire, et mesurer l'effet des accès distants.

**Prérequis** : machine avec au moins deux nœuds NUMA (ou accepter la variante mono-nœud pour les politiques sans accès distant).

**But des étapes.** L'étape 1 établit la carte réelle (nœuds, CPU, distances) sans laquelle on ne peut pas interpréter les mesures. L'étape 2 force un first-touch distant avec `--membind=1` depuis un CPU du nœud 0 et vérifie le placement dans `numastat -p`/`numa_maps`. L'étape 3 corrige par un first-touch local (`--membind=0`) : le thread alloue et initialise sur son propre nœud, puis l'on compare les deux scénarios à charge identique. L'étape 4 remplace le choix de `numactl` par une politique explicite (`mbind`/`MPOL_BIND`), y compris le cas volontairement défavorable d'un thread sur le nœud 1 lisant un buffer lié au nœud 0, et observe les échecs quand la politique est impossible. L'étape 5 combine pages géantes et NUMA pour vérifier que la taille de page ne corrige pas un mauvais placement, et que `numa_balancing` ajoute ou non de la variabilité.

**Étape 1 : Topologie.** Relevez les nœuds, les distances et les CPU.

```bash
numactl -H
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
```

**Étape 2 : First-touch distant.** Enregistrez d'abord le programme `/tmp/numa_touch.c` fourni à la section « Programme complet », compilez-le, puis forcez son allocation et son pré-touch sur le nœud 1 depuis un CPU du nœud 0. Chaque défaut de page passe alors par le chemin inter-sockets, ce qui dégrade le débit de pré-touch. Pour observer le placement pendant que le processus vit, passez l'argument de délai `30` (secondes) et lancez-le en arrière-plan.

```bash
gcc -O2 -Wall -Wextra -o /tmp/numa_touch /tmp/numa_touch.c
numactl --cpunodebind=0 --membind=1 /tmp/numa_touch 256 30 &
PID=$!
numastat -p "$PID"
grep -H . /proc/"$PID"/numa_maps 2>/dev/null | head
perf stat -e cycles,instructions,page-faults,minor-faults \
  numactl --cpunodebind=0 --membind=1 /tmp/numa_touch 256
wait "$PID"
```

**Étape 3 : Correction par first-touch local.** Relancez le même programme avec `--membind=0` (ou, si le nœud 1 a des CPU, `--cpunodebind=1 --membind=1`). Les pages sont allouées et touchées sur le nœud du CPU qui les utilise. Comparez le débit, les défauts de page et le placement affiché par `numastat -p` et `numa_maps` : `N0=65536 N1=0` pour 256 MiB sur le nœud 0.

```bash
numactl --cpunodebind=0 --membind=0 /tmp/numa_touch 256 30 &
PID=$!
numastat -p "$PID"
wait "$PID"
```

**Étape 4 : Politique explicite.** Écrivez une variante du programme avec `mbind(ptr, len, MPOL_BIND, mask_n0, ...)` avant le toucher, et une variante `MPOL_BIND` sur le nœud 0 alors que le thread tourne sur le nœud 1 (accès distant forcé). Mesurez les deux. Que se passe-t-il si `MPOL_BIND` pointe vers un nœud sans mémoire disponible ou avec `MPOL_MF_STRICT` ?

**Étape 5 : Huge pages et NUMA.** Réservez des pages 2 Mo sur chaque nœud (`/sys/devices/system/node/node*/hugepages/hugepages-2048kB/nr_hugepages`), mappez sur le nœud local et mesurez. Vérifiez `numastat -m` et `smaps_rollup`. Testez `numa_balancing` activé/désactivé si votre machine le permet (redémarrage ou sysctl), et observez les compteurs `numa_*` dans `/proc/vmstat`.

**Résultat attendu** : un accès distant est plus lent et moins prévisible ; le first-touch local ou un `mbind` bien placé rétablit la latence ; les politiques strictes peuvent échouer si le nœud cible est plein, ce qui est préférable à une allocation silencieuse sur le mauvais nœud dans un système HFT.

**Critères de réussite** : vous avez identifié le placement des pages avant/après correction, mesuré le surcoût distant, et savez choisir entre first-touch, `mbind`, `MPOL_BIND`, `MPOL_PREFERRED` et `cpuset`.

### Programme complet prêt à copier

Enregistrez ce programme dans `/tmp/numa_touch.c`. Il mappe et pré-touche un tableau de 256 MiB, avec un délai optionnel en secondes pour pouvoir l'inspecter. Lancé avec `numactl`, il compare le placement local et distant sans modifier le code.

```c
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>
#include <unistd.h>

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

int main(int argc, char **argv) {
    size_t mb = argc > 1 ? strtoul(argv[1], NULL, 10) : 256;
    unsigned delay = argc > 2 ? (unsigned)strtoul(argv[2], NULL, 10) : 0;
    size_t bytes = mb << 20;
    char *p = mmap(NULL, bytes, PROT_READ | PROT_WRITE,
                   MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (p == MAP_FAILED) { perror("mmap"); return 1; }

    double t0 = now();
    uint64_t sum = 0;
    for (size_t i = 0; i < bytes; i += 4096) {
        p[i] = (char)(i >> 12);
        sum += (unsigned char)p[i];
    }
    double elapsed = now() - t0;
    printf("%zu MiB touchés en %.4f s (%.1f Mo/s) sum=%llu\n",
           mb, elapsed, mb / elapsed, (unsigned long long)sum);
    if (delay) sleep(delay);
    return 0;
}
```

Compilez et comparez les placements :

```bash
# Enregistrez d'abord le programme ci-dessus dans /tmp/numa_touch.c
gcc -O2 -Wall -Wextra -o /tmp/numa_touch /tmp/numa_touch.c
numactl -H
numastat -m
numactl --cpunodebind=0 --membind=0 /tmp/numa_touch 256
numactl --cpunodebind=0 --membind=1 /tmp/numa_touch 256
numactl --cpunodebind=0 --preferred=0 /tmp/numa_touch 256
perf stat -e cycles,instructions,page-faults,minor-faults \
  numactl --cpunodebind=0 --membind=0 /tmp/numa_touch 256
```

Adaptez les nœuds à votre topologie. Le placement distant alloue et touche les pages depuis l'autre socket : le débit de first-touch baisse et `numastat`/`perf` montrent l'activité distante. Pour inspecter le placement pendant l'exécution, passez l'argument de délai (`30`) et lancez le programme en arrière-plan, puis utilisez `numastat -p <pid>` et `grep -H hugepages /sys/devices/system/node/node*/meminfo`.

### Lecture pas à pas du programme et des commandes

**Le programme `numa_touch.c`.**

- `size_t bytes = mb << 20;` : convertit des MiB en octets (256 MiB = 268 435 456 octets, soit 65 536 pages de 4 Kio). Le paramètre est volontairement en MiB pour lire facilement la taille du buffer.
- `mmap(NULL, bytes, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS, -1, 0)` : réserve la plage virtuelle. Aucune page physique n'est encore choisie ; le nœud dépendra du thread qui touchera chaque page et de sa politique au moment du défaut de page.
- `clock_gettime(CLOCK_MONOTONIC, ...)` et `now()` : chronomètre monotone, non affecté par les changements d'heure ; il mesure la durée du **premier toucher** (allocation + mapping), pas une lecture chaude. La précision est suffisante pour comparer des runs de plusieurs dizaines de millisecondes.
- `for (size_t i = 0; i < bytes; i += 4096) { p[i] = ...; sum += p[i]; }` : écrit un octet par page puis le relit. C'est le **pré-touch** explicite : chaque itération provoque un défaut de page mineur (allocation d'un cadre et mise à jour du PTE), puis l'écriture matérialise la page sur le nœud courant. Le pas de 4 096 doit correspondre à la taille de page de la plateforme ; avec des pages géantes, cette boucle ne pré-touche qu'un octet par page de 4 Kio et ne crée pas de THP à elle seule (il faut `madvise` ou le pool).
- `if (delay) sleep(delay);` : maintient le processus vivant après le pré-touch pour permettre l'inspection avec `numastat -p` et `/proc/<pid>/numa_maps` ; il ne fait pas partie de la mesure.
- `printf("%zu MiB touchés en %.4f s (%.1f Mo/s)...", mb, elapsed, mb / elapsed, ...)` : le débit affiché est le nombre de MiB pré-touchés par seconde. Un débit plus faible en accès distant qu'en local est le symptôme attendu, mais il dépend aussi du coût des défauts de page et de la bande passante mémoire : ce n'est pas une mesure de latence d'accès chaude. Pour la latence chaude, utilisez le programme du TP 3 (parcours aléatoire) ou une boucle de lecture après pré-touch.

**Lire les commandes.**

- `gcc -O2 -Wall -Wextra ...` : compile sans supprimer la boucle de pré-touch (elle a un effet observable et `sum` est utilisé). Vérifiez qu'aucun avertissement ne signale une conversion de taille ou un type tronqué.
- `numactl -H` et `numastat -m` : relevez la carte et l'état **avant** l'expérience. `numastat -m` agrège par nœud les statistiques mémoire (`MemTotal`, `MemFree`, `Active`, `Shmem`, etc.), pas les compteurs `Numa_Hit`/`Numa_Miss` ; pour ces derniers, utilisez `numastat` sans `-m` (compteurs globaux depuis le démarrage). Notez la consommation initiale pour distinguer vos allocations de celles des autres services.
- `numactl --cpunodebind=0 --membind=0 /tmp/numa_touch 256` : exécute le thread sur un CPU du nœud 0 et impose que ses allocations soient sur le nœud 0 ; c'est le cas « local » de référence. `--membind=1` avec le même `--cpunodebind=0` force le thread du nœud 0 à allouer/toucher sur le nœud 1 : le débit de pré-touch baisse, et le premier toucher paie le chemin inter-sockets à chaque défaut.
- `--preferred=0` : compare la politique préférentielle ; sur une machine où le nœud 0 a de la mémoire libre, le résultat doit ressembler au local, mais la garantie de localité n'est pas stricte si le nœud se remplit.
- `perf stat -e cycles,instructions,page-faults,minor-faults numactl ...`: `page-faults` et `minor-faults` doivent être du même ordre que le nombre de pages touchées (environ 65 536 pour 256 MiB), ce qui vérifie que le pré-touch fait bien un défaut par page. Un écart important (par exemple beaucoup plus de fautes) signale des THP, des migrations ou une fragmentation ; un écart plus faible peut venir d'un compteur qui ne voit qu'une partie des fautes selon l'environnement.
- Pour observer `numastat -p <pid>` et `numa_maps`, le programme doit rester vivant : passez l'argument de délai (`30`) et lancez-le en arrière-plan (`&`), puis lisez `numastat -p <pid>` et `/proc/<pid>/numa_maps`. `numastat -p` montre la mémoire du processus par nœud (`Total`, `Heap`, `Stack`, etc.) ; dans `numa_maps`, la ligne du mapping affiche la politique et le nombre de pages par nœud (`N0=65536 N1=0` par exemple). Si vous voyez `N0=0 N1=65536` alors que le thread est sur le nœud 0, la politique ou le thread d'allocation n'est pas celui attendu. Les compteurs `numa_miss` de `numastat`/`/proc/vmstat` ne comptent pas les lectures distantes : ils signalent qu'une allocation contrainte vers un nœud n'a pas pu être satisfaite sur ce nœud. Pour quantifier les accès distants, utilisez `perf` (événements mémoire/uncore selon le matériel) ou comparez les débits locaux et distants.
- Enfin, ne comparez que des runs avec la même charge, le même nombre de pages et le même état de fragmentation. Un premier run après démarrage peut être plus rapide qu'un run après plusieurs expériences parce que la mémoire fraîche est plus facile à allouer.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Mémoire toujours sur le nœud 0 | Thread d'allocation sur nœud 0, first-touch | Allouer/toucher depuis le thread cible, `mbind` avant le toucher |
| `mbind` sans effet | Pages déjà touchées, options absentes | Appliquer avant le first-touch ou ajouter `MPOL_MF_MOVE` (coûteux) |
| `ENOMEM` ou `EFAULT` sur `mbind` | Nœud hors cpuset, politique impossible, `MPOL_MF_STRICT` | Vérifier `numactl -H`, `cpuset.mems`, assouplir ou changer de nœud |
| Pages géantes inégalement réparties | Pool global, allocation sur un seul nœud | Réserver les pages par nœud, mapper et toucher sur le nœud cible |
| Latence instable malgré placement | `numa_balancing` actif, IRQ distantes, migrations | Désactiver `numa_balancing`, vérifier IRQ/affinité, isoler les cœurs |
| `mlockall` échoue | `RLIMIT_MEMLOCK` trop bas | Augmenter la limite via systemd/limits, dimensionner la mémoire verrouillée |

## 5.7 Vérifiez votre compréhension

1. Pourquoi une allocation `malloc` n'a-t-elle pas de nœud NUMA avant le premier accès ? Comment le garantir ?
2. Quelle est la différence entre `MPOL_BIND` et `MPOL_PREFERRED` en cas de mémoire insuffisante ?
3. Pourquoi `numa_balancing` peut-il dégrader un système HFT ?
4. Pourquoi `mlock` ne remplace-t-il pas une politique NUMA ?
5. Pourquoi `MLOCK_ONFAULT` est-il risqué pour un hot path ?
6. Pourquoi les pages géantes doivent-elles être réservées/réparties par nœud ?

**Éléments de réponse**

1. Parce que Linux alloue les pages physiques au premier toucher, sur le nœud du CPU qui écrit :
    - Pour garantir un placement, allouer/toucher depuis le thread du nœud cible ou appliquer `mbind`/`set_mempolicy` avant le first-touch.

2. `MPOL_BIND` restreint l'allocation aux nœuds listés et peut échouer si elles sont indisponibles :
    - `MPOL_PREFERRED` se rabat sur un autre nœud si le nœud préféré est plein, au prix d'une localité non garantie.

3. Parce qu'il migre pages et threads en réaction à des défauts distants, ce qui introduit des TLB shootdowns, des migrations et de la variabilité au moment où la latence doit être déterministe.

4. Parce que `mlock` empêche le swap/l'expulsion mais ne choisit pas le nœud physique des pages :
    - Un buffer verrouillé peut rester sur un nœud distant.

5. Parce que `MLOCK_ONFAULT` laisse les pages non résidentes jusqu'au premier accès sur le chemin critique, ce qui provoque des défauts de page et des latences imprévisibles.

6. Parce que le pool est global par défaut et que les pages peuvent être allouées sur un nœud différent de celui où tourne le thread :
    - Il faut répartir le pool par nœud et mapper/toucher localement.


> **À retenir**
> - **First-touch** détermine le placement réel : allouez et touchez là où le thread travaille.
> - `MPOL_BIND` garantit la localité (ou échoue), `MPOL_PREFERRED` tolère le repli, `MPOL_INTERLEAVE` privilégie la bande passante au détriment de la latence.
> - **Pré-allouez, pré-touchez, mlockez, pool par cœur** ; pas d'allocation dynamique dans le hot path.
> - **Désactivez `numa_balancing`** pour la latence et vérifiez le placement avec `numastat`/`numa_maps`.
<!-- DETAIL:FIN -->
