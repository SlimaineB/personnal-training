# Examen final — CPU & HFT en pratique

> [← Module 10](11-module-10-architecture.md) · [Index](README.md) · [Annexes →](13-annexes.md)

## 🎓 Mode d'emploi

C'est le moment de vérifier que tu sais **raisonner** : poser une hypothèse, choisir une mesure, interpréter, décider, puis reconnaître les limites de ta réponse. L'objectif n'est pas de réciter des commandes, mais de démontrer une démarche rigoureuse sur un système réel.

| Élément | Détail |
|---|---|
| **Durée conseillée** | 1 h 30 |
| **Partie 1** | sans documents — 10 questions, 30 points, réponses en 3 à 6 lignes |
| **Parties 2 et 3** | avec documents et calculatrice — 30 et 40 points |
| **Total** | 100 points |
| **Seuil de réussite suggéré** | 70/100 |
| **Corrigés détaillés** | [Annexe E](13-annexes.md#annexe-e--corrigés-des-tp-et-de-lexamen) |

**Avant de commencer** : lis toutes les questions de la partie 2 et 3 avant de rédiger, commence par ce qui te paraît clair, et garde 10 minutes pour relire les unités (`ns`, `µs`, `ms`), les définitions (tick-to-trade vs order-to-ack) et les verbes (« expliquer », « proposer », « vérifier »). Pour les calculs, **pose le raisonnement** : un résultat juste sans justification rapporte moins qu'un raisonnement clair avec une erreur d'arrondi.

```mermaid
flowchart LR
    Q["Lire la question<br/>et le verbe"] --> M["Identifier le mécanisme<br/>cache, TLB, IRQ, ordre, budget"]
    M --> D["Distinguer le mesuré<br/>du supposé"]
    D --> H["Poser une hypothèse<br/>et une expérience"]
    H --> C["Chiffrer : unités,<br/>ordres de grandeur, marges"]
    C --> R["Répondre : mécanisme,<br/>preuve, décision, limites"]
    style Q fill:#e8f1fb,stroke:#1d4ed8
    style M fill:#e8f7f1,stroke:#047857
    style D fill:#fff7e8,stroke:#9a5b06
    style H fill:#f3e8ff,stroke:#6b21a8
    style C fill:#fdecec,stroke:#b91c1c
    style R fill:#e8f7f1,stroke:#047857
```

---

## Partie 1 — Questions de compréhension (30 points)

**Consigne** : sans documents. Réponds en **3 à 6 lignes** par question, en justifiant. Chaque question vaut **3 points**.

> ✍️ **Conseils de rédaction** : nomme le mécanisme matériel ou système, puis relie-le à une conséquence concrète pour la latence ou la sécurité. Une réponse qui empile des commandes sans mécanisme ne convainc pas.

### Question 1 — Moyenne et queue de latence

Pourquoi une moyenne de latence de 20 µs avec un p99.9 de 5 ms est-elle incompatible avec un système HFT censé être déterministe ? Quelles métriques complémentaires suivriez-vous ?

> 💡 Pense à ce que décrit une moyenne et à ce que vit une stratégie quand 0,1 % des ordres partent en retard. Quelles mesures regardes-tu en plus de la moyenne ?

### Question 2 — Coordinated omission

Expliquez la *coordinated omission* dans un générateur de charge. Donnez un exemple concret où la distribution mesurée est flatteuse à tort.

> 💡 Que fait un générateur en boucle fermée quand la cible ralentit ? Qui attend qui, et quel événement disparaît de la mesure ?

### Question 3 — Compteur partagé sur huit cœurs

Un compteur global est incrémenté par 8 threads sur 8 cœurs. Le débit s'effondre quand on passe de 1 à 8 threads. Expliquez le mécanisme matériel et proposez deux corrections.

> 💡 Où sont stockés les huit compteurs ? Que coûte une écriture sur une ligne de cache partagée entre cœurs, et que se passe-t-il si les écritures sont plus rares ?

### Question 4 — Anneau SPSC et ordre mémoire

Pourquoi `memory_order_relaxed` peut-il suffire pour `head`/`tail` dans un anneau SPSC, alors qu'il ne suffit pas pour publier les données d'un message ? Où placer les `release`/`acquire` ?

> 💡 Dans un anneau SPSC, qui écrit `head`, qui écrit `tail` ? Quel ordre garantit qu'une donnée est visible avant l'index qui la publie ?

### Question 5 — Accès aléatoire et deux caches

Un access pattern aléatoire sur 256 Mo a des `LLC-load-misses` élevés et des `dTLB-load-misses` élevés. Quels leviers actionnez-vous, dans quel ordre, et comment vérifiez-vous l'effet de chacun ?

> 💡 Deux caches, deux leviers : LLC et TLB. Commence par le coût le plus lourd en misses, change une seule chose à la fois et vérifie le compteur correspondant.

### Question 6 — `isolcpus` et IRQ

Pourquoi `isolcpus=4-7` ne garantit-il pas qu'aucune IRQ n'arrive sur le CPU 4 ? Citez trois mécanismes concurrents et leur parade.

> 💡 L'option isole le CPU des tâches ordinaires, mais qui peut encore l'interrompre ? Pense aux IRQ non déplaçables, aux timers et à RCU, aux interruptions matérielles.

### Question 7 — `nohz_full` et `rcu_nocbs`

Expliquez le rôle de `nohz_full` et de `rcu_nocbs`. Pourquoi les deux sont-ils souvent configurés ensemble, et quel est le risque d'une configuration partielle ?

> 💡 `nohz_full` retire le tick périodique à un cœur ; qui exécute alors les callbacks RCU si aucun cœur *housekeeping* n'est prévu ?

### Question 8 — Fréquence et throttling

Vous constatez que la fréquence du serveur passe de 3,8 GHz à vide à 3,1 GHz sous charge continue, avec `core_throttle_count` qui augmente. Quelles sont les causes possibles et quelles décisions prenez-vous ?

> 💡 Thermique, enveloppe de puissance, budget turbo, charge des autres cœurs, réglages BIOS ? Que vérifier avant de décider, et quelles décisions prennent en compte la stabilité ?

### Question 9 — TLB shootdown sur cœur isolé

Pourquoi un TLB shootdown peut-il provoquer un pic de latence sur un cœur isolé ? Citez deux opérations applicatives qui peuvent en déclencher un sans que le développeur y pense.

> 💡 Un shootdown envoie une IPI aux cœurs qui partagent le `mm`. Quelles opérations modifient les tables de pages ou déplacent des pages en arrière-plan ?

### Question 10 — Désactiver les mitigations

Un collègue propose de désactiver toutes les mitigations CPU pour « gagner 5 % » sur le serveur de production multi-clients. Rédigez une réponse argumentée en trois points.

> 💡 Structure en trois points : risque de sécurité, validité du gain annoncé, périmètre et compensation écrite.

---

## Partie 2 — Analyse et calcul (30 points)

**Consigne** : avec documents et calculatrice. Montre tes calculs et nomme les compteurs ou les commandes que tu utilises. Distingue clairement ce qui est **mesuré** de ce qui est **supposé** ou **additionné**.

> ✍️ **Conseils de rédaction** : pour chaque calcul, écris la formule, les unités, puis le résultat. Quand une question demande une expérience, précise la variable modifiée, la métrique observée et le critère de succès.

### Exercice 2.1 — Budget de latence (12 points)

Vous disposez des mesures suivantes pour un flux unique, sur un serveur à deux sockets, en colocation avec le venue :

| Étage | p50 | p99 | p99.9 | Commentaire |
|---|---|---|---|---|
| Propagation + switch | 40 µs | 45 µs | 60 µs | fixe par la physique et le réseau |
| Réception NIC (polling) | 2 µs | 3 µs | 5 µs | aucun IRQ sur le cœur critique |
| Décodage | 1 µs | 2 µs | 12 µs | 3 % de messages avec attributs optionnels |
| Mise à jour carnet | 2 µs | 4 µs | 9 µs | structures contiguës |
| Décision | 3 µs | 6 µs | 15 µs | quelques branches et calculs |
| Émission | 2 µs | 3 µs | 20 µs | parfois attend une entrée de TX ring |
| **Total mesuré** | **50 µs** | **63 µs** | **121 µs** | — |

**Questions** :

1. **(4 pts)** Que pensez-vous de la somme des percentiles par étage par rapport au percentile du total ? Expliquez pourquoi elles diffèrent.
2. **(4 pts)** Le p99.9 de l'émission (20 µs) attire l'attention. Proposez une hypothèse et une expérience pour la vérifier. Quel indicateur système regarderiez-vous ?
3. **(4 pts)** L'exigence métier est un p99.9 de 100 µs pour le tick-to-trade logiciel. Proposez deux actions prioritaires et estimez leur effet attendu, sans promettre de chiffre ferme.

> 💡 Regarde d'abord comment la ligne « Total mesuré » est obtenue : est-ce une distribution mesurée de bout en bout ou la somme des colonnes ? Pour l'émission, que signifie « attend une entrée de TX ring » côté NIC et côté producteur ?

### Exercice 2.2 — Cache et cohérence (10 points)

Deux threads, sur deux cœurs physiques, traitent chacun leurs messages entrants. Chaque thread incrémente un compteur de messages dans un tableau `uint64_t counters[2]`, et tous les 1 000 messages, il met à jour un compteur partagé `std::atomic<uint64_t> total` avec `fetch_add(1, relaxed)`.

**Questions** :

1. **(3 pts)** Identifiez les deux sources de contention et expliquez le mécanisme matériel pour chacune.
2. **(4 pts)** Proposez une structure de données et une stratégie de mise à jour qui éliminent ou réduisent fortement ces contentions, sans changer la sémantique globale (`total` doit refléter exactement le nombre de mises à jour, `counters[i]` le nombre de messages du thread i).
3. **(3 pts)** Comment vérifieriez-vous que votre correction a bien eu un effet, et quelles réserves auriez-vous sur la mesure ?

> 💡 Deux lignes de cache à examiner : `counters[0]` et `counters[1]` sont-ils séparés par 64 octets ? Et à quel rythme `total` est-il touché ? Pense agrégation locale puis réduction, sans perdre l'exactitude.

### Exercice 2.3 — First-touch et NUMA (8 points)

Un service démarre, alloue un buffer de 4 Go dans le thread principal épinglé sur le nœud 0, l'initialise, puis crée 4 threads de traitement épinglés sur les nœuds 0 et 1. En production, les threads du nœud 1 ont une latence mémoire plus élevée que les autres.

**Questions** :

1. **(4 pts)** Expliquez le mécanisme et proposez trois corrections possibles avec leurs avantages et inconvénients.
2. **(4 pts)** Comment vérifieriez-vous le placement réel des pages avant et après correction ? Quelles commandes utilisez-vous, et quel indicateur vous paraît le plus fiable ?

> 💡 Qui a touché les pages en premier ? Le thread principal est sur le nœud 0. Pour vérifier, pense aux compteurs par nœud et au détail par mapping du processus.

---

## Partie 3 — Études de cas (40 points)

**Consigne** : avec documents. Structure chaque réponse avec des titres, des chiffres, des mécanismes et des commandes. Une réponse qui se contente de « optimiser » ou « augmenter la capacité » sans diagnostic ne peut pas obtenir la moyenne.

> ✍️ **Conseils de rédaction** : commence par la chronologie et les faits, classe les hypothèses par plausibilité, puis propose des actions priorisées par **impact / effort / risque**. Termine toujours par la mesure de l'effet et le plan de retour arrière.

### Cas 1 — Le carnet qui « rame le vendredi soir » (20 points)

Un service de tenue de carnet traite les mises à jour d'un instrument très liquide. La latence p99.9 passe de 80 µs en journée à 2 ms lors des pics d'activité du vendredi soir. Le débit de messages est multiplié par 4 pendant ces pics. Le CPU par cœur montre des migrations, des context switches, des IRQ réseau concentrées sur les cœurs de traitement, et `perf stat` indique une hausse des `LLC-load-misses`, des `dTLB-load-misses` et des `page-faults`. `turbostat` montre la fréquence qui passe de 3,6 à 3,0 GHz. `/proc/interrupts` montre que l'IRQ de la NIC tombe sur le cœur 6, qui exécute aussi un des threads de carnet. Les buffers sont alloués dynamiquement avec `std::vector` qui grandit pendant la journée.

**Questions** :

1. **(6 pts)** Identifiez au moins cinq facteurs explicatifs distincts et classez-les par ordre de plausibilité. Justifiez.
2. **(7 pts)** Proposez un plan d'investigation ordonné, avec les commandes et les précautions pour ne pas perturber la production.
3. **(7 pts)** Proposez un plan d'action priorisé (correctifs à court terme, changements structurels, prévention), en précisant pour chaque action le gain attendu, le coût et le risque.

> 💡 Classe les facteurs par mécanisme : code et allocation, système et IRQ, fréquence et thermique, effet du débit multiplié par 4. En production, commence par les observations passives et les deltas, et garde les outils intrusifs pour le banc.

### Cas 2 — Le passage à 2 Mo qui ne tient pas ses promesses (20 points)

Une équipe active `MADV_HUGEPAGE` sur des buffers de 1 Go et observe une amélioration moyenne, mais des pics de latence imprévisibles de plusieurs millisecondes pendant les heures de forte activité. `khugepaged` tourne, `compact_stall` augmente, `/proc/vmstat` montre des `thp_fault_alloc` élevés et `numastat` montre des HugePages réparties inégalement entre les nœuds. Le système tourne dans un conteneur avec une limite mémoire, sur un nœud NUMA dont la mémoire est très fragmentée par d'autres services.

**Questions** :

1. **(5 pts)** Expliquez pourquoi les pages géantes peuvent améliorer la moyenne tout en dégradant la queue.
2. **(5 pts)** Pourquoi le contexte conteneur et la fragmentation rendent-ils le comportement de THP difficile à maîtriser ?
3. **(5 pts)** Comparez deux stratégies : (a) THP avec `MADV_HUGEPAGE` et pré-touche au démarrage, (b) pool hugetlbfs explicite. Avantages, inconvénients, prérequis opérationnels.
4. **(5 pts)** Rédigez une recommandation opérationnelle en cinq points maximum, incluant la mesure et le plan de rollback.

> 💡 Une moyenne meilleure peut cacher une queue pire : qui déclenche les compactations, et que paie le conteneur dans son cgroup ? Compare ce qui est réservé à l'avance et déterministe avec ce qui est alloué à la demande, et termine par la mesure et le retour arrière.

---

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| **Diagnostic** | affirmations sans mécanisme | mécanismes corrects, hypothèses claires | hiérarchise, relie les couches, identifie les limites |
| **Mesure** | aucune métrique ou métrique inadaptée | métriques pertinentes, protocole simple | protocole contrôlé, queues, biais, coût de l'outil |
| **Correction** | solution unique non justifiée | plusieurs options, arbitrages | décision argumentée, risque, réversibilité, prévention |
| **Sécurité** | ignorée | mentionnée | intégrée aux arbitrages, pas de raccourci dangereux |
| **Communication** | confus | claire | synthétique, priorisée, actionnable |

### Barème détaillé (indicatif)

| Partie | Contenu | Points |
|---|---|---:|
| 1 | 10 questions × 3 pts | 30 |
| 2.1 | Budget de latence | 12 |
| 2.2 | Cache et cohérence | 10 |
| 2.3 | First-touch et NUMA | 8 |
| 3.1 | Cas « le carnet qui rame le vendredi soir » | 20 |
| 3.2 | Cas « le passage à 2 Mo » | 20 |
| **Total** | | **100** |

> **Consigne de correction** : toute réponse qui propose une optimisation sans mesure, ou qui désactive une protection de sécurité sans analyse de risque documentée, ne peut pas obtenir la note maximale sur le critère concerné.

---

## ✅ Auto-contrôle avant de rendre

- [ ] J'ai répondu à **toutes** les questions, même brièvement.
- [ ] Pour chaque question de mécanisme, j'ai nommé la **structure matérielle** (cache, ligne de 64 octets, TLB, MSR, IRQ, ordonnanceur) et relié au symptôme.
- [ ] Pour chaque mesure, j'ai distingué le **mesuré** du **supposé** et j'ai précisé les unités (`ns`, `µs`, `ms`).
- [ ] J'ai pensé à la **coordinated omission** et à la **queue** (p99, p99.9, max), pas seulement à la moyenne.
- [ ] Dans les exercices, j'ai montré les **formules** et signalé quand une somme de percentiles n'est pas un percentile du tout.
- [ ] Mes propositions d'action sont **priorisées** (impact, coût, risque), avec une **mesure de l'effet** et un **rollback** lorsque le réglage est système.
- [ ] J'ai pensé aux **prérequis opérationnels** (isolation, cœurs housekeeping, pools réservés, droits, BIOS, microcode) et aux **limites** de la VM ou du banc.
- [ ] En sécurité, je n'ai proposé ni désactivation de mitigations sur un serveur multi-clients, ni droits élargis « pour dépanner », sans analyse documentée.
- [ ] J'ai gardé du temps pour relire la **cohérence** entre le diagnostic, les chiffres et la conclusion.

---

## 📚 Pour réviser

| Si tu bloques sur… | Relis… |
|---|---|
| percentiles, jitter, TSC, tick-to-trade, banc de latence | [Module 1](02-module-1-latence.md) |
| pipeline, IPC, topologie, SMT, mitigations, BIOS | [Module 2](03-module-2-microarchitecture.md) |
| caches, ligne de 64 octets, localité, alignement, false sharing | [Module 3](04-module-3-caches.md) |
| TLB, pagination, page walk, THP, hugetlbfs, shootdowns | [Module 4](05-module-4-tlb.md) |
| NUMA, first-touch, `mbind`, `numactl`, `mlock` | [Module 5](06-module-5-numa.md) |
| ordonnancement, affinité, `isolcpus`, `nohz_full`, `rcu_nocbs`, IRQ | [Module 6](07-module-6-ordonnancement.md) |
| P-states, C-states, turbo, fréquence, `turbostat`, énergie | [Module 7](08-module-7-frequence-bios.md) |
| MESI, RFO, atomics, verrous, anneaux SPSC, contention | [Module 8](09-module-8-coherence.md) |
| `perf`, PMU, PEBS, échantillonnage, biais, coordinated omission | [Module 9](10-module-9-mesure.md) |
| budget tick-to-trade, architecture, kernel bypass, TP 6, audit | [Module 10](11-module-10-architecture.md) |
| formules et aide-mémoire commandes | [Annexe D](13-annexes.md#annexe-d--formulaire-et-aide-mémoire) |
| corrigés des TP et de l'examen | [Annexe E](13-annexes.md#annexe-e--corrigés-des-tp-et-de-lexamen) |

> **Dernier conseil** : un bon système HFT ne se reconnaît pas à sa moyenne, mais à ce qu'il sait faire quand tout va mal. Bonne chance ! 🎓

---

> [← Module 10](11-module-10-architecture.md) · [Index](README.md) · [Annexes →](13-annexes.md)
