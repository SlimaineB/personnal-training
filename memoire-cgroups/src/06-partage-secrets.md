# Module 6 : Mémoire partagée, tmpfs, shmem et secrets

> **Objectifs**
>
> - Comprendre la mémoire anonyme partagée : `MAP_SHARED|MAP_ANONYMOUS`, POSIX shm, `memfd`, tmpfs, et leur comptabilité (shmem).
> - Maîtriser le cycle de vie et la limitation des segments partagés, y compris swap et cgroups.
> - Comparer les mécanismes de secrets en mémoire (`mlock`, `memfd_secret`, chiffrement, core dumps, swap) et leurs limites.
> - Connaître KSM, les pages zéro, la déduplication et leurs risques (côté canal, empreinte, sécurité).
> - Diagnostiquer les fuites et les surprises inter-conteneurs (tmpfs partagé, shmem, `/dev/shm`).

**Durée** : 3 h · **Prérequis** : Modules 1-5.

## 6.0 Comprendre les concepts

La mémoire partagée permet à plusieurs processus de voir les mêmes pages : `mmap(MAP_SHARED)`, `shm_open`, `memfd_create`, tmpfs et `/dev/shm`. Le noyau stocke ces pages dans le **shmem** (une forme de page cache) : elles peuvent être évincées vers le swap, mais elles ne disparaissent pas quand un mappeur se termine tant qu'un autre les utilise. Le **copy-on-write** après `fork` est un partage temporaire : les pages restent communes en lecture et deviennent privées à la première écriture. Le **KSM** (*Kernel Samepage Merging*) peut dédupliquer des pages anonymes identiques, ce qui économise de la RAM mais crée aussi un canal latéral et un coût CPU.

Le partage a des conséquences de sécurité. Une page `shmem` est comptée dans le cgroup qui l'a allouée, même si un autre conteneur la mappe : un conteneur peut ainsi consommer la mémoire d'un autre ou observer indirectement son activité. Les secrets (clés, jetons, mots de passe) ne doivent pas être laissés dans des buffers partagés, des core dumps, du swap non chiffré ou des logs ; `mlock`/`mlockall` empêchent le swap mais pas les fuites applicatives, et `MADV_DONTDUMP` exclut une zone des core dumps. Les pages récupérées par le noyau sont normalement remises à zéro avant d'être réutilisées, mais une mauvaise gestion des tailles et des cycles de vie peut exposer des données résiduelles.

Le module relie ainsi **performance** (éviter les copies), **comptabilité** (savoir quel cgroup paie) et **confidentialité** (limiter la durée de vie et la visibilité des secrets). Il faut penser au propriétaire de chaque segment, à sa durée de vie, à son nettoyage et aux permissions avant de choisir un mécanisme de partage.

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

**Sous le capot de tmpfs et shmem.** Un tmpfs est un système de fichiers sans support de stockage : ses inodes et ses données vivent dans le page cache. Chaque fichier tmpfs a un `address_space` dont les pages sont marquées `PageSwapBacked` et comptées comme `shmem` (dans `memory.stat`, `shmem` est un sous-ensemble de `file` ; dans `/proc/meminfo`, `Shmem` est inclus dans `Cached`, mais participe à `MemAvailable` de façon moins favorable qu'un fichier disque car swapper du shmem coûte des I/O). Quand le noyau a besoin de mémoire, il peut écrire ces pages dans le swap : elles sortent de la RAM, mais restent accessibles via le fichier tant que le swap existe. Un `tmpfs` monté sans swap (ou dans un cgroup avec `memory.swap.max=0`) est donc un stockage éphémère dont la capacité réelle est le minimum de `size=` et de la mémoire disponible dans le cgroup.

Le montage tmpfs possède ses propres limites : `size=` (capacité totale, moitié de la RAM par défaut pour un tmpfs classique), `nr_inodes=`, `mode=`, `huge=`/`huge=never|always|within_size` pour les THP shmem. Ces limites sont **indépendantes** de `memory.max` du cgroup : un `/dev/shm` de 64 Mio dans un conteneur peut afficher de l'espace libre alors que le cgroup est à 99 % de sa limite, et inversement un tmpfs de 8 Gio peut être plafonné par un cgroup de 512 Mio. Le comptage des pages se fait au premier écrivain/allocateur (`shmem_add_to_page_cache` → charge memcg), donc si un processus A crée un fichier dans un tmpfs et que B le mappe ensuite, la page reste comptée dans le cgroup de A (selon les règles de charge à l'allocation) : un consommateur peut faire grossir le cgroup d'un producteur. C'est le mécanisme exact derrière les surprises inter-conteneurs décrites plus bas.

**Sous le capot de `memfd_create` et `memfd_secret`.** `memfd_create()` crée un fichier anonyme dans un tmpfs interne (non lié à un point de montage), identifié par un nom de debug seulement. Le fd se transmet par `SCM_RIGHTS` ou par héritage, et les données vivent dans le page cache shmem : comme tout shmem, elles peuvent être swappées et sont comptées dans le cgroup qui les a chargées. Les sceaux (`F_ADD_SEALS`) sont implémentés par des drapeaux sur l'inode : `F_SEAL_SHRINK`/`F_SEAL_GROW` empêchent les changements de taille, `F_SEAL_WRITE` empêche toute écriture future (après avoir retiré les mappings inscriptibles existants), `F_SEAL_FUTURE_WRITE` interdit les nouveaux mappings inscriptibles, `F_SEAL_SEAL` verrouille les sceaux eux-mêmes. Ils garantissent l'intégrité du contenu, pas sa confidentialité : un processus qui a le fd ou un mapping en lecture peut lire les données.

`memfd_secret()` va plus loin : il crée un fichier dont les pages sont allouées hors du **direct map** du noyau. Le noyau retire la plage de la traduction linéaire (`set_direct_map_invalid_noflush()`), si bien qu'une lecture arbitraire de la mémoire noyau à une adresse du direct map ne peut pas lire le secret ; seul le mapping utilisateur explicite (et le code noyau qui y accède via ce mapping) y parvient. Les pages sont non swappables, le mapping porte des attributs qui empêchent le dump et l'héritage par `fork()` selon la configuration, et l'usage passe par des limites dédiées (`RLIMIT_MEMLOCK` ou comptabilité secretmem selon version). Les contraintes pratiques sont réelles : support noyau/architecture (`CONFIG_SECRETMEM`), parfois activation par paramètre de boot ou restriction de privilèges selon la distribution, nombre de pages limité et absence de partage simple. Il faut donc le voir comme une couche de défense en profondeur pour les secrets très sensibles, pas comme un substitut à la limitation des privilèges, au chiffrement du swap et à une durée de vie courte.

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

**Un diagnostic de fuite shmem pas à pas.** Un pod en `CrashLoopBackOff` ou un nœud qui perd de la mémoire sans processus coupable : commencez par `ls -lah /dev/shm` et `df -h /dev/shm` **dans le namespace du conteneur concerné** (et non sur l'hôte, où `/dev/shm` est un autre tmpfs). Un fichier de 64 Mio resté là après la mort du processus peut être un segment POSIX shm jamais `shm_unlink`é, ou un fichier temporaire d'application. Sur l'hôte, `lsof +L1` révèle les fichiers supprimés encore ouverts ou mappés : un processus qui a appelé `unlink()` puis continue d'écrire dans le fd conserve les pages en mémoire et sur tmpfs, invisibles dans `ls`. `ipcs -m` couvre les segments SysV, qui survivent souvent aux processus et sont limités par `kernel.shmmni`, `kernel.shmmax`, `kernel.shmall`.

Ensuite, lisez `memory.stat` du cgroup : si `shmem` représente 90 % de `memory.current` et que `inactive_anon`/`active_anon` suivent, le budget est consommé par du tmpfs ; si `file` est élevé mais `shmem` faible et `file_dirty` nul, il s'agit plutôt de page cache de fichiers disque, récupérable. Comparez avec `/proc/<pid>/maps` : une ligne `/dev/shm/foo (deleted)` ou `memfd:nom (deleted)` indique un mapping vivant. Enfin, ne confondez pas `df /dev/shm` et la limite du cgroup : un tmpfs de 1 Gio dans un cgroup limité à 300 Mio affichera de l'espace libre jusqu'à ce que le cgroup déclenche reclaim/OOM ; à l'inverse, un tmpfs de 64 Mio peut être vide alors que le cgroup est plein à cause du page cache d'autres fichiers. La seule mesure qui compte pour la limite est `memory.stat`/`memory.current`, pas `df`.

**Partage et comptage du page cache entre cgroups.** Un fichier disque lu par plusieurs conteneurs n'est présent qu'une fois en RAM, dans le page cache. La page est facturée au premier cgroup qui l'a chargée ; quand un autre conteneur la lit, il touche la même page physique sans créer de nouvelle charge tant qu'elle reste résidente. Si le premier conteneur est arrêté, sa page peut rester en cache (ou être récupérée) ; un redémarrage peut alors facturer la page au nouveau lecteur. Il en résulte des `memory.current` qui ne suivent pas exactement la somme des RSS et des écarts d'un nœud à l'autre selon l'ordre des lectures. Pour diagnostiquer, comparez `file`, `file_mapped` et `file_dirty` avec la liste des fichiers accessibles via les volumes ; un volume réseau ou un fichier partagé sur l'hôte peut ainsi « prêter » de la mémoire à un pod sans qu'il l'ait demandée. Vérifiez aussi les montages `hostPath` de `/dev/shm`, de `/tmp` ou de tout tmpfs de l'hôte : ils exposent des pages comptées dans le cgroup de l'hôte ou d'un autre locataire et cassent l'isolation mémoire.

## 6.3 Secrets en mémoire : menaces et défenses

Un secret (clé, mot de passe, jeton, certificat privé) peut fuiter par :

- **swap** : pages anonymes ou shmem écrites sur disque ; `mlock`/`mlockall` empêchent le swap, mais nécessitent des limites/capabilities et augmentent l'usage mémoire non récupérable (risque d'OOM) ; un swap chiffré réduit la menace disque.
- **core dumps** : un crash peut écrire la mémoire du processus dans un fichier core lisible ; `prctl(PR_SET_DUMPABLE, 0)`, limites `RLIMIT_CORE=0`, `coredump_filter`, ou configuration systemd (`LimitCORE=0`, `CoredumpFilter=`) ; attention aux outils de crash reporting (sentry, etc.) et aux minidumps.
- **ptrace/proc mem** : un processus du même utilisateur (ou root) peut lire `/proc/<pid>/mem` si `ptrace` est autorisé ; `prctl(PR_SET_DUMPABLE, 0)`, `prctl(PR_SET_PTRACER, ...)`, Yama (`kernel.yama.ptrace_scope`), et séparation des utilisateurs/namespaces ; `memfd_secret` retire la mémoire du direct map mais n'empêche pas un processus compromis avec les mêmes privilèges de lire ses propres secrets.
- **mémoire non initialisée** : `malloc` renvoie de la mémoire potentiellement issue d'anciennes pages (ou zéro pour les nouvelles pages anonymes, mais pas garanti pour les réutilisations) ; utilisez `calloc`/`explicit_bzero`/`memset_s` pour les secrets, et attention aux copies temporaires (chaînes, logs, `std::string`, swap des bibliothèques). `mlock` + `madvise(MADV_DONTDUMP)` + `MADV_DONTNEED`/`MADV_FREE` à la fin (avec prudence), et effacement explicite).
- **fork/COW** : un secret dans une page partagée après `fork` peut être copié dans le processus enfant, ou rester dans une page COW ; un child qui dump ou fuit la mémoire expose le secret. `memfd_secret` n'est pas héritable/partageable de la même manière (selon spécifications), vérifiez.
- **KSM** : la déduplication peut créer des canaux auxiliaires (timing, *dedup* attacks) permettant de déduire le contenu de pages secrètes en observant la mémoire ou les temps d'accès ; pour des secrets, désactivez KSM sur les VMA concernées (`MADV_UNMERGEABLE`) ou pour le processus avec `prctl(PR_SET_MEMORY_MERGE, 0)` (noyau 6.2+), voire globalement. KSM est désactivé par défaut sur beaucoup de distributions ; s'il est activé, comprenez le risque.
- **logs et monitoring** : ne journalisez jamais un secret (même en debug) ; attention aux crash reports, aux traces, aux erreurs qui incluent des buffers, aux `env`/`/proc/<pid>/environ` (lisible par le même utilisateur, et parfois par root/agents de monitoring). Les variables d'environnement sont souvent exposées aux sidecars, aux dumps et aux logs ; préférez des fichiers/volumes ou des mécanismes dédiés (HSM, Vault, secrets injectés en mémoire avec fd, etc.).
- **cgroups/namespaces** : un conteneur compromise peut lire la mémoire de ses propres processus (normal) et, s'il est privilégié ou partage des IPC/mount namespaces, celle d'autres ; attention aux volumes `/dev/shm` partagés, aux `hostPID`/`hostIPC`, aux sockets et aux bibliothèques partagées.
- **hibernation/suspend** : l'image d'hibernation contient la RAM (chiffrée ou non) ; à considérer pour les postes/ordinateurs portables ; sur serveurs, rarement activée.

**Ce que contient réellement un core dump.** Un core n'est pas un dump exhaustif de tout l'espace virtuel par défaut : le noyau filtre les VMA selon `coredump_filter` (visible dans `/proc/<pid>/coredump_filter` ou via `prctl(PR_SET_DUMPABLE)`/`coredump_filter` dans `systemd`). Les bits classiques incluent l'anonyme privé (bit 0), l'anonyme partagé (bit 1), les mappings privés de fichiers (bit 2), les mappings partagés de fichiers (bit 3), l'ELF headers (bit 4), les pages hugetlb privées/partagées (bits 5/6), et les pages anonymes privées non dumpables (bit 7) ; `MADV_DONTDUMP` n'est pas un bit de `coredump_filter` : il positionne le drapeau `VM_DONTDUMP` sur la VMA et exclut celle-ci du core indépendamment du filtre. Un secret en mémoire anonyme privée peut donc se retrouver dans un core si `RLIMIT_CORE` est non nul et si le filtrage l'inclut ; un secret dans une VMA marquée `MADV_DONTDUMP` est exclu (mais peut être copié ailleurs par l'application). `RLIMIT_CORE=0`, `PR_SET_DUMPABLE=0`, la désactivation via `systemd-coredump`/`LimitCORE=0`, et `MADV_DONTDUMP` sur les zones sensibles réduisent le risque ; attention aux `core_pattern` qui envoient les cores vers un collecteur tiers (Sentry, Apport, coredumpctl) où ils sont conservés et accessibles par d'autres. Un core peut aussi contenir les variables d'environnement, les arguments de ligne de commande, les clés chargées en RAM, les buffers de bibliothèques et parfois des pages de fichiers mappés.

**Accès par `/proc` et `ptrace`.** Sur Linux, un processus du même UID peut souvent lire `/proc/<pid>/mem`, `/proc/<pid>/environ` (variables d'environnement, souvent sur la pile initiale) et utiliser `ptrace()` ou `process_vm_readv()` pour lire la mémoire d'un autre processus, selon les droits et `kernel.yama.ptrace_scope` (0 = classique, 1 = restriction aux descendants, 2 = admin seulement, 3 = aucun ptrace). Un conteneur partageant le PID namespace de l'hôte ou tournant avec des privilèges proches peut ainsi inspecter d'autres processus ; `hostPID`, `hostIPC`, `privileged` et les montages de `/proc` de l'hôte sont à proscrire. `PR_SET_DUMPABLE=0` empêche notamment `ptrace` non privilégié et la lecture de `/proc/<pid>/mem` par un autre UID, mais ne protège pas d'un processus root, d'un accès au direct map via une faille noyau, ni d'un dump effectué avant le durcissement.

**Secrets dans le page cache et tmpfs.** Un secret écrit dans un fichier ordinaire (même supprimé ensuite) ou dans `/dev/shm` survit dans le page cache ou les pages shmem jusqu'à leur éviction ; un autre processus avec accès au fichier ou au montage peut les relire, et un dump mémoire ou une hibernation peut les capturer. Pour un secret en tmpfs, `mlock` empêche le swap, `MADV_DONTDUMP` empêche le core, mais le contenu reste lisible par quiconque peut lire le fichier ou a les privilèges sur le cgroup/namespace. Pour les opérations cryptographiques, préférez des buffers verrouillés et effacés explicitement (`explicit_bzero`, `memset_s`, `OPENSSL_cleanse`) car le compilateur peut optimiser un `memset` sur une variable morte ; attention aux copies temporaires (`std::string`, logs, exceptions, messages d'erreur) qui recopient le secret hors du buffer protégé. `mlock` ne chiffre rien et ne protège pas contre un dump obtenu par root avant que la protection ne soit posée.

**Défenses pratiques** : minimiser la durée de vie des secrets en clair, les chiffrer au repos et en mémoire si l'application le permet, éviter les copies, `mlock` (avec des limites), `madvise(MADV_DONTDUMP)`, `RLIMIT_CORE=0`, `PR_SET_DUMPABLE=0`, swap chiffré ou désactivé, `memfd_secret` si disponible pour les secrets critiques, désactiver KSM sur les secrets, et limiter les accès (`ptrace_scope`, utilisateurs dédiés, namespaces). Aucune de ces mesures n'est parfaite : combinez-les et documentez le modèle de menace.

## 6.4 KSM, pages zéro et déduplication

**Page zéro** : les pages anonymes neuves sont initialisées à zéro par le noyau ; une lecture d'une page anonyme non touchée peut être servie par la page zéro partagée sans allouer de page physique. `perf`/`smaps` peuvent montrer des pages non résidentes ou partagées. Cela économise de la mémoire pour les grandes zones virtuelles peu utilisées, mais ne doit pas être confondu avec un manque d'engagement.

**KSM** (*Kernel Samepage Merging*) : un thread noyau (`ksmd`) scanne les pages anonymes marquées `MADV_MERGEABLE` (ou globalement selon configuration) et fusionne les pages identiques dans une seule page en lecture seule, économisant de la RAM (utile pour les VM, les conteneurs avec des pages identiques, certains workloads). Contreparties : CPU de scan, latence de déduplication, et **risques de sécurité** (canaux auxiliaires, *memory dedup attacks*), ainsi qu'une augmentation de la latence au premier accès après fusion. `/sys/kernel/mm/ksm/` expose `run`, `pages_shared`, `pages_sharing`, `pages_unshared`, `pages_volatile`, `sleep_millisecs`, etc. ; `MADV_UNMERGEABLE` ou `prctl(PR_SET_MEMORY_MERGE, 0)` (noyau 6.2+) limite la fusion pour les zones ou le processus. Pour des conteneurs multi-tenant non fiables, KSM est généralement déconseillé ; pour des VM de même modèle, il peut être utile mais doit être évalué.

**Zswap/zram** déduisent/compressent aussi, mais au niveau du swap ; voir Module 2.

## 6.5 Atelier pratique : segment partagé et inspection

Le programme suivant crée un segment POSIX de 1 MiB, l'écrit, le verrouille partiellement avec `mlock`, puis un processus fils relit et modifie la même zone. Les deux processus restent vivants 20 secondes pour permettre d'inspecter `/proc` et `/dev/shm`.

```c
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>

int main(void) {
    const size_t sz = 1UL << 20;
    int fd = shm_open("/demo_secret", O_CREAT | O_RDWR, 0600);
    if (fd < 0) { perror("shm_open"); return 1; }
    if (ftruncate(fd, sz) < 0) { perror("ftruncate"); return 1; }
    char *p = mmap(NULL, sz, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (p == MAP_FAILED) { perror("mmap"); return 1; }

    strcpy(p, "token=secret-demo");
    if (mlock(p, 4096) != 0) perror("mlock");

    pid_t pid = fork();
    if (pid < 0) { perror("fork"); return 1; }
    if (pid == 0) {
        printf("enfant %d lit : %s\n", getpid(), p);
        strcpy(p, "ack=ok");
        sleep(20);
        return 0;
    }
    int st;
    waitpid(pid, &st, 0);
    printf("parent %d lit : %s\n", getpid(), p);
    fflush(stdout);
    sleep(20);
    munmap(p, sz);
    close(fd);
    shm_unlink("/demo_secret");
    return 0;
}
```

Compilez, exécutez et inspectez les deux processus :

```bash
gcc -O2 -Wall -Wextra -o /tmp/shm_demo /tmp/shm_demo.c -lrt
/tmp/shm_demo &
PID=$!
ENFANT=$(pgrep -P $PID)
sleep 1
ls -l /dev/shm/demo_secret
grep -E 'VmRSS|RssShmem|VmLck' /proc/$PID/status
grep -E 'demo_secret|^Rss|^Pss|^Shared|^Private|^Shmem|^Locked' /proc/$PID/smaps
grep -E 'demo_secret|^Rss|^Pss|^Shared|^Private|^Shmem|^Locked' /proc/$ENFANT/smaps
kill $PID $ENFANT
rm -f /dev/shm/demo_secret
```

`mlock` apparaît dans `Locked`/`VmLck` et empêche la page d'être swappée, mais ne la rend pas secrète : tout processus avec les bons droits ou disposant de `CAP_SYS_PTRACE` peut lire le segment via `/proc/<pid>/mem` ou `process_vm_readv`. Pour des secrets en mémoire, combinez permissions `0600`, utilisateur non privilégié, suppression du nom (`shm_unlink` immédiatement après `shm_open`), `mlock`, `madvise(MADV_DONTDUMP)` pour exclure des core dumps, et si disponible `memfd_secret(2)` pour retirer les pages du mapping direct du noyau.

## 6.6 Vérifiez votre compréhension

1. Pourquoi un fichier `/dev/shm` peut-il être écrit sur disque, et quelles conséquences pour un secret ?
2. Dans quel cgroup est comptée une page shmem créée par un processus et mappée par dix autres ?
3. Pourquoi `df -h /dev/shm` peut-il afficher de l'espace alors qu'un conteneur est proche de l'OOM ?
4. Qu'apporte `memfd_secret` par rapport à `mlock`, et quelles sont ses limites ?
5. Pourquoi KSM peut-il être dangereux pour des secrets ou des locataires non fiables ?

**Éléments de réponse**

1. Parce que tmpfs/shmem est éligible au swap (comme l'anonyme) si le swap est actif et autorisé dans le cgroup :
    - Un secret peut alors être écrit sur le disque de swap, d'où le besoin de swap chiffré, `mlock`/`memfd_secret` ou désactivation du swap.

2. Dans le cgroup qui a alloué/créé la page (premier écrivain/allocateur), selon les règles de comptabilité shmem :
    - Elle apparaît aussi dans le RSS des mappeurs, mais n'est pas comptée dix fois dans les cgroups.

3. Parce que le tmpfs a sa propre limite (`size=`, ou valeur par défaut) et que l'espace affiché est celui du montage :
    - La limite du cgroup (`memory.max`) s'applique à la somme de la mémoire du conteneur, y compris les pages shmem déjà écrites, qui peuvent avoir été comptées et non encore récupérées.

4. `memfd_secret` retire la mémoire du direct map du noyau et la rend non swappable/non dumpable par défaut, ce qui limite les fuites par le noyau ou les dumps
    - Limites : support noyau/arch/config, privilèges/capabilities, pas de partage facile avec d'autres processus, taille limitée, ne protège pas contre un processus compromis ayant les mêmes droits que le propriétaire du secret.

5. Parce que KSM crée des pages partagées entre processus qui peuvent être contrôlés par des locataires différents :
    - Les canaux auxiliaires (timing, accès, écriture) peuvent permettre de déduire la présence ou le contenu de données, et le coût CPU/latence n'est pas nul.


> **À retenir**
> - **Shmem = RAM swappable, comptée dans le cgroup créateur** ; `/dev/shm` n'est pas épinglé.
> - **`memfd_create`/sceaux** pour l'intégrité et le partage de buffers ; **`memfd_secret`** pour retirer les secrets du direct map quand disponible.
> - **Secrets** : minimiser la durée de vie, `mlock`, pas de core dump, pas de logs, swap chiffré, KSM maîtrisé.
> - **Diagnostiquer avec `memory.stat`, `smaps`, `lsof`, `ipcs`, `/dev/shm`**, pas seulement avec `free`.
