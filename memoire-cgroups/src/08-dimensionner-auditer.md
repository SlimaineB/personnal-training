# Module 8 : Dimensionner, exploiter, sécuriser et auditer

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> - Un budget mémoire part du working set mesuré, du pic soutenu et de la composition ; il sépare récupérable et non récupérable.
> - `memory.max` au-dessus du pic avec marge, `memory.high` entre régime et `max`, `low/min` pour les charges protégées, `swap.max` selon la latence acceptée.
> - L'overcommit des limites est normal ; le risque vient des pics corrélés, des requests trop serrées, des DaemonSets et de la mémoire noyau.
> - Alertez sur le ratio working set/limite, la PSI, les deltas de `memory.events` et la dérive, pas sur `used` ou `MemFree`.
> - L'audit mémoire et sécurité se fait par scénarios, avec preuves horodatées, tests négatifs et remédiations réversibles.

## 3. La construction mentale

![Budget mémoire, alertes et audit](assets/diagrams/budget-alertes.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **9.1 Construire un budget mémoire**
- **9.2 Alertes et supervision**
- **9.3 Exploitation, sécurité mémoire et audit**

## 4. Le mécanisme réel

### 9.1 Construire un budget mémoire

Dimensionner n'est pas « prendre le pic observé et ajouter 20 % ». Il faut partir d'un **working set** mesuré sous charge, sur un cycle complet (journée, semaine, batch), et distinguer ce qui est récupérable de ce qui ne l'est pas. Pour chaque service, décomposez le budget en postes : **anonyme privé** (working set, base du dimensionnement), **anonyme partagé / shmem** (borné par `size` et par la limite), **page cache utile** (récupérable, mais à inclure si la performance en dépend), **page cache sale** (dépend du writeback et du stockage), **noyau attribué** (`slab`, `sock`, `pagetables`, `kernel_stack`, souvent sous-estimé), **huge pages** (granularité 2 Mio/1 Gio, non récupérable comme du cache), **pics de rafale et de traitement** (test de charge, benchmark, replay), et **fragmentation/compaction** (`compact_stall`, échecs THP).

**Exemple chiffré complet.** Service en régime : 400 Mio d'anonyme (working set), pic de rafale à 700 Mio, 200 Mio de cache utile à la latence, 40 Mio de shmem, 30 Mio de noyau attribué, sidecar de 80 Mio. Le pic du conteneur principal vaut `700 + 200 + 40 + 30 = 970 Mio` ; avec 20 % de marge, la limite se place vers 1 164 Mio, arrondie à 1 200 Mio. La request se calcule sur le régime soutenu et les besoins de planification : `(400 + 200 + 40 + 30) × 1,10 ≈ 737 Mio`, soit environ 750 Mio. Le sidecar a son propre cgroup : ajoutez sa request et sa limite au pod, pas au conteneur principal. Le cache utile mérite une décision explicite : le retirer de la request sous-estime la mémoire nécessaire à la performance ; le retirer de la limite laisse le noyau l'évincer sous pression, ce qui peut faire chuter le débit sans OOM. Ne comptez jamais deux fois le même cache (dans le working set et dans une ligne « cache » séparée).

**Choisir `max`, `high`, `low/min`, `swap.max`.** `memory.max` se place au-dessus du pic soutenu, avec une marge explicite pour les rafales et les fuites lentes ; trop bas, il provoque des OOM ; trop haut, il laisse un service envahir le nœud et déclencher l'éviction des autres. `memory.high` se place entre le régime soutenu et `max` (par exemple 80 à 90 % de `max`) pour déclencher reclaim et throttling avant la limite dure, sans étrangler le service en régime normal. `memory.low`/`min` servent aux charges importantes ou critiques, avec une somme de `min` réellement garantissable sur le nœud. `memory.swap.max` borne le swap du service : `0` rapproche l'OOM, une valeur non nulle ajoute de la latence ; choisissez selon la sensibilité du service. En Kubernetes, les **requests** doivent refléter le besoin réel (working set moyen/pic raisonnable) pour que le scheduler réserve la bonne capacité et que la QoS protège correctement ; ne les sous-estimez pas pour « faire tenir plus de pods ».

**Le piège de l'overcommit.** La somme des limites des pods dépasse souvent la capacité du nœud parce que les pics ne sont pas simultanés : sur un nœud de 8 Gio, des pods totalisant 12 Gio de limites peuvent tenir si leurs working sets restent sous la capacité disponible et si le reclaim fonctionne. Le risque apparaît quand les pics sont **corrélés** ou quand la somme des requests remplit déjà le nœud sans laisser de marge de reclaim. Vérifiez donc trois choses séparément : les requests du scheduler, la somme des limites, et le scénario de pic simultané. Ajoutez les DaemonSets, la mémoire noyau et les réservations système : un nœud peut manquer de mémoire sans qu'aucun pod n'ait atteint sa limite.

**Tests et boucle de réglage.** Éprouvez les scénarios de rafale, de fuite simulée, de fichier géant, de saturation de `/dev/shm` et de charge multi-tenant ; vérifiez les seuils, les alertes, le comportement de redémarrage et la récupération. Après chaque changement, mesurez `memory.events` (`high`, `max`, `oom`, `oom_kill`), la PSI et la latence applicative sur un cycle complet ; une baisse de RSS obtenue par une éviction agressive du cache n'est pas un gain si le p99 se dégrade.

**Piège** : baser une limite sur un RSS moyen ou sur le pic d'un incident sans marge. **Piège** : additionner les `max` des enfants sans vérifier le parent et le nœud. **Piège** : oublier huge pages, shmem, noyau attribué et sidecars dans le budget. **Piège** : considérer `memory.high` comme une seconde limite dure ; c'est un frein qui peut throttler en permanence sans jamais déclencher d'OOM.

### 9.2 Alertes et supervision

Une alerte « mémoire > 80 % » est presque toujours mauvaise parce qu'elle mélange trois signaux : le cache récupérable, la pression réelle et la croissance lente. Séparez-les : le **ratio working set / limite** répond à « le service approche-t-il de son plafond ? » ; la **PSI** (`some` et `full`) répond à « les tâches perdent-elles du temps à attendre ? » ; `memory.events` (`high`, `max`, `oom`, `oom_kill`) répond à « le noyau a-t-il déjà dû intervenir ? » ; la **dérive** du working set sur une fenêtre longue répond à « le service fuit-il ou grossit-il ? ». Un service à 85 % d'usage mais 40 % de working set avec une PSI nulle est probablement sain ; un service à 60 % avec une PSI `some` élevée et des `memory.events` qui montent souffre déjà.

**Indicateurs à suivre.** Par service : `working_set`, `memory.current`/`memory.max`, `memory.peak`, composition `memory.stat` (`anon`, `file`, `shmem`, `slab`), `memory.events`, `memory.pressure`. Par nœud : `MemAvailable`, PSI global, `Dirty`/`Writeback`, `SUnreclaim`, `PageTables`, `numa_*`, `compact_stall`, usage et I/O de swap, évictions Kubernetes, `MemoryPressure`. Par application : latence p99/p99.9, erreurs, GC, files d'attente, taux de cache, redémarrages `OOMKilled`. Par stockage : capacité et inodes de `emptyDir`/`/dev/shm`, latence si le service écrit beaucoup ou swappe.

**Compteurs monotones.** `memory.events` et les compteurs d'OOM ne font que croître : une alerte sur leur valeur absolue se déclencherait indéfiniment après un incident. Utilisez une variation (`increase`/`delta`) sur une fenêtre courte pour l'incident aigu, et une fenêtre plus longue pour la fuite lente. Combinez un seuil maintenu quelques minutes avec un second seuil de confirmation, et testez l'alerte par injection de charge ou de pression : une règle qui ne s'est jamais déclenchée en test est une hypothèse, pas un garde-fou.

**Exemple de politique lisible.** Alerte **page** si `working_set / limite > 0,90` pendant 5 minutes, ou si `PSI some > 0,20` pendant 10 minutes, ou si `oom_kill` augmente sur 5 minutes. Alerte **ticket** si le working set croît de plus de 10 % par heure pendant 6 heures sans hausse de charge, ou si le ratio dépasse 0,75 sur 7 jours. Chaque alerte nomme le service, le pod, la version, le nœud et le runbook. Ajoutez un indicateur de **marge du nœud** (working sets agrégés + réservations + DaemonSets comparés à l'allocatable) et une alerte `MemoryPressure`/`Evicted`, car un pod peut être tué par le nœud sans avoir atteint sa limite.

**Vérifier la définition des métriques.** `container_memory_working_set_bytes` et `container_memory_usage_bytes` ne comptent pas la même chose ; les conteneurs `POD` (pause) et les sidecars sont parfois agrégés ou exclus selon la requête ; `kubectl top` est échantillonné et arrondi. Écrivez la formule dans le tableau de bord et testez-la sur un pod connu. Une alerte correcte sur une métrique mal définie produit soit du bruit, soit un silence dangereux.

Pour le **capacity planning**, suivez la tendance du working set par service (p95/p99 sur 7 et 30 jours), la croissance liée aux données (cache, index, sessions, fuites), la marge du nœud, le nombre de pods par nœud, les réservations et les évictions. Prévoyez la capacité avant que le ratio working set/limite ou la pression ne devienne critique, n'attendez pas l'OOM.

**Piège** : alerter sur `used` ou sur `MemFree` au lieu du working set, de la PSI et de la dérive. **Piège** : poser un seuil sur un compteur cumulatif. **Piège** : surveiller le pod sans surveiller la marge du nœud et les réservations. **Piège** : faire confiance à un dashboard sans connaître la définition de la métrique.

### 9.3 Exploitation, sécurité mémoire et audit

**Gestion des changements.** Toute modification de limite, de paramètre noyau, de swap, de THP, de KSM ou de `/dev/shm` doit être testée, mesurée et réversible. Versionnez les manifestes et les paramètres (Ansible, Helm, GitOps), documentez les valeurs et les raisons. Pour les **incidents**, un runbook doit dire : collecter métriques, événements kubelet, logs applicatifs, `dmesg`, `memory.events` et `memory.stat` avant de redémarrer ; identifier le niveau (conteneur, pod, nœud) ; mitiguer (augmenter temporairement la limite si le nœud a de la marge, déplacer la charge, redémarrer proprement, ajuster `/dev/shm`) ; faire un post-mortem avec cause racine et actions de prévention. Pour les **fuites**, une croissance lente et monotone du working set non expliquée par la charge est suspecte : profilez le tas (`pprof`, `valgrind massif`, `heaptrack`, profils jemalloc), comparez `smaps_rollup` dans le temps, redémarrez de façon planifiée comme mitigation temporaire seulement, et identifiez la cause (objets, caches non bornés, connexions, buffers, shmem).

**Audit de sécurité par scénarios.** Un audit concret part de trois scénarios d'attaque plutôt que d'une liste de cases à cocher. **Scénario 1 : un pod compromis lit la mémoire d'un voisin.** Il tente `/proc/<pid>/mem`, `ptrace`, un montage de `/sys/fs/cgroup` ou `/dev/shm` de l'hôte, ou un conteneur privilégié. Contrôles : utilisateur non root, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`, `hostPID`/`hostIPC` à false, pas de `hostPath` vers `/proc`, `/sys` ou `/dev/shm`, seccomp et AppArmor/SELinux actifs, `cgroupns` privé, aucun accès en écriture aux cgroups de l'hôte. **Scénario 2 : un secret fuit par un fichier ou un canal mémoire.** Il peut partir dans un core dump, un log de crash, un volume `emptyDir` mémoire, `/dev/shm`, le swap, un snapshot de VM ou une image de conteneur ; contrôlez `core_pattern`, `RLIMIT_CORE`, `systemd-coredump`, swap chiffré ou désactivé, droits de `/dev/shm`, durée de vie des volumes, et mode d'injection des secrets. **Scénario 3 : un locataire dégrade ou observe les autres.** KSM, THP, zswap et partage de pages sont des mécanismes globaux qui créent des canaux auxiliaires ou des effets de bord ; un locataire peut aussi déclencher de la pression pour évincer les autres ou saturer le nœud. Contrôles : nœuds dédiés pour les charges sensibles, quotas et limites par locataire, `priorityClass` et protections Guaranteed, surveillance PSI par pod et par nœud, politiques d'éviction testées, KSM limité ou désactivé sur les nœuds multi-tenant hostiles.

**Collecter des preuves.** Un audit reproductible collecte les manifestes YAML des pods et sidecars, `kubectl get pod -o yaml`, la configuration du runtime, les paramètres noyau et cgroup, les droits des volumes et les résultats de tests négatifs (un pod non privilégié doit échouer à monter `/dev/shm` de l'hôte). Horodatez, calculez un hash ou conservez les fichiers, et limitez la collecte aux métadonnées : ne copiez jamais de secrets ni de contenu de `/proc` dans le rapport. Classez les écarts par risque (accès direct à la mémoire de l'hôte, secret exposé, absence d'isolation) et proposez une remédiation réversible : supprimer le privilège, restreindre le volume, activer seccomp, déplacer la charge sur un nœud dédié.

**Hygiène noyau et plateforme.** Maintenez les mises à jour de sécurité, durcissez `unprivileged_bpf_disabled`, `kptr_restrict`, `dmesg_restrict`, `perf_event_paranoid` ; un conteneur compromis ne doit pas pouvoir lire la mémoire d'autres locataires ni charger du code noyau. Vérifiez la délégation cgroup (`Delegate=`), l'absence d'accès en écriture au `/sys/fs/cgroup` de l'hôte dans les conteneurs, et les volumes `hostPath`. Les volumes mémoire ne sont pas sauvegardés (sauf snapshot applicatif) : ne placez pas de données critiques durables dans tmpfs.

**Piège** : auditer en cochant « non-root : oui » sans tester les montages, les capacités et les volumes. **Piège** : collecter des dumps contenant des secrets dans le rapport d'audit. **Piège** : croire que les cgroups suffisent à isoler la sécurité ; ils isolent la consommation, pas le noyau, les canaux auxiliaires ni les privilèges. **Piège** : corriger un incident OOM sans post-mortem ni test de non-régression ; la même cause reviendra au prochain pic.

## 5. L'application

**Objectifs du chapitre**

- Construire un budget mémoire par service et par nœud : working set, pics, cache, noyau, marges.
- Choisir les limites (`high`, `max`, `low/min`, `swap.max`), les alertes et les indicateurs (PSI, `events`, working set).
- Organiser l'exploitation : changements, tests de pression, incidents, fuites, redémarrages.
- Auditer la sécurité mémoire : secrets, core dumps, swap, KSM, privilèges, isolation, tmpfs.
- Réaliser le TP 6 : audit mémoire complet et dimensionnement multi-tenant, avec rapport reproductible.

**Mise en pratique guidée**

- **8.4 TP 6 : Audit mémoire et dimensionnement multi-tenant** — produire un rapport d'audit reproductible d'un serveur ou d'un cluster de test, et un dimensionnement argumenté pour 2-3 services.
  - Étapes : Script d'audit prêt à copier · Calculateur de budget prêt à copier · Rapport minimal prêt à copier

## 6. La vérification

1. Pourquoi une limite `memory.max` égale au pic mesuré est-elle risquée ?
2. Pourquoi le working set est-il un meilleur indicateur que `memory.current` pour un SLO ?
3. Pourquoi les requests ne doivent-elles pas être sous-estimées pour « caser plus de pods » ?
4. Pourquoi un audit mémoire doit-il inclure la sécurité ?
5. Quels tests de pression faut-il prévoir avant de mettre un service en production ?

<details>
<summary>Réponses</summary>

1. Parce que les pics futurs varient (rafales, cache, fuites, traitements batch) :
    - Sans marge, le premier dépassement déclenche reclaim/OOM, et la limite ne laisse aucun espace pour la variabilité.

2. Parce que `memory.current` inclut le page cache récupérable, qui peut être élevé sans impact sur la performance :
    - Le working set mesure la mémoire réellement engagée pour le fonctionnement du service.

3. Parce que les requests servent à la planification et à la protection :
    - Les sous-estimer conduit à surcharger les nœuds, à déclencher de la pression, des évictions et des OOM, même si les limites semblent tenir sur le papier.

4. Parce que la mémoire contient des secrets, des données d'autres locataires et des mécanismes partagés (KSM, shmem, cgroups, swap, core dumps)
    - Un audit qui ignore la sécurité peut recommander des réglages qui exposent des données ou augmentent la surface d'attaque.

5. Une montée progressive jusqu'à la saturation/OOM dans un cgroup, des rafales, un traitement de gros fichier en streaming, une saturation de `/dev/shm`/volumes mémoire, une pression multi-tenant sur le nœud, et la vérification des alertes, du redémarrage et de la récupération.


> **À retenir**
> - **Dimensionner avec le working set et les pics, pas avec une moyenne** ; garder des marges et tester la rafale.
> - **Alerter sur PSI, `events`, working set et tendance**, pas sur le seul pourcentage d'occupation.
> - **L'audit mémoire inclut la sécurité** : secrets, cgroups, KSM, swap, core dumps, privilèges, /dev/shm.
> - **Un rapport reproductible** vaut plus qu'une capture d'écran : commandes, périodes, définitions, limites.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Construire un budget mémoire par service et par nœud : working set, pics, cache, noyau, marges.
> - Choisir les limites (`high`, `max`, `low/min`, `swap.max`), les alertes et les indicateurs (PSI, `events`, working set).
> - Organiser l'exploitation : changements, tests de pression, incidents, fuites, redémarrages.
> - Auditer la sécurité mémoire : secrets, core dumps, swap, KSM, privilèges, isolation, tmpfs.
> - Réaliser le TP 6 : audit mémoire complet et dimensionnement multi-tenant, avec rapport reproductible.

**Durée** : 4 h · **Prérequis** : Modules 1-7 · **TP associé** : TP 6.

## 8.0 Comprendre les concepts

Dimensionner n'est pas « prendre le pic observé et ajouter 20 % ». Il faut d'abord comprendre le **working set** : les pages réellement nécessaires pour que l'application garde ses performances, par opposition aux pages de cache que le noyau peut récupérer. Un service qui a besoin de 1 Go de tas et de 3 Go de page cache peut très bien fonctionner avec une limite de 2 Go si le cache est froid, mais ralentira fortement si le cache est essentiel à son débit. On dimensionne donc par classe de charge et par marge de queue, pas seulement par moyenne.

L'audit mémoire consiste à croiser plusieurs vues : consommation par cgroup, pression PSI, défauts de page majeurs, swap, récupération, fragmentation, statistiques de l'allocateur et journaux d'OOM. Une fuite se reconnaît à une croissance monotone de la mémoire anonyme ou d'un type d'objet, pas à un RSS élevé ; une fragmentation se voit dans les échecs d'allocation ou de compaction malgré de la RAM libre ; un pic de latence peut venir du reclaim ou de la compaction et non d'une fuite.

Le module insiste enfin sur le **cycle de vie** : prévoir la montée en charge, les redémarrages, les déploiements, les sauvegardes et les pics de trafic. Les alertes utiles combinent seuil d'usage, vitesse de croissance, PSI et compteurs d'événements, avec un runbook qui dit quoi regarder et quelle action prendre. Un système bien dimensionné n'est pas celui qui ne souffre jamais, c'est celui dont on comprend la marge et dont les dégradations restent bornées et observables.

## 8.1 Construire un budget mémoire

Un budget mémoire crédible part de mesures sous charge, pas d'une moyenne historique. Pour chaque service, établissez :

| Poste | Mesure / source | Marge |
|---|---|---|
| Anonyme privé (working set) | RSS/USS, `memory.stat` `anon`, courbe sur cycle complet (jour, semaine, mois) | Pic observé + marge (10-30 % selon variance) |
| Anonyme partagé / shmem | `shmem`, `/dev/shm`, volumes `emptyDir` Memory, IPC | Selon usage réel, borné par `size` et par la limite |
| Page cache utile | `file`, cache chaud, taux de réutilisation | Récupérable, mais à inclure si la performance en dépend |
| Page cache sale | `file_dirty`, `file_writeback` | Marge I/O ; limité par le writeback |
| Kernel attribué | `slab`, `sock`, `pagetables`, `kernel_stack` | Selon profil, souvent sous-estimé |
| Huge pages | `hugetlb`, THP | Prévoir la granularité (2 Mo/1 Go) |
| Pic de rafale | test de charge, benchmark, replay | Marge explicite |
| Pic de traitement | batch, import, indexation, sauvegarde | Fenêtre dédiée ou limite adaptée |
| Fragmentation / compaction | `compact_stall`, échecs THP | Marge ou stratégie hugetlbfs |

**Règles** :

- Le **working set** (anon + cache actif + shmem + une partie du noyau) est la base du dimensionnement ; le page cache inactif est récupérable, mais son éviction peut coûter des performances.
- Une limite `memory.max` doit être **au-dessus du pic soutenu**, pas du pic théorique inconnu : prévoyez une marge pour les rafales, les fuites lentes et les variations de charge. Une limite trop basse provoque des OOM ; trop haute, elle laisse un service envahir le nœud et déclencher l'éviction des autres.
- `memory.high` peut être placé à un niveau qui déclenche le reclaim/throttling avant `max` (par exemple working set + marge, ou 80-90 % de `max`) ; il ne doit pas être si bas qu'il throttle le service en régime normal.
- **Requests** : proches du besoin réel (working set moyen/pic raisonnable) pour une planification correcte et une protection ; ne sous-estimez pas pour « faire tenir plus de pods », car le nœud peut se retrouver en pression.
- **Sum des limites vs capacité du nœud** : l'overcommit des limites est normal (les pics ne sont pas simultanés), mais surveillez l'usage réel, la pression (PSI) et les évictions. Réservez la mémoire système et les DaemonSets.
- **Tests** : scénarios de rafale, de fuite simulée, de fichier géant, de saturation de `/dev/shm`, de charge multi-tenant ; vérifiez les seuils, les alertes, le comportement de redémarrage et la récupération.

### 8.1.1 Du working set au budget chiffré, et le piège de l'overcommit

Le budget ne se calcule pas en ajoutant « 20 % » à un RSS moyen. Il faut partir du **pic soutenu** et de sa composition, puis distinguer ce qui est récupérable de ce qui ne l'est pas. Exemple pour un service en régime : 400 Mio d'anonyme (working set), un pic de rafale à 700 Mio, 200 Mio de page cache utile à la latence, 40 Mio de shmem, 30 Mio de mémoire noyau attribuée (slab, sockets, tables) et un sidecar de 80 Mio. Le pic du conteneur principal vaut `700 + 200 + 40 + 30 = 970 Mio` ; avec 20 % de marge, sa limite se place autour de 1 164 Mio, arrondie à 1 200 Mio. La request ne se calcule pas sur le pic de rafale mais sur le régime soutenu et les besoins de planification : `(400 + 200 + 40 + 30) × 1,10 ≈ 737 Mio`, soit environ 750 Mio. Le sidecar a son propre cgroup : ajoutez sa request et sa limite au pod, pas au conteneur principal.

Le cache utile mérite une décision explicite. Le retirer de la request sous-estime la mémoire nécessaire à la performance ; le retirer de la limite laisse le noyau évincer le cache sous pression, ce qui peut faire chuter le débit sans OOM. À l'inverse, compter deux fois le même cache (dans le working set et dans une ligne « cache » séparée) conduit à surdimensionner. Les **huge pages**, elles, sont réservées et ne se récupèrent pas comme du page cache : traitez-les comme un poste à part, avec leur granularité (2 Mio ou 1 Gio) et leur pool par nœud. Les pages sales (`file_dirty`, `file_writeback`) peuvent retarder le reclaim : prévoyez la latence d'écriture et la limite de writeback, pas seulement l'occupation.

L'**overcommit** est normal : la somme des limites des pods dépasse souvent la capacité du nœud parce que les pics ne sont pas simultanés. Sur un nœud de 8 Gio, des pods qui totalisent 12 Gio de limites peuvent tenir si leurs working sets restent sous la capacité disponible et si le reclaim fonctionne. Le risque apparaît quand les pics sont **corrélés** (tous les pods traitent le même lot à la même heure, un déploiement recharge les caches, un DaemonSet grossit) ou quand la somme des requests remplit déjà le nœud et que les pics ne laissent aucune marge de reclaim. Vérifiez donc trois choses séparément : les requests du scheduler, la somme des limites et le scénario de pic simultané. Ajoutez les DaemonSets, la mémoire noyau et les réservations système ; un nœud peut manquer de mémoire sans qu'aucun pod n'ait atteint sa propre limite.

`memory.high` est un outil de lissage, pas une seconde limite dure : placez-le au-dessus du pic soutenu et sous `memory.max` pour que le noyau ralentisse les allocations et récupère le cache avant d'arriver à l'OOM. S'il est trop bas, le service subit un throttling permanent et des latences inutiles ; s'il est trop haut, il ne sert à rien. Après un changement, mesurez `memory.events` (`high`, `max`, `oom`, `oom_kill`), le PSI et la latence applicative sur un cycle complet ; une baisse de RSS obtenue par une éviction agressive du cache n'est pas un gain si le p99 se dégrade.

## 8.2 Alertes et supervision

Indicateurs à suivre par service et par nœud :

- **Mémoire** : `working_set`, `memory.current`/`memory.max` (ratio), `memory.peak`, `memory.stat` (anon/file/shmem/slab), `memory.events` (`high`/`max`/`oom`/`oom_kill`), `memory.pressure` (`some`/`full`).
- **Nœud** : `MemAvailable`, PSI global (`/proc/pressure/memory`), `Dirty`/`Writeback`, `SlabSUnreclaim`, `PageTables`, `numa_*`, `compact_stall`, `swap` (usage, I/O), évictions Kubernetes, `MemoryPressure`.
- **Applicatif** : latence p99/p99.9, erreurs, GC (pour les langages à GC), taille des files, âge des sessions, taux de cache, `OOMKilled`/redémarrages.
- **Stockage** : si le service utilise `emptyDir` disque, `/dev/shm`, volumes temporaires, swap/zram : capacité, inodes, latence.

**Seuils** : ne posez pas seulement une alerte sur « usage > 80 % » : un page cache élevé est sain ; une alerte sur PSI, sur la dérive du working set (croissance monotone), sur `memory.events` (oom/high) et sur le ratio working set/limite est plus pertinente. Prévoyez des seuils d'avertissement et critique, une fenêtre de lissage, et des alertes sur les redémarrages/OOM. Testez les alertes (fault injection) et documentez les runbooks.

**Métriques et comptabilité** : dans Prometheus/cAdvisor, vérifiez la définition de `container_memory_working_set_bytes`, `container_memory_usage_bytes`, `container_memory_cache`, `container_memory_rss`, `kube_pod_container_resource_limits`, etc. Un panneau peut être trompeur si la métrique inclut le cache ou si l'agrégation est mauvaise ; documentez la formule utilisée.

**Capacity planning** : suivez la tendance du working set par service (p95/p99 sur 7/30 jours), la croissance liée aux données (cache, index, sessions, fuites), la marge du nœud, le nombre de pods par nœud, les réservations, les évictions. Prévoyez la capacité avant que le ratio working set/limite ou la pression ne devienne critique ; n'attendez pas l'OOM.

### 8.2.1 Concevoir des alertes qui distinguent croissance, pression et cache

Une alerte « mémoire > 80 % » est presque toujours mauvaise parce qu'elle mélange trois signaux : le cache récupérable, la pression réelle et la croissance lente. Séparez-les. Le **ratio working set / limite** répond à « le service approche-t-il de son plafond ? » ; le **PSI** (`some` et `full`) répond à « les tâches perdent-elles du temps à attendre la mémoire ? » ; `memory.events` (`high`, `max`, `oom`, `oom_kill`) répond à « le noyau a-t-il déjà dû intervenir ? » ; la **dérive** du working set sur une fenêtre longue répond à « le service fuit-il ou grossit-il ? ». Un service avec 85 % d'usage mais 40 % de working set et un PSI nul est probablement sain ; un service à 60 % avec un PSI `some` élevé et des `memory.events` qui montent souffre déjà.

Les compteurs de `memory.events` et les compteurs d'OOM sont monotones : une alerte sur leur valeur absolue se déclencherait indéfiniment après un incident. Utilisez une variation (`increase`/`delta`) sur une fenêtre courte pour l'incident aigu, et une fenêtre plus longue pour la fuite lente. Pour éviter les allers-retours, combinez un seuil maintenu quelques minutes avec un second seuil de confirmation, et testez l'alerte par injection de charge ou de pression. Une règle qui ne s'est jamais déclenchée en test est une hypothèse, pas un garde-fou.

Exemple de politique lisible : alerte **page** si `working_set / limite > 0,90` pendant 5 minutes **ou** si `PSI some > 0,20` pendant 10 minutes **ou** si `oom_kill` augmente sur 5 minutes ; alerte **ticket** si le working set croît de plus de 10 % par heure pendant 6 heures sans hausse de charge, ou si le ratio dépasse 0,75 sur 7 jours. Chaque alerte doit nommer le service, le pod, la version, le nœud et le runbook. Ajoutez un indicateur de **marge du nœud** (working sets agrégés + réservations + DaemonSets comparés à l'allocatable) et une alerte `MemoryPressure`/`Evicted`, car un pod peut être tué par le nœud sans avoir atteint sa limite.

Enfin, vérifiez la **définition des métriques** avant de poser un seuil : `container_memory_working_set_bytes` et `container_memory_usage_bytes` ne comptent pas la même chose ; les conteneurs `POD` (pause) et les sidecars sont parfois agrégés ou exclus selon la requête ; `kubectl top` est échantillonné et arrondi. Écrivez la formule dans le tableau de bord et testez-la sur un pod connu. Une alerte correcte sur une métrique mal définie produit soit du bruit, soit un silence dangereux.

## 8.3 Exploitation et sécurité mémoire

**Gestion des changements** : toute modification de limite, de configuration de noyau, de swap, de THP, de KSM ou de `/dev/shm` doit être testée, mesurée et réversible. Versionnez les manifestes et les paramètres (Ansible, Helm, GitOps), documentez les valeurs et les raisons.

**Incidents** : runbook pour OOM, pression mémoire, fuite, saturation `/dev/shm`, éviction de nœud ; collecter les métriques, événements kubelet, logs applicatifs, `dmesg`, `memory.events`, `memory.stat` avant de redémarrer ; identifier le niveau (conteneur/pod/nœud) ; corriger ou mitiguer (augmenter la limite temporairement si le nœud a de la marge, déplacer la charge, redémarrer proprement, ajuster `/dev/shm`) ; faire un post-mortem avec la cause racine et les actions de prévention.

**Fuites** : une croissance lente et monotone du working set, non expliquée par la charge, est suspecte. Outils : profils mémoire (heap profilers, `pprof`, `valgrind massif`, `heaptrack`, `jemalloc` profiling), suivi des allocations, `smaps_rollup` par période, comparaison après redémarrage. En conteneur, un redémarrage planifié peut être une mitigation temporaire, pas une solution ; identifiez la fuite (objets, caches non bornés, connexions, buffers, références, shmem).

**Sécurité** :

- **Secrets** : pas de secrets dans les logs, variables d'environnement visibles, images, manifestes en clair ; volumes secret, chiffrement, rotation, durée de vie courte ; `mlock`/`memfd_secret` si pertinent ; core dumps limités ; swap chiffré/désactivé.
- **Isolation** : namespaces, utilisateurs non root, `readOnlyRootFilesystem`, capabilities minimales, seccomp/AppArmor/SELinux, `allowPrivilegeEscalation: false` ; pas de `hostPath` vers `/dev/shm` ou `/proc` de l'hôte ; attention aux conteneurs privilégiés (ils peuvent lire la mémoire de l'hôte).
- **Cgroups** : ne donnez pas accès en écriture à `/sys/fs/cgroup` de l'hôte ; utilisez `cgroupns` privé ; vérifiez les délégations.
- **KSM / THP / zswap** : ce sont des mécanismes partagés ; évaluez les canaux auxiliaires et la confidentialité dans un environnement multi-tenant hostile ; isolez les charges sensibles sur des nœuds dédiés si nécessaire.
- **Kernel** : mises à jour de sécurité, `unprivileged_bpf_disabled`, `kptr_restrict`, `dmesg_restrict`, `perf_event_paranoid` ; un conteneur compromis ne doit pas pouvoir lire la mémoire d'autres locataires ni charger du code noyau.
- **Sauvegardes et rétention** : les volumes mémoire ne sont pas sauvegardés (ou seulement via snapshot applicatif) ; les données sensibles ne doivent pas se retrouver dans des core dumps ou des logs de crash.

### 8.3.1 Auditer la sécurité mémoire par scénarios, pas par cases à cocher

Un audit concret part de trois scénarios d'attaque et remonte les contrôles qui les bloquent. **Scénario 1 : un pod compromis lit la mémoire d'un voisin.** Le pod tente d'accéder à `/proc/<pid>/mem`, d'utiliser `ptrace`, de monter `/sys/fs/cgroup` ou `/dev/shm` de l'hôte, ou d'exploiter un conteneur privilégié. Les contrôles sont : utilisateur non root, `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem`, `capabilities.drop: ["ALL"]`, `hostPID`/`hostIPC` à false, pas de `hostPath` vers `/proc`, `/sys` ou `/dev/shm`, seccomp et AppArmor/SELinux actifs, `cgroupns` privé, et aucun accès en écriture aux cgroups de l'hôte.

**Scénario 2 : un secret fuit par un fichier ou un canal mémoire.** Le secret peut partir dans un core dump, un log de crash, un volume `emptyDir` mémoire, `/dev/shm`, le swap, un snapshot de VM ou une image de conteneur. Vérifiez la politique de core dump (`core_pattern`, limites `RLIMIT_CORE`, `systemd-coredump`), la présence de swap chiffré ou désactivé, les droits de `/dev/shm`, la durée de vie des volumes mémoire, et la manière dont les secrets sont montés (fichier, variable d'environnement, agent). Un secret dans une variable d'environnement est visible dans `/proc/<pid>/environ` pour un processus du même espace de noms ; un secret dans un fichier tmpfs reste en mémoire et peut finir dans un core. Préférez des secrets à durée de vie courte, montés en lecture seule, avec rotation et sans journalisation.

**Scénario 3 : un locataire dégrade ou observe les autres.** KSM, THP, zswap, compression de mémoire et partage de pages sont des mécanismes globaux qui peuvent créer des canaux auxiliaires ou des effets de bord. Un locataire peut aussi déclencher de la pression mémoire pour évincer les pods d'un autre, ou saturer les nœuds avec des `emptyDir` et des huge pages. Les contrôles sont : nœuds dédiés pour les charges sensibles, quotas et limites par locataire, priorityClass et protections `Guaranteed`, surveillance du PSI par pod et par nœud, et politiques d'éviction testées. KSM n'est pas « gratuit » : désactivez-le ou limitez-le sur les nœuds multi-tenant hostiles, et vérifiez son état réel (`/sys/kernel/mm/ksm/run`, pages partagées).

Un audit reproductible collecte des **preuves** : manifestes YAML des pods et des sidecars, sortie de `kubectl get pod -o yaml`, configuration du runtime, paramètres noyau et cgroup, droits des volumes, résultats de tests négatifs (un pod non privilégié doit échouer à monter `/dev/shm` de l'hôte). Horodatez, calculez le hash ou conservez les fichiers, et limitez la collecte aux métadonnées : ne copiez jamais de secrets ni de contenu de `/proc` dans le rapport. Classez les écarts par risque (accès direct à la mémoire de l'hôte, secret exposé, absence d'isolation) et proposez une remédiation réversible : supprimer le privilège, restreindre le volume, activer seccomp, déplacer la charge sur un nœud dédié. Un audit qui se contente de cocher « non-root : oui » sans tester les montages et les capacités manque l'essentiel.

## 8.4 TP 6 : Audit mémoire et dimensionnement multi-tenant

**Objectif** : produire un rapport d'audit reproductible d'un serveur ou d'un cluster de test, et un dimensionnement argumenté pour 2-3 services.

**Étape 1 : Inventaire**. Relevez : version du noyau et de Kubernetes/Docker/containerd, cgroup v2, swappiness, overcommit, THP (mode, defrag), KSM, zram/zswap, HugePages (total/libre/par nœud), `vm.dirty_*`, `vm.min_free_kbytes`, `vm.vfs_cache_pressure`, limites de nœud (`kube-reserved`, `system-reserved`, `evictionHard`), QoS des pods, DaemonSets, volumes mémoire, `/dev/shm`.

**Étape 2 : Mesure**. Sur une fenêtre représentative (par exemple 24 h ou un test de charge) :

- par service : working set (p50/p95/p99), pic, `memory.stat` (anon/file/shmem/slab), `memory.events`, `memory.pressure`, limites, OOM/redémarrages ;
- par nœud : `MemAvailable`, PSI, `Slab`, `SUnreclaim`, `PageTables`, `Dirty/Writeback`, swap, compaction, évictions ;
- applicatif : latence, erreurs, débit, GC, logs d'OOM.

**Étape 3 : Analyse**. Identifiez les services à risque (working set proche de la limite, croissance monotone, OOM, pression), les gaspillages (limites surdimensionnées sans usage, caches inutiles), les risques de sécurité (secrets, KSM, `/dev/shm` partagé, privilèges), les nœuds surchargés ou sous-utilisés.

**Étape 4 : Dimensionnement**. Pour chaque service, proposer `requests`, `limits` (et `high`/`low`/`min` si pertinent), `swap.max`, `/dev/shm` et volumes, avec justification chiffrée et marge. Pour un service type : working set 400 Mo en régime, pic 700 Mo en rafale, page cache utile 200 Mo, sidecar 80 Mo, traitement batch en streaming. Justifiez la limite du conteneur principal, la limite du pod, les requests, la marge de nœud.

**Étape 5 : Test et rapport**. Testez au moins un scénario de saturation (sur un environnement de test) : montée en charge jusqu'à l'OOM ou la pression, vérification des alertes, du comportement de redémarrage et des runbooks. Rédigez un rapport de 3 à 5 pages : résumé, inventaire, mesures, analyse, dimensionnement, risques, plan d'action priorisé, limites de l'audit.

**Critères de réussite** : le rapport permet à un tiers de reproduire les mesures et de comprendre chaque chiffre ; aucune limite n'est proposée sans justification ni marge ; les risques de sécurité et les pièges (cache, shmem, noyau, sidecars) sont traités.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Alertes « mémoire > 80 % » trop bruyantes | Page cache inclus, pas de distinction working set | Alerter sur working set, PSI, `events`, dérive |
| OOM malgré une limite augmentée | Fuite, pic au-delà, pod/nœud, sidecar | Analyser la courbe et le niveau, corriger la cause |
| Dimensionnement instable d'un jour à l'autre | Charge non représentative, cache froid/chaud | Mesurer sur plusieurs cycles, scénarios de rafale |
| Impossible de reproduire un OOM | Événement rare, dépendance à la charge, hétérogénéité des nœuds | Rejouer la charge, instrumenter, vérifier les nœuds concernés |
| Volume `emptyDir` plein | `sizeLimit` atteinte, disque du nœud | Augmenter ou déplacer vers un volume persistant, surveiller `ephemeral-storage` |
| Secrets présents dans les logs/core | Mauvaise configuration | Désactiver les core dumps, filtrer les logs, rotation, audit |

### Script d'audit prêt à copier

Ce script collecte l'inventaire et les compteurs de la machine dans un fichier texte horodaté. Il ne modifie rien et peut être relancé avant/après un test de charge.

```bash
cat > /tmp/audit-memoire.sh <<'EOF'
#!/usr/bin/env bash
set -u
out="${1:-/tmp/audit-memoire-$(date +%F-%H%M%S).txt}"
{
  echo "== Date =="
  date -Is
  echo "== Noyau =="
  uname -a
  echo "== Cgroup =="
  stat -fc %T /sys/fs/cgroup
  cat /proc/self/cgroup
  echo "== Meminfo =="
  grep -E 'MemTotal|MemFree|MemAvailable|Buffers|Cached|Swap|Dirty|Writeback|Slab|SUnreclaim|PageTables|Huge' /proc/meminfo
  echo "== Swap et overcommit =="
  swapon --show || true
  sysctl vm.swappiness vm.overcommit_memory vm.min_free_kbytes vm.dirty_ratio vm.dirty_background_ratio 2>/dev/null || true
  echo "== THP et KSM =="
  cat /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null || true
  cat /sys/kernel/mm/transparent_hugepage/defrag 2>/dev/null || true
  test -r /sys/kernel/mm/ksm/run && cat /sys/kernel/mm/ksm/run || true
  echo "== Pression memoire =="
  cat /proc/pressure/memory 2>/dev/null || true
  echo "== Top RSS =="
  ps -eo pid,user,rss,vsz,comm --sort=-rss | head -15
  echo "== Cgroups systemd =="
  for d in /sys/fs/cgroup/system.slice/*.service /sys/fs/cgroup/system.slice/*.scope; do
    test -d "$d" || continue
    echo "-- $d"
    for f in memory.current memory.max memory.peak memory.events memory.pressure; do
      test -r "$d/$f" && { echo "[$f]"; cat "$d/$f"; }
    done
  done
} >"$out"
echo "Rapport écrit dans $out"
EOF
chmod +x /tmp/audit-memoire.sh
/tmp/audit-memoire.sh
```

Pour lire les compteurs d'un conteneur ou d'un service précis :

```bash
CG=$(systemctl show -p ControlGroup --value <unite>.service | sed 's#^/##')
for f in memory.current memory.max memory.peak memory.high memory.swap.max memory.events memory.pressure; do
  test -r "/sys/fs/cgroup/$CG/$f" && { echo "== $f =="; cat "/sys/fs/cgroup/$CG/$f"; }
done
grep -E 'anon |file |shmem |slab |inactive_file |active_file |workingset' "/sys/fs/cgroup/$CG/memory.stat"
```

### Calculateur de budget prêt à copier

Adaptez les six valeurs d'entrée : le script applique une marge, calcule les requests et limites du conteneur principal, ajoute le sidecar et vérifie la cohérence avec la capacité du nœud.

```python
#!/usr/bin/env python3
working_set_mb = 400
burst_mb = 700
cache_utile_mb = 200
sidecar_mb = 80
marge = 0.20
capacite_noeud_mb = 8192

pic = max(working_set_mb, burst_mb) + cache_utile_mb
limite_app = round(pic * (1 + marge))
request_app = round((working_set_mb + cache_utile_mb) * 1.10)
limite_app = max(limite_app, request_app + 1)
limite_pod = limite_app + sidecar_mb
requests_pod = request_app + sidecar_mb

print(f"pic observé + cache       : {pic} Mo")
print(f"request conteneur         : {request_app} Mo")
print(f"limit conteneur           : {limite_app} Mo")
print(f"request pod (avec sidecar): {requests_pod} Mo")
print(f"limit pod (avec sidecar)  : {limite_pod} Mo")
print(f"part du nœud (requests)   : {requests_pod / capacite_noeud_mb:.1%}")
print(f"part du nœud (limits)     : {limite_pod / capacite_noeud_mb:.1%}")
assert limite_app >= pic
assert requests_pod <= limite_pod <= capacite_noeud_mb
```

### Rapport minimal prêt à copier

```bash
cat > /tmp/rapport-memoire.md <<'EOF'
# Audit mémoire — <date>

## Inventaire
- Noyau / cgroup :
- CPU / RAM / nœuds :
- Swap, THP, KSM, overcommit :
- Nœud Kubernetes / runtime :

## Mesures
| Service | Working set p50/p95/p99 | Pic | Limit | Events | PSI |
|---|---:|---:|---:|---|---|

## Analyse
- Services à risque :
- Gaspillages :
- Risques sécurité :

## Dimensionnement
| Service | Requests | Limits | /dev/shm | Justification |
|---|---:|---:|---:|---|

## Test de saturation
- Scénario :
- Résultat observé :
- Alertes et récupération :

## Plan d'action
1. ...
EOF
```

## 8.5 Vérifiez votre compréhension

1. Pourquoi une limite `memory.max` égale au pic mesuré est-elle risquée ?
2. Pourquoi le working set est-il un meilleur indicateur que `memory.current` pour un SLO ?
3. Pourquoi les requests ne doivent-elles pas être sous-estimées pour « caser plus de pods » ?
4. Pourquoi un audit mémoire doit-il inclure la sécurité ?
5. Quels tests de pression faut-il prévoir avant de mettre un service en production ?

**Éléments de réponse**

1. Parce que les pics futurs varient (rafales, cache, fuites, traitements batch) :
    - Sans marge, le premier dépassement déclenche reclaim/OOM, et la limite ne laisse aucun espace pour la variabilité.

2. Parce que `memory.current` inclut le page cache récupérable, qui peut être élevé sans impact sur la performance :
    - Le working set mesure la mémoire réellement engagée pour le fonctionnement du service.

3. Parce que les requests servent à la planification et à la protection :
    - Les sous-estimer conduit à surcharger les nœuds, à déclencher de la pression, des évictions et des OOM, même si les limites semblent tenir sur le papier.

4. Parce que la mémoire contient des secrets, des données d'autres locataires et des mécanismes partagés (KSM, shmem, cgroups, swap, core dumps)
    - Un audit qui ignore la sécurité peut recommander des réglages qui exposent des données ou augmentent la surface d'attaque.

5. Une montée progressive jusqu'à la saturation/OOM dans un cgroup, des rafales, un traitement de gros fichier en streaming, une saturation de `/dev/shm`/volumes mémoire, une pression multi-tenant sur le nœud, et la vérification des alertes, du redémarrage et de la récupération.


> **À retenir**
> - **Dimensionner avec le working set et les pics, pas avec une moyenne** ; garder des marges et tester la rafale.
> - **Alerter sur PSI, `events`, working set et tendance**, pas sur le seul pourcentage d'occupation.
> - **L'audit mémoire inclut la sécurité** : secrets, cgroups, KSM, swap, core dumps, privilèges, /dev/shm.
> - **Un rapport reproductible** vaut plus qu'une capture d'écran : commandes, périodes, définitions, limites.
<!-- DETAIL:FIN -->
