# Module 6 — Ordonnancement, isolation et interruptions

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

## 6.2 Ordonnancement Linux en bref

Linux utilise **CFS/EEVDF** pour les tâches normales (`SCHED_OTHER`), un ordonnanceur équitable qui vise la répartition du CPU. Il existe des classes temps réel POSIX (`SCHED_FIFO`, `SCHED_RR`) et `SCHED_DEADLINE` (budget de temps d'exécution par période). Points clés :

- **Priorités** : `nice` (-20..19) pour `SCHED_OTHER` ; priorités 1..99 pour `SCHED_FIFO`/`SCHED_RR`, 1..99 aussi pour `SCHED_DEADLINE` (avec `sched_runtime`/`sched_deadline`/`sched_period`).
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

Il mesure l'écart entre le réveil attendu et le réveil réel. Sur un système mal isolé, les pics peuvent atteindre des centaines de µs ; sur un cœur bien isolé et sans IRQ, ils descendent à quelques µs, voire moins selon matériel.

Une ligne de sortie typique de `cyclictest` ressemble à `T: 0 (12345) P:80 I:1000 C:30000 Min: 2 Act: 3 Avg: 3 Max: 87`. `Min` est le meilleur écart, `Avg` la moyenne, `Max` le pire cas sur 30 000 cycles d'un intervalle de 1 ms. Le maximum est la métrique la plus parlante pour un système temps réel, mais un maximum isolé peut venir d'un événement ponctuel ; regardez aussi la distribution en activant l'histogramme (`-h` ou `-H` selon la version) et le nombre de cycles au-delà d'un seuil. Un `Max` de quelques dizaines de µs sur une machine bien réglée vient souvent d'un timer, d'une IRQ ou d'une migration ; un `Max` de plusieurs millisecondes indique un événement plus grave : SMI, compaction, réveil de kthread, hyperviseur ou throttling. Attention : `cyclictest` mesure la latence de réveil d'un thread qui dort, pas la latence d'un thread qui poll, et il utilise sa propre horloge et son propre motif ; comparez toujours les mêmes options (`-m`, `-n`, nombre de threads, priorité) et le même cœur. Pour un thread qui poll, la latence pertinente est plutôt mesurée par des horodatages dans la boucle de travail et par des compteurs système, car le réveil n'existe pas. Enfin, un `Max` stable sur plusieurs heures est plus informatif qu'un pic unique sur 30 secondes : un système peut sembler bon à froid et dégrader après 20 minutes de charge si la température ou la limite de puissance réduit la fréquence.

`ftrace`/`trace-cmd` permettent de voir précisément ce qui se passe :

```bash
sudo trace-cmd record -e sched_switch -e sched_wakeup -e irq_handler_entry -e irq_handler_exit \
  -e softirq_entry -e timer_start -e timer_expire_entry -e hrtimer_expire_entry -- sleep 10
sudo trace-cmd report | head -100
```

Alternatives : `perf sched latency` (statistiques de latence d'ordonnancement), `perf sched timehist`, `perf trace`, `bpftrace` (tracing eBPF) pour des événements ciblés. Les tracepoints disponibles varient selon le noyau (`/sys/kernel/debug/tracing/events/`).

Indicateurs système :

- `/proc/interrupts`, `/proc/softirqs` : déportés ou non sur le cœur isolé.
- `/proc/stat` : `steal` (virtualisation), `guest`, `iowait`.
- `/sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq`, `scaling_governor`.
- `/sys/devices/system/cpu/cpu*/thermal_throttle/*` : throttling thermique.
- `/proc/pressure/cpu`, `/proc/pressure/memory` (PSI) : pression globale.
- `dmesg | grep -i -E 'mce|thermal|throttl|nmi'` : événements matériels.

## 6.6 TP 5 — Isoler un cœur et mesurer le bruit

**Objectif** : configurer un cœur isolé (dans une VM ou sur une machine de test), épingler un thread temps réel et mesurer la latence résiduelle avec `cyclictest`, puis identifier les sources de bruit.

**Attention** : sur une VM ou un serveur partagé, l'isolation est limitée par l'hyperviseur ; les résultats ne sont pas ceux d'une machine dédiée. Sur une machine physique, les modifications GRUB nécessitent un redémarrage — faites-le sur un système de test, pas sur votre poste de travail principal sans sauvegarde de la configuration.

**Étape 1 — État initial.** Sans isolation, lancez :

```bash
sudo cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 30
```

Notez min/avg/max et le nombre de pics > 100 µs. Relevez `cat /proc/cmdline`, le governor, C-states, `irqbalance`.

**Étape 2 — Isolation.** Ajoutez à la ligne de commande du noyau (exemple avec cœurs 2-7 isolés, à adapter) :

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

**Étape 3 — Mesure.** Relancez `cyclictest` sur un cœur isolé (par exemple CPU 4) avec `SCHED_FIFO`, mlock et un thread. Relevez les distributions. Regardez si des IRQ ou des kthreads apparaissent encore sur le cœur : `ps -eo pid,psr,cls,rtprio,comm | awk '$2==4'`, `cat /proc/interrupts` filtré sur CPU 4.

**Étape 4 — Identifier un pic.** Si un pic important apparaît, utilisez `trace-cmd` ou `perf sched` pour voir l'événement :

```bash
sudo trace-cmd record -e sched_switch -e sched_wakeup -e irq_handler_entry \
  -e irq_handler_exit -e softirq_entry -e softirq_exit -- cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 10
sudo trace-cmd report | grep -B5 -A5 'IRQ'
```

**Étape 5 — Comparaison.** Comparez trois scénarios : (a) sans isolation, (b) isolation sans polling (thread réveillé), (c) busy-poll sur cœur isolé (boucle qui lit un compteur/TSC). Expliquez les différences de min/avg/max et de consommation CPU.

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
