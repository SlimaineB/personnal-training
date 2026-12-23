# Avant-propos — mode d'emploi

Ce cours s'adresse à des **ingénieurs systèmes, quant developers, SRE et performance engineers de niveau senior** qui veulent comprendre et maîtriser le comportement d'un serveur de trading à très faible latence : du cycle CPU au paquet réseau, du cache L1 au TLB, du page fault à la politique d'ordonnancement.

Le fil rouge est **la latence de queue dans un système déterministe**. En HFT, la moyenne ne dit presque rien : ce qui compte est la distribution des temps de traitement, en particulier p99, p99.9, p99.99 et le maximum observé aux pires moments (ouverture, pic de volatilité, rafale de market data, migration de page, interruption). Un système peut avoir une latence médiane excellente et perdre de l'argent parce que 0,1 % de ses ordres partent trop tard. Tout le cours tourne autour d'une question : **comment réduire, mesurer et prouver cette queue de distribution sans introduire de risque système ?**

> **Avertissement**
> Les réglages présentés (isolation de cœurs, désactivation de C-states, `isolcpus`, `nohz_full`, `mlock`, huge pages, politiques NUMA, fréquence, mitigations) modifient le comportement d'une machine et parfois sa sécurité ou sa stabilité. Ne les appliquez jamais à l'aveugle sur une machine de production ou mutualisée : testez sur une machine dédiée, documentez chaque changement, mesurez avant/après et vérifiez les exigences de sécurité, de conformité et de support de votre plateforme. Les chiffres cités sont des ordres de grandeur : votre matériel, votre noyau et votre charge décident.

**Durée** : environ 41 h 30 de contenu structuré, TP inclus (5 jours intensifs), plus 1 h 30 d'examen. **Niveau** : avancé. **Dernière mise à jour éditoriale** : décembre 2026.

## Comment utiliser ce support

Chaque chapitre suit la même structure : objectifs, mécanismes expliqués, chiffres et formules, exemples de configuration ou de code, pièges, travail pratique guidé, questions de compréhension et éléments de réponse. Les TP supposent un **serveur de test dédié** (idéalement deux sockets NUMA, ou au minimum un CPU avec plusieurs cœurs et SMT configurable), un accès `root`, Linux récent (6.x) et la possibilité de redémarrer avec des paramètres de noyau modifiés. Sur une VM cloud, de nombreux réglages (gouvernor, C-states, TLB, BIOS, isolation) sont masqués ou contrôlés par l'hôte : les TP restent utiles pour comprendre et mesurer, mais les résultats ne sont pas représentatifs d'un serveur bare metal.

Outils utilisés : `gcc`/`clang`/`g++`, `perf`, `cpupower`, `turbostat`, `numactl`, `numastat`, `taskset`, `chrt`, `lstopo`, `lscpu`, `ethtool`, `trace-cmd`, `bpftrace`, `stress-ng`, `sysstat`. Vérifiez versions et provenance avant de les installer.

## Parcours et travaux pratiques

| Module | Contenu | TP |
|---|---|---|
| **1 — Latence, débit et déterminisme** | Tick-to-trade, percentiles, jitter, TSC, méthodologie de mesure | TP 1 : banc de mesure de latence et d'histogramme |
| **2 — Microarchitecture et topologie** | Pipeline, exécution dans le désordre, prédiction de branches, SMT, topologie NUMA/LLC, mitigations | — |
| **3 — Caches et localité** | Hiérarchie, cohérence, false sharing, alignement, structures, prefetch | TP 2 : cache, alignement, false sharing |
| **4 — TLB et pagination** | Traduction d'adresses, TLB, page walks, huge pages, THP, shootdowns | TP 3 : TLB, 4 Ko vs 2 Mo vs 1 Go |
| **5 — NUMA, allocation et politiques mémoire** | First-touch, `mbind`, `set_mempolicy`, huge pages par nœud, allocateurs, `mlock` | TP 4 : NUMA, first-touch et politiques |
| **6 — Ordonnancement, isolation et IRQ** | EEVDF, temps réel, affinité, `isolcpus`, `nohz_full`, `rcu_nocbs`, IRQ, polling | TP 5 : isolation, bruit système et IRQ |
| **7 — Fréquence, énergie, BIOS et politiques** | P-states, C-states, governors, turbo, fréquence uncore, SMT, BIOS, mitigations | — |
| **8 — Cohérence, concurrence et communication** | Modèle mémoire, atomics, ring buffers, contention, false sharing, NIC/DMA | — |
| **9 — Mesure, profilage et chasse aux latences** | `perf`, PMU, top-down, tracing, histogrammes, coordination, études de cas | — |
| **10 — Concevoir un chemin critique HFT** | Architecture de bout en bout, kernel bypass, NIC, horloges, risque, validation | TP 6 : audit serveur et budget tick-to-trade |

Les corrigés des TP et de l'examen sont en **annexe E**. Les annexes comprennent également un glossaire (A), des checklists et modèles de rapport (B), une bibliographie de sources primaires (C) et un formulaire d'ordres de grandeur et d'aide-mémoire (D).

## Les principes directeurs

1. **Mesurer avant de régler.** Un réglage non mesuré est une croyance. Définissez la métrique, le point de mesure, la charge et le percentile avant de toucher à quoi que ce soit.
2. **La queue de distribution est le produit.** Optimisez p99.9 et le jitter, pas la moyenne d'un benchmark propre.
3. **Un seul changement à la fois.** Sans baseline et sans isolement des variables, vous ne saurez pas ce qui a amélioré ou dégradé le système.
4. **Le déterminisme se construit par soustraction.** Moins d'interruptions, moins d'allocations, moins de partage, moins de migrations, moins de travail non borné sur le chemin critique.
5. **La localité est reine.** Données, code, piles, buffers et interruptions doivent être sur le bon nœud NUMA, le bon cache, le bon cœur, au bon moment.
6. **La pagination est un impôt invisible.** Un TLB miss ou un page fault sur le chemin critique coûte des centaines à des milliers de cycles ; préparez, pré-allouez, pré-touchez.
7. **La concurrence coûte cher.** Ce qui est partagé entre cœurs se paie en cohérence de cache, en invalidation et en attente. Préférez le découpage par cœur et le passage de messages.
8. **La politique système fait partie du code.** Governor, C-states, SMT, IRQ, mitigations et BIOS changent la latence autant qu'une optimisation algorithmique.
9. **Sécurité et latence se arbitrent explicitement.** Désactiver une mitigation ou SMT n'est pas anodin : décision documentée, périmètre dédié, compensation.
10. **La preuve avant l'opinion.** Conservez les configurations, les versions, les histogrammes, les compteurs et les conditions de mesure. Un résultat reproductible vaut mieux qu'un ressenti.

## Édition décembre 2026 : ce qui compte pour ce cours

| Sujet | État pratique | Impact |
|---|---|---|
| Noyaux Linux 6.x | EEVDF, `madvise(MADV_COLLAPSE)`, cgroup v2 mature, `io_uring`, sched_ext en progression | Le ordonnanceur et les politiques mémoire évoluent ; vérifiez le comportement sur votre noyau, ne copiez pas des recettes de 2018 |
| CPU serveurs | Multiples CCD/CCX, LLC non inclusive, 5 niveaux de pagination possibles, 1 Go de pages géantes, SMT | La topologie et le partage de LLC déterminent la latence ; mesurez la topologie réelle avec `lscpu -e` et `lstopo` |
| Mitigations | KPTI, Spectre/Meltdown, MDS/TAA, Retbleed, BHI, GDS/RFDS et successeurs | Leur coût dépend de la charge ; les désactiver est une décision de sécurité, pas un réglage de performance anodin |
| Réseau | NIC 100/200/400 GbE, PTP matériel, RSS/flow steering, kernel bypass (DPDK, OpenOnload/ef_vi, RDMA) | Le chemin réseau et PCIe est souvent le premier poste du budget ; sa localité NUMA compte autant que le CPU |
| Mesure | PMU précises, PEBS/IBS, `perf` top-down, eBPF, horodatage NIC | On peut mesurer finement, mais l'instrumentation elle-même perturbe : choisissez le point de mesure et le coût |
| Menaces | Attaques par canaux auxiliaires, microarchitecture et supply chain | Un serveur de trading est une cible de valeur ; sécurité physique, accès, firmware et mises à jour font partie du système |

> **À retenir**
> - Ce cours vous apprend à **expliquer** une latence par ses causes matérielles et système, puis à la **mesurer** et à la **réduire** sans casser le déterminisme.
> - Les gains les plus rentables viennent rarement d'une micro-optimisation isolée : ils viennent de la suppression des pages faults, des migrations, des interruptions, des partages de cache et des blocages sur le chemin critique.
> - Chaque réglage doit être accompagné de sa justification, de son coût (sécurité, énergie, complexité) et de sa mesure.

# Module 1 — Latence, débit et déterminisme

> **Objectifs**
>
> - Décomposer la latence d'un système HFT en étapes mesurables : réception, traitement, décision, risque, émission.
> - Distinguer moyenne, médiane, percentiles, jitter, débit et latence de queue, et reconnaître les pièges du *coordinated omission*.
> - Mesurer en nanosecondes ou en cycles avec un coût d'instrumentation maîtrisé (`rdtsc`, `rdtscp`, horloge monotone, horodatage matériel).
> - Construire une baseline reproductible et un budget de latence par étage.
> - Réaliser un banc de mesure minimal qui produit un histogramme exploitable.

**Durée** : 4 h · **Prérequis** : Linux, notions de C/C++ et de réseau · **TP associé** : TP 1.

## 1.1 Pourquoi la latence gagne

Dans un marché électronique, la valeur d'une information décroît avec le temps. Un signal qui prédit un mouvement de prix pendant quelques microsecondes ne vaut rien s'il est exploité après la disparition de l'opportunité. Pour un teneur de marché, être plus lent qu'un concurrent signifie :

- **perdre la file d'attente** (*queue position*) : le prix affiché n'est plus le vôtre en premier, donc vous ne recevez pas l'exécution au moment où le marché bouge ;
- **subir la sélection adverse** : vos ordres sont exécutés précisément quand le prix va contre vous, parce que les acteurs plus rapides ont déjà annulé ou décalé les leurs ;
- **laisser fuir l'alpha** : un signal d'arbitrage ou de *momentum* se périme en quelques dizaines de microsecondes.

En HFT, la compétition n'est pas seulement « qui a le meilleur modèle » : c'est **qui traite l'événement le plus tôt, avec le moins de variance**. Un système dont la latence médiane est de 2 µs mais qui produit des pics à 80 µs une fois par minute perdra sur les moments qui comptent, car les pics arrivent justement lors des rafales de marché, des changements de volatilité et des événements réseau.

La latence a donc deux composantes à optimiser séparément :

1. **La latence centrale** (médiane, p50) : elle reflète le coût moyen du chemin critique — nombre d'instructions, accès mémoire, appels système, copies.
2. **La queue de latence** (p99, p99.9, p99.99, max) et le **jitter** : ils reflètent les événements rares et non déterministes — interruption, page fault, migration de tâche, compaction mémoire, TLB shootdown, lock contention, changement de fréquence, contention de bande passante.

> **Piège — optimiser la moyenne**
> Un benchmark qui affiche « latence moyenne : 1,8 µs » ne dit rien sur la queue. Un système peut améliorer sa moyenne en supprimant du travail sur les cas fréquents tout en dégradant les pics (par exemple en déclenchant des réveils du noyau ou des allocations sur les cas rares). Publiez toujours une distribution, au minimum p50, p99, p99.9 et max, avec le nombre d'échantillons et la durée de la mesure.

## 1.2 La chaîne tick-to-trade

Le chemin critique type d'un système de trading se décompose en étages. Les durées sont des ordres de grandeur à remplacer par vos mesures ; elles servent à raisonner sur les budgets.

```text
Marché / bourse
   │  paquet réseau (ordre, trade, quote, statut)
   ▼
[1] NIC + PCIe + DMA ──────────────── réception dans un buffer mémoire
   ▼
[2] Kernel bypass / pile réseau ───── polling, désencapsulation, timestamp
   ▼
[3] Ring buffer RX → parseur ─────── décodage binaire (SBE, FIX, ITCH, etc.)
   ▼
[4] Carnet d'ordres ───────────────── mise à jour du libro, événements
   ▼
[5] Stratégie ─────────────────────── calcul de signal, décision
   ▼
[6] Risque pré-trade ─────────────── limites, expositions, kill switch
   ▼
[7] Génération d'ordre ────────────── encodage, numéro de séquence
   ▼
[8] Ring buffer TX → NIC ──────────── transmission, horodatage sortie
   ▼
Bourse
```

Chaque frontière est un point de mesure potentiel : avant/après un ring buffer, à l'entrée et à la sortie du parseur, avant et après la décision. Un **budget tick-to-trade** se construit de bas en haut :

| Étage | Budget cible (exemple) | Poste de latence dominant | Levier principal |
|---|---|---|---|
| NIC/PCIe/DMA | 300-800 ns | latence PCIe, traitement NIC, coalescence | régler la NIC, le polling, la localité |
| Pile réseau / bypass | 200-700 ns | interruptions, copies, syscalls | kernel bypass, busy polling, IRQ sur le bon cœur |
| Décodage | 150-500 ns | accès mémoire, branches, format | parseur sans allocation, données compactes |
| Carnet | 200-800 ns | cache misses, pointeurs, contention | structures compactes, localité, sharding |
| Stratégie | 100-1000 ns | calcul, branches, appels | code droit, pas d'allocation, pas de lock |
| Risque | 50-300 ns | accès partagés, atomicité | état local, règles bornées |
| Émission + NIC | 300-800 ns | encodage, ring, porte, PCIe | émission directe, batching maîtrisé |

La somme d'un budget réaliste se situe aujourd'hui souvent entre **1 et 5 µs** pour un chemin critique très optimisé, et entre **10 et 100 µs** pour un système classique en espace utilisateur avec pile noyau. Les acteurs les plus rapides descendent sous la microseconde sur certaines étapes grâce à du matériel dédié (FPGA, NIC intelligente), mais le coût d'ingénierie et de validation croît brutalement.

**Débit ou latence ?** On ne peut pas maximiser les deux au même moment. Le *batching* (traiter 10 paquets à la fois) améliore le débit et l'efficacité CPU mais ajoute l'attente du dernier paquet du lot. Le polling permanent (`busy polling`) réduit la latence de réveil mais consomme un cœur entier et de l'énergie. En HFT, on privilégie la latence **bornée** et le débit **suffisant** : traiter un flux soutenu sans construire de files qui explosent en cas de rafale. La **loi de Little** rappelle que le nombre moyen d'éléments dans un système est le produit du débit par le temps de séjour : si le temps de séjour double, la file double à débit constant, jusqu'à saturation.

## 1.3 Les métriques qui comptent

### Distribution et percentiles

Soit une série de $N$ mesures de latence triées $t_{(1)} \le \dots \le t_{(N)}$. La médiane est $t_{(N/2)}$, le p99 est la valeur en dessous de laquelle 99 % des mesures tombent, le p99.9 la valeur à 99,9 %, etc. **Le maximum seul est fragile** (un seul échantillon peut être aberrant), mais un maximum proche du p99.99 signale une queue lourde structurelle.

| Métrique | Ce qu'elle raconte | Piège |
|---|---|---|
| Moyenne | Coût moyen | Masque complètement les pics |
| p50 | Comportement typique | Rassure à tort sur les rafales |
| p99 / p99.9 | Expérience des pires instants fréquents | Nécessite assez d'échantillons pour être stable |
| p99.99 / max | Événements rares : OOM, compaction, IRQ | Très sensible au volume et à la charge |
| Écart-type | Dispersion globale | Suppose une distribution gaussienne, faux ici |
| Jitter | Variation d'une mesure à l'autre ou de l'intervalle entre événements | Sensible à la définition utilisée |

**Combien d'échantillons ?** Pour estimer un p99.9 de façon raisonnable, il faut au moins plusieurs milliers d'observations, idéalement des dizaines de milliers ou plus. Un p99.99 stable demande des centaines de milliers d'échantillons sur des heures. Si vous mesurez 500 ordres, le p99.9 est la 1re ou la 2e pire valeur : vous ne mesurez pas le p99.9, vous mesurez le hasard.

### Coordinated omission et boucles de mesure

Le **coordinated omission** se produit quand le système est ralenti par une pause et que la mesure « saute » les événements qui auraient dû arriver pendant cette pause. Exemple classique : un générateur envoie un tick toutes les 100 µs et attend la réponse avant d'envoyer le suivant. Si une pause de 10 ms survient, le générateur n'envoie rien pendant la pause, et l'histogramme enregistre une seule latence élevée au lieu des 100 événements manqués. La queue de latence est sous-estimée.

Solution : mesurer en **boucle ouverte** (générer ou recevoir à intervalle planifié et horodater l'heure prévue et l'heure réelle) ou corriger les mesures en enregistrant l'écart entre l'échéance et l'événement traité. En production, l'horodatage matériel du NIC et l'horodatage applicatif donnent deux points fiables ; le reste est une estimation de la file d'attente.

### Latence de service, latence d'attente, latence de bout en bout

Trois mesures différentes sont souvent mélangées :

- **Latence de traitement** : temps CPU entre le début et la fin d'une fonction (par exemple le parseur). Utile pour optimiser un étage, insuffisante pour juger l'expérience.
- **Latence d'attente** : temps passé dans une file avant d'être traité. C'est ici que le batching, le manque de cœurs ou une pause GC/logging se voient.
- **Latence de bout en bout** : de l'événement externe (timestamp NIC à l'entrée de la bourse) à l'effet externe (timestamp NIC de sortie ou acquittement bourse). C'est la seule qui compte pour le P&L, mais elle exige une horloge comparable entre les points.

## 1.4 Mesurer des nanosecondes

### TSC : le compteur de cycles de référence

Sur x86, le **Time Stamp Counter** (`rdtsc`) est un compteur 64 bits incrémenté à une fréquence constante (`constant_tsc`, `nonstop_tsc`). Ce n'est pas exactement le nombre de cycles du cœur à chaque instant : il suit une fréquence de référence, alors que le cœur peut « turboter » ou changer de fréquence. Pour convertir des cycles TSC en nanosecondes, on mesure la fréquence TSC une fois au démarrage, ou on récupère la valeur dans `/proc/cpuinfo` / `dmesg`.

```cpp
#include <x86intrin.h>
#include <cstdint>

inline uint64_t tsc_begin() {
    _mm_lfence();            // empêche la réordonnancement avant rdtsc
    return __rdtsc();
}
inline uint64_t tsc_end() {
    uint64_t t = __rdtscp(nullptr);  // rdtscp est partiellement sérialisant
    _mm_lfence();
    return t;
}
```

Pour mesurer une petite fonction, le coût de l'horodatage lui-même (quelques dizaines de cycles) doit être soustrait ou rendu négligeable. `rdtsc` peut être réordonné par le processeur autour de la charge mesurée ; `lfence` avant/après ou `rdtscp` limite ce réordonnancement. Pour des intervalles de quelques nanosecondes, la précision est mauvaise ; pour des fonctions de centaines de cycles, elle est excellente.

**TSC et fréquence :** `perf stat` distingue `cycles` (cycles du cœur) et `ref-cycles` (référence). Un code qui prend 1 000 cycles à 2,5 GHz dure 400 ns ; le même code à 3,8 GHz dure 263 ns. Si le governor change de fréquence pendant la mesure, vos résultats deviennent incomparables. Pour les benchmarks, fixez la fréquence ou verrouillez le gouvernor (Module 7), et documentez la fréquence réelle (`turbostat` donne la fréquence effective).

### Horloge monotone et horodatage matériel

`clock_gettime(CLOCK_MONOTONIC_RAW, ...)` est implémenté via vDSO : pas d'appel système, mais un coût de l'ordre de 15-30 ns et une précision dépendante de la source d'horloge. Pour le P&L et la corrélation avec la bourse, la référence est l'**horodatage matériel** : NIC avec PTP, commutateurs et horloges de bourse. Il faut alors soigner la synchronisation (PTP, phc2sys, vérification de l'offset et de la dérive) et savoir quel timestamp est pris (avant/après la désérialisation, à la sortie du PHY, etc.).

**Le coût de l'instrumentation** : écrire un timestamp dans un tableau à chaque événement ajoute un accès mémoire, parfois un défaut de cache, et peut changer le comportement du code. En production, on échantillonne, on agrège dans des compteurs par cœur, ou on enregistre dans un ring buffer dédié à un cœur de télémétrie. En benchmark, on peut mesurer chaque itération mais on vérifie que le résultat ne dépend pas de la mesure (comparer avec/sans instrumentation).

## 1.5 Construire une baseline reproductible

Une mesure isolée ne vaut rien. Une baseline doit documenter :

| Élément | À noter |
|---|---|
| Matériel | CPU, microcode, BIOS, sockets, NUMA, SMT, RAM (fréquence, canaux), NIC, disque |
| Noyau | Version, paramètres de boot (`/proc/cmdline`), mitigations actives, modules |
| Politiques | Governor, C-states, turbo, `isolcpus`, `nohz_full`, IRQ, THP, huge pages, `numa_balancing` |
| Logiciel | Commit, options de compilation (`-O3`, `-march=native`, LTO), versions des bibliothèques |
| Charge | Débit, taille des messages, nombre de flux, durée, taux de rafale, warmup |
| Méthode | Boucle ouverte/fermée, point de mesure, nombre d'échantillons, pinning, fréquence effective |

**Protocole minimal** : (1) isoler la machine de toute charge non nécessaire ; (2) épingler le processus de mesure et la cible sur des cœurs dédiés ; (3) fixer la fréquence ou mesurer la fréquence à chaque run ; (4) faire un warmup suffisant pour charger le code et les données ; (5) alterner A/B (A, B, A, B) pour annuler la dérive thermique et les effets de cache ; (6) répéter le run et publier la variabilité entre runs ; (7) conserver les histogrammes bruts.

> **Piège — le banc qui mesure le banc**
> Un benchmark qui alloue dynamiquement, écrit sur stdout, fait des appels système ou mesure avec une horloge coûteuse sur chaque événement mesure surtout le coût de son instrumentation. Vérifiez que la latence observée ne s'effondre pas quand vous retirez l'instrumentation, et que l'ordre de grandeur est cohérent avec le nombre d'instructions et les accès mémoire attendus.

## 1.6 TP 1 — Banc de mesure de latence et d'histogramme

**Objectif** : écrire un petit banc qui mesure la latence d'une fonction et produit un histogramme en percentiles, sur un cœur épinglé.

**Étape 1 — Préparer la machine.** Vérifiez la topologie et la fréquence.

```bash
lscpu -e
cat /proc/cmdline
cpupower frequency-info | head -30
taskset -pc $$
```

Notez un cœur isolé (par exemple le CPU 4) que vous utiliserez pour le banc. Pour un premier TP, contentez-vous d'épingler le processus avec `taskset -c 4` ; l'isolation complète sera vue au Module 6.

**Étape 2 — Écrire le banc.** Le programme suivant mesure une fonction de hachage ou une somme de tableau, collecte des milliers d'échantillons et imprime un histogramme logarithmique simple.

```cpp
#include <x86intrin.h>
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <vector>

static inline uint64_t begin() { _mm_lfence(); return __rdtsc(); }
static inline uint64_t end()   { uint64_t t = __rdtscp(nullptr); _mm_lfence(); return t; }

// Travail à mesurer : remplacez par votre fonction.
__attribute__((noinline))
uint64_t work(uint64_t x, const uint64_t* data, size_t n) {
    for (size_t i = 0; i < n; ++i) x = (x ^ data[i]) * 1099511628211ULL;
    return x;
}

int main() {
    const size_t N = 20000;
    std::vector<uint64_t> data(4096, 0x9e3779b97f4a7c15ULL);
    std::vector<uint64_t> samples; samples.reserve(N);
    uint64_t x = 1;
    for (int i = 0; i < 2000; ++i) x ^= work(x, data.data(), data.size()); // warmup
    for (size_t i = 0; i < N; ++i) {
        uint64_t a = begin();
        x ^= work(x, data.data(), data.size());
        uint64_t b = end();
        samples.push_back(b - a);
    }
    std::sort(samples.begin(), samples.end());
    auto pct = [&](double p) { return samples[(size_t)(p * (samples.size() - 1))]; };
    double tsc_ghz = 2.5; // mesurez la vôtre !
    printf("tsc_ghz=%.3f  p50=%.0f cyc (%.0f ns)  p99=%.0f cyc (%.0f ns)  p99.9=%.0f cyc  max=%.0f cyc\n",
           tsc_ghz,
           (double)pct(0.50), pct(0.50) / tsc_ghz,
           (double)pct(0.99), pct(0.99) / tsc_ghz,
           (double)pct(0.999), (double)pct(1.0));
    return 0;
}
```

Compilez et exécutez :

```bash
g++ -O3 -march=native -std=c++20 bench.cpp -o bench
taskset -c 4 ./bench
taskset -c 4 ./bench
```

**Résultat attendu** : des valeurs de l'ordre de quelques centaines à quelques milliers de cycles selon la taille du tableau, avec un p99 proche du p50 si rien ne perturbe le banc. Si vous observez des pics à 10 000-50 000 cycles, cherchez : fréquence variable, contention, IRQ sur le cœur, migration (vérifiez avec `taskset -pc`), défauts de cache du warmup, ou compilateur qui a supprimé/transformé le travail.

**Étape 3 — Faire varier la charge.** Réduisez `data.size()` à 64 puis augmentez à 1 000 000 d'éléments. Que devient la latence ? Pourquoi ? (Indice : L1/L2/L3, TLB, DRAM.)

**Étape 4 — Instrumenter sans mesurer.** Enregistrez la fréquence effective avec `turbostat --show Bzy_MHz` ou `perf stat -e cycles,ref-cycles` pendant le run. Refaites le run avec le gouvernor `performance` (si vous pouvez) et comparez les cycles, pas seulement les nanosecondes.

**Critères de réussite** : vous savez convertir cycles TSC en ns, vous avez produit un histogramme, vous avez vérifié l'épinglage et la fréquence, et vous pouvez expliquer l'écart entre deux runs.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Temps négatif ou aberrant | `rdtsc` non sérialisé, migration, TSC instable | `lfence`/`rdtscp`, épinglage, vérifier `constant_tsc` |
| Latence multipliée par 2-3 | Fréquence du cœur changée, turbo | Fixer le gouvernor ou mesurer `cycles` et la fréquence |
| Pics réguliers | IRQ, tick noyau, tâche de fond | Isoler les cœurs (Module 6), surveiller `/proc/interrupts` |
| Code trop rapide | Compilateur a optimisé le travail | `noinline`, `asm volatile("" : "+r"(x))`, lire le résultat |
| p99.9 identique au max | Trop peu d'échantillons | Augmenter N ou mesurer plus longtemps |

## 1.7 Vérifiez votre compréhension

1. Pourquoi la latence moyenne est-elle une métrique trompeuse pour un système HFT ?
2. Qu'est-ce que le *coordinated omission* et comment le corriger ?
3. Quelle est la différence entre un cycle TSC et un cycle du cœur ? Pourquoi faut-il mesurer la fréquence pour convertir des cycles en nanosecondes ?
4. Pourquoi un p99.9 estimé sur 500 événements n'est-il pas fiable ?
5. Que mesure la loi de Little et quel est son intérêt pour dimensionner une file ?
6. Citez trois éléments à documenter dans une baseline de performance.

**Éléments de réponse**

1. Parce que la queue de distribution (p99.9, pire cas) détermine les pertes lors des rafales et des pics de volatilité ; des pics rares peuvent dominer le P&L alors que la moyenne reste basse.
2. Le générateur cesse d'envoyer pendant une pause et ne mesure qu'une seule latence élevée au lieu de toutes les échéances manquées ; il faut mesurer en boucle ouverte ou enregistrer l'écart entre l'échéance prévue et l'événement traité.
3. Le TSC suit une fréquence de référence constante, tandis que le cœur peut changer de fréquence (turbo, P-states). Convertir des cycles en ns exige la fréquence effective, ou mesurer en cycles et documenter la fréquence.
4. Parce que le p99.9 tomberait sur la 1re ou 2e valeur extrême d'une série trop courte : c'est un maximum déguisé, très instable statistiquement.
5. Le nombre moyen d'éléments dans un système est le débit multiplié par le temps de séjour ; à débit constant, une hausse de la latence fait croître la file, ce qui permet de dimensionner les buffers et de détecter les points de saturation.
6. Matériel/BIOS/microcode, version du noyau et paramètres de boot, politiques CPU (governor, C-states, turbo), options de compilation, charge et méthode de mesure, fréquence effective, point de mesure et nombre d'échantillons.

> **À retenir**
> - Optimisez **la distribution**, pas la moyenne : p50, p99, p99.9, p99.99, jitter, et le contexte de mesure.
> - **Mesurez avant de régler** et documentez la fréquence, l'isolation, la charge et le point de mesure.
> - Le **budget tick-to-trade** se construit étage par étage ; chaque étage a un poste dominant et un levier.
> - Le coût de l'instrumentation et le *coordinated omission* peuvent fausser complètement vos conclusions.

# Module 2 — Microarchitecture et topologie

> **Objectifs**
>
> - Comprendre où passent les cycles : front-end, exécution hors ordre, prédiction de branches, accès mémoire et ports d'exécution.
> - Lire la topologie réelle d'un serveur (sockets, nœuds NUMA, cœurs, SMT, LLC, CCD/CCX) et en déduire les placements à éviter.
> - Expliquer le coût des mitigations matérielles (Spectre, Meltdown, MDS/TAA, etc.) et les arbitrages sécurité/latence.
> - Identifier les réglages BIOS/firmware qui changent la latence et le jitter.
> - Lire les grands indicateurs PMU (IPC, stalled cycles, top-down) pour orienter une optimisation.

**Durée** : 3 h 30 · **Prérequis** : Module 1 · **TP associé** : aucun (à intégrer au TP 6).

## 2.1 Où passent les cycles

Un cœur moderne n'exécute pas les instructions dans l'ordre du programme. Il découpe les instructions x86 en **micro-opérations** (µops), les renomme, les place dans une fenêtre d'exécution hors ordre (ROB, *reorder buffer*), les exécute dès que leurs opérandes sont prêtes sur des ports d'exécution parallèles, puis les valide dans l'ordre. Comprendre ce pipeline permet de savoir pourquoi deux codes qui « font la même chose » ont des latences différentes.

Les grandes étapes :

1. **Front-end** : prédiction de branche (BTB, prédicteur directionnel), cache d'instructions, décodage, µops cache. Un bon code droit sans branche imprévisible alimente le front-end sans bulle.
2. **Renommage et ordonnancement** : les registres architecturaux sont renommés pour éliminer les dépendances fausses (WAW/WAR). Le ROB et le *scheduler* attendent les opérandes. Un manque de registres ou un ROB saturé limite le parallélisme.
3. **Exécution** : ports d'exécution (ALU, multiplication, divisions, chargements, stockages, SIMD). Une division ou une multiplication vectorielle coûte plusieurs cycles de latence et peut bloquer un port.
4. **Mémoire** : chargements et stockages passent par les buffers dédiés et la hiérarchie de caches. C'est souvent le goulot dominant des applications de trading : la mémoire est loin, le cache est petit.
5. **Retirement** : les instructions se terminent dans l'ordre ; une branche mal prédite ou un chargement manqué bloque le retirement et vide une partie du pipeline.

**Misprediction de branche** : une branche conditionnelle imprévisible coûte couramment de l'ordre de **15 à 25 cycles** sur les architectures modernes (à vérifier avec `perf stat -e branch-misses`). Un `if` sur un événement de marché aléatoire peut donc coûter plus cher que le calcul qu'il protège. Techniques : branches sans condition (*branchless*), tables de correspondance, données triées, traitement par lots, `cmov` généré par le compilateur, ou acceptation explicite du coût.

**Débit vs latence des instructions** : une addition a une latence de 1 cycle et un débit de plusieurs par cycle ; une division entière a une latence de plusieurs dizaines de cycles et un débit faible. Pour le chemin critique, la **chaîne de dépendances** compte souvent plus que le nombre total d'instructions : une boucle de 100 additions dépendantes prend ~100 cycles, alors que 100 additions indépendantes peuvent s'exécuter en une fraction de cela. Le compilateur et le CPU réordonnent les indépendantes ; ils ne peuvent pas casser une dépendance de données.

**Top-down** : pour savoir si un code est limité par le front-end, l'exécution, la mémoire ou les mauvaises spéculations, on utilise l'analyse *top-down* (`perf stat --topdown` ou des événements `topdown.*` selon CPU). Les quatre catégories sont :

| Catégorie | Signification | Indices typiques |
|---|---|---|
| **Retiring** | Instructions utiles retirées | IPC élevé, peu de stalls |
| **Bad speculation** | Travail jeté (branches mal prédites) | `branch-misses` élevé, `topdown-bad-spec` |
| **Frontend bound** | Le front-end ne fournit pas assez de µops | I-cache misses, décodage, gros code |
| **Backend bound** | Ports d'exécution saturés ou attente mémoire | `stalled-cycles-backend`, cache misses, `memory_bound` |

Un code de trading typique est souvent **backend/mémoire** : il attend des données qui ne sont pas dans le cache. Avant d'optimiser une chaîne de calculs, vérifiez que vous n'êtes pas simplement en attente de DRAM ou d'un accès non local.

## 2.2 IPC, fréquence et latence

La latence en secondes est le produit du nombre de cycles par la durée d'un cycle :

$$T = \frac{N_{\text{cycles}}}{f}$$

Optimiser la latence peut donc passer par **réduire les cycles** (code, cache, TLB) ou **augmenter la fréquence** (turbo, refroidissement, governor). Les deux interagissent : une charge vectorielle intense ou un nombre élevé de cœurs actifs peut réduire la fréquence turbo. Un code qui consomme moins de cycles peut aussi permettre un turbo plus élevé, surtout s'il utilise moins de cœurs simultanément.

**IPC** (*instructions per cycle*) = instructions retirées / cycles. Un IPC élevé n'est pas une fin en soi : un code qui exécute 10 000 instructions à IPC 4 peut être plus lent qu'un code qui en exécute 500 à IPC 1,5. Mesurez toujours la latence de bout en bout de l'étage, puis regardez les compteurs pour comprendre.

Sur les serveurs multi-cœurs, la fréquence n'est pas uniforme : elle dépend du nombre de cœurs actifs, de la puissance, de la température, des limites de package et de la qualité du refroidissement. En HFT, on privilégie souvent des fréquences plus basses mais **stables** plutôt qu'un turbo agressif qui varie avec la charge et crée du jitter. C'est un arbitrage à mesurer sur votre charge réelle.

## 2.3 Lire la topologie : sockets, NUMA, SMT, LLC

La topologie réelle est la carte qui détermine où placer les threads, les buffers, les IRQ et les files NIC. Ne la supposez jamais : lisez-la.

```bash
lscpu
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE,MAXMHZ,MINMHZ
lstopo --of console
numactl -H
cat /sys/devices/system/cpu/cpu*/topology/thread_siblings_list
```

**SMT** (*Simultaneous Multithreading*, Hyper-Threading chez Intel) : deux threads logiques partagent le cœur physique et ses ressources (L1/L2, ports d'exécution, BTB, buffers). Un thread seul peut utiliser tout le cœur ; deux threads qui travaillent en même temps se disputent les ressources et créent de la variabilité. Pour un chemin critique, les options sont : (a) désactiver SMT (`nosmt` ou BIOS) pour maximiser la prévisibilité ; (b) laisser SMT activé mais placer les threads critiques sur des cœurs physiques distincts, jamais sur les deux frères SMT du même cœur ; (c) réserver les frères SMT à des tâches non critiques. Vérifiez toujours `thread_siblings_list` : le numéro logique ne suffit pas, la numérotation dépend de la plateforme.

**LLC** (*Last Level Cache*, généralement L3) : partagé entre les cœurs d'un socket, parfois entre plusieurs *slices* (anneaux Intel, CCD/CCX AMD). Deux cœurs qui partagent la même LLC communiquent plus vite et se disputent le même cache ; deux cœurs sur des CCD différents ont une latence de cohérence plus élevée et un cache séparé. Sur AMD EPYC, chaque CCD regroupe plusieurs cœurs et sa propre L3 ; sur Intel, la LLC est souvent partagée à l'échelle du socket avec des tranches. `lstopo` et `lscpu -e` montrent les nœuds ; les compteurs `perf` et des benchmarks de latence confirment le coût réel des traversées.

**NUMA** : chaque socket (ou parfois chaque groupe de cœurs, *sub-NUMA clustering*) a son contrôleur mémoire. Accéder à la mémoire d'un autre nœud passe par l'interconnexion inter-sockets : latence et bande passante dégradées. Voir Module 5. Pour la topologie, retenez qu'un thread doit être placé sur un cœur du nœud où sont ses buffers, ses files NIC et ses interruptions.

**CPU hybrides (P/E cores)** : certaines générations Intel combinent cœurs performance et efficacité, avec des jeux d'instructions et des fréquences différents. Pour un chemin critique HFT, on évite les cœurs E (fréquence et latence moindres) et on vérifie que le placement ne migre pas vers eux. `lscpu -e` expose le type de cœur sur les plates-formes concernées.

**Fréquence uncore** : la fréquence de l'anneau, du contrôleur mémoire et du cache de dernier niveau peut être réglée séparément (sur certains CPU). Une fréquence uncore basse peut augmenter la latence LLC et mémoire même si les cœurs sont rapides.

## 2.4 Mitigations matérielles et sécurité

Depuis 2018, les CPU ont reçu des mécanismes pour limiter les attaques par exécution spéculative et canaux auxiliaires : Meltdown (KPTI/PTI, PCID), Spectre v1/v2 (retpoline, IBRS/eIBRS, STIBP, IBPB), MDS/TAA (VERW, vidage L1D à la commutation de contexte), Retbleed, BHI, GDS/RFDS, entre autres. Chaque mitigation a un coût qui dépend du profil d'utilisation :

- **KPTI** isole les tables de pages noyau et utilisateur ; il coûte surtout sur les appels système et les fautes de page, moins sur du calcul pur. PCID réduit le coût des basculements.
- **Spectre v2** : retpoline (thunks), IBRS/eIBRS, STIBP pour SMT ; leur coût dépend du nombre de transitions noyau/utilisateur et des branchements indirects.
- **MDS/TAA** : vidage des buffers lors des changements de contexte, coût visible sur des IA/O et des context switches élevés.
- **GDS/RFDS** : mitigations liées aux registres vectoriels et aux fautes, coût sur certaines charges.

Sur un serveur de trading **dédié**, mono-tenant, sans exécution de code non fiable d'un autre locataire, certaines mitigations peuvent avoir un coût disproportionné par rapport au risque. Mais les désactiver n'est jamais neutre :

1. Le serveur exécute du code tiers (bibliothèques, connecteurs, agents de monitoring, conteneurs) et reçoit des données externes : la surface n'est pas nulle.
2. Le BIOS/microcode et les engagements clients/réglementaires peuvent exiger des mitigations actives.
3. Une faille future peut toucher une mitigation désactivée.
4. En colocation, le risque de canal auxiliaire entre locataires est matériel.

**Décision documentée** : identifiez la politique (exigence client, référence CIS, politique interne), évaluez le coût mesuré sur votre charge, décidez par machine/profil, et compensez (isolation physique, accès restreint, pas de code non fiable, surveillance). Vérifiez l'état réel :

```bash
lscpu | grep -i -E 'vulnerab|mitig'
for f in /sys/devices/system/cpu/vulnerabilities/*; do echo "$f: $(cat "$f")"; done
cat /proc/cmdline
```

Les paramètres noyau (`mitigations=auto`, `nosmt`, `pti=on/off`, etc.) et les réglages microcode/Bios interagissent : ne vous fiez pas à un seul fichier.

## 2.5 BIOS, firmware et virtualisation

Le BIOS/UEFI et le firmware déterminent une partie du comportement que le noyau ne peut pas corriger :

| Réglage | Effet typique | Recommandation HFT (à valider) |
|---|---|---|
| Turbo / Boost | Fréquence maximale variable | Tester stable vs max ; mesurer le jitter |
| C-states / Deep sleep | Latence de réveil, économie d'énergie | Souvent désactivés ou limités (Module 7) |
| SMT / Hyper-Threading | Débit vs prévisibilité et sécurité | Décider par profil ; isoler les frères |
| Power profile / Performance | Limites de puissance, fréquence | Profil performance ou OS control, vérifier la dissipation |
| IOMMU / VT-d | Isolation DMA, latence et compatibilité | Nécessaire pour VFIO/DPDK ; mesurer le coût |
| ASPM (PCIe) | Économie d'énergie, latence des liens | Désactiver l'ASPM agressif sur les liens NIC/SSD critiques |
| NMI watchdog | Détection de blocages, NMI périodiques | Utile en debug ; comprendre le coût et l'effet sur l'isolation |
| SMM / IPMI / gestion | Interruptions système hors OS, latence | Vérifier la fréquence des SMI, firmware à jour, accès restreint |
| Débit mémoire, canaux, ECC | Bande passante et latence | Peupler tous les canaux, timings validés, ECC si requis |
| Virtualisation / VBS | Isolation, coût mémoire/IO | Sur bare metal dédié, évaluer le besoin |
| Above 4G decoding, SR-IOV | Accès mémoire 64 bits, files NIC | Nécessaire pour grandes BAR et NIC avancées |

**Microcode** : mettez à jour BIOS et microcode (`microcode` package de la distribution ou firmware fournisseur). Les correctifs de sécurité et de stabilité microarchitecturale peuvent modifier la performance ; testez après mise à jour.

**Machines virtuelles** : en VM, le vCPU peut être préempté par l'hyperviseur, les caches et TLB sont virtualisés (souvent avec des coûts), les compteurs PMU sont limités et les politiques freq/C-state/IRQ ne sont pas sous votre contrôle. Un HFT sérieux utilise du bare metal, ou à défaut un hôte dédié avec CPU pinning, huge pages et passthrough NIC (VFIO/SR-IOV), et mesure l'impact de l'hyperviseur.

## 2.6 Vérifiez votre compréhension

1. Pourquoi une branche imprévisible peut-elle coûter plus cher que le calcul qu'elle évite ?
2. Que signifie « backend bound » en analyse top-down, et quel type de code HFT est souvent concerné ?
3. Pourquoi faut-il lire `thread_siblings_list` plutôt que supposer que le CPU 8 et le CPU 9 sont des cœurs physiques différents ?
4. Comment expliquer qu'un code plus économe en instructions puisse être plus lent qu'un code plus long ?
5. Pourquoi la désactivation des mitigations Spectre/Meltdown n'est-elle jamais une décision purement technique ?
6. Citez deux réglages BIOS qui peuvent créer du jitter et un moyen de les vérifier.

**Éléments de réponse**

1. Une mauvaise prédiction vide le pipeline et coûte de l'ordre de 15 à 25 cycles ; si la branche est aléatoire et que le calcul évité est court, le misprediction coûte plus que le calcul.
2. Le CPU attend des données ou des ports d'exécution : c'est fréquent dans les parseurs, carnets d'ordres et accès aux grosses structures ; les cache/TLB misses et la bande passante mémoire dominent.
3. Parce que la numérotation logique est arbitraire et que SMT expose deux threads logiques par cœur physique ; deux threads frères se disputent L1/L2 et les ports.
4. Si le code plus long a moins de dépendances, moins de branches mal prédites, moins de cache misses ou un meilleur parallélisme, il consomme moins de cycles réels que le code court mais bloqué sur une chaîne de dépendances ou un accès mémoire.
5. Parce que le serveur reste exposé à du code tiers, aux données externes et aux futures failles, et que des exigences de sécurité, de conformité ou de colocation peuvent s'appliquer ; il faut une décision de risque documentée et des compensations.
6. Par exemple C-states profonds, turbo/power caps, SMT, ASPM ou SMI/IPMI ; vérifier avec `turbostat`, `cpupower idle-info`, les logs de fréquence, et des benchmarks de réveil/jitter.

> **À retenir**
> - La latence se joue sur les **dépendances, branches, accès mémoire et topologie**, pas sur le seul nombre d'instructions.
> - **Lisez la topologie réelle** : sockets, nœuds NUMA, SMT, LLC/CCD, E-cores ; placez threads, buffers et IRQ en conséquence.
> - Les **mitigations** et les réglages **BIOS/firmware** ont un coût mesurable et des implications de sécurité : documentez l'arbitrage.
> - En VM, le contrôle est partiel : mesurez ce que l'hyperviseur laisse voir et comparez au bare metal.

# Module 3 — Caches et localité

> **Objectifs**
>
> - Expliquer la hiérarchie de caches, l'organisation par ligne de 64 octets, les correspondances et les politiques de remplacement.
> - Comprendre la cohérence de cache (MESI/MOESI), le false sharing, le true sharing et le coût des écritures partagées.
> - Concevoir des structures de données et des buffers adaptés au cache : tableaux contigus, séparation chaud/froid, alignement, padding, anneaux SPSC.
> - Utiliser prefetch, préchargement logiciel et écritures non temporelles à bon escient.
> - Mesurer les cache misses et le false sharing avec `perf` et `perf c2c`, et corriger un microbenchmark contaminé.

**Durée** : 4 h · **Prérequis** : Modules 1-2 · **TP associé** : TP 2.

## 3.1 La hiérarchie mémoire en chiffres

Les chiffres exacts varient selon le CPU, mais les ordres de grandeur sont stables et expliquent l'essentiel :

| Niveau | Taille typique par cœur | Latence approximative | Accès typique | Partagé entre |
|---|---|---|---|---|
| Registres | quelques centaines d'octets | 0-1 cycle | immédiat | thread |
| L1 data / instr | 32-64 Ko | 4-6 cycles | ligne 64 octets | cœur physique (SMT) |
| L2 | 0,5-2 Mo | 12-18 cycles | ligne 64 octets | cœur physique (SMT) |
| L3 / LLC | 16-128 Mo (socket) | 40-80 cycles | ligne 64 octets | cœurs du socket/CCD |
| DRAM locale | plusieurs Go | 80-130 ns (~200-400 cycles) | ligne + ouverture | nœud NUMA |
| DRAM distante | plusieurs Go | 130-250 ns | ligne | autre nœud NUMA |
| Interconnexion PCIe / NIC | - | centaines de ns | DMA/TLP | périphérique |

Ces chiffres suffisent à guider les priorités : **un cache miss DRAM coûte environ 100 fois un accès L1**. Un parseur qui fait 20 accès aléatoires en DRAM sur le chemin critique peut dépenser plus de 2 000 cycles (~1 µs à 2 GHz) uniquement en attente mémoire. Le travail algorithmique devient secondaire par rapport à la localité.

**Une ligne de cache** mesure 64 octets sur x86 (et sur la plupart des architectures serveurs). Le CPU ne charge pas un octet isolé : il charge une ligne entière (parfois par secteurs de 32 octets) depuis le niveau inférieur. Ensuite, un accès proche (dans la même ligne) est quasi gratuit ; un accès dans une autre ligne peut coûter un accès cache complet.

**Le cache est organisé en ensembles** : une adresse mémoire est répartie entre un numéro d'ensemble (*set*), un *tag* et un offset dans la ligne. Pour un cache à $N$ voies (*N-way set associative*), chaque ensemble contient $N$ lignes ; une nouvelle ligne évince une ligne de la même voie. Un cache à 48 Ko, 12 voies, 64 octets par ligne contient 64 ensembles. Conséquence : deux adresses distantes d'un multiple de la taille du cache (par exemple 48 Ko) peuvent se disputer le même ensemble et s'évincer mutuellement, même si le cache est loin d'être plein : c'est un **conflit d'ensemble** (associativité). Les boucles qui parcourent des tableaux avec un pas de puissance de deux (64 Ko, 1 Mo) peuvent créer des conflits ; ajouter un padding ou changer l'ordre de parcours aide.

**Inclusif ou non inclusif** : la LLC peut être inclusive (elle contient une copie de tout ce qui est dans L1/L2), exclusive ou *victim cache* (non inclusive). Cela change le coût d'un miss et la manière dont les lignes sont évincées. Retenez surtout que la LLC est généralement **partagée** entre les cœurs d'un socket ou d'un CCD : un thread qui balaie de gros tableaux peut évincer les données chaudes d'un autre thread.

## 3.2 Cohérence et partage entre cœurs

Si chaque cœur avait son propre cache sans coordination, deux threads écrivant la même variable verraient des valeurs différentes. Les protocoles de cohérence (MESI, MOESI, etc.) maintiennent l'illusion d'une mémoire unique :

- **M (Modified)** : la ligne est modifiée dans ce cache uniquement ; la mémoire principale est périmée.
- **E (Exclusive)** : la ligne est propre et présente uniquement dans ce cache.
- **S (Shared)** : la ligne est propre et peut être présente dans plusieurs caches.
- **I (Invalid)** : la ligne n'est pas valide dans ce cache.
- **O (Owned, MOESI)** : ligne modifiée mais partagée, le propriétaire fournit la donnée aux autres.

Lorsqu'un cœur veut écrire dans une ligne qu'il ne possède pas seul, il doit obtenir la propriété exclusive : les autres caches invalident leur copie. C'est une **requête de propriété** (*RFO*, *Read For Ownership*) suivie d'une invalidation. Si la ligne était modifiée ailleurs, la donnée doit d'abord être transférée. Ce trafic est invisible dans le code mais bien réel dans les performances.

### False sharing et true sharing

- **True sharing** : plusieurs threads accèdent réellement à la même donnée (compteur partagé, file d'ordres, carnet partagé). Le coût est intrinsèque ; il se réduit par le découpage (sharding), le passage de messages ou des structures concurrentes adaptées.
- **False sharing** : deux threads écrivent dans des variables **différentes** mais situées sur la **même ligne de cache**. Le matériel ne sait pas distinguer les octets : chaque écriture invalide la ligne chez l'autre cœur, qui doit la reprendre pour écrire la sienne. Le ping-pong de lignes peut multiplier le coût par 10 ou plus, et créer une latence erratique.

Exemple classique : deux compteurs par cœur dans un tableau `uint64_t counters[2]` : ils tiennent dans la même ligne de 64 octets si rien ne les sépare. Chaque incrémentation par deux cœurs différents provoque des invalidations mutuelles.

```cpp
// Mauvais : les deux compteurs partagent probablement une ligne
struct BadCounters { uint64_t rx; uint64_t tx; };

// Bon : chaque variable chaude a sa propre ligne (ou une structure par cœur)
struct alignas(64) PaddedCounter { std::atomic<uint64_t> value{0}; };
struct GoodCounters { PaddedCounter rx; PaddedCounter tx; };
```

En C++17, `std::hardware_destructive_interference_size` (si défini par l'implémentation) donne la taille de ligne recommandée ; `alignas(64)` est explicite et portable sur x86, à adapter si l'architecture diffère. Attention aux structures de taille multiple de 64 : si deux structures sont allouées contiguës, elles ne partagent pas de ligne ; si vous ajoutez un champ après, vous pouvez décaler le suivant et créer un partage inattendu. Vérifiez avec `static_assert(sizeof(GoodCounters) % 64 == 0)` ou un padding explicite.

**Le piège du rembourrage inutile** : les caches ne sont pas gratuits. Mettre 64 octets entre chaque petit objet peut faire exploser l'empreinte mémoire et dégrader la localité (plus de lignes à charger, plus de TLB). Le padding se justifie pour des variables **écrites fréquemment par des cœurs différents** ; pour des données lues seules, le partage n'est pas un problème (copies en S : lecture concurrente gratuite tant que personne n'écrit).

**4K aliasing et store forwarding** : sur certains CPU, un chargement peut entrer en conflit avec un stockage récent dont l'adresse diffère de 4 Ko (même index d'ensemble ou mauvaise prédiction d'alias), ce qui provoque un faux échec de *store-to-load forwarding* et ralentit le chargement. Cela apparaît dans des boucles de copie ou des structures à tailles critiques. Les compteurs `perf` spécifiques (`ld_blocks.no_sr`, `store_forward_blocks.*` selon CPU) et l'expérimentation aident à diagnostiquer.

## 3.3 Concevoir pour le cache

### Structures compactes et accès séquentiel

Le CPU et les préfetcheurs matériels adorent les accès **séquentiels** et **contigus**. Une recherche dichotomique dans un grand tableau fait des accès aléatoires (un par niveau) et rate souvent le cache ; un balayage linéaire d'un tableau compact, ou une table de hachage ouverte avec des seaux contigus, peut être plus rapide malgré une complexité algorithmique supérieure. En HFT, le carnet d'ordres et les tables de prix sont souvent des structures contiguës de petite taille, indexées par niveau ou par identifiant, plutôt que des arbres de pointeurs.

**SoA vs AoS** : si vous parcourez un champ sur tous les éléments (par exemple tous les prix), une structure de tableaux (*Structure of Arrays*) charge des lignes utiles et laisse les champs inutilisés hors du cache. Si vous accédez à tous les champs d'un même objet, un tableau de structures (*Array of Structures*) est adapté. En pratique : séparez les champs **chauds** (utilisés souvent) des champs **froids** (métadonnées, historique), et stockez les objets chauds dans un tableau compact.

**Séparation chaud/froid** : dans un nœud d'ordre, les champs prix, quantité, côté, statut sont lus à chaque événement ; l'identifiant client, l'horodatage de création ou un pointeur de journal ne sont nécessaires qu'à l'audit ou sur incident. Placez ces derniers dans une structure annexe, pour que le chemin critique ne charge pas des lignes inutiles.

**Éviter les pointeurs** : chaque pointeur est un accès supplémentaire, souvent imprévisible, avec une dépendance de données. Un tableau contigu indexé par un entier compact bat souvent une liste chaînée ou un arbre de pointeurs en latence, même si l'insertion est moins efficace. Pour les files d'ordres à forte rotation, on utilise des pools/arènes et des indices plutôt que des allocations individuelles.

**Alignement** : aligner les buffers et les structures chaudes sur 64 octets évite qu'une ligne soit partagée ou qu'un accès traverse deux lignes. `alignas(64)` sur un tampon de ring buffer et sur les têtes de file, `posix_memalign`/`aligned_alloc` pour les allocations dynamiques. Attention : sur certains modèles, les gros buffers alignés sur des tailles particulières peuvent créer des conflits d'ensemble (cache aliasing) ; les préfetcheurs matériels et les benchmarks le révèlent.

**Ring buffers** : un anneau producteur-consommateur bien conçu place les indices `head` et `tail` sur des lignes séparées, utilise des capacités puissance de deux pour remplacer le modulo par un masque, et évite les branches inutiles. On y revient au Module 8.

### Prefetch : matériel et logiciel

Le **préfetcheur matériel** détecte des motifs d'accès (séquentiel, pas constant, flux) et charge les lignes à l'avance. Il est aveugle aux accès aléatoires et aux pointeurs : une liste chaînée ne sera pas préchargée. Pour ces cas, on peut utiliser un **prefetch logiciel** (`__builtin_prefetch(ptr, rw, locality)` ou `_mm_prefetch`) à distance calculée, ou mieux, restructurer les données pour rendre l'accès séquentiel.

```cpp
// Exemple : traiter un lot de N entrées en préchargeant quelques itérations à l'avance
for (size_t i = 0; i < n; ++i) {
    if (i + 8 < n) __builtin_prefetch(&items[i + 8], 0, 1);
    process(items[i]);
}
```

Un prefetch trop tôt fait évincer la ligne avant usage ; trop tard, il ne sert à rien. La bonne distance dépend de la latence mémoire et du débit de la boucle : mesurez avec `perf stat -e l1d_pend_miss.*,l2_lines_in.*` ou des variantes selon CPU. Un prefetch sur une adresse invalide ou non mappée est généralement sûr (il est ignoré) mais peut coûter du temps ; ne le faites pas sur des pointeurs non validés dans du code sensible.

### Écritures non temporelles et contournement du cache

Pour écrire de gros volumes qui ne seront pas relus de sitôt (journaux, buffers de log, copies de snapshots), les **stores non temporels** (`movntdq`, `_mm_stream_si128`, `_mm256_stream_si256`) évitent de polluer les caches et de déclencher des RFO pour chaque ligne. Attention : ils nécessitent un alignement, un acheminement mémoire approprié (`sfence` avant de rendre la donnée visible), et sont néfastes si la donnée est relue bientôt. En HFT, ils servent surtout aux journaux et aux copies hors chemin critique ; le hot path préfère garder ses données chaudes.

**CLFLUSH/CLWB** : vider explicitement une ligne peut être utile pour la persistance ou pour éviter des fuites, mais coûte cher et n'est pas un outil de performance pour le chemin critique.

## 3.4 Mesurer les caches avec `perf`

Les compteurs varient selon le CPU, mais les familles utiles sont :

```bash
perf stat -e cycles,instructions,branches,branch-misses,\
cache-references,cache-misses,L1-dcache-loads,L1-dcache-load-misses,\
LLC-loads,LLC-load-misses,dTLB-load-misses \
taskset -c 4 ./bench

perf c2c record -F 1000 -- taskset -c 4,6 ./bench
perf c2c report --stdio
```

`perf c2c` est l'outil de référence pour le **false sharing** : il détecte les accès concurrents à une même ligne (`HITM`, *Hit Modified*) et affiche les variables responsables. Il faut que le noyau et le CPU supportent les événements nécessaires, et que `perf_event_paranoid` soit réglé pour autoriser la mesure (en production, préférez une capability ou une politique de sécurité adaptée plutôt qu'un `-1` permanent).

Les ratios à interpréter :

- `cache-misses / cache-references` global donne une tendance, mais ne distingue pas L1/L2/L3.
- `L1-dcache-load-misses` et `LLC-load-misses` sont plus parlants pour un microbenchmark.
- `dTLB-load-misses` signale la pagination (Module 4).
- Un nombre élevé de `LLC-load-misses` sur un code qui ne lit que quelques Mo indique souvent un mauvais ordre d'accès ou un partage excessif.
- Corrélez toujours avec la latence observée : des cache misses peuvent être tolérables s'ils sont hors du chemin critique.

## 3.5 TP 2 — Cache, alignement et false sharing

**Objectif** : mesurer l'effet du false sharing et le corriger, puis nettoyer un microbenchmark contaminé par le compilateur.

**Étape 1 — Le benchmark naïf.** Deux threads incrémentent chacun un compteur situé dans la même ligne, sur deux cœurs physiques distincts (vérifiez `thread_siblings_list` ; par exemple CPU 4 et CPU 6 si 4 et 5 sont frères). Mesurez le temps total pour $10^7$ incrémentations par thread.

```cpp
#include <atomic>
#include <cstdint>
#include <thread>
#include <vector>
#include <chrono>
#include <cstdio>

struct Counters { std::atomic<uint64_t> a{0}, b{0}; }; // false sharing probable

int main() {
    Counters c;
    auto work = [](std::atomic<uint64_t>& x) {
        for (int i = 0; i < 10'000'000; ++i) x.fetch_add(1, std::memory_order_relaxed);
    };
    auto t0 = std::chrono::steady_clock::now();
    std::thread t1(work, std::ref(c.a));
    std::thread t2(work, std::ref(c.b));
    t1.join(); t2.join();
    auto t1n = std::chrono::duration<double>(std::chrono::steady_clock::now() - t0).count();
    printf("shared: %.3f s  a=%lu b=%lu\n", t1n, c.a.load(), c.b.load());
}
```

Épinglez chaque thread avec `pthread_setaffinity_np` (ou utilisez `taskset -c 4,6` pour le processus puis placez les threads dans le code) et refaites la mesure avec :

```cpp
struct alignas(64) Pad { std::atomic<uint64_t> v{0}; };
struct FixedCounters { Pad a, b; };
```

**Résultat attendu** : la version non alignée est souvent plusieurs fois plus lente, avec une variance élevée ; la version alignée est nettement plus rapide et stable. Le facteur exact dépend du CPU et de la charge. Utilisez `perf c2c` sur les deux versions et cherchez les lignes `HITM`.

**Étape 2 — Ne vous faites pas piéger par le compilateur.** Dans un benchmark de lecture, le compilateur peut supprimer une boucle dont le résultat n'est pas utilisé. Ajoutez un résultat imprimé ou un `asm volatile("" : : "r"(x) : "memory")` après la boucle, et vérifiez l'assembleur (`objdump -d` ou `perf annotate`) pour confirmer que le travail est réellement exécuté.

**Étape 3 — Localité.** Faites tourner le TP 1 avec un tableau de 64, 4 096, 65 536 et 4 000 000 d'éléments ; notez les latences par accès et les compteurs L1/LLC. Expliquez les paliers en fonction des tailles de L1, L2 et L3 de votre machine (`lscpu -C`).

**Étape 4 — Accès aléatoire.** Comparez un parcours séquentiel et un parcours aléatoire d'un tableau de 64 Mo (indices mélangés à l'avance). Mesurez les LLC misses et la latence par accès. Que se passe-t-il si vous ajoutez un `__builtin_prefetch` sur l'indice suivant du parcours aléatoire ? Pourquoi le prefetch matériel ne suffit-il pas ?

**Critères de réussite** : vous avez reproduit le false sharing, l'avez corrigé, constaté l'effet avec `perf`, et savez expliquer les paliers de cache et l'échec du prefetch matériel sur un parcours aléatoire.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Aucun effet du padding | Les compteurs ne sont pas sur la même ligne, ou les threads sur le même cœur/SMT | Vérifier `sizeof`, adresses (`&c.a`, `&c.b`), affinité réelle |
| `perf` refuse de mesurer | `perf_event_paranoid` trop restrictif | Utiliser `sudo` sur machine de test ou capability adaptée, ne pas assouplir en prod |
| Résultats très variables | Fréquence, IRQ, SMT, autres tâches | Isoler, fixer la fréquence, répéter et alterner |
| Code trop rapide | Boucle supprimée ou vectorisée différemment | Lire l'assembleur, utiliser le résultat, `asm volatile` |
| `perf c2c` vide | CPU/noyau sans support ou événements indisponibles | Vérifier `perf list`, utiliser un autre outil/compteur |

## 3.6 Vérifiez votre compréhension

1. Pourquoi deux variables différentes peuvent-elles provoquer des invalidations de cache ? Comment le détecter et le corriger ?
2. Qu'est-ce qu'un conflit d'ensemble et comment un pas de puissance de deux peut-il le provoquer ?
3. Pourquoi vaut-il mieux stocker des indices compacts que des pointeurs dans une structure parcourue sur le chemin critique ?
4. Quand un store non temporel est-il utile, et quels sont ses pièges ?
5. Pourquoi le prefetch matériel est-il inefficace sur une liste chaînée ? Que peut-on faire ?
6. Comment `perf c2c` met-il en évidence le false sharing, et pourquoi faut-il tout de même interpréter avec prudence ?

**Éléments de réponse**

1. Parce que le cache travaille par lignes de 64 octets : deux variables sur la même ligne sont invalidées mutuellement quand deux cœurs écrivent. On le détecte avec `perf c2c` (HITM) ou un microbenchmark, on corrige par `alignas(64)`, le padding ou la séparation des structures par cœur.
2. Une adresse est répartie entre ensemble, tag et offset ; deux adresses distantes d'un multiple de la taille du cache (ou d'un pas critiquement aligné) peuvent viser le même ensemble et s'évincer mutuellement malgré des voies libres ailleurs.
3. Chaque pointeur ajoute un accès dépendant et souvent imprévisible ; un indice compact dans un tableau contigu améliore la localité, permet le préchargement et réduit les lignes nécessaires.
4. Pour de gros volumes écrits une fois et non relus (journaux, copies), afin d'éviter de polluer les caches et les RFO ; pièges : alignement requis, `sfence` de visibilité, et forte dégradation si la donnée est relue rapidement.
5. Le préfetcheur matériel détecte des motifs réguliers ; une liste chaînée a des adresses dépendantes imprévisibles. On peut aplatir la structure en tableau contigu, utiliser un prefetch logiciel à distance, ou précharger par lots.
6. Il échantillonne les accès et repère les lignes modifiées partagées entre cœurs ; il faut vérifier que l'échantillonnage est suffisant, que les threads sont bien placés et que le coût observé est réellement dans le chemin critique.

> **À retenir**
> - **64 octets** est l'unité de travail du cache : alignez, séparez le chaud du froid, évitez le partage d'écriture.
> - **La localité et le parcours séquentiel** battent souvent les structures à pointeurs et les algorithmes asymptotiquement meilleurs.
> - Le **false sharing** se détecte avec `perf c2c` et se corrige par le padding/alignement ou par le découpage par cœur.
> - Prefetch et stores non temporels sont des outils **spécifiques**, à mesurer ; ils ne remplacent pas une bonne structure de données.

# Module 4 — TLB, pagination et huge pages

> **Objectifs**
>
> - Décrire la traduction d'adresse virtuelle → physique sur x86-64 : niveaux de tables, rôles de chaque niveau, rôle du TLB et du *page walker*.
> - Calculer et interpréter la portée du TLB (*TLB reach*) et les coûts d'un TLB miss.
> - Choisir entre pages de 4 Ko, 2 Mo (THP ou hugetlbfs) et 1 Go selon l'usage, mesurer leur effet.
> - Éviter les pièges : compaction/khugepaged, fragmentation, épuisement du pool, shootdowns TLB, fork/COW, politiques NUMA.
> - Diagnostiquer un coût de pagination avec `perf` et `smaps_rollup`.

**Durée** : 4 h · **Prérequis** : Modules 1-3 · **TP associé** : TP 3.

## 4.1 Pourquoi la pagination coûte

Chaque accès mémoire dans un programme utilise une **adresse virtuelle**. Le CPU doit la traduire en adresse physique (ou en adresse de machine physique) avant de lire le cache ou la DRAM. La traduction se fait grâce aux **tables de pages**, maintenues par le noyau, et accélérée par un cache matériel : le **TLB** (*Translation Lookaside Buffer*).

Sans TLB, chaque accès mémoire coûterait plusieurs accès mémoire supplémentaires pour lire les tables de pages : c'est prohibitif. Le TLB stocke les traductions récentes ; quand une traduction manque, le **page walker** matériel parcourt les niveaux de tables (4 ou 5 sur x86-64) jusqu'à la feuille, et remplit le TLB (sauf si la page est absente). Un *page walk* coûte typiquement **plusieurs dizaines de cycles si les tables sont en cache, plusieurs centaines si elles sont en DRAM**. Sur le chemin critique, un TLB miss peut coûter plus cher qu'un accès cache raté.

Les pages sont la granularité de gestion mémoire du noyau. La taille standard x86-64 est **4 Ko**. Une page de 4 Ko signifie que 64 lignes de cache y tiennent (64 × 64 octets). Une région de 1 Go représente **262 144 pages de 4 Ko** : le TLB, qui a de l'ordre de 1 500 à 2 000 entrées de second niveau, ne peut pas couvrir plus de quelques Mo à 8-16 Mo dans ce mode. D'où l'intérêt des pages géantes.

## 4.2 Les niveaux des tables de pages

Sur x86-64 à 4 niveaux (48 bits d'adresses virtuelles utiles), une adresse virtuelle est découpée en :

```text
[ bits 47..39 | bits 38..30 | bits 29..21 | bits 20..12 | bits 11..0 ]
     PGD/PML4      PUD          PMD          PTE          offset
       9 bits       9 bits       9 bits       9 bits       12 bits
```

- **PGD/PML4** : racine des tables de pages, pointée par le registre `CR3` du processus.
- **PUD** : niveau intermédiaire supérieur.
- **PMD** : niveau intermédiaire moyen. Une entrée PMD peut pointer vers une table de pages (PTE) ou décrire directement une **page géante de 2 Mo** (si le bit PS est actif).
- **PTE** : décrit une page de 4 Ko avec ses droits et son adresse physique.
- **Offset** : 12 bits pour 4 Ko.

Avec **5 niveaux** (LA57, bits 56..0), un niveau supplémentaire (PML5) est ajouté au-dessus de PML4. Les systèmes modernes peuvent l'activer ("la57") pour dépasser 128 To d'espace virtuel ; cela ajoute un niveau de parcours en cas de TLB miss. Vérifiez `lscpu | grep la57` et `/proc/cpuinfo` ; pour les applications HFT, l'espace virtuel est rarement le facteur limitant, mais le coût d'un page walk à 5 niveaux est un argument de plus pour éviter les TLB misses.

**Grandes pages** :

| Taille | Niveau de feuille | Couverture par entrée TLB (ordre de grandeur) | Usage typique |
|---|---|---|---|
| 4 Ko | PTE | 4 Ko | Mémoire générale, petites allocations, pages partagées, fichiers |
| 2 Mo | PMD | 2 Mo | Grosses structures, parseurs, buffers, tas, piles de threads |
| 1 Go | PUD | 1 Go | Très gros buffers, mémoire partagée massive, bases en mémoire |

**Portée du TLB** : si le TLB de second niveau a ~2 000 entrées, la portée est d'environ **8 Mo en pages de 4 Ko**, mais de &#8776; **4 Go en pages de 2 Mo** (2 000 × 2 Mo), et de plusieurs To en pages de 1 Go (les entrées pour 1 Go sont moins nombreuses, par exemple ~16-64 selon CPU, mais chaque entrée couvre 1 Go). Attention : ces valeurs sont des ordres de grandeur, les TLB L1/L2 et les entrées pour pages géantes varient fortement selon Intel/AMD et la génération. Mesurez sur votre CPU.

**Portée réelle** : mélanger L1 dTLB (64 entrées), STLB (entrées partagées) et grosses pages. Un mélange de données chaudes (4 Ko) et de gros buffers (2 Mo) donne des régimes différents qu'un simple calcul ne remplace pas.

## 4.3 TLB miss, page walk et shootdowns

**TLB miss** : le CPU tente de trouver la traduction dans les caches de tables de pages (paging-structure caches) puis lance le page walker. Coût observé selon la localité des tables :

- Tables de pages chaudes dans L1/L2 : dizaines de cycles.
- Tables en L3 : plusieurs dizaines à ~100 cycles.
- Tables en DRAM : centaines de cycles.

Le coût ne se limite pas à l'accès : sur un accès aléatoire en DRAM, un TLB miss ajoute un ou plusieurs accès mémoire **en série** avant l'accès aux données. C'est pour cela qu'un parcours aléatoire sur un gros tableau souffre à la fois des cache misses et des TLB misses ; les pages géantes suppriment le second étage.

**TLB shootdowns** : modifier une table de pages qui est utilisée par un autre cœur (par exemple `munmap`, `mprotect`, `mremap`, `madvise` qui change le placement, changement de protection) nécessite d'invalider les entrées TLB correspondantes sur tous les cœurs concernés. Le noyau envoie des **IPI** (*Inter-Processor Interrupts*) aux cœurs qui ont le mm actif, ce qui provoque des interruptions et de la latence sur ces cœurs. En HFT :

- Évitez les `munmap`/`mprotect`/`mremap` sur des régions utilisées par des cœurs isolés en cours de fonctionnement.
- Pré-mappez et pré-touchez les régions ; utilisez des pools persistants plutôt que des allocations libérées/réallouées.
- Attention aux allocations de tas qui appellent `mmap`/`munmap` (grandes tailles, changement de seuil) : un allocateur qui rend des pages au système peut déclencher des shootdowns.
- Pour un processus mono-thread ou quand le mm n'est pas partagé, les shootdowns sont moins fréquents ; le noyau utilise des optimisations (`lazy TLB`, `tlb_flush_pending`) mais ne comptez pas sur elles sur un serveur multi-threads.

**PCID** (*Process-Context Identifier*) permet de conserver les entrées TLB d'un processus lors d'un basculement de contexte au lieu de tout vider ; **INVPCID** permet des invalidations ciblées. C'est une des raisons pour lesquelles KPTI (isolation des tables noyau/utilisateur) coûte moins sur les CPU modernes. Vérifiez `grep -o pcid /proc/cpuinfo | head` et l'état des mitigations.

## 4.4 Pages géantes : THP, hugetlbfs, 1 Go

Linux propose deux familles :

1. **Transparent Huge Pages (THP)** : le noyau tente automatiquement de regrouper des pages de 4 Ko en pages de 2 Mo. Modes globaux :
   - `always` : allocation transparente ; khugepaged replie des régions existantes ; compaction possible.
   - `madvise` : seules les régions marquées `MADV_HUGEPAGE` (ou alignées et adaptées) sont éligibles.
   - `never` : désactivé.
   `/sys/kernel/mm/transparent_hugepage/enabled` et `defrag` (`always`, `madvise`, `defer`, `defer+madvise`, `never`). `khugepaged` est un thread de fond qui scanne et replie les pages ; il peut créer des pauses et de la compaction mémoire.
2. **Huge TLB / hugetlbfs** : pages géantes **réservées explicitement** dans un pool noyau (`vm.nr_hugepages`, `vm.nr_overcommit_hugepages`, `HugePages_Total/Free`) et mappées via `mmap(..., MAP_HUGETLB | MAP_HUGE_2MB ...)` ou hugetlbfs. Avantage : pas de compaction à la demande, pages préexistantes, placement NUMA contrôlable. Inconvénient : dimensionnement statique/overcommit, épuisement du pool, fragmentation, gestion plus manuelle.

**THP : pièges de latence.** Un `MADV_HUGEPAGE` au démarrage ne garantit pas que la page sera allouée en 2 Mo si la mémoire est fragmentée ou sous pression : le noyau peut tenter une **compaction** pour créer un bloc contigu, ce qui coûte du temps et peut bloquer. `khugepaged` peut promouvoir des pages plus tard et générer des pauses. `always` + `defrag=madvise` (mode courant) limite les risques mais réintroduit de la variabilité. Pour un système HFT, on préfère souvent :

- démarrer avec une **faible fragmentation** (pas de mémoire anormalement saturée) et dimensionner les pools ;
- réserver les pages géantes au boot (`nr_hugepages`), les pré-toucher et les mlocker ;
- éviter les cycles d'allocation/libération dans le hot path ;
- mesurer `compact_stall`, `thp_fault_alloc`, `thp_collapse_alloc` dans `/proc/vmstat`.

**Pages de 1 Go** (`MAP_HUGE_1GB`) : réservées via le pool (ou au boot), nécessitent un support CPU (`pdpe1gb` dans `/proc/cpuinfo`) et un noyau configuré (`CONFIG_HUGETLB_PAGE`), et une mémoire physiquement contiguë d'un Go. Elles éliminent quasi entièrement le TLB miss pour un très gros buffer, au prix d'une allocation grossière (1 Go minimum) et d'un pool à dimensionner. Utiles pour les buffers de market data en cache, pas pour de petits objets.

**Huge pages et NUMA** : les pages géantes doivent être allouées sur le bon nœud. Le pool global peut être réparti entre nœuds (`/sys/devices/system/node/node*/hugepages/`), et les politiques de mémoire (`mbind`, `set_mempolicy`, Module 5) s'appliquent à l'allocation. Vérifiez `numastat -m` pour la répartition des HugePages par nœud : une page géante sur le mauvais nœud coûte plus cher qu'une petite page locale.

**Fork, COW et mlock** : un fork du processus peut transformer des pages privées en copies sur écriture (COW), provoquer des défauts de page et dupliquer les mappings ; en HFT, on évite `fork` après le démarrage (y compris pour les workers/relais). `mlock`/`mlockall` empêchent le swap et le reclaim mais doivent être dimensionnés (`RLIMIT_MEMLOCK`, `systemd` `LimitMEMLOCK=infinity`). Les pages géantes THP peuvent se scinder en 4 Ko lors de modifications (`mprotect`, `munmap` partiel) et créer des TLB shootdowns.

**`MADV_COLLAPSE`** (Linux 6.1+) : demander explicitement le repliement d'une région en huge page à la place d'attendre `khugepaged`, avec un coût synchrone. Utile pour « chauffer » les huge pages au démarrage, pas sur le hot path.

**Files mappées et page cache** : un fichier mappé avec `mmap` est composé de pages de 4 Ko (ou de pages géantes via hugetlbfs) ; le page cache peut être expulsé sous pression, `mlock` les retient, `MAP_POPULATE` précharge. Voir Module 5.

## 4.5 Diagnostic et mesure

Outils et fichiers :

```bash
grep -E 'Huge|AnonHuge' /proc/meminfo
cat /sys/kernel/mm/transparent_hugepage/enabled
cat /sys/kernel/mm/transparent_hugepage/defrag
cat /proc/sys/vm/nr_hugepages
ls /sys/kernel/mm/hugepages/
grep -i huge /sys/devices/system/node/node*/meminfo
cat /proc/vmstat | grep -E 'thp_|compact|pgfault|pgmajfault'
cat /sys/kernel/mm/transparent_hugepage/khugepaged/pages_collapsed 2>/dev/null
cat /sys/kernel/debug/khugepaged/stats 2>/dev/null
```

Par processus :

```bash
grep -E 'Vm|Hugetlb|Rss|AnonHuge' /proc/$$/smaps_rollup
grep -i -A2 'AnonHugePages' /proc/$$/smaps_rollup
```

Compteurs `perf` (noms variables selon Intel/AMD) :

```bash
perf stat -e dTLB-loads,dTLB-load-misses,DTLB_LOAD_MISSES.WALK_PENDING,\
dtlb_load_misses.walk_completed,dtlb_load_misses.miss_causes_a_walk \
taskset -c 4 ./bench
perf list | grep -i -E 'tlb|walk|page' | head -40
```

Pour un test contrôlé, mesurez la latence d'un **parcours de pointeurs** sur des régions de taille croissante (par exemple 8 Mo, 64 Mo, 1 Go) en 4 Ko, 2 Mo THP et 2 Mo hugetlbfs/1 Go. Le nombre d'accès aléatoires se traduit directement en comparaison TLB/cache.

## 4.6 TP 3 — TLB : 4 Ko, 2 Mo et 1 Go

**Objectif** : mesurer l'effet des pages géantes sur un parcours aléatoire en mémoire, puis vérifier la répartition NUMA.

**Préparation** : vérifiez le support.

```bash
lscpu | grep -i -E 'la57|pdpe1gb'
grep -o -E 'pdpe1gb|pse|pcid' /proc/cpuinfo | sort -u
cat /proc/meminfo | grep -i huge
```

**Étape 1 — Parcours aléatoire.** Écrivez un programme qui alloue un tableau de $N$ entrées de 64 octets (pour que chaque accès touche une ligne distincte), crée une permutation aléatoire (cycle de permutation), puis effectue $K$ accès suivis dans cet ordre. Mesurez les cycles par accès avec `rdtscp`. Testez $N$ correspondant à environ 8 Mo, 64 Mo et 512 Mo.

```cpp
// Extrait : construction d'un cycle de permutation sur un buffer d'entrées de 64 octets
struct Entry { uint64_t next; uint64_t pad[7]; };
std::vector<Entry> mem(n);
std::vector<size_t> order(n);
std::iota(order.begin(), order.end(), 0);
std::shuffle(order.begin(), order.end(), rng);
for (size_t i = 0; i < n; ++i) mem[order[i]].next = order[(i + 1) % n];
// Boucle de mesure : suivre next pendant K itérations, empêcher l'optimisation
```

**Étape 2 — 4 Ko vs THP.** Ajoutez `madvise(ptr, size, MADV_HUGEPAGE)` (et vérifiez que THP est en `madvise` ou `always`), puis comparez les cycles par accès et les compteurs `dTLB-load-misses`. Vérifiez dans `/proc/<pid>/smaps_rollup` la part d'`AnonHugePages`.

**Étape 3 — Hugetlbfs explicite.** Réservez des pages 2 Mo :

```bash
# machine de test uniquement ; dimensionnez selon vos besoins
echo 512 | sudo tee /sys/kernel/mm/hugepages/hugepages-2048kB/nr_hugepages
grep -i huge /proc/meminfo
```

Adaptez le programme pour mapper avec `mmap(nullptr, size, PROT_READ|PROT_WRITE, MAP_PRIVATE|MAP_ANONYMOUS|MAP_HUGETLB|MAP_HUGE_2MB, -1, 0)`, puis `MAP_POPULATE` ou un toucher explicite avant la mesure. Vérifiez `HugetlbPages` dans `smaps_rollup` et comparez les cycles par accès.

**Étape 4 — NUMA.** Si la machine a plusieurs nœuds, lancez le programme avec `numactl --membind=0 --cpunodebind=0`, puis avec `--membind=1 --cpunodebind=0` (accès distant). Comparez latence et `numastat`. Regardez les pages géantes par nœud :

```bash
numactl -H
numastat -m
grep -H hugepages /sys/devices/system/node/node*/meminfo
```

**Résultat attendu** : à 4 Ko, la latence par accès augmente fortement avec la taille (TLB et cache), et les `dTLB-load-misses` explosent. En 2 Mo, la latence est plus basse et plus stable sur les grandes régions ; en 1 Go, pour les très gros buffers, la pagination disparaît pratiquement. En accès distant NUMA, ajoutez la pénalité inter-socket.

**Critères de réussite** : vous avez mesuré les trois tailles de pages, vérifié l'usage réel des huge pages (`smaps_rollup`, `/proc/meminfo`), observé les compteurs TLB et identifié le coût d'un accès distant.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Aucune huge page allouée | `nr_hugepages` à 0, fragmentation, pool épuisé | Réserver au boot, augmenter le pool, vérifier `HugePages_Free` et `nr_overcommit_hugepages` |
| THP non utilisé | Mode `never`, région non alignée, `MADV_HUGEPAGE` absent | Vérifier `enabled`, aligner, `madvise`, ou utiliser hugetlbfs |
| `mmap` hugetlb échoue (ENOMEM) | Pool vide, taille non multiple de 2 Mo, nœud sans pages | Vérifier le pool/overcommit, la taille, les pages par nœud |
| Pics de latence pendant la mesure | Compaction/khugepaged, IRQ, migration | Pré-toucher, `MADV_COLLAPSE` ou pool explicite, isoler (Module 6) |
| TLB non concluant | Trop petit ou trop grand buffer, accès séquentiel | Utiliser un parcours aléatoire, couvrir un nombre de pages >> TLB |
| Impossible d'augmenter `nr_hugepages` | Mémoire fragmentée | Réserver tôt au boot, défragmenter, redémarrer avec paramètre de boot |

## 4.7 Vérifiez votre compréhension

1. Pourquoi un TLB miss sur un gros parcours aléatoire coûte-t-il plus qu'un simple accès cache manqué ?
2. Qu'est-ce qu'un TLB shootdown et comment un HFT peut-il en provoquer involontairement ?
3. Quelle est la différence pratique entre THP et hugetlbfs en termes de latence et de prévisibilité ?
4. Pourquoi une page géante allouée sur le mauvais nœud NUMA peut-elle être contre-productive ?
5. Que fait `MADV_COLLAPSE` et pourquoi ne faut-il pas l'appeler sur le chemin critique ?
6. Comment vérifier qu'une région utilise réellement des pages géantes ?

**Éléments de réponse**

1. Parce qu'avant de charger la donnée, le CPU doit parcourir les niveaux de tables de pages pour retrouver la traduction ; si les tables ne sont pas en cache, ces accès s'ajoutent en série au chargement de la donnée.
2. Une invalidation de traduction sur tous les cœurs (IPI) déclenchée par une modification de tables de pages (`munmap`, `mprotect`, `mremap`, changement de mapping) ; elle peut venir d'allocations/libérations, de forks, de protections modifiées ou d'appels `madvise`/`mprotect` dans le hot path.
3. THP est automatique/transparent mais peut dépendre de la compaction, de khugepaged et de la fragmentation, ce qui crée de la variabilité ; hugetlbfs utilise un pool pré-réservé, plus déterministe mais à dimensionner et à gérer (épuisement, NUMA, overcommit).
4. Parce que la page géante ne réduit pas la latence NUMA : un accès distant sur une page de 2 Mo reste distant, avec en plus une granularité de migration/allocation grossière et un risque de monopoliser de la mémoire distante.
5. Il demande au noyau de replier immédiatement une région en huge page, ce qui peut coûter cher (copie, compaction) ; à faire au démarrage ou hors chemin critique.
6. En lisant `smaps_rollup` (`AnonHugePages`, `HugetlbPages`), `/proc/meminfo`, les compteurs `perf` de TLB/page walks et les statistiques `vmstat` (`thp_*`).

> **À retenir**
> - Le TLB est un cache de traductions ; sa portée en 4 Ko est petite (quelques Mo), d'où l'intérêt des **pages de 2 Mo et 1 Go**.
> - Un **TLB miss** ajoute un page walk en série, potentiellement des centaines de cycles ; un **shootdown** ajoute des IPI sur d'autres cœurs.
> - **Pré-réservez, pré-touchez, mlockez** ; évitez les changements de mapping et les cycles allocation/libération sur le hot path.
> - **Mesurez** avec `perf` et `smaps_rollup` : le nom des compteurs et les tailles de TLB varient selon le CPU.

# Module 5 — NUMA, allocation et politiques mémoire

> **Objectifs**
>
> - Lire une topologie NUMA et comprendre les coûts de latence/bande passante entre nœuds.
> - Maîtriser le first-touch et les politiques mémoire Linux (`mbind`, `set_mempolicy`, `MPOL_*`, cpusets).
> - Choisir et configurer un allocateur adapté au hot path, avec pools, arènes et huge pages par nœud.
> - Verrouiller la mémoire (`mlock`, `mlockall`) sans se rendre vulnérable à l'OOM ou à la fragmentation.
> - Mesurer le placement réel avec `numastat`, `numa_maps`, `mbind` et les compteurs `perf` NUMA.
> - Réaliser le TP 4 : first-touch, politiques mémoire et accès distant.

**Durée** : 4 h · **Prérequis** : Modules 3-4 · **TP associé** : TP 4.

## 5.1 Pourquoi NUMA change la latence

Sur un serveur multi-sockets (ou avec *sub-NUMA clustering*), chaque socket a son propre contrôleur mémoire et ses propres barrettes. Un cœur accède :

- à la **mémoire locale** (même nœud NUMA) via son contrôleur local : latence et bande passante maximales ;
- à la **mémoire distante** (autre nœud) via l'interconnexion inter-sockets : latence souvent multipliée par 1,5 à 2, bande passante réduite et partagée.

```bash
numactl -H
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
```

Exemple de sortie (indicative) :

```text
available: 2 nodes (0-1)
node 0 cpus: 0 1 2 ...
node 0 size: 515000 MB
node 0 free: 12000 MB
node distances:
node   0   1
  0:  10  21
  1:  21  10
```

Les distances sont relatives (10 = local, 21 = distant environ 2×). La **bande passante** distante n'est pas seulement plus faible : elle est partagée entre les cœurs et les flux. Une application qui consomme beaucoup de bande passante sur un nœud distant peut saturer le lien et créer des pointes de latence pour tous les threads.

**Topologies modernes** : AMD EPYC expose souvent 8, 12 ou 16 canaux mémoire répartis en plusieurs NUMA nodes (NPS1, NPS4, etc.) et des CCD avec leur propre L3 ; Intel Xeon peut exposer 2 nœuds par socket ou des modes SNC (Sub-NUMA Clustering) qui découpent le socket en plusieurs nœuds pour rapprocher cœurs et mémoire. `lstopo` et le BIOS déterminent la topologie réelle ; un réglage NPS/SNC change radicalement les distances. En HFT, on choisit généralement un mode qui aligne les cœurs, la LLC et la mémoire utilisée par le chemin critique (par exemple NPS4 sur EPYC pour plus de localité, au prix d'une gestion NUMA plus fine).

**Règle d'or** : un thread critique, ses buffers, ses piles, ses files réseau et ses interruptions doivent être sur le **même nœud NUMA**. Le code, les données froides et la télémétrie peuvent être ailleurs.

## 5.2 First-touch : le pare-feu de l'allocation

Linux applique une politique mémoire **par processus/thread** et alloue les pages physiques **au premier toucher** (*first-touch*), sur le nœud du CPU qui exécute l'écriture. Une allocation `malloc` ou `mmap` ne réserve souvent que l'espace virtuel : aucune page physique n'est choisie avant le premier accès.

Conséquence : si votre thread principal (sur le nœud 0) alloue et initialise tous les buffers avant de créer les threads de travail (sur le nœud 1), les buffers seront sur le nœud 0 et les threads du nœud 1 feront des accès distants. Inversement, si une fonction d'initialisation tourne sur le nœud 1 par hasard, les buffers peuvent être placés là où vous ne le voulez pas.

Bonnes pratiques :

1. **Créer/pinner les threads avant d'allouer et de toucher** les buffers qui leur sont destinés ; chaque thread alloue et initialise ses buffers locaux.
2. **Toucher explicitement** chaque page (écrire un octet par page, ou utiliser `MAP_POPULATE`/`MAP_HUGETLB` + pré-toucher) pour matérialiser l'allocation avant la phase critique.
3. **Vérifier** avec `numastat -p <pid>`, `/proc/<pid>/numa_maps`, `move_pages` ou `numastat -m`.
4. **Éviter les allocations paresseuses sur le hot path** : un premier accès à une page non touchée provoque un défaut de page (Module 4), voire une compaction ou une migration.

`MAP_POPULATE` pré-fault les pages au `mmap` en suivant la politique mémoire du processus ; pour les pages anonymes, cela évite des défauts ultérieurs mais peut bloquer à l'appel si la mémoire est sous pression. Pour les mappings de fichiers, `MAP_POPULATE` lit le fichier ; `mlock` empêche l'expulsion ultérieure.

## 5.3 Les politiques mémoire Linux

Un processus a une politique mémoire par défaut (`set_mempolicy`) et peut appliquer une politique à une région (`mbind`).

| Politique | Signification | Usage HFT |
|---|---|---|
| `MPOL_DEFAULT` | Politique locale/nœud du CPU, ou politique d'un bloc mémoire parent | Comportement par défaut ; dépend du first-touch |
| `MPOL_LOCAL` | Allouer sur le nœud du CPU courant | Buffer local au thread |
| `MPOL_BIND` | Allouer uniquement sur une liste de nœuds ; si impossible, échouer | Épingler un buffer sur un nœud précis |
| `MPOL_PREFERRED` | Préférer un nœud, basculer ailleurs si indisponible | Souplesse avec préférence locale |
| `MPOL_INTERLEAVE` | Répartir les pages entre les nœuds en tourniquet | Bande passante agrégée, mais latence variable ; rarement pour le hot path |
| `MPOL_WEIGHTED_INTERLEAVE` | Interleave pondéré (noyaux récents) | Cas spécifiques de bande passante |

Exemples :

```c
#include <numaif.h>
#include <numa.h>

// Placer une région sur le nœud 0 avant de la toucher
unsigned long nodemask = 1UL << 0;
if (mbind(ptr, len, MPOL_BIND, &nodemask, sizeof(nodemask) * 8, MPOL_MF_STRICT | MPOL_MF_MOVE) != 0)
    perror("mbind");

// Politique par défaut du thread : nœud 0 uniquement
if (set_mempolicy(MPOL_BIND, &nodemask, sizeof(nodemask) * 8) != 0)
    perror("set_mempolicy");
```

`MPOL_MF_STRICT` fait échouer ou signale si des pages ne peuvent pas respecter la politique ; `MPOL_MF_MOVE` déplace les pages existantes (coûteux, et déconseillé sur le hot path). Sans `MPOL_MF_MOVE`, `mbind` sur des pages déjà touchées peut ne pas déplacer ou appliquer immédiatement la politique (selon noyau et options) ; appliquez la politique **avant** le first-touch.

En ligne de commande :

```bash
numactl --cpunodebind=0 --membind=0 ./app
numactl --cpunodebind=0 --preferred=0 ./app
numactl --interleave=all ./app
```

**cpuset et cgroup** : un cgroup cpuset restreint à la fois les CPU (`cpuset.cpus`) et les nœuds mémoire (`cpuset.mems`). C'est la manière propre d'isoler un service dans une partition NUMA ; le processus ne peut pas allouer sur un nœud hors de son `mems` (il peut échouer ou être contraint). En combinaison avec `MemoryMax`/`MemoryHigh`, cela donne une isolation forte.

**`numa_balancing`** : le noyau peut détecter des accès mémoire distants et migrer automatiquement des pages (et des tâches) pour améliorer la localité. C'est utile pour des charges générales, mais pour un système HFT, les migrations, les promotions/démotions de pages et les `numa_migrate` créent de la variabilité et des TLB shootdowns. On le désactive généralement (`numa_balancing=disable` ou `kernel.numa_balancing=0`) et on gère le placement explicitement. Vérifiez `cat /proc/sys/kernel/numa_balancing` et les compteurs `numa_pte_updates`, `numa_hint_faults` dans `/proc/vmstat`.

**`get_mempolicy` et `move_pages`** : `get_mempolicy` permet de lire la politique d'une plage ou d'une adresse ; `move_pages` déplace des pages vers des nœuds (réservé au diagnostic/démarrage, pas au hot path). L'outil `migratepages`/`migrate_pages` existe aussi.

## 5.4 Allocateurs et pools

Dans le hot path, **la meilleure allocation est celle qui n'a pas lieu**. Les allocations dynamiques apportent : verrous ou magasins par thread, recherche de blocs, fragmentation, défauts de page, appels `mmap`/`munmap` (TLB shootdowns), et parfois du travail en arrière-plan. Même les allocateurs modernes (jemalloc, tcmalloc, mimalloc, rpmalloc) sont excellents mais restent plus lents qu'un accès à un pool local.

**Stratégies** :

1. **Pré-allouer** toutes les structures pendant l'initialisation, avant l'entrée en phase de trading.
2. **Pools par cœur** : chaque thread possède un pool d'objets libres, sans verrou, idéalement sur sa propre mémoire NUMA. Les tailles sont fixes ou en classes.
3. **Arènes / slab** : pour des objets de même taille, une liste libre locale (par exemple un `std::vector` de blocs libres) suffit ; pour des tailles variées, des classes de tailles ou un bump allocator par phase.
4. **Réutiliser** : ring buffers, tableaux de messages, objets d'ordre/carnet recyclés ; éviter `new/delete`, `malloc/free`, `std::string`, `std::vector` qui s'agrandit, `shared_ptr` (comptage atomique partagé) sur le hot path.
5. **Huge pages pour les gros buffers** : pools heap alignés, mappés avec `MAP_HUGETLB` ou THP `MADV_HUGEPAGE` + pré-touch, sur le bon nœud.
6. **Allocateurs alternatifs** : jemalloc (`MALLOC_CONF`, arènes, profils), tcmalloc, mimalloc, rpmalloc. Ils ne remplacent pas un pool par cœur dans le hot path, mais améliorent la fragmentation et la contention des allocations de contrôle. Mesurez `malloc`/`free` avec `perf` et vérifiez que la taille de votre charge ne déclenche pas de `mmap`/`munmap` fréquents.

**Danger des destructeurs et des bibliothèques** : `std::string` peut allouer sur une opération inattendue (SSO dépassé), `std::map` alloue un nœud par insertion, `std::function` peut allouer, les exceptions déroulent la pile, les mutex de bibliothèque peuvent bloquer. Auditez le hot path avec `ltrace`/`perf` ou des wrappers d'allocation personnalisés en debug.

**`mlock` et `mlockall`** : sans verrouillage, les pages peuvent être échangées (swap) ou récupérées sous pression mémoire (pages anonymes -> swap, pages de fichier -> page cache). Pour un HFT :

```c
mlockall(MCL_CURRENT | MCL_FUTURE);
// ou mlock(ptr, len) après pré-touch
```

Vérifiez `ulimit -l` (`RLIMIT_MEMLOCK`) et, avec systemd, `LimitMEMLOCK=infinity`. Attention : `mlockall(MCL_FUTURE)` peut faire échouer les allocations futures si la limite est dépassée ; dimensionnez la mémoire et surveillez. `mlock` ne garantit pas le placement NUMA ; il empêche l'expulsion et le swap. `mlock2` avec `MLOCK_ONFAULT` verrouille paresseusement, ce qui évite un blocage d'initialisation mais laisse des défauts de page au premier accès — souvent inacceptable sur le hot path.

**Swap et overcommit** : pour un serveur HFT, désactivez le swap ou réduisez-le au minimum (`swapoff -a`, `vm.swappiness` faible) et dimensionnez la mémoire avec une marge. `vm.overcommit_memory=1` peut masquer une sursouscription ; `=2` (mode strict) peut faire échouer des allocations volumineuses. Le choix dépend de votre plateforme ; documentez-le et surveillez `CommitLimit`/`Committed_AS`. Les pages `mlock`ées comptent dans le verrouillage et ne doivent pas être laissées sans limite.

**OOM killer** : si la mémoire est épuisée, le noyau choisit un processus (ou un cgroup avec `memory.oom.group`) et le tue. Un processus HFT tué au pire moment est un risque majeur. Stratégies : pools dimensionnés, marges, limites cgroup, `oom_score_adj` (-1000 pour les processus critiques ? attention aux effets de bord et aux OOM cgroup), surveillance PSI, redémarrage contrôlé, et tests de charge mémoire.

## 5.5 Fichiers, `mmap` et page cache

Deux façons de lire un fichier : `read()` (copie dans un buffer utilisateur) ou `mmap()` (projette le page cache dans l'espace virtuel). En HFT :

- **`read`** : simple, le page cache est déjà là si le fichier a été lu récemment ; le coût est la copie. `posix_fadvise(POSIX_FADV_WILLNEED)` et `POSIX_FADV_DONTNEED` peuvent aider.
- **`mmap`** : pas de copie, mais des défauts de page mineurs au premier accès et des TLB misses ; les pages peuvent être récupérées sous pression (page cache) et rechargées (majeur si stockage lent). `MAP_POPULATE` pré-charge ; `mlock` verrouille ; `madvise(MADV_WILLNEED)` donne un indice de prélecture.

Pour des fichiers critiques (paramètres, carnets de référence, tables), préchargez, tactilez et `mlock`ez pendant l'initialisation. Évitez d'`mmap`er de gros fichiers de log dans le hot path ; le page cache peut être évincé. `O_DIRECT` évite le page cache mais impose des I/O synchrones et des alignements ; rarement utile pour la latence CPU, utile pour certains accès stockage. Les journaux et logs doivent être écrits hors du chemin critique, sur un cœur et un appareil dédiés, avec des buffers pré-alloués.

## 5.6 TP 4 — NUMA, first-touch et politiques mémoire

**Objectif** : reproduire un problème de first-touch, le corriger avec une politique mémoire, et mesurer l'effet des accès distants.

**Prérequis** : machine avec au moins deux nœuds NUMA (ou accepter la variante mono-nœud pour les politiques sans accès distant).

**Étape 1 — Topologie.** Relevez les nœuds, les distances et les CPU.

```bash
numactl -H
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
```

**Étape 2 — First-touch naïf.** Écrivez un programme qui alloue un tableau de 256 Mo et l'initialise entièrement depuis le thread principal épinglé sur le nœud 0, puis lance un thread travailleur épinglé sur le nœud 1 qui lit le tableau. Mesurez la latence moyenne et p99 avec `perf stat` (LLC/DRAM) et un compteur de temps simple.

```bash
taskset -c <cpu_n0> ./first_touch --allocate-on=0 --work-on=1
numastat -p $!
```

**Étape 3 — Correction par first-touch local.** Faites l'inverse : chaque thread alloue et initialise son propre buffer. Vérifiez `numastat -p` : la mémoire du thread 1 doit être sur le nœud 1. Comparez latence et compteurs.

**Étape 4 — Politique explicite.** Écrivez une variante avec `mbind(ptr, len, MPOL_BIND, mask_n0, ...)` avant le toucher, et une variante `MPOL_BIND` sur le nœud 0 alors que le thread tourne sur le nœud 1 (accès distant forcé). Mesurez les deux. Que se passe-t-il si `MPOL_BIND` pointe vers un nœud sans mémoire disponible ou avec `MPOL_MF_STRICT` ?

**Étape 5 — Huge pages et NUMA.** Réservez des pages 2 Mo sur chaque nœud (`/sys/devices/system/node/node*/hugepages/hugepages-2048kB/nr_hugepages`), mappez sur le nœud local et mesurez. Vérifiez `numastat -m` et `smaps_rollup`. Testez `numa_balancing` activé/désactivé si votre machine le permet (redémarrage ou sysctl), et observez les compteurs `numa_*` dans `/proc/vmstat`.

**Résultat attendu** : un accès distant est plus lent et moins prévisible ; le first-touch local ou un `mbind` bien placé rétablit la latence ; les politiques strictes peuvent échouer si le nœud cible est plein, ce qui est préférable à une allocation silencieuse sur le mauvais nœud dans un système HFT.

**Critères de réussite** : vous avez identifié le placement des pages avant/après correction, mesuré le surcoût distant, et savez choisir entre first-touch, `mbind`, `MPOL_BIND`, `MPOL_PREFERRED` et `cpuset`.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Mémoire toujours sur le nœud 0 | Thread d'allocation sur nœud 0, first-touch | Allouer/toucher depuis le thread cible, `mbind` avant le toucher |
| `mbind` sans effet | Pages déjà touchées, options absentes | Appliquer avant le first-touch ou ajouter `MPOL_MF_MOVE` (coûteux) |
| `ENOMEM` ou `EFAULT` sur `mbind` | Nœud hors cpuset, politique impossible, `MPOL_MF_STRICT` | Vérifier `numactl -H`, `cpuset.mems`, assouplir ou changer de nœud |
| Pages géantes inégalement réparties | Pool global, allocation sur un seul nœud | Réserver les pages par nœud, mapper et toucher sur le nœud cible |
| Latence instable malgré placement | `numa_balancing` actif, IRQ distantes, migrations | Désactiver `numa_balancing`, vérifier IRQ/affinité, isoler les cœurs |
| `mlockall` échoue | `RLIMIT_MEMLOCK` trop bas | Augmenter la limite via systemd/limits, dimensionner la mémoire verrouillée |

## 5.7 Vérifiez votre compréhension

1. Pourquoi une allocation `malloc` n'a-t-elle pas de nœud NUMA avant le premier accès ? Comment le garantir ?
2. Quelle est la différence entre `MPOL_BIND` et `MPOL_PREFERRED` en cas de mémoire insuffisante ?
3. Pourquoi `numa_balancing` peut-il dégrader un système HFT ?
4. Pourquoi `mlock` ne remplace-t-il pas une politique NUMA ?
5. Pourquoi `MLOCK_ONFAULT` est-il risqué pour un hot path ?
6. Pourquoi les pages géantes doivent-elles être réservées/réparties par nœud ?

**Éléments de réponse**

1. Parce que Linux alloue les pages physiques au premier toucher, sur le nœud du CPU qui écrit ; pour garantir un placement, allouer/toucher depuis le thread du nœud cible ou appliquer `mbind`/`set_mempolicy` avant le first-touch.
2. `MPOL_BIND` restreint l'allocation aux nœuds listés et peut échouer si elles sont indisponibles ; `MPOL_PREFERRED` se rabat sur un autre nœud si le nœud préféré est plein, au prix d'une localité non garantie.
3. Parce qu'il migre pages et threads en réaction à des défauts distants, ce qui introduit des TLB shootdowns, des migrations et de la variabilité au moment où la latence doit être déterministe.
4. Parce que `mlock` empêche le swap/l'expulsion mais ne choisit pas le nœud physique des pages ; un buffer verrouillé peut rester sur un nœud distant.
5. Parce que `MLOCK_ONFAULT` laisse les pages non résidentes jusqu'au premier accès sur le chemin critique, ce qui provoque des défauts de page et des latences imprévisibles.
6. Parce que le pool est global par défaut et que les pages peuvent être allouées sur un nœud différent de celui où tourne le thread ; il faut répartir le pool par nœud et mapper/toucher localement.

> **À retenir**
> - **First-touch** détermine le placement réel : allouez et touchez là où le thread travaille.
> - `MPOL_BIND` garantit la localité (ou échoue), `MPOL_PREFERRED` tolère le repli, `MPOL_INTERLEAVE` privilégie la bande passante au détriment de la latence.
> - **Pré-allouez, pré-touchez, mlockez, pool par cœur** ; pas d'allocation dynamique dans le hot path.
> - **Désactivez `numa_balancing`** pour la latence et vérifiez le placement avec `numastat`/`numa_maps`.

# Module 6 — Ordonnancement, isolation et interruptions

> **Objectifs**
>
> - Comprendre le cycle de vie d'un thread Linux : états, réveil, migration, préemption, steal time.
> - Choisir un modèle d'exécution déterministe : thread épinglé, boucle de polling, ordonnanceur temps réel ou `SCHED_DEADLINE`.
> - Isoler des cœurs avec `isolcpus`, `nohz_full`, `rcu_nocbs`, `TUNED` et vérifier l'absence de bruit.
> - Router les interruptions (IRQ, timers) et configurer un noyau/BIOS adapté à la latence.
> - Mesurer et diagnostiquer les perturbations : `ftrace`, `trace-cmd`, `cyclictest`, `/proc/interrupts`, `softirqs`.
> - Réaliser le TP 5 : isoler un cœur et mesurer le bruit résiduel.

**Durée** : 5 h · **Prérequis** : Modules 2-5 · **TP associé** : TP 5.

## 6.1 Ce qui peut interrompre votre thread

Un thread en espace utilisateur croit souvent qu'il s'exécute en continu. En réalité, sur un cœur donné, il subit :

- des **interruptions matérielles** (IRQ) : réseau, stockage, timers, IPI (inter-processor interrupts), NMI ;
- des **softirqs** et tasklets : traitement différé du réseau, block, RCU, timers ;
- des **réveils d'autres threads** : le scheduler peut préempter votre thread pour exécuter une autre tâche, ou le migrer ;
- des **événements noyau** : `ksoftirqd`, `rcu_*`, `khugepaged`, `kcompactd`, `kworker`, migration, watchdog ;
- des **micro-événements** : SMI (System Management Interrupt), mises à jour microcode, gestion thermique, C-states, turbo ;
- des **défauts** : TLB shootdowns, page faults, allocations ;
- la **virtualisation** : steal time, co-tenants, hyperviseur.

Chacun de ces événements ajoute des cycles et de la variance. Le but d'un système HFT n'est pas seulement d'avoir une latence moyenne basse, mais de **borner la queue** (p99.9/p99.99) et de comprendre les pics.

## 6.2 Ordonnancement Linux en bref

Linux utilise **CFS/EEVDF** pour les tâches normales (`SCHED_OTHER`), un ordonnanceur équitable qui vise la répartition du CPU. Il existe des classes temps réel POSIX (`SCHED_FIFO`, `SCHED_RR`) et `SCHED_DEADLINE` (budget de temps d'exécution par période). Points clés :

- **Priorités** : `nice` (-20..19) pour `SCHED_OTHER` ; priorités 1..99 pour `SCHED_FIFO`/`SCHED_RR`, 1..99 aussi pour `SCHED_DEADLINE` (avec `sched_runtime`/`sched_deadline`/`sched_period`).
- **Préemption** : un thread `SCHED_FIFO` de priorité plus haute préempte les tâches normales. Un `SCHED_FIFO` peut affamer le système s'il ne dort jamais ; un thread `SCHED_FIFO` qui appelle `sched_yield` ne cède qu'à une priorité égale ou supérieure.
- **Migration** : le scheduler peut déplacer un thread sur un autre cœur pour équilibrer la charge, sauf si son affinité le restreint.
- **Wake-up latency** : un thread qui dort est réveillé par une IRQ ou un timer ; le réveil peut être placé sur un autre CPU, avec un coût de migration et de cache. Un thread qui **poll** (busy-wait) élimine le coût de réveil mais consomme un cœur.
- **Tick** : le timer tick (`CONFIG_NO_HZ_IDLE`/`FULL`) génère des interruptions périodiques ; `nohz_full` les supprime sur les cœurs isolés dédiés à un seul thread.
- **RCU** : les callbacks RCU et `rcuog`/`rcuc` peuvent s'exécuter sur les cœurs ; `rcu_nocbs` et `rcu_nocb_poll` déportent les callbacks. `rcu_normal_after_boot` réduit les synchronisations coûteuses après le démarrage ; un noyau `CONFIG_PREEMPT_RT` (PREEMPT_RT) ou `PREEMPT_DYNAMIC` influence la préemption et le déterminisme.

**Modèles HFT typiques** :

1. **Busy-poll thread épinglé** en `SCHED_FIFO` (souvent priorité ~50-80) sur un cœur isolé, qui poll la NIC ou une file sans dormir. Il ne reçoit pas le tick avec `nohz_full` ; aucune autre tâche ne doit tourner sur ce cœur. C'est le plus déterministe mais coûte un cœur par thread et brûle de l'énergie.
2. **Réveil par IRQ** : le thread dort et est réveillé par l'arrivée d'un paquet. Latence de réveil plus élevée et variable ; acceptable pour certains usages, pas pour le tick-to-trade le plus critique.
3. **Thread temps réel + `SCHED_DEADLINE`** : utile pour des tâches périodiques avec budget ; à réserver aux cas où une analyse de WCET existe. Attention : `SCHED_DEADLINE` n'est pas un « temps réel dur » au sens d'un microcontrôleur ; le noyau Linux standard n'offre pas de garanties de latence d'interruption absolues.
4. **Hybride** : I/O et logique non critique sur des cœurs partagés, chemin critique sur cœurs isolés ; transmission de données par anneaux sans verrou.

**Règles pratiques** :

- Un cœur isolé = un thread critique. Ne pas y mettre deux threads qui se disputent le CPU.
- Éviter les appels bloquants, les verrous, les allocations, les `print` et les exceptions sur le cœur critique.
- Pour un thread `SCHED_FIFO` qui poll, prévoir un mécanisme de sortie sûr (watchdog externe, signal de terminaison) : un blocage dans une boucle temps réel peut geler un cœur.
- `SCHED_FIFO` sans `mlock` : un défaut de page ou un swap peut bloquer le thread temps réel.

## 6.3 Isolation : `isolcpus`, `nohz_full`, `rcu_nocbs`

L'isolation se configure typiquement via les paramètres de ligne de commande du noyau (GRUB) et, à chaud, via affinité/cgroups.

- **`isolcpus=2-7`** : retire les CPU listés de l'ordonnanceur général ; les tâches normales ne sont pas placées dessus automatiquement. Vous devez explicitement épingler les threads critiques avec `taskset`/`sched_setaffinity`. Les IRQ ne sont pas automatiquement déplacées ! `isolcpus` seul n'isole ni les IRQ, ni les timers, ni certains kthreads.
- **`nohz_full=2-7`** : sur ces CPU, le tick est arrêté quand un seul thread exécutable tourne (adaptatif), réduisant les interruptions de timer. Nécessite souvent `rcu_nocbs` et une configuration cohérente ; sur certains noyaux, le tick reste actif à cause de tâches périodiques ou de charges mixtes.
- **`rcu_nocbs=2-7`** : déplace les callbacks RCU hors des cœurs listés vers des `rcuop`/`rcuoc` kthreads. Pour un cœur `nohz_full`, les callbacks doivent être déportés pour éviter des réveils.
- **`nohz_full` et `isolcpus` peuvent être synchronisés** : depuis Linux 5.x, `nohz_full` implique une forme d'isolation pour les CPU listés (le noyau exclut les CPU `nohz_full` de l'ordonnanceur général), mais vérifiez la documentation de votre noyau et votre configuration. `isolcpus=domain,managed_irq,...` permet des réglages plus fins (garder les IRQ gérées hors des CPU isolés) ; les noms exacts varient selon la version du noyau.
- **`irqaffinity=0-1`** : oriente les IRQ par défaut et les kthreads non affinités vers les cœurs non isolés.
- **`default_boot_cpu`/`skew_tick`** : rarement nécessaires, à documenter si utilisés.
- **`intel_idle.max_cstate`/`processor.max_cstate`** et C-states : désactiver les C-states profonds (C6) sur les cœurs critiques évite le temps de réveil après un blocage ; en busy-poll, le cœur reste actif (C0/C1). Attention à la consommation et à la chaleur.
- **`intel_pstate=disable`** ou governor `performance` : fréquence stable, pas de rampe. Voir Module 7.

Exemple de configuration (à adapter, ne pas copier aveuglément en production) :

```text
GRUB_CMDLINE_LINUX="... isolcpus=2-7 nohz_full=2-7 rcu_nocbs=2-7 irqaffinity=0-1 \
  processor.max_cstate=1 intel_idle.max_cstate=1 intel_pstate=disable"
```

Vérifiez ensuite :

```bash
cat /proc/cmdline
cat /sys/devices/system/cpu/isolated
cat /sys/devices/system/cpu/nohz_full
ps -eo pid,psr,cls,rtprio,comm | grep -E 'rcu|migration|watchdog'
```

**`TUNED` et `tuned-adm`** : Ubuntu/RHEL disposent de profils (`latency-performance`, `realtime`, `network-latency`) qui ajustent governor, THP, `vm.swappiness`, `sched_*`, IRQ, C-states. Ils offrent une base, mais un profil générique ne remplace pas une configuration testée pour votre NIC/CPU/BIOS. Inspectez ce que fait le profil (`tuned-adm profile_info`, fichiers `/usr/lib/tuned/...`) et mesurez.

**Cgroups** : `cpuset.cpus`/`cpuset.mems` réservent des cœurs/nœuds à un service ; `cpu.max` limite la bande passante CPU. Pour du temps réel, `cpuset` et affinité sont plus importants que `cpu.weight` (CFS). Un `SCHED_FIFO` dans un cgroup avec `cpu.max` peut être throttlé, ce qui est indésirable : ne limitez pas le cgroup critique en CPU.

**Watchdogs et NMI** : `nmi_watchdog=0` (ou désactivation via sysctl si supportée) supprime les NMI périodiques de surveillance, au prix de la perte de détection de certains blocages ; `hung_task` et `watchdog` peuvent être réglés, mais ne désactivez pas toute surveillance sur un système de production sans plan de reprise.

## 6.4 Interruptions réseau et routage IRQ

Pour qu'une NIC réveille ou alimente un thread sur le cœur isolé, plusieurs options :

- **Polling pur** (`io_uring` avec `IORING_SETUP_SQPOLL`, `SO_BUSY_POLL`, `AF_XDP` en mode zéro-copie et polling) : le thread lit les complétions sans IRQ. `SO_BUSY_POLL` demande à la pile réseau de poller la NIC pendant un temps donné après un paquet ; il faut régler `sysctl net.core.busy_poll` et `busy_read`, et que le pilote supporte `ndo_busy_poll`. Coût CPU, gain de latence.
- **IRQ dédiée + thread RT** : l'IRQ de la NIC arrive sur un cœur (souvent différent), le noyau traite et réveille le thread. Latence de réveil plus élevée, mais le cœur critique n'est pas dérangé par l'IRQ si l'affinité est bien choisie.
- **RPS/RFS/XPS** : répartition des flux/réceptions réseau sur les CPU. Pour un flux critique unique, on peut forcer la réception sur un CPU via `ethtool -N`/`-X` ou les affinités IRQ, mais attention à la synchronisation avec le thread. `irqbalance` peut défaire vos réglages : désactivez-le ou configurez une politique stable.
- **`SO_INCOMING_CPU`/`SO_REUSEPORT`** : pour les serveurs réseau multi-flux, orienter les connexions vers le cœur qui traite le flux (BPF, `SO_ATTACH_REUSEPORT_CBPF`, etc.). Pour un flux unique, le gain vient surtout du polling et de l'affinité.

Vérifiez :

```bash
cat /proc/interrupts | head -30
for i in /sys/bus/pci/devices/*/msi_irq; do ...
ls /proc/irq/*/smp_affinity_list
cat /proc/softirqs
watch -n1 'cat /proc/interrupts | grep -E "eth|nvme|virtio"'
```

Outils : `ethtool -l/-c/-k <if>`, `ethtool -x <if>` (XPS/RSS), `ethtool -N <if>` (filters), `cat /sys/class/net/<if>/queues/*/rps_cpus`. Le nom exact des interruptions dépend du pilote (MSI-X, `mlx5_comp*`, `eth*-TxRx-*`).

**IRQ et TLB shootdowns** : les IPI de shootdown arrivent sur les cœurs qui ont le mm actif, même isolés. Minimisez les changements de mapping, les `munmap`, les fork, les `mprotect`. Pour un processus mono-thread sur un cœur isolé, évitez de partager son mm avec des threads qui modifient les mappings.

**`irqbalance` et pinning** : si vous isolez des cœurs, retirez-les de `IRQBALANCE_BANNED_CPUS` ou désactivez `irqbalance` et appliquez votre propre mapping. Vérifiez la cohérence après redémarrage (systemd units, scripts d'init) et après toute mise à jour du noyau.

## 6.5 Mesurer les perturbations

`cyclictest` est l'outil de référence pour la latence d'un thread temps réel :

```bash
sudo cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 30
# -p priorité SCHED_FIFO, -a cpu, -i intervalle µs, -m mlock, -n clock_nanosleep, -D durée
```

Il mesure l'écart entre le réveil attendu et le réveil réel. Sur un système mal isolé, les pics peuvent atteindre des centaines de µs ; sur un cœur bien isolé et sans IRQ, ils descendent à quelques µs, voire moins selon matériel.

`ftrace`/`trace-cmd` permettent de voir précisément ce qui se passe :

```bash
sudo trace-cmd record -e sched_switch -e sched_wakeup -e irq_handler_entry -e irq_handler_exit \
  -e softirq_entry -e timer_start -e timer_expire_entry -e hrtimer_expire_entry -- sleep 10
sudo trace-cmd report | head -100
```

Alternatives : `perf sched latency` (statistiques de latence d'ordonnancement), `perf sched timehist`, `perf trace`, `bpftrace` (tracing eBPF) pour des événements ciblés. Les tracepoints disponibles varient selon le noyau (`/sys/kernel/debug/tracing/events/`).

Indicateurs système :

- `/proc/interrupts`, `/proc/softirqs` : déportés ou non sur le cœur isolé.
- `/proc/stat` : `steal` (virtualisation), `guest`, `iowait`.
- `/sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq`, `scaling_governor`.
- `/sys/devices/system/cpu/cpu*/thermal_throttle/*` : throttling thermique.
- `/proc/pressure/cpu`, `/proc/pressure/memory` (PSI) : pression globale.
- `dmesg | grep -i -E 'mce|thermal|throttl|nmi'` : événements matériels.

## 6.6 TP 5 — Isoler un cœur et mesurer le bruit

**Objectif** : configurer un cœur isolé (dans une VM ou sur une machine de test), épingler un thread temps réel et mesurer la latence résiduelle avec `cyclictest`, puis identifier les sources de bruit.

**Attention** : sur une VM ou un serveur partagé, l'isolation est limitée par l'hyperviseur ; les résultats ne sont pas ceux d'une machine dédiée. Sur une machine physique, les modifications GRUB nécessitent un redémarrage — faites-le sur un système de test, pas sur votre poste de travail principal sans sauvegarde de la configuration.

**Étape 1 — État initial.** Sans isolation, lancez :

```bash
sudo cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 30
```

Notez min/avg/max et le nombre de pics > 100 µs. Relevez `cat /proc/cmdline`, le governor, C-states, `irqbalance`.

**Étape 2 — Isolation.** Ajoutez à la ligne de commande du noyau (exemple avec cœurs 2-7 isolés, à adapter) :

```text
isolcpus=2-7 nohz_full=2-7 rcu_nocbs=2-7 irqaffinity=0-1 processor.max_cstate=1 intel_idle.max_cstate=1
```

Redémarrez, vérifiez :

```bash
cat /proc/cmdline
cat /sys/devices/system/cpu/isolated
cat /sys/devices/system/cpu/nohz_full
cat /proc/interrupts
```

**Étape 3 — Mesure.** Relancez `cyclictest` sur un cœur isolé (par exemple CPU 4) avec `SCHED_FIFO`, mlock et un thread. Relevez les distributions. Regardez si des IRQ ou des kthreads apparaissent encore sur le cœur : `ps -eo pid,psr,cls,rtprio,comm | awk '$2==4'`, `cat /proc/interrupts` filtré sur CPU 4.

**Étape 4 — Identifier un pic.** Si un pic important apparaît, utilisez `trace-cmd` ou `perf sched` pour voir l'événement :

```bash
sudo trace-cmd record -e sched_switch -e sched_wakeup -e irq_handler_entry \
  -e irq_handler_exit -e softirq_entry -e softirq_exit -- cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 10
sudo trace-cmd report | grep -B5 -A5 'IRQ'
```

**Étape 5 — Comparaison.** Comparez trois scénarios : (a) sans isolation, (b) isolation sans polling (thread réveillé), (c) busy-poll sur cœur isolé (boucle qui lit un compteur/TSC). Expliquez les différences de min/avg/max et de consommation CPU.

**Critères de réussite** : vous avez réduit la latence maximale et le nombre de pics, identifié au moins une source de bruit (IRQ, kthread, timer, migration, hyperviseur), et savez expliquer pourquoi un busy-poll améliore la régularité au prix du CPU.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `cyclictest` ne démarre pas | Pas de droits temps réel (`RLIMIT_RTPRIO`), pas de `CAP_SYS_NICE` | Lancer en root sur machine de test ou donner la capability |
| Pics réguliers ~1 ms | Tick timer actif, `nohz_full` mal configuré | Vérifier `nohz_full`, `rcu_nocbs`, tâches sur le cœur |
| Pics liés aux IRQ | Affinité IRQ sur le cœur isolé | Router les IRQ vers CPU non isolés, désactiver `irqbalance` ou le configurer |
| Pas de gain après isolation | VM, CPU sisters SMT, kthreads, migrations | Désactiver SMT pour le cœur critique ou isoler les deux threads frères |
| `isolcpus` ignoré | Paramètre mal placé, noyau récent avec mode différent | Vérifier `/proc/cmdline`, version noyau, documentation |
| Latence variable malgré tout | Fréquence (turbo/rampe), thermique, hyperviseur, NUMA | Governor performance, C-states, monitoring thermique, voir Module 7 |

## 6.7 Vérifiez votre compréhension

1. Pourquoi `isolcpus` ne suffit-il pas à garantir un cœur silencieux ?
2. Quelle est la différence entre un thread temps réel réveillé et un thread qui poll ?
3. À quoi servent `nohz_full` et `rcu_nocbs`, et pourquoi vont-ils souvent ensemble ?
4. Pourquoi un TLB shootdown peut-il perturber un cœur isolé ?
5. Comment `SO_BUSY_POLL`/`io_uring` SQPOLL changent-ils le chemin d'interruption, et quels sont leurs coûts ?
6. Comment vérifier qu'aucune IRQ n'arrive sur votre cœur critique ?

**Éléments de réponse**

1. Parce que `isolcpus` ne retire que le placement automatique des tâches ; les IRQ, timers, kthreads, RCU et IPI peuvent encore s'exécuter sur ces cœurs, et il faut une configuration complémentaire (affinité IRQ, `nohz_full`, `rcu_nocbs`, etc.).
2. Un thread réveillé dort jusqu'à une IRQ/timer, ce qui ajoute la latence de réveil, du scheduler et des caches froids ; un thread qui poll reste actif, supprime ce coût mais consomme 100 % d'un cœur et nécessite une sortie sûre.
3. `nohz_full` arrête le tick sur les cœurs isolés pour éliminer les interruptions de timer ; `rcu_nocbs` déporte les callbacks RCU sur des kthreads dédiés pour que ces cœurs ne soient pas réveillés par RCU.
4. Parce qu'une invalidation de TLB est envoyée par IPI aux cœurs qui ont le mm actif, même isolés ; elle survient lors de modifications de mappings (`munmap`, `mprotect`, `fork`, etc.).
5. Ils permettent à l'application de poller la NIC ou les files sans dépendre des IRQ, réduisant la latence de réveil et les interruptions ; coûts : CPU brûlé, configuration matérielle/pilote, complexité, et un cœur par flux critique.
6. En regardant `/proc/interrupts` par CPU, `/proc/softirqs`, l'affinité des IRQ (`/proc/irq/*/smp_affinity_list`), et les threads présents sur le cœur (`ps -eo psr,cls,comm`), complété par du tracing.

> **À retenir**
> - **Un cœur, un thread critique** : `isolcpus`, affinité stricte, IRQ ailleurs, kthreads déportés.
> - **Busy-poll** pour la latence minimale ; **réveil** pour l'efficacité ; le choix se mesure.
> - **`nohz_full` + `rcu_nocbs` + `irqaffinity`** forment un ensemble cohérent ; ne croyez pas qu'un seul paramètre suffise.
> - **Mesurez le bruit résiduel** avec `cyclictest` et `ftrace` : l'isolation n'est jamais parfaite, surtout en VM.

# Module 7 — Fréquence, énergie, BIOS et politiques CPU

> **Objectifs**
>
> - Comprendre P-states, C-states, turbo, avenants de fréquence et leur impact sur la latence et l'incertitude.
> - Choisir un governor et des réglages de fréquence adaptés à un serveur HFT, avec les bons outils.
> - Lire et régler les politiques BIOS/UEFI : C-states, turbo, SMT, VT-d/IOMMU, SR-IOV, NPS/SNC, profil énergétique.
> - Comprendre les mitigations CPU (Spectre/Meltdown, etc.) et leur coût sur les changements de contexte, appels système et transitions.
> - Mesurer le throttling thermique, la fréquence effective et la stabilité avec `turbostat`, `cpupower`, `perf`.
> - Intégrer ces réglages dans une politique reproductible et sécurisée.

**Durée** : 3 h · **Prérequis** : Modules 2 et 6.

## 7.1 P-states, C-states et turbo

**P-state** (performance state) : couple fréquence/tension d'un cœur. Les états plus élevés (P0) sont les plus rapides et consomment plus. La fréquence n'est pas fixe : elle dépend du governor, du nombre de cœurs actifs, de la température, des limites de puissance (PL1/PL2, PPT/TDP) et de la qualité du silicium.

**C-state** (idle state) : état de veille d'un cœur ou d'un paquet. C0 = actif ; C1 = halt léger (réveil rapide) ; C2/C3/C6 = sommeil plus profond (réveil plus lent, économies d'énergie). Un cœur en C6 qui doit traiter une IRQ met plus de temps à se réveiller ; en busy-poll, il reste en C0/C1 et le réveil est immédiat, au prix d'une consommation élevée.

**Turbo Boost / Precision Boost** : la fréquence maximale dépend de la charge, de la température et du nombre de cœurs actifs. Un cœur seul peut atteindre une fréquence plus haute que tous les cœurs chargés. En HFT, on cherche la **stabilité** : une fréquence qui change en cours de journée (turbo, throttling thermique, limite de puissance) modifie les cycles par événement et rend les mesures et les budgets incertains. On privilégie souvent une fréquence fixe (turbo désactivé ou plafonné, governor `performance`, P-state fixe) sur les cœurs critiques, même si le débit maximal théorique est un peu plus bas.

**HWP** (*Hardware P-States*, Intel Speed Shift) : le matériel gère les transitions de fréquence plus rapidement que le governor logiciel. Avec HWP, `intel_pstate` en mode actif expose des réglages `energy_performance_preference` et `no_turbo`. Selon les plateformes, HWP peut réagir plus vite et être plus efficace ; pour un HFT, on vérifie que la fréquence reste stable et on compare `intel_pstate=active`/`passive`/`disable` avec `cpufrequtils` si nécessaire.

**Limites de puissance** : `PL1` (puissance soutenue) et `PL2` (burst) côté Intel, `PPT/TDC/EDC` côté AMD. Un pic de charge peut faire baisser la fréquence si la limite de puissance est atteinte. Vérifiez via `turbostat` ou les fichiers `/sys/class/powercap/` (interface RAPL), si exposés.

## 7.2 Governors et réglages

**Governors `cpufreq` courants** :

- `performance` : demande la fréquence maximale autorisée ; adapté aux cœurs critiques et aux serveurs à faible variation de charge. Ne garantit pas une fréquence constante si turbo/limites thermiques/puissance entrent en jeu.
- `powersave` : peut rester à la fréquence minimale (attention, le nom prête à confusion : ce n'est pas « adapter intelligemment » sur tous les pilotes) ; à réserver aux cœurs non critiques ou aux portables.
- `schedutil` : pilote la fréquence à partir de la charge CPU et des signaux du scheduler (intégré au noyau récent). Bon compromis pour une charge générale, mais la fréquence peut fluctuer.
- `ondemand`/`conservative` : historiques, souvent déconseillés sur serveurs modernes (latence de réaction, dépendance au tick).

**Outils** :

```bash
cpupower frequency-info
cpupower frequency-set -g performance
cpupower frequency-set -f 3.5GHz        # si le pilote le permet
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_driver
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor
cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_available_governors
cat /sys/devices/system/cpu/intel_pstate/no_turbo
cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference 2>/dev/null
```

Pour fixer de façon persistante : `tuned` (profil personnalisé ou `latency-performance`), unités systemd `cpupower.service`, ou configuration du BIOS. Évitez les scripts ad hoc non versionnés : documentez la configuration dans votre dépôt d'exploitation et vérifiez-la après chaque mise à jour ou redémarrage.

**`intel_pstate`** :

- mode `active` avec HWP : le matériel choisit la fréquence ; `energy_performance_preference` (`performance`, `balance_performance`, `balance_power`, `power`) oriente.
- mode `passive` : `intel_pstate` expose des governors `powersave`/`performance` compatibles `cpufreq` ; utile si vous voulez un contrôle logiciel.
- `intel_pstate=disable` : utilise `acpi-cpufreq` (governors `ondemand`, `performance`, etc.). Sur les CPU récents, le mode actif/passif est généralement préférable ; le choix se mesure.

**AMD** : `amd-pstate` (`active`/`passive`, EPP) sur les générations récentes ; vérifiez le pilote avec `cpupower frequency-info` et les réglages BIOS (CPB/Core Performance Boost, PPC, etc.).

**C-states** : pour réduire les latences de réveil, on limite souvent les C-states profonds sur les cœurs critiques :

```text
processor.max_cstate=1 intel_idle.max_cstate=1
```

ou via BIOS (C6 désactivé / *C-state control*). Attention : `processor.max_cstate` peut être ignoré selon le pilote ; `intel_idle.max_cstate` s'applique au pilote `intel_idle`. Vérifiez les états résiduels :

```bash
cpupower idle-info
cat /sys/devices/system/cpu/cpu0/cpuidle/state*/name
cat /sys/devices/system/cpu/cpu0/cpuidle/state*/usage
```

En pratique, en busy-poll le cœur n'entre pas en C-state profond ; le réglage C-state importe surtout pour les cœurs qui dorment (attente d'IRQ, autres services).

**Fréquence et latence** : plus de fréquence réduit le temps d'exécution et la latence pour un même nombre de cycles ; mais chaleur et limites de puissance peuvent faire baisser la fréquence soutenue. Un serveur HFT bien refroidi avec une fréquence fixe modérée peut être plus prévisible qu'un serveur qui turbo puis throttle. Mesurez la fréquence effective pendant la charge (`turbostat --interval 1`, `perf stat -e cycles,instructions,ref-cycles,msr/aperf/,msr/mperf/` selon accès) et non seulement la fréquence demandée.

## 7.3 BIOS/UEFI : les réglages qui comptent

Les réglages BIOS varient selon le constructeur ; retenez les familles :

- **Profil d'alimentation** : `Performance`/`Maximum Performance` vs `Balanced`/`Power Saving`. Évite les états d'économie qui augmentent la latence.
- **Turbo/Boost** : activé pour le débit, désactivé ou plafonné pour la stabilité (à choisir selon l'usage et la charge réelle). Si activé, vérifiez l'absence de throttling thermique/limite de puissance.
- **C-states** : désactiver C6 ou limiter les C-states profonds pour les cœurs critiques ; garder C1 pour permettre un relâchement sans pénalité de réveil.
- **SMT/Hyper-Threading** : un thread frère SMT partage L1/L2, les unités d'exécution et le TLB. Pour le HFT, on désactive souvent SMT sur les cœurs critiques (ou globalement) pour éliminer la contention et les attaques par similarité de cache (voir mitigations). Si vous gardez SMT, isolez les **deux** threads frères pour la même charge ou laissez-les pour des tâches non critiques, jamais un thread critique avec un thread quelconque.
- **IOMMU/VT-d et SR-IOV** : nécessaires pour le passage direct de périphériques aux VM (VFIO), DPDK, AF_XDP zéro-copie, etc. L'IOMMU ajoute une traduction DMA (coût faible mais non nul) ; il faut vérifier sa configuration (`iommu=pt` en mode passthrough pour les performances, selon la plateforme et la sécurité). SR-IOV permet des fonctions virtuelles pour séparer les flux réseau.
- **NPS/SNC (AMD/Intel)** : la topologie NUMA exposée au système d'exploitation. Un mode plus granulaire (NPS4, SNC2) rapproche cœurs et mémoire mais multiplie les nœuds à gérer. Le choix dépend du nombre de sockets, de la localité de la charge et du logiciel ; documentez-le et mesurez.
- **VT-x/AMD-V** : nécessaire pour les VM ; si vous exécutez en VM pour du HFT, acceptez la perte de déterminisme liée à l'hyperviseur (steal time, co-tenants, latence d'interruption virtuelle).
- **LLC Dead Line Alloc / Directory/Snoop** : options avancées de gestion LLC et cohérence ; suivre les recommandations du constructeur, ne pas bricoler sans mesures.
- **Power/Performance Bias, Energy Efficient Turbo, Hardware P-State** : profil énergétique ; privilégier performance et comportement stable.
- **CEC/ErP, Fan control, thermal** : un refroidissement inadéquat provoque du throttling ; configurer les courbes de ventilation pour éviter les baisses de fréquence, ou au moins surveiller.
- **Secure Boot, TPM, mesures NVDIMM** : à considérer pour la sécurité et la conformité ; ne désactivez pas les fonctions de sécurité sans décision documentée.
- **Mise à jour BIOS/microcode** : les correctifs de sécurité et de stabilité sont importants ; testez avant déploiement. `microcode` peut être chargé par le BIOS ou par l'OS (`intel-ucode`/`amd-ucode`), vérifiez `dmesg | grep -i microcode` et `/sys/devices/system/cpu/vulnerabilities/`.

**Attention au BIOS et à l'audit** : modifiez un réglage à la fois, notez la version du BIOS, la configuration et les mesures avant/après. Un serveur HFT est souvent partagé entre plusieurs équipes ; ces changements doivent être approuvés et réversibles.

## 7.4 Mitigations CPU et sécurité

Les vulnérabilités de type Spectre/Meltdown et leurs variantes ont conduit à des **mitigations** qui réduisent les performances dans certains scénarios : changements de contexte, appels système, transitions utilisateur/noyau (KPTI), prédiction de branchement (IBRS/IBPB, retpoline, eIBRS), échantillonnage (MDS/L1TF), etc. Les coûts varient fortement selon le CPU, le microcode et la charge. Pour un HFT :

- Les **appels système** et les **interruptions** sont plus coûteux avec KPTI ; c'est une raison de plus pour réduire les appels système sur le hot path, utiliser le polling et regrouper les opérations.
- **Ne désactivez pas les mitigations** sur un système exposé à du code non fiable ou multi-tenant. Si vous évaluez une désactivation pour un serveur dédié et strictement isolé, c'est une décision de sécurité documentée, avec analyse de risque et validation ; la valeur par défaut doit rester sécurisée.
- Vérifiez l'état :

```bash
cat /sys/devices/system/cpu/vulnerabilities/*
lscpu | grep -i -E 'bugs|mitigation'
cat /sys/devices/system/cpu/retbleed  # selon version
```

- Les performances relatives des mitigations dépendent du microcode et du BIOS ; comparez avec et sans sur votre matériel, mais dans un environnement de test isolé.
- Les bibliothèques et le noyau doivent être à jour : une faille non corrigée est un risque plus grave qu'une perte de quelques pourcents de performance.

**Autres aspects sécurité et isolation** : verrouillez le BIOS (mot de passe administrateur), activez le démarrage sécurisé si compatible, désactivez les périphériques inutiles, segmentez le réseau de trading, surveillez les accès physiques et les accès BMC/IPMI (réseau dédié, mots de passe forts, journalisation). Un serveur HFT est une cible : des réglages de performance ne doivent pas ouvrir de brèche (par exemple un BMC exposé sur Internet, un accès root partagé, des logs contenant des données sensibles).

## 7.5 Mesurer fréquence, énergie et stabilité

```bash
turbostat --interval 1        # fréquences réelles, PkgWatt, températures, C-states (Intel)
turbostat --quiet --interval 1 --show Core,CPU,Avg_MHz,Busy%,Bzy_MHz,TSC_MHz,PkgWatt,RAMWatt,Temp
cpupower monitor              # selon plateforme
cat /proc/cpuinfo | grep -m1 'cpu MHz'
grep -E 'cpu MHz' /proc/cpuinfo | sort -u | head
cat /sys/class/thermal/thermal_zone*/temp
cat /sys/class/hwmon/hwmon*/temp*_input 2>/dev/null
cat /sys/devices/system/cpu/cpu*/thermal_throttle/core_throttle_count
cat /sys/devices/system/cpu/cpu*/thermal_throttle/package_throttle_count
```

`turbostat` nécessite des droits et un support MSR ; en VM, les informations peuvent être absentes ou non fiables. `perf stat` peut aider à voir la fréquence effective via `cycles`/`ref-cycles` (le rapport cycles/ref-cycles donne une indication de la fréquence relative, pas une valeur absolue).

**Test de stabilité** : lancez une charge représentative (pas seulement un idle) pendant plusieurs heures, avec surveillance de la fréquence, de la température, du throttling et des latences. Un système peut être stable à froid et throttler après 20 minutes. Prévoyez des alertes sur température/fréquence/throttling et un plan de remplacement ou de dégagement thermique.

## 7.6 Vérifiez votre compréhension

1. Pourquoi la fréquence observée peut-elle différer de la fréquence demandée ? Quels facteurs la font varier ?
2. Pourquoi un busy-poll réduit-il l'importance des C-states profonds, sans les rendre inutiles pour les autres cœurs ?
3. Pourquoi désactiver SMT peut-il améliorer la latence d'un cœur critique, et que faut-il vérifier si on le garde ?
4. Pourquoi faut-il se méfier d'un serveur qui « turbo » au démarrage puis throttle sous charge ?
5. Que change `iommu=pt` et dans quel cas est-il utilisé ?
6. Pourquoi les mitigations CPU augmentent-elles le coût des appels système, et quelle est la bonne approche pour un système HFT ?

**Éléments de réponse**

1. La fréquence dépend du governor, de HWP, du turbo (nombre de cœurs actifs, température, limites de puissance PL1/PL2/PPT), du throttling thermique et de la qualité du silicium ; un cœur seul peut atteindre une fréquence supérieure à tous les cœurs chargés.
2. Un cœur qui poll reste actif en C0/C1 et n'a pas de réveil depuis un sommeil profond ; mais les autres cœurs (IRQ, noyau, autres services) bénéficient toujours des C-states, et un thread non poll qui dort subit leur coût.
3. Parce que SMT partage L1/L2, TLB et unités d'exécution entre threads frères ; un thread frère non contrôlé crée de la contention et des fuites de cache. Si SMT est conservé, il faut isoler et contrôler les deux threads frères ou accepter la variabilité.
4. Parce que les limites de puissance et la température réduisent la fréquence soutenue ; les mesures à froid ne représentent pas la charge continue, et la latence augmente quand la fréquence baisse.
5. Il active l'IOMMU en mode passthrough : les traductions DMA utilisent l'identité pour les périphériques assignés, ce qui réduit le surcoût tout en gardant l'isolation ; utilisé pour VFIO, DPDK, AF_XDP et l'assignation de périphériques, selon la plateforme et la politique de sécurité.
6. Parce que KPTI et les autres mitigations ajoutent du travail aux transitions utilisateur/noyau et aux changements de contexte ; la bonne approche est de réduire les appels système sur le hot path, de garder les mitigations activées par défaut, et de n'évaluer une désactivation que sur un système strictement dédié avec analyse de risque documentée.

> **À retenir**
> - **Fréquence stable > fréquence maximale** : préférez un governor `performance`, un turbo maîtrisé ou une fréquence fixe, et surveillez le throttling.
> - **C-states profonds** = latence de réveil ; busy-poll ou limitation des C-states sur les cœurs critiques.
> - **SMT** partage les ressources : isolez les deux threads frères ou désactivez-le pour le critique.
> - **BIOS/UEFI** fait partie de la configuration de performance et de sécurité : versionnez, mesurez, documentez.
> - **Gardez les mitigations** sauf décision de sécurité explicite et validée ; réduisez plutôt les transitions.

# Module 8 — Cohérence, concurrence et communication inter-cœurs

> **Objectifs**
>
> - Relier le modèle mémoire C++/C et le matériel : `relaxed`, `acquire`, `release`, `seq_cst`, barrières et dépendances.
> - Choisir entre verrous, atomiques, files sans verrou et passage de messages selon le chemin critique.
> - Concevoir un anneau SPSC sans contention, calculer sa capacité, gérer les sauts de séquence, le warm-up et le retour à la ligne.
> - Comprendre les coûts de la communication inter-cœurs : partage de lignes, transferts de cache, latence et débit.
> - Éviter les pièges : faux partage, ABA, torn reads, réordonnancement, débordement, absence de progrès, mesures biaisées.
> - Réaliser des mesures fiables de l'échange de messages entre deux cœurs.

**Durée** : 4 h · **Prérequis** : Modules 3-6.

## 8.1 Le modèle mémoire, du matériel au langage

Un compilateur peut réordonner des accès mémoire (tant que le comportement mono-thread est préservé), et le CPU peut exécuter des charges/stores dans un ordre différent de l'ordre du programme, en particulier sur x86 (où les stores peuvent être réordonnés avec des charges ultérieures : *store-load*). Les protocoles de cohérence garantissent qu'une fois qu'une écriture est visible, elle l'est pour tous les cœurs dans le même ordre par rapport à une même ligne, mais **pas** que deux écritures sur des lignes différentes arrivent dans l'ordre du programme pour un autre cœur.

Le modèle mémoire C++11 (et C11) définit des **ordres** qui s'appuient sur des barrières matérielles et des contraintes de compilateur :

| Ordre | Effet | Usage |
|---|---|---|
| `memory_order_relaxed` | Aucune synchronisation ; seule l'atomicité est garantie | Compteurs, statistiques, indices dans un anneau avec barrières séparées |
| `memory_order_acquire` | Une charge voit les écritures `release` qui la précèdent ; interdit les réordonnancements suivants | Consommateur après lecture d'un drapeau/index |
| `memory_order_release` | Les écritures précédentes sont visibles avant cette écriture par un `acquire` correspondant | Producteur avant de publier une donnée |
| `memory_order_acq_rel` | Les deux | RMW dans un algorithme concurrent |
| `memory_order_seq_cst` | Ordre total cohérent entre toutes les opérations `seq_cst` | Valeur par défaut, plus coûteuse, souvent inutile |

**Le motif producteur-consommateur** : le producteur écrit les données (non atomiques), puis publie avec un **release store** sur un index ou un drapeau ; le consommateur fait un **acquire load** du drapeau, puis lit les données. Le `release`/`acquire` crée une relation *happens-before* : le consommateur est garanti de voir les données. Sans cela, le consommateur pourrait voir le drapeau avant les données, ou le compilateur pourrait déplacer la lecture avant la vérification.

```cpp
// Producteur
data = 42;
ready.store(true, std::memory_order_release);

// Consommateur
while (!ready.load(std::memory_order_acquire)) {}
assert(data == 42); // garanti
```

Sur x86, `release` est peu coûteux (les stores sont ordonnés), mais `acquire` empêche le réordonnancement du compilateur et des charges ; `seq_cst` peut nécessiter un `mfence` ou un `lock` selon l'opération. Sur ARM/PowerPC, les barrières sont plus coûteuses et explicites : le code portable doit utiliser les ordres C++ correctement, pas dépendre de x86.

**Barrières explicites** : `std::atomic_thread_fence(memory_order_acquire/release)` encadre un ensemble d'accès ; `std::atomic_signal_fence` n'est qu'une barrière compilateur. En C, `stdatomic.h` ou les builtins GCC (`__atomic_*`, `__sync_*`). Les barrières sont puissantes mais faciles à mal placer ; préférez les paires release/acquire sur des variables atomiques, plus faciles à raisonner.

**`volatile` n'est pas une primitive de concurrence** : il empêche certaines optimisations du compilateur (accès au matériel, signaux), mais n'offre ni atomicité ni ordonnancement entre threads. N'utilisez pas `volatile` pour un drapeau partagé entre threads ; utilisez `std::atomic` (ou le C équivalent).

## 8.2 Verrous, atomiques et files

- **Mutex** : simple à raisonner, mais un verrou contesté implique des changements de contexte ou de la famine ; en temps réel, un thread `SCHED_FIFO` qui bloque sur un mutex peut inverser les priorités (priority inversion) sans protocole d'héritage. `PTHREAD_PRIO_INHERIT` existe, mais le noyau doit supporter l'héritage ; le hot path doit éviter les verrous bloquants.
- **Spinlock** : attente active, adapté aux sections critiques très courtes sur des cœurs dédiés ; mais un spinlock partagé entre cœurs crée du trafic de cohérence (la ligne du verrou ping-pongue), et un thread préempté qui le détient bloque les autres. Les spinlocks avec backoff ou MCS/ticket réduisent la contention.
- **Atomiques** : `fetch_add`, `compare_exchange` ; un compteur atomique très sollicité par plusieurs cœurs devient un point chaud (cache line), même avec `relaxed`. Les opérations RMW (`lock xadd`, `lock cmpxchg`) coûtent plus que des charges/stores simples.
- **Files sans verrou** : une file **SPSC** (un producteur, un consommateur) est simple et efficace ; une file **MPMC** (multi-producteurs, multi-consommateurs) est beaucoup plus complexe (algorithme de type Vyukov, risques d'ABA, de mémoire réutilisée). Pour le HFT, on privilégie souvent des files SPSC par paire de threads, du sharding, ou un design où un seul thread possède l'état et les autres communiquent par messages.
- **Seqlock, RCU, hazard pointers** : techniques pour des lectures peu coûteuses et des écritures plus rares ; le modèle C++20/23 fournit `std::atomic_ref`, `std::atomic<std::shared_ptr>` (C++20) et des API de RCU (C++26/expérimentales). Pour le hot path, seqlock (version impaire pendant l'écriture, relire si impaire/change) est utile pour des snapshots de configuration lus souvent et écrits rarement.
- **Passage de messages** : au lieu de partager un état mutable, un thread propriétaire reçoit des messages par une file ; il n'y a pas de verrou sur l'état, mais il faut copier/déplacer les données ou transférer la propriété.

**Principe de conception** : **un écrivain par donnée**. Si un seul thread modifie une structure, il n'y a pas de contention sur cette structure ; les autres la lisent par des messages ou des snapshots. Les compteurs par cœur (shardés) puis agrégés hors hot path sont souvent préférables à un compteur global atomique.

## 8.3 Anneau SPSC en pratique

Un anneau SPSC (single-producer, single-consumer) transmet des messages d'un cœur à un autre sans verrou. Éléments clés :

- **Capacité puissance de deux** : le modulo devient un masque (`idx & (cap - 1)`).
- **Indices monotones** (non masqués) ou masqués ; avec des indices monotones, la différence donne le nombre d'éléments.
- **`head` et `tail`** : le producteur écrit `head` (release), le consommateur lit `head` (acquire) et écrit `tail` (release), le producteur lit `tail` (acquire). Placez-les sur des lignes différentes (Module 3) pour éviter le false sharing.
- **Mémoire** : chaque côté ne touche que sa partie ; côté producteur, tous les accès `relaxed`, puis `head.store(n, release)`. Côté consommateur, `head.load(acquire)`, lecture, puis `tail.store(n, release)`.
- **Pas de dépassement** : le producteur vérifie `(head + 1) & mask != tail` ou calcule l'espace libre ; le consommateur vérifie `tail != head`. Une file pleine peut être un cas normal (backpressure) : le producteur décide d'attendre, d'abandonner le message ou de déclencher une alerte, selon la politique métier.
- **Sauts de séquence** : en HFT, certains messages ont un numéro de séquence (prix, ordre). Le consommateur doit détecter les trous, les doublons et gérer la resynchronisation (snapshot, retransmission). L'anneau transporte les messages, mais la cohérence applicative se gère au-dessus.
- **Warm-up** : au démarrage, faites tourner la file à vide ou avec des messages d'entraînement pour que les pages, le TLB, le code et les caches soient chauds. Attention à ne pas laisser traîner de données de test une fois le trading commencé.

Exemple simplifié (à adapter, avec vérification de capacité et types trivially copyable) :

```cpp
template <typename T, size_t N>
class SpscRing {
    static_assert((N & (N - 1)) == 0, "N must be power of two");
    struct alignas(64) Index { std::atomic<size_t> v{0}; };
    Index head_, tail_;
    std::array<T, N> buf_;

public:
    bool try_push(const T& x) {
        size_t h = head_.v.load(std::memory_order_relaxed);
        size_t t = tail_.v.load(std::memory_order_acquire);
        if (h - t == N) return false; // plein
        buf_[h & (N - 1)] = x;
        head_.v.store(h + 1, std::memory_order_release);
        return true;
    }
    bool try_pop(T& x) {
        size_t t = tail_.v.load(std::memory_order_relaxed);
        size_t h = head_.v.load(std::memory_order_acquire);
        if (t == h) return false; // vide
        x = buf_[t & (N - 1)];
        tail_.v.store(t + 1, std::memory_order_release);
        return true;
    }
};
```

**Pièges** : ne pas copier un objet non trivially copyable de façon non synchronisée ; si `T` contient des pointeurs ou des `std::string`, la propriété et la durée de vie doivent être gérées (transfert de propriété, pool, `std::move` et destruction côté consommateur). Un anneau de descripteurs vers des buffers possédés par le producteur exige que le consommateur signale quand il a fini (ring de retour ou compteur de crédits). Attention aux tailles : si `size_t` est 64 bits, la différence `head - tail` fonctionne modulo 2^64, théoriquement sujet au wrap après 2^64 messages — négligeable en pratique mais à connaître.

## 8.4 Latence et débit de communication entre cœurs

Quand un cœur écrit une ligne et qu'un autre la lit, le transfert se fait par la hiérarchie de cohérence (L1/L2/LLC, interconnect) : la latence est de l'ordre de **quelques dizaines à quelques centaines de nanosecondes** selon les sockets et l'état (M vers S, propriété). Les lignes partagées en écriture créent du trafic et des invalidations ; les échanges doivent être **groupés** (batch) plutôt que d'écrire un champ à la fois sur une ligne partagée.

**Mesurer un aller-retour** : un ping-pong entre deux cœurs (chaque côté incrémente un compteur ou un indice et attend l'autre) donne la latence d'un aller-retour. Pour un aller simple, on peut utiliser des horodatages TSC synchronisés (vérifier la synchronisation et la stabilité du TSC, Module 1) ; attention aux décalages et aux migrations. Pour un flux de messages, mesurez la **latence de bout en bout** (de l'arrivée à la sortie) et le **débit** (messages/s), avec des tailles de lots variées. Le ping-pong mesure le coût de la communication, pas la performance du système complet.

**Cache injection / transfert** : le producteur peut écrire directement dans des buffers que le consommateur va lire ; le matériel transfère la ligne au consommateur (snoop) plutôt que de passer par la DRAM. C'est un avantage du partage de cache par rapport à une communication via DRAM. Attention au contraire à ne pas créer de partage d'écriture involontaire.

**Alignment, batching, polling** : groupez les messages dans une ligne ou quelques lignes, publiez un seul index, évitez les structures à moitié écrites. Le consommateur qui poll voit la mise à jour plus vite qu'un consommateur réveillé par IRQ (Module 6). Le polling consomme un cœur ; le batch augmente la latence du premier message mais réduit le coût par message.

**Interconnexions et sockets** : sur un système multi-sockets, la communication inter-sockets passe par l'interconnexion (UPI/Infinity Fabric), plus lente que la communication intra-socket. Placez les producteurs et consommateurs d'un flux critique sur le **même socket**, idéalement sur le même CCD/LLC. Les files réseau, les journaux et les autres consommateurs peuvent être ailleurs.

**`mlock`, `madvise`, placement** : verrouillez les buffers partagés et placez-les sur le bon nœud ; un anneau alloué sur le nœud du producteur mais lu par un consommateur distant paie le coût NUMA à chaque échange. Pour un anneau entre deux cœurs du même socket, la donnée est dans la LLC partagée.

## 8.5 TP associé — Mesurer un anneau SPSC

**Objectif** : implémenter un anneau SPSC, mesurer la latence et le débit entre deux cœurs, et observer l'effet du batch, de la taille et du placement.

**Étape 1** : implémentez `SpscRing<uint64_t, 1024>` avec `head`/`tail` alignés. Épinglez le producteur sur CPU 4 et le consommateur sur CPU 6 (deux cœurs physiques, pas frères SMT). Faites tourner le producteur qui pousse des messages horodatés et le consommateur qui les consomme et mesure la latence ; le producteur attend que la file ait de l'espace (ou abandonne et compte les pertes). Mesurez p50/p99/p99.9 et le débit.

**Étape 2** : faites varier la taille de l'anneau (64, 1024, 65536) et le mode : message par message ou lots de 8/32. Expliquez l'effet sur la latence et le débit.

**Étape 3** : déplacez le consommateur sur l'autre socket (si disponible) et comparez. Vérifiez `perf c2c` : y a-t-il du `HITM` inattendu sur les lignes de données ou d'index ?

**Étape 4** : ajoutez un `alignas(64)` sur `head_` et `tail_` si ce n'est pas déjà fait ; retirez-le et comparez. Ajoutez un compteur de pertes et vérifiez qu'il reste nul en régime nominal.

**Critères de réussite** : vous obtenez une file sans verrou fonctionnelle, comprenez pourquoi `release`/`acquire` sont nécessaires, savez expliquer l'effet du batch et du placement, et savez détecter un partage involontaire.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Messages perdus/dupliqués | Indices mal ordonnés, course, file pleine non gérée | Revoir `acquire`/`release`, vérifier la capacité, compter les pertes |
| Latence très élevée ou variable | Cœurs distants NUMA, SMT, IRQ, thread préempté | Cœurs même socket, pas SMT, isoler, épingler, priorité |
| `perf c2c` montre HITM sur index | `head`/`tail` sur la même ligne, écritures fréquentes | Aligner sur 64 octets, séparer les deux indices |
| Le compilateur supprime des accès | Utilisation de `volatile` ou absence d'atomic | `std::atomic`, ordres corrects, `asm volatile` pour les benchmarks |
| Débit plafonné par les sauts de branche | Trop de tests par message, pas de batch | Grouper, prévoir un chemin rapide, réduire les branches |
| Latence d'aller-retour incohérente | TSC non synchronisé, migrations, mesures non appariées | Synchroniser/valider TSC, épingler, mesurer des distributions |

## 8.6 Vérifiez votre compréhension

1. Pourquoi un `release`/`acquire` est-il nécessaire entre l'écriture des données et la publication d'un index ?
2. Pourquoi `volatile` ne suffit-il pas pour un drapeau partagé entre threads ?
3. Pourquoi un anneau MPSC est-il plus difficile qu'un SPSC, et comment éviter cette complexité en HFT ?
4. Pourquoi un compteur atomique global peut-il devenir un goulot d'étranglement, et quelle est l'alternative ?
5. Pourquoi `head` et `tail` doivent-ils être sur des lignes différentes ?
6. Que mesure un ping-pong entre cœurs, et que ne mesure-t-il pas ?

**Éléments de réponse**

1. Parce que sans relation happens-before, le consommateur pourrait voir l'index avant que les données ne soient visibles, ou le compilateur/CPU pourrait réordonner les accès ; `release` publie les écritures précédentes, `acquire` garantit que le consommateur les voit après avoir lu l'index.
2. Parce que `volatile` ne garantit ni atomicité, ni ordonnancement entre threads, ni synchronisation ; il ne fait qu'empêcher certaines optimisations. Il faut `std::atomic` (ou équivalent) avec des ordres adaptés.
3. Parce que plusieurs producteurs doivent se coordonner pour réserver des emplacements sans se marcher dessus (CAS, ABA, mémoire réutilisée), ce qui ajoute de la contention et de la complexité ; en HFT, on préfère des files SPSC par paire de threads, du sharding ou un unique propriétaire de l'état.
4. Parce que tous les cœurs écrivent la même ligne de cache, ce qui provoque des invalidations et des transferts à chaque incrément ; on utilise des compteurs par cœur (shardés) agrégés hors du hot path.
5. Parce que le producteur écrit `head` et le consommateur écrit `tail` ; sur la même ligne, chaque écriture invalide la ligne chez l'autre, créant du false sharing et des ralentissements.
6. Il mesure le coût d'un aller-retour de communication et de cohérence entre deux cœurs ; il ne mesure pas la latence applicative de bout en bout, le débit, ni le coût du traitement des messages.

> **À retenir**
> - **Un écrivain par donnée**, et des messages plutôt que des états partagés mutables.
> - **`release`/`acquire`** pour publier et consommer ; `relaxed` pour les indices internes quand les barrières sont correctement placées.
> - **SPSC** est le choix sûr pour une communication point à point ; alignez les indices, évitez le false sharing.
> - **Batch, même socket, cœurs dédiés** ; mesurez les distributions de latence et le débit, pas seulement la moyenne.

# Module 9 — Mesure, profilage et chasse aux latences

> **Objectifs**
>
> - Construire un plan de mesure crédible : unité de mesure, charge représentative, métriques, garde-fous d'expérimentation.
> - Choisir le bon outil selon la question : `perf stat`, `perf record`, `perf c2c`, `bpftrace`, `ftrace`, `strace`, `valgrind`, compteurs matériels, instrumentation applicative.
> - Éviter les biais : ordonnancement des benchmarks, fréquence, cache froid, warm-up, coordonnées manquantes, bruit système, mesures qui changent le système.
> - Diagnostiquer un chemin critique par élimination : réseau → noyau → ordonnanceur → application → mémoire → sortie.
> - Automatiser la collecte et la comparaison, et documenter les résultats.
> - Réaliser une investigation guidée sur un système qui « a des pics ».

**Durée** : 5 h · **Prérequis** : Modules 1-8.

## 9.1 Ce qu'on mesure et comment le mesurer

Avant d'ouvrir un profileur, clarifiez la question :

- **Latence** : temps d'un événement de bout en bout (arrivée du paquet → ordre émis), en distribution (p50, p99, p99.9, p99.99, max) et pas seulement en moyenne. La queue est ce qui compte pour un système HFT : une moyenne excellente avec des pics à 10 ms est un problème.
- **Débit** : événements/seconde, messages/seconde, ticks traités ; attention aux unités (pps, Mpps, Mbps, ordres/s).
- **Utilisation** : CPU (par cœur), cycles, instructions, misses, bande passante mémoire, occupation des files, pauses.
- **Stabilité** : variance, dérive dans le temps, comportement sous charge soutenue, sous rafale, à froid/chaud, avec/sans autres services.
- **Coût** : énergie/consommation si pertinent, mais rarement prioritaire pour un HFT dédié.

Une mesure fiable repose sur :

1. **Une charge représentative** : tailles de messages, taux, rafales, mix d'ordres, positions, périodes de calme et de stress. Un benchmark synthétique qui ne reproduit que le cas moyen ne révèle pas les pics.
2. **Une horloge adaptée** : `clock_gettime(CLOCK_MONOTONIC_RAW)` ou TSC validé pour les durées fines ; comprendre la résolution, la stabilité et le coût de l'horodatage. Éviter `gettimeofday` (non monotone, peut reculer) et les appels système dans le hot path.
3. **Un échantillonnage honnête** : gérer la *coordinated omission* (Module 1), enregistrer les latences des événements manqués ou retardés, ne pas mesurer uniquement les événements traités à temps.
4. **Une répétition et une randomisation** : alterner les variantes (A/B/B/A) pour éviter les dérives de fréquence/thermique/cache ; plusieurs runs ; intervalles de confiance ou au moins médiane et dispersion.
5. **Un contrôle des facteurs** : affinité, fréquence, turbo, C-states, SMT, IRQ, autres processus, THP, NUMA. Documentez ce qui est contrôlé et ce qui ne l'est pas.
6. **Un impact mesuré** : l'instrumentation elle-même ajoute du coût (horodatage, stockage, syscalls, trace). Mesurez le surcoût sur un banc étalon et désactivez l'instrumentation lourde en production, ou utilisez un échantillonnage léger et des compteurs agrégés.

**Erreurs classiques** :

- **Optimiser une moyenne** : améliorer un chemin moyen en dégradant la queue est souvent une mauvaise affaire.
- **Benchmark contaminé** : compilateur qui supprime du travail, boucle trop courte (warm-up), cache chaud/froid, branche parfaitement prédite, données trop petites.
- **Mesures non comparables** : changer deux paramètres à la fois, fréquence qui varie, charge de fond, version du compilateur/noyau.
- **Observer sans agir** : un profileur qui collecte énormément de données ralentit le système et crée des pics qu'il mesure.
- **Confondre corrélation et causalité** : un `LLC-load-misses` élevé n'est pas la cause ; il faut relier au code et au comportement.

## 9.2 Boîte à outils

### Compteurs matériels et `perf stat`

`perf stat` donne des compteurs agrégés sur un processus ou un système : cycles, instructions, IPC, branches, cache misses, TLB misses, page faults, context switches, migrations, fréquence relative. Sélectionnez les événements selon la question :

```bash
perf stat -e cycles,instructions,branches,branch-misses,\
cache-references,cache-misses,L1-dcache-loads,L1-dcache-load-misses,\
LLC-loads,LLC-load-misses,dTLB-loads,dTLB-load-misses,\
context-switches,cpu-migrations,page-faults \
taskset -c 4 ./app

perf stat -e '{cycles,instructions}:S' ...  # mode système si pertinent
```

**Interprétation** : IPC bas, beaucoup de cache misses et branchements imprévisibles → optimiser les données/le contrôle. Beaucoup de branches prises mal prédites → simplifier les chemins, utiliser des tables, réduire les conditions. Beaucoup de context switches → contention CPU, I/O, scheduling. `page-faults` non nul après le warm-up → allocation paresseuse, `mmap` non pré-touché, THP. `cpu-migrations` → affinité insuffisante. Attention aux événements qui ont un coût de multiplexage quand trop nombreux ; vérifiez `perf stat -v` et le pourcentage de temps mesuré.

### `perf record`/`perf report` et `perf top`

Le profilage par échantillonnage :

```bash
perf record -F 999 -g --call-graph dwarf -- taskset -c 4 ./app
perf report --stdio --percent-limit 1
perf annotate --symbol=hot_function --stdio
perf top -C 4
```

`-F 999` évite les fréquences synchronisées avec des motifs périodiques ; `--call-graph dwarf` donne des piles complètes mais coûte plus cher que `frame-pointer` (compilez avec `-fno-omit-frame-pointer` si acceptable) ou LBR. `perf record` enregistre des échantillons ; les fonctions courtes et rares peuvent être sous-représentées, et les optimisations (`-O2`, inlining) brouillent l'attribution. Pour un hot path, combinez `perf record` avec la lecture du code et les compteurs.

`perf annotate` permet de voir les instructions et les sources (si compilé avec `-g`) ; utile pour repérer une division, un accès mémoire non prévu ou une branche mal prédite. Pour les bibliothèques et le noyau, installez les debug symbols (`debuginfod`, `linux-image-*-dbgsym`).

### `perf c2c` et `perf mem`

`perf c2c` met en évidence les lignes partagées et les accès `HITM` (false sharing). `perf mem record`/`perf mem report` donne les accès mémoire (charges/stores) par adresse et par symbole, utile pour trouver les accès perdus. Ces outils dépendent du CPU et du noyau.

### `ftrace`, `bpftrace`, eBPF, `strace`

- **`ftrace`/`trace-cmd`** : événements noyau (scheduling, IRQ, softirq, syscalls, timer), sans recompilation ; idéal pour comprendre une perturbation.
- **`bpftrace`** : scripts eBPF pour mesurer des latences ciblées (temps passé dans un appel système, entre deux événements, nombre d'invocations), avec un surcoût faible si le script est bien écrit ; nécessite des privilèges et un noyau compatible.
- **`strace`** : liste les appels système ; très utile pour détecter des appels inattendus dans le hot path (allocation, I/O, `mmap`, `futex`), mais très coûteux ; à utiliser avec `-c` (résumé) ou `-f` sur une courte durée, pas en permanence.
- **`ltrace`**, wrappers malloc : pour les appels de bibliothèque et les allocations.
- **`bpftrace`/`perf trace` en production** : limitez la fréquence et la taille des buffers ; préférez les agrégations dans le noyau (histogrammes) plutôt que l'envoi de chaque événement en espace utilisateur.

### Outils de validation et de désassemblage

- `objdump -d`, `perf annotate`, `llvm-mca` (modèle de prédiction de débit sur microarchitecture), Compiler Explorer ; pour vérifier que le code attendu est généré.
- `valgrind`/`cachegrind`, `callgrind` : modes déterministes mais très lents ; utiles pour compter les accès mémoire dans un microbenchmark, pas pour la latence réelle.
- `gdb`, `rr` (record/replay) : reproduction d'un bug ou d'une condition rare. `rr` peut être très utile pour comprendre une race, mais n'est pas un outil de performance.
- `numactl`, `numastat`, `lscpu`, `turbostat`, `cyclictest`, `ethtool -S`, `ss`, `ip -s link`, `sar`, `pidstat`, `mpstat`, `iostat`, `vmstat`, `pressure` : mesure système et réseau.

**Choisir l'outil** : `perf stat` pour un diagnostic macro ; `perf record` pour trouver la fonction chaude ; `perf c2c` pour le partage de cache ; `ftrace`/`bpftrace` pour les événements noyau et les latences ; `strace` pour les appels système ; l'instrumentation applicative pour la latence métier de bout en bout. Aucun outil ne remplace une hypothèse claire et une expérience contrôlée.

## 9.3 Méthode de chasse aux latences

Une démarche efficace, du haut vers le bas :

1. **Définir le symptôme** : latence moyenne, p99, pics sporadiques, dégradation progressive, baisse de débit, perte de messages. Définir une métrique mesurable et un seuil d'acceptation.
2. **Reproduire** : trouver un scénario stable (charge, durée, environnement). Sans reproduction contrôlée, l'analyse devient anecdotique.
3. **Mesurer de bout en bout** : segmenter le chemin en étapes horodatées (arrivée NIC → réveil/poll → parsing → décision → émission → acquittement). Identifier l'étape qui porte la queue. Attention au coût et à la perturbation de chaque horodatage.
4. **Regarder le système** : CPU par cœur, IRQ/softirq, migrations, context switches, fréquence, throttling, température, mémoire/PSI, réseau (pertes, bufferbloat). Un pic applicatif peut venir d'un throttling ou d'une IRQ.
5. **Descendre dans le code** : `perf record`, `perf annotate`, compteurs, code désassemblé. Chercher les accès mémoire, branches, divisions, allocations, verrous, appels système.
6. **Formuler une hypothèse et tester** : une modification à la fois, A/B/A/B, mesure sur plusieurs runs. Si le résultat n'est pas reproductible, ne concluez pas.
7. **Documenter et automatiser** : enregistrer la configuration, la version du code, les paramètres, les métriques et la décision. Ajouter un test de non-régression si possible.

**Cas typiques** :

- **Pics périodiques** : timers, `khugepaged`, `kswapd`, `rcu`, cron, sauvegarde, logrotate, GC, rééquilibrage. Corréler les horodatages avec les logs noyau (`dmesg -T`), `ftrace`, `trace-cmd`.
- **Pics aléatoires** : IRQ réseau, TLB shootdown, page fault, allocation, hyperviseur (steal), throttling thermique, autre tâche sur le cœur. Vérifier l'isolation et les compteurs.
- **Dégradation progressive** : fuite mémoire, fragmentation, baisse de fréquence, saturation d'une file, accumulation de messages non traités, croissance des logs.
- **Queue de latence longue sans CPU saturé** : attente de verrou, I/O, réveil de thread, réseau, GC, ou mesure contaminée par la coordinated omission.

## 9.4 Investigation guidée (exercice de synthèse)

Scénario : un service de traitement de flux signale des pics de latence p99.9 à 2 ms alors que la moyenne est de 40 µs. Le CPU n'est pas à 100 %. Vous disposez de la machine de test, des binaires et des logs. Rédigez un plan d'investigation en 10 étapes maximum, avec les commandes/outils et les hypothèses.

**Plan attendu (exemple)** :

1. Vérifier la définition de la métrique et la présence de coordinated omission ; instrumenter les événements manqués.
2. Capturer 15 minutes de données : latences par étape, CPU par cœur, IRQ/softirq, fréquence, throttling, PSI, réseau (`ethtool -S`, `ip -s link`).
3. Épingler et vérifier l'affinité, SMT, IRQ sur les cœurs critiques ; vérifier `isolcpus`/`nohz_full`.
4. `perf stat` sur le processus : IPC, cache/TLB misses, context switches, migrations, page faults.
5. `perf record` sur les pics (difficile) ou en continu avec une fréquence modérée, puis `perf report/annotate`.
6. `perf c2c` si suspicion de partage ; `perf mem` si accès mémoire.
7. `trace-cmd`/`bpftrace` pour les événements noyau pendant un pic : IRQ, sched_switch, page faults, TLB shootdown, RCU, timer.
8. Corréler les horodatages des pics avec logs applicatifs, `dmesg`, monitoring.
9. Formuler et tester une hypothèse (par exemple THP/khugepaged, IRQ non routée, IRQ storm, mauvaise affinité, verrou, allocation) ; une modification à la fois, répétée.
10. Documenter la cause racine, le correctif, les mesures avant/après et la prévention (test, alerte, configuration).

## 9.5 Vérifiez votre compréhension

1. Pourquoi la moyenne de latence est-elle insuffisante pour un système HFT ?
2. Qu'est-ce que la coordinated omission et comment la corrige-t-on ?
3. Quand utiliser `perf stat` plutôt que `perf record` ?
4. Pourquoi `strace` ne doit-il pas être laissé actif en production sur un chemin critique ?
5. Comment distinguer un pic dû au CPU d'un pic dû à l'attente (I/O, verrou, réseau)?
6. Pourquoi une mesure qui change deux paramètres n'est-elle pas exploitable ?

**Éléments de réponse**

1. Parce que la queue de distribution (p99, p99.9, max) détermine l'expérience et le risque ; une moyenne basse peut cacher des pics coûteux ou des événements manqués.
2. C'est le biais qui consiste à ne mesurer que les événements traités à temps et à ignorer les retards : on sous-estime la queue. On corrige en horodatant l'arrivée prévue et la sortie réelle, en comptant les événements en retard/manqués et en incluant leur latence.
3. Pour un diagnostic macro et des ratios agrégés (IPC, misses, context switches, migrations) sans vouloir l'attribution par fonction ; `perf record` est préférable pour trouver où le temps est passé.
4. Parce que chaque appel système intercepté est ralenti et génère des événements, ce qui dégrade fortement le chemin critique et peut créer les problèmes observés ; on l'utilise ponctuellement, avec un résumé ou sur un banc.
5. En corrélant la latence avec les compteurs : CPU saturé, run queue, context switches, attentes de verrou/futex, I/O (`iowait`, PSI I/O), réseau (pertes, retransmissions, bufferbloat), et le tracing sched/block/net.
6. Parce qu'on ne peut pas attribuer l'effet à l'un ou l'autre paramètre ; il faut modifier une variable à la fois et randomiser l'ordre des essais.

> **À retenir**
> - **Une question, une métrique, une charge représentative** : la queue et la stabilité avant la moyenne.
> - **`perf stat` pour le diagnostic, `perf record` pour le code, `perf c2c` pour le partage, ftrace/bpf pour le noyau** ; l'instrumentation applicative pour le bout en bout.
> - **Reproduire, isoler, modifier une variable, répéter, documenter** ; ne jamais optimiser sur une mesure contaminée.
> - **L'observation coûte** : échantillonnez, agréguez, et mesurez l'impact de vos outils.

# Module 10 — Concevoir et exploiter un chemin critique HFT

> **Objectifs**
>
> - Traduire une exigence de latence en budget temps par étage (tick-to-trade) et en choix d'architecture.
> - Concevoir un pipeline déterministe : ingestion, décodage, carnet, décision, risque, émission, journalisation.
> - Réaliser un audit serveur complet et un budget tick-to-trade mesuré sur une machine de test.
> - Organiser le déploiement, l'exploitation et la supervision sans polluer le hot path.
> - Préparer la suite : TP 6 (audit + budget), examen final.

**Durée** : 5 h · **Prérequis** : Modules 1-9 · **TP associé** : TP 6.

## 10.1 Du besoin métier au budget

Une exigence « nous voulons être rapides » n'est pas une spécification. Un système HFT se conçoit à partir de contraintes mesurables :

- **Latence cible** : par exemple p50 ≤ 5 µs, p99 ≤ 20 µs, p99.9 ≤ 100 µs pour le tick-to-trade, selon le marché et la stratégie. Ces chiffres sont des exemples, pas des promesses : la faisabilité dépend du matériel, du réseau, du venue, du protocole et du budget.
- **Débit** : messages de marché par seconde en pointe (Mpps), ordres par seconde, taille des rafales.
- **Déterminisme** : taux de pics, latence maximale, comportement en cas de rafale ou de panne.
- **Fiabilité** : perte de messages tolérée ? reprise après crash ? réconciliation ? limites de risque ?
- **Coût** : cœurs, sockets, NIC, colocation, énergie, maintenance.

**Décomposer tick-to-trade** :

| Étage | Ce qui se passe | Sources de latence | Leviers |
|---|---|---|---|
| 1. Réseau physique | Fibre, switch, câblage, distance | Propagation (~5 µs/km dans la fibre), commutation | Colocation, câblage, switches à faible latence |
| 2. Réception NIC | DMA, classification, timestamp matériel | PCIe, pilote, buffers, coalescence | Kernel bypass, timestamps HW, polling, RSS/flow steering |
| 3. Décodage | Parsing du protocole (ITCH/OUCH, SBE, FIX binaire) | Branches, copies, allocations, cache | Parseur zéro-copie, messages mappés, décodage paresseux, pré-allocation |
| 4. Carnet / état | Mise à jour du carnet, indexation | Localité, taille des structures, cohérence | Structures compactes, pool, sharding, un écrivain par livre |
| 5. Signal / décision | Calcul du signal, règles, risque pré-trade | Calculs, branches, verrous, appels | Pré-calcul, branches prévisibles, pas d'allocation, vérification de risque en ligne minimale |
| 6. Émission | Encodage de l'ordre, envoi | Sérialisation, syscalls, confirmations | Encodage dans un buffer pré-alloué, `sendmmsg`/TX ring, contournement du noyau |
| 7. Confirmation | Ack, exécution | Aller-retour réseau | Mesure séparée ; ne pas confondre avec tick-to-trade |
| 8. Journalisation | Audit, persistance | I/O, copies, verrous | Hors hot path, buffer asynchrone, cœur dédié |

Le budget se construit **de bas en haut** : mesurez chaque étage sur votre plateforme, puis allouez des marges. Un budget théorique qui ne laisse aucune place aux rafales et aux IRQ est un budget faux. La latence de propagation réseau et les switches imposent souvent un plancher que le logiciel ne peut pas réduire ; l'objectif est de ne pas ajouter un ordre de grandeur au-dessus.

**Exemple de budget (illustratif, à remplacer par vos mesures)** : sur un chemin colocalisé avec kernel bypass, on peut viser quelques microsecondes pour la réception et le décodage, quelques microsecondes pour la décision, et quelques microsecondes pour l'émission, soit un tick-to-trade logiciel de l'ordre de 10-30 µs p99 avec des matériels et des implémentations maîtrisés. Sans kernel bypass, les syscalls, le noyau, les IRQ et les copies ajoutent souvent des dizaines à des centaines de microsecondes. Ces ordres de grandeur servent à discuter, pas à garantir.

## 10.2 Architecture de référence

**Principes** :

1. **Un thread propriétaire par flux de données** (par instrument, par livre ou par shard), épinglé sur un cœur isolé, avec ses buffers locaux NUMA.
2. **Pipeline par messages** : chaque étage reçoit des messages d'une file, les traite, transmet ; les files sont bornées et la politique de saturation est explicite (bloquer, abandonner, alerter).
3. **Chemins chaud et froid séparés** : le hot path ne fait que le strict nécessaire ; la persistance, la télémétrie, la réconciliation, les logs, les reprises et les calculs lourds sont hors du thread critique.
4. **Pré-allocation et pools** : tout est réservé, initialisé et touché au démarrage ; pas de `malloc`, `mmap`, `munmap`, `fork`, exceptions ou I/O dans le hot path.
5. **Zéro copie autant que possible** : les messages décodés pointent dans les buffers reçus ou dans des pools ; les copies sont mesurées et justifiées.
6. **Un écrivain par donnée** : les carnets et les positions sont mis à jour par un thread ; les autres reçoivent des mises à jour ou des snapshots.
7. **Simplicité du contrôle** : branches prévisibles, pas de chaînes de conditions complexes ni de virtualisation excessive sur le hot path ; les tables de dispatch et les fonctions en ligne peuvent aider, à condition de mesurer.
8. **Dégradation contrôlée** : si la file est pleine, si une donnée manque ou si un check de risque échoue, on sait quoi faire (rejeter l'ordre, passer en mode sûr, alerter) sans bloquer le pipeline.
9. **Reprise et cohérence** : journal d'entrée/sortie, numéros de séquence, snapshots, réconciliation des positions et des ordres ouverts ; la latence ne doit pas sacrifier la correction.
10. **Observabilité hors chemin** : métriques agrégées en mémoire (compteurs par cœur), exportées par un thread dédié ; traces échantillonnées, jamais de log synchrone dans le hot path.

**Kernel bypass ou pile noyau ?** Les technologies comme DPDK, AF_XDP (zéro-copie avec `XDP_TX`/`XDP_REDIRECT`), Solarflare/Onload, ef_vi, RDMA (RoCE) ou les modes de polling des pilotes permettent de réduire les interruptions et les copies. Elles ajoutent de la complexité, des contraintes matérielles (NIC compatible, IOMMU, huge pages, CPU pinnés) et des compétences d'exploitation. Pour beaucoup de cas, une pile noyau bien réglée (polling, IRQ steering, `io_uring`, `SO_BUSY_POLL`, buffer tuning) suffit ; le choix se fait par la mesure et la maîtrise opérationnelle, pas par la mode. Une architecture à base de FPGA ou de NIC programmable peut réduire encore, au prix d'un tout autre cycle de développement et de validation.

**Colocation et temps** : la distance au matching engine, le choix du fournisseur et du switch comptent souvent plus que des micro-optimisations logicielles. Synchronisez les horloges (PTP, GPS, PPS) et documentez la précision ; les timestamps matériels de la NIC et du switch aident à mesurer chaque segment. Attention aux dérives de fréquence et aux sauts d'horloge dans les mesures.

## 10.3 TP 6 — Audit serveur et budget tick-to-trade

**Objectif** : produire un rapport d'audit reproductible d'un serveur de test et un budget de latence tick-to-trade mesuré, avec les commandes et les résultats.

**Étape 1 — Inventaire matériel et firmware**.

```bash
lscpu
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
numactl -H
lspci -vvv | grep -E 'Ethernet|Network|InfiniBand' -A3
ethtool -i <if>
ethtool -k <if> | head
dmidecode -t bios -t system   # droits root
cat /proc/cmdline
uname -a
grep -i microcode /proc/cpuinfo | head -1
cat /sys/devices/system/cpu/vulnerabilities/*
```

Consignez : CPU (modèle, cœurs, SMT), sockets, nœuds NUMA, topologie NIC (PCIe attaché à quel socket/CCD), version BIOS/microcode, modèle NIC et pilote, options de boot, mitigations.

**Étape 2 — Configuration système**.

```bash
tuned-adm active 2>/dev/null || true
cpupower frequency-info | head -30
cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | sort | uniq -c
cat /sys/devices/system/cpu/intel_pstate/no_turbo 2>/dev/null
cat /sys/kernel/mm/transparent_hugepage/enabled
cat /sys/kernel/mm/transparent_hugepage/defrag
cat /proc/sys/kernel/numa_balancing
cat /proc/sys/vm/swappiness
cat /proc/meminfo | grep -E 'Huge|MemTotal|MemAvailable'
systemctl status irqbalance --no-pager 2>/dev/null | head
ps -eo pid,psr,cls,rtprio,comm --sort=-rtprio | head -20
```

Consignez les écarts par rapport à la politique cible (gouverneur, turbo, C-states, THP, NUMA balancing, swap, HugePages, IRQ, SMT).

**Étape 3 — Isolation et bruit**.

```bash
cat /sys/devices/system/cpu/isolated
cat /sys/devices/system/cpu/nohz_full
cat /proc/interrupts | head -20
cat /proc/softirqs | head -20
sudo cyclictest -t 1 -p 80 -a <cpu_isolé> -i 1000 -m -n -D 60
```

Consignez les IRQ/softirqs sur le cœur critique, la distribution de `cyclictest` (min/avg/max, nombre de pics), la présence de kthreads sur le cœur (`ps -eo psr,cls,comm | awk '$1==<cpu>'`).

**Étape 4 — Mesure du pipeline**. Utilisez une application de test ou votre service en mode simulation, instrumenté aux étapes clés (arrivée, décodage, décision, émission) avec des horodatages TSC ou `CLOCK_MONOTONIC_RAW`. Mesurez sur au moins 30 minutes, avec des charges calme, nominale et en rafale. Calculez p50, p99, p99.9, p99.99 et max par étage et de bout en bout. Vérifiez la coordinated omission.

```bash
perf stat -e cycles,instructions,branches,branch-misses,\
cache-misses,LLC-load-misses,dTLB-load-misses,context-switches,cpu-migrations \
taskset -c <cpu> ./pipeline_sim --duration 1800 --load nominal
```

**Étape 5 — Rapport**. Rédigez un document d'environ 2 à 4 pages avec :

- résumé exécutif : configuration, points forts, risques, écarts ;
- topologie et chemins (cœur ↔ NIC ↔ nœud mémoire ↔ consommateur) ;
- tableau de configuration (cible vs réel) ;
- budget de latence par étage avec valeurs mesurées et écarts/pics ;
- analyse des queues : causes identifiées, hypothèses restantes ;
- recommandations priorisées (impact vs effort), avec commandes de vérification ;
- limites : ce qui n'a pas été mesuré (VM, autre trafic, charge réelle, etc.).

**Critères de réussite** : le rapport est reproductible par un tiers avec les commandes fournies ; le budget est cohérent avec les mesures ; les risques (IRQ, throttling, NUMA, SMT, THP, dépendances) sont identifiés ; aucune optimisation n'est affirmée sans mesure.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| `dmidecode`/`ethtool` refusent | Droits insuffisants | Utiliser `sudo` sur machine de test ; ne pas élargir les droits en production |
| Budget incohérent avec mesures | Horodatages biaisés, étages mal définis, charge irréaliste | Revoir la définition des points de mesure, synchroniser les horloges, randomiser |
| Pics non expliqués | IRQ, throttling, hyperviseur, autre service | Corréler avec ftrace/turbostat/monitoring, isoler davantage |
| Impossible d'isoler (VM) | Hyperviseur, co-tenants | Documenter la limite, utiliser une machine physique pour les mesures de référence |
| Résultats non reproductibles | Fréquence, cache, charge de fond, ordre des tests | Fixer la fréquence, A/B/B/A, plusieurs runs, documenter l'environnement |

## 10.4 Exploitation et suite

**Déploiement** : versions reproductibles (binaire, bibliothèques, configuration, modèle de CPU, noyau, firmware), déploiement automatisé et testé, rollback, vérification post-démarrage (affinité, mlock, NUMA, THP, IRQ, horloge). Un serveur HFT redémarre rarement mais doit redémarrer proprement : scripts d'initialisation, pré-touch, warm-up, vérification des connexions et des séquences.

**Supervision** : indicateurs par cœur (latence, occupation, pertes, files), santé système (température, fréquence, throttling, erreurs NIC, drops), alertes sur dérives et seuils. Les métriques doivent être collectées **hors** des cœurs critiques (thread dédié, carte dédiée, push asynchrone) et leur coût mesuré. Les logs doivent être structurés, limités en volume et ne jamais contenir de secrets ; les journaux d'audit doivent être intègres et horodatés.

**Gestion des incidents** : procédures de désactivation, de passage en mode sûr, de réconciliation, de redémarrage et de post-mortem. Conserver les traces minimales nécessaires (échantillons, compteurs, journaux d' événements) sans stocker de données sensibles inutiles. Le temps passé à réagir à un incident peut coûter plus cher qu'une micro-optimisation.

**Pistes avancées** : FPGA/NIC programmable pour le parsing et le pré-traitement ; timestamps matériels ; kernel bypass ; tuning du bus et de la mémoire ; placement des IRQ et des flows ; ordonnancement `SCHED_DEADLINE` pour des tâches périodiques ; cohérence de bout en bout avec le risque et les référentiels. Chaque piste doit être justifiée par un gain mesuré et un coût opérationnel maîtrisé.

Le TP 6 clôt la partie pratique ; l'examen final propose des études de cas et des questions de synthèse. Les annexes regroupent glossaire, checklists, bibliographie et corrigés.

## 10.5 Vérifiez votre compréhension

1. Pourquoi un budget de latence doit-il être mesuré étage par étage plutôt que global ?
2. Quels éléments du hot path doivent être absolument pré-alloués ou pré-touchés, et pourquoi ?
3. Pourquoi la journalisation synchrone dans le thread critique est-elle une mauvaise idée ?
4. Quels compromis implique le kernel bypass, et comment décider s'il est pertinent ?
5. Pourquoi la colocation et le choix du switch peuvent-ils dominer les optimisations logicielles ?
6. Que doit contenir un rapport d'audit pour être reproductible ?

**Éléments de réponse**

1. Parce qu'un budget global ne dit pas où agir ; la décomposition identifie l'étage dominant, les pics et les leviers, et permet de valider chaque hypothèse par la mesure.
2. Buffers, files, structures de carnet, pools, pages de sortie, journaux ; pour éviter les défauts de page, allocations, `mmap`/`munmap`, TLB shootdowns, compaction et contention au moment critique.
3. Parce que l'I/O, les verrous, les copies et les syscalls introduisent des latences imprévisibles et bloquent le thread critique ; la journalisation doit être asynchrone, bufferisée, hors hot path, avec récupération et durabilité gérées séparément.
4. Il réduit les interruptions, copies et couches noyau, mais impose du matériel/pilotes compatibles, plus de complexité, des contraintes d'isolation (huge pages, IOMMU, CPU pinnés) et des compétences d'exploitation ; il se justifie par un gain mesuré et une maîtrise opérationnelle.
5. Parce que la latence de propagation et de commutation est un plancher physique que le logiciel ne peut pas réduire ; être plus proche du venue et sur un switch à faible latence peut dominer des gains de quelques microsecondes dans le code.
6. L'inventaire matériel/firmware, la configuration système, la topologie, les commandes exécutées, la charge et la durée, les résultats détaillés (distributions, compteurs), les limites et les recommandations, le tout daté et versionné.

> **À retenir**
> - **Un budget mesuré, pas une intuition** : chaque étage, chaque pic, chaque marge.
> - **Hot path minimal et pré-alloué** ; tout le reste (logs, supervision, persistance) sur des chemins et des cœurs dédiés.
> - **La correction et la reprise** font partie du système ; la latence ne justifie pas de perdre des messages ou de fausser les positions.
> - **Le réseau et la colocation** fixent souvent le plancher ; optimisez le logiciel en connaissance de cause.

# Examen final — CPU & HFT en pratique

**Durée conseillée** : 1 h 30 · **Sans documents** pour la partie 1, **avec documents et calculatrice** pour les parties 2 et 3. Les corrigés détaillés sont en **annexe E**.

**Barème indicatif** : partie 1 : 30 points ; partie 2 : 30 points ; partie 3 : 40 points. Seuil de réussite suggéré : 70/100. L'objectif n'est pas de mémoriser des commandes, mais de démontrer un raisonnement rigoureux : hypothèse, mesure, interprétation, décision, limites.

## Partie 1 — Questions de compréhension (30 points)

Répondez en 3 à 6 lignes par question, en justifiant.

1. **(3 pts)** Pourquoi une moyenne de latence de 20 µs avec un p99.9 de 5 ms est-elle incompatible avec un système HFT censé être déterministe ? Quelles métriques complémentaires suivriez-vous ?
2. **(3 pts)** Expliquez la *coordinated omission* dans un générateur de charge. Donnez un exemple concret où la distribution mesurée est flatteuse à tort.
3. **(3 pts)** Un compteur global est incrémenté par 8 threads sur 8 cœurs. Le débit s'effondre quand on passe de 1 à 8 threads. Expliquez le mécanisme matériel et proposez deux corrections.
4. **(3 pts)** Pourquoi `memory_order_relaxed` peut-il suffire pour `head`/`tail` dans un anneau SPSC, alors qu'il ne suffit pas pour publier les données d'un message ? Où placer les `release`/`acquire` ?
5. **(3 pts)** Un access pattern aléatoire sur 256 Mo a des `LLC-load-misses` élevés et des `dTLB-load-misses` élevés. Quels leviers actionnez-vous, dans quel ordre, et comment vérifiez-vous l'effet de chacun ?
6. **(3 pts)** Pourquoi `isolcpus=4-7` ne garantit-il pas qu'aucune IRQ n'arrive sur le CPU 4 ? Citez trois mécanismes concurrents et leur parade.
7. **(3 pts)** Expliquez le rôle de `nohz_full` et de `rcu_nocbs`. Pourquoi les deux sont-ils souvent configurés ensemble, et quel est le risque d'une configuration partielle ?
8. **(3 pts)** Vous constatez que la fréquence du serveur passe de 3,8 GHz à vide à 3,1 GHz sous charge continue, avec `core_throttle_count` qui augmente. Quelles sont les causes possibles et quelles décisions prenez-vous ?
9. **(3 pts)** Pourquoi un TLB shootdown peut-il provoquer un pic de latence sur un cœur isolé ? Citez deux opérations applicatives qui peuvent en déclencher un sans que le développeur y pense.
10. **(3 pts)** Un collègue propose de désactiver toutes les mitigations CPU pour « gagner 5 % » sur le serveur de production multi-clients. Rédigez une réponse argumentée en trois points.

## Partie 2 — Analyse et calcul (30 points)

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
| **Total mesuré** | **50 µs** | **63 µs** | **121 µs** | - |

1. **(4 pts)** Que pensez-vous de la somme des percentiles par étage par rapport au percentile du total ? Expliquez pourquoi elles diffèrent.
2. **(4 pts)** Le p99.9 de l'émission (20 µs) attire l'attention. Proposez une hypothèse et une expérience pour la vérifier. Quel indicateur système regarderiez-vous ?
3. **(4 pts)** L'exigence métier est un p99.9 de 100 µs pour le tick-to-trade logiciel. Proposez deux actions prioritaires et estimez leur effet attendu, sans promettre de chiffre ferme.

### Exercice 2.2 — Cache et cohérence (10 points)

Deux threads, sur deux cœurs physiques, traitent chacun leurs messages entrants. Chaque thread incrémente un compteur de messages dans un tableau `uint64_t counters[2]`, et tous les 1 000 messages, il met à jour un compteur partagé `std::atomic<uint64_t> total` avec `fetch_add(1, relaxed)`.

1. **(3 pts)** Identifiez les deux sources de contention et expliquez le mécanisme matériel pour chacune.
2. **(4 pts)** Proposez une structure de données et une stratégie de mise à jour qui éliminent ou réduisent fortement ces contentions, sans changer la sémantique globale (`total` doit refléter exactement le nombre de mises à jour, `counters[i]` le nombre de messages du thread i).
3. **(3 pts)** Comment vérifieriez-vous que votre correction a bien eu un effet, et quelles réserves auriez-vous sur la mesure ?

### Exercice 2.3 — First-touch et NUMA (8 points)

Un service démarre, alloue un buffer de 4 Go dans le thread principal épinglé sur le nœud 0, l'initialise, puis crée 4 threads de traitement épinglés sur les nœuds 0 et 1. En production, les threads du nœud 1 ont une latence mémoire plus élevée que les autres.

1. **(4 pts)** Expliquez le mécanisme et proposez trois corrections possibles avec leurs avantages et inconvénients.
2. **(4 pts)** Comment vérifieriez-vous le placement réel des pages avant et après correction ? Quelles commandes utilisez-vous, et quel indicateur vous paraît le plus fiable ?

## Partie 3 — Études de cas (40 points)

### Cas 1 — Le carnet qui « rame le vendredi soir » (20 points)

Un service de tenue de carnet traite les mises à jour d'un instrument très liquide. La latence p99.9 passe de 80 µs en journée à 2 ms lors des pics d'activité du vendredi soir. Le débit de messages est multiplié par 4 pendant ces pics. Le CPU par cœur montre des migrations, des context switches, des IRQ réseau concentrées sur les cœurs de traitement, et `perf stat` indique une hausse des `LLC-load-misses`, des `dTLB-load-misses` et des `page-faults`. `turbostat` montre la fréquence qui passe de 3,6 à 3,0 GHz. `/proc/interrupts` montre que l'IRQ de la NIC tombe sur le cœur 6, qui exécute aussi un des threads de carnet. Les buffers sont alloués dynamiquement avec `std::vector` qui grandit pendant la journée.

**Questions** :

1. **(6 pts)** Identifiez au moins cinq facteurs explicatifs distincts et classez-les par ordre de plausibilité. Justifiez.
2. **(7 pts)** Proposez un plan d'investigation ordonné, avec les commandes et les précautions pour ne pas perturber la production.
3. **(7 pts)** Proposez un plan d'action priorisé (correctifs à court terme, changements structurels, prévention), en précisant pour chaque action le gain attendu, le coût et le risque.

### Cas 2 — Le passage à 2 Mo qui ne tient pas ses promesses (20 points)

Une équipe active `MADV_HUGEPAGE` sur des buffers de 1 Go et observe une amélioration moyenne, mais des pics de latence imprévisibles de plusieurs millisecondes pendant les heures de forte activité. `khugepaged` tourne, `compact_stall` augmente, `/proc/vmstat` montre des `thp_fault_alloc` élevés et `numastat` montre des HugePages réparties inégalement entre les nœuds. Le système tourne dans un conteneur avec une limite mémoire, sur un nœud NUMA dont la mémoire est très fragmentée par d'autres services.

**Questions** :

1. **(5 pts)** Expliquez pourquoi les pages géantes peuvent améliorer la moyenne tout en dégradant la queue.
2. **(5 pts)** Pourquoi le contexte conteneur et la fragmentation rendent-ils le comportement de THP difficile à maîtriser ?
3. **(5 pts)** Comparez deux stratégies : (a) THP avec `MADV_HUGEPAGE` et pré-touche au démarrage, (b) pool hugetlbfs explicite. Avantages, inconvénients, prérequis opérationnels.
4. **(5 pts)** Rédigez une recommandation opérationnelle en cinq points maximum, incluant la mesure et le plan de rollback.

## Grille d'évaluation

| Critère | Insuffisant | Correct | Solide |
|---|---|---|---|
| Diagnostic | Affirmations sans mécanisme | Mécanismes corrects, hypothèses claires | Hiérarchise, relie les couches, identifie les limites |
| Mesure | Aucune métrique ou métrique inadaptée | Métriques pertinentes, protocole simple | Protocole contrôlé, queues, biais, coût de l'outil |
| Correction | Solution unique non justifiée | Plusieurs options, arbitrages | Décision argumentée, risque, réversibilité, prévention |
| Sécurité | Ignorée | Mentionnée | Intégrée aux arbitrages, pas de raccourci dangereux |
| Communication | Confus | Claire | Synthétique, priorisée, actionnable |

> **Consigne de correction** : toute réponse qui propose une optimisation sans mesure, ou qui désactive une protection de sécurité sans analyse de risque documentée, ne peut pas obtenir la note maximale sur le critère concerné.

# Annexe A — Glossaire

| Terme | Définition opérationnelle |
|---|---|
| **Acquire / Release** | Ordres mémoire C++ : `release` publie les écritures précédentes, `acquire` garantit que les écritures publiées sont visibles avant les accès suivants. |
| **Affinité (CPU)** | Contrainte imposant qu'un thread s'exécute sur un ensemble de CPU donnés (`sched_setaffinity`, `taskset`). |
| **Anneau (ring buffer)** | File circulaire de taille fixe ; en version SPSC, un seul producteur et un seul consommateur évitent les verrous. |
| **Backpressure** | Politique appliquée quand une file est pleine : bloquer, abandonner des messages, ralentir l'amont ou alerter. |
| **Bandwidth (bande passante mémoire)** | Débit de transfert entre mémoire et CPU ; à ne pas confondre avec la latence. |
| **Batch** | Regroupement de plusieurs messages ou opérations pour amortir un coût fixe (publication, syscall, branche). |
| **Bimodal** | Distribution de latence présentant deux modes (par exemple rapide et lent), souvent révélatrice d'un chemin alternatif ou d'un événement périodique. |
| **Branche imprévisible** | Branche dont le résultat ne peut être prédit par le prédicteur matériel, provoquant un vidage partiel du pipeline. |
| **Busy-poll** | Attente active d'un événement (paquet, message) sans dormir, pour supprimer le coût de réveil et d'ordonnancement. |
| **Cache line (ligne de cache)** | Unité de transfert des caches, généralement 64 octets sur x86 ; deux variables sur la même ligne peuvent se partager involontairement. |
| **C-state** | État de veille d'un cœur (C0 actif, C1 halt, C6 profond) ; plus l'état est profond, plus le réveil est lent. |
| **CCD / CCX** | Bloc de cœurs partageant notamment la LLC chez AMD ; la localité intra-CCD est meilleure. |
| **CFS / EEVDF** | Ordonnanceur Linux pour les tâches normales (`SCHED_OTHER`) ; EEVDF a succédé à CFS dans les noyaux récents. |
| **Cache cohérence** | Ensemble de protocoles (MESI, MOESI, etc.) garantissant une vue cohérente de la mémoire malgré les caches privés. |
| **Colocation** | Placement d'un serveur à proximité physique de l'infrastructure de marché (même centre de données, même cage). |
| **Compaction mémoire** | Réorganisation des pages pour former des blocs contigus (utile pour les huge pages) ; peut bloquer et créer des pics. |
| **Coordinated omission** | Biais de mesure où les événements retardés ou manqués ne sont pas comptés dans la distribution, ce qui flatte la queue. |
| **COW (copy-on-write)** | Copie paresseuse d'une page mémoire lors d'une écriture après `fork` ; provoque des défauts de page au premier accès. |
| **Déterminisme** | Propriété d'un système dont la latence reste bornée et reproductible malgré les perturbations ; jamais absolue sur un OS généraliste. |
| **DPDK / kernel bypass** | Bibliothèques ou modes permettant de piloter la NIC depuis l'espace utilisateur en contournant une partie de la pile noyau. |
| **False sharing** | Accès concurrents à des variables *différentes* situées sur la même ligne de cache, provoquant des invalidations mutuelles. |
| **First-touch** | Allocation physique d'une page au premier accès, sur le nœud NUMA du CPU qui écrit ; détermine le placement réel. |
| **Fréquence de base / boost** | Fréquence nominale garantie et fréquence maximale dynamique (turbo/boost), dépendante de la charge, de la température et des limites de puissance. |
| **Huge page (2 Mo / 1 Go)** | Page mémoire de grande taille qui réduit le nombre d'entrées TLB nécessaires et donc les TLB misses. |
| **HugeTLB / hugetlbfs** | Pool de pages géantes pré-réservées et mappées explicitement, plus déterministe que THP. |
| **Interrupt (IRQ)** | Signal matériel provoquant l'exécution d'un gestionnaire d'interruption sur un CPU ; déplaçable via l'affinité d'IRQ. |
| **IOMMU** | Unité de traduction des adresses DMA ; `iommu=pt` permet un mode passthrough pour certains périphériques. |
| **IPC (instructions par cycle)** | Rapport instructions/cycles ; utile mais ambigu (un IPC élevé peut refléter des cycles d'attente). |
| **Jitter** | Variation de la latence autour de sa valeur attendue ; la queue et le jitter comptent plus que la moyenne. |
| **Kernel bypass** | Voir DPDK / kernel bypass. |
| **LLC** | *Last-level cache*, souvent L3, partagé par plusieurs cœurs ; sa portée et son inclusivité varient selon le CPU. |
| **`mbind` / `set_mempolicy`** | Appels Linux fixant la politique NUMA d'une plage ou du thread (`MPOL_BIND`, `MPOL_PREFERRED`, `MPOL_INTERLEAVE`, etc.). |
| **MESI / MOESI** | Protocoles d'états de lignes de cache (Modified, Exclusive, Shared, Invalid, Owned). |
| **Mitigations** | Correctifs matériels/logiciels contre les attaques de type Spectre/Meltdown (KPTI, IBRS, retpoline, etc.) ; coût variable sur les transitions. |
| **`mlock` / `mlockall`** | Verrouillage de pages en RAM pour empêcher le swap et l'expulsion ; ne fixe pas le placement NUMA. |
| **mmap** | Projection d'un fichier ou de mémoire anonyme dans l'espace virtuel ; défauts de page et page cache possibles. |
| **NIC** | Carte réseau ; son placement PCIe, son pilote, ses files et son mode de polling/IRQ déterminent la latence d'ingestion. |
| **`nohz_full`** | Mode sans tick pour des CPU isolés exécutant un seul thread ; réduit les interruptions de timer. |
| **NPS / SNC** | Modes de découpage NUMA d'un socket (AMD NPS, Intel SNC) qui changent la granularité et les distances mémoire. |
| **NUMA** | Architecture mémoire non uniforme : chaque socket a ses contrôleurs et banques ; les accès distants sont plus lents. |
| **Page fault** | Exception déclenchée lors d'un accès à une page non mappée ou non résidente ; mineur (résidence à établir) ou majeur (I/O disque). |
| **Page walk** | Parcours des tables de pages par le matériel pour traduire une adresse virtuelle en l'absence d'entrée TLB. |
| **P-state / HWP** | État fréquence/tension ; HWP (Intel Speed Shift) permet au matériel de gérer les transitions plus finement. |
| **Percentile (p99, p99.9)** | Valeur en dessous de laquelle se situent 99 % / 99,9 % des observations ; mesure de la queue d'une distribution. |
| **Prefetch** | Chargement anticipé d'une ligne de cache, par le matériel (motifs réguliers) ou par instruction logicielle. |
| **`rcu_nocbs`** | Déport des callbacks RCU hors des CPU listés, pour éviter des réveils sur les cœurs isolés. |
| **RFO** | *Read For Ownership* : lecture d'une ligne en vue de l'écrire exclusivement, déclenchant l'invalidation des autres copies. |
| **SCHED_DEADLINE** | Classe d'ordonnancement Linux basée sur un budget d'exécution et une échéance par période. |
| **SCHED_FIFO** | Ordonnancement temps réel POSIX : un thread de priorité donnée s'exécute jusqu'à ce qu'il bloque ou cède à une priorité supérieure. |
| **SMT** | Simultaneous multithreading : deux threads logiques partagent les ressources d'un cœur physique. |
| **SPSC / MPMC** | Single-producer single-consumer / multi-producer multi-consumer : modèles de files concurrentes de complexités très différentes. |
| **Swap** | Espace d'échange sur disque ; indésirable pour un système à faible latence (défauts majeurs, latence imprévisible). |
| **TMA (top-down)** | Méthode d'analyse des compteurs CPU classant le temps en frontend, backend, bad speculation, retiring. |
| **THP** | *Transparent Huge Pages* : allocation automatique par le noyau de pages de 2 Mo lorsque c'est possible. |
| **Tick** | Interruption périodique de l'ordonnanceur ; `nohz`/`nohz_full` la suppriment sur les CPU inactifs ou isolés. |
| **TLB** | Cache matériel des traductions d'adresses ; sa portée est limitée, d'où l'intérêt des huge pages. |
| **TLB shootdown** | Invalidation des traductions TLB sur plusieurs cœurs via IPI après modification des tables de pages. |
| **TSC** | *Time Stamp Counter* x86, compteur de cycles ; utile pour mesurer, à condition de vérifier stabilité et synchronisation. |
| **Turbo / throttling** | Augmentation opportuniste de fréquence puis réduction sous contraintes thermiques/électriques ; source d'incertitude. |
| **`turbostat`** | Outil Intel mesurant fréquences réelles, C-states, consommation et températures. |
| **Uncore** | Partie du CPU hors cœurs (LLC, contrôleurs mémoire, interconnexions) ; sa fréquence influe aussi sur la latence. |
| **Volatile** | Qualificatif C/C++ empêchant certaines optimisations d'accès, mais sans garantie d'atomicité ni de synchronisation inter-threads. |
| **Warm-up** | Phase d'échauffement des caches, du TLB, du code et des files avant de mesurer ou de trader. |

# Annexe B — Checklists et modèles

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

# Annexe C — Bibliographie et sources primaires

Les sources primaires (manuels constructeurs, documentation du noyau, spécifications) priment sur les articles de blog, souvent datés ou simplifiés. Vérifiez toujours la version et la date.

## Manuels et documentation constructeur

- **Intel 64 and IA-32 Architectures Software Developer's Manual** (SDM), volumes 3A/3B/3C : pagination, caches, cohérence, MSR, performances. Publication et mises à jour régulières sur le site Intel Developer.
- **Intel Intrinsics Guide** : référence des instructions SIMD et des intrinsics ; utile pour le prefetch, les stores non temporels, `rdtscp`.
- **AMD64 Architecture Programmer's Manual**, volumes 1-3 : architecture, pagination, caches, `MONITOR`/`MWAIT`, MSR ; les modes NPS et la topologie EPYC sont aussi documentés dans les guides de tuning AMD (EPYC Tuning Guide, selon génération).
- **ARM Architecture Reference Manual** et *Arm Neoverse* tuning guides, pour les architectures ARM et le modèle mémoire faible.
- **Documentation des cartes réseau** (Mellanox/NVIDIA ConnectX, Intel E810, Solarflare/Xilinx Onload) : timestamps matériels, RSS/RFS, SR-IOV, VFIO, modes de polling ; les manuels et release notes du pilote sont la référence.

## Livres

- **Brendan Gregg**, *Systems Performance: Enterprise and the Cloud*, 2e édition, Pearson, 2020. Méthodologie USE, CPU, mémoire, réseau, outils Linux, traces.
- **Brendan Gregg**, *BPF Performance Tools*, Addison-Wesley, 2019. `bpftrace`, eBPF, traçage en production.
- **Ulrich Drepper**, *What Every Programmer Should Know About Memory*, 2007. Référence classique sur la hiérarchie mémoire, caches, cohérence, prefetch ; certaines parties (matériel, coûts) ont évolué depuis, mais les mécanismes restent utiles.
- **Agner Fog**, manuels de microarchitecture, optimisation C++ et instruction tables (agner.org/optimize). Très détaillés sur les caches, le pipeline et les latences d'instructions.
- **Denis Bakhvalov**, *Performance Analysis and Tuning on Modern CPUs*, 2020 (édition en ligne). Méthodes top-down, compteurs, étude de cas.
- **Anthony Williams**, *C++ Concurrency in Action*, 2e édition, Manning, 2019. Modèle mémoire, atomics, files, conception concurrente.
- **Maurice Herlihy, Nir Shavit**, *The Art of Multiprocessor Programming* : verrous, files concurrentes, consensus, algorithmes sans verrou.
- **Paul McKenney**, *Is Parallel Programming Hard, And, If So, What Can You Do About It?* : RCU, mémoire, concurrence, gratuit en ligne.
- **Daniel P. Bovet, Marco Cesati**, *Understanding the Linux Kernel* (éditions anciennes) : pour les mécanismes de pagination et d'ordonnancement, à compléter par la documentation récente du noyau.
- **Martin Kleppmann**, *Designing Data-Intensive Applications* : pour le contexte système distribué, la cohérence et les compromis, en complément.

## Documentation du noyau Linux et outils

- **Documentation du noyau** (`docs.kernel.org`) : `admin-guide/`, `scheduler/`, `vm/`, `trace/`, `RCU/`, `cputopology`, `isolcpus`, `nohz_full`, `cgroup-v2`, `damon`, `mm/`.
- **Pages de manuel** (man7.org) : `perf`, `numactl`, `numastat`, `taskset`, `chrt`, `sched(7)`, `membarrier(2)`, `mbind(2)`, `set_mempolicy(2)`, `mlock(2)`, `madvise(2)`, `mmap(2)`, `perf_event_open(2)`, `io_uring(7)`.
- **perf wiki** : tutoriels, événements, exemples `perf stat`, `perf record`, `perf c2c`, `perf mem`.
- **`trace-cmd` et `ftrace`** : documentation du noyau et pages de manuel ; `Documentation/trace/`.
- **`bpftrace`** : repository et documentation officielle (bpftrace), exemples de one-liners.
- **`iptraf-ng`/`ethtool`/`iproute2`/`ss`** : pages de manuel et documentation des distributions.
- **systemd** : `systemd.resource-control(7)`, `systemd.exec(7)` pour `LimitMEMLOCK`, `CPUAffinity`, `AllowedCPUs`, cgroups.

## Modèle mémoire et langages

- **ISO/IEC 14882 (C++)**, chapitre *Multi-threaded executions and data races* et `atomics` ; brouillons publics sur `eel.is/c++draft`.
- **cppreference.com** : `std::memory_order`, `std::atomic`, `std::atomic_thread_fence`, `std::jthread`, `std::barrier`, `std::latch` ; références pratiques mais vérifier le standard applicable.
- **Programmation Linux** : `man 7 pthreads`, `pthread_setaffinity_np`, `pthread_attr_setinheritsched`, `sched_setattr`, `sched(7)` ; `seccomp`, capabilities, `prctl`, pour les aspects sécurité et privilèges.
- **Go, Java, Rust** : les modèles mémoire de ces langages (Rust `std::sync::atomic`, `Ordering` ; Java JMM ; Go memory model) ne se transposent pas directement au C++ ; lisez les spécifications du langage utilisé.

## Articles et conférences

- **Gil Tene**, *How NOT to Measure Latency* (talk et articles associés) : coordinated omission, percentiles, mesure de la queue.
- **Paul E. McKenney**, articles et talks sur RCU, `nohz_full`, le déterminisme Linux et *real-time*.
- **Andreia Oportot / équipes performance Intel et AMD**, *tuning guides* Serveur, publications sur les topologies NPS, le cache et les interconnexions.
- **Brendan Gregg**, site et blog (brendangregg.com) : méthodologie, outils, études de cas.
- **LWN.net** : articles de fond sur l'ordonnancement (EEVDF), la mémoire, les cgroups, les noyaux temps réel ; bonne source pour comprendre les évolutions.
- **Papers de microarchitecture** : actes ISCA/MICRO/HPCA sur les caches, le prefetch, les TLB et les interconnexions ; pour aller au-delà des manuels constructeurs.
- **Blogs de places de marché et de fournisseurs HFT** : à lire avec prudence (contexte commercial, versions, matériel) ; utiles pour des ordres de grandeur et des retours d'expérience.

## Normes, sécurité et conformité

- **NIST SP 800-53 / 800-190** (sécurité des systèmes et des conteneurs) pour le vocabulaire de conformité ; **CIS Benchmarks** pour Linux et Kubernetes.
- **Documentation des vulnérabilités CPU** : `/sys/devices/system/cpu/vulnerabilities/`, notes constructeurs et noyau (Spectre/Meltdown, MDS, L1TF, Retbleed, etc.) ; les pages `Documentation/admin-guide/hw-vuln/` du noyau sont la référence d'exploitation.
- **PTP/IEEE 1588**, **NTP** : pour la synchronisation d'horloges et la mesure de bout en bout ; les documents de la NIC et du switch précisent les capacités de timestamping matériel.

> **Méthode de lecture** : quand un article et un manuel constructeur se contredisent, le manuel et la mesure sur le matériel cible priment. Notez la date, la version du CPU, du microcode, du noyau et des bibliothèques : une optimisation valable sur une génération peut être contre-productive sur la suivante.

# Annexe D — Formulaire, ordres de grandeur et aide-mémoire

## D.1 Ordres de grandeur (à vérifier sur votre matériel)

| Élément | Ordre de grandeur | Remarque |
|---|---|---|
| Cycle CPU à 3 GHz | ≈ 0,33 ns | 1 µs ≈ 3 000 cycles |
| L1 data | 4-6 cycles | taille typique 32-64 Ko |
| L2 | 12-18 cycles | 0,5-2 Mo |
| L3 / LLC | 40-80 cycles | 16-128 Mo, partagée |
| DRAM locale | 80-130 ns | ≈ 200-400 cycles |
| DRAM distante (NUMA) | 130-250 ns | selon interconnect |
| Ligne de cache x86 | 64 octets | parfois secteurs de 32 |
| Page standard | 4 Ko | 64 lignes de cache |
| Huge page | 2 Mo / 1 Go | TLB et pagination |
| Portée TLB 4 Ko | quelques Mo | ~1 500-2 000 entrées STLB |
| Portée TLB 2 Mo | plusieurs Go | ~2 000 × 2 Mo |
| TLB miss + page walk | dizaines à centaines de cycles | selon localité des tables |
| Propagation fibre | ≈ 5 µs/km | aller simple, indice ~1,47 |
| Changement de contexte | ~1-5 µs | variable, mitigations comprises |
| Appel système simple | ~0,1-1 µs | variable, KPTI/spectre |
| Ping-pong entre cœurs | dizaines à centaines de ns | intra-socket vs inter-socket |

## D.2 Formules utiles

- **Latence d'un étage** : $\Delta t = t_{\text{sortie}} - t_{\text{entrée}}$, mesurée avec la même horloge ou des horloges synchronisées.
- **Débit** : $D = N / \Delta T$ ; pour une file, $D \le 1 / (t_{\text{prod}} + t_{\text{cons}})$ en pipeline strictement séquentiel, davantage avec parallélisme.
- **Cycles par accès** : $C = (\text{TSC}_{\text{fin}} - \text{TSC}_{\text{début}}) / N_{\text{accès}}$, à fréquence TSC connue et stable.
- **Part de messages perdus** : $(N_{\text{émis}} - N_{\text{reçus}}) / N_{\text{émis}}$, à surveiller en cas de rafale.
- **Portée TLB approximative** : $\text{entrées TLB} \times \text{taille de page}$.
- **Temps de propagation** : $t \approx d / v$ avec $v \approx c / n$ dans la fibre ($n \approx 1,47$, soit ≈ 204 000 km/s, ≈ 4,9 µs/km).
- **Little's law** : $L = \lambda W$ (nombre moyen dans le système = débit × temps de séjour), utile pour dimensionner les files et détecter l'accumulation.
- **Capacité d'un anneau** : avec des indices monotones, nombre d'éléments = `head - tail` ; libre = `N - (head - tail)`. Attention au mod 2^64 en théorie.

## D.3 Aide-mémoire des commandes

**Topologie et matériel**

```bash
lscpu; lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE; lscpu -C
numactl -H; numastat; numastat -m; numastat -p <pid>
lstopo-no-graphics 2>/dev/null || lstopo
lspci -vvv | grep -i -E 'ethernet|network|infiniband' -A3
ethtool -i <if>; ethtool -k <if>; ethtool -l <if>; ethtool -x <if>
dmidecode -t bios -t system -t memory   # root
cat /proc/cmdline; uname -a
grep -m1 'model name' /proc/cpuinfo; grep -m1 microcode /proc/cpuinfo
```

**Affinité et ordonnancement**

```bash
taskset -pc <pid>; taskset -c 4-7 ./app
chrt -f -p 80 <pid>; chrt -f 80 ./app
sched_setaffinity(pid, ...); pthread_setaffinity_np(...)
ps -eo pid,psr,cls,rtprio,pcpu,comm --sort=-rtprio
cat /sys/devices/system/cpu/cpu4/topology/thread_siblings_list
cat /sys/devices/system/cpu/isolated; cat /sys/devices/system/cpu/nohz_full
```

**Fréquence, énergie, thermique**

```bash
cpupower frequency-info; cpupower frequency-set -g performance
cpupower idle-info; cpupower monitor
cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor | sort | uniq -c
cat /sys/devices/system/cpu/intel_pstate/no_turbo
cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference
turbostat --interval 1
cat /sys/class/thermal/thermal_zone*/temp
cat /sys/devices/system/cpu/cpu*/thermal_throttle/*_throttle_count
```

**Mémoire, NUMA, huge pages**

```bash
cat /proc/meminfo | grep -i -E 'mem|huge|swap'
cat /proc/sys/vm/overcommit_memory; cat /proc/sys/vm/swappiness
cat /proc/sys/kernel/numa_balancing
cat /sys/kernel/mm/transparent_hugepage/enabled; cat /sys/kernel/mm/transparent_hugepage/defrag
cat /proc/sys/vm/nr_hugepages; cat /proc/sys/vm/nr_overcommit_hugepages
grep -i huge /sys/devices/system/node/node*/meminfo
grep -E 'Vm|Hugetlb|AnonHuge|Rss' /proc/<pid>/smaps_rollup
cat /proc/<pid>/numa_maps
cat /proc/vmstat | grep -E 'thp_|compact|numa_|pgfault|pgmajfault'
```

**Interruptions et bruit**

```bash
cat /proc/interrupts; cat /proc/softirqs
cat /proc/irq/<n>/smp_affinity_list
systemctl status irqbalance
cyclictest -t 1 -p 80 -a 4 -i 1000 -m -n -D 60
trace-cmd record -e sched_switch -e sched_wakeup -e irq_handler_entry -e softirq_entry -- sleep 10
trace-cmd report
perf sched latency; perf sched timehist
```

**Mesure et profilage**

```bash
perf stat -e cycles,instructions,branches,branch-misses,cache-misses,LLC-load-misses,dTLB-load-misses,context-switches,cpu-migrations,page-faults -- taskset -c 4 ./app
perf record -F 999 -g --call-graph dwarf -- ./app; perf report --stdio
perf annotate --symbol=fn --stdio
perf c2c record -- ./app; perf c2c report --stdio
perf mem record -- ./app; perf mem report --stdio
strace -c -f ./app
bpftrace -e '...'
```

**Réseau et files**

```bash
ip -s link show <if>; ss -s; ss -tinp
ethtool -S <if> | head -50
cat /sys/class/net/<if>/queues/rx-*/rps_cpus; cat /sys/class/net/<if>/queues/tx-*/xps_cpus
sysctl net.core.busy_poll net.core.busy_read net.core.rmem_max net.core.wmem_max
```

**Sécurité et intégrité**

```bash
cat /sys/devices/system/cpu/vulnerabilities/*
dmesg -T | tail -50
journalctl -k --since '1 hour ago'
```

## D.4 Fichiers et paramètres clés

| Fichier / paramètre | Rôle |
|---|---|
| `/sys/devices/system/cpu/isolated` | CPU retirés de l'ordonnanceur général |
| `/sys/devices/system/cpu/nohz_full` | CPU en mode sans tick |
| `/sys/devices/system/cpu/cpu*/cpufreq/scaling_governor` | Governor de fréquence |
| `/sys/devices/system/cpu/intel_pstate/no_turbo` | Désactivation turbo Intel |
| `/sys/devices/system/cpu/cpu*/cpuidle/state*/` | États C et statistiques |
| `/sys/kernel/mm/transparent_hugepage/enabled` | Mode THP global |
| `/proc/sys/vm/nr_hugepages` | Pool de huge pages (ou par nœud) |
| `/proc/sys/kernel/numa_balancing` | Migration automatique NUMA |
| `/proc/sys/vm/swappiness` | Tendance au swap |
| `/proc/<pid>/smaps_rollup` | Résumé mémoire par mapping |
| `/proc/<pid>/numa_maps` | Placement NUMA détaillé |
| `/proc/interrupts`, `/proc/irq/*/smp_affinity_list` | IRQ et affinité |
| `/proc/vmstat` | Compteurs mémoire, THP, NUMA |
| `/sys/devices/system/cpu/vulnerabilities/` | Mitigations actives |

## D.5 Règles de décision rapides

- **Latence moyenne bonne, queue mauvaise** → chercher les événements périodiques/rares, l'isolation, les IRQ, la fréquence, la mémoire, la mesure (coordinated omission).
- **CPU bas mais latence haute** → attente (verrou, I/O, réveil, réseau) ou mauvaise mesure ; corréler scheduling/block/net.
- **Cache misses élevés** → vérifier la localité, la taille des structures, le false sharing (`perf c2c`), le prefetch, le THP/TLB.
- **TLB misses élevés** → huge pages, accès aléatoire, portée du TLB, first-touch NUMA.
- **Pics après démarrage** → défauts de page, allocations, compaction/khugepaged, warm-up incomplet.
- **Dégradation progressive** → fuite, fragmentation, fréquence/thermique, file qui grossit, logs.
- **Résultats instables** → bruit, ordonnancement des essais, charge de fond, hyperviseur ; randomiser et répéter.

# Annexe E — Corrigés des TP et de l'examen

> **Avertissement sur les corrigés de TP** : les valeurs numériques exactes dépendent du CPU, du microcode, du noyau, de la charge et de la configuration. Les corrigés donnent la **démarche**, les **ordres de grandeur attendus** et les **pièges** ; un TP est réussi si la mesure est reproductible et l'explication cohérente, pas si le chiffre correspond à un exemple.

## E.1 TP 1 — Banc de mesure de latence et histogramme

**Attendu** : un programme qui mesure une opération (par exemple un accès mémoire ou un traitement de message) sur un grand nombre d'itérations, avec :

- horodatage par `rdtscp` ou `clock_gettime(CLOCK_MONOTONIC_RAW)`, jamais `gettimeofday` pour les durées ;
- stockage des échantillons dans un tableau pré-alloué (pas de `vector::push_back` non réservé pendant la mesure), ou histogramme à buckets logarithmiques pour limiter la mémoire ;
- suppression des optimisations par `asm volatile` sur le résultat ou impression d'une somme de contrôle ;
- calcul des percentiles exacts sur les échantillons ou à partir de l'histogramme, avec la définition précise (plus petite valeur telle que p % des observations soient ≤, ou interpolation — précisez) ;
- échauffement, affinité fixe, nombre d'itérations suffisant (par exemple 10⁶ à 10⁷), plusieurs runs.

**Résultats attendus** : latence faible et étroite si l'opération tient en cache ; si l'on fait un accès aléatoire sur 256 Mo, la distribution s'élargit (cache/TLB misses, DRAM). Un histogramme logarithmique montre la queue ; comparer la moyenne et p99.9.

**Coordinated omission** : un générateur qui attend la fin du traitement avant d'envoyer l'événement suivant (boucle fermée) ne mesure que les événements traités à temps. Pour la mettre en évidence, ajoutez un générateur qui envoie à intervalle fixe (boucle ouverte) et comparez les distributions. Corrigez en horodatant l'heure d'arrivée prévue et l'heure de fin réelle, en incluant les événements en retard/abandonnés.

**Pièges** : résolution du TSC et fréquence variable (vérifier `constant_tsc`/`nonstop_tsc`) ; migration de thread (épingler) ; coût de l'horodatage inclus dans la mesure (mesurer le coût d'une paire d'horodatages sur un banc) ; boucle supprimée par le compilateur ; cache chaud faussant une mesure « à froid ».

## E.2 TP 2 — Cache, alignement et false sharing

**False sharing** : par construction, `Counters { atomic<uint64_t> a, b; }` place `a` et `b` sur la même ligne de 64 octets (deux `atomic<uint64_t>` = 16 octets, et l'objet est généralement aligné sur 8 ou 16). Deux threads sur deux cœurs physiques écrivent donc dans la même ligne : chaque `fetch_add` doit obtenir la propriété exclusive, invalide la ligne chez l'autre, et provoque des transferts en ping-pong. Le facteur de ralentissement dépend du CPU et de la fréquence des écritures ; l'écriture à chaque itération maximise le effet.

**Correction** : `struct alignas(64) Pad { atomic<uint64_t> v{0}; }; struct Fixed { Pad a, b; };` (vérifier `sizeof(Fixed) % 64 == 0` ou ajouter du padding). La version alignée supprime le partage ; le temps par incrément se rapproche du coût d'un `lock xadd` local. Avec `perf c2c`, la version non alignée montre des `HITM` sur la ligne concernée, la version alignée non.

**Localité** : pour un tableau de `Entry` de 64 octets, chaque accès touche une ligne distincte. Pour des tailles de quelques Ko à quelques Mo, les accès tiennent dans L1/L2/L3 ; au-delà de la LLC, les latences augmentent fortement (DRAM). Les paliers correspondent aux tailles de cache données par `lscpu -C` ; ils sont flous à cause de l'associativité, du prefetch et des TLB.

**Accès aléatoire** : les LLC misses augmentent (chaque accès est un miss si la région dépasse largement la LLC), et les TLB misses aussi. Le prefetch matériel ne détecte pas une permutation aléatoire. Un prefetch logiciel sur l'indice suivant (connu à l'avance dans le cycle) peut réduire la latence si la distance est bien choisie : trop tôt, la ligne est évincée ; trop tard, elle n'est pas prête. Il ne réduit pas le nombre de misses, il en cache la latence derrière du travail.

**Pièges** : threads sur le même cœur physique (SMT) → pas de cohérence entre cœurs, faux négatif ; compteurs suffisamment utilisés ; mesure dominée par le coût du `thread::join` si trop peu d'itérations ; compilateur qui vectorise ou supprime.

## E.3 TP 3 — TLB : 4 Ko, 2 Mo et 1 Go

**Attendu** : un parcours de cycle aléatoire sur des entrées de 64 octets (une par ligne), avec un nombre d'accès suffisant (plusieurs millions) pour dominer le surcoût de construction. En 4 Ko, quand la région dépasse la portée du TLB (quelques Mo à dizaines de Mo pour les pages de 4 Ko), les `dTLB-load-misses` augmentent et la latence par accès aussi. En 2 Mo (THP ou hugetlbfs), le nombre d'entrées TLB nécessaires chute d'un facteur ~512 : la latence est plus basse et plus stable sur les grandes régions. En 1 Go, pour les très gros buffers, la pagination disparaît pratiquement.

**Vérifications** : `grep -E 'AnonHugePages|HugetlbPages' /proc/<pid>/smaps_rollup` ; `/proc/meminfo` (`HugePages_Total/Free`, `AnonHugePages`), `/sys/kernel/mm/hugepages/`, compteurs `dTLB-load-misses` et `dtlb_load_misses.walk_completed` (noms variables). Pour THP, vérifier `enabled` et `defrag` ; une région non alignée ou trop fragmentée peut ne pas obtenir de huge page. Pour hugetlbfs, le `mmap` échoue si le pool est vide ou si la taille n'est pas un multiple de 2 Mo ; il faut mapper avec `MAP_HUGETLB | MAP_HUGE_2MB` et pré-toucher/populate.

**NUMA** : `numactl --cpunodebind=0 --membind=1` force un accès distant ; la latence et les compteurs montrent la pénalité. Vérifier la répartition des huge pages par nœud (`/sys/devices/system/node/node*/meminfo`) ; une page géante allouée sur le nœud distant ne réduit pas la latence NUMA.

**Pièges** : mesure sur une région trop petite (tout tient dans le TLB) ; THP non appliqué (compaction, alignement, mode `never`) ; pool hugetlb insuffisant ; pré-toucher sans vérifier le placement ; confondre réduction des TLB misses et réduction des cache misses (les deux se cumulent).

## E.4 TP 4 — NUMA, first-touch et politiques

**First-touch naïf** : le thread principal sur le nœud 0 alloue et initialise ; toutes les pages sont sur le nœud 0. Le thread du nœud 1 lit des pages distantes : latence plus élevée, bande passante réduite et compteurs NUMA `numa_hit`/`numa_miss` (ou `numastat`) côté nœud 1. `numastat -p <pid>` le confirme.

**Correction par first-touch local** : chaque thread alloue, initialise et utilise ses propres buffers ; ses pages sont sur son nœud. C'est la solution la plus simple et la plus robuste pour des buffers par thread. Pour des buffers partagés, appliquer `mbind`/`set_mempolicy` **avant** le premier toucher, ou utiliser une politique par défaut (`MPOL_BIND`) sur le thread allocateur. `MPOL_BIND` avec `MPOL_MF_STRICT` échoue si la mémoire ne peut être placée sur le nœud demandé : comportement souhaitable pour ne pas obtenir silencieusement une page distante, mais il faut gérer l'échec.

**`MPOL_PREFERRED`** : tolère le repli sur un autre nœud ; pratique si le nœud préféré peut être saturé, mais la localité n'est pas garantie. **`MPOL_INTERLEAVE`** : bande passante agrégée, latence et placement variables ; rarement pour un buffer critique unique.

**Vérifications** : `numastat -p`, `/proc/<pid>/numa_maps` (nœud et nombre de pages par mapping), `numastat -m`, `smaps_rollup` pour les huge pages. `numa_maps` est le plus direct pour vérifier mapping par mapping ; attention à la lecture (les compteurs peuvent être agrégés et évoluer).

**Pièges** : pages déjà touchées avant `mbind` → l'effet peut être partiel sans `MPOL_MF_MOVE` ; `numa_balancing` qui remigre ; cgroup cpuset qui restreint les nœuds ; pool hugetlb global non réparti ; mémoire du nœud cible insuffisante.

## E.5 TP 5 — Isolation, bruit et IRQ

**Sans isolation** : `cyclictest` montre des pics plus élevés et plus fréquents, surtout en VM. L'ordonnanceur, les IRQ, les timers et les kthreads peuvent s'exécuter sur le cœur choisi.

**Avec isolation** : `isolcpus=2-7`, `nohz_full=2-7`, `rcu_nocbs=2-7`, `irqaffinity=0-1` et C-states limités réduisent généralement les pics et la latence maximale. Vérifiez dans `/proc/cmdline` que les paramètres sont actifs, dans `/sys/devices/system/cpu/isolated` et `nohz_full` que les CPU sont bien listés, et dans `/proc/interrupts` que les IRQ ne tombent plus sur le cœur critique. `ps -eo pid,psr,cls,rtprio,comm` vérifie les kthreads.

**Busy-poll vs réveil** : un thread qui poll supprime la latence de réveil et de scheduling, mais occupe le cœur. `cyclictest` avec `-m -n` dort entre les échéances ; il mesure la latence de réveil, pas le busy-poll. Pour comparer, écrivez un petit programme qui échange des messages entre deux cœurs (Module 8) et mesurez aller-retour et latence de bout en bout.

**Sources de bruit à identifier** : tick résiduel, IRQ mal routée, `irqbalance` qui déplace, kthreads (`rcu*`, `ksoftirqd`, `watchdog`, `migration`), timers, SMT (thread frère actif), hyperviseur (steal), fréquence/C-states, thermique, mémoire (khugepaged, compaction), TLB shootdowns. Utilisez `ftrace`/`trace-cmd` ou `perf sched` pour corréler les pics avec les événements.

**Pièges** : VM/cloud (l'hyperviseur domine, l'isolation est partielle) ; modifications GRUB non appliquées ; `irqbalance` réactivé au redémarrage ; `nohz_full` sans `rcu_nocbs` ; `isolcpus` sans affinité explicite des threads ; attentes irréalistes (Linux n'est pas un RTOS dur sans préparation spécifique).

## E.6 TP 6 — Audit et budget tick-to-trade

**Attendu** : un rapport structuré, reproductible, comprenant :

- inventaire matériel/firmware (CPU, microcode, BIOS, topologie NUMA, NIC, pilotes, PCIe, IOMMU, SMT, NPS/SNC) ;
- configuration système cible vs réelle (governor, turbo, C-states, THP/huge pages, swap, `numa_balancing`, isolation, IRQ, mitigations) ;
- mesures de bruit (`cyclictest`) et placement (IRQ, kthreads, affinité, NUMA) ;
- budget par étage (réception, décodage, carnet, décision, émission) avec p50/p99/p99.9/p99.99/max, durées, charges, coordinated omission ;
- analyse : causes probables des queues, limites de la mesure, risques (thermique, IRQ, fragmentation, dépendances) ;
- recommandations priorisées et vérifiables, avec rollback.

**Points de correction** : un budget qui somme des percentiles par étage pour obtenir un percentile global est faux ; le total doit être mesuré de bout en bout. Un rapport sans charge/durée/version n'est pas reproductible. Un audit qui ne mentionne pas la sécurité (mitigations, BIOS, BMC, IOMMU, accès) est incomplet. Les mesures doivent indiquer l'incertitude et les facteurs non contrôlés (VM, trafic de fond, fréquence).

---

## E.7 Corrigé de l'examen — Partie 1

1. **Moyenne vs queue** : la moyenne est dominée par le cas courant ; p99.9 à 5 ms signifie qu'un événement sur mille subit un retard de 5 ms, ce qui peut faire manquer une opportunité, déclencher un rejet ou un risque. Pour un HFT, la queue et le jitter déterminent la performance et le risque. Métriques : p50, p99, p99.9, p99.99, max, histogramme, taux d'événements en retard/perdus, latence par étage, nombre de pics par heure, stabilité dans le temps.

2. **Coordinated omission** : dans une boucle fermée, le générateur attend la réponse avant d'envoyer la requête suivante ; si le système ralentit, le générateur ralentit aussi et n'envoie pas les requêtes qui auraient dû s'accumuler. La distribution mesurée exclut donc les retards subis par les requêtes « manquées ». Exemple : un service qui traite normalement en 100 µs mais bloque 100 ms une fois par seconde ; un générateur qui attend chaque réponse ne verra qu'une latence de 100 µs pour les requêtes traitées et sous-estimera fortement la latence subie par un flux à débit constant. Correction : générateur à cadence fixe (boucle ouverte), horodatage de l'échéance prévue et de la fin réelle, comptage des requêtes en retard/abandonnées.

3. **Compteur global** : tous les threads écrivent la même ligne ; chaque `fetch_add` est un RMW qui exige la propriété exclusive, invalide la ligne chez les autres cœurs et provoque des transferts de cohérence ; le débit s'effondre. Corrections : (a) compteurs par cœur/shard dans des lignes séparées (`alignas(64)`), agrégés périodiquement hors du hot path ; (b) réduire la fréquence de mise à jour (batch), ou remplacer le compteur partagé par des messages vers un thread propriétaire.

4. **Relaxed dans un anneau SPSC** : `head` et `tail` sont des indices de synchronisation ; le producteur écrit les données puis fait `head.store(n, release)`, le consommateur fait `head.load(acquire)` avant de lire les données. Les indices `tail`/`head` internes peuvent être lus en `relaxed` quand leur rôle ne publie pas de données : par exemple, le producteur lit `tail` en `acquire` pour vérifier l'espace (ou `relaxed` si la seule conséquence est un faux « plein » temporaire, sans danger), et le consommateur met à jour `tail` avec `release` pour que le producteur ne réutilise pas un emplacement avant que la lecture soit terminée. Les données elles-mêmes ne doivent jamais être publiées par un simple `relaxed`. En résumé : `release` sur la publication de `head` et sur la libération de `tail` ; `acquire` en face ; `relaxed` pour les lectures d'indices dont la course est bénigne (faux plein) et les opérations internes.

5. **Accès aléatoire 256 Mo** : ordre des leviers : (1) réduire l'empreinte/améliorer la localité (structures compactes, pré-calcul, tri par adresse, batch) ; (2) huge pages (THP `MADV_HUGEPAGE` ou hugetlbfs) pour réduire les TLB misses, avec pré-touch et vérification ; (3) prefetch logiciel si les indices suivants sont connus à l'avance (par exemple parcours d'un cycle avec next) ; (4) vérifier le placement NUMA (mémoire locale) et l'isolation ; (5) éventuellement paralléliser sur plusieurs cœurs pour la bande passante, si le débit le permet. Vérifier chaque étape avec `perf stat` (`LLC-load-misses`, `dTLB-load-misses`), `smaps_rollup`, et la latence par accès. Attention : les huge pages réduisent les TLB misses mais pas les cache misses ; le prefetch réduit la latence apparente mais pas le nombre de misses.

6. **`isolcpus` et IRQ** : `isolcpus` retire les CPU de l'ordonnanceur général mais ne déplace pas les IRQ, les timers, les kthreads, ni les IPI. Mécanismes : (a) IRQ de la NIC routée sur le cœur isolé → `irqaffinity`, `smp_affinity_list` des IRQ, désactiver/configurer `irqbalance`, RSS/XPS ; (b) tick/timers → `nohz_full` et vérification des tâches résiduelles ; (c) kthreads RCU/migration/watchdog → `rcu_nocbs`, affinité, `irqaffinity`, `nohz_full` ; (d) IPI de TLB shootdown et `membarrier` → éviter les modifications de mapping, `fork`, `munmap` sur les cœurs critiques ; (e) NMI/watchdog → paramètres noyau si approprié, en gardant une supervision externe.

7. **`nohz_full` et `rcu_nocbs`** : `nohz_full` arrête le tick sur les CPU listés quand un seul thread y tourne, ce qui supprime les interruptions de timer périodiques ; mais RCU peut encore réveiller ces CPU pour exécuter des callbacks. `rcu_nocbs` déporte ces callbacks sur des kthreads dédiés, permettant au CPU isolé de rester sans tick. Une configuration partielle (nohz_full sans rcu_nocbs) laisse des réveils RCU et des ticks reprendre ; à l'inverse, `rcu_nocbs` seul ne supprime pas le tick. Vérifier la cohérence avec la version du noyau et `rcu_nocb_poll` selon les cas.

8. **Fréquence qui baisse sous charge** : causes possibles : limite de puissance (PL1/PL2, PPT), throttling thermique (ventilation, pâte, température ambiante), configuration BIOS (profil énergétique), governor/HWP qui ajuste, turbo désactivé ou limité par le nombre de cœurs actifs, limite de courant, bug/erreur de capteur. Décisions : mesurer `turbostat` (fréquence, PkgWatt, Temp, throttle counts), vérifier BIOS/refroidissement, fixer governor `performance`, plafonner/désactiver turbo pour la stabilité, vérifier les limites de puissance, documenter la fréquence soutenue et refaire les tests à chaud ; si la charge réelle nécessite plus de performance, envisager un refroidissement supérieur ou un matériel plus adapté. Ne pas se contenter de désactiver les alertes.

9. **TLB shootdown** : invalidation des traductions sur d'autres cœurs via IPI ; même un cœur isolé reçoit l'IPI s'il a le mm actif. Opérations applicatives : `munmap`/libération de gros blocs (retour au système, allocateur qui rend la mémoire), `mprotect` (changement de droits), `mremap`, `fork`/`clone` de processus, `madvise` qui modifie le placement ou le repliement (par exemple `MADV_DONTNEED`/`MADV_FREE`/`MADV_COLLAPSE`), chargement/déchargement de bibliothèques (`dlopen`), croissance de pile, etc. En HFT : pré-allouer, éviter les mappings dynamiques, séparer les threads qui modifient les mappings.

10. **Désactiver les mitigations pour 5 %** : (1) le serveur est multi-clients, donc les données et le code d'autres clients peuvent être exposés ; une attaque Spectre/Meltdown exploitant un cœur partagé peut lire des données sensibles, et le risque juridique/sécuritaire dépasse un gain de 5 % ; (2) une décision de ce type doit être une exception documentée, limitée à un serveur strictement dédié et isolé, après analyse de risque, test des performances réelles (le gain de 5 % est souvent une estimation) et validation sécurité ; (3) l'alternative est de réduire les transitions (moins d'appels système, polling, batching) et d'optimiser le hot path, ce qui peut apporter un gain supérieur sans exposer les données. Refuser la désactivation globale en production multi-clients.

## E.8 Corrigé de l'examen — Partie 2

### Exercice 2.1

1. Les percentiles ne s'additionnent pas : le p99.9 du total n'est pas la somme des p99.9 de chaque étage, car les événements qui atteignent la queue de plusieurs étages ne sont pas les mêmes. La somme des p99 donne une borne pessimiste (inégalité de Boole) : la probabilité qu'un étage au moins dépasse son p99.9 est au plus la somme des probabilités (ici quelques 0,1 % × 6), mais les dépassements peuvent être corrélés (un pic réseau peut aussi ralentir l'émission). Le total mesuré (121 µs) est supérieur à la somme des p99 (63 µs) et inférieur à la somme des p99.9 (121 µs — ici égal par coïncidence), ce qui illustre qu'il faut mesurer le total de bout en bout.

2. Hypothèse : l'émission attend une entrée dans le TX ring ou une complétion, ce qui dépend de la congestion réseau, du débit d'émission, de la taille du ring ou d'un backpressure du venue. Expérience : instrumenter le temps d'attente d'une entrée dans le TX ring, la taille du ring, le nombre de complétions en attente, le débit d'émission, corréler avec les pics ; vérifier `ethtool -S`, `ip -s link`, les drops, la latence de la NIC, la charge du cœur et les IRQ. Regarder aussi si le p99.9 augmente avec le taux d'émission (test en paliers) et si agrandir le TX ring ou changer la politique de backpressure réduit la queue (au prix de la mémoire et du risque de rafale).

3. Actions prioritaires possibles : (a) traiter l'émission (ring plus grand, backpressure explicite, éviter l'attente synchrone, vérifier le débit et les drops) — c'est le p99.9 le plus élevé (20 µs) ; (b) traiter le décodage (12 µs p99.9 pour 3 % de messages optionnels) en prévoyant un chemin rapide pour les messages courants et un chemin lent hors critique, ou en pré-traitant ces attributs ; (c) vérifier la décision (15 µs p99.9) pour des branches imprévisibles, des calculs ou des allocations cachées. Estimation : réduire l'émission de 20 à 10 µs et le décodage de 12 à 4 µs pourrait ramener le p99.9 total autour de 90-100 µs, mais c'est à mesurer ; ne pas promettre sans expérience contrôlée. Le p50 (50 µs) est dominé par la propagation (40 µs) : le plancher physique est déjà à 40 µs, donc la marge logicielle est limitée.

### Exercice 2.2

1. Deux sources : (a) `counters[2]` : deux `uint64_t` contigus (16 octets) sur la même ligne de cache, chaque thread écrit le sien → false sharing, invalidations mutuelles ; (b) `total` atomique partagé : tous les 1 000 messages, les deux threads font un `fetch_add` sur la même ligne → true sharing et RMW (lock), coût de cohérence à chaque mise à jour, même avec `relaxed`.

2. Structure : `struct alignas(64) PaddedCounter { uint64_t messages = 0; uint64_t pending = 0; };` par thread, sur des lignes séparées. Chaque thread incrémente son compteur local (non atomique, car un seul écrivain), et accumule ses mises à jour dans `pending` ; quand `pending` atteint un seuil (par exemple 1000), il publie vers `total` avec `fetch_add(pending, relaxed)` puis remet `pending` à 0. L'incrément local n'a pas besoin d'atomicité ; `total` reflète exactement le nombre de mises à jour (chaque message contribue une fois, par lots). Pour `counters[i]`, un seul thread l'écrit : pas besoin d'atomic ; le lecteur externe doit le lire avec précaution (ou via un snapshot/synchronisation), mais l'écrivain n'a pas de contention. Si chaque thread doit être lu sans synchronisation, utiliser un `std::atomic<uint64_t>` local `relaxed` dans la ligne du thread, avec `alignas(64)`, ce qui reste sans contention.

3. Vérification : mesurer le débit et la latence avant/après, `perf stat` (cycles, instructions, cache misses), `perf c2c` (HITM sur les compteurs et sur `total`). Réserves : le gain dépend du taux de publication (tous les 1 000 messages) et du nombre de threads ; un seuil trop élevé retarde la visibilité de `total` (si un lecteur externe en a besoin en temps réel) et peut sous-compter en cas de crash (il faut accepter ou journaliser les `pending` non publiés) ; le benchmark ne représente pas forcément la charge réelle ; l'alignement augmente l'empreinte mémoire.

### Exercice 2.3

1. Mécanisme : le buffer est alloué et initialisé par le thread du nœud 0 → toutes les pages sont sur le nœud 0 (first-touch). Les threads du nœud 1 font des accès distants, plus lents et en bande passante réduite. Corrections : (a) **first-touch local** : chaque thread alloue et initialise sa portion de buffer (ou ses propres buffers) ; simple, robuste, mais nécessite un découpage clair et un buffer par thread ou des plages disjointes ; (b) **politique explicite** : `mbind`/`set_mempolicy` `MPOL_BIND` sur le nœud cible avant le toucher ; garantit le placement, mais peut échouer si la mémoire du nœud est insuffisante ; `MPOL_PREFERRED` tolère le repli ; (c) **interleave** : `MPOL_INTERLEAVE` entre nœuds, ou répartition manuelle avec deux buffers ; plus simple à certains égards mais latence et placement variables, rarement idéal pour un flux critique unique ; (d) déplacer les threads de traitement sur le nœud 0 (changer l'affinité) si le buffer doit rester unique ; (e) utiliser des pools par thread et un allocateur NUMA-aware.

2. Vérifications : `numastat -p <pid>` (pages par nœud, hit/miss), `/proc/<pid>/numa_maps` (nœud et nombre de pages par mapping, détaillé), `numastat -m` (global), `smaps_rollup` pour les huge pages. Le plus fiable pour un buffer donné est `numa_maps` (ou `move_pages` avec `MPOL_MF_MOVE`/`get_mempolicy` dans un test), car il montre le placement par région ; `numastat` donne une vue agrégée. Comparer avant/après correction et vérifier que `numa_balancing` n'a pas remigré les pages.

## E.9 Corrigé de l'examen — Partie 3

### Cas 1 — Le carnet qui « rame le vendredi soir »

1. Facteurs plausibles, par ordre décroissant (discutable, une justification cohérente est acceptée) :
   - **Charge et files** : débit ×4, files qui s'allongent, backpressure, latence d'attente (même si le CPU n'est pas à 100 %, un étage peut saturer).
   - **IRQ sur le cœur 6** : la NIC partage un cœur avec un thread de carnet → interruptions, softirqs et contention de cache sur le hot path.
   - **Migrations et context switches** : threads non épinglés ou mal isolés, scheduler qui déplace, caches froids à chaque migration.
   - **Allocations dynamiques** : `std::vector` qui grandit pendant la journée → réallocations, copies, défauts de page, `mmap`/`munmap`, fragmentation ; les `page-faults` le confirment.
   - **Pression mémoire et THP/TLB** : `LLC-load-misses` et `dTLB-load-misses` élevés, croissance des structures, fragmentation, THP qui ne s'applique pas ou qui se replie (`khugepaged`/compaction), TLB shootdowns.
   - **Fréquence/throttling** : baisse de 3,6 à 3,0 GHz sous charge → plus de cycles pour le même travail, latence accrue ; thermique/limite de puissance ou configuration.
   - **Bruit système** : `kswapd`, `kcompactd`, `khugepaged`, RCU, logs, sauvegardes, autres services, co-tenants (VM).
   - **Mesure** : coordinated omission ou instrumentation qui fausse la queue (moins probable si le problème est métier réel, mais à vérifier).

2. Plan : (a) qualifier la métrique et vérifier la coordinated omission/les logs ; (b) collecter hors hot path : latence par étage sur 30 min, CPU par cœur, `perf stat` court, `turbostat`, `/proc/interrupts`, `softirqs`, `numastat`, `/proc/vmstat`, `smaps_rollup`, `pressure` ; (c) vérifier affinité/IRQ (lecture seule) : `taskset -pc`, `/proc/irq/*/smp_affinity_list`, `ps -eo psr,cls,comm`, `systemctl status irqbalance` ; (d) identifier les corrélations horodatées entre pics et événements (IRQ, page faults, THP, throttling, sauvegardes) via `trace-cmd`/`bpftrace` ciblé à faible échantillonnage, ou logs ; (e) analyser le code : où `std::vector` grandit, où des verrous/allocations/I/O existent, branchement etc. ; (f) formuler des hypothèses et tester sur un banc reproduisant la charge ×4 (pas en production), une modification à la fois ; (g) documenter et mesurer l'effet. Précautions : ne pas lancer `perf record` lourd ni `strace` en continu sur le hot path en production ; limiter la fréquence ; utiliser des agrégats ; préserver les journaux ; prévoir une fenêtre et un rollback.

3. Plan d'action : **court terme** : router l'IRQ NIC hors du cœur 6 (ou déplacer le thread), épingler les threads et vérifier l'affinité, pré-allouer/réserver les buffers du carnet, désactiver les allocations dynamiques dans le hot path, vérifier governor/fréquence/refroidissement. **Structurel** : pools par cœur, `std::vector` remplacé par des buffers pré-dimensionnés et réutilisés, découpage du carnet par instrument/shard avec un écrivain par donnée, files SPSC, placement NUMA et huge pages pré-touchées, isolation des cœurs et IRQ, séparation du logging et de la supervision sur des cœurs dédiés, monitoring des files et backpressure. **Prévention** : tests de charge ×4 en pré-production, budget de latence par étage, alertes sur p99.9, revue des allocations dans le hot path, checklist de déploiement, suivi thermique/fréquence. Pour chaque action : gain attendu (qualitatif ou estimation mesurée), coût (dev/ops/matériel), risque (complexité, régression, sécurité) ; prioriser les actions à fort impact et faible risque (IRQ, affinité, pré-allocation) avant les refontes.

### Cas 2 — Le passage à 2 Mo qui ne tient pas ses promesses

1. Les pages géantes réduisent le nombre d'entrées TLB et donc les TLB misses en moyenne, d'où l'amélioration moyenne. Mais THP peut nécessiter une **compaction** ou un repliement par `khugepaged` au moment où la mémoire est fragmentée ou sous pression ; ces opérations bloquent ou consomment du CPU et créent des pics. De plus, une page géante peut être scindée (`mprotect`, `munmap` partiel) puis reformée, générant des TLB shootdowns et de la variabilité. Les `compact_stall` et `thp_fault_alloc` élevés confirment ce mécanisme. Enfin, la répartition inégale des HugePages entre nœuds peut créer des accès distants.

2. Le conteneur impose une limite mémoire : le noyau ne peut pas compacter au-delà de la limite, le reclaim et la fragmentation sont plus fréquents, et les pages géantes THP consomment 2 Mo contigus qui peuvent être difficiles à obtenir dans un cgroup sous pression ; `khugepaged` et `kcompactd` peuvent intervenir plus souvent, et les défauts de page / l'OOM sont plus proches. La fragmentation par d'autres services sur le même nœud NUMA rend l'obtention de blocs contigus de 2 Mo plus difficile et variable. Le `MADV_HUGEPAGE` ne garantit pas l'allocation immédiate en 2 Mo ; le comportement dépend du mode THP, de `defrag`, de l'alignement, de la politique NUMA et de la pression.

3. Stratégie (a) THP + `MADV_HUGEPAGE` + pré-touche : simple, transparent, pas de pool à dimensionner, mais soumise à compaction/khugepaged, à la fragmentation, aux limites du cgroup et à la variabilité ; prérequis : mode `madvise`, alignement, pré-touch au démarrage, surveillance de `compact_stall`/`thp_*`, accepter un risque de pics ou utiliser `MADV_COLLAPSE` au démarrage. Stratégie (b) hugetlbfs : pages pré-réservées, pas de compaction à la demande, placement NUMA contrôlable, latence plus prévisible ; inconvénients : dimensionnement statique/overcommit, épuisement du pool, gestion par nœud, échec d'allocation si pool vide, moins flexible dans un conteneur (le pool est global ou par nœud, pas par cgroup, et nécessite des privilèges/configuration hôte). Prérequis : réserver les pages au boot, répartir par nœud, mapper/toucher localement, surveiller `HugePages_Free`, documenter la procédure. Pour un système HFT dédié, (b) est souvent préféré pour la prévisibilité ; pour une plateforme conteneurisée mutualisée, (a) avec précautions ou des buffers plus petits peut être plus pragmatique, à condition de mesurer la queue.

4. Recommandation : (1) mesurer la queue et les événements (`compact_stall`, `thp_fault_alloc`, `khugepaged`, `numastat`, `smaps_rollup`) sur 24 h et par nœud ; (2) pré-toucher et `MADV_COLLAPSE` les buffers au démarrage, éviter les cycles d'allocation/libération et les modifications de mapping ; (3) si la queue reste inacceptable, passer à un pool hugetlbfs dédié, réservé par nœud, avec pré-touch et vérification au démarrage, ou réduire la taille des buffers pour limiter la pression ; (4) ajuster les limites du cgroup et la marge mémoire, surveiller `pressure/memory` et OOM ; (5) documenter le rollback (retour à THP/`never`, libération du pool, redémarrage contrôlé) et valider sur une charge représentative avant généralisation.
