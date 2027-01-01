# Module 6 — Temps et latence de bout en bout

> [← Module 5](06-module-5-ticks-stockage.md) · [Index](README.md) · [Module 7 →](08-module-7-deploiement-exploitation.md)

## 📖 Leçon du jour

Tu vas apprendre à décomposer **tick-to-trade**, **tick-to-ack** et **round-trip** sans mélanger les horloges, puis à mesurer une distribution fiable malgré files, charge fermée et warm-up. Tu transformeras ces mesures en **SLI/SLO** et budget d'erreur, reliés à la capacité par la loi de Little. Le module finit par le TP 6, ses pièges de benchmark et un incident type en pic de volatilité.

**Durée** : 4 h 30 · **Prérequis** : modules 1 à 5 · **TP associé** : TP 6.

---

## 🏠 L'analogie du prof : la course de relais et ses chronométreurs

Imagine un relais chronométré par plusieurs juges, chacun avec sa montre. Le **tick-to-trade** est le temps entre le passage du témoin (tick reçu) et l'élan de ton relayeur (ordre envoyé) : il s'arrête chez toi. Le **tick-to-ack** va jusqu'à l'accusé du juge à l'arrivée ; le **round-trip** part de l'élan et s'arrête à l'accusé. Si les montres ne sont pas synchronisées, comparer l'heure de deux juges mesure leur **décalage**, pas la course. Les coureurs peuvent aussi **attendre au relais** : c'est la file, là où le pire se cache. Enfin, si tu lances un coureur toutes les secondes même quand le précédent est bloqué (**charge ouverte**), tu vois la vraie attente ; si tu attends qu'il finisse avant de lancer le suivant (**charge fermée**), tu omets les coureurs dus pendant le blocage.

---

## 6.1 Décomposer la latence sans mélanger les horloges

| Grandeur | Définition | Piège |
|---|---|---|
| **Tick-to-trade** | Réception d'un tick → envoi de l'ordre : réception, décodage, carnet, décision, risk, sérialisation, envoi | Ne mesure pas l'exécution chez la venue |
| **Tick-to-ack** | Réception du tick → accusé : ajoute aller-retour, file et traitement de la venue | Change de domaine d'horloge ; ce n'est pas un tick-to-trade lent |
| **Round-trip** | Envoi d'un ordre → accusé ou exécution | Se mesure par sonde ou timestamp matériel de boucle |
| **Ingestion** | Arrivée réseau → disponibilité dans le système | Dépend du point de départ choisi |

Un **tick-to-trade de 50 µs** avec un **round-trip de 2 ms** ne signifie pas que l'ordre est exécuté en 50 µs. `cancel-to-ack` et `replace-to-ack` sont des SLI distincts : l'annulation est souvent plus critique que l'envoi, car elle limite l'exposition.

### Nommer chaque point de capture

Nomme `t_venue` (venue ou flux), `t_nic` (timestamp matériel à la réception), `t_rx` (réception applicative), `t_decoded`, `t_book`, `t_decision`, `t_risk`, `t_sent` (écriture socket réussie), `t_ack` et `t_fill` (exécution). Les latences par étage sont les différences **adjacentes**. Documente si le tick-to-trade s'arrête à l'écriture socket ou à la sortie du processus.

| Segment | Formule | Piège |
|---|---|---|
| Ingestion | `t_rx - t_nic` | horodatage noyau désactivé, horloge non matérielle |
| Décodage | `t_decoded - t_rx` | allocations et GC dans le chemin chaud |
| Carnet | `t_book - t_decoded` | copie complète du carnet, lock global |
| Décision | `t_decision - t_book` | rafraîchissement de config à chaud |
| Pré-trade | `t_risk - t_decision` | appel réseau synchrone, cache froid |
| Sortie | `t_sent - t_risk` | batching, Nagle, congestion |
| Aller venue | `t_ack - t_sent` | comparer ack FIX et ack multicast |
| Exécution | `t_fill - t_ack` | confondre accusé et exécution |

> ⚠️ **Piège** : ne somme jamais des percentiles, car `p99(A+B) != p99(A) + p99(B)`. Les queues peuvent être corrélées ou décorrélées. Mesure le bout en bout sur le même échantillon, ou recompose la distribution à partir d'histogrammes par étage et d'événements corrélés par identifiant.

Présente **(p50, p99)** voire **(p50, p99, p99.9, max)** avec le **nombre d'événements** et la charge. Une moyenne de 60 µs avec un p99.9 de 3 ms peut être inacceptable pour une stratégie sensible à la queue ; 90 µs avec un p99.9 de 150 µs peut convenir.

### La timeline tick-to-trade et ses domaines d'horloge

```mermaid
sequenceDiagram
    participant V as Venue (domaine PTP venue)
    participant N as NIC (PHC locale)
    participant A as Application (CLOCK_MONOTONIC)
    V->>N: Tick de marché, horodaté t_venue
    Note over N: t_nic : timestamp matériel à la réception
    N->>A: t_rx : réception applicative
    Note over A: Décodage t_decoded, carnet t_book
    Note over A: Décision t_decision, risk t_risk
    A->>N: Ordre, t_sent après écriture socket
    N->>V: Aller réseau
    V-->>N: Accusé t_ack, autre domaine d'horloge
    N->>A: Notification d'accusé
    Note over V,A: tick-to-trade = t_sent - t_rx, même domaine local
    Note over V,A: tick-to-ack = t_ack - t_rx, offset à borner
```

📐 **[Schéma : décomposition de la latence et domaines d'horloge](diagrams/latence-horloges.svg)**

---

## 6.2 Domaines d'horloge, PTP et incertitude

Trois horloges coexistent : **murale** (`CLOCK_REALTIME`, UTC, sujette aux sauts NTP et secondes intercalaires), **monotone** (`CLOCK_MONOTONIC`, idéale pour les durées sur une machine) et **matérielle du NIC** (PHC, souvent PTP). Mesure les durées locales avec l'horloge monotone ; pour corréler avec l'extérieur, utilise un timestamp matériel et une source PTP.

Un timestamp de venue et un timestamp local appartiennent à deux domaines : `t_local - t_venue = latence_vraie + (C_local - C_venue)`. Sans borne sur l'offset, la différence n'est pas interprétable. Avec PTP, l'offset résiduel typique va de **quelques centaines de nanosecondes à quelques microsecondes** selon réseau, commutateurs et charge ; un offset non borné de 2 ms rend inutile un SLO de 100 µs. Si `|offset| <= e` et `|skew| <= s`, la latence vraie est dans `[mesure - e - s, mesure + e + s]`. Documente `e` et la qualité de synchronisation : **un timestamp sans domaine est une dette de mesure**.

**PTP (IEEE 1588)** utilise un **grandmaster**, les messages `Sync`/`Follow_Up` et `Delay_Req`/`Delay_Resp`, et des commutateurs transparent ou boundary clock qui compensent le temps de traversée. Contrôle : profil, domaine, priorité du grandmaster, redondance des sources, **holdover** en cas de perte du grandmaster, dérive en ppm, horodatage matériel à la réception. Une dérive de **10 ppm** produit **36 ms par heure** ; **100 ppb** produit **0,36 ms par heure**. Alerte avant que l'incertitude dépasse le budget de mesure.

**Matériel contre logiciel** : `t_nic` (PHC) est la référence réseau ; `t_rx` et `t_sent` sont logiciels et incluent file noyau, pile et réveil. Stocke `t_nic`, `t_rx` et `t_venue` avec domaine et offset mesuré : calcule `t_rx - t_nic` localement, et `t_venue -> t_nic` **seulement** sous borne d'offset. Sinon garde deux segments avec incertitude. Marque les échantillons hors seuil comme **invalides** plutôt que de les moyenner. Méfie-toi des offloads, de la coalescence d'interruptions et de la virtualisation : le timestamp applicatif peut précéder ou suivre la réception réelle.

---

## 6.3 Charge ouverte, coordinated omission et histogrammes

En **charge fermée**, le générateur attend la fin d'une requête avant la suivante : si le système ralentit, il ralentit aussi, et la latence mesurée exclut l'accumulation. En **charge ouverte**, il émet selon un calendrier indépendant de la réponse, comme le marché réel. La latence correcte est `t_completion - t_scheduled`, **pas** `t_completion - t_actual_start`.

Le **coordinated omission** apparaît quand les événements planifiés pendant une pause ne sont jamais comptés ou partent avec un départ décalé. Un flux planifié toutes les **1 ms** qui subit une pause de **100 ms** a **100 événements** dus : un générateur naïf n'en enregistre qu'un ou aucun et sous-estime massivement le p99. Remèdes : horloge de planification, file d'événements due par timestamp, correction par `t_scheduled`, charge ouverte contrôlée, histogrammes conservant la queue.

```python
scheduled = [i * 1_000 for i in range(200)]
corrected = [c - s for s, c in zip(scheduled, completed)]
naive = [completed[i] - completed[i - 1] for i in range(1, len(completed))]
```

Exporte aussi les nombres **planifiés**, **complétés**, **en retard** et le maximum : un déficit planifiés/complétés signale saturation ou perte.

**Histogrammes** : HdrHistogram ou t-digest fusionnent fenêtres et hôtes sans moyenner des percentiles. Buckets de **1 µs sous 1 ms**, puis logarithmiques au-delà, maximum et compteur de dépassements. Jamais de reservoir sampling : un échantillon de 1 000 événements perd les rares pauses de 200 ms. Trie pour les petits volumes exacts ; sinon exporte et merge des histogrammes versionnés. Indique toujours `n` : un p99 sur **200 événements** est le maximum du bruit, pas celui d'un p99 sur **2 millions**.

---

## 6.4 Warm-up, reproductibilité et protocole de test

Le **warm-up** couvre démarrage du processus, chargement des bibliothèques, JIT, fautes de page, connexions, snapshot et reconstruction du carnet. Sépare **démarrage** (N premiers événements), **ramp** et **régime stable**. Publie les deux premières fenêtres pour détecter les régressions de démarrage, mais exclus-les du SLO de régime stable avec une justification écrite : un système qui met **40 s** à rattraper un carnet n'est pas prêt à trader à la première milliseconde.

Le protocole spécifie : version du code et de la configuration, distribution des messages, taux et rafales, connexions, gouvernance CPU (frequency scaling, C-states, turbo), affinité IRQ/CPU, huge pages, isolation NUMA, noyau temps réel ou bypass, coût de l'outil. Une mesure qui ajoute **20 µs** de log n'est pas la mesure du système non instrumenté. Teste sur machine distincte ou cœurs isolés, et vérifie l'impact de `tcpdump` ou d'un miroir de port.

Répète **au moins cinq runs** avec intervalles de confiance ou étendue min/max des p99. À matériel, charge et graine identiques, un gain de **5 µs** sur un bruit de **±15 µs** n'est pas démontré.

| Piège | Effet | Correction |
|---|---|---|
| Charge fermée | sous-estime la queue | charge ouverte, temps planifié |
| Moyenne de percentiles | lisse les mauvais hôtes | fusion d'histogrammes, pire hôte suivi |
| Échantillon trop petit | p99 = maximum du bruit | indiquer `n`, allonger, CI |
| Warm-up inclus | p99 faussé vers le haut | fenêtre séparée |
| Outil instrumenté | latence et gigue ajoutées | timestamp matériel, échantillonnage |
| Message de taille fixe | ignore rafales et gros messages | distribution réaliste, bursts |
| CPU partagé, turbo, C-states | bruit et fréquence variables | isolation, affinité, gouverneur fixe |
| Batching | bon débit, mauvaise latence unitaire | mesurer p99 par événement et débit |
| Horloge non bornée | latences négatives ou gonflées | PTP, borne d'offset, exclusion |
| Queue non mesurée | latence applicative flatteuse | file d'entrée, attente, drops |

Compare campagne instrumentée et campagne échantillonnée : l'écart mesure le **coût de l'outil**.

---

## 6.5 SLI, SLO, budget d'erreur et capacité

Un **SLI** est une mesure quantitative sur des événements valides ; un **SLO** fixe cible et fenêtre ; le **budget d'erreur** est le complément. Un SLO de **99 % sur 30 jours** autorise environ **7 h 12 min** de non-conformité, **99,9 %** environ **43 min**. Budget consommé : on gèle les déploiements à risque, on renforce la capacité ou on réduit le périmètre.

| SLI | Définition | Cible | Fenêtre | Alerte |
|---|---|---|---|---|
| Tick-to-trade | ticks décidés et envoyés < 100 µs | 99 % | 30 j | p99 glissant 5 min + profondeur de file |
| Tick-to-ack | accusés reçus < 5 ms | 99 % | 30 j | timeout en hausse, RTT venue |
| Fraîcheur | âge du dernier tick < 250 ms en session | 99,9 % | 1 j | staleness, horloge |
| Intégrité carnet | séquences sans gap non résolu | 100 % | session | gap détecté, resync |
| Rejets techniques | ordres rejetés pour raison technique | < 0,01 % | 1 j | pic de rejets par code |
| Incertitude horloge | offset PTP absolu < 1 µs | 99,9 % | 1 j | offset, dérive, holdover |

Préfère des alertes à **burn rate multi-fenêtre** : une alerte rapide (**14 fois** plus vite que prévu, fenêtre courte) réveille l'astreinte ; une alerte lente (**2 fois**, fenêtre longue) ouvre un ticket. Ajoute les signaux avancés : profondeur de file en événements et en microsecondes, attente avant décodage, drops NIC, CPU par cœur, stall de GC, offset PTP, débit face au nominal, symboles actifs. Un p99 stable avec une file croissante annonce la dégradation. Lie le SLO de latence à un SLO de **correction** : un carnet incomplet ne doit pas produire de décision.

### Loi de Little et saturation

`L = λ × W` : éléments en système = débit × temps de séjour moyen. Une passerelle à **20 000 messages/s** avec **200 µs** de latence moyenne a `20 000 × 0,0002 = 4` messages en vol. Une file de **10 000 messages** à **20 000/s** implique **500 ms** d'attente, incompatible avec un SLO de 100 µs. Dimensionne les files par la latence acceptable, pas par la mémoire disponible.

```python
def little_in_flight(rate_per_s: float, latency_us: float) -> float:
    return rate_per_s * latency_us / 1_000_000

rate, capacity = 20_000, 35_000
print(f"in_flight={little_in_flight(rate, 200):.2f}")
print(f"headroom={(capacity - rate) / capacity:.1%}")
```

Un test par paliers (**25, 50, 75, 100, 125, 150 %** de la cible) révèle le **genou** où la latence décolle. Au-delà, choisis explicitement : **backpressure** (ralentir la source), **drop** (jeter et marquer le carnet incomplet), **conflation** (agréger) ou **dégradation du périmètre** (moins de symboles). Une file non bornée transforme la surcharge en latence et risque mémoire ; une file trop courte la transforme en pertes, parfois préférables si le carnet est marqué invalide. Marge (« headroom ») cible : **au moins 30 à 50 %** au-dessus du pic prévu, rafales, redémarrages et perte d'un nœud compris. Mesure la capacité avec la topologie, les règles de risque et la distribution de production.

### La boucle mesure → SLO → diagnostic

```mermaid
flowchart LR
    M["Mesurer : histogrammes par étage et par régime"] --> S["Comparer au SLO et au budget d'erreur"]
    S --> A["Alerter : burn rate multi-fenêtre"]
    A --> D["Diagnostiquer : file, CPU, drops NIC, offset PTP"]
    D --> C["Corriger : capacité, isolation, politique de file"]
    C --> M
    D -.->|incident| P["Post-mortem et mise à jour du runbook"]
    P --> M
```

---

## 6.6 TP 6 — latence tick-to-trade, de bout en bout

**Objectif** : calculer les latences par étage et les percentiles à partir d'événements synthétiques.

### Pas à pas

1. **Décomposer** chaque événement : `sent - arrival` (tick-to-trade), `ack - arrival` (tick-to-ack), puis les étages `decoded - arrival`, `book - decoded`, `decision - book`, `sent - decision`.
2. **Calculer les percentiles** après tri :

```python
def percentile(values: list[int], q: float) -> int:
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]
```

3. **Lire les résultats** : `E1` **58 µs**, `E2` **65 µs**, `E3` **62 µs**, `E4` **120 µs**, `E5` **70 µs** ; `ingestion_p50=15`, `tick_to_trade_p50=65`, `tick_to_trade_p99=120`, `tick_to_ack_p99=500`. Le p99 du tick-to-ack inclut l'attente de l'accusé : ne le compare pas au tick-to-trade. Le p99 vient de E4, pas de la moyenne.
4. **Horodatage matériel** : ajoute `hw` (même domaine que `arrival`) et `venue_ts` (domaine distinct, offset connu). Calcule `local_ingest = arrival - hw`, puis `venue_to_hw = hw - venue_ts - offset` **seulement** si l'offset est borné.
5. **Correction de queue** : avec l'heure planifiée `scheduled`, la latence corrigée est `sent - scheduled`, pas `sent - arrival` quand `arrival` a été retardé.

```python
corrected = [e["sent"] - e["scheduled"] for e in events]
local_ingest = [e["arrival"] - e["hw"] for e in events]
venue_to_hw = [e["hw"] - e["venue_ts"] - e["offset"] for e in events]
```

6. **Compléter le TP** : ajoute `offset_uncertainty_us` et rejette les échantillons dont l'incertitude dépasse **20 % du SLO**. Offset inconnu : n'affiche pas `venue_to_hw` comme latence ; montre `local_ingest` et le RTT mesuré par sonde.

### Répondre aux cinq questions du TP

1. **Les p99 ne s'additionnent pas** : un percentile n'est pas additif, `p99(A+B)` dépend de la corrélation des queues. Présente les deux distributions séparément, avec charge et `n`, ou mesure le bout en bout sur le même échantillon.
2. **Ajouter `t_venue` et `t_nic`** : mesure `arrival - hw` dans le même domaine ; pour la partie venue, ne calcule `venue_to_hw` que sous borne d'offset, sinon garde deux segments avec incertitude.
3. **P99 en pic de volatilité** : corrèle débit, profondeur de file, drops NIC, CPU par cœur et offset PTP ; le p99 peut monter par file, décodage saturé, perte multicast ou horloge qui décroche.
4. **Benchmark fermé à 80 µs** : il attend la réponse et n'émet pas les événements dus pendant une pause. Corrige avec une charge ouverte et `t_completion - t_scheduled`.
5. **SLO et deux alertes** : 99 % des ticks décidés et envoyés en moins de 100 µs à charge de référence sur 30 jours ; alerte rapide burn rate (14×, fenêtre courte) et alerte avancée sur profondeur de file et débit.

### Incident type — dégradation en pic de volatilité

À **09:31:12**, le p99 passe de **80 µs à 1,2 ms** : débit **×2,5**, file de **5 à 4 000 événements**, un cœur à **99 %**, drops NIC et offset PTP à **4 µs**. Les ordres restent valides mais arrivent après le mouvement. Réponse : constat du **burn rate**, contrôle **horloge et fraîcheur**, identification du cœur saturé (décodage et allocations), **mode dégradé borné** (conflation ou réduction du périmètre), vérification du carnet et des gaps, alerte risk, puis histogrammes et post-mortem. Causes probables : rafale CPU, allocations, file non bornée, batching aval, perte multicast. Mitigation réversible, puis corrections structurelles : budget CPU par étage, structures sans allocation, files bornées avec politique de drop, alertes sur file et débit, tests de rafales et replay au runbook.

### Dépannage

- **Latences négatives** : domaines d'horloge différents ou événements enregistrés dans le désordre ; cherche d'abord l'offset, puis l'ordre des timestamps.
- **P99 instable** : échantillon trop petit, fenêtre trop courte, charge non contrôlée ou coordinated omission.
- **Mesure qui perturbe** : logs synchrones, captures complètes, instrumentation lourde sur le chemin critique.

---

## 🧠 Vérifie ta compréhension

1. **Quelle différence entre tick-to-trade, tick-to-ack et round-trip ?**

<details><summary>Voir la réponse</summary>

Le tick-to-trade s'arrête à l'envoi de l'ordre : c'est le chemin de décision complet, sans l'exécution chez la venue. Le tick-to-ack va jusqu'à l'accusé et ajoute l'aller-retour, la file d'entrée et le traitement de la venue. Le round-trip part de l'envoi et va jusqu'à l'accusé ou l'exécution ; il se mesure par sonde ou timestamp matériel et ne se déduit pas du tick-to-trade.

</details>

2. **Pourquoi synchroniser les horloges, et comment borner l'incertitude ?**

<details><summary>Voir la réponse</summary>

Soustraire deux timestamps de domaines différents donne `latence_vraie + offset`, donc une valeur ininterprétable sans borne. Avec PTP, l'offset résiduel va de quelques centaines de nanosecondes à quelques microsecondes ; si `|offset| <= e` et `|skew| <= s`, la latence vraie est dans `[mesure - e - s, mesure + e + s]`. On documente `e` et la qualité de synchronisation, et on rejette les échantillons hors seuil.

</details>

3. **Qu'est-ce que le coordinated omission, et comment le corriger ?**

<details><summary>Voir la réponse</summary>

C'est l'omission des événements qui auraient dû être émis pendant une pause. Un flux planifié toutes les 1 ms qui subit une pause de 100 ms a 100 événements dus ; un générateur qui attend la réponse ou repart de l'heure réelle n'en compte qu'un ou aucun et sous-estime le p99. On corrige avec une charge ouverte, une file due par timestamp et la latence `t_completion - t_scheduled`.

</details>

4. **Pourquoi mesurer le warm-up séparément ?**

<details><summary>Voir la réponse</summary>

Le démarrage inclut bibliothèques, JIT, fautes de page, connexions, snapshot et reconstruction du carnet : les premiers messages sont plus lents et fausseraient le p99 vers le haut. Mais les ignorer masquerait une régression de démarrage, comme 40 s pour rattraper un carnet. On publie donc démarrage et ramp, et on exclut ces fenêtres du SLO de régime stable avec une justification écrite.

</details>

5. **Qu'est-ce qu'un budget d'erreur, et quels indicateurs accompagner le SLO ?**

<details><summary>Voir la réponse</summary>

C'est la marge de dépassement tolérée : 99 % sur 30 jours autorise environ 7 h 12 min de non-conformité, 99,9 % environ 43 min. On l'exploite avec des alertes burn rate multi-fenêtre et des signaux avancés : profondeur de file, attente avant décodage, drops NIC, CPU par cœur, stall de GC, offset PTP, débit et fraîcheur. Un p99 stable avec une file croissante annonce une dégradation.

</details>

6. **Pourquoi un p99 sur 200 événements est-il dangereux ?**

<details><summary>Voir la réponse</summary>

Parce que le p99 tombe alors tout près du maximum de l'échantillon : c'est le maximum du bruit, sensible à un ou deux événements. Un p99 issu de 200 événements n'a pas la précision d'un p99 issu de 2 millions. Indique toujours `n`, allonge la mesure ou donne un intervalle de confiance, et compare plusieurs runs.

</details>

7. **Comment la loi de Little aide-t-elle à dimensionner une file ?**

<details><summary>Voir la réponse</summary>

`L = λ × W` relie éléments en système, débit et temps de séjour. À 20 000 messages/s et 200 µs de latence moyenne, il n'y a que 4 messages en vol ; une file de 10 000 messages à 20 000/s implique 500 ms d'attente, incompatible avec un SLO de 100 µs. On dimensionne la file par la latence maximale acceptable et on teste par paliers jusqu'au genou, avec une marge de 30 à 50 %.

</details>

---

## ✅ Synthèse

- **Tick-to-trade** s'arrête à l'écriture socket ou à la sortie du processus ; **tick-to-ack** inclut la venue ; **round-trip** se mesure par sonde, sans se déduire du tick-to-trade.
- Nomme chaque point (`t_venue`, `t_nic`, `t_rx`, `t_decoded`, `t_book`, `t_decision`, `t_risk`, `t_sent`, `t_ack`, `t_fill`) et documente ta convention.
- Ne soustrais **jamais** deux timestamps de domaines différents sans borne d'offset : `t_local - t_venue = latence_vraie + (C_local - C_venue)`.
- PTP : offset résiduel de quelques centaines de ns à quelques µs ; **10 ppm = 36 ms/h**, **100 ppb = 0,36 ms/h**.
- Charge **ouverte** et latence `t_completion - t_scheduled` : un flux à 1 ms en pause 100 ms a 100 événements dus.
- Histogrammes fusionnables (HdrHistogram, t-digest), buckets de 1 µs sous 1 ms puis logarithmiques, maximum et compteur de dépassements ; jamais de reservoir sampling.
- Sépare **démarrage, ramp et régime stable** ; au moins cinq runs, même matériel, même charge, même graine.
- SLO 99 % sur 30 jours = **7 h 12 min** de budget ; 99,9 % = **43 min** ; alertes burn rate **14×** et **2×**.
- **Loi de Little** `L = λ × W` : 20 000 msg/s × 200 µs = 4 messages en vol ; 10 000 messages en file = 500 ms.
- Incident : burn rate, horloge, cœur saturé, mode dégradé borné, carnet et gaps, risk, histogrammes, post-mortem.

> **À retenir** : la latence est une **distribution par étage** mesurée avec des horloges cohérentes. Sépare tick-to-trade, tick-to-ack et round-trip, inclue les files, évite le biais de charge fermée et lie tes SLO à la charge et à la fraîcheur.

---

> [← Module 5](06-module-5-ticks-stockage.md) · [Index](README.md) · [Module 7 →](08-module-7-deploiement-exploitation.md)
