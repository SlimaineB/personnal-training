# Module 8 : Cohérence, concurrence et communication inter-cœurs

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Dès que deux cœurs échangent des données, la latence ne dépend plus seulement du calcul : elle dépend d'un aller-retour de cohérence de quelques dizaines à quelques centaines de nanosecondes, et de la manière dont le compilateur et le processeur réordonnent les accès. Une file bien conçue transmet des millions de messages par seconde avec une queue faible ; un compteur global atomique ou deux variables sur la même ligne peuvent multiplier le coût par dix et créer des pics imprévisibles. Ce chapitre relie le matériel (cohérence, caches), le langage (`std::atomic`, ordres `relaxed`/`acquire`/`release`/`seq_cst`) et la conception (verrous, atomiques, anneaux SPSC) pour construire des échanges corrects et rapides.

## 2. L'intuition

> **À retenir** : cohérence matérielle et modèle mémoire du langage sont deux contrats distincts ; `release`/`acquire` sur un couple producteur-consommateur crée la relation happens-before nécessaire, `relaxed` seul ne suffit pas ; les atomiques et verrous contestés sérialisent sur une ligne de cache ; la SPSC répartit indices et données sur des lignes distinctes avec un seul écrivain par indice ; et toute mesure de communication épingle les threads sur des cœurs physiques distincts et rapporte la distribution complète.

## 3. La construction mentale

![Cohérence MESI, RFO et anneau SPSC](assets/diagrams/coherence-caches.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **9.1 Le modèle mémoire, du matériel au langage**
- **9.2 Verrous, atomiques et files**
- **9.3 Anneau SPSC : implémentation**
- **9.4 Latence, débit inter-cœurs et pièges**

## 4. Le mécanisme réel

### 9.1 Le modèle mémoire, du matériel au langage

La **cohérence** garantit que tous les cœurs finissent par voir la même valeur pour une même adresse, selon un ordre cohérent par ligne (MESI/MOESI). Le **modèle mémoire** est un contrat différent : il définit quels réordonnancements le compilateur et le processeur peuvent faire, et donc ce qu'un thread peut observer des écritures d'un autre. Sur x86, le modèle est **x86-TSO** (*Total Store Order*) : les lectures ne passent pas devant les lectures, les écritures ne passent pas devant les écritures, mais un *store* peut rester dans un **store buffer** et une lecture ultérieure d'une autre adresse peut passer devant lui. C'est le réordonnancement *store → load*. Une lecture de la même adresse que le store en attente est servie par **store-to-load forwarding**, ce qui préserve le comportement mono-thread ; une lecture sur une autre adresse peut voir l'ancien état.

Conséquence pratique : deux écritures A puis B dans un thread peuvent être observées B puis A par un autre cœur, même sur x86. Une instruction `mfence` ou une opération atomique à préfixe `lock` draine le store buffer et impose l'ordre. Sur ARM et PowerPC, les modèles sont plus faibles et nécessitent des instructions explicites (`dmb`, `ldar`, `stlr`) ; le code doit donc raisonner selon le modèle C++11, pas selon le comportement accidentel de x86, sinon il peut échouer après un changement de compilateur, d'optimisation ou d'architecture.

Le modèle C++11 définit quatre ordres principaux. `memory_order_relaxed` garantit l'atomicité seule, sans synchronisation. `memory_order_release` sur une écriture garantit que toutes les écritures précédentes du thread sont visibles avant elle par un lecteur qui fait un `acquire` correspondant. `memory_order_acquire` sur une lecture voit les écritures publiées par un `release` et interdit que les accès suivants soient réordonnés avant elle. `memory_order_acq_rel` combine les deux pour les opérations lecture-modification-écriture. `memory_order_seq_cst` impose en plus un ordre total cohérent entre toutes les opérations `seq_cst` ; c'est la valeur par défaut, la plus intuitive mais souvent plus coûteuse et rarement nécessaire.

Le motif producteur-consommateur est la clé de tout le reste : le producteur écrit les données (non atomiques), puis publie avec un **release store** sur un index ou un drapeau ; le consommateur fait un **acquire load** du drapeau, puis lit les données. La relation **happens-before** ainsi créée garantit que le consommateur voit les données dans l'état publié. Sans cela, le compilateur peut déplacer la lecture des données avant la vérification du drapeau, ou le matériel peut servir une valeur ancienne. Avec `relaxed` des deux côtés, l'atomicité du drapeau est préservée mais rien ne garantit la visibilité des données. En C, on utilise `stdatomic.h` ou les builtins `__atomic_*` ; `volatile` n'est **pas** une primitive de concurrence : il empêche certaines optimisations du compilateur mais n'offre ni atomicité ni ordonnancement entre threads.

Un **data race** (accès concurrent non synchronisé dont au moins un est une écriture) est un comportement indéfini en C/C++, pas seulement un résultat imprévisible. Les **torn reads** (lecture d'une valeur partiellement mise à jour) sont possibles sur des structures composées ou des accès non atomiques mal alignés, même si x86 garantit l'atomicité des accès alignés jusqu'à 64 bits. Un `std::atomic` ne protège que l'objet atomique et les accès reliés par une relation happens-before correcte : il ne rend pas atomique le reste d'une structure. Une **barrière** explicite (`std::atomic_thread_fence(acquire/release)`) encadre plusieurs accès mais se place facilement mal ; préférez les paires `release`/`acquire` sur des variables atomiques, plus faciles à raisonner.

### 9.2 Verrous, atomiques et files

Un **mutex** est simple à raisonner mais coûte cher quand il est contesté : changement de contexte ou `futex`, risque de famine, et **inversion de priorité** en temps réel (un thread `SCHED_FIFO` qui attend un thread non temps réel). `PTHREAD_PRIO_INHERIT` existe si le noyau le supporte, mais le hot path doit éviter les verrous bloquants. Un **spinlock** évite le réveil et convient à des sections critiques très courtes sur des cœurs dédiés, mais un verrou partagé fait ping-ponguer sa ligne de cache ; si le détenteur est préempté, les autres tournent à vide, et sur SMT le thread frère peut empêcher le détenteur de progresser. Des variantes à backoff, ticket ou MCS réduisent la contention mais restent des points de sérialisation.

Les **atomiques** (`fetch_add`, `compare_exchange`) coûtent plus que des charges/stores simples : une opération RMW implique un accès exclusif et une barrière. Quand un seul cœur touche la ligne, le coût est de quelques dizaines de cycles ; quand plusieurs cœurs contestent la même ligne, chacun doit l'obtenir en exclusivité, ce qui déclenche invalidations et transferts à chaque tentative : le débit s'effondre et la latence par opération augmente d'un ordre de grandeur. C'est pourquoi un compteur global incrémenté par tous les threads est un mauvais choix : préférez des compteurs par cœur ou par shard, agrégés hors hot path.

Les **files sans verrou** se classent par nombre de participants : **SPSC** (un producteur, un consommateur), **MPSC**, **MPMC**. La SPSC est simple et efficace ; la MPMC est beaucoup plus complexe (risque d'**ABA**, de réutilisation mémoire, de faim) et rarement nécessaire sur un chemin critique où l'on préfère une file par paire de threads ou un thread propriétaire qui reçoit des messages. Les opérations `compare_exchange` doivent se méfier de l'**ABA** : un CAS réussit parce que la valeur est revenue à A, alors qu'elle a changé entre-temps, ce qui peut masquer une modification ou une réutilisation mémoire ; des compteurs de version ou des pointeurs marqués (tagged pointers) corrigent le problème. Les **seqlocks** servent aux snapshots de configuration lus souvent et écrits rarement : l'écrivain rend une version impaire, écrit, puis republie une version paire ; le lecteur relit la version et recommence si elle a changé. **RCU** va plus loin pour les structures très lues et rarement modifiées : le lecteur entre dans une section sans verrou, l'écrivain publie une nouvelle version et attend une période de grâce avant de libérer l'ancienne, ce qui convient aux tables de configuration mais pas au hot path s'il faut allouer ou attendre.

Le principe de conception transversal est **un écrivain par donnée** : si un seul thread modifie une structure, il n'y a pas de contention sur cette structure, et les autres la lisent par messages ou snapshots. Le passage de messages transfère la propriété plutôt que de partager un état mutable ; il exige de gérer la durée de vie des buffers (pools, crédits de retour) et de ne pas copier inutilement. **Backpressure** : quand une file est pleine, le producteur doit avoir une politique explicite (attendre, abandonner le plus ancien, rejeter le nouveau, alerter) et ne jamais écraser des données non consommées. Un verrou protège un état, un canal transfère une responsabilité, un anneau organise un flux : ne les confondez pas.

### 9.3 Anneau SPSC : implémentation

Un anneau **SPSC** (*Single Producer, Single Consumer*) transmet des messages d'un cœur à un autre sans verrou. Les éléments de conception sont toujours les mêmes. La **capacité** est une puissance de deux pour remplacer le modulo par un masque (`idx & (N - 1)`). Les **indices** `head` (prochain emplacement à écrire, modifié par le producteur) et `tail` (prochain emplacement à lire, modifié par le consommateur) sont **monotones** et non masqués : leur différence donne le nombre d'éléments et gère le retour à la ligne modulo $2^{64}$ tant que la file ne dépasse pas sa capacité. Chaque côté est **seul écrivain** de son indice et lit l'indice de l'autre avec `acquire` ; ses propres accès utilisent `relaxed`. `head` et `tail` sont placés sur des **lignes de cache distinctes** (`alignas(64)`) pour éviter le false sharing, et le buffer de messages est contigu.

Le protocole du producteur : lire `tail` en `acquire`, vérifier `head - tail == N` (plein), écrire le message dans `buf[head & (N - 1)]`, puis `head.store(head + 1, release)`. Le `release` garantit que le contenu du message est visible avant le nouvel indice. Le consommateur : lire `head` en `acquire`, vérifier `tail == head` (vide), lire `buf[tail & (N - 1)]`, puis `tail.store(tail + 1, release)` pour libérer l'emplacement. Une variante à emplacement sentinelle limite la capacité à `N - 1` ; choisissez la convention explicitement, documentez-la et testez les cas limites (file vide, pleine, `N = 2`, saturation volontaire, très grand nombre de messages). Le type de message doit être trivialement copiable ; s'il contient des pointeurs ou des chaînes, la propriété et la durée de vie doivent être gérées par un pool ou un anneau de retour de crédits.

Dimensions pratiques : `N = 1024` entrées de 8 octets occupent 8 Kio de données ; un lot de 8 messages de 64 octets (512 octets) publié par un seul indice amortit le coût de cohérence, mais le premier message du lot attend que les huit soient prêts, ce qui ajoute jusqu'à sept périodes de production à sa latence. Un batch trop grand augmente la latence de queue, un batch trop petit multiplie les transferts de ligne. Les **sauts de séquence** dans les flux de marché (numéros de séquence manquants ou doublons) se détectent au-dessus de l'anneau ; l'anneau transporte des messages, la cohérence applicative (resynchronisation, snapshot, retransmission) se gère dans la stratégie. Le **warm-up** consiste à faire tourner la file à vide ou avec des messages d'entraînement pour chauffer pages, TLB, code et caches ; attention à ne pas laisser de données de test au démarrage du trading.

### 9.4 Latence, débit inter-cœurs et pièges

Quand un cœur écrit une ligne et qu'un autre la lit, le transfert passe par la hiérarchie de cohérence : L1/L2, LLC, interconnexion. Un **ping-pong** entre deux cœurs (chacun incrémente un compteur et attend l'autre) mesure un aller-retour : souvent 100 à 200 ns intra-socket, soit 50 à 100 ns par sens, et 200 à 400 ns ou plus entre sockets. Ce coût comprend la propagation de la requête, l'accès chez le propriétaire, le transfert et la mise à jour des états, mais ni le traitement applicatif, ni le réveil d'un thread endormi, ni la copie de messages plus gros qu'une ligne. Pour un aller simple, des horodatages TSC synchronisés sont délicats : les TSC de deux sockets peuvent avoir un décalage ou une dérive ; préférez un aller-retour ou des timestamps matériels.

La latence et le débit ne se mesurent pas de la même manière. Le débit se mesure en messages par seconde sur des lots de tailles variées, en vérifiant que le producteur et le consommateur restent réellement concurrents ; sinon on mesure le temps du producteur seul puis du consommateur seul. La latence se mesure de bout en bout ou par ping-pong, avec des threads épinglés sur des cœurs physiques distincts (pas les frères SMT), sans migration, et avec la distribution complète (p50, p99, p99.9, max). Les pics viennent souvent du réveil, de la préemption, des IRQ, des TLB shootdowns ou du throttling, pas du protocole lui-même. Le TP associé mesure un anneau SPSC et compare alignement, capacité, batch et placement.

Pièges fréquents : tester sur x86 et conclure que `relaxed` suffit ; utiliser `volatile` comme drapeau ; mettre `relaxed` partout et perdre la visibilité des données ; oublier le `release` sur `tail` ou le `acquire` sur `head` ; placer `head` et `tail` sur la même ligne ; utiliser une capacité non puissance de deux avec un masque ; mal écrire la condition de plein (débordement silencieux) ; copier des objets non trivialement copiables ; oublier la politique de backpressure ; mesurer avec les deux threads sur le même cœur physique SMT ; ou comparer des débits sans vérifier la charge et la fréquence. Un dernier piège : croire qu'un `seq_cst` global est nécessaire partout ; il sérialise des opérations qui n'en ont pas besoin et coûte plus cher sans améliorer la correction si les paires `release`/`acquire` sont correctes.

## 5. L'application

**Objectifs du chapitre**

- Relier le modèle mémoire C++/C et le matériel : `relaxed`, `acquire`, `release`, `seq_cst`, barrières et dépendances.
- Choisir entre verrous, atomiques, files sans verrou et passage de messages selon le chemin critique.
- Concevoir un anneau SPSC sans contention, calculer sa capacité, gérer les sauts de séquence, le warm-up et le retour à la ligne.
- Comprendre les coûts de la communication inter-cœurs : partage de lignes, transferts de cache, latence et débit.
- Éviter les pièges : faux partage, ABA, torn reads, réordonnancement, débordement, absence de progrès, mesures biaisées.
- Réaliser des mesures fiables de l'échange de messages entre deux cœurs.

**Mise en pratique guidée**

- **8.5 TP associé : Mesurer un anneau SPSC** — implémenter un anneau SPSC, mesurer la latence et le débit entre deux cœurs, et observer l'effet du batch, de la taille et du placement.
  - Étapes : Programme complet prêt à copier

## 6. La vérification

1. Pourquoi un `release`/`acquire` est-il nécessaire entre l'écriture des données et la publication d'un index ?
2. Pourquoi `volatile` ne suffit-il pas pour un drapeau partagé entre threads ?
3. Pourquoi un anneau MPSC est-il plus difficile qu'un SPSC, et comment éviter cette complexité en HFT ?
4. Pourquoi un compteur atomique global peut-il devenir un goulot d'étranglement, et quelle est l'alternative ?
5. Pourquoi `head` et `tail` doivent-ils être sur des lignes différentes ?
6. Que mesure un ping-pong entre cœurs, et que ne mesure-t-il pas ?

<details>
<summary>Réponses</summary>

1. Parce que sans relation happens-before, le consommateur pourrait voir l'index avant que les données ne soient visibles, ou le compilateur/CPU pourrait réordonner les accès
    - `release` publie les écritures précédentes, `acquire` garantit que le consommateur les voit après avoir lu l'index.

2. Parce que `volatile` ne garantit ni atomicité, ni ordonnancement entre threads, ni synchronisation :
    - Il ne fait qu'empêcher certaines optimisations.
    - Il faut `std::atomic` (ou équivalent) avec des ordres adaptés.

3. Parce que plusieurs producteurs doivent se coordonner pour réserver des emplacements sans se marcher dessus (CAS, ABA, mémoire réutilisée), ce qui ajoute de la contention et de la complexité
    - En HFT, on préfère des files SPSC par paire de threads, du sharding ou un unique propriétaire de l'état.

4. Parce que tous les cœurs écrivent la même ligne de cache, ce qui provoque des invalidations et des transferts à chaque incrément :
    - On utilise des compteurs par cœur (shardés) agrégés hors du hot path.

5. Parce que le producteur écrit `head` et le consommateur écrit `tail` :
    - Sur la même ligne, chaque écriture invalide la ligne chez l'autre, créant du false sharing et des ralentissements.

6. Il mesure le coût d'un aller-retour de communication et de cohérence entre deux cœurs :
    - Il ne mesure pas la latence applicative de bout en bout, le débit, ni le coût du traitement des messages.


> **À retenir**
> - **Un écrivain par donnée**, et des messages plutôt que des états partagés mutables.
> - **`release`/`acquire`** pour publier et consommer ; `relaxed` pour les indices internes quand les barrières sont correctement placées.
> - **SPSC** est le choix sûr pour une communication point à point ; alignez les indices, évitez le false sharing.
> - **Batch, même socket, cœurs dédiés** ; mesurez les distributions de latence et le débit, pas seulement la moyenne.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Relier le modèle mémoire C++/C et le matériel : `relaxed`, `acquire`, `release`, `seq_cst`, barrières et dépendances.
> - Choisir entre verrous, atomiques, files sans verrou et passage de messages selon le chemin critique.
> - Concevoir un anneau SPSC sans contention, calculer sa capacité, gérer les sauts de séquence, le warm-up et le retour à la ligne.
> - Comprendre les coûts de la communication inter-cœurs : partage de lignes, transferts de cache, latence et débit.
> - Éviter les pièges : faux partage, ABA, torn reads, réordonnancement, débordement, absence de progrès, mesures biaisées.
> - Réaliser des mesures fiables de l'échange de messages entre deux cœurs.

**Durée** : 4 h · **Prérequis** : Modules 3-6.

## 8.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module réutilise les états de cohérence MESI/MOESI, le false sharing et les lignes de cache (Module 3), le TLB/shootdown (Module 4), la topologie NUMA (Module 5), l'ordonnancement (Module 6) et l'idée de pipeline (Module 2). Voici les termes de concurrence employés ensuite.

| Terme | Définition simple |
|---|---|
| **Cohérence** | garantie matérielle que tous les cœurs finissent par voir la même valeur pour une même adresse, selon un ordre cohérent par ligne (MESI/MOESI). |
| **Modèle mémoire** | contrat qui définit quels réordonnancements un compilateur et un CPU peuvent faire, et donc ce qu'un thread peut observer des écritures d'un autre. |
| **x86-TSO** | modèle mémoire de x86 : les lectures ne passent pas devant les lectures, mais un store peut rester dans un *store buffer* et une lecture ultérieure d'une autre adresse peut passer devant lui. |
| **Store buffer** | file interne qui retient les écritures en attente de devenir visibles dans le cache ; explique le réordonnancement store→load. |
| **Store-to-load forwarding** | une lecture de la même adresse que le store en attente est servie depuis le store buffer, ce qui préserve le programme mono-thread. |
| **Barrière / fence** | instruction ou contrainte de compilateur qui interdit certains réordonnancements (`mfence`, `lock`, `atomic_thread_fence`). |
| **`relaxed` / `acquire` / `release` / `seq_cst`** | ordres d'accès atomiques C++/C11 : atomicité seule / rend visibles les écritures publiées par un `release` / publie les écritures précédentes / ordre total global. |
| **Happens-before** | relation de visibilité garantie entre une écriture et une lecture synchronisées (par exemple `release` → `acquire` sur le même objet). |
| **RMW / CAS** | opération lecture-modification-écriture atomique (`fetch_add`, `exchange`) / *compare-and-swap* (`compare_exchange_*`) qui conditionne l'écriture à une valeur attendue. |
| **Data race / UB** | accès concurrent non synchronisé dont au moins un est une écriture ; en C/C++, c'est un comportement indéfini, pas seulement un résultat imprévisible. |
| **ABA** | un CAS réussit parce que la valeur est revenue à A, alors qu'elle a changé entre-temps, ce qui peut masquer une modification ou une réutilisation mémoire. |
| **Torn read** | lecture d'une valeur partiellement mise à jour (par exemple un `uint64_t` non atomique sur une plateforme où les accès ne sont pas atomiques) ; sur x86 les accès alignés ≤ 64 bits ne déchirent pas, mais les structures composées si. |
| **SPSC / MPSC / MPMC** | file à un producteur et un consommateur / plusieurs producteurs et un consommateur / plusieurs des deux ; la complexité et la contention augmentent avec le nombre de participants. |
| **Seqlock / RCU** | schéma de lecture sans verrou avec version (seqlock) / publication d'une nouvelle version et grâce avant libération (RCU) ; adapté aux lectures fréquentes et écritures rares. |
| **DMA** | accès mémoire direct par un périphérique (NIC, disque) sans passer par le CPU ; la propriété du buffer et les barrières doivent être explicites. |
| **Ping-pong de ligne** | migration répétée d'une ligne de cache entre cœurs à cause d'écritures partagées (false ou true sharing). |
| **Batch** | regroupement de plusieurs messages avant de publier un seul index, pour amortir le coût de cohérence. |
| **Backpressure** | politique du producteur quand la file est pleine : attendre, abandonner, compter une perte ou alerter ; ne jamais écrire par-dessus des données non consommées. |
| **`head` / `tail`** | dans un anneau SPSC : prochain emplacement à écrire (modifié par le producteur) / prochain emplacement à lire (modifié par le consommateur). |

**Pourquoi ce module compte.** Dès que deux cœurs échangent des données, la latence ne dépend plus seulement du calcul : elle dépend d'un aller-retour de cohérence dont l'ordre de grandeur est de **50 à 200 ns** intra-socket, davantage entre sockets. Une file SPSC bien conçue peut transmettre des millions de messages par seconde avec une latence de queue faible ; un compteur global atomique ou deux variables sur la même ligne peuvent multiplier le coût par 10 et créer des pics imprévisibles. Comprendre le modèle mémoire évite aussi les bugs les plus vicieux du HFT : un code qui « marche sur x86 » parce que le matériel ne réordonne pas ce qu'on croyait, puis échoue sur une autre architecture, un autre compilateur ou une autre optimisation. Ce module relie le matériel (cohérence, cache), le langage (`std::atomic`, ordres) et la conception (SPSC, un écrivain par donnée).

La **cohérence** est la règle qui garantit que tous les cœurs voient la même valeur pour une donnée partagée ; le **modèle mémoire** est le contrat qui dit dans quel ordre un thread peut observer les écritures des autres. Les deux ne sont pas la même chose : du matériel cohérent peut tout de même réordonner des accès du point de vue du programme, ce qui rend la synchronisation nécessaire. Les **atomics** et les ordres `Acquire`/`Release`/`SeqCst` servent à imposer les relations de visibilité dont le programme a besoin, sans payer une barrière globale inutile.

Le coût de la concurrence vient de la communication entre caches. Une ligne partagée en écriture doit être déplacée d'un cœur à l'autre ; deux variables indépendantes sur la même ligne créent du **false sharing**, et un compteur global incrémenté par tous les cœurs sérialise le trafic. Les **anneaux** (ring buffers) à producteur unique et consommateur unique sont populaires parce qu'ils transforment un partage coûteux en un échange de messages avec des indices atomiques, souvent alignés sur des lignes séparées.

Il faut aussi penser au **DMA** et aux périphériques : la NIC écrit dans des buffers mémoire sans passer par le CPU, ce qui nécessite des barrières et une gestion de propriété claire. Un verrou, un canal ou un anneau ne sont pas équivalents : le verrou protège un état, le canal transfère une responsabilité, l'anneau organise un flux. Le module aide à choisir le bon outil et à mesurer son coût réel : contention, latence de réveil, faux partage, migrations et réordonnancements.

## 8.1 Le modèle mémoire, du matériel au langage

Un compilateur peut réordonner des accès mémoire (tant que le comportement mono-thread est préservé), et le CPU peut exécuter des charges/stores dans un ordre différent de l'ordre du programme, en particulier sur x86 (où les stores peuvent être réordonnés avec des charges ultérieures : *store-load*). Les protocoles de cohérence garantissent qu'une fois qu'une écriture est visible, elle l'est pour tous les cœurs dans le même ordre par rapport à une même ligne, mais **pas** que deux écritures sur des lignes différentes arrivent dans l'ordre du programme pour un autre cœur.

Le mécanisme matériel qui rend cela possible est le couple de buffers de store/load et le modèle mémoire x86-TSO. Un cœur peut retirer une écriture du pipeline vers son *store buffer* sans attendre que la ligne soit en cache ; une lecture ultérieure sur la même adresse peut être satisfaite par le store buffer (*store-to-load forwarding*), mais une lecture sur une autre adresse peut passer devant le store en attente. C'est pourquoi deux écritures A puis B dans un thread peuvent être observées B puis A par un autre cœur sur x86. Une instruction `mfence` ou une opération atomique `lock` draine le store buffer et impose l'ordre ; un `release` compile généralement en une barrière qui empêche les stores suivants de passer avant, tandis qu'un `acquire` en x86 est souvent gratuit à l'exécution (le matériel ne réordonne pas les lectures entre elles) mais reste une barrière de compilation. Sur ARM, les deux peuvent nécessiter des instructions `dmb`/`ldar` explicites. Ce détail explique un piège courant : un code testé sur x86 avec des accès `relaxed` peut sembler correct pendant des années puis échouer sur ARM ou après une compilation différente, car le compilateur a réordonné les accès ou le matériel a un modèle plus faible. Il faut donc raisonner selon le modèle C++11 et non selon le comportement accidentel d'une architecture. Un exemple classique de réordonnancement est l'algorithme de Dekker ou les drapeaux d'initialisation : sans barrières, le compilateur peut hisser la lecture d'une donnée avant la vérification du drapeau. Les barrières `acquire`/`release` sur un couple de variables atomiques sont plus faciles à raisonner qu'un ensemble de `fences` dispersées, et coûtent moins cher qu'un `seq_cst` global qui sérialise toutes les opérations atomiques.

Le modèle mémoire C++11 (et C11) définit des **ordres** qui s'appuient sur des barrières matérielles et des contraintes de compilateur :

| Ordre | Effet | Usage |
|---|---|---|
| `memory_order_relaxed` | Aucune synchronisation ; seule l'atomicité est garantie | Compteurs, statistiques, indices dans un anneau avec barrières séparées |
| `memory_order_acquire` | Une charge voit les écritures `release` qui la précèdent ; interdit les réordonnancements suivants | Consommateur après lecture d'un drapeau/index |
| `memory_order_release` | Les écritures précédentes sont visibles avant cette écriture par un `acquire` correspondant | Producteur avant de publier une donnée |
| `memory_order_acq_rel` | Les deux | RMW dans un algorithme concurrent |
| `memory_order_seq_cst` | Ordre total cohérent entre toutes les opérations `seq_cst` | Valeur par défaut, plus coûteuse, souvent inutile |

**Le motif producteur-consommateur** : le producteur écrit les données (non atomiques), puis publie avec un **release store** sur un index ou un drapeau ; le consommateur fait un **acquire load** du drapeau, puis lit les données. Le `release`/`acquire` crée une relation *happens-before* : le consommateur est garanti de voir les données. Sans cela, le consommateur pourrait voir le drapeau avant les données, ou le compilateur pourrait déplacer la lecture avant la vérification.

```cpp
// Producteur
data = 42;
ready.store(true, std::memory_order_release);

// Consommateur
while (!ready.load(std::memory_order_acquire)) {}
assert(data == 42); // garanti
```

Sur x86, `release` est peu coûteux (les stores sont ordonnés), mais `acquire` empêche le réordonnancement du compilateur et des charges ; `seq_cst` peut nécessiter un `mfence` ou un `lock` selon l'opération. Sur ARM/PowerPC, les barrières sont plus coûteuses et explicites : le code portable doit utiliser les ordres C++ correctement, pas dépendre de x86.

### Mécanisme pas à pas : ce que garantit `release`/`acquire`

Reprenons le motif producteur-consommateur et suivons les événements dans l'ordre :

1. **Producteur : écriture des données.** `data = 42;` (non atomique) écrit dans le cache local, qui obtient la ligne en état **M** via un RFO si nécessaire. L'écriture n'est peut-être pas encore visible des autres cœurs (elle peut rester dans le store buffer ou la ligne n'est pas encore transférée).
2. **Producteur : publication.** `ready.store(true, memory_order_release)` garantit que *toutes* les écritures qui précèdent dans le thread producteur sont visibles avant (ou au plus tard avec) la publication de `ready`. Le compilateur ne peut pas déplacer `data = 42` après le store `release`, et le matériel ordonne le store `data` avant le store `ready` (sur x86, l'ordre des stores est déjà respecté, mais la contrainte compilateur reste indispensable).
3. **Consommateur : lecture du drapeau.** `ready.load(memory_order_acquire)` observe `true`. L'acquire garantit que toutes les écritures publiées par le `release` qui a rendu cette valeur visible sont **happens-before** la suite du thread consommateur : le compilateur ne peut pas déplacer `assert(data == 42)` avant la boucle, et le matériel ne peut pas servir une valeur ancienne de `data` après avoir vu `ready == true`.
4. **Consommateur : lecture des données.** `data` est lu avec la garantie de voir 42, même si `data` n'est pas atomique. La synchronisation porte sur la paire `release`/`acquire`, pas sur `data` elle-même.
5. **Ce que `relaxed` ne garantit pas.** Si le producteur utilisait `relaxed` pour `ready.store` et le consommateur `relaxed` pour `ready.load`, l'atomicité de `ready` serait préservée, mais rien n'empêcherait le compilateur de réordonner `data = 42` après la publication, ou le consommateur de lire `data` avant de voir `ready = true`. Le résultat serait un `assert` qui échoue de manière rare et difficile à reproduire.
6. **Pourquoi `seq_cst` coûte plus.** Un ordre `seq_cst` impose un ordre total cohérent entre *toutes* les opérations `seq_cst`, ce qui peut nécessiter un `mfence` ou une instruction `lock` et sérialiser des accès qui n'avaient pas besoin de l'être. Pour un drapeau unique producteur/consommateur, la paire `release`/`acquire` suffit et coûte moins cher.

**Exemple de coût.** Un `release`/`acquire` sur une ligne déjà dans le cache local coûte quelques cycles à quelques dizaines de cycles selon l'architecture ; le vrai coût apparaît quand la ligne `ready` ou les données doivent être transférées d'un cœur à l'autre : l'aller-retour de cohérence est de l'ordre de 50 à 200 ns intra-socket. Un `seq_cst` sur un compteur très partagé peut ajouter une sérialisation globale et faire chuter le débit. En HFT, on préfère donc des paires `release`/`acquire` sur des indices alignés et un découpage par cœur plutôt qu'un `seq_cst` global sur une structure commune.

**Erreur fréquente** : tester sur x86 et conclure que `relaxed` suffit, ou utiliser `volatile` comme barrière. Sur x86, le matériel ne réordonne pas les stores entre eux ni les lectures entre elles, ce qui masque certaines erreurs ; le compilateur, lui, peut toujours réordonner, et ARM/PowerPC exposent le problème. Un autre piège est de croire qu'un `std::atomic` rend automatiquement tout le reste de la structure atomique : il ne protège que l'objet atomique et les accès reliés par une relation happens-before correcte. **Lien HFT** : les anneaux SPSC, les drapeaux de configuration et les échanges NIC/application reposent tous sur ce contrat ; une erreur de barrière se manifeste par des messages corrompus ou perdus, pas par un crash immédiat.

**Barrières explicites** : `std::atomic_thread_fence(memory_order_acquire/release)` encadre un ensemble d'accès ; `std::atomic_signal_fence` n'est qu'une barrière compilateur. En C, `stdatomic.h` ou les builtins GCC (`__atomic_*`, `__sync_*`). Les barrières sont puissantes mais faciles à mal placer ; préférez les paires release/acquire sur des variables atomiques, plus faciles à raisonner.

**`volatile` n'est pas une primitive de concurrence** : il empêche certaines optimisations du compilateur (accès au matériel, signaux), mais n'offre ni atomicité ni ordonnancement entre threads. N'utilisez pas `volatile` pour un drapeau partagé entre threads ; utilisez `std::atomic` (ou le C équivalent).

## 8.2 Verrous, atomiques et files

- **Mutex** : simple à raisonner, mais un verrou contesté implique des changements de contexte ou de la famine ; en temps réel, un thread `SCHED_FIFO` qui bloque sur un mutex peut inverser les priorités (priority inversion) sans protocole d'héritage. `PTHREAD_PRIO_INHERIT` existe, mais le noyau doit supporter l'héritage ; le hot path doit éviter les verrous bloquants.
- **Spinlock** : attente active, adapté aux sections critiques très courtes sur des cœurs dédiés ; mais un spinlock partagé entre cœurs crée du trafic de cohérence (la ligne du verrou ping-pongue), et un thread préempté qui le détient bloque les autres. Les spinlocks avec backoff ou MCS/ticket réduisent la contention.
- **Atomiques** : `fetch_add`, `compare_exchange` ; un compteur atomique très sollicité par plusieurs cœurs devient un point chaud (cache line), même avec `relaxed`. Les opérations RMW (`lock xadd`, `lock cmpxchg`) coûtent plus que des charges/stores simples.
- **Files sans verrou** : une file **SPSC** (un producteur, un consommateur) est simple et efficace ; une file **MPMC** (multi-producteurs, multi-consommateurs) est beaucoup plus complexe (algorithme de type Vyukov, risques d'ABA, de mémoire réutilisée). Pour le HFT, on privilégie souvent des files SPSC par paire de threads, du sharding, ou un design où un seul thread possède l'état et les autres communiquent par messages.
- **Seqlock, RCU, hazard pointers** : techniques pour des lectures peu coûteuses et des écritures plus rares ; le modèle C++20/23 fournit `std::atomic_ref`, `std::atomic<std::shared_ptr>` (C++20) et des API de RCU (C++26/expérimentales). Pour le hot path, seqlock (version impaire pendant l'écriture, relire si impaire/change) est utile pour des snapshots de configuration lus souvent et écrits rarement.
- **Passage de messages** : au lieu de partager un état mutable, un thread propriétaire reçoit des messages par une file ; il n'y a pas de verrou sur l'état, mais il faut copier/déplacer les données ou transférer la propriété.

Derrière ces choix, le coût matériel d'une opération atomique dépend du nombre de cœurs qui touchent la même ligne. Un `lock xadd` ou un `lock cmpxchg` implique une opération atomique et une barrière ; quand un seul cœur travaille sur la ligne, il coûte quelques dizaines de cycles. Quand plusieurs cœurs contestent la ligne, chacun doit l'obtenir en exclusivité, ce qui déclenche des invalidations et des transferts à chaque tentative : le débit peut s'effondrer et la latence par opération augmenter d'un ordre de grandeur. Un mutex non contesté est très rapide, mais un mutex contesté implique un `futex` et un réveil de thread, avec un coût de plusieurs microsecondes et un risque d'inversion de priorité si un thread temps réel attend un thread non temps réel. Un spinlock a l'avantage d'éviter le réveil, mais si le détenteur est préempté, les autres cœurs tournent à vide en consommant de la cohérence ; sur SMT, le thread frère qui tourne sur le même cœur physique peut empêcher le détenteur de progresser. Un seqlock exploite le fait que les écritures sont rares : l'écrivain incrémente une version (impaire), écrit les données, puis incrémente à nouveau (paire) avec un `release` ; le lecteur lit la version, lit les données, puis relit la version avec un `acquire` et recommence si elle a changé ou est impaire. C'est sans verrou côté lecteur mais la lecture peut être répétée ; il faut que les données soient des types atomiques ou que les accès soient correctement protégés contre les accès concurrents et le déchirement. RCU va plus loin pour des structures lues très souvent et modifiées rarement : le lecteur entre dans une section critique sans verrou, l'écrivain publie une nouvelle version et attend une période de grâce avant de libérer l'ancienne, ce qui convient aux tables de configuration mais pas au hot path s'il faut allouer ou attendre.

**Principe de conception** : **un écrivain par donnée**. Si un seul thread modifie une structure, il n'y a pas de contention sur cette structure ; les autres la lisent par des messages ou des snapshots. Les compteurs par cœur (shardés) puis agrégés hors hot path sont souvent préférables à un compteur global atomique.

## 8.3 Anneau SPSC : implémentation

Un anneau SPSC (single-producer, single-consumer) transmet des messages d'un cœur à un autre sans verrou. Éléments clés :

- **Capacité puissance de deux** : le modulo devient un masque (`idx & (cap - 1)`).
- **Indices monotones** (non masqués) ou masqués ; avec des indices monotones, la différence donne le nombre d'éléments.
- **`head` et `tail`** : le producteur écrit `head` (release), le consommateur lit `head` (acquire) et écrit `tail` (release), le producteur lit `tail` (acquire). Placez-les sur des lignes différentes (Module 3) pour éviter le false sharing.
- **Mémoire** : chaque côté ne touche que sa partie ; côté producteur, tous les accès `relaxed`, puis `head.store(n, release)`. Côté consommateur, `head.load(acquire)`, lecture, puis `tail.store(n, release)`.
- **Pas de dépassement** : le producteur vérifie `(head + 1) & mask != tail` ou calcule l'espace libre ; le consommateur vérifie `tail != head`. Une file pleine peut être un cas normal (backpressure) : le producteur décide d'attendre, d'abandonner le message ou de déclencher une alerte, selon la politique métier.
- **Sauts de séquence** : en HFT, certains messages ont un numéro de séquence (prix, ordre). Le consommateur doit détecter les trous, les doublons et gérer la resynchronisation (snapshot, retransmission). L'anneau transporte les messages, mais la cohérence applicative se gère au-dessus.
- **Warm-up** : au démarrage, faites tourner la file à vide ou avec des messages d'entraînement pour que les pages, le TLB, le code et les caches soient chauds. Attention à ne pas laisser traîner de données de test une fois le trading commencé.

Détaillons la sémantique des indices pour éviter les erreurs classiques. `head` est le prochain emplacement à écrire, `tail` le prochain emplacement à lire ; la différence `head - tail` est le nombre d'éléments présents, comprise entre 0 et N. Le producteur ne modifie que `head`, le consommateur ne modifie que `tail`. Le producteur lit `tail` avec `acquire` avant de vérifier la capacité : il voit ainsi les libérations du consommateur ; le consommateur lit `head` avec `acquire` pour voir les données publiées. Quand le producteur écrit `buf_[h & (N - 1)]` puis publie `head = h + 1` avec `release`, le `release` garantit que toutes les écritures précédentes dans le buffer sont visibles avant la nouvelle valeur de `head`. Le consommateur qui lit `head` avec `acquire` est donc assuré de voir les données entières. Inversement, quand il a fini de lire et publie `tail` avec `release`, le producteur sait que l'emplacement est libre. Si `head` et `tail` étaient sur la même ligne, chaque publication du producteur invaliderait le cache du consommateur et réciproquement, même si les deux variables sont logiquement indépendantes ; c'est pourquoi on les aligne sur des lignes distinctes. Attention à la distinction entre capacité N et places utilisables : dans l'implémentation ci-dessus, la file peut contenir jusqu'à N éléments car la condition de pleine utilise `h - t == N` et non un emplacement sentinelle. Une variante avec `head == tail` pour vide et `(head + 1) & mask == tail` pour plein limite la capacité à N - 1 ; choisissez la convention explicitement et testez les cas limites (file vide, file pleine, capacité 2, débordement après 2^64 messages). Le wrap des indices 64 bits est sûr tant que la différence reste inférieure à N, ce qui est le cas si la file ne dépasse jamais sa capacité.

Exemple simplifié (à adapter, avec vérification de capacité et types trivially copyable) :

```cpp
template <typename T, size_t N>
class SpscRing {
    static_assert((N & (N - 1)) == 0, "N must be power of two");
    struct alignas(64) Index { std::atomic<size_t> v{0}; };
    Index head_, tail_;
    std::array<T, N> buf_;

public:
    bool try_push(const T& x) {
        size_t h = head_.v.load(std::memory_order_relaxed);
        size_t t = tail_.v.load(std::memory_order_acquire);
        if (h - t == N) return false; // plein
        buf_[h & (N - 1)] = x;
        head_.v.store(h + 1, std::memory_order_release);
        return true;
    }
    bool try_pop(T& x) {
        size_t t = tail_.v.load(std::memory_order_relaxed);
        size_t h = head_.v.load(std::memory_order_acquire);
        if (t == h) return false; // vide
        x = buf_[t & (N - 1)];
        tail_.v.store(t + 1, std::memory_order_release);
        return true;
    }
};
```

**Lecture pas à pas de l'anneau SPSC.**

- `static_assert((N & (N - 1)) == 0, ...)` : impose une capacité puissance de deux. Le modulo devient un simple masque `idx & (N - 1)`, moins coûteux qu'une division et sans branche. Choisissez `N` en fonction de la rafale à absorber (voir TP) ; `1024` entrées de 8 octets occupent 8 Kio de données.
- `struct alignas(64) Index { std::atomic<size_t> v{0}; };` : chaque index atomique est placé sur sa propre ligne de 64 octets. Sans cela, `head_` et `tail_` partageraient probablement la même ligne : chaque publication du producteur invaliderait le cache du consommateur et réciproquement, créant du false sharing qui domine tout le coût de l'anneau. `alignas(64)` sur la structure décale son adresse sur une frontière de ligne ; vérifiez que le compilateur n'a pas de raison de réduire l'alignement.
- `std::array<T, N> buf_;` : stockage contigu des messages. Les écritures/lectures de `buf_` ne sont pas atomiques : c'est la relation `release`/`acquire` sur `head_`/`tail_` qui garantit qu'un emplacement écrit par le producteur est entièrement visible avant d'être lu. Le type `T` doit être trivialement copiable (POD) pour que la copie ne déclenche pas d'allocation ou de code caché ; un pointeur vers un buffer possédé par le producteur exige un mécanisme de retour de crédits.
- `try_push` : `size_t h = head_.v.load(relaxed)` lit la position d'écriture **du seul producteur** ; `relaxed` suffit car personne d'autre n'écrit `head_` et le producteur est le seul à lire sa propre valeur. `size_t t = tail_.v.load(acquire)` lit la position du consommateur avec `acquire` : le producteur doit voir les écritures du consommateur qui libèrent des emplacements. `if (h - t == N) return false;` teste le plein : `h - t` est le nombre d'éléments occupant l'anneau (0 à N) ; la différence fonctionne modulo `2^64` et reste correcte tant que `N` est petit devant `2^64`. `buf_[h & (N - 1)] = x;` écrit les données (non atomiques) dans l'emplacement réservé. `head_.v.store(h + 1, release)` publie l'écriture : le `release` garantit que l'écriture de `buf_` est visible avant que le consommateur ne voie le nouvel index.
- `try_pop` : `size_t t = tail_.v.load(relaxed)` lit la position de lecture **du seul consommateur** ; `size_t h = head_.v.load(acquire)` lit la publication du producteur et garantit que les données de `buf_` sont visibles. `if (t == h) return false;` teste le vide (produit vide). `x = buf_[t & (N - 1)];` copie le message ; si `T` est grand (plusieurs lignes), la copie elle-même coûte de la bande passante, d'où l'intérêt de messages compacts ou d'un transfert par pointeur géré. `tail_.v.store(t + 1, release)` libère l'emplacement et publie cette libération pour que le producteur puisse réutiliser la place.
- **Capacité et convention.** Ici la file peut contenir jusqu'à `N` éléments (`h - t == N` signifie plein) ; le vide est `t == h`. Une variante à emplacement sentinelle limite la capacité à `N - 1` (`(h + 1) & mask == t` pour plein). Choisissez une convention, documentez-la et testez les cas limites `N = 2`, file vide, file pleine, débordement après un très grand nombre de messages. Le masque `& (N - 1)` n'est valide que parce que `N` est une puissance de deux et que les indices sont non signés : une taille non puissance de deux donnerait des emplacements faux.
- **Pourquoi `relaxed` sur ses propres indices ?** Le producteur est le seul écrivain de `head_`, le consommateur le seul écrivain de `tail_`. Lire sa propre écriture avec `relaxed` ne nécessite pas de synchronisation avec un autre cœur ; la synchronisation nécessaire est portée par l'`acquire` sur l'index de l'autre côté. Remplacer tous les `relaxed` par `seq_cst` fonctionnerait mais ajouterait des barrières inutiles ; mettre `relaxed` partout casserait la visibilité des données.
- **Piège du wrap et de la taille.** Sur une machine 32 bits, `size_t` fait 32 bits et le wrap arrive après `2^32` messages ; sur x86-64, après `2^64`, ce qui est inatteignable à court terme. En pratique, le risque n'est pas le wrap lui-même mais le débordement logique si `N` est comparé en signé ou si la file dépasse sa capacité à cause d'une condition de plein mal écrite. Vérifiez avec un compteur de pertes et un test qui sature volontairement la file.

**Pièges** : ne pas copier un objet non trivially copyable de façon non synchronisée ; si `T` contient des pointeurs ou des `std::string`, la propriété et la durée de vie doivent être gérées (transfert de propriété, pool, `std::move` et destruction côté consommateur). Un anneau de descripteurs vers des buffers possédés par le producteur exige que le consommateur signale quand il a fini (ring de retour ou compteur de crédits). Attention aux tailles : si `size_t` est 64 bits, la différence `head - tail` fonctionne modulo 2^64, théoriquement sujet au wrap après 2^64 messages, négligeable en pratique mais à connaître.

## 8.4 Latence et débit de communication entre cœurs

Quand un cœur écrit une ligne et qu'un autre la lit, le transfert se fait par la hiérarchie de cohérence (L1/L2/LLC, interconnect) : la latence est de l'ordre de **quelques dizaines à quelques centaines de nanosecondes** selon les sockets et l'état (M vers S, propriété). Les lignes partagées en écriture créent du trafic et des invalidations ; les échanges doivent être **groupés** (batch) plutôt que d'écrire un champ à la fois sur une ligne partagée.

**Mesurer un aller-retour** : un ping-pong entre deux cœurs (chaque côté incrémente un compteur ou un indice et attend l'autre) donne la latence d'un aller-retour. Pour un aller simple, on peut utiliser des horodatages TSC synchronisés (vérifier la synchronisation et la stabilité du TSC, Module 1) ; attention aux décalages et aux migrations. Pour un flux de messages, mesurez la **latence de bout en bout** (de l'arrivée à la sortie) et le **débit** (messages/s), avec des tailles de lots variées. Le ping-pong mesure le coût de la communication, pas la performance du système complet.

Le ping-pong mérite un ordre de grandeur pour interpréter les résultats. Sur deux cœurs d'un même socket partageant la LLC, un aller-retour classique se situe souvent entre 100 et 200 ns, soit 50 à 100 ns par sens ; sur deux sockets, il peut monter à 200 à 400 ns ou plus. Ce coût comprend la propagation de la requête de cohérence, l'accès à la ligne chez le propriétaire, le transfert et la mise à jour des états MESI. Il ne comprend ni le traitement applicatif, ni le réveil d'un thread endormi, ni la copie des données si elles dépassent une ligne. Un flux de messages de 64 octets par élément avec un batch de 8 publie un seul index pour 512 octets de données : le coût de cohérence est amorti sur huit messages, mais le premier message du lot attend que les huit soient prêts, ce qui ajoute jusqu'à sept périodes de production à sa latence. Un batch trop grand réduit le débit de cohérence mais augmente la latence de queue ; un batch trop petit multiplie les transferts de ligne et sature l'interconnexion. Pour un ping-pong, chaque côté doit éviter de tourner sur le même cœur physique SMT que l'autre et doit être épinglé ; sinon le résultat mesure la contention de ressources partagées et non la latence de cohérence. Enfin, les TSC de deux sockets peuvent avoir un décalage ou une dérive ; ne mesurez pas un aller simple par différence de TSC entre sockets sans vérifier la synchronisation, préférez un aller-retour ou des timestamps matériels.

**Cache injection / transfert** : le producteur peut écrire directement dans des buffers que le consommateur va lire ; le matériel transfère la ligne au consommateur (snoop) plutôt que de passer par la DRAM. C'est un avantage du partage de cache par rapport à une communication via DRAM. Attention au contraire à ne pas créer de partage d'écriture involontaire.

**Alignment, batching, polling** : groupez les messages dans une ligne ou quelques lignes, publiez un seul index, évitez les structures à moitié écrites. Le consommateur qui poll voit la mise à jour plus vite qu'un consommateur réveillé par IRQ (Module 6). Le polling consomme un cœur ; le batch augmente la latence du premier message mais réduit le coût par message.

**Interconnexions et sockets** : sur un système multi-sockets, la communication inter-sockets passe par l'interconnexion (UPI/Infinity Fabric), plus lente que la communication intra-socket. Placez les producteurs et consommateurs d'un flux critique sur le **même socket**, idéalement sur le même CCD/LLC. Les files réseau, les journaux et les autres consommateurs peuvent être ailleurs.

**`mlock`, `madvise`, placement** : verrouillez les buffers partagés et placez-les sur le bon nœud ; un anneau alloué sur le nœud du producteur mais lu par un consommateur distant paie le coût NUMA à chaque échange. Pour un anneau entre deux cœurs du même socket, la donnée est dans la LLC partagée.

## 8.5 TP associé : Mesurer un anneau SPSC

**Objectif** : implémenter un anneau SPSC, mesurer la latence et le débit entre deux cœurs, et observer l'effet du batch, de la taille et du placement.

**But des étapes.** L'étape 1 vérifie que l'anneau est **correct** (ordre des messages, pas de perte) et mesure le débit de référence sur deux cœurs physiques distincts ; une mesure de latence sur un anneau incorrect n'a aucune valeur. L'étape 2 fait varier taille et batch pour montrer le compromis entre absorption des rafales, latence du premier message et débit de cohérence : un grand anneau absorbe mieux les pics, un petit batch publie plus vite, un grand batch amortit les transferts de ligne. L'étape 3 déplace le consommateur sur l'autre socket et compare : la communication inter-sockets est plus lente et `perf c2c` révèle les transferts de ligne (`HITM`) éventuels. L'étape 4 retire ou remet l'alignement pour observer le false sharing sur les indices ; c'est la démonstration la plus directe du rôle de `alignas(64)`. À chaque étape, séparez la mesure de **débit** (en continu) de la mesure de **latence** (p50/p99), car un bon débit peut coexister avec une mauvaise queue.

**Étape 1** : implémentez `SpscRing<uint64_t, 1024>` avec `head`/`tail` alignés. Épinglez le producteur sur CPU 4 et le consommateur sur CPU 6 (deux cœurs physiques, pas frères SMT). Faites tourner le producteur qui pousse des messages horodatés et le consommateur qui les consomme et mesure la latence ; le producteur attend que la file ait de l'espace (ou abandonne et compte les pertes). Mesurez p50/p99/p99.9 et le débit.

**Étape 2** : faites varier la taille de l'anneau (64, 1024, 65536) et le mode : message par message ou lots de 8/32. Expliquez l'effet sur la latence et le débit.

Quand vous agrandissez l'anneau, la latence d'un message qui arrive alors que la file est vide ne change pas, mais la probabilité de rencontrer une file pleine diminue : le producteur peut absorber une rafale sans attendre ni rejeter, au prix d'un temps de séjour moyen plus élevé si la file se remplit. À l'inverse, un anneau petit exerce une contre-pression rapide et garde les messages récents, mais il peut faire perdre des données ou bloquer le producteur pendant que le consommateur traite. Avec un batch de 8, le producteur écrit huit messages puis publie un seul index : le débit de transfert de ligne augmente, mais le consommateur attend le huitième avant de publier son propre `tail`, ce qui ajoute une latence en charge faible. Mesurez les deux régimes séparément : débit maximal en continu et latence p50/p99 à charge faible et moyenne. Le même anneau peut être excellent en débit et médiocre en latence de queue ; la bonne taille dépend de la rafale à absorber et du budget de latence du consommateur, pas d'une règle universelle.

**Étape 3** : déplacez le consommateur sur l'autre socket (si disponible) et comparez. Vérifiez `perf c2c` : y a-t-il du `HITM` inattendu sur les lignes de données ou d'index ?

**Étape 4** : ajoutez un `alignas(64)` sur `head_` et `tail_` si ce n'est pas déjà fait ; retirez-le et comparez. Ajoutez un compteur de pertes et vérifiez qu'il reste nul en régime nominal.

**Critères de réussite** : vous obtenez une file sans verrou fonctionnelle, comprenez pourquoi `release`/`acquire` sont nécessaires, savez expliquer l'effet du batch et du placement, et savez détecter un partage involontaire.

### Programme complet prêt à copier

Ce programme implémente l'anneau SPSC, épingle producteur et consommateur sur deux cœurs (4 et 6 par défaut, à adapter) et vérifie l'ordre des 20 millions de messages pendant qu'il mesure le débit.

```cpp
#include <array>
#include <atomic>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <pthread.h>
#include <sched.h>
#include <thread>

template <typename T, size_t N>
class SpscRing {
    static_assert((N & (N - 1)) == 0, "N doit être une puissance de deux");
    struct alignas(64) Index { std::atomic<size_t> v{0}; };
    Index head_, tail_;
    std::array<T, N> buf_;

public:
    bool try_push(const T& x) {
        size_t h = head_.v.load(std::memory_order_relaxed);
        size_t t = tail_.v.load(std::memory_order_acquire);
        if (h - t == N) return false;
        buf_[h & (N - 1)] = x;
        head_.v.store(h + 1, std::memory_order_release);
        return true;
    }
    bool try_pop(T& x) {
        size_t t = tail_.v.load(std::memory_order_relaxed);
        size_t h = head_.v.load(std::memory_order_acquire);
        if (t == h) return false;
        x = buf_[t & (N - 1)];
        tail_.v.store(t + 1, std::memory_order_release);
        return true;
    }
};

static void pin(int cpu) {
    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(cpu, &set);
    if (pthread_setaffinity_np(pthread_self(), sizeof(set), &set) != 0)
        std::perror("affinité");
}

int main(int argc, char **argv) {
    int cpu_prod = argc > 1 ? std::atoi(argv[1]) : 4;
    int cpu_cons = argc > 2 ? std::atoi(argv[2]) : 6;
    constexpr uint64_t total = 20000000ULL;
    SpscRing<uint64_t, 1024> q;
    uint64_t recu = 0;
    bool ordre_ok = true;

    auto t0 = std::chrono::steady_clock::now();
    std::thread prod([&] {
        pin(cpu_prod);
        for (uint64_t i = 0; i < total; i++)
            while (!q.try_push(i)) {}
    });
    std::thread cons([&] {
        pin(cpu_cons);
        uint64_t v = 0;
        while (recu < total) {
            if (q.try_pop(v)) {
                if (v != recu) ordre_ok = false;
                recu++;
            }
        }
    });
    prod.join();
    cons.join();
    double s = std::chrono::duration<double>(
        std::chrono::steady_clock::now() - t0).count();
    std::printf("messages=%llu duree=%.3f s debit=%.1f Mmsg/s ordre=%s\n",
                (unsigned long long)total, s, total / s / 1e6,
                ordre_ok ? "ok" : "ERREUR");
    return 0;
}
```

Compilez et exécutez sur deux cœurs physiques distincts :

```bash
g++ -O2 -std=c++20 -pthread -Wall -Wextra -o /tmp/spsc_bench /tmp/spsc_bench.cpp
/tmp/spsc_bench 4 6
/tmp/spsc_bench 4 6
perf c2c record -F 1000 -- taskset -c 4,6 /tmp/spsc_bench 4 6
perf c2c report --stdio
```

Vérifiez d'abord que `ordre=ok` et que le débit est stable sur plusieurs exécutions. Si `perf c2c` montre des `HITM` sur les lignes de données, vérifiez que la charge utile est bien copiée avant la publication de `head_` et que `head_`/`tail_` ne partagent pas une ligne. Pour ajouter la latence p50/p99, horodatez chaque message avec un TSC synchronisé ou mesurez un ping-pong séparé ; ne mélangez pas la mesure de débit et la mesure de latence dans la même boucle.

### Lecture pas à pas du programme et des commandes

**Le programme `spsc_bench.cpp`.**

- `SpscRing<uint64_t, 1024> q;` : la capacité 1024 est une puissance de deux ; `q` est construit avant les threads, donc déjà alloué (pas d'allocation dans le hot path). Le tableau `buf_` et les deux indices tiennent dans quelques pages qui seront touchées par le producteur et le consommateur : idéalement, faites un warm-up (pousser/consommer quelques messages) avant de chronométrer, surtout pour la mesure de latence.
- `constexpr uint64_t total = 20000000ULL;` : volume total suffisant pour dépasser le coût de création des threads et stabiliser le débit. Pour un test de latence, ce volume est trop grand pour stocker chaque échantillon ; utilisez un histogramme ou un échantillonnage.
- `pin(cpu_prod)` / `pin(cpu_cons)` : `pthread_setaffinity_np` épingle chaque thread sur son CPU. Vérifiez que 4 et 6 sont **deux cœurs physiques distincts** et pas deux threads SMT du même cœur : dans `lscpu -e`, regardez la colonne `CORE` ; si les deux CPU partagent le même `CORE`, vous mesurez la contention SMT, pas la communication entre cœurs. Adaptez aussi les CPU à votre topologie NUMA : deux CPU du même socket/CCD coûtent moins cher qu'un aller-retour inter-sockets.
- `while (!q.try_push(i)) {}` : le producteur tourne à vide jusqu'à ce qu'une place se libère. C'est un **busy-wait** (backpressure) : il consomme 100 % de son cœur et garde le message prêt à être publié. En production, il faut choisir entre attendre, abandonner le message ou alerter ; ici, l'attente garantit qu'aucun message n'est perdu et que l'ordre est vérifiable. Si le consommateur est trop lent, le producteur passe son temps à relire `tail_` (forte pression sur la ligne de `tail_`) : la mesure de débit est alors limitée par le consommateur, ce qui est le comportement voulu pour un test de débit soutenu.
- `if (q.try_pop(v)) { if (v != recu) ordre_ok = false; recu++; }` : le consommateur vérifie que les valeurs arrivent dans l'ordre 0, 1, 2, … jusqu'à `total`. Une seule valeur hors ordre met `ordre_ok` à `false` ; le test ne s'arrête pas immédiatement pour laisser le benchmark finir et afficher le résultat. En cas d'erreur, cherchez d'abord un problème de barrière (`release`/`acquire`), puis une course sur `recu` (ici mono-consommateur donc sans danger) ou un dépassement de capacité.
- `std::chrono::steady_clock::now()` autour des threads : le débit affiché inclut la création et la destruction des threads. Sur 20 millions de messages, ce coût est négligeable ; pour de petits volumes, il fausserait complètement le chiffre. Le chronomètre partagé ne mesure pas la latence par message ; il ne sert qu'au débit global.
- `printf("messages=... duree=... debit=... Mmsg/s ordre=%s")` : lisez d'abord `ordre=ok`, puis le débit. Un débit très élevé avec `ordre=ERREUR` ne signifie rien : c'est un bug de synchronisation, pas une performance. Un débit qui varie beaucoup entre deux exécutions identiques signale du bruit (migrations, fréquence, co-tenants, SMT) ou une contention sur les lignes.

**Lire les commandes.**

- `g++ -O2 -std=c++20 -pthread -Wall -Wextra ...` : `-pthread` est nécessaire pour les threads et la mémoire atomique sur certaines plateformes ; `-O2` optimise sans supprimer les accès atomiques (le compilateur ne peut pas les éliminer à cause de leur sémantique). Vérifiez les avertissements : un `static_assert` ou un type non trivially copyable doit être corrigé avant de mesurer.
- `/tmp/spsc_bench 4 6` exécuté deux fois : comparez la stabilité du débit et l'ordre. Pour un test plus sérieux, faites 5 à 10 runs en alternant les tailles/batches et notez la médiane et l'étendue, pas un seul chiffre.
- `perf c2c record -F 1000 -- taskset -c 4,6 /tmp/spsc_bench 4 6` puis `perf c2c report --stdio` : `-F 1000` fixe la fréquence d'échantillonnage (1000 Hz) ; `taskset -c 4,6` restreint le processus aux deux CPU concernés (le programme les épingle déjà, mais cela évite qu'un thread de démarrage parte ailleurs). Dans le rapport, cherchez les lignes de cache avec beaucoup de `HITM` (cache-to-cache modified transfers) : des `HITM` sur `head_`/`tail_` sont normaux (ce sont les points de synchronisation) ; des `HITM` massifs sur `buf_` ou sur une ligne partagée par plusieurs champs signalent un partage involontaire. Si `perf c2c` n'est pas disponible ou échoue en VM, utilisez `perf stat` et comparez les débits avec/sans alignement.
- Pour mesurer la latence en plus du débit : horodatez chaque message avec `rdtscp` ou `clock_gettime` avant `try_push` et après `try_pop`, stockez les échantillons dans un tableau pré-alloué ou un histogramme, puis calculez p50/p99/p99.9. Attention au coût de l'horodatage (~20-30 cycles) et à la synchronisation des TSC entre cœurs ; pour un aller simple, préférez un ping-pong ou des timestamps matériels. Séparer la boucle de débit et la boucle de latence évite que l'instrumentation ne modifie le phénomène mesuré.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Messages perdus/dupliqués | Indices mal ordonnés, course, file pleine non gérée | Revoir `acquire`/`release`, vérifier la capacité, compter les pertes |
| Latence très élevée ou variable | Cœurs distants NUMA, SMT, IRQ, thread préempté | Cœurs même socket, pas SMT, isoler, épingler, priorité |
| `perf c2c` montre HITM sur index | `head`/`tail` sur la même ligne, écritures fréquentes | Aligner sur 64 octets, séparer les deux indices |
| Le compilateur supprime des accès | Utilisation de `volatile` ou absence d'atomic | `std::atomic`, ordres corrects, `asm volatile` pour les benchmarks |
| Débit plafonné par les sauts de branche | Trop de tests par message, pas de batch | Grouper, prévoir un chemin rapide, réduire les branches |
| Latence d'aller-retour incohérente | TSC non synchronisé, migrations, mesures non appariées | Synchroniser/valider TSC, épingler, mesurer des distributions |

## 8.6 Vérifiez votre compréhension

1. Pourquoi un `release`/`acquire` est-il nécessaire entre l'écriture des données et la publication d'un index ?
2. Pourquoi `volatile` ne suffit-il pas pour un drapeau partagé entre threads ?
3. Pourquoi un anneau MPSC est-il plus difficile qu'un SPSC, et comment éviter cette complexité en HFT ?
4. Pourquoi un compteur atomique global peut-il devenir un goulot d'étranglement, et quelle est l'alternative ?
5. Pourquoi `head` et `tail` doivent-ils être sur des lignes différentes ?
6. Que mesure un ping-pong entre cœurs, et que ne mesure-t-il pas ?

**Éléments de réponse**

1. Parce que sans relation happens-before, le consommateur pourrait voir l'index avant que les données ne soient visibles, ou le compilateur/CPU pourrait réordonner les accès
    - `release` publie les écritures précédentes, `acquire` garantit que le consommateur les voit après avoir lu l'index.

2. Parce que `volatile` ne garantit ni atomicité, ni ordonnancement entre threads, ni synchronisation :
    - Il ne fait qu'empêcher certaines optimisations.
    - Il faut `std::atomic` (ou équivalent) avec des ordres adaptés.

3. Parce que plusieurs producteurs doivent se coordonner pour réserver des emplacements sans se marcher dessus (CAS, ABA, mémoire réutilisée), ce qui ajoute de la contention et de la complexité
    - En HFT, on préfère des files SPSC par paire de threads, du sharding ou un unique propriétaire de l'état.

4. Parce que tous les cœurs écrivent la même ligne de cache, ce qui provoque des invalidations et des transferts à chaque incrément :
    - On utilise des compteurs par cœur (shardés) agrégés hors du hot path.

5. Parce que le producteur écrit `head` et le consommateur écrit `tail` :
    - Sur la même ligne, chaque écriture invalide la ligne chez l'autre, créant du false sharing et des ralentissements.

6. Il mesure le coût d'un aller-retour de communication et de cohérence entre deux cœurs :
    - Il ne mesure pas la latence applicative de bout en bout, le débit, ni le coût du traitement des messages.


> **À retenir**
> - **Un écrivain par donnée**, et des messages plutôt que des états partagés mutables.
> - **`release`/`acquire`** pour publier et consommer ; `relaxed` pour les indices internes quand les barrières sont correctement placées.
> - **SPSC** est le choix sûr pour une communication point à point ; alignez les indices, évitez le false sharing.
> - **Batch, même socket, cœurs dédiés** ; mesurez les distributions de latence et le débit, pas seulement la moyenne.
<!-- DETAIL:FIN -->
