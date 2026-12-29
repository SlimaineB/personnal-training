# Version condensée — CPU & HFT en pratique

Lecture 5 minutes. Chaque idée renvoie à la section complète correspondante.

## L'essentiel en 7 idées

### 1. La latence est une distribution, pas une moyenne

En trading haute fréquence (HFT, high-frequency trading), on ne juge pas un serveur sur sa latence moyenne mais sur sa queue : le p99, le p99.9 et le jitter (variation du délai). Un p99.9 dégradé suffit à manquer des opportunités même si la médiane est excellente. Définissez donc métrique, point de mesure, horloge et charge avant tout réglage, et ne changez qu'un paramètre à la fois.

[Approfondir : les métriques qui comptent →](cours-complet.html#13-les-metriques-qui-comptent)

### 2. Le tick-to-trade est un budget par étage

Le tick-to-trade est le temps entre la réception d'un prix et l'envoi de l'ordre. Réseau, carte réseau (NIC), décodage, carnet, décision, risque et émission s'additionnent, chacun avec un temps de service et une attente dans une file. Optimiser un étage déjà rapide ne sert à rien si la file se forme ailleurs.

[Approfondir : la chaîne tick-to-trade →](cours-complet.html#12-la-chaine-tick-to-trade)

### 3. Pipeline, branches et fréquence réelle

Le processeur exécute les instructions dans un pipeline, devine les branches (if/else) et en sort un nombre variable d'instructions par cycle, l'IPC (instructions per cycle). À 3 GHz, un cycle dure environ 0,33 ns ; une mauvaise prédiction de branche ou une dépendance coûte des dizaines de cycles. Les états P (fréquence/tension), les états C (repos), le turbo et les mitigations matérielles modifient la fréquence tenue sous charge, à lire avec `turbostat`.

[Approfondir : IPC, fréquence et latence →](cours-complet.html#22-ipc-frequence-et-latence)

### 4. Cache, localité et false sharing

Les données passent par les caches L1, L2 et LLC (Last Level Cache, dernier niveau) avant la DRAM (mémoire principale), par lignes de 64 octets. Le false sharing apparaît quand deux cœurs écrivent deux variables différentes sur la même ligne : la cohérence s'invalide en boucle. On le détecte avec `perf c2c` et on le corrige par alignement.

[Approfondir : concevoir pour le cache →](cours-complet.html#33-concevoir-pour-le-cache)

### 5. Pagination, TLB et pages géantes

La mémoire virtuelle est découpée en pages, souvent de 4 Ko, dont le TLB (Translation Lookaside Buffer) garde les traductions. Un TLB miss déclenche un page walk de dizaines à centaines de cycles ; les pages géantes (2 Mo ou 1 Go) couvrent plus de mémoire par entrée. Préallouez, pré-touchez et utilisez `mlock` pour éviter défauts de page et compaction sur le chemin critique.

[Approfondir : pages géantes et huge pages →](cours-complet.html#44-pages-geantes-thp-hugetlbfs-1-go)

### 6. NUMA et first-touch

Sur un serveur NUMA (Non-Uniform Memory Access), chaque socket a sa mémoire locale et accéder à la DRAM d'un autre nœud coûte plus cher. Le first-touch attribue une page au nœud du cœur qui l'écrit en premier ; `mlock` empêche le swap mais ne choisit pas le nœud. Vérifiez le placement avec `numa_maps` et `numastat`, surtout si allocation et consommation se font sur des cœurs différents.

[Approfondir : first-touch et allocation →](cours-complet.html#52-first-touch-le-pare-feu-de-lallocation)

### 7. Isolation des cœurs et interruptions

Un cœur critique se protège par soustraction : affinité du thread, `isolcpus`, `nohz_full` (suppression des ticks), `rcu_nocbs` (déport des callbacks Read-Copy-Update) et routage des IRQ (interruptions matérielles) hors du cœur. Il reste des IPI (interruptions entre cœurs), des timers et des threads du noyau : seule une mesure sous charge prouve l'isolation. Côté concurrence, préférez un anneau SPSC (un producteur, un consommateur) et des atomics `acquire`/`release` plutôt qu'un verrou global.

[Approfondir : isoler un cœur →](cours-complet.html#63-isolation-isolcpus-nohz_full-rcu_nocbs)

## Les 5 pièges à éviter

- Valider sur la moyenne ou la médiane et découvrir un p99.9 catastrophique en séance.
- Changer plusieurs réglages à la fois, sans baseline ni charge identique.
- Croire qu'`isolcpus` suffit : IRQ, ticks et callbacks RCU peuvent encore toucher le cœur.
- Allouer sur le chemin critique, ou consommer sur un nœud NUMA différent de l'allocation.
- Utiliser `volatile` comme synchronisation ou désactiver une mitigation sans décision documentée.

## Si vous ne retenez que cinq choses

- La queue de la distribution décide, pas la moyenne.
- Chaque étage a un budget et une file : cherchez l'attente.
- La donnée reste locale : cache, page, nœud NUMA.
- L'isolation est un ensemble cohérent, vérifié sous charge.
- Pas de réglage sans mesure reproductible ni rollback.
