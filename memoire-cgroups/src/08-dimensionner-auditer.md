# Module 8 — Dimensionner, exploiter, sécuriser et auditer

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

## 8.2 Alertes et supervision

Indicateurs à suivre par service et par nœud :

- **Mémoire** : `working_set`, `memory.current`/`memory.max` (ratio), `memory.peak`, `memory.stat` (anon/file/shmem/slab), `memory.events` (`high`/`max`/`oom`/`oom_kill`), `memory.pressure` (`some`/`full`).
- **Nœud** : `MemAvailable`, PSI global (`/proc/pressure/memory`), `Dirty`/`Writeback`, `SlabSUnreclaim`, `PageTables`, `numa_*`, `compact_stall`, `swap` (usage, I/O), évictions Kubernetes, `MemoryPressure`.
- **Applicatif** : latence p99/p99.9, erreurs, GC (pour les langages à GC), taille des files, âge des sessions, taux de cache, `OOMKilled`/redémarrages.
- **Stockage** : si le service utilise `emptyDir` disque, `/dev/shm`, volumes temporaires, swap/zram : capacité, inodes, latence.

**Seuils** : ne posez pas seulement une alerte sur « usage > 80 % » : un page cache élevé est sain ; une alerte sur PSI, sur la dérive du working set (croissance monotone), sur `memory.events` (oom/high) et sur le ratio working set/limite est plus pertinente. Prévoyez des seuils d'avertissement et critique, une fenêtre de lissage, et des alertes sur les redémarrages/OOM. Testez les alertes (fault injection) et documentez les runbooks.

**Métriques et comptabilité** : dans Prometheus/cAdvisor, vérifiez la définition de `container_memory_working_set_bytes`, `container_memory_usage_bytes`, `container_memory_cache`, `container_memory_rss`, `kube_pod_container_resource_limits`, etc. Un panneau peut être trompeur si la métrique inclut le cache ou si l'agrégation est mauvaise ; documentez la formule utilisée.

**Capacity planning** : suivez la tendance du working set par service (p95/p99 sur 7/30 jours), la croissance liée aux données (cache, index, sessions, fuites), la marge du nœud, le nombre de pods par nœud, les réservations, les évictions. Prévoyez la capacité avant que le ratio working set/limite ou la pression ne devienne critique ; n'attendez pas l'OOM.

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

## 8.4 TP 6 — Audit mémoire et dimensionnement multi-tenant

**Objectif** : produire un rapport d'audit reproductible d'un serveur ou d'un cluster de test, et un dimensionnement argumenté pour 2-3 services.

**Étape 1 — Inventaire**. Relevez : version du noyau et de Kubernetes/Docker/containerd, cgroup v2, swappiness, overcommit, THP (mode, defrag), KSM, zram/zswap, HugePages (total/libre/par nœud), `vm.dirty_*`, `vm.min_free_kbytes`, `vm.vfs_cache_pressure`, limites de nœud (`kube-reserved`, `system-reserved`, `evictionHard`), QoS des pods, DaemonSets, volumes mémoire, `/dev/shm`.

**Étape 2 — Mesure**. Sur une fenêtre représentative (par exemple 24 h ou un test de charge) :

- par service : working set (p50/p95/p99), pic, `memory.stat` (anon/file/shmem/slab), `memory.events`, `memory.pressure`, limites, OOM/redémarrages ;
- par nœud : `MemAvailable`, PSI, `Slab`, `SUnreclaim`, `PageTables`, `Dirty/Writeback`, swap, compaction, évictions ;
- applicatif : latence, erreurs, débit, GC, logs d'OOM.

**Étape 3 — Analyse**. Identifiez les services à risque (working set proche de la limite, croissance monotone, OOM, pression), les gaspillages (limites surdimensionnées sans usage, caches inutiles), les risques de sécurité (secrets, KSM, `/dev/shm` partagé, privilèges), les nœuds surchargés ou sous-utilisés.

**Étape 4 — Dimensionnement**. Pour chaque service, proposer `requests`, `limits` (et `high`/`low`/`min` si pertinent), `swap.max`, `/dev/shm` et volumes, avec justification chiffrée et marge. Pour un service type : working set 400 Mo en régime, pic 700 Mo en rafale, page cache utile 200 Mo, sidecar 80 Mo, traitement batch en streaming. Justifiez la limite du conteneur principal, la limite du pod, les requests, la marge de nœud.

**Étape 5 — Test et rapport**. Testez au moins un scénario de saturation (sur un environnement de test) : montée en charge jusqu'à l'OOM ou la pression, vérification des alertes, du comportement de redémarrage et des runbooks. Rédigez un rapport de 3 à 5 pages : résumé, inventaire, mesures, analyse, dimensionnement, risques, plan d'action priorisé, limites de l'audit.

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

1. Parce que les pics futurs varient (rafales, cache, fuites, traitements batch) ; sans marge, le premier dépassement déclenche reclaim/OOM, et la limite ne laisse aucun espace pour la variabilité.
2. Parce que `memory.current` inclut le page cache récupérable, qui peut être élevé sans impact sur la performance ; le working set mesure la mémoire réellement engagée pour le fonctionnement du service.
3. Parce que les requests servent à la planification et à la protection ; les sous-estimer conduit à surcharger les nœuds, à déclencher de la pression, des évictions et des OOM, même si les limites semblent tenir sur le papier.
4. Parce que la mémoire contient des secrets, des données d'autres locataires et des mécanismes partagés (KSM, shmem, cgroups, swap, core dumps) ; un audit qui ignore la sécurité peut recommander des réglages qui exposent des données ou augmentent la surface d'attaque.
5. Une montée progressive jusqu'à la saturation/OOM dans un cgroup, des rafales, un traitement de gros fichier en streaming, une saturation de `/dev/shm`/volumes mémoire, une pression multi-tenant sur le nœud, et la vérification des alertes, du redémarrage et de la récupération.

> **À retenir**
> - **Dimensionner avec le working set et les pics, pas avec une moyenne** ; garder des marges et tester la rafale.
> - **Alerter sur PSI, `events`, working set et tendance**, pas sur le seul pourcentage d'occupation.
> - **L'audit mémoire inclut la sécurité** : secrets, cgroups, KSM, swap, core dumps, privilèges, /dev/shm.
> - **Un rapport reproductible** vaut plus qu'une capture d'écran : commandes, périodes, définitions, limites.
