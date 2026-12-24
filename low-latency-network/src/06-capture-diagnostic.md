# Module 6 — Capture, observabilité et diagnostic

> **Objectifs**
>
> - Choisir le bon niveau de capture et de métriques sans perturber le chemin critique.
> - Utiliser `tcpdump`, `tshark`, `perf`, `ftrace`, eBPF et les compteurs NIC pour localiser une latence.
> - Distinguer perte, retransmission, drop, coalescing et attente applicative.
> - Réaliser l'atelier : analyser une trace synthétique et produire un diagnostic.

**Durée** : 4 h · **Prérequis** : modules 1 à 5 · **Atelier associé** : analyse de traces.

## 6.0 Comprendre les concepts

Observer un système à faible latence est un compromis : une capture complète peut saturer le disque, le CPU et la NIC ; un échantillonnage trop agressif rate l'événement rare. La bonne stratégie est **multi-niveaux** : compteurs matériels peu coûteux en permanence, métriques kernel agrégées, traces applicatives échantillonnées, captures déclenchées sur seuil ou sur erreur. Le diagnostic doit pouvoir répondre à : le paquet est-il arrivé ? quand ? a-t-il été dropé ? combien de temps est-il resté dans chaque file ? où l'application l'a-t-elle traité ?

Les **compteurs NIC** (`ethtool -S`) révèlent les drops, erreurs, pause frames et événements de ring. Les compteurs kernel (`ss -ti`, `nstat`, `netstat -s`) montrent retransmissions, pertes, erreurs de socket et files. Les **traces** (`perf`, `ftrace`, eBPF) montrent les fonctions, les réveils et les chemins chauds. Les **captures** (`tcpdump`, `tshark`, AF_PACKET) donnent le contenu et les timestamps, mais ajoutent du coût et peuvent exposer des données sensibles.

La **capture** doit être filtrée au plus tôt (BPF), bornée en taille et en durée, et si possible écrite sur un disque dédié. Pour un flux de marché, capturez les en-têtes ou un échantillon, pas nécessairement la charge utile complète. Pour un ordre, la traçabilité peut exiger la capture complète, mais avec chiffrement et contrôle d'accès. Ne laissez pas une capture `tcpdump -w` illimitée sur un serveur de production.

Les **timestamps** de capture ont leur propre précision : `tcpdump` peut utiliser l'horloge système ou un timestamp matériel selon l'option et la plateforme. Vérifiez la source avant de conclure. Une différence de 50 µs entre deux captures peut être une différence d'horloge, pas de réseau.

## 6.1 Du symptôme à la mesure

| Symptôme | Première mesure | Piège |
|---|---|---|
| p99 élevé, moyenne correcte | histogramme, queue, drops | Regarder seulement la moyenne |
| Perte de messages | séquences, compteurs NIC/kernel | Confondre perte et retard |
| Jitter | inter-arrivée, réveils, IRQ | Capture trop lente |
| Débit plafonné | BDP, fenêtre, retransmissions | Buffer trop grand |
| Latence applicative | traces, timestamps, profilage | Mélanger les horloges |
| CPU saturé | `perf top`, flame graph, IRQ | Optimiser sans profil |

Commandes utiles (à adapter, certaines sont coûteuses) :

```bash
tcpdump -i eth0 -nn -tttt -c 1000 'udp port 12345'
tshark -i eth0 -f 'tcp port 4001' -T fields -e frame.time_epoch -e tcp.seq -e tcp.ack
ss -ti
nstat -az
perf top
perf record -g -p <pid> -- sleep 10
perf script | stackcollapse-perf.pl | flamegraph.pl > flame.svg
bpftrace -e 'tracepoint:syscalls:sys_enter_recvfrom { @[pid] = count(); }'
```

## 6.2 Atelier — Analyser une trace synthétique

**Objectif** : calculer les inter-arrivées, le jitter, les gaps de séquence et proposer un diagnostic.

```python
from __future__ import annotations

import statistics


arrivals_us = [0, 12, 23, 35, 50, 70, 95, 130, 180, 250]
sequences = [1001, 1002, 1003, 1004, 1005, 1006, 1008, 1009, 1010, 1011]
expected_interval_us = 12.0
gaps = [b - a for a, b in zip(arrivals_us, arrivals_us[1:])]
late = [gap for gap in gaps if gap > expected_interval_us * 1.5]
missing = [
    (a + 1, b - 1)
    for a, b in zip(sequences, sequences[1:])
    if b != a + 1
]
jitter_us = statistics.pstdev(gaps)
print(f"paquets={len(arrivals_us)} gaps={gaps}")
print(f"gap_max_us={max(gaps)} jitter_us={jitter_us:.2f} retards={late}")
print(f"sequences_manquantes={missing}")
print(f"diagnostic={'gap de sequence' if missing else 'latence'}")
```

**Travail demandé** :

1. Pourquoi un gap de séquence est-il plus grave qu'une arrivée tardive pour un flux de market data ? Que doit faire l'application ?
2. Ajoutez un timestamp matériel et un timestamp applicatif ; comment calculer la latence d'ingestion et la latence de traitement ?
3. Le jitter augmente mais les gaps sont stables. Quelles causes privilégiez-vous : réseau, IRQ, ordonnanceur, application ?
4. Proposez une politique de capture pour un flux d'ordres et un flux de market data. Quelles données masquez-vous ?
5. Comment vérifier que la capture elle-même ne crée pas la latence observée ?

**Résultat attendu** : `paquets=10 gaps=[12, 11, 12, 15, 20, 25, 35, 50, 70]`, `gap_max_us=70 jitter_us=19.26 retards=[20, 25, 35, 50, 70]`, `sequences_manquantes=[(1007, 1007)]`, `diagnostic=gap de sequence`. Le jitter et les retards indiquent une perturbation à partir du paquet 6 ; le gap de séquence confirme une perte.

### Dépannage

- **Capture vide** : filtre trop restrictif, interface incorrecte ou trafic sur un autre namespace.
- **Timestamps incohérents** : source d'horloge différente entre capture et application.
- **Capture qui sature le CPU** : filtre BPF plus strict, snaplen réduit, écriture disque dédiée, échantillonnage.

## 6.3 Quiz

1. Pourquoi faut-il plusieurs niveaux d'observation ?
2. Quels compteurs distinguent un drop NIC d'une perte applicative ?
3. Pourquoi les timestamps de capture peuvent-ils induire en erreur ?
4. Quand une capture complète est-elle justifiée, et comment la protéger ?
5. Que révèle un flame graph qu'un compteur global ne montre pas ?

> **À retenir**
> Diagnostiquez du **symptôme vers la mesure** : compteurs, queues, traces, captures. Filtrez tôt, bornez le coût, vérifiez les horloges et ne confondez jamais perte, retard et attente applicative.
