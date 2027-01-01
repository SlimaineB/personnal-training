# Module 2 — Page cache, mmap, writeback et swap

> [← Module 1](02-module-1-modele-memoire.md) · [Index](README.md) · [Module 3 →](04-module-3-allocateurs-fragmentation.md)

## 📖 Leçon du jour

Tu vas apprendre ce que devient un fichier quand on le lit : il passe dans le **page cache**, y reste tant que c'est utile, peut devenir **sale**, être écrit par le **writeback**, puis être **évincé** sous pression. Tu sauras choisir entre `read`/`write`, `mmap`, `O_DIRECT` et `io_uring`, et lire les compteurs qui le confirment.

**Durée** : 4 h · **TP associé** : TP 2 (`mmap` vs `read`, page cache, `madvise` et pression).

---

## 📚 L'analogie du prof : le bureau et la bibliothèque

Imagine que tu travailles dans un bureau avec une **bibliothèque** (le disque) et un **bureau** (la RAM).

- Pour **lire un livre** (`read`), tu vas à la bibliothèque, tu photocopies les pages qui t'intéressent, tu reviens à ton bureau et tu les lis. La photocopie coûte du temps et du papier (la **copie noyau → utilisateur**), mais le livre original est conservé.
- Pour **consulter un livre sur place** (`mmap`), tu apportes le livre directement sur ton bureau : pas de photocopie, tu tournes les pages (les **page faults**). Si une page manque, tu retournes chercher l'original (défaut majeur). Si tu écris dans la marge (`MAP_SHARED`), la modification est dans le livre ; si tu écris sur un calque (`MAP_PRIVATE`), le livre n'est pas modifié.
- Le bibliothécaire (le noyau) garde les livres consultés **sur des tables** près de la porte : c'est le **page cache**. Une table propre (page **clean**) peut être libérée immédiatement ; une table sur laquelle on a écrit (page **dirty**) doit d'abord être recopiée dans la bibliothèque par le service de relecture (**writeback**).
- Si les tables manquent de place, le bibliothécaire évince d'abord les livres propres, puis renvoie au sous-sol (**swap**) les notes personnelles peu utilisées — mais ces allers-retours coûtent cher.

---

## 2.1 Le cycle de vie d'une page de fichier

Chaque fichier ouvert possède un `address_space` dont l'index (une xarray) associe un numéro de page de fichier à un **folio** résidant en RAM. Une lecture `read()` copie depuis ce folio vers le buffer utilisateur ; une lecture `mmap` mappe directement le folio dans les tables de pages du processus.

### Les sept états d'une page

```mermaid
stateDiagram-v2
    [*] --> Absente: fichier non lu
    Absente --> Propre: read / mmap + I/O<br/>(pgmajfault, pgpgin)
    Propre --> Chaude: nouvel accès<br/>(promue active)
    Chaude --> Propre: refroidissement<br/>(déclassée inactive)
    Propre --> Sale: write() ou mmap MAP_SHARED<br/>(Dirty augmente)
    Sale --> Writeback: dirty_ratio atteint<br/>ou fsync/msync
    Writeback --> Propre: I/O terminée<br/>(pgpgout)
    Propre --> Absente: reclaim / éviction<br/>(pgsteal, sans I/O)
    Sale --> Absente: reclaim après writeback
    Absente --> Absente: défaut majeur au prochain accès<br/>(workingset_refault)
```

### Étape par étape, avec les compteurs

| Étape | Ce qui déclenche le passage | Ce que tu observes | Piège d'interprétation |
|---|---|---|---|
| 1 | Lecture d'une page absente | `pgmajfault`, `pgpgin` augmentent ; `Cached` monte | une lecture à froid n'est pas une fuite : c'est du cache |
| 2 | Nouvel accès à la page déjà en cache | `minflt` pour `mmap` ; pas de `pgpgin` | `Cached` élevé est sain tant que `MemAvailable` reste confortable |
| 3 | `write()` ou écriture `MAP_SHARED` | `Dirty`/`nr_dirty` montent ; `Cached` ne change pas | `write()` a rendu avant l'écriture disque : ce n'est pas encore durable |
| 4 | Dépassement de `dirty_background_ratio` ou `fsync`/`msync` | `Writeback` monte ; les flushers écrivent | `Dirty` haut avec `Writeback` bas = disque trop lent |
| 5 | Fin de l'I/O | `Dirty` et `Writeback` redescendent ; `pgpgout` augmente | une page propre reste en cache : elle n'est pas libérée tout de suite |
| 6 | Pression mémoire ou `posix_fadvise(DONTNEED)` | `pgscan`/`pgsteal` augmentent ; `Cached` baisse | une page mappée peut rester résidente jusqu'à ce que le processus la libère |
| 7 | Nouvel accès après éviction | nouveau défaut majeur ; `workingset_refault` si la page était récemment utilisée | beaucoup de refaults = working set plus grand que la mémoire disponible |

📐 **[Schéma : cycle de vie d'une page de fichier et chemins read/mmap](diagrams/page-cache-mmap.svg)**

### Read-ahead : le noyau lit avant toi

Le readahead ne lit pas une page isolée : le noyau détecte un motif séquentiel, agrandit une fenêtre (souvent jusqu'à 128 Kio ou plus selon le fichier et le périphérique) et soumet les lectures en un seul lot. Un accès aléatoire déclaré (`MADV_RANDOM`, `POSIX_FADV_RANDOM`) coupe cette anticipation, ce qui évite de lire et de facturer en cache des pages inutiles. C'est pour cela qu'un `read()` séquentiel froid ne génère presque pas de défauts majeurs **imputés au processus** : l'I/O est faite par le noyau dans le page cache, pas par une faute du processus.

### Dirty et writeback : le contrat de durabilité

- `write()` rend la main dès que les octets sont dans le **page cache** (sauf `O_SYNC`/`O_DIRECT`/`fsync`). La donnée n'est **pas encore** sur disque.
- Les threads **flusher** écrivent périodiquement les pages sales. Deux seuils (en % de la RAM du nœud, ou remplacés par les variantes en octets) :
  - `vm.dirty_background_ratio` (souvent 10 %) : au-delà, le writeback asynchrone démarre ;
  - `vm.dirty_ratio` (souvent 20 %) : au-delà, les processus écrivains sont **ralentis/bloqués** dans `balance_dirty_pages()` jusqu'à ce que le stockage rattrape.
- `dirty_expire_centisecs` (souvent 3000 = 30 s) : âge au-delà duquel une page sale devient éligible à l'écriture ; `dirty_writeback_centisecs` (souvent 500 = 5 s) : période de réveil des flushers.
- `fsync()` / `fdatasync()` / `msync(MS_SYNC)` forcent l'écriture et attendent la fin.

> ⚠️ **Piège** : un disque lent avec un débit d'écriture élevé sature le writeback. Le noyau bloque alors les écrivains, `Dirty` reste haut, `Writeback` stagne ou sature, la latence des `write()` explose, et le reclaim peut échouer à évincer des pages sales. Ce n'est pas une « fuite mémoire » : c'est un problème d'I/O qui se manifeste dans la mémoire.

**Vérifier** :

```bash
grep -E 'Dirty|Writeback|Cached|Shmem|MemAvailable' /proc/meminfo
sysctl vm.dirty_ratio vm.dirty_background_ratio vm.dirty_expire_centisecs vm.dirty_writeback_centisecs
grep -E 'nr_dirty|nr_writeback|pgpgout|pgscan|pgsteal' /proc/vmstat
```

---

## 2.2 `read`/`write`, `mmap`, `O_DIRECT`, `io_uring`

| Approche | Coût | Avantages | Inconvénients | Bon usage |
|---|---|---|---|---|
| `read`/`write` | copie noyau ↔ utilisateur, appels système | simple, sûr, compatible | copies, pas de contrôle fin de l'I/O | usage général, fichiers moyens |
| `mmap` fichier | défauts de page, TLB, pas de copie | accès direct, partage entre processus, code simple pour grands fichiers | défauts, `SIGBUS` si fichier tronqué, cache récupérable, `msync` pour la persistance | accès aléatoires/répétés, bibliothèques, gros volumes lus en place |
| `O_DIRECT` | I/O directe, alignements stricts (512/4K) | évite le page cache, contrôle de la persistance | pas de cache, complexité, perf variable | bases de données avec leur propre cache |
| `io_uring` | soumission/complétion asynchrones | nombreuses I/O sans threads, polling possible | complexité, version noyau, sécurité (`io_uring_disabled`) | serveurs I/O intensifs, fichiers asynchrones |
| `splice`/`sendfile` | zéro copie fichier ↔ socket | très efficace pour proxys/fichiers | cas d'usage spécifiques | `nginx`, envoi de fichiers |

### `mmap` en détail

- `MAP_SHARED` : les écritures sont visibles par les autres mappeurs et (à terme) dans le fichier. `msync(MS_SYNC)` force l'écriture.
- `MAP_PRIVATE` : les écritures restent privées (COW) et ne sont **jamais** écrites dans le fichier.
- `MAP_POPULATE` : précharge les pages au moment du `mmap` (le coût des défauts est déplacé au début, pas supprimé).
- `MAP_LOCKED` / `mlock` : empêche le swap, mais pas le reclaim d'une page de fichier propre… et augmente `unevictable`.
- **`SIGBUS`** : si le fichier est tronqué après le mapping ou si une I/O échoue, l'accès à la page hors limites envoie `SIGBUS` (pas `SIGSEGV`). Un `mmap` de fichier ne protège pas contre les modifications externes de taille.

**Exemple chiffré : 1 Gio lu une fois vs 1 Gio relu 100 fois** :

- lecture unique séquentielle : `read()` et `mmap` sont proches (le coût dominant est l'I/O + le readahead) ;
- relecture aléatoire répétée sur pages chaudes : `mmap` évite les copies et peut être nettement plus rapide ;
- si le fichier dépasse la RAM disponible : `mmap` génère des défauts majeurs à chaque éviction, alors que `read()` avec un buffer réutilisable garde un working set maîtrisé. Dans un cgroup, le page cache du `mmap` reste facturé au cgroup et chassé sous `memory.max`.

### `madvise`, `posix_fadvise` : des indices, pas des ordres

| Appel | Effet | Attention |
|---|---|---|
| `madvise(MADV_WILLNEED)` | préchargement asynchrone | peut lancer trop d'I/O |
| `madvise(MADV_SEQUENTIAL)` / `MADV_RANDOM` | ajuste le readahead | `RANDOM` peut dégrader les accès séquentiels |
| `madvise(MADV_DONTNEED)` | libère les pages d'une plage (anon : contenu perdu, remis à zéro au prochain accès ; fichier : simple éviction du cache) | sur anon, **détruit les données** ; ne pas confondre avec `MADV_FREE` |
| `madvise(MADV_FREE)` | marque l'anon libérable paresseusement | la page peut rester résidente jusqu'à pression ; contenu indéfini |
| `madvise(MADV_PAGEOUT)` | demande d'écrire en swap | nécessite du swap ; coûteux ; pas une boucle chaude |
| `madvise(MADV_HUGEPAGE)` / `MADV_NOHUGEPAGE` | active/désactive THP sur la VMA | voir module 3 |
| `madvise(MADV_DONTDUMP)` | exclut une VMA des core dumps | voir module 6 (secrets) |
| `posix_fadvise(fd, …, POSIX_FADV_DONTNEED)` | suggère d'évincer les pages du fichier hors de la plage | n'évince pas les pages encore mappées/sales |
| `posix_fadvise(fd, …, POSIX_FADV_WILLNEED)` | prélecture | idem `madvise` |

---

## 2.3 Swap, zswap, zram et pression

### Comment fonctionne le swap, de la PTE au disque

1. Le noyau choisit une page anonyme ou shmem froide (sur `inactive_anon`) à évincer. Il alloue un emplacement dans l'espace de swap (un couple type + offset).
2. Pendant l'écriture, la page reste en RAM dans le **swap cache** (`SwapCached` peut augmenter) : les processus qui la mappent peuvent encore y accéder.
3. Une fois l'écriture terminée, la PTE devient une **entrée de swap non présente** (type + offset + protections). La page physique est libérée : `memory.current` du cgroup baisse (hors swap), `memory.swap.current` augmente.
4. Au prochain accès, la MMU lève un défaut : le noyau lit l'entrée de swap, lance une I/O de **swap-in**, recharge la page en RAM, réinstalle la PTE. C'est un **défaut majeur**.
5. Si la page était encore dans le swap cache, le noyau la réutilise sans I/O.

**Le swap n'est pas un endroit magique** : c'est un disque (ou un fichier) souvent partagé avec les données applicatives. Sur une machine où le swap est un fichier sur le même disque que la base de données, une pression mémoire génère des I/O aléatoires qui concurrencent les lectures applicatives.

### `swappiness` : ce n'est pas un interrupteur

`vm.swappiness` (0–200, défaut souvent 60) pondère le coût relatif du scan de l'anonyme par rapport au fichier dans le reclaim.

- **Ce n'est pas « swapper ou ne pas swapper »** : même à `swappiness=0`, le noyau peut swapper s'il ne reste rien d'autre à récupérer, en particulier sous pression aiguë ou dans un cgroup dont le cache fichier est épuisé.
- Un `swappiness` élevé n'a **aucun effet** sans pression : le noyau ne swappe pas « pour occuper le disque ».

### zswap et zram

| Mécanisme | Principe | Où vit la donnée | Comptabilité / surveillance |
|---|---|---|---|
| **swap disque** | pages écrites sur disque/fichier | disque | `SwapFree`, I/O, latence |
| **zswap** | cache compressé **devant** le swap disque | RAM (zpool/zsmalloc) + disque si débordement | `zswapped`/`zswap` dans `memory.stat` selon version, `pool_total_size` |
| **zram** | block device compressé en RAM servant de swap | RAM uniquement, compressée | mémoire noyau du module zram, `mm_stat` |

**Conséquence contre-intuitive** : un OOM peut survenir alors que le « swap » affiche de l'espace libre, si le pool zswap/zram est lui-même plein ou limité par la RAM. Surveillez les compteurs du pool, pas seulement `SwapFree`.

### Exemple chiffré : 100 Mio d'anonyme, 50 Mio de RAM, 50 Mio de swap

Un cgroup avec `memory.max=50M` et `memory.swap.max=50M` peut garder **100 Mio d'anonyme vivant** : ≤ 50 Mio en RAM, le reste en swap. Si les 100 Mio sont parcourues en boucle :

- `memory.current` reste collé à 50 Mio ;
- `memory.swap.current` tourne autour de 50 Mio ;
- `pgmajfault` grimpe ;
- `memory.pressure` monte ;
- la latence explose (thrashing : le cgroup passe son temps à swapper et recharger).

Avec `memory.swap.max=0`, la même charge déclenche un **OOM de cgroup** dès que l'anonyme dépasse 50 Mio. C'est pourquoi `swap.max=0` « pour éviter le swap » n'est pas une protection universelle : cela rapproche l'OOM.

### PSI : lire la pression, pas seulement l'occupation

```text
some avg10=12.40 avg60=8.10 avg300=2.35 total=184320000
full avg10=3.10  avg60=1.20 avg300=0.30 total=41200000
```

**Lecture pas à pas** :

1. `avg10 > avg60 > avg300` → épisode **récent** qui n'existait pas il y a cinq minutes : cherche ce qui a changé (déploiement, batch, pic de trafic).
2. `full` non nul → des tâches n'ont **pas pu progresser** pendant ce temps. Ce n'est pas un simple ralentissement, c'est un blocage.
3. Pour la durée : relève `total` (en µs) à deux instants et divise la différence par la durée écoulée en µs. Tu obtiens la fraction du temps concernée.
4. Compare le PSI **du nœud** (`/proc/pressure/memory`) et celui **du cgroup** (`memory.pressure`) :
   - cgroup `full=0` mais nœud `full` élevé → voisin bruyant ou limite de nœud ;
   - cgroup `full` élevé → le cgroup lui-même est contraint (limite, swap, compaction).

> ⚠️ **Piège** : `total` est un **cumul depuis le démarrage**. Ne le lis jamais comme un pourcentage instantané : prends un delta.

### `drop_caches` : à ne jamais utiliser en production

```bash
sync; echo 1 > /proc/sys/vm/drop_caches   # 1 = cache propre, 2 = slab récupérable, 3 = les deux
```

Ce que cela fait **réellement** : `1` parcourt les superblocs et appelle `invalidate_mapping_pages()` sur le page cache. Seules les pages **propres, non mappées et non épinglées** sont libérées. Les pages sales restent, les pages mappées restent, le shmem n'est pas concerné de la même façon. `2` demande au slab de libérer ses objets récupérables (dentries, inodes), pas les objets actifs.

Pourquoi c'est un mauvais outil :

- cela **vide le cache chaud** et provoque une salve de défauts majeurs et de lectures disque ;
- cela ne règle pas une pression réelle (l'anonyme n'est pas libéré) ;
- cela **fausse les mesures** : un service mesuré après `drop_caches` n'a plus rien en cache ;
- en production, cela peut aggraver une tempête d'I/O.

**Alternative pour un test** : VM ou conteneur neuf, ou `posix_fadvise(POSIX_FADV_DONTNEED)` ciblé sur les fichiers du scénario.

---

## 2.4 TP 2 — `mmap`, page cache, `madvise` et pression

**Objectif** : comparer `read` et `mmap`, observer `Dirty`/`Writeback`, provoquer un reclaim dans un cgroup et mesurer l'effet de `madvise`/`posix_fadvise`.

### Scénarios et observations attendues

| Scénario | `ru_minflt` attendu | `ru_majflt` attendu | `Cached` / `Dirty` observés | Explication à savoir donner |
|---|---|---|---|---|
| `read` séquentiel, cache chaud | faible | 0 | `Cached` déjà haut, `Dirty` stable | copie noyau → utilisateur, pas d'I/O |
| `read` séquentiel, cache froid | faible | 0 (I/O faite par le noyau dans le cache) | `Cached` monte, `pgpgin` progresse | readahead par blocs de 1 Mio |
| `mmap` séquentiel, cache chaud | ≈ 1 par page ou moins | 0 | `Cached` déjà haut | installation des PTE, pas de copie |
| `mmap` séquentiel, cache froid | ≈ 1 par page | élevé | `Cached` monte, `pgmajfault` progresse | défauts majeurs au premier accès |
| écriture 256 Mio puis `fsync` | 0 | 0 (hors métadonnées) | `Dirty` monte puis baisse, `Writeback` passe par un pic | les pages sales ne sont libérables qu'après writeback |
| lecture 1 Gio en boucle dans un cgroup de 512 Mio | 0 | 0 avec `read()`, défauts avec `mmap` | `file`/`inactive_file` oscillent, `pgscan`/`pgsteal` montent | working set > limite : reclaim continu, pas de fuite |

### Expérience guidée

```bash
# 1. cgroup de test (à adapter à votre hiérarchie / droits)
sudo mkdir -p /sys/fs/cgroup/demo-m2
echo "+memory" | sudo tee /sys/fs/cgroup/cgroup.subtree_control >/dev/null
echo 512M | sudo tee /sys/fs/cgroup/demo-m2/memory.max
echo 0    | sudo tee /sys/fs/cgroup/demo-m2/memory.swap.max

# 2. lancer un programme qui lit 1 Gio en boucle (read ou mmap)
#    puis déplacer son PID dans le cgroup
echo <PID> | sudo tee /sys/fs/cgroup/demo-m2/cgroup.procs

# 3. observer
cat /sys/fs/cgroup/demo-m2/memory.current
grep -E 'file|inactive_file|file_dirty|workingset_refault' /sys/fs/cgroup/demo-m2/memory.stat
cat /sys/fs/cgroup/demo-m2/memory.events
grep -E 'pgscan|pgsteal|pgmajfault' /proc/vmstat
```

**Nettoyage** : arrête le programme, puis `sudo rmdir /sys/fs/cgroup/demo-m2`. N'oublie pas `memory.swap.max` : sans lui, le cgroup hérite du comportement du parent.

### Pièges et dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `mmap` plus lent que `read` | défauts de page, accès aléatoire non préchargé | `MAP_POPULATE`, `madvise(WILLNEED/RANDOM/SEQUENTIAL)`, comparer sur données chaudes |
| `SIGBUS` sur `mmap` | fichier tronqué ou I/O échouée | ne pas tronquer un fichier mappé, gérer `SIGBUS`, utiliser `read` |
| `Dirty` élevé en continu | débit d'écriture > capacité de writeback | réduire le débit, ajuster les ratios, surveiller le stockage |
| `madvise(DONTNEED)` sans effet visible | pages encore mappées/référencées, mauvaise granularité | vérifier l'alignement et la plage, `mincore`, mesurer après |
| `MADV_PAGEOUT` échoue | pas de swap, pages non éligibles | vérifier `SwapTotal` et le type de mapping ; ne pas forcer en boucle |
| Pression mémoire sans OOM | reclaim ralentit sans tuer | lire PSI (`some`/`full`), `memory.high`, réduire la charge ou la limite |

---

## 🧠 Vérifiez votre compréhension

1. Pourquoi `Cached` peut-il être très élevé sans problème ?
2. Un `write()` a rendu la main : la donnée est-elle sur disque ? Que faut-il pour le garantir ?
3. Pourquoi `mmap` d'un fichier peut-il être dangereux si le fichier est tronqué ?
4. Pourquoi `swappiness=0` ne désactive-t-il pas totalement le swap ?
5. Pourquoi `drop_caches` ne règle-t-il pas une pression mémoire réelle ?

<details><summary>Réponses</summary>

1. Parce que le page cache est récupérable : une page propre peut être évincée sans I/O dès qu'il faut de la RAM. `Cached` élevé signifie que le système « se souvient » des fichiers lus, ce qui accélère les accès suivants. Le danger vient de `MemAvailable` bas, de pages sales bloquées ou de shmem non swappable.
2. Non : `write()` copie dans le page cache et marque la page sale. Pour garantir la durabilité, il faut `fsync()`/`fdatasync()` (ou `O_SYNC`/`O_DIRECT` selon le cas).
3. Parce qu'un accès à une page au-delà de la nouvelle taille du fichier provoque `SIGBUS` (et non `SIGSEGV`). Il faut gérer ce signal ou ne pas tronquer un fichier mappé.
4. Parce que `swappiness` ne fait que pondérer la préférence relative entre anonyme et fichier ; sous pression aiguë, s'il ne reste que de l'anonyme, le noyau swappe quand même (sinon OOM).
5. Parce qu'il ne libère que des pages propres non mappées et du slab récupérable : ni l'anonyme, ni les pages sales, ni les pages mappées. Il vide le cache chaud, dégrade les performances et fausse les mesures.
</details>

---

## ✅ Ce que tu sais faire à la fin du module 2

- [x] Décrire le cycle de vie d'une page de fichier et citer les compteurs associés.
- [x] Choisir entre `read`/`write`, `mmap`, `O_DIRECT`, `io_uring` selon le cas.
- [x] Expliquer `Dirty`, `Writeback`, le writeback et le rôle de `fsync`.
- [x] Utiliser `madvise`/`posix_fadvise` à bon escient et connaître leurs limites.
- [x] Expliquer swap, swap cache, `swappiness`, zswap/zram et lire la PSI.
- [x] Réaliser le TP 2 et distinguer cache sain, pression réelle et fuite.

> **À retenir** : le page cache n'est pas « de la mémoire gaspillée », c'est de la mémoire **prêtée** aux fichiers. Le problème n'est jamais `Cached` seul : c'est la combinaison `file_dirty`, `shmem`, `unevictable`, `MemAvailable` et **PSI**.

---

> [← Module 1](02-module-1-modele-memoire.md) · [Index](README.md) · [Module 3 →](04-module-3-allocateurs-fragmentation.md)
