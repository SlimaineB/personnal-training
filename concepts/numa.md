# NUMA et placement mémoire

## Comprendre

Sur un serveur multi-sockets, chaque processeur possède son propre contrôleur mémoire : c'est le **NUMA** (*Non-Uniform Memory Access*). Accéder à la DRAM locale est rapide ; accéder à la DRAM d'un autre nœud traverse l'interconnexion et coûte souvent 1,5 à 2 fois plus cher.

L'allocation et le **premier toucher** décident du placement : la page physique est attribuée au nœud du cœur qui la touche en premier. Un buffer initialisé par le thread principal puis utilisé par un autre nœud peut donc être distant sans qu'aucun réglage ne le signale.

## Maîtriser

- Lire la topologie avec `lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE`, `numactl -H` et `lstopo`.
- Allouer et initialiser les buffers depuis le thread et le nœud qui les utiliseront.
- Utiliser `numactl --cpunodebind --membind`, `mbind`, `set_mempolicy` et `numastat`/`numa_map`.
- `mlock` empêche le swap et le reclaim mais ne choisit pas le nœud.
- Aligner les threads, IRQ et buffers sur le même nœud ; vérifier les migrations.

## Approfondir

Les distances de `numactl -H` (souvent 10 local, 21 distant) sont relatives, pas des nanosecondes. Un socket peut être découpé en plusieurs nœuds (NPS, SNC). Les allocateurs, pools et fichiers mappés ont leurs propres politiques : vérifiez le first-touch des pages de chaque pool. Mesurez avec `numastat`, `perf` (`node-loads`, `node-load-misses` quand disponibles) et des benchmarks épinglés ; comparer sans contrôler l'affinité et le placement invalide le résultat.
