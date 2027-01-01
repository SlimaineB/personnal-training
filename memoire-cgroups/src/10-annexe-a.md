# Annexe A : Glossaire

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce chapitre (Annexe A : Glossaire) complète le cours : il précise le cadre, les règles ou les ressources utiles.

## Parcours du chapitre

- Lisez le détail ci-dessous pour les exemples, les tableaux et les références.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
| Terme | Définition |
|---|---|
| **Anon** | Mémoire anonyme (sans fichier de support) : tas, pile, BSS, `mmap` anonyme. Privée ou partagée. |
| **AnonHugePages** | Pages anonymes transparentes géantes (THP) résidentes. |
| **Buffers** | Cache de métadonnées de blocs (relativement faible sur les systèmes modernes). |
| **Cached / Page cache** | Pages de fichiers en mémoire, accélérant les lectures ; récupérables sous pression (sauf si sales ou verrouillées). |
| **cgroup v2** | Hiérarchie unique de contrôle des ressources (CPU, mémoire, I/O, PIDs, etc.) sur `/sys/fs/cgroup`. |
| **`cgroup.controllers`** | Contrôleurs disponibles pour un cgroup (hérités du parent). |
| **`cgroup.subtree_control`** | Contrôleurs que ce cgroup active pour ses enfants. |
| **`cgroup.kill`** | Écriture de `1` pour tuer tous les processus du cgroup et de ses descendants. |
| **Compaction** | Déplacement de pages pour obtenir des blocs physiquement contigus (huge pages) ; coûteux. |
| **Cow (copy-on-write)** | Partage d'une page après `fork` jusqu'à la première écriture, qui déclenche une copie. |
| **Dirty / Writeback** | Pages modifiées en attente d'écriture / en cours d'écriture vers le stockage. |
| **Dentry / inode cache** | Caches de métadonnées de fichiers (slab récupérable). |
| **`drop_caches`** | Interface de test pour libérer les caches ; à éviter en production. |
| **`emptyDir` (Memory)** | Volume Kubernetes `tmpfs` compté dans la mémoire du pod. |
| **Eviction (kubelet)** | Expulsion de pods par le kubelet quand le nœud manque de mémoire ou de stockage. |
| **first-touch** | Allocation physique d'une page au premier accès ; détermine le placement NUMA. |
| **Fragmentation externe/interne** | Blocs libres trop petits pour une demande / espace perdu dans un bloc alloué. |
| **Fragmentation physique** | Absence de plages physiques contiguës d'un ordre donné malgré de la mémoire libre. |
| **Huge page / THP / hugetlbfs** | Page de 2 Mo ou 1 Go ; THP est transparent, hugetlbfs utilise un pool réservé explicite. |
| **`khugepaged`** | Thread noyau qui replie des pages en huge pages THP. |
| **KSM** | Fusion de pages identiques (déduplication) ; risque de canaux auxiliaires. |
| **LRU (active/inactive)** | Listes de gestion du reclaim pour l'anonyme et le fichier. |
| **`memory.current`** | Consommation actuelle du cgroup (anon, file, shmem, slab/sockets comptabilisés, etc.). |
| **`memory.max`** | Limite dure : reclaim puis OOM du cgroup en cas de dépassement irrécupérable. |
| **`memory.high`** | Seuil de throttling/reclaim agressif ; pas d'OOM direct. |
| **`memory.low` / `min`** | Protections best-effort / dure contre le reclaim des ancêtres. |
| **`memory.events`** | Compteurs d'événements (`low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill`). |
| **`memory.stat`** | Détail de la composition mémoire du cgroup. |
| **`memory.peak`** | Pic de consommation depuis la création du cgroup. |
| **`memory.reclaim`** | Demande de reclaim proactif (noyau 6.1+). |
| **`memory.oom.group`** | Si `1`, tout le cgroup est tué lors d'un OOM cgroup. |
| **`memory.pressure`** | Pression PSI du cgroup. |
| **`memfd_create`** | Fichier anonyme en mémoire (shmem) avec fd, scellable (`F_SEAL_*`). |
| **`memfd_secret`** | Mémoire retirée du direct map du noyau, non swappable, pour secrets ; support/limites variables. |
| **`mlock`** | Verrouillage de pages en RAM (empêche swap/expulsion) ; ne protège pas de l'OOM. |
| **`mmap`** | Mappage d'un fichier ou d'une zone anonyme dans l'espace virtuel. |
| **`madvise`** | Conseils au noyau sur une plage (`DONTNEED`, `FREE`, `PAGEOUT`, `HUGEPAGE`, ...). |
| **No internal processes** | Un cgroup qui distribue des contrôleurs à ses enfants ne peut pas contenir de processus. |
| **OOM killer** | Mécanisme noyau qui tue un processus (ou un groupe) quand la mémoire ne peut être récupérée. |
| **OOMKilled** | Statut Kubernetes/Docker d'un conteneur tué par l'OOM killer (souvent code 137). |
| **Overcommit** | Politique d'acceptation des réservations virtuelles au-delà de la mémoire physique (`vm.overcommit_memory`). |
| **Page fault** | Exception lors d'un accès à une page non mappée/non résidente ; mineur ou majeur. |
| **PSS / USS / RSS** | Proportional Set Size / Unique Set Size / Resident Set Size ; mesures de mémoire d'un processus. |
| **PSI** | Pressure Stall Information : temps perdu à cause de la pression mémoire/CPU/I/O ; `some` et `full`. |
| **Reclaim** | Récupération de pages sous pression (page cache propre, anonyme via swap, etc.). |
| **`memory.reclaim`** | Reclaim proactif demandé par l'utilisateur. |
| **Requests / Limits (K8s)** | Mémoire demandée pour la planification/protection / plafond dur du conteneur. |
| **QoS (K8s)** | Guaranteed, Burstable, BestEffort ; influence la protection et l'éviction. |
| **Shmem / tmpfs** | Mémoire anonyme partagée sans fichier disque, éligible au swap, comptée dans le cgroup créateur. |
| **Slab** | Cache d'objets noyau ; `SReclaimable`/`SUnreclaim`. |
| **Swap / zswap / zram** | Espace d'échange disque / cache compressé en RAM devant le swap / bloc compressé en RAM. |
| **Swappiness** | Tendance relative du noyau à swapper l'anonyme plutôt qu'à évincer le page cache. |
| **Working set (K8s)** | Mémoire de travail estimée (usage moins page cache inactif), utilisée pour les métriques et l'éviction. |
<!-- DETAIL:FIN -->
