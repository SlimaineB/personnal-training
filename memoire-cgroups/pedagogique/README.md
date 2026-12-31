# 🧠 Mémoire Linux, cgroups v2 & Kubernetes — Résumé pédagogique illustré

> **Bienvenue !** Cette formation pédagogique accompagne le cours [**Mémoire Linux & cgroups en pratique**](../index.html), réécrit comme si un professeur expliquait à un élève — avec des schémas, des analogies, des exemples chiffrés, des pièges et des exercices.

---

## 🧵 Le fil rouge du cours

Tout le cours tient dans une seule phrase, à répéter comme un mantra :

> **Une page a toujours un type, un propriétaire et une politique de reclaim.**

| Question | Réponse à chercher | Où la trouver |
|---|---|---|
| **Quel type ?** | anonyme privée, anonyme partagée (shmem), page cache fichier, slab/noyau, huge page | `memory.stat`, `/proc/meminfo`, `smaps_rollup` |
| **Quel propriétaire ?** | processus, cgroup créateur, cgroup qui a chargé la page, nœud | `memory.current`, `/proc/<pid>/cgroup`, `smaps` |
| **Quelle politique ?** | récupérable sans I/O, swappable, verrouillée (`mlock`), non récupérable | `memory.max/high/low/min`, `swap.max`, `unevictable`, `file_dirty` |
| **Quel périmètre ?** | processus → cgroup → pod → nœud | `free`, PSI cgroup/nœud, `memory.events`, `dmesg` |

La méthode de diagnostic que tu vas acquérir, dans l'ordre :

```mermaid
flowchart LR
    A["1. Périmètre<br/>processus, cgroup,<br/>pod ou nœud ?"] --> B["2. Type de page<br/>anon, file, shmem,<br/>slab, huge ?"]
    B --> C["3. Comptabilité<br/>RSS/PSS/USS,<br/>memory.stat, current"]
    C --> D["4. Pression<br/>PSI, events,<br/>reclaim, OOM"]
    D --> E["5. Cause<br/>applicative ou<br/>configuration"]
    style A fill:#e8f1fb,stroke:#1d4ed8
    style B fill:#e8f7f1,stroke:#047857
    style C fill:#fff7e8,stroke:#9a5b06
    style D fill:#fdecec,stroke:#b91c1c
    style E fill:#f3e8ff,stroke:#6b21a8
```

📐 **[Voir la carte de diagnostic en grand](diagrams/diagnostic-memoire.svg)**

---

## 📂 Contenu du dossier

| # | Fichier | Chapitre du cours | Ce que tu y trouves |
|---|---------|-------------------|---------------------|
| 0 | [01-preliminaires.md](01-preliminaires.md) | Chapitre 0 — Bases indispensables | Unités binaires, adresse virtuelle, MMU, pages, VMA, page faults, types de pages, swap/reclaim, RSS/PSS/USS, cgroups v2, les 4 sources de vérité |
| 1 | [02-module-1-modele-memoire.md](02-module-1-modele-memoire.md) | Module 1 | Traduction d'adresse, TLB, `struct page`, VMA, types de pages, `smaps`, `free` et `MemAvailable`, overcommit, OOM score, TP 1 |
| 2 | [03-module-2-page-cache-mmap.md](03-module-2-page-cache-mmap.md) | Module 2 | Cycle de vie d'une page de fichier, dirty/writeback, `read` vs `mmap`, `O_DIRECT`, `io_uring`, `madvise`, swap/zswap/zram, PSI, TP 2 |
| 3 | [04-module-3-allocateurs-fragmentation.md](04-module-3-allocateurs-fragmentation.md) | Module 3 | `malloc`/`free` et arènes glibc, rétention, fragmentation interne/externe/physique, `buddyinfo`, THP vs hugetlb, compaction, TP 3 |
| 4 | [05-module-4-cgroups-v2.md](05-module-4-cgroups-v2.md) | Module 4 | Hiérarchie unique, contrôleurs, *no internal processes*, délégation, systemd, `cgroupns`, fichiers `memory.*`, TP 4 |
| 5 | [06-module-5-limites-reclaim-oom.md](06-module-5-limites-reclaim-oom.md) | Module 5 | Reclaim, LRU, `kswapd`/reclaim direct, watermarks, `memory.max/high/low/min`, `swap.max`, `oom.group`, PSI, choix de la victime OOM, TP 5 |
| 6 | [07-module-6-partage-secrets.md](07-module-6-partage-secrets.md) | Module 6 | `shmem`, tmpfs, `/dev/shm`, `memfd` et sceaux, `memfd_secret`, KSM, page zéro, secrets en mémoire, core dumps, atelier |
| 7 | [08-module-7-conteneurs-kubernetes.md](08-module-7-conteneurs-kubernetes.md) | Module 7 | Manifeste → cgroup, requests/limits, QoS, working set, `OOMKilled` vs `Evicted` vs `Pending`, diagnostic, dimensionnement, multi-tenant |
| 8 | [09-module-8-dimensionner-auditer.md](09-module-8-dimensionner-auditer.md) | Module 8 | Budget mémoire, `high`/`max`/`low`, alertes PSI/events/dérive, capacity planning, incidents, audit sécurité, TP 6 |
| 9 | [10-examen-final.md](10-examen-final.md) | Examen final | Format, questions de compréhension, trois exercices d'analyse, deux études de cas, grille d'évaluation |
| 10 | [11-annexes.md](11-annexes.md) | Annexes A–E | Glossaire, checklists, sources, formulaire et aide-mémoire commandes, corrigés des TP et de l'examen |

---

## 🖼️ Comment voir les illustrations ?

### 1. Diagrammes Mermaid (dans les fichiers `.md`)

Les schémas écrits dans des blocs ```` ```mermaid ```` s'affichent automatiquement dans **GitHub/GitLab**, **Obsidian**, **Notion**, **Typora**, **VS Code** (extension *Markdown Preview Mermaid Support*) ou sur [mermaid.live](https://mermaid.live) en collant le code du bloc.

> Si ton lecteur Markdown ne supporte pas Mermaid, tu verras le code du diagramme : ouvre alors le fichier dans VS Code ou GitHub.

### 2. Vraies images vectorielles SVG (dossier `diagrams/`)

Ce sont de vrais fichiers `.svg`, ouvrables dans n'importe quel navigateur, zoomables à l'infini et intégrés dans les chapitres par des liens d'image relatifs.

| Illustration | Fichier | Ce qu'elle montre | Chapitre |
|---|---|---|---|
| 🗺️ De l'adresse virtuelle à la page physique | [`diagrams/memoire-virtuelle.svg`](diagrams/memoire-virtuelle.svg) | MMU, TLB, tables PGD→PTE, défaut de page, COW | 0, 1 |
| 🧮 RSS, PSS et USS | [`diagrams/compteurs-rss-pss-uss.svg`](diagrams/compteurs-rss-pss-uss.svg) | Trois processus qui partagent une page : ce que chaque compteur additionne | 0, 1 |
| 🔄 Cycle de vie d'une page de fichier | [`diagrams/page-cache-mmap.svg`](diagrams/page-cache-mmap.svg) | Lecture, cache, sale, writeback, éviction, `read` vs `mmap` | 2 |
| 🧩 Allocateurs et fragmentation | [`diagrams/allocateurs-fragmentation.svg`](diagrams/allocateurs-fragmentation.svg) | Arènes glibc, retention, fragmentation, ordres du buddy | 3 |
| 🌳 Hiérarchie cgroups v2 | [`diagrams/cgroups-v2.svg`](diagrams/cgroups-v2.svg) | Arbre, contrôleurs, règle *no internal processes*, délégation, fichiers `memory.*` | 4 |
| 🚨 Reclaim et OOM | [`diagrams/reclaim-oom.svg`](diagrams/reclaim-oom.svg) | Entonnoir : cache propre → sale → anonyme → compaction → OOM, signaux PSI/events | 5 |
| 🔐 Partage, shmem et secrets | [`diagrams/partage-secrets.svg`](diagrams/partage-secrets.svg) | Qui paie une page shmem, cycle de vie, défenses des secrets | 6 |
| ☸️ Kubernetes et mémoire | [`diagrams/kubernetes-memoire.svg`](diagrams/kubernetes-memoire.svg) | Manifeste → scheduler → kubelet → runtime → cgroup → morts possibles | 7 |
| 📊 Budget et alertes | [`diagrams/budget-alertes.svg`](diagrams/budget-alertes.svg) | Décomposition d'un budget mémoire et seuils d'alerte working set / PSI / events | 8 |
| 🩺 Carte de diagnostic | [`diagrams/diagnostic-memoire.svg`](diagrams/diagnostic-memoire.svg) | La méthode en 5 étapes : périmètre → type → compteurs → pression → cause | Tous |

---

## 🗺️ Par où commencer ?

1. **Tu débutes en mémoire Linux** : lis [01-preliminaires.md](01-preliminaires.md) en entier, puis garde-le comme dictionnaire.
2. **Tu connais déjà `free`, `top` et les cgroups** : fais l'auto-évaluation en bas du chapitre 0, puis attaque le module 1.
3. **Pour chaque module** : regarde d'abord le schéma, puis l'analogie, puis les détails. Essaie de répondre aux questions ⚠️ et 🧠 avant d'ouvrir les réponses repliées.
4. **Pour réviser** : le [formulaire de l'annexe D](11-annexes.md#annexe-d--formulaire-et-aide-mémoire) et les [corrigés de l'annexe E](11-annexes.md#annexe-e--corrigés-des-tp-et-de-lexamen) sont faits pour être relus la veille de l'examen.

### Légende des encadrés

| Symbole | Signification |
|---------|---------------|
| 📐 | Schéma ou diagramme |
| 💡 | Idée clé à retenir |
| ⚠️ | Piège classique |
| 🧠 | Exercice mental (réponse cachée dans un `<details>`) |
| 🛠️ | Commande ou manipulation de laboratoire |
| ✅ | Ce que tu sais faire à la fin du chapitre |

---

## ⚠️ Avertissement sécurité

Ce cours manipule des limites mémoire, des cgroups, des paramètres noyau (`swappiness`, `overcommit_memory`, `min_free_kbytes`, THP, KSM), des volumes `/dev/shm` et des workloads Kubernetes.

- **Travaille toujours sur une machine de test ou une VM**, jamais directement sur un serveur de production.
- Les commandes de configuration données dans ce résumé sont accompagnées de leur **rollback** quand elles modifient le système.
- Ne désactive jamais `memory.max`, le swap, les réservations Kubernetes ou les protections de sécurité « pour voir » sans mesure ni plan de retour arrière.
- Les pages mémoire contiennent des **secrets** : ce résumé insiste sur les fuites par swap, core dumps, `/dev/shm` partagé, KSM et conteneurs privilégiés.

---

*Bon courage pour ta formation ! 🎓*
