# Avant-propos : mode d'emploi

<!-- ESSENTIEL:DEBUT -->
## En bref

Ce cours s'adresse aux **SRE, platform engineers, administrateurs Linux et ingénieurs Kubernetes** qui veulent comprendre où va la mémoire d'un serveur, pourquoi un conteneur est tué, pourquoi le page cache « mange » la RAM affichée par `free`, et comment dimensionner et isoler des charges multi-tenant sans mauvaise surprise. Le fil rouge : **la mémoire est une ressource partagée, comptée et récupérable**. Chaque page a un propriétaire (processus, page cache, shmem, noyau), une politique de reclaim, et un chemin vers l'OOM. Comprendre ces chemins permet de diagnostiquer un pic de latence, une éviction de cache, un `OOMKilled` ou une fuite lente.

## Parcours du chapitre

- Mode d'emploi
- Parcours et travaux pratiques
- Les principes directeurs
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Ce cours s'adresse aux **SRE, platform engineers, administrateurs Linux et ingénieurs Kubernetes** qui veulent comprendre où va la mémoire d'un serveur, pourquoi un conteneur est tué, pourquoi le page cache « mange » la RAM affichée par `free`, et comment dimensionner et isoler des charges multi-tenant sans mauvaise surprise.

Le fil rouge : **la mémoire est une ressource partagée, comptée et récupérable**. Chaque page a un propriétaire (processus, page cache, shmem, noyau), une politique de reclaim, et un chemin vers l'OOM. Comprendre ces chemins permet de diagnostiquer un pic de latence, une éviction de cache, un `OOMKilled` ou une fuite lente.

> **Avertissement**
> Les commandes et réglages présentés (`sysctl`, `echo` dans `/sys/fs/cgroup`, `drop_caches`, `swapoff`, `oom_score_adj`, `memory.max`) modifient le comportement d'une machine et peuvent tuer des processus ou dégrader un service. Testez toujours sur une machine ou un conteneur de test, documentez, mesurez avant/après, et ne désactivez pas les protections sans analyse de risque. Les valeurs de noyau et les chemins varient selon la distribution et la version (cgroups v2 supposé dans ce cours).

**Durée** : environ 36 heures de contenu structuré, TP inclus (dont environ 4 heures pour le chapitre de préliminaires, à adapter à votre rythme), plus 1 h 30 d'examen. **Niveau** : avancé. **Prérequis** : Linux en production, notions de processus, fichiers, virtualisation et conteneurs ; aucune connaissance préalable de l'architecture mémoire n'est supposée, le chapitre 0 reprend les bases indispensables.

## Mode d'emploi

Ce cours se lit dans l'ordre, mais il est conçu pour être repris à plusieurs niveaux :

1. **Si vous partez de loin** (vous ne savez pas ce qu'est une page, une MMU, un cgroup ou la différence entre RSS et PSS) : commencez par `00-bases-indispensables.md`. Chaque terme y est défini avant d'être utilisé, avec une analogie, un schéma ASCII et un exemple chiffré. Ne passez au module 1 qu'une fois les notions de P.1 à P.10 familières ; le glossaire de l'annexe A sert de rappel rapide.
2. **Si vous avez déjà les bases** : lisez rapidement le chapitre 0 pour vérifier les points sensibles (types de pages, propriétaire cgroup, lecture de `memory.stat`, `free` vs `MemAvailable`) puis suivez les modules dans l'ordre. Chaque module commence par un bloc **« Prérequis et vocabulaire »** qui rappelle les termes nécessaires et signale les renvois vers le chapitre 0.
3. **Pour chaque module** : lisez une première fois `N.0 Comprendre les concepts` sans vous arrêter sur les commandes, puis reprenez les sections avec les blocs **« lecture pas à pas »**. Pour les commandes et configurations, demandez-vous à chaque ligne : quel fichier est lu ou écrit, quelle est l'unité, quel est le périmètre (processus, cgroup, nœud), et qu'est-ce qui prouve l'hypothèse.
4. **Pour les TP** : faites-les sur une machine de test ou une VM, notez les valeurs avant/après et rédigez une phrase d'interprétation à chaque étape. Le but n'est pas d'obtenir un chiffre, mais de savoir expliquer pourquoi il a cette valeur et ce qu'il aurait été dans un autre type de page ou de limite.
5. **Méthode de diagnostic à réutiliser partout** : identifier d'abord le **périmètre** (processus, cgroup, nœud), le **type de page** (anon, fichier, shmem, noyau), la **comptabilité** (RSS/PSS/USS, `memory.current`/`memory.stat`, compteurs du nœud), puis la **pression** (reclaim, PSI, événements) et seulement ensuite la cause applicative. Ce réflexe évite de chercher une fuite là où il n'y a que du page cache récupérable, ou de modifier une limite alors que le coupable est un cgroup parent ou un volume tmpfs.

> **Fil rouge** : une page a toujours un **type**, un **propriétaire** et une **politique de reclaim**. Avant de conclure « il manque de la RAM », demandez-vous : de quelle page parle-t-on, dans quel cgroup est-elle comptée, et le noyau a-t-il réellement essayé de la récupérer ?

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **0 : Préliminaires : les bases indispensables** | Bits/octets/Kio/Mio/Gio, adresse virtuelle/physique/bus, MMU/TLB, page, VMA, tables de pages PGD→PTE, page fault (mineur, majeur, COW), types de pages, page cache, swap, RSS/PSS/USS, processus/threads, noyau vs utilisateur, cgroup v2, lecture de `free`, `/proc/meminfo`, `smaps_rollup`, `memory.current/stat` | Lecture active, schémas personnels et expérimentations simples sur machine de test |
| **1 : Modèle mémoire et comptabilité** | Espace virtuel, VMA, page faults, RSS/PSS/USS, anon/file/shmem, page cache, overcommit, OOM score | TP 1 : mesurer et attribuer la mémoire d'un processus |
| **2 : Page cache, mmap, writeback et swap** | Cycle de vie des pages, dirty pages, writeback, reclaim, mmap, `madvise`, readahead, swap, PSI | TP 2 : mmap, page cache, `madvise` et pression |
| **3 : Allocateurs, fragmentation et grandes pages** | malloc/arènes, jemalloc/tcmalloc/mimalloc, slab, fragmentation, THP, hugetlb, compaction, `mlock` | TP 3 : fragmentation, THP et hugetlbfs |
| **4 : cgroups v2 : architecture et délégation** | Hiérarchie, contrôleurs, no internal process, threaded, `subtree_control`, systemd, runtimes | TP 4 : créer et déléguer un cgroup v2 |
| **5 : Limites, reclaim et OOM** | `memory.max/high/low/min`, `swap.max`, PSI, reclaim proactif, `memory.reclaim`, OOM killer et `oom.group` | TP 5 : provoquer et analyser pression et OOM |
| **6 : Mémoire partagée, tmpfs et secrets** | tmpfs, `/dev/shm`, POSIX shm, `memfd`, `memfd_secret`, KSM, page cache partagé, fuites, core dumps | — |
| **7 : Conteneurs et Kubernetes** | Comptabilité, limites requests/limits, QoS, `OOMKilled`, eviction, page cache, dimensions, sidecars | — |
| **8 : Dimensionner, exploiter, sécuriser et auditer** | Capacité, marges, alertes, PSI, audit, politique multi-tenant, checklist, exercices de résilience | TP 6 : audit mémoire et dimensionnement multi-tenant |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie (C) et un formulaire d'aide-mémoire (D).

## Les principes directeurs

1. **Une page mémoire a un type et un propriétaire.** Anonyme privée, anonyme partagée, fichier, tmpfs, noyau : le comptage, le reclaim et l'OOM diffèrent. Ne raisonnez jamais sur « la RAM utilisée » sans préciser le type.
2. **RSS n'est pas la consommation réelle.** De la mémoire partagée peut être comptée dans plusieurs processus ; PSS et USS donnent une vue plus juste, et la mémoire d'un cgroup se lit dans ses propres compteurs.
3. **Le page cache est récupérable… jusqu'à un point.** Il améliore les performances mais peut entrer en concurrence avec la mémoire anonyme et déclencher du reclaim, des latences et de l'OOM.
4. **Une limite mémoire n'est pas une garantie de disponibilité.** `memory.max` déclenche reclaim puis OOM ; `memory.high` throttlé ; `memory.min/low` protège. Comprendre la hiérarchie avant de poser des chiffres.
5. **La fragmentation et les grandes pages sont des sujets de queue.** THP et compaction peuvent créer des pics ; hugetlbfs est plus déterministe mais se dimensionne.
6. **Le noyau et les contrôleurs de cgroups partagent la RAM.** Slab, piles réseau, buffers, dentry/inode cache, comptabilité et structures de pages consomment aussi ; un conteneur n'est pas une VM.
7. **Mesurez avant de dimensionner, et testez la pression.** Un service ne se juge pas à vide mais sous charge, avec ses fichiers, ses caches froids et ses rafales.
<!-- DETAIL:FIN -->
