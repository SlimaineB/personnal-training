# Module 1 : Latence, débit et déterminisme

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

En trading haute fréquence (**HFT**, *high-frequency trading*), la vitesse ne se résume pas à une moyenne : ce qui compte est la distribution des temps de décision, en particulier sa queue. Ce chapitre précise les métriques, décompose la chaîne **tick-to-trade** en étages budgétés, explique comment mesurer des nanosecondes sans se tromper d'horloge, puis donne le protocole d'une baseline reproductible. Il condense les notions qui gouvernent tous les arbitrages des modules suivants.

## 2. L'intuition

> **À retenir** : la queue de la distribution décide, pas la moyenne ; chaque étage a un budget et une file, et la loi de Little explique l'attente ; le TSC n'est pas la fréquence du cœur et se mesure avec la bonne horloge ; pas de conclusion sans baseline documentée, warm-up, alternance A/B et nombre d'échantillons suffisant.

## 3. La construction mentale

![Anatomie de la latence et repères chiffrés](assets/diagrams/anatomie-latence.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **2.1 Pourquoi la latence décide, et pourquoi la queue décide plus encore**
- **2.2 Le budget tick-to-trade et la loi de Little**
- **2.3 Mesurer des nanosecondes sans se tromper d'horloge**
- **2.4 Construire une baseline reproductible**

## 4. Le mécanisme réel

<!-- CONCEPT:latence-percentiles -->

### 2.1 Pourquoi la latence décide, et pourquoi la queue décide plus encore

Sur un carnet d'ordres électronique, la priorité à un niveau de prix dépend d'abord du temps d'arrivée. Être plus lent qu'un concurrent, c'est perdre la **position dans la file** (*queue position*), subir la **sélection adverse** (vos ordres sont exécutés quand le prix tourne contre vous, car les acteurs plus rapides ont déjà annulé), et laisser fuir l'**alpha** (le gain attendu d'un signal) qui se périme en quelques dizaines de microsecondes. La compétition porte donc sur deux axes séparés : la **latence centrale** (médiane, p50), qui reflète le coût typique du chemin, et la **queue de latence** (p99, p99.9, p99.99, max) avec le **jitter** (variation d'un événement à l'autre), qui reflète interruptions, défauts de page, migrations, THP, changements de fréquence et contention.

Quatre notions sont souvent confondues. Le **débit** est le nombre d'événements traités par seconde ; la **latence** est le temps mis par un événement ; la **latence de queue** est le temps des événements les plus lents ; le **déterminisme** est la régularité de ces temps. Un système peut avoir un excellent débit moyen et être inutilisable si 0,1 % des décisions arrivent trop tard. L'analogie du péage autoroutier est utile : ajouter des voies augmente le débit, mais un camion immobilisé une minute crée une latence de queue que la moyenne des passages ne montre pas.

Les percentiles décrivent la distribution : p50 est le cas typique, p99 la valeur en dessous de laquelle tombent 99 % des mesures, p99.9 la valeur à 99,9 %. Leur estimation dépend du nombre d'échantillons $N$ : pour un quantile $q$, on attend $N(1-q)$ observations au-dessus du seuil. Avec 500 mesures, un p99.9 tombe sur le maximum ou l'avant-dernier maximum : vous mesurez le hasard. Avec 10 000 mesures, il reste une dizaine d'observations dans la queue ; avec 1 000 000, environ 1 000, ce qui rend l'estimation stable. Publiez toujours $N$, la durée de la fenêtre, la charge et la règle de troncature éventuelle des valeurs aberrantes.

Le **coordinated omission** est un biais de mesure majeur : un générateur qui attend la réponse avant d'envoyer l'événement suivant « omet » les événements qui auraient dû arriver pendant une pause. Exemple chiffré : une requête toutes les 100 µs pendant 10 s, soit 100 000 requêtes ; une pause de 10 ms fait manquer 100 échéances. Le générateur naïf n'enregistre qu'une seule latence de 10 ms et laisse croire que le p99.9 est bas, alors qu'une mesure corrigée produit 100 échantillons élevés et place le p99.9 dans cette queue. La correction consiste à mesurer en **boucle ouverte** et à comparer l'heure réelle à l'heure planifiée pour chaque échéance.

### 2.2 Le budget tick-to-trade et la loi de Little

Le **tick-to-trade** est le temps entre la réception d'un message de marché et l'envoi de l'ordre correspondant. Un ticket typique traverse plusieurs étages : réception **NIC** (*Network Interface Controller*, carte réseau) et **DMA** (*Direct Memory Access*, écriture mémoire sans passer par le CPU), pile réseau ou **kernel bypass** (contournement du noyau), décodage du protocole binaire (SBE, ITCH, FIX, etc.), mise à jour du carnet, stratégie, contrôle de risque pré-trade, encodage et émission vers la NIC. Chaque étage a son temps de service et sa file d'attente : améliorer un étage déjà rapide ne sert à rien si la file se forme ailleurs.

Table indicative de budget (ordres de grandeur à remplacer par vos mesures) :

| Étage | Exemple de médiane | Poste dominant | Levier principal |
|---|---|---|---|
| NIC/PCIe/DMA | 300–800 ns | latence PCIe, coalescence |réglage NIC, polling, localité |
| Pile réseau/bypass | 200–700 ns | IRQ, copies, syscalls | kernel bypass, polling, routage IRQ |
| Décodage | 150–500 ns | accès mémoire, branches | parseur sans allocation, format compact |
| Carnet | 200–800 ns | cache misses, pointeurs | structures compactes, sharding, localité |
| Stratégie | 100–1 000 ns | calcul, branches, appels | code droit, sans lock ni allocation |
| Risque | 50–300 ns | accès partagés, atomiques | état local, règles bornées |
| Émission + NIC | 300–800 ns | encodage, ring, PCIe | émission directe, batching maîtrisé |

Un scénario chiffré : réception 350 ns, polling/désencapsulation 250 ns, décodage 300 ns, carnet 450 ns, stratégie 200 ns, risque 100 ns, émission 350 ns. La somme des médianes vaut 2 µs, mais le p99 réel se situe souvent autour de 5 à 8 µs et le p99.9 peut dépasser 20 µs, car les queues de chaque étage se combinent et certains événements (migration de page, rafale, IRQ) en dégradent plusieurs à la fois. La somme des médianes donne une intuition, pas une garantie de service.

La **loi de Little** relie le nombre moyen d'éléments en cours $L$, le débit $\lambda$ et le temps de séjour $W$ : $L = \lambda W$. À 100 000 messages par seconde et 20 µs de séjour, $L = 2$ éléments en moyenne ; si le temps de séjour double à débit constant, la file double jusqu'à saturation. Cette loi relie trois grandeurs mesurables et explique pourquoi un buffer dimensionné sans marge se remplit pendant les rafales : une fois plein, la politique de rejet ou de blocage décide de la perte. Débit et latence s'arbitrent aussi : le **batching** (traiter plusieurs messages ensemble) améliore l'efficacité mais ajoute l'attente du dernier du lot ; le **busy polling** (interroger une file en boucle sans dormir) réduit le réveil mais consomme un cœur entier.

Trois mesures différentes sont souvent mélangées : la **latence de traitement** (temps CPU d'un étage, utile pour optimiser un parseur), la **latence d'attente** (temps passé dans une file avant traitement, où se voient batching, manque de cœurs, pauses de log) et la **latence de bout en bout** (de l'horodatage NIC d'entrée à l'horodatage NIC de sortie, seule mesure qui compte pour le P&L mais qui exige des horloges comparables). Ne confondez pas non plus le tick-to-trade avec l'**order-to-ack**, qui inclut l'aller-retour réseau et la file de la bourse et se compte en dizaines ou centaines de microsecondes.

### 2.3 Mesurer des nanosecondes sans se tromper d'horloge

Sur x86, `rdtsc` lit le **TSC**, compteur 64 bits incrémenté à fréquence constante (`constant_tsc`, `nonstop_tsc`). Il ne compte pas exactement les cycles du cœur quand celui-ci « turbote » : à 3,8 GHz avec un TSC à 2,5 GHz, un tick TSC vaut 1,52 cycle cœur. Pour convertir, mesurez la fréquence TSC au démarrage ou lisez-la dans `/proc/cpuinfo` (`TSC_MHz`) ou `dmesg`. Pour mesurer une petite fonction, encadrez-la avec une barrière de chargement et une lecture sérialisante : `_mm_lfence(); __rdtsc();` au début, `__rdtscp(nullptr)` suivi de `_mm_lfence()` à la fin. `rdtsc` peut être réordonné autour de la charge mesurée ; `lfence` ou `rdtscp` limite ce réordonnancement. Le coût de l'horodatage lui-même (quelques dizaines de cycles) doit être mesuré sur une paire vide et soustrait ou rendu négligeable. Pour une fonction de 200 cycles, une instrumentation de 20 à 60 cycles représente 10 à 30 % du temps mesuré.

Le TSC n'étant pas une barrière mémoire complète, sans `lfence` le CPU peut charger des données de la fonction avant la lecture du compteur et sous-estimer précisément la latence mémoire. `perf stat` distingue `cycles` (cycles cœur) et `ref-cycles` (cycles de référence) : leur rapport indique la fréquence relative. Un code de 1 000 cycles dure 263 ns à 3,8 GHz et 455 ns à 2,2 GHz, soit 658 ou 1 138 ticks SCT à 2,5 GHz : si le governor change de fréquence pendant la mesure, deux runs ne sont plus comparables. Fixez la fréquence ou mesurez-la à chaque run (Module 8).

Pour une horloge murale fine, `clock_gettime(CLOCK_MONOTONIC_RAW, ...)` passe par la **vDSO** (pas d'appel système) et coûte environ 15 à 30 ns, avec une précision dépendant de la source d'horloge. Pour corréler avec le marché, la référence est l'**horodatage matériel** : NIC capable de **PTP** (*Precision Time Protocol*), commutateurs et horloges de bourse. Il faut alors soigner `phc2sys`, vérifier l'offset et la dérive, et savoir à quel point du chemin le timestamp est pris (sortie du PHY, avant ou après désérialisation). Évitez `gettimeofday` (non monotone, peut reculer) et les appels système dans le hot path. En production, l'instrumentation par événement ajoute un accès mémoire, parfois un défaut de cache : on échantillonne, on agrège par cœur, ou on écrit dans un anneau dédié à un cœur de télémétrie.

### 2.4 Construire une baseline reproductible

Une mesure isolée ne prouve rien. Une **baseline** doit documenter six familles d'éléments : le matériel (CPU, microcode, BIOS, sockets, NUMA, SMT, RAM et canaux, NIC, disque), le noyau (version, `/proc/cmdline`, mitigations, modules), les politiques (governor, C-states, turbo, `isolcpus`, `nohz_full`, IRQ, THP, huge pages, `numa_balancing`), le logiciel (commit, options de compilation, versions des bibliothèques), la charge (débit, taille des messages, nombre de flux, durée, rafales, warm-up) et la méthode (boucle ouverte ou fermée, point de mesure, nombre d'échantillons, affinité, fréquence effective).

Protocole minimal : isoler la machine de toute charge non nécessaire ; épingler processus de mesure et cible sur des cœurs dédiés ; fixer la fréquence ou la relever à chaque run ; faire un **warm-up** suffisant pour charger code, données, TLB et prédicteurs ; alterner les variantes en **A/B/B/A** pour annuler la dérive thermique et l'effet des caches ; répéter plusieurs runs et publier la variabilité inter-runs ; conserver les histogrammes bruts plutôt que seulement les moyennes. Le warm-up n'est pas une formalité : sur 20 000 itérations, les premières centaines peuvent être deux à dix fois plus lentes et contaminer le p99. Inversement, un warm-up trop long masque une allocation paresseuse ou un comportement de démarrage à froid : mesurez aussi ce cas séparément.

Un banc qui alloue dynamiquement, écrit sur `stdout`, fait des appels système ou lit une horloge coûteuse à chaque événement mesure surtout son instrumentation. Vérifiez que la latence observée ne s'effondre pas quand vous retirez l'instrumentation, et que l'ordre de grandeur est cohérent avec le nombre d'instructions et les accès mémoire attendus. Le TP 1 du cours demande justement de construire un petit banc épinglé sur un cœur, de collecter des milliers d'échantillons et d'imprimer un histogramme logarithmique en percentiles.

Pièges fréquents : valider sur la moyenne ou la médiane et découvrir un p99.9 catastrophique en séance ; changer plusieurs réglages à la fois ; comparer deux runs à des fréquences ou des tailles de travail différentes ; oublier le warm-up ou la coordinated omission ; publier qu'un gain de 5 % alors que la variabilité inter-runs est de 10 % ; ou croire qu'un maximum isolé est représentatif sans regarder le nombre d'événements et la distribution.

## 5. L'application

**Objectifs du chapitre**

- Décomposer la latence d'un système HFT en étapes mesurables : réception, traitement, décision, risque, émission.
- Distinguer moyenne, médiane, percentiles, jitter, débit et latence de queue, et reconnaître les pièges du *coordinated omission*.
- Mesurer en nanosecondes ou en cycles avec un coût d'instrumentation maîtrisé (`rdtsc`, `rdtscp`, horloge monotone, horodatage matériel).
- Construire une baseline reproductible et un budget de latence par étage.
- Réaliser un banc de mesure minimal qui produit un histogramme exploitable.

**Mise en pratique guidée**

- **1.6 TP 1 : Banc de mesure de latence et d'histogramme** — écrire un petit banc qui mesure la latence d'une fonction et produit un histogramme en percentiles, sur un cœur épinglé.

## 6. La vérification

1. Pourquoi la latence moyenne est-elle une métrique trompeuse pour un système HFT ?
2. Qu'est-ce que le *coordinated omission* et comment le corriger ?
3. Quelle est la différence entre un cycle TSC et un cycle du cœur ? Pourquoi faut-il mesurer la fréquence pour convertir des cycles en nanosecondes ?
4. Pourquoi un p99.9 estimé sur 500 événements n'est-il pas fiable ?
5. Que mesure la loi de Little et quel est son intérêt pour dimensionner une file ?
6. Citez trois éléments à documenter dans une baseline de performance.

<details>
<summary>Réponses</summary>

1. Parce que la queue de distribution (p99.9, pire cas) détermine les pertes lors des rafales et des pics de volatilité :
    - Des pics rares peuvent dominer le P&L alors que la moyenne reste basse.

2. Le générateur cesse d'envoyer pendant une pause et ne mesure qu'une seule latence élevée au lieu de toutes les échéances manquées :
    - Il faut mesurer en boucle ouverte ou enregistrer l'écart entre l'échéance prévue et l'événement traité.

3. Le TSC suit une fréquence de référence constante, tandis que le cœur peut changer de fréquence (turbo, P-states).
    - Convertir des cycles en ns exige la fréquence effective, ou mesurer en cycles et documenter la fréquence.

4. Parce que le p99.9 tomberait sur la 1re ou 2e valeur extrême d'une série trop courte : c'est un maximum déguisé, très instable statistiquement.

5. Le nombre moyen d'éléments dans un système est le débit multiplié par le temps de séjour :
    - À débit constant, une hausse de la latence fait croître la file, ce qui permet de dimensionner les buffers et de détecter les points de saturation.

6. Matériel/BIOS/microcode, version du noyau et paramètres de boot, politiques CPU (governor, C-states, turbo), options de compilation, charge et méthode de mesure, fréquence effective, point de mesure et nombre d'échantillons.


> **À retenir**
> - Optimisez **la distribution**, pas la moyenne : p50, p99, p99.9, p99.99, jitter, et le contexte de mesure.
> - **Mesurez avant de régler** et documentez la fréquence, l'isolation, la charge et le point de mesure.
> - Le **budget tick-to-trade** se construit étage par étage ; chaque étage a un poste dominant et un levier.
> - Le coût de l'instrumentation et le *coordinated omission* peuvent fausser complètement vos conclusions.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Décomposer la latence d'un système HFT en étapes mesurables : réception, traitement, décision, risque, émission.
> - Distinguer moyenne, médiane, percentiles, jitter, débit et latence de queue, et reconnaître les pièges du *coordinated omission*.
> - Mesurer en nanosecondes ou en cycles avec un coût d'instrumentation maîtrisé (`rdtsc`, `rdtscp`, horloge monotone, horodatage matériel).
> - Construire une baseline reproductible et un budget de latence par étage.
> - Réaliser un banc de mesure minimal qui produit un histogramme exploitable.

**Durée** : 4 h · **Prérequis** : Linux, notions de C/C++ et de réseau · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

Ce module manipule quatre notions que l'on confond souvent : le **débit** (combien d'événements par seconde), la **latence** (combien de temps met un événement), la **latence de queue** (le temps des événements les plus lents) et le **déterminisme** (la régularité de ces temps). Un système peut traiter énormément d'événements en moyenne tout en étant inutilisable en HFT si 0,1 % de ses décisions arrivent trop tard. Pensez à un péage autoroutier : augmenter le nombre de voies améliore le débit, mais si un camion bloqué immobilise une voie pendant une minute, les voitures qui arrivent à ce moment subissent une latence de queue que la moyenne ne montre pas.

La chaîne **tick-to-trade** est le chemin complet entre la réception d'un message de marché et l'envoi d'un ordre. Chaque étage (NIC, pile réseau, décodage, carnet, stratégie, risque, émission) ajoute sa propre latence et sa propre variabilité. Un budget en médianes ne donne qu'une intuition du coût typique : les queues de chaque étage se combinent et peuvent se déclencher ensemble lors d'une rafale. La **loi de Little** relie le nombre d'éléments en cours, le débit et le temps de séjour ; elle explique pourquoi un étage qui ralentit accumule une file même si le débit d'entrée n'a pas changé.

Les percentiles décrivent la distribution : p50 est le cas typique, p99.9 les pires instants fréquents. Leur estimation dépend du nombre d'échantillons : mesurer un p99.9 sur 500 événements revient à regarder le hasard. Enfin, le **coordinated omission** est un biais de mesure : si le générateur attend la réponse avant d'envoyer l'événement suivant, il « omet » les événements qui auraient dû arriver pendant une pause et sous-estime gravement la queue. Le module apprend donc à définir la métrique, choisir le point de mesure et publier la distribution complète avant d'optimiser quoi que ce soit.

## 1.1 Pourquoi la latence gagne

Dans un marché électronique, la valeur d'une information décroît avec le temps. Un signal qui prédit un mouvement de prix pendant quelques microsecondes ne vaut rien s'il est exploité après la disparition de l'opportunité. Pour un teneur de marché, être plus lent qu'un concurrent signifie :

- **perdre la file d'attente** (*queue position*) : le prix affiché n'est plus le vôtre en premier, donc vous ne recevez pas l'exécution au moment où le marché bouge ;
- **subir la sélection adverse** : vos ordres sont exécutés précisément quand le prix va contre vous, parce que les acteurs plus rapides ont déjà annulé ou décalé les leurs ;
- **laisser fuir l'alpha** : un signal d'arbitrage ou de *momentum* se périme en quelques dizaines de microsecondes.

En HFT, la compétition n'est pas seulement « qui a le meilleur modèle » : c'est **qui traite l'événement le plus tôt, avec le moins de variance**. Un système dont la latence médiane est de 2 µs mais qui produit des pics à 80 µs une fois par minute perdra sur les moments qui comptent, car les pics arrivent justement lors des rafales de marché, des changements de volatilité et des événements réseau.

Le mécanisme économique derrière cette course est simple à formaliser. Le carnet d'ordres d'une bourse est un objet séquentiel : les messages sont horodatés et traités dans un ordre total par le matching engine. À un niveau de prix donné, la priorité est d'abord le temps d'arrivée, puis éventuellement le volume. Deux participants qui envoient un ordre au même prix à 3 µs d'intervalle n'ont pas une chance « presque égale » : le premier est dans la file, le second attend derrière. Si le flux suivant consomme la liquidité, le premier est exécuté et le second non. De même, lorsqu'un ordre de marché arrive, les teneurs de marché plus rapides annulent leur quote avant que le prix ne traverse ; le teneur plus lent voit son ordre exécuté précisément au moment où le prix devient défavorable. La latence n'est donc pas une qualité abstraite : elle détermine la probabilité d'être au bon endroit de la file et d'éviter la sélection adverse. C'est pour cela qu'on raisonne en **distribution conditionnelle aux moments actifs** : la latence pendant une rafale compte davantage que la latence pendant un marché calme, et un percentile global mélangeant les deux peut masquer le comportement critique.

La latence a donc deux composantes à optimiser séparément :

1. **La latence centrale** (médiane, p50) : elle reflète le coût moyen du chemin critique, nombre d'instructions, accès mémoire, appels système, copies.
2. **La queue de latence** (p99, p99.9, p99.99, max) et le **jitter** : ils reflètent les événements rares et non déterministes, interruption, page fault, migration de tâche, compaction mémoire, TLB shootdown, lock contention, changement de fréquence, contention de bande passante.

> **Piège : optimiser la moyenne**
> Un benchmark qui affiche « latence moyenne : 1,8 µs » ne dit rien sur la queue. Un système peut améliorer sa moyenne en supprimant du travail sur les cas fréquents tout en dégradant les pics (par exemple en déclenchant des réveils du noyau ou des allocations sur les cas rares). Publiez toujours une distribution, au minimum p50, p99, p99.9 et max, avec le nombre d'échantillons et la durée de la mesure.

## 1.2 La chaîne tick-to-trade

Le chemin critique type d'un système de trading se décompose en étages. Les durées sont des ordres de grandeur à remplacer par vos mesures ; elles servent à raisonner sur les budgets.

```text
Marché / bourse
   │  paquet réseau (ordre, trade, quote, statut)
   ▼
[1] NIC + PCIe + DMA ──────────────── réception dans un buffer mémoire
   ▼
[2] Kernel bypass / pile réseau ───── polling, désencapsulation, timestamp
   ▼
[3] Ring buffer RX → parseur ─────── décodage binaire (SBE, FIX, ITCH, etc.)
   ▼
[4] Carnet d'ordres ───────────────── mise à jour du libro, événements
   ▼
[5] Stratégie ─────────────────────── calcul de signal, décision
   ▼
[6] Risque pré-trade ─────────────── limites, expositions, kill switch
   ▼
[7] Génération d'ordre ────────────── encodage, numéro de séquence
   ▼
[8] Ring buffer TX → NIC ──────────── transmission, horodatage sortie
   ▼
Bourse
```

Chaque frontière est un point de mesure potentiel : avant/après un ring buffer, à l'entrée et à la sortie du parseur, avant et après la décision. Un **budget tick-to-trade** se construit de bas en haut :

| Étage | Budget cible (exemple) | Poste de latence dominant | Levier principal |
|---|---|---|---|
| NIC/PCIe/DMA | 300-800 ns | latence PCIe, traitement NIC, coalescence | régler la NIC, le polling, la localité |
| Pile réseau / bypass | 200-700 ns | interruptions, copies, syscalls | kernel bypass, busy polling, IRQ sur le bon cœur |
| Décodage | 150-500 ns | accès mémoire, branches, format | parseur sans allocation, données compactes |
| Carnet | 200-800 ns | cache misses, pointeurs, contention | structures compactes, localité, sharding |
| Stratégie | 100-1000 ns | calcul, branches, appels | code droit, pas d'allocation, pas de lock |
| Risque | 50-300 ns | accès partagés, atomicité | état local, règles bornées |
| Émission + NIC | 300-800 ns | encodage, ring, porte, PCIe | émission directe, batching maîtrisé |

La somme d'un budget réaliste se situe aujourd'hui souvent entre **1 et 5 µs** pour un chemin critique très optimisé, et entre **10 et 100 µs** pour un système classique en espace utilisateur avec pile noyau. Les acteurs les plus rapides descendent sous la microseconde sur certaines étapes grâce à du matériel dédié (FPGA, NIC intelligente), mais le coût d'ingénierie et de validation croît brutalement.

Prenons un scénario chiffré pour voir comment les étages se composent réellement. Supposons un chemin kernel bypass sur un serveur colocalisé : réception NIC et DMA 350 ns, polling et désencapsulation 250 ns, décodage binaire 300 ns, mise à jour du carnet 450 ns, décision de stratégie 200 ns, contrôle de risque 100 ns, encodage et émission 350 ns. La somme des médianes vaut 2 000 ns, soit 2 µs. Ce chiffre n'est pas la latence p99. Chaque étage a sa propre queue : si la mise à jour du carnet rate la LLC dans 1 % des cas et coûte alors 2 µs de plus, et si le décodage subit un défaut de page ou une IRQ à 5 µs une fois sur mille, la somme des queues ne s'additionne pas linéairement mais le p99 du chemin complet se situe plutôt autour de 5 à 8 µs, et le p99.9 peut dépasser 20 µs. Autrement dit, un budget en médianes donne une intuition du coût moyen, pas une garantie sur la queue. Pour dimensionner un SLA, il faut mesurer la distribution **par étage** sur la même charge, puis vérifier empiriquement la distribution de bout en bout : les queues ne sont pas indépendantes, et un même événement (une migration de page, une rafale de marché) peut dégrader plusieurs étages à la fois.

La **loi de Little**, $L = \lambda W$, donne un deuxième outil de raisonnement. Si un flux de 100 000 messages par seconde traverse un étage dont le temps de séjour moyen est de 20 µs, le nombre moyen d'éléments en cours vaut $100\,000 \times 20\cdot10^{-6} = 2$. Si la latence double à cause d'une contention, le nombre en vol double à débit constant ; si le débit entrant reste le même alors que le service ralentit, la file d'attente croît au rythme de la différence entre arrivées et départs. Un buffer dimensionné pour « le débit moyen » sans marge de latence se remplit donc pendant les rafales, et une fois plein, la politique de rejet ou de blocage détermine la perte. La loi de Little ne prédit pas la forme de la queue, mais elle relie trois grandeurs que l'on peut mesurer séparément : débit, temps de séjour et occupation.

**Débit ou latence ?** On ne peut pas maximiser les deux au même moment. Le *batching* (traiter 10 paquets à la fois) améliore le débit et l'efficacité CPU mais ajoute l'attente du dernier paquet du lot. Le polling permanent (`busy polling`) réduit la latence de réveil mais consomme un cœur entier et de l'énergie. En HFT, on privilégie la latence **bornée** et le débit **suffisant** : traiter un flux soutenu sans construire de files qui explosent en cas de rafale. La **loi de Little** rappelle que le nombre moyen d'éléments dans un système est le produit du débit par le temps de séjour : si le temps de séjour double, la file double à débit constant, jusqu'à saturation.

## 1.3 Les métriques qui comptent

### Distribution et percentiles

Soit une série de $N$ mesures de latence triées $t_{(1)} \le \dots \le t_{(N)}$. La médiane est $t_{(N/2)}$, le p99 est la valeur en dessous de laquelle 99 % des mesures tombent, le p99.9 la valeur à 99,9 %, etc. **Le maximum seul est fragile** (un seul échantillon peut être aberrant), mais un maximum proche du p99.99 signale une queue lourde structurelle.

| Métrique | Ce qu'elle raconte | Piège |
|---|---|---|
| Moyenne | Coût moyen | Masque complètement les pics |
| p50 | Comportement typique | Rassure à tort sur les rafales |
| p99 / p99.9 | Expérience des pires instants fréquents | Nécessite assez d'échantillons pour être stable |
| p99.99 / max | Événements rares : OOM, compaction, IRQ | Très sensible au volume et à la charge |
| Écart-type | Dispersion globale | Suppose une distribution gaussienne, faux ici |
| Jitter | Variation d'une mesure à l'autre ou de l'intervalle entre événements | Sensible à la définition utilisée |

**Combien d'échantillons ?** Pour estimer un p99.9 de façon raisonnable, il faut au moins plusieurs milliers d'observations, idéalement des dizaines de milliers ou plus. Un p99.99 stable demande des centaines de milliers d'échantillons sur des heures. Si vous mesurez 500 ordres, le p99.9 est la 1re ou la 2e pire valeur : vous ne mesurez pas le p99.9, vous mesurez le hasard.

Le calcul derrière cette règle est utile à refaire. Pour un quantile $q$, le nombre d'observations attendues au-dessus du seuil est $N(1-q)$. Avec $N = 10\,000$ et $q = 0{,}999$, on attend environ 10 observations dans la queue : l'estimation de la valeur du percentile est encore bruitée, mais l'ordre de grandeur de la queue est visible. Avec $N = 1\,000\,000$, on en attend 1 000, et une variation de quelques dizaines d'exceptions ne déplace plus beaucoup le seuil. Avec $N = 500$, on attend 0,5 observation : le « p99.9 » tombe sur le maximum ou l'avant-dernier maximum, et changer un seul événement le déplace arbitrairement. En pratique, les percentiles élevés ne sont pas des propriétés intrinsèques du code mais des statistiques d'échantillon : publiez toujours $N$, la durée de la fenêtre, la charge et le seuil exact utilisé pour la troncature éventuelle des valeurs aberrantes. Si vous tronquez les latences à 1 ms dans l'histogramme, dites-le, car cela change la lecture de la queue.

Un exemple de *coordinated omission* permet de mesurer l'ampleur du biais. Un générateur envoie une requête toutes les 100 µs pendant 10 secondes, soit 100 000 requêtes. Une pause de 10 ms survient : pendant cette pause, 100 échéances ne sont jamais émises si le générateur attend chaque réponse. Le système enregistre 99 900 requêtes avec une latence normale et une seule requête avec une latence de 10 ms. Sur 100 000 échantillons, le p99.9 correspond aux 100 observations les plus élevées : avec la mesure biaisée, une seule valeur élevée est disponible et le seuil estimé reste proche des latences normales, alors qu'une mesure corrigée produirait 100 échantillons à 10 ms et placerait le p99.9 dans cette queue. Le biais peut ainsi déplacer le p99.9 d'un facteur plusieurs sans qu'aucune requête n'ait été perdue. La correction consiste à enregistrer pour chaque échéance planifiée l'heure prévue et l'heure réelle de traitement : la latence corrigée est l'heure de fin moins l'heure prévue, et les échéances manquées produisent des échantillons de latence élevée même si aucune requête n'a été envoyée.

### Coordinated omission et boucles de mesure

Le **coordinated omission** se produit quand le système est ralenti par une pause et que la mesure « saute » les événements qui auraient dû arriver pendant cette pause. Exemple classique : un générateur envoie un tick toutes les 100 µs et attend la réponse avant d'envoyer le suivant. Si une pause de 10 ms survient, le générateur n'envoie rien pendant la pause, et l'histogramme enregistre une seule latence élevée au lieu des 100 événements manqués. La queue de latence est sous-estimée.

Solution : mesurer en **boucle ouverte** (générer ou recevoir à intervalle planifié et horodater l'heure prévue et l'heure réelle) ou corriger les mesures en enregistrant l'écart entre l'échéance et l'événement traité. En production, l'horodatage matériel du NIC et l'horodatage applicatif donnent deux points fiables ; le reste est une estimation de la file d'attente.

### Latence de service, latence d'attente, latence de bout en bout

Trois mesures différentes sont souvent mélangées :

- **Latence de traitement** : temps CPU entre le début et la fin d'une fonction (par exemple le parseur). Utile pour optimiser un étage, insuffisante pour juger l'expérience.
- **Latence d'attente** : temps passé dans une file avant d'être traité. C'est ici que le batching, le manque de cœurs ou une pause GC/logging se voient.
- **Latence de bout en bout** : de l'événement externe (timestamp NIC à l'entrée de la bourse) à l'effet externe (timestamp NIC de sortie ou acquittement bourse). C'est la seule qui compte pour le P&L, mais elle exige une horloge comparable entre les points.

## 1.4 Mesurer des nanosecondes

### TSC : le compteur de cycles de référence

Sur x86, le **Time Stamp Counter** (`rdtsc`) est un compteur 64 bits incrémenté à une fréquence constante (`constant_tsc`, `nonstop_tsc`). Ce n'est pas exactement le nombre de cycles du cœur à chaque instant : il suit une fréquence de référence, alors que le cœur peut « turboter » ou changer de fréquence. Pour convertir des cycles TSC en nanosecondes, on mesure la fréquence TSC une fois au démarrage, ou on récupère la valeur dans `/proc/cpuinfo` / `dmesg`.

```cpp
#include <x86intrin.h>
#include <cstdint>

inline uint64_t tsc_begin() {
    _mm_lfence();            // empêche la réordonnancement avant rdtsc
    return __rdtsc();
}
inline uint64_t tsc_end() {
    uint64_t t = __rdtscp(nullptr);  // rdtscp est partiellement sérialisant
    _mm_lfence();
    return t;
}
```

Pour mesurer une petite fonction, le coût de l'horodatage lui-même (quelques dizaines de cycles) doit être soustrait ou rendu négligeable. `rdtsc` peut être réordonné par le processeur autour de la charge mesurée ; `lfence` avant/après ou `rdtscp` limite ce réordonnancement. Pour des intervalles de quelques nanosecondes, la précision est mauvaise ; pour des fonctions de centaines de cycles, elle est excellente.

Ce point mérite d'être détaillé car il est la source d'erreurs systématiques dans les benchmarks. Le TSC est un compteur matériel qui compte à la fréquence nominale du processeur (par exemple `TSC_MHz = 2500`), pas à la fréquence instantanée du cœur. Un cœur qui tourne à 3,8 GHz exécute environ 1,52 cycle cœur par tick TSC ; à 2,2 GHz, il en exécute 0,88. Quand vous lisez `rdtsc` avant et après une fonction, la différence est en ticks TSC, et `delta_ticks / 2.5` donne des nanosecondes si le TSC est bien 2,5 GHz. En revanche, si vous voulez comparer au nombre de cycles d'exécution du cœur, il faut multiplier par le rapport de fréquences ou lire les compteurs PMU `cycles` et `ref-cycles` : `ref-cycles` suit la fréquence de référence, `cycles` celle du cœur. Un même code de 1 000 cycles cœur dure 263 ns à 3,8 GHz et 455 ns à 2,2 GHz ; exprimé en ticks TSC à 2,5 GHz, il mesure respectivement 658 et 1 138 ticks. C'est pourquoi un benchmark qui change de fréquence sans le dire semble « ralentir » alors que le nombre de cycles est identique. Le coût de `lfence` et de `rdtscp` lui-même est de l'ordre de quelques dizaines de cycles ; pour une fonction de 200 cycles, l'instrumentation peut représenter 10 à 30 % du temps mesuré. Mesurez le coût d'une paire vide (`begin(); end();`) et soustrayez-le, ou évitez d'instrumenter chaque itération si la fonction est très courte. Attention aussi au fait que `rdtsc` n'est pas une barrière de mémoire complète : sans `lfence`, le CPU peut charger des données de la fonction avant la lecture du compteur, ce qui sous-estime la latence des accès mémoire justement là où on veut la mesurer.

**TSC et fréquence :** `perf stat` distingue `cycles` (cycles du cœur) et `ref-cycles` (référence). Un code qui prend 1 000 cycles à 2,5 GHz dure 400 ns ; le même code à 3,8 GHz dure 263 ns. Si le governor change de fréquence pendant la mesure, vos résultats deviennent incomparables. Pour les benchmarks, fixez la fréquence ou verrouillez le gouvernor (Module 7), et documentez la fréquence réelle (`turbostat` donne la fréquence effective).

### Horloge monotone et horodatage matériel

`clock_gettime(CLOCK_MONOTONIC_RAW, ...)` est implémenté via vDSO : pas d'appel système, mais un coût de l'ordre de 15-30 ns et une précision dépendante de la source d'horloge. Pour le P&L et la corrélation avec la bourse, la référence est l'**horodatage matériel** : NIC avec PTP, commutateurs et horloges de bourse. Il faut alors soigner la synchronisation (PTP, phc2sys, vérification de l'offset et de la dérive) et savoir quel timestamp est pris (avant/après la désérialisation, à la sortie du PHY, etc.).

**Le coût de l'instrumentation** : écrire un timestamp dans un tableau à chaque événement ajoute un accès mémoire, parfois un défaut de cache, et peut changer le comportement du code. En production, on échantillonne, on agrège dans des compteurs par cœur, ou on enregistre dans un ring buffer dédié à un cœur de télémétrie. En benchmark, on peut mesurer chaque itération mais on vérifie que le résultat ne dépend pas de la mesure (comparer avec/sans instrumentation).

## 1.5 Construire une baseline reproductible

Une mesure isolée ne vaut rien. Une baseline doit documenter :

| Élément | À noter |
|---|---|
| Matériel | CPU, microcode, BIOS, sockets, NUMA, SMT, RAM (fréquence, canaux), NIC, disque |
| Noyau | Version, paramètres de boot (`/proc/cmdline`), mitigations actives, modules |
| Politiques | Governor, C-states, turbo, `isolcpus`, `nohz_full`, IRQ, THP, huge pages, `numa_balancing` |
| Logiciel | Commit, options de compilation (`-O3`, `-march=native`, LTO), versions des bibliothèques |
| Charge | Débit, taille des messages, nombre de flux, durée, taux de rafale, warmup |
| Méthode | Boucle ouverte/fermée, point de mesure, nombre d'échantillons, pinning, fréquence effective |

**Protocole minimal** : (1) isoler la machine de toute charge non nécessaire ; (2) épingler le processus de mesure et la cible sur des cœurs dédiés ; (3) fixer la fréquence ou mesurer la fréquence à chaque run ; (4) faire un warmup suffisant pour charger le code et les données ; (5) alterner A/B (A, B, A, B) pour annuler la dérive thermique et les effets de cache ; (6) répéter le run et publier la variabilité entre runs ; (7) conserver les histogrammes bruts.

Le warm-up n'est pas une formalité : au premier passage, le code et les données froides paient des défauts de page, des remplissages de TLB, des chargements de lignes dans L1/L2/L3 et l'entraînement des prédicteurs de branche. Sur un banc de 20 000 itérations, les premières centaines d'itérations peuvent être deux à dix fois plus lentes et contaminer le p99 si elles sont incluses. Le nombre d'itérations de chauffe doit couvrir au moins la taille des structures utilisées et laisser les préfetcheurs stabiliser leur état. Inversement, un warm-up trop long peut masquer une pathologie réelle (par exemple une allocation paresseuse qui ne se produit qu'au premier événement) : si le comportement en production inclut des démarrages à froid ou des reprises après incident, mesurez aussi ce cas séparément. L'alternance A/B/B/A répond à un autre biais : la fréquence et la température dérivent au cours d'une session, et un run A toujours en premier peut sembler plus rapide grâce à un turbo plus élevé ou des caches plus propres. Enfin, comparez toujours la dispersion entre runs à l'écart que vous cherchez à mesurer : un gain de 5 % sur un banc dont la variabilité inter-runs est de 10 % n'est pas démontré. Pour les microbenchmarks, publiez au minimum la médiane, le p99 et l'écart entre le meilleur et le pire run dans des conditions documentées ; pour les mesures de production, conservez les histogrammes bruts afin de pouvoir recalculer les percentiles et détecter une dérive de distribution.

> **Piège : le banc qui mesure le banc**
> Un benchmark qui alloue dynamiquement, écrit sur stdout, fait des appels système ou mesure avec une horloge coûteuse sur chaque événement mesure surtout le coût de son instrumentation. Vérifiez que la latence observée ne s'effondre pas quand vous retirez l'instrumentation, et que l'ordre de grandeur est cohérent avec le nombre d'instructions et les accès mémoire attendus.

## 1.6 TP 1 : Banc de mesure de latence et d'histogramme

**Objectif** : écrire un petit banc qui mesure la latence d'une fonction et produit un histogramme en percentiles, sur un cœur épinglé.

**Étape 1 : Préparer la machine.** Vérifiez la topologie et la fréquence.

```bash
lscpu -e
cat /proc/cmdline
cpupower frequency-info | head -30
taskset -pc $$
```

Notez un cœur isolé (par exemple le CPU 4) que vous utiliserez pour le banc. Pour un premier TP, contentez-vous d'épingler le processus avec `taskset -c 4` ; l'isolation complète sera vue au Module 6.

**Étape 2 : Écrire le banc.** Le programme suivant mesure une fonction de hachage ou une somme de tableau, collecte des milliers d'échantillons et imprime un histogramme logarithmique simple.

```cpp
#include <x86intrin.h>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <vector>

static inline uint64_t begin() { _mm_lfence(); return __rdtsc(); }
static inline uint64_t end()   { uint64_t t = __rdtscp(nullptr); _mm_lfence(); return t; }

// Travail à mesurer : remplacez par votre fonction.
__attribute__((noinline))
uint64_t work(uint64_t x, const uint64_t* data, size_t n) {
    for (size_t i = 0; i < n; ++i) x = (x ^ data[i]) * 1099511628211ULL;
    return x;
}

int main() {
    const size_t N = 20000;
    std::vector<uint64_t> data(4096, 0x9e3779b97f4a7c15ULL);
    std::vector<uint64_t> samples; samples.reserve(N);
    uint64_t x = 1;
    for (int i = 0; i < 2000; ++i) x ^= work(x, data.data(), data.size()); // warmup
    for (size_t i = 0; i < N; ++i) {
        uint64_t a = begin();
        x ^= work(x, data.data(), data.size());
        uint64_t b = end();
        samples.push_back(b - a);
    }
    std::sort(samples.begin(), samples.end());
    auto pct = [&](double p) { return samples[(size_t)(p * (samples.size() - 1))]; };
    double tsc_ghz = 2.5; // mesurez la vôtre !
    printf("tsc_ghz=%.3f  p50=%.0f cyc (%.0f ns)  p99=%.0f cyc (%.0f ns)  p99.9=%.0f cyc  max=%.0f cyc\n",
           tsc_ghz,
           (double)pct(0.50), pct(0.50) / tsc_ghz,
           (double)pct(0.99), pct(0.99) / tsc_ghz,
           (double)pct(0.999), (double)pct(1.0));
    return 0;
}
```

Compilez et exécutez :

```bash
g++ -O3 -march=native -std=c++20 bench.cpp -o bench
taskset -c 4 ./bench
taskset -c 4 ./bench
```

**Résultat attendu** : des valeurs de l'ordre de quelques centaines à quelques milliers de cycles selon la taille du tableau, avec un p99 proche du p50 si rien ne perturbe le banc. Si vous observez des pics à 10 000-50 000 cycles, cherchez : fréquence variable, contention, IRQ sur le cœur, migration (vérifiez avec `taskset -pc`), défauts de cache du warmup, ou compilateur qui a supprimé/transformé le travail.

**Étape 3 : Faire varier la charge.** Réduisez `data.size()` à 64 puis augmentez à 1 000 000 d'éléments. Que devient la latence ? Pourquoi ? (Indice : L1/L2/L3, TLB, DRAM.)

**Étape 4 : Instrumenter sans mesurer.** Enregistrez la fréquence effective avec `turbostat --show Bzy_MHz` ou `perf stat -e cycles,ref-cycles` pendant le run. Refaites le run avec le gouvernor `performance` (si vous pouvez) et comparez les cycles, pas seulement les nanosecondes.

**Critères de réussite** : vous savez convertir cycles TSC en ns, vous avez produit un histogramme, vous avez vérifié l'épinglage et la fréquence, et vous pouvez expliquer l'écart entre deux runs.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Temps négatif ou aberrant | `rdtsc` non sérialisé, migration, TSC instable | `lfence`/`rdtscp`, épinglage, vérifier `constant_tsc` |
| Latence multipliée par 2-3 | Fréquence du cœur changée, turbo | Fixer le gouvernor ou mesurer `cycles` et la fréquence |
| Pics réguliers | IRQ, tick noyau, tâche de fond | Isoler les cœurs (Module 6), surveiller `/proc/interrupts` |
| Code trop rapide | Compilateur a optimisé le travail | `noinline`, `asm volatile("" : "+r"(x))`, lire le résultat |
| p99.9 identique au max | Trop peu d'échantillons | Augmenter N ou mesurer plus longtemps |

## 1.7 Vérifiez votre compréhension

1. Pourquoi la latence moyenne est-elle une métrique trompeuse pour un système HFT ?
2. Qu'est-ce que le *coordinated omission* et comment le corriger ?
3. Quelle est la différence entre un cycle TSC et un cycle du cœur ? Pourquoi faut-il mesurer la fréquence pour convertir des cycles en nanosecondes ?
4. Pourquoi un p99.9 estimé sur 500 événements n'est-il pas fiable ?
5. Que mesure la loi de Little et quel est son intérêt pour dimensionner une file ?
6. Citez trois éléments à documenter dans une baseline de performance.

**Éléments de réponse**

1. Parce que la queue de distribution (p99.9, pire cas) détermine les pertes lors des rafales et des pics de volatilité :
    - Des pics rares peuvent dominer le P&L alors que la moyenne reste basse.

2. Le générateur cesse d'envoyer pendant une pause et ne mesure qu'une seule latence élevée au lieu de toutes les échéances manquées :
    - Il faut mesurer en boucle ouverte ou enregistrer l'écart entre l'échéance prévue et l'événement traité.

3. Le TSC suit une fréquence de référence constante, tandis que le cœur peut changer de fréquence (turbo, P-states).
    - Convertir des cycles en ns exige la fréquence effective, ou mesurer en cycles et documenter la fréquence.

4. Parce que le p99.9 tomberait sur la 1re ou 2e valeur extrême d'une série trop courte : c'est un maximum déguisé, très instable statistiquement.

5. Le nombre moyen d'éléments dans un système est le débit multiplié par le temps de séjour :
    - À débit constant, une hausse de la latence fait croître la file, ce qui permet de dimensionner les buffers et de détecter les points de saturation.

6. Matériel/BIOS/microcode, version du noyau et paramètres de boot, politiques CPU (governor, C-states, turbo), options de compilation, charge et méthode de mesure, fréquence effective, point de mesure et nombre d'échantillons.


> **À retenir**
> - Optimisez **la distribution**, pas la moyenne : p50, p99, p99.9, p99.99, jitter, et le contexte de mesure.
> - **Mesurez avant de régler** et documentez la fréquence, l'isolation, la charge et le point de mesure.
> - Le **budget tick-to-trade** se construit étage par étage ; chaque étage a un poste dominant et un levier.
> - Le coût de l'instrumentation et le *coordinated omission* peuvent fausser complètement vos conclusions.
<!-- DETAIL:FIN -->
