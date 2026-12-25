# Module 2 — Microarchitecture et topologie

> **Objectifs**
>
> - Comprendre où passent les cycles : front-end, exécution hors ordre, prédiction de branches, accès mémoire et ports d'exécution.
> - Lire la topologie réelle d'un serveur (sockets, nœuds NUMA, cœurs, SMT, LLC, CCD/CCX) et en déduire les placements à éviter.
> - Expliquer le coût des mitigations matérielles (Spectre, Meltdown, MDS/TAA, etc.) et les arbitrages sécurité/latence.
> - Identifier les réglages BIOS/firmware qui changent la latence et le jitter.
> - Lire les grands indicateurs PMU (IPC, stalled cycles, top-down) pour orienter une optimisation.

**Durée** : 3 h 30 · **Prérequis** : Module 1 · **TP associé** : aucun (à intégrer au TP 6).

## 2.0 Comprendre les concepts

Un cœur moderne fonctionne comme une chaîne de montage : le **front-end** fournit un flux d'instructions décodées, le **renommage** élimine les fausses dépendances, l'**exécution hors ordre** lance les opérations dès que leurs données sont prêtes, puis le **retirement** valide le résultat dans l'ordre du programme. Cette organisation explique pourquoi deux codes équivalents en nombre d'instructions peuvent avoir des temps très différents : ce qui compte est la **chaîne de dépendances** et la disponibilité des données, pas seulement l'IPC.

La **prédiction de branches** évite d'attendre une décision conditionnelle ; quand elle se trompe, le pipeline est vidé et une branche imprévisible coûte des dizaines de cycles. L'**IPC** (instructions par cycle) est un symptôme utile mais pas une cible : un code à fort IPC peut être plus lent qu'un code plus court et bien parallélisé. L'analyse **top-down** classe le temps perdu en front-end, bad speculation, backend d'exécution ou mémoire, ce qui indique où agir.

La **topologie** transforme ce modèle en contraintes physiques. Deux threads logiques SMT partagent un cœur et ses caches ; deux cœurs d'un même socket partagent la LLC ; deux sockets ont des mémoires locales distinctes (NUMA). Enfin, les **mitigations** matérielles (KPTI, Spectre, MDS) ont un coût qui dépend du nombre de transitions noyau/utilisateur et de changements de contexte : elles ne se résument pas à un pourcentage constant. Comprendre ces mécanismes permet de lire `perf` et `lscpu` comme une carte du système, pas comme une liste de réglages.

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

Pour rendre ce mécanisme concret, prenons une boucle de calcul de checksum ou de mise à jour de prix. Chaque itération lit un tableau, applique une multiplication et un XOR, puis réinjecte le résultat dans l'itération suivante. La dépendance de données impose une latence égale au produit de la longueur de la chaîne de dépendances par la latence de l'opération critique : si la multiplication a une latence de 3 cycles et que la chaîne comporte 1 000 itérations dépendantes, le plancher est de 3 000 cycles, quelle que soit la largeur du CPU. Le même travail écrit avec quatre accumulateurs indépendants peut utiliser quatre ports d'exécution en parallèle et descendre près de 750 cycles, à condition que le compilateur accepte de réordonner et que les boucles soient dépliées. C'est typiquement le rôle du *loop unrolling* et des accumulateurs multiples : ne pas réduire le nombre d'opérations, mais casser la chaîne de dépendances. À l'inverse, un code qui additionne des valeurs indépendantes mais les stocke dans une même variable globale dépendante d'un accès mémoire peut rester bloqué sur le store-to-load forwarding. Le même raisonnement s'applique aux branches : le prédicteur apprend les motifs réguliers et les historiques, mais un événement de marché aléatoire produit une suite de décisions imprévisibles. Un `if` dont la condition dépend du prix courant peut donc coûter 15 à 25 cycles de vidage de pipeline à chaque mauvaise prédiction, même si le corps du `if` ne contient qu'une addition. La transformation en `cmov` ou en calcul sans branche supprime ce coût en exécutant les deux chemins, ce qui est gagnant quand le calcul est court et la branche imprévisible. Le compilateur décide parfois seul d'utiliser `cmov`, mais son choix dépend de l'optimisation et de la cible ; l'inspection de l'assembleur reste nécessaire.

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

Appliquons la formule à un exemple chiffré. Un étage de décodage A exécute 500 instructions utiles à IPC 1,5, soit 333 cycles ; à 3 GHz, cela dure environ 111 ns. Un étage B exécute 10 000 instructions à IPC 4, soit 2 500 cycles, soit environ 833 ns. B a un « meilleur IPC » et pourtant il est sept fois plus lent. De même, comparer deux implémentations uniquement par leur nombre d'instructions est insuffisant : celle qui fait 500 instructions peut être bloquée à 1,5 IPC par une chaîne de dépendances ou des cache misses, tandis qu'une version vectorisée fait moins d'instructions mais peut saturer un port d'exécution ou déclencher des transitions de fréquence. L'IPC est un symptôme, pas une cible : il indique si le pipeline est bien alimenté, mais la métrique de décision reste le temps par événement et sa distribution. Un IPC très bas avec peu de cache misses signale souvent des dépendances de données ou des mauvaises prédictions de branche ; un IPC bas avec beaucoup de `stalled-cycles-backend` signale la mémoire ; un IPC bas avec frontend bound signale le décodage, les instructions trop longues ou des sauts fréquents. Le diagnostic doit toujours associer le compteur au code et à la charge, pas à une moyenne abstraite.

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

Un exemple de lecture concrète : `lscpu -e` peut afficher `CPU=4 CORE=2 SOCKET=0 NODE=0` et `CPU=5 CORE=2 SOCKET=0 NODE=0`, ce qui signifie que les CPU logiques 4 et 5 sont deux frères SMT du même cœur physique. Si vous placez un producteur sur CPU 4 et un consommateur sur CPU 5 en pensant utiliser « deux cœurs », ils partagent L1, L2, le TLB et les ports d'exécution : le producteur et le consommateur se disputent le même matériel, et un thread peut ralentir l'autre de façon non déterministe. Il faut choisir des cœurs physiques distincts, par exemple CPU 4 et CPU 6 si `CORE` diffère, ou désactiver SMT. De même, deux cœurs portant des numéros `CORE` différents mais appartenant à des CCD différents n'ont pas la même relation : ils ne partagent pas la L3 et toute communication passe par l'interconnexion du socket. Sur les CPU hybrides, `lscpu -e` peut exposer une colonne de type de cœur (`Core`/`Atom` selon les versions) ; placer un thread critique sur un E-core baisse la fréquence et peut modifier les latences d'accès mémoire, même si le noyau peut migrer le thread entre types si l'affinité n'est pas stricte. Enfin, la fréquence uncore (`UNCORE` dans `turbostat`) peut être réglée indépendamment des cœurs : une fréquence uncore basse augmente la latence de la LLC et de la mémoire sans que les fréquences des cœurs le montrent. Vérifiez donc à la fois la fréquence des cœurs et celle de l'uncore avant de conclure qu'un ralentissement vient du code.

**NUMA** : chaque socket (ou parfois chaque groupe de cœurs, *sub-NUMA clustering*) a son contrôleur mémoire. Accéder à la mémoire d'un autre nœud passe par l'interconnexion inter-sockets : latence et bande passante dégradées. Voir Module 5. Pour la topologie, retenez qu'un thread doit être placé sur un cœur du nœud où sont ses buffers, ses files NIC et ses interruptions.

**CPU hybrides (P/E cores)** : certaines générations Intel combinent cœurs performance et efficacité, avec des jeux d'instructions et des fréquences différents. Pour un chemin critique HFT, on évite les cœurs E (fréquence et latence moindres) et on vérifie que le placement ne migre pas vers eux. `lscpu -e` expose le type de cœur sur les plates-formes concernées.

**Fréquence uncore** : la fréquence de l'anneau, du contrôleur mémoire et du cache de dernier niveau peut être réglée séparément (sur certains CPU). Une fréquence uncore basse peut augmenter la latence LLC et mémoire même si les cœurs sont rapides.

## 2.4 Mitigations matérielles et sécurité

Depuis 2018, les CPU ont reçu des mécanismes pour limiter les attaques par exécution spéculative et canaux auxiliaires : Meltdown (KPTI/PTI, PCID), Spectre v1/v2 (retpoline, IBRS/eIBRS, STIBP, IBPB), MDS/TAA (VERW, vidage L1D à la commutation de contexte), Retbleed, BHI, GDS/RFDS, entre autres. Chaque mitigation a un coût qui dépend du profil d'utilisation :

- **KPTI** isole les tables de pages noyau et utilisateur ; il coûte surtout sur les appels système et les fautes de page, moins sur du calcul pur. PCID réduit le coût des basculements.
- **Spectre v2** : retpoline (thunks), IBRS/eIBRS, STIBP pour SMT ; leur coût dépend du nombre de transitions noyau/utilisateur et des branchements indirects.
- **MDS/TAA** : vidage des buffers lors des changements de contexte, coût visible sur des IA/O et des context switches élevés.
- **GDS/RFDS** : mitigations liées aux registres vectoriels et aux fautes, coût sur certaines charges.

Le mécanisme aide à prédire où le coût apparaîtra. KPTI maintient deux ensembles de tables de pages, un pour l'espace utilisateur et un pour le noyau, et bascule le registre `CR3` à chaque entrée ou sortie du noyau. Une bascule de `CR3` sans PCID vide une partie du TLB et allonge chaque appel système ou interruption ; avec PCID, le noyau étiquette les entrées par contexte pour éviter le vidage complet, mais la bascule reste un point de sérialisation. Un code qui fait 50 000 appels système par seconde paie donc cette mitigation 50 000 fois par seconde, alors qu'un code en polling qui n'appelle jamais le noyau ne la paie presque pas : le coût d'une mitigation n'est pas une constante du CPU, c'est une fonction du profil de transitions. Spectre v2 cible les branchements indirects : la retpoline remplace un saut indirect par une séquence de retour prédite qui empêche la spéculation, ce qui coûte sur les appels virtuels, les tables de fonctions et les callbacks ; IBRS/eIBRS déplace une partie du coût vers le matériel ou les transitions. MDS et TAA imposent de vider des buffers internes lors de changements de contexte ou de certaines instructions, ce qui pénalise les serveurs qui font beaucoup de context switches. C'est pour cela qu'un benchmark de calcul pur peut montrer un coût quasi nul des mitigations, tandis qu'un serveur réseau à fort taux d'interruptions et de syscalls les voit clairement. Pour mesurer, comparez la même charge avec la politique de mitigations active et inactive sur une machine isolée, en notant aussi la version du microcode et du noyau : les chiffres publiés sur un autre CPU ne se transposent pas.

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

Le mécanisme de virtualisation explique pourquoi le déterminisme se dégrade avant même que la moyenne ne change. Le vCPU est un thread de l'hyperviseur : quand l'hôte décide de le désordonner, votre thread n'exécute pas, et le temps passé à attendre apparaît comme du *steal time* pour l'invité. Les caches et TLB physiques sont réels, mais leurs entrées peuvent être invalidées par les changements de contexte de l'hyperviseur ou les commutations entre invités ; un accès mémoire qui semblait local peut donc payer un défaut de traduction ou une éviction inattendue. Les interruptions matérielles arrivent au niveau de l'hôte puis sont injectées dans l'invité, ce qui ajoute une couche de latence difficile à borner. Même avec une machine dédiée et du passthrough, l'injection d'interruptions et les transitions VM-exit/VM-entry ont un coût mesurable. Si vous devez mesurer en VM, documentez précisément le mode de virtualisation, le placement des vCPU, le mode de passthrough et le nombre de co-locataires ; comparez toujours avec une mesure bare metal de référence sur le même matériel. Un résultat obtenu sur un hôte partagé n'est pas une baseline de production, même s'il est reproductible à un instant donné.

## 2.6 Atelier pratique — mesurer IPC et dépendances

Ce programme exécute une chaîne de calcul dépendante, sans accès mémoire significatif. Il sert à lire l'IPC, la fréquence relative et l'effet d'une dépendance de données avec `perf stat`.

```c
#include <stdint.h>
#include <stdio.h>

static volatile uint64_t sink;

int main(void) {
    uint64_t x = 1;
    for (uint64_t i = 0; i < 300000000UL; i++) {
        x = x * 6364136223846793005ULL + 1;
        __asm__ volatile("" : "+r"(x));
    }
    sink = x;
    printf("checksum=%llu\n", (unsigned long long)sink);
    return 0;
}
```

Compilez, épinglez sur un cœur et mesurez :

```bash
gcc -O2 -Wall -Wextra -o /tmp/ipc /tmp/ipc.c
taskset -c 2 /tmp/ipc
perf stat -e cycles,instructions,branches,branch-misses,context-switches,cpu-migrations \
  -r 5 taskset -c 2 /tmp/ipc
lscpu -C
lscpu -e=CPU,CORE,SOCKET,NODE,ONLINE
```

La chaîne `x = x * ... + 1` est dépendante : chaque itération attend le résultat de la précédente, ce qui limite l'IPC et illustre la **latence** d'une dépendance. Pour obtenir le pendant **débit**, déroulez quatre chaînes indépendantes (`x0`, `x1`, `x2`, `x3`) avant de mesurer à nouveau : l'IPC doit augmenter si le CPU a des unités d'exécution libres. Comparez aussi les compteurs `cycles` et `ref-cycles` : leur rapport indique la fréquence relative par rapport à la fréquence de référence, sans donner une fréquence absolue fiable en VM.

## 2.7 Vérifiez votre compréhension

1. Pourquoi une branche imprévisible peut-elle coûter plus cher que le calcul qu'elle évite ?
2. Que signifie « backend bound » en analyse top-down, et quel type de code HFT est souvent concerné ?
3. Pourquoi faut-il lire `thread_siblings_list` plutôt que supposer que le CPU 8 et le CPU 9 sont des cœurs physiques différents ?
4. Comment expliquer qu'un code plus économe en instructions puisse être plus lent qu'un code plus long ?
5. Pourquoi la désactivation des mitigations Spectre/Meltdown n'est-elle jamais une décision purement technique ?
6. Citez deux réglages BIOS qui peuvent créer du jitter et un moyen de les vérifier.

**Éléments de réponse**

1. Une mauvaise prédiction vide le pipeline et coûte de l'ordre de 15 à 25 cycles :
    - Si la branche est aléatoire et que le calcul évité est court, le misprediction coûte plus que le calcul.

2. Le CPU attend des données ou des ports d'exécution : c'est fréquent dans les parseurs, carnets d'ordres et accès aux grosses structures :
    - Les cache/TLB misses et la bande passante mémoire dominent.

3. Parce que la numérotation logique est arbitraire et que SMT expose deux threads logiques par cœur physique :
    - Deux threads frères se disputent L1/L2 et les ports.

4. Si le code plus long a moins de dépendances, moins de branches mal prédites, moins de cache misses ou un meilleur parallélisme, il consomme moins de cycles réels que le code court mais bloqué sur une chaîne de dépendances ou un accès mémoire.

5. Parce que le serveur reste exposé à du code tiers, aux données externes et aux futures failles, et que des exigences de sécurité, de conformité ou de colocation peuvent s'appliquer
    - Il faut une décision de risque documentée et des compensations.

6. Par exemple C-states profonds, turbo/power caps, SMT, ASPM ou SMI/IPMI :
    - Vérifier avec `turbostat`, `cpupower idle-info`, les logs de fréquence, et des benchmarks de réveil/jitter.


> **À retenir**
> - La latence se joue sur les **dépendances, branches, accès mémoire et topologie**, pas sur le seul nombre d'instructions.
> - **Lisez la topologie réelle** : sockets, nœuds NUMA, SMT, LLC/CCD, E-cores ; placez threads, buffers et IRQ en conséquence.
> - Les **mitigations** et les réglages **BIOS/firmware** ont un coût mesurable et des implications de sécurité : documentez l'arbitrage.
> - En VM, le contrôle est partiel : mesurez ce que l'hyperviseur laisse voir et comparez au bare metal.
