# Module 6 — Mémoire partagée, tmpfs, shmem et secrets

> [← Module 5](06-module-5-limites-reclaim-oom.md) · [Index](README.md) · [Module 7 →](08-module-7-conteneurs-kubernetes.md)

## 📖 Leçon du jour

Tu vas apprendre à **partager** de la mémoire sans te tromper de propriétaire : `mmap(MAP_SHARED)`, POSIX shm, `memfd`, tmpfs, `/dev/shm`. Puis tu verras pourquoi un `tmpfs` n'est pas « épinglé en RAM », comment `shmem` est facturé, ce que valent `mlock`, `memfd_secret` et KSM, et comment un secret fuit par le swap, un core dump ou un canal latéral.

**Durée** : 3 h · **Atelier** : segment partagé, `mlock`, inspection de `/proc` et `/dev/shm`.

---

## 🤝 L'analogie du prof : le tableau blanc partagé

Imagine un **tableau blanc** dans une salle de réunion (une page `shmem`).

- Plusieurs personnes (processus) peuvent écrire et lire sur le même tableau. Le **propriétaire du tableau** (le cgroup qui l'a créé/alloué) paie l'essuie-glace et l'encre ; les autres utilisateurs ne paient rien, même s'ils le regardent toute la journée.
- Le tableau peut être **rangé dans une armoire** (le swap) quand la salle est bondée, puis ressorti : il reste accessible, mais le coût d'accès augmente.
- Un **`memfd` scellé** est un tableau sous vitrine : on peut le lire, le passer à un collègue, mais plus personne ne peut l'effacer (intégrité ≠ confidentialité : tout le monde peut lire).
- Un **`memfd_secret`**, c'est un tableau rangé dans une pièce dont le plan de l'immeuble (le *direct map* du noyau) ne montre plus l'emplacement : une lecture arbitraire de la mémoire noyau ne tombe pas dessus par hasard. Ça ne protège pas d'un collègue à qui tu donnes les clés.
- **KSM**, c'est un assistant qui parcourt les tableaux et, quand deux sont identiques, les remplace par un seul tableau en lecture seule. Économe… mais on peut deviner ce que quelqu'un a écrit en observant si son tableau a été fusionné ou combien de temps met un accès.

---

## 6.1 Mémoire partagée : les mécanismes

| Mécanisme | Allocation | Comptage | Persistance | Remarques |
|---|---|---|---|---|
| `mmap(MAP_SHARED\|MAP_ANONYMOUS)` | anonyme, non lié à un fichier | **shmem**, cgroup créateur | fin au dernier `munmap`/mort | hérité après `fork` ; partagé entre processus apparentés (ou via fd/`SCM_RIGHTS` ? pas de nom) |
| POSIX shm (`shm_open`) | objet dans `/dev/shm` (tmpfs) | shmem | jusqu'à `shm_unlink` **et** dernière fermeture | nom global dans le namespace IPC/mount ; fichiers visibles dans `/dev/shm` |
| `memfd_create` | fichier anonyme en mémoire (tmpfs interne) | shmem | tant qu'un fd/mapping existe | scellable (`F_SEAL_*`), passé par `SCM_RIGHTS`, utilisé pour `fexecve` |
| tmpfs monté | fichier dans un tmpfs | shmem | jusqu'à suppression/démontage | `size=`, `nr_inodes=` ; `/dev/shm` est un tmpfs |
| Fichier mappé `MAP_SHARED` | page cache du fichier | **page cache (file)**, pas shmem | sur disque | `msync` pour la persistance |
| KSM | déduplication de pages anonymes | comptée selon les pages | — | désactivé par défaut sur beaucoup de distributions ; voir 6.4 |

### Shmem, page cache sans fichier

Un **tmpfs** est un système de fichiers sans support de stockage : ses inodes et ses données vivent dans le **page cache**. Chaque fichier tmpfs a un `address_space` dont les pages sont marquées `PageSwapBacked` et comptées comme **shmem**.

- Dans `memory.stat`, **`shmem` est un sous-ensemble de `file`**.
- Dans `/proc/meminfo`, **`Shmem` est inclus dans `Cached`**.
- Le nom « tmpfs » **ne signifie pas « épinglé en RAM »** : ces pages sont **swappables** si le swap est actif et autorisé dans le cgroup.
- Un tmpfs monté sans swap (ou un cgroup avec `memory.swap.max=0`) a une capacité réelle = **min(`size=`, mémoire disponible dans le cgroup)**.

### Limites d'un tmpfs : `size=` vs `memory.max`

| Limite | Ce qu'elle borne | Observable |
|---|---|---|
| `size=` du montage tmpfs | capacité totale du système de fichiers | `df -h /dev/shm` |
| `nr_inodes=` | nombre de fichiers | `df -i` |
| `huge=` (`never`, `always`, `within_size`) | THP pour shmem | `ShmemHugePages`, `ShmemPmdMapped` |
| `memory.max` du cgroup | mémoire totale du groupe (shmem + anon + file + noyau) | `memory.current`, `memory.stat` |
| `memory.swap.max` | part de shmem/anon pouvant aller en swap | `memory.swap.current` |

**Conséquence** : un `/dev/shm` de 64 Mio dans un conteneur peut afficher de l'espace libre alors que le cgroup est à 99 % de sa limite (à cause d'autres pages) ; inversement, un tmpfs de 8 Gio peut être plafonné par un cgroup de 512 Mio. `df` et `memory.current` ne mesurent **pas la même chose**.

### `memfd_create` et les sceaux

`memfd_create()` crée un fichier anonyme dans un tmpfs interne, identifié par un nom de debug seulement. Le fd se transmet par `SCM_RIGHTS` ou par héritage. Les données vivent dans le page cache shmem : comme tout shmem, elles sont **swappables** et comptées dans le cgroup qui les a chargées.

Les **sceaux** (`F_ADD_SEALS`) sont des drapeaux sur l'inode :

| Sceau | Effet |
|---|---|
| `F_SEAL_SHRINK` / `F_SEAL_GROW` | empêchent de réduire / d'agrandir la taille |
| `F_SEAL_WRITE` | interdit toute écriture future (après retrait des mappings inscriptibles existants) |
| `F_SEAL_FUTURE_WRITE` | interdit les **nouveaux** mappings inscriptibles |
| `F_SEAL_SEAL` | verrouille les sceaux eux-mêmes |

**Ils garantissent l'intégrité du contenu, pas sa confidentialité** : quiconque a le fd ou un mapping en lecture peut lire les données.

### `memfd_secret` (noyau 5.14+, `CONFIG_SECRETMEM`, x86)

`memfd_secret()` va plus loin : il crée un fichier dont les pages sont allouées **hors du direct map du noyau**. Le noyau retire la plage de la traduction linéaire (`set_direct_map_invalid_noflush()`) : une lecture arbitraire de la mémoire noyau à une adresse du direct map ne peut pas lire le secret ; seul le mapping utilisateur explicite y parvient.

- Pages **non swappables**, non dumpables par défaut selon configuration, non héritées par `fork()` selon la configuration.
- Contraintes pratiques : support noyau/architecture, parfois activation par paramètre de boot ou restriction de privilèges, limites de taille (`RLIMIT_MEMLOCK` ou comptabilité secretmem selon version), pas de partage simple.
- À voir comme une **défense en profondeur** pour des secrets très sensibles, **pas** comme un substitut à la limitation des privilèges, au chiffrement du swap et à une durée de vie courte.

> ⚠️ **Piège** : `memfd_secret` ne protège pas contre un processus compromis qui a les mêmes droits que le propriétaire du secret (il peut lire ses propres mappings), ni contre un dump fait avant la pose de la protection. Vérifie le support réel sur ta machine avant de bâtir une architecture dessus.

### Comptabilité shmem et surprises inter-conteneurs

**Règle d'or** : une page shmem est facturée au cgroup qui l'**alloue** (premier écrivain, `shmem_add_to_page_cache()` → charge memcg), **pas** à celui qui la mappe simplement. Elle apparaît pourtant dans le RSS de tous les mappeurs.

- Un segment créé par un processus « plateforme » et mappé par 10 conteneurs est compté **chez le créateur** : un consommateur peut faire grossir le cgroup d'un producteur.
- Un volume `hostPath` pointant sur `/dev/shm` de l'hôte ou un tmpfs partagé **expose la mémoire de l'hôte** et casse l'isolation : à éviter.
- Un fichier disque lu par plusieurs conteneurs n'existe qu'une fois en RAM (page cache), facturé au premier cgroup qui l'a chargé (règles de réattribution selon les lectures/évictions). Résultat : des `memory.current` qui ne suivent pas exactement la somme des RSS et des écarts selon l'ordre des lectures.

📐 **[Schéma : qui paie le shmem, cycle de vie et défenses des secrets](diagrams/partage-secrets.svg)**

```mermaid
flowchart LR
    A["Processus A<br/>créateur"] -- "écrit 100 Mio" --> S["Segment shmem<br/>100 Mio en RAM<br/>compté chez A"]
    B["Processus B<br/>mappeur"] -- "mmap lecture/écriture" --> S
    C["Processus C<br/>mappeur"] -- "mmap lecture" --> S
    S -- "pression + swap autorisé" --> SW["Swap<br/>pages écrites sur disque"]
    S -- "A meurt<br/>B et C vivent" --> S2["Segment survit<br/>tant qu'un mappeur existe"]
    A -- "A meurt sans shm_unlink<br/>et plus personne ne mappe" --> L["Fuite<br/>visible dans /dev/shm<br/>ou lsof +L1"]
    style S fill:#e8f7f1,stroke:#047857
    style SW fill:#fff7e8,stroke:#9a5b06
    style L fill:#fdecec,stroke:#b91c1c
```

### Fuites de shmem et diagnostic

**Fuites typiques** :

- un processus crée un segment POSIX shm, le mappe, puis meurt **sans `shm_unlink`** → l'objet reste dans `/dev/shm` et consomme jusqu'à suppression manuelle ;
- un processus appelle `unlink()`/`shm_unlink()` mais garde le fd/mapping ouvert : les pages restent vivantes, invisibles dans `ls`, visibles dans `lsof +L1` et `/proc/<pid>/maps` (`(deleted)`).
- segments SysV (`shmget`) : limites `kernel.shmmni`, `shmmax`, `shmall`, **pas de nettoyage automatique** ; outils `ipcs -m`, `ipcrm`.
- `MAP_SHARED|MAP_ANONYMOUS` : disparaît quand **tous** les mappeurs sont morts ; un enfant qui en hérite et reste vivant le maintient.

**Boîte à outils** :

```bash
df -h /dev/shm; ls -lah /dev/shm; find /dev/shm -maxdepth 2 -ls
ipcs -m; ipcs -l
lsof +L1 | grep -E 'deleted|shm' | head
ls -l /proc/<pid>/fd | grep -E 'memfd|shm|deleted'
grep -E 'dev/shm|memfd|deleted' /proc/<pid>/maps
grep -E 'Shmem|ShmemHuge|ShmemPmd' /proc/meminfo
grep -E 'shmem|unevictable|slab|file|anon' /sys/fs/cgroup/<path>/memory.stat
```

**Diagnostic pas à pas d'une fuite shmem** :

1. **Dans le namespace du conteneur concerné** (pas sur l'hôte où `/dev/shm` est un autre tmpfs) : `ls -lah /dev/shm`, `df -h /dev/shm`. Un fichier de 64 Mio laissé là peut être un segment jamais `shm_unlink`é.
2. **Sur l'hôte** : `lsof +L1` révèle les fichiers supprimés encore ouverts ou mappés.
3. **`memory.stat` du cgroup** : si `shmem` représente 90 % de `memory.current` et que `inactive_anon`/`active_anon` suivent, le budget est consommé par du tmpfs. Si `file` est élevé mais `shmem` faible et `file_dirty` nul, c'est du page cache disque récupérable.
4. **`/proc/<pid>/maps`** : une ligne `/dev/shm/foo (deleted)` ou `memfd:nom (deleted)` indique un mapping vivant.
5. **Ne pas confondre `df /dev/shm` et la limite cgroup** : un tmpfs de 1 Gio dans un cgroup à 300 Mio affichera de l'espace libre jusqu'à ce que le cgroup déclenche reclaim/OOM.

---

## 6.3 Secrets en mémoire : menaces et défenses

Un secret (clé, mot de passe, jeton, certificat privé) peut fuiter par **de nombreux chemins** :

| Canal de fuite | Mécanisme | Défense |
|---|---|---|
| **Swap** | pages anonymes ou shmem écrites sur disque | swap chiffré, `mlock`, `memfd_secret`, désactiver le swap ; attention : `mlock` augmente `unevictable` |
| **Core dumps** | un crash écrit la mémoire dans un fichier core | `RLIMIT_CORE=0`, `PR_SET_DUMPABLE=0`, `MADV_DONTDUMP`, `coredump_filter`, `LimitCORE=0` |
| **`ptrace` / `/proc/<pid>/mem`** | même UID ou root peut lire la mémoire d'un autre processus | `PR_SET_DUMPABLE=0`, Yama (`kernel.yama.ptrace_scope`), séparation des UID/namespaces, `memfd_secret` |
| **Mémoire non initialisée / copies** | `malloc` peut réutiliser d'anciennes pages ; copies dans `std::string`, logs, exceptions | `calloc`, `explicit_bzero`, `memset_s`, `OPENSSL_cleanse` ; minimiser les copies |
| **`fork`/COW** | le secret part dans l'enfant ou reste dans une page COW | limiter les `fork`, `memfd_secret` non hérité selon config, purger avant `fork` |
| **KSM** | déduplication → canaux auxiliaires et empreinte mémoire | `MADV_UNMERGEABLE`, `prctl(PR_SET_MEMORY_MERGE, 0)`, désactiver KSM pour les charges sensibles |
| **Logs / monitoring** | secret journalisé ou capturé par un crash reporter | jamais de secret dans les logs, attention aux traces d'erreur, `env`/`/proc/<pid>/environ` |
| **Environnement** | `env` est lisible dans `/proc/<pid>/environ` | préférer des fichiers/volumes ou un agent de secrets, rotation courte |
| **tmpfs / `/dev/shm`** | fichier lisible par quiconque a accès au montage | permissions `0600`, `shm_unlink` immédiat, namespace isolé, pas de `hostPath` |
| **Hibernation** | l'image d'hibernation contient la RAM | chiffrement de l'image, éviter sur postes sensibles |
| **Cgroup/namespaces** | conteneur privilégié, `hostPID`/`hostIPC`, `/dev/shm` partagé | namespaces privés, non-root, capabilities minimales |

### Ce que contient réellement un core dump

Un core n'est pas un dump exhaustif de tout l'espace virtuel : le noyau filtre les VMA selon **`coredump_filter`** (visible dans `/proc/<pid>/coredump_filter`). Les bits classiques :

| Bit | Contenu |
|---|---|
| 0 | anonyme privé |
| 1 | anonyme partagé |
| 2 | mappings privés de fichiers |
| 3 | mappings partagés de fichiers |
| 4 | en-têtes ELF |
| 5/6 | hugetlb privé / partagé |
| 7 | anonyme privé non dumpable (spécifique) |

`MADV_DONTDUMP` positionne le drapeau `VM_DONTDUMP` sur la VMA et l'exclut du core **indépendamment** du filtre. Un secret dans une VMA marquée `MADV_DONTDUMP` est exclu (mais peut avoir été copié ailleurs par l'application). Attention aux `core_pattern` qui envoient les cores vers un collecteur tiers (systemd-coredump, Sentry, Apport) où ils sont conservés et accessibles.

**Défenses pratiques** :

- minimiser la **durée de vie** des secrets en clair ;
- `mlock` (avec des limites) pour empêcher le swap, `madvise(MADV_DONTDUMP)` pour les cores ;
- `RLIMIT_CORE=0`, `PR_SET_DUMPABLE=0`, `yama.ptrace_scope` ;
- swap chiffré ou désactivé ;
- `memfd_secret` si disponible pour les secrets critiques ;
- désactiver KSM sur les zones/processus sensibles ;
- effacer explicitement (`explicit_bzero`, `memset_s`, `OPENSSL_cleanse`) ; le compilateur peut optimiser un `memset` classique sur une variable morte ;
- pas de secret dans les logs, l'environnement, les images, les manifestes en clair ; rotation, volumes en lecture seule, gestionnaire de secrets.

> ⚠️ **Aucune mesure n'est parfaite** : combine-les et documente ton modèle de menace. `mlock` ne chiffre rien, ne protège pas d'un dump root, et **ne protège pas de l'OOM** (au contraire : la page devient non récupérable).

### Le piège du secret recopié

Un secret chargé dans un `std::string`, copié dans un log de debug, dans un message d'exception, dans un tampon de `std::vector` qui grandit, ou dans une chaîne d'environnement peut survivre longtemps après que le buffer « sécurisé » a été effacé. **Effacer le buffer d'origine ne suffit pas** si des copies traînent dans le tas, la pile ou les logs. Pour les secrets très sensibles : type dédié sans copie, allocateur verrouillé, destruction explicite, désactivation des logs.

---

## 6.4 KSM, pages zéro et déduplication

**Page zéro** : les pages anonymes neuves sont initialisées à zéro par le noyau ; une lecture d'une page anonyme non touchée peut être servie par la **page zéro partagée** en lecture seule, sans allouer de page physique. Cela économise de la mémoire pour les grandes zones virtuelles peu utilisées, mais ne doit pas être confondu avec un engagement de RAM.

**KSM** (*Kernel Samepage Merging*) : le thread noyau `ksmd` scanne les pages anonymes marquées `MADV_MERGEABLE` (ou selon configuration) et **fusionne** les pages identiques dans une seule page en lecture seule (COW en cas d'écriture).

| Bénéfice | Contrepartie |
|---|---|
| économie de RAM pour VM identiques, conteneurs avec pages communes | CPU de scan, latence de déduplication |
| | **risques de sécurité** : canaux auxiliaires (*memory dedup attacks*) permettant de déduire la présence ou le contenu de données |
| | latence au premier accès après fusion (COW) |

```bash
cat /sys/kernel/mm/ksm/run           # 0/1/2
cat /sys/kernel/mm/ksm/pages_shared
cat /sys/kernel/mm/ksm/pages_sharing
cat /sys/kernel/mm/ksm/pages_unshared
```

`MADV_UNMERGEABLE` ou `prctl(PR_SET_MEMORY_MERGE, 0)` (noyau 6.2+) limitent la fusion pour des zones ou un processus. **Recommandation** : pour des conteneurs multi-tenant non fiables, KSM est généralement déconseillé ; pour des VM de même modèle, il peut être utile mais doit être évalué. **zswap/zram** compressent aussi, mais au niveau du swap (module 2).

---

## 6.5 Atelier pratique — segment partagé et inspection

Le programme crée un segment POSIX de 1 Mio, l'écrit, verrouille la première page avec `mlock`, puis un fils relit et modifie la même zone. Les deux processus restent vivants 20 s pour permettre l'inspection de `/proc` et `/dev/shm`.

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

**Ce que tu dois observer** :

- `ls -l /dev/shm/demo_secret` montre un fichier de 1 Mio (le nom existe tant que `shm_unlink` n'est pas appelé).
- `RssShmem`/`Shmem` augmentent chez les deux processus, mais les pages ne sont comptées **qu'une fois** dans le cgroup créateur.
- `mlock` apparaît dans `Locked`/`VmLck` : la page verrouillée n'est pas swappable (mais elle reste lisible par un processus avec les bons droits, ou par root via `/proc/<pid>/mem`).
- Pour un secret : permissions `0600`, utilisateur non privilégié, `shm_unlink` immédiat après `shm_open` (le nom disparaît, le fd/mapping continue), `mlock`, `madvise(MADV_DONTDUMP)`, et `memfd_secret` si disponible.

---

## 🧠 Vérifiez votre compréhension

1. Pourquoi un fichier `/dev/shm` peut-il finir sur disque, et quelles conséquences pour un secret ?
2. Dans quel cgroup est comptée une page shmem créée par un processus et mappée par dix autres ?
3. Pourquoi `df -h /dev/shm` peut-il afficher de l'espace alors qu'un conteneur est proche de l'OOM ?
4. Qu'apporte `memfd_secret` par rapport à `mlock`, et quelles sont ses limites ?
5. Pourquoi KSM peut-il être dangereux pour des secrets ou des locataires non fiables ?

<details><summary>Réponses</summary>

1. Parce que tmpfs/shmem est éligible au swap (comme l'anonyme) si le swap est actif et autorisé dans le cgroup. Un secret peut donc être écrit sur le disque de swap → besoin de swap chiffré, `mlock`/`memfd_secret` ou de désactivation du swap.
2. Dans le cgroup qui a **alloué/créé** la page (premier écrivain), selon les règles de comptabilité shmem. Elle apparaît aussi dans le RSS des mappeurs, mais n'est pas comptée dix fois dans les cgroups.
3. Parce que le tmpfs a sa propre limite (`size=`, ou valeur par défaut) et que l'espace affiché est celui du montage. La limite du cgroup (`memory.max`) s'applique à la **somme** de la mémoire du conteneur, y compris shmem, anon, file et noyau attribué.
4. `memfd_secret` retire les pages du **direct map** du noyau et les rend non swappables/non dumpables par défaut ; cela limite les fuites par une lecture noyau ou un dump. Limites : support noyau/arch/config, privilèges/capabilities, pas de partage facile, taille limitée, ne protège pas d'un processus compromis ayant les mêmes droits.
5. Parce que KSM crée des pages partagées entre processus pouvant appartenir à des locataires différents : les canaux auxiliaires (timing, accès, écriture) peuvent permettre de déduire la présence ou le contenu de données, et le coût CPU/latence n'est pas nul.
</details>

---

## ⚠️ Les pièges du module 6

| Piège | Réalité |
|---|---|
| « tmpfs = toujours en RAM, jamais sur disque » | shmem est swappable : un secret dans tmpfs peut finir sur le swap |
| « Le processus qui mappe paie le shmem » | c'est le cgroup **créateur/allocateur** qui paie |
| « `df /dev/shm` reflète la limite du conteneur » | non : `size=` du tmpfs et `memory.max` du cgroup sont indépendants |
| « `shm_unlink` libère immédiatement les pages » | seulement quand plus aucun fd/mapping n'existe ; sinon les pages vivent (`(deleted)`) |
| « `mlock` protège du dump ou de l'OOM » | `mlock` empêche le swap ; ne chiffre rien, ne protège pas de l'OOM, et augmente `unevictable` |
| « `memfd` scellé = secret confidentiel » | les sceaux garantissent l'**intégrité**, pas la confidentialité |
| « KSM est gratuit » | CPU, latence, et risques de canaux auxiliaires |
| « Un core dump ne contient que le code » | il contient la mémoire selon `coredump_filter`, y compris des secrets |

---

## ✅ Ce que tu sais faire à la fin du module 6

- [x] Choisir le bon mécanisme de partage : `MAP_SHARED` anonyme, POSIX shm, `memfd`, tmpfs, fichier mappé.
- [x] Expliquer la comptabilité shmem et diagnostiquer une fuite ou un double comptage.
- [x] Utiliser `memfd_create`/sceaux et `memfd_secret` à bon escient.
- [x] Décrire les canaux de fuite d'un secret et les défenses associées.
- [x] Expliquer KSM, la page zéro et les risques de déduplication.
- [x] Réaliser l'atelier et inspecter `/proc`, `smaps`, `/dev/shm`.

> **À retenir** : **shmem = RAM swappable, comptée dans le cgroup créateur**. Pour les secrets : durée de vie courte, pas de copies, pas de swap en clair, pas de core dump, pas de logs, KSM maîtrisé, et `memfd_secret` seulement en défense en profondeur.

---

> [← Module 5](06-module-5-limites-reclaim-oom.md) · [Index](README.md) · [Module 7 →](08-module-7-conteneurs-kubernetes.md)
