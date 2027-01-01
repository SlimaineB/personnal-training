# Examen final et annexes — s'entraîner et réviser

> [← Module 10](11-module-10-runbook.md) · [Index](README.md)

## 📖 Mode d'emploi

Ce fichier regroupe :

1. le **format de l'examen** et une stratégie de temps ;
2. des **questions de compréhension** avec réponses détaillées ;
3. des **exercices de calcul** corrigés ;
4. deux **études de cas** avec une démarche modèle ;
5. les **annexes** : glossaire, checklists, aide-mémoire commandes, plan de révision sur 7 jours.

> **Méthode :** essaie de répondre **avant** d'ouvrir les corrections. L'examen évalue le raisonnement (hypothèse → mesure → interprétation → décision → limites), pas la mémorisation de sigles.

---

## 🎯 1. Format et stratégie

**Durée** : 2 h · **Barème** : 100 points · **Seuil conseillé** : 70/100.

| Partie | Contenu | Points | Temps conseillé |
|--------|---------|-------:|-----------------:|
| 1 | 10 questions de compréhension | 30 | 30 min (3 min/question) |
| 2 | 3 exercices d'analyse et de calcul | 30 | 35 min |
| 3 | 2 études de cas | 40 | 50 min |
| — | relecture | — | 5 min |

**Ce qui est évalué :**

- **Compréhension** : mécanisme correct, pas seulement le mot-clé.
- **Analyse** : hypothèses, unités, calculs, limites.
- **Décision** : options, arbitrages, risque, réversibilité.
- **Communication** : réponse claire, structurée, priorisée.

> Toute réponse qui propose une optimisation **sans mesure** ou qui désactive une **protection de sécurité sans analyse de risque documentée** ne peut pas obtenir la note maximale.

---

## 🧠 2. Partie 1 — Questions de compréhension (corrigé)

### Q1. Pourquoi un système à 50 µs de moyenne et 5 ms au p99 est-il inadapté à un flux d'ordres ?

**Réponse modèle.** La moyenne masque la queue : 1 % des ordres partent avec jusqu'à 5 ms de retard, soit 100 fois la moyenne. Pour un flux d'ordres, ce n'est pas une performance acceptable. Il faut suivre le p99, le p999, le taux de dépassement du budget, la distribution complète, et par étage (NIC, noyau, application). Une moyenne basse peut aussi cacher une **bimodalité** (deux populations de messages).

### Q2. Différence entre RSS, RPS, RFS et XPS. Quand chacun est-il utile ?

**Réponse modèle.**

- **RSS** : matériel, dans la NIC ; hash Toeplitz + RETA pour répartir les **flux** entre files. Par défaut sur NIC multi-queues.
- **RPS** : logiciel, dans le noyau ; répartit les paquets d'une file vers d'autres cœurs quand la NIC a trop peu de queues. Coûte une IPI et un déplacement de `sk_buff`.
- **RFS** : logiciel ; oriente RPS vers le cœur qui a traité le flux récemment, pour la localité cache. Utile avec beaucoup de flux.
- **XPS** : choisit la file Tx / le cœur d'émission selon le socket émetteur, pour aligner émission et NUMA.

Un flux critique : privilégier RSS + affinité IRQ, éviter RPS/RFS qui ajoutent des transferts entre cœurs.

### Q3. Pourquoi le coalescing peut-il améliorer le débit et dégrader le p99 ?

**Réponse modèle.** Le coalescing regroupe plusieurs paquets avant de déclencher l'IRQ : moins d'interruptions, moins de CPU, meilleur débit bulk. Mais le **premier** paquet du groupe attend le délai (`rx-usecs`) ou le nombre de paquets (`rx-frames`). Sur un flux peu dense, chaque paquet peut devenir « le premier » et subir l'attente complète : le p99 augmente. On mesure le compromis en comparant p99, CPU et débit avec coalescing désactivé puis réglé, à charge identique.

### Q4. Un buffer socket est augmenté et le p99 se dégrade. Explique le mécanisme et propose deux mesures.

**Réponse modèle.** Un buffer plus grand permet d'accumuler plus de paquets avant de les traiter : la file d'attente s'allonge et le temps passé dans le buffer augmente (bufferbloat). Deux mesures : (1) `ss -ti` pour observer la file et le `rwnd`, et `tc -s qdisc` pour les files d'émission ; (2) comparaison A/B avec un buffer borné, à charge identique, en regardant la distribution p50/p99. On peut aussi vérifier si l'application lit assez vite (débit de consommation, temps de traitement).

### Q5. Comparer AF_XDP, DPDK et RDMA sur la latence, la complexité et l'observabilité.

**Réponse modèle.**

| | AF_XDP | DPDK | RDMA / RoCE |
|---|---|---|---|
| Latence | très basse | très basse | la plus basse |
| Complexité | moyenne (UMEM, XDP, pilote) | très forte (tout à écrire) | très forte (PFC/ECN, réseau dédié) |
| TCP | non fourni | non fourni | non fourni (verbs) |
| Observabilité | moyenne (compteurs, XDP) | à construire | compteurs matériels |
| Intégration kernel | reste dans le kernel (socket + XDP) | espace utilisateur, VFIO | matériel dédié |

AF_XDP = bon compromis ; DPDK = contrôle maximal, coût maximal ; RDMA = mémoire distante, écosystème et réseau spécialisés.

### Q6. Pourquoi le timestamping matériel est-il préférable pour mesurer une latence d'ingestion ? Quelles conditions ?

**Réponse modèle.** Le timestamp matériel est pris au plus près de la ligne (MAC/PHY), avant l'IRQ, l'ordonnanceur et les copies : il ne confond pas réseau et logiciel. Conditions : NIC et pilote compatibles (`ethtool -T`), activation côté socket (`SO_TIMESTAMPING`) et driver, lecture correcte des timestamps (y compris via `MSG_ERRQUEUE` pour l'émission), et **conversion du domaine PHC** vers l'horloge de comparaison. Sans conversion, la mesure est ininterprétable.

### Q7. Différence entre offset, dérive et jitter d'horloge. Comment se manifestent-ils ?

**Réponse modèle.** L'**offset** est l'écart instantané (ns/µs) : il décale toutes les mesures d'une constante. La **dérive** est la pente de l'offset dans le temps (ppm) : l'écart grandit lentement, par exemple 3,6 ms par heure à 1 ppm. Le **jitter** est la variation rapide autour de la tendance : les mesures sautent d'un instant à l'autre. Un offset constant se compense ; une dérive se corrige par asservissement ; un jitter élevé peut rendre le servo instable.

### Q8. Pourquoi une capture `tcpdump` permanente est-elle dangereuse ? Alternative ?

**Réponse modèle.** Elle consomme du CPU (copies, traitement des filtres), de la mémoire (ring buffer), du disque et expose des données sensibles. Une capture non bornée peut remplir le disque, perturber les journaux et **créer** la latence recherchée. Alternative : compteurs permanents peu coûteux + capture **déclenchée**, filtrée (port/hôte strict), bornée (snaplen, durée, taille, rotation), sur disque dédié, avec contrôle d'accès.

### Q9. Un flux multicast saute des numéros de séquence sans drop NIC visible. Causes et vérifications ?

**Réponse modèle.** Causes possibles : drop dans un switch congestionné (buffer partagé), ACL/filtre, adhésion IGMP/SSM incorrecte, buffer applicatif ou socket qui déborde, déséquencement ou doublon, capture incomplète, émetteur en retard. Vérifications : côté switch (compteurs, PIM, IGMP, QoS), côté hôte (`ethtool -S`, `softnet_stat`, filtres matériels, compteurs par file), côté application (détection de gap, logs, profondeur de file, corrélation avec la charge).

### Q10. Pourquoi un basculement actif/passif non testé n'est-il pas une redondance fiable ? Trois éléments à vérifier.

**Réponse modèle.** Parce que le standby peut ne pas être prêt (configuration, sessions, horloge), la détection peut dépendre du composant fautif, et le temps de rétablissement applicatif peut être long ou provoquer des doublons. À vérifier : (1) le standby est chaud et à jour (config, versions, PTP) ; (2) la détection est indépendante et le temps de convergence mesuré ; (3) la session applicative (FIX/TCP) se rétablit sans ordre dupliqué, avec un rollback testé.

---

## 🧮 3. Partie 2 — Analyse et calcul (corrigés)

### Exercice 2.1 — Budget et BDP (12 points)

**Données.** Lien 10 Gbit/s, RTT 120 µs, budget de bout en bout 1 500 µs. Mesures : p50 780 µs, p99 1 420 µs.

#### 2.1.1 BDP et paquets en vol (4 pts)

```text
débit = 10 Gbit/s = 10e9 / 8 = 1,25e9 octets/s = 1,25 Go/s
BDP   = 1,25e9 × 120e-6 = 150 000 octets
paquets de 1 500 o = 150 000 / 1 500 = 100 paquets
buffer de départ (2 × BDP) = 300 000 octets ≈ 293 Ko
```

**Réponse :** BDP = **150 000 octets**, **100 paquets** de 1 500 o, buffer initial proposé **2 × BDP = 300 000 octets** (à partager entre flux, cohérent avec les rings et la fenêtre TCP).

#### 2.1.2 Marge relative (4 pts)

```text
marge = 1 500 − 1 420 = 80 µs
marge relative = 80 / 1 500 ≈ 5,3 %
```

**Réponse :** 5,3 % de marge. C'est faible : le p99 est une **estimation** sur un nombre fini d'échantillons, le **max** peut être plus haut, et une rafale ou une perte TCP peut ajouter des centaines de µs à quelques ms. La marge doit être justifiée par un test de rafale et un p999, pas seulement par un p99 confortable.

#### 2.1.3 Buffer à 10 × BDP, p99 à 2 ms (4 pts)

**Explication probable :** **bufferbloat**. Un buffer de 1,5 Mo dans les sockets, le qdisc ou les rings absorbe les rafales en accumulant les paquets ; la file se vide plus lentement et chaque paquet attend davantage. Le débit moyen peut rester identique, mais le p99 monte.

**Expérience :** revenir à un buffer borné (2 × BDP), même charge ouverte, même topologie, même durée ; comparer p50, p99, profondeur de file (`ss -ti`, `tc -s qdisc`) et débit. Si p99 baisse sans perte de débit, le bufferbloat est confirmé. Vérifier aussi qu'aucune capture ou instrumentation n'a été ajoutée entre les deux mesures.

---

### Exercice 2.2 — Capacité poll-mode (10 points)

**Données.** 8 cœurs à 3,2 GHz. DPDK : 180 cycles/paquet. Kernel : 1 200 cycles/paquet. Cible : 12 Mpps.

#### 2.2.1 Capacité théorique par cœur (3 pts)

```text
DPDK   : 3,2e9 / 180  ≈ 17,78 Mpps par cœur
kernel : 3,2e9 / 1200 ≈  2,67 Mpps par cœur
```

#### 2.2.2 Cœurs nécessaires et marge (4 pts)

```text
DPDK   : 12 / 17,78 ≈ 0,675 → 1 cœur théorique
kernel : 12 / 2,67  ≈ 4,49  → 5 cœurs théoriques
```

**Réponse avec marge (60–70 % de charge par cœur, plus le système) :**

- **DPDK** : 1 cœur pour les données, mais il faut **au moins un cœur système/observabilité** et **un cœur de réserve** (ou accepter une marge moindre). Proposition : 1 cœur data + 1 cœur système + 1 réserve, soit 3 cœurs sur 8. Si on veut rester sous 70 % sur le cœur data, 1 cœur DPDK suffit pour 12 Mpps (67,5 %) mais la marge est mince en cas de rafale.
- **Kernel** : 5 cœurs théoriques = ~90 % d'utilisation, **inacceptable**. À 65 %, il faut `12 / (0,65 × 2,67) ≈ 6,9`, soit **7 cœurs** pour les données… et il ne reste qu'un cœur pour le système, avec zéro réserve. Conclusion : le profil kernel **ne tient pas la cible avec une marge saine** sur 8 cœurs ; il faut plus de cœurs, réduire la cible, ou passer à AF_XDP/DPDK.

#### 2.2.3 Pourquoi la capacité réelle est inférieure (3 pts)

- accès mémoire et cache misses (le paquet n'est pas dans le cache chaud) ;
- accès NUMA distants, bande passante mémoire limitée ;
- PCIe, largeur de bus, contention ;
- fréquence effective (turbo qui retombe, thermiques), hyperthreading partagé ;
- travail de contrôle (IRQ, management, supervision, logs) ;
- taille et variabilité des batchs, parsing applicatif plus lourd que prévu.

---

### Exercice 2.3 — Horloges (8 points)

**Données.** Offsets PTP (µs) sur 60 s : `[10, 8, 6, 4, 2, 0, −2, −4]`. Seuil de dérive : 1 ppm. Offset max admissible : 50 µs.

#### 2.3.1 Moyenne, max absolu, dérive (3 pts)

```text
somme = 10+8+6+4+2+0−2−4 = 24
moyenne = 24 / 8 = 3 µs
max absolu = 10 µs
dérive = (offset_final − offset_initial) / durée
       = (−4 − 10) / 60 = −14/60 ≈ −0,233 µs/s = −0,233 ppm
```

#### 2.3.2 Statut (3 pts)

**OK** au sens des seuils : offset max 10 µs < 50 µs, |dérive| 0,233 ppm < 1 ppm. **Mais** la dérive est monotone et non nulle : c'est une **tendance**, pas du bruit. À surveiller ; si elle persiste, l'offset admissible de 50 µs serait atteint en ~215 s (3 min 35 s). On alerte donc sur la **pente** avant de dépasser le seuil absolu.

#### 2.3.3 Holdover de 10 min (2 pts)

À 0,233 ppm, l'erreur accumulée en 10 min vaut :

```text
0,233 µs/s × 600 s ≈ 140 µs
```

C'est **supérieur** au seuil de 50 µs : le holdover maximal tolérable est d'environ `50 / 0,233 ≈ 215 s` (~3 min 35 s). Comportement recommandé : bascule sur un GM de secours si disponible, alerte, et suspension des décisions dépendant d'une comparaison fine au-delà de la durée de holdover tolérée.

---

## 🧩 4. Partie 3 — Études de cas (corrigés)

### Cas 1 — La passerelle qui « perd des ticks » (20 points)

**Contexte.** Flux multicast. Compteurs NIC sans drop visible, mais gaps de séquence croissants aux heures de pointe. CPU total 55 %, un cœur à 100 %, IRQ NIC concentrées sur ce cœur. p99 de 80 µs à 1,8 ms. Capture permanente. Buffer socket augmenté récemment.

#### 4.1 Causes plausibles classées (6 pts)

1. **Saturation locale d'un cœur** : IRQ et softirq concentrées ; le cœur traite IRQ + application + capture, `time_squeeze` probable.
2. **Affinité IRQ / RSS dégradée** : plusieurs files sur le même cœur, RETA biaisée ou `irqbalance` qui a déplacé les IRQ.
3. **Buffer socket surdimensionné** : transforme un drop en attente ; allonge la file applicative et le p99 (bufferbloat).
4. **Capture permanente** : ajoute du CPU, des copies et du disque, et peut créer les gaps.
5. **Ring/NAPI mal dimensionné par rapport à la charge par cœur** : `rx_no_buffer_count`, `time_squeeze`.
6. **Cause réseau/switch** : rafale multicast, buffer partagé du switch, QoS, adhésion IGMP — moins probable si corrélé au cœur chaud, mais à vérifier.

Classement : local/CPU et IRQ d'abord, puis buffer/capture, puis réseau.

#### 4.2 Plan d'investigation avec commandes et précautions (7 pts)

1. **Préserver l'état** avant de toucher : `ethtool -S`, `ethtool -g`, `ethtool -c`, `grep eth0 /proc/interrupts`, `cat /proc/net/softnet_stat`, `ss -tin`, `mpstat -P ALL 1`, `ps -eo pid,psr,pcpu,comm`.
2. **Corréler** les gaps avec les timestamps et le cœur chaud. Deux relevés à 60 s d'intervalle pour les deltas.
3. **Borner la capture** : l'arrêter ou la remplacer par une capture 10 s filtrée, `-s 128`, sur disque dédié.
4. **Vérifier l'affinité** : `cat /proc/irq/<n>/smp_affinity_list`, `systemctl status irqbalance` ; comparer les files RSS actives (`ethtool -x`, compteurs par file).
5. **Vérifier NAPI/ring/coalescing** : `ethtool -g`, `ethtool -c`, `net.core.netdev_budget`, `time_squeeze`.
6. **Vérifier le buffer applicatif** : profondeur de file, vitesse de lecture, `ss -ti` (`rwnd`, `Recv-Q`).

Précaution : une modification à la fois, noter les valeurs d'origine, ne pas redémarrer avant d'avoir conservé les preuves, pas de capture illimitée.

#### 4.3 Correction à court et moyen terme, risque et rollback (7 pts)

**Court terme :**

- arrêter/borner la capture permanente ;
- redistribuer les IRQ sur des cœurs distincts (une file → un cœur), désactiver `irqbalance` pour ces IRQ ou bannir les IRQ critiques ;
- revenir à un buffer socket borné ;
- si le CPU reste saturé, réduire le coalescing (ou l'augmenter prudemment si le CPU est le goulot), ajuster le ring par paliers documentés.

**Moyen terme :**

- isoler les cœurs (`isolcpus`, `nohz_full`, `rcu_nocbs`), dédier un cœur aux IRQ, un au polling, un à l'application ;
- vérifier le placement NUMA ;
- tester en rafale (charge ouverte) et ajouter des alertes sur `time_squeeze`, p99 par cœur, gaps ;
- réévaluer le besoin de capture et la politique de rétention.

**Risques :** couper la capture peut réduire la visibilité ; déplacer des IRQ peut créer un nouveau déséquilibre ; réduire le buffer peut augmenter les drops en rafale si l'application ne lit pas assez vite.

**Rollback :** noter les affinités d'IRQ, tailles de ring, coalescing et buffers avant modification ; revenir valeur par valeur ; surveiller p99, drops et gaps après chaque changement.

---

### Cas 2 — Le bypass qui coûte plus qu'il ne rapporte (20 points)

**Contexte.** Migration d'un service de market data vers DPDK pour gagner 30 µs. Après migration : p50 baisse, p99 se dégrade, observabilité difficile, plus de `tcpdump`, faille dans un pilote. La direction demande le retour ; le rollback n'a jamais été testé.

#### 4.4.1 Pourquoi la médiane s'améliore mais le p99 se dégrade (5 pts)

Le bypass supprime les coûts **nominaux** (IRQ, copies, réveil), ce qui améliore le cas typique. Mais il introduit de nouveaux coûts **variables** : batch plus grand, contention sur un cœur unique, drops mempool silencieux, affinité/NUMA, règles de flow, pauses thermiques, absence de TCP (le flux applicatif doit gérer les reprises). Ces facteurs frappent la **queue** de distribution : le p50 reste bon, le p99 se dégrade. Ajoute à cela l'absence d'observabilité, qui empêche de voir la cause.

#### 4.4.2 Facteurs non fonctionnels négligés, par impact (5 pts)

1. **Observabilité** : pas de compteurs par file/lcore, pas de capture, pas de p99 par étage → aveugle en incident.
2. **Sécurité** : pilote vulnérable, IOMMU/capabilities, ACL absentes du plan de données.
3. **Réversibilité** : rollback jamais testé, pas de chemin de repli kernel.
4. **Compétences et exploitation** : équipe non formée, astreinte, diagnostic.
5. **Dimensionnement** : batchs, mempool, cœurs, marge, NUMA.
6. **Coût total** : cœurs dédiés, chaleur, maintenance, dette.

#### 4.4.3 Plan de retour arrière et de validation (5 pts)

1. **Geler** les changements et **préserver** les preuves (compteurs, configs, versions, logs).
2. **Préparer** l'environnement kernel : image précédente, config NIC, IRQ, buffers, tests de fumée.
3. **Basculer** progressivement (canary/shadow) vers le chemin kernel ou l'ancienne version, en surveillant p50/p99, drops, gaps, sessions.
4. **Valider** : p99 dans le budget, aucun drop, sessions OK, ordres non dupliqués, réconciliation.
5. **Décider** : retour complet ou correction de la migration, avec critères de rollback définis à l'avance.
6. **Documenter** : post-mortem, ADR, mise à jour du runbook et du plan de test.

#### 4.4.4 Cinq recommandations pour un futur projet de bypass (5 pts)

1. **Partir du budget et du p99**, pas du p50 : critères d'acceptation sur p50/p99/p999, drops et erreurs.
2. **Construire l'observabilité d'abord** : compteurs par lcore/file, heartbeat, captures par miroir, corrélation horodatée.
3. **Prévoir le rollback dès le premier jour** et le tester avec des données réelles.
4. **Traiter la sécurité comme un critère de conception** : IOMMU, moindre privilège, ACL, firmware, revue du pilote.
5. **Dimensionner avec marge** : cœurs système/réserve, mempool, hugepages, NUMA, test de saturation et de chaos.

---

## 📚 5. Annexe A — Glossaire essentiel

| Terme | Définition opérationnelle |
|-------|---------------------------|
| **AF_XDP** | socket Linux exposant des rings de paquets à l'espace utilisateur via un pilote compatible et un programme XDP |
| **BDP** | *Bandwidth-Delay Product* : débit × RTT ; octets nécessaires « en vol » pour remplir le lien |
| **Bufferbloat** | accumulation de paquets dans des buffers surdimensionnés, qui augmente la latence sans débit utile |
| **Busy polling** | attente active (sans dormir) pendant un temps borné pour supprimer le coût de réveil |
| **Cgroup v2** | contrôle hiérarchique des ressources (CPU, mémoire, périphériques) |
| **Coalescing** | regroupement de plusieurs paquets avant interruption ; réduit les IRQ mais retarde le premier paquet |
| **Colocation** | placement physique près de l'exchange pour réduire la propagation |
| **Conflation** | ne garder que le dernier état d'un instrument ; réduit la charge mais perd la séquence et ajoute de la latence |
| **Coordinated omission** | biais où les requêtes qui auraient dû partir pendant une pause ne sont pas mesurées |
| **DMA** | transfert mémoire direct entre la NIC et la RAM, sans le CPU |
| **DPDK** | pilotes poll-mode et bibliothèques en espace utilisateur pour un traitement réseau très rapide |
| **Dérive** | variation lente de l'offset d'une horloge, en ppm |
| **eBPF / XDP** | programmes vérifiés exécutés dans le noyau, tôt dans la réception pour filtrer, compter ou rediriger |
| **ECN** | marquage de congestion sans perte |
| **Error budget** | dégradation tolérée par un SLO sur une fenêtre |
| **FIX** | protocole standardisé de sessions d'ordres et d'exécution |
| **GRO / GSO / TSO** | agrégation/segmentation de segments réseau ; réduisent le coût par paquet mais peuvent modifier la latence et la visibilité |
| **Head-of-line blocking** | un message lent/bloquant retarde tous les suivants dans une file partagée |
| **HdrHistogram** | histogramme logarithmique borné, fusionnable, pour percentiles de latence |
| **Holdover** | maintien de l'horloge sur sa dernière fréquence stable quand la référence disparaît |
| **Hugepage** | page mémoire de 2 Mo ou 1 Go, réduisant la pression TLB |
| **IOMMU** | unité de traduction des adresses DMA ; isole les périphériques et permet VFIO |
| **IRQ / MSI-X** | interruption matérielle, par file dans le cas de MSI-X, dirigée vers un cœur |
| **Jitter** | variation rapide de la latence ou de l'offset |
| **Kernel bypass** | traitement réseau en espace utilisateur contournant tout ou partie de la pile kernel |
| **Kill switch** | mécanisme indépendant d'arrêt ou de limitation des ordres |
| **Loi de Little** | `L = λ × W` : nombre moyen d'éléments = débit × temps moyen dans le système |
| **mTLS** | TLS mutuel : client et serveur s'authentifient par certificat |
| **NAPI** | alternance interruption puis polling borné du ring côté noyau |
| **NIC** | carte réseau : PHY, MAC, DMA, rings, filtres, horloge |
| **NUMA** | architecture mémoire non uniforme ; les accès distants sont plus lents |
| **Offset** | écart instantané entre une horloge locale et la référence |
| **PCIe** | bus série entre la NIC et le CPU/la mémoire ; génération et largeur comptent |
| **Percentile** | valeur sous laquelle se trouve un pourcentage donné des observations |
| **PHC** | horloge matérielle PTP de la NIC (`/dev/ptpN`) |
| **Poll mode** | le cœur interroge les descripteurs en boucle au lieu d'attendre une IRQ |
| **PTP** | IEEE 1588, synchronisation fine des horloges sur réseau local |
| **RDMA / RoCE** | accès mémoire direct entre machines ; RoCE transporte RDMA sur Ethernet |
| **Ring** | tableau circulaire de descripteurs entre la NIC et le pilote |
| **RSS / RETA** | hachage matériel des flux et table de correspondance hash → file |
| **RPS / RFS / XPS** | répartition logicielle, localité applicative, sélection du cœur d'émission |
| **RTT** | temps aller-retour |
| **SLI / SLO / SLA** | indicateur mesuré / objectif interne / engagement externe |
| **`SO_BUSY_POLL`** | option socket de polling kernel borné |
| **`SO_TIMESTAMPING`** | option socket de timestamps logiciels ou matériels |
| **Tail latency** | latence des percentiles élevés (p99, p999) |
| **TCP_NODELAY** | désactive Nagle pour envoyer immédiatement les petits messages |
| **TSC** | compteur de cycles CPU, à utiliser avec précautions |
| **VFIO** | accès utilisateur contrôlé à un périphérique PCIe, sous garde IOMMU |
| **Zerocopy** | techniques évitant certaines copies user/kernel, avec un coût de gestion |

---

## ✅ 6. Annexe B — Checklists

### B.1 Audit d'un serveur faible latence

- [ ] `lscpu`, `numactl -H`, `lstopo` : topologie notée.
- [ ] NIC et buffers sur le même nœud NUMA (`numa_node`).
- [ ] `ethtool -i` : pilote et firmware versionnés.
- [ ] `ethtool -g` : rings cohérents avec la charge et la rafale.
- [ ] `ethtool -l` / `ethtool -x` : queues et RETA vérifiées.
- [ ] `ethtool -c` : coalescing connu et voulu.
- [ ] `/proc/interrupts` : IRQ réparties, aucun cœur absorbé.
- [ ] `irqbalance` maîtrisé (désactivé ou banni pour les IRQ critiques).
- [ ] `/proc/net/softnet_stat` : deltas `dropped` et `time_squeeze` nuls.
- [ ] `ethtool -S` : deltas drops/erreurs/pause nuls.
- [ ] `ethtool -T` : timestamping matériel disponible et activé.
- [ ] Hugepages réservées et placées sur le bon nœud.
- [ ] `ss -tin` : pas de retransmissions ni de `unacked` anormaux.
- [ ] `tc -s qdisc` : pas de backlog anormal.

### B.2 Checklist de déploiement

- [ ] Version, config, firmware et ADR archivés.
- [ ] Tests de fumée, de charge et de saturation passés.
- [ ] Test de rollback réussi.
- [ ] Observabilité en place : compteurs, alertes, dashboards.
- [ ] Runbook à jour et testé par un tiers.
- [ ] Accès de secours et canal hors bande disponibles.
- [ ] Fenêtre de déploiement et responsable nommés.
- [ ] Critères de rollback écrits.

### B.3 Runbook d'incident « latence réseau »

- [ ] Qualifier : flux touché, fenêtre, p50 vs p99, débit, drops.
- [ ] Préserver : `ethtool -S`, `softnet_stat`, `ss -ti`, `mpstat`, logs.
- [ ] Vérifier chemin physique : CRC, pause, lien, vitesse négociée.
- [ ] Vérifier ring / NAPI / IRQ / coalescing.
- [ ] Vérifier buffer et file applicative.
- [ ] Vérifier l'horloge (offset PTP, holdover).
- [ ] Vérifier le réseau : switch, multicast, ACL, gaps.
- [ ] Une modification à la fois ; noter valeur avant/après.
- [ ] Stabiliser avant d'investiguer si impact financier.
- [ ] Post-mortem programmé.

### B.4 Checklist sécurité et isolation

- [ ] Processus non-root, capabilities minimales (`getpcaps`).
- [ ] IOMMU activé, groupes VFIO isolés.
- [ ] seccomp / LSM / systemd durci et testé avec la charge réelle.
- [ ] Plan de management séparé (VLAN, VRF ou hors bande).
- [ ] Deny par défaut sur le plan de données, sortie filtrée.
- [ ] Secrets dans un coffre, rotation testée, jamais en env/CLI/log.
- [ ] mTLS / sessions authentifiées, protection contre le rejeu.
- [ ] Journal d'audit asynchrone, borné, protégé en écriture.
- [ ] Kill switch testé et indépendant.
- [ ] SBOM, signatures, firmware et pilotes à jour et testés.

### B.5 Checklist capacité et benchmark

- [ ] Charge ouverte, cadence vérifiée, pas d'omission coordonnée.
- [ ] Warm-up séparé, durée suffisante, soak prévu.
- [ ] Effectifs suffisants pour les percentiles annoncés.
- [ ] Histogrammes complets, fusionnables, corrigés ou bruts documentés.
- [ ] Débit, latence et ressources mesurés ensemble.
- [ ] Variance run-to-run et intervalle de confiance.
- [ ] Comportement en saturation testé (rejet propre, backpressure, kill switch).
- [ ] Versions et topologie archivées.

### B.6 Checklist go-live et migration

- [ ] Preuves d'acceptation réunies (p99, p999, drops, PTP, sécurité, bascule, rollback).
- [ ] Revue go/no-go avec responsable nommé.
- [ ] Canary / shadow / blue-green choisi et configuré.
- [ ] Critères de rollback et de passage écrits, date de fin fixée.
- [ ] Réconciliation des ordres et des sessions prévue.
- [ ] Runbook et contacts à jour, astreinte briefée.
- [ ] Post-mortem et suivi des actions planifiés.

---

## 🛠️ 7. Annexe C — Aide-mémoire commandes

### Inventaire et lecture seule

```bash
ip -br link
ip -s link show eth0
ethtool eth0
ethtool -i eth0
ethtool -g eth0
ethtool -c eth0
ethtool -l eth0
ethtool -x eth0
ethtool -T eth0
ethtool -S eth0 | grep -Ei 'drop|miss|err|pause|fifo|nombuf'
lspci -vv | grep -E 'Ethernet|LnkCap|LnkSta'
numactl -H
lscpu
lstopo --of console 2>/dev/null
cat /sys/class/net/eth0/device/numa_node
cat /sys/class/net/eth0/device/ptp/ptp*/clock_name 2>/dev/null
```

### Noyau, IRQ, socket

```bash
grep eth0 /proc/interrupts
for i in /proc/irq/*/smp_affinity_list; do echo "$i: $(cat $i)"; done
cat /proc/net/softnet_stat
nstat -az
ss -tin
ss -lnt
ss -tan
tc -s qdisc show dev eth0
mpstat -P ALL 1
```

### Horloge et PTP

```bash
timedatectl
chronyc tracking
chronyc sources -v
pmc -u -b 0 'GET TIME_STATUS_NP'
ptp4l -i eth0 -m -s
phc2sys -s eth0 -c CLOCK_REALTIME -m
```

### Capture et trace (à borner)

```bash
tcpdump -i eth0 -nn -tttt -s 128 -c 1000 'udp port 12345'
tshark -r capture.pcap -Y 'tcp.port == 4001' \
  -T fields -e frame.time_epoch -e tcp.seq -e tcp.ack -e tcp.len
perf stat -e cycles,instructions,cache-misses -- sleep 5
perf record -F 99 -g -p <pid> -- sleep 10
perf sched latency -p <pid>
bpftrace -e 'tracepoint:syscalls:sys_enter_recvfrom { @[pid] = count(); }'
```

### Calculs utiles

```text
Débit utile (Go/s)          = Gbit/s / 8
pps Ethernet (trame S)      ≈ débit_bps / (8 × (S + 20))
BDP (octets)                = débit_octets/s × RTT_s
Attente M/M/1               = ρ / (μ − λ)
Débit max (fenêtre W, RTT)  ≈ W / RTT
Capacité par cœur (Mpps)    ≈ fréquence_Hz / cycles_par_paquet / 1e6
1 ppm                       = 1 µs/s = 3,6 ms/h = 86,4 ms/jour
PTP offset                  = ((t2 − t1) − (t4 − t3)) / 2
PTP délai                   = ((t2 − t1) + (t4 − t3)) / 2
Volume capture              ≈ pps × (snaplen + en-têtes) × 8
```

### Fichiers de configuration à connaître

```bash
/etc/sysctl.d/*.conf
/proc/sys/net/core/{rmem_max,wmem_max,netdev_budget,netdev_budget_usecs,busy_poll,busy_read}
/proc/sys/net/ipv4/{tcp_rmem,tcp_wmem,tcp_window_scaling,tcp_slow_start_after_idle,tcp_limit_output_bytes,tcp_autocorking}
/sys/class/net/eth0/queues/rx-*/rps_cpus
/sys/class/net/eth0/queues/tx-*/xps_cpus
/proc/sys/net/core/rps_flow_cnt
/etc/systemd/system/*.service
```

---

## 🗓️ 8. Plan de révision sur 7 jours

| Jour | Contenu | Objectif |
|------|---------|----------|
| **J1** | Chapitre 0 + Module 1 | vocabulaire, trajet d'un paquet, budget, p99, loi de Little |
| **J2** | Modules 2 et 3 | ring, DMA, RSS, IRQ, NAPI, TCP/UDP, BDP, Nagle |
| **J3** | Module 4 | poll mode, AF_XDP, DPDK, RDMA, observabilité, sécurité |
| **J4** | Modules 5 et 6 | PTP, offsets, timestamping, diagnostic, captures |
| **J5** | Modules 7 et 8 | architecture, domaines de panne, multicast, sécurité |
| **J6** | Modules 9 et 10 | benchmarks, charge ouverte, capacité, SLO, runbook, rollback |
| **J7** | Examen blanc | 2 h sans notes, puis correction et revue des erreurs |

**Chaque jour :** 20 min de schémas à main levée (trajet d'un paquet, ring, RSS, PTP, budget), 2 calculs (pps, BDP, ppm, capacité), et une explication orale de 3 minutes sur un concept, sans notes.

---

## ✅ Ce que tu sais faire maintenant

- Passer l'examen en structurant tes réponses : mécanisme → application → limites → décision.
- Résoudre les calculs types : BDP, pps, capacité, dérive, holdover, marge.
- Mener les deux études de cas avec une démarche reproductible.
- T'orienter dans le glossaire, les checklists et les commandes.

> **Dernier conseil :** le jour de l'examen, écris les **unités** et les **hypothèses** avant les calculs, et termine chaque réponse par une phrase de **limite** ou de **compromis**. C'est souvent ce qui distingue une réponse correcte d'une réponse solide.

---

[← Module 10](11-module-10-runbook.md) · [Index](README.md)
