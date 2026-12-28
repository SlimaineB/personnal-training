# À retenir — CPU & HFT en pratique

Cette fiche condense les mécanismes et réflexes d'un serveur de trading à faible latence. Elle sert à réviser avant un entretien ou à cadrer un diagnostic, sans remplacer les TP : les chiffres dépendent de votre matériel et de votre charge. Utilisez-la pour retrouver le modèle mental, la commande et le piège associés.

## Les notions expliquées simplement

### 1. Latence, queue et jitter
En trading haute fréquence (HFT, high-frequency trading), la latence est le délai entre un événement et sa prise en compte, et elle se lit comme une distribution. Les percentiles p99, p99.9 et p99.99 donnent le délai respecté par 99 %, 99,9 % ou 99,99 % des messages, tandis que le jitter est la variation de ce délai. Sur une autoroute, la vitesse moyenne ne dit rien des embouteillages qui bloquent quelques trajets. Pourquoi ça compte : en production, un p99.9 mauvais fait manquer des opportunités même si la médiane est excellente.

### 2. Tick-to-trade et budget par étage
Le tick-to-trade est le temps entre la réception d'un prix (un tick) et l'envoi de l'ordre ; chaque étage (réseau, carte réseau, décodage, carnet, décision, risque, émission) ajoute un temps de service et une attente dans une file. Additionner les péages et les bouchons de chaque tronçon vaut mieux que regarder la voiture la plus rapide. Pourquoi ça compte : optimiser un étage rapide ne sert à rien si la file se forme en amont ou en aval.

### 3. Pipeline CPU, branches et fréquence
Le processeur exécute les instructions dans un pipeline et devine les branches (if/else) pour gagner du temps ; l'IPC (instructions par cycle) mesure combien d'instructions sortent réellement par cycle, et à 3 GHz un cycle dure environ 0,33 ns. Une mauvaise prédiction de branche ou une dépendance coûte des dizaines de cycles, comme une chaîne de montage qui s'arrête à chaque hésitation. Pourquoi ça compte : la fréquence réelle et l'IPC sous charge fixent le coût en nanosecondes du chemin critique, bien plus que la fréquence nominale.

### 4. Cache, localité et false sharing
Les données transitent par les caches L1, L2 et LLC (Last Level Cache, dernier niveau de cache) avant la DRAM (mémoire principale), et une ligne de cache fait 64 octets. Le false sharing survient quand deux cœurs écrivent deux variables différentes situées sur la même ligne, si bien que la cohérence l'invalide en boucle. C'est comme deux personnes qui se disputent la même feuille pour écrire chacune leur colonne. Pourquoi ça compte : un false sharing non détecté crée des pics de p99 sans faute apparente dans le code ; on le traque avec `perf c2c` et on corrige par alignement.

### 5. Pagination, TLB et huge pages
La mémoire virtuelle est découpée en pages (souvent 4 Ko) dont le TLB (Translation Lookaside Buffer, cache de traduction d'adresses) garde les traductions ; un TLB miss déclenche un page walk de dizaines à centaines de cycles, et les pages géantes (huge pages) réduisent ces défauts. Un annuaire trop petit oblige à rechercher l'adresse à chaque appel. Pourquoi ça compte : on préalloue, on pré-touche et on utilise `mlock` (verrouillage des pages en RAM contre le swap) pour éviter défauts de page et compaction sur le chemin critique.

### 6. NUMA, first-touch et placement mémoire
Sur un serveur NUMA (Non-Uniform Memory Access, accès mémoire non uniforme), chaque socket a sa mémoire locale et accéder à la DRAM d'un autre nœud est plus lent. Le first-touch attribue une page au nœud du CPU qui l'écrit en premier ; `mlock` interdit le swap mais ne choisit pas le nœud, et l'on vérifie le placement avec `numa_maps` et `numastat`. C'est un bureau dont les documents du collègue sont dans une autre pièce. Pourquoi ça compte : allouer sur un thread puis consommer sur un autre nœud dégrade le p99 sans aucun signe d'erreur.

### 7. Isolation des cœurs et IRQ
L'isolation retire les perturbations d'un cœur critique : affinité (le thread reste sur son cœur), `isolcpus`, `nohz_full` (suppression des ticks du noyau), `rcu_nocbs` (déport des callbacks RCU, Read-Copy-Update) et routage des IRQ (interruptions matérielles). Un cœur ainsi isolé peut encore recevoir des IRQ, des IPI (Inter-Processor Interrupts, interruptions entre cœurs), des timers ou des kthreads (threads du noyau), comme une salle insonorisée où le téléphone passe encore. Pourquoi ça compte : un réveil tardif ou une IRQ mal placée fabrique le p99, et seule une vérification sous charge prouve l'isolation.

### 8. Fréquence, énergie et mitigations
Les P-states (états de performance fréquence/tension), les C-states (états de repos des cœurs, avec un coût de sortie), le governor, le turbo et le SMT (Simultaneous Multithreading, deux threads par cœur physique) modifient la latence autant que le code. Le throttling réduit la fréquence quand puissance ou température sature, et les mitigations contre les failles matérielles (Meltdown, Spectre) ont aussi un coût. C'est un moteur annoncé à 300 ch mais bridé par la chaleur. Pourquoi ça compte : mesurer à froid en turbo puis subir un throttling en séance fausse les chiffres ; on lit la fréquence réelle avec `turbostat` et on documente toute mitigation désactivée.

### 9. Concurrence et synchronisation
Un anneau SPSC (Single Producer Single Consumer, un producteur et un consommateur uniques) transporte des données sans verrou, et les atomics C++ `acquire`/`release` encadrent les accès mémoire alors que `volatile` n'est pas une synchronisation. Un verrou global ou un compteur partagé fait attendre tous les cœurs et réveille les lignes de cache, comme une porte unique verrouillée sur un tapis roulant. Pourquoi ça compte : une course de données ou un réordonnancement provoque des bugs rares en production et un p99 imprévisible.

### 10. Mesurer sans créer la latence
Une mesure fiable fixe d'abord la métrique, le point de mesure, l'horloge, la charge et la durée, puis ne change qu'un réglage à la fois face à une baseline reproductible. Les outils `perf` et eBPF (Extended BPF, sondes dynamiques dans le noyau) peuvent ajouter une surcharge si l'instrumentation est trop lourde. C'est peser un colis sans compter l'emballage. Pourquoi ça compte : sans baseline ni A/B, on confond bruit et gain, et on finit par mesurer la latence créée par l'outil.

## L'essentiel en 10 idées

1. **La latence est une distribution, pas une moyenne.** En HFT, ce qui compte est la queue (p99, p99.9, p99.99) et le jitter, car quelques ordres très lents suffisent à perdre une opportunité. Le piège est de valider un système sur sa médiane ou sur un benchmark propre sans mesurer les rafales, les réveils et les événements rares.

2. **Mesurer avant de régler.** Définissez la métrique, le point de mesure, l'horloge, la charge, la durée et le percentile avant de toucher à quoi que ce soit. Un réglage non mesuré est une croyance ; un seul changement à la fois, avec baseline reproductible, évite de confondre gain réel et bruit.

3. **Le tick-to-trade est un budget par étage.** Réseau, NIC, décodage, carnet, décision, risque et émission s'additionnent, chacun avec un temps de service et une attente dans une file. Le piège est d'optimiser un étage rapide alors que la queue se forme dans une file en amont ou en aval.

4. **Le pipeline et les branches fixent le coût en cycles.** Exécution dans le désordre, prédiction de branches, IPC et fréquence déterminent le temps réel ; un cycle coûte environ 0,3 ns à 3 GHz. Le piège est de lire la fréquence nominale sans regarder les dépendances, les branches imprévisibles et la fréquence tenue sous charge.

5. **La localité cache est reine.** Une ligne de cache fait 64 octets ; L1, L2, LLC et DRAM sont séparés par des ordres de grandeur. Le piège majeur est le false sharing : deux variables différentes sur la même ligne, écrites par deux cœurs, s'invalident mutuellement et créent des pics.

6. **La pagination est un impôt invisible.** Un TLB miss et un page walk coûtent des dizaines à des centaines de cycles ; les pages de 4 Ko ne couvrent que quelques Mo de TLB. Le piège est de subir des défauts de page, de la compaction ou des shootdowns sur le chemin critique au lieu de préallouer, de pré-toucher et d'utiliser des huge pages.

7. **NUMA détermine où vit la donnée.** Sur un serveur multi-socket, la DRAM distante est plus lente et le first-touch place les pages sur le nœud du CPU qui les écrit le premier. Le piège est d'allouer depuis un thread puis de consommer ailleurs, ou de croire que `mlock` fixe le placement NUMA — il empêche seulement le swap.

8. **L'isolation se construit par soustraction.** Affinité, priorité, `isolcpus`, `nohz_full`, `rcu_nocbs`, routage des IRQ et polling retirent tour à tour migrations, ticks, callbacks et interruptions. Le piège est de croire qu'`isolcpus` suffit : les IRQ, les timers, les IPI et les kthreads peuvent encore toucher le cœur critique.

9. **Fréquence, énergie et sécurité font partie de l'architecture.** P-states, C-states, governor, turbo, uncore, SMT, BIOS et mitigations changent la latence autant que le code. Le piège est de mesurer à froid en turbo puis de subir un throttling, ou de désactiver une mitigation sans décision documentée.

10. **La concurrence coûte cher et se mesure.** Un anneau SPSC, des atomics `acquire`/`release` et un écrivain par donnée coûtent moins qu'un verrou global ou un compteur partagé. Le piège est de se fier à `volatile`, d'ignorer le réordonnancement, ou d'utiliser `perf` et eBPF avec une instrumentation si lourde qu'elle crée la latence observée.

## Le modèle mental en une page

```text
tick venue
  -> réseau / switch          [propagation + files de sortie]
  -> NIC : DMA, ring, IRQ     [RSS, coalescing, NAPI]
  -> PCIe / mémoire NUMA      [nœud local ou distant]
  -> kernel ou bypass         [copies, réveils, polling]
  -> application              [décodage, carnet, décision, risque]
  -> socket / NIC Tx          [qdisc, ring Tx]
  -> ordre venue

horloges : TSC (cycles) | MONOTONIC (durées) | REALTIME (logs) | PHC (ligne)
chaque étage = temps de service + attente dans une file
p99 global ≈ somme des services + la pire file active
```

Le p99 ne se fabrique presque jamais dans le calcul : il vient de l'attente dans une file, d'un réveil tardif, d'une IRQ mal placée ou d'un événement mémoire. Raisonnez toujours en propriétaire de données, de cœur, de nœud NUMA et d'horloge pour chaque étage.

## Gestes et commandes réflexes

| Situation | Commande / action | Ce qu'on regarde | Piège |
|---|---|---|---|
| Connaître la topologie | `lscpu -e`, `lstopo`, `numactl -H` | sockets, cœurs, SMT, nœuds, LLC | se fier au nombre de vCPU d'une VM |
| Voir les compteurs CPU | `perf stat -e cycles,instructions,branches,branch-misses,cache-misses` | IPC, misses, migrations, défauts | comparer sans charge ni fréquence identiques |
| Chercher un partage coûteux | `perf c2c record` puis `perf c2c report` | lignes chaudes, false sharing | oublier de pinner les threads |
| Voir les IRQ | `cat /proc/interrupts`, `smp_affinity_list` | IRQ par cœur, déséquilibre | désactiver `irqbalance` sans replacer les IRQ |
| Vérifier le bruit | `cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 60` | écart max entre réveil attendu et réel | mesurer sur un cœur non isolé |
| Vérifier le placement mémoire | `cat /proc/<pid>/numa_maps`, `numastat -p <pid>` | pages locales vs distantes | changer `mbind` après allocation |
| Vérifier les huge pages | `grep -i huge /proc/meminfo`, `/proc/vmstat` | pool, défauts, compaction | réservation trop tardive ou fragmentée |
| Vérifier la fréquence réelle | `turbostat --interval 1`, `cpupower frequency-info` | Bzy_MHz, C-states, throttling | lire `scaling_cur_freq` comme vérité |
| Vérifier les C-states | `cpupower idle-info`, `cpupower monitor` | latence de sortie, résidence | laisser C6 sur un cœur critique |
| Vérifier les mitigations | `cat /sys/devices/system/cpu/vulnerabilities/*` | atténuations actives, coût | désactiver sans analyse de risque |

## Erreurs fréquentes et corrections

| Erreur | Conséquence | Correction |
|---|---|---|
| Optimiser sur la moyenne | p99.9 inchangé, incidents en rafale | mesurer p50/p99/p999/max et la profondeur des files |
| Changer plusieurs réglages à la fois | gain impossible à attribuer, régression cachée | baseline, un changement, répétition, même charge |
| Croire que `isolcpus` isole complètement | jitter par IRQ, ticks, RCU, IPI | déporter IRQ, activer `nohz_full` et `rcu_nocbs`, vérifier |
| Laisser les allocations dans le hot path | page faults, latence non bornée | pools préalloués, pré-touchés, `mlock`, zéro allocation |
| Utiliser `volatile` comme synchronisation | course de données, bug rare | atomics C++ avec `acquire`/`release` ou SPSC correct |
| Allouer puis consommer sur un autre nœud | accès DRAM distants, p99 dégradé | first-touch local, politiques NUMA, vérification `numa_maps` |
| Mesurer avec une instrumentation lourde | observer la latence créée par l'outil | compteurs légers, traces échantillonnées, A/B avec/sans |
## Ce qu'il faut savoir expliquer à l'oral

**Pourquoi la moyenne ne suffit-elle pas en HFT ?** Parce que la performance dépend de la queue : un p99.9 mauvais fait manquer des opportunités même si la médiane est excellente. La latence est une distribution faite de services et d'attentes dans les files.

**Qu'est-ce qu'un false sharing et comment le détecte-t-on ?** Deux cœurs écrivent des variables différentes sur la même ligne de 64 octets, et la cohérence l'invalide en boucle. On l'identifie avec `perf c2c` et on corrige par alignement.

**Pourquoi ne pas utiliser `mlock` pour placer la mémoire sur un nœud ?** `mlock` interdit le swap mais ne change pas le nœud d'allocation. Le placement vient du first-touch et des politiques `mbind`/`set_mempolicy`.

**Pourquoi les pages géantes réduisent-elles la latence ?** Elles couvrent plus de mémoire par entrée TLB et réduisent les TLB misses et page walks. Il faut les réserver tôt et éviter la compaction sur le chemin critique.

**Pourquoi `isolcpus` ne garantit-il pas le déterminisme ?** Parce que les IRQ, softirqs, timers, RCU, NMI et IPI peuvent encore préempter le cœur. L'isolation complète demande plusieurs réglages cohérents et une vérification mesurée.

**Comment choisir entre polling et réveil par IRQ ?** Le polling supprime le réveil et une partie de la variance au prix d'un cœur dédié à 100 %. L'IRQ convient aux flux rares ; la décision dépend du budget, du taux d'arrivée et du coût opérationnel.

**Pourquoi la fréquence réelle peut-elle différer de la fréquence demandée ?** Parce que turbo, limites de puissance, température et nombre de cœurs actifs imposent le throttling. Seuls les compteurs matériels lus par `turbostat` donnent la fréquence effective.

## Mini-scénario

Un serveur de trading voit son p99.9 passer de 20 µs à 400 µs après trente minutes d'ouverture, alors que le CPU moyen est à 40 %.

1. **Qualifier** : noter l'heure, le flux, la charge, les changements récents et vérifier la mesure (même horloge, même point, pas de coordinated omission). Les pics sont périodiques.
2. **Collecter sans perturber** : relever `perf stat` court, `/proc/interrupts`, `turbostat`, `numastat -p`, `numamaps` et les page faults, sans trace lourde.
3. **Former une hypothèse** : `turbostat` montre une fréquence qui chute et des C-states profonds sur le cœur critique ; `/proc/interrupts` y montre une IRQ réseau.
4. **Tester un changement à la fois** : déplacer l'IRQ hors du cœur critique, vérifier la fréquence, puis comparer p50, p99.9, jitter et débit à charge identique.
5. **Corriger la cause** : compléter l'isolation avec `nohz_full`, `rcu_nocbs` et un governor stable, sans toucher aux mitigations ou au BIOS sans décision.
6. **Clore** : documenter baseline, réglage, gain, risques et rollback, puis alerter sur la fréquence réelle et le jitter.

## Si vous ne retenez que cinq choses

La latence en HFT est une distribution dont la queue décide, jamais une moyenne. Chaque étage a un budget et une file : cherchez où l'attente se forme. La donnée doit rester locale au cœur, au cache, au nœud NUMA et à la bonne page. L'isolation est un ensemble cohérent, pas un paramètre magique, et se vérifie sous charge. Aucun réglage ne vaut sans mesure reproductible, coût explicite et procédure de retour.
