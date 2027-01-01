# cgroups v2 et limites de ressources

## Comprendre

Un **cgroup** regroupe des processus et leur applique un budget de ressources : CPU, mémoire, E/S, nombre de tâches. Il ne remplace pas les namespaces : le namespace décrit **ce que le processus voit**, le cgroup décrit **ce qu'il peut consommer**.

Avec cgroups v2, les contrôleurs sont unifiés dans `/sys/fs/cgroup`. Un service systemd vit dans son cgroup, ce qui rend `MemoryMax=`, `MemoryHigh=`, `CPUQuota=` ou `TasksMax=` observables et vérifiables.

## Maîtriser

- `memory.max` et `memory.current` sont en octets ; `memory.high` déclenche la réclamation avant l'OOM.
- `cpu.max` s'écrit `quota période` : `50000 100000` donne 0,5 cœur.
- La règle du « no internal processes » interdit de garder des processus dans un cgroup parent qui active des contrôleurs.
- Lire `memory.events` (`high`, `max`, `oom`, `oom_kill`), `memory.pressure` et `cpu.pressure`.
- Utiliser `systemd-run --scope`, `systemd-cgls`, `systemd-cgtop` et `systemd-cat` selon le besoin.

## Approfondir

La comptabilité inclut la mémoire anonyme, le page cache, les mappings et les tampons ; le RSS seul ne suffit pas pour dimensionner. `memory.high` déclenche reclaim et throttling avant `memory.max` ; trop bas, il dégrade les performances sans tuer, trop haut il laisse l'OOM frapper brutalement. Vérifier `memory.stat`, le comportement de `KillMode=`, les processus qui se déplacent ou double-forkent, et l'héritage des sous-cgroups. En Kubernetes, les requests/limits et QoS se traduisent en réglages cgroup ; mesurez ce que le noyau applique réellement.
