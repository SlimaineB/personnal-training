# Module 2 — Page cache, mmap, writeback et swap

> **Objectifs**
>
> - Comprendre le cycle de vie d'une page dans le page cache : lecture, readahead, dirty, writeback, reclaim, éviction.
> - Choisir entre `read`/`write`, `mmap`, `O_DIRECT`, `io_uring` et leurs implications mémoire.
> - Utiliser `madvise`, `posix_fadvise`, `MADV_PAGEOUT`, `MADV_FREE`, `MAP_POPULATE`, `mlock` à bon escient.
> - Comprendre swap, zswap/zram, `swappiness`, la pression (PSI) et les pièges de `/proc/sys/vm/drop_caches`.
> - Réaliser le TP 2 : comparer `mmap` et `read`, observer le page cache et le reclaim sous pression.

**Durée** : 4 h · **Prérequis** : Module 1 · **TP associé** : TP 2.

## 2.1 Le cycle de vie d'une page de fichier

Quand un processus lit un fichier, le noyau tente de servir la demande depuis le **page cache**. S'il manque des pages, il déclenche des lectures (et souvent un **readahead** prédictif). Les pages lues deviennent propres (*clean*) ; une écriture via `write` ou `mmap` les marque *dirty*. Le noyau les écrit sur le stockage selon des seuils (`dirty_background_ratio`, `dirty_ratio`, `dirty_bytes`, `dirty_background_bytes`, `dirty_expire_centisecs`, `dirty_writeback_centisecs`) par les threads de writeback (flusher) et les filesystems. Une fois écrites, les pages restent dans le cache jusqu'à ce qu'elles soient évincées (**reclaim**) ou que le fichier soit tronqué.

**Reclaim** : sous pression mémoire, le noyau récupère d'abord les pages propres (cache fichier) sans I/O ; les pages anonymes nécessitent du swap (ou de la compression zswap/zram) ; les pages shmem suivent le même chemin que l'anonyme (swap) ; les pages sales doivent être écrites avant d'être libérées. Si aucune page récupérable ne suffit, le noyau peut déclencher compaction, reclaim direct, puis OOM.

Le paramètre `vm.vfs_cache_pressure` influence la tendance à récupérer les caches de métadonnées (dentry/inode) ; `vm.swappiness` (0-200, défaut souvent 60) module la propension à swapper l'anonyme par rapport au cache fichier. Un `swappiness` à 0 ne interdit pas totalement le swap (reclaim d'urgence), et un `swappiness` élevé ne force pas le swap s'il n'y a pas de pression.

**Outils de lecture** :

```bash
free -h
grep -E 'Buffers|Cached|SwapCached|Dirty|Writeback|Shmem|MemAvailable' /proc/meminfo
cat /proc/sys/vm/dirty_ratio /proc/sys/vm/dirty_background_ratio
cat /proc/vmstat | grep -E 'pgpgin|pgpgout|nr_dirty|nr_writeback|nr_file_pages|pgscan|pgsteal|pgmajfault'
vmtouch /some/dir 2>/dev/null || true
```

`Buffers` correspond aux métadonnées de blocs (relativement faible aujourd'hui), `Cached` au page cache (incluant parfois shmem) ; `Dirty` et `Writeback` doivent rester bornés : des pages sales trop nombreuses augmentent la latence des écritures et le risque de blocage au writeback. En réseau et bases de données, des écritures synchrones (`fsync`, `O_SYNC`) sont coûteuses ; il faut les regrouper et les sortir du hot path quand c'est possible.

**Pages sales et pic de latence** : une écriture `mmap` ou `write` n'est pas immédiatement sur disque ; un `fsync` attend l'écriture. Un gros travail d'écriture peut saturer le stockage et créer des `allocstall` ou des `D`-states. Pour un service sensible, limitez le débit d'écriture, dimensionnez les dirty ratios, surveillez `Dirty`, `Writeback`, PSI I/O et la latence disque.

**Fichiers supprimés mais ouverts** : un `unlink` ne libère pas les pages/blocs tant qu'un descripteur est ouvert ; `lsof +L1` révèle ces fichiers, cause classique de saturation disque ou de mémoire (tmpfs). Un processus qui écrit dans un fichier supprimé peut aussi maintenir des pages sales.

## 2.2 `read`/`write`, `mmap`, `O_DIRECT`, `io_uring`

| Approche | Coût | Avantages | Inconvénients |
|---|---|---|---|
| `read`/`write` | Copie noyau ↔ utilisateur, appels système | Simple, sûr, compatible | Copies, syscalls, pas de mappage direct |
| `mmap` fichier | Défauts de page, TLB, pas de copie | Accès direct, partage entre processus, code plus simple pour grands fichiers | Gestion des défauts, pas de contrôle explicite de l'I/O, page cache récupérable, `msync` pour la persistance, pièges de SIGBUS si le fichier est tronqué |
| `O_DIRECT` | I/O directe, alignements stricts (512/4K) | Évite le page cache, contrôle de la persistance | Pas de cache, complexité, performances variables selon FS/disque |
| `io_uring` | Soumission/complétion asynchrones | Nombreuses I/O sans threads, polling possible | Complexité, version noyau, sécurité (`io_uring_disabled`), débogage |
| `splice`/`sendfile` | Zéro copie entre fichiers/sockets | Efficace pour proxy/fichiers | Cas d'usage spécifiques |

`mmap` n'est pas « plus rapide » par principe : il déplace le coût vers les défauts de page et la gestion du cache. Pour une lecture séquentielle unique d'un gros fichier, `read` avec un buffer réutilisé peut être plus simple et aussi rapide. Pour un accès aléatoire répété à des pages chaudes, `mmap` évite les copies. Pour un service qui doit lire des fichiers de configuration au démarrage, préchargez et verrouillez (`MAP_POPULATE`, `mlock`).

**`msync`** : pour un mapping `MAP_SHARED`, `msync(MS_SYNC)` force l'écriture ; sans lui, la persistance n'est pas garantie (le noyau écrira plus tard). `MAP_PRIVATE` ne propage pas les écritures au fichier. `mmap` peut recevoir `SIGBUS` si le fichier est tronqué ou si l'I/O échoue ; gérez ce cas.

**`madvise`** (principaux modes) :

- `MADV_SEQUENTIAL`, `MADV_RANDOM` : indice sur le motif d'accès (readahead).
- `MADV_WILLNEED` : déclencher la lecture anticipée.
- `MADV_DONTNEED` : pour un mapping privé anonyme, libérer les pages (retour à zéro au prochain accès) ; pour un fichier, réduire la résidence (les pages restent en cache) ; coûteux s'il est utilisé en boucle sur du chaud.
- `MADV_FREE` : marquer les pages anonymes comme libérables paresseusement sous pression (sans garantie immédiate) ; utile pour des caches applicatifs, mais le contenu peut disparaître.
- `MADV_PAGEOUT` : demander le reclaim (swap) de pages anonymes/fichier ; à utiliser avec prudence (coûteux, peut réveiller de la latence).
- `MADV_HUGEPAGE`/`MADV_NOHUGEPAGE` : voir Module 3.
- `MADV_DONTFORK`/`MADV_DOFORK`, `MADV_UNMERGEABLE` : contrôle du fork/KSM.

**`posix_fadvise`** : `POSIX_FADV_WILLNEED` (prélecture), `POSIX_FADV_DONTNEED` (libérer le cache d'un fichier après usage), `POSIX_FADV_SEQUENTIAL`, `POSIX_FADV_RANDOM`. Pour les sauvegardes/lectures massives qui ne seront pas relues, `DONTNEED` évite de polluer le cache et d'évincer les données chaudes des autres services ; c'est souvent plus utile que `drop_caches`.

**`io_uring` et mémoire** : les buffers et anneaux SQ/CQ sont en mémoire partagée avec le noyau ; pour les opérations I/O, le noyau peut épingler les pages des buffers (`io_uring` registered buffers) et les compter. Un usage massif de buffers enregistrés ou de files profondes consomme de la mémoire non anon et peut être limité par `RLIMIT_MEMLOCK` ou les paramètres du noyau. Vérifiez la configuration et les compteurs de votre pile.

## 2.3 Swap, zswap, zram et pression

**Swap** : espace d'échange sur disque ou fichier. Il permet de récupérer des pages anonymes sous pression, au prix d'I/O et de latence. Les pages shmem (tmpfs) peuvent aussi être swappées, ce qui surprend parfois : un `/dev/shm` « en RAM » peut être écrit sur swap en cas de pression, et son contenu reste accessible. Le swap n'est pas toujours un ennemi : dans un système avec beaucoup de mémoire froide, il évite l'OOM ; pour une base de données ou un système à faible latence, il est généralement indésirable ou strictement dimensionné.

**zswap** : cache comprimé en RAM devant le swap ; les pages évincées sont compressées et stockées en mémoire, puis écrites sur disque si nécessaire. Coût CPU, mais réduit les I/O. **zram** : bloc RAM compressé utilisé comme swap (ou autre) ; utile sur petits appareils, parfois sur serveurs. Ces mécanismes changent les compteurs : de la mémoire réellement utilisée par zswap/zram peut apparaître hors des processus et des cgroups (selon configuration).

**Swappiness et OOM** : avec ou sans swap, une allocation qui ne peut être satisfaite déclenche du reclaim direct puis, en dernier recours, l'OOM. En cgroup, `memory.max` et `memory.swap.max` déterminent le budget total ; si swap.max=0, le reclaim anonyme ne peut pas dépasser la limite et l'OOM cgroup survient plus tôt.

**PSI** (*Pressure Stall Information*, `/proc/pressure/memory`) : mesure le temps où les tâches sont retardées par un manque de mémoire (`some` : au moins une tâche ; `full` : toutes les tâches non inactives). C'est un indicateur clé de pression, complémentaire de l'occupation mémoire : un système avec 90 % de RAM occupée mais sans `full` élevé peut très bien fonctionner ; l'inverse (peu de RAM affichée mais `full` élevé) signale un vrai problème. Les cgroups exposent aussi `memory.pressure`.

```bash
cat /proc/pressure/memory
cat /sys/fs/cgroup/<path>/memory.pressure
cat /proc/pressure/io /proc/pressure/cpu
```

**`drop_caches`** : écrire dans `/proc/sys/vm/drop_caches` (1 = page cache propre, 2 = slab récupérable, 3 = les deux) libère des caches pour un test ou une mesure. **À ne pas utiliser en production** : cela dégrade les performances, ne libère pas les pages sales, ne règle pas une pression réelle, et rend les mesures non représentatives. Pour évaluer un service avec un cache froid, préférez un test dédié ou `posix_fadvise(DONTNEED)` ciblé.

## 2.4 TP 2 — `mmap`, page cache, `madvise` et pression

**Objectif** : comparer les comportements mémoire de `read` et `mmap`, observer le page cache, et voir l'effet du reclaim sous pression.

**Étape 1**. Créez un fichier de 1 Go sur un système de test (stockage assez rapide). Mesurez avec `/usr/bin/time -v` ou des compteurs de temps/faults :

- une lecture séquentielle par `read()` avec un buffer de 1 Mo réutilisé ;
- une lecture séquentielle par `mmap` + parcours, avec et sans `MAP_POPULATE` ;
- une lecture aléatoire de 100 000 pages par `pread()` puis par `mmap` (avec `madvise(MADV_RANDOM)`).

Notez `ru_minflt`, `ru_majflt`, temps et débit. Expliquez les différences.

**Étape 2**. Observez le page cache : `grep -E 'Cached|Dirty|Writeback' /proc/meminfo`, `/proc/<pid>/smaps_rollup` pour les mappings, `mincore()` pour la résidence. Écrivez 256 Mo via `write` puis via `mmap` : quelles pages sont sales, quand sont-elles écrites ? Utilisez `sync`/`fsync` et observez `Dirty`.

**Étape 3**. Sous pression mémoire (par exemple un cgroup de 512 Mo avec `memory.max`), lisez un fichier de 1 Go en boucle et observez `memory.current`, `memory.stat` (`file`, `anon`, `shmem`, `inactive_file`, `active_file`), `memory.events` et `memory.pressure`. Ajoutez `posix_fadvise(DONTNEED)` ou `madvise(MADV_DONTNEED)` et comparez le comportement.

**Étape 4**. Testez `MADV_FREE` sur un tableau anonyme : vérifiez que les pages peuvent disparaître sous pression (le contenu n'est plus garanti) et que l'effet n'est pas immédiat. Testez `MADV_PAGEOUT` sur un tableau anonyme avec swap activé (machine de test) : observez `VmSwap`, `SwapCached` et le coût.

**Critères de réussite** : vous savez expliquer les défauts de page, le rôle du page cache et du writeback, et pourquoi `madvise`/`fadvise` sont des indices et non des ordres absolus.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `mmap` plus lent que `read` | Défauts de page, accès aléatoire non préchargé | `MAP_POPULATE`, `madvise(WILLNEED/RANDOM/SEQUENTIAL)`, comparer sur données chaudes |
| `SIGBUS` sur `mmap` | Fichier tronqué ou I/O échouée | Ne pas tronquer un fichier mappé, gérer `SIGBUS`, utiliser `read` |
| `Dirty` élevé en continu | Débit d'écriture > capacité de writeback | Réduire le débit, ajuster dirty ratios, surveiller le stockage |
| `madvise(DONTNEED)` sans effet visible | Pages encore mappées/référencées, mauvaise granularité | Vérifier l'alignement/plage, `mincore`, mesurer | 
| `MADV_PAGEOUT` échoue | Pas de swap, pages non éligibles | Vérifier `SwapTotal`, le type de mapping ; ne pas forcer en boucle |
| Pression mémoire sans OOM | Reclaim ralentit sans tuer | Lire PSI (`some`/`full`), `memory.high`, réduire la charge ou la limite |

## 2.5 Vérifiez votre compréhension

1. Pourquoi `mmap` sur un fichier ne garantit-il pas que le contenu est en RAM après l'appel ?
2. Que fait `write` sur un fichier, et que garantit `fsync` ?
3. Pourquoi les pages de `/dev/shm` peuvent-elles être swappées, et quel impact pour un secret ?
4. Quelle différence entre `MADV_DONTNEED`, `MADV_FREE` et `posix_fadvise(DONTNEED)` ?
5. Pourquoi `drop_caches` est-il un mauvais outil de diagnostic en production ?

**Éléments de réponse**

1. Parce que `mmap` crée seulement un mapping virtuel ; les pages sont lues à la demande lors des défauts de page (sauf `MAP_POPULATE`, et encore, sans garantie de non-éviction ultérieure).
2. `write` copie les données dans le page cache et marque les pages sales ; `fsync` force leur écriture et la mise à jour des métadonnées (selon le FS), garantissant la persistance.
3. Parce que shmem/tmpfs utilise le page cache et est éligible au swap sous pression ; un secret en `/dev/shm` peut finir sur le disque de swap, ce qui impose de le chiffrer ou d'utiliser des mécanismes dédiés (`mlock`, `memfd_secret`, swap chiffré).
4. `MADV_DONTNEED` sur anon privé libère immédiatement les pages (contenu perdu, remis à zéro) ; sur fichier, il réduit la résidence sans supprimer le page cache ; `MADV_FREE` marque les pages anonymes libérables paresseusement (contenu non garanti après pression) ; `posix_fadvise(DONTNEED)` libère le cache d'un fichier après usage (indice, pas garanti).
5. Parce qu'il détruit les caches utiles, ne libère pas les pages sales, fausse les mesures de performance, peut créer des pics et n'adresse pas la cause de la pression mémoire.

> **À retenir**
> - **Page cache = vitesse, pas gaspillage** ; il est récupérable, mais les pages sales et le writeback ont un coût.
> - **`mmap` échange des copies contre des défauts de page** ; choisissez selon le motif d'accès et mesurez.
> - **`madvise`/`fadvise` sont des indices** ; ne bouclez pas sur des opérations coûteuses dans le hot path.
> - **PSI, `memory.current` et `memory.stat`** racontent la pression mieux que le seul `free`.
