# Annexe E : Corrigés des TP et de l'examen

<!-- ESSENTIEL:DEBUT -->
## En bref

**Attendu** : un programme qui mesure une opération (par exemple un accès mémoire ou un traitement de message) sur un grand nombre d'itérations, avec : - horodatage par `rdtscp` ou `clock_gettime(CLOCK_MONOTONIC_RAW)`, jamais `gettimeofday` pour les durées ;
- stockage des échantillons dans un tableau pré-alloué (pas de `vector::push_back` non réservé pendant la mesure), ou histogramme à buckets logarithmiques pour limiter la mémoire ;
- suppression des optimisations par `asm volatile` sur le résultat ou impression d'une somme de contrôle ;
- calcul des percentiles exacts sur les échantillons ou à partir de l'histogramme, avec la définition précise (plus petite valeur telle que p % des observations soient ≤, ou interpolation, précisez) ;
- échauffement, affinité fixe, nombre d'itérations suffisant (par exemple 10⁶ à 10⁷), plusieurs runs.

## Parcours du chapitre

- E.1 TP 1 : Banc de mesure de latence et histogramme
- E.2 TP 2 : Cache, alignement et false sharing
- E.3 TP 3 : TLB : 4 Ko, 2 Mo et 1 Go
- E.4 TP 4 : NUMA, first-touch et politiques
- E.5 TP 5 : Isolation, bruit et IRQ
- E.6 TP 6 : Audit et budget tick-to-trade
- E.7 Corrigé de l'examen : Partie 1
- E.8 Corrigé de l'examen : Partie 2
- E.9 Corrigé de l'examen : Partie 3
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Avertissement sur les corrigés de TP** : les valeurs numériques exactes dépendent du CPU, du microcode, du noyau, de la charge et de la configuration. Les corrigés donnent la **démarche**, les **ordres de grandeur attendus** et les **pièges** ; un TP est réussi si la mesure est reproductible et l'explication cohérente, pas si le chiffre correspond à un exemple.

## E.1 TP 1 : Banc de mesure de latence et histogramme

**Attendu** : un programme qui mesure une opération (par exemple un accès mémoire ou un traitement de message) sur un grand nombre d'itérations, avec :

- horodatage par `rdtscp` ou `clock_gettime(CLOCK_MONOTONIC_RAW)`, jamais `gettimeofday` pour les durées ;
- stockage des échantillons dans un tableau pré-alloué (pas de `vector::push_back` non réservé pendant la mesure), ou histogramme à buckets logarithmiques pour limiter la mémoire ;
- suppression des optimisations par `asm volatile` sur le résultat ou impression d'une somme de contrôle ;
- calcul des percentiles exacts sur les échantillons ou à partir de l'histogramme, avec la définition précise (plus petite valeur telle que p % des observations soient ≤, ou interpolation, précisez) ;
- échauffement, affinité fixe, nombre d'itérations suffisant (par exemple 10⁶ à 10⁷), plusieurs runs.

**Résultats attendus**

- Latence faible et étroite si l'opération tient en cache
- Si l'on fait un accès aléatoire sur 256 Mo, la distribution s'élargit (cache/TLB misses, DRAM).
- Un histogramme logarithmique montre la queue
- Comparer la moyenne et p99.9.


**Coordinated omission**

- Un générateur qui attend la fin du traitement avant d'envoyer l'événement suivant (boucle fermée) ne mesure que les événements traités à temps.
- Pour la mettre en évidence, ajoutez un générateur qui envoie à intervalle fixe (boucle ouverte) et comparez les distributions.
- Corrigez en horodatant l'heure d'arrivée prévue et l'heure de fin réelle, en incluant les événements en retard/abandonnés.


**Pièges**

- Résolution du TSC et fréquence variable (vérifier `constant_tsc`/`nonstop_tsc`)
- Migration de thread (épingler)
- Coût de l'horodatage inclus dans la mesure (mesurer le coût d'une paire d'horodatages sur un banc)
- Boucle supprimée par le compilateur
- Cache chaud faussant une mesure « à froid ».


## E.2 TP 2 : Cache, alignement et false sharing

**False sharing**

- Par construction, `Counters { atomic<uint64_t> a, b; }` place `a` et `b` sur la même ligne de 64 octets (deux `atomic<uint64_t>` = 16 octets, et l'objet est généralement aligné sur 8 ou 16).
- Deux threads sur deux cœurs physiques écrivent donc dans la même ligne : chaque `fetch_add` doit obtenir la propriété exclusive, invalide la ligne chez l'autre, et provoque des transferts en ping-pong.
- Le facteur de ralentissement dépend du CPU et de la fréquence des écritures
- L'écriture à chaque itération maximise le effet.


**Correction**

- `struct alignas(64) Pad { atomic<uint64_t> v{0}; }; struct Fixed { Pad a, b; };` (vérifier `sizeof(Fixed) % 64 == 0` ou ajouter du padding).
- La version alignée supprime le partage
- Le temps par incrément se rapproche du coût d'un `lock xadd` local.
- Avec `perf c2c`, la version non alignée montre des `HITM` sur la ligne concernée, la version alignée non.


**Localité**

- Pour un tableau de `Entry` de 64 octets, chaque accès touche une ligne distincte.
- Pour des tailles de quelques Ko à quelques Mo, les accès tiennent dans L1/L2/L3
- Au-delà de la LLC, les latences augmentent fortement (DRAM).
- Les paliers correspondent aux tailles de cache données par `lscpu -C`
- Ils sont flous à cause de l'associativité, du prefetch et des TLB.


**Accès aléatoire**

- Les LLC misses augmentent (chaque accès est un miss si la région dépasse largement la LLC), et les TLB misses aussi.
- Le prefetch matériel ne détecte pas une permutation aléatoire.
- Un prefetch logiciel sur l'indice suivant (connu à l'avance dans le cycle) peut réduire la latence si la distance est bien choisie : trop tôt, la ligne est évincée
- Trop tard, elle n'est pas prête.
- Il ne réduit pas le nombre de misses, il en cache la latence derrière du travail.


**Pièges**

- Threads sur le même cœur physique (SMT) → pas de cohérence entre cœurs, faux négatif
- Compteurs suffisamment utilisés
- Mesure dominée par le coût du `thread::join` si trop peu d'itérations
- Compilateur qui vectorise ou supprime.


## E.3 TP 3 : TLB : 4 Ko, 2 Mo et 1 Go

**Attendu**

- Un parcours de cycle aléatoire sur des entrées de 64 octets (une par ligne), avec un nombre d'accès suffisant (plusieurs millions) pour dominer le surcoût de construction.
- En 4 Ko, quand la région dépasse la portée du TLB (quelques Mo à dizaines de Mo pour les pages de 4 Ko), les `dTLB-load-misses` augmentent et la latence par accès aussi.
- En 2 Mo (THP ou hugetlbfs), le nombre d'entrées TLB nécessaires chute d'un facteur ~512 : la latence est plus basse et plus stable sur les grandes régions.
- En 1 Go, pour les très gros buffers, la pagination disparaît pratiquement.


**Vérifications**

- `grep -E 'AnonHugePages|HugetlbPages' /proc/<pid>/smaps_rollup`
- `/proc/meminfo` (`HugePages_Total/Free`, `AnonHugePages`), `/sys/kernel/mm/hugepages/`, compteurs `dTLB-load-misses` et `dtlb_load_misses.walk_completed` (noms variables).
- Pour THP, vérifier `enabled` et `defrag`
- Une région non alignée ou trop fragmentée peut ne pas obtenir de huge page.
- Pour hugetlbfs, le `mmap` échoue si le pool est vide ou si la taille n'est pas un multiple de 2 Mo
- Il faut mapper avec `MAP_HUGETLB | MAP_HUGE_2MB` et pré-toucher/populate.


**NUMA**

- `numactl --cpunodebind=0 --membind=1` force un accès distant
- La latence et les compteurs montrent la pénalité.
- Vérifier la répartition des huge pages par nœud (`/sys/devices/system/node/node*/meminfo`)
- Une page géante allouée sur le nœud distant ne réduit pas la latence NUMA.


**Pièges**

- Mesure sur une région trop petite (tout tient dans le TLB)
- THP non appliqué (compaction, alignement, mode `never`)
- Pool hugetlb insuffisant
- Pré-toucher sans vérifier le placement
- Confondre réduction des TLB misses et réduction des cache misses (les deux se cumulent).


## E.4 TP 4 : NUMA, first-touch et politiques

**First-touch naïf**

- Le thread principal sur le nœud 0 alloue et initialise
- Toutes les pages sont sur le nœud 0.
- Le thread du nœud 1 lit des pages distantes : latence plus élevée, bande passante réduite.
- `numastat -p <pid>` confirme que les pages du processus sont sur le nœud 0 et `/proc/<pid>/numa_maps` affiche par exemple `N0=65536 N1=0`.
- Les compteurs `numa_hit`/`numa_miss` ne mesurent pas les lectures distantes : `numa_miss` signale seulement qu'une allocation contrainte vers un nœud n'a pas pu être satisfaite sur ce nœud.


**Correction par first-touch local**

- Chaque thread alloue, initialise et utilise ses propres buffers
- Ses pages sont sur son nœud.
- C'est la solution la plus simple et la plus robuste pour des buffers par thread.
- Pour des buffers partagés, appliquer `mbind`/`set_mempolicy` **avant** le premier toucher, ou utiliser une politique par défaut (`MPOL_BIND`) sur le thread allocateur.
- `MPOL_BIND` avec `MPOL_MF_STRICT` échoue si la mémoire ne peut être placée sur le nœud demandé : comportement souhaitable pour ne pas obtenir silencieusement une page distante, mais il faut gérer l'échec.


**`MPOL_PREFERRED`**

- Tolère le repli sur un autre nœud
- Pratique si le nœud préféré peut être saturé, mais la localité n'est pas garantie.
- **`MPOL_INTERLEAVE`** : bande passante agrégée, latence et placement variables
- Rarement pour un buffer critique unique.


**Vérifications**

- `numastat -p`, `/proc/<pid>/numa_maps` (nœud et nombre de pages par mapping), `numastat -m`, `smaps_rollup` pour les huge pages.
- `numa_maps` est le plus direct pour vérifier mapping par mapping
- Attention à la lecture (les compteurs peuvent être agrégés et évoluer).


**Pièges**

- Pages déjà touchées avant `mbind` → l'effet peut être partiel sans `MPOL_MF_MOVE`
- `numa_balancing` qui remigre
- Cgroup cpuset qui restreint les nœuds
- Pool hugetlb global non réparti
- Mémoire du nœud cible insuffisante.


## E.5 TP 5 : Isolation, bruit et IRQ

**Sans isolation**

- `cyclictest` montre des pics plus élevés et plus fréquents, surtout en VM.
- L'ordonnanceur, les IRQ, les timers et les kthreads peuvent s'exécuter sur le cœur choisi.


**Avec isolation**

- `isolcpus=2-7`, `nohz_full=2-7`, `rcu_nocbs=2-7`, `irqaffinity=0-1` et C-states limités réduisent généralement les pics et la latence maximale.
- Vérifiez dans `/proc/cmdline` que les paramètres sont actifs, dans `/sys/devices/system/cpu/isolated` et `nohz_full` que les CPU sont bien listés, et dans `/proc/interrupts` que les IRQ ne tombent plus sur le cœur critique.
- `ps -eo pid,psr,cls,rtprio,comm` vérifie les kthreads.


**Busy-poll vs réveil**

- Un thread qui poll supprime la latence de réveil et de scheduling, mais occupe le cœur.
- `cyclictest` avec `-m -n` dort entre les échéances
- Il mesure la latence de réveil, pas le busy-poll.
- Pour comparer, écrivez un petit programme qui échange des messages entre deux cœurs (Module 8) et mesurez aller-retour et latence de bout en bout.


**Sources de bruit à identifier**

- Tick résiduel, IRQ mal routée, `irqbalance` qui déplace, kthreads (`rcu*`, `ksoftirqd`, `watchdog`, `migration`), timers, SMT (thread frère actif), hyperviseur (steal), fréquence/C-states, thermique, mémoire (khugepaged, compaction), TLB shootdowns.
- Utilisez `ftrace`/`trace-cmd` ou `perf sched` pour corréler les pics avec les événements.


**Pièges**

- VM/cloud (l'hyperviseur domine, l'isolation est partielle)
- Modifications GRUB non appliquées
- `irqbalance` réactivé au redémarrage
- `nohz_full` sans `rcu_nocbs`
- `isolcpus` sans affinité explicite des threads
- Attentes irréalistes (Linux n'est pas un RTOS dur sans préparation spécifique).


## E.6 TP 6 : Audit et budget tick-to-trade

**Attendu** : un rapport structuré, reproductible, comprenant :

- inventaire matériel/firmware (CPU, microcode, BIOS, topologie NUMA, NIC, pilotes, PCIe, IOMMU, SMT, NPS/SNC) ;
- configuration système cible vs réelle (governor, turbo, C-states, THP/huge pages, swap, `numa_balancing`, isolation, IRQ, mitigations) ;
- mesures de bruit (`cyclictest`) et placement (IRQ, kthreads, affinité, NUMA) ;
- budget par étage (réception, décodage, carnet, décision, émission) avec p50/p99/p99.9/p99.99/max, durées, charges, coordinated omission ;
- analyse : causes probables des queues, limites de la mesure, risques (thermique, IRQ, fragmentation, dépendances) ;
- recommandations priorisées et vérifiables, avec rollback.

**Points de correction**

- Un budget qui somme des percentiles par étage pour obtenir un percentile global est faux
- Le total doit être mesuré de bout en bout.
- Un rapport sans charge/durée/version n'est pas reproductible.
- Un audit qui ne mentionne pas la sécurité (mitigations, BIOS, BMC, IOMMU, accès) est incomplet.
- Les mesures doivent indiquer l'incertitude et les facteurs non contrôlés (VM, trafic de fond, fréquence).


---

## E.7 Corrigé de l'examen : Partie 1

1. **Moyenne vs queue** : la moyenne est dominée par le cas courant :
    - P99.9 à 5 ms signifie qu'un événement sur mille subit un retard de 5 ms, ce qui peut faire manquer une opportunité, déclencher un rejet ou un risque.
    - Pour un HFT, la queue et le jitter déterminent la performance et le risque.
    - Métriques : p50, p99, p99.9, p99.99, max, histogramme, taux d'événements en retard/perdus, latence par étage, nombre de pics par heure, stabilité dans le temps.


2. **Coordinated omission** : dans une boucle fermée, le générateur attend la réponse avant d'envoyer la requête suivante :
    - Si le système ralentit, le générateur ralentit aussi et n'envoie pas les requêtes qui auraient dû s'accumuler.
    - La distribution mesurée exclut donc les retards subis par les requêtes « manquées ».
    - Exemple : un service qui traite normalement en 100 µs mais bloque 100 ms une fois par seconde
    - Un générateur qui attend chaque réponse ne verra qu'une latence de 100 µs pour les requêtes traitées et sous-estimera fortement la latence subie par un flux à débit constant.
    - Correction : générateur à cadence fixe (boucle ouverte), horodatage de l'échéance prévue et de la fin réelle, comptage des requêtes en retard/abandonnées.


3. **Compteur global** : tous les threads écrivent la même ligne :
    - Chaque `fetch_add` est un RMW qui exige la propriété exclusive, invalide la ligne chez les autres cœurs et provoque des transferts de cohérence
    - Le débit s'effondre.
    - Corrections : (a) compteurs par cœur/shard dans des lignes séparées (`alignas(64)`), agrégés périodiquement hors du hot path
    - (b) réduire la fréquence de mise à jour (batch), ou remplacer le compteur partagé par des messages vers un thread propriétaire.


4. **Relaxed dans un anneau SPSC** : `head` et `tail` sont des indices de synchronisation :
    - Le producteur écrit les données puis fait `head.store(n, release)`, le consommateur fait `head.load(acquire)` avant de lire les données.
    - Les indices `tail`/`head` internes peuvent être lus en `relaxed` quand leur rôle ne publie pas de données : par exemple, le producteur lit `tail` en `acquire` pour vérifier l'espace (ou `relaxed` si la seule conséquence est un faux « plein » temporaire, sans danger), et le consommateur met à jour `tail` avec `release` pour que le producteur ne réutilise pas un emplacement avant que la lecture soit terminée.
    - Les données elles-mêmes ne doivent jamais être publiées par un simple `relaxed`.
    - À retenir : `release` sur la publication de `head` et sur la libération de `tail`
    - `acquire` en face
    - `relaxed` pour les lectures d'indices dont la course est bénigne (faux plein) et les opérations internes.


5. **Accès aléatoire 256 Mo** : ordre des leviers : (1) réduire l'empreinte/améliorer la localité (structures compactes, pré-calcul, tri par adresse, batch)
    - (2) huge pages (THP `MADV_HUGEPAGE` ou hugetlbfs) pour réduire les TLB misses, avec pré-touch et vérification
    - (3) prefetch logiciel si les indices suivants sont connus à l'avance (par exemple parcours d'un cycle avec next)
    - (4) vérifier le placement NUMA (mémoire locale) et l'isolation
    - (5) éventuellement paralléliser sur plusieurs cœurs pour la bande passante, si le débit le permet.
    - Vérifier chaque étape avec `perf stat` (`LLC-load-misses`, `dTLB-load-misses`), `smaps_rollup`, et la latence par accès.
    - Attention : les huge pages réduisent les TLB misses mais pas les cache misses
    - Le prefetch réduit la latence apparente mais pas le nombre de misses.


6. **`isolcpus` et IRQ** : `isolcpus` retire les CPU de l'ordonnanceur général mais ne déplace pas les IRQ, les timers, les kthreads, ni les IPI.
    - Mécanismes : (a) IRQ de la NIC routée sur le cœur isolé → `irqaffinity`, `smp_affinity_list` des IRQ, désactiver/configurer `irqbalance`, RSS/XPS
    - (b) tick/timers → `nohz_full` et vérification des tâches résiduelles
    - (c) kthreads RCU/migration/watchdog → `rcu_nocbs`, affinité, `irqaffinity`, `nohz_full`
    - (d) IPI de TLB shootdown et `membarrier` → éviter les modifications de mapping, `fork`, `munmap` sur les cœurs critiques
    - (e) NMI/watchdog → paramètres noyau si approprié, en gardant une supervision externe.


7. **`nohz_full` et `rcu_nocbs`** : `nohz_full` arrête le tick sur les CPU listés quand un seul thread y tourne, ce qui supprime les interruptions de timer périodiques
    - Mais RCU peut encore réveiller ces CPU pour exécuter des callbacks.
    - `rcu_nocbs` déporte ces callbacks sur des kthreads dédiés, permettant au CPU isolé de rester sans tick.
    - Une configuration partielle (nohz_full sans rcu_nocbs) laisse des réveils RCU et des ticks reprendre
    - À l'inverse, `rcu_nocbs` seul ne supprime pas le tick.
    - Vérifier la cohérence avec la version du noyau et `rcu_nocb_poll` selon les cas.


8. **Fréquence qui baisse sous charge** : causes possibles : limite de puissance (PL1/PL2, PPT), throttling thermique (ventilation, pâte, température ambiante), configuration BIOS (profil énergétique), governor/HWP qui ajuste, turbo désactivé ou limité par le nombre de cœurs actifs, limite de courant, bug/erreur de capteur.
    - Décisions : mesurer `turbostat` (fréquence, PkgWatt, Temp, throttle counts), vérifier BIOS/refroidissement, fixer governor `performance`, plafonner/désactiver turbo pour la stabilité, vérifier les limites de puissance, documenter la fréquence soutenue et refaire les tests à chaud
    - Si la charge réelle nécessite plus de performance, envisager un refroidissement supérieur ou un matériel plus adapté.
    - Ne pas se contenter de désactiver les alertes.


9. **TLB shootdown** : invalidation des traductions sur d'autres cœurs via IPI :
    - Même un cœur isolé reçoit l'IPI s'il a le mm actif.
    - Opérations applicatives : `munmap`/libération de gros blocs (retour au système, allocateur qui rend la mémoire), `mprotect` (changement de droits), `mremap`, `fork`/`clone` de processus, `madvise` qui modifie le placement ou le repliement (par exemple `MADV_DONTNEED`/`MADV_FREE`/`MADV_COLLAPSE`), chargement/déchargement de bibliothèques (`dlopen`), croissance de pile, etc. En HFT : pré-allouer, éviter les mappings dynamiques, séparer les threads qui modifient les mappings.


10. **Désactiver les mitigations pour 5 %** : (1) le serveur est multi-clients, donc les données et le code d'autres clients peuvent être exposés
    - Une attaque Spectre/Meltdown exploitant un cœur partagé peut lire des données sensibles, et le risque juridique/sécuritaire dépasse un gain de 5 %
    - (2) une décision de ce type doit être une exception documentée, limitée à un serveur strictement dédié et isolé, après analyse de risque, test des performances réelles (le gain de 5 % est souvent une estimation) et validation sécurité
    - (3) l'alternative est de réduire les transitions (moins d'appels système, polling, batching) et d'optimiser le hot path, ce qui peut apporter un gain supérieur sans exposer les données.
    - Refuser la désactivation globale en production multi-clients.


## E.8 Corrigé de l'examen : Partie 2

### Exercice 2.1

1. Les percentiles ne s'additionnent pas : le p99.9 du total n'est pas la somme des p99.9 de chaque étage, car les événements qui atteignent la queue de plusieurs étages ne sont pas les mêmes.
    - La somme des p99 donne une borne pessimiste (inégalité de Boole) : la probabilité qu'un étage au moins dépasse son p99.9 est au plus la somme des probabilités (ici quelques 0,1 % × 6), mais les dépassements peuvent être corrélés (un pic réseau peut aussi ralentir l'émission).
    - Le total mesuré (121 µs) est supérieur à la somme des p99 (63 µs) et égal à la somme des p99.9 (121 µs) dans cet exemple, ce qui illustre qu'il faut mesurer le total de bout en bout.


2. Hypothèse : l'émission attend une entrée dans le TX ring ou une complétion, ce qui dépend de la congestion réseau, du débit d'émission, de la taille du ring ou d'un backpressure du venue.
    - Expérience : instrumenter le temps d'attente d'une entrée dans le TX ring, la taille du ring, le nombre de complétions en attente, le débit d'émission, corréler avec les pics
    - Vérifier `ethtool -S`, `ip -s link`, les drops, la latence de la NIC, la charge du cœur et les IRQ.
    - Regarder aussi si le p99.9 augmente avec le taux d'émission (test en paliers) et si agrandir le TX ring ou changer la politique de backpressure réduit la queue (au prix de la mémoire et du risque de rafale).


3. Actions prioritaires possibles : (a) traiter l'émission (ring plus grand, backpressure explicite, éviter l'attente synchrone, vérifier le débit et les drops), c'est le p99.9 le plus élevé (20 µs)
    - (b) traiter le décodage (12 µs p99.9 pour 3 % de messages optionnels) en prévoyant un chemin rapide pour les messages courants et un chemin lent hors critique, ou en pré-traitant ces attributs
    - (c) vérifier la décision (15 µs p99.9) pour des branches imprévisibles, des calculs ou des allocations cachées.
    - Estimation : réduire l'émission de 20 à 10 µs et le décodage de 12 à 4 µs pourrait ramener le p99.9 total autour de 90-100 µs, mais c'est à mesurer
    - Ne pas promettre sans expérience contrôlée.
    - Le p50 (50 µs) est dominé par la propagation (40 µs) : le plancher physique est déjà à 40 µs, donc la marge logicielle est limitée.


### Exercice 2.2

1. Deux sources : (a) `counters[2]` : deux `uint64_t` contigus (16 octets) sur la même ligne de cache, chaque thread écrit le sien → false sharing, invalidations mutuelles
    - (b) `total` atomique partagé : tous les 1 000 messages, les deux threads font un `fetch_add` sur la même ligne → true sharing et RMW (lock), coût de cohérence à chaque mise à jour, même avec `relaxed`.


2. Structure : `struct alignas(64) PaddedCounter { uint64_t messages = 0; uint64_t pending = 0; };` par thread, sur des lignes séparées.
    - Chaque thread incrémente son compteur local (non atomique, car un seul écrivain), et accumule ses mises à jour dans `pending`
    - Quand `pending` atteint un seuil (par exemple 1000), il publie vers `total` avec `fetch_add(pending, relaxed)` puis remet `pending` à 0.
    - L'incrément local n'a pas besoin d'atomicité
    - `total` reflète exactement le nombre de mises à jour (chaque message contribue une fois, par lots).
    - Pour `counters[i]`, un seul thread l'écrit : pas besoin d'atomic
    - Le lecteur externe doit le lire avec précaution (ou via un snapshot/synchronisation), mais l'écrivain n'a pas de contention.
    - Si chaque thread doit être lu sans synchronisation, utiliser un `std::atomic<uint64_t>` local `relaxed` dans la ligne du thread, avec `alignas(64)`, ce qui reste sans contention.


3. Vérification : mesurer le débit et la latence avant/après, `perf stat` (cycles, instructions, cache misses), `perf c2c` (HITM sur les compteurs et sur `total`).
    - Réserves : le gain dépend du taux de publication (tous les 1 000 messages) et du nombre de threads
    - Un seuil trop élevé retarde la visibilité de `total` (si un lecteur externe en a besoin en temps réel) et peut sous-compter en cas de crash (il faut accepter ou journaliser les `pending` non publiés)
    - Le benchmark ne représente pas forcément la charge réelle
    - L'alignement augmente l'empreinte mémoire.


### Exercice 2.3

1. Mécanisme : le buffer est alloué et initialisé par le thread du nœud 0 → toutes les pages sont sur le nœud 0 (first-touch).
    - Les threads du nœud 1 font des accès distants, plus lents et en bande passante réduite.
    - Corrections : (a) **first-touch local** : chaque thread alloue et initialise sa portion de buffer (ou ses propres buffers)
    - Simple, robuste, mais nécessite un découpage clair et un buffer par thread ou des plages disjointes
    - (b) **politique explicite** : `mbind`/`set_mempolicy` `MPOL_BIND` sur le nœud cible avant le toucher
    - Garantit le placement, mais peut échouer si la mémoire du nœud est insuffisante
    - `MPOL_PREFERRED` tolère le repli
    - (c) **interleave** : `MPOL_INTERLEAVE` entre nœuds, ou répartition manuelle avec deux buffers
    - Plus simple à certains égards mais latence et placement variables, rarement idéal pour un flux critique unique
    - (d) déplacer les threads de traitement sur le nœud 0 (changer l'affinité) si le buffer doit rester unique
    - (e) utiliser des pools par thread et un allocateur NUMA-aware.


2. Vérifications : `numastat -p <pid>` (pages par nœud, hit/miss), `/proc/<pid>/numa_maps` (nœud et nombre de pages par mapping, détaillé), `numastat -m` (global), `smaps_rollup` pour les huge pages.
    - Le plus fiable pour un buffer donné est `numa_maps` (ou `move_pages` avec `MPOL_MF_MOVE`/`get_mempolicy` dans un test), car il montre le placement par région
    - `numastat` donne une vue agrégée.
    - Comparer avant/après correction et vérifier que `numa_balancing` n'a pas remigré les pages.


## E.9 Corrigé de l'examen : Partie 3

### Cas 1 : Le carnet qui « rame le vendredi soir »

1. Facteurs plausibles, par ordre décroissant (discutable, une justification cohérente est acceptée) :

   - **Charge et files** : débit ×4, files qui s'allongent, backpressure, latence d'attente (même si le CPU n'est pas à 100 %, un étage peut saturer).
   - **IRQ sur le cœur 6** : la NIC partage un cœur avec un thread de carnet → interruptions, softirqs et contention de cache sur le hot path.
   - **Migrations et context switches** : threads non épinglés ou mal isolés, scheduler qui déplace, caches froids à chaque migration.
   - **Allocations dynamiques** : `std::vector` qui grandit pendant la journée → réallocations, copies, défauts de page, `mmap`/`munmap`, fragmentation ; les `page-faults` le confirment.
   - **Pression mémoire et THP/TLB** : `LLC-load-misses` et `dTLB-load-misses` élevés, croissance des structures, fragmentation, THP qui ne s'applique pas ou qui se replie (`khugepaged`/compaction), TLB shootdowns.
   - **Fréquence/throttling** : baisse de 3,6 à 3,0 GHz sous charge → plus de cycles pour le même travail, latence accrue ; thermique/limite de puissance ou configuration.
   - **Bruit système** : `kswapd`, `kcompactd`, `khugepaged`, RCU, logs, sauvegardes, autres services, co-tenants (VM).
   - **Mesure** : coordinated omission ou instrumentation qui fausse la queue (moins probable si le problème est métier réel, mais à vérifier).

2. Plan : (a) qualifier la métrique et vérifier la coordinated omission/les logs :
    - (b) collecter hors hot path : latence par étage sur 30 min, CPU par cœur, `perf stat` court, `turbostat`, `/proc/interrupts`, `softirqs`, `numastat`, `/proc/vmstat`, `smaps_rollup`, `pressure`
    - (c) vérifier affinité/IRQ (lecture seule) : `taskset -pc`, `/proc/irq/*/smp_affinity_list`, `ps -eo psr,cls,comm`, `systemctl status irqbalance`
    - (d) identifier les corrélations horodatées entre pics et événements (IRQ, page faults, THP, throttling, sauvegardes) via `trace-cmd`/`bpftrace` ciblé à faible échantillonnage, ou logs
    - (e) analyser le code : où `std::vector` grandit, où des verrous/allocations/I/O existent, branchement etc.
    - (f) formuler des hypothèses et tester sur un banc reproduisant la charge ×4 (pas en production), une modification à la fois
    - (g) documenter et mesurer l'effet.
    - Précautions : ne pas lancer `perf record` lourd ni `strace` en continu sur le hot path en production
    - Limiter la fréquence
    - Utiliser des agrégats
    - Préserver les journaux
    - Prévoir une fenêtre et un rollback.


3. Plan d'action : **court terme** : router l'IRQ NIC hors du cœur 6 (ou déplacer le thread), épingler les threads et vérifier l'affinité, pré-allouer/réserver les buffers du carnet, désactiver les allocations dynamiques dans le hot path, vérifier governor/fréquence/refroidissement.
    - **Structurel** : pools par cœur, `std::vector` remplacé par des buffers pré-dimensionnés et réutilisés, découpage du carnet par instrument/shard avec un écrivain par donnée, files SPSC, placement NUMA et huge pages pré-touchées, isolation des cœurs et IRQ, séparation du logging et de la supervision sur des cœurs dédiés, monitoring des files et backpressure.
    - **Prévention** : tests de charge ×4 en pré-production, budget de latence par étage, alertes sur p99.9, revue des allocations dans le hot path, checklist de déploiement, suivi thermique/fréquence.
    - Pour chaque action : gain attendu (qualitatif ou estimation mesurée), coût (dev/ops/matériel), risque (complexité, régression, sécurité)
    - Prioriser les actions à fort impact et faible risque (IRQ, affinité, pré-allocation) avant les refontes.


### Cas 2 : Le passage à 2 Mo qui ne tient pas ses promesses

1. Les pages géantes réduisent le nombre d'entrées TLB et donc les TLB misses en moyenne, d'où l'amélioration moyenne.
    - Mais THP peut nécessiter une **compaction** ou un repliement par `khugepaged` au moment où la mémoire est fragmentée ou sous pression
    - Ces opérations bloquent ou consomment du CPU et créent des pics.
    - De plus, une page géante peut être scindée (`mprotect`, `munmap` partiel) puis reformée, générant des TLB shootdowns et de la variabilité.
    - Les `compact_stall` et `thp_fault_alloc` élevés confirment ce mécanisme.
    - Enfin, la répartition inégale des HugePages entre nœuds peut créer des accès distants.


2. Le conteneur impose une limite mémoire : le noyau ne peut pas compacter au-delà de la limite, le reclaim et la fragmentation sont plus fréquents, et les pages géantes THP consomment 2 Mo contigus qui peuvent être difficiles à obtenir dans un cgroup sous pression
    - `khugepaged` et `kcompactd` peuvent intervenir plus souvent, et les défauts de page / l'OOM sont plus proches.
    - La fragmentation par d'autres services sur le même nœud NUMA rend l'obtention de blocs contigus de 2 Mo plus difficile et variable.
    - Le `MADV_HUGEPAGE` ne garantit pas l'allocation immédiate en 2 Mo
    - Le comportement dépend du mode THP, de `defrag`, de l'alignement, de la politique NUMA et de la pression.


3. Stratégie (a) THP + `MADV_HUGEPAGE` + pré-touche : simple, transparent, pas de pool à dimensionner, mais soumise à compaction/khugepaged, à la fragmentation, aux limites du cgroup et à la variabilité
    - Prérequis : mode `madvise`, alignement, pré-touch au démarrage, surveillance de `compact_stall`/`thp_*`, accepter un risque de pics ou utiliser `MADV_COLLAPSE` au démarrage.
    - Stratégie (b) hugetlbfs : pages pré-réservées, pas de compaction à la demande, placement NUMA contrôlable, latence plus prévisible
    - Inconvénients : dimensionnement statique/overcommit, épuisement du pool, gestion par nœud, échec d'allocation si pool vide, moins flexible dans un conteneur (le pool est global ou par nœud, pas par cgroup, et nécessite des privilèges/configuration hôte).
    - Prérequis : réserver les pages au boot, répartir par nœud, mapper/toucher localement, surveiller `HugePages_Free`, documenter la procédure.
    - Pour un système HFT dédié, (b) est souvent préféré pour la prévisibilité
    - Pour une plateforme conteneurisée mutualisée, (a) avec précautions ou des buffers plus petits peut être plus pragmatique, à condition de mesurer la queue.


4. Recommandation : (1) mesurer la queue et les événements (`compact_stall`, `thp_fault_alloc`, `khugepaged`, `numastat`, `smaps_rollup`) sur 24 h et par nœud
    - (2) pré-toucher et `MADV_COLLAPSE` les buffers au démarrage, éviter les cycles d'allocation/libération et les modifications de mapping
    - (3) si la queue reste inacceptable, passer à un pool hugetlbfs dédié, réservé par nœud, avec pré-touch et vérification au démarrage, ou réduire la taille des buffers pour limiter la pression
    - (4) ajuster les limites du cgroup et la marge mémoire, surveiller `pressure/memory` et OOM
    - (5) documenter le rollback (retour à THP/`never`, libération du pool, redémarrage contrôlé) et valider sur une charge représentative avant généralisation.
<!-- DETAIL:FIN -->
