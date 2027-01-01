# Module 1 : Fondations et budget de latence

> **Objectifs**
>
> - Décomposer la latence d'un message en étapes mesurables et distinguer latence, débit, jitter et tail latency.
> - Comprendre l'effet des files d'attente, de la charge et des chemins chauds sur le p99/p999.
> - Construire un budget de latence par composant et savoir quelle mesure instrumenter.
> - Réaliser le TP 1 : calculer des percentiles et vérifier un budget de bout en bout.

**Durée** : 4 h · **Prérequis** : Linux, TCP/IP, notions de CPU et de statistiques · **TP associé** : TP 1.

## 1.0 Comprendre les concepts

### Vue d'ensemble

Vous savez déjà mesurer un temps d'exécution : vous lancez un chronomètre et vous regardez une moyenne. En réseau à faible latence, ce réflexe devient trompeur pour une raison simple : **un paquet ne subit pas seulement un temps de traitement, il passe aussi du temps dans des files d'attente**. Imaginez un service de livraison : préparer un colis prend cinq minutes, mais si deux cents colis attendent devant l'ouvrier, le client attendra des heures. La « moyenne de préparation » ne dit rien de ce que vit le client.

Deux images à garder en tête :

- **Le service** : le temps où l'on travaille réellement sur votre paquet (décoder, mettre à jour un carnet, décider).
- **L'attente** : le temps où le paquet est assis dans une file (ring, socket, buffer applicatif) en attendant son tour.

La latence totale est la somme des services **et** des attentes tout au long du chemin. C'est pour cela que le **p99** compte plus que la moyenne : il décrit les moments où une file s'est formée.

```text
   service        attente        service        attente        service
 [ traitement ] [ dans le ring ] [ décodage ] [ file applicative ] [ décision ]
      ↑               ↑               ↑                 ↑              ↑
   quelques ns     µs à ms          qq µs           µs à ms          qq µs
   l'addition de plusieurs petites attentes domine souvent le total
```

Retenez enfin qu'un système est un ensemble de **files en cascade** : ring de la NIC, file du noyau, socket buffer, file applicative. Le p99 final reflète souvent **la première file qui sature**, pas le code que vous avez optimisé.

![Charge ouverte et charge fermée : en boucle ouverte, les envois continuent pendant un gel et la latence mesurée reste honnête](assets/07-charge-ouverte-fermee.svg)

### Prérequis et vocabulaire

**Prérequis** : Linux de base (processus, fichiers, `top`), notions TCP/IP (paquet, port, RTT), savoir lire une moyenne et un pourcentage. Aucun calcul de files d'attente n'est supposé connu : les formules utiles sont rappelées ci-dessous.

| Terme | Définition simple | Pourquoi c'est critique en trading |
|---|---|---|
| Latence | Temps entre un événement (tick reçu, ordre émis) et son effet observable | C'est la grandeur achetée par la colocation et le matériel dédié |
| Débit | Nombre d'événements ou d'octets traités par seconde | Un système peut tenir le débit et rater la latence (ou l'inverse) |
| Jitter | Variation rapide de la latence autour de sa tendance | Perturbe les seuils, les timeouts et la régularité d'exécution |
| Tail latency | Latence des percentiles élevés (p99, p999), pas la moyenne | Un p99 à 10 ms décide souvent de la perte d'une opportunité |
| Service vs attente | Temps de traitement effectif vs temps passé dans une file | Optimiser le code ne sert à rien si la file domine |
| Loi de Little | `L = λ × W` : éléments en système = débit × temps moyen | Contrôle de cohérence entre compteurs et temps mesuré |
| Charge ouverte | Requêtes envoyées à cadence imposée, indépendamment des réponses | Seule façon de révéler la vraie queue sous débit cible |
| Coordinated omission | Biais qui oublie les requêtes qui auraient dû partir pendant un gel | Sous-estime la queue de plusieurs ordres de grandeur |
| Budget de latence | Répartition chiffrée et versionnée par étage (NIC, kernel, app, réseau) | Sert à arbitrer et localiser un dépassement, pas à communiquer un chiffre marketing |

### Schéma : le chemin d'un événement de marché

```text
tick exchange
  | propagation + switch + NIC       (budget réseau/physique)
  v
DMA -> ring NIC -> IRQ/NAPI -> pile kernel -> socket
  |                                          (budget kernel)
  v
décodage -> carnet -> décision -> risk -> sérialisation
  |                                          (budget application)
  v
socket -> TCP/UDP -> qdisc -> NIC Tx -> switch -> exchange
  ^
  | temps d'attente dans CHAQUE file : c'est la somme des queues
  | qui fabrique le p99, pas la seule moyenne des temps de service
```

> **En production / hedge fund** : Le budget de latence est un document d'ingénierie revu comme un contrat : chaque étage a un propriétaire, un instrument de mesure et une marge. En entretien ou en revue d'architecture, on attend que vous sachiez dire *où* vous mesurez et *quelle horloge* vous utilisez, pas seulement « on est à 200 µs ».
>
> **Erreur de débutant** : Comparer deux p99 pris sur des fenêtres, des charges ou des points de capture différents, ou moyenner des percentiles entre machines. Un percentile ne s'additionne pas et ne se moyenne pas.
>
> **À savoir expliquer** : Pourquoi un système à 100 µs de moyenne et 10 ms au p99 n'est pas un système à 100 µs : la latence est une distribution, et le p99 est la somme des temps de service *plus* les attentes dans les files.

La **latence** est le temps entre un événement et son effet observable : réception d'un paquet de market data, envoi d'un ordre, accusé de réception. Le **débit** est le nombre d'événements par seconde. Le **jitter** est la variation de latence ; la **tail latency** décrit les percentiles élevés (p99, p999), souvent ceux qui font perdre une opportunité ou déclenchent un comportement anormal. Une moyenne basse peut cacher une queue catastrophique : un système à 100 µs en moyenne et 10 ms au p99 n'est pas un système à 100 µs pour un trader.

Le chemin d'un paquet traverse plusieurs domaines : le **média et le switch** (série, propagation, files de sortie, QoS), la **NIC** (réception, DMA, ring, coalescing), le **PCIe** (transfert vers la mémoire), le **kernel** (IRQ, NAPI, pile réseau, copies, socket, ordonnanceur), puis l'**application** (parsing, logique, sérialisation, envoi). Chaque étape a un coût nominal et une variance. La latence totale est la somme des temps de service **plus les temps d'attente** dans les files. C'est pourquoi un composant rapide mais saturé peut dominer le p99.

La **loi de Little** relie le nombre moyen d'éléments dans un système `L`, le débit `λ` et le temps moyen `W` : `L = λ × W`. Si une file contient 1 000 messages et que le débit est de 100 000 messages/s, le temps moyen d'attente est de 10 ms, même si le service ne prend que quelques microsecondes. La **théorie des files** montre que l'attente explose quand l'utilisation approche 100 % : à 90 % de charge, la queue est déjà plusieurs fois le temps de service. Pour la latence, il faut donc dimensionner avec de la marge et mesurer la **profondeur de file**, pas seulement le CPU.

La **mesure** doit être définie : quel timestamp, quelle horloge, quel point de capture, quel échantillon, quelle fenêtre. Un p99 calculé sur 100 messages n'a pas la même signification que sur 10 millions. Utilisez des histogrammes (HDR, Prometheus, eBPF) et conservez les unités. Séparez les mesures **matérielles** (NIC/PHC), **kernel** (socket, drops), **applicatives** et **externes** (réponse exchange). Comparez toujours une distribution avant/après sur la même charge et la même topologie.

### 1.0.1 Théorie des files : M/M/1, M/D/1 et intuition réseau

La notation de Kendall `A/S/c/K` décrit un système : arrivées (`A`), temps de service (`S`), nombre de serveurs (`c`), capacité (`K`). Les modèles servent à **raisonner les ordres de grandeur**, pas à prédire un p99 de production : le trafic de marché est corrélé, en rafale, et les temps de service ne sont pas exponentiels.

Pour un serveur unique avec arrivées de Poisson et service exponentiel (M/M/1), d'utilisation `ρ = λ/μ` (λ = débit, μ = capacité de service), les formules classiques donnent :

- `L = ρ / (1 − ρ)` éléments en moyenne dans le système ;
- `W = 1 / (μ − λ)` temps de séjour moyen ;
- `Wq = ρ / (1 − ρ) × 1/μ` attente moyenne en file ;
- `Lq = ρ² / (1 − ρ)` éléments en file.

Le modèle **M/D/1** (service déterministe) divise l'attente par deux environ : `Wq = ρ / (2(1 − ρ)) × 1/μ`. C'est déjà une leçon d'ingénierie : réduire la **variance** du temps de service (batching, préallocation, chemin sans allocation) vaut souvent plus qu'augmenter le débit nominal. Le modèle général **M/G/1** (Pollaczek–Khinchine) montre que l'attente dépend du second moment du service : `Wq = λ·E[S²] / (2(1 − ρ))`. Un composant avec un temps de service moyen de 10 µs mais des pics à 100 µs coûte bien plus cher à 80 % de charge qu'un composant régulier à 12 µs.

Ordre de grandeur pour un service `1/μ = 10 µs` :

| Utilisation ρ | Wq M/M/1 | Wq M/D/1 | Lecture |
|---|---|---|---|
| 0,50 | 10 µs | 5 µs | marge confortable |
| 0,80 | 40 µs | 20 µs | début de sensibilité aux rafales |
| 0,90 | 90 µs | 45 µs | queue ×9 le service |
| 0,95 | 190 µs | 95 µs | toute variation amplifiée |
| 0,99 | 990 µs | 495 µs | inacceptable sans priorité |

Au-delà de 90 %, chaque point d'utilisation supplémentaire multiplie l'attente : un dimensionnement à 70 % en pointe n'est pas du gaspillage. Les files réelles sont en cascade (ring NIC → NAPI → socket → file applicative) et le p99 final reflète le **premier étage saturé** : mesurer la profondeur de chaque file explique souvent la queue plus vite qu'un profilage CPU.

### 1.0.2 Loi de Little et application aux systèmes réels

La loi de Little `L = λ × W` est une identité de conservation valable pour tout système stable en régime permanent, sans hypothèse sur les distributions. Elle relie trois observables faciles à mesurer séparément : le nombre moyen d'éléments en attente, le débit moyen et le temps moyen passé. Elle permet des **contrôles de cohérence** : si `ss -ti` indique 4 Mo en file de réception, un débit de 10 Gbit/s (1,25 Go/s) implique un temps de vidange moyen de `4 Mo / 1,25 Go/s ≈ 3,2 ms`. Si l'application annonce 300 µs de traitement, il y a contradiction : soit le débit réel diffère, soit la file n'est pas vidée assez vite, soit la mesure de temps ne couvre pas le même système.

Applications concrètes : un ring NIC de 4 096 descripteurs × 2 Ko (8 Mo) rempli à 50 % à 1,3 Go/s implique ~3 ms d'attente ; 200 messages en file à 50 000 msg/s impliquent 4 ms, même si la logique prend 5 µs ; la même loi donne `BDP = débit × RTT` pour les bits en vol (module 3). `L` doit être mesuré dans le **même périmètre** que `λ` et `W`, en régime stable : c'est un test de cohérence, jamais une preuve unique.

### 1.0.3 Percentiles, taille d'échantillon et coordinated omission

Un percentile est une statistique d'ordre. Conséquences quantitatives : avec 1 000 échantillons, le p99 est à 10 points du maximum et très instable ; pour un p999, viser `n ≥ 1000 / (1 − q)` observations dans la queue, soit ~1 000 000 échantillons pour une garantie sérieuse (10 000 à 100 000 donnent déjà un ordre de grandeur). Un p99 « par minute » sur 6 000 messages est bruité, un p99 horaire lisse un incident de 30 s : conservez les deux.

Le **coordinated omission** est l'erreur de mesure la plus fréquente. Un générateur en boucle fermée envoie une requête, attend la réponse, puis envoie la suivante. Si le système gèle 100 ms, aucune requête n'est planifiée pendant ce temps : les requêtes qui **auraient dû** partir ne sont jamais comptées, et la queue est sous-estimée de plusieurs ordres de grandeur. Exemple : 1 requête/ms pendant 1 s (1 000 requêtes), 900 réponses en 1 ms puis gel de 100 ms suivi de 100 requêtes en 1 ms. Mesure naïve : p99 = p999 = 1 ms. Corrigée (date d'émission prévue) : les requêtes touchées s'étagent jusqu'à ~100 ms, p99 ≈ 10 ms et p999 ≈ 90–100 ms. Remède : boucle **ouverte** à débit imposé, timestamp d'émission prévu conservé, et vérification que le générateur tient lui-même la charge.

### 1.0.4 Domaines d'horloge et protocole de mesure

Quatre domaines cohabitent : le **TSC** (cycles CPU, à vérifier `constant_tsc`/`nonstop_tsc` et la synchronisation inter-sockets), `CLOCK_MONOTONIC` (monotone, fréquence asservie par adjtimex), `CLOCK_REALTIME` (peut sauter sur `settimeofday` ou pas PTP, à ne jamais utiliser pour une durée locale) et le **PHC** de la NIC, à convertir vers l'application via `phc2sys` ou les paires de conversion de `SO_TIMESTAMPING`. Entre deux machines, l'erreur résiduelle de synchronisation fait partie du résultat : ±2 µs sur une mesure de 10 µs, c'est 20 % d'incertitude ; sur 500 ns, la mesure n'a pas de sens.

**Protocole de mesure minimal** : 1) définir la latence exacte (service, ingestion, aller-retour) et ses bornes ; 2) nommer chaque point de capture (timestamp NIC, entrée kernel, entrée/sortie application, exchange) ; 3) documenter la charge (débit, profil de rafale, tailles, mix, perte, durée de palier) ; 4) documenter les horloges (source, offset, dérive, holdover) ; 5) fixer boucle ouverte, fréquence, durée, warm-up et répétitions ; 6) archiver kernel, firmware, driver, version, CPU, Turbo, NUMA, IRQ, switch, MTU ; 7) publier percentiles, histogramme, dépassements, distribution par cœur/queue/flux et incertitude. **Caractériser la charge** : un débit moyen ne suffit pas ; documentez inter-arrivées (régulier, Poisson, rafales), taille de rafale, mix et saisonnalité. Injecter le même débit moyen en trois profils (régulier, Poisson, rafales de 1 ms) révèle la vraie sensibilité de la queue.

### 1.0.5 Pièges statistiques et erreurs classiques de benchmark

- **Moyenne de percentiles** : le p99 moyen de 10 machines n'est pas le p99 global ; seuls des histogrammes fusionnables (HDR, DDSketch, t-digest, buckets identiques) le donnent correctement.
- **Bimodalité** : deux populations (cache chaud/froid, cœur rapide/lent) rendent moyenne et p50 trompeurs ; tracez l'histogramme.
- **Biais de survie** : n'inclure que les requêtes qui ont répondu exclut les timeouts, donc les pires cas ; comptez aussi les échecs.
- **Sélection et fenêtre** : un p99 sur 2 000 messages n'est pas comparable à un p99 sur 2 000 000 ; indiquez toujours `n`, la fenêtre et l'unité (stockage en ns).
- **Warm-up et observateur** : séparez cold start et régime établi ; `strace`, logs synchrones, pcap et eBPF coûteux changent la latence, mesurez leur overhead.
- **Auto-corrélation** : 10 mesures dans la même minute ne sont pas indépendantes (température, Turbo, voisins) ; répétez sur des fenêtres espacées.
- **Mauvais étage** : gagner 5 µs sur le kernel quand la file applicative ajoute 2 ms est inutile ; attribuez la queue avant d'optimiser.
- **Référence omise** : un A/B valide ne change qu'une variable et conserve charge, topologie et graine de trafic.

## 1.1 Décomposer le chemin et poser un budget

Un budget de latence est un contrat par composant : par exemple 250 µs de NIC/PCIe, 400 µs de kernel/socket, 300 µs d'application, 120 µs de switch et 250 µs de marge pour un total de 1 320 µs. Le budget doit être **mesuré** et **versionné** ; il sert à arbitrer un achat, un kernel bypass ou une optimisation. Si le p99 dépasse le budget, identifiez le composant qui contribue à la queue avant de changer un réglage.

Sources fréquentes de latence et de jitter :

| Source | Symptôme | Première vérification |
|---|---|---|
| File de sortie switch | p99 corrélé au débit, drops | Compteurs QoS, pause frames, buffer |
| Coalescing NIC | latence ajoutée par paquets | `ethtool -c`, IRQ, ring |
| IRQ sur un mauvais cœur | jitter, CPU saturé | `/proc/interrupts`, affinity, `irqbalance` |
| NUMA distant | accès mémoire lents | `numactl`, `lstopo`, topologie |
| Copies kernel/user | CPU et cache pressure | `perf`, `strace`, `MSG_ZEROCOPY` |
| Buffer trop petit | retransmissions, pertes | `ss -ti`, `ethtool -S`, drops |
| Ordonnanceur | réveils tardifs | `isolcpus`, priorité, `SCHED_FIFO` |
| Horloge non synchronisée | mesures incohérentes | `chronyc tracking`, `pmc` |

### 1.1.1 Construire un budget par étage, pas une moyenne globale

Un budget utile est une **table d'allocation** où chaque ligne a un propriétaire, une mesure et une marge, obtenue en mesurant chaque segment sur une charge de référence. Exemple pour un flux d'ordres (application → NIC) :

| Étage | p50 | p99 mesuré | Budget p99 | Instrument |
|---|---|---|---|---|
| Application (sérialisation, risk) | 18 µs | 75 µs | 90 µs | horloge monotone, spans |
| Syscall + socket send | 6 µs | 30 µs | 40 µs | eBPF/tracepoint |
| Pile TCP + qdisc | 12 µs | 60 µs | 80 µs | `SO_TIMESTAMPING`, `tcp_probe` |
| DMA + NIC Tx | 8 µs | 25 µs | 40 µs | timestamp NIC émission |
| Switch + propagation | 35 µs | 55 µs | 70 µs | timestamp switch/exchange |
| Marge globale | — | — | 80 µs | réserve rafale/incident |
| **Total** | ~79 µs | ~245 µs | **400 µs** | bout en bout |

Deux règles : les p99 **ne s'additionnent pas naïvement** (indépendants, le total est sous la somme ; corrélés par une même rafale ou pause CPU, il peut la dépasser) et la marge absorbe l'écart test/production. Chaque ligne doit avoir des timestamps distincts, sinon l'attribution sera fausse. Le budget se **versionne** (date, kernel, firmware, switch, charge, résultat, décision) et se distingue du **SLO** externe : le budget interne localise la responsabilité, le SLO se mesure côté client/exchange.

### 1.1.2 Arbitrer un dépassement : méthode d'attribution

Face à un p99 qui dépasse le budget : 1) **vérifier la mesure** (horloges, points de capture, coordinated omission, échantillon, charge comparable) ; 2) **localiser l'étage** dont le p99 croît avec le débit ou la profondeur de file ; 3) **séparer service et attente** : si l'attente domine, le problème est le dimensionnement ou la rafale, pas le code ; 4) **chercher la corrélation** avec un cœur (IRQ/NUMA), le débit (file), un flux ou une heure ; 5) **expérimenter une variable à la fois** avec rollback ; 6) **décider** entre optimiser le service, réduire sa variance (préallocation, batch, sans verrou) ou déplacer la charge (RSS, partitionnement, instances).

## 1.2 Mesurer des percentiles sans se tromper

Un percentile est une **estimation** : selon la méthode (nearest-rank, interpolation linéaire), les valeurs diffèrent légèrement. Pour comparer des systèmes, fixez la méthode et la fenêtre. Pour une SLA, documentez le percentile, la fenêtre et le seuil. Pour un incident, regardez la distribution complète et les événements extrêmes, pas seulement la moyenne. Les histogrammes à buckets fixes sont agrégables ; les moyennes de percentiles ne le sont pas.

Le TP suivant utilise une méthode **nearest-rank** : pour `q` pour cent, on trie les valeurs et on prend l'indice `ceil(q/100 × n) - 1`. C'est simple, reproductible et suffisant pour un budget. En production, préférez un histogramme natif ou un outil qui conserve les buckets et permet d'agréger plusieurs instances.

### 1.2.1 Comparer les méthodes : nearest-rank, interpolation, histogrammes

- **Nearest-rank** : retourne une valeur observée. Défini pour tout `n`, robuste, facile à expliquer. Il est enclin à sauter à la valeur suivante quand un seul point entre ou sort de l'échantillon, surtout dans les queues.
- **Interpolation linéaire** (type numpy/Excel) : interpole entre deux observations voisines ; donne une valeur plus lisse mais qui n'a jamais été observée, et dépend de la convention exacte (inclusive/exclusive). Ne mélangez jamais deux implémentations dans une même série.
- **Histogramme à buckets fixes** : stocke des compteurs par intervalle. Fusionnable par addition (`sum` des buckets) si les frontières sont identiques. La précision est bornée par la largeur du bucket ; les frontières doivent être choisies autour du budget (pas de bucket 1 ms quand le budget est 80 µs).
- **Histogrammes log-linéaires (HDR)** : précision relative constante sur une plage dynamique ; adapté à la latence (sub-µs à secondes) et à la fusion entre instances. Attention à la précision près de zéro et au coût mémoire.
- **DDSketch / t-digest** : résumés fusionnables avec garantie d'erreur relative ; utiles pour les flux à très forte cardinalité, mais le résultat reste une estimation avec une erreur bornée à documenter.

Règle de choix : si le résultat sert à une **décision d'ingénierie**, utilisez un histogramme fusionnable et gardez les buckets ; si le résultat sert à illustrer un échantillon unique, nearest-rank suffit. Dans tous les cas, stockez la méthode, le nombre de valeurs, la fenêtre et l'unité avec le chiffre.

### 1.2.2 Vérifier un modèle de file avec du calcul

Le script suivant met en regard M/M/1 et M/D/1 pour un temps de service donné et vérifie la loi de Little. Il est exécutable en Python 3.10 avec la bibliothèque standard.

```python
from __future__ import annotations


service_us = 10.0
print(f"service_us={service_us:.1f}")
print("rho   Wq_MM1_us  Wq_MD1_us  Lq_MM1  Lq_MD1  Little_ok")
for rho in (0.50, 0.80, 0.90, 0.95, 0.99):
    wq_mm1 = rho / (1 - rho) * service_us
    wq_md1 = rho / (2 * (1 - rho)) * service_us
    lq_mm1 = rho * rho / (1 - rho)
    lq_md1 = rho * rho / (2 * (1 - rho))
    lam = rho / service_us
    w_mm1 = 1 / (1 / service_us - lam)
    little_ok = abs(lq_mm1 - lam * (w_mm1 - service_us)) < 1e-9
    print(
        f"{rho:4.2f}  {wq_mm1:10.1f}  {wq_md1:10.1f}  "
        f"{lq_mm1:6.2f}  {lq_md1:6.2f}  {little_ok}"
    )
```

Lecture attendue : à `rho=0.90`, l'attente M/M/1 vaut 90 µs contre 45 µs en M/D/1 ; le fait de supprimer la variance du service divise la file par deux. Le contrôle de Little vérifie la cohérence interne du modèle (`Lq = λ·Wq`). Sur un système réel, remplacez `service_us` par le temps de service mesuré et comparez la prédiction à la profondeur de file observée : un écart important signale des rafales (non-Poisson) ou des temps de service non exponentielles (souvent pires que M/M/1 à cause des queues de service).

## 1.3 TP 1 : Budget et percentiles

**Objectif** : calculer p50/p95/p99, comparer au budget et produire un verdict.

```python
from __future__ import annotations

import math


samples_us = [820, 790, 805, 810, 795, 1200, 800, 830, 900, 780, 810, 1000]
budget_us = 1500
budget_parts = {
    "nic_pcie": 250,
    "kernel": 400,
    "application": 300,
    "switch": 120,
    "marge": 430,
}


def percentile(values: list[int], q: float) -> int:
    if not values or not 0 < q <= 100:
        raise ValueError("valeurs ou quantile invalide")
    ordered = sorted(values)
    index = math.ceil(q / 100 * len(ordered)) - 1
    return ordered[max(0, index)]


p50 = percentile(samples_us, 50)
p95 = percentile(samples_us, 95)
p99 = percentile(samples_us, 99)
reste = budget_us - p99
marge_pct = round(reste / budget_us * 100, 1)
print(f"n={len(samples_us)} p50={p50} p95={p95} p99={p99} max={max(samples_us)}")
print(f"budget_us={sum(budget_parts.values())} reste_us={reste} marge_pct={marge_pct}")
print(f"verdict={'OK' if p99 <= budget_us else 'DEPASSEMENT'}")
```

**Travail demandé** :

1. Pourquoi le p99 est-il plus utile qu'une moyenne pour un chemin de trading ? Donnez un exemple où la moyenne cache une queue.
2. Ajoutez un p999 et un compteur de dépassements du budget. Que se passe-t-il si l'échantillon est trop petit ?
3. Modifiez le script pour lire un CSV de mesures et calculer les percentiles par symbole ou par gateway. Quels contrôles de qualité ajoutez-vous ?
4. Le budget est respecté au p99 mais pas au p999. Que concluez-vous ? Quelles mesures complémentaires demandez-vous ?
5. Proposez un budget pour un flux de market data et un flux d'ordres. Pourquoi les budgets diffèrent-ils ?

**Résultat attendu** : `n=12 p50=810 p95=1200 p99=1200 max=1200`, `budget_us=1500 reste_us=300 marge_pct=20.0`, `verdict=OK`. Le budget est un outil de décision : il ne remplace pas la distribution complète.

### 1.3.1 Lecture critique du TP : petits échantillons et queue cachée

Le jeu de 12 mesures du TP est délibérément petit et « propre » : p50 = 810 µs, puis deux valeurs à 1 200 µs qui déterminent p95 et p99. Trois enseignements :

- **Un seul point déplace la queue.** Retirez la valeur 1 200 : p95 tombe à 1 000 et p99 à 1 200 selon la méthode ; ajoutez un point à 5 000 et p99 reste 1 200 (nearest-rank) alors que le maximum explose. C'est pour cela qu'il faut toujours publier max, nombre de dépassements et histogramme, pas seulement p99.
- **Le p99 ne décrit pas la régularité.** Deux systèmes avec le même p50 et le même p99 peuvent avoir des distributions très différentes : l'un avec 1 % de valeurs à 1 200 µs, l'autre avec 0,1 % à 12 000 µs et 0,9 % à 1 200 µs. Le second est bien pire pour le trading.
- **Le budget est une enveloppe, pas une prévision.** Ici `reste_us = 300` et `marge_pct = 20 %`, ce qui est raisonnable pour un budget de démonstration, mais insuffisant pour un système réel soumis à rafales si aucune marge n'est réservée au-delà du p99.

Pour un test de charge réaliste, calculez aussi le **taux de dépassement** `count(x > budget) / n` et le comparez au taux cible (par exemple moins de 0,1 %). Un p99 sous budget avec 5 % de dépassements est incohérent (problème de méthode ou de mélange de populations). Ajoutez un test de stabilité : découpez la fenêtre en 10 sous-fenêtres et vérifiez que le p99 ne dérive pas de plus de 20 % ; une dérive temporelle indique une fuite, un échauffement, un voisin bruyant ou une file qui se remplit lentement.

Cas d'échec fréquent en entreprise : le rapport présente `moyenne = 850 µs, p99 = 1 150 µs, budget OK`, mais la comparaison avant/après porte sur deux semaines différentes avec des volumes différents, sans horloge commune, et le générateur était en boucle fermée. Le chiffre est peut-être juste, la conclusion ne l'est pas. Avant de signer un gain, exigez : même charge (débit, mix, rafales), même topologie, même point de capture, même fenêtre, échantillon suffisant, et une mesure de l'incertitude (répétitions, intervalles de confiance bootstrap ou au minimum min/max des répétitions).

### Lecture pas à pas du TP 1 et usage en incident réel

| Étape / ligne | Ce qu'elle fait | Sortie attendue / indicateur | Piège |
|---|---|---|---|
| `percentile(values, q)` | Trie l'échantillon puis prend l'indice `ceil(q/100 × n) - 1` | Pour `n=12`, p95 et p99 tombent tous deux sur `1200` | Avec moins de 100 points, p99 est juste le maximum ; le comparer à un p999 n'a aucun sens |
| `reste = budget_us - p99` | Calcule la marge par rapport au budget total | `300 µs`, soit `20 %` | Un budget « respecté » au p99 mais dépassé au p999 signale une queue non maîtrisée |
| `sum(budget_parts.values())` | Vérifie que les étages couvrent bien le budget | `1500 µs` | Les budgets mal additionnés ou non versionnés ne prouvent rien |
| `samples_us` | Douze mesures « propres » avec deux pics à 1200 | p50 = 810 µs | Taille d'échantillon trop faible pour comparer avant/après |

En incident réel : si un trader signale « les ordres partent tard », commencez par extraire la distribution sur la même fenêtre et par étage (NIC, kernel, application, exchange). Utilisez le budget comme grille de lecture : l'étage dont le p99 croît avec le débit ou la profondeur de file est le premier suspect. Le TP vous entraîne à distinguer **un p99 calculé sur 12 points** d'un p99 exploitable (des millions de points, histogramme fusionnable, charge ouverte).

### Dépannage

- **Percentiles instables** : échantillon trop petit ou fenêtre trop courte ; agrégez plusieurs instances et utilisez un histogramme.
- **Mesures incohérentes entre machines** : horloges non synchronisées ou timestamps pris à des endroits différents ; vérifiez PTP/NTP et le point de capture.
- **p99 bon mais plaintes utilisateurs** : regardez p999, le jitter, les drops et les événements de queue, pas seulement le serveur.

## 1.4 Quiz

1. Quelle différence entre latence, débit et jitter ?
2. Pourquoi la latence augmente-t-elle fortement quand l'utilisation approche 100 % ?
3. Que dit la loi de Little sur une file d'attente ?
4. Pourquoi une moyenne de percentiles n'est-elle pas un percentile ?
5. Quels éléments doivent accompagner un budget de latence pour être utile ?

> **À retenir**
> La latence est une **distribution** dominée par les files et les chemins chauds. Décomposez-la par composant, mesurez les queues et les percentiles, et utilisez un budget versionné pour arbitrer les optimisations.
