# Module 9 : Mesure, profilage et chasse aux latences

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Mesurer un système, c'est observer un système qui continue de fonctionner : l'instrumentation consomme des cycles, remplit les caches, prend parfois des verrous et déclenche des interruptions. Les outils se complètent : le **comptage** par compteurs matériels (PMU) donne des totaux précis avec peu de perturbation, tandis que l'**échantillonnage** et le **tracing** reconstituent où et quand le temps passe. Un chiffre isolé ne prouve rien : la valeur d'une mesure vient de la question posée, de la charge représentative, de la méthode et de la documentation. Ce chapitre donne les métriques, la boîte à outils, la démarche de chasse aux latences et les pièges classiques.

## 2. L'intuition

> **À retenir** : la question précède l'outil ; compteurs pour les totaux, échantillonnage et traces pour la chronologie ; la distribution et la queue priment sur la moyenne ; toute mesure doit documenter charge, horloge, fréquence, warm-up, nombre d'échantillons et impact de l'instrumentation ; et une cause n'est établie que par une expérience contrôlée qui reproduit et fait disparaître le symptôme.

## 3. La construction mentale

![PMU, compteurs, traces et histogrammes](assets/diagrams/mesure-profiling.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **10.1 Ce qu'on mesure et les biais**
- **10.2 Boîte à outils : choisir la bonne sonde**
- **10.3 Méthode de chasse aux latences**
- **10.4 Atelier, investigation guidée et pièges**

## 4. Le mécanisme réel

### 10.1 Ce qu'on mesure et les biais

Quatre familles de métriques reviennent : la **latence** d'un événement de bout en bout en distribution (p50, p99, p99.9, p99.99, max), le **débit** (messages/s, ordres/s, Mpps), l'**utilisation** (cycles, instructions, misses, bande passante, files) et la **stabilité** (variance, dérive, comportement en rafale, à froid et à chaud). En HFT, la queue décide : une moyenne de 40 µs avec des pics à 2 ms est un problème, pas un bon résultat. Segmentez par régime de charge (calme, nominal, rafale, ouverture) car une moyenne sur la journée mélange des populations non comparables.

Une mesure fiable repose sur une charge représentative (tailles de messages, taux, rafales, mix d'ordres), une **horloge adaptée** (`clock_gettime(CLOCK_MONOTONIC_RAW)` ou TSC validé, jamais `gettimeofday` dans le hot path), un **échantillonnage honnête** qui corrige la **coordinated omission**, une **répétition** avec alternance A/B/B/A, et un **contrôle des facteurs** : affinité, fréquence, turbo, C-states, SMT, IRQ, autres processus, THP, NUMA. Documentez ce qui est contrôlé et ce qui ne l'est pas. Mesurez aussi l'**impact** de l'instrumentation : un horodatage par événement ajoute quelques dizaines de cycles ; un log synchrone, un appel système ou une écriture disque par événement peut coûter plus cher que l'événement lui-même et déplacer la queue que vous cherchez à observer.

Le **coordinated omission** mérite un rappel : un générateur qui attend la réponse avant d'envoyer l'événement suivant omet les événements qui auraient dû arriver pendant une pause. Exemple : une requête toutes les 100 µs pendant 10 s, soit 100 000 requêtes ; une pause de 10 ms fait manquer 100 échéances. Le générateur naïf n'enregistre qu'une latence de 10 ms et laisse croire que le p99.9 est bas ; une mesure en boucle ouverte qui compare l'heure réelle à l'heure planifiée produit 100 échantillons élevés et place le p99.9 dans la queue. Autres biais : benchmark contaminé par le compilateur qui supprime du travail, boucle trop courte sans warm-up, cache trop chaud ou trop froid, branche parfaitement prédite, données trop petites pour la taille réelle, changement de deux paramètres à la fois, ou optimisation d'une moyenne en dégradant la queue.

### 10.2 Boîte à outils : choisir la bonne sonde

`perf stat` donne des compteurs agrégés : `cycles`, `instructions`, `branches`, `branch-misses`, `cache-references`, `cache-misses`, `L1-dcache-load-misses`, `LLC-load-misses`, `dTLB-load-misses`, `context-switches`, `cpu-migrations`, `page-faults`. Interprétez par ratios (IPC, misses par chargement, branches mal prédites par branche) et vérifiez `perf stat -v` : un CPU expose peu de compteurs simultanés (souvent 4 à 8) ; au-delà, `perf` multiplexe les événements et extrapole, avec un pourcentage de temps mesuré inférieur à 100 % et des valeurs estimées. Un événement matériel a aussi un **skid** : l'échantillon est attribué quelques instructions après celle qui a causé l'événement ; PEBS (Intel) et IBS (AMD) réduisent ce décalage, pas toujours disponibles en VM. Notez les noms exacts des événements et la version de `perf`.

`perf record -F 999 -g --call-graph dwarf` échantillonne les piles ; `perf report` et `perf annotate` montrent les fonctions et instructions chaudes. Le choix de la fréquence est un compromis : plus d'échantillons capturent mieux les pics mais coûtent plus cher et perturbent davantage. `perf c2c` met en évidence les lignes partagées et les accès **HITM** (false sharing) ; `perf mem` donne les accès par adresse et symbole. `ftrace` et `trace-cmd` tracent les événements noyau (scheduling, IRQ, softirq, timers) avec un surcoût faible si peu d'événements sont actifs. `bpftrace`/eBPF permet des mesures ciblées et des histogrammes agrégés dans le noyau ; préférez les tracepoints stables aux kprobes sur des fonctions internes, et limitez la fréquence en production. `strace -c` révèle les appels système inattendus mais ralentit fortement le processus ; à utiliser sur une courte durée, pas en permanence. `objdump -d`, `perf annotate`, `llvm-mca` vérifient le code généré ; `valgrind`/`cachegrind` sont déterministes mais très lents et inadaptés à la latence réelle ; `gdb` et `rr` servent à reproduire un bug ou une race, pas à mesurer la performance.

```bash
perf stat -e cycles,instructions,branches,branch-misses,\
cache-references,cache-misses,L1-dcache-load-misses,LLC-load-misses,\
dTLB-load-misses,context-switches,cpu-migrations,page-faults \
taskset -c 4 ./app
perf record -F 999 -g --call-graph dwarf -o /tmp/perf.data -- taskset -c 4 ./app
perf report -i /tmp/perf.data --stdio --percent-limit 1
```

### 10.3 Méthode de chasse aux latences

La démarche va du symptôme vers la cause, en éliminant les hypothèses. **Étape 1** : définir le symptôme et un seuil d'acceptation (p99, p99.9, pics périodiques, baisse de débit, perte de messages). **Étape 2** : reproduire dans un scénario contrôlé (charge, durée, environnement) ; sans reproduction, l'analyse reste anecdotique. **Étape 3** : mesurer de bout en bout en segmentant le chemin par des horodatages peu coûteux (arrivée dans le buffer RX, début et fin de parsing, décision, émission), puis identifier l'étage qui porte la queue. Attention : si l'horodatage ne couvre que le parseur, l'attente dans la file et le réveil sont invisibles. **Étape 4** : regarder le système : CPU par cœur, IRQ et softirqs, migrations et context switches, fréquence et throttling, mémoire et PSI, réseau (pertes, bufferbloat). **Étape 5** : descendre dans le code avec `perf record`, `perf annotate`, les compteurs et le désassemblage ; chercher accès mémoire, branches, divisions, allocations, verrous, appels système.

**Étape 6** : formuler une hypothèse et la tester en modifiant **une seule** variable, en alternant A/B et en répétant sur plusieurs runs. Si le pic disparaît quand vous déplacez l'IRQ et que le compteur associé baisse, l'hypothèse gagne ; si le compteur change mais que le pic persiste, l'hypothèse est incomplète. **Étape 7** : documenter configuration, versions, paramètres, métriques et décision, et ajouter un test de non-régression si possible.

La chronologie est essentielle. Un pic **périodique** évoque des timers, `khugepaged`, `kswapd`, RCU, cron, sauvegarde, logrotate ou GC : corrélez les horodatages avec `dmesg -T`, `ftrace` et les logs. Un pic **aléatoire** évoque une IRQ réseau, un TLB shootdown, un page fault, une allocation, du steal time ou du throttling thermique. Une **dégradation progressive** évoque une fuite mémoire, une fragmentation, une baisse de fréquence, une file qui s'accumule ou des logs qui grossissent. Une queue longue **sans CPU saturé** évoque un verrou, une I/O, un réveil de thread, du réseau ou une mesure contaminée par coordinated omission. Un compteur seul (par exemple `LLC-load-misses` élevé) ne prouve pas la causalité : montrez que le pic coïncide avec le compteur ou l'événement de trace sur la même fenêtre temporelle.

### 10.4 Atelier, investigation guidée et pièges

L'atelier du cours prépare un petit binaire qui effectue des accès aléatoires dans un tableau de 256 Mio, compile avec `-O2 -g -fno-omit-frame-pointer`, le lance épinglé, puis compare `perf stat`, `perf record` et `perf annotate` avec la version séquentielle. Le profil doit concentrer les échantillons sur le chargement dépendant de l'indice aléatoire et montrer un taux de misses LLC élevé ; remplacer l'index aléatoire par un parcours séquentiel fait chuter les misses et la durée, ce qui valide l'hypothèse. C'est le modèle de toute enquête : un symptôme, une manipulation contrôlée, une mesure avant/après.

L'investigation guidée classique : un service signale un p99.9 de 2 ms alors que la moyenne est de 40 µs et que le CPU n'est pas saturé. Le plan attendu : vérifier la définition de la métrique et la coordinated omission ; capturer 15 minutes de latences par étape, CPU par cœur, IRQ, fréquence, PSI et réseau ; vérifier l'affinité, SMT, IRQ et isolation ; lancer `perf stat` puis `perf record` ; utiliser `perf c2c` et `perf mem` selon la suspicion ; tracer les événements noyau (`sched_switch`, IRQ, page faults, TLB shootdowns, RCU, timers) avec `trace-cmd` ou `bpftrace` ; corréler les horodatages des pics avec logs et `dmesg` ; tester une hypothèse à la fois ; documenter cause racine, correctif, mesures avant/après et prévention.

Pièges fréquents : profiler sans hypothèse ni question ; confondre corrélation et causalité ; collecter trop de données et perturber le système ; mesurer sur une machine « propre » sans la charge de fond de production ; changer plusieurs paramètres à la fois ; publier un gain de 5 % alors que la variabilité inter-runs est de 10 % ; conclure sur un seul run ou sur un seul percentile sans donner $N$, la durée et le nombre d'événements ; oublier de désactiver l'instrumentation lourde en production ; ou interpréter un compteur multiplexé comme une valeur exacte. Le TP 6 et l'examen final demandent de produire un rapport reproductible qui relie chaque conclusion à une mesure.

## 5. L'application

**Objectifs du chapitre**

- Construire un plan de mesure crédible : unité de mesure, charge représentative, métriques, garde-fous d'expérimentation.
- Choisir le bon outil selon la question : `perf stat`, `perf record`, `perf c2c`, `bpftrace`, `ftrace`, `strace`, `valgrind`, compteurs matériels, instrumentation applicative.
- Éviter les biais : ordonnancement des benchmarks, fréquence, cache froid, warm-up, coordonnées manquantes, bruit système, mesures qui changent le système.
- Diagnostiquer un chemin critique par élimination : réseau → noyau → ordonnanceur → application → mémoire → sortie.
- Automatiser la collecte et la comparaison, et documenter les résultats.
- Réaliser une investigation guidée sur un système qui « a des pics ».

**Mise en pratique guidée**

- **9.5 Atelier pratique : préparer un binaire pour `perf`** — Construire un plan de mesure crédible : unité de mesure, charge représentative, métriques, garde-fous d'expérimentation.

## 6. La vérification

1. Pourquoi la moyenne de latence est-elle insuffisante pour un système HFT ?
2. Qu'est-ce que la coordinated omission et comment la corrige-t-on ?
3. Quand utiliser `perf stat` plutôt que `perf record` ?
4. Pourquoi `strace` ne doit-il pas être laissé actif en production sur un chemin critique ?
5. Comment distinguer un pic dû au CPU d'un pic dû à l'attente (I/O, verrou, réseau)?
6. Pourquoi une mesure qui change deux paramètres n'est-elle pas exploitable ?

<details>
<summary>Réponses</summary>

1. Parce que la queue de distribution (p99, p99.9, max) détermine l'expérience et le risque :
    - Une moyenne basse peut cacher des pics coûteux ou des événements manqués.

2. C'est le biais qui consiste à ne mesurer que les événements traités à temps et à ignorer les retards : on sous-estime la queue.
    - On corrige en horodatant l'arrivée prévue et la sortie réelle, en comptant les événements en retard/manqués et en incluant leur latence.

3. Pour un diagnostic macro et des ratios agrégés (IPC, misses, context switches, migrations) sans vouloir l'attribution par fonction :
    - `perf record` est préférable pour trouver où le temps est passé.

4. Parce que chaque appel système intercepté est ralenti et génère des événements, ce qui dégrade fortement le chemin critique et peut créer les problèmes observés
    - On l'utilise ponctuellement, avec un résumé ou sur un banc.

5. En corrélant la latence avec les compteurs : CPU saturé, run queue, context switches, attentes de verrou/futex, I/O (`iowait`, PSI I/O), réseau (pertes, retransmissions, bufferbloat), et le tracing sched/block/net.

6. Parce qu'on ne peut pas attribuer l'effet à l'un ou l'autre paramètre :
    - Il faut modifier une variable à la fois et randomiser l'ordre des essais.


> **À retenir**
> - **Une question, une métrique, une charge représentative** : la queue et la stabilité avant la moyenne.
> - **`perf stat` pour le diagnostic, `perf record` pour le code, `perf c2c` pour le partage, ftrace/bpf pour le noyau** ; l'instrumentation applicative pour le bout en bout.
> - **Reproduire, isoler, modifier une variable, répéter, documenter** ; ne jamais optimiser sur une mesure contaminée.
> - **L'observation coûte** : échantillonnez, agréguez, et mesurez l'impact de vos outils.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Construire un plan de mesure crédible : unité de mesure, charge représentative, métriques, garde-fous d'expérimentation.
> - Choisir le bon outil selon la question : `perf stat`, `perf record`, `perf c2c`, `bpftrace`, `ftrace`, `strace`, `valgrind`, compteurs matériels, instrumentation applicative.
> - Éviter les biais : ordonnancement des benchmarks, fréquence, cache froid, warm-up, coordonnées manquantes, bruit système, mesures qui changent le système.
> - Diagnostiquer un chemin critique par élimination : réseau → noyau → ordonnanceur → application → mémoire → sortie.
> - Automatiser la collecte et la comparaison, et documenter les résultats.
> - Réaliser une investigation guidée sur un système qui « a des pics ».

**Durée** : 5 h · **Prérequis** : Modules 1-8.

## 9.0 Comprendre les concepts

Mesurer un système, c'est observer un système qui continue de fonctionner : l'instrumentation elle-même consomme des cycles, remplit des caches, prend des verrous ou déclenche des interruptions. Deux stratégies se complètent : le **comptage** (PMU) donne des totaux matériels précis avec peu de perturbation, tandis que l'**échantillonnage** et le **tracing** reconstituent où le temps passe, au prix d'un surcoût et d'une résolution limités. Le bon outil dépend de la question : « combien de cache misses ? », « quelle fonction est chaude ? », « quel événement a précédé ce pic ? ».

L'approche **top-down** (`perf stat --topdown`) classe les cycles en travail utile, mauvaise spéculation, front-end et back-end/mémoire. Elle oriente la recherche avant de descendre dans le code. Les tracepoints, `bpftrace`, `perf record` et les temporisations applicatives donnent ensuite la chronologie. Il faut toujours se demander si la mesure perturbe ce qu'elle mesure : un timer par événement peut coûter plus cher que l'événement ; un log synchrone déplace la queue qu'on cherche à observer.

La méthodologie compte autant que l'outil : définir la question et la métrique, établir une **baseline** sur une charge représentative, ne changer qu'une variable, répéter, comparer les distributions et conserver les conditions de mesure (versions, fréquence, mitigations, topologie). Attention au **coordinated omission** et aux benchmarks en boucle fermée qui sous-estiment les pauses. Enfin, corréler plusieurs sources (PMU, traces, compteurs réseau, journaux) vaut mieux qu'un chiffre unique : une latence élevée est un symptôme, pas une cause.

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

Un plan de mesure solide ressemble à un protocole expérimental. On formule d'abord une hypothèse quantitative : « le remplacement de la recherche linéaire par une table de hachage doit réduire le p99 de 40 µs à 10 µs sur la charge nominale ». On définit ensuite l'unité expérimentale (un événement de bout en bout, une requête, une rafale), la grandeur mesurée (latence corrigée de la coordinated omission), la population (quelle proportion de la journée ou de la charge) et la procédure (nombre de runs, ordre, durée). Un point souvent oublié est que la métrique globale mélange des régimes : une moyenne sur une journée inclut des heures calmes et des ouvertures de marché où la charge et la latence ne sont pas comparables. Segmentez par régime de charge ou de volatilité, ou mesurez sur une charge synthétique contrôlée qui reproduit chaque régime. Deuxième point : la comparaison de deux moyennes sans estimation de la variabilité conduit à des conclusions fragiles. Si un run A donne un p99 de 12 µs et un run B 10 µs, mais que la variabilité inter-runs du même binaire est de ±4 µs, la différence n'est pas démontrée. Alterner A/B/B/A, répéter au moins cinq fois et rapporter la médiane et l'étendue des runs, ou un intervalle de confiance bootstrap sur les percentiles, est un minimum. Troisième point : changer un seul facteur à la fois. Si vous modifiez à la fois le compilateur, la taille des buffers et le nombre de threads, aucune amélioration ne peut être attribuée à un levier ; vous pouvez seulement dire que la combinaison change le résultat, ce qui est insuffisant pour guider la suite.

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

Le mécanisme de multiplexage explique cette dernière mise en garde. Un CPU expose un nombre limité de compteurs matériels programmables simultanément (souvent 4 à 8 selon l'architecture) ; si vous demandez plus d'événements que de compteurs disponibles, le noyau et le matériel font tourner les groupes par tranches de temps et extrapolent. `perf stat` affiche alors `N events not counted` ou un pourcentage de temps actif inférieur à 100 %, et les valeurs deviennent des estimations sujettes à erreur, surtout pour des événements rares. Préférez peu d'événements bien choisis, ou regroupez ceux qui doivent être corrélés dans un même groupe (`{...}`) pour qu'ils soient mesurés ensemble. Un autre piège est la *skid* : un échantillon d'événement matériel est attribué à l'instruction qui suit de quelques instructions celle qui a réellement causé l'événement, car l'interruption arrive avec un délai ; avec `perf record`, les adresses chaudes peuvent être décalées de quelques instructions, et la source exacte doit être confirmée par `perf annotate`. Pour les cache misses et branches, les mécanismes *PEBS* (Intel) ou IBS (AMD) réduisent cette imprécision en enregistrant l'état au moment de l'événement, mais ils ne sont pas toujours disponibles en VM. Enfin, les événements génériques (`cycles`, `instructions`, `cache-misses`) peuvent avoir une définition différente selon la génération ; les événements natifs (`perf list`) sont plus précis mais non portables. Documentez toujours les noms exacts des événements, la version de `perf` et le CPU.

### `perf record`/`perf report` et `perf top`

Le profilage par échantillonnage :

```bash
perf record -F 999 -g --call-graph dwarf -- taskset -c 4 ./app
perf report --stdio --percent-limit 1
perf annotate --symbol=hot_function --stdio
perf top -C 4
```

`-F 999` évite les fréquences synchronisées avec des motifs périodiques ; `--call-graph dwarf` donne des piles complètes mais coûte plus cher que `frame-pointer` (compilez avec `-fno-omit-frame-pointer` si acceptable) ou LBR. `perf record` enregistre des échantillons ; les fonctions courtes et rares peuvent être sous-représentées, et les optimisations (`-O2`, inlining) brouillent l'attribution. Pour un hot path, combinez `perf record` avec la lecture du code et les compteurs.

Le choix de la fréquence d'échantillonnage est un compromis entre résolution et perturbation. À 999 Hz sur un processus qui traite 100 000 événements par seconde, un événement a environ 1 % de chance d'être échantillonné ; une fonction qui prend 5 % du temps sera vue environ 50 fois par seconde, ce qui suffit pour un profil, mais une fonction qui ne s'exécute que pendant une rafale de 10 ms peut être manquée ou surreprésentée selon la phase. Monter à 10 000 Hz augmente la probabilité de capturer les pics mais multiplie le coût des échantillons, des piles et des écritures ; le profil peut alors modifier le comportement mesuré, surtout avec `--call-graph dwarf` qui collecte beaucoup de données. Utilisez `perf record -g -F 999` pour un premier diagnostic, puis ciblez une fonction ou un intervalle avec `--start`/`--stop`, `perf probe` ou des tracepoints. Pour les piles, la méthode `dwarf` déroule la pile à partir des informations de débogage et fonctionne même sans frame pointer, au prix d'un volume important ; `fp` est plus rapide mais nécessite le frame pointer ; `lbr` (Last Branch Record) utilise un petit buffer matériel de branches récentes, très léger mais de profondeur limitée. Vérifiez dans `perf report` que le pourcentage de symboles inconnus n'est pas trop élevé : des symboles manquants signalent des binaires sans symbols, des JIT ou des modules noyau non résolus.

`perf annotate` permet de voir les instructions et les sources (si compilé avec `-g`) ; utile pour repérer une division, un accès mémoire non prévu ou une branche mal prédite. Pour les bibliothèques et le noyau, installez les debug symbols (`debuginfod`, `linux-image-*-dbgsym`).

### `perf c2c` et `perf mem`

`perf c2c` met en évidence les lignes partagées et les accès `HITM` (false sharing). `perf mem record`/`perf mem report` donne les accès mémoire (charges/stores) par adresse et par symbole, utile pour trouver les accès perdus. Ces outils dépendent du CPU et du noyau.

### `ftrace`, `bpftrace`, eBPF, `strace`

- **`ftrace`/`trace-cmd`** : événements noyau (scheduling, IRQ, softirq, syscalls, timer), sans recompilation ; idéal pour comprendre une perturbation.
- **`bpftrace`** : scripts eBPF pour mesurer des latences ciblées (temps passé dans un appel système, entre deux événements, nombre d'invocations), avec un surcoût faible si le script est bien écrit ; nécessite des privilèges et un noyau compatible.
- **`strace`** : liste les appels système ; très utile pour détecter des appels inattendus dans le hot path (allocation, I/O, `mmap`, `futex`), mais très coûteux ; à utiliser avec `-c` (résumé) ou `-f` sur une courte durée, pas en permanence.
- **`ltrace`**, wrappers malloc : pour les appels de bibliothèque et les allocations.
- **`bpftrace`/`perf trace` en production** : limitez la fréquence et la taille des buffers ; préférez les agrégations dans le noyau (histogrammes) plutôt que l'envoi de chaque événement en espace utilisateur.

Pour choisir entre ces outils, pensez à ce que chacun coûte par événement. `strace` arrête le processus à chaque appel système (ptrace), copie les arguments et les résultats vers le traceur, puis reprend : un millier d'appels par seconde peut suffire à dégrader un service, et le profil temporel est fortement biaisé vers les syscalls qu'il observe. Il reste irremplaçable pour découvrir *quels* syscalls un code fait, surtout avec `strace -c` qui agrège les compteurs et les temps, ou `-e trace=...` pour filtrer. `bpftrace` compile un programme eBPF attaché à un tracepoint ou kprobe ; le programme tourne dans le noyau et n'agrandit pas le chemin si l'agrégation se fait dans une map (histogramme, compteur), mais chaque événement attaché a un coût d'exécution et une sonde sur une fonction très chaude (par exemple `sched_switch` ou une fonction appelée 100 000 fois par seconde) peut introduire des microsecondes. Préférez les tracepoints stables aux kprobes sur des fonctions internes du noyau, qui peuvent changer entre versions. `ftrace` est très léger quand on active peu d'événements, mais le buffer circulaire par cœur et la conversion en texte au report peuvent produire des volumes importants ; limitez la durée et filtrez par PID ou par CPU. En production, collectez des agrégats (histogrammes, compteurs) plutôt que des traces brutes, et comparez la latence avec et sans instrumentation pour vérifier que le biais reste acceptable.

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

Un exemple d'application de cette méthode éclaire l'importance de l'étape 3. Supposons qu'un service signale un p99.9 de 2 ms alors que la moyenne est de 40 µs et que le CPU n'est pas saturé. Si l'horodatage est pris uniquement à l'entrée et à la sortie du parseur, la latence d'attente dans la file réseau et la latence de réveil sont invisibles ; le p99.9 mesuré peut sembler bon alors que l'expérience utilisateur est mauvaise, ou inversement un pic de 2 ms peut être entièrement dû à l'attente avant l'entrée dans le parseur. En segmentant le chemin avec des horodatages peu coûteux (arrivée dans le buffer RX, début de parsing, fin de parsing, décision, émission), on localise l'étage où la queue apparaît. Si la queue est dans l'étage d'attente, regardez la profondeur de file, le débit d'arrivée, les réveils et les context switches ; si elle est dans le parsing, regardez les cache/TLB misses et le code ; si elle est dans l'émission, regardez les syscalls, les verrous et la NIC. Un compteur agrégé seul (par exemple `LLC-load-misses`) ne prouve pas la causalité : il faut montrer que le pic de latence coïncide avec une hausse du compteur ou avec un événement de trace sur la même fenêtre temporelle. Pour établir la causalité, modifiez une seule chose (par exemple préchargez le buffer ou déplacez l'IRQ) et vérifiez que le pic disparaît et que le compteur associé baisse. Si les deux changent ensemble mais que le pic persiste, l'hypothèse est incomplète. Enfin, méfiez-vous des moyennes globales sur une fenêtre trop longue : un pic de 2 ms toutes les 10 secondes représente une faible contribution à la moyenne mais domine le p99.9 ; calculez toujours les métriques sur des fenêtres glissantes et gardez le nombre d'événements par fenêtre.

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

## 9.5 Atelier pratique : préparer un binaire pour `perf`

Ce programme effectue des accès aléatoires dans un tableau de 256 MiB, donc largement au-delà des caches. Il produit un profil lisible avec `perf record` et `perf report` et montre la différence entre une moyenne et un profil d'échantillonnage.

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

Compilez avec symboles et lancez les outils :

```bash
gcc -O2 -g -fno-omit-frame-pointer -Wall -Wextra -o /tmp/cache_thrash /tmp/cache_thrash.c
taskset -c 2 /tmp/cache_thrash
perf stat -e cycles,instructions,cache-references,cache-misses,LLC-loads,LLC-load-misses,branches,branch-misses \
  taskset -c 2 /tmp/cache_thrash
perf record -F 999 -g --call-graph dwarf -o /tmp/perf.data -- taskset -c 2 /tmp/cache_thrash
perf report -i /tmp/perf.data --stdio --no-children --percent-limit 1
perf annotate -i /tmp/perf.data --stdio --symbol=main
```

Le profil doit concentrer les échantillons sur l'accès `acc += p[...]` et ses alentours (chargement dépendant de `x`), avec un taux de misses LLC élevé. Remplacez l'index aléatoire par un parcours séquentiel (`p[i & (n - 1)]`) et comparez `perf stat` : les miss LLC et la durée changent, ce qui valide que le symptôme vient bien du motif d'accès. Utilisez `perf report --sort=symbol` ou `--sort=dso` selon que vous cherchez une fonction ou une bibliothèque, et `perf script` pour exporter les échantillons vers un tableur.

## 9.6 Vérifiez votre compréhension

1. Pourquoi la moyenne de latence est-elle insuffisante pour un système HFT ?
2. Qu'est-ce que la coordinated omission et comment la corrige-t-on ?
3. Quand utiliser `perf stat` plutôt que `perf record` ?
4. Pourquoi `strace` ne doit-il pas être laissé actif en production sur un chemin critique ?
5. Comment distinguer un pic dû au CPU d'un pic dû à l'attente (I/O, verrou, réseau)?
6. Pourquoi une mesure qui change deux paramètres n'est-elle pas exploitable ?

**Éléments de réponse**

1. Parce que la queue de distribution (p99, p99.9, max) détermine l'expérience et le risque :
    - Une moyenne basse peut cacher des pics coûteux ou des événements manqués.

2. C'est le biais qui consiste à ne mesurer que les événements traités à temps et à ignorer les retards : on sous-estime la queue.
    - On corrige en horodatant l'arrivée prévue et la sortie réelle, en comptant les événements en retard/manqués et en incluant leur latence.

3. Pour un diagnostic macro et des ratios agrégés (IPC, misses, context switches, migrations) sans vouloir l'attribution par fonction :
    - `perf record` est préférable pour trouver où le temps est passé.

4. Parce que chaque appel système intercepté est ralenti et génère des événements, ce qui dégrade fortement le chemin critique et peut créer les problèmes observés
    - On l'utilise ponctuellement, avec un résumé ou sur un banc.

5. En corrélant la latence avec les compteurs : CPU saturé, run queue, context switches, attentes de verrou/futex, I/O (`iowait`, PSI I/O), réseau (pertes, retransmissions, bufferbloat), et le tracing sched/block/net.

6. Parce qu'on ne peut pas attribuer l'effet à l'un ou l'autre paramètre :
    - Il faut modifier une variable à la fois et randomiser l'ordre des essais.


> **À retenir**
> - **Une question, une métrique, une charge représentative** : la queue et la stabilité avant la moyenne.
> - **`perf stat` pour le diagnostic, `perf record` pour le code, `perf c2c` pour le partage, ftrace/bpf pour le noyau** ; l'instrumentation applicative pour le bout en bout.
> - **Reproduire, isoler, modifier une variable, répéter, documenter** ; ne jamais optimiser sur une mesure contaminée.
> - **L'observation coûte** : échantillonnez, agréguez, et mesurez l'impact de vos outils.
<!-- DETAIL:FIN -->
