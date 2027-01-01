# Module 4 — TLB, pagination et huge pages

> [← Module 3](04-module-3-caches.md) · [Index](README.md) · [Module 5 →](06-module-5-numa.md)

## 📖 Leçon du jour

Tu vas apprendre ce qui se passe **avant** l'accès au cache : la traduction d'une adresse virtuelle en adresse physique. Sur x86-64, cette traduction traverse quatre niveaux de tables (cinq avec LA57), et le **TLB** en garde les résultats récents. Quand il manque, le **page walker** refait le chemin en série, puis il faut encore chercher la donnée. À la fin de cette leçon, tu sauras calculer la portée du TLB, expliquer un `TLB shootdown`, choisir entre pages de 4 Kio, 2 Mio (THP ou hugetlbfs) et 1 Go, et mesurer leur effet avec `perf` et `smaps_rollup`.

**Durée** : 4 h · **Prérequis** : modules 1 à 3 · **TP associé** : TP 3.

> ⚠️ **Avertissement** : les tailles de TLB, les portées et les latences sont des **ordres de grandeur** qui varient fortement selon Intel, AMD, la génération et le noyau. Toute commande qui modifie le pool de pages géantes ou les modes THP est à réserver à une **machine de test**, avec le rollback indiqué.

---

## 📇 L'analogie du prof : l'annuaire à quatre niveaux

Pour trouver le numéro d'un habitant, tu ne feuillettes pas l'annuaire entier. Tu descends quatre niveaux : **la ville** (PML4) → **la rue** (PUD) → **l'immeuble** (PMD) → **l'appartement** (PTE). Chaque niveau est une table de 512 entrées de 8 octets, qui tient pile dans une page de 4 Kio. Tu lis quatre entrées en série avant de connaître l'adresse exacte, puis tu décroches le téléphone.

Le **TLB** est le carnet de notes que tu gardes sur ton bureau : les derniers numéros appelés y sont inscrits. S'il y est, tu appelles en quelques cycles. Sinon, tu redescends les quatre niveaux : c'est le **page walk**.

Les **pages géantes** ? Au lieu de lister chaque appartement, l'annuaire liste **l'immeuble entier** (2 Mio) ou **le quartier entier** (1 Gio) sous un seul numéro. Une seule ligne de carnet couvre alors des milliers d'appartements. Mais un immeuble, ça se construit d'un bloc : il faut réserver le terrain à l'avance (le **pool HugeTLB**), et si l'annuaire liste le quartier dans la mauvaise ville (mauvais nœud NUMA), tu traverses toute la carte à chaque appel.

Enfin, quand la mairie modifie une rue (un `munmap`, un `mprotect`), elle doit prévenir **toutes les agences** qui ont encore l'ancien plan affiché : ce sont les **TLB shootdowns**, des interruptions envoyées aux autres cœurs.

---

## 4.1 Pourquoi la pagination coûte

Avant de lire un octet, le cœur doit obtenir son adresse physique. La traduction se fait grâce aux **tables de pages**, maintenues par le noyau, et accélérée par le **TLB** (*Translation Lookaside Buffer*).

### Mécanisme pas à pas : de l'adresse virtuelle à la donnée

Prenons `mov rax, [rbx]` avec `rbx = 0x00007f2a3c4d5e6f` :

1. **Calcul de l'adresse virtuelle** : l'unité d'adresse additionne base et déplacement.
2. **Consultation du TLB** : la MMU découpe l'adresse en indices (PML4, PUD, PMD, PTE, offset). Si une entrée valide correspond et que les droits autorisent l'accès, c'est un **TLB hit** : quelques cycles, souvent recouverts par la latence de l'accès L1.
3. **TLB miss et page walk** : le page walker part du registre `CR3` (adresse physique de la racine PML4 du processus), lit l'entrée PML4, en extrait l'adresse de la table PUD, puis le PMD, puis le PTE. Le matériel consulte d'abord les **paging-structure caches**, qui gardent les entrées intermédiaires récentes. Si un niveau n'est pas présent, le CPU lève un **page fault**.
4. **Résolution éventuelle du page fault** : le noyau examine la VMA et la cause (page anonyme jamais touchée, page de fichier absente, écriture COW), met à jour le PTE, puis l'instruction est rejouée.
5. **Remplissage du TLB** : la traduction est installée dans le L1 dTLB et/ou le STLB (avec le PCID courant).
6. **Accès à la donnée** : l'adresse physique interroge L1, L2, LLC, DRAM. **Un TLB miss et un cache miss s'additionnent en série** : d'abord connaître l'adresse, ensuite chercher la donnée.

**Exemple chiffré.** Un page walk à 4 niveaux dont les tables sont **toutes en DRAM** : chaque lecture est dépendante de la précédente. À 100 ns par lecture, `4 × 100 = 400 ns`, plus la lecture de la donnée elle-même, disons 100 ns : **500 ns au total**, soit ≈ **1 500 cycles à 3 GHz**, pour un seul accès. Si les tables sont chaudes dans les caches, le même walk tombe à **quelques dizaines de cycles**. En pratique le TLB et les paging-structure caches amortissent la majorité ; le coût réapparaît sur les **accès aléatoires** qui dépassent la portée du TLB.

**Combien de pages dans un buffer ?** Une page standard fait **4 Kio**, soit 64 lignes de cache de 64 octets. Un buffer de **1 Gio** contient `1 Gio / 4 Kio = 262 144` pages : aucun TLB ne peut le couvrir en pages de 4 Kio. Un buffer de 512 Mo en contient 131 072.

> 💡 **Idée clé** : le TLB n'est pas un détail de noyau, c'est un **étage de latence en plus** sur chaque accès mémoire. Sur le chemin critique, un TLB miss peut coûter plus cher qu'un cache miss.

---

## 4.2 Les niveaux des tables de pages

Sur x86-64 à **4 niveaux** (48 bits d'adresses virtuelles utiles), une adresse virtuelle se découpe ainsi :

```text
[ bits 47..39 | bits 38..30 | bits 29..21 | bits 20..12 | bits 11..0 ]
     PGD/PML4      PUD          PMD          PTE          offset
       9 bits       9 bits       9 bits       9 bits       12 bits
```

| Niveau | Rôle |
|---|---|
| **PGD / PML4** | racine des tables de pages, pointée par le registre `CR3` du processus |
| **PUD** | niveau intermédiaire supérieur ; une entrée PUD avec le bit `PS` décrit directement une page de **1 Go** |
| **PMD** | niveau intermédiaire moyen ; une entrée PMD avec le bit `PS` décrit directement une page de **2 Mo** |
| **PTE** | décrit une page de **4 Kio** avec ses droits et son adresse physique |
| **Offset** | 12 bits pour une page de 4 Kio (21 bits pour 2 Mo, 30 bits pour 1 Go) |

Chaque table contient **512 entrées de 8 octets = 4 Kio**, exactement une page. Conséquences à connaître :

- une entrée PML4 couvre `512 × 512 × 512 × 4 Kio = 512 Go` d'espace virtuel en pages de 4 Kio ;
- une table PML4 complète (512 entrées) couvre `512 × 512 Go = 256 To` ;
- si le bit `PS` est actif sur une entrée PMD, le PTE n'est **pas lu** : le walk s'arrête un niveau plus tôt et une entrée TLB couvre 2 Mo ;
- si le bit `PS` est actif sur une entrée PUD, le walk s'arrête au PUD et une entrée TLB couvre 1 Go.

### Décodage chiffré de `0x00007f2a3c4d5e6f`

| Champ | Extraction | Hex | Déc. | Rôle |
|---|---|---:|---:|---|
| PML4 | `(addr >> 39) & 0x1ff` | `0xfe` | 254 | entrée dans la table racine pointée par `CR3` |
| PUD | `(addr >> 30) & 0x1ff` | `0xa8` | 168 | entrée dans la table PUD désignée par le PML4 |
| PMD | `(addr >> 21) & 0x1ff` | `0x1e2` | 482 | entrée dans la table PMD (feuille si page de 2 Mo) |
| PTE | `(addr >> 12) & 0x1ff` | `0xd5` | 213 | entrée de la table PT qui porte la page de 4 Kio |
| Offset | `addr & 0xfff` | `0xe6f` | 3 695 | décalage dans la page de 4 096 octets |

Le parcours se lit : entrée 254 de PML4 → table contenant l'entrée 168 (PUD) → table dont l'entrée 482 est un PMD → table PT dont l'entrée 213 donne le cadre physique → ajout de l'offset `0xe6f`. Pour une page de 2 Mo, le PMD 482 porterait directement le bit `PS` et l'offset serait les 21 bits bas (`0x4d5e6f`) : le PTE ne serait pas lu.

### Le 5ᵉ niveau (LA57)

Avec **5 niveaux** (LA57, bits 56..0), un niveau **PML5** s'ajoute au-dessus de PML4 pour dépasser 128 To d'espace virtuel. Cela ajoute un niveau de parcours en cas de TLB miss. Vérifie le support avec `lscpu | grep la57` et `/proc/cpuinfo`. Pour le HFT, l'espace virtuel est rarement le facteur limitant, mais c'est un argument de plus pour **éviter les TLB misses**.

```mermaid
flowchart LR
    A["Adresse virtuelle<br/>0x00007f2a3c4d5e6f"] --> B{"TLB hit ?"}
    B -->|"oui, quelques cycles"| C["Adresse physique"]
    B -->|"non : page walk"| D["Page walker<br/>départ au registre CR3"]
    D --> E["PML4 : 9 bits<br/>entrée 254"]
    E --> F["PUD : 9 bits<br/>entrée 168"]
    F --> G["PMD : 9 bits<br/>entrée 482"]
    G --> H["PTE : 9 bits<br/>entrée 213"]
    H --> I["Adresse physique<br/>plus offset 0xe6f"]
    I --> C
    C --> J["Accès à la donnée<br/>L1, L2, LLC, DRAM"]
    style A fill:#e8f1fb,stroke:#1d4ed8
    style B fill:#fff7e8,stroke:#9a5b06
    style D fill:#fdecec,stroke:#b91c1c
    style I fill:#e8f7f1,stroke:#047857
    style J fill:#e8f7f1,stroke:#047857
```

📐 **[Schéma : TLB, page walk et pages géantes](diagrams/tlb-pagination.svg)**

**Une page de 1 Go exige 1 Go de mémoire physique contiguë**, difficile à obtenir après un démarrage prolongé sans réservation préalable. C'est tout le compromis des pages géantes : moins de traductions, mais une granularité grossière.

---

## 4.3 TLB, TLB miss et portée

Le TLB est lui aussi organisé en niveaux et en ensembles :

- un **L1 dTLB** de quelques dizaines d'entrées (souvent 64), très rapide ;
- un **STLB** (TLB de second niveau) de l'ordre de **1 500 à 2 000 entrées**, partagé entre chargements et stockages ;
- des **paging-structure caches** pour les tables intermédiaires (PML4, PDPTE, PDE).

La métrique qui explique tout est le **TLB reach** : `nombre d'entrées × taille de page`.

| Taille de page | Niveau de feuille | Portée par entrée | Portée du STLB (ordre de grandeur) |
|---|---|---|---|
| 4 Kio | PTE | 4 Kio | ≈ **8 Mo** avec ~2 000 entrées |
| 2 Mio | PMD | 2 Mio | ≈ **4 Go** avec ~2 000 entrées |
| 1 Go | PUD | 1 Go | plusieurs **To** (seulement ~16 à 64 entrées, mais chacune couvre 1 Go) |

Coût d'un **TLB miss** selon la localité des tables :

| Localité des tables de pages | Coût du page walk |
|---|---|
| Chaudes dans L1/L2 | quelques dizaines de cycles |
| En L3 | plusieurs dizaines à ~100 cycles |
| En DRAM | plusieurs centaines de cycles |

> ⚠️ **Piège** : un **accès séquentiel** bénéficie du préfetcheur de TLB qui détecte les pages adjacentes et les charge à l'avance : un benchmark linéaire peut sembler insensible au TLB. Un **accès aléatoire** sur le même volume souffre fortement. Mesure toujours avec un motif représentatif.

---

## 4.4 TLB shootdowns, PCID et changements de mapping

Modifier une table de pages utilisée par un autre cœur (`munmap`, `mprotect`, `mremap`, `madvise` qui change le placement, changement de protection) impose d'invalider les entrées TLB correspondantes **sur tous les cœurs qui partagent le `mm`**. Le noyau envoie des **IPI** (*Inter-Processor Interrupts*) : chaque cœur cible interrompt son flux, invalide, acquitte, puis reprend.

**Ce que cela coûte** : l'invalidation elle-même, mais surtout l'aller-retour. Le cœur cible voit sa latence augmenter de **quelques centaines de nanosecondes à quelques microsecondes** selon la plateforme et la charge. L'isolation des cœurs n'empêche pas les IPI de cohérence.

**Comment un HFT en provoque involontairement** :

- des `munmap`, `mprotect`, `mremap` sur des régions utilisées par des cœurs isolés en cours de fonctionnement ;
- des allocations de tas qui franchissent le seuil de `mmap`/`munmap` (grandes tailles, seuil dynamique) : un allocateur qui rend des pages au système déclenche des shootdowns ;
- `madvise(MADV_DONTNEED)` sur un buffer critique ;
- un `fork()` ou un composant qui modifie ses mappings en rafale.

**Les bons réflexes** :

- pré-mapper et pré-toucher les régions ; garder des **pools persistants** plutôt que d'allouer et libérer en continu ;
- séparer les processus si un composant doit modifier ses mappings souvent ;
- vérifier avec les tracepoints noyau (`tlb_flush`, `ipi_entry`, `ipi_exit` selon le noyau) et les compteurs `perf` : une hausse soudaine des IPI sur un cœur isolé trahit souvent une allocation ou un `fork` dans un autre thread du même processus.

**PCID et INVPCID** : le *Process-Context Identifier* permet de conserver les entrées TLB d'un processus lors d'un changement de contexte au lieu de tout vider ; `INVPCID` permet des invalidations ciblées. C'est une des raisons pour lesquelles KPTI coûte moins cher sur les CPU modernes. Vérifie avec `grep -o pcid /proc/cpuinfo | head` et l'état des mitigations.

> 💡 **Idée clé** : sur un serveur multi-thread, le hot path doit être **sans changement de mapping** : pas de `mmap`/`munmap`, pas de `mprotect`, pas de `madvise`, pas de `fork`. On prépare tout au démarrage, puis on se tait.

---

## 4.5 Pages géantes : THP, hugetlbfs et 1 Go

Linux propose deux familles, avec des philosophies opposées.

### Transparent Huge Pages (THP)

Le noyau tente **automatiquement** de regrouper des pages de 4 Kio en pages de **2 Mio**. Modes globaux dans `/sys/kernel/mm/transparent_hugepage/enabled` :

| Mode | Comportement |
|---|---|
| `always` | allocation transparente pour tout ; `khugepaged` replie les régions existantes ; compaction possible |
| `madvise` | seules les régions marquées `MADV_HUGEPAGE` sont éligibles |
| `never` | désactivé |

Le fichier `defrag` (`always`, `madvise`, `defer`, `defer+madvise`, `never`) décide quand le noyau tente une **compaction synchrone** pour fabriquer un bloc de 2 Mio contigu. `khugepaged` est un thread de fond qui scanne et replie les pages plus tard ; il peut créer des pauses et de la compaction mémoire.

**Pièges de latence THP** : un `MADV_HUGEPAGE` au démarrage ne garantit pas une page de 2 Mio si la mémoire est fragmentée ou sous pression ; le noyau peut compacter (coût, blocage), et `khugepaged` peut promouvoir des pages en arrière-plan pendant la charge. En HFT, on préfère souvent :

- démarrer avec une **faible fragmentation** et dimensionner les pools ;
- réserver les pages géantes **au boot** (`nr_hugepages`), les pré-toucher et les `mlock`er ;
- éviter les cycles d'allocation/libération dans le hot path ;
- mesurer `compact_stall`, `thp_fault_alloc`, `thp_collapse_alloc` dans `/proc/vmstat`.

### HugeTLB / hugetlbfs

Les pages géantes sont **réservées explicitement** dans un pool noyau : `vm.nr_hugepages`, `vm.nr_overcommit_hugepages`, visibles dans `HugePages_Total` / `HugePages_Free`. On les mappe avec `mmap(..., MAP_HUGETLB | MAP_HUGE_2MB, ...)` ou via hugetlbfs.

- **Avantages** : pas de compaction à la demande, pages préexistantes, placement NUMA contrôlable, échec immédiat si le pool est vide.
- **Inconvénients** : dimensionnement statique, épuisement du pool, fragmentation, gestion plus manuelle.

### Pages de 1 Go

`MAP_HUGE_1GB` exige le support CPU (`pdpe1gb` dans `/proc/cpuinfo`), un noyau configuré (`CONFIG_HUGETLB_PAGE`) et **1 Go de mémoire physique contiguë**. Elles éliminent quasi entièrement les TLB misses pour un très gros buffer, au prix d'une allocation grossière (1 Go minimum) et d'un pool à dimensionner. Utiles pour des buffers de market data mis en cache, pas pour de petits objets.

```mermaid
flowchart TD
    subgraph GTHP["THP : transparent mais variable"]
        T1["Défaut de page sur région MADV_HUGEPAGE"] --> T2{"Bloc contigu de 2 Mo libre ?"}
        T2 -->|"oui"| T3["Page de 2 Mo allouée"]
        T2 -->|"non"| T4["Compaction synchrone<br/>pause possible"]
        T4 --> T3
        T5["khugepaged replie plus tard"] --> T3
    end
    subgraph GHUG["HugeTLB : pool réservé mais statique"]
        H1["Écrire N dans nr_hugepages"] --> H2["Pool de pages de 2 Mo<br/>ou 1 Go selon le répertoire"]
        H2 --> H3{"mmap MAP_HUGETLB"}
        H3 -->|"pool suffisant"| H4["Adresse immédiate<br/>aucune compaction"]
        H3 -->|"pool vide"| H5["Échec ENOMEM"]
    end
    style T3 fill:#e8f7f1,stroke:#047857
    style T4 fill:#fdecec,stroke:#b91c1c
    style H4 fill:#e8f7f1,stroke:#047857
    style H5 fill:#fdecec,stroke:#b91c1c
    style GTHP fill:#fff7e8,stroke:#9a5b06
    style GHUG fill:#e8f1fb,stroke:#1d4ed8
```

**Encore trois pièges à connaître** :

- **NUMA** : le pool global peut être réparti par nœud (`/sys/devices/system/node/node*/hugepages/`). Une page géante sur le **mauvais nœud** coûte plus cher qu'une petite page locale. Vérifie avec `numastat -m`.
- **Fork, COW, mlock** : un `fork` après démarrage transforme des pages en copies COW, crée des défauts de page et duplique les mappings ; on l'évite en HFT. `mlock`/`mlockall` empêchent swap et reclaim mais doivent être dimensionnés (`RLIMIT_MEMLOCK`, systemd `LimitMEMLOCK=infinity`). Des pages THP peuvent se **scinder** en 4 Kio lors d'un `mprotect` ou d'un `munmap` partiel, avec shootdowns à la clé.
- **`MADV_COLLAPSE`** (Linux 6.1+) : demande le repliement explicite d'une région en huge page, de façon **synchrone**, au lieu d'attendre `khugepaged`. Utile pour chauffer les pages au démarrage, jamais sur le hot path.

> ⚠️ **Piège** : « je mets `MADV_HUGEPAGE` donc j'ai des pages de 2 Mio » est faux. L'appel peut réussir sans qu'aucune page ne soit promue. La preuve est dans `smaps_rollup` (`AnonHugePages`, `HugetlbPages`), pas dans le code de retour.

---

## 4.6 Diagnostic et mesure

> 🛠️ **Commande** : état global, pool, THP, activité de repli et compteurs noyau.
>
> ```bash
> grep -E 'Huge|AnonHuge' /proc/meminfo
> cat /sys/kernel/mm/transparent_hugepage/enabled
> cat /sys/kernel/mm/transparent_hugepage/defrag
> cat /proc/sys/vm/nr_hugepages
> ls /sys/kernel/mm/hugepages/
> grep -i huge /sys/devices/system/node/node*/meminfo
> cat /proc/vmstat | grep -E 'thp_|compact|pgfault|pgmajfault'
> cat /sys/kernel/mm/transparent_hugepage/khugepaged/pages_collapsed 2>/dev/null
> cat /sys/kernel/debug/khugepaged/stats 2>/dev/null
> ```

### Lecture pas à pas des fichiers

- `HugePages_Total` / `HugePages_Free` décrivent le **pool HugeTLB** (pas le THP). Si `HugePages_Free` reste presque égal à `Total` pendant que ton application tourne, elle n'utilise pas le pool. `AnonHugePages` compte les pages anonymes actuelles repliées en THP. `Hugepagesize` donne la taille du pool par défaut (souvent 2 048 Ko) ; les pages de 1 Go ont leur propre répertoire.
- `enabled` : la valeur active est entre crochets, par exemple `always [madvise] never`. En mode `madvise`, une région `mmap` sans `MADV_HUGEPAGE` ne recevra pas de THP.
- `nr_hugepages` et `ls /sys/kernel/mm/hugepages/` : taille du pool et tailles supportées (`hugepages-2048kB`, éventuellement `hugepages-1048576kB`). Pour répartir par nœud, écris sous `/sys/devices/system/node/nodeN/hugepages/`.
- `grep -i huge /sys/devices/system/node/node*/meminfo` : pages du pool et pages libres **par nœud**. À vérifier en priorité quand un `mmap` HugeTLB échoue alors que `HugePages_Free` global est non nul : le nœud cible peut être vide.
- `/proc/vmstat` : `thp_fault_alloc` (THP créées sur défaut), `thp_collapse_alloc` (repliées par `khugepaged`), `compact_stall` (blocages de compaction), `pgfault` et `pgmajfault` (tous les défauts). Un `compact_stall` qui grimpe pendant la charge est le signal d'une latence de compaction à investiguer.

### Lire la pagination d'un processus

```bash
grep -E 'Vm|Hugetlb|Rss|AnonHuge' /proc/<pid>/smaps_rollup
grep -i -A2 'AnonHugePages' /proc/<pid>/smaps_rollup
```

`VmRSS` est la mémoire résidente, `HugetlbPages` la part mappée dans le pool HugeTLB, `AnonHugePages` la part THP. Compare **en Kio** : 512 Mo de THP représentent environ **524 288 Ko** d'`AnonHugePages`, pas 512. Lis `smaps_rollup` **pendant** que le processus tient le mapping (ajoute un `sleep` dans une copie de test) : après le `munmap`, il n'y a plus rien à voir.

### Compteurs `perf` de TLB

```bash
perf stat -e dTLB-loads,dTLB-load-misses,DTLB_LOAD_MISSES.WALK_PENDING,\
dtlb_load_misses.walk_completed,dtlb_load_misses.miss_causes_a_walk \
taskset -c 4 ./bench
perf list | grep -i -E 'tlb|walk|page' | head -40
```

- `dTLB-loads` / `dTLB-load-misses` : chargements ayant interrogé le TLB / manqué le TLB. Selon le CPU, le compteur couvre le L1 dTLB ou tout le chemin : vérifie `perf list`.
- `DTLB_LOAD_MISSES.WALK_PENDING` : cycles passés en page walk ; `dtlb_load_misses.walk_completed` : nombre de walks terminés. Ce sont les compteurs qui relient directement le miss au **coût en cycles**. Les noms et la casse varient selon Intel, AMD et la génération ; certains renvoient `<not supported>` en VM.
- `dtlb_load_misses.miss_causes_a_walk` : misses ayant déclenché un vrai walk, par opposition à un hit dans un paging-structure cache.

> ⚠️ **Pièges de mesure** : un `perf stat` avec trop d'événements **multiplexe** les compteurs (colonne `%` dans la sortie) : seuls les compteurs actifs pendant tout le run sont exacts. Fais tourner le programme assez longtemps, fixe le buffer et le motif, épingle le thread, alterne les runs. Et surtout : mesure **le même parcours aléatoire** avec et sans `MADV_HUGEPAGE` ou HugeTLB, jamais un balayage séquentiel.

---

## 4.7 TP 3 — TLB : 4 Kio, 2 Mio et 1 Go

**Objectif** : mesurer l'effet des pages géantes sur un parcours aléatoire, puis vérifier la répartition NUMA. Étape 1 : ligne de base en 4 Kio. Étape 2 : THP, même binaire, même parcours, en vérifiant la promotion dans `smaps_rollup`. Étape 3 : pool HugeTLB explicite pour séparer le gain de traduction du coût de gestion. Étape 4 : localité NUMA — une grande page distante reste distante.

Vérifie d'abord le support matériel et logiciel :

```bash
lscpu | grep -i -E 'la57|pdpe1gb'
grep -o -E 'pdpe1gb|pse|pcid' /proc/cpuinfo | sort -u
cat /proc/meminfo | grep -i huge
```

### Programme complet : cycle de permutation sur 64 Mo à 512 Mo

```c
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <x86intrin.h>
typedef struct { size_t next; uint64_t pad[7]; } Entry;   /* 8 + 7*8 = 64 octets */
static uint64_t next_rand(uint64_t *s) {
    *s = *s * 6364136223846793005ULL + 1;   /* générateur congruentiel */
    return *s >> 33;
}
int main(int argc, char **argv) {
    size_t mb = argc > 1 ? strtoul(argv[1], NULL, 10) : 64;
    int thp = argc > 2 && argv[2][0] == 't';
    size_t bytes = mb << 20, n = bytes / sizeof(Entry);
    Entry *mem = mmap(NULL, n * sizeof(Entry), PROT_READ | PROT_WRITE,
                      MAP_PRIVATE | MAP_ANONYMOUS, -1, 0);
    if (mem == MAP_FAILED) { perror("mmap"); return 1; }
    if (thp && madvise(mem, n * sizeof(Entry), MADV_HUGEPAGE) != 0)
        perror("madvise");
    size_t *order = malloc(n * sizeof(*order));
    for (size_t i = 0; i < n; i++) order[i] = i;
    uint64_t seed = 42;
    for (size_t i = n - 1; i > 0; i--) {                 /* Fisher-Yates reproductible */
        size_t j = next_rand(&seed) % (i + 1);
        size_t tmp = order[i]; order[i] = order[j]; order[j] = tmp;
    }
    for (size_t i = 0; i < n; i++)                        /* un seul cycle, accès dépendants */
        mem[order[i]].next = order[(i + 1) % n];
    for (size_t i = 0; i < n; i += 64) (void)mem[order[i]].next;  /* pré-touch : 1 entrée par page */
    size_t idx = order[0];
    uint64_t acc = 0;
    const uint64_t steps = 20000000ULL;
    unsigned aux;
    uint64_t t0 = __rdtscp(&aux);
    for (uint64_t i = 0; i < steps; i++) { idx = mem[idx].next; acc += idx; }
    uint64_t t1 = __rdtscp(&aux);
    printf("taille=%zu Mo mode=%s cycles/acces=%.2f checksum=%llu\n",
           mb, thp ? "thp" : "4k", (double)(t1 - t0) / (double)steps,
           (unsigned long long)acc);
    munmap(mem, n * sizeof(Entry));
    free(order);
    return 0;
}
```

```bash
gcc -O2 -Wall -Wextra -o /tmp/tlb_bench /tmp/tlb_bench.c
for mb in 8 64 512; do
  /tmp/tlb_bench "$mb"
  /tmp/tlb_bench "$mb" thp
done
perf stat -e cycles,instructions,dTLB-loads,dTLB-load-misses,LLC-load-misses \
  taskset -c 2 /tmp/tlb_bench 512
```

### Lecture pas à pas du programme

- `struct Entry { size_t next; uint64_t pad[7]; }` : chaque entrée fait **64 octets**, soit exactement une ligne de cache. Chaque saut du cycle touche donc une ligne et potentiellement une page distincte. Sans ce padding, plusieurs `next` tiendraient dans la même ligne et on mesurerait surtout le cache, pas la pagination.
- `n = bytes / sizeof(Entry)` : pour 512 Mo, `n ≈ 8,4 millions` d'entrées, soit **131 072 pages** de 4 Kio.
- `mmap(... MAP_PRIVATE | MAP_ANONYMOUS ...)` : réserve l'espace virtuel sans choisir les pages physiques ; elles seront matérialisées au premier toucher.
- `madvise(mem, ..., MADV_HUGEPAGE)` : demande THP pour cette région si le mode global le permet. L'appel peut réussir **sans** qu'aucune page de 2 Mio ne soit allouée : la vérification se fait dans `smaps_rollup`, pas via le code de retour.
- `order` et la boucle de Fisher-Yates (graine fixe `42`) : construisent une permutation reproductible, indispensable pour comparer `4k` et `thp` sur **le même parcours**.
- `mem[order[i]].next = order[(i + 1) % n]` : transforme la permutation en un **cycle unique** ; chaque entrée est visitée une fois par tour, sans pointeur nul.
- `for (i = 0; i < n; i += 64) ...` : pré-touche une entrée tous les 64 éléments, soit une par page de 4 Kio. Les pages deviennent résidentes ; sans cela, la boucle chronométrée mesurerait des défauts de page.
- `idx = mem[idx].next; acc += idx;` : **dépendance de chargement**. Le CPU ne peut pas demander le saut suivant avant d'avoir reçu `idx`, donc les latences s'additionnent au lieu d'être recouvertes. `acc` empêche le compilateur de supprimer la chaîne.
- `__rdtscp(&aux)` : lit le compteur de cycles et sérialise les accès. Si la fréquence varie, convertis avec la fréquence réelle (module 7) ou compare des **rapports de cycles** entre modes.
- `printf(... cycles/acces=%.2f ...)` : le chiffre utile est `(t1 - t0) / steps`. Un écart de **2 à 3× sur 512 Mo** est typique entre 4 Kio et THP, selon CPU, TLB et mode THP. Si le résultat est identique à 8 et 512 Mo, suspecte un buffer qui tient en cache, un THP non appliqué ou une boucle optimisée.

### Lecture pas à pas des commandes et des étapes

- La boucle `for mb in 8 64 512` exécute le même binaire en `4k` puis `thp` pour chaque taille : 8 Mo tient en partie dans les caches et le TLB, 64 Mo dépasse la LLC et le TLB, 512 Mo est franchement en DRAM. Ces trois points montrent la **transition de régime**.
- `perf stat ... taskset -c 2` épingle le programme pour éviter les migrations. `dTLB-load-misses` doit **baisser** en mode THP sur un grand buffer ; `LLC-load-misses` dépend surtout du motif et de la taille, pas de la taille de page : c'est ce qui permet de séparer l'effet TLB de l'effet cache. Si `perf` affiche `<not supported>`, change d'événement ou utilise un compteur de repli.

**Étape 3 — Pool HugeTLB explicite (machine de test uniquement)** :

> ⚠️ **Commande système sensible** : réserver un pool retire de la RAM au reste du système. Vérifie `MemAvailable` avant, ne dépasse pas ce que tu peux perdre, et libère le pool après l'expérience.
>
> ```bash
> echo 512 | sudo tee /sys/kernel/mm/hugepages/hugepages-2048kB/nr_hugepages
> grep -i huge /proc/meminfo
> # ... expérience avec mmap(..., MAP_HUGETLB | MAP_HUGE_2MB, -1, 0) ...
> echo 0 | sudo tee /sys/kernel/mm/hugepages/hugepages-2048kB/nr_hugepages   # rollback
> ```

- `echo 512` demande **512 pages de 2 Mio, soit 1 Gio de RAM** en blocs physiques contigus. Le pool peut être **partiellement satisfait** si la mémoire est fragmentée : relis `HugePages_Total`, il peut être inférieur à 512. `HugePages_Free` indique ce qui reste pour tes `mmap`.
- Avec plusieurs nœuds, écris plutôt dans `/sys/devices/system/node/nodeN/hugepages/hugepages-2048kB/nr_hugepages` pour cibler un nœud, puis vérifie avec `grep -i huge /sys/devices/system/node/node*/meminfo`.
- Un pool plein peut faire échouer les allocations ordinaires du reste du système : garde-le dimensionné et **remets-le à 0** après le TP (rollback). Vérifie ensuite `HugePages_Total` dans `/proc/meminfo`.
- Adapte le programme avec `MAP_HUGETLB | MAP_HUGE_2MB`, puis `MAP_POPULATE` ou un toucher explicite avant la mesure. Contrôle `HugetlbPages` dans `smaps_rollup`.

**Étape 4 — NUMA** : lance le programme avec `numactl --membind=0 --cpunodebind=0`, puis `--membind=1 --cpunodebind=0` (accès distant), et compare latence, `numastat -m` et `grep -H hugepages /sys/devices/system/node/node*/meminfo`. Pour des pages de 1 Go, vérifie `pdpe1gb` et le répertoire `hugepages-1048576kB`.

> ✅ **À retenir** : en 4 Kio, la latence par accès augmente fortement avec la taille (TLB et cache) et les `dTLB-load-misses` explosent ; en 2 Mio, la latence est plus basse et plus stable sur les grandes régions ; en 1 Go, pour de très gros buffers, la pagination disparaît pratiquement. En accès distant, ajoute la pénalité inter-socket.

### Dépannage du TP

| Symptôme | Cause probable | Correction |
|---|---|---|
| Aucune huge page allouée | `nr_hugepages` à 0, fragmentation, pool épuisé | réserver au boot, augmenter le pool, vérifier `HugePages_Free` et `nr_overcommit_hugepages` |
| THP non utilisé | mode `never`, région non alignée, `MADV_HUGEPAGE` absent | vérifier `enabled`, aligner, `madvise`, ou passer à HugeTLB |
| `mmap` hugetlb échoue (`ENOMEM`) | pool vide, taille non multiple de 2 Mio, nœud sans pages | vérifier le pool/overcommit, la taille, les pages par nœud |
| Pics de latence pendant la mesure | compaction, `khugepaged`, IRQ, migration | pré-toucher, `MADV_COLLAPSE` ou pool explicite, isoler (module 6) |
| TLB non concluant | buffer trop petit ou trop grand, accès séquentiel | utiliser un parcours aléatoire couvrant beaucoup plus de pages que le TLB |

---

## 4.8 Les pièges du module 4

| Piège | Réalité |
|---|---|
| « Une page géante accélère tout » | elle réduit surtout les TLB misses et les page walks ; elle ne remplace ni pré-touch, ni `mlock`, ni placement NUMA |
| « `MADV_HUGEPAGE` = pages de 2 Mio garanties » | la promotion peut échouer ou être différée ; la preuve est dans `smaps_rollup` |
| « THP et HugeTLB, c'est pareil » | THP est automatique mais variable (compaction, `khugepaged`) ; HugeTLB est prévisible mais statique et à dimensionner |
| « Une page de 1 Go se demande à la légère » | il faut `pdpe1gb`, `CONFIG_HUGETLB_PAGE`, 1 Go contigu et un pool dédié |
| « Un benchmark séquentiel valide le TLB » | le préfetcheur de TLB flatte le séquentiel ; il faut un parcours aléatoire |

---

## 🧠 Vérifie ta compréhension

**1.** Pourquoi un TLB miss sur un gros parcours aléatoire coûte-t-il plus qu'un simple accès cache manqué ?

<details><summary>Voir la réponse</summary>

Parce qu'avant de charger la donnée, le CPU doit d'abord obtenir sa traduction en parcourant les niveaux de tables de pages. Si ces tables ne sont pas en cache, chaque niveau est une lecture mémoire **dépendante** de la précédente (400 ns pour 4 niveaux à 100 ns), et cette série s'ajoute **en série** à la lecture de la donnée elle-même (500 ns, ≈ 1 500 cycles à 3 GHz). S'ajoute aussi le fait qu'un accès aléatoire ne bénéficie ni du préfetcheur de TLB ni du préfetcheur de cache.

</details>

**2.** Qu'est-ce qu'un TLB shootdown, et comment un système HFT peut-il en provoquer involontairement ?

<details><summary>Voir la réponse</summary>

C'est l'invalidation d'une traduction sur **tous les cœurs** qui partagent le même espace mémoire, via des IPI, lorsqu'une table de pages est modifiée. Un HFT en provoque sans le vouloir par des `munmap`, `mprotect`, `mremap`, `madvise(MADV_DONTNEED)`, un `fork`, ou des cycles d'allocation/libération qui franchissent le seuil `mmap`/`munmap` de l'allocateur. Remède : pré-mapper, pools persistants, aucun changement de mapping sur le hot path.

</details>

**3.** Quelle est la différence pratique entre THP et HugeTLB en termes de latence et de prévisibilité ?

<details><summary>Voir la réponse</summary>

THP est automatique et transparent, mais dépend de la fragmentation, de la compaction synchrone et de `khugepaged` : il peut créer des pauses et de la variabilité. HugeTLB utilise un pool pré-réservé : un `mmap` réussit ou échoue immédiatement, sans compaction, et le placement NUMA est contrôlable ; en revanche, le pool est statique, à dimensionner et à surveiller (épuisement, pages par nœud, overcommit).

</details>

**4.** Pourquoi une page géante allouée sur le mauvais nœud NUMA peut-elle être contre-productive ?

<details><summary>Voir la réponse</summary>

Parce que la taille de page ne change pas la distance NUMA : un accès distant sur une page de 2 Mio reste distant (et coûte plus cher qu'une petite page locale). En plus, la page géante est une granularité grossière : on risque de monopoliser de la mémoire distante et de payer la pénalité sur un volume encore plus grand. Il faut répartir le pool par nœud et allouer/toucher localement.

</details>

**5.** Que fait `MADV_COLLAPSE`, et pourquoi ne faut-il pas l'appeler sur le chemin critique ?

<details><summary>Voir la réponse</summary>

Il demande au noyau de replier **immédiatement** une région en huge page, de façon synchrone, au lieu d'attendre `khugepaged`. Cela peut coûter cher (copie des pages, compaction) et bloquer l'appelant : à réserver au démarrage ou à une phase de maintenance, pour « chauffer » les pages géantes avant la charge.

</details>

**6.** Comment vérifier qu'une région utilise réellement des pages géantes, et quel piège de lecture faut-il éviter ?

<details><summary>Voir la réponse</summary>

On lit `smaps_rollup` du processus **pendant** que le mapping existe : `AnonHugePages` pour les THP, `HugetlbPages` pour le pool HugeTLB ; on recoupe avec `/proc/meminfo`, `/proc/vmstat` (`thp_fault_alloc`, `thp_collapse_alloc`) et les compteurs `perf` de TLB. Piège : les valeurs sont en **Kio** (512 Mo de THP ≈ 524 288 Ko, pas 512), et `smaps_rollup` après `munmap` ne montre plus rien ; le code de retour de `madvise` ne prouve pas non plus la promotion.

</details>

---

## ✅ Synthèse

- La traduction virtuel → physique traverse **4 niveaux** sur x86-64 (PML4, PUD, PMD, PTE), **5** avec LA57 ; chaque niveau est une table de 512 entrées de 8 octets = 4 Kio, et un walk coûte 4 lectures **dépendantes**.
- Le **TLB** est le cache des traductions : L1 dTLB (quelques dizaines d'entrées) et STLB (~1 500 à 2 000 entrées). Sa **portée** vaut `entrées × taille de page` : ≈ 8 Mo en 4 Kio, ≈ 4 Go en 2 Mio, plusieurs To en 1 Go.
- Un **TLB miss** ajoute un page walk en série (quelques dizaines de cycles si les tables sont chaudes, plusieurs centaines en DRAM) : c'est un étage de latence qui se cumule avec le cache miss.
- Un **TLB shootdown** envoie des IPI aux cœurs qui partagent le `mm` (`munmap`, `mprotect`, `mremap`, `madvise`, `fork`) : quelques centaines de ns à quelques µs de latence. **PCID/INVPCID** limitent les vidages lors des changements de contexte.
- **THP** (2 Mio, modes `always`/`madvise`/`never`) est automatique mais variable (compaction, `khugepaged`) ; **HugeTLB** (2 Mio ou 1 Go, pool `nr_hugepages`, `MAP_HUGETLB`) est prévisible mais statique, à répartir **par nœud NUMA**.
- **`MADV_COLLAPSE`** replie immédiatement mais de façon synchrone : au démarrage, pas sur le hot path. Les pages de **1 Go** exigent `pdpe1gb` et 1 Go contigu.
- **Pré-réserve, pré-touche, `mlock`e**, évite les changements de mapping et les cycles allocation/libération sur le hot path ; un `fork` après démarrage est un piège.
- **Mesure** avec `perf` (`dTLB-loads`, `dTLB-load-misses`, `DTLB_LOAD_MISSES.WALK_PENDING`, `walk_completed`), `smaps_rollup` (`AnonHugePages`, `HugetlbPages`), `/proc/meminfo`, `/proc/vmstat` et un **parcours aléatoire** de 8, 64 et 512 Mo. Les noms de compteurs et les tailles de TLB varient selon le CPU : vérifie sur ta machine.
