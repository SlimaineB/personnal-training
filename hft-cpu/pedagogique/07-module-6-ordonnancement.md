# Module 6 — Ordonnancement, isolation et interruptions

> [← Module 5](06-module-5-numa.md) · [Index](README.md) · [Module 7 →](08-module-7-frequence-bios.md)

## 📖 Leçon du jour

Ton thread critique ne court jamais seul. Même épinglé sur un cœur, il partage ce cœur avec l'ordonnanceur, les interruptions matérielles, les softirqs, les threads noyau et le tick du noyau. À la fin de ce chapitre, tu sauras **identifier** ce qui peut interrompre un thread, **choisir** un modèle d'exécution déterministe (thread épinglé, boucle de polling, temps réel), **isoler** un cœur avec `isolcpus`, `nohz_full` et `rcu_nocbs`, **router** les IRQ hors du chemin critique, puis **mesurer** le bruit résiduel avec `cyclictest` et `trace-cmd`.

**Durée** : 5 h · **Prérequis** : modules 2 à 5 · **TP associé** : TP 5.

---

## 🩺 L'analogie du prof : le chirurgien et la salle d'opération

Ton thread critique est un **chirurgien en pleine opération**. Tout ce qui entre dans la salle sans frapper ajoute du temps et de l'incertitude. Voici qui peut entrer, et le remède correspondant :

| Ce qui entre dans la salle | Traduction technique | Le remède |
|---|---|---|
| Le panneau « ne pas déranger » sur la porte | `isolcpus` | Écarte les visiteurs ordinaires (tâches `SCHED_OTHER`), mais **ne verrouille pas la porte** |
| Le téléphone qui sonne | IRQ matérielle (NIC, stockage, timer) | Routage des IRQ vers d'autres cœurs, polling |
| Le courrier livré plus tard | Softirq, `ksoftirqd` | Traitement sur un autre cœur ou polling |
| Le personnel d'entretien | `kworker`, `khugepaged`, `kcompactd`, migration | Déport ou cœur dédié sans ces threads |
| Le collègue qui déplace un meuble | IPI de TLB shootdown | Éviter `munmap`, `mprotect`, `fork` pendant la mesure |
| L'horloge qui sonne toutes les millisecondes | Tick de l'ordonnanceur | `nohz_full` |
| L'infirmier qui reste dans la pièce et surveille en continu | Busy-poll | Coûte 100 % d'un cœur, mais supprime le réveil |

Retiens la leçon de l'analogie : **le panneau sur la porte ne suffit pas**. Isoler un cœur, ce n'est pas un réglage magique, c'est un **faisceau de mesures cohérentes** : affinité stricte, IRQ ailleurs, tick arrêté, callbacks RCU déportés, aucun kthread, et une mesure honnête du bruit restant.

## 6.1 Ce qui peut interrompre un thread

Un thread en espace utilisateur croit souvent qu'il s'exécute en continu. En réalité, sur un cœur donné, il subit des interruptions matérielles (IRQ : réseau, stockage, timers, IPI, NMI), des softirqs et tasklets, des réveils d'autres threads (préemption, migration), des événements noyau (`ksoftirqd`, `rcu_*`, `khugepaged`, `kcompactd`, `kworker`, watchdog), des micro-événements (SMI, microcode, thermique, C-states, turbo), des défauts (TLB shootdowns, page faults, allocations) et la virtualisation (steal time, co-tenants, hyperviseur).

| Intrus | Exemple concret | Ce que tu observes | Parade principale |
|---|---|---|---|
| IRQ matérielle | paquet réseau, fin d'I/O NVMe | pic de quelques µs | affinité IRQ, polling |
| Softirq / `ksoftirqd` | traitement `NET_RX` | rafale de pics | IRQ sur un autre cœur |
| Préemption | réveil d'un thread plus prioritaire | `sched_switch` inattendu | cœur isolé + temps réel |
| Migration | équilibrage de charge | `cpu-migrations` non nul | affinité stricte |
| Tick | timer périodique | pic régulier ~1 ms | `nohz_full` |
| Callbacks RCU | libération différée | pic irrégulier | `rcu_nocbs` |
| kthread | `kworker`, `khugepaged` | activité noyau sur le cœur | cœur dédié, aucun kthread |
| TLB shootdown | `munmap`, `mprotect`, `fork` | IPI entrante | mappings stables |
| SMI / BMC | gestion firmware | gel invisible pour l'OS | BIOS, firmware, réseau BMC |
| Hyperviseur | VM partagée | `steal` dans `/proc/stat` | machine dédiée |

### Le coût d'une interruption dépasse le gestionnaire

Quand une IRQ arrive sur le cœur qui exécute ton thread, le matériel sauve un contexte minimal, saute vers le vecteur, le noyau exécute le gestionnaire (souvent court), puis revient. Mais ton thread perd aussi la **chaleur de sa microarchitecture** : lignes de cache et entrées TLB évincées, prédicteur de branche entraîné sur un autre flux, pipeline vidé. Au retour, ses premiers accès ratent L1/L2 et coûtent plus que la durée apparente de l'IRQ.

> 💡 **Idée clé — l'addition qui fait mal** : un thread de trading traite un paquet en **400 ns**. Une IRQ réseau arrive sur le même cœur et dure **2 µs**. Le thread reprend et paie **1 µs** de cache froid. Le pic observé est de **3,4 µs**, alors que le gestionnaire ne représentait que 2 µs. C'est pour cela qu'on **déplace** les IRQ hors des cœurs critiques au lieu de se contenter de les raccourcir.

### Mécanisme pas à pas : d'un paquet réseau au réveil du thread

1. **DMA** : la NIC écrit le paquet dans un buffer de réception, sans CPU ; un descripteur est mis à jour dans un anneau.
2. **MSI-X** : la NIC émet une interruption ciblée sur un vecteur ; l'affinité de l'IRQ détermine le cœur qui la reçoit. Si c'est ton cœur critique, la préemption est immédiate.
3. **Top-half (ISR)** : le pilote acquitte l'interruption, masque éventuellement le vecteur, planifie un softirq `NET_RX` et retourne.
4. **Softirq `NET_RX`** : il s'exécute au retour d'IRQ sur le même cœur, ou plus tard sur `ksoftirqd/N` ; il construit les `sk_buff` et remonte le paquet dans la pile TCP/IP.
5. **Réveil de la tâche** : la pile appelle `wake_up_process` ; le thread devient runnable. Si le cœur cible est un autre cœur, une **IPI de reschedule** le prévient.
6. **Context switch et reprise** : le thread reprend à la sortie du noyau, avec caches et TLB perturbés.
7. **Coût cumulé** : ISR → softirq → wake-up → IPI → ordonnanceur → context switch → cache froid. Sur un serveur chargé, cette chaîne dépasse facilement plusieurs microsecondes.

```mermaid
flowchart LR
    A["Paquet arrive<br/>DMA vers buffer"] --> B["MSI-X<br/>IRQ sur un cœur"]
    B --> C["Top-half ISR<br/>acquitte et planifie NET_RX"]
    C --> D["Softirq NET_RX<br/>sk_buff et pile TCP/IP"]
    D --> E["wake_up_process<br/>thread rendu runnable"]
    E --> F["IPI de reschedule<br/>si autre cœur"]
    F --> G["Context switch<br/>caches et TLB froids"]
    G --> H["Thread critique reprend<br/>latence cumulée"]
    P["Busy-poll<br/>court-circuite IRQ, softirq et réveil"] -.-> G
    style A fill:#e8f1fb,stroke:#1d4ed8
    style B fill:#fdecec,stroke:#b91c1c
    style C fill:#fdecec,stroke:#b91c1c
    style D fill:#fff7e8,stroke:#9a5b06
    style E fill:#fff7e8,stroke:#9a5b06
    style F fill:#f3e8ff,stroke:#6b21a8
    style G fill:#f3e8ff,stroke:#6b21a8
    style H fill:#e8f7f1,stroke:#047857
    style P fill:#e8f7f1,stroke:#047857
```

**Le polling court-circuite les étapes 2 à 5** : le thread lit directement les complétions dans l'anneau DMA, sans IRQ ni réveil. En échange, il consomme 100 % d'un cœur et exige que la NIC et le pilote le supportent (AF_XDP, DPDK, `SO_BUSY_POLL` selon le cas). Sur un flux critique à forte fréquence, le polling supprime une queue entière ; sur un flux rare, il gaspille un cœur.

> ⚠️ **Piège** : `isolcpus` ne déplace ni les IRQ, ni les timers, ni les kthreads, ni les callbacks RCU ; les IPI de TLB shootdown arrivent quand même. Et mesurer le code utilisateur seul pour attribuer au code une latence qui vient en réalité d'une IRQ mal routée ou d'un `kworker` est l'erreur classique du débutant.

## 6.2 Ordonnancement Linux en bref

Linux utilise **CFS/EEVDF** pour les tâches normales (`SCHED_OTHER`), un ordonnanceur équitable qui répartit le CPU au prorata du poids (`nice`). Il existe des classes temps réel POSIX (`SCHED_FIFO`, `SCHED_RR`) et `SCHED_DEADLINE` (budget d'exécution par période).

| Classe | Priorité / réglage | Comportement | Usage HFT |
|---|---|---|---|
| `SCHED_OTHER` (CFS/EEVDF) | `nice` de -20 à 19 | équité proportionnelle au poids, échéance virtuelle | tâches de fond, logique non critique |
| `SCHED_FIFO` | priorité 1 à 99 | strict : reste jusqu'au blocage, au `yield` ou à une priorité supérieure | thread critique épinglé, priorité ~50 à 80 |
| `SCHED_RR` | priorité 1 à 99 | comme FIFO avec quantum | rare sur le hot path |
| `SCHED_DEADLINE` | `sched_runtime`, `sched_deadline`, `sched_period` ; `sched_priority` = 0 | budget par période | tâches périodiques avec WCET analysé |

### Ce que l'ordonnanceur fait vraiment

Sous CFS/EEVDF, chaque tâche a une part de CPU proportionnelle à son poids ; l'ordonnanceur choisit la tâche dont l'**échéance virtuelle** est la plus proche. Un thread qui vient d'être réveillé peut donc préempter le thread courant si son échéance est plus avantageuse, **même sur un cœur chargé**. Un thread `SCHED_OTHER` épinglé sur un cœur partagé peut être interrompu à tout moment : son temps d'exécution est correct en moyenne, mais sa latence par événement n'est **pas bornée**.

Les classes temps réel sont ordonnées strictement : un `SCHED_FIFO` de priorité 80 s'exécute avant un `SCHED_OTHER` et avant un `SCHED_FIFO` de priorité 50. Il reste sur le CPU jusqu'à ce qu'il bloque, appelle `sched_yield` (qui ne cède qu'à une priorité égale ou supérieure) ou soit préempté par une priorité supérieure.

> ⚠️ **Piège du throttling temps réel** : le noyau limite le temps réel par défaut via `sched_rt_runtime_us` et `sched_rt_period_us`, souvent **950 ms sur 1 s**. Si tu dépasses ce budget, ton thread est throttlé pendant le reste de la période : tu obtiens une **pause périodique** exactement là où tu ne l'attendais pas. Un `SCHED_FIFO` qui ne dort jamais peut donc être bridé même seul sur son cœur. La désactivation (`sched_rt_runtime_us=-1`) supprime la protection contre un thread qui boucle et gèle le système : à réserver à une machine avec watchdog externe et sortie sûre.

```bash
cat /proc/sys/kernel/sched_rt_runtime_us   # défaut typique : 950000
# DANGER, test uniquement : sudo sysctl -w kernel.sched_rt_runtime_us=-1
sudo sysctl -w kernel.sched_rt_runtime_us=950000   # retour au défaut
```

### Les modèles HFT typiques

| Modèle | Latence | Déterminisme | Coût |
|---|---|---|---|
| **Busy-poll** épinglé, `SCHED_FIFO` ~50-80, cœur isolé | la plus faible | le meilleur | un cœur par thread, énergie, chaleur |
| **Réveil par IRQ** (thread endormi) | plus élevée et variable | moyen | économe |
| **Temps réel + `SCHED_DEADLINE`** | dépend du budget | bon si WCET connu | complexité d'analyse |
| **Hybride** : I/O sur cœurs partagés, critique isolé | bon | bon | conception en anneaux sans verrou |

`SCHED_DEADLINE` n'est **pas** un temps réel dur au sens d'un microcontrôleur : le noyau Linux standard n'offre pas de garantie absolue de latence d'interruption.

> ✅ **À retenir — les règles pratiques** :
> - **Un cœur isolé = un thread critique.** N'y mets pas deux threads qui se disputent le CPU.
> - Évite les appels bloquants, les verrous, les allocations, les `print` et les exceptions sur le cœur critique.
> - Pour un thread `SCHED_FIFO` qui poll, prévois un **mécanisme de sortie sûre** (watchdog externe, signal de terminaison).
> - `SCHED_FIFO` sans `mlock` : un défaut de page ou du swap peut bloquer ton thread temps réel.
> - Un `SCHED_FIFO` dans un cgroup limité par `cpu.max` peut être throttlé : ne limite pas le cgroup critique en CPU.

> 🛠️ **Commande** : `chrt -f 80 ./mon_thread` lance en `SCHED_FIFO` priorité 80 et `chrt -p $$` affiche la politique courante. Sans `CAP_SYS_NICE`, la commande échoue ; si elle réussit sur une boucle sans sortie, elle peut geler un cœur. Utilise-la avec un watchdog et une durée bornée (`timeout 30s ...`).

## 6.3 Isolation : `isolcpus`, `nohz_full`, `rcu_nocbs`

L'isolation se configure typiquement par les paramètres de la **ligne de commande du noyau** (GRUB), puis se vérifie après redémarrage.

| Paramètre | Effet | Ce qu'il ne fait PAS |
|---|---|---|
| `isolcpus=2-7` | retire les CPU 2 à 7 de l'ordonnanceur général ; les tâches normales n'y sont plus placées automatiquement | ne déplace ni les IRQ, ni les timers, ni les kthreads ; ne force pas ton thread à y aller |
| `nohz_full=2-7` | arrête le tick sur ces CPU quand **une seule** tâche utilisateur exécutable tourne | si un kthread, une IRQ ou une 2ᵉ tâche apparaît, le tick se réactive |
| `rcu_nocbs=2-7` | déporte les callbacks RCU vers des threads `rcuop`/`rcuog` | ne supprime pas les IPI de TLB shootdown |
| `irqaffinity=0-1` | oriente les IRQ et kthreads non affinités par défaut vers CPU 0-1 | les IRQ déjà routées par udev/`irqbalance` peuvent rester ailleurs |
| `processor.max_cstate=1 intel_idle.max_cstate=1` | limite les C-states profonds (voir module 7) | peut être ignoré selon le pilote ; à vérifier |

Depuis Linux 5.x, `nohz_full` implique une forme d'isolation pour les CPU listés, mais les noms et combinaisons exacts évoluent selon les versions : **lis la documentation de ton noyau et valide par la mesure**, pas seulement par la présence d'une option dans `/proc/cmdline`.

### Exemple de ligne de commande (à adapter)

```text
GRUB_CMDLINE_LINUX="... isolcpus=2-7 nohz_full=2-7 rcu_nocbs=2-7 irqaffinity=0-1 \
  processor.max_cstate=1 intel_idle.max_cstate=1 intel_pstate=disable"
```

> ⚠️ **Piège** : ne recopie pas ces plages aveuglément. Adapte-les à tes numéros de cœurs critiques et **laisse au moins deux cœurs non isolés** (souvent 0-1) pour le noyau, les IRQ et l'administration. Une option mal orthographiée ou non régénérée ne produit aucun message : tu croiras isolé un cœur qui ne l'est pas.

### Vérifier que l'isolation est réellement active

```bash
cat /proc/cmdline
cat /sys/devices/system/cpu/isolated
cat /sys/devices/system/cpu/nohz_full
ps -eo pid,psr,cls,rtprio,comm | grep -E 'rcu|migration|watchdog'
ps -eo pid,psr,comm | awk '$2==4'      # qui tourne sur le cœur 4 ?
grep -E '^[[:space:]]*[0-9]+:' /proc/interrupts | head
```

`/proc/cmdline` confirme que les paramètres sont arrivés au noyau ; `isolated` et `nohz_full` montrent les plages **effectivement reconnues**. Un `psr` égal à ton cœur isolé pour un `kworker`, `ksoftirqd` ou `rcu*` est un **signal d'alerte**. Les en-têtes de `/proc/interrupts` donnent les numéros de CPU : compare les compteurs avant/après pour voir si une IRQ arrive sur le cœur isolé.

> 🛠️ **Commande — modifier GRUB, mode d'emploi et rollback** : sauvegarde (`sudo cp /etc/default/grub /etc/default/grub.bak`), édite `GRUB_CMDLINE_LINUX`, régénère (`sudo update-grub` ou `sudo grub2-mkconfig -o /boot/grub2/grub.cfg`), redémarre. **Rollback** : restaure la sauvegarde, régénère, redémarre. Une ligne erronée peut empêcher le démarrage : machine de test avec accès console uniquement.

**`TUNED`** : Ubuntu/RHEL proposent des profils (`latency-performance`, `realtime`, `network-latency`) qui ajustent governor, THP, `vm.swappiness`, `sched_*`, IRQ, C-states. C'est une base utile, mais un profil générique ne remplace pas une configuration testée pour ta NIC, ton CPU et ton BIOS. Inspecte-le (`tuned-adm profile_info`, fichiers `/usr/lib/tuned/...`) et mesure.

**Cgroups** : `cpuset.cpus` / `cpuset.mems` réservent des cœurs et des nœuds à un service ; `cpu.max` limite la bande passante CPU. Pour le temps réel, `cpuset` et l'affinité comptent plus que `cpu.weight`. Attention au throttling d'un `SCHED_FIFO` dans un cgroup limité.

**Watchdogs** : `nmi_watchdog=0` supprime les NMI périodiques de surveillance, au prix de la perte de détection de certains blocages. Ne désactive pas toute surveillance sur une production sans plan de reprise. Valeur par défaut : `1` (`cat /proc/sys/kernel/nmi_watchdog`) ; rollback après un test : `sudo sysctl -w kernel.nmi_watchdog=1`.

```mermaid
flowchart TB
    C["Cœur 4<br/>thread critique épinglé"]
    I1["IRQ matérielle<br/>NIC, NVMe, timer"] --> C
    I2["Softirq et ksoftirqd"] --> C
    I3["Tick périodique<br/>si nohz_full absent"] --> C
    I4["Callbacks RCU<br/>si rcu_nocbs absent"] --> C
    I5["kworkers et khugepaged"] --> C
    I6["IPI de TLB shootdown"] --> C
    I7["SMI et gestion BMC"] --> C
    style C fill:#e8f7f1,stroke:#047857
    style I1 fill:#fdecec,stroke:#b91c1c
    style I2 fill:#fdecec,stroke:#b91c1c
    style I3 fill:#fff7e8,stroke:#9a5b06
    style I4 fill:#fff7e8,stroke:#9a5b06
    style I5 fill:#f3e8ff,stroke:#6b21a8
    style I6 fill:#f3e8ff,stroke:#6b21a8
    style I7 fill:#e8f1fb,stroke:#1d4ed8
```

📐 **[Schéma : ordonnancement, IRQ et isolation d'un cœur](diagrams/ordonnancement.svg)**

## 6.4 Interruptions réseau et routage des IRQ

Pour qu'une NIC alimente un thread sur le cœur isolé, tu as plusieurs options :

| Option | Principe | Avantage | Coût / limite |
|---|---|---|---|
| **IRQ dédiée + thread RT** | l'IRQ de la NIC arrive sur un autre cœur, le noyau réveille le thread | simple, économe | latence de réveil, chaîne ISR → softirq → IPI |
| **Busy-poll** (`SO_BUSY_POLL`) | le thread interroge la NIC lui-même pendant un budget de temps | supprime le réveil | 100 % d'un cœur, support `ndo_busy_poll` |
| **`io_uring` SQPOLL** | un thread noyau poll les soumissions et complétions | moins d'appels système | configuration plus complexe, CPU déplacé |
| **AF_XDP zéro-copie / DPDK / Onload** | paquet traité en espace utilisateur depuis les anneaux DMA | court-circuite la pile noyau | l'application gère NIC, files, descripteurs, mémoire |
| **RPS/RFS/XPS, `SO_REUSEPORT`** | répartit les flux réseau sur les CPU | bon pour le multi-flux | peu efficace pour un flux critique unique |

- **`SO_BUSY_POLL`** : demande à la pile réseau de poller la NIC pendant un temps donné après un paquet ; règle `net.core.busy_poll` et `net.core.busy_read`, et vérifie que le pilote supporte `ndo_busy_poll`.
- **Coalescence** (`ethtool -c`) : regrouper plusieurs paquets par interruption économise du CPU, mais **dégrade la latence du premier paquet** d'une rafale.
- **`irqbalance`** peut défaire tes réglages : désactive-le ou configure `IRQBALANCE_BANNED_CPUS` pour exclure les cœurs isolés.

```bash
cat /proc/interrupts | head -30
cat /proc/softirqs
for f in /proc/irq/*/smp_affinity_list; do echo "$f: $(cat $f)"; done
cat /sys/class/net/<if>/queues/*/rps_cpus
ethtool -l <if>        # files d'émission/réception
ethtool -c <if>        # coalescence
ethtool -x <if>        # XPS/RSS
ethtool -N <if>        # filtres
watch -n1 'cat /proc/interrupts | grep -E "eth|nvme|virtio"'
```

> 🛠️ **Commande — router une IRQ, mode d'emploi et rollback** :
> ```bash
> cat /proc/irq/128/smp_affinity_list        # noter la valeur initiale, ex. 2
> echo 0-1 | sudo tee /proc/irq/128/smp_affinity_list
> # Rollback : réécrire la valeur initiale
> echo 2 | sudo tee /proc/irq/128/smp_affinity_list
> ```
> Une affinité IRQ erronée peut couper le réseau ou le stockage : garde un accès console. `irqbalance` peut réécrire ces fichiers au redémarrage. Pour le désactiver : `sudo systemctl disable --now irqbalance`, rollback `sudo systemctl enable --now irqbalance`.

**IRQ et TLB shootdowns** : les IPI de shootdown arrivent sur les cœurs qui ont le `mm` actif, **même isolés**. Minimise les changements de mapping (`munmap`, `mprotect`, `fork`). Pour un processus mono-thread sur un cœur isolé, évite de partager son `mm` avec des threads qui modifient les mappings.

> 💡 **Idée clé** : le choix entre IRQ classique, busy polling et kernel bypass se fait par la **mesure de la latence de bout en bout et du coût opérationnel**, pas par principe. Le polling supprime une partie de la chaîne, mais il faut un cœur, de la chaleur et une stratégie de sortie.

## 6.5 Mesurer les perturbations

`cyclictest` est l'outil de référence pour la latence d'un thread temps réel endormi. Ses options se lisent comme une phrase : `-t 1` un thread de mesure, `-p 80` la priorité `SCHED_FIFO` 80 (d'où `sudo` ou `CAP_SYS_NICE`), `-a 4` le CPU 4, `-i 1000` un réveil demandé toutes les 1 000 µs, `-m` le `mlock`, `-n` `clock_nanosleep`, `-D 30` la durée ; `-h 400` ajoute un histogramme jusqu'à 400 µs et `-q` une sortie synthétique.

```bash
sudo cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 30
```

Une sortie typique ressemble à :

```text
T: 0 (12345) P:80 I:1000 C:30000 Min: 2 Act: 3 Avg: 3 Max: 87
```

`Min` est le meilleur écart, `Avg` la moyenne, `Max` le pire cas sur 30 000 cycles. Le **maximum** est la métrique la plus parlante, mais un maximum isolé peut venir d'un événement ponctuel : regarde aussi la distribution (`-h`) et le nombre de cycles au-delà d'un seuil. Sur un système mal isolé, les pics peuvent atteindre des **centaines de µs** ; sur un cœur bien isolé et sans IRQ, ils descendent à **quelques µs**, voire moins selon le matériel. Un `Max` de plusieurs millisecondes signale un événement plus grave : SMI, compaction, kthread, hyperviseur ou throttling.

`cyclictest` mesure la latence de **réveil d'un thread qui dort**, pas celle d'un thread qui poll. Compare toujours les mêmes options et le même cœur : changer `-i`, `-p` ou `-n` change la mesure. Sur une VM, `-p` peut être refusé ou inefficace et l'hyperviseur ajoute du steal time.

### Voir précisément ce qui se passe : `trace-cmd` / `ftrace`

```bash
sudo trace-cmd record -e sched_switch -e sched_wakeup -e irq_handler_entry -e irq_handler_exit \
  -e softirq_entry -e timer_start -e timer_expire_entry -e hrtimer_expire_entry -- sleep 10
sudo trace-cmd report | head -100
```

`-e sched_switch` enregistre chaque changement de thread, `sched_wakeup` l'instant où une tâche devient runnable, `irq_handler_entry`/`exit` encadrent les gestionnaires, `softirq_entry`/`exit` les softirqs, les `timer_*` les minuteurs. Pour trouver la cause d'un pic, cherche dans `report` les lignes `irq_handler_entry`, `softirq_entry` ou `sched_switch` qui **encadrent** ton événement.

> ⚠️ **Piège** : tracer dix événements pendant 10 secondes produit énormément de données et ajoute lui-même du surcoût. Cible les événements et la durée ; ne trace pas la production en continu. Vérifie que les tracepoints existent (`/sys/kernel/debug/tracing/events/`) et que tu as les droits (`sudo`, accès à tracefs).

Alternatives : `perf sched latency`, `perf sched timehist` (vue agrégée, sans énorme fichier), `perf trace`, `bpftrace` pour un filtre ciblé côté noyau.

Côté système, surveille aussi `/proc/stat` (`steal`), `scaling_cur_freq` et `scaling_governor`, `thermal_throttle/*`, `/proc/pressure/cpu`, `/proc/pressure/memory` et `dmesg | grep -i -E 'mce|thermal|throttl|nmi'`.

## 6.6 TP 5 — Isoler un cœur et mesurer le bruit

**Objectif** : configurer un cœur isolé (dans une VM ou sur une machine de test), y épingler un thread temps réel, mesurer la latence résiduelle avec `cyclictest`, puis identifier les sources de bruit.

**Démarche** : l'étape 1 établit la **baseline sans isolation** (distribution complète, pas seulement le max) ; l'étape 2 configure l'isolation et vérifie qu'elle est réellement active ; l'étape 3 rejoue **exactement** la même mesure sur le cœur isolé ; l'étape 4 corrèle les pics restants avec `trace-cmd` ; l'étape 5 compare thread réveillé et busy-poll, latence **et** consommation CPU.

**Étape 1 — État initial.** Sans isolation :

```bash
sudo cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 30
cat /proc/cmdline
cat /sys/devices/system/cpu/cpu4/cpufreq/scaling_governor
systemctl is-active irqbalance 2>/dev/null || true
```

Note min/avg/max et le nombre de pics > 100 µs. Relève aussi les C-states et l'état d'`irqbalance`.

**Étape 2 — Isolation.** Ajoute à la ligne de commande du noyau (exemple avec cœurs 2-7 isolés, à adapter) :

```text
isolcpus=2-7 nohz_full=2-7 rcu_nocbs=2-7 irqaffinity=0-1 processor.max_cstate=1 intel_idle.max_cstate=1
```

Redémarre sur une machine de test, puis vérifie :

```bash
cat /proc/cmdline
cat /sys/devices/system/cpu/isolated
cat /sys/devices/system/cpu/nohz_full
cat /proc/interrupts
```

> ⚠️ **Sécurité — rollback GRUB** : sauvegarde `/etc/default/grub` avant toute édition, régénère la configuration (`sudo update-grub` ou `grub2-mkconfig`), redémarre, et prévois le retour en arrière (restaurer la sauvegarde, régénérer, redémarrer). Sur une VM ou un serveur partagé, l'isolation est limitée par l'hyperviseur : les résultats ne sont pas ceux d'une machine dédiée.

**Étape 3 — Mesure.** Relance `cyclictest` sur le cœur isolé (par exemple CPU 4) avec `SCHED_FIFO`, `mlock` et un thread. Regarde si des IRQ ou des kthreads apparaissent encore sur le cœur :

```bash
ps -eo pid,psr,cls,rtprio,comm | awk '$2==4'
grep -E '^[[:space:]]*[0-9]+:' /proc/interrupts | head
```

**Étape 4 — Identifier un pic.**

```bash
sudo trace-cmd record -e sched_switch -e sched_wakeup -e irq_handler_entry \
  -e irq_handler_exit -e softirq_entry -e softirq_exit -- cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 10
sudo trace-cmd report | grep -B5 -A5 'IRQ'
```

**Étape 5 — Comparaison.** Compare trois scénarios : (a) sans isolation, (b) isolation sans polling (thread réveillé), (c) busy-poll sur cœur isolé.

### Le programme prêt à copier : `irq_bench.c`

Ce programme épingle un thread sur un cœur, exécute une charge CPU pure et détecte les trous de planification (temps entre deux observations supérieur à 100 µs). Il ne remplace pas `cyclictest`, mais il montre le bruit résiduel avec un binaire que tu maîtrises.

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

```bash
gcc -O2 -Wall -Wextra -o /tmp/irq_bench /tmp/irq_bench.c
taskset -c 2 /tmp/irq_bench 2 10
sudo chrt -f 80 taskset -c 2 /tmp/irq_bench 2 10
perf stat -e context-switches,cpu-migrations,page-faults,cycles,instructions \
  taskset -c 2 /tmp/irq_bench 2 10
ps -eo pid,psr,cls,rtprio,comm | awk '$2==2'
grep -E '^[[:space:]]*[0-9]+:' /proc/interrupts | head
```

### Lecture pas à pas

**Le programme.**

- `sched_setaffinity(0, sizeof(set), &set)` épingle le thread appelant (PID 0 = soi) sur le CPU passé en argument. Sans cela, le résultat mélange plusieurs cœurs et les migrations ressemblent à des pics. Le CPU doit exister et être autorisé par ton cgroup cpuset.
- `now_ns()` avec `CLOCK_MONOTONIC` mesure des intervalles en nanosecondes. La boucle appelle `now_ns()` toutes les 10 000 itérations : elle mesure le temps écoulé par paquet de travail. Un pic de `gap` signifie que le thread n'a pas été planifié ou que le travail a été ralenti par une interruption ou un changement de fréquence.
- La boucle `x = x * ... + 1` sur une variable `volatile` crée une charge CPU **dépendante** que le compilateur ne peut pas supprimer : c'est un témoin de fréquence et de disponibilité du cœur.
- `max_gap` est le pire intervalle observé ; `spikes` compte les intervalles > 100 µs. Un `max_gap` isolé peut venir d'un événement ponctuel ; un grand nombre de `spikes` indique un bruit systématique. Publie les deux et compare plusieurs runs.
- `boucles` compte les paquets de 10 000 itérations : un débit qui s'effondre peut signaler un throttling ou une contention.

**Les commandes.**

| Commande | Ce qu'elle fait | Ce qu'il faut observer |
|---|---|---|
| `taskset -c 2 /tmp/irq_bench 2 10` | exécute sur CPU 2 pendant 10 s, **sans** temps réel | scénario de référence : préemptions `SCHED_OTHER` et IRQ possibles |
| `sudo chrt -f 80 taskset -c 2 ...` | même chose en `SCHED_FIFO` priorité 80 | les tâches normales ne préemptent plus ; IRQ, timers, kthreads et IPI demeurent |
| `perf stat -e ...` | compteurs matériels et noyau | `cpu-migrations` nul, `context-switches` quasi nul en `SCHED_FIFO` hors interruptions, `page-faults` nul après le démarrage |
| `ps ... \| awk '$2==2'` | qui tourne sur le CPU 2 à cet instant | un `kworker`, `ksoftirqd` ou `rcu*` est un suspect direct (instantané, pas une trace) |
| `grep ... /proc/interrupts` | compteurs d'IRQ par CPU | une IRQ qui augmente sur le cœur 2 doit être déplacée |
| `trace-cmd ... -- cyclictest ...` | trace les événements autour des pics | `-B5 -A5` donne 5 lignes de contexte avant/après |

> ⚠️ **Piège du throttling** : un thread `SCHED_FIFO` qui boucle 100 % peut être bridé par `sched_rt_runtime_us` : si le débit chute périodiquement, vérifie `/proc/sys/kernel/sched_rt_runtime_us` avant d'accuser les IRQ.

## 6.7 Les pièges du module 6

| Piège | Réalité |
|---|---|
| « `isolcpus` suffit à rendre un cœur silencieux » | il ne retire que le placement automatique des tâches ; IRQ, timers, kthreads, RCU et IPI passent encore |
| « Mon thread est sur un cœur isolé, donc il y reste » | `isolcpus` ne force rien : il faut épingler avec `taskset`/`sched_setaffinity`/`cpuset` |
| « `nohz_full` seul supprime tout le bruit » | sans `rcu_nocbs` et sans routage IRQ, le tick se réactive en continu |
| « `SCHED_FIFO` = latence garantie » | il peut être throttlé par `sched_rt_runtime_us` et reste soumis aux IRQ et aux IPI |
| « Le coût d'une IRQ = la durée du gestionnaire » | il faut ajouter cache froid, TLB, prédicteur et pipeline vidé |
| « `cyclictest` mesure mon thread de trading » | il mesure le réveil d'un thread qui dort, pas une boucle de polling |
| « Un pic isolé condamne la machine » | regarde la distribution, la répétition sur plusieurs runs et le contexte tracé |
| « Un profil `tuned` suffit » | c'est une base ; il faut mesurer et adapter à ta NIC, ton CPU et ton BIOS |

## 🧠 Vérifie ta compréhension

1. Pourquoi `isolcpus` ne suffit-il pas à garantir un cœur silencieux ?

<details><summary>Voir la réponse</summary>

Parce que `isolcpus` ne retire que le **placement automatique** des tâches normales. Les IRQ, les timers, les kthreads, les callbacks RCU et les IPI de TLB shootdown peuvent encore s'exécuter sur ces cœurs. Il faut compléter par l'affinité stricte (`taskset`), le routage des IRQ, `nohz_full`, `rcu_nocbs` et la vérification par la mesure.

</details>

2. Quelle est la différence entre un thread temps réel réveillé et un thread qui poll ?

<details><summary>Voir la réponse</summary>

Un thread réveillé dort jusqu'à une IRQ ou un timer : il paie la latence de réveil, la décision de l'ordonnanceur, l'IPI éventuelle et le cache froid. Un thread qui poll reste actif : il supprime ce coût et gagne en régularité, mais consomme 100 % d'un cœur et exige une sortie sûre. Le choix se mesure.

</details>

3. À quoi servent `nohz_full` et `rcu_nocbs`, et pourquoi vont-ils souvent ensemble ?

<details><summary>Voir la réponse</summary>

`nohz_full` arrête le tick périodique sur les cœurs isolés lorsqu'une seule tâche utilisateur exécutable y tourne, ce qui élimine les interruptions de timer. `rcu_nocbs` déporte les callbacks RCU vers des threads `rcuop`/`rcuog` qui tournent ailleurs : sans cela, un callback RCU réveillerait le cœur isolé et réactiverait le tick. Les deux forment donc un ensemble cohérent avec `irqaffinity`.

</details>

4. Pourquoi un TLB shootdown peut-il perturber un cœur isolé ?

<details><summary>Voir la réponse</summary>

L'invalidation de TLB est envoyée par IPI aux cœurs qui ont le `mm` actif, même isolés. Elle survient lors de modifications de mappings (`munmap`, `mprotect`, `fork`, etc.). D'où la règle : garder des mappings stables et ne pas partager le `mm` du thread critique avec des threads qui les modifient.

</details>

5. Comment `SO_BUSY_POLL` ou `io_uring` SQPOLL changent-ils le chemin d'interruption, et quels sont leurs coûts ?

<details><summary>Voir la réponse</summary>

Ils permettent à l'application de poller la NIC ou les files sans dépendre des IRQ : le réveil, la partie softirq et l'IPI sont court-circuités, ce qui réduit la latence et la variance. Coûts : un cœur brûlé à 100 %, le support matériel et pilote, la complexité de configuration, et un cœur par flux critique.

</details>

6. Comment vérifier qu'aucune IRQ n'arrive sur ton cœur critique ?

<details><summary>Voir la réponse</summary>

En croisant plusieurs sources : `/proc/interrupts` et `/proc/softirqs` par CPU (compteurs avant/après), `/proc/irq/*/smp_affinity_list` pour l'affinité, `ps -eo pid,psr,cls,rtprio,comm` pour les threads présents sur le cœur, puis `trace-cmd` ou `perf sched` pour corréler un pic avec un événement précis. Un `psr` qui montre un `kworker` ou `ksoftirqd` sur le cœur isolé est déjà un signal d'alerte.

</details>

---

## ✅ Synthèse

- **Un cœur, un thread critique** : `isolcpus`, affinité stricte, IRQ ailleurs, kthreads déportés, aucun partage du `mm`.
- **Trois réglages forment un ensemble** : `nohz_full` pour le tick, `rcu_nocbs` pour les callbacks RCU, `irqaffinity` et l'affinité des IRQ pour les interruptions. Un seul paramètre ne suffit jamais.
- **Ordonnanceur** : CFS/EEVDF pour l'équité, `SCHED_FIFO` pour la priorité stricte ; attention au throttling `sched_rt_runtime_us` (950 ms/s par défaut).
- **Busy-poll ou réveil** : le polling donne la latence minimale au prix d'un cœur ; le réveil économise le CPU mais paie la chaîne ISR → softirq → wake-up → IPI → context switch.
- **Le coût d'une IRQ dépasse le gestionnaire** : cache froid, TLB et prédicteur s'ajoutent (exemple 400 ns + 2 µs + 1 µs = 3,4 µs).
- **Mesure** : `cyclictest` pour la latence de réveil, `trace-cmd` pour la cause d'un pic, `/proc/interrupts` et `ps` pour vérifier qui tourne où. Compare toujours la même charge, le même cœur et les mêmes options.
- **Rollback obligatoire** : sauvegarde GRUB avant édition, valeur d'affinité IRQ notée avant écriture, jamais de désactivation de watchdog ou de `sched_rt_runtime_us` sans plan de reprise.

> ✅ **À retenir** : l'isolation n'est jamais parfaite, surtout en VM. Ce que tu dois produire, c'est une **mesure du bruit résiduel** et une explication de ses sources — pas une promesse de silence absolu.
