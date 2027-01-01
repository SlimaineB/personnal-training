# Module 1 — Latence, débit et déterminisme

> [← Chapitre 0](01-preliminaires.md) · [Index](README.md) · [Module 2 →](03-module-2-microarchitecture.md)

## 📖 Leçon du jour

Tu vas apprendre à **mesurer ce qui compte vraiment** dans un système de trading à très faible latence : non pas une moyenne rassurante, mais la **distribution** des temps de traitement, surtout sa queue (p99, p99.9, p99.99, max) et sa **régularité** (jitter). Nous allons décomposer la chaîne *tick-to-trade*, distinguer débit, latence et déterminisme, apprendre à convertir des cycles en nanosecondes sans se tromper d'horloge, construire une baseline reproductible, puis réaliser le **TP 1** : un banc de mesure qui produit un histogramme exploitable.

**Durée** : 4 h · **Prérequis** : Linux, notions de C/C++ et de réseau · **TP associé** : TP 1.

> 💡 **Idée clé** : Un système peut être excellent en moyenne et **perdre de l'argent** parce que 0,1 % de ses ordres partent trop tard. En HFT, la moyenne ne dit presque rien : la queue de distribution est le produit.
>
> Toutes les durées citées sont des **ordres de grandeur** à remplacer par tes mesures.

---

## 🛣️ L'analogie du prof : le péage autoroutier

Imagine un péage autoroutier. Ajouter des voies augmente le **débit** : plus de voitures par minute. Mais si un camion bloque une voie pendant une minute, les voitures arrivées à ce moment subissent une **latence de queue** que la moyenne horaire ne montre pas. Le **déterminisme**, c'est la régularité du temps de passage : un péage qui traite chaque voiture en 10 secondes est plus prévisible qu'un péage qui en traite dix en 1 seconde puis bloque tout pendant 90 secondes, même si les deux ont la même moyenne.

Le *tick-to-trade* est le trajet complet de la voiture, de la barrière d'entrée (message de marché reçu par la NIC) à la sortie (ordre envoyé à la bourse). Chaque tronçon a son temps typique et ses embouteillages ; un budget en médianes ne garantit rien sur le pire jour de pluie. Et la **loi de Little** est la loi de la file d'attente : si le service ralentit alors que les voitures arrivent au même rythme, la file s'allonge jusqu'à saturer le parking.

---

## 1.1 Pourquoi la latence gagne

Dans un marché électronique, la valeur d'une information décroît avec le temps. Un signal qui prédit un mouvement de prix pendant quelques microsecondes ne vaut rien s'il est exploité après la disparition de l'opportunité. Pour un teneur de marché, être plus lent qu'un concurrent signifie :

- **perdre la file d'attente** (*queue position*) : le prix affiché n'est plus le vôtre en premier, donc vous ne recevez pas l'exécution au moment où le marché bouge ;
- **subir la sélection adverse** : vos ordres sont exécutés précisément quand le prix va contre vous, parce que les acteurs plus rapides ont déjà annulé ou décalé les leurs ;
- **laisser fuir l'alpha** : un signal d'arbitrage ou de *momentum* se périme en quelques dizaines de microsecondes.

La compétition n'est donc pas seulement « qui a le meilleur modèle », mais **qui traite l'événement le plus tôt, avec le moins de variance**. Un système dont la latence médiane est de 2 µs mais qui produit des pics à 80 µs une fois par minute perdra sur les moments qui comptent : les pics arrivent justement lors des rafales de marché, des changements de volatilité et des événements réseau.

Le mécanisme économique est simple. Le carnet d'ordres d'une bourse est un objet **séquentiel** : les messages sont horodatés et traités dans un ordre total par le *matching engine*. À un niveau de prix, la priorité est d'abord le temps d'arrivée, puis éventuellement le volume. Deux participants qui envoient un ordre au même prix à 3 µs d'intervalle n'ont pas une chance « presque égale » : le premier est dans la file, le second attend derrière. Quand un ordre de marché arrive, les teneurs plus rapides annulent leur quote avant que le prix ne traverse ; le plus lent voit son ordre exécuté au moment où le prix devient défavorable. C'est pourquoi on raisonne en **distribution conditionnelle aux moments actifs** : la latence pendant une rafale compte davantage que celle d'un marché calme, et un percentile global mélangeant les deux peut masquer le comportement critique.

La latence a deux composantes à optimiser séparément :

1. **La latence centrale** (médiane, p50) : le coût moyen du chemin critique — instructions, accès mémoire, appels système, copies.
2. **La queue de latence** (p99, p99.9, p99.99, max) et le **jitter** : les événements rares et non déterministes — interruption, page fault, migration de tâche, compaction mémoire, TLB shootdown, contention de verrou, changement de fréquence, contention de bande passante.

> ⚠️ **Piège — optimiser la moyenne** : un benchmark qui affiche « latence moyenne : 1,8 µs » ne dit rien sur la queue. On peut améliorer sa moyenne en supprimant du travail sur les cas fréquents tout en dégradant les pics (par exemple en déclenchant des réveils du noyau ou des allocations sur les cas rares). Publie toujours une distribution, au minimum p50, p99, p99.9 et max, avec le nombre d'échantillons et la durée de la mesure.

---

## 1.2 La chaîne tick-to-trade

Le chemin critique type d'un système de trading se décompose en étages. Les durées sont des ordres de grandeur à remplacer par tes mesures ; elles servent à raisonner sur les budgets.

```mermaid
flowchart LR
    N["1. NIC + PCIe + DMA"] --> K["2. Bypass ou pile réseau"]
    K --> P["3. Parseur"]
    P --> O["4. Carnet d'ordres"]
    O --> S["5. Stratégie"]
    S --> R["6. Risque pré-trade"]
    R --> E["7. Émission"]
    E --> NIC["8. Ring TX vers NIC"]
    style N fill:#e8f1fb,stroke:#1d4ed8
    style K fill:#e8f7f1,stroke:#047857
    style P fill:#e8f7f1,stroke:#047857
    style O fill:#fff7e8,stroke:#9a5b06
    style S fill:#fff7e8,stroke:#9a5b06
    style R fill:#fdecec,stroke:#b91c1c
    style E fill:#f3e8ff,stroke:#6b21a8
    style NIC fill:#f3e8ff,stroke:#6b21a8
```

Chaque frontière est un point de mesure potentiel : avant/après un ring buffer, à l'entrée et à la sortie du parseur, avant et après la décision. Un **budget tick-to-trade** se construit de bas en haut :

| Étage | Budget cible (exemple) | Poste de latence dominant | Levier principal |
|---|---|---|---|
| NIC / PCIe / DMA | 300-800 ns | latence PCIe, traitement NIC, coalescence | régler la NIC, le polling, la localité |
| Pile réseau / bypass | 200-700 ns | interruptions, copies, syscalls | kernel bypass, busy polling, IRQ sur le bon cœur |
| Décodage | 150-500 ns | accès mémoire, branches, format | parseur sans allocation, données compactes |
| Carnet | 200-800 ns | cache misses, pointeurs, contention | structures compactes, localité, sharding |
| Stratégie | 100-1000 ns | calcul, branches, appels | code droit, pas d'allocation, pas de lock |
| Risque | 50-300 ns | accès partagés, atomicité | état local, règles bornées |
| Émission + NIC | 300-800 ns | encodage, ring, porte, PCIe | émission directe, batching maîtrisé |

La somme d'un budget réaliste se situe souvent entre **1 et 5 µs** pour un chemin critique très optimisé, et entre **10 et 100 µs** pour un système classique en espace utilisateur avec pile noyau. Les acteurs les plus rapides descendent sous la microseconde sur certaines étapes grâce à du matériel dédié (FPGA, NIC intelligente), mais le coût d'ingénierie et de validation croît brutalement.

📐 **[Schéma : l'échelle des latences et le budget tick-to-trade](diagrams/anatomie-latence.svg)**

**Exemple chiffré.** Supposons un chemin kernel bypass sur un serveur colocalisé : réception NIC et DMA 350 ns, polling et désencapsulation 250 ns, décodage binaire 300 ns, mise à jour du carnet 450 ns, décision de stratégie 200 ns, contrôle de risque 100 ns, encodage et émission 350 ns. La somme des médianes vaut **2 000 ns**, soit 2 µs. Ce chiffre n'est pas la latence p99 : chaque étage a sa propre queue. Si la mise à jour du carnet rate la LLC dans 1 % des cas et coûte alors 2 µs de plus, et si le décodage subit un défaut de page ou une IRQ à 5 µs une fois sur mille, le p99 du chemin complet se situe plutôt autour de **5 à 8 µs**, et le p99.9 peut dépasser **20 µs**. Les queues ne s'additionnent pas linéairement, et un même événement (migration de page, rafale de marché) peut dégrader plusieurs étages à la fois. Pour dimensionner un SLA, mesure la distribution **par étage** sur la même charge, puis vérifie empiriquement la distribution de bout en bout.

La **loi de Little**, $L = \lambda W$, donne un second outil de raisonnement. Si un flux de 100 000 messages par seconde traverse un étage dont le temps de séjour moyen est de 20 µs, le nombre moyen d'éléments en cours vaut $100\,000 \times 20\cdot10^{-6} = 2$. Si la latence double à cause d'une contention, le nombre en vol double à débit constant ; si le débit entrant reste le même alors que le service ralentit, la file croît au rythme de la différence entre arrivées et départs. Un buffer dimensionné pour « le débit moyen » sans marge de latence se remplit donc pendant les rafales ; une fois plein, la politique de rejet ou de blocage détermine la perte.

**Débit ou latence ?** On ne peut pas maximiser les deux au même moment. Le *batching* (traiter 10 paquets à la fois) améliore le débit et l'efficacité CPU mais ajoute l'attente du dernier paquet du lot. Le *busy polling* réduit la latence de réveil mais consomme un cœur entier et de l'énergie. En HFT, on privilégie la latence **bornée** et le débit **suffisant** : traiter un flux soutenu sans construire de files qui explosent en cas de rafale.

---

## 1.3 Les métriques qui comptent

### Distribution et percentiles

Soit une série de $N$ mesures de latence triées $t_{(1)} \le \dots \le t_{(N)}$. La **médiane** est $t_{(N/2)}$, le **p99** est la valeur en dessous de laquelle 99 % des mesures tombent, le **p99.9** la valeur à 99,9 %, etc. Le maximum seul est fragile (un seul échantillon aberrant peut le déplacer), mais un maximum proche du p99.99 signale une queue lourde structurelle.

| Métrique | Ce qu'elle raconte | Piège |
|---|---|---|
| Moyenne | Coût moyen | Masque complètement les pics |
| p50 | Comportement typique | Rassure à tort sur les rafales |
| p99 / p99.9 | Expérience des pires instants fréquents | Nécessite assez d'échantillons pour être stable |
| p99.99 / max | Événements rares : OOM, compaction, IRQ | Très sensible au volume et à la charge |
| Écart-type | Dispersion globale | Suppose une distribution gaussienne, faux ici |
| Jitter | Variation d'une mesure à l'autre ou de l'intervalle entre événements | Sensible à la définition utilisée |

**Combien d'échantillons ?** Pour estimer un p99.9 de façon raisonnable, il faut au moins **plusieurs milliers** d'observations, idéalement des dizaines de milliers. Un p99.99 stable demande des **centaines de milliers** d'échantillons sur des heures. Pour un quantile $q$, le nombre d'observations attendues au-dessus du seuil est $N(1-q)$ :

| $N$ | $q$ | Observations attendues dans la queue | Lecture |
|---:|---:|---:|---|
| 500 | 0,999 | 0,5 | le « p99.9 » est le 1er ou 2e pire : c'est le hasard |
| 10 000 | 0,999 | 10 | ordre de grandeur de la queue visible, estimation encore bruitée |
| 1 000 000 | 0,999 | 1 000 | estimation solide ; quelques exceptions ne déplacent plus le seuil |

Si tu mesures 500 ordres, le p99.9 tombe sur la première ou la deuxième pire valeur : tu ne mesures pas le p99.9, tu mesures le hasard. En pratique, les percentiles élevés ne sont pas des propriétés intrinsèques du code mais des **statistiques d'échantillon** : publie toujours $N$, la durée de la fenêtre, la charge et le seuil exact de troncature éventuelle. Si tu tronques les latences à 1 ms dans l'histogramme, dis-le, car cela change la lecture de la queue.

### Le *coordinated omission*

Le biais appelé **coordinated omission** se produit quand le système est ralenti par une pause et que la mesure « saute » les événements qui auraient dû arriver pendant cette pause. Exemple classique : un générateur envoie une requête toutes les **100 µs pendant 10 secondes**, soit **100 000 requêtes**, et attend la réponse avant d'envoyer la suivante. Une pause de **10 ms** survient : pendant cette pause, **100 échéances** ne sont jamais émises. Le système enregistre 99 900 requêtes à latence normale et **une seule** requête à 10 ms. Sur 100 000 échantillons, le p99.9 correspond aux 100 observations les plus élevées : avec la mesure biaisée, une seule valeur élevée est disponible et le seuil estimé reste proche des latences normales, alors qu'une mesure corrigée produirait **100 échantillons à 10 ms** et placerait le p99.9 dans cette queue. Le biais peut déplacer le p99.9 d'un **facteur plusieurs** sans qu'aucune requête n'ait été perdue.

La correction consiste à mesurer en **boucle ouverte** (générer ou recevoir à intervalle planifié) et à enregistrer pour chaque échéance l'**heure prévue** et l'**heure réelle** : la latence corrigée est l'heure de fin moins l'heure prévue, et les échéances manquées produisent des échantillons de latence élevée même si aucune requête n'a été envoyée. En production, l'horodatage matériel du NIC et l'horodatage applicatif donnent deux points fiables ; le reste est une estimation de la file d'attente.

### Latence de service, latence d'attente, latence de bout en bout

- **Latence de traitement** : temps CPU entre le début et la fin d'une fonction (par exemple le parseur). Utile pour optimiser un étage, insuffisante pour juger l'expérience.
- **Latence d'attente** : temps passé dans une file avant d'être traité. C'est ici que le batching, le manque de cœurs ou une pause GC/logging se voient.
- **Latence de bout en bout** : de l'événement externe (timestamp NIC à l'entrée de la bourse) à l'effet externe (timestamp NIC de sortie ou acquittement bourse). C'est la seule qui compte pour le P&L, mais elle exige une horloge comparable entre les points.

---

## 1.4 Mesurer des nanosecondes

### TSC : le compteur de cycles de référence

Sur x86, le **Time Stamp Counter** (`rdtsc`) est un compteur 64 bits incrémenté à une **fréquence constante** (`constant_tsc`, `nonstop_tsc`). Ce n'est pas le nombre de cycles du cœur à chaque instant : il suit une fréquence de référence, alors que le cœur peut turboter ou changer de fréquence. Pour convertir des ticks TSC en nanosecondes, on mesure la fréquence TSC une fois au démarrage, ou on récupère la valeur dans `/proc/cpuinfo` / `dmesg`.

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

`rdtsc` peut être réordonné par le processeur autour de la charge mesurée ; `lfence` avant/après ou `rdtscp` limite ce réordonnancement, et `rdtsc` n'est pas une barrière de mémoire complète. Pour des intervalles de quelques nanosecondes, la précision est mauvaise ; pour des fonctions de centaines de cycles, elle est excellente. Le coût de `lfence` et `rdtscp` est de l'ordre de **quelques dizaines de cycles** : pour une fonction de 200 cycles, l'instrumentation peut représenter **10 à 30 %** du temps mesuré. Mesure le coût d'une paire vide (`begin(); end();`) et soustrais-le, ou évite d'instrumenter chaque itération.

**TSC et fréquence du cœur.** Un cœur qui tourne à 3,8 GHz exécute environ **1,52 cycle cœur par tick TSC** si le TSC est à 2,5 GHz ; à 2,2 GHz, **0,88**. Un même code de 1 000 cycles cœur dure **263 ns à 3,8 GHz** et **455 ns à 2,2 GHz** ; exprimé en ticks TSC à 2,5 GHz, il mesure respectivement **658** et **1 138 ticks**. `perf stat` distingue `cycles` (cycles du cœur) et `ref-cycles` (fréquence de référence) : leur rapport indique la fréquence relative. Si le governor change de fréquence pendant la mesure, tes résultats deviennent incomparables : pour les benchmarks, fixe la fréquence ou verrouille le governor (Module 7), et documente la fréquence réelle (`turbostat`).

### Horloge monotone et horodatage matériel

`clock_gettime(CLOCK_MONOTONIC_RAW, ...)` est implémenté via **vDSO** : pas d'appel système, mais un coût de l'ordre de **15-30 ns** et une précision dépendante de la source d'horloge. Pour le P&L et la corrélation avec la bourse, la référence est l'**horodatage matériel** : NIC avec PTP, commutateurs et horloges de bourse. Soigne alors la synchronisation (PTP, `phc2sys`, vérification de l'offset et de la dérive) et sache **quel** timestamp est pris (avant/après la désérialisation, à la sortie du PHY, etc.).

**Le coût de l'instrumentation** : écrire un timestamp dans un tableau à chaque événement ajoute un accès mémoire, parfois un défaut de cache, et peut changer le comportement du code. En production, on échantillonne, on agrège dans des compteurs par cœur, ou on enregistre dans un ring buffer dédié à un cœur de télémétrie. En benchmark, on peut mesurer chaque itération mais on vérifie que le résultat ne dépend pas de la mesure (comparer avec/sans instrumentation).

---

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

**Protocole minimal** : (1) isoler la machine de toute charge non nécessaire ; (2) épingler le processus de mesure et la cible sur des cœurs dédiés ; (3) fixer la fréquence ou mesurer la fréquence à chaque run ; (4) faire un warmup suffisant pour charger le code et les données ; (5) alterner A/B (A, B, A, B, ou A/B/B/A) pour annuler la dérive thermique et les effets de cache ; (6) répéter le run et publier la variabilité entre runs ; (7) conserver les histogrammes bruts.

```mermaid
flowchart TD
    A["Définir la métrique et le point de mesure"] --> B["Isoler et épingler sur un cœur"]
    B --> C["Fixer ou mesurer la fréquence"]
    C --> D["Warm-up du code et des données"]
    D --> E["Mesurer N échantillons en boucle ouverte"]
    E --> F["Trier et calculer p50, p99, p99.9, max, jitter"]
    F --> G["Alterner A/B/B/A et répéter"]
    G --> H["Publier N, charge, dispersion, histogrammes bruts"]
    style A fill:#e8f1fb,stroke:#1d4ed8
    style B fill:#e8f7f1,stroke:#047857
    style C fill:#e8f7f1,stroke:#047857
    style D fill:#fff7e8,stroke:#9a5b06
    style E fill:#fff7e8,stroke:#9a5b06
    style F fill:#fdecec,stroke:#b91c1c
    style G fill:#f3e8ff,stroke:#6b21a8
    style H fill:#f3e8ff,stroke:#6b21a8
```

Le **warm-up** n'est pas une formalité : au premier passage, le code et les données froides paient des défauts de page, des remplissages de TLB, des chargements de lignes dans L1/L2/L3 et l'entraînement des prédicteurs de branche. Sur un banc de 20 000 itérations, les premières centaines d'itérations peuvent être **deux à dix fois plus lentes** et contaminer le p99 si elles sont incluses. Le nombre d'itérations de chauffe doit couvrir au moins la taille des structures utilisées et laisser les préfetcheurs se stabiliser. Inversement, un warm-up trop long peut masquer une pathologie réelle (allocation paresseuse qui ne se produit qu'au premier événement) : si la production inclut des démarrages à froid ou des reprises après incident, mesure aussi ce cas séparément.

L'alternance A/B/B/A répond à un autre biais : la fréquence et la température dérivent au cours d'une session, et un run A toujours en premier peut sembler plus rapide grâce à un turbo plus élevé ou des caches plus propres. Compare toujours la **dispersion entre runs** à l'écart que tu cherches à mesurer : un gain de 5 % sur un banc dont la variabilité inter-runs est de 10 % n'est pas démontré. Pour les microbenchmarks, publie au minimum la médiane, le p99 et l'écart entre le meilleur et le pire run ; en production, conserve les histogrammes bruts pour recalculer les percentiles et détecter une dérive de distribution.

> ⚠️ **Piège — le banc qui mesure le banc** : un benchmark qui alloue dynamiquement, écrit sur stdout, fait des appels système ou mesure avec une horloge coûteuse sur chaque événement mesure surtout le coût de son instrumentation. Vérifie que la latence observée ne s'effondre pas quand tu retires l'instrumentation, et que l'ordre de grandeur est cohérent avec le nombre d'instructions et les accès mémoire attendus.

---

## 1.6 TP 1 — Banc de mesure de latence et d'histogramme

**Objectif** : écrire un petit banc qui mesure la latence d'une fonction et produit un histogramme en percentiles, sur un cœur épinglé.

### Étape 1 — Préparer la machine

Vérifie la topologie et la fréquence :

```bash
lscpu -e
cat /proc/cmdline
cpupower frequency-info | head -30
taskset -pc $$
```

Note un cœur isolé (par exemple le CPU 4) que tu utiliseras pour le banc. Pour un premier TP, contente-toi d'épingler le processus avec `taskset -c 4` ; l'isolation complète sera vue au Module 6.

> 🛠️ **Commande** : `lscpu -e` et `taskset -pc $$` vérifient la topologie et l'affinité courante (lectures non destructives). `cpupower frequency-info` et `cat /proc/cmdline` documentent la fréquence et les paramètres de boot avant toute mesure. Pour un run propre, vérifie ensuite `turbostat --show Bzy_MHz` et `perf stat -e cycles,ref-cycles`.

### Étape 2 — Écrire et compiler le banc

Le programme suivant mesure une fonction de hachage ou une somme de tableau, collecte des milliers d'échantillons et imprime un résumé en percentiles ; juste après, nous verrons comment le transformer en histogramme logarithmique.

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

Compile et exécute :

```bash
g++ -O3 -march=native -std=c++20 bench.cpp -o bench
taskset -c 4 ./bench
taskset -c 4 ./bench
```

### Lecture pas à pas du programme

- `begin()` / `end()` : lisent le compteur TSC avec une barrière `lfence` avant et un `rdtscp` partiellement sérialisant à la fin. On obtient un **delta en ticks TSC**, pas en cycles du cœur.
- `work(...)` : la boucle est volontairement **dépendante** (`x` réinjecté à chaque itération) et `noinline` empêche le compilateur de la fondre dans `main`. `1099511628211ULL` est le multiplicateur du checksum FNV-1a, classique pour illustrer une chaîne de dépendances.
- `data(4096, ...)` : 4 096 `uint64_t`, soit 32 Kio — de quoi tenir dans L1d/L2 et faire réagir le banc quand tu changes la taille.
- `for (int i = 0; i < 2000; ++i) ... // warmup` : charge le code et les données avant de mesurer, pour que le p99 ne soit pas dominé par les premiers défauts de cache et de TLB. Ces itérations ne sont pas enregistrées.
- `for (size_t i = 0; i < N; ++i)` : enregistre **20 000** échantillons, un par appel de `work`. Le résultat `x` est réinjecté pour empêcher le compilateur de supprimer le travail.
- `std::sort(samples.begin(), samples.end())` : trie les échantillons ; `pct(p)` retourne l'élément à l'indice `p × (N - 1)`. `pct(0.999)` est le p99.9, `pct(1.0)` le maximum.
- `tsc_ghz = 2.5` : **exemple** de fréquence TSC. Remplace-la par la tienne (via `/proc/cpuinfo`, `dmesg`, ou une mesure avec `clock_gettime`). La sortie divise des ticks par des ticks/ns pour donner des nanosecondes ; les `cyc` affichés sont en réalité des **ticks TSC**, pas des cycles cœur.
- `taskset -c 4 ./bench` : force le processus sur le CPU logique 4. Sans épinglage, le thread peut migrer et la mesure devient bruitée ; vérifie que le CPU 4 n'est pas le frère SMT d'un autre thread critique.

**Du tri à l'histogramme.** Le tri des `samples` donne des percentiles exacts mais ne montre pas la forme de la distribution. Pour un véritable histogramme logarithmique, définis des classes de largeur géométrique (par exemple des bornes en `2^k` ticks ou des pas de 16/32/64 cycles), compte les échantillons par classe, puis affiche le nombre ou la fréquence de chaque classe : tu vois immédiatement si la queue est un pic isolé, une traîne régulière ou une bimodalité. Les percentiles se lisent aussi sur la distribution cumulée ; conserve toujours les `samples` bruts pour pouvoir changer les bornes a posteriori.

### Ce qu'on observe et ce qu'il faut mesurer

**Résultat attendu** : des valeurs de l'ordre de **quelques centaines à quelques milliers de cycles** selon la taille du tableau, avec un p99 proche du p50 si rien ne perturbe le banc. Si tu observes des pics à **10 000-50 000 cycles**, cherche : fréquence variable, contention, IRQ sur le cœur, migration (vérifie avec `taskset -pc`), défauts de cache du warmup, ou compilateur qui a supprimé/transformé le travail.

**Étape 3 — Faire varier la charge.** Réduis `data.size()` à **64** puis augmente à **1 000 000** d'éléments. Que devient la latence ? Pourquoi ? (Indice : L1/L2/L3, TLB, DRAM.) Tu dois voir le coût par élément sauter quand les données ne tiennent plus dans les caches, et le p99 se dégrader dès que des accès manquent la DRAM ou le TLB.

**Étape 4 — Instrumenter sans mesurer.** Enregistre la fréquence effective avec `turbostat --show Bzy_MHz` ou `perf stat -e cycles,ref-cycles` pendant le run. Refais le run avec le gouvernor `performance` (si tu peux) et compare les **cycles**, pas seulement les nanosecondes.

```bash
turbostat --show Bzy_MHz --interval 1 taskset -c 4 ./bench
perf stat -e cycles,ref-cycles,instructions,branches,branch-misses -r 5 taskset -c 4 ./bench
sudo cpupower frequency-set -g performance   # laboratoire uniquement, voir rollback ci-dessous
```

> ⚠️ **Commande système sensible — gouvernor de fréquence** : `cpupower frequency-set` modifie la politique de fréquence de la machine. Avant, relève `cpupower frequency-info | grep -i governor` (ou `cat /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor`) pour connaître la valeur d'origine, souvent `powersave` ou `schedutil` selon la distribution et le CPU. **Rollback** : `sudo cpupower frequency-set -g <gouvernor_initial>` (par exemple `schedutil` ou `powersave`), et vérifie avec `cat /sys/devices/system/cpu/cpu4/cpufreq/scaling_governor`. En VM ou sur un hôte managé, l'opération peut être refusée ou sans effet. Ne laisse jamais un réglage de laboratoire sur un serveur partagé.

**Critères de réussite** : tu sais convertir des ticks TSC en ns, tu as produit un histogramme, tu as vérifié l'épinglage et la fréquence, et tu peux expliquer l'écart entre deux runs.

### Dépannage

| Symptôme | Cause probable | Correction |
|---|---|---|
| Temps négatif ou aberrant | `rdtsc` non sérialisé, migration, TSC instable | `lfence`/`rdtscp`, épinglage, vérifier `constant_tsc` |
| Latence multipliée par 2-3 | Fréquence du cœur changée, turbo | Fixer le gouvernor ou mesurer `cycles` et la fréquence |
| Pics réguliers | IRQ, tick noyau, tâche de fond | Isoler les cœurs (Module 6), surveiller `/proc/interrupts` |
| Code trop rapide | Le compilateur a optimisé le travail | `noinline`, `asm volatile("" : "+r"(x))`, lire le résultat |
| p99.9 identique au max | Trop peu d'échantillons | Augmenter N ou mesurer plus longtemps |

---

## 1.7 Les pièges du module 1

| Piège | Réalité |
|---|---|
| « La moyenne suffit » | elle masque les pics qui coûtent de l'argent ; publie p50, p99, p99.9, p99.99, max et N |
| « 500 échantillons donnent un p99.9 » | le p99.9 tombe sur la 1re ou 2e pire valeur : c'est le maximum déguisé |
| « Le générateur en boucle fermée mesure la latence » | *coordinated omission* : les échéances manquées disparaissent de la distribution |
| « Les ticks TSC sont des cycles cœur » | le TSC suit une fréquence de référence ; le cœur turbine ou ralentit |
| « La fréquence est constante » | turbo, P-states, thermique et nombre de cœurs actifs la font varier |
| « Le warm-up est optionnel » | les premières centaines d'itérations peuvent être 2 à 10 fois plus lentes |
| « Deux runs suffisent » | compare la dispersion inter-runs à l'écart mesuré ; alterne A/B/B/A |
| « Le benchmark mesure le code » | s'il alloue, écrit sur stdout ou appelle le noyau, il mesure surtout son instrumentation |

---

## 🧠 Vérifie ta compréhension

1. Pourquoi la latence moyenne est-elle une métrique trompeuse pour un système HFT ?

<details><summary>Voir la réponse</summary>

Parce que la queue de distribution (p99.9, pire cas) détermine les pertes lors des rafales et des pics de volatilité : des pics rares peuvent dominer le P&L alors que la moyenne reste basse. Un système à médiane excellente peut perdre de l'argent si 0,1 % de ses ordres partent trop tard.

</details>

2. Qu'est-ce que le *coordinated omission* et comment le corriger ?

<details><summary>Voir la réponse</summary>

Le générateur cesse d'envoyer pendant une pause et ne mesure qu'une seule latence élevée au lieu de toutes les échéances manquées ; la queue est sous-estimée. Il faut mesurer en boucle ouverte et enregistrer l'écart entre l'échéance prévue et l'événement réellement traité (ou l'heure de fin moins l'heure prévue).

</details>

3. Quelle est la différence entre un cycle TSC et un cycle du cœur ? Pourquoi faut-il mesurer la fréquence pour convertir des cycles en nanosecondes ?

<details><summary>Voir la réponse</summary>

Le TSC suit une fréquence de référence constante (par exemple 2,5 GHz) tandis que le cœur peut changer de fréquence (turbo, P-states). Un tick TSC ne vaut donc pas un cycle cœur ; convertir des ticks en ns exige la fréquence TSC, et comparer au nombre de cycles cœur exige la fréquence effective ou les compteurs `cycles` et `ref-cycles`.

</details>

4. Pourquoi un p99.9 estimé sur 500 événements n'est-il pas fiable ?

<details><summary>Voir la réponse</summary>

Parce que $N(1-q) = 500 \times 0{,}001 = 0{,}5$ : le p99.9 tomberait sur la première ou la deuxième valeur extrême d'une série trop courte. C'est un maximum déguisé, très instable statistiquement ; il faut plusieurs milliers, idéalement des dizaines de milliers d'échantillons.

</details>

5. Que mesure la loi de Little et quel est son intérêt pour dimensionner une file ?

<details><summary>Voir la réponse</summary>

La loi de Little $L = \lambda W$ dit que le nombre moyen d'éléments dans un système est le débit multiplié par le temps de séjour. À débit constant, une hausse de la latence fait croître la file : cela permet de dimensionner les buffers et de détecter les points de saturation avant qu'ils ne débordent.

</details>

6. Cite trois éléments à documenter dans une baseline de performance.

<details><summary>Voir la réponse</summary>

Par exemple : matériel/BIOS/microcode, version du noyau et paramètres de boot, politiques CPU (governor, C-states, turbo), options de compilation, charge et méthode de mesure, fréquence effective, point de mesure et nombre d'échantillons. Toute combinaison de trois de ces éléments est acceptée.

</details>

---

## ✅ Synthèse

- **La distribution est le produit** : optimise p50, p99, p99.9, p99.99, le jitter et le pire cas aux moments actifs, pas la moyenne.
- **La chaîne tick-to-trade** se décompose en étages mesurables (NIC/PCIe, pile ou bypass, parseur, carnet, stratégie, risque, émission) ; un budget réaliste se situe souvent entre 1 et 5 µs en très optimisé, 10 à 100 µs en système classique.
- **Les percentiles sont des statistiques d'échantillon** : $N(1-q)$ observations attendues dans la queue ; 500 échantillons ne donnent pas un p99.9 fiable, des centaines de milliers sur des heures sont nécessaires pour un p99.99 stable.
- **Le *coordinated omission*** sous-estime la queue : mesure en boucle ouverte et compare l'heure réelle à l'échéance prévue.
- **TSC ≠ cycles cœur** : `rdtsc` suit une fréquence de référence ; `lfence`/`rdtscp` bornent le réordonnancement, et l'instrumentation coûte quelques dizaines de cycles (10 à 30 % sur une fonction de 200 cycles).
- **Baseline reproductible** : documente matériel, noyau, politiques, logiciel, charge et méthode ; isole, épingle, mesure la fréquence, fais un warm-up, alterne A/B/B/A, répète et conserve les histogrammes bruts.
- **TP 1** : `bench.cpp` mesure 20 000 échantillons après 2 000 itérations de chauffe, trie les delta TSC et affiche p50, p99, p99.9 et max ; fais varier `data.size()` de 64 à 1 000 000 et compare cycles plutôt que nanosecondes.
- **Mesure avant de régler** : un réglage non mesuré est une croyance ; conserve les versions, la charge et le point de mesure.

> ✅ **À retenir** : la question n'est jamais « quelle est la latence ? » mais « quelle est la distribution de la latence, pour quel volume d'échantillons, dans quelles conditions, et comparée à quelle baseline ? ».

---

> [← Chapitre 0](01-preliminaires.md) · [Index](README.md) · [Module 2 →](03-module-2-microarchitecture.md)
