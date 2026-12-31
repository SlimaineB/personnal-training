# 🎓 Low-Latency Networking & Kernel Bypass — Résumé pédagogique illustré

> **Bienvenue !** Cette formation pédagogique accompagne le cours [**Low-Latency Networking & Kernel Bypass en pratique**](../index.html), réécrit comme si un prof expliquait à un élève — avec des schémas, des analogies, des exemples chiffrés et des exercices.

---

## 📂 Contenu du dossier

| # | Fichier | Chapitre du cours | Ce que tu y trouves |
|---|---------|-------------------|---------------------|
| 0 | [01-preliminaires.md](01-preliminaires.md) | Chapitre 0 — Préliminaires | Trajet d'un paquet, vocabulaire, unités (bps/pps/BDP), NIC/DMA/PCIe, RSS/IRQ/NAPI, noyau, mémoire, kernel bypass en une page, outils |
| 1 | [02-module-1-budget-latence.md](02-module-1-budget-latence.md) | Module 1 | Service vs attente, p99, loi de Little, théorie des files, budget de latence, mesure honnête |
| 2 | [03-module-2-nic-pcie-irq.md](03-module-2-nic-pcie-irq.md) | Module 2 | Rings et drops, RSS/RPS/RFS/XPS, IRQ/MSI-X, NAPI, coalescing, busy polling, NUMA, PCIe, IOMMU |
| 3 | [04-module-3-tcp-udp.md](04-module-3-tcp-udp.md) | Module 3 | TCP vs UDP, handshake, BDP, congestion, options socket, Nagle, agrégation, MTU, diagnostic |
| 4 | [05-module-4-kernel-bypass.md](05-module-4-kernel-bypass.md) | Module 4 | DPDK, AF_XDP, RDMA/RoCE, Onload, eBPF/XDP, io_uring, poll mode, hugepages, mempool |
| 5 | [06-module-5-ptp.md](06-module-5-ptp.md) | Module 5 | TSC, MONOTONIC, REALTIME, PHC, PTP, offset, dérive, leap seconds, smearing |
| 6 | [07-module-6-diagnostic.md](07-module-6-diagnostic.md) | Module 6 | tcpdump, tshark, eBPF, perf, ftrace, drops, RTT, histogrammes, analyse de trace |
| 7 | [08-module-7-architecture.md](08-module-7-architecture.md) | Module 7 | Topologie, CPU pinning, NUMA, redondance, multicast, colocation, switch |
| 8 | [09-module-8-securite.md](09-module-8-securite.md) | Module 8 | IOMMU/VFIO, capabilities, eBPF, segmentation, DDoS, firmware, fail-open/closed |
| 9 | [10-module-9-capacite.md](10-module-9-capacite.md) | Module 9 | pps, Gbit/s, PCIe, mémoire, tail latency, benchmarks reproductibles, modèle de file |
| 10 | [11-module-10-runbook.md](11-module-10-runbook.md) | Module 10 | Projet final, migration, rollback, observabilité, runbook d'incident, post-mortem |
| 11 | [12-examen-annexes.md](12-examen-annexes.md) | Examen + annexes A–E | Format de l'examen, questions types, glossaire, checklists, aide-mémoire commandes |

---

## 🖼️ Comment voir les illustrations ?

### 1. Diagrammes Mermaid (dans les fichiers `.md`)

Les schémas écrits dans des blocs ```` ```mermaid ```` s'affichent automatiquement dans :

- **GitHub** / **GitLab** (aperçu des fichiers `.md`)
- **Obsidian**, **Notion**, **Typora**
- **VS Code** avec l'extension *Markdown Preview Mermaid Support*
- Sur [mermaid.live](https://mermaid.live) (colle le code du bloc pour l'exporter en PNG/SVG)

> Si ton lecteur Markdown ne supporte pas Mermaid, tu verras le code du diagramme au lieu du dessin : ouvre alors le fichier dans VS Code ou GitHub, ou copie le bloc sur mermaid.live.

### 2. Vraies images vectorielles SVG (dossier `diagrams/`)

Ce sont de **vrais fichiers image** (`.svg`) que tu peux ouvrir dans n'importe quel navigateur, zoomer à l'infini sans perte, imprimer, ou convertir en PNG.

| Illustration | Fichier | Ce qu'elle montre |
|---|---|---|
| 🛣️ Trajet d'un paquet | [`diagrams/trajet-paquet.svg`](diagrams/trajet-paquet.svg) | De la fibre à `recv()` : les 10 étapes, matériel vs logiciel |
| 🎯 Ring Rx | [`diagrams/ring-rx.svg`](diagrams/ring-rx.svg) | Descripteurs, tête/queue, buffers, drops si refill trop lent |
| ⏱️ Budget de latence | [`diagrams/budget-latence.svg`](diagrams/budget-latence.svg) | Répartition d'un objectif de 500 µs par étage |
| ⚡ Noyau vs bypass | [`diagrams/chemin-bypass.svg`](diagrams/chemin-bypass.svg) | Ce qu'on gagne et ce qu'on perd en contournant le noyau |
| 🏭 NUMA | [`diagrams/architecture-numa.svg`](diagrams/architecture-numa.svg) | Bon et mauvais placement NIC / IRQ / cœurs / buffers |
| 🔀 TCP vs UDP | [`diagrams/tcp-udp.svg`](diagrams/tcp-udp.svg) | Deux contrats de transport : fiabilité ordonnée contre datagrammes |
| 🕰️ PTP | [`diagrams/ptp.svg`](diagrams/ptp.svg) | Grandmaster, switch transparent, 4 timestamps et calcul d'offset |
| 🩺 Diagnostic | [`diagrams/diagnostic.svg`](diagrams/diagnostic.svg) | Du symptôme à la preuve, du compteur quasi gratuit à la capture coûteuse |
| 🗺️ Architecture | [`diagrams/architecture.svg`](diagrams/architecture.svg) | Chemin critique, redondance et domaines de panne |
| 🛡️ Sécurité | [`diagrams/securite.svg`](diagrams/securite.svg) | Zones, frontières de confiance et plan de management séparé |

Ces SVG sont aussi affichés dans les fichiers Markdown via des liens d'image relatifs — pratique dans VS Code, GitHub et Obsidian.

---

## 🗺️ Par où commencer ?

1. **Si tu débutes côté matériel réseau** : lis [01-preliminaires.md](01-preliminaires.md) en entier, puis garde-le ouvert comme dictionnaire.
2. **Sinon** : fais l'auto-évaluation du chapitre 0 (en bas de `01-preliminaires.md`) et va au module 1.
3. **Pour chaque module** : regarde d'abord le schéma, puis l'analogie, puis les détails.
4. **Fais les exercices mentaux** : les réponses sont repliées dans des blocs, essaie de répondre avant de les ouvrir.

### Légende des encadrés

| Symbole | Signification |
|---------|---------------|
| 📐 | Schéma du prof |
| 💡 | Idée clé à retenir |
| ⚠️ | Piège classique |
| 🧠 | Exercice mental (réponse cachée) |
| ✅ | Ce que tu sais faire à la fin |

---

## ⚠️ Avertissement

Ce cours enseigne des manipulations qui peuvent couper l'accès à un serveur ou exposer des paquets : changements de pilote, désactivation de mécanismes, kernel bypass, VFIO…

**Travaille toujours sur une machine de laboratoire**, avec accès console, sauvegarde de configuration et fenêtre de rollback. Ne désactive jamais les mécanismes de sécurité d'un poste de production sans analyse de risque.

---

*Bon courage pour ta formation ! 🎓*
