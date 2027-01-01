# Annexe B : Checklists et modèles

<!-- ESSENTIEL:DEBUT -->
## En bref

**Matériel et firmware** - [ ] Modèle CPU exact, nombre de cœurs/threads, SMT actif ou non, microcode, révision.
- [ ] Nombre de sockets, topologie NUMA (`numactl -H`), mode NPS/SNC, distances.
- [ ] Fréquence de base, fréquence maximale, enveloppe thermique, refroidissement.
- [ ] Mémoire : quantité, canaux peuplés, vitesse, erreurs ECC, alignement des barrettes.
- [ ] Cartes réseau : modèle, firmware, pilote, interface PCIe (socket/CCD), SR-IOV/VF.
- [ ] BIOS/UEFI : version, profil d'alimentation, turbo, C-states, SMT, VT-d/IOMMU, Secure Boot, ventilation.
- [ ] Accès BMC/IPMI : réseau dédié, authentification forte, journalisation, firmware à jour.

## Parcours du chapitre

- B.1 Checklist d'audit d'un serveur de latence
- B.2 Checklist de déploiement
- B.3 Runbook d'incident « pics de latence »
- B.4 Modèle de rapport de mesure
- B.5 Modèle de budget tick-to-trade
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## B.1 Checklist d'audit d'un serveur de latence

**Matériel et firmware**

- [ ] Modèle CPU exact, nombre de cœurs/threads, SMT actif ou non, microcode, révision.
- [ ] Nombre de sockets, topologie NUMA (`numactl -H`), mode NPS/SNC, distances.
- [ ] Fréquence de base, fréquence maximale, enveloppe thermique, refroidissement.
- [ ] Mémoire : quantité, canaux peuplés, vitesse, erreurs ECC, alignement des barrettes.
- [ ] Cartes réseau : modèle, firmware, pilote, interface PCIe (socket/CCD), SR-IOV/VF.
- [ ] BIOS/UEFI : version, profil d'alimentation, turbo, C-states, SMT, VT-d/IOMMU, Secure Boot, ventilation.
- [ ] Accès BMC/IPMI : réseau dédié, authentification forte, journalisation, firmware à jour.

**Noyau et système**

- [ ] Version du noyau, paramètres de boot (`/proc/cmdline`), `isolcpus`, `nohz_full`, `rcu_nocbs`, `irqaffinity`, C-states.
- [ ] Governor, `intel_pstate`/`amd-pstate`, EPP, turbo, fréquence observée sous charge.
- [ ] THP (mode, defrag), `khugepaged`, HugePages (pool total/libre/par nœud), overcommit.
- [ ] Swap activé ? `swappiness`, `mlock` limites (`RLIMIT_MEMLOCK`, systemd), `numa_balancing`.
- [ ] `irqbalance` actif ou configuré ; affinité des IRQ de la NIC, du stockage, des timers.
- [ ] Tâches système et kthreads susceptibles de s'exécuter sur les cœurs critiques.
- [ ] Profils `tuned`, limites systemd, services non essentiels désactivés.
- [ ] Journalisation, sauvegardes, supervision : coût et placement.
- [ ] État des mitigations CPU, politique de sécurité, mises à jour.

**Application**

- [ ] Affinité des threads, priorités, politique d'ordonnancement, `mlock`.
- [ ] Placement NUMA des buffers, first-touch, pools pré-alloués, absence d'allocation dynamique dans le hot path.
- [ ] Taille et alignement des structures chaudes, absence de false sharing, files SPSC bornées.
- [ ] Appels système sur le hot path, E/S, logs, exceptions, verrous.
- [ ] Horodatage, mesure bout en bout, coordinated omission, warm-up, gestion des pics.
- [ ] Mécanisme de backpressure, reprise, réconciliation, limites de risque.
- [ ] Plan de déploiement/rollback, version du binaire et de la configuration, tests post-démarrage.

## B.2 Checklist de déploiement

- [ ] Binaire reproductible, empreinte publiée, dépendances vérifiées.
- [ ] Configuration versionnée et validée (fréquence, isolation, THP, IRQ, limites).
- [ ] BIOS/firmware identique à la référence testée (ou écart documenté).
- [ ] Démarrage : services essentiels seuls, affinité vérifiée, mémoire verrouillée, pages pré-touchées, warm-up effectué.
- [ ] Vérifications post-démarrage automatisées : `taskset -pc`, `mlock`, `numastat`, `/proc/interrupts`, horloge, files, connexions.
- [ ] Supervision branchée : latences, pertes, files, température, fréquence, erreurs NIC.
- [ ] Rollback prêt : version précédente, configuration précédente, procédure testée.
- [ ] Fenêtre de déploiement, communication, responsabilités.

## B.3 Runbook d'incident « pics de latence »

1. **Qualifier** : depuis quand, à quelle fréquence, quelle métrique, quel impact (ordres retardés/rejetés, perte, dégradation), corréler avec les changements récents.
2. **Sécuriser** : si un risque de trading existe, appliquer la politique de mode sûr/préserver les journaux et les traces minimales.
3. **Collecter sans aggraver** : métriques agrégées par cœur, `turbostat`, `perf stat` court, `trace-cmd`/`bpftrace` ciblé, `dmesg`, état réseau, sans lancer de profileur lourd sur le hot path.
4. **Identifier la couche** : réseau/venue, IRQ/ordonnanceur, fréquence/thermique, mémoire/TLB/THP, allocation, verrou, code applicatif, mesure biaisée.
5. **Hypothèse et test** : un seul changement à la fois si possible, comparer avec une baseline, répéter.
6. **Corriger/mitiger** : appliquer le correctif ou la mitigation (routage IRQ, rollback, redémarrage contrôlé, ajustement de configuration), avec validation.
7. **Clore** : cause racine, chronologie, impact, actions, prévention, mise à jour des runbooks et des tests.

## B.4 Modèle de rapport de mesure

```text
Titre :
Date / auteur / commit :
Question :
Hypothèse :

Environnement
- Machine / VM, CPU, microcode, BIOS, noyau, versions des bibliothèques
- Topologie NUMA, SMT, NIC, pilotes
- Configuration : governor, turbo, C-states, isolcpus/nohz_full, THP, IRQ, tuned

Charge
- Type, taille des messages, débit moyen/pointe, durée, warm-up, données

Protocole
- Points de mesure, horloge, ordonnancement des variantes, répétitions
- Outils et surcoût estimé de l'instrumentation

Résultats
- Tableaux : p50, p99, p99.9, p99.99, max par étage et de bout en bout
- Débit, pertes, occupation des files
- Compteurs CPU/mémoire/IRQ/ordonnanceur significatifs

Analyse
- Où est la queue ? Causes identifiées, hypothèses restantes
- Limites de la mesure, facteurs non contrôlés

Décision
- Action, gain observé, coût, risque, réversibilité
- Prochaine expérience
```

## B.5 Modèle de budget tick-to-trade

| Étage | p50 cible | p99 cible | p99.9 cible | Mesuré p50 | Mesuré p99 | Mesuré p99.9 | Écart / cause |
|---|---|---|---|---|---|---|---|
| Propagation + switch | | | | | | | |
| Réception NIC | | | | | | | |
| Décodage | | | | | | | |
| Carnet / état | | | | | | | |
| Décision / risque | | | | | | | |
| Encodage + émission | | | | | | | |
| **Bout en bout** | | | | | | | |

Règles : les cibles par étage ne s'additionnent pas arithmétiquement pour donner un percentile global ; mesurez toujours le total de bout en bout. Laissez une marge explicite pour les rafales, les événements système et la variabilité matérielle. Documentez la définition exacte des points de mesure (timestamp matériel NIC, timestamp logiciel, etc.).
<!-- DETAIL:FIN -->
