# Module 9 — Mesure, profilage et chasse aux latences

> [← Module 8](09-module-8-coherence.md) · [Index](README.md) · [Module 10 →](11-module-10-architecture.md)

## 📖 Leçon du jour

Tu vas apprendre à **mesurer sans mentir** un système qui continue de tourner. Au programme : poser une question et une métrique avant d'ouvrir un profileur, choisir le bon outil (`perf stat`, `perf record`, `perf c2c`, `ftrace`, `bpftrace`, `strace`), éviter les biais, puis dérouler une méthode de chasse aux latences du symptôme jusqu'à la preuve. À la fin, tu sauras expliquer pourquoi un p99.9 de 2 ms peut se cacher derrière une moyenne de 40 µs — et comment le traquer.

**Durée** : 5 h · **Prérequis** : Modules 1 à 8.

📐 **[Schéma : PMU, perf et méthode de profilage](diagrams/mesure-profiling.svg)**

---

## 📷 L'analogie du prof : le photographe au bord de la piste

Imagine un photographe chargé de chronométrer un sprinteur.

- Le **compteur de foulées** fixé à la ceinture ne ralentit presque pas le coureur et donne un total exact : c'est la **PMU** (les compteurs matériels de `perf stat`). Il dit « 48 foulées, 12 appuis ratés », pas *où* le temps s'est perdu.
- Le **ralenti image par image** montre la pose exacte au moment où le pied touche la piste : c'est l'**échantillonnage** de `perf record`. Mais on ne filme qu'une image de temps en temps : un faux pas de 10 ms peut passer entre deux images, ou être vu dix fois selon l'instant.
- La **caméra fixe à l'arrivée** n'affiche qu'un total : c'est le compteur applicatif naïf. Si elle ne déclenche que pour les coureurs arrivés à l'heure, elle rate précisément les retardataires — c'est la **coordinated omission**.
- Le **micro sur le bord de la piste** enregistre chaque éclat de voix : c'est le **tracing** (`ftrace`, `bpftrace`). Très bavard, il faut savoir le borner.
- Et surtout : le photographe lui-même peut **entrer sur la piste**. Trop de cameras, des flashs partout, et tu ne mesures plus la course, tu mesures un coureur gêné par ton dispositif.

Retiens la leçon : **l'instrumentation observe un système vivant et le modifie un peu**. Le bon outil dépend de la question, et la méthode compte autant que l'outil.

---

## 9.1 Ce qu'on mesure et comment le mesurer

### Commencer par la question, pas par l'outil

Avant d'ouvrir un profileur, écris noir sur blanc ce que tu cherches :

- **Latence** : durée d'un événement de bout en bout (arrivée du paquet → ordre émis), en **distribution** : p50, p99, p99.9, p99.99, max. La **queue** est ce qui compte en HFT : une moyenne excellente avec des pics à 10 ms est un problème.
- **Débit** : événements, messages ou ordres par seconde. Attention aux unités : `pps`, `Mpps`, `Mbps`, ordres/s.
- **Utilisation** : CPU par cœur, cycles, instructions, misses, bande passante mémoire, occupation des files, pauses.
- **Stabilité** : variance, dérive dans le temps, comportement sous charge soutenue, en rafale, à froid ou à chaud, avec ou sans les autres services.
- **Coût** : énergie et consommation si c'est pertinent — rarement prioritaire pour un serveur HFT dédié.

> 💡 **Idée clé** : une latence élevée est un **symptôme**, pas une cause. « Le p99.9 est mauvais » ne dit rien tant que tu n'as pas localisé l'étage, l'instant et le mécanisme.

### Les six piliers d'une mesure fiable

1. **Une charge représentative** : tailles de messages, taux, rafales, mix d'ordres, positions, périodes calmes et stress. Un benchmark synthétique qui ne reproduit que le cas moyen ne révèle pas les pics.
2. **Une horloge adaptée** : `clock_gettime(CLOCK_MONOTONIC_RAW)` ou le TSC validé pour les durées fines. Comprends la résolution, la stabilité et le coût de l'horodatage. Évite `gettimeofday` (non monotone, il peut reculer) et les appels système dans le hot path.
3. **Un échantillonnage honnête** : gère la **coordinated omission** et enregistre la latence des événements manqués ou retardés, pas seulement celle des événements traités à temps.
4. **Répétition et randomisation** : alterne les variantes **A/B/B/A** pour éviter les dérives de fréquence, de température et de cache ; fais plusieurs runs ; rapporte médiane et dispersion, ou un intervalle bootstrap.
5. **Contrôle des facteurs** : affinité, fréquence, turbo, C-states, SMT, IRQ, autres processus, THP, NUMA. Documente ce qui est contrôlé et ce qui ne l'est pas.
6. **Impact mesuré** : l'instrumentation coûte (horodatage, stockage, syscalls, traces). Mesure son surcoût sur un banc étalon ; en production, reste sur un échantillonnage léger et des compteurs agrégés.

### Un plan de mesure ressemble à un protocole expérimental

Formule une **hypothèse quantitative** : « remplacer la recherche linéaire par une table de hachage doit réduire le p99 de 40 µs à 10 µs sur la charge nominale ». Puis définis :

| Élément du protocole | Question à trancher |
|---|---|
| Unité expérimentale | un événement de bout en bout ? une requête ? une rafale ? |
| Grandeur mesurée | latence corrigée de la coordinated omission, débit, misses… |
| Population | quelle proportion de la journée ou de la charge ? |
| Procédure | nombre de runs, ordre, durée, échauffement |
| Critère de décision | quel écart est significatif, avec quelle variabilité ? |

Trois pièges de protocole reviennent sans cesse :

- **Mélanger des régimes** : une moyenne sur la journée mélange les heures calmes et les ouvertures de marché. Segmente par régime de charge ou de volatilité, ou mesure sur une charge synthétique qui reproduit chaque régime.
- **Conclure sur deux runs** : si A donne un p99 de 12 µs et B 10 µs, alors que la variabilité inter-runs du même binaire est de ±4 µs, **la différence n'est pas démontrée**. Répète au moins cinq fois, alterne A/B/B/A et rapporte la médiane et l'étendue.
- **Changer deux facteurs à la fois** : si tu modifies le compilateur, la taille des buffers et le nombre de threads ensemble, aucune amélioration n'est attribuable à un levier. Tu peux seulement dire que « la combinaison change le résultat » — insuffisant pour guider la suite.

> ⚠️ **Piège de la moyenne** : un pic de 2 ms toutes les 10 secondes pèse très peu dans la moyenne, mais domine le p99.9. Calcule toujours sur des fenêtres glissantes et garde le nombre d'événements par fenêtre.

### Les erreurs classiques

| Erreur | Ce qu'elle produit |
|---|---|
| Optimiser une moyenne | on améliore le chemin moyen en dégradant la queue |
| Benchmark contaminé | compilateur qui supprime du travail, boucle trop courte, cache chaud, branche parfaitement prédite, données trop petites |
| Mesures non comparables | deux paramètres changés, fréquence variable, charge de fond, autre version de compilateur ou de noyau |
| Observer sans agir | le profileur ralentit le système et crée les pics qu'il mesure |
| Confondre corrélation et causalité | un `LLC-load-misses` élevé n'est pas la cause tant qu'il n'est pas relié au code et à une expérience |

---

## 9.2 Boîte à outils

```mermaid
flowchart LR
    Q["Quelle question ?"] --> S["Compteurs agrégés<br/>IPC, misses, switches"]
    Q --> F["Où passe le temps ?<br/>fonction chaude"]
    Q --> P["Qui partage une ligne ?<br/>cohérence de caches"]
    Q --> K["Quel événement noyau<br/>a précédé le pic ?"]
    Q --> A["Quelle latence métier<br/>de bout en bout ?"]
    S --> T1["perf stat et topdown"]
    F --> T2["perf record, report, annotate"]
    P --> T3["perf c2c, perf mem"]
    K --> T4["ftrace, trace-cmd, bpftrace"]
    A --> T5["horodatage applicatif,<br/>histogrammes, eBPF"]
    style Q fill:#e8f1fb,stroke:#1d4ed8
    style S fill:#e8f7f1,stroke:#047857
    style F fill:#fff7e8,stroke:#9a5b06
    style P fill:#fdecec,stroke:#b91c1c
    style K fill:#f3e8ff,stroke:#6b21a8
    style A fill:#e8f7f1,stroke:#047857
    style T1 fill:#e8f7f1,stroke:#047857
    style T2 fill:#fff7e8,stroke:#9a5b06
    style T3 fill:#fdecec,stroke:#b91c1c
    style T4 fill:#f3e8ff,stroke:#6b21a8
    style T5 fill:#e8f1fb,stroke:#1d4ed8
```

### `perf stat` : les compteurs matériels

`perf stat` agrège des compteurs sur un processus ou le système : cycles, instructions, IPC, branches, cache misses, TLB misses, page faults, context switches, migrations, fréquence relative.

> 🛠️ **Commande — diagnostic macro**
> ```bash
> perf stat -e cycles,instructions,branches,branch-misses,\
> cache-references,cache-misses,L1-dcache-loads,L1-dcache-load-misses,\
> LLC-loads,LLC-load-misses,dTLB-loads,dTLB-load-misses,\
> context-switches,cpu-migrations,page-faults \
> taskset -c 4 ./app
>
> perf stat -e '{cycles,instructions}:S' ...   # mode système si pertinent
> ```

**Lecture** :

- **IPC bas**, beaucoup de cache misses, branches imprévisibles → optimise les données et le contrôle.
- **Beaucoup de branches mal prédites** → simplifie les chemins, utilise des tables, réduis les conditions.
- **Beaucoup de context switches** → contention CPU, I/O, ordonnancement.
- **`page-faults` non nul après l'échauffement** → allocation paresseuse, `mmap` non pré-touché, THP.
- **`cpu-migrations`** → affinité insuffisante.

> ⚠️ **Multiplexage et skid** : un CPU n'expose que **4 à 8 compteurs matériels programmables** simultanément selon l'architecture. Demande-tu plus d'événements que de compteurs ? Le noyau et le matériel les font tourner par tranches et extrapolent. `perf stat` affiche alors `N events not counted` ou un temps actif inférieur à 100 % : tes valeurs deviennent des estimations, surtout pour les événements rares. Préfère peu d'événements bien choisis, ou regroupe ceux qui doivent être corrélés dans un même groupe `{...}`. Vérifie toujours avec `perf stat -v`.

Autre subtilité : le **skid**. Un échantillon d'événement matériel est attribué à l'instruction qui suit de quelques instructions celle qui a réellement provoqué l'événement, car l'interruption arrive avec un délai. Avec `perf record`, les adresses chaudes peuvent être décalées ; confirme la source exacte avec `perf annotate`. Les mécanismes **PEBS** (Intel) et **IBS** (AMD) réduisent cette imprécision en enregistrant l'état au moment de l'événement, mais ils ne sont pas toujours disponibles en machine virtuelle. Enfin, les événements génériques (`cycles`, `instructions`, `cache-misses`) peuvent changer de définition selon la génération de CPU ; les événements natifs (`perf list`) sont plus précis mais non portables. Documente toujours le nom exact des événements, la version de `perf` et le modèle de CPU.

### `perf record`, `perf report`, `perf top` : l'échantillonnage

> 🛠️ **Commande — profilage par échantillonnage**
> ```bash
> perf record -F 999 -g --call-graph dwarf -- taskset -c 4 ./app
> perf report --stdio --percent-limit 1
> perf annotate --symbol=hot_function --stdio
> perf top -C 4
> ```

- `-F 999` : échantillonne à 999 Hz plutôt qu'à une fréquence ronde, pour éviter de se synchroniser avec des motifs périodiques.
- `--call-graph dwarf` : piles complètes, au prix d'un volume et d'un coût plus élevés. `fp` (frame pointer, à compiler avec `-fno-omit-frame-pointer`) est plus léger ; `lbr` (Last Branch Record) utilise un petit buffer matériel récent, très léger mais de profondeur limitée.
- `perf annotate` : vue instructions et sources (si compilé avec `-g`) pour repérer une division, un accès mémoire imprévu, une branche mal prédite.
- `perf report --sort=symbol` ou `--sort=dso` pour changer l'agrégation ; `perf script` pour exporter les échantillons vers un tableur.

**Combien échantillonne-t-on vraiment ?** À 999 Hz sur un processus qui traite 100 000 événements par seconde, chaque événement a environ **1 %** de chance d'être échantillonné (une image toutes les ~1 ms pour 100 événements). Une fonction qui occupe 5 % du temps sera vue environ **50 fois par seconde** : assez pour un profil, mais une fonction qui ne s'exécute que pendant une rafale de 10 ms peut être manquée ou surreprésentée selon la phase. Monter à 10 000 Hz capture davantage de pics mais multiplie le coût des échantillons, des piles et des écritures — surtout avec `--call-graph dwarf`. Commence par `perf record -g -F 999`, puis cible une fonction ou une fenêtre avec `--start`/`--stop`, `perf probe` ou des tracepoints.

> 💡 **Idée clé** : `perf record` échantillonne. Les fonctions courtes et rares sont sous-représentées, et les optimisations (`-O2`, inlining) brouillent l'attribution. Pour un hot path, croise toujours le profil avec la lecture du code et les compteurs. Vérifie aussi dans `perf report` que le pourcentage de symboles inconnus n'est pas trop élevé : installe les symboles de débogage (`debuginfod`, `linux-image-*-dbgsym`) pour les bibliothèques et le noyau.

### `--topdown` et `perf sched` : orienter avant de plonger

- **Top-down** (`perf stat --topdown`) : classe les cycles en **travail utile**, **mauvaise spéculation**, **front-end** et **back-end/mémoire**. C'est une boussole : elle dit dans quelle grande famille chercher (branches, front-end, mémoire) avant de descendre dans le code avec `perf record`.
- **`perf sched`** : regarde l'**ordonnanceur** plutôt que le code. `perf sched record -- sleep 10` puis `perf sched latency` et `perf sched timehist` montrent les attentes sur la runqueue, les réveils, les migrations et les context switches. Indispensable quand la queue de latence vient d'un **réveil** ou d'une **attente de CPU** — le cas typique d'un consommateur qui dort au lieu de poller.

> 🛠️ **Commande — top-down et ordonnanceur**
> ```bash
> perf stat --topdown -a -- sleep 5
> perf sched record -o /tmp/sched.data -- sleep 10
> perf sched latency -i /tmp/sched.data
> perf sched timehist -i /tmp/sched.data | head -40
> ```

**Lecture** : un front-end bound élevé oriente vers le code, les branches ou les I-cache misses ; un back-end/mémoire élevé vers les données, les caches et la DRAM ; `perf sched` montre si le thread a **attendu** avant d'exécuter. Dans les deux cas, confirme l'hypothèse par une expérience à une seule variable.

### `perf c2c` et `perf mem`

- `perf c2c` met en évidence les lignes partagées et les accès **HITM** (false sharing).
- `perf mem record` / `perf mem report` donnent les accès mémoire (charges et stores) par adresse et par symbole.

Ces deux outils dépendent du CPU et du noyau ; leur lecture prolonge directement le module 8.

### `ftrace`, `bpftrace`, eBPF, `strace`

| Outil | Ce qu'il montre | Coût et précaution |
|---|---|---|
| `ftrace` / `trace-cmd` | événements noyau : ordonnancement, IRQ, softirq, syscalls, timers, sans recompilation | léger si peu d'événements ; buffers circulaires par cœur et conversion texte volumineuses ; limite la durée, filtre par PID ou CPU |
| `bpftrace` | scripts eBPF pour des latences ciblées : temps dans un syscall, entre deux événements, nombre d'invocations | surcoût faible si bien écrit ; privilèges et noyau compatible requis ; agrège dans le noyau (histogrammes, compteurs) |
| `strace` | liste les appels système | **très coûteux** : chaque syscall arrête le processus ; utilise `-c` pour un résumé ou `-f` sur une courte durée, jamais en permanence |
| `ltrace`, wrappers `malloc` | appels de bibliothèque, allocations | utiles ponctuellement, surcoût important |

**Pourquoi `strace` coûte cher** : chaque appel système intercepté est stoppé (`ptrace`), ses arguments et son résultat sont copiés vers le traceur, puis le processus reprend. Un millier d'appels par seconde peut suffire à dégrader un service, et le profil est biaisé vers les syscalls observés. Il reste irremplaçable pour découvrir *quels* appels système un code fait, avec `strace -c` ou `-e trace=...` pour filtrer.

**Pourquoi `bpftrace` demande de la retenue** : le programme eBPF tourne dans le noyau et n'agrandit pas le chemin si l'agrégation se fait dans une map (histogramme, compteur). Mais chaque événement attaché a un coût : une sonde sur une fonction très chaude comme `sched_switch` ou une fonction appelée 100 000 fois par seconde peut introduire des microsecondes. Préfère les **tracepoints stables** aux kprobes sur des fonctions internes, qui peuvent changer entre versions de noyau.

**Pourquoi `ftrace` demande un périmètre** : très léger quand on active peu d'événements, mais le buffer circulaire par cœur et la conversion en texte peuvent produire des volumes importants. En production, collecte des **agrégats** (histogrammes, compteurs) plutôt que des traces brutes, et compare la latence avec et sans instrumentation pour vérifier que le biais reste acceptable.

### Valider ce que tu crois avoir compilé

- `objdump -d`, `perf annotate`, `llvm-mca`, Compiler Explorer : vérifier que le code attendu est bien généré.
- `valgrind` / `cachegrind` / `callgrind` : modes déterministes mais très lents ; utiles pour compter des accès dans un microbenchmark, pas pour la latence réelle.
- `gdb`, `rr` (record/replay) : reproduire un bug ou une condition rare ; `rr` n'est pas un outil de performance.
- `numactl`, `numastat`, `lscpu`, `turbostat`, `cyclictest`, `ethtool -S`, `ss`, `ip -s link`, `sar`, `pidstat`, `mpstat`, `iostat`, `vmstat`, `pressure` : mesure système et réseau.

> ✅ **À retenir** : `perf stat` pour le diagnostic macro, `perf record` pour trouver la fonction chaude, `perf c2c` pour le partage de cache, `ftrace`/`bpftrace` pour le noyau et les latences, `strace` pour les appels système, l'instrumentation applicative pour la latence métier. **Aucun outil ne remplace une hypothèse claire et une expérience contrôlée.**

---

## 9.3 Méthode de chasse aux latences

```mermaid
flowchart TD
    A["1. Définir le symptôme<br/>métrique et seuil"] --> B["2. Reproduire<br/>scénario stable"]
    B --> C["3. Mesurer de bout en bout<br/>segmenter et horodater"]
    C --> D["4. Regarder le système<br/>CPU, IRQ, fréquence, réseau"]
    D --> E["5. Descendre dans le code<br/>perf record, annotate"]
    E --> F["6. Hypothèse et test<br/>une variable à la fois"]
    F --> G["7. Documenter et automatiser<br/>configuration, test de non-régression"]
    G -.->|"le pic persiste"| C
    style A fill:#e8f1fb,stroke:#1d4ed8
    style B fill:#e8f7f1,stroke:#047857
    style C fill:#fff7e8,stroke:#9a5b06
    style D fill:#fdecec,stroke:#b91c1c
    style E fill:#f3e8ff,stroke:#6b21a8
    style F fill:#e8f7f1,stroke:#047857
    style G fill:#e8f1fb,stroke:#1d4ed8
```

### Les sept étapes, du haut vers le bas

1. **Définir le symptôme** : latence moyenne, p99, pics sporadiques, dégradation progressive, baisse de débit, perte de messages. Fixe une métrique mesurable et un seuil d'acceptation.
2. **Reproduire** : trouve un scénario stable (charge, durée, environnement). Sans reproduction contrôlée, l'analyse devient anecdotique.
3. **Mesurer de bout en bout** : segmente le chemin en étapes horodatées (arrivée NIC → réveil/poll → parsing → décision → émission → acquittement). Identifie l'étape qui porte la queue, sans oublier le coût de chaque horodatage.
4. **Regarder le système** : CPU par cœur, IRQ/softirq, migrations, context switches, fréquence, throttling, température, mémoire/PSI, réseau (pertes, bufferbloat). Un pic applicatif peut venir d'un throttling ou d'une IRQ.
5. **Descendre dans le code** : `perf record`, `perf annotate`, compteurs, désassemblage. Cherche les accès mémoire, branches, divisions, allocations, verrous, appels système.
6. **Formuler une hypothèse et tester** : une modification à la fois, A/B/A/B, mesure sur plusieurs runs. Si le résultat n'est pas reproductible, ne conclus pas.
7. **Documenter et automatiser** : enregistre la configuration, la version du code, les paramètres, les métriques et la décision. Ajoute un test de non-régression si possible.

### Exemple chiffré : segmenter, sinon le pic s'évapore

Un service signale un **p99.9 de 2 ms** alors que la **moyenne est de 40 µs** et que le CPU n'est pas saturé.

- Si tu horodates uniquement l'entrée et la sortie du parseur, **l'attente dans la file réseau** et la **latence de réveil** sont invisibles. Le p99.9 mesuré peut sembler bon alors que l'expérience est mauvaise — ou, à l'inverse, le pic de 2 ms peut venir entièrement de l'attente avant l'entrée dans le parseur.
- En segmentant avec des horodatages peu coûteux (arrivée dans le buffer RX, début et fin de parsing, décision, émission), on localise l'étage fautif. Si la queue est dans **l'attente** : profondeur de file, débit d'arrivée, réveils, context switches. Dans le **parsing** : cache/TLB misses et code. Dans **l'émission** : syscalls, verrous, NIC.
- Un compteur agrégé seul ne prouve pas la causalité : il faut montrer que le pic de latence **coïncide** avec une hausse du compteur ou un événement de trace sur la même fenêtre. Pour établir la causalité, change **une seule chose** (précharger le buffer, déplacer l'IRQ) et vérifie que le pic disparaît **et** que le compteur associé baisse. Si les deux bougent mais que le pic persiste, l'hypothèse est incomplète.

### Les quatre signatures typiques

| Signature | Causes fréquentes | Comment confirmer |
|---|---|---|
| **Pics périodiques** | timers, `khugepaged`, `kswapd`, `rcu`, cron, sauvegarde, logrotate, GC, rééquilibrage | corréler les horodatages avec `dmesg -T`, `ftrace`, `trace-cmd` |
| **Pics aléatoires** | IRQ réseau, TLB shootdown, page fault, allocation, hyperviseur (*steal*), throttling thermique, autre tâche sur le cœur | vérifier l'isolation et les compteurs, regarder `turbostat`, `/proc/interrupts` |
| **Dégradation progressive** | fuite mémoire, fragmentation, baisse de fréquence, file qui se remplit, messages non traités qui s'accumulent, logs qui grossissent | suivre les tendances, la mémoire, la fréquence, la profondeur de file |
| **Queue longue sans CPU saturé** | attente de verrou, I/O, réveil de thread, réseau, GC, ou coordinated omission | tracing sched/block/net, attentes de verrou, corriger la métrique |

---

## 9.4 Investigation guidée : un système qui « a des pics »

**Scénario** : un service de traitement de flux signale des pics de latence **p99.9 à 2 ms** pour une **moyenne de 40 µs**, alors que le CPU n'est pas à 100 %. Tu disposes de la machine de test, des binaires et des logs. Rédige un plan d'investigation en **10 étapes maximum**, avec commandes et hypothèses.

### Plan attendu (exemple à adapter)

1. **Vérifier la métrique** : définition exacte, fenêtres, présence de coordinated omission ; instrumenter les événements manqués.
2. **Capturer 15 minutes de données** : latences par étape, CPU par cœur, IRQ/softirq, fréquence, throttling, PSI, réseau.
3. **Vérifier l'isolation** : affinité, SMT, IRQ sur les cœurs critiques, `isolcpus`/`nohz_full`.
4. **`perf stat`** sur le processus : IPC, cache/TLB misses, context switches, migrations, page faults.
5. **`perf record`** sur les pics (difficile) ou en continu à fréquence modérée, puis `perf report` / `annotate`.
6. **`perf c2c`** si suspicion de partage, **`perf mem`** si suspicion d'accès mémoire.
7. **`trace-cmd` / `bpftrace`** pendant un pic : IRQ, `sched_switch`, page faults, TLB shootdown, RCU, timer.
8. **Corréler** les horodatages des pics avec les logs applicatifs, `dmesg` et le monitoring.
9. **Formuler et tester une hypothèse** (THP/khugepaged, IRQ mal routée, IRQ storm, mauvaise affinité, verrou, allocation) : une modification à la fois, répétée.
10. **Documenter** la cause racine, le correctif, les mesures avant/après et la prévention (test, alerte, configuration).

> 🛠️ **Commandes utiles pour la capture**
> ```bash
> # Système et réseau pendant la fenêtre
> mpstat -P ALL 1
> pidstat -wt -p <pid> 1
> cat /proc/interrupts ; cat /proc/softirqs
> turbostat --interval 1 --quiet
> ethtool -S <if> ; ip -s link
> cat /proc/pressure/cpu
> dmesg -T | tail -n 50
>
> # Profilage ciblé, faible coût d'abord
> perf stat -e cycles,instructions,cache-misses,LLC-load-misses,dTLB-load-misses,\
> context-switches,cpu-migrations,page-faults -p <pid> -- sleep 30
> perf record -F 999 -g --call-graph dwarf -p <pid> -- sleep 10
> perf report --stdio --percent-limit 1
> ```

**Lecture pas à pas** :

- `mpstat -P ALL 1` et `pidstat -wt` montrent **quel cœur** travaille et si les threads **migrent** ou attendent.
- `/proc/interrupts` en **delta** révèle une IRQ qui tombe sur le cœur critique ; `/proc/softirqs` fait de même pour les tâches différées.
- `turbostat` relie un pic à une **baisse de fréquence** ou à un throttling.
- `perf stat -p <pid> -- sleep 30` agrège sans attribuer : c'est le diagnostic macro. `perf record` sur 10 s seulement limite la perturbation ; `perf report` dit ensuite **quelle fonction** porte l'échantillon.
- `dmesg -T` et le monitoring datent les événements pour la corrélation temporelle — pense à vérifier que toutes les sources partagent la **même base de temps**.

---

## 9.5 Atelier pratique — préparer un binaire pour `perf`

**Objectif** : obtenir un profil lisible avec `perf record` / `perf report`, et voir la différence entre une **moyenne** et un **profil d'échantillonnage**. Le programme effectue des accès aléatoires dans un tableau de **256 MiB**, très au-delà des caches.

### Le programme

```c
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    size_t n = 256UL << 20;
    unsigned char *p = malloc(n);
    if (!p) { perror("malloc"); return 1; }
    for (size_t i = 0; i < n; i += 4096) p[i] = (unsigned char)(i >> 12);

    uint64_t x = 1, acc = 0;
    for (uint64_t i = 0; i < 50000000ULL; i++) {
        x = x * 6364136223846793005ULL + 1;
        acc += p[(x >> 20) & (n - 1)];
    }
    printf("checksum=%llu\n", (unsigned long long)acc);
    return 0;
}
```

### Compilation et mesures

> 🛠️ **Commande — atelier `perf`**
> ```bash
> cat > /tmp/cache_thrash.c <<'EOF'
> ... (coller le programme ci-dessus) ...
> EOF
>
> gcc -O2 -g -fno-omit-frame-pointer -Wall -Wextra \
>   -o /tmp/cache_thrash /tmp/cache_thrash.c
> taskset -c 2 /tmp/cache_thrash
>
> perf stat -e cycles,instructions,cache-references,cache-misses,\
> LLC-loads,LLC-load-misses,branches,branch-misses \
>   taskset -c 2 /tmp/cache_thrash
>
> perf record -F 999 -g --call-graph dwarf -o /tmp/perf.data -- \
>   taskset -c 2 /tmp/cache_thrash
> perf report -i /tmp/perf.data --stdio --no-children --percent-limit 1
> perf annotate -i /tmp/perf.data --stdio --symbol=main
> ```

### Lecture pas à pas

1. **`malloc(n)` puis la boucle `i += 4096`** touche une page sur 4 Kio : toutes les pages sont résidentes avant la mesure, ce qui évite de mesurer des défauts de page au milieu du profil.
2. **La boucle de 50 000 000 d'itérations** génère un index pseudo-aléatoire `(x >> 20) & (n - 1)` puis fait `acc += p[...]`. C'est un **accès dépendant** : chaque nouvelle adresse dépend de `x`, donc le prefetch et l'exécution hors ordre ont peu de prises. Le temps est dominé par les accès mémoire et les misses de cache.
3. **`gcc -O2 -g -fno-omit-frame-pointer`** garde les symboles (`-g`), les frame pointers (utiles pour `fp` et les piles) et une optimisation réaliste (`-O2`). Vérifie que le compilateur n'a pas supprimé la boucle : le `checksum` imprimé sert de garde-fou.
4. **`taskset -c 2`** épingle le processus sur le cœur 2 pour éliminer les migrations et stabiliser le cache.
5. **`perf stat`** répond à « combien ? » : on attend un **taux de misses LLC élevé** (accès aléatoires sur 256 Mio) et un IPC faible. Note les compteurs comme *baseline*.
6. **`perf record -F 999 -g`** échantillonne à 999 Hz et enregistre les piles dans `/tmp/perf.data`.
7. **`perf report --no-children --percent-limit 1`** répond à « où ? » : les échantillons doivent se concentrer sur l'accès `acc += p[...]` et ses alentours (chargement dépendant de `x`).
8. **`perf annotate --symbol=main`** descend au niveau instruction pour confirmer l'instruction chaude — indispensable à cause du **skid**.

### Expérience de validation

Remplace l'index aléatoire par un **parcours séquentiel** (`p[i & (n - 1)]`) et compare `perf stat` :

- les **miss LLC** et la **durée** changent ;
- cela valide que le symptôme vient bien du **motif d'accès**, pas du hasard ou d'un bruit de fond.

Essaie aussi `perf report --sort=symbol` (chercher une fonction), `--sort=dso` (chercher une bibliothèque), et `perf script` pour exporter les échantillons vers un tableur.

> ⚠️ **Ne conclus pas trop vite** : un tableau de 256 Mio dépasse les caches, mais la machine de test peut avoir un LLC partagé par plusieurs cœurs, d'autres charges, ou des THP actives qui changent le profil. Note la configuration (`lscpu`, THP, gouvernance, charge) avec les résultats.

---

## 9.6 Les pièges du module 9

| Piège | Ce qui se passe réellement | Parade |
|---|---|---|
| **Perturbation de l'instrumentation** | horodatage, `strace`, pile `dwarf` à haute fréquence : la mesure crée les pics qu'elle observe | mesurer le surcoût avec/sans outil ; échantillonner à fréquence modérée ; agréger dans le noyau |
| **Échantillonnage trop grossier** | une fonction rare ou brève (rafale de 10 ms) est manquée ou surreprésentée | augmenter `-F` avec prudence ; cibler avec `--start`/`--stop`, `perf probe`, tracepoints |
| **Biais de sélection** | seules les requêtes terminées sont comptées ; coordinated omission | horodater l'arrivée prévue et la sortie réelle, inclure les événements en retard ou manqués |
| **Biais de benchmark** | cache chaud/froid, warm-up, compilateur qui optimise, données trop petites, boucle fermée | charge représentative, variantes A/B/B/A, plusieurs runs, vérifier le code généré |
| **Dérive des horloges** | `gettimeofday` peut reculer ; TSC non validé ; NTP qui ajuste ; trace et application sur des bases différentes | `CLOCK_MONOTONIC_RAW` ou TSC invariant validé ; même base de temps pour toutes les sources ; documenter la précision |
| **Multiplexage** | plus d'événements que de compteurs : valeurs extrapolées | peu d'événements, groupes `{...}`, vérifier `perf stat -v` |
| **Skid** | l'échantillon est attribué quelques instructions après la cause | `perf annotate`, PEBS/IBS quand disponible |
| **Corrélation ≠ causalité** | `LLC-load-misses` monte en même temps que la latence, sans preuve | expérience à une seule variable : le pic et le compteur doivent réagir ensemble |
| **Moyenne sur fenêtre trop longue** | un pic rare disparaît dans la moyenne | fenêtres glissantes, histogrammes, nombre d'événements par fenêtre |

> ⚠️ **Le piège de la coordination des horloges** : dans une investigation multi-sources (latence applicative, trace noyau, compteurs NIC, monitoring), tu compares des événements à la microseconde près. Vérifie que l'horloge est **monotone**, **stable**, que le TSC est **invariant** et synchronisé entre cœurs (ou utilise `CLOCK_MONOTONIC_RAW` partout), et que NTP/PTP ne fait pas de **saut** pendant la mesure. Un décalage d'une milliseconde entre deux journaux peut faire croire à une cause qui n'existe pas. Documente toujours la précision et la source de temps.

---

## 🧠 Vérifie ta compréhension

1. Pourquoi la moyenne de latence est-elle insuffisante pour un système HFT ?
<details><summary>Voir la réponse</summary>

Parce que la **queue de distribution** (p99, p99.9, max) détermine l'expérience et le risque. Une moyenne basse peut cacher des pics coûteux ou des événements manqués. Un système avec une moyenne de 20 µs et un p99.9 de 5 ms n'est pas déterministe.
</details>

2. Qu'est-ce que la coordinated omission et comment la corrige-t-on ?
<details><summary>Voir la réponse</summary>

C'est le biais qui consiste à ne mesurer que les événements traités à temps et à ignorer les retards : on sous-estime la queue. On corrige en horodatant l'**arrivée prévue** et la **sortie réelle**, en comptant les événements en retard ou manqués et en incluant leur latence dans la distribution.
</details>

3. Quand utiliser `perf stat` plutôt que `perf record` ?
<details><summary>Voir la réponse</summary>

`perf stat` pour un **diagnostic macro** et des ratios agrégés (IPC, cache/TLB misses, context switches, migrations, page faults) sans vouloir l'attribution par fonction. `perf record` est préférable pour **trouver où le temps est passé**, fonction par fonction, puis `perf annotate` pour l'instruction.
</details>

4. Pourquoi `strace` ne doit-il pas être laissé actif en production sur un chemin critique ?
<details><summary>Voir la réponse</summary>

Parce que chaque appel système intercepté est ralenti et génère des événements (`ptrace`), ce qui dégrade fortement le chemin critique et peut créer les problèmes observés. On l'utilise ponctuellement, avec `-c` (résumé) ou sur un banc de test.
</details>

5. Comment distinguer un pic dû au CPU d'un pic dû à l'attente (I/O, verrou, réseau) ?
<details><summary>Voir la réponse</summary>

En corrélant la latence avec les compteurs : CPU saturé, run queue, context switches ; attentes de verrou/futex ; I/O (`iowait`, PSI I/O) ; réseau (pertes, retransmissions, bufferbloat) ; et le tracing des événements `sched`, `block` et `net` sur la même fenêtre temporelle.
</details>

6. Pourquoi une mesure qui change deux paramètres n'est-elle pas exploitable ?
<details><summary>Voir la réponse</summary>

Parce qu'on ne peut pas attribuer l'effet à l'un ou l'autre paramètre. Il faut modifier **une variable à la fois**, randomiser l'ordre des essais (A/B/B/A), répéter plusieurs fois et rapporter la dispersion.
</details>

---

## ✅ Synthèse

- [x] Je pose une **question**, une **métrique** et une **charge représentative** avant de mesurer.
- [x] Je regarde la **queue** et la stabilité avant la moyenne, et je pense à la coordinated omission.
- [x] Je choisis l'outil selon la question : `perf stat` pour le macro, `perf record` pour le code, `perf c2c`/`perf mem` pour la mémoire, `ftrace`/`bpftrace` pour le noyau, `strace` avec parcimonie, l'instrumentation applicative pour le bout en bout.
- [x] Je vérifie le **multiplexage** (`perf stat -v`) et le **skid** (`perf annotate`, PEBS/IBS).
- [x] Je mesure l'**impact de mon instrumentation** et je borne toujours durée, fréquence et volume.
- [x] Je suis la méthode : symptôme → reproduction → mesure segmentée → système → code → hypothèse testée → documentation.
- [x] Je maîtrise les pièges : échantillonnage, biais, horloges, corrélation, warm-up, une variable à la fois.
- [x] Je réalise l'atelier `cache_thrash` et je sais comparer accès aléatoire et séquentiel avec `perf stat`.

> ✅ **À retenir**
> - **Une question, une métrique, une charge représentative** : la queue et la stabilité avant la moyenne.
> - **`perf stat` pour le diagnostic, `perf record` pour le code, `perf c2c` pour le partage, `ftrace`/`bpftrace` pour le noyau** ; l'instrumentation applicative pour le bout en bout.
> - **Reproduire, isoler, modifier une variable, répéter, documenter** ; ne jamais optimiser sur une mesure contaminée.
> - **L'observation coûte** : échantillonne, agrège, mesure l'impact de tes outils et vérifie tes horloges.

> [← Module 8](09-module-8-coherence.md) · [Index](README.md) · [Module 10 →](11-module-10-architecture.md)
