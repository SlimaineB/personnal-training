# Module 7 — Performance, faible latence et exploitation en production

> [← Module 6](07-module-6-detection-reponse.md) · [Index](README.md) · [Module 8 →](09-module-8-projet-plateforme.md)

## 📖 Leçon du jour

eBPF n'est pas gratuit. Tu vas apprendre **où part le coût** (hook chaud, copies, maps, ring buffer, vérificateur, JIT), comment le **mesurer** avec p50/p99/p99.9 et jitter, dimensionner buffer et CPU, filtrer au plus tôt, puis déployer en canari avec un budget signé jusqu'au SIEM. La règle : mesurer chaque couche, chiffrer le compromis, garder un rollback testé.

**Durée** : 4 h · **Atelier associé** : atelier 7 (exercice chiffré original, sans cluster dédié) · **Prérequis** : modules 1 à 4 (hooks, maps, ring buffer, coût, Falco/Tetragon/Cilium), savoir lire `top`/`pidstat`, `perf`, les percentiles et Kubernetes. Prévois une VM de test pour toute validation réelle.

| Terme | Définition | Piège ou confusion |
|---|---|---|
| **Surcoût eBPF** | CPU et latence ajoutés par hook, programme, filtrage, transport | dépend de la fréquence et du chemin ; une moyenne faible cache une queue p99 |
| **Chemin critique** | de l'événement de marché à l'émission d'un ordre | 1 % de CPU peut causer plusieurs ms de jitter sur le bon cœur |
| **Ring buffer / pertes** | file noyau→utilisateur de taille fixe ; saturation = abandons | pertes souvent silencieuses : compteurs et alerte obligatoires |
| **p50 / p99 / p99.9** | percentiles ; p99 : 1 % des requêtes dépasse la valeur | la moyenne masque la queue qui touche les ordres (slippage) |
| **Jitter** | variation de latence autour d'une médiane | 200 µs est énorme pour un moteur, insignifiant pour un batch |
| **CPU pinning / cpuset** | restreindre un processus ou pod à des cœurs donnés | pinner le collecteur sur les cœurs du trading crée la contention |
| **IRQ affinity / housekeeping** | cœurs réservés aux interruptions et tâches système | une IRQ réseau sur le cœur de la stratégie crée des pics invisibles |
| **Canari** | sous-ensemble (nœud, namespace) recevant d'abord une version | sans critères de sortie ni rollback, c'est un déploiement lent |
| **SLO / budget d'erreur** | objectif mesurable (latence, perte) et marge acceptable | sans fenêtre, mesure ni propriétaire, ce n'est pas un SLO |

## 🏭 L'analogie du prof : des capteurs sur un avion en vol

Instrumenter un moteur de trading avec eBPF revient à **poser des capteurs sur un avion en vol** : légers, bien placés, sans saturer la boîte noire ni gêner la combustion. Un capteur bavard transforme l'observation en panne : il consomme du CPU, remplit la boîte noire et retarde le pilote. On mesure la surchauffe avant d'ajouter le capteur suivant, et on accepte de ne pas tout enregistrer.

**Enjeu hedge fund.** La latence se paie en slippage, la variance en risque opérationnel. Une politique qui ajoute 100 µs p99 sur les ordres peut coûter plus que l'incident évité ; une sonde qui perd 20 % des événements donne une fausse assurance. Il faut **chiffrer le compromis** : surcoût mesuré, pertes mesurées, portée limitée, preuve et rollback.

## 7.1 Où part le coût d'une instrumentation eBPF

Le coût se cumule du hook noyau jusqu'au stockage :

```text
événement noyau
   -> hook (tracepoint/kprobe/LSM/cgroup/tc)   coût d'entrée + fréquence
   -> programme eBPF (filtre, map lookups)     complexité, instructions, verifier
   -> map/agrégation (per-CPU, LRU, hash)      mémoire, contention
   -> ring buffer / perf buffer                copies, réveil utilisateur, pertes
   -> agent (Falco/Tetragon/Cilium)            parsing, enrichissement, export
   -> SIEM / stockage                          réseau, ingestion, rétention
```

| Élément | Facteur de coût | Ordre de grandeur indicatif | À mesurer |
|---|---|---|---|
| Hook | fréquence de la fonction | `execve` rare vs `openat`/`read` très chaud | appels/s sur la charge réelle |
| Programme | instructions, branches, maps | microsecondes par événement, cumulées | cycles/événement, CPU de l'agent |
| Filtre | où il s'applique | filtrer dans le noyau réduit le transport, pas le hook | volume avant/après filtre |
| Ring buffer | taille, débit, nombre de consommateurs | saturation en rafale | drops, occupation, latence de vidage |
| L7 / chiffrement | proxy, inspection, crypto | latence et mémoire additionnelles | p50/p99, CPU/nœud, MTU |
| Enrichissement | lookup K8s, labels, DNS | pic quand l'API ou le cache est lent | latence d'export, backlog |

Deux coûts sont oubliés. Le **vérificateur** valide le programme au chargement : il pèse sur les démarrages et les rollouts, pas sur chaque événement, et impose des programmes bornés. Le **JIT** compile le bytecode en code natif : c'est lui qui rend le coût par appel faible, et `bpftool prog show` inventorie les programmes chargés et leur type. Tout ce qui est copié vers l'utilisateur (ring buffer ou perf buffer) se paie en copies et en réveils d'agent : filtre et agrège avant.

```mermaid
flowchart LR
    E["Événement noyau"] --> H["Hook<br/>fréquence : execve rare, openat très chaud"]
    H --> P["Programme eBPF<br/>instructions, branches, maps, JIT"]
    P --> F{"Filtre noyau<br/>l'événement passe ?"}
    F -- "non" --> X["Écarté tôt<br/>hook payé, pas le transport"]
    F -- "oui" --> R["Ring buffer<br/>copie, réveil de l'agent"]
    R --> A["Agent<br/>parsing, enrichissement K8s/DNS"]
    A --> S["SIEM et stockage<br/>volume x rétention"]
    V["Verifier<br/>coût unique au chargement"] -.-> P
```

📐 **[Schéma : budget de coût de l'événement noyau jusqu'au SIEM](diagrams/cout-performance.svg)**

> ⚠️ **Erreur de débutant** : activer toutes les politiques Tetragon, toutes les règles Falco et la visibilité L7 Hubble « pour voir », puis conclure qu'eBPF est lent. Le coût vient rarement d'eBPF seul : il vient du cumul de hooks chauds, de règles redondantes, d'un buffer saturé et d'un export qui bloque. Mesure chaque couche séparément avant de blâmer le noyau.

## 7.2 Mesurer avant de supposer : charge de référence et budget

**Mesurer, pas supposer.** Compare une charge de référence **avec et sans instrumentation**, sur le même noyau, la même charge et les mêmes réglages CPU. Utilise un générateur de charge synthétique proche du profil de trading (rafales, faible latence, multicœur), puis `pidstat -w -u -t`, `perf stat`, `bpftrace` et tes métriques applicatives p50/p99/p99.9. Un écart de moyenne peut être faible alors que la queue p99 explose.

```bash
lscpu | grep -E 'CPU\(s\)|Thread|Core|NUMA|Model name'
pidstat -w -u -t -p "$(pgrep -f falco | head -1)" 1 10
bpftool prog show | head
```

**Lecture pas à pas.** `lscpu` donne les CPU logiques, les cœurs physiques, l'hyperthreading et les nœuds NUMA, indispensables pour choisir les cœurs à réserver. `pidstat -w -u -t` montre CPU et changements de contexte par thread ; une hausse des commutations pendant la charge signale une contention avec les threads applicatifs. `bpftool prog show` inventorie les programmes chargés et leur type ; un excès de programmes sur un même hook ou un pic de `memlock` mérite enquête.

> ⚠️ **Piège de mesure** : mesurer sur une machine de bureau ou avec une charge inactive ne prédit pas le comportement d'un serveur de marché saturé. Ce qui compte est le surcoût sur le **chemin critique** (queue p99 et jitter), pas seulement le CPU moyen du nœud.

**Construis un budget** avant d'ajouter une règle : surcoût p99 toléré (quelques dizaines de µs, ou 1 % convenu avec les traders), CPU de l'agent, pertes (zéro sur les sources critiques), volume SIEM. Une règle hors budget passe en revue ou est désactivée ; le budget est validé par la plateforme, la sécurité et le trading.

## 7.3 Ring buffer, pertes d'événements et dimensionnement

Un ring buffer est une **file circulaire partagée** entre les programmes noyau et l'agent utilisateur. Si le producteur écrit plus vite que le consommateur ne lit, des événements sont abandonnés. Le classeur n'est pas une garantie : les événements perdus ne sont pas rejoués.

**Dimensionnement de base** : débit = événements/s × taille moyenne d'événement. Si une sonde produit 20 000 événements/s de 250 octets, cela fait 5 Mo/s ; un buffer de 64 Mo offre environ 12 secondes de marge à débit constant. Mais une rafale ×10 consomme la marge en ~1,2 s. Ajoute le nombre de consommateurs, la latence de parsing/enrichissement et le temps de réveil de l'agent. Préfère **filtre noyau + agrégation** à un buffer géant : la mémoire eBPF est limitée et coûteuse.

| Symptôme | Cause probable | Vérification | Correction |
|---|---|---|---|
| Compteurs de drops > 0 | agent trop lent, buffer trop petit, rafale | métriques agent, logs de perte | filtrer au hook, augmenter le buffer avec mesure, paralléliser/optimiser l'agent |
| CPU agent élevé, drops nuls | filtres trop larges, hooks trop chauds | `pidstat`, volume par règle | réduire la portée, échantillonner, supprimer les doublons |
| Latence applicative en dents de scie | contention scheduler, IRQ, cache | p99, `perf`, IRQ affinity | isoler les cœurs, déplacer agent/IRQ, réduire la fréquence |
| Enrichissement K8s lent | API lente, cache inefficace | latence d'export, logs client API | cache local, files de secours, rate limiting |
| Mémoire noyau en hausse | maps non bornées, clés uniques | `bpftool map show`, métriques | maps LRU, agrégation, clés bornées |

**Preuve de perte.** Ne te contente pas d'un dashboard « OK » : injecte une rafale contrôlée, compare le nombre d'événements émis par un compteur de référence et le nombre reçu côté agent pendant que l'agent est chargé, puis documente le taux de perte et la latence d'export. En production, alerte sur **toute perte non nulle** pour les sources critiques (lecture de jeton, exec, refus réseau) et accepte un échantillonnage **explicite** pour les sources de volume.

## 7.4 CPU par cœur, pinning et isolation

La latence d'un moteur de trading dépend de la **stabilité du cœur** qui exécute le thread critique : interruptions réseau, `ksoftirqd`, migrations, hyperthreads voisins et agents de sécurité créent du jitter. Or eBPF s'exécute dans le contexte du processus ou du noyau au moment du hook : sur un chemin chaud, il s'ajoute directement à ce thread. Les programmes de collecte et les agents tournent sur les cœurs choisis ; s'ils partagent un cœur avec la stratégie, la contention revient.

- **Séparer les rôles** : réserve des cœurs « housekeeping » pour le système, les IRQ, les agents et la collecte ; isole les cœurs applicatifs avec `isolcpus`/`nohz_full`/`rcu_nocbs` ou des cpusets, selon ta plateforme.
- **Pinner les agents** : place le collecteur et les DaemonSets de sécurité sur une plage dédiée ; évite `Guaranteed` sans contrôle du CPU ou throttling sur les nœuds de trading.
- **IRQ et hyperthreads** : vérifie où arrivent les IRQ réseau et si le SMT active des voisins de cœur. Un cœur logique « libre » peut partager un cœur physique avec la stratégie.
- **NUMA** : garde l'agent et ses buffers près de la mémoire du nœud ; une migration NUMA ajoute des accès distants et de la latence.
- **Priorité** : n'utilise pas `SCHED_FIFO` pour un agent de collecte sur un cœur critique ; une boucle temps réel mal bornée peut affamer le moteur. Préfère l'isolation et des cœurs dédiés.

```bash
taskset -pc "$(pgrep -f tetragon | head -1)"
cat /proc/$(pgrep -f tetragon | head -1)/status | grep -E 'Cpus_allowed_list|Mems_allowed_list'
ps -eo pid,psr,pcpu,comm --sort=-pcpu | head
```

**Lecture pas à pas.** `taskset -pc` montre l'affinité actuelle : vérifie qu'elle ne chevauche pas les cœurs de ta charge de marché. `Cpus_allowed_list` et `Mems_allowed_list` confirment le cpuset et le nœud NUMA. `ps -eo ... psr` indique sur quel cœur tournent les processus les plus gourmands ; un croisement avec les cœurs isolés est un signal d'alerte. **Piège** : déplacer un agent est inefficace si ses IRQ ou ses threads de collecte restent sur les cœurs critiques ; vérifie aussi le throttling cgroup et les quotas Kubernetes.

## 7.5 Tuning des hooks, filtres et règles : supprimer, filtrer, agréger, mesurer

Le meilleur événement est celui qui n'est jamais produit. Tune dans cet ordre : **supprimer** la règle inutile, **filtrer** dans le noyau, **agréger** avant transport, **exporter** seulement ce qui est nécessaire, puis **mesurer** le résidu.

| Mauvais réflexe | Meilleure approche | Pourquoi |
|---|---|---|
| Hook sur `sys_enter` universel | tracepoint stable ou hook ciblé, filtre par cgroup/pod | `sys_enter` est très fréquent et générique |
| Règle sur tous les namespaces | `podSelector`/namespace, labels, `matchBinaries` | réduit le bruit et la surface d'impact |
| Tout en L7 | L7 sur les API à haut risque seulement | le proxy coûte latence et mémoire |
| Plusieurs agents sur le même hook | arbitrer les sources, corréler sans dupliquer | coût et volume cumulés |
| Événements un par un vers le SIEM | agrégats, échantillonnage, batch | maîtrise du débit et du stockage |
| Buffer énorme pour « ne rien perdre » | buffer dimensionné + filtres + alerte de perte | la mémoire ne remplace pas la capacité de traitement |

**Échantillonnage vs exhaustivité.** Ce choix se fait **par source**. Les sources critiques (lecture de jeton, exec, refus réseau) restent exhaustives, avec alerte à la première perte. Les sources de volume (flux L7, `openat` massif) peuvent être filtrées au noyau, agrégées ou échantillonnées, à condition de documenter l'angle mort et de garder le test négatif. Pour Falco, réduis la portée des règles par conteneur, namespace et binaires, et supprime les doublons ; pour Tetragon, cible hooks et sélecteurs (`matchBinaries`, `podSelector`, namespace) et préfère `Post` à `Sigkill` avant tout enforcement ; pour Cilium/Hubble, réserve L7 aux API à haut risque et dimensionne les buffers de flux. Surveille aussi la compatibilité noyau/CO-RE, le nombre de programmes par hook, `memlock`, les map lookups par événement et la fréquence de `bpf_trace_printk`, **à proscrire en production**. En cas de doute, mesure l'impact d'une seule règle sur une charge synthétique avant de l'ajouter au ruleset.

## 7.6 Déploiement progressif, SLO et coût

Un rollout eBPF/sécurité se conduit comme un changement de production :

```mermaid
flowchart TD
    L["1. Laboratoire<br/>tests positifs/negatifs, noyau et runtime cibles"] --> C["2. Canari<br/>1 noeud ou 1 namespace, Post ou log seul"]
    C --> G{"Criteres de sortie<br/>p99, CPU, pertes, faux positifs ?"}
    G -- "non" --> RB["Rollback<br/>helm rollback ou desactivation"]
    RB --> L
    G -- "oui" --> E["3. Elargissement<br/>plusieurs noeuds, revue des faux positifs"]
    E --> G2{"Budget et SLO<br/>toujours tenus ?"}
    G2 -- "non" --> RB
    G2 -- "oui" --> EF["4. Enforcement<br/>palier par palier, politique reversible"]
    EF --> O["5. Optimisation<br/>regles redondantes, filtres, revue mensuelle"]
    O --> L
```

1. **Laboratoire** : validation fonctionnelle, tests positifs/négatifs, noyau et runtime cibles.
2. **Canari** : un nœud ou un namespace pilote, en observation seule (`Post`, audit, Falco en log seul), avec métriques de coût et de pertes.
3. **Élargissement** : plusieurs nœuds/namespaces, comparaison avec la ligne de base, revue des faux positifs.
4. **Enforcement** : seulement après les critères de sortie ; activation par palier, politique réversible, plan de rollback testé.
5. **Optimisation** : suppression des règles redondantes, ajustement des filtres, revue mensuelle du budget CPU et du volume SIEM.

**Critères de sortie** : dérive p99 dans le seuil convenu avec les traders (par exemple 1 % ou quelques dizaines de µs), CPU agent sous budget, pertes nulles sur les sources critiques, faux positifs maîtrisés, rollback testé. **Métriques de santé** : CPU/mémoire par agent et par nœud, événements/s, drops, buffer, latence d'export, retard de collecte, erreurs de chargement BPF, âge de la dernière politique, saturation SIEM.

```bash
helm history falco -n falco
kubectl -n falco rollout status ds/falco --timeout=120s
kubectl -n falco get pods -o wide
# Métriques (adaptez le service et le port à votre installation)
kubectl -n falco port-forward svc/falco-falcosidekick 2801:2801 &
curl -s localhost:2801/metrics | grep -Ei 'falco|event|drop' | head
```

**Lecture pas à pas.** `helm history` date les révisions et permet `helm rollback` ; `rollout status` confirme un redémarrage sans boucle ; `get pods -o wide` vérifie la couverture par nœud. `curl /metrics` donne événements et drops selon la configuration ; les noms de métriques varient selon le chart. **Piège** : un rollout « vert » ne dit rien du coût ; croise-le avec `pidstat`, les percentiles applicatifs et les pertes.

**Capacité et coût.** Estime par nœud le CPU des agents (**0,2 à 1 vCPU** selon la charge), la mémoire des buffers, le débit SIEM (événements/s × taille), le stockage chaud/froid et la rétention. À **1 Ko et 1 000 événements/s, compte ~86 Go/jour brut**. Arbitre avec la valeur de détection : une règle à 50 alertes/jour pour 0 vrai positif coûte plus qu'elle ne protège. Côté conformité DORA/NIS2 : maîtrise des changements, journalisation, preuve de surveillance, incidents, tiers ; documente rétention (validée par la conformité), UTC/NTP, accès, intégrité et tests de restauration.

> 🏦 **En production / hedge fund** : définis un budget de performance par charge, par exemple « sur les nœuds de trading, le surcoût p99 de l'instrumentation reste sous X µs et les pertes sont nulles sur les sources critiques ». Fais-le signer par la plateforme, la sécurité et le trading. Toute règle hors budget passe en revue ou est désactivée. Un tableau de bord unique montre coût, pertes, couverture et SLO ; il est revu en comité de risque.

## 7.7 Atelier 7 — Tenir un budget de performance (exercice chiffré)

> 🧪 **Atelier original** : le cours source n'a pas de TP dédié à ce module ; cet exercice chiffré reprend ses ordres de grandeur et sa méthode. Aucun cluster n'est nécessaire ; pour rejouer des mesures réelles, utilise une VM de test, jamais un nœud de production.

**Contexte.** Un nœud de trading possède 8 CPU logiques (SMT actif). La stratégie tourne sur les cœurs 2 et 3 ; l'agent de sécurité sur le cœur logique 4, frère SMT du cœur 2. Sans instrumentation : 1 500 ordres/s, p50 80 µs, p99 250 µs. Deux versions sont mesurées :

| Mesure | Version A (tout activé) | Version B (filtrée, replacée) | Budget signé |
|---|---|---|---|
| p99 | 410 µs | 285 µs | surcoût ≤ 50 µs |
| CPU agent | 0,9 vCPU/nœud | 0,45 vCPU/nœud | ≤ 0,5 vCPU/nœud |
| Drops | 0,8 % sur `exec` | 0 | 0 sur les sources critiques |
| Débit brut des sondes | `openat` 50 000 ev/s, `exec` 100 ev/s, L7 2 000 ev/s | `openat` filtré à 100 ev/s, `exec` 100 ev/s, L7 2 000 ev/s | — |
| Export SIEM après agrégation | tout, 1 Ko/événement | 400 ev/s, 1 Ko/événement | à chiffrer |

Taille moyenne d'événement : 300 octets. Buffer : 64 Mo.

**Questions.**

1. Calcule le débit des sondes et la marge du buffer de 64 Mo avant/après filtrage, à débit constant puis en rafale ×10. Que conclus-tu ?
2. Estime le volume SIEM par jour à 1 Ko/événement avant filtrage, puis pour les 400 ev/s exportés en version B. Quel levier activer pour la rétention ?
3. La version A respecte-t-elle le budget ? Quelles actions avant tout élargissement ?
4. Pourquoi l'agent sur le cœur logique 4 dégrade-t-il la stratégie des cœurs 2-3 ? Que vérifier d'autre que l'affinité ?
5. Rédige les critères de passage du canari à l'enforcement pour la version B.

<details><summary>Voir la réponse</summary>

1. **Version A** : 50 000 + 100 + 2 000 = 52 100 ev/s × 300 o ≈ 15,6 Mo/s. 64 Mo / 15,6 Mo/s ≈ 4,1 s de marge ; en rafale ×10 (156 Mo/s), environ 0,4 s. **Version B** : 100 + 100 + 2 000 = 2 200 ev/s × 300 o = 0,66 Mo/s ; 64 Mo / 0,66 ≈ 97 s ; en rafale ×10, environ 9,7 s. Conclusion : à buffer constant, c'est le filtre noyau qui achète la marge ; en version A, une rafale sature en moins d'une seconde et provoque des pertes silencieuses.

2. **Version A** : 52 100 ev/s × 1 Ko × 86 400 s ≈ 4,5 To/jour. **Version B** : 400 ev/s × 1 Ko × 86 400 s ≈ 34 Go/jour (cohérent avec le cours : 1 000 ev/s ≈ 86 Go/jour). Leviers : filtrage noyau, agrégation, échantillonnage explicite des sources de volume, puis rétention chaude/froide validée par la conformité. Les sources critiques restent exhaustives.

3. Non : surcoût p99 = 410 − 250 = +160 µs (budget 50 µs), CPU 0,9 vCPU (budget 0,5) et 0,8 % de pertes sur `exec`, source critique. Actions : filtrer et agréger au noyau, supprimer les règles redondantes, réduire la portée des politiques, déplacer l'agent et les IRQ sur des cœurs housekeeping, puis re-mesurer p99, drops et CPU. Aucun élargissement tant que les trois critères ne sont pas tenus.

4. Le cœur logique 4 est le frère SMT du cœur 2 : il partage le cœur physique avec la stratégie, donc cache, unités d'exécution et cycles se disputent. Au-delà de `taskset -pc`, vérifie `Cpus_allowed_list`/`Mems_allowed_list`, l'IRQ affinity des cartes réseau, les migrations NUMA, le throttling cgroup et les quotas Kubernetes, ainsi que les threads de collecte de l'agent.

5. Version B conforme (p99 +35 µs ≤ 50 µs, 0,45 vCPU ≤ 0,5, drops nuls sur les sources critiques), tests positifs/négatifs/non-régression réussis, faux positifs maîtrisés, rollback testé. Passage par paliers : canari sur un nœud ou un namespace en observation (`Post`/log seul), élargissement progressif avec comparaison à la ligne de base, puis enforcement réversible ; métriques de santé et coût SIEM revus à chaque palier.

</details>

## 🧠 Vérifie ta compréhension

1. Pourquoi un programme eBPF sur `openat` coûte-t-il beaucoup plus qu'un programme sur `execve`, même avec un code identique ?
2. Un dashboard affiche un CPU agent à 2 % et pourtant des événements manquent. Quelles causes et quels indicateurs vérifies-tu ?
3. Pourquoi la moyenne de latence ne suffit-elle pas pour un moteur de trading, et quels percentiles et réglages système regardes-tu ?
4. Décris trois leviers pour réduire le coût d'une détection sans perdre la couverture, et leurs limites.
5. Quels critères de sortie et quelles métriques conditionnent le passage d'un canari à l'enforcement ?
6. Quelle est la différence entre le coût du vérificateur et celui du JIT ? Où interviennent-ils ?
7. Un ring buffer de 64 Mo reçoit 20 000 événements/s de 250 octets. Quelle est sa marge à débit constant et en rafale ×10 ? Que fais-tu pour l'allonger sans doubler la mémoire ?

<details><summary>Voir la réponse</summary>

1. Le coût dépend d'abord de la **fréquence** : `openat` est appelé des milliers à millions de fois par seconde, `execve` beaucoup moins. Chaque appel paie l'entrée du hook, le filtre et les accès aux maps ; le transport s'ajoute si l'événement passe. On mesure en appels/s × cycles par appel.

</details>

<details><summary>Voir la réponse</summary>

2. Un CPU bas peut cacher un buffer saturé, un agent bloqué sur l'export, une rafale, un throttle cgroup ou une perte noyau silencieuse. Vérifie les drops Falco/Tetragon/Hubble, l'occupation du buffer, la latence d'export, le backlog, les throttles cgroup, la charge de l'API/cache K8s et les événements/s avant/après filtre. Un CPU moyen bas n'exclut pas une queue p99 élevée.

</details>

<details><summary>Voir la réponse</summary>

3. La moyenne masque la queue : quelques requêtes lentes sont noyées dans beaucoup de requêtes rapides. Regarde p99/p99.9 et le jitter sur le chemin des ordres ; côté système, CPU, IRQ affinity, hyperthreads, migrations, NUMA, throttles et réseau. Compare avec et sans instrumentation sur la même charge.

</details>

<details><summary>Voir la réponse</summary>

4. Filtrer dans le noyau et supprimer les règles inutiles réduit le transport, mais pas le coût du hook ; agréger, échantillonner ou limiter L7 réduit le débit mais crée des angles morts à documenter ; déplacer l'agent et les IRQ sur des cœurs housekeeping et supprimer les doublons réduit la contention, mais exige un plan de capacité et un contrôle des hyperthreads. Chaque levier se valide par des tests positif/négatif et une mesure p99.

</details>

<details><summary>Voir la réponse</summary>

5. Critères : p99/p99.9 dans le budget convenu avec le trading, CPU/mémoire des agents sous budget, pertes nulles sur les sources critiques, faux positifs maîtrisés, tests positifs/négatifs/non-régression réussis, rollback testé. Métriques : latence et jitter, CPU par nœud, événements/s, drops, buffer, latence d'export, erreurs de chargement BPF, SLO et coût SIEM.

</details>

<details><summary>Voir la réponse</summary>

6. Le vérificateur s'exécute au **chargement** du programme : il valide bornes, accès mémoire et complexité ; son coût pèse sur les démarrages et les rollouts, pas sur chaque événement. Le JIT compile le bytecode en code natif et intervient à l'exécution : c'est lui qui maintient un coût par appel faible. Un programme trop complexe peut échouer au chargement ou allonger le rollout ; `bpftool prog show` aide à inventorier les programmes et leur type.

</details>

<details><summary>Voir la réponse</summary>

7. Débit : 20 000 × 250 o = 5 Mo/s ; 64 Mo / 5 Mo/s ≈ 12 s de marge à débit constant. En rafale ×10 (50 Mo/s), la marge tombe à ~1,2 s. Pour l'allonger sans doubler la mémoire : filtrer dans le noyau et agréger avant transport, supprimer les événements inutiles, réduire la taille des événements, puis augmenter le buffer seulement avec une mesure ; un buffer géant ne remplace pas la capacité de traitement et la mémoire eBPF est limitée et coûteuse.

</details>

## ✅ Synthèse

- Le coût d'eBPF est **cumulatif** : fréquence du hook, instructions et maps, filtre, copies vers le ring buffer, enrichissement de l'agent, puis ingestion et rétention SIEM.
- `execve` est rare, `openat`/`read` sont très chauds : à code égal, la fréquence décide de la facture. Mesure en appels/s × cycles par appel.
- Le vérificateur coûte au chargement (démarrage, rollout) ; le JIT compile en natif et pèse sur le coût par événement. `bpftool prog show` inventorie les programmes chargés.
- On mesure **avec et sans instrumentation**, sur le même noyau, la même charge et les mêmes réglages CPU, en regardant p50/p99/p99.9 et le jitter, pas la moyenne.
- Un ring buffer saturé perd des événements **silencieusement** : 20 000 ev/s × 250 o = 5 Mo/s, soit ~12 s de marge pour 64 Mo, et ~1,2 s en rafale ×10. Filtre noyau + agrégation avant buffer géant.
- Pertes nulles et alerte à la première perte sur les sources critiques (jeton, exec, refus réseau) ; échantillonnage explicite et documenté pour les sources de volume.
- Sépare les rôles CPU : cœurs housekeeping pour le système, les IRQ et les agents ; cœurs applicatifs isolés. Attention aux hyperthreads, au NUMA, au throttling cgroup et à `SCHED_FIFO`.
- Tune dans l'ordre : supprimer, filtrer au noyau, agréger, exporter, mesurer le résidu ; `bpf_trace_printk` est proscrit en production.
- Rollout en cinq temps : labo, canari en observation, élargissement, enforcement réversible, optimisation. Capacité : 0,2 à 1 vCPU d'agent par nœud ; à 1 Ko et 1 000 ev/s, ~86 Go/jour brut.

> **À retenir** : le coût d'eBPF dépend du **hook et de la fréquence** plus que du langage ; un buffer plein perd sans le dire ; la moyenne ment sur la queue p99 ; et le pinning, les IRQ et l'hyperthreading comptent autant que le nombre de cœurs. Instrumente peu, mesure beaucoup, chiffre le budget et garde le rollback prêt.

> [← Module 6](07-module-6-detection-reponse.md) · [Index](README.md) · [Module 8 →](09-module-8-projet-plateforme.md)
