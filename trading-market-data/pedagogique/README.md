# 📈 Trading & Market Data Infrastructure — Résumé pédagogique illustré

> **Bienvenue !** Cette formation pédagogique accompagne le cours [**Trading & Market Data Infrastructure en pratique**](../index.html), réécrit comme si un professeur expliquait à un élève — avec des schémas, des analogies, des exemples chiffrés, des pièges et des exercices.

---

## 🧵 Le fil rouge du cours

Tout le cours tient dans une seule phrase, à garder en tête du marché jusqu'au runbook :

> **Un ordre n'est pas un message : c'est un état qui doit rester exact, traçable et réconcilié.**

| Question | Réponse à chercher | Où la trouver |
|---|---|---|
| **Que dit le marché ?** | prix, quantité, séquence, statut de session, fraîcheur | flux FIX/SBE/ITCH/OUCH, snapshot + incréments, carnet |
| **Quel est l'état de l'ordre ?** | `PendingNew`, accepté, partiellement exécuté, annulé, rejeté, inconnu | passerelle, journaux, `ExecReport`, réconciliation |
| **Combien ça coûte ?** | capacité, stockage, bande passante, latence, risque | modèle de capacité, budget tick-to-trade, SLO, TCA |
| **Comment prouver ?** | identifiants, horodatage, séquence, preuve de contrôle, audit | traces, réconciliation, chaîne de conservation, post-mortem |
| **Que faire en incident ?** | geler, confiner, réconcilier, annuler, basculer, rollback | runbook, kill switch, commandement d'incident, preuves |

La méthode de travail que tu vas acquérir, dans l'ordre :

```mermaid
flowchart LR
    A["1. Flux<br/>market data,<br/>ordres, exécutions"] --> B["2. État<br/>carnet, ordre,<br/>position, risque"]
    B --> C["3. Temps<br/>séquence, horloges,<br/>latence, fraîcheur"]
    C --> D["4. Preuve<br/>journal, réconciliation,<br/>audit, TCA"]
    D --> E["5. Décision<br/>publier, corriger,<br/>confiner, rollback"]
    style A fill:#e8f1fb,stroke:#1d4ed8
    style B fill:#e8f7f1,stroke:#047857
    style C fill:#fff7e8,stroke:#9a5b06
    style D fill:#f3e8ff,stroke:#6b21a8
    style E fill:#fdecec,stroke:#b91c1c
```

📐 **[Voir la chaîne de valeur du trading en grand](diagrams/chaine-valeur-trading.svg)**

---

## 📂 Contenu du dossier

| # | Fichier | Chapitre du cours | Ce que tu y trouves |
|---|---------|-------------------|---------------------|
| 0 | [01-preliminaires.md](01-preliminaires.md) | Chapitre 0 — Bases indispensables | Venues, carnet, spread, liquidité, tick, slippage, acteurs, market data vs order entry, cycle d'un ordre, réconciliation |
| 1 | [02-module-1-panorama-trading.md](02-module-1-panorama-trading.md) | Module 1 — Panorama du trading | Microstructure, types de venues et d'ordres, cycle de vie, latence et horloges, TCA, modèle de capacité, budget, TP 1 |
| 2 | [03-module-2-fix-sbe-itch.md](03-module-2-fix-sbe-itch.md) | Module 2 — FIX, FIXT, SBE, ITCH, OUCH | Anatomie FIX, session et gaps, `ResendRequest`, SBE versionné, messages ITCH/OUCH, parsing défensif, TP 2 |
| 3 | [04-module-3-market-data-carnets.md](04-module-3-market-data-carnets.md) | Module 3 — Market data et carnets | Multicast, snapshots/incréments, algorithmes de carnet, séquences et gaps, qualité et fraîcheur, TP 3 |
| 4 | [05-module-4-order-entry-risk.md](05-module-4-order-entry-risk.md) | Module 4 — Order entry et risque | Passerelle, identifiants, idempotence, contrôles pré-trade, throttles, kill switch, réconciliation, TP 4 |
| 5 | [06-module-5-ticks-stockage.md](06-module-5-ticks-stockage.md) | Module 5 — Ticks et stockage | Schéma de tick, Parquet, Kafka, exactly-once, déduplication, rejeu, qualité, VWAP, TP 5 |
| 6 | [07-module-6-temps-latence.md](07-module-6-temps-latence.md) | Module 6 — Temps et latence | Décomposition tick-to-trade, PTP, charge ouverte, coordinated omission, percentiles, SLO, loi de Little, TP 6 |
| 7 | [08-module-7-deploiement-exploitation.md](08-module-7-deploiement-exploitation.md) | Module 7 — Déploiement et exploitation | Parité, configuration, secrets, canary/ombre, gates, health checks, rollback, atelier 7 |
| 8 | [09-module-8-resilience-conformite.md](09-module-8-resilience-conformite.md) | Module 8 — Résilience et conformité | Défaillances, ordre inconnu, reconnexion, réconciliation, incident, preuves, atelier 8 |
| 9 | [10-module-9-securite-trading.md](10-module-9-securite-trading.md) | Module 9 — Sécurité des systèmes de trading | Frontières de confiance, sessions, secrets, segmentation, supply chain, détection, réponse, atelier 9 |
| 10 | [11-module-10-projet-runbook.md](11-module-10-projet-runbook.md) | Module 10 — Projet réel et runbook | Architecture et contrats, acceptation, coût, rejeu déterministe, runbook, cutover, atelier 10 |
| 11 | [12-examen-final.md](12-examen-final.md) | Examen final | Format 2 h, questions, calculs de capacité/carnet/latence, études de cas, barème |
| 12 | [13-annexes.md](13-annexes.md) | Annexes A–E | Glossaire, checklists, sources, aide-mémoire messages/calculs, corrigés des TP, ateliers et de l'examen |

---

## 🖼️ Comment voir les illustrations ?

### 1. Diagrammes Mermaid (dans les fichiers `.md`)

Les schémas écrits dans des blocs ```` ```mermaid ```` s'affichent automatiquement dans **GitHub/GitLab**, **Obsidian**, **Notion**, **Typora**, **VS Code** (extension *Markdown Preview Mermaid Support*) ou sur [mermaid.live](https://mermaid.live) en collant le code du bloc.

> Si ton lecteur Markdown ne supporte pas Mermaid, tu verras le code du diagramme : ouvre alors le fichier dans VS Code ou GitHub.

### 2. Vraies images vectorielles SVG (dossier `diagrams/`)

Ce sont de vrais fichiers `.svg`, ouvrables dans n'importe quel navigateur, zoomables à l'infini et intégrés dans les chapitres par des liens d'image relatifs.

| Illustration | Fichier | Ce qu'elle montre | Chapitre |
|---|---|---|---|
| 🔗 Chaîne de valeur | [`diagrams/chaine-valeur-trading.svg`](diagrams/chaine-valeur-trading.svg) | Market data, décision, risque, passerelle, exécution, réconciliation, audit | 0, 1 |
| 🔄 Cycle de vie d'un ordre | [`diagrams/cycle-vie-ordre.svg`](diagrams/cycle-vie-ordre.svg) | États, transitions, course cancel/fill, `ClOrdID`/`OrderID`, réconciliation | 1, 4, 10 |
| 🤝 Session FIX | [`diagrams/session-fix.svg`](diagrams/session-fix.svg) | Logon, heartbeats, séquences, gap, `ResendRequest`, `PossDupFlag` | 2 |
| 📚 Market data et carnet | [`diagrams/market-data-carnets.svg`](diagrams/market-data-carnets.svg) | Snapshot + incréments, gap, reconstruction, niveaux, contrôles qualité | 3 |
| 🛡️ Order entry et pré-trade | [`diagrams/order-entry-risk.svg`](diagrams/order-entry-risk.svg) | Contrôles pré-trade, throttles, kill switch, idempotence, retry | 4 |
| 🗄️ Ticks, Kafka et Parquet | [`diagrams/ticks-parquet-kafka.svg`](diagrams/ticks-parquet-kafka.svg) | Ingestion, déduplication, quarantaine, Parquet partitionné, rejeu, VWAP | 5 |
| ⏱️ Latence et horloges | [`diagrams/latence-horloges.svg`](diagrams/latence-horloges.svg) | Tick-to-trade, domaines d'horloge, PTP, charge ouverte, percentiles | 6 |
| 🚦 Déploiement et promotion | [`diagrams/deploiement-promotion.svg`](diagrams/deploiement-promotion.svg) | CI, recette, canary/ombre, gates, observabilité, rollback, secrets | 7 |
| 🧯 Résilience et incident | [`diagrams/resilience-incident.svg`](diagrams/resilience-incident.svg) | Ordre inconnu, reconnexion, réconciliation, confinement, preuves, post-mortem | 8 |
| 🔐 Sécurité du trading | [`diagrams/securite-trading.svg`](diagrams/securite-trading.svg) | Frontières de confiance, sessions, secrets, risk, supply chain, audit | 9, 10 |

---

## 🗺️ Par où commencer ?

1. **Tu découvres les marchés électroniques** : lis [01-preliminaires.md](01-preliminaires.md) en entier, puis garde-le comme dictionnaire.
2. **Tu connais déjà FIX et les carnets** : fais l'auto-évaluation en bas du chapitre 0, puis attaque le module 1.
3. **Pour chaque module** : regarde d'abord le schéma, puis l'analogie, puis les détails. Essaie de répondre aux questions ⚠️ et 🧠 avant d'ouvrir les réponses repliées.
4. **Pour réviser** : l'[aide-mémoire de l'annexe D](13-annexes.md#annexe-d--aide-mémoire-messages-et-commandes) et les [corrigés de l'annexe E](13-annexes.md#annexe-e--corrigés-des-tp-ateliers-et-de-lexamen) sont faits pour être relus la veille de l'examen.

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

## ⚠️ Avertissement

Ce cours parle de systèmes réels de trading, de données de marché, de contrôles de risque et de sécurité. Il ne constitue **pas un conseil d'investissement** ni une prescription réglementaire.

- **Travaille sur des données simulées ou un environnement de laboratoire**, jamais sur une session de production ouverte ni avec de vrais ordres.
- Les exemples FIX/SBE/ITCH/OUCH, les politiques de risque et les calculs sont **pédagogiques** : adapte les schémas, tailles de tick, horaires, seuils et obligations à ta venue, ta juridiction et ta salle de marché.
- Toute commande de suppression, de rotation de secret, de kill switch ou de changement de configuration doit avoir un **rollback** et une validation humaine.
- Les chiffres de latence, débit, stockage et coût sont des **ordres de grandeur** à remplacer par tes mesures et tes hypothèses documentées.
- Les incidents décrits sont fictifs et servent à entraîner la méthode : préserver les preuves, ne pas rejouer un ordre inconnu à l'aveugle, réconcilier avant d'agir.

---

*Bon courage pour ta formation ! 🎓*
