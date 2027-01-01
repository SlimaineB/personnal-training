# Annexe B : Checklists et modèles

<!-- ESSENTIEL:DEBUT -->
## En bref

**Matériel et firmware** - [ ] Modèle CPU, sockets, cœurs/threads, SMT, microcode, topologie NUMA.
- [ ] NIC : modèle, firmware, pilote, génération PCIe, slot, nœud NUMA.
- [ ] Mémoire : canaux peuplés, vitesse, ECC, quantité, alignement.
- [ ] BIOS/UEFI : profil performance, C-states, turbo, VT-d/IOMMU, Secure Boot.
- [ ] Switches : modèle, firmware, buffers, QoS, PTP transparent clock.
- [ ] Alimentation et refroidissement : redondance, température, throttling.

## Parcours du chapitre

- B.1 Audit d'un serveur réseau à faible latence
- B.2 Checklist de déploiement
- B.3 Runbook d'incident « latence réseau »
- B.4 Modèle de rapport de mesure
- B.5 Checklist sécurité et isolation
- B.6 Checklist capacité et benchmark
- B.7 Checklist capture et diagnostic
- B.8 Checklist go-live et migration
- B.9 Matrice de diagnostic rapide
- B.10 Modèle de post-mortem
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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

## B.5 Checklist sécurité et isolation

- [ ] Modèle de menace à jour : actifs, acteurs, frontières, risques résiduels acceptés.
- [ ] Comptes dédiés, capabilities minimales, `NoNewPrivileges`, `ProtectSystem`, `ProtectHome`.
- [ ] Profil seccomp/AppArmor testé au démarrage, sous charge et pendant la rotation des logs.
- [ ] IOMMU activé et vérifié, groupes VFIO cohérents, accès DMA documenté.
- [ ] Plan data et management séparés (VLAN/VRF ou physique), deny par défaut, trafic sortant filtré.
- [ ] Secrets dans un coffre/KMS, jamais dans l'environnement, les arguments ou les logs ; rotation testée.
- [ ] Sessions authentifiées, mTLS ou réseau dédié, certificats renouvelables, révocation testée.
- [ ] Journal d'audit asynchrone borné, horodaté, protégé en écriture, rétention définie.
- [ ] Dépendances et firmware épinglés, SBOM, signatures, build reproductible, CI isolé.
- [ ] Kill switch indépendant, testé hors production, délai de déclenchement mesuré et documenté.
- [ ] Limites de débit, tailles maximales de message, timeouts, files bornées, mode dégradé.
- [ ] Procédure d'incident sécurité : contenir, préserver les preuves, révoquer, rétablir, post-mortem.

## B.6 Checklist capacité et benchmark

- [ ] Question et critères d'acceptation écrits avant le test.
- [ ] Charge ouverte ou fermée choisie et justifiée ; coordinated omission corrigée si la charge est ouverte.
- [ ] Générateur dimensionné, épinglé, horloge synchronisée, débit d'émission vérifié.
- [ ] Warmup, durée, nombre de runs, ordre des variantes et périodes de repos définis.
- [ ] Config complète versionnée : code, kernel, firmware, BIOS, NIC, pilotes, sysctl, topology.
- [ ] Mesures par étage et par cœur/queue, pas seulement de bout en bout.
- [ ] Percentiles p50/p95/p99/p999, max, taux de dépassement, nombre d'échantillons publiés.
- [ ] Drops NIC/kernel/socket/app, retransmissions, files, CPU, fréquence, mémoire, offset PTP.
- [ ] Validation statistique : variance run-to-run, intervalle de confiance, outliers expliqués.
- [ ] Test de saturation avec paliers, critères d'arrêt automatiques, retour à la baseline vérifié.
- [ ] Soak test de durée suffisante : fuites, descripteurs, logs, température, dérive d'horloge.
- [ ] Mode dégradé testé (perte d'un pair/lien) et capacité restante mesurée.
- [ ] Rapport archivé avec limites, risques et décision de capacité sûre.

## B.7 Checklist capture et diagnostic

- [ ] Question de diagnostic formulée et hypothèse à tester écrite.
- [ ] Capture déclenchée, filtrée au plus tôt, snaplen adapté, durée et taille bornées.
- [ ] Disque dédié, espace libre surveillé, arrêt automatique en cas de saturation.
- [ ] Source de timestamp vérifiée (`ethtool -T`, options de capture, domaine PTP).
- [ ] Données sensibles identifiées : chiffrement, accès, rétention, suppression planifiée.
- [ ] Compteurs NIC/kernel/socket collectés avant et pendant la capture.
- [ ] Expérience témoin avec et sans instrumentation pour mesurer le surcoût.
- [ ] Analyse séparée des drops, retards, pertes et attentes applicatives.
- [ ] Chronologie et conclusion consignées avec les commandes exactes.

## B.8 Checklist go-live et migration

- [ ] Dossier de conception et ADR à jour, revue de conception signée.
- [ ] Preuves d'acceptation complètes : p99, drops, PTP, basculement, rollback, sécurité, runbook.
- [ ] Runbook testé par une personne non auteur ; contacts et escalade à jour.
- [ ] Plan de migration par phases avec critères de passage et de rollback par phase.
- [ ] Capacité de la phase suivante vérifiée ; mode dégradé et capacité restante connus.
- [ ] Fenêtre de changement, communication, rôles et critères d'arrêt définis.
- [ ] Sauvegarde/export de la configuration précédente et procédure de restauration testée.
- [ ] Supervision et alertes actives avant l'ouverture du trafic.
- [ ] Réconciliation des ordres et des positions prévue pendant et après la bascule.
- [ ] Revue post-mise en production planifiée (J+1, J+7) avec métriques de stabilité.

## B.9 Matrice de diagnostic rapide

| Symptôme | Hypothèses prioritaires | Vérifications immédiates | Action de stabilisation |
|---|---|---|---|
| p99 ↑, p50 stable | Queue, coalescing, réveil, verrou, GC | Profondeur de file, `perf sched`, coalescing, logs | Réduire charge ou basculer, ne pas redémarrer |
| Gaps de séquence | Perte switch/multicast, filtre, buffer app | `ethtool -S`, compteurs switch, séquences, `ss` | Activer récupération/snapshot, isoler le flux |
| Drops NIC | Ring trop petit, rafale, pause, NAPI | `ethtool -g`, `softnet_stat`, IRQ, pause | Répartir les flux, ajuster ring/budget, vérifier switch |
| CPU 100 % sur un cœur | IRQ concentrées, RSS, capture, supervision | `/proc/interrupts`, `mpstat -P ALL`, `ps` | Déplacer IRQ/capture, isoler les cœurs |
| Retards périodiques | Timer, GC, log, collecte, snapshot | Périodicité, traces, `perf`, journaux | Désactiver la tâche périodique ou la déporter |
| Offset PTP élevé | Grandmaster, holdover, réseau, charge | `pmc`, `chronyc`, logs PTP | Basculer source, passer en holdover, suspendre décisions |
| Session FIX interrompue | Réseau, timeout, mTLS, exchange | `ss -ti`, logs session, handshake | Rétablir session, vérifier ordres en vol |
| Latence qui monte avec la charge | Bufferbloat, file non bornée | Buffers, queue, BDP, RTT | Réduire buffer, activer backpressure |

## B.10 Modèle de post-mortem

```text
Titre / date / sévérité / incident commander :
Résumé en 5 lignes :
Impact : durée, flux, ordres, données, conformité, clients :
Détection : quand, par quel signal, délai de qualification :
Chronologie horodatée (détection, décisions, actions, communications, retour) :
Cause déclenchante :
Facteurs contributifs (technique, processus, organisation, outillage) :
Ce qui a fonctionné :
Ce qui a manqué :
Actions : description, propriétaire, échéance, test de vérification :
Risques résiduels et suivi :
```

Un post-mortem doit être relu par les participants et par une personne extérieure au projet. Les actions sont suivies dans un registre unique avec un statut ; une action non testée n'est pas close. Liez chaque action à une modification du runbook, de la conception, des tests ou de la supervision.
<!-- DETAIL:FIN -->
