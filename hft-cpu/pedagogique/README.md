# ⚡ CPU & HFT — Latence, microarchitecture et déterminisme — Résumé pédagogique illustré

> **Bienvenue !** Cette formation pédagogique accompagne le cours [**CPU & HFT en pratique**](../index.html), réécrit comme si un professeur expliquait à un élève — avec des schémas, des analogies, des exemples chiffrés, des pièges et des exercices.

---

## 🧵 Le fil rouge du cours

Tout le cours tient dans une seule question, à garder en tête du premier au dernier module :

> **Comment réduire, mesurer et prouver la queue de distribution d'un chemin critique HFT sans introduire de risque système ?**

En HFT, la moyenne ne dit presque rien : ce qui compte, c'est **p99, p99.9, p99.99 et le pire cas** aux moments qui comptent (ouverture, pic de volatilité, rafale de market data, migration de page, interruption). Un système peut avoir une médiane excellente et perdre de l'argent parce que 0,1 % de ses ordres partent trop tard.

| Question | Réponse à chercher | Où la trouver |
|---|---|---|
| **Combien de temps ?** | cycles, ns, µs ; latence vs débit ; tick-to-trade | `rdtsc`/`clock_gettime`, histogrammes, `perf stat` |
| **Où passe le temps ?** | pipeline, branches, caches, TLB, DRAM, NUMA, noyau, IRQ | `perf`, PMU, `/proc`, `numastat`, `turbostat` |
| **Qu'est-ce qui perturbe ?** | migrations, interruptions, SMT, fréquence, C-states, voisins, cohérence | `perf sched`, `trace-cmd`, `bpftrace`, `/proc/interrupts` |
| **Qu'est-ce qui est prouvé ?** | baseline, avant/après, même charge, même horloge, même percentile | protocole de mesure, configurations versionnées |

La méthode de diagnostic que tu vas acquérir, dans l'ordre :

```mermaid
flowchart LR
    A["1. Symptôme<br/>p99, jitter,<br/>tick-to-trade"] --> B["2. Périmètre<br/>thread, cœur, socket,<br/>nœud, hôte"]
    B --> C["3. Chemin<br/>code, données,<br/>caches, TLB, noyau"]
    C --> D["4. Perturbations<br/>IRQ, migrations,<br/>fréquence, voisins"]
    D --> E["5. Preuve<br/>PMU, trace,<br/>histogramme, test"]
    style A fill:#e8f1fb,stroke:#1d4ed8
    style B fill:#e8f7f1,stroke:#047857
    style C fill:#fff7e8,stroke:#9a5b06
    style D fill:#fdecec,stroke:#b91c1c
    style E fill:#f3e8ff,stroke:#6b21a8
```

📐 **[Voir la carte de diagnostic en grand](diagrams/diagnostic-latence-cpu.svg)**

---

## 📂 Contenu du dossier

| # | Fichier | Chapitre du cours | Ce que tu y trouves |
|---|---------|-------------------|---------------------|
| 0 | [01-preliminaires.md](01-preliminaires.md) | Chapitre 0 — Les bases CPU indispensables | Binaire/hexadécimal, unités et conversions, cœurs/SMT/socket/CCD, registres et instructions, pipeline, exécution dans le désordre, prédiction de branches, caches, pagination/TLB, noyau vs utilisateur, IRQ, NUMA, lecture de `lscpu`, `numactl -H` et `perf stat` |
| 1 | [02-module-1-latence.md](02-module-1-latence.md) | Module 1 — Latence, débit et déterminisme | Chaîne tick-to-trade, percentiles et jitter, TSC et horloges, méthodologie de mesure, baseline reproductible, TP 1 (banc de latence et histogramme) |
| 2 | [03-module-2-microarchitecture.md](03-module-2-microarchitecture.md) | Module 2 — Microarchitecture et topologie | Pipeline, exécution dans le désordre, ports d'exécution, IPC et fréquence, topologie NUMA/SMT/LLC, mitigations matérielles, BIOS/firmware, atelier IPC |
| 3 | [04-module-3-caches.md](04-module-3-caches.md) | Module 3 — Caches et localité | Hiérarchie L1/L2/L3 en chiffres, ligne de cache, associativité, cohérence et partage, alignement, structures, false sharing, prefetch, TP 2 |
| 4 | [05-module-4-tlb.md](05-module-4-tlb.md) | Module 4 — TLB, pagination et huge pages | Niveaux de tables de pages, TLB miss et page walk, shootdowns, THP, hugetlbfs, pages de 1 Go, mesure et diagnostic, TP 3 |
| 5 | [06-module-5-numa.md](06-module-5-numa.md) | Module 5 — NUMA, allocation et politiques mémoire | First-touch, `mbind`, `set_mempolicy`, `numactl`, huge pages par nœud, allocateurs et pools, `mlock`, fichiers et `mmap`, TP 4 |
| 6 | [07-module-6-ordonnancement.md](07-module-6-ordonnancement.md) | Module 6 — Ordonnancement, isolation et interruptions | Ce qui interrompt un thread, EEVDF/CFS et temps réel, affinité, `isolcpus`, `nohz_full`, `rcu_nocbs`, routage IRQ, polling, mesure du bruit, TP 5 |
| 7 | [08-module-7-frequence-bios.md](08-module-7-frequence-bios.md) | Module 7 — Fréquence, énergie, BIOS et politiques CPU | P-states, C-states, turbo, governor, fréquence uncore, SMT, réglages BIOS/UEFI, mitigations, mesure de fréquence et d'énergie, `turbostat` |
| 8 | [09-module-8-coherence.md](09-module-8-coherence.md) | Module 8 — Cohérence, concurrence et communication inter-cœurs | Modèle mémoire matériel et langage, MESI, store buffer, RFO, atomics, verrous, anneaux SPSC, contention, false sharing, latence de communication, TP associé |
| 9 | [10-module-9-mesure.md](10-module-9-mesure.md) | Module 9 — Mesure, profilage et chasse aux latences | Ce qu'on mesure et comment, `perf stat`/`record`/`report`, PMU et PEBS, top-down, tracing, histogrammes, coordination des horloges, études de cas, atelier `perf` |
| 10 | [11-module-10-architecture.md](11-module-10-architecture.md) | Module 10 — Concevoir et exploiter un chemin critique HFT | Du besoin métier au budget tick-to-trade, architecture de référence, kernel bypass, NIC, horloges, risque et validation, TP 6 (audit serveur et budget) |
| 11 | [12-examen-final.md](12-examen-final.md) | Examen final | Format, questions de compréhension, exercices d'analyse et de calcul, études de cas, grille d'évaluation |
| 12 | [13-annexes.md](13-annexes.md) | Annexes A–E | Glossaire, checklists et modèles, sources primaires, formulaire et aide-mémoire commandes, corrigés des TP et de l'examen |

---

## 🖼️ Comment voir les illustrations ?

### 1. Diagrammes Mermaid (dans les fichiers `.md`)

Les schémas écrits dans des blocs ```` ```mermaid ```` s'affichent automatiquement dans **GitHub/GitLab**, **Obsidian**, **Notion**, **Typora**, **VS Code** (extension *Markdown Preview Mermaid Support*) ou sur [mermaid.live](https://mermaid.live) en collant le code du bloc.

> Si ton lecteur Markdown ne supporte pas Mermaid, tu verras le code du diagramme : ouvre alors le fichier dans VS Code ou GitHub.

### 2. Vraies images vectorielles SVG (dossier `diagrams/`)

Ce sont de vrais fichiers `.svg`, ouvrables dans n'importe quel navigateur, zoomables à l'infini et intégrés dans les chapitres par des liens d'image relatifs.

| Illustration | Fichier | Ce qu'elle montre | Chapitre |
|---|---|---|---|
| 🧭 Échelle de latence | [`diagrams/anatomie-latence.svg`](diagrams/anatomie-latence.svg) | Du cycle CPU à la DRAM, au réseau et au stockage : ordres de grandeur et budget tick-to-trade | 0, 1 |
| ⚙️ Microarchitecture | [`diagrams/microarchitecture.svg`](diagrams/microarchitecture.svg) | Pipeline, exécution dans le désordre, ports d'exécution, prédiction de branches, IPC | 2 |
| 🗄️ Hiérarchie des caches | [`diagrams/hierarchie-caches.svg`](diagrams/hierarchie-caches.svg) | L1/L2/L3, ligne de 64 octets, associativité, localité, partage | 0, 3 |
| 📄 TLB et pagination | [`diagrams/tlb-pagination.svg`](diagrams/tlb-pagination.svg) | Adresse virtuelle → physique, TLB, page walk, 4 Kio vs 2 Mio vs 1 Go, shootdown | 4 |
| 🧩 NUMA | [`diagrams/numa.svg`](diagrams/numa.svg) | Deux sockets, mémoire locale/distante, first-touch, politiques et placement | 5 |
| 🕒 Ordonnancement et IRQ | [`diagrams/ordonnancement.svg`](diagrams/ordonnancement.svg) | Runqueue, EEVDF/temps réel, affinité, IRQ et isolation d'un cœur | 6 |
| 🌡️ Fréquence et énergie | [`diagrams/frequence-energie.svg`](diagrams/frequence-energie.svg) | P-states, C-states, turbo, thermique, governor et impact sur la queue | 7 |
| 🔄 Cohérence des caches | [`diagrams/coherence-caches.svg`](diagrams/coherence-caches.svg) | MESI, RFO, store buffer, line bouncing, anneau SPSC | 8 |
| 🔬 Mesure et profilage | [`diagrams/mesure-profiling.svg`](diagrams/mesure-profiling.svg) | PMU, `perf stat`/`record`, flame graph, histogrammes, pièges de mesure | 9 |
| 🩺 Diagnostic de latence CPU | [`diagrams/diagnostic-latence-cpu.svg`](diagrams/diagnostic-latence-cpu.svg) | La méthode en 5 étapes : symptôme → périmètre → chemin → perturbations → preuve | Tous |

---

## 🗺️ Par où commencer ?

1. **Tu débutes en microarchitecture** : lis [01-preliminaires.md](01-preliminaires.md) en entier, puis garde-le comme dictionnaire de poche.
2. **Tu connais déjà `lscpu`, `perf stat` et les caches** : fais l'auto-évaluation en bas du chapitre 0, puis attaque le module 1.
3. **Pour chaque module** : regarde d'abord le schéma, puis l'analogie, puis les détails. Essaie de répondre aux questions ⚠️ et 🧠 avant d'ouvrir les réponses repliées.
4. **Pour réviser** : le [formulaire de l'annexe D](13-annexes.md#annexe-d--formulaire-et-aide-mémoire) et les [corrigés de l'annexe E](13-annexes.md#annexe-e--corrigés-des-tp-et-de-lexamen) sont faits pour être relus la veille de l'examen.

### Légende des encadrés

| Symbole | Signification |
|---------|---------------|
| 📐 | Schéma ou diagramme |
| 💡 | Idée clé à retenir |
| ⚠️ | Piège classique |
| 🧠 | Exercice mental (réponse cachée dans un `<details>`) |
| 🛠️ | Commande ou manipulation de laboratoire |
| ✅ | Ce que tu sais faire à la fin du chapitre |

---

## ⚠️ Avertissement sécurité

Ce cours manipule des réglages qui modifient le comportement d'une machine : isolation de cœurs (`isolcpus`, `nohz_full`), affinité, politiques NUMA, huge pages, `mlock`, gouverneur de fréquence, C-states, SMT, paramètres BIOS/UEFI et mitigations matérielles.

- **Travaille toujours sur une machine de test dédiée**, jamais à l'aveugle sur un serveur de production ou mutualisé.
- Documente chaque changement, **mesure avant/après** avec la même charge et la même horloge, et prévois un **rollback** (paramètres de boot, `tuned`, `cpupower`, `sysctl`, `numactl`).
- Désactiver une mitigation (KPTI, Spectre, MDS, Retbleed…) ou SMT est une **décision de sécurité** : périmètre dédié, compensation, justification écrite.
- Les chiffres cités (cycles, ns, µs, Mo/s) sont des **ordres de grandeur** : ton matériel, ton noyau et ta charge décident.

---

*Bon courage pour ta formation ! 🎓*
