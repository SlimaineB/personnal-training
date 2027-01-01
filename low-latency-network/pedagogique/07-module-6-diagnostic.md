# Module 6 — Capture, observabilité et diagnostic

> [← Module 5](06-module-5-ptp.md) · [Index](README.md) · [Module 7 →](08-module-7-architecture.md)

## 📖 Leçon du jour

Ton système a un p99 qui monte. Est-ce le ring NIC, le softirq, TCP, ta file applicative, le switch ou l'horloge ? Personne ne peut répondre en regardant un seul compteur. Ce module t'apprend à mener l'enquête **comme un détective** : partir du symptôme, choisir l'instrument qui éclaire chaque étage, sans que l'instrument lui-même ne crée le problème.

**Durée** : 4 h · **Atelier associé** : analyse d'une trace synthétique.

---

## 🕵️ 1. Le problème : un symptôme, plusieurs suspects

Deux principes avant tout outil :

1. **Le symptôme n'est pas la cause.** Un drop NIC, un p99 applicatif et un timestamp bizarre peuvent décrire le même incident à trois endroits différents. Il faut les relier par une **horloge commune** et une **même fenêtre de temps**.
2. **Observer change le système.** Une capture complète, un `perf` à 1 000 Hz ou un `bpftrace` qui imprime par paquet consomme du CPU, de la mémoire et de la bande passante. Une capture peut **créer** la latence que tu cherches.

> **L'analogie du prof :** tu es médecin. Le symptôme est « le patient est essoufflé ». Tu ne fais pas tout de suite un scanner corps entier : tu prends le pouls, la tension, tu écoutes les poumons, puis tu cibles. En réseau, chaque étage a son « pouls » : compteurs NIC, `softnet_stat`, `ss`, métriques applicatives, offset PTP.

### Le bon réflexe : du moins coûteux au plus intrusif

```mermaid
flowchart TD
    S["Symptôme<br/>p99, drops, gaps, latence"] --> A["Compteurs NIC<br/>ethtool -S, ethtool -g"]
    A --> B["Compteurs noyau<br/>softnet_stat, ss, nstat"]
    B --> C["Métriques applicatives<br/>files, timestamps, histogrammes"]
    C --> D["Trace ciblée<br/>perf, ftrace, eBPF"]
    D --> E["Capture bornée<br/>tcpdump/tshark, filtre + durée"]
    E --> F["Hypothèse → test → décision"]
    A -.->|"coût quasi nul, toujours actif"| A
    E -.->|"coût élevé, déclenchée"| E
    style A fill:#e6f7f7,stroke:#0e7c86
    style B fill:#e6f7f7,stroke:#0e7c86
    style E fill:#fff7e8,stroke:#9a5b06
```

![Du symptôme à la preuve : les instruments du diagnostic](diagrams/diagnostic.svg)

---

## 🧱 2. Les niveaux d'observabilité et leur coût

| Couche | Ce qu'elle prouve | Coût typique | Fréquence | Rétention |
|--------|-------------------|--------------|-----------|-----------|
| Physique / NIC | trame reçue, CRC, pause, lien | quasi nul | 1–10 s | semaines |
| Ring / pilote | débit accepté, drops, coalescing, NAPI | faible | 1–10 s | semaines |
| Kernel / socket | files, retransmissions, RTT, erreurs | faible à moyen | 1–10 s | jours |
| Application | latence par étage, gaps, profondeur de file | moyen | 100 ms–1 s | jours |
| Trace ponctuelle | chemin exact d'un paquet ou d'un échec | moyen à élevé | déclenchée | heures |
| Capture paquets | contenu, séquence, timing fin | élevé | déclenchée, bornée | minutes |

### Budget d'instrumentation

Sur un cœur à 3,2 GHz, on peut viser :

- **< 0,5 % CPU** pour les compteurs permanents ;
- **< 2 % CPU** pour un échantillonnage `perf` à 99 Hz pendant un diagnostic ;
- **5 à 15 % CPU** ponctuellement pour une capture complète déclenchée, sur un serveur dédié ou une fenêtre courte.

Ces valeurs se **mesurent** en comparant débit et p99 avec et sans instrumentation, à charge identique. Une instrumentation non mesurée est une hypothèse.

**Trois principes anti-dérive :**

1. **Borner** chaque source : taille, durée, cardinalité des labels.
2. **Séparer** la collecte du chemin critique : buffer asynchrone, disque dédié, collecte hors bande.
3. **Corréler** par un identifiant commun : session, numéro de séquence, timestamp matériel.

---

## 🩺 3. Les compteurs : que regarder, comment les lire

### Côté NIC

```bash
ethtool -S eth0 | grep -Ei 'drop|miss|err|pause|fifo|nombuf'
ethtool -g eth0     # rings
ethtool -c eth0     # coalescing
ethtool -l eth0     # queues
ethtool -T eth0     # timestamping
ip -s link show eth0
```

| Indice | Première hypothèse | Vérification suivante |
|--------|--------------------|-----------------------|
| `rx_out_of_buffer` / `rx_missed_errors` en hausse | ring trop petit ou cœur trop lent | `ethtool -g`, affinité IRQ, `time_squeeze` |
| CRC / FCS en hausse | câble, optique, transceiver, MTU | remplacer câble/optique, vérifier température, FEC |
| Pause frames en hausse | congestion aval, buffer du switch | débits, priorités, PFC/ECN |
| `tx_dropped` / `tx_timeout` | ring Tx plein ou bloqué | `ethtool -S`, `dmesg`, `tc -s qdisc` |
| `rx_dropped` en hausse | drop dans la pile noyau | `nstat`, `ss`, mémoire, buffers socket |

> **Attention aux compteurs :** beaucoup sont des entiers 32 bits qui **débordent** (wrap) et ne sont pas lus atomiquement. Lis des **deltas** sur une fenêtre courte, pas des valeurs absolues.

### Côté noyau et socket

```bash
cat /proc/net/softnet_stat       # par CPU, en hexadécimal
nstat -az                        # delta des compteurs réseau
ss -tin                          # par socket : rtt, cwnd, retrans, unacked
cat /proc/net/snmp
cat /proc/net/netstat
```

| Indice | Première hypothèse | Vérification suivante |
|--------|--------------------|-----------------------|
| `dropped` (softnet) en hausse | backlog plein, CPU en retard | affinité, charge, RPS |
| `time_squeeze` en hausse | budget NAPI épuisé | débit par cœur, budget, coalescing |
| `RcvbufErrors` / drops socket | buffer applicatif plein, lecture trop lente | `ss -ti`, temps de traitement, taille de file |
| `TcpRetransSegs` en hausse | perte, congestion, MTU | `ss -ti`, compteurs NIC/switch, capture TCP ciblée |
| `ListenOverflows` / `ListenDrops` | `accept()` trop lent | `ss -lnt`, taille des files, code serveur |

### Lire `softnet_stat` sans se tromper

```bash
# Exemple : extraire les colonnes utiles de chaque CPU
awk '{printf "cpu=%d processed=%d dropped=%d time_squeeze=%d\n", NR-1, strtonum("0x"$1), strtonum("0x"$2), strtonum("0x"$3)}' /proc/net/softnet_stat
```

Le premier champ est le nombre de paquets traités, le deuxième les drops de backlog, le troisième `time_squeeze`. Prends deux instantanés à 60 s d'intervalle et regarde les deltas.

---

## 🧰 4. Capturer des paquets sans se tirer une balle dans le pied

### Calculer le volume avant de lancer

```text
volume ≈ pps × (snaplen + en-têtes de capture) × 8 bits/s
```

Exemple : 250 000 pps, snaplen 128 o, ~64 o d'en-tête de capture :

```text
250 000 × (128 + 64) × 8 ≈ 384 Mbit/s ≈ 48 Mo/s ≈ 2,9 Go/min
```

Une « capture de quelques minutes » peut remplir un disque et perturber les journaux. Avec un filtre sur un seul port et un snaplen de 64 o (en-têtes seuls), le volume chute d'un ordre de grandeur.

### Les bonnes questions avant de capturer

1. **Quel filtre ?** Le plus strict possible : port, hôte, protocole.
2. **Quel snaplen ?** 64–128 o suffisent pour les en-têtes et les numéros de séquence ; la charge utile complète seulement si l'audit l'exige.
3. **Quelle durée / taille ?** Rotation, nombre de fichiers, arrêt automatique.
4. **Où écrire ?** Disque dédié, pas celui des journaux d'audit.
5. **Qui peut lire ?** Une capture peut contenir des données sensibles.

### Capture bornée : exemple

```bash
# Exemple à adapter : filtre strict, rotation, durée, taille
tcpdump -i eth0 -nn -tttt -s 128 -B 131072 \
  -C 200 -W 5 -G 60 \
  -w /data/captures/flow_%Y%m%d_%H%M%S.pcap \
  'udp port 12345 and host 10.20.0.5'
```

- `-s 128` : snaplen ;
- `-B` : buffer kernel (KiB) ;
- `-C` : taille de rotation (Mo) ;
- `-W` : nombre de fichiers ;
- `-G` : durée par fichier (s) ;
- `-w` : écriture dans un fichier (pas stdout vers un tube lent).

Vérifie la sémantique exacte de ta version de `tcpdump`. `dumpcap` (Wireshark) gère nativement les anneaux de fichiers ; `tshark` peut n'écrire que des champs ciblés, ce qui réduit le volume et l'exposition.

### Capture ciblée et extraction de champs

```bash
# 1 000 paquets max, en-têtes visibles
tcpdump -i eth0 -nn -tttt -c 1000 'tcp port 4001'

# Champs utiles d'une trace TCP (sans le contenu)
tshark -r capture.pcap -Y 'tcp.port == 4001' \
  -T fields -e frame.time_epoch -e ip.src -e tcp.seq -e tcp.ack -e tcp.len
```

> **Critique :** ne lance jamais `tcpdump -w` **sans limite** sur un serveur de trading. Filtre, borne, nettoie.

---

## 🔬 5. `perf`, `ftrace` et eBPF : voir le noyau sans le noyer

### Ce que chaque outil voit

| Outil | Ce qu'il observe | Coût | Quand l'utiliser |
|-------|------------------|------|------------------|
| **`perf stat`** | compteurs CPU (cycles, instructions, cache-misses) | faible | mesurer un ratio, vérifier IPC |
| **`perf record` / `perf top`** | profil d'échantillons | moyen | où passe le CPU ? |
| **`ftrace` / `function_graph`** | appels et événements du noyau | moyen à très élevé | chemin d'appel ciblé, courte durée |
| **eBPF / `bpftrace`** | tracepoints, kprobes, uprobes, XDP, sockets | variable | corréler événement noyau + PID, latence par étage |
| **`perf sched`** | réveils, changements de contexte | moyen | latence de réveil, migration de thread |

### Commandes utiles

```bash
# Compteurs matériels sur 5 s
perf stat -e cycles,instructions,cache-misses -- sleep 5

# Profil à 99 Hz (commencer bas !), pid ciblé
perf record -F 99 -g -p <pid> -- sleep 10
perf report

# Réveils et migrations
perf sched latency -p <pid>
perf sched timehist -p <pid>

# eBPF : compter les appels à recvfrom par PID
bpftrace -e 'tracepoint:syscalls:sys_enter_recvfrom { @[pid] = count(); }'

# Tracepoint scheduler : voir les réveils d'un processus
bpftrace -e 'tracepoint:sched:sched_wakeup /pid == <pid>/ { @[comm] = count(); }'
```

### Les pièges de l'eBPF

- **Sonde par paquet** : une sonde sur une fonction appelée pour chaque paquet coûte **par paquet**. Sur 10 Mpps, même 100 ns = 100 % d'un cœur.
- **Cardinalité** : une map avec une clé par flux explose en mémoire. Agrège par CPU, par classe, échantillonne.
- **Fragilité** : un `kprobe` sur une fonction inline ou renommée casse silencieusement au changement de noyau. Préfère les **tracepoints stables**.
- **Perte d'événements** : un ring buffer qui déborde perd des événements et fausse l'analyse. Surveille les compteurs de perte.
- **Privilèges** : `CAP_BPF`, `CAP_PERFMON` selon la version du noyau ; le vérificateur impose des limites. Ne contourne pas ces garde-fous.

> **Flame graph :** il agrège des échantillons sur une durée. Il montre **où** le CPU passe, pas **quand** ni **pourquoi** un paquet précis a été retardé. Un pic de latence invisible sur la moyenne CPU peut venir d'un réveil, d'un verrou ou d'une IRQ : regarde les événements, pas seulement le flame graph.

---

## 🧭 6. Du symptôme à la preuve : la méthode

### Décomposer la latence en segments additifs

```text
t_phy → t_ring → t_kernel → t_socket → t_app_read → t_decision → t_tx_queue → t_wire
```

Chaque segment doit être mesurable ou borné par une hypothèse explicite. La somme doit retrouver la latence totale à quelques µs près. Un écart important révèle :

- une horloge décalée ;
- un segment manquant (proxy, switch, encapsulation) ;
- une erreur de définition.

### Les quatre familles de problèmes

| Mécanisme | Ce que ça veut dire | Ce que ça ne veut pas dire |
|-----------|---------------------|----------------------------|
| **Drop** | paquet explicitement rejeté (ring plein, buffer socket, ACL) | ce n'est pas forcément une perte réseau |
| **Perte** | paquet qui n'arrive jamais à l'application | ça peut être physique, switch, filtre, route |
| **Retard** | paquet livré mais plus tard que prévu | queue, coalescing, ordonnanceur, réveil, verrou |
| **Attente applicative** | paquet arrivé à l'heure, traité tard | backlog, parsing, GC, log synchrone, verrou |

Un « p99 élevé » peut venir de chacune de ces quatre familles. Une capture qui montre un paquet tardif **ne prouve pas** que le réseau est coupable.

### L'ordre d'investigation

1. **La trame est-elle arrivée ?** CRC/FEC, compteurs de réception.
2. **La NIC l'a-t-elle acceptée ?** `rx_out_of_buffer`, ring, pauses.
3. **Le noyau l'a-t-il traitée ?** `softnet_stat`, `time_squeeze`, IRQ, NAPI.
4. **La socket l'a-t-elle reçue ?** `ss -ti`, `RcvbufErrors`, retransmissions.
5. **L'application l'a-t-elle lue et traitée ?** temps de file, timestamps, CPU, verrous, logs.
6. **Le chemin retour / la sortie est-il en cause ?** queues Tx, pacing, sessions, ACK.

À chaque étape, note la métrique qui **confirme** ou **infirme** l'hypothèse. Ne change qu'un paramètre à la fois.

### Table signatures → premières hypothèses

| Signature observée | Où regarder d'abord | Ce que cela élimine |
|--------------------|---------------------|---------------------|
| Gaps de séquence sans drop NIC | switch, multicast, filtre, buffer app | ring NIC et CPU local si compteurs propres |
| Drops NIC avec CPU bas | ring, rafale, pause, NAPI | application et parsing |
| CPU à 100 % sur un cœur, IRQ concentrées | affinité IRQ, RSS, isolation | réseau et horloge |
| p99 élevé, p50 stable, aucun drop | queue, coalescing, réveil, verrou | perte de paquets |
| Timestamps incohérents entre deux points | source d'horloge, dérive, offset | latence réseau réelle |
| Retransmissions TCP avec RTT stable | perte amont, congestion, buffer | application seule |

---

## 📋 7. Playbooks d'incident ciblés

### Playbook 1 — p99 en hausse, débit stable, aucun drop

1. Qualifie la fenêtre et le flux touché.
2. Le p50 a-t-il bougé ? Si non, c'est la **queue** qui s'allonge, pas le traitement nominal.
3. Regarde la profondeur de file applicative, les réveils (`perf sched`), le coalescing, les IRQ, l'offset PTP.
4. Capture bornée de 10 s sur le port ciblé pour chercher un motif périodique (GC, snapshot, timer, rotation de logs, collecteur de métriques).
5. Compare avec la même heure la veille.
6. **Ne redémarre pas** avant d'avoir conservé compteurs et journaux.

### Playbook 2 — gaps de séquence sans drop NIC

1. Le flux est-il multicast ? Vérifie l'adhésion IGMP, le filtrage, le switch.
2. Côté hôte : `ethtool -S`, `softnet_stat`, filtres matériels, compteurs par file.
3. Côté application : détection de gap, politique de récupération (snapshot, replay), logs.
4. Si les gaps corrèlent la charge CPU ou une capture → problème local.
5. S'ils corrèlent un switch ou un autre abonné → problème réseau ou émetteur.

### Playbook 3 — latence qui monte avec le nombre de flux

1. Vérifie les collisions RSS : combien de flux par file ? (`ethtool -x`, compteurs par file)
2. RFS est-il saturé ? (`/proc/sys/net/core/rps_flow_cnt`)
3. Accès NUMA distants ? (`numactl -H`, placement des buffers et des IRQ)
4. Saturation PCIe ou mémoire ? (`perf stat`, bande passante, `lspci` vitesse négociée)
5. Un verrou applicatif ? (`perf record`, off-CPU, futex)

---

## 🧪 8. Atelier — analyser une trace synthétique

### Situation

Une passerelle de market data reçoit un flux UDP multicast. L'application signale des gaps de séquence de plus en plus fréquents aux heures de pointe. Voici les observations :

```text
- débit entrant : 1,1 Mpps en pointe
- CPU total : 55 %
- CPU 3 : 100 % (dont 70 % en %soft)
- IRQ eth0 : 90 % sur CPU 3
- ethtool -S : rx_missed_errors stable, rx_no_buffer_count +12 000 en 5 min
- softnet_stat CPU 3 : time_squeeze +4 500 en 5 min
- p99 applicatif : 80 µs avant, 1,8 ms en pointe
- plusieurs files RSS actives, mais 3 files sur 4 pointent vers CPU 3
- une capture tcpdump permanente tourne depuis le matin
- le buffer socket a été augmenté la veille
```

### Questions

1. Quels sont les **symptômes** et quelles sont les **causes probables** ?
2. Quelles observations sont cohérentes avec un ring NIC trop petit ? Lesquelles ne le sont pas ?
3. Que révèle `time_squeeze` ici ?
4. Pourquoi `rx_missed_errors` stable n'élimine-t-il pas un problème de ring ? Quel compteur regarder ?
5. Quel est l'effet probable de la capture permanente et du buffer socket agrandi ?
6. Propose un plan d'investigation en 5 étapes et une correction à court terme avec rollback.

<details>
<summary>Voir une correction raisonnée</summary>

**1. Symptômes vs causes.** Symptômes : gaps applicatifs, p99 80 µs → 1,8 ms, `time_squeeze`, `rx_no_buffer_count`. Cause structurelle : affinité IRQ dégradée (plusieurs files sur CPU 3), donc un seul cœur traite l'essentiel du flux ; le CPU 3 sature en softirq. Causes aggravantes probables : capture permanente, buffer socket trop grand (bufferbloat), rafales multicast, ring/NAPI sous-dimensionnés par rapport à la charge par cœur.

**2. Ring trop petit ?** Cohérent avec `rx_no_buffer_count` et `time_squeeze`. Mais `rx_missed_errors` stable suggère que les drops ne viennent pas (ou plus) de la FIFO matérielle ; le goulot est plutôt le **retard de consommation** du ring par le CPU 3. Les deux peuvent coexister.

**3. `time_squeeze`** : le budget NAPI est épuisé avant que le ring soit vide. Le cœur ne vide pas le ring assez vite, même si le débit moyen de la machine tient. C'est une signature de **saturation locale**, pas de perte réseau.

**4. `rx_missed_errors` stable** : ce compteur peut ne pas être exposé ou ne pas couvrir tous les drops selon le pilote. Regarde `rx_no_buffer_count` (qui augmente), `ethtool -S`, `softnet_stat`, et la taille réelle du ring (`ethtool -g`).

**5. Capture et buffer** : la capture permanente ajoute du CPU (sur quel cœur ?) et du disque, et peut elle-même créer des drops locaux. Le buffer socket agrandi transforme un drop en **attente** : les paquets s'accumulent, ce qui explique le p99 à 1,8 ms alors que p50 est stable.

**6. Plan d'investigation.**
1. Sauvegarder l'état : `ethtool -S`, `ethtool -g`, `ethtool -c`, `/proc/interrupts`, `softnet_stat`, `ss -ti`, `mpstat -P ALL`.
2. Arrêter ou borner la capture permanente (fenêtre courte, filtre, rotation).
3. Vérifier l'affinité et `irqbalance` ; redistribuer les IRQ sur des cœurs distincts.
4. Vérifier le ring et le coalescing ; augmenter le ring avec prudence, baisser le coalescing si le CPU suit.
5. Revenir sur le buffer socket surdimensionné, puis mesurer à charge identique.

**Correction à court terme :** répartir les IRQ (rollback : noter les valeurs d'origine), borner la capture, réduire le buffer. **À moyen terme :** isoler les cœurs, revoir le dimensionnement de la charge par file, tester le comportement en rafale, ajouter une alerte sur `time_squeeze` et le p99 par cœur.

</details>

---

## ⚠️ 9. Pièges classiques

- **Lire des compteurs absolus** au lieu de deltas.
- **Comparer deux timestamps** issus de sources d'horloge différentes.
- **Lancer une capture illimitée** pendant le pic.
- **Croire que le flame graph explique un paquet précis** : il agrège des échantillons.
- **Mettre une sonde eBPF par paquet** et créer la saturation que l'on cherche.
- **Confondre perte, drop, retard et attente applicative** : les remédiations sont différentes.
- **Changer trois paramètres à la fois** : impossible de savoir lequel a aidé.
- **Redémarrer avant de conserver les preuves**.

---

## 🧠 10. Quiz de sortie

1. Pourquoi une capture `tcpdump` permanente est-elle dangereuse sur un serveur de trading ? Quelle alternative ?
2. Un flux multicast saute des numéros de séquence sans drop NIC visible. Cite trois causes possibles et les vérifications associées.
3. Que mesure `time_squeeze` et à quel étage ?
4. Pourquoi un flame graph ne permet-il pas de dire quand un paquet a été retardé ?
5. Quelle est la différence entre un drop et une perte ? Entre un retard et une attente applicative ?
6. Pourquoi `ethtool -S` montre-t-il parfois des CRC en hausse alors que l'application ne voit rien ?
7. Pourquoi `RcvbufErrors` augmente-t-il alors que le réseau va bien ?

<details>
<summary>Voir les réponses</summary>

1. Elle consomme du CPU et du disque en continu, remplit le disque, expose des données et peut créer la latence recherchée. Alternative : compteurs permanents + capture déclenchée, filtrée, bornée en taille/durée, sur disque dédié.
2. Drop dans un switch congestionné ; filtrage/ACL ou mauvais IGMP ; buffer applicatif ou socket qui déborde ; déséquencement ; mauvaise réception/capture. Vérifier côté switch, `ethtool -S`, `softnet_stat`, compteurs applicatifs, séquences et logs.
3. Le nombre de fois où le budget de polling NAPI a été épuisé avant que le ring soit vide. C'est un indicateur de l'étage pilote/NAPI côté noyau.
4. Parce qu'il agrège des échantillons CPU sur une durée : il montre où le CPU passe, mais pas l'ordre temporel ni la cause d'un retard ponctuel.
5. Un drop est un rejet explicite (ring plein, buffer, ACL) ; une perte est un paquet qui n'arrive jamais (physique, switch, route). Un retard est un paquet livré en retard (queue, coalescing, réveil) ; une attente applicative est un paquet arrivé à l'heure mais traité tard (backlog, GC, verrou).
6. Parce que la trame a été corrompue ou rejetée au niveau physique avant d'atteindre la pile : l'application ne voit rien, mais la NIC compte l'erreur. C'est un signal câble/optique/transceiver.
7. Parce que le buffer de réception de la socket est plein ou que l'application lit trop lentement : le noyau jette les paquets qui ne peuvent pas être déposés, même si le réseau et la NIC vont bien.

</details>

---

## ✅ Ce que tu sais faire maintenant

- Choisir le niveau d'observation adapté et estimer son coût.
- Lire les compteurs NIC, `softnet_stat`, `ss`, `nstat` et les corréler.
- Dimensionner et lancer une capture bornée.
- Utiliser `perf`, `ftrace` et eBPF sans saturer la machine.
- Dérouler un playbook du symptôme à la preuve, et distinguer drop, perte, retard et attente.

> **À retenir :** un bon diagnostic est **une histoire cohérente** : même fenêtre, même horloge, une hypothèse à la fois, une preuve par étage. Les compteurs disent « quelque chose se dégrade » ; seules une trace ou une capture bornée disent « ce paquet-là, à cet étage-là ».

---

[← Module 5](06-module-5-ptp.md) · [Index](README.md) · [Module 7 →](08-module-7-architecture.md)
