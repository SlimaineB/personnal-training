# À retenir — Mémoire Linux & cgroups

Cette fiche condense les notions à garder en tête avant un entretien ou un incident mémoire. Elle sert de carte de diagnostic rapide, pas de substitut aux TP : les commandes prennent sens après avoir observé les compteurs sur une machine de test.

## Les notions expliquées simplement

1. **Page mémoire et types de pages.** Le noyau découpe la mémoire en pages (4 Kio en général) rangées en quatre familles : anonymes (tas et pile d'un programme), fichiers (cache disque), partagées ou tmpfs (shmem) et noyau (slab). Chaque famille a sa propre façon d'être comptée et récupérée. Exemple : un serveur qui lit beaucoup de fichiers a des pages « fichier » inoffensives, alors qu'une fuite applicative gonfle l'anonyme. Pourquoi ça compte en production : sans savoir de quel type de page on parle, « la RAM est pleine » ne permet pas de décider s'il faut redémarrer, régler un cgroup ou corriger le code.

2. **RSS, PSS et USS.** RSS (Resident Set Size) compte toutes les pages résidentes d'un processus, y compris celles partagées ; PSS (Proportional Set Size) répartit les pages partagées entre leurs mappeurs ; USS (Unique Set Size) ne garde que le privé. Analogie : additionner les RSS revient à compter plusieurs fois la même page quand plusieurs processus utilisent la même bibliothèque. Pourquoi ça compte en production : la somme des PSS donne la vraie consommation d'un ensemble de services et évite de croire à une fuite ou de surdimensionner un pod.

3. **`free`, `MemFree` et `MemAvailable`.** `free` affiche peu de mémoire libre parce que le noyau garde en cache les fichiers lus, et `MemFree` ignore ce cache récupérable. `MemAvailable` estime ce qui reste réellement utilisable sans recourir au swap. Exemple : un serveur sain peut afficher 90 % de RAM occupée tout en ayant beaucoup de mémoire disponible. Pourquoi ça compte en production : alerter sur `MemFree` crée de fausses pages d'incident, alors que `MemAvailable` et la PSI déclenchent les bonnes interventions.

4. **Reclaim, page propre et page sale.** Le noyau ne libère pas la mémoire au hasard : il « récupère » (reclaim) d'abord les pages de fichier propres, presque gratuitement, via l'algorithme LRU (Least Recently Used, pages les moins récemment utilisées). Une page sale doit d'abord être écrite sur disque (writeback) avant de pouvoir partir, tandis que `mlock` et hugetlb épinglent définitivement certaines pages. Pourquoi ça compte en production : un cgroup proche de sa limite avec beaucoup de fichier propre n'est pas en danger, mais un writeback saturé peut faire exploser la latence.

5. **Les limites de cgroup v2 : `memory.max`, `high`, `low` et `min`.** Un cgroup est un groupe de processus dont le noyau encadre l'usage mémoire. `memory.max` est le plafond dur qui déclenche reclaim puis OOM (Out Of Memory, mémoire épuisée), `memory.high` ralentit sans tuer, et `low`/`min` protègent seulement du reclaim des ancêtres. Poser une limite n'est pas réserver de la mémoire. Pourquoi ça compte en production : confondre ces seuils mène soit à des OOM en rafale, soit à un throttling qui dégrade la latence des services.

6. **Hiérarchie cgroup et `memory.events`.** Les cgroups forment un arbre : un enfant peut être tué par un ancêtre saturé ou par la pression du nœud sans jamais atteindre sa propre limite. Les compteurs `memory.events` agrègent les descendants, et shmem/tmpfs est imputé au cgroup qui l'a créé. Exemple : un pod meurt alors que sa feuille est sous son plafond parce que le parent est plein. Pourquoi ça compte en production : chercher la cause uniquement dans le pod fait perdre du temps en incident, alors que la politique réelle se lit en remontant l'arbre.

7. **PSI (Pressure Stall Information).** La PSI mesure le temps où des tâches attendent la mémoire, pas le taux d'occupation : `some` signifie qu'au moins une tâche a été retardée, `full` que toutes les tâches non inactives ont été bloquées, avec des moyennes 10/60/300 s. Un système chargé à 90 % avec un `full` nul peut très bien fonctionner. Pourquoi ça compte en production : c'est le signal le plus proche de la latence réellement subie par les applications, contrairement à `memory.current` qui ne dit rien de la souffrance.

8. **Swap, zswap et zram.** Le swap déplace des pages anonymes vers le disque pour éviter l'OOM, au prix de défauts majeurs très lents ; zswap et zram les compressent en RAM en consommant du CPU. `vm.swappiness` pondère le choix entre anonyme et fichier sans interdire le swap, et `memory.swap.max=0` rapproche souvent l'OOM. Pourquoi ça compte en production : un swap mal dimensionné transforme un pic mémoire en latence non bornée, et dans un hedge fund un ordre retardé peut coûter plus cher que l'OOM lui-même.

9. **OOM killer, `OOMKilled` et éviction Kubernetes.** Quand le reclaim échoue, le noyau tue un processus : c'est l'OOM killer ; dans Kubernetes, un dépassement de limite donne le statut `OOMKilled` (code 137), et le kubelet peut aussi évincer un pod quand `memory.available` du nœud baisse. Les requests servent au placement et à la QoS (Quality of Service), les limits deviennent `memory.max`. Pourquoi ça compte en production : distinguer un OOM de cgroup d'une éviction de nœud, et lire le pic réel plutôt que `kubectl top`, évite d'augmenter une limite sans corriger la cause.

10. **Huge pages, THP et fragmentation.** Les pages de 4 Kio multiplient les entrées TLB (Translation Lookaside Buffer, cache des traductions d'adresses) ; les THP (Transparent Huge Pages) et la compaction réduisent ces défauts mais créent des pauses, tandis que hugetlbfs impose un pool réservé. `mlock` épingle des pages sans les protéger de l'OOM. Pourquoi ça compte en production : activer les grandes pages partout sans mesurer compaction et mémoire perdue peut dégrader le p99 d'un service sans régler son vrai goulot.

## L'essentiel en 10 idées

1. **Une page a un type, un propriétaire et une politique de reclaim.** Elle est anonyme privée, fichier, shmem ou noyau, et ces catégories ne se comptent ni ne se récupèrent pareil. Sans préciser ce type, « la RAM est pleine » ne dit rien. Le piège est de chercher une fuite dans un cgroup rempli de page cache propre.

2. **`free` et `MemFree` mentent par omission ; `MemAvailable` et la composition disent la vérité.** Le noyau garde les fichiers lus en cache, donc un serveur sain affiche peu de mémoire libre. Lisez `MemAvailable`, puis distinguez anonyme et fichier récupérable. Le piège est d'alerter sur `free` bas alors que le cache peut être évincé sans swapper.

3. **RSS n'est pas la consommation réelle, PSS et USS corrigent le partage.** RSS inclut les pages partagées, ce qui surestime la somme des processus ; PSS répartit ces pages entre mappeurs et USS ne garde que le privé. La somme des PSS approche la mémoire physique utilisée. Le piège est d'additionner des RSS ou de conclure à une fuite sur un chiffre de `pmap`.

4. **Le page cache est récupérable, sauf s'il est sale.** Une page de fichier propre s'évince presque gratuitement, mais une page sale attend le writeback, et `mlock`/hugetlb sont unevictables. Un cgroup proche de `memory.max` avec beaucoup de `file` propre n'est pas en danger immédiat. Le piège est de conclure à un OOM sur `memory.current` seul.

5. **`memory.max`, `high`, `low` et `min` n'ont pas le même rôle.** `max` est la limite dure qui déclenche reclaim puis OOM, `high` un seuil de throttling sans OOM direct, `low`/`min` protègent du reclaim des ancêtres sans protéger contre sa propre limite. Poser une limite n'est pas réserver de la mémoire. Le piège est de croire qu'un `max` élevé empêche un OOM dû au parent ou au nœud.

6. **La hiérarchie cgroup compte autant que la limite locale.** Un processus peut être tué par un ancêtre ou par la pression du nœud sans atteindre son plafond ; `memory.events` agrège les descendants, et shmem/tmpfs sont comptés dans le cgroup créateur. Lisez aussi `cgroup.controllers`, `subtree_control` et le parent. Le piège est de régler la feuille en ignorant que le parent est saturé ou que « no internal processes » s'applique.

7. **La PSI mesure la souffrance, pas l'occupation.** `/proc/pressure/memory` et `memory.pressure` donnent le temps où les tâches sont retardées (`some`) ou bloquées (`full`), en moyennes 10/60/300 s et en cumul. Un système chargé à 90 % sans `full` peut bien fonctionner. Le piège est de lire `total` comme un pourcentage instantané ou de confondre pression du cgroup et du nœud.

8. **Swap, zswap et zram changent la latence, pas la quantité de travail.** Le swap évite l'OOM au prix de défauts majeurs ; zswap et zram compressent en RAM mais consomment du CPU. `vm.swappiness` pondère anonyme contre fichier sans forcer le swap, et `memory.swap.max=0` rapproche souvent l'OOM. Le piège est de croire qu'un `swappiness=0` interdit tout swap sous pression aiguë.

9. **Fragmentation et grandes pages sont des problèmes de queue.** THP et compaction réduisent les défauts de page et la pression TLB mais créent des pauses ; hugetlbfs est plus déterministe, mais exige un pool réservé. `mlock` empêche l'expulsion sans protéger de l'OOM. Le piège est d'activer les huge pages partout sans mesurer compaction et mémoire perdue.

10. **Kubernetes traduit requests/limits en cgroups et en éviction.** Requests influencent placement et QoS, limits devient `memory.max`, et un dépassement donne `OOMKilled` (code 137). Le kubelet peut aussi évincer un pod quand `memory.available` du nœud baisse, et `emptyDir` mémoire compte dans le pod. Le piège est de régler les limits sans regarder working set, sidecars et événements d'éviction.

## Le modèle mental en une page

```text
Allocation / accès
       │
       ▼
[Espace virtuel : VMA, mmap, brk]  ── pas encore de RAM physique
       │ page fault (mineur/majeur, COW)
       ▼
[Page physique] ──► anon │ file (page cache) │ shmem/tmpfs │ slab/noyau
       │                    │            │
       │                    │            └─ sale ? writeback avant reclaim
       │                    └─ propre : reclaim rapide
       ▼
[Comptabilité] RSS/PSS/USS, /proc/meminfo, memory.current/stat
       │
       ▼
[Politique] reclaim (LRU) ──► memory.high (throttle) ──► memory.max / nœud
       │
       └─ échec ──► OOM killer (cgroup, nœud)  + PSI some/full en signal
```

Une allocation virtuelle ne consomme rien tant qu'elle n'est pas touchée, et une page ne devient un problème que quand le reclaim ne peut plus la récupérer dans le périmètre concerné. Le diagnostic suit donc toujours le même ordre : périmètre, type de page, comptabilité, pression, puis cause applicative.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Vue globale du nœud | `free -h; grep -E 'MemAvailable\|Cached\|Shmem\|Slab' /proc/meminfo` | `MemAvailable`, anon/file/shmem/slab | Lire `free` seul |
| Processus suspect | `cat /proc/<pid>/smaps_rollup` | RSS, PSS, USS, Swap, Locked | Prendre RSS pour l'exclusif |
| Fuite lente | Relever `Pss`/`Anonymous` sur 10-30 min | Tendance de l'anonyme | Confondre cache et fuite heap |
| Cgroup limite | `cat memory.current memory.max memory.events memory.stat` | `anon`, `file`, `inactive_file`, `oom_kill` | Ignorer `memory.events` |
| Pression réelle | `cat /proc/pressure/memory` et `memory.pressure` | `some`/`full`, deltas de `total` | Lire `total` comme un pourcentage |
| Pages sales ou swap | `grep -E 'Dirty\|Writeback' /proc/meminfo`; `swap.current`, `pgmajfault` | `file_dirty`, `file_writeback`, défauts majeurs | `swap.max=0` comme « protection » |
| Huge pages et fragmentation | `AnonHugePages`, `transparent_hugepage/*`, `/proc/buddyinfo` | Mode THP, compaction, ordres libres | Activer THP sans mesurer les pics |
| Conteneur tué | `kubectl describe pod`, `lastState.terminated`, `kubectl top` | `OOMKilled`, code 137, working set | Regarder seulement la limite déclarée |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Alerter sur `MemFree` bas | Fausses alertes sur serveurs sains | Alerter sur `MemAvailable`, PSI et composition |
| Additionner les RSS | Surestimer la mémoire de 20 à 50 % | Utiliser PSS pour les ensembles partagés |
| Poser `memory.max` sans marge | OOM en rafale ou throttling | Mesurer pic et working set, garder une marge |
| `drop_caches` en production | Latence et perte de cache chaud | Utiliser `posix_fadvise`/`madvise` ciblés |
| `swappiness=0` comme interdit | OOM inattendu sous pression | Comprendre la pondération, dimensionner le swap |
| Ignorer parent et nœud | Chercher dans la mauvaise cgroup | Remonter la hiérarchie et lire `/proc/pressure` |

## Ce qu'il faut savoir expliquer à l'oral

**Pourquoi `free` affiche-t-il presque toute la RAM utilisée ?** Le noyau garde en cache les fichiers lus pour accélérer les accès ; cette mémoire est récupérable. Il faut lire `MemAvailable` et la part de `Cached`/`Buffers`, pas `MemFree`.

**Quelle différence entre RSS, PSS et USS ?** RSS compte toutes les pages résidentes, partagées incluses ; PSS répartit les pages partagées entre mappeurs et USS ne garde que le privé. La somme des PSS est la bonne mesure d'un ensemble de processus.

**Que déclenche exactement `memory.max` ?** Le noyau tente d'abord du reclaim dans le cgroup ; s'il ne libère pas assez, il déclenche l'OOM cgroup et tue selon `oom.group`. `memory.high` ne tue pas, il ralentit et incite au reclaim.

**Pourquoi un cgroup peut-il être tué sans atteindre sa propre limite ?** Parce qu'un ancêtre saturé, un volume tmpfs ou la pression du nœud peuvent déclencher reclaim ou OOM avant la feuille. Il faut remonter la hiérarchie et lire la PSI du nœud.

**Comment lire la PSI correctement ?** `some` indique qu'au moins une tâche a attendu, `full` que toutes les tâches non inactives ont été bloquées ; `avg10/60/300` donnent la tendance et `total` se lit en delta. Une PSI `full` non nulle signale un vrai blocage.

**Quel est le piège des huge pages en conteneur ?** THP peut déclencher compaction et défauts coûteux, et hugetlb exige un pool réservé qui ne se crée pas à la demande. La comptabilité dépend aussi du nœud et du parent, pas seulement du pod.

**Comment diagnostiquer un `OOMKilled` Kubernetes ?** Vérifier `lastState.terminated` (code 137), `memory.events`, le working set, les sidecars et les événements kubelet. Distinguer OOM cgroup et éviction de nœud avant d'augmenter la limite.

## Mini-scénario

1. **Alerte** : le pod `api` redémarre avec `OOMKilled` (code 137) alors que `kubectl top` affiche 420 Mi pour une limite de 512 Mi. On identifie le cgroup et l'instant du pic avant de toucher à la limite.
2. **Périmètre** : `kubectl describe pod` et `crictl inspect` montrent que `memory.events` incrémente `oom_kill` et `max`. Le pic est local au pod, ce n'est pas une éviction du nœud.
3. **Composition** : `memory.stat` montre `anon` à 470 Mi, `file` faible et du `shmem` ; le cache n'est pas le coupable. `memory.peak` confirme un pic au-dessus de 512 Mi.
4. **Cause** : l'application charge un gros fichier dans un buffer pendant un batch nocturne. `kubectl top` sous-échantillonne le pic ; le working set et `memory.peak` donnent la vraie tendance.
5. **Correction** : streamer le fichier au lieu de tout charger, puis placer `memory.high` sous `memory.max` pour ralentir avant l'OOM. Ajouter une alerte sur `oom_kill` et sur le working set à 80 %.
6. **Validation** : rejouer le batch en staging avec la même limite et vérifier que `memory.peak` reste sous le seuil et que `memory.pressure` ne montre pas de `full` prolongé.

## Si vous ne retenez que cinq choses

Une page a toujours un type et un propriétaire : sans cette précision, tout chiffre de RAM est ambigu.

Le page cache est récupérable, mais une page sale ou anonyme sans swap transforme la pression en OOM.

Lisez périmètre, composition et pression avant toute limite : `memory.stat`, `memory.events` et PSI valent mieux que `memory.current` seul.

`memory.max` plafonne sans garantir, `memory.high` ralentit sans tuer, et le parent ou le nœud peut tuer avant la limite locale.

Un `OOMKilled` se diagnostique avec les événements, le pic et le working set, puis se corrige dans le code ou le dimensionnement.
