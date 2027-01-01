# Module 4 : cgroups v2 : architecture, délégation et contrôleurs

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> - cgroup v2 = une hiérarchie unique ; `cgroup.controllers` = disponible, `cgroup.subtree_control` = distribué aux enfants.
> - Règle no internal processes : un parent qui distribue des contrôleurs de domaine ne contient pas de processus directs (`EBUSY`).
> - `memory.current` compte anon + file + kernel hors swap ; `shmem` ⊂ `file`, `slab`/`sock`/`pagetables` ⊂ `kernel`.
> - `max` plafonne (reclaim puis OOM), `high` ralentit, `low` protège au mieux, `min` protège durement, `swap.max` borne le swap.
> - La délégation et `cgroupns` privé sont la base de l'isolation des runtimes ; vérifiez toujours le cgroup réel côté hôte.

## 3. La construction mentale

![Hiérarchie cgroups v2 et contrôleurs](assets/diagrams/cgroups-v2.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **5.1 Hiérarchie, contrôleurs et règles d'activation**
- **5.2 Le contrôleur mémoire : fichiers et lecture de memory.stat**
- **5.3 Délégation, runtimes et namespaces de cgroup**
- **5.4 Créer, limiter, nettoyer : diagnostic des erreurs courantes**

## 4. Le mécanisme réel

<!-- CONCEPT:cgroups-v2 -->

### 5.1 Hiérarchie, contrôleurs et règles d'activation

Un **cgroup** (*control group*) n'est ni un namespace ni un conteneur : c'est un groupe de processus auquel le noyau applique des **contrôleurs** (mémoire, CPU, I/O, pids, cpuset, hugetlb, freezer, etc.) et dont il tient la comptabilité. En **cgroup v2**, il existe une **hiérarchie unique** montée sur `/sys/fs/cgroup` (vérifiez avec `stat -fc %T /sys/fs/cgroup` qui doit renvoyer `cgroup2fs`). Chaque cgroup est un répertoire ; ses processus sont dans `cgroup.procs`, ses threads dans `cgroup.threads`, ses enfants dans des sous-répertoires. Un processus appartient à un seul cgroup dans cette hiérarchie à un instant donné.

Deux fichiers gouvernent l'activation des contrôleurs. **`cgroup.controllers`** liste ceux qui sont *disponibles* dans un cgroup, hérités de ce que son parent a activé. **`cgroup.subtree_control`** liste ceux que ce cgroup *expose à ses enfants* ; écrire `+memory` l'ajoute, `-memory` le retire. Point souvent mal compris : activer un contrôleur dans le `subtree_control` d'un parent ne signifie pas que le parent s'applique une limite à lui-même, cela rend le contrôleur disponible chez ses enfants. Si `memory.max` est absent d'un cgroup, c'est généralement que `memory` n'a pas été distribué à chaque niveau depuis la racine.

La règle **no internal processes** découle de cette logique de distribution : un cgroup non racine qui distribue des contrôleurs de domaine à ses enfants ne peut pas contenir de processus directs, car on ne saurait pas à qui imputer sa consommation. Toute écriture dans son `cgroup.procs` échoue avec `EBUSY` ; les processus doivent vivre dans des feuilles ou dans des cgroups sans distribution. Le **mode threaded** permet à des threads d'un même processus d'appartenir à des cgroups différents, mais seuls les contrôleurs compatibles threads (typiquement `cpu`, `pids`) y sont autorisés ; le contrôleur `memory` est un contrôleur de **domaine** et ne s'utilise pas en threaded.

**Exemple d'arbre et de limites cumulées.** `app.slice` a `memory.max=1 Gio` ; ses enfants `svc-a`, `svc-b`, `batch` ont chacun `memory.max=700 Mio`. S'ils consomment 500, 400 et 300 Mio, la somme dépasse le plafond parent de 1 Gio. Le noyau réclame dans les enfants, respecte `batch` (protégé par `min=100 Mio`), puis peut déclencher un OOM dans `app.slice` alors qu'aucun enfant n'a atteint ses 700 Mio. **Conséquence de diagnostic** : lisez aussi `memory.events` du parent, car les événements remontent la hiérarchie ; additionner les `memory.max` des enfants ne signifie pas que le parent peut les honorer simultanément.

Les commandes de lecture de base : `mount | grep cgroup`, `ls /sys/fs/cgroup`, `cat /sys/fs/cgroup/cgroup.controllers`, `cat /sys/fs/cgroup/cgroup.subtree_control`, `cat /proc/self/cgroup` (format `0::/chemin`), `systemd-cgls`, `systemd-cgtop`. Pour comprendre ce qui s'applique réellement à un processus, remontez la chaîne des ancêtres et lisez `memory.max`/`high`/`min` à chaque niveau, ainsi que le `subtree_control` de chaque parent.

**Piège** : confondre `cgroup.controllers` (disponible) et `cgroup.subtree_control` (distribué aux enfants). **Piège** : écrire une limite sur un parent alors que le processus vit dans un enfant. **Piège** : chercher `memory.*` dans un cgroup en mode threaded ou sur un système hybride v1, où les noms diffèrent (`memory.limit_in_bytes`).

### 5.2 Le contrôleur mémoire : fichiers et lecture de memory.stat

Le contrôleur `memory` expose une famille de fichiers qui n'ont pas tous le même rôle. **`memory.current`** est l'usage courant facturé au cgroup (anon, fichier, shmem, noyau attribué), **hors swap**. **`memory.max`** est la limite dure : au-delà, reclaim dans le cgroup puis OOM. **`memory.high`** est un seuil de throttling : au-delà, reclaim agressif et ralentissement des allocations, sans OOM direct. **`memory.low`** est une protection *best-effort* contre le reclaim des ancêtres ; **`memory.min`** une protection dure qui empêche le reclaim sous le seuil tant que le parent peut l'honorer. **`memory.swap.max`** plafonne le swap du cgroup ; `memory.swap.current` et `memory.swap.peak` le suivent. **`memory.peak`** garde le pic depuis la création (remis à zéro par écriture `0` si supporté). **`memory.events`** compte `low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill` en agrégant les descendants ; **`memory.events.local`** ne compte que le cgroup lui-même. **`memory.oom.group`** à `1` tue tout le cgroup en cas d'OOM. **`memory.reclaim`** (noyau 6.1+) permet un reclaim proactif best-effort. **`memory.pressure`** expose la PSI du cgroup, **`memory.numa_stat`** la répartition par nœud.

`memory.stat` détaille la composition : `anon`, `file`, `kernel`, `kernel_stack`, `pagetables`, `slab`, `slab_reclaimable`, `slab_unreclaimable`, `sock`, `shmem`, `file_mapped`, `file_dirty`, `file_writeback`, `anon_thp`, `shmem_thp`, `inactive_anon`, `active_anon`, `inactive_file`, `active_file`, `unevictable`, `workingset_*`, `pgfault`, `pgmajfault`, `pgscan`, `pgsteal`, `hugetlb`, etc. Trois règles de lecture évitent 90 % des erreurs : **(1) `shmem` est inclus dans `file`**, additionner `anon + file + shmem` double les pages tmpfs ; **(2) `slab`, `sock`, `pagetables` et `kernel_stack` sont inclus dans `kernel`**, et `memory.current` agrège `anon + file + kernel` aux arrondis près ; **(3) `memory.current` n'inclut pas le swap**, l'usage total d'un cgroup est borné par `memory.max` en RAM et `memory.swap.max` pour la partie swappée.

**Exemple chiffré.** `memory.max=256M`, `memory.current=250M`, avec `anon=120M`, `file=100M` dont `shmem=40M`, `kernel=30M`. Si `swap.max=0`, le cache disque évincable vaut `file - shmem = 60M` ; la mémoire non récupérable immédiatement vaut `120 + 40 + 30 = 190M`. Un pic d'anonyme de 70 Mio évincera les 60 Mio de cache, puis `memory.events max` s'incrémentera et l'OOM surviendra si l'anonyme continue de croître. À l'inverse, si les 100M de `file` sont propres et non shmem, le cgroup peut rester « plein » à 250M sans OOM tant que l'anonyme ne grossit pas. C'est la différence entre « plein de cache » et « plein de mémoire vivante ».

**Arbre de décision quand `current` approche `max`.** (1) Composition : `file - shmem` propre et `inactive_file` dominent ? La marge est bonne ; `anon`/`shmem` dominent sans swap ? Elle est faible. (2) `file_dirty` haut ? Le blocage vient peut-être du stockage. (3) `memory.events` en delta (`max`, `oom`, `oom_kill`) et `memory.pressure`. (4) Swap : `swap.current` et `swap.max`. (5) Hiérarchie : remontez les parents. (6) Agissez selon la cause : réduire le working set ou ajuster la limite avec marge pour l'anonyme, corriger le débit d'écriture si `file_dirty` sature, ajuster `high` si seul `high` déclenche du throttling.

**Piège** : conclure à une fuite parce que `memory.current` est proche de `memory.max`, sans regarder la composition. **Piège** : lire `memory.events` en valeur absolue : les compteurs sont cumulatifs depuis la création du cgroup. **Piège** : oublier que le page cache et le slab attribué sont comptés dans `memory.current`, et que `shmem` est un sous-ensemble de `file`.

### 5.3 Délégation, runtimes et namespaces de cgroup

La **délégation** permet à un service non-root de gérer son propre sous-arbre sans accès au reste de la hiérarchie : on `chown` le répertoire du cgroup et ses fichiers de contrôle, ou on utilise systemd avec `Delegate=yes` (`Delegate=memory pids` pour restreindre). Le service peut créer des sous-cgroups, écrire leurs limites, y déplacer ses processus, utiliser `cgroup.kill` ou `cgroup.freeze`, mais pas élargir les contrôleurs au-delà de ce que son parent a activé ni remonter ses tâches. `DelegateSubgroup=group` place le processus principal dans un sous-cgroup pour distribuer les contrôleurs sans violer la règle no internal processes. Un `chown` incomplet produit des `EACCES` trompeurs : testez une écriture réelle.

Les **runtimes de conteneurs** s'appuient sur ce contrat. Avec le driver **systemd** (recommandé sur cgroup v2), kubelet et containerd créent des unités/scopes transitoires (`kubepods.slice`, puis `kubepods-burstable.slice`, puis un scope par pod et par conteneur), ce qui évite que systemd et le runtime se marchent dessus et fait survivre les limites aux redémarrages du runtime. Avec le driver `cgroupfs`, le runtime crée directement les répertoires sous le cgroup du pod ; cela fonctionne mais se combine mal avec systemd et complique la délégation. Dans les deux cas, le runtime écrit les limites dans le cgroup du conteneur, y déplace le processus, puis le **namespace de cgroup (`cgroupns`)** permet au processus de voir ce sous-arbre comme sa racine (`0::/`).

**Attention au `cgroupns`.** Dans un namespace privé, le conteneur voit son sous-arbre délégué comme `/sys/fs/cgroup` et ne peut pas remonter. Avec `cgroupns=host` (ou un montage en écriture de `/sys/fs/cgroup` de l'hôte), il voit la hiérarchie réelle et peut écrire les fichiers de contrôle de l'hôte s'il a les droits : c'est une brèche d'isolation. Comparez `cat /proc/<pid>/cgroup` sur l'hôte et dans le conteneur, ainsi que `mountinfo`.

Docker et containerd traduisent `--memory`, `--memory-swap`, `--memory-reservation` (souvent `memory.low`) en limites ; `--oom-kill-disable` est déconseillé. En rootless, une délégation systemd et un namespace utilisateur sont nécessaires. systemd expose `MemoryMax=`, `MemoryHigh=`, `MemoryLow=`, `MemoryMin=`, `MemorySwapMax=`, `Delegate=`, `KillMode=` ; `systemctl set-property <unit> MemoryMax=1G` applique à chaud et persiste.

**Migration de processus :** déplacer un processus dans un cgroup modifie son `css_set`. Pour la mémoire, les pages déjà chargées ne migrent pas rétroactivement ; les allocations suivantes sont facturées au nouveau cgroup. Pour le CPU ou l'I/O, les attributs sont mis à jour au moment de la migration.

**Piège** : croire que `Delegate=yes` donne accès à tous les contrôleurs ; seuls ceux que le parent a activés sont disponibles. **Piège** : utiliser `cgroupns=host` dans un conteneur non privilégié en pensant que c'est inoffensif. **Piège** : diagnostiquer un conteneur en lisant `0::/` depuis l'intérieur et conclure qu'il est à la racine de l'hôte ; lisez le chemin côté hôte (`systemd-cgls`).

### 5.4 Créer, limiter, nettoyer : diagnostic des erreurs courantes

Créer un cgroup manuellement : `echo '+memory' > /sys/fs/cgroup/cgroup.subtree_control`, `mkdir demo`, écrire `200M` dans `demo/memory.high`, `256M` dans `demo/memory.max`, `0` dans `demo/memory.swap.max`, puis déplacer un processus avec `echo $$ > demo/cgroup.procs` (cela déplace le shell et ses futurs enfants ; préférez un sous-shell ou `systemd-run --scope -p MemoryMax=256M`). Vérifiez `cat /proc/self/cgroup`, `cat demo/memory.current` et `memory.stat`.

**Pourquoi un fichier `memory.max` est absent ou une écriture échoue.** (1) Vérifiez le montage (`cgroup2fs`). (2) Identifiez le cgroup réel via `/proc/<pid>/cgroup`, depuis l'hôte si nécessaire. (3) Remontez les ancêtres en lisant `cgroup.controllers` et `cgroup.subtree_control` à chaque niveau. (4) `EBUSY` sur `cgroup.procs` : règle no internal processes, créez une feuille et déplacez-y le processus. (5) `EACCES` = droits/délégation, `ENOENT` = contrôleur non activé ou mauvais chemin, `EINVAL` = valeur ou unité invalide (`max` = illimité). (6) En mode threaded, `memory` n'est pas disponible.

**Nettoyage.** Un cgroup ne se supprime (`rmdir`) que s'il est vide. `cgroup.kill` (1, noyau 5.14+) tue toutes les tâches du sous-arbre ; `cgroup.freeze` (1/0) les gèle sans les tuer. systemd nettoie les scopes transitoires avec `systemctl stop` ou `--collect`. Vérifiez qu'aucune limite ne reste sur un shell ou des processus orphelins après un TP.

**Unités.** Les fichiers `memory.*` s'expriment en octets et acceptent `K`, `M`, `G` binaires. Relisez la valeur après écriture. Choisissez `high`/`max` à partir de mesures réelles ; `min`/`low` se somment sur les frères et ne doivent pas dépasser la mémoire garantie.

**Piège** : supposer qu'une limite écrite sur un parent s'applique automatiquement à un processus qui vit dans un enfant (elle s'ajoute, mais le parent peut tuer l'enfant). **Piège** : oublier que déplacer le shell de test dans un cgroup laisse tous ses enfants suivants dedans. **Piège** : chercher `memory.oom_control` en v2 : ce fichier v1 n'existe pas, utilisez `memory.events`, `memory.oom.group` et `cgroup.kill`.

## 5. L'application

**Objectifs du chapitre**

- Comprendre la hiérarchie cgroups v2, les contrôleurs, les règles d'activation (`cgroup.subtree_control`, `cgroup.controllers`, no internal process, threaded).
- Créer, déléguer et nettoyer des cgroups manuellement et via systemd, et connaître les pièges (processus internes, contrôleurs hérités, `cgroup.kill`).
- Lire les compteurs du contrôleur mémoire : `memory.current`, `memory.max/high/low/min`, `memory.stat`, `memory.events`, `memory.pressure`, `memory.peak`, `memory.numa_stat`.
- Comprendre la délégation aux conteneurs et runtimes (Docker, containerd, Kubernetes) et les modes `cgroupns`.
- Réaliser le TP 4 : créer un cgroup v2, déléguer et appliquer des limites mémoire.

**Mise en pratique guidée**

- **4.4 TP 4 : Créer, déléguer et limiter un cgroup v2** — manipuler un cgroup v2 en toute sécurité sur une machine de test, lire ses compteurs et comprendre la délégation.
  - Étapes : Programme et commandes prêts à copier

## 6. La vérification

1. Pourquoi ne peut-on pas mettre de processus dans un cgroup qui distribue des contrôleurs à ses enfants ?
2. Quelle différence entre `cgroup.controllers` et `cgroup.subtree_control` ?
3. Pourquoi `memory.high` est-il parfois préférable à `memory.max` pour un service ?
4. Comment un processus non-root peut-il gérer ses propres cgroups ?
5. Pourquoi `memory.current` peut-il différer de la somme des RSS des processus du cgroup ?

<details>
<summary>Réponses</summary>

1. Parce que la règle « no internal processes » garantit que les ressources d'un cgroup sont réparties uniquement entre ses enfants lorsque des contrôleurs y sont distribués
    - Sinon la sémantique de répartition serait ambiguë.

2. `cgroup.controllers` liste les contrôleurs disponibles pour ce cgroup (hérités du parent) :
    - `cgroup.subtree_control` liste ceux que ce cgroup a activés pour ses enfants (et qui deviennent disponibles pour eux).

3. Parce qu'il permet de throttler et de déclencher du reclaim avant d'atteindre une limite dure, lissant la pression sans tuer de processus :
    - Mais il peut réduire fortement les performances, donc il se choisit avec des mesures et des marges.

4. Par délégation : le parent active les contrôleurs et donne les droits sur les fichiers de contrôle et `cgroup.procs`/`subtree_control` de son sous-arbre (ou via systemd `Delegate=yes`).

5. Parce que `memory.current` inclut aussi la comptabilité du noyau (slab, piles, tables de pages, sockets), le page cache, shmem, et applique des règles de comptabilité différentes du RSS
    - Certains pages partagées sont comptées une seule fois ou dans un autre cgroup.


> **À retenir**
> - **Hiérarchie unique, contrôleurs distribués** : comprendre `controllers`/`subtree_control` et la règle des processus internes.
> - **`memory.current/stat/events/peak/pressure`** sont les yeux du contrôleur mémoire.
> - **`high` throttlé, `max` tue, `low/min` protègent, `swap.max` borne le swap, `oom.group` tue le groupe.**
> - **Déléguez proprement** ; ne donnez pas accès à la hiérarchie de l'hôte depuis un conteneur non privilégié.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre la hiérarchie cgroups v2, les contrôleurs, les règles d'activation (`cgroup.subtree_control`, `cgroup.controllers`, no internal process, threaded).
> - Créer, déléguer et nettoyer des cgroups manuellement et via systemd, et connaître les pièges (processus internes, contrôleurs hérités, `cgroup.kill`).
> - Lire les compteurs du contrôleur mémoire : `memory.current`, `memory.max/high/low/min`, `memory.stat`, `memory.events`, `memory.pressure`, `memory.peak`, `memory.numa_stat`.
> - Comprendre la délégation aux conteneurs et runtimes (Docker, containerd, Kubernetes) et les modes `cgroupns`.
> - Réaliser le TP 4 : créer un cgroup v2, déléguer et appliquer des limites mémoire.

**Durée** : 4 h · **Prérequis** : Modules 1-3 · **TP associé** : TP 4.

## 4.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module suppose connus les notions de processus, de page et de comptabilité vues dans le chapitre 0 (P.6, P.9, P.10) et les modules 1 à 3. Voici les termes spécifiques aux cgroups v2, définis avant utilisation :

- **Hiérarchie** : arborescence unique de cgroups montée sur `/sys/fs/cgroup`. Chaque cgroup est un répertoire ; ses processus sont dans `cgroup.procs`, ses threads dans `cgroup.threads`, ses enfants dans des sous-répertoires. Les limites s'appliquent à chaque niveau et se cumulent le long du chemin.
- **Contrôleur** : fonction du noyau activable par cgroup (`memory`, `cpu`, `io`, `pids`, `cpuset`, `hugetlb`, `freezer`, etc.). `cgroup.controllers` liste ceux **disponibles** dans un cgroup (hérités du parent) ; `cgroup.subtree_control` liste ceux que ce cgroup **active pour ses enfants**.
- **No internal processes** : un cgroup non racine qui distribue des contrôleurs de domaine à ses enfants ne peut pas contenir de processus directs ; ceux-ci doivent être dans des feuilles ou des sous-groupes sans distribution. Sinon, le noyau renvoie `EBUSY` à l'écriture dans `cgroup.procs` parce que la répartition entre le parent et ses enfants serait ambiguë.
- **Mode threaded** : sous-arbre où les threads d'un processus peuvent appartenir à des cgroups différents ; seuls les contrôleurs compatibles threads (typiquement `cpu`, `pids`) y sont autorisés. Le contrôleur `memory` est un contrôleur de **domaine** et n'est pas utilisable en threaded : pour la mémoire, restez en hiérarchie de domaine.
- **Délégation** : donner à un service non-root le droit de gérer un sous-arbre (créer des enfants, écrire leurs limites, y déplacer ses processus) sans donner accès au reste de la hiérarchie ; via `chown` des fichiers de contrôle ou systemd `Delegate=yes`.
- **Namespace de cgroup (`cgroupns`)** : virtuaise la racine visible par un processus. Dans un namespace privé, le conteneur voit son sous-arbre délégué comme `/sys/fs/cgroup` et `0::/` dans `/proc/self/cgroup` ; avec `cgroupns=host`, il voit la hiérarchie réelle de l'hôte, ce qui est un risque d'isolation s'il a des droits d'écriture.
- **Fichiers du contrôleur mémoire** : `memory.current` (usage facturé, hors swap), `memory.max` (limite dure → reclaim puis OOM), `memory.high` (throttling), `memory.low`/`min` (protections), `memory.swap.max` (plafond swap), `memory.stat` (détail par poste), `memory.events` (compteurs d'événements), `memory.peak` (pic), `memory.pressure` (PSI), `memory.reclaim` (reclaim proactif).
- **Reclaim / OOM de cgroup** : sous pression dans le cgroup, le noyau évince d'abord son page cache propre/sale, puis swap l'anonyme si `swap.max` le permet, puis tue un processus du cgroup (ou tout le groupe avec `memory.oom.group`) si `memory.max` ne peut être respecté.
- **Unités et périmètre** : les fichiers `memory.*` s'expriment en octets (suffixes binaires `K`/`M`/`G` acceptés) et comptent les pages **facturées au cgroup** (anon, fichier, shmem, noyau attribué), pas la somme des RSS de ses processus.

Renvois : P.10 du chapitre 0 pour la lecture de `memory.current`/`memory.stat`, module 1 pour la différence entre RSS et comptabilité cgroup, module 5 pour le détail du reclaim et de l'OOM. Si la notion de « contrôleur distribué » reste abstraite, pensez à un budget qu'un parent répartit entre ses enfants : le parent ne dépense pas lui-même le budget qu'il distribue.

Un **cgroup** n'est ni un namespace ni un conteneur : c'est un groupe de processus auquel le noyau applique des **contrôleurs** (mémoire, CPU, I/O, pids, etc.) et dont il tient la comptabilité. En cgroup v2, les groupes forment une hiérarchie unique : chaque processus appartient à une feuille, les limites et les poids se combinent le long du chemin, et un contrôleur doit être activé dans les parents avant de pouvoir être utilisé dans les enfants. La **délégation** permet de laisser un gestionnaire (systemd, runtime de conteneurs, orchestrateur) créer et piloter ses propres sous-groupes sans donner accès à toute la hiérarchie.

Le contrôleur mémoire expose des fichiers qui n'ont pas tous le même rôle : `memory.current` est l'usage courant, `memory.min`/`low` protègent une quantité en cas de pression, `memory.high` déclenche un throttling avant la limite, `memory.max` est la limite dure qui peut mener à l'OOM, et `memory.stat` détaille anon, file, shmem, slab, etc. Comprendre cette différence évite de confondre « protéger » et « plafonner » : `low` influence le reclaim, `max` tue ou refuse l'allocation.

La comptabilité mémoire d'un cgroup inclut des pages de fichier et de la mémoire noyau selon les versions et les réglages ; elle ne se résume pas à la somme des RSS des processus. Un conteneur peut donc voir `memory.current` augmenter à cause du page cache d'un fichier qu'il lit, sans fuite applicative. Le module montre comment lire la hiérarchie, vérifier quel contrôleur s'applique, déléguer proprement et diagnostiquer un dépassement avec `memory.events` plutôt qu'avec le seul `dmesg`.

**Le modèle mental en une image : des budgets imbriqués.** Imaginez une entreprise avec une direction générale (la racine), des départements (`system.slice`, `user.slice`), des services (`nginx.service`) et des équipes (`kubepods...`). Chaque niveau peut fixer un plafond de dépense à ses enfants ; un enfant ne peut jamais dépenser plus que le plus contraignant des plafonds sur son chemin. Un parent qui « distribue » un contrôleur à ses enfants ne dépense pas ce budget lui-même : il le répartit. C'est la règle **no internal processes** : si le parent gardait des processus en plus de ses enfants, on ne saurait pas à qui imputer ce qu'il consomme.

```text
/ (racine, pas de limite directe)
└── app.slice              memory.max = 1 Gio  (plafond global du département)
    ├── svc-a.service      memory.max = 700 Mio, memory.low = 300 Mio
    │     └── 1 processus
    ├── svc-b.service      memory.max = 700 Mio, memory.low = 200 Mio
    │     └── 1 processus
    └── batch.service      memory.max = 700 Mio, memory.min = 100 Mio
          └── 1 processus
```

**Exemple chiffré de limites cumulées.** Dans cet arbre, `svc-a` a sa propre limite de 700 Mio, mais il est aussi soumis au `memory.max=1 Gio` de `app.slice`. Si `svc-a` consomme 500 Mio, `svc-b` 400 Mio et `batch` 300 Mio, la somme demandée est de 1,2 Gio pour un plafond parent de 1 Gio. Le noyau ne peut pas satisfaire tout le monde en RAM : il réclame d'abord les pages récupérables (cache, shmem swappable) dans les enfants, en respectant `batch` (`min=100 Mio`, protégé) puis `svc-a`/`svc-b` (`low` best-effort), et si la pression persiste il peut déclencher un OOM dans `app.slice` (donc tuer un processus d'un enfant) alors qu'aucun enfant n'a atteint ses 700 Mio. **Conséquence de diagnostic** : lire uniquement le `memory.events` du service fautif peut ne rien montrer ; il faut aussi lire celui du parent (`app.slice`), car les événements remontent la hiérarchie. **Erreur fréquente** : additionner les `memory.max` des enfants (2,1 Gio) et croire que le parent peut les honorer simultanément ; le parent reste la borne réelle.

Deux protections à ne pas confondre avec des plafonds : `memory.min` est une garantie dure tant que le parent peut l'honorer (le reclaim ne descend pas sous ce seuil), `memory.low` est une protection best-effort qui cède si la pression augmente ou si plusieurs protégés dépassent le budget. Ni l'une ni l'autre n'empêche un processus de dépasser son propre `memory.max` et d'être tué par l'OOM de son cgroup.

## 4.1 Hiérarchie et contrôleurs

cgroups v2 organise les processus en une **arborescence unique** montée sur `/sys/fs/cgroup`. Chaque cgroup est un répertoire ; ses processus sont listés dans `cgroup.procs` (threads : `cgroup.threads`), et ses enfants dans les sous-répertoires. Les **contrôleurs** (cpu, memory, io, pids, cpuset, hugetlb, freezer, devices via eBPF, etc.) sont listés dans `cgroup.controllers` (disponibles) et activés dans les enfants via `cgroup.subtree_control`.

Règles fondamentales :

- Un contrôleur doit être activé dans `cgroup.subtree_control` d'un parent pour être disponible dans ses enfants ; l'activer dans un parent le rend disponible, pas automatiquement actif pour le parent.
- **No internal processes** (règle par défaut) : un cgroup qui a des contrôleurs activés dans `subtree_control` ne peut pas avoir de processus (hors root) dans `cgroup.procs` ; les processus doivent être dans les feuilles ou dans des cgroups sans contrôleurs distribués. Sinon l'écriture échoue (`EBUSY`) ou les processus sont répartis selon les règles.
- Le **cgroup racine** contient les processus du système et les contrôleurs ; on n'y met généralement pas de limites directes.
- **Threaded mode** : permet des sous-arbres « threaded » où les threads d'un même processus peuvent appartenir à des cgroups différents (utile pour certains runtimes/thread pools) ; les contrôleurs de domaine (memory, cpu, pids, etc.) ne peuvent pas être utilisés dans la partie threaded, seuls les contrôleurs thread (cpu, pids) selon les cas. En pratique, pour la mémoire, on reste en mode domaine.
- **Délégation** : donner à un utilisateur/service le droit de gérer un sous-arbre (chown des fichiers `cgroup.procs`, `cgroup.subtree_control`, `cgroup.controllers` et des fichiers de contrôle aux enfants, ou via systemd `Delegate=`). systemd utilise les cgroups pour chaque service (slice) ; les conteneurs créent leurs propres sous-arbres sous la délégation.

**systemd** : chaque unité a un cgroup `/sys/fs/cgroup/system.slice/<unit>` (ou `user.slice`, etc.) ; les directives `MemoryMax=`, `MemoryHigh=`, `MemoryLow=`, `MemoryMin=`, `MemorySwapMax=`, `CPUQuota=`, `TasksMax=`, `Delegate=`, `KillMode=`, `ManagedOOM*=` configurent les limites. `systemctl set-property <unit> MemoryMax=1G` applique à chaud (et persiste dans `/etc/systemd/system.control`). Les slices permettent de regrouper (par exemple `system.slice/kubepods.slice`). Les runtimes de conteneurs créent des cgroups enfants (souvent via systemd) pour chaque conteneur et chaque pod.

**Sous le capot : kernfs, cgroup et css_set.** Les répertoires de `/sys/fs/cgroup` ne sont pas des répertoires sur disque : ce sont des nœuds **kernfs** générés par le noyau. Chaque cgroup est représenté par un `struct cgroup` ; les tâches sont rattachées via un `css_set` qui contient un `cgroup_subsys_state` par contrôleur actif (mémoire, CPU, io, etc.). Déplacer un processus dans `cgroup.procs` ne change pas son identité : le noyau modifie son `css_set`, puis attache les threads au nouveau cgroup pour chaque contrôleur. Pour un contrôleur comme `memory`, cela a un effet immédiat sur la comptabilité : les pages déjà chargées ne sont pas rétroactivement déplacées vers le nouveau cgroup dans le cas général, mais les allocations suivantes le sont. Pour le CPU ou l'io, les attributs de tâche sont mis à jour au moment de la migration.

La règle **no internal processes** découle du modèle de distribution : un parent qui active `memory` dans `cgroup.subtree_control` ne fait pas de gestion mémoire directe, il répartit la ressource entre ses enfants. Si des processus vivaient à la fois dans le parent et dans un enfant, la part du parent serait ambiguë (le parent et l'enfant se disputeraient la même enveloppe) et les limites hiérarchiques perdraient leur sens. Le noyau refuse donc d'écrire un PID dans le `cgroup.procs` d'un cgroup non racine qui distribue déjà un contrôleur de domaine, avec `EBUSY` ; il faut créer un enfant feuille et y déplacer le processus. Inversement, `memory` (contrôleur de domaine) ne peut pas être activé dans un sous-arbre `threaded` ; seuls des contrôleurs compatibles threads (typiquement `cpu` et `pids`) y fonctionnent.

Voici une hiérarchie minimale et sa lecture :

```text
/ (racine, cgroup.controllers: cpuset cpu io memory pids)
  /system.slice (controllers: cpuset cpu io memory pids)
     subtree_control: +cpu +memory +pids
    /system.slice/nginx.service (contrôleurs actifs : cpu, memory, pids)
       cgroup.procs contient les PID de nginx
    /system.slice/kubepods.slice
       subtree_control: +memory +pids
       /system.slice/kubepods.slice/kubepods-burstable.slice
          /.../kubepods-burstable-pod<uid>.slice
             /.../cri-containerd-<id>.scope  (memory.max écrit ici)
```

Les contrôleurs listés dans `cgroup.controllers` d'un cgroup sont **disponibles** parce que son parent les a activés dans son propre `cgroup.subtree_control` ; ceux que ce cgroup active ensuite dans son `cgroup.subtree_control` deviennent disponibles pour ses enfants. Activer `memory` dans `subtree_control` ne signifie pas que le parent est lui-même soumis à une limite : ça signifie qu'il expose le contrôleur à ses enfants. C'est une source fréquente de confusion quand on cherche où lire `memory.max` : la limite se trouve sur le cgroup cible, pas sur le parent qui a distribué le contrôleur.

**Lecture pas à pas de la hiérarchie.**

1. À la racine `/`, `cgroup.controllers` liste tous les contrôleurs supportés par le noyau (`cpuset cpu io memory pids ...`). La racine a généralement tous les processus du système dans son `cgroup.procs` (ou des processus système) et aucun contrôleur distribué n'y est nécessaire pour qu'un parent puisse les activer.
2. Pour `system.slice`, `cgroup.controllers` indique ce que la racine a bien voulu rendre disponible (par `cgroup.subtree_control`). `system.slice/cgroup.subtree_control` contient `+cpu +memory +pids` : cela signifie que `system.slice` **expose** ces contrôleurs à ses enfants (`nginx.service`, `kubepods.slice`, etc.), pas qu'il s'applique une limite mémoire à lui-même. Le `+` active, le `-` retire (hérité du parent).
3. `system.slice/nginx.service` hérite donc des contrôleurs disponibles ; ses processus sont dans son `cgroup.procs` ; ses fichiers `memory.max`, `memory.high`, etc. sont les limites qui s'appliquent à nginx. Si `nginx.service` distribue à son tour `memory` à un enfant, il ne peut plus contenir de processus directement (règle no internal processes).
4. `kubepods.slice` distribue `memory` et `pids` ; les slices de QoS (`burstable`, `guaranteed`, `besteffort`), puis les slices de pod, puis le scope du conteneur reçoivent le contrôleur et portent les limites. La limite d'un conteneur peut être `memory.max` sur le scope `cri-containerd-<id>.scope`, tandis qu'une limite de pod ou de nœud s'applique au niveau parent : un OOM peut donc survenir au parent alors que l'enfant est sous sa propre limite.
5. Pour savoir ce qui s'applique réellement à un processus, ne lisez pas seulement son cgroup feuille : remontez la chaîne des ancêtres et lisez `memory.max`/`memory.high`/`memory.min` à chaque niveau, ainsi que `cgroup.subtree_control` pour comprendre pourquoi un fichier existe ou non. Si un fichier `memory.*` n'existe pas dans un cgroup, c'est généralement que le contrôleur `memory` n'a pas été activé dans le `subtree_control` du parent (ou que le parent ne l'avait pas disponible).

**Pourquoi un fichier `memory.max` est absent ou une écriture échoue : diagnostic pas à pas.** C'est l'erreur la plus fréquente quand on découvre cgroups v2. Procédez dans cet ordre :

1. Vérifiez le type de montage : `stat -fc %T /sys/fs/cgroup` doit renvoyer `cgroup2fs` ; sinon vous êtes en v1 ou en mode hybride et les noms de fichiers diffèrent (`memory.limit_in_bytes`, etc.).
2. Identifiez le cgroup réel du processus : `cat /proc/<pid>/cgroup` donne `0::/chemin`. Dans un conteneur avec un namespace privé, ce chemin peut être `/` alors que le vrai cgroup hôte est plus profond : faites la lecture depuis l'hôte ou via `systemd-cgls`.
3. Remontez la chaîne des ancêtres depuis `/sys/fs/cgroup` jusqu'au cgroup cible. À chaque niveau, lisez `cgroup.controllers` (ce qui est disponible) et `cgroup.subtree_control` (ce qui est distribué aux enfants). Pour que `memory.max` existe dans le cgroup enfant, il faut que `memory` soit disponible **et** distribué par son parent ; s'il manque à un niveau, le contrôleur n'apparaît pas dans les enfants.
4. Si `memory.max` existe mais que l'écriture dans `cgroup.procs` échoue avec `EBUSY`, le cgroup contient déjà des processus et distribue des contrôleurs à ses enfants : violez la règle no internal processes. Créez un enfant feuille et déplacez-y le processus.
5. Si l'écriture échoue avec `EACCES`, vérifiez les droits du fichier et la délégation ; avec `ENOENT`, le fichier n'existe pas (contrôleur non activé ou mauvais chemin) ; avec `EINVAL`, la valeur ou l'unité est invalide (par exemple `-1` n'est pas accepté partout pour `memory.max` ; la valeur `max` signifie illimité).
6. Si le cgroup est en mode `threaded`, `memory`, contrôleur de domaine, n'est pas disponible ; revenez à une hiérarchie de domaine pour la mémoire.

**Lien avec le diagnostic réel** : avant de conclure qu'une limite « ne fonctionne pas », vérifiez que le processus est bien dans le cgroup que vous lisez (`cat /proc/<pid>/cgroup`), que le contrôleur est distribué à chaque niveau et que vous n'avez pas écrit dans un parent alors que le processus vit dans un enfant. Les trois quarts des « limites ignorées » viennent d'un mauvais cgroup ou d'un `memory.max` écrit dans un autre chemin que celui du processus.

**Namespaces de cgroup.** Un namespace de cgroup (`cgroupns`) virtuaise la racine visible : un processus dans un namespace privé voit son cgroup de délégation comme `/sys/fs/cgroup` et lit `0::/` dans `/proc/self/cgroup`. Le montage `cgroup2` avec `nsdelegate` empêche un processus dans un namespace de remonter ou de modifier des cgroups situés hors de sa racine visible. Un conteneur qui tourne avec le namespace de l'hôte (`--cgroupns=host`) voit la vraie hiérarchie et, s'il a les droits, peut écrire dans les fichiers de contrôle de l'hôte : c'est une brèche d'isolation, pas un raccourci de diagnostic. Pour vérifier ce que voit un processus, comparez `cat /proc/<pid>/cgroup` et `cat /proc/<pid>/mountinfo | grep cgroup2` sur l'hôte et dans le conteneur.

**Commandes de base** :

```bash
mount | grep cgroup
ls /sys/fs/cgroup
cat /sys/fs/cgroup/cgroup.controllers
cat /sys/fs/cgroup/cgroup.subtree_control
cat /proc/self/cgroup
systemd-cgls
systemd-cgtop
```

**Lecture pas à pas des commandes de base.**

- `mount | grep cgroup` : vérifie le type de montage. En v2 pur, on attend `cgroup2 on /sys/fs/cgroup type cgroup2 (...)` ; en mode hybride, vous verrez aussi des montages `cgroup` v1 (`/sys/fs/cgroup/memory`, etc.). Si vous voyez des montages v1 mémoire, les fichiers `memory.max`/`memory.stat` décrits ici ne sont pas au même endroit (v1 utilise `memory.limit_in_bytes`, `memory.usage_in_bytes`, etc.). `stat -fc %T /sys/fs/cgroup` doit renvoyer `cgroup2fs` pour confirmer.
- `ls /sys/fs/cgroup` : montre les cgroups de premier niveau (`system.slice`, `user.slice`, etc.) et les fichiers de la racine (`cgroup.controllers`, `cgroup.subtree_control`, `cgroup.procs`, `cgroup.kill`, etc.).
- `cat /sys/fs/cgroup/cgroup.controllers` : contrôleurs **disponibles** à la racine. S'il manque `memory`, le contrôleur n'est pas compilé/activé dans le noyau ou le montage ne le supporte pas.
- `cat /sys/fs/cgroup/cgroup.subtree_control` : contrôleurs que la racine active pour ses enfants. Le format est une liste précédée de `+`/`-` en écriture, mais la lecture montre les contrôleurs actifs (`cpu memory pids ...`). Piège : un contrôleur listé dans `cgroup.controllers` n'est pas forcément dans `subtree_control` ; c'est `subtree_control` qui détermine ce que verront les enfants.
- `cat /proc/self/cgroup` : chemin logique du processus courant, au format `0::/chemin`. Dans un conteneur avec cgroupns privé, vous verrez souvent `0::/` même si, sur l'hôte, le processus est dans `/kubepods.slice/...`. C'est le décalage de point de vue qui piège le plus souvent.
- `systemd-cgls` : affiche l'arbre des cgroups et les processus qu'ils contiennent. Utile pour trouver le cgroup réel d'un service ou d'un conteneur ; `systemd-cgtop` affiche un classement dynamique par consommation (mémoire, CPU, I/O) mais ses chiffres sont agrégés et rafraîchis périodiquement, pas une source de vérité pour un diagnostic fin.

## 4.2 Le contrôleur mémoire : fichiers et sémantique

Dans un cgroup v2 avec le contrôleur `memory` activé :

| Fichier | Rôle |
|---|---|
| `memory.current` | Consommation actuelle (anon, file, shmem, slab comptabilisé, etc., selon les postes de `memory.stat`) |
| `memory.peak` | Pic observé depuis la création (utile pour dimensionner, à remettre à zéro par écriture si supporté) |
| `memory.max` | Limite dure : au-delà, reclaim puis OOM dans le cgroup |
| `memory.high` | Seuil de throttling : au-delà, reclaim plus agressif et ralentissement des allocations (pas d'OOM direct) |
| `memory.low` | Protection « best-effort » contre le reclaim des parents, tant que la pression reste sous le seuil |
| `memory.min` | Protection dure : la mémoire du cgroup n'est pas récupérée tant que cette quantité est disponible |
| `memory.swap.max` | Limite de swap pour le cgroup (défaut hérité/illimité selon parent) |
| `memory.swap.current` / `memory.swap.peak` | Usage et pic de swap |
| `memory.events` | Compteurs d'événements : `low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill` |
| `memory.events.local` | Événements du cgroup seul (sans les descendants) |
| `memory.stat` | Détail : `anon`, `file`, `kernel`, `kernel_stack`, `pagetables`, `slab`, `slab_reclaimable`, `slab_unreclaimable`, `sock`, `shmem`, `zswap`, `zswapped`, `file_mapped`, `file_dirty`, `file_writeback`, `anon_thp`, `shmem_thp`, `inactive_anon`, `active_anon`, `inactive_file`, `active_file`, `unevictable`, `workingset_*`, `pgfault`, `pgmajfault`, `pgrefill`, `pgscan`, `pgsteal`, `pgactivate`, `pgdeactivate`, `pglazyfree`, `pglazyfreed`, `thp_fault_alloc`, `thp_collapse_alloc`, `hugetlb`, etc. |
| `memory.numa_stat` | Répartition par nœud (`anon`, `file`, `kernel`, `shmem`, `unevictable`, `slab`, etc.) |
| `memory.oom.group` | Si `1`, le noyau tue tout le cgroup plutôt qu'un seul processus lors d'un OOM cgroup (utile pour pods) |
| `memory.reclaim` | Fichier d'écriture : demander un reclaim proactif d'un nombre d'octets (noyau 6.1+) |
| `memory.pressure` | PSI du cgroup (`some`, `full`) |
| `memory.zswap.*` / `memory.swap.high` | Selon version : gestion zswap et throttling swap |
| `memory.oom_control` (v1) | N'existe pas en v2 ; utiliser `memory.events`, `memory.oom.group`, `cgroup.freeze`/`cgroup.kill` |

**Comptabilité** : `memory.current` inclut la mémoire des processus (anon, file mappé, shmem, piles, tables de pages, slab associés, sockets, etc.) selon les règles du noyau. Le page cache est compté dans le cgroup qui a amené la page (ou celui qui l'a allouée), avec des subtilités : un fichier lu par un conteneur peut être compté dans son cgroup puis réattribué/changé lors de l'éviction ou du chargement par un autre. Les pages `shmem` sont comptées dans le cgroup créateur ; c'est pourquoi un volume `/dev/shm` partagé ou des `tmpfs` peuvent créer des surprises entre conteneurs. Le slab et les structures noyau sont partiellement comptés (`kernel`, `slab`, `sock`, `pagetables`) ; `memory.stat` détaille.

**Lire `memory.stat` sans additionner n'importe quoi.** Un relevé réel ressemble à ceci (octets) :

```text
anon                 314572800   # 300 Mio anonymes (tas, piles, mmap privés)
file                 209715200   # 200 Mio de page cache fichier, shmem inclus
kernel                83886080   # 80 Mio de mémoire noyau comptabilisée
kernel_stack           2097152   # 2 Mio de piles noyau des threads
pagetables              4194304   # 4 Mio de tables de pages
slab                   5242880   # 5 Mio de slab attribué à ce cgroup
sock                    131072   # 128 Kio de structures/buffers de sockets
shmem                 104857600   # 100 Mio de tmpfs/shmem, déjà compris dans `file`
file_mapped             1048576   # 1 Mio de page cache réellement mappé
file_dirty              262144   # 256 Kio sales à écrire
file_writeback               0
inactive_anon        104857600
active_anon          209715200
inactive_file        104857600   # candidat idéal au reclaim (propre, froid)
active_file           52428800
unevictable                  0
thp_fault_alloc              0
```

**Lecture pas à pas du relevé `memory.stat`.**

1. Commencez par les trois grands postes : `anon` (300 Mio), `file` (200 Mio) et `kernel` (80 Mio). Leur somme (580 Mio) donne l'ordre de grandeur de `memory.current`, aux postes et arrondis près. Si `memory.current` est très différent, vérifiez si des postes récents du noyau (zswap, hugetlb, etc.) existent dans votre version.
2. Dans `file`, repérez `shmem` (~100 Mio) : c'est une **partie** de `file`, pas un ajout. Les pages tmpfs ne sont pas adossées à un disque mais restent comptées dans le cache fichier pour le reclaim. Calculez le « file non-shmem » comme `file - shmem` (100 Mio) si vous voulez la part de vrai page cache disque.
3. Dans `kernel`, repérez les sous-postes : `slab` (~5 Mio), `sock` (~128 Kio), `pagetables` (~4 Mio), `kernel_stack` (~2 Mio) sont déjà inclus dans `kernel` (~80 Mio). La différence `kernel - (slab + sock + pagetables + kernel_stack)` correspond à d'autres allocations noyau facturées (structures de pages, buffers, etc. selon les compteurs disponibles). Ne les additionnez pas à `kernel`.
4. Regardez les listes LRU : `inactive_anon` (~100 Mio), `active_anon` (~200 Mio), `inactive_file` (~100 Mio), `active_file` (~50 Mio). `inactive_file` propre est le candidat idéal au reclaim : si `memory.current` approche `memory.max` avec beaucoup d'`inactive_file`, le noyau pourra évincer sans OOM. Si `anon` domine et que `swap.max=0`, la récupération est beaucoup plus limitée.
5. Vérifiez `file_dirty` (~256 Kio) et `file_writeback` (0) : des pages sales bloquent l'éviction jusqu'à leur écriture. Un `file_dirty` élevé qui persiste sous `memory.max` explique un cgroup bloqué sur le reclaim alors qu'il a du « cache ».
6. Les compteurs `pgfault`, `pgmajfault`, `pgscan`, `pgsteal`, `thp_fault_alloc`, etc. sont **cumulatifs depuis la création du cgroup**. Lisez-les en delta entre deux relevés, jamais comme une valeur instantanée ; un `pgscan` élevé qui augmente en continu avec un `pgsteal` faible signale un thrashing ou un working set trop grand.

Trois règles de lecture évitent 90 % des erreurs. D'abord, `shmem` est un **sous-ensemble** de `file` : additionner `anon + file + shmem` double les pages tmpfs. Ensuite, `slab`, `sock`, `pagetables` et `kernel_stack` sont déjà compris dans `kernel` (et `memory.current` agrège anon + file + kernel, aux arrondis et postes près) ; additionner le détail et le total double une partie du noyau. Enfin, `memory.current` ne contient pas le swap : l'usage total d'un cgroup pour l'anonyme est borné par `memory.max` en RAM et par `memory.swap.max` pour la partie swappée ; le swap courant se lit dans `memory.swap.current`. Un cgroup avec `memory.max=200M` et `memory.swap.max=0` ne peut donc pas conserver plus de 200 Mio d'anonyme vivant et tuera un processus dès que l'anonyme approche la limite, alors qu'un `memory.swap.max=200M` lui permet de conserver jusqu'à 200 Mio d'anonyme en RAM et 200 Mio en swap, soit 400 Mio d'anonyme vivant au total, au prix d'I/O de swap.

Le reclaim décide à partir des listes `inactive_file`/`active_file` et `inactive_anon`/`active_anon` ; `workingset_refault_file` et `workingset_refault_anon` comptent les pages récupérées puis rechargées, signe que le working set dépasse la limite ou que le reclaim a évincé des pages encore utiles. `file_dirty` et `file_writeback` exposent le cache en attente d'écriture : s'ils persistent près de la limite, le cgroup peut être bloqué en reclaim et déclencher du PSI ou un OOM alors que la majorité du compteur est classée `file` récupérable. Les compteurs `pgscan`, `pgsteal`, `pgfault`, `pgmajfault` sont cumulatifs depuis la création du cgroup ; lisez-les en delta.

**Arbre de décision quand `memory.current` approche `memory.max`.** Un chiffre proche de la limite ne dit pas à lui seul s'il faut s'alarmer. Déroulez ces vérifications dans l'ordre :

1. **Composition** : lisez `memory.stat` et calculez les grands postes `anon`, `file` (dont `shmem`) et `kernel`. Si `file - shmem` propre et `inactive_file` dominent, une grande partie est évincable presque gratuitement. Si `anon` ou `shmem` dominent sans swap, la marge réelle est faible.
2. **Pages sales** : regardez `file_dirty` et `file_writeback`. Un cache propre est évincable ; un cache sale ne l'est qu'après écriture disque. Si `file_dirty` reste haut, la pression peut bloquer sur le stockage plus que sur la RAM.
3. **Événements et pression** : lisez `memory.events` en delta (`max`, `oom`, `oom_kill`) et `memory.pressure` (`some`/`full`). Des `max` qui augmentent sans `oom` signifient que le noyau a dû réclamer ; un `full` élevé signifie que les tâches attendent réellement.
4. **Swap** : lisez `memory.swap.current` et `memory.swap.max`. Si le swap est à zéro ou saturé, l'anonyme n'a nulle part où aller ; si le swap est actif, un `memory.current` stable peut cacher des swap-in/swap-out coûteux (`memory.pressure` monte, `pgmajfault` augmente).
5. **Hiérarchie** : remontez les parents et vérifiez leurs `memory.max`/`high`/`min` et leurs événements. Un cgroup tué peut avoir été victime d'une limite parent ou d'un OOM de parent alors qu'il avait de la marge.
6. **Action** : si la mémoire non récupérable est sous le pic normal et que la pression est nulle, ne changez rien ; si `anon`/`shmem` approchent la limite, réduisez le working set ou corrigez la limite avec une marge ; si `file_dirty` sature, corrigez le débit d'écriture ou le stockage ; si seulement `high` déclenche du throttling, ajustez `high` avant de toucher à `max`.

**Exemple chiffré de lecture complète.** Limite `memory.max=256M`, `memory.current=250M`. `memory.stat` indique `anon=120M`, `file=100M` dont `shmem=40M`, `kernel=30M`. Part récupérable en RAM : `file - shmem = 60M` de cache disque, plus éventuellement du shmem si le swap est autorisé. Si `swap.max=0`, les seuls 40M de shmem ne sont pas récupérables sans swap (ils peuvent rester en RAM et bloquer le reclaim), donc la mémoire non évincable immédiatement est `120 + 40 + 30 = 190M`, et il reste 60M de cache évincable. Le prochain pic d'anonyme de 70M évincera les 60M de cache puis atteindra `max` : `memory.events max` augmentera, puis l'OOM surviendra si l'anonyme continue de croître. À l'inverse, avec `file=100M` entièrement propre et non shmem et `anon=120M`, les 100M de cache sont évincables : le cgroup peut rester « plein » à 250M sans OOM tant que l'anonyme ne grossit pas. C'est exactement la différence entre « plein de cache » et « plein de mémoire vivante ».

**Événements et propagation hiérarchique.** `memory.events` agrège les événements du cgroup **et de ses descendants** ; `memory.events.local` ne compte que ceux du cgroup lui-même. Si un pod contient plusieurs conteneurs, l'OOM d'un conteneur incrémente `oom`/`oom_kill` dans le cgroup du conteneur, puis remonte dans le pod et dans les ancêtres. C'est souvent la seule trace après redémarrage : un conteneur tué et recréé peut avoir disparu avant votre enquête, mais le cgroup parent et `dmesg` gardent la trace. `memory.peak` suit le maximum atteint depuis la création ; il faut le remettre à zéro (par écriture `0`, si supporté) après une mise en service ou un changement de charge pour éviter qu'un ancien pic ne fausse indéfiniment l'analyse. `memory.events high` comptabilise les épisodes de throttling par `memory.high` : un compteur qui ne cesse d'augmenter en heures creuses signale un seuil mal placé ou une fuite.

**Hiérarchie** : les limites d'un enfant s'appliquent en plus de celles du parent ; un parent avec `memory.max` bas peut déclencher un OOM de ses descendants même si l'enfant a de la marge. `memory.low`/`min` protègent contre le reclaim exercé par les **ancêtres** ; ils ne protègent pas contre le dépassement de sa propre `memory.max`. `memory.high` est souvent plus utile qu'un `max` dur pour lisser la pression sans tuer, mais il peut throttler fortement.

**Exemple de création manuelle** (machine de test, root) :

```bash
cd /sys/fs/cgroup
echo '+memory' > cgroup.subtree_control
mkdir demo
echo '200M' > demo/memory.high
echo '256M' > demo/memory.max
echo '0' > demo/memory.swap.max
echo $$ > demo/cgroup.procs
# vérifier :
cat /proc/self/cgroup
cat demo/memory.current demo/memory.stat | head
```

**Lecture pas à pas de la création manuelle.**

- `cd /sys/fs/cgroup` puis `echo '+memory' > cgroup.subtree_control` : active `memory` pour les enfants de la racine. Le `+` ajoute le contrôleur sans retirer les autres ; l'écriture échoue si `memory` n'est pas dans `cgroup.controllers`, si le shell n'est pas root, ou si la règle no internal processes est violée (rare, la racine est traitée spécialement). Piège : ne faites pas cela à l'aveugle sur une racine de production ; les gestionnaires systemd/runtime le font déjà pour leurs sous-arbres.
- `mkdir demo` : crée le cgroup ; les fichiers `memory.current`, `memory.stat`, etc. apparaissent aussitôt parce que `memory` est disponible pour les enfants de la racine. L'écriture de `200M`/`256M` utilise les suffixes binaires du noyau (M = 1 024²). `echo '0' > demo/memory.swap.max` interdit le swap du cgroup : combiné à `memory.max=256M`, l'anonyme ne peut pas dépasser ~256 Mio et l'OOM cgroup survient dès que le reclaim ne suffit plus.
- `echo $$ > demo/cgroup.procs` : déplace le shell courant (`$$` est son PID) dans `demo`. **Tous les processus qu'il lancera ensuite hériteront de ce cgroup**. C'est pratique pour un test mais dangereux si le shell est votre shell de connexion : vous restez dans `demo` jusqu'à en sortir ; les processus shell existants ne sont pas déplacés, seul le shell et ses futurs enfants. Pour un test propre, utilisez un sous-shell `bash -c '...'` ou `systemd-run --scope` qui crée un cgroup transitoire et le nettoie.
- `cat /proc/self/cgroup` : doit montrer `0::/demo` (ou le chemin avec les slices systemd si vous êtes passé par systemd). `cat demo/memory.current` : lit le chiffre courant en octets (pas en Mio), comparez-le à la limite. `cat demo/memory.stat | head` : montre les postes ; `head` tronque, ne croyez pas que les compteurs importants sont forcément dans les 10 premières lignes. Pour un relevé ciblé, utilisez `grep -E '^(anon|file|shmem|slab|inactive_file|active_file) '`.

**Attention** : écrire `$$` dans `cgroup.procs` déplace le shell courant (et ses futurs enfants) dans `demo` ; pour un test, utilisez un sous-shell ou `systemd-run --scope -p MemoryMax=256M` et nettoyez ensuite (`rmdir demo` après avoir déplacé les processus). `systemd-run --user` ou `--scope` simplifie la création et la suppression.

**Nettoyage et `cgroup.kill`** : supprimer un cgroup vide (`rmdir`), ou écrire `1` dans `cgroup.kill` pour tuer tous les processus du sous-arbre (noyau 5.14+), utile pour un runtime, mais brutal. `cgroup.freeze` (1/0) gèle les tâches du cgroup (utilisé pour le checkpoint/restore et la gestion d'incidents).

## 4.3 Délégation, runtimes et conteneurs

**Délégation** : pour qu'un service non-root puisse créer des cgroups enfants (par exemple un runtime de conteneurs rootless), le parent doit déléguer : `chown` du répertoire et des fichiers de contrôle à l'utilisateur, et l'utilisateur peut alors écrire `cgroup.subtree_control` et créer des sous-cgroupes. systemd `Delegate=yes` configure cela pour une unité ; le service doit avoir les droits sur les fichiers (`cgroup.procs`, `cgroup.threads`, `cgroup.subtree_control`, `cgroup.controllers` et les fichiers de contrôle des enfants). Les contrôleurs disponibles dans le sous-arbre dépendent de ce que le parent a activé ; la délégation ne donne pas accès à des contrôleurs non activés.

**Portée exacte de la délégation.** Donner les droits sur le répertoire délégué ne donne pas les droits sur le parent ni sur la racine : un service délégaté peut créer des enfants sous son propre cgroup, écrire leurs limites (`memory.max`, `memory.high`, etc.), y déplacer ses processus et utiliser `cgroup.kill` ou `cgroup.freeze` dans ce sous-arbre, mais ne peut pas élargir `cgroup.controllers` au-delà de ce que son parent a activé ni remonter ses tâches. Avec systemd, `Delegate=yes` (ou `Delegate=memory pids` pour restreindre) chown le répertoire de l'unité et les fichiers nécessaires ; sur les versions récentes, `DelegateSubgroup=group` place le processus principal dans un sous-cgroup `group` pour que l'unité elle-même puisse distribuer les contrôleurs sans violer la règle *no internal processes*. Un service qui utilise ce mode doit donc créer ses sous-cgroupes sous `group`, pas directement dans le cgroup de l'unité. Les étapes manuelles équivalentes consistent à créer un cgroup parent, activer les contrôleurs dans son `subtree_control`, puis `chown` récursivement la propriété du répertoire et des fichiers de contrôle à l'utilisateur cible ; vérifiez toujours avec `ls -l` et un test d'écriture réel, car un `chown` incomplet produit des `EACCES` trompeurs.

Les runtimes de conteneurs s'appuient sur ce contrat. Avec le driver systemd de kubelet/containerd, les cgroups sont créés sous forme d'unités/scopes transitoires gérés par systemd (`kubepods.slice`, puis `kubepods-burstable.slice`, puis un scope par pod), ce qui garantit que systemd et le runtime ne se marchent pas dessus et que les limites survivent aux redémarrages du runtime. Avec le driver `cgroupfs`, le runtime crée directement les répertoires sous le cgroup du pod ; cela fonctionne mais se combine mal avec la gestion systemd et complique la délégation, d'où la recommandation d'utiliser `systemd` sur cgroup v2. Dans les deux cas, le runtime écrit les limites dans le cgroup du conteneur, déplace le processus dans `cgroup.procs`, puis un namespace de cgroup permet au processus de voir ce sous-arbre comme sa racine. En rootless, l'utilisateur doit avoir reçu une délégation systemd (`systemd-run --user` ou un scope délégué) et un namespace utilisateur pour que `UID 0` dans le conteneur puisse écrire les fichiers de contrôle sans être root sur l'hôte.

**Docker/containerd** : chaque conteneur a son cgroup (souvent `/sys/fs/cgroup/system.slice/docker-<id>.scope` ou `kubepods.slice/...`), avec les limites passées (`--memory`, `--memory-swap`, `--memory-reservation`, `--oom-kill-disable` déconseillé). Le runtime écrit les limites, place le processus dans le cgroup et monte un namespace de cgroup (`cgroupns`) pour que le conteneur voie son propre sous-arbre. **Attention** : si vous montez `/sys/fs/cgroup` dans le conteneur avec `cgroupns=host`, le conteneur voit la hiérarchie de l'hôte et peut tenter de la modifier ; privilégiez les namespaces privés et les droits minimaux.

**Kubernetes** : le kubelet crée des cgroups pour les pods et les conteneurs, configure `memory.min/low` selon les requests (selon les fonctionnalités et la QoS), `memory.max` selon les limites, et utilise `memory.oom.group=1` pour les pods (selon configuration). Le détail est au Module 7.

**Pourquoi cgroups v2** : hiérarchie unique, règles cohérentes, contrôleurs modernes (PSI, `memory.high`, `memory.reclaim`, PSI par cgroup, Zoom), meilleure délégation, `cgroup.kill`, `memory.oom.group`. Les distributions modernes utilisent v2 par défaut ; en mode hybride, certaines fonctions manquent. Vérifiez `stat -fc %T /sys/fs/cgroup` (`cgroup2fs`) et `mount`.

## 4.4 TP 4 : Créer, déléguer et limiter un cgroup v2

**Objectif** : manipuler un cgroup v2 en toute sécurité sur une machine de test, lire ses compteurs et comprendre la délégation.

**Étape 1 : Inspection**. Relevez `cat /proc/self/cgroup`, `systemd-cgls`, `cat /sys/fs/cgroup/cgroup.controllers`, `cat /sys/fs/cgroup/cgroup.subtree_control`, `cat /sys/fs/cgroup/cgroup.type`. Vérifiez que c'est bien cgroup v2 (`stat -fc %T /sys/fs/cgroup`).

**Étape 2 : Création simple avec systemd-run** (plus sûr que manipuler le cgroup racine) :

```bash
systemd-run --scope --unit=memdemo -p MemoryMax=256M -p MemoryHigh=200M -p MemorySwapMax=0 \
  bash -c 'cat /proc/self/cgroup; sleep 60'
systemctl show memdemo.scope -p ControlGroup -p MemoryMax -p MemoryHigh -p MemorySwapMax
```

Dans un autre terminal pendant le `sleep`, trouvez le cgroup (`systemd-cgls` ou `systemctl show -p ControlGroup memdemo.scope`) et lisez `memory.current`, `memory.stat`, `memory.events`, `memory.pressure`. Créez un sous-cgroup si vous le souhaitez (avec `Delegate=yes` ou en root) et activez `+memory` dans `subtree_control`.

**Étape 3 : Limites en action**. Dans un sous-cgroup avec `memory.max=256M`, lancez un programme qui alloue 128 Mo puis 256 Mo, observez `memory.current`, `memory.events` (`high`/`max`), `memory.pressure`, `memory.peak`. Testez `memory.high` plus bas que `max` pour voir le throttling. Testez `memory.oom.group=1` et plusieurs processus dans le cgroup.

**Étape 4 : Délégation**. Créez un utilisateur de test ou utilisez un utilisateur non privilégié, configurez un cgroup parent avec `Delegate=yes` (ou `chown` manuel), vérifiez que l'utilisateur peut créer un enfant et écrire `memory.max` dans cet enfant, mais pas dans le parent non délégué. Notez les erreurs (`EACCES`, `EBUSY` si processus internes).

**Étape 5 : Nettoyage**. Quittez le scope, vérifiez que le cgroup est vide, supprimez-le (`rmdir` ou `systemctl stop memdemo.scope`). Ne laissez pas de limites ou de processus orphelins.

**But de chaque étape et résultat à comprendre.**

- **Étape 1** : prendre la photo de l'état initial (type de cgroup, contrôleurs disponibles, position du shell). Sans cette étape, on ne sait pas si un échec vient du noyau (v1/hybride), du montage ou d'un contrôleur non distribué. Vous devez pouvoir dire si `/sys/fs/cgroup` est `cgroup2fs` et citer les contrôleurs disponibles à la racine.
- **Étape 2** : créer un scope systemd avec des limites est la méthode la plus sûre pour un TP, car systemd gère la hiérarchie, la délégation et le nettoyage. `systemd-run --scope` exécute la commande dans un cgroup transitoire ; `--unit=memdemo` crée l'unité `memdemo.scope`, interrogeable via `systemctl show memdemo.scope`. Regardez `ControlGroup` pour obtenir le chemin réel, puis lisez `memory.current`, `memory.stat`, `memory.events`, `memory.pressure`. Comprenez que `MemoryHigh=200M` et `MemoryMax=256M` sont traduits en `memory.high` et `memory.max` dans le cgroup du scope.
- **Étape 3** : observer la différence entre **ralentir** et **tuer**. Avec `memory.high` bas, le programme ralentit (allocations freinées, `memory.events high` augmente) mais n'est pas tué tant que `memory.max` n'est pas franchi. Avec une demande qui dépasse `memory.max` et `swap.max=0`, le reclaim échoue, `memory.events` incrémente `max` puis `oom`/`oom_kill`, et le processus disparaît (code 137 dans systemd). Si plusieurs processus sont dans le cgroup, testez `memory.oom.group=1` : tout le groupe est tué au lieu d'une seule victime. Vous devez savoir lire la chronologie dans `memory.events` (cumulatif) et `memory.pressure`.
- **Étape 4** : tester la **délégation** et ses limites. Un utilisateur à qui l'on a donné un sous-arbre peut créer des enfants et écrire leurs limites, mais ne peut pas modifier le parent non délégué ni activer un contrôleur que le parent n'a pas distribué. Les erreurs typiques sont `EACCES` (droits insuffisants sur un fichier) et `EBUSY` (tentative de placer un processus dans un cgroup qui distribue des contrôleurs). Vous devez savoir à quel niveau créer le cgroup et quels fichiers `chown`/`Delegate=` couvrent.
- **Étape 5** : nettoyer complètement. Un cgroup ne peut pas être supprimé (`rmdir` → `EBUSY`) s'il contient encore des processus ou des sous-cgroupes. Vérifiez `cgroup.procs` vide et l'absence d'enfants ; `systemctl stop`/`--collect` nettoie les scopes systemd. L'objectif est d'éviter de laisser des limites actives sur un shell ou des processus orphelins.

**Grille de résultats du TP 4.** Consignez les valeurs relevées dans ce tableau et justifiez chaque écart :

| Observation | Étape 2 (`memory.high=200M`, `max=256M`) | Étape 3 (demande 300M, `oom.group=1`) | Ce qu'il faut savoir expliquer |
|---|---|---|---|
| `systemctl show -p ControlGroup` | chemin réel du scope | même type de chemin | Pourquoi `/proc/self/cgroup` dans un conteneur peut différer |
| `memory.current` vs `memory.max` | reste sous 256M, oscille | atteint 256M avant l'OOM | Un usage proche de `max` avec du cache n'est pas forcément une alerte |
| `memory.high` / `memory.max` effectifs | 209715200 / 268435456 octets | inchangés | Les suffixes `M` sont binaires (1 024²) |
| `memory.events` (`high`, `max`, `oom`, `oom_kill`) | `high` augmente le premier | `max` puis `oom`/`oom_kill` | Chronologie : `high` n'est pas une erreur ; `oom` est local à la contrainte |
| `memory.pressure` | `some` monte dès le throttling | `full` peut apparaître avant l'OOM | PSI mesure l'attente réelle, pas l'occupation |
| `memory.stat` (`anon`, `file`, `inactive_file`) | `anon` domine | `anon` ≈ la limite, `file` résiduel | L'anonyme sans swap n'est pas récupérable |
| Code de sortie / statut | service encore vivant | `137`/`KILL`, événement OOM | `137 = 128 + 9` (SIGKILL) ; corréler avec les événements |
| Nettoyage | `cgroup.procs` vide, `rmdir` OK | cgroup vide après arrêt | Un cgroup non vide ne peut pas être supprimé |

**Critères de réussite** : vous savez créer un cgroup, activer un contrôleur pour ses enfants, déléguer, lire les compteurs et expliquer `memory.high` vs `memory.max`.

### Programme et commandes prêts à copier

Ce programme alloue et touche un nombre configurable de MiB, puis attend. Il sert à peupler un cgroup et à lire ses compteurs pendant qu'il est vivant.

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

int main(int argc, char **argv) {
    size_t mb = argc > 1 ? strtoul(argv[1], NULL, 10) : 128;
    int hold = argc > 2 ? atoi(argv[2]) : 30;
    char **chunks = calloc(mb, sizeof(*chunks));
    if (!chunks) { perror("calloc"); return 1; }
    for (size_t i = 0; i < mb; i++) {
        chunks[i] = malloc(1UL << 20);
        if (!chunks[i]) { perror("malloc"); return 1; }
        memset(chunks[i], 1, 1UL << 20);
        if ((i + 1) % 32 == 0) printf("%zu MiB touchés\n", i + 1);
    }
    printf("pid=%d maintenu %d s\n", getpid(), hold);
    fflush(stdout);
    sleep(hold);
    return 0;
}
```

**Lecture pas à pas du programme `cgalloc`.**

1. `mb` est le nombre de Mio à allouer (par défaut 128), `hold` la durée d'attente en secondes. `chunks = calloc(mb, sizeof(*chunks))` réserve un tableau de pointeurs pour conserver les blocs alloués jusqu'à la fin : sans ce tableau, le compilateur ou l'allocateur pourrait réutiliser/libérer les blocs et le test ne maintiendrait pas la pression.
2. Pour chaque MiB, `malloc(1UL << 20)` demande 1 Mio ; au-delà du seuil `M_MMAP_THRESHOLD` de glibc (souvent 128 Kio), chaque allocation est un `mmap` anonyme privé distinct. `memset(chunks[i], 1, 1UL << 20)` **touche toutes les pages** : c'est ce qui transforme les VMA en pages résidentes et déclenche la facturation dans le cgroup (`anon`). Sans `memset`, `memory.current` bougerait à peine.
3. Le message tous les 32 Mio permet de suivre la progression pendant que vous lisez `memory.current` ; `fflush(stdout)` évite que la sortie soit bufferisée et invisible dans les logs. Le `sleep(hold)` garde le processus vivant pour l'inspection ; une fois le programme terminé, ses pages sont libérées et `memory.current` chute (si le cgroup n'a pas d'autre usage).
4. Dans un cgroup avec `memory.high=180M` et `memory.max=256M`, le programme demande 220 Mio : vers 180 Mio, le noyau commence à throttler et à réclamer ; le programme peut encore progresser jusqu'à 256 Mio, mais lentement. Si la demande dépasse 256 Mio sans swap, le reclaim ne peut pas satisfaire l'allocation : OOM cgroup, processus tué. Vous devez observer `memory.events high` avant `max`, `max` avant `oom`, et `memory.pressure` augmenter dès le throttling.

Compilez, créez un scope systemd limité, puis inspectez le cgroup :

```bash
gcc -O2 -Wall -Wextra -o /tmp/cgalloc /tmp/cgalloc.c
sudo systemd-run --unit=cgdemo --collect \
  -p MemoryHigh=180M -p MemoryMax=256M -p MemorySwapMax=0 \
  /tmp/cgalloc 220 60
CG=$(systemctl show -p ControlGroup --value cgdemo.service | sed 's#^/##')
echo "/sys/fs/cgroup/$CG"
for f in memory.current memory.peak memory.high memory.max memory.events memory.pressure; do
  echo "== $f =="
  cat "/sys/fs/cgroup/$CG/$f"
done
grep -E 'anon |file |shmem |slab |inactive_file |active_file' "/sys/fs/cgroup/$CG/memory.stat"
sudo systemctl stop cgdemo.service
```

**Lecture pas à pas des commandes du TP.**

- `gcc ... -o /tmp/cgalloc /tmp/cgalloc.c` compile le programme. `systemd-run --unit=cgdemo --collect -p MemoryHigh=180M -p MemoryMax=256M -p MemorySwapMax=0 /tmp/cgalloc 220 60` lance un service transitoire nommé `cgdemo.service` qui s'exécute dans son propre cgroup, avec `memory.high=180M`, `memory.max=256M`, `memory.swap.max=0`, et demande 220 Mio pendant 60 s. `--collect` nettoie automatiquement l'unité après son arrêt, mais pas avant que vous ayez lu les compteurs. L'option `-p MemorySwapMax=0` est importante : sans elle, un swap hérité du parent pourrait absorber l'anonyme et masquer l'OOM.
- `CG=$(systemctl show -p ControlGroup --value cgdemo.service | sed 's#^/##')` récupère le chemin réel du cgroup (sans le `/` initial) et `echo "/sys/fs/cgroup/$CG"` l'affiche. Piège : le chemin peut contenir des slices (`system.slice/cgdemo.service`), ne le reconstruisez pas à la main. Si `CG` est vide, l'unité n'a pas démarré ; lisez `systemctl status cgdemo`.
- La boucle `for f in memory.current memory.peak memory.high memory.max memory.events memory.pressure; do ...` lit chaque fichier et imprime son contenu. `memory.high` et `memory.max` montrent les limites effectives en octets (200M s'affiche `209715200` etc.) ; `memory.current` l'usage courant ; `memory.peak` le maximum atteint ; `memory.events` les compteurs d'événements (agrégés avec les descendants) ; `memory.pressure` les lignes `some`/`full`.
- `grep -E 'anon |file |shmem |slab |inactive_file |active_file' "/sys/fs/cgroup/$CG/memory.stat"` : affiche la composition. Avec `cgalloc`, `anon` doit dominer ; si `file` domine, le programme n'a pas encore touché les pages ou le cgroup contient autre chose. Les motifs incluent l'espace après le nom pour éviter de matcher `anon_thp`, etc. ; adaptez-les selon votre version.
- `sudo systemctl stop cgdemo.service` arrête le service et libère la mémoire ; vérifiez que le cgroup disparaît ou est vide. Si vous ajoutez `-p MemoryOOMGroup=yes` et demandez 300 Mio, le noyau tue tout le cgroup ; `memory.events` montre `oom_group_kill` (selon version) et `systemctl status` un code 137. Piège : si le programme termine avant que vous lisiez les compteurs (durée `hold` trop courte), `memory.current` sera retombé à zéro ; utilisez une durée suffisante ou lisez en continu.

`memory.max=256M` est la limite dure ; `memory.high=180M` déclenche le reclaim et le throttling avant d'atteindre `max`. Le programme demande 220 MiB : il doit ralentir autour de `high`, mais peut encore progresser jusqu'à `max`. Regardez `memory.events` (`high`, `max`) augmenter. Pour tester `memory.oom.group=1`, ajoutez `-p MemoryOOMGroup=yes` et une demande supérieure à `max` (par exemple `300`) : le noyau tue alors tout le cgroup plutôt qu'un seul processus.

Si `systemd-run` n'est pas disponible (conteneur sans systemd), créez le cgroup à la main sur une machine de test :

```bash
sudo mkdir -p /sys/fs/cgroup/cgdemo
echo '+memory' | sudo tee /sys/fs/cgroup/cgroup.subtree_control
echo 256M | sudo tee /sys/fs/cgroup/cgdemo/memory.max
echo 180M | sudo tee /sys/fs/cgroup/cgdemo/memory.high
echo 0 | sudo tee /sys/fs/cgroup/cgdemo/memory.swap.max
sudo sh -c 'echo $$ > /sys/fs/cgroup/cgdemo/cgroup.procs; exec /tmp/cgalloc 220 60'
```

**Lecture pas à pas de la variante manuelle.**

- `sudo mkdir -p /sys/fs/cgroup/cgdemo` crée le cgroup sous la racine. Il faut d'abord que `memory` soit activé dans `/sys/fs/cgroup/cgroup.subtree_control` (commande suivante) pour que les fichiers `memory.*` apparaissent dans `cgdemo`. Piège : si vous créez un cgroup sous un slice qui n'a pas `+memory` dans son `subtree_control`, le répertoire existe mais les fichiers mémoire peuvent manquer ou l'écriture échoue.
- `echo '+memory' | sudo tee /sys/fs/cgroup/cgroup.subtree_control` : le `tee` avec `sudo` évite le problème de redirection où le shell ouvrirait le fichier sans root. `echo 256M | sudo tee .../memory.max` écrit la limite dure ; `echo 180M` la limite de throttling ; `echo 0` interdit le swap.
- `sudo sh -c 'echo $$ > .../cgroup.procs; exec /tmp/cgalloc 220 60'` : le sous-shell `sudo sh -c` exécute `echo $$` (PID du shell enfant) puis `exec` remplace le shell par `cgalloc` **dans le même cgroup**. Sans `exec`, le shell resterait dans le cgroup et le programme serait un enfant ; avec `exec`, le PID reste le même et le processus est bien dans `cgdemo`. Piège : les guillemets simples empêchent le shell appelant d'expandre `$$` ; c'est le shell de `sudo` qui doit l'expandre pour écrire son propre PID.
- Après le test, vérifiez `cat /sys/fs/cgroup/cgdemo/cgroup.procs` (doit être vide) puis `sudo rmdir /sys/fs/cgroup/cgdemo` ; si `EBUSY`, tuez les processus restants (`cgroup.kill` ou `kill`) ou déplacez-les. Ne laissez pas `cgdemo` accroché à votre shell si vous avez testé sans sous-shell.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `echo '+memory' > cgroup.subtree_control` échoue | Contrôleur non disponible ou processus dans le cgroup | Lire `cgroup.controllers`, déplacer les processus, vérifier le parent |
| `EBUSY` en écrivant `cgroup.procs` | No internal process : contrôleurs distribués dans le parent | Déplacer les processus dans un enfant ou retirer le contrôleur du `subtree_control` |
| Imposible de créer un cgroup | cgroup v1/hybride, système de fichiers en lecture seule | Vérifier `mount`, `stat -fc %T`, options de montage |
| `memory.high` ne déclenche pas d'OOM | C'est un seuil de throttling, pas une limite dure | Utiliser `memory.max` pour une limite dure, surveiller `events`/`pressure` |
| `memory.max` impossible à écrire | Contrôleur absent, processus interne, valeur invalide | Vérifier `cgroup.controllers`, le type de cgroup et la syntaxe |
| Limites sans effet dans un conteneur | cgroupns host/privé, limites écrites au mauvais niveau | Lire `/proc/self/cgroup`, `systemd-cgls`, vérifier le chemin réel |

## 4.5 Vérifiez votre compréhension

1. Pourquoi ne peut-on pas mettre de processus dans un cgroup qui distribue des contrôleurs à ses enfants ?
2. Quelle différence entre `cgroup.controllers` et `cgroup.subtree_control` ?
3. Pourquoi `memory.high` est-il parfois préférable à `memory.max` pour un service ?
4. Comment un processus non-root peut-il gérer ses propres cgroups ?
5. Pourquoi `memory.current` peut-il différer de la somme des RSS des processus du cgroup ?

**Éléments de réponse**

1. Parce que la règle « no internal processes » garantit que les ressources d'un cgroup sont réparties uniquement entre ses enfants lorsque des contrôleurs y sont distribués
    - Sinon la sémantique de répartition serait ambiguë.

2. `cgroup.controllers` liste les contrôleurs disponibles pour ce cgroup (hérités du parent) :
    - `cgroup.subtree_control` liste ceux que ce cgroup a activés pour ses enfants (et qui deviennent disponibles pour eux).

3. Parce qu'il permet de throttler et de déclencher du reclaim avant d'atteindre une limite dure, lissant la pression sans tuer de processus :
    - Mais il peut réduire fortement les performances, donc il se choisit avec des mesures et des marges.

4. Par délégation : le parent active les contrôleurs et donne les droits sur les fichiers de contrôle et `cgroup.procs`/`subtree_control` de son sous-arbre (ou via systemd `Delegate=yes`).

5. Parce que `memory.current` inclut aussi la comptabilité du noyau (slab, piles, tables de pages, sockets), le page cache, shmem, et applique des règles de comptabilité différentes du RSS
    - Certains pages partagées sont comptées une seule fois ou dans un autre cgroup.


> **À retenir**
> - **Hiérarchie unique, contrôleurs distribués** : comprendre `controllers`/`subtree_control` et la règle des processus internes.
> - **`memory.current/stat/events/peak/pressure`** sont les yeux du contrôleur mémoire.
> - **`high` throttlé, `max` tue, `low/min` protègent, `swap.max` borne le swap, `oom.group` tue le groupe.**
> - **Déléguez proprement** ; ne donnez pas accès à la hiérarchie de l'hôte depuis un conteneur non privilégié.
<!-- DETAIL:FIN -->
