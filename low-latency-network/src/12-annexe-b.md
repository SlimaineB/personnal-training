# Annexe B — Checklists et modèles

## B.1 Audit d'un serveur réseau à faible latence

**Matériel et firmware**

- [ ] Modèle CPU, sockets, cœurs/threads, SMT, microcode, topologie NUMA.
- [ ] NIC : modèle, firmware, pilote, génération PCIe, slot, nœud NUMA.
- [ ] Mémoire : canaux peuplés, vitesse, ECC, quantité, alignement.
- [ ] BIOS/UEFI : profil performance, C-states, turbo, VT-d/IOMMU, Secure Boot.
- [ ] Switches : modèle, firmware, buffers, QoS, PTP transparent clock.
- [ ] Alimentation et refroidissement : redondance, température, throttling.

**Noyau et réseau**

- [ ] `/proc/cmdline` : `isolcpus`, `nohz_full`, `rcu_nocbs`, `irqaffinity`, `intel_pstate`.
- [ ] Governor, EPP, fréquence observée sous charge, C-states.
- [ ] Affinité des IRQ NIC, stockage, timers ; `irqbalance` maîtrisé.
- [ ] Rings RX/TX, drops, erreurs, pause frames, coalescing.
- [ ] RSS/RPS/RFS/XPS, nombre de queues, répartition par cœur.
- [ ] `tcp_rmem`/`tcp_wmem`, `rmem_max`, `wmem_max`, BDP, retransmissions.
- [ ] Hugepages, THP, `mlock`, swap, `numa_balancing`.
- [ ] Horloge : PTP/NTP, sources, offset, dérive, timestamping NIC.

**Application**

- [ ] Threads épinglés, priorités, ordonnancement, mémoire verrouillée.
- [ ] Buffers pré-alloués, placement NUMA, absence d'allocation dans le hot path.
- [ ] Files bornées, backpressure, gestion des gaps et des erreurs.
- [ ] Options socket critiques, horodatage, pacing, journalisation asynchrone.
- [ ] Métriques exposées, seuils, captures déclenchées, kill switch.
- [ ] Version du binaire et de la configuration, procédure de rollback.

## B.2 Checklist de déploiement

- [ ] Binaire reproductible, empreinte publiée, dépendances vérifiées.
- [ ] Configuration versionnée et validée sur un environnement de référence.
- [ ] Firmware et BIOS identiques à la référence testée, ou écart documenté.
- [ ] NIC, queues, IRQ, NUMA, hugepages et horloge vérifiés après démarrage.
- [ ] Supervision branchée : latence, drops, offsets, files, sessions, erreurs.
- [ ] Test de charge courte et test de basculement avant ouverture.
- [ ] Rollback prêt et testé : version précédente, configuration, données.
- [ ] Fenêtre, communication, responsabilités et critères d'arrêt définis.

## B.3 Runbook d'incident « latence réseau »

1. **Qualifier** : depuis quand, quel flux, quel percentile, quel impact, quels changements récents.
2. **Sécuriser** : kill switch si nécessaire, préserver les journaux, éviter les captures lourdes non bornées.
3. **Collecter** : compteurs NIC/kernel, `ss -ti`, `/proc/interrupts`, `perf stat` court, offset PTP, état des switches.
4. **Localiser** : réseau, NIC/PCIe, IRQ/ordonnanceur, mémoire/NUMA, application, horloge, mesure biaisée.
5. **Tester une hypothèse** : un changement à la fois, comparer à une baseline, mesurer le p99 et les drops.
6. **Corriger ou mitiger** : rollback, ajustement de configuration, redémarrage contrôlé, routage de secours.
7. **Clore** : cause racine, chronologie, impact, actions, prévention, mise à jour du runbook.

## B.4 Modèle de rapport de mesure

```text
Titre :
Date / auteur / commit :
Question :
Hypothèse :

Environnement
- CPU, microcode, BIOS, noyau, NIC, firmware, pilote
- Topologie NUMA, SMT, PCIe, switches
- Configuration : isolcpus, nohz_full, IRQ, rings, coalescing, PTP

Charge
- Type de trafic, taille des messages, débit moyen/pointe, rafales
- Durée, warm-up, nombre de runs, générateur

Protocole
- Points de mesure, horloge, timestamping, ordre des variantes
- Outils et surcoût estimé

Résultats
- p50, p95, p99, p999, max par étage et de bout en bout
- Débit, drops, retransmissions, occupation des files
- CPU, fréquence, température, offsets PTP

Interprétation
- Gain/perte, variance run-to-run, limites, risques
- Décision et prochaine expérience
```
