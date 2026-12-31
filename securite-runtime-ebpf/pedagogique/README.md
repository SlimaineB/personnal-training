# 🛡️ Sécurité runtime & observabilité eBPF — Résumé pédagogique illustré

> **Bienvenue !** Cette formation pédagogique accompagne le cours [**Sécurité runtime & observabilité eBPF en pratique**](../index.html), réécrit comme si un professeur expliquait à un élève — avec des schémas, des analogies, des exemples chiffrés, des pièges et des exercices.

---

## 🧵 Le fil rouge du cours

Un capteur eBPF n'est utile que s'il est **sûr, peu coûteux, correctement corrélé au bon périmètre et relié à une décision**. Tout le cours tient dans cette chaîne :

> **Voir** un événement noyau → **comprendre** à qui il appartient → **mesurer** ce qu'il coûte → **décider** quoi en faire → **prouver** ce qui s'est passé.

| Question | Réponse à chercher | Où la trouver |
|---|---|---|
| **Que vois-je ?** | processus, fichier, réseau, appel noyau, paquet, décision LSM | `bpftrace`, `bpftool`, Falco, Tetragon, Hubble |
| **Qui est concerné ?** | PID, cgroup, conteneur, pod, namespace, labels, UID | `/proc/<pid>/cgroup`, `crictl`, `kubectl`, événements enrichis |
| **Combien ça coûte ?** | fréquence du hook, filtres noyau, ring buffer, pertes, CPU par cœur | compteurs d'événements, métriques agent, campagne de charge |
| **Est-ce vrai ?** | séquence, horodatage, source, faux positif, angle mort | journaux horodatés, preuves croisées, test négatif |
| **Que faire ?** | observer, alerter, confiner le réseau, tuer un processus, rollback | Falco (détection), Tetragon (enforcement), Cilium/Hubble (réseau) |

La méthode de travail que tu vas acquérir, dans l'ordre :

```mermaid
flowchart LR
    A["1. Périmètre<br/>hôte, pod, cgroup,<br/>namespace ?"] --> B["2. Signal<br/>exec, fichier, réseau,<br/>syscall ?"]
    B --> C["3. Hook et coût<br/>tracepoint, kprobe,<br/>LSM, tc, XDP ?"]
    C --> D["4. Corrélation<br/>PID, conteneur, pod,<br/>alerte, preuve"]
    D --> E["5. Décision<br/>observer, alerter,<br/>confiner, rollback"]
    style A fill:#e8f1fb,stroke:#1d4ed8
    style B fill:#e8f7f1,stroke:#047857
    style C fill:#fff7e8,stroke:#9a5b06
    style D fill:#f3e8ff,stroke:#6b21a8
    style E fill:#fdecec,stroke:#b91c1c
```

📐 **[Voir la carte de diagnostic eBPF en grand](diagrams/aide-diagnostic-ebpf.svg)**

---

## 📂 Contenu du dossier

| # | Fichier | Chapitre du cours | Ce que tu y trouves |
|---|---------|-------------------|---------------------|
| 0 | [01-preliminaires.md](01-preliminaires.md) | Chapitre 0 — Bases indispensables | Noyau vs utilisateur, appels système, programme eBPF, vérificateur, JIT, maps, ring buffer, BTF/CO-RE, privilèges, différence avec auditd/strace/perf |
| 1 | [02-module-1-fondations-ebpf.md](02-module-1-fondations-ebpf.md) | Module 1 — Fondations eBPF | Architecture noyau/espace utilisateur, hooks et compromis, maps, BTF/CO-RE, verifier, sécurité des privilèges, TP 1 (`bpftool`, `bpftrace`, coût, preuve négative) |
| 2 | [03-module-2-observabilite-runtime.md](03-module-2-observabilite-runtime.md) | Module 2 — Observabilité sans agent lourd | Trois piliers vus du noyau, `bpftrace`/BCC, Hubble/Cilium, budget de performance, corrélation PID/cgroup/pod, TP 2 |
| 3 | [04-module-3-falco.md](04-module-3-falco.md) | Module 3 — Détection avec Falco | Architecture Falco, règles/macros/listes/exceptions, faux positifs, alertes JSON/SIEM, TP 3 (détection sans blocage) |
| 4 | [05-module-4-tetragon.md](05-module-4-tetragon.md) | Module 4 — Tetragon | TracingPolicy, hooks process/fichier/réseau/LSM, actions `Post`/`Signal`/`Sigkill`/`Override`, Kubernetes awareness, TP 4 |
| 5 | [06-module-5-cilium-securite.md](06-module-5-cilium-securite.md) | Module 5 — Cilium et Hubble | Datapath eBPF, identités, politiques L3/L4/L7/DNS, WireGuard, Hubble, TP 5 |
| 6 | [07-module-6-detection-reponse.md](07-module-6-detection-reponse.md) | Module 6 — Détection et réponse | MITRE ATT&CK conteneurs, corrélation multi-sources, preuves, confinement gradué, kill switch, runbooks, TP 6 |
| 7 | [08-module-7-performance-production.md](08-module-7-performance-production.md) | Module 7 — Performance et production | Coût d'une sonde, ring buffer et pertes, pinning CPU, filtrage noyau, tuning Falco/Tetragon/Cilium, déploiement progressif, SLO et coût |
| 8 | [09-module-8-projet-plateforme.md](09-module-8-projet-plateforme.md) | Module 8 — Projet de plateforme | Architecture multi-tenant, politiques as code/GitOps, pipeline de collecte et corrélation, rétention, HA/DR, audit hedge fund, énoncé du projet final |
| 9 | [10-examen-final.md](10-examen-final.md) | Examen final | Format 2 h, questions courtes, exercices pratiques A–E, cas d'incident, barème et méthode de résolution |
| 10 | [11-annexes.md](11-annexes.md) | Annexes A–E | Glossaire, checklists et modèles YAML, sources, aide-mémoire commandes, corrigés des TP et de l'examen |

---

## 🖼️ Comment voir les illustrations ?

### 1. Diagrammes Mermaid (dans les fichiers `.md`)

Les schémas écrits dans des blocs ```` ```mermaid ```` s'affichent automatiquement dans **GitHub/GitLab**, **Obsidian**, **Notion**, **Typora**, **VS Code** (extension *Markdown Preview Mermaid Support*) ou sur [mermaid.live](https://mermaid.live) en collant le code du bloc.

> Si ton lecteur Markdown ne supporte pas Mermaid, tu verras le code du diagramme : ouvre alors le fichier dans VS Code ou GitHub.

### 2. Vraies images vectorielles SVG (dossier `diagrams/`)

Ce sont de vrais fichiers `.svg`, ouvrables dans n'importe quel navigateur, zoomables à l'infini et intégrés dans les chapitres par des liens d'image relatifs.

| Illustration | Fichier | Ce qu'elle montre | Chapitre |
|---|---|---|---|
| 🧬 Anatomie eBPF | [`diagrams/anatomie-ebpf.svg`](diagrams/anatomie-ebpf.svg) | Agent utilisateur, `bpf(2)`, vérificateur, JIT, hooks, maps et ring buffer | 0, 1 |
| 🪝 Carte des hooks | [`diagrams/hooks-ebpf.svg`](diagrams/hooks-ebpf.svg) | Tracepoint, fentry, kprobe, uprobe, LSM, cgroup, tc, XDP : stabilité, coût, usage | 1 |
| 🔭 Pipeline d'observabilité | [`diagrams/pipeline-observabilite.svg`](diagrams/pipeline-observabilite.svg) | Du signal noyau filtré jusqu'aux métriques, logs, traces et SIEM | 2 |
| 🦅 Pipeline Falco | [`diagrams/pipeline-falco.svg`](diagrams/pipeline-falco.svg) | Driver, libsinsp, règles, exceptions, alertes JSON et réponse externe | 3 |
| 🎯 Cycle Tetragon | [`diagrams/cycle-tetragon.svg`](diagrams/cycle-tetragon.svg) | TracingPolicy, hooks, événements et actions d'enforcement | 4 |
| 🕸️ Réseau Cilium | [`diagrams/reseau-cilium.svg`](diagrams/reseau-cilium.svg) | Datapath eBPF, identités, politiques L3/L4/L7/DNS, Hubble, WireGuard | 5 |
| ⛓️ Chaîne d'attaque et détection | [`diagrams/chaine-attaque-detection.svg`](diagrams/chaine-attaque-detection.svg) | Tactiques conteneur, signaux Falco/Tetragon/Hubble et boucle de réponse | 6, 8 |
| 💰 Coût et performance | [`diagrams/cout-performance.svg`](diagrams/cout-performance.svg) | Fréquence des hooks, filtres noyau, ring buffer, collecte, SIEM, leviers | 7 |
| 🏗️ Plateforme multi-tenant | [`diagrams/plateforme-multi-tenant.svg`](diagrams/plateforme-multi-tenant.svg) | Cilium, Tetragon, Falco, Hubble, collecteur, SIEM, GitOps et audit | 8 |
| 🩺 Aide au diagnostic eBPF | [`diagrams/aide-diagnostic-ebpf.svg`](diagrams/aide-diagnostic-ebpf.svg) | Arbre de décision : pas d'événement, surcoût, pertes, faux positif | Tous |

---

## 🗺️ Par où commencer ?

1. **Tu découvres eBPF** : lis [01-preliminaires.md](01-preliminaires.md) en entier, puis garde-le comme dictionnaire.
2. **Tu connais déjà `bpftrace` et Kubernetes** : fais l'auto-évaluation en bas du chapitre 0, puis attaque le module 1.
3. **Pour chaque module** : regarde d'abord le schéma, puis l'analogie, puis les détails. Essaie de répondre aux questions ⚠️ et 🧠 avant d'ouvrir les réponses repliées.
4. **Pour réviser** : l'[aide-mémoire de l'annexe D](11-annexes.md#annexe-d--aide-mémoire-des-commandes) et les [corrigés de l'annexe E](11-annexes.md#annexe-e--corrigés-des-tp-et-de-lexamen) sont faits pour être relus la veille de l'examen.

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

## ⚠️ Avertissement lab et sécurité

Ce cours manipule des programmes noyau, des privilèges élevés et des politiques qui peuvent **tuer des processus ou bloquer du réseau** : eBPF, Falco, Tetragon, Cilium, Hubble, CRD et charges Kubernetes.

- **Travaille toujours sur une machine de test ou un cluster jetable** (`kind`, VM dédiée), jamais sur un cluster de production ou un poste partagé.
- Les commandes donnent un **rollback** ou un nettoyage ; vérifie les politiques et les labels avant de les appliquer et supprime-les après le TP.
- Un `Sigkill` Tetragon ou une politique Cilium mal ciblée peut interrompre un service ou couper un nœud : commence par `Post`/observer, mesure, puis durcis le périmètre.
- Ne charge pas de sonde sur des hooks très chauds sans mesurer le coût ; ne désactive pas les protections du noyau pour faire passer un exercice.
- Les valeurs, versions de charts et chemins de métriques varient : adapte-les à ton environnement et vérifie les sources primaires.

---

*Bon courage pour ta formation ! 🎓*
