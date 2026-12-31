# Module 10 — Concevoir et exploiter un chemin critique HFT

> [← Module 9](10-module-9-mesure.md) · [Index](README.md) · [Examen final →](12-examen-final.md)

## 📖 Leçon du jour

Tu vas apprendre à transformer une exigence (« nous voulons être rapides ») en **architecture** : un budget de latence par étage, un pipeline déterministe, des files bornées, une séparation stricte entre chemin chaud et chemin froid, et des preuves reproductibles. Puis tu réaliseras le **TP 6** : un audit serveur et un budget tick-to-trade mesuré, avec commandes, lecture et rapport. Enfin, tu verras que la **correction**, la **reprise**, la **validation** et la **sécurité** font partie du système au même titre que le parseur.

**Durée** : 5 h · **Prérequis** : Modules 1 à 9 · **TP associé** : TP 6.

📐 **[Schéma : carte de diagnostic de latence CPU](diagrams/diagnostic-latence-cpu.svg)**

---

## 🏁 L'analogie du prof : le relais 4×100 mètres

Une équipe de relais ne gagne pas en empilant quatre sprinteurs rapides : elle gagne parce que **chaque passage de témoin est préparé**.

- **La piste et la distance** imposent un plancher physique (propagation, switch, colocation) : le logiciel ne peut pas le réduire, seulement ne pas ajouter un ordre de grandeur par-dessus.
- **Le passage de témoin** est la frontière entre deux étages. Lancé, il coûte quelques dizaines à quelques centaines de nanosecondes ; à l'arrêt, des microsecondes — voire plus si le relayeur se réveille en sursaut. Trop d'étages ou des files qui endorment le consommateur ajoutent des attentes invisibles dans le total.
- **Le meilleur temps de chaque coureur** ne s'additionne pas : le temps du relais n'est pas la somme des meilleurs tours, et le p99.9 du relais n'est pas la somme des p99.9 individuels. Les à-coups ne tombent pas au même endroit ; mesure le relais **de bout en bout**.
- **Le bâton ne doit pas tomber** : un message perdu, un ordre appliqué deux fois ou une position fausse coûtent plus cher qu'un pic de latence. Reprise et réconciliation font partie de la course.
- **L'équipe technique au bord de la piste** (journalisation, supervision, sauvegardes, calculs lourds) travaille dans un couloir voisin, sur des cœurs dédiés, avec des buffers asynchrones. Si son carnet de notes est plein, le relayeur ne doit pas s'arrêter pour l'attendre.
- **Le coureur ne porte pas son sac à dos** : tout ce qui est nécessaire au hot path est pré-alloué, pré-touché et initialisé avant le coup de pistolet.

Retiens la phrase du module : **un chemin critique HFT est une architecture dont chaque étage a une propriété claire** — propriétaire de la donnée, budget de latence, mode de défaillance, mesure.

---

## 10.1 Du besoin métier au budget tick-to-trade

### Traduire une exigence vague en contraintes mesurables

| Contrainte | Exemple d'expression | Remarque |
|---|---|---|
| **Latence cible** | p50 ≤ 5 µs, p99 ≤ 20 µs, p99.9 ≤ 100 µs pour le tick-to-trade | des exemples, pas des promesses : la faisabilité dépend du matériel, du réseau, du venue, du protocole et du budget |
| **Débit** | messages de marché par seconde en pointe (Mpps), ordres/s, taille des rafales | le débit nominal ne suffit pas |
| **Déterminisme** | taux de pics, latence maximale, comportement en rafale ou en panne | ce qui compte, c'est la queue et le pire cas |
| **Fiabilité** | perte tolérée ? reprise après crash ? réconciliation ? limites de risque ? | la latence ne doit pas sacrifier la correction |
| **Coût** | cœurs, sockets, NIC, colocation, énergie, maintenance | une optimisation qui ajoute un service à maintenir se justifie |

### Les huit étages du tick-to-trade

| Étage | Ce qui se passe | Sources de latence | Leviers |
|---|---|---|---|
| 1. Réseau physique | fibre, switch, câblage, distance | propagation (~5 µs/km dans la fibre), commutation | colocation, câblage, switches à faible latence |
| 2. Réception NIC | DMA, classification, timestamp matériel | PCIe, pilote, buffers, coalescence | kernel bypass, timestamps HW, polling, RSS/flow steering |
| 3. Décodage | parsing du protocole (ITCH/OUCH, SBE, FIX binaire) | branches, copies, allocations, cache | parseur zéro-copie, messages mappés, décodage paresseux, pré-allocation |
| 4. Carnet / état | mise à jour du carnet, indexation | localité, taille des structures, cohérence | structures compactes, pool, sharding, un écrivain par livre |
| 5. Signal / décision | calcul du signal, règles, risque pré-trade | calculs, branches, verrous, appels | pré-calcul, branches prévisibles, pas d'allocation, risque en ligne minimal |
| 6. Émission | encodage de l'ordre, envoi | sérialisation, syscalls, confirmations | encodage dans un buffer pré-alloué, `sendmmsg`/TX ring, contournement du noyau |
| 7. Confirmation | ack, exécution | aller-retour réseau | mesure séparée ; ne pas confondre avec le tick-to-trade |
| 8. Journalisation | audit, persistance | I/O, copies, verrous | hors hot path, buffer asynchrone, cœur dédié |

> 💡 **Idée clé** : le budget se construit **de bas en haut**. Mesure chaque étage sur ta plateforme, puis alloue des marges. Un budget théorique qui ne laisse aucune place aux rafales et aux IRQ est un budget faux. La propagation réseau et les switches imposent souvent un plancher que le logiciel ne peut pas réduire : l'objectif est de ne pas ajouter un ordre de grandeur au-dessus.

### Exemple chiffré : un budget avec marges

Prenons six étages mesurés, médiane / p99 : réception **400 / 900 ns**, décodage **350 / 1 200 ns**, carnet **500 / 1 500 ns**, décision **250 / 600 ns**, risque **100 / 300 ns**, émission **450 / 1 100 ns**. La somme des médianes vaut **2 050 ns** ; la somme des p99 vaut **5 600 ns**.

- Cette somme des p99 est une **borne supérieure pessimiste** si les queues étaient parfaitement corrélées, et une borne très conservatrice si elles étaient indépendantes. La réalité se situe entre les deux : **seule la mesure de bout en bout la donne**.
- Pour viser un objectif **p99.9 de 20 µs**, il reste environ **14 µs de marge** au-dessus de la somme des p99, de quoi absorber quelques événements rares (IRQ, défaut de page, rafale) sans dépasser la cible.
- Si la mesure de bout en bout montre un **p99.9 de 35 µs** alors que les étages totalisent 5,6 µs, le problème n'est **pas dans le calcul** : c'est un événement non comptabilisé par les étages — attente dans une file, réveil, migration, I/O ou biais de mesure. Le budget devient alors un **outil de diagnostic** : l'écart désigne précisément où chercher.

> ⚠️ **Deux latences à ne pas mélanger** : le **tick-to-trade** va de l'arrivée d'un événement de marché à l'envoi de l'ordre ; l'**order-to-ack** va de l'envoi à la confirmation boursière, en incluant l'aller-retour réseau et la file du venue — typiquement des **dizaines à des centaines de microsecondes**. Le second ne doit pas être mélangé au budget logiciel.

**Ordres de grandeur (illustratifs, à remplacer par tes mesures)** : sur un chemin colocalisé avec kernel bypass, on peut viser quelques microsecondes pour la réception et le décodage, quelques microsecondes pour la décision, quelques microsecondes pour l'émission — soit un tick-to-trade logiciel de l'ordre de **10 à 30 µs p99** avec des matériels et des implémentations maîtrisés. Sans kernel bypass, les syscalls, le noyau, les IRQ et les copies ajoutent souvent des **dizaines à des centaines de microsecondes**. Ces chiffres servent à discuter, pas à garantir.

```mermaid
flowchart LR
    A["Besoin métier<br/>p50, p99, p99.9<br/>débit, rafales"] --> B["Mesurer chaque étage<br/>sur la plateforme"]
    B --> C["Allouer les marges<br/>rafales, IRQ, page faults"]
    C --> D["Budget mesuré<br/>de bout en bout"]
    D --> E{"Écart avec<br/>la cible ?"}
    E -->|"oui"| F["Localiser l'étage<br/>ou l'événement non compté"]
    F --> B
    E -->|"non"| G["Documenter, versionner,<br/>surveiller en exploitation"]
    style A fill:#e8f1fb,stroke:#1d4ed8
    style B fill:#e8f7f1,stroke:#047857
    style C fill:#fff7e8,stroke:#9a5b06
    style D fill:#f3e8ff,stroke:#6b21a8
    style E fill:#fdecec,stroke:#b91c1c
    style F fill:#fdecec,stroke:#b91c1c
    style G fill:#e8f7f1,stroke:#047857
```

---

## 10.2 Architecture de référence

```mermaid
flowchart LR
    NIC["NIC + timestamp HW"] --> RX["Réception<br/>kernel bypass, polling"]
    RX --> DEC["Décodage<br/>zéro copie, sans allocation"]
    DEC --> BOOK["Carnet<br/>un écrivain, structures compactes"]
    BOOK --> SIG["Décision<br/>branches prévisibles, pré-calcul"]
    SIG --> RISK["Risque pré-trade"]
    RISK --> TX["Émission<br/>buffer pré-alloué, TX ring"]
    TX --> NET["Réseau<br/>venue, ack"]

    RX -.-> LOG["Journalisation<br/>anneau SPSC, asynchrone"]
    BOOK -.-> TEL["Télémétrie<br/>compteurs agrégés, cœur dédié"]
    RISK -.-> SAFE["Reprise, réconciliation,<br/>mode sûr"]
    style NIC fill:#e8f1fb,stroke:#1d4ed8
    style RX fill:#e8f7f1,stroke:#047857
    style DEC fill:#fff7e8,stroke:#9a5b06
    style BOOK fill:#f3e8ff,stroke:#6b21a8
    style SIG fill:#fdecec,stroke:#b91c1c
    style RISK fill:#e8f1fb,stroke:#1d4ed8
    style TX fill:#e8f7f1,stroke:#047857
    style NET fill:#e8f7f1,stroke:#047857
    style LOG fill:#fff7e8,stroke:#9a5b06
    style TEL fill:#f3e8ff,stroke:#6b21a8
    style SAFE fill:#fdecec,stroke:#b91c1c
```

### Les dix principes de conception

1. **Un thread propriétaire par flux de données** (par instrument, livre ou shard), épinglé sur un cœur isolé, avec ses buffers locaux **NUMA**.
2. **Pipeline par messages** : chaque étage reçoit des messages d'une file, les traite, les transmet ; les files sont **bornées** et la politique de saturation est **explicite** (bloquer, abandonner, alerter).
3. **Chemins chaud et froid séparés** : le hot path ne fait que le strict nécessaire ; persistance, télémétrie, réconciliation, logs, reprise et calculs lourds sont hors du thread critique.
4. **Pré-allocation et pools** : tout est réservé, initialisé et touché au démarrage ; **pas de `malloc`, `mmap`, `munmap`, `fork`, exceptions ni I/O** dans le hot path.
5. **Zéro copie autant que possible** : les messages décodés pointent dans les buffers reçus ou dans des pools ; chaque copie est mesurée et justifiée.
6. **Un écrivain par donnée** : carnets et positions sont mis à jour par un thread ; les autres reçoivent mises à jour ou snapshots.
7. **Simplicité du contrôle** : branches prévisibles, pas de chaînes de conditions complexes ni de virtualisation excessive ; tables de dispatch et fonctions en ligne peuvent aider, à condition de mesurer.
8. **Dégradation contrôlée** : file pleine, donnée manquante ou échec de risque → on sait quoi faire (rejeter l'ordre, passer en mode sûr, alerter) sans bloquer le pipeline.
9. **Reprise et cohérence** : journal d'entrée/sortie, numéros de séquence, snapshots, réconciliation des positions et des ordres ouverts ; la latence ne sacrifie jamais la correction.
10. **Observabilité hors chemin** : métriques agrégées en mémoire (compteurs par cœur), exportées par un thread dédié ; traces échantillonnées, jamais de log synchrone dans le hot path.

### Le vrai coût des files et du découpage

Un pipeline par messages ajoute de la latence à chaque étage : copie ou déplacement, puis traitement par l'étage suivant. Si le consommateur **poll** sa file, la latence ajoutée est de l'ordre de **quelques dizaines à quelques centaines de nanosecondes par étage** ; s'il **dort et est réveillé**, elle monte en **microsecondes** et devient variable. Le nombre d'étages doit donc rester petit sur le chemin critique. Chaque file doit avoir une taille et une politique de saturation explicites : **bloquer le producteur** (contre-pression), **abandonner le message le plus ancien**, **rejeter le nouveau** ou **passer en mode dégradé**. « Augmenter la file » repousse le problème et **augmente la latence de queue** : plus la file est longue, plus un message attend, et plus le cache et la mémoire consommés augmentent.

### La séparation chaud/froid est une propriété de conception

Le thread critique ne doit pas partager son cache avec des logs ou des structures de supervision ; il ne doit pas allouer ni bloquer ; toute opération dont la durée n'est pas bornée est déportée. Écrire ses événements dans un **anneau SPSC** (module 8) qu'un thread dédié journalise est plus déterministe qu'un log synchrone, mais introduit une responsabilité : **que se passe-t-il si l'anneau est plein ?** Si « **on attend** », le hot path dépend à nouveau de l'I/O ; si « **on abandonne** », il faut accepter et documenter une perte d'audit. Et la reprise et la réconciliation ne sont pas des détails hors performance : un système qui perd un message ou applique deux fois un ordre pour gagner quelques microsecondes crée un risque financier bien plus grand qu'un pic de latence. Pour chaque file et chaque état partagé, explicite : **propriétaire**, **politique de saturation**, **mécanisme de reprise**, **vérification de la correction**.

### Kernel bypass ou pile noyau ?

| Option | Ce qu'elle apporte | Ce qu'elle coûte |
|---|---|---|
| **Kernel bypass** : DPDK, AF_XDP zéro-copie (`XDP_TX`/`XDP_REDIRECT`), Solarflare/Onload, `ef_vi`, RDMA RoCE, polling de pilote | moins d'interruptions, moins de copies, moins de couches noyau | complexité, NIC compatible, IOMMU, huge pages, CPU pinnés, compétences d'exploitation, observabilité à repenser |
| **Pile noyau bien réglée** : polling, IRQ steering, `io_uring`, `SO_BUSY_POLL`, réglage des buffers | simplicité opérationnelle, outils standards | plafond de performance plus bas, dépendance aux IRQ et au scheduling |
| **FPGA / NIC programmable** | réduction supplémentaire, parsing dans le matériel | tout un autre cycle de développement et de validation |

> 💡 **Idée clé** : pour beaucoup de cas, une pile noyau bien réglée suffit. Le choix se fait **par la mesure et la maîtrise opérationnelle**, pas par la mode. Un système rapide mais difficile à observer ou à faire basculer n'est pas un bon système de production.

### Colocation et temps

La distance au matching engine, le choix du fournisseur et du switch comptent souvent plus que des micro-optimisations logicielles. Synchronise des horloges (**PTP**, **GPS**, **PPS**) et documente leur précision ; les timestamps matériels de la NIC et du switch aident à mesurer chaque segment. Méfie-toi des **dérives de fréquence** et des **sauts d'horloge** dans les mesures.

---

## 10.3 TP 6 — Audit serveur et budget tick-to-trade

**Objectif** : produire un **rapport d'audit reproductible** d'un serveur de test et un **budget de latence tick-to-trade mesuré**, avec les commandes et les résultats.

### Étape 1 — Inventaire matériel et firmware

> 🛠️ **Commande — inventaire**
> ```bash
> lscpu
> lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
> numactl -H
> lspci -vvv | grep -E 'Ethernet|Network|InfiniBand' -A3
> ethtool -i <if>
> ethtool -k <if> | head
> dmidecode -t bios -t system   # droits root
> cat /proc/cmdline
> uname -a
> grep -i microcode /proc/cpuinfo | head -1
> cat /sys/devices/system/cpu/vulnerabilities/*
> ```

**À consigner** : modèle de CPU (cœurs, SMT), sockets, nœuds NUMA, topologie NIC (quel socket/CCD PCIe), version BIOS et microcode, modèle de NIC et pilote, options de boot, mitigations.

**Lecture** : `lscpu -e` associe chaque CPU logique à son cœur physique, son socket et son nœud ; `numactl -H` montre les distances et la mémoire libre par nœud ; `lspci -vvv` dit si la NIC est rattachée au bon socket ; `ethtool -i` donne le pilote et le firmware ; `/proc/cmdline` dit quelles options d'isolation sont actives **pour de vrai** ; les fichiers `vulnerabilities/*` indiquent quelles mitigations sont appliquées.

### Étape 2 — Configuration système

> 🛠️ **Commande — configuration**
> ```bash
> tuned-adm active 2>/dev/null || true
> cpupower frequency-info | head -30
> cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | sort | uniq -c
> cat /sys/devices/system/cpu/intel_pstate/no_turbo 2>/dev/null
> cat /sys/kernel/mm/transparent_hugepage/enabled
> cat /sys/kernel/mm/transparent_hugepage/defrag
> cat /proc/sys/kernel/numa_balancing
> cat /proc/sys/vm/swappiness
> cat /proc/meminfo | grep -E 'Huge|MemTotal|MemAvailable'
> systemctl status irqbalance --no-pager 2>/dev/null | head
> ps -eo pid,psr,cls,rtprio,comm --sort=-rtprio | head -20
> ```

**À consigner** : les écarts par rapport à la politique cible : gouverneur, turbo, C-states, THP, NUMA balancing, swap, `HugePages`, IRQ, SMT.

**Lecture** : `tuned-adm` et le gouverneur disent si la fréquence est laissée à l'économie d'énergie ; `transparent_hugepage/enabled` montre la valeur active entre crochets ; `numa_balancing` et `swappiness` disent si le noyau déplace des pages ou swappe ; `ps -eo ... rtprio` repère les threads temps réel ; `irqbalance` dit si les IRQ sont réparties automatiquement ou devront être routées à la main.

### Étape 3 — Isolation et bruit

> 🛠️ **Commande — isolation**
> ```bash
> cat /sys/devices/system/cpu/isolated
> cat /sys/devices/system/cpu/nohz_full
> cat /proc/interrupts | head -20
> cat /proc/softirqs | head -20
> sudo cyclictest -t 1 -p 80 -a <cpu_isolé> -i 1000 -m -n -D 60
> ```

**À consigner** : IRQ/softirqs sur le cœur critique, distribution de `cyclictest` (min/avg/max, nombre de pics), présence de kthreads sur le cœur (`ps -eo psr,cls,comm | awk '$1==<cpu>'`).

**Lecture** : `isolated` et `nohz_full` doivent refléter ce que tu crois avoir configuré (et non ce que tu espères). `/proc/interrupts` se lit en **delta** : une IRQ qui augmente sur le cœur critique est un suspect direct. `cyclictest` mesure la latence de réveil d'un thread ; il faut le comparer **avec et sans charge**, et se méfier d'une VM où l'hyperviseur domine la mesure.

### Étape 4 — Mesure du pipeline

Utilise une application de test ou ton service en mode simulation, instrumenté aux étapes clés (arrivée, décodage, décision, émission) avec des horodatages TSC ou `CLOCK_MONOTONIC_RAW`. Mesure sur au moins **30 minutes**, avec des charges **calme**, **nominale** et **en rafale**. Calcule **p50, p99, p99.9, p99.99 et max** par étage et de bout en bout. Vérifie la **coordinated omission**.

> 🛠️ **Commande — mesure du pipeline**
> ```bash
> perf stat -e cycles,instructions,branches,branch-misses,\
> cache-misses,LLC-load-misses,dTLB-load-misses,context-switches,cpu-migrations \
> taskset -c <cpu> ./pipeline_sim --duration 1800 --load nominal
> ```

**Lecture** : `--duration 1800` couvre 30 minutes ; `taskset -c <cpu>` fixe le cœur ; les compteurs disent si la queue s'explique par un IPC effondré, des misses LLC/TLB, des migrations ou des context switches. Répète sur les trois régimes de charge et conserve les **données brutes** (histogrammes, échantillons) et pas seulement les agrégats.

### Étape 5 — Le rapport d'audit

Un document d'environ **2 à 4 pages** contenant :

- **résumé exécutif** : configuration, points forts, risques, écarts ;
- **topologie et chemins** : cœur ↔ NIC ↔ nœud mémoire ↔ consommateur ;
- **tableau de configuration** : cible vs réel ;
- **budget de latence** par étage : valeurs mesurées, écarts, pics ;
- **analyse des queues** : causes identifiées, hypothèses restantes ;
- **recommandations priorisées** (impact vs effort), avec commandes de vérification ;
- **limites** : ce qui n'a pas été mesuré (VM, autre trafic, charge réelle, etc.).

**Critères de réussite** : le rapport est **reproductible par un tiers** avec les commandes fournies ; le budget est cohérent avec les mesures ; les risques (IRQ, throttling, NUMA, SMT, THP, dépendances) sont identifiés ; aucune optimisation n'est affirmée sans mesure.

### Script d'audit prêt à copier

> 🛠️ **Commande — script d'audit** (à lancer sur une machine de test, interface critique en argument)
> ```bash
> cat > /tmp/audit-hft.sh <<'EOF'
> #!/usr/bin/env bash
> set -u
> IFACE="${1:-}"
> OUT="${2:-/tmp/audit-hft-$(date +%F-%H%M%S).txt}"
> {
>   echo "== Date =="; date -Is
>   echo "== Noyau =="; uname -a
>   echo "== CPU =="; lscpu; lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
>   echo "== NUMA =="; numactl -H; numastat -m 2>/dev/null || true
>   echo "== Mémoire =="; grep -E 'MemTotal|MemAvailable|Huge|AnonHuge' /proc/meminfo
>   echo "== Boot =="; cat /proc/cmdline
>   echo "== Microcode =="; grep -m1 microcode /proc/cpuinfo
>   echo "== Vulnérabilités =="; cat /sys/devices/system/cpu/vulnerabilities/* 2>/dev/null || true
>   echo "== Fréquence =="; cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor 2>/dev/null | sort | uniq -c
>   grep -E 'MHz' /proc/cpuinfo | sort -u | head
>   echo "== THP =="; cat /sys/kernel/mm/transparent_hugepage/enabled 2>/dev/null || true
>   cat /sys/kernel/mm/transparent_hugepage/defrag 2>/dev/null || true
>   echo "== Isolation =="; cat /sys/devices/system/cpu/isolated 2>/dev/null || true
>   cat /sys/devices/system/cpu/nohz_full 2>/dev/null || true
>   echo "== PCI réseau =="; lspci -nn | grep -Ei 'ethernet|network|infiniband' || true
>   if [ -n "$IFACE" ]; then
>     echo "== Interface $IFACE =="
>     ethtool -i "$IFACE" 2>/dev/null || true
>     ethtool -k "$IFACE" 2>/dev/null | head -40 || true
>     ethtool -l "$IFACE" 2>/dev/null || true
>     ethtool -x "$IFACE" 2>/dev/null || true
>   fi
>   echo "== IRQ =="; grep -Ei 'eth|mlx|nvme|nmi|timer' /proc/interrupts | head -40
>   echo "== Processus RT =="; ps -eo pid,psr,cls,rtprio,comm --sort=-rtprio | head -20
> } >"$OUT"
> echo "Rapport écrit dans $OUT"
> EOF
> chmod +x /tmp/audit-hft.sh
> /tmp/audit-hft.sh eth0
> ```

**Lecture pas à pas** :

1. `set -u` échoue sur une variable non définie ; `IFACE` reçoit l'interface en argument (`eth0`), `OUT` un fichier horodaté.
2. Le bloc `{ ... } >"$OUT"` redirige **toute** la sortie vers le fichier : le rapport est autoportant.
3. Chaque section rend le rapport **reproductible** : versions, topologie, boot, microcode, mitigations, fréquence, THP, isolation, NIC, IRQ, threads RT.
4. `2>/dev/null || true` évite qu'une commande absente interrompe la collecte — mais **note ce qui a échoué** : une section vide est une limite du rapport.
5. Le script **ne modifie rien** (hors création de `/tmp/audit-hft-*.txt`) ; `sudo` n'est utile que pour certaines lectures comme `dmidecode` ou pour `cyclictest` séparément.

### Calcul du budget

> 🛠️ **Commande — budget tick-to-trade** (remplacer les valeurs par tes p99.9 mesurés)
> ```python
> #!/usr/bin/env python3
> etages = {
>     "nic_rx": 3.0,
>     "decode": 2.0,
>     "strategie": 8.0,
>     "emission": 2.0,
>     "nic_tx": 2.0,
> }
> budget_us = 50.0
> marge_pct = 0.20
>
> somme = sum(etages.values())
> marge = somme * marge_pct
> total = somme + marge
> for nom, valeur in etages.items():
>     print(f"{nom:12s} {valeur:6.1f} us  ({valeur / budget_us:.1%})")
> print(f"sous-total mesuré : {somme:.1f} us")
> print(f"marge             : {marge:.1f} us ({marge_pct:.0%})")
> print(f"total avec marge  : {total:.1f} us")
> print(f"budget            : {budget_us:.1f} us")
> print(f"disponible        : {budget_us - total:.1f} us")
> if total > budget_us:
>     print("ALERTE : le budget est dépassé, réduire ou déporter un étage")
> ```

**Lecture** : avec les valeurs d'exemple, le sous-total vaut **17,0 µs**, la marge de 20 % vaut **3,4 µs**, le total **20,4 µs**, et il reste **29,6 µs** sur un budget de 50 µs. Remplace les valeurs par tes **p99.9** et garde les brutes pour recalculer. Si le total dépasse le budget, revois d'abord **la marge et les étages d'architecture** avant d'optimiser le code ligne par ligne.

### Dépannage du TP

| Symptôme | Cause probable | Correction |
|---|---|---|
| `dmidecode`/`ethtool` refusent | droits insuffisants | utiliser `sudo` sur machine de test ; ne pas élargir les droits en production |
| Budget incohérent avec les mesures | horodatages biaisés, étages mal définis, charge irréaliste | revoir les points de mesure, synchroniser les horloges, randomiser |
| Pics non expliqués | IRQ, throttling, hyperviseur, autre service | corréler avec `ftrace`/`turbostat`/monitoring, isoler davantage |
| Impossible d'isoler (VM) | hyperviseur, co-tenants | documenter la limite, utiliser une machine physique pour les mesures de référence |
| Résultats non reproductibles | fréquence, cache, charge de fond, ordre des tests | fixer la fréquence, A/B/B/A, plusieurs runs, documenter l'environnement |

**Pourquoi tant insister sur la reproductibilité ?** Un audit est relu des mois plus tard, après un changement de firmware, de noyau ou de charge : « pourquoi cette machine était-elle plus lente en mars qu'en janvier ? ». Un rapport qui ne contient que « p99 = 12 µs » ne permet pas de répondre ; BIOS, microcode, `/proc/cmdline`, gouverneur, topologie NUMA, versions, charge exacte et commandes le permettent. Conserve les **données brutes**, utiles si la métrique change. Méfie-toi de deux pièges : mesurer une machine **propre** puis déployer sur une machine qui exécute supervision, sauvegardes et collecteur sur les mêmes cœurs ; et conclure sur **un seul run** (un p99.9 sur 30 minutes peut être dominé par un ou deux événements). Indique durée, nombre d'événements, nombre de runs et écart observé. Priorise par **impact mesuré et coût opérationnel** : corriger des pics de 5 ms dus à une IRQ mal routée passe avant un gain de 2 % sur le p50 qui ajoute un service à maintenir.

### ⚠️ Commandes système : risques, valeurs par défaut et rollback

Le TP 6 est un **audit en lecture** : il ne modifie pas la configuration. Les réglages ci-dessous sont ceux que l'audit peut conduire à discuter ; **ne les applique jamais en production sans mesure, sans périmètre et sans plan de retour**.

| Réglage évoqué | Commande / emplacement | Risque | Valeur par défaut et rollback |
|---|---|---|---|
| Gouverneur de fréquence | `cpupower frequency-set -g performance` | chauffe, consommation, baisse du turbo selon l'enveloppe ; peut être écrasé par `tuned` | relever le gouverneur initial (`cpupower frequency-info`, `scaling_governor`) ; rollback : remettre ce gouverneur ou `systemctl restart tuned` |
| Turbo | `/sys/devices/system/cpu/intel_pstate/no_turbo`, BIOS | perte de performance en pointe, changement thermique | relever la valeur initiale ; rollback : réécrire la valeur ou restaurer le réglage BIOS |
| THP | `/sys/kernel/mm/transparent_hugepage/enabled`, `defrag` | pics de compaction, `khugepaged`, fragmentation, compte dans le cgroup | relever la valeur active entre crochets (souvent `[madvise]`) ; rollback : réécrire la valeur relevée ; préférer `madvise` à `always` |
| `isolcpus`, `nohz_full`, `rcu_nocbs` | `/etc/default/grub` puis `update-grub` et reboot | cœur isolé sans ticks, IRQ/timers/RCU mal placés, machine moins réactive ; besoin de cœurs « housekeeping » | sauvegarder `GRUB_CMDLINE_LINUX` (`cp /etc/default/grub /etc/default/grub.bak`) ; rollback : restaurer, `update-grub`, reboot ; ne pas bricoler à distance sans accès console |
| `mitigations=off` | ligne de boot | **décision de sécurité** : expose la machine aux attaques par canaux auxiliaires ; inacceptable sur serveur multi-clients | défaut : mitigations activées (`auto`) ; rollback : retirer le paramètre et rebooter ; sur périmètre dédié, documenter et compenser |
| `irqbalance` | `systemctl stop/disable irqbalance` | IRQ qui s'accumulent sur un cœur, oubli de routage manuel | relevé : `systemctl status irqbalance` ; rollback : `systemctl enable --now irqbalance` ; pour une IRQ donnée, lire puis restaurer `/proc/irq/<N>/smp_affinity_list` |
| `numa_balancing` | `sysctl -w kernel.numa_balancing=0` ou `/proc/sys/kernel/numa_balancing` | pages qui ne migrent plus vers le nœud consommateur, remote access | défaut généralement `1` ; rollback : réécrire `1` (ou la valeur relevée) ; persistance dans `/etc/sysctl.d/` à retirer |
| `vm.swappiness` | `sysctl -w vm.swappiness=…` | swap agressif ou absence de swap sous pression | défaut courant `60` ; rollback : remettre la valeur relevée ; ne pas désactiver le swap « pour voir » |
| `irqbalance`/services de supervision | `systemctl disable …` | perte de supervision, de sécurité ou de mise à jour | ne désactive jamais sans inventaire ; rollback : `systemctl enable --now <service>` |
| `cyclictest` (charge de test) | `cyclictest -t 1 -p 80 -a <cpu> -m -n -D 60` | charge temps réel sur le cœur ciblé, fausse les mesures voisines | machine de test uniquement ; rollback : `Ctrl-C` ou borne `-D` |
| MSR, C-states profonds, SMT | `wrmsr`/`rdmsr`, BIOS/UEFI | crash, perte de fonctionnalité, risque sécurité (SMT), perte de certification | **hors périmètre du TP** ; réservé à une machine de test dédiée ; noter la valeur BIOS d'origine et la restaurer physiquement |

> ⚠️ **Piège classique** : un audit qui recommande dix réglages d'un coup ne permet plus d'attribuer le gain à un levier. Applique **un changement à la fois**, mesure avant/après avec la même charge et la même horloge, et conserve le rollback à portée de main.

---

## 10.4 Exploitation, validation et sécurité

### Déploiement et vérification post-démarrage

Déploie des **versions reproductibles** : binaire, bibliothèques, configuration, modèle de CPU, noyau, firmware. Le déploiement est automatisé, testé, et possède un **rollback**. Après chaque démarrage, un script vérifie avant d'autoriser la connexion au marché : cœurs critiques **isolés** et threads **épinglés** dessus ; pages critiques **résidentes et verrouillées** (`mlock`) ; buffers sur le **bon nœud NUMA** ; IRQ de la NIC **hors** du cœur critique ; fréquence dans la plage attendue et C-states profonds désactivés ; mitigations conformes à la politique documentée ; horloge synchronisée dans la tolérance.

Chaque vérification renvoie un **code de sortie non nul** en cas d'écart, et le déploiement **refuse de démarrer en trading** tant que les vérifications bloquantes ne sont pas passées. Pour un rollout, procède par **canari** (une machine ou un flux secondaire), compare les distributions de latence et les compteurs avec la version précédente, et garde un retour arrière simple. Un changement de **BIOS ou de microcode** est un changement de version à part entière : il peut modifier fréquences, mitigations et même la topologie NUMA exposée, et se teste avec le même protocole.

### Supervision et incidents

Surveille des **indicateurs par cœur** (latence, occupation, pertes, profondeur des files) et la **santé système** (température, fréquence, throttling, erreurs NIC, drops), avec des **alertes sur dérives et seuils**. Les métriques sont collectées **hors des cœurs critiques** (thread dédié, carte dédiée, push asynchrone) et leur coût est mesuré. Les **logs** sont structurés, limités en volume, **jamais de secrets** ; les journaux d'audit sont intègres et horodatés.

**Gestion des incidents** : procédures de désactivation, de passage en mode sûr, de réconciliation, de redémarrage et de post-mortem. Conserve le minimum de traces nécessaires (échantillons, compteurs, journaux d'événements) sans stocker de données sensibles inutiles. Le temps passé à réagir à un incident coûte souvent plus cher qu'une micro-optimisation.

### Validation, risque et sécurité

- **Validation** : tests de charge, injection de pannes, test de rollback, comparaison avec la baseline. La validation fait partie de l'architecture au même titre que le choix du parseur.
- **Sécurité et latence s'arbitrent explicitement** : désactiver une mitigation, le SMT ou un C-state peut gagner des microsecondes mais change le risque et la stabilité. Documente la décision, le périmètre, la compensation et la date de réexamen.
- **Kernel bypass et moindre privilège** : ces chemins contournent parfois le pare-feu et les outils d'observation ; isole le serveur au niveau réseau, restreins l'accès aux devices et aux pilotes, n'ouvre pas de droits « pour dépanner ». Utilise des firmwares signés et testés avant généralisation.
- **Pistes avancées** : FPGA/NIC programmable pour le parsing et le pré-traitement, timestamps matériels, kernel bypass, tuning du bus et de la mémoire, placement des IRQ et des flows, `SCHED_DEADLINE` pour des tâches périodiques, cohérence de bout en bout avec le risque et les référentiels. Chaque piste se justifie par un **gain mesuré** et un **coût opérationnel maîtrisé**.

---

## 10.5 Les pièges du module 10

| Piège | Réalité |
|---|---|
| « Un budget théorique suffit » | il faut mesurer chaque étage sur la plateforme et ajouter des marges pour les rafales, IRQ et défauts de page |
| « Le p99.9 du total est la somme des p99.9 des étages » | faux en général : les queues se corrèlent plus ou moins ; seule la mesure de bout en bout tranche |
| « Tick-to-trade et order-to-ack, c'est pareil » | non : l'order-to-ack inclut l'aller-retour réseau et la file du venue (dizaines à centaines de µs) |
| « Une file plus longue absorbe la rafale » | elle repousse le problème et ajoute de la latence de queue et de la pression cache |
| « Un log synchrone, c'est plus sûr » | I/O, verrous et copies bloquent le thread critique ; la journalisation va hors hot path, avec une politique explicite si l'anneau est plein |
| « On allouera à la demande » | `malloc`, `mmap`, `munmap`, `fork`, exceptions et I/O dans le hot path créent défauts de page, compaction, shootdowns et verrous |
| « La machine de test propre représente la production » | supervision, sauvegardes et collecteurs tournent sur les mêmes cœurs en production |
| « Un run suffit » | un p99.9 sur 30 minutes peut être dominé par un ou deux événements ; répète et rapporte l'écart |
| « On optimise d'abord, on mesurera après » | sans budget mesuré, on ne sait ni où agir ni si le gain est réel |
| « Le kernel bypass, c'est toujours mieux » | complexité, contraintes matérielles et angles morts d'observabilité ; décide par la mesure |
| « On désactive les mitigations pour gagner 5 % » | décision de sécurité : non sur un serveur multi-clients ; sur périmètre dédié, documente et compense |
| « La supervision peut tourner sur le cœur critique » | son coût est réel et variable ; collecte depuis un cœur ou une carte dédiés |
| « La latence passe avant la correction » | perdre un message ou appliquer deux fois un ordre coûte plus cher qu'un pic de latence |

---

## 🧠 Vérifie ta compréhension

1. Pourquoi un budget de latence doit-il être mesuré étage par étage plutôt que global ?
<details><summary>Voir la réponse</summary>

Parce qu'un budget global ne dit pas où agir. La décomposition identifie l'étage dominant, les pics et les leviers, et permet de valider chaque hypothèse par la mesure. L'écart entre la somme des étages et le bout en bout révèle en plus un événement non comptabilisé (file, réveil, migration, I/O, biais).
</details>

2. Quels éléments du hot path doivent être absolument pré-alloués ou pré-touchés, et pourquoi ?
<details><summary>Voir la réponse</summary>

Buffers, files, structures de carnet, pools, pages de sortie, journaux. Cela évite les défauts de page, allocations, `mmap`/`munmap`, TLB shootdowns, compaction et contention au moment critique.
</details>

3. Pourquoi la journalisation synchrone dans le thread critique est-elle une mauvaise idée ?
<details><summary>Voir la réponse</summary>

Parce que l'I/O, les verrous, les copies et les syscalls introduisent des latences imprévisibles et bloquent le thread critique. La journalisation doit être asynchrone, bufferisée, hors hot path, avec récupération et durabilité gérées séparément — et une politique explicite si le buffer est plein.
</details>

4. Quels compromis implique le kernel bypass, et comment décider s'il est pertinent ?
<details><summary>Voir la réponse</summary>

Il réduit interruptions, copies et couches noyau, mais impose du matériel et des pilotes compatibles, plus de complexité, des contraintes d'isolation (huge pages, IOMMU, CPU pinnés) et des compétences d'exploitation. Il se justifie par un gain mesuré et une maîtrise opérationnelle ; sinon, une pile noyau bien réglée suffit souvent.
</details>

5. Pourquoi la colocation et le choix du switch peuvent-ils dominer les optimisations logicielles ?
<details><summary>Voir la réponse</summary>

Parce que la latence de propagation et de commutation est un plancher physique que le logiciel ne peut pas réduire. Être plus proche du venue et sur un switch à faible latence peut dominer des gains de quelques microsecondes dans le code.
</details>

6. Que doit contenir un rapport d'audit pour être reproductible ?
<details><summary>Voir la réponse</summary>

L'inventaire matériel et firmware, la configuration système, la topologie, les commandes exécutées, la charge et la durée, les résultats détaillés (distributions, compteurs, données brutes), les limites et les recommandations priorisées, le tout daté et versionné.
</details>

---

## ✅ Synthèse

- [x] Je traduis une exigence métier en **budget mesurable** par étage, avec marges, et je ne confonds pas tick-to-trade et order-to-ack.
- [x] Je connais les **huit étages** du tick-to-trade et les leviers associés.
- [x] Je conçois un pipeline avec **un écrivain par donnée**, files **bornées**, politique de saturation explicite et **séparation chaud/froid**.
- [x] Je sais arbitrer **kernel bypass vs pile noyau** par la mesure et la maîtrise opérationnelle.
- [x] Je réalise le **TP 6** : inventaire, configuration, isolation, mesure du pipeline sur 30 minutes, rapport reproductible avec données brutes.
- [x] Je prévois **vérifications post-démarrage**, déploiement canari, rollback, supervision hors cœurs critiques et gestion d'incident.
- [x] Je traite la **sécurité** (mitigations, moindre privilège, secrets, firmware) comme un arbitrage documenté, pas comme un réglage caché.
- [x] Je sais quels réglages système sont risqués, quelle valeur relever avant et comment **revenir en arrière**.

> ✅ **À retenir**
> - **Un budget mesuré, pas une intuition** : chaque étage, chaque pic, chaque marge.
> - **Hot path minimal et pré-alloué** ; tout le reste (logs, supervision, persistance) sur des chemins et des cœurs dédiés.
> - **La correction et la reprise** font partie du système ; la latence ne justifie pas de perdre des messages ou de fausser les positions.
> - **Le réseau et la colocation** fixent souvent le plancher ; optimise le logiciel en connaissance de cause.
> - **Un audit est un document daté, versionné et reproductible**, pas une capture d'écran.

> [← Module 9](10-module-9-mesure.md) · [Index](README.md) · [Examen final →](12-examen-final.md)
