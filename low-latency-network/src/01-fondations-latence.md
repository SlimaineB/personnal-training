# Module 1 : Fondations et budget de latence

<!-- ESSENTIEL:DEBUT -->
## 1. Le problème

Pourquoi ce sujet est-il important, et quel problème concret cherche-t-il à résoudre ?

## 2. L'intuition

Mesurer la latence, c'est mesurer **combien de temps un message met**, pas seulement **combien de temps votre code met à le traiter**. Imaginez une livraison : préparer un colis prend cinq minutes, mais si deux cents colis attendent devant l'ouvrier, le client attend des heures. En réseau, les paquets attendent dans des files : ring de la carte, pile du noyau, buffer du socket, file de votre application.

- **Latence** = temps total ; **débit** = combien par seconde ; **jitter** = irrégularité.
- **Service vs attente** : optimiser le code ne sert à rien si 2 ms sont passées dans une file.
- **p99** : le temps en dessous duquel se situent 99 % des messages. C'est lui qui décide, pas la moyenne.
- **Charge ouverte** : on continue à envoyer à cadence fixe même quand le système ralentit, sinon on masque les pires latences (*coordinated omission*).

![Charge ouverte et charge fermée : en boucle ouverte, les envois continuent pendant un gel et la latence mesurée reste honnête](assets/07-charge-ouverte-fermee.svg)

## 3. La construction mentale

![Budget de latence de bout en bout](assets/diagrams/budget-latence.svg)

**Chemin de construction** — suivez ces étapes, puis revenez sur chaque mécanisme ci-dessous.

- **1.1 Ce que mesurent vraiment latence, débit et jitter**
- **1.2 Décomposer le chemin et poser un budget**
- **1.3 Files d'attente, loi de Little et intuition des percentiles**
- **1.4 Mesurer sans se tromper : échantillon, charge ouverte et omission coordonnée**
- **1.5 Horloges, pièges statistiques et protocole minimal**

## 4. Le mécanisme réel

<!-- CONCEPT:latence-percentiles -->

### 1.1 Ce que mesurent vraiment latence, débit et jitter

La **latence** est le temps écoulé entre un événement et son effet observable : un tick de marché quitte la bourse et devient une décision dans votre application, ou un ordre part de votre machine et reçoit son acquittement. Le **débit** est le nombre d'événements ou d'octets traités par seconde, exprimé en messages par seconde, en paquets par seconde (*pps*) ou en gigabits par seconde (Gbit/s). Ces deux grandeurs sont indépendantes : un système peut tenir un débit énorme tout en offrant une latence catastrophique, ou afficher une latence moyenne flatteuse tout en perdant des opportunités à cause de ses pics.

Le **jitter** est la variation rapide de la latence autour de sa tendance. Un flux à 100 µs de moyenne mais qui oscille entre 80 µs et 800 µs d'un paquet à l'autre est beaucoup plus difficile à exploiter qu'un flux stable à 150 µs. La **tail latency**, ou latence de queue, désigne la latence des percentiles élevés : p99, p999, voire p9999. Un **percentile** est une valeur de seuil : le p99 est le délai en dessous duquel 99 % des observations se situent. Un système à 100 µs de moyenne et 10 ms au p99 n'est pas « un système à 100 µs » pour un trader : une fois sur cent, son ordre part avec 10 ms de retard, ce qui suffit à perdre l'opportunité ou à déclencher un comportement anormal.

Il faut aussi distinguer le **temps de service**, c'est-à-dire le temps de traitement effectif d'un message, du **temps d'attente**, c'est-à-dire le temps passé dans une file avant d'être traité. La latence totale est la somme des temps de service **plus** les temps d'attente traversés à chaque étage. C'est cette somme de files qui fabrique le p99. Une application qui optimise son code de 20 µs alors qu'un message attend 2 ms dans un buffer de socket a travaillé sur le mauvais poste. Cette distinction est le fil rouge de tout le cours : avant de modifier un composant, demandez-vous s'il s'agit de service ou d'attente.

Enfin, toute mesure doit être définie précisément : quel horodatage, quelle horloge, quel point de capture, quel échantillon, quelle fenêtre d'observation. Un p99 calculé sur 100 messages n'a pas la même valeur statistique qu'un p99 calculé sur 10 millions. Nous reviendrons sur ce point dans la section 1.4, car c'est la source numéro un de conclusions fausses.

### 1.2 Décomposer le chemin et poser un budget

Un événement de marché traverse une chaîne de domaines : le support physique et les switches, la carte réseau, le bus PCIe, le noyau ou un chemin de contournement, puis l'application (décodage, carnet d'ordres, décision, contrôle des risques, sérialisation, émission). Chaque domaine a un coût nominal et une variance. Poser un **budget de latence** consiste à attribuer à chaque étage une enveloppe chiffrée, un propriétaire, un instrument de mesure et une marge, puis à vérifier que la somme reste sous l'objectif global.

Prenons un exemple chiffré pour un flux d'ordres. Supposons un budget de bout en bout de 500 µs entre la réception du tick et l'envoi de l'ordre. On peut le répartir ainsi : 60 µs de propagation et de traversée des switches, 80 µs pour la réception NIC et la traversée PCIe jusqu'à la mémoire, 90 µs pour la pile réseau et la remontée vers l'application, 200 µs pour la logique applicative et le contrôle des risques, 40 µs pour la sérialisation et l'émission vers la NIC, et 30 µs de marge pour les rafales. Cette répartition n'est pas universelle : elle se mesure sur votre plateforme et se versionne comme un contrat d'ingénierie.

L'intérêt du budget est d'arbitrer et de localiser un dépassement. Si le p99 passe de 450 µs à 1,2 ms, on peut interroger chaque étage avec sa propre métrique et voir lequel a consommé la marge. Sans budget, on optimise au hasard et on déplace souvent le goulot : un réglage qui accélère la réception peut saturer l'émission et dégrader le p99 global. Une comparaison entre deux installations sans budget commun ne veut rien dire ; c'est comme comparer deux voitures sur des circuits différents.

Un budget doit également être exprimé en distribution, pas seulement en moyenne. On écrit par exemple « p50 sous 150 µs, p99 sous 500 µs, p999 sous 1 ms », avec la charge, la fenêtre et la topologie associées. L'objectif est de rendre le dépassement détectable et attribuable. Le budget sert à décider où investir (un cœur isolé, une NIC plus rapide, un algorithme plus simple) et non à produire un chiffre marketing.

### 1.3 Files d'attente, loi de Little et intuition des percentiles

La **loi de Little** relie trois grandeurs observables : le nombre moyen d'éléments dans un système (`L`), le débit moyen (`λ`) et le temps moyen passé dans le système (`W`). Elle s'écrit `L = λ × W` et reste vraie pour tout système stable, sans hypothèse sur la forme des distributions. C'est un outil de contrôle de cohérence remarquable. Si une file de réception contient 4 Mo et que le débit est de 1,25 Go/s (10 Gbit/s), le temps moyen de vidange est de `4 Mo / 1,25 Go/s ≈ 3,2 ms`. Si l'application prétend traiter en 300 µs, il y a contradiction : soit le débit réel est plus faible, soit la file n'est pas vidée au rythme annoncé, soit la mesure ne couvre pas le même périmètre. La loi de Little ne prouve pas la cause, mais elle signale rapidement une incohérence.

La **théorie des files** explique pourquoi la latence explose quand l'utilisation approche 100 %. Notons `ρ` (rho) l'utilisation moyenne d'un serveur, égale au débit divisé par la capacité de service. Dans le modèle le plus simple, M/M/1 (arrivées de Poisson, temps de service exponentiel, un seul serveur, file infinie), l'attente moyenne en file vaut `Wq = ρ / (1 − ρ) × (1/μ)`, où `1/μ` est le temps de service moyen. Avec un service de 10 µs, une utilisation de 50 % donne 10 µs d'attente, mais 90 % donne déjà 90 µs, 95 % donne 190 µs et 99 % donne 990 µs. Chaque point d'utilisation gagné au-delà de 90 % coûte beaucoup plus cher que le précédent.

Le modèle M/D/1, où le temps de service est constant, divise environ l'attente par deux : 45 µs à 90 % au lieu de 90 µs. C'est une leçon d'ingénierie : réduire la **variance** du temps de service (préallocation, traitement sans allocation dynamique, lots de taille bornée) rapporte souvent plus qu'augmenter le débit nominal. Le modèle général M/G/1 montre que l'attente dépend du second moment du service : un composant à 10 µs de moyenne mais avec des pics à 100 µs coûte bien plus cher qu'un composant régulier à 12 µs.

En pratique, les files sont en cascade : ring de la carte réseau, file du noyau, socket, file applicative. Le p99 final reflète le premier étage saturé. C'est pourquoi mesurer la profondeur de chaque file et son débit est souvent plus instructif qu'un profil CPU. Une file qui contient 200 messages à 50 000 messages par seconde implique 4 ms d'attente, même si le traitement ne prend que 5 µs.

### 1.4 Mesurer sans se tromper : échantillon, charge ouverte et omission coordonnée

La précision d'un percentile dépend du nombre d'échantillons. Avec 1 000 observations, le p99 repose sur une dizaine de points et bouge fortement d'une fenêtre à l'autre. Pour un p999, il faut viser au moins `n ≥ 1000 / (1 − q)` observations dans la queue, soit de l'ordre d'un million d'échantillons pour une garantie sérieuse ; quelques dizaines de milliers donnent déjà un ordre de grandeur. Un p99 calculé minute par minute sur 6 000 messages est bruité ; un p99 horaire lisse un incident de 30 secondes. Le bon réflexe est de conserver les deux résolutions et de toujours afficher l'effectif à côté du percentile.

Le piège majeur est le **coordinated omission**, ou omission coordonnée. Un générateur en boucle **fermée** envoie une requête, attend la réponse, puis envoie la suivante. Si le système se fige pendant 100 ms, aucune requête n'est planifiée durant ce gel : les requêtes qui **auraient dû** partir ne sont jamais comptées, et la queue est sous-estimée de plusieurs ordres de grandeur. Exemple classique : une requête par milliseconde pendant une seconde, 900 réponses en 1 ms, puis un gel de 100 ms suivi de 100 requêtes en 1 ms. La mesure naïve annonce un p99 et un p999 de 1 ms. La mesure corrigée, qui part de la date d'émission prévue, montre des requêtes étagées jusqu'à environ 100 ms, avec un p99 autour de 10 ms et un p999 proche de 90 à 100 ms.

Le remède est la **charge ouverte** : le générateur planifie les envois à des instants fixes, `t_i = t_0 + i / λ`, indépendamment des réponses. Si le service ralentit, les requêtes continuent d'arriver et la file grandit, ce qui révèle la vraie dégradation. Il faut aussi vérifier que le générateur tient lui-même la cadence : mesurez son CPU, sa dérive d'émission et ses propres files. Un générateur qui s'effondre produit des chiffres aussi faux qu'un générateur en boucle fermée. Documentez toujours si un percentile est corrigé ou brut, et ne comparez jamais un chiffre corrigé avec un chiffre brut.

### 1.5 Horloges, pièges statistiques et protocole minimal

Quatre domaines de temps cohabitent sur une machine : le **TSC** (Time Stamp Counter, compteur de cycles du processeur, dont il faut vérifier la constance et la synchronisation entre sockets), `CLOCK_MONOTONIC` (horloge monotone, adaptée aux durées locales), `CLOCK_REALTIME` (horloge murale, qui peut sauter lors d'un ajustement d'heure) et la **PHC** (PTP Hardware Clock, horloge matérielle de la carte réseau, détaillée au chapitre 5). Comparer deux temps issus de domaines différents sans conversion produit des latences négatives ou des distributions absurdes. Entre deux machines, l'erreur résiduelle de synchronisation fait partie du résultat : ±2 µs d'incertitude sur une mesure de 10 µs représente 20 % d'erreur, et sur 500 ns la mesure n'a plus de sens.

Les pièges statistiques classiques sont nombreux. **Moyenner des percentiles** n'a aucun sens : le p99 moyen de dix machines n'est pas le p99 global ; seuls des histogrammes fusionnables (HDRHistogram, DDSketch, t-digest, buckets identiques) permettent de recomposer une distribution. **Comparer des fenêtres différentes** ou des charges différentes conduit à des conclusions inverses. **Oublier le warm-up** (montée en charge initiale où le JIT, les caches et les connexions se stabilisent) fausse le début de la mesure. **Confondre corrélation et causalité** sur une courbe de latence peut faire attribuer un gain à un réglage alors que la charge a simplement changé.

Un protocole de mesure minimal tient en sept points : définir exactement la latence mesurée (service, ingestion, aller-retour) et ses bornes ; nommer chaque point de capture (timestamp NIC, entrée noyau, entrée et sortie applicative, réponse de la bourse) ; documenter la charge (débit, profil de rafale, tailles de messages, mélange, pertes, durée des paliers) ; documenter les horloges (source, offset, dérive, holdover) ; fixer boucle ouverte, fréquence, durée, warm-up et répétitions ; archiver versions du noyau, du pilote, du firmware, du CPU, du Turbo, de la NUMA, des IRQ, du switch et du MTU ; publier percentiles, histogramme, dépassements, distribution par cœur, par queue et par flux, et incertitude.

Un même débit moyen injecté selon trois profils (régulier, poissonnien, rafales d'une milliseconde) peut révéler des p99 très différents. Caractérisez donc la charge, pas seulement sa moyenne. Enfin, gardez en tête qu'un percentile ne s'additionne pas : on additionne des temps par étage sur un même message, pas des p99 entre étages.

> **À retenir** : La latence est une distribution et un budget de bout en bout. Séparez temps de service et temps d'attente, surveillez la profondeur des files, mesurez en charge ouverte avec des timestamps prévus pour corriger l'omission coordonnée, et documentez horloges, effectifs et versions avant de comparer quoi que ce soit.

## 5. L'application

**Objectifs du chapitre**

- Décomposer la latence d'un message en étapes mesurables et distinguer latence, débit, jitter et tail latency.
- Comprendre l'effet des files d'attente, de la charge et des chemins chauds sur le p99/p999.
- Construire un budget de latence par composant et savoir quelle mesure instrumenter.
- Réaliser le TP 1 : calculer des percentiles et vérifier un budget de bout en bout.

**Mise en pratique guidée**

- **1.3 TP 1 : Budget et percentiles** — calculer p50/p95/p99, comparer au budget et produire un verdict.
  - Étapes : 1.3.1 Lecture critique du TP : petits échantillons et queue cachée

## 6. La vérification

1. Quelle différence entre latence, débit et jitter ?
2. Pourquoi la latence augmente-t-elle fortement quand l'utilisation approche 100 % ?
3. Que dit la loi de Little sur une file d'attente ?
4. Pourquoi une moyenne de percentiles n'est-elle pas un percentile ?
5. Quels éléments doivent accompagner un budget de latence pour être utile ?

> **À retenir**
> La latence est une **distribution** dominée par les files et les chemins chauds. Décomposez-la par composant, mesurez les queues et les percentiles, et utilisez un budget versionné pour arbitrer les optimisations.
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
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
<!-- DETAIL:FIN -->
