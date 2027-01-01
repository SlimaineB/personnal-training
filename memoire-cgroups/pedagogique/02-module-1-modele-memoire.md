# Module 1 — Modèle mémoire Linux et comptabilité

> [← Chapitre 0](01-preliminaires.md) · [Index](README.md) · [Module 2 →](03-module-2-page-cache-mmap.md)

## 📖 Leçon du jour

Tu vas apprendre à **attribuer** la mémoire : d'où vient une page, qui la paie, qui la voit, et que signifie vraiment un chiffre affiché par `ps`, `free` ou `smaps`. À la fin, tu sauras répondre sans hésiter à : « ce processus consomme-t-il 1 Gio, ou seulement 200 Mio ? »

**Durée** : 4 h · **TP associé** : TP 1 (attribuer la mémoire d'un processus et suivre ses défauts de page).

---

## 🏨 L'analogie du prof : la chambre d'hôtel partagée

Trois amis (trois processus) descendent dans le même hôtel. Ils utilisent tous la **même salle de sport** (une bibliothèque partagée `libc.so`, 100 Mio de pages résidentes) et chacun a sa **chambre privée** (50 Mio de tas anonyme pour l'ami A, 0 pour B et C).

- Si tu demandes à chaque ami « combien de mètres carrés occupes-tu ? », A répond « 150 » (il compte la salle de sport), B et C répondent « 100 » chacun. Total : **350 m²**… alors que l'hôtel n'a que **150 m²** concernés. C'est le **RSS**.
- Si tu répartis la salle de sport équitablement (100/3 chacun), tu obtiens 83 + 33 + 33 = **150 m²**. C'est le **PSS**.
- Si tu demandes « que puis-je libérer si cet ami part ? », A libère 50, B et C libèrent 0. C'est l'**USS**.

Et la **facture de l'hôtel** (le `memory.current` du cgroup) ne compte la salle de sport **qu'une fois**, et la facture au groupe qui l'a fait construire. C'est toute la subtilité du cours.

---

## 1.1 De l'adresse virtuelle à la page physique

Chaque processus possède un espace virtuel découpé en **VMA**. `cat /proc/<pid>/maps` les montre ; `smaps` et `smaps_rollup` ajoutent les statistiques par VMA. Une adresse virtuelle n'a pas de page physique tant qu'elle n'est pas touchée : c'est **l'allocation paresseuse** (*lazy allocation*).

### Les six raisons d'un page fault

| Situation | Ce que fait le noyau | Type de défaut |
|---|---|---|
| Page anonyme jamais écrite, lue | mappe la **page zéro partagée** en lecture seule | mineur (pas d'allocation privée) |
| Page anonyme écrite pour la première fois | alloue une page de 4 Kio, la met à zéro, installe la PTE | mineur |
| Page de fichier absente du cache | lit depuis le stockage, remplit le page cache, installe la PTE | **majeur** |
| Page de fichier déjà en cache | installe la PTE | mineur |
| Écriture sur page COW partagée | alloue une nouvelle page, copie 4 Kio, met à jour la PTE | mineur (COW) |
| Page en swap | la relit depuis le swap, réinstalle la PTE | **majeur** |

**Sous le capot** : le processeur lève `#PF` ; `do_page_fault()` prend `mmap_lock` en lecture, cherche la VMA (`find_vma()`), vérifie la protection, puis appelle `handle_mm_fault()`. Selon le cas : `do_anonymous_page()`, `filemap_fault()` (avec readahead), `do_wp_page()` (COW). Un défaut **mineur** s'arrête là : la page est déjà en RAM, seule la traduction manquait. Un défaut **majeur** doit d'abord soumettre une I/O : d'où un coût de l'ordre de la milliseconde sur disque contre quelques microsecondes pour un défaut mineur.

**Le TLB** cache les traductions récentes. Toute modification de PTE (COW, swap, `munmap`) impose un **TLB shootdown** sur les cœurs qui partagent le `mm`. C'est pourquoi libérer des milliers de petits mappings peut coûter cher en CPU, même si la RAM est rendue.

📐 **[Schéma : de l'adresse virtuelle à la page physique](diagrams/memoire-virtuelle.svg)**

### COW, le partage qui devient privé

`fork()` copie les tables de pages en pointant les deux processus vers les mêmes pages, retire le bit d'écriture et incrémente le compteur de références. Au premier accès en écriture, `do_wp_page()` :

1. vérifie `page_count > 1` ;
2. alloue une nouvelle page ;
3. copie 4 Kio ;
4. met à jour la PTE du fautif et décrémente l'ancienne page.

**Exemple chiffré** : un serveur Python de 500 Mio de tas fait un `fork()` pour lancer un worker. Juste après, la RAM totale reste 500 Mio (partagés en COW). Si le worker écrit 100 Mio (tas, compteurs, buffers), le coût monte à 600 Mio : 500 partagés + 100 privés. S'il écrit partout, il peut atteindre 1 000 Mio. Dans un cgroup à 700 Mio, c'est l'OOM assuré — même si le processus père n'a « que » 500 Mio.

### Ordres de grandeur à connaître

| Objet | Taille | Remarque |
|---|---:|---|
| Page de base | 4 Kio | 64 lignes de cache de 64 octets |
| Entrée de table de pages | 8 octets | 512 entrées par table de 4 Kio |
| `struct page` / métadonnées | ≈ 60 octets par page | ≈ 1,6 % de la RAM (≈ 1 Gio sur 64 Gio) |
| Tables PTE d'un mapping linéaire | ≈ 2 Mio par Gio | ≈ 0,2 % ; davantage si mappings dispersés |
| Pile noyau par thread | ≈ 16 Kio | comptée dans `KernelStack` |
| THP | 2 Mio | 512 pages ; hugetlb 2 Mio ou 1 Gio |

---

## 1.2 Lire la mémoire d'un processus

### `Rss`, `Pss`, `Private`, `Shared` : le mode d'emploi

```bash
grep -E 'VmRSS|RssAnon|RssFile|RssShmem|VmSize|VmSwap|Threads' /proc/<pid>/status
cat /proc/<pid>/smaps_rollup
```

Extrait typique de `smaps_rollup` :

```text
Rss:               524288 kB
Pss:               262144 kB
Shared_Clean:      131072 kB
Shared_Dirty:      131072 kB
Private_Clean:      65536 kB
Private_Dirty:     196608 kB
Anonymous:         262144 kB
Shmem:              32768 kB
Swap:               16384 kB
Locked:             16384 kB
```

| Champ | Ce qu'il compte | Piège |
|---|---|---|
| `Rss` | pages résidentes mappées, **partage inclus** | additionner les RSS surestime la RAM |
| `Pss` | partage divisé par le nombre de mappeurs | `Pss` peut varier quand un autre processus meurt |
| `Private_Clean` / `Private_Dirty` | pages privées propres / sales | `Private_Dirty` n'est pas une fuite en soi |
| `Shared_Clean` / `Shared_Dirty` | pages partagées (fichier ou anon) | comptées dans le RSS de chaque mappeur |
| `Anonymous` | anon (privé + partagé hors shmem selon version) | ne pas confondre avec `RssAnon` |
| `Shmem` | pages shmem de ce processus | peut aussi être dans `Rss`/`Shared` |
| `Swap` | pages du processus actuellement dans le swap | `memory.current` ne l'inclut pas |
| `Locked` | pages `mlock`ées | non récupérables, augmente le risque d'OOM |

> 💡 **Formules à mémoriser** :
> - `USS = Private_Clean + Private_Dirty` (les pages qui disparaîtraient à la mort du processus) ;
> - `PSS ≈ USS + Σ(pages partagées / nombre de mappeurs)` ;
> - **somme des PSS d'un ensemble de processus ≈ RAM physique engagée par ces processus** (hors page cache non mappé, noyau, shmem non mappé).

**`USS` n'apparaît pas toujours** comme ligne dans `smaps_rollup` : calcule-le à partir de `Private_Clean + Private_Dirty`. Pour un processus mono-thread qui ne partage rien, `USS ≈ PSS ≈ RSS`.

### Les mappings : `maps`, `smaps`, `numa_maps`

- `maps` : une ligne par VMA (adresse de début/fin, permissions, offset, nom du fichier). Sert à voir **où** se trouve une page (tas `[heap]`, pile `[stack]`, `/dev/shm/foo (deleted)`, `memfd:...`, bibliothèques).
- `smaps` : les statistiques (`Rss`, `Pss`, …) **par VMA**. Indispensable pour savoir quelle bibliothèque ou quel segment partagé pèse.
- `numa_maps` : répartition par nœud NUMA ; à regarder quand les performances se dégradent sur une machine multi-socket.

> ⚠️ **Piège classique** : un RSS élevé avec un PSS bas = beaucoup de pages partagées (bibliothèques, shmem, `fork`). Ce n'est pas une fuite. À l'inverse, un PSS qui grimpe linéairement est suspect.

📐 **[Schéma : RSS, PSS et USS sur une page partagée](diagrams/compteurs-rss-pss-uss.svg)**

---

## 1.3 Vue système : `/proc/meminfo`, `free` et overcommit

### `free -h` n'est pas la vérité

```text
               total        used        free      shared  buff/cache   available
Mem:            62Gi        18Gi       1.2Gi       2.0Gi        43Gi        42Gi
Swap:          8.0Gi       512Mi       7.5Gi
```

- `used` = `total - free - buff/cache` : il **exclut** le cache récupérable, mais peut inclure du shmem.
- `buff/cache` = `Buffers` + `Cached` + `SReclaimable`, dont une partie est du **shmem** (`Cached` inclut `Shmem`) et du cache sale.
- `available` (`MemAvailable`) = estimation de la mémoire mobilisable **sans swapper** (cache évincable + réserves). C'est **le** chiffre à regarder pour savoir s'il reste de l'air.
- `shared` = shmem/tmpfs, pas une « perte ».

**Exemple de lecture** : `free` à 1,2 Gio et `available` à 42 Gio → la machine se porte très bien : 43 Gio de cache sont prêts à être évincés. À l'inverse, `free` à 20 Gio mais `MemAvailable` à 1 Gio signale que l'essentiel est non récupérable (anon, shmem non swappable, `mlock`, noyau) : danger.

### Les champs de `/proc/meminfo` qui comptent

| Champ | Signification |
|---|---|
| `MemTotal` / `MemFree` | RAM totale / totalement libre |
| `MemAvailable` | estimation de la mémoire mobilisable sans swap |
| `Buffers` | métadonnées de blocs (souvent faible) |
| `Cached` | page cache fichier **incluant `Shmem`** |
| `Shmem` | tmpfs, `/dev/shm`, POSIX shm, `memfd` |
| `SReclaimable` / `SUnreclaim` | slab récupérable / non récupérable |
| `PageTables` | tables de pages de tous les processus |
| `KernelStack` | piles noyau des threads |
| `Dirty` / `Writeback` | pages modifiées à écrire / en cours d'écriture |
| `SwapTotal` / `SwapFree` / `SwapCached` | swap total, libre, pages encore référencées en RAM |
| `Committed_AS` / `CommitLimit` | mémoire « promise » par les réservations / plafond comptable |
| `AnonHugePages` / `ShmemHugePages` | THP anonymes / shmem |
| `HugePages_Total` / `Free` | pool hugetlb pré-réservé |

### Overcommit : la promesse contre la réalité

Un `malloc` réserve de l'espace **virtuel** ; le noyau peut accepter sans réserver la RAM. Trois politiques (`vm.overcommit_memory`) :

| Valeur | Comportement à l'appel | Moment de l'échec | Usage typique |
|---|---|---|---|
| `0` heuristique | accepte si la demande reste plausible | parfois à l'appel, sinon au page fault | défaut de la plupart des serveurs |
| `1` toujours | accepte presque tout | au page fault (OOM ou `ENOMEM`) | JVM, bases de données, gros allocateurs |
| `2` strict | refuse si `Committed_AS + demande > CommitLimit` | immédiatement (`ENOMEM`), même si la RAM est libre | charges maîtrisées voulant un échec prévisible |

> ⚠️ **Piège du mode strict** : `CommitLimit` = RAM × `overcommit_ratio` + swap (ou `overcommit_kbytes`), par défaut `50 %`. Sur un serveur de 64 Gio sans swap, `CommitLimit` tourne autour de 32 Gio : une JVM qui réserve 40 Gio de tas virtuel échoue au démarrage alors que 60 Gio sont libres. Le mode strict n'empêche pas l'OOM (les pages déjà touchées peuvent dépasser le comptable si les mappings partagés/COW ne sont pas comptés), il déplace juste l'échec plus tôt.

**Vérifier** :

```bash
sysctl vm.overcommit_memory vm.overcommit_ratio
grep -E 'CommitLimit|Committed_AS' /proc/meminfo
```

**Rollback d'un changement de mode** (laboratoire uniquement) :

```bash
sudo sysctl -w vm.overcommit_memory=1        # test
sudo sysctl -w vm.overcommit_memory=0        # retour au défaut heuristique
```

### OOM score : qui sera fusillé ?

Chaque processus a un `oom_score` (0 → 1000) calculé par `oom_badness()` à partir de sa mémoire résidente, du swap et des tables de pages. `oom_score_adj` (de `-1000` à `+1000`) module ce score :

```bash
cat /proc/<pid>/oom_score
cat /proc/<pid>/oom_score_adj
choom -p <pid> -n -500      # rend le processus moins probable (sans root : uniquement augmenter le score)
```

- `-1000` : éligible ni à l'OOM global ni à l'OOM de cgroup (mais reste tuable par `SIGKILL`, `cgroup.kill`, ou si c'est le seul processus du cgroup).
- `+1000` : première victime.
- Un processus qui a consommé beaucoup et depuis longtemps est favorisé comme victime.

> ⚠️ **Piège** : `oom_score_adj=-1000` ne protège **pas** un processus de l'OOM de son propre cgroup quand il est le seul à dépasser `memory.max`. La vraie protection, c'est un bon dimensionnement et `memory.min/low` (module 5).

---

## 1.4 TP 1 — Mesurer et attribuer la mémoire d'un processus

**Objectif** : construire un tableau d'attribution pour quatre types d'allocations, vérifier `RSS/PSS/USS`, observer les défauts de page et le COW.

### Programme d'observation (extrait)

```c
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

int main(void) {
    size_t n = 128UL << 20;                    /* 128 Mio */
    char *anon = malloc(n);
    memset(anon, 1, n);                        /* toucher : allocation réelle */

    int fd = open("/tmp/m1.bin", O_RDWR | O_CREAT | O_TRUNC, 0600);
    ftruncate(fd, n);
    char *f = mmap(NULL, n, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    memset(f, 2, n);                           /* fichiers mappés, sales */

    char *anon2 = malloc(n);
    memset(anon2, 3, n);
    pid_t pid = fork();                        /* COW : pages partagées */
    if (pid == 0) { sleep(30); _exit(0); }
    printf("parent %d enfant %d prêt\n", getpid(), pid);
    sleep(30);
    return 0;
}
```

Compile : `gcc -O2 -Wall -o /tmp/m1 /tmp/m1.c` (ajoute `#include <fcntl.h>`). Pendant l'exécution, lis `status`, `smaps_rollup`, `smaps` pour le parent **et** l'enfant, puis relève `minflt`/`majflt` avec `/usr/bin/time -v` ou `perf stat -e page-faults,minor-faults,major-faults`.

### Tableau d'attribution attendu

| Allocation | Type de page | `RssAnon` | `RssFile` | `RssShmem` | Compté dans quel cgroup ? | Récupérable sous pression ? |
|---|---|---|---|---|---|---|
| 128 Mio `MAP_ANONYMOUS\|MAP_PRIVATE` touchés | anonyme privée | ≈ 128 Mio | 0 | 0 | créateur/écrivain | oui si swap, sinon non |
| 64 Mio fichier `MAP_SHARED` écrits | fichier | 0 | ≈ 64 Mio | 0 | cgroup qui a chargé la page | oui après writeback |
| 32 Mio `shm_open` touchés | shmem | 0 | 0 | ≈ 32 Mio | cgroup créateur | oui via swap si autorisé |
| 128 Mio anonymes hérités après `fork` sans écriture | anonyme partagée en COW | ≈ 128 Mio (hérité) | 0 | 0 | cgroup du père/créateur | oui si swap |

**Lecture du COW** : tant que l'enfant n'écrit pas, les pages du tableau héritées sont **partagées** ; `RSS` du père et de l'enfant les comptent chacun, `PSS` les divise par deux, `USS` de chacun diminue. Dès que l'enfant écrit une page, une copie privée apparaît dans son `Private_Dirty`, et le `PSS` du père remonte pour cette page.

### Défauts de page : ce que tu dois voir

| Scénario | `minflt` | `majflt` | Explication |
|---|---|---|---|
| `malloc` puis `memset` | ↑ (une par page ou moins si THP) | ≈ 0 | allocation zéro + PTE |
| `mmap` fichier froid puis lecture | ↑ | ↑ | I/O de page puis PTE |
| `mmap` fichier chaud (2ᵉ passe) | ↑ | 0 | la page est dans le page cache |
| `fork` sans écriture | FAIBLE | 0 | pages partagées en COW |
| `fork` avec écriture de l'enfant | ↑ | 0 | copies COW |

> ⚠️ **Pièges du TP** :
> - Lire `VmRSS` **avant** de toucher les pages : le RSS est bas, ce qui est normal.
> - Le compilateur peut supprimer un `memset` dont le résultat n'est jamais lu : utilisez le buffer ou compilez avec précaution.
> - `smaps_rollup` n'existe pas sur les noyaux anciens : replier sur `smaps`.
> - `RSS` lu **avant** l'écriture de l'enfant ne montre pas encore le COW ; mesurez après.
> - Une page `shmem` compte dans le RSS de chaque mappeur mais une seule fois dans le cgroup.

### Diagnostic : symptôme → cause → correction

| Symptôme | Cause probable | Correction |
|---|---|---|
| RSS élevé mais PSS bas | pages partagées avec beaucoup de processus | lire PSS/USS, comprendre le partage |
| RSS augmente sans `malloc` | page cache compté, ou fuite | regarder `RssFile`/`RssShmem`, `smaps` |
| `VmSize` énorme, RSS minuscule | réservation virtuelle non touchée | ne pas conclure à une fuite |
| `Smaps_rollup` absent | noyau ancien ou restriction | lire `smaps`, mettre à jour si possible |
| COW fait exploser la RAM | enfant qui écrit massivement après `fork` | threads, `posix_spawn`, `vfork`/`exec`, pools |
| `malloc` échoue alors que la RAM est libre | `overcommit_memory=2` ou `RLIMIT_AS` | vérifier `CommitLimit`, `ulimit -v` |

---

## 🧠 Vérifiez votre compréhension

1. Un processus a `Rss = 1 Gio`, `Pss = 300 Mio`, `Private_Dirty = 200 Mio`, `Private_Clean = 50 Mio`. Que vaut approximativement son `USS` ? Que représentent les 700 Mio restants ?
2. Pourquoi un `fork()` suivi d'un `exec()` ne coûte-t-il presque rien en RAM, alors qu'un `fork()` suivi d'un travail dans l'enfant peut doubler l'usage ?
3. `free` affiche `used = 40 Gio` sur 48 Gio, mais `MemAvailable = 20 Gio`. Faut-il s'inquiéter ?
4. Un serveur passe de `overcommit_memory=1` à `2` : quels risques concrets pour les applications ?

<details><summary>Réponses</summary>

1. `USS = Private_Clean + Private_Dirty = 250 Mio`. Les 700 Mio restants sont des pages partagées (bibliothèques, shmem, COW, mappings de fichiers) comptées dans le RSS mais réparties entre plusieurs mappeurs.
2. `exec()` remplace l'image du processus : les pages de l'ancien espace sont libérées (sauf celles partagées avec d'autres). Un `fork()` sans `exec()` garde les pages en COW ; si l'enfant écrit, il crée des copies privées, page par page.
3. Non en soi : `used` inclut une partie du cache/des pages récupérables ; `MemAvailable` indique qu'il reste environ 20 Gio mobilisables. Mais il faut surveiller `MemAvailable` en tendance, le PSI et les pages non récupérables (`SUnreclaim`, `mlock`, shmem sans swap).
4. Des échecs immédiats de `malloc`/`mmap` (`ENOMEM`) alors que la RAM est libre, si `CommitLimit` est bas ou si les applications réservent de grands espaces virtuels (JVM, bases de données, allocateurs). Inversement, cela peut rendre les échecs prévisibles et éviter un OOM différé, à condition d'avoir dimensionné `overcommit_ratio`/`overcommit_kbytes` et le swap.
</details>

---

## ⚠️ Les pièges du module 1

| Piège | Réalité |
|---|---|
| « La somme des RSS = RAM utilisée » | faux : les pages partagées sont comptées plusieurs fois ; utiliser PSS/USS/`memory.current` |
| « `VmSize` élevé = fuite » | c'est une réservation virtuelle ; seule la partie résidente coûte |
| « `MemFree` bas = plus de RAM » | le cache récupérable n'est pas compté dans `MemFree` ; regarder `MemAvailable` |
| « `free` = danger » | `free` peut être élevé avec `MemAvailable` bas (anon/noyau non récupérables) |
| « `memory.current` = somme des RSS » | il inclut le cache et le noyau attribué, et facture le shmem une seule fois |
| « `oom_score_adj = -1000` protège de tout » | seulement de l'OOM global ; pas de l'OOM de cgroup ni de `SIGKILL` |
| « `mlock` protège de l'OOM » | au contraire, cela rend les pages non récupérables et rapproche l'OOM |

---

## ✅ Ce que tu sais faire à la fin du module 1

- [x] Décrire le trajet d'une adresse virtuelle jusqu'à la donnée, y compris TLB et page faults.
- [x] Expliquer les défauts mineurs, majeurs, anonymes, COW, shmem et fichier.
- [x] Lire `status`, `smaps_rollup`, `smaps` et calculer RSS, PSS, USS.
- [x] Interpréter `free`, `MemAvailable`, `Committed_AS` et les politiques d'overcommit.
- [x] Expliquer le `oom_score` et le rôle de `oom_score_adj`.
- [x] Réaliser le TP 1 et remplir le tableau d'attribution.

> **À retenir** : avant de lire un chiffre mémoire, demande-toi **« quel type de page, dans quel périmètre, quelle politique de reclaim ? »**. Tout le reste du cours ne fera que préciser ces réponses.

---

> [← Chapitre 0](01-preliminaires.md) · [Index](README.md) · [Module 2 →](03-module-2-page-cache-mmap.md)
