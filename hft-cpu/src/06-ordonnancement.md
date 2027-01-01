# Module 6 : Ordonnancement, isolation et interruptions

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Un thread critique ne s'exécute jamais seul : il partage son cœur avec l'ordonnanceur, les interruptions matérielles, les softirqs, les threads noyau et le tick du système. Même un code parfaitement optimisé produit une queue de latence inacceptable s'il subit une IRQ réseau mal routée, une migration ou un réveil de kworker. Ce chapitre décrit ce qui peut interrompre un thread, les modèles d'ordonnancement Linux, les mécanismes d'isolation (`isolcpus`, `nohz_full`, `rcu_nocbs`), le routage des IRQ et les méthodes pour mesurer le bruit résiduel. L'objectif est de distinguer **isolation** (ne pas être dérangé) et **ordonnancement** (être choisi au bon moment) : les deux sont nécessaires.

## 2. L'intuition

> **À retenir** : un thread critique partage son cœur avec IRQ, softirqs, kthreads, tick et ordonnanceur ; le coût d'une interruption inclut les caches et le TLB froids ; `isolcpus`, `nohz_full` et `rcu_nocbs` vont ensemble et se vérifient par la mesure ; les IRQ et `irqbalance` doivent être routés hors du cœur critique ; et `cyclictest`, `ftrace`/`bpftrace` et un banc de bout en bout sont nécessaires pour prouver le silence obtenu.

## 3. La construction mentale

![Ordonnancement, interruptions et cœur isolé](assets/diagrams/ordonnancement.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **7.1 Ce qui peut interrompre votre thread**
- **7.2 Ordonnancement Linux en bref**
- **7.3 Isolation : `isolcpus`, `nohz_full`, `rcu_nocbs`**
- **7.4 Interruptions réseau et routage IRQ**
- **7.5 Mesurer le bruit et conclure**

## 4. Le mécanisme réel

### 7.1 Ce qui peut interrompre votre thread

Sur un cœur donné, un thread subit plusieurs familles d'événements. Les **interruptions matérielles** (IRQ) proviennent du réseau, du stockage, des timers et des **IPI** (*Inter-Processor Interrupts*) envoyées par d'autres cœurs (réveil, TLB shootdown, arrêt). Les **NMI** (*Non-Maskable Interrupts*) sont utilisées par le noyau et le PMU ; les **SMI** (*System Management Interrupts*) sont des interruptions du firmware (gestion thermique, BMC) totalement invisibles au noyau et capables de geler tous les cœurs pendant des microsecondes ou plus. Les **softirqs** et tasklets traitent le réseau, le block, les timers et RCU de manière différée, soit au retour d'IRQ, soit dans `ksoftirqd/N`. Les **kthreads** (`kworker`, `ksoftirqd`, `rcuop`, `rcuc`, `khugepaged`, `kcompactd`, `migration`, watchdog) peuvent être réveillés sur le cœur critique. Enfin viennent les **réveils de threads** et préemptions par l'ordonnanceur, les **défauts** (page fault, TLB shootdown, allocation) et les effets de la **virtualisation** (steal time, co-tenants).

Le coût d'une interruption dépasse largement la durée du gestionnaire. Quand une IRQ arrive, le matériel sauve un contexte minimal, saute vers le vecteur, le noyau exécute le top-half puis éventuellement un softirq, et revient. Le thread perd non seulement les cycles du gestionnaire, mais aussi la chaleur de son état : des lignes L1/L2 et des entrées TLB peuvent être évincées par le code du noyau, le prédicteur de branche a été entraîné sur un autre flux et le pipeline a été vidé. Un scénario typique : un thread traite un paquet en 400 ns, une IRQ réseau sur le même cœur dure 2 µs, puis le thread reprend et paie 1 µs de cache froid ; le pic observé est de 3,4 µs alors que le gestionnaire ne représente que 2 µs. Un **context switch** coûte de même bien plus que les quelques centaines de cycles de sauvegarde des registres dès qu'on inclut le TLB, les caches et la prédiction.

Suivons le chemin d'un paquet réseau jusqu'au réveil d'un thread endormi. La NIC écrit le paquet en mémoire par **DMA** (*Direct Memory Access*) et met à jour un descripteur dans un anneau. Elle émet une interruption **MSI-X** sur un vecteur routé vers un cœur : si c'est le cœur critique, la préemption est immédiate. Le top-half du pilote acquitte l'interruption et planifie un softirq `NET_RX`. Celui-ci s'exécute au retour d'IRQ ou dans `ksoftirqd`, parcourt les descripteurs, construit les `sk_buff` et remonte la pile jusqu'à `wake_up_process`. L'ordonnanceur rend le thread runnable, éventuellement envoie une IPI de reschedule vers le cœur cible, puis un context switch restaure le thread. La latence de bout en bout inclut toute cette chaîne, plus le cache froid au retour : sur un serveur chargé, elle dépasse facilement plusieurs microsecondes et sa queue dépend des IRQ et kthreads concurrents.

Le **polling** court-circuite les étapes d'interruption et de réveil : le thread lit directement les complétions dans l'anneau DMA (DPDK, AF_XDP, `SO_BUSY_POLL`, `io_uring` avec `SQPOLL`). Il consomme 100 % d'un cœur mais supprime une file et un context switch. Le choix n'est pas idéologique : sur un flux rare, le polling gaspille un cœur ; sur un flux critique à forte fréquence, il retire un étage entier de la queue. Mesurez les deux modèles avec la distribution complète, pas seulement la moyenne.

### 7.2 Ordonnancement Linux en bref

Linux utilise **CFS/EEVDF** pour les tâches normales (`SCHED_OTHER`) : équité proportionnelle au poids (`nice` de -20 à 19) et échéances virtuelles pour EEVDF. Un thread runnable attend un cœur ; plus il y a de threads runnables que de cœurs, plus l'attente et le jitter augmentent. Les classes temps réel sont `SCHED_FIFO` (priorité stricte 1 à 99, le thread reste jusqu'à blocage, `sched_yield` ou préemption par plus prioritaire), `SCHED_RR` (même logique avec quantum) et `SCHED_DEADLINE` (budget `sched_runtime` par `sched_period` et échéance `sched_deadline`). Un thread `SCHED_FIFO` de priorité 80 s'exécute avant un `SCHED_OTHER` et avant un `SCHED_FIFO` de priorité 50 ; il peut affamer le système s'il ne dort jamais.

Deux détails piègent souvent les déploiements. D'abord, le noyau limite par défaut le temps réel via `sched_rt_runtime_us` et `sched_rt_period_us` (souvent 950 ms sur 1 s) : un thread temps réel qui consomme 100 % d'un cœur peut être **throttlé** périodiquement, produisant une pause exactement là où on ne l'attendait pas. Vérifiez `/proc/sys/kernel/sched_rt_runtime_us` ; désactiver cette protection (`-1`) supprime le garde-fou et exige un watchdog externe et un mécanisme de sortie sûr. Ensuite, un cgroup avec `cpu.max` peut throttler aussi un thread temps réel ; ne limitez pas le cgroup du cœur critique. Un `SCHED_DEADLINE` n'est pas un temps réel dur de microcontrôleur : Linux standard ne garantit pas une borne absolue de latence d'IRQ.

Les modèles HFT typiques sont au nombre de quatre. Le **busy-poll épinglé** en `SCHED_FIFO` (souvent priorité 50 à 80) sur un cœur isolé, qui poll la NIC ou une file sans dormir : c'est le plus déterministe, au prix d'un cœur par thread et d'une consommation élevée ; il exige un mécanisme d'arrêt sûr (watchdog, signal) car un blocage dans la boucle peut geler le cœur. Le **réveil par IRQ** est plus économe mais paie la chaîne ISR → softirq → wake-up → context switch, variable et plus lente. Le **temps réel périodique** (`SCHED_DEADLINE`) sert aux tâches avec budget et WCET connu. Le modèle **hybride** place I/O, logique non critique et supervision sur des cœurs partagés, et le chemin critique sur des cœurs isolés reliés par des anneaux sans verrou. Dans tous les cas : un cœur isolé = un thread critique ; pas d'appel bloquant, pas de verrou, pas d'allocation, pas de `print`, pas d'exception sur le hot path ; et `mlockall` pour éviter un défaut de page ou un swap dans un thread temps réel.

### 7.3 Isolation : `isolcpus`, `nohz_full`, `rcu_nocbs`

L'isolation se configure surtout par les paramètres de ligne de commande du noyau (GRUB), complétés à chaud par l'affinité et les cgroups. Quatre paramètres forment un ensemble cohérent. **`isolcpus=2-7`** retire les CPU listés de l'ordonnanceur général : les tâches normales n'y sont plus placées automatiquement, mais vos threads critiques doivent être **épinglés explicitement** (`taskset`, `sched_setaffinity`, cpuset). **`nohz_full=2-7`** arrête le tick périodique sur ces CPU lorsqu'une seule tâche utilisateur exécutable y tourne ; si un kthread, une IRQ ou une seconde tâche apparaît, le tick peut se réactiver. **`rcu_nocbs=2-7`** déporte les callbacks RCU vers des threads `rcuop`/`rcuoc` qui tournent ailleurs. **`irqaffinity=0-1`** oriente les IRQ et les threads noyau non affinités par défaut vers les CPU non isolés.

```text
GRUB_CMDLINE_LINUX="... isolcpus=2-7 nohz_full=2-7 rcu_nocbs=2-7 irqaffinity=0-1 \
  processor.max_cstate=1 intel_idle.max_cstate=1"
```

Cette ligne est un exemple à adapter, pas une recette universelle : gardez toujours un ou deux cœurs non isolés pour le noyau, les IRQ et l'administration, et vérifiez la documentation de votre version de noyau, car les combinaisons et sous-options évoluent. `isolcpus` seul n'isole ni les IRQ, ni les timers, ni certains kthreads ; `nohz_full` sans `rcu_nocbs` laisse des callbacks RCU réveiller le cœur ; `nohz_full` avec une IRQ mal routée réactive le tick en continu. Le noyau a aussi des kthreads non déportables ou liés à des sous-systèmes (watchdogs, `khugepaged`, `kcompactd`) : vérifiez leur affinité ou désactivez ce qui n'est pas nécessaire avec discernement.

La vérification est plus importante que la configuration :

```bash
cat /proc/cmdline
cat /sys/devices/system/cpu/isolated
cat /sys/devices/system/cpu/nohz_full
ps -eo pid,psr,cls,rtprio,comm | grep -E 'rcu|migration|watchdog|ksoftirqd'
grep -E 'timer|eth|mlx|nvme' /proc/interrupts
```

Lisez le résultat avec méfiance : `ps -eo psr` liste le dernier CPU d'exécution, pas une garantie, mais un `psr` égal au cœur isolé pour un kthread est un signal d'alerte. `nohz_full` effectif se voit dans les compteurs `timer` par CPU de `/proc/interrupts` et dans `/sys/devices/system/cpu/nohz_full`. Les profils `tuned` (`latency-performance`, `realtime`, `network-latency`) donnent une base (governor, THP, swappiness, IRQ), mais il faut inspecter ce qu'ils modifient et mesurer : un profil générique ne remplace pas une configuration testée pour votre NIC, CPU et BIOS. `nmi_watchdog=0` supprime des NMI périodiques au prix d'une moindre détection de blocages ; ne désactivez pas toute surveillance en production sans plan de reprise.

### 7.4 Interruptions réseau et routage IRQ

Pour qu'une NIC alimente un thread sur un cœur isolé, plusieurs architectures coexistent. En **polling pur**, le thread lit les complétions sans IRQ : DPDK, AF_XDP zéro-copie avec `XDP_TX`/`XDP_REDIRECT`, `SO_BUSY_POLL` (à régler avec `net.core.busy_poll` et `net.core.busy_read`, si le pilote expose `ndo_busy_poll`), ou `io_uring` en mode `SQPOLL`. En **IRQ classique**, la NIC émet des MSI-X routées vers un cœur choisi : déplacez-les hors du cœur critique en écrivant dans `/proc/irq/<n>/smp_affinity_list` (ou via `irqbalance` configuré, ou `ethtool -X`/`-L` pour les files RSS et les queues). Vérifiez que la NIC, ses queues et le cœur choisi sont sur le bon nœud NUMA.

Attention à l'affinité automatique : `irqbalance` peut déplacer des IRQ après un réveil ou un changement de charge ; sur une machine HFT, on le désactive ou on le confine. Les IRQ des autres périphériques (NVMe, USB, management, BMC) doivent aussi être écartées des cœurs critiques. Le **RPS/RFS** et le **XPS** peuvent répartir ou orienter le traitement réseau ; ils sont utiles sur des serveurs généralistes mais ajoutent des IPI et de la variabilité quand on cherche un chemin dédié. Enfin, le **timer tick** lui-même est une IRQ : `nohz_full` le supprime sur un cœur avec une seule tâche utilisateur, à condition que rien d'autre n'y tourne.

### 7.5 Mesurer le bruit et conclure

Le bruit résiduel se mesure de plusieurs façons complémentaires. `cyclictest -t 1 -p 80 -a <cpu> -i 1000 -m -n -D 60` mesure l'écart entre réveil attendu et réveil réel d'un thread temps réel périodique : c'est le test de référence pour voir la latence d'interruption et de réveil. Un banc applicatif instrumenté mesure la latence par événement (p50, p99, p99.9, max) et doit être comparé à `cyclictest`. `/proc/interrupts`, `/proc/softirqs` et `/proc/sched_debug` montrent l'activité par CPU ; `ftrace`/`trace-cmd` et `bpftrace` tracent `irq`, `softirq`, `sched_switch`, `timer` et les kthreads pour identifier l'origine d'un pic. `perf stat` indique les context switches et migrations ; `dmesg -T` révèle erreurs, throttling, SMI ou événements firmware ; `turbostat` surveille fréquence et C-states.

Méthode : (1) définir la cible (par exemple p99.9 < 20 µs) et le scénario de charge ; (2) isoler le cœur, épingler le thread, router les IRQ et les kthreads hors du cœur ; (3) mesurer `cyclictest` et le banc applicatif sur plusieurs minutes, avec et sans charge ; (4) corréler chaque pic avec une trace ou un compteur ; (5) corriger une cause à la fois et documenter ; (6) vérifier après redémarrage et après mise à jour (le BIOS, le noyau ou un service peut réintroduire du bruit). Le TP 5 du cours isole un cœur et compare le bruit avec et sans réglages.

Pièges fréquents : isoler un cœur avec `isolcpus` et croire que plus rien ne l'interrompt (IRQ, timers, RCU et IPI continuent) ; oublier de désactiver `irqbalance` ou de vérifier `/proc/irq/*/smp_affinity_list` ; ne pas épingler le thread sur le cœur isolé ; laisser un service de supervision ou un collecteur de métriques tourner sur le cœur critique ; oublier le throttling temps réel (`sched_rt_runtime_us`) ou un cgroup `cpu.max` ; mesurer le code utilisateur seul et attribuer au code une latence venue du noyau ; ou désactiver tous les C-states et chauffer le paquet au point de déclencher du throttling (Module 8). Un dernier piège : les TLB shootdowns et les IPI de réveil ne respectent pas `isolcpus`, et un processus mono-thread qui modifie ses mappings peut perturber un autre thread du même processus.

## 5. L'application

**Objectifs du chapitre**

- Comprendre le cycle de vie d'un thread Linux : états, réveil, migration, préemption, steal time.
- Choisir un modèle d'exécution déterministe : thread épinglé, boucle de polling, ordonnanceur temps réel ou `SCHED_DEADLINE`.
- Isoler des cœurs avec `isolcpus`, `nohz_full`, `rcu_nocbs`, `TUNED` et vérifier l'absence de bruit.
- Router les interruptions (IRQ, timers) et configurer un noyau/BIOS adapté à la latence.
- Mesurer et diagnostiquer les perturbations : `ftrace`, `trace-cmd`, `cyclictest`, `/proc/interrupts`, `softirqs`.
- Réaliser le TP 5 : isoler un cœur et mesurer le bruit résiduel.

**Mise en pratique guidée**

- **6.6 TP 5 : Isoler un cœur et mesurer le bruit** — configurer un cœur isolé (dans une VM ou sur une machine de test), épingler un thread temps réel et mesurer la latence résiduelle avec `cyclictest`, puis identifier les sources de bruit.
  - Étapes : Programme complet prêt à copier

## 6. La vérification

1. Pourquoi `isolcpus` ne suffit-il pas à garantir un cœur silencieux ?
2. Quelle est la différence entre un thread temps réel réveillé et un thread qui poll ?
3. À quoi servent `nohz_full` et `rcu_nocbs`, et pourquoi vont-ils souvent ensemble ?
4. Pourquoi un TLB shootdown peut-il perturber un cœur isolé ?
5. Comment `SO_BUSY_POLL`/`io_uring` SQPOLL changent-ils le chemin d'interruption, et quels sont leurs coûts ?
6. Comment vérifier qu'aucune IRQ n'arrive sur votre cœur critique ?

<details>
<summary>Réponses</summary>

1. Parce que `isolcpus` ne retire que le placement automatique des tâches :
    - Les IRQ, timers, kthreads, RCU et IPI peuvent encore s'exécuter sur ces cœurs, et il faut une configuration complémentaire (affinité IRQ, `nohz_full`, `rcu_nocbs`, etc.).

2. Un thread réveillé dort jusqu'à une IRQ/timer, ce qui ajoute la latence de réveil, du scheduler et des caches froids :
    - Un thread qui poll reste actif, supprime ce coût mais consomme 100 % d'un cœur et nécessite une sortie sûre.

3. `nohz_full` arrête le tick sur les cœurs isolés pour éliminer les interruptions de timer :
    - `rcu_nocbs` déporte les callbacks RCU sur des kthreads dédiés pour que ces cœurs ne soient pas réveillés par RCU.

4. Parce qu'une invalidation de TLB est envoyée par IPI aux cœurs qui ont le mm actif, même isolés :
    - Elle survient lors de modifications de mappings (`munmap`, `mprotect`, `fork`, etc.).

5. Ils permettent à l'application de poller la NIC ou les files sans dépendre des IRQ, réduisant la latence de réveil et les interruptions :
    - Coûts : CPU brûlé, configuration matérielle/pilote, complexité, et un cœur par flux critique.

6. En regardant `/proc/interrupts` par CPU, `/proc/softirqs`, l'affinité des IRQ (`/proc/irq/*/smp_affinity_list`), et les threads présents sur le cœur (`ps -eo psr,cls,comm`), complété par du tracing.


> **À retenir**
> - **Un cœur, un thread critique** : `isolcpus`, affinité stricte, IRQ ailleurs, kthreads déportés.
> - **Busy-poll** pour la latence minimale ; **réveil** pour l'efficacité ; le choix se mesure.
> - **`nohz_full` + `rcu_nocbs` + `irqaffinity`** forment un ensemble cohérent ; ne croyez pas qu'un seul paramètre suffise.
> - **Mesurez le bruit résiduel** avec `cyclictest` et `ftrace` : l'isolation n'est jamais parfaite, surtout en VM.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
> **Objectifs**
>
> - Comprendre le cycle de vie d'un thread Linux : états, réveil, migration, préemption, steal time.
> - Choisir un modèle d'exécution déterministe : thread épinglé, boucle de polling, ordonnanceur temps réel ou `SCHED_DEADLINE`.
> - Isoler des cœurs avec `isolcpus`, `nohz_full`, `rcu_nocbs`, `TUNED` et vérifier l'absence de bruit.
> - Router les interruptions (IRQ, timers) et configurer un noyau/BIOS adapté à la latence.
> - Mesurer et diagnostiquer les perturbations : `ftrace`, `trace-cmd`, `cyclictest`, `/proc/interrupts`, `softirqs`.
> - Réaliser le TP 5 : isoler un cœur et mesurer le bruit résiduel.

**Durée** : 5 h · **Prérequis** : Modules 2-5 · **TP associé** : TP 5.

## 6.0 Comprendre les concepts

### Prérequis et vocabulaire

Ce module suppose connus les notions de cœur/SMT, d'IRQ (chapitre **Préliminaires**, P.2 et P.9), de cache et de TLB (Modules 3 et 4). Voici le vocabulaire d'ordonnancement et d'isolation utilisé ensuite.

| Terme | Définition simple |
|---|---|
| **Ordonnanceur** | partie du noyau qui choisit, sur chaque cœur, quel thread prêt s'exécute à un instant donné. |
| **Runnable / running** | un thread runnable est prêt mais attend un cœur ; running signifie qu'il est en train de s'exécuter sur un cœur. Trop de runnables = attente et jitter. |
| **Préemption** | retrait du CPU à un thread au profit d'un autre plus prioritaire ou dont l'échéance est plus proche ; le contexte est sauvegardé puis restauré. |
| **Context switch** | changement de thread sur un cœur : sauvegarde/restauration des registres, changement d'espace mémoire (et de TLB), effet sur les caches. |
| **Jitter** | variation de la latence d'un événement à l'autre ; c'est la queue et la variance qui comptent en HFT, pas la moyenne. |
| **CFS / EEVDF** | ordonnanceur des tâches normales (`SCHED_OTHER`) : équité proportionnelle au poids (`nice`), avec des échéances virtuelles pour EEVDF. |
| **Temps réel POSIX** | `SCHED_FIFO` (priorité stricte, reste jusqu'à blocage/yield), `SCHED_RR` (même chose avec quantum), `SCHED_DEADLINE` (budget par période). |
| **`nice`** | poids d'une tâche `SCHED_OTHER`, de -20 (prioritaire) à 19 (faible) ; n'a pas le sens d'une priorité stricte temps réel. |
| **Affinité** | ensemble de CPU sur lesquels un thread peut s'exécuter (`taskset`, `sched_setaffinity`, `cpuset`). |
| **IRQ / MSI-X** | interruption matérielle / forme moderne véhiculée par message PCIe, routée vers un vecteur et donc vers un cœur. |
| **Softirq / ksoftirqd** | traitement différé des interruptions (réseau, block, timers) exécuté au retour d'IRQ ou par un thread noyau par cœur. |
| **IPI** | interruption envoyée d'un cœur à un autre (réveil, shootdown TLB, arrêt). |
| **NMI / SMI** | NMI : interruption non masquable utilisée par le noyau/PMU ; SMI : interruption firmware invisible à l'OS, souvent liée au BMC/gestion. |
| **Tick / hrtimer** | interruption périodique de l'ordonnanceur / minuteur haute résolution ; `nohz_full` supprime le tick sur un cœur dédié. |
| **`isolcpus`, `nohz_full`, `rcu_nocbs`** | paramètres noyau qui retirent des cœurs de l'ordonnanceur général / arrêtent le tick / déportent les callbacks RCU. |
| **kthread / RCU** | thread noyau (`kworker`, `rcuop`, `ksoftirqd`, `migration`, `khugepaged`) / mécanisme de libération différée sans verrou dont les callbacks peuvent réveiller un cœur. |
| **Busy-poll** | le thread reste actif à interroger une file ou la NIC au lieu de dormir et d'être réveillé par IRQ. |
| **Steal time** | temps où le vCPU est prêt mais où l'hyperviseur ne lui donne pas de CPU physique (virtualisation). |
| **`cyclictest`** | outil qui mesure l'écart entre réveil attendu et réveil réel d'un thread temps réel périodique. |

**Pourquoi ce module compte.** Un thread critique ne court pas seul : il partage son cœur avec l'ordonnanceur, les IRQ, les softirqs, les kthreads et le tick du noyau. Chaque préemption coûte non seulement le temps du gestionnaire, mais aussi du cache froid, du TLB rechargé et un prédicteur de branche dérouté. Un système dont le code est parfait mais qui reçoit une IRQ réseau de 2 µs sur le cœur critique toutes les millisecondes produit une latence de queue inacceptable. L'isolation et le routage des IRQ ne sont donc pas des « optimisations système » optionnelles : ce sont des conditions pour que les chiffres des modules précédents tiennent en production.

L'ordonnanceur décide quel thread s'exécute sur quel cœur et pendant combien de temps. Un thread est **runnable** quand il est prêt à s'exécuter mais attend un cœur, et **running** quand il est sur un cœur. Plus le nombre de threads runnables dépasse le nombre de cœurs, plus la latence d'attente augmente et plus le système est imprévisible : c'est la source de **jitter** la plus banale, avant même de parler de code.

Les ordonnanceurs modernes (EEVDF, CFS) cherchent l'équité et le débit ; le temps réel (SCHED_FIFO, SCHED_RR) privilégie la priorité et la prédictibilité, au prix du risque de faim des autres tâches. L'**affinité** (`taskset`, `cpuset`) force un thread sur un ensemble de cœurs, et l'**isolation** (`isolcpus`, `nohz_full`, `rcu_nocbs`) retire des cœurs du travail de fond du noyau. Mais isoler ne suffit pas : les interruptions, les RCU callbacks, les migrations et les IRQ peuvent encore toucher ces cœurs si on ne les configure pas.

Les **interruptions** sont un autre ordonnanceur implicite. Une NIC qui interrompt le même cœur que le thread critique le préempte ; `irqbalance` ou l'affinité manuelle des IRQ permettent de les déplacer. Le polling (busy polling, `SO_BUSY_POLL`) échange du CPU contre de la latence de réveil. Il faut enfin distinguer **isolation** (ne pas être dérangé) et **ordonnancement** (être choisi au bon moment) : un thread temps réel sur un cœur non isolé subira quand même les interruptions. Le module fournit les outils pour observer, mesurer et réduire cette variabilité sans casser la stabilité du système.

## 6.1 Ce qui peut interrompre votre thread

Un thread en espace utilisateur croit souvent qu'il s'exécute en continu. En réalité, sur un cœur donné, il subit :

- des **interruptions matérielles** (IRQ) : réseau, stockage, timers, IPI (inter-processor interrupts), NMI ;
- des **softirqs** et tasklets : traitement différé du réseau, block, RCU, timers ;
- des **réveils d'autres threads** : le scheduler peut préempter votre thread pour exécuter une autre tâche, ou le migrer ;
- des **événements noyau** : `ksoftirqd`, `rcu_*`, `khugepaged`, `kcompactd`, `kworker`, migration, watchdog ;
- des **micro-événements** : SMI (System Management Interrupt), mises à jour microcode, gestion thermique, C-states, turbo ;
- des **défauts** : TLB shootdowns, page faults, allocations ;
- la **virtualisation** : steal time, co-tenants, hyperviseur.

Chacun de ces événements ajoute des cycles et de la variance. Le but d'un système HFT n'est pas seulement d'avoir une latence moyenne basse, mais de **borner la queue** (p99.9/p99.99) et de comprendre les pics.

Le coût d'une interruption ne se limite pas à la durée du gestionnaire. Quand une IRQ arrive sur un cœur qui exécute votre thread, le matériel sauve un contexte minimal, saute vers le vecteur, le noyau exécute le gestionnaire (souvent court, mais peut réveiller un softirq ou un thread), puis revient. Le thread critique perd non seulement les cycles du gestionnaire mais aussi la chaleur de ses microarchitectures : les lignes de cache et les entrées TLB de son état courant peuvent être évincées par le code du noyau, le prédicteur de branche a été entraîné sur un autre flux, et le pipeline a été vidé. Au retour, les premiers accès du thread peuvent rater L1/L2 et coûter plus que la durée apparente de l'IRQ. Un scénario typique : un thread de trading traite un paquet en 400 ns, une IRQ réseau arrive sur le même cœur et dure 2 µs, puis le thread reprend et paie 1 µs de cache froid ; le pic observé est de 3,4 µs alors que le gestionnaire ne représentait que 2 µs. C'est pour cette raison que l'on déplace les IRQ hors des cœurs critiques plutôt que de se contenter de les rendre courtes, et que l'on mesure la latence de bout en bout avec les compteurs système en parallèle. Un autre cas est la préemption par l'ordonnanceur : si un thread plus prioritaire devient exécutable, votre thread est désordonné, son contexte sauvegardé, et le retour peut être retardé par la charge des autres cœurs (réveil, migration). Même un context switch « rapide » coûte de l'ordre du microseconde dès qu'on inclut les effets de cache et de TLB, bien plus que les quelques centaines de cycles de la commutation de registres.

### Mécanisme pas à pas : d'un paquet réseau au réveil du thread

Pour rendre le coût concret, suivons un paquet qui arrive sur une NIC et doit réveiller un thread applicatif endormi (modèle « réveil par IRQ », par opposition au polling du Module 10) :

1. **DMA** : la NIC écrit le paquet dans un buffer de réception en mémoire, sans CPU ; un descripteur est mis à jour dans un anneau.
2. **MSI-X** : la NIC émet une interruption ciblée sur un vecteur MSI-X ; l'affinité de cette IRQ détermine le cœur qui la reçoit. Si ce cœur est votre cœur critique, la préemption est immédiate.
3. **Top-half (ISR)** : le noyau entre dans le gestionnaire du pilote, acquitte l'interruption, masque éventuellement le vecteur, et planifie un softirq `NET_RX`. Le top-half doit rester court ; il ne traite pas tout le paquet.
4. **Softirq `NET_RX`** : il s'exécute au retour d'IRQ sur le même cœur, ou plus tard sur `ksoftirqd/N` si la charge est trop forte. Il parcourt les descripteurs, construit les `sk_buff`, fait remonter le paquet dans la pile (TCP/IP, socket).
5. **Réveil de la tâche** : la pile appelle `wake_up_process` sur le thread qui attend la socket. L'ordonnanceur le rend runnable et choisit le cœur cible (celui de son affinité, ou un autre selon la charge et l'éveil). Si le thread cible est sur un autre cœur, une **IPI de reschedule** prévient ce cœur.
6. **Context switch et reprise** : le thread reprend à la sortie du noyau ; son état utilisateur, ses caches et son TLB ont été perturbés par le code noyau et par l'attente. Le premier accès de la boucle de trading peut manquer L1/L2 et le TLB.
7. **Coût cumulé** : la latence de bout en bout inclut la chaîne ISR → softirq → wake-up → IPI → ordonnanceur → context switch → cache froid. C'est rarement un seul chiffre ; sur un serveur chargé, cette chaîne peut facilement dépasser plusieurs microsecondes, et sa queue dépend des IRQ concurrentes et des kthreads.

Le **polling** court-circuite les étapes 2 à 5 : le thread lit directement les complétions dans l'anneau DMA fourni par le pilote, sans IRQ ni réveil. En échange, il consomme 100 % d'un cœur et exige que la NIC/pilote supporte le mode (AF_XDP, DPDK, `SO_BUSY_POLL` selon le cas). Le choix n'est pas idéologique : sur un flux critique à forte fréquence, le polling supprime une queue entière ; sur un flux rare, il gaspille un cœur. Mesurez la latence de bout en bout et le coût opérationnel des deux modèles.

**Erreur fréquente** : isoler un cœur avec `isolcpus` puis croire que rien ne l'interrompt. `isolcpus` ne déplace ni les IRQ, ni les timers, ni les kthreads, ni les callbacks RCU, et les IPI de TLB shootdown arrivent quand même. Autre erreur : mesurer le code utilisateur seul et attribuer au code une latence qui vient en réalité d'une IRQ réseau mal routée ou d'un kworker. **Lien HFT** : un cœur critique doit être épinglé, isolé, sans IRQ, sans kthread et sur un thread qui poll ou qui est réveillé par un chemin maîtrisé ; chaque élément retiré réduit la queue.

## 6.2 Ordonnancement Linux en bref

Linux utilise **CFS/EEVDF** pour les tâches normales (`SCHED_OTHER`), un ordonnanceur équitable qui vise la répartition du CPU. Il existe des classes temps réel POSIX (`SCHED_FIFO`, `SCHED_RR`) et `SCHED_DEADLINE` (budget de temps d'exécution par période). Points clés :

- **Priorités** : `nice` (-20..19) pour `SCHED_OTHER` ; priorités 1..99 pour `SCHED_FIFO`/`SCHED_RR` ; `SCHED_DEADLINE` ignore la priorité (`sched_priority` doit valoir `0`) et se règle avec `sched_runtime`/`sched_deadline`/`sched_period`.
- **Préemption** : un thread `SCHED_FIFO` de priorité plus haute préempte les tâches normales. Un `SCHED_FIFO` peut affamer le système s'il ne dort jamais ; un thread `SCHED_FIFO` qui appelle `sched_yield` ne cède qu'à une priorité égale ou supérieure.
- **Migration** : le scheduler peut déplacer un thread sur un autre cœur pour équilibrer la charge, sauf si son affinité le restreint.
- **Wake-up latency** : un thread qui dort est réveillé par une IRQ ou un timer ; le réveil peut être placé sur un autre CPU, avec un coût de migration et de cache. Un thread qui **poll** (busy-wait) élimine le coût de réveil mais consomme un cœur.
- **Tick** : le timer tick (`CONFIG_NO_HZ_IDLE`/`FULL`) génère des interruptions périodiques ; `nohz_full` les supprime sur les cœurs isolés dédiés à un seul thread.
- **RCU** : les callbacks RCU et `rcuog`/`rcuc` peuvent s'exécuter sur les cœurs ; `rcu_nocbs` et `rcu_nocb_poll` déportent les callbacks. `rcu_normal_after_boot` réduit les synchronisations coûteuses après le démarrage ; un noyau `CONFIG_PREEMPT_RT` (PREEMPT_RT) ou `PREEMPT_DYNAMIC` influence la préemption et le déterminisme.

Le détail de l'ordonnanceur explique les comportements observables. Sous CFS/EEVDF, chaque tâche a une part de CPU proportionnelle à son poids (`nice`), et l'ordonnanceur choisit la tâche dont l'échéance virtuelle est la plus proche ; un thread qui vient d'être réveillé peut préempter le thread courant si son échéance est plus avantageuse, même sur un cœur chargé. Un thread `SCHED_OTHER` épinglé sur un cœur partagé peut donc être interrompu à tout moment par un réveil de tâche, une IRQ ou un kthread : son temps d'exécution est correct en moyenne mais sa latence par événement n'est pas bornée. Les classes temps réel sont ordonnées strictement : un `SCHED_FIFO` de priorité 80 s'exécute avant un `SCHED_OTHER` et avant un `SCHED_FIFO` de priorité 50 ; il reste sur le CPU jusqu'à ce qu'il bloque, appelle `sched_yield` ou soit préempté par une priorité supérieure. Le noyau limite toutefois le temps réel par défaut via `sched_rt_runtime_us` et `sched_rt_period_us` (souvent 950 ms sur 1 s) pour éviter de geler la machine : si vous dépassez ce budget, le thread est throttlé pendant le reste de la période, ce qui produit une pause périodique exactement là où vous ne l'attendiez pas. Surveillez `/proc/sys/kernel/sched_rt_runtime_us` et les statistiques `sched_rt` dans `/proc/sched_debug` ou `perf sched`. Un thread `SCHED_FIFO` qui ne dort jamais et consomme 100 % d'un cœur peut donc être throttlé même s'il est seul sur ce cœur, sauf si le budget temps réel a été désactivé (`sched_rt_runtime_us=-1`) ; cette désactivation supprime la protection contre un thread temps réel qui boucle et doit être réservée à un système où un watchdog externe et un mécanisme de sortie sûr existent. Enfin, le coût d'un réveil dépend du cœur qui exécute le réveil et du cœur cible : le réveilleur envoie une IPI de réveil, le thread cible est placé dans la runqueue, et le temps entre l'événement et la reprise du thread inclut la latence de l'IPI, la décision de l'ordonnanceur et le changement de contexte. C'est cette chaîne que le polling supprime.

**Modèles HFT typiques** :

1. **Busy-poll thread épinglé** en `SCHED_FIFO` (souvent priorité ~50-80) sur un cœur isolé, qui poll la NIC ou une file sans dormir. Il ne reçoit pas le tick avec `nohz_full` ; aucune autre tâche ne doit tourner sur ce cœur. C'est le plus déterministe mais coûte un cœur par thread et brûle de l'énergie.
2. **Réveil par IRQ** : le thread dort et est réveillé par l'arrivée d'un paquet. Latence de réveil plus élevée et variable ; acceptable pour certains usages, pas pour le tick-to-trade le plus critique.
3. **Thread temps réel + `SCHED_DEADLINE`** : utile pour des tâches périodiques avec budget ; à réserver aux cas où une analyse de WCET existe. Attention : `SCHED_DEADLINE` n'est pas un « temps réel dur » au sens d'un microcontrôleur ; le noyau Linux standard n'offre pas de garanties de latence d'interruption absolues.
4. **Hybride** : I/O et logique non critique sur des cœurs partagés, chemin critique sur cœurs isolés ; transmission de données par anneaux sans verrou.

**Règles pratiques** :

- Un cœur isolé = un thread critique. Ne pas y mettre deux threads qui se disputent le CPU.
- Éviter les appels bloquants, les verrous, les allocations, les `print` et les exceptions sur le cœur critique.
- Pour un thread `SCHED_FIFO` qui poll, prévoir un mécanisme de sortie sûr (watchdog externe, signal de terminaison) : un blocage dans une boucle temps réel peut geler un cœur.
- `SCHED_FIFO` sans `mlock` : un défaut de page ou un swap peut bloquer le thread temps réel.

## 6.3 Isolation : `isolcpus`, `nohz_full`, `rcu_nocbs`

L'isolation se configure typiquement via les paramètres de ligne de commande du noyau (GRUB) et, à chaud, via affinité/cgroups.

- **`isolcpus=2-7`** : retire les CPU listés de l'ordonnanceur général ; les tâches normales ne sont pas placées dessus automatiquement. Vous devez explicitement épingler les threads critiques avec `taskset`/`sched_setaffinity`. Les IRQ ne sont pas automatiquement déplacées ! `isolcpus` seul n'isole ni les IRQ, ni les timers, ni certains kthreads.
- **`nohz_full=2-7`** : sur ces CPU, le tick est arrêté quand un seul thread exécutable tourne (adaptatif), réduisant les interruptions de timer. Nécessite souvent `rcu_nocbs` et une configuration cohérente ; sur certains noyaux, le tick reste actif à cause de tâches périodiques ou de charges mixtes.
- **`rcu_nocbs=2-7`** : déplace les callbacks RCU hors des cœurs listés vers des `rcuop`/`rcuoc` kthreads. Pour un cœur `nohz_full`, les callbacks doivent être déportés pour éviter des réveils.
- **`nohz_full` et `isolcpus` peuvent être synchronisés** : depuis Linux 5.x, `nohz_full` implique une forme d'isolation pour les CPU listés (le noyau exclut les CPU `nohz_full` de l'ordonnanceur général), mais vérifiez la documentation de votre noyau et votre configuration. `isolcpus=domain,managed_irq,...` permet des réglages plus fins (garder les IRQ gérées hors des CPU isolés) ; les noms exacts varient selon la version du noyau.
- **`irqaffinity=0-1`** : oriente les IRQ par défaut et les kthreads non affinités vers les cœurs non isolés.
- **`default_boot_cpu`/`skew_tick`** : rarement nécessaires, à documenter si utilisés.
- **`intel_idle.max_cstate`/`processor.max_cstate`** et C-states : désactiver les C-states profonds (C6) sur les cœurs critiques évite le temps de réveil après un blocage ; en busy-poll, le cœur reste actif (C0/C1). Attention à la consommation et à la chaleur.
- **`intel_pstate=disable`** ou governor `performance` : fréquence stable, pas de rampe. Voir Module 7.

Le fonctionnement de `nohz_full` vaut la peine d'être précisé, car beaucoup de configurations l'activent sans obtenir le silence attendu. Sur un cœur `nohz_full`, le noyau arrête le tick périodique lorsqu'il n'y a qu'une seule tâche exécutable et qu'elle est en espace utilisateur ; si une deuxième tâche devient exécutable, le tick est réactivé pour gérer l'ordonnancement. Tout kthread qui s'exécute sur ce cœur, toute IRQ qui y est routée et tout callback RCU qui y est traité réveillent le noyau et rouvrent la porte à des interruptions périodiques. C'est pourquoi ces paramètres forment un ensemble : `nohz_full` sans `rcu_nocbs` laisse des callbacks RCU réveiller le cœur, et `nohz_full` avec une IRQ mal routée laisse le tick se réactiver en continu. Vérifiez l'état effectif dans `/sys/devices/system/cpu/nohz_full`, les en-têtes de `/proc/interrupts` par CPU, les compteurs `timer` par CPU dans `/proc/interrupts`, et les tâches présentes sur le cœur avec `ps -eo pid,psr,cls,comm`. Sous Linux, `isolcpus` et `nohz_full` peuvent se recouvrir mais ne sont pas synonymes : `isolcpus` influence le placement des tâches, `nohz_full` le comportement du tick, et `rcu_nocbs` le traitement des callbacks. Les noms et combinaisons exacts évoluent selon les versions du noyau ; lisez la documentation de la version déployée et validez par la mesure plutôt que par la présence d'une option dans `/proc/cmdline`.

Exemple de configuration (à adapter, ne pas copier aveuglément en production) :

```text
GRUB_CMDLINE_LINUX="... isolcpus=2-7 nohz_full=2-7 rcu_nocbs=2-7 irqaffinity=0-1 \
  processor.max_cstate=1 intel_idle.max_cstate=1 intel_pstate=disable"
```

Vérifiez ensuite :

```bash
cat /proc/cmdline
cat /sys/devices/system/cpu/isolated
cat /sys/devices/system/cpu/nohz_full
ps -eo pid,psr,cls,rtprio,comm | grep -E 'rcu|migration|watchdog'
```

**Lecture pas à pas de la configuration d'isolation.**

- La ligne `GRUB_CMDLINE_LINUX="..."` s'édite dans `/etc/default/grub` (ou l'équivalent de votre distribution), puis on régénère la configuration du chargeur (`update-grub` ou `grub2-mkconfig`) et on redémarre. Ne recopiez pas les valeurs : adaptez la plage aux numéros de vos cœurs critiques, en laissant au moins un ou deux cœurs non isolés pour le noyau, les IRQ et vos outils d'administration.
- `isolcpus=2-7` : indique au noyau de ne pas placer automatiquement les tâches normales sur les CPU 2 à 7. Les threads critiques doivent malgré tout être **épinglés explicitement** (`taskset`, `sched_setaffinity`, `cpuset`), sinon ils peuvent rester sur les CPU 0-1 ; `isolcpus` ne force pas un thread à aller sur un cœur isolé.
- `nohz_full=2-7` : demande d'arrêter le tick périodique sur ces CPU lorsqu'une seule tâche utilisateur exécutable y tourne. Si un kthread, une IRQ ou une seconde tâche apparaît, le tick peut se réactiver : vérifiez que rien ne tourne sur ces cœurs.
- `rcu_nocbs=2-7` : déporte les callbacks RCU de ces CPU vers des threads `rcuop/N` ou `rcuog/N` qui tournent ailleurs. Sans cela, un callback RCU peut réveiller un cœur isolé et interrompre votre boucle.
- `irqaffinity=0-1` : oriente les IRQ et les threads noyau non affinités par défaut vers les CPU 0-1. Les IRQ déjà configurées par udev/irqbalance peuvent néanmoins rester sur d'autres cœurs : vérifiez `/proc/irq/*/smp_affinity_list` et `/proc/interrupts`.
- `processor.max_cstate=1 intel_idle.max_cstate=1` : limite les C-states profonds (voir Module 7) pour éviter un temps de réveil long après une période d'inactivité ; en busy-poll, le cœur reste surtout en C0/C1. `intel_pstate=disable` et les autres réglages de fréquence sont traités au Module 7.
- `cat /proc/cmdline` confirme que les paramètres sont bien arrivés au noyau (une faute de frappe ou une ligne non régénérée ne produit aucun message). `cat /sys/devices/system/cpu/isolated` et `nohz_full` montrent les plages effectivement reconnues. `ps -eo pid,psr,cls,rtprio,comm | grep -E 'rcu|migration|watchdog'` liste les kthreads concernés, leur CPU (`psr`) et leur classe ; `ps -eo pid,psr,comm` sans filtre montre **tous** les threads et permet de vérifier qu'aucun `kworker` ou `ksoftirqd` ne s'exécute sur le cœur critique. Un `psr` égal à votre cœur isolé après le démarrage est un signal d'alerte à investiguer.

**`TUNED` et `tuned-adm`** : Ubuntu/RHEL disposent de profils (`latency-performance`, `realtime`, `network-latency`) qui ajustent governor, THP, `vm.swappiness`, `sched_*`, IRQ, C-states. Ils offrent une base, mais un profil générique ne remplace pas une configuration testée pour votre NIC/CPU/BIOS. Inspectez ce que fait le profil (`tuned-adm profile_info`, fichiers `/usr/lib/tuned/...`) et mesurez.

**Cgroups** : `cpuset.cpus`/`cpuset.mems` réservent des cœurs/nœuds à un service ; `cpu.max` limite la bande passante CPU. Pour du temps réel, `cpuset` et affinité sont plus importants que `cpu.weight` (CFS). Un `SCHED_FIFO` dans un cgroup avec `cpu.max` peut être throttlé, ce qui est indésirable : ne limitez pas le cgroup critique en CPU.

**Watchdogs et NMI** : `nmi_watchdog=0` (ou désactivation via sysctl si supportée) supprime les NMI périodiques de surveillance, au prix de la perte de détection de certains blocages ; `hung_task` et `watchdog` peuvent être réglés, mais ne désactivez pas toute surveillance sur un système de production sans plan de reprise.

## 6.4 Interruptions réseau et routage IRQ

Pour qu'une NIC réveille ou alimente un thread sur le cœur isolé, plusieurs options :

- **Polling pur** (`io_uring` avec `IORING_SETUP_SQPOLL`, `SO_BUSY_POLL`, `AF_XDP` en mode zéro-copie et polling) : le thread lit les complétions sans IRQ. `SO_BUSY_POLL` demande à la pile réseau de poller la NIC pendant un temps donné après un paquet ; il faut régler `sysctl net.core.busy_poll` et `busy_read`, et que le pilote supporte `ndo_busy_poll`. Coût CPU, gain de latence.
- **IRQ dédiée + thread RT** : l'IRQ de la NIC arrive sur un cœur (souvent différent), le noyau traite et réveille le thread. Latence de réveil plus élevée, mais le cœur critique n'est pas dérangé par l'IRQ si l'affinité est bien choisie.
- **RPS/RFS/XPS** : répartition des flux/réceptions réseau sur les CPU. Pour un flux critique unique, on peut forcer la réception sur un CPU via `ethtool -N`/`-X` ou les affinités IRQ, mais attention à la synchronisation avec le thread. `irqbalance` peut défaire vos réglages : désactivez-le ou configurez une politique stable.
- **`SO_INCOMING_CPU`/`SO_REUSEPORT`** : pour les serveurs réseau multi-flux, orienter les connexions vers le cœur qui traite le flux (BPF, `SO_ATTACH_REUSEPORT_CBPF`, etc.). Pour un flux unique, le gain vient surtout du polling et de l'affinité.

Vérifiez :

```bash
cat /proc/interrupts | head -30
for i in /sys/bus/pci/devices/*/msi_irq; do ...
ls /proc/irq/*/smp_affinity_list
cat /proc/softirqs
watch -n1 'cat /proc/interrupts | grep -E "eth|nvme|virtio"'
```

Outils : `ethtool -l/-c/-k <if>`, `ethtool -x <if>` (XPS/RSS), `ethtool -N <if>` (filters), `cat /sys/class/net/<if>/queues/*/rps_cpus`. Le nom exact des interruptions dépend du pilote (MSI-X, `mlx5_comp*`, `eth*-TxRx-*`).

Le chemin d'une réception réseau illustre pourquoi le réglage des IRQ est un compromis. Le paquet arrive dans le FIFO de la NIC, le moteur DMA l'écrit dans un buffer de réception, puis la NIC lève une interruption MSI-X sur le vecteur configuré ; le numéro de vecteur détermine le cœur qui exécute le gestionnaire. Le pilote entre dans son gestionnaire, masque éventuellement l'interruption, planifie un softirq `NET_RX` et retourne ; le softirq est exécuté plus tard, sur le même cœur ou sur un `ksoftirqd`, il parcourt les descripteurs, construit une `sk_buff`, la remonte dans la pile et réveille le socket ou le thread applicatif. Chaque étape ajoute de la latence et peut être déportée ou coalescée. Les paramètres de coalescence (`ethtool -c`) regroupent plusieurs paquets par interruption pour économiser du CPU : c'est excellent pour le débit, néfaste pour la latence du premier paquet d'une rafale. Avec `SO_BUSY_POLL`, le thread qui attend des données fait lui-même du polling dans le pilote pendant un budget de temps, ce qui court-circuite une partie de la chaîne mais consomme du CPU et nécessite le support `ndo_busy_poll` du pilote. Avec `io_uring` en mode `SQPOLL`, un thread noyau poll les soumissions et les complétions ; le coût est déplacé vers ce thread et la configuration devient plus complexe. Avec le kernel bypass (AF_XDP zéro-copie, DPDK, Onload), le paquet est traité directement dans l'espace utilisateur à partir d'anneaux DMA, sans passage par la pile noyau ni réveil de socket ; en échange, l'application doit gérer la configuration de la NIC, les files, les descripteurs et la mémoire, et le support dépend du matériel et des pilotes. Le choix entre IRQ classique, busy polling et bypass se fait par la mesure de la latence de bout en bout et du coût opérationnel, pas par principe.

**IRQ et TLB shootdowns** : les IPI de shootdown arrivent sur les cœurs qui ont le mm actif, même isolés. Minimisez les changements de mapping, les `munmap`, les fork, les `mprotect`. Pour un processus mono-thread sur un cœur isolé, évitez de partager son mm avec des threads qui modifient les mappings.

**`irqbalance` et pinning** : si vous isolez des cœurs, retirez-les de `IRQBALANCE_BANNED_CPUS` ou désactivez `irqbalance` et appliquez votre propre mapping. Vérifiez la cohérence après redémarrage (systemd units, scripts d'init) et après toute mise à jour du noyau.

## 6.5 Mesurer les perturbations

`cyclictest` est l'outil de référence pour la latence d'un thread temps réel :

```bash
sudo cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 30
  # -p priorité SCHED_FIFO, -a cpu, -i intervalle µs, -m mlock, -n clock_nanosleep, -D durée
```

**Lecture pas à pas de `cyclictest`.** `-t 1` crée un thread de mesure ; `-p 80` le met en `SCHED_FIFO` priorité 80 (le thread doit avoir la permission de l'utiliser, d'où `sudo` ou `CAP_SYS_NICE`) ; `-a 4` l'épingle sur le CPU 4 ; `-i 1000` demande un réveil toutes les 1 000 µs (1 ms) ; `-m` verrouille la mémoire du thread pour éviter les défauts de page pendant la mesure ; `-n` utilise `clock_nanosleep` (minuteur relatif) plutôt que `nanosleep` ; `-D 30` limite la durée à 30 secondes. Chaque itération note l'heure de réveil attendue et l'heure réelle ; l'écart positif est la latence de réveil. Ajoutez `-h 400` (histogramme jusqu'à 400 µs selon la version) pour voir la distribution et pas seulement le maximum, et `-q` pour une sortie synthétique. Comparez toujours **les mêmes options** et le même cœur : changer `-i`, `-p` ou `-n` change la mesure. Sur une VM, `-p` peut être refusé ou inefficace et l'hyperviseur ajoute du steal time ; les chiffres ne sont pas ceux d'un serveur dédié.

Il mesure l'écart entre le réveil attendu et le réveil réel. Sur un système mal isolé, les pics peuvent atteindre des centaines de µs ; sur un cœur bien isolé et sans IRQ, ils descendent à quelques µs, voire moins selon matériel.

Une ligne de sortie typique de `cyclictest` ressemble à `T: 0 (12345) P:80 I:1000 C:30000 Min: 2 Act: 3 Avg: 3 Max: 87`. `Min` est le meilleur écart, `Avg` la moyenne, `Max` le pire cas sur 30 000 cycles d'un intervalle de 1 ms. Le maximum est la métrique la plus parlante pour un système temps réel, mais un maximum isolé peut venir d'un événement ponctuel ; regardez aussi la distribution en activant l'histogramme (`-h` ou `-H` selon la version) et le nombre de cycles au-delà d'un seuil. Un `Max` de quelques dizaines de µs sur une machine bien réglée vient souvent d'un timer, d'une IRQ ou d'une migration ; un `Max` de plusieurs millisecondes indique un événement plus grave : SMI, compaction, réveil de kthread, hyperviseur ou throttling. Attention : `cyclictest` mesure la latence de réveil d'un thread qui dort, pas la latence d'un thread qui poll, et il utilise sa propre horloge et son propre motif ; comparez toujours les mêmes options (`-m`, `-n`, nombre de threads, priorité) et le même cœur. Pour un thread qui poll, la latence pertinente est plutôt mesurée par des horodatages dans la boucle de travail et par des compteurs système, car le réveil n'existe pas. Enfin, un `Max` stable sur plusieurs heures est plus informatif qu'un pic unique sur 30 secondes : un système peut sembler bon à froid et dégrader après 20 minutes de charge si la température ou la limite de puissance réduit la fréquence.

`ftrace`/`trace-cmd` permettent de voir précisément ce qui se passe :

```bash
sudo trace-cmd record -e sched_switch -e sched_wakeup -e irq_handler_entry -e irq_handler_exit \
  -e softirq_entry -e timer_start -e timer_expire_entry -e hrtimer_expire_entry -- sleep 10
sudo trace-cmd report | head -100
```

**Lecture pas à pas de `trace-cmd`.** `trace-cmd record` attache des tracepoints ftrace pendant la durée de la commande qui suit (`-- sleep 10` ici, ou `cyclictest` dans le TP). `-e sched_switch` enregistre chaque changement de thread sur chaque cœur ; `-e sched_wakeup` l'instant où une tâche est rendue runnable ; `-e irq_handler_entry`/`irq_handler_exit` encadrent les gestionnaires d'interruption ; `-e softirq_entry`/`softirq_exit` les softirqs ; `-e timer_*`/`hrtimer_*` les minuteurs. Le fichier produit est lisible par `trace-cmd report`, qui affiche une chronologie par CPU (`CPU:...`) avec les timestamps. Pour trouver la cause d'un pic, cherchez dans `report` les lignes `irq_handler_entry`/`softirq_entry` ou `sched_switch` qui encadrent votre événement : un `irq` de NIC ou un `kworker` sur le bon CPU est une preuve directe. Attention au volume : tracer dix événements sur 10 secondes produit beaucoup de données et peut lui-même ajouter du surcoût ; ciblez les événements et la durée, et ne tracez pas la production en continu. Vérifiez que les tracepoints existent (`/sys/kernel/debug/tracing/events/`) et que `trace-cmd` a les droits (`sudo`, accès à `tracefs`). `perf sched timehist` donne une vue agrégée sans écrire un énorme fichier ; `bpftrace` permet un filtre ciblé côté noyau.

Alternatives : `perf sched latency` (statistiques de latence d'ordonnancement), `perf sched timehist`, `perf trace`, `bpftrace` (tracing eBPF) pour des événements ciblés. Les tracepoints disponibles varient selon le noyau (`/sys/kernel/debug/tracing/events/`).

Indicateurs système :

- `/proc/interrupts`, `/proc/softirqs` : déportés ou non sur le cœur isolé.
- `/proc/stat` : `steal` (virtualisation), `guest`, `iowait`.
- `/sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq`, `scaling_governor`.
- `/sys/devices/system/cpu/cpu*/thermal_throttle/*` : throttling thermique.
- `/proc/pressure/cpu`, `/proc/pressure/memory` (PSI) : pression globale.
- `dmesg | grep -i -E 'mce|thermal|throttl|nmi'` : événements matériels.

## 6.6 TP 5 : Isoler un cœur et mesurer le bruit

**Objectif** : configurer un cœur isolé (dans une VM ou sur une machine de test), épingler un thread temps réel et mesurer la latence résiduelle avec `cyclictest`, puis identifier les sources de bruit.

**Attention** : sur une VM ou un serveur partagé, l'isolation est limitée par l'hyperviseur ; les résultats ne sont pas ceux d'une machine dédiée. Sur une machine physique, les modifications GRUB nécessitent un redémarrage, faites-le sur un système de test, pas sur votre poste de travail principal sans sauvegarde de la configuration.

**But des étapes.** L'étape 1 établit la **baseline sans isolation** : relevez la distribution complète (pas seulement max) et les sources actives (IRQ, kthreads, governor, C-states). Sans cette référence, impossible de savoir ce que l'isolation a changé. L'étape 2 configure l'isolation et vérifie que les paramètres sont réellement actifs après redémarrage ; une option mal orthographiée ou non régénérée donne l'illusion d'une isolation inexistante. L'étape 3 répète exactement la même mesure sur le cœur isolé et compare à la baseline. L'étape 4 corrèle les pics restants avec `trace-cmd` pour identifier l'événement (IRQ, timer, kthread, migration) plutôt que de deviner. L'étape 5 compare thread réveillé et busy-poll : mesurez la latence **et** la consommation CPU, car le polling n'est pas gratuit.

**Étape 1 : État initial.** Sans isolation, lancez :

```bash
sudo cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 30
```

Notez min/avg/max et le nombre de pics > 100 µs. Relevez `cat /proc/cmdline`, le governor, C-states, `irqbalance`.

**Étape 2 : Isolation.** Ajoutez à la ligne de commande du noyau (exemple avec cœurs 2-7 isolés, à adapter) :

```text
isolcpus=2-7 nohz_full=2-7 rcu_nocbs=2-7 irqaffinity=0-1 processor.max_cstate=1 intel_idle.max_cstate=1
```

Redémarrez, vérifiez :

```bash
cat /proc/cmdline
cat /sys/devices/system/cpu/isolated
cat /sys/devices/system/cpu/nohz_full
cat /proc/interrupts
```

**Étape 3 : Mesure.** Relancez `cyclictest` sur un cœur isolé (par exemple CPU 4) avec `SCHED_FIFO`, mlock et un thread. Relevez les distributions. Regardez si des IRQ ou des kthreads apparaissent encore sur le cœur : `ps -eo pid,psr,cls,rtprio,comm | awk '$2==4'`, `cat /proc/interrupts` filtré sur CPU 4.

**Étape 4 : Identifier un pic.** Si un pic important apparaît, utilisez `trace-cmd` ou `perf sched` pour voir l'événement :

```bash
sudo trace-cmd record -e sched_switch -e sched_wakeup -e irq_handler_entry \
  -e irq_handler_exit -e softirq_entry -e softirq_exit -- cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 10
sudo trace-cmd report | grep -B5 -A5 'IRQ'
```

**Étape 5 : Comparaison.** Comparez trois scénarios : (a) sans isolation, (b) isolation sans polling (thread réveillé), (c) busy-poll sur cœur isolé (boucle qui lit un compteur/TSC). Expliquez les différences de min/avg/max et de consommation CPU.

**Critères de réussite** : vous avez réduit la latence maximale et le nombre de pics, identifié au moins une source de bruit (IRQ, kthread, timer, migration, hyperviseur), et savez expliquer pourquoi un busy-poll améliore la régularité au prix du CPU.

### Programme complet prêt à copier

Ce programme épingle un thread sur un cœur, exécute une charge CPU pure et détecte les trous de planification (temps entre deux observations supérieur à 100 µs). Il ne remplace pas `cyclictest`, mais il montre le bruit résiduel avec un binaire que vous maîtrisez.

```c
#define _GNU_SOURCE
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static uint64_t now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

int main(int argc, char **argv) {
    int cpu = argc > 1 ? atoi(argv[1]) : 2;
    double seconds = argc > 2 ? atof(argv[2]) : 10.0;
    cpu_set_t set;
    CPU_ZERO(&set);
    CPU_SET(cpu, &set);
    if (sched_setaffinity(0, sizeof(set), &set) != 0) {
        perror("sched_setaffinity");
        return 1;
    }
    uint64_t end = now_ns() + (uint64_t)(seconds * 1e9);
    uint64_t prev = now_ns(), max_gap = 0, spikes = 0, loops = 0;
    volatile uint64_t x = 1;
    while (now_ns() < end) {
        for (int i = 0; i < 10000; i++)
            x = x * 6364136223846793005ULL + 1;
        uint64_t t = now_ns();
        uint64_t gap = t - prev;
        if (gap > max_gap) max_gap = gap;
        if (gap > 100000ULL) spikes++;
        prev = t;
        loops++;
    }
    printf("cpu=%d boucles=%llu max_gap=%.1f us gaps>100us=%llu\n",
           cpu, (unsigned long long)loops, (double)max_gap / 1000.0,
           (unsigned long long)spikes);
    return 0;
}
```

Compilez et lancez :

```bash
gcc -O2 -Wall -Wextra -o /tmp/irq_bench /tmp/irq_bench.c
taskset -c 2 /tmp/irq_bench 2 10
sudo chrt -f 80 taskset -c 2 /tmp/irq_bench 2 10
perf stat -e context-switches,cpu-migrations,page-faults,cycles,instructions \
  taskset -c 2 /tmp/irq_bench 2 10
ps -eo pid,psr,cls,rtprio,comm | awk '$2==2'
grep -E '^[[:space:]]*[0-9]+:' /proc/interrupts | head
```

Comparez les trois scénarios du TP : sans isolation, avec cœur isolé, puis en temps réel (`chrt -f`). Un pic est visible si `max_gap` dépasse nettement la médiane ou si `gaps>100us` est non nul. Corrélez ensuite les horodatages avec `trace-cmd` ou `perf sched` pour trouver la source.

### Lecture pas à pas du programme et des scénarios

**Le programme `irq_bench.c`.**

- `sched_setaffinity(0, sizeof(set), &set)` : épingle le thread appelant (PID 0 = soi) sur le CPU passé en argument. Sans cela, le résultat mélange plusieurs cœurs et les migrations ressemblent à des pics. Le CPU 2 doit exister et être autorisé par votre cgroup cpuset.
- `now_ns()` avec `CLOCK_MONOTONIC` : mesure des intervalles en nanosecondes. La boucle appelle `now_ns()` toutes les 10 000 itérations ; elle mesure donc le temps écoulé par paquet de travail, pas la latence d'un événement externe. Un pic de `gap` signifie que le thread n'a pas été planifié ou que le travail a été ralenti par une interruption ou un changement de fréquence.
- La boucle interne `x = x * ... + 1` sur une variable `volatile` : crée une charge CPU dépendante que le compilateur ne peut pas supprimer. La chaîne de dépendance garantit que le temps par itération n'est pas réduit à presque rien par le parallélisme ; c'est un témoin de fréquence et de disponibilité du cœur.
- `max_gap` et `spikes` : `max_gap` est le pire intervalle observé ; `spikes` compte les intervalles > 100 µs. Un `max_gap` isolé peut venir d'un événement ponctuel (démarrage, migration initiale, IRQ rare) ; un grand nombre de `spikes` indique un bruit systématique. Publiez les deux et comparez plusieurs runs.
- `printf("cpu=%d boucles=... max_gap=... us gaps>100us=...")` : `boucles` compte les paquets de 10 000 itérations ; un débit qui s'effondre peut signaler un throttling ou une contention. Le programme ne remplace pas `cyclictest` pour la latence de réveil (il ne dort pas), mais il révèle les trous de planification sur un thread actif.

**Lire les commandes.**

- `taskset -c 2 /tmp/irq_bench 2 10` : exécute le binaire sur le CPU 2 pendant 10 secondes, **sans** priorité temps réel. C'est le scénario de référence : il peut être préempté par des tâches `SCHED_OTHER` et par les IRQ.
- `sudo chrt -f 80 taskset -c 2 /tmp/irq_bench 2 10` : lance le processus en `SCHED_FIFO` priorité 80. Le CPU 2 n'est plus partagé avec les tâches normales, mais les IRQ, timers, kthreads et IPI continuent de l'interrompre : c'est ce qui distingue l'ordonnancement de l'isolation. Un thread `SCHED_FIFO` qui boucle 100 % peut être throttlé par `sched_rt_runtime_us` (Module 6.2) : vérifiez les paramètres si le débit chute périodiquement.
- `perf stat -e context-switches,cpu-migrations,page-faults,cycles,instructions ...` : sur un thread épinglé et sans allocation, `cpu-migrations` doit être nul, `context-switches` quasi nul en `SCHED_FIFO` (hors interruptions), `page-faults` nul après le démarrage. Des page-faults pendant la boucle signalent que le binaire ou la pile touche des pages neuves ; des context-switches en mode `chrt` signalent une préemption ou un événement noyau.
- `ps -eo pid,psr,cls,rtprio,comm | awk '$2==2'` : liste tous les processus et threads dont le CPU courant (`psr`) est 2. Un `kworker`, `ksoftirqd` ou `rcu*` dans cette liste pendant la mesure est un candidat direct pour expliquer un pic ; notez que `psr` est un instantané, pas une trace.
- `grep -E '^[[:space:]]*[0-9]+:' /proc/interrupts | head` : affiche les compteurs d'IRQ par CPU ; les en-têtes de colonnes donnent les numéros de CPU. Comparez les compteurs avant/après sur votre cœur pour voir si des IRQ y sont arrivées. Une IRQ dont le compteur augmente sur le cœur isolé pendant la mesure doit être déplacée (`/proc/irq/<n>/smp_affinity_list`) ou le pilote configuré autrement.
- `trace-cmd record ... -- cyclictest ...` puis `trace-cmd report | grep -B5 -A5 'IRQ'` : cherche les événements d'IRQ autour des pics. `-B5 -A5` affiche cinq lignes de contexte avant et après ; corrélez les timestamps avec les pics de `cyclictest`. Si le pic n'a pas d'événement visible (SMI, hyperviseur, throttling), cherchez dans `dmesg`, la température et `turbostat` (Module 7).

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `cyclictest` ne démarre pas | Pas de droits temps réel (`RLIMIT_RTPRIO`), pas de `CAP_SYS_NICE` | Lancer en root sur machine de test ou donner la capability |
| Pics réguliers ~1 ms | Tick timer actif, `nohz_full` mal configuré | Vérifier `nohz_full`, `rcu_nocbs`, tâches sur le cœur |
| Pics liés aux IRQ | Affinité IRQ sur le cœur isolé | Router les IRQ vers CPU non isolés, désactiver `irqbalance` ou le configurer |
| Pas de gain après isolation | VM, CPU sisters SMT, kthreads, migrations | Désactiver SMT pour le cœur critique ou isoler les deux threads frères |
| `isolcpus` ignoré | Paramètre mal placé, noyau récent avec mode différent | Vérifier `/proc/cmdline`, version noyau, documentation |
| Latence variable malgré tout | Fréquence (turbo/rampe), thermique, hyperviseur, NUMA | Governor performance, C-states, monitoring thermique, voir Module 7 |

## 6.7 Vérifiez votre compréhension

1. Pourquoi `isolcpus` ne suffit-il pas à garantir un cœur silencieux ?
2. Quelle est la différence entre un thread temps réel réveillé et un thread qui poll ?
3. À quoi servent `nohz_full` et `rcu_nocbs`, et pourquoi vont-ils souvent ensemble ?
4. Pourquoi un TLB shootdown peut-il perturber un cœur isolé ?
5. Comment `SO_BUSY_POLL`/`io_uring` SQPOLL changent-ils le chemin d'interruption, et quels sont leurs coûts ?
6. Comment vérifier qu'aucune IRQ n'arrive sur votre cœur critique ?

**Éléments de réponse**

1. Parce que `isolcpus` ne retire que le placement automatique des tâches :
    - Les IRQ, timers, kthreads, RCU et IPI peuvent encore s'exécuter sur ces cœurs, et il faut une configuration complémentaire (affinité IRQ, `nohz_full`, `rcu_nocbs`, etc.).

2. Un thread réveillé dort jusqu'à une IRQ/timer, ce qui ajoute la latence de réveil, du scheduler et des caches froids :
    - Un thread qui poll reste actif, supprime ce coût mais consomme 100 % d'un cœur et nécessite une sortie sûre.

3. `nohz_full` arrête le tick sur les cœurs isolés pour éliminer les interruptions de timer :
    - `rcu_nocbs` déporte les callbacks RCU sur des kthreads dédiés pour que ces cœurs ne soient pas réveillés par RCU.

4. Parce qu'une invalidation de TLB est envoyée par IPI aux cœurs qui ont le mm actif, même isolés :
    - Elle survient lors de modifications de mappings (`munmap`, `mprotect`, `fork`, etc.).

5. Ils permettent à l'application de poller la NIC ou les files sans dépendre des IRQ, réduisant la latence de réveil et les interruptions :
    - Coûts : CPU brûlé, configuration matérielle/pilote, complexité, et un cœur par flux critique.

6. En regardant `/proc/interrupts` par CPU, `/proc/softirqs`, l'affinité des IRQ (`/proc/irq/*/smp_affinity_list`), et les threads présents sur le cœur (`ps -eo psr,cls,comm`), complété par du tracing.


> **À retenir**
> - **Un cœur, un thread critique** : `isolcpus`, affinité stricte, IRQ ailleurs, kthreads déportés.
> - **Busy-poll** pour la latence minimale ; **réveil** pour l'efficacité ; le choix se mesure.
> - **`nohz_full` + `rcu_nocbs` + `irqaffinity`** forment un ensemble cohérent ; ne croyez pas qu'un seul paramètre suffise.
> - **Mesurez le bruit résiduel** avec `cyclictest` et `ftrace` : l'isolation n'est jamais parfaite, surtout en VM.
<!-- DETAIL:FIN -->
