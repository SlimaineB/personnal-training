# Module 5 : Limites mémoire, reclaim, pression et OOM

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> - Le reclaim libère d'abord le fichier propre, puis les pages sales après writeback, puis l'anonyme via swap ; l'OOM est le dernier recours.
> - `kswapd` agit en arrière-plan ; le reclaim direct bloque l'allocateur et fait grimper `allocstall` et la latence.
> - `memory.max` plafonne et peut tuer ; `high` ralentit sans tuer ; `low` protège au mieux ; `min` protège durement ; `swap.max=0` rapproche l'OOM.
> - La PSI et `memory.events` lus en delta disent si le service souffre vraiment ; la composition `anon`/`file`/`shmem` dit pourquoi.
> - L'OOM de cgroup se distingue de l'OOM global par `CONSTRAINT_MEMCG`/`CONSTRAINT_NODE` ; `oom.group=1` tue tout le cgroup et `oom_score_adj=-1000` ne protège que de l'OOM global.

## 3. La construction mentale

![Reclaim, pression et OOM killer](assets/diagrams/reclaim-oom.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **6.1 Ce que fait le noyau quand la mémoire manque**
- **6.2 Sémantique exacte des limites de cgroup**
- **6.3 PSI, memory.events et lecture du working set**
- **6.4 OOM : qui est tué, pourquoi et comment le prévenir**

## 4. Le mécanisme réel

### 6.1 Ce que fait le noyau quand la mémoire manque

Quand une allocation ne trouve pas de page libre, le noyau ne tue pas immédiatement : il **réclame** (*reclaim*). L'ordre général est : éviction du page cache propre (coût quasi nul, pas d'I/O), puis pages sales après writeback, puis pages anonymes et shmem vers le swap si disponible (écriture + compression éventuelle), puis slab récupérable (dentries, inodes) selon `vfs_cache_pressure`. Si le reclaim ne suffit pas : **compaction** pour les allocations d'ordre élevé, **reclaim direct** dans le processus alloueur, puis **OOM killer** en dernier recours. Le mot « récupérer » signifie rendre une page physique disponible, pas détruire la donnée.

Deux modes de reclaim coexistent. **`kswapd`**, thread noyau par nœud NUMA, travaille en arrière-plan pour maintenir des marges de pages libres : il est réveillé quand une zone passe sous le watermark `low` et s'endort au-dessus de `high`. Le **reclaim direct** s'exécute dans le contexte du processus qui alloue lorsqu'une allocation ne peut être satisfaite immédiatement : il scanne les LRU de son cgroup et/ou du nœud, attend les I/O de writeback ou de swap, incrémente `allocstall`, et explique qu'un `malloc` ou un `read` puisse durer des dizaines de millisecondes. Les **watermarks** sont calculés depuis `vm.min_free_kbytes` : `low` vaut environ 1,25 × `min`, `high` 1,5 × `min`. En dessous de `min`, seules les allocations d'urgence et le reclaim direct progressent. Augmenter `min_free_kbytes` « pour avoir de la marge » réduit en réalité la mémoire utilisable et déclenche du reclaim plus tôt.

**Chronologie d'une allocation sous pression.** Tant que la zone est au-dessus de `low`, le buddy allocator sert la page. Sous `low`, `kswapd` est réveillé ; `pgscan`/`pgsteal` augmentent sans bloquer. Si le besoin est immédiat, le processus entre en reclaim direct : fichier propre d'abord, puis pages sales avec attente de writeback, puis anonyme vers le swap si autorisé. Pour un ordre élevé, la compaction ajoute un pic de CPU et de latence (`compact_stall`). Si le reclaim ne libère plus rien, l'allocation échoue ou l'OOM intervient.

**Exemple chiffré.** Sur un nœud de 8 Gio, un service lit 2 Gio de fichiers en boucle et alloue 5 Gio d'anonyme sans swap. Le cache est d'abord évincé sans douleur ; quand il ne reste que de l'anonyme et du noyau non récupérable, `pgscan` continue mais `pgsteal` stagne, `allocstall` explose, puis l'OOM tranche.

Le noyau maintient aussi les listes **LRU** visibles dans `memory.stat` : `active_anon`, `inactive_anon`, `active_file`, `inactive_file`, `unevictable`. Un gros `inactive_file` est généralement sain (cache froid récupérable) ; un `unevictable` élevé (`mlock`, hugetlb) réduit la marge de reclaim. Les **shadow entries** du page cache permettent depuis Linux 4.8 de détecter les **refaults** : une page évincée puis rechargée rapidement incrémente `workingset_refault_file`/`workingset_refault_anon`, signe d'un working set trop grand pour la mémoire disponible ou d'une protection insuffisante (`memory.low`/`min`).

**Piège** : conclure « il reste 1 Gio de cache, donc pas de problème » sans distinguer cache propre, sale et shmem non swappable. **Piège** : croire que le reclaim direct est réservé aux serveurs surchargés ; il frappe aussi un cgroup à `memory.max` quand le cache propre s'épuise. **Piège** : confondre watermarks du nœud (globaux, par zone NUMA) et limites de cgroup (par groupe). **Piège** : lire `pgscan`/`pgsteal` en valeur absolue alors qu'ils sont cumulatifs.

### 6.2 Sémantique exacte des limites de cgroup

Les fichiers du contrôleur mémoire ont des rôles distincts qu'il ne faut pas confondre. **`memory.max`** est le plafond dur : quand `memory.current` l'atteint, le noyau tente un reclaim dans le cgroup (cache propre, puis anonyme/shmem si le swap est autorisé) ; s'il ne peut pas assez libérer, il déclenche l'**OOM du cgroup** (un processus, ou tout le cgroup avec `memory.oom.group=1`). Les événements `max` peuvent s'incrémenter plusieurs fois pendant la lutte de reclaim avant `oom`/`oom_kill`. `memory.max` inclut la page candidate à l'allocation : un `current` exactement égal à `max` signifie généralement que la limite a été atteinte. **`memory.high`** est un frein : au-dessus, le noyau réclame agressivement puis endort les tâches qui chargent (`mem_cgroup_handle_over_high()`) jusqu'à ce que la pression retombe. Aucun OOM direct, mais un débit et une latence dégradés : un `high` placé sous le working set normal produit un throttling permanent, invisible sur les dashboards CPU/mémoire mais visible dans `memory.events high` et la latence.

**`memory.low`** protège *au mieux* contre le reclaim exercé par les frères et les ancêtres : le cgroup est épargné tant que la pression reste modérée ; si plusieurs protégés dépassent le budget, la protection peut céder. **`memory.min`** est une protection dure : le reclaim ne descend pas sous ce seuil tant que le parent peut honorer tous les `min` de ses enfants ; si la somme des `min` excède la mémoire garantie, le noyau peut tuer des processus pour tenir les engagements. Ni `low` ni `min` ne protègent contre le propre `memory.max` du cgroup ni contre un OOM du nœud. **`memory.swap.max`** plafonne le swap ; `0` l'interdit, ce qui rend l'anonyme non récupérable et rapproche l'OOM. **`memory.oom.group=1`** tue toutes les tâches du cgroup au lieu d'une seule, comportement attendu pour un conteneur ou un pod dont tous les processus partagent le même cycle de vie. **`memory.reclaim`** (noyau 6.1+) permet de demander un reclaim proactif best-effort, coûteux et à ne pas boucler sur le hot path. **`memory.peak`** garde le pic depuis la création.

**Tableau de synthèse.**

| Réglage | Effet | Observable | Erreur fréquente | Bon usage |
|---|---|---|---|---|
| `memory.max` | Limite dure : reclaim puis OOM de cgroup | `events` `max`/`oom`/`oom_kill`, `current` plafonne | Fixer au régime sans marge de pic | Pic soutenu + marge testé sous charge |
| `memory.high` | Frein : reclaim agressif, endormissement des allocations | `events high`, PSI, latence | Le placer sous le working set | Lisser sous `max` avec marge |
| `memory.low` | Protection best-effort entre frères | Reclaim épargne le groupe | Croire à une garantie absolue | Charges importantes |
| `memory.min` | Protection dure | Pages protégées sous pression | Somme des `min` > RAM garantie | Charges critiques, somme bornée |
| `memory.swap.max` | Plafond de swap (`0` = aucun) | `memory.swap.current` | Croire que `0` évite l'OOM | Dimensionner le swap selon la latence |
| `memory.oom.group` | Tue tout le cgroup | `events oom_group_kill` | Laisser survivre un sidecar | Conteneurs/pods unitaires |
| `memory.reclaim` | Reclaim proactif | `current`/`stat` après écriture | Boucler dessus | Après un batch ou pour tester |

**Mécanique de la charge (`try_charge`).** Chaque page facturée incrémente la charge du cgroup. Au dépassement de `max`, un reclaim ciblé est déclenché ; s'il échoue, l'OOM intervient. Les pages sales (`file_dirty`, `file_writeback`) ne pouvant pas être évincées avant écriture, un cgroup peut rester bloqué sous `max` avec « du cache » simplement parce que ce cache est sale.

**Dimensionner `high` et `max`.** Mesurez le working set réel et le pic soutenu sur un cycle complet, placez `max` au-dessus du pic avec une marge explicite, puis `high` entre le régime et `max` (par exemple 160-180 Mio pour un régime à 120 Mio et un pic à 180 Mio). Testez avec une charge et lisez `memory.events` et `memory.pressure` : un `high` qui s'incrémente au repos est trop bas.

**Exemple chiffré.** Pour 120 Mio d'anonyme en régime, un pic à 180 Mio et 200 Mio de cache utile, dimensionnez surtout l'anonyme non swappable : `high` vers 160-180 Mio, `max` au-dessus du pic avec marge, comportement vérifié avec `swap.max=0`. **Piège** : fixer `max` au pic de l'incident sans marge. **Piège** : additionner les `max` des enfants sans vérifier la capacité du parent. **Piège** : croire que `high` protège d'un OOM ; il ralentit seulement. **Piège** : confondre `memory.events` (agrégé) et `memory.events.local`.

### 6.3 PSI, memory.events et lecture du working set

La **PSI** répond à « les tâches perdent-elles du temps à cause de la mémoire ? », là où `memory.current` répond à « combien est utilisé ? ». `/proc/pressure/memory` donne la vue nœud, `memory.pressure` la vue cgroup. `some` = temps où au moins une tâche a été retardée ; `full` = temps où toutes les tâches non inactives ont été bloquées. `avg10`, `avg60`, `avg300` lissent le signal ; `total` est un cumul en microsecondes. Un système à 90 % d'occupation avec `full=0` peut être sain ; à 60 % avec un `full` élevé, il souffre réellement. La PSI monte souvent avant l'OOM.

**Lire `memory.pressure` et `memory.events` ensemble.** Relevez les deux fichiers sur un intervalle connu, calculez les deltas (`high`, `max`, `oom`, `oom_kill`) et `delta(total) / delta(t)` pour la PSI. `high` seul = frein actif, le service ralentit mais survit ; `max` = limite dure et reclaim ; `oom`/`oom_kill` = victime choisie ; `some` sans `full` = certaines tâches attendent ; `full` non nul = toutes les tâches non inactives sont bloquées. Corrélez avec `memory.stat` (`anon`, `file`, `file_dirty`, `inactive_file`) et `vmstat` (`allocstall`, `pgscan`, `pgsteal`) pour identifier la cause, puis agissez : cache propre → rien si la latence reste bonne ; cache sale → stockage ou lissage des écritures ; anonyme sans swap → réduire le working set ou augmenter `max` ; `high` trop bas → le remonter.

**Scénario comparatif.** Cgroup `memory.max=512M`, `swap.max=0`. Cas A : 300 Mio d'anonyme et 212 Mio de cache lu en boucle ; `pgsteal` porte sur `file`, `oom` reste à 0, le débit est plafonné par le reclaim. Cas B : 500 Mio d'anonyme et 12 Mio de fichier ; le reclaim ne trouve presque plus de pages propres, `max` s'incrémente, puis `oom`/`oom_kill` apparaissent. À limite égale, la composition et la pression décident de l'issue.

**Indicateurs complémentaires.** `workingset_refault_file` et `workingset_refault_anon` comptent les pages évincées puis rechargées : un refault élevé signifie que le working set dépasse la limite ou que le reclaim évince des pages encore utiles. `pgmajfault` élevé indique des I/O de pages (swap ou fichier). `allocstall` élevé indique du reclaim direct. `memory.swap.current` et `memory.swap.peak` montrent la pression sortie en swap. Tous les compteurs de cgroup sont **cumulatifs depuis la création** ; un cgroup recréé à chaque redémarrage de conteneur repart à zéro, ce qui peut masquer un incident récurrent. Corrélez toujours avec `dmesg` et les événements de redémarrage.

**Piège** : alerter sur la valeur absolue de `memory.events` ; utilisez des dérivées sur fenêtre. **Piège** : regarder `memory.current` seul et manquer un `full` élevé qui explique la latence. **Piège** : confondre `memory.events` agrégé et `memory.events.local`. **Piège** : croire que `total` de la PSI est un pourcentage instantané ; c'est un cumul depuis le démarrage.

### 6.4 OOM : qui est tué, pourquoi et comment le prévenir

Il existe deux OOM. L'**OOM global** survient quand un nœud NUMA n'a plus de mémoire récupérable (`CONSTRAINT_NODE` dans `dmesg`) ; le noyau choisit une victime parmi toutes les tâches éligibles du nœud. L'**OOM de cgroup** survient quand un cgroup atteint `memory.max` sans reclaim possible (`CONSTRAINT_MEMCG`) ; la victime est choisie parmi les tâches du cgroup et de ses descendants. Un processus d'un sous-cgroup enfant peut être tué parce que le parent a atteint sa limite, ce qui explique qu'un conteneur semble « sous sa limite » alors que le pod ou la racine a déclenché l'OOM : dans le rapport noyau, `oom_memcg` désigne le cgroup dont la limite a été franchie et `task_memcg` celui où réside la victime.

**Comment le noyau choisit la victime.** Pour chaque tâche éligible du domaine, `oom_badness()` calcule un score à partir des pages résidentes (anon, fichier, shmem), du swap et des tables de pages, normalisé par la taille du domaine, puis applique `oom_score_adj` (de -1000 à +1000). Un ajustement de -1000 annule le score et rend la tâche inéligible à l'OOM global ; il ne la protège ni d'un OOM de cgroup, ni de `oom.group`, ni d'un `SIGKILL`. La tâche au score le plus élevé est retenue. Si `memory.oom.group=1`, le noyau tue toutes les tâches du cgroup et incrémente `oom_group_kill` ; sinon il tue une seule tâche et incrémente `oom_kill`. Le thread `oom_reaper` libère ensuite le `mm` de la victime sans attendre la fin complète de sa mort : un processus bloqué en état `D` peut donc produire un second OOM dans les instants qui suivent. Le processus meurt avec `SIGKILL` (code 137).

**Chronologie typique.** `memory.current` monte vers `memory.max` ; le reclaim s'intensifie (`pgscan`, `pgsteal`, `workingset_refault`, `allocstall`) et `memory.events max` augmente. Si le reclaim échoue (anon sans swap, `mlock`, `unevictable`, slab non récupérable, cache sale bloqué), le noyau tue : `oom`/`oom_kill` s'incrémentent, `dmesg`/`journalctl -k` trace `oom-kill:constraint=CONSTRAINT_MEMCG,...` avec `anon-rss`, `file-rss`, `shmem-rss`, `pgtables` et `oom_score_adj`, et le processus disparaît avec le code 137.

**Exemple chiffré.** Un pod contient un principal (200 Mio d'anonyme), un sidecar (60 Mio) et un helper (10 Mio). Sans `oom.group`, l'OOM tue probablement le principal et laisse le pod incohérent ; avec `oom.group=1`, les trois meurent ensemble et le conteneur redémarre proprement, mais le sidecar critique est aussi tué. Un sidecar qui doit survivre ne doit pas partager le même cgroup de cycle de vie. **Piège** : croire que `oom_score_adj=-1000` protège d'un OOM de cgroup ; cela ne protège que de l'OOM global.

**Facteurs qui rendent l'OOM surprenant** : page cache facturé au cgroup (récupérable, sauf s'il est sale) ; shmem de `/dev/shm` ou d'`emptyDir` mémoire ; slab et sockets ; `mlock`/huge pages ; limite d'un parent plus restrictive ; THP qui arrondit par blocs de 2 Mio ; `oom_score_adj` mal placé. La prévention combine dimensionnement avec profil de charge, `memory.high` avec marge sous `memory.max`, `memory.max` au-dessus du pic soutenu, `memory.oom.group=1` pour les pods, `memory.min`/`low` pour les charges garanties, surveillance de la PSI et de `memory.events`, limitation du cache sale et des shmem, test de saturation, et redémarrage/éviction contrôlés.

**Piège** : augmenter `memory.max` sans lire `memory.events`, le pic et la composition. Si la cause est une fuite, vous ne gagnez que quelques heures ; si la cause est un cache sale bloqué, augmenter la limite ne règle pas le stockage. **Piège** : conclure à un OOM à partir du seul code 137 ; une sonde, un `kubectl delete` ou une préemption produisent aussi 137. **Piège** : lire `memory.events` d'un conteneur recréé : ses compteurs repartent de zéro.

## 5. L'application

**Objectifs du chapitre**

- Comprendre comment le noyau applique `memory.high`, `memory.max`, `memory.low/min`, `swap.max` et la hiérarchie des cgroups.
- Suivre le reclaim : listes LRU, scanners, `kswapd`, reclaim direct, `allocstall`, compaction, PSI.
- Analyser et prévenir l'OOM : sélection de la victime, OOM global vs cgroup, `oom.group`, `oom_score_adj`, pièges en conteneur.
- Utiliser `memory.reclaim`, `memory.pressure`, `memory.events`, `memory.stat` et les bons seuils d'alerte.
- Réaliser le TP 5 : provoquer une pression contrôlée et un OOM dans un cgroup, puis diagnostiquer.

**Mise en pratique guidée**

- **5.5 TP 5 : Pression et OOM dans un cgroup** — provoquer une pression contrôlée et un OOM dans un cgroup de test, lire les compteurs et expliquer la chronologie.
  - Étapes : Programme et commandes prêts à copier

## 6. La vérification

1. Quelle est la différence de comportement entre `memory.high` et `memory.max` ?
2. Pourquoi `memory.current` peut-il augmenter alors que le processus n'alloue pas de mémoire anonyme ?
3. Pourquoi PSI est-il un meilleur signal d'alerte que le taux d'occupation mémoire ?
4. Pourquoi `memory.oom.group=1` est-il recommandé pour un pod ?
5. Pourquoi un processus peut-il être tué par un OOM alors que son propre cgroup a de la marge ?

<details>
<summary>Réponses</summary>

1. `high` déclenche du throttling et un reclaim plus agressif sans tuer directement :
    - `max` est une limite dure qui déclenche reclaim puis OOM du cgroup si la mémoire ne peut être récupérée.

2. Parce que `memory.current` inclut le page cache, shmem, slab, sockets, tables de pages et piles comptabilisés dans le cgroup :
    - Lire ou mapper un fichier augmente le cache compté dans le groupe.

3. Parce que PSI mesure le temps réel perdu à cause de la pression (reclaim, attentes), alors que le taux d'occupation ne dit pas si le système souffre : un cache élevé peut être sain, une pression élevée est un problème direct.

4. Parce qu'un pod est une unité de vie :
    - Laisser survivre un processus secondaire après la mort du processus principal crée un état incohérent.
    - Tuer tout le groupe simplifie le redémarrage et la cohérence.

5. Parce que les limites du parent ou du nœud peuvent être atteintes, ou un OOM global peut survenir :
    - Les pages comptées dans d'autres cgroups (shmem partagé) ou la contrainte de nœud peuvent aussi affecter le processus.


> **À retenir**
> - **`high` lisse et throttlé, `max` tue, `low/min` protègent, `swap.max` borne le swap, `oom.group` tue le groupe.**
> - **Le reclaim direct et le writeback créent des pics ; PSI (`some`/`full`) est le signal d'alerte.**
> - **L'OOM n'est pas seulement une question de RSS** : page cache, shmem, slab, hiérarchie et nœud comptent.
> - **Dimensionnez avec les pics, testez la saturation, surveillez les événements.**

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre comment le noyau applique `memory.high`, `memory.max`, `memory.low/min`, `swap.max` et la hiérarchie des cgroups.
> - Suivre le reclaim : listes LRU, scanners, `kswapd`, reclaim direct, `allocstall`, compaction, PSI.
> - Analyser et prévenir l'OOM : sélection de la victime, OOM global vs cgroup, `oom.group`, `oom_score_adj`, pièges en conteneur.
> - Utiliser `memory.reclaim`, `memory.pressure`, `memory.events`, `memory.stat` et les bons seuils d'alerte.
> - Réaliser le TP 5 : provoquer une pression contrôlée et un OOM dans un cgroup, puis diagnostiquer.

**Durée** : 5 h · **Prérequis** : Modules 1-4 · **TP associé** : TP 5.

## 5.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module est le cœur du diagnostic de pression mémoire. Il suppose acquis le chapitre 0 (P.6 types de pages, P.8 swap/reclaim/overcommit/PSI, P.9 comptabilité, P.10 cgroups v2) et les modules 1 à 4. Voici les termes à maîtriser avant de continuer :

- **Reclaim** : processus par lequel le noyau libère des pages physiques (éviction de page cache propre, writeback de pages sales, swap de l'anonyme/shmem, libération de slab récupérable). Ce n'est pas synonyme de « tuer un processus » ; l'OOM est le dernier recours.
- **LRU** : listes de pages (`active_anon`, `inactive_anon`, `active_file`, `inactive_file`, `unevictable`) qui ordonnent les candidates au reclaim ; une page récemment utilisée est promue, une page froide est candidate à l'éviction.
- **kswapd / reclaim direct / `allocstall`** : `kswapd` est un thread noyau par nœud NUMA qui récupère en arrière-plan ; le **reclaim direct** s'exécute dans le processus qui alloue quand la pression est trop forte, ce qui bloque l'application et incrémente `allocstall`.
- **Watermark (`min`/`low`/`high`)** : seuils de pages libres par zone NUMA, dérivés de `vm.min_free_kbytes`. Sous `low`, `kswapd` est réveillé ; sous `min`, seules les allocations d'urgence et le reclaim direct peuvent progresser. Ce ne sont pas des limites de cgroup.
- **Compaction** : déplacement de pages mobiles pour créer un bloc contigu (souvent pour THP/hugetlb) ; peut bloquer ou échouer et créer des pics de latence.
- **Overcommit** : politique d'acceptation des réservations virtuelles (`vm.overcommit_memory` = 0 heuristique, 1 toujours, 2 strict). Le risque est la **faute différée** : le processus meurt ou échoue au moment où il touche la mémoire, pas à la réservation.
- **OOM global / OOM de cgroup** : l'OOM global intervient quand le nœud NUMA n'a plus de mémoire récupérable (`CONSTRAINT_NODE` dans `dmesg`) ; l'OOM de cgroup intervient quand un cgroup atteint `memory.max` sans reclaim possible (`CONSTRAINT_MEMCG`).
- **`memory.high`, `memory.max`, `memory.low`, `memory.min`, `memory.swap.max`** : respectivement seuil de throttling, limite dure, protection best-effort, protection dure, plafond de swap. Relire le module 4 pour la sémantique exacte.
- **`memory.oom.group`** : si `1`, un OOM de cgroup tue toutes les tâches du cgroup au lieu d'une seule ; recommandé pour les conteneurs/pods dont tous les processus partagent le même cycle de vie.
- **`oom_score` / `oom_score_adj`** : score calculé par `oom_badness()` (taille résidente, swap, tables de pages, etc.) modulé par un ajustement de -1000 à +1000 ; `-1000` rend la tâche inéligible à l'OOM global mais ne protège pas d'un OOM de cgroup, d'un `cgroup.kill` ou d'un `SIGKILL`.
- **PSI (`some`, `full`)** : `some` = au moins une tâche retardée ; `full` = toutes les tâches non inactives retardées. `memory.pressure` (cgroup) et `/proc/pressure/memory` (nœud) exposent `avg10/avg60/avg300` et `total` (cumul en µs).
- **Refault / `workingset_refault`** : page évincée puis rechargée rapidement ; un compteur de refault élevé signifie que le working set dépasse la mémoire disponible ou que le reclaim a évincé des pages encore utiles.
- **`memory.reclaim`** : fichier d'écriture permettant de demander un reclaim proactif (best-effort) d'un nombre d'octets dans un cgroup (noyau 6.1+).
- **`memory.events` / `memory.events.local`** : compteurs d'événements (`low`, `high`, `max`, `oom`, `oom_kill`, `oom_group_kill`) ; le premier agrège les descendants, le second ne compte que le cgroup lui-même. Toujours lus en delta car cumulatifs depuis la création.

Renvois : P.8 du chapitre 0 pour le modèle de reclaim/swap/PSI, module 1 pour `oom_score_adj`, module 4 pour `memory.max`/`high`/`low`/`min` et `memory.stat`.

Quand la mémoire manque, le noyau ne « supprime » pas au hasard : il tente d'abord de **réclamer** (*reclaim*) des pages récupérables. Les pages de fichier propres peuvent être jetées, les pages sales doivent être écrites, les pages anonymes peuvent aller dans le swap. Le **swappiness** oriente ce choix, mais il ne décrit pas une quantité de swap : il exprime une préférence relative entre réclamer du file-backed et de l'anonyme. Si la récupération échoue ou coûte trop cher, le noyau peut throttler les allocations ou déclencher l'**OOM killer**.

L'**overcommit** permet d'accepter des allocations virtuelles au-delà de la RAM disponible, en pariant que tout le monde ne touchera pas tout en même temps. Le mode heuristique, le mode strict et le mode « toujours » changent le risque : en mode strict, `malloc` peut échouer plus tôt au lieu de laisser l'OOM tuer plus tard. L'**OOM score** classe les processus à sacrifier selon leur consommation, leur durée de vie et les réglages (`oom_score_adj`). Dans un cgroup, l'OOM peut être local au groupe : le noyau tue un processus du cgroup fautif plutôt que de prendre une victime globale, ce qui est essentiel en multi-tenant.

La **PSI** mesure le temps où les tâches sont bloquées par la pression mémoire (`some`/`full`), ce qui distingue une machine « pleine » d'une machine « lente ». Le module apprend à relier ces signaux : page faults, reclaim, swap, compaction, `memory.events`, OOM et throttling. Le bon réflexe est de prévenir par le dimensionnement et les limites, pas de subir un OOM et de chercher le coupable après coup.

## 5.1 Ce que fait le noyau quand la mémoire manque

Quand une allocation ne trouve pas de page libre, le noyau tente de **récupérer** (reclaim) des pages :

1. **Page cache propre** : éviction simple, pas d'I/O (les pages sont déjà sur disque) ; c'est le reclaim le moins coûteux.
2. **Pages anonymes / shmem** : écriture en swap (ou compression zswap/zram, ou zram) avant libération ; coût I/O et CPU.
3. **Pages sales** : writeback puis libération ; peut bloquer.
4. **Slab récupérable** : dentries/inodes selon pression (`vfs_cache_pressure`).
5. Si le reclaim ne suffit pas : **compaction** (pour les allocations d'ordre élevé), **reclaim direct** dans le contexte de l'allocation (l'application attend), **OOM killer** en dernier recours.

Deux modes de reclaim :

- **kswapd** (par nœud NUMA) : thread de fond qui maintient des marges de pages libres ; réveillé quand les zones passent sous des seuils (`watermark_low`/`watermark_high`). Il travaille en arrière-plan et peut être plus ou moins agressif.
- **Reclaim direct** : quand une allocation ne peut être satisfaite immédiatement, le processus allouateur exécute lui-même le reclaim (`allocstall`), ce qui augmente sa latence et peut bloquer. C'est la cause de nombreux pics applicatifs.

À cela s'ajoutent la **fragmentation** et la **compaction** : une allocation de 2 Mo (THP) peut déclencher une compaction synchrone, coûteuse en CPU, alors qu'il reste des pages libres fragmentées.

**Listes LRU** : le noyau maintient des listes actives/inactives pour l'anonyme et le fichier (et une liste non évincable pour `mlock`/`unevictable`). Il promeut/dégrade les pages selon les accès, ce qui influence l'ordre de récupération. Vous les voyez dans `memory.stat`: `active_anon`, `inactive_anon`, `active_file`, `inactive_file`, `unevictable`, `workingset_*`. Un gros `inactive_file` est généralement sain (cache froid récupérable) ; un `unevictable` élevé signifie que `mlock`/huge pages bloquent le reclaim, ce qui peut précipiter l'OOM.

**Le chemin complet d'une allocation qui manque de pages.** Quand le buddy allocator ne trouve pas de page libre dans la zone demandée, `__alloc_pages_slowpath()` entre en jeu dans un ordre assez précis. D'abord, si l'allocation est de faible priorité ou que la zone passe sous le watermark `low`, le noyau réveille `kswapd` pour le nœud et tente de récupérer du page cache ou de l'anonyme. Si la zone est sous le watermark `min` ou que l'allocateur est bloqué (`costly_order`, fragmentation), le processus appelant entre lui-même en **reclaim direct** : il scanne les LRU de son cgroup et/ou du nœud avec une priorité de plus en plus agressive, attend les I/O de writeback ou de swap, puis réessaie. C'est ce passage qui incrémente `allocstall` et qui explique qu'une simple `read()` ou `malloc()` puisse durer des dizaines de millisecondes. Pour une allocation d'ordre élevé (> 0), le noyau tente aussi la **compaction** (directe ou via `kcompactd`) avant de retomber sur des ordres plus faibles ou d'échouer. Enfin, si aucun progrès n'est possible et que l'allocation est `__GFP_NOFAIL` ou fatale au contexte, l'OOM killer est invoqué ; pour un `malloc` utilisateur sans swap, l'échec peut aussi se traduire par `NULL`/`ENOMEM` ou par un OOM de cgroup selon le contexte de charge.

**Chronologie complète d'une allocation qui déclenche du reclaim, pas à pas.** Reprenons le cas d'un service qui écrit 1 Mio de plus alors que le nœud est sous pression :

1. Le processus appelle `malloc`/`memset` : le noyau tente d'obtenir une page depuis le buddy allocator. Tant qu'il y a des pages libres au-dessus du watermark `low`, l'allocation est rapide et il ne se passe rien de visible.
2. La zone passe sous `low` : le noyau réveille `kswapd` pour le nœud. `kswapd` commence à scanner les LRU en arrière-plan et `pgscan`/`pgsteal` augmentent, sans bloquer le processus.
3. Le besoin est immédiat et les pages libres manquent : le processus entre en **reclaim direct**. Il évince d'abord les pages de fichier propres et froides (`inactive_file`), ce qui est presque gratuit : `pgsteal` progresse.
4. S'il rencontre des pages sales, il lance ou attend leur writeback (`file_dirty`/`file_writeback`, I/O disque). C'est ici que la latence peut passer de quelques microsecondes à plusieurs millisecondes, voire plus si le disque est saturé.
5. S'il doit récupérer de l'anonyme et que le swap est autorisé, il écrit vers le swap puis libère la page ; sans swap (`swap.max=0` ou pas de swap), les pages anonymes ne sont **pas** récupérables.
6. Si l'allocation demandait un ordre élevé (THP, hugetlb, gros buffer), le noyau tente la **compaction** avant de se replier sur un ordre plus faible ou d'échouer. Cela peut ajouter un pic de CPU et de latence (`compact_stall`).
7. Si après plusieurs passes le reclaim ne libère rien de plus (mémoire non récupérable, `mlock`, shmem sans swap, cgroup à `max`), l'allocation échoue ou l'OOM intervient. Dans un cgroup, c'est l'OOM de cgroup ; sur le nœud, l'OOM global. Le processus peut aussi recevoir `ENOMEM`/`NULL` selon le contexte, mais un `memset` sur une page déjà réservée se termine souvent par un OOM plutôt qu'un retour d'erreur.

**Exemple chiffré : lire `allocstall` et `pgsteal`.** Sur un nœud de 8 Gio, un service lit en boucle 2 Gio de fichiers et alloue 5 Gio d'anonyme sans swap. Au début, le cache de 2 Gio est évincé sans douleur : `pgscan` et `pgsteal` augmentent ensemble, `pgsteal` porte surtout sur `file`, `allocstall` reste faible. Quand il ne reste plus que de l'anonyme et du noyau non récupérable, `pgscan` continue mais `pgsteal` stagne, `allocstall` explose et le reclaim direct devient visible dans la latence, puis l'OOM global ou de cgroup intervient. **Erreur fréquente** : conclure « il y a encore 1 Gio de cache, donc pas de problème » sans regarder si ce cache est propre, sale ou composé de shmem non swappable. **Lien avec le diagnostic réel** : sur une fenêtre, comparez les deltas de `pgscan`, `pgsteal` et `allocstall` ; un ratio `pgsteal/pgscan` qui s'effondre avec `allocstall` qui monte est le signe d'une mémoire de plus en plus difficile à récupérer, bien avant que l'OOM ne soit visible.

Les **watermarks** par zone sont calculés à partir de `vm.min_free_kbytes` : le seuil `min` est réparti entre les zones, `low` vaut environ 1,25 fois `min` et `high` 1,5 fois `min`. `kswapd` se réveille quand une zone passe sous `low` et s'endort au-dessus de `high` ; en dessous de `min`, le noyau réserve de la mémoire aux allocations atomiques (IRQ, réseau) et seul le reclaim direct peut satisfaire les allocations ordinaires. Sur une machine de 64 Gio avec `min_free_kbytes=67 584` (environ 66 Mio), les puits sont de l'ordre de 66/82/99 Mio par zone : le réglage par défaut est adapté à la plupart des serveurs. Le porter à plusieurs gibioctets « pour avoir de la marge » ne crée pas de mémoire : il réduit la mémoire que l'allocateur peut utiliser, déclenche du reclaim plus tôt et peut rendre les allocations sensibles plus difficiles. À l'inverse, un `min_free_kbytes` trop faible sur un nœud avec beaucoup de trafic réseau ou de disques peut exposer à des échecs d'allocation atomique et à des `allocstall` massifs.

**Refault et working set.** Depuis Linux 4.8, le noyau conserve des *shadow entries* dans l'index du page cache pour les pages évincées. Lorsqu'une page est rechargée, il peut savoir qu'elle avait été récupérée récemment et calculer une distance de refault : `workingset_refault_file`/`workingset_refault_anon` augmentent. Un refault élevé signifie que le reclaim a évincé des pages qui étaient encore nécessaires : le working set réel est plus grand que la mémoire disponible, ou la protection `memory.low`/`min` est insuffisante. C'est un indicateur plus fin que `pgmajfault` seul, car il distingue un froid légitime d'un cycle récupération/rechargement coûteux.

## 5.2 Limites de cgroup : sémantique exacte

- **`memory.max`** : limite dure. Quand `memory.current` atteint `max`, le noyau tente du reclaim dans le cgroup (y compris le page cache du cgroup) ; si cela ne suffit pas, il déclenche l'**OOM du cgroup** (tue un processus, ou tout le cgroup si `memory.oom.group=1`). Les événements sont comptés dans `memory.events` (`max`, `oom`, `oom_kill`, `oom_group_kill`). `max` ne garantit pas une allocation immédiate : elle peut ralentir avant l'OOM.
- **`memory.high`** : seuil de throttling. Au-dessus, les allocations du cgroup sont ralenties et le reclaim devient plus agressif ; le cgroup est pénalisé par rapport à ses voisins. Pas d'OOM direct, mais une dégradation de performance (latence) et, si la pression persiste, un risque d'OOM par dépassement de `max` ou par un autre mécanisme. Les événements `high` comptent les épisodes. C'est un outil de lissage et de protection des voisins, à utiliser avec des marges.
- **`memory.low`** : protection « best-effort ». Le reclaim des parents évite de récupérer les pages de ce cgroup tant que la pression reste dans une plage ; au-delà, la protection peut céder. Ne protège pas contre `memory.max` du cgroup.
- **`memory.min`** : protection dure. Le noyau ne récupère pas la mémoire du cgroup en dessous de `min`, même sous pression ; si la pression globale est telle que `min` ne peut être respecté partout, le noyau peut tuer des processus pour tenir les `min` (selon configuration et disponibilité). À réserver aux charges critiques et à dimensionner avec la mémoire réellement garantie.
- **`memory.swap.max`** : plafonne le swap par cgroup. `0` empêche le swap du cgroup ; combiné à `memory.max`, l'espace mémoire effectif est `max + swap.max` (au moins pour l'anonyme/shmmem swappable). Attention à `memory.swap.high` (throttling swap) selon version.
- **`memory.max` dans les parents** : les limites s'appliquent à chaque niveau. Un parent avec une limite basse peut provoquer l'OOM d'un enfant même si `l'enfant` a de la marge ; `memory.events` du parent compte les OOM de ses descendants, `memory.events.local` seulement les siens. En Kubernetes, cela se traduit par les limites de pod et de nœud.

**Interaction avec le reclaim parent** : le noyau récupère dans la hiérarchie en tenant compte de `low/min` et de l'usage relatif ; un groupe sans protection peut être récupéré au profit d'un groupe protégé. C'est la base de l'isolation multi-tenant : `min/low` pour les charges garanties, `high/max` pour borner les autres.

**Ce que fait réellement `memory.high`.** Quand une allocation fait dépasser `high` à un cgroup, le noyau ne tue pas : il appelle le reclaim ciblé sur le cgroup, puis, si l'usage reste au-dessus du seuil, endort la tâche qui charge (`mem_cgroup_handle_over_high()`) jusqu'à ce que la pression retombe ou qu'elle soit réveillée. C'est un **frein**, pas une limite dure : un processus très rapide verra ses `malloc`/premiers touchers ralentis, son débit baisser, et le cache être évincé en continu. Les tâches peuvent rester bloquées dans le reclaim ou l'attente de seuil, ce qui se voit dans `memory.pressure` et dans la latence applicative, mais aucune victime n'est choisie tant que `memory.max` n'est pas atteint. Un `memory.high` mal réglé (par exemple à 50 % du working set normal) met le service en throttling permanent sans jamais déclencher d'OOM : les dashboards CPU/mémoire semblent calmes, la latence s'effondre. À l'inverse, un `high` trop proche de `max` n'a presque aucun effet de lissage.

**Tableau de synthèse des réglages et de leur effet.** Pour choisir un réglage, il faut savoir ce qu'il change et ce qu'il ne change pas :

| Réglage | Ce qu'il fait | Observable principal | Erreur fréquente | Bon usage |
|---|---|---|---|---|
| `memory.max` | Limite dure : reclaim puis OOM de cgroup si insuffisant | `memory.current` plafonne, `memory.events` `max`/`oom`/`oom_kill` | Le fixer au niveau du régime sans marge de pic | Pic soutenu + marge, testé sous charge |
| `memory.high` | Frein : reclaim agressif et endormissement des allocations au-dessus du seuil | `memory.events high`, `memory.pressure` (`some`/`full`) montent, latence | Le fixer sous le working set normal (throttling permanent) | Lisser un service sans le tuer, avec marge sous `max` |
| `memory.low` | Protection best-effort des pages du cgroup face au reclaim des frères | Reclaim épargne le groupe tant que la pression reste modérée | Croire que c'est une garantie absolue | Charges importantes non contractuelles |
| `memory.min` | Protection dure : le reclaim ne descend pas sous `min` | Pages protégées même sous pression | Additionner des `min` > RAM réelle | Charges critiques, somme des `min` ≤ mémoire garantie |
| `memory.swap.max` | Plafonne le swap du cgroup (`0` = pas de swap) | `memory.swap.current`/`memory.swap.events` | Croire que `0` évite l'OOM (il le rapproche) | Dimensionner le swap quand la latence le permet |
| `memory.oom.group` | Tue tout le cgroup au lieu d'un processus | `memory.events oom_group_kill` | Laisser survivre un sidecar après la mort du principal | Conteneurs/pods à cycle de vie unique |
| `memory.reclaim` | Demande un reclaim proactif d'un volume | `memory.current` et `memory.stat` après écriture | Boucler dessus sur le hot path | Rendre du cache après un batch ou tester |

**Dimensionner `high` et `max` pas à pas.** (1) Mesurez le **working set** réel (anon + shmem + noyau attribué + cache actif) et non le seul `Rss` sur plusieurs minutes de charge normale. (2) Relevez le **pic soutenu** sur au moins un cycle complet (journée, batch, déploiement). (3) Fixez `memory.max` au-dessus du pic soutenu avec une marge explicite ; par exemple pour un service décrit dans le TP, 120 Mio de working set anon en régime, pic à 180 Mio et 200 Mio de cache utile : le pic total peut atteindre 180 + 200 + noyau, mais le cache propre est récupérable ; dimensionnez surtout l'anonyme non swappable (180 Mio + marge) et vérifiez le comportement avec `swap.max=0`. (4) Placez `memory.high` entre le régime soutenu et `max`, par exemple 160-180 Mio si l'anonyme de régime est 120 Mio et le pic 180, pour lisser avant la limite dure sans throttler en permanence. (5) Testez avec un générateur de charge et lisez `memory.events`, `memory.pressure` et la latence : si `high` s'incrémente en permanence au repos, il est trop bas ; si `oom` apparaît avant tout `high`, il n'y a pas de marge ou `high` est trop proche de `max`. **Erreur fréquente** : fixer `max` au pic observé pendant un incident, sans marge, ce qui rend le service fragile au prochain pic ; ou fixer `max` à la somme des limites des conteneurs sans vérifier la capacité du parent et du nœud.

**Ce que fait réellement `memory.max`.** Le contrôleur mémoire facture chaque page au cgroup (`try_charge()`). Si l'usage dépasse `max`, la charge tente d'abord un reclaim dans le cgroup : éviction du page cache propre, écriture/swap de l'anonyme si autorisé, puis, si cela ne suffit toujours pas, `memory.events` incrémente `max` et le noyau entre dans l'OOM de cgroup. Il ne tue pas immédiatement à la première page : les événements `max` peuvent s'incrémenter plusieurs fois pendant la lutte de reclaim avant `oom`. Un détail important : le compteur inclut la page que la tâche tente d'allouer ; si `memory.current` affiche exactement `memory.max`, c'est généralement que la limite a été atteinte et que la page candidate a déclenché le reclaim. Les pages sales (`file_dirty`, `file_writeback`) ne peuvent pas être évincées tant qu'elles ne sont pas écrites : un cgroup peut donc être bloqué sous `max` alors qu'il reste « du cache », simplement parce que ce cache est sale et que le stockage est saturé.

**Protection `low`/`min` et arbitrage entre frères.** `memory.min` est une garantie dure : tant que le parent a assez de mémoire pour honorer tous les `min` de ses enfants, le reclaim ne descend pas sous ce seuil. `memory.low` est une garantie *best-effort* : le noyau protège le cgroup tant qu'il reste de la mémoire non protégée chez ses frères ; si la pression augmente ou si plusieurs cgroup protégés dépassent le budget, la protection peut être réduite proportionnellement. L'implémentation (`mem_cgroup_protected()`) calcule pour chaque frère une protection effective à partir de son usage et de ses seuils, puis répartit l'effort de scan ; un cgroup dont l'usage est en dessous de `low` est épargné au profit des autres. En pratique, mettez `min` à un niveau que vous pouvez réellement garantir sur le nœud (pas la somme des pics), et utilisez `low` pour les charges importantes sans garantie contractuelle. Ni `min` ni `low` ne protègent contre votre propre `memory.max` ni contre un OOM du nœud si la somme des protections dépasse la RAM réelle.

**`memory.reclaim`** (noyau 6.1+) : écrire par exemple `100M` dans `memory.reclaim` demande au noyau de récupérer environ 100 Mo dans le cgroup (best-effort), de manière proactive. Utile pour un service qui veut rendre du cache après un gros traitement ou pour tester le reclaim sans attendre la pression. Coûteux (scan, I/O éventuelle) ; ne l'utilisez pas en boucle sur le hot path. Vérifiez le support : si le fichier n'existe pas, le noyau est plus ancien. La demande porte sur les pages récupérables du cgroup (page cache propre, anonyme si swap autorisé, slab récupérable attribué) ; si la quantité demandée excède ce qui est récupérable, le noyau fait au mieux, peut ne pas atteindre la cible et, selon la version, faire échouer l'écriture. Mesurez `memory.current` et `memory.stat` avant et après plutôt que de vous fier au code retour seul.

**`memory.peak`** : pic depuis la création, utile pour dimensionner et détecter les dérives. Remise à zéro par écriture (si supportée) après un redémarrage ou un cycle. En Kubernetes, les métriques de working set et de RSS complètent.

## 5.3 Pression : PSI et indicateurs

`memory.pressure` (par cgroup) et `/proc/pressure/memory` (global) exposent :

- `some avg10/avg60/avg300 = X` : pourcentage de temps où au moins une tâche a été retardée par un manque de mémoire (reclaim, attente) ; un `some` élevé indique que la pression affecte le service.
- `full` : pourcentage de temps où **toutes** les tâches non inactives ont été retardées ; plus grave, spécifique à la mémoire (pas de `full` pour CPU). Un `full` non nul est un signal d'alerte fort (l'application ne peut pas progresser à cause de la mémoire).

PSI est plus fiable que le simple taux d'occupation : un cache de 90 % avec `full=0` peut être sain ; 70 % avec `full` élevé indique un vrai problème (reclaim, fragmentation, swap). Utilisez PSI pour les alertes et pour corréler avec la latence applicative : `some`/`full` augmentent souvent **avant** l'OOM.

**`allocstall` et `pgscan/pgsteal`** : `/proc/vmstat` et `memory.stat` montrent l'activité de reclaim. Beaucoup de `pgscan`/`pgsteal` avec peu de progrès ou un `allocstall` élevé signalent un manque de pages récupérables ou une pression directe. `pgmajfault` élevé = I/O de pages (swap ou fichier), `workingset_refault` élevé = pages récupérées puis rechargées, ce qui indique un working set plus grand que la mémoire disponible ou une mauvaise protection.

**Un scénario chiffré pour lire ces compteurs.** Imaginons un cgroup avec `memory.max=512M`, `memory.swap.max=0`, qui exécute un service ayant 300 Mio d'anonyme vivant et lit un fichier de 1 Gio en boucle. `memory.current` se stabilise autour de 512 Mio : 300 Mio d'anon non récupérables et environ 212 Mio de page cache. À chaque nouveau bloc lu, le noyau facture une page de fichier, dépasse `max`, déclenche un reclaim qui évince les pages de fichier les plus anciennes (`pgscan`/`pgsteal` augmentent, `pgsteal` porte sur `file`), et la lecture continue : pas d'OOM, mais des `pgscan` élevés en continu et un `workingset_refault_file` non nul si le fichier est relu avant d'avoir été entièrement parcouru. Le service survit, mais son débit est plafonné par le scan du reclaim.

Même cgroup, mais le service a maintenant 500 Mio d'anonyme et ne lit plus qu'un fichier de 10 Mio : `memory.current` monte à 512 Mio avec 500 Mio d'anon et 12 Mio de fichier. Le reclaim ne trouve plus que quelques pages de fichier propres à évincer ; une fois épuisées, `memory.events` incrémente `max`, le reclaim échoue, puis `oom`/`oom_kill` apparaissent et un processus meurt. Dans le premier cas, `pgsteal` progresse et `memory.events oom` reste à 0 ; dans le second, `pgscan` explose sans que `pgsteal` suive, puis l'OOM tranche. Un tableau de diagnostic utile consiste à comparer, sur une fenêtre, les deltas de `pgscan` et `pgsteal`, la part `file` vs `anon` de `memory.stat`, et `workingset_refault_*` : si `pgsteal` est majoritairement du fichier et que le working set anon tient sous la limite, il s'agit de pression de cache normale ; si le ratio `pgsteal/pgscan` s'effondre et que l'anon approche `max`, l'OOM est proche.

**Lire `memory.pressure` et `memory.events` ensemble, pas à pas.** (1) Relevez `memory.pressure` et `memory.events` à `T0`, puis à `T1` après un intervalle connu (par exemple 60 s). (2) Calculez les deltas des compteurs d'événements : `Δhigh = high(T1) - high(T0)`, etc. Un compteur qui ne bouge pas ne témoigne d'aucun nouvel épisode, même si sa valeur absolue est élevée (c'est un cumul depuis la création du cgroup). (3) Pour le PSI, calculez la fraction de temps d'attente sur la fenêtre : `Δtotal / Δt` (avec `total` en microsecondes et `Δt` en microsecondes donne un ratio ; multipliez par 100 pour un pourcentage). `avg10` donne la tendance des 10 dernières secondes, `avg60` celle de la dernière minute ; un `avg10` bien supérieur à `avg300` signale un épisode récent. (4) Interprétez la combinaison : `high` seul qui augmente = le frein fonctionne, le service ralentit mais survit ; `max` qui augmente = la limite dure a été atteinte et le reclaim a été déclenché ; `oom`/`oom_kill` qui augmentent = une victime a été choisie ; `some` qui monte sans `full` = certaines tâches attendent ; `full` non nul = toutes les tâches non inactives sont bloquées. (5) Corrélez avec `memory.stat` (`anon`, `file`, `file_dirty`, `inactive_file`) et `vmstat` (`allocstall`, `pgscan`, `pgsteal`) pour savoir **ce qui** a causé l'attente. (6) Agissez selon la cause : cache propre → rien à faire si la latence reste bonne ; cache sale → améliorer le stockage ou lisser les écritures ; anonyme sans swap → réduire le working set ou augmenter `max`/autoriser le swap ; `high` trop bas → le remonter. **Erreur fréquente** : alerter sur la valeur absolue de `memory.events` sans delta, ou regarder `memory.current` seul et manquer un `full` élevé qui explique la latence. **Lien avec le diagnostic réel** : un service qui devient lent avec `memory.current` stable et `memory.events high` qui grimpe est freiné par `high`, pas en fuite ; un service qui meurt avec `memory.current` collé à `max` et `anon` ≈ `max` a un working set incompatible avec la limite.

**Attention aux métriques cumulatives.** `memory.events` et `memory.stat` sont cumulatifs depuis la création du cgroup : un `oom_kill` à 3 peut dater de trois redémarrages. En Prometheus/cAdvisor, utilisez des fonctions de dérivée et des fenêtres adaptées ; sur un cgroup recréé à chaque redémarrage de conteneur, les compteurs repartent à zéro, ce qui peut masquer un incident récurrent. Corrélez toujours avec les événements Kubernetes, `dmesg` et les redémarrages du pod pour distinguer un problème persistant d'un événement ancien.

**Pourquoi le reclaim peut créer des pics** : le reclaim direct s'exécute dans le processus qui alloue ; il scanne, attend des I/O de swap/writeback, etc. Une allocation dans un service peut donc prendre des millisecondes. En conteneur, la limite `memory.max` et les dirty pages aggravent. Pour limiter : dimensionner, réduire le working set, séparer page cache et anonyme, contrôler le writeback, utiliser `memory.high` avec marge, éviter le swap non maîtrisé, et surveiller PSI.

## 5.4 OOM : qui est tué, et pourquoi

**OOM global** : le noyau ne peut pas récupérer assez de mémoire sur un nœud. Il choisit un processus (ou un cgroup) à tuer selon le score OOM (mémoire utilisée, `oom_score_adj`, âge, privilèges, etc.). Les logs `dmesg`/`journalctl -k` montrent l'événement, les processus candidats et la victime (`Killed process ... (oom_score_adj=...)`).

**OOM de cgroup** : quand un cgroup atteint `memory.max` sans pouvoir récupérer assez, le noyau tue un processus **dans ce cgroup** (ou tout le cgroup si `memory.oom.group=1`, ce qui est le comportement recommandé pour les pods/conteneurs : on ne veut pas qu'un processus du pod survive à la mort d'un autre). `memory.events` : `oom`, `oom_kill`, `oom_group_kill`.

**Chronologie typique** :

1. `memory.current` monte vers `memory.max`, `memory.stat` montre la composition (`anon`, `file`, `shmem`, `slab`, etc.).
2. Reclaim : `pgscan`, `pgsteal`, `workingset_refault`, `allocstall` ; `memory.events` `max` augmente.
3. Si la récupération échoue ou si les pages ne sont pas récupérables (anon sans swap, `mlock`, `unevictable`, slab non récupérable), le noyau tue un processus.
4. `memory.events` `oom`/`oom_kill` ; `dmesg`/journal du runtime ; le processus disparaît (code 137 dans Docker/Kubernetes).

**Facteurs qui rendent l'OOM surprenant** :

- **Page cache** : un fichier lu par le conteneur peut être compté dans son cgroup ; `memory.current` monte alors que le processus n'a pas alloué d'anonyme, et le reclaim peut le récupérer (ou bloquer sur des pages sales).
- **Shmem/tmpfs** : `/dev/shm` ou volumes `emptyDir` en mémoire ; les pages shmem sont comptées dans le cgroup créateur et peuvent être swappées si `swap.max` le permet. Un `df` sur `/dev/shm` ne montre pas la limite cgroup réelle.
- **Slab et sockets** : des connexions/sockets ou des structures noyau peuvent consommer beaucoup ; `memory.stat` (`sock`, `slab`, `kernel_stack`) aide.
- **Mémoire non récupérable** : `mlock`, hugetlb, `unevictable`, pages sales en écriture, allocations noyau.
- **Hiérarchie** : un parent plus restrictif que l'enfant ; `memory.max` du pod vs des conteneurs ; limites du nœud.
- **THP/compaction** : les huge pages consomment par blocs de 2 Mo et peuvent être scindées ; la compaction échoue sous pression. En Kubernetes, la mémoire de working set et les limites d'éviction sont liées.
- **`oom_score_adj` mal placé** : un processus important avec un score élevé, ou un processus secondaire protégé qui fait tuer le principal.

**Comment le noyau choisit la victime, pas à pas.** (1) Le déclencheur est identifié : `CONSTRAINT_MEMCG` pour un cgroup, `CONSTRAINT_NODE` pour un nœud, éventuellement `CONSTRAINT_CPUSET`. Le domaine de sélection est le cgroup fautif (et ses descendants) ou le nœud. (2) Pour chaque tâche éligible du domaine, `oom_badness()` calcule un score à partir des pages résidentes (anon, fichier, shmem), du swap utilisé et des tables de pages, normalisé par la taille du domaine, puis ajoute `oom_score_adj`. Une tâche avec `oom_score_adj=-1000` a un score nul et n'est pas retenue pour l'OOM global ; elle reste exposée à un OOM de cgroup, à `oom.group` ou à un `SIGKILL`. (3) La tâche au score le plus élevé est choisie, avec un facteur d'âge/priorité historique qui favorise les gros consommateurs. (4) Si `memory.oom.group=1`, le noyau ne s'arrête pas à une tâche : il tue toutes les tâches du cgroup et incrémente `oom_group_kill` ; sinon il tue une seule tâche et incrémente `oom_kill`. (5) `oom_reaper` libère le `mm` de la victime sans attendre la fin complète de sa mort, ce qui explique qu'un OOM puisse être suivi d'un second OOM si une autre tâche consomme encore trop pendant la libération. (6) Le processus meurt avec `SIGKILL` (code 137) ; le runtime/redémarre selon sa politique.

**Exemple chiffré : trois processus dans un cgroup de 300 Mio.** Un pod contient un processus principal (200 Mio d'anonyme), un sidecar (60 Mio) et un petit helper (10 Mio), soit 270 Mio ; le pic suivant pousse le cgroup à 300 Mio sans swap et sans cache récupérable. Le reclaim ne peut rien libérer : l'OOM de cgroup choisit d'abord le processus principal (score le plus élevé, 200 Mio). Sans `oom.group`, le sidecar et le helper survivent, le pod reste dans un état incohérent jusqu'au redémarrage ou au prochain OOM. Avec `oom.group=1`, les trois processus sont tués ensemble : le conteneur redémarre proprement, mais le sidecar est aussi tué. Si ce sidecar était critique et devait survivre, il ne fallait pas le mettre dans le même cgroup de cycle de vie (ou il faut accepter que le pod soit l'unité de vie). **Erreur fréquente** : protéger le processus principal avec `oom_score_adj=-1000` en croyant qu'il survivra à un OOM de cgroup ; cela ne le protège que de l'OOM global. La bonne réponse est de dimensionner `max` au-dessus du pic, de réduire le working set, ou de sortir le processus du cgroup concerné.

**Lire un rapport OOM du noyau.** `dmesg -T` ou `journalctl -k` contient un bloc du type suivant :

```text
oom-kill:constraint=CONSTRAINT_MEMCG,nodemask=(null),cpuset=cri-containerd-abc.scope,
mems_allowed=0,oom_memcg=/kubepods.slice/kubepods-burstable.slice/pod123,
task_memcg=/kubepods.slice/kubepods-burstable.slice/pod123/cri-containerd-abc.scope,
task=java,pid=4242,uid=1000
Memory cgroup out of memory: Killed process 4242 (java) total-vm:8320000kB,
anon-rss:524000kB, file-rss:12288kB, shmem-rss:4096kB, UID:1000 pgtables:1024kB
oom_score_adj:0
```

La ligne `oom-kill` est la plus informative. `constraint=CONSTRAINT_MEMCG` indique un OOM de cgroup (par opposition à `CONSTRAINT_NODE` ou `CONSTRAINT_CPUSET`) ; `oom_memcg` désigne le cgroup dont la limite a été franchie, tandis que `task_memcg` est le cgroup où réside la victime. Les deux peuvent différer : un processus d'un sous-cgroup enfant peut être tué parce que le cgroup parent a atteint sa limite, ce qui explique qu'un conteneur semble « sous sa limite » alors que le pod ou la racine a déclenché l'OOM. `task=java,pid=4242,uid=1000` identifie la victime. Sur la seconde ligne, `anon-rss` est le poste qui ne peut pas être récupéré sans swap ; `file-rss` est du page cache mappé, récupérable en théorie ; `shmem-rss` est du tmpfs/shmem, swappable seulement si le swap l'autorise ; `total-vm` peut être énorme sans lien avec la consommation réelle. `pgtables` rappelle le coût des tables de pages. `oom_score_adj` montre la politique appliquée à la victime.

Le **choix de la victime** est fait par `oom_badness()` : le noyau somme les pages résidentes (anon, fichier, shmem), le swap et les tables de pages, normalise par la taille du domaine (nœud ou cgroup), puis applique `oom_score_adj`. Un processus qui a `oom_score_adj=-1000` obtient un score nul dans ce domaine et n'est pas choisi en priorité ; un processus à +1000 est choisi presque toujours. En OOM de cgroup, la sélection se limite aux tâches du cgroup et de ses descendants ; en OOM global, elle porte sur toutes les tâches éligibles du nœud, avec une préférence pour les processus qui ont consommé le plus et, historiquement, une petite immunité pour les tâches privilégiées. `memory.oom.group=1` change la logique : au lieu de sélectionner une victime unique, le noyau tue **toutes les tâches du cgroup** et incrémente `oom_group_kill` ; c'est le comportement attendu pour un conteneur ou un pod dont tous les processus partagent le même cycle de vie. Sans `oom.group`, un processus auxiliaire peut survivre à la mort du processus principal, laissant un conteneur « zombie » incohérent jusqu'au redémarrage.

Enfin, le noyau possède un **`oom_reaper`** : après avoir envoyé `SIGKILL`, un thread noyau tente de libérer la mémoire de la victime (unmap de `mm`) sans attendre qu'elle ait fini de mourir, car un processus bloqué en I/O ou en état `D` peut tarder à disparaître. Le message « Killed process » est donc émis avant que la mémoire soit réellement libérée ; dans les instants qui suivent, des allocations peuvent encore échouer et un second OOM peut être déclenché contre une autre tâche, d'où les doubles `oom_kill` observés dans les incidents. Un processus bloqué en `D` peut produire une série d'`oom`/`oom_kill` pour la même cause. Lire `memory.events` (`oom`, `oom_kill`, `oom_group_kill`) et les lignes `dmesg` dans l'ordre chronologique permet de reconstituer cette séquence, en se rappelant que chaque redémarrage de conteneur recrée un cgroup et remet ses compteurs à zéro.

**Prévention** : dimensionner avec des profils de charge, `memory.high` avec marge, `memory.max` au-dessus du pic réel + marge, `memory.oom.group=1` pour les pods, `memory.min/low` pour les charges garanties, surveiller PSI et `memory.events`, limiter le page cache sale et les shmem, préférer un stockage non mémoire pour les gros fichiers, tester les scénarios de saturation, et prévoir un redémarrage/éviction contrôlés plutôt qu'un OOM au hasard.

## 5.5 TP 5 : Pression et OOM dans un cgroup

**Objectif** : provoquer une pression contrôlée et un OOM dans un cgroup de test, lire les compteurs et expliquer la chronologie.

**Préparation** : machine de test ou VM ; ne le faites pas sur un système de production. Utilisez `systemd-run --scope` ou un cgroup dédié avec le contrôleur `memory`.

**But de chaque étape :**

- **Étape 1** : provoquer un OOM de cgroup contrôlé et identifier la différence entre `high`, `max`, `oom` et `oom_kill` dans `memory.events`, ainsi que le pic (`memory.peak`) et la victime. C'est le scénario de référence.
- **Étape 2** : isoler l'effet de `memory.high` sans `max` (ou avec `max` plus haut), pour comprendre le **throttling** et la latence avant toute mise à mort. Vous devez voir `events high` augmenter avant tout OOM.
- **Étape 3** : ajouter du **page cache** et comparer `anon`/`file` ; montrer que le cache propre est récupérable sans tuer, puis tester `min`/`low` avec deux cgroups concurrents pour observer la protection hiérarchique.
- **Étape 4** : tester `memory.reclaim` sur du cache propre et sur une demande supérieure au récupérable, pour distinguer « reclaim partiel best-effort » et « échec/demande ignorée ».
- **Étape 5** : transformer les observations en **chronologie** et en **dimensionnement** justifié (working set anon 120 Mio, pic 180 Mio, 200 Mio de fichiers lus) ; c'est l'objectif pédagogique final : décider d'un `high`, d'un `max`, d'un `swap.max` et d'un `oom.group` avec des marges.

**Étape 1**. Créez un cgroup/scope avec `memory.max=200M`, `memory.swap.max=0`, `memory.oom.group=1`. Lancez un programme qui alloue des pages anonymes par blocs de 1 Mo toutes les 100 ms et les touche, jusqu'à atteindre 300 Mo, en affichant l'usage toutes les secondes (ou lisez `memory.current` en parallèle). Observez `memory.current`, `memory.events`, `memory.pressure`, `memory.stat`, `memory.peak` pendant l'expérience. Notez le moment où l'OOM survient et le processus tué.

**Étape 2**. Refaites avec `memory.high=150M` et sans `memory.max` (ou avec un `max` nettement plus haut, par exemple `1G`) : observez le throttling, `memory.events high`, la latence des allocations (mesurez le temps par pas de 1 Mo). Combien de temps le programme met-il à dépasser 150 Mo ? Que se passe-t-il sans `max` ?

**Étape 3**. Ajoutez du page cache : lisez un fichier de 300 Mo dans le même cgroup (ou mappez-le) en même temps que l'allocation anonyme. Observez la composition `anon`/`file` et le reclaim. Puis testez avec `memory.min`/`low` sur un cgroup protégé et un cgroup « agresseur » sous pression : lequel est récupéré ?

**Étape 4**. Testez `memory.reclaim` : écrivez par exemple `50M` dans `memory.reclaim` après avoir rempli du page cache ; observez `file` diminuer et `memory.events`/`memory.pressure`. Que se passe-t-il si vous demandez plus que la mémoire récupérable ?

**Étape 5**. Rédigez une chronologie : événements, compteurs, processus tués, latence observée. Proposez un dimensionnement (`high`, `max`, `swap.max`, `oom.group`) pour un service dont le working set anon est de 120 Mo, le pic à 180 Mo, et qui lit 200 Mo de fichiers.

**Grille de résultats à consigner.** Remplissez ce tableau pendant les étapes, puis écrivez une phrase de diagnostic par ligne :

| Mesure | Étape 1 (`max=200M`, sans `high`) | Étape 2 (`high=150M`, `max` retiré ou plus haut) | Étape 3 (avec cache) | Ce qu'il faut savoir expliquer |
|---|---|---|---|---|
| `memory.current` max observé | ≈ 200 Mio au plus haut | reste sous la nouvelle limite, oscille autour de `high` | ≈ `max` avec cache, `anon` stable | Le cache comble la limite sans être de la mémoire vivante |
| `memory.peak` | ≈ limite (200 Mio) | dépend de la nouvelle limite | ≈ limite | Le pic est un maxima jamais décroissant depuis la création |
| `memory.events` `high` | 0 (pas de `high` configuré) | augmente fortement, sans `oom` | peut rester bas si `max` seul | `high` = throttling, pas de mort |
| `memory.events` `max` | augmente avant l'OOM | 0 ou faible selon limite | augmente quand le cache pousse à la limite | `max` = limite atteinte et reclaim tenté |
| `memory.events` `oom` / `oom_kill` | > 0 à la fin | 0 | 0 si cache récupérable, > 0 sinon | L'OOM survient quand l'anonyme non swappable sature |
| `memory.pressure` (`some`/`full`) | `some` monte, `full` possible avant l'OOM | `some` élevé, `full` faible ou nul | `some` modéré pendant le scan de cache | Le PSI mesure l'attente, pas seulement l'occupation |
| Latence par pas de 1 Mio | augmente nettement près de `max` | augmente dès `high` | stable tant que le cache est évincé | Le reclaim direct et le throttling coûtent du temps |
| Composition (`anon`/`file`/`shmem`) | `anon` domine près de `max` | `anon` ≈ `high`/limite | `file` important et récupérable | C'est la composition qui explique l'issue, pas le total seul |

**Critères de réussite** : vous savez distinguer `high` et `max`, expliquer l'OOM, lire les événements et justifier des limites avec une marge.

### Programme et commandes prêts à copier

Ce programme alloue 1 MiB toutes les 100 ms et le touche. Lancez-le dans un cgroup limité à 200 MiB avec une demande de 300 MiB pour provoquer un OOM contrôlé.

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>

static void attendre_ms(long ms) {
    struct timespec ts = { .tv_sec = ms / 1000, .tv_nsec = (ms % 1000) * 1000000L };
    nanosleep(&ts, NULL);
}

int main(int argc, char **argv) {
    size_t mb = argc > 1 ? strtoul(argv[1], NULL, 10) : 300;
    char **chunks = calloc(mb, sizeof(*chunks));
    if (!chunks) { perror("calloc"); return 1; }
    for (size_t i = 0; i < mb; i++) {
        chunks[i] = malloc(1UL << 20);
        if (!chunks[i]) { perror("malloc"); return 1; }
        memset(chunks[i], 1, 1UL << 20);
        printf("alloué %zu MiB\n", i + 1);
        fflush(stdout);
        attendre_ms(100);
    }
    return 0;
}
```

Compilez puis lancez le service transient (machine de test uniquement) :

```bash
gcc -O2 -Wall -Wextra -o /tmp/oom_alloc /tmp/oom_alloc.c
sudo systemd-run --unit=oomdemo \
  -p MemoryHigh=150M -p MemoryMax=200M -p MemorySwapMax=0 -p MemoryOOMGroup=yes \
  /tmp/oom_alloc 300
sleep 4
CG=$(systemctl show -p ControlGroup --value oomdemo.service | sed 's#^/##')
echo "/sys/fs/cgroup/$CG"
watch -n 0.5 "cat /sys/fs/cgroup/$CG/memory.current; cat /sys/fs/cgroup/$CG/memory.events; cat /sys/fs/cgroup/$CG/memory.pressure"
```

Dans un autre terminal, relevez le pic et l'événement OOM :

```bash
CG=$(systemctl show -p ControlGroup --value oomdemo.service | sed 's#^/##')
cat "/sys/fs/cgroup/$CG/memory.peak"
cat "/sys/fs/cgroup/$CG/memory.events"
grep -E 'anon |file |shmem |slab ' "/sys/fs/cgroup/$CG/memory.stat"
journalctl -u oomdemo --no-pager | tail -30
systemctl status oomdemo --no-pager
```

Le compteur `oom_kill` de `memory.events` augmente et le service finit en échec (`status=137/KILL`, `oom-kill`). Si aucune pression n'apparaît avant 300 MiB, vérifiez que vous êtes bien dans le cgroup (`memory.max` dans le `cat`), que le service n'a pas été lancé hors scope et que `memory.swap.max=0`. Pour tester `memory.high` seul, retirez `MemoryMax` et relancez : les allocations ralentissent mais ne sont pas tuées, et `memory.events` montre `high` qui augmente. Nettoyez avec `sudo systemctl reset-failed oomdemo.service` ou `sudo systemctl stop oomdemo.service` si besoin.

**Lecture pas à pas du programme et des commandes.** Voici ce que fait chaque élément et ce que vous devez en observer :

1. `char **chunks = calloc(mb, sizeof(*chunks));` réserve le tableau de pointeurs (300 × 8 octets) ; il ne consomme pas les 300 Mio. Le tableau sert seulement à garder les adresses allouées pour empêcher le compilateur ou l'allocateur de les recycler.
2. À chaque itération, `malloc(1UL << 20)` demande 1 Mio. Comme 1 Mio dépasse généralement le seuil `MMAP_THRESHOLD` de glibc, chaque bloc est probablement un mapping `mmap` anonyme privé distinct ; le noyau réserve l'espace virtuel sans charger de page physique.
3. `memset(chunks[i], 1, 1UL << 20)` est l'étape qui **touche** les 1 024 pages de 4 Kio. C'est ce toucher qui crée les pages anonymes résidentes et les facture au cgroup : le défaut de page entre dans le reclaim du contrôleur mémoire. Sans le `memset`, le programme afficherait « alloué » sans jamais approcher la limite.
4. `printf` + `fflush(stdout)` + `attendre_ms(100)` ralentissent volontairement la croissance (environ 10 Mio/s) pour que vous puissiez observer les compteurs et voir la chronologie ; le `fflush` garantit que la progression apparaît dans `journalctl` même si la sortie est redirigée. `time.sleep` n'existe pas en C : c'est `nanosleep` qui attend.
5. `systemd-run --unit=oomdemo -p MemoryHigh=150M -p MemoryMax=200M -p MemorySwapMax=0 -p MemoryOOMGroup=yes /tmp/oom_alloc 300` crée un service transitoire dont le cgroup reçoit ces quatre réglages (les noms systemd `MemoryHigh`/`MemoryMax`/`MemorySwapMax`/`MemoryOOMGroup` correspondent respectivement à `memory.high`, `memory.max`, `memory.swap.max` et `memory.oom.group`). `MemorySwapMax=0` est essentiel pour que l'anonyme ne puisse pas partir en swap et que la limite soit réellement atteinte.
6. `CG=$(systemctl show -p ControlGroup --value oomdemo.service | sed 's#^/##')` récupère le chemin réel du cgroup ; le `sed` retire le `/` initial pour construire `/sys/fs/cgroup/$CG`. Si le service est déjà mort, `ControlGroup` peut être vide ou le chemin peut ne plus exister : relancez l'expérience ou lisez les compteurs avant la fin.
7. `watch -n 0.5 "cat ..."` rafraîchit toutes les 500 ms l'usage, les événements et le PSI. Lecture attendue : `memory.current` monte par paliers d'environ 1 Mio, `memory.events high` augmente dès 150 Mio (throttling), `memory.events max` augmente vers 200 Mio, puis `oom`/`oom_kill` apparaissent et le processus meurt. `memory.peak` reste à la valeur maximale atteinte (~200 Mio). Dans `memory.stat`, `anon` domine et `file` reste faible ; c'est la preuve que le manque est dans l'anonyme non swappable.
8. `journalctl -u oomdemo` montre la progression « alloué N MiB » jusqu'à l'arrêt et `systemctl status` affiche `status=137/KILL` (ou `oom-kill`). Le code 137 = 128 + 9 (SIGKILL) ; il ne prouve pas l'OOM à lui seul, mais avec `memory.events oom_kill > 0` et l'arrêt juste après le passage vers 200 Mio, la chaîne est complète. Si vous ne voyez pas `oom_kill`, vérifiez que le programme n'a pas échoué avant (par exemple `malloc` retournant `NULL` à cause d'une autre limite) et que vous lisez bien le cgroup du service.
9. Pour l'étape 2, retirez `-p MemoryMax=200M` (ou mettez `MemoryMax=1G`) : les allocations ralentissent au-dessus de `MemoryHigh=150M` mais ne meurent pas ; `memory.events high` augmente et la latence par palier s'allonge. C'est la différence entre **freiner** (`high`) et **tuer** (`max`).

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Aucun OOM malgré un dépassement apparent | Page cache récupéré, `max` pas atteint ou mal lu | Lire `memory.current` et `memory.stat`, vérifier le chemin cgroup réel |
| Le processus principal survit, l'auxiliaire meurt | OOM tue un seul processus sans `oom.group` | Mettre `memory.oom.group=1` pour le groupe applicatif |
| Service tué sans `memory.events oom` dans son cgroup | OOM du parent/nœud, éviction Kubernetes, `SIGKILL` externe | Lire les événements du parent et du nœud, `dmesg`, événements kubelet |
| `memory.high` sans effet mesurable | Allocation pas assez fréquente, pression insuffisante | Augmenter la charge, mesurer latence/allocs, vérifier `events high` |
| `memory.reclaim` échoue ou ignore la demande | Pas de mémoire récupérable, noyau ancien, valeur invalide | Vérifier `memory.stat`, la version du noyau, les droits |
| `rmdir` du cgroup échoue | Processus restants dans le sous-arbre | `cgroup.kill`/déplacer les processus, vérifier les enfants |

## 5.6 Vérifiez votre compréhension

1. Quelle est la différence de comportement entre `memory.high` et `memory.max` ?
2. Pourquoi `memory.current` peut-il augmenter alors que le processus n'alloue pas de mémoire anonyme ?
3. Pourquoi PSI est-il un meilleur signal d'alerte que le taux d'occupation mémoire ?
4. Pourquoi `memory.oom.group=1` est-il recommandé pour un pod ?
5. Pourquoi un processus peut-il être tué par un OOM alors que son propre cgroup a de la marge ?

**Éléments de réponse**

1. `high` déclenche du throttling et un reclaim plus agressif sans tuer directement :
    - `max` est une limite dure qui déclenche reclaim puis OOM du cgroup si la mémoire ne peut être récupérée.

2. Parce que `memory.current` inclut le page cache, shmem, slab, sockets, tables de pages et piles comptabilisés dans le cgroup :
    - Lire ou mapper un fichier augmente le cache compté dans le groupe.

3. Parce que PSI mesure le temps réel perdu à cause de la pression (reclaim, attentes), alors que le taux d'occupation ne dit pas si le système souffre : un cache élevé peut être sain, une pression élevée est un problème direct.

4. Parce qu'un pod est une unité de vie :
    - Laisser survivre un processus secondaire après la mort du processus principal crée un état incohérent.
    - Tuer tout le groupe simplifie le redémarrage et la cohérence.

5. Parce que les limites du parent ou du nœud peuvent être atteintes, ou un OOM global peut survenir :
    - Les pages comptées dans d'autres cgroups (shmem partagé) ou la contrainte de nœud peuvent aussi affecter le processus.


> **À retenir**
> - **`high` lisse et throttlé, `max` tue, `low/min` protègent, `swap.max` borne le swap, `oom.group` tue le groupe.**
> - **Le reclaim direct et le writeback créent des pics ; PSI (`some`/`full`) est le signal d'alerte.**
> - **L'OOM n'est pas seulement une question de RSS** : page cache, shmem, slab, hiérarchie et nœud comptent.
> - **Dimensionnez avec les pics, testez la saturation, surveillez les événements.**
<!-- DETAIL:FIN -->
