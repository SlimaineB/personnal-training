# Module 5 — NUMA, allocation et politiques mémoire

> [← Module 4](05-module-4-tlb.md) · [Index](README.md) · [Module 6 →](07-module-6-ordonnancement.md)

## 📖 Leçon du jour

Tu vas apprendre que sur un serveur multi-sockets, **toute la mémoire n'est pas à la même distance du CPU**. Un accès local coûte 80 à 120 ns ; un accès distant 130 à 220 ns, parfois plus quand l'interconnexion est congestionnée. Le piège : rien dans ton code ne dit « je suis sur le mauvais nœud ». Seuls le placement réel des pages, l'affinité des threads et quelques outils (`numactl`, `numastat`, `numa_maps`) le révèlent. À la fin, tu sauras expliquer le **first-touch**, choisir une **politique mémoire** (`MPOL_BIND`, `MPOL_PREFERRED`, `MPOL_INTERLEAVE`), gérer des **pools par cœur**, **verrouiller** la mémoire sans te rendre vulnérable à l'OOM, et mesurer le tout au TP 4.

**Durée** : 4 h · **Prérequis** : modules 3 et 4 · **TP associé** : TP 4.

> ⚠️ **Avertissement** : ce chapitre manipule `numactl`, `mbind`, `set_mempolicy`, `kernel.numa_balancing`, `mlockall`, le swap et les pools de pages géantes par nœud. Toutes ces opérations se font sur une **machine de test**. Les commandes système sont accompagnées de leur rollback ; ne désactive jamais le swap ou `numa_balancing` sur une production sans mesure ni plan de retour.

---

## 🏭 L'analogie du prof : les deux entrepôts du libraire

Un libraire possède deux entrepôts : celui **derrière sa boutique** (mémoire locale) et celui **de l'autre côté de la ville** (mémoire distante). Quand il prépare une commande, il prend les livres dans l'entrepôt du quartier : quelques minutes. S'il doit traverser la ville, il lui faut **une fois et demie à deux fois plus de temps**, et le camion est partagé avec tous les autres libraires (bande passante de l'interconnexion).

Qui décide où vont les livres ? **Le premier geste** : quand une palette arrive, elle est rangée dans l'entrepôt où se trouve la personne qui la décharge. C'est le **first-touch**. Si l'apprenti du quartier 0 décharge toute la marchandise destinée à la boutique du quartier 1, chaque client du quartier 1 traversera la ville pour chaque livre.

Les **politiques mémoire** sont les consignes données aux magasiniers : « range uniquement dans l'entrepôt 0, et si c'est plein, refuse la palette » (`MPOL_BIND`) ; « préfère l'entrepôt 0, mais débrouille-toi ailleurs s'il est plein » (`MPOL_PREFERRED`) ; « répartis les palettes en alternance entre les deux entrepôts » (`MPOL_INTERLEAVE`, bon pour le débit, mauvais pour la latence).

Enfin, `mlock` est le **cadenas** qu'on met sur une palette pour qu'elle ne parte pas au sous-sol (le swap) : il ne change pas l'entrepôt où elle se trouve. Et `numa_balancing`, c'est un livreur nocturne qui déplace des palettes selon les commandes de la veille : pratique en général, mais il met le désordre pendant l'inventaire.

---

## 5.1 Pourquoi NUMA change la latence

Chaque socket (ou groupe de cœurs, selon le mode BIOS) est un **nœud NUMA** doté de son propre contrôleur mémoire. Un cœur accède :

- à la **mémoire locale** (même nœud) via son contrôleur : latence et bande passante maximales ;
- à la **mémoire distante** (autre nœud) via l'interconnexion inter-sockets (UPI, Infinity Fabric) : latence souvent **multipliée par 1,5 à 2**, bande passante réduite et **partagée**.

> 🛠️ **Commande** : lire la carte NUMA avant toute mesure.
>
> ```bash
> numactl -H
> lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
> ```

Exemple de sortie indicative :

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

### Lecture pas à pas de `numactl -H`

- `available: 2 nodes (0-1)` : nombre de nœuds exposés par le noyau. Il dépend du BIOS (NPS/SNC) et peut **dépasser le nombre de sockets**.
- `node 0 cpus:` et `node 1 cpus:` : CPU logiques rattachés à chaque nœud. Sers-t'en pour choisir les cœurs critiques et vérifier qu'ils ne sont pas à cheval sur deux nœuds.
- `size` / `free` : capacité totale et mémoire libre du nœud. Un `free` faible sur un nœud alors que l'autre est libre explique un échec de `MPOL_BIND`.
- `node distances` : matrice **relative** — 10 sur la diagonale (local), 21 entre sockets ici. Ce n'est **pas** une latence en nanosecondes, mais un ordre de grandeur : 21 ≈ deux fois plus loin que 10.
- `lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE` complète la carte : `CPU` est le numéro logique (SMT inclus), `CORE` le cœur physique, `SOCKET` le paquet, `NODE` le nœud NUMA. Un même `CORE` sur deux lignes = deux threads SMT ; un même `NODE` avec des `CORE` différents = cœurs physiques partageant le même contrôleur.

```mermaid
flowchart LR
    subgraph N0["Nœud NUMA 0"]
        C0["Cœurs du socket 0<br/>et leur L3"]
        M0["Contrôleur mémoire 0<br/>DRAM locale 80 à 120 ns"]
    end
    subgraph N1["Nœud NUMA 1"]
        C1["Cœurs du socket 1<br/>et leur L3"]
        M1["Contrôleur mémoire 1<br/>DRAM locale 80 à 120 ns"]
    end
    C0 -->|"accès local, distance 10"| M0
    C1 -->|"accès local, distance 10"| M1
    C0 -->|"accès distant, distance 21<br/>130 à 220 ns"| M1
    C1 -->|"accès distant, distance 21"| M0
    style N0 fill:#e8f1fb,stroke:#1d4ed8
    style N1 fill:#e8f7f1,stroke:#047857
    style M0 fill:#fff7e8,stroke:#9a5b06
    style M1 fill:#fff7e8,stroke:#9a5b06
```

📐 **[Schéma : NUMA, first-touch et politiques mémoire](diagrams/numa.svg)**

### Traduire la distance en temps

Un accès local à la DRAM se situe souvent autour de **80 à 120 ns** sur les serveurs récents ; un accès distant **1,5 à 2 fois plus lent**, soit **130 à 220 ns**, parfois davantage selon la congestion. L'écart paraît faible, mais il s'applique à **chaque accès qui rate les caches**.

**Exemple chiffré** : 90 ns en local contre 160 ns en distant, soit **70 ns de plus**, c'est-à-dire **210 cycles à 3 GHz par accès**. Un parcours dépendant de 1 000 accès paie donc **70 µs de plus** — et jusqu'à 100 à 150 µs quand l'écart atteint 100 à 150 ns par accès. Ce coût peut dépasser tout le budget de latence d'une décision.

**La bande passante est locale elle aussi** : saturer le contrôleur d'un nœud ralentit tous ses cœurs, même si l'autre nœud est libre. Un cœur qui lit sur un autre socket consomme la bande passante de son socket émetteur **et** du socket cible via le lien. Un benchmark mono-thread sur un buffer distant peut sembler acceptable alors que la charge réelle multi-threads s'effondre, car le lien devient partagé.

**Topologies modernes** : AMD EPYC expose souvent 8, 12 ou 16 canaux mémoire répartis en plusieurs nœuds (NPS1, NPS4…) et des CCD avec leur propre L3 ; Intel Xeon peut exposer 2 nœuds par socket ou des modes SNC (*Sub-NUMA Clustering*). Un réglage NPS/SNC change radicalement les distances ; `lstopo` et le BIOS donnent la topologie réelle.

> 💡 **Idée clé** : **un thread critique, ses buffers, ses piles, ses files réseau et ses interruptions doivent être sur le même nœud NUMA.** Le code, les données froides et la télémétrie peuvent être ailleurs.

---

## 5.2 First-touch : la règle d'or de l'allocation

Linux alloue les pages physiques **au premier toucher** (*first-touch*), sur le nœud du CPU qui déclenche le défaut de page. Un `malloc` ou un `mmap` ne réserve souvent que l'**espace virtuel** : aucune page physique n'est choisie avant le premier accès.

Conséquence : si ton thread principal (nœud 0) alloue et initialise tous les buffers avant de créer les threads de travail (nœud 1), les buffers sont sur le nœud 0 et les threads du nœud 1 font des **accès distants**. Le mécanisme est celui du défaut de page : le noyau alloue un cadre dans la zone du nœud correspondant à la **politique du thread courant au moment du défaut**, met à jour la table de pages, puis reprend l'instruction.

**Exemple chiffré du piège.** Un buffer de 256 Mio représente `256 × 1024 / 4 = 65 536` pages de 4 Kio. Le thread principal, épinglé sur le nœud 0, alloue et remplit le buffer : les 65 536 pages sont sur le nœud 0. Un thread de travail sur le nœud 1 parcourt ensuite une table de 1 000 entrées pointant dans ce buffer. Si chaque accès rate les caches et vise une page du nœud 0, chaque accès paie 160 ns au lieu de 90 ns : **70 µs de plus** pour 1 000 accès dépendants. Après correction, `numastat -p <pid>` doit montrer les pages du thread 1 sur le nœud 1, et `numa_maps` afficher `N0=65536 N1=0` pour un buffer local au nœud 0.

**Les bons réflexes** :

1. **Créer et épingler les threads avant** d'allouer et de toucher leurs buffers ; chaque thread alloue et initialise ses propres buffers locaux.
2. **Toucher explicitement** chaque page (écrire un octet par page, ou `MAP_POPULATE`) pour matérialiser l'allocation avant la phase critique.
3. **Vérifier** avec `numastat -p <pid>`, `/proc/<pid>/numa_maps`, `move_pages` ou `numastat -m`.
4. **Éviter les allocations paresseuses sur le hot path** : un premier accès provoque un défaut de page, voire une compaction ou une migration.

> ⚠️ **Piège** : `malloc` ou `mmap` « n'appartient » pas au nœud où l'appel a été fait, et `mlock` ne fixe pas le placement. C'est le **premier accès** qui décide. Autre erreur : lancer un benchmark avec `numactl --membind=0` puis conclure sur le NUMA en oubliant que le benchmark a lui-même modifié le placement qu'il prétend mesurer.

**MAP_POPULATE** pré-fault les pages au `mmap` en suivant la politique du processus : pour les pages anonymes, cela évite des défauts ultérieurs, mais peut bloquer à l'appel si la mémoire est sous pression. Pour un mapping de fichier, cela lit le fichier ; `mlock` empêche l'expulsion ultérieure.

**Deux threads, un seul buffer ?** Deux threads sur des nœuds différents ne peuvent pas être tous les deux locaux sur la même copie. Il faut **dupliquer le buffer par nœud** (chacun avec sa copie alimentée localement) ou déplacer le thread sur le nœud des données.

```mermaid
flowchart TD
    A["mmap ou malloc<br/>aucune page physique"] --> B["Politique appliquée avant le toucher<br/>set_mempolicy, mbind ou numactl"]
    B --> C["Premier accès en écriture<br/>défaut de page"]
    C --> D{"Politique du thread<br/>au moment du défaut"}
    D -->|"MPOL_DEFAULT ou LOCAL"| E["Page sur le nœud du CPU<br/>qui touche en premier"]
    D -->|"MPOL_BIND"| F["Page sur un nœud de la liste<br/>sinon échec"]
    D -->|"MPOL_PREFERRED"| G["Nœud préféré, repli<br/>sur un autre si plein"]
    D -->|"MPOL_INTERLEAVE"| H["Nœuds en tourniquet<br/>débit élevé, latence variable"]
    E --> I["Vérifier avec numa_maps<br/>et numastat -p"]
    F --> I
    G --> I
    H --> I
    style A fill:#e8f1fb,stroke:#1d4ed8
    style C fill:#fdecec,stroke:#b91c1c
    style D fill:#fff7e8,stroke:#9a5b06
    style I fill:#e8f7f1,stroke:#047857
```

---

## 5.3 Les politiques mémoire Linux

Un processus a une politique par défaut (`set_mempolicy`) et peut appliquer une politique à une région (`mbind`).

| Politique | Signification | Usage HFT |
|---|---|---|
| `MPOL_DEFAULT` | politique locale / nœud du CPU, ou politique du bloc mémoire parent | comportement par défaut, dépend du first-touch |
| `MPOL_LOCAL` | allouer sur le nœud du CPU courant | buffer local au thread |
| `MPOL_BIND` | allouer **uniquement** sur une liste de nœuds ; si impossible, échouer | épingler un buffer sur un nœud précis |
| `MPOL_PREFERRED` | préférer un nœud, basculer ailleurs s'il est indisponible | souplesse avec préférence locale |
| `MPOL_INTERLEAVE` | répartir les pages entre les nœuds en tourniquet | bande passante agrégée, latence variable ; rarement sur le hot path |
| `MPOL_WEIGHTED_INTERLEAVE` | interleave pondéré (noyaux récents) | cas spécifiques de bande passante |

### `mbind` et `set_mempolicy` en C

```c
#include <numaif.h>
#include <numa.h>

/* Placer une région sur le nœud 0 AVANT de la toucher */
unsigned long nodemask = 1UL << 0;               /* bit 0 = nœud 0 ; nœud 1 : 1UL << 1 */
if (mbind(ptr, len, MPOL_BIND, &nodemask, sizeof(nodemask) * 8,
          MPOL_MF_STRICT | MPOL_MF_MOVE) != 0)
    perror("mbind");

/* Politique par défaut du thread appelant : nœud 0 uniquement */
if (set_mempolicy(MPOL_BIND, &nodemask, sizeof(nodemask) * 8) != 0)
    perror("set_mempolicy");
```

**Lecture pas à pas du code** :

- `#include <numaif.h>` déclare `mbind`, `set_mempolicy` et les constantes `MPOL_*` ; `#include <numa.h>` fournit libnuma (édition de liens avec `-lnuma` si tu utilises ses utilitaires).
- `unsigned long nodemask = 1UL << 0;` : le bit 0 désigne le nœud 0 ; `(1UL << 0) | (1UL << 1)` désigne les nœuds 0 et 1.
- `mbind(ptr, len, MPOL_BIND, &nodemask, sizeof(nodemask) * 8, flags)` : `ptr` doit être aligné sur une page et `len` couvre la plage. Le cinquième argument est le **nombre de bits valides** du masque (`sizeof(unsigned long) * 8`), pas le nombre d'octets. `MPOL_BIND` impose la liste.
- **Sans `MPOL_MF_MOVE`**, seules les pages **pas encore touchées** respectent la politique. Avec `MPOL_MF_MOVE`, le noyau tente de déplacer les pages existantes : allocation sur le nœud cible, copie, mise à jour des tables et **TLB shootdowns** ; sur un buffer de plusieurs centaines de mégaoctets, cela peut prendre des millisecondes. À réserver à l'initialisation.
- `MPOL_MF_STRICT` fait échouer (ou signale, selon les options) si des pages ne peuvent pas respecter la politique ; sans `MPOL_MF_MOVE`, un `mbind` sur des pages déjà résidentes peut renvoyer `EFAULT` s'il détecte des pages hors politique.
- `set_mempolicy(...)` fixe la politique par défaut du **thread appelant** pour ses allocations futures : elle n'est ni rétroactive, ni partagée avec les autres threads. Un nouveau thread hérite de la politique de son créateur à la création, mais un changement ultérieur dans un thread n'affecte pas les autres. Appelle-la dans chaque thread après son épinglage.
- **L'ordre correct** : `mmap`/`malloc` (réservation virtuelle) → `mbind`/`set_mempolicy` → pré-touch sur le nœud cible. L'ordre inverse (allouer, toucher, puis `mbind`) ne déplace rien sans `MPOL_MF_MOVE`.
- Vérifie toujours le retour (`perror`) : un `mbind` sur une plage déjà peuplée ou hors cpuset peut échouer ; et contrôle le résultat dans `/proc/<pid>/numa_maps` (`N0=… N1=…`), pas seulement dans le code de retour.

### `numactl` en ligne de commande

```bash
numactl --cpunodebind=0 --membind=0 ./app    # thread et mémoire forcés sur le nœud 0
numactl --cpunodebind=0 --preferred=0 ./app  # préférence, repli possible
numactl --cpunodebind=0 --membind=1 ./app    # thread nœud 0, mémoire nœud 1 : distant
numactl --interleave=all ./app               # tourniquet sur tous les nœuds
numactl --show                               # politique effective du processus
```

- `--cpunodebind=0` restreint l'affinité du processus aux CPU du nœud 0 ; `--membind=0` impose les allocations sur le nœud 0 (équivalent pratique de `MPOL_BIND`). Ensemble, ils forcent le couple thread + mémoire sur le même nœud.
- `--preferred=0` est plus tolérant mais moins déterministe ; `--interleave=all` maximise la bande passante agrégée mais rend une partie de la mémoire distante pour un buffer critique.
- `numactl` applique la politique au **lancement** ; un thread qui change ensuite sa politique ou un cgroup `cpuset` plus restrictif modifient le résultat effectif. Vérifie avec `numactl --show` dans le processus et `numa_maps` sur le mapping.

**cpuset et cgroup** : un cgroup cpuset restreint à la fois les CPU (`cpuset.cpus`) et les nœuds mémoire (`cpuset.mems`). Le processus ne peut pas allouer hors de son `mems` (échec ou contrainte selon les cas). Combiné à `MemoryMax`/`MemoryHigh`, c'est une isolation forte ; mais une politique qui référence un nœud extérieur échoue ou est filtrée : vérifie `cpuset.mems` et `numactl -H` dans le même environnement (`/proc/<pid>/numa_maps` indique aussi `mems_allowed`).

### `numa_balancing` (AutoNUMA)

Le noyau détecte les accès distants et **migre automatiquement pages et threads** : il marque temporairement des PTE non présentes pour intercepter les accès, compte les fautes par nœud, puis planifie une migration si le seuil est dépassé. Chaque interception provoque un défaut de page et incrémente `numa_pte_updates` ; le scanner périodique peut aussi déplacer un thread, dégradant l'affinité que tu avais fixée.

C'est utile pour les charges générales, mais en HFT ces migrations, promotions/démotions de pages et **TLB shootdowns** créent de la variabilité au pire moment. On le désactive généralement et on gère le placement explicitement.

> 🛠️ **Commande système** : à faire sur machine de test (ou via paramètre de boot).
>
> ```bash
> cat /proc/sys/kernel/numa_balancing
> cat /proc/vmstat | grep -E 'numa_pte_updates|numa_hint_faults'
> sudo sysctl -w kernel.numa_balancing=0     # désactivation à chaud
> # rollback : sudo sysctl -w kernel.numa_balancing=1
> ```
>
> Après désactivation, `numa_pte_updates` et `numa_hint_faults` doivent rester stables pendant la charge nominale. Vérifie aussi que `numad` ou un service de gestion mémoire n'ajoute pas sa propre politique.

> ✅ **À retenir** : le first-touch décide du placement ; `mbind` et `set_mempolicy` s'appliquent **avant** le toucher ; `get_mempolicy` lit la politique, tandis que `move_pages` et `migratepages` déplacent des pages au diagnostic ou au démarrage, jamais sur le hot path.

---

## 5.4 Allocateurs, pools et verrouillage mémoire

Dans le hot path, **la meilleure allocation est celle qui n'a pas lieu**. Les allocateurs modernes (jemalloc, tcmalloc, mimalloc, rpmalloc) sont excellents, mais restent plus lents qu'un accès à un pool local.

**Ce que fait vraiment glibc `malloc`** : un petit objet vient d'un bac ou du cache par thread (`tcache`), sans verrou dans le cas courant ; un objet plus gros vient d'une arène par thread ; une allocation très grande passe par `mmap`, et une libération peut rendre la zone au noyau par `munmap`. Le seuil de `mmap` est dynamique. Résultat : une bibliothèque qui crée et détruit des objets de taille moyenne peut basculer entre le tas et des mappings dédiés, provoquer des défauts de page, des changements de tables et des **shootdowns**, et laisser de la mémoire fragmentée. Même avec jemalloc, une libération croisée entre threads peut traverser plusieurs arènes.

**Stratégies pour le hot path** :

1. **Pré-allouer** toutes les structures pendant l'initialisation, avant la phase de trading, et les pré-toucher.
2. **Pools par cœur** : chaque thread possède sa liste d'objets libres, sans verrou, de préférence sur **sa** mémoire NUMA ; tailles fixes ou classes de tailles.
3. **Arènes / slab / bump allocator** pour des tailles variées ; réutiliser ring buffers, tableaux de messages, objets d'ordre et de carnet.
4. **Éviter** `new`/`delete`, `std::string` (allocation si SSO dépassé), `std::map` (un nœud par insertion), `std::function`, `std::vector` qui s'agrandit, `shared_ptr` (comptage atomique partagé) sur le hot path.
5. **Pages géantes** pour les gros buffers : pools alignés, `MAP_HUGETLB` ou THP `MADV_HUGEPAGE` + pré-touch, **sur le bon nœud**.
6. **Allocateurs alternatifs** pour le contrôle et la fragmentation, mesurés avec `perf`, en vérifiant qu'aucun `mmap`/`munmap` fréquent n'apparaît.

> ⚠️ **Piège des destructeurs** : un `shared_ptr` libéré dans le thread critique peut exécuter un destructeur non trivial qui libère de la mémoire ou prend un verrou, alors que le comptage de références lui-même est atomique et partagé. Préfère des indices, des pools et des types triviaux à durée de vie explicite. Audite le hot path avec `perf` ou des wrappers d'allocation en debug.

### `mlock` et `mlockall`

Sans verrouillage, les pages anonymes peuvent partir au swap et les pages de fichier être évincées du page cache sous pression.

```c
mlockall(MCL_CURRENT | MCL_FUTURE);
/* ou, après pré-touch : mlock(ptr, len); */
```

- Vérifie `ulimit -l` (`RLIMIT_MEMLOCK`) et, avec systemd, `LimitMEMLOCK=infinity`.
- `mlockall(MCL_FUTURE)` peut faire **échouer les allocations futures** si la limite est dépassée : dimensionne et surveille.
- `mlock` empêche l'expulsion et le swap mais **ne choisit pas le nœud NUMA** : un buffer verrouillé peut rester distant.
- `mlock2` avec `MLOCK_ONFAULT` verrouille paresseusement : cela évite un blocage d'initialisation, mais laisse des **défauts de page** au premier accès, souvent inacceptables sur le hot path.

### Swap, overcommit et OOM

Pour un serveur HFT, on désactive le swap ou on le réduit au minimum, et on dimensionne la mémoire avec une marge. `vm.overcommit_memory=1` peut masquer une sursouscription ; `=2` (strict) peut faire échouer des allocations volumineuses. Le choix dépend de la plateforme : documente-le et surveille `CommitLimit`/`Committed_AS`.

> ⚠️ **Commande système sensible** : `swapoff -a` supprime le swap de la machine et peut faire échouer des allocations si la RAM est insuffisante. Sur un serveur de test seulement, après avoir vérifié `free -h` et `swapon --show`. Rollback : `sudo swapon -a` (ou `swapon /chemin/vers/swapfile`).

Si la mémoire est épuisée, l'**OOM killer** tue un processus (ou un cgroup avec `memory.oom.group`). Un processus HFT tué au pire moment est un risque majeur : pools dimensionnés, marges, limites cgroup, `oom_score_adj` avec prudence (`-1000` ne protège pas de l'OOM de cgroup), surveillance PSI, redémarrage contrôlé, tests de charge mémoire.

---

## 5.5 Fichiers, `mmap` et page cache

Deux façons de lire un fichier : `read()` (copie vers un buffer utilisateur) ou `mmap()` (projette le page cache dans l'espace virtuel).

| Approche | Avantages | Pièges en HFT |
|---|---|---|
| `read()` | simple ; le page cache est déjà là si le fichier est chaud | coût de la copie ; c'est le buffer utilisateur qu'il faut placer et verrouiller |
| `mmap()` | pas de copie ; accès direct aux pages | défauts de page mineurs au premier accès, TLB misses, pages **récupérables** sous pression (défaut majeur au rechargement) |

- `mmap` : `MAP_POPULATE` pré-charge les pages au mapping ; `madvise(MADV_WILLNEED)` donne un indice de prélecture ; `mlock` verrouille les pages utiles. Le page cache reste récupérable : sous pression, le noyau évince les pages propres et un accès ultérieur refait un défaut majeur.
- `read` : `posix_fadvise(POSIX_FADV_WILLNEED)` précharge, `POSIX_FADV_DONTNEED` libère.
- Un fichier de données de marché de plusieurs gigaoctets ne se mappe pas puis ne se lit pas au hasard sur le hot path sans préchargement ni contrôle du placement NUMA : en pratique, on mappe ou lit à l'initialisation, on touche les pages utiles, on les verrouille, puis on les indexe dans des structures compactes.
- Pour les **journaux**, préfère un buffer pré-alloué et un thread d'écriture dédié sur un cœur et un appareil dédiés, plutôt qu'un `mmap` partagé que le noyau peut salir ou récupérer.
- `O_DIRECT` contourne le page cache mais impose des I/O synchrones et des alignements : rarement utile pour la latence CPU.

> 💡 **Idée clé** : un mapping de fichier n'est pas une promesse de résidence. Précharge, touche, `mlock` pendant l'initialisation, puis vérifie le placement (`numa_maps`) et la résidence (`smaps_rollup`).

---

## 5.6 TP 4 — NUMA, first-touch et politiques mémoire

**Objectif** : reproduire un problème de first-touch, le corriger par une politique mémoire et mesurer l'effet des accès distants. **Prérequis** : machine à au moins deux nœuds NUMA (ou variante mono-nœud pour les politiques, sans accès distant). Les cinq étapes : **1)** relever la topologie et les distances ; **2)** forcer un first-touch distant (`--membind=1` depuis un CPU du nœud 0) et vérifier le placement ; **3)** corriger par un first-touch local (`--membind=0`) ; **4)** remplacer `numactl` par `mbind`/`MPOL_BIND` avant le toucher, y compris le cas volontairement distant, et observer les échecs ; **5)** combiner pages géantes et NUMA, puis tester `numa_balancing`.

### Étape 1 — Topologie

```bash
numactl -H
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
numastat -m          # état de la mémoire par nœud AVANT l'expérience
```

### Programme `numa_touch.c` : pré-toucher 256 Mio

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
    for (size_t i = 0; i < bytes; i += 4096) {   /* un octet par page de 4 Kio */
        p[i] = (char)(i >> 12);
        sum += (unsigned char)p[i];
    }
    double elapsed = now() - t0;
    printf("%zu MiB touchés en %.4f s (%.1f Mo/s) sum=%llu\n",
           mb, elapsed, mb / elapsed, (unsigned long long)sum);
    if (delay) sleep(delay);                     /* pour inspecter pendant la vie du processus */
    return 0;
}
```

```bash
gcc -O2 -Wall -Wextra -o /tmp/numa_touch /tmp/numa_touch.c
numactl -H
numastat -m
numactl --cpunodebind=0 --membind=0 /tmp/numa_touch 256
numactl --cpunodebind=0 --membind=1 /tmp/numa_touch 256
numactl --cpunodebind=0 --preferred=0 /tmp/numa_touch 256
perf stat -e cycles,instructions,page-faults,minor-faults \
  numactl --cpunodebind=0 --membind=0 /tmp/numa_touch 256
```

### Étape 2 — Observer le placement pendant l'exécution

```bash
numactl --cpunodebind=0 --membind=1 /tmp/numa_touch 256 30 &
PID=$!
numastat -p "$PID"
grep -H . /proc/"$PID"/numa_maps | head
wait "$PID"
```

- `--cpunodebind=0 --membind=1` : le thread tourne sur le nœud 0 mais toutes ses pages sont allouées sur le nœud 1. Chaque défaut de page passe par l'inter-socket : le débit de pré-touch baisse.
- L'argument `30` maintient le processus vivant pour lire `numastat -p` et `numa_maps` ; il ne fait pas partie de la mesure. Dans `numa_maps`, la ligne du mapping affiche la politique et le nombre de pages par nœud. Si tu lis `N0=0 N1=65536` alors que le thread est sur le nœud 0, la politique ou le thread d'allocation n'est pas celui attendu.

### Étape 3 — Correction par first-touch local

```bash
numactl --cpunodebind=0 --membind=0 /tmp/numa_touch 256 30 &
PID=$!
numastat -p "$PID"
wait "$PID"
```

Les pages sont allouées et touchées sur le nœud du CPU qui les utilise : tu dois lire `N0=65536 N1=0` pour 256 Mio sur le nœud 0.

### Étape 4 — Politique explicite `mbind`

Écris une variante qui appelle `mbind(ptr, len, MPOL_BIND, &mask_n0, ..., MPOL_MF_STRICT)` **avant** le pré-touch, puis une variante où le thread tourne sur le nœud 1 avec un buffer lié au nœud 0 (accès distant forcé). Compare les deux. Que se passe-t-il si `MPOL_BIND` pointe vers un nœud sans mémoire disponible, ou avec `MPOL_MF_STRICT` sur des pages déjà touchées ailleurs ? Attends-toi à `ENOMEM`/`EFAULT` ou à un refus : c'est **préférable** à une allocation silencieuse sur le mauvais nœud.

### Étape 5 — Huge pages et NUMA, `numa_balancing`

> ⚠️ **Commande système sensible** : répartir un pool de pages géantes par nœud retire de la RAM au reste du système. Sur machine de test uniquement ; libère le pool après l'expérience.
>
> ```bash
> echo 256 | sudo tee /sys/devices/system/node/node0/hugepages/hugepages-2048kB/nr_hugepages
> echo 256 | sudo tee /sys/devices/system/node/node1/hugepages/hugepages-2048kB/nr_hugepages
> grep -H hugepages /sys/devices/system/node/node*/meminfo
> # ... expérience avec MAP_HUGETLB sur le nœud local ...
> echo 0 | sudo tee /sys/devices/system/node/node0/hugepages/hugepages-2048kB/nr_hugepages
> echo 0 | sudo tee /sys/devices/system/node/node1/hugepages/hugepages-2048kB/nr_hugepages   # rollback
> ```

Vérifie `numastat -m` et `smaps_rollup` (`HugetlbPages`). Compare ensuite `numa_balancing` activé puis désactivé (sysctl ci-dessus, ou paramètre de boot), et observe `numa_pte_updates` et `numa_hint_faults` dans `/proc/vmstat`.

### Lecture pas à pas du programme et des commandes

- `size_t bytes = mb << 20;` : 256 Mio = 268 435 456 octets, soit **65 536 pages de 4 Kio**. Le paramètre est en Mio pour lire facilement la taille.
- `mmap(... MAP_PRIVATE | MAP_ANONYMOUS ...)` : réserve la plage virtuelle ; aucune page physique n'est choisie. Le nœud dépendra du thread qui touche chaque page et de sa politique au moment du défaut.
- `clock_gettime(CLOCK_MONOTONIC, ...)` : chronomètre monotone, insensible aux changements d'heure. Il mesure la durée du **premier toucher** (allocation + mapping), pas une lecture chaude.
- `for (i = 0; i < bytes; i += 4096) { p[i] = ...; sum += p[i]; }` : écrit puis relit un octet par page. Chaque itération provoque un **défaut de page mineur** puis matérialise la page sur le nœud courant. Le pas 4 096 correspond à la page de la plateforme ; avec des pages géantes, cette boucle ne créerait pas de THP à elle seule (il faut `madvise` ou le pool).
- `printf(... mb / elapsed ...)` : débit de pré-touch en Mio/s. Un débit plus faible en distant est le symptôme attendu, mais ce n'est **pas** une mesure de latence d'accès chaude : pour cela, utilise le parcours aléatoire du TP 3 ou une boucle de lecture après pré-touch.
- `numastat -m` agrège par nœud les statistiques mémoire (`MemTotal`, `MemFree`, `Active`, `Shmem`, etc.) ; pour les compteurs globaux `Numa_Hit`/`Numa_Miss`, utilise `numastat` **sans** `-m`. Attention : `numa_miss` **ne compte pas les lectures distantes** : il signale qu'une allocation contrainte vers un nœud n'a pas pu y être satisfaite. Pour quantifier les accès distants, compare les débits locaux et distants, ou utilise des événements `perf` mémoire/uncore selon le matériel.
- `perf stat -e page-faults,minor-faults` : attends-toi à environ **65 536 défauts mineurs** pour 256 Mio, un par page. Un écart important (beaucoup plus de fautes) signale des THP, des migrations ou de la fragmentation.
- Ne compare que des runs avec la même charge, le même nombre de pages et le même état de fragmentation : un premier run après démarrage peut être plus rapide qu'un run après plusieurs expériences.

### Dépannage du TP

| Symptôme | Cause probable | Correction |
|---|---|---|
| Mémoire toujours sur le nœud 0 | thread d'allocation sur le nœud 0, first-touch | allouer et toucher depuis le thread cible, `mbind` avant le toucher |
| `mbind` sans effet | pages déjà touchées, options absentes | appliquer avant le first-touch ou ajouter `MPOL_MF_MOVE` (coûteux) |
| `ENOMEM` ou `EFAULT` sur `mbind` | nœud hors cpuset, politique impossible, `MPOL_MF_STRICT` | vérifier `numactl -H` et `cpuset.mems`, assouplir ou changer de nœud |
| Latence instable malgré placement | `numa_balancing` actif, IRQ distantes, migrations | désactiver `numa_balancing`, vérifier affinité et IRQ, isoler les cœurs |

---

## 5.7 Les pièges du module 5

| Piège | Réalité |
|---|---|
| « `malloc` appartient au nœud de l'appelant » | seule la page physique compte, et elle est choisie au **premier toucher** par le thread qui touche |
| « `mlock` fixe le placement NUMA » | il empêche le swap et l'expulsion, pas le choix du nœud |
| « `MPOL_BIND` échoue toujours proprement » | sans vérifier le retour et `numa_maps`, on peut croire à une politique appliquée ; `MPOL_MF_STRICT` aide à détecter |
| « `mbind` après allocation suffit » | sans `MPOL_MF_MOVE`, les pages existantes ne bougent pas ; avec, c'est coûteux et source de shootdowns |
| « `numa_balancing` aide toujours » | il ajoute défauts de page, migrations et variabilité sur le hot path |
| « `MLOCK_ONFAULT` est un bon compromis HFT » | il laisse les défauts de page au premier accès critique |
| « `numa_miss` compte les accès distants » | non : il compte les allocations contraintes non satisfaites sur le nœud demandé |
| « `numactl --membind=0` mesure le NUMA » | le benchmark modifie lui-même le placement qu'il prétend mesurer |

---

## 🧠 Vérifie ta compréhension

**1.** Pourquoi une allocation `malloc` n'a-t-elle pas de nœud NUMA avant le premier accès ? Comment garantir le placement ?

<details><summary>Voir la réponse</summary>

Parce que Linux alloue les pages physiques au **premier toucher** : `malloc`/`mmap` ne réserve que l'espace virtuel. La page est placée sur le nœud du CPU qui déclenche le défaut, selon sa politique au moment du défaut. Pour garantir le placement : faire allouer **et** toucher le buffer par le thread qui l'utilisera (épinglé sur le bon nœud), ou appliquer `mbind`/`set_mempolicy` (ou `numactl --membind`) **avant** le first-touch, puis vérifier avec `numa_maps` et `numastat -p`.

</details>

**2.** Quelle est la différence entre `MPOL_BIND` et `MPOL_PREFERRED` quand la mémoire du nœud choisi est insuffisante ?

<details><summary>Voir la réponse</summary>

`MPOL_BIND` restreint l'allocation à la liste de nœuds fournie : si la mémoire y est insuffisante ou hors cpuset, l'allocation échoue (`ENOMEM`, ou `EFAULT` avec `MPOL_MF_STRICT` sur des pages déjà placées ailleurs). `MPOL_PREFERRED` essaie le nœud préféré puis se rabat sur un autre nœud : plus tolérant, mais la localité n'est plus garantie. En HFT, un échec explicite est souvent préférable à une allocation silencieuse sur le mauvais nœud.

</details>

**3.** Pourquoi `numa_balancing` peut-il dégrader un système HFT ?

<details><summary>Voir la réponse</summary>

Parce qu'AutoNUMA intercepte des accès en marquant des PTE non présentes, ce qui provoque des défauts de page et incrémente `numa_pte_updates` ; il migre ensuite des pages (copies, mises à jour de tables, TLB shootdowns) et peut déplacer des threads, dégradant l'affinité fixée. Toute cette activité introduit de la variabilité et des pics de latence au moment où l'on cherche le déterminisme. On le désactive généralement et on gère le placement explicitement.

</details>

**4.** Pourquoi `mlock` ne remplace-t-il pas une politique NUMA ?

<details><summary>Voir la réponse</summary>

Parce que `mlock`/`mlockall` empêchent seulement le swap et l'éviction des pages ; ils ne choisissent pas le nœud où elles sont allouées. Un buffer verrouillé peut donc rester sur un nœud distant et payer la pénalité inter-sockets à chaque accès. Il faut d'abord un first-touch local ou un `mbind`/`MPOL_BIND` correct, puis verrouiller.

</details>

**5.** Pourquoi `MLOCK_ONFAULT` est-il risqué pour un hot path ?

<details><summary>Voir la réponse</summary>

Parce que `mlock2(..., MLOCK_ONFAULT)` ne verrouille les pages qu'au premier accès : les pages restent non résidentes jusqu'à ce moment, ce qui provoque des défauts de page (et éventuellement allocation, compaction ou migration) sur le chemin critique. C'est acceptable pour réduire le temps d'initialisation, pas pour une latence déterministe : pré-touche puis `mlock` avant la phase critique.

</details>

**6.** Pourquoi les pages géantes doivent-elles être réservées et réparties par nœud NUMA ?

<details><summary>Voir la réponse</summary>

Parce que le pool HugeTLB est **global** par défaut : un `mmap` peut consommer des pages allouées sur un autre nœud que celui du thread, et une page géante distante reste un accès distant, avec une granularité grossière qui peut monopoliser de la mémoire distante. Il faut écrire les compteurs `nr_hugepages` sous `/sys/devices/system/node/nodeN/hugepages/`, mapper et toucher sur le nœud cible, puis vérifier avec `grep -H hugepages /sys/devices/system/node/node*/meminfo` et `numastat -m`.

</details>

---

## ✅ Synthèse

- Sur un serveur multi-sockets, chaque socket (ou groupe de cœurs selon NPS/SNC) est un **nœud NUMA** : accès local 80 à 120 ns, distant 130 à 220 ns (facteur 1,5 à 2), avec une **bande passante partagée** sur l'interconnexion.
- `numactl -H` donne la carte et les **distances relatives** (10 = local, 21 ≈ 2×) ; `lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE` associe CPU, cœur, socket et nœud. Ce ne sont pas des nanosecondes.
- Le **first-touch** décide du placement réel : la page physique est allouée sur le nœud du CPU qui la touche en premier, selon la politique du thread à ce moment. **Alloue et touche depuis le thread qui utilisera le buffer**, ou applique la politique avant.
- **`MPOL_BIND`** garantit la localité ou échoue ; **`MPOL_PREFERRED`** tolère le repli ; **`MPOL_INTERLEAVE`** privilégie la bande passante au détriment de la latence ; **`MPOL_LOCAL`** suit le CPU courant. `set_mempolicy` s'applique au **thread** et aux allocations futures ; `mbind` s'applique à une **plage**, et `MPOL_MF_MOVE` déplace les pages existantes au prix de copies et de shootdowns.
- **cpuset** (`cpuset.cpus`, `cpuset.mems`) est la manière propre d'isoler un service dans une partition NUMA ; **`numa_balancing`** doit être désactivé pour un placement stable.
- **Pré-alloue, pools par cœur, pré-touche, `mlock`** : aucune allocation dynamique sur le hot path ; `mlock` ne choisit pas le nœud et `MLOCK_ONFAULT` laisse des défauts de page. Surveille `RLIMIT_MEMLOCK` (`LimitMEMLOCK=infinity`) et ne confonds pas `numa_miss` avec des lectures distantes.
- Pour les **fichiers** : `mmap` évite la copie mais reste récupérable (défauts mineurs puis majeurs) ; précharge, touche et verrouille à l'initialisation, et place les journaux hors du hot path.
- **Réserve les pages géantes par nœud**, mappe et touche localement : une page géante ne corrige pas un mauvais placement NUMA.
- Le TP 4 se réussit quand tu as identifié le placement avant et après correction, mesuré le surcoût distant, et su choisir entre first-touch, `mbind`, `MPOL_BIND`, `MPOL_PREFERRED` et `cpuset`.
