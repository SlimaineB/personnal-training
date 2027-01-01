# Annexe B : Checklists et modèles

<!-- ESSENTIEL:DEBUT -->
## En bref

- [ ] `uname -a`, version noyau, distribution, `stat -fc %T /sys/fs/cgroup` (cgroup2fs ?).
- [ ] `free -h`, `MemTotal`, `MemAvailable`, `SwapTotal`/`SwapFree`, `Committed_AS`/`CommitLimit`.
- [ ] `vm.overcommit_memory`, `swappiness`, `dirty_ratio`, `dirty_background_ratio`, `dirty_bytes`, `min_free_kbytes`, `vfs_cache_pressure`, `numa_balancing`.
- [ ] THP (`enabled`, `defrag`, `khugepaged`), HugePages (total/libre/par nœud), `AnonHugePages`, `ShmemHugePages`.
- [ ] KSM (`run`, `pages_shared`, `pages_sharing`), zswap/zram, swap actif et chiffré ?
- [ ] `Slab`, `SUnreclaim`, `PageTables`, `KernelStack`, `VmallocUsed`, `kmalloc`/caches suspects (`slabtop`).
- [ ] Topologie NUMA, `numastat -m`, équilibre mémoire entre nœuds.
- [ ] Pression : `/proc/pressure/memory`, `some`/`full` ; `dmesg` pour OOM/erreurs ; `vmstat` (`allocstall`, `compact_*`, `pgscan/pgsteal`).
- [ ] Services : `systemd-cgtop`, cgroups des services, `MemoryMax`/`MemoryHigh`/`SwapMax`, slices, DaemonSets. - [ ] Requests/limits de tous les conteneurs, QoS, limites du pod, priorités, `oom.group`.
- [ ] Working set (p50/p95/p99/pic), `memory.current`, `memory.stat` (`anon`, `file`, `shmem`, `slab`, `unevictable`), `memory.events`, `memory.pressure`.
- [ ] Croissance sur plusieurs jours (fuite ?), corrélation avec la charge et les déploiements.
- [ ] `/dev/shm` (taille, usage, volume), `emptyDir` Memory, volumes `secret`, sidecars, init containers.
- [ ] Page cache sale, I/O, latence ; `OOMKilled`/redémarrages ; logs.
- [ ] Sécurité : root/non-root, privilèges, `hostPath`/`hostPID`/`hostIPC`, secrets en clair, capabilities, seccomp/AppArmor/SELinux, core dumps, KSM, tmpfs.
- [ ] Huge pages demandées, `hugepages-2Mi` limités, planification sur nœuds compatibles.

## Parcours du chapitre

- B.1 Audit mémoire d'un hôte
- B.2 Audit d'un workload conteneurisé
- B.3 Checklist de dimensionnement
- B.4 Modèle de rapport d'incident OOM
- B.5 Modèle de dimensionnement multi-tenant
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## B.1 Audit mémoire d'un hôte

- [ ] `uname -a`, version noyau, distribution, `stat -fc %T /sys/fs/cgroup` (cgroup2fs ?).
- [ ] `free -h`, `MemTotal`, `MemAvailable`, `SwapTotal`/`SwapFree`, `Committed_AS`/`CommitLimit`.
- [ ] `vm.overcommit_memory`, `swappiness`, `dirty_ratio`, `dirty_background_ratio`, `dirty_bytes`, `min_free_kbytes`, `vfs_cache_pressure`, `numa_balancing`.
- [ ] THP (`enabled`, `defrag`, `khugepaged`), HugePages (total/libre/par nœud), `AnonHugePages`, `ShmemHugePages`.
- [ ] KSM (`run`, `pages_shared`, `pages_sharing`), zswap/zram, swap actif et chiffré ?
- [ ] `Slab`, `SUnreclaim`, `PageTables`, `KernelStack`, `VmallocUsed`, `kmalloc`/caches suspects (`slabtop`).
- [ ] Topologie NUMA, `numastat -m`, équilibre mémoire entre nœuds.
- [ ] Pression : `/proc/pressure/memory`, `some`/`full` ; `dmesg` pour OOM/erreurs ; `vmstat` (`allocstall`, `compact_*`, `pgscan/pgsteal`).
- [ ] Services : `systemd-cgtop`, cgroups des services, `MemoryMax`/`MemoryHigh`/`SwapMax`, slices, DaemonSets.

## B.2 Audit d'un workload conteneurisé

- [ ] Requests/limits de tous les conteneurs, QoS, limites du pod, priorités, `oom.group`.
- [ ] Working set (p50/p95/p99/pic), `memory.current`, `memory.stat` (`anon`, `file`, `shmem`, `slab`, `unevictable`), `memory.events`, `memory.pressure`.
- [ ] Croissance sur plusieurs jours (fuite ?), corrélation avec la charge et les déploiements.
- [ ] `/dev/shm` (taille, usage, volume), `emptyDir` Memory, volumes `secret`, sidecars, init containers.
- [ ] Page cache sale, I/O, latence ; `OOMKilled`/redémarrages ; logs.
- [ ] Sécurité : root/non-root, privilèges, `hostPath`/`hostPID`/`hostIPC`, secrets en clair, capabilities, seccomp/AppArmor/SELinux, core dumps, KSM, tmpfs.
- [ ] Huge pages demandées, `hugepages-2Mi` limités, planification sur nœuds compatibles.

## B.3 Checklist de dimensionnement

- [ ] Mesurer le working set sur un cycle complet, sous charge nominale et en rafale.
- [ ] Identifier la composition (anon, shmem, cache utile, noyau) et les pics (batch, import, sauvegarde).
- [ ] Choisir requests (planification/protection) et limits (plafond + marge), `memory.high` (lissage) éventuel, `swap.max`.
- [ ] Vérifier la somme des limites et des requests par rapport au nœud et aux DaemonSets ; réserver la mémoire système.
- [ ] Tester : rafale, saturation, fuite simulée, saturation `/dev/shm`, pression multi-tenant, éviction/OOM.
- [ ] Définir les alertes : working set/limite, PSI, `events`, tendance, OOM/redémarrages, mémoire noyau, évictions.
- [ ] Documenter le rollback et la procédure d'incident.

## B.4 Modèle de rapport d'incident OOM

```text
Titre / date / service / cluster / nœud / version :

Symptôme
- Statut, code de sortie, heure, redémarrages, impact

Contexte
- Manifeste (requests/limits/QoS), deployment récent, charge, volumes, sidecars

Collecte
- kubectl describe pod, événements, logs kubelet, dmesg
- Métriques : working set, usage, cache, rss, limite, swap, sur la fenêtre
- memory.stat / memory.events / memory.pressure du cgroup (si accessible)
- État du nœud : MemAvailable, PSI, évictions, DaemonSets

Analyse
- Niveau : conteneur / pod / nœud / éviction / SIGKILL externe
- Cause probable et preuves
- Limites de l'analyse

Actions
- Correctif immédiat, correctif durable, prévention (alerte, test, dimensionnement)
- Validation et suivi
```

## B.5 Modèle de dimensionnement multi-tenant

| Service | Anon régime | Pic anon | Shmem/tmpfs | Cache utile | Sidecar | Request | Limit | High | Swap.max | Marge / justification |
|---|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | | |
| | | | | | | | | | | |

Règles : le total des limites n'est pas une garantie de capacité simultanée ; les requests servent la planification et la protection ; testez les scénarios de rafale et de pression avant de généraliser.
<!-- DETAIL:FIN -->
