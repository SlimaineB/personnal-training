# Module 7 : Performance, faible latence et exploitation en production

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

> **À retenir**
> Le coût d'eBPF dépend d'abord du hook et de la fréquence, puis du transport et de l'agent. Un ring buffer plein perd des événements sans le dire : mesurez les pertes, dimensionnez la rafale et alertez sur les sources critiques. Isolez les cœurs, surveillez IRQ et hyperthreads, et déployez par paliers avec des critères de sortie et un retour arrière testé.

## 3. La construction mentale

![Coût et performances des sondes eBPF](assets/diagrams/cout-performance.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **7.1 Où part le coût d'une instrumentation eBPF**
- **7.2 Ring buffer, pertes d'événements et dimensionnement**
- **7.3 CPU, pinning, isolation et stabilité du chemin critique**
- **7.4 Tuning, déploiement progressif, SLO et coût**

## 4. Le mécanisme réel

### 7.1 Où part le coût d'une instrumentation eBPF

Le coût d'une instrumentation eBPF n'est pas une propriété du langage : c'est une chaîne de coûts cumulatifs. Le **hook** s'exécute à chaque occurrence, avec un coût unitaire qui dépend de sa nature et de la fréquence de l'événement. Le **programme** ajoute des instructions, des accès mémoire, des opérations sur les maps et des branches. La **map** ou l'agrégation introduit de la mémoire, de la contention et parfois des évictions. Le **ring buffer** ou le buffer perf transporte les événements vers l'espace utilisateur, avec des copies, des réveils et des pertes possibles. L'**agent** parse, enrichit avec Kubernetes, sérialise et exporte. Le **SIEM** ou le stockage ajoute le réseau, l'ingestion, l'indexation et la rétention. Chaque étage peut devenir le goulot d'étranglement ; mesurer un seul étage ne suffit pas.

Les ordres de grandeur aident à raisonner sans remplacer la mesure. Un tracepoint ou un hook fentry coûte souvent quelques centaines de nanosecondes à environ une microseconde ; un kprobe peut coûter quelques microsecondes. Un événement rare comme `execve` est négligeable à faible volume, tandis qu'un appel chaud comme `openat` ou `read` transforme le même coût unitaire en pourcentage de CPU. Un programme qui produit 20 000 événements par seconde de 250 octets représente 5 Mo/s ; un buffer de 64 Mo offre environ douze secondes de marge à débit constant, mais une rafale dix fois plus forte consomme cette marge en un peu plus d'une seconde. Ces calculs ne remplacent pas une campagne de mesure, ils permettent de savoir où regarder.

La méthode de mesure minimale compare une charge de référence avec et sans instrumentation, sur le même noyau, la même machine et les mêmes réglages de CPU. On utilise un générateur proche du profil de production, on répète les essais et on compare la médiane, le p99 et le p99.9, pas seulement la moyenne. Une moyenne stable peut cacher une queue de latence qui explose, et sur un moteur d'ordres c'est la queue qui se paie en slippage. On vérifie aussi le nombre d'événements émis et reçus, les compteurs de pertes et l'occupation du buffer. Enfin, on mesure le CPU et la mémoire de l'agent par processus et par thread, car une contention sur un cœur partagé avec la charge applicative peut créer du jitter même si le CPU global reste bas.

L'analogie de l'avion en vol est utile : instrumenter un moteur de trading avec eBPF revient à poser des capteurs légers, bien placés, sans saturer la boîte noire ni gêner la combustion. Un capteur bavard transforme l'observation en panne. Sur un hedge fund, la latence se paie en slippage et la variance en risque opérationnel ; une politique qui ajoute 100 microsecondes au p99 des ordres peut coûter plus que l'incident évité, et une sonde qui perd 20 % des événements donne une fausse assurance. Il faut donc chiffrer le compromis : surcoût mesuré, pertes mesurées, portée limitée, preuve et retour arrière.

### 7.2 Ring buffer, pertes d'événements et dimensionnement

Le ring buffer est une file circulaire partagée entre le noyau et l'agent. Si le producteur écrit plus vite que le consommateur ne lit, des événements sont abandonnés et ne sont jamais rejoués. Le dimensionnement de base part du débit : événements par seconde multipliés par la taille moyenne d'un événement. Pour 20 000 événements de 250 octets, on obtient 5 Mo/s ; pour 5 000 événements de 800 octets, 4 Mo/s. On ajoute ensuite la marge de rafale, le nombre de consommateurs, la latence de parsing et d'enrichissement, et le temps de réveil de l'agent. Un buffer géant ne remplace pas un bon filtrage : la mémoire noyau est limitée et coûteuse, et un producteur trop rapide finira par la remplir.

Les symptômes orientent le diagnostic. Des compteurs de pertes non nuls signalent un agent trop lent, un buffer trop petit ou une rafale : il faut filtrer au hook, optimiser l'agent, augmenter le buffer avec mesure ou paralléliser la consommation. Un CPU agent élevé avec des pertes nulles indique plutôt des filtres trop larges ou des hooks trop chauds : on réduit la portée, on échantillonne ou on supprime les doublons. Une latence applicative en dents de scie évoque une contention d'ordonnanceur, d'IRQ ou de cache : on vérifie le p99, les IRQ et l'affinité. Une mémoire noyau qui monte signale des maps non bornées ou des clés uniques : on passe à des maps LRU, on agrège et on borne les clés. Un enrichissement lent pointe vers l'API Kubernetes ou un cache inefficace : on ajoute un cache local, une file de secours et une limitation de débit.

La preuve de perte ne se contente pas d'un tableau de bord au vert. On injecte une rafale contrôlée, on compare le nombre d'événements émis par un compteur de référence et le nombre reçu par l'agent, alors que l'agent est chargé. On documente le taux de perte et la latence d'export. En production, toute perte non nulle sur une source critique (lecture de jeton, exécution, refus réseau) doit alerter ; pour les sources volumineuses, l'échantillonnage est acceptable s'il est explicite, décidé et documenté. Une perte silencieuse est plus dangereuse qu'une panne visible, car elle laisse croire que le contrôle fonctionne. C'est pourquoi un SLO de perte complète un SLO de disponibilité : un agent peut être « disponible » et perdre la moitié des événements.

Un calcul simple montre l'importance des rafales. Si un buffer de 64 Mo absorbe 5 Mo/s, il tient environ 12,8 secondes à débit constant. Une rafale à 50 Mo/s le remplit en 1,3 seconde. Si l'agent met plusieurs secondes à se réveiller, à parser ou à joindre le SIEM, la perte est inévitable. La bonne réponse combine donc plusieurs leviers : filtrer dans le noyau, agréger avant transport, réduire la taille des événements, dimensionner le buffer selon la rafale et non la moyenne, surveiller les drops et prévoir une file locale de secours pour l'export. Aucun de ces leviers ne dispense de mesurer après changement.

### 7.3 CPU, pinning, isolation et stabilité du chemin critique

La latence d'un moteur de trading dépend de la stabilité du cœur qui exécute le thread critique. Les interruptions réseau, les threads de noyau, les migrations, les voisins hyperthreads et les agents de sécurité peuvent créer du jitter. Un programme eBPF s'exécute dans le contexte du processus ou du noyau au moment du hook : sur un chemin chaud, il s'ajoute directement au thread critique. Les agents de collecte, eux, tournent sur des cœurs choisis ; s'ils partagent un cœur avec la stratégie, la contention revient. Le **CPU pinning** ou l'assignation à des cœurs dédiés, les **cpusets**, l'affinité des IRQ et l'isolation des cœurs sont donc des sujets de performance de première classe, pas des détails de tuning.

L'analogie est celle d'une salle de marché : on ne place pas l'équipe de maintenance au milieu des traders. On réserve des cœurs de « housekeeping » pour le système, les IRQ et les agents, on isole les cœurs applicatifs avec les mécanismes supportés par la distribution, on place les DaemonSets de sécurité sur une plage dédiée et on vérifie que les IRQ des cartes réseau n'atterrissent pas sur les cœurs critiques. L'hyperthreading mérite une attention particulière : un cœur logique « libre » peut partager un cœur physique avec la stratégie. Le NUMA compte aussi : un agent éloigné de la mémoire de son nœud subit des accès distants. Enfin, il ne faut pas donner une priorité temps réel à un agent de collecte sur un cœur critique : une boucle mal bornée peut affamer le moteur.

Les commandes d'inspection permettent de vérifier ces hypothèses. On regarde l'affinité des agents, les cœurs autorisés et le nœud NUMA, puis on croise les processus les plus gourmands avec les cœurs isolés. Un agent déplacé reste inefficace si ses threads de collecte ou ses IRQ restent sur les cœurs critiques. On vérifie aussi le throttling des cgroups et les quotas Kubernetes : un pod `Guaranteed` sans contrôle du CPU peut malgré tout subir des temps d'attente. On mesure le jitter avec les percentiles et on compare avant et après déplacement. L'objectif n'est pas de réserver le plus de cœurs possible, mais de rendre le chemin critique prévisible et de documenter le budget de chaque composant.

L'isolation ne protège pas seulement la performance : elle protège aussi la qualité de la détection. Un agent en manque de CPU ou en contention de disque retarde le traitement, remplit les buffers et perd des événements. Un collecteur qui écrit sur le disque de la base de données ou qui interroge l'API Kubernetes sans cache peut créer des pics visibles par les traders. Séparer les rôles, mesurer les percentiles et surveiller les pertes sont donc les deux faces de la même exigence. Sur les nœuds de trading, l'instrumentation doit être invisible dans le budget de latence convenu ; sur les nœuds de gestion, on peut accepter un budget plus large, mais la perte d'événements critiques reste une anomalie à traiter.

### 7.4 Tuning, déploiement progressif, SLO et coût

Le meilleur événement est celui qui n'est jamais produit. Le tuning suit un ordre : supprimer la règle inutile, filtrer dans le noyau, agréger avant transport, exporter seulement ce qui est nécessaire, puis mesurer le résidu. Les mauvais réflexes sont connus : hook universel sur l'entrée des appels système, règle sur tous les namespaces, tout en L7, plusieurs agents sur le même hook, événements un par un vers le SIEM, buffer énorme pour « ne rien perdre ». Chacun de ces choix augmente le coût sans garantir la couverture. À l'inverse, supprimer une règle qui ne produit jamais d'action ou une politique redondante réduit le bruit et libère de la capacité pour les contrôles utiles.

Le déploiement se fait par paliers réversibles : validation en laboratoire sur les noyaux et runtimes cibles, canari sur un nœud ou un namespace en observation seule, élargissement progressif avec comparaison à la ligne de base, puis enforcement uniquement après des critères de sortie mesurés. Les critères typiques sont une dérive p99 dans le seuil convenu avec le trading, un CPU agent sous budget, zéro perte sur les sources critiques, des faux positifs maîtrisés et un retour arrière testé. Le suivi inclut le CPU et la mémoire par agent, les événements par seconde, les pertes, l'occupation du buffer, la latence d'export, le retard de collecte, les erreurs de chargement BPF et l'âge de la dernière politique appliquée.

Le coût ne s'arrête pas au CPU : il faut estimer le débit SIEM, le stockage chaud et froid, la bande passante et le temps d'investigation. À 1 Ko par événement et 1 000 événements par seconde, on dépasse 86 Go par jour avant indexation et réplication ; à 5 000 événements par seconde de 800 octets, on approche 345 Go par jour. La bonne réponse n'est pas seulement d'acheter du disque : il faut filtrer au bon endroit, agréger, séparer les classes de rétention et archiver compressé. Une règle qui produit cinquante alertes par jour pour aucun vrai positif coûte plus cher qu'elle ne protège, surtout si elle consomme l'attention de l'astreinte. À l'inverse, couper la collecte des sources critiques pour tenir un budget est un risque, pas une économie.

Les exigences de conformité comme DORA et NIS2 rejoignent l'exploitation : maîtrise des changements, journalisation, preuve de surveillance, gestion des incidents et des tiers. Il faut documenter la rétention validée par la conformité, l'usage de l'UTC et de NTP, les accès, l'intégrité et les tests de restauration. Un budget de performance par charge, signé par la plateforme, la sécurité et le trading, est un outil de gouvernance : toute règle qui le dépasse passe en revue ou est désactivée, et un tableau de bord unique montre coût, pertes, couverture et SLO. C'est ce contrat explicite qui permet de dire non à l'accumulation d'instruments sans valeur.

## 5. L'application

Reprenez les objectifs ci-dessus sur un cas réel ou un lab, notez les mesures et les pièges rencontrés, puis comparez avec le détail complet du chapitre.

## 6. La vérification

1. Pourquoi un programme eBPF sur `openat` coûte-t-il beaucoup plus qu'un programme sur `execve`, même avec un code identique ?
2. Un dashboard affiche un CPU agent à 2 % et pourtant des événements manquent. Quelles causes et quels indicateurs vérifiez-vous ?
3. Pourquoi la moyenne de latence ne suffit-elle pas pour un moteur de trading, et quels percentiles et réglages système regardez-vous ?
4. Décrivez trois leviers pour réduire le coût d'une détection sans perdre la couverture, et leurs limites.
5. Quels critères de sortie et quelles métriques conditionnent le passage d'un canari à l'enforcement en production ?

<details><summary>Réponses</summary>

1. Le coût dépend d'abord de la fréquence : `openat` est appelé des milliers à millions de fois par seconde, `execve` beaucoup moins. Chaque appel paie l'entrée du hook, le filtre et les accès aux maps ; le transport s'ajoute si l'événement passe. On mesure en appels/s × cycles par appel.
2. Un CPU bas peut cacher un buffer saturé, un agent bloqué sur l'export, une rafale, un throttle cgroup ou une perte noyau silencieuse. Vérifiez drops Falco/Tetragon/Hubble, occupation buffer, latence d'export, backlog, throttles cgroup, charge de l'API/cache K8s et événements/s avant/après filtre. Un CPU moyen bas n'exclut pas une queue p99 élevée.
3. La moyenne masque la queue : quelques requêtes lentes sont noyées dans beaucoup de requêtes rapides. Regardez p99/p99.9 et le jitter sur le chemin des ordres ; côté système, CPU, IRQ affinity, hyperthreads, migrations, NUMA, throttles et réseau. Comparez avec et sans instrumentation sur la même charge.
4. Filtrer dans le noyau et supprimer les règles inutiles réduit le transport, pas le coût du hook ; agréger/échantillonner ou limiter L7 réduit le débit mais crée des angles morts à documenter ; déplacer agent et IRQ sur des cœurs housekeeping et supprimer les doublons réduit la contention mais exige un plan capacité et un contrôle des hyperthreads. Chaque levier est validé par tests positif/négatif et mesure p99.
5. Critères : p99/p99.9 dans le budget convenu avec le trading, CPU/mémoire agents sous budget, pertes nulles sur les sources critiques, faux positifs maîtrisés, tests positifs/négatifs/non-régression réussis, rollback testé. Métriques : latence et jitter, CPU par nœud, événements/s, drops, buffer, latence d'export, erreurs de chargement, SLO et coût SIEM.

</details>
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
## 7.0 Comprendre les concepts

> **Prérequis et vocabulaire**
> Modules 1 à 4 lus (hooks, maps, ring buffer, coût, Falco/Tetragon) ; lire `top`/`pidstat`, `perf`, percentiles, Kubernetes. Pas de TP ; prévoir une VM de test.

| Terme | Définition précise | Piège ou confusion |
|---|---|---|
| **Surcoût eBPF** | CPU et latence ajoutés par le hook, le programme, le filtrage et le transport. | Pas « gratuit » : dépend de la fréquence et du chemin ; une moyenne faible cache une queue p99. |
| **Chemin critique** | Opérations entre un événement de marché et l'émission d'un ordre. | 1 % de CPU peut provoquer un jitter de plusieurs ms sur le bon cœur au mauvais moment. |
| **Ring buffer / pertes** | File noyau→utilisateur de taille fixe ; saturation = événements abandonnés. | Pertes souvent silencieuses : il faut compteurs et alerte. |
| **p50 / p99 / p99.9** | Percentiles de latence ; p99 : 1 % des requêtes dépasse la valeur. | La moyenne masque la queue qui touche les ordres (slippage). |
| **Jitter** | Variation de latence autour d'une médiane. | 200 µs est énorme pour un moteur, insignifiant pour un batch. |
| **CPU pinning / cpuset** | Restreindre un processus ou pod à des cœurs donnés. | Pinner le collecteur sur les cœurs du trading crée la contention ; voir hyperthreads et IRQ. |
| **IRQ affinity / housekeeping** | Cœurs réservés aux interruptions et tâches système. | Une IRQ réseau sur le cœur de la stratégie crée des pics invisibles en moyenne. |
| **Canari** | Sous-ensemble (nœud, namespace) recevant d'abord une version. | Sans critères de sortie ni rollback, ce n'est qu'un déploiement lent. |
| **SLO / budget d'erreur** | Objectif mesurable (latence, perte) et marge acceptable. | Sans fenêtre, mesure ni propriétaire, ce n'est pas un SLO. |

**Analogie.** Instrumenter un moteur de trading avec eBPF revient à **poser des capteurs sur un avion en vol** : légers, bien placés, sans saturer la boîte noire ni gêner la combustion. Un capteur bavard transforme l'observation en panne. On mesure la surchauffe avant d'ajouter le suivant.

**Enjeu hedge fund.** La latence se paie en slippage, la variance en risque opérationnel. Une politique qui ajoute 100 µs p99 sur les ordres peut coûter plus que l'incident évité ; une sonde qui perd 20 % des événements donne une fausse assurance. Il faut **chiffrer le compromis** : surcoût mesuré, pertes mesurées, portée limitée, preuve et rollback.

## 7.1 Où part le coût d'une instrumentation eBPF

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

**Mesurer, pas supposer.** Comparez une charge de référence avec et sans instrumentation, sur le même noyau, la même charge, les mêmes réglages CPU. Utilisez un générateur de charge synthétique proche du profil de trading (rafales, faible latence, multicœur), puis `pidstat -w -u -t`, `perf stat`, `bpftrace` et vos métriques applicatives p50/p99/p99.9. Un écart de moyenne peut être faible alors que la queue p99 explose.

```bash
lscpu | grep -E 'CPU\(s\)|Thread|Core|NUMA|Model name'
pidstat -w -u -t -p "$(pgrep -f falco | head -1)" 1 10
bpftool prog show | head
```

**Lecture pas à pas** : `lscpu` donne le nombre de CPU logiques, les cœurs physiques, l'hyperthreading et les nœuds NUMA, indispensables pour choisir les cœurs à réserver. `pidstat -w -u -t` montre CPU et changements de contexte par thread ; une augmentation des commutations pendant la charge signale une contention avec les threads applicatifs. `bpftool prog show` inventorie les programmes chargés et leur type ; un excès de programmes sur un même hook ou un pic de `memlock` mérite investigation. Piège : mesurer sur une machine de bureau ou avec une charge inactive ne prédit pas le comportement d'un serveur de marché saturé.

> **Erreur de débutant**
> Activer toutes les politiques Tetragon, toutes les règles Falco et la visibilité L7 Hubble « pour voir », puis conclure que eBPF est lent. Le coût vient rarement d'eBPF seul : il vient du cumul de hooks chauds, de règles redondantes, d'un buffer saturé et d'un export qui bloque. Mesurez chaque couche séparément avant de blâmer le noyau.

## 7.2 Ring buffer, pertes d'événements et dimensionnement

Un ring buffer est une file circulaire partagée entre programmes noyau et agent utilisateur. Si le producteur écrit plus vite que le consommateur ne lit, des événements sont abandonnés. Le classeur n'est pas une garantie : les événements perdus ne sont pas rejoués.

**Dimensionnement de base** : débit = événements/s × taille moyenne d'événement. Si une sonde produit 20 000 événements/s de 250 octets, cela fait 5 Mo/s ; un buffer de 64 Mo offre environ 12 secondes de marge à débit constant. Mais une rafale x10 consomme la marge en ~1,2 s. Ajoutez le nombre de consommateurs, la latence de parsing/enrichissement et le temps de réveil de l'agent. Préférez **filtre noyau + agrégation** plutôt qu'un buffer géant : la mémoire eBPF est limitée et coûteuse.

| Symptôme | Cause probable | Vérification | Correction |
|---|---|---|---|
| Compteurs de drops > 0 | agent trop lent, buffer trop petit, rafale | métriques agent, logs de perte | filtrer au hook, augmenter buffer avec mesure, paralléliser/optimiser l'agent |
| CPU agent élevé, drops nuls | filtres trop larges, hooks trop chauds | `pidstat`, volume par règle | réduire la portée, échantillonner, supprimer doublons |
| Latence applicative en dents de scie | contention scheduler, IRQ, cache | p99, `perf`, IRQ affinity | isoler cœurs, déplacer agent/IRQ, réduire fréquence |
| Enrichissement K8s lent | API lente, cache inefficace | latence d'export, logs client API | cache local, files de secours, rate limiting |
| Mémoire noyau en hausse | maps non bornées, clés uniques | `bpftool map show`, métriques | maps LRU, agrégation, clés bornées |

**Preuve de perte** : ne vous contentez pas d'un dashboard « OK ». Injectez une rafale contrôlée, comparez le nombre d'événements émis par un compteur de référence et le nombre reçu côté agent, alors que l'agent est chargé. Documentez le taux de perte et la latence d'export. En production, alertez sur toute perte non nulle pour les sources de sécurité critiques (Lecture de jeton, exec, refus réseau) et acceptez un échantillonnage explicite pour les sources de volume.

## 7.3 CPU par cœur, pinning et isolation

La latence d'un moteur de trading dépend de la **stabilité** du cœur qui exécute le thread critique : interruptions réseau, ksoftirqd, migrations, hyperthreads voisins et agents de sécurité peuvent créer du jitter. eBPF s'exécute dans le contexte du processus ou du noyau au moment du hook : si le hook est sur un chemin chaud, il s'ajoute directement à ce thread. Les programmes de collecte et les agents, eux, tournent sur des cœurs choisis ; s'ils partagent un cœur avec la stratégie, la contention revient.

- **Séparer les rôles** : réservez des cœurs « housekeeping » pour le système, les IRQ, les agents de sécurité et la collecte ; isolez les cœurs applicatifs avec `isolcpus`/`nohz_full`/`rcu_nocbs` ou des cpusets, selon votre distribution et votre plateforme.
- **Pinner les agents** : placez le collecteur et les DaemonSets de sécurité sur une plage dédiée ; évitez `Guaranteed` sans contrôle du CPU ou du throttling sur les nœuds de trading.
- **IRQ et hyperthreads** : vérifiez où arrivent les IRQ des cartes réseau et si le SMT active des voisins de cœur. Un cœur logique « libre » peut partager un cœur physique avec la stratégie.
- **NUMA** : gardez l'agent et ses buffers près de la mémoire du nœud ; une migration NUMA ajoute des accès distants et des latences.
- **Priorité** : n'utilisez pas `SCHED_FIFO` pour un agent de collecte sur un cœur critique ; une boucle temps réel mal bornée peut affamer le moteur. Préférez l'isolation et des cœurs dédiés.

```bash
taskset -pc "$(pgrep -f tetragon | head -1)"
cat /proc/$(pgrep -f tetragon | head -1)/status | grep -E 'Cpus_allowed_list|Mems_allowed_list'
ps -eo pid,psr,pcpu,comm --sort=-pcpu | head
```

**Lecture pas à pas** : `taskset -pc` montre l'affinité actuelle ; vérifiez qu'elle ne chevauche pas les cœurs de votre charge de marché. `Cpus_allowed_list` et `Mems_allowed_list` confirment le cpuset et le nœud NUMA. `ps -eo ... psr` indique sur quel cœur tournent les processus les plus gourmands ; un croisement avec les cœurs isolés est un signal d'alerte. Piège : déplacer un agent est inefficace si ses IRQ ou ses threads de collecte restent sur les cœurs critiques ; vérifiez aussi le throttling cgroup et les quotas Kubernetes.

## 7.4 Tuning des hooks, des filtres et des règles

Le meilleur événement est celui qui n'est jamais produit. Tunez dans cet ordre : **supprimer** la règle inutile, **filtrer** dans le noyau, **agréger** avant transport, **exporter** seulement ce qui est nécessaire, puis **mesurer** le résidu.

| Mauvais réflexe | Meilleure approche | Pourquoi |
|---|---|---|
| Hook sur `sys_enter` universel | tracepoint stable ou hook ciblé, filtre par cgroup/pod | `sys_enter` est très fréquent et générique |
| Règle sur tous les namespaces | `podSelector`/namespace, labels, `matchBinaries` | réduit le bruit et la surface d'impact |
| Tout en L7 | L7 sur les API à haut risque seulement | le proxy coûte latence et mémoire |
| Plusieurs agents sur le même hook | arbitrer les sources, corréler sans dupliquer | coût et volume cumulés |
| Événements un par un vers le SIEM | agrégats, échantillonnage, batch | maîtrise du débit et du stockage |
| Buffer énorme pour « ne rien perdre » | buffer dimensionné + filtres + alerte de perte | la mémoire ne remplace pas la capacité de traitement |

Surveillez aussi la compatibilité noyau/CO-RE, le nombre de programmes par hook, `memlock`, les map lookups par événement et la fréquence de `bpf_trace_printk` (à proscrire en production). En cas de doute, mesurez l'impact d'une seule règle sur une charge synthétique avant de l'ajouter au ruleset.

## 7.5 Déploiement progressif, SLO et coût

Un rollout eBPF/sécurité se conduit comme un changement de production :

1. **Laboratoire** : validation fonctionnelle, tests positifs/négatifs, noyau et runtime cibles.
2. **Canari** : un nœud ou un namespace pilote, observation seule (`Post`, audit, Falco log seul), métriques de coût et de pertes.
3. **Élargissement** : plusieurs nœuds/namespaces, comparaison avec la ligne de base, revue des faux positifs.
4. **Enforcement** : seulement après critères de sortie ; activation par palier, politique réversible, plan de rollback testé.
5. **Optimisation** : suppression des règles redondantes, ajustement des filtres, revue mensuelle du budget CPU et du volume SIEM.

**Critères de sortie** : dérive p99 dans le seuil convenu avec les traders (par exemple 1 % ou quelques dizaines de µs), CPU agent sous budget, pertes nulles sur les sources critiques, faux positifs maîtrisés, rollback testé. **Monitoring** : CPU/mémoire par agent et nœud, événements/s, drops, buffer, latence d'export, retard de collecte, erreurs de chargement BPF, âge de la dernière politique, saturation SIEM.

```bash
helm history falco -n falco
kubectl -n falco rollout status ds/falco --timeout=120s
kubectl -n falco get pods -o wide
# Métriques (adaptez le service et le port à votre installation)
kubectl -n falco port-forward svc/falco-falcosidekick 2801:2801 &
curl -s localhost:2801/metrics | grep -Ei 'falco|event|drop' | head
```

**Lecture pas à pas** : `helm history` date les révisions et permet `helm rollback` ; `rollout status` confirme un redémarrage sans boucle ; `get pods -o wide` vérifie la couverture par nœud. `curl /metrics` donne événements et drops selon la configuration ; les noms de métriques varient selon le chart. Piège : un rollout « vert » ne dit rien du coût ; croisez-le avec `pidstat`, les percentiles applicatifs et les pertes.

**Capacité et coût** : estimez par nœud le CPU des agents (0,2 à 1 vCPU selon charge), la mémoire des buffers, le débit SIEM (événements/s × taille), le stockage chaud/froid et la rétention. À 1 Ko et 1 000 événements/s, comptez ~86 Go/jour brut. Arbitrez avec la valeur de détection : une règle à 50 alertes/jour pour 0 vrai positif coûte plus qu'elle ne protège. **Conformité** DORA/NIS2 : maîtrise des changements, journalisation, preuve de surveillance, incidents, tiers. Documentez rétention (validée par la conformité), UTC/NTP, accès, intégrité et tests de restauration.

> **En production / hedge fund**
> Définissez un budget de performance par charge : par exemple « sur les nœuds de trading, le surcoût p99 de l'instrumentation reste sous X µs et les pertes sont nulles sur les sources critiques ». Faites-le signer par la plateforme, la sécurité et le trading. Toute règle qui dépasse le budget passe en revue ou est désactivée. Un tableau de bord unique montre coût, pertes, couverture et SLO ; il est revu en comité de risque.

> **À savoir expliquer**
> Pourquoi le coût d'eBPF dépend du hook et de la fréquence plus que du langage ; comment un ring buffer plein provoque des pertes silencieuses ; pourquoi la moyenne de latence est trompeuse ; et pourquoi pinning, IRQ et hyperthreads comptent autant que le nombre de cœurs.

## 7.6 Quiz

1. Pourquoi un programme eBPF sur `openat` coûte-t-il beaucoup plus qu'un programme sur `execve`, même avec un code identique ?
2. Un dashboard affiche un CPU agent à 2 % et pourtant des événements manquent. Quelles causes et quels indicateurs vérifiez-vous ?
3. Pourquoi la moyenne de latence ne suffit-elle pas pour un moteur de trading, et quels percentiles et réglages système regardez-vous ?
4. Décrivez trois leviers pour réduire le coût d'une détection sans perdre la couverture, et leurs limites.
5. Quels critères de sortie et quelles métriques conditionnent le passage d'un canari à l'enforcement en production ?

<details><summary>Réponses</summary>

1. Le coût dépend d'abord de la fréquence : `openat` est appelé des milliers à millions de fois par seconde, `execve` beaucoup moins. Chaque appel paie l'entrée du hook, le filtre et les accès aux maps ; le transport s'ajoute si l'événement passe. On mesure en appels/s × cycles par appel.
2. Un CPU bas peut cacher un buffer saturé, un agent bloqué sur l'export, une rafale, un throttle cgroup ou une perte noyau silencieuse. Vérifiez drops Falco/Tetragon/Hubble, occupation buffer, latence d'export, backlog, throttles cgroup, charge de l'API/cache K8s et événements/s avant/après filtre. Un CPU moyen bas n'exclut pas une queue p99 élevée.
3. La moyenne masque la queue : quelques requêtes lentes sont noyées dans beaucoup de requêtes rapides. Regardez p99/p99.9 et le jitter sur le chemin des ordres ; côté système, CPU, IRQ affinity, hyperthreads, migrations, NUMA, throttles et réseau. Comparez avec et sans instrumentation sur la même charge.
4. Filtrer dans le noyau et supprimer les règles inutiles réduit le transport, pas le coût du hook ; agréger/échantillonner ou limiter L7 réduit le débit mais crée des angles morts à documenter ; déplacer agent et IRQ sur des cœurs housekeeping et supprimer les doublons réduit la contention mais exige un plan capacité et un contrôle des hyperthreads. Chaque levier est validé par tests positif/négatif et mesure p99.
5. Critères : p99/p99.9 dans le budget convenu avec le trading, CPU/mémoire agents sous budget, pertes nulles sur les sources critiques, faux positifs maîtrisés, tests positifs/négatifs/non-régression réussis, rollback testé. Métriques : latence et jitter, CPU par nœud, événements/s, drops, buffer, latence d'export, erreurs de chargement, SLO et coût SIEM.

</details>
<!-- DETAIL:FIN -->
