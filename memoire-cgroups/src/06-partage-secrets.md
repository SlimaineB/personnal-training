# Module 6 — Mémoire partagée, tmpfs, shmem et secrets

> **Objectifs**
>
> - Comprendre la mémoire anonyme partagée : `MAP_SHARED|MAP_ANONYMOUS`, POSIX shm, `memfd`, tmpfs, et leur comptabilité (shmem).
> - Maîtriser le cycle de vie et la limitation des segments partagés, y compris swap et cgroups.
> - Comparer les mécanismes de secrets en mémoire (`mlock`, `memfd_secret`, chiffrement, core dumps, swap) et leurs limites.
> - Connaître KSM, les pages zéro, la déduplication et leurs risques (côté canal, empreinte, sécurité).
> - Diagnostiquer les fuites et les surprises inter-conteneurs (tmpfs partagé, shmem, `/dev/shm`).

**Durée** : 3 h · **Prérequis** : Modules 1-5.

## 6.1 Mémoire partagée : les mécanismes

Plusieurs mécanismes permettent à des processus de partager de la mémoire :

| Mécanisme | Allocation | Comptage | Persistance | Remarques |
|---|---|---|---|---|
| `mmap(MAP_SHARED|MAP_ANONYMOUS)` | Anonyme, non lié à un fichier | shmem, cgroup créateur | Fin au dernier `munmap`/mort | Hérité après `fork`, partagé entre processus via `fork` uniquement (ou `SCM_RIGHTS`/pidfd? pas de nom) |
| POSIX shm (`shm_open`) | Objet dans `/dev/shm` (tmpfs) | shmem | Persiste jusqu'à `shm_unlink` et dernière fermeture | Nom global dans le namespace IPC/mount ; fichiers visibles dans `/dev/shm` |
| `memfd_create` | Fichier anonyme en mémoire (tmpfs interne) | shmem | Tant qu'un fd/ mapping existe | Peut être scellé (`F_SEAL_*`), passé via `SCM_RIGHTS`, utilisé par `memfd_secret` (secret) |
| tmpfs monté | Fichier dans un tmpfs | shmem | Jusqu'à suppression/démontage | `size=`, `nr_inodes=` ; `/dev/shm` est un tmpfs |
| Fichier mappé `MAP_SHARED` | Page cache du fichier | Page cache (file), pas shmem | Sur disque | Peut être `mlock`é, `msync` pour la persistance |
| KSM | Déduplication de pages anonymes | Comptée selon les pages | - | Désactivé par défaut sur beaucoup de distributions ; voir 6.4 |

**Points clés** :

- Un **shmem** est un objet de page cache « sans fichier sur disque » : il vit en RAM et peut être **swappé** si le swap est actif et autorisé. Le nom « tmpfs » ne signifie pas « épinglé en RAM ». Un fichier de `/dev/shm` peut donc être écrit sur disque de swap, ce qui est un problème pour des secrets et une surprise pour le dimensionnement.
- **Comptabilité** : les pages shmem sont comptées dans le cgroup qui les alloue/crée (premier écrivain, allocation), pas dans celui qui les mappe simplement ; elles apparaissent aussi dans le RSS des mappeurs. Un segment créé par un processus « plateforme » et mappé par 10 conteneurs est compté chez le créateur ; si le conteneur crée lui-même son `/dev/shm`, il est compté chez lui.
- **`/dev/shm` en conteneur** : chaque conteneur a typiquement son propre montage `/dev/shm` (taille par défaut 64 Mo dans Docker, réglable via `--shm-size` ; Kubernetes `emptyDir` medium Memory, `shm` size dans les volumes). Un `/dev/shm` trop petit fait échouer les applications (bases de données, navigateurs, calcul distribué) avec `ENOSPC` ou `SIGBUS` ; un `/dev/shm` trop grand augmente la mémoire du cgroup (les pages écrites sont comptées) et peut déclencher l'OOM. Vérifiez `df -h /dev/shm` **et** la limite cgroup : le tmpfs peut afficher de l'espace libre alors que le cgroup est proche de `memory.max`.
- **Shm partagé entre conteneurs** : un volume `hostPath` pointant sur `/dev/shm` de l'hôte ou un montage tmpfs partagé expose la mémoire de l'hôte et casse l'isolation ; à éviter. `emptyDir{medium: Memory}` est par pod et limité par la limite mémoire du pod ; un volume `emptyDir` mémoire consomme de la mémoire du pod (shmem), pas du disque.
- **`shm_unlink`** : supprime le nom, pas les pages tant que des mappings/fds existent ; un processus peut donc garder des pages « supprimées » visibles via `lsof +L1`/`/proc/*/maps`.
- **`memfd_create`** : crée un fichier mémoire anonyme avec un fd, sans nom dans le système de fichiers (nom de debug seulement). Sceaux : `F_SEAL_SHRINK`, `F_SEAL_GROW`, `F_SEAL_WRITE`, `F_SEAL_SEAL` ; utiles pour passer un buffer immuable à un autre processus ou au noyau (par exemple pour `execve`/`fexecve` d'un exécutable mémoire, ou pour des bibliothèques). Un `memfd` scellé en écriture ne peut plus être modifié, ce qui protège l'intégrité du contenu, pas sa confidentialité.
- **`memfd_secret`** (noyau 5.14+, `CONFIG_SECRETMEM`, x86) : alloue de la mémoire **retirée du direct map du noyau** (« secret memory »), non accessible via les mappings linéaires, pour limiter les fuites par des failles ou des lectures noyau. Elle n'est pas swappable, pas dumpable par défaut (selon configuration) et destinée à des secrets cryptographiques à courte durée de vie. Vérifiez le support (`/proc/sys/kernel/io_uring_disabled` n'a rien à voir ; regardez `memfd_secret` dans la doc noyau et `grep -i secretmem /proc/kallsyms` ou testez l'appel), les restrictions (souvent root/capabilities, noyau configuré) et les limites de taille (`RLIMIT_MEMLOCK` ou `secretmem` comptabilité). Tous les processus n'en ont pas besoin ; pour la plupart des applications, `mlock` + pas de core dump + swap chiffré suffisent, mais `memfd_secret` apporte une défense en profondeur contre les lectures du direct map.

## 6.2 Fuites, doubles comptages et diagnostic

**Fuites de shmem** : un processus crée un segment, le mappe, puis meurt sans `shm_unlink` (pour POSIX shm) → l'objet reste dans `/dev/shm` et consomme de la mémoire jusqu'à suppression manuelle ou redémarrage. `df -h /dev/shm`, `ls -lh /dev/shm`, `lsof +L1` et `ipcs -m` (pour SysV) aident. Les segments SysV (`shmget`) ont des limites (`kernel.shmmni`, `shmmax`, `shmall`) et ne sont pas automatiquement nettoyés ; `ipcs -m`, `ipcrm` sont les outils. Un segment `MAP_SHARED|MAP_ANONYMOUS` disparaît quand tous les mappeurs le ferment, mais un enfant qui en hérite et reste vivant le maintient.

**Page cache partagé et cgroup** : un fichier lu par un conteneur est compté dans son cgroup ; s'il est partagé par plusieurs, le comptage peut être réattribué selon les lectures/évictions. Ne concluez pas qu'un conteneur « possède » le fichier simplement parce que `memory.current` a augmenté après une lecture ; regardez `memory.stat` (`file`, `file_mapped`, `file_dirty`) et le comportement du reclaim.

**`memory.stat` pour shmem** : `shmem` (pages shmem), `shmem_thp`, `shmem_pmdmapped`, `shmem_file` (selon version) ; `inactive_anon`/`active_anon` classent le shmem/anonyme. `unevictable` indique ce qui ne peut pas être récupéré (mlock, hugetlb, etc.).

**Outils** :

```bash
df -h /dev/shm; ls -lah /dev/shm; find /dev/shm -maxdepth 2 -ls
ipcs -m; ipcs -l
lsof +L1 | grep -E 'deleted|shm' | head
ls -l /proc/<pid>/fd | grep -E 'memfd|shm'
cat /proc/<pid>/maps | grep -E 'dev/shm|memfd|rw-s'
grep -E 'Shmem|ShmemHuge|ShmemPmd|AnonHuge' /proc/meminfo
grep -E 'shmem|unevictable|slab|file|anon' /sys/fs/cgroup/<path>/memory.stat
```

## 6.3 Secrets en mémoire : menaces et défenses

Un secret (clé, mot de passe, jeton, certificat privé) peut fuiter par :

- **swap** : pages anonymes ou shmem écrites sur disque ; `mlock`/`mlockall` empêchent le swap, mais nécessitent des limites/capabilities et augmentent l'usage mémoire non récupérable (risque d'OOM) ; un swap chiffré réduit la menace disque.
- **core dumps** : un crash peut écrire la mémoire du processus dans un fichier core lisible ; `prctl(PR_SET_DUMPABLE, 0)`, limites `RLIMIT_CORE=0`, `coredump_filter`, ou configuration systemd (`LimitCORE=0`, `CoredumpFilter=`) ; attention aux outils de crash reporting (sentry, etc.) et aux minidumps.
- **ptrace/proc mem** : un processus du même utilisateur (ou root) peut lire `/proc/<pid>/mem` si `ptrace` est autorisé ; `prctl(PR_SET_DUMPABLE, 0)`, `prctl(PR_SET_PTRACER, ...)`, Yama (`kernel.yama.ptrace_scope`), et séparation des utilisateurs/namespaces ; `memfd_secret` retire la mémoire du direct map mais n'empêche pas un processus compromis avec les mêmes privilèges de lire ses propres secrets.
- **mémoire non initialisée** : `malloc` renvoie de la mémoire potentiellement issue d'anciennes pages (ou zéro pour les nouvelles pages anonymes, mais pas garanti pour les réutilisations) ; utilisez `calloc`/`explicit_bzero`/`memset_s` pour les secrets, et attention aux copies temporaires (chaînes, logs, `std::string`, swap des bibliothèques). `mlock` + `madvise(MADV_DONTDUMP)` + `MADV_DONTNEED`/`MADV_FREE` à la fin (avec prudence), et effacement explicite).
- **fork/COW** : un secret dans une page partagée après `fork` peut être copié dans le processus enfant, ou rester dans une page COW ; un child qui dump ou fuit la mémoire expose le secret. `memfd_secret` n'est pas héritable/partageable de la même manière (selon spécifications), vérifiez.
- **KSM** : la déduplication peut créer des canaux auxiliaires (timing, *dedup* attacks) permettant de déduire le contenu de pages secrètes en observant la mémoire ou les temps d'accès ; pour des secrets, désactivez KSM sur les VMA concernées (`MADV_UNMERGEABLE`, `prctl(PR_SET_MDWE, ...)` selon version) ou globalement. KSM est désactivé par défaut sur beaucoup de distributions ; s'il est activé, comprenez le risque.
- **logs et monitoring** : ne journalisez jamais un secret (même en debug) ; attention aux crash reports, aux traces, aux erreurs qui incluent des buffers, aux `env`/`/proc/<pid>/environ` (lisible par le même utilisateur, et parfois par root/agents de monitoring). Les variables d'environnement sont souvent exposées aux sidecars, aux dumps et aux logs ; préférez des fichiers/volumes ou des mécanismes dédiés (HSM, Vault, secrets injectés en mémoire avec fd, etc.).
- **cgroups/namespaces** : un conteneur compromise peut lire la mémoire de ses propres processus (normal) et, s'il est privilégié ou partage des IPC/mount namespaces, celle d'autres ; attention aux volumes `/dev/shm` partagés, aux `hostPID`/`hostIPC`, aux sockets et aux bibliothèques partagées.
- **hibernation/suspend** : l'image d'hibernation contient la RAM (chiffrée ou non) ; à considérer pour les postes/ordinateurs portables ; sur serveurs, rarement activée.

**Défenses pratiques** : minimiser la durée de vie des secrets en clair, les chiffrer au repos et en mémoire si l'application le permet, éviter les copies, `mlock` (avec des limites), `madvise(MADV_DONTDUMP)`, `RLIMIT_CORE=0`, `PR_SET_DUMPABLE=0`, swap chiffré ou désactivé, `memfd_secret` si disponible pour les secrets critiques, désactiver KSM sur les secrets, et limiter les accès (`ptrace_scope`, utilisateurs dédiés, namespaces). Aucune de ces mesures n'est parfaite : combinez-les et documentez le modèle de menace.

## 6.4 KSM, pages zéro et déduplication

**Page zéro** : les pages anonymes neuves sont initialisées à zéro par le noyau ; une lecture d'une page anonyme non touchée peut être servie par la page zéro partagée sans allouer de page physique. `perf`/`smaps` peuvent montrer des pages non résidentes ou partagées. Cela économise de la mémoire pour les grandes zones virtuelles peu utilisées, mais ne doit pas être confondu avec un manque d'engagement.

**KSM** (*Kernel Samepage Merging*) : un thread noyau (`ksmd`) scanne les pages anonymes marquées `MADV_MERGEABLE` (ou globalement selon configuration) et fusionne les pages identiques dans une seule page en lecture seule, économisant de la RAM (utile pour les VM, les conteneurs avec des pages identiques, certains workloads). Contreparties : CPU de scan, latence de déduplication, et **risques de sécurité** (canaux auxiliaires, *memory dedup attacks*), ainsi qu'une augmentation de la latence au premier accès après fusion. `/sys/kernel/mm/ksm/` expose `run`, `pages_shared`, `pages_sharing`, `pages_unshared`, `pages_volatile`, `sleep_millisecs`, etc. ; `MADV_UNMERGEABLE` ou `PR_SET_MDWE` (noyau récent) limite la fusion sur certaines zones. Pour des conteneurs multi-tenant non fiables, KSM est généralement déconseillé ; pour des VM de même modèle, il peut être utile mais doit être évalué.

**Zswap/zram** déduisent/compressent aussi, mais au niveau du swap ; voir Module 2.

## 6.5 Vérifiez votre compréhension

1. Pourquoi un fichier `/dev/shm` peut-il être écrit sur disque, et quelles conséquences pour un secret ?
2. Dans quel cgroup est comptée une page shmem créée par un processus et mappée par dix autres ?
3. Pourquoi `df -h /dev/shm` peut-il afficher de l'espace alors qu'un conteneur est proche de l'OOM ?
4. Qu'apporte `memfd_secret` par rapport à `mlock`, et quelles sont ses limites ?
5. Pourquoi KSM peut-il être dangereux pour des secrets ou des locataires non fiables ?

**Éléments de réponse**

1. Parce que tmpfs/shmem est éligible au swap (comme l'anonyme) si le swap est actif et autorisé dans le cgroup ; un secret peut alors être écrit sur le disque de swap, d'où le besoin de swap chiffré, `mlock`/`memfd_secret` ou désactivation du swap.
2. Dans le cgroup qui a alloué/créé la page (premier écrivain/allocateur), selon les règles de comptabilité shmem ; elle apparaît aussi dans le RSS des mappeurs, mais n'est pas comptée dix fois dans les cgroups.
3. Parce que le tmpfs a sa propre limite (`size=`, ou valeur par défaut) et que l'espace affiché est celui du montage ; la limite du cgroup (`memory.max`) s'applique à la somme de la mémoire du conteneur, y compris les pages shmem déjà écrites, qui peuvent avoir été comptées et non encore récupérées.
4. `memfd_secret` retire la mémoire du direct map du noyau et la rend non swappable/non dumpable par défaut, ce qui limite les fuites par le noyau ou les dumps ; limites : support noyau/arch/config, privilèges/capabilities, pas de partage facile avec d'autres processus, taille limitée, ne protège pas contre un processus compromis ayant les mêmes droits que le propriétaire du secret.
5. Parce que KSM crée des pages partagées entre processus qui peuvent être contrôlés par des locataires différents ; les canaux auxiliaires (timing, accès, écriture) peuvent permettre de déduire la présence ou le contenu de données, et le coût CPU/latence n'est pas nul.

> **À retenir**
> - **Shmem = RAM swappable, comptée dans le cgroup créateur** ; `/dev/shm` n'est pas épinglé.
> - **`memfd_create`/sceaux** pour l'intégrité et le partage de buffers ; **`memfd_secret`** pour retirer les secrets du direct map quand disponible.
> - **Secrets** : minimiser la durée de vie, `mlock`, pas de core dump, pas de logs, swap chiffré, KSM maîtrisé.
> - **Diagnostiquer avec `memory.stat`, `smaps`, `lsof`, `ipcs`, `/dev/shm`**, pas seulement avec `free`.
