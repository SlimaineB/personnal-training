# Module 5 — Limites mémoire, reclaim, pression et OOM

> [← Module 4](05-module-4-cgroups-v2.md) · [Index](README.md) · [Module 6 →](07-module-6-partage-secrets.md)

## 📖 Leçon du jour

C'est le cœur du diagnostic de pression mémoire. Tu vas apprendre ce que fait le noyau quand la mémoire manque : **réclamer** des pages, **ralentir** les allocations, **compacter**, puis en dernier recours **tuer**. Tu sauras lire `memory.max`, `high`, `low`, `min`, `swap.max`, `oom.group`, la PSI et un rapport OOM sans confondre « plein » et « lent ».

**Durée** : 5 h · **TP associé** : TP 5 (provoquer une pression contrôlée et un OOM dans un cgroup, puis diagnostiquer).

---

## 🚰 L'analogie du prof : le réservoir, les vannes et le trop-plein

Imagine un **château d'eau** (la RAM) alimentant plusieurs immeubles (les cgroups).

- Quand le niveau baisse, on puise d'abord dans les **réserves gratuites** : les pages de fichier propres (on peut les jeter, elles existent sur le disque). C'est le **reclaim sans I/O**.
- Les réserves **sales** (pages modifiées) doivent d'abord être **pompées vers le réservoir de stockage** (writeback) avant d'être jetées : cela coûte du temps.
- Les réserves **anonymes** ne peuvent être libérées que si l'on peut les envoyer au **garde-meubles** (swap) : sans swap, elles sont intouchables.
- Pour les **gros blocs contigus** (THP, hugetlb), il faut parfois **déplacer des meubles** (compaction) pour faire de la place : ça coûte du CPU et ça bloque.
- Le **robinet** de chaque immeuble a un seuil `high` : au-delà, on **ralentit** le débit (throttling) pour éviter la panne. Un plafond `max` coupe l'eau : si l'immeuble insiste, le **trop-plein** se déclenche et on **expulse** un occupant (OOM). Les protections `low`/`min` disent aux voisins : « ne videz pas trop cet immeuble, il est prioritaire ».
- La **PSI** est le thermomètre des habitants : combien de temps ont-ils attendu au robinet (`some`), et combien de temps plus personne n'a pu boire (`full`).

---

## 5.1 Ce que fait le noyau quand la mémoire manque

Quand une allocation ne trouve pas de page libre, le noyau tente de **récupérer** (reclaim) des pages, dans cet ordre approximatif :

1. **Page cache propre** : éviction quasi gratuite, pas d'I/O.
2. **Pages de fichier sales** : writeback puis libération ; peut bloquer.
3. **Anonyme / shmem** : écriture en swap (ou compression zswap/zram), coût I/O et CPU.
4. **Slab récupérable** (dentries, inodes) : selon `vfs_cache_pressure`.
5. Si le reclaim ne suffit pas : **compaction** (pour les allocations d'ordre élevé), **reclaim direct** dans le processus qui alloue (il attend et incrémente `allocstall`), puis **OOM killer** en dernier recours.

```mermaid
flowchart TD
    A["Allocation<br/>(malloc, page fault, write)"] --> B{"Page libre<br/>au-dessus du watermark ?"}
    B -- "oui" --> OK["Allocation rapide<br/>~µs"]
    B -- "non, zone sous low" --> K["Réveil de kswapd<br/>(reclaim en arrière-plan)"]
    K --> C{"Reclaim suffit ?"}
    B -- "non, sous min<br/>ou blocage" --> D["Reclaim direct<br/>dans le processus alloueur<br/>(allocstall, latence)"]
    D --> C
    C -- "page fichier propre" --> E1["Éviction sans I/O<br/>pgsteal ↑"]
    C -- "page fichier sale" --> E2["Writeback puis éviction<br/>I/O, peut bloquer"]
    C -- "anon / shmem" --> E3{"Swap autorisé ?"}
    E3 -- "oui" --> E4["Swap-out puis éviction<br/>pgmajfault ↑ au retour"]
    E3 -- "non (swap.max=0)" --> F
    E1 --> OK
    E2 --> OK
    E4 --> OK
    C -- "allocation d'ordre élevé" --> G["Compaction<br/>compact_stall / compact_fail"]
    G -- "succès" --> OK
    G -- "échec" --> F
    C -- "rien de récupérable" --> F["OOM<br/>cgroup ou nœud"]
    F --> H["Choix de la victime<br/>oom_badness + oom_score_adj"]
    H --> I["SIGKILL (code 137)<br/>oom_reaper libère le mm"]
    style B fill:#e8f1fb,stroke:#1d4ed8
    style D fill:#fff7e8,stroke:#9a5b06
    style G fill:#fff7e8,stroke:#9a5b06
    style F fill:#fdecec,stroke:#b91c1c
    style I fill:#fdecec,stroke:#b91c1c
    style OK fill:#e8f7f1,stroke:#047857
```

📐 **[Schéma : entonnoir reclaim → compaction → OOM et signaux associés](diagrams/reclaim-oom.svg)**

### `kswapd` vs reclaim direct

- **`kswapd`** : un thread noyau par nœud NUMA qui récupère en arrière-plan pour maintenir des marges de pages libres. Il travaille sans bloquer les applications. Réveillé quand une zone passe sous `watermark_low`, il s'endort au-dessus de `watermark_high`.
- **Reclaim direct** : quand une allocation ne peut pas être satisfaite immédiatement (zone sous `watermark_min`, ou allocation coûteuse/bloquante), le processus **alloueur** exécute lui-même le reclaim. Il scanne les LRU, attend les I/O de writeback ou de swap, puis réessaie. C'est ce qui incrémente `allocstall` et explique qu'un simple `malloc()` ou `read()` puisse durer des dizaines de millisecondes.

**Les watermarks** (par zone NUMA) dérivent de `vm.min_free_kbytes` : `min` est réparti entre les zones, `low ≈ 1,25 × min`, `high ≈ 1,5 × min`. En dessous de `min`, le noyau réserve de la mémoire aux allocations atomiques (IRQ, réseau) : seules les allocations d'urgence et le reclaim direct peuvent progresser.

**Exemple chiffré** : sur une machine de 64 Gio avec `min_free_kbytes = 67 584` (≈ 66 Mio), les puits sont de l'ordre de 66 / 82 / 99 Mio par zone. Porter `min_free_kbytes` à plusieurs gibioctets « pour avoir de la marge » ne crée pas de mémoire : cela **retire** de la mémoire utilisable à l'allocateur, déclenche du reclaim plus tôt et peut rendre les allocations plus difficiles. À l'inverse, une valeur trop faible sur un nœud à fort trafic réseau expose à des échecs d'allocation atomique.

### Le chemin complet d'une allocation qui manque de pages

Quand le buddy allocator ne trouve pas de page libre dans la zone demandée, `__alloc_pages_slowpath()` entre en jeu :

1. Si l'allocation est de faible priorité ou que la zone passe sous `low`, le noyau réveille `kswapd` et tente de récupérer du cache ou de l'anonyme.
2. Si la zone est sous `min` ou que l'allocateur est bloqué, le processus appelant entre en **reclaim direct** : il scanne les LRU de son cgroup et/ou du nœud avec une priorité croissante, attend les I/O, réessaie. `allocstall` s'incrémente.
3. Pour un ordre élevé (> 0), il tente la **compaction** (directe ou via `kcompactd`) avant de se replier sur un ordre plus faible ou d'échouer.
4. Si aucun progrès n'est possible et que l'allocation est critique (`__GFP_NOFAIL` ou contexte fatal), l'OOM killer est invoqué. Pour un `malloc` utilisateur sans swap, l'échec peut aussi se traduire par `NULL`/`ENOMEM` ; un `memset` sur une page déjà réservée se termine souvent par un OOM.

### Chronologie d'un service qui écrit 1 Mio de plus sous pression

1. `malloc`/`memset` : tant qu'il y a des pages libres au-dessus de `low`, l'allocation est rapide.
2. La zone passe sous `low` : `kswapd` se réveille, `pgscan`/`pgsteal` augmentent en arrière-plan.
3. Le besoin est immédiat : le processus entre en **reclaim direct**. Il évince d'abord les pages de fichier propres et froides (`inactive_file`) : presque gratuit.
4. S'il rencontre des pages sales, il déclenche ou attend leur writeback (`file_dirty`, `file_writeback`) : la latence passe de quelques µs à plusieurs ms, voire plus si le disque sature.
5. S'il doit récupérer de l'anonyme et que le swap est autorisé, il écrit vers le swap puis libère la page ; sans swap (`swap.max=0` ou pas de swap), l'anonyme n'est **pas** récupérable.
6. Si l'allocation demande un ordre élevé (THP, hugetlb, gros buffer), il tente la **compaction** (`compact_stall`) avant de se replier.
7. Si le reclaim ne libère plus rien (mémoire non récupérable, `mlock`, shmem sans swap, cgroup à `max`), l'allocation échoue ou l'OOM intervient.

### Listes LRU, refault et working set

Le noyau maintient des listes **actives/inactives** pour l'anonyme et le fichier, plus une liste **unevictable** (`mlock`, hugetlb). Tu les vois dans `memory.stat` : `active_anon`, `inactive_anon`, `active_file`, `inactive_file`, `unevictable`, `workingset_*`. Un gros `inactive_file` est généralement sain (cache froid récupérable) ; un `unevictable` élevé signifie que `mlock`/hugetlb bloquent le reclaim et rapprochent l'OOM.

Depuis Linux 4.8, le noyau garde des *shadow entries* pour les pages évincées : quand une page est rechargée, il calcule une **distance de refault** (`workingset_refault_file`/`_anon`). Un refault élevé signifie que le reclaim a évincé des pages encore nécessaires : le working set réel dépasse la mémoire disponible, ou la protection `low/min` est insuffisante. C'est plus fin que `pgmajfault` seul, car cela distingue un froid légitime d'un cycle récupération/rechargement coûteux.

### Exemple chiffré : lire `allocstall` et `pgsteal`

Sur un nœud de 8 Gio, un service lit en boucle 2 Gio de fichiers et alloue 5 Gio d'anonyme sans swap.

- **Au début** : le cache de 2 Gio est évincé sans douleur, `pgscan` et `pgsteal` augmentent ensemble, `pgsteal` porte surtout sur `file`, `allocstall` reste faible.
- **Ensuite** : il ne reste plus que de l'anonyme et du noyau non récupérable ; `pgscan` continue mais `pgsteal` stagne, `allocstall` explose, le reclaim direct devient visible dans la latence, puis l'OOM global ou de cgroup intervient.

**Règle de lecture** : compare sur une fenêtre les **deltas** de `pgscan`, `pgsteal` et `allocstall`. Un ratio `pgsteal/pgscan` qui s'effondre pendant que `allocstall` monte = mémoire de plus en plus difficile à récupérer, **bien avant** que l'OOM ne soit visible.

---

## 5.2 Limites de cgroup : sémantique exacte

| Réglage | Ce qu'il fait | Observable principal | Erreur fréquente | Bon usage |
|---|---|---|---|---|
| `memory.max` | limite dure : reclaim puis OOM de cgroup si insuffisant | `memory.current` plafonne ; `memory.events` `max`/`oom`/`oom_kill` | le fixer au niveau du régime sans marge de pic | pic soutenu + marge, testé sous charge |
| `memory.high` | frein : reclaim agressif et endormissement des allocations au-dessus du seuil | `memory.events high`, `memory.pressure` (`some`/`full`) montent, latence | le fixer sous le working set normal | lisser un service sans le tuer, avec marge sous `max` |
| `memory.low` | protection best-effort contre le reclaim des frères | reclaim épargne le groupe tant que la pression reste modérée | croire que c'est une garantie absolue | charges importantes non contractuelles |
| `memory.min` | protection dure : le reclaim ne descend pas sous `min` | pages protégées même sous pression | additionner des `min` > RAM réelle | charges critiques, somme des `min` ≤ mémoire garantie |
| `memory.swap.max` | plafonne le swap du cgroup (`0` = pas de swap) | `memory.swap.current`, `memory.swap.events` | croire que `0` évite l'OOM | dimensionner le swap quand la latence le permet |
| `memory.oom.group` | tue tout le cgroup au lieu d'un processus | `memory.events oom_group_kill` | laisser survivre un sidecar après la mort du principal | conteneurs/pods à cycle de vie unique |
| `memory.reclaim` | demande un reclaim proactif d'un volume | `memory.current` et `memory.stat` après écriture | boucler dessus sur le hot path | rendre du cache après un batch ou tester |

### `memory.max` : ce qui se passe vraiment

Le contrôleur mémoire facture chaque page au cgroup (`try_charge()`). Si l'usage dépasse `max`, la charge tente d'abord un **reclaim dans le cgroup** : éviction du page cache propre, écriture/swap de l'anonyme si autorisé. Si cela ne suffit toujours pas, `memory.events` incrémente `max` et le noyau entre dans l'**OOM de cgroup**. Il ne tue pas forcément à la première page : `max` peut s'incrémenter plusieurs fois pendant la lutte de reclaim avant `oom`.

**Détail important** : le compteur inclut la page que la tâche tente d'allouer. Si `memory.current` affiche exactement `memory.max`, c'est généralement que la limite est atteinte et que la page candidate a déclenché le reclaim.

**Les pages sales bloquent** : `file_dirty` et `file_writeback` ne peuvent pas être évincées tant qu'elles ne sont pas écrites. Un cgroup peut donc être bloqué sous `max` alors qu'il reste « du cache », simplement parce que ce cache est sale et que le stockage est saturé.

### `memory.high` : un frein, pas une limite

Quand une allocation fait dépasser `high`, le noyau ne tue pas : il appelle un reclaim ciblé sur le cgroup, puis, si l'usage reste au-dessus du seuil, **endort la tâche qui charge** (`mem_cgroup_handle_over_high()`) jusqu'à ce que la pression retombe ou qu'elle soit réveillée.

- Un `high` **trop bas** (ex. 50 % du working set normal) met le service en **throttling permanent** sans jamais déclencher d'OOM : les dashboards CPU/mémoire semblent calmes, la latence s'effondre. Les tâches restent bloquées dans le reclaim ou l'attente de seuil, ce qui se voit dans `memory.pressure` et la latence applicative.
- Un `high` **trop proche de `max`** n'a presque aucun effet de lissage.
- `high` ne **remplace pas** `max` : un service sous throttling peut quand même finir par atteindre `max` et être tué si sa charge continue de croître.

### `memory.low` / `memory.min` : protéger, pas plafonner

- `memory.min` est une **garantie dure** : tant que le parent a assez de mémoire pour honorer tous les `min` de ses enfants, le reclaim ne descend pas sous ce seuil. Si la pression globale est telle que les `min` ne peuvent pas être respectés partout, le noyau peut tuer des processus pour tenir les garanties (selon configuration et disponibilité).
- `memory.low` est une garantie **best-effort** : le noyau protège le cgroup tant qu'il reste de la mémoire non protégée chez ses frères ; si la pression augmente ou si plusieurs protégés dépassent le budget, la protection est réduite proportionnellement.
- **Ni l'une ni l'autre ne protège de votre propre `memory.max`** ni d'un OOM du nœud si la somme des protections dépasse la RAM réelle.

**Exemple chiffré de hiérarchie** : `app.slice` a `memory.max=1 Gio`. `svc-a` a `memory.max=700 Mio`, `svc-b` `500 Mio`. `svc-a` consomme 500 Mio, `svc-b` 400 Mio, `batch` 300 Mio : total 1,2 Gio pour un plafond parent de 1 Gio. Le noyau réclame dans les enfants (en respectant `batch` `min=100 Mio` s'il est protégé), puis, si la pression persiste, peut déclencher un OOM dans `app.slice` — donc tuer un processus d'un enfant **alors qu'aucun enfant n'a atteint sa propre limite**. D'où la règle : lire `memory.events` **aussi sur les parents**.

### `memory.oom.group` et `oom.group=1`

Quand un cgroup atteint sa limite et que le reclaim échoue, le noyau tue **un** processus du cgroup. Avec `memory.oom.group=1`, il tue **toutes les tâches** du cgroup. Pour un conteneur ou un pod, c'est le comportement attendu : tous les processus partagent le même cycle de vie, on ne veut pas qu'un sidecar survive à la mort du processus principal en laissant un conteneur « zombie » incohérent. `memory.events` expose `oom_kill` (une tâche) et `oom_group_kill` (tout le groupe).

### `memory.reclaim` (noyau 6.1+)

Écrire par exemple `100M` dans `memory.reclaim` demande au noyau de récupérer environ 100 Mo dans le cgroup, de manière proactive et best-effort. Utile pour rendre du cache après un gros traitement ou pour tester le reclaim sans attendre la pression. Coûteux (scan, I/O éventuelle) : ne pas l'utiliser en boucle sur le hot path. Vérifie l'existence du fichier (noyau plus ancien = absent). La demande porte sur les pages récupérables du cgroup (cache propre, anonyme si swap autorisé, slab récupérable attribué) ; si elle excède le récupérable, le noyau fait au mieux et peut ne pas atteindre la cible. **Mesure** `memory.current` et `memory.stat` avant/après plutôt que de te fier au code retour.

### Dimensionner `high` et `max` pas à pas

1. Mesure le **working set** réel (anon + shmem + noyau attribué + cache actif), pas le seul RSS, sur plusieurs minutes de charge normale.
2. Relève le **pic soutenu** sur au moins un cycle complet (journée, batch, déploiement).
3. Fixe `memory.max` au-dessus du pic soutenu avec une marge explicite. Exemple : anonyme de régime 120 Mio, pic 180 Mio, 200 Mio de cache utile ; le cache propre étant récupérable, dimensionne surtout l'anonyme non swappable (180 Mio + marge) et vérifie le comportement avec `swap.max=0`.
4. Place `memory.high` entre le régime soutenu et `max` (ex. 160–180 Mio si le régime est 120 et le pic 180) pour lisser avant la limite dure sans throttler en permanence.
5. Teste avec un générateur de charge et lis `memory.events`, `memory.pressure`, la latence : si `high` s'incrémente en permanence au repos, il est trop bas ; si `oom` apparaît avant tout `high`, il n'y a pas de marge ou `high` est trop proche de `max`.

> ⚠️ **Piège de dimensionnement** : fixer `max` au pic observé pendant un incident, sans marge, rend le service fragile au prochain pic ; fixer `max` à la somme des limites des conteneurs sans vérifier la capacité du parent et du nœud est une illusion.

---

## 5.3 Pression : PSI et indicateurs

`memory.pressure` (par cgroup) et `/proc/pressure/memory` (nœud) exposent :

- `some avg10/avg60/avg300` : pourcentage de temps où **au moins une** tâche a été retardée par un manque de mémoire.
- `full avg10/avg60/avg300` : pourcentage de temps où **toutes** les tâches non inactives ont été retardées. Plus grave ; spécifique à la mémoire et à l'I/O (pas de `full` pour le CPU).
- `total` : cumul en microsecondes depuis le démarrage (à lire en delta).

**Pourquoi PSI est plus fiable que le taux d'occupation** :

| Situation | `memory.current / max` | PSI | Interprétation |
|---|---:|---|---|
| Cache de 90 %, `full=0` | 90 % | calme | sain : le cache est récupérable |
| Cache de 70 %, `full` élevé | 70 % | grave | vrai problème : reclaim bloqué, fragmentation, swap, compaction |
| Anon collé à `max`, `full` monte | 100 % | grave | OOM imminent si rien n'est récupérable |
| `high` trop bas | 80 % de `max` | `some` permanent | throttling permanent, pas d'OOM |

`some`/`full` augmentent souvent **avant** l'OOM. C'est un signal d'alerte précoce.

### Lire `memory.pressure` et `memory.events` ensemble, pas à pas

1. Relève `memory.pressure` et `memory.events` à `T0`, puis à `T1` après un intervalle connu (ex. 60 s).
2. Calcule les **deltas** : `Δhigh = high(T1) - high(T0)`, etc. Un compteur qui ne bouge pas ne témoigne d'aucun nouvel épisode, même si sa valeur absolue est élevée.
3. Pour la PSI : `Δtotal / Δt` (en µs) donne la fraction de temps d'attente sur la fenêtre ; multiplie par 100 pour un pourcentage. `avg10` > `avg300` signale un épisode récent.
4. Interprète la combinaison :
   - `high` seul qui augmente → le frein fonctionne, le service ralentit mais survit ;
   - `max` qui augmente → la limite dure a été atteinte, le reclaim a été déclenché ;
   - `oom`/`oom_kill` qui augmentent → une victime a été choisie ;
   - `some` qui monte sans `full` → certaines tâches attendent ;
   - `full` non nul → toutes les tâches non inactives sont bloquées.
5. Corrèle avec `memory.stat` (`anon`, `file`, `file_dirty`, `inactive_file`) et `vmstat` (`allocstall`, `pgscan`, `pgsteal`) pour savoir **ce qui** a causé l'attente.
6. Agis selon la cause : cache propre → rien si la latence reste bonne ; cache sale → améliorer le stockage ou lisser les écritures ; anonyme sans swap → réduire le working set ou augmenter `max`/autoriser le swap ; `high` trop bas → le remonter.

### Scénario chiffré : même cgroup, deux services

Cgroup avec `memory.max=512M`, `memory.swap.max=0`.

**Cas A — service avec 300 Mio d'anonyme vivant et lecture en boucle d'un fichier de 1 Gio.**
`memory.current` se stabilise autour de 512 Mio : 300 Mio d'anon non récupérables + ≈ 212 Mio de page cache. À chaque nouveau bloc lu, le noyau facture une page de fichier, dépasse `max`, déclenche un reclaim qui évince les pages de fichier les plus anciennes (`pgscan`/`pgsteal` augmentent, `pgsteal` porte sur `file`). La lecture continue : **pas d'OOM**, mais `pgscan` élevé en continu et un `workingset_refault_file` non nul si le fichier est relu avant d'avoir été entièrement parcouru. Le service survit, mais son débit est plafonné par le scan du reclaim.

**Cas B — même cgroup, service avec 500 Mio d'anonyme et un fichier de 10 Mio.**
`memory.current` monte à 512 Mio avec 500 Mio d'anon et 12 Mio de fichier. Le reclaim ne trouve plus que quelques pages de fichier propres à évincer ; une fois épuisées, `memory.events` incrémente `max`, le reclaim échoue, puis `oom`/`oom_kill` apparaissent et un processus meurt.

| Indicateur (delta sur la fenêtre) | Cas A | Cas B |
|---|---|---|
| `pgsteal` | progresse, surtout `file` | stagne |
| `pgscan` | élevé | explose |
| `memory.events max` | reste bas | augmente |
| `memory.events oom` | 0 | > 0 |
| `anon` | 300 Mio (≈ 59 % de `max`) | 500 Mio (≈ 98 % de `max`) |
| Diagnostic | pression de cache saine | OOM imminent : working set incompatible |

> ⚠️ **Pièges** :
> - Alerter sur la valeur **absolue** de `memory.events` sans delta : un `oom_kill=3` peut dater de trois redémarrages.
> - Sur un cgroup recréé à chaque redémarrage de conteneur, les compteurs **repartent à zéro** : un incident récurrent peut être masqué. Corrèle avec les événements Kubernetes, `dmesg` et les redémarrages.
> - Regarder `memory.current` seul et manquer un `full` élevé qui explique la latence.

---

## 5.4 OOM : qui est tué, et pourquoi

### OOM global vs OOM de cgroup

| | OOM **global** (nœud) | OOM **de cgroup** |
|---|---|---|
| Déclencheur | nœud sans mémoire récupérable | cgroup à `memory.max` sans reclaim possible |
| Contrainte dans `dmesg` | `CONSTRAINT_NODE` | `CONSTRAINT_MEMCG` |
| Domaine de sélection | toutes les tâches éligibles du nœud | tâches du cgroup et de ses descendants |
| Victime | `oom_badness()` + `oom_score_adj` | idem, dans le cgroup ; tout le groupe si `oom.group=1` |
| Événement | `dmesg`, `oom_kill` sur le nœud | `memory.events` (`oom`, `oom_kill`, `oom_group_kill`), `dmesg` |

### Comment le noyau choisit la victime, pas à pas

1. Le déclencheur est identifié : `CONSTRAINT_MEMCG` (cgroup), `CONSTRAINT_NODE` (nœud), éventuellement `CONSTRAINT_CPUSET`. Le domaine de sélection est le cgroup fautif (et ses descendants) ou le nœud.
2. Pour chaque tâche éligible du domaine, `oom_badness()` calcule un score à partir des pages résidentes (anon, fichier, shmem), du swap utilisé et des tables de pages, normalisé par la taille du domaine, puis ajoute `oom_score_adj`. Une tâche à `-1000` obtient un score nul et n'est pas retenue pour l'OOM global ; elle reste exposée à un OOM de cgroup, à `oom.group` ou à un `SIGKILL`.
3. La tâche au score le plus élevé est choisie, avec un historique qui favorise les gros consommateurs.
4. Si `memory.oom.group=1`, le noyau tue **toutes** les tâches du cgroup et incrémente `oom_group_kill` ; sinon il tue une seule tâche et incrémente `oom_kill`.
5. `oom_reaper` libère le `mm` de la victime sans attendre la fin complète de sa mort : un processus bloqué en I/O (`D`) peut tarder à disparaître, ce qui explique qu'un OOM puisse être suivi d'un second OOM contre une autre tâche pendant la libération.
6. Le processus meurt avec `SIGKILL` (code 137 = 128 + 9) ; le runtime redémarre selon sa politique.

### Exemple chiffré : trois processus dans un cgroup de 300 Mio

Un pod contient un processus principal (200 Mio d'anonyme), un sidecar (60 Mio) et un petit helper (10 Mio), soit 270 Mio ; le pic suivant pousse le cgroup à 300 Mio sans swap et sans cache récupérable.

- **Sans `oom.group`** : l'OOM de cgroup choisit d'abord le processus principal (score le plus élevé, 200 Mio). Le sidecar et le helper **survivent** : le pod reste dans un état incohérent jusqu'au redémarrage ou au prochain OOM.
- **Avec `oom.group=1`** : les trois processus sont tués ensemble, le conteneur/pod redémarre proprement — mais le sidecar est tué aussi. Si ce sidecar devait survivre, il ne fallait pas le mettre dans le même cgroup de cycle de vie.

**Piège** : protéger le processus principal avec `oom_score_adj=-1000` en croyant qu'il survivra à un OOM de cgroup est faux : cela ne le protège que de l'OOM global (et encore, pas indéfiniment). La bonne réponse est de dimensionner `max` au-dessus du pic, de réduire le working set, ou de sortir le processus du cgroup concerné.

### Lire un rapport OOM du noyau

```text
oom-kill:constraint=CONSTRAINT_MEMCG,nodemask=(null),cpuset=cri-containerd-abc.scope,
mems_allowed=0,oom_memcg=/kubepods.slice/kubepods-burstable.slice/pod123,
task_memcg=/kubepods.slice/kubepods-burstable.slice/pod123/cri-containerd-abc.scope,
task=java,pid=4242,uid=1000
Memory cgroup out of memory: Killed process 4242 (java) total-vm:8320000kB,
anon-rss:524000kB, file-rss:12288kB, shmem-rss:4096kB, UID:1000 pgtables:1024kB
oom_score_adj:0
```

**Lecture** :

- `constraint=CONSTRAINT_MEMCG` : OOM de cgroup (par opposition à `CONSTRAINT_NODE` ou `CONSTRAINT_CPUSET`).
- `oom_memcg` : le cgroup dont la **limite** a été franchie ; `task_memcg` : le cgroup où vit la **victime**. Les deux peuvent différer : un processus d'un enfant peut être tué parce que le parent a atteint sa limite. C'est ce qui explique qu'un conteneur « sous sa limite » meure quand même.
- `task=java,pid=4242,uid=1000` : la victime.
- `anon-rss` : poste non récupérable sans swap ; `file-rss` : page cache mappé, récupérable en théorie ; `shmem-rss` : tmpfs/shmem, swappable seulement si le swap l'autorise ; `total-vm` : peut être énorme sans lien avec la consommation ; `pgtables` : coût des tables de pages ; `oom_score_adj` : politique appliquée.

**Collecte** : `dmesg -T`, `journalctl -k`, `kubectl describe pod`, `kubectl get events`, `journalctl -u kubelet`, `memory.events`, `memory.stat`, courbes `working_set`/`anon`/`file`/`shmem`/`swap`, redémarrages.

### Prévention

Dimensionner avec des profils de charge ; `memory.high` avec marge ; `memory.max` au-dessus du pic réel + marge ; `oom.group=1` pour les pods ; `min/low` pour les charges garanties ; surveiller PSI et `memory.events` ; limiter le page cache sale et les shmem ; préférer un stockage non mémoire pour les gros fichiers ; tester les scénarios de saturation ; prévoir un redémarrage/une éviction contrôlés plutôt qu'un OOM au hasard.

---

## 5.5 TP 5 — Pression et OOM dans un cgroup

**Objectif** : provoquer une pression contrôlée et un OOM dans un cgroup de test, lire les compteurs et expliquer la chronologie. **Machine de test ou VM uniquement.**

### Les cinq étapes

1. **OOM de cgroup contrôlé** : `memory.max=200M`, `memory.swap.max=0`, `memory.oom.group=1`. Alloue des pages anonymes par blocs de 1 Mo toutes les 100 ms jusqu'à 300 Mo, en affichant l'usage. Observe `memory.current`, `memory.events`, `memory.pressure`, `memory.stat`, `memory.peak`. Note le moment de l'OOM et la victime.
2. **`memory.high` sans `max`** (ou avec un `max` beaucoup plus haut, ex. `1G`) : `high=150M`. Observe le throttling, `memory.events high`, la latence des allocations (mesure le temps par pas de 1 Mo), `memory.pressure`. Combien de temps le programme met-il à dépasser 150 Mo ? Que se passe-t-il sans `max` ?
3. **Page cache** : lis un fichier de 300 Mo dans le même cgroup (ou mappe-le) en même temps que l'allocation anonyme. Observe la composition `anon`/`file` et le reclaim. Puis teste `memory.min`/`low` avec deux cgroups concurrents (un protégé, un « agresseur ») : lequel est récupéré ?
4. **`memory.reclaim`** : demande 50 Mo sur du cache propre, puis demande plus que le récupérable. Distingue « reclaim partiel best-effort » et « échec/demande ignorée ».
5. **Chronologie et dimensionnement** : transforme les observations en une décision justifiée (working set anon 120 Mio, pic 180 Mio, 200 Mio de fichiers lus) : choisir `high`, `max`, `swap.max`, `oom.group` avec des marges.

### Commandes de base

```bash
CG=/sys/fs/cgroup/demo-tp5
sudo mkdir -p "$CG"
echo "+memory" | sudo tee /sys/fs/cgroup/cgroup.subtree_control >/dev/null
echo 200M | sudo tee "$CG/memory.max"
echo 0    | sudo tee "$CG/memory.swap.max"
echo 1    | sudo tee "$CG/memory.oom.group"
# lancer le programme dans le cgroup, puis surveiller :
watch -n 1 'cat '"$CG"'/memory.current; cat '"$CG"'/memory.events; cat '"$CG"'/memory.pressure'
# chronologie après coup :
cat "$CG/memory.peak"; cat "$CG/memory.events"
dmesg -T | tail -30
```

**Nettoyage** : `echo 1 | sudo tee $CG/cgroup.kill`, `sudo rmdir $CG`, `echo "-memory" | sudo tee /sys/fs/cgroup/cgroup.subtree_control`. Vérifie `cgroup.procs` vide avant `rmdir`.

### Chronologie attendue

- `memory.current` augmente jusqu'à `memory.max`.
- Le reclaim tente de récupérer du cache.
- S'il n'y a que de l'anonyme non swappable (`swap.max=0`), `memory.events max` augmente, puis `oom`/`oom_kill` (et `oom_group_kill` si `oom.group=1`).
- Le processus est tué (`SIGKILL`, code 137). `memory.peak` reste au pic. `memory.pressure` `some`/`full` augmentent pendant la pression.
- Avec `high` plus bas que `max` : les allocations sont ralenties, le reclaim devient agressif avant d'atteindre `max`, `memory.events high` s'incrémente, mais **aucun OOM direct**. Si la pression persiste et que `max` est fixé, l'OOM peut quand même survenir. Sans `max`, le cgroup peut consommer jusqu'à ce que le parent ou le nœud réagisse.
- Avec du page cache : `memory.stat file` monte et le reclaim peut l'évincer sans OOM (les pages sales peuvent bloquer). Avec `memory.min/low` sur un cgroup protégé, le reclaim des parents l'épargne ; l'agresseur non protégé est récupéré en premier. `memory.reclaim` réduit `file` (ou l'anonyme swappable) de façon proactive ; demander plus que le récupérable ne crée pas de mémoire.

---

## 🧠 Vérifiez votre compréhension

1. Pourquoi un cgroup peut-il être tué par OOM alors qu'il reste du page cache ?
2. Que faire pour qu'un service ralentisse au lieu de mourir quand il approche de sa limite ? Et quel est le risque ?
3. Pourquoi `memory.min` ne protège-t-il pas un processus de son propre `memory.max` ?
4. Un service a `memory.current` stable, mais sa latence double et `memory.events high` grimpe. Quel est le diagnostic ?
5. Pourquoi `oom_score_adj=-1000` ne suffit-il pas à protéger le processus principal d'un pod ?
6. Que signifient `oom_memcg` et `task_memcg` quand ils diffèrent ?

<details><summary>Réponses</summary>

1. Parce que le page cache restant peut être **sale** (`file_dirty`/`file_writeback`) ou non évincé à temps (stockage saturé, pages mappées, verrouillées). Le reclaim ne peut pas le libérer assez vite, et si l'anonyme non swappable remplit la limite, l'OOM survient.
2. Placer `memory.high` entre le working set soutenu et `memory.max` : au-dessus de `high`, le noyau reclaim et endort les allocations (throttling), ce qui ralentit le service sans le tuer. Risque : si `high` est trop bas, throttling permanent et latence dégradée ; si la charge continue de croître, `max` peut quand même être atteint et l'OOM survenir.
3. Parce que `min` protège face au **reclaim des parents/frères**, pas contre la limite dure que le cgroup s'est lui-même fixée (`max`). Si son usage dépasse `max` sans reclaim possible, il est tué.
4. Le service est freiné par `memory.high` (throttling), pas en fuite : `memory.current` stable, `high` s'incrémente, PSI `some`/`full` monte. Il faut vérifier si `high` est trop bas par rapport au working set, ou si c'est voulu pour protéger les voisins.
5. Parce que `-1000` n'immunise que contre l'OOM **global** ; en OOM de **cgroup**, la sélection porte sur les tâches du cgroup et le processus peut être choisi (surtout s'il est le plus gros) ou tué avec tout le groupe par `oom.group=1`. Il faut dimensionner, réduire le working set ou sortir le processus du cgroup.
6. `oom_memcg` est le cgroup dont la **limite** a été franchie ; `task_memcg` est le cgroup de la **victime**. Ils diffèrent quand un parent (pod, slice) atteint sa limite et que le noyau tue un processus d'un cgroup enfant : le conteneur peut donc mourir « sous sa propre limite ».
</details>

---

## ⚠️ Les pièges du module 5

| Piège | Réalité |
|---|---|
| « `memory.max` tue immédiatement à la première page au-dessus » | il tente d'abord le reclaim ; `max` peut s'incrémenter plusieurs fois avant `oom` |
| « `memory.high` protège de l'OOM » | non : c'est un frein, il ralentit ; `max` reste la limite dure |
| « `memory.min` protège de tout » | non : seulement du reclaim des parents/frères, pas de son propre `max` |
| « `swap.max=0` évite les problèmes » | cela supprime la soupape et rapproche l'OOM |
| « `oom_score_adj=-1000` protège du kill » | seulement de l'OOM global ; pas de l'OOM de cgroup ni de `SIGKILL` |
| « `memory.events` se lit directement » | compteurs cumulatifs : lire en delta, et attention aux cgroups recréés |
| « `pgsteal` élevé = OOM » | non : c'est du reclaim qui fonctionne ; c'est `pgsteal` qui stagne avec `allocstall` qui monte qui inquiète |
| « `memory.reclaim` rend exactement ce qu'on demande » | best-effort : peut être partiel ou échouer |
| « `oom_reaper` a libéré la mémoire dès le message » | le message est émis avant que le `mm` soit réellement libéré : un second OOM est possible |

---

## ✅ Ce que tu sais faire à la fin du module 5

- [x] Décrire le chemin d'une allocation sous pression (kswapd, reclaim direct, compaction, OOM).
- [x] Lire les watermarks et expliquer le rôle de `min_free_kbytes`.
- [x] Choisir et justifier `memory.max`, `high`, `low`, `min`, `swap.max`, `oom.group`.
- [x] Lire `memory.pressure`, `memory.events` et `memory.stat` ensemble, en deltas.
- [x] Diagnostiquer un OOM (niveau, victime, cause) et lire `dmesg`.
- [x] Réaliser le TP 5 et rédiger une chronologie.

> **À retenir** : la mémoire n'est pas « pleine ou vide », elle est **récupérable ou non**. `max` tue, `high` freine, `low/min` protègent (partiellement), `swap` offre une soupape, et la PSI te dit si les applications souffrent vraiment.

---

> [← Module 4](05-module-4-cgroups-v2.md) · [Index](README.md) · [Module 6 →](07-module-6-partage-secrets.md)
