# Avant-propos — mode d'emploi

Ce cours s'adresse aux **SRE, platform engineers, administrateurs Linux et ingénieurs Kubernetes** qui veulent comprendre où va la mémoire d'un serveur, pourquoi un conteneur est tué, pourquoi le page cache « mange » la RAM affichée par `free`, et comment dimensionner et isoler des charges multi-tenant sans mauvaise surprise.

Le fil rouge : **la mémoire est une ressource partagée, comptée et récupérable**. Chaque page a un propriétaire (processus, page cache, shmem, noyau), une politique de reclaim, et un chemin vers l'OOM. Comprendre ces chemins permet de diagnostiquer un pic de latence, une éviction de cache, un `OOMKilled` ou une fuite lente.

> **Avertissement**
> Les commandes et réglages présentés (`sysctl`, `echo` dans `/sys/fs/cgroup`, `drop_caches`, `swapoff`, `oom_score_adj`, `memory.max`) modifient le comportement d'une machine et peuvent tuer des processus ou dégrader un service. Testez toujours sur une machine ou un conteneur de test, documentez, mesurez avant/après, et ne désactivez pas les protections sans analyse de risque. Les valeurs de noyau et les chemins varient selon la distribution et la version (cgroups v2 supposé dans ce cours).

**Durée** : environ 32 heures de contenu structuré, TP inclus (4 jours intensifs), plus 1 h 30 d'examen. **Niveau** : avancé. **Prérequis** : Linux en production, notions de processus, fichiers, virtualisation et conteneurs.

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **1 — Modèle mémoire et comptabilité** | Espace virtuel, VMA, page faults, RSS/PSS/USS, anon/file/shmem, page cache, overcommit, OOM score | TP 1 : mesurer et attribuer la mémoire d'un processus |
| **2 — Page cache, mmap, writeback et swap** | Cycle de vie des pages, dirty pages, writeback, reclaim, mmap, `madvise`, readahead, swap, PSI | TP 2 : mmap, page cache, `madvise` et pression |
| **3 — Allocateurs, fragmentation et grandes pages** | malloc/arènes, jemalloc/tcmalloc/mimalloc, slab, fragmentation, THP, hugetlb, compaction, `mlock` | TP 3 : fragmentation, THP et hugetlbfs |
| **4 — cgroups v2 : architecture et délégation** | Hiérarchie, contrôleurs, no internal process, threaded, `subtree_control`, systemd, runtimes | TP 4 : créer et déléguer un cgroup v2 |
| **5 — Limites, reclaim et OOM** | `memory.max/high/low/min`, `swap.max`, PSI, reclaim proactif, `memory.reclaim`, OOM killer et `oom.group` | TP 5 : provoquer et analyser pression et OOM |
| **6 — Mémoire partagée, tmpfs et secrets** | tmpfs, `/dev/shm`, POSIX shm, `memfd`, `memfd_secret`, KSM, page cache partagé, fuites, core dumps | — |
| **7 — Conteneurs et Kubernetes** | Comptabilité, limites requests/limits, QoS, `OOMKilled`, eviction, page cache, dimensions, sidecars | — |
| **8 — Dimensionner, exploiter, sécuriser et auditer** | Capacité, marges, alertes, PSI, audit, politique multi-tenant, checklist, exercices de résilience | TP 6 : audit mémoire et dimensionnement multi-tenant |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent un glossaire (A), des checklists et modèles (B), une bibliographie (C) et un formulaire d'aide-mémoire (D).

## Les principes directeurs

1. **Une page mémoire a un type et un propriétaire.** Anonyme privée, anonyme partagée, fichier, tmpfs, noyau : le comptage, le reclaim et l'OOM diffèrent. Ne raisonnez jamais sur « la RAM utilisée » sans préciser le type.
2. **RSS n'est pas la consommation réelle.** De la mémoire partagée peut être comptée dans plusieurs processus ; PSS et USS donnent une vue plus juste, et la mémoire d'un cgroup se lit dans ses propres compteurs.
3. **Le page cache est récupérable… jusqu'à un point.** Il améliore les performances mais peut entrer en concurrence avec la mémoire anonyme et déclencher du reclaim, des latences et de l'OOM.
4. **Une limite mémoire n'est pas une garantie de disponibilité.** `memory.max` déclenche reclaim puis OOM ; `memory.high` throttlé ; `memory.min/low` protège. Comprendre la hiérarchie avant de poser des chiffres.
5. **La fragmentation et les grandes pages sont des sujets de queue.** THP et compaction peuvent créer des pics ; hugetlbfs est plus déterministe mais se dimensionne.
6. **Le noyau et les contrôleurs de cgroups partagent la RAM.** Slab, piles réseau, buffers, dentry/inode cache, comptabilité et structures de pages consomment aussi ; un conteneur n'est pas une VM.
7. **Mesurez avant de dimensionner, et testez la pression.** Un service ne se juge pas à vide mais sous charge, avec ses fichiers, ses caches froids et ses rafales.
