# Examen final — Mémoire Linux, cgroups et Kubernetes

> [← Module 8](09-module-8-dimensionner-auditer.md) · [Index](README.md) · [Annexes →](11-annexes.md)

## 🎓 Mode d'emploi

C'est le moment de vérifier que tu sais **diagnostiquer, chiffrer et expliquer**, pas seulement réciter. L'examen reprend exactement l'esprit du cours : partir d'un symptôme, croiser les sources, distinguer les niveaux (processus, cgroup, pod, nœud), puis proposer une correction mesurable et réversible.

| Élément | Détail |
|---|---|
| **Durée conseillée** | 1 h 30 |
| **Partie 1** | sans documents — 10 questions, 30 points |
| **Parties 2 et 3** | avec documents et accès à une machine de test si possible — 30 et 40 points |
| **Total** | 100 points |
| **Seuil suggéré** | 70/100 |
| **Corrigés** | [Annexe E](11-annexes.md#annexe-e--corrigés-des-tp-et-de-lexamen) |

**Avant de commencer** : lis toutes les questions d'une partie, réponds d'abord à celles qui te paraissent claires, garde 10 minutes à la fin pour relire les unités (`Mio`/`M`), les niveaux et les verbes (« expliquer », « proposer », « vérifier »). Pour les calculs, **pose le raisonnement** : un résultat juste sans justification rapporte moins qu'un raisonnement clair avec une erreur d'arrondi.

```mermaid
flowchart LR
    Q["Lire la question"] --> P["Identifier le périmètre<br/>processus, cgroup, pod, nœud"]
    P --> T["Identifier le type<br/>anon, file, shmem, kernel"]
    T --> C["Chiffrer : compteurs,<br/>ratios, unités"]
    C --> D["Décider : cause,<br/>niveau, preuve"]
    D --> A["Action mesurable<br/>+ rollback"]
    style Q fill:#e8f1fb,stroke:#1d4ed8
    style P fill:#e8f7f1,stroke:#047857
    style T fill:#fff7e8,stroke:#9a5b06
    style C fill:#f3e8ff,stroke:#6b21a8
    style D fill:#fdecec,stroke:#b91c1c
    style A fill:#e8f7f1,stroke:#047857
```

---

## Partie 1 — Questions de compréhension (30 points)

**Consigne** : réponds en **3 à 6 lignes**, en justifiant. Chaque question vaut **3 points**.

### Question 1 — Somme des RSS

Pourquoi la somme des RSS de tous les processus d'un serveur peut-elle dépasser la mémoire physique ? Quels indicateurs donnent une vue plus juste ?

> 💡 Pense aux pages partagées, au page cache mappé, au shmem et au COW. Cite au moins deux indicateurs alternatifs.

### Question 2 — Types de pages

Distingue **anon privé**, **anon partagé (shmem)**, **page cache fichier** et **slab noyau** : pour chacun, dis où il est compté et s'il est récupérable.

> 💡 Structure ta réponse en quatre lignes, une par type. Précise pour le slab ce qui est récupérable et ce qui ne l'est pas.

### Question 3 — `free` et `MemAvailable`

Pourquoi `free` peut-il afficher une mémoire « utilisée » élevée alors que `MemAvailable` est confortable ? Quel comportement de l'application peut rendre cette apparence trompeuse ?

> 💡 Distingue le cache récupérable du cache **utile** à la performance, et le cache **sale** qui bloque le reclaim.

### Question 4 — `memory.high` et `memory.max`

Explique le rôle de `memory.high` et de `memory.max`. Pourquoi `high` peut-il dégrader la latence sans provoquer d'OOM ?

> 💡 Parle de throttling et de reclaim agressif. Que se passe-t-il si `high` est réglé sous le working set normal ?

### Question 5 — OOM alors qu'il reste du cache

Pourquoi un cgroup avec `memory.max` peut-il tuer un processus alors qu'il reste du page cache ? Quelles pages sont récupérables et lesquelles ne le sont pas ?

> 💡 Pense aux pages sales, à l'anonyme sans swap, à `mlock`, au shmem sans swap, aux huge pages et au slab non récupérable.

### Question 6 — Règle *no internal processes*

Explique la règle « no internal processes » et pourquoi elle existe.

> 💡 Que se passerait-il si un parent qui distribue `memory` à ses enfants gardait aussi ses propres processus ? Que renvoie le noyau à l'écriture dans `cgroup.procs` ?

### Question 7 — `/dev/shm` et swap

Pourquoi un fichier `/dev/shm` peut-il finir sur le disque de swap, et qu'est-ce que cela implique pour un secret ?

> 💡 Relie tmpfs, shmem, `PageSwapBacked` et `memory.swap.max`. Que faire pour un secret ?

### Question 8 — `memory.current` et lecture de fichiers

Pourquoi `memory.current` d'un conteneur peut-il augmenter après une simple lecture de fichiers, sans allocation anonyme ?

> 💡 Le page cache est facturé au cgroup qui charge la page. Est-ce récupérable ? Que se passe-t-il sous pression ?

### Question 9 — Requests Kubernetes

Pourquoi les requests Kubernetes ne protègent-elles pas toujours de l'éviction ou de l'OOM ?

> 💡 Requests = planification et certaines protections ; limits = plafond. Pense aux sidecars, aux DaemonSets, au nœud et aux pics corrélés.

### Question 10 — Fragmentation physique

Pourquoi la fragmentation physique peut-elle empêcher l'allocation d'une huge page alors que `MemAvailable` est élevé ?

> 💡 Relie `MemAvailable`, la contiguïté, les ordres du buddy (`ordre 9` = 2 Mio), la compaction et les pages non déplaçables.

---

## Partie 2 — Analyse et calcul (30 points)

**Consigne** : avec documents et calculatrice. Montre tes calculs et nomme les fichiers ou compteurs que tu utilises.

### Exercice 2.1 — Lecture de compteurs (12 points)

Un conteneur a `memory.max=512M`, `memory.swap.max=0`. `memory.current=510M`. `memory.stat` (extrait) :

```text
anon=260M   file=220M   file_dirty=40M   file_writeback=20M   shmem=30M
slab=12M    kernel_stack=2M   pagetables=4M   unevictable=8M
```

`memory.events` : `high=0`, `max=120`, `oom=0`, `oom_kill=0`.

Le service traite des fichiers volumineux et alloue des buffers en mémoire.

**Questions** :

1. **(4 pts)** Commente la valeur de `memory.current` et la composition de la mémoire. Le conteneur est-il en danger immédiat ? Que signifie `max=120` ?
2. **(4 pts)** Quelles pages le noyau peut-il récupérer en priorité ? Quelles pages la récupération peut-elle bloquer ou ne pas libérer ? Que se passe-t-il si le service lit en continu des fichiers tout en allouant de l'anonyme ?
3. **(4 pts)** Propose **deux actions** pour réduire le risque d'OOM **sans changer la limite**, et **une action de dimensionnement** si la charge doit augmenter.

> 💡 Vérifie la cohérence : `anon + file + slab` vaut 492 Mio, ce qui est cohérent avec `current = 510M` (le reste venant de postes noyau et d'arrondis). `shmem` est déjà inclus dans `file` : ne le compte pas deux fois. `max=120` n'est pas un nombre de tués.

### Exercice 2.2 — Hiérarchie de cgroups (10 points)

Un nœud Kubernetes a un pod `P` avec deux conteneurs `A` (limite 300M) et `B` (limite 200M), un cgroup de pod `P` avec une limite calculée de 500M, et des parents (Burstable/QoS) avec des limites. `A` utilise 280M d'anonyme non swappable ; `B` utilise 60M. Soudain, `A` et `B` sont tués, avec `oom_kill` dans `memory.events` du pod.

**Questions** :

1. **(4 pts)** Quelles hypothèses de niveau expliquent la mort des deux conteneurs ? Comment vérifier ?
2. **(3 pts)** Si `memory.oom.group=1` est activé sur le pod, quel est le comportement attendu ? Et sans cette option ?
3. **(3 pts)** Comment le dimensionnement des requests/limits et `memory.min/low` pourrait-il éviter que `B` soit tué à cause de `A` ?

> 💡 Fais un tableau des quatre niveaux possibles : conteneur `A`, conteneur `B`, pod `P`, parent/nœud. Vérifie la somme `280 + 60 = 340 Mio` face à la limite du pod : qu'est-ce qui peut compléter l'écart ?

### Exercice 2.3 — PSI et alertes (8 points)

Deux services sur un même nœud :

| Service | Working set | Limite | Page cache |
|---|---:|---:|---:|
| `S1` | 2 Gio | 2,2 Gio | 3 Gio |
| `S2` | 1 Gio | 1,1 Gio | 0,5 Gio |

Le nœud affiche `MemAvailable` à **5 %**, `memory.pressure` global `some=40`, `full=10`. `S1` et `S2` ont `memory.pressure` `full=0` (cgroup).

**Questions** :

1. **(4 pts)** Interprète ces chiffres : où est la pression ? Pourquoi les cgroups peuvent-ils afficher `full=0` ?
2. **(4 pts)** Quelles alertes et quelles actions recommandes-tu ? Pourquoi une alerte `usage > 80 %` serait-elle insuffisante ici ?

> 💡 `some` et `full` sont des pourcentages du temps (moyennes 10/60/300 s). Un `full` nul par cgroup n'annule pas un `full` global élevé. Pense aux DaemonSets, à la mémoire noyau, au swap et aux autres cgroups.

---

## Partie 3 — Études de cas (40 points)

**Consigne** : avec documents. Structure chaque réponse avec des titres, des chiffres et des commandes. Une réponse qui se contente de « augmenter la limite » sans diagnostic ne peut pas obtenir la moyenne.

### Cas 1 — Le conteneur tué chaque nuit (20 points)

Un service de traitement par lots lit chaque nuit des fichiers CSV de **5 Go**, construit un index en mémoire (**working set 600 Mo en fin de traitement, jusqu'à 1,8 Go les jours de forte volumétrie**) et écrit des résultats. Il tourne dans un pod avec :

- une limite conteneur de **1,5 Go** ;
- **aucune request** ;
- un **sidecar** de logs de **50 Mo** ;
- un volume **`emptyDir` mémoire de 256 Mo** ;
- une QoS **Burstable**.

Chaque nuit, autour de **3 h**, le conteneur est **`OOMKilled`** avec le code **137** ; le sidecar survit parfois. Le nœud héberge d'autres pods et affiche de la pression mémoire.

**Questions** :

1. **(5 pts)** Identifie au moins **quatre causes plausibles** et distingue ce qui relève de la **limite**, du **pod**, du **nœud** et du **code**.
2. **(6 pts)** Propose un **plan de diagnostic** avec les métriques, commandes et événements à collecter, **sans perturber la production**.
3. **(5 pts)** Propose des **correctifs à court terme** (sans refonte) et une **refonte ciblée** pour le traitement (index, streaming, batch).
4. **(4 pts)** Comment vérifier **après correction** que le problème est réglé, et quels **tests de non-régression** mettre en place ?

> 💡 Chronologie : à 3 h, le batch démarre ; le working set monte ; le sidecar et le volume mémoire s'ajoutent ; le nœud est déjà sous pression. Que se passe-t-il si le pic dépasse 1,5 Go ? Que se passe-t-il si le nœud manque de mémoire **avant** que la limite du conteneur ne soit atteinte ?

### Cas 2 — « La mémoire n'est pas utilisée mais le service s'arrête » (20 points)

Un service Python en conteneur a une limite de **1 Go** et un working set RSS de **700 Mo**. Le page cache du conteneur est à **250 Mo** (fichiers de configuration et de données lus régulièrement). Le service est lent à répondre, parfois tué, alors que `kubectl top pod` affiche environ **700–800 Mo**. Le nœud a un **`MemoryPressure` intermittent**, plusieurs pods et un **DaemonSet de logs**. `memory.events` du conteneur montre `high=...`, `max=...`, `oom_kill=2`. Le service utilise un cache applicatif en mémoire non borné et un `multiprocessing` avec plusieurs workers.

**Questions** :

1. **(5 pts)** Explique pourquoi le service peut être tué alors que la mémoire « ne semble pas pleine ». Identifie les **niveaux possibles**.
2. **(5 pts)** Quel est l'effet du page cache et du cache applicatif non borné ? Comment les **distinguer** dans les compteurs ?
3. **(5 pts)** Propose une **stratégie de dimensionnement et de limitation** (requests, limits, cache, workers, `memory.high`, alertes).
4. **(5 pts)** Quelles **vérifications de sécurité mémoire** ferais-tu dans ce conteneur (secrets, core dumps, KSM, tmpfs, privilèges) ?

> 💡 `kubectl top pod` est échantillonné, arrondi et agrégé : il ne montre ni la limite, ni la composition, ni le pic exact. `multiprocessing` multiplie les espaces d'adressage : le RSS du processus parent ne montre pas tout. Le cache applicatif est de l'anonyme non récupérable ; le page cache est récupérable s'il est propre.

---

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| **Diagnostic** | confond les niveaux, pas de compteurs | distingue conteneur/pod/nœud, lit `memory.stat` | relie compteurs, courbes, PSI et comportement applicatif |
| **Mesure** | aucune commande ou métrique | commandes pertinentes | protocole, définition des métriques, vérification des biais |
| **Dimensionnement** | valeur arbitraire | valeurs justifiées avec marge | scénarios de rafale, tests, rollback, alertes |
| **Sécurité** | ignorée | mentionnée | risques concrets (secret, shmem, KSM, privilèges) et parades |
| **Communication** | confus | structuré | priorisé, actionnable, reproductible |

### Barème détaillé (indicatif)

| Partie | Contenu | Points |
|---|---|---:|
| 1 | 10 questions × 3 pts | 30 |
| 2.1 | Lecture de compteurs | 12 |
| 2.2 | Hiérarchie de cgroups | 10 |
| 2.3 | PSI et alertes | 8 |
| 3.1 | Cas « conteneur tué chaque nuit » | 20 |
| 3.2 | Cas « la mémoire n'est pas utilisée » | 20 |
| **Total** | | **100** |

---

## ✅ Auto-contrôle avant de rendre

- [ ] J'ai répondu à **toutes** les questions, même brièvement.
- [ ] Dans chaque réponse de diagnostic, j'ai nommé le **niveau** (processus, cgroup, pod, nœud).
- [ ] J'ai distingué **récupérable** et **non récupérable** (cache propre, cache sale, anonyme sans swap, shmem, `mlock`, slab).
- [ ] J'ai lu `memory.events` en **delta**, pas en valeur absolue.
- [ ] J'ai précisé **comment vérifier** mes hypothèses (commande, métrique, événement, log).
- [ ] Mes propositions de limites incluent une **marge** et, si nécessaire, un **rollback**.
- [ ] Dans les études de cas, j'ai pensé au **sidecar**, au **volume mémoire**, aux **DaemonSets**, à la **QoS**, au **cache applicatif** et aux **workers**.
- [ ] En sécurité, j'ai pensé à **swap**, **core dumps**, **KSM**, **`/dev/shm`**, **privilèges** et **isolation**.
- [ ] Je n'ai proposé ni `drop_caches`, ni suppression de `memory.max`, ni suppression du swap « pour voir », sans mesure ni plan de retour arrière.
- [ ] Mes unités sont cohérentes : `M`/`Mi` en binaire (1 024²), et je ne compare pas des octets à des pourcentages.

---

## 📚 Pour réviser

| Si tu bloques sur… | Relis… |
|---|---|
| RSS, PSS, USS, `smaps` | [Module 1](02-module-1-modele-memoire.md) et [chapitre 0](01-preliminaires.md) |
| page cache, `mmap`, writeback, swap | [Module 2](03-module-2-page-cache-mmap.md) |
| `malloc`, fragmentation, THP, hugetlb | [Module 3](04-module-3-allocateurs-fragmentation.md) |
| hiérarchie cgroup, délégation, `memory.stat` | [Module 4](05-module-4-cgroups-v2.md) |
| reclaim, `high/max/low/min`, PSI, OOM | [Module 5](06-module-5-limites-reclaim-oom.md) |
| tmpfs, `memfd`, secrets, KSM | [Module 6](07-module-6-partage-secrets.md) |
| requests, QoS, `OOMKilled`/`Evicted` | [Module 7](08-module-7-conteneurs-kubernetes.md) et [Module 8](09-module-8-dimensionner-auditer.md) |
| formules et commandes | [Annexe D](11-annexes.md#annexe-d--formulaire-et-aide-mémoire) |
| corrigés complets | [Annexe E](11-annexes.md#annexe-e--corrigés-des-tp-et-de-lexamen) |

> **Consigne de qualité** : toute réponse qui propose de supprimer le swap ou les limites sans mesure, ou qui considère que « supprimer le cache » règle la pression, ne peut pas obtenir la note maximale.

---

> [← Module 8](09-module-8-dimensionner-auditer.md) · [Index](README.md) · [Annexes →](11-annexes.md)
