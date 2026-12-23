# Module 9 — Mesure, profilage et chasse aux latences

> **Objectifs**
>
> - Construire un plan de mesure crédible : unité de mesure, charge représentative, métriques, garde-fous d'expérimentation.
> - Choisir le bon outil selon la question : `perf stat`, `perf record`, `perf c2c`, `bpftrace`, `ftrace`, `strace`, `valgrind`, compteurs matériels, instrumentation applicative.
> - Éviter les biais : ordonnancement des benchmarks, fréquence, cache froid, warm-up, coordonnées manquantes, bruit système, mesures qui changent le système.
> - Diagnostiquer un chemin critique par élimination : réseau → noyau → ordonnanceur → application → mémoire → sortie.
> - Automatiser la collecte et la comparaison, et documenter les résultats.
> - Réaliser une investigation guidée sur un système qui « a des pics ».

**Durée** : 5 h · **Prérequis** : Modules 1-8.

## 9.1 Ce qu'on mesure et comment le mesurer

Avant d'ouvrir un profileur, clarifiez la question :

- **Latence** : temps d'un événement de bout en bout (arrivée du paquet → ordre émis), en distribution (p50, p99, p99.9, p99.99, max) et pas seulement en moyenne. La queue est ce qui compte pour un système HFT : une moyenne excellente avec des pics à 10 ms est un problème.
- **Débit** : événements/seconde, messages/seconde, ticks traités ; attention aux unités (pps, Mpps, Mbps, ordres/s).
- **Utilisation** : CPU (par cœur), cycles, instructions, misses, bande passante mémoire, occupation des files, pauses.
- **Stabilité** : variance, dérive dans le temps, comportement sous charge soutenue, sous rafale, à froid/chaud, avec/sans autres services.
- **Coût** : énergie/consommation si pertinent, mais rarement prioritaire pour un HFT dédié.

Une mesure fiable repose sur :

1. **Une charge représentative** : tailles de messages, taux, rafales, mix d'ordres, positions, périodes de calme et de stress. Un benchmark synthétique qui ne reproduit que le cas moyen ne révèle pas les pics.
2. **Une horloge adaptée** : `clock_gettime(CLOCK_MONOTONIC_RAW)` ou TSC validé pour les durées fines ; comprendre la résolution, la stabilité et le coût de l'horodatage. Éviter `gettimeofday` (non monotone, peut reculer) et les appels système dans le hot path.
3. **Un échantillonnage honnête** : gérer la *coordinated omission* (Module 1), enregistrer les latences des événements manqués ou retardés, ne pas mesurer uniquement les événements traités à temps.
4. **Une répétition et une randomisation** : alterner les variantes (A/B/B/A) pour éviter les dérives de fréquence/thermique/cache ; plusieurs runs ; intervalles de confiance ou au moins médiane et dispersion.
5. **Un contrôle des facteurs** : affinité, fréquence, turbo, C-states, SMT, IRQ, autres processus, THP, NUMA. Documentez ce qui est contrôlé et ce qui ne l'est pas.
6. **Un impact mesuré** : l'instrumentation elle-même ajoute du coût (horodatage, stockage, syscalls, trace). Mesurez le surcoût sur un banc étalon et désactivez l'instrumentation lourde en production, ou utilisez un échantillonnage léger et des compteurs agrégés.

**Erreurs classiques** :

- **Optimiser une moyenne** : améliorer un chemin moyen en dégradant la queue est souvent une mauvaise affaire.
- **Benchmark contaminé** : compilateur qui supprime du travail, boucle trop courte (warm-up), cache chaud/froid, branche parfaitement prédite, données trop petites.
- **Mesures non comparables** : changer deux paramètres à la fois, fréquence qui varie, charge de fond, version du compilateur/noyau.
- **Observer sans agir** : un profileur qui collecte énormément de données ralentit le système et crée des pics qu'il mesure.
- **Confondre corrélation et causalité** : un `LLC-load-misses` élevé n'est pas la cause ; il faut relier au code et au comportement.

## 9.2 Boîte à outils

### Compteurs matériels et `perf stat`

`perf stat` donne des compteurs agrégés sur un processus ou un système : cycles, instructions, IPC, branches, cache misses, TLB misses, page faults, context switches, migrations, fréquence relative. Sélectionnez les événements selon la question :

```bash
perf stat -e cycles,instructions,branches,branch-misses,\
cache-references,cache-misses,L1-dcache-loads,L1-dcache-load-misses,\
LLC-loads,LLC-load-misses,dTLB-loads,dTLB-load-misses,\
context-switches,cpu-migrations,page-faults \
taskset -c 4 ./app

perf stat -e '{cycles,instructions}:S' ...  # mode système si pertinent
```

**Interprétation** : IPC bas, beaucoup de cache misses et branchements imprévisibles → optimiser les données/le contrôle. Beaucoup de branches prises mal prédites → simplifier les chemins, utiliser des tables, réduire les conditions. Beaucoup de context switches → contention CPU, I/O, scheduling. `page-faults` non nul après le warm-up → allocation paresseuse, `mmap` non pré-touché, THP. `cpu-migrations` → affinité insuffisante. Attention aux événements qui ont un coût de multiplexage quand trop nombreux ; vérifiez `perf stat -v` et le pourcentage de temps mesuré.

### `perf record`/`perf report` et `perf top`

Le profilage par échantillonnage :

```bash
perf record -F 999 -g --call-graph dwarf -- taskset -c 4 ./app
perf report --stdio --percent-limit 1
perf annotate --symbol=hot_function --stdio
perf top -C 4
```

`-F 999` évite les fréquences synchronisées avec des motifs périodiques ; `--call-graph dwarf` donne des piles complètes mais coûte plus cher que `frame-pointer` (compilez avec `-fno-omit-frame-pointer` si acceptable) ou LBR. `perf record` enregistre des échantillons ; les fonctions courtes et rares peuvent être sous-représentées, et les optimisations (`-O2`, inlining) brouillent l'attribution. Pour un hot path, combinez `perf record` avec la lecture du code et les compteurs.

`perf annotate` permet de voir les instructions et les sources (si compilé avec `-g`) ; utile pour repérer une division, un accès mémoire non prévu ou une branche mal prédite. Pour les bibliothèques et le noyau, installez les debug symbols (`debuginfod`, `linux-image-*-dbgsym`).

### `perf c2c` et `perf mem`

`perf c2c` met en évidence les lignes partagées et les accès `HITM` (false sharing). `perf mem record`/`perf mem report` donne les accès mémoire (charges/stores) par adresse et par symbole, utile pour trouver les accès perdus. Ces outils dépendent du CPU et du noyau.

### `ftrace`, `bpftrace`, eBPF, `strace`

- **`ftrace`/`trace-cmd`** : événements noyau (scheduling, IRQ, softirq, syscalls, timer), sans recompilation ; idéal pour comprendre une perturbation.
- **`bpftrace`** : scripts eBPF pour mesurer des latences ciblées (temps passé dans un appel système, entre deux événements, nombre d'invocations), avec un surcoût faible si le script est bien écrit ; nécessite des privilèges et un noyau compatible.
- **`strace`** : liste les appels système ; très utile pour détecter des appels inattendus dans le hot path (allocation, I/O, `mmap`, `futex`), mais très coûteux ; à utiliser avec `-c` (résumé) ou `-f` sur une courte durée, pas en permanence.
- **`ltrace`**, wrappers malloc : pour les appels de bibliothèque et les allocations.
- **`bpftrace`/`perf trace` en production** : limitez la fréquence et la taille des buffers ; préférez les agrégations dans le noyau (histogrammes) plutôt que l'envoi de chaque événement en espace utilisateur.

### Outils de validation et de désassemblage

- `objdump -d`, `perf annotate`, `llvm-mca` (modèle de prédiction de débit sur microarchitecture), Compiler Explorer ; pour vérifier que le code attendu est généré.
- `valgrind`/`cachegrind`, `callgrind` : modes déterministes mais très lents ; utiles pour compter les accès mémoire dans un microbenchmark, pas pour la latence réelle.
- `gdb`, `rr` (record/replay) : reproduction d'un bug ou d'une condition rare. `rr` peut être très utile pour comprendre une race, mais n'est pas un outil de performance.
- `numactl`, `numastat`, `lscpu`, `turbostat`, `cyclictest`, `ethtool -S`, `ss`, `ip -s link`, `sar`, `pidstat`, `mpstat`, `iostat`, `vmstat`, `pressure` : mesure système et réseau.

**Choisir l'outil** : `perf stat` pour un diagnostic macro ; `perf record` pour trouver la fonction chaude ; `perf c2c` pour le partage de cache ; `ftrace`/`bpftrace` pour les événements noyau et les latences ; `strace` pour les appels système ; l'instrumentation applicative pour la latence métier de bout en bout. Aucun outil ne remplace une hypothèse claire et une expérience contrôlée.

## 9.3 Méthode de chasse aux latences

Une démarche efficace, du haut vers le bas :

1. **Définir le symptôme** : latence moyenne, p99, pics sporadiques, dégradation progressive, baisse de débit, perte de messages. Définir une métrique mesurable et un seuil d'acceptation.
2. **Reproduire** : trouver un scénario stable (charge, durée, environnement). Sans reproduction contrôlée, l'analyse devient anecdotique.
3. **Mesurer de bout en bout** : segmenter le chemin en étapes horodatées (arrivée NIC → réveil/poll → parsing → décision → émission → acquittement). Identifier l'étape qui porte la queue. Attention au coût et à la perturbation de chaque horodatage.
4. **Regarder le système** : CPU par cœur, IRQ/softirq, migrations, context switches, fréquence, throttling, température, mémoire/PSI, réseau (pertes, bufferbloat). Un pic applicatif peut venir d'un throttling ou d'une IRQ.
5. **Descendre dans le code** : `perf record`, `perf annotate`, compteurs, code désassemblé. Chercher les accès mémoire, branches, divisions, allocations, verrous, appels système.
6. **Formuler une hypothèse et tester** : une modification à la fois, A/B/A/B, mesure sur plusieurs runs. Si le résultat n'est pas reproductible, ne concluez pas.
7. **Documenter et automatiser** : enregistrer la configuration, la version du code, les paramètres, les métriques et la décision. Ajouter un test de non-régression si possible.

**Cas typiques** :

- **Pics périodiques** : timers, `khugepaged`, `kswapd`, `rcu`, cron, sauvegarde, logrotate, GC, rééquilibrage. Corréler les horodatages avec les logs noyau (`dmesg -T`), `ftrace`, `trace-cmd`.
- **Pics aléatoires** : IRQ réseau, TLB shootdown, page fault, allocation, hyperviseur (steal), throttling thermique, autre tâche sur le cœur. Vérifier l'isolation et les compteurs.
- **Dégradation progressive** : fuite mémoire, fragmentation, baisse de fréquence, saturation d'une file, accumulation de messages non traités, croissance des logs.
- **Queue de latence longue sans CPU saturé** : attente de verrou, I/O, réveil de thread, réseau, GC, ou mesure contaminée par la coordinated omission.

## 9.4 Investigation guidée (exercice de synthèse)

Scénario : un service de traitement de flux signale des pics de latence p99.9 à 2 ms alors que la moyenne est de 40 µs. Le CPU n'est pas à 100 %. Vous disposez de la machine de test, des binaires et des logs. Rédigez un plan d'investigation en 10 étapes maximum, avec les commandes/outils et les hypothèses.

**Plan attendu (exemple)** :

1. Vérifier la définition de la métrique et la présence de coordinated omission ; instrumenter les événements manqués.
2. Capturer 15 minutes de données : latences par étape, CPU par cœur, IRQ/softirq, fréquence, throttling, PSI, réseau (`ethtool -S`, `ip -s link`).
3. Épingler et vérifier l'affinité, SMT, IRQ sur les cœurs critiques ; vérifier `isolcpus`/`nohz_full`.
4. `perf stat` sur le processus : IPC, cache/TLB misses, context switches, migrations, page faults.
5. `perf record` sur les pics (difficile) ou en continu avec une fréquence modérée, puis `perf report/annotate`.
6. `perf c2c` si suspicion de partage ; `perf mem` si accès mémoire.
7. `trace-cmd`/`bpftrace` pour les événements noyau pendant un pic : IRQ, sched_switch, page faults, TLB shootdown, RCU, timer.
8. Corréler les horodatages des pics avec logs applicatifs, `dmesg`, monitoring.
9. Formuler et tester une hypothèse (par exemple THP/khugepaged, IRQ non routée, IRQ storm, mauvaise affinité, verrou, allocation) ; une modification à la fois, répétée.
10. Documenter la cause racine, le correctif, les mesures avant/après et la prévention (test, alerte, configuration).

## 9.5 Vérifiez votre compréhension

1. Pourquoi la moyenne de latence est-elle insuffisante pour un système HFT ?
2. Qu'est-ce que la coordinated omission et comment la corrige-t-on ?
3. Quand utiliser `perf stat` plutôt que `perf record` ?
4. Pourquoi `strace` ne doit-il pas être laissé actif en production sur un chemin critique ?
5. Comment distinguer un pic dû au CPU d'un pic dû à l'attente (I/O, verrou, réseau)?
6. Pourquoi une mesure qui change deux paramètres n'est-elle pas exploitable ?

**Éléments de réponse**

1. Parce que la queue de distribution (p99, p99.9, max) détermine l'expérience et le risque ; une moyenne basse peut cacher des pics coûteux ou des événements manqués.
2. C'est le biais qui consiste à ne mesurer que les événements traités à temps et à ignorer les retards : on sous-estime la queue. On corrige en horodatant l'arrivée prévue et la sortie réelle, en comptant les événements en retard/manqués et en incluant leur latence.
3. Pour un diagnostic macro et des ratios agrégés (IPC, misses, context switches, migrations) sans vouloir l'attribution par fonction ; `perf record` est préférable pour trouver où le temps est passé.
4. Parce que chaque appel système intercepté est ralenti et génère des événements, ce qui dégrade fortement le chemin critique et peut créer les problèmes observés ; on l'utilise ponctuellement, avec un résumé ou sur un banc.
5. En corrélant la latence avec les compteurs : CPU saturé, run queue, context switches, attentes de verrou/futex, I/O (`iowait`, PSI I/O), réseau (pertes, retransmissions, bufferbloat), et le tracing sched/block/net.
6. Parce qu'on ne peut pas attribuer l'effet à l'un ou l'autre paramètre ; il faut modifier une variable à la fois et randomiser l'ordre des essais.

> **À retenir**
> - **Une question, une métrique, une charge représentative** : la queue et la stabilité avant la moyenne.
> - **`perf stat` pour le diagnostic, `perf record` pour le code, `perf c2c` pour le partage, ftrace/bpf pour le noyau** ; l'instrumentation applicative pour le bout en bout.
> - **Reproduire, isoler, modifier une variable, répéter, documenter** ; ne jamais optimiser sur une mesure contaminée.
> - **L'observation coûte** : échantillonnez, agréguez, et mesurez l'impact de vos outils.
