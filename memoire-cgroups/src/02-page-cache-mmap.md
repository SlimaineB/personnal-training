# Module 2 : Page cache, mmap, writeback et swap

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> - Une page de fichier propre s'évince sans I/O ; une page sale attend le writeback ; le shmem attend le swap.
> - `read`/`write` copient, `mmap` supprime les copies mais multiplie les défauts, `O_DIRECT` et `io_uring` répondent à des besoins spécifiques.
> - `madvise` et `posix_fadvise` sont des indices dont l'effet dépend du type de mapping ; `drop_caches` n'est pas une solution de production.
> - Le swap, zswap et zram ajoutent de la latence et une comptabilité propre ; `swap.max=0` rapproche l'OOM.
> - La PSI dit si les tâches souffrent : `some`, `full`, fenêtres 10/60/300 s, `total` en delta.

## 3. La construction mentale

![Page cache, mmap, writeback et swap](assets/diagrams/page-cache-mmap.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **3.1 Le cycle de vie d'une page de fichier**
- **3.2 read/write, mmap, O_DIRECT et io_uring**
- **3.3 madvise, posix_fadvise et pièges de mesure**
- **3.4 Swap, zswap, zram et PSI**

## 4. Le mécanisme réel

### 3.1 Le cycle de vie d'une page de fichier

Le **page cache** est la mémoire que le noyau consacre aux fichiers et aux shmem pour éviter de relire le stockage. Quand un programme lit un fichier, le noyau tente de servir la demande depuis ce cache ; s'il manque des pages, il lit le stockage, souvent en anticipant plusieurs pages voisines (**readahead**). Les pages lues sont **propres** (*clean*) : elles correspondent exactement au contenu du disque et peuvent être évincées sans aucune I/O. Une écriture via `write` ou `mmap` les rend **sales** (*dirty*) ; elles doivent alors passer par le **writeback** (écriture asynchrone vers le stockage) avant de pouvoir partir proprement.

Le cycle complet d'une page de 4 Kio comporte six états : absente du cache → propre et inactive après lecture → propre et active après réutilisation → sale après écriture → en cours de writeback → propre à nouveau après écriture, puis éventuellement évincée sous pression. Chaque transition a une signature observable : `pgmajfault` et `pgpgin` augmentent à la lecture froide, `Dirty`/`nr_dirty` à l'écriture, `Writeback` pendant l'écriture, `pgpgout` à la fin, `pgscan`/`pgsteal` à l'éviction. Un refault (`workingset_refault`) signale une page évincée puis rechargée trop vite : le working set dépasse la mémoire disponible.

Le noyau ordonne ces pages sur des listes **LRU** (*Least Recently Used*) séparées : `active_anon`, `inactive_anon`, `active_file`, `inactive_file`, plus `unevictable`. Une page référencée est promue ; une page froide est candidate à l'éviction. L'éviction d'un fichier propre non mappé est presque gratuite : on retire l'entrée du cache et on rend la page au buddy allocator. Une page sale attend son écriture ; une page anonyme attend le swap. **Exemple chiffré** : avec `dirty_ratio=20` sur 32 Gio, le plafond global de pages sales est de 6,4 Gio. Si un service écrit à 1 Gio/s sur un stockage qui encaisse 200 Mio/s, `Dirty` monte environ huit secondes, puis les écrivains sont bridés dans `balance_dirty_pages()` et la latence explose. Un `fsync` dans ce contexte peut attendre des centaines de millisecondes.

**Piège** : lire `Cached` comme « mémoire disponible » ou comme « mémoire perdue ». La bonne lecture est ternaire : `Cached` propre et non mappé ≈ récupérable ; `Cached` sale ≈ récupérable après writeback, donc dépendant du disque ; `Shmem` inclus dans `Cached` ≈ récupérable seulement via swap. **Piège** : croire qu'un `write()` est durable. Il copies les octets dans le page cache puis retourne ; seule la fin du writeback ou un `fsync`/`msync` garantit la persistance. Un fichier supprimé (`unlink`) mais encore ouvert garde ses pages jusqu'à la fermeture des descripteurs (`lsof +L1` les révèle).

**Réglages utiles** : `dirty_background_ratio`/`dirty_background_bytes` déclenche le writeback asynchrone ; `dirty_ratio`/`dirty_bytes` ralentit les écrivains ; `dirty_expire_centisecs` borne l'âge des pages sales ; `vfs_cache_pressure` oriente la récupération des dentries et inodes ; `swappiness` pondère anonyme contre fichier. Ces seuils sont des bornes de fraîcheur et de débit, pas des garanties de performance.

### 3.2 read/write, mmap, O_DIRECT et io_uring

Quatre approches principales s'offrent pour lire ou écrire un fichier, avec des compromis mémoire différents. **`read`/`write`** passent par le page cache et copient entre le noyau et le buffer utilisateur : simple, sûr, mais coûteux en copies et en appels système pour de gros volumes. **`mmap`** crée une VMA qui projette le fichier dans l'espace du processus : aucune copie, mais chaque premier accès à une page déclenche un défaut (mineur si la page est déjà en cache, majeur sinon), et il faut gérer le cycle de vie du mapping. **`O_DIRECT`** contourne le page cache et impose des alignements stricts (512 octets ou 4 Kio) sur les tailles, offsets et adresses ; il ne dispense pas d'un `fsync` pour la persistance. **`io_uring`** soumet et récupère de nombreuses I/O de façon asynchrone via des anneaux partagés (SQ/CQ) ; les buffers enregistrés sont épinglés et comptent dans la mémoire du processus, parfois sous `RLIMIT_MEMLOCK`.

Pour `mmap`, le drapeau change tout. **`MAP_SHARED`** fait passer les écritures par les pages du page cache : un autre processus qui mappe le même fichier voit les modifications, et le contenu finit sur le stockage via writeback ou `msync`. **`MAP_PRIVATE`** partage les pages en lecture, mais la première écriture déclenche un COW vers une page anonyme privée : les modifications ne touchent jamais le fichier et les autres mappeurs ne les voient pas. `MAP_SHARED|MAP_ANONYMOUS` et `shm_open` donnent du **shmem** partagé sans fichier disque. Une page de fichier mappée en lecture reste dans le page cache ; elle apparaît dans le RSS du processus sans être « possédée » par lui au sens de la limite cgroup.

**Ordre de grandeur.** Lire 1 Gio séquentiellement avec `read` et un buffer de 1 Mio demande environ 1 024 appels système et jusqu'à 2 Gio de copies mémoire. Avec `mmap`, le même parcours peut générer de 16 384 à 262 144 défauts mineurs selon le fault-around et les THP. Un défaut mineur coûte typiquement 0,5 à 2 µs ; un défaut majeur dépend de l'I/O, souvent plus de 100 µs sur SSD et plusieurs millisecondes sur disque. Les tables de pages pour 1 Gio représentent 512 tables PTE = 2 Mio. Conclusion : `mmap` n'est pas « plus rapide par principe » ; il déplace le coût vers les défauts de page et la gestion des VMA.

**Choisir en quatre questions.** Fichier lu une seule fois et séquentiellement ? `read` avec un buffer réutilisé suffit. Accès répétés ou aléatoires sur des pages chaudes ? `mmap` évite les copies. Plusieurs processus doivent partager les pages ou écrire dedans ? `MAP_SHARED`, en acceptant la cohérence et le writeback. Cache applicatif hors page cache ou I/O asynchrones massifs ? `O_DIRECT` ou `io_uring`, en mesurant la complexité. **Piège** : un `SIGBUS` survient si le fichier mappé est tronqué pendant l'accès ; gérez-le. **Piège** : `msync(MS_SYNC)` est nécessaire pour garantir la persistance d'un mapping partagé ; `MAP_PRIVATE` ne propage rien au fichier.

### 3.3 madvise, posix_fadvise et pièges de mesure

Les appels `madvise` et `posix_fadvise` sont des **indices**, pas des ordres absolus, et leur contrat diffère selon le type de mapping. Sur une VMA **anonyme privée**, `MADV_DONTNEED` retire les PTE et rend les pages au noyau immédiatement : la prochaine lecture verra zéro, le RSS baisse. Sur un **fichier mappé**, `MADV_DONTNEED` retire seulement les PTE du processus : le RSS baisse, mais les pages restent dans le page cache pour les autres mappeurs. `MADV_FREE` marque des pages anonymes comme paresseusement libérables : une lecture voit encore l'ancienne valeur tant que la page n'est pas récupérée ; sous pression, elle peut disparaître et la lecture suivante verra zéro. C'est acceptable pour un cache applicatif, dangereux pour une structure persistante. `MADV_PAGEOUT` demande le reclaim (swap) de pages et peut réveiller de la latence ; `MADV_WILLNEED` prélecture ; `MADV_SEQUENTIAL`/`MADV_RANDOM` orientent le readahead ; `MADV_DONTFORK` exclut une zone du `fork` ; `MADV_UNMERGEABLE` la soustrait à KSM.

`posix_fadvise` s'applique au fichier, pas au mapping. `POSIX_FADV_DONTNEED` demande l'éviction des pages propres d'une plage : pour un batch qui lit 50 Gio une seule fois, l'appeler par blocs après traitement évite de chasser le working set chaud des autres services. `POSIX_FADV_WILLNEED` est une prélecture indicielle. Ces appels sont souvent plus utiles que `drop_caches`, qui est un instrument de test et non d'exploitation.

**`drop_caches` en détail.** Écrire `1` dans `/proc/sys/vm/drop_caches` libère uniquement les pages propres, non mappées et non épinglées : les pages sales restent, les pages mappées restent, et le shmem n'est pas concerné de la même manière. Écrire `2` libère les objets slab récupérables (dentries, inodes). Écrire `3` combine les deux. Conséquence contre-intuitive : sur un système chargé en `Dirty` ou en `mlock`, l'opération rend très peu de mémoire. En production, elle vide le cache chaud, provoque une salve de défauts majeurs et peut aggraver une tempête d'I/O. Pour comparer un service à cache froid, utilisez une VM neuve ou un `posix_fadvise(DONTNEED)` ciblé.

**Lire les compteurs en delta.** `pgpgin`/`pgpgout` sont des cumuls depuis le boot, en pages de 4 Kio ; `nr_dirty`, `nr_writeback`, `nr_file_pages` sont des jauges ; `pgscan`/`pgsteal` comptent les pages examinées et récupérées. Un `Dirty` élevé avec `Writeback` faible signifie que le débit d'écriture dépasse le stockage. Un `pgsteal/pgscan` qui s'effondre avec `allocstall` qui monte annonce un thrashing. Un `pgscan` élevé avec peu de `pgsteal` et un `MemAvailable` qui ne remonte pas indique que le working set ne tient plus.

**Piège** : boucler sur `MADV_DONTNEED` ou `drop_caches` « pour libérer de la RAM ». La mémoire n'est pas perdue, elle est récupérable ; forcer son éviction dégrade les performances sans régler une pression réelle. **Piège** : croire qu'un page cache élevé est un gaspillage ; c'est le comportement normal d'un système qui utilise sa RAM libre.

### 3.4 Swap, zswap, zram et PSI

Le **swap** est un espace d'échange (partition, fichier ou périphérique compressé) où le noyau écrit les pages anonymes ou shmem pour libérer de la RAM. La PTE devient une entrée de swap non présente contenant un couple `(type, offset)` ; la page passe par un **swap cache** transitoire (`SwapCached`), puis la physique est libérée. Au défaut suivant, le noyau relit la page (**swap-in**, défaut majeur), souvent avec un readahead. Une page shmem (tmpfs, `/dev/shm`) suit le même chemin : un fichier « en RAM » peut donc finir sur le disque de swap, ce qui surprend pour le dimensionnement et pose un problème de confidentialité pour les secrets.

**`vm.swappiness`** (0 à 200, souvent 60) n'est pas un interrupteur. Il pondère la préférence relative entre récupérer de l'anonyme et du fichier dans le reclaim. À 0, le noyau évite le swap tant qu'il reste du cache fichier propre, mais peut encore swapper sous pression aiguë ou si le cgroup n'a plus de fichier à évincer. Un `swappiness` élevé ne déclenche aucun swap sans pression : le noyau ne swappe pas « pour remplir le disque ». **`zswap`** est un cache compressé devant le disque de swap : les pages évincées sont compressées en RAM, et écrites sur le vrai swap seulement si le cache débord. **`zram`** expose un périphérique bloc compressé en RAM monté comme swap : les pages ne quittent jamais la RAM, mais sous forme compressée. Les deux réduisent les I/O, mais le pool consommé est de la mémoire noyau (ou facturée au cgroup selon la configuration). Un OOM peut donc survenir alors que `SwapFree` affiche de l'espace libre.

**Exemple chiffré.** Un cgroup avec `memory.max=50M` et `memory.swap.max=50M` peut garder 100 Mio d'anonyme vivant : 50 Mio en RAM et 50 Mio en swap. Si la charge touche les 100 Mio en boucle, le noyau passe son temps en swap-out/swap-in : `memory.current` reste collé à 50 Mio, `memory.swap.current` à 50 Mio, `pgmajfault` et `memory.pressure` montent, la latence explose. Avec `memory.swap.max=0`, la même charge déclenche un OOM de cgroup dès que l'anonyme dépasse 50 Mio. Conclusion : `swap.max=0` « pour éviter le swap » n'est pas une protection universelle, cela rapproche l'OOM.

La **PSI** (*Pressure Stall Information*) mesure le temps perdu à attendre la mémoire, pas le taux d'occupation. Dans `/proc/pressure/memory` et `memory.pressure`, `some` indique le pourcentage de temps où au moins une tâche a été retardée ; `full`, celui où toutes les tâches non inactives ont été bloquées (notion qui n'existe pas pour le CPU). `avg10`, `avg60`, `avg300` lissent le signal ; `total` est un cumul en microsecondes. Un système à 90 % d'occupation avec `full=0` peut bien fonctionner ; un système à 60 % avec un `full` élevé souffre réellement (reclaim, compaction, swap). Un `avg10` très supérieur à `avg300` signale un épisode récent.

**Piège** : citer `total` comme un pourcentage instantané ; calculez `delta(total) / durée_en_µs`. **Piège** : regarder le PSI du nœud seulement ; comparez-le à celui du cgroup : une pression élevée au nœud mais nulle dans le cgroup oriente vers un voisin bruyant, l'inverse vers la limite du cgroup. **Piège** : oublier que le swap d'un service sensible peut coûter plus cher que la RAM économisée.

## 5. L'application

**Objectifs du chapitre**

- Comprendre le cycle de vie d'une page dans le page cache : lecture, readahead, dirty, writeback, reclaim, éviction.
- Choisir entre `read`/`write`, `mmap`, `O_DIRECT`, `io_uring` et leurs implications mémoire.
- Utiliser `madvise`, `posix_fadvise`, `MADV_PAGEOUT`, `MADV_FREE`, `MAP_POPULATE`, `mlock` à bon escient.
- Comprendre swap, zswap/zram, `swappiness`, la pression (PSI) et les pièges de `/proc/sys/vm/drop_caches`.
- Réaliser le TP 2 : comparer `mmap` et `read`, observer le page cache et le reclaim sous pression.

**Mise en pratique guidée**

- **2.4 TP 2 : `mmap`, page cache, `madvise` et pression** — comparer les comportements mémoire de `read` et `mmap`, observer le page cache, et voir l'effet du reclaim sous pression.
  - Étapes : Programme complet prêt à copier

## 6. La vérification

1. Pourquoi `mmap` sur un fichier ne garantit-il pas que le contenu est en RAM après l'appel ?
2. Que fait `write` sur un fichier, et que garantit `fsync` ?
3. Pourquoi les pages de `/dev/shm` peuvent-elles être swappées, et quel impact pour un secret ?
4. Quelle différence entre `MADV_DONTNEED`, `MADV_FREE` et `posix_fadvise(DONTNEED)` ?
5. Pourquoi `drop_caches` est-il un mauvais outil de diagnostic en production ?

<details>
<summary>Réponses</summary>

1. Parce que `mmap` crée seulement un mapping virtuel :
    - Les pages sont lues à la demande lors des défauts de page (sauf `MAP_POPULATE`, et encore, sans garantie de non-éviction ultérieure).

2. `write` copie les données dans le page cache et marque les pages sales :
    - `fsync` force leur écriture et la mise à jour des métadonnées (selon le FS), garantissant la persistance.

3. Parce que shmem/tmpfs utilise le page cache et est éligible au swap sous pression :
    - Un secret en `/dev/shm` peut finir sur le disque de swap, ce qui impose de le chiffrer ou d'utiliser des mécanismes dédiés (`mlock`, `memfd_secret`, swap chiffré).

4. `MADV_DONTNEED` sur anon privé libère immédiatement les pages (contenu perdu, remis à zéro) :
    - Sur fichier, il réduit la résidence sans supprimer le page cache
    - `MADV_FREE` marque les pages anonymes libérables paresseusement (contenu non garanti après pression)
    - `posix_fadvise(DONTNEED)` libère le cache d'un fichier après usage (indice, pas garanti).

5. Parce qu'il détruit les caches utiles, ne libère pas les pages sales, fausse les mesures de performance, peut créer des pics et n'adresse pas la cause de la pression mémoire.


> **À retenir**
> - **Page cache = vitesse, pas gaspillage** ; il est récupérable, mais les pages sales et le writeback ont un coût.
> - **`mmap` échange des copies contre des défauts de page** ; choisissez selon le motif d'accès et mesurez.
> - **`madvise`/`fadvise` sont des indices** ; ne bouclez pas sur des opérations coûteuses dans le hot path.
> - **PSI, `memory.current` et `memory.stat`** racontent la pression mieux que le seul `free`.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre le cycle de vie d'une page dans le page cache : lecture, readahead, dirty, writeback, reclaim, éviction.
> - Choisir entre `read`/`write`, `mmap`, `O_DIRECT`, `io_uring` et leurs implications mémoire.
> - Utiliser `madvise`, `posix_fadvise`, `MADV_PAGEOUT`, `MADV_FREE`, `MAP_POPULATE`, `mlock` à bon escient.
> - Comprendre swap, zswap/zram, `swappiness`, la pression (PSI) et les pièges de `/proc/sys/vm/drop_caches`.
> - Réaliser le TP 2 : comparer `mmap` et `read`, observer le page cache et le reclaim sous pression.

**Durée** : 4 h · **Prérequis** : Module 1 · **TP associé** : TP 2.

## 2.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module reprend les notions du chapitre 0 (P.3, P.5, P.6, P.8, P.9) et du module 1. Avant de commencer, vérifiez que vous savez définir :

- **Page propre / page sale** (*clean* / *dirty*) : une page propre correspond exactement au contenu du stockage et peut être évincée sans écriture ; une page sale a été modifiée en RAM et doit être écrite par le **writeback** avant d'être libérée proprement.
- **Page cache** : pages de fichiers (et de shmem) conservées en RAM par le noyau ; elle est récupérable, mais son éviction d'une page sale ou d'une page mappée a un coût.
- **Read-ahead** : lecture anticipée de pages voisines d'un fichier par le noyau, pour transformer des défauts majeurs en défauts mineurs lors d'un accès séquentiel.
- **`mmap`** : crée une VMA qui projette un fichier (ou de l'anonyme) dans l'espace virtuel ; aucune page n'est lue au moment de l'appel, tout se passe aux **page faults** (mineurs si la page est déjà dans le page cache, majeurs sinon).
- **Dirty writeback** : mécanisme asynchrone (threads flusher) qui écrit les pages sales sur le stockage ; les seuils `dirty_*` déterminent quand il démarre et quand les écrivains sont ralentis.
- **LRU** : listes `active`/`inactive`, séparées pour l'anonyme et le fichier, qui ordonnent les pages candidates au reclaim ; le bit *referenced* promeut une page chaude.
- **Swap** : espace disque/fichier où le noyau écrit les pages anonymes ou shmem pour libérer de la RAM ; le retour en mémoire coûte un défaut majeur.
- **PSI** : temps perdu par les tâches à attendre la mémoire (`some`/`full`) ; mesure la pression réelle, contrairement à un simple pourcentage d'occupation.
- **`madvise` / `posix_fadvise`** : **indices** donnés au noyau sur l'usage futur d'une plage mémoire ou d'un fichier ; ce ne sont pas des ordres absolus, et leurs effets diffèrent selon que le mapping est anonyme privé, fichier ou shmem.

Si ces définitions sont floues, relisez P.6 (types de pages, page cache) et P.8 (reclaim, swap, PSI) du chapitre 0 : le module 2 les applique à des cas concrets et chiffrés.

Le **page cache** est la mémoire que le noyau consacre aux fichiers : quand un programme lit un fichier, le noyau garde les pages lues pour servir les accès suivants sans repasser par le disque. Ce cache n'est pas « perdu » : une page propre peut être évincée immédiatement si de la mémoire est nécessaire, tandis qu'une page **dirty** (modifiée en mémoire) doit d'abord être écrite sur le stockage par le **writeback**. C'est pourquoi `fsync` et les politiques de writeback ont un coût direct sur la latence et la durabilité.

`read`/`write` passent par le page cache et copient les données entre l'espace noyau et l'espace utilisateur. `mmap` mappe directement les pages du fichier dans l'espace du processus : il évite une copie, mais il expose le programme aux défauts de page, au writeback et aux signaux `SIGBUS` si le fichier est tronqué. `O_DIRECT` contourne le page cache et impose des contraintes d'alignement ; `io_uring` permet de soumettre plusieurs I/O de façon asynchrone. Aucun mode n'est universellement meilleur : tout dépend de la taille des accès, du partage et de la latence acceptable.

Quand la RAM manque, le noyau récupère d'abord les pages propres, puis peut écrire les pages anonymes dans le **swap** ou les compresser avec **zswap**/**zram**. Ces mécanismes évitent l'OOM mais ajoutent de la latence et de la pression ; la **PSI** (*pressure stall information*) mesure le temps perdu à attendre la mémoire, ce qui est souvent plus parlant qu'un taux d'occupation. Le module apprend à lire ces signaux sans confondre cache utile, mémoire récupérable et fuite réelle.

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

**Lecture pas à pas des outils de lecture.**

- `free -h` : `buff/cache` donne une vue globale du cache, mais il mélange `Buffers`, `Cached` (dont `Shmem`) et `SReclaimable`. Ne l'utilisez pas seul pour juger si un fichier est en cache : regardez les champs détaillés.
- `grep -E 'Buffers|Cached|SwapCached|Dirty|Writeback|Shmem|MemAvailable' /proc/meminfo` : `Buffers` = métadonnées de blocs (aujourd'hui souvent faible) ; `Cached` = page cache fichier (incluant `Shmem`) ; `SwapCached` = pages de swap encore référencées en RAM ; `Dirty` = pages modifiées non encore écrites ; `Writeback` = pages en cours d'écriture ; `Shmem` = tmpfs/shmem déjà dans `Cached` ; `MemAvailable` = marge mobilisable sans swapper. Piège : `Dirty` (pages en attente d'écriture) et `Writeback` (pages en cours d'écriture) sont deux populations distinctes ; une page qui passe en writeback quitte la file `Dirty` et ne doit pas être comptée deux fois comme un stock indépendant. Lisez les tendances sur une fenêtre.
- `cat /proc/sys/vm/dirty_ratio /proc/sys/vm/dirty_background_ratio` : `dirty_background_ratio` est le seuil (% de la RAM) au-delà duquel le writeback asynchrone démarre ; `dirty_ratio` est le seuil au-delà duquel les processus écrivains sont bloqués/ralentis dans `balance_dirty_pages()` jusqu'à ce que le stockage rattrape. Piège : ces valeurs sont des pourcentages de la mémoire du **nœud** (ou du cgroup selon le contexte) et les variantes `dirty_bytes`/`dirty_background_bytes` les remplacent si définies.
- `cat /proc/vmstat | grep ...` : `pgpgin`/`pgpgout` comptent les pages lues/écrites depuis/vers le stockage (cumulatif, en pages de 4 Kio, pas en octets) ; `nr_dirty`/`nr_writeback`/`nr_file_pages` sont des **jauges** instantanées ; `pgscan`/`pgsteal` comptent le scan et le vol de pages par le reclaim ; `pgmajfault` les défauts majeurs (I/O). Piège : les cumulatifs doivent être lus en delta ; une jauge peut être élevée ponctuellement sans anomalie.
- `vmtouch /some/dir` : outil externe qui interroge `mincore()` pour afficher quelles pages d'un fichier sont résidentes dans le page cache. S'il n'est pas installé, `|| true` masque l'échec ; utilisez `mincore()` dans un petit programme (comme le TP) ou `fincore`/`vmtouch` si disponible. Piège : la résidence peut changer immédiatement après la mesure sous pression.

`Buffers` correspond aux métadonnées de blocs (relativement faible aujourd'hui), `Cached` au page cache (incluant parfois shmem) ; `Dirty` et `Writeback` doivent rester bornés : des pages sales trop nombreuses augmentent la latence des écritures et le risque de blocage au writeback. En réseau et bases de données, des écritures synchrones (`fsync`, `O_SYNC`) sont coûteuses ; il faut les regrouper et les sortir du hot path quand c'est possible.

**Pages sales et pic de latence** : une écriture `mmap` ou `write` n'est pas immédiatement sur disque ; un `fsync` attend l'écriture. Un gros travail d'écriture peut saturer le stockage et créer des `allocstall` ou des `D`-states. Pour un service sensible, limitez le débit d'écriture, dimensionnez les dirty ratios, surveillez `Dirty`, `Writeback`, PSI I/O et la latence disque.

**Mécanique interne du page cache.** Chaque fichier ouvert possède un `address_space` dont l'index (une xarray, anciennement un radix tree) associe un numéro de page de fichier à un folio résident en RAM. Une lecture `read()` copie depuis ce folio vers le buffer utilisateur ; une lecture `mmap` mappe directement le folio dans les tables de pages du processus. En cas de défaut sur une page absente, `filemap_fault()` ou le chemin `read()` appelle le système de fichiers pour lire la page depuis le stockage, l'insère dans l'xarray, puis la déverrouille. Le **readahead** ne lit pas une page isolée : le noyau détecte un motif séquentiel, agrandit une fenêtre (souvent jusqu'à 128 Kio ou plus selon le fichier et le `ra_pages` du block device) et soumet les lectures en un seul lot. Un accès aléatoire déclaré (`MADV_RANDOM`, `POSIX_FADV_RANDOM`) coupe cette anticipation, ce qui évite de lire et de facturer en cache des pages inutiles.

**Cycle de vie pas à pas, avec les états et les compteurs associés.** Pour une page de fichier de 4 Kio, le trajet complet ressemble à ceci :

```text
[absent du cache]
      |  1. read() ou défaut mmap -> I/O disque
      v
[en page cache, propre, inactive]   Cached↑, pgpgin↑, défaut majeur
      |  2. relecture -> accès servi depuis la RAM, bit referenced
      v
[en page cache, propre, active]     Cached stable, pas de pgpgin, défaut mineur
      |  3. write() ou mmap MAP_SHARED modifié -> page sale
      v
[en page cache, sale, LRU]          Dirty↑, nr_dirty↑
      |  4. writeback (seuil ou fsync) -> I/O d'écriture
      v
[en page cache, en cours d'écriture] Writeback↑, Dirty commence à baisser
      |  5. I/O terminée
      v
[en page cache, propre]             Writeback↓, Dirty↓, pgpgout↑
      |  6. reclaim sous pression -> éviction sans I/O
      v
[absent du cache]                   Cached↓, pgsteal↑
      |  7. nouvel accès plus tard -> défaut majeur, refault
      v
[en page cache, propre]             pgmajfault↑, workingset_refault↑
```

| Étape | Ce qui déclenche le passage | Ce que vous observez | Piège d'interprétation |
|---|---|---|---|
| 1 | Lecture d'une page absente (`read`, `pread`, défaut `mmap`) | `pgmajfault` et `pgpgin` augmentent, `Cached` monte en delta | Une lecture à froid n'est pas une fuite mémoire : c'est du cache |
| 2 | Nouvel accès à la page déjà en cache | `minflt` pour `mmap`, pas de `pgpgin`; la page est promue | `Cached` élevé est sain tant que `MemAvailable` reste confortable |
| 3 | `write()` ou écriture dans un mapping `MAP_SHARED` | `Dirty`/`nr_dirty` montent, `Cached` ne change pas | `write()` a rendu avant l'écriture disque : ce n'est pas encore durable |
| 4 | Dépassement de `dirty_background_ratio` ou `fsync`/`msync` | `Writeback` monte, les flushers écrivent | Un `Dirty` qui reste haut avec `Writeback` bas = disque trop lent |
| 5 | Fin de l'I/O de writeback | `Dirty` et `Writeback` redescendent, `pgpgout` augmente | Une page propre reste en cache : elle n'est pas « libérée » tout de suite |
| 6 | Pression mémoire ou `posix_fadvise(DONTNEED)` | `pgscan`/`pgsteal` augmentent, `Cached` baisse | Une page mappée par un processus peut rester résidente jusqu'à ce qu'il la libère |
| 7 | Nouvel accès après éviction | Nouveau défaut majeur, `workingset_refault` si la page était récemment utilisée | Beaucoup de refaults = working set plus grand que la mémoire disponible |

**Pourquoi c'est important.** Le même chiffre `Cached` peut signifier « le serveur a chaud » ou « le serveur va swapper » selon la pression et la composition. De même, une page sale n'est pas libérable sans I/O : sous `memory.max`, un cgroup peut être bloqué en reclaim alors que son cache paraît abondant. Enfin, une page évincée puis immédiatement relue génère un défaut majeur et un refault : c'est le signe que le cache ne sert plus à rien parce qu'il est trop petit pour le working set.

**Erreur fréquente.** Lire `Cached` comme « mémoire disponible » et conclure qu'un serveur avec `free` bas est en détresse, ou inversement lire `Cached` comme « mémoire perdue ». La bonne lecture est ternaire : `Cached` propre et non mappé ≈ récupérable ; `Cached` sale ≈ récupérable après writeback (donc dépend du disque) ; `Shmem` dans `Cached` ≈ récupérable seulement via swap. **Lien avec le diagnostic réel** : avant d'augmenter une limite, regardez si le cgroup est bloqué sur du `file_dirty`, du `shmem` ou de l'`anon`, et comparez `pgscan`/`pgsteal` sur une fenêtre. Un ratio `pgsteal/pgscan` élevé avec beaucoup de `file` est souvent un fonctionnement normal du cache sous limite, pas une fuite.

Les folios nouvellement introduits sont placés sur la liste LRU **inactive**. Un accès ultérieur marque le bit *referenced* (`mark_page_accessed()`) ; lors du passage du scanner de reclaim, les pages référencées sont promues vers la liste **active**, les autres sont candidates à l'éviction. C'est le même mécanisme à deux mains qui gère l'anonyme et le fichier, avec des listes séparées (`active_anon`, `inactive_anon`, `active_file`, `inactive_file`). Un folio de fichier propre et non mappé est le candidat idéal : il suffit de retirer son entrée de l'xarray et de rendre sa page au buddy allocator, sans aucune I/O. Un folio sale doit d'abord passer par le writeback ; un folio anonyme doit d'abord être écrit en swap (ou compressé) pour être libéré. C'est pourquoi le mélange « beaucoup d'écritures + pression mémoire » est bien plus dangereux que « beaucoup de lectures + pression mémoire ».

**Le writeback n'est pas une écriture immédiate.** `write()` copie les octets dans le page cache et marque le folio sale, puis retourne. Les threads de writeback (`kworker` de chaque block device) écrivent en arrière-plan dès que le volume sale dépasse `dirty_background_ratio` (ou `dirty_background_bytes`). Le seuil `dirty_ratio` est différent : lorsqu'il est franchi, ce sont les processus eux-mêmes qui sont ralentis dans `balance_dirty_pages()` jusqu'à ce que le disque rattrape. Sur une machine de 32 Gio avec `dirty_ratio=20`, le plafond global est de 6,4 Gio ; si un service écrit à 1 Gio/s sur un stockage qui encaisse 200 Mio/s, `Dirty` monte pendant environ 8 secondes, puis les écrivains sont bridés à la vitesse du disque et leur latence explose. Un `fsync()` dans ce contexte attend que *ses* pages et les métadonnées soient sur le support, ce qui peut prendre des centaines de millisecondes voire plus. `dirty_expire_centisecs` borne l'âge des pages avant écriture forcée, et `dirty_writeback_centisecs` la fréquence de réveil des flushers : ce sont des bornes de fraîcheur, pas des garanties de débit.

**Lire les compteurs sans se tromper.** Un relevé de `/proc/meminfo` et `/proc/vmstat` pendant une lecture massive peut ressembler à ceci :

```text
Cached:       20971520 kB   # ~20 Gio de page cache, dont une partie en attente de reclaim
Dirty:          524288 kB   # 512 Mio sales, pas encore écrits
Writeback:      131072 kB   # 128 Mio en cours d'écriture vers le stockage
# vmstat :
pgpgin       5242880        # pages lues depuis le stockage (cumulatif, 4 Kio par page)
pgpgout      1310720        # pages écrites
nr_file_pages 5242880       # nombre de pages de fichier en cache (ici 20 Gio / 4 Kio)
nr_dirty       131072       # pages sales
pgscan       2621440        # pages examinées par le reclaim
pgsteal       524288        # pages effectivement récupérées
```

**Lecture pas à pas du relevé.**

1. `Cached` (20 Gio) et `nr_file_pages` (5 242 880 pages × 4 Kio = 20 Gio) décrivent la même réalité sous deux formes : l'un en Kio dans `meminfo`, l'autre en nombre de pages dans `vmstat`. C'est un bon moyen de vérifier que vous ne confondez pas Kio et pages.
2. `Dirty` (512 Mio) et `nr_dirty` (131 072 pages × 4 Kio = 512 Mio) concordent : il y a 512 Mio de données modifiées en attente d'écriture. `Writeback` (128 Mio) indique qu'une partie est déjà en cours d'envoi vers le stockage. Si `Dirty` reste élevé et `Writeback` faible, le débit d'écriture applicatif dépasse la capacité du disque : le writeback n'arrive pas à suivre, et un `fsync` ou un franchissement de `dirty_ratio` va faire exploser la latence.
3. `pgscan` (2 621 440 pages examinées, soit ~10 Gio) et `pgsteal` (524 288 pages récupérées, soit ~2 Gio) donnent un ratio de réussite d'environ 20 %. Si ce ratio s'effondre (beaucoup de scan, peu de vol), le noyau tourne à vide sur des pages non récupérables ou immédiatement rechargées ; c'est le signe d'un **thrashing** ou d'un working set trop grand pour la mémoire disponible.
4. `pgpgin`/`pgpgout` sont des cumuls depuis le boot : 5 242 880 pages lues = 20 Gio lus au total depuis le démarrage, pas « 20 Gio en ce moment ». Seule leur **variation** sur une fenêtre (par exemple 10 s) a un sens pour le diagnostic.
5. Le lien avec le TP : après un `drop_caches` (test uniquement), `Cached` et `nr_file_pages` chutent, `pgmajfault` augmente fortement lors de la relecture, et `pgpgin` progresse vite. Après une écriture massive, `Dirty` monte, puis `Writeback` monte pendant que `Dirty` redescend, puis les deux reviennent à un niveau de repos : vous devez reconnaître cette séquence temporelle plutôt que lire une valeur isolée.

`pgscan`/`pgsteal` qui augmentent sans que `MemAvailable` remonte signalent un thrashing : le noyau parcourt les LRU et ne trouve presque rien à libérer, ou les pages récupérées sont immédiatement rechargées (voir `workingset_refault` au Module 5). Un `nr_dirty` élevé avec `Writeback` faible indique un débit d'écriture supérieur à la capacité du stockage, pas un bug du noyau. Toujours lire ces compteurs en delta sur une fenêtre, jamais comme des valeurs absolues : `pgpgin` est un cumul depuis le boot.

**Fichiers supprimés mais ouverts** : un `unlink` ne libère pas les pages/blocs tant qu'un descripteur est ouvert ; `lsof +L1` révèle ces fichiers, cause classique de saturation disque ou de mémoire (tmpfs). Un processus qui écrit dans un fichier supprimé peut aussi maintenir des pages sales.

## 2.2 `read`/`write`, `mmap`, `O_DIRECT`, `io_uring`

| Approche | Coût | Avantages | Inconvénients |
|---|---|---|---|
| `read`/`write` | Copie noyau ↔ utilisateur, appels système | Simple, sûr, compatible | Copies, syscalls, pas de mappage direct |
| `mmap` fichier | Défauts de page, TLB, pas de copie | Accès direct, partage entre processus, code plus simple pour grands fichiers | Gestion des défauts, pas de contrôle explicite de l'I/O, page cache récupérable, `msync` pour la persistance, pièges de SIGBUS si le fichier est tronqué |
| `O_DIRECT` | I/O directe, alignements stricts (512/4K) | Évite le page cache, contrôle de la persistance | Pas de cache, complexité, performances variables selon FS/disque |
| `io_uring` | Soumission/complétion asynchrones | Nombreuses I/O sans threads, polling possible | Complexité, version noyau, sécurité (`io_uring_disabled`), débogage |
| `splice`/`sendfile` | Zéro copie entre fichiers/sockets | Efficace pour proxy/fichiers | Cas d'usage spécifiques |

**Lecture pas à pas du tableau : ce que chaque ligne implique en mémoire.**

- `read`/`write` : le noyau lit/écrit dans le **page cache** puis copie entre la page du cache et votre buffer utilisateur. Vous payez donc une copie mémoire (souvent ~2 Gio de copies pour lire 1 Gio) et des appels système, mais vous gardez le contrôle du rythme et du buffer, et vous ne créez pas de VMA persistante. C'est le choix par défaut pour un flux séquentiel ponctuel.
- `mmap` fichier : au premier accès à chaque page, un **page fault** installe la PTE ; si la page est déjà dans le page cache, le coût est celui d'un défaut mineur ; sinon, I/O et défaut majeur. Vous supprimez la copie noyau→utilisateur, mais vous multipliez les défauts de page et vous devez gérer le cycle de vie du mapping (`munmap`, `msync`, `SIGBUS` si le fichier est tronqué). Le partage entre processus est naturel : tous mappent les mêmes pages physiques du page cache.
- `O_DIRECT` : la lecture/écriture contourne le page cache et va (presque) directement du stockage vers le buffer utilisateur. Il faut des tailles, offsets et adresses alignés sur le bloc (512 ou 4 Kio) et le système de fichiers doit le supporter ; en contrepartie, vous maîtrisez le cache applicatif, mais vous perdez le read-ahead et le partage du cache. Piège : `O_DIRECT` ne garantit pas la persistance sans `fsync`/`fdatasync` et n'élimine pas la mémoire des buffers temporaires.
- `io_uring` : les anneaux de soumission/complétion (SQ/CQ) et les buffers enregistrés vivent en mémoire partagée avec le noyau ; les buffers épinglés comptent dans la mémoire du processus et peuvent être limités par `RLIMIT_MEMLOCK`. Utile pour beaucoup d'I/O asynchrones (bases de données, réseau), mais complexe à déboguer et soumis aux restrictions de sécurité (`kernel.io_uring_disabled`).
- `splice`/`sendfile` : déplacent des données entre descripteurs sans copier dans l'espace utilisateur (copie noyau à noyau ou vers socket). Intéressant pour un proxy ou l'envoi de fichier, mais ne résout pas la pression mémoire : les pages de fichier restent dans le page cache et le socket a ses propres buffers.

`mmap` n'est pas « plus rapide » par principe : il déplace le coût vers les défauts de page et la gestion du cache. Pour une lecture séquentielle unique d'un gros fichier, `read` avec un buffer réutilisé peut être plus simple et aussi rapide. Pour un accès aléatoire répété à des pages chaudes, `mmap` évite les copies. Pour un service qui doit lire des fichiers de configuration au démarrage, préchargez et verrouillez (`MAP_POPULATE`, `mlock`).

**`msync`** : pour un mapping `MAP_SHARED`, `msync(MS_SYNC)` force l'écriture ; sans lui, la persistance n'est pas garantie (le noyau écrira plus tard). `MAP_PRIVATE` ne propage pas les écritures au fichier. `mmap` peut recevoir `SIGBUS` si le fichier est tronqué ou si l'I/O échoue ; gérez ce cas.

**`MAP_SHARED` contre `MAP_PRIVATE` : ce que voit l'autre processus.** Pour un fichier mappé, le choix n'est pas anodin :

- Avec `MAP_SHARED`, les écritures passent par les pages du page cache : un second processus qui mappe le même fichier voit les modifications (après écriture), et le contenu finit par être écrit sur le stockage via writeback/`msync`. C'est un mécanisme de communication et de persistance entre processus, avec le risque de pages sales et de contenu incohérent entre processus si vous n'utilisez pas de synchronisation explicite.
- Avec `MAP_PRIVATE`, les lectures partagent les pages du page cache tant que personne n'écrit. À la première écriture d'une page, le noyau déclenche un **COW** : il copie la page dans une page anonyme privée au processus. Les modifications ne sont **jamais** écrites dans le fichier, et les autres mappeurs ne les voient pas. C'est le mode à utiliser pour lire un fichier en lecture seule ou pour créer une copie modifiable éphémère.
- Pour un mapping `MAP_SHARED|MAP_ANONYMOUS` ou `shm_open`, il n'y a pas de fichier disque derrière : les pages sont du **shmem** (tmpfs), partagées entre processus et comptées dans le cgroup créateur. `MAP_PRIVATE|MAP_ANONYMOUS` est le tas classique, purement privé et swappable.

**Pas à pas d'un `read()` et d'un `mmap` sur le même fichier chaud.** Prenons un fichier de 1 Mio déjà présent dans le page cache et lisons-le une fois :

1. `read(fd, buf, 1 Mi)` : le noyau cherche les pages dans l'`address_space` du fichier. Elles sont là : aucune I/O. Il copie 1 Mio depuis les pages du cache vers votre `buf` (une copie mémoire), retourne `1048576`, et marque les pages comme récemment utilisées. Coût : un appel système et une copie, pas de défaut de page pour ce processus.
2. `mmap(NULL, 1 Mi, PROT_READ, MAP_PRIVATE, fd, 0)` : le noyau crée une VMA qui référence le fichier et l'offset, sans lire les pages. Aucun `RSS` n'apparaît encore.
3. Accès à `m[0]`, puis `m[4096]`, etc. : chaque premier accès à une page déclenche un défaut mineur (la page est déjà en cache), le noyau installe la PTE et retourne. Le processeur lit directement la page du cache, sans copie. Si l'accès est séquentiel, le *fault-around* peut mapper plusieurs PTE voisines d'un coup ; si le fichier était froid, le premier accès paierait un défaut majeur et un readahead.

**Choisir en quatre questions.** (1) Le fichier sera-t-il lu une seule fois et séquentiellement ? → `read` avec un buffer réutilisé est simple et suffisant. (2) Va-t-il être relu souvent ou accédé aléatoirement avec des pages chaudes ? → `mmap` évite les copies, à condition de gérer les défauts de page et le cycle de vie du mapping. (3) Plusieurs processus doivent-ils partager les mêmes pages ou écrire dans le fichier ? → `MAP_SHARED` (en acceptant la cohérence et le writeback). (4) Faut-il un cache applicatif hors page cache ou des I/O asynchrones massives ? → `O_DIRECT` ou `io_uring`, en mesurant la complexité ajoutée. **Erreur fréquente** : choisir `mmap` uniquement pour « éviter une copie » sans mesurer les défauts de page et le coût de gestion des VMA ; sur une lecture séquentielle unique, `read` peut être plus rapide et plus simple. **Lien diagnostic** : un pic de `minflt`/`majflt` avec un `RSS` qui monte sur un mapping fichier n'est pas une fuite ; c'est le remplissage du mapping. En revanche, un `SIGBUS` ou un `Dirty` qui persiste après un `msync` mérite une enquête sur le fichier tronqué ou le stockage.

**Mécanique d'un défaut `mmap` et ordre de grandeur.** Au moment de `mmap()`, le noyau crée une VMA et enregistre `vm_file` et `vm_pgoff` ; aucune page n'est chargée, à moins de demander `MAP_POPULATE`. Au premier accès, le `#PF` entre dans `filemap_fault()` : recherche du folio dans l'`address_space`, lecture s'il est absent, puis installation de la PTE. Le noyau pratique aussi le **fault-around** : pour un défaut sur un fichier, il peut mapper d'un coup les PTE voisines déjà présentes dans le page cache (souvent jusqu'à une fenêtre de 16 pages, soit 64 Kio en 4 Kio), ce qui réduit mécaniquement le nombre de défauts mineurs. Voici la comparaison pour lire 1 Gio séquentiellement depuis un fichier déjà en cache :

```text
read() avec buffer de 1 Mio      : 1024 appels syscall, ~2 Gio de copies mémoire (noyau -> utilisateur)
mmap() + parcours octet par octet: 262 144 défauts mineurs si aucune agrégation (1 Gio / 4 Kio)
                                 : ~16 384 à ~262 144 selon le fault-around et les THP
coût typique d'un défaut mineur  : ~0,5 à 2 µs (parcours VMA, PTE, TLB)
coût d'un défaut majeur          : latence de l'I/O, souvent > 100 µs sur SSD, millisecondes sur disque
tables de pages pour 1 Gio       : 512 tables PTE de 4 Kio = 2 Mio, plus les niveaux supérieurs
```

Le `mmap` supprime les copies mais transforme chaque accès en potentiel défaut ; le `read` fait des copies mais contrôle l'I/O par lots. Sur un fichier déjà chaud, les deux approches peuvent converger ; sur un fichier froid, le readahead de `read` ou de `mmap` fait la différence. Il faut mesurer avec `perf stat` ou `getrusage()` (`ru_minflt`, `ru_majflt`) plutôt que supposer qu'un mapping est toujours plus rapide.

**Détail de `madvise` et `posix_fadvise`.** Le contrat n'est pas uniforme. Sur une VMA **anonyme privée**, `MADV_DONTNEED` retire les PTE et rend les pages au buddy allocator immédiatement ; la prochaine lecture réinstallera une page zéro. C'est une vraie libération, synchrone et visible dans `RSS`. Sur un **fichier mappé**, `MADV_DONTNEED` ne supprime pas les pages du page cache : il retire seulement les PTE du processus, ce qui baisse son RSS mais laisse la page disponible pour les autres processus et pour un remappage immédiat. `MADV_FREE` est plus subtil : le noyau marque la page comme paresseusement libérable (`PageLazyFree`). Tant qu'elle n'est pas récupérée, une lecture voit toujours l'ancienne valeur et une écriture annule simplement le marquage ; sous pression, elle peut disparaître et la prochaine lecture verra zéro. C'est adapté à un cache applicatif dont la perte est acceptable, dangereux pour une structure dont on attend la persistance.

`posix_fadvise(fd, off, len, POSIX_FADV_DONTNEED)` s'applique au fichier, pas à un mapping : il demande l'éviction des pages propres de la plage, sans invalider les PTE d'autres processus (le noyau les retirera si nécessaire). Pour un batch qui lit 50 Gio une seule fois, appeler `posix_fadvise` par blocs après traitement évite de remplacer le working set chaud des autres services par des pages qui ne seront jamais relues. En revanche, `MADV_WILLNEED` et `POSIX_FADV_WILLNEED` sont des indices de prélecture : ils déclenchent les I/O, mais ne garantissent ni que les pages resteront en cache, ni que l'I/O sera terminée avant l'appel suivant.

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

**Swap, de la PTE au disque.** Le sous-système swap découpe l'espace d'échange en pages indexées par un couple `(type, offset)` stocké directement dans la PTE du processus : la page n'est plus résidente, la PTE devient une entrée de swap non présente, et la page physique est libérée. La page reste aussi, transitoirement, dans un **swap cache** (une page du page cache adossée au swap) tant que des mappeurs la référencent ou qu'une I/O est en cours, ce qui permet un partage propre en cas de remappage rapide et explique le compteur `SwapCached` de `/proc/meminfo`. Au défaut suivant, le noyau relit la page depuis le swap (`swapin_readahead`), réinstalle la PTE et incrémente `pgmajfault`. Une page shmem suit exactement ce chemin : tmpfs est adossé au page cache et au swap, et son contenu peut donc finir sur disque. Sur une machine où le swap est un fichier ordinaire sur le même disque que les données, une pression mémoire se traduit en I/O aléatoires qui concurrencent les lectures applicatives : c'est souvent pire qu'un OOM contrôlé pour un service sensible.

Le paramètre `vm.swappiness` (0-200) ne décide pas « swapper ou ne pas swapper » ; il pondère le coût relatif du scan de l'anonyme par rapport au fichier dans le reclaim. Le noyau calcule une pression de scan pour chaque liste LRU : le fichier est scanné en priorité tant qu'il a des pages propres récupérables ; quand l'anonyme et le fichier sont tous deux sous pression, `swappiness` détermine combien l'anonyme est recyclé plutôt que le fichier. Même à `swappiness=0`, le reclaim peut swapper s'il ne reste rien d'autre, en particulier sous pression aiguë ou dans un cgroup dont le fichier est épuisé. À l'inverse, un `swappiness` élevé n'a aucun effet sans pression : le noyau ne swappe pas pour occuper le disque.

**Pas à pas d'un swap-out et d'un swap-in.** Le swap ne déplace pas le fichier : il déplace une **page anonyme ou shmem** vers un espace d'échange, en conservant la traduction dans la PTE. Voici la séquence exacte :

1. Le noyau choisit une page anonyme froide (sur `inactive_anon`) à évincer. Il alloue un emplacement dans l'espace de swap (un couple type+offset), puis écrit les 4 Kio vers le disque ou le pool zswap/zram.
2. Pendant l'écriture, la page reste en RAM dans le **swap cache** (`SwapCached` peut augmenter) ; les processus qui la mappent peuvent encore y accéder.
3. Une fois l'écriture terminée, la PTE du processus est remplacée par une entrée de swap non présente (elle contient le type et l'offset, plus les bits de protection). La page physique est libérée et peut servir à une autre allocation ; `memory.current` du cgroup baisse (hors swap), `memory.swap.current` augmente.
4. Si le processus accède plus tard à l'adresse, la MMU lève un défaut (la PTE n'est pas présente). Le noyau lit l'entrée de swap, lance une I/O de **swap-in** (souvent avec un readahead de swap), recharge la page en RAM, l'installe dans la PTE et relance l'instruction. C'est un **défaut majeur** : latence d'I/O et éventuellement de compression.
5. Si la page était encore dans le swap cache au moment du swap-in, le noyau peut la réutiliser sans I/O. C'est ce que reflète `SwapCached` : des pages déjà ramenées ou encore en cours d'écriture, qui ne sont pas perdues mais ne sont pas non plus de la RAM libre.

**Exemple chiffré : un cgroup à 100 Mio d'anonyme avec 50 Mio de RAM et 50 Mio de swap.** Si `memory.max=50M` et `memory.swap.max=50M`, le cgroup peut conserver 100 Mio d'anonyme vivant : une partie en RAM (≤ 50 Mio), le reste en swap (≤ 50 Mio). Si les 100 Mio sont touchées en boucle, le noyau passe son temps à faire swap-out/swap-in : `memory.current` reste collé à 50 Mio, `memory.swap.current` reste autour de 50 Mio, `pgmajfault` augmente, `memory.pressure` monte et la latence explose. Si `memory.swap.max=0`, la même charge déclenche l'OOM de cgroup dès que l'anonyme dépasse 50 Mio. C'est pourquoi `swap.max=0` « pour éviter le swap » n'est pas une protection universelle : cela rapproche l'OOM.

**Lire un relevé PSI pas à pas.** Reprenez l'exemple `some avg10=12.40 avg60=8.10 avg300=2.35` et `full avg10=3.10 avg60=1.20 avg300=0.30`. (1) `avg10 > avg60 > avg300` indique un épisode **récent** qui n'existait pas il y a cinq minutes : cherchez ce qui a changé (déploiement, batch, pic de trafic). (2) `full` non nul signifie que des tâches n'ont pas pu progresser du tout pendant ce temps ; ce n'est pas un simple ralentissement, c'est un blocage. (3) Pour savoir si la pression dure, relevez le `total` en microsecondes à deux instants et divisez la différence par la durée écoulée : `delta(total) / (durée_en_µs)` donne la fraction du temps où au moins une tâche a été retardée sur la fenêtre. (4) Comparez le PSI du nœud (`/proc/pressure/memory`) et celui du cgroup (`memory.pressure`) : une pression nulle dans le cgroup mais élevée sur le nœud signale un voisin bruyant ou une limite de nœud ; l'inverse signale que le cgroup lui-même est contraint (limite, swap, compaction). **Erreur fréquente** : citer `total` comme un pourcentage ou comme une valeur instantanée ; c'est un cumul depuis le démarrage. **Lien diagnostic** : le PSI monte souvent avant l'OOM et sans que `MemAvailable` soit bas, parce qu'il capture le temps d'attente dans le reclaim direct, la compaction ou les I/O de swap.

**zswap et zram changent la comptabilité.** zswap agit comme un cache compressé devant le disque de swap : les pages évincées sont compressées (zpool/zsmalloc) et stockées en RAM ; si le cache est plein, les pages les plus anciennes sont écrites sur le vrai swap. zram expose un block device compressé, sur lequel on monte un swap : les pages ne quittent jamais la RAM, mais sous forme compressée. Les deux réduisent fortement les I/O ; en contrepartie, la mémoire utilisée par le pool compressé est de la mémoire noyau, et elle peut être comptabilisée dans le cgroup propriétaire de la page (selon version et configuration) ou dans un compte distinct. Un OOM peut donc survenir alors que le « swap » affiche de l'espace libre : le pool zswap/zram est lui-même limité en RAM. Surveillez `zswapped`, `zswap` dans `memory.stat`, et les compteurs du module zram, pas seulement `SwapFree`.

**Swappiness et OOM** : avec ou sans swap, une allocation qui ne peut être satisfaite déclenche du reclaim direct puis, en dernier recours, l'OOM. En cgroup, `memory.max` et `memory.swap.max` déterminent le budget total ; si swap.max=0, le reclaim anonyme ne peut pas dépasser la limite et l'OOM cgroup survient plus tôt.

**PSI** (*Pressure Stall Information*, `/proc/pressure/memory`) : mesure le temps où les tâches sont retardées par un manque de mémoire (`some` : au moins une tâche ; `full` : toutes les tâches non inactives). C'est un indicateur clé de pression, complémentaire de l'occupation mémoire : un système avec 90 % de RAM occupée mais sans `full` élevé peut très bien fonctionner ; l'inverse (peu de RAM affichée mais `full` élevé) signale un vrai problème. Les cgroups exposent aussi `memory.pressure`.

```bash
cat /proc/pressure/memory
cat /sys/fs/cgroup/<path>/memory.pressure
cat /proc/pressure/io /proc/pressure/cpu
```

Voici une lecture commentée d'une sortie typique :

```text
some avg10=12.40 avg60=8.10 avg300=2.35 total=184320000
full avg10=3.10  avg60=1.20 avg300=0.30 total=41200000
```

`some avg10=12.40` signifie que, sur les 10 dernières secondes (moyenne exponentielle), 12,4 % du temps au moins une tâche a été retardée par un manque de mémoire ; `full avg10=3.10` signifie que pendant 3,1 % du temps, **toutes** les tâches non inactives étaient bloquées. `total` est un cumul en microsecondes depuis le démarrage : `184 320 000 µs` représentent environ 184 secondes cumulées où au moins une tâche a attendu, ce qui n'a de sens qu'en delta entre deux relevés. Un `full` à 3 % sur un nœud de production est déjà un signal sérieux, même si `MemAvailable` paraît confortable : le manque vient souvent du reclaim direct, de la compaction, d'une limite cgroup ou d'une I/O de swap, pas d'une absence totale de pages libres. À l'inverse, un `some` modéré avec `full=0` peut refléter un pic ponctuel absorbé. Les fenêtres 10/60/300 s servent à distinguer un incident soudain d'une dégradation chronique ; les seuils d'alerte doivent être posés sur l'évolution et corrélés avec la latence applicative, pas sur une valeur magique isolée.

**`drop_caches`** : écrire dans `/proc/sys/vm/drop_caches` (1 = page cache propre, 2 = slab récupérable, 3 = les deux) libère des caches pour un test ou une mesure. **À ne pas utiliser en production** : cela dégrade les performances, ne libère pas les pages sales, ne règle pas une pression réelle, et rend les mesures non représentatives. Pour évaluer un service avec un cache froid, préférez un test dédié ou `posix_fadvise(DONTNEED)` ciblé.

**Ce que `drop_caches` fait exactement.** Écrire `1` parcourt les superblocs et appelle `invalidate_mapping_pages()` sur le page cache : seules les pages propres, non mappées et non épinglées sont libérées. Les pages sales restent, les pages mappées restent, les pages de shmem ne sont pas concernées de la même façon (et peuvent avoir des mappeurs). Écrire `2` demande au slab de libérer ses objets récupérables (dentries, inodes, certains caches), pas les objets actifs. L'écriture `3` combine les deux. Conséquence contre-intuitive : sur un système avec beaucoup de `Dirty` ou de `mlock`, `drop_caches` rend très peu de mémoire et donne l'illusion que « le noyau refuse de libérer ». En production, il vide le cache chaud, provoque une salve de défauts majeurs et de lectures disque, et peut aggraver une tempête d'I/O. Pour un test de dimensionnement, partez d'une VM ou d'un conteneur neuf, ou utilisez `posix_fadvise(POSIX_FADV_DONTNEED)` sur les seuls fichiers du scénario.

## 2.4 TP 2 : `mmap`, page cache, `madvise` et pression

**Objectif** : comparer les comportements mémoire de `read` et `mmap`, observer le page cache, et voir l'effet du reclaim sous pression.

**Étape 1**. Créez un fichier de 1 Go sur un système de test (stockage assez rapide). Mesurez avec `/usr/bin/time -v` ou des compteurs de temps/faults :

- une lecture séquentielle par `read()` avec un buffer de 1 Mo réutilisé ;
- une lecture séquentielle par `mmap` + parcours, avec et sans `MAP_POPULATE` ;
- une lecture aléatoire de 100 000 pages par `pread()` puis par `mmap` (avec `madvise(MADV_RANDOM)`).

Notez `ru_minflt`, `ru_majflt`, temps et débit. Expliquez les différences.

**Étape 2**. Observez le page cache : `grep -E 'Cached|Dirty|Writeback' /proc/meminfo`, `/proc/<pid>/smaps_rollup` pour les mappings, `mincore()` pour la résidence. Écrivez 256 Mo via `write` puis via `mmap` : quelles pages sont sales, quand sont-elles écrites ? Utilisez `sync`/`fsync` et observez `Dirty`.

**Étape 3**. Sous pression mémoire (par exemple un cgroup de 512 Mo avec `memory.max`), lisez un fichier de 1 Go en boucle et observez `memory.current`, `memory.stat` (`file`, `anon`, `shmem`, `inactive_file`, `active_file`), `memory.events` et `memory.pressure`. Ajoutez `posix_fadvise(DONTNEED)` ou `madvise(MADV_DONTNEED)` et comparez le comportement.

**Étape 4**. Testez `MADV_FREE` sur un tableau anonyme : vérifiez que les pages peuvent disparaître sous pression (le contenu n'est plus garanti) et que l'effet n'est pas immédiat. Testez `MADV_PAGEOUT` sur un tableau anonyme avec swap activé (machine de test) : observez `VmSwap`, `SwapCached` et le coût.

**But de chaque étape et résultat à comprendre.**

- **Étape 1** : comparer `read` et `mmap` sur un fichier **d'abord chaud puis froid**. À chaud, les deux approches servent depuis le page cache ; `read` paie des copies et des syscalls, `mmap` paie des défauts mineurs (et éventuellement du fault-around). À froid (après `drop_caches` ou sur un fichier neuf), les deux paient des défauts majeurs, mais `read` lit par gros buffers et bénéficie du read-ahead, tandis qu'un `mmap` mal préparé peut multiplier les défauts si l'accès n'est pas séquentiel. Vous devez constater que le « gagnant » change selon le scénario et expliquer pourquoi avec `ru_minflt`/`ru_majflt`.
- **Étape 2** : visualiser que `write()` ne rend pas la donnée durable immédiatement. Après 256 Mio écrites, `Dirty` monte ; un `fsync` ou un `sync` le fait redescendre et `Writeback` passe par un pic. Avec `mmap MAP_SHARED`, les pages sont également sales dans le page cache ; `msync(MS_SYNC)` force leur écriture. Comprenez que la mémoire « utilisée » par les pages sales n'est pas libérable avant writeback, ce qui explique les blocages sous `memory.max`.
- **Étape 3** : observer le **reclaim ciblé par cgroup**. Un fichier de 1 Gio lu dans un cgroup de 512 Mio ne tient pas en cache : `memory.current` reste collé à la limite, `memory.stat` montre `file` élevé et `inactive_file`/`active_file` qui varient, `pgscan`/`pgsteal` augmentent et `memory.events` peut incrémenter `max` sans OOM. `posix_fadvise(DONTNEED)` ou `madvise(DONTNEED)` après traitement diminue le cache et réduit le scan, mais ne change pas la limite. Si le fichier est relu en boucle et que `workingset_refault` monte, le working set dépasse réellement le budget.
- **Étape 4** : comprendre la différence entre « libérer immédiatement » (`MADV_DONTNEED` sur anonyme privé), « libérer paresseusement » (`MADV_FREE`, contenu encore lisible jusqu'à ce que le noyau récupère, puis remis à zéro) et « forcer le swap » (`MADV_PAGEOUT`, coûteux, dépend du swap disponible). Après `MADV_FREE`, le RSS ne baisse pas tout de suite : c'est normal, le noyau marque les pages comme récupérables sans les reprendre tant qu'il n'a pas besoin de RAM. Après `MADV_PAGEOUT`, `VmSwap` et `SwapCached` doivent bouger si le swap est actif ; sinon l'appel échoue ou ne fait rien d'utile.

**Grille d'observation des résultats.** Consignez pour chaque scénario le temps, les défauts et l'état du cache, puis expliquez l'écart par le mécanisme plutôt que par un « c'est plus rapide » :

| Scénario | `ru_minflt` attendu | `ru_majflt` attendu | `Cached` / `Dirty` observés | Explication à savoir donner |
|---|---|---|---|---|
| `read` séquentiel, cache chaud | faible (copies, pas de défauts) | 0 | `Cached` déjà haut, `Dirty` stable | Copie noyau→utilisateur, pas d'I/O |
| `read` séquentiel, cache froid | faible | 0 (l'I/O est faite par le noyau dans le page cache) | `Cached` monte, `pgpgin` progresse | Readahead par blocs de 1 Mio ; `read()` ne crée pas de défaut majeur imputé au processus |
| `mmap` séquentiel, cache chaud | ≈ une par page ou moins (fault-around) | 0 | `Cached` déjà haut | Installation des PTE à la demande, pas de copie |
| `mmap` séquentiel, cache froid | ≈ une par page | élevé | `Cached` monte, `pgmajfault` progresse | Défauts majeurs au premier accès |
| Écriture 256 Mio puis `fsync` | 0 | 0 (hors métadonnées) | `Dirty` monte puis baisse, `Writeback` passe par un pic | Les pages sales ne sont libérables qu'après writeback |
| Lecture 1 Gio en boucle dans un cgroup 512 Mio | 0 | 0 avec `read()`, défauts avec `mmap` | `file`/`inactive_file` oscillent, `pgscan`/`pgsteal` montent | Working set > limite : reclaim continu, pas de fuite |

**Critères de réussite** : vous savez expliquer les défauts de page, le rôle du page cache et du writeback, et pourquoi `madvise`/`fadvise` sont des indices et non des ordres absolus.

### Programme complet prêt à copier

Ce programme compare `read()` séquentiel, `mmap()` séquentiel et des accès aléatoires `pread()`/`mmap()` sur un fichier existant. Il affiche le temps et un débit approximatif.

```c
#define _GNU_SOURCE
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <time.h>
#include <unistd.h>

static double now(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return ts.tv_sec + ts.tv_nsec * 1e-9;
}

static uint64_t next_rand(uint64_t *s) {
    *s = *s * 6364136223846793005ULL + 1;
    return *s >> 33;
}

int main(int argc, char **argv) {
    if (argc != 2) { fprintf(stderr, "usage: %s fichier\n", argv[0]); return 1; }
    int fd = open(argv[1], O_RDONLY);
    if (fd < 0) { perror("open"); return 1; }
    struct stat st;
    if (fstat(fd, &st) < 0) { perror("fstat"); return 1; }
    size_t sz = (size_t)st.st_size;
    if (sz == 0) { fprintf(stderr, "fichier vide\n"); return 1; }

    char *buf = malloc(1 << 20);
    if (!buf) { perror("malloc"); return 1; }
    double t0 = now();
    ssize_t n;
    while ((n = read(fd, buf, 1 << 20)) > 0) {}
    double t_read = now() - t0;
    printf("read seq      : %.3f s (%.1f Mo/s)\n", t_read, sz / 1048576.0 / t_read);

    t0 = now();
    char *m = mmap(NULL, sz, PROT_READ, MAP_PRIVATE, fd, 0);
    if (m == MAP_FAILED) { perror("mmap"); return 1; }
    volatile unsigned char sum = 0;
    for (size_t i = 0; i < sz; i += 4096) sum += m[i];
    double t_mmap = now() - t0;
    printf("mmap seq      : %.3f s (%.1f Mo/s) sum=%u\n", t_mmap, sz / 1048576.0 / t_mmap, sum);
    munmap(m, sz);

    size_t pages = (sz + 4095) / 4096;
    off_t *offs = malloc(pages * sizeof(*offs));
    if (!offs) { perror("malloc"); return 1; }
    for (size_t i = 0; i < pages; i++) offs[i] = (off_t)i * 4096;
    uint64_t seed = 1;
    for (size_t i = pages - 1; i > 0; i--) {
        size_t j = next_rand(&seed) % (i + 1);
        off_t tmp = offs[i]; offs[i] = offs[j]; offs[j] = tmp;
    }
    size_t k = pages < 100000 ? pages : 100000;

    t0 = now();
    for (size_t i = 0; i < k; i++) {
        if (pread(fd, buf, 4096, offs[i]) != 4096) break;
    }
    double t_pread = now() - t0;

    m = mmap(NULL, sz, PROT_READ, MAP_PRIVATE, fd, 0);
    madvise(m, sz, MADV_RANDOM);
    t0 = now();
    for (size_t i = 0; i < k; i++) sum += m[offs[i]];
    double t_mmap_rand = now() - t0;
    printf("pread alea    : %.3f s ; mmap alea : %.3f s (%zu pages) sum=%u\n",
           t_pread, t_mmap_rand, k, sum);

    munmap(m, sz);
    close(fd);
    free(offs);
    free(buf);
    return 0;
}
```

**Lecture pas à pas du programme de benchmark.**

1. `open(argv[1], O_RDONLY)` + `fstat()` récupèrent la taille `sz` du fichier. Le programme alloue un buffer de 1 Mio (`malloc(1 << 20)`) qui servira à la fois à `read()` et à `pread()` : ce sont des copies noyau→utilisateur, pas des allocations du fichier.
2. **Lecture séquentielle `read`** : `while ((n = read(fd, buf, 1 << 20)) > 0)` boucle par blocs de 1 Mio. Chaque appel lit dans le page cache (ou déclenche une I/O) puis copie 1 Mio dans `buf`. Le time et le débit sont mesurés avec `CLOCK_MONOTONIC`. Attendez-vous à des défauts majeurs au premier passage à froid, puis à des synchronisations mémoire à chaud.
3. **Lecture séquentielle `mmap`** : `mmap(NULL, sz, PROT_READ, MAP_PRIVATE, fd, 0)` crée une VMA sur tout le fichier. La boucle `for (i = 0; i < sz; i += 4096) sum += m[i];` lit un octet par page : chaque première lecture d'une page provoque un défaut (majeur si la page n'est pas en cache, mineur sinon). `volatile` empêche le compilateur de supprimer la boucle. `munmap(m, sz)` détruit le mapping et retire les PTE ; les pages restent dans le page cache (elles y étaient déjà).
4. **Préparation des accès aléatoires** : `pages = (sz + 4095) / 4096` calcule le nombre de pages ; `offs` contient un offset par page ; la boucle de Fisher-Yates avec `next_rand()` mélange ce tableau. Le benchmark ne fait pas un accès purement aléatoire sur tout le fichier si `pages > 100000` : `k` est plafonné à 100 000 pages (soit ~390 Mio) pour garder un temps raisonnable.
5. **`pread` aléatoire** : chaque `pread(fd, buf, 4096, offs[i])` est un appel système qui lit une page à un offset donné et la copie dans `buf`. Il n'y a pas de read-ahead séquentiel (mais le noyau peut quand même lire par blocs) et chaque page froide provoque une I/O.
6. **`mmap` aléatoire** : `madvise(m, sz, MADV_RANDOM)` dit au noyau d'arrêter le read-ahead agressif, puis la boucle `sum += m[offs[i]]` provoque un défaut par page visitée. Comparez `t_pread` et `t_mmap_rand` : `mmap` évite la copie mais paie des défauts de page et la gestion des PTE/TLB ; `pread` fait une copie mais contrôle l'I/O par appel système. Le résultat dépend fortement de la taille du fichier, de la chaleur du cache et du stockage.
7. Le programme ne mesure pas les défauts lui-même : utilisez `/usr/bin/time -v` (qui affiche `Minor page faults`, `Major page faults`, `Maximum resident set size`) ou `perf stat`. `sum` est imprimé pour empêcher l'élimination des accès, mais sa valeur n'a pas de signification métier.

Créez un fichier de test de 256 MiB, compilez et exécutez :

```bash
fallocate -l 256M /tmp/cache-test.bin
gcc -O2 -Wall -Wextra -o /tmp/mmap_bench /tmp/mmap_bench.c
/usr/bin/time -v /tmp/mmap_bench /tmp/cache-test.bin
sync
echo 3 | sudo tee /proc/sys/vm/drop_caches
/usr/bin/time -v /tmp/mmap_bench /tmp/cache-test.bin
```

La première exécution peut être favorisée par le cache déjà chaud ; après `drop_caches`, le `read` et le `mmap` paient les défauts de page. Regardez `Minor page faults`, `Major page faults` et `Maximum resident set size` dans la sortie de `/usr/bin/time`. Pour observer les compteurs du cgroup, lancez le benchmark dans un scope :

```bash
sudo systemd-run --scope --unit=bench-mmap -p MemoryMax=512M /tmp/mmap_bench /tmp/cache-test.bin
```

Puis lisez `file`, `anon`, `inactive_file`, `active_file` dans `memory.stat` pendant l'exécution. Nettoyez ensuite avec `rm -f /tmp/cache-test.bin`.

**Lecture pas à pas des commandes du TP.**

- `fallocate -l 256M /tmp/cache-test.bin` réserve 256 Mio de blocs sur le système de fichiers sans écrire de données utiles. En le lisant, le noyau lira des zéros (ou des blocs non initialisés selon le FS) et remplira le page cache : le fichier existe, mais son contenu n'est aucunement en RAM avant la lecture. Piège : `fallocate` peut échouer sur certains FS ; `dd if=/dev/zero of=... bs=1M count=256` est un repli plus lent mais universel.
- Première exécution de `/usr/bin/time -v /tmp/mmap_bench` : le fichier n'est pas encore en cache (ou partiellement). `Major page faults` peut être élevé, `Maximum resident set size` reste modéré car le programme ne mappe que le fichier (les pages du page cache ne sont pas toutes comptées dans le RSS du processus une fois le mapping défait). Lisez le temps de `read seq`, `mmap seq`, `pread alea` et `mmap alea`.
- `sync` force l'écriture des pages sales éventuelles (ici aucune, le fichier n'a pas été écrit), puis `echo 3 | sudo tee /proc/sys/vm/drop_caches` vide les caches **propre** (page cache + slab récupérable) sur une machine de test uniquement. C'est destructeur pour les performances de tous les services de la machine : sur un serveur partagé, ne le faites pas ; utilisez un fichier neuf ou `posix_fadvise(DONTNEED)` ciblé.
- Deuxième exécution : vous devez voir les défauts majeurs augmenter et les temps se dégrader, surtout pour `mmap` aléatoire et `read` séquentiel à froid. L'écart entre les deux passes mesure le coût du cache et du read-ahead.
- `systemd-run --scope ... -p MemoryMax=512M` exécute le benchmark dans un cgroup limité à 512 Mio (sans swap ou avec le swap par défaut du parent). Pendant l'exécution, `memory.current` suit la limite, `file` monte puis est évincé par le reclaim, `inactive_file`/`active_file` montrent les pages candidates ; si le fichier de 256 Mio tient, il n'y a pas de pression ; avec un fichier plus gros que la limite, observez `pgscan`/`pgsteal` dans `memory.stat` et `memory.pressure`. Piège : le scope systemd peut hériter de limites du parent `user.slice`/`system.slice` ; vérifiez le chemin dans `/proc/self/cgroup` du processus.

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

1. Parce que `mmap` crée seulement un mapping virtuel :
    - Les pages sont lues à la demande lors des défauts de page (sauf `MAP_POPULATE`, et encore, sans garantie de non-éviction ultérieure).

2. `write` copie les données dans le page cache et marque les pages sales :
    - `fsync` force leur écriture et la mise à jour des métadonnées (selon le FS), garantissant la persistance.

3. Parce que shmem/tmpfs utilise le page cache et est éligible au swap sous pression :
    - Un secret en `/dev/shm` peut finir sur le disque de swap, ce qui impose de le chiffrer ou d'utiliser des mécanismes dédiés (`mlock`, `memfd_secret`, swap chiffré).

4. `MADV_DONTNEED` sur anon privé libère immédiatement les pages (contenu perdu, remis à zéro) :
    - Sur fichier, il réduit la résidence sans supprimer le page cache
    - `MADV_FREE` marque les pages anonymes libérables paresseusement (contenu non garanti après pression)
    - `posix_fadvise(DONTNEED)` libère le cache d'un fichier après usage (indice, pas garanti).

5. Parce qu'il détruit les caches utiles, ne libère pas les pages sales, fausse les mesures de performance, peut créer des pics et n'adresse pas la cause de la pression mémoire.


> **À retenir**
> - **Page cache = vitesse, pas gaspillage** ; il est récupérable, mais les pages sales et le writeback ont un coût.
> - **`mmap` échange des copies contre des défauts de page** ; choisissez selon le motif d'accès et mesurez.
> - **`madvise`/`fadvise` sont des indices** ; ne bouclez pas sur des opérations coûteuses dans le hot path.
> - **PSI, `memory.current` et `memory.stat`** racontent la pression mieux que le seul `free`.
<!-- DETAIL:FIN -->
